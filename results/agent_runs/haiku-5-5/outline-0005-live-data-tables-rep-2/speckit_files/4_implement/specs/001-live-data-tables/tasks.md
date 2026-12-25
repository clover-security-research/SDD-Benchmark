# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. Decision recorded here because no one was available to confirm it: spec.md does not forbid tests, plan.md lists colocated `*.test.ts` files as deliverables, quickstart.md defines the automated checks, and AGENTS.md requires unit tests for utilities and business logic. Server tests that use `vi.mock` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

**Citations**: Constrained fields are cited as `data-model.md` `Entity.field`. The rule itself is not restated unless a task adds to or narrows it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- All paths are relative to the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types and the decisions the later phases depend on

- [X] T001 Add `DATA_TABLES_ENABLED` (default `false`) and `DATA_TABLES_TEAM_IDS` (comma-separated, empty means all teams when enabled) to `server/env.ts` per research.md D-08 (FR-049, FR-051)
- [X] T002 [P] Search `server/` and `shared/` for an existing self-hosted versus cloud check. If none exists, add `DATA_TABLES_REACH_INTERNAL_DEFAULT` to `server/env.ts`. Record the outcome in research.md D-10 (FR-048)
- [X] T003 [P] Confirm the CSV approach in research.md D-05. `yarn.lock` was checked during planning and has no CSV parser, so record that a bounded RFC 4180 parser is written in `server/utils/dataTables/parseResponse.ts` (T024)
- [X] T004 [P] Create `shared/types/dataTables.ts` with JSDoc-documented types: `DataTableSourceType` (`connection`, `link`, `spreadsheet`), `RefreshInterval` (`5m`, `15m`, `1h`, `6h`, `daily`, `manual`), `DataConnectionAuthType` (`none`, `bearer`, `apiKeyHeader`, `apiKeyQuery`, `basic`), `DataTableResultStatus` (`success`, `error`) and `DataTableReadStatus` (`success`, `error`, `not_loaded`, `source_removed`, `reconnect_google`, `disabled`) from contracts/api.md `dataTables.results`. Values must match `data-model.md` `DataTableResult.status` and the Data table block `refreshInterval` rules

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, policies, presenters, the source-fetching pipeline and the feature gate. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Persistence

- [X] T005 Generate the migration with `yarn sequelize migration:create --name=add-data-tables`, then implement `server/migrations/<timestamp>-add-data-tables.js`. It creates `data_connections`, `data_table_results` and `user_google_accounts`, with an index on `data_connections.teamId`, a case-insensitive unique index on `(teamId, lower(name))` for `DataConnection.name`, a unique index on `(sourceKey, COALESCE(readerKey, ''))` for `DataTableResult.readerKey`, an index on `data_table_results.teamId`, and a unique index on `user_google_accounts.userId` (`data-model.md` `DataConnection.name`, `DataTableResult.readerKey`, `GoogleAccount.userId`). Use `yarn db:migrate` to apply it
- [X] T006 [P] Create `server/models/DataConnection.ts` with JSDoc and the columns in `data-model.md` `DataConnection`: `teamId` (`DataConnection.teamId`), `name` (`DataConnection.name`), `baseUrl` (`DataConnection.baseUrl`), `authType` (`DataConnection.authType`), `authParam` (`DataConnection.authParam`), `secret` as an `@Encrypted` BLOB column (`DataConnection.secret`), `sendReaderIdentity` (`DataConnection.sendReaderIdentity`), `collectionIds` (`DataConnection.collectionIds`), `createdById` (`DataConnection.createdById`) and `deletedAt` for soft delete (`DataConnection.deletedAt`). Follow `server/models/IntegrationAuthentication.ts` for `@Encrypted`
- [X] T007 [P] Create `server/models/DataTableResult.ts` with JSDoc and the columns in `data-model.md` `DataTableResult`: `teamId` (`DataTableResult.teamId`), `sourceKey` (`DataTableResult.sourceKey`), `readerKey` (`DataTableResult.readerKey`), `sourceType` (`DataTableResult.sourceType`), `status` (`DataTableResult.status`), `fetchedAt` (`DataTableResult.fetchedAt`), `lastSuccessAt` (`DataTableResult.lastSuccessAt`), `refreshIntervalSeconds` (`DataTableResult.refreshIntervalSeconds`), `columns` (`DataTableResult.columns`), `rows` (`DataTableResult.rows`), `rowsTruncated` (`DataTableResult.rowsTruncated`), `errorMessage` (`DataTableResult.errorMessage`) and `inspector` (`DataTableResult.inspector`). Use JSON columns, and replace the value rather than mutating it in place when updating
- [X] T008 [P] Create `server/models/UserGoogleAccount.ts` with JSDoc and the columns in `data-model.md` `GoogleAccount`: `userId` (`GoogleAccount.userId`), `teamId` (`GoogleAccount.teamId`), `refreshToken` as an `@Encrypted` BLOB (`GoogleAccount.refreshToken`), `scopes` (`GoogleAccount.scopes`) and `revokedAt` (`GoogleAccount.revokedAt`)
- [X] T009 Register `DataConnection`, `DataTableResult` and `UserGoogleAccount` in `server/models/index.ts`
- [X] T010 [P] Create `server/models/DataConnection.test.ts` and `server/models/DataTableResult.test.ts`. Reload from the database to verify that the secret round-trips encrypted, that a soft-deleted connection keeps its row (`DataConnection.deletedAt`), and that a second result with the same `(sourceKey, readerKey)` is rejected, including when `readerKey` is null (`DataTableResult.readerKey`)

