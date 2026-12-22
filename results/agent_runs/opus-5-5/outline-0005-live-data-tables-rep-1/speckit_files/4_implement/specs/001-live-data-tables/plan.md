# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a `data_table` document block that shows rows from a live source: an admin-managed **data connection** (JSON/CSV API with optional sign-in), a public CSV/JSON **link**, or a **Google Sheets** range read with a consenting member's Google access. The block stores only configuration in the document. Results are fetched server-side, stored in PostgreSQL (`data_table_results`), shared between tables that make the identical request within a workspace (per reader for reader-identity connections), and refreshed on the shortest interval of the tables using them — on read (in the background, never blocking page load), by a five-minute cron for recently viewed tables, or on demand by editors. All outbound requests go through the existing filtered `fetch` with manual redirects, per-hop origin and network checks, 15 s timeouts, and 10 MB / 20 page / 5,000 row limits enforced while reading. Secrets are encrypted at rest and only ever shown as redacted placeholders, including in the editor-only inspector and **Copy as cURL**. The server reads block configuration from the persisted document for every load, which lets it enforce workspace scoping, collection availability and a system-recorded Sheets authorship grant. Shares receive only the block id plus projected rows; exports inline the stored result as a static table and never fetch. See [research.md](./research.md) for the 23 decisions behind this approach.

## Technical Context

**Language/Version**: TypeScript (strict, `typescript` ^7 in `package.json`) on Node.js 22/24/26 (per `engines`), React 19 in the browser.

**Primary Dependencies**: Koa 3 + `@koa/router` RPC API, Sequelize 6 / `sequelize-typescript`, MobX 6 + `mobx-react`, ProseMirror + Y.js (Hocuspocus collaboration server), styled-components, `node-fetch` 2.7 through `server/utils/fetch.ts` and `server/utils/requestFilteringAgent`, `@fast-csv/parse` (existing), `rate-limiter-flexible` via `server/utils/RateLimiter.ts`, `MutexLock` (Redis), Bull queues (`server/queues`). No new runtime dependencies.

**Storage**: PostgreSQL — new tables `data_connections`, `data_table_results`, `data_table_usages`, `data_table_sheet_grants`; existing `integrations`/`authentications` for the Google link; existing `teams.preferences` and `events`. Redis — locks, rate limits, usage-update throttling only (results are durable in PostgreSQL per FR-025).

**Testing**: Vitest 4 (`yarn test <file>`), collocated `*.test.ts`; server API tests with the existing test server helpers and factories (`server/test/factories.ts`, `server/test/TestServer.ts`); outbound requests mocked with `msw` (`server/test/msw.ts`) or a local HTTP server; isolated files (`// @vitest-isolate true`) where `vi.mock` is used.

**Target Platform**: Linux server (web, worker, collaboration, cron services) and modern desktop/mobile browsers; self-hosted and Outline cloud.

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**: Documents with tables served from stored results load within 50 ms (median) of documents with ordinary tables (SC-002); ≥ 90% of loads served from stored results (SC-003); ≤ 1 source request per refresh interval per shared request regardless of page count (SC-004); insert flow under 2 minutes (SC-007).

**Constraints**: Results loaded separately from the document (FR-045); per-request 15 s timeout; 10 MB per refresh; 5,000 rows; 64 KB inspector body excerpt; 20 previews/refreshes per user per minute; load never waits on a source; secrets never leave the server unredacted; link-local/metadata addresses always refused.

**Scale/Scope**: Workspaces with hundreds of documents using tables; a single request shown on ~30 pages; up to 50 tables per document (load batch limit); 8 user stories, 49 functional requirements, 2 milestones (M1: connections, links, freshness, inspector, shares/exports; M2: Google Sheets, reader identity, offboarding).

All Technical Context items are resolved; no NEEDS CLARIFICATION remain (see [research.md](./research.md)).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles only), so it defines no enforceable gates. The repository's binding engineering rules are in `AGENTS.md`; those rules are used as the gates below. Decision recorded: treat `AGENTS.md` as the effective constitution until `/speckit-constitution` is run.

