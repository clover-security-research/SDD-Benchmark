---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. SC-007 requires the security invariants to be "verified by security review and automated tests", and plan.md, research.md R19 and quickstart.md name the collocated Vitest files that must exist. Test tasks are listed first in each story and should fail before the implementation tasks in that story land. (Decision recorded here because nobody was available to confirm.)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Outline monorepo: `shared/`, `server/`, `app/`, `plugins/` at the repository root (plan.md "Project Structure").
- Tests are collocated `*.test.ts` files next to the code. Do not create test directories. Any server test using `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.
- Run single files with `yarn test path/to/file.test.ts`; never the whole suite.

## Citation convention

Field constraints are canonical in `data-model.md` and are cited, not restated, as `data-model.md Entity.field`. Entity names map to sections as follows:
`DataConnection` (§1), `data_table` (§2, ProseMirror node attrs), `DataTableResult` (§3), `DataTableUsage` (§4), `DataTableSheetAuthorization` (§5), `Integration` / `IntegrationAuthentication` (§6, Google Sheets), `RequestSnapshot` (§7), `TeamPreference` (§8), `env` (§9, operator settings), `NotificationEventType` (§10).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, configuration switches and infrastructure primitives that every story uses.

- [X] T001 Create `shared/types/dataTables.ts` with `DataConnectionAuthType` (data-model.md `DataConnection.authType`), `DataTableSource` (data-model.md `data_table.source`), `DataTableFormat` (data-model.md `data_table.format`), `DataTableColumn` (data-model.md `data_table.columns`), `DataTableConfig` (node attrs without `id`/`authorId`, per contracts/editor-node.md), `RequestSnapshot` (data-model.md `RequestSnapshot.requests`, `RequestSnapshot.parse`, `RequestSnapshot.totalBytes`, `RequestSnapshot.totalDurationMs`), `DataTableResultStatus` (data-model.md `DataTableResult.status`), `DataTableErrorCode` (data-model.md `DataTableResult.errorCode` plus the contract error codes in contracts/api.md), and `DataTableResultPublic` (contracts/api.md); re-export from `shared/types/index.ts`; JSDoc every export
- [X] T002 [P] Create `shared/utils/dataTable/intervals.ts` exporting the allowed refresh intervals, the default and translated labels per data-model.md `data_table.refreshInterval` (FR-017)
- [X] T003 [P] Add `DATA_TABLES_ENABLED` (data-model.md `env.DATA_TABLES_ENABLED`, exposed in `env.public`) and `DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES` (data-model.md `env.DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES`, parsed as IP/CIDR list) to `server/env.ts`, and add both to `.env.sample` with comments
- [X] T004 [P] Add `TeamPreference.DataTables` and `TeamPreference.DataReachInternal` (data-model.md `TeamPreference.DataTables`, `TeamPreference.DataReachInternal`) to `shared/types/team.ts`, their defaults to `TeamPreferenceDefaults` in `shared/constants.ts`, and accept them as booleans in `preferences` in `server/routes/api/teams/schema.ts` (admin-only via the existing `teams.update` policy; the existing `teams.update` event records changes per FR-005)
- [X] T005 [P] Add `TaskInterval.FiveMinutes = "five-minutes"` in `server/queues/tasks/base/CronTask.ts` (including the stagger window), a `setInterval` for it in `server/services/cron.ts`, and accept the `five-minutes` period in `server/routes/api/cron/cron.ts`; when cron is driven externally and the new period is never called, run five-minute tasks from the hourly trigger and log a startup warning (research.md R9)
- [X] T006 [P] Add `RateLimiterStrategy.TwentyPerMinute` (20 requests / 60 s) in `server/utils/RateLimiter.ts`
- [X] T007 [P] Extend the formula guard in `shared/utils/csv.ts` so `CSVHelper.escapeCSVField`/`sanitizeValue` also prefix `'` before a leading `\t` or `\r`, and add cases for `=`, `+`, `-`, `@`, `\t`, `\r` to `shared/utils/csv.test.ts` (FR-021, research.md R7)

**Checkpoint**: Types, flags, cron period and rate-limit strategy exist; `yarn tsc` passes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, network-safe fetching, parsing, the editor node, keys and policies that all stories build on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Persistence

