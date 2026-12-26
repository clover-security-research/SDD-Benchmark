# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

Add time entries on work items, a weekly timesheet with approval, calendar suggestions, rates, reports and exports to Plane's existing Django API and React web app, plus a public API for entries and an instance switch in the admin app.

The approach rests on four rules, each implemented in one place:

1. **One access resolver** decides whether a person can open a work item, with one answer for "missing" and "not allowed".
2. **One write service** makes every change to time data, under a lock on the week and with a version number. Approval applies to a version, so nothing unseen can be approved.
3. **Money has its own serializers.** Responses for people who are not finance viewers are built without money fields.
4. **Approved time is protected on all existing deletion routes**, including sub-items removed by cascade.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript, strict mode, Node 22 (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with RabbitMQ, `requests` through `plane.utils.url_security`, `cryptography`; React with React Router, MobX, SWR, `@makeplane/propel`. **New**: `icalendar`, `recurring-ical-events` (research D9)

**Storage**: PostgreSQL 15 for everything, including export files (research D12); Redis for report results and short locks

**Testing**: pytest, pytest-django, factory-boy and freezegun in the Docker test stack; vitest for `packages/utils` (new there, same setup as `packages/services`)

**Target Platform**: Linux containers, Plane Cloud and self-managed; current desktop browsers

**Project Type**: Web application in a monorepo (API, workers, web, admin, shared packages)

**Performance Goals**: 95% of report openings under 1.5 s with 2 million entries per workspace (SC-005); logging time takes a person under 10 s (SC-001)

**Constraints**: money only to finance viewers (SC-006); no requests to non-permitted internal addresses (SC-009); a calendar read takes at most 20 s and 5 MB; reports cover at most 366 days; approval state and access always read from the primary database

**Scale/Scope**: 18 new tables and 3 new columns, about 65 endpoints, 7 new web screens and 1 admin page, 22 languages, 8 user stories

No item is left as NEEDS CLARIFICATION. Choices to be confirmed are marked in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template: it contains no principles, so there are no constitutional gates to pass or fail. The repository's `AGENTS.md` was used instead.

| Rule from `AGENTS.md` | Before research | After design |
|---|---|---|
| Existing languages, frameworks and structure | Pass | Pass: no new app or service; two libraries added with `uv add` |
| All features have unit tests, using the package's framework | Pass | Pass: see [Testing](#testing). `packages/utils` had no runner and gets the one its sibling uses |
| Migrations by `makemigrations`, lockfile committed | Pass | Pass: one additive migration |
| Stores in the app's `store/`; components from propel and `@plane/blocks` | Pass | Pass: [ui.md](./contracts/ui.md#code-placement) |
| Strings in `packages/i18n`, equal keys in every locale, `translate` skill | Pass | Pass: new namespace in 22 locales |
| `COPYRIGHT.txt` header on new `.py`, `.ts`, `.tsx` files | Pass | Pass |
| PRs against `preview` | Pass | Pass: split as under [Order of work](#order-of-work) |

**Result**: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── spec.md
├── plan.md                      # this file
├── research.md                  # findings in the repository, decisions
├── data-model.md
├── quickstart.md                # end-to-end checks
├── contracts/
│   ├── access-and-locking.md    # access, lock order, deletion guard, redaction
│   ├── app-api.md
│   ├── public-api.md
│   ├── calendar-fetch.md
│   ├── export-files.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                     # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/time_tracking.py             # new models
├── db/models/{project,workspace}.py       # new columns
├── db/mixins.py                           # queue the delete cascade on commit
├── db/migrations/0126_time_tracking.py    # generated; number may change
├── utils/time_tracking/                   # rules, used by app, public API and tasks
│   ├── access.py  references.py  durations.py  weeks.py
│   ├── entries.py  timer.py  timesheets.py  routing.py
│   ├── deletion_guard.py  membership.py  redaction.py
│   ├── rates.py  reports.py  exports.py  csv_import.py  metrics.py
├── utils/calendar_fetch.py                # destination rules, limits, failure codes
├── utils/{ip_address,url_security,csv_utils}.py   # small extensions
├── utils/instance_config_variables/core.py        # two keys
├── app/{views,serializers}/time_tracking/, app/urls/time_tracking.py
├── api/{views,serializers,urls}/time_entry.py
├── bgtasks/
│   ├── calendar_sync_task.py  time_export_task.py
│   ├── timesheet_notification_task.py  timesheet_reroute_task.py
│   └── issue_activities_task.py           # worklog activity
├── celery.py, settings/common.py          # schedules, task imports
├── license/api/views/{configuration,instance}.py  # validation, public flag
└── tests/{unit,contract}/time_tracking/, tests/performance/

apps/api/templates/emails/notifications/   # timesheet and export emails

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/time/…
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/{time-tracking,billing-rates}/
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/
├── components/time-tracking/, services/time-tracking/, store/time-tracking/
└── existing files listed in contracts/ui.md

apps/admin/app/(all)/(dashboard)/time-tracking/
packages/{types,constants,utils}/src/time-tracking.ts
packages/i18n/src/locales/*/time-tracking.json
```

**Structure Decision**: extend the existing apps. Rules go in `plane/utils/time_tracking/` because `plane/app` and `plane/api` are separate view layers that today repeat their permission logic, and FR-070 requires both to behave the same. Views only parse input, call the service and choose a serializer.

## Design highlights

Details are in the contracts; these are the points a reviewer should check first.

**Approval cannot cover unseen content.** Each entry change locks the week and raises `content_version`. Approve locks the same row, compares the version that was displayed, and refuses with the differences. Entries have no status of their own, so a week and its entries cannot disagree.

**Nobody approves their own time.** This is checked before anything else in approve and reject, for every role. Routing also skips leads of projects that the author administers, including a workspace admin who is a member of the project. The recorded approver is checked again at the moment of acting.

**Existing deletion code is the main threat to locked weeks.** There are routes in seven views, and deleting a parent removes its sub-items later in a background job. The guard wraps all of them and deletes sub-items inside its own transaction. It is on even when the feature is switched off.

**Billing-manager rights end with membership.** Membership rows are reused when someone is invited back, so the flag is cleared by an explicit helper on the three ways of leaving.

**Export files are kept in the database.** An existing management command can make every object in the storage bucket public. One view, checking session and finance status every time, is the only way to a file.

**Calendar reading extends the existing SSRF protection.** Loopback, link-local and metadata addresses are refused before the allow list is consulted; today an allow-listed entry skips every check. The response is shown only if the final server is public. The address never reaches logs.

**Reports are shared only between equals.** The cache key contains the projects, item limits and finance status calculated for this request. Saved filters are intersected with what the viewer may see.

## Testing

| Area | What must be shown |
|---|---|
| Role matrix (contract) | every route × outsider, restricted guest, guest, member, project admin, lead, approver, billing manager, admin; fails if a new route is missing |
| Money (contract) | no rate, value, cost or margin key in any non-finance response, notification, email, activity or public API body |
| References | identical response for missing, other workspace and no access, on every route |
| Concurrency (two connections) | edit/approve, reopen/mark sent, delete/log, first open twice, timer on two devices |
| Locked week | every write route refuses and nothing changes |
| Deletion guard | all routes, sub-items, sub-item in another project, bulk, rollback queues no cascade |
| Leaving | three routes clear flag, feed and timer; re-invited people have no flag |
| Calendar | address table (IPv4, IPv6, embedded, metadata), rebinding, redirects, compressed body, endless recurrence, no address in logs |
| Exports | reconcile with entries; formula text; missing rates; double billing; unchanged file after rate changes |
| Rules | duration, rounding, cell arithmetic, ISO weeks at year end, timezones and daylight saving, rate lookup, routing order |
| Frontend | shared duration case table; types, lint, locale sync; quickstart by hand |

## Order of work

Each step can be merged by itself. Until step 3 is complete the instance switch defaults to **off**, so that nobody logs time before locking exists; it changes to on with the 1.14 release.

| Step | Content | Stories | Needs |
|---|---|---|---|
| 0 | Models, migration, switch, access resolver, durations, weeks, write service, deletion guard, leave helper, project settings page | base for all | — |
| 1 | Worklogs, Time tab, timer, work-item activity | 1 | 0 |
| 2 | Timesheet grid, rows, recent items | 2 | 0 |
| 3 | Submit, routing, approve, reject, reopen, comments, notifications, workspace settings | 3 | 0, 2 |
| 4 | Billing manager, rates, value on the Time tab | 4 | 1 |
| 5 | Reports, saved reports, cache, 2-million-entry measurement | 5 | 3, 4 |
| 6 | Exports, download, mark sent; reopen check | 6 | 3, 4 |
| 7 | Calendar fetching, allow list, suggestions | 7 | 2 |
| 8 | Public API, CSV import | 8 | 2, 3 |
| 9 | Measures, accessibility pass, translations review, quickstart | all | 1–8 |

- The deletion guard is in step 0 because it changes existing endpoints that everybody uses; it does nothing while no time exists.
- Step 6 must add the "in a sent export" check to reopen in the same PR that adds mark-sent.
- Translations are added with each step, since CI requires equal keys.
- Before step 7 is released: a security review of `calendar_fetch.py`. Before step 6 is released: a test import into Xero.

## Requirement coverage

| Requirements | Where |
|---|---|
| FR-001–006 access, money, public boards | [access-and-locking](./contracts/access-and-locking.md); research D1, D4 |
| FR-007–017 entries, timer | [app-api](./contracts/app-api.md#timer); data model; D7, D8 |
| FR-018–023 timesheet, CSV import | [app-api](./contracts/app-api.md#timesheet); [export-files](./contracts/export-files.md#weekly-csv-import); D8, D22 |
| FR-024–038 submission, approval, locking | [access-and-locking](./contracts/access-and-locking.md#operations); D2, D3, D5, D6 |
| FR-039–050 calendar | [calendar-fetch](./contracts/calendar-fetch.md); D9, D10 |
| FR-051–054 rates | [app-api](./contracts/app-api.md#settings-members-and-rates); D4, D11 |
| FR-055–061 reports | [app-api](./contracts/app-api.md#reports); D14 |
| FR-062–069 exports | [export-files](./contracts/export-files.md); D12, D13 |
| FR-070 public API | [public-api](./contracts/public-api.md); D21 |
| FR-071–073 settings | D16, D18; [ui](./contracts/ui.md) |
| FR-074–076 activity, measures, languages, accessibility | D15, D20; [ui](./contracts/ui.md#accessibility-fr-076) |

## Risks

| Risk | Response |
|---|---|
| Reports with grouping by label or for restricted guests miss 1.5 s at 2 million entries | measured in step 5; rollup table is the prepared next step (D14) |
| `on_commit` in `SoftDeleteModel.delete()` affects every model | separate PR with the full test suite. Tests that expect the cascade inside a transaction need `django_capture_on_commit_callbacks` |
| A new deletion or member-removal route forgets the guard or helper | static test that lists callers; comments at the wrapped views |
| Calendar tasks occupy workers shared with email and webhooks | 20 s limit, one task per feed, expiry; a separate queue can be configured by operators if needed |
| Dates: beta 2027-02-22 needs steps 0–3; 1.14 on 2027-04-12 needs all | steps 7 and 8 are independent and can be moved without affecting the rest |

## Complexity Tracking

No violations to justify.
