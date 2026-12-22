# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add first-class time tracking to Plane: time entries on work items (server-side timer, manual entry, Time tab), one weekly timesheet per person per workspace, submit → approve/reject with locking, a workspace rate card with a billing-manager flag, scoped and cached reports, monthly billing and payout CSV exports, and ICS calendar suggestions.

The technical approach extends the existing Django/DRF backend (`apps/api`) and the React Router + MobX web app (`apps/web`):

- **Data**: new models in `plane/db/models/time_tracking.py`; two new fields on `Project` (`client_name`, `is_billable_by_default`) and one on `WorkspaceMember` (`is_billing_manager`). The existing `Project.is_time_tracking_enabled` switch and `Project.project_lead` are reused. All changes ship in one `db` migration.
- **Single write path**: every entry write (Time tab, grid cell, timer stop, calendar conversion, CSV import, public API, on-behalf edits) goes through one service, `plane/utils/time_tracking/entries.py`. It locks the owning `Timesheet` row (`SELECT … FOR UPDATE`), checks the week's status, the 1,440-minute daily cap, permissions and the project switch, writes the entry, bumps `Timesheet.version` and queues activity. Approval takes the same lock and compares `expected_version`. Writes and approval are therefore serialised, and a stale approval is refused (FR-032/FR-033/FR-036).
- **Visibility**: one helper module (`plane/utils/time_tracking/access.py`) reuses the existing `visible_issue_q` / restricted-guest rules for row resolution, search, the Time tab and calendar pre-fill. Outsiders get a "not found" that cannot be told apart from a missing item (FR-020). A separate `is_billing_viewer()` check is the only gate for money. Money fields are computed and serialized only for billing viewers, and never sent to anyone else (FR-012/FR-041).
- **Reports**: the database aggregates by (group key, person, project, date). Rates are applied in Python from the rate timelines, with money kept per currency. Results are cached in Redis for 10 minutes under a key made from the report definition and a *visibility key* (the billing tier, or a hash of the viewer's accessible project IDs). A single-flight lock makes concurrent openers share one computation. Viewers with different visibility never share a result (FR-046/FR-047).
- **Exports**: a Celery task reads live approved entries and writes CSV through the existing `sanitize_csv_value`. Plain and Xero-ready layouts are supported. The file is uploaded to S3/MinIO the way `export_task.py` does it and served through a short-lived presigned link. A `TimeExport` record links to the weeks it covers, so a sent export blocks reopening those weeks (FR-037).
- **Calendar**: a Celery beat task runs every 15 minutes, plus *Sync now*. Feeds are fetched with a new calendar-specific policy on top of the existing pinned, rebinding-safe `plane/utils/url_security.py`. Every hop is re-resolved and re-validated. Loopback, link-local, metadata and Plane-infrastructure addresses are always blocked. Private ranges are allowed only for hosts on the workspace list, only on self-managed instances, and only when the instance flag permits it. Fetches are capped at 20 s, 5 MB and 5 redirects. Feeds are parsed with `icalendar` + `recurring-ical-events`, and the stored URL is Fernet-encrypted.
- **Availability**: a new instance configuration key, `IS_TIME_TRACKING_ENABLED`, gates every endpoint through a DRF permission and gates the web UI through the instance config store.
- **Web**: new routes `/:workspaceSlug/time/{timesheet,approvals,reports}`, a Time tab in the work-item detail, a header timer pill, and new settings pages for Time tracking and Billing rates, plus project feature fields. These are backed by MobX stores in `apps/web/store/time-tracking/`, services in `packages/services/src/time-tracking/`, types in `packages/types/src/time-tracking/`, and strings in `packages/i18n` (`time-tracking.json` namespace, all locales).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18) for `apps/api`; TypeScript 5.8 (strict), React 19 for `apps/web` and `packages/*`

**Primary Dependencies**: Django, DRF, drf-spectacular (public API docs), Celery 5.5 + django-celery-beat, django-redis, boto3 (exports storage), cryptography/Fernet (`plane/license/utils/encryption.py`), requests with the existing pinned SSRF-safe client (`plane/utils/url_security.py`). New dependencies: `icalendar` and `recurring-ical-events` (added with `uv add`). Web: MobX 6, React Router, `@makeplane/propel` primitives, `@plane/blocks` composites, `@plane/i18n`, `@plane/services`, `@plane/types`

**Storage**: PostgreSQL (new tables in the `db` app); Redis (report cache, single-flight locks, Sync-now rate limit); S3/MinIO (export files, private ACL, presigned URLs)

**Testing**: pytest + pytest-django in the Docker test stack (`docker-compose-test.yml`; markers `unit`, `contract`, `slow`; factories in `plane/tests/factories.py`); Vitest for new pure TS helpers (duration parsing, week math) in `packages/utils`