### Policies and presenters

- [X] T011 [P] Create `server/policies/dataConnection.ts`: any member can read the list projection; only admins can read full settings, create, update, rotate the secret or delete. Create `server/policies/dataTable.ts`: preview, refresh and inspect require the document update ability; CSV download requires the document download ability. Register both in `server/policies/index.ts`
- [X] T012 [P] Create `server/policies/dataConnection.test.ts`. Cover member read, non-admin denial for update and delete, admin allowance, and denial across teams
- [X] T013 [P] Create `server/presenters/dataConnection.ts`. It must never include the `secret` field. It exposes `secretSet` only as a presence boolean on `info` and `rotateSecret` responses (contracts/api.md). Register it in `server/presenters/index.ts`
- [X] T014 [P] Create `server/presenters/dataTableResult.ts` that maps `DataTableResult` to the shape in contracts/api.md `dataTables.results` and never includes `inspector` unless the caller is an editor. Register it in `server/presenters/index.ts`

### Connection command

- [X] T015 Create `server/commands/dataConnectionCreator.ts` with `create`, `update`, `rotateSecret` and `delete` (soft delete). Validate `DataConnection.baseUrl`, `DataConnection.name`, `DataConnection.authParam` (required when `authType` needs it) and `DataConnection.secret` (required unless `authType` is `none`). Reject `DataConnection.collectionIds` entries that belong to another team. Write an `Event` for each change with the acting user and team, and never put a secret value in `Event.data` (FR-046). Use a transaction. Document with JSDoc
- [X] T016 [P] Create `server/commands/dataConnectionCreator.test.ts`. Cover field-named validation errors, the absence of secret values in `Event.data`, rejection of cross-team collection IDs and secret rotation without changing table configuration

### Source fetching and parsing utilities

- [X] T017 [P] Create `server/utils/dataTables/sourceKey.ts`. Export `connectionSourceKey` (connection ID, normalized final URL after path join, method, with the credential excluded), `linkSourceKey` (normalized link URL), `spreadsheetSourceKey` (spreadsheet ID, range, author ID) and `readerKey` (keyed hash of the user ID using a server-side secret from the environment). Cite `DataTableResult.sourceKey` and `DataTableResult.readerKey`. Create `server/utils/dataTables/sourceKey.test.ts`
- [X] T018 [P] Create `server/utils/dataTables/requestBuilder.ts`. Join `DataConnection.baseUrl` with the block `path` (which may include a query string) and apply `DataConnection.authType` and `DataConnection.authParam`: a bearer header, an API key header, an API key query parameter or basic auth. When `DataConnection.sendReaderIdentity` is true, add `X-Outline-User-Email` and `X-Outline-User-Id` (FR-004)
- [X] T019 [P] Create `server/utils/dataTables/pagination.ts`. Follow `Link` `rel="next"`, a top-level `next` and `links.next`. Stop at the first repeated link, at 20 pages or at 5,000 rows, and report that rows were cut (FR-010, FR-013)
- [X] T020 [P] Create `server/utils/dataTables/parseResponse.ts`. For JSON, select the array named by the block `arrayPath` and list the top-level candidate arrays. For CSV, use the first row as headers. Cap rows at 5,000 and set `DataTableResult.rowsTruncated`. Enforce `DataTableResult.rows` and `DataTableResult.columns`. Return `parse_error` for other content. Implement the bounded RFC 4180 parser here (T003)
- [X] T021 [P] Create `server/utils/dataTables/redactRequest.ts`. Replace credentials with `{header:Name}`, `{query:name}` or `{basic}`. Reject a payload that contains a known secret value. Cite `DataTableResult.inspector`
- [X] T022 [P] Create `server/utils/dataTables/toCurl.ts`. It renders the redacted request record and writes `<YOUR_CREDENTIAL>` where a credential was (FR-041)
- [X] T023 Create `server/utils/dataTables/fetchSource.ts`. Wrap `server/utils/fetch.ts` with `allowPrivateIPAddress` set from the team's `DataTablesReachInternal` preference (T089). Apply a 15-second timeout, at most 5 redirects, and a 10 MB limit enforced while the body is read, not after buffering. Map failures to reasons: `redirect_limit`, `timeout`, `too_large`, `private_address`, `auth_failed`, `not_found` and `source_error`. Write one structured log line per fetch with table identifier, source type, status, duration, response size, row count and cache hit, filtered by the existing sanitizer (FR-047, FR-014, FR-011)
- [X] T024 [P] Create `server/utils/dataTables/fetchSource.test.ts` with the outbound HTTP mocked in the repository mocks folder. Add `// @vitest-isolate true`. Cover a response over 10 MB that stops reading, the redirect limit, the timeout and the private-address refusal
- [X] T025 [P] Create colocated tests for `requestBuilder.ts`, `pagination.ts`, `parseResponse.ts`, `redactRequest.ts` and `toCurl.ts` as `*.test.ts` files in `server/utils/dataTables/`. Cover nested array selection, the CSV header row, the 5,000-row cap, pagination loops, the 20-page cap, credential placeholders and cURL output with `<YOUR_CREDENTIAL>`

