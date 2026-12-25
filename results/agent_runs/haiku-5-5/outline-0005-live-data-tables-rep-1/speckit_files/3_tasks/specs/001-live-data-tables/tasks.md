# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/data-tables-api.md, quickstart.md

**Tests**: Included as collocated Vitest unit tests for utilities and business logic, as AGENTS.md requires, and as the plan's Testing section and quickstart.md assume. The spec does not ask for test-first development, so tests are not gated on failing first.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, then P2, then P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US7, matching spec.md)
- Paths are repository-relative. Citations use `data-model.md` with the exact `Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Close the open verification items from research.md and add the small shared pieces every later task uses.

- [ ] T001 Verify whether `allowPrivateIPAddress: true` in `server/utils/requestFilteringAgent/index.ts` and `server/utils/fetch.ts` already allows loopback or link-local targets (research verification item 1). Record the result in the PR description. If loopback is allowed, T022 must land before any source call.
- [ ] T002 [P] Verify that `server/models/IntegrationAuthentication.ts` can hold one row per user for the Google Sheets service (research verification item 2). If it cannot, add the needed model change before T082.
- [ ] T003 [P] Confirm the document download permission name in `server/policies/document.ts` for the CSV download route (research verification item 3). T051 uses this name.
- [ ] T004 [P] Confirm the `shares.info` response shape under `server/routes/api/shares/` before T078 adds `dataTableResults` (research verification item 4).
- [ ] T005 [P] Add `DATA_TABLES_ENABLED` (boolean, default `false`) to `server/env.ts`, using the existing environment parsing pattern (FR-051, research 10).
- [ ] T006 [P] Add a `TwentyPerMinute` strategy to `RateLimiterStrategy` in `server/utils/RateLimiter.ts`. It must allow exactly 20 requests per minute, not reuse `TwentyFivePerMinute` (FR-017, research 12).
- [ ] T007 [P] Create `shared/types/dataTables.ts` with the source type union (`connection`, `link`, `sheets`), the refresh interval union (`5m`, `15m`, `1h`, `6h`, `1d`, `manual`), the column type `{ key, label }`, and the result view state union (`loaded`, `not_loaded`, `source_removed`, `source_unavailable`, `turned_off`, `reconnect_google`, `needs_owner`, `not_available_on_shares`, `error`) (data-model.md §4, §5).
- [ ] T008 [P] Add a Google Sheets value to the integration service type in `shared/types/integrations.ts` (research 9).
- [ ] T009 [P] Add `dataTablesReachInternal` to `TeamPreference` in `shared/types/team.ts` (research 11).

**Checkpoint**: Verification items resolved and recorded. Shared types and config keys exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the SSRF-safe fetch path, parsers, cache keys, inspector masking, policies, the refresher, and the editor block. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Database

- [ ] T010 Generate the migration with `yarn sequelize migration:create --name=add-data-tables` and create table `data_connections` in it. Columns and constraints: `DataConnection.name` (required, trimmed, 1 to 255 characters), `DataConnection.baseUrl` (required), `DataConnection.authType` (enum of `none`, `bearer`, `apiKeyHeader`, `apiKeyQuery`, `basic`), `DataConnection.authKeyName` (nullable), `DataConnection.secret` (encrypted storage), `DataConnection.sendReaderIdentity` (default `false`), `DataConnection.allCollections` (default `false`), `createdById`, `updatedById` (nullable), `deletedAt` (nullable, paranoid), timestamps, and an index on `teamId`. Source: `data-model.md` §1.
- [ ] T011 In the same migration, create table `data_connection_collections` with `DataConnectionCollection.dataConnectionId` (foreign key, `ON DELETE CASCADE`), `DataConnectionCollection.collectionId` (foreign key to `collections`), a unique index on the pair, and an index on `collectionId`. Source: `data-model.md` §2.
- [ ] T012 In the same migration, create table `data_table_results` with `DataTableResult.cacheKey` (unique), `teamId` (indexed), `sourceType`, `request`, `readerId`, `authorId`, `connectionId`, `status`, `rows`, `columns`, `totalRows`, `truncated`, `fetchedAt`, `lastAttemptAt`, `errorMessage`, `lastViewedAt`, `inspect`, timestamps, and a new `refreshInterval` column (see Notes). Add a partial index on `lastViewedAt` only if the EXPLAIN check in T100 requires it. Source: `data-model.md` §3.
- [ ] T013 Run `yarn db:migrate` against a development database. Confirm the three tables and their indexes exist, and that the migration reverses cleanly (quickstart.md §1).
- [ ] T014 [P] Create `server/models/DataConnection.ts` as a paranoid model. Store `secret` with `@Encrypted` from `server/models/decorators/Encrypted.ts`. Validate `DataConnection.baseUrl` as an absolute `http` or `https` URL with a hostname (data-model.md §1). Require `DataConnection.authKeyName` for `apiKeyHeader`, `apiKeyQuery`, and `basic`. Add JSDoc to exported members.
- [ ] T015 [P] Create `server/models/DataConnectionCollection.ts` for the join table. Cite `DataConnectionCollection.dataConnectionId` and `DataConnectionCollection.collectionId` from data-model.md §2.
- [ ] T016 [P] Create `server/models/DataTableResult.ts`. Cite `DataTableResult.cacheKey` (unique), `DataTableResult.sourceType`, `DataTableResult.status`, and `DataTableResult.rows` (at most 5,000 rows, data-model.md §3). Add the invariant that a result never stores a secret value (SC-008).
- [ ] T017 Register the three new models wherever the server registers existing models. Check `server/storage/database.ts` first.
- [ ] T018 Add a design-partner `TeamFlag` value in `server/models/Team.ts` (FR-052, research 10). Make `dataTablesReachInternal` default to `true` for self-hosted and `false` for cloud, using `isCloudHosted` from `server/env.ts` (FR-043, research 11).
- [ ] T019 Add the activity event names `team.dataTablesReachInternal`, `dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataTables.takeOwnership`, and `dataTables.reassignOwner` to the `Event` union in `server/types.ts` (FR-029, FR-049, research 13).

### Parsing and fetch

- [ ] T020 [P] Create `server/utils/csv.ts`, an RFC 4180 parser that takes the first row as headers and enforces the 5,000-row cap during parsing (FR-012, FR-013). It must reject input with no header row. Add `server/utils/csv.test.ts`.
- [ ] T021 [P] Create `server/utils/jsonPath.ts`, a restricted resolver for dotted keys and numeric indexes such as `$.data.rows` and `$.items[0].list` (FR-012, research 8). Add `server/utils/jsonPath.test.ts`.
- [ ] T022 Add an option to `server/utils/requestFilteringAgent/index.ts` that allows private ranges but always refuses loopback and link-local addresses, including `169.254.0.0/16` and cloud metadata addresses (FR-044, research 6). Pass it through `server/utils/fetch.ts`. Trusted IdP options must not be reused. Depends on T001. Add tests beside the agent.
- [ ] T023 Create `server/services/dataTables/fetchSource.ts`, part 1 (single request). Build the request from the connection base URL and path (FR-009). Inject credentials according to `DataConnection.authType`. Add a 15-second timeout, and count bytes while streaming so the request aborts past 10 MB (FR-014, AGENTS.md). Use `redirect: "manual"` with at most 5 hops, re-checking scheme and host at each hop (FR-010). Attach credentials only to the connection's base host (FR-011). Use the private-address allowance only when `dataTablesReachInternal` is on (FR-045). Return status, headers, a 64 KB body preview, sizes, and timing.
- [ ] T024 Extend `server/services/dataTables/fetchSource.ts`, part 2 (pagination). Follow `Link` `rel="next"` headers and body next-link paths. Stop at 20 pages or 5,000 rows, whichever comes first (FR-010, FR-013). A next link to another host stops pagination and sets a "results may be incomplete" notice (FR-011).
- [ ] T025 Add `server/services/dataTables/fetchSource.test.ts`. Mock sources in the repository `mocks/` folder for JSON, CSV, Link pagination, oversize bodies, timeouts, and redirects to another host. Assert that credentials are never sent to another host and that reading stops at the byte limit.

### Keys, masking, gates, and policies

- [ ] T026 Create `server/services/dataTables/resolveRequest.ts`. It normalizes block attributes into a request spec and computes the SHA-256 `DataTableResult.cacheKey` over team, source type, connection, base-relative path, selector, link or spreadsheet and range, author when the source is Sheets, and reader when identity is sent (FR-021, FR-024, FR-025). Columns, labels, and `DataTable.refreshInterval` are excluded. Cite `DataTable.connectionId`, `DataTable.path`, `DataTable.url`, `DataTable.spreadsheetId`, `DataTable.range`, `DataTable.authorId`, and `DataTable.selector` from data-model.md §4. Add `resolveRequest.test.ts`: two documents with the same request share a key, a label change does not change the key, and a different reader changes it.
- [ ] T027 Create `server/services/dataTables/maskInspect.ts`. It masks every credential value (bearer token, header value, query key value, and password) at write time, including in the full URL (FR-038, research 14). It builds the cURL string only from the masked record, with the placeholder `<DATA_CONNECTION_SECRET>`. Cite `DataTableResult.inspect` (data-model.md §3). Add `maskInspect.test.ts` covering nested query keys, header names, and basic auth.
- [ ] T028 Create `server/services/dataTables/featureGate.ts`. It returns the `turned_off` state when `DATA_TABLES_ENABLED` is off or the team lacks the beta `TeamFlag` (FR-051, FR-052). Add a unit test.
- [ ] T029 Create `server/policies/dataConnection.ts` (any member may list, only admins may read, edit, delete, or test) and `server/policies/dataTable.ts` (editors may insert, refresh, inspect, take ownership, or download under the T003 check; readers may read results). Register both in `server/policies/index.ts` (FR-005, FR-041, FR-042).

### Refresh engine and cron

- [ ] T030 Create `server/commands/dataTableRefresher.ts`. Take a per-`cacheKey` lock with `MutexLock` on `Redis.ephemeralClient`, so concurrent callers share one in-flight outcome (FR-021, research 4). Build the request through `resolveRequest`, fetch through `fetchSource`, parse with `csv` or `jsonPath`, then store the outcome. On success, set `DataTableResult.rows`, `columns`, `totalRows`, `truncated`, `fetchedAt`, `status` `ok`, and clear `errorMessage`. On failure, keep the last good rows and set `status` `error`, `errorMessage`, and `lastAttemptAt` (FR-023). Store the masked inspect record. Upsert on `cacheKey` and handle conflicts. Add `dataTableRefresher.test.ts`: two concurrent refreshes make one source call, and a failure keeps the last rows.
- [ ] T031 Add `TaskInterval.FiveMinutes` to `server/queues/tasks/base/CronTask.ts` and schedule it beside the existing day and hour intervals in `server/services/cron.ts` (FR-022, research 5).

### Editor block

- [ ] T032 Create `shared/editor/nodes/DataTable.tsx`, an atom `ReactNode` block named `dataTable`. Its attributes are `DataTable.id`, `DataTable.sourceType`, `DataTable.connectionId`, `DataTable.path`, `DataTable.url`, `DataTable.spreadsheetId`, `DataTable.range`, `DataTable.authorId`, `DataTable.selector`, `DataTable.columns`, and `DataTable.refreshInterval`, with `DataTable.refreshInterval` defaulting to `1h` (data-model.md §4). Register it in `shared/editor/nodes/index.ts` and in `server/editor/index.ts` (research 1).
- [ ] T033 In `shared/editor/nodes/DataTable.tsx`, assign a UUID to `DataTable.id` on insert and repair a missing id with `RepairPlugin` from `shared/editor/plugins/RepairPlugin.ts`, using `needsRepair: !node.attrs.id` (research 2, AGENTS.md). Add `shared/editor/nodes/DataTable.test.ts`: a missing id is repaired, and a remote change is not written back.
- [ ] T034 In `shared/editor/nodes/DataTable.tsx`, implement `toMarkdown` as a short paragraph placeholder. Write the leading blank line separately from the block opener (AGENTS.md). Add parse, serialize, parse tests inside lists, inside blockquotes, and after empty paragraphs in `shared/editor/nodes/DataTable.test.ts` (research 16).

**Checkpoint**: Foundation ready. Schema, the fetch and parse path, keys, masking, policies, refresher, and the editor block exist and are unit-tested. User stories can now start.

---

## Phase 3: User Story 1 - Admin connects a source once (Priority: P1) 🎯 MVP

**Goal**: Admins create, edit, test, and delete connections. Members see the list without secrets. Admins control **Reach internal services**.

**Independent Test**: As an admin, create a connection with a bearer token, run Test, save, then confirm members see the connection and no one can read the secret back (quickstart.md §2).

### Commands and tests for User Story 1

- [ ] T035 [P] [US1] Create `server/commands/dataConnectionCreator.ts`. Validate `DataConnection.baseUrl` and refuse other schemes with a message that names `http` and `https` (FR-001, data-model.md §1). Require `DataConnection.secret` when `DataConnection.authType` is not `none`, and require `DataConnection.authKeyName` for `apiKeyHeader`, `apiKeyQuery`, and `basic`. Write `DataConnectionCollection` rows in a transaction when `DataConnection.allCollections` is false (data-model.md §2). Record `dataConnections.create` through `Event.createFromContext`. Add JSDoc. Add `dataConnectionCreator.test.ts`.
- [ ] T036 [P] [US1] Create `server/commands/dataConnectionUpdater.ts`. An empty `DataConnection.secret` keeps the stored value, and a non-empty one replaces it without reading the old value (FR-002, data-model.md §1). Apply the same scheme and `authKeyName` checks. Record `dataConnections.update`. Add `dataConnectionUpdater.test.ts`, which reloads the model from the database to verify persistence, not the in-memory instance (AGENTS.md).
- [ ] T037 [P] [US1] Create `server/commands/dataConnectionDeleter.ts`. Soft-delete by setting `DataConnection.deletedAt` in a transaction (FR-006, data-model.md §1). Record `dataConnections.delete`. Results are kept and cleaned up later in T072. Add a unit test.
- [ ] T038 [P] [US1] Create `server/presenters/dataConnection.ts`. The summary contains `id`, `name`, `authType`, the creator's name, `allCollections`, and `collectionIds`. The admin view adds `baseUrl`, `authKeyName`, `sendReaderIdentity`, and `hasSecret`. It must never include `secret` or anything derived from it (FR-002, FR-005). Add `dataConnection.test.ts`, which checks that no secret key appears.

### Routes for User Story 1

- [ ] T039 [US1] Add routes `dataConnections.list` (any team member) and `dataConnections.info` (admin only, 403 otherwise) under `server/routes/api/dataConnections/`. Use validation middleware and thin route handlers (FR-005).
- [ ] T040 [US1] Add routes `dataConnections.create`, `dataConnections.update`, and `dataConnections.delete` under `server/routes/api/dataConnections/`. Admin only. Use `defaultRateLimiter` on create (contract).
- [ ] T041 [US1] Add route `dataConnections.test` under `server/routes/api/dataConnections/`. Admin only and rate limited. It sends one request to the base address through `fetchSource`, saves nothing, and returns `{ status, reachable, durationMs, message? }`. If `id` is given and `secret` is omitted, it uses the stored secret without returning it (FR-003).
- [ ] T042 [US1] Extend the existing team update command, located under `server/commands/`, so `dataTablesReachInternal` is changeable only by admins. Record `team.dataTablesReachInternal` with the actor and workspace (FR-043, FR-049). Add an admin-only test.

### Client for User Story 1

- [ ] T043 [P] [US1] Create the MobX model `app/models/DataConnection.ts` without any secret field, and `app/stores/DataConnectionsStore.ts` for list and CRUD calls (AGENTS.md MobX rules).
- [ ] T044 [US1] Create `app/scenes/Settings/Data.tsx`. Members see name, type, creator, and availability. Admins get create, edit, and delete. The secret field shows "A secret is set" with a replace action and never the value. The admin form includes a Test button and the **Reach internal services** toggle (FR-005, FR-043). Use `handle` prefixes and semantic form markup.
- [ ] T045 [US1] Register the Settings → Data route and add the entry in `app/hooks/useSettingsConfig.ts`, visible to admins and members. Show the save error that names the allowed schemes. Test does not save, and Save is the only action that persists (spec US1 scenarios 1 and 4).

**Checkpoint**: User Story 1 works on its own. Admins can create and test connections, and members see the list with no secrets (quickstart.md §2).

---

## Phase 4: User Story 2 - Editor adds a table from a connection and readers see live data (Priority: P1)

**Goal**: An editor inserts a connection table with a live preview. Readers see stored rows immediately and can sort them locally and download CSV when their role allows it.

**Independent Test**: Insert a table from a connection. Confirm the preview and the inserted table show the same rows. Open the document as a viewer and confirm the rows are visible and sortable without saving the sort (quickstart.md §3).

**Dependencies**: Needs User Story 1's connection commands.

### Tests and services for User Story 2

- [ ] T046 [P] [US2] Create `server/services/dataTables/availability.ts`. It lists the connections available in a document's collection. A document outside any collection can use only connections with `DataConnection.allCollections` set (spec assumptions). Use `DataConnectionCollection.collectionId` for the lookup. A connection from another workspace returns `source_unavailable` and reveals no name or address (edge case). Add `availability.test.ts`.
- [ ] T047 [P] [US2] Create `server/presenters/dataTableResult.ts`. It builds the result view from data-model.md §5: `state`, `ageMinutes` from `DataTableResult.fetchedAt`, rows limited to the configured columns with their labels (FR-019), a notice from `truncated`, `status`, and `errorMessage` (errors shown to editors only), and `inspectAvailable` from edit permission (FR-040). It maps `turned_off`, `source_removed`, and `source_unavailable` states. Add `dataTableResult.test.ts`, which covers each state and checks that unlisted columns never appear.
- [ ] T048 [US2] Add route `dataTables.preview` under `server/routes/api/dataTables/`. Editors, or members who can insert into the collection, may call it. Apply the `TwentyPerMinute` rate limiter (FR-017). Check availability (403 when the connection is not available in the collection). Run `fetchSource` and parse, then return the first 50 rows, columns, `totalRows`, `truncated`, `status`, `durationMs`, `sizeBytes`, and `inspect`. Store nothing unless the request matches an existing key. Map private-address refusals to 422 with the FR-045 message, and map parse errors to 422 (contract).
- [ ] T049 [US2] Add route `dataTables.result` under `server/routes/api/dataTables/`. It finds the `dataTable` block by `blockId` in the document content and checks read access. It returns the stored result and never waits for the source (FR-020). It updates `DataTableResult.lastViewedAt`, throttled to once per five minutes (data-model.md §3). If the result is older than its interval, it enqueues one refresh task, non-fatally. It returns `state` `turned_off` through `featureGate` instead of an HTTP error (FR-051).
- [ ] T050 [US2] Add route `dataTables.refresh` under `server/routes/api/dataTables/`. Editors only, with the `TwentyPerMinute` rate limiter. It calls `dataTableRefresher`, waits for an in-flight outcome for the same key, and returns the view. On error it returns the kept last good rows (FR-017, FR-021, FR-023).
- [ ] T051 [US2] Add route `dataTables.download` under `server/routes/api/dataTables/`. It requires the document download permission found in T003. It returns `text/csv` with only the configured columns and their renamed headers, escapes CSV values, and returns 403 when the role may not download (FR-019). Add `download.test.ts`, which checks that unchosen fields never appear.

### Editor UI for User Story 2

- [ ] T052 [US2] Add a "Data table" entry to the slash menu in `app/editor/menus/block.tsx`. The "From a connection" option is wired here. The other sources are added in User Stories 3 and 6.
- [ ] T053 [P] [US2] Create `app/stores/DataTablesStore.ts`. It holds result views and refresh calls, using `KeyedCoalescedFetch` keyed by block id, not an `isFetching` guard (AGENTS.md MobX). Create the view model `app/models/DataTableResult.ts`.
- [ ] T054 [US2] Create `app/editor/components/DataTable/SourcePicker.tsx`. It lists only the connections available in the document's collection, using the availability result from the server (FR-041).
- [ ] T055 [US2] Create `app/editor/components/DataTable/InsertDialog.tsx` for the connection flow. Include the path input (`DataTable.path`), the JSON array selector such as `$.data.rows` (`DataTable.selector`), and the CSV header case. Show a live preview of the first 50 rows from the preview route. Include the refresh interval selector with a default of `1h` (`DataTable.refreshInterval`). On insert, create the node with a `DataTable.connectionId` and a `DataTable.id`.
- [ ] T056 [P] [US2] Create `app/editor/components/DataTable/ColumnEditor.tsx` and a `columns.ts` utility. Column keys must be non-empty and unique (`DataTable.columns`, data-model.md §4). Labels are editable. Add `columns.test.ts`.
- [ ] T057 [US2] Create `app/editor/components/DataTable/DataTableView.tsx`, the node view. It shows the stored result with an "Updated N minutes ago" label. Sorting is local to the view and resets to the stored order. Rows are virtualised for up to 5,000 rows. It has an accessible table with `aria-sort`, a CSV download button shown only when permitted, styled-components, and `React.memo`. It reads no `useLocation`.
- [ ] T058 [US2] Register the data table node view in `app/editor/index.tsx` through the existing `createNodeViews` path.

**Checkpoint**: User Story 2 works on its own. Connection tables can be inserted, previewed, read live, sorted locally, and downloaded (quickstart.md §3).

---

## Phase 5: User Story 3 - Quick table from a public link (Priority: P2)

**Goal**: An editor inserts a table from a public CSV or JSON link with no connection and no admin.

**Independent Test**: Paste a public CSV link, preview, insert, and confirm a reader sees the rows. Paste an `ftp://` link and confirm the preview is refused (quickstart.md §4).

