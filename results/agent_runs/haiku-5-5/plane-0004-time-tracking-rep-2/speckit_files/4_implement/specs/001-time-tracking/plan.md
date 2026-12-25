# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is in [research.md](./research.md); Phase 1 outputs are [data-model.md](./data-model.md), [contracts/app-api.md](./contracts/app-api.md), [contracts/public-api.md](./contracts/public-api.md) and [quickstart.md](./quickstart.md).

## Summary

Add time tracking to Plane: time entries on work items (timer or manual), a per-person weekly timesheet across projects, submit / approve / reject / reopen with locking, calendar (ICS) meeting suggestions, a rate card visible only to billing managers and workspace admins, shared reports, and asynchronous billing and payout exports.

The technical approach extends the existing Django/DRF backend in `apps/api` and the Next.js/MobX web app in `apps/web`. It reuses existing patterns rather than adding new infrastructure: `BaseModel` / `ProjectBaseModel` / `WorkspaceBaseModel` for models, the `plane/app` and `plane/api` view layers for the web-app and public API, Celery tasks in `plane/bgtasks` for asynchronous work (exports, calendar reads, scheduled syncs), the existing notification and email tasks, `validate_url` for calendar SSRF protection, and `encrypt_data` / `decrypt_data` for the stored feed address. The one new backend dependency is an ICS parser (see research.md, R-07).

## Technical Context

**Language/Version**: Python 3.x (Django 5.2.17, DRF 3.18.3) for `apps/api`; TypeScript (strict) with React and MobX for `apps/web`

**Primary Dependencies**: Backend: Django, Django REST Framework, django-filter, Celery 5.5.3 with django_celery_beat, django-redis, cryptography (Fernet), requests with the existing SSRF-safe `validate_url`, openpyxl (already present, not needed for CSV). New: `icalendar` and `recurring-ical-events` for ICS parsing and recurrence expansion (pinned via `uv add`). Frontend: `@makeplane/propel` primitives, `@plane/blocks` composites, `@plane/types`, `@plane/i18n`, MobX stores in `apps/web/store`.

**Storage**: PostgreSQL (new tables, migrations under `apps/api/plane/db/migrations`), Redis (report result cache, 10-minute TTL), existing file storage for export files (S3 or local, via the existing `FileAsset`/storage layer).

**Testing**: pytest in `apps/api` with markers `unit` and `contract` (`plane/tests/unit/...`, `plane/tests/contract/app/...`), run through `docker-compose-test.yml`. Web: the existing test setup of `apps/web`, plus `pnpm check:types` and `pnpm check:lint`.

**Target Platform**: Linux server (self-managed Docker deployment and Plane Cloud), modern browsers for the web app.

**Project Type**: Web application (Django API + Next.js web app + shared TypeScript packages), with a public REST API used by desktop timers.

**Performance Goals**: Log a duration from the Time tab in under 10 s (SC-001); paste-to-row in under 2 s (SC-002); built-in and saved reports under 1.5 s at p95 for up to 2 million entries (SC-004); Monday report open median under 0.5 s with 60 concurrent viewers (SC-011).

**Constraints**: Entries and weeks must be consistent under concurrent edits (timer stop races, approve-while-editing). Money fields must never appear in responses to members or guests (SC-007). Calendar reads must not reach private addresses unless allowlisted; bodies capped at 5 MB; at most 5 redirects; the stored feed URL is encrypted. Report results may be up to 10 minutes stale (FR-050); exports always read current data. The feature is gated by an instance flag (FR-059).

