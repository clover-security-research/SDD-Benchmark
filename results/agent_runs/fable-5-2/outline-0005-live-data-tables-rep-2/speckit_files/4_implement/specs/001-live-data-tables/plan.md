# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A data table is a block in a document that shows rows from a live source: a connection an admin set up once (JSON or CSV over HTTP), a public link, or a range in a Google Sheet read with one member's Google account. Results are stored per distinct request, shared by every table and reader entitled to them, refreshed on a schedule, and shown on shared pages and in exports.

Technical approach:

- **Block**: a new atom node `data_table` in the shared ProseMirror schema holds the configuration only. Rows are loaded separately through `dataTables.load`.
- **Configuration is a claim, not a permission.** The server keeps its own records (`data_table_bindings`, `sheet_publications`) and a single `DataTableAuthorizer` decides, on every load, preview and refresh, whether the block found in the document's persisted content may read its source.
- **One fetch engine** (`DataTableFetcher`) on top of the existing SSRF-filtering `fetch` wrapper, with manual redirect and pagination loops so that credentials and reader identity are sent only inside the connection's base address, limits are applied while reading, and a masked inspection record is produced before anything is stored.
- **Results in PostgreSQL** (`data_table_results`), keyed by a hash that includes workspace, access principal and, for per-reader connections, the reader. Redis is used only for fetch locks and rate limits.
- **Refresh in the worker**: loads never wait on a source; a new 5 minute cron interval drives background refresh.
- **Google Sheets** through a second OAuth flow in the existing Google plugin, stored in the existing encrypted linked-account tables.

Design detail is in [research.md](./research.md), [data-model.md](./data-model.md) and [contracts/](./contracts/). Validation scenarios are in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js 22 / 24 / 26 as pinned in `package.json`

**Primary Dependencies**: Koa with `@koa/router`, Sequelize with `sequelize-typescript`, zod (request and block schemas), Bull (tasks), `node-fetch` 2 through `server/utils/fetch.ts` and the vendored request-filtering agent, React 19, MobX, styled-components, ProseMirror, Y.js. One new server dependency: `csv-parse` (added with yarn).

**Storage**: PostgreSQL: five new tables (`data_connections`, `data_connection_collections`, `data_table_bindings`, `data_table_results`, `sheet_publications`) plus existing `integrations`, `authentications` and `events`. Redis (`Redis.ephemeralClient`) for fetch locks and rate limits only.

**Testing**: Vitest. Collocated `.test.ts` files; server tests that use `vi.mock` start with `// @vitest-isolate true`. A local HTTP test source for fetcher tests; no test reaches a third party.

**Target Platform**: Linux server (web, worker, cron and collaboration services), self-hosted and multi-tenant cloud; modern browsers including mobile.

**Project Type**: Web application in a monorepo: `server/` (API and workers), `app/` (React client), `shared/` (editor and types), `plugins/`.

**Performance Goals**: Opening a document with data tables is within 50 ms (median) of one with ordinary tables when results are stored (SC-002); at least 90% of loads served from stored results (SC-003); a source receives the same request at most once per refresh interval per workspace (SC-004).

**Constraints**: 15 s and 10 MB per request enforced while reading; 5 redirects; 20 pages; 5,000 rows; 60 s overall per fetch; preview and refresh 20 per minute per person; secrets and Google tokens encrypted at rest and never returned; no request to private, loopback, link-local or metadata addresses except as the network policy in [contracts/outbound-requests.md](./contracts/outbound-requests.md) allows; no source details in anything sent to shared page visitors.

**Scale/Scope**: Workspaces of 50+ members with tens of connections and thousands of tables; one result row per distinct request (plus one per reader for identity-sending connections). Scope: 5 models, 2 API route groups (about 20 methods), 1 plugin route, 1 editor node, 3 tasks, 2 processors, 1 settings scene, 3 dialogs.

