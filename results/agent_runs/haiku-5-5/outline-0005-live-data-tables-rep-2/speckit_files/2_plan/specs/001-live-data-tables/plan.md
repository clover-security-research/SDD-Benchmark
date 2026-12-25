# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a `/data` block to Outline documents that renders rows from an HTTP JSON/CSV source. Admins define reusable **connections** (base URL, sign-in method, encrypted secret, reader-identity header, collection availability). Editors insert a **data table block** from a connection, a public link, or a Google Sheets range. Table configuration is stored in the document content; fetched rows are stored separately as **table results**, shared by every table with the same source identity.

Technical approach, grounded in the existing codebase:

- **Document content**: a new ProseMirror block node (`dataTable`) in `shared/editor/nodes/`, following the `ReactNode`/`Embed` pattern. Its attributes hold the configuration only, so revision history, copy/paste, duplication, templates, moves and JSON export pick it up with no extra storage.
- **Results and caching**: a new Postgres model `DataTableResult` keyed by a hashed source identity (and reader identity when reader identity is on). Redis (`Redis.ephemeralClient`) holds short-lived single-flight locks, the "viewed in the last 7 days" index, and the manual-refresh burst guard.
- **Outbound fetching**: a new command that calls the existing `server/utils/fetch.ts`, which already applies the `requestFilteringAgent` SSRF rules. "Reach internal services" maps to its `allowPrivateIPAddress` option.
- **Secrets**: a new `DataConnection` model that stores the secret with the `@Encrypted` decorator, like `IntegrationAuthentication`. Secrets never appear in presenters, inspector output, cURL output, logs or exports.
- **Google Sheets**: a new per-user `UserGoogleAccount` model (encrypted refresh token, read-only `spreadsheets.readonly` scope) reached through the existing Google OAuth flow. Google calls go through the same fetch wrapper.
- **Refresh**: a cron-triggered task (existing `server/routes/api/cron` mechanism) refreshes due results for sources viewed in the last 7 days. Opening a document only reads cached rows and, when they are stale, enqueues a background refresh.
- **Inspector and cURL**: derived from the stored, credential-redacted request record. The cURL command uses a placeholder for the credential.
- **Operator switch and rollout gate**: an environment setting disables the feature instance-wide. A design-partner allowlist of team IDs gates it until general availability (see research.md, D-08).

## Technical Context