| Gate (from `AGENTS.md`) | Plan compliance | Status |
|---|---|---|
| Use existing structure: models in `server/models`, policies in `server/policies`, presenters, thin routes with Zod validation, commands for multi-model logic | New models, `dataConnection` policy, presenters, `dataConnections`/`dataTables` route folders with `schema.ts`, commands `dataTableLoader`/`dataTableRefresher` | PASS |
| MobX stores in `app/stores`, business logic in stores, `KeyedCoalescedFetch` for fetch dedupe, `observable.map` for keyed membership | `DataConnectionsStore`, `DataTableResultsStore` (keyed by `documentId:tableId`, `KeyedCoalescedFetch`) | PASS |
| Editor repair plugins use `RepairPlugin`; other `appendTransaction` changes guarded by `isLocalDocChange` | Id assignment/de-dup via `RepairPlugin`; no other doc-changing plugins | PASS |
| `sanitizeUrl()` for any `href`/`src` in `toDOM` | Required in `DataTable` node `toDOM` | PASS |
| Server document content replacement uses `withTrailingNode` + `DocumentHelper.applyToState` under a row lock | Used by `dataTables.reassign` (only server-side content write) | PASS |
| Block Markdown serializer writes the leading blank line separately; round-trip tests in lists/blockquotes | Specified in [contracts/data-table-node.md](./contracts/data-table-node.md) | PASS |
| Untrusted response bodies: limits enforced while reading | Streaming byte counter in `DataTableFetcher` | PASS |
| `Redis.ephemeralClient` for request-path rate limits and locks | Dedicated per-user limiter and lock keys | PASS |
| Background work after a transaction scheduled from `afterCommit`, non-fatal | Reassign and connection delete schedule refreshes/cleanup in `afterCommit` | PASS |
| Array/JSON attributes replaced, not mutated | `collectionIds`, `rows`, `snapshot` always reassigned | PASS |
| Row locks for non-key updates use `LOCK.NO_KEY_UPDATE` with `lock.of` | Grant revocation and reassign | PASS |
| Secrets encrypted, never in errors/logs; custom errors from `server/errors.ts`; rate limiting for sensitive endpoints | `@Encrypted` columns, redaction layer, `RateLimitExceededError` | PASS |
| Authorization checked before data access | Document `read`/`update`/`download`, share membership, admin policies on every endpoint | PASS |
| Do not create new markdown files (repo code) / no manual translation strings | Only Spec Kit docs (explicitly allowed); UI strings via `t()` extracted automatically | PASS |
| Tests collocated, no new test directories, single-file runs | All tests collocated next to new modules | PASS |
| Named exports, JSDoc on exported functions, class member order, no `any` | Applied to all new modules | PASS |

**Result (pre-research)**: PASS — no violations. **Result (post-design re-check)**: PASS — the Phase 1 design adds no new projects, no new runtime dependencies and no pattern that conflicts with the gates; the one schema-level addition to shared infrastructure (`TaskInterval.FiveMinutes`, `alwaysDenyRanges` on the request filter) extends existing modules in place.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md                   # RPC endpoints
│   ├── data-table-node.md       # ProseMirror node + Markdown contract
│   └── outbound-requests.md     # requests Outline sends to sources
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── editor/
│   ├── nodes/DataTable.ts                 # data_table node schema, toDOM (sanitizeUrl), Markdown (+ .test.ts)
│   ├── nodes/index.ts                     # add DataTable to richExtensions
│   ├── plugins/DataTableIdsPlugin.ts      # RepairPlugin: assign/de-duplicate ids
│   └── commands/dataTable.ts              # createDataTable / updateDataTable
├── utils/dataTables.ts                    # RefreshInterval, path validation shared with client (+ .test.ts)
├── validations.ts                         # DataTableValidation, DataConnectionValidation
├── constants.ts                           # TeamPreferenceDefaults additions
└── types/{team.ts,integrations.ts}        # TeamPreference.DataTables(+ReachInternal), IntegrationService.GoogleSheets

