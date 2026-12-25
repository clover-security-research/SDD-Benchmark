# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 decisions are in [research.md](./research.md), entities in [data-model.md](./data-model.md), interface contracts in [contracts/](./contracts/), and the validation guide in [quickstart.md](./quickstart.md).

## Summary

A `dataTable` block inside a document fills itself from one of three sources: a workspace connection (HTTP JSON or CSV, configured by an admin), a public CSV or JSON link, or a Google Sheets range read with a member's Google account. The table configuration lives in the document content, so revisions, copy/paste, templates, and JSON export carry it. Fetched rows live in a separate result store keyed by the normalized request, so one result serves every document and reader that makes the same request, and results survive restarts and are displayed after they expire.

Technical approach:

- **Editor**: a new atom block node `dataTable` in `shared/editor/nodes/`, a `/data` entry in the block menu (`app/editor/menus/block.tsx`), and an insert dialog with a 50-row preview, column selection, and refresh interval. Repair of missing IDs uses `RepairPlugin`.
- **Server fetch engine**: a single outbound pipeline in `server/utils/dataTables/` built on the existing `server/utils/fetch.ts` and `requestFilteringAgent`. It enforces the 15 s timeout, the 10 MB streaming cap, 5 redirect hops with credential stripping across origins, pagination (20 pages / 5,000 rows), and the private-address rule controlled by **Reach internal services**.
- **Freshness and sharing**: a Redis-coalesced refresh (`MutexLock` on the request hash, `Redis.ephemeralClient`) so the source gets at most one request per interval per request hash. A `CronTask` refreshes tables viewed in the last 7 days.
- **Access**: reads go through the document policy; connection management is admin-only; Sheets authorship uses the existing `UserAuthentication` record with an added read-only Sheets scope on the Google plugin.
- **Shares and exports**: public shares read the result store only and never call a source. HTML, Markdown, and PDF exports replace each `dataTable` node with a static table built from its last result. JSON export keeps the node attributes.

## Technical Context

