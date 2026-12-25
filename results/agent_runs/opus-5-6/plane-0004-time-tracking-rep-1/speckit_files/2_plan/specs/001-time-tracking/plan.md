# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

People log time on work items by timer, by hand, in a weekly grid, from calendar suggestions or through the public API. Weeks are submitted, routed to an approver and locked. Finance viewers keep private rates and produce billing and payout files; everyone else gets hours-only reports for projects they can access.

The approach is new tables beside the existing ones, a single rule layer in `plane/utils/time_tracking/` used by every route, and new screens in the web and admin apps. Four mechanisms carry the hard requirements:

1. **Versioned week lock**: each entry write and each approval locks the timesheet row; approval must name the version that was displayed.
2. **Money kept apart**: separate tables, serializers and cache shards, chosen from the caller's current status.
3. **Report snapshots split by project**: computed once per 10 minutes, assembled per viewer from current access.
4. **Stricter outbound policy for calendars** on top of the existing pinned-IP client.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript in strict mode, React with React Router (`apps/web`, `apps/admin`)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, drf-spectacular; MobX, SWR, react-hook-form, `@makeplane/propel`, `@plane/blocks`, `@tanstack/react-table`, recharts. **New**: `icalendar==7.3.3`, `recurring-ical-events==3.10.3` (API); Vitest from the existing catalog for `@plane/utils`

**Storage**: PostgreSQL 15 (18 new tables, no changes to existing tables; export files stored as binary columns); Redis/Valkey through Django's cache for report snapshots

**Testing**: pytest (`unit`, `contract`) in `docker-compose-test.yml`; Vitest for pure TypeScript logic

**Target Platform**: Linux containers, self-managed and Plane Cloud; current desktop and mobile browsers

**Project Type**: Web application in a pnpm/Turborepo monorepo: Django API plus React apps

**Performance Goals**: 95% of report openings under 1.5 s with 2 million entries and 60 differing viewers in five minutes (SC-005). Logging time takes under 10 seconds for a person (SC-001)

**Constraints**: Access changes effective on the next request; no rate-derived data to non-finance viewers; no unreviewed change in an approved week; calendar reads limited to 5 redirects, 20 s and 5 MB in total; no calendar address in logs

**Scale/Scope**: 78 functional requirements, 8 user stories, about 45 endpoints, 5 background tasks, about 12 web screens or panels, 1 admin page, all 22 locales

