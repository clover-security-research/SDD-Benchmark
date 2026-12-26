---

description: "Task list for implementing Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md, contracts/editor-block.md, quickstart.md

**Tests**: Included. plan.md (gate G11, "Design Notes That Drive Tasks") and quickstart.md ("The suites must include the security cases marked **[test]**") name the test files and the cases they must contain, so each story has test tasks that are written first and must fail before implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing monorepo, extended in place (plan.md "Project Structure"): `server/`, `app/`, `shared/`, `plugins/google/`.
- Tests are collocated `.test.ts` files next to the code. No new test directory. Run one file with `yarn test <path>`.
- Server test files that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
- Migrations are created with `yarn sequelize migration:create --name=<name>` and land in `server/migrations/`.
- Field constraints are defined once in `data-model.md`. Tasks cite them as `Entity.field` and do not repeat them.
- Research decisions are cited as R1 to R18 (research.md); requirements as FR-nnn (spec.md).
- Repository rules in `AGENTS.md` apply to every task (JSDoc on exports, no `any`, no type assertions, no new Markdown files outside `specs/`, no manual translation strings).

## Decisions made while generating tasks

Nobody was available to answer questions. These choices were made here and can be revisited:

- **Tests are in scope** for the reason given above.
- **Phases follow spec.md priority order** (US1 to US9). plan.md's "Suggested Delivery Order" differs slightly (US3 and US5 before US6, then US4 and US8, then US7 and US9); both orders are valid because of the dependencies listed at the end of this file.
- **Masking is built with the fetcher in Phase 2**, not with the inspector in US5, because results and inspection records are stored from US1 onward and plan.md requires "mask before store".
- **`dataConnections.delete` (secret nulled, `purgeAt` stamped) is built in US1** with the rest of connection management. US8 adds the "Source removed" placeholder, the 30-day retention checks and the removal of expired connections.
- **The per-key lock is built in Phase 2** with the first inline fetch; US2 adds expiry, background refresh and **Refresh now** on top of it.
- **All six audit event names are declared once in Phase 1**, because they share one union type and one audit list.

## Decisions made while implementing

Nobody was available to answer questions. These choices were made during `/speckit-implement` and can be revisited:

- **`sourceType` and `authType` are string columns** validated by the models, not PostgreSQL enums, so adding a source or sign-in method later needs no type migration.
- **The five-minute period is `TaskInterval.FiveMinutes = "five_minutes"`**, called as `cron.five_minutes`. An hourly call also runs five-minute tasks while no five-minute call has been seen; a daily call does so while neither has been seen.
- **A request with `shareId` always takes the stored-only path**, also for a signed-in member, and does not update `lastViewedAt`: a share view is a pure read.
- **`dataTables.claim` requires the block to be persisted** and to match the submitted spreadsheet and range; otherwise it answers `not_in_document` (404) or a validation error. The client treats a 404 or `not_in_document` for a block it has just inserted as "still saving" and retries.
- **Redaction is applied in one place per format**: `ProsemirrorHelper.redactDataTables` reduces a block to its id for public JSON, public Markdown, static HTML and every `toHTML` call (which covers emails). Exports replace the block with a static table of the stored result the exporting user may read before rendering; `ExportTask.exportDocument` gained a `user` parameter for this. JSON export keeps the node untouched.
- **A signed-in Markdown export keeps the `:::data-table {…}` opener** with its configuration above the static table (T110), so the block round-trips on import. Public Markdown carries only the id.
- **An empty list of chosen columns returns no columns**, never all of them.
- **A Sheets `401` is reported as `reconnect_google`**.
- **`dataTablesReachInternal` is left out of the presented team preferences** as well as being rejected by `teams.update`, because the client sends preferences back as a whole.
- **The Google Sheets settings screen is registered as `google-sheets`**, so the consent callback returns to `/settings/integrations/google-sheets`.
- **Rate limits are asserted by registration, not by a 21st call** (T061, T099): the test server does not mount the default rate limiter, so no `429` can be produced in route tests.
- **A connection id of another workspace answers `403`** on `dataConnections.info`, `update` and `test`, following the repository's `authorize` behaviour for records the caller may not read.
- **Known gap, not addressed**: a persisted `data_table` node whose attributes fail the node's validators makes `DocumentHelper.toProsemirror` throw for the whole document, like other nodes with attribute validators. Content written through the API and the editor is schema-checked, so only blocks with missing configuration are reported as `invalid`.
- **T154 is not done**; see T155.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, switches and names that every later phase imports