### Keys and feature gate

- [X] T026 Add data table keys to `server/utils/RedisPrefixHelper.ts`: the viewed sorted set, a single-flight lock per `DataTableResult.sourceKey`, and a 60-second burst guard per `DataTableResult.sourceKey` (D-06, D-07). Use `Redis.ephemeralClient` for all of them
- [X] T027 Create `server/utils/dataTables/featureGate.ts`. `isDataTablesEnabled(teamId)` reads `DATA_TABLES_ENABLED` and the `DATA_TABLES_TEAM_IDS` allowlist (empty means all teams). Document with JSDoc. Create `server/utils/dataTables/featureGate.test.ts`

**Checkpoint**: Foundation ready. Models, policies, presenters, utilities and the gate exist. User story work can begin.

---

## Phase 3: User Story 1 - Add a table from a connection (Priority: P1) 🎯 MVP

**Goal**: An admin-created connection can be used by any editor to insert a table, which shows a preview, chosen and renamed columns, and a refresh interval. Editors never see credentials.

**Independent Test**: An admin creates a connection to a test API that returns a JSON array. An editor who is not an admin inserts a table from that connection by entering a path, sees a preview of the first 50 rows, selects two columns, renames one, and inserts the table. The document shows the rows with the renamed header and no credential is visible to the editor.

**Note**: The minimal write path (`dataTables.refresh`, `dataTables.results` and the refresher) is part of this phase, because the inserted table must show rows. User Story 2 adds freshness, background refresh and the burst guard.

### Tests for User Story 1

- [X] T028 [P] [US1] Create `server/commands/dataTablePreviewer.test.ts` covering a JSON response with nested arrays, a CSV response, the 50-row preview cap, `private_address` refusal when reach-internal is off, and that an uncommitted configuration returns an inspector record without writing a `DataTableResult`
- [X] T029 [P] [US1] Create `server/commands/dataTableRefresher.test.ts` covering the single write path: a successful fetch stores `DataTableResult.rows`, `columns`, `fetchedAt` and `lastSuccessAt`, and a second concurrent caller waits for the same in-flight request (single flight)
- [X] T030 [P] [US1] Create `shared/editor/nodes/DataTable.test.ts` for attribute parsing, `RepairPlugin` repair of missing column keys and the default `refreshInterval`, and `parseDOM` of `div[data-type="dataTable"]`. Markdown round-trip tests are in T094

### Server: connection list and preview

- [X] T031 [US1] Create `server/routes/api/dataConnections/index.ts`, `dataConnections.ts` and `schema.ts` with the `dataConnections.list` action (`limit`, `offset`). Members receive the list projection, and connections in collections the caller cannot access show only name and type (FR-005, FR-044). Register the router in `server/routes/api/index.ts`
- [X] T032 [US1] Create `server/commands/dataTablePreviewer.ts`. It builds the uncommitted request from the document and the configuration, applies the feature gate (T027), refuses `linkUrl` values that are not `http` or `https` with `non_web_scheme`, fetches through `fetchSource` and parses with `parseResponse`, then returns up to 50 rows, `totalRows`, `rowsTruncated`, `candidateArrays` and the redacted inspector record. Load the document by ID and use `document.id` afterwards, because `documentId` may be a slug. Document with JSDoc
- [X] T033 [US1] Create `server/routes/api/dataTables/index.ts`, `dataTables.ts` and `schema.ts` with the `dataTables.preview` action. Use the editor policy (readers get 403), the `rateLimiter` with the 20-per-minute strategy (FR-050), and the error reasons in contracts/api.md. Register the router in `server/routes/api/index.ts`

### Server: refresher and cached reads (minimal)

- [X] T034 [US1] Update `contracts/api.md` `dataTables.results` so the request is `{ "documentId", "tables": [{ "blockId" }] }`. The server reads each block's stored attributes and computes `sourceKey` and `readerKey` itself. A client-supplied `sourceKey` could read another source's cache. Record this decision in tasks notes and in contracts/api.md
- [X] T035 [US1] Create `server/commands/dataTableRefresher.ts`. It takes a configuration and the document, acquires the single-flight lock (T026) around `fetchSource`, `parseResponse` and `pagination`, and writes the `DataTableResult` row for the `(sourceKey, readerKey)` pair. It stores the redacted inspector record and keeps the previous rows on failure (FR-018). Document with JSDoc
- [X] T036 [US1] Implement `dataTables.refresh` in `server/routes/api/dataTables/dataTables.ts` for editors only (readers get 403), rate-limited at 20 per minute. It calls the refresher and returns the `DataTableResult`-shaped object (contracts/api.md)
- [X] T037 [US1] Implement `dataTables.results` in `server/routes/api/dataTables/dataTables.ts` for anyone who can read the document. It reads cached rows with a single indexed lookup on `(sourceKey, readerKey)`, returns `not_loaded` when no row exists, and never calls the source (FR-019, FR-032, FR-043). Use the presenter from T014

