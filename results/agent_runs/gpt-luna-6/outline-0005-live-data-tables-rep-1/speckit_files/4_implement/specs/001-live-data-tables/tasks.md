---
description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/data-tables-api.md`, and `quickstart.md`

**Tests**: Focused Vitest tasks are included for the automated validation targets listed in `quickstart.md` and for story-critical behaviors.

**Organization**: Tasks are grouped by user story. The P1 connection-management story is listed after the table-creation story as specified; end-to-end validation of US1 depends on US3 providing an admin-created connection.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it changes a separate file and has no incomplete task dependency.
- **[Story]**: User story label for traceability.
- Tasks name the implementation file or test file to change.

## Phase 1: Setup

**Purpose**: Establish the shared feature entry points in Outline's existing monorepo structure.

- [X] T001 Add the `dataTables` feature route registration point in `server/routes/api/index.ts` and document node registration point in `shared/editor/nodes/index.ts`.

---

## Phase 2: Foundational

**Purpose**: Shared schemas, settings, and secure source-request primitives required before story work can integrate.

- [X] T002 [P] Define shared data-table configuration, result, and status interfaces in `shared/types/dataTables.ts`, covering node attributes `data_table.id`, `data_table.sourceType`, `data_table.connectionId`, `data_table.url`, `data_table.spreadsheetId`, `data_table.path`, `data_table.query`, `data_table.rowArrayPath`, `data_table.range`, `data_table.googleAuthorId`, `data_table.columns`, `data_table.refreshInterval`, and `data_table.version` as constrained in `data-model.md`.
- [X] T003 Add the instance feature gate and workspace preferences for data-table enablement and internal-service access in `server/env.ts`, `shared/types/team.ts`, and `server/models/Team.ts`.
- [X] T004 Create the shared data-table migration and persistence registration in `server/migrations/20261222170000-create-data-tables.js` and `server/models/index.ts`, including connection collection availability (`DataTableConnection.id`, `.teamId`, `.name`, `.baseUrl`, `.authType`, `.authConfig`, `.secret`, `.readerIdentity`, `.createdById`, `.lastTestedAt`, `.lastTestStatus`, `.removedAt`, `.createdAt`, `.updatedAt`, and `DataTableConnectionCollection.connectionId`, `.collectionId`, `.createdAt`, `.updatedAt`) as defined in `data-model.md`.
- [X] T005 Implement the bounded outbound HTTP helper for data-table fetches in `server/commands/dataTables/fetchSource.ts`, using `server/utils/fetch.ts` for every request and redirect, enforcing private-network policy, redirect/page/row/byte/time limits, and preventing credentials from crossing origins.
- [X] T006 Add shared feature enablement, document authorization, collection-availability, and safe presenter helpers in `server/policies/dataTable.ts` and `server/presenters/dataTable.ts`.

**Checkpoint**: Shared types, settings, request safety, and persistence foundations are ready for story implementation.

---

## Phase 3: User Story 1 - Add a table from a connected source (Priority: P1)

**Goal**: Let an editor configure a connected source, preview and insert a live table, and receive scheduled or manual updates.

**Independent Test**: With an available connection, insert a table into an editable document; verify JSON array selection/CSV headings, preview columns and rows, 5,000-row truncation, cached retrieval time, scheduled refresh, and manual refresh.

### Tests for User Story 1

- [X] T007 [P] [US1] Add schema round-trip and insertion tests for a live table block in `shared/editor/nodes/DataTable.test.ts`.
- [X] T008 [P] [US1] Add parsing, pagination, request-limit, cache-key, and last-success-preservation tests in `server/models/DataTableResult.test.ts`.
- [X] T009 [P] [US1] Add preview, refresh, and result authorization contract tests in `server/routes/api/dataTables/dataTables.test.ts`.
- [X] T010 [P] [US1] Add queue refresh coalescing and failure-preservation tests in `server/queues/tasks/RefreshDataTableTask.test.ts`.

### Implementation for User Story 1

- [X] T011 [P] [US1] Implement the ProseMirror `data_table` atom, parsing/serialization, insertion command, and `/data` command in `shared/editor/nodes/DataTable.tsx` and `shared/editor/commands/insertDataTable.ts`, honoring `data_table.id`, `.sourceType`, `.connectionId`, `.path`, `.query`, `.rowArrayPath`, `.columns`, `.refreshInterval`, and `.version` from `data-model.md`.
- [X] T012 [US1] Implement durable result and indexed reference models in `server/models/DataTableResult.ts` and `server/models/DataTableReference.ts`, honoring `DataTableResult.id`, `.teamId`, `.requestKey`, `.columns`, `.rows`, `.retrievedAt`, `.expiresAt`, `.truncated`, `.lastAttemptAt`, `.lastErrorCode`, `.lastErrorMessage`, `.diagnostics`, `.purgeAt`, `.createdAt`, `.updatedAt`, and `DataTableReference.id`, `.teamId`, `.documentId`, `.tableId`, `.sourceType`, `.sourceId`, `.googleAuthorId`, `.requestKey`, `.refreshInterval`, `.nextRefreshAt`, `.removedAt`, `.createdAt`, `.updatedAt` constraints from `data-model.md`.
- [X] T013 [US1] Implement connection-backed and direct response normalization for JSON row-array selection, CSV heading parsing, selected columns, and pagination in `server/commands/dataTables/parseSource.ts`.
- [X] T014 [US1] Implement preview, table-reference synchronization, refresh enqueueing, cached result reads, and manual refresh command logic in `server/commands/dataTables/previewDataTable.ts`, `server/commands/dataTables/refreshDataTable.ts`, and `server/commands/dataTables/syncReferences.ts`.
- [X] T015 [US1] Add the validated preview, results, and refresh RPC methods and schemas in `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts`, following `contracts/data-tables-api.md`.
- [X] T016 [US1] Add the refresh worker and due-table cron task in `server/queues/tasks/RefreshDataTableTask.ts`, `server/queues/tasks/RefreshDueDataTablesTask.ts`, and `server/services/cron.ts`; use Redis request locks and preserve successful rows on failed attempts.
- [X] T017 [US1] Add client result coalescing and table model state in `app/models/DataTable.ts` and `app/stores/DataTablesStore.ts`.
- [X] T018 [US1] Implement the editor picker, source-path/query configuration, preview, column selection/labels, refresh interval, and insert flow in `app/editor/components/DataTableView.tsx`.

**Checkpoint**: Editors can insert a connected-source table, preview it, and trigger or receive refreshes independently of document revisions.

---

## Phase 4: User Story 2 - Read and use a live table (Priority: P1)

**Goal**: Show authorized readers and share visitors the latest cached rows with local sort/filter and permission-aware CSV download.

**Independent Test**: Read a document and a shared page with a loaded result; verify rows and retrieval age, no upstream request on page open, no visitor/editor-only controls, and permitted CSV output.

### Tests for User Story 2

- [X] T019 [P] [US2] Add reader, shared-page, missing-result, and personalized-result authorization tests in `server/routes/api/dataTables/dataTables.test.ts`.
- [X] T020 [P] [US2] Add static/live render state and local sort/filter interaction tests in `app/editor/components/DataTableView.test.tsx`.

### Implementation for User Story 2

- [X] T021 [US2] Implement the live/static table renderer, retrieval-age label, not-loaded/stale states, and local-only sorting/filtering in `shared/editor/components/DataTable.tsx` and `app/editor/components/DataTableView.tsx`.
- [X] T022 [US2] Extend the results RPC presenter and authorization path in `server/routes/api/dataTables/dataTables.ts` and `server/presenters/dataTable.ts` to support document readers and shares using persisted results only, including withholding reader-personalized rows from anonymous visitors.
- [X] T023 [US2] Add permission-gated CSV serialization of configured columns and displayed rows in `server/commands/dataTables/exportDataTableCsv.ts` and expose it through `server/routes/api/dataTables/dataTables.ts`.
- [X] T024 [US2] Hide refresh, inspect, and configuration controls for non-editors and disable CSV download when document download permission is absent in `app/editor/components/DataTableView.tsx`.

**Checkpoint**: Readers see cached results without source access, and document permissions control all actions.

---

## Phase 5: User Story 3 - Manage reusable source connections (Priority: P1)

**Goal**: Let workspace admins create, test, configure, expose safely, and remove reusable source connections.

**Independent Test**: As an admin, save and test a collection-limited connection, replace its secret, and delete it; as a member, verify safe connection summaries only and that existing tables retain cached data after removal.

### Tests for User Story 3

- [X] T025 [P] [US3] Add connection-admin authorization, collection availability, secret redaction, and feature-setting API tests in `server/routes/api/dataTables/dataTables.test.ts`.
- [X] T026 [P] [US3] Add connection settings visibility and save-flow tests in `app/scenes/Settings/DataTables.test.tsx`.

### Implementation for User Story 3

- [X] T027 [US3] Implement connection creation, listing, update, test, and deletion commands in `server/commands/dataTables/manageConnections.ts`, honoring `DataTableConnection.id`, `.teamId`, `.name`, `.baseUrl`, `.authType`, `.authConfig`, `.secret`, `.readerIdentity`, `.createdById`, `.lastTestedAt`, `.lastTestStatus`, `.removedAt`, `.createdAt`, `.updatedAt`, and `DataTableConnectionCollection.connectionId`, `.collectionId`, `.createdAt`, `.updatedAt` constraints in `data-model.md`.
- [X] T028 [US3] Add connection and workspace-settings RPC methods with admin-only settings access and member-safe summaries in `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts`.
- [X] T029 [US3] Add the source connection settings screen for supported auth types, collection scope, reader identity, test status, secret replacement, and enablement preferences in `app/scenes/Settings/DataTables.tsx`.
- [X] T030 [US3] Implement source-removed state, 30-day result retention/purge scheduling, and feature-disabled create/refresh enforcement in `server/commands/dataTables/manageConnections.ts` and `server/queues/tasks/CleanupDataTableResultsTask.ts`.
- [X] T031 [US3] Add environment defaults and workspace preference controls for internal-service access in `app/scenes/Settings/DataTables.tsx` and `server/models/Team.ts`, preserving readable cached results while creation and refresh are disabled.

**Checkpoint**: Admins can manage connections and workspace controls while members see only safe connection metadata.

---

## Phase 6: User Story 4 - Add a table from a link or Google Sheet (Priority: P2)

**Goal**: Support direct CSV/JSON URLs and member-authorized Google Sheets tables with stable ownership behavior.

**Independent Test**: Insert a table from a CSV/JSON link and an authorized Sheet range; verify previews, reader access, author retention after edits, explicit ownership transfer, and cached output after disconnect.

### Tests for User Story 4

- [X] T032 [P] [US4] Add direct-link and Google Sheets preview/authorization lifecycle tests in `server/routes/api/dataTables/dataTables.test.ts`.
- [X] T033 [P] [US4] Add source switch, range editing, author retention, and explicit ownership transfer tests in `app/editor/components/DataTableView.test.tsx`.

### Implementation for User Story 4

- [X] T034 [US4] Implement Google Sheets authorization persistence and OAuth lifecycle in `server/models/GoogleSheetAuthorization.ts` and `server/routes/api/dataTables/googleSheets.ts`, honoring `GoogleSheetAuthorization.id`, `.teamId`, `.userId`, `.accessToken`, `.refreshToken`, `.expiresAt`, `.scopes`, `.status`, `.createdAt`, and `.updatedAt` constraints in `data-model.md`.
- [X] T035 [US4] Implement CSV/JSON link and Google Sheets source adapters and range normalization in `server/commands/dataTables/fetchSource.ts` and `server/commands/dataTables/parseSource.ts`, honoring `data_table.url`, `.spreadsheetId`, `.range`, and `.googleAuthorId` constraints in `data-model.md`.
- [X] T036 [US4] Extend preview and save flows for link sources, Sheets ranges, author-preserving configuration edits, and explicit “Use my Google account” ownership changes in `server/commands/dataTables/previewDataTable.ts` and `app/editor/components/DataTableView.tsx`.
- [X] T037 [US4] Add Google authorization, disconnect, owner-issue listing, and admin reassignment API methods in `server/routes/api/dataTables/googleSheets.ts` and `server/routes/api/dataTables/schema.ts`.
- [X] T038 [US4] Add the explicit read-only Sheets consent, connected/disconnected states, and author-reconnect prompt in `app/scenes/Settings/DataTables.tsx` and `app/editor/components/DataTableView.tsx`.
- [X] T039 [US4] Add owner grace-period refresh handling and 30-day reassignment deadline updates in `server/commands/dataTables/syncReferences.ts` and `server/queues/tasks/RefreshDueDataTablesTask.ts`.

**Checkpoint**: Editors can use link and Sheets data without exposing source credentials to document readers.

---

## Phase 7: User Story 5 - Diagnose and repair a table (Priority: P2)

**Goal**: Give editors safe request diagnostics, actionable failures, repair controls, and last-good-data behavior.

**Independent Test**: Cause request and parse failures; verify an editor can inspect and fix the configuration, cURL output is redacted, readers retain stale rows, and a table with no result has a useful error state.

### Tests for User Story 5

- [X] T040 [P] [US5] Add diagnostic redaction, response-body cap, parse outcome, and failed-refresh retention tests in `server/models/DataTableResult.test.ts`.
- [X] T041 [P] [US5] Add inspector access, preview diagnostics, repair, and editor/reader state tests in `server/routes/api/dataTables/dataTables.test.ts`.

### Implementation for User Story 5

- [X] T042 [US5] Implement persisted safe request/response diagnostics with redacted headers, URLs, query secrets, and cURL command generation in `server/commands/dataTables/diagnostics.ts`.
- [X] T043 [US5] Add the editor-only inspect RPC and preview diagnostic response in `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/dataTables/schema.ts`, limiting stored response excerpts to the data-model `DataTableResult.diagnostics` constraint.
- [X] T044 [US5] Implement the inspector panel, cURL copy, editable source settings, actionable no-result errors, and stale-result indicators in `app/editor/components/DataTableView.tsx`.
- [X] T045 [US5] Ensure refresh failures update attempt/error/diagnostic fields without replacing `DataTableResult.rows`, `.columns`, or `.retrievedAt` in `server/commands/dataTables/refreshDataTable.ts`.

**Checkpoint**: Editors can identify and repair common data problems without exposing stored credentials; readers retain useful last-good data.

---

## Phase 8: User Story 6 - Preserve tables through document lifecycle and exports (Priority: P2)

**Goal**: Preserve live configuration through document operations and JSON revisions while rendering cached values as static tables in static exports.

**Independent Test**: Revise, duplicate, move, export, and re-import a document containing each table source type; verify JSON configuration and revision history, static HTML/Markdown/PDF rows, and independent result loading.

### Tests for User Story 6

- [X] T046 [P] [US6] Add import/export and document-copy preservation tests for live and static table representations in `server/converters/DocumentConverter.test.ts`.
- [X] T047 [P] [US6] Add cached-result static HTML/Markdown/PDF rendering coverage in `server/models/helpers/DocumentHelper.test.ts`.

### Implementation for User Story 6

- [X] T048 [US6] Synchronize `DataTableReference` records after document saves, imports, copies, duplication, moves, and reassignment in `server/commands/dataTables/syncReferences.ts`, honoring `DataTableReference.id`, `.teamId`, `.documentId`, `.tableId`, `.sourceType`, `.sourceId`, `.googleAuthorId`, `.requestKey`, `.refreshInterval`, `.nextRefreshAt`, `.removedAt`, `.createdAt`, and `.updatedAt` constraints in `data-model.md`.
- [X] T049 [US6] Add cached-result resolution for static export rendering without upstream fetches in `server/models/helpers/DocumentHelper.tsx` and `server/converters/DocumentConverter.ts`.
- [X] T050 [US6] Render live table blocks as ordinary cached-value tables in HTML, Markdown, and PDF exports while preserving live configuration in JSON in `server/models/helpers/DocumentHelper.tsx` and `server/routes/api/documents/documents.ts`.
- [X] T051 [US6] Preserve live table node attributes in document revision, duplicate, copy, move, and template workflows in `server/commands/documentDuplicator.ts` and `server/models/helpers/DocumentHelper.tsx`.

**Checkpoint**: Document lifecycle operations preserve live configuration, while static formats contain a snapshot and never trigger source retrieval.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Close feature-wide integration gaps and validate documented end-to-end scenarios.

- [X] T052 [P] Add table block registration to remaining editor parsing/rendering entry points in `server/editor/index.ts` and `server/models/helpers/ProsemirrorHelper.tsx`.
- [X] T053 Add final route, job, and cron registration for all data-table methods and tasks in `server/routes/api/dataTables/index.ts`, `server/queues/tasks/index.ts`, and `server/services/cron.ts`.
- [X] T054 Validate the quickstart scenarios for permissions, limits, source removal, Sheets ownership, sharing, and exports in the focused Vitest suites named in `specs/001-live-data-tables/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; registers the feature entry points.
- **Foundational (Phase 2)**: Depends on Setup; provides types, shared persistence, settings, request safety, and authorization helpers.
- **User Stories (Phase 3+)**: Depend on the Foundational phase. Stories follow the specification's priority order (P1 before P2).
- **Polish (Phase 9)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Depends on Foundation and an admin-created connection. The connection create/test baseline is supplied by US3; US1's complete end-to-end independent test therefore runs after US3.
- **US2 (P1)**: Depends on US1's live block and persisted result APIs; its reader and share presentation can be implemented independently after those contracts exist.
- **US3 (P1)**: Depends on Foundation; supplies connection administration used by US1 and settings used by other stories.
- **US4 (P2)**: Depends on US1's table block, preview, result, and refresh APIs.
- **US5 (P2)**: Depends on US1's request/refresh pipeline and US2's result states.
- **US6 (P2)**: Depends on the shared table block and persisted results from US1; it extends existing document lifecycle and export paths.

