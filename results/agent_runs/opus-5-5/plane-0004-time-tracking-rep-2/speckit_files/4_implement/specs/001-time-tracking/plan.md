# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This adds native time tracking to Plane:

- worklogs on work items, through a server-side timer, manual entries and a Time tab
- a weekly timesheet per person per workspace
- submit and approve with version-checked locking
- a private rate card
- scope-aware reports with a 10-minute shared result cache
- billing and payout CSV exports built from approved time
- optional ICS calendar suggestions fetched through Plane's existing SSRF-safe, IP-pinned HTTP client

The approach extends the existing Django/DRF API and Next/React-Router web app; it adds no new services:

- **Data**: new models in `plane.db` (one migration), plus small fields on `Project` and `WorkspaceMember`.
- **Rules**: one domain package (`plane/utils/time_tracking/`) that every channel (app, public API, CSV import, calendar conversion, timer) goes through.
- **Concurrency**: the `Timesheet` row is the lock for writes against approval.
- **Valuation**: resolved rate foreign keys on entries make it a simple join at 2 million rows.
- **Infrastructure reused**: Redis report caching keyed by access scope, Celery beat for calendar syncs and exports, and the existing notification, email, S3 and instance-configuration machinery.
- **Frontend**: MobX stores, services, pages and settings in `apps/web`, a God-mode page in `apps/admin`, and a new `time-tracking` i18n namespace.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`). TypeScript in strict mode (`apps/web`, `apps/admin`, `packages/*`), Node 22.

**Primary Dependencies**:

- Backend:
  - Django 5.2
  - Django REST Framework 3.18
  - Celery 5.5 + django-celery-beat
  - django-redis
  - requests, through `plane.utils.url_security` (`pinned_fetch` and redirect validation)
  - cryptography (Fernet, through `plane.license.utils.encryption`)
  - boto3 / django-storages (`S3Storage`)
  - **new**: `icalendar` and `recurring-ical-events`, added with `uv add` (research §R13)
- Frontend:
  - React with React Router (`apps/web/app/routes/core.ts`)
  - MobX stores
  - `@makeplane/propel` primitives
  - `@plane/blocks` composites
  - `@plane/i18n`, `@plane/types`, `@plane/constants`, `@plane/utils`

**Storage**: PostgreSQL holds the new tables listed in [data-model.md](./data-model.md). Redis holds the report result cache, the calendar sync locks and the Celery broker. S3/MinIO holds export files under `time-exports/`.

**Testing**:

- pytest + pytest-django in `docker-compose-test.yml`, with markers `unit`, `contract` and `slow`.
- Vitest for `packages/utils`. This package has no test runner yet, so it gets one following `packages/services`.
- `apps/web` has no test runner, so the UI is checked with the manual scenarios in [quickstart.md](./quickstart.md) plus `pnpm check`.

**Target Platform**: Linux containers (API, worker and beat), modern browsers, and both Plane Cloud and self-managed (FR-067).

**Project Type**: A web application inside the existing monorepo: a Django API plus React web and admin apps.

**Performance Goals**:

- Built-in and saved reports open within 1.5 s at p95 with 2 million entries per workspace, including about 60 same-scope viewers in a few minutes (FR-046, SC-002).
- A person can log time in under 10 s (SC-001).
- The timesheet grid loads with a single request.

**Constraints**:

- Rates and amounts never reach non-finance roles (FR-052).
- Every write channel follows the same lock (FR-029, FR-036).
- Calendar fetches are limited to http(s), 20 s, 5 MB and 5 redirects, with IP pinning on every hop. The internal allowlist requires both host and IP to match (FR-058, FR-059).
- One manual sync per minute.
- Every user-facing string is in all 22 locales (FR-068).

**Scale/Scope**:

- Up to 2 million time entries per workspace.
- 8 user stories and 68 FRs.
- About 13 new tables.
- About 40 app endpoints and 6 public-API endpoints.
- About 7 web pages and settings pages, plus 1 admin page.

All Technical Context items are resolved. No NEEDS CLARIFICATION items remain; the decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified template, with placeholder principles only. Per research §R24, the binding repository rules in `AGENTS.md` are used as the effective gates.

| Gate (source: AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|
| Use the existing languages, frameworks and structure | ✅ | ✅ | Models in `plane.db`. Views and URLs in `plane.app` and `plane.api`. Tasks in `plane.bgtasks`. Web stores in `apps/web/store/`. Pages through `apps/web/app/routes/core.ts`. Admin page in `apps/admin`. No new services. |
| TypeScript strict; all files typed | ✅ | ✅ | New types in `packages/types/src/time-tracking/`. Stores and services are fully typed. |
| `workspace:*` for internal deps, `catalog:` for external | ✅ | ✅ | Vitest gets added to `packages/utils` as `catalog:`. No new external frontend deps. |
| State: MobX stores in the app's `store/`; shared-state only when cross-app | ✅ | ✅ | `apps/web/store/time-tracking/*` (web only). The admin uses the existing instance store. |
| Components: propel primitives, `@plane/blocks` composites via subpath imports | ✅ | ✅ | Toasts, empty state (`worklog` asset) and modals come from these packages. |
| All features require unit tests in each package's framework | ✅ | ✅ | pytest unit and contract tests per story, race and latency `slow` tests, Vitest for the parser and rounding (§R23). |
| Backend deps via uv; commit `pyproject.toml` + `uv.lock` | ✅ | ✅ | `uv add icalendar==<x> recurring-ical-events==<y>`. |
| Migrations via `makemigrations`; commit `migrations_lockfile.txt` | ✅ | ✅ | Single migration `db/0126_time_tracking`. The lockfile is regenerated by the command. |
| Translations: `en` is the source; same keys in every locale; `sync:check` | ✅ | ✅ | New `time-tracking` namespace registered in `namespaces.ts`, using the `translate` skill. |
| COPYRIGHT header on new `.py`, `.ts`, `.tsx` | ✅ | ✅ | Required on every new file (listed in Project Structure). |
| Error handling: try/except with proper types, log errors | ✅ | ✅ | Domain errors are typed exceptions (`TimeTrackingDisabled`, `TimesheetLocked`, `TimesheetChanged`, `WorkItemNotAccessible`) mapped to codes in one place. Tasks use `log_exception`. |
| Security: no regression of existing scope checks (repo has extensive scope contract tests) | ✅ | ✅ | Generic 404 resolver, money key scan, SSRF tests and an approver scope test (§R5, §R8, §R12). |

**Result**: PASS. No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Web-app REST endpoints (/api/workspaces/{slug}/time-tracking/…)
│   ├── public-api.md    # Public API v1 time-entry endpoints
│   ├── export-formats.md# Billing/Xero/payout CSVs and week-import CSV
│   └── ui.md            # Routes, surfaces, visibility, error states
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + icalendar, recurring-ical-events
├── migrations_lockfile.txt                      # regenerated (db: 0126_time_tracking)
├── templates/emails/time_tracking/              # timesheet_submitted|approved|rejected.html, time_export_ready.html
└── plane/
    ├── celery.py                                # + beat: calendar sync (*/15), export expiry (daily)
    ├── db/
    │   ├── models/time_tracking.py              # WorkspaceTimeSetting, Timesheet, TimesheetRow, TimeEntry,
    │   │                                        #   RunningTimer, TimesheetActivity, MemberRate, RateAuditLog,
    │   │                                        #   SavedTimeReport, TimeExport, TimeExportEntry,
    │   │                                        #   CalendarFeed, CalendarSuggestion
    │   ├── models/project.py                    # + client_name, is_billable_by_default
    │   ├── models/workspace.py                  # + WorkspaceMember.is_billing_manager
    │   ├── models/__init__.py                   # exports
    │   └── migrations/0126_time_tracking.py
    ├── utils/
    │   ├── time_tracking/
    │   │   ├── __init__.py
    │   │   ├── errors.py                        # typed domain exceptions → error codes
    │   │   ├── feature.py                       # instance flag + allowlist getters (Cloud ⇒ empty)
    │   │   ├── access.py                        # can_open_issue, can_view_money, resolve_work_item_reference, recent items
    │   │   ├── weeks.py                         # week_start, user-local today/date
    │   │   ├── rounding.py
    │   │   ├── entries.py                       # create/update/delete/cell upsert under Timesheet lock
    │   │   ├── timer.py                         # start/stop/discard/switch
    │   │   ├── approval.py                      # resolve_approver, submit/approve/reject/reopen/bulk
    │   │   ├── rates.py                         # rate CRUD + set-based re-resolution
    │   │   ├── reports.py                       # definitions, scope, aggregation, cache
    │   │   ├── exports.py                       # row builders (plain, xero, payout), file naming
    │   │   ├── csv_import.py
    │   │   ├── guards.py                        # assert_issue_deletable
    │   │   ├── calendar_fetch.py                # per-hop host∧IP allowlist over url_security
    │   │   └── ics.py                           # parse/expand/filter, identifier pre-fill
    │   ├── url_security.py                      # expose fetch_validated_hop (public alias)
    │   └── instance_config_variables/core.py    # + time_tracking_config_variables
    ├── app/
    │   ├── permissions/time_tracking.py         # TimeTrackingFeatureEnabled, IsBillingManagerOrAdmin
    │   ├── serializers/time_tracking.py         # hours-only and *Money serializers (separate classes)
    │   ├── views/time_tracking/                 # settings.py, entry.py, timer.py, timesheet.py, approval.py,
    │   │                                        #   rate.py, report.py, export.py, calendar.py
    │   ├── views/issue/base.py                  # destroy + bulk delete → guards.assert_issue_deletable
    │   ├── views/workspace/member.py            # billing-manager toggle
    │   └── urls/time_tracking.py                # registered in app/urls/__init__.py
    ├── api/
    │   ├── serializers/time_entry.py
    │   ├── views/time_entry.py                  # + issue delete guard in views/issue.py
    │   └── urls/time_entry.py                   # registered in api/urls/__init__.py
    ├── license/api/views/{instance,configuration}.py  # expose flag; refuse allowlist edits on Cloud
    ├── bgtasks/
    │   ├── issue_activities_task.py             # + time_entry.activity.* handlers
    │   ├── time_tracking_calendar_task.py       # schedule_calendar_syncs, sync_calendar_feed
    │   ├── time_tracking_export_task.py         # generate_time_export, expire_time_exports
    │   └── time_tracking_notification_task.py   # in-app + email (hours only)
    ├── db/management/commands/seed_time_tracking_benchmark.py
    └── tests/
        ├── unit/utils/test_time_{rounding,weeks,approver_routing,rates,report_scope,export_rows,csv_import,ics}.py
        ├── unit/bg_tasks/test_time_calendar_{fetch,sync}.py, test_time_export_task.py
        ├── contract/app/test_time_{entries,timer,timesheet,resolution,approval,locking,rates,
        │                          money_privacy,reports,exports,calendar,settings,feature_flag}_app.py
        ├── contract/api/test_time_entries.py, test_time_entries_parity.py
        └── contract/app/test_time_approval_race_app.py   # @pytest.mark.slow (+ report latency)