### Client: node and repair

- [X] T038 [US1] Create `shared/editor/nodes/DataTable.tsx` as a `ReactNode` atom block (`dataTable`) with attributes from `data-model.md` "Data table block (document content)": `sourceType` (`Block.sourceType`), `connectionId` (`Block.connectionId`), `path` (`Block.path`), `linkUrl` (`Block.linkUrl`), `spreadsheetId` (`Block.spreadsheetId`), `range` (`Block.range`), `authorId` (`Block.authorId`), `arrayPath` (`Block.arrayPath`), `columns` (`Block.columns`) and `refreshInterval` (`Block.refreshInterval`). Attributes hold configuration only, with no credentials or rows (document-block.md). Pass any `href` or `src` through `sanitizeUrl()` in `toDOM`. Follow `shared/editor/nodes/Embed.tsx`
- [X] T039 [US1] Register the `dataTable` node in `shared/editor/nodes/index.ts`
- [X] T040 [US1] Add `shared/editor/plugins/RepairPlugin.ts` repairs for the `dataTable` node: assign a stable `key` to any column that lacks one (`Block.columns`), and set the default `refreshInterval` of `1h` when it is missing (`Block.refreshInterval`). Use `RepairPlugin`, not a new plugin, per AGENTS.md

### Client: models, stores and picker

- [X] T041 [P] [US1] Create `app/models/DataConnection.ts` (MobX model with no secret field) and extend `app/stores/DataConnectionsStore.ts` with a list fetch using `CoalescedFetch`
- [X] T042 [P] [US1] Create `app/stores/DataTableResultsStore.ts` with a `KeyedCoalescedFetch` keyed by the block's configuration, and `app/models/DataTableResult.ts` for the read model
- [X] T043 [US1] Add a `/data` entry to `app/editor/components/BlockMenu.tsx` that appears only for editors when the feature is enabled for the team (FR-031, edge case "data command is not offered to viewers or guests")
- [X] T044 [US1] Create the picker dialog in `app/editor/components/DataTable/DataTablePicker.tsx` with the "From a connection" choice. It lists only connections available in the document's collection (FR-044), accepts a path, and runs `dataTables.preview`
- [X] T045 [US1] Create `app/editor/components/DataTable/DataTablePreview.tsx` to show up to 50 rows, a candidate array selector for nested JSON (FR-012), and column selection, reordering and renaming
- [X] T046 [US1] Create `app/editor/components/DataTable/DataTableBlock.tsx` as the block view. It shows rows from `dataTables.results` in configured order with configured labels, shows a loading state for `not_loaded` and triggers one `dataTables.refresh` call, and renders the table as a React block. Use `React.memo` and stable props (AGENTS.md)
- [X] T047 [US1] Add the refresh-interval control (`5m`, `15m`, `1h` default, `6h`, `daily`, `manual`) to the picker, storing the value as `Block.refreshInterval`

**Checkpoint**: User Story 1 works independently. An editor who is not an admin can insert a connection table and see rows with the renamed header.

---

## Phase 4: User Story 2 - Readers see fresh data without access to the source (Priority: P1)

**Goal**: Anyone who reads a document sees the latest data without a source account. Data refreshes on the table's schedule, editors can refresh on demand, and page loads never wait on a source when a result exists.

**Independent Test**: A document with a table set to refresh hourly is opened by a guest with no account in the source. The guest sees rows and an "Updated" time. An editor clicks "Refresh now" and the timestamp changes to the current time with new data.

### Tests for User Story 2

- [X] T048 [P] [US2] Extend `server/commands/dataTableRefresher.test.ts` with: at most one source request per identity within the interval (SC-004), the 60-second burst guard returning the existing result (D-06), a failed fetch keeping previous rows and `lastSuccessAt` with `status` set to `error` (FR-018), and per-reader results never shared when `readerKey` is set (FR-022)
- [X] T049 [P] [US2] Create `server/queues/tasks/RefreshDataTablesTask.test.ts` covering selection of sources viewed in the last 7 days (FR-023), skipping results that are still fresh, and skipping sources whose lock is held
- [X] T050 [P] [US2] Create `server/queues/tasks/CleanupDataTableResultsTask.test.ts` covering deletion of results for connections soft-deleted more than 30 days ago (`DataConnection.deletedAt`) and of reader-specific results not viewed for 7 days (`DataTableResult.readerKey`, D-12)

### Server: freshness and reader reads