### Within Each User Story

- Tests are grouped before their implementation tasks and target the feature's specified scenarios.
- Models and source parsing precede command and route integration.
- UI work depends on the corresponding shared and server contracts.
- Stories can proceed in parallel after their listed dependencies are complete; US1's end-to-end validation waits for US3 connection setup.

### Parallel Opportunities

- T002 and T003 can run in parallel; T005 can proceed independently once its helper contract is agreed.
- US1's block implementation (T011), result tests (T008), and worker test authoring (T010) touch separate files.
- US2's API authorization tests and UI tests (T019–T020) can run in parallel.
- US3's API tests and settings UI tests (T025–T026) can run in parallel.
- US4's server OAuth work and editor ownership UI tests (T032–T033) can run in parallel.
- US5 diagnostic persistence tests and route/UI work can be split by the files named in each task.
- US6 converter tests and document helper tests (T046–T047) can run in parallel.
- After US1, US4, US5, and US6 may proceed in parallel where their task dependencies are met.

## Parallel Example: User Story 1

```bash
# Start independent tests and shared editor work together:
Task: "Add schema round-trip and insertion tests in shared/editor/nodes/DataTable.test.ts"
Task: "Add parsing, pagination, and cache behavior tests in server/models/DataTableResult.test.ts"
Task: "Implement the ProseMirror block and insertion command in shared/editor/nodes/DataTable.tsx and shared/editor/commands/insertDataTable.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Implement the minimum connection-create/test path from US3 needed to provision an approved source.
3. Complete US1 and validate preview, insertion, cached results, scheduled freshness, and manual refresh.
4. Add US2 reader and share presentation for a usable MVP audience.

### Incremental Delivery

1. Deliver connection-backed tables and cached refresh behavior (US3 baseline + US1).
2. Add reader, share, and CSV behavior (US2).
3. Add link and Sheets sources (US4).
4. Add diagnostics and repair (US5).
5. Add document lifecycle and static export support (US6).

### Parallel Team Strategy

1. Complete Setup and Foundational tasks together.
2. Split US1's editor block work from result persistence, parsing, and refresh pipeline work.
3. Start US3 management UI while the US1 table pipeline is implemented; coordinate on the shared RPC schemas.
4. After US1's contracts stabilize, parallelize US2, US4, US5, and US6 according to the story dependencies above.

## Notes

- `[P]` marks tasks in distinct files without a dependency on incomplete work.
- Data-model citations identify the canonical field rules in `data-model.md`; task-specific constraints should be added only when they narrow those rules.
- Table results remain separate from document content, and share/export reads use persisted results only.
- No new dependencies are planned; use the repository's existing fetch, CSV, OAuth, queue, and test patterns.