- [X] T001 Create `shared/types/dataTables.ts` with `DataTableSource`, `DataConnectionAuthType`, `DataTableRefreshInterval`, `DataTableState` and the limit constants exactly as listed in data-model.md "Shared value types", each exported with JSDoc
- [X] T002 [P] Add the instance switch per data-model.md "Workspace settings" `DATA_TABLES_ENABLED` to `server/env.ts` and expose it to the client in `server/presenters/env.ts` (R14)
- [X] T003 [P] Add the workspace flag per data-model.md "Workspace settings" `TeamFlag.dataTables` as `TeamFlag.DataTables` in `server/models/Team.ts`
- [X] T004 [P] Add the event names listed in data-model.md "Events" to the event types in `server/types.ts` and to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`
- [X] T005 [P] Add error helpers to `server/errors.ts` for the codes in contracts/api.md "Error codes introduced" that need their own HTTP error (at least `address_not_allowed` and `google_not_connected`); messages must never include a resolved IP address or a secret

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The block, the result store, the single fetch path, the single authorisation path, the feature gate and the client plumbing that every source type uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, confirm they fail)

- [X] T006 [P] Write tests for the row-path reader in `shared/utils/dataTables.test.ts`: accepts only `$`, `$.name` and `$.a.b`; rejects filters, wildcards, brackets and script expressions; lists every path that holds an array (R5)
- [X] T007 [P] Write tests in `shared/editor/nodes/DataTable.test.ts`: attribute `validate` rejects malformed nodes; an `authorId` attribute in imported JSON is dropped; missing and duplicate ids are repaired only on local changes; Markdown parse → serialize → parse is structurally equal at top level, inside lists and inside blockquotes, including after empty paragraphs (contracts/editor-block.md)
- [X] T008 [P] Write tests in `server/utils/DataTableFetcher.test.ts` against a local HTTP test source started inside the test: `GET` only; `http`/`https` only (`file:`, `ftp:` → `unsupported_scheme`); 15 s timeout; 10 MB limit enforced while reading with nothing partial returned; six redirects → `too_many_redirects`; JSON and CSV parsing; neither → `parse_error`; JSON without a list → `no_list_found`; non-2xx → `source_error`; cells reduced to strings and cut at the cell limit; the inspection record has a body excerpt of at most 64 KB and masked `Set-Cookie`, `WWW-Authenticate`, `Proxy-Authenticate` response headers (R2, R5, R11)
- [X] T009 [P] Write tests in `server/models/helpers/DataTableHelper.test.ts`: `isEnabled` for instance switch off, cloud without flag, cloud with flag, self-hosted; block extraction validates attributes and reports the second of two equal ids as `invalid`; unknown `refreshInterval` falls back to the default; the request key differs by workspace; a failed fetch never overwrites `rows`, `columns` or `fetchedAt`; chosen-column projection never returns an unchosen column (R6, R7, R14)
- [X] T010 [P] Write tests in `server/routes/api/dataTables/dataTables.test.ts`: every route answers `404` when the feature is off; `dataTables.results` answers `403` for a user who cannot read the document and `not_in_document` for an unknown `tableId`; `dataTables.preview` requires edit on `documentId`, is limited to 20 per minute, returns at most 50 rows and stores nothing (FR-012, FR-044, FR-047)

### Implementation of the foundation

- [X] T011 [P] Implement the row-path reader and array-path lister in `shared/utils/dataTables.ts` (R5) to make T006 pass
- [X] T012 Create the `data_tables` migration in `server/migrations/` with columns and indexes per data-model.md `DataTable.id`, `DataTable.teamId`, `DataTable.documentId`, `DataTable.tableId`, `DataTable.sourceType`, `DataTable.connectionId`, `DataTable.resultKey`, `DataTable.refreshInterval`, `DataTable.perReader`, `DataTable.lastViewedAt` and the "Indexes" line of that entity
- [X] T013 Create the `data_table_results` migration in `server/migrations/` with columns and indexes per data-model.md `DataTableResult.id`, `DataTableResult.teamId`, `DataTableResult.key`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.authorId`, `DataTableResult.viewerId`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.fetchedAt`, `DataTableResult.expiresAt`, `DataTableResult.lastAttemptAt`, `DataTableResult.lastError`, `DataTableResult.inspection`, `DataTableResult.lastViewedAt`, `DataTableResult.purgeAt` and the "Indexes" line of that entity
- [X] T014 [P] Create the `DataTable` Sequelize model in `server/models/DataTable.ts` with every field and rule of data-model.md `DataTable.teamId`, `DataTable.documentId`, `DataTable.tableId`, `DataTable.sourceType`, `DataTable.connectionId` (no foreign-key constraint), `DataTable.resultKey`, `DataTable.refreshInterval`, `DataTable.perReader`, `DataTable.lastViewedAt`
- [X] T015 [P] Create the `DataTableResult` Sequelize model in `server/models/DataTableResult.ts` with every field and rule of data-model.md `DataTableResult.teamId`, `DataTableResult.key`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.authorId`, `DataTableResult.viewerId`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.fetchedAt`, `DataTableResult.expiresAt`, `DataTableResult.lastAttemptAt`, `DataTableResult.lastError`, `DataTableResult.inspection`, `DataTableResult.lastViewedAt`, `DataTableResult.purgeAt`; JSON attributes are replaced, never mutated in place
- [X] T016 Export both models from `server/models/index.ts` and add `buildDataTable` and `buildDataTableResult` factories to `server/test/factories.ts`
- [X] T017 Create the `data_table` node in `shared/editor/nodes/DataTable.tsx` with the attributes, defaults and `validate` functions of contracts/editor-block.md "Attributes" (no author, header, credential or identity attribute), `toDOM`/`parseDOM` per "HTML form" with `sanitizeUrl()` on URL-valued attributes, and insert/update commands; register it in `shared/editor/nodes/index.ts`
- [X] T018 Add the `:::data-table` container rule in `shared/editor/rules/dataTables.ts` and the Markdown serializer and parser to `shared/editor/nodes/DataTable.tsx` per contracts/editor-block.md "Markdown form": leading blank line written separately from the opener, configuration as single-line JSON, body ignored on parse, attributes validated on parse
- [X] T019 Add id assignment and de-duplication to `shared/editor/nodes/DataTable.tsx` using `RepairPlugin` from `shared/editor/plugins/RepairPlugin.ts` (contracts/editor-block.md "Repair") to make T007 pass
- [X] T020 Create `server/utils/DataTableFetcher.ts` on top of `server/utils/fetch.ts`: `GET` with `redirect: "manual"`, per-hop scheme check and redirect count, 15 s timeout, streaming byte counter that aborts at the size limit, and the default operator allowlist only; `allowPrivateIPAddress` is never passed (R2, FR-015, FR-017, FR-020)
- [X] T021 Extend `server/utils/DataTableFetcher.ts` with response handling: format detection, CSV through `@fast-csv/parse`, JSON row selection through `shared/utils/dataTables.ts`, cell normalisation, a masker that takes a list of secret values and replaces their literal, URL-encoded and Base64 forms in body excerpt, headers, error messages and cell values, the masked inspection record shape of contracts/api.md `dataTables.inspect`, and one `Logger.info` line plus `Metrics` per fetch without address query strings, headers, emails or body (R5, R11, R16, FR-046) to make T008 pass
- [X] T022 Create `server/models/helpers/DataTableHelper.ts` with `isEnabled(team)` (R14), extraction of `data_table` blocks from a document's persisted content with zod validation and duplicate-id handling (R6), and the canonical-JSON SHA-256 request key per data-model.md `DataTableResult.key` and its "Key contents" table
- [X] T023 Add to `server/models/helpers/DataTableHelper.ts`: `authorize(document, block, actor)` returning a fetch plan or a `DataTableState` with a per-source dispatch that answers `invalid` until a source is implemented (plan.md design note 2); `load` that serves a stored result, or fetches inline under `MutexLock` on `dataTable:{teamId}:{key}` with a re-read after acquiring, stores success or error per the "Rules" of data-model.md `DataTableResult.rows` and `DataTableResult.lastError`, and upserts the index row; and chosen-column projection (R7) to make T009 pass
- [X] T024 [P] Create `server/presenters/dataTableResult.ts` with the member and editor shapes of contracts/api.md `dataTables.results` (`error` and `detail` only for callers who can edit)
- [X] T025 [P] Add the `useDataTables` signal to `server/presenters/team.ts` from `DataTableHelper.isEnabled` (contracts/api.md "Changes to existing contracts")
- [X] T026 Create `server/routes/api/dataTables/schema.ts`, `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/index.ts` with a feature-enabled middleware (`404` when off), `dataTables.results` for signed-in readers and `dataTables.preview` (edit on the document, `rateLimiter({ duration: 60, requests: 20 })`, nothing stored, inspection returned inline) per contracts/api.md; mount the router in `server/routes/api/index.ts` to make T010 pass
- [X] T027 [P] Create the presentational node view and `DataTableContext` in `shared/editor/components/DataTable.tsx`: text-only header and cells, local sort and filter state, a message for every `DataTableState`, "Data tables are not enabled." when the feature is off, and no import from `app/` (R17, FR-038, FR-039); use it as the node's component in `shared/editor/nodes/DataTable.tsx`
- [X] T028 Create `app/stores/DataTablesStore.ts` with results in an `observable.map` keyed by document id and table id, one batched `dataTables.results` call per document de-duplicated with `KeyedCoalescedFetch` from `app/models/base/CoalescedFetch.ts`, and backoff retry on `not_in_document` for a block just inserted or edited (R6, R17); register it in `app/stores/RootStore.ts`
- [X] T029 Provide the member variant of `DataTableContext` (stable value, getters read on access) around the document editor in `app/scenes/Document/components/Editor.tsx`
- [X] T030 Create the insert and settings dialog shell in `app/editor/components/DataTableDialog.tsx`: source choice, preview table of at most 50 rows from `dataTables.preview`, column picking and renaming, refresh interval choice per data-model.md `DataTable.refreshInterval` with one hour as default, insert and save; source panes are added by US1, US3 and US4
- [X] T031 Add the `/data` item to `app/editor/menus/block.tsx` (hidden when `useDataTables` is false) and create the table menu in `app/editor/menus/dataTable.tsx` with **Settings** for editors, both opening the dialog from T030

**Checkpoint**: A `data_table` block can be stored, round-trips through Markdown and JSON, and renders a state message. No source type loads data yet.

---

## Phase 3: User Story 1 - Table from a connected source (Priority: P1) 🎯 MVP

**Goal**: An admin connects a source once; editors in permitted collections insert tables from it; readers see only the chosen columns and never the credentials.

**Independent Test**: An admin creates a connection to a test source, an editor inserts a table from it in a permitted collection, and a viewer opens the document and sees the rows. The viewer and the editor can find the connection's secret nowhere in the product (quickstart.md scenarios 1 and 4).

### Tests for User Story 1 (write first, confirm they fail)

- [X] T032 [P] [US1] Write model tests in `server/models/DataConnection.test.ts`: validation of data-model.md `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authParamName` and `DataConnection.secret`; `toJSON` omits the secret; the secret is encrypted at rest; delete nulls the secret (verified after reload)
- [X] T033 [P] [US1] Write route tests in `server/routes/api/dataConnections/dataConnections.test.ts`: admin CRUD and `info`; no response contains the secret and the admin shape has `hasSecret`; non-admin `list` has no `baseUrl` and only readable `collectionIds`; guest is refused; non-admin `info`, `update`, `delete`, `test` are refused; changing origin or `authType` without a secret gives the contract's validation error; collection ids from another workspace are rejected; `list` with `documentId` returns only usable connections; `test` returns status and timing only and is rate limited; events are written without secret values (FR-001 to FR-007, FR-045)
- [X] T034 [P] [US1] Add connection cases to `server/utils/DataTableFetcher.test.ts`: paths `//evil.example/x`, `/\evil.example`, `@evil.example/x`, `/a?<secret param>=…` and `/../../outside-base` are rejected with `invalid_path` before any request; each sign-in method sends the right credential; a redirect to another origin gives `redirect_off_site` and the other host receives nothing; a `next` link to another origin stops with the first page and `truncated`; pagination through `Link`, top-level `next` and `links.next` stops at 20 pages, at 5,000 rows and on a repeated address; an echoing source does not leak the secret into cells or the inspection record (R3, R4, R11, quickstart.md scenario 4)
- [X] T035 [P] [US1] Add connection cases to `server/models/helpers/DataTableHelper.test.ts`: connection of another workspace or unknown id → `source_removed` with no fetch; document outside "Available in" → `connection_unavailable` with no fetch and no rows; draft without a collection needs `allCollections`; moving the document to another collection changes the answer; identical connection, path and list in three documents share one key (FR-010, FR-011, FR-023)
- [X] T036 [P] [US1] Add connection cases to `server/routes/api/dataTables/dataTables.test.ts`: preview through an unavailable connection is refused; a viewer and a guest with read access receive only chosen columns; a pasted block naming a restricted connection returns `connection_unavailable` and the test source receives no request (quickstart.md scenario 1 step 3)

