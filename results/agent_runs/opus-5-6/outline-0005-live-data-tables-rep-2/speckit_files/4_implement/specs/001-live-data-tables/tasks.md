# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan requires tests for the security-critical rules before dependent code is merged, and the quickstart lists the automated checks that must pass.

**Organization**: Tasks are grouped by user story. Phases follow the priorities in the spec. Stories with equal priority follow the plan's delivery order, so US4 and US5 come before US3, and US7 before US6.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `R1`–`R24` are decisions in research.md. `FR-` and `SC-` numbers are in spec.md.
- Field rules live in data-model.md. Tasks cite them and do not repeat them.

## Decisions made while writing these tasks

Nobody was available to answer questions, so these were decided here:

1. **The workspace switch is a toggle at the top of Settings → Data.** The design adds the `dataTables` preference (R21) but names no screen for it. The page is therefore visible to admins while the workspace switch is off.
2. **Revocation ships in US3, not US7.** The plan requires it to ship together with Sheets. US7 holds the ownership list and requests.
3. **Unfinished options are refused by the server.** Until US6, `sendIdentity: true` is rejected. Until US3, sheet sources never load. Until US8, no table reaches a private address.
4. **Shared collection overviews also use the public form.** They are a public exit in `server/presenters/collection.ts` that the table in R18 does not list.
5. **Disconnecting Google deletes the tokens in the request.** Today `integrations.delete` only soft-deletes the integration, and a queued processor removes the tokens later. FR-055 needs more than that.
6. **Members can always disconnect their own Google account.** Today's integration policy refuses viewers, so someone demoted to viewer could not disconnect.

---

## Phase 1: Setup

**Purpose**: Switches, shared types and event names

