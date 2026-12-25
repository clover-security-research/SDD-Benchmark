# Implementation Plan: Live Data Tables

**Branch** `001-live-data-tables` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [Live Data Tables](spec.md)

## Summary

Publish read-only connection, link and Sheets results through a versioned document block. Resolve authority from current Outline state, fetch equivalent requests once on the server and project each block separately. Keep durable, audience-specific rows outside collaborative content. Shares and exports only read saved values.

## Technical Context

- **Language/version** — Strict TypeScript 7, Node.js 22.23.5+ within 22 or supported 24/26 engines, Yarn.
- **Primary dependencies** — React 19, MobX 6, styled-components, ProseMirror, Y.js, Koa 3, Zod 4, Sequelize 6, Bull 4, @fast-csv/parse and Google OAuth.
- **Storage** — PostgreSQL for bindings, grants, results and attempts. Redis for queues, ephemeral locks and rate limits.
- **Testing** — Collocated Vitest tests, real PostgreSQL/Redis concurrency checks, controlled HTTP and Google fixtures, browser and accessibility trials.
- **Target platform and project type** — Outline web monorepo, cloud and self-hosted servers, responsive clients and custom-domain shares.
- **Performance goals** — Median fresh page overhead ≤50 ms, ≥90% ordinary reuse, one retrieval across 30 equivalent pages per interval. Batch indexed result lookups and defer offscreen rendering.
- **Constraints and scale** — 50 preview rows, 5,000 total rows, 20 pages, five redirects per page, 10 MB and 15 seconds per retrieval. No write-back, calculations or joins.

## Constitution Check

Before research — Pass. The constitution is an unratified template with no operative gates. Apply AGENTS.md and the spec. Keep the existing stack, enforce policy before data access and use transactional persistence.

After design — Pass. The [model](data-model.md) separates document state from authority and uses guarded publication. The [contracts](contracts/interfaces.md) constrain disclosure and the [validation guide](quickstart.md) covers failure and concurrency. No exceptions required.

## Project Structure

### Documentation

`specs/001-live-data-tables/` contains spec.md, plan.md, [research.md](research.md), data-model.md, contracts/interfaces.md and quickstart.md. Task generation is separate.

### Source code

Planned changes within existing boundaries, with tests beside their subjects.

| Location | Responsibility |
| --- | --- |
| shared/editor/nodes/LiveDataTable.ts, shared/editor/plugins/RepairPlugin.ts, shared/editor/rules | Shared schema, ID repair through RepairPlugin, portable parsing and serialization |
| app/editor/menus/block.tsx, app/editor, app/scenes/Settings | Discovery, accessible node view, mapping dialog, directory, consent and reassignment |
| app/stores, app/models | MobX directory and per-session batched reads via KeyedCoalescedFetch, invalidate on account, share or config change |
| server/routes/api, server/policies, server/presenters | Thin validated RPCs, document and source policies, allowlisted response shapes |
| server/models, server/migrations, server/commands | Sequelize records, indexes, lifecycle reconciliation and transactional publication |
| server/utils, plugins/google/server | Scoped transport, parsing, redaction, OAuth and range checks |
| server/services/cron.ts, server/queues/tasks, server/queues/processors | Five-minute dispatch, refresh, expiry, membership and document events |
| server/models/helpers/DocumentHelper.tsx, server/queues/tasks/Export*Task.ts, server/editor | Authorized static projection, archive and import paths |
| server/env.ts, server/logging | Operator override and content-free instrumentation |

## Integration sequence

1. **Foundation (FR-01–07, 24–25)**. Introduce additive Sequelize CLI migrations, shared policy gates, connection directory, encrypted replacement and audit events. Apply the transport contract to every source operation. Deploy readers for the new node before enabling writers across collaboration servers.
2. **Publication (FR-08–15, 22–23)**. Connect the editor to preview, approval and post-save reconciliation. Bind only verified current nodes. Populate on insertion, share retrieval work across eligible blocks, and implement isolated diagnostics, local controls and scheduler. Reconcile on persisted document changes including API edits and restores. Read paths reject stale bindings even during event lag.
3. **Ownership (FR-16–19)**. Add member consent, approval, takeover and revocation checks. Use immediate source and membership state checks independently of asynchronous cleanup. Expose per-item recovery and retention deadlines.
4. **Distribution (FR-20–21)**. Integrate share and export projections, Markdown fallback consumption and JSON import. Verify every story before exposure.

## Release and operations

Propose LIVE_DATA_TABLES_ENABLED default true as a hard override. Require both instance enablement and release eligibility on UI, RPC, OAuth, export projection, scheduler and worker paths. Before 2027-03-01 UTC keep production closed, then allow designated partner team IDs until 2027-04-27 UTC when general availability begins. Use injected clocks for tests. On disable cancel in-flight work, reject publication and preserve inert blocks. Keep expiry cleanup active. Roll back exposure before binaries and retain schema and node readers.

Audit actor, team, action and time for connection mutations and internal access changes. Record block ID, category, status, duration, bytes, rows and reuse per load without payloads or addresses. Aggregate by category for errors and p95 retrieval time, excluding cache hits from retrieval latency. Use low-cardinality metric labels. Track adoption and support separately as described in quickstart.

## Complexity Tracking

No constitutional violations.