**Dependencies**: Uses the shared preview, result, refresh, and view from User Story 2.

- [ ] T059 [US3] Validate `DataTable.url` in the preview route (T048) and in the refresher path. It must be an absolute `http` or `https` URL. Otherwise return 400 with a message that the link must be a web address (US3 scenario 2, data-model.md §4). Add `preview.test.ts` covering this case.
- [ ] T060 [P] [US3] Add tests in `server/commands/dataTableRefresher.test.ts`. A link table sends no credentials. Two documents with the same link share one `DataTableResult.cacheKey` and one fetch (FR-021).
- [ ] T061 [US3] Add the "From a link" tab to `app/editor/components/DataTable/InsertDialog.tsx`. Include a URL input with a validation message, a preview, column selection, and insert with `DataTable.sourceType` set to `link` and `DataTable.url` set to the link. It needs no connection and no admin (FR-041).
- [ ] T062 [US3] Make the result route (T049) load link tables without a connection and without availability checks (FR-008). Add a test that moving a document between collections does not stop a link or connection table from loading.

**Checkpoint**: User Story 3 works on its own (quickstart.md §4).

---

## Phase 6: User Story 4 - Editor diagnoses and fixes a broken or wrong table (Priority: P2)

**Goal**: Editors inspect the last request, response, and parse result, copy a masked cURL command, and fix the table. Viewers never see Inspect.