### Implementation for User Story 1

- [X] T037 [US1] Create the `data_connections` migration in `server/migrations/` (paranoid) per data-model.md `DataConnection.id`, `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, `DataConnection.deletedAt` and the "Indexes" line of that entity
- [X] T038 [US1] Create the `data_connection_collections` migration in `server/migrations/` per data-model.md `DataConnectionCollection.dataConnectionId`, `DataConnectionCollection.collectionId` and its primary key
- [X] T039 [P] [US1] Create the `DataConnection` model in `server/models/DataConnection.ts` with the fields and validation of data-model.md `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName`, `DataConnection.secret` (`@Encrypted`, omitted from `toJSON`), `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, plus an availability method implementing the "Availability rule" of `DataConnectionCollection`
- [X] T040 [P] [US1] Create the `DataConnectionCollection` model in `server/models/DataConnectionCollection.ts` per data-model.md `DataConnectionCollection.dataConnectionId` and `DataConnectionCollection.collectionId`
- [X] T041 [US1] Export both models from `server/models/index.ts` and add a `buildDataConnection` factory to `server/test/factories.ts` to make T032 pass
- [X] T042 [P] [US1] Create `server/policies/dataConnection.ts` (`list` for non-guest members; `read`, `create`, `update`, `delete`, `test` for admins) and register it in `server/policies/index.ts` (R16)
- [X] T043 [P] [US1] Create `server/presenters/dataConnection.ts` with the admin shape and the member summary of contracts/api.md `dataConnections.list`; the member summary filters `collectionIds` to collections the caller can read
- [X] T044 [US1] Create `server/routes/api/dataConnections/schema.ts` with zod schemas for `list`, `info`, `create`, `update`, `delete` and `test`, validating against data-model.md `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName` and `DataConnection.secret` (shape must match `authType`)
- [X] T045 [US1] Create `server/routes/api/dataConnections/dataConnections.ts` and `server/routes/api/dataConnections/index.ts` with `list`, `info`, `create`, `update` and `delete` per contracts/api.md: feature middleware, policy checks, availability rows replaced in the same transaction, `update` requiring a new secret on origin or sign-in change and stamping `purgeAt = now` on the connection's results when origin, sign-in method or `sendReaderIdentity` changes, `delete` nulling the secret and stamping `purgeAt` per data-model.md `DataTableResult.purgeAt` in one transaction, and audit events with ids, names and changed field names only; mount in `server/routes/api/index.ts`
- [X] T046 [US1] Extend `server/utils/DataTableFetcher.ts` for connection sources: build the address with `new URL(path, base)` after path validation, assert same origin and empty user-info, add the credential for each `DataConnectionAuthType` only when the request origin equals the base origin, stop on off-site redirects, and register the secret (and its encoded forms) with the masker (R3, R11, FR-021)
- [X] T047 [US1] Add pagination to `server/utils/DataTableFetcher.ts` per R4, with a row budget argument so previews stop after 50 rows and saved tables stop at the page and row caps and set `truncated` (FR-014) to make T034 pass
- [X] T048 [US1] Add `dataConnections.test` to `server/routes/api/dataConnections/dataConnections.ts`: one `GET` to the base address through `DataTableFetcher` without following redirects, rate limited, answering only the shape in contracts/api.md (FR-004) to make T033 pass
- [X] T049 [US1] Implement the connection branch of `DataTableHelper.authorize` in `server/models/helpers/DataTableHelper.ts`: connection loaded by id and the document's `teamId`, availability checked against the document's current collection, states `source_removed` and `connection_unavailable`, the connection key fields of data-model.md `DataTableResult.key`, and index fields `DataTable.connectionId` and `DataTable.sourceType` to make T035 pass
- [X] T050 [US1] Wire the connection source through `server/routes/api/dataTables/dataTables.ts` and `server/presenters/dataTableResult.ts`: `preview` with `connectionId` and `path`, and the editor-only `detail` naming the connection's creator for `connection_unavailable` to make T036 pass
- [X] T051 [P] [US1] Create the client model `app/models/DataConnection.ts` with the fields of both response shapes in contracts/api.md
- [X] T052 [US1] Create `app/stores/DataConnectionsStore.ts` (list, list for a document, create, update, delete, test) and register it in `app/stores/RootStore.ts`
- [X] T053 [P] [US1] Create `app/scenes/Settings/components/DataConnectionForm.tsx` (name, base address, sign-in method, parameter name, write-only secret input with "replace" behaviour, **Available in**) and `app/scenes/Settings/components/DataConnectionListItem.tsx` (name, sign-in type, creator, availability; **Test**, edit and delete for admins only)
- [X] T054 [US1] Create `app/scenes/Settings/Data.tsx` listing connections for members and offering create, edit, test and delete to admins; register it under Workspace in `app/hooks/useSettingsConfig.ts`, hidden for guests and when `useDataTables` is false
- [X] T055 [US1] Add the **From a connection** pane to `app/editor/components/DataTableDialog.tsx`: picker from `dataConnections.list` with the document id, path input, preview, and a "rows were cut" notice
- [X] T056 [US1] Show the connection states in `shared/editor/components/DataTable.tsx`: "Connection not available in this collection" naming whom to ask (editors only), the "rows were cut" notice, and editor-only error text

**Checkpoint**: User Story 1 is functional: connection tables preview, insert and render for every reader of the document.

---

## Phase 4: User Story 2 - Tables stay current without slowing pages (Priority: P1)

**Goal**: Stored results are served instantly, shared between identical tables, renewed in the background, refreshable by editors, and a failing source is not hammered.

