# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a `data_table` ProseMirror block whose configuration lives in the document and whose rows are loaded separately from a server-side, workspace-scoped result cache. Rows come from three source types: admin-managed **connections** (JSON/CSV APIs), **quick links** (public file URLs) and **Google Sheets ranges** (read with the table author's Google token). A single server `DataTableFetcher` owns every outbound request: it builds the URL from base address plus validated path, applies credentials only to the connection host, follows redirects and pagination manually with per-hop SSRF checks, enforces 15 s / 10 MB / 20 pages / 5,000 rows, and records a credential-masked request snapshot. Results are persisted in a new `data_table_results` table, keyed by a hash that includes workspace and, for reader-identity connections, the viewer. A cron task refreshes expired results for tables viewed in the last 7 days. Editors get preview, refresh and inspect endpoints (rate limited, edit-permission gated); shares and exports read cache only. Admin governance, offboarding ("Needs a new owner") and audit events complete the feature.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repository

**Primary Dependencies**: Koa + `@koa/router`, Sequelize (`sequelize-typescript`), Zod validation middleware, existing `server/utils/fetch.ts` and vendored `requestFilteringAgent` (SSRF rules), `CacheHelper`/`MutexLock`/`RateLimiter` (Redis), existing Google plugin OAuth (`plugins/google`), React + MobX + styled-components, ProseMirror (`shared/editor`). A CSV parser dependency is needed only if none exists in the repository (resolved in research.md).

**Storage**: PostgreSQL (new `data_connections`, `data_table_results` tables; encrypted secrets via `@Encrypted`), Redis (locks, rate limits, "viewed" markers), `Team.preferences` JSON for the new preference

**Testing**: Vitest (`yarn test <file>`); server API/model/task tests collocated with sources; shared editor node tests; no new test directories

**Target Platform**: Outline web app (responsive) and Koa server; self-hosted and cloud

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Document payload unchanged in cost (config only); result load served from Postgres/Redis without touching the source when a recent result exists (SC-002, SC-006); one outbound request per distinct request per interval (SC-005)

**Constraints**: 15 s timeout, 10 MB response, 20 pages, 5,000 rows, 5 redirects, 64 KB inspector body, 20 preview/refresh per minute per user, 7-day activity window, 30-day removed-source retention

**Scale/Scope**: Workspaces with hundreds of data tables; tens of documents per shared source; 7 user stories, 34 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The binding project rules are those in `AGENTS.md`, which this plan treats as the constitution:

| Rule (AGENTS.md) | Status |
|---|---|
| Use existing stack and structure (Koa routes, Sequelize models, policies, presenters, MobX stores) | Pass: see Project Structure |
| Validate input with Zod schemas; thin routes; presenters for responses | Pass: contracts/api.md |
| Policies in `server/policies/` for authorization; verify permissions before data access | Pass: new `dataConnection` policy, document `update` check for editor endpoints |
| Rate limit sensitive endpoints; sanitize logs; never expose secrets | Pass: preview/refresh limiter, masked snapshots, presenter omits secrets |
| Repair plugins use `RepairPlugin`; other `appendTransaction` plugins guard with `isLocalDocChange` | Pass: tableId assignment/dedupe uses `RepairPlugin` |
| Migrations via Sequelize CLI, indexes, transactions; background work scheduled in `afterCommit` | Pass |
| Redis request-path caches/locks use `Redis.ephemeralClient` | Pass |
| Use `sanitizeUrl()` in `toDOM` for href/src | Pass: static render builds links only through it |
| JSDoc on exports, exported members at top, named exports, no new `.md` outside Spec Kit | Pass |

**Result**: No violations; Complexity Tracking not needed. Re-checked after Phase 1: still passing.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   └── document-node.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
shared/
├── editor/nodes/DataTable.tsx            # node schema, attrs, markdown (de)serialization
├── editor/plugins/DataTableIdPlugin.ts   # RepairPlugin: assign/dedupe tableId
├── types/dataTables.ts                   # enums, DataTableConfig, column/interval types
├── types/team.ts                         # + TeamPreference.ReachInternalServices
└── utils/dataTables.ts                   # path validation, interval math (used client + server)

server/
├── migrations/                           # data_connections, data_table_results (+ indexes)
├── models/DataConnection.ts, DataTableResult.ts
├── policies/dataConnection.ts, policies/index.ts (register)
├── presenters/dataConnection.ts, dataTableResult.ts
├── utils/dataTables/
│   ├── DataTableFetcher.ts               # URL build, creds, redirects, pagination, limits
│   ├── parsers.ts                        # JSON array pick, CSV, row cap
│   ├── snapshot.ts                       # credential masking, cURL builder
│   ├── cacheKey.ts
│   ├── resolveTable.ts                   # re-validate config (FR-024)
│   └── sheets.ts                         # Google Sheets reader
├── routes/api/dataConnections/           # CRUD + test (admin), list (members)
├── routes/api/dataTables/                # info, preview, refresh, inspect, needsOwner, reassign
├── queues/tasks/RefreshDataTablesTask.ts # CronTask (hourly/minute), 7-day activity rule
├── queues/tasks/RefreshDataTableTask.ts  # single result refresh with lock
├── queues/processors/DataTableOwnerProcessor.ts  # user suspended/deleted → mark needs owner
├── queues/tasks/CleanupDataTableResultsTask.ts   # 30-day removed-source retention
├── commands/ (reuse) ; models/helpers/DocumentHelper.ts  # export static tables
└── env.ts                                # DATA_TABLES_ENABLED

plugins/google/server/                    # sheets scope request, token refresh helper, "my access" probe

app/
├── stores/DataConnectionsStore.ts, DataTablesStore.ts
├── models/DataConnection.ts
├── scenes/Settings/DataSources.tsx       # list (members), edit (admins), reach-internal toggle
├── components/DataTable/                 # NodeView, insert dialog, picker, inspector, status
└── editor menus/extensions               # "/data" block menu entry

(tests collocated: *.test.ts next to each module above)
```

**Structure Decision**: Standard Outline monorepo split. Shared code holds the node schema and pure helpers; the server owns fetching, caching, authorization and cron; Google-specific token handling stays in the existing `plugins/google`.

## Complexity Tracking

No constitution violations; section intentionally empty.