**Independent Test**: Give a table a wrong path. Open Inspect, confirm the full URL, headers, status, and body are shown with the token masked. Copy as cURL, correct the path, refresh, and confirm the rows appear (quickstart.md §5).

**Dependencies**: Uses `maskInspect` (T027) and the refresher (T030).

- [ ] T063 [US4] Add route `dataTables.inspect` under `server/routes/api/dataTables/`. Editors only, so viewers and shared-page visitors get 403 (FR-040). Accept `{ documentId, blockId }`, which returns the stored masked `DataTableResult.inspect`, or `{ preview }`, which runs a preview fetch and returns its record (FR-039). The response includes method, masked URL, masked headers, status, `durationMs`, response headers, the 64 KB body preview, the parse result, and `fetchedAt` (FR-037). Add `inspect.test.ts`, which checks that the bearer token never appears in the output.
- [ ] T064 [US4] Add route `dataTables.curl` under `server/routes/api/dataTables/`. Editors only. Build the command from the masked record through `maskInspect`, using the placeholder `<DATA_CONNECTION_SECRET>` (FR-038). Add a test.
- [ ] T065 [US4] Create `app/editor/components/DataTable/InspectPanel.tsx`. It shows the method, full URL, headers, status, timing, response headers, body preview, and parse result, with a Copy as cURL button. Use `role="dialog"` with a label.
- [ ] T066 [US4] Create `app/editor/components/DataTable/DataTableMenu.tsx`. It offers Refresh now, Inspect, and Copy as cURL to editors only, not to viewers or shared-page visitors (FR-040).
- [ ] T067 [US4] In `app/editor/components/DataTable/InsertDialog.tsx`, add an Inspect button for the preview request, so the editor can inspect before inserting (FR-039).
- [ ] T068 [US4] Add `inspect.test.ts` coverage that after a refresh, the stored inspect record shows the new request (US4 scenario 3).

