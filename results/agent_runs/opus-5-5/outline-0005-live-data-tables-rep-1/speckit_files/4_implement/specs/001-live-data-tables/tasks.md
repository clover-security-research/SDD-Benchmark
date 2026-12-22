---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec gives an independent test for every user story, `quickstart.md` lists the collocated test files to run, and `AGENTS.md` requires collocated unit tests for utilities and business logic. Decision recorded here because nobody was available to confirm: tests are written in the same story phase as the code they cover, before that code, and must fail before implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names exact file paths

## Path Conventions

Outline monorepo (see plan.md "Project Structure"): `shared/` (schema, shared validation), `server/` (models, routes, commands, tasks, processors, fetch utilities), `app/` (settings, stores, editor UI), `plugins/google-sheets/` (Google Sheets plugin). Tests are collocated `*.test.ts` files; no new test directories. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

Field constraints are cited as `data-model.md` `Entity.field` (for the block: `data_table.attr`, data-model.md §2). The data model is the canonical source; tasks only state constraints that add to or narrow it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, preferences, environment flag and shared validation used by every story

- [X] T001 [P] Add `TeamPreference.DataTables` and `TeamPreference.DataTablesReachInternal` to `shared/types/team.ts` and their defaults to `TeamPreferenceDefaults` in `shared/constants.ts`, per data-model.md §7 `TeamPreference.DataTables` and `TeamPreference.DataTablesReachInternal` (leave `DataTablesReachInternal` unset in defaults so the server getter can apply `!env.isCloudHosted`)
- [X] T002 [P] Add `IntegrationService.GoogleSheets = "google-sheets"` to `shared/types/integrations.ts` per data-model.md §6 (Google connection)
- [X] T003 [P] Add `DATA_TABLES_ENABLED` (boolean, default `true`) to `server/env.ts` and expose it in `server/presenters/env.ts` (and the client env type it feeds), per data-model.md §7 `env.DATA_TABLES_ENABLED`
- [X] T004 [P] Create `shared/utils/dataTables.ts` exporting the `RefreshInterval` values with their durations in milliseconds (`manual` → `null`), the `DataTableSourceType` and `DataTableStatus` unions from contracts/api.md, and `resolveConnectionPath(baseUrl, path)` implementing research R13; values follow data-model.md `data_table.refreshInterval` and `data_table.sourceType`
- [X] T005 [P] Write `shared/utils/dataTables.test.ts` covering `resolveConnectionPath` rejections from spec edge case "Path tries to leave the connection's host" and quickstart S4.3 (`https://evil.example/x`, `//evil.example`, `user@evil.example/x`, `..%2f..%2fadmin`, `\\evil`, control characters), accepted paths with query strings, and the trailing-slash base-path boundary
- [X] T006 Add `DataTableValidation` and `DataConnectionValidation` constants to `shared/validations.ts` for data-model.md `data_table.columns`, `data_table.path`, `data_table.url`, `data_table.range`, `data_table.rowsPath`, `DataConnection.name`, `DataConnection.baseUrl` and `DataConnection.authName` (header-name token pattern and rejected header names)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema, models, the `data_table` node, and the fetch/parse/redact/key/rate-limit pipeline that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

> Write these first and make sure they fail before implementing T014–T027.

- [X] T007 [P] Write `shared/editor/nodes/DataTable.test.ts`: schema defaults, `parseDOM` falling back to defaults on invalid attributes, `toDOM` never containing rows and using `sanitizeUrl()` for any `href`, `toPlainText` returning column labels only, id repair (missing id assigned, later duplicate replaced), and Markdown parse → serialize → parse structural equality at top level, inside bullet/ordered lists, inside blockquotes and after empty paragraphs; invalid JSON in a `data-table` fence stays a code fence (contracts/data-table-node.md)
- [X] T008 [P] Write `server/utils/requestFilteringAgent/index.test.ts` (extend if present) asserting the new `alwaysDenyRanges: ["linkLocal", "unspecified"]` option refuses `169.254.169.254` and `0.0.0.0` even when `allowPrivateIPAddress` is true and the address is in `allowIPAddressList`
- [X] T009 [P] Write `server/utils/dataTables/DataTableUrl.test.ts` for the server-side authority wrapper of `resolveConnectionPath` (FR-018), including percent-encoded escape sequences and differing port/scheme after resolution
- [X] T010 [P] Write `server/utils/dataTables/DataTableParser.test.ts`: JSON root array, `rowsPath` `items` and `data.rows`, missing `rowsPath` → parse error, array-candidate discovery (breadth-first, depth ≤ 4), one-level object flattening, CSV first-row headers, HTML body → "Expected JSON or CSV but received HTML", and cut to 5,000 rows with `truncated: true` (FR-021)
- [X] T011 [P] Write `server/utils/dataTables/DataTableRedactor.test.ts`: for every `authType` in contracts/outbound-requests.md and for the Google token, the literal secret, its URL-encoded form and the base64 basic-auth form never appear in the display request, snapshot headers/URL, `bodyExcerpt`, `curl` or error messages; `set-cookie` values are redacted; body excerpt capped at 64 KB (FR-002, FR-034)
- [X] T012 [P] Write `server/utils/dataTables/DataTableFetcher.test.ts` using `msw` or a local HTTP server: 15 s timeout per request, 10 MB limit enforced while streaming (reader stops, partial body kept for the inspector), manual redirects capped at 5, pagination via `Link` header / `next` / `links.next` capped at 20 pages and 5,000 rows, same-origin-only hops with credentials (cross-origin hop not followed, notice `crossOriginRedirect` / `crossOriginNextLink`, other origin receives no `Authorization`), and the network policy table in contracts/outbound-requests.md
- [X] T013 [P] Write `server/models/DataConnection.test.ts`: `isAvailableFor` for all-collections, listed collection, unlisted collection, other team, soft-deleted, and documents with `collectionId === null`; `secret`/`username` stored encrypted; `buildCredentials` returns sent and redacted forms for each `authType`

### Implementation for Foundational

