---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, contracts/editor-node.md, quickstart.md

**Tests**: Included. The spec requires isolation, redaction and SSRF rules to be "verified by tests" (SC-007, SC-008, SC-009) and plan.md/quickstart.md list the test files. Tests precede implementation within each story. Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story. Paths follow the monorepo layout in plan.md (`shared/`, `server/`, `plugins/`, `app/`). `data-model.md` is cited as `data-model.md` `Entity.field`; constraints are defined there and not repeated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US8)

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, flags and configuration

- [ ] T001 [P] Create shared enums and DTO interfaces (`SourceType`, `AuthType`, `RefreshInterval`, result `state` union, connection and result DTOs) per contracts/api.md and contracts/editor-node.md in `shared/types/dataTables.ts`
- [ ] T002 [P] Add `DATA_TABLES_ENABLED` (default true) to `server/env.ts` per research R10
- [ ] T003 [P] Add `TeamPreference.DataTables` (default false) and `TeamPreference.DataTablesInternalServices` (default true on self-hosted, ignored on cloud) to `shared/types/team.ts`, and register defaults in the team preference typing used by `server/models/Team.ts` and `app/models/Team.ts`
- [ ] T004 [P] Add `IntegrationService.GoogleSheets` to `shared/types/integrations.ts`
- [ ] T005 [P] Add `TaskInterval.FiveMinutes` to `server/queues/tasks/base/CronTask.ts` and handle it in the cron route in `server/routes/api/cron/`
- [ ] T006 [P] Create credential redaction utility (header, query parameter, basic auth and literal-secret scrubbing, placeholder text, cURL builder from a redacted snapshot) in `shared/utils/dataTableRedaction.ts`, with `shared/utils/dataTableRedaction.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, fetcher, parsers, resolver and node skeleton that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T007 Create migration for `data_connections` in `server/migrations/` (fields per data-model.md `DataConnection.*`, index on `DataConnection.teamId`, case-insensitive unique name per team per data-model.md `DataConnection.name`)
- [ ] T008 Create migration for `data_table_bindings` in `server/migrations/` (fields per data-model.md `DataTableBinding.*`, unique `(documentId, blockId)` per data-model.md `DataTableBinding.blockId`)
- [ ] T009 Create migration for `data_table_results` in `server/migrations/` (fields per data-model.md `DataTableResult.*`, unique `(teamId, cacheKey)`, partial `expiresAt` index per data-model.md `DataTableResult.expiresAt`)
- [ ] T010 [P] Create `DataConnection` model with `@Encrypted` `secret`, soft delete and validations per data-model.md `DataConnection.secret`, `DataConnection.authName`, `DataConnection.username`, `DataConnection.collectionIds`, `DataConnection.deletedAt`, in `server/models/DataConnection.ts`; register in `server/models/index.ts`
- [ ] T011 [P] Create `DataTableBinding` model per data-model.md `DataTableBinding.configHash`, `DataTableBinding.authorId`, `DataTableBinding.lastViewedAt` in `server/models/DataTableBinding.ts`; register in `server/models/index.ts`
- [ ] T012 [P] Create `DataTableResult` model per data-model.md `DataTableResult.rows`, `DataTableResult.status`, `DataTableResult.errorCode`, `DataTableResult.refreshIntervalSeconds`, `DataTableResult.sourceRemovedAt`, with an upsert that replaces rows wholesale and keeps the minimum interval, in `server/models/DataTableResult.ts`; register in `server/models/index.ts`
- [ ] T013 [P] Create `DataTableHelper` (cache key per research R3 using data-model.md `DataTableResult.authContext`, `configHash` computation for `DataTableBinding.configHash`, extraction of `data_table` blocks from document content) in `server/models/helpers/DataTableHelper.ts` with `DataTableHelper.test.ts`
- [ ] T014 [P] Create CSV and JSON parsers (RFC 4180 via the existing `@fast-csv/parse`, dot-path and numeric-index array path, object flattening via `JSON.stringify`, next-page detection from `Link rel="next"`, `next`, `links.next`) in `server/utils/dataTables/parsers.ts` with `parsers.test.ts`
- [ ] T015 Write fetcher tests first: SSRF refusal for private, loopback, link-local and metadata addresses (direct, redirect, pagination), allowlist honored only for connections with the preference on, cross-origin hop drops credentials and reader identity, 5-redirect and 20-page/5,000-row limits, 15 s timeout, 10 MB streaming cap, redaction of the snapshot, in `server/utils/dataTables/DataTableFetcher.test.ts`
- [ ] T016 Implement `DataTableFetcher` on `server/utils/fetch.ts` and `requestFilteringAgent` (manual hops with `redirect: "manual"`, per-origin credential decision, pagination, limits, redacted snapshot with 64 KB body per research R8, user-facing refused-address error per FR-029) in `server/utils/dataTables/DataTableFetcher.ts` (depends on T006, T014, T015)
- [ ] T017 Write resolver tests first: stored result served without fetch, stale-while-revalidate scheduling, inline fetch only for editor reads, share reads never fetch, Redis single-flight per cache key, workspace and auth-context isolation, in `server/utils/dataTables/DataTableResolver.test.ts`
- [ ] T018 Implement `DataTableResolver` (get-or-refresh, `Redis.ephemeralClient` single-flight lock, result states from contracts/api.md, refresh scheduling from `afterCommit` and non-fatal, structured fetch logging and metrics per FR-041) in `server/utils/dataTables/DataTableResolver.ts` (depends on T012, T013, T016, T017)
- [ ] T019 [P] Create the `data_table` node spec (attrs per contracts/editor-node.md, atom, draggable, `toDOM` with sanitized attributes only, JSON round trip) in `shared/editor/nodes/DataTable.ts`; register in `shared/editor/nodes/index.ts` and the editor extension set
- [ ] T020 [P] Create `DataTableIdPlugin` using `RepairPlugin` to assign missing ids and regenerate duplicates in `shared/editor/plugins/DataTableIdPlugin.ts` with a test in `shared/editor/plugins/DataTableIdPlugin.test.ts`
- [ ] T021 [P] Create `shared/editor/nodes/DataTable.test.ts` covering node attrs, `toDOM` and JSON round trip
- [ ] T022 [P] Create `dataConnection` policy (`list` any member, `read`/`update`/`delete`/`test` admin) in `server/policies/dataConnection.ts`; register in `server/policies/index.ts`
- [ ] T023 [P] Create presenters `server/presenters/dataConnection.ts` (never serialize `DataConnection.secret`; `hasSecret` only; limited fields for non-admins) and `server/presenters/dataTableResult.ts` (selected columns only per FR-014); register in `server/presenters/index.ts`
- [ ] T024 Create router shells for `dataConnections` and `dataTables` with feature-flag guard (instance flag and `TeamPreference.DataTables` return 404 when off) in `server/routes/api/dataConnections/index.ts` and `server/routes/api/dataTables/index.ts`; register in `server/routes/api/index.ts` (depends on T002, T003)

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Show live API data from an admin-managed connection (Priority: P1) 🎯 MVP

**Goal**: Admins manage connections; editors insert a connection table with preview, column selection and interval; readers see rows.

**Independent Test**: Admin creates a connection to a test JSON API, editor inserts a table, viewer sees rows (quickstart scenario 1).

### Tests for User Story 1

- [ ] T025 [P] [US1] API tests for `dataConnections.*` (admin-only access, non-admin list limited fields, secret never in responses, replace-only secret update, collection availability filtering in `available`, test endpoint status) in `server/routes/api/dataConnections/dataConnections.test.ts`
- [ ] T026 [P] [US1] API tests for `dataTables.preview`, `dataTables.authorize`, `dataTables.result` (author config hash binding, availability check at authorize, result served only with matching binding, cross-workspace isolation, selected columns only) in `server/routes/api/dataTables/dataTables.test.ts`

### Implementation for User Story 1

- [ ] T027 [P] [US1] Create Zod schemas for connection endpoints in `server/routes/api/dataConnections/schema.ts`
- [ ] T028 [US1] Implement `dataConnections.list|info|create|update|delete|test|available` using `transaction()` and `ctx.event`, replacing `DataConnection.collectionIds` rather than mutating, in `server/routes/api/dataConnections/dataConnections.ts` (depends on T022, T023, T027)
- [ ] T029 [P] [US1] Create Zod schemas for table endpoints in `server/routes/api/dataTables/schema.ts`
- [ ] T030 [US1] Implement `dataTables.preview` (first 50 rows, columns, truncated flag, redacted snapshot) and `dataTables.authorize` (connection availability for the document's collection, binding upsert with `configHash`) in `server/routes/api/dataTables/dataTables.ts` (depends on T018, T029)
- [ ] T031 [US1] Implement `dataTables.result` for documents (document `read` policy, binding and `configHash` check, `needsSetup` state, throttled `DataTableBinding.lastViewedAt` update) in `server/routes/api/dataTables/dataTables.ts` (depends on T030)
- [ ] T032 [P] [US1] Create client model and store `app/models/DataConnection.ts` and `app/stores/DataConnectionsStore.ts`; register in `app/stores/RootStore.ts`
- [ ] T033 [P] [US1] Create Settings → Data scene listing connections, with create/edit dialog (secret write-only, Test button, "Available in" selector, send-reader-identity toggle) in `app/scenes/Settings/Data.tsx` and `app/scenes/Settings/components/DataConnectionDialog.tsx`; add route and sidebar entry in the settings routes and sidebar configuration, gated by the feature flag (non-admins see list only)
- [ ] T034 [P] [US1] Create node view with states loading/ok/error/`needsSetup`/`unavailable`, "Updated … ago" label and column rendering in `app/editor/components/DataTableView.tsx`; wire as the node's view in `shared/editor/nodes/DataTable.ts`
- [ ] T035 [US1] Create insert dialog for "From a connection" (connection picker, path, 50-row preview, column pick and rename, interval selector with 5 min/15 min/1 h/6 h/daily/manual) in `app/editor/components/DataTableInsertDialog.tsx` (depends on T032)
- [ ] T036 [US1] Add slash command `/data` with "From a connection", "From a link", "From Google Sheets" (hidden when feature is off) in `app/editor/menus/block.tsx` (or the slash menu definition used there) and open the insert dialog (depends on T035)
- [ ] T037 [US1] Add team preference toggle surfaces for the rollout flag if applicable and the "Reach internal services" setting (self-hosted only, hidden on cloud) in `app/scenes/Settings/Data.tsx`, persisting via `teams.update` and emitting the audit event per FR-007 (depends on T033)

**Checkpoint**: US1 independently functional

---

## Phase 4: User Story 2 - Fresh, fast, source-friendly loading (Priority: P1)

**Goal**: Shared results, background refresh, Refresh now with limits, pagination cap.

**Independent Test**: Same table on several documents, many readers, source sees one request per interval (quickstart scenario 1).

### Tests for User Story 2

- [ ] T038 [P] [US2] Task tests for `RefreshDataTablesTask` (only expired, viewed within 7 days, non-manual, published/non-deleted/non-archived/non-template documents, valid binding, partition limit) in `server/queues/tasks/RefreshDataTablesTask.test.ts`
- [ ] T039 [P] [US2] API tests for `dataTables.refresh` (editor only, 20/min rate limit, per-source cooldown flag, bypasses freshness) and shared-result behavior across 30 documents (single fetch) in `server/routes/api/dataTables/dataTablesRefresh.test.ts`

### Implementation for User Story 2

- [ ] T040 [US2] Implement `RefreshDataTablesTask` as a `CronTask` at `TaskInterval.FiveMinutes` with partitioning and jitter, recomputing `DataTableResult.refreshIntervalSeconds` from live bindings and sweeping bindings whose block no longer exists, in `server/queues/tasks/RefreshDataTablesTask.ts` (depends on T005, T018)
- [ ] T041 [US2] Implement `dataTables.refresh` with `rateLimiter` (20/min/user), Redis `SET NX EX 60` cooldown per `(teamId, connectionId or host)` and `cooldown` flag in `server/routes/api/dataTables/dataTables.ts` (depends on T031)
- [ ] T042 [P] [US2] Add "Refresh now" and stale/error indicator (editors only) to the node view and block menu in `app/editor/components/DataTableView.tsx`
- [ ] T043 [P] [US2] Show the truncation notice for results over the row limit in `app/editor/components/DataTableView.tsx`

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Debug a broken table with the inspector (Priority: P2)

**Goal**: Editor-only inspector with redacted request/response and cURL.

**Independent Test**: Table with failing path; Inspect shows full redacted detail; fix and refresh (quickstart scenario 2).

### Tests for User Story 3

- [ ] T044 [P] [US3] API tests for `dataTables.inspect` (editor-only, viewers and shares refused, secrets absent in snapshot and cURL for all auth types including query key and basic, literal secret scrubbed from body) in `server/routes/api/dataTables/dataTablesInspect.test.ts`

### Implementation for User Story 3

- [ ] T045 [US3] Implement `dataTables.inspect` (document `update`, saved or preview id, redaction re-applied on read, `curl` string) in `server/routes/api/dataTables/dataTables.ts` (depends on T006, T031)
- [ ] T046 [P] [US3] Create inspector panel (method, URL, headers, status, timing, response headers, 64 KB body, parse result, Copy cURL) in `app/editor/components/DataTableInspector.tsx`
- [ ] T047 [US3] Add Inspect to the node menu and to the insert dialog preview failure state in `app/editor/components/DataTableView.tsx` and `app/editor/components/DataTableInsertDialog.tsx` (depends on T046)

**Checkpoint**: US3 independent

---

## Phase 6: User Story 4 - Quick table from a public link (Priority: P2)

**Goal**: Link-sourced tables with array path selection and strict SSRF policy.

**Independent Test**: Public CSV and JSON `$.items` link; metadata and loopback redirect refused (quickstart scenario 3).

### Tests for User Story 4

- [ ] T048 [P] [US4] API tests for link source (CSV headers, JSON `arrayPath`, refusal of private address directly, via redirect and via pagination, `ALLOWED_PRIVATE_IP_ADDRESSES` ignored for links) in `server/routes/api/dataTables/dataTablesLink.test.ts`

### Implementation for User Story 4

- [ ] T049 [US4] Support `source = link` in preview, authorize, result and the fetcher strict-filter path in `server/routes/api/dataTables/dataTables.ts` and `server/utils/dataTables/DataTableFetcher.ts` (depends on T031)
- [ ] T050 [P] [US4] Add "From a link" mode with array-path input and clear refused-address message to `app/editor/components/DataTableInsertDialog.tsx`

**Checkpoint**: US4 independent

---

## Phase 7: User Story 5 - Google Sheets table (Priority: P2)

**Goal**: Per-member Google authorization, Sheets tables with author rules.

**Independent Test**: Author connects Google; reader without sheet access sees data; disconnect shows "Reconnect Google" for editors (quickstart scenario 4).

### Tests for User Story 5

- [ ] T051 [P] [US5] Plugin tests for `googleSheets.status|disconnect|ranges` and OAuth callback storing encrypted tokens with read-only scope in `plugins/googlesheets/server/api/googleSheets.test.ts`
- [ ] T052 [P] [US5] API tests for author rules (range/columns/interval keep author; spreadsheet change or "Use my Google account" sets caller; client-supplied author ignored; suspended/deleted author refused; reader isolation by `google:<id>` auth context; `needsReconnect` state) in `server/routes/api/dataTables/dataTablesSheets.test.ts`

### Implementation for User Story 5

- [ ] T053 [P] [US5] Create plugin scaffold `plugins/googlesheets/plugin.json`, `plugins/googlesheets/server/index.ts` and `plugins/googlesheets/client/index.tsx` following an existing plugin such as `plugins/google`
- [ ] T054 [US5] Implement OAuth connect/callback (offline access, only `spreadsheets.readonly`, tokens stored via `IntegrationAuthentication` unique per user and service) and `googleSheets.status|disconnect|ranges` in `plugins/googlesheets/server/` (depends on T004, T053)
- [ ] T055 [US5] Implement `GoogleSheetsReader` (Sheets `values.get` through the fetcher with host fixed to `sheets.googleapis.com`, `TokenRefreshCallback`, `auth_expired` mapping) in `server/utils/dataTables/GoogleSheetsReader.ts` (depends on T016)
- [ ] T056 [US5] Support `source = sheets` in preview, authorize (author resolution per FR-032, stored in `DataTableBinding.authorId`) and result (`needsReconnect`, refuse suspended or deleted authors) in `server/routes/api/dataTables/dataTables.ts` (depends on T055)
- [ ] T057 [P] [US5] Create Settings → Integrations → Google Sheets card with connect/disconnect in `plugins/googlesheets/client/Settings.tsx` and register it in `plugins/googlesheets/client/index.tsx`
- [ ] T058 [US5] Add "From Google Sheets" mode (link and range picker, connect prompt), "Use my Google account" menu item and "Reconnect Google" state in `app/editor/components/DataTableInsertDialog.tsx` and `app/editor/components/DataTableView.tsx`

**Checkpoint**: US5 independent

---

## Phase 8: User Story 6 - Shared pages, exports and re-import (Priority: P2)

**Goal**: Share visitors and exports use stored results only; JSON/Markdown round trip.

**Independent Test**: Public share signed out shows rows and label; uncached shows "Data not loaded yet" with no source request; export formats (quickstart scenario 5).

### Tests for User Story 6

- [ ] T059 [P] [US6] API tests for `dataTables.result` with `shareId` (cached shows rows, uncached returns `notLoaded` with zero fetches, no refresh, reader-identity placeholder, document not in share refused) in `server/routes/api/dataTables/dataTablesShare.test.ts`
- [ ] T060 [P] [US6] Markdown and HTML serialization tests (static table, hidden config marker, parse/serialize/parse equality inside lists and blockquotes and after empty paragraphs, reader-identity placeholder) in `shared/editor/nodes/DataTable.test.ts`
- [ ] T061 [P] [US6] Export/import tests (HTML, Markdown, PDF static table from stored result without fetch; JSON export/import keeps config and copies bindings) in `server/models/helpers/DataTableHelper.test.ts`

### Implementation for User Story 6

- [ ] T062 [US6] Support `shareId` in `dataTables.result` through the existing `loadPublicShare` path with no fetch in `server/routes/api/dataTables/dataTables.ts` (depends on T031)
- [ ] T063 [US6] Implement Markdown serializer (opener written separately from leading blank line, hidden comment marker with attrs, static GFM table) and parser restoring the block in `shared/editor/nodes/DataTable.ts` (depends on T019)
- [ ] T064 [US6] Resolve stored results for HTML/PDF/Markdown exports and placeholder for reader-identity tables in `server/models/helpers/DocumentHelper.tsx` and `server/models/helpers/ProsemirrorHelper.tsx` (depends on T013)
- [ ] T065 [US6] Copy bindings on JSON import in the import path under `server/commands/` and `server/queues/tasks/` import tasks, re-checking connection availability for restricted collections (depends on T011)
- [ ] T066 [P] [US6] Render the share variant (label, no menu, `notLoaded` state) in `app/editor/components/DataTableView.tsx` and pass `shareId` from the shared document context
- [ ] T067 [US6] Implement `dataTables.download` (document `download` policy, CSV of displayed columns only) in `server/routes/api/dataTables/dataTables.ts` and add local sort/filter and Download CSV to `app/editor/components/DataTableView.tsx`

**Checkpoint**: US6 independent

---

## Phase 9: User Story 7 - Tables survive document operations (Priority: P3)

**Goal**: Moves, duplicates, templates, history work; pasted blocks cannot gain access.

**Independent Test**: Move doc outside availability still loads; paste into restricted collection shows "needs setup" (quickstart scenario 6).

### Tests for User Story 7

- [ ] T068 [P] [US7] Tests that a move leaves bindings untouched, duplicate and template instantiation copy bindings (availability re-checked for restricted targets), revision restore keeps loading, pasted block with new id returns `needsSetup` and cannot read a restricted connection, in `server/routes/api/dataTables/dataTablesOperations.test.ts`

### Implementation for User Story 7

- [ ] T069 [US7] Copy bindings in document duplication and template instantiation in `server/commands/documentDuplicator.ts` and the template creation command, using the transaction (depends on T011, T013)
- [ ] T070 [US7] Ensure `DataTableIdPlugin` mints a new id on paste and keeps ids on duplication/revision flows, and that templates show configuration without fetching, in `shared/editor/plugins/DataTableIdPlugin.ts` and `server/utils/dataTables/DataTableResolver.ts`
- [ ] T071 [US7] Add "Needs setup" re-authorize action in `app/editor/components/DataTableView.tsx` calling `dataTables.authorize`

**Checkpoint**: US7 independent

---

## Phase 10: User Story 8 - Offboarding and source removal (Priority: P3)

**Goal**: Stop reads on suspension/removal, bulk reassign, "Source removed" placeholder.

**Independent Test**: Suspend an author; no further reads; admin reassigns in bulk (quickstart scenario 4).

### Tests for User Story 8

- [ ] T072 [P] [US8] Processor tests (`user.suspend` and `user.delete` delete Google Sheets authentication; resolver refuses such authors) in `server/queues/processors/DataTableOffboardingProcessor.test.ts`
- [ ] T073 [P] [US8] API tests for `dataTables.needsOwner` and `dataTables.reassign` (admin only, target must have Google connected, transactional update, audit event) in `server/routes/api/dataTables/dataTablesOwners.test.ts`
- [ ] T074 [P] [US8] Tests for connection deletion (sets `DataTableResult.sourceRemovedAt`, `sourceRemoved` state, no fetches, rows purged after 30 days by the refresh task) in `server/routes/api/dataConnections/dataConnectionsDelete.test.ts`

### Implementation for User Story 8

- [ ] T075 [US8] Implement `DataTableOffboardingProcessor` in `server/queues/processors/DataTableOffboardingProcessor.ts`
- [ ] T076 [US8] Implement `dataTables.needsOwner` and `dataTables.reassign` in `server/routes/api/dataTables/dataTables.ts`
- [ ] T077 [US8] On connection delete mark results' `sourceRemovedAt`, and add the 30-day purge to `server/queues/tasks/RefreshDataTablesTask.ts` (depends on T028, T040)
- [ ] T078 [P] [US8] Add "Needs a new owner" tab with bulk reassign to `app/scenes/Settings/Data.tsx`
- [ ] T079 [P] [US8] Add "Source removed" state to `app/editor/components/DataTableView.tsx`

**Checkpoint**: All user stories functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T080 [P] Add audit events `dataConnections.create|update|delete` and team preference change to the event types and `server/queues/processors/` webhook/event handling without secrets
- [ ] T081 [P] Add JSDoc to all exported functions and classes introduced, and verify no `any` or unjustified type assertions across new files
- [ ] T082 [P] Add observability counters and p95 fetch histogram in `server/utils/dataTables/DataTableFetcher.ts` via the existing metrics module
- [ ] T083 Add a cross-feature isolation test matrix (workspace, Google author, reader identity; secret never present in any response, event or log) in `server/routes/api/dataTables/dataTablesIsolation.test.ts`
- [ ] T084 Run `yarn db:migrate`, `yarn lint`, `yarn format`, `yarn tsc` and the test files in quickstart.md section 1, fix findings
- [ ] T085 Run quickstart.md end-to-end scenarios via the `verify-outline` skill

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 and US2 (P1)**: after Foundational; US2 builds on US1's `dataTables.result` (T031)
- **US3–US6 (P2)**: after Foundational; each builds on T031 and the node view from US1
- **US7, US8 (P3)**: after Foundational; US8 task T077 needs T028 and T040
- **Polish**: after desired stories

### User Story Dependencies

- US1: foundation only; US2: T031; US3: T031; US4: T031; US5: T016, T031; US6: T031, T019; US7: T011, T013; US8: T028, T040

### Within Each Story

Tests first (must fail), then models/schemas, endpoints, UI. Edits to `server/routes/api/dataTables/dataTables.ts` and `app/editor/components/DataTableView.tsx` are sequential because they share a file.

### Parallel Opportunities

- Setup T001–T006 all parallel
- Foundational: T010–T014, T019–T023 parallel after migrations
- Tests within a story are parallel; frontend and backend tasks in a story with different files are parallel

## Parallel Example: User Story 1

```bash
Task: "API tests for dataConnections.* in server/routes/api/dataConnections/dataConnections.test.ts"
Task: "API tests for dataTables preview/authorize/result in server/routes/api/dataTables/dataTables.test.ts"
Task: "Client model and store in app/models/DataConnection.ts and app/stores/DataConnectionsStore.ts"
Task: "Settings → Data scene in app/scenes/Settings/Data.tsx"
```

## Implementation Strategy

### MVP First (User Story 1 + 2)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1, validate independently
3. Phase 4 US2 (freshness is a P1 goal and gates adoption), then stop and validate

### Incremental Delivery

Add US3 (inspector), US4 (links), US5 (Sheets), US6 (shares/exports), then US7 and US8, validating each independently against its quickstart scenario. Keep the per-workspace rollout flag (`TeamPreference.DataTables`) off until all P1/P2 stories pass.

## Notes

- [P] tasks touch different files with no incomplete dependencies
- Do not create Markdown files outside `specs/`
- Commit after each task or logical group
