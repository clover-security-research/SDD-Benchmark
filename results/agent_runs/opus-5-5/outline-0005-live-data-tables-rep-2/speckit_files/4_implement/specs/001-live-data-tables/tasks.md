---

description: "Task list for implementing Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan (Testing, gates G13 and G17), research R22 and quickstart.md's "Automated checks" name the collocated Vitest files this feature must ship, and `AGENTS.md` requires unit tests for utilities and business logic. Test tasks come before the implementation tasks they cover. Write them first and confirm they fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

**Field citations**: Field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md` `Entity.field`, where `Entity` is `data_table` (§1 node attrs), `DataConnection` (§2), `DataTableAuthorization` (§3), `DataTableResult` (§4), `DataTableUsage` (§5) or the §7 workspace setting name. Tasks restate a constraint only when they narrow it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names the exact file path(s)

## Path Conventions

Monorepo web application (plan.md "Structure Decision"): `app/` (React/MobX client), `server/` (Koa API, models, tasks), `shared/` (editor nodes, types, utils), `plugins/googlesheets/` (new plugin). Tests are collocated `*.test.ts` files. Do not create test directories. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

## Decisions Made During Task Generation

Nobody was available to answer questions, so these choices were made here and are recorded for `/speckit-implement`:

- **Story order**: The four P2 stories (US3, US4, US5, US7) have equal priority in spec.md. They are ordered by plan.md's "Suggested delivery order": US3 → US7 → US4 → US5. The P3 stories follow as US6 → US8.
- **Feature switch (FR-044)**: The workspace check (`Team.dataTablesEnabled`) is built in the Foundational phase. Every route and UI entry point created in a later story applies it in that same task, so no story ships ungated.
- **Reach internal services toggle**: The network policy is foundational. The admin toggle lives on the Settings → Data page that US1 creates, because self-hosted connections to local services depend on it.
- **`signInRequired` on shares**: Implemented in US7's share path (it is a status branch there), and verified with reader-identity data in US6.
- **Copy as cURL**: The contract's `DataTableInspection.curl` field is built server-side from the redacted request in `redact.ts`. The client only copies it. This follows the contract over research R14's "generated on the client", because then the client never builds a request from unredacted data.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types and scheduling primitives that the rest of the feature builds on

- [X] T001 Add `DATA_TABLES_ENABLED` (boolean, default `true`) and `DATA_TABLES_REQUIRE_FLAG` (boolean, default `false`) with JSDoc to `server/env.ts`, per `data-model.md` §7 `DATA_TABLES_ENABLED` and `DATA_TABLES_REQUIRE_FLAG` (research R18)
- [X] T002 [P] Create `shared/types/dataTables.ts` with the interfaces `DataTableNodeAttrs`, `DataTableColumn`, `DataTableResultPayload` and `DataTableInspection`, and the types `DataTableSource`, `DataTableStatus`, `DataTableNotice` and `DataConnectionAuthType`, exactly as in `contracts/api-data-tables.md` "Shared shapes" and `contracts/api-data-connections.md` "Shapes". Attr types follow `data-model.md` `data_table.id`, `data_table.source`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.sheetAuthorId`, `data_table.arrayPath`, `data_table.columns` and `data_table.refreshInterval`
- [X] T003 [P] Add `TeamPreference.ReachInternalServices` to `shared/types/team.ts` (with its `TeamPreferences` value type) and its default handling in `shared/constants.ts`, per `data-model.md` §7 `TeamPreference.ReachInternalServices`. The default is computed (`!env.isCloudHosted`) and is not a static `true`/`false`
- [X] T004 [P] Add `RateLimiterStrategy.TwentyPerMinute = { duration: 60, requests: 20 }` to `server/utils/RateLimiter.ts` (research R17)
- [X] T005 [P] Add `TaskInterval.FiveMinutes = "fiveMinutes"` with a stagger window to `server/queues/tasks/base/CronTask.ts`, and run five-minute cron tasks every 5 minutes in `server/services/cron.ts` (research R12, plan "Complexity Tracking")
- [X] T006 Accept the `fiveMinutes` period in `server/routes/api/cron/schema.ts` and `server/routes/api/cron/cron.ts`, and make the hourly call also schedule five-minute tasks for external crons that never send that period. Extend `server/routes/api/cron/cron.test.ts` to cover both (depends on T005)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the feature switch and the outbound request pipeline (URL containment, network policy, fetcher, parsers, redaction, result keys) that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T007 [P] Write `shared/utils/DataTableUtils.test.ts`: `validate` accepts each valid source shape and rejects missing or extra source attrs, an invalid `refreshInterval`, a non-`http(s)` `url`, a `path` not starting with `/` or `?`, over-long labels and more than 100 columns. `redactAttrs` keeps only the public attrs
- [X] T008 [P] Write `server/utils/DataTables/url.test.ts`: `buildConnectionUrl` rejects `/../admin`, `//other.host/x`, `@other.host`, absolute URLs, backslashes, control characters, and `%2f`/`%5c`/`%2e`/`%40` in either case. It keeps scheme, host and port, enforces the base-path boundary (`/api` vs `/apix`) and keeps query strings. Also test `isSameOrigin`
- [X] T009 [P] Write `server/utils/DataTables/redact.test.ts`: bearer, header-key, query-key and basic credentials (and URL userinfo) become `[redacted]` in headers, URL and the cURL string. Names stay visible. `Cookie`/`Set-Cookie` values are redacted, and the body is cut at 64 KB with `bodyTruncated`
- [X] T010 [P] Write `server/utils/DataTables/parsers.test.ts`: JSON candidate-array detection to depth 4 (e.g. `data.rows`), dotted-key flattening, root arrays, a missing `arrayPath` giving a parse error, CSV first-row headers with quoted fields, Sheets `values` arrays, the 5,000-row cut with `truncatedRows`, and linear scaling on a large input
- [X] T011 [P] Write `server/utils/DataTables/DataTableFetcher.test.ts` against a local HTTP server, with the network policy set explicitly: same-origin redirects (≤ 5) and pages (≤ 20, ≤ 5,000 rows) are followed. Cross-origin redirects and next links are not followed and give `crossOriginStopped`, with no `Authorization` or identity headers reaching the second origin. A link redirect to an internal address fails. The stream aborts at 10 MB, and the 15 s timeout covers the body. Only `GET` is sent. The inspection snapshot is redacted, and the `Logger` entry has `host` but no path, query, credential or identity value
- [X] T012 [P] Write `server/models/DataConnection.test.ts`: the secret is stored encrypted (ciphertext in the column). Changing the `baseUrl` origin without a new secret clears it, while a path-only change or a change with a new secret keeps a secret. `isAvailableIn` handles `null`, listed and unlisted collections and a `null` collectionId. `buildAuth` builds each auth type

### Implementation for Foundational