- [X] T014 Create migration `server/migrations/<timestamp>-create-data-tables.js` (via `yarn sequelize migration:create --name=create-data-tables`) creating `data_connections`, `data_table_results`, `data_table_usages` and `data_table_sheet_grants` with every column, enum, FK and index in data-model.md §1, §3, §4 and §5, including the partial unique index for `DataConnection.name`, unique `DataTableResult.key`, unique `(documentId, tableId)` for `DataTableUsage` and `DataTableSheetGrant`, and `DataTableUsage.documentId` `ON DELETE CASCADE`; include a working `down`
- [X] T015 [P] Create `server/models/DataConnection.ts` (`ParanoidModel`) with fields and validation per data-model.md `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.collectionIds` (`@Encrypted` + `@SkipChangeset` on `secret` and `username`; `collectionIds` always reassigned, never mutated), and methods `isAvailableFor`, `static findAvailable`, `buildCredentials` (data-model.md §1 Methods)
- [X] T016 [P] Create `server/models/DataTableResult.ts` (`IdModel`) per data-model.md `DataTableResult.teamId`, `DataTableResult.key`, `DataTableResult.readerId`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.notices`, `DataTableResult.status`, `DataTableResult.error`, `DataTableResult.fetchedAt`, `DataTableResult.attemptedAt`, `DataTableResult.expiresAt`, `DataTableResult.snapshot`, `DataTableResult.bytes`, `DataTableResult.durationMs`; export the `DataTableSnapshot` type from contracts/api.md
- [X] T017 [P] Create `server/models/DataTableUsage.ts` (`IdModel`) per data-model.md `DataTableUsage.teamId`, `DataTableUsage.documentId`, `DataTableUsage.tableId`, `DataTableUsage.resultKey`, `DataTableUsage.sourceType`, `DataTableUsage.connectionId`, `DataTableUsage.authorId`, `DataTableUsage.readerIdentity`, `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt`
- [X] T018 Register `DataConnection`, `DataTableResult` and `DataTableUsage` in `server/models/index.ts` and add `dataConnection` / `dataTableResult` / `dataTableUsage` builders to `server/test/factories.ts` (depends on T015–T017)
- [X] T019 [P] Create `shared/editor/nodes/DataTable.ts` implementing the schema, `parseDOM`, `toDOM` (with `sanitizeUrl()`), `toPlainText` and Markdown serializer/parser in contracts/data-table-node.md, with attributes per data-model.md `data_table.id`, `data_table.sourceType`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.rowsPath`, `data_table.columns`, `data_table.refreshInterval`, `data_table.authorId` validated with `DataTableValidation`; the serializer writes the leading blank line separately from the fence opener
- [X] T020 [P] Create `shared/editor/plugins/DataTableIdsPlugin.ts` as a `RepairPlugin` that assigns a UUID to `data_table` nodes without `data_table.id` and gives later duplicates a new id (FR-011)
- [X] T021 [P] Create `shared/editor/commands/dataTable.ts` with `createDataTable(attrs)` and `updateDataTable(pos, attrs)` that accept `view` and pass it to chained steps (contracts/data-table-node.md "Editor commands")
- [X] T022 Add `DataTable` to `richExtensions` in `shared/editor/nodes/index.ts`, wire `DataTableIdsPlugin` into the node's plugins, and extend `ProsemirrorHelper.assignMissingIds` in `server/models/helpers/ProsemirrorHelper.tsx` to assign ids to `data_table` nodes in API-created content (depends on T019, T020)
- [X] T023 [P] Add `alwaysDenyRanges` to `RequestFilteringAgentOptions` in `server/utils/requestFilteringAgent/index.ts`, checked before the allowlist, and pass it through in `server/utils/fetch.ts` without changing behavior for existing callers (FR-024, research R12)
- [X] T024 [P] Create `server/utils/dataTables/DataTableUrl.ts` (server authority over `resolveConnectionPath`, plus link URL validation for data-model.md `data_table.url`) and `server/utils/dataTables/DataTableResultKey.ts` computing `sha256(canonicalJSON(...))` per research R7 with normalized `finalUrl` (sorted query, no fragment); output matches data-model.md `DataTableResult.key`
- [X] T025 [P] Create `server/utils/dataTables/DataTableParser.ts` (JSON with `data_table.rowsPath`, array candidates, CSV via `@fast-csv/parse` streamed, 5,000-row cut setting `DataTableResult.truncated`) per research R14
- [X] T026 [P] Create `server/utils/dataTables/DataTableRedactor.ts` building the display request, snapshot (shape per data-model.md `DataTableResult.snapshot`), `curl` string and scrubbed error/body text from a request description with sent and redacted credentials (research R15)
- [X] T027 Create `server/utils/dataTables/DataTableFetcher.ts` on `server/utils/fetch.ts` with `redirect: "manual"`, per-hop origin/network checks, 15 s per-request timeout, streaming 10 MB byte counter, 20-page / 5,000-row pagination, `Accept` and `User-Agent` per contracts/outbound-requests.md, returning raw pages plus a redacted snapshot built by `DataTableRedactor` (depends on T023, T025, T026)
- [X] T028 [P] Create `server/utils/dataTables/DataTableRateLimiter.ts`: `RateLimiterRedis` on `Redis.ephemeralClient`, key prefix `dataTables`, 20 points per 60 s per user id, throwing `RateLimitExceededError` (FR-046, research R16)
- [X] T029 [P] Define the `DataSource` interface (`resolve(block, context)` → request description with credentials and network policy) in `server/utils/dataTables/sources/types.ts` and add `Hook.DataSource` to `server/utils/PluginManager.ts` so plugins can register sources (research R1)
- [X] T030 [P] Create `server/models/helpers/DataTableHelper.ts` with `findBlocks(data)`, `findBlock(data, tableId)` and `isEnabled(team)` (checks `env.DATA_TABLES_ENABLED` and `TeamPreference.DataTables`, data-model.md §7), plus a `Team` getter for the effective `TeamPreference.DataTablesReachInternal` (unset → `!env.isCloudHosted`) in `server/models/Team.ts`
- [X] T031 [P] Add `data_connections.create`, `data_connections.update` and `data_connections.delete` event names to `server/types.ts` (data-model.md §8)

**Checkpoint**: Schema migrated, `data_table` node round-trips, and the fetch pipeline passes T007–T013.

---

