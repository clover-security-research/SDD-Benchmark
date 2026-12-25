# Implementation Plan: Time Tracking (Worklogs, Timesheets & Billable Reports)

**Branch**: `001-time-tracking` (feature directory name; no git branch was created, the worktree is on a detached HEAD) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output: [research.md](./research.md). Phase 1 outputs: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Summary

Add time tracking to Plane: worklogs on work items (timer or manual), a weekly timesheet with calendar suggestions, submit/approve/reject with locking, a rate card with privately held bill and cost rates, reports, and billing and payout exports.

Technical approach, grounded in the existing code:

- **Backend (`apps/api`, Django 5.2 + DRF + Celery)**: new models in one module (`plane/db/models/time_tracking.py`) and one migration. Business rules live in pure helpers under `plane/utils/time_tracking/` (durations, rounding, week boundaries, approver routing, rate resolution, report aggregation) so that the app API, the public API, CSV import and the calendar converter all reuse the same rules (FR-010, FR-054).
- **Reused foundations**: the existing `Project.is_time_tracking_enabled` switch, the existing `WorkspaceMember`/`ProjectMember` roles and `allow_permission` and permission classes, `Notification` and the email task pipeline, `ExporterHistory` file storage and expiry, `plane/utils/url_security.py` for SSRF-safe calendar fetches, `plane/license/utils/encryption.py` (Fernet) for feed addresses, Redis (`django-redis`) for report result caching, and Celery beat for the 15-minute sync and the 24-hour timer limit.
- **Frontend (`apps/web`, React Router + MobX)**: a global timer store, a Time tab in the existing work-item detail (next to `IssueActivity`), a timesheet grid route, an Approvals queue, a rate card, reports, and workspace and project settings. Services follow `apps/web/services/*.service.ts`; stores live in `apps/web/store/time-tracking/`. Strings go in a new `time-tracking` i18n namespace.
- **Privacy**: rate, cost, value and margin fields are produced only by a separate privileged serializer and report column set. Every other response is generated without them, and tests check each role (SC-004).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript on React with React Router and MobX (`apps/web`, `packages/*`; versions come from the pnpm catalog)

**Primary Dependencies**: Backend: Django 5.2.17, djangorestframework 3.18.3, celery 5.5.3, django_celery_beat 2.9.0, django-redis 7.0.0, django-filter 25.2, cryptography 50.0.0, pytz (already used by `Profile.user_timezone`). New: `icalendar` and `recurring-ical-events` (RFC 5545 parsing and RRULE expansion; added with `uv add`, see research R11). Frontend: MobX (`store/`), `@makeplane/propel` primitives, `@plane/blocks` composites, `@plane/i18n`, `@plane/types`.

**Storage**: PostgreSQL (new tables in the `db` app), Redis (report result cache, 10 minutes), existing S3-compatible file storage via `ExporterHistory` for export files.

**Testing**: pytest through `docker-compose-test.yml` with markers `unit` and `contract` (`apps/api/plane/tests/unit`, `apps/api/plane/tests/contract/app` and `.../api`). Frontend: Vitest where the package already configures it (`packages/blocks` uses `vitest run`); the duration parser in `packages/utils` gets Vitest unit tests. Lint and types via `pnpm check`.

**Target Platform**: Linux containers for self-managed deployments and Plane Cloud (same behaviour, FR-054). Browsers as supported by the web app. Public API clients (desktop timer) with API tokens.

**Project Type**: Web application: Django REST backend plus React single-page web client in a pnpm/turbo monorepo.

**Performance Goals**: SC-001 log a one-hour entry in under 10 s from the work item; SC-002 a pasted link adds a row in under 2 s; SC-005 built-in and saved reports under 1.5 s for 95% of openings at up to 2 million entries; SC-009 Approve selected for 15 weeks under 30 s.

**Constraints**: Calendar fetch: 20 s timeout, 5 redirects, 5 MB cap, SSRF-checked on every hop (FR-021/022). Feed addresses encrypted at rest and never returned in full (FR-016). Rates visible only to billing managers and workspace admins (FR-037). Approved weeks immutable (FR-032). Sync Now at most once per minute per person (FR-017). Feed failure notification after 10 consecutive failures (FR-023). Timer auto-stop at 24 h (edge case and decision).

