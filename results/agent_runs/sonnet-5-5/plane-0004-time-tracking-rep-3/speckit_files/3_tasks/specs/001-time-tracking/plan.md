# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

Add worklogs (with a per-person timer), weekly timesheets, submit/approve, a private rate card, reports, billing/payout exports and ICS calendar suggestions behind the existing `Project.is_time_tracking_enabled` switch. Approach: a new Django domain (`plane/db/models/time_tracking.py`, views under `plane/app/views/time_tracking/`, a mirrored read/write subset under `plane/api/`), Celery tasks for calendar sync, export generation and notifications, and a new web area (**Time** nav item, work-item **Time** tab, header timer, Settings → Time tracking). The security-critical rules are enforced in one server-side layer: a visibility/privilege scope object used by every read path (reports, API, exports, activity), a row-lock-based approval transaction, and the existing `plane/utils/url_security.py` pinned-fetch helper for calendar feeds.

## Technical Context

**Language/Version**: Python 3.12 / Django + DRF (apps/api); TypeScript strict, React (apps/web, React Router), MobX

**Primary Dependencies**: Django, DRF, Celery + django-celery-beat, `icalendar` + `recurring-ical-events` (new, via `uv add`), existing `requests`-based `url_security.pinned_fetch_following_redirects`, `cryptography` Fernet (already transitive; to be confirmed in research), `@plane/*` packages, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`

**Storage**: PostgreSQL (new tables, one migration per app via `makemigrations`), Redis/Valkey cache (report reuse), S3/MinIO via existing asset storage (export files, presigned time-limited links)

**Testing**: pytest (`apps/api/plane/tests/unit|contract`) via `docker-compose-test.yml`; vitest/existing web framework per package for stores and helpers

**Target Platform**: Plane Cloud and self-managed (Docker/Kubernetes); browser web app

**Project Type**: Web application (monorepo: `apps/api` backend + `apps/web` frontend + shared `packages/*`)

**Performance Goals**: Reports p95 < 1.5 s at 2 M entries; calendar sync every 15 min; timesheet grid usable with hundreds of rows

**Constraints**: Rates never leave the server for unprivileged callers; approval check+write atomic; calendar fetch 20 s / 5 MB / 5 redirects, SSRF-safe; report reuse never crosses visibility scope; identical behaviour on Cloud and self-managed

**Scale/Scope**: 2 M entries per workspace; ~12 new models; ~35 endpoints; 6 web screens + work-item tab + header timer; 3 Celery tasks + 1 beat entry

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no project-specific gates. The plan is instead held to the repository's `AGENTS.md` rules, which act as the de-facto constitution:

| Rule | Status |
|------|--------|
| Use existing languages/frameworks/structure | Pass — Django/DRF in `apps/api`, MobX in `apps/web/store`, shared types in `packages/types` |
| All features have unit tests | Pass — test plan in quickstart/research; tasks must include tests |
| Migrations via `makemigrations`, lockfile committed | Pass — tasks must use `makemigrations time_tracking`-style command; no hand-edited lockfile |
| Deps via uv (`pyproject.toml` + `uv.lock`) | Pass — new ICS parsing deps added with `uv add` |
| i18n: `en` source, all locales same keys, `translate` skill | Pass — tasks must include locale updates + `sync:check` |
| COPYRIGHT header on new `.py/.ts/.tsx` | Pass — noted for tasks |
| Propel/`@plane/blocks` for UI primitives | Pass |

No violations; Complexity Tracking is empty. **Post-design re-check (after Phase 1)**: still passing; the only notable additions (new model module, two new dependencies) are justified in research.md.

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
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/time_tracking.py            # TimeEntry, Timesheet, TimesheetRow, RunningTimer, CalendarFeed,
│                                         # CalendarSuggestion, MemberRate, TimesheetActivity, SavedTimeReport, TimeExport
├── db/models/{project,workspace}.py      # + client_name, billable_by_default; WorkspaceTimeSettings, billing-manager flag
├── db/migrations/0126_*.py               # generated; + migrations_lockfile.txt update
├── utils/time_tracking/
│   ├── scope.py                          # ViewerScope (project ids, privileged?) — single visibility source
│   ├── duration.py                       # parse "1h 30m"/"1.5"/"90m", rounding
│   ├── routing.py                        # approver computation
│   ├── approval.py                       # locked approve/reject/reopen transactions, week content hash
│   ├── rates.py                          # effective-rate resolution
│   ├── work_item_ref.py                  # link/identifier/UUID resolver (uniform not-found)
│   ├── reports.py                        # aggregation + scoped cache keys
│   └── calendar.py                       # ICS fetch (pinned_fetch_following_redirects), parse, suggestion upsert
├── app/views/time_tracking/              # entries, timer, timesheet, approvals, rates, reports, exports, calendar, settings
├── app/serializers/time_tracking.py      # privileged vs public serializers (rate fields omitted, not nulled)
├── app/urls/time_tracking.py             # registered in app/urls/__init__.py
├── api/views/time_entry.py, api/urls/time_entry.py, api/serializers/time_entry.py   # public API subset
├── bgtasks/{calendar_sync_task,time_export_task,time_notification_task}.py
├── celery.py                             # + beat: calendar refresh */15
├── utils/permissions/time_tracking.py    # IsBillingManagerOrAdmin, IsWeekApproverOrAdmin
├── license/.../instance_config_variables # + ENABLE_TIME_TRACKING flag
└── tests/{unit,contract}/time_tracking/

apps/web/
├── app/routes/core.ts                    # + /:workspaceSlug/time/{timesheet,approvals,reports,exports}
├── components/time-tracking/             # timesheet grid, approvals, reports, exports, calendar panel, timer, work-item Time tab
├── components/settings/ + project features  # workspace Time tracking settings; client/billable fields
├── store/time-tracking/                  # MobX stores (timer, timesheet, approvals, reports, rates)
└── services/ (or core services dir)      # API service classes

packages/types/src/time-tracking.ts       # shared types
packages/i18n/src/locales/*/time-tracking.json   # new namespace, all locales
```

**Structure Decision**: Web-application layout already in place. All backend logic for the new domain is isolated in one model module, one `utils/time_tracking` package and one views package, so visibility rules live in a single place (`scope.py`) and every read path imports it.

## Complexity Tracking

No constitution violations to justify.