- [X] T001 [P] Add `DATA_TABLES_ENABLED`, `DATA_TABLES_ALLOW_PRIVATE_NETWORK` (both `@Public` booleans, default `true`) and `WORKER_CONCURRENCY_DATA_TABLES` (default 5) to `server/env.ts`, and document them in `.env.sample`
- [X] T002 [P] Add `TeamPreference.DataTables` in `shared/types/team.ts` with default `false` in `shared/constants.ts`, and accept it in the `teams.update` preferences schema in `server/routes/api/teams/schema.ts`
- [X] T003 [P] Create `shared/types/dataTables.ts` with types for source kinds, block attributes, statuses, refresh intervals, failure codes, partial reasons and the `dataTables.info` response from contracts/api.md, and export it from `shared/types/index.ts`
- [X] T004 [P] Add the event types in contracts/api.md "Audit events" to `server/types.ts`, list them with `integrations.create` and `integrations.delete` in `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`, and ignore the new names in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`

---

## Phase 2: Foundational

**Purpose**: Storage, safe requests, the editor block and its public form

**⚠️ CRITICAL**: No user story can start before this phase is complete. The public form belongs here, because any document published without it would expose its settings.

### Storage

- [X] T005 Create migrations in `server/migrations/` for `data_connections`, `data_table_results`, `data_tables`, `data_table_approvals` and `data_table_ownership_requests`, in that order, with every column, foreign key, index and check constraint in data-model.md
- [X] T006 [P] Create the `DataConnection` model in `server/models/DataConnection.ts` with its header-name, site-change and version rules and secret erasure on delete, following data-model.md `DataConnection.teamId`, data-model.md `DataConnection.createdById`, data-model.md `DataConnection.name`, data-model.md `DataConnection.baseUrl`, data-model.md `DataConnection.authType`, data-model.md `DataConnection.authName`, data-model.md `DataConnection.secret`, data-model.md `DataConnection.sendIdentity`, data-model.md `DataConnection.collectionIds` and data-model.md `DataConnection.version`
- [X] T007 [P] Create the `DataTableResult` model in `server/models/DataTableResult.ts` with the key function from R5, cell cleaning for JSONB and a default scope without `inspection`, following data-model.md `DataTableResult.teamId`, data-model.md `DataTableResult.key`, data-model.md `DataTableResult.kind`, data-model.md `DataTableResult.connectionId`, data-model.md `DataTableResult.userId`, data-model.md `DataTableResult.columns`, data-model.md `DataTableResult.rows`, data-model.md `DataTableResult.rowCount`, data-model.md `DataTableResult.byteSize`, data-model.md `DataTableResult.isPartial`, data-model.md `DataTableResult.partialReason`, data-model.md `DataTableResult.fetchedAt`, data-model.md `DataTableResult.failedAt`, data-model.md `DataTableResult.failureCode`, data-model.md `DataTableResult.retryAfter`, data-model.md `DataTableResult.inspection`, data-model.md `DataTableResult.leaseId`, data-model.md `DataTableResult.leaseExpiresAt` and data-model.md `DataTableResult.lastUsedAt`
- [X] T008 [P] Create the `DataTable` model in `server/models/DataTable.ts` with its state transitions, following data-model.md `DataTable.teamId`, data-model.md `DataTable.documentId`, data-model.md `DataTable.tableId`, data-model.md `DataTable.kind`, data-model.md `DataTable.settingsHash`, data-model.md `DataTable.refreshInterval`, data-model.md `DataTable.connectionId`, data-model.md `DataTable.resultId`, data-model.md `DataTable.state`, data-model.md `DataTable.stateChangedAt`, data-model.md `DataTable.previousHolderId` and data-model.md `DataTable.lastViewedAt`
- [X] T009 [P] Create the `DataTableApproval` model in `server/models/DataTableApproval.ts`, following data-model.md `DataTableApproval.teamId`, data-model.md `DataTableApproval.documentId`, data-model.md `DataTableApproval.kind`, data-model.md `DataTableApproval.sourceHash`, data-model.md `DataTableApproval.connectionId`, data-model.md `DataTableApproval.userId`, data-model.md `DataTableApproval.source` and data-model.md `DataTableApproval.approvedById`
- [X] T010 Register the four models in `server/models/index.ts` and add builders for them to `server/test/factories.ts` (depends on T006–T009)
- [X] T011 Write model tests in `server/models/DataConnection.test.ts` and `server/models/DataTableResult.test.ts`: the secret is encrypted and absent from changesets and `toJSON`, a site change without a secret fails, each listed setting change raises `version`, deleting erases the secret, and result keys differ by workspace, version, row list and user (depends on T010)
- [X] T012 [P] Delete all five tables' rows explicitly in `server/commands/teamPermanentDeleter.ts`, with a case in `server/commands/teamPermanentDeleter.test.ts` (depends on T010)

### Safe requests

- [X] T013 [P] Extend `server/utils/fetch.test.ts`: `addressFilter` replaces the built-in rules for direct and proxied requests, `sensitive` keeps URLs and headers out of logs and errors, `pinAddress` connects to the checked address while keeping `Host` and TLS name, and defaults are unchanged (FR-037)
- [X] T014 Add `addressFilter`, `sensitive` and `pinAddress` to `server/utils/fetch.ts`, and let `server/utils/requestFilteringAgent/index.ts` accept a filter callback (R12, depends on T013)
- [X] T015 [P] Write `server/utils/dataTables/DataSourceAddressPolicy.test.ts` covering every row of the R13 table, IPv4-mapped IPv6, the server's own interfaces, Outline's own host names, cloud, and that `ALLOWED_PRIVATE_IP_ADDRESSES` is ignored
- [X] T016 Implement `server/utils/dataTables/DataSourceAddressPolicy.ts` with the rules in R13. Private reach is a parameter that defaults to off. Confirm the metadata address list against provider documentation (depends on T015)
- [X] T017 [P] Write `server/utils/dataTables/SecretRedactor.test.ts` and implement `server/utils/dataTables/SecretRedactor.ts` as described in R14: raw, percent-encoded, form-encoded, JSON-escaped and three Base64 alignments, plus the headers that are always replaced
- [X] T018 [P] Write `server/utils/dataTables/buildSourceUrl.test.ts` and implement `server/utils/dataTables/buildSourceUrl.ts` following "Building the address" in contracts/source-requests.md, including the refused paths in US1 scenario 7 and FR-029 for links
- [X] T019 [P] Extract delimiter detection from `server/converters/CsvConverter.ts` for reuse, and keep its existing tests passing
- [X] T020 [P] Write `server/utils/dataTables/rowsPath.test.ts` and implement `server/utils/dataTables/rowsPath.ts`: the path grammar in R15, own properties only, and discovery of candidate lists
- [X] T021 Write `server/utils/dataTables/parseRows.test.ts` and implement `server/utils/dataTables/parseRows.ts` for CSV and JSON following R15 and "Response" in contracts/source-requests.md (depends on T019, T020)
- [X] T022 Write `server/utils/dataTables/DataSourceClient.test.ts` covering credentials per site on redirects and pages, `Link`, `next` and `links.next` pages, loops, other-site pages, a failing later page, and time, size, page and row limits enforced while receiving compressed data
- [X] T023 Implement `server/utils/dataTables/DataSourceClient.ts` to contracts/source-requests.md, using `redirect: "manual"`, `sensitive`, `pinAddress` and the address policy on every hop, and redacting before parsing and again on cells (depends on T014, T016, T017, T018, T021, T022)

### Editor block and public form

- [X] T024 [P] Write `shared/editor/lib/dataTable.test.ts` and implement `shared/editor/lib/dataTable.ts`: the Zod schema for the attributes in contracts/data-table-block.md, `settingsKey`, canonical source for hashing, and reduction to the public form
- [X] T025 Write `shared/editor/nodes/DataTable.test.ts` for the Markdown contract: escaping in the settings comment, a missing closing comment, rows never read back, cell escaping, all four modes, and equal structure after parse, serialize, parse inside lists and blockquotes and after empty paragraphs
- [X] T026 Create the block rule in `shared/editor/rules/dataTables.ts`, and add the `dataTables` mode and rows map to `shared/editor/lib/markdown/serializer.ts` (depends on T024, T025)
- [X] T027 Create the `data_table` node in `shared/editor/nodes/DataTable.tsx` with insert and update commands, `toDOM`/`parseDOM`, empty `leafText` and a `RepairPlugin` for missing or repeated IDs. Add it to `richExtensions` in `shared/editor/nodes/index.ts`, and raise the major version in `shared/editor/version.ts` (depends on T026)
- [X] T028 Create `shared/editor/components/DataTable/index.tsx` with placeholders for disabled, invalid settings, template, collection overview and no data yet. A `null` source counts as public content (R23, depends on T027)
- [X] T029 Create `server/models/helpers/DataTableHelper.ts` with block lookup by ID (first match wins), `toPublic`, and `isEnabled(team)` combining the instance and workspace switches, with tests in `server/models/helpers/DataTableHelper.test.ts` (depends on T010, T024)
- [X] T030 Write a leak test in `server/models/helpers/DataTableHelper.test.ts` that saves a table with marker values and searches for them in shared document JSON, legacy-version Markdown, shared collection JSON, `.md` and `Accept` Markdown, bot HTML, exported HTML, email HTML and `documents.text` (depends on T029)
- [X] T031 Apply `toPublic` in `server/models/helpers/DocumentHelper.tsx` (public `toJSON`, public Markdown) and `server/models/helpers/ProsemirrorHelper.tsx` (`toHTML`, `toStaticHTML`), and use them from `server/presenters/document.ts`, `server/presenters/collection.ts` and `server/routes/app.ts` (R18, depends on T030)
- [X] T032 Use the `omit` mode everywhere `documents.text` is stored: `server/queues/tasks/DocumentUpdateTextTask.ts`, `server/commands/documentCreator.ts`, `restoreFromRevision` in `server/models/Document.ts`, `applyMarkdownToDocument` in `server/models/helpers/DocumentHelper.tsx` and `server/queues/processors/ImportsProcessor.ts`. Keep settings in the text returned by `server/commands/documentImporter.ts`, which is parsed again (depends on T031)
- [X] T033 Add cases to `server/commands/documentUpdater.test.ts` and `server/mcp/tools/documents.test.ts` showing that Markdown replace, append and patch edits leave an untouched data table's settings unchanged (depends on T032)

**Checkpoint**: Documents can hold data tables safely. Nothing is fetched yet.

---

## Phase 3: User Story 1 - Show live rows from a connected source (Priority: P1) 🎯 MVP

**Goal**: An admin connects a source, an editor inserts a table from it, and every reader sees current rows.

**Independent Test**: Quickstart scenario 1. Connect a test source, insert a table as a non-admin editor, open it as a viewer, and confirm that rows match and update after the interval. Use a public test source until US8.

### Tests for User Story 1

> Write these first and confirm that they fail.

- [X] T034 [P] [US1] Write `server/commands/dataTableResolver.test.ts`: other workspace, unavailable collection, crafted content, approval kept after a move or narrowed availability, a new path needing current availability, documents without a collection, invalid blocks, a deleted connection, and both switches
- [X] T035 [P] [US1] Write `server/commands/dataTableLoader.test.ts`: one request for simultaneous loads, a lost lease cannot overwrite, a failure keeps earlier rows and sets `retryAfter`, a new `version` does not match old results, authorization is repeated in the worker, and logs contain no URL, email or rows
- [X] T036 [P] [US1] Write `server/routes/api/dataConnections/dataConnections.test.ts`: roles, API keys refused, secret never returned, hidden collection count, foreign collection IDs refused, `test` needing the secret for another site, rate limit and audit events
- [X] T037 [P] [US1] Write `server/routes/api/dataTables/dataTables.test.ts` for `info`, `preview`, `approve` and `refresh`: document access, only chosen columns sent, 404 for tables not in the content, status values, failure details for editors only, nothing stored by preview, slug document IDs, and 429 with `Retry-After`
- [X] T038 [P] [US1] Extend `server/queues/tasks/base/CronTask.test.ts`, `server/queues/tasks/base/BaseTask.test.ts` and `server/routes/api/cron/cron.test.ts`: minute tasks run only for `cron.minute`, get no stagger delay, daily tasks no longer run for `cron.minute`, and a task can choose its queue

### Queue and scheduler

- [X] T039 [P] [US1] Add the `dataTables` queue (one attempt) to `server/queues/index.ts`, an overridable queue to `server/queues/tasks/base/BaseTask.ts`, and process it with its own concurrency and health monitor in `server/services/worker.ts`. List it in `server/services/admin.ts`
- [X] T040 [P] [US1] Add `TaskInterval.Minute` to `server/queues/tasks/base/CronTask.ts`, `server/services/cron.ts` and `server/routes/api/cron/cron.ts`. Return a zero delay for a zero stagger window, because the current remainder calculation would give `NaN`
- [X] T041 [P] [US1] Add a timing method to `server/logging/Metrics.ts`

### Server

- [X] T042 [P] [US1] Create `server/policies/dataConnection.ts` with the "Who" column of contracts/api.md "Connections", and register it in `server/policies/index.ts`
- [X] T043 [P] [US1] Create `server/presenters/dataConnection.ts` with admin, member and `available` forms, and export it from `server/presenters/index.ts`
- [X] T044 [P] [US1] Create `server/utils/dataTables/DataTableRateLimiter.ts`, keyed on user ID in `Redis.ephemeralClient` and always on (R20), with a collocated test
- [X] T045 [US1] Implement `server/commands/dataTableResolver.ts` for connection sources: load the block from `document.content`, validate, check the workspace, switches, availability and approvals, record a connection approval only while available, upsert the `DataTable` row, and return a status or result key. Sheet and link sources return no key yet (R2, R3, depends on T034)
- [X] T046 [US1] Implement `server/commands/dataTableLoader.ts`: resolve again, take the 90-second lease, fetch, save where `leaseId` matches, or save only the failure. Write the log line and the metrics in plan.md "Logs and metrics" (R6, R9, depends on T035, T041, T045)
- [X] T047 [US1] Implement `server/commands/dataTablePreviewer.ts` for unsaved previews (first page, up to 50 rows, all columns, candidate paths) and connection tests, using the resolver's checks and storing nothing (depends on T045)
- [X] T048 [US1] Create `server/queues/tasks/LoadDataTableTask.ts` on the new queue. Use the result ID as `jobId`, and allow at most 2 loads per source site. When a site is full, requeue with a short delay under a different job ID, as Bull drops a job whose ID is still active (R7, depends on T039, T046)
- [X] T049 [US1] Create `server/queues/tasks/RefreshDataTablesTask.ts`, run each minute with a minute-based `jobId`: select up to 500 due tables viewed in the last 7 days, oldest first, using the shortest interval per result and `retryAfter`. Skip manual-only tables, archived or deleted documents, and workspaces where the feature is off. Test in `server/queues/tasks/RefreshDataTablesTask.test.ts` (R8, FR-042, depends on T040, T048)
- [X] T050 [US1] Create `server/queues/processors/DataTablesProcessor.ts` to keep `DataTable` rows and connection approvals in step with document events, clearing `resultId` when `settingsHash` changes, with tests in `server/queues/processors/DataTablesProcessor.test.ts` (R4, depends on T045)
- [X] T051 [US1] Create `server/queues/tasks/CleanupDataTablesTask.ts` with the four rules in data-model.md "Retention", with tests in `server/queues/tasks/CleanupDataTablesTask.test.ts` that each rule keeps results a `ready` table still uses (FR-008, FR-047, depends on T010)
- [X] T052 [US1] Create the `dataConnections` routes in `server/routes/api/dataConnections/` (`index.ts`, `schema.ts`, `dataConnections.ts`) and mount them in `server/routes/api/index.ts`. Reject `sendIdentity: true` until US6, set the 20-second `timeout()` on `test`, and on delete mark affected tables `source_removed` in the same transaction (depends on T036, T042, T043, T044, T047)
- [X] T053 [US1] Create `server/presenters/dataTable.ts` and the `dataTables` routes `info` (signed-in readers), `preview`, `approve` (connections) and `refresh` in `server/routes/api/dataTables/`, and mount them in `server/routes/api/index.ts`. Follow the rules in contracts/api.md, count views, and queue stale loads with `scheduleOptional` (depends on T037, T044, T047, T048, T052)

### Client

- [X] T054 [P] [US1] Create `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T055 [US1] Create `app/stores/DataTablesStore.ts` with `KeyedCoalescedFetch`, the polling steps in R10, a request on expiry while the tab is visible, and the `settingsKey` rule in R11. Register it in `app/stores/RootStore.ts` and test it in `app/stores/DataTablesStore.test.ts` (depends on T054)
- [X] T056 [US1] Create `app/scenes/Settings/Data.tsx` with the workspace toggle, connection list, and create, edit, test and delete forms. Include the `http` warning, the editor-access notice, the creator-inactive warning, and re-entry of the secret (FR-001 to FR-009). Add Settings → Data to `app/hooks/useSettingsConfig.ts`: admins always, members when the feature is on, guests never (depends on T052, T054)
- [X] T057 [US1] Build the table view in `shared/editor/components/DataTable/`: loaded lazily, reserved height, virtual rows, on-screen sort and filter that leave the document unchanged, age label, stale and failure warnings, partial-result and missing-column notices, plain-text cells, **Refresh now** for editors, and accessible table roles (R22, FR-018, FR-021, FR-039, FR-043, depends on T028, T055)
- [X] T058 [US1] Create `app/editor/components/DataTableDialog/` to pick a connection and path, preview, choose and rename columns, pick a row list and interval, and insert or edit a table. Keep preview rows on screen until the server knows the new settings (FR-013, R11, depends on T053, T055)
- [X] T059 [US1] Add the `/data` item to `app/editor/menus/block.tsx`, shown only in documents while the feature is on, and open the dialog from it and from the block's settings button in `app/editor/index.tsx` (R23, depends on T057, T058)
- [X] T060 [US1] Run quickstart scenarios 1 and 10 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md`, with the test source on a public address (depends on T049, T050, T056, T059)

**Checkpoint**: US1 works on its own and can go to beta workspaces.

---

## Phase 4: User Story 2 - Quick table from a public link (Priority: P2)

**Goal**: An editor inserts a table from a public CSV or JSON link with no admin involved.

**Independent Test**: Quickstart scenario 2, in a workspace with no connections.

- [X] T061 [P] [US2] Add link cases to `server/commands/dataTableResolver.test.ts` and `server/routes/api/dataTables/dataTables.test.ts`: private addresses blocked directly, by redirect and by DNS, also when listed in `ALLOWED_PRIVATE_IP_ADDRESSES`; usernames and other schemes refused; tables with different row lists do not share rows
- [X] T062 [US2] Support link sources in `server/commands/dataTableResolver.ts`, `server/commands/dataTableLoader.ts` and `server/commands/dataTablePreviewer.ts`, always with public addresses only and no approval (depends on T061)
- [X] T063 [US2] Add **From a link** to `app/editor/components/DataTableDialog/`, with a picker for the JSON row list and a clear message for blocked addresses (depends on T062)
- [X] T064 [US2] Run quickstart scenario 2 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md`. The cases with internal reach turned on wait for T118 (depends on T063)

