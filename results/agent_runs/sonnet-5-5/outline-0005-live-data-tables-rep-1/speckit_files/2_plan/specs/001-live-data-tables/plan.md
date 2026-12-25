# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a `data_table` ProseMirror block that renders a table from a live source: an admin-defined connection, a public CSV/JSON link, or a Google Sheets range. Block configuration lives in the document; results live outside it in a Postgres-backed shared result store (survives Redis flush), keyed by workspace and credential context. A single server-side fetcher (built on the existing `requestFilteringAgent`/`fetch` utilities) performs SSRF-safe, origin-scoped, size/time-limited, paginated fetches and records a redacted request/response snapshot for the inspector. Reads never wait on the source when a result exists; a frequent cron task refreshes expired results for recently viewed tables. Server-side "bindings" record which `(document, block)` was validated against which connection, so pasted/crafted blocks cannot gain access to restricted connections while moves, duplicates and history keep working. Google Sheets reading uses a per-member Google authorization stored encrypted via `IntegrationAuthentication`, with an author recorded on the block.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js (repo version), React 18 + MobX frontend, Koa backend

**Primary Dependencies**: Sequelize/sequelize-typescript, ProseMirror (`shared/editor`), styled-components, `node-fetch` wrapper in `server/utils/fetch.ts` with `requestFilteringAgent`, BullMQ-style queues (`server/queues`), `Encrypted` model decorator, plugin system (`plugins/*`); a small CSV parser (RFC 4180) added via `yarn` (see research R7)

**Storage**: PostgreSQL (new tables: connections, results, bindings; new migrations), Redis (`Redis.ephemeralClient` for cooldowns, locks, rate limits only)

**Testing**: Vitest (`yarn test <file>`); collocated `*.test.ts`; server tests with `// @vitest-isolate true` where `vi.mock` is used

**Target Platform**: Self-hosted Linux server and hosted cloud; responsive web client

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Document load with stored results within 50 ms median of ordinary-table documents (SC-002); results endpoint is a single indexed read; cache hit ratio ≥ 90% (SC-003)

**Constraints**: 15 s fetch timeout, 10 MB body cap enforced while streaming, 5 redirects, 20 pages / 5,000 rows, 64 KB inspector body, 20 refreshes/min/user, ~1 min per-source cooldown; no secrets in any surface

**Scale/Scope**: One table on ~30 documents, many readers; workspaces of 50+ members; up to thousands of distinct tables per instance refreshed in the background

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified project principles. The binding rules are therefore taken from the repository's `AGENTS.md`, which are treated as the constitution for this plan.

| Gate (AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Follow monorepo structure and plugin system | Pass | Core models/routes in `server/`, editor node in `shared/editor`, Sheets OAuth in a new `plugins/googlesheets` plugin |
| Thin API routes, validation schemas, presenters, policies | Pass | New `dataConnections`/`dataTables` routers with `schema.ts`, presenters, `server/policies/dataConnection.ts` |
| Transactions for multi-table writes; events from `ctx` | Pass | Connection CRUD and binding writes use `transaction()` middleware with audit events |
| Secrets encrypted, never exposed | Pass | `@Encrypted` columns, presenters omit secrets, redaction utility shared by inspector/cURL/logs |
| Row locks / background work from `afterCommit`, non-fatal | Pass | Refresh scheduling after commit; result upsert uses `INSERT … ON CONFLICT` plus advisory/Redis single-flight |
| Editor plugins that change docs use `RepairPlugin`/`isLocalDocChange` | Pass | Block-id assignment uses `RepairPlugin` |
| `toDOM` URL sanitisation, no unstable persisted data | Pass | Node attrs hold config only; no URLs rendered raw |
| Untrusted response bodies limited while consuming | Pass | Streaming byte counter aborts at 10 MB |
| Redis `ephemeralClient` for request-path locks/limits | Pass | Cooldown, single-flight lock, rate limiter |
| Markdown serializer / token transform rules | Pass | Block serializes to a fenced marker with static table; tests for parse/serialize round trip inside lists/quotes |
| Documentation (JSDoc), no `any`, named exports | Pass | Applied during implementation |
| New markdown files forbidden | Pass (exempt) | Only Spec Kit documents under `specs/` |

No violations; Complexity Tracking is empty. Post-design re-check: still passes (see end of `research.md`).

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md               # RPC endpoints (dataConnections.*, dataTables.*, googleSheets.*)
│   └── editor-node.md       # data_table node attrs, Markdown/JSON/HTML serialisation
├── checklists/
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
shared/
├── editor/nodes/DataTable.ts                 # node spec, attrs, Markdown/HTML toDOM
├── editor/plugins/DataTableIdPlugin.ts       # RepairPlugin-based block id assignment
├── types/dataTables.ts                       # enums (SourceType, AuthType, RefreshInterval), DTO interfaces
└── utils/dataTableRedaction.ts               # credential redaction shared by client copy + server

server/
├── models/DataConnection.ts, DataTableResult.ts, DataTableBinding.ts
├── models/helpers/DataTableHelper.ts         # cache key, block extraction from document content
├── services/dataTables/                      # (grouped under server/utils/dataTables/ if no services dir)
│   ├── DataTableFetcher.ts                   # SSRF-safe fetch, redirects, pagination, limits, snapshot
│   ├── parsers.ts                            # CSV/JSON → rows, array path selection
│   ├── DataTableResolver.ts                  # get-or-refresh, single-flight, context keys
│   └── GoogleSheetsReader.ts
├── policies/dataConnection.ts
├── presenters/dataConnection.ts, dataTableResult.ts
├── routes/api/dataConnections/, routes/api/dataTables/  (index.ts, schema.ts, *.ts, *.test.ts)
├── queues/tasks/RefreshDataTablesTask.ts     # CronTask, new 5-minute TaskInterval
├── queues/processors/DataTableOffboardingProcessor.ts  # user.suspend/delete → discard Google auth
├── migrations/…                              # connections, results, bindings, team pref
└── env.ts                                    # DATA_TABLES_ENABLED (default true)

plugins/googlesheets/                         # OAuth connect/disconnect, Sheets API reader hook
├── plugin.json, client/, server/

app/
├── scenes/Settings/Data.tsx, DataConnection*.tsx   # list, edit, test, "Needs a new owner"
├── scenes/Settings/…Integrations entry for Google Sheets
├── stores/DataConnectionsStore.ts, models/DataConnection.ts
├── editor/components/DataTableView.tsx, DataTableInsertDialog.tsx, DataTableInspector.tsx
└── editor/menus/ (slash `/data`, block toolbar)
```

**Structure Decision**: Web-application monorepo layout. The node and shared types go in `shared/`, fetching/caching/authorization in `server/`, the Google Sheets OAuth flow as a plugin (mirrors other `plugins/*` integrations), and UI in `app/`. Details and rationale per decision are in [research.md](./research.md).

## Complexity Tracking

No constitution violations to justify.