## Phase 3: User Story 1 - Admin connects a source and an editor adds a live table from it (Priority: P1) 🎯 MVP

**Goal**: Admins manage connections in Settings → Data; editors insert a connection table with preview, column choice and interval; every reader sees projected rows.

**Independent Test**: Create a connection to a test JSON endpoint, insert a table in a document, open it as viewer and guest and confirm rows match the source (quickstart S1).

### Tests for User Story 1 ⚠️

- [X] T032 [P] [US1] Write `server/routes/api/dataConnections/dataConnections.test.ts`: admin create/info/update/delete/test; non-admin member can `list` but gets 403 on `info`/`update`/`delete`/`test`; guests cannot list; `secret`/`username` never in any response (`hasSecret`/`hasUsername` only); omitted `secret` on update keeps it; `collectionIds` of another team rejected; availability names only readable collections and counts others (FR-004); `list` with `documentId` returns only connections available for that document (FR-006); events written without secret values (FR-009)
- [X] T033 [P] [US1] Write `server/routes/api/dataTables/dataTables.test.ts` (load + preview sections): preview requires document `update`, returns ≤ 50 rows, columns, `arrayCandidates`, rejects escaping paths with "This path leaves the connection's address", refuses unavailable or other-team connections; load requires `read`, reads config from persisted content, returns `pending` for an unknown table id, `notAvailable` with rows hidden for a connection restricted away from the document's collection (no source request), `notLoaded` plus a scheduled refresh when no result exists, rows projected to the block's columns for viewer and guest, `lastError`/`notices` only for editors, and `disabled` when the feature is off

### Implementation for User Story 1

- [X] T034 [P] [US1] Create `server/policies/dataConnection.ts` (`read` for non-guest team members; `update`, `delete`, `test`, `readSecretFields` for admins of the same team) and register it in `server/policies/index.ts` (research R21)
- [X] T035 [P] [US1] Create `server/presenters/dataConnection.ts` with `presentDataConnectionListItem` and `presentDataConnection` matching `DataConnectionListItem` and the `info` shape in contracts/api.md, never reading `DataConnection.secret` or `DataConnection.username`; export from `server/presenters/index.ts`
- [X] T036 [US1] Create `server/routes/api/dataConnections/schema.ts` with Zod schemas for `list`, `info`, `create`, `update`, `delete`, `test` using `DataConnectionValidation`, enforcing data-model.md `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.collectionIds` (route adds: `authType` change to one requiring a secret without providing one is a validation error)
- [X] T037 [US1] Implement `server/routes/api/dataConnections/dataConnections.ts` and `index.ts` (thin routes, transactions, `Event.createFromContext` with changed field names only, `test` consuming `DataTableRateLimiter` and calling `DataTableFetcher`), and mount the router in `server/routes/api/index.ts` (depends on T034–T036)
- [X] T038 [P] [US1] Create `server/utils/dataTables/sources/ConnectionSource.ts`: checks `DataConnection.isAvailableFor(document)` (FR-007), builds credentials from `buildCredentials`, resolves `data_table.path` with `DataTableUrl`, sets network policy `allowPrivateIPAddress` = team effective `TeamPreference.DataTablesReachInternal` with the instance allowlist honored and `alwaysDenyRanges` always set (contracts/outbound-requests.md "Network policy")
- [X] T039 [US1] Create `server/commands/dataTableRefresher.ts`: acquire `MutexLock.tryUsing("dataTables:refresh:" + key)`, re-read the result, fetch via the source + `DataTableFetcher`, parse, and write `DataTableResult` per data-model.md §4 Rules (failed attempt keeps `DataTableResult.rows`, `DataTableResult.columns`, `DataTableResult.fetchedAt`; success replaces them; `rows`/`snapshot` always reassigned); log one `Logger.info("dataTables", "fetch", …)` with only the FR-049 fields (depends on T038)
- [X] T040 [P] [US1] Create `server/queues/tasks/RefreshDataTableResultTask.ts` that refreshes one result key for a given `documentId` + `tableId` through `dataTableRefresher`
- [X] T041 [US1] Create `server/commands/dataTableLoader.ts`: load the document, find each block in `Document.content`, apply `DataTableHelper.isEnabled`, resolve the connection (other-team id → `sourceRemoved`; unavailable → `notAvailable` with rows hidden), compute the key, read the stored `DataTableResult`, project rows to `data_table.columns` (marking `missing` columns), and schedule `RefreshDataTableResultTask` when no result exists (depends on T039, T040)
- [X] T042 [P] [US1] Create `server/presenters/dataTable.ts` with `presentDataTableView` (contracts/api.md `DataTableView`, `lastError`/`notices` only when `canUpdate`) and `presentDataTablePreview`
- [X] T043 [US1] Create `server/routes/api/dataTables/schema.ts` (`load` signed-in form with 1–50 `tableIds`, `preview`) validating block-derived inputs with `DataTableValidation` for data-model.md `data_table.sourceType`, `data_table.connectionId`, `data_table.path`, `data_table.rowsPath`, and implement `dataTables.load` and `dataTables.preview` (rate-limited, live fetch, ≤ 50 rows, availability checked) in `server/routes/api/dataTables/dataTables.ts` and `index.ts`; mount in `server/routes/api/index.ts` (depends on T041, T042)
- [X] T044 [P] [US1] Accept `preferences.dataTables` and `preferences.dataTablesReachInternal` (admins only) in `server/routes/api/teams/schema.ts` and return the effective `TeamPreference.DataTablesReachInternal` value from `server/presenters/team.ts`
- [X] T045 [P] [US1] Create client model `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts` (list, info, create, update, delete, test, available-for-document), and register it in `app/stores/RootStore.ts`
- [X] T046 [P] [US1] Create `app/stores/DataTableResultsStore.ts` keyed by `documentId:tableId` using `observable.map` and `KeyedCoalescedFetch` from `app/models/base/CoalescedFetch.ts`, batching loads per document (≤ 50 ids) and retrying `pending` with backoff; register in `app/stores/RootStore.ts`
- [X] T047 [US1] Create `app/scenes/Settings/components/DataConnectionForm.tsx` (name, base address, sign-in method with conditional header/parameter name, username and secret field showing only "secret is set" with replace, **Send reader identity** checkbox, **Available in** collection picker, **Test** showing status and timing) (depends on T045)
- [X] T048 [US1] Create `app/scenes/Settings/Data.tsx` (connection list with name, sign-in type, creator, availability; admin-only open/edit/delete; admin-only **Reach internal services** toggle bound to `TeamPreference.DataTablesReachInternal`) and register Settings → Data in `app/hooks/useSettingsConfig.ts`, visible when `DataTableHelper`-equivalent client checks (`env.DATA_TABLES_ENABLED` and `TeamPreference.DataTables`) pass (depends on T047)
- [X] T049 [P] [US1] Add the admin-only **Live data tables** beta toggle for `TeamPreference.DataTables` to `app/scenes/Settings/Preferences.tsx`
- [X] T050 [US1] Create `app/editor/components/DataTable/DataTableView.tsx`: renders rows with existing table styles from `shared/editor/styles`, client-only sort and filter (FR-015), CSV download of visible columns shown only with document `download` permission (FR-016), "Updated N minutes ago" label, and status states (`notLoaded` "Data not loaded yet", `pending`, `notAvailable` "This connection is not available in this collection", `sourceRemoved`, `disabled` "Live data tables are disabled", `needsAuthor`, `reconnectGoogle`, `signedInOnly`) (depends on T046)
- [X] T051 [US1] Create `app/editor/components/DataTable/InsertDataTableDialog.tsx` with the **From a connection** flow: connection picker from `DataConnectionsStore` available-for-document, path input with instant `resolveConnectionPath` feedback, preview of up to 50 rows, `rowsPath` picker from `arrayCandidates`, column pick/rename (data-model.md `data_table.columns`), interval select (data-model.md `data_table.refreshInterval`, default `1h`), and insert via `createDataTable`; leave tab slots for link and Sheets (depends on T045, T050)
- [X] T052 [US1] Create `app/editor/extensions/DataTable.tsx` providing the node view (renders `DataTableView` through `DataTableResultsStore`, editors only see editing affordances) and register it in `app/editor/extensions/index.ts` (depends on T050, T051)
- [X] T053 [US1] Add the "Data table" block-menu item (`/data`, keywords `data`, `table`, `live`, `csv`, `json`, `sheets`) opening `InsertDataTableDialog`, shown only to editors when the feature is enabled, in `app/editor/menus/block.tsx` (depends on T051)

