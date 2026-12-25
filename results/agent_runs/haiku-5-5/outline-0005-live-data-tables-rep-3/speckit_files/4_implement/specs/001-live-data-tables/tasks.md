# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, document-node.md), quickstart.md

**Tests**: No test tasks are listed per user story, because spec.md does not request tests and no TDD approach was requested. Verification is covered by each story's Independent Test, the Polish phase (co-located unit tests required by AGENTS.md, and the quickstart run), and the repository checks.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Include exact file paths in descriptions
- Data-model citations use the form `(data-model.md: Entity.field)`

## Path Conventions

Monorepo layout from plan.md: `shared/` (types and editor), `app/` (React client), `server/` (Koa API, models, commands, queues), `plugins/google/` (Google OAuth).

Decisions made without a reviewer (recorded here so they can be redirected):

- **D-1 Identity headers (FR-004)**: `X-Outline-Reader-Email` and `X-Outline-Reader-Id`.
- **D-2 Google disconnect route (contract api.md, open name)**: `POST /auth/google.sheets.disconnect`, under `/auth/` per AGENTS.md.
- **D-3 "Use my Google account" (FR-032)**: a block attribute change (`authorId` set to the acting user), guarded on save (see T056).
- **D-4 Cron scope (FR-025, FR-023/FR-049)**: the background cron refreshes shared results only. Identity-dependent results refresh when a reader views them.
- **D-5 Tests**: no per-story test tasks (not requested); co-located unit tests for utilities are one Polish task because AGENTS.md requires them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, the operator switch and the workspace flag that every later phase depends on

- [X] T001 [P] Add the `DATA_TABLES_ENABLED` boolean setting (default true) and an accessor for it in `server/env.ts` (FR-056)
- [X] T002 [P] Add `TeamFlag.DataTables` (flag name `dataTables`) to the team flags in `server/models/Team.ts`, following the existing `markedSafe` flag pattern (research.md R-06)
- [X] T003 [P] Create `shared/types/dataTables.ts` with the source type, sign-in type, availability, refresh interval (`5m`, `15m`, `1h`, `6h`, `daily`, `manual`), column, inspector and result DTO types (plan.md Source Code)
- [X] T004 [P] Add `TeamPreference.DataTablesReachInternal` to `shared/types/team.ts` (research.md R-06, FR-050)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, fetch engine, node definition, access rules and the shared refresh command. No user story can be completed without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T005 Create migration `create-data-connections` with `yarn sequelize migration:create --name=create-data-connections` in `server/migrations/`, covering the `data_connections` table, its enums, team and user foreign keys, the `(teamId, deletedAt)` index and the GIN index on `collectionIds` (data-model.md: DataConnection.teamId, DataConnection.authType, DataConnection.availability, DataConnection.collectionIds)
- [X] T006 Create migration `create-data-table-results` in `server/migrations/`, covering `data_table_results`, its enums, the partial unique indexes on `(teamId, requestHash, identityUserId)`, the partial `expiresAt` index and the `connectionId` index (data-model.md: DataTableResult.requestHash, DataTableResult.identityUserId, DataTableResult.expiresAt, DataTableResult.connectionId)
- [X] T007 Create migration `create-data-tables` in `server/migrations/`, covering the `data_tables` index table with cascade delete on `documentId` and the `documentId`, `(teamId, authorLost)`, `authorId` and `lastViewedAt` indexes (data-model.md: DataTable.documentId, DataTable.authorLost, DataTable.lastViewedAt)
- [X] T008 Run `yarn db:migrate` to apply T005 to T007 and confirm the three tables and their indexes exist

### Models

- [X] T009 [P] Create `server/models/DataConnection.ts` with the `@Encrypted` secret, soft delete, the `baseUrl` rule (absolute `http` or `https` URL with a hostname and no query string), the secret-required-unless-`none` rule and the same-team check for `collectionIds` (data-model.md: DataConnection.name, DataConnection.baseUrl, DataConnection.authType, DataConnection.authHeaderName, DataConnection.authQueryName, DataConnection.authUsername, DataConnection.secret, DataConnection.sendReaderIdentity, DataConnection.availability, DataConnection.collectionIds, DataConnection.createdById, DataConnection.deletedAt)
- [X] T010 [P] Create `server/models/DataTableResult.ts` with the rows cap of 5,000 entries, replace-not-mutate writes for `rows`, masked snapshots and `rowsCut` (data-model.md: DataTableResult.rows, DataTableResult.columns, DataTableResult.rowsCut, DataTableResult.requestSnapshot, DataTableResult.responseSnapshot, DataTableResult.sourceType, DataTableResult.status, DataTableResult.errorMessage, DataTableResult.lastSuccessAt, DataTableResult.fetchedAt, DataTableResult.expiresAt, DataTableResult.refreshIntervalSeconds, DataTableResult.deletedAt)
- [X] T011 [P] Create `server/models/DataTable.ts` with the index row keyed to the block `id`, the Sheets-only `authorId` and the `authorLost` default of false (data-model.md: DataTable.id, DataTable.sourceType, DataTable.connectionId, DataTable.authorId, DataTable.authorLost, DataTable.refreshInterval, DataTable.resultId, DataTable.lastViewedAt)
- [X] T012 Register `DataConnection`, `DataTableResult` and `DataTable` with the Sequelize models (follow how `server/models/UserAuthentication.ts` is loaded) and add their associations to `Team`, `User`, `Document` and `DataConnection`