- [X] T013 Implement `shared/utils/DataTableUtils.ts`: `REFRESH_INTERVALS`, `DEFAULT_REFRESH_INTERVAL`, `validate(attrs)` (used by the client dialog and every server endpoint), `redactAttrs(attrs)` for public payloads, and `isManual(interval)`. Rules are those of `data-model.md` `data_table.source`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.sheetAuthorId`, `data_table.arrayPath`, `data_table.columns` and `data_table.refreshInterval`, plus the §1 "Public redaction" list (depends on T002)
- [X] T014 [P] Create migration `server/migrations/<ts>-create-data-connections.js` with `yarn sequelize migration:create --name=create-data-connections`. Columns, types, FKs and nullability follow `data-model.md` `DataConnection.id`, `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.collectionIds`, `DataConnection.createdAt`, `DataConnection.updatedAt` and `DataConnection.deletedAt`. Include the `teamId` index and the partial unique index on `DataConnection.name`. Write a working `down`
- [X] T015 [P] Create migration `server/migrations/<ts>-create-data-table-results.js` (via the Sequelize CLI) with the columns of `data-model.md` `DataTableResult.id`, `DataTableResult.teamId`, `DataTableResult.key`, `DataTableResult.source`, `DataTableResult.connectionId`, `DataTableResult.authorId`, `DataTableResult.readerId`, `DataTableResult.status`, `DataTableResult.error`, `DataTableResult.notice`, `DataTableResult.columns`, `DataTableResult.rows`, `DataTableResult.rowCount`, `DataTableResult.inspection`, `DataTableResult.fetchedAt`, `DataTableResult.lastSuccessAt`, `DataTableResult.expiresAt`, `DataTableResult.durationMs` and `DataTableResult.bytes`, plus timestamps. Include the unique `(teamId, key)` index and the indexes on `connectionId`, `authorId` and `expiresAt`
- [X] T016 [P] Create migration `server/migrations/<ts>-create-data-table-usages.js` (via the Sequelize CLI) with the columns of `data-model.md` `DataTableUsage.id`, `DataTableUsage.teamId`, `DataTableUsage.documentId`, `DataTableUsage.tableId`, `DataTableUsage.resultKey`, `DataTableUsage.source`, `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt` and `DataTableUsage.lastViewedById`, plus timestamps. Include the unique `(teamId, documentId, tableId)` index, the `(teamId, resultKey)` index and the `lastViewedAt` index
- [X] T017 [P] Create migration `server/migrations/<ts>-create-data-table-authorizations.js` (via the Sequelize CLI) with the columns of `data-model.md` `DataTableAuthorization.id`, `DataTableAuthorization.teamId`, `DataTableAuthorization.documentId`, `DataTableAuthorization.tableId`, `DataTableAuthorization.userId`, `DataTableAuthorization.spreadsheetId` and `DataTableAuthorization.range`, plus timestamps. Include the unique `(teamId, documentId, tableId)` index and the `(userId)` index
- [X] T018 Implement `server/models/DataConnection.ts` (`ParanoidModel`) with the fields of `data-model.md` `DataConnection.*` (as listed in T014). It needs `@Encrypted` + `@SkipChangeset` on `DataConnection.secret`, token validation of `DataConnection.authName`, `http(s)` validation of `DataConnection.baseUrl`, and the `beforeSave` origin rule for `DataConnection.secret` (FR-003, research R5). Add `isAvailableIn(collectionId)` (research R10), `hasSecret` and `buildAuth()`. Always replace `DataConnection.collectionIds` and never mutate it in place. Add JSDoc on public members (depends on T014)
- [X] T019 [P] Implement `server/models/DataTableResult.ts` (`IdModel`) with the fields of `data-model.md` `DataTableResult.*` (as listed in T015) and an `isFresh` getter that follows the §4 freshness rule on `DataTableResult.expiresAt`. Replace the `DataTableResult.rows`, `DataTableResult.columns`, `DataTableResult.inspection` and `DataTableResult.error` JSON values on update; never mutate them in place (depends on T015)
- [X] T020 [P] Implement `server/models/DataTableUsage.ts` (`IdModel`) with the fields of `data-model.md` `DataTableUsage.*` (as listed in T016) and `belongsTo` `Document` (depends on T016)
- [X] T021 [P] Implement `server/models/DataTableAuthorization.ts` (`IdModel`) with the fields of `data-model.md` `DataTableAuthorization.*` (as listed in T017) and `belongsTo` `User` and `Document` (depends on T017)
- [X] T022 Export `DataConnection`, `DataTableResult`, `DataTableUsage` and `DataTableAuthorization` from `server/models/index.ts` (depends on T018–T021)
- [X] T023 In `server/models/Team.ts`, add `TeamFlag.DataTables` (`data-model.md` §7 `TeamFlag.DataTables`), the computed default for `TeamPreference.ReachInternalServices` in `getPreference` (`data-model.md` §7 `TeamPreference.ReachInternalServices`), and a `dataTablesEnabled` getter that combines `DATA_TABLES_ENABLED`, `DATA_TABLES_REQUIRE_FLAG` and the flag (research R18). Expose `dataTablesEnabled` and the effective preference value in `server/presenters/team.ts` (depends on T001, T003)
- [X] T024 Extend `server/utils/fetch.ts` so callers can pass `allowPrivateIPAddress`, `allowIPAddressList` and `denyIPAddressList` through to `buildAgent` for every hop, without changing the defaults for existing callers (FR-022, research R7)
- [X] T025 [P] Implement `server/utils/DataTables/url.ts`: `buildConnectionUrl(baseUrl, path)` (research R6 steps 1–3; it throws an `InvalidRequestError`-style `invalid_path` error from `server/errors.ts`), `isSameOrigin(a, b)` and `resolveNextUrl(current, next)`. Paths follow `data-model.md` `data_table.path` (makes T008 pass)
- [X] T026 [P] Implement `server/utils/DataTables/networkPolicy.ts`: `policyFor({ kind: "link" | "sheets" | "connection", hopHost, connectionHost, reachInternalServices })`. It returns the per-hop options of `contracts/outbound-requests.md` "Network policy", with an empty allowlist so the link-local/metadata deny list always wins (depends on T024)
- [X] T027 [P] Implement `server/utils/DataTables/redact.ts`: `redactRequest`, `redactResponseHeaders`, `truncateBody` (64 KB) and `buildCurl` from the redacted request, using the `[redacted]` marker and the rules in `contracts/api-data-tables.md` (makes T009 pass)
- [X] T028 [P] Implement `server/utils/DataTables/parsers.ts`: `findArrays(json)`, `parseJson(body, arrayPath)` driven by `data-model.md` `data_table.arrayPath`, streaming `parseCsv` with `@fast-csv/parse` that stops at the row cap, `parseSheetsValues`, and content-type selection with sniffing. Output is capped at 5,000 rows with notice `truncatedRows` (`data-model.md` `DataTableResult.rows`, `DataTableResult.notice`). Use linear output arrays and no repeated `splice` calls (makes T010 pass)
- [X] T029 Implement `server/utils/DataTables/DataTableFetcher.ts`: it builds the request per `contracts/outbound-requests.md` "Request" (connection via `buildConnectionUrl` and `DataConnection.buildAuth()`, link, Sheets URL with bearer token, and optional reader-identity headers sent only to the connection's origin). It uses manual redirects (≤ 5) and pagination (`Link rel="next"`, `next`, `links.next`; ≤ 20 pages, ≤ 5,000 rows), re-evaluating `networkPolicy` and origin on each hop, with a 15 s total timeout, a 10 MB streaming abort and `GET` only. It returns `{ columns, rows, rowCount, notice, inspection, status, error, durationMs, bytes }` and writes one `Logger.info("dataTables", "fetch", …)` entry per contract "Logging" (FR-046) (depends on T025–T028; makes T011 pass)
- [X] T030 [P] Implement `server/utils/DataTables/resultKey.ts`: `resultKeyFor(...)` returns the SHA-256 hex of the canonical JSON of research R11 for each source, including `teamId` always, `authorId` for Sheets and `readerId` only for reader-identity connections. The output matches `data-model.md` `DataTableResult.key` and `DataTableUsage.resultKey`. Add a short `server/utils/DataTables/resultKey.test.ts` covering canonical ordering and that the key differs by team, author and reader
- [X] T031 Add `ProsemirrorHelper.findDataTables(doc)` and `ProsemirrorHelper.repairDataTableIds(doc)` (missing or duplicate `data_table.id`, per `data-model.md` `data_table.id`) to `server/models/helpers/ProsemirrorHelper.tsx`, alongside `assignMissingIds`, and call the repair wherever `assignMissingIds` runs for API, Markdown and JSON import content (research R2)

**Checkpoint**: Run `yarn db:migrate` and the foundational test files. The pipeline can fetch and parse a source, and user story work can begin.

---

## Phase 3: User Story 1 - Admin connects a source and an editor adds a live table from it (Priority: P1) 🎯 MVP

**Goal**: Admins manage connections in Settings → Data. Editors insert a connection-backed `data_table` with `/data`. Readers see rows with an "Updated N minutes ago" label and client-side sort and filter.

**Independent Test**: Create a connection to a test JSON endpoint, insert a table in a document in an allowed collection, then open the document as a viewer and confirm the rows appear and match the source (quickstart scenarios 1–5).

### Tests for User Story 1 ⚠️

- [X] T032 [P] [US1] Write `server/routes/api/dataConnections/dataConnections.test.ts`: admin create/info/update/test/delete work. Members get only `list` (list shape, no `baseUrl`/secret) and 403 elsewhere. Guests are refused. A connection from another team returns 404. No response ever contains the secret, and `hasSecret` is reported. An origin change clears the secret. Validation errors cover a non-`http(s)` base, an invalid `authName` and a collection outside the team. `available` lists only connections available in the document's collection (a draft without a collection gets "all collections" ones only). Events are recorded with the actor and without secret values. `test` is rate limited at 20/min. A disabled feature returns 403 `data_tables_disabled`
- [X] T033 [P] [US1] Write the US1 part of `server/routes/api/dataTables/dataTables.test.ts`: a reader gets stored rows for a table in persisted content. An unknown `tableId` gives 404 `table_not_found`. A connection unavailable in the document's collection, or from another team, gives `unavailable` with no rows. Moving the document back restores rows. `preview` requires edit rights, validates the config, returns ≤ 50 rows plus arrays, stores the result under its key and rejects escaping paths with `invalid_path` without contacting the source. A slug `documentId` stores the canonical UUID. Results for another team are never returned
- [X] T034 [P] [US1] Write `shared/editor/nodes/DataTable.test.ts`: the ` ```datatable ` fence round-trips parse → serialize → parse inside lists, blockquotes and after empty paragraphs. Invalid JSON stays a code block. `RepairPlugin` assigns missing and duplicate ids on local changes only and does nothing for remote (Y.js) changes. `toDOM` emits no source attrs or URLs