**Checkpoint**: US1 works end to end (quickstart S1) — MVP.

---

## Phase 4: User Story 2 - Tables stay fresh without overloading sources (Priority: P1)

**Goal**: Shared results refresh on the shortest interval of their tables, on read in the background, by a five-minute cron, or on demand; one source request per interval.

**Independent Test**: Same table on 30 documents opened by many readers within the interval → one source request; past the interval → one more (quickstart S2).

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Write `server/commands/dataTableRefresher.test.ts` (`// @vitest-isolate true`, real `MutexLock` instead of `server/utils/__mocks__/MutexLock.ts`): 20 concurrent refreshes of one key → one source request (FR-031); expiry = `fetchedAt` + shortest interval among live usages, `null` when all manual (FR-028); failed refresh keeps last good rows and age (FR-032); 6,000 rows stored as 5,000 with `truncated` (FR-021); skip fetch when another worker refreshed within the interval unless forced
- [X] T055 [P] [US2] Write `server/queues/tasks/RefreshDataTablesTask.test.ts`: schedules one `RefreshDataTableResultTask` per expired key with usages viewed in the last 7 days; skips manual-only, reader-identity, deleted and archived documents (FR-030)
- [X] T056 [P] [US2] Extend `server/routes/api/dataTables/dataTables.test.ts` with: fresh result → no source request (US2-1); expired result on signed-in load → stored rows returned immediately with `refreshing: true` and a refresh scheduled (FR-029); `dataTables.refresh` requires `update`, forces a fetch, returns `DataTableView`; 21st preview/refresh in a minute → 429 (FR-046)

### Implementation for User Story 2

- [X] T057 [US2] In `server/commands/dataTableLoader.ts`, upsert `DataTableUsage` from the persisted block on signed-in loads (throttled once per minute per table with a `Redis.ephemeralClient` key) per data-model.md `DataTableUsage.resultKey`, `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt`, `DataTableUsage.connectionId`, and schedule `RefreshDataTableResultTask` when `DataTableResult.expiresAt` has passed, returning `refreshing: true`
- [X] T058 [US2] In `server/commands/dataTableRefresher.ts`, compute `DataTableResult.expiresAt` from the shortest non-manual `DataTableUsage.refreshInterval` among usages whose document is not deleted (research R8), support a `force` option for **Refresh now**, and return the stored result with `refreshing: true` when the lock is held elsewhere
- [X] T059 [US2] Implement `dataTables.refresh` in `server/routes/api/dataTables/dataTables.ts` and `schema.ts` (document `update`, `DataTableRateLimiter`, waits up to 20 s then returns `refreshing: true`)
- [X] T060 [P] [US2] Add `TaskInterval.FiveMinutes` to `server/queues/tasks/base/CronTask.ts`, schedule it every 5 minutes in `server/services/cron.ts`, and accept the `fiveMinutes` period in `server/routes/api/cron/cron.ts`
- [X] T061 [US2] Create `server/queues/tasks/RefreshDataTablesTask.ts` (cron, `TaskInterval.FiveMinutes`) selecting expired results with usages where `DataTableUsage.lastViewedAt` is within 7 days, `DataTableUsage.refreshInterval` is not `manual` and `DataTableUsage.readerIdentity` is false, joined to live documents, partitioned with `getPartitionWhereClause`, scheduling one `RefreshDataTableResultTask` per key (depends on T060)
- [X] T062 [US2] Add background re-polling to `app/stores/DataTableResultsStore.ts` (2 s, 4 s, 8 s … capped at 30 s, stop after 2 minutes, until `fetchedAt` changes) and a `refresh(documentId, tableId)` action calling `dataTables.refresh`, showing "Try again in a moment" on 429
- [X] T063 [P] [US2] Create `app/editor/components/DataTable/DataTableMenu.tsx` with **Refresh now** (editors only) and wire it into the node view in `app/editor/extensions/DataTable.tsx`
- [X] T064 [US2] In `app/editor/components/DataTable/DataTableView.tsx`, show editors the "latest refresh failed" indicator from `lastError`, the "rows were cut" notice when `truncated`, the missing-column notice, and a refreshing indicator while `refreshing` (FR-017, FR-021)