**Target Platform**: Linux containers (API, worker, beat); modern browsers for the web app; self-managed and Plane Cloud

**Project Type**: Web application (Django REST backend + React SPA, pnpm/turbo monorepo)

**Performance Goals**: Built-in/saved reports p95 < 1.5 s at 2 M entries per workspace, including 60 concurrent openers of the same report within 5 min (FR-048, SC-007); a timesheet week loads in < 500 ms p95; entry writes < 300 ms p95

**Constraints**: entry duration 1–1,440 min, sum per person per date ≤ 1,440; rates and money never leave the server for non-billing viewers; report freshness ≤ 10 min; calendar fetch ≤ 20 s, ≤ 5 MB, ≤ 5 redirects, excerpt ≤ 2 KB shown as plain text; Sync now at most once per minute per feed; one running timer per person per workspace; ISO weeks starting Monday

**Scale/Scope**: up to 2 M entries per workspace, hundreds of people, tens of projects per person; 8 user stories, 71 FRs; 13 new models, about 35 app endpoints, 4 public-API endpoints, 5 web routes/screens and 3 settings screens

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified template: no principles are defined. In its place, the gates below come from the repository's binding guide, `AGENTS.md`, plus the security posture already shown in recent commits (guest visibility, SSRF pinning, CSV sanitisation).

| # | Gate (source) | Pre-design | Post-design |
|---|---------------|-----------|-------------|
| G1 | Every feature has unit tests in the package's existing framework (AGENTS.md › Testing) | PASS — planned pytest `unit` + `contract` suites, Vitest for TS helpers | PASS — test files listed in Project Structure; permission matrix tests cover SC-005/SC-006 |
| G2 | Strict TypeScript, OxLint, oxfmt (AGENTS.md › Code Style) | PASS | PASS — all new types in `@plane/types`, no `any` in contracts |
| G3 | Internal packages via `workspace:*`, external deps via `catalog:` | PASS | PASS — no new web deps; Vitest added to `packages/utils` via `catalog:` |
| G4 | MobX stores in `apps/web/store/`; primitives from `@makeplane/propel`, composites from `@plane/blocks` subpaths | PASS | PASS — `apps/web/store/time-tracking/*` |
| G5 | Backend deps via uv; `pyproject.toml` + `uv.lock` committed together | PASS — `icalendar`, `recurring-ical-events` via `uv add` | PASS |
| G6 | Migrations generated with `makemigrations`; `migrations_lockfile.txt` regenerated, never hand-edited | PASS | PASS — one `db` migration `0126_time_tracking` (number as generated) |
| G7 | Translations: `en` is the source of truth, every locale has the same keys, `sync:check` passes | PASS | PASS — new `time-tracking.json` namespace, synced via the `translate` skill |
| G8 | COPYRIGHT header on new `.py/.ts/.tsx` files | PASS | PASS |
| G9 | Security posture: no data across workspace/project/guest boundaries; SSRF-safe outbound fetches; CSV formula neutralisation | PASS | PASS — reuses `visible_issue_q`, `pinned_fetch_*`, `sanitize_csv_value` |
| G10 | PRs target `preview` | N/A for planning | N/A |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Internal REST API used by the web app
│   ├── public-api.md    # Public API v1 time-entry endpoints
│   ├── files.md         # CSV import, billing/payout export file formats
│   └── web-ui.md        # Routes, stores, components, i18n namespace
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml / uv.lock                       # + icalendar, recurring-ical-events
├── migrations_lockfile.txt                        # regenerated by makemigrations
└── plane/
    ├── db/
    │   ├── models/
    │   │   ├── time_tracking.py                   # NEW: TimeEntry, Timesheet, TimesheetRow, RunningTimer,
    │   │   │                                      #      TimesheetActivity, MemberRate, WorkspaceTimeTrackingSetting,
    │   │   │                                      #      TimeReport, TimeExport, TimeExportWeek, CalendarFeed,
    │   │   │                                      #      CalendarSuggestion, WorkspaceTimeTrackingMemberState
    │   │   ├── project.py                         # + client_name, is_billable_by_default
    │   │   ├── workspace.py                       # + WorkspaceMember.is_billing_manager
    │   │   └── __init__.py                        # export new models
    │   └── migrations/0126_time_tracking.py       # generated
    ├── utils/
    │   ├── time_tracking/                         # NEW domain services (no HTTP)
    │   │   ├── access.py                          # can_view_issue, resolve_work_item_ref, is_billing_viewer,
    │   │   │                                      #   accessible_project_ids, visibility_key
    │   │   ├── duration.py                        # parse "1h 30m" / "1.5" / "90m" / "90"; round_up(increment)
    │   │   ├── weeks.py                           # iso week start, user "today" from user_timezone
    │   │   ├── entries.py                         # create/update/delete entry, cell upsert, timer start/stop
    │   │   ├── approval.py                        # route_approver, submit, approve(expected_version), reject,
    │   │   │                                      #   reopen, reroute_on_access_loss
    │   │   ├── rates.py                           # effective rate timelines, value/cost per entry, Decimal math
    │   │   ├── reports.py                         # definitions, aggregation, cache + single-flight
    │   │   ├── exports.py                         # billing/payout row builders (plain, xero)
    │   │   ├── csv_import.py                      # week CSV import (per-line validation)
    │   │   ├── calendar_fetch.py                  # calendar SSRF policy over url_security (always-block set,
    │   │   │                                      #   private allowlist, infra deny list), caps
    │   │   ├── calendar_sync.py                   # ICS parse, recurrence expansion, suggestion upsert
    │   │   └── errors.py                          # TimeTrackingError(code, http_status)
    │   ├── url_security.py                        # + optional per-IP policy callback (backwards compatible)
    │   ├── ip_address.py                          # + is_always_blocked_ip() (loopback/link-local/metadata/...)
    │   └── instance_config_variables/core.py      # + IS_TIME_TRACKING_ENABLED, CALENDAR_PRIVATE_HOSTS_ENABLED
    ├── app/
    │   ├── permissions/time_tracking.py           # TimeTrackingEnabledPermission, BillingViewerPermission
    │   ├── serializers/time_tracking.py           # entry (with/without money), timesheet, approval card, rates,
    │   │                                          #   settings, report, export, feed, suggestion
    │   ├── views/time_tracking/                   # NEW
    │   │   ├── entry.py  timer.py  timesheet.py  approval.py  rate.py
    │   │   ├── settings.py  report.py  export.py  calendar.py
    │   └── urls/time_tracking.py                  # NEW, included from app/urls/__init__.py
    ├── api/
    │   ├── serializers/time_entry.py              # NEW public serializers
    │   ├── views/time_entry.py                    # NEW list/create/update/delete (source="api")
    │   └── urls/work_item.py                      # + .../work-items/<issue_id>/time-entries/
    ├── bgtasks/
    │   ├── time_tracking_activity_task.py         # week activity + work-item activity, notifications/emails
    │   ├── time_export_task.py                    # build CSV, upload, presign, notify requester
    │   └── calendar_sync_task.py                  # per-feed sync + beat fan-out (every 15 min)
    ├── celery.py                                  # + beat entry for calendar fan-out
    ├── app/views/issue/base.py, api/views/issue.py,
    │   app/views/project/base.py, api/views/project.py # refuse delete when approved time exists
    ├── app/views/workspace/member.py,
    │   app/views/project/member.py                # timer/feed cleanup + re-route on member removal
    └── tests/
        ├── unit/time_tracking/                    # duration, weeks, rates, routing, calendar policy, ics,
        │                                          #   csv sanitising, report visibility key
        └── contract/
            ├── app/test_time_*_app.py             # entries, timesheet, approval, locking race, rates,
            │                                      #   reports scope, exports, calendar, settings, flag
            └── api/test_time_entries_api.py       # parity with app rules (FR-013)