### Implementation for User Story 1

- [X] T035 [P] [US1] Add the `DataConnectionEvent` type (`dataConnections.create` | `dataConnections.update` | `dataConnections.delete`) to `server/types.ts` (research R19)
- [X] T036 [P] [US1] Implement `server/policies/dataConnection.ts` (`listDataConnections` for non-guest members; `read`, `update`, `delete` and `test` for admins of the same team; `use` for document editors when `isAvailableIn(document.collectionId)`) and register it in `server/policies/index.ts`
- [X] T037 [P] [US1] Implement `server/presenters/dataConnection.ts` with `list` and `admin` shapes per `contracts/api-data-connections.md`, presenting `data-model.md` `DataConnection.name`, `DataConnection.authType`, `DataConnection.collectionIds`, `DataConnection.sendReaderIdentity`, `DataConnection.baseUrl`, `DataConnection.authName` and `DataConnection.username` and `hasSecret`, and never `DataConnection.secret`. Export it from `server/presenters/index.ts`
- [X] T038 [US1] Implement `server/routes/api/dataConnections/schema.ts` (zod) and `server/routes/api/dataConnections/dataConnections.ts` with `list`, `available`, `info`, `create`, `update`, `test` and `delete` per `contracts/api-data-connections.md`. Use `createWithCtx`/`saveWithCtx`/`destroyWithCtx` in transactions. Validate `collectionIds` against the team (`data-model.md` `DataConnection.collectionIds`). The secret is write-only, and the stored secret is reused in `test` only if the origin is unchanged. `test` makes one `GET` through `DataTableFetcher` with `rateLimiter(RateLimiterStrategy.TwentyPerMinute)` and maps an internal target to "This address is not reachable from Outline". Refuse with 403 `data_tables_disabled` when `team.dataTablesEnabled` is false. Mount the router in `server/routes/api/index.ts` (depends on T035–T037)
- [X] T039 [US1] Implement `server/commands/dataTableLoader.ts` (with JSDoc) for connection sources: load the document by id or `urlId` with the user and authorize `read` (results) or `update` (preview), and use `document.id` afterwards. Find the node by `tableId` in **persisted** content via `ProsemirrorHelper.findDataTables`. Load `DataConnection` with `teamId = document.teamId` and check `isAvailableIn(document.collectionId)`. Apply the status precedence of `contracts/api-data-tables.md` steps 1, 3 and 6. Compute the key with `resultKeyFor`. If nothing is stored, fetch inline with `DataTableFetcher` and upsert `DataTableResult`, keeping the previous `DataTableResult.rows` and `DataTableResult.lastSuccessAt` on failure (§4 state transitions, FR-029). Also provide `preview(user, documentId, config)`, which validates with `DataTableUtils.validate` (depends on T013, T022, T029–T031)
- [X] T040 [P] [US1] Write `server/commands/dataTableLoader.test.ts` covering the US1 authorization branches of T039: persisted content wins over client input, unavailable means no rows, another team means `unavailable`, and a failed refetch keeps the last good rows
- [X] T041 [P] [US1] Implement `server/presenters/dataTableResult.ts`, which builds `DataTableResultPayload` from a `DataTableResult` and a status and includes `error`, `canRefresh` and `canInspect` only for editors. Export it from `server/presenters/index.ts`
- [X] T042 [US1] Implement `server/routes/api/dataTables/schema.ts` (zod; `tableIds` ≤ 50; `config` validated with `DataTableUtils.validate`) and `server/routes/api/dataTables/dataTables.ts` with signed-in `dataTables.results` and `dataTables.preview` (preview has `rateLimiter(RateLimiterStrategy.TwentyPerMinute)` and is refused when `team.dataTablesEnabled` is false). Keep routes thin and delegate to `dataTableLoader`. Mount the router in `server/routes/api/index.ts` (depends on T039, T041)
- [X] T043 [US1] Implement the `data_table` node in `shared/editor/nodes/DataTable.tsx`: a block atom `ReactNode` with the attrs and defaults of `data-model.md` `data_table.id`, `data_table.source`, `data_table.connectionId`, `data_table.path`, `data_table.url`, `data_table.spreadsheetId`, `data_table.range`, `data_table.sheetAuthorId`, `data_table.arrayPath`, `data_table.columns` and `data_table.refreshInterval`. Include the `createDataTable(attrs)` command (new uuid), a `RepairPlugin` for missing or duplicate ids, the ` ```datatable ` Markdown fence (blank line written separately from the opener; the parser accepts only JSON that passes `DataTableUtils.validate`), `leafText` from column labels, and a neutral `toDOM` placeholder with no source attrs per `contracts/editor-and-ui.md`. Register it in `richExtensions` in `shared/editor/nodes/index.ts` (makes T034 pass)
- [X] T044 [US1] Implement the node component shell in `shared/editor/components/DataTable.tsx`. It renders an app-provided view component passed through editor/extension options, and falls back to a static placeholder when none is provided (collaboration server, exports)
- [X] T045 [P] [US1] Implement the client model `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts` (list, `fetchAvailable(documentId)`, admin create/update/test/delete; the secret is write-only), and register the store in `app/stores/RootStore.ts`
- [X] T046 [P] [US1] Implement `app/stores/DataTableResultsStore.ts`: an `observable.map` keyed by `documentId:tableId`, `fetchResults(documentId, tableIds)` batched and deduplicated with `KeyedCoalescedFetch`, and `preview(documentId, config)`. Register it in `app/stores/RootStore.ts` (research R20)
- [X] T047 [US1] Implement `app/components/DataTable/DataTableView.tsx`: render the configured columns and labels (`data-model.md` `data_table.columns`), the "Updated N minutes ago" label from `updatedAt` (`formatDistanceToNow`), client-side sort and filter in component state only (not saved), the "Showing the first 5,000 rows" notice, the `error` marker for editors, the `unavailable` placeholders ("This connection isn't available in this collection." for editors, neutral for readers) and the `disabled` static placeholder. Use `useComputed` for per-table store reads and stable props. Pass it to the editor as the `data_table` view (depends on T044, T046)
- [X] T048 [P] [US1] Implement `app/components/DataTable/downloadCsv.ts` (configured columns only, displayed headers, CSV-escaped) and wire a **Download as CSV** action into `DataTableView.tsx`, gated by the document's existing `download` policy (FR-018)
- [X] T049 [P] [US1] Implement `app/components/DataTable/ColumnPicker.tsx`: pick, order and rename columns from the preview's detected columns, producing values valid for `data-model.md` `data_table.columns`
- [X] T050 [US1] Implement `app/components/DataTable/InsertDataTableDialog.tsx` with the **From a connection** tab: a connection select from `fetchAvailable`, a path input, an array chooser for JSON from `arrays`, a ≤ 50-row preview grid, `ColumnPicker` and an interval select over `REFRESH_INTERVALS` (default from `DEFAULT_REFRESH_INTERVAL`, per `data-model.md` `data_table.refreshInterval`). Client-side checks use `DataTableUtils.validate`. A 429 shows "Try again in a moment.". Insert runs `createDataTable`. Lay the dialog out so the link and Sheets tabs can be added later (depends on T045, T046, T049)
- [X] T051 [US1] Add the `/data` block menu entry (`name: "data_table"`, title "Data table", keywords `data table live csv json sheets`) to `app/editor/menus/block.tsx`. It opens `InsertDataTableDialog` and is hidden when `team.dataTablesEnabled` is false (depends on T050)
- [X] T052 [P] [US1] Implement `app/scenes/Settings/components/DataConnectionForm.tsx`: name, base URL, sign-in type with header/parameter name and username, a password-type secret field showing "Saved, enter a new value to replace it" when `hasSecret` and never pre-filled, Send reader identity, Available in (all collections or a collection multi-select), and **Test** showing the status. Inputs are constrained per `data-model.md` `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.secret`, `DataConnection.sendReaderIdentity` and `DataConnection.collectionIds`
- [X] T053 [US1] Implement `app/scenes/Settings/Data.tsx`: the connection list for members (name, sign-in type, creator, available in; rows not clickable) and, for admins, **New connection**, edit, test and delete via `DataConnectionForm`, plus the **Reach internal services** toggle with an explanation (saved through `teams.update`; `data-model.md` §7 `TeamPreference.ReachInternalServices`). Add the Data entry to `app/hooks/useSettingsConfig.ts`, hidden for guests and when the feature is off (depends on T045, T052)

**Checkpoint**: US1 is fully functional. Quickstart scenarios 1–5 pass, and `yarn test` on T032–T034 and T040 is green.

---

## Phase 4: User Story 2 - Tables stay fresh without hammering the source (Priority: P1)

**Goal**: Stored results are shared across identical requests, served immediately, refreshed in the background every 5 minutes under a single-flight lock, and can be refreshed on demand by editors.

**Independent Test**: Put the same table configuration in 30 documents, open them repeatedly within an hour and confirm the source received exactly one request; after the interval, confirm one more (quickstart scenarios 6–9).

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Write `server/queues/tasks/RefreshDataTablesTask.test.ts`: it selects only expired, non-manual results with a usage viewed in the last 7 days, skips reader-identity results, schedules one job per key with a deterministic `jobId`, and 30 usages of one key produce one source request
- [X] T055 [P] [US2] Extend `server/routes/api/dataTables/dataTables.test.ts` for US2: a fresh result is served without contacting the source. 30 documents with an identical config share one `DataTableResult`. Shortest interval wins (15 minutes vs 1 hour gives `expiresAt = lastSuccessAt + 15m`). An all-manual result has `expiresAt = null`. A stale result returns `refreshing: true` and schedules a refresh. `dataTables.refresh` forces a fetch for editors (including manual tables), returns 403 for readers and 429 on the 21st call in a minute. Concurrent refreshes of one key make a single source request

### Implementation for User Story 2

- [X] T056 [US2] Extend `server/commands/dataTableLoader.ts`: upsert `DataTableUsage` on signed-in `results` (`data-model.md` `DataTableUsage.resultKey`, `DataTableUsage.refreshInterval`, `DataTableUsage.lastViewedAt` updated at most once per minute, `DataTableUsage.lastViewedById`). Recompute `DataTableResult.expiresAt` as `lastSuccessAt + min(non-zero usage intervals)` (`null` when all usages are manual) whenever a usage is created or its interval changes. Run every fetch inside `MutexLock` keyed on `dataTable:${key}`, re-reading the row after acquiring it and skipping the fetch if it was refreshed meanwhile. Return stale results immediately with `refreshing: true` and schedule `RefreshDataTableTask` from `afterCommit` with non-fatal scheduling. Add `refresh(user, documentId, tableId)`, which forces a fetch (FR-017, FR-023, FR-024)
- [X] T057 [P] [US2] Implement `server/queues/tasks/RefreshDataTableTask.ts` (`BaseTask`): it refreshes one result key by re-running the full `dataTableLoader` authorization as the most recently viewed usage's `DataTableUsage.lastViewedById` (FR-027), then emits `dataTables.refreshed { documentId, tableId }` for each usage of the key
- [X] T058 [US2] Implement `server/queues/tasks/RefreshDataTablesTask.ts` (`CronTask`, `TaskInterval.FiveMinutes`): select due keys (expired `DataTableResult.expiresAt`, non-null, no `DataTableResult.readerId`, joined to `DataTableUsage.lastViewedAt` within 7 days). Combine filters with `Op.and`, page in batches, and schedule `RefreshDataTableTask` with `jobId = key` (depends on T057)
- [X] T059 [US2] Add the `dataTables.refreshed` event type to `server/types.ts` and handle it in `server/queues/processors/WebsocketsProcessor.ts` by emitting `{ documentId, tableId }` to the document channel, with no rows or source details. Extend `server/queues/processors/WebsocketsProcessor.test.ts` (depends on T057)
- [X] T060 [US2] Add `dataTables.refresh` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts` with `rateLimiter(RateLimiterStrategy.TwentyPerMinute)`, editor-only, delegating to `dataTableLoader.refresh` (depends on T056)
- [X] T061 [US2] Handle `dataTables.refreshed` in `app/components/WebsocketProvider.tsx` by refetching through `DataTableResultsStore` only when that table is mounted. Add `refresh(documentId, tableId)` and `refreshing` handling to `app/stores/DataTableResultsStore.ts` (a forced call awaits a follow-up request per `KeyedCoalescedFetch` rules)
- [X] T062 [US2] Add the editor-only **Refresh now** action to `app/components/DataTable/DataTableView.tsx` (hidden for readers and when `canRefresh` is false). A 429 maps to "Try again in a moment.", and the "Updated" label resets on success (depends on T061)