**Language/Version**: TypeScript 5.x in strict mode, Node.js (version pinned by the repository's `package.json` engines field), React 18 for the client.

**Primary Dependencies**: Koa with the existing RPC-style `/api/` routes and `server/routes/api/*/schema.ts` validation; Sequelize with `sequelize-typescript` models; MobX stores in `app/stores/`; ProseMirror via `shared/editor/`; Bull queues via `server/queues/`; `node-fetch` through `server/utils/fetch.ts`; `@fast-csv/parse` (already a dependency, see research.md R-05); the existing Google OAuth plugin (`plugins/google/`) and `passport`.

**Storage**: PostgreSQL for connections, the data-table index, and results (JSONB rows with a size cap); Redis for locks, coalescing, and rate limits (ephemeral client); the existing document `content` column for table configuration.

**Testing**: Vitest (`yarn test <file>`), server tests co-located as `*.test.ts` using `server/test` helpers and `__mocks__`. Outbound HTTP is tested against a local fixture server and the `vi.mock` isolation rule (`// @vitest-isolate true`). The `verify-outline` skill covers end-to-end browser checks.

**Target Platform**: Self-hosted Linux deployments and the Outline cloud service, served through the existing web client (responsive, including mobile read-only view).

**Project Type**: Web application (monorepo: `app/` React client, `server/` Koa API and workers, `shared/` editor and types, `plugins/` for Google and the feature's outbound integration hooks).

**Performance Goals**: A document with live tables opens with a stored result within 50 ms of a document with ordinary tables (SC-004). Source requests: at most one per refresh interval per request hash (SC-003). Streaming cap: a 10 MB response is aborted during receipt (FR-017). Rows: 5,000 per table (FR-016).

**Constraints**: Credentials never leave the connection origin (FR-015). Secrets are encrypted at rest, masked in inspector, snapshots, cURL, exports, and logs (FR-002, FR-042). Requests to private addresses follow **Reach internal services** (FR-050). Preview and refresh are limited to 20 per minute per user (FR-051). The feature is gated by the `dataTables` team flag and the `DATA_TABLES_ENABLED` env setting (FR-056). Results are not wiped with the short-term cache (FR-026).

**Scale/Scope**: First release covers HTTP JSON/CSV sources, public links, and Google Sheets. One result row per distinct request hash, with rows limited to 5,000. Design-partner rollout on a flag, then GA.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders `[PRINCIPLE_1_NAME]` through `[GOVERNANCE_RULES]`, no ratified version). It defines no principles or gates, so no gate can be evaluated against it. In its place, this plan applies the repository's own rules from `AGENTS.md`, which are binding for the implementation:

- Business logic in `server/models/` methods or `server/commands/`; routes stay thin; presenters format responses.
- Policies in `server/policies/` with cancan-style checks before any data access.
- Database changes via `yarn sequelize migration:create`, indexes for each query path, transactions for multi-table writes.
- Secrets encrypted with the existing `@Encrypted` decorator and never presented.
- Outbound URLs limited by the existing request-filtering agent; redirect and pagination handling stops credentials at the origin.
- Editor repair in `RepairPlugin`; other `appendTransaction` changes guarded with `isLocalDocChange`.
- Markdown serializer changes follow the blank-line rule in the block serializers.
- Tests co-located; mock external dependencies in `__mocks__`.

**Result**: PASS under the repository rules. No unjustified violations, so the Complexity Tracking table is not needed. Re-check after Phase 1: PASS (see the post-design check below).

**Post-design re-check**: The design adds two tables (`data_connections`, `data_table_results`) and one index table (`data_tables`), a fetch module, a cron task, and one editor node. Each is needed by a functional requirement; none duplicates an existing mechanism (research.md R-02, R-08). PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions R-01 to R-12
├── data-model.md        # Phase 1 output: entities, fields, states, indexes
├── quickstart.md        # Phase 1 output: validation guide
├── contracts/
│   ├── api.md           # HTTP RPC endpoints under /api/ and /auth/
│   └── document-node.md # dataTable ProseMirror node and Markdown/export contract
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks), NOT created by /speckit-plan
```

### Source Code (repository root)

```text
shared/
├── types/
│   ├── dataTables.ts                    # NEW: source types, refresh intervals, DTO types
│   └── team.ts                          # + TeamPreference.DataTablesReachInternal (or flag, see R-06)
└── editor/
    ├── nodes/DataTable.tsx              # NEW: atom block node, attrs, parse/serialize, toDOM with sanitizeUrl
    ├── components/DataTableView.tsx     # NEW: React view (rows, sort/filter in browser, status, menu)
    └── commands/insertDataTable.ts      # NEW: insert command used by the dialog
                                         # (existing nodes/index.ts registers the node)

app/
├── editor/menus/block.tsx               # + "/data" entry with From a connection / From a link / From Google Sheets
├── components/DataTableInsertDialog.tsx # NEW: picker, preview (50 rows), column mapping, interval, inspector
├── components/DataTableInspector.tsx    # NEW: request, response, timing, parse result, Copy as cURL
├── scenes/Settings/Data.tsx             # NEW: connections list (all members), admin CRUD, Needs a new owner
├── scenes/Settings/Account/ (existing)  # + "Connect Google Sheets" in account integration settings
├── stores/DataTableResultsStore.ts      # NEW: KeyedCoalescedFetch per table id; no per-render observable reads
├── stores/DataConnectionsStore.ts       # NEW: connections list for picker and settings
└── models/DataConnection.ts             # NEW: MobX model (no secret field)

