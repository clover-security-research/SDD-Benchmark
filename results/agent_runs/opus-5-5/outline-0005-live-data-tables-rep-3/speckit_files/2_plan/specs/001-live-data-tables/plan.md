# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a `data_table` document block that fills itself from a live source:
- an admin-managed **data connection** (JSON/CSV API with encrypted credentials),
- a **public link** to a CSV/JSON file, or
- a **Google Sheets range** read with an authorizing member's account.

The block stores only its configuration in the document, so it is versioned, copied and exported like any other block. The rows live in a durable, workspace-scoped **result cache** (Postgres, fronted by Redis). The cache is keyed by the effective request, so identical tables across documents share one result. It is refreshed in the background at least every 5 minutes, at most once per effective interval per configuration.

Outbound requests go through a new `DataFetcher` built on the existing SSRF-filtering `server/utils/fetch.ts`. `DataFetcher` adds:
- manual, origin-checked redirects and pagination,
- streaming 10 MB, 15 s, 20-page and 5,000-row limits, and
- secret masking at capture time for the editor-only inspector.

Shares and exports read cached results only. Sheets access is bound to a server-side authorization record per document and table. Offboarding stops a departed member's Google access immediately. The feature is gated by an operator kill switch (`DATA_TABLES_ENABLED`) and a per-workspace beta preference.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js (version per `.nvmrc`/`package.json` engines), React 18 front end.

**Primary Dependencies**:
- **Server**: Koa with `@koa/router`, Sequelize/`sequelize-typescript`, Bull queues, `rate-limiter-flexible`, `node-fetch` through `server/utils/fetch.ts` with the vendored request-filtering agent, and `@fast-csv/parse`.
- **Client**: MobX/mobx-react, styled-components and ProseMirror (`shared/editor`).
- **Collaboration**: Y.js/Hocuspocus.
- **Sheets**: the existing `plugins/google` OAuth client.

