---

description: "Task list for implementing Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md, contracts/editor-node.md, quickstart.md

**Tests**: Included. The plan's gate table carries "tests collocated; isolated server tests when mocking" into task definitions, quickstart.md names the test files that must pass, and research R13 asks for a specific test. Tests are collocated `.test.ts` files (no new test directories); a server test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`. Run one file at a time with `yarn test path/to/file.test.ts`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Monorepo, paths relative to the repository root: `plugins/datatables/` (new plugin: `server/`, `client/`, `shared/`), `server/` (models, policies, migrations, touched core files), `shared/` (editor node, shared types), `app/` (client models, stores, editor components).
- Migrations are generated with `yarn sequelize migration:create --name=<name>`, which creates `server/migrations/<timestamp>-<name>.js`; the name is given in each task.
- Field constraints are cited, not repeated: a citation such as data-model.md `DataConnection.baseUrl` means "implement the type, limits and notes that data-model.md gives for that field". `data_table.<attr>` refers to the node attributes in data-model.md section 3; `TeamPreference.*` to section 8; `IntegrationService.GoogleSheets` and `LinkedAccountIntegrationSettings.google` to section 7.
- Decision references `R1` to `R16` point to research.md; `FR-…` and `SC-…` to spec.md.

## Decisions made while generating tasks

Nobody was available for questions, so these were decided here and are recorded for review.

- **Tests are generated** (see Tests above), written before the implementation of each story and expected to fail first.
- **Migrations are split by story** (connections in US1, table index and results in US2, Sheets approvals in US5) instead of one foundational migration, so that each story is a deployable increment. The plan's phasing lists "migrations and models" under Foundations; the content is unchanged.
- **The outbound fetch layer is foundational**, because US1 (connection test), US2, US4 and US5 all send requests through it and its network, credential and masking rules must not exist in a half-built state.
- **Reach internal services** (`dataSettings.*`, FR-036, FR-037) has no user story of its own; it is placed in US1 because it is an admin control on Settings → Data and decides whether an admin's connection to an internal address can be tested and used.
- **Three small files are added beyond the plan's tree**, each inside the planned directories: `plugins/datatables/server/helpers/DataTablesFeature.ts` (the single on/off check), `plugins/datatables/server/api/limiter.ts` (the shared 20 per minute limiter of R16) and `server/emails/templates/DataTableTakeoverRequestEmail.tsx` (R10, "ask another member").
- **Reader-identity header construction is built once in the foundational credentials module**; US7 wires the reader through loading, storage and placeholders.

## Decisions made while implementing

Nobody was available for questions, so these were decided during implementation and are recorded for review.

- **T125 is left open.** The manual scenarios need a running instance and a browser. The repository's verification harness could not start in the implementation environment (no `rsync`, no Playwright or Chromium, no Redis image), so the client was checked by type-checking, linting, its unit tests and a production build (`yarn vite:build`, `node build.js`) only. Scenarios 1 to 9 still have to be walked through by a person.
- **Shared types and validators live in `shared/`** (`shared/types/dataTables.ts`, `shared/editor/lib/dataTable.ts`) and are re-exported from `plugins/datatables/shared/`, because `app/` and `shared/` cannot import from plugins.
- **Exports use a transform registry.** Core server code does not import plugins, so `DocumentHelper.registerExportTransform` and `DocumentHelper.toExportContent` were added and the plugin registers `DataTableExportHelper.transform`. Exports show the stored rows only for a result in the `ok` state and a placeholder paragraph for every other state. PDF export does not exist in this build.
- **Markdown and static HTML** write the placeholder "Live data table" and no configuration. JSON export keeps the node with its configuration (T102).
- **Base addresses with a query string are rejected** when a connection is saved.
- **String columns are used instead of PostgreSQL enums**, and `createdById` is nullable with `SET NULL`.
- **Updating a connection keeps its links to collections the admin cannot read.**
- **The feature has its own limiter** (20 per minute per user, `Redis.ephemeralClient`), independent of `RATE_LIMITER_ENABLED`.
- **A failing source in `dataTables.preview` returns 200 with an `errorCode`**; an unavailable connection returns 403, an invalid path or a missing Google account 400.
- **An empty column selection delivers no columns.**
- **The inspector records the request of the first page**, unless a later page fails, in which case it records that one.
- **Share visits neither update `lastViewedAt` nor queue refreshes.**
- **Result retention:** a result with `purgeAt` is removed at that time only; any other result is removed 7 days after its last attempt when no table that uses it was viewed.
- **The Google account's email address is not stored**, because the single Sheets scope does not provide it.
- **`googleSheets.callback` accepts app sessions only** (`AuthenticationType.APP`), so an API key cannot link a Google account.
- **A table that was taken over is no longer listed as needing an owner**, also when the newer approval later ended for a reason other than suspension or removal.
- **Tasks and processors use default exports**, as the plugin hooks of this repository do; other new classes and components use named exports.
- **T045 needed no code change**: `ProsemirrorHelper.assignMissingIds` already covers `data_table`; a test was added.
- **`server/presenters/env.ts` is unchanged**; the client reads availability from the plugin's own endpoints.
- **API schema modules carry no JSDoc per schema**, like the existing `schema.ts` files.
- **`SourceFetcher.test.ts` and `DataTableLoader.test.ts` reset or re-point module mocks**, because the test setup loads every plugin before a test file can register its own mocks.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, plugin skeleton and feature switches

