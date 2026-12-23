# Implementation Plan: Time Tracking

**Branch**: `[001-time-tracking]` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

Implement work-item time entry, shared timers, cross-project weekly timesheets and approvals, private calendar suggestions, effective-dated rates, scoped reports, and approved-time exports. Keep the server authoritative: Django REST endpoints enforce membership, billing access, entry validation, approval locks, timer transitions, and report scoping. PostgreSQL stores the feature's relational records; Celery handles feed synchronization, notifications, and export generation. The existing React Router/MobX web app provides the work-item Time view and workspace timesheet, approvals, settings, reports, and exports screens.

## Technical Context

**Language/Version**: Python 3.12; TypeScript with the repository's strict TypeScript configuration.

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, PostgreSQL, Celery with django-celery-beat; React 19, React Router 8, MobX, and shared `@plane/services` / `@plane/types` packages. Use repository-pinned versions from `apps/api/pyproject.toml` and the pnpm catalog.

**Storage**: PostgreSQL via Django ORM; existing Redis/Celery infrastructure for queued work and cache use where appropriate; existing object storage for generated export artifacts.

**Testing**: API tests use pytest/pytest-django and the Docker test stack. Web and shared-package tests use the repository's package-specific test setup. Add model/permission/service, API contract, and UI behavior coverage as the implementation is built.

**Target Platform**: Cloud and self-managed Plane deployments; browser web app and the existing Django API.

**Project Type**: Monorepo web application with Django REST backend and React/TypeScript frontend.

**Performance Goals**: Meet SC-005: report views at p95 under 1.5 seconds for workspaces with up to two million entries. Preserve low-latency entry/timer interactions and paginate large entry, approval, and export result sets.

**Constraints**: Reuse the existing `Project.is_time_tracking_enabled` setting; use timezone-aware timestamps and the owner's timezone for fixed Monday-based weeks; validate durations from one minute through 24 hours and apply workspace rounding consistently; enforce server-side billing privacy and approval/export locks; keep calendar feed URLs private, restrict feed destinations to allowed calendar hosts, and bound network response size/time; maintain Cloud and self-managed parity. New Python/TypeScript files require the repository copyright header. Migrations must be generated with `makemigrations` and committed with the updated migration lockfile.

**Scale/Scope**: A workspace can contain up to two million time entries. The feature spans work-item logging, workspace weekly records, membership and billing permissions, calendar polling, rates, reports, and exports; it does not add payroll, invoicing, or payment processing.

## Constitution Check

The repository's `.specify/memory/constitution.md` is an unfilled Spec Kit template: its principles and gates are still placeholders. No project-specific constitution rules can be asserted from it. Apply the active repository instructions as the available engineering gates:

- **Stack and structure — PASS**: use Django/DRF/PostgreSQL and the existing React Router/MobX/shared-package patterns.
- **Access control and audit — PASS**: permissions and financial privacy are server-enforced; time and review changes are auditable.
- **Data changes — PASS**: use generated migrations and update `apps/api/migrations_lockfile.txt` with them.
- **Quality and delivery — PASS**: add tests for backend and UI behavior; preserve strict TypeScript, lint/format conventions, and copyright headers.
- **Deployment parity — PASS**: avoid service dependencies available only in Cloud; use existing Celery, database, and object-storage facilities.

No justified constitution violations are identified. The placeholder constitution should be replaced through the separate constitution workflow; this plan does not edit it.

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
└── tasks.md                 # Created by the separate tasks step
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/time_tracking.py        # Feature models and constraints
├── db/migrations/                    # Generated Django migrations
├── app/
│   ├── views/time_tracking.py        # Browser-facing workspace APIs
│   ├── serializers/time_tracking.py
│   └── urls/time_tracking.py
├── api/                              # Add scoped API-token routes for integrations
└── bgtasks/
    ├── time_tracking_calendar.py     # Due feed synchronization
    └── time_tracking_exports.py      # Report/export jobs and notifications

apps/web/
├── app/(all)/[workspaceSlug]/         # Timesheet, approvals, reports, and settings routes
├── components/time-tracking/          # Time entry, timer, grid, and review components
├── services/time-tracking.service.ts  # If app-local service wrappers are needed
└── store/time-tracking.store.ts       # Workspace-scoped MobX state

packages/services/src/time-tracking/  # Shared API client service
packages/types/src/time-tracking/     # Shared DTOs and enums
```

**Structure Decision**: Extend the current Django API and React web app. Keep server-side domain models and APIs in the existing `plane.db`, `plane.app`, and `plane.api` modules. Use the `/api/` app routes for authenticated user workflows, and add narrowly scoped `/api/v1/` routes for authorized integrations where existing API-token conventions apply. Put browser-facing UI and state in `apps/web`; place reusable response types and API calls in the shared packages. Do not create a separate service or duplicate project setting.

## Complexity Tracking

No constitution violations require an exception. The number of relational models reflects separate lifecycle and access boundaries in the specification (entries, week state, timer, calendar feed, rates, and export snapshots); a generic JSON event model would weaken constraints and financial reporting.

## Design Decisions

- Keep time-entry and approval mutations inside transactional domain services. Lock the affected timer/week rows for concurrent starts, submits, approvals, edits, and reopen operations; enforce uniqueness and cross-workspace constraints in PostgreSQL where possible.
- Store durations as integer minutes after parsing accepted input formats and applying workspace rounding. Store work date separately from timestamps so a week is stable in the owner's configured timezone.
- Select rates by entry work date from immutable effective-dated rate rows; calculate restricted amounts server-side. Persist generated export line snapshots so a generated file and its send status remain reproducible.
- Implement calendar synchronization in a periodic Celery task, selecting feeds whose owner opened a timesheet within seven days and whose next sync is due. Encrypt feed URLs at rest; never return or log the full URL. Require an authorized host, revalidate resolved destinations and redirects on fetch, and apply bounded time/size limits. Expose only host, status, timestamps, and a response excerpt capped at 2 KB.
- Make authorization filters part of the query layer as well as view permissions. Never serialize rate, cost, margin, or other rate-revealing fields for unauthorized viewers.
- Begin with indexed PostgreSQL aggregations for reports and measured query plans. If representative two-million-entry benchmarks miss SC-005, add scoped rollups with an explicit freshness contract before optimizing in ways that could return stale financial figures.