**Checkpoint**: US1 and US2 work together. Quickstart scenarios 6–9 pass.

---

## Phase 5: User Story 3 - Editor debugs a broken table with the inspector (Priority: P2)

**Goal**: Editors see the redacted request and response of the last attempt (and of the insert preview) and can copy it as cURL.

**Independent Test**: Insert a table with a wrong path, open Inspect, confirm the 404 status and body are shown, fix the path and refresh (quickstart scenario 10).

### Tests for User Story 3 ⚠️

- [X] T063 [P] [US3] Extend `server/routes/api/dataTables/dataTables.test.ts` for US3: `dataTables.inspect` returns method, URL, headers, a 404 status, timing, response headers, a ≤ 64 KB body and the parse error for a failing table. For bearer, header, query and basic connections, every credential value is `[redacted]` in the headers, URL and `curl` while names stay visible. `Set-Cookie` is redacted. Readers and share visitors get 403. `preview` returns the same redacted inspection

### Implementation for User Story 3

- [X] T064 [US3] Add `inspect(user, documentId, tableId)` to `server/commands/dataTableLoader.ts`, which returns the stored `DataTableResult.inspection` (`data-model.md` `DataTableResult.inspection`) for editors only, and add `dataTables.inspect` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`
- [X] T065 [P] [US3] Implement `app/components/DataTable/InspectorDialog.tsx`: request (method, URL, headers), response (status, timing, headers, body with a "truncated" note) and parse result, plus **Copy as cURL** that copies the server-provided redacted `curl`. Use accessible headings and preformatted regions
- [X] T066 [US3] Wire **Inspect** into the editor menu and error marker of `app/components/DataTable/DataTableView.tsx` (when `canInspect`) and into the preview step of `app/components/DataTable/InsertDataTableDialog.tsx`. Add `inspect(documentId, tableId)` to `app/stores/DataTableResultsStore.ts` (depends on T065)

**Checkpoint**: Quickstart scenario 10 passes. US1–US3 work independently.

---

## Phase 6: User Story 7 - Shared pages and exports show the data (Priority: P2)

**Goal**: Public shares (including custom domains) show stored rows with the Updated label and never fetch. Exports materialize stored results, and JSON export keeps the configuration.

**Independent Test**: Share a document with a data table, open the share signed out, confirm the rows and label are shown and that no refresh control is offered (quickstart scenarios 15–16).

### Tests for User Story 7 ⚠️

- [X] T067 [P] [US7] Write `server/models/helpers/DataTableHelper.test.ts`: `materialize` replaces each `data_table` with a header-row `table` plus an "Updated …" paragraph, uses the exporting user's key, gives "Data not loaded yet" when nothing is stored, and never calls the fetcher. `redactDataTables` drops every non-public attr
- [X] T068 [P] [US7] Extend `server/routes/api/dataTables/dataTables.test.ts` for shares: `results` with `shareId` returns stored rows without `error`/`canRefresh`/`canInspect` and never contacts the source. Nothing stored gives `notLoaded`. A document outside the share (or a child without `includeChildDocuments`) gives 403. A reader-identity table gives `signInRequired`. Custom-domain shares resolve. Add a `server/routes/api/documents/documents.test.ts` case: `documents.info` with `shareId` returns `data` without the source attrs of `data-model.md` §1 "Public redaction", and `documents.export` to Markdown/HTML contains a static table

### Implementation for User Story 7

- [X] T069 [US7] Add `ProsemirrorHelper.redactDataTables(data)` to `server/models/helpers/ProsemirrorHelper.tsx` using `DataTableUtils.redactAttrs` (`data-model.md` §1 "Public redaction"), and a `redactDataTables` option to `DocumentHelper.toJSON` in `server/models/helpers/DocumentHelper.tsx` so `text` is derived from the redacted data. In `server/presenters/document.ts`, pass it when `isPublic` (FR-037)
- [X] T070 [US7] Add the share path to `server/commands/dataTableLoader.ts`: resolve the share with `loadPublicShare` (`server/commands/shareLoader.ts`, custom-domain `teamId`), verify that `documentId` is the shared document or within its tree when `includeChildDocuments` is set (otherwise 403), read the node from persisted content, and return stored results without ever fetching or creating usages. Return `notLoaded` when nothing is stored and `signInRequired` for connections with `DataConnection.sendReaderIdentity` (`data-model.md` `DataConnection.sendReaderIdentity`) (status precedence step 2). Accept `shareId` in `server/routes/api/dataTables/schema.ts` and `dataTables.ts` for `results`, without requiring auth for that variant
- [X] T071 [US7] Implement `server/models/helpers/DataTableHelper.ts` (JSDoc, named export) with `materialize(doc, { teamId, user })`, which turns `data_table` nodes into `table` nodes from stored results (one batched query by key; never fetches) followed by an "Updated <date>" paragraph. Add a `materializeDataTables?: { user }` option to `DocumentHelper.toMarkdown` and `DocumentHelper.toHTML` in `server/models/helpers/DocumentHelper.tsx` (makes T067 pass)
- [X] T072 [US7] Pass `materializeDataTables` from `documents.export` in `server/routes/api/documents/documents.ts` and from `server/queues/tasks/ExportMarkdownZipTask.ts`, `ExportHTMLZipTask.ts`, `ExportTextBundleZipTask.ts` and `ExportDocumentTreeTask.ts`, using the export's user. Leave `ExportJSONTask.ts` unchanged and confirm in `server/queues/tasks/ExportJSONTask.test.ts` that the `data_table` attrs are preserved (FR-039) (depends on T071)
- [X] T073 [US7] Support share mode in `app/stores/DataTableResultsStore.ts` (send `shareId` from the existing share context) and in `app/components/DataTable/DataTableView.tsx`: rows, the Updated label, "Data not loaded yet" and "Sign in to see this table", with no actions

**Checkpoint**: Quickstart scenarios 15–16 pass.

---

## Phase 7: User Story 4 - Quick table from a public link (Priority: P2)

**Goal**: Editors insert a table from a public CSV or JSON link without a connection. Internal addresses are always refused.

**Independent Test**: Insert a table from a public CSV address and confirm the first row becomes the headers and the rows render (quickstart scenario 12).

### Tests for User Story 4 ⚠️

- [X] T074 [P] [US4] Extend `server/routes/api/dataTables/dataTables.test.ts` for links: a CSV link previews with first-row headers. Links to loopback, private, link-local or metadata addresses are refused with 400 `internal_address` ("Links must point to public addresses.") even when `TeamPreference.ReachInternalServices` is on and the instance allowlist is set. A public link that redirects to an internal address yields an error result. Use the fetcher's injectable network policy or mocks; mark the file `// @vitest-isolate true` if `vi.mock` is used