- [X] T008 Generate a migration with `yarn sequelize migration:create --name=create-data-tables` in `server/migrations/` creating `data_connections`, `data_table_results`, `data_table_usages` and `data_table_sheet_authorizations` with every column, FK action, default, enum and index from data-model.md §1, §3, §4 and §5 (including the partial unique index for data-model.md `DataConnection.name`, unique `(teamId, key)` for data-model.md `DataTableResult.key`, the `(expiresAt) WHERE readerId IS NULL` index, unique `(documentId, tableId)` for data-model.md `DataTableUsage.tableId` and `DataTableSheetAuthorization.tableId`); include a working `down`
- [X] T009 [P] Create `server/models/DataConnection.ts` (extends `ParanoidModel`) with columns and validation per data-model.md `DataConnection.teamId`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.secret` (BLOB with `@Encrypted`), `DataConnection.sendReaderIdentity`, `DataConnection.availableInAll`, `DataConnection.collectionIds`, `DataConnection.createdById`, `DataConnection.lastModifiedById`; add `hasSecret`, `authOrigin` and `isAvailableIn(collectionId)` per data-model.md §1 "Derived / methods"; `collectionIds` must be replaced, never mutated
- [X] T010 [P] Create `server/models/DataTableResult.ts` (`IdModel`) per data-model.md `DataTableResult.teamId`, `DataTableResult.key`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.sheetsUserId`, `DataTableResult.readerId`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.status`, `DataTableResult.errorCode`, `DataTableResult.errorMessage`, `DataTableResult.fetchedAt`, `DataTableResult.attemptedAt`, `DataTableResult.expiresAt`, `DataTableResult.snapshot`; add a static `recordAttempt` upsert implementing the state transitions in data-model.md §3 (failed refresh keeps `rows`/`fetchedAt`; `rows` replaced, never mutated)
- [X] T011 [P] Create `server/models/DataTableUsage.ts` (`IdModel`) per data-model.md `DataTableUsage.teamId`, `DataTableUsage.documentId`, `DataTableUsage.tableId`, `DataTableUsage.resultKey`, `DataTableUsage.sourceType`, `DataTableUsage.connectionId`, `DataTableUsage.personalized`, `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt`
- [X] T012 [P] Create `server/models/DataTableSheetAuthorization.ts` (`IdModel`) per data-model.md `DataTableSheetAuthorization.teamId`, `DataTableSheetAuthorization.documentId`, `DataTableSheetAuthorization.tableId`, `DataTableSheetAuthorization.userId`, `DataTableSheetAuthorization.integrationId`, `DataTableSheetAuthorization.spreadsheetId`, `DataTableSheetAuthorization.range`, `DataTableSheetAuthorization.suspendedAt` (columns and associations only; usability logic is added in US5)
- [X] T013 Register the four models in `server/models/index.ts` and add `buildDataConnection`, `buildDataTableResult`, `buildDataTableUsage` and `buildSheetAuthorization` factories to `server/test/factories.ts` (depends on T009–T012)
- [X] T014 [P] Add `dataConnections.create`, `dataConnections.update` and `dataConnections.delete` event names and their data shape (`changes: string[]`, `secretReplaced: boolean`, never values) to `server/types.ts` and the `Event` model's allowed names (data-model.md §1 "Events")
- [X] T015 [P] Add model tests in `server/models/DataConnection.test.ts`: `secret` is encrypted at rest and absent from `toJSON`, `isAvailableIn` for all/selected/null collection, name uniqueness ignores soft-deleted rows, `collectionIds` change persists after `reload()`

### Network-safe fetching and parsing

- [X] T016 [P] Add an `alwaysDenyIPAddressList` option to `server/utils/requestFilteringAgent/index.ts`, evaluated before `allowIPAddressList`; existing callers do not pass it so `ALLOWED_PRIVATE_IP_ADDRESSES` behaviour is unchanged (FR-010, research.md R4)
- [X] T017 [P] Write `server/utils/DataConnectionHelper.test.ts` covering `buildUrl` rejections (`//evil`, `https://evil`, `@evil`, `/../x`, `/%2e%2e/x`, `\\evil`, control characters, scheme) and acceptance of `/stock?warehouse=RTM` and `?q=1`, base-URL normalization, applying each `authType`, and same-origin checks
- [X] T018 Implement `server/utils/DataConnectionHelper.ts`: `normalizeBaseUrl` (data-model.md `DataConnection.baseUrl`), `validateAuthName` (data-model.md `DataConnection.authName`), `buildUrl(baseUrl, path)` (data-model.md `data_table.path`, research.md R5), `applyAuth(request, connection)` for `none`/`bearer`/`header`/`query`/`basic`, `secretValues(connection)` (raw secret, query value and base64 `user:password` for masking) and `isSameOrigin(url, connection)` (make T017 pass)
- [X] T019 [P] Write `shared/utils/dataTable/jsonPath.test.ts` and implement the restricted JSONPath parser/evaluator plus candidate-array discovery (walk to depth 4) in `shared/utils/dataTable/jsonPath.ts` per data-model.md `data_table.rowsPath`; reject anything outside `$`, `$.a.b`, `$.a[0].b`
- [X] T020 [P] Write `server/utils/dataTable/parse.test.ts` and implement `server/utils/dataTable/parse.ts`: JSON rows via `rowsPath` with one-level dotted flattening and value coercion, CSV via `@fast-csv/parse` from a byte-limited stream with first-row headers and de-duplicated blank/duplicate headers, format detection from `Content-Type` then sniffing, a 5,000-row cap setting `truncated` (data-model.md `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.columns`), and `rows_path_not_array`/`parse_error` codes (research.md R7)
- [X] T021 Write `server/utils/DataFetcher.test.ts` (`// @vitest-isolate true`, local `http.createServer` source plus `request-filtering-agent` mocks) covering: manual redirects ≤ 5 hops with each hop re-validated; pagination via `Link: rel="next"`, top-level `next` and `links.next` up to 20 pages; credentials removed and pagination stopped on a cross-origin hop/page; a 12 MB body aborting at 10 MB with `too_large` across pages; a 16 s delay giving `timeout`; loopback and metadata refused for connection fetches even with `0.0.0.0/0` allow-listed; internal `10.x` reachable only when `dataReachInternal` is on and the env list contains it; snapshot masking of header, query and basic secrets in URLs, headers, response headers, body excerpt and errors; log lines without secrets, query strings or bodies
- [X] T022 Implement `server/utils/DataFetcher.ts` on top of `server/utils/fetch.ts`: `redirect: "manual"`, per-request 15 s timeout, streaming byte counter shared across pages with `AbortController` at 10 MB, 5 hops / 20 pages, same-origin-only credentials via `DataConnectionHelper`, connection-mode network options (`allowIPAddressList` = data-model.md `env.DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES` only when data-model.md `TeamPreference.DataReachInternal` is on, `alwaysDenyIPAddressList` always set per research.md R4), a masked `RequestSnapshot` built at capture time (data-model.md `RequestSnapshot.requests` — at most 25 entries, 64 KB `bodyExcerpt`), fixed user-facing messages for data-model.md `DataTableResult.errorMessage`, and `Logger.info("dataTables", …)` with only `{ tableId, sourceType, status, durationMs, bytes, rows, cache }` (FR-014, FR-015, FR-045; make T021 pass)

### Editor node and content helpers