### Fetch engine helpers (`server/utils/dataTables/`)

- [X] T013 [P] Create `server/utils/dataTables/requestHash.ts` with a SHA-256 over the normalized method, full URL with query string, non-secret headers, body and connection id, plus the reader id for identity-dependent requests (research.md R-02, FR-023)
- [X] T014 [P] Create `server/utils/dataTables/request.ts` that builds the outbound request for connection, link and Sheets sources, applies the connection sign-in method, enforces the host and scheme rule for paths (FR-012), and masks secret values in a single function used by every output (FR-042, research.md R-07)
- [X] T015 [P] Create `server/utils/dataTables/parse.ts` with the JSON array selector (dot and bracket notation such as `$.items` and `$.data.rows`), CSV header parsing with `@fast-csv/parse` (first row as headers, empty headers named `column_N`, duplicates suffixed), and the parse result shape used by the inspector (research.md R-05, FR-013)
- [X] T016 [P] Create `server/utils/dataTables/curl.ts` that builds a `Copy as cURL` command from the masked request, with secret values shown as `********` (FR-043)
- [X] T017 Create `server/utils/dataTables/fetchSource.ts` on top of `server/utils/fetch.ts`: 15 s timeout, 10 MB cap enforced while streaming (FR-017), 5 redirect hops with credentials removed on any host or scheme change (FR-015), pagination links followed only on the connection origin with the same credentials, 20 pages and 5,000 rows with `rowsCut` (FR-014, FR-016). The private-address flag comes from `TeamPreference.DataTablesReachInternal` (FR-050). Each fetch writes a structured log line with table id, source type, status, duration, size, row count and cache hit or miss, with secrets masked (FR-055)
- [X] T018 [P] Create `server/models/helpers/DataTableHelper.ts` that extracts `dataTable` nodes from a document's content, returning their `id` and attributes for the index sync

### Editor node

- [X] T019 Create the atom block node `dataTable` in `shared/editor/nodes/DataTable.tsx` with the attributes in `contracts/document-node.md`, `parseDOM` for `div[data-type="data-table"]`, a `toDOM` that passes every URL through `sanitizeUrl` from `shared/utils/urls.ts`, and node validation (`link` must be `http` or `https`, `columns` keys unique). Register it in `shared/editor/nodes/index.ts`
- [X] T020 Add repair of a missing `id` and of invalid `dataTable` attributes in `shared/editor/plugins/RepairPlugin.ts` (AGENTS.md, contracts/document-node.md Collaboration)

### Access and presentation

- [X] T021 [P] Create `server/policies/dataConnection.ts` (admin-only mutate, member read of the list) and register it in `server/policies/index.ts` (FR-005, FR-044)
- [X] T022 [P] Create `server/policies/dataTable.ts` with read and edit rules tied to the document policy in `server/policies/document.ts`, plus the collection availability check for connection tables (FR-045, FR-046, FR-047)
- [X] T023 [P] Create `server/presenters/dataConnection.ts` (never includes `secret`) and `server/presenters/dataTableResult.ts` (status, masked snapshots, timestamps and the view flags `authorLost`, `reconnectGoogle`, `sourceRemoved`, `dataNotLoaded`, `identityRequired`), and register them in `server/presenters/index.ts` (FR-002, FR-042)

### Routes skeleton and gating

- [X] T024 Create `server/routes/api/dataTables/` (`index.ts`, `dataTables.ts`, `schema.ts`) and register it in `server/routes/api/index.ts`. Every route uses `authenticated`, returns `403` "Data tables are turned off" when `DATA_TABLES_ENABLED` is false or the team flag is off, and applies `rateLimiter` at 20 per minute per user to `preview`, `refresh` and `inspect` (FR-051, FR-056)
- [X] T025 [P] Create `server/routes/api/dataConnections/` (`index.ts`, `dataConnections.ts`, `schema.ts`) and register it in `server/routes/api/index.ts` with the same gating