- [X] T001 Add `papaparse` and `@types/papaparse` with yarn (`yarn add papaparse`, `yarn add -D @types/papaparse`), updating `package.json` and `yarn.lock` (R5)
- [X] T002 Create the plugin skeleton following `plugins/webhooks/`: `plugins/datatables/plugin.json`, an empty `plugins/datatables/server/index.ts` that will register API, task and processor hooks, and an empty `plugins/datatables/client/index.tsx` with `plugins/datatables/client/Icon.tsx`
- [X] T003 [P] Add the instance switch `DATA_TABLES_ENABLED` (boolean, default true) in `plugins/datatables/server/env.ts`, expose it to the client through `server/presenters/env.ts` and the public env type in `shared/types`, and document it in `.env.sample` (R15, FR-049)
- [X] T004 [P] Add `TeamPreference.DataTables` and `TeamPreference.DataTablesInternalServices` to `shared/types/team.ts` with their defaults in `shared/constants.ts` per data-model.md `TeamPreference.DataTables` and `TeamPreference.DataTablesInternalServices`; confirm `server/routes/api/teams/schema.ts` does not accept either key and add a case to `server/routes/api/teams/teams.test.ts` proving `teams.update` cannot set them (R15)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared types, the feature gate, audit event names and the single outbound fetch layer that every source type uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Define shared types in `plugins/datatables/shared/types.ts`: source types, `dataTables.load` states, the fixed error codes, sign-in types, the `data_table` attribute interface and the inspector record interface, matching contracts/api.md and data-model.md `data_table.source`, `DataConnection.authType`, `DataTableResult.status` and `DataTableResult.errorCode`
- [X] T006 [P] Implement interval clamping in `plugins/datatables/shared/intervals.ts` with `plugins/datatables/shared/intervals.test.ts`, per data-model.md `data_table.interval` and `DataTable.intervalSeconds` (FR-016: nearest allowed choice, never below 5 minutes, non-numeric input falls back to the default)
- [X] T007 [P] Implement `plugins/datatables/server/helpers/DataTablesFeature.ts` with one exported check that is true only when `DATA_TABLES_ENABLED` is on and the workspace has data-model.md `TeamPreference.DataTables`, a second that returns whether internal services may be reached (always false when `env.isCloudHosted`, otherwise data-model.md `TeamPreference.DataTablesInternalServices`), and a Koa middleware that answers `404 not_found` when the feature is off (contracts/api.md "Applies to every endpoint")
- [X] T008 [P] Add the event names `dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataSettings.update` and `dataTables.author_change` with their typed payloads to the event union in `server/types.ts` and to the audit list in `shared/utils/EventHelper.ts` (R16, FR-051); payloads must have no field that can carry a secret
- [X] T009 Extend `server/utils/fetch.ts` to pass a new `denyIPAddressList` option through to the request filtering agent and to accept a `logUrl` override so that only the origin is logged and no headers or init object reach the log, with cases in `server/utils/fetch.test.ts`; behaviour for existing callers must be unchanged (R3, R11, FR-038, FR-052)
- [X] T010 [P] Implement `plugins/datatables/server/fetch/networkPolicy.ts` with `networkPolicy.test.ts`: return the wrapper options for a hop from (hop URL, connection origin or none, internal-services flag) exactly as the R3 table, including the deny list of loopback, link-local, metadata and the server's own interface addresses, and public-only with an empty allow list for quick links and every hop to another host (FR-035, FR-037)
- [X] T011 [P] Implement `plugins/datatables/server/fetch/resolveConnectionUrl.ts` with `resolveConnectionUrl.test.ts`: resolve data-model.md `data_table.path` beneath data-model.md `DataConnection.baseUrl`, refuse inputs and results that R4 lists (scheme, `//`, backslash, control characters, user-info, other origin, above the base path including encoded dot segments), and for `query` sign-in remove any path parameter named data-model.md `DataConnection.authParamName` (FR-012)
- [X] T012 [P] Implement `plugins/datatables/server/fetch/credentials.ts` with `credentials.test.ts`: build the sign-in header or query parameter from data-model.md `DataConnection.authType`, `DataConnection.authParamName`, `DataConnection.username` and `DataConnection.secret`, add `X-Outline-User-Email` and `X-Outline-User-Id` when data-model.md `DataConnection.sendReaderIdentity` is set and a reader is given, and attach any of them only to hops that satisfy the same-host rule of R4 (never after a downgrade, to another host or to another port) (FR-015, FR-033)
- [X] T013 [P] Implement `plugins/datatables/server/fetch/parsers.ts` with `parsers.test.ts`: content-type detection, JSON row extraction at data-model.md `data_table.rowsPath` (own properties only, `__proto__`, `constructor` and `prototype` refused), candidate list discovery for the preview, CSV parsing with `papaparse` using the first row as headers, cells converted to strings and cut as in R5, output bounded per data-model.md `DataTableResult.columns` and `DataTableResult.rows`, and next-page discovery from the `Link` header or a top-level `next` string (FR-011, FR-014, FR-020)
- [X] T014 [P] Implement `plugins/datatables/server/fetch/masking.ts` with `masking.test.ts`: build the inspector record with credentials already replaced by the named placeholders of R11, `Set-Cookie` values removed, every literal occurrence of the secret and its Basic encoding scrubbed from response headers and the body sample, the body sample bounded per data-model.md `DataTableResult.inspector`, and a `curl` string that contains only placeholders; cover every sign-in type and a source that echoes request headers in its body (FR-045)
- [X] T015 Implement `plugins/datatables/server/fetch/SourceFetcher.ts` on `server/utils/fetch.ts` with `redirect: "manual"`: `GET` only, per-hop policy from T010 and credentials from T012, redirect following with loop detection, pagination, one byte budget across pages counted while streaming, the page, row, time and deadline limits of R5, `Content-Length` refusal, a result of rows, columns, `truncated`, error code, timing, size and the masked inspector record from T014, and one structured log line per fetch with the fields of FR-052 and no credentials, query-string keys or row contents (FR-013 to FR-015, FR-035, FR-052)
- [X] T016 Write `plugins/datatables/server/fetch/SourceFetcher.test.ts` (`// @vitest-isolate true`, mocking the fetch wrapper): credentials and identity dropped on a cross-host redirect and next link, private target refused at first request, redirect and pagination hop, more than 5 redirects and a loop, 15 second timeout, stop at 10 MB across pages, 20 pages and 5,000 rows with `truncated`, oversized `Content-Length`, non-tabular content, missing list at the rows path, and nothing but placeholders in the inspector record

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Admin connects a data source once (Priority: P1) 🎯 MVP

**Goal**: A workspace admin creates, tests, edits and deletes connections in Settings → Data; members see a list without secrets; the secret is never shown again after saving.

**Independent Test**: An admin creates, tests, edits and deletes a connection; a non-admin member sees the connection in the list but cannot open, edit or delete it, and the secret is never displayed to anyone after it has been saved (quickstart.md scenario 1, and scenario 4 steps 3 and 4 for **Reach internal services**).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T017 [P] [US1] Write `plugins/datatables/server/api/dataConnections.test.ts` covering contracts/api.md `dataConnections.list`, `info`, `create`, `update`, `delete` and `test`: admin-only writes, member list without `baseUrl` or secret and with only readable `collectionIds`, guest refused, no response or event containing the secret, host change without a new secret rejected, collections of another workspace rejected, `insecure_transport` warning, secret null after delete (reload the row), audit events with actor and `{ name }` only, test endpoint returns status without body and uses the stored secret only when the host is unchanged, `404` when the feature is off
- [X] T018 [P] [US1] Write `plugins/datatables/server/api/dataSettings.test.ts` covering contracts/api.md `dataSettings.info` and `dataSettings.update`: admin and `AuthenticationType.APP` only, rejected when `env.isCloudHosted`, audit event with old and new value, and `dataConnections.test` against a private base address failing with `blocked_address` while the switch is off and metadata addresses failing while it is on
- [X] T019 [P] [US1] Write `server/models/DataConnection.test.ts`: validation rules of data-model.md section 1, data-model.md `DataConnection.requestVersion` increments on each listed change and not on a rename, and the secret is stored encrypted and absent from `toJSON`

### Implementation for User Story 1