- [X] T023 [P] Implement `validateDataTableAttrs` in `shared/editor/lib/dataTable.ts` enforcing data-model.md `data_table.id`, `data_table.source`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.authorId`, `data_table.format`, `data_table.rowsPath`, `data_table.columns`, `data_table.refreshInterval` (per-source required fields included); `path` is syntax-checked here and fully checked by `DataConnectionHelper.buildUrl` on the server
- [X] T024 Create the `data_table` node in `shared/editor/nodes/DataTable.tsx` (atom, block, selectable, draggable; attrs and defaults from data-model.md §2; `toDOM` as `<div data-type="data-table" data-id>` with no config in `href`/`src`; `toPlainText` as tab-joined labels; internal Markdown fence `datatable` via `toMarkdown`/`parseMarkdown` omitting `authorId`, writing the leading blank line separately from the opener; a `RepairPlugin` from `shared/editor/plugins/RepairPlugin.ts` that assigns missing ids and replaces duplicate ids) and register it in the full and basic schemas in `shared/editor/nodes/index.ts` (not comment/inline schemas)
- [X] T025 [P] Write `shared/editor/nodes/DataTable.test.ts`: `parse → serialize → parse` structural equality for the `datatable` fence at top level, inside bullet/ordered lists, inside blockquotes and after empty paragraphs; `authorId` omitted from Markdown; `RepairPlugin` assigns a missing id and a fresh id to a duplicate after paste; invalid attrs are flagged by `validateDataTableAttrs`
- [X] T026 [P] Add insert/update-attrs commands in `shared/editor/commands/dataTable.ts` (insert assigns a new UUID `id`; update merges attrs without touching `id`)
- [X] T027 Extend `ProsemirrorHelper.assignMissingIds` in `server/models/helpers/ProsemirrorHelper.tsx` to also replace duplicated `data_table` ids, with cases in `server/models/helpers/ProseMirrorHelper.test.ts` (FR-012)
- [X] T028 Create `server/models/helpers/DataTableHelper.ts` with `findBlocks(doc)` (returns validated `data_table` attrs by id), `computeKey(input)` (sha256 of canonical JSON per research.md R8, producing data-model.md `DataTableResult.key`; secret query params removed from `finalUrl`; `sheetsUserId` and `readerId` inputs accepted but optional) and `isEnabled(team)` (data-model.md `env.DATA_TABLES_ENABLED` and `TeamPreference.DataTables`), with tests in `server/models/helpers/DataTableHelper.test.ts` (same config in two workspaces gives different keys; columns and interval do not change the key)

### Authorization and gating

- [X] T029 [P] Create `server/policies/dataConnection.ts` (`listDataConnections`/`createDataConnection` on `Team`; `read`/`update`/`delete`/`test` on `DataConnection` for admins of its team; guests and viewers denied listing) and `server/policies/dataTable.ts` (`needsOwner`/`reassignDataTables` on `Team` for admins, `useDataConnection` per research.md R10), and register both in `server/policies/index.ts`
- [X] T030 Add a `dataTablesEnabled()` middleware (in `server/routes/api/dataTables/middlewares.ts`) that throws `ValidationError("Data tables are not enabled")` when `DataTableHelper.isEnabled(team)` is false, for reuse by every `dataConnections.*` and `dataTables.*` route except `dataTables.results` (research.md R17)

**Checkpoint**: Foundation ready — migrations run (`yarn db:migrate`), node round-trips, fetcher and helpers pass their tests; user story implementation can begin.

---

## Phase 3: User Story 1 - Admin connects a data source and an editor adds a live table from it (Priority: P1) 🎯 MVP

**Goal**: Admins manage connections in Settings → Data; editors insert a connection-backed table with preview, column picks and an interval; readers see rows with "Updated N minutes ago" and local sort/filter; editors can "Refresh now".

**Independent Test**: Create a connection to a test JSON API, insert a table from it in a document, confirm a viewer sees the rows and that the table updates after the source changes and the refresh interval passes (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

- [X] T031 [P] [US1] Write `server/routes/api/dataConnections/dataConnections.test.ts`: admin create/update/delete/test with events recorded; `list` for members without admin fields; `info`/`update`/`delete`/`test` forbidden for members; guests and viewers denied `list`; API-key auth rejected for create/update; omitting `secret` keeps it, a new value replaces it; no response or event contains the secret for `bearer`, `header`, `query`, `basic`; unknown/foreign `collectionIds` rejected; routes 400 when the feature is disabled
- [X] T032 [P] [US1] Write `server/routes/api/dataTables/dataTables.test.ts` (`// @vitest-isolate true`, `vi.mock("@server/utils/fetch")`) for US1: `preview` returns ≤ 50 rows, `candidates` and a masked `snapshot`, and stores nothing (FR-047); `preview` refused for non-editors and for a connection unavailable in the collection; `results` returns `pending` then `ok` with visible columns and labels only (hidden columns absent); `results` for a block whose connection is unavailable in the current collection returns `not_available`, sends no request and serves the last cached rows; a connection id from another team returns `source_removed`; slug (`urlId`) input works and usages store the canonical `document.id`; `refresh` bypasses freshness and returns new rows; `refresh` and `preview` are rate-limited at 20/min

### Implementation for User Story 1