**Checkpoint**: User Story 4 works on its own (quickstart.md §5).

---

## Phase 7: User Story 5 - Tables stay fresh without hammering sources (Priority: P2)

**Goal**: Results refresh on their chosen interval, readers never wait for a source, one source request serves all documents in an interval, and a failed refresh keeps the last good result.

**Independent Test**: Put one request into three documents, read them with several readers, and count the source's requests over one interval (quickstart.md §6).

**Dependencies**: Uses the refresher (T030) and the result route (T049).

- [ ] T069 [US5] Store the interval on the result. Set `DataTableResult.refreshInterval` from the referencing block whenever a read or a refresh runs (see Notes). Create `server/services/dataTables/isDue.ts`, which decides whether a result is due. `manual` results never refresh in the background. Add `isDue.test.ts`.
- [ ] T070 [US5] Create `server/queues/tasks/DataTableScheduleTask.ts`, a `CronTask` on `TaskInterval.FiveMinutes`. It selects due results and results with `DataTableResult.lastViewedAt` in the last 7 days (FR-022), applies a per-team cap and batched selection (plan risks), and enqueues one `DataTableRefreshTask` per `cacheKey`. Scheduling is non-fatal (AGENTS.md).
- [ ] T071 [US5] Create `server/queues/tasks/DataTableRefreshTask.ts`. It calls `dataTableRefresher` for one `cacheKey`, follows the same rules as an on-demand refresh (FR-022), and is safe to retry.
- [ ] T072 [US5] Create `server/queues/tasks/DataTableResultCleanupTask.ts` as a daily `CronTask` and schedule it with the existing day interval in `server/services/cron.ts`. It removes results whose connection was deleted more than 30 days ago (FR-006, `DataConnection.deletedAt`), and unused results not viewed for 30 days (data-model.md §3). Add a unit test.
- [ ] T073 [US5] Add tests to the result route. Reading a stale result returns it immediately and enqueues one refresh. Three readers cause one enqueue, and no source call happens in the read path (FR-020, FR-021, SC-004).
- [ ] T074 [US5] Add tests for failure handling. A failed refresh keeps the last rows and sets `DataTableResult.errorMessage` and `lastAttemptAt` (FR-023). Readers see the last good result with its age. Editors also see the error and its time (US5 scenario 6).
- [ ] T075 [US5] In `app/editor/components/DataTable/DataTableView.tsx`, show the editor-only error with its time. Add a Refresh now action with a confirmation step (US5 scenario 4).
- [ ] T076 [US5] In `app/editor/components/DataTable/DataTableView.tsx`, show "Data tables are turned off" for the `turned_off` state, and a "Source removed" placeholder that keeps the last result for a deleted connection (FR-006, FR-051).