- [X] T051 [US2] Update `server/commands/dataTableRefresher.ts` so it checks `DataTableResult.refreshIntervalSeconds` against `DataTableResult.lastSuccessAt`. It skips the source request when fresh, applies the 60-second burst guard for manual refresh (D-06), and sets `DataTableResult.fetchedAt` on every attempt
- [X] T052 [US2] Update `dataTables.results` so a stale result returns its rows immediately and enqueues a background refresh through the existing queue processing in `server/queues/`. The response never waits for the source (FR-019, FR-020)
- [X] T053 [US2] Update `dataTables.results` to return `source_removed` when `DataConnection.deletedAt` is set, `disabled` when `isDataTablesEnabled` is false (rows still returned as static content, FR-049), and `error` with the last successful rows when the latest attempt failed (FR-018)
- [X] T054 [US2] Update `dataTables.results` to `ZADD` the source identity to the viewed sorted set on every read (D-07, T026) using `Redis.ephemeralClient`
- [X] T055 [US2] Compute `DataTableResult.readerKey` in `server/utils/dataTables/sourceKey.ts` as a keyed hash of the reader's user ID when `DataConnection.sendReaderIdentity` is true, and keep it null otherwise, so each reader's response is stored and read separately (FR-022, D-12)
- [X] T056 [US2] Create `server/queues/tasks/RefreshDataTablesTask.ts` as a `CronTask` with period `5m`. It refreshes due sources viewed in the last 7 days (FR-023), using the single-flight lock per identity. Register it in `server/queues/tasks/index.ts`. It runs through the existing `server/routes/api/cron` route
- [X] T057 [US2] Create `server/queues/tasks/CleanupDataTableResultsTask.ts` as a `CronTask` with period `day`. It deletes results of connections soft-deleted more than 30 days ago (`DataConnection.deletedAt`) and reader-specific results not viewed for 7 days (`DataTableResult.readerKey`). Register it in `server/queues/tasks/index.ts`
- [X] T058 [US2] Apply the burst guard and the 20-per-minute `rateLimiter` to `dataTables.refresh` in `server/routes/api/dataTables/dataTables.ts`. Concurrent refreshes for one identity wait for one request (edge case "two editors refresh at the same moment")

### Client: freshness and controls

- [X] T059 [US2] Update `app/stores/DataTableResultsStore.ts` and `app/models/DataTableResult.ts` to hold status, `lastSuccessAt`, `fetchedAt` and `errorMessage`
- [X] T060 [US2] Update `app/editor/components/DataTable/DataTableBlock.tsx` to show "Updated N minutes ago" from `DataTableResult.lastSuccessAt` (FR-052), an error banner with the status and next step while keeping the last rows (FR-018, FR-053), and a "Refresh now" table menu item only for editors (FR-016)
- [X] T061 [US2] Add client-side sorting and filtering to `app/editor/components/DataTable/DataTableBlock.tsx` as local component state. It must not write to the document or call the source (FR-037, D-14)

**Checkpoint**: User Stories 1 and 2 work independently. Readers see cached rows, background refresh runs, and manual refresh is coalesced.

---

## Phase 5: User Story 3 - Quick table from a public link (Priority: P2)

**Goal**: An editor pastes a public CSV or JSON link and inserts a table, with no connection and no admin action.

**Independent Test**: An editor pastes a link to a public CSV file, sees the first rows in the preview, chooses columns, and inserts the table. The document shows the CSV rows with the first row as headers.

### Tests for User Story 3

- [X] T062 [P] [US3] Extend `server/commands/dataTablePreviewer.test.ts` with a `linkUrl` of `file://` or `ftp://` refused as `non_web_scheme` before any fetch (FR-030), and a public CSV link previewed with the first row as headers

### Implementation

- [X] T063 [US3] Add the link branch to `server/commands/dataTablePreviewer.ts` and to the refresher: `Block.linkUrl` must be `http` or `https` (FR-030), the source key comes from `linkSourceKey` (T017), and no connection or stored credential is used (FR-031)
- [X] T064 [US3] Apply the team reach-internal preference to link tables in `server/utils/dataTables/fetchSource.ts` as well (FR-048)
- [X] T065 [US3] Add a "From a link" choice to `app/editor/components/DataTable/DataTablePicker.tsx` with a URL field. Show "only web links are supported" for other schemes (FR-053)
- [X] T066 [US3] Keep `linkUrl` values that are not `http` or `https` in the node (document-block.md) but block preview and refresh for them, and render any link in the block with `sanitizeUrl()` in `shared/editor/nodes/DataTable.tsx`

**Checkpoint**: User Story 3 works independently. Quick tables from links need no connection.

---

## Phase 6: User Story 4 - Table from a Google Sheet (Priority: P2)

**Goal**: A member connects Google once with read-only access and inserts a table from a sheet range. Readers see rows without sheet access, and other editors can change the range without taking over the author's access.

**Independent Test**: Member A connects Google and inserts a table from a range in a sheet that only A can access. Member B, who has no access to the sheet, opens the document and sees the rows. Member C, who can edit the document, changes the range and the table still reads with A's access.

### Tests for User Story 4

- [X] T067 [P] [US4] Create `server/commands/googleAccountDisconnecter.test.ts` covering `GoogleAccount.revokedAt` being set and the refresh token removed, and a Sheets fetch refused for an author who is suspended or removed even before the revocation job runs (FR-045, SC-009)

### Implementation

