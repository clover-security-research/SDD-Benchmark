# Implementation Plan for Workspace Dashboards, Scheduled Digests & Sharing

**Branch** `001-workspace-dashboards` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [INS-2140](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Build a workspace dashboard editor and viewer alongside Analytics. Route every calculation through a scoped Django service. Use saved owner results for scheduled mail and project them into a restricted public representation for Space. Keep external retrieval in workers and the authorized connection test.

## Technical Context

- **Language/Version** — Python 3.12, strict TypeScript 5.8.3
- **Primary Dependencies** — Django 5.2.17, DRF, Celery, RabbitMQ, React 19, React Router, MobX, Recharts, Propel and Plane blocks. Add Pillow for server image rendering.
- **Storage** — PostgreSQL for durable state and dispatch claims, Redis for expiring computations.
- **Testing** — Docker pytest unit, contract and integration suites, blocks Vitest, browser acceptance and timed staging runs.
- **Target Platform** — Cloud and self-managed Linux services, browser web, admin and Space apps.
- **Project Type** — Existing pnpm monorepo with Django API and background workers.
- **Performance Goals** — Under 800 ms p95 populated board at 300 viewers, ≥90% peak reuse, under 300 ms p95 embeds, dispatch within two minutes.
- **Constraints** — 12 columns, 24 widgets, ten-minute maximum result age, revocation checked before serving any materialized output.
- **Scale/Scope** — 20,000 active boards in five minutes requires at least 67 boards/s across workers. Benchmark representative widget mixes and size concurrency from measured service time.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains placeholders only. No ratified gates or exceptions. Apply AGENTS.md for package boundaries, typing, tests, headers, translations and generated migrations.

**After design — pass.** Design stays within existing apps and queues. Include COPYRIGHT.txt headers on new Python and TS/TSX files. Pin Pillow with uv 0.12.21 and commit pyproject.toml and uv.lock. Generate migrations from apps/api with `uv run python manage.py makemigrations db -n workspace_dashboards` and include generated migrations_lockfile.txt. Use workspace:* for internal and catalog: for external JS dependencies. Use translate skill for locale changes and verify key parity. Validation is specified in [quickstart](quickstart.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/api/plane/
  db/{models,migrations}/        workspace dashboard records
  app/{urls,views,serializers}/  authenticated API
  space/                        anonymous API
  license/                      instance switches
  utils/                        query, transport and rendering helpers
  bgtasks/ and celery.py         refresh, delivery and retention
  tests/                        unit, contract and integration
apps/web/
  app/routes/core.ts
  app/(all)/[workspaceSlug]/{(projects),(settings)}/
  components/{workspace/sidebar,dashboards}/
  services/ store/ hooks/store/
apps/space/app/routes.ts
apps/admin/app/routes.ts
packages/{types,blocks,i18n}/src/
```

**Structure Decision** — Follow analytics.service.ts and root.store.ts for typed API access and board-local drafts. Register gated workspace-menu.tsx navigation including guests. Share read-only renderers via @plane/blocks/dashboard with Propel controls. Keep editor actions in web and public routes in Space. Leave Analytics routes and calculations intact.

## Design sequence

1. Establish additive schema, workspace switches, role policy and activity records. Start empty. Implement P1 list, guided creation, sharing, duplication and grid with pointer and keyboard move/resize. Persist validated changes atomically. Clear personal state on identity or board changes and discard late responses after edits.
2. Deliver P1 batched calculations, drill-ins, files and presentation. Group compatible queryset scans, prefetch table relations and fan out active-board refresh by indexed ID ranges every ten minutes. Refresh saved owner keys for openings within seven days without counting background reads as openings. Keep old valid entries available during recomputation within TTL. Isolate external and delivery queues from this sweep.
3. Add P2 source configuration and timed retrieval, digest scheduling and anonymous publication using [model invariants](data-model.md) and [interfaces](contracts/interfaces.md). Provide linked localized help pages for building, scheduling and embedding.
4. Record workspace creation counts, distinct weekly authenticated viewers by board, weekly sends and embed loads, active public fraction, calculation p50/p95, hits/eligible reads, sweep duration and external success fraction and latency by workspace. Use durable weekly rollups for distinct counts and histograms for durations. Exclude secrets and raw responses. Verify [acceptance targets](quickstart.md) before expansion.
5. Target partner beta 2027-02-15, all Cloud plans 2027-03-29 and self-managed 1.13 in April. Deploy schema before workers and clients. Roll back by disabling gates and draining jobs with policy rechecks, preserving saved boards.

## Complexity Tracking

No constitution violations. [Research](research.md) records design choices and tradeoffs.