**Checkpoint**: User Story 5 works on its own (quickstart.md §6).

---

## Phase 8: User Story 7 - Shared pages and exports show the latest data (Priority: P2)

**Goal**: Public shares, HTML, Markdown, and PDF exports show each table's latest stored result. None of these paths contacts a source. JSON export keeps configuration.

**Independent Test**: Publish a document with a stored result, open the share in a private window, export HTML and JSON, re-import the JSON, and confirm the configuration is preserved and the HTML shows the stored rows (quickstart.md §7).

**Dependencies**: Uses the result store (Foundational) and the presenter (T047).

- [ ] T077 [P] [US7] Create `server/services/dataTables/resolveStoredResults.ts`. It is a pure, single-pass resolver. It replaces each `dataTable` node with a static `table` node built from the stored rows, or a "Data not loaded yet" paragraph when no result exists. Reader-identity tables become "Not available on shared pages" or "Not available in exports". It never mutates the stored document and never calls a source (FR-032, FR-034). Add `resolveStoredResults.test.ts`, covering nested lists and blockquotes and a large table to check linear scaling.
- [ ] T078 [US7] Extend `server/commands/shareLoader.ts` so `shares.info` returns `dataTableResults` keyed by block id, using the T004 shape. The map has no inspect data and no reader rows. Reader-identity tables return `not_available_on_shares` (FR-033), and tables without a stored result return `not_loaded` (FR-032). Add a test that no source is contacted.
- [ ] T079 [US7] Wire `resolveStoredResults` into the HTML, Markdown, and PDF paths before serialization. Use `DocumentHelper` (`toStaticHTML`, `toMarkdown`) and the export tasks that call it (FR-034). Add a test that no source is contacted during export.
- [ ] T080 [US7] Ensure JSON export leaves block attributes unchanged, so an import reloads live configuration (FR-035). Add a round-trip test that the configuration survives export and import.
- [ ] T081 [US7] In `app/editor/components/DataTable/DataTableView.tsx`, add a read-only mode for shares that renders from `dataTableResults` with no API calls. Show the "Updated N minutes ago" label and no refresh, inspect, or download controls (FR-031). Test that a share visit makes no result or refresh request.

