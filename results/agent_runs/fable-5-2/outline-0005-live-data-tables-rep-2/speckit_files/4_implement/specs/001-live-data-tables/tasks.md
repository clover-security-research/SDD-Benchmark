---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but the design documents make tests part of the deliverable: [contracts/api.md](./contracts/api.md) lists seven authorization invariants that "each need a test", [contracts/editor-block.md](./contracts/editor-block.md) lists required Markdown round-trip tests, [quickstart.md](./quickstart.md) names the test files that must pass, and the repository guidelines require collocated tests. Test tasks therefore sit next to the code they cover. They are not ordered test-first.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8)
- Every description names the exact file paths

## Path Conventions

- Existing monorepo layout from [plan.md](./plan.md): `server/`, `app/`, `shared/`, `plugins/google/`. No new top-level directory and no new test directory.
- Tests are collocated `*.test.ts` files. A server test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.
- Migrations are generated with `yarn sequelize migration:create --name=<name>` and land in `server/migrations/`.
- Field constraints are **not** repeated in tasks. A citation such as "data-model.md `DataConnection.baseUrl`" means: implement the field exactly as its row and the validation notes of that entity in [data-model.md](./data-model.md) define it. Block attributes (data-model.md section 8) are cited as `data_table.<attribute>`. Items of section 7 are cited by their own names.
- "R<n>" refers to a decision in [research.md](./research.md). "FR-<n>" refers to [spec.md](./spec.md).

## Rules that apply to every task

- Repository guidelines in `AGENTS.md` bind all code: no `any`, JSDoc on every exported member, early returns, policies before data access, presenters for responses, zod validation, thin routes, JSON and array attributes replaced and not mutated, background work scheduled after commit and non-fatally, `Redis.ephemeralClient` for locks and rate limits.
- No Markdown file is created outside `specs/`.
- UI strings are written in the components in US English with full grammar. Translation files are not edited by hand.
- Only `server/utils/dataTables/DataTableFetcher.ts` makes requests to sources, and only `DataTableAuthorizer.resolve` grants permission to read a source or a stored result ([plan.md](./plan.md), Design Summary 1 and 2).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, switches and shared types that everything else imports

- [X] T001 Add the `csv-parse` server dependency with `yarn add csv-parse` and commit the resulting `package.json` and `yarn.lock` (R10)
- [X] T002 [P] Add `DATA_TABLES_ENABLED`, `DATA_TABLES_ALLOWED_TEAM_IDS` and `DATA_TABLES_ALLOW_INTERNAL` to `server/env.ts` with the defaults of data-model.md section 7, and document them in `.env.sample` together with the `5min` cron period (hourly fallback) and the Google redirect URI `<URL>/api/google.sheets.callback`
- [X] T003 [P] Create `shared/types/dataTables.ts` with the source kinds, refresh intervals (and their durations), table statuses, fetch error codes, and the `Source`, `TableState`, share table state, preview response and inspection record types from contracts/api.md section 2 and contracts/outbound-requests.md sections 5 and 6
- [X] T004 [P] Add `TeamPreference.DataTablesInternalAccess` to `shared/types/team.ts` and its default to `shared/constants.ts` per data-model.md section 7 `TeamPreference.DataTablesInternalAccess`
- [X] T005 [P] Add the event names of data-model.md section 9 (`dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataTables.change_author`, `dataTables.take_over`, `dataTables.request_owner`, `dataTables.accept_owner`) and their event payload types to `server/types.ts`
- [X] T006 [P] Create a programmable local HTTP test source in `server/test/DataTableTestSource.ts` for fetcher, task and route tests: serves JSON and CSV, can require a key, counts requests, records the headers and address of each request, and can be told to redirect (same host and second host), paginate by `Link` header, `next` and `links.next`, respond slowly, and respond with a large body. No test may contact a third party

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The block, the fetch engine, stored results, the single authorizer, the load path and the client plumbing that every source kind uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database and models

- [X] T007 Generate and write the migration for `data_connections` and `data_connection_collections` in `server/migrations/` with the columns, foreign keys, primary key and indexes of data-model.md sections 1 and 2
- [X] T008 Generate and write the migration for `data_table_results` in `server/migrations/` with the columns, foreign keys and the four indexes of data-model.md section 4 (after T007)
- [X] T009 Generate and write the migration for `data_table_bindings` in `server/migrations/` with the columns, foreign keys and the five indexes of data-model.md section 3 (after T008)
- [X] T010 [P] Create the `DataConnection` model in `server/models/DataConnection.ts` per data-model.md `DataConnection.id`, `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.availability` and `DataConnection.deletedAt`, including the four rules under "Validation" of that section (the FR-003 rule as a `BeforeUpdate` hook) and the normalization of `baseUrl`
- [X] T011 [P] Create the `DataConnectionCollection` model in `server/models/DataConnectionCollection.ts` per data-model.md `DataConnectionCollection.connectionId` and `DataConnectionCollection.collectionId`
- [X] T012 [P] Create the `DataTableResult` model in `server/models/DataTableResult.ts` per data-model.md `DataTableResult.id`, `DataTableResult.teamId`, `DataTableResult.requestKey`, `DataTableResult.kind`, `DataTableResult.connectionId`, `DataTableResult.authorId`, `DataTableResult.readerId`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.rowCount`, `DataTableResult.truncated`, `DataTableResult.fetchedAt`, `DataTableResult.attemptedAt`, `DataTableResult.expiresAt`, `DataTableResult.lastError`, `DataTableResult.inspection`, `DataTableResult.lastViewedAt` and `DataTableResult.orphanedAt`, with model methods `recordSuccess` and `recordFailure` that follow the "Rules" of that section (a failed attempt leaves rows, columns and `fetchedAt` untouched; JSON columns are replaced)
- [X] T013 [P] Create the `DataTableBinding` model in `server/models/DataTableBinding.ts` per data-model.md `DataTableBinding.id`, `DataTableBinding.teamId`, `DataTableBinding.documentId`, `DataTableBinding.tableId`, `DataTableBinding.kind`, `DataTableBinding.sourceKey`, `DataTableBinding.connectionId`, `DataTableBinding.authorizedCollectionId`, `DataTableBinding.authorId`, `DataTableBinding.requestKey`, `DataTableBinding.refreshInterval`, `DataTableBinding.lastViewedAt`, `DataTableBinding.needsOwnerSince`, `DataTableBinding.requestedOwnerId`, `DataTableBinding.requestedById` and `DataTableBinding.requestedAt`
- [X] T014 Register the four models and their associations in `server/models/index.ts` and add `buildDataConnection`, `buildDataTableResult`, `buildDataTableBinding` and a helper that builds a document containing a `data_table` node to `server/test/factories.ts`
- [X] T015 [P] Write `server/models/DataConnection.test.ts`: each validation rule of data-model.md section 1, the `BeforeUpdate` rule for a changed `baseUrl` or `authType` without a new `secret`, the secret being encrypted at rest and absent from event changesets, and persistence verified by reloading the model

### Feature switches

- [X] T016 [P] Create `server/utils/dataTables/DataTableFeature.ts` with `isEnabledForTeam(team)` (R18) and `isInternalAccessAllowed(team)` (R8, "Effective value") and cover both in `server/utils/dataTables/DataTableFeature.test.ts`, including the cloud-hosted case
- [X] T017 Expose `team.dataTablesEnabled` in `server/presenters/team.ts` and `app/models/Team.ts`, and accept the `dataTablesInternalAccess` preference from admins in `server/routes/api/teams/schema.ts` only when the installation is not cloud hosted (data-model.md section 7; contracts/api.md section 4), with a test in `server/routes/api/teams/teams.test.ts` that the change is recorded by the `teams.update` event and refused on cloud

### Block

- [X] T018 [P] Create the shared zod schema for block attributes in `shared/editor/lib/dataTable.ts` per data-model.md `data_table.id`, `data_table.kind`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.authorId`, `data_table.rowsPath`, `data_table.columns` and `data_table.refreshInterval`; attributes that do not belong to the node's kind are dropped (contracts/editor-block.md section 1); cover it in `shared/editor/lib/dataTable.test.ts`
- [X] T019 Create the `data_table` atom node in `shared/editor/nodes/DataTable.tsx` and register it in `shared/editor/nodes/index.ts`: schema and attributes (contracts/editor-block.md section 1), `toDOM` and `parseDOM` through the T018 schema with no `href` or `src` (section 4), and the `:::data-table` Markdown container rule and serializer with the leading blank line written separately from the opener (section 3; follow `shared/editor/nodes/Notice.tsx` and `shared/editor/rules/notices.ts`)
- [X] T020 Assign missing ids and re-assign a duplicated id on local changes through `RepairPlugin` in `shared/editor/nodes/DataTable.tsx` (contracts/editor-block.md section 2, R3), and confirm with a test in `server/models/helpers/ProseMirrorHelper.test.ts` that `ProsemirrorHelper.assignMissingIds` gives a `data_table` node an id on the server
- [X] T021 [P] Write `shared/editor/nodes/DataTable.test.ts`: Markdown parse/serialize/parse equality at the top level, inside list items and inside blockquotes, including after an empty paragraph; invalid JSON or attributes parse as a plain paragraph; DOM round trip through `data-config`; duplicate ids repaired only for local changes
- [X] T022 [P] Add a test to `server/commands/documentUpdater.test.ts` that a Markdown patch edit elsewhere in a document leaves a `data_table` block and all its attributes untouched (contracts/editor-block.md section 3)