apps/web/
├── app/routes/core.ts                             # + time/* routes, settings routes
├── app/(all)/[workspaceSlug]/(projects)/time/     # NEW layout + timesheet/approvals/reports pages
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/, billing-rates/
├── components/time-tracking/                      # NEW timesheet grid, add-row, cell, timer pill, stop-timer modal,
│                                                  #   time tab, approval card, rate card, report builder,
│                                                  #   export dialog, calendar panel, suggestion chip
├── components/project/settings/features-list.tsx  # + client name, billable by default fields
├── components/issues/issue-detail/...             # + Time tab + header timer button
├── services/  → uses @plane/services
└── store/time-tracking/                           # NEW timer, timesheet, approvals, rates, reports, exports,
                                                   #   calendar, settings stores (registered in root.store.ts)

packages/
├── types/src/time-tracking/                       # NEW TS types for every contract
├── services/src/time-tracking/                    # NEW API service classes (+ vitest tests)
├── utils/src/time-tracking/                       # NEW duration parser/formatter, week helpers (+ vitest)
├── constants/src/time-tracking.ts                 # NEW enums (sources, statuses, rounding, group-by)
└── i18n/src/locales/<lang>/time-tracking.json     # NEW namespace in every locale

apps/admin/                                        # + instance toggles (time tracking, calendar private hosts)
```

**Structure Decision**: Use the existing web-application layout of the monorepo. Backend models go in the shared `db` app, as every Plane model does. HTTP views split between `plane/app` (web app) and `plane/api` (public API v1). Domain rules sit in a new HTTP-free package, `plane/utils/time_tracking/`, so both API surfaces, Celery tasks and CSV import share one write path. On the frontend, routes and components live in `apps/web`, MobX stores in `apps/web/store`, and shared types, services, utils, constants and strings in their existing packages.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
