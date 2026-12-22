# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a new `data_table` block to the editor. Its configuration (source, connection and path, link, or spreadsheet and range, columns and refresh interval) lives in the document. Its rows are fetched server-side and stored in PostgreSQL. Results are shared between identical requests in a workspace, served immediately on view, and refreshed in the background by a new five-minute cron task under a Redis single-flight lock.

Admins manage **data connections**: a new `DataConnection` model with an encrypted secret and per-collection availability. Members connect a read-only Google Sheets account through a new `googlesheets` plugin. A server-side `DataTableAuthorization` record binds each Sheets table to the member whose account reads it.

All outbound requests go through a new `DataTableFetcher`. It builds on the existing SSRF-filtering `fetch` and adds path containment, manual same-origin-only redirects and pagination, a 15 s timeout, a 10 MB streaming limit, a 5,000-row cap, a per-hop network policy that implements **Reach internal services**, and credential-redacted inspector snapshots.

Shared pages receive redacted node attrs and can read stored results only for documents in the share. HTML, Markdown and PDF exports materialize stored results into static tables. JSON export keeps the configuration. Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict, `typescript@^7`) on Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27`

**Primary Dependencies**:

- Server: Koa with `@koa/router` RPC routes, Sequelize (`sequelize-typescript`), Bull queues (`BaseTask` / `CronTask`), `node-fetch` via `server/utils/fetch.ts` with the vendored `requestFilteringAgent`, `rate-limiter-flexible` via `RateLimiter`, `@fast-csv/parse`, and the Google OAuth pattern from `plugins/figma`.
- Client: React, MobX (`mobx-react`), styled-components, and Prosemirror and Y.js editor extensions in `shared/editor`.

**Storage**:

- PostgreSQL: new tables `data_connections`, `data_table_results`, `data_table_usages` and `data_table_authorizations`, plus reuse of `integrations`/`authentications`.
- Redis (`Redis.ephemeralClient`): single-flight locks and rate limits only. Stored results never depend on Redis (FR-028).

**Testing**: Vitest with collocated `*.test.ts` files (`yarn test <file>`). Server tests that use `vi.mock` begin with `// @vitest-isolate true`. A local HTTP server is used as the data source in fetcher tests.

**Target Platform**: Linux server (self-hosted and Outline cloud) and modern desktop and mobile browsers (responsive web client).

**Project Type**: Web application in a monorepo (`app/` client, `server/` API and workers, `shared/` editor and types, `plugins/`).

**Performance Goals**:

- Pages with data tables load within 50 ms of pages with ordinary tables (SC-002). Results come from one indexed query per document, run in parallel with collaboration loading.
- ≥ 90% of table loads are served from stored results (SC-004).
- Data is never older than interval + 5 minutes while viewed (SC-003).

**Constraints**:

- Outbound: 15 s timeout, 10 MB streaming limit, ≤ 5 redirects, ≤ 20 pages, ≤ 5,000 rows. GET only.
- At most one identical request per freshness window per workspace.
- Preview and Refresh now: 20 per minute per user.
- Secrets are never presented, logged or exported.
- The table configuration is never trusted from client input for results, refresh or inspect.

**Scale/Scope**: Workspaces up to thousands of members. Tens of thousands of tables per large workspace. The background refresher processes only tables viewed in the last 7 days. The work touches about 8 new server modules, 4 migrations, 1 new plugin, 1 new editor node, about 6 new client components and 1 settings page.

All Technical Context items are resolved. There are no remaining NEEDS CLARIFICATION markers (see [research.md](./research.md) R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles only). The binding engineering rules for this repository are in `AGENTS.md`, so the gates below are derived from it. The user's instruction exempts Spec Kit's own documents under `specs/` from the "no new Markdown files" rule. No other Markdown files are planned.