### Fetch engine

- [X] T023 Add the `silent` option to `server/utils/fetch.ts` so that the wrapper's own logging of addresses, headers and init is skipped (R8), with a test in the existing test file for that module
- [X] T024 [P] Create `server/utils/dataTables/DataTableNetworkPolicy.ts` returning the `allowIPAddressList` for a kind and workspace exactly as the table in contracts/outbound-requests.md section 3 (never `allowPrivateIPAddress`), with `server/utils/dataTables/DataTableNetworkPolicy.test.ts` covering each row of that table and that loopback, link-local, metadata and IPv6 unique local addresses are never added
- [X] T025 [P] Create `server/utils/dataTables/DataTableParser.ts`: format detection, JSON rows at `rowsPath`, candidate paths for the preview, CSV with `csv-parse` using its record limit, column union, stringification and the row, column and cell caps (R10; contracts/outbound-requests.md sections 2 and 4), with `server/utils/dataTables/DataTableParser.test.ts` including a large-input case that stops at the row limit
- [X] T026 [P] Create `server/utils/dataTables/DataTableInspection.ts` with `build` (masking by position and by value before anything is stored or returned, `Set-Cookie` redaction, 64 KB body excerpt) and `toCurl`, per contracts/outbound-requests.md section 5 and R12, with `server/utils/dataTables/DataTableInspection.test.ts` covering each masking rule, the percent-encoded and Base64 forms, and a secret echoed in a redirect address and in the body
- [X] T027 [P] Create `server/utils/dataTables/requestKey.ts` with `sourceKey` and `requestKey` hashing as defined by data-model.md `DataTableBinding.sourceKey` and `DataTableResult.requestKey` (R5), with `server/utils/dataTables/requestKey.test.ts` proving that workspace, access principal and reader each change the key and that columns, labels and interval do not
- [X] T028 Create `server/utils/dataTables/DataTableFetcher.ts` on top of the `fetch` wrapper with `silent: true`: `GET` only, `http:` and `https:` only, fixed headers, no cookies, manual redirect loop, next-page loop, per-request and overall limits enforced while reading, first-page-only mode for previews, a pluggable credential provider that is asked per hop, error codes, one operational log entry and the `datatables.fetch` and `datatables.fetch.duration` metrics per fetch, and an inspection record from T026 (contracts/outbound-requests.md sections 1, 2, 4, 6 and 7; R8, R19)
- [X] T029 Write `server/utils/dataTables/DataTableFetcher.test.ts` against the T006 test source: body over 10 MB stops while reading, response slower than 15 s, sixth redirect, 21st page, repeated next address, more than 5,000 rows marked truncated, unsupported content, a refused loopback, link-local and private address, a redirect to a private address, and that the log entry contains no path, query string, header value or response content

### Authorization, storage and load path