**Independent Test**: Insert the same table in several documents, open them repeatedly from several accounts, and count requests at the test source: at most one per refresh interval, plus one per explicit **Refresh now** (quickstart.md scenario 2).

### Tests for User Story 2 (write first, confirm they fail)

- [X] T057 [P] [US2] Add freshness cases to `server/models/helpers/DataTableHelper.test.ts`: fresh result → no request; concurrent loads of one key → one request; `expiresAt` uses the shortest interval among index rows sharing the key; expired → stored rows with `refreshing` and one scheduled task; a failed refresh keeps rows, records `lastError`, pushes `expiresAt` out and is not retried within the interval; manual tables are never fetched on view; `lastViewedAt` is written at most once an hour (FR-022, FR-024, FR-027)
- [X] T058 [P] [US2] Write `server/queues/tasks/RefreshDataTablesTask.test.ts`: selects only expired, non-per-reader results with a non-manual index row viewed in the last 7 days; schedules one task per key; the per-key task re-checks permission against current document content, drops index rows whose block is gone, and skips deleted and archived documents (FR-025)
- [X] T059 [P] [US2] Write `server/queues/tasks/CleanupDataTableResultsTask.test.ts`: erases results not viewed for 30 days and results past `purgeAt`, removes index rows without a document, keeps everything else (FR-027)
- [X] T060 [P] [US2] Write `server/queues/processors/DataTablesProcessor.test.ts`: index rows are reconciled on document update, removed on archive and delete, re-derived on move, and afterwards `dataTables.results` no longer serves a removed table (quickstart.md scenario 9 step 2)
- [X] T061 [P] [US2] Add refresh cases to `server/routes/api/dataTables/dataTables.test.ts`: an editor's `dataTables.refresh` makes one request regardless of freshness and changes `updatedAt`; a viewer gets `403`; the 21st call in a minute is limited (FR-016)
- [X] T062 [P] [US2] Add five-minute period cases to `server/routes/api/cron/cron.test.ts`, including the fallback that an hourly or daily call also runs five-minute tasks when no five-minute call has been seen (R8)

### Implementation for User Story 2

- [X] T063 [US2] Add `TaskInterval.FiveMinutes` to `server/queues/tasks/base/CronTask.ts` and run it from `server/services/cron.ts` (R8)
- [X] T064 [US2] Accept the five-minute period, with the fallback from R8, in `server/routes/api/cron/schema.ts` and `server/routes/api/cron/cron.ts` to make T062 pass
- [X] T065 [US2] Add freshness to `DataTableHelper.load` in `server/models/helpers/DataTableHelper.ts`: `expiresAt` per data-model.md `DataTableResult.expiresAt` from the shortest `DataTable.refreshInterval` sharing the key, stale-while-refresh with non-fatal scheduling, error outcomes stored per `DataTableResult.lastError` and `DataTableResult.lastAttemptAt`, manual-only handling, and throttled `DataTable.lastViewedAt` and `DataTableResult.lastViewedAt` writes (R7)
- [X] T066 [US2] Add `DataTableHelper.refresh(document, tableId, actor)` to `server/models/helpers/DataTableHelper.ts`: one fetch under the per-key lock regardless of freshness, through `authorize`, to make T057 pass
- [X] T067 [P] [US2] Create `server/queues/tasks/RefreshDataTableResultTask.ts`: for one request key, find an index row, reload the document, re-authorise from current content with no reader, fetch and store; drop stale index rows
- [X] T068 [US2] Create `server/queues/tasks/RefreshDataTablesTask.ts` as a five-minute cron task that selects keys per R8, checks `DataTableHelper.isEnabled` per team and schedules T067's task per key to make T058 pass
- [X] T069 [P] [US2] Create `server/queues/tasks/CleanupDataTableResultsTask.ts` as a daily cron task per R8 to make T059 pass
- [X] T070 [P] [US2] Create `server/queues/processors/DataTablesProcessor.ts` reconciling `data_tables` rows with document content on document update, move, archive and delete events to make T060 pass
- [X] T071 [US2] Add `dataTables.refresh` to `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` (edit on the document, `rateLimiter({ duration: 60, requests: 20 })`, response in the results shape) to make T061 pass
- [X] T072 [US2] Add `refresh` and the single follow-up request after a `refreshing` answer to `app/stores/DataTablesStore.ts`; the insert flow calls `refresh` once so manual tables load
- [X] T073 [US2] Show "Updated … ago" from `updatedAt`, the last result with its age after a failed refresh, and an editor-only "last refresh failed" reason in `shared/editor/components/DataTable.tsx`
- [X] T074 [US2] Add **Refresh now** (editors only) to `app/editor/menus/dataTable.tsx` and make the refresh interval editable for existing tables in `app/editor/components/DataTableDialog.tsx`

**Checkpoint**: User Stories 1 and 2 work together; request counts at the test source match SC-004.

---

## Phase 5: User Story 3 - Quick table from a link (Priority: P2)

**Goal**: An editor inserts a table from a public CSV or JSON link with no connection and no admin, and internal addresses are never reached.

**Independent Test**: Insert a table from a public CSV link and from a public JSON link; both render, refresh and sort (quickstart.md scenario 3 steps 1 and 2).

### Tests for User Story 3 (write first, confirm they fail)

- [X] T075 [P] [US3] Add address-rule cases to `server/utils/DataTableFetcher.test.ts`, one per target in quickstart.md scenario 3 step 2: `127.0.0.1`, `169.254.169.254`, `[::1]`, a `10.x` address, a name resolving to a private address, a public address redirecting to a private one, six redirects, `file:` and `ftp:`; each ends in `address_not_allowed` or the specific error and the private test source receives nothing; a redirect to another public site is followed for links (FR-017, FR-020, FR-021)
- [X] T076 [P] [US3] Add link cases to `server/routes/api/dataTables/dataTables.test.ts`: CSV preview uses the first row as headers; JSON preview returns `rowsPathCandidates` and honours `rowsPath`; the `address_not_allowed` error does not echo a resolved IP address; two documents with the same link and list share one result while a different workspace does not (FR-013, FR-023)

### Implementation for User Story 3

- [X] T077 [US3] Add the link mode to `server/utils/DataTableFetcher.ts`: no credentials and no identity headers, cross-site redirects allowed within the redirect limit, operator allowlist only, to make T075 pass
- [X] T078 [US3] Implement the link branch of `DataTableHelper.authorize` in `server/models/helpers/DataTableHelper.ts`: `http`/`https` validation, address normalisation, and the link key fields of data-model.md `DataTableResult.key`
- [X] T079 [US3] Wire the link source through `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts` (`url`, `rowsPath`, `rowsPathCandidates`) to make T076 pass
- [X] T080 [US3] Add the **From a link** pane to `app/editor/components/DataTableDialog.tsx`: address input, list chooser from `rowsPathCandidates`, a clear "address not allowed" message, and a warning suggesting a connection when the link appears to contain a credential (spec.md Edge Cases)

**Checkpoint**: Link tables work independently of connections.

---

## Phase 6: User Story 4 - Table from a Google Sheet (Priority: P2)

**Goal**: A member connects their own Google account read-only and inserts a range; readers see the rows; nobody can make the table read anything else with that member's account.

**Independent Test**: A member with access to a private sheet inserts a range; a colleague without access to the sheet sees the rows in the document; the colleague cannot use the table to read any other sheet or range with the first member's account (quickstart.md scenario 6 steps 1 to 5 and 8).

### Tests for User Story 4 (write first, confirm they fail)