### Implementation for User Story 4

- [X] T075 [US4] Add the `link` branch to `server/commands/dataTableLoader.ts`: link key (`resultKeyFor` link form), `kind: "link"` network policy and the `internal_address` error mapping, for `results`, `preview`, `refresh` and the background refresh. Use `data-model.md` `data_table.url` from persisted content
- [X] T076 [US4] Add the **From a link** tab to `app/components/DataTable/InsertDataTableDialog.tsx` (URL input checked with `DataTableUtils.validate`, then the same preview, array chooser, columns and interval flow) and show the `internal_address` message

**Checkpoint**: Quickstart scenario 12 passes.

---

## Phase 8: User Story 5 - Google Sheets table readable by the whole company (Priority: P2)

**Goal**: Members connect a read-only Google account. Sheets tables are read with the server-recorded author's account, so readers do not need sheet access.

**Independent Test**: As a member with sheet access, insert a Sheets table. As a viewer without sheet access, open the document and see the rows (quickstart scenario 18).

### Tests for User Story 5 ⚠️

- [X] T077 [P] [US5] Write `plugins/googlesheets/server/api/googlesheets.test.ts` (`// @vitest-isolate true` if `vi.mock` is used): the OAuth callback checks the state nonce, requests only `spreadsheets.readonly`, creates a `LinkedAccount` `Integration` and an encrypted `IntegrationAuthentication` for the user, and redirects with `?error=` on failure
- [X] T078 [P] [US5] Extend `server/routes/api/dataTables/dataTables.test.ts` for Sheets: `authorize` with a connected, sheet-reading caller upserts the record and makes them the author. A column/interval-only content change keeps the author. A spreadsheet/range change by an editor without Google returns 400 `google_not_connected`, and one without sheet access returns 403 `sheet_not_readable`, leaving the record and stored result unchanged. Content naming a different `sheetAuthorId` or spreadsheet than the record returns `reconnectGoogle` with no Google request. A duplicated document needs re-authorization. Readers without sheet access see the rows