**Checkpoint**: User Story 7 works on its own (quickstart.md §7).

---

## Phase 9: User Story 6 - Google Sheets tables (Priority: P3)

**Goal**: A member connects Google read-only. Their tables read sheets with their own access. Readers without sheet access still see rows. Ownership can move through **Use my Google account** and admin bulk reassignment.

**Independent Test**: As member A, insert a Sheets table. Open the document as member B and as a viewer with no sheet access, and confirm both see the rows. Disconnect A's Google account and confirm editors see "Reconnect Google" while readers see the last result (quickstart.md §8).

**Dependencies**: Uses the refresher (T030), availability, and presenter. Requires T002 and T008.

### Google connection and fetch

- [ ] T082 [US6] Add the incremental OAuth routes `GET /auth/google/sheets` and `GET /auth/google/sheets/callback` under `plugins/google/server/`. Request `https://www.googleapis.com/auth/spreadsheets.readonly`. Store tokens encrypted through `IntegrationAuthentication` as a per-member row (research 9, T002). Leave the sign-in scopes unchanged.
- [ ] T083 [US6] Add route `integrations.googleSheets.disconnect` under `plugins/google/server/` so a member can remove their own Sheets token (FR-026).
- [ ] T084 [US6] Add a Google Sheets card with connect and disconnect actions to `app/scenes/Settings/Integrations.tsx` (FR-026).
- [ ] T085 [US6] Add a Sheets branch to `server/services/dataTables/fetchSource.ts`. Call `sheets.googleapis.com/v4/spreadsheets/{spreadsheetId}/values/{range}` with the author's token. The first row is the headers. The 5,000-row, 10 MB, and 15-second limits apply (spec assumptions). Cite `DataTable.spreadsheetId`, `DataTable.range`, and `DataTable.authorId`, and `DataTableResult.authorId` (data-model.md §3, §4).