**Scale/Scope**: Workspaces with up to 2 million time entries; 60 simultaneous viewers of one saved report; 15 weeks approved in one action (SC-009). Calendar sync runs for feeds of people who opened the timesheet in the last 7 days, at least every 15 minutes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The file `.specify/memory/constitution.md` is still the unfilled Spec Kit template: its principles and governance are placeholders (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]`, and so on). No ratified principles exist to gate against. The gates below therefore use the repository's own rules in `AGENTS.md` and the project test rules. Recorded as decision R-01 in research.md.

| Gate (source) | Status | Notes |
|---|---|---|
| Constitution principles (constitution.md) | N/A | Template is unfilled; nothing to evaluate. Flagged for the maintainers. |
| Repo commands and style: pnpm/turbo, oxfmt, OxLint, strict TypeScript, `workspace:*` / `catalog:` imports (AGENTS.md) | PASS | The plan uses only existing packages and tooling. |
| Primitives from `@makeplane/propel`; Plane composites in `@plane/blocks` (AGENTS.md) | PASS | New UI uses existing primitives; only Plane-specific composites go in `@plane/blocks`. |
| MobX stores in `apps/web/store`; cross-app stores in `packages/shared-state` (AGENTS.md) | PASS | Time stores live in `apps/web/store/time-tracking/`. No cross-app store is needed in v1. |
| Every feature has unit tests (AGENTS.md) | PASS | Test plan in quickstart.md and tasks (to be written). |
| uv-managed backend deps, commit `pyproject.toml` and `uv.lock` together (AGENTS.md) | PASS with action | Adding `icalendar` and `recurring-ical-events` requires `uv add` and a committed lock. |
| Migrations generated with `makemigrations`; `migrations_lockfile.txt` committed, never hand-edited (AGENTS.md) | PASS with action | Every schema change in data-model.md goes through `makemigrations`. |
| Translations: `en` source; all locales same keys; `sync:check` (AGENTS.md) | PASS with action | All new UI strings go into `packages/i18n` `en` first, then the translate skill is used. |
| New `.py`, `.ts`, `.tsx` files carry the COPYRIGHT header (AGENTS.md) | PASS with action | Applies to every new file listed in Project Structure. |
| Open PRs against `preview` (AGENTS.md) | N/A for this step | Noted for the delivery step. |
| Spec Kit documents keep their names and format (user instruction) | PASS | spec.md, plan.md, research.md, data-model.md, quickstart.md, contracts/ match the Spec Kit templates. |

**Result**: No gate fails. There are no violations, so Complexity Tracking is empty.

**Post-design re-check**: Re-evaluated after Phase 1. The design adds no violations. Two "PASS with action" rows are satisfied by the tasks phase.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R-01..R-14
├── data-model.md            # Phase 1 output: entities, fields, constraints, state machines
├── quickstart.md            # Phase 1 output: runnable validation guide
├── contracts/
│   ├── app-api.md           # Internal web-app API used by apps/web
│   └── public-api.md        # Public /api/v1 API used by desktop timers
├── checklists/
│   └── requirements.md      # Existing spec quality checklist
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created by this step)
```

### Source Code (repository root)

