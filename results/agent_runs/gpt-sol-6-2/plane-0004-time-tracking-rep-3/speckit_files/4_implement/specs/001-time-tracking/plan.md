# Implementation plan for Time Tracking

**Feature** — `001-time-tracking` · **Date** — 2026-12-08 · **Input** — [Specification](spec.md)

## Summary

Add time capture, weekly review and locking, private calendar suggestions, and finance reporting to Plane. Use PostgreSQL-backed timesheets as the approval boundary for all write channels. Extend the existing Django app and token APIs, Celery jobs and React Router workspace shell.

## Technical context

| Area | Design |
|---|---|
| Language and dependencies | Python 3.12, Django 5.2, Django REST Framework and Celery. TypeScript 5.8, React Router, MobX, SWR and Propel. Use uv and pnpm catalogs. |
| Storage | PostgreSQL for durable state, Redis for cached report results and existing Celery infrastructure for jobs. Use existing private object storage for generated files. |
| Testing | Django/pytest unit, contract and integration tests, including transaction tests on PostgreSQL. Use the existing package Vitest pattern for shared frontend logic, web lint/typechecks and browser acceptance checks. |
| Target | Plane web and APIs on Cloud and self-managed deployments, including existing app and token authentication paths. |
| Scale and performance | Measure report p95 under 1.5 seconds at two million entries and 60 viewers, with over 80% eligible Monday cache reuse. Measure entry interaction time, approval turnaround and design-partner usability against the spec. |
| Constraints | Current viewer authorization on every report and finance action. Maximum ten-minute reporting lag, transactional approval, global per-person timers and bounded calendar fetches. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained the unratified template with no enforceable project gates. Apply the repository development guide for approved dependencies, storage and API conventions, copyright headers, migration generation, unit tests, localization and checks.

After design, each major surface has a contract and validation path. The design uses existing application and worker boundaries and keeps approval and finance invariants in the persistence layer. Add dependencies only where existing infrastructure lacks calendar parsing support. No constitution exceptions were identified.

## Project structure

- `apps/api/plane/db/models` and `db/migrations` hold records, indexes and constraints. Generate migrations and their lockfile through the repository command.
- `apps/api/plane/app/{urls,views,serializers}` hosts session surfaces. `apps/api/plane/api/{urls,views,serializers}` hosts token integration entry points. Share authorization, parsing, mutation and workflow operations under `apps/api/plane/utils/time_tracking`.
- `apps/api/plane/bgtasks` and `apps/api/plane/celery.py` handle calendar dispatch, export generation and notification delivery. Extend instance config in `apps/api/plane/license`.
- `apps/web/app/routes/core` and workspace routes under `apps/web/app/(all)/[workspaceSlug]` expose Time and settings. Use `apps/web/components`, `services`, `store` and `hooks/store` for views and data. Share types through `packages/types` and strings through `packages/i18n`.
- `apps/api/plane/tests` covers permissions, transactions, contracts, jobs and performance fixtures. The [quickstart](quickstart.md) describes cross-surface checks.

## Implementation sequence

1. Establish rollout, settings, models and shared access and mutation paths. Reuse project lead, user timezone and project tracking flag. Cover archived issues, date and duration normalization, activity and issue deletion checks.
2. Add entry APIs, global timer and workspace shell controls. Add the Time tab on full and peek work-item surfaces. Build the weekly grid with stable rows, recents, reference resolution and transactional CSV preview/apply.
3. Add versioned submission and review, routing preview, comments, rejection and batch approval. Integrate notifications after commit. Enforce locks in every existing mutation and deletion entry point.
4. Add finance rates, scoped report queries and saved definitions. Profile aggregates and coalesce concurrent cache fills within each viewer scope. Generate export snapshots in background, authorize download and sent transitions, and coordinate export lifecycle with reopening.
5. Add encrypted feed settings, periodic and manual sync, owner-only suggestions and atomic conversion. Integrate authorized private connectors through operator configuration.
6. Measure adoption by project, active person and source, review turnaround and outcomes, calendar connection and conversion health, and report latency and cache reuse using existing instrumentation. Keep secrets, descriptions and rates out of telemetry. Verify Cloud entitlements and self-managed flag behavior at the rollout milestones in the spec.

## Design artifacts

- [Research decisions](research.md)
- [Data model and transitions](data-model.md)
- [API and UI contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
