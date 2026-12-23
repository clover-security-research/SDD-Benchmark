---
description: "Task list for implementing live data tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from /specs/001-live-data-tables/

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/data-tables-api.md, quickstart.md

**Tests**: Focused collocated Vitest coverage is requested by quickstart.md and is listed before implementation within each story. Run the focused checks described there during implementation; this task-generation step does not run them.

**Organization**: Tasks are grouped by prioritized user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: The task can proceed in parallel with other marked tasks because it changes separate files and has no unfinished prerequisite.
- **[Story]**: User story served by the task.
- Every task description names its implementation or test file path.

## Path Conventions

Use the existing TypeScript monorepo paths described in plan.md. Server models, migrations, commands, API routes, app UI, and shared editor code stay in their existing layers.

## Phase 1: Setup (Shared Types)

**Purpose**: Define the shared configuration and result shapes used by the editor, API, and server.

- [ ] T001 Define typed data-table source, column, pagination, refresh, result, diagnostic, and connection contracts in shared/types/dataTable.ts.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the common workspace preference types and server-side feature gate required by all stories.

- [ ] T002 Add typed allowPrivateDataSources and dataTablesEnabled team preferences with deployment-aware defaults in shared/types/team.ts and shared/constants.ts, validate updates in server/routes/api/teams/schema.ts, persist them in server/commands/teamUpdater.ts, and enforce team and installation disablement in server/commands/dataTableAccess.ts using data-model.md Team and installation preferences.allowPrivateDataSources and Team and installation preferences.dataTablesEnabled.

**Checkpoint**: Shared types and server-side feature/preferences gates are available before story implementation.

## Phase 3: User Story 1 - Show current data from a connected source (Priority: P1) 🎯 MVP

**Goal**: Let administrators manage collection-scoped HTTP connections and let editors insert, refresh, and display cached tables that readers can see without source credentials.

**Independent Test**: Create and test an administrator-managed connection, select it in an allowed collection, preview and insert a table, complete a refresh, and confirm a member, guest, and share reader can see its cached rows without accessing the source account.

### Tests for User Story 1

- [ ] T003 [P] [US1] Add node schema and configuration tests for stable IDs, source settings, selected columns, and safe serialization in shared/editor/nodes/DataTable.test.ts.
- [ ] T004 [P] [US1] Add result persistence and last-good-snapshot tests in server/models/DataTableResult.test.ts.
- [ ] T005 [P] [US1] Add connection authorization, collection scoping, write-only credentials, and connection lifecycle API tests in server/routes/api/dataConnections/dataConnections.test.ts.
- [ ] T006 [P] [US1] Add preview, refresh permission, cache-only result lookup, deduplication, interval, and identity-isolation tests in server/routes/api/dataTables/dataTables.test.ts and server/commands/dataTableRefresh.test.ts.

### Implementation for User Story 1