- [X] T020 [US1] Generate and write the migration `create-data-connections` in `server/migrations/` creating `data_connections` and `data_connection_collections` with the columns, foreign keys, cascades and indexes of data-model.md sections 1 and 2 (`DataConnection.teamId`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, `DataConnection.requestVersion`, `DataConnection.createdById`, `DataConnection.deletedAt`, `DataConnectionCollection.connectionId`, `DataConnectionCollection.collectionId`)
- [X] T021 [P] [US1] Create the paranoid model `server/models/DataConnection.ts` with the fields and validation of data-model.md `DataConnection.teamId`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName`, `DataConnection.username`, `DataConnection.secret` (`@Encrypted`, excluded from serialisation and event data), `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, `DataConnection.requestVersion`, `DataConnection.createdById` and `DataConnection.deletedAt`, `eventNamespace` `dataConnections`, a hook that increments the request version on the changes listed there, and an `isAvailableIn(document)` method implementing the rule of data-model.md section 2
- [X] T022 [P] [US1] Create `server/models/DataConnectionCollection.ts` per data-model.md `DataConnectionCollection.connectionId` and `DataConnectionCollection.collectionId` (same-workspace check on the collection)
- [X] T023 [US1] Export both models from `server/models/index.ts` and add the associations (connection to collections, creator, team)
- [X] T024 [P] [US1] Create `server/policies/dataConnection.ts` (list for members, read details, create, update, delete and test for workspace admins, same workspace only) and register it in `server/policies/index.ts` (FR-004, FR-006, FR-050)
- [X] T025 [P] [US1] Create `plugins/datatables/server/presenters/dataConnection.ts` with the list form and the admin form of contracts/api.md (`hasSecret` instead of the secret, `collectionIds` filtered to collections the viewer can read)
- [X] T026 [P] [US1] Add zod schemas for the connection and settings endpoints to `plugins/datatables/server/api/schema.ts`, validating bodies against data-model.md `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authParamName` and `DataConnection.username` plus the cross-field rules under "Validation" in data-model.md section 1
- [X] T027 [US1] Implement `dataConnections.list`, `dataConnections.info`, `dataConnections.create`, `dataConnections.update` and `dataConnections.delete` in `plugins/datatables/server/api/dataConnections.ts`: feature middleware, `auth()`, `validate()`, `authorize()`, transactions with `createWithCtx`/`updateWithCtx`/`destroyWithCtx`, collection links replaced as a set, the host-change rule of FR-003, the `insecure_transport` warning, and delete as a soft delete under a `LOCK.NO_KEY_UPDATE` row lock that sets the secret to null in the same transaction (R11, FR-001 to FR-004)
- [X] T028 [US1] Implement `dataConnections.test` in `plugins/datatables/server/api/dataConnections.ts` with `RateLimiterStrategy.TwentyFivePerMinute`: one `GET` to the base address through `SourceFetcher` under the connection-host policy, accepting `{ id }` with unsaved changes or the full create body, returning `ok`, `status`, `durationMs` and `errorCode` only (FR-005)
- [X] T029 [P] [US1] Implement `dataSettings.info` and `dataSettings.update` in `plugins/datatables/server/api/dataSettings.ts`: admin, `AuthenticationType.APP` for the update, refuse on cloud, write data-model.md `TeamPreference.DataTablesInternalServices` by replacing the preferences value, and record `dataSettings.update` with the old and new value (FR-036, FR-051)
- [X] T030 [US1] Register the connection and settings routers as a `Hook.API` in `plugins/datatables/server/index.ts`
- [X] T031 [P] [US1] Create the client model `app/models/DataConnection.ts` and the store `app/stores/DataConnectionsStore.ts` (including a `test` action), and add the store to `app/stores/RootStore.ts`
- [X] T032 [P] [US1] Build `plugins/datatables/client/components/ConnectionForm.tsx`: name, base address, sign-in method with its conditional fields, a secret field that is empty and replace-only for a saved connection, re-entry required when the host changes, the unencrypted `http` warning, **Send reader identity**, **Available in** (all collections or a selection), and a **Test** button that shows the response status
- [X] T033 [P] [US1] Build `plugins/datatables/client/components/ConnectionList.tsx` and `plugins/datatables/client/components/ConnectionDeleteDialog.tsx`: name, type, creator and availability for every member; open, edit and delete only for admins
- [X] T034 [P] [US1] Build `plugins/datatables/client/components/InternalServicesSwitch.tsx`: shown to admins only when `internalServicesAvailable` is true, with a confirmation that explains the consequence before switching on
- [X] T035 [US1] Build `plugins/datatables/client/Settings.tsx` (Settings → Data) from the components above and register it as a `Hook.Settings` in `plugins/datatables/client/index.tsx`, visible to members only when both feature switches are on

**Checkpoint**: Connections can be managed and tested end to end; nothing uses them in documents yet

---

## Phase 4: User Story 2 - Editor adds a table from a connection and readers see it (Priority: P1)

**Goal**: An editor inserts a `data_table` block from a connection through `/data` with a live preview and column selection; everyone who can read the document sees the rows, can sort and filter locally, and can download CSV when allowed.