- [X] T030 [P] Create `server/models/helpers/DataTableHelper.ts` with `findTable(document, tableId)` (first match in document order, from persisted content only), `listTables(document)` and `projectColumns(result, block)` returning the chosen columns, labels and missing columns, with `server/models/helpers/DataTableHelper.test.ts`
- [X] T031 Create `server/utils/dataTables/DataTableAuthorizer.ts` with `resolve({ document, tableId, reader?, share? })` and a variant for an unsaved preview source: the common states `disabled`, `not_found` and `invalid` of the state table in data-model.md section 3, lazy creation and update of the binding (R2), computation of the `requestKey`, mirroring of `DataTableBinding.refreshInterval` from the block, and a dispatch by kind whose branches are added by US1, US3 and US4 (an unimplemented kind resolves to `needs_setup`); cover the common states in `server/utils/dataTables/DataTableAuthorizer.test.ts`
- [X] T032 Create `server/presenters/dataTable.ts` with `presentDataTable` for the editor and reader audiences of contracts/api.md section 2 (`TableState` field rules, projection to chosen columns, `editor` only with `update`, and the collapsing of configuration statuses to `error` or `ok` with `stale` for callers without `update`), with `server/presenters/dataTable.test.ts` asserting authorization invariant 4
- [X] T033 Create `server/queues/tasks/RefreshDataTableTask.ts`: input is a binding id (never an address); it reloads the document, runs `DataTableAuthorizer`, takes a `MutexLock` on the `requestKey` through `Redis.ephemeralClient`, fetches with `DataTableFetcher`, and writes the outcome with `recordSuccess` or `recordFailure`; only state `ok` leads to a request; a binding whose document or block is gone is removed
- [X] T034 Create `server/routes/api/dataTables/schema.ts`, `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/index.ts`, and mount the router in `server/routes/api/index.ts`, with `dataTables.load` for signed-in readers (`read` on the document, slug resolved to the document id, never fetches inline, schedules T033 non-fatally for a missing result, answers `disabled` per table when the feature is off) and `dataTables.preview` (`update` on the document, inline first-page fetch through the authorizer's preview variant, stores nothing, returns the masked inspection) per contracts/api.md section 2
- [X] T035 Write `server/routes/api/dataTables/dataTables.test.ts` with authorization invariants 1, 2 and 7 of contracts/api.md, slug input, a reader who lost access to the document, a table copied into another workspace, and the feature switched off; and `server/queues/tasks/RefreshDataTableTask.test.ts` for the stored outcome of a success and of a failure, verified by reloading the result
- [X] T036 Reduce `data_table` nodes to `{ id }` in the public options of `DocumentHelper.toJSON` in `server/models/helpers/DocumentHelper.tsx` so that `server/presenters/document.ts` derives public `data` and `text` from the reduced content (R16; contracts/api.md section 4), and verify that the server-rendered share page in `server/routes/app.ts` and every other serializer reachable with a share id use it
- [X] T037 Add tests to `server/routes/api/documents/documents.test.ts` and `server/routes/api/shares/shares.test.ts` that request every share-reachable route for a shared document containing one table of each kind and assert that the connection id, path, link, spreadsheet id, range and author id are absent, and add the unit case to `server/models/helpers/DocumentHelper.test.ts`

### Client plumbing

- [X] T038 [P] Create `app/stores/DataTablesStore.ts` and register it in `app/stores/RootStore.ts`: one batched `dataTables.load` per document through `KeyedCoalescedFetch`, results in an `observable.map` keyed by `documentId:tableId`, retry with backoff on `not_found` only for a block held locally (R4), and methods for `preview` (R15)
- [X] T039 Create the read view in `shared/editor/components/DataTable.tsx` and use it as the node view of `shared/editor/nodes/DataTable.tsx`: rows as text nodes, link cells through `sanitizeUrl` with the `rel` and `target` of contracts/editor-block.md section 5, sort and filter in component state (FR-041), "Updated … ago", truncation and missing-column notices, one placeholder per status of contracts/api.md section 2, a neutral placeholder when the feature is off, and the configuration summary without any request in revision history and templates; accessible table semantics and labels
- [X] T040 Provide results to the node view through an editor prop in `app/editor/index.tsx` backed by T038, with stable props and a narrow computed value for "is this table loading", so that `shared/` imports nothing from `app/` (contracts/editor-block.md section 5)
- [X] T041 [P] Create the insert dialog shell in `app/components/DataTables/InsertDialog.tsx`: choose the source kind (kinds are registered by US1, US3 and US4 and only offered when available), a slot for the source form, preview of 50 rows from `dataTables.preview` with its error, column selection and header renaming, refresh interval (default per data-model.md `data_table.refreshInterval`), and insertion of the node (contracts/editor-block.md section 7)
- [X] T042 Create `app/components/DataTables/SettingsDialog.tsx` (same steps for an existing block; columns, headers and interval editable by anyone who can edit) and the table menu in `app/editor/menus/dataTable.tsx` with **Settings**, shown only to people who can edit the document
- [X] T043 Add the **Data table** item to `app/editor/menus/block.tsx` (`/data`, also matched by "table") opening T041, hidden when `team.dataTablesEnabled` is false

**Checkpoint**: The block exists, travels through Markdown and the clipboard, is reduced for public payloads, and the fetch, authorize, store and load path works for a source kind once a story adds its branch

---

## Phase 3: User Story 1 - Admin connects a source and an editor adds a table from it (Priority: P1) 🎯 MVP

**Goal**: An admin creates a connection in Settings → Data; an editor inserts a table from it; everyone who can read the document sees the rows and nobody ever sees the secret

**Independent Test**: Create a connection to the test source, insert a table from it, and confirm that a read-only member sees the rows and that no response contains the secret (quickstart.md scenario 1)

### Implementation for User Story 1

- [X] T044 [P] [US1] Create the policy in `server/policies/dataConnection.ts` and register it in `server/policies/index.ts`: admins create, read, update, delete and test; members and viewers list; guests do not list (FR-005)
- [X] T045 [P] [US1] Create `server/presenters/dataConnection.ts` with the admin `DataConnection` shape and the `DataConnectionSummary` shape of contracts/api.md section 1 (`hasSecret` instead of the secret; `collectionIds` limited to collections the caller can read, the rest in `hiddenCollectionCount`), with `server/presenters/dataConnection.test.ts` asserting that no shape contains `secret` and that the summary omits `baseUrl`, `authParamName` and `username`
- [X] T046 [P] [US1] Create `server/utils/dataTables/DataTableUrl.ts` with `resolve(base, path)` and `isWithinBase(base, address)` per R9 steps 1 to 3, with `server/utils/dataTables/DataTableUrl.test.ts` covering every rejected path form of R9 and quickstart.md step 1f, a path at the base path, and segment-boundary (not string-prefix) containment
- [X] T047 [US1] Add connection credentials to `server/utils/dataTables/DataTableFetcher.ts` as a credential provider for the five values of data-model.md `DataConnection.authType` (sent as in contracts/outbound-requests.md "Credentials"), attached per hop only when `DataTableUrl.isWithinBase` holds, the query key added per request and never part of a followed next link, and a path that already carries the key parameter refused (FR-016, FR-022)
- [X] T048 [US1] Extend `server/utils/dataTables/DataTableFetcher.test.ts`: each auth type reaches the test source as specified; a redirect and a next link to a second host arrive there without key, `Authorization` or query key; a redirect back inside the base address carries them again; the inspection record marks `credentialsSent` per hop and contains no secret
- [X] T049 [US1] Add the connection branch to `server/utils/dataTables/DataTableAuthorizer.ts` exactly as the `connection:` rows of the state table in data-model.md section 3 except `personal` (US7): `needs_setup`, `source_removed`, `refused`, `ok` when the `sourceKey` equals the binding's, `ok` with the binding written when the connection is available in the document's collection (drafts: `DataConnection.availability` `all` only), otherwise `unavailable`; the network policy receives `isInternalAccessAllowed`
- [X] T050 [US1] Extend `server/utils/dataTables/DataTableAuthorizer.test.ts` and `server/routes/api/dataTables/dataTables.test.ts` for FR-006 to FR-008: a block pasted, imported or written through the API into a document of a collection that is not selected makes zero requests to the test source; a moved document keeps loading and a later path change is evaluated against the destination collection; a connection of another workspace resolves to `needs_setup`; `preview` with a connection that is not available is refused without a request
- [X] T051 [US1] Create `server/routes/api/dataConnections/schema.ts`, `server/routes/api/dataConnections/dataConnections.ts` and `server/routes/api/dataConnections/index.ts` and mount them in `server/routes/api/index.ts` with `list` (both variants), `info`, `create`, `update`, `delete` and `test` per contracts/api.md section 1: cross-field validation with the distinguishable errors `secret_required`, `invalid_base_url` and `collection_not_found`; collections written in the same transaction; events from T005 without the secret; delete as the "Delete" lifecycle of data-model.md section 1 (clear `DataConnection.secret`, soft delete, stamp `DataTableResult.orphanedAt`) in one transaction; `test` as one `GET` through `DataTableFetcher` returning no body or headers, 10 per minute
- [X] T052 [US1] Write `server/routes/api/dataConnections/dataConnections.test.ts`: admin-only methods refused to members, viewers and guests; member list shape; guest list refused but the `documentId` variant allowed with `update` on the document and limited to that collection (drafts get `all` only); `update` without `secret` after a changed base address or auth type answers `secret_required`; no response and no event contains the secret; delete clears the secret, verified by reloading; `test` obeys the network policy
- [X] T053 [P] [US1] Create `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts` (list, picker list per document without scanning `orderedData` per row, create, update, delete, test) and register the store in `app/stores/RootStore.ts`
- [X] T054 [US1] Create the Settings → Data scene in `app/scenes/Settings/Data.tsx` and add its entry to `app/hooks/useSettingsConfig.ts` (members and viewers, hidden when `team.dataTablesEnabled` is false): the connection list with name, sign-in type, creator and availability; open, edit, test and delete only for admins (FR-005)
- [X] T055 [US1] Create the connection form in `app/scenes/Settings/components/DataConnectionForm.tsx`: the fields of contracts/api.md `dataConnections.create` with client validation matching data-model.md `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authParamName` and `DataConnection.username`; a write-only secret field that is never prefilled; the secret required again when the base address or sign-in method changes (FR-003); a warning when a secret would be sent over plain `http:`; **Available in** with a collection picker; **Test** showing status and duration
- [X] T056 [US1] Add the **Reach internal services** switch to `app/scenes/Settings/Data.tsx` for admins, bound to `TeamPreference.DataTablesInternalAccess`, not rendered when cloud hosted, with a description that it applies to connection tables only (FR-024, FR-025)
- [X] T057 [US1] Create `app/components/DataTables/ConnectionSourceForm.tsx` and register it in `app/components/DataTables/InsertDialog.tsx` and `app/components/DataTables/SettingsDialog.tsx` as **From a connection**: connections from `dataConnections.list` with the current `documentId`, a path field, and the list selector fed by `rowsPathCandidates` (FR-014, FR-017)
- [X] T058 [US1] Show editors the reason for `unavailable`, `refused` and `needs_setup` in `shared/editor/components/DataTable.tsx` (from `editor.error`), while readers see only the last result or a plain error state (FR-033)

**Checkpoint**: Quickstart scenario 1 (a to h) passes. Viewers see rows once the first scheduled fetch completes

---

## Phase 4: User Story 2 - Tables stay fresh without slowing pages or hammering sources (Priority: P1)

**Goal**: Stored results are shown at once, refreshed in the background on their interval and on demand by editors, and a source receives the same request at most once per interval

**Independent Test**: Put the same table on several documents, open them repeatedly with several accounts, and count the requests at the test source during one interval (quickstart.md scenario 2)

### Implementation for User Story 2

- [X] T059 [US2] Add freshness to `server/models/DataTableResult.ts`: `isFresh`, and the computation of `DataTableResult.expiresAt` from the shortest `DataTableBinding.refreshInterval` among valid bindings that use the result, with manual-only bindings not contributing and a failed attempt pushed out by the same interval and at least 5 minutes (R5 "Freshness"), covered in `server/models/DataTableResult.test.ts`
- [X] T060 [US2] Extend `server/queues/tasks/RefreshDataTableTask.ts`: after taking the lock re-read the result and exit when it is fresh and the run is not forced; accept `force`; write `expiresAt` through T059 (R6 "Deduplication")
- [X] T061 [US2] Extend `server/routes/api/dataTables/dataTables.ts` `load`: return fresh and stale results without contacting the source, schedule a refresh only for a stale or missing result with `refreshing: true`, set `stale` after a failed attempt, update `DataTableBinding.lastViewedAt` for signed-in readers at most hourly, emit the `datatables.load` metric with `stored: hit|stale|miss`, and apply the 100 per minute rate limit
- [X] T062 [US2] Add `dataTables.refresh` to `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts` (`update` on the document, forced refresh, 20 per minute per person) and apply the 20 per minute limit to `dataTables.preview` (FR-015, FR-028)
- [X] T063 [P] [US2] Add `TaskInterval.FiveMinutes = "5min"` to `server/queues/tasks/base/CronTask.ts`, a matching interval in `server/services/cron.ts`, and the `5min` period in `server/routes/api/cron/`, with five-minute tasks also picked up by the hourly run when the period is never sent (R7)
- [X] T064 [US2] Create `server/queues/tasks/RefreshDataTablesTask.ts` (cron, five minutes): select results that are expired, have no `DataTableResult.readerId`, and have a binding with `DataTableBinding.lastViewedAt` within 7 days, oldest first with a limit, and schedule one `RefreshDataTableTask` per result (FR-031)
- [X] T065 [US2] Extend `server/queues/tasks/RefreshDataTableTask.test.ts` and add `server/queues/tasks/RefreshDataTablesTask.test.ts`: thirty bindings in thirty documents with different columns and many loads cause one request at the test source within an interval; two tables with the same source and different columns share one result; concurrent tasks for one `requestKey` make one request; a failed fetch keeps the rows and is not retried before the interval; a table not viewed for 7 days and a manual-only table are not picked; a result still renders after the Redis ephemeral store is flushed (FR-032)
- [X] T066 [US2] Extend `server/routes/api/dataTables/dataTables.test.ts`: `load` never calls the fetcher inline; `refresh` is refused to a reader without `update` and to a share request; the twenty-first `refresh` and `preview` in a minute are rate limited; a failed refresh returns the last rows with `stale: true` and the reason only inside `editor`
- [X] T067 [US2] Extend `app/stores/DataTablesStore.ts` with polling while `refreshing` is true (backoff, until `fetchedAt` changes or 30 seconds pass) and a `refresh` action, and add **Refresh now** to `app/editor/menus/dataTable.tsx` for people who can edit, with the rate-limit message surfaced as a full sentence
- [X] T068 [US2] Show the "could not be updated" notice for stale results in `shared/editor/components/DataTable.tsx`, with the reason for editors only, and keep "Updated … ago" tied to `fetchedAt` (FR-033)

**Checkpoint**: Quickstart scenario 2 (a to f) passes

---

## Phase 5: User Story 3 - Quick table from a link (Priority: P2)

**Goal**: An editor inserts a table from a public CSV or JSON link with no connection, and such a link can never reach an internal address

**Independent Test**: Insert a quick table from a public CSV file served by the test source and confirm that it renders, refreshes and sorts; try the refused addresses (quickstart.md scenario 3)

### Implementation for User Story 3

- [X] T069 [US3] Add the link branch to `server/utils/dataTables/DataTableAuthorizer.ts` per the `link:` rows of the state table in data-model.md section 3, validating `data_table.url` and using the quick-table row of the network policy regardless of **Reach internal services** (FR-025)
- [X] T070 [US3] Accept the `link` source in `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts`, and make `server/queues/tasks/RefreshDataTableTask.ts` fetch link tables with no credential provider, no cookies and no reader identity (FR-026)
- [X] T071 [US3] Extend `server/routes/api/dataTables/dataTables.test.ts` and `server/utils/dataTables/DataTableFetcher.test.ts` for quickstart.md steps 3b to 3e: links to loopback, `localhost`, `169.254.169.254`, a private address, a name resolving to a private address and a public address redirecting to a private one are refused with `address_not_allowed` and show no content; a quick table to a private address stays refused with **Reach internal services** on while a connection table to it works, then is refused with the preference off and with `DATA_TABLES_ALLOW_INTERNAL=false`; an embedded-credential link is `invalid`; a quick-table result of one workspace is never served to another
- [X] T072 [P] [US3] Create `app/components/DataTables/LinkSourceForm.tsx` and register it in `app/components/DataTables/InsertDialog.tsx` and `app/components/DataTables/SettingsDialog.tsx` as **From a link**: the link field validated per data-model.md `data_table.url`, the JSON list selector fed by `rowsPathCandidates` per data-model.md `data_table.rowsPath`, and the FR-049 notice with the wording of contracts/editor-block.md section 7

**Checkpoint**: Quickstart scenario 3 passes

---

## Phase 6: User Story 4 - Google Sheets table (Priority: P2)

**Goal**: A member connects Google read-only and publishes a sheet range as a table; readers see it without access to the sheet; nobody else can point that member's account at other data

**Independent Test**: One member publishes a range from a sheet only they can open; another member reads the rows in the document and cannot make the first member's account read any other range or sheet (quickstart.md scenario 4)

### Implementation for User Story 4

- [X] T073 [US4] Generate and write the migration for `sheet_publications` in `server/migrations/` with the columns, foreign keys and the two indexes of data-model.md section 5
- [X] T074 [US4] Create the `SheetPublication` model in `server/models/SheetPublication.ts` per data-model.md `SheetPublication.id`, `SheetPublication.teamId`, `SheetPublication.userId`, `SheetPublication.spreadsheetId`, `SheetPublication.range` and `SheetPublication.revokedAt` (revoked rows are never reactivated), register it in `server/models/index.ts` and add `buildSheetPublication` and a linked Google Sheets account builder to `server/test/factories.ts`
- [X] T075 [P] [US4] Add `IntegrationService.GoogleSheets` to `shared/types/integrations.ts` for the linked account of data-model.md section 6 (`Integration.type`, `Integration.service`, `IntegrationAuthentication.service`, `IntegrationAuthentication.token`, `IntegrationAuthentication.refreshToken`)
- [X] T076 [P] [US4] Create `plugins/google/shared/GoogleSheetsUtils.ts`: authorization URL with the scope and parameters of contracts/api.md section 3, state with workspace id and nonce, sheet link parsing to data-model.md `SheetPublication.spreadsheetId`, and A1 range normalization per data-model.md `SheetPublication.range` and R13, with `plugins/google/shared/GoogleSheetsUtils.test.ts`
- [X] T077 [US4] Create `plugins/google/server/api/sheets.ts` and `plugins/google/server/api/schema.ts` with `GET /api/google.sheets.callback` (app session, state nonce verified, code exchanged, one `Integration` and `IntegrationAuthentication` per user and workspace stored, `apexAuthRedirect` for workspace subdomains, no token returned) and register it as `Hook.API` in `plugins/google/server/index.ts` only when the Google client is configured; cover it in `plugins/google/server/api/sheets.test.ts` including a wrong nonce and an API key
- [X] T078 [US4] Create `plugins/google/server/sheets.ts`: token refresh through `IntegrationAuthentication.refreshTokenIfNeeded` and a values read through `DataTableFetcher` at the address of contracts/outbound-requests.md section 1, with the token sent only to `sheets.googleapis.com`, a redirect treated as an error, the first row as headers, the row limit shared with other kinds, and the errors `google_unauthorized` and `google_not_found`; the token is masked in the inspection record (FR-040)
- [X] T079 [US4] Register a `Hook.Uninstall` handler in `plugins/google/server/index.ts` for the Google Sheets integration: revoke the token with Google (best effort), and in one transaction set `SheetPublication.revokedAt` on the member's publications and stamp `DataTableBinding.needsOwnerSince` and `DataTableResult.orphanedAt` for their tables (data-model.md section 6; FR-039)
- [X] T080 [US4] Add the sheets branch to `server/utils/dataTables/DataTableAuthorizer.ts` exactly as the `sheets` rows of the state table in data-model.md section 3: effective author from `DataTableBinding.authorId` or else `data_table.authorId`; `needs_owner`, `reconnect`, `awaiting_author` with the previous result kept through `DataTableBinding.requestKey`, and `ok` only with an active publication of that author for the block's exact spreadsheet and normalized range; publications are never created here
- [X] T081 [US4] Add `dataTables.publish` to `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts` per contracts/api.md (`update` on the document, `AuthenticationType.APP`, linked Google account required, publication for `ctx.auth.user` only with no parameter naming another person, event `dataTables.change_author` when the effective author changes), and make `dataTables.preview` for a `sheets` source always read with the caller's own Google account (FR-037, FR-038)
- [X] T082 [US4] Extend `server/utils/dataTables/DataTableAuthorizer.test.ts`, `server/routes/api/dataTables/dataTables.test.ts` and `server/queues/tasks/RefreshDataTableTask.test.ts` for quickstart.md steps 4b to 4g and invariant 6: column, header and interval changes by another editor keep the author; a range or link change by another editor makes no request with the author's token and keeps the previous rows; a block naming a member as author for an unpublished sheet or range, written by any means, reads nothing and reports `needs_owner`; an author from another workspace never resolves; a copy naming the same author, sheet and range in the same workspace loads; `publish` with an API key is refused; a Sheets result is never served for a different author; after disconnect readers keep rows and editors get `reconnect`
- [X] T083 [P] [US4] Create `plugins/google/client/Settings.tsx` and add the `Hook.Settings` entry **Google Sheets** under Integrations in `plugins/google/client/index.tsx`: connect (client-built authorization URL from T076), connection state, and disconnect through `integrations.delete`; offered only when the Google integration is configured (FR-034)
- [X] T084 [US4] Create `app/components/DataTables/SheetsSourceForm.tsx` and register it in `app/components/DataTables/InsertDialog.tsx` and `app/components/DataTables/SettingsDialog.tsx` as **From Google Sheets**: offered only when configured, asks the member to connect Google first, takes a sheet link and a range, and on insert calls `dataTables.publish` and sets `data_table.authorId` to the current user
- [X] T085 [US4] Add the Sheets actions to `app/editor/menus/dataTable.tsx`, `app/components/DataTables/SettingsDialog.tsx` and `shared/editor/components/DataTable.tsx`: **Use my Google account** (publish as the caller and set the block's `authorId`), **Confirm** for the author while `awaiting_author`, **Reconnect Google**, the choice **Use my Google account** or **Ask the author to confirm** when someone other than the author changes the link or range, and the author's name for editors (FR-035 to FR-039)

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 7: User Story 5 - Editor inspects and fixes a broken table (Priority: P2)

**Goal**: An editor sees what was sent, what came back and how it was parsed, with every credential masked, and can copy the request as cURL

**Independent Test**: Break a table's path, open the inspector, diagnose the failure, and confirm that the secret appears nowhere on screen, in responses or in the copied command (quickstart.md scenario 5)

### Implementation for User Story 5

- [X] T086 [US5] Add `dataTables.inspect` to `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts` per contracts/api.md: `update` on the document, a valid binding, the stored `DataTableResult.inspection` and the cURL command generated on the server by `DataTableInspection.toCurl`, 404 without a record, no share variant (FR-050, FR-052, FR-054)
- [X] T087 [US5] Extend `server/routes/api/dataTables/dataTables.test.ts` and `server/queues/tasks/RefreshDataTableTask.test.ts` for quickstart.md steps 5a to 5e: the record of a failed fetch has method, full address, request headers, status, timing, response headers, body excerpt and parse result; for bearer, header, query and basic connections, and for a source that redirects to an address echoing the key, the secret is absent from the `inspect` response, the `preview` response, the cURL command and the persisted `inspection` column (read back from the database); a reader without `update` and a share request are refused
- [X] T088 [P] [US5] Create `app/components/DataTables/Inspector.tsx`: request, hops, response, body excerpt (plain text only) and parse result, with **Copy as cURL** using the server-provided command; accessible headings and a copy confirmation
- [X] T089 [US5] Open the inspector from **Inspect** in `app/editor/menus/dataTable.tsx` (people who can edit only) and from the preview step of `app/components/DataTables/InsertDialog.tsx` and `app/components/DataTables/SettingsDialog.tsx` using the inspection returned by `dataTables.preview`, and add the `inspect` action to `app/stores/DataTablesStore.ts`

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Tables on shared pages and in exports (Priority: P3)

**Goal**: Share visitors see the latest stored result without any source details and without causing requests; HTML, Markdown and PDF exports contain a static table; JSON export keeps the configuration

**Independent Test**: Publish a document with a data table, open the share signed out, and export the document in each format (quickstart.md scenario 6)

### Implementation for User Story 6

- [X] T090 [US6] Add the share variant of `dataTables.load` to `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts`: `auth({ optional: true })`, share and document resolved with `loadPublicShare`, the table required in that document's content, nothing scheduled and `lastViewedAt` untouched, and the reduced share shape added to `server/presenters/dataTable.ts` with the five share statuses of contracts/api.md (FR-044 to FR-046)
- [X] T091 [US6] Extend `server/routes/api/dataTables/dataTables.test.ts` and `server/presenters/dataTable.test.ts`: invariant 3 (a document outside the share's tree answers as `documents.info` does); a table without a stored result answers `not_loaded` and no task is scheduled after repeated visits; the share response holds only the fields listed in contracts/api.md; unchosen columns are absent; a share on a custom domain resolves; the 100 per minute limit applies to visitors
- [X] T092 [US6] Make `app/stores/DataTablesStore.ts` and `app/editor/index.tsx` use the share variant when the document is viewed through a share, and render in `shared/editor/components/DataTable.tsx` without any menu, with "Data not loaded yet" for `not_loaded` and the "Updated … ago" label (FR-045)
- [X] T093 [US6] Add `inlineResults(doc, { teamId, actorId })` to `server/models/helpers/DataTableHelper.ts`: replace each `data_table` node with an ordinary `table` node built from the stored result through the authorizer (chosen columns, header labels, plain-text cells) or with a one-line notice when there is none; it reads stored results only and has no access to the fetcher (R17); cover it in `server/models/helpers/DataTableHelper.test.ts` including a cell containing markup
- [X] T094 [US6] Call `inlineResults` before HTML and Markdown serialization in `server/queues/tasks/ExportDocumentTreeTask.ts` and in the export handler of `server/routes/api/documents/documents.ts`, leave `server/queues/tasks/ExportJSONTask.ts` unchanged, and determine how PDF is produced in this checkout so that it contains the rendered rows (R17 "Verify in implementation"); extend `server/queues/tasks/ExportMarkdownZipTask.test.ts`, `server/queues/tasks/ExportJSONTask.test.ts` and `server/routes/api/documents/documents.test.ts` to assert a static table with the chosen columns, unchanged JSON configuration, and zero requests at the test source
- [X] T095 [P] [US6] Extend `shared/utils/csv.ts` with formula neutralization per contracts/editor-block.md section 5 (cells beginning with `=`, `+`, `-`, `@`, tab or carriage return) and cover it in `shared/utils/csv.test.ts`
- [X] T096 [US6] Add **Download as CSV** to `shared/editor/components/DataTable.tsx`, built in the browser from the rows the reader already holds through T095, shown only when the reader has the document `download` ability (FR-042)
- [X] T097 [US6] Add an import round-trip test to `server/routes/api/dataTables/dataTables.test.ts`: a JSON export imported into the same workspace keeps the configuration and loads under the rules of a new table; imported into a second workspace it resolves to `needs_setup` or `needs_owner` and makes no request with the original connection or author (FR-047, spec edge cases)

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Per-reader rows with reader identity (Priority: P3)

**Goal**: With **Send reader identity** on, each signed-in reader sees only the rows the source returns for them, and nobody else ever does

**Independent Test**: With a test source that echoes the identity headers, open the same document as two members and confirm that each sees only their own rows (quickstart.md scenario 7)

### Implementation for User Story 7

- [X] T098 [US7] Send the reader identity headers of contracts/outbound-requests.md section 1 from `server/utils/dataTables/DataTableFetcher.ts` for connections with `DataConnection.sendReaderIdentity`, attached per hop only inside the base address together with the credentials, and extend `server/utils/dataTables/DataTableFetcher.test.ts` so that a redirect and a next link to a second host deliver neither identity nor credentials (FR-010, FR-022)
- [X] T099 [US7] Scope results per reader: include the reader in the `requestKey` and set `DataTableResult.readerId` in `server/utils/dataTables/DataTableAuthorizer.ts`, return `personal` when there is no signed-in reader, carry the reader id through `server/queues/tasks/RefreshDataTableTask.ts` (scheduled only by that reader's own `load` or `refresh`), update `DataTableResult.lastViewedAt` on the reader's row, and keep `DataTableBinding.requestKey` free of per-reader keys
- [X] T100 [US7] Delete all results of a connection in the same transaction when `DataConnection.sendReaderIdentity` is toggled in `server/routes/api/dataConnections/dataConnections.ts` (data-model.md section 1 "Lifecycle")
- [X] T101 [US7] Make `inlineResults` in `server/models/helpers/DataTableHelper.ts` use the exporting person's own stored result for per-reader connections, and make `dataTables.inspect` and `dataTables.refresh` in `server/routes/api/dataTables/dataTables.ts` act on the caller's own result only (FR-053)
- [X] T102 [US7] Extend `server/routes/api/dataTables/dataTables.test.ts`, `server/queues/tasks/RefreshDataTablesTask.test.ts` and `server/models/helpers/DataTableHelper.test.ts` for quickstart.md scenario 7 and invariant 5: two members receive only their own rows; the share variant answers `personal` with no rows and no request; the cron task never refreshes a per-reader result; an export contains the exporter's rows only; `inspect` returns only the caller's record; toggling the setting removes the stored results
- [X] T103 [US7] Add the **Send reader identity** switch to `app/scenes/Settings/components/DataConnectionForm.tsx` with a description stating that readers' emails are disclosed to the source (FR-011), and show the "personal, sign in required" notice for `personal` in `shared/editor/components/DataTable.tsx`

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 10: User Story 8 - Offboarding and source lifecycle (Priority: P3)

**Goal**: Nothing reads with a suspended or removed member's Google account; their tables are listed for admins to reassign; deleted connections and orphaned results are retained for 30 days and then removed

**Independent Test**: Suspend the author of a Sheets table and confirm that no further reads occur with their account while the table still shows its last result (quickstart.md scenario 8)

### Implementation for User Story 8

- [X] T104 [US8] Create `server/queues/processors/DataTablesUserProcessor.ts` for `users.suspend` and `users.delete`: destroy the member's Google Sheets `Integration` and `IntegrationAuthentication`, revoke the token with Google (best effort), and in one transaction set `SheetPublication.revokedAt`, `DataTableBinding.needsOwnerSince` and `DataTableResult.orphanedAt` for their tables (R14), with `server/queues/processors/DataTablesUserProcessor.test.ts` verifying by reload
- [X] T105 [US8] Add tests to `server/utils/dataTables/DataTableAuthorizer.test.ts` and `server/queues/tasks/RefreshDataTableTask.test.ts` that a suspended or deleted author is refused at read time **before** the processor has run, that background refresh never uses their account, and that connections created by a member who left keep working (FR-055, FR-057)
- [X] T106 [US8] Create `server/queues/tasks/CleanupDataTablesTask.ts` (daily) applying the three deletion rules of data-model.md section 4 "Deleted by `CleanupDataTablesTask`" and the "Purge" rule of section 1, with `server/queues/tasks/CleanupDataTablesTask.test.ts` covering each rule on both sides of its boundary
- [X] T107 [US8] Add `needsOwner`, `takeOver`, `requestOwner`, `ownerRequests`, `acceptOwner` and `declineOwner` to `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts` per contracts/api.md: admin checks, `AuthenticationType.APP` for `takeOver` and `acceptOwner`, publications created for `ctx.auth.user` only, `DataTableBinding.authorId` set on takeover and acceptance without editing the document, `DataTableBinding.requestedOwnerId`, `DataTableBinding.requestedById` and `DataTableBinding.requestedAt` set by `requestOwner` and cleared on accept or decline, `documentId` and `documentTitle` only when the admin can read the document, and the events `dataTables.take_over`, `dataTables.request_owner` and `dataTables.accept_owner`
- [X] T108 [US8] Extend `server/routes/api/dataTables/dataTables.test.ts` for quickstart.md steps 8b to 8d and invariants 6 and 7: takeover loads with the admin's account at once; a requested member's account reads nothing until that member accepts; a member cannot accept a request addressed to someone else; `requestOwner` refuses a suspended user, a guest and a user of another workspace; non-admins are refused binding ids; API keys are refused for `takeOver` and `acceptOwner`; a deleted connection answers `source_removed` with the last rows and causes no request; after 30 days the rows are gone and the placeholder remains
- [X] T109 [P] [US8] Create `app/scenes/Settings/components/DataTablesNeedsOwner.tsx` and show it in `app/scenes/Settings/Data.tsx` for admins as **Needs a new owner**: paginated list with document title or "Private document", former author, spreadsheet id, range and date, multi-select with **Take over with my Google account** and **Ask a member** (FR-056)
- [X] T110 [P] [US8] Show owner requests addressed to the current member in `plugins/google/client/Settings.tsx` with **Accept** and **Decline** (`dataTables.ownerRequests`, `acceptOwner`, `declineOwner`)
- [X] T111 [US8] Render "Source removed" and "Needs a new owner" in `shared/editor/components/DataTable.tsx` with the last result and its age while one exists and a placeholder afterwards, and state the consequences (secret discarded, tables keep the last result for 30 days) in the delete confirmation of `app/scenes/Settings/Data.tsx` (FR-009, FR-055)

**Checkpoint**: Quickstart scenario 8 passes

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Guards and verification that span stories

- [X] T112 [P] Add an Oxlint restriction to `.oxlintrc.json` with two rules (plan.md, Risks): `server/models/DataTableResult.ts` may be imported only by `server/models/index.ts`, `server/utils/dataTables/`, `server/presenters/dataTable.ts`, `server/models/helpers/DataTableHelper.ts`, the three data table tasks, `DataTablesUserProcessor.ts` and the two route groups; and `server/utils/fetch.ts` may not be imported by `server/routes/api/dataTables/`, `server/routes/api/dataConnections/`, the data table tasks or `plugins/google/server/sheets.ts`, which must go through `DataTableFetcher`
- [X] T113 [P] Confirm the two "Verify in implementation" items of R11: the webhooks plugin (`plugins/webhooks/server/`) does not deliver the new event names with a model payload, and error-report extras for fetch failures carry no headers or addresses with a query string; fix and add a test in the affected module where either fails
- [X] T114 [P] Add a test to `server/routes/api/dataConnections/dataConnections.test.ts` that captures log output and created events across create, update, test, preview, fetch and delete and asserts that the secret, the query key and a Google access token never appear (SC-008, FR-060)
- [X] T115 Add a feature-switch test pass to `server/routes/api/dataTables/dataTables.test.ts` and `server/routes/api/dataConnections/dataConnections.test.ts` for quickstart.md scenario 9: with `DATA_TABLES_ENABLED=false`, and for a workspace outside `DATA_TABLES_ALLOWED_TEAM_IDS`, mutating endpoints answer `403 feature_disabled`, `load` answers `disabled`, nothing is scheduled and the test source receives no request
- [X] T116 Check SC-002 on a document with several stored tables: `dataTables.load` uses indexed lookups only (one query per distinct `requestKey`, no content re-parse per table), the read view in `shared/editor/components/DataTable.tsx` stays responsive at 5,000 rows, and no component subscribes to the whole `app/stores/DataTablesStore.ts`
- [X] T117 [P] Review accessibility of `app/components/DataTables/InsertDialog.tsx`, `app/components/DataTables/SettingsDialog.tsx`, `app/components/DataTables/Inspector.tsx`, `app/scenes/Settings/Data.tsx` and `shared/editor/components/DataTable.tsx`: labels, focus order, keyboard access to sort, filter and the table menu, and status notices announced
- [X] T118 Run `yarn format`, `yarn lint` and `yarn tsc`, confirm JSDoc on every exported member added by the feature, and run the test files listed under "Automated checks" in quickstart.md
- [X] T119 Run every scenario of `specs/001-live-data-tables/quickstart.md` (1 to 9) against a local instance with the test source, using the repository's `verify-outline` skill for browser and database evidence, and confirm the "Done when" list

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **US1 (Phase 3)** and **US3 (Phase 5)**: Depend only on Foundational
- **US2 (Phase 4)**: Depends on Foundational. Its tests need one working source kind, so it follows US1 (or US3)
- **US4 (Phase 6)**: Depends on Foundational. Its "previous result is kept" behavior is easier to observe once US2 exists, but its tests do not need US2
- **US5 (Phase 7)**: Depends on Foundational (the inspection record is produced there) and on US1 for the credential masking cases
- **US6 (Phase 8)**: Depends on Foundational and one source kind. The public payload reduction itself (T036, T037) is already in Foundational, because a document can be shared as soon as the block exists
- **US7 (Phase 9)**: Depends on US1 (connections) and US2 (refresh and cron); its export case (T101, T102) depends on US6
- **US8 (Phase 10)**: Depends on US4 (Sheets authorship) and on US1 (connection deletion)
- **Polish (Phase 11)**: Depends on the stories being delivered

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 (P1) ─┬─► US2 (P1) ─┬─► US7 (P3)
                       │             ├─► US5 (P2)  │
                       │             └─────────────┼─► US8 (P3)
                       ├─► US3 (P2)                │
                       ├─► US4 (P2) ───────────────┘
                       └─► US6 (P3) (needs one source kind; T101 in US7 needs US6)
```

### Within Each User Story

- Models before authorizer branches; authorizer and fetcher before routes; routes before client stores; stores before components
- Tasks that extend the same file (`DataTableAuthorizer.ts`, `DataTableFetcher.ts`, `dataTables.ts`, `dataTables.test.ts`, `shared/editor/components/DataTable.tsx`, `InsertDialog.tsx`) are sequential across stories even when the stories are otherwise independent
- Migrations T007 → T008 → T009 → T073 are generated in that order so their timestamps respect the foreign keys

### Parallel Opportunities

- Setup: T002 to T006 together after T001
- Foundational: T010 to T013 after the migrations; T015, T016, T018, T021, T022 alongside; T024 to T027 together; T030, T038 and T041 alongside the server path
- US1: T044, T045, T046 and T053 together; server (T047 to T052) and client (T053 to T058) tracks side by side once the route contract is fixed
- US2: T063 alongside T059 to T062
- US3: T072 alongside T069 to T071
- US4: T075, T076 and T083 together
- US5: T088 alongside T086 and T087
- US6: T095 alongside T090 to T094
- US8: T109 and T110 together after T107
- After Foundational, US1 and US3 can be staffed in parallel, and US4's plugin work (T073 to T079) can start at the same time

---

## Parallel Example: User Story 1

```bash
# After Phase 2, launch the independent server pieces together:
Task: "Create the policy in server/policies/dataConnection.ts and register it in server/policies/index.ts"
Task: "Create server/presenters/dataConnection.ts with the admin and summary shapes and its test"
Task: "Create server/utils/dataTables/DataTableUrl.ts with resolve and isWithinBase and its test"
Task: "Create app/models/DataConnection.ts and app/stores/DataConnectionsStore.ts and register the store"
```

## Parallel Example: Foundational fetch engine

```bash
Task: "Create server/utils/dataTables/DataTableNetworkPolicy.ts and its test"
Task: "Create server/utils/dataTables/DataTableParser.ts and its test"
Task: "Create server/utils/dataTables/DataTableInspection.ts and its test"
Task: "Create server/utils/dataTables/requestKey.ts and its test"
```

## Parallel Example: User Story 4

```bash
Task: "Add IntegrationService.GoogleSheets to shared/types/integrations.ts"
Task: "Create plugins/google/shared/GoogleSheetsUtils.ts and its test"
Task: "Create plugins/google/client/Settings.tsx and the Hook.Settings entry in plugins/google/client/index.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; includes the public payload reduction)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1. In the MVP a table is fetched once when first loaded and again only when its result is missing; scheduled freshness arrives with US2
5. Keep the feature limited with `DATA_TABLES_ALLOWED_TEAM_IDS` until US2 is in

### Incremental Delivery

1. Setup + Foundational → block, fetch engine, authorizer and load path ready
2. US1 → connection tables (MVP)
3. US2 → freshness, background refresh, **Refresh now** (both P1 stories done: design-partner candidate)
4. US3 → quick tables; US4 → Google Sheets; US5 → inspector UI
5. US6 → shared pages and exports; US7 → reader identity; US8 → offboarding and retention
6. Polish → guards, switches, performance and the full quickstart run

### Parallel Team Strategy

1. Everyone on Setup and Foundational (split: models, block, fetch engine, load path, client plumbing)
2. Then: Developer A on US1 then US2; Developer B on US3 then US5; Developer C on the US4 plugin and authorizer work
3. US6, US7 and US8 follow in priority order; shared files listed under "Within Each User Story" are merged in story order

---

## Decisions taken while generating these tasks

Nobody was available to answer questions. These choices were made here and should be reviewed with the open items already listed in [spec.md](./spec.md) (Assumptions) and [research.md](./research.md) (Decisions that need review).

1. **Tests are included** although the spec does not ask for test-first development, for the reasons given at the top. They are written with the code, not before it.
2. **Kind-independent work is in Foundational**, not in US1 as plan.md's build order (Design Summary 6) has it: the block, fetch engine, result and binding storage, the authorizer's common part, `load`, `preview`, the single-fetch task and the client plumbing. This lets US1 and US3 be built and tested independently. The plan's order of delivery is otherwise unchanged.
3. **The `DataConnection` and `DataConnectionCollection` models and migration are in Foundational** because `data_table_bindings` and `data_table_results` have foreign keys to `data_connections`. Everything that uses them (policy, presenters, routes, settings) is in US1.
4. **Connection deletion is implemented in full in US1** (secret discarded, soft delete, results stamped), because FR-001 gives admins delete from the start and a partial delete would leave a secret behind. US8 adds the 30-day cleanup, the placeholder wording and the tests for retention.
5. **CSV download is in US6**, following quickstart.md scenario 6g, although FR-042 applies wherever a table is read.
6. **The local test source lives in `server/test/`**, an existing directory, since the guidelines forbid new test directories.
7. **`.specify/memory/constitution.md` is still the unfilled template**, so no constitution gates were applied; the `AGENTS.md` rules are restated under "Rules that apply to every task".
8. **The operator switch for "Reach internal services" is not sent to the client.** The settings switch is hidden on cloud only (T056); with `DATA_TABLES_ALLOW_INTERNAL=false` on a self-hosted installation the switch is shown but has no effect. Exposing the effective value would need a field that data-model.md section 7 does not define.

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- [Story] labels map tasks to user stories for traceability
- Commit after each task or logical group; stop at any checkpoint to validate the story with its quickstart scenario
- Run single test files (`yarn test path/to/file.test.ts`), not whole suites
- Items marked "Verify in implementation" in research.md are carried by T036 (share page serializers), T094 (PDF) and T113 (webhooks, error-report extras)

## Decisions taken during implementation

- **Google Sheets reader registry**: core code cannot import a plugin, so `server/utils/dataTables/DataTableSheets.ts` holds a registry that the Google plugin fills on startup. Without the plugin, Sheets tables resolve but cannot be read.
- **Linked Google account**: an account counts as linked only while its `Integration` row exists, so disconnecting takes effect at once, before the background job discards the tokens.
- **Export inlining (T093, T094, T101)**: `DataTableHelper.inlineResults(content, tables)` is a pure replacement; the stored rows are gathered by `DataTableLoader.inlineResults(document, actor)` through the authorizer. Keeping the lookup out of the helper avoids an import cycle between the models and the authorizer. Serializers take the result through a new `content` option.
- **PDF (T094)**: this edition does not produce PDF (`documents.export` answers "PDF export is not available in the community edition"). PDF is rendered from the HTML path, which carries the inlined rows.
- **Scheduled refresh de-duplication**: a load marks a scheduled refresh in Redis for 30 seconds per request key, so several readers opening one document schedule one fetch.
- **Five-minute cron (T064)**: a `5min` task interval was added. An external cron that only calls the hourly period still runs the five-minute tasks on that hourly call.
- **Preview failures**: `dataTables.preview` answers 200 with an `error` in the body for source failures, so the dialog can show the masked inspection.
- **Feature off on load**: `dataTables.load` answers 200 with status `disabled` per table (contracts/api.md); the other endpoints answer 403 `feature_disabled`.
- **Cloud preference**: on a cloud installation `dataTablesInternalAccess` is refused only when the request changes its value.
- **Webhooks (T113)**: `dataConnections.*` and `dataTables.*` events are explicitly never delivered. Fetch logging carries origins only; no error report carries headers or query strings.
- **Import restriction (T112)**: `plugins/google/server/sheets.ts` keeps one annotated exception for Google's OAuth token and revocation endpoints; sheet values go through `DataTableFetcher`.
- **Public share block**: a share receives `data_table` nodes with their id only, so the block loads by id alone in the share context.

## Verification notes

- T118: `tsc`, `oxlint --type-aware` and `oxfmt` are clean for every changed file; the 39 new or changed test files pass.
- T119: run in a production build with a headless browser for link and connection tables: Settings → Data (create, test), insert with preview, stored result, reload, refresh now, inspector with the secret masked, and a signed-out public share showing stored rows with no source details in any payload and no new fetch. Not run in a browser: Google Sheets scenarios (no Google credentials in the test environment), per-reader connections, ownership hand-over and exports; these are covered by server tests only.
- T117: accessibility was applied while the components were written (labels, fieldsets, live regions, headings); no separate audit with assistive technology was run.
- Known residual: the Markdown `text` column of a document still contains the block's configuration line, so search within a public share can match words of a link address. Snippets are built from plain text and do not show it.
