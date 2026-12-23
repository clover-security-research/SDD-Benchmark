# Implementation Plan: Time Tracking

**Branch**: `001-time-tracking` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

Add project-gated time entry and persistent timers, personal ISO-week timesheets, calendar suggestions, approval workflows, private effective-dated billing rates, permission-aware reports, and auditable monthly exports. Implement the domain in the existing Django REST API and PostgreSQL database, with workspace/project-scoped routes, Celery for calendar sync and export work, and React Router/MobX interfaces in `apps/web`. Reuse the existing `Project.is_time_tracking_enabled` flag and enforce access and financial-field redaction in the API.

## Technical Context

**Language/Version**: Python 3.12; TypeScript (strict mode; repository-managed version)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, React Router, React, MobX, shared Plane packages; add a pinned RFC 5545 parser and recurrence expander for ICS feeds after uv compatibility review.

**Storage**: PostgreSQL for time, approval, rate, calendar, report-definition, and export records; Redis for bounded report-result caching and existing Celery infrastructure. Encrypt calendar feed URLs using the repository's configured encryption facilities.

**Testing**: Backend pytest through the repository's Docker test stack; frontend/package checks through pnpm. This plan does not run tests.

**Target Platform**: Plane Cloud and self-managed deployments; API and workers run on supported Linux containers; web client runs in supported browsers.

**Project Type**: Existing multi-app web application and API monorepo.

**Performance Goals**: At least 95% of built-in and saved report opens under 1.5 seconds for workspaces with up to 2 million entries. Shared report results may be at most 10 minutes stale. Calendar sync, report aggregation, and export generation must not block normal API requests.

**Constraints**: Enforce workspace/project membership, per-project tracking availability, entry ownership, approval locks, and billing-manager privacy server-side. One active timer per person per workspace. ISO weeks start Monday and display in the person's timezone. Calendar reads must use DNS-pinned SSRF-safe fetching, host allowlisting for approved private hosts, a five-redirect limit, a one-minute manual-sync limit, and bounded response diagnostics. Preserve migration lockfile workflow.

**Scale/Scope**: 2 million time entries per workspace for reporting target; weekly sheets and saved rows are unique per person/week/work item; one private calendar feed per person/workspace; monthly exports snapshot approved entries and prevent reopening after sending.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled placeholders, so it defines no ratified principles or enforceable gates. No formal constitution violations can be evaluated. The design follows the supplied repository guidance: use the existing application stack and model conventions, generate migrations with Django and update `migrations_lockfile.txt`, keep frontend strings in `packages/i18n`, and keep financial authorization in the API.

**Gate result**: No ratified constitution gates; proceed using repository conventions and the feature requirements as the acceptance constraints.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── time-tracking-api.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/                 # Time entry, sheet, timer, rates, feeds, reports, exports
├── app/serializers/           # Request and permission-aware response serializers
├── app/views/                 # Workspace, project, report, calendar, and export endpoints
├── app/urls/                  # Workspace-scoped endpoint registration
├── api/urls/                  # Public/integration v1 routes
├── bgtasks/                   # Calendar synchronization and export generation tasks
└── tests/                     # Unit, API contract, and permission tests

apps/web/
├── app/(all)/[workspaceSlug]/ # Time page, settings, reports, and React Router route modules
├── components/                # Timesheet, timer, Time tab, approval, report, export UI
├── services/                  # Typed time-tracking API client
└── store/                     # MobX feature stores

packages/types/                # Shared request/response/domain types
packages/i18n/src/locales/     # English source and synchronized locale keys
```

**Structure Decision**: Extend existing Django model/API namespaces and the existing `apps/web` React Router/MobX app. Keep time-tracking domain code in dedicated files and register routes through the existing `plane.app.urls` and `plane.api.urls` aggregators. Do not create a new service or frontend application.

## Design Decisions

- Treat `Project.is_time_tracking_enabled` as the project gate. Add workspace-level feature/settings fields and respect the existing instance configuration mechanism for availability; do not duplicate the project flag.
- Make the timesheet the approval aggregate. Entry approval state is derived from its timesheet, which avoids contradictory statuses. Use database uniqueness and transactional writes for person/week, retained rows, and the active-timer invariant.
- Persist stopped timer state separately until the user saves the editable entry; when starting a second timer, atomically stop and persist the previous timer as required by the specification.
- Apply rounding when duration is recorded, using the configured nearest increment and one-minute minimum. Store whole minutes and retain original timer timestamps for audit/display.
- Resolve rates at entry date from effective-dated person and project rate records. Calculate amounts server-side; omit sensitive values from serializers, query projections, cached reports, and exports unless the viewer is an admin or billing manager.
- Use allowlisted aggregate queries for reports and scope project visibility before aggregation. Cache shared report results for at most ten minutes, partitioned by report definition and permission scope; bypass the cache for exports.
- Generate export files from current approved entries and store immutable included-entry snapshots and currency-specific files. `sent_at` makes included weeks permanently ineligible for reopening.
- Reuse current notification, activity, CSV sanitization, Celery, SSRF-safe fetch, and URL allowlist facilities rather than creating parallel infrastructure.

## Constitution Check (Post-Design)

The constitution remains unfilled, so there are still no formal gates to re-evaluate. The design introduces no new service boundary or frontend stack. New dependency scope is limited to ICS parsing/recurrence; no package is pinned in this planning step. Continue to honor repository migration, translation, permission, and coding conventions during implementation.

## Complexity Tracking

No constitution violations are identified. The feature's multiple data models are required to preserve approval history, effective rates, calendar suggestions, saved report definitions, and sent-export snapshots as independently auditable records.