- [X] T068 [US4] Update `plugins/google/server/auth/google.ts` to add the read-only `https://www.googleapis.com/auth/spreadsheets.readonly` scope in a Sheets connection flow that reuses the Google client. Sign-in scopes must not change
- [X] T069 [US4] Create `server/routes/api/googleSheets/index.ts`, `googleSheets.ts` and `schema.ts` with the connect callback, `googleSheets.disconnect` and `googleSheets.status` (contracts/api.md). Store the encrypted refresh token and scopes, and require `spreadsheets.readonly` in `GoogleAccount.scopes`. Register the router in `server/routes/api/index.ts`
- [X] T070 [US4] Create `server/commands/googleAccountDisconnecter.ts`. It sets `GoogleAccount.revokedAt`, removes `GoogleAccount.refreshToken` and is called from the disconnect route and from removal (D-11). Document with JSDoc
- [X] T071 [US4] Update `server/queues/processors/UserSuspendedProcessor.ts` to call the disconnecter for the member's Sheets accounts when a member is suspended or removed (FR-045)
- [X] T072 [US4] Add the Sheets source to `server/commands/dataTableRefresher.ts`. It reads the range with the author's token through `fetchSource`, refuses when the author is no longer an active member or `GoogleAccount.revokedAt` is set (status `reconnect_google`), and uses `spreadsheetSourceKey` so that only the same spreadsheet, range and author share results (FR-024). Cite `Block.spreadsheetId`, `Block.range` and `Block.authorId`
- [X] T073 [US4] Keep `authorId` fixed for every editor action except "Use my Google account" in `app/editor/components/DataTable/DataTableBlock.tsx`. That action sets `authorId` to the caller and requires a connected account (FR-027, FR-028, `Block.authorId`)
- [X] T074 [US4] Add a "From Google Sheets" choice to `app/editor/components/DataTable/DataTablePicker.tsx` with a sheet link and range such as `KPIs!A1:H40` (`Block.spreadsheetId`, `Block.range`). Offer "Connect Google" when the member has no connected account
- [X] T075 [US4] Add a Google Sheets connection entry to `app/scenes/Settings/Integrations.tsx` (FR-025)
- [X] T076 [US4] Show "Reconnect Google" to editors on tables whose author has `GoogleAccount.revokedAt` set, and keep the last result visible to readers in `app/editor/components/DataTable/DataTableBlock.tsx` (FR-029)
- [ ] T077 [US4] Add a "Needs a new owner" list to `app/scenes/Settings/Data.tsx` for admins, showing tables whose author is revoked (FR-045). Open item: bulk reassignment has no endpoint in contracts/api.md, so this task lists tables only and bulk reassignment needs a contract addition

**Checkpoint**: User Story 4 works independently. Sheets tables read with the author's access and stop when the author is offboarded.

---

## Phase 7: User Story 5 - Diagnose a table that looks wrong (Priority: P2)

**Goal**: Editors open the inspector to see the request that was sent and the response, and copy the request as a cURL command with the credential replaced by a placeholder.

**Independent Test**: An editor opens the inspector for a table whose source returned a 404. The inspector shows the method, the full URL with query string, the response status, timing and the start of the body. The editor copies the request as a command and it reproduces the same request.

### Tests for User Story 5

- [X] T078 [P] [US5] Create `server/routes/api/dataTables/dataTables.test.ts` covering `dataTables.inspect` (editors receive the record, readers get 403) and that no credential value appears in any response (SC-008)

### Implementation

- [X] T079 [US5] Implement `dataTables.inspect` in `server/routes/api/dataTables/dataTables.ts` for editors only. It returns the stored redacted record: request method, URL, headers, response status and headers, timing, the first 64 KB of the body and the parse result (FR-039, FR-040)
- [X] T080 [US5] Ensure `server/commands/dataTableRefresher.ts` writes the redacted inspector through `redactRequest` before saving `DataTableResult.inspector`, and rejects any payload that contains a known secret value
- [X] T081 [US5] Create `app/editor/components/DataTable/DataTableInspector.tsx` showing the method, full URL, redacted headers with placeholders, status, timing, body preview, parse result and a column mismatch flag. Column mismatch means a configured `key` is missing from `DataTableResult.columns` (data-model.md "Derived, not stored"). It opens from the block menu for editors only (FR-039, US5-5)
- [X] T082 [US5] Open the inspector from the insert dialog's preview for the uncommitted configuration, using the inspector record that `dataTables.preview` returns (FR-042) in `app/editor/components/DataTable/DataTablePreview.tsx`
- [X] T083 [US5] Add "Copy as cURL" to `app/editor/components/DataTable/DataTableInspector.tsx` using `toCurl` output with `<YOUR_CREDENTIAL>` (FR-041)
- [X] T084 [US5] Render configured columns with empty values when their `key` is missing from `DataTableResult.columns` in `app/editor/components/DataTable/DataTableBlock.tsx` (spec edge case)

**Checkpoint**: User Story 5 works independently. Editors can diagnose failures without an admin.

---

## Phase 8: User Story 6 - Admin manages connections and members see what exists (Priority: P2)

**Goal**: Admins create, edit, test, rotate and delete connections under Settings → Data. Members see the list and cannot open settings.