- [ ] T007 [P] [US1] Implement and register the versioned dataTable ProseMirror node and server schema; store configuration only and validate every attribute from data-model.md DataTable block configuration.id, DataTable block configuration.sourceType, DataTable block configuration.connectionId, DataTable block configuration.sourceUrl, DataTable block configuration.format, DataTable block configuration.rowPath, DataTable block configuration.sheetRange, DataTable block configuration.authorId, DataTable block configuration.columns, DataTable block configuration.refreshInterval, DataTable block configuration.pagination, and DataTable block configuration.version in shared/editor/nodes/DataTable.ts and server/editor/index.ts.
- [ ] T008 [P] [US1] Add DataConnection and DataConnectionCollection Sequelize models, associations, migration indexes, encrypted write-only credentials, and registration; implement every field and join constraint from data-model.md DataConnection.id, DataConnection.teamId, DataConnection.createdById, DataConnection.name, DataConnection.baseUrl, DataConnection.authType, DataConnection.authConfig, DataConnection.headerName, DataConnection.queryParameter, DataConnection.availability, DataConnection.identityHeaderEnabled, DataConnection.status, DataConnection.removedAt, DataConnection.createdAt, DataConnection.updatedAt, DataConnectionCollection.connectionId, and DataConnectionCollection.collectionId in server/models/DataConnection.ts, server/models/DataConnectionCollection.ts, server/models/index.ts, and server/migrations/.
- [ ] T009 [P] [US1] Add DataTableReference and TableResult models, database constraints, indexes, and registration for every field in data-model.md DataTableReference.id, DataTableReference.teamId, DataTableReference.documentId, DataTableReference.tableId, DataTableReference.sourceType, DataTableReference.connectionId, DataTableReference.authorId, DataTableReference.requestFingerprint, DataTableReference.refreshInterval, DataTableReference.updatedAt, TableResult.id, TableResult.teamId, TableResult.requestFingerprint, TableResult.sourceType, TableResult.rows, TableResult.columns, TableResult.fetchedAt, TableResult.lastAttemptAt, TableResult.lastAttemptStatus, TableResult.lastError, TableResult.responseStatus, TableResult.responseHeaders, TableResult.durationMs, TableResult.responseSample, TableResult.expiresAt, TableResult.retainUntil, TableResult.viewerId, TableResult.createdAt, and TableResult.updatedAt in server/models/DataTableReference.ts, server/models/TableResult.ts, server/models/index.ts, and server/migrations/.
- [ ] T010 [US1] Implement bounded filtered HTTP GET, redirect and response-body limits, CSV/JSON parsing, connection authentication, secret redaction, and a 50-row editor preview in server/commands/dataTableFetcher.ts and server/utils/dataTableParser.ts, reusing server/utils/fetch.ts and @fast-csv/parse.
- [ ] T011 [US1] Implement connection create, list, info, update, test, and delete actions with Zod schemas, admin/member policies, safe presenters, collection filtering for new selections, and write-only credential replacement in server/routes/api/dataConnections/ and server/presenters/DataConnectionPresenter.ts.
- [ ] T012 [US1] Implement preview, refresh, inspect placeholder, cached results, and permission-checked action routes with request schemas and document policies in server/routes/api/dataTables/ and server/policies/DataTablePolicy.ts.
- [ ] T013 [US1] Implement preview and refresh commands that validate the current document and block, resolve saved connections after document moves, bound outbound requests, and return safe diagnostics in server/commands/dataTablePreview.ts and server/commands/dataTableRefresh.ts.
- [ ] T014 [US1] Synchronize the DataTableReference projection from saved ProseMirror documents on collaboration persistence, import, copy, duplicate, move, and delete in server/commands/dataTableReferences.ts and server/commands/documentUpdater.ts.
- [ ] T015 [US1] Implement durable successful result snapshots, separate failed-attempt diagnostics, normalized HMAC request fingerprints, viewer-scoped cache keys, shortest-interval scheduling, Redis request coalescing, and queued refresh execution in server/commands/dataTableResults.ts, server/commands/dataTableRefresh.ts, and server/queues/tasks/DataTableRefreshTask.ts.
- [ ] T016 [US1] Add the /data insertion entry, source picker, preview, column selection and rename controls, refresh choice, and insertion/update commands in app/editor/DataTableMenu.tsx, app/editor/DataTableDialog.tsx, and shared/editor/commands/dataTable.ts.
- [ ] T017 [US1] Implement cached result loading and reader rendering for configured columns, loading/stale/unavailable states, and update time in app/models/DataTable.ts, app/stores/DataTableStore.ts, and app/components/DataTable.tsx.
- [ ] T018 [US1] Add the administrator connection settings interface for listing, creating, editing, testing, collection availability, and deleting connections in app/scenes/Settings/Connections.tsx and app/scenes/Settings/ConnectionsStore.ts.
- [ ] T019 [US1] Connect the private-destination preference controls to team settings and show the configured private-source state to administrators in app/scenes/Settings/DataAccess.tsx and app/stores/TeamStore.ts.

**Checkpoint**: User Story 1 is independently usable with managed HTTP connections, cached reader results, and on-demand editor refresh.

## Phase 4: User Story 2 - Add a table from a link or Google Sheet (Priority: P2)

**Goal**: Let editors use public CSV/JSON links and Google Sheets while keeping Google authorization tied to the original table author.

**Independent Test**: Preview and insert a public CSV/JSON URL and an authorized Google Sheet range, then verify that a reader sees cached values without access to the linked source and that another editor changing settings does not silently change the Sheets author.

### Tests for User Story 2

- [ ] T020 [P] [US2] Add URL and Google Sheets fetch coverage for source validation, JSON row paths, ranges, pagination bounds, and failure recovery in server/commands/dataTableFetcher.test.ts.
- [ ] T021 [P] [US2] Add Google OAuth state validation, encrypted token persistence, disconnect, and author-ownership tests in server/routes/auth/googleSheets.test.ts and server/commands/googleSheetsAuthorization.test.ts.
- [ ] T022 [P] [US2] Extend table API tests for public URL and Sheet preview, source configuration edits, and explicit use-my-account reassignment in server/routes/api/dataTables/dataTables.test.ts.

### Implementation for User Story 2