| # | Gate (from `AGENTS.md`) | Pre-design | Post-design | How the design complies |
|---|-------------------------|-----------|-------------|-------------------------|
| G1 | Use existing languages, frameworks and structure. No new test directories. | ✅ | ✅ | All code goes in `app/`, `server/`, `shared/` and `plugins/googlesheets`. Tests are collocated. |
| G2 | TypeScript strict. No `any`. Prefer interfaces. JSDoc on exported functions. Named exports for new classes and components. | ✅ | ✅ | Contracts are typed as interfaces. This is enforced in tasks and review. |
| G3 | Migrations via Sequelize CLI. Indexes for queries. Transactions for multi-table writes. | ✅ | ✅ | 4 migrations with the indexes listed in [data-model.md](./data-model.md). `authorize` and connection updates run in transactions. |
| G4 | Replace (do not mutate) array and JSON attributes. Intersect filters with `Op.and`. | ✅ | ✅ | `collectionIds` and `rows` are replaced. The due-results query uses `Op.and`. |
| G5 | `afterCommit` + non-fatal scheduling for background work. | ✅ | ✅ | Refresh and notification tasks are scheduled from `afterCommit`. |
| G6 | Policies in `server/policies/`. Verify permissions before data access. Cancan checks. | ✅ | ✅ | New `dataConnection` policy. Document `read`/`update` checks before every result and fetch (research R9). |
| G7 | Validation middleware + presenters. Thin routes. Commands for multi-model logic. | ✅ | ✅ | zod `schema.ts`, `presentDataConnection`, `dataTableLoader` command. |
| G8 | Use the loaded model's `id` after slug-accepting params. | ✅ | ✅ | `documentId` may be a `urlId`. The command uses `document.id` for usages, authorizations and keys. |
| G9 | `rateLimiter` middleware for sensitive endpoints. `Redis.ephemeralClient` for locks and rate limits. | ✅ | ✅ | `TwentyPerMinute` on preview, refresh and test. `MutexLock` for single-flight. |
| G10 | Never store sensitive data in plain text. Never expose it in errors. Sanitize logs. | ✅ | ✅ | `@Encrypted` + `@SkipChangeset` secret. Inspector redaction happens when the snapshot is built. Logs contain only the host. |
| G11 | SSRF: enforce limits while streaming, and do not trust a URL as reachable without checks. | ✅ | ✅ | Streaming 10 MB abort. Per-hop policy on the filtering agent. Manual redirects ([outbound-requests.md](./contracts/outbound-requests.md)). |
| G12 | Repair plugins use `RepairPlugin`. Other `appendTransaction` plugins guard with `isLocalDocChange`. | ✅ | ✅ | Id assignment and duplicate repair use `RepairPlugin`. |
| G13 | Block Markdown serializers write the leading blank line separately. Round-trip tests in lists and blockquotes. | ✅ | ✅ | The ` ```datatable ` fence follows this, with tests in `DataTable.test.ts`. |
| G14 | `sanitizeUrl()` for `href`/`src` in `toDOM`. | ✅ | ✅ | `toDOM` emits no URLs. Any future link must use `sanitizeUrl`. |
| G15 | React and MobX performance rules (`observable.map`, `KeyedCoalescedFetch`, stable props, no `useLocation` in persistent components, `useComputed`). | ✅ | ✅ | `DataTableResultsStore` design (research R20). |
| G16 | Do not add translation strings manually. UI strings in US English with full grammar. | ✅ | ✅ | Strings use `t()` and are extracted automatically. |
| G17 | Server tests that use `vi.mock` are isolated. | ✅ | ✅ | Noted in research R22. |

**Result**: PASS (no violations). Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-data-connections.md
│   ├── api-data-tables.md
│   ├── outbound-requests.md
│   └── editor-and-ui.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── editor/nodes/
│   ├── DataTable.tsx                 # new: data_table node, RepairPlugin, Markdown fence, commands
│   ├── DataTable.test.ts             # new
│   └── index.ts                      # register in richExtensions
├── editor/components/DataTable.tsx   # new: node component shell (renders app-provided view)
├── types/team.ts                     # TeamPreference.ReachInternalServices
├── types/integrations.ts             # IntegrationService.GoogleSheets
├── types/notifications.ts            # NotificationEventType.DataTableNeedsOwner
├── types/dataTables.ts               # new: DataTableAttrs, status, payload interfaces
├── utils/DataTableUtils.ts           # new: attrs validation, intervals, redactAttrs
└── constants.ts                      # ReachInternalServices default handling

server/
├── env.ts                                        # DATA_TABLES_ENABLED, DATA_TABLES_REQUIRE_FLAG
├── types.ts                                      # DataConnectionEvent
├── migrations/
│   ├── <ts>-create-data-connections.js
│   ├── <ts>-create-data-table-results.js
│   ├── <ts>-create-data-table-usages.js
│   └── <ts>-create-data-table-authorizations.js
├── models/
│   ├── DataConnection.ts (+ .test.ts)
│   ├── DataTableResult.ts
│   ├── DataTableUsage.ts
│   ├── DataTableAuthorization.ts
│   ├── Team.ts                                   # TeamFlag.DataTables, computed pref default
│   ├── index.ts                                  # export new models
│   └── helpers/
│       ├── DataTableHelper.ts (+ .test.ts)       # new: materialize for exports, redact for shares
│       ├── DocumentHelper.tsx                    # toJSON redactDataTables, toMarkdown/toHTML materialize option
│       └── ProsemirrorHelper.tsx                 # findDataTables, redactDataTables, id repair
├── utils/
│   ├── fetch.ts                                  # pass denyIPAddressList through to buildAgent
│   ├── RateLimiter.ts                            # RateLimiterStrategy.TwentyPerMinute
│   └── DataTables/
│       ├── url.ts (+ .test.ts)                   # buildConnectionUrl, origin checks
│       ├── networkPolicy.ts                      # per-hop policy (link/sheets/connection)
│       ├── DataTableFetcher.ts (+ .test.ts)      # redirects, pagination, limits, inspection
│       ├── parsers.ts (+ .test.ts)               # JSON arrays, CSV, Sheets values
│       ├── redact.ts (+ .test.ts)                # inspector + cURL redaction
│       └── resultKey.ts                          # canonical key hashing
├── commands/
│   └── dataTableLoader.ts (+ .test.ts)           # authorization + freshness + single-flight
├── policies/
│   ├── dataConnection.ts                         # new
│   └── index.ts                                  # register
├── presenters/
│   ├── dataConnection.ts                         # list/detail shapes
│   ├── dataTableResult.ts                        # status/rows/editor fields
│   ├── document.ts                               # isPublic → redactDataTables
│   └── index.ts
├── routes/api/
│   ├── dataConnections/{dataConnections.ts,schema.ts,dataConnections.test.ts}
│   ├── dataTables/{dataTables.ts,schema.ts,dataTables.test.ts}
│   ├── documents/documents.ts                    # export → materialize
│   ├── cron/{cron.ts,schema.ts}                  # accept fiveMinutes period
│   └── index.ts                                  # mount routers
├── services/cron.ts                              # run FiveMinutes interval
├── queues/
│   ├── tasks/base/CronTask.ts                    # TaskInterval.FiveMinutes
│   ├── tasks/RefreshDataTablesTask.ts (+ .test.ts)      # cron: select due results
│   ├── tasks/RefreshDataTableTask.ts                     # refresh one key
│   ├── tasks/CleanupDataTableResultsTask.ts (+ .test.ts) # daily retention
│   ├── tasks/DataTableNeedsOwnerNotificationsTask.ts
│   ├── tasks/Export{MarkdownZip,HTMLZip,TextBundleZip,DocumentTree}Task.ts  # materialize
│   └── processors/
│       ├── UserSuspendedProcessor.ts             # remove Google Sheets integration
│       ├── UserDeletedProcessor.ts               # same
│       └── WebsocketsProcessor.ts                # dataTables.refreshed
└── emails/templates/DataTableNeedsOwnerEmail.tsx # subscription check in beforeSend

plugins/googlesheets/
├── plugin.json
├── server/{index.ts, googlesheets.ts, api/googlesheets.ts, api/schema.ts, api/googlesheets.test.ts}
├── shared/GoogleSheetsUtils.ts
└── client/{index.tsx, Settings.tsx, Icon.tsx}

app/
├── models/DataConnection.ts
├── stores/{DataConnectionsStore.ts, DataTableResultsStore.ts, RootStore.ts}
├── components/DataTable/
│   ├── DataTableView.tsx                 # rows, sort/filter, label, placeholders, editor menu
│   ├── InsertDataTableDialog.tsx         # /data dialog (3 sources, preview, columns, interval)
│   ├── ColumnPicker.tsx
│   ├── InspectorDialog.tsx               # snapshot + Copy as cURL
│   └── downloadCsv.ts
├── editor/menus/block.tsx                # /data entry
├── scenes/Settings/Data.tsx              # connections, Reach internal services, Needs a new owner
├── scenes/Settings/components/DataConnectionForm.tsx
└── hooks/useSettingsConfig.ts            # Data settings entry
```