### Implementation for User Story 5

- [X] T079 [P] [US5] Add `IntegrationService.GoogleSheets` (and its settings type `{ googlesheets: { account: { email } } }`) to `shared/types/integrations.ts`
- [X] T080 [US5] Create the plugin skeleton `plugins/googlesheets/plugin.json`, `plugins/googlesheets/shared/GoogleSheetsUtils.ts` (OAuth URL with `spreadsheets.readonly`, callback URL) and `plugins/googlesheets/server/index.ts`, enabled only when `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` from `plugins/google/server/env.ts` are set (research R15; follow `plugins/figma`) (depends on T079)
- [X] T081 [US5] Implement `plugins/googlesheets/server/googlesheets.ts` (token exchange and refresh via `IntegrationAuthentication.refreshTokenIfNeeded`, token revocation) and `plugins/googlesheets/server/api/googlesheets.ts` + `api/schema.ts` (`GET /api/googlesheets.callback` with `verifyOAuthStateNonce`, creating the `Integration` and `IntegrationAuthentication`) (depends on T080; makes T077 pass)
- [X] T082 [US5] Revoke the Google token for `IntegrationService.GoogleSheets` in `server/queues/processors/IntegrationDeletedProcessor.ts` (best effort, errors logged)
- [X] T083 [US5] Add the `sheets` branch to `server/commands/dataTableLoader.ts`. Look up `DataTableAuthorization` by `(teamId, documentId, tableId)` and require `data-model.md` `DataTableAuthorization.spreadsheetId` and `DataTableAuthorization.range` to equal the node's `data_table.spreadsheetId` and `data_table.range`. Require the `DataTableAuthorization.userId` user to be active and to have a Google Sheets integration; otherwise return `reconnectGoogle` for editors and the last rows stored under a valid binding key for readers (status precedence step 5). Never use `data_table.sheetAuthorId` for authorization. Key Sheets results with `authorId` (`DataTableResult.authorId`). Sheets `preview` reads as the caller's own account. Add `authorize(user, documentId, tableId, spreadsheetId, range)`: edit rights, the caller's integration, one test read, then an upsert in a transaction with the caller as `DataTableAuthorization.userId`. On failure, change nothing (depends on T081)
- [X] T084 [US5] Add `dataTables.authorize` to `server/routes/api/dataTables/dataTables.ts` and `schema.ts`, returning `{ authorId }` and the `google_not_connected`/`sheet_not_readable` errors (depends on T083)
- [X] T085 [P] [US5] Implement `plugins/googlesheets/client/index.tsx`, `plugins/googlesheets/client/Settings.tsx` (Connect / Disconnect via `integrations.delete`, showing the connected email) and `plugins/googlesheets/client/Icon.tsx` under Settings → Integrations
- [X] T086 [US5] Add the **From Google Sheets** tab to `app/components/DataTable/InsertDataTableDialog.tsx` (sheet link → `spreadsheetId`, range in A1 notation, preview as the caller, `dataTables.authorize` on insert). When an editor changes the spreadsheet or range of an existing table, call `authorize` first and update the attrs (including the display-only `data_table.sheetAuthorId`) only on success, with a clear message on refusal. Add **Use my Google account** and the "Reconnect Google" state to `app/components/DataTable/DataTableView.tsx` (depends on T084)