- [ ] T023 [US2] Extend the bounded fetcher and preview parser to support absolute public CSV/JSON URLs, selected JSON array paths, first-row CSV headings, supported pagination, and safe source URL validation in server/commands/dataTableFetcher.ts and server/utils/dataTableParser.ts.
- [ ] T024 [US2] Add the GoogleSheetsAuthorization model and migration with encrypted tokens, read-only scope, author key, status, expiry, and retention fields from data-model.md GoogleSheetsAuthorization.id, GoogleSheetsAuthorization.teamId, GoogleSheetsAuthorization.userId, GoogleSheetsAuthorization.authorKey, GoogleSheetsAuthorization.accessToken, GoogleSheetsAuthorization.refreshToken, GoogleSheetsAuthorization.scopes, GoogleSheetsAuthorization.expiresAt, GoogleSheetsAuthorization.status, GoogleSheetsAuthorization.retainUntil, GoogleSheetsAuthorization.createdAt, and GoogleSheetsAuthorization.updatedAt in server/models/GoogleSheetsAuthorization.ts, server/models/index.ts, and server/migrations/.
- [ ] T025 [US2] Implement Google Sheets connect and callback OAuth routes with state/CSRF validation, minimum read-only scope, encrypted token exchange, and current-user disconnect in server/routes/auth/googleSheets.ts, server/commands/googleSheetsAuthorization.ts, and server/policies/GoogleSheetsPolicy.ts.
- [ ] T026 [US2] Implement Sheets range fetching and refresh authorization using the saved table author, preserve the original author when other editors update settings, and require explicit active authorization to assign the current editor in server/commands/dataTableFetcher.ts, server/commands/dataTableRefresh.ts, and server/commands/dataTableAuthor.ts.
- [ ] T027 [US2] Extend the insertion dialog with public-link and Google Sheet source selection, spreadsheet range input, and author-aware reconnect/reassignment prompts in app/editor/DataTableDialog.tsx and app/components/DataTableAuthorNotice.tsx.
- [ ] T028 [US2] Add member-facing Google Sheets connect/disconnect controls and current authorization status in app/scenes/Settings/GoogleSheets.tsx and app/stores/GoogleSheetsStore.ts.
- [ ] T029 [US2] Implement administrator bulk reassignment of tables owned by suspended or removed Google authors to members with active Sheets authorization in server/commands/dataTableReassignment.ts, server/routes/api/dataTables/reassign.ts, and app/scenes/Settings/DataTableReassignment.tsx.

**Checkpoint**: User Story 2 supports public links and Sheets with stable author ownership and source-independent cached reading.

## Phase 5: User Story 3 - Understand, recover, and share table results (Priority: P3)

**Goal**: Give editors safe diagnostics and recovery paths, and provide reader-side sorting, filtering, downloads, cached shares, and static exports.

**Independent Test**: Trigger a failed or malformed request and verify a bounded, redacted inspector while readers retain the last successful result; then verify sorting/filtering and permitted CSV download, cache-only share rendering, and static HTML/Markdown/PDF exports with configuration-preserving JSON and Outline Markdown round-trips.

### Tests for User Story 3

- [ ] T030 [P] [US3] Add Outline Markdown parse/serialize/parse tests proving data-table configuration round-trips with a readable static result in shared/editor/lib/markdown/dataTable.test.ts.
- [ ] T031 [P] [US3] Add diagnostics masking, source-removed status, cache-only shares, and refresh/download authorization coverage in server/routes/api/dataTables/dataTables.test.ts.
- [ ] T032 [P] [US3] Add static table rendering coverage for HTML, Markdown, PDF, JSON configuration, and Outline Markdown exports in server/converters/DataTableExport.test.ts.
- [ ] T033 [P] [US3] Add retention and last-success preservation tests for failed refreshes and removed sources in server/models/DataTableResult.test.ts and server/commands/dataTableRefresh.test.ts.

### Implementation for User Story 3

- [ ] T034 [US3] Implement inserted-table and preview inspection details including method, redacted address and headers, status, allow-listed response headers, duration, bounded response sample, parsing outcome, and safe copied commands in server/commands/dataTableInspect.ts, server/routes/api/dataTables/, and app/editor/DataTableInspector.tsx.
- [ ] T035 [US3] Implement stale/unavailable/source-removed result resolution, 30-day retention deadlines, cleanup of expired unreferenced snapshots, and preserved last-good rows when refresh attempts fail in server/commands/dataTableResults.ts, server/commands/dataTableRetention.ts, and server/queues/tasks/DataTableRetentionTask.ts.
- [ ] T036 [US3] Add local-only reader sorting and filtering plus configured-column CSV download guarded by document download permissions in app/components/DataTable.tsx, app/components/DataTableDownload.tsx, and server/routes/api/dataTables/download.ts.
- [ ] T037 [US3] Render only cached results and update times for member, guest, custom-domain, and anonymous share views, without scheduling refreshes or returning another viewer's personalized result, in server/commands/dataTableResults.ts and server/commands/shareLoader.ts.
- [ ] T038 [US3] Resolve the latest cached snapshot into static HTML, Markdown, and PDF tables while preserving configuration in JSON and Outline Markdown exports in server/converters/DataTableExport.ts, server/converters/DocumentConverter.ts, and shared/editor/lib/markdown/dataTable.ts.
- [ ] T039 [US3] Preserve data-table configuration and rebuild its reference projection through document history, templates, duplicates, copy/paste, JSON/Markdown import, and collection moves in server/commands/dataTableReferences.ts, server/commands/documentUpdater.ts, shared/editor/lib/markdown/dataTable.ts, and shared/editor/commands/dataTable.ts.