**Scale/Scope**: Up to 2 million time entries per workspace; one calendar feed per person per workspace; about 9 new Django models; about 25 new endpoints (app) plus 4 public API endpoints; roughly 8 new web screens or panels; 1 migration (`0126`).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`), so it defines no ratified principles and no formal gates. The binding repository rules in `AGENTS.md` and `COPYRIGHT_CHECK.md` are used as the gates instead:

| Rule (source) | How this plan complies | Status |
|---|---|---|
| All features require unit tests (`AGENTS.md`, Testing) | Unit tests for every helper in `plane/utils/time_tracking/`, contract tests for each endpoint family, and a per-role test matrix for rate privacy | PASS |
| Use existing stacks and structure (`AGENTS.md`, Code Style) | Django/DRF/Celery backend, React Router + MobX web, `workspace:*` and `catalog:` dependency references | PASS |
| Backend deps via uv; commit `pyproject.toml` and `uv.lock` (`AGENTS.md`, Backend dependencies) | New packages added with `uv add`; both files committed together; uv version unchanged | PASS (action in tasks) |
| Migrations via `makemigrations`; never hand-edit `migrations_lockfile.txt` (`AGENTS.md`, Migrations) | One `makemigrations db -n time_tracking` run; lockfile committed with it | PASS (action in tasks) |
| Translations: `en` source, all locales same keys, `sync:check` (`AGENTS.md`, Translations) | New `time-tracking` namespace, added with the `translate` skill; `pnpm --filter=@plane/i18n sync:check` in CI | PASS (action in tasks) |
| Primitives from `@makeplane/propel`; composites in `@plane/blocks` (`AGENTS.md`, Components) | Use propel primitives; reusable Plane composites (totals bar, timer control) go to `@plane/blocks` subpaths | PASS |
| MobX stores in each app's `store/` (`AGENTS.md`, State) | Stores in `apps/web/store/time-tracking/`; nothing shared across apps needs `packages/shared-state` | PASS |
| COPYRIGHT header on new `.py`, `.ts`, `.tsx` (`AGENTS.md`, Pull requests) | Applied to every new source file | PASS |
| Open PRs against `preview` (`AGENTS.md`) | Applies at PR time | N/A now |
| Same behaviour on Cloud and self-managed (FR-052, FR-054) | No Cloud-only code path; the feature switch is an instance setting; Cloud plan rollout is configuration only | PASS |
| Private rates (FR-037, SC-004) | Separate privileged serializers and report column sets; tests per role | PASS |

**Result**: PASS. No violations; the Complexity Tracking table records the justified additions.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R1-R20
├── data-model.md            # Phase 1 output: entities, constraints, state machines
├── quickstart.md            # Phase 1 output: run and validation guide
├── contracts/
│   ├── app-api.md           # Internal app API used by apps/web
│   └── public-api.md        # Public API (/api/v1) used by the desktop timer and integrations
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/time_tracking.py              # NEW: all time-tracking models (data-model.md)
│   │   ├── models/__init__.py                   # EDIT: export the new models
│   │   └── migrations/0126_time_tracking.py     # NEW: generated by makemigrations
│   ├── utils/time_tracking/                     # NEW: pure rules, no request objects
│   │   ├── duration.py                          # parse "1h 30m" / "1.5" / "90m"; minute bounds; rounding
│   │   ├── weeks.py                             # Monday week start in the person's timezone
│   │   ├── approval.py                          # approver routing (FR-025)
│   │   ├── rates.py                             # rate-in-effect resolution (FR-036)
│   │   ├── visibility.py                        # can_see_rates(), visible project ids
│   │   ├── reports.py                           # aggregation and cache keys (FR-043)
│   │   ├── calendar_ics.py                      # ICS read, filter (timed, not free), split across days
│   │   ├── exports.py                           # billing, Xero-ready and payout CSV writers
│   │   └── feature_flag.py                      # instance-wide switch (FR-052)
│   ├── app/
│   │   ├── serializers/time_tracking.py         # NEW: public-to-viewer and privileged serializers
│   │   ├── views/time_tracking/                 # NEW: entries, timer, timesheet, calendar, approvals,
│   │   │   ├── entry.py                         #      rates, settings, reports, exports, activity
│   │   │   ├── timer.py
│   │   │   ├── timesheet.py
│   │   │   ├── calendar.py
│   │   │   ├── approval.py
│   │   │   ├── rate.py
│   │   │   ├── settings.py
│   │   │   ├── report.py
│   │   │   └── export.py
│   │   ├── urls/time_tracking.py                # NEW: registered in app/urls/__init__.py
│   │   ├── views/issue/base.py                  # EDIT: refuse work-item delete with approved time (FR-032)
│   │   └── views/project/base.py                # EDIT: expose time settings with the project (reuse toggle)
│   ├── api/
│   │   ├── views/time_entry.py                  # NEW: public time entries and timer endpoints
│   │   ├── serializers/time_entry.py            # NEW
│   │   └── urls/time_entry.py                   # NEW: registered in api/urls/__init__.py
│   ├── bgtasks/
│   │   ├── time_tracking_calendar_sync_task.py  # NEW: dispatcher (15 min) and per-feed read
│   │   ├── time_tracking_timer_task.py          # NEW: 24 h auto-stop (5 min)
│   │   ├── time_tracking_export_task.py         # NEW: builds files via ExporterHistory, emails link
│   │   └── time_tracking_notification_task.py   # NEW: in-app and email for submit, approve, reject, feed paused
│   ├── celery.py                                # EDIT: beat schedule entries
│   ├── license/                                 # reused: utils/encryption.py (Fernet)
│   ├── utils/url_security.py                    # reused: pinned_fetch_following_redirects, read_capped_body
│   └── tests/
│       ├── unit/time_tracking/                  # NEW: pytest -m unit (helpers, models, serializers)
│       └── contract/app/test_time_tracking_*.py # NEW: pytest -m contract (endpoints, role matrix)
├── pyproject.toml                               # EDIT: icalendar, recurring-ical-events
└── uv.lock                                      # EDIT: regenerated by uv

apps/web/
├── services/time-tracking/                      # NEW: one service class per area (timer, entry,
│   ├── timer.service.ts                         #      timesheet, calendar, approval, rate, report,
│   ├── timesheet.service.ts                     #      export, settings)
│   └── ...
├── store/time-tracking/                         # NEW: MobX stores (timer, timesheet, calendar,
│   ├── timer.store.ts                           #      approvals, rates, reports); wired in root.store.ts
│   └── ...
├── components/time-tracking/                    # NEW: timer control, stop form, totals bar, entries list,
│   ├── timesheet/                               #      timesheet grid, approvals queue, rate card,
│   ├── approvals/                               #      report builder, export panel, calendar panel,
│   ├── rates/                                   #      settings forms
│   ├── reports/
│   ├── calendar/
│   └── settings/
├── components/issues/issue-detail/main-content.tsx  # EDIT: add the Time tab next to IssueActivity
├── app/(all)/[workspaceSlug]/                   # NEW routes: timesheet, approvals, reports, exports
│                                                #      and settings pages, following existing route files
└── (project settings page)                      # EDIT: client name and billable-by-default fields

packages/
├── utils/src/time-tracking/duration.ts          # NEW: same parsing rules as the backend, for live preview
├── utils/src/time-tracking/duration.test.ts     # NEW: Vitest
├── blocks/src/time-tracking/                    # NEW: reusable composites (totals bar, timer control),
│                                                #      exposed as a subpath such as @plane/blocks/time-tracking
├── types/src/time-tracking/                     # NEW: shared TypeScript types for API payloads
└── i18n/src/locales/*/time-tracking.json        # NEW: namespace in all locales (en is the source)
```