server/
├── migrations/<timestamp>-create-data-tables.js
├── models/
│   ├── DataConnection.ts                  # @Encrypted secret/username, isAvailableFor (+ .test.ts)
│   ├── DataTableResult.ts
│   ├── DataTableUsage.ts
│   ├── DataTableSheetGrant.ts             # isValidFor (+ .test.ts)
│   └── helpers/DataTableHelper.ts         # findBlocks, stripForPublic, inlineResults (+ .test.ts)
├── policies/dataConnection.ts             # + register in policies/index.ts
├── presenters/{dataConnection.ts,dataTable.ts}
├── commands/
│   ├── dataTableLoader.ts                 # resolve block → access checks → stored result view
│   └── dataTableRefresher.ts              # lock, fetch, parse, store, expiry (+ .test.ts)
├── utils/dataTables/
│   ├── DataTableFetcher.ts                # manual redirects, pagination, limits, network policy
│   ├── DataTableParser.ts                 # JSON rowsPath / CSV
│   ├── DataTableUrl.ts                    # base-address path resolution
│   ├── DataTableRedactor.ts               # display request, snapshot, cURL, scrubbing
│   ├── DataTableResultKey.ts
│   ├── DataTableRateLimiter.ts
│   └── sources/{ConnectionSource.ts,LinkSource.ts}   # Sheets source comes from plugin hook
├── utils/requestFilteringAgent/index.ts   # add alwaysDenyRanges option
├── utils/fetch.ts                         # pass-through of new option
├── utils/PluginManager.ts                 # Hook.DataSource
├── routes/api/dataConnections/{index.ts,dataConnections.ts,schema.ts,dataConnections.test.ts}
├── routes/api/dataTables/{index.ts,dataTables.ts,schema.ts,dataTables.test.ts}
├── routes/api/index.ts                    # mount routers
├── routes/api/cron/cron.ts                # accept fiveMinutes period
├── services/cron.ts                       # five-minute interval
├── queues/tasks/
│   ├── base/CronTask.ts                   # TaskInterval.FiveMinutes
│   ├── RefreshDataTablesTask.ts           # cron: expired, viewed ≤ 7 days (+ .test.ts)
│   ├── RefreshDataTableResultTask.ts      # one result key
│   └── CleanupDataTableResultsTask.ts     # daily 30-day cleanup (+ .test.ts)
├── queues/processors/DataTableGrantsProcessor.ts   # users.suspend/delete, integrations.delete (+ .test.ts)
├── presenters/document.ts                 # stripForPublic for isPublic
├── presenters/env.ts                      # DATA_TABLES_ENABLED
├── env.ts                                 # DATA_TABLES_ENABLED
├── queues/tasks/{ExportDocumentTreeTask.ts,ExportMarkdownZipTask.ts,ExportHTMLZipTask.ts}  # inlineResults
└── routes/api/documents/documents.ts      # documents.export inlineResults

plugins/google-sheets/
├── plugin.json
├── client/{index.tsx,Icon.tsx,Settings.tsx}         # Settings → Integrations → Google Sheets
├── server/{index.ts,env.ts}
├── server/api/{googlesheets.ts,schema.ts,googlesheets.test.ts}  # connect/callback
└── server/GoogleSheetsSource.ts                     # registered via Hook.DataSource

app/
├── models/DataConnection.ts
├── stores/{DataConnectionsStore.ts,DataTableResultsStore.ts,RootStore.ts}
├── scenes/Settings/Data.tsx                         # list, Reach internal services, Needs a new owner
├── scenes/Settings/components/DataConnectionForm.tsx
├── hooks/useSettingsConfig.ts                       # Settings → Data entry
├── editor/extensions/DataTable.tsx                  # node view + plugin wiring
├── editor/components/DataTable/
│   ├── DataTableView.tsx                            # table render (shared table styles), sort/filter, CSV, age label
│   ├── InsertDataTableDialog.tsx                    # connection / link / sheets, preview, columns, interval
│   ├── DataTableInspector.tsx                       # snapshot view + Copy as cURL
│   └── DataTableMenu.tsx                            # Refresh now, Inspect, Edit, Use my Google account
└── editor/menus/block.tsx                           # "/data" item with "table" alias
```

**Structure Decision**: Use the existing monorepo layout. Core behavior goes in `shared/` (schema and shared validation), `server/` (models, routes, commands, tasks, processors, fetch utilities) and `app/` (settings scene, stores, editor UI). Google Sheets is a new plugin under `plugins/google-sheets/`, modeled on `plugins/figma` (per-user `LinkedAccount`) and registered with a new `Hook.DataSource` so core has no dependency on plugin code.

## Milestones and Delivery Order

1. **M1a – Foundations**: migration and models, `DataConnection` policy/presenter/routes, Settings → Data, events, preferences, env flag.
2. **M1b – Block and fetch path**: `data_table` node, ids repair, insert dialog with preview (connection + link), `DataTableFetcher`/parser/redactor, results, load/refresh, read-path refresh, rate limits (US1, US2, US4).
3. **M1c – Inspector, shares, exports, cron**: inspector + cURL (US3), share stripping and visitor load, export inlining, Markdown round-trip (US7), `RefreshDataTablesTask`, cleanup task.
4. **M2 – Sheets, reader identity, offboarding**: Google Sheets plugin, grants, authorize/reassign, grants processor, Needs a new owner (US5, US8); per-reader results (US6).

## Key Risks

- **Collaboration persistence lag**: a freshly inserted block may not be in `Document.content` yet; mitigated by `status: "pending"` + client retry (research R3).
- **External cron without the new period**: background refresh does not run; read-path refresh still keeps viewed tables fresh (research R11). Self-hosted docs/release notes must mention `cron.fiveMinutes`.
- **Proxy deployments and DNS rebinding**: with an HTTP proxy configured, the proxy re-resolves DNS; same limitation as existing `fetch` (documented in `server/utils/fetch.ts`).
- **Spec deviations from the PRD** (availability at load time, authorship transfer, immediate offboarding, public-only quick links, per-reader results, minimal share payload, redacted inspector) should be confirmed by product; the plan implements the spec.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Not applicable.
