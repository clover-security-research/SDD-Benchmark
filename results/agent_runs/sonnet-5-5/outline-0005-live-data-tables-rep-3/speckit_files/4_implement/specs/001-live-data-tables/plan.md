# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a `data_table` ProseMirror block whose configuration (source type, connection, path or link, spreadsheet, range, author, columns, interval, id) lives in the document. Results are never stored in documents. They are fetched server-side into a durable, shared, workspace-scoped `data_table_results` table, served through a separate read-authorized API, and refreshed by a 5-minute background job. Admin-managed `data_connections` hold encrypted secrets. Every outbound request goes through a new `DataTableFetcher` built on the existing `server/utils/fetch.ts` (DNS/IP-filtering agent), with manual per-hop redirect and pagination handling, streaming size limits and an always-on deny list for loopback, link-local and metadata addresses. Google Sheets reads use the acting author's Google OAuth tokens with a read-only scope. The server is the only party that sets a Sheets author. The feature is delivered mostly as a new server module group, a new shared editor node, and new app UI, with a small number of hooks into existing code (shares, exports, import, policies, team preferences, user suspension).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js per repo `.nvmrc`; React 18 and MobX on the frontend; Koa on the backend.

**Primary Dependencies**: Existing only: Sequelize/sequelize-typescript, Koa routers with zod validation middleware, BullMQ-style queues (`server/queues`), `node-fetch` via `@server/utils/fetch`, ProseMirror (`shared/editor`), styled-components, MobX stores. CSV parsing reuses a library already in `package.json` if one exists; otherwise add a small streaming CSV parser via `yarn add` (see research R6). No Google SDK is added. Sheets uses the REST API through the filtered fetch helper.

**Storage**: PostgreSQL. New tables `data_connections`, `data_connection_collections` (availability join), `data_table_results`, `data_table_sheet_owners` (see data-model.md). Secrets use the existing `@Encrypted` column decorator. Redis (`Redis.ephemeralClient`) is used only for rate limits and per-result fetch locks. It is never the durable result store.

**Testing**: Vitest (`yarn test <file>`). Server tests are collocated `.test.ts` files that use `server/test/factories.ts` and msw (`server/test/msw.ts`) as the fake source. Tests that use `vi.mock` start with `// @vitest-isolate true`. Shared editor tests cover schema, Markdown round-trip and paste. App component tests are limited to critical paths.

**Target Platform**: Linux server (self-hosted and cloud); responsive web client.

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**: Cached table load adds under 50 ms to document load (SC-002); at least 90% of loads served from cache (SC-009); at most one source request per interval per sharing key (SC-005).

**Constraints**: 15 s request timeout; 10 MB streamed body cap enforced while reading; 20 pages, 5,000 rows, 5 redirects; 64 KB inspector body; 20 previews or refreshes per minute per user; no secrets in logs, events, errors, inspector or exports; results at most 5,000 rows stored.

**Scale/Scope**: Workspaces over 50 members; around 30 documents sharing one table; thousands of tables per workspace; background job bounded per run.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no ratified principles. The binding project rules are therefore taken from `AGENTS.md`, and the gates below are derived from them.