**Language/Version**: TypeScript (strict mode), Node.js (version pinned by the repo's `package.json` engines field)

**Primary Dependencies**: Koa with the RPC-style `server/routes/api` routers, Sequelize and sequelize-typescript, Bull queues via `server/queues`, React 18 with MobX and styled-components on the client, ProseMirror via `shared/editor`, `node-fetch` through `server/utils/fetch.ts`, `ipaddr.js` through the vendored request filtering agent, `csv-parse` (or an equivalent CSV parser already in the dependency tree; see research.md, D-05)

**Storage**: PostgreSQL (two new tables: `data_connections`, `data_table_results`, plus `user_google_accounts`) and Redis (`Redis.ephemeralClient` for locks and rate limits, `RedisPrefixHelper` keys for the viewed index)

**Testing**: Vitest. Colocated `*.test.ts` files for server commands, utilities, policies, routes and the shared editor node. Server tests that use `vi.mock` start with `// @vitest-isolate true`. The outbound HTTP and Google API are mocked in the repo's mocks folder.

**Target Platform**: Self-hosted and cloud Outline server (Linux containers), web client on desktop and mobile browsers, public shares on custom domains, HTML/Markdown/PDF/JSON exports

**Project Type**: Web application (Koa API and background workers in `server/`, React SPA in `app/`, shared editor in `shared/`, Google auth in `plugins/google/`)

**Performance Goals**:
- A reader who has a cached result within its refresh interval sees rows within 2 seconds (SC-002). Opening a document never waits on a source request when a cached result exists (FR-019).
- Opening a document with cached tables is no slower than opening one with ordinary tables, within 50 ms at the median (SC-003). Results load in a separate request after the document, never inside the document payload.
- Result reads are a single indexed lookup on `(sourceKey, readerKey)`.

**Constraints**:
- Rows are capped at 5,000 per table; responses are capped at 10 MB and fetches time out after 15 s; redirects are capped at 5 hops; pagination follows at most 20 pages (FR-010, FR-013, FR-014, FR-011).
- At most one source request per source identity per refresh interval (FR-021, SC-004), except reader-identity tables (FR-022). Manual refresh is governed by decision D-06.
- Preview and refresh are limited to 20 per minute per user (FR-050).
- Secrets are never returned after save (FR-002, SC-008). Credentials are stripped from inspector output, cURL output, logs and exports.
- Outbound requests use the SSRF filter. Private addresses are refused unless "Reach internal services" is on (FR-048).
- Google access is never used after a member is suspended or removed (FR-045, SC-009).
- The feature is off instance-wide when the operator disables it (FR-049).

**Scale/Scope**: Design-partner beta with five workspaces (spec Assumptions). Expected GA load is one result per distinct source identity per interval, with up to 5,000 rows per result. Background refresh covers only sources viewed in the last 7 days (FR-023).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules. No constitutional gate can be evaluated, so none is enforced here. Recorded as decision D-00 in research.md.

The repository's governing rules from `AGENTS.md` are applied as gates instead:

| Gate | Status | Notes |
|------|--------|-------|
| Sequelize models in `server/models/`, migrations via `yarn sequelize migration:create` | PASS | Three new models and one migration per table. |
| Policies in `server/policies/` (cancan) for every data access | PASS | New `dataConnection` and `dataTable` policies. |
| Secrets encrypted at rest, never shown after save | PASS | `@Encrypted` columns. Presenters omit secret fields. |
| `sanitizeUrl()` for `href`/`src` from user data in `toDOM` | PASS | Applies to the block's source-link display. |
| Use `RepairPlugin` for ID repair in editor plugins | PASS | Column keys and missing block attributes are repaired through `RepairPlugin`. |
| `isLocalDocChange` guard in plugins that change the document | PASS | Only if a plugin is added that changes the document on `appendTransaction`. |
| Limits enforced while consuming untrusted bodies | PASS | 10 MB byte limit enforced during streaming, not after buffering. |
| `Redis.ephemeralClient` for request-path caches, locks and rate limits | PASS | Locks, viewed index and burst guards. |
| `rateLimiter` middleware on sensitive endpoints | PASS | 20 per minute per user on preview and refresh. |
| Audit events for connection changes | PASS | Create, update, delete and reach-internal setting. |
| Cron tasks use the existing cron route and `CronTask` base | PASS | Background refresh and cleanup. |
| Document every exported function with JSDoc | PASS | Required for new commands, utilities and models. |
| No new `.md` files outside `specs/` | PASS | Only Spec Kit documents are created. |

**Result**: PASS. No unjustified violations. The Complexity Tracking table records the one justified addition, the new Google account model.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── spec.md              # Input (existing)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions D-00 to D-12
├── data-model.md        # Phase 1 output: entities, fields, rules, state
├── quickstart.md        # Phase 1 output: validation and run guide
├── contracts/
│   ├── api.md           # HTTP API contract for connections, tables, results, Sheets account
│   └── document-block.md # Block attributes, Markdown and JSON representation, share and export rendering
├── checklists/          # Existing
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
server/
├── models/
│   ├── DataConnection.ts              # NEW: admin-managed HTTP connection; @Encrypted secret
│   ├── DataConnection.test.ts         # NEW
│   ├── DataTableResult.ts             # NEW: cached rows per source identity and reader key
│   ├── DataTableResult.test.ts        # NEW
│   ├── UserGoogleAccount.ts           # NEW: per-member read-only Google link; @Encrypted refresh token
│   └── index.ts                       # UPDATE: register models
├── migrations/
│   └── <timestamp>-add-data-tables.js # NEW: data_connections, data_table_results, user_google_accounts
├── policies/
│   ├── dataConnection.ts              # NEW: read for members, update/delete for admins
│   ├── dataConnection.test.ts         # NEW
│   └── index.ts                       # UPDATE: register policy
├── commands/
│   ├── dataConnectionCreator.ts       # NEW: create/update/delete with audit Event
│   ├── dataTableRefresher.ts          # NEW: single-flight fetch, freshness check, result write
│   ├── dataTableRefresher.test.ts     # NEW
│   └── googleAccountDisconnecter.ts   # NEW: revoke and delete UserGoogleAccount on offboarding
├── utils/
│   ├── dataTables/
│   │   ├── sourceKey.ts               # NEW: hashed source identity, reader key
│   │   ├── requestBuilder.ts          # NEW: join base URL and path, apply sign-in method
│   │   ├── pagination.ts              # NEW: Link rel=next, top-level next, links.next; loop and page cap
│   │   ├── parseResponse.ts           # NEW: JSON array selection, CSV header row, parse errors
│   │   ├── redactRequest.ts           # NEW: credential placeholders for inspector and cURL
│   │   ├── toCurl.ts                  # NEW: cURL formatter with placeholder
│   │   ├── *.test.ts                  # NEW: colocated
│   ├── RedisPrefixHelper.ts           # UPDATE: data table keys
│   └── fetch.ts                       # EXISTING: reused with allowPrivateIPAddress from team setting
├── queues/
│   ├── tasks/
│   │   ├── RefreshDataTablesTask.ts   # NEW: CronTask, refreshes due sources
│   │   ├── CleanupDataTableResultsTask.ts # NEW: 30-day retention for removed connections
│   │   └── index.ts                   # UPDATE: register tasks
│   └── processors/
│       └── UserSuspendedProcessor.ts  # UPDATE: revoke Google access for Sheets authors
├── routes/api/
│   ├── dataConnections/               # NEW: index.ts, dataConnections.ts, schema.ts
│   ├── dataTables/                    # NEW: index.ts, dataTables.ts, schema.ts (preview, results, refresh, inspect)
│   └── googleSheets/                  # NEW: connect callback, disconnect (uses plugins/google OAuth wiring)
├── presenters/
│   ├── dataConnection.ts              # NEW: no secret fields
│   ├── dataTableResult.ts             # NEW
│   └── index.ts                       # UPDATE
└── env.ts                             # UPDATE: DATA_TABLES_ENABLED, DATA_TABLES_TEAM_IDS

shared/
├── editor/
│   ├── nodes/
│   │   ├── DataTable.tsx              # NEW: ReactNode block with attrs and markdown serializer
│   │   ├── DataTable.test.ts          # NEW: parse/serialize/parse round trip, lists and blockquotes
│   │   └── index.ts                   # UPDATE: register node
│   └── lib/markdown/                  # UPDATE if the serializer needs a shared helper
└── types.ts or shared/types/          # UPDATE: DataTableSourceType, RefreshInterval, DataConnectionAuthType

app/
├── editor/
│   ├── components/DataTable/          # NEW: block view, picker dialog, preview, inspector, column editor
│   ├── components/BlockMenu.tsx       # UPDATE: /data menu entry
│   └── extensions/                    # UPDATE if a plugin is needed for repair
├── models/
│   ├── DataConnection.ts              # NEW: MobX model
│   └── DataTableResult.ts             # NEW
├── stores/
│   ├── DataConnectionsStore.ts        # NEW: list and admin CRUD
│   └── DataTableResultsStore.ts       # NEW: KeyedCoalescedFetch by source identity
└── scenes/Settings/
    ├── Data.tsx                       # NEW: Settings → Data (list for members, editor for admins)
    └── Integrations.tsx               # UPDATE: Google Sheets connection entry

plugins/google/server/auth/google.ts   # UPDATE: read-only spreadsheets scope for Sheets connection flow
```

**Structure Decision**: Web application layout that follows the existing repo. Server business logic goes in `server/commands` and `server/utils/dataTables`, not in routes. Models and policies follow the existing directories. Block rendering and serialization live in `shared/editor/nodes`, with the React view in `app/editor/components`. Settings UI goes in `app/scenes/Settings`. No new top-level directories are created. Tests are colocated, and no new test directories are added.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No unjustified violations. One addition is justified below.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate `UserGoogleAccount` model (not reused from `IntegrationAuthentication`) | Google Sheets tables need a per-member, read-only Google credential that can be revoked when that member is suspended or removed (FR-045). `IntegrationAuthentication` is team-scoped and tied to integrations and collections, not a personal account. | Reusing `IntegrationAuthentication` would mix personal offboarding rules into team integration records and would change the team integration lifecycle. |
