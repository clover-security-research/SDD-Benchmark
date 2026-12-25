# Implementation Plan: Workspace dashboards, scheduled digests and sharing

**Feature** `001-workspace-dashboards` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Feature specification](spec.md)

## Summary

Build saved workspace reports alongside Plane's personal home dashboard. One query service evaluates a validated widget definition against an explicit audience. Interactive requests use the viewer's projects. Email and publication use the current owner's projects and saved defaults, with separate serializers for recipient detail and anonymous aggregates. Authorization precedes every result lookup, including exports and individual widget reads.

## Technical Context

| Area | Design |
| --- | --- |
| Platform | Linux Cloud and self-managed Plane, Python 3.12, Django 5.2, DRF, PostgreSQL 15, Redis-compatible Valkey, Celery 5.5 with RabbitMQ and beat |
| Clients | Strict TypeScript, React Router, React, MobX, Recharts, Propel primitives and Plane blocks. Use existing pnpm catalog and uv lock conventions. |
| Persistence | PostgreSQL holds definitions, policy, schedules and readings. Cache versioned computations in Redis for at most 600 seconds. Delivery workers share a private immutable render for each send. |
| Testing | Django pytest unit and contract suites in the isolated Docker stack, frontend type/lint/locale checks, browser and SMTP acceptance runs, instrumented load runs. |
| Bounds | 12 columns, 24 widgets, 50 displayed table rows, five digests and 20 external addresses per digest. Anonymous responses use aggregate-only schemas. |
| Capacity targets | For 300 viewers and 12 widgets, p95 load under 800 ms and peak reuse at least 90%. Refresh 20,000 active dashboards in five minutes. Warm embed p95 under 300 ms with no definition lookup. Dispatch scheduled mail within two minutes. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains unratified template fields and establishes no project-specific gates. Apply the repository development guide for code placement, dependency management, migrations, tests and translations.

**After design — pass.** The design uses existing applications and workers. The implementation must generate the migration and lockfile together, include unit tests and copyright headers for new source, and synchronize every locale. The load targets remain acceptance gates to measure against the implementation.

## Project Structure

### Documentation (this feature)

| Artifact | Purpose |
| --- | --- |
| [Research](research.md) | Integration evidence, decisions and alternatives |
| [Data model](data-model.md) | Ownership, constraints, revisions and state transitions |
| [Interface contracts](contracts/dashboards.md) | Authenticated operations, public representations and delivery |
| [Quickstart](quickstart.md) | Developer setup, acceptance scenarios and capacity checks |

### Source code (repository root)

| Area | Planned changes |
| --- | --- |
| `apps/api/plane/db/models`, `db/migrations` | Add report-specific models and indexes. Keep personal dashboard preferences independent. |
| `apps/api/plane/app/{urls,views,serializers}` | Workspace report authoring, access checks, picker/query service, typed filters and export contracts. Adapt Analytics predicates and measures. |
| `apps/api/plane/space`, `license` | Serve anonymous report DTOs and expose instance dashboard settings alongside existing public and instance APIs. |
| `apps/api/plane/bgtasks`, `celery.py` | Due-work dispatch, owner precomputation, external readings, digest rendering, delivery and activity events. |
| `apps/web/app/routes`, `apps/web/components`, `apps/web/store` | Register the workspace list, editor, presentation and settings. Keep report selection and personal overrides local to the open workspace session. |
| `apps/space/app`, `apps/proxy` | Add standalone signed-out report and embed loaders. Route the specified root paths through both CE proxy variants to Space. |
| `apps/admin`, `packages/{services,types,constants,i18n}` | Admin toggles, API clients, shared DTOs, feature flags and copy. Add linked help articles for building, digests and embedding. |
| `apps/api/plane/tests/{unit,contract}` | Cover access, filtering, clone isolation, external reads, calendar scheduling, cache eligibility and public schemas. |

## Delivery sequence

1. Land gated, additive models, shared authorization and management endpoints. Existing workspaces begin empty. Audit changes alongside the successful writes.
2. Deliver P1 through the workspace sidebar, builder, bulk widget reads, saved grid, session filters, presentation, duplicate and exports. Ship query correctness and membership-change tests with the service.
3. Add external widgets and workspace source settings. Deliver the digest scheduler and mail renderer against the same saved definition. Add publication, revocation and aggregate-only rendering, then exercise every surface with warmed results.
4. Instrument workspace creations, distinct weekly dashboard viewers, sends and embed loads, published fraction, median/p95 computation, eligible result reuse, refresh duration and workspace fetch success/latency. Use structured events for per-entity counts and bounded metric dimensions. Gate Cloud design partners on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed on the specified 1.13 release in April 2027. Disable the workspace gate to suspend surfaces and workers while preserving configuration.
