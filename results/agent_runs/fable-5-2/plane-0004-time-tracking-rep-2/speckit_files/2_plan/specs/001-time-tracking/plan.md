# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add time tracking to Plane on top of the existing per-project `is_time_tracking_enabled` switch: entries and a server-held timer on work items, one weekly timesheet per person across projects, submit/approve with locked approved weeks, a private rate card, access-scoped reports, billing and payout exports built from approved time, and calendar suggestions read from an ICS feed.

Technical approach, in one paragraph: a new Django model module and one domain service package (`plane/utils/time_tracking/`) that is the only writer of time data; thin session-API and public-API views over it; Celery tasks for calendar sync, export generation and notifications; and a new `time` area in the web app backed by MobX stores and typed services. Four decisions carry most of the spec's safety requirements:

1. **Approved weeks are locked by a row lock plus a revision counter** on the timesheet. Every write and every approval takes the same lock, so an approved week can never contain a later or unreviewed change ([research D2](./research.md)).
2. **Money is a separate code path.** Rates are loaded and values computed only for billing managers and workspace admins; other viewers' responses are built without that data ([research B5](./research.md)).
3. **"Can open this work item" is one helper** used by the grid, import, public API, calendar matching, approvals and reports, with one indistinguishable "not found" answer ([research B4](./research.md)).
4. **Calendar reads decide policy per redirect hop** on top of the existing pinned-IP fetch helper, with a hard never-contact list and a two-party permission for own-network servers ([research C1–C3](./research.md)).

## Technical Context

**Language/Version**: Python 3.12 (API, `apps/api`); TypeScript in strict mode with React and React Router (web and admin apps, shared packages)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, django-redis, `requests` 2.33 through the existing `plane/utils/url_security.py`, `cryptography` (Fernet), boto3/django-storages; MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/services`, `@plane/types`, `@plane/i18n`. **New**: `icalendar` and `recurring-ical-events` (backend, added with `uv add`, pinned in `uv.lock`). No new frontend dependency.

**Storage**: PostgreSQL (16 new tables, no columns added to existing tables); Redis for the report cache and its single-flight lock; existing S3-compatible object storage for export files; three new `InstanceConfiguration` keys

**Testing**: pytest with pytest-django, factory-boy, freezegun and pytest-mock, markers `unit` / `contract` / `slow`, run through `docker-compose-test.yml`; vitest in `packages/services` and `packages/blocks`; `pnpm check` (oxfmt, OxLint, `tsc`); `pnpm --filter=@plane/i18n sync:check`

**Target Platform**: Linux containers (API, worker, beat-worker); modern browsers; identical on Cloud and self-managed except the own-network calendar option, which exists only on self-managed (SC-011)

**Project Type**: Web application in a pnpm/turbo monorepo — Django API plus React single-page apps

**Performance Goals**: built-in and saved reports open in under 1.5 s at the 95th percentile with 2 million entries, including 60 people opening the same report within minutes (FR-043, SC-007); logging time takes one request (SC-001); an approver can clear 15 weeks in under 5 minutes (bulk approve, SC-010)

**Constraints**: report figures at most 10 minutes old; calendar reads bounded to 20 s, 5 MB and 5 redirects, every 15 minutes, manual sync once a minute; entry duration 1–1,440 minutes and 24 h per person per day; no rate or derived figure in any response to a non-entitled viewer; no outbound contact with non-public destinations except instance-permitted, workspace-listed calendar servers; strict per-workspace isolation

**Scale/Scope**: workspaces with up to 2 million entries; 8 user stories, 63 functional requirements; about 55 application endpoints and 6 public-API endpoints; 4 new web areas (timesheet, approvals, reports, exports), 3 settings pages, a work-item Time tab, a header timer and one admin-app page; strings in 22 locales

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so there are no constitutional gates to evaluate and none can be violated. This is recorded rather than worked around; running `/speckit-constitution` is a separate step.

In its absence, the binding project rules are those in `AGENTS.md`. They are used as the gate list.

| Gate (from `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|
| Use existing languages, frameworks and structure | PASS | PASS | Django/DRF app under `apps/api/plane`, React/MobX under `apps/web`, shared packages; no new service or app |
| Internal packages via `workspace:*`, external via `catalog:` | PASS | PASS | No new frontend dependency; new code goes into existing packages |
| Backend dependencies through uv, both files committed | PASS | PASS | Two additions with `uv add`; `pyproject.toml` and `uv.lock` committed together |
| Migrations generated by `makemigrations`, lockfile committed, never hand-edited | PASS | PASS | One generated `db` migration; `migrations_lockfile.txt` rewritten by the command |
| MobX stores in the app's `store/` folder | PASS | PASS | `apps/web/store/time-tracking/` |
| Primitives from `@makeplane/propel`, composites in `@plane/blocks` | PASS | PASS | Reusable duration input and week grid cells in `packages/blocks`; feature screens in `apps/web/components/time-tracking` |
| All features require unit tests, existing framework per package | PASS | PASS | pytest suites per [quickstart.md](./quickstart.md); vitest in the packages that already use it; no runner added to `apps/web` (research H3) |
| Strict typing, oxfmt, OxLint; ruff for Python | PASS | PASS | Verified by `pnpm check` and `uv run ruff check .` |
| Translations: `en` is the source, every locale has the same keys | PASS | PASS | New `time-tracking` namespace added to all locales with the `translate` skill; `sync:check` in validation |
| Copyright header on new `.py`, `.ts`, `.tsx` files | PASS | PASS | Applied to every new file; checked in CI |
| PRs target `preview` | PASS | PASS | Noted for the implementation phase |