**Checkpoint**: US1 + US2 deliver M1 core freshness (quickstart S2).

---

## Phase 5: User Story 3 - Editor debugs a table with the inspector (Priority: P2)

**Goal**: Editors see the redacted request/response snapshot and can copy a redacted cURL command, from the table menu and from the insert preview.

**Independent Test**: Wrong path → inspector shows 404 and body; fix and refresh → rows; no secret anywhere (quickstart S3).

### Tests for User Story 3 ⚠️

- [X] T065 [P] [US3] Extend `server/routes/api/dataTables/dataTables.test.ts` with `dataTables.inspect`: 403 for readers who cannot update; editor receives method, full URL, headers, status, timing, response headers, ≤ 64 KB body excerpt and parse result/error; for each `authType`, the literal secret (raw, URL-encoded, base64 basic) appears in neither the response nor the stored `DataTableResult.snapshot` nor captured logs (FR-033, FR-034, SC-008)

### Implementation for User Story 3

- [X] T066 [US3] Implement `dataTables.inspect` in `server/routes/api/dataTables/dataTables.ts` and `schema.ts` (document `update`; reads block from persisted content; returns `DataTableResult.snapshot`, `DataTableResult.status`, `DataTableResult.attemptedAt`)
- [X] T067 [P] [US3] Create `app/editor/components/DataTable/DataTableInspector.tsx` showing request, pages (status, timing, headers, body excerpt), parse result, and **Copy as cURL** from the snapshot's `curl` field, with accessible tab/section semantics
- [X] T068 [US3] Add **Inspect** (editors only) to `app/editor/components/DataTable/DataTableMenu.tsx` and an **Inspect** action on the preview in `app/editor/components/DataTable/InsertDataTableDialog.tsx` using the preview's `snapshot` (US3-3) (depends on T067)

**Checkpoint**: Inspector usable from table and preview (quickstart S3).

---

## Phase 6: User Story 4 - Quick table from a public link (Priority: P2)

**Goal**: Editors insert a table from a public CSV/JSON link with no admin; internal addresses are always refused.

**Independent Test**: Public CSV link renders and refreshes; private-address link (directly or via redirect) is refused (quickstart S4).

### Tests for User Story 4 ⚠️

- [X] T069 [P] [US4] Write `server/utils/dataTables/sources/LinkSource.test.ts`: public link accepted; `127.0.0.1`, `10.0.0.5`, `169.254.169.254`, a hostname resolving to a private address, and a public URL redirecting or paginating to a private address are refused with the public-addresses message even when **Reach internal services** is on and the instance allowlist contains the address (FR-022, research R12)
- [X] T070 [P] [US4] Extend `server/routes/api/dataTables/dataTables.test.ts` with link preview and load: preview of a public CSV, 400 "Quick links can only reach public addresses. Ask an admin to add a connection for internal services." for private targets

### Implementation for User Story 4

- [X] T071 [US4] Create `server/utils/dataTables/sources/LinkSource.ts` validating data-model.md `data_table.url` and setting network policy `allowPrivateIPAddress: false`, `allowIPAddressList: []`, `alwaysDenyRanges`, re-checked for every hop by `DataTableFetcher`
- [X] T072 [US4] Route `sourceType: "link"` through `LinkSource` in `server/commands/dataTableLoader.ts`, `server/commands/dataTableRefresher.ts` and `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts`, mapping the refusal to the 400 message in contracts/api.md (depends on T071)
- [X] T073 [US4] Add the **From a link** tab to `app/editor/components/DataTable/InsertDataTableDialog.tsx` (URL input, preview, columns, interval, insert)

**Checkpoint**: Quick links work and cannot reach internal addresses (quickstart S4).

---

## Phase 7: User Story 5 - Company-wide table from a restricted Google Sheet (Priority: P2)

**Goal**: Members link Google read-only; Sheets tables read with a system-recorded authorship grant.

**Independent Test**: Insert a Sheets table as a member with access; a viewer sees rows; column change keeps the author; range change moves authorship; crafted `authorId` yields `needsAuthor` (quickstart S5).

### Tests for User Story 5 ⚠️

- [X] T074 [P] [US5] Write `server/models/DataTableSheetGrant.test.ts` for `isValidFor` covering every clause of the data-model.md §3 validity rule and each state transition
- [X] T075 [P] [US5] Write `plugins/google-sheets/server/api/googlesheets.test.ts`: `connect` redirects with `spreadsheets.readonly`, offline access and signed `state`; `callback` rejects bad state and stores `Integration` (`LinkedAccount`, `google-sheets`, `settings.googleSubject`) and `IntegrationAuthentication`
- [X] T076 [P] [US5] Write `plugins/google-sheets/server/GoogleSheetsSource.test.ts`: request to `sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` with redacted Bearer token in the snapshot; no call when the grant is missing/mismatched, the author is suspended/deleted, or the integration is gone; first row is headers; 5,000-row limit
- [X] T077 [P] [US5] Extend `server/routes/api/dataTables/dataTables.test.ts` with `dataTables.authorize` (requires `update` and a Google link; 400 `google_not_connected` without change; upserts grant to requester) and Sheets load states (`needsAuthor` for crafted `authorId`, `reconnectGoogle` for the author whose link is invalid, last result still shown to readers)

### Implementation for User Story 5