### Refresh and indexing

- [X] T026 Create `server/commands/dataTableRefresh.ts`: takes a `MutexLock` on the request hash through `Redis.ephemeralClient` so concurrent triggers share one source request (research.md R-03, FR-023), calls `fetchSource`, and on success writes a new `rows` array and `lastSuccessAt`. On failure it keeps the last successful rows and sets `errorMessage` (FR-027). Also create the `CronTask` `server/queues/tasks/DataTablesRefreshCronTask.ts` that runs every minute and refreshes due shared results whose tables were viewed in the last 7 days (FR-025, research.md R-03)
- [X] T027 Create `server/queues/processors/DataTablesIndexProcessor.ts` that rebuilds the `data_tables` rows for a document from its `dataTable` nodes. It is scheduled from `afterCommit` of the document update, is non-fatal, and is registered with the processors (research.md R-03, contracts/document-node.md Save)

**Checkpoint**: Foundation ready. Storage, the fetch engine, the node and the access rules exist, and user story work can begin in parallel.

---

## Phase 3: User Story 1 - Editor adds a live table from a connected source (Priority: P1) 🎯 MVP

**Goal**: An editor types `/data`, picks a connection, enters a path, previews 50 rows, selects columns, renames headers, sets the refresh interval and inserts a table that shows the live rows without exposing credentials.

**Independent Test**: Log in as an editor in a collection where a connection is available, insert a table from it with a path and two columns, and confirm the table shows rows that match the source and that the connection's secret appears nowhere in the interface.

### Implementation for User Story 1