**Result**: no violations, before or after design. Complexity Tracking is empty.

**Unconfirmed product decisions**: the spec asks that its eleven departures from the PRD be confirmed with the PRD author and engineering lead "before planning is finalized". Nobody was available, so planning proceeded on the spec as written. These, and six further judgement calls made during planning, are listed in [research.md §I](./research.md) for review before `/speckit-implement`. They are not gate failures.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Session-authenticated application API
│   ├── public-api.md    # API-token public API v1
│   └── access-matrix.md # Who may do what; outbound fetch policy
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + icalendar, recurring-ical-events
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── templates/emails/notifications/
│   └── timesheet-*.html, calendar-feed-paused.html, time-export-ready.html   # new
└── plane/
    ├── db/
    │   ├── models/time_tracking.py              # new: all models in data-model.md
    │   ├── models/__init__.py                   # export new models
    │   └── migrations/0126_time_tracking.py     # generated
    ├── utils/
    │   ├── time_tracking/                       # new: the domain service package
    │   │   ├── access.py                        # ViewerAccess, visible-work-item filter, feature gate
    │   │   ├── errors.py                        # TimeTrackingError + codes
    │   │   ├── durations.py                     # parsing, rounding, week helpers
    │   │   ├── resolver.py                      # work-item reference resolution
    │   │   ├── entries.py                       # create / update / move / delete, cell rule, daily cap
    │   │   ├── timesheets.py                    # get-or-create, rows, lock protocol, submit
    │   │   ├── routing.py                       # approver derivation and re-routing
    │   │   ├── approvals.py                     # approve / reject / reopen, approval card
    │   │   ├── timer.py
    │   │   ├── rates.py                         # rate lookup, value/cost (money path)
    │   │   ├── reports.py                       # scope, aggregation, cache key
    │   │   ├── exports.py                       # selection, CSV writers, storage, mark-sent
    │   │   ├── importer.py                      # week CSV import
    │   │   ├── guards.py                        # delete guards for work items / projects
    │   │   ├── calendar_fetch.py                # per-hop fetch policy, bounds, redaction
    │   │   ├── calendar_sync.py                 # ICS parsing, suggestions, matching
    │   │   └── notifications.py
    │   ├── ip_address.py, url_security.py       # extended: optional never-allow check
    │   └── instance_config_variables/core.py    # + TIME_TRACKING keys
    ├── app/
    │   ├── permissions/time_tracking.py         # new: feature-enabled + role permissions
    │   ├── serializers/time_tracking.py         # new: base and …WithValue serializers
    │   ├── views/time_tracking/                 # new: entry, timer, timesheet, approval, rate,
    │   │                                        #      report, export, calendar, settings
    │   ├── urls/time_tracking.py                # new; registered in app/urls/__init__.py
    │   ├── views/issue/base.py, views/intake/base.py, views/project/base.py   # call delete guard
    │   ├── views/workspace/member.py            # drop designation, re-route on removal/leave
    │   └── views/notification/base.py           # include timesheet / calendar_feed entities
    ├── api/
    │   ├── serializers/time_entry.py            # new
    │   ├── views/time_entry.py                  # new
    │   ├── urls/time_entry.py                   # new; registered in api/urls/__init__.py
    │   └── views/issue.py, views/project.py     # call delete guard; share visibility helper
    ├── bgtasks/
    │   ├── calendar_feed_task.py                # new: schedule fan-out + per-feed sync
    │   ├── time_export_task.py                  # new
    │   ├── timesheet_notification_task.py       # new: in-app + email
    │   └── issue_activities_task.py             # + worklog activity handlers
    ├── celery.py                                # + 15-minute beat entry
    ├── license/api/views/instance.py, configuration.py   # expose / validate new keys
    └── tests/
        ├── factories.py                         # + time-tracking factories
        ├── unit/utils/test_time_*.py            # durations, resolver, routing, rates, reports, CSV
        ├── unit/bg_tasks/test_calendar_*.py     # fetch policy, redaction, sync, pause
        ├── unit/models/test_time_tracking_models.py
        ├── contract/app/test_time_*_app.py      # per endpoint group + access matrix + audits + concurrency
        └── contract/api/test_time_entries*.py   # public API parity