**Checkpoint**: US1 and US2 both work.

---

## Phase 5: User Story 4 - Diagnose and fix a table (Priority: P2)

**Goal**: An editor can see what was sent and received, and repair a table without seeing its secret.

**Independent Test**: Quickstart scenario 4. Break a path, then find the cause and repair it as a non-admin editor.

- [X] T065 [P] [US4] Write `server/utils/dataTables/toCurl.test.ts`: quoting of hostile paths, links and headers, `--globoff`, `--path-as-is`, and a placeholder for every sign-in method. Run the generated command in a shell with a stub `curl` to show that nothing else executes
- [X] T066 [P] [US4] Add inspection cases to `server/routes/api/dataTables/dataTables.test.ts`: editors only, secret absent for every sign-in method against an echoing source, session cookies replaced, and a secret split by the 64 KB cut not partly shown
- [X] T067 [US4] Implement `server/utils/dataTables/toCurl.ts` as described in R14 (depends on T065)
- [X] T068 [US4] Build the redacted inspection record in `server/utils/dataTables/DataSourceClient.ts` for successes and failures, and save it to data-model.md `DataTableResult.inspection` in `server/commands/dataTableLoader.ts` (depends on T067)
- [X] T069 [US4] Add `dataTables.inspect`, and return `inspection` from `dataTables.preview`, including failed previews, in `server/routes/api/dataTables/dataTables.ts` (depends on T066, T068)
- [X] T070 [US4] Create `app/editor/components/DataTableDialog/Inspector.tsx` with request, response, parse result and **Copy as cURL**, showing bodies as plain text only. Open it from the block and from the dialog's preview (FR-065, FR-068, depends on T069)
- [X] T071 [US4] Run quickstart scenario 4 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md` (depends on T070)

**Checkpoint**: Editors can repair tables themselves.

---

## Phase 6: User Story 5 - Live tables on shared pages and in exports (Priority: P2)

**Goal**: Visitors see a recent result, and exports contain the rows.

**Independent Test**: Quickstart scenario 5. Publish a page, open it signed out, and export it in each available format.

### Tests for User Story 5

- [X] T072 [P] [US5] Add share cases to `server/routes/api/dataTables/dataTables.test.ts`: active, revoked, expired and non-including shares, custom domains, public form for signed-in callers, hidden states returned as `ok`, no load started, `lastViewedAt` updated, and the visitor rate limit
- [X] T073 [P] [US5] Extend the leak test in `server/models/helpers/DataTableHelper.test.ts` so that every public exit is also checked with stored rows and an unselected marker column (FR-020, FR-061)
- [X] T074 [P] [US5] Add export cases to `server/queues/tasks/ExportMarkdownZipTask.test.ts` and `server/routes/api/documents/documents.test.ts`: rows or a notice in HTML and Markdown, hostile cell text made inert, and no requests to sources
- [X] T075 [P] [US5] Add re-import cases to `server/commands/documentImporter.test.ts` and `server/queues/tasks/JSONAPIImportTask.test.ts`: settings survive in the same workspace, and another workspace's connection shows "Source removed" and sends nothing

### Implementation for User Story 5

- [X] T076 [US5] Support `shareId` in `dataTables.info` in `server/routes/api/dataTables/dataTables.ts` using `loadPublicShare`, following rule 4 in contracts/api.md, and add the public form to `server/presenters/dataTable.ts` (depends on T072)
- [X] T077 [US5] Add loading of stored rows for a whole document to `server/models/helpers/DataTableHelper.ts`: a map of table ID to chosen columns, rows, age or notice, always through the resolver and never fetching (depends on T073)
- [X] T078 [US5] Render that map as escaped static tables in `server/models/helpers/ProsemirrorHelper.tsx` by replacing placeholder elements after rendering, and pass it through `toHTML`, `toStaticHTML` and the `export` and `public` Markdown modes in `server/models/helpers/DocumentHelper.tsx` (R19, depends on T077)
- [X] T079 [US5] Pass rows to exports in `server/queues/tasks/ExportDocumentTreeTask.ts`, and in the download routes `server/routes/api/documents/documents.ts` and `server/routes/api/revisions/revisions.ts` (depends on T074, T078)
- [X] T080 [US5] Add rows to shared Markdown and bot HTML in `server/routes/app.ts`, and add the newest `fetchedAt` to the cache key in `server/utils/RedisPrefixHelper.ts` (depends on T078)
- [X] T081 [US5] Make imported tables pass the re-import cases by correcting any path that drops settings in `server/commands/documentImporter.ts` and `server/queues/processors/ImportsProcessor.ts` (FR-064, depends on T075)
- [X] T082 [US5] Add `dataTables.export` to `server/routes/api/dataTables/dataTables.ts` with `CSVHelper`, visible columns only and the `download` policy, with tests for formula cells in `server/routes/api/dataTables/dataTables.test.ts` (FR-019, FR-021)
- [X] T083 [US5] Show rows on shared pages in `shared/editor/components/DataTable/` through `useShare`, with the "Updated … ago" label, "Data not loaded yet" and no refresh, inspect or settings controls. Add **Download CSV** for people who may download (depends on T076, T082)
- [X] T084 [US5] Run quickstart scenario 5 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md` (depends on T079, T080, T081, T083)