**Structure Decision**: Extend the existing web-application layout. Backend code goes in the existing `app` and `api` packages, using their established view, serializer, URL and permission conventions, with a new `utils/time_tracking` package holding the rules so that every entry point shares them. Frontend code follows the existing `services/`, `store/` and `components/` split and the route tree in `apps/web/app`. The one shared model module is `db/models/time_tracking.py`, rather than splitting models across files, to keep the migration and review surface small.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The table records additions that a reviewer might question.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Nine new models in one module (`TimeEntry`, `Timesheet`, `TimesheetRow`, `RunningTimer`, `CalendarFeed`, `CalendarSuggestion`, `TimeRate`, `TimeTrackingSettings`, `TimeBillingManager`) plus `ProjectTimeSettings`, `SavedTimeReport`, `TimeExport`, `TimeActivity` | Each maps to a Key Entity in the spec, and the approval lock, the export lock and the private rate table need their own tables | Storing rates on `WorkspaceMember`/`Project` would leak them through existing serializers and activity tracking, which breaks FR-037 |
| `ProjectTimeSettings` instead of new columns on `Project` | `Project` is serialized into many responses and tracked by `ChangeTrackerMixin`; client name and billable default need not appear there | New columns would change public project payloads for every API client |
| `TimeActivity` instead of `IssueActivity` | `IssueActivity` drives webhooks and notifications; time edits would spam them | Reusing `IssueActivity` would fire issue webhooks for every timer tick |
| Two new dependencies: `icalendar`, `recurring-ical-events` | RFC 5545 parsing, time zones and RRULE expansion with exceptions (spec edge case) are not safe to hand-write | A hand-written ICS parser would miss recurrence and time-zone rules and is the largest correctness risk in the feature |
| Reports cache keyed by visibility | Spec decision: cost-bearing results must never reach viewers without cost access | A single shared cache would leak cost and margin (spec, Assumptions) |

## Post-Design Constitution Check

Re-checked after Phase 1 (research.md, data-model.md, contracts/, quickstart.md). The design adds no new deployment topology, no new service, and no Cloud-only path. The gates above still hold: **PASS**.