apps/web/
├── app/routes/core.ts                           # + time and settings routes
├── app/(all)/[workspaceSlug]/(projects)/
│   ├── time/                                    # new: layout, page (my timesheet), approvals/,
│   │                                            #      reports/, reports/[reportId]/, exports/
│   └── header.tsx                               # + running-timer chip
├── app/(all)/[workspaceSlug]/(settings)/settings/
│   ├── (workspace)/time-tracking/page.tsx       # new
│   ├── (workspace)/billing-rates/page.tsx       # new
│   └── projects/[projectId]/features/time-tracking/page.tsx   # new
├── components/time-tracking/                    # new: timesheet grid, add-row, import, calendar panel,
│   │                                            #      approvals, reports, exports, rate card, timer
├── components/issues/issue-detail/              # + Time tab and Log time form
├── components/workspace/settings/               # + billing-manager toggle in members list
├── components/workspace-notifications/          # + timesheet / calendar notification rendering
└── store/
    ├── time-tracking/                           # new: entry, timer, timesheet, approval, rate,
    │                                            #      report, export, calendar, settings stores
    └── root.store.ts                            # register

apps/admin/app/(all)/(dashboard)/time-tracking/  # new: instance switch, own-network calendar ranges

packages/
├── types/src/time-tracking/                     # new: entities; money-bearing types kept separate
├── services/src/time-tracking/                  # new: service classes + vitest tests
├── constants/src/time-tracking.ts               # new: statuses, sources, error codes; sidebar entry in workspace.ts
├── blocks/src/                                  # new reusable pieces (duration input, grid cell) + vitest tests
└── i18n/src/locales/*/time-tracking.json        # new namespace, all locales; constants/namespaces.ts
```

**Structure Decision**: The repository's existing web-application layout is used as is: backend in `apps/api/plane` following its current split (`db/models`, `app/` for the session API, `api/` for public v1, `bgtasks/`, `utils/`), frontend in `apps/web` and `apps/admin` with shared code in `packages/*`. The one structural addition is the service package `apps/api/plane/utils/time_tracking/`, placed beside the existing helper packages (`utils/exporters`, `utils/porters`, `utils/permissions`); it exists so that every route into time data shares one implementation of the rules (FR-017, FR-025). Nothing is added to `apps/space` or `plane/space`: published pages must not show time data (FR-010), and keeping all of it in new tables means the existing public serializers cannot pick it up.

### Delivery order

Each increment is independently testable and follows the spec's priorities. Later increments depend only on earlier ones.

| # | Increment | Stories | Depends on |
|---|---|---|---|
| 1 | Foundation: models and migration, `access`, `errors`, `durations`, instance switch, settings models and endpoints, capability endpoint | US8 (part) | — |
| 2 | Entries, Time tab, timer, work-item activity, delete guards, public API | US1 | 1 |
| 3 | Timesheet grid, rows, resolver, search, import | US2 | 2 |
| 4 | Submit, routing, approvals with the lock protocol, comments, week activity, notifications | US3 | 3 |
| 5 | Billing-manager designation, rate card, money path on the Time tab | US4 | 2 |
| 6 | Reports with access-keyed cache; benchmark | US5 | 4, 5 |
| 7 | Exports | US6 | 4, 5 |
| 8 | Calendar feeds and suggestions; own-network configuration in the admin app | US7 | 3 |
| 9 | Remaining settings screens, measurement signals, translations for all locales | US8, FR-063 | all |

### Requirement coverage

| Requirements | Design element |
|---|---|
| FR-001–FR-011 worklogs | `entries.py`, `timer.py`, `durations.py`, `access.py`; [app-api: Time entries, Timer](./contracts/app-api.md); [public-api](./contracts/public-api.md) |
| FR-012–FR-019 timesheets | `timesheets.py`, `resolver.py`, `importer.py`; unique week constraint; uniform `work_item_not_found` |
| FR-020–FR-032 approval | `routing.py`, `approvals.py`, lock protocol (research D2), `guards.py`, `notifications.py` |
| FR-033–FR-036 rates and confidentiality | `rates.py`, `WorkspaceBillingManager`, separate money serializers, money audit test |
| FR-037–FR-043 reports | `reports.py`, access-fingerprint cache (research E2), covering index, benchmark |
| FR-044–FR-048 exports | `exports.py`, API-streamed downloads (research F1), `TimeExportWeek`, existing `sanitize_csv_value` |
| FR-049–FR-057 calendar | `calendar_fetch.py`, `calendar_sync.py`, never-allow extension to the shared fetch helpers, encrypted address |
| FR-058–FR-061 settings and isolation | instance keys, `WorkspaceTimeSetting`, `ProjectTimeSetting`, workspace-scoped lookups everywhere |
| FR-062–FR-063 activity and measurement | `IssueActivity` worklog handlers, `TimesheetActivity`, derived metrics and telemetry (research G2–G3) |

### Risks carried into implementation

| Risk | Mitigation in this plan |
|---|---|
| A new route writes time data without the approved-week check | Single service package; source-scan unit test; route-parity contract test |
| A monetary field reaches a non-entitled viewer through a shared serializer | No money in base serializers; data not loaded for those viewers; recursive key audit over every endpoint |
| A calendar address is used to reach internal systems or leak their responses | Per-hop policy on the pinned fetch; never-contact list that instance configuration cannot override; one undetailed refusal message; zero-contact test set |
| The feed address leaks through an error page or a log line | Redaction before storing excerpts; exception text never logged; secrecy test over responses, stored rows and captured logs |
| Cached report content crosses access levels | Cache key derived from the viewer's current access on every open; scope test with mixed viewers |
| Reports miss the 1.5 s target on cold opens | Covering index and bounded ranges first; benchmark gate; documented rollup fallback |
| Existing notification inbox assumes work items | Inbox query and renderer extended and covered by tests in increment 4 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