**Checkpoint**: Tables work for visitors and in exports. PDF needs a check in the enterprise build.

---

## Phase 7: User Story 3 - Share a Google Sheet range without sharing the sheet (Priority: P2)

**Goal**: A member publishes one range from their own Google account, and nobody can use the account for anything else. Includes immediate revocation when a member leaves.

**Independent Test**: Quickstart scenario 3. As A, add a range. As B, confirm that rows are visible and that no change B makes returns another cell.

**Before starting**: Product should confirm the spec's departures from the PRD (plan.md "Risks").

### Tests for User Story 3

- [X] T085 [P] [US3] Write `plugins/googlesheets/server/api/googlesheets.test.ts`: state and nonce checks, a callback by a different member refused, guests and API keys refused, requested scopes, and one integration per member
- [X] T086 [P] [US3] Write `plugins/googlesheets/server/GoogleSheetsProvider.test.ts`: `invalid_grant` and `401` mark reconnection, `403` and `404` are ordinary failures, redirects are refused, named ranges are refused, and a revocation before the request or before saving discards the load
- [X] T087 [P] [US3] Add sheet cases to `server/commands/dataTableResolver.test.ts`: a `holder` in content is ignored, a new range or a copied document needs approval, changed columns do not, and previews use the caller's own account
- [X] T088 [P] [US3] Write `server/commands/dataTableApprover.test.ts`: the caller always becomes the holder, `acknowledged` is required, API keys are refused, and an audit event is recorded
- [X] T089 [P] [US3] Add revocation cases to `server/models/User.test.ts`: suspending or deleting a member removes Sheets approvals and tokens in the same transaction, a rollback restores both, and reactivation restores neither (SC-011)