- [X] T081 [P] [US4] Write `plugins/google/server/api/googleSheets.test.ts` (starts with `// @vitest-isolate true` if it mocks): `connect` requires a session and a non-guest member and requests only `spreadsheets.readonly`; `callback` rejects a state bound to another user and a grant without the scope, and stores encrypted tokens; `disconnect` deletes integration and tokens and attempts revocation; API-key authentication is refused on all three (FR-028)
- [X] T082 [P] [US4] Add Sheets cases to `server/models/helpers/DataTableHelper.test.ts`: no authorship row → `needs_author`; row with a different `spreadsheetId` or `range` → `needs_author` and no Google request; author without a Google link → `reconnect_google`; suspended or deleted author → `author_unavailable`; a block copied, duplicated or imported into another document has no row there; results are keyed by author (FR-029 to FR-032, FR-023)
- [X] T083 [P] [US4] Add claim cases to `server/routes/api/dataTables/dataTables.test.ts`: `dataTables.claim` makes the caller the author, has no way to name another user, is refused with an API key, without edit rights and without a Google link (`google_not_connected`), and writes a `dataTables.claim` event; column and interval edits keep the author; Sheets preview uses only the caller's own account (quickstart.md scenario 6 steps 3 to 5)
- [X] T084 [P] [US4] Add sheet-link parser cases to `shared/utils/dataTables.test.ts`: spreadsheet id extracted from common Google Sheets link forms and validated against the pattern in R9; other hosts and malformed ids rejected

### Implementation for User Story 4