- [X] T078 [P] [US5] Create `server/models/DataTableSheetGrant.ts` (`IdModel`) per data-model.md `DataTableSheetGrant.teamId`, `DataTableSheetGrant.documentId`, `DataTableSheetGrant.tableId`, `DataTableSheetGrant.userId`, `DataTableSheetGrant.grantedById`, `DataTableSheetGrant.spreadsheetId`, `DataTableSheetGrant.range`, `DataTableSheetGrant.pausedAt`, `DataTableSheetGrant.revokedAt` with `isValidFor(block, user)`; register in `server/models/index.ts` and add a factory in `server/test/factories.ts`
- [X] T079 [P] [US5] Create `plugins/google-sheets/plugin.json`, `plugins/google-sheets/server/env.ts` (reusing `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`) and `plugins/google-sheets/server/index.ts` registering `Hook.API`, `Hook.DataSource` and integration settings, modeled on `plugins/figma`
- [X] T080 [US5] Implement `plugins/google-sheets/server/api/googlesheets.ts` and `schema.ts` (`googlesheets.connect`, `googlesheets.callback`) per contracts/api.md and research R23 (depends on T079)
- [X] T081 [US5] Implement `plugins/google-sheets/server/GoogleSheetsSource.ts` implementing `DataSource`: requires a grant valid via `DataTableSheetGrant.isValidFor`, re-checks author `suspendedAt`/`deletedAt` before every read, refreshes tokens with `IntegrationAuthentication.refreshTokenIfNeeded`, uses the public-only network policy and the `<redacted: Google access token>` placeholder, and contributes `googleSubject` to the result key (depends on T078, T079)
- [X] T082 [US5] Route `sourceType: "sheets"` through the registered `Hook.DataSource` in `server/commands/dataTableLoader.ts`, `server/commands/dataTableRefresher.ts` and `dataTables.preview` (preview uses the requester's own Google access; `google_not_connected` code), returning `needsAuthor` / `reconnectGoogle`, and record data-model.md `DataTableUsage.authorId` on usage upsert (depends on T081)
- [X] T083 [US5] Implement `dataTables.authorize` in `server/routes/api/dataTables/dataTables.ts` and `schema.ts`, upserting the grant (clearing `DataTableSheetGrant.pausedAt` and `DataTableSheetGrant.revokedAt`, `DataTableSheetGrant.grantedById` = requester) for data-model.md `data_table.spreadsheetId` and `data_table.range` (depends on T078)
- [X] T084 [P] [US5] Create `plugins/google-sheets/client/index.tsx`, `Icon.tsx` and `Settings.tsx` (Settings → Integrations → Google Sheets connect/disconnect; disconnect uses existing `integrations.delete`)
- [X] T085 [US5] Add the **From Google Sheets** tab to `app/editor/components/DataTable/InsertDataTableDialog.tsx` (prompt to connect Google when not linked; sheet link parsed to `data_table.spreadsheetId`; `data_table.range` input) calling `dataTables.authorize` before insert and setting `data_table.authorId` from the response in the same transaction
- [X] T086 [US5] In `app/editor/extensions/DataTable.tsx` and `app/editor/components/DataTable/DataTableMenu.tsx`, require `dataTables.authorize` before `updateDataTable` changes a Sheets table's `data_table.spreadsheetId` or `data_table.range` (prompt to connect Google and do not apply otherwise), keep the author for column/interval changes, and add **Use my Google account** and "Reconnect Google" actions (FR-038–FR-040)

**Checkpoint**: Sheets tables work with system-recorded grants (quickstart S5).

---

## Phase 8: User Story 6 - Per-reader rows with Send reader identity (Priority: P3)

**Goal**: Reader-identity connections send the viewer's email and id; results are per reader and never shared, exported or background-refreshed.

**Independent Test**: Two members open the same echo-endpoint table within one interval and each sees only their own rows and inspector details (quickstart S6).

### Tests for User Story 6 ⚠️

- [X] T087 [P] [US6] Extend `server/routes/api/dataTables/dataTables.test.ts`: two readers get distinct results and inspector snapshots within one interval (FR-027, FR-035); first load for a reader returns `notLoaded` with a refresh for that reader; identity headers sent only on same-origin hops; reader email/id absent from logs; `RefreshDataTablesTask` sends no request for reader-identity usages

### Implementation for User Story 6

- [X] T088 [US6] In `server/utils/dataTables/sources/ConnectionSource.ts`, add `X-Outline-User-Email` / `X-Outline-User-Id` for signed-in readers when `DataConnection.sendReaderIdentity` is on, never for background, share or export contexts
- [X] T089 [US6] In `server/utils/dataTables/DataTableResultKey.ts`, `server/commands/dataTableLoader.ts` and `server/commands/dataTableRefresher.ts`, include `readerId` in the key and set `DataTableResult.readerId` for reader-identity connections, store the base key with `DataTableUsage.readerIdentity` true, and only return results whose `DataTableResult.readerId` matches the requester (depends on T088)
- [X] T090 [US6] In `dataTables.inspect` in `server/routes/api/dataTables/dataTables.ts`, return only the requester's own snapshot for reader-identity tables
- [X] T091 [P] [US6] Ensure the **Send reader identity** option and its explanatory help text are shown in `app/scenes/Settings/components/DataConnectionForm.tsx`

**Checkpoint**: Per-reader rows are private (quickstart S6).

---

## Phase 9: User Story 7 - Tables on shared pages and in exports (Priority: P3)

**Goal**: Shares show stored rows and age with a minimal payload and no fetches; HTML/Markdown/PDF exports inline static tables; JSON keeps config.

**Independent Test**: Anonymous share shows rows and age, payload contains only `{ id }`; exports contain static tables; JSON re-import restores live tables (quickstart S7).

### Tests for User Story 7 ⚠️

- [X] T092 [P] [US7] Write `server/models/helpers/DataTableHelper.test.ts`: `stripForPublic` leaves only `data_table.id` in JSON and Markdown text; `inlineResults` emits a GFM table of projected columns followed by the config fence, or "Data not loaded yet" / "This table is only available to signed-in readers" / "Live data tables are disabled", and never calls a source
- [X] T093 [P] [US7] Extend `server/routes/api/dataTables/dataTables.test.ts` with share loads: visitor sees rows and `fetchedAt`, `notLoaded` with no source request and no scheduled refresh, 404 for a document outside the share (FR-042), `signedInOnly` for reader-identity tables; and `revisionId` loads that never refresh
- [X] T094 [P] [US7] Extend `server/queues/tasks/ExportMarkdownZipTask.test.ts` and `server/queues/tasks/ExportJSONTask.test.ts`: Markdown contains the static table and config fence with no source requests; JSON keeps the unchanged `data_table` node

### Implementation for User Story 7

- [X] T095 [US7] Add `stripForPublic(data)` and async `inlineResults(data, { teamId, documentId })` to `server/models/helpers/DataTableHelper.ts` (contracts/data-table-node.md "Exports" and "Public share form")
- [X] T096 [US7] Apply `DataTableHelper.stripForPublic` in `server/presenters/document.ts` when `isPublic` is true, before both `data` and `text` are produced (FR-043) (depends on T095)
- [X] T097 [US7] Extend `dataTables.load` schema and handler in `server/routes/api/dataTables/schema.ts` and `dataTables.ts` with the public form `{ shareId, documentId, tableIds }` using `loadPublicShare` from `server/commands/shareLoader.ts`, and add share and `revisionId` (reads `Revision.content`) modes to `server/commands/dataTableLoader.ts` that never schedule refreshes and return `signedInOnly` for reader-identity tables
- [X] T098 [US7] Apply `DataTableHelper.inlineResults` in `documents.export` in `server/routes/api/documents/documents.ts`, `server/queues/tasks/ExportHTMLZipTask.ts`, `server/queues/tasks/ExportMarkdownZipTask.ts`, `server/queues/tasks/ExportDocumentTreeTask.ts` and the PDF path through `DocumentHelper.toHTML` in `server/models/helpers/DocumentHelper.tsx`; leave `server/queues/tasks/ExportJSONTask.ts` unchanged (depends on T095)
- [X] T099 [US7] Pass `shareId` from the shared document scene to `DataTableResultsStore` in `app/stores/DataTableResultsStore.ts` and hide refresh, inspect and edit controls for share visitors in `app/editor/extensions/DataTable.tsx`

**Checkpoint**: Shares and exports are complete (quickstart S7).

---

## Phase 10: User Story 8 - Offboarding and removed connections (Priority: P3)

**Goal**: Suspended/removed/disconnected authors stop reads immediately; admins reassign tables in bulk; deleted connections show "Source removed" for 30 days.

**Independent Test**: Suspend a Sheets author → no further reads, last result shown, listed under **Needs a new owner**; reassign → refresh uses the new owner (quickstart S8).

### Tests for User Story 8 ⚠️

- [X] T100 [P] [US8] Write `server/queues/processors/DataTableGrantsProcessor.test.ts`: `users.suspend` sets `pausedAt`, `users.delete` and Google Sheets `integrations.delete` set `revokedAt`; a reactivated user is valid again only after `lastActiveAt > pausedAt` with a valid token
- [X] T101 [P] [US8] Extend `server/routes/api/dataTables/dataTables.test.ts` with `dataTables.needsOwner` (admin only; restricted documents shown as "Restricted document" without URL) and `dataTables.reassign` (admin only; target must be active with Google linked; grants and block `authorId` updated; reload and decode persisted Y.js state to verify `authorId` and the trailing paragraph); and a deleted connection returns `sourceRemoved` with last rows
- [X] T102 [P] [US8] Write `server/queues/tasks/CleanupDataTableResultsTask.test.ts`: removes results of connections deleted more than 30 days ago, results unused by any live usage for 30 days, and usages of permanently deleted documents; keeps everything newer

### Implementation for User Story 8

- [X] T103 [US8] Create `server/queues/processors/DataTableGrantsProcessor.ts` handling `users.suspend`, `users.delete` and `integrations.delete` (Google Sheets) by setting `DataTableSheetGrant.pausedAt` or `DataTableSheetGrant.revokedAt` in a transaction with `LOCK.NO_KEY_UPDATE` (`lock.of` the grant model)
- [X] T104 [US8] In `server/commands/dataTableLoader.ts`, return `sourceRemoved` with the last stored rows for soft-deleted connections within 30 days of `DataConnection.deletedAt` (FR-008)
- [X] T105 [US8] Implement `dataTables.needsOwner` and `dataTables.reassign` in `server/routes/api/dataTables/dataTables.ts` and `schema.ts`: needsOwner from `DataTableUsage.authorId` joined to invalid grants; reassign in one transaction upserting grants (`DataTableSheetGrant.grantedById` = admin) and updating each block's `data_table.authorId` via `DocumentHelper.applyToState` + `withTrailingNode` under a document row lock, scheduling refreshes from `afterCommit` non-fatally
- [X] T106 [P] [US8] Create `server/queues/tasks/CleanupDataTableResultsTask.ts` (daily `CronTask`) per research R11
- [X] T107 [US8] Add the **Needs a new owner** tab with bulk select and a member picker (members with Google linked) to `app/scenes/Settings/Data.tsx`, calling `dataTables.needsOwner` and `dataTables.reassign`

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story hardening and validation

- [X] T108 [P] Audit every new server module for FR-049 log fields and absence of URLs, secrets and reader identity in `Logger` calls and thrown errors across `server/utils/dataTables/`, `server/commands/dataTableRefresher.ts` and `server/routes/api/dataTables/dataTables.ts`
- [X] T109 [P] Verify the feature-off path (`DATA_TABLES_ENABLED=false` and workspace preference off) across `server/commands/dataTableLoader.ts`, `dataTables.preview`/`refresh`, `server/queues/tasks/RefreshDataTablesTask.ts` and `DataTableHelper.inlineResults`, adding assertions to `server/routes/api/dataTables/dataTables.test.ts` that no requests are made and document JSON keeps every block (quickstart S9)
- [X] T110 [P] Confirm JSDoc on every exported function/class and `AGENTS.md` member ordering in new files under `server/utils/dataTables/`, `server/models/`, `server/commands/`, `shared/editor/` and `app/editor/components/DataTable/`
- [X] T111 Run `yarn lint`, `yarn tsc` and the single-file test commands listed in `specs/001-live-data-tables/quickstart.md`; fix failures
- [X] T112 Run quickstart.md validation scenarios S1–S9, using the `verify-outline` skill for S1, S3, S4 and S7 in the real app

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (extends `dataTableLoader`, `dataTableRefresher`, `DataTableResultsStore` and the node view created there)
- **US3 (Phase 5)**: Depends on US1 (table menu from US2's `DataTableMenu.tsx` is reused; if US2 is not done, create `DataTableMenu.tsx` in T068)
- **US4 (Phase 6)**: Depends on US1 (loader, refresher, preview, insert dialog)
- **US5 (Phase 7)**: Depends on US1; independent of US2–US4
- **US6 (Phase 8)**: Depends on US1; its share/export placeholder is finished by US7
- **US7 (Phase 9)**: Depends on US1; `signedInOnly` coverage needs US6
- **US8 (Phase 10)**: Depends on US5 (grants) and US1 (connections)
- **Polish (Phase 11)**: After the desired stories

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─→ US2 ─→ US3
                            ├─→ US4
                            ├─→ US5 ─→ US8
                            ├─→ US6 ─┐
                            └─→ US7 ←┘
```

### Within Each User Story

- Tests first, failing before implementation
- Models → sources/commands → routes → client stores → UI
- Same-file tasks run sequentially (`dataTables.ts`, `dataTableLoader.ts`, `InsertDataTableDialog.tsx`, `DataTableView.tsx` are touched by several stories)

### Parallel Opportunities

- Setup: T001–T005 in parallel; T006 after T004
- Foundational tests T007–T013 in parallel; models T015–T017, node pieces T019–T021, and utilities T023–T026, T028–T031 in parallel
- US1: T032/T033 tests, T034/T035 policy and presenter, T038 source, T044/T045/T046/T049 client and team prefs in parallel
- After US1, US4, US5, US6 and US7 can be staffed in parallel, coordinating edits to shared files

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write server/routes/api/dataConnections/dataConnections.test.ts"
Task: "Write server/routes/api/dataTables/dataTables.test.ts (load + preview)"

# Independent server pieces together:
Task: "Create server/policies/dataConnection.ts"
Task: "Create server/presenters/dataConnection.ts"
Task: "Create server/utils/dataTables/sources/ConnectionSource.ts"

# Client pieces together:
Task: "Create app/models/DataConnection.ts and app/stores/DataConnectionsStore.ts"
Task: "Create app/stores/DataTableResultsStore.ts"
Task: "Add Live data tables toggle to app/scenes/Settings/Preferences.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Write server/models/DataTableSheetGrant.test.ts"
Task: "Write plugins/google-sheets/server/api/googlesheets.test.ts"
Task: "Write plugins/google-sheets/server/GoogleSheetsSource.test.ts"
Task: "Create server/models/DataTableSheetGrant.ts"
Task: "Create plugins/google-sheets/plugin.json, server/env.ts, server/index.ts"
Task: "Create plugins/google-sheets/client/index.tsx, Icon.tsx, Settings.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup
2. Phase 2 Foundational (blocks everything)
3. Phase 3 US1
4. **Stop and validate** with quickstart S1

### Incremental Delivery (matches plan.md milestones)

1. **M1a/M1b**: Setup + Foundational + US1 + US2 → connection tables with freshness (P1 complete)
2. **M1b/M1c**: US4 (links), US3 (inspector), US7 (shares/exports)
3. **M2**: US5 (Google Sheets), US6 (reader identity), US8 (offboarding)
4. Polish

### Parallel Team Strategy

After US1: developer A on US2 → US3, developer B on US4 → US7, developer C on US5 → US8, developer D on US6. Coordinate edits to `server/routes/api/dataTables/dataTables.ts`, `server/commands/dataTableLoader.ts` and `app/editor/components/DataTable/InsertDataTableDialog.tsx`.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story
- Commit after each task or logical group; stop at any checkpoint to validate the story
- Recorded decisions (no one available to confirm): tests included (see top); `DataTableSheetGrant` model is placed in US5 although its table is created by the single Foundational migration; `CleanupDataTableResultsTask` is placed in US8 because its main driver is the 30-day "Source removed" rule (FR-008)
- Implementation decisions (recorded during `/speckit-implement`, no one available to confirm):
  - `rowsPath` is part of the result key, so two tables reading different arrays of the same response never share stored rows.
  - A failed refresh keeps the last good rows and their age and sets `expiresAt` to now plus the table's interval, so a failing source is not retried on every view.
  - `DataTableResult` rows are written with `findOrCreate` then `update`, so concurrent first refreshes of a new key cannot violate the unique key.
  - `DataTableRateLimiter` fails open when Redis is unavailable outside tests, so a Redis outage does not block reading tables.
  - `dataTables.preview` returns 400 for a path that leaves the base address. A Sheets table whose plugin is not installed resolves to `sourceRemoved`.
  - Exports: Markdown writes the static table followed by a `data-table` configuration fence, while HTML and PDF write only the static table. Sheets tables are exported from the stored rows of the usage key, and the export never refreshes a Google token.
  - `TaskInterval.FiveMinutes` falls back to running on the hourly cron call (or the daily call when there is no hourly one) for installations that call `/api/cron.*` externally without the new period.
  - The Google Sheets plugin exposes a public `GOOGLE_SHEETS_ENABLED` flag. The insert dialog only offers the Google Sheets tab when it is set (or when editing an existing Sheets table), and connecting Google from the dialog links to the plugin's settings page.
  - The app swaps the shared `DataTable` node for its interactive `DataTableExtension` in `withUIExtensions`. `RevisionViewer` uses a read-only instance bound to the revision.
  - The preview request leaves out fields that do not apply to the source instead of sending them as null, because the preview schema treats them as optional.
  - `CleanupDataTableResultsTask` also deletes usages whose document no longer exists. The foreign key already cascades, so this is a safety net for rows left by earlier hard deletes.
- T112 validation: S2, S5, S6, S8 and S9 are covered by the API, command and task tests. S1, S3, S4 and S7 were driven in a production build with the `verify-outline` skill. A bearer connection was created and tested, a table from `/stock?warehouse=RTM` with `data.rows` was inserted on a 15-minute interval and rendered after reload, and Inspect showed `Authorization: Bearer <redacted: connection secret>`. A `127.0.0.1` quick link was refused, a public CSV link previewed, and an anonymous share showed the rows with no refresh control. The secret was absent from the database row, snapshot, document and server log. That run found and fixed two client bugs: the preview sent null fields that the schema rejected, and the Google Sheets tab showed without Google configured.