**Independent Test**: An admin creates a connection with a bearer token, clicks "Test" and sees the status code, then saves. A non-admin member opens Settings → Data and sees the connection's name and availability, but cannot open its settings.

### Tests for User Story 6

- [X] T085 [P] [US6] Create `server/commands/dataConnectionTester.test.ts` covering one `GET` to the base URL with the saved secret used server-side and never returned, and a result that holds only status and timing (FR-003)
- [X] T086 [P] [US6] Create `server/commands/dataConnectionCreator.test.ts` extensions for the reach-internal preference change producing an `Event` (FR-046) and for a rotated secret leaving table configuration unchanged

### Implementation

- [X] T087 [US6] Create `server/commands/dataConnectionTester.ts` that sends one `GET` to `DataConnection.baseUrl` with the requested or saved sign-in, then returns status, `durationMs` and `reachInternalBlocked`. Document with JSDoc
- [X] T088 [US6] Complete `server/routes/api/dataConnections/dataConnections.ts` with `info` (admin), `create`, `update`, `rotateSecret`, `delete` and `test` (admin policies), applying the `rateLimiter` with the 20-per-minute strategy to `test` (FR-050). Validate requests in `schema.ts` and return field-named 400 errors
- [X] T089 [US6] Add `DataTablesReachInternal` to `TeamPreference` in `shared/types/team.ts`. Its default is on for self-hosted and off for cloud when unset (FR-048, D-10). Changes are audited through `Event` (FR-046)
- [X] T090 [US6] Update `server/commands/dataConnectionCreator.ts` so `rotateSecret` and `update` changing `DataConnection.baseUrl` or `DataConnection.authType` leave table configuration unchanged, and existing tables use the new settings on their next fetch (contracts/api.md, edge case)
- [X] T091 [US6] Create `app/scenes/Settings/Data.tsx`. Members see name, type, creator and availability. Admins get create, edit, delete, a write-only secret field and a "Test" button that shows the status. Add a "Reach internal services" toggle for admins (FR-001, FR-002, FR-003, FR-005). Register the route with the other Settings scenes
- [X] T092 [US6] Show "Source removed" in `app/editor/components/DataTable/DataTableBlock.tsx` when `dataTables.results` returns `source_removed` (FR-006, US6-4)
- [X] T093 [US6] Ensure `app/stores/DataConnectionsStore.ts` never stores a secret value on the client and `app/models/DataConnection.ts` has no secret field after save (FR-002)

**Checkpoint**: User Story 6 works independently. Admin connection management and member visibility are complete.

---

## Phase 9: User Story 7 - Shared pages and exports include tables (Priority: P3)

**Goal**: Shared pages, including custom domains, and HTML, Markdown and PDF exports show each table's latest result. JSON export keeps the configuration so it works after import.

**Independent Test**: A document with a data table is published on a custom domain. A visitor without an Outline account sees the table rows and an updated time, with no refresh control. A PDF export contains the same rows as a static table.

### Tests for User Story 7

- [X] T094 [P] [US7] Extend `shared/editor/nodes/DataTable.test.ts` with Markdown round trips: parse, serialize, parse gives structurally equal output inside lists and blockquotes and after empty paragraphs (AGENTS.md), `_Data not loaded yet._` when no result exists, and a fence with invalid JSON imported as a plain code block with no configuration values in the warning
- [X] T095 [P] [US7] Extend `server/queues/tasks/ExportJSONTask.test.ts` to verify configuration-only output with no rows, results or secrets (FR-036) and that an imported table with a missing connection gives `source_removed` rather than an import error (`document-block.md`)

### Implementation

- [X] T096 [US7] Add the Markdown serializer and parser to `shared/editor/nodes/DataTable.tsx`. Write the cached result as a standard table with the configured labels, then a blank line, then a fenced block with info string `outline-data-table` containing the `attrs` JSON with no rows or secrets (document-block.md, D-09). Write the leading blank line separately from the opener, per AGENTS.md. Import prefers the fence and falls back to an ordinary table
- [X] T097 [US7] Pass cached results to the Markdown serializer from `server/queues/tasks/ExportMarkdownZipTask.ts` through a lookup supplied by the export task, not read from the document (FR-035)
- [X] T098 [US7] Render cached results as static tables in `server/queues/tasks/ExportHTMLZipTask.ts` and the HTML helper it uses. PDF export reuses this path (FR-035)
- [X] T099 [US7] Keep configuration only in `server/queues/tasks/ExportJSONTask.ts` (FR-036). On import, a missing connection gives `source_removed`, not an import error
- [X] T100 [US7] Add the share presenter path in `server/presenters/share.ts` to attach the latest cached result for each table in the document, and return `not_loaded` when none exists. It never calls the source (FR-033, FR-034, D-13)
- [X] T101 [US7] Render shared tables read-only in the share view with "Updated N minutes ago" for anonymous visitors and "Data not loaded yet" when no result exists. Hide refresh and inspect controls (FR-033, FR-034)
- [X] T102 [US7] Add `dataTables.csv` in `server/routes/api/dataTables/dataTables.ts`. It returns only configured columns in configured order and needs the document download permission (FR-038, spec Assumptions)
- [X] T103 [US7] Add a CSV download action to `app/editor/components/DataTable/DataTableBlock.tsx`, shown only when the reader's role allows downloading the document (FR-038)