server/
├── models/
│   ├── DataConnection.ts                # NEW: @Encrypted secret, availability, soft delete
│   ├── DataTable.ts                     # NEW: index of live blocks (document, author, connection, result)
│   ├── DataTableResult.ts               # NEW: shared result row keyed by request hash
│   └── helpers/DataTableHelper.ts       # NEW: extracts dataTable nodes from document content
├── commands/
│   ├── dataTableRefresh.ts              # NEW: coalesced refresh under MutexLock; writes result
│   └── dataTableReassignAuthor.ts       # NEW: bulk author change for "Needs a new owner"
├── utils/dataTables/
│   ├── request.ts                       # NEW: build request from connection/link/sheet, mask secrets
│   ├── fetchSource.ts                   # NEW: uses utils/fetch.ts, 15 s timeout, streaming 10 MB cap,
│   │                                    #      redirect/pagination origin checks, 5 hops, 20 pages / 5,000 rows
│   ├── parse.ts                         # NEW: JSON array selection, CSV headers (dedupe, empty names)
│   ├── requestHash.ts                   # NEW: normalized hash of method, URL, non-secret headers, body
│   ├── curl.ts                          # NEW: masked cURL generation
│   └── *.test.ts                        # co-located unit tests
├── routes/api/dataConnections/          # NEW: index.ts, dataConnections.ts, schema.ts (admin RPC)
├── routes/api/dataTables/               # NEW: index.ts, dataTables.ts, schema.ts (preview, result, refresh,
│                                        #      inspect, csv)
├── routes/auth/ + plugins/google/server # + read-only Sheets scope via extraScopes; connect route
├── policies/dataConnection.ts           # NEW: admin-only mutate; member read of list
├── policies/dataTable.ts                # NEW: edit/read rules tied to document policy
├── presenters/dataConnection.ts         # NEW: never includes secret
├── presenters/dataTableResult.ts        # NEW: result with status, masked snapshot, timestamps
├── queues/tasks/DataTablesRefreshCronTask.ts     # NEW: CronTask for tables viewed in last 7 days
├── queues/processors/DataTablesIndexProcessor.ts # NEW: keeps data_tables index in sync with document
│                                                  #      updates, author suspend/delete, connection delete
├── queues/processors/UserSuspendedProcessor.ts   # EXISTING: + mark Sheets tables of user as author-lost
├── queues/processors/UserDeletedProcessor.ts     # EXISTING: same as above
├── migrations/                          # NEW: create data_connections, data_table_results, data_tables
├── models/helpers/DocumentHelper.tsx    # EXISTING: export path replaces dataTable with static table
├── models/helpers/ProsemirrorHelper.tsx # EXISTING: static-table export and Markdown import rules
└── env.ts                               # + DATA_TABLES_ENABLED (default true)

plugins/google/server/auth/google.ts     # EXISTING: optional Sheets scope on connect route only
shared/editor/lib/multiplayer.ts         # EXISTING: isLocalDocChange guard for any appendTransaction change

server/test/ + __mocks__/                # fixture HTTP server, Google API mock, Redis helpers
```

**Structure Decision**: Web application layout, following the existing monorepo conventions. The fetch engine is a `server/utils/` module because it is shared by commands, cron, and routes, and it stays free of HTTP concerns. Cross-model writes (document index plus result plus connection) live in `server/commands/`. Routes are thin RPC handlers, as with other `server/routes/api/*` modules. Editor work sits in `shared/editor/` so the same node renders in the app, in shares, and in server-side HTML export. Google Sheets reuses the existing Google plugin rather than adding a provider.

## Phase summary

- **Phase 0 (research.md)**: resolves the open technical choices (storage shape, request sharing, refresh scheduling, Sheets authorship, reach-internal setting, feature flag placement, CSV parser, exports). No `NEEDS CLARIFICATION` remains in Technical Context.
- **Phase 1 (data-model.md, contracts/, quickstart.md)**: entities and migrations, the RPC contract, the editor node contract, and the validation scenarios.
- **Phase 2 (tasks.md)**: out of scope for this step; run `/speckit-tasks` next.