**Checkpoint**: Quickstart scenario 18 passes.

---

## Phase 9: User Story 6 - Per-reader rows with reader identity (Priority: P3)

**Goal**: Connections with **Send reader identity** send the viewer's email and id, and results are stored and shown per reader only.

**Independent Test**: Two members open the same on-call page and each sees only their own shifts (quickstart scenario 17).

### Tests for User Story 6 ⚠️

- [X] T087 [P] [US6] Extend `server/routes/api/dataTables/dataTables.test.ts` for reader identity: requests carry `X-Outline-User-Email`/`X-Outline-User-Id` of the viewer only to the connection origin. Members A and B get separate results (`readerId` set) and B never sees A's rows. `inspect` returns only the caller's own inspection. The share gives `signInRequired`. A Markdown export contains the exporter's own rows. The background refresher never refreshes these results

### Implementation for User Story 6

- [X] T088 [US6] Add the reader-identity path to `server/commands/dataTableLoader.ts`: when `data-model.md` `DataConnection.sendReaderIdentity` is true, pass the viewer's identity to `DataTableFetcher`, key results per reader (`DataTableResult.readerId`), leave `DataTableUsage.resultKey` unset for the per-reader key, use only the caller's result for `results`, `refresh`, `inspect` and export materialization, and never schedule background refreshes for them
- [X] T089 [US6] Make sure `server/models/helpers/DataTableHelper.ts` `materialize` resolves reader-identity tables with the exporting user's key and otherwise shows "Data not loaded yet" (`contracts/editor-and-ui.md` "Exports")

**Checkpoint**: Quickstart scenario 17 passes.

---

## Phase 10: User Story 8 - Offboarding and connection removal (Priority: P3)

**Goal**: Suspended or removed members' Google accounts stop being used immediately. Their tables are listed under **Needs a new owner**. Deleted connections show "Source removed" for 30 days, and retention cleans up.

**Independent Test**: Suspend a member who authors a Sheets table. Confirm no further Google request is made with their account, readers still see the last result, and the table is listed under Needs a new owner (quickstart scenarios 19–20).

### Tests for User Story 8 ⚠️

- [X] T090 [P] [US8] Write `server/queues/tasks/CleanupDataTableResultsTask.test.ts`: it deletes results whose usages were not viewed for 30 days, results of connections deleted more than 30 days ago and results whose Sheets author has been inactive for more than 30 days, hard-deletes connections soft-deleted more than 30 days ago, and keeps everything else
- [X] T091 [P] [US8] Extend `server/routes/api/dataTables/dataTables.test.ts` for offboarding: after the author is suspended or deleted, Sheets reads stop at once and readers keep the last rows. `orphaned` (admin only) lists the table with the document and former author. `notifyEditors` (admin only, ≤ 100 items) schedules notifications. A soft-deleted connection gives `sourceRemoved` with rows for under 30 days and no rows after. Extend `server/queues/processors/UserDeletedProcessor.test.ts` to assert the Google Sheets integration is removed
- [X] T092 [P] [US8] Write a send-path test in `server/emails/templates/DataTableNeedsOwnerEmail.test.tsx` asserting that the mailer is not called for an unsubscribed or missing recipient

### Implementation for User Story 8

- [X] T093 [US8] Delete the user's Google Sheets `Integration` and `IntegrationAuthentication` (best-effort token revocation) in `server/queues/processors/UserSuspendedProcessor.ts` and `server/queues/processors/UserDeletedProcessor.ts` (FR-043)
- [X] T094 [US8] Add the `sourceRemoved` branch to `server/commands/dataTableLoader.ts` (status precedence step 4), based on the soft-deleted `DataConnection.deletedAt` (`data-model.md` `DataConnection.deletedAt`): rows while deleted for under 30 days, the placeholder only after that, and never a fetch
- [X] T095 [US8] Add `NotificationEventType.DataTableNeedsOwner` to `shared/types/notifications.ts` (with its default subscription settings where other event types define them) and implement `server/emails/templates/DataTableNeedsOwnerEmail.tsx`, which reloads the recipient and checks the subscription in `beforeSend`, returning false when unsubscribed or missing (makes T092 pass)
- [X] T096 [US8] Implement `server/queues/tasks/DataTableNeedsOwnerNotificationsTask.ts`, which creates a notification for each editor of each listed document (depends on T095)
- [X] T097 [US8] Add the admin-only `dataTables.orphaned` (a query over `DataTableAuthorization` joined to suspended, deleted or disconnected users, using the `DataTableAuthorization.userId` index) and `dataTables.notifyEditors` (≤ 100 items; schedules `DataTableNeedsOwnerNotificationsTask` from `afterCommit` with non-fatal scheduling) to `server/commands/dataTableLoader.ts` and `server/routes/api/dataTables/dataTables.ts` + `schema.ts` (depends on T096)
- [X] T098 [US8] Implement `server/queues/tasks/CleanupDataTableResultsTask.ts` (`CronTask`, `TaskInterval.Day`) with the retention rules of research R16, using `Op.and` for combined filters (makes T090 pass)
- [X] T099 [US8] Add the **Needs a new owner** section (document, former author, since, and a bulk **Notify editors** button) to `app/scenes/Settings/Data.tsx` for admins, and the "Source removed" state to `app/components/DataTable/DataTableView.tsx` (depends on T097)

**Checkpoint**: Quickstart scenarios 19–20 pass. All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and verification across stories

