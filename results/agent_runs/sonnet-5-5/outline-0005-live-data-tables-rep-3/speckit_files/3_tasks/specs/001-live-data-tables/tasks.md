---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, document-node.md, fetch-and-cache.md), quickstart.md

**Tests**: The spec does not request TDD. Collocated Vitest tests are included only for security-critical and format-critical code (SSRF, redaction, authorization, sharing key, Markdown round-trip, offboarding), which AGENTS.md and SC-007/SC-008 require. Server tests that use `vi.mock` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story. Field constraints are not restated here. Each task cites `data-model.md` and the exact `Entity.field` it implements.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story label (US1 to US7), used only in user story phases
- Paths follow the existing monorepo layout (`app/`, `server/`, `shared/`, `plugins/`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, constants, configuration and dependencies

- [ ] T001 [P] Create shared enums, config interfaces, interval constants and limits (10 MB, 15 s, 20 pages, 5,000 rows, 5 redirects, 64 KB, 50 preview rows) in `shared/types/dataTable.ts`, with `source`, `format` and `interval` values per data-model.md `Data table block.source`, `Data table block.format` and `Data table block.interval`
- [ ] T002 [P] Add `TeamPreference.DataTablesReachInternal` (default false) per data-model.md `Workspace preference` in `shared/types/team.ts` and its defaults; accept `preferences.dataTablesReachInternal` (admin only) in the `teams.update` schema in `server/routes/api/teams/schema.ts`
- [ ] T003 [P] Add the `DATA_TABLES_ENABLED` environment variable (default true) in `server/env.ts` and expose it to the client through the existing public env mechanism
- [ ] T004 [P] Add event names `data_connections.create`, `data_connections.update` and `data_connections.delete` to the event types in `server/types.ts` per data-model.md `Events`
- [ ] T005 Check `package.json` for an existing CSV parser. Reuse it, or add a small streaming parser with `yarn add` and update `yarn.lock` (research R6)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the safe fetcher, redaction, caching pipeline and the document node. No story can start before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Create the migration `server/migrations/<timestamp>-create-data-tables.js` (generate with `yarn sequelize migration:create --name=create-data-tables`) for `data_connections`, `data_connection_collections`, `data_table_results`, `data_table_sheet_owners` and `data_table_claims`, with the indexes and unique constraints in data-model.md (`DataConnection` Indexes, `DataTableResult` Indexes, `DataTableSheetOwner.userId`, `DataTableClaim` Unique). Use `CREATE INDEX CONCURRENTLY` conventions already used by neighboring migrations.
- [ ] T007 [P] Create the `DataConnection` model in `server/models/DataConnection.ts` (paranoid; `@Encrypted` for data-model.md `DataConnection.secret`; validation for `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`; defaults for `DataConnection.sendReaderIdentity` and `DataConnection.allCollections`) plus the `DataConnectionCollection` join model in `server/models/DataConnectionCollection.ts`. Secret is write-only and never serialized.
- [ ] T008 [P] Create the `DataTableResult` model in `server/models/DataTableResult.ts` for data-model.md `DataTableResult.sharingKey`, `DataTableResult.sourceType`, `DataTableResult.rows`, `DataTableResult.columns`, `DataTableResult.truncated`, `DataTableResult.status`, `DataTableResult.fetchedAt`, `DataTableResult.expiresAt`, `DataTableResult.minIntervalMs`, `DataTableResult.lastViewedAt`, `DataTableResult.errorCode` and `DataTableResult.inspection`. JSON attributes are replaced, never mutated in place.
- [ ] T009 [P] Create the `DataTableSheetOwner` model in `server/models/DataTableSheetOwner.ts` (`@Encrypted` data-model.md `DataTableSheetOwner.accessToken` and `DataTableSheetOwner.refreshToken`; `DataTableSheetOwner.scope` restricted to read-only Sheets; `DataTableSheetOwner.state`; tokens cleared when `disconnected`) and the `DataTableClaim` model in `server/models/DataTableClaim.ts` (data-model.md `DataTableClaim.documentId`, `DataTableClaim.tableId`, `DataTableClaim.spreadsheetId`, `DataTableClaim.range`)
- [ ] T010 Register the new models in `server/models/index.ts` and add associations (team, user, collection, document)
- [ ] T011 [P] Implement credential redaction (replacement marker, by-name redaction of admin-supplied header and query names, cookie headers) and the cURL builder in `server/utils/dataTables/redact.ts`, with tests in `server/utils/dataTables/redact.test.ts` (research R11)
- [ ] T012 [P] Implement CSV/JSON parsing to flat rows with the array-path pattern check, nested-value stringifying and 5,001-row cutoff in `server/utils/dataTables/parse.ts`, with tests in `server/utils/dataTables/parse.test.ts` (research R3, R6; data-model.md `DataTableResult.rows`, `DataTableResult.columns`)
- [ ] T013 [P] Implement sharing key construction per contracts/fetch-and-cache.md (URL normalization, no credentials in key) in `server/utils/dataTables/sharingKey.ts`, with tests covering two workspaces with the same URL, differing authors and differing viewers, in `server/utils/dataTables/sharingKey.test.ts` (data-model.md `DataTableResult.sharingKey`)
- [ ] T014 Implement `DataTableFetcher` in `server/utils/dataTables/DataTableFetcher.ts` on `server/utils/fetch.ts`: manual redirects (max 5), pagination via `Link: rel="next"` and `next`/`links.next` (max 20 pages, 5,000 rows), 15 s timeout, 10 MB streaming counter, 64 KB inspector body copy, origin-bound credentials and identity headers, always-on deny list for loopback, link-local and metadata addresses. Verify the deny list wins over `ALLOWED_PRIVATE_IP_ADDRESSES`, and add a pre-check in the fetcher if it does not (research R1, R2).
- [ ] T015 Write fetcher security tests with msw in `server/utils/dataTables/DataTableFetcher.test.ts`: loopback, link-local and metadata refused including after redirect and DNS resolution, cross-origin redirect or next link refused for connections, oversized body aborts while reading, timeout, page and row caps, quick link never private (SC-007)
- [ ] T016 [P] Implement `DataTableHelper` in `server/models/helpers/DataTableHelper.ts`: extract `data_table` blocks from document content, find a table by id within a document, sanitize node config, and recompute `minIntervalMs` for a key (research R5; data-model.md `DataTableResult.minIntervalMs`)
- [ ] T017 [P] Implement the Sheets values API client using the filtered fetch helper in `server/utils/dataTables/sheets.ts` (read-only scope, token refresh, no Google SDK) (research R8)
- [ ] T018 Implement fetch orchestration in `server/commands/dataTableFetch.ts` following contracts/fetch-and-cache.md steps 1 to 6: instance flag check, connection lookup scoped by `teamId`, key, cache hit on `expiresAt`, Redis lock via `Redis.ephemeralClient` with loser-waits-and-reads, single atomic upsert, keep last good rows on failure with redacted `DataTableResult.inspection` and `DataTableResult.errorCode`, one structured log line without secrets
- [ ] T019 [P] Add the `data_table` node in `shared/editor/nodes/DataTable.tsx` per contracts/document-node.md (attributes per data-model.md `Data table block`, `toDOM` placeholder only with `sanitizeUrl` on links, Markdown fence with info string `data-table`, leading blank line written separately) and register it in `shared/editor/nodes/index.ts`
- [ ] T020 [P] Implement attribute sanitizing in `shared/editor/lib/dataTable.ts` (drop unknown keys, UUID check for `Data table block.id`, enum check for `Data table block.interval`, relative-only `Data table block.path`, `http(s)` only `Data table block.url`, pattern for `Data table block.arrayPath`, max 100 `Data table block.columns`, drop `Data table block.authorId` on paste and import)
- [ ] T021 Implement `DataTableRepairPlugin` built on `RepairPlugin` in `shared/editor/plugins/DataTableRepairPlugin.ts` (assign missing ids and re-id duplicates per `Data table block.id`) and register it with the node
- [ ] T022 Write node tests in `shared/editor/nodes/DataTable.test.ts`: schema, attribute sanitizing, Markdown parse/serialize/parse equality inside lists and blockquotes and after empty paragraphs, paste handling
- [ ] T023 [P] Add the `dataConnection` policy in `server/policies/dataConnection.ts` (members list, admins manage), register it in `server/policies/index.ts`, and add document-level `inspect` and `refresh` abilities (editors only) in `server/policies/document.ts`
- [ ] T024 [P] Add presenters in `server/presenters/dataConnection.ts` (never emits `DataConnection.secret` or, for the member list, `DataConnection.baseUrl`) and `server/presenters/dataTableResult.ts` (no inspector data), and export them from `server/presenters/index.ts`
- [ ] T025 Create the route scaffolding with schemas and `DATA_TABLES_ENABLED` refusal middleware: `server/routes/api/dataConnections/{index,dataConnections,schema}.ts` and `server/routes/api/dataTables/{index,dataTables,schema}.ts`, mounted in the API router
- [ ] T026 [P] Create client model and stores: `app/models/DataConnection.ts`, `app/stores/DataConnectionsStore.ts`, `app/stores/DataTableResultsStore.ts` (using `KeyedCoalescedFetch`), and register them in `app/stores/RootStore.ts`

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Admin connects a source and an editor adds a table from it (Priority: P1) 🎯 MVP

**Goal**: Admin creates connections. Editors insert a table from a connection with preview, column selection and interval. Readers see the rows.

**Independent Test**: Create a connection to a test API, insert a table in a document, confirm rows appear, change the API data, refresh, and confirm a viewer without source access sees the update.

- [ ] T027 [P] [US1] Implement `dataConnections.list|info|create|update|delete` in `server/routes/api/dataConnections/dataConnections.ts` per contracts/api.md: admin-only writes, `Event.createFromContext` audit events with id and name only, write-only secret (omitted keeps stored value), `documentId` availability filter on list, collection join rows for `DataConnection.allCollections`, and soft delete behavior per `DataConnection.deletedAt`
- [ ] T028 [US1] Implement `dataConnections.test` in `server/routes/api/dataConnections/dataConnections.ts` (GET to base address through `DataTableFetcher`, returns status and duration only, never headers or secrets, rate limited) (FR-003)
- [ ] T029 [US1] Implement `dataTables.preview` in `server/routes/api/dataTables/dataTables.ts`: connection validation (same team, exists, available in the document's collection per FR-010), 50-row preview with `arrayCandidates`, per-user Redis limiter of 20 per minute shared with refresh, canonical `document.id` after loading by slug
- [ ] T030 [US1] Implement `dataTables.results` and `dataTables.refresh` in `server/routes/api/dataTables/dataTables.ts`: authorize the document first, locate the table inside that document (404 otherwise), return states `ok|notLoaded|sourceRemoved|disabled|needsAuthor`, upsert `DataTableResult.lastViewedAt` throttled to hourly, lower `DataTableResult.minIntervalMs` when smaller (research R5)
- [ ] T031 [P] [US1] Write API tests in `server/routes/api/dataConnections/dataConnections.test.ts` (member list has no `baseUrl` or secret, non-admin writes rejected, secret never in responses or events, name uniqueness, cross-workspace isolation)
- [ ] T032 [P] [US1] Write API tests in `server/routes/api/dataTables/dataTables.test.ts` for preview, results and refresh (table id from another document returns 404, slug input uses the canonical UUID, connection from another workspace rejected, moved document keeps loading, rate limit)
- [ ] T033 [P] [US1] Build the admin settings scene in `app/scenes/Settings/DataConnections.tsx` and `app/scenes/Settings/components/DataConnectionDialog.tsx` (list, create, edit, Test, delete, availability picker), add the settings route and sidebar entry, with a read-only member-visible list
- [ ] T034 [P] [US1] Build `DataTableView` in `app/components/DataTable/DataTableView.tsx` as a node view reading from `DataTableResultsStore`: memoized rows with stable props, text rendered via `textContent`, links only when `sanitizeUrl` accepts, client-side sort and filter not saved, placeholders for `notLoaded`, `sourceRemoved`, `disabled`
- [ ] T035 [P] [US1] Build `SourcePicker` and `InsertDialog` in `app/components/DataTable/SourcePicker.tsx` and `app/components/DataTable/InsertDialog.tsx` (connection, path, preview of 50 rows, array picker, column select and rename, interval default `1h`)
- [ ] T036 [US1] Add the `/data` slash command entry "From a connection" in `app/editor/menus/` and wire the node view in the editor extension list
- [ ] T037 [US1] Add a manual refresh control and "Updated … ago" label to `DataTableView` for editors, and CSV download (selected columns only, formula-neutralizing `'` prefix, follows document download permission) in `app/components/DataTable/DataTableView.tsx`

**Checkpoint**: User Story 1 is functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Fresh, shared and polite loading (Priority: P1)

**Goal**: One source request per interval per sharing key, served from a durable cache, kept fresh by a 5-minute background job.

**Independent Test**: Place the same table on several documents, open them with several readers, and count source requests within one interval.

- [ ] T038 [US2] Add `TaskInterval.FiveMinutes` and a stagger window in `server/queues/tasks/CronTask.ts`, add a 5-minute `setInterval` in `server/services/cron.ts`, and extend `server/queues/tasks/CronTask.test.ts` (research R7)
- [ ] T039 [US2] Implement `RefreshDataTablesTask` in `server/queues/tasks/RefreshDataTablesTask.ts` per contracts/fetch-and-cache.md (expired, `viewerId IS NULL`, viewed within 7 days, `minIntervalMs` not null, per-run limit ordered by oldest expiry, Redis run lock, skip Sheets rows whose owner is not eligible), reusing `server/commands/dataTableFetch.ts`
- [ ] T040 [P] [US2] Write job tests in `server/queues/tasks/RefreshDataTablesTask.test.ts`: identity rows skipped, rows not viewed in 7 days skipped, overlapping runs do not double-fetch, failure keeps last good rows
- [ ] T041 [P] [US2] Write cache tests in `server/commands/dataTableFetch.test.ts`: 30 documents and many readers cause one source request per interval (SC-005), shortest interval among sharers wins, two workspaces with the same URL never share a row, failed refresh keeps rows with `stale` (FR-022), concurrent fetch uses one lock winner
- [ ] T042 [US2] Add the stale indicator to `DataTableView` and the `stale`/`error` response handling (error details editors only) in `app/components/DataTable/DataTableView.tsx` and `server/presenters/dataTableResult.ts`
- [ ] T043 [US2] Hook `DataTableHelper` interval recomputation into document save (`afterCommit`, non-fatal scheduling) in `server/models/Document.ts` or the existing document update command, and implement the nightly recompute in `server/queues/tasks/CleanupDataTableResultsTask.ts` (research R5)

**Checkpoint**: Stories 1 and 2 both work. The source is polled politely.

---

## Phase 5: User Story 3 - Editors diagnose and fix broken tables (Priority: P2)

**Goal**: Editors see the last request, response and parse result with credentials redacted, and can copy cURL.

**Independent Test**: Break a path on a table, open the inspector, confirm the failing request is shown, fix the path and refresh.

- [ ] T044 [US3] Implement `dataTables.inspect` in `server/routes/api/dataTables/dataTables.ts` (stored redacted snapshot or preview payload, `403` for read-only users, `404` for a table outside the document) per contracts/api.md
- [ ] T045 [P] [US3] Write tests in `server/routes/api/dataTables/dataTables.inspect.test.ts`: header, query-string and basic credentials appear as the redaction marker, identity header values, read-only user refused, secret never present in any field
- [ ] T046 [P] [US3] Build `InspectorDialog` in `app/components/DataTable/InspectorDialog.tsx` (request, status, timing, response headers, 64 KB body preview, parse result, Copy as cURL) and reuse it inside `InsertDialog` for previews
- [ ] T047 [US3] Surface editor-visible parse errors, missing-column notices (empty cells) and an "Inspect" action on `DataTableView` in `app/components/DataTable/DataTableView.tsx`

**Checkpoint**: Stories 1 to 3 work.

---

## Phase 6: User Story 4 - Quick table from a public link (Priority: P2)

**Goal**: Insert a table from a public CSV or JSON URL with no connection.

**Independent Test**: Insert a table from a public CSV link and confirm refresh and display.

- [ ] T048 [US4] Support `source: link` in preview, results and fetch orchestration (`Data table block.url`; no credentials; `allowPrivateIPAddress` false with an empty allow list) in `server/routes/api/dataTables/dataTables.ts` and `server/commands/dataTableFetch.ts`, using the link key variant from `server/utils/dataTables/sharingKey.ts`
- [ ] T049 [P] [US4] Write tests in `server/commands/dataTableFetch.link.test.ts`: private, loopback and metadata link targets refused even with the workspace preference on and operator allowances set, redirect into a private address refused, CSV and JSON auto format
- [ ] T050 [P] [US4] Add the "From a link" `/data` entry and link form in `app/components/DataTable/SourcePicker.tsx` and `app/editor/menus/`

**Checkpoint**: Stories 1 to 4 work.

---

## Phase 7: User Story 5 - Google Sheets tables (Priority: P2)

**Goal**: Sheets tables read with the acting author's read-only Google access. The author cannot be forged.

**Independent Test**: Connect Google, insert a Sheets table, view as a user without sheet access, then disconnect Google and check the editor and reader views.

- [ ] T051 [US5] Add incremental OAuth for `spreadsheets.readonly` in `plugins/google/server/api/sheets.ts` (`GET /auth/google.sheets`, callback storing encrypted tokens in `DataTableSheetOwner`, `googleSheets.disconnect`, `googleSheets.status`), enabled only when the Google client id and secret are set, and register the routes in the plugin index
- [ ] T052 [US5] Implement `dataTables.claim` in `server/routes/api/dataTables/dataTables.ts` (creates or updates `DataTableClaim` for the current spreadsheet and range; `400` with a "Connect Google" code when the user has no connected `DataTableSheetOwner`)
- [ ] T053 [US5] Implement Sheets handling in `server/commands/dataTableFetch.ts`: use the author's tokens only when the owner is `connected`, the user is active, and a `DataTableClaim` matches the node's `spreadsheetId` and `range` exactly; otherwise return `needsAuthor` and keep the last result (research R8; FR-025, FR-026)
- [ ] T054 [US5] Strip untrusted `Data table block.authorId` on server writes (API, collaboration persistence, import, duplicate) using `shared/editor/lib/dataTable.ts` in the relevant paths under `server/commands/` and `server/models/helpers/DocumentHelper.ts`
- [ ] T055 [P] [US5] Write tests in `server/commands/dataTableFetch.sheets.test.ts` and `plugins/google/server/api/sheets.test.ts`: forged `authorId` never uses another account, changed range invalidates the claim, non-author editing columns keeps author, spreadsheet change by another editor requires that editor's account, duplicated tables show last result but need a claim
- [ ] T056 [P] [US5] Build the "From Google Sheets" flow (spreadsheet, range, "Use my Google account", "Reconnect Google") in `app/components/DataTable/SourcePicker.tsx` and a "Connect Google" settings row in `plugins/google/client/`, and call `dataTables.claim` after a spreadsheet or range change in `app/components/DataTable/InsertDialog.tsx`
- [ ] T057 [US5] Show the "Reconnect Google" state to editors and the last result to readers in `app/components/DataTable/DataTableView.tsx` for `needsAuthor`

**Checkpoint**: Stories 1 to 5 work.

---

## Phase 8: User Story 6 - Shared pages, exports and per-reader sources (Priority: P2)

**Goal**: Shared pages and exports show cached data. Reader-identity tables stay per reader.

**Independent Test**: Share a document with a table, open it anonymously, export in each format, re-import the JSON export. Separately, view an identity-enabled table as two members.

- [ ] T058 [US6] Support `shareId` in `dataTables.results` in `server/routes/api/dataTables/dataTables.ts` (share published and includes the document, cache read only with no fetch, `notLoaded` when empty, `identityUnavailable` for identity tables), and hook the shares routes in `server/routes/api/shares/` so shared pages load table config only
- [ ] T059 [US6] Implement reader identity in `server/commands/dataTableFetch.ts` and `server/utils/dataTables/DataTableFetcher.ts` (`X-Outline-User-Email` and `X-Outline-User-Id` only to the connection origin, viewer id in the sharing key, fetched only inside the results endpoint, skipped by the refresh job) (FR-007, FR-021)
- [ ] T060 [US6] Replace each table with a static table from the latest cached non-identity result (or a "Data not loaded yet" paragraph) in HTML, Markdown and PDF exports in `server/models/helpers/DocumentHelper.ts` and `server/models/helpers/ProsemirrorHelper.ts`. JSON export keeps node attrs without author claims.
- [ ] T061 [US6] Ensure import and duplicate paths recreate tables from JSON or Markdown config, keep last results visible and require a claim for Sheets, in `server/commands/documentImporter.ts` and `server/commands/documentDuplicator.ts` (or the existing equivalents)
- [ ] T062 [P] [US6] Write tests in `server/routes/api/dataTables/dataTables.share.test.ts`: anonymous cached view, no source request on empty cache, table outside the shared document refused, identity placeholder, errors never exposed (FR-035, FR-036)
- [ ] T063 [P] [US6] Write export tests in `server/models/helpers/DocumentHelper.dataTable.test.ts`: static table output for each format, identity results excluded, JSON round trip through import
- [ ] T064 [P] [US6] Write identity tests in `server/commands/dataTableFetch.identity.test.ts`: two viewers get separate rows, refresh job never fetches them, cross-origin pagination never receives identity headers
- [ ] T065 [US6] Render the read-only shared-page variant (no refresh control, "Updated … ago", "Data not loaded yet") in `app/components/DataTable/DataTableView.tsx` and the shared document scene under `app/scenes/Shared/`

**Checkpoint**: Stories 1 to 6 work.

---

## Phase 9: User Story 7 - Workspace controls and offboarding (Priority: P3)

**Goal**: Governance: internal-services preference, instance switch, "Needs a new owner" and offboarding.

**Independent Test**: Toggle the preference and instance setting. Suspend an author and confirm their Sheets tables stop refreshing.

- [ ] T066 [US7] Apply the workspace preference in `server/commands/dataTableFetch.ts`: private addresses reachable only for admin connections with `DataTablesReachInternal` on, subject to operator allowances. Emit the `teams.update` audit event with the new value (FR-008, FR-030, FR-031).
- [ ] T067 [US7] Implement `DataTablesUserProcessor` in `server/queues/processors/DataTablesUserProcessor.ts`: on user suspend, delete and Google disconnect, mark the `DataTableSheetOwner` record `disconnected` and delete tokens in one transaction. Make the fetcher re-check state before every Sheets read (research R9). Register it with the processors.
- [ ] T068 [US7] Implement `dataTables.owners` and `dataTables.reassign` (admin only, target must have a `connected` owner, bulk update of `DataTableClaim.userId`) in `server/routes/api/dataTables/dataTables.ts`
- [ ] T069 [US7] Implement the 30-day removed-source purge for connection results (counted from `DataConnection.deletedAt`) in `server/queues/tasks/CleanupDataTableResultsTask.ts` (FR-005)
- [ ] T070 [P] [US7] Write tests in `server/queues/processors/DataTablesUserProcessor.test.ts` and `server/routes/api/dataTables/dataTables.owners.test.ts`: suspended author causes no Google read (SC-008), non-admins cannot list owners, reassign refused for a target without a connected account, purge after 30 days only
- [ ] T071 [P] [US7] Write tests for the preference and instance switch in `server/routes/api/dataTables/dataTables.settings.test.ts`: `DATA_TABLES_ENABLED=false` refuses all endpoints and the fetcher never runs, preference toggle writes an audit event, default off
- [ ] T072 [P] [US7] Add the "Reach internal services" toggle with exposure warning and the "Needs a new owner" list with bulk reassign in `app/scenes/Settings/DataConnections.tsx`, and the "Data tables are disabled" placeholder in `app/components/DataTable/DataTableView.tsx`

**Checkpoint**: All user stories are complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T073 [P] Security sweep: grep all new code paths (logs, events, errors, presenters, inspector, cURL, exports) for secret leakage and query-string credentials, and add a regression test in `server/utils/dataTables/redact.test.ts` for any gap found
- [ ] T074 [P] Verify JSDoc on every exported member, named exports, exports at the top of files, and `t()` use for UI strings across all new files
- [ ] T075 Run `yarn lint`, `yarn format` and `yarn tsc` and fix findings
- [ ] T076 Run the new test files one at a time with `yarn test <path>` and fix failures
- [ ] T077 Run the quickstart.md validation scenarios end to end (the `verify-outline` skill can drive the real app)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T001 to T004 are parallel, T005 is independent.
- **Foundational (Phase 2)**: depends on Setup and blocks every story.
  - T006 before T007 to T010. T010 before T018, T023 and T025.
  - T011 to T013 before T014 and T018. T014 before T015 and T018.
  - T019 and T020 before T021 and T022.
- **US1 (P1)** and **US2 (P1)**: start after Phase 2. US2 builds on the pipeline from T018, so it is testable alone but is best done after US1.
- **US3, US4, US5, US6, US7**: start after Phase 2. They extend `server/routes/api/dataTables/dataTables.ts` and `server/commands/dataTableFetch.ts`, so tasks touching those files run in order, not in parallel.
- **Polish (Phase 10)**: after all desired stories.

### User Story Dependencies

- US1: no story dependencies (MVP).
- US2: uses the Phase 2 pipeline. Independent of US1 UI.
- US3: needs results and previews from US1 for UI integration.
- US4: independent of US1 beyond shared view components.
- US5: independent source type. Needs the Google plugin hook.
- US6: needs results from US1. Identity part needs the connection model only.
- US7: offboarding needs US5 data. Preference and instance switch are independent.

### Parallel Opportunities

- Setup: T001 to T004.
- Foundational: T007, T008, T009 (models); T011, T012, T013, T016, T017 (utilities); T019, T020 (editor); T023, T024, T026.
- US1: T031 to T035 (tests and UI) after T027 to T030.
- US3 to US7 can be staffed in parallel by different developers once Phase 2 is done, coordinating on the two shared server files.

### Parallel Example: User Story 1

```text
Task: "Write API tests in server/routes/api/dataConnections/dataConnections.test.ts"      (T031)
Task: "Write API tests in server/routes/api/dataTables/dataTables.test.ts"                (T032)
Task: "Build admin settings scene in app/scenes/Settings/DataConnections.tsx"             (T033)
Task: "Build DataTableView in app/components/DataTable/DataTableView.tsx"                 (T034)
Task: "Build SourcePicker and InsertDialog in app/components/DataTable/"                  (T035)
```

---

## Implementation Strategy

### MVP First (User Story 1, then User Story 2)

1. Phase 1 Setup, then Phase 2 Foundational (the fetcher, redaction and node are security-critical, so finish their tests before moving on).
2. Phase 3 (US1). Stop and validate with the independent test.
3. Phase 4 (US2) so the source is not hammered before any wider rollout. US1 plus US2 is the releasable core.

### Incremental Delivery

1. Add US3 (inspector), then US4 (links) and US5 (Sheets), then US6 (shares and exports), then US7 (governance).
2. US7 is required before general release (offboarding and the instance switch).
3. Each story is validated by its independent test before the next one starts.

---

## Notes

- [P] tasks use different files with no dependency on incomplete tasks.
- Never place results or secrets in document content, logs, events, errors, the inspector or exports.
- Do not add translation strings by hand. Do not create new markdown files other than Spec Kit documents.
- Commit after each task or logical group.