### Implementation for User Story 3

- [X] T090 [P] [US3] Add `IntegrationService.GoogleSheets` with the value `googleSheets` in `shared/types/integrations.ts`, and `Hook.DataTableProvider` with its value type in `server/utils/PluginManager.ts`
- [X] T091 [US3] Create `plugins/googlesheets/plugin.json`, `plugins/googlesheets/server/env.ts` (falling back to the sign-in credentials), `plugins/googlesheets/server/index.ts` and `plugins/googlesheets/shared/GoogleSheetsUtils.ts`, registering nothing when credentials are missing. Document the variables in `.env.sample` (depends on T090)
- [X] T092 [US3] Implement `googlesheets.connect` and `googlesheets.callback` in `plugins/googlesheets/server/api/googlesheets.ts` with its schema, storing a `LinkedAccount` integration and its authentication as described in R16. Do not send `include_granted_scopes` (depends on T085, T091)
- [X] T093 [US3] Implement `plugins/googlesheets/server/GoogleSheetsProvider.ts` to "Google Sheets" in contracts/source-requests.md, re-reading member, approval and integration before each request and before saving (R17, depends on T086, T092)
- [X] T094 [US3] Implement `server/commands/dataTableApprover.ts` for sheet and connection approvals, and accept sheets in `dataTables.approve` in `server/routes/api/dataTables/dataTables.ts` (depends on T088)
- [X] T095 [US3] Support sheet sources through the provider hook in `server/commands/dataTableResolver.ts`, `server/commands/dataTableLoader.ts` and `server/commands/dataTablePreviewer.ts`, and return `approval_required`, `reconnect_required`, `holder` and `canApprove` from `server/presenters/dataTable.ts` (depends on T087, T093, T094)
- [X] T096 [US3] Add hooks to `server/models/User.ts` that, on suspension and deletion, remove Sheets approvals and tokens, set data-model.md `DataTable.previousHolderId` and mark tables `owner_required` in the same transaction (R17, depends on T089, T095)
- [X] T097 [US3] Delete the tokens in the request itself when a Sheets integration is disconnected, and mark its tables `reconnect_required`, in `server/models/Integration.ts`. Let every owner delete their own linked account in `server/policies/integration.ts`. Test both in `server/routes/api/integrations/integrations.test.ts` (FR-055, depends on T092)
- [X] T098 [US3] Call Google's revoke endpoint on disconnect only when a separate Sheets client is configured, in `plugins/googlesheets/server/uninstall.ts`. Confirm first that Google revokes per OAuth client (R16). The queued uninstall hook runs after T097 has deleted the tokens, so call this from `afterCommit` in `server/models/Integration.ts` with the token held in memory. Log a failed call without the token, and do not fail the disconnect (depends on T097)
- [X] T099 [P] [US3] Create `plugins/googlesheets/client/index.tsx`, `plugins/googlesheets/client/Icon.tsx` and `plugins/googlesheets/client/Settings.tsx` for connecting and disconnecting, visible to every member but not guests (depends on T091)
- [X] T100 [US3] Add **Google Sheet** to `app/editor/components/DataTableDialog/` with sheet link and range, the visibility notice that must be accepted, the current holder and **Use my Google account** (FR-050, FR-054, depends on T095)
- [X] T101 [US3] Show "approval required", with the reason, and "Reconnect Google" to editors, and the last rows with their age to readers, in `shared/editor/components/DataTable/` (FR-052, FR-055, depends on T095)
- [X] T102 [US3] Run quickstart scenario 3 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md`. It needs a Google OAuth client; without one, use a stub for Google's endpoints and record that the real service was not tested (depends on T096, T098, T099, T100, T101)

**Checkpoint**: Sheets can be released. Members who leave lose access at once.

---

## Phase 8: User Story 7 - Clean offboarding (Priority: P3)

**Goal**: Tables of departed members keep their last result while admins find new owners.

**Independent Test**: Quickstart scenario 7. Suspend a member who owns Sheets tables, then give the tables new owners.

- [X] T103 [P] [US7] Create `server/models/DataTableOwnershipRequest.ts` and register it in `server/models/index.ts` and `server/test/factories.ts`, following data-model.md `DataTableOwnershipRequest.teamId`, data-model.md `DataTableOwnershipRequest.dataTableId`, data-model.md `DataTableOwnershipRequest.requestedById`, data-model.md `DataTableOwnershipRequest.userId`, data-model.md `DataTableOwnershipRequest.sourceHash` and data-model.md `DataTableOwnershipRequest.status`
- [X] T104 [P] [US7] Add ownership cases to `server/routes/api/dataTables/dataTables.test.ts`: roles, titles hidden for documents the admin cannot read, a changed `sourceHash` failing alone, nothing loaded before acceptance, only the person asked can accept, and they must be able to read the document both times
- [X] T105 [US7] Add takeover, request and response to `server/commands/dataTableApprover.ts`, handling each table separately and cancelling open requests once a table has an owner (R24, depends on T103, T104)
- [X] T106 [US7] Add `orphaned`, `takeOver`, `requestOwner`, `ownershipRequests` and `respondToRequest` to `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts` (depends on T105)
- [X] T107 [US7] Show the last result for 30 days and then a placeholder for `owner_required` and `source_removed`, in `server/commands/dataTableResolver.ts` and `shared/editor/components/DataTable/`, with a case in `server/commands/dataTableResolver.test.ts` (FR-057)
- [X] T108 [US7] Add **Needs a new owner** to `app/scenes/Settings/Data.tsx` with multiple selection, takeover, and asking a member. List a member's own pending requests in `plugins/googlesheets/client/Settings.tsx`, showing the exact spreadsheet and range before accepting (FR-058, depends on T106)
- [X] T109 [US7] Run quickstart scenario 7 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md` (depends on T107, T108)

