# Implementation Plan — Live Data Tables

**Branch** `001-live-data-tables` (Spec Kit identifier, detached checkout) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Publish a read-only ProseMirror block backed by authorized, durable server results. Keep settings in document history. Resolve rows separately for each permitted audience. Deliver connection and link publication, automatic reuse and Sheets ownership first, then diagnostics and round-trip export before release.

## Technical Context

- **Language/version** — Strict TypeScript 7, Node 24.22.3+ within 24.x, Yarn 4.18.
- **Primary dependencies** — React 19, styled-components, MobX, ProseMirror, Y.js, Koa, Zod, Sequelize 6, @fast-csv/parse and existing queues.
- **Storage** — PostgreSQL for grants, snapshots and usage. Redis.ephemeralClient for request locks, throttling and transient state.
- **Testing** — Collocated Vitest, database integration, controlled HTTP and Google fixtures, browser and print validation.
- **Target platform/project type** — Outline’s cloud and self-hosted web monorepo, responsive desktop/mobile and public custom domains.
- **Performance goals** — Warm median within 50 ms of static tables, ≥90% routine reuse, one retrieval for 30 equivalent opens.
- **Constraints and scope** — Three source types, 50-row previews, 5,000 rows, 20 pages, five redirects, 15 seconds and 10 MB per HTTP request. No write-back or computation.

## Constitution Check

Pre-research pass. The constitution contains unratified template placeholders and no enforceable articles. Apply repository guidance and the feature requirements. Post-design pass. The design uses existing layers, explicit authorization, bounded reads, encrypted storage, transactional changes, local editor repair and targeted tests. No exceptions or unresolved choices.

## Project Structure

### Documentation

- [Research](research.md)
- [Data model](data-model.md)
- [API contract](contracts/api.md)
- [Validation guide](quickstart.md)

### Source code

| Location | Planned responsibility |
|---|---|
| shared/editor/nodes/index.ts, shared/editor/plugins/RepairPlugin.ts, shared/types | Register atom, reuse repair mechanism, define versioned discriminated settings |
| app/editor/menus/block.tsx, app/editor, app/stores, app/scenes/Settings | /data wizard, node view, batched result store, Data and Integrations settings |
| server/models, server/migrations, server/policies, server/presenters | Persist and authorize records, project safe responses |
| server/routes/api, server/commands, server/utils, plugins/google/server | RPC schemas, binding reconciliation, retrieval and separate Sheets consent |
| server/queues/tasks, server/services/cron.ts, server/routes/api/cron | Refresh, cleanup, export, internal and external scheduling |

**Structure decision** — Extend existing services. Use Sequelize CLI migrations, add nullable references and indexes before enabling workers, register schemas everywhere even when disabled. Roll back by disabling activity while preserving stored content.

## Phase 0 — Research

[Decisions and alternatives](research.md) resolve permissions, cache lifetime, ownership, parser and rollout choices.

## Phase 1 — Design

### Publication and retrieval (FR-01–07, FR-10–11)

Settings → Data lists safe metadata for members and admin-only management. Settings → Integrations → Google Sheets manages personal consent separately from login. Offer From a connection, From a link and From Google Sheets under /data. Preview before insertion, select root or nested arrays, use CSV/Sheet first-row headings and order or rename fields. Existing Sheet edits retain author until verified Use my Google account. Serialize token renewal under the grant lock and recheck account state before each outbound call.

Use server/utils/fetch.ts with per-call private-address policy and manual redirects. Resolve relative paths beneath the base prefix even with a leading slash. Reject traversal, encoded separators, userinfo, protocol-relative overrides and protected header/query collisions. Validate scheme and resolved addresses at connection time on every hop including tests and pagination. Require equivalent proxy enforcement or fail closed. Reject authenticated hops outside the allowed origin and base path. Rebuild credentials and both X-Outline-User-Email and X-Outline-User-Id only for authorized requests with identity enabled for the latter two. Public links carry neither. Keep Google tokens on fixed provider endpoints.

Abort on deadline or streamed decoded byte overflow. Follow Link rel=next, then next, then links.next, resolving relative to the final response URL. Detect loops. Read one extra row or use continuation evidence to mark partial only when more data exists at a cutoff. Request bounded Sheets ranges including a lookahead row. Count data rows across pages excluding headings. Stop preview at 50.

### Scheduling and lifecycle (FR-08–13)

Batch authorized lookups. Return recent snapshots immediately. On cold or expired signed-in reads enqueue one automatic retrieval per digest and return loading or dated rows. Recheck freshness under a renewable Redis lease and atomic PostgreSQL generation claim. Losers reuse the winner. Recover abandoned claims after expiry. Publish conditionally after rechecking source, audience, current binding and permissions. Notify via ID-only WebSocket invalidation and refetch on reconnect. Evict client rows on access loss or audience change.

Extend CronTask interval and staggering map, internal scheduler and external cron runner/schema to five minutes. Scan indexed batches of scheduled usages viewed within seven days. Reauthorize the recorded viewer and document before work. Use the shortest active scheduled interval from last success. Manual-only usage never triggers automatic work. Resume dormant usage on authorized access. On failure retry at next tick or explicit refresh, suppress interim automatic retries. Forced refresh bypasses freshness. Schedule optional jobs non-fatally after commit. Apply [offboarding transitions](data-model.md) synchronously and expose Needs a new owner with consent and per-table outcomes.

### Presentation and portability (FR-14–17)

Render escaped cells using normal table styles, horizontal mobile overflow, accessible sortable headings, local filter and windowed large bodies. Show relative time, partial and stale notices, Data not loaded yet, Source removed or editor Reconnect Google as applicable. Shares including custom domains never fetch upstream. Anonymous personalized views prompt sign-in. Use [Inspect and CSV contracts](contracts/api.md).

Reconcile copies in documentDuplicator, documentImporter, template instantiation and paste. For documents.export and ExportDocumentTreeTask build a temporary saved-only projection before DocumentHelper HTML/Markdown serialization. Include personal rows only for the requesting user’s private export. Render all permitted rows for print including browser Save as PDF and HTML-based PDF where supported. Preserve live attributes in ExportJSONTask. Pair a versioned base64url metadata comment with one adjacent Markdown table, consume both as one node on valid import, retain readable fallback on malformed metadata. Preserve list and quote prefixes and test nested round trips.

### Rollout and measurement (FR-18–19)

DATA_TABLES_ENABLED defaults true. Require operator enablement and either allowlisted partner from March 1, 2027 UTC or general availability from April 27, 2027 UTC. Apply to client capabilities, routes, workers and exports. Disabled nodes remain inert without rows. Audit connection mutations and network preference changes with actor and team. Emit table ID, source type, status, duration, bytes, rows and reuse only, excluding content and addresses. Aggregate errors by source, reuse and retrieval p95. Validate SC-01–06 in [quickstart](quickstart.md).

## Complexity Tracking

No constitution violations.
