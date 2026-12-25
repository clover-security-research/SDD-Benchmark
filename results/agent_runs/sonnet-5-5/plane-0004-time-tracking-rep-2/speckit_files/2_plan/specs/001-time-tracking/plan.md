# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

Add time logging (timer + manual), weekly cross-project timesheets, submit/approve with locking, rate card, reports, billing/payout exports and calendar-feed suggestions to Plane. Approach: a new Django domain in `apps/api` (models in `plane/db/models/time_tracking.py`, internal views under `plane/app/views/time_tracking/`, public API under `plane/api/views/time_entry.py`, Celery tasks in `plane/bgtasks/`), reusing the existing `Project.is_time_tracking_enabled` toggle, `WorkspaceMember`/`ProjectMember` roles, the SSRF-safe `plane.utils.url_security.pinned_fetch_following_redirects`, Fernet `encrypt_data`, the Celery beat schedule and the exporter/asset storage for files. The web app (`apps/web`) gets a Time tab, header timer, timesheet grid, approvals queue, reports and settings, backed by a MobX store and a service class; types go in `packages/types`, strings in `packages/i18n` (all locales, via the `translate` skill). Rate privacy is enforced by one server-side visibility resolver used by every serializer/report/export; approval locking is enforced with row locks and a DB-level guard.

## Technical Context

**Language/Version**: Python 3.12 (Django 4.2-series / DRF 3.18, per `apps/api/pyproject.toml`); TypeScript strict, React + React Router (apps/web), MobX

**Primary Dependencies**: Django REST Framework, Celery 5.5 + django_celery_beat, `requests` via `plane.utils.url_security`, `cryptography` (Fernet), redis cache (`django-redis`), new: `icalendar` + `recurring-ical-events` (feed parsing, RRULE expansion) added via `uv add`; web: `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/types`, `@plane/services`

**Storage**: PostgreSQL (new tables, one migration per app via `makemigrations db -n time_tracking`; lockfile regenerated); Redis for report cache and sync rate-limit; existing S3/MinIO asset storage for export files

**Testing**: pytest (`unit`, `contract` markers) in Docker per `docker-compose-test.yml`; web unit tests with the existing per-package framework (Vitest); i18n `sync:check`

**Target Platform**: Plane Cloud and self-managed (Docker/K8s) — identical behaviour (SC-008)

**Project Type**: Web application (Django API + React web app monorepo)

**Performance Goals**: Report open p95 ≤ 1.5 s at 2M entries; reports ≤ 10 min stale; cell edits < 300 ms

**Constraints**: Rates never reach non-privileged viewers (incl. derived figures); approved data immutable; feed fetch 20 s / 5 MB / 5 redirects; no full feed URL in logs/responses

**Scale/Scope**: ~12 new tables, ~35 endpoints, 6 web surfaces, 2 beat tasks + 2 async tasks

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no formal gates. In their place the plan applies the repository's own rules from `AGENTS.md`, treated as the gates:

| Gate (AGENTS.md) | Status |
|---|---|
| Use existing frameworks/structure (Django app layout, MobX `apps/web/store`, shared packages) | Pass |
| Features require unit tests; backend tests in Docker suite | Pass — tests planned per layer (see Project Structure) |
| Migrations via `makemigrations`, lockfile committed, not hand-edited | Pass |
| Dependencies via `uv add`, `uv.lock` committed | Pass |
| i18n: all locales same keys, `sync:check` | Pass — planned |
| COPYRIGHT header on new `.py/.ts/.tsx` | Pass — planned |
| Propel primitives / `@plane/blocks` for components | Pass |

Post-design re-check: still pass; no complexity violations (see tracking table for one justified item).

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── time-tracking-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── plane/db/models/time_tracking.py        # TimeEntry, RunningTimer, Timesheet, TimesheetRow, TimesheetActivity,
│                                           #   Rate, CalendarFeed, CalendarSuggestion, SavedReport, TimeExport, WorkspaceTimeSettings
├── plane/db/models/{project,workspace}.py  # + client_name, is_billable_by_default; + WorkspaceMember.is_billing_manager
├── plane/db/migrations/0126_time_tracking.py   (generated)
├── plane/utils/time_tracking/
│   ├── parsing.py        # "1h 30m", "1.5", "90m" → minutes; rounding
│   ├── visibility.py     # Viewer scope + rate privilege resolver (single source of truth)
│   ├── routing.py        # approver routing
│   ├── resolver.py       # link/identifier/UUID → work item (neutral errors)
│   ├── rates.py          # rate lookup + snapshot at approval
│   └── reports.py        # aggregate queries + cache keys
├── plane/app/views/time_tracking/          # timer, entries, timesheet, approvals, rates, reports, exports, calendar, settings
├── plane/app/serializers/time_tracking.py
├── plane/app/urls/time_tracking.py         # registered in plane/app/urls/__init__.py
├── plane/api/views/time_entry.py, urls/time_entry.py, serializers/time_entry.py   # public API
├── plane/bgtasks/calendar_sync_task.py     # fetch/parse; beat: every 15 min fan-out
├── plane/bgtasks/time_export_task.py       # billing/payout file generation
├── plane/bgtasks/time_notification_task.py # submit/reject/pause notifications (no rates)
├── plane/celery.py                         # beat entries
└── plane/tests/{unit,contract}/…           # per-module tests

apps/web/
├── services/time-tracking.service.ts
├── store/time-tracking/                    # timer, timesheet, approvals, reports stores
├── app/routes/core.ts (+ routes)           # /:workspaceSlug/timesheet, /approvals, /time-reports; settings pages
├── components/time-tracking/               # time-tab, timer-widget, timesheet-grid, approvals, reports, rate-card, calendar-panel
└── (header timer widget, project/workspace settings sections)

packages/types/src/time-tracking.ts
packages/i18n/src/locales/*/time-tracking.json  (+ registration)
packages/blocks empty-state: reuse existing `worklog` asset
```

**Structure Decision**: Extend the existing monorepo — backend domain code in `apps/api/plane`, UI in `apps/web`, shared contracts in `packages/types`, strings in `packages/i18n`. Feature flag follows the existing instance-config mechanism.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two new third-party libs (`icalendar`, `recurring-ical-events`) | Correct RRULE/timezone expansion for feeds | Hand-rolled iCal parsing is error-prone and security-sensitive |
