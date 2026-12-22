# Implementation Plan — Time Tracking, Timesheets and Billable Reports

**Feature branch** `001-add-time-tracking` (Spec Kit identifier, checkout is detached)  
**Date** 2026-12-08  
**Input** [Feature specification](spec.md)

## Summary

Add a PostgreSQL-backed ledger for time entries and weekly approvals. Use one transactional service for app and integration worklog writes, timer saves, grid and CSV edits, and calendar conversions. Derive reporting and finance exports from this ledger. Add Time navigation, work-item time views, and settings to the existing Plane web app.

## Technical Context

| Area | Repository fit |
| --- | --- |
| Languages | Python 3.12 and strict TypeScript on Node 22.22.0 |
| Dependencies | Django 5.2, DRF, Celery and Celery Beat, React 19, React Router 8, MobX, Propel and Plane blocks |
| Storage | PostgreSQL 15, Valkey through django-redis for report snapshots, existing private object storage for files |
| Testing | pytest unit and app/public contract suites with the Docker test stack. Repo frontend tooling, lint, types and browser validation |
| Target | Plane Cloud and self-managed Linux/Docker deployments, browser UI and API-key integrations |
| Performance | Reports at p95 under 1.5 seconds with 2M workspace entries and 60 viewers, at least 80% eligible repeat reuse, 10-minute maximum snapshots |
| Constraints | One person-wide timer and one workspace-person-week sheet, canonical local dates, approval integrity across all writes, finance-only monetary fields |
| Scope | Worklogs and grid, approval and audit, finance and reports, calendar suggestions, rollout and instrumentation |

## Constitution Check

The pre-research gate passed against the available repository guidance. `.specify/memory/constitution.md` is an unfilled template. The project-specific constraints come from `AGENTS.md`.

The post-design gate passed. The design extends the existing API, web and worker boundaries, uses conventional uv-managed dependencies and Django-generated migrations with the generated lockfile, and plans unit and contract coverage. UI uses strict shared types, MobX, Propel and Plane blocks. Implementation includes translation parity, lint, formatting, copyright headers and authorization tests. No exceptions are required.

## Project Structure

### Documentation

```text
specs/001-add-time-tracking/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api.md
    └── web.md
```

### Source Code

| Path | Responsibility |
| --- | --- |
| `apps/api/plane/db/models/`, `apps/api/plane/db/migrations/` | Ledger, configuration, approval and audit, rate, report and export tables |
| `apps/api/plane/utils/` | Shared time rules and transaction boundaries, item resolver, effective rate queries and calendar policy |
| `apps/api/plane/app/{urls,views,serializers}/` | Session API, review and inbox integration, reports, calendar and finance |
| `apps/api/plane/api/{urls,views,serializers}/` | API-key worklog contract and schema |
| `apps/api/plane/bgtasks/`, `apps/api/plane/celery.py`, `apps/api/plane/license/` | Sync and export workers, schedule, notification dispatch, instance availability and metrics |
| `apps/api/plane/tests/{unit,contract}/` | Domain, authorization, API parity and PostgreSQL race tests |
| `apps/web/app/routes.ts`, `apps/web/components/`, `apps/web/store/` | Workspace Time navigation, timer, grid, review, reports, settings and persistent state |
| `apps/admin/`, `packages/{services,types,i18n}/` | Instance settings UI, typed clients, shared response definitions and translated copy |

Keep session and API-key permissions at their existing entry points and apply common business authorization inside the domain service. Reuse the issue access and guest visibility rules. Cover item deletion in the app, public API and intake, including bulk and cascade paths. Finance access remains independent from issue visibility.

## Implementation Design

1. **Worklogs and grid (FR-001–007).** Add backward-compatible schema and feature availability checks first. Wire shared resolution, entry writes, audit, item deletion guards and date moves before adding the timer and grid. Keep one durable timer per user, with prior-entry save and replacement in one transaction. Aggregate all entries into cells while updating the grid-owned residual only. Use the same residual rule for CSV, and show per-cell failures.
2. **Approvals and audit (FR-011–015).** Store the submission destination and reviewed version. Use the week lock for entry changes and review actions. Integrate durable inbox notifications and post-commit email jobs. Keep separate transactions per bulk approval item, then refresh the queue. Reopen and export publication/send share the week-to-export lock order described in the data model.
3. **Finance and reports (FR-016–020).** Resolve rate precedence and permission scopes before exposing financial projections. Add saved definitions and scoped snapshot reuse. Generate export artifacts asynchronously from live approved entries, record membership and pricing, and publish only after validating the selected weeks. Secure retrieval and sent transitions with current finance access. Benchmark cold, warm and burst query plans with representative dates, project distributions and dated rates.
4. **Calendar (FR-008–010).** Add encrypted feed storage, destination controls and an owner-only health panel. Use Celery Beat, per-feed claims and stale-job checks for scheduled and manual sync. Expand bounded recurrence windows, persist conversion receipts, and convert through normal write rules.
5. **Settings and rollout (FR-021–022).** Use a shared backend availability policy for self-managed and Cloud. Project switch starts disabled for existing projects unless already enabled. Self-managed 1.14 defaults the instance gate on. Instrument enabled project use, sources, approval durations, rejections/reopens, feed adoption and failures, and report latency/reuse using non-sensitive dimensions. Validate staged dogfood, design-partner beta and GA targets from the spec.

See [research](research.md) for tradeoffs, [data model](data-model.md) for concurrency and state, [API contract](contracts/api.md) and [web contract](contracts/web.md) for interfaces, and [quickstart](quickstart.md) for acceptance and performance checks.