**Checkpoint**: Offboarding is complete.

---

## Phase 9: User Story 6 - Rows for the person reading (Priority: P3)

**Goal**: A connection can return different rows to each reader, and nobody sees another person's rows.

**Independent Test**: Quickstart scenario 6. Two members open the same document in every order and each sees only their own rows.

- [X] T110 [P] [US6] Add identity cases to `server/commands/dataTableLoader.test.ts` and `server/routes/api/dataTables/dataTables.test.ts`: separate rows per member in every order of opening, refreshing, previewing, inspecting and CSV export; identity headers removed on other sites; client-supplied identity ignored; no background load; notices in shares and exports; and no old rows after switching the setting (SC-010)
- [X] T111 [US6] Support identity connections in `server/commands/dataTableResolver.ts`, `server/commands/dataTableLoader.ts`, `server/commands/dataTablePreviewer.ts` and `server/queues/tasks/LoadDataTableTask.ts`: the reader in the result key, headers from the authenticated member, data-model.md `DataTable.resultId` left null, and no job without a viewer (FR-010 to FR-012, depends on T110)
- [X] T112 [US6] Return `identity_only` for shares in `server/presenters/dataTable.ts`, write the notice in `server/models/helpers/DataTableHelper.ts`, and limit `inspect` and `export` to the caller's own result in `server/routes/api/dataTables/dataTables.ts` (depends on T111)
- [X] T113 [US6] Accept `sendIdentity` in `server/routes/api/dataConnections/schema.ts`, add **Send reader identity** with its explanation to `app/scenes/Settings/Data.tsx`, and show the notice in `shared/editor/components/DataTable/` (depends on T112)
- [X] T114 [US6] Run quickstart scenario 6 with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md` (depends on T113)

**Checkpoint**: Identity connections are safe to offer.

---

## Phase 10: User Story 8 - Control what Outline may reach (Priority: P3)

**Goal**: Self-hosted workspaces can use internal services, within limits set by admins and operators.

**Independent Test**: Quickstart scenario 8. Load from a private address with the preference on and off, and confirm that protected addresses are always refused.

- [X] T115 [P] [US8] Add cases to `server/commands/teamUpdater.test.ts` and `server/utils/dataTables/DataSourceClient.test.ts`: the preference refused on cloud, the operator switch overriding it, private reach only for the base URL's own site, and redirects from it limited to public addresses
- [X] T116 [US8] Add `TeamPreference.DataTablesInternalNetwork` (default on) to `shared/types/team.ts`, `shared/constants.ts` and `server/routes/api/teams/schema.ts`. Refuse it on cloud in `server/commands/teamUpdater.ts`, and pass the combined decision from R13 to the address policy in `server/commands/dataTableLoader.ts` and `server/commands/dataTablePreviewer.ts` (depends on T115)
- [X] T117 [US8] Add **Reach internal services** to `app/scenes/Settings/Data.tsx`: hidden on cloud, and disabled with an explanation when the operator has turned it off. Tell editors why a request was blocked in `shared/editor/components/DataTable/` (depends on T116)
- [X] T118 [US8] Run quickstart scenario 8, and the remaining cases of scenario 2, with the `verify-outline` skill, following `specs/001-live-data-tables/quickstart.md` (depends on T117)

**Checkpoint**: All user stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T119 [P] Write a release security test in `server/routes/api/dataTables/dataTables.security.test.ts` that goes through every endpoint, export and captured log at `silly` level, for each role, looking for connection secrets, Google tokens, other readers' rows and unapproved cells (SC-009, SC-010)
- [X] T120 [P] Extend `server/utils/dataTables/DataSourceAddressPolicy.test.ts` with end-to-end attempts through redirects, pages, DNS changes and proxies, for links and for cloud (SC-012)
- [X] T121 [P] Confirm that turning the feature off stops queued, scheduled, previewed and tested requests and keeps settings, in `server/queues/tasks/LoadDataTableTask.test.ts` (FR-069)
- [X] T122 [P] Describe the new queue, the minute schedule and outbound request rules in `docs/ARCHITECTURE.md` and `docs/SERVICES.md`
- [X] T123 Measure quickstart scenarios 9 and 11 from `specs/001-live-data-tables/quickstart.md`: limits, one request per interval for thirty documents, page load within 50 ms, 5,000-row scrolling and sorting, and background freshness under load (SC-003 to SC-006). Fix what misses its target
- [X] T124 Run the commands under "Automated checks" in `specs/001-live-data-tables/quickstart.md`, `yarn format`, and the existing `fetch`, `cron`, `documents`, `shares`, `teams` and export tests
- [X] T125 Write the release notes in the pull request description, using plan.md and `specs/001-live-data-tables/research.md` (R8, R12): internal reach is on by default for self-hosted, `cron.minute` must now be called every minute and no longer runs daily tasks, proxies that filter by host name refuse pinned addresses, and the new variables
  - No pull request was made in this step, so the notes to paste into its description are kept here:
    - Self-hosted installations: **Reach internal services** is on by default, so connections that an admin adds can reach private network addresses. Turn it off in Settings → Data, or for all workspaces with `DATA_TABLES_ALLOW_PRIVATE_NETWORK=false`. Links can only reach public addresses.
    - If you do not run the `cron` service, `/api/cron.minute` must now be called every minute. It no longer runs the daily tasks, so `/api/cron.daily` must be called too.
    - Requests of data tables are sent through a proxy to the address that was checked. Proxies that filter by host name refuse them, so allow the addresses instead.
    - New variables: `DATA_TABLES_ENABLED`, `DATA_TABLES_ALLOW_PRIVATE_NETWORK`, `WORKER_CONCURRENCY_DATA_TABLES`, `GOOGLE_SHEETS_CLIENT_ID` and `GOOGLE_SHEETS_CLIENT_SECRET`.
    - The editor version is 18.0.0, so open tabs are asked to reload.

---

## Dependencies & Execution Order

### Phase order

```text
Setup → Foundational → US1 ─┬─► US2
                            ├─► US4 ──────────┐
                            ├─► US5 ──────────┼─► US6
                            ├─► US3 ─► US7    │
                            └─► US8           │
                                 all ─────────┴─► Polish