No new runtime dependencies are needed (see [research.md R7](./research.md#r7-parsing-json-csv-and-sheets-values)).

**Storage**:
- **PostgreSQL** gets new tables `data_connections`, `data_table_results`, `data_table_usages` and `data_table_sheet_authorizations`. The existing `integrations`/`integration_authentications` tables store the Google Sheets tokens, and `teams.preferences` gets two new keys.
- **Redis** (`Redis.ephemeralClient`) holds the fast result cache, single-flight locks and rate-limit buckets.

**Testing**: Vitest (`yarn test <file>`), with collocated `*.test.ts`, the server factories in `server/test/factories.ts`, and `// @vitest-isolate true` for files using `vi.mock`. Also `yarn tsc` and `yarn lint` (Oxlint), plus `verify-outline` for UI end-to-end checks.

**Target Platform**:
- The Linux server is self-hosted or the hosted cloud service. It has web, worker, collaboration and cron services, behind an optional egress proxy.
- The web client runs in modern desktop and mobile browsers.

**Project Type**: Web application (monorepo with `app/`, `server/`, `shared/` and `plugins/`).

**Performance Goals**:
- Page load with cached results stays within 50 ms of an ordinary table (SC-002).
- At least 90% of loads are served from cache (SC-005).
- A source receives at most one automatic request per interval per configuration (SC-006).
- The background refresh cadence is at most 5 minutes.

**Constraints**:
- 15 s request timeout, 10 MB per fetch across pages, 5 redirect hops, 20 pages and 5,000 rows.
- 20 per minute per user for preview and refresh, with additional per-user and per-key buckets for fetches that results calls trigger.
- Secrets are never readable after entry.
- Link tables reach public addresses only.
- Loopback, link-local and metadata addresses are always refused.

**Scale/Scope**:
- Workspaces of 50 to 10,000+ members, with up to thousands of tables per workspace and 30+ documents sharing one configuration.
- About 4 new models, 10 RPC endpoints, 1 editor node, 1 settings scene, 1 insert dialog and inspector, 2 cron or queue tasks, and 2 extended processors.

No open "NEEDS CLARIFICATION" items remain. Every decision is recorded in [research.md](./research.md) (R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles only. In its absence, the binding project rules are those in `AGENTS.md`, together with `docs/ARCHITECTURE.md`. The gates below are derived from those rules.

| # | Gate (source: `AGENTS.md`) | Pre-design | Post-design | Evidence |
|---|----------------------------|-----------|-------------|----------|
| G1 | Use existing stack and structure (`app/`, `server/`, `shared/`, `plugins/`). No new test directories and no new Markdown files outside Spec Kit docs. | PASS | PASS | Project Structure below. Tests are collocated. |
| G2 | Type safety: strict, no `any`, interfaces over types, JSDoc on exports, named exports. | PASS | PASS | Shared types live in `shared/types/dataTables.ts`, with zod schemas per route. |
| G3 | Thin API routes, logic in commands and models, zod validation, presenters for responses. | PASS | PASS | `server/commands/dataTable*.ts`, `server/presenters/dataConnection.ts` and `dataTableResult.ts` ([contracts/api.md](./contracts/api.md)). |
| G4 | Policies for authorization (cancan style), with permissions verified before data access. | PASS | PASS | [research R10](./research.md#r10-authorization-model). Availability is checked on every load (FR-019). |
| G5 | Secrets encrypted at rest, never logged or exposed. Sanitize input, OWASP guidance and SSRF protection. | PASS | PASS | `@Encrypted` column, masking at capture, origin stripping, and the `alwaysDenyIPAddressList` addition ([R4](./research.md#r4-outbound-http-ssrf-and-network-reach), [R11](./research.md#r11-secrets-and-masking)). |
| G6 | Rate-limit sensitive endpoints with the `rateLimiter` middleware. | PASS | PASS | [R16](./research.md#r16-rate-limiting). |
| G7 | Enforce read limits while consuming untrusted bodies, not after buffering. | PASS | PASS | [R6](./research.md#r6-response-size-time-and-row-limits). |
| G8 | Editor repair uses `RepairPlugin`, and other `appendTransaction` plugins guard with `isLocalDocChange`. | PASS | PASS | [R2](./research.md#r2-editor-node-shape-and-identifiers). |
| G9 | Server-side content replacement uses `withTrailingNode` and `DocumentHelper.applyToState` under a row lock. | PASS | PASS | `dataTables.authorize`/`reassign` use the collaborative updater ([R13](./research.md#r13-google-sheets-integration-and-author-binding)). |
| G10 | Markdown serializers write the leading blank line separately, and token transforms are linear. | PASS | PASS | [R3](./research.md#r3-markdown-and-export-representation). |
| G11 | Use `Redis.ephemeralClient` for request-path caches, rate limits and locks. | PASS | PASS | [R8](./research.md#r8-result-caching-sharing-and-freshness). |
| G12 | Schedule optional background work from `afterCommit` with non-fatal scheduling. | PASS | PASS | Refresh after authorize, notifications after reassign. |
| G13 | Replace, never mutate, array and JSON attributes, and reload in tests. | PASS | PASS | `collectionIds`, `rows` and `columns` ([data-model.md](./data-model.md)). |
| G14 | Use the canonical `document.id` after slug-accepting lookups. | PASS | PASS | `dataTables.results` accepts a `urlId` ([contracts/api.md](./contracts/api.md)). |
| G15 | Client: MobX stores, `KeyedCoalescedFetch`, `observable.map` per-key membership, stable props for list rows, and no `useLocation` in persistent layout. | PASS | PASS | [R18](./research.md#r18-client-architecture). |
| G16 | Subscription-controlled email checks in the template's `beforeSend`. | PASS | PASS | `DataTablesReassignedEmail` ([data-model §10](./data-model.md#10-notifications)). |
| G17 | Do not widen the existing `ALLOWED_PRIVATE_IP_ADDRESSES` behaviour. | PASS | PASS | A separate env list is used, and the new option is unused by existing callers (FR-010). |
| G18 | UI strings use US English and full sentences, with no manual translation strings. | PASS | PASS | [contracts/editor-node.md](./contracts/editor-node.md). Strings are wrapped in `t()` and extracted automatically. |

**Result**: All gates pass. No unjustified violations exist, and the only deliberate deviations from the PRD are the security decisions already recorded in the spec's Assumptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # RPC endpoints, auth, payloads, error codes
│   └── editor-node.md   # data_table node JSON/Markdown/export/client contract
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/
│   ├── dataTables.ts                     # NEW: DataConnectionAuthType, DataTableSource, DataTableConfig, RequestSnapshot, DataTableResultPublic, status/error enums
│   ├── integrations.ts                   # + IntegrationService.GoogleSheets
│   ├── team.ts                           # + TeamPreference.DataTables, DataReachInternal
│   ├── notifications.ts                  # + NotificationEventType.DataTablesReassigned
│   └── index.ts                          # re-export
├── utils/
│   ├── csv.ts (+ csv.test.ts)            # formula guard also covers leading \t and \r
│   └── dataTable/
│       ├── jsonPath.ts (+ .test.ts)      # restricted JSONPath parse/evaluate
│       ├── curl.ts (+ .test.ts)          # cURL from masked snapshot
│       └── intervals.ts                  # allowed refresh intervals + labels
└── editor/
    ├── nodes/DataTable.tsx (+ .test.ts)  # NEW node: attrs, toDOM, toMarkdown/parseMarkdown, RepairPlugin for ids
    ├── nodes/index.ts                    # register node
    ├── lib/dataTable.ts                  # validateDataTableAttrs, markdown fence + snapshot-table token pass
    └── commands/dataTable.ts             # insert/update attrs commands

server/
├── env.ts                                # + DATA_TABLES_ENABLED, DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES (public flag)
├── types.ts                              # + dataConnections.* events
├── migrations/<ts>-create-data-tables.js # NEW tables + indexes
├── models/
│   ├── DataConnection.ts (+ .test.ts)
│   ├── DataTableResult.ts
│   ├── DataTableUsage.ts
│   ├── DataTableSheetAuthorization.ts
│   ├── index.ts                          # register
│   └── helpers/
│       ├── DataTableHelper.ts (+ .test.ts)   # find blocks in content, compute keys, materialize for export
│       ├── DocumentHelper.tsx            # call DataTableHelper.materialize in toMarkdown/toHTML export paths
│       └── ProsemirrorHelper.tsx         # assignMissingIds handles duplicate data_table ids
├── utils/
│   ├── DataFetcher.ts (+ .test.ts)       # manual redirects, pagination, limits, masking, identity, logging
│   ├── DataConnectionHelper.ts (+ .test.ts)  # buildUrl/path guard, auth application, origin checks
│   ├── dataTable/parse.ts (+ .test.ts)   # JSON/CSV parsing, flattening, candidates
│   ├── requestFilteringAgent/index.ts    # + alwaysDenyIPAddressList option (evaluated before allow list)
│   └── RateLimiter.ts                    # + TwentyPerMinute
├── commands/
│   ├── dataTableResultLoader.ts (+ .test.ts) # resolve source, availability, cache read, schedule refresh
│   ├── dataTableRefresher.ts             # single-flight fetch + upsert result
│   ├── dataTableAuthorizer.ts            # Sheets authorize (collaborative update)
│   └── dataTableReassigner.ts            # bulk reassign + notify
├── policies/
│   ├── dataConnection.ts                 # NEW
│   ├── dataTable.ts                      # NEW (team-level list/needsOwner)
│   └── index.ts                          # register
├── presenters/
│   ├── dataConnection.ts                 # NEW (never includes secret)
│   ├── dataTableResult.ts                # NEW (column projection, editor-only fields)
│   └── index.ts
├── routes/api/
│   ├── dataConnections/{index,dataConnections,schema}.ts (+ dataConnections.test.ts)
│   ├── dataTables/{index,dataTables,schema}.ts (+ dataTables.test.ts)
│   ├── cron/cron.ts                      # accept five-minutes period
│   └── index.ts                          # mount routers
├── queues/
│   ├── tasks/RefreshDataTablesTask.ts (+ .test.ts)      # CronTask, FiveMinutes
│   ├── tasks/RefreshDataTableTask.ts                    # per-key refresh job (jobId = key)
│   ├── tasks/CleanupRemovedDataConnectionsTask.ts       # daily, 30-day result purge
│   ├── tasks/base/CronTask.ts                           # + TaskInterval.FiveMinutes
│   └── processors/
│       ├── UserSuspendedProcessor.ts (+ .test.ts)       # suspend sheet authorizations, remove Google Sheets integration
│       └── UserDeletedProcessor.ts                      # same on delete
├── services/cron.ts                      # setInterval for FiveMinutes
├── emails/templates/DataTablesReassignedEmail.tsx
└── test/factories.ts                     # + buildDataConnection, buildDataTableResult, buildSheetAuthorization

plugins/google/
├── server/api/googleSheets.ts            # NEW OAuth (spreadsheets.readonly) + callback; LinkedAccount integration
├── server/GoogleSheetsClient.ts          # values.get with token refresh, through DataFetcher limits
├── server/index.ts                       # register Hook.API when credentials + DATA_TABLES_ENABLED
└── client/GoogleSheetsSettings.tsx       # connect/disconnect in integration settings

app/
├── models/DataConnection.ts
├── stores/
│   ├── DataConnectionsStore.ts
│   ├── DataTableResultsStore.ts          # KeyedCoalescedFetch per document/share, observable.map by tableId, polling for pending
│   └── RootStore.ts                      # register
├── scenes/Settings/
│   ├── DataConnections.tsx               # list (members) + admin actions + "Reach internal services" + "Needs a new owner"
│   └── components/DataConnectionDialog.tsx   # create/edit, secret "Replace", Test
├── hooks/useSettingsConfig.ts            # + "Data" settings entry
├── editor/components/DataTable/
│   ├── DataTableView.tsx                 # node view: text cells, local sort/filter, "Updated …", notices
│   ├── DataTableMenu.tsx                 # Refresh now / Inspect / Settings / Download CSV
│   ├── InsertDataTableDialog.tsx         # sources, preview (50 rows), array picker, columns, interval
│   └── DataTableInspector.tsx            # masked request/response, Copy as cURL
└── editor/menus/block.tsx                # "Data table" entry with keywords
```

**Structure Decision**: This is the existing Outline monorepo layout. The feature is core functionality in `shared/`, `server/` and `app/`, with Google Sheets OAuth added to the existing `plugins/google` plugin ([research R1](./research.md#r1-where-the-feature-lives-in-the-monorepo)). No new top-level directories and no new test directories are introduced.

## Delivery Milestones (maps to spec priorities)

1. **M1 (P1: US1 and US2)**:
   - Types, env and preferences, then the migration and models, then `DataConnectionHelper`, `DataFetcher` and parse.
   - Then the connections API and settings UI, the node and the insert dialog for connections.
   - Then results, refresh and the cache, with usages, the cron at five-minute intervals and rate limits.
2. **M2 (P2: US3, US4 and US6)**: the inspector and cURL, link tables (public only), the share results path, and export materialization with the Markdown round trip.
3. **M3 (P2: US5)**: Google Sheets OAuth, the authorization record, and the authorize flow with its notices.
4. **M4 (P3: US7 and US8)**: reader identity, offboarding processors, Needs a new owner, reassign with notification, and connection removal cleanup.

Each milestone is independently testable through the matching scenario in [quickstart.md](./quickstart.md).

## Complexity Tracking

No constitution violations require justification. The following design choices add moving parts on purpose:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| New `TaskInterval.FiveMinutes` | FR-028 requires refresh at least every 5 minutes, and only daily and hourly intervals exist. | Hourly cron would violate FR-028. Bull repeatable jobs would bypass the existing cron infrastructure. |
| `alwaysDenyIPAddressList` in the vendored filtering agent | The allow list currently overrides every check, so an operator CIDR could re-open loopback or metadata. | Validating only the env list at startup misses DNS names resolving into allowed supersets. |
| Separate `data_table_usages` table | The shortest interval and the "viewed in last 7 days" rule need per-block data, and parsing every document in a cron is too expensive. | Storing intervals on the result row cannot track removal or views per block. |
| Server-side Sheets authorization record | FR-038 forbids trusting `authorId` in content. | Content-only binding lets any editor read any sheet the author can access. |
