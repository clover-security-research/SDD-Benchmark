# Implementation Plan — Workspace Dashboards

**Feature** `001-workspace-dashboards` · **Checkout** detached HEAD · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add workspace dashboards with collaborative editing, viewer-scoped analytics, personal filters and presentation. Reuse the query pipeline for widget exports and drill-in. Add scheduled owner-scoped email snapshots, a separately projected public aggregate surface, and bounded external JSON polling.

## Technical Context

- **Languages and runtime** — Python 3.12 with Django REST Framework and Celery, TypeScript with React Router, React and MobX.
- **Storage and transport** — PostgreSQL for durable configuration and delivery state, Redis for prepared results, existing Celery broker and Django mail transport.
- **Targets** — Plane web for signed-in dashboards, Plane Space for public and embedded views, existing API and worker deployments for Cloud and self-managed installations.
- **Testing** — Django/pytest unit and app contract suites, existing Vitest suites for shared client services and components, browser acceptance and deployment-level load tests.
- **Performance** — 12 widgets at p95 <800 ms under 300 concurrent viewers with ≥90% eligible reuse, 20,000 active dashboards refreshed within five minutes, warm embeds at p95 <300 ms, and scheduled mail handoff within two minutes.
- **Constraints** — 12 columns and 24 widgets, five digests per dashboard, 20 external recipients per digest, 50 displayed table rows, seven-day activity window, ten-minute saved-filter refresh. External polls use their own interval and a ten-second, 1 MB request budget.

## Constitution Check

**Before research** — The constitution is an unfilled template with no ratified gates. The repository guide governs tooling, tests, migrations, package boundaries, translations and headers.

**After design** — The design stays within existing apps and packages. Generate the migration and lockfile together with Django via uv. Include unit and contract coverage, use Propel primitives and Blocks chart components, maintain locale parity, and include required headers. No exceptions identified.

## Project Structure

```text
specs/001-workspace-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api.md
    └── ui.md

apps/api/plane/
├── db/models/ and db/migrations/
├── app/urls/, app/views/, app/serializers/
├── space/urls/ and space/views/
├── analytics/ and bgtasks/
└── tests/unit/ and tests/contract/
apps/web/
├── app/routes/core.ts
├── components/workspace/sidebar/ and components/dashboards/
└── store/
apps/space/
apps/admin/
packages/{services,types,blocks,i18n}/
```

Keep dashboard permissions and configuration in the app API, computation in analytics, background work in Celery, public reads in the Space API, and instance policy in existing instance settings. Place reusable typed service and visual contracts in existing workspace packages.

## Phase 0 — Research

[Research decisions](research.md) resolve authorization, query semantics, cache freshness, anonymous delivery, scheduling, source restrictions and UI integration.

## Phase 1 — Design

1. Establish dashboard persistence, role checks, versioned edits and policy. Wire the sidebar, dashboard builder, scoped results, personal filters, duplication, presentation and exports (FR-001–008, FR-021).
2. Add prepared results and bounded refresh fan-out. Make scope and revocation checks mandatory at every read and artifact delivery boundary (FR-007, FR-018–019).
3. Add external source setup, protected credentials and polling. Build digest delivery and anonymous projection on the same query and rendering primitives with dedicated audience policies (FR-009–020).
4. Wire action events, timing and reuse metrics, and help content. Validate all surfaces with the [quickstart](quickstart.md). Use the workspace flag for Cloud design-partner beta on 2027-02-15, Cloud GA on 2027-03-29 and self-managed 1.13 in April 2027 (FR-021–022).

The [data model](data-model.md), [API contract](contracts/api.md) and [UI contract](contracts/ui.md) define Phase 1 interfaces. The latency, throughput and beta usability targets require measurement against the implemented feature.