- [X] T033 [P] [US1] Create `server/presenters/dataConnection.ts` (public fields for all members; `baseUrl`, `authName`, `hasSecret` only when the actor can `read` the connection; never `secret`) and export it from `server/presenters/index.ts`
- [X] T034 [P] [US1] Create `server/routes/api/dataConnections/schema.ts` with zod schemas for `list`, `info`, `create`, `update`, `delete`, `test` per contracts/api.md, validating data-model.md `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.secret` (task-specific: request string length 1–4,096; required unless `authType = none`; required when `update` changes to a secret-requiring type), `DataConnection.availableInAll` and `DataConnection.collectionIds` (task-specific: non-empty when `availableInAll = false`)
- [X] T035 [US1] Implement `server/routes/api/dataConnections/dataConnections.ts` and `index.ts` (thin routes with `auth()`, `validate`, `transaction()`, policy checks, `dataTablesEnabled()`, `AuthenticationType.APP` for create/update/delete, `rateLimiter(TwentyPerMinute)` on `test`; `test` calls `DataFetcher` for a GET to the base URL and stores nothing; collection ids verified to belong to the team; events per T014) and mount the router in `server/routes/api/index.ts` (make T031 pass)
- [X] T036 [P] [US1] Create `server/presenters/dataTableResult.ts` producing `DataTableResultPublic` (column projection to visible columns with labels from data-model.md `data_table.columns`, `fetchedAt`, `stale`; `error` and `canInspect` only when the caller can update the document and is not on a share) and export it from `server/presenters/index.ts`
- [X] T037 [US1] Implement `server/commands/dataTableRefresher.ts`: resolve the request for a connection block (`DataConnectionHelper.buildUrl`, availability, network options), run `DataFetcher`, parse with `parse.ts`, and persist via `DataTableResult.recordAttempt` setting data-model.md `DataTableResult.attemptedAt`, `DataTableResult.fetchedAt` and `DataTableResult.expiresAt` (US1 uses the block's own `refreshInterval`; US2 swaps in the effective interval)
- [X] T038 [US1] Create `server/queues/tasks/RefreshDataTableTask.ts` that calls `dataTableRefresher` for one result key and block reference (task input carries `teamId`, `documentId`, `tableId`)
- [X] T039 [US1] Implement `server/commands/dataTableResultLoader.ts` per contracts/api.md `dataTables.results` steps 1–5 for connection blocks: locate blocks, resolve connections in-team with `paranoid: false` (`source_removed` when deleted or foreign), check `isAvailableIn(document.collectionId)` (`not_available`, drafts need `availableInAll`), read the durable result, schedule `RefreshDataTableTask` when missing or stale and the caller is signed in, and upsert usages per data-model.md `DataTableUsage.resultKey`, `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt` (task-specific: prune usages for blocks no longer in content); tests in `server/commands/dataTableResultLoader.test.ts`
- [X] T040 [P] [US1] Create `server/routes/api/dataTables/schema.ts` with zod schemas for `preview` (`documentId`, `config` validated with `validateDataTableAttrs`), `results` (`documentId` UUID or urlId, optional `shareId`, `tableIds` 1–50) and `refresh` (`documentId`, `tableId`)
- [X] T041 [US1] Implement `dataTables.preview`, `dataTables.results` (authenticated path, `rateLimiter(OneHundredPerMinute)`) and `dataTables.refresh` (`rateLimiter(TwentyPerMinute)`, inline fetch) in `server/routes/api/dataTables/dataTables.ts` and `index.ts`, using the canonical `document.id` after lookup, `update` policy for preview/refresh and `read` for results; mount in `server/routes/api/index.ts` (make T032 pass)
- [X] T042 [P] [US1] Create the client model `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts` (list/create/update/delete/test actions; `availableIn(collectionId)` computed) and register the store in `app/stores/RootStore.ts`
- [X] T043 [P] [US1] Create `app/stores/DataTableResultsStore.ts` (fetch per `documentId` with `KeyedCoalescedFetch`, `observable.map` keyed by `tableId`, `refresh(documentId, tableId)`, polling for `pending` with 1 s/2 s/4 s then 5 s backoff up to 60 s) and register it in `app/stores/RootStore.ts`
- [X] T044 [US1] Create `app/scenes/Settings/components/DataConnectionDialog.tsx` (name, base address, sign-in method with header/parameter/username field, secret field showing "Secret set" with "Replace" and never a value, "Send reader identity", "Available in" all/selected collections, "Test" showing the status code) using styled-components and accessible form labels
- [X] T045 [US1] Create `app/scenes/Settings/DataConnections.tsx` (list for members with name, sign-in type, creator and availability; admin-only create/edit/test/delete actions; admin-only "Reach internal services" toggle bound to data-model.md `TeamPreference.DataReachInternal`; admin-only "Enable data tables" toggle bound to data-model.md `TeamPreference.DataTables`) and add a "Data" entry to the workspace group in `app/hooks/useSettingsConfig.ts`, shown when the `listDataConnections` policy allows it and `env.DATA_TABLES_ENABLED` is true
- [X] T046 [US1] Create `app/editor/components/DataTable/DataTableView.tsx`: rows rendered as React text children only (no `dangerouslySetInnerHTML`, no linkify), local sort and filter in component state (never written to the document), "Updated N minutes ago" from `fetchedAt`, the truncated notice, the error badge and status notices for editors ("This connection isn't available in this collection", "Source removed", "This table's settings are invalid"), and the "Data tables are turned off" placeholder; reads only its own entry from `DataTableResultsStore` via `useComputed`
- [X] T047 [US1] Create `app/editor/components/DataTable/DataTableMenu.tsx` with "Refresh now", "Settings" (reopens the insert dialog in edit mode) and "Download CSV" (visible columns and labels, every cell through `CSVHelper.escapeCSVField`, shown only when the document `download` policy allows) (FR-021)
- [X] T048 [US1] Create `app/editor/components/DataTable/InsertDataTableDialog.tsx` with the "From a connection" tab: connection picker filtered by `DataConnectionsStore.availableIn(document.collectionId)`, path input, preview of ≤ 50 rows via `dataTables.preview`, JSON array picker from `candidates` (writes data-model.md `data_table.rowsPath`), column picker with rename and hide (data-model.md `data_table.columns`), interval select from `shared/utils/dataTable/intervals.ts` (data-model.md `data_table.refreshInterval`), and insert/update via `shared/editor/commands/dataTable.ts`
- [X] T049 [US1] Add an app extension `app/editor/extensions/DataTable.tsx` that renders the `data_table` node view with `DataTableView` and `DataTableMenu` through the existing `NodeViewRenderer`, register it in `app/editor/extensions/index.ts`, and add a "Data table" entry with keywords `data table csv json sheet sheets api connection` to `app/editor/menus/block.tsx`, hidden when the feature is disabled for the instance or workspace

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md scenario 1).

---

## Phase 4: User Story 2 - Fast, polite, fresh tables across many pages (Priority: P1)

**Goal**: Identical configurations share one result; pages never wait on the source when a fresh result exists; the source sees at most one automatic request per effective interval; background refresh runs every 5 minutes; Redis loss falls back to Postgres.