apps/web/
├── app/routes/core.ts                           # + time/* routes, settings/time-tracking, settings/billing-rates,
│                                                #   project features/time-tracking
├── app/(all)/[workspaceSlug]/(projects)/time/   # layout.tsx, header.tsx, timesheet/, approvals/, reports/,
│                                                #   reports/[reportId]/, exports/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/{time-tracking,billing-rates}/page.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/page.tsx
├── components/time-tracking/                    # time-tab/, log-time-modal/, timer/, timesheet-grid/, add-row/,
│                                                #   approvals/, reports/, exports/, rate-card/, calendar-panel/,
│                                                #   settings/
├── components/issues/issue-detail/issue-activity/{root,activity-tabs}.tsx  # + "time" tab
├── components/workspace/sidebar/helper.tsx      # + Time icon
├── components/workspace-notifications/notification-card/…  # timesheet/calendar_feed/time_export variants
├── store/time-tracking/                         # time-entry, timer, timesheet, approval, rate-card, report,
│                                                #   export, calendar-feed stores
├── store/root.store.ts                          # register + reset
├── hooks/store/use-time-*.ts
└── services/time-tracking/*.service.ts          # extend APIService

apps/admin/
├── app/(all)/(dashboard)/time-tracking/{page,form}.tsx
├── app/routes.ts                                # + route
└── hooks/use-sidebar-menu/core.ts               # + menu key

packages/
├── types/src/time-tracking/*.ts                 # + IProject fields, IInstanceConfig.is_time_tracking_enabled,
│                                                #   TWorkspaceSettingsTabs, TProjectSettingsTabs
├── constants/src/{workspace.ts, settings/workspace.ts, settings/project.ts, time-tracking.ts}
├── utils/src/time-tracking.ts (+ .test.ts)      # parseDurationInput, roundUpMinutes, week helpers; vitest setup
└── i18n/src/locales/<22 locales>/time-tracking.json ; i18n/src/constants/namespaces.ts
```

**Structure Decision**: The feature uses the monorepo's existing web-application layout: a Django backend in `apps/api` and React frontends in `apps/web` and `apps/admin`, with shared types, constants, utils and i18n in `packages/*`. No new app or package is created. Backend domain rules sit in one module, `apps/api/plane/utils/time_tracking/`, so the app API, public API, Celery tasks and CSV import share one implementation of access, locking, rounding and valuation.

## Phase 0: Research (complete)

See [research.md](./research.md). The main decisions:

- **R2**: The `Timesheet` row lock plus a `version` gives safe concurrent approval.
- **R5**: One resolver returns a generic 404 for every failure.
- **R6**: Approver routing skips the submitter.
- **R7**: Resolved rate foreign keys on entries make valuation fast.
- **R8**: Separate money serializers and an automated key scan enforce privacy.
- **R9**: The report cache is keyed by definition hash plus access-scope hash.
- **R10**: A dedicated `TimeExport` model, with presigned URLs issued per request.
- **R12**: Calendar fetch checks every hop with the host AND the IP allowlist, built on `url_security`.
- **R13**: `icalendar` plus `recurring-ical-events`.
- **R16**: Instance configuration keys, with the Cloud allowlist forced empty.
- **R24**: AGENTS.md serves as the effective constitution.

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, constraints, indexes, the state machine and validation rules.
- [contracts/app-api.md](./contracts/app-api.md): web-app endpoints, error codes and money-field visibility.
- [contracts/public-api.md](./contracts/public-api.md): public API v1 time entries, with parity to the app.
- [contracts/export-formats.md](./contracts/export-formats.md): billing, Xero and payout CSVs, plus the week-import CSV.
- [contracts/ui.md](./contracts/ui.md): routes, surfaces, visibility and error states.
- [quickstart.md](./quickstart.md): automated checks and per-story validation scenarios.

**Post-design Constitution Check**: PASS (table above, "Post-design" column).

### Implementation order (input for `/speckit-tasks`)

1. Foundation:
   - models, migration and instance config keys
   - the feature flag permission
   - `access`, `weeks` and `rounding`
   - project and member fields
   - i18n namespace scaffold
2. US1: entries service, Time tab endpoints, timer, activity, work-item delete guard; web Time tab, modal, timer and header pill.
3. US2: timesheet grid, rows, cell upsert, resolver, recent items, CSV import; web timesheet page.
4. US3: approval routing, submit, approve, reject, reopen and bulk, version locking, notifications and email; web Approvals.
5. US4: rate card, audit, re-resolution, money serializers, billing-manager flag, privacy key scan; web Billing rates.
6. US5: reports, scope, cache, saved reports, benchmark seed and latency test; web Reports.
7. US6: exports task, formats, download and mark-sent; web Exports.
8. US7: calendar fetch, ICS, sync beat, rate limit and pause; web Calendar panel.
9. US8 and polish: workspace and project settings pages, the admin page, all locales, `pnpm check`, and the full test suite.

### Known limitations (to review in `/speckit-tasks`)

- Deleting a project or workspace isn't blocked by approved time; the entries are removed with it (research §R20).
- The public API v1 returns hours only, even for billing managers (research §R8).
- Time tracking has no in-app realtime push. The timer converges by polling on focus and every 60 s (research §R19).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to record.