**Checkpoint**: User Story 3 provides recovery diagnostics and makes cached results usable in readers, shares, and exports.

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Complete feature gating and validate the integrated implementation against the design artifacts.

- [ ] T040 Wire the installation-level disable setting and workspace enable preference through administrator controls and all data-table API, preview, refresh, share, and export entry points in server/commands/dataTableAccess.ts, server/routes/api/dataTables/, server/routes/api/dataConnections/, and app/scenes/Settings/DataAccess.tsx.
- [ ] T041 Run the focused Vitest commands and end-to-end scenarios listed in specs/001-live-data-tables/quickstart.md, fix implementation gaps, and record any remaining work in the existing feature tasks at specs/001-live-data-tables/tasks.md.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes shared contracts and has no prerequisite.
- **Foundational (Phase 2)**: T002 depends on T001 and blocks story work that reads or changes feature preferences.
- **User stories (Phases 3–5)**: Each story starts after T001 and T002. US2 builds on the shared fetch, table node, and result infrastructure from US1. US3 uses the table result and reader paths from US1 and the source coverage from US2.
- **Polish (Phase 6)**: T040–T041 follow all selected stories.

### User Story Dependencies

- **US1 (P1)**: Starts after the shared contracts and access gate; delivers the MVP for administrator-managed HTTP connections.
- **US2 (P2)**: Depends on US1's data-table node, fetch/preview, result cache, and insertion flow; adds URL and Google Sheets source types.
- **US3 (P3)**: Depends on US1's cached result and reader paths; adds diagnostics and sharing/export behavior, including Sheets-related retained-result cases from US2.

### Within Each User Story

- Add focused tests before the implementation tasks they cover.
- Complete data models and migrations before commands that persist them.
- Complete parsing and source commands before editor controls that call those commands.
- Complete result lookup before share and export integrations.
- Preserve the saved document node as the configuration source of truth and keep refresh results outside collaborative document state.

### Parallel Opportunities

- T003–T006 can be authored in parallel because they target separate test files.
- T007–T009 can be implemented in parallel after T001 because node schema, connection persistence, and result/reference persistence are in separate files and migrations.
- Within US2, T020–T022 can be authored in parallel; T024 can proceed alongside T023 after T001 because authorization persistence is independent of HTTP parsing.
- Within US3, T030–T033 can be authored in parallel because they target separate coverage areas; T036 and T038 can proceed in parallel after cached results and configuration serialization are available.
- US2 and US3 can be staffed in parallel after US1's shared table, fetch, result, and reader interfaces are stable, while keeping their integration tasks dependent on those interfaces.

## Parallel Example: User Story 1

Start these independent test tasks together:

- T003: node schema coverage in shared/editor/nodes/DataTable.test.ts
- T004: result model coverage in server/models/DataTableResult.test.ts
- T005: connection API coverage in server/routes/api/dataConnections/dataConnections.test.ts
- T006: refresh and table API coverage in server/commands/dataTableRefresh.test.ts and server/routes/api/dataTables/dataTables.test.ts

After T001, implement the node schema, connection persistence, and result/reference persistence tasks T007–T009 in parallel. Integrate them in T010–T019 according to the dependencies above.

## Parallel Example: User Story 2

Start T020–T022 together. After shared source contracts are stable, T023 (URL parsing) and T024 (Google authorization persistence) can proceed in parallel; OAuth, Sheet refresh, and UI tasks follow their respective prerequisites.

## Parallel Example: User Story 3

Start T030–T033 together. After US1 cached results and serialization are available, reader controls in T036 and static export rendering in T038 can proceed in parallel; share resolution and lifecycle integration follow the result behavior they consume.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001–T002.
2. Complete US1 model, fetch, API, queue, editor, and reader tasks T007–T019.
3. Validate US1 independently using the connection workflow and insert/read/scheduling scenarios in quickstart.md.

### Incremental Delivery

1. Deliver US1 to provide managed HTTP connections and cached tables.
2. Add US2 for public links and Google Sheets ownership.
3. Add US3 for inspection, recovery, reader controls, shares, and exports.
4. Complete cross-cutting feature gating and the remaining quickstart scenarios.

## Notes

- Every task follows the checkbox, sequential ID, optional parallel marker, story label where applicable, and file-path checklist format.
- The data-model.md citations in persistence and node implementation tasks are the canonical source for field constraints; task-specific behavior is described without duplicating those constraints.
- No tests are run as part of this task-generation step.