- [X] T085 [P] [US4] Add `IntegrationService.GoogleSheets` (`google-sheets`) to `shared/types/integrations.ts` per data-model.md "Google account link" `Integration.service`
- [X] T086 [US4] Create the `data_table_authorships` migration in `server/migrations/` per data-model.md `DataTableAuthorship.id`, `DataTableAuthorship.teamId`, `DataTableAuthorship.documentId`, `DataTableAuthorship.tableId`, `DataTableAuthorship.authorId`, `DataTableAuthorship.spreadsheetId`, `DataTableAuthorship.range`, `DataTableAuthorship.orphanedAt`, `DataTableAuthorship.pendingAuthorId` and the "Indexes" line of that entity
- [X] T087 [US4] Create the `DataTableAuthorship` model in `server/models/DataTableAuthorship.ts` per data-model.md `DataTableAuthorship.teamId`, `DataTableAuthorship.documentId`, `DataTableAuthorship.tableId`, `DataTableAuthorship.authorId`, `DataTableAuthorship.spreadsheetId`, `DataTableAuthorship.range`, `DataTableAuthorship.orphanedAt`, `DataTableAuthorship.pendingAuthorId`; export it from `server/models/index.ts` and add a `buildDataTableAuthorship` factory to `server/test/factories.ts`
- [X] T088 [P] [US4] Add the sheet-link parser to `shared/utils/dataTables.ts` to make T084 pass
- [X] T089 [P] [US4] Create `plugins/google/server/sheets.ts`: token refresh callback for the existing `refreshTokenIfNeeded`, best-effort revoke, and the values request builder for the address in R9 (range percent-encoded as one path segment)
- [X] T090 [US4] Create `plugins/google/server/api/googleSheets.ts` with `googleSheets.connect`, `googleSheets.callback` and `googleSheets.disconnect` per contracts/api.md "Google Sheets account link": `AuthenticationType.APP`, state through `server/utils/oauthState.ts` bound to the user, scope verified, storage per data-model.md "Google account link" `Integration.type`, `Integration.service`, `Integration.settings`, `IntegrationAuthentication.token`, `IntegrationAuthentication.refreshToken` and `IntegrationAuthentication.scopes`, and the feature middleware
- [X] T091 [US4] Register the API router and the `IntegrationSettings` and uninstall hooks in `plugins/google/server/index.ts` to make T081 pass
- [X] T092 [US4] Implement the Sheets branch of `DataTableHelper.authorize` in `server/models/helpers/DataTableHelper.ts` exactly as the "Read rule" of data-model.md `DataTableAuthorship` (row for document and table id, equal `DataTableAuthorship.spreadsheetId` and `DataTableAuthorship.range`, `DataTableAuthorship.orphanedAt` null, author active in the same team with a Google link), the Sheets key fields of `DataTableResult.key`, and `DataTableResult.authorId`; the author's status is checked on every fetch (plan.md design note 7) to make T082 pass
- [X] T093 [US4] Add the Sheets mode to `server/utils/DataTableFetcher.ts`: Google bearer token sent only to `sheets.googleapis.com`, masked as `{{GOOGLE_ACCESS_TOKEN}}`, values response mapped to columns and rows with the shared row cap
- [X] T094 [US4] Add `dataTables.claim` to `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` per contracts/api.md and the "Write rule" of data-model.md `DataTableAuthorship.authorId` (`AuthenticationType.APP`, edit on the document, caller's Google link, clears `DataTableAuthorship.orphanedAt` and `DataTableAuthorship.pendingAuthorId`, audit event), and the Sheets source in `dataTables.preview` using only the caller's account, to make T083 pass
- [X] T095 [P] [US4] Create `plugins/google/client/Settings.tsx` (connect, connected account email, disconnect) and register it through `Hook.Settings` in `plugins/google/client/index.tsx`
- [X] T096 [US4] Add the **From Google Sheets** pane to `app/editor/components/DataTableDialog.tsx`: guidance to connect Google first when the member has no link, sheet link and range inputs, preview, and a `dataTables.claim` call after insert
- [X] T097 [US4] Add **Use my Google account** and **Confirm change** to `app/editor/menus/dataTable.tsx` (shown from the editor-only `detail` of `needs_author`) and the `needs_author`, `reconnect_google` and `author_unavailable` messages to `shared/editor/components/DataTable.tsx`; readers keep the last result with its age

**Checkpoint**: Sheets tables load only for the spreadsheet and range their author approved, in the document where they approved it.

---

## Phase 7: User Story 5 - Editors diagnose a broken table themselves (Priority: P2)

**Goal**: Editors see the last request and response for a table, with every credential masked, and can copy a cURL command.

**Independent Test**: Break a table's path, open the inspector, read the error response, fix the path, refresh; confirm that no secret appears in the inspector or the copied command (quickstart.md scenario 5).

### Tests for User Story 5 (write first, confirm they fail)

- [X] T098 [P] [US5] Add masking cases to `server/utils/DataTableFetcher.test.ts` for each sign-in method (`bearer`, `header`, `query`, `basic`): the stored inspection record has placeholders in headers and in the address query string, and an echo endpoint's body excerpt contains no literal, URL-encoded or Base64 form of the secret (FR-041)
- [X] T099 [P] [US5] Add inspect cases to `server/routes/api/dataTables/dataTables.test.ts`: an editor receives the shape of contracts/api.md `dataTables.inspect`; a viewer is refused; a call with `shareId` is refused; the raw `data_table_results.inspection` column contains no secret (FR-040)
- [X] T100 [P] [US5] Add cURL builder cases to `shared/utils/dataTables.test.ts`: the command is built from a masked record only, keeps placeholders such as `{{CONNECTION_SECRET}}`, and shell-quotes header values and the address

### Implementation for User Story 5

- [X] T101 [P] [US5] Add the cURL builder to `shared/utils/dataTables.ts` to make T100 pass
- [X] T102 [US5] Add `dataTables.inspect` to `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` (edit on the document, no `shareId`) returning data-model.md `DataTableResult.inspection` for the table's result, and close any masking gap found by T098 in `server/utils/DataTableFetcher.ts`, to make T098 and T099 pass
- [X] T103 [P] [US5] Create `app/editor/components/DataTableInspector.tsx`: method, address, request headers, status, timing, response headers, body excerpt with a truncation note, parse result, and **Copy as cURL**; all values rendered as text
- [X] T104 [US5] Add **Inspect** (editors only) to `app/editor/menus/dataTable.tsx` and open the same inspector for the inline `inspection` of a preview, including a failed one, in `app/editor/components/DataTableDialog.tsx`

**Checkpoint**: Editors can diagnose and fix a broken table without seeing any secret.

---

## Phase 8: User Story 6 - Tables on shared pages and in exports (Priority: P2)

**Goal**: Share visitors see stored results and nothing else about the source; exports contain static tables; JSON export keeps configuration.

**Independent Test**: Publish a share of a document with a data table, open it signed out, and confirm rows and label appear, no refresh is possible, and nothing about the source beyond the visible rows can be learned (quickstart.md scenario 7).

### Tests for User Story 6 (write first, confirm they fail)

- [X] T105 [P] [US6] Add public-payload cases to `server/presenters/document.test.ts`: for `isPublic`, `data` holds each `data_table` node as `{ type, attrs: { id } }` only and `text` contains no connection id, address, path, link, spreadsheet id, range or column key (FR-036)
- [X] T106 [P] [US6] Add share cases to `server/routes/api/dataTables/dataTables.test.ts`: `dataTables.results` with `shareId` returns only `tableId`, `state`, labels, chosen-column rows, `truncated` and `updatedAt`; never contacts the test source and never schedules a task, even when expired; no stored rows → `not_loaded`; revoked, expired or non-including share → `404`; the public rate limit applies (FR-035, SC-012)
- [X] T107 [P] [US6] Add export cases to `server/models/helpers/DataTableHelper.test.ts`: `materialize` replaces each `data_table` node with an ordinary `table` node of chosen columns and text cells, or a placeholder paragraph when no result is available to the exporting user; no source request; cell text such as `<script>` and `[x](javascript:…)` stays literal (FR-037, FR-039)
- [X] T108 [P] [US6] Add static-body cases to `shared/editor/nodes/DataTable.test.ts`: with a static-table option the serializer writes the GFM table inside the container; parsing that output restores the configuration and ignores the body; round trip holds inside lists and blockquotes (R13)
- [X] T109 [US6] Add CSV writer cases to `shared/utils/dataTables.test.ts` (values starting with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with `'`; quoting of commas, quotes and new lines) and download cases to `server/routes/api/dataTables/dataTables.test.ts` (chosen columns and labels only; refused without the document's download permission; not available with `shareId`) (FR-038); runs after T106 because both edit `server/routes/api/dataTables/dataTables.test.ts`
- [X] T110 [P] [US6] Add a case to `server/routes/api/documents/documents.test.ts` that `documents.info` through a share returns redacted `data_table` nodes, and that HTML and Markdown `documents.export` contain a static table and no configuration beyond the Markdown opener for the signed-in exporter

### Implementation for User Story 6

- [X] T111 [US6] Add `redactDataTables` to `server/models/helpers/ProsemirrorHelper.tsx`, reducing every `data_table` node to its `id` attribute (contracts/editor-block.md "Public form")
- [X] T112 [US6] Add a public option to `DocumentHelper.toJSON` in `server/models/helpers/DocumentHelper.tsx` that applies `redactDataTables`, use it in `toStaticHTML`, and derive public Markdown `text` from the redacted data (R12)
- [X] T113 [US6] Set the public option in `server/presenters/document.ts` for `isPublic`, and in the share renderers in `server/routes/app.ts` and `server/routes/shares.ts`, to make T105 pass
- [X] T114 [US6] Enumerate every caller of `DocumentHelper.toJSON`, `toHTML`, `toMarkdown` and `toPlainText` that can serve a non-member, apply the public option where missing, and add one test per path next to the caller (R12 "Task for implementation"), starting with `server/routes/api/documents/documents.test.ts` to make T110's share case pass
- [X] T115 [US6] Add the public shape to `server/presenters/dataTableResult.ts` and the share branch to `dataTables.results` in `server/routes/api/dataTables/dataTables.ts`: optional authentication, `loadPublicShare` from `server/commands/shareLoader.ts` with the document id, stored rows only with no code path to the fetcher or to task scheduling, the existing public-endpoint `rateLimiter` strategy (plan.md design note 5) to make T106 pass
- [X] T116 [US6] Add `DataTableHelper.materialize(data, { user })` to `server/models/helpers/DataTableHelper.ts` (R13) to make T107 pass
- [X] T117 [US6] Add the static-table serializer option to `shared/editor/nodes/DataTable.tsx` and pass a map of static tables from `DocumentHelper.toMarkdown` in `server/models/helpers/DocumentHelper.tsx` on export paths (R13) to make T108 pass
- [X] T118 [US6] Apply `materialize` before `toHTML` and pass static tables to `toMarkdown` in the `documents.export` route in `server/routes/api/documents/documents.ts` and in `server/queues/tasks/ExportDocumentTreeTask.ts`; JSON export leaves the node untouched
- [X] T119 [P] [US6] Add the CSV writer with formula neutralising to `shared/utils/dataTables.ts`
- [X] T120 [US6] Add `dataTables.download` to `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` (download on the document, signed-in only, `text/csv` attachment from the stored result available to the caller) to make T109 pass
- [X] T121 [US6] Add a share variant to `app/stores/DataTablesStore.ts` (results requested with `shareId`, no refresh, no retry that could look like a refresh) and provide it as `DataTableContext` in `app/scenes/Shared/Document.tsx`
- [X] T122 [US6] Show "Data not loaded yet" for `not_loaded` and hide every editor control on shared pages in `shared/editor/components/DataTable.tsx`; add **Download as CSV** (when the document's download ability allows) to `app/editor/menus/dataTable.tsx`

**Checkpoint**: Shared pages and exports show stored data only and reveal nothing else.

---

## Phase 9: User Story 7 - Rows for the person reading (Priority: P3)

**Goal**: A connection can send the signed-in reader's identity; results are stored and served per reader and never cross between readers.

**Independent Test**: Two members open the same document with a table on an identity-sending connection; each sees only their own rows, and neither can obtain the other's rows through any part of the product (quickstart.md scenario 8).

### Tests for User Story 7 (write first, confirm they fail)

- [X] T123 [P] [US7] Add identity cases to `server/utils/DataTableFetcher.test.ts`: `X-Outline-User-Email` and `X-Outline-User-Id` are sent only for connection sources with the switch on, only to the base origin, never on off-site hops, never for link or Sheets sources, and cannot be set through a path (FR-033)
- [X] T124 [P] [US7] Add per-reader cases to `server/routes/api/dataTables/dataTables.test.ts`: Ana and Ben each cause one request and receive only their own rows through `results`, `refresh`, `inspect`, `download` and export; a share answers `signed_in_only` with no rows; the identity comes from the session and not from the body; turning the switch on or off stops earlier results from being served (FR-034)
- [X] T125 [P] [US7] Add a case to `server/queues/tasks/RefreshDataTablesTask.test.ts` that per-reader results are never selected or fetched in the background

### Implementation for User Story 7

- [X] T126 [US7] Add reader-identity headers to the connection mode of `server/utils/DataTableFetcher.ts`, taken from the acting user passed in the fetch plan and gated on the same-origin check, to make T123 pass
- [X] T127 [US7] Make `DataTableHelper` per-reader in `server/models/helpers/DataTableHelper.ts` when data-model.md `DataConnection.sendReaderIdentity` is true: reader id in the key per the "connection with reader identity" row of `DataTableResult.key`, `DataTableResult.viewerId` set, `DataTable.perReader` set with `DataTable.resultKey` holding the key without the reader part, fetch for the caller when their own row is expired, no plan when there is no reader, and `materialize` using only the exporting user's own row
- [X] T128 [US7] Answer `signed_in_only` in the share branch of `server/routes/api/dataTables/dataTables.ts` and skip per-reader rows in `server/queues/tasks/RefreshDataTablesTask.ts` and `server/queues/tasks/RefreshDataTableResultTask.ts` to make T124 and T125 pass
- [X] T129 [P] [US7] Add the **Send reader identity** switch (off by default) with an explanation of its effect on shared pages and background refresh to `app/scenes/Settings/components/DataConnectionForm.tsx`
- [X] T130 [P] [US7] Show the "only available to signed-in readers" notice for `signed_in_only` in `shared/editor/components/DataTable.tsx`

**Checkpoint**: Identity-sending tables are private per reader end to end.

---

## Phase 10: User Story 8 - Clean lifecycle and offboarding (Priority: P3)

**Goal**: Nothing reads with a departed member's Google account; their tables keep the last result and can be reassigned; deleted connections leave a 30-day placeholder.

**Independent Test**: Suspend a member who authored a Sheets table and confirm no further reads happen with their Google account while readers still see the last result; delete a connection and confirm the placeholder and the 30-day retention (quickstart.md scenario 6 steps 6 and 7, scenario 9 step 1).

### Tests for User Story 8 (write first, confirm they fail)

- [X] T131 [P] [US8] Write `server/queues/processors/DataTablesOffboardingProcessor.test.ts`: on `users.suspend` and `users.delete` the user's Google Sheets integration and tokens are gone after reload, their authorship rows have `orphanedAt`, their results have `purgeAt` 30 days out, and revocation failure does not fail the processor (FR-042)
- [X] T132 [P] [US8] Add offboarding and reassignment cases to `server/routes/api/dataTables/dataTables.test.ts`: after suspension, `refresh` by another editor and the background task make no Google request even before the processor runs, and readers still get the last rows with `updatedAt`; `orphans` is admin only; `reassign` to self claims with the admin's own link; `reassign` to another member sets `pendingAuthorId` and reads nothing until `acceptReassignment` by that member; only the named member may accept or decline; all require a session; `dataTables.reassign` and `dataTables.claim` events are written (FR-042, FR-043, FR-045)
- [X] T133 [P] [US8] Add deletion cases to `server/routes/api/dataConnections/dataConnections.test.ts` and `server/queues/tasks/CleanupDataTableResultsTask.test.ts`: after delete the row has no secret, tables answer `source_removed` with the last rows only in collections the connection was available in, no fetch occurs, and with the clock moved 30 days the results and the deleted connection are erased (FR-006)

### Implementation for User Story 8

- [X] T134 [P] [US8] Create `server/queues/processors/DataTablesOffboardingProcessor.ts` for `users.suspend` and `users.delete` per R9: delete the Google Sheets integration and tokens, best-effort revoke through `plugins/google/server/sheets.ts`, set data-model.md `DataTableAuthorship.orphanedAt` and `DataTableResult.purgeAt` in one transaction, to make T131 pass
- [X] T135 [US8] Serve retained results in `server/models/helpers/DataTableHelper.ts`: `source_removed` with the last rows for a soft-deleted connection of this workspace (availability still enforced, no rows for a connection that never existed here) and the last rows for orphaned Sheets tables, with no fetch plan in either case
- [X] T136 [US8] Add `dataTables.orphans`, `dataTables.reassign`, `dataTables.pendingReassignments`, `dataTables.acceptReassignment` and `dataTables.declineReassignment` to `server/routes/api/dataTables/schema.ts` and `server/routes/api/dataTables/dataTables.ts` per contracts/api.md and the state transitions of data-model.md `DataTableAuthorship.pendingAuthorId` (`AuthenticationType.APP`, author always the acting user, audit events) to make T132 pass
- [X] T137 [US8] Extend `server/queues/tasks/CleanupDataTableResultsTask.ts` to hard-delete connections soft-deleted more than 30 days ago with their availability rows, to make T133 pass
- [X] T138 [P] [US8] Add the **Needs a new owner** section to `app/scenes/Settings/Data.tsx` (admin only, paginated list, bulk reassign to self or to a chosen member) with its row component in `app/scenes/Settings/components/DataTableOrphanListItem.tsx`
- [X] T139 [P] [US8] Add pending reassignment requests with accept and decline to `plugins/google/client/Settings.tsx`
- [X] T140 [US8] Show the "Source removed" placeholder with the last result and its age in `shared/editor/components/DataTable.tsx`

**Checkpoint**: Offboarding and connection deletion stop all reads at once and leave a bounded, visible trail.

---

## Phase 11: User Story 9 - Sources on the company network (Priority: P3)

**Goal**: On self-hosted installations an admin can let admin-created connections reach private network addresses; the default everywhere is off.

**Independent Test**: On a self-hosted installation with the preference off, a connection to a private address fails with a clear message; after an admin turns it on, the same connection works, while a quick link to the same address is still refused (quickstart.md scenario 3 steps 3 to 5).

### Tests for User Story 9 (write first, confirm they fail)

- [X] T141 [P] [US9] Add reach-internal cases to `server/utils/DataTableFetcher.test.ts`: preference off → a `10.x` connection is refused before sending; on and self-hosted → `10.0.0.0/8`, `172.16.0.0/12` and `192.168.0.0/16` connections work; loopback, `169.254.0.0/16`, `100.64.0.0/10`, unspecified and IPv6 unique-local stay refused; link sources stay refused; with `env.isCloudHosted` true a preference value forced into the database has no effect (FR-018, FR-019)
- [X] T142 [P] [US9] Add settings cases to `server/routes/api/dataConnections/dataConnections.test.ts` (`settings` and `updateSettings` are admin only; on cloud `reachInternalServicesAvailable` is false and update is a validation error; a change writes `dataConnections.updateSettings` with actor and new value) and a case to `server/routes/api/teams/teams.test.ts` that `teams.update` rejects the `dataTablesReachInternal` key (R15)

### Implementation for User Story 9

- [X] T143 [P] [US9] Add `TeamPreference.DataTablesReachInternal` to `shared/types/team.ts` and its default to `shared/constants.ts` per data-model.md "Workspace settings" `TeamPreference.dataTablesReachInternal`
- [X] T144 [US9] Reject the `dataTablesReachInternal` key in `server/routes/api/teams/schema.ts` (and `server/routes/api/teams/teams.ts` if preferences are merged there)
- [X] T145 [US9] Add `dataConnections.settings` and `dataConnections.updateSettings` to `server/routes/api/dataConnections/schema.ts` and `server/routes/api/dataConnections/dataConnections.ts` per contracts/api.md to make T142 pass
- [X] T146 [US9] Extend the allowed address list for one call in `server/models/helpers/DataTableHelper.ts` (fetch plan) and `server/utils/DataTableFetcher.ts` only when the source is a connection, the preference is on and `env.isCloudHosted` is false, with exactly the three IPv4 ranges in R2, to make T141 pass
- [X] T147 [US9] Add the **Reach internal services** switch to `app/scenes/Settings/Data.tsx`, shown to admins only when `reachInternalServicesAvailable` is true, with a description of what it opens and what it does not

**Checkpoint**: All nine user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and final validation

- [X] T148 [P] Add a test to `server/routes/api/dataConnections/dataConnections.test.ts` that captures `Logger` output and `Event` rows across create, update, test, preview, refresh and delete and asserts no token, key, password, Google token, reader email or response content appears (quickstart.md scenario 9 step 4, SC-008)
- [X] T149 [P] Add a test to `server/routes/api/dataTables/dataTables.test.ts` that with `DATA_TABLES_ENABLED=false` every `dataConnections.*`, `dataTables.*` and `googleSheets.*` route refuses, both refresh tasks do nothing, and document content is unchanged (FR-044)
- [X] T150 [P] Show a static placeholder with a configuration summary instead of live data for data tables in templates and revision history by providing a non-loading `DataTableContext` in `app/scenes/Document/components/RevisionViewer.tsx` and `app/scenes/Settings/Template.tsx` (R17 review decision)
- [X] T151 [P] Verify plan.md design note 1 by searching `server/` and `plugins/google/server/` for outbound request calls in this feature's files and confirming only `server/utils/DataTableFetcher.ts` calls `server/utils/fetch.ts` (token exchange and revocation in `plugins/google/server/sheets.ts` and `plugins/google/server/api/googleSheets.ts` excepted, to Google's fixed endpoints)
- [X] T152 Review every new exported member under `shared/types/dataTables.ts`, `shared/utils/dataTables.ts`, `shared/editor/`, `server/` and `app/` for JSDoc, class member order, early returns and stable props on list rows per `AGENTS.md`
- [X] T153 Run `yarn tsc`, `yarn lint` and `yarn format`, then each test file listed in quickstart.md "Automated checks" with `yarn test <file>`, and fix failures
- [ ] T154 Walk through quickstart.md manual scenarios 1 to 9 and the performance check (SC-002: one `dataTables.results` call per document, no source request, median within 50 ms) against a running instance and record any deviation as a follow-up task in this file
- [ ] T155 Follow-up from T154: walk through quickstart.md manual scenarios 1 to 9 and the SC-002 performance check in a browser against a running instance. T154 could not be carried out during implementation because the environment had no browser (and no `rsync` for the `verify-outline` skill), so the client flows (insert dialog, inspector, settings screens, share view) are covered only by `yarn tsc`, lint and the production build, not by a manual run

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 11)**: All depend on Foundational. Story-to-story dependencies are listed below.
- **Polish (Phase 12)**: Depends on the stories being delivered.

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1) ─┬─▶ US2 (P1)
                       │             ├─▶ US7 (P3)   needs US2's refresh task for T125, T128
                       │             ├─▶ US9 (P3)
                       │             └─▶ US8 (P3)   connection deletion half
                       ├─▶ US3 (P2)                 no connection needed; US2 adds refresh
                       ├─▶ US4 (P2) ───▶ US8 (P3)   offboarding half
                       ├─▶ US5 (P2)                 needs one source (US1 or US3) to inspect
                       └─▶ US6 (P2)                 needs one source (US1 or US3) to have results
