# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires collocated unit tests, and SC-004 and SC-009 to SC-011 require release tests. Within each phase, tests are listed first and should fail before the implementation exists.

**Organization**: Tasks are grouped by user story. Phases follow the plan's delivery order, which keeps the spec's priorities but places US4 before US3 (both P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root
- "api.md", "document-format.md" and "source-requests.md" are in `contracts/`. "R1" to "R16" are sections of `research.md`

## Rules for every task

- Follow `AGENTS.md`: JSDoc on exports, no `any`, named exports, no new Markdown files, UI text through `t()`.
- Field rules are defined in `data-model.md`. A field cited as `Entity.field` must follow its definition there.
- The feature stays hidden behind `TeamFlag.DataTables` until T126.

---

## Phase 1: Setup

**Purpose**: Dependencies, switches, a test source, and answers to the open technical checks

- [X] T001 Run `yarn install` and record a clean baseline for `yarn tsc` and `yarn lint`. Add no packages to `package.json`
- [X] T002 [P] Add the public `DATA_TABLES_ENABLED` setting (default on) to `server/env.ts` and `.env.sample`. In `.env.sample`, also note the proxy limitation from R7 item 3 and the `/api/googlesheets.callback` redirect URI
- [X] T003 [P] Add `timing()` to `server/logging/Metrics.ts` (R15)
- [X] T004 [P] Create a test-only HTTP source in `server/test/DataSourceServer.ts` that records requests and serves JSON, CSV, all three pagination styles, looping pages, redirects, delays, compressed and oversized bodies, error statuses with `Retry-After`, and echoes of headers and query
- [X] T005 Check how the installed `y-prosemirror` compares object attributes, using a temporary schema. Record the result under "To verify" in `specs/001-live-data-tables/research.md`. If it compares by reference, store `source` and `columns` as JSON strings in T011 and update `specs/001-live-data-tables/contracts/document-format.md`
- [X] T006 Check whether `dd-trace` records query strings on outgoing HTTP spans, and whether `http-proxy-agent` and `https-proxy-agent` allow address pinning. Record both under "To verify" in `specs/001-live-data-tables/research.md`, and turn off the instrumentation for source requests in `server/logging/tracer.ts` if needed

---

## Phase 2: Foundational

**Purpose**: The document node, storage, grants, fetch layer, loader and public redaction that all stories use

**⚠️ CRITICAL**: No user story can start until this phase is complete. Public redaction (T041 to T044) must be in place before any table can be inserted

### Document format

- [X] T007 [P] Write tests for validation, interval fallback, config hash and range containment in `shared/editor/lib/dataTable.test.ts`
- [X] T008 [P] Write tests in `shared/editor/nodes/DataTable.test.ts` for the schema defaults, HTML round trip, empty `leafText`, id repair for missing and duplicate ids, no repair in response to remote changes, and Markdown parse/serialize/parse equality at top level, in lists, in blockquotes and after empty paragraphs. Include values containing `-->`, a missing closing comment and invalid JSON
- [X] T009 Implement `DataTableSource`, `GridRange`, the attribute types, validation, limits, `configHash` and range containment in `shared/editor/lib/dataTable.ts`, following document-format.md
- [X] T010 Implement Markdown parsing for the comment markers in `shared/editor/rules/dataTable.ts`, following document-format.md
- [X] T011 Implement the `data_table` node in `shared/editor/nodes/DataTable.tsx`: attributes, `toDOM`, `parseDOM`, `toMarkdown`, a static view, the "not supported here" message for collection descriptions, and id repair with `RepairPlugin`
- [X] T012 Add the node to `richExtensions` in `shared/editor/nodes/index.ts` and raise `shared/editor/version.ts` to `18.0.0` (R1)

### Storage

- [X] T013 Create migrations in `server/migrations/` for `data_connections`, `data_table_grants`, `data_tables` and `data_table_results`, with the foreign keys, unique constraints and indexes in data-model.md
- [X] T014 [P] Create `server/models/DataConnection.ts` with these fields per data-model.md: `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendIdentity`, `DataConnection.internalConfirmedAt`, `DataConnection.internalConfirmedById`, `DataConnection.collectionIds`, `DataConnection.settingsVersion`, `DataConnection.deletedAt`. Add `isAvailableIn(collectionId)`
- [X] T015 [P] Create `server/models/DataTableGrant.ts` with these fields per data-model.md: `DataTableGrant.teamId`, `DataTableGrant.documentId`, `DataTableGrant.type`, `DataTableGrant.connectionId`, `DataTableGrant.path`, `DataTableGrant.authorId`, `DataTableGrant.googleAccountId`, `DataTableGrant.spreadsheetId`, `DataTableGrant.sheetId`, `DataTableGrant.range`, `DataTableGrant.restriction`, `DataTableGrant.grantedById`, `DataTableGrant.copiedFromId`, `DataTableGrant.revokedAt`, `DataTableGrant.revokedById`
- [X] T016 [P] Create `server/models/DataTable.ts` with these fields per data-model.md: `DataTable.teamId`, `DataTable.documentId`, `DataTable.tableId`, `DataTable.occurrence`, `DataTable.sourceType`, `DataTable.sourceKey`, `DataTable.connectionId`, `DataTable.authorId`, `DataTable.config`, `DataTable.interval`, `DataTable.lastViewedAt`
- [X] T017 [P] Create `server/models/DataTableResult.ts` with these fields per data-model.md: `DataTableResult.teamId`, `DataTableResult.sourceKey`, `DataTableResult.accessVersion`, `DataTableResult.userId`, `DataTableResult.request`, `DataTableResult.payload`, `DataTableResult.truncatedReason`, `DataTableResult.fetchedAt`, `DataTableResult.expiresAt`, `DataTableResult.lastAttemptAt`, `DataTableResult.retryAfter`, `DataTableResult.errorCode`, `DataTableResult.errorAt`, `DataTableResult.lastRequest`, `DataTableResult.unavailableAt`, `DataTableResult.unusedAt`. Add the `sourceKey` builder from "Result identity"
- [X] T018 Export the four models in `server/models/index.ts`, add builders to `server/test/factories.ts`, and delete their rows in `server/commands/teamPermanentDeleter.ts`, with a case in `server/commands/teamPermanentDeleter.test.ts`
- [X] T019 [P] Add the audit events listed in data-model.md to `shared/utils/EventHelper.ts`
- [X] T020 [P] Add `TeamPreference.ReachInternalServices` to `shared/types/team.ts`, and in `server/models/Team.ts` add its hosting-dependent default in `getPreference`, `TeamFlag.DataTables`, and a method that combines the flag, hosting type and `DATA_TABLES_ENABLED`. Self-hosted instances do not need the team flag. Test turning the preference off on self-hosted in `server/commands/teamUpdater.test.ts` (R13)
- [X] T021 Present the effective preference and feature availability in `server/presenters/team.ts`, and read them in `app/models/Team.ts`

### Fetch layer

- [X] T022 [P] Write tests in `server/utils/dataSources/sourcePath.test.ts` for every escape in source-requests.md, including repeated encoding, backslashes, base-path prefixes such as `/api` and `/api2`, and a path that repeats the API-key parameter
- [X] T023 [P] Write tests in `server/utils/dataSources/redact.test.ts` for every encoding in R8, the username and password pair, headers, links, cell values and column names, and a secret on the 64 KB boundary
- [X] T024 [P] Write tests in `server/utils/dataSources/parse.test.ts` for the row list and content cases in R16, blank and duplicate headers, nested values, integers beyond 2^53, malformed content and empty lists
- [X] T025 [P] Write tests in `server/utils/dataSources/addressPolicy.test.ts` for each address rule on cloud and self-hosted, IPv4-mapped forms, metadata addresses, mixed DNS answers, and quick links when the operator has allowed addresses
- [X] T026 Write tests in `server/utils/dataSources/SourceRequest.test.ts`, using `server/test/DataSourceServer.ts`, for every sign-in method against every row of "Credentials by hop", all limits, pagination order, loops, and a page that fails part way
- [X] T027 [P] Define the error codes, fixed messages and mapping from raw errors in `server/utils/dataSources/errors.ts`
- [X] T028 [P] Implement URL building in `server/utils/dataSources/sourcePath.ts`
- [X] T029 [P] Implement redaction in `server/utils/dataSources/redact.ts`
- [X] T030 [P] Implement JSON and CSV parsing, row-list discovery and header naming in `server/utils/dataSources/parse.ts`
- [X] T031 Add the `privateRanges` option to `server/utils/requestFilteringAgent/index.ts`, checked in the order given in source-requests.md and only against ranges of the same IP family
- [X] T032 Add `pinAddress` and an option to skip request logging to `server/utils/fetch.ts`, with tests in `server/utils/fetch.test.ts` that cover a proxy and DNS rebinding. Existing callers must behave as before
- [X] T033 Implement the choice of address options per source in `server/utils/dataSources/addressPolicy.ts`. Quick links pass an explicit empty allow list
- [X] T034 Implement `server/utils/dataSources/SourceRequest.ts`: the manual redirect loop, credentials by hop including optional reader identity, pagination, streamed limits, and the redacted `DataTableRequestRecord`

### Grants, loading and refresh

- [X] T035 [P] Write tests in `server/commands/dataTableAuthorizer.test.ts` for covering rules, restricted and unrestricted grants, grants that must not be combined, revoked grants, and copies by editors and viewers
- [X] T036 Implement `server/commands/dataTableAuthorizer.ts`: find a covering grant, create, copy with `DataTableGrant.restriction`, and revoke, with audit events. Follow "DataTableGrant" in data-model.md and R3
- [X] T037 [P] Implement `server/models/helpers/DataTableHelper.ts`, with tests in `server/models/helpers/DataTableHelper.test.ts`: find tables with `occurrence` in documents, templates and revisions; project only the chosen columns; report missing columns; cut to 5,000 rows
- [X] T038 Implement `server/queues/processors/DataTablesProcessor.ts`, with `server/queues/processors/DataTablesProcessor.test.ts`: replace the index for a changed document or template in one transaction, and recalculate `DataTableResult.expiresAt` and `DataTableResult.unusedAt`. It must never create a grant
- [X] T039 Implement `server/queues/tasks/RefreshDataTableTask.ts`, with `server/queues/tasks/RefreshDataTableTask.test.ts`: ids-only input, `attempts: 1`, `MutexLock.tryUsing`, a freshness check inside the lock, the checks in "Before each request", validity check before saving, and failures that keep the last good rows. Write the log line and metrics from source-requests.md
- [X] T040 Implement `server/commands/dataTableLoader.ts` and `dataTables.load` in `server/routes/api/dataTables/{dataTables,schema,index}.ts`, with `server/presenters/dataTable.ts`, and register them in `server/routes/api/index.ts` and `server/presenters/index.ts`. Cover in `server/routes/api/dataTables/dataTables.test.ts`: authorization before stored or cached rows are read, share and revision access without fetching, all `status` values, the 30-day limit, unselected columns absent, slug input, `lastViewedAt`, and access lost between calls

### Public redaction

- [X] T041 Write a canary test in `server/routes/api/shares/shares.test.ts` and `server/routes/api/documents/documents.test.ts` that places a unique value in every attribute and searches the public JSON for shared documents and collections
- [X] T042 [P] Write a canary test in `server/routes/app.test.ts` (new) for the shared page HTML, page description, `.md` and `Accept: text/markdown` responses
- [X] T043 Implement `redactDataTables` in `server/models/helpers/ProsemirrorHelper.tsx`, make `assignMissingIds` cover the node, and always redact in `toHTML` and `toStaticHTML` in `server/models/helpers/DocumentHelper.tsx`
- [X] T044 Apply the redaction to the public branches of `server/presenters/document.ts` and `server/presenters/collection.ts`, and to the Markdown output of `renderShare` in `server/routes/app.ts` (R11)

**Checkpoint**: A table written into a document by a test loads when a grant exists and shows `needs_source` otherwise. No public output contains its settings

---

## Phase 3: User Story 1 - Show data from a connected source in a document (Priority: P1) 🎯 MVP

**Goal**: An admin connects a source, an editor inserts a table with `/data`, and all readers see current rows

**Independent Test**: Quickstart scenarios 1, 2 and 14

### Tests for User Story 1

- [X] T045 [P] [US1] Write tests in `server/routes/api/dataConnections/dataConnections.test.ts` for each role, refusal of API keys, no secret in any response, `secret_required` on origin changes in both update and test, the stored secret used only for its own origin, `internal_confirmation_required`, `http` warnings, hidden collection counts, and audit events without secrets
- [X] T046 [P] [US1] Write tests in `server/routes/api/dataTables/dataTables.editing.test.ts` for `preview`, `authorize` and `claim`: unavailable and other-workspace connections, forged or reused copy tokens, tokens of another user, restricted copies, per-user limits, and refusal when Redis is down
- [X] T047 [P] [US1] Add grant-copying cases to `server/commands/documentDuplicator.test.ts`, `server/commands/documentCreator.test.ts` and `server/routes/api/templates/templates.test.ts`

### Server for User Story 1

- [X] T048 [P] [US1] Create `server/policies/dataConnection.ts` following "Policies" in api.md, and register it in `server/policies/index.ts`
- [X] T049 [P] [US1] Create `server/presenters/dataConnection.ts` with separate member and admin fields, and register it in `server/presenters/index.ts`
- [X] T050 [US1] Implement `list`, `info`, `create`, `update`, `delete` and `test` in `server/routes/api/dataConnections/{dataConnections,schema,index}.ts` and register them in `server/routes/api/index.ts`. Use a row lock for updates. Refuse `sendIdentity: true` until T096. Deleting erases `DataConnection.secret` and sets `DataTableResult.unavailableAt` on its results
- [X] T051 [P] [US1] Implement the per-user limiter in `server/utils/dataSources/userRateLimit.ts` with separate refresh and preview budgets that refuse when Redis is unavailable (R15)
- [X] T052 [US1] Add `dataTables.preview` and `dataTables.authorize` for connections to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`, with the 20 s `timeout` middleware on preview and on `dataConnections.test`
- [X] T053 [US1] Issue `copyToken` from `server/commands/dataTableLoader.ts` and add `dataTables.claim` to `server/routes/api/dataTables/dataTables.ts` (R3)
- [X] T054 [US1] Copy grants in the same transaction in `server/commands/documentDuplicator.ts`, `server/commands/documentCreator.ts`, `templates.duplicate` in `server/routes/api/templates/templates.ts`, and both `documents.templatize` and the template path of `documents.update` in `server/routes/api/documents/documents.ts`

### Client for User Story 1

- [X] T055 [P] [US1] Create `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T056 [US1] Create `app/stores/DataTablesStore.ts`: batch up to 20 tables per `load` call, match `configHash`, retry with backoff after local edits, keep preview rows until saved, and pass `shareId` or `revisionId`. Register it in `app/stores/RootStore.ts`
- [X] T057 [US1] Create `app/scenes/Settings/Data.tsx` with the connection list, form, Test result, internal confirmation, `http` warning, delete confirmation with usage count, and the Reach internal services switch. Non-admins see the read-only list. Add the page to `app/hooks/useSettingsConfig.ts`
- [X] T058 [P] [US1] Fix formula neutralization for leading whitespace, tabs and carriage returns, and keep plain negative numbers, in `shared/utils/csv.ts` with cases in `shared/utils/csv.test.ts` (R16)
- [X] T059 [US1] Create the reader view in `app/components/DataTable/DataTableView.tsx`: virtual rows, plain-text cells with links through `sanitizeUrl`, local sort and filter, "Updated … ago", truncation and missing-column notices, a message for each `status`, and CSV download when the document can be downloaded
- [X] T060 [US1] Create the insert and settings dialog in `app/components/DataTable/DataTableDialog.tsx`: connection picker limited to the document's collection, path, 50-row preview, row-list choice, column selection and renaming, and interval. Call `authorize` before changing the node
- [X] T061 [US1] Create `app/editor/extensions/DataTable.tsx`, a subclass with the same node name that shows the interactive view and an editor toolbar (`app/components/DataTable/DataTableToolbar.tsx`), and adds `data-copy-token` when copying. Use it in `app/scenes/Document/components/Editor.tsx`, `RevisionViewer.tsx` and `PresentationMode.tsx` in the same folder
- [X] T062 [US1] Remove copy tokens before content enters the document and call `dataTables.claim` in `app/editor/extensions/PasteHandler.tsx`. Claim with `sourceTemplateId` when a template is applied in the editor, in `app/editor/components/BlockMenu.tsx`
- [X] T063 [US1] Add `/data` to `app/editor/menus/block.tsx`, shown only when the feature is available and the editor is for a document or template
- [X] T064 [US1] Run quickstart scenarios 1, 2 and 14 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails

**Checkpoint**: MVP. Connection tables work for editors and viewers

---

## Phase 4: User Story 2 - Add a quick table from a public link (Priority: P2)

**Goal**: An editor inserts a table from a public CSV or JSON link without an admin

**Independent Test**: Quickstart scenario 3, in a workspace without connections

- [X] T065 [P] [US2] Write tests in `server/routes/api/dataTables/dataTables.links.test.ts` for CSV headers, JSON row lists, and links that point, resolve, redirect or paginate to private addresses with Reach internal services on and `ALLOWED_PRIVATE_IP_ADDRESSES` set
- [X] T066 [US2] Accept link sources in `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts`, and load and refresh them without a grant in `server/commands/dataTableLoader.ts` and `server/queues/tasks/RefreshDataTableTask.ts`
- [X] T067 [US2] Add the public link source to `app/components/DataTable/DataTableDialog.tsx`, with a clear `blocked_address` message and advice to use a connection for links that need a key
- [X] T068 [US2] Run quickstart scenario 3 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails

**Checkpoint**: Links and connections work independently

---

## Phase 5: User Story 4 - Stay fresh without overloading the source (Priority: P2)

**Goal**: Scheduled and on-demand refresh, one shared fetch, and clear failures

**Independent Test**: Quickstart scenarios 6 and 7

### Tests for User Story 4

- [X] T069 [P] [US4] Add cases to `server/queues/tasks/RefreshDataTableTask.test.ts` for one fetch from many concurrent loads (SC-004), shortest interval, manual-only tables, chain job ids, the 7-day view window, archived and deleted documents, `Retry-After`, and results saved after settings changed
- [X] T070 [P] [US4] Write `server/queues/tasks/SweepDataTablesTask.test.ts` for lost chains, tables not viewed recently, and no duplicate jobs
- [X] T071 [P] [US4] Write tests in `server/routes/api/dataTables/dataTables.refresh.test.ts` for permission, the limit of 20 per minute, joining a running fetch, and overriding a fresh result or `Retry-After`

### Implementation for User Story 4

- [X] T072 [US4] Add delayed refresh chains and the wait after a failure to `server/queues/tasks/RefreshDataTableTask.ts` (R6)
- [X] T073 [US4] Implement `server/queues/tasks/SweepDataTablesTask.ts` as an hourly `CronTask`
- [X] T074 [US4] Add `dataTables.refresh` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`
- [X] T075 [US4] Poll while `refreshing`, and again at expiry while the page is visible, in `app/stores/DataTablesStore.ts`. Replace rows in place without losing sort, filter or scroll position
- [X] T076 [US4] Add Refresh now to `app/components/DataTable/DataTableToolbar.tsx`, and the editor-only failure notice with the true age of the rows to `app/components/DataTable/DataTableView.tsx`
- [X] T077 [US4] Run quickstart scenarios 6 and 7 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails

**Checkpoint**: Tables stay current and sources are fetched once per interval

---

## Phase 6: User Story 3 - Show a Google Sheet range to people who cannot open the sheet (Priority: P2)

**Goal**: A member publishes one approved range, and nobody can use their account for anything else

**Independent Test**: Quickstart scenarios 4, 5 and 12

**⚠️** T083 (offboarding) must be finished before the plugin in T084 is enabled, so that no Google account can be connected without it

### Tests for User Story 3

- [X] T078 [P] [US3] Write `plugins/googlesheets/server/api/googlesheets.test.ts` and `plugins/googlesheets/server/googlesheets.test.ts` with mocked Google responses: state and nonce, refused scope, viewers and guests, reconnecting the same or another account, `invalid_grant`, 401, 403, renamed and swapped sheets, open ranges, and refused redirects
- [X] T079 [P] [US3] Write tests in `server/routes/api/dataTables/dataTables.sheets.test.ts`: forged author, sheet or range causes no Google request; narrowing works; widening needs approval; `acknowledgedAudience`; API keys refused; approvals listing and revocation; restored revisions
- [X] T080 [P] [US3] Write tests in `server/routes/api/dataTableRequests/dataTableRequests.test.ts`: only the recipient accepts, a changed source cancels, lost document access refuses, concurrent accepts, and the document is unchanged until acceptance
- [X] T081 [P] [US3] Add cases to `server/models/User.test.ts` for suspension, deletion and demotion: tokens deleted in the same transaction, and a queued refresh makes no Google request

### Google account

- [X] T082 [US3] Add `GoogleSheets` to `IntegrationService` and the `Integration.settings.googlesheets.account` type to `shared/types/integrations.ts` per "Google account link" in data-model.md, `Hook.DataSource` to `server/utils/PluginManager.ts`, and `connectGoogleSheets` to `server/policies/team.ts`
- [X] T083 [US3] Delete the Sheets link in `server/models/User.ts` hooks on suspension, deletion and demotion below member. Repeat it as a backstop in `server/queues/processors/UserSuspendedProcessor.ts`, `server/queues/processors/UserDeletedProcessor.ts` and `server/queues/tasks/CleanupDemotedUserTask.ts`. Set `DataTableResult.unavailableAt` on affected results
- [X] T084 [US3] Create the plugin server in `plugins/googlesheets/` (`plugin.json`, `shared/GoogleSheetsUtils.ts`, `server/{index,env,googlesheets}.ts`, `server/api/{googlesheets,schema}.ts`), modelled on `plugins/figma`: OAuth callback, one link per user, token refresh, range reading with the `sheetId` check, and registration of `Hook.DataSource` (R9). Do not revoke tokens at Google
- [X] T085 [US3] Fetch Sheets sources through `Hook.DataSource` in `server/queues/tasks/RefreshDataTableTask.ts`, checking the grant, author status and linked account before every request. Handle `google_reconnect` and `google_no_access` as described in "After a failure" in source-requests.md, and set `DataTableResult.unavailableAt` on disconnection in `server/queues/processors/IntegrationDeletedProcessor.ts`

### Approvals and requests

- [X] T086 [US3] Create the migration for `data_table_requests` and `notifications.dataTableRequestId` in `server/migrations/`, and `server/models/DataTableRequest.ts` with these fields per data-model.md: `DataTableRequest.teamId`, `DataTableRequest.documentId`, `DataTableRequest.tableId`, `DataTableRequest.occurrence`, `DataTableRequest.type`, `DataTableRequest.requestedById`, `DataTableRequest.recipientId`, `DataTableRequest.currentSource`, `DataTableRequest.proposedSource`, `DataTableRequest.status`, `DataTableRequest.respondedAt`. Add `Notification.dataTableRequestId` per data-model.md to `server/models/Notification.ts`. Update `server/models/index.ts`, `server/test/factories.ts` and `server/commands/teamPermanentDeleter.ts`
- [X] T087 [US3] Support Sheets in `preview` and `authorize`, and add `dataTables.approvals` and `dataTables.revoke`, in `server/routes/api/dataTables/dataTables.ts` and `schema.ts`
- [X] T088 [US3] Implement `server/commands/dataTableSourceUpdater.ts`, with `server/commands/dataTableSourceUpdater.test.ts`: change one node's source in the saved content and Yjs state under a row lock, and verify the reloaded state while an editor is connected
- [X] T089 [US3] Implement `create` (`approve` only), `list`, `accept` and `decline` in `server/routes/api/dataTableRequests/{dataTableRequests,schema,index}.ts`, with `server/policies/dataTableRequest.ts` and `server/presenters/dataTableRequest.ts`. Register them in the matching `index.ts` files. Record `dataTables.author_changed`
- [X] T090 [US3] Add `RequestDataTableSource` to `shared/types/notifications.ts`, send it from `server/queues/processors/NotificationsProcessor.ts` and `EmailsProcessor.ts`, and create `server/emails/templates/DataTableRequestEmail.tsx`, which checks the recipient's subscription in `beforeSend`, with a test beside it

### Client for User Story 3

- [X] T091 [P] [US3] Create the settings page in `plugins/googlesheets/client/{index,Settings,Icon}.tsx`: connect, disconnect, the link to Google's permissions page, and the author's approvals with withdraw and "withdraw all for this sheet"
- [X] T092 [P] [US3] Create `app/models/DataTableRequest.ts` and `app/stores/DataTableRequestsStore.ts`, register the store in `app/stores/RootStore.ts`, and add approve and decline actions in `app/components/Notifications/DataTableRequestActions.tsx`, used by `NotificationListItem.tsx`
- [X] T093 [US3] Add Google Sheets to `app/components/DataTable/DataTableDialog.tsx`: link and range entry, the audience notice, narrowing by any editor, and "Ask the author" or "Use my Google account" for a wider range. Show "Reconnect Google" and other reasons to editors in `app/components/DataTable/DataTableView.tsx`
- [X] T094 [US3] Run quickstart scenarios 4, 5 and 12 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails. If no Google client is configured, report that real consent was not tested. *(No Google client was configured. The screens were checked with a seeded account, and real consent was not tested.)*

**Checkpoint**: Sheets tables work, and access ends at once when the author leaves

---

## Phase 7: User Story 5 - Show each reader their own rows (Priority: P2)

**Goal**: Identity connections return and store separate rows for each signed-in reader

**Independent Test**: Quickstart scenario 8

- [X] T095 [P] [US5] Write tests in `server/routes/api/dataTables/dataTables.identity.test.ts`: two readers get separate rows from database and Redis; identity comes from the session and cannot be supplied; shares, including a signed-in member's, return `signed_in_only`; turning identity on hides older shared rows; no background refresh; identity headers never reach another origin
- [X] T096 [US5] Allow `DataConnection.sendIdentity` (data-model.md) in `server/routes/api/dataConnections/dataConnections.ts`. Set and require `DataTableResult.userId` (data-model.md) in `server/commands/dataTableLoader.ts`, and send identity from that user in `server/queues/tasks/RefreshDataTableTask.ts`
- [X] T097 [US5] Exclude identity results from refresh chains and from `server/queues/tasks/SweepDataTablesTask.ts`, and use the caller's identity in `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts`
- [X] T098 [US5] Add the Send reader identity switch and its `http` warning to `app/scenes/Settings/Data.tsx`, and the signed-in-only notice to `app/components/DataTable/DataTableView.tsx`
- [X] T099 [US5] Run quickstart scenario 8 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails

**Checkpoint**: No reader can receive another person's rows

---

## Phase 8: User Story 6 - Diagnose and fix a table (Priority: P3)

**Goal**: Editors can see what was sent and returned, without secrets, and repair the table

**Independent Test**: Quickstart scenario 9

- [X] T100 [P] [US6] Write tests in `server/routes/api/dataTables/dataTables.inspect.test.ts`: `update` required, placeholders for every sign-in method including echoes, the 64 KB limit, an identity reader's own record only, and no body or hidden columns for restricted grants
- [X] T101 [P] [US6] Write tests in `app/components/DataTable/curl.test.ts` for quoting of single quotes, shell characters and line breaks
- [X] T102 [US6] Add `dataTables.inspect` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`
- [X] T103 [P] [US6] Implement the cURL builder in `app/components/DataTable/curl.ts`
- [X] T104 [US6] Create `app/components/DataTable/DataTableInspector.tsx`, with the body as plain text and Copy as cURL. Open it from `DataTableToolbar.tsx` and from failed previews in `DataTableDialog.tsx`, in the same folder
- [X] T105 [US6] Use `inspect` in `app/components/DataTable/DataTableDialog.tsx` to edit columns when the connection is no longer available for new use (FR-007)
- [X] T106 [US6] Run quickstart scenario 9 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails

**Checkpoint**: A wrong path can be found and fixed without an admin

---

## Phase 9: User Story 7 - Publish and export live tables (Priority: P3)

**Goal**: Rows appear on shared pages and in exports, and imports restore the settings safely

**Independent Test**: Quickstart scenarios 10 and 11

### Tests for User Story 7

- [X] T107 [P] [US7] Extend `server/routes/app.test.ts`: rows are added after the HTML cache, are current after a refresh, and are gone once the share ends; no fetch occurs; public Markdown has rows but no settings
- [X] T108 [P] [US7] Add cases to `server/models/helpers/DocumentHelper.test.ts` and `server/queues/tasks/ExportMarkdownZipTask.test.ts`: static tables in HTML and Markdown, escaped cells, "Data not loaded yet", identity rows only for the exporting user, chosen columns only, no secrets, and no fetch
- [X] T109 [P] [US7] Write import tests in `server/queues/tasks/JSONAPIImportTask.test.ts` and `server/queues/tasks/MarkdownAPIImportTask.test.ts`: an entitled importer, an unavailable connection, another workspace, and a Sheets author with and without an earlier approval of the range

### Implementation for User Story 7

- [X] T110 [US7] Add HTML and Markdown rendering of stored rows to `server/models/helpers/DataTableHelper.ts`, and accept the rows as an option in `toHTML` and `toMarkdown` in `server/models/helpers/{DocumentHelper,ProsemirrorHelper}.tsx`. Insert HTML rows as an escaped string after serialization (R12). Load shared results when `toHTML` gets no option
- [X] T111 [US7] Pass the exporting user and rows through `server/queues/tasks/ExportDocumentTreeTask.ts`, the export routes in `server/routes/api/documents/documents.ts` and `server/routes/api/revisions/revisions.ts`. Pass `false` in `server/emails/snippets.ts` and `server/emails/templates/BaseEmail.tsx`
- [X] T112 [US7] Add rows after the HTML cache is read, and to public Markdown, in `server/routes/app.ts`
- [X] T113 [US7] Load tables with `shareId` on shared pages in `app/scenes/Shared/Document.tsx` and `app/components/DataTable/DataTableView.tsx`, with no refresh, settings or inspect controls
- [X] T114 [US7] Create grants for entitled importers in `server/queues/processors/ImportsProcessor.ts` and `server/queues/tasks/DocumentImportTask.ts` through `server/commands/dataTableAuthorizer.ts` (R10). Show one-click approval to the Sheets author, and the choose-a-source prompt otherwise, in `app/components/DataTable/DataTableView.tsx`
- [X] T115 [US7] Run quickstart scenarios 10 and 11 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill, including a custom domain if one can be set up, and fix what fails. Report that PDF output needs checking where the PDF exporter is available, since it is not in this repository

**Checkpoint**: Published and exported tables contain rows and no private settings

---

## Phase 10: User Story 8 - Stop access when a source or person goes away (Priority: P3)

**Goal**: Admins can find and reassign affected tables, and old results are deleted after 30 days

**Independent Test**: Quickstart scenarios 12 and 13

**Note**: Offboarding (T083) and connection deletion (T050) are already in place

### Tests for User Story 8

- [X] T116 [P] [US8] Write tests in `server/routes/api/dataTables/dataTables.unowned.test.ts`: every table of a suspended, deleted or demoted author is listed (SC-011); no title, path, sheet or range for documents the admin cannot read; `takeOver` needs `update` on each document and returns a result per table
- [X] T117 [P] [US8] Write `server/queues/tasks/CleanupDataTablesTask.test.ts` for unused and unavailable results on both sides of 30 days, and a source that becomes available again
- [X] T118 [P] [US8] Add `takeOver` cases to `server/routes/api/dataTableRequests/dataTableRequests.test.ts`: bulk creation, "not eligible" recipients, and no use of anyone's account before acceptance

### Implementation for User Story 8

- [X] T119 [US8] Add `dataTables.unowned` and `dataTables.takeOver` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`
- [X] T120 [US8] Support `takeOver` requests in `server/routes/api/dataTableRequests/dataTableRequests.ts`, and the matching text in `server/emails/templates/DataTableRequestEmail.tsx` and `app/components/Notifications/DataTableRequestActions.tsx`
- [X] T121 [US8] Implement `server/queues/tasks/CleanupDataTablesTask.ts` as a daily `CronTask` using `DataTableResult.unusedAt` and `DataTableResult.unavailableAt` (data-model.md)
- [X] T122 [US8] Add Needs a new owner to `app/scenes/Settings/Data.tsx`, with bulk selection, take over with the audience notice, and asking chosen members
- [X] T123 [US8] Run quickstart scenarios 12 and 13 from `specs/001-live-data-tables/quickstart.md` with the `verify-outline` skill and fix what fails

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Release Checks

**Purpose**: Checks across all stories, then removal of the preview flag

- [X] T124 Write a release test in `server/utils/dataSources/release.test.ts` that runs every sign-in method through redirects, pagination, echoes and failures, and searches API responses, shares, exports, stored rows, logs and error reports for secrets, reader emails and query strings (SC-009, FR-060). Include several readers, workspaces and Sheets authors (SC-010)
- [X] T125 [P] Check keyboard, screen reader and 375 px use of the settings page, dialog, table, inspector and notifications in `app/components/DataTable/` and `app/scenes/Settings/Data.tsx` with quickstart scenario 16, and fix what fails (FR-062)
- [X] T126 Run quickstart scenario 15, covering `DATA_TABLES_ENABLED=false` and Reach internal services off, and confirm the endpoint behavior in api.md. Then remove the `TeamFlag.DataTables` check from `server/models/Team.ts` in a separate change, to be merged only at general availability. *(Checked on 25 December 2026. The flag is still in place on purpose, as its removal belongs to that separate change.)*
- [X] T127 Run the "Performance" section of `specs/001-live-data-tables/quickstart.md`, record the medians and the 10 MB cold load, and fix `server/commands/dataTableLoader.ts` or `app/components/DataTable/DataTableView.tsx` if SC-002 is missed
- [X] T128 Run `yarn tsc`, `yarn lint`, `yarn format:check` and every test command in `specs/001-live-data-tables/quickstart.md`, and fix what fails

---

## Dependencies & Execution Order

### Phase order

```text
Setup ─► Foundational ─► US1 (MVP) ─┬─► US2
                                    ├─► US4 ─┬─► US3 ─► US8
                                    │        └─► US5
                                    └─► US6
                         US1, US2, US3, US5 ─► US7
                         all stories ─► Release checks
```

| Story | Needs | Why |
| --- | --- | --- |
| US1 | Foundational | |
| US2 | US1 | Uses its dialog, view and `preview` endpoint |
| US4 | US1 | Uses its view, toolbar and limiter |
| US3 | US1, US4 | Uses the dialog, and the failure states and refresh task from US4 |
| US5 | US1, US4 | Excludes identity results from refresh chains |
| US6 | US1 | Uses its dialog and toolbar. Identity cases in T100 need US5 |
| US7 | US1. Full coverage needs US2, US3 and US5 | Export and import cover all source types and identity |
| US8 | US3 | Uses Sheets grants and requests |

### Within a phase

- Tests come before the code they cover.
- Server work comes before the client work that calls it, except where both are marked [P].
- `dataTables.ts`, `schema.ts`, `DataTableDialog.tsx`, `DataTableView.tsx`, `RefreshDataTableTask.ts` and `RootStore.ts` are changed in several stories. Work on them in sequence, even when stories run in parallel.
- In Phase 2: T009 before T010 to T012; T013 before T014 to T018; T027 to T033 before T034; T036, T037 and T034 before T039 and T040; T012 before T041 to T044.
- In Phase 6: T082 before T083; T083 before T084; T086 before T089; T088 before T089.

### Rollout

The node and version bump (T012) must reach all collaboration servers before the feature is enabled for any workspace.

## Parallel Examples

```text
Foundational: T014, T015, T016, T017                 four models
              T022, T023, T024, T025                 fetch layer tests
              T027, T028, T029, T030                 fetch layer parts
US1:          T045, T046, T047                       tests
              T048, T049, T051, T055, T058           policy, presenter, limiter, store, CSV
US2:          T065 alongside US4's T069, T070, T071
US4:          T069, T070, T071                       tests
US3:          T078, T079, T080, T081                 tests
              T091, T092                             settings page, notification actions
US5:          T095 alongside US6's T101 and T103
US6:          T100, T101, T103                       tests, cURL builder
US7:          T107, T108, T109                       tests
US8:          T116, T117, T118                       tests
```

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational, including public redaction.
2. Complete US1, then stop and run quickstart scenarios 1, 2 and 14.
3. Enable the feature for a test workspace only.

US1 alone refreshes a table when a reader opens it after expiry. Background refresh and Refresh now arrive with US4, so complete US2 and US4 before inviting design partners.

### Incremental delivery

1. US2 and US4 complete the first design-partner release.
2. US3 and US5 add Sheets and per-person rows.
3. US6, US7 and US8 complete the feature. Until US7, shared pages load no rows and exports show only a placeholder.
4. Release checks must pass before the flag is removed.

## Decisions Made While Creating Tasks

1. Tests are included because `AGENTS.md` and the release criteria call for them.
2. US4 comes before US3, as in the plan, because Sheets failures use its retry and failure states.
3. The `data_table_requests` table and the notification column are created in US3, not Foundational, because nothing uses them earlier.
4. Offboarding (part of US8) is in US3, and connection deletion is in US1, so neither kind of access can exist without a way to end it.
5. `documents.templatize` and applying a template through `documents.update` also copy grants. The plan does not name these routes, but FR-012 covers them.
6. Send reader identity is refused until US5 is complete, so that no identity result can be stored as a shared one.