**Independent Test**: With one connection configured, an editor inserts a table and a viewer-role user opens the document and sees the same rows, sorted on demand, without any source credentials (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T036 [P] [US2] Write `shared/editor/nodes/DataTable.test.ts`: attribute defaults and validation on parse, `toDOM` and `toMarkdown` contain no configuration, `parseDOM` falls back to defaults on invalid `data-config`, the repair spec assigns a missing id and re-ids the second block of a duplicate pair only for local changes
- [X] T037 [P] [US2] Write `plugins/datatables/server/helpers/DataTableResolver.test.ts`: block found by id in the persisted document only, attributes treated as untrusted, connection of another workspace or unknown id resolves to `source_removed`, connection not available in the document's collection or document without a collection resolves to `unavailable` with no access key, path escaping the base address refused, access key changes with the request version
- [X] T038 [P] [US2] Write `plugins/datatables/server/api/dataTables.test.ts` for `dataTables.load` and `dataTables.preview` (mock `SourceFetcher`, `// @vitest-isolate true`): `read` required to load and `update` to preview, slug `documentId` accepted and canonical id persisted in `data_tables`, unknown `tableIds` return `pending`, only selected columns with editor labels for every caller, `editor` block only with `update`, preview capped at 50 rows and stored for nobody, preview of an unavailable connection `403`, moved document returns `unavailable` without previously stored rows, more than 5,000 rows truncated with the flag, every state `disabled` when the feature is off; plus `dataConnections.available` for an editor and a guest editor
- [X] T039 [P] [US2] Add cases to `server/models/helpers/DocumentHelper.test.ts` and `server/models/helpers/ProseMirrorHelper.test.ts`: a document with an untouched `data_table` node survives `applyMarkdownToDocument`, and `assignMissingIds` gives a `data_table` without an id a new one (R13)

### Implementation for User Story 2

- [X] T040 [US2] Generate and write the migration `create-data-tables-and-results` in `server/migrations/` creating `data_tables` and `data_table_results` with the columns, foreign keys, cascades and indexes of data-model.md sections 4 and 6 (`DataTable.teamId`, `DataTable.documentId`, `DataTable.tableId`, `DataTable.sourceType`, `DataTable.connectionId`, `DataTable.accessKey`, `DataTable.intervalSeconds`, `DataTable.lastViewedAt`, `DataTableResult.teamId`, `DataTableResult.accessKey`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.approvalUserId`, `DataTableResult.readerId`, `DataTableResult.status`, `DataTableResult.errorCode`, `DataTableResult.attemptedAt`, `DataTableResult.fetchedAt`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.inspector`, `DataTableResult.durationMs`, `DataTableResult.byteSize`, `DataTableResult.rowCount`, `DataTableResult.purgeAt`)
- [X] T041 [P] [US2] Create `server/models/DataTable.ts` per data-model.md `DataTable.teamId`, `DataTable.documentId`, `DataTable.tableId`, `DataTable.sourceType`, `DataTable.connectionId`, `DataTable.accessKey`, `DataTable.intervalSeconds` and `DataTable.lastViewedAt`, with a class comment that the table is a derived index and is never used to authorise
- [X] T042 [P] [US2] Create `server/models/DataTableResult.ts` per data-model.md `DataTableResult.teamId`, `DataTableResult.accessKey`, `DataTableResult.sourceType`, `DataTableResult.connectionId`, `DataTableResult.approvalUserId`, `DataTableResult.readerId`, `DataTableResult.status`, `DataTableResult.errorCode`, `DataTableResult.attemptedAt`, `DataTableResult.fetchedAt`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.truncated`, `DataTableResult.inspector`, `DataTableResult.durationMs`, `DataTableResult.byteSize`, `DataTableResult.rowCount` and `DataTableResult.purgeAt`; JSON attributes are replaced, never mutated in place
- [X] T043 [US2] Export `DataTable` and `DataTableResult` from `server/models/index.ts` with their associations
- [X] T044 [US2] Create the node `shared/editor/nodes/DataTable.tsx` per contracts/editor-node.md: block atom with the attributes of data-model.md `data_table.id`, `data_table.source`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.authorId`, `data_table.rowsPath`, `data_table.columns` and `data_table.interval`, an exported attribute validator shared with the server, `toDOM` writing only `div.data-table` with `data-id` and neutral text, `parseDOM` validating `data-config`, `toMarkdown` writing one neutral line, a `RepairPlugin` spec for missing and duplicate ids, and no component in static HTML; register it in `richExtensions` in `shared/editor/nodes/index.ts`
- [X] T045 [US2] Make `ProsemirrorHelper.assignMissingIds` in `server/models/helpers/ProsemirrorHelper.tsx` cover `data_table` nodes (data-model.md `data_table.id`)
- [X] T046 [US2] Implement `plugins/datatables/server/helpers/DataTableResolver.ts`: load the block by id from the persisted `Document.content`, validate every attribute as untrusted input with the shared validator, clamp the interval, and for `connection` blocks look up the connection in the document's workspace (including soft-deleted rows), apply the availability rule of data-model.md section 2, resolve the address with `resolveConnectionUrl`, and return either a refusal state (`pending`, `unavailable`, `source_removed`) or the allowed access with its access key computed as in R6 and stored per data-model.md `DataTable.accessKey` and `DataTableResult.accessKey` (R2, FR-006, FR-007, FR-012)
- [X] T047 [US2] Implement `plugins/datatables/server/helpers/DataTableLoader.ts` for signed-in readers: upsert the `data_tables` row (data-model.md `DataTable.lastViewedAt` at most hourly), serve the stored result for the access key, fetch inline through `SourceFetcher` when there is none and store the outcome (last good rows kept on failure, data-model.md `DataTableResult.attemptedAt` and `DataTableResult.fetchedAt`), and never return stored rows for `unavailable` blocks (R6, FR-007, FR-027)
- [X] T048 [P] [US2] Create `plugins/datatables/server/presenters/dataTableResult.ts`: the `dataTables.load` item of contracts/api.md, projecting rows to the block's selected columns with the editor's labels for every caller and adding the `editor` object (error code and message from the fixed set, available columns, reason) only when told the caller may update the document (FR-019)
- [X] T049 [US2] Add zod schemas for `dataTables.load`, `dataTables.preview` and `dataConnections.available` to `plugins/datatables/server/api/schema.ts`; the preview `config` is validated against data-model.md `data_table.source`, `data_table.connectionId`, `data_table.path`, `data_table.rowsPath` and `data_table.columns`
- [X] T050 [US2] Implement `dataTables.load` (signed-in path) and `dataTables.preview` in `plugins/datatables/server/api/dataTables.ts`: document loaded by id or slug and its canonical id used afterwards, `read` for load and `update` for preview checked on every call, all `tableIds` resolved in one pass, `disabled` state when the feature is off, preview through the resolver's availability check with the previewer's access, 50 rows, candidate lists, the masked inspector record in the response and nothing stored for other users (FR-011, FR-043, FR-050)
- [X] T051 [US2] Implement `dataConnections.available` in `plugins/datatables/server/api/dataConnections.ts` (requires `update` on the document, includes guests who can edit, returns only the picker fields) and register the tables router in `plugins/datatables/server/index.ts`
- [X] T052 [P] [US2] Create `app/stores/DataTablesStore.ts` and add it to `app/stores/RootStore.ts`: one batched `dataTables.load` per document deduplicated with `KeyedCoalescedFetch`, results in an `observable.map` keyed by document and table id, retry with backoff for `pending`, and a `preview` action
- [X] T053 [US2] Build the node view in `app/editor/components/DataTable/DataTableView.tsx` and `app/editor/components/DataTable/DataTableStates.tsx` and wire it to the node: one rendering per state of contracts/editor-node.md "Rendering states", "Updated … ago", the truncation notice, editor-only notices, and every label and cell rendered as a React text node (FR-020)
- [X] T054 [P] [US2] Build `app/editor/components/DataTable/DataTableMenu.tsx` with local sort and filter held in component state, and **Download as CSV** generated in the browser from the delivered rows with `CSVHelper.sanitizeValue` from `shared/utils/csv.ts`, offered only when the `download` policy allows (FR-018)
- [X] T055 [US2] Build the insert and settings dialog in `app/editor/components/DataTable/DataTableDialog.tsx` with the **From a connection** flow: picker fed by `dataConnections.available`, path input with the advice not to place secrets in paths, preview of 50 rows, list selection for JSON, column selection and header labels, refusal explanations, and insertion of the node with a new id
- [X] T056 [US2] Add the **Data table** item to `app/editor/menus/block.tsx` (name `data_table`, keywords `data live api csv json sheet`), hidden when the feature is off or the reader cannot edit
- [X] T057 [US2] Add clipboard handling for the node in `app/editor/extensions/` (a new `DataTableClipboard.ts` registered in `app/editor/extensions/index.ts`): the in-editor clipboard serializer adds `data-config`, and a pasted block gets a new id when its id already exists in the document (FR-010)

**Checkpoint**: A table from a connection can be inserted and read; it is fetched once and then served from the stored result until US3 adds expiry

---

## Phase 5: User Story 3 - Tables stay fresh without hammering the source (Priority: P1)

**Goal**: Stored results expire on the table's interval, are refreshed in the background, can be refreshed on demand by editors, and an identical request reaches the source at most once per interval.

**Independent Test**: Place the same table on several documents, open them repeatedly within the interval and observe a single request at the source; wait past the interval and observe exactly one more (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T058 [P] [US3] Write `plugins/datatables/server/helpers/DataTableLoader.test.ts`: fresh result served without a fetch, expiry measured from the last attempt so failures count, shortest interval among tables sharing an access key applies, simultaneous loads of an expired result produce one fetch under the lock, stale rows served with `refreshing: true` and one job queued, manual-only tables never expire, an interval of 60 in the document is treated as 300
- [X] T059 [P] [US3] Write `plugins/datatables/server/tasks/RefreshDataTableTask.test.ts` and `plugins/datatables/server/processors/DataTablesProcessor.test.ts`: the task re-derives the configuration from the document, stops the chain for archived or deleted documents, removed blocks, tables not viewed for 7 days and manual-only tables, and uses a deterministic job id; the processor reconciles the index on update, publish, move, archive, delete, restore and permanent delete
- [X] T060 [US3] Add `dataTables.refresh` cases to `plugins/datatables/server/api/dataTables.test.ts`: `update` required, fetch regardless of freshness, the 21st preview or refresh within a minute by one person returns `429` while another person is unaffected

### Implementation for User Story 3

- [X] T061 [US3] Add freshness to `plugins/datatables/server/helpers/DataTableLoader.ts`: effective interval as the shortest data-model.md `DataTable.intervalSeconds` among current rows with the same access key, fresh while data-model.md `DataTableResult.attemptedAt` plus that interval is in the future, fetches under `MutexLock` on `Redis.ephemeralClient` keyed by access key with a re-read after acquiring, and for expired results serve the stale rows with `refreshing: true` and queue a refresh (R6, FR-027, FR-028, FR-031)
- [X] T062 [P] [US3] Implement `plugins/datatables/server/tasks/RefreshDataTableTask.ts`: re-resolve from the persisted document, fetch under the lock, then schedule the next run with a delay of the effective interval and a deterministic job id per access key and due time, only while a current, non-archived document still contains the table, it was viewed in the last 7 days and it is not manual-only; schedule with `scheduleOptional`, from `afterCommit` where a transaction is involved (R8, FR-030)
- [X] T063 [P] [US3] Implement `plugins/datatables/server/tasks/CleanupDataTableResultsTask.ts` as an hourly `CronTask`: re-seed missing refresh chains and remove results whose access key no `data_tables` row has viewed for 7 days, with `CleanupDataTableResultsTask.test.ts` (R8)
- [X] T064 [P] [US3] Implement `plugins/datatables/server/processors/DataTablesProcessor.ts` following `server/queues/processors/BacklinksProcessor.ts`: reconcile `data_tables` rows with the blocks in the document on update, publish, move, archive, delete, restore and permanent delete, recomputing data-model.md `DataTable.accessKey`, `DataTable.sourceType`, `DataTable.connectionId` and `DataTable.intervalSeconds` through the resolver (R7)
- [X] T065 [P] [US3] Implement the shared limiter in `plugins/datatables/server/api/limiter.ts`: 20 per minute per user on the existing rate limiter store with one fixed key for preview and refresh (R16, FR-032)
- [X] T066 [US3] Implement `dataTables.refresh` in `plugins/datatables/server/api/dataTables.ts` (requires `update`, fetches under the lock regardless of freshness, returns the load item, restarts the refresh chain) and apply the limiter from T065 to it and to `dataTables.preview` (FR-017)
- [X] T067 [US3] Register both tasks and the processor in `plugins/datatables/server/index.ts`
- [X] T068 [US3] Update `app/stores/DataTablesStore.ts` with a `refresh` action and a backoff re-load while an item has `refreshing: true`
- [X] T069 [US3] Add **Refresh now** for editors to `app/editor/components/DataTable/DataTableMenu.tsx`, the refresh interval choice (default per data-model.md `data_table.interval`) to `app/editor/components/DataTable/DataTableDialog.tsx`, and the editor-visible error with the last good rows and their age to `app/editor/components/DataTable/DataTableStates.tsx`

**Checkpoint**: User Stories 1 to 3 together are the usable core of the feature

---

## Phase 6: User Story 4 - Quick table from a link (Priority: P2)

**Goal**: An editor inserts a table from a link to a public CSV or JSON file without a connection; private and internal targets are always refused.

**Independent Test**: Paste a link to a public CSV file and get a table that readers can see and that refreshes on its interval (quickstart.md scenario 4, steps 1, 2 and 5).

### Tests for User Story 4 ⚠️

- [X] T070 [US4] Add link cases to `plugins/datatables/server/helpers/DataTableResolver.test.ts` and `plugins/datatables/server/api/dataTables.test.ts`: link results are shared within a workspace and never across workspaces, a non-`http(s)` or over-long link is refused, the public-only policy is used even when **Reach internal services** is on, a refused private target yields `blocked_address` with no response content in the preview or its inspector record, and non-tabular or oversized content gives a clear error

### Implementation for User Story 4

- [X] T071 [US4] Add the `link` source to `plugins/datatables/server/helpers/DataTableResolver.ts`: validate data-model.md `data_table.url`, send no credentials or identity, always use the quick-link network policy, and compute the access key from workspace, source type, address and rows path (R3, R6, FR-029, FR-037)
- [X] T072 [US4] Accept `link` configurations in the `dataTables.preview` schema in `plugins/datatables/server/api/schema.ts` (data-model.md `data_table.url`) and handle them in `plugins/datatables/server/api/dataTables.ts`
- [X] T073 [US4] Add the **From a link** flow to `app/editor/components/DataTable/DataTableDialog.tsx`: link input with the advice not to paste links that contain secrets, preview, clear errors for refused addresses, non-tabular content and the size limit, and no automatic insertion on error

**Checkpoint**: Link tables work independently of connections

---

## Phase 7: User Story 5 - Table from a Google Sheet (Priority: P2)

**Goal**: A member connects their own Google account read-only and inserts a table for a sheet and range; it is read only under that member's personal approval for that document, table, sheet and range.

**Independent Test**: A member with access to a restricted sheet inserts a Sheets table; a colleague without access to the sheet sees the rows in the document; the colleague cannot use the author's Google account to read any other sheet or range (quickstart.md scenario 6).

### Tests for User Story 5 ⚠️

- [X] T074 [P] [US5] Write `plugins/datatables/server/api/googleSheets.test.ts` (mock Google endpoints, `// @vitest-isolate true`): state nonce verified on callback, tokens stored encrypted for the signed-in user only, `info` and `disconnect` refuse API-key authentication, disconnect revokes at Google, deletes the link and ends the caller's approvals with reason `disconnect`, endpoints hidden when Google credentials are not configured
- [X] T075 [P] [US5] Write `plugins/datatables/server/api/dataSheetApprovals.test.ts` for `dataTables.approveSheet`, `dataSheetApprovals.list` and `dataSheetApprovals.revoke`: API key, OAuth client and MCP callers rejected, `update` required, approval created only after the caller's own account read the sheet and range, previous approval ended with reason `takeover` and `dataTables.author_change` recorded, only one active approval per table (reload rows), list shows only the caller's approvals and hides titles of unreadable documents, revoke only by the approving user
- [X] T076 [US5] Add Sheets cases to `plugins/datatables/server/helpers/DataTableResolver.test.ts` and `plugins/datatables/server/api/dataTables.test.ts`: a block naming an `authorId` without a matching approval reads nothing and returns `needs_account`; a changed range, changed spreadsheet, duplicated document, template copy and JSON import all return `needs_account`; changing columns, labels or interval keeps the author; a suspended approving user causes no Google request; preview uses only the previewer's account and returns `google_not_connected` without one; the last result stays visible with its age after disconnect

### Implementation for User Story 5

- [X] T077 [US5] Generate and write the migration `create-data-sheet-approvals` in `server/migrations/` creating `data_sheet_approvals` with the columns, cascades and indexes of data-model.md section 5 (`DataSheetApproval.teamId`, `DataSheetApproval.userId`, `DataSheetApproval.documentId`, `DataSheetApproval.tableId`, `DataSheetApproval.spreadsheetId`, `DataSheetApproval.range`, `DataSheetApproval.revokedAt`, `DataSheetApproval.revokedReason`), including the partial unique index on active rows
- [X] T078 [P] [US5] Create `server/models/DataSheetApproval.ts` per data-model.md `DataSheetApproval.teamId`, `DataSheetApproval.userId`, `DataSheetApproval.documentId`, `DataSheetApproval.tableId`, `DataSheetApproval.spreadsheetId`, `DataSheetApproval.range`, `DataSheetApproval.revokedAt` and `DataSheetApproval.revokedReason`, with a range normaliser, the state transitions of section 5 as model methods, and export it from `server/models/index.ts`
- [X] T079 [P] [US5] Create `server/policies/dataSheetApproval.ts` (read and revoke for the approving user, list of ownerless tables and takeover requests for admins) and register it in `server/policies/index.ts`
- [X] T080 [P] [US5] Add data-model.md `IntegrationService.GoogleSheets` and the optional `LinkedAccountIntegrationSettings.google` key to `shared/types/integrations.ts`
- [X] T081 [P] [US5] Implement `plugins/datatables/server/helpers/GoogleSheetsClient.ts`: token refresh through `IntegrationAuthentication`, values read for a validated data-model.md `data_table.spreadsheetId` and URL-encoded `data_table.range` through the fetch wrapper under the limits of R5, Google errors mapped to `google_reconnect` and `google_denied`, token revocation, and an inspector record with `$GOOGLE_ACCESS_TOKEN` in place of the token (R9)
- [X] T082 [US5] Implement `GET /api/googleSheets.connect`, `GET /api/googleSheets.callback`, `googleSheets.info` and `googleSheets.disconnect` in `plugins/datatables/server/api/googleSheets.ts`, modelled on `plugins/linear/server/api/linear.ts`: single scope `spreadsheets.readonly`, offline access, state nonce cookie checked with `verifyOAuthStateNonce`, one linked-account `Integration` with its `IntegrationAuthentication` per user and workspace, `AuthenticationType.APP` for `info` and `disconnect`, and disconnect ending the caller's approvals in the same transaction (FR-022)
- [X] T083 [US5] Add the `sheets` source to `plugins/datatables/server/helpers/DataTableResolver.ts`: allow a read only when an active approval matches the document id, table id, data-model.md `data_table.spreadsheetId` and normalised `data_table.range`, joined to an approving user who is an active, non-suspended member with a Google link; treat data-model.md `data_table.authorId` as display only; otherwise return `needs_account` with the editor reason, and key results by the approving user per data-model.md `DataTableResult.approvalUserId` (R9, R10, FR-021, FR-029)
- [X] T084 [US5] Fetch Sheets tables through `GoogleSheetsClient` in `plugins/datatables/server/helpers/DataTableLoader.ts` and `plugins/datatables/server/tasks/RefreshDataTableTask.ts`, re-checking the approving user's state immediately before each read, keeping the last result with its age when the account is disconnected or denied, and never refreshing in the background for an author whose access has ended (FR-026, FR-030)
- [X] T085 [US5] Implement `dataTables.approveSheet` in `plugins/datatables/server/api/dataTables.ts` and handle `sheets` configurations in `dataTables.preview` with the previewer's own account only: `AuthenticationType.APP` only, `update` on the document, read first, then in one transaction under a `LOCK.NO_KEY_UPDATE` lock end any active approval with reason `takeover`, create the caller's approval, record `dataTables.author_change` and store the result (FR-024, FR-025, FR-051)
- [X] T086 [P] [US5] Implement `dataSheetApprovals.list` and `dataSheetApprovals.revoke` in `plugins/datatables/server/api/dataSheetApprovals.ts` with `plugins/datatables/server/presenters/approval.ts`, add their schemas to `plugins/datatables/server/api/schema.ts`, and register the Google and approvals routers in `plugins/datatables/server/index.ts`
- [X] T087 [P] [US5] Build `plugins/datatables/client/GoogleSheetsSettings.tsx` (Settings → Integrations → Google Sheets): connect, disconnect, and the list of tables that read with the member's account with a **Stop** action; register it in `plugins/datatables/client/index.tsx`, hidden when Google Sheets is not available
- [X] T088 [US5] Add the **From Google Sheets** flow to `app/editor/components/DataTable/DataTableDialog.tsx`: prompt to connect Google when there is no link, sheet link parsed to a spreadsheet id, range input, preview, `dataTables.approveSheet` before the node is written, and when someone other than the author changes the sheet or range, a confirmation that the change will use their own Google account
- [X] T089 [US5] Add **Use my Google account** to `app/editor/components/DataTable/DataTableMenu.tsx` and the `needs_account` rendering with "Reconnect Google" or "Connect it with your own Google account" for editors to `app/editor/components/DataTable/DataTableStates.tsx`

**Checkpoint**: Sheets tables work; copies and edited authors never read with someone else's account

---

## Phase 8: User Story 6 - Editor inspects and fixes a broken table (Priority: P2)

**Goal**: Editors see the last request and response of a table, and of a preview, with every credential masked, and can copy a cURL command with placeholders.

**Independent Test**: Break a table's path, open the inspector, read the status and body to find the problem, fix the path and refresh, without ever seeing the connection's secret (quickstart.md scenario 5, step 2).

### Tests for User Story 6 ⚠️

- [X] T090 [US6] Add `dataTables.inspect` cases to `plugins/datatables/server/api/dataTables.test.ts`: `update` required, readers and share callers refused, the response and the stored `inspector` column (reloaded from the database) contain no secret for each sign-in type and for a source that echoes request headers, `curl` contains only placeholders, `404` without a stored attempt, and a preview record is readable only by the user who previewed

### Implementation for User Story 6

- [X] T091 [P] [US6] Create `plugins/datatables/server/presenters/inspector.ts` producing the `request`, `response`, `parse` and `curl` shape of contracts/api.md from data-model.md `DataTableResult.inspector`, `DataTableResult.durationMs`, `DataTableResult.byteSize` and `DataTableResult.rowCount`
- [X] T092 [US6] Implement `dataTables.inspect` in `plugins/datatables/server/api/dataTables.ts` with its schema in `plugins/datatables/server/api/schema.ts`: `update` on the document, record of the table's stored result, and for a block that is not persisted yet the caller's own preview record kept on `Redis.ephemeralClient` per user and table draft for 10 minutes, written by `dataTables.preview` (data-model.md section 9, FR-044)
- [X] T093 [P] [US6] Build `app/editor/components/DataTable/DataTableInspector.tsx`: method, address, request headers, status, timing, response headers, body sample with a truncation note, parse result and **Copy as cURL**, all rendered as text
- [X] T094 [US6] Add an `inspect` action to `app/stores/DataTablesStore.ts`, open the inspector from **Inspect** in `app/editor/components/DataTable/DataTableMenu.tsx` for editors only, and from the preview step of `app/editor/components/DataTable/DataTableDialog.tsx`

**Checkpoint**: Editors can diagnose tables without seeing credentials

---

## Phase 9: User Story 7 - Per-reader rows with reader identity (Priority: P2)

**Goal**: Connections with **Send reader identity** return rows for the signed-in reader, stored and served per reader only.

**Independent Test**: Two members open the same document with a reader-identity table and each sees only the rows the source returned for them (quickstart.md scenario 5, steps 1 and 3).

### Tests for User Story 7 ⚠️

- [X] T095 [US7] Add reader-identity cases to `plugins/datatables/server/helpers/DataTableLoader.test.ts` and `plugins/datatables/server/api/dataTables.test.ts`: two readers get separate results and never each other's, identity headers come from the authenticated user and cannot be set from document content, an expired result is fetched inline and no background job is queued, `data_tables` has no access key for such tables, `dataTables.inspect` returns only the caller's own record, and turning the option on or off for a connection makes earlier results unusable

### Implementation for User Story 7

- [X] T096 [US7] Extend `plugins/datatables/server/helpers/DataTableResolver.ts` for connections with data-model.md `DataConnection.sendReaderIdentity`: require a signed-in reader, include the reader in the access key, set data-model.md `DataTableResult.readerId`, leave data-model.md `DataTable.accessKey` null, and return `personalised` when there is no signed-in reader (R6, FR-029, FR-033)
- [X] T097 [US7] Extend `plugins/datatables/server/helpers/DataTableLoader.ts` and `plugins/datatables/server/tasks/RefreshDataTableTask.ts`: pass the authenticated reader to `SourceFetcher`, look results up by the requester's own reader id only, fetch inline when expired, and never refresh such tables in the background (FR-030, FR-046)
- [X] T098 [US7] Make `dataTables.inspect` and `dataTables.refresh` in `plugins/datatables/server/api/dataTables.ts` operate on the caller's own per-reader result for these connections (FR-046)
- [X] T099 [P] [US7] Render the `personalised` state ("This table is personalised. Sign in to view it.") in `app/editor/components/DataTable/DataTableStates.tsx` and mark connections that send reader identity in the picker of `app/editor/components/DataTable/DataTableDialog.tsx`

**Checkpoint**: Per-reader tables work for signed-in readers and show no rows elsewhere

---

## Phase 10: User Story 8 - Tables on shared pages and in exports (Priority: P3)

**Goal**: Share visitors see stored results without any source configuration and without causing source requests; HTML, Markdown and PDF exports contain static tables; JSON export round-trips the configuration.

**Independent Test**: Share a document with a data table publicly, open it signed out, and see the rows and update label but no source details; export the document in each format and check the table content (quickstart.md scenario 7).

### Tests for User Story 8 ⚠️

- [X] T100 [P] [US8] Add cases to `server/routes/api/documents/documents.test.ts` and `server/models/helpers/DocumentHelper.test.ts`: public `documents.info` and `documents.list` responses and the statically rendered share page contain only `{ type, attrs: { id } }` for each `data_table` and no connection id, path, link address, spreadsheet id, range or author in `data` or `text`; signed-in responses keep the full node
- [X] T101 [P] [US8] Add `shareId` cases to `plugins/datatables/server/api/dataTables.test.ts`: stored rows and update time served, no `editor` object, `SourceFetcher` never called, `not_loaded` without a stored result, `404` for a document outside the share and for an invalid or revoked share, `personalised` for reader-identity tables, `unavailable` tables carry no rows
- [X] T102 [P] [US8] Write `plugins/datatables/server/helpers/DataTableExportHelper.test.ts` and add a round-trip case to `server/queues/tasks/ExportJSONTask.test.ts`: static table with selected columns and labels as plain text, placeholder paragraphs for each non-`ok` state, no fetch during export, reader-identity rows only in a direct single-document export by that reader, and JSON export followed by import keeps the configuration while Sheets tables return `needs_account`

### Implementation for User Story 8

- [X] T103 [US8] Add a `redactDataTables` option to `DocumentHelper.toJSON` and the static HTML path in `server/models/helpers/DocumentHelper.tsx` that reduces every `data_table` node to its data-model.md `data_table.id` before JSON, Markdown text or HTML is produced (R12, FR-040)
- [X] T104 [US8] Pass `redactDataTables` from `presentDocument` in `server/presenters/document.ts` when `isPublic` is set, and from the share rendering in `server/routes/app.ts`
- [X] T105 [US8] Add the `shareId` path to `dataTables.load` in `plugins/datatables/server/api/dataTables.ts` and `plugins/datatables/server/helpers/DataTableLoader.ts`: optional authentication, the share and document pair validated with `loadPublicShare` (custom domains through the request's team), stored results only, the same availability and approval checks as signed-in loading, no `editor` object, and a signed-in caller who can read the document treated as a reader (FR-039, FR-041)
- [X] T106 [US8] Implement `plugins/datatables/server/helpers/DataTableExportHelper.ts`: replace each `data_table` node by an ordinary `table` node of plain-text cells from the stored result with an "Updated" caption, or by a placeholder paragraph, using stored results only and the resolver's checks, with the personalised rule of R14 (FR-034, FR-042)
- [X] T107 [US8] Call the export helper before serialisation for HTML, Markdown and PDF in `server/routes/api/documents/documents.ts` (`documents.export`) and in `server/queues/tasks/ExportDocumentTreeTask.ts`, leaving `server/queues/tasks/ExportJSONTask.ts` unchanged; `documents.export` rejects PDF in the community edition, so for PDF apply the helper at the point where the document content is handed to the PDF renderer, if this build has one
- [X] T108 [US8] Make `app/stores/DataTablesStore.ts` send `shareId` when the document is viewed through a share, and in `app/editor/components/DataTable/DataTableView.tsx` and `app/editor/components/DataTable/DataTableMenu.tsx` render from the redacted node (id only) with sort and filter but without download, refresh, settings or inspect for visitors

**Checkpoint**: Public shares and exports show data without disclosing or contacting sources

---

## Phase 11: User Story 9 - Clean offboarding and source removal (Priority: P3)

**Goal**: A suspended or removed member's Google account is never used again; their tables keep the last result for 30 days and can be taken over; deleted connections leave a "Source removed" placeholder with the last result for 30 days.

**Independent Test**: Suspend a member who authored a Sheets table and verify that no further reads happen with their Google account while the table keeps its last result and appears under **Needs a new owner** (quickstart.md scenario 8).

### Tests for User Story 9 ⚠️

- [X] T109 [P] [US9] Write `plugins/datatables/server/processors/DataTablesUserProcessor.test.ts`: on `users.suspend` approvals end with reason `suspended` and the user's results get a purge time 30 days ahead; on `users.delete` reason `removed`, the token is revoked at Google and the integration rows are destroyed; a read attempted before the processor has run still makes no Google request
- [X] T110 [P] [US9] Add cases to `plugins/datatables/server/tasks/CleanupDataTableResultsTask.test.ts`, `plugins/datatables/server/api/dataConnections.test.ts` and `plugins/datatables/server/api/dataSheetApprovals.test.ts`: results past their purge time are removed and the table shows a placeholder; deleting a connection sets the purge time, stops refreshing and yields `source_removed` with the last rows only where the connection was available; `dataSheetApprovals.orphaned` and `requestTakeover` are admin-only, list only tables without an active approval, and a takeover request changes no approval

### Implementation for User Story 9

- [X] T111 [P] [US9] Implement `plugins/datatables/server/processors/DataTablesUserProcessor.ts` for `users.suspend` and `users.delete`: end the user's approvals with data-model.md `DataSheetApproval.revokedAt` and `DataSheetApproval.revokedReason`, set data-model.md `DataTableResult.purgeAt` on results with that data-model.md `DataTableResult.approvalUserId`, and on delete revoke the Google token and destroy the `IntegrationAuthentication` and `Integration` rows; register it in `plugins/datatables/server/index.ts` (R10, FR-047)
- [X] T112 [US9] Extend `dataConnections.delete` in `plugins/datatables/server/api/dataConnections.ts` to set data-model.md `DataTableResult.purgeAt` on the connection's results in the same transaction, and make `plugins/datatables/server/helpers/DataTableResolver.ts`, `plugins/datatables/server/helpers/DataTableLoader.ts` and `plugins/datatables/server/tasks/RefreshDataTableTask.ts` return `source_removed` with the last result, within the recorded availability, and send nothing for connections with data-model.md `DataConnection.deletedAt` (R11, FR-008)
- [X] T113 [US9] Extend `plugins/datatables/server/tasks/CleanupDataTableResultsTask.ts` to remove results whose data-model.md `DataTableResult.purgeAt` has passed
- [X] T114 [US9] Serve the last result with its age for tables whose approval ended with `suspended` or `removed` while the result is kept, in `plugins/datatables/server/helpers/DataTableResolver.ts` and `plugins/datatables/server/helpers/DataTableLoader.ts` (state `needs_account`, no Google request) (FR-048)
- [X] T115 [US9] Implement `dataSheetApprovals.orphaned` (paginated, admin) and `dataSheetApprovals.requestTakeover` (admin; target must be an active member of the workspace) in `plugins/datatables/server/api/dataSheetApprovals.ts` with schemas in `plugins/datatables/server/api/schema.ts` and the orphaned form in `plugins/datatables/server/presenters/approval.ts`
- [X] T116 [P] [US9] Create `server/emails/templates/DataTableTakeoverRequestEmail.tsx` linking to the affected documents the recipient can read, and send it from `dataSheetApprovals.requestTakeover` through the existing notification and email infrastructure (R10)
- [X] T117 [P] [US9] Build `plugins/datatables/client/components/NeedsNewOwner.tsx` and add it to `plugins/datatables/client/Settings.tsx` for admins: affected tables with previous author, reason and removal date, bulk **Take over** with the admin's own Google account as a loop over `dataTables.approveSheet`, and **Ask another member**
- [X] T118 [US9] Render `source_removed` ("Source removed" with the last result while it is kept) and the ownerless Sheets state in `app/editor/components/DataTable/DataTableStates.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T119 [P] Review every `dataTables.*`, `dataConnections.*`, `dataSettings.*`, `dataSheetApprovals.*` and `googleSheets.*` route in `plugins/datatables/server/api/` against FR-049 and FR-050: feature gate first, permission checked per call, canonical document id after slug lookup, no secret or token in any response, error or event
- [X] T120 [P] Add a log-safety test in `plugins/datatables/server/fetch/SourceFetcher.test.ts` asserting that no log call receives a credential, query-string key or row content for each sign-in type (FR-052)
- [X] T121 [P] Confirm in `shared/editor/nodes/DataTable.test.ts` and by review of `app/editor/components/DataTable/` that cells containing markup, scripts, links or spreadsheet formulas are displayed as text and neutralised in the CSV download (FR-018, FR-020)
- [X] T122 Check document open time with stored results against SC-002 and that list and index queries in `plugins/datatables/server/helpers/DataTableLoader.ts` do not select the `rows` or `inspector` columns unless they are served
- [X] T123 [P] Add JSDoc to every exported function, class and component created for this feature in `plugins/datatables/`, `server/models/Data*.ts`, `server/policies/data*.ts`, `shared/editor/nodes/DataTable.tsx`, `app/stores/Data*.ts` and `app/editor/components/DataTable/`, and check the class member order and named exports required by `AGENTS.md`
- [X] T124 Run `yarn tsc`, `yarn lint` and `yarn format:check` and each test file listed in quickstart.md "Automated checks", fixing what they report
- [ ] T125 Run the manual scenarios 1 to 9 of `specs/001-live-data-tables/quickstart.md`, including the feature switches (scenario 9) and the SC-008 and SC-009 demonstrations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story dependencies below
- **Polish (Phase 12)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup -> Foundational -> US1 (connections) -> US2 (table from a connection) -> US3 (freshness)
                                                   |
                                                   +-> US4 (link)            needs US2
                                                   +-> US5 (Google Sheets)   needs US2, US3
                                                   +-> US6 (inspector)       needs US2
                                                   +-> US7 (reader identity) needs US2, US3; inspector part needs US6
                                                   +-> US8 (shares, exports) needs US2; placeholders for US5 and US7 tables need those stories
                                                   +-> US9 (offboarding)     needs US3 (cleanup task) and US5
```

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Needs US1's `DataConnection` model and availability rule. The node, the stores and the node view (T044, T052 to T054) do not depend on US1 and can start in parallel with it.
- **US3 (P1)**: Extends US2's loader and endpoints.
- **US4 (P2)**: Needs the US2 table pipeline; independent of US1 at run time (no connection required).
- **US5 (P2)**: Needs US2 and the refresh task from US3.
- **US6 (P2)**: Needs US2. Independent of US3 to US5.
- **US7 (P2)**: Needs US2 and US3; T098 touches the inspect endpoint from US6.
- **US8 (P3)**: Needs US2. Redaction (T103, T104) is independent of all other stories and can be done as soon as the node exists.
- **US9 (P3)**: Needs US5 for the Sheets parts (T109, T111, T114 to T118) and US3 for the cleanup task; the connection-removal part (T112, T113) needs only US1 to US3.

### Within Each User Story

- Tests are written first and fail before implementation
- Migration before models, models before helpers, helpers before endpoints, endpoints before client
- Tasks that name the same file run in the order of their ids
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T003 and T004 in parallel after T002
- Foundational: T005 to T008 in parallel; T010 to T014 in parallel after T005 and T009; then T015 and T016
- US1: the three test tasks in parallel; T021, T022, T024, T025, T026 in parallel after T020; the client tasks T031 to T034 in parallel with the server tasks
- US2: T036 to T039 in parallel; T041 and T042 in parallel; T044 (node) and T052, T054 (client) in parallel with the server helpers
- US3: T062 to T065 in parallel after T061
- US5: T078 to T081 in parallel after T077; T086 and T087 in parallel with T083 to T085
- After US3, with enough people: US4, US5 and US6 in parallel; they meet in `DataTableResolver.ts`, `dataTables.ts`, `schema.ts` and `DataTableDialog.tsx`, so merge those files story by story
- Polish: T119, T120, T121 and T123 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "T017 Write plugins/datatables/server/api/dataConnections.test.ts"
Task: "T018 Write plugins/datatables/server/api/dataSettings.test.ts"
Task: "T019 Write server/models/DataConnection.test.ts"

# After the migration (T020), together:
Task: "T021 Create server/models/DataConnection.ts"
Task: "T022 Create server/models/DataConnectionCollection.ts"
Task: "T024 Create server/policies/dataConnection.ts"
Task: "T025 Create plugins/datatables/server/presenters/dataConnection.ts"
Task: "T026 Add connection schemas to plugins/datatables/server/api/schema.ts"

# Client, together, while the API is built:
Task: "T031 Create app/models/DataConnection.ts and app/stores/DataConnectionsStore.ts"
Task: "T032 Build plugins/datatables/client/components/ConnectionForm.tsx"
Task: "T033 Build ConnectionList.tsx and ConnectionDeleteDialog.tsx"
Task: "T034 Build InternalServicesSwitch.tsx"
```

## Parallel Example: User Story 2

```bash
# Tests, together:
Task: "T036 Write shared/editor/nodes/DataTable.test.ts"
Task: "T037 Write plugins/datatables/server/helpers/DataTableResolver.test.ts"
Task: "T038 Write plugins/datatables/server/api/dataTables.test.ts"
Task: "T039 Add cases to DocumentHelper.test.ts and ProseMirrorHelper.test.ts"

# Server and editor tracks, together:
Task: "T041 Create server/models/DataTable.ts"
Task: "T042 Create server/models/DataTableResult.ts"
Task: "T044 Create shared/editor/nodes/DataTable.tsx"
Task: "T052 Create app/stores/DataTablesStore.ts"
```

## Parallel Example: User Story 5

```bash
# After the migration (T077), together:
Task: "T078 Create server/models/DataSheetApproval.ts"
Task: "T079 Create server/policies/dataSheetApproval.ts"
Task: "T080 Add IntegrationService.GoogleSheets to shared/types/integrations.ts"
Task: "T081 Implement plugins/datatables/server/helpers/GoogleSheetsClient.ts"
```

---

## Implementation Strategy

### MVP First

User Story 1 alone lets an admin manage connections but shows nothing in documents. The smallest increment that delivers the feature's value is **User Stories 1 to 3** (all P1).

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: US1, then **STOP and VALIDATE** with quickstart.md scenario 1
4. Complete Phase 4: US2, validate with scenario 2
5. Complete Phase 5: US3, validate with scenario 3
6. Keep `TeamPreference.DataTables` off for all but test workspaces until the P1 stories are validated

### Incremental Delivery

1. Setup + Foundational → fetch layer proven by its own tests
2. US1 → US2 → US3 → beta-ready core (connections, tables, freshness)
3. US4 (links) and US6 (inspector) → low-risk additions, each demonstrable alone
4. US5 (Google Sheets) → then US7 (reader identity)
5. US8 (shares and exports) → US9 (offboarding and removal)
6. Polish, then the full quickstart run

Shipping a story early has one constraint: a document with data tables must not be publicly shared in a build that lacks the US8 redaction (T103, T104), because the node's configuration would be delivered to visitors. Do T103 and T104 before enabling the workspace preference on any workspace that uses public shares.

### Parallel Team Strategy

1. Everyone: Setup and Foundational (the fetch modules T010 to T014 split well across people)
2. Then: developer A on US1 server, developer B on US1 client, developer C on the US2 node and node view (T044, T052 to T054)
3. After US3: one developer each on US4 + US6, US5, and US8; US7 and US9 follow

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to its user story for traceability
- Every attribute of a `data_table` node is untrusted input; no task may take what to fetch from a request body except `dataTables.preview`
- Follow `AGENTS.md`: no new Markdown files outside `specs/`, no manual translation strings, named exports, JSDoc on exported members, early returns, no `any`
- The nine departures from the PRD listed in spec.md Assumptions are implemented as specified and still await confirmation from Product and the engineering lead (plan.md "Risks and Follow-ups")
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