**Independent Test**: Insert identical configurations on 30 documents, open each many times, count requests to the test source within one interval (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T050 [P] [US2] Add sharing cases to `server/routes/api/dataTables/dataTables.test.ts`: 30 documents and 300 `results` calls produce one source request; a fresh result is served without a fetch; another workspace with the same URL gets its own result; after flushing the Redis key the durable result is still returned; per-user and per-key buckets exhausted → cached result served without scheduling
- [X] T051 [P] [US2] Write `server/queues/tasks/RefreshDataTablesTask.test.ts`: expired keys with usages viewed in the last 7 days are scheduled once (`jobId = key`); keys whose only usages are manual (`refreshInterval = 0`) or older than 7 days are skipped; the effective interval is the minimum over viewed, non-manual usages; personalized usages and removed or unavailable connections are skipped

### Implementation for User Story 2

- [X] T052 [US2] Add `DataTableUsage.effectiveInterval(teamId, resultKey)` in `server/models/DataTableUsage.ts` per data-model.md §4 "Effective interval" (data-model.md `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt`), and throttle `lastViewedAt` writes to once per 10 minutes per usage in `server/commands/dataTableResultLoader.ts`
- [X] T053 [US2] Add the Redis fast cache to `server/commands/dataTableResultLoader.ts` and `server/commands/dataTableRefresher.ts`: key `data-table:result:<teamId>:<key>` on `Redis.ephemeralClient`, value without `snapshot`, TTL = effective interval + 10 min (60 min for manual), written after the Postgres upsert commits, read before Postgres with Postgres fallback (FR-027)
- [X] T054 [US2] Add single-flight to `server/commands/dataTableRefresher.ts` with a `MutexLock` on `Redis.ephemeralClient` at `data-table:fetch:<key>` (non-blocking acquire, 30 s expiry); `dataTables.refresh` waits up to 20 s for a concurrent fetch's result; compute data-model.md `DataTableResult.expiresAt` from the effective interval (NULL when manual only)
- [X] T055 [US2] Schedule `RefreshDataTableTask` with Bull `jobId = key` deduplication in `server/commands/dataTableResultLoader.ts`, and consume the per-user (60/min) and per-key (10/min) `RateLimiterRedis` buckets before scheduling, serving cached rows when exhausted (FR-046, research.md R16)
- [X] T056 [US2] Create `server/queues/tasks/RefreshDataTablesTask.ts` (`CronTask`, `TaskInterval.FiveMinutes`): select keys with `expiresAt < now` using the `(expiresAt) WHERE readerId IS NULL` index, joined to usages viewed in the last 7 days with non-manual intervals, excluding personalized usages and removed/unavailable connections, batched with `limit`, and enqueue `RefreshDataTableTask` per key (make T050–T051 pass)

**Checkpoint**: User Stories 1 and 2 work independently; the source counter rises by one for 30 documents (quickstart.md scenario 2).

---

## Phase 5: User Story 3 - Editor debugs a broken table with the inspector (Priority: P2)

**Goal**: Editors inspect the masked request/response of the last fetch or of the insert-dialog preview and copy it as cURL with a secret placeholder.

**Independent Test**: Insert a table with a wrong JSON array path, open Inspect, confirm request and response are shown with secrets masked, fix the path and refresh (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T057 [P] [US3] Write `shared/utils/dataTable/curl.test.ts`: cURL from a masked snapshot keeps `<connection secret>` in headers, query string and basic auth, quotes shell metacharacters safely, and keeps header and parameter names
- [X] T058 [P] [US3] Add `dataTables.inspect` cases to `server/routes/api/dataTables/dataTables.test.ts`: editors get `snapshot`, `fetchedAt`, `attemptedAt`; viewers, guests and share callers get 403; the stored `snapshot` JSON contains no secret substring for `bearer`, `header`, `query` and `basic`

### Implementation for User Story 3

- [X] T059 [P] [US3] Implement `shared/utils/dataTable/curl.ts` building a cURL command from data-model.md `RequestSnapshot.requests` (first request) with the masked placeholder preserved (FR-035; make T057 pass)
- [X] T060 [US3] Add the `inspect` schema to `server/routes/api/dataTables/schema.ts` and the `dataTables.inspect` route to `server/routes/api/dataTables/dataTables.ts` (`update` on the document; returns data-model.md `DataTableResult.snapshot` for the block's key) (make T058 pass)
- [X] T061 [US3] Create `app/editor/components/DataTable/DataTableInspector.tsx` (dialog showing per request method, full URL, request headers, status, timing, response headers, 64 KB body excerpt with truncated marker, parse result and candidates; "Copy as cURL" using `shared/utils/dataTable/curl.ts`), add `inspect(documentId, tableId)` to `app/stores/DataTableResultsStore.ts`
- [X] T062 [US3] Add "Inspect" to `app/editor/components/DataTable/DataTableMenu.tsx` (editors only, when `canInspect`) and an "Inspect" action for the preview snapshot (including failed previews) in `app/editor/components/DataTable/InsertDataTableDialog.tsx`

**Checkpoint**: The inspector works from the table menu and from the insert dialog (quickstart.md scenario 3).

---

## Phase 6: User Story 4 - Quick table from a public link (Priority: P2)

**Goal**: Editors insert a table from a public CSV/JSON link with no admin involvement; links to internal addresses are always refused.

**Independent Test**: Insert a table from a public CSV link and confirm rows, headers and refresh; a loopback link is refused with the public-address message (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T063 [P] [US4] Add link-mode cases to `server/utils/DataFetcher.test.ts`: `127.0.0.1`, `10.x`, `169.254.169.254`, `[::1]`, a DNS name resolving to them and a redirect into them are refused with `blocked_address`; `ALLOWED_PRIVATE_IP_ADDRESSES` and `DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES` do not affect link fetches
- [X] T064 [P] [US4] Add link-table cases to `server/routes/api/dataTables/dataTables.test.ts`: `preview` and `results`/`refresh` for `source = link` with CSV first-row headers; a link to a private address returns the `blocked_address` message from contracts/api.md

### Implementation for User Story 4

- [X] T065 [US4] Add link mode to `server/utils/DataFetcher.ts`: `allowIPAddressList: []`, `allowPrivateIPAddress: false`, `alwaysDenyIPAddressList` set, no credentials, every hop and page re-checked (FR-007; make T063 pass)
- [X] T066 [US4] Support `source = link` (data-model.md `data_table.url`) in `server/commands/dataTableRefresher.ts`, `server/commands/dataTableResultLoader.ts` (key via `DataTableHelper.computeKey` with `sourceType = link`) and `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts` (make T064 pass)
- [X] T067 [US4] Add the "From a link" tab to `app/editor/components/DataTable/InsertDataTableDialog.tsx` (URL input, preview, array/column/interval pickers, the public-address error message shown inline)

**Checkpoint**: Link tables work and cannot reach internal addresses (quickstart.md scenario 4).

---

## Phase 7: User Story 5 - Table from a Google Sheet that only its owner can read (Priority: P2)

**Goal**: Members connect Google read-only; a Sheets table reads with its author's account only when the server-side authorization record matches; other editors can change columns and interval without breaking it; sheet or range changes require "Use my Google account".

**Independent Test**: As a member with Google connected, insert a Sheets table from a sheet only they can access; another member without sheet access sees the rows (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T068 [P] [US5] Write `server/models/DataTableSheetAuthorization.test.ts` for the usability rule in data-model.md §5: usable only when the row exists for `(documentId, tableId)`, `authorId`, `spreadsheetId` and `range` match, `suspendedAt` is null, the user is active and the integration exists; status mapping to `needs_authorization`, `reconnect_google`, `needs_new_owner`
- [X] T069 [P] [US5] Add Sheets cases to `server/routes/api/dataTables/dataTables.test.ts` (Google client mocked): `authorize` without a connected integration returns `google_not_connected`; `authorize` reads spreadsheet and range from stored content, upserts the record and sets `authorId` in collaborative state (reload and decode the state); changing columns or interval keeps the table loading; changing the range in content without authorize gives `needs_authorization` and no Google call while readers keep the last rows; a duplicated document gives `needs_authorization`; preview uses the actor's own account

### Implementation for User Story 5

- [X] T070 [P] [US5] Add `IntegrationService.GoogleSheets = "google-sheets"` (data-model.md `Integration.service`) to `shared/types/integrations.ts` with `settings` typed as `{ googleEmail: string }` (data-model.md `Integration.settings`)
- [X] T071 [US5] Create `plugins/google/server/api/googleSheets.ts` with `GET /auth/google.sheets` and `GET /auth/google.sheets.callback` (scopes per data-model.md `IntegrationAuthentication.scopes`, `access_type=offline`, `prompt=consent`, signed state from `server/utils/oauthState.ts`; upsert one `Integration` per `(teamId, userId, service)` with `type = LinkedAccount` per data-model.md `Integration.type` and data-model.md `Integration.userId`, plus `IntegrationAuthentication` with encrypted `token`/`refreshToken` per data-model.md `IntegrationAuthentication.token`, `IntegrationAuthentication.refreshToken`, `IntegrationAuthentication.expiresAt`; redirect to `/settings/integrations/google-sheets`) and register it with `Hook.API` in `plugins/google/server/index.ts` only when Google credentials are set and `DATA_TABLES_ENABLED` is true
- [X] T072 [US5] Create `plugins/google/server/GoogleSheetsClient.ts`: `values.get` with `valueRenderOption=FORMATTED_VALUE`, token refresh via `IntegrationAuthentication.refreshTokenIfNeeded`, requests through `DataFetcher` limits (15 s, 10 MB, 5,000 rows), first row as headers, masked snapshot with `parse.format = "sheets"`
- [X] T073 [P] [US5] Create `plugins/google/client/GoogleSheetsSettings.tsx` (connect/disconnect using `integrations.delete`) and register it as a settings integration in `plugins/google/client/index.tsx`
- [X] T074 [US5] Add `DataTableSheetAuthorization.isUsable(block, …)` and `statusFor(viewer)` in `server/models/DataTableSheetAuthorization.ts` per data-model.md `DataTableSheetAuthorization.userId`, `DataTableSheetAuthorization.integrationId`, `DataTableSheetAuthorization.spreadsheetId`, `DataTableSheetAuthorization.range`, `DataTableSheetAuthorization.suspendedAt` and the "Usable if and only if" rule (make T068 pass)
- [X] T075 [US5] Implement `server/commands/dataTableAuthorizer.ts`: in a transaction, lock the document row, read the block from stored content, upsert the authorization for `(document.id, tableId)` with the actor and their integration, set the block's data-model.md `data_table.authorId` via `documentCollaborativeUpdater`/`DocumentHelper.applyToState` with `withTrailingNode`, and schedule `RefreshDataTableTask` from `afterCommit` with non-fatal scheduling
- [X] T076 [US5] Support `source = sheets` (data-model.md `data_table.spreadsheetId`, `data_table.range`) in `server/commands/dataTableResultLoader.ts` and `server/commands/dataTableRefresher.ts` (key includes data-model.md `DataTableResult.sheetsUserId`; no Google call unless `isUsable`; status per `statusFor`), in `dataTables.preview` using the actor's integration, and add the `dataTables.authorize` schema and route in `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` (make T069 pass)
- [X] T077 [US5] Add the "From Google Sheets" tab to `app/editor/components/DataTable/InsertDataTableDialog.tsx` (sheet link parsed to `spreadsheetId`, range input, connect-Google prompt when not connected, preview) and the "Use my Google account", "Reconnect Google" and "Needs authorization" notices with an authorize action in `app/editor/components/DataTable/DataTableView.tsx`; add `authorize(documentId, tableId)` to `app/stores/DataTableResultsStore.ts`

**Checkpoint**: Sheets tables work and the author's account is bound to the authorized table only (quickstart.md scenario 5).

---

## Phase 8: User Story 6 - Tables on shared pages and in exports (Priority: P2)

**Goal**: Share visitors see cached rows and "Updated …" without controls or fetches; HTML/Markdown/PDF exports contain static tables; JSON and Markdown re-imports restore live tables.

**Independent Test**: Share a document with a data table publicly, open it signed out, and export it in each format (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T078 [P] [US6] Add share cases to `server/routes/api/dataTables/dataTables.test.ts`: `results` with `shareId` for a document outside the share is refused; a table id not in the document returns `not_found`; no fetch is scheduled from a share; no result gives `empty` ("Data not loaded yet"); a personalized connection gives `personalized_signin_required` with no rows; editor-only fields are absent
- [X] T079 [P] [US6] Add export cases to `server/models/helpers/DocumentHelper.test.ts`: HTML and Markdown exports replace each `data_table` with a static table of visible columns and labels (cells escaped as text) and an "Updated {date}" line; Markdown export precedes the table with the `datatable` fence and re-importing restores one `data_table` node with the snapshot table dropped (inside lists and blockquotes too); personalized and result-less tables produce "Personalized table not exported" / "Data not loaded yet"; exports never call `DataFetcher`

### Implementation for User Story 6

- [X] T080 [US6] Add the share path to `server/commands/dataTableResultLoader.ts` and `dataTables.results` in `server/routes/api/dataTables/dataTables.ts`: `loadPublicShare({ id: shareId, documentId, teamId })`, cached reads only, editor fields omitted, `personalized_signin_required` for connections with data-model.md `DataConnection.sendReaderIdentity` on (make T078 pass)
- [X] T081 [US6] Implement `DataTableHelper.materialize(doc, { teamId, purpose: "export" })` in `server/models/helpers/DataTableHelper.ts` (reads cached results only, builds ordinary `table` nodes, placeholder paragraphs for personalized and result-less tables) and call it from the HTML, Markdown and PDF export paths in `server/models/helpers/DocumentHelper.tsx`; leave `server/queues/tasks/ExportJSONTask.ts` content unchanged
- [X] T082 [US6] Add the Markdown-export fence-plus-snapshot serialization and a single linear token pass in `shared/editor/lib/dataTable.ts` (output array, no `splice`, no per-item scans) that merges a `datatable` fence immediately followed by a table into one node, and register it with the Markdown parser rules in `shared/editor/lib/markdown/rules.ts` (make T079 pass)
- [X] T083 [US6] Fetch results by `shareId` in `app/stores/DataTableResultsStore.ts` (`KeyedCoalescedFetch` keyed by share) and render the share variant in `app/editor/components/DataTable/DataTableView.tsx` (rows, "Updated …", "Data not loaded yet", "Sign in to view this table", "Source removed"; local sort/filter only; no menu)

**Checkpoint**: Shares and all export formats behave per contracts/editor-node.md (quickstart.md scenario 6).

---

## Phase 9: User Story 7 - Personalized rows with reader identity (Priority: P3)

**Goal**: Connections with "Send reader identity" send the viewer's email and id, and each reader sees and inspects only their own results.

**Independent Test**: Two members open the same document; each sees rows for their own identity and never the other's (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [X] T084 [P] [US7] Add identity cases to `server/utils/DataFetcher.test.ts`: `X-Outline-User-Email` and `X-Outline-User-Id` are sent same-origin only and are withheld on cross-origin hops and pages
- [X] T085 [P] [US7] Add personalized cases to `server/routes/api/dataTables/dataTables.test.ts`: readers A and B get separate results and separate source requests; B never receives A's rows; `inspect` by B returns only B's snapshot; the background task never refreshes personalized keys

### Implementation for User Story 7

- [X] T086 [US7] Add an optional reader identity to `server/utils/DataFetcher.ts` (headers per research.md R12, same-origin only, identity values masked in snapshots for anyone but that reader) (make T084 pass)
- [X] T087 [US7] Personalize loading in `server/commands/dataTableResultLoader.ts`, `server/commands/dataTableRefresher.ts` and the `dataTables.refresh`/`dataTables.inspect` routes in `server/routes/api/dataTables/dataTables.ts`: when data-model.md `DataConnection.sendReaderIdentity` is on, include data-model.md `DataTableResult.readerId` in the key, store the reader-less base key in data-model.md `DataTableUsage.resultKey` with data-model.md `DataTableUsage.personalized` set, fetch only in that reader's own call, and inspect only the caller's key (make T085 pass)

**Checkpoint**: Personalized tables isolate results per reader (quickstart.md scenario 7).

---

## Phase 10: User Story 8 - Clean offboarding and connection removal (Priority: P3)

**Goal**: Suspended or removed members' Google accounts are never used again; admins reassign orphaned Sheets tables in bulk with a notification; deleted connections show "Source removed" with the last result for 30 days.

**Independent Test**: Suspend a member who authored a Sheets table and confirm no further requests use their Google account; delete a connection and confirm placeholders (quickstart.md scenario 8).

### Tests for User Story 8 ⚠️

- [X] T088 [P] [US8] Write `server/queues/processors/UserSuspendedProcessor.test.ts` and add cases to `server/queues/processors/UserDeletedProcessor.test.ts`: authorizations get `suspendedAt`, the `GoogleSheets` integration is destroyed, and a subsequent refresh makes no Google call while readers keep the last rows
- [X] T089 [P] [US8] Add `needsOwner` and `reassign` cases to `server/routes/api/dataTables/dataTables.test.ts`: admin-only; reassign to a member without Google returns `target_not_connected`; reassign replaces authorizations, sets `authorId` in collaborative state (reload and decode), resumes refresh and notifies the target once after commit
- [X] T090 [P] [US8] Write `server/queues/tasks/CleanupRemovedDataConnectionsTask.test.ts`: results of connections deleted more than 30 days ago are removed; younger ones remain and are served as `source_removed`
- [X] T091 [P] [US8] Add a `beforeSend` test for the reassign email in `server/emails/templates/NotificationEmails.test.ts`: the mailer is not called for an unsubscribed or missing recipient

### Implementation for User Story 8

- [X] T092 [US8] Extend `server/queues/processors/UserSuspendedProcessor.ts` and `server/queues/processors/UserDeletedProcessor.ts` to set data-model.md `DataTableSheetAuthorization.suspendedAt` for the user's authorizations and destroy their `GoogleSheets` `Integration`/`IntegrationAuthentication`; also refuse Sheets fetches in `plugins/google/server/GoogleSheetsClient.ts` when the author is suspended or deleted (SC-008; make T088 pass)
- [X] T093 [P] [US8] Add `NotificationEventType.DataTablesReassigned` (data-model.md `NotificationEventType.DataTablesReassigned`) to `shared/types/notifications.ts` with its default setting, display text in `app/models/Notification.ts`, the option in `app/scenes/Settings/Notifications.tsx`, and email mapping in `server/queues/processors/EmailsProcessor.ts`
- [X] T094 [P] [US8] Create `server/emails/templates/DataTablesReassignedEmail.tsx` (reload the recipient and check the subscription in `beforeSend`, return false when unsubscribed or missing) and export it from `server/emails/templates/index.ts` (make T091 pass)
- [X] T095 [US8] Implement `server/commands/dataTableReassigner.ts`: verify the target is an active team member with a connected Google Sheets integration, then per document in a transaction with a row lock replace the authorizations and set each block's `authorId` via the collaborative updater (`withTrailingNode`, `DocumentHelper.applyToState`), and create the notification from `afterCommit`
- [X] T096 [US8] Add `needsOwner` (pagination) and `reassign` (`authorizationIds` 1–500, `userId`; `AuthenticationType.APP`) schemas and routes in `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` (make T089 pass)
- [X] T097 [US8] Create `server/queues/tasks/CleanupRemovedDataConnectionsTask.ts` (`CronTask`, daily) deleting `DataTableResult` rows whose connection `deletedAt` is older than 30 days (FR-006; make T090 pass)
- [X] T098 [US8] Add the admin-only "Needs a new owner" section with multi-select and a target member picker for bulk reassign to `app/scenes/Settings/DataConnections.tsx`

**Checkpoint**: Offboarding and connection removal behave per quickstart.md scenario 8.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, security sweep and cleanup.

- [X] T099 [P] Add a secret-leak sweep to `server/routes/api/dataConnections/dataConnections.test.ts` and `server/utils/DataFetcher.test.ts` that captures `Logger` calls, `Event` rows, presenter output and stored `snapshot` JSON for every `authType` and asserts none contains the test secret, the reader email or response body strings (SC-007, FR-045)
- [X] T100 [P] Add disabled-feature cases to `server/routes/api/dataTables/dataTables.test.ts`: with `DATA_TABLES_ENABLED=false` or `TeamPreference.DataTables` off, every route except `results` returns 400, `results` serves cached rows with status `disabled` or the cached result, and no fetch is scheduled
- [X] T101 Run `yarn test` on every file listed in quickstart.md "Automated checks", then `yarn tsc`, `yarn lint` and `yarn format`, and fix all failures
- [ ] T102 Run the manual scenarios 1–9 in `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill, including the observability log search, and record any defects as follow-up tasks in `specs/001-live-data-tables/tasks.md`
  - Blocked 2026-12-12: the `verify-outline` launcher could not run in this environment (`rsync` is not installed, no Playwright Chromium build is cached, and there are no root rights to install either). No manual scenarios were driven, so no defects are recorded. Rerun on a machine with the skill's requirements.
- [ ] T103 Measure page load for a document with a cached data table against an ordinary table (SC-002) using the `verify-outline` instance, and fix any regression in `app/stores/DataTableResultsStore.ts` or `app/editor/components/DataTable/DataTableView.tsx` (for example extra re-renders)
  - Blocked 2026-12-12 for the same reason as T102, so nothing was measured. In code, each table view reads only its own `DataTableResultsStore` entry through `useComputed`, result requests for one document are batched into one `dataTables.results` call, and the view renders at most 200 rows until "Show more rows".

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup (T001 types, T003 env, T004 preferences). Blocks all user stories.
- **User Stories (Phases 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on all desired user stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories. Delivers the connections API, results/refresh/preview routes, client stores, node view and insert dialog that later stories extend.
- **US2 (P1)**: Starts after US1's `dataTableRefresher` (T037), `RefreshDataTableTask` (T038) and `dataTableResultLoader` (T039) exist; adds caching, single-flight and the cron task.
- **US3 (P2)**: Needs US1 routes and UI (T041, T047, T048). Independent of US2, US4–US8.
- **US4 (P2)**: Needs US1 loader/refresher/preview and dialog (T037–T041, T048). Independent of US2, US3, US5–US8.
- **US5 (P2)**: Needs US1 loader/refresher/preview and dialog. Independent of US2–US4.
- **US6 (P2)**: Needs US1 loader and view (T039, T046). Its export work (T081–T082) only needs Foundational plus `DataTableResult`.
- **US7 (P3)**: Needs US1; T087's background exclusion integrates with US2's `RefreshDataTablesTask` (T056) when present.
- **US8 (P3)**: Needs US5 (Sheets authorization, integration and client) for offboarding/reassign; the connection-removal cleanup (T090, T097) only needs US1.

### Within Each User Story

- Tests first; they should fail before implementation.
- Models and helpers before commands, commands before routes, routes before client stores and UI.
- Tasks touching the same file (`server/routes/api/dataTables/dataTables.ts`, `server/routes/api/dataTables/dataTables.test.ts`, `server/commands/dataTableResultLoader.ts`, `InsertDataTableDialog.tsx`, `DataTableView.tsx`) run sequentially.

### Parallel Opportunities

- Setup: T002–T007 in parallel after T001.
- Foundational: T009–T012 in parallel after T008; T014–T017, T019, T020, T023, T025, T026, T029 in parallel.
- US1: T031/T032 tests together; T033, T034, T036, T040, T042, T043 in parallel.
- US3, US4, US5 and US6 can proceed in parallel after US1, by different developers, coordinating on the shared files above.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Write server/routes/api/dataConnections/dataConnections.test.ts"
Task: "Write server/routes/api/dataTables/dataTables.test.ts (US1 cases)"

# Independent building blocks together:
Task: "Create server/presenters/dataConnection.ts"
Task: "Create server/routes/api/dataConnections/schema.ts"
Task: "Create server/presenters/dataTableResult.ts"
Task: "Create server/routes/api/dataTables/schema.ts"
Task: "Create app/models/DataConnection.ts and app/stores/DataConnectionsStore.ts"
Task: "Create app/stores/DataTableResultsStore.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Write server/models/DataTableSheetAuthorization.test.ts"
Task: "Add IntegrationService.GoogleSheets in shared/types/integrations.ts"
Task: "Create plugins/google/client/GoogleSheetsSettings.tsx"
```

## Parallel Example: User Story 8

```bash
Task: "Write UserSuspendedProcessor/UserDeletedProcessor tests"
Task: "Write CleanupRemovedDataConnectionsTask.test.ts"
Task: "Add NotificationEventType.DataTablesReassigned"
Task: "Create server/emails/templates/DataTablesReassignedEmail.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (critical; blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: quickstart.md scenario 1.
5. Demo to design partners behind `TeamPreference.DataTables`.

### Incremental Delivery (plan.md milestones)

1. **M1**: Setup + Foundational + US1 + US2 (both P1; US2 is a launch blocker for design partners).
2. **M2**: US3 (inspector), US4 (link tables), US6 (shares and exports).
3. **M3**: US5 (Google Sheets).
4. **M4**: US7 (reader identity) and US8 (offboarding and removal), then Polish.

Each increment is validated by its quickstart.md scenario before the next starts.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. One developer takes US1 then US2; once US1's routes land, others take US3, US4, US5 and US6 in parallel.
3. US7 and US8 follow; US8 starts after US5.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps each task to its user story for traceability.
- Follow `AGENTS.md`: no `any`, JSDoc on exports, named exports, `t()` for UI strings without manual translation entries, no new Markdown files outside `specs/`.
- Commit after each task or logical group; stop at any checkpoint to validate a story independently.