- [X] T028 [P] [US1] Add `POST /api/dataConnections.list` in `server/routes/api/dataConnections/dataConnections.ts` with its schema in `schema.ts`. It accepts an optional `collectionId` and returns only connections available in that collection (FR-005, FR-045, data-model.md: DataConnection.collectionIds)
- [X] T029 [US1] Add `POST /api/dataTables.preview` for connection sources in `server/routes/api/dataTables/dataTables.ts` with its schema: it fetches the first 50 rows through `fetchSource` and applies `arrayPath`, checks the connection's collection availability and the path host rule, and returns columns, rows, status and the inspector. It writes no `DataTableResult` row (FR-010, FR-012, FR-045)
- [X] T030 [P] [US1] Create the MobX model `app/models/DataConnection.ts` with no secret field, and `app/stores/DataConnectionsStore.ts` that caches the connection list per collection using `CoalescedFetch` (AGENTS.md MobX rules)
- [X] T031 [P] [US1] Create `shared/editor/commands/insertDataTable.ts` that inserts a `dataTable` node with `sourceType: "connection"`, `connectionId`, `path`, `arrayPath`, `columns` and `refreshInterval`
- [X] T032 [US1] Create `app/components/DataTableInsertDialog.tsx` with a connection tab: connection picker (only connections available to the document's collection, or to all collections when the document has none; FR-045, edge case), path input, JSON array input, preview of the first 50 rows that stores nothing, column checkboxes with editable labels, and a refresh interval select with the six FR-018 values (default `1h`). Insert is enabled only after a successful preview
- [X] T033 [US1] Add a `/data` entry to `app/editor/menus/block.tsx` that opens the insert dialog, with the "From a connection" option only in this phase
- [X] T034 [US1] Create `shared/editor/components/DataTableView.tsx` that renders the rows of the stored result for the node, shows only the selected columns, and uses the renamed labels from the node's `columns` attribute (FR-011)
- [X] T035 [US1] Add `POST /api/dataTables.results` for a document viewer in `server/routes/api/dataTables/dataTables.ts`. It returns the stored result for each `tableId`, and when a table has no result it runs `dataTableRefresh` once to fill it on first view (contracts/api.md, FR-021, FR-022, research.md R-03). Results are returned in the presenter shape with no secrets
- [X] T036 [US1] Create `app/stores/DataTableResultsStore.ts` with a `KeyedCoalescedFetch` per table id and no observable reads during render. Connect it to `DataTableView` through a `useComputed` value so only the affected table re-renders (AGENTS.md MobX rules)
- [X] T037 [US1] Wire the insert command so that after the node is inserted, the block's index row is synced by `DataTablesIndexProcessor` (T027) and its first result is loaded through `dataTables.results`

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Readers see fresh data without access to the source (Priority: P1)

**Goal**: Members, viewers and guests see rows no older than the refresh interval, sort and filter in their own browser, cannot change the table, and download CSV only if their role allows it.

**Independent Test**: Open a document containing a live table as a viewer with no access to the source. Confirm the table shows rows at most one refresh interval old, sorting does not save a change to the document, and the viewer sees no refresh or edit controls.

### Implementation for User Story 2

- [X] T038 [US2] Extend `dataTables.results` in `server/routes/api/dataTables/dataTables.ts` so that a due result (older than the shortest refresh interval among tables using it, FR-024) is returned immediately and refreshed in the background without awaiting, and `lastViewedAt` is updated for each viewed table (FR-021, FR-022, FR-025)
- [X] T039 [US2] Compute the shortest interval per shared result on each refresh and store it in `DataTableResult.refreshIntervalSeconds` in `server/commands/dataTableRefresh.ts` (FR-024, data-model.md: DataTableResult.refreshIntervalSeconds)
- [X] T040 [US2] Add a read-only mode to `shared/editor/components/DataTableView.tsx` that hides the table menu, refresh and edit controls when the viewer cannot edit the document (FR-048). Derive `canEdit` from the document policy with `useComputed` and pass it as a stable prop
- [X] T041 [US2] Add client-side sort and filter state to `DataTableView.tsx` that is kept in component state only. It must not call a save or change the document or the result for other readers (FR-020)
- [X] T042 [US2] Show the "Updated N minutes ago" label from `lastSuccessAt`, and a stale-result hint when the result is older than its interval, in `DataTableView.tsx` (SC-002)
- [X] T043 [US2] Add `POST /api/dataTables.csv` in `server/routes/api/dataTables/dataTables.ts` with its schema. It requires read permission on the document and the document's download permission, and returns `text/csv` with only the table's selected columns and current rows, named from the table label (FR-039, contracts/api.md)
- [X] T044 [US2] Show a "Download CSV" option in the table menu only when the viewer's role allows downloading the document, and hide it otherwise (FR-039, US2 scenario 5)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Editor creates a quick table from a public link (Priority: P2)

**Goal**: An editor with no connections pastes a CSV or JSON link, previews, selects columns and inserts a table.

**Independent Test**: As an editor with no connections configured, paste a link to a CSV file, confirm the preview, insert the table and check that its rows match the file.

### Implementation for User Story 3

- [X] T045 [US3] Add the `link` branch to `server/utils/dataTables/request.ts`: an absolute `http` or `https` URL with no credentials, following the same redirect and private-address rules as connections (FR-015, FR-050)
- [X] T046 [US3] Extend `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts` for `sourceType: "link"`. It requires edit permission on the document only (FR-046), uses the first CSV row as headers or the `arrayPath` for JSON, and returns the 400 message for a non-`http` or `https` scheme (US3 scenario 3)
- [X] T047 [US3] Reject a non-`http` or `https` `link` on save in `server/commands/dataTableRefresh.ts` and in the `dataTable` node validation in `shared/editor/nodes/DataTable.tsx` (data-model.md notes, contracts/document-node.md attributes)
- [X] T048 [US3] Add a "From a link" tab to `app/components/DataTableInsertDialog.tsx` with the link input, preview, column selection and interval select (US3)
- [X] T049 [US3] Add the "From a link" option to the `/data` entry in `app/editor/menus/block.tsx`

**Checkpoint**: User Stories 1 to 3 should be independently functional

---

## Phase 6: User Story 4 - Editor adds a table from a Google Sheets range (Priority: P2)

**Goal**: A member connects Google once with read-only Sheets access, then inserts a table from a sheet link and range. Readers see the values even without sheet access.

**Independent Test**: As a member whose Google account can read a sheet, insert a Sheets table, then sign in as a reader who cannot open the sheet and confirm they see the same values.

### Implementation for User Story 4

- [X] T050 [US4] Add the read-only Sheets scope (`https://www.googleapis.com/auth/spreadsheets.readonly`) to the optional `extraScopes` in `plugins/google/server/auth/google.ts`, used only by the dedicated connect route (research.md R-08)
- [X] T051 [US4] Add `GET /auth/google.sheets` and `GET /auth/google.sheets.callback` in `server/routes/auth/` (use the existing Google route pattern). The callback stores the grant on the member's `UserAuthentication` row with the scope list, and returns 404 when the Google plugin is not configured (contracts/api.md)
- [X] T052 [US4] Add `POST /auth/google.sheets.disconnect` (decision D-2) in `server/routes/auth/` that removes the Sheets scope from the member's Google `UserAuthentication` row. It does not change any stored result (FR-033, contracts/api.md)
- [X] T053 [US4] Create `server/utils/dataTables/sheets.ts` that extracts the spreadsheet id from a sheet link, reads the range with the Sheets values API using the author's Google token (refreshed by the existing Google plugin), and returns rows and headers for `parse.ts` (FR-030)
- [X] T054 [US4] Add the `sheet` branch to `server/utils/dataTables/request.ts` and `server/commands/dataTableRefresh.ts` so that the refresh reads with `DataTable.authorId`'s link only, and a missing or invalid link sets the reconnect state rather than an error for readers (FR-030, FR-033)
- [X] T055 [US4] Extend `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts` for `sourceType: "sheet"`. The preview reads with the acting member's Google link, requires edit permission on the document (FR-046), and stores nothing
- [X] T056 [US4] Add the author-guard to the document update path in `server/commands/documentCollaborativeUpdater.ts`. A sheet table's `authorId` may change only to the acting user (the "Use my Google account" case, D-3). Any other change is rejected. Range, columns and interval edits keep the existing author (FR-031, FR-032)
- [X] T057 [US4] Add "From Google Sheets" to `app/components/DataTableInsertDialog.tsx`: sheet link, range input, preview, columns and interval. The inserting member becomes the author (spec Assumptions). It shows a "Connect Google" action when the member has no Sheets grant
- [X] T058 [US4] Add the "From Google Sheets" option to the `/data` entry in `app/editor/menus/block.tsx`
- [X] T059 [US4] Add "Use my Google account" to the table menu in `shared/editor/components/DataTableView.tsx`. It sets `authorId` to the acting user through the node attribute update (FR-032)
- [X] T060 [US4] Add the "Connect Google Sheets" action to the account integration settings page (locate the existing Google connection button under `app/scenes/Settings/` before editing), which starts `GET /auth/google.sheets` (FR-029)
- [X] T061 [US4] Show the "Reconnect Google" prompt to editors on a sheet table whose author has disconnected Google or whose grant is invalid, while readers keep the last known result (FR-033) in `DataTableView.tsx`

**Checkpoint**: User Stories 1 to 4 should be independently functional

---

## Phase 7: User Story 5 - Editor inspects and fixes a table that looks wrong (Priority: P2)

**Goal**: Editors open **Inspect** to see the request as sent, the response and the parse result with secrets masked, copy a cURL command, fix the table and refresh it.

**Independent Test**: Insert a table with a deliberately wrong path, open Inspect, confirm the full URL and headers with the secret masked, copy the cURL command, correct the path, refresh and confirm the rows appear.

### Implementation for User Story 5

- [X] T062 [US5] Store the masked `requestSnapshot` and `responseSnapshot` (status, timing, headers, first 64 KB of the body with secrets masked, parse result) on every fetch in `server/utils/dataTables/fetchSource.ts` and `server/commands/dataTableRefresh.ts` (FR-041, FR-042, data-model.md: DataTableResult.requestSnapshot, DataTableResult.responseSnapshot)
- [X] T063 [US5] Add `POST /api/dataTables.inspect` in `server/routes/api/dataTables/dataTables.ts` with its schema. It is editor-only and returns the `DataTableInspector` shape with the masked URL, headers, response, parse result, `curl`, `fetchedAt` and `lastSuccessAt` (FR-040, FR-041, FR-043, contracts/api.md)
- [X] T064 [US5] Add `POST /api/dataTables.refresh` in `server/routes/api/dataTables/dataTables.ts` with its schema. It is editor-only and rate limited, runs the coalesced `dataTableRefresh`, and returns the result or `status: "pending"` after 15 s (FR-019, FR-051, contracts/api.md)
- [X] T065 [US5] Include the inspector in the `dataTables.preview` response (FR-040, from the insert dialog)
- [X] T066 [US5] Create `app/components/DataTableInspector.tsx` that shows the request (method, full URL, headers), response status, timing, response headers, body preview, parse result, and a Copy as cURL button (FR-041, FR-043)
- [X] T067 [US5] Create the table menu in `shared/editor/components/DataTableView.tsx` with **Inspect**, **Refresh now**, and the table settings (path, columns, labels, interval). Show the menu only to users who can edit the document (FR-048, US5 scenario 4)
- [X] T068 [US5] Show the inspector in the insert dialog preview in `app/components/DataTableInsertDialog.tsx` (FR-040)
- [X] T069 [US5] Show the last error and the time of the last success in the table status in `DataTableView.tsx` when a refresh fails, including the 15 s timeout (FR-027, edge case "Source is down or slow")

**Checkpoint**: User Stories 1 to 5 should be independently functional

---

## Phase 8: User Story 6 - Admin sets up and governs connections (Priority: P2)

**Goal**: Admins create, test, edit and delete connections and control **Reach internal services**. Members see the connection list but cannot change it.

**Independent Test**: As an admin, create a connection, run Test, save, and confirm that a non-admin member sees it in the list but cannot open its settings, and that the saved secret is never displayed again.

### Implementation for User Story 6

- [X] T070 [US6] Add `POST /api/dataConnections.create` in `server/routes/api/dataConnections/dataConnections.ts` with its schema. It is admin-only, validates the fields in `DataConnection`, stores the secret, returns the presenter output without `secret`, and records a `dataConnections.create` event (FR-001, FR-002, FR-044, FR-054, contracts/api.md)
- [X] T071 [US6] Add `POST /api/dataConnections.update` in `server/routes/api/dataConnections/dataConnections.ts`. It is admin-only, keeps the stored secret when `secret` is missing, replaces it when present, never echoes it, and records `dataConnections.update` (FR-002, data-model.md: DataConnection.secret)
- [X] T072 [US6] Add `POST /api/dataConnections.delete` in `server/routes/api/dataConnections/dataConnections.ts`. It is an admin-only soft delete that keeps `connectionId` on tables, sets `deletedAt` and records `dataConnections.delete` (FR-006, FR-054)
- [X] T073 [US6] Add `POST /api/dataConnections.test` in `server/routes/api/dataConnections/dataConnections.ts`. It sends a `GET` to the base URL with the connection's sign-in applied, uses the same timeout, size cap and private-address rule, and returns `{ status, durationMs }` only (FR-003, contracts/api.md)
- [X] T074 [US6] Add `POST /api/dataConnections.reachInternal` in `server/routes/api/dataConnections/dataConnections.ts`. It is admin-only, sets `TeamPreference.DataTablesReachInternal`, and records `dataConnections.reachInternal.update` (FR-050, FR-054)
- [X] T075 [US6] Resolve the default of **Reach internal services** at read time in `server/models/Team.ts` or a helper beside it: `env.isCloudHosted` gives off, self-hosted gives on, and an explicit stored value overrides both (FR-050, US6 scenario 6)
- [X] T076 [US6] Add the event names `dataConnections.create`, `dataConnections.update`, `dataConnections.delete` and `dataConnections.reachInternal.update` to the `Event` union in `server/types.ts` (FR-054)
- [X] T077 [US6] Create a cron-style `CronTask` in `server/queues/tasks/DataTablesResultExpiryTask.ts` that sets `deletedAt` on results of deleted connections 30 days after deletion, and removes the result rows from view (FR-006, edge case "Connection deleted")
- [X] T078 [US6] Show a "Source removed" placeholder with the last result for 30 days in `DataTableView.tsx`, and "Data tables are turned off" when the flag is off (FR-006, FR-056)
- [X] T079 [US6] Create `app/scenes/Settings/Data.tsx`: the connection list for all members (name, type, creator, availability), and for admins the create, edit, replace-secret, test and delete controls and the **Reach internal services** toggle. The saved secret is never shown (FR-005, FR-044, SC-007)
- [X] T080 [US6] Add the **Data** entry to the Settings navigation (locate the Settings menu config under `app/scenes/Settings/` or `app/menus/` before editing) and route it to `Data.tsx`
- [X] T081 [US6] Create `app/stores/DataConnectionsStore.ts` admin actions (create, update, delete, test, reachInternal) through `CoalescedFetch` or direct RPC calls, keeping business logic in the store (AGENTS.md MobX rules)

**Checkpoint**: User Stories 1 to 6 should be independently functional

---

## Phase 9: User Story 7 - Shared page visitors and exports show the latest result (Priority: P3)

**Goal**: Public shares show the latest result with an "Updated N minutes ago" label and never call a source. HTML, Markdown and PDF exports contain static tables. JSON export keeps the configuration.

**Independent Test**: Publish a document with a live table, open the share as an anonymous visitor, confirm the latest result and label without any refresh control, then export as HTML and as JSON and confirm the static result and the preserved configuration.

### Implementation for User Story 7

- [X] T082 [US7] Add the share-scoped variant of `dataTables.results` (`shareId`) in `server/routes/api/dataTables/dataTables.ts`. It returns stored results only, never queues a refresh, and returns "Data not loaded yet" for a table with no result (FR-034, FR-035, contracts/api.md)
- [X] T083 [US7] Add a share mode to `shared/editor/components/DataTableView.tsx` that shows the result and the "Updated N minutes ago" label and no controls (FR-034, US7 scenario 1)
- [X] T084 [US7] Replace each `dataTable` node with a static `table` built from its latest result, with a caption of "Updated N minutes ago" or "Data not loaded yet", in the HTML, PDF and Markdown export transform in `server/models/helpers/DocumentHelper.tsx` (FR-036, contracts/document-node.md Export contract)
- [X] T085 [US7] Add the Markdown serializer to `shared/editor/nodes/DataTable.tsx`. It writes the leading blank line separately from the block opener, so list and blockquote prefixes apply to the opener (AGENTS.md block serializer rule), and verify parse, serialize, parse equality inside lists and blockquotes, including after empty paragraphs
- [X] T086 [US7] Make Markdown import in `server/models/helpers/ProsemirrorHelper.tsx` produce static tables only, without configuration (FR-037)
- [X] T087 [US7] Keep the full `dataTable` attributes in the JSON export and make the JSON import restore a live table that resumes refreshing, in `server/models/helpers/DocumentHelper.tsx` (FR-037)
- [X] T088 [US7] Confirm that no export, HTML caption or share payload contains a secret, query-string secret or `requestSnapshot` value beyond the masked result (FR-042, SC-007)

**Checkpoint**: User Stories 1 to 7 should be independently functional

---

## Phase 10: User Story 8 - Each reader sees their own rows (Priority: P3)

**Goal**: With **Send reader identity** on, each request carries the viewing reader's email and user id, and each reader sees only their own result.

**Independent Test**: Create a connection with **Send reader identity** on, view the same table as two members, and confirm that each sees a different result. Confirm an anonymous share visitor sees no identity-based rows.

### Implementation for User Story 8

- [X] T089 [US8] Add the identity headers `X-Outline-Reader-Email` and `X-Outline-Reader-Id` to the outbound request in `server/utils/dataTables/request.ts` when the connection's `sendReaderIdentity` is on (FR-004, decision D-1)
- [X] T090 [US8] Include the reader's user id in `requestHash` for identity-dependent requests, and set `DataTableResult.identityUserId` when storing such a result in `server/commands/dataTableRefresh.ts` (FR-023, FR-049, data-model.md: DataTableResult.identityUserId)
- [X] T091 [US8] Return identity-dependent results only to their reader in `dataTables.results` and `dataTables.preview`, and return `identityRequired` with "Data not loaded yet" to anonymous share visitors (FR-049, US8 scenarios 2 and 3)
- [X] T092 [US8] Exclude identity-dependent results from `DataTablesRefreshCronTask` so the background refresh covers shared results only, and refresh identity results when a reader views them (decision D-4, FR-025)

**Checkpoint**: User Stories 1 to 8 should be independently functional

---

## Phase 11: User Story 9 - Access ends cleanly when people leave (Priority: P3)

**Goal**: When a member is suspended or removed, no request uses their Google account. Their Sheets tables keep the last result for readers and appear under **Needs a new owner** until an admin reassigns them.

**Independent Test**: Suspend the author of a Sheets table, confirm no further requests use that author's Google account, confirm readers still see the last result, and confirm the table is listed under **Needs a new owner** until an admin reassigns it.

### Implementation for User Story 9

- [X] T093 [US9] Mark `DataTable.authorLost = true` for the Sheets tables of a suspended member in `server/queues/processors/UserSuspendedProcessor.ts` (FR-052, data-model.md: DataTable.authorLost)
- [X] T094 [US9] Mark the Sheets tables of a removed member in `server/queues/processors/UserDeletedProcessor.ts` in the same way (FR-052)
- [X] T095 [US9] In `server/commands/dataTableRefresh.ts`, skip any table with `authorLost` and check at the time of the request that the author is still active with a valid Sheets grant, so no request is sent with that account after removal takes effect (FR-052, SC-009)
- [X] T096 [US9] Mark sheet tables as needing a reconnect when the author's grant is removed through `POST /auth/google.sheets.disconnect` (T052), and surface the prompt to editors only (FR-033)
- [X] T097 [US9] Add `POST /api/dataTables.orphaned` in `server/routes/api/dataTables/dataTables.ts` (admin-only) returning the tables with `authorLost = true` with document title and author name (contracts/api.md, FR-053)
- [X] T098 [US9] Create `server/commands/dataTableReassignAuthor.ts` that runs in one transaction per table, loads the index row under a row lock, sets `authorId` and clears `authorLost`, and updates the node's author attribute in the document through the collaborative state (`DocumentHelper.applyToState`, AGENTS.md)
- [X] T099 [US9] Add `POST /api/dataTables.reassign` in `server/routes/api/dataTables/dataTables.ts` (admin-only). It runs `dataTableReassignAuthor` for each `tableId` and returns `{ updated, failed: { tableId, reason }[] }` (FR-053, contracts/api.md)
- [X] T100 [US9] Add the **Needs a new owner** section to `app/scenes/Settings/Data.tsx` with multi-select and a bulk reassign action through `DataConnectionsStore` or a new `app/stores/DataTablesStore.ts` (FR-053, US9 scenario 3)

**Checkpoint**: All user stories should now be independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Improvements and checks that affect multiple user stories

- [X] T101 Add co-located Vitest unit tests for `server/utils/dataTables/requestHash.ts`, `request.ts` (masking and host rule), `curl.ts`, `parse.ts` (CSV headers and JSON arrays), `fetchSource.ts` (redirect credential stripping, pagination limits, 10 MB cap, timeout) and the `DataConnection` presenter and policy, as required by AGENTS.md and research.md R-12. Use `server/test` helpers and `__mocks__`, with `// @vitest-isolate true` where `vi.mock` is used
- [X] T102 [P] Add a round-trip test for the `dataTable` node in `shared/editor/nodes/DataTable.test.ts` covering parse, serialize and parse again inside lists and blockquotes
- [X] T103 Audit logs, error reports and exports for secret leakage: confirm error-report extras are sanitized as a whole object and that no snapshot or cURL output carries a secret (FR-042, FR-055, AGENTS.md logging rule)
- [X] T104 Review the Sheets authorship risk recorded in spec.md Assumptions with the author-guard in T056 and the offboarding rules in Phase 11 (security review before the design-partner beta)
- [X] T105 Add JSDoc to every exported function and class in the new `server/utils/dataTables/`, `server/commands/dataTable*.ts`, `server/models/DataConnection.ts`, `DataTableResult.ts` and `DataTable.ts` files (AGENTS.md documentation rules)
- [X] T106 Run `yarn lint`, `yarn format` and `yarn tsc`, and fix every issue in the new files
- [X] T107 Run the `quickstart.md` validation with the `verify-outline` skill: insert from a connection, reader view, share, export and the inspector
- [X] T108 Confirm no translation strings were added by hand and that UI strings use US English with full sentences (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational.
  - US1 and US2 (both P1) form the MVP and should be done first, US1 before US2.
  - US3 and US4 depend on US1's preview and insert flow. US5 depends on US1 and US2.
  - US6 can run in parallel with US1 to US5 once Foundational is done, but US1 needs connection listing (T028).
  - US7 depends on US2 (results) and US5 (menus). US8 depends on US1 and US6. US9 depends on US4 (Sheets) and US6.
- **Polish (Phase 12)**: Depends on the stories that are in scope.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies.
- **US2 (P1)**: Starts after US1 (uses the results route from T035).
- **US3 (P2)**: Starts after US1 (reuses the insert dialog).
- **US4 (P2)**: Starts after US1 (dialog) and after the Google plugin changes in T050 to T052.
- **US5 (P2)**: Starts after US1 and US2 (uses the table view and results).
- **US6 (P2)**: Starts after Foundational. Its list route T028 is needed by US1, so do T028 first.
- **US7 (P3)**: Starts after US2 and US5.
- **US8 (P3)**: Starts after US1 and US6.
- **US9 (P3)**: Starts after US4 and US6.

### Within Each User Story

- Routes and commands before the UI that calls them
- Shared node and view before the dialog and the menu
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup T001 to T004 can run in parallel.
- Within Foundational: models T009 to T011, helpers T013 to T016, T018, policies and presenters T021 to T023 and route skeletons T024 and T025 can run in parallel, after the migrations (T005 to T008) and model registration (T012).
- In US1: T030, T031 and T034 can run in parallel after T028 and T029.
- US3 and US4 can be worked on in parallel after US1, but both touch `DataTableInsertDialog.tsx`, so merge them carefully.
- US6 can be worked on in parallel with US2 to US5 by a different developer.

---

## Parallel Example: User Story 1

```bash
# After the foundation is ready, launch these together:
Task: "Add dataConnections.list in server/routes/api/dataConnections/dataConnections.ts"   # T028
Task: "Create app/models/DataConnection.ts and app/stores/DataConnectionsStore.ts"        # T030
Task: "Create shared/editor/commands/insertDataTable.ts"                                  # T031
Task: "Create shared/editor/components/DataTableView.tsx"                                 # T034
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: insert a table from a connection and confirm the secret is not visible anywhere
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: editor inserts from a connection (MVP)
3. US2: readers see fresh data (P1 complete, feature usable)
4. US3, US4: quick link and Google Sheets sources
5. US5, US6: inspector and admin governance (P2 complete)
6. US7, US8, US9: shares, exports, identity and offboarding (P3)
7. Polish

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps each task to its user story for traceability
- Each user story should be independently completable and testable
- Decisions D-1 to D-5 above were made without a reviewer and should be confirmed
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