```

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After Foundational plus one source. In priority order that source is US1.
- **US3 (P2)**: After Foundational. Independent of US1; background refresh for links comes from US2.
- **US4 (P2)**: After Foundational. Independent of US1 and US3.
- **US5 (P2)**: After Foundational plus one source. Its per-sign-in-method tests (T098) need US1.
- **US6 (P2)**: After Foundational plus one source with stored results.
- **US7 (P3)**: After US1 and US2. T124's export and download cases need US6, and its inspect case needs US5.
- **US8 (P3)**: After US4 (offboarding, reassignment) and US1 and US2 (connection deletion, cleanup task).
- **US9 (P3)**: After US1. T141's link case needs US3.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Migrations before models; models before helpers; helpers before routes; routes before stores; stores before components.
- Tasks that edit the same file run in ID order: `server/utils/DataTableFetcher.ts`, `server/models/helpers/DataTableHelper.ts`, `server/routes/api/dataTables/dataTables.ts`, `shared/editor/components/DataTable.tsx`, `app/editor/components/DataTableDialog.tsx` and `app/editor/menus/dataTable.tsx` are each touched by several stories.

### Parallel Opportunities

- Phase 1: T002 to T005 in parallel after or alongside T001.
- Phase 2: T006 to T010 in parallel; then T011, T014, T015, T024, T025 and T027 in parallel with the sequential chains T012 → T013 → T016, T017 → T018 → T019, T020 → T021 and T022 → T023 → T026.
- Each story: all of its test tasks marked [P] in parallel; then models, policy, presenter and client model tasks marked [P].
- Across stories after Phase 2: US3 and US4 can be staffed in parallel with US1, as long as edits to the shared files listed above are merged in ID order.

---

## Parallel Example: User Story 1

```bash
# Write all tests for User Story 1 together:
Task: "T032 Model tests in server/models/DataConnection.test.ts"
Task: "T033 Route tests in server/routes/api/dataConnections/dataConnections.test.ts"
Task: "T034 Connection cases in server/utils/DataTableFetcher.test.ts"
Task: "T035 Connection cases in server/models/helpers/DataTableHelper.test.ts"
Task: "T036 Connection cases in server/routes/api/dataTables/dataTables.test.ts"