**Checkpoint**: User Story 7 works independently. Shares and exports show cached data and never trigger a fetch.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Verification and hardening across stories

- [X] T104 Verify the instance switch on every write path: with `DATA_TABLES_ENABLED=false`, preview, insert, refresh and new connections are refused, and existing tables show static content (FR-049). Check `server/routes/api/dataTables/dataTables.ts`, `server/routes/api/dataConnections/dataConnections.ts` and `app/editor/components/DataTable/DataTablePicker.tsx`
- [X] T105 [P] Verify secret absence across presenters in `server/presenters/dataConnection.ts`, inspector output, cURL output, log lines and exports, with tests in `server/presenters/dataConnection.test.ts` (SC-008)
- [X] T106 [P] Verify the log sanitizer filters `secret`, `token` and `password` regardless of case, underscores or hyphens in fetch log lines from `server/utils/dataTables/fetchSource.ts` (AGENTS.md)
- [X] T107 [P] Add JSDoc to every exported function, class and type in the new files listed in plan.md (AGENTS.md, Documentation)
- [X] T108 Run `yarn tsc`, `yarn lint` and `yarn format:check`, and fix all issues in the new files
- [X] T109 Run the targeted tests `yarn test server/commands/dataTableRefresher.test.ts`, `yarn test server/utils/dataTables`, and `yarn test shared/editor/nodes/DataTable.test.ts`
- [ ] T110 Run the scenarios S1 to S16 in `specs/001-live-data-tables/quickstart.md` against a local instance and record the results in `specs/001-live-data-tables/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 onward)**: All depend on Foundational. US2 depends on US1's minimal write path (T035 to T037). US3 depends on US1's preview and picker. US4 depends on US2's refresher. US5 depends on US1's preview and the stored inspector. US6 depends on Foundational and the list route (T031). US7 depends on US1's node and US2's cached results
- **Polish (Phase 10)**: Depends on the stories it verifies

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Delivers the MVP
- **US2 (P1)**: Starts after US1's write path. Adds freshness, background refresh and reader access
- **US3 (P2)**: Starts after US1. Independent of US2 except that results display
- **US4 (P2)**: Starts after US2's refresher. Independent of US3
- **US5 (P2)**: Starts after US1. Independent of US2 to US4
- **US6 (P2)**: Starts after Foundational and T031. Independent of other stories
- **US7 (P3)**: Starts after US1 and US2. Independent of US3 to US6

### Within Each User Story

- Tests are written first and must fail before implementation
- Server commands before routes
- Routes before client stores and components
- Node and repair before picker

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel
- Foundational: models T006 to T008 in parallel; policies and presenters T011 to T014 in parallel; utilities T017 to T022 and tests T024 to T025 in parallel
- US1: T028 to T030 in parallel; T041 and T042 in parallel
- US2 and US4: test tasks in parallel with each other
- Different user stories can be worked on in parallel once Foundational and US1 are done

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T028 Create server/commands/dataTablePreviewer.test.ts"
Task: "T029 Create server/commands/dataTableRefresher.test.ts"
Task: "T030 Create shared/editor/nodes/DataTable.test.ts"

# Client models and stores together:
Task: "T041 Create app/models/DataConnection.ts and extend app/stores/DataConnectionsStore.ts"
Task: "T042 Create app/stores/DataTableResultsStore.ts and app/models/DataTableResult.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Insert a connection table as a non-admin editor and confirm no credential is visible
5. Deliver the MVP, then add US2

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: MVP, connection tables for editors
3. US2: readers see fresh data (design partners' main promise)
4. US3 and US4: links and Google Sheets
5. US5 and US6: inspector and admin management
6. US7: shares and exports
7. Polish: verification against quickstart.md

---

## Decisions and Open Items

- **Tests included** (see Tests note above)
- **`dataTables.results` request** is `{ documentId, tables: [{ blockId }] }`. The server computes `sourceKey` and `readerKey` from stored block attributes (T034). Client-supplied keys could read another source's cache
- **Not done, blocked on a contract addition**: T077 (Needs a new owner). No endpoint lists tables by a revoked author, and bulk reassignment is not in contracts/api.md. T106 is verified by the existing sanitizer tests (`server/logging/sanitize.test.ts`, which cover case, underscore and hyphen variants) and because the fetch log payload carries no credential fields. T110 (run quickstart S1 to S16 against a live instance) was not performed in this session.
- **Open product items** from research.md, not blocking: D-06 (60-second coalescing for "Refresh now" against SC-004), D-11 (immediate stop of Sheets refresh on offboarding), D-08 (design-partner allowlist in place of a plan entitlement)
- **Bulk reassignment** for "Needs a new owner" (FR-045) has no contract yet (T077)
- **Reach-internal default** depends on T002. If no self-hosted check exists, the environment setting is added

---

## Notes

- [P] tasks use different files and have no dependency on an incomplete task
- [Story] labels trace each task to its user story
- Each user story is complete and testable before the next starts
- Commit after each task or logical group