No item is left as NEEDS CLARIFICATION. Decisions taken without a stakeholder are listed under "Decisions that need review" in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or gates. The gates below are taken from the repository's contributor guidelines (`AGENTS.md`), which are the binding project rules, and from the security requirements of the spec.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Use the existing languages, frameworks and layout; no new top-level projects or test directories | AGENTS.md | Pass | Pass. Core directories plus `plugins/google`. |
| Thin routes, logic in models, commands and helpers; presenters for responses; zod validation | AGENTS.md, API Design | Pass | Pass. `DataTableAuthorizer`, `DataTableFetcher` and model methods carry the logic. |
| Policies checked before data access | AGENTS.md, Authorization | Pass | Pass. Every method in [contracts/api.md](./contracts/api.md) names its check; seven invariants require tests. |
| Slug-accepting parameters resolve to the model id before further use | AGENTS.md, API Design | Pass | Pass. Stated in the API contract. |
| Credential management requires an app session | AGENTS.md, Authorization (applied by analogy) | Pass | Pass. Publish, takeover, accept and Google link are `AuthenticationType.APP`. |
| Secrets not stored in plain text or exposed in errors and logs | AGENTS.md, Security | Pass | Pass. `@Encrypted` + `@SkipChangeset`; masking before storage; `silent` option on `fetch`. |
| Limits enforced while consuming untrusted responses | AGENTS.md, Security | Pass | Pass. Streaming byte counter and record limit. |
| `sanitizeUrl` for any user-controlled `href` or `src` | AGENTS.md, Security | Pass | Pass. Link cells only; `toDOM` sets no `href` or `src`. |
| Rate limiting on sensitive endpoints; `Redis.ephemeralClient` for locks and limits | AGENTS.md, Security and Performance | Pass | Pass. |
| Transactions for multi-table writes; background work scheduled after commit and non-fatally; JSON and array attributes replaced, not mutated | AGENTS.md, Database | Pass | Pass. |
| Document repairs through `RepairPlugin`; block Markdown serializer rules | AGENTS.md, Real-time Collaboration | Pass | Pass. See [contracts/editor-block.md](./contracts/editor-block.md). |
| React and MobX rules: stable props, narrow computed values, `observable.map`, `KeyedCoalescedFetch` | AGENTS.md | Pass | Pass. |
| Migrations created with the Sequelize CLI; indexes for query paths | AGENTS.md, Database | Pass | Pass. Indexes listed in [data-model.md](./data-model.md). |
| No new Markdown files | AGENTS.md | Exception | Exception granted by the request for this step: Spec Kit documents under `specs/` are exempt. No other Markdown file is created by the feature. |

Result: no violations requiring justification. The Complexity Tracking table is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── outbound-requests.md
│   └── editor-block.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Paths marked `+` are new; `~` are existing files that change. Test files are collocated (`*.test.ts`) and not listed individually.

```text
server/
├── env.ts                                  ~ DATA_TABLES_ENABLED, DATA_TABLES_ALLOWED_TEAM_IDS, DATA_TABLES_ALLOW_INTERNAL
├── types.ts                                ~ event types
├── migrations/                             + one migration per new table
├── models/
│   ├── DataConnection.ts                   +
│   ├── DataConnectionCollection.ts         +
│   ├── DataTableBinding.ts                 +
│   ├── DataTableResult.ts                  +
│   ├── SheetPublication.ts                 +
│   ├── index.ts                            ~
│   └── helpers/
│       ├── DataTableHelper.ts              + find blocks in content, project columns, inlineResults for exports
│       └── DocumentHelper.tsx              ~ strip data_table attributes for public JSON
├── policies/
│   ├── dataConnection.ts                   +
│   └── index.ts                            ~
├── presenters/
│   ├── dataConnection.ts                   + admin and summary shapes
│   ├── dataTable.ts                        + TableState by audience
│   └── team.ts                             ~ dataTablesEnabled
├── routes/api/
│   ├── dataConnections/                    + index.ts, dataConnections.ts, schema.ts
│   ├── dataTables/                         + index.ts, dataTables.ts, schema.ts
│   ├── teams/schema.ts                     ~ new preference
│   ├── cron/                               ~ 5min period
│   └── index.ts                            ~ mount routers
├── utils/
│   ├── fetch.ts                            ~ `silent` option
│   └── dataTables/                         +
│       ├── DataTableAuthorizer.ts          + the single gate (state table in data-model.md)
│       ├── DataTableFetcher.ts             + redirects, pagination, limits, credential scope
│       ├── DataTableNetworkPolicy.ts       + allowlist per kind and preference
│       ├── DataTableUrl.ts                 + base-address containment
│       ├── DataTableParser.ts              + JSON and CSV to columns and rows
│       ├── DataTableInspection.ts          + masked record and cURL
│       ├── DataTableFeature.ts             + feature and internal-access switches
│       └── requestKey.ts                   + sourceKey and requestKey hashing
├── queues/
│   ├── tasks/
│   │   ├── base/CronTask.ts                ~ TaskInterval.FiveMinutes
│   │   ├── RefreshDataTablesTask.ts        + cron: pick expired results
│   │   ├── RefreshDataTableTask.ts         + one fetch under lock
│   │   └── CleanupDataTablesTask.ts        + 30 day and 7 day retention
│   └── processors/
│       └── DataTablesUserProcessor.ts      + users.suspend / users.delete
├── services/cron.ts                        ~ 5 minute interval
└── queues/tasks/Export*.ts, routes/api/documents/documents.ts
                                            ~ call DataTableHelper.inlineResults before HTML/Markdown serialization

shared/
├── types/team.ts, constants.ts             ~ TeamPreference.DataTablesInternalAccess
├── types/integrations.ts                   ~ IntegrationService.GoogleSheets
├── types/dataTables.ts                     + kinds, intervals, statuses, payload types
├── utils/csv.ts                            ~ formula neutralization for CSV download (extend the existing helper)
└── editor/
    ├── nodes/DataTable.tsx                 + node, Markdown rule, toDOM/parseDOM
    ├── nodes/index.ts                      ~ register
    ├── lib/dataTable.ts                    + zod schema for attributes
    ├── components/DataTable.tsx            + read view: rows, sort, filter, states
    └── plugins/                            ~ RepairPlugin usage for ids

app/
├── models/DataConnection.ts                +
├── stores/DataConnectionsStore.ts          +
├── stores/DataTablesStore.ts               + batched, coalesced loads; observable.map of results
├── stores/RootStore.ts                     ~
├── scenes/Settings/Data.tsx                + connections, Reach internal services, Needs a new owner
├── scenes/Settings/components/             + connection form, needs-owner list
├── hooks/useSettingsConfig.ts              ~ Settings → Data entry
├── components/DataTables/                  + InsertDialog, SettingsDialog, Inspector, source pickers
├── editor/menus/block.tsx                  ~ "Data table" item (/data)
├── editor/menus/dataTable.tsx              + table menu
└── editor/index.tsx                        ~ provide results to the node view

plugins/google/
├── server/index.ts                         ~ register Hook.API, Hook.Uninstall
├── server/api/sheets.ts, schema.ts         + OAuth callback
├── server/sheets.ts                        + token refresh and values read through DataTableFetcher
├── shared/GoogleSheetsUtils.ts             + auth URL, state, sheet link parsing
├── client/index.tsx                        ~ Hook.Settings entry
└── client/Settings.tsx                     + connect, disconnect, owner requests
```