# After the migrations (T037, T038), build independent files together:
Task: "T039 DataConnection model in server/models/DataConnection.ts"
Task: "T040 DataConnectionCollection model in server/models/DataConnectionCollection.ts"
Task: "T042 Policy in server/policies/dataConnection.ts"
Task: "T043 Presenter in server/presenters/dataConnection.ts"
Task: "T051 Client model in app/models/DataConnection.ts"
Task: "T053 Settings components in app/scenes/Settings/components/"
```

## Parallel Example: User Story 2

```bash
# Tests:
Task: "T057 Freshness cases in server/models/helpers/DataTableHelper.test.ts"
Task: "T058 server/queues/tasks/RefreshDataTablesTask.test.ts"
Task: "T059 server/queues/tasks/CleanupDataTableResultsTask.test.ts"
Task: "T060 server/queues/processors/DataTablesProcessor.test.ts"
Task: "T061 Refresh cases in server/routes/api/dataTables/dataTables.test.ts"
Task: "T062 Five-minute cases in server/routes/api/cron/cron.test.ts"

# Independent implementation files once T065 and T066 are done:
Task: "T067 server/queues/tasks/RefreshDataTableResultTask.ts"
Task: "T069 server/queues/tasks/CleanupDataTableResultsTask.ts"
Task: "T070 server/queues/processors/DataTablesProcessor.ts"
```

## Parallel Example: User Stories 3 to 9

```bash
# US3: T075 and T076 together.
# US4: T081, T082, T083, T084 together; then T085, T088, T089, T095 together.
# US5: T098, T099, T100 together; then T101 and T103 together.
# US6: T105 to T108 and T110 together, then T109; then T119 alongside the T111 → T112 → T113 chain.
# US7: T123, T124, T125 together; then T129 and T130 together.
# US8: T131, T132, T133 together; then T134, T138, T139 together.
# US9: T141 and T142 together; T143 alongside T144.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: quickstart.md scenarios 1 and 4, and `yarn test` on the five test files touched so far.
5. Keep the workspace flag off outside test workspaces. The MVP has no background refresh yet, so add US2 before any wider beta.

### Incremental Delivery

1. Setup + Foundational → block and plumbing in place, nothing loads.
2. US1 → connection tables (MVP).
3. US2 → freshness, background refresh, **Refresh now**. This completes the P1 slice and is the first releasable beta.
4. US3, US5, US6 → links, inspector, shared pages and exports.
5. US4, then US8 → Google Sheets with offboarding. Do not release US4 to real workspaces without US8.
6. US7, US9 → reader identity and internal sources.
7. Polish → cross-cutting checks and full quickstart validation.

### Parallel Team Strategy

1. Everyone completes Setup and Foundational together.
2. Then: developer A takes US1 → US2; developer B takes US3 → US5; developer C takes US4 → US8.
3. US6, US7 and US9 follow as their prerequisites land.
4. Agree an owner for each shared file listed under "Within Each User Story" to keep edits in ID order.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- [Story] labels map tasks to user stories in spec.md for traceability.
- Verify tests fail before implementing, and reload models in tests to verify persistence.
- Constraints come from data-model.md by citation. If a constraint changes, change it there and the citing tasks follow.
- `DataTable` index rows never decide whether a fetch is allowed; `DataTableHelper.authorize` always re-derives that from document content and database records.
- Commit after each task or logical group. Stop at any checkpoint to validate the story independently.