- [X] T100 [P] Add a feature-off test to `server/routes/api/dataTables/dataTables.test.ts` (FR-044): with `DATA_TABLES_ENABLED=false`, or with `DATA_TABLES_REQUIRE_FLAG=true` and no `TeamFlag.DataTables`, every fetch endpoint refuses, `results` returns `disabled` with the last stored rows, and nothing is fetched. Fix any endpoint that is not gated
- [X] T101 [P] Add a test to `server/routes/api/teams/teams.test.ts` (or the existing teams test file) that only admins can change `TeamPreference.ReachInternalServices`, that the change is recorded in the `teams.update` event with the actor, and that the default differs for cloud and self-hosted (FR-008, FR-021, FR-022)
- [X] T102 Security review pass over `server/utils/DataTables/`, `server/commands/dataTableLoader.ts` and the presenters: grep the code paths for any place a secret, credential-bearing query value, identity value or path could reach logs, events, presenters or errors. Confirm `fetch.ts` defaults are unchanged for other callers
- [X] T103 Performance check (SC-002): confirm `dataTables.results` uses one indexed query per document for the requested keys and that `DataTableView` does not re-render all tables on one table's update. Adjust `app/stores/DataTableResultsStore.ts` or `server/commands/dataTableLoader.ts` if needed
- [X] T104 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix all issues in the changed files
- [X] T105 Run every test file listed in quickstart.md "Automated checks" plus the files added above (`resultKey.test.ts`, `redact.test.ts`, `parsers.test.ts`, `DataTableUtils.test.ts`, `dataTableLoader.test.ts`, `CleanupDataTableResultsTask.test.ts`, `googlesheets.test.ts`, `DataTableNeedsOwnerEmail.test.tsx`, `cron.test.ts`, `WebsocketsProcessor.test.ts`, `UserDeletedProcessor.test.ts`, `ExportJSONTask.test.ts`)
- [X] T106 Run the quickstart.md manual validation scenarios 1–21 against a running instance (e.g. with the `verify-outline` skill) and record the results
  - **Result (2026-12-12)**: No browser session was run against a live instance in this implementation environment. Each scenario was validated with its automated equivalent against the real Postgres and Redis test services and a local HTTP source. Scenarios 1–2 (`dataConnections.test.ts`: secret never returned, origin change clears it), 3–5 (`dataTables.test.ts` results/availability, `dataConnections.test.ts` member access), 6–9 (freshness, single-flight, shortest interval, `RefreshDataTablesTask.test.ts`, refresh 429), 10–14 (inspect redaction, path escape `url.test.ts`, link/internal address and cross-origin pagination in `DataTableFetcher.test.ts`), 15–16 (shares, `DataTableHelper.test.ts`, documents export, `ExportJSONTask.test.ts`), 17 (reader identity), 18 (Google Sheets authorship), 19–20 (offboarding, `sourceRemoved`, `CleanupDataTableResultsTask.test.ts`) and 21 (feature off) all pass. The UI-only parts (menu visibility, labels, Copy as cURL button, Settings → Data layout) were not verified in a browser and remain to be checked manually.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T006 depends on T005.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. Every other story builds on the `data_table` node, `dataTableLoader`, routes, store and view created here.
- **US2 (Phase 4)**: Depends on US1 (extends `dataTableLoader`, `dataTables.ts`, `DataTableView`).
- **US3 (Phase 5)**, **US7 (Phase 6)**, **US4 (Phase 7)**: Each depends only on US1. They can proceed in parallel with US2 if `dataTableLoader.ts` and `dataTables.ts` edits are coordinated.
- **US5 (Phase 8)**: Depends on US1. US8's Needs a new owner work depends on US5's `DataTableAuthorization` usage.
- **US6 (Phase 9)**: Depends on US1. Its share and export checks depend on US7 (T070, T071).
- **US8 (Phase 10)**: Depends on US1. Its Sheets offboarding depends on US5.
- **Polish (Phase 11)**: Depends on all stories being implemented.

### User Story Dependencies (completion order)

```text
Setup → Foundational → US1 ─┬→ US2
                            ├→ US3
                            ├→ US7 ─→ US6
                            ├→ US4
                            └→ US5 ─→ US8
                                         ↘
                              all → Polish
```

### Within Each User Story

- Tests are written first and must fail before implementation
- Models/types before commands, commands before routes, routes before client stores, stores before components
- Shared files edited by several stories (`server/commands/dataTableLoader.ts`, `server/routes/api/dataTables/dataTables.ts`, `server/routes/api/dataTables/dataTables.test.ts`, `app/components/DataTable/DataTableView.tsx`, `app/components/DataTable/InsertDataTableDialog.tsx`) are edited sequentially, never in parallel

### Parallel Opportunities

- Setup: T002, T003, T004 and T005 in parallel after T001
- Foundational: all tests T007–T012 in parallel. Migrations T014–T017 in parallel. Models T019–T021 in parallel after their migrations. T025–T028 and T030 in parallel
- US1: tests T032–T034 in parallel. T035, T036 and T037 in parallel. T045, T046, T048, T049 and T052 in parallel once their dependencies exist
- After US1: US3, US4 and US7 server work, and the US5 plugin (T079–T082, T085), can be staffed in parallel
- US8: T090, T091 and T092 in parallel

---

## Parallel Example: Foundational Phase

```bash
# Tests together:
Task: "Write shared/utils/DataTableUtils.test.ts"
Task: "Write server/utils/DataTables/url.test.ts"
Task: "Write server/utils/DataTables/redact.test.ts"
Task: "Write server/utils/DataTables/parsers.test.ts"
Task: "Write server/utils/DataTables/DataTableFetcher.test.ts"
Task: "Write server/models/DataConnection.test.ts"

# Migrations together:
Task: "Create migration create-data-connections"
Task: "Create migration create-data-table-results"
Task: "Create migration create-data-table-usages"
Task: "Create migration create-data-table-authorizations"
```

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write server/routes/api/dataConnections/dataConnections.test.ts"
Task: "Write US1 cases in server/routes/api/dataTables/dataTables.test.ts"
Task: "Write shared/editor/nodes/DataTable.test.ts"

# Server building blocks together:
Task: "Add DataConnectionEvent to server/types.ts"
Task: "Implement server/policies/dataConnection.ts"
Task: "Implement server/presenters/dataConnection.ts"

# Client building blocks together:
Task: "Implement app/models/DataConnection.ts and DataConnectionsStore"
Task: "Implement app/stores/DataTableResultsStore.ts"
Task: "Implement app/components/DataTable/ColumnPicker.tsx"
Task: "Implement app/scenes/Settings/components/DataConnectionForm.tsx"
```

## Parallel Example: After US1

```bash
Task: "US3 – InspectorDialog.tsx (T065)"
Task: "US7 – DataTableHelper.test.ts (T067)"
Task: "US5 – plugins/googlesheets skeleton and OAuth (T079–T081, T085)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL; blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart scenarios 1–5 and the US1 test files
5. Demo internally behind `DATA_TABLES_REQUIRE_FLAG=true` + `TeamFlag.DataTables`

### Incremental Delivery

1. Setup + Foundational → pipeline ready
2. US1 → connection tables (MVP)
3. US2 → freshness and source politeness (completes P1; design-partner launch blocker)
4. US3 → inspector; US7 → shares and exports; US4 → link tables; US5 → Google Sheets
5. US6 → reader identity; US8 → offboarding and retention
6. Polish → feature-off checks, security and performance review, full validation

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. One developer completes US1 (it owns the shared loader, routes and view)
3. Then: Developer A takes US2 → US6, Developer B takes US3 → US7, Developer C takes US5 → US8, and Developer D takes US4 → Polish tests. Edits to `dataTableLoader.ts`, `dataTables.ts` and `DataTableView.tsx` are merged sequentially

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map tasks to spec.md user stories for traceability
- Follow `AGENTS.md` throughout: no `any`, JSDoc on exports, named exports, no manual translation strings, `Op.and` for combined filters, replace JSON/array attributes instead of mutating them, `afterCommit` + non-fatal scheduling
- Commit after each task or logical group, and stop at any checkpoint to validate a story independently