No unknowns remain; see [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's own rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Existing languages, frameworks and folder structure | Pass | Pass: no new app, service or package |
| Dependencies declared through uv or the pnpm catalog | Pass | Pass: two Python libraries, justified in research §12 |
| Migrations generated, lockfile committed | Pass | Pass: one migration, `0126_time_tracking` |
| Unit tests for every feature with the package's framework | Pass | Pass: `packages/utils` has no runner and gains Vitest, as used in four other workspaces |
| Strings in all locales, `sync:check` passes | Pass | Pass: planned per story |
| Copyright header on new `.py`, `.ts`, `.tsx` files | Pass | Pass |
| MobX stores in the app's `store/`; components from propel and blocks | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── spec.md
├── plan.md                        # This file
├── research.md                    # Decisions and findings
├── data-model.md                  # Tables, rules, state transitions
├── quickstart.md                  # How to validate
├── contracts/
│   ├── access-matrix.md           # Who may do what
│   ├── app-api.md                 # Web app endpoints and error codes
│   ├── public-api.openapi.yaml    # Public API additions
│   ├── files.md                   # CSV import, billing and payout files
│   └── events.md                  # Activity, notifications, tasks, measures
├── checklists/
└── tasks.md                       # Created by /speckit-tasks
```

### Source Code (repository root)

`+` = new, `~` = changed.

```text
apps/api/
├── pyproject.toml, uv.lock                          ~ calendar libraries
├── templates/emails/notifications/                  + time_tracking.html
└── plane/
    ├── db/models/time_tracking/                     + entry, timesheet, settings, rate, report, export, calendar, metric
    ├── db/migrations/0126_time_tracking.py          + (and migrations_lockfile.txt ~)
    ├── db/management/commands/seed_time_entries.py  + benchmark data, DEBUG only
    ├── utils/time_tracking/                         + the shared rules
    │   ├── access.py          # availability, openable_issues, finance viewer, visible projects
    │   ├── errors.py          # TimeTrackingError(code, status)
    │   ├── duration.py        # parsing, rounding, person's day and week
    │   ├── references.py      # link / identifier / ID → openable work item
    │   ├── entries.py         # create, update, move, delete, set cell
    │   ├── timer.py
    │   ├── timesheets.py      # locking, version, submit, approve, reject, reopen
    │   ├── routing.py         # main project, eligibility, route
    │   ├── deletion.py        # guard_time_before_delete, impact
    │   ├── csv_import.py
    │   ├── rates.py           # lookup, amounts, audit
    │   ├── reports.py         # definition, snapshot SQL, shards, assembly
    │   ├── exports.py         # selection, file writing, mark sent
    │   ├── calendar_fetch.py  # policy, limits, scrubbing
    │   ├── calendar_sync.py   # parsing, suggestions, conversion
    │   ├── members.py         # effects of leaving
    │   └── notify.py, metrics.py
    ├── utils/url_security.py, ip_address.py         ~ never-allow set, whole-chain limits, hop information
    ├── utils/instance_config_variables/core.py      ~ two keys
    ├── app/{views,serializers,urls}/                + time_tracking modules
    ├── app/views/{issue,intake,project}/base.py     ~ deletion guard
    ├── app/views/{workspace,project}/member.py, app/views/user/base.py, app/views/project/base.py
    │                                                ~ leaving and re-routing hooks
    ├── app/views/notification/base.py               ~ list new kinds
    ├── api/{views,serializers,urls}/time_entry.py   + public API
    ├── api/views/{issue,intake,project,member}.py   ~ deletion guard, re-routing hook
    ├── bgtasks/time_tracking_task.py                + export, re-route, email
    ├── bgtasks/calendar_sync_task.py                +
    ├── bgtasks/issue_activities_task.py             ~ time_entry activity types
    ├── celery.py, settings/common.py                ~ schedule, imports
    ├── middleware/logger.py                         ~ omit bodies when the view asks
    ├── license/api/views/{instance,configuration}.py ~ flag, validation
    ├── license/bgtasks/telemetry_metrics.py         ~ measures
    └── tests/{unit/utils,unit/bg_tasks,contract/app,contract/api}/ + test_time_tracking_*.py

apps/web/
├── app/routes/core.ts                               ~
├── app/(all)/[workspaceSlug]/(projects)/time-tracking/
│                                                    + timesheet, timesheets/[id], approvals, reports, reports/[id], rates, exports, exports/[id]
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/                       +
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/     +
├── components/time-tracking/                        + timer, time-tab, timesheet, approvals, reports, rates, exports, calendar
├── components/navigation/top-navigation-root.tsx    ~ running timer
├── components/issues/issue-detail/issue-activity/   ~ Time tab, time_entry activity
├── components/issues/delete-issue-modal.tsx and bulk/project delete dialogs ~ warning
├── components/workspace-notifications/              ~ new kinds
├── services/time-tracking/                          +
├── store/time-tracking/ , store/root.store.ts       + ~
└── hooks/store/use-time-tracking.ts                 +

apps/admin/app/(all)/(dashboard)/time-tracking/      + on/off, internal calendar servers
packages/types/src/time-tracking/                    +
packages/constants/src/{time-tracking.ts,workspace.ts,settings/*} + ~
packages/utils/src/time-tracking.ts (and test)       + durations, weeks, totals
packages/i18n/src/locales/*/                         ~ all locales
```

**Structure Decision**: Extend the existing monorepo. The only structural addition is `plane/utils/time_tracking/`, since the web API, public API and background tasks must apply identical rules. Business code never queries time tables from a view directly.

## Design Rules

These apply to every task; reviewers should reject code that breaks them.

1. **Access first**: resolve the workspace through `access.py`, then records through querysets already limited to the caller. Never fetch by ID and check afterwards. Refusals to see something use the shared 404.
2. **All entry writes go through `entries.py`**, which locks weeks in ID order. No `.save()`, `.update()` or `bulk_*` on `TimeEntry` elsewhere, except the deletion guard.
3. **Lock order**: timer → issue/project → export → timesheets.
4. **Side effects after commit** (`transaction.on_commit`): activity task, notifications, email. `TimesheetActivity` is written inside the transaction.
5. **Money** only through the finance serializers, and `use_read_replica` stays off for all time-tracking views: a lagging replica would delay access changes.
6. **Secrets**: calendar tasks take IDs; exceptions from fetching are never logged or returned as text.
7. **No column for this feature on `Project` or `WorkspaceMember`**, whose serializers expose all fields.

## Delivery Order

Each step can be released on its own; the project switch and the instance flag control exposure.

| Step | Content | Stories |
|---|---|---|
| 0. Foundation | Models, migration, instance flag, `access`, `errors`, `duration`, `references`, locking, log redaction, project switch in settings | – |
| 1. Entries and timer | Time tab, timer, public API, activity, deletion guard | US1 |
| 2. Timesheet | Grid, rows, cells, CSV import | US2 |
| 3. Approval | Routing, submit, approve, reject, reopen, Approvals, notifications, re-routing | US3 |
| 4. Rates | Rate card, profiles, audit log, entry value | US4 |
| 5. Reports | Snapshots, built-in and saved reports, benchmark | US5 |
| 6. Exports | Billing, payout, mark as sent | US6 |
| 7. Calendar | Fetch policy, sync, suggestions, admin server list | US7 |
| 8. Settings and measures | Remaining settings, telemetry, translation review, full access-matrix run | US8 |

Steps 4 and 7 depend only on earlier foundations and may run in parallel with others. The deletion guard belongs in step 1, although approval arrives in step 3, so no release allows time to disappear silently. Settings read by earlier steps (billable default, default approver, rounding) work with their defaults until step 8.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001–005 | `access.py`, finance serializers, [access matrix](./contracts/access-matrix.md) |
| FR-006–016 | `entries.py`, `timer.py`, `duration.py`, Time tab, `api/views/time_entry.py` |
| FR-017–023 | `timesheets.py`, `references.py`, `csv_import.py` |
| FR-024–040 | `timesheets.py`, `routing.py`, `deletion.py`, `TimesheetActivity` |
| FR-041–045 | `rates.py`, `MemberRate`, `MemberTimeProfile`, `TimeAuditLog` |
| FR-046–052 | `reports.py`, `TimeReport` |
| FR-053–061 | `exports.py`, `TimeExport*`, [files](./contracts/files.md) |
| FR-062–073 | `calendar_fetch.py`, `calendar_sync.py`, `CalendarFeed`, `CalendarSuggestion` |
| FR-074–078 | Instance keys, settings models, `metrics.py`, telemetry |

## Risks

| Risk | Response |
|---|---|
| First opening of an all-time report on 2 million entries is slow | Benchmark in step 5 before building report screens; warming task as fallback |
| A new way to delete work items or deactivate members is added later without the hooks | Tests list the known delete routes; the 10-minute sweep repairs approvers and billing managers |
| A cache flush during a freshness period starts a new period early | Accepted: the "as of" time shown stays correct |
| Draft weeks of someone who has left can never be submitted (FR-024 allows only the owner), so those hours cannot be paid | Follows the spec. **Product should confirm**; the workspace admin's workaround is to reactivate the person |
| Rotating `SECRET_KEY` makes stored calendar addresses unreadable | Shown as "reconnect your calendar"; nothing else is affected |
| Operators allow a wide internal range that includes Plane's own services | Admin page explains this and recommends single hosts |

## Complexity Tracking

No constitution violations to justify.