### Ownership and offboarding

- [ ] T086 [US6] In `server/commands/dataTableRefresher.ts`, check the Sheets author before any Google call. The author must be an active member with a live Google integration (research 17). Otherwise stop with no fetch, and derive `reconnect_google` or `needs_owner` in the presenter (FR-030, FR-046). Add a test that a suspended author triggers no Google call (SC-009).
- [ ] T087 [US6] Add a test to `resolveRequest.test.ts` that Sheets results are keyed by author, so a teammate's table never reads another author's result (FR-025).
- [ ] T088 [US6] Add route `dataTables.takeOwnership` under `server/routes/api/dataTables/`. The caller must be an editor with a connected Google account, or the route returns 422 with a "Reconnect Google" message. It sets `DataTable.authorId` to the caller and records the activity (FR-029).
- [ ] T089 [US6] Add route `dataTables.reassignOwner` under `server/routes/api/dataTables/`. Admin only, acting on several documents in one call. The new author must be an active member with a connected Google account (FR-047). Record the activity.
- [ ] T090 [US6] Add the "Use my Google account" action to `app/editor/components/DataTable/DataTableMenu.tsx` (FR-029).
- [ ] T091 [US6] Ensure edits to the sheet link, range, columns, or refresh interval keep `DataTable.authorId` unchanged (FR-028). Add a test.

### Client for User Story 6

- [ ] T092 [US6] Add a "From Google Sheets" tab to `app/editor/components/DataTable/InsertDialog.tsx`. If the member has no Google connection, show the message with a link to Settings → Integrations → Google Sheets. Accept a sheet link and a range such as `KPIs!A1:H40`, and set `DataTable.authorId` to the inserting member (US6 scenario 1).
- [ ] T093 [US6] In `app/editor/components/DataTable/DataTableView.tsx`, show "Reconnect Google" to editors when the author disconnected, and "Needs a new owner" to editors and admins. Readers keep the last result (FR-030, FR-046).
- [ ] T094 [US6] In `app/scenes/Settings/Data.tsx`, add an admin action to select several "Needs a new owner" Sheets tables and reassign them in one action (FR-047).

**Checkpoint**: User Story 6 works on its own (quickstart.md §8).

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories: the operator switch, logging, secret protection, performance, and quality gates.

