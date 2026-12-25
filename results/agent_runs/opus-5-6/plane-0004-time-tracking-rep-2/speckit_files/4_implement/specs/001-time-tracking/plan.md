# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

People log time on work items, submit one weekly timesheet, and have it approved by an eligible person. Approved time feeds reports and billing or payout exports. Money is visible only to billing managers and workspace admins.

The feature extends the existing Django API and React web app. All rules live in one Python package, `plane/utils/time_tracking/`, used by the web API, public API and background tasks, so no route can skip a rule. Four mechanisms carry most of the risk:

1. **The week row is the lock.** Every entry write locks the week and raises its version. Approval succeeds only for the version the approver was shown ([R3](./research.md#r3-consistency-the-week-row-is-the-lock)).
2. **Deletion goes through one guarded function**, because Plane's soft-delete cascade would otherwise remove approved time ([R4](./research.md#r4-deletion-of-work-items-and-projects)).
3. **Money has its own tables, serializers and endpoints**, because existing member and project serializers expose every column ([R8](./research.md#r8-money-confidentiality)).
4. **Calendar feeds use the existing pinned HTTP client** with a stricter per-hop address policy and no logging of request errors ([R12](./research.md#r12-calendar-fetching)).

## Technical Context

**Language/Version**: Python 3.12 (API); TypeScript, strict mode (web)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, drf-spectacular; React, React Router, MobX, SWR, `@makeplane/propel`, `@plane/blocks`. **New**: `icalendar` 7.3.3 and `recurring-ical-events` 3.10.3 (API only). No new frontend runtime dependency.

**Storage**: PostgreSQL (15 in the test stack); Redis/Valkey for report results; S3 or MinIO for export files

**Testing**: pytest in Docker (`unit` and `contract` markers); vitest in `packages/blocks`, `packages/services` and, newly, `packages/utils`

**Target Platform**: Linux containers, self-managed and Plane Cloud; current desktop browsers

**Project Type**: Web application in a monorepo (API, web app, instance admin app, shared packages)

**Performance Goals**: 95% of report openings under 1.5 s with 2 million entries and 60 simultaneous viewers (SC-002)

**Constraints**: Entitlement checked on the primary database on every request; no lost or unreviewed change around approval; feed reading limited to 20 s and 5 MB; no secrets or money in logs

**Scale/Scope**: 84 functional requirements, 8 user stories; about 18 new tables, 50 endpoints, 5 pages in a new Time section, 2 settings pages and 1 work item tab; 22 locale directories

No item needs clarification. Choices made without stakeholders are listed under [Items to confirm](./research.md#items-to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| Existing structure and conventions | Pass | Pass: new files sit in existing apps and packages; no new Django app |
| Dependencies through `uv` and the pnpm catalog | Pass | Pass: two Python packages with `uv add`; vitest already in the catalog |
| Generated migrations and lockfile | Pass | Pass: one additive migration per phase |
| Unit tests for all features | Pass | Pass: `apps/web` has no test runner, so testable logic goes in packages that do |
| Strict TypeScript, shared primitives | Pass | Pass |
| Translations in every locale | Pass | Pass: new `time-tracking` namespace, `translate` skill |
| Copyright header on new files | Pass | Pass |
| PRs against `preview` | Pass | Pass: one PR per phase |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1–R17
├── data-model.md
├── quickstart.md              # Validation guide
├── contracts/
│   ├── web-api.md
│   ├── public-api.md
│   ├── export-files.md
│   └── calendar-fetch.md
├── checklists/requirements.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

New files unless marked `(edit)`.

```text
apps/api/
├── pyproject.toml, uv.lock, .env.example, migrations_lockfile.txt      (edit)
├── templates/emails/notifications/time-tracking.html
└── plane/
    ├── db/
    │   ├── models/{worklog,timesheet,time_rate,time_report,time_export,time_calendar}.py
    │   ├── models/__init__.py, models/project.py                       (edit)
    │   ├── migrations/0126_… onwards
    │   └── management/commands/{seed_time_tracking,benchmark_time_reports}.py
    ├── utils/
    │   ├── time_tracking/
    │   │   ├── access.py          # openable items, project admin, rate viewer, report scope
    │   │   ├── availability.py    # instance and plan switch
    │   │   ├── errors.py          # one exception type with code and HTTP status
    │   │   ├── durations.py       # parsing and rounding
    │   │   ├── locking.py         # fixed lock order
    │   │   ├── worklogs.py        # the only writer of Worklog
    │   │   ├── timers.py
    │   │   ├── references.py      # links, identifiers, IDs
    │   │   ├── timesheets.py      # weeks, rows, cells, CSV import
    │   │   ├── approvals.py       # routing and transitions
    │   │   ├── deletion.py        # guarded item and project deletion
    │   │   ├── membership.py      # clean-up on departure and rejoining
    │   │   ├── rates.py
    │   │   ├── reports.py
    │   │   ├── exports.py
    │   │   ├── calendar_fetch.py, calendar_parse.py, calendar_sync.py
    │   │   └── activity.py        # activity, audit log, notifications
    │   ├── url_security.py        # address policy and overall deadline  (edit)
    │   ├── csv_utils.py                                                 (edit)
    │   └── instance_config_variables/core.py                            (edit)
    ├── app/
    │   ├── serializers/time_tracking.py
    │   ├── urls/time_tracking.py, urls/__init__.py (edit)
    │   ├── views/time_tracking/{base,worklog,timer,timesheet,approval,
    │   │                        rate,report,export,calendar,settings}.py
    │   └── views/{issue,intake,project}/base.py, views/workspace/{member,invite,user}.py,
    │       views/{user,notification}/base.py, serializers/project.py   (edit)
    ├── api/
    │   ├── {serializers,urls,views}/worklog.py
    │   └── views/{issue,intake,project}.py                              (edit)
    ├── bgtasks/
    │   ├── time_tracking_{notification,export,calendar,maintenance}_task.py
    │   └── issue_activities_task.py, deletion_task.py                   (edit)
    ├── license/api/views/instance.py, license/bgtasks/telemetry_metrics.py (edit)
    ├── celery.py, settings/common.py                                    (edit)
    └── tests/
        ├── unit/time_tracking/
        └── contract/{app,api}/test_time_tracking_*.py

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/time/
│   ├── layout.tsx, header.tsx, page.tsx            # timesheet
│   └── {approvals,reports,rates,exports}/page.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/
├── app/routes/core.ts                                                   (edit)
├── components/time-tracking/{timer,worklogs,timesheet,approvals,rates,reports,exports,calendar,settings}/
├── components/issues/issue-detail/issue-activity/root.tsx               (edit)
├── components/navigation/top-navigation-root.tsx                        (edit)
├── components/workspace/sidebar/helper.tsx                              (edit)
├── components/workspace-notifications/sidebar/notification-card/        (edit)
├── hooks/store/use-time-tracking.ts
└── store/time-tracking/, store/root.store.ts (edit)

apps/admin/app/(all)/(dashboard)/general/                                (edit: feature switch)

packages/
├── blocks/src/timesheet-grid/        # accessible grid primitive, with tests
├── services/src/time-tracking/       # API clients, with tests
├── utils/src/time-tracking/          # duration and week helpers, with tests
├── types/src/time-tracking.ts
├── constants/src/{time-tracking,workspace}.ts, src/settings/{workspace,project}.ts
└── i18n/src/constants/namespaces.ts (edit), src/locales/*/time-tracking.json

deployments/                          # calendar network variables and docs (edit)
```

**Structure Decision**: Extend `apps/api` and `apps/web` following their current layout. The one addition to convention is the `utils/time_tracking/` package, which exists so that both APIs and the tasks share one implementation. Views never write time-tracking models directly.

## Delivery Phases

Each phase is one reviewable, releasable unit with its own migration, translations and tests. The feature switch stays off by default until phase 3 is complete, then defaults to on.

| Phase | Contents | Stories | Needs |
|---|---|---|---|
| 0. Foundation | Access module, availability, errors, locking, durations, settings and audit log, project fields, activity and notification support, admin switch, empty Time section | – | – |
| 1. Worklogs | Entries, automatic weeks, timer, Time tab, header timer, guarded deletion | US1 | 0 |
| 2. Timesheet | Grid, rows, references, cells, import | US2 | 1 |
| 3. Approval | Confirmed leads, routing, versions, queue, bulk approval, comments, sweep | US3 | 1 (2 for the full page) |
| 4. Rates | Billing profiles, rate card, values on the Time tab, departure clean-up | US4 | 1 |
| 5. Reports | Scopes, query, cache, built-in and saved reports, benchmark | US5 | 3; 4 for money |
| 6. Exports | Generation, files, sent ledger, reopening rule | US6 | 3, 4 |
| 7. Calendar | Fetch policy, parsing, sync, suggestions, conversion | US7 | 2 |
| 8. Public API | v1 worklog endpoints and OpenAPI docs | US8 | 1 |
| 9. Release checks | Confidentiality, keyboard, translation and performance reviews; operator docs | all | all |

Phases 4, 7 and 8 can run in parallel with phase 3. `Timesheet` with its status and version exists from phase 1, so every entry belongs to a week and respects the lock from the start.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001–FR-006 access, confidentiality | `access.py`, `errors.py`, separate money serializers |
| FR-007–FR-016 worklogs, timer | `worklogs.py`, `timers.py`, `durations.py`, Time tab |
| FR-017–FR-022 timesheets | `timesheets.py`, `references.py`, `timesheet-grid` |
| FR-023–FR-040, FR-043 approval | `approvals.py`, `locking.py`, notification task |
| FR-041, FR-042 deletion | `deletion.py`, `deletion_task.py`, protected user keys |
| FR-044–FR-048 rates | `rates.py`, `time_rate.py`, audit log |
| FR-049–FR-055 reports | `reports.py` |
| FR-056–FR-065 exports | `exports.py`, `TimeExportSentEntry` |
| FR-066–FR-077 calendar | `calendar_*.py`, `url_security.py`, `membership.py` |
| FR-078–FR-084 settings, API, activity, metrics, i18n | Settings views, `api/views/worklog.py`, `activity.py`, telemetry, locales |

## Test Strategy

- **Permission matrix**: One parametrized contract test covers every endpoint for non-member, guest (restricted and not), member, lead, project admin, billing manager and workspace admin. It fails if a time-tracking route is missing from the table.
- **Money scan**: The same requests are repeated for people who are not rate viewers, and their responses, notifications, emails and activity are searched for money keys and for distinctive seeded amounts.
- **Identical refusals**: Missing, other-workspace and hidden references are compared byte for byte.
- **Concurrency**: Real transactions with threads, for the races listed in [quickstart.md](./quickstart.md#concurrency).
- **Deletion**: Each route in R4, sub-items, bulk deletion, and a run of `hard_delete` afterwards.
- **Calendar**: The address table in the contract, redirects at each hop, changing DNS answers, compressed bombs, endless recurrences, and log capture searched for the secret.
- **Existing behaviour**: `test_url_security.py`, `test_ssrf_advisories.py`, notification and deletion tests must pass unchanged.

## Main Risks

| Risk | Mitigation |
|---|---|
| A new deletion path bypasses the guard | Cascade task skips time rows; a test lists the known deletion call sites |
| Uncached reports miss the target at 2 million entries | Benchmark in phase 5, before exports depend on the query; rollup fallback defined |
| Most weeks go to workspace admins at launch because leads are unconfirmed | Bulk confirmation, a prompt for admins when turning the feature on, and the reason shown to owners |
| Calendar tasks occupy the shared worker | Bounded batches and hard task limits; operators can add workers |
| Changing the shared HTTP client affects webhooks or link previews | New arguments are optional; existing tests are kept |
| Design partners expect behaviour changed by D1, D3, D4, D9 | Confirm before phase 3 (D3, D4), phase 4 (D1) and phase 7 (D9) |

## Complexity Tracking

No violations to justify.