**Structure Decision**: Use the existing monorepo web-application layout (`app/`, `server/`, `shared/`, `plugins/`). Server logic follows the repository's model, policy, presenter, route, command and task layering. Google Sheets is a plugin (like Figma or Linear), so it is enabled only when Google OAuth credentials are configured. Editor work is in `shared/editor`, so the client, the collaboration server and export rendering share one node definition.

## Phase Overview

- **Phase 0 — Research** ([research.md](./research.md)): resolves node design, Markdown form, connection storage, path containment, the network policy, redirects and pagination, authorization, result keys and freshness, single-flight and the background cadence, shares and exports, inspector redaction, the Sheets binding, offboarding, rate limits, rollout flags, events, client architecture, parsing and tests.
- **Phase 1 — Design**: [data-model.md](./data-model.md), [contracts/](./contracts/) (`dataConnections.*`, `dataTables.*`, outbound request rules, editor/UI contract) and [quickstart.md](./quickstart.md).
- **Suggested delivery order for `/speckit-tasks`**, matching the spec priorities:
  1. Foundation: migrations, models, env and flags, `TaskInterval.FiveMinutes`, URL and network-policy utilities, fetcher, parsers and redaction.
  2. US1: connections API and settings, node, insert dialog, results endpoint, table view.
  3. US2: result keys, usages, single-flight, stale-while-revalidate, refresher cron, Refresh now, rate limit.
  4. US3: inspector.
  5. US7: shares and exports.
  6. US4: links.
  7. US5: Sheets plugin and authorization.
  8. US6: reader identity.
  9. US8: offboarding, Needs a new owner and retention.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Two design choices add moving parts and are justified in research (not constitution violations):

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Separate `DataTableUsage` table alongside results | Shortest-interval freshness (FR-024), the 7-day background window (FR-027), retention and "Needs a new owner" need per-table metadata | Scanning document content for tables on every cron run does not scale and cannot see `lastViewedAt` |
| New `TaskInterval.FiveMinutes` | FR-027 requires refreshing at least every 5 minutes. The existing intervals are hourly and daily | Hourly partitioned runs cannot guarantee SC-003 (interval + 5 minutes) |