```

- **Foundational** blocks every story.
- **US1** holds the resolver, loader, queue, endpoints, table view and dialog, so every other story builds on it.
- **US2, US3, US4, US5 and US8** need only US1.
- **US7** needs US3, because only Sheets tables have an owner.
- **US6** needs US4 and US5, because it changes the inspector, shares, exports and CSV.
- **Polish** T119 needs all stories. T122 can start after US1.

### Within a story

Tests come first and must fail. Then models, commands, endpoints and client, and last the browser check.

### Shared files

Different stories change `dataTableResolver.ts`, `dataTableLoader.ts`, the `dataTables` routes, `DataTableDialog/`, `app/scenes/Settings/Data.tsx` and `shared/editor/components/DataTable/`. Teams working on stories in parallel should merge often and expect conflicts there.

---

## Parallel Examples

| Phase | Can run together |
|---|---|
| Setup | T001, T002, T003, T004 |
| Foundational | T006–T009 after T005; T013, T015, T017, T018, T019, T020 and T024 at any time |
| US1 | Tests T034–T038; then T039–T044 and T054 |
| US2 | T061 alone; the story is sequential and can run beside US4 |
| US4 | T065 and T066 |
| US5 | T072–T075; then T076, T077, T081 and T082, taking turns in shared files |
| US3 | T085–T090; T099 beside T092–T098 |
| US7 | T103 and T104 |
| US6 | T110 alone; the story is sequential |
| US8 | T115 alone; the story can run beside US7 |
| Polish | T119–T122 |

```text
# Example: start User Story 1
Task: "Write server/commands/dataTableResolver.test.ts"
Task: "Write server/commands/dataTableLoader.test.ts"
Task: "Write server/routes/api/dataConnections/dataConnections.test.ts"
Task: "Write server/routes/api/dataTables/dataTables.test.ts"
Task: "Extend the CronTask, BaseTask and cron route tests"
```

---

## Implementation Strategy

### MVP

1. Complete Setup, Foundational and US1 (T001–T060).
2. Stop and validate with quickstart scenarios 1 and 10.
3. Turn the workspace switch on for selected beta workspaces. Shared pages show a placeholder until US5.

### Incremental delivery

1. US2 and US4 next: no setup needed, and editors can help themselves.
2. US5: shared pages and exports.
3. US3 with revocation, once Google has approved the scope. The beta can start without it.
4. US7 before general availability, then US6 and US8.
5. Polish before general availability.

### Outside these tasks

- Applying for Google's approval of the spreadsheet scope. Start now, as it can delay the beta.
- Confirming the 13 departures from the PRD with Product.
- Checking PDF export in the enterprise build.
- Turning `dataTables` on by default at general availability.
- SC-001, SC-002, SC-007 and SC-008, which are measured after release or in user testing.