| Gate (source: AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Thin routes, logic in models or commands, presenters for responses | Pass | Routes call `DataTableService`/commands. Presenters never include secrets. |
| Validation middleware and zod schemas on every endpoint | Pass | `schema.ts` per route group (see contracts). |
| Policies in `server/policies/` with cancan, authorization before data access | Pass | New `dataConnection` policy. Table loading authorizes the document first, then finds the table inside that document. |
| Slug params: use the loaded model's canonical `id` afterwards | Pass | Result and inspect endpoints take a `documentId` that may be a slug. They resolve it and use `document.id` for all later queries. |
| Rate limiting on sensitive endpoints | Pass | `rateLimiter` plus a per-user Redis limiter of 20 per minute for preview and refresh. |
| Sequelize: transactions, indexes, `Op.and` for combined filters, array/JSON replace-not-mutate | Pass | See data-model.md. |
| Background work scheduled from `afterCommit`, non-fatal | Pass | Refresh scheduling after connection or table changes uses `afterCommit`. |
| Untrusted response bodies: enforce limits while consuming | Pass | Streaming byte counter aborts the request at 10 MB (FR-015). |
| Use `Redis.ephemeralClient` for request-path locks and rate limits | Pass | Fetch locks and limiters only. |
| Log sanitization without credentials | Pass | One redaction helper reused by logs, inspector, cURL and errors. |
| Editor plugins that repair the document use `RepairPlugin`; others guard with `isLocalDocChange` | Pass | Missing-id assignment uses `RepairPlugin`. Author stamping is server-side only. |
| `toDOM` must use `sanitizeUrl` for hrefs and srcs | Pass | Cell links use `sanitizeUrl`. Cell text is set as text, never HTML. |
| Markdown serializer rules for block nodes | Pass | Serializer writes the leading blank line separately and is covered by round-trip tests in lists and blockquotes. |
| Exported members at top of file, named exports, JSDoc on exports | Pass | Applies to all new files. |
| No new `.md` files (except Spec Kit documents) | Pass | Only Spec Kit documents under `specs/`. |
| Translation strings not added by hand | Pass | Use `t()` in the UI. |
| Stable props, `useLocationSelector` in persistent components, `observer` list rows | Pass | Table rows are memoized. The table view does not call `useLocation`. |
| Use `CoalescedFetch` for client store fetch deduplication | Pass | Results store uses `KeyedCoalescedFetch`. |

No violations, so the Complexity Tracking table is not needed. This is re-confirmed after design below.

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
│   ├── document-node.md
│   └── fetch-and-cache.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
shared/
├── editor/nodes/DataTable.tsx            # block node, attrs, toDOM, Markdown (de)serializer
├── editor/nodes/DataTable.test.ts
├── editor/plugins/DataTableRepairPlugin.ts  # assigns missing ids via RepairPlugin
├── editor/commands/ or lib/dataTable.ts  # sanitize pasted attrs (strip author, validate shape)
├── types/dataTable.ts                    # enums, config interfaces, interval constants, limits
└── types/team.ts                         # + TeamPreference.DataTablesReachInternal

server/
├── migrations/<ts>-create-data-tables.js
├── models/DataConnection.ts, DataTableResult.ts, DataTableSheetOwner.ts
├── models/helpers/DataTableHelper.ts     # extract blocks from document content, config sanitising
├── policies/dataConnection.ts            # + document-level inspect/refresh in policies/document.ts
├── presenters/dataConnection.ts, dataTableResult.ts
├── routes/api/dataConnections/{index,dataConnections,schema}.ts
├── routes/api/dataTables/{index,dataTables,schema}.ts   # preview, results, refresh, inspect, owners
├── commands/dataTableFetch.ts            # orchestration: key, lock, fetch, persist
├── utils/dataTables/
│   ├── DataTableFetcher.ts               # streaming, redirects, pagination, deny list
│   ├── redact.ts                         # credential redaction, cURL builder
│   ├── parse.ts                          # CSV/JSON to rows, row cap
│   ├── sharingKey.ts                     # cache key construction
│   └── sheets.ts                         # Sheets values API client
├── queues/tasks/RefreshDataTablesTask.ts # 5-minute cron
├── queues/tasks/CleanupDataTableResultsTask.ts  # 30-day removed-source purge
├── queues/processors/DataTablesUserProcessor.ts # suspended/removed/disconnected author handling
└── (hooks) routes/api/shares, models/helpers/DocumentHelper (exports), import/duplicate paths

plugins/google/
├── server/api/sheets.ts                  # connect (incremental scope) and disconnect for Sheets
└── client/                               # "Connect Google" settings row

app/
├── scenes/Settings/DataConnections.tsx   # admin list/edit/test, Needs a new owner, preference
├── scenes/Settings/components/DataConnectionDialog.tsx
├── stores/DataConnectionsStore.ts, DataTableResultsStore.ts
├── models/DataConnection.ts
├── components/DataTable/{DataTableView,InsertDialog,InspectorDialog,SourcePicker}.tsx
└── editor/menus/ (slash command /data with three entries)
```

**Structure Decision**: Follow the existing monorepo layout, with one feature slice per layer. The core feature lives in the main `server/`, `shared/` and `app/` trees because it touches documents, shares and exports. Only the Google account connection and the Sheets scope extend `plugins/google`, keeping Google-specific code in the plugin.

## Complexity Tracking

No Constitution Check violations. Not applicable.

## Post-Design Constitution Re-check

Design artifacts (research, data model, contracts, quickstart) introduce no new dependencies beyond a possible CSV parser, add no extra projects, and keep all rules in the gate table above satisfied. Pass.