**Structure Decision**: The feature is built into the existing web application layout (`server/`, `app/`, `shared/`) because the block must be part of the shared editor schema and the document presenter, share path and exporters must handle it. The Google account link and Sheets client go into the existing `plugins/google/`, which already owns the Google OAuth client configuration. No new top-level directory, package or test directory is introduced. Reasoning is in [research.md](./research.md) R1.

## Design Summary

The points an implementer and a reviewer need before reading the detailed artifacts.

1. **One gate.** `DataTableAuthorizer.resolve({ document, tableId, reader?, share? })` is the only way to obtain permission to read a source or a stored result. It reads the block from persisted content and returns one of the states in [data-model.md](./data-model.md) section 3. Routes, tasks and exporters do not re-implement any part of it. Only state `ok` allows a request.
2. **One fetcher.** Nothing else in the feature imports `fetch`. It never enables private addresses wholesale; the network policy only adds an allowlist to a default-deny agent.
3. **Projection at the edge.** Stored results hold all columns; `presentDataTable` projects to the block's chosen columns and strips everything editor-only based on the caller's `update` ability. The share variant has its own narrower shape.
4. **Public content is reduced at one choke point**, the public options of `DocumentHelper.toJSON`, with a test that walks every public route.
5. **Offboarding does not depend on the queue.** The authorizer refuses a suspended or removed author at read time; the processor cleans up afterwards.
6. **Build order** follows the spec's priorities: connections and connection tables (US1) with the fetcher, authorizer and block; stored results, refresh and cron (US2); quick tables (US3); Sheets (US4); inspector UI (US5, the record itself exists from US1); shared pages and exports (US6); reader identity (US7); offboarding and retention (US8). The public-payload reduction in point 4 ships with US1, because documents with tables can be shared as soon as the block exists.

## Risks

| Risk | Mitigation |
|---|---|
| A code path serves document content publicly without the reduction step | Single choke point, plus a test that requests every share-reachable route and searches for each source attribute. |
| A new caller bypasses the authorizer or fetcher | Lint restriction on importing `fetch` and the result model outside `server/utils/dataTables/` and the presenter; review checklist item. |
| DNS rebinding through an outbound proxy | Existing limitation of `server/utils/fetch.ts`; documented for operators; cloud relies on egress rules. |
| Large results in JSONB slow loads | Caps on rows, columns and cell length; primary-key lookups; revisit with a Redis read-through cache if SC-002 is missed. |
| Sources hit more than once per interval through **Refresh now** | Explicit, rate-limited exception; fetch lock prevents concurrent duplicates. |
| Installations with external cron never send the `5min` period | Hourly fallback, documented in the environment sample; freshness degrades, nothing breaks. |
| `spreadsheets.readonly` is a broad grant | Publications restrict what the product will read with it; `drive.file` recorded as a follow-up. |
| Ten spec deviations and ten planning decisions are unconfirmed | Listed in the spec's Assumptions and in research.md for review before `/speckit-tasks` output is treated as final. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | | |
