---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. SC-009, SC-010 and SC-012 are defined by testing, and the quickstart names suites that decide release. In story phases, write the test tasks first and see them fail. In Phase 2, each task includes its own colocated test.

**Organization**: Grouped by user story, in spec priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbors (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `R1` to `R21` are sections of research.md. `Entity.field` names refer to data-model.md, which holds the canonical constraints.

## Decisions made while generating tasks

1. **Phase order follows spec priority**, not the plan's delivery order. Where the two differ, the plan's rules are kept as release gates: story 7 ships with story 1, and story 8 ships no later than story 2.
2. **The internal-access rule is built in Phase 2**, including the preference's type and default, so story 1 is never without its address limits. Story 7 adds the admin control, API refusal, messages and proof.
3. **Result cleanup is in story 1**, not the plan's release phase, because story 1 already stores results and deletes connections.
4. **Sheets and personalized access are refused until their stories are built.** Phase 2 denies Sheets tables, and `sendReaderIdentity: true` is rejected by the API until story 6.

---

## Phase 1: Setup

**Purpose**: Settings, shared types and a test source

- [X] T001 [P] Add `DATA_TABLES_ENABLED` and `DATA_TABLES_INTERNAL_ACCESS_ENABLED` (both on by default, R19) to `server/env.ts`, and describe them in `.env.sample`
- [X] T002 [P] Create source, selector, status, error-code and refresh-interval types in `shared/types/dataTables.ts`, export them from `shared/types/index.ts`, and add the limits (rows, pages, bytes, redirects, timeouts, column count, label and path lengths) to `shared/validations.ts`. Use the values in data-model.md section 1 and contracts/outbound-requests.md
- [X] T003 [P] Add `TeamPreference.DataTablesInternalAccess` to `shared/types/team.ts`, with its default of true in `shared/constants.ts`
- [X] T004 [P] Create a local HTTP source for tests in `server/test/DataTableSource.ts` that returns JSON and CSV, requires each sign-in method, pages, redirects, echoes request headers in its body, varies rows by `X-Outline-User-Id`, sleeps, and counts requests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, safe requests, the access decision, the fetcher, the block, and source removal on every public path (plan phase 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T005 Generate a migration with `yarn sequelize migration:create --name=create-data-tables` in `server/migrations/`, creating `data_connections`, `data_table_results`, `data_table_grants`, `data_tables` and `data_table_requests` with every column, foreign key and index in data-model.md sections 2 to 6, and a working `down`
- [X] T006 [P] Create the paranoid model in `server/models/DataConnection.ts`, with the rules in data-model.md section 2 enforced in the model: `DataConnection.name`, `DataConnection.url`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, `DataConnection.collectionIds`, `DataConnection.settingsVersion`, `DataConnection.createdById`. Test the version increase, the secret-required rule and secret erasure on delete in `server/models/DataConnection.test.ts`
- [X] T007 [P] Create `server/models/DataTableGrant.ts` with the fields and rules in data-model.md section 3: `DataTableGrant.documentId`, `DataTableGrant.tableId`, `DataTableGrant.sourceType`, `DataTableGrant.connectionId`, `DataTableGrant.path`, `DataTableGrant.spreadsheetId`, `DataTableGrant.sheetTitle`, `DataTableGrant.startColumn`, `DataTableGrant.endColumn`, `DataTableGrant.startRow`, `DataTableGrant.endRow`, `DataTableGrant.userId`, `DataTableGrant.googleAccountId`, `DataTableGrant.sourceKey`, `DataTableGrant.revokedAt`, `DataTableGrant.revokedReason`. Add a revoke method that takes a transaction and never reactivates a row
- [X] T008 [P] Create `server/models/DataTableResult.ts` with the fields and rules in data-model.md section 5: `DataTableResult.scopeKey`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.authorId`, `DataTableResult.readerId`, `DataTableResult.payload`, `DataTableResult.rowCount`, `DataTableResult.byteSize`, `DataTableResult.fetchedAt`, `DataTableResult.lastError`, `DataTableResult.failureCount`, `DataTableResult.nextAttemptAt`, `DataTableResult.inspection`, `DataTableResult.leaseId`, `DataTableResult.leaseExpiresAt`, `DataTableResult.lastUsedAt`. Include gzip read and write of datasets, the scope key (R5), and the one-statement lease claim (R6). Test lease competition and that a failure keeps the payload in `server/models/DataTableResult.test.ts`
- [X] T009 [P] Create `server/models/DataTableRequest.ts` with the fields and rules in data-model.md section 6: `DataTableRequest.type`, `DataTableRequest.documentId`, `DataTableRequest.tableId`, `DataTableRequest.requestedById`, `DataTableRequest.assigneeId`, `DataTableRequest.spreadsheetId`, `DataTableRequest.range`, `DataTableRequest.currentSourceKey`, `DataTableRequest.status`, `DataTableRequest.respondedAt`
- [X] T010 [P] Create `server/models/DataTable.ts` with the fields in data-model.md section 4: `DataTable.documentId`, `DataTable.tableId`, `DataTable.sourceType`, `DataTable.connectionId`, `DataTable.resultId`, `DataTable.selector`, `DataTable.refreshInterval`, `DataTable.isPersonalized`, `DataTable.lastViewedAt`. `syncFromDocument` is added in T030
- [X] T011 Register the five models in `server/models/index.ts` and add builders for each to `server/test/factories.ts` (after T006 to T010)
- [X] T012 [P] Delete the five tables' rows in `server/commands/teamPermanentDeleter.ts` and cover it in `server/commands/teamPermanentDeleter.test.ts` (after T011)
- [X] T013 [P] Add `TeamFlag.DataTables` to `server/models/Team.ts`. Create `server/utils/dataTables/availability.ts` with one check for "data tables are on" (operator setting, workspace flag behind a single removable constant, workspace not suspended) and one for "internal access is on" (not cloud, operator setting, workspace preference). Expose availability to the client as an ability in `server/policies/team.ts`. Test both checks in `server/utils/dataTables/availability.test.ts`, including a preference already stored as true on cloud

### Requests to sources

- [X] T014 Add an optional `validateAddress` callback to `server/utils/requestFilteringAgent/index.ts`, and pass `validateAddress`, `pinAddress` and `logUrl: false` through `server/utils/fetch.ts` as described in R9. Default behavior must not change. Extend `server/utils/fetch.test.ts` for pinning (original host kept for TLS and `Host`), a DNS change between check and connect, and no URL in logs, with and without a proxy
- [X] T015 [P] Implement the R9 address table in `server/utils/dataTables/addressPolicy.ts`, unwrapping mapped and translated IPv6 first and limiting internal access to the connection's own origin. Test every table cell and each listed metadata address in `server/utils/dataTables/addressPolicy.test.ts`
- [X] T016 [P] Implement the seven steps of "Building a connection URL" from contracts/outbound-requests.md in `server/utils/dataTables/buildSourceUrl.ts`, with every row of its example table tested in `server/utils/dataTables/buildSourceUrl.test.ts`
- [X] T017 [P] Implement `server/utils/dataTables/SecretMasker.ts` (R10): all listed encodings, labeled placeholders, `Set-Cookie`, and masking before the 64 KB cut. Test each encoding and a secret that crosses the cut in `server/utils/dataTables/SecretMasker.test.ts`
- [X] T018 [P] Implement `server/utils/dataTables/parseRows.ts` (R17): JSON Pointer row lists, discovery of candidate lists, CSV through `@fast-csv/parse`, unique column keys, cells as text, and the row limit with a notice. Test in `server/utils/dataTables/parseRows.test.ts`
- [X] T019 [P] Create `server/utils/dataTables/sources.ts` with the Zod schema for untrusted block attributes and a registry that maps a source type to its request builder and secrets. Add `Hook.DataTableSource` to `server/utils/PluginManager.ts` so plugins can register a source
- [X] T020 Implement `server/utils/dataTables/DataTableClient.ts` per contracts/outbound-requests.md: `GET` only, redirect and page loops, decompressed byte count across pages, 15-second and 5-minute limits, credential removal on another origin for that hop and all later ones, error codes without raw messages, and masked inspection details. Test each limit and refusal in `server/utils/dataTables/DataTableClient.test.ts` using `server/test/DataTableSource.ts` (after T014 to T019, T004)

### Block and document formats

- [X] T021 [P] Implement canonical source normalization and the source key in `shared/utils/dataTables.ts`, giving the same key in the browser and in Node, with tests in `shared/utils/dataTables.test.ts`
- [X] T022 Create the node in `shared/editor/nodes/DataTable.tsx` per contracts/editor-node.md, with attributes defined in data-model.md section 1: `data_table.id`, `data_table.source` (including `connection.connectionId`, `connection.path`, `link.url`, `sheets.spreadsheetId`, `sheets.range`, `sheets.authorId`), `data_table.selector`, `data_table.columns`, `data_table.refreshInterval`. Include insert and update commands, `parseDOM`/`toDOM` with the source document id on the clipboard, `RepairPlugin` for duplicate ids that changes the added copy, and the Markdown token. Create a placeholder component in `shared/editor/components/DataTable.tsx`. Test in `shared/editor/nodes/DataTable.test.ts`
- [X] T023 [P] Parse `[[data-table:<id>]]` on its own line in `shared/editor/rules/dataTables.ts`, with nesting in lists and blockquotes tested in `shared/editor/rules/dataTables.test.ts`
- [X] T024 Add the node to `richExtensions` only in `shared/editor/nodes/index.ts`, and set `shared/editor/version.ts` to 18.0.0 (after T022, T023)
- [X] T025 Create `server/models/helpers/DataTableHelper.ts` with find-by-id in saved content, `removeDataTableSources` (keeps id and labels only), and `restoreDataTables` (fills attributes from the previous document by id, drops unknown ids, R13). Test in `server/models/helpers/DataTableHelper.test.ts` (after T024)
- [X] T026 [P] Make `assignMissingIds` in `server/models/helpers/ProsemirrorHelper.tsx` give distinct ids to repeated data tables, tested in `server/models/helpers/ProseMirrorHelper.test.ts` (after T024)
- [X] T027 Apply source removal inside `toHTML`, `toStaticHTML`, `toPlainText` and exported `toMarkdown`, add a `removeDataTableSources` option to `toJSON`, and call `restoreDataTables` in `applyMarkdownToDocument`, all in `server/models/helpers/DocumentHelper.tsx`. Test in `server/models/helpers/DocumentHelper.test.ts`: no source detail in any output even when the caller passes no rows, and attributes unchanged after replace and patch edits with the table at top level, in a list and in a toggle (after T025)
- [X] T028 Pass `removeDataTableSources` whenever `server/presenters/document.ts` or `server/presenters/collection.ts` presents publicly. Check the remaining direct callers (`server/routes/app.ts`, `server/presenters/revision.ts`, `server/emails/snippets.ts`, `server/models/Document.ts`) for a public or email path that skips the helper (after T027)

### Access and fetching

- [X] T029 Implement `server/models/helpers/DataTableAccess.ts` with the ordered decision table in data-model.md section 8, connection grants recorded as in R4, and scopes built as in R5. Sheets tables always return `needs_account` for now. Cover each row for connection and link tables, for a reader, editor, visitor and member of another workspace, in `server/models/helpers/DataTableAccess.test.ts` (after T011, T013, T019, T021, T025)
- [X] T030 Add `DataTable.syncFromDocument(document)` to `server/models/DataTable.ts` as the only writer of index rows. Treat an interval outside the permitted values as data-model.md `data_table.refreshInterval` requires. Test in `server/models/DataTable.test.ts` (after T029)
- [X] T031 Implement `server/commands/dataTableFetcher.ts`: claim the lease, fetch, then in one transaction lock the connection or author `FOR SHARE`, resolve access again, check the lease and store (R6). Apply failure backoff, and write one structured log line with only the FR-057 fields. Test in `server/commands/dataTableFetcher.test.ts`: concurrent claims make one request, a connection deleted or changed during a fetch stores nothing, and a failure keeps the last rows (after T020, T029)
- [X] T032 Create `server/queues/tasks/FetchDataTableTask.ts`, whose properties are only the index row id, trigger and optional session user id, and which re-reads the document and resolves access before fetching (after T030, T031)

**Checkpoint**: Migrations run, `yarn tsc` passes, a document with a hand-written `data_table` block opens with a placeholder, and no public output shows its source

---

## Phase 3: User Story 1 - Show live rows from a connected source (Priority: P1) 🎯 MVP

**Goal**: An admin connects a source once; editors insert tables from it; every reader sees current rows.

**Independent Test**: Quickstart scenario 1.

### Tests for User Story 1

- [X] T033 [P] [US1] Write route tests in `server/routes/api/dataConnections/dataConnections.test.ts`: admin-only writes, guests refused by `list`, hidden collections counted but not named, no secret in any response or event, `secret_required` on a host change, stored secret unused when testing a different URL, and erasure on delete
- [X] T034 [P] [US1] Write route tests in `server/routes/api/dataTables/dataTables.test.ts` for `info`, `preview`, `refresh` and `export`: each permission in contracts/api.md, slug document ids, rows limited to saved columns, `details` for editors only, a block naming an unavailable connection makes no request, a moved document keeps loading, a changed path is refused, a reader who loses access is refused while a result is stored, and the 20-per-minute limits
- [X] T035 [P] [US1] Write tests for due selection and exclusions (manual, personalized, archived, deleted, not viewed for 7 days) in `server/queues/tasks/RefreshDataTablesTask.test.ts`, and for 30-day deletion in `server/queues/tasks/CleanupDataTableResultsTask.test.ts`

### Server for User Story 1

- [X] T036 [P] [US1] Create the per-user limiter in `server/middlewares/userRateLimiter.ts` with separate preview and refresh buckets on `Redis.ephemeralClient`, active even when `RATE_LIMITER_ENABLED` is off (R18), with a test in `server/middlewares/userRateLimiter.test.ts`
- [X] T037 [P] [US1] Create `server/policies/dataConnection.ts` and `server/presenters/dataConnection.ts` with the member and admin fields in contracts/api.md, and register them in `server/policies/index.ts` and `server/presenters/index.ts`
- [X] T038 [P] [US1] Add the `dataConnections.*` and `dataTables.update_author` events to `server/types.ts`, and handle them in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` so its event switch stays complete
- [X] T039 [P] [US1] Register the connection source in `server/utils/dataTables/sources.ts`, covering all five sign-in methods and passing every secret form to `SecretMasker`
- [X] T040 [US1] Create `dataConnections.list`, `create`, `update`, `delete` and `test` in `server/routes/api/dataConnections/` (`index.ts`, `schema.ts`, `dataConnections.ts`) and mount them in `server/routes/api/index.ts`. Validate against data-model.md `DataConnection.name`, `DataConnection.url`, `DataConnection.authType`, `DataConnection.authName` and `DataConnection.collectionIds`. Task-specific narrowing: refuse `DataConnection.sendReaderIdentity` = true until T116. When data tables are off, behave as contracts/api.md states. On delete, start the 30-day period on affected results (R12) (after T036 to T039)
- [X] T041 [P] [US1] Remove a deleted collection's id from data-model.md `DataConnection.collectionIds` in a `server/models/Collection.ts` hook by replacing the array, tested with a reload in `server/models/Collection.test.ts`
- [X] T042 [P] [US1] Implement formula-safe output in `server/utils/dataTables/toCsv.ts` per `dataTables.export` in contracts/api.md, tested in `server/utils/dataTables/toCsv.test.ts`
- [X] T043 [US1] Create `server/presenters/dataTable.ts`, which selects saved columns, reports missing ones to editors, and returns general errors to readers. Register it in `server/presenters/index.ts` after T037
- [X] T044 [US1] Create `dataTables.info`, `preview`, `refresh` and `export` for signed-in users in `server/routes/api/dataTables/` (`index.ts`, `schema.ts`, `dataTables.ts`) and mount them in `server/routes/api/index.ts`. `info` never waits on a source: it returns stored rows and queues a due fetch with `scheduleOptional` (R7), including the first load of a manual table. `preview` uses the raised timeout and stores nothing (after T040, T042, T043)
- [X] T045 [P] [US1] Create `server/queues/processors/DataTablesProcessor.ts` to call `syncFromDocument` for the document events in data-model.md section 4, tested in `server/queues/processors/DataTablesProcessor.test.ts`
- [X] T046 [P] [US1] Add `TaskInterval.Minute` with a stagger delay of 0 to `server/queues/tasks/base/CronTask.ts`, run it in `server/services/cron.ts`, and accept it in `server/routes/api/cron/cron.ts`. Extend `server/queues/tasks/base/CronTask.test.ts` and `server/routes/api/cron/cron.test.ts`, and note the extra call for external schedulers in `.env.sample`
- [X] T047 [US1] Create `server/queues/tasks/RefreshDataTablesTask.ts` (R8) (after T046)
- [X] T048 [P] [US1] Create `server/queues/tasks/CleanupDataTableResultsTask.ts` to delete results unused for 30 days and results of deleted workspaces (R12)

### Client for User Story 1

- [X] T049 [P] [US1] Create `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts`
- [X] T050 [P] [US1] Create `app/models/DataTable.ts` and `app/stores/DataTablesStore.ts`, keyed by document and table id, with polling after 2, 4, 8, 16 and 30 seconds, a reload at `expiresAt` while the page is visible, replies for an older `sourceKey` ignored, and deduplication through `KeyedCoalescedFetch`
- [X] T051 [US1] Register both stores in `app/stores/RootStore.ts` (after T049, T050)
- [X] T052 [US1] Create Settings → Data in `app/scenes/Settings/Data.tsx` and `app/scenes/Settings/components/DataConnectionForm.tsx`, and add it to `app/hooks/useSettingsConfig.ts`. Members get the list only; admins get create, edit, **Test** and delete, a secret field that can only be replaced, and the FR-006 warning about paths beneath the base URL (after T051)
- [X] T053 [US1] Create the insert and settings dialog in `app/components/DataTables/DataTableDialog.tsx` and preview in `app/components/DataTables/DataTablePreview.tsx`: connection picker, path, row list choice, column selection and renaming, and interval. Warn editors not to put credentials in paths (after T051)
- [X] T054 [US1] Create `app/editor/extensions/DataTableMenu.tsx` to open the dialog, register it in `app/editor/extensions/index.ts`, and add the `/data` item **From a connection** to `app/editor/menus/block.tsx`. Show it only when the feature is on and a usable connection exists, and hide it in templates, collection overviews and comments (after T053)
- [X] T055 [US1] Build the table in `shared/editor/components/DataTable.tsx` per the Display section of contracts/editor-node.md: virtual rows (all rows when printing), age, stale and cut notices, private sort and filter, `aria-sort`, a live region, safe links through `sanitizeUrl`, editor actions, CSV download by permission, and a placeholder in old revisions. Add styles to `shared/editor/components/Styles.ts` (after T051)
- [X] T056 [US1] Run quickstart scenario 1 with the `verify-outline` skill, plus a sort and filter check by keyboard, and fix what fails

**Checkpoint**: Story 1 works alone. Release it only together with story 7

---

## Phase 4: User Story 2 - Show a Google Sheet to people who cannot open it (Priority: P1)

**Goal**: A member publishes a chosen range through their own Google account, and that account is used for nothing else.

**Independent Test**: Quickstart scenario 2.

### Tests for User Story 2

- [X] T057 [P] [US2] Add Sheets cases to `server/models/helpers/DataTableAccess.test.ts`: a block naming another member, a wider range, another sheet, a copied block, a narrower range, a restored revision and a guest owner. Refused cases must make no request and return no stored rows
- [X] T058 [P] [US2] Add `approve`, `withdraw` and `grants` tests to `server/routes/api/dataTables/dataTables.test.ts`: API keys refused, no way to name another owner, `origin` requires the caller's covering grant, and the previous grant for the same source becomes `replaced`
- [X] T059 [P] [US2] Write `server/routes/api/dataTableRequests/dataTableRequests.test.ts`: only the assignee accepts, a changed table or a requester who can no longer edit is refused, a duplicate pending request is refused, and accepting updates the block and grant together, including persisted collaborative state
- [X] T060 [P] [US2] Write `plugins/googlesheets/server/api/googlesheets.test.ts`: read-only scope, state check, guests refused, `invalid_grant` marks the account for reconnection, and disconnecting deletes credentials and revokes grants

### Server for User Story 2

- [X] T061 [P] [US2] Add A1 range parsing and the cover check to `shared/utils/dataTables.ts` (R2): quoted titles, open-ended columns and rows, and named ranges refused. Test in `shared/utils/dataTables.test.ts`
- [X] T062 [P] [US2] Add `IntegrationService.GoogleSheets` and its settings type to `shared/types/integrations.ts`
- [X] T063 [US2] In the `AfterDestroy` hook of `server/models/Integration.ts`, delete the authentication and revoke the owner's grants as `disconnected` in the same transaction, for this service only, and start the 30-day period (R11, R12). Test through `integrations.delete` in `server/routes/api/integrations/integrations.test.ts` (after T062)
- [X] T064 [US2] Create the plugin in `plugins/googlesheets/plugin.json`, `plugins/googlesheets/server/index.ts`, `plugins/googlesheets/server/env.ts` and `plugins/googlesheets/server/googlesheets.ts`: `openid email spreadsheets.readonly`, its own token refresh, and a `Hook.DataTableSource` source that reads formatted values and masks access tokens (after T062)
- [X] T065 [US2] Add `googleSheets.connect`, `callback` and `disconnect` in `plugins/googlesheets/server/api/googlesheets.ts` and `plugins/googlesheets/server/api/schema.ts`. Record `integrations.create` and `integrations.delete` events (FR-056). Do not call Google's revoke endpoint (after T064, T063)
- [X] T066 [US2] Implement the Sheets rows of the decision table in `server/models/helpers/DataTableAccess.ts`: the newest covering active grant decides the account, and data-model.md `sheets.authorId` is never used for access (after T061, T064)
- [X] T067 [US2] Create `server/commands/dataTableAuthorUpdater.ts` to approve, take over and accept a request (R2, R21). It reads the range with the owner's account first, respects data-model.md `DataTableGrant.userId`, and records `dataTables.update_author`. Test in `server/commands/dataTableAuthorUpdater.test.ts` (after T066)
- [X] T068 [US2] Add `dataTables.approve`, `withdraw` and `grants` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`, and make `preview` use the caller's own account unless the table's grant covers the range (after T067)
- [X] T069 [US2] Create `server/policies/dataTableRequest.ts`, `server/presenters/dataTableRequest.ts` and the routes in `server/routes/api/dataTableRequests/` (`index.ts`, `schema.ts`, `dataTableRequests.ts`), register them in the matching `index.ts` files, and expire requests in `server/queues/tasks/CleanupDataTableResultsTask.ts` as data-model.md `DataTableRequest.status` describes (after T067)
- [X] T070 [US2] Add `NotificationEventType.CreateDataTableRequest` to `shared/types/notifications.ts` and its event to `server/types.ts`. Create `server/queues/tasks/DataTableRequestNotificationsTask.ts` with a test beside it, and call it from `server/queues/processors/NotificationsProcessor.ts`. Hide the document title from an assignee who cannot read it (after T069)
- [X] T071 [P] [US2] Copy only the acting user's own active grants in `server/commands/documentDuplicator.ts` (R3), tested in `server/commands/documentDuplicator.test.ts` for the author and for someone else

### Client for User Story 2

- [X] T072 [P] [US2] Create the settings page in `plugins/googlesheets/client/index.tsx`, `plugins/googlesheets/client/Settings.tsx` and `plugins/googlesheets/client/Icon.tsx` with connect, reconnect, disconnect, and the member's published ranges with withdraw
- [X] T073 [US2] Add **From Google Sheets** to `app/components/DataTables/DataTableDialog.tsx` and `app/editor/menus/block.tsx`: guide unconnected members to connect, accept a sheet link and range, publish the grant on insert, and offer "use my account" or "ask the author" when a change goes outside the approved range, while the current table stays as it is (after T068, T069)
- [X] T074 [US2] Create `app/components/DataTables/AccountPrompt.tsx` for **Use my Google account** (with confirmation), "Reconnect Google" and "needs an account", and show it from `shared/editor/components/DataTable.tsx` to editors only (after T068)
- [X] T075 [US2] When the author pastes a Sheets table, call `dataTables.approve` with its origin from `app/editor/extensions/DataTableMenu.tsx`, after the pasted block is saved and has its final id (after T068)
- [X] T076 [US2] Create `app/models/DataTableRequest.ts` and `app/stores/DataTableRequestsStore.ts`, register the store in `app/stores/RootStore.ts`, and add accept and decline to `app/components/Notifications/NotificationListItem.tsx`, `app/models/Notification.ts` and `app/scenes/Settings/Notifications.tsx` (after T070)
- [X] T077 [US2] Run quickstart scenario 2 with the `verify-outline` skill. If no Google client is available, run it against a stubbed Sheets API and record the live check as outstanding

**Checkpoint**: Stories 1 and 2 work. Do not release story 2 before story 8

---

## Phase 5: User Story 8 - Offboard someone cleanly (Priority: P2)

**Goal**: Suspending or removing a member stops use of their Google account at once, while readers keep the last rows.

**Independent Test**: Quickstart scenario 3. Needs story 2.

### Tests for User Story 8

- [X] T078 [P] [US8] Add tests to `server/models/User.test.ts` and `server/commands/dataTableFetcher.test.ts`: suspension, removal and demotion to guest each delete credentials, revoke grants and cancel requests in the same transaction, a rollback restores all of them, and a fetch already running stores nothing (SC-011)
- [X] T079 [P] [US8] Add `orphaned` and `transfer` tests to `server/routes/api/dataTables/dataTables.test.ts`: admin and session only, titles hidden when unreadable, a result per table, the 100-table limit, and no change until the chosen member accepts

### Implementation for User Story 8

- [X] T080 [US8] Add hooks to `server/models/User.ts` for suspension, deletion and demotion to guest that do everything in data-model.md section 7 in the caller's transaction, with the matching `DataTableGrant.revokedReason` from data-model.md. Lock the user with `NO_KEY_UPDATE`, and check that the update in `server/routes/api/users/users.ts` triggers the hooks
- [X] T081 [US8] Add transfer requests to `server/commands/dataTableAuthorUpdater.ts`; accepting creates only a grant (R21) (after T080)
- [X] T082 [US8] Add `dataTables.orphaned` and `dataTables.transfer` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts` (after T081)
- [X] T083 [US8] Add **Needs a new owner** to `app/scenes/Settings/Data.tsx` with a new `app/scenes/Settings/components/OrphanedDataTables.tsx`: multiple selection, take over, ask a member, and a result per table (after T082)
- [X] T084 [US8] Run quickstart scenario 3 with the `verify-outline` skill, including a check of the `authentications` table

**Checkpoint**: Stories 2 and 8 can be released together

---

## Phase 6: User Story 7 - Reach sources on the company network (Priority: P2)

**Goal**: Self-hosted admins control access to internal connection hosts; cloud workspaces cannot enable it.

**Independent Test**: Quickstart scenario 7. Needs only story 1.

### Tests for User Story 7

- [X] T085 [P] [US7] Extend `server/utils/dataTables/DataTableClient.test.ts` to prove SC-012: literal address, DNS name, redirect, next page and mapped IPv6, each with and without a proxy, for connections and links, with the preference and operator setting on and off
- [X] T086 [P] [US7] Add tests to `server/commands/teamUpdater.test.ts` and `server/routes/api/teams/teams.test.ts` that cloud refuses the preference, self-hosted admins can change it, and the change is recorded in `teams.update`

### Implementation for User Story 7

- [X] T087 [US7] Accept the preference in `server/routes/api/teams/schema.ts` and refuse it on cloud in `server/commands/teamUpdater.ts`
- [X] T088 [P] [US7] Tell editors when the internal-access setting caused `blocked_address`, without showing the resolved address, in `server/presenters/dataTable.ts` and `shared/editor/components/DataTable.tsx`
- [X] T089 [US7] Add the **Reach internal services** switch to `app/scenes/Settings/Data.tsx`, hidden on cloud and disabled with a reason when the operator has turned it off. Send the operator state to admins through `server/presenters/team.ts` (after T087)
- [X] T090 [P] [US7] Explain in `.env.sample` how `ALLOWED_PRIVATE_IP_ADDRESSES` applies to connections, that it never applies to links, and that a proxy filtering by host name will refuse pinned addresses
- [X] T091 [US7] Run quickstart scenario 7 with the `verify-outline` skill

**Checkpoint**: Stories 1 and 7 can be released together

---

## Phase 7: User Story 5 - Add a quick table from a public link (Priority: P2)

**Goal**: An editor inserts a table from a public CSV or JSON link without an admin.

**Independent Test**: Insert from a public CSV link, then confirm that links to internal addresses are refused. The local test source cannot be used in the browser, because links never reach loopback.

- [X] T092 [P] [US5] Add link cases to `server/routes/api/dataTables/dataTables.test.ts`: allowed for an editor without a connection, refused with user info in the URL, and refused with no response content for internal targets whatever the preference and `ALLOWED_PRIVATE_IP_ADDRESSES` say (FR-028)
- [X] T093 [US5] Register the link source in `server/utils/dataTables/sources.ts`, validating data-model.md `link.url` and sending no credentials or identity
- [X] T094 [US5] Add **From a link** to `app/components/DataTables/DataTableDialog.tsx` and `app/editor/menus/block.tsx`, warning that readers can see the link (after T093)
- [X] T095 [US5] Check insertion, column choice and refusal in the browser with the `verify-outline` skill, using a small public CSV file

**Checkpoint**: Quick tables work without connections or Google

---

## Phase 8: User Story 3 - Fix a broken table without help (Priority: P2)

**Goal**: Editors see what was sent and returned, without secrets, and repair the table themselves.

**Independent Test**: Quickstart scenario 4. Needs one source type.

### Tests for User Story 3

- [X] T096 [P] [US3] Add `inspect` tests to `server/routes/api/dataTables/dataTables.test.ts`: editors only, denied tables return nothing, and every sign-in method against a source that echoes the credential in its body, headers and redirect URL
- [X] T097 [P] [US3] Add cURL quoting tests to `shared/utils/dataTables.test.ts` with single quotes, newlines, `$` and backticks in URLs and headers

### Implementation for User Story 3

- [X] T098 [US3] Add `dataTables.inspect` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`, returning the stored masked details in the shape in contracts/api.md
- [X] T099 [P] [US3] Implement **Copy as cURL** from masked data in `shared/utils/dataTables.ts`
- [X] T100 [US3] Create `app/components/DataTables/DataTableInspector.tsx` with request, response, parse result and copy action, showing body and headers as inert text (after T098, T099)
- [X] T101 [US3] Open the inspector from the table's **Inspect** action through `app/editor/extensions/DataTableMenu.tsx`, and from a failed or successful preview in `app/components/DataTables/DataTablePreview.tsx` (after T100)
- [X] T102 [US3] Run quickstart scenario 4 with the `verify-outline` skill, including the copied command in a shell

**Checkpoint**: Stories 1, 2, 3, 5, 7 and 8 complete the plan's suggested beta scope

---

## Phase 9: User Story 4 - Publish live tables on shared pages and in exports (Priority: P2)

**Goal**: Visitors see current rows with no source details, and exports carry static tables.

**Independent Test**: Quickstart scenario 5. Needs one source type.

### Tests for User Story 4

- [X] T103 [P] [US4] Add share tests to `server/routes/api/dataTables/dataTables.test.ts`: valid, custom-domain, revoked and expired shares, a document outside the share, only the four visitor statuses, no `sourceKey`, `details` or `isRefreshing`, no fetch queued, and `DataTable.lastViewedAt` updated
- [X] T104 [P] [US4] Add export tests to `server/models/helpers/DataTableHelper.test.ts` and `server/routes/api/documents/documents.test.ts`: escaped cells, "Data not loaded yet", the personalized notice, selected columns only, no source details, and JSON with configuration but no rows

### Implementation for User Story 4

- [X] T105 [US4] Accept `shareId` in `dataTables.info` in `server/routes/api/dataTables/dataTables.ts` and `schema.ts`, checked by `loadPublicShare` on every request, with statuses mapped for visitors in `server/presenters/dataTable.ts`
- [X] T106 [US4] Load rows with the share id in `app/stores/DataTablesStore.ts` and `app/scenes/Shared/Document.tsx`, showing age and private sort and filter but no editor actions (after T105)
- [X] T107 [US4] Add export rendering to `server/models/helpers/DataTableHelper.ts` (R14): normal `table` nodes for Markdown formats, and a marker replaced with escaped table HTML for HTML and PDF. Rows are read only through a scope from `DataTableAccess`, as an export, never as the person exporting
- [X] T108 [US4] Let the HTML and Markdown functions in `server/models/helpers/DocumentHelper.tsx` accept those rows, and supply them from `server/routes/api/documents/documents.ts`, `server/routes/api/revisions/revisions.ts` (placeholder for older revisions), `server/queues/tasks/ExportDocumentTreeTask.ts` and the share `.md` output in `server/routes/app.ts` (after T107)
- [X] T109 [P] [US4] Test the JSON round trip in `server/queues/processors/JSONImportsProcessor.test.ts`: connection and link tables resume in the same workspace, Sheets tables ask for an account, and a connection from another workspace is never contacted. Fix the import path if attributes are lost
- [X] T110 [US4] Run quickstart scenario 5 with the `verify-outline` skill, searching all saved network responses and page HTML for source details

**Checkpoint**: Tables can be published and exported

---

## Phase 10: User Story 6 - Show each reader their own rows (Priority: P3)

**Goal**: A connection can send the reader's identity, and each reader sees only their own rows.

**Independent Test**: Quickstart scenario 6. Needs story 1.

### Tests for User Story 6

- [X] T111 [P] [US6] Add personalized cases to `server/models/helpers/DataTableAccess.test.ts` and `server/routes/api/dataTables/dataTables.test.ts`: two readers in one interval, `info`, `inspect` and `export` never return another reader's data, identity comes only from the session, visitors and exports get the notice, and no scheduled fetch runs
- [X] T112 [P] [US6] Add tests to `server/utils/dataTables/DataTableClient.test.ts` that identity headers are not sent to another origin, and that a redirect URL containing the reader's email or id in any encoded form is refused

### Implementation for User Story 6

- [X] T113 [US6] Add the reader to the scope in `server/models/helpers/DataTableAccess.ts` and set data-model.md `DataTableResult.readerId` and `DataTable.isPersonalized` when fetching and indexing
- [X] T114 [US6] Send `X-Outline-User-Email` and `X-Outline-User-Id` for the session user in the connection source in `server/utils/dataTables/sources.ts` and its redirect check in `server/utils/dataTables/DataTableClient.ts`, passing the user through `server/queues/tasks/FetchDataTableTask.ts` (after T113)
- [X] T115 [P] [US6] Delete a person's personalized results in the hooks in `server/models/User.ts`, with a test in `server/models/User.test.ts`
- [X] T116 [US6] Accept `sendReaderIdentity` in `server/routes/api/dataConnections/schema.ts` and add the **Send reader identity** switch to `app/scenes/Settings/components/DataConnectionForm.tsx`, explaining what is sent and that shares and exports show no rows (after T114)
- [X] T117 [US6] Show the personalized notice on shares in `shared/editor/components/DataTable.tsx`, and tell editors in `app/components/DataTables/DataTablePreview.tsx` that the preview shows their own rows
- [X] T118 [US6] Run quickstart scenario 6 with the `verify-outline` skill, using two accounts

**Checkpoint**: All stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release evidence and rollout (plan phase 8)

- [X] T119 [P] Add `distribution` to `server/logging/Metrics.ts` and emit `data_tables.fetch`, `data_tables.fetch_duration` and `data_tables.load` from `server/commands/dataTableFetcher.ts` and `server/routes/api/dataTables/dataTables.ts` (R20)
- [X] T120 [P] Complete the access matrix (SC-010) in `server/routes/api/dataTables/dataTables.test.ts`: reader, editor, visitor, other workspace and former author against every route, with a stored result present
- [X] T121 [P] Add the secret suite (SC-009) in `server/utils/dataTables/secrets.test.ts`: every sign-in method against API responses, inspection, exports, events, queued task data, logs and error reports, including query strings, emails and rows for FR-057
- [X] T122 [P] Add the SC-004 test to `server/commands/dataTableFetcher.test.ts`: 100 concurrent readers across 30 documents cause one request
- [X] T123 [P] Add off-switch tests to `server/utils/dataTables/availability.test.ts` and `server/queues/tasks/RefreshDataTablesTask.test.ts`: with `DATA_TABLES_ENABLED=false` no preview, load, refresh or scheduled fetch reaches a source, and `dataTables.info` returns `unavailable`. Then run quickstart scenario 9
- [X] T124 Run quickstart scenario 8 through `documents.update` and the MCP document tools in `server/mcp/tools/`, and add any missing case to `server/models/helpers/DocumentHelper.test.ts`
- [X] T125 Run the performance checks in `specs/001-live-data-tables/quickstart.md` and fix misses in `shared/editor/components/DataTable.tsx` and `server/models/helpers/DataTableHelper.ts` (after T108)
- [X] T126 [P] Add data tables to the existing `docs/ARCHITECTURE.md`: the four stores in R1, the single access decision, and the plugin hook
- [X] T127 Run `yarn tsc`, `yarn lint`, `yarn format` and every suite listed in `specs/001-live-data-tables/quickstart.md`, and fix failures
- [ ] T128 At general availability only, remove the workspace flag condition by changing the constant in `server/utils/dataTables/availability.ts`, after T120 to T125 pass

---

## Dependencies & Execution Order

### Phases

```text
Setup ─> Foundational ─> US1 (P1, MVP) ─┬─> US2 (P1) ─> US8 (P2)
                                        ├─> US7 (P2)
                                        ├─> US5 (P2)
                                        ├─> US3 (P2)
                                        ├─> US4 (P2)
                                        └─> US6 (P3)
                                             all wanted stories ─> Polish
```

- Every later story uses the dialog, table component and `dataTables` routes from story 1.
- Story 8 needs story 2. The other stories do not need each other. Each can be tested with connection tables alone.
- T115 edits the same hooks as T080. If story 6 is built first, it creates them.

### Release gates

| Release | Must include |
|---|---|
| First connection tables | Stories 1 and 7 |
| First Sheets tables | Stories 2 and 8 |
| Partner beta (plan's suggestion) | Stories 1, 2, 3, 5, 7 and 8, plus T120, T121 and T123 |
| General availability | All stories and Phase 11 |

The editor version change in T024 must be in the first release that contains the block.

### Within each story

Tests first, then server, then client, then the browser check. "(after …)" marks a dependency inside a phase.

### Shared files

These are edited by several stories, so avoid working on them at the same time: `server/routes/api/dataTables/` (all), `server/utils/dataTables/sources.ts` (1, 5, 6), `server/models/helpers/DataTableAccess.ts` (2, 6), `shared/utils/dataTables.ts` (2, 3), `app/components/DataTables/DataTableDialog.tsx` (2, 5), `app/scenes/Settings/Data.tsx` (7, 8), and `shared/editor/components/DataTable.tsx` (2, 6, 7).

## Parallel Examples

| Phase | Can run together |
|---|---|
| Setup | T001, T002, T003, T004 |
| Foundational | Models T006 to T010 after T005; utilities T015 to T019; T021 |
| Story 1 | Tests T033 to T035; T036 to T039; T041, T042, T045, T046 and T048; stores T049 and T050 |
| Story 2 | Tests T057 to T060; T061, T062 and T071; T072 beside the other client tasks |
| Story 8 | T078 and T079 |
| Story 7 | T085 and T086; then T088 and T090 beside T087 |
| Story 5 | T092, beside another story's work |
| Story 3 | T096 and T097; then T099 beside T098 |
| Story 4 | T103 and T104; then T109 beside T105 or T107 |
| Story 6 | T111 and T112; then T115 beside T113 |
| Polish | T119 to T123, and T126 |

After story 1, up to five people can take stories 2, 3, 4, 5 and 7 separately, coordinating on the shared files above.

## Implementation Strategy

1. **MVP**: Setup, Foundational and story 1. Stop and run quickstart scenario 1. Add story 7 before giving it to a customer.
2. **Beta**: Add stories 2 and 8 together, then 5 and 3. Google's approval of the Sheets scope can take time, so apply for it now; no other story waits for it.
3. **Complete**: Add stories 4 and 6. Until then, shared pages and exports show a placeholder and never a source.
4. **Release**: Phase 11, then remove the workspace flag.

## Notes

- The five rules under "Rules that must hold in every change" in plan.md apply to every task.
- The nine plan decisions and 14 spec decisions awaiting design review are built as written. If one changes, update the design documents before its tasks.
- Do not add translation strings by hand, new packages, or Markdown files outside `specs/`.
- Commit after each task or logical group, and stop at any checkpoint to validate a story alone.