Option 2 applies: a web application with a Django backend and a Next.js frontend.

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── time_tracking.py          # NEW: TimeEntry, Timesheet, TimesheetRow, TimesheetActivity,
│   │   │   │                             #      RunningTimer, CalendarFeed, CalendarSuggestion,
│   │   │   │                             #      MemberRate, SavedReport, TimeExport, TimeExportWeek,
│   │   │   │                             #      WorkspaceTimeTrackingSettings
│   │   │   ├── project.py                # EDIT: billable_by_default, client_name
│   │   │   └── workspace.py              # EDIT: WorkspaceMember.is_billing_manager
│   │   ├── migrations/                   # NEW: generated migration(s) for the app
│   │   └── __init__.py                   # EDIT: export the new models
│   ├── app/
│   │   ├── urls/time_tracking.py         # NEW: internal routes
│   │   └── views/time_tracking/          # NEW package
│   │       ├── entry.py                  #   entries CRUD, timers
│   │       ├── timesheet.py              #   weeks, rows, cells, submit/approve/reject/reopen, CSV import
│   │       ├── calendar.py               #   feed connect, sync now, disconnect, suggestions
│   │       ├── rate.py                   #   rate card (billing managers / admins only)
│   │       ├── report.py                 #   built-in and saved reports
│   │       └── export.py                 #   billing and payout exports, mark as sent
│   ├── app/serializers/time_tracking.py  # NEW: role-aware serializers (money fields only for billing managers / admins)
│   ├── api/
│   │   ├── urls/time_tracking.py         # NEW: public API routes
│   │   ├── views/time_tracking.py        # NEW: public API views (reuse the app services)
│   │   └── serializers/time_tracking.py  # NEW
│   ├── bgtasks/
│   │   ├── time_calendar_sync_task.py    # NEW: scheduled and on-demand calendar reads
│   │   └── time_export_task.py           # NEW: async export generation and expiry email
│   ├── utils/time_tracking/              # NEW: domain services shared by app and api
│   │   ├── __init__.py
│   │   ├── durations.py                  #   parse "1h 30m" / "1.5" / "90m"; rounding; midnight split
│   │   ├── weeks.py                      #   ISO week boundaries in user timezone
│   │   ├── approver.py                   #   approver resolution
│   │   ├── rates.py                      #   rate lookup and valuation (Decimal)
│   │   ├── permissions.py                #   money-visibility and time-tracking feature flag
│   │   ├── locking.py                    #   approved-week guard for entry changes and deletions
│   │   ├── ics.py                        #   ICS parsing, recurrence expansion, suggestion generation
│   │   └── reports.py                    #   aggregate queries and cache keys
│   ├── settings/common.py                # EDIT: TIME_TRACKING_ENABLED flag, calendar settings, beat schedule,
│   │                                     #       CELERY_IMPORTS entries for the new bgtasks
│   └── tests/
│       ├── unit/time_tracking/           # NEW: durations, weeks, approver, rates, ics, locking, permissions
│       └── contract/app/
│           ├── test_time_tracking_money_scope_app.py     # NEW: SC-007 money never leaks
│           ├── test_time_tracking_lock_app.py            # NEW: approved-week lock, reopen rules
│           ├── test_time_tracking_timer_app.py           # NEW: single running timer, first-stop-wins
│           └── test_time_tracking_calendar_scope_app.py  # NEW: SSRF refusal, encrypted storage, host-only display
├── pyproject.toml                        # EDIT: icalendar, recurring-ical-events (uv add)
└── uv.lock                               # EDIT: regenerated

apps/web/
├── app/(all)/[workspaceSlug]/
│   ├── (projects)/time/                  # NEW routes: My timesheet, Approvals, Reports
│   └── (settings)/settings/time-tracking/ # NEW: rate card, workspace time-tracking settings
├── components/time-tracking/             # NEW: timer header, log-time form, entry list, totals bar,
│                                         #      timesheet grid, approvals queue, calendar panel, reports
├── components/issues/.../time-tab.tsx     # NEW: Time tab on the work-item detail / peek
├── store/time-tracking/                  # NEW MobX stores: timer, timesheet, approvals, calendar, reports, rates
└── ...                                   # EDIT: work-item header timer control; workspace header timer indicator;
                                          #       Settings → Members billing-manager toggle; project settings fields

packages/types/src/time-tracking/         # NEW: shared TypeScript types for entries, timesheets, reports, exports
packages/i18n/src/locales/en/time-tracking.json   # NEW source strings (other locales via translate skill)
```

**Structure Decision**: Extend the existing Plane layout. Backend logic lives in `plane/utils/time_tracking/` so that the internal app API and the public API call the same services and enforce the same rules (FR-011, FR-014, FR-017). Views stay thin. Frontend feature code lives in `components/time-tracking/` and `store/time-tracking/`, with routes under the existing workspace route groups. Shared types go in `packages/types`. Nothing is added as a new app or package.

## Complexity Tracking

> No constitution violations to justify.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none) | | |