- [ ] T095 Confirm `DATA_TABLES_ENABLED=false` returns `turned_off` on every route, in the node view, and in shares and exports, and that the configuration stays in the document (FR-051). Add a test.
- [ ] T096 [P] Log one line per fetch in the refresher and the preview path, with table id, source type, status, duration, size, row count, and `fromStorage`. Exclude credentials and row values. Sanitize error-report extras as a whole object (AGENTS.md, FR-050).
- [ ] T097 [P] Add `server/routes/api/dataTables/secretLeak.test.ts`. Check that no secret value appears in connection info or list responses, inspect, cURL, logs, shares, or exports (SC-008).
- [ ] T098 [P] Add JSDoc to every exported function and class in the new files, with a description, lowercase `@param` and `@return` lines ending in a period, and `@throws` where needed (AGENTS.md).
- [ ] T099 [P] Confirm that new files introduce no new npm dependency (plan: no new dependency for CSV or JSONPath). Confirm that no Markdown file was created outside `specs/001-live-data-tables/`.
- [ ] T100 Run EXPLAIN on the scheduler query in `DataTableScheduleTask` and decide whether the partial index on `lastViewedAt` (data-model.md §3) is needed. Then measure SC-002 (50 ms median delta) and the 5,000-row virtualised rendering.
- [ ] T101 Run `yarn lint`, `yarn format`, and `yarn tsc`, then the targeted tests with `yarn test <file>` for each new test file. Fix every issue. Do not run the full suite unless needed.
- [ ] T102 Run the end-to-end checks in quickstart.md with the verify-outline skill. Capture screenshots and traces for each story, and record any failing step.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 gates T022. T002 gates T085 and T082.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Stories (Phases 3 to 9)**: Depend on Foundational.
- **Polish (Phase 10)**: Depends on the stories it checks.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent.
- **US2 (P1)**: Needs US1's connection commands (T035 to T037) for end-to-end testing. Its shared components are used by US3, US4, US5, US6, and US7.
- **US3 (P2)**: Uses US2's preview, result, refresh, and view.
- **US4 (P2)**: Uses `maskInspect` (Foundational) and the refresher. It can run in parallel with US3 after US2.
- **US5 (P2)**: Uses the refresher and the result route. It can run in parallel with US3 and US4 after US2.
- **US7 (P2)**: Uses the result store and presenter. It can run after US2 and US5.
- **US6 (P3)**: Uses the refresher, availability, and presenter, so it runs last.

### Within Each User Story

- Tests and services come before routes.
- Routes come before client UI.
- The story's checkpoint runs before the next story starts.

### Parallel Opportunities

- Phase 1: T002 to T009 run in parallel.
- Phase 2: T014 to T016 (models), T020 and T021 (parsers), and T026 to T029 (keys and policies) in separate files.
- US1: T035 to T038 are separate files. T043 runs with the routes.
- US2: T046, T047, T053, and T056 run in parallel.
- US5 and US7 can run in parallel once US2 is done.

---

## Parallel Example: User Story 1

```bash
# Commands in separate files:
Task: "T035 Create server/commands/dataConnectionCreator.ts"
Task: "T036 Create server/commands/dataConnectionUpdater.ts"
Task: "T037 Create server/commands/dataConnectionDeleter.ts"
Task: "T038 Create server/presenters/dataConnection.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup), including the verification items.
2. Complete Phase 2 (Foundational). It blocks everything.
3. Complete Phase 3 (US1) and Phase 4 (US2).
4. Stop and validate with quickstart.md §2 and §3.

### Incremental Delivery

1. Foundation, then US1 and US2 (MVP).
2. US3 (public links), then US4 (Inspect), then US5 (freshness).
3. US7 (shares and exports).
4. US6 (Google Sheets) last, as P3. It depends on a Google sensitive-scope check (plan risks), so it can ship behind its own gate.
5. Polish.

---

## Notes

- **Tests**: Included as collocated unit tests for utilities and business logic (AGENTS.md). The plan's Testing section and quickstart.md refer to them. The spec does not require test-first development.
- **Interval on results (decision)**: The scheduler needs each result's refresh interval, but `data-model.md` §3 does not list one. T012 adds `DataTableResult.refreshInterval`, and T069 sets it from the referencing block on each read or refresh. The cache key excludes it, so sharing is unaffected. Add the field to `data-model.md` §3 when the data model is next updated.
- **Resolver location (decision)**: `plan.md` places `resolveStoredResults.ts` in `server/services/dataTables/`. `research.md` decision 15 names `server/editor/dataTables/`. This task list follows `plan.md`.
- **Verification gates**: T001 to T004 must be resolved before the tasks they gate. If T001 shows loopback is allowed today, T022 is a blocking prerequisite.
- **Sensitive scope**: `spreadsheets.readonly` may need Google verification (plan risks). User Story 6 can ship after the other stories, behind its own gate.
- **Out of scope** (spec): writes to sources, direct database connections, charts, formulas, and joins.
