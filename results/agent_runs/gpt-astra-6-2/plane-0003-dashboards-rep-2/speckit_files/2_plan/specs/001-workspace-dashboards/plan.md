# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Feature branch** `001-workspace-dashboards` (Spec Kit identifier). The checkout is detached at `18bdefae3`. **Date** 2026-12-25. **Input** [Feature specification](spec.md).

## Summary

Build workspace reporting on Plane’s analytics querysets. Resolve who may open a board separately from which projects contribute to a result. Use one filtered work-item query for the chart, supporting rows and exports. Prepare a distinct aggregate-only representation for publication. Freeze owner-visible results once per email send so recipients receive the same report.

## Technical context

| Area | Implementation decision |
|---|---|
| Runtime | Python 3.12, Django 5.2, Django REST Framework, Celery 5.5 and Beat. Strict TypeScript, React Router, React, MobX, Recharts and TanStack Table in the pnpm/Turbo workspace. |
| Persistence | PostgreSQL for configuration, grants, schedules, delivery records and readings. Redis for scoped ten-minute results, publication gates and coalescing work. Use existing private object storage for short-lived digest artifacts. |
| Deployment | Existing Linux API, worker, scheduler, web, admin and proxy deployments on Cloud and self-managed. Serve exact anonymous page paths through the web frontend and the anonymous API under Plane Space. |
| Verification | Django pytest unit and API contract suites, frontend unit tests using the workspace Vitest convention, browser acceptance and production-shaped load runs. Use the repository’s Docker test stack. |
| Capacity | 24 widgets, 12 columns, 50 displayed items, five schedules and 20 external addresses per schedule. At 300 simultaneous viewers, p95 populated 12-widget board <800 ms. Peak eligible reuse ≥90%. Prepared embed p95 <300 ms. Refresh 20,000 boards in ≤300 seconds. Deliver within two minutes. |

## Constitution check

Before research, the constitution at `.specify/memory/constitution.md` contained only the unratified template. It supplies no enforceable project-specific gates. The checkout’s AGENTS.md governs repository conventions.

After design, the proposed changes fit existing apps, permission boundaries, worker stack and package structure. Require feature unit tests, copyright headers, generated migrations plus lockfile, pinned uv dependencies, catalog/workspace package references, localized UI with locale parity, oxfmt, OxLint and strict TS checks in implementation. No exception is required.

## Project structure

| Repository location | Responsibility |
|---|---|
| `apps/api/plane/db/models`, `db/migrations` under the same package | Workspace-owned records and constraints in [data-model.md](data-model.md). Generate the migration and migrations lockfile through manage.py. |
| `apps/api/plane/app/{urls,views,serializers}`, `apps/api/plane/utils` | App management and scoped reporting, shared query and export services, guarded source client. Extend the scoped Analytics patterns without changing current analytics endpoints. |
| `apps/api/plane/space`, `apps/api/plane/license` | Anonymous projection and unsubscribe endpoints, instance configuration and administration. |
| `apps/api/plane/bgtasks`, `apps/api/plane/celery.py`, `apps/api/templates/emails` | Refresh, external reads, scheduling, snapshot rendering and delivery. |
| `apps/web/app/routes`, `apps/web/components`, `apps/web/services`, `apps/web/store` | Authenticated workspace listing, editor, viewer, presentation, settings and sidebar. Register anonymous page and frame outside workspace layouts. Add help-center entries for construction, delivery and embedding. |
| `apps/admin`, `apps/proxy` | Instance policy controls and route-specific frame headers across CE and all-in-one deployments. |
| `packages/types`, `packages/i18n`, `packages/blocks` | Typed contracts, translated strings and reusable report components where shared. Use Propel primitives. |
| `apps/api/plane/tests/{unit,contract}` | Authorization matrix, query parity, scheduled jobs, serialization, HTTP source policy and concurrent writes. |

## Delivery design

1. **Interactive reporting (FR-001–013).** Gate both navigation and endpoints. Build dashboard identity, grants, duplication and transactional layout first. Use CSS grid with existing pragmatic drag-and-drop and accessible move/resize controls. Keep viewer overrides local to the board session. Hide navigation during presentation and refresh every five minutes. Batch initial widget reads in one request. Resolve relative ranges once in the workspace timezone and combine dashboard and widget predicates by intersection.
2. **External metrics (FR-014–019).** Implement the destination-bound credential, capped client, preview and reading lifecycle in [research.md](research.md). Drive refresh from each widget’s next due time, independently of owner prewarming. Keep configuration and diagnostics out of viewer and anonymous projections.
3. **Delivery (FR-020–024).** Use a UTC due index, local-time recurrence and transactional send claims. Queue manual delivery immediately. Materialize one owner snapshot, render light-mode PNGs and Table CSVs once, then fan out to still-subscribed addresses. Keep delivery work independently routable from refreshes.
4. **Publication (FR-025–030).** Generate anonymous page, iframe and downloads from one explicitly projected aggregate payload. Authorize each read against live publication and policy generations, including requests for a single widget. See [interface contracts](contracts/dashboards.md).
5. **Operations (FR-031–034).** Record opens on authenticated, public and embedded surfaces in buffered last-opened watermarks. Drain before scanning a seven-day indexed window every ten minutes. Partition cursor-based scans and coalesce work by widget identity and current scope. Budget at least 67 boards/s, or 800 widgets/s at 12 per board, before retry headroom. Use measured queue delay, query plans, DB connection limits and worker throughput to size batches and pools.
6. Emit creation and distinct weekly dashboard viewers (pseudonymous browser identity for anonymous sessions), weekly sends, embed loads and published/total board counts. Aggregate by workspace and reporting window. Track widget compute histograms (median/p95), hits/eligible reads at peak, batch wall time and external successes/attempts and latency. Exclude addresses, tokens, source URLs and header values from telemetry. Persist user-visible activity for creation, deletion, changed sharing/public policy and digest send trigger, identifier and recipient count.

## Validation and rollout

Use [quickstart.md](quickstart.md) for correctness, revocation and capacity gates. Additive migrations support initially empty workspaces without historical backfill. Enable by workspace for the 2027-02-15 design-partner beta, extend to all Cloud plans on 2027-03-29 after acceptance and scale gates, then ship self-managed 1.13 in April. Closing the feature gate withdraws routes, public reads and scheduled work while retaining configuration.

## Planning artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/dashboards.md) · [Validation guide](quickstart.md).
