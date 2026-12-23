---
description: "Task list for implementing Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/api.md`, and `quickstart.md`

**Tests**: No separate test-writing tasks are included; the specification does not explicitly request a test-first workflow. The story criteria below define the independent checks for implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with tasks marked [P] in the same phase because it changes separate files and has no unfinished dependency.
- **[Story]**: User story served by the task; setup, foundation, and polish tasks have no story label.
- Every implementation task names its target file paths.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature-wide operator switch and shared preference/type surface used by later phases.

- [X] T001 Add the `ENABLE_DATA_TABLES` instance setting and shared data-table preference/type keys in `server/env.ts`, `shared/types/index.ts`, and `shared/constants.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persisted entities, effective workspace controls, and safe source-request infrastructure before implementing stories.

- [X] T002 Add workspace data-table availability and private-network access preferences, hosting-mode defaults, team update validation, and the effective instance-plus-workspace feature gate in `shared/types/index.ts`, `shared/constants.ts`, `server/models/Team.ts`, `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts`, `server/presenters/index.ts`, and `server/policies/dataTable.ts`.
- [X] T003 [P] Add the data-table schema migration and Sequelize models/exports in `server/migrations/20261222170000-create-data-tables.ts`, `server/models/DataConnection.ts`, `server/models/DataTableUse.ts`, `server/models/DataTableResult.ts`, and `server/models/index.ts`. Implement the canonical field definitions cited by `data-model.md`: `DataConnection.id`, `DataConnection.teamId`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authConfig`, `DataConnection.creatorId`, `DataConnection.collectionIds`, `DataConnection.includeReaderIdentity`, `DataConnection.deletedAt`, `DataConnection.timestamps`; `DataTableUse.teamId`, `DataTableUse.documentId`, `DataTableUse.nodeId`, `DataTableUse.sourceType`, `DataTableUse.sourceId`, `DataTableUse.authorUserId`, `DataTableUse.resultKey`, `DataTableUse.refreshIntervalSeconds`, `DataTableUse.collectionId`, `DataTableUse.active`, `DataTableUse.timestamps`; and `DataTableResult.id`, `DataTableResult.teamId`, `DataTableResult.resultKey`, `DataTableResult.sourceType`, `DataTableResult.sourceId`, `DataTableResult.readerContextHash`, `DataTableResult.rows`, `DataTableResult.sourceColumns`, `DataTableResult.fetchedAt`, `DataTableResult.nextRefreshAt`, `DataTableResult.status`, `DataTableResult.errorCode`, `DataTableResult.inspector`, `DataTableResult.truncated`, `DataTableResult.expiresAt`, `DataTableResult.timestamps`. Include workspace-scoped uniqueness for `DataConnection.name` and `DataTableResult.resultKey`, uniqueness for `(DataTableUse.documentId, DataTableUse.nodeId)`, foreign keys, and indexes for document, result, and author lookups.
- [X] T004 [P] Implement the bounded outbound HTTP helper in `server/utils/dataTables.ts` using `server/utils/fetch.ts`; validate absolute HTTP(S) targets and each redirect against workspace policy, append connection paths without allowing host/protocol replacement, enforce five redirect hops, and stop response consumption at the planned 10 MiB limit.
- [X] T005 Register the `dataConnections` and `dataTables` RPC route modules in `server/routes/api/index.ts` and add their module entry points in `server/routes/api/dataConnections/index.ts` and `server/routes/api/dataTables/index.ts`, applying the effective feature gate from `server/policies/dataTable.ts`.

**Checkpoint**: The feature is gated, persistence is available, and server-side requests can use shared network controls.

---

## Phase 3: User Story 1 - Connect a source and insert a live table (Priority: P1) 🎯 MVP

**Goal**: Let an admin make a collection-scoped HTTP source available and let an editor insert a configured table whose cached rows are visible to document readers.

**Independent Test**: An admin saves a source for a collection; an editor previews CSV or JSON, chooses and labels columns, inserts a table, and a reader sees its rows without source credentials. Moving the document hides the source from new insert choices in a disallowed collection while preserving the existing table result.

### Implementation for User Story 1

- [X] T006 [P] [US1] Define and register the `dataTable` ProseMirror block with versioned attributes, source-specific validation, safe defaults, and collision-free IDs for copied blocks in `shared/types/DataTable.ts`, `shared/types/index.ts`, `shared/editor/nodes/DataTable.ts`, and `shared/editor/nodes/index.ts`; implement fields defined in `data-model.md` at `DataTable.id`, `DataTable.version`, `DataTable.sourceType`, `DataTable.connectionId`, `DataTable.url`, `DataTable.path`, `DataTable.sheetId`, `DataTable.range`, `DataTable.jsonPath`, `DataTable.columns`, `DataTable.refreshInterval`, and `DataTable.authorUserId`.
- [X] T007 [P] [US1] Implement the five supported connection auth modes, bounded CSV/JSON parsing with first-row CSV headers, JSON-array selection, and pagination from the Link header or supported JSON next fields in `server/commands/dataTables/fetchSource.ts` and `server/commands/dataTables/parseResponse.ts`; use `server/utils/dataTables.ts`, enforce the 20-page and 5,000-row limits, and include reader identity in requests only for opted-in connections.
- [X] T008 [P] [US1] Implement safe connection presenters, admin authorization, collection-aware list/create/test/update RPC methods, validation schemas, base URL checks, and replace-only secret behavior in `server/routes/api/dataConnections/dataConnections.ts`, `server/routes/api/dataConnections/schema.ts`, `server/presenters/DataConnectionPresenter.ts`, and `server/policies/dataConnection.ts`.
- [X] T009 [US1] Implement `dataTables.preview` and `dataTables.result`, first-result retrieval, document/node authorization, result projection, and transactional `DataTableUse` reconciliation in `server/routes/api/dataTables/dataTables.ts`, `server/routes/api/dataTables/schema.ts`, `server/commands/dataTables/preview.ts`, `server/commands/dataTables/saveUses.ts`, `server/models/Document.ts`, and `server/presenters/DataTableResultPresenter.ts`; invoke use reconciliation from document saves.
- [X] T010 [US1] Add the connection picker, preview, JSON array selection, ordered column selection/renaming, refresh interval selection, and document insertion flow in `app/stores/DataConnectionsStore.ts`, `app/stores/DataTablesStore.ts`, and `app/editor/components/DataTableInsert.tsx`.
- [X] T011 [US1] Render the inserted block from authorized cached results and expose the existing-connection behavior after collection moves in `app/editor/components/DataTableView.tsx` and `app/editor/components/DataTableNodeView.tsx`.

**Checkpoint**: The P1 workflow can be demonstrated without completing the remaining stories.

---

## Phase 4: User Story 2 - Add a table from a public file or Google Sheet (Priority: P2)

**Goal**: Allow public CSV/JSON URLs and member-authorized Google Sheets as sources while preserving the Sheets table author when teammates change its presentation.

**Independent Test**: An editor inserts a table from a public file or an authorized Google Sheet; another reader sees the cached rows. Editing a Sheets range or columns keeps its original author, while explicitly selecting the editor's account changes the author.

### Implementation for User Story 2

- [X] T012 [P] [US2] Add a read-only Google Sheets linked-account service using existing encrypted integration authentication and owner authorization in `server/services/GoogleSheets.ts`, `server/policies/integration.ts`, and `server/models/Integration.ts` integration registration.
- [X] T013 [US2] Extend source fetch and preview handling for absolute public CSV/JSON URLs and Google Sheets IDs/ranges in `server/commands/dataTables/fetchSource.ts`, `server/commands/dataTables/sources/googleSheets.ts`, `server/commands/dataTables/preview.ts`, `server/routes/api/dataTables/schema.ts`, and `server/routes/api/dataTables/dataTables.ts`; validate URLs before any request and use only the sheet author's read-only account.
- [X] T014 [P] [US2] Add public URL and Google Sheets source selection, link/range entry, preview and validation feedback to `app/editor/components/DataTableInsert.tsx` and `app/stores/DataTablesStore.ts`.
- [X] T015 [US2] Preserve the author identified by `DataTable.authorUserId` in `data-model.md` during ordinary Sheets table edits and implement the explicit “Use my Google account” ownership switch in `app/editor/components/DataTableSettings.tsx`, `app/stores/DataTablesStore.ts`, and `server/commands/dataTables/updateConfiguration.ts`.

**Checkpoint**: Public-file and Sheets sources can be inserted and shared without source access for readers.

---

## Phase 5: User Story 3 - Read, refresh, sort, and export table data (Priority: P2)

**Goal**: Serve current cached results quickly to document readers and shares, refresh them asynchronously, and support local table use and static exports.

**Independent Test**: A reader and an authorized share visitor see the latest cached result and timestamp without source credentials or a source request from the share. An editor refreshes and sees new data; readers sort/filter locally and download or export only what their permissions allow.

### Implementation for User Story 3

- [X] T016 [US3] Add transaction-safe result-key coalescing, a `dataTables.refresh` RPC, shortest-interval scheduling, background refresh jobs, and stale-result retention on failed refreshes in `server/commands/dataTables/refresh.ts`, `server/queues/tasks/RefreshDataTableTask.ts`, `server/queues/tasks/RefreshDataTablesTask.ts`, `server/queues/tasks/index.ts`, and `server/models/DataTableResult.ts`.
- [X] T017 [US3] Implement the read endpoint for authorized documents and shares, returning cached personalized results only to the matching authenticated reader and never initiating refreshes for anonymous shares in `server/routes/api/dataTables/dataTables.ts`, `server/commands/dataTables/getResult.ts`, and `server/presenters/DataTableResultPresenter.ts`.
- [X] T018 [P] [US3] Add editor refresh controls, reader-local sorting/filtering, loading/error/stale states, last-updated labels, and truncation notices in `app/editor/components/DataTableView.tsx`, `app/editor/components/DataTableNodeView.tsx`, and `app/editor/components/DataTableFilter.tsx`.
- [X] T019 [P] [US3] Add permission-gated CSV download for the currently displayed ordered columns through `server/routes/api/dataTables/exportCsv.ts`, `server/commands/dataTables/exportCsv.ts`, and `app/editor/components/DataTableCsvDownload.tsx`.
- [X] T020 [P] [US3] Render cached rows as static tables in HTML, Markdown, and PDF exports while preserving live configuration in Outline JSON and Markdown round-trips in `server/models/helpers/DocumentHelper.tsx`, `shared/editor/lib/markdown/rules.ts`, `shared/editor/lib/markdown/serializer.ts`, `shared/editor/nodes/DataTable.ts`, and `server/queues/tasks/ExportDocumentTreeTask.ts`.

**Checkpoint**: Cached reads, refresh, reader tools, and exports work for the supported document and share audiences.

---

## Phase 6: User Story 4 - Diagnose and repair a table (Priority: P3)

**Goal**: Give editors useful, credential-safe details about the last request and let them correct the configuration and retry.

**Independent Test**: An editor can inspect a successful or failed request, see safe request/response and parse details with credentials masked, correct a source path/range/column mapping, and preview or refresh again.

### Implementation for User Story 4

- [X] T021 [US4] Persist sanitized request method/URL, safe request-header values, response status/headers, timing, parse outcome, and the first 64 KiB of response body for previews and refreshes; mask authentication/header/query secrets before storage in `server/commands/dataTables/fetchSource.ts`, `server/commands/dataTables/parseResponse.ts`, and `server/models/DataTableResult.ts`.
- [X] T022 [US4] Implement the editor-authorized `dataTables.inspect` RPC response and safe cURL serialization in `server/routes/api/dataTables/dataTables.ts`, `server/commands/dataTables/inspect.ts`, and `server/presenters/DataTableInspectorPresenter.ts`.
- [X] T023 [US4] Add the Inspect panel, copy-as-cURL action, actionable source/parse errors, and editable path/range/column settings that submit a new preview or refresh in `app/editor/components/DataTableInspector.tsx`, `app/editor/components/DataTableSettings.tsx`, and `app/stores/DataTablesStore.ts`.

**Checkpoint**: Editors can diagnose and repair common request, parsing, and mapping failures without exposing source credentials.

---

## Phase 7: User Story 5 - Manage connections, access, and ownership (Priority: P3)

**Goal**: Complete admin management for connection visibility/secrets, private-network policy, removed-source retention, and Sheets ownership transitions.

**Independent Test**: Members see safe connection metadata but cannot view or change private settings. Admins replace secrets or remove a connection, control private-network access, and reassign eligible Sheets tables from a departing member.

### Implementation for User Story 5

- [X] T024 [P] [US5] Add the admin connection settings scene for create/edit/delete, collection availability, authentication method, replace-only secrets, and safe member-visible metadata in `app/scenes/Settings/DataConnections.tsx`, `app/scenes/Settings/components/DataConnectionForm.tsx`, and `app/stores/DataConnectionsStore.ts`.
- [X] T025 [P] [US5] Add the workspace private-network source-access control with self-hosted/cloud default display and persistence in `app/scenes/Settings/DataAccess.tsx`, `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts`, and `server/models/Team.ts`; ensure `server/utils/dataTables.ts` applies the effective workspace policy to connections and public links.
- [X] T026 [US5] Apply `DataConnection.deletedAt`, `DataTableResult.status`, `DataTableResult.expiresAt`, `DataTableUse.authorUserId`, and `DataTableUse.active` from `data-model.md` to mark deleted sources, preserve results for 30 days, track suspended/removed Sheets owners through their 30-day transition, and expire eligible results in `server/commands/dataTables/removeConnection.ts`, `server/commands/dataTables/ownerTransition.ts`, `server/queues/tasks/CleanupDataTableResultsTask.ts`, `server/queues/tasks/index.ts`, and `server/routes/api/dataConnections/dataConnections.ts`.
- [X] T027 [US5] Add admin listing and reassignment of eligible Sheets tables to a connected replacement owner in `server/routes/api/dataTables/dataTables.ts`, `server/commands/dataTables/reassignOwner.ts`, `server/routes/api/dataTables/schema.ts`, and `app/scenes/Settings/DataTableOwnership.tsx`.

**Checkpoint**: Admin connection, network-access, source-removal, and owner-reassignment workflows are available with safe metadata boundaries.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Finish feature-wide safety, performance, and rollout integration.

- [X] T028 Confirm the instance and workspace feature gates cover insertion, preview, refresh, result, inspection, export, and admin routes in `server/policies/dataTable.ts`, `server/routes/api/dataConnections/dataConnections.ts`, `server/routes/api/dataTables/dataTables.ts`, and `app/editor/components/DataTableInsert.tsx`.
- [X] T029 Confirm cache identity and response projection prevent cross-reader and anonymous-share leakage while equivalent source requests reuse fresh results in `server/commands/dataTables/cacheKey.ts`, `server/commands/dataTables/getResult.ts`, and `server/models/DataTableUse.ts`.
- [X] T030 Confirm request throttling, bounded response parsing, truncation status, and safe error categories are consistently applied to preview and manual refresh flows in `server/routes/api/dataTables/dataTables.ts`, `server/middlewares/rateLimiter.ts`, and `server/commands/dataTables/parseResponse.ts`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 has no dependencies.
- **Foundational (Phase 2)**: T002–T005 depend on T001 and block all story implementation.
- **User Stories (Phases 3–7)**: Each story depends on the foundation. The core story flows should be delivered in priority order; US2 builds on the source preview/insertion flow from US1, US3 builds on persisted results and source support, US4 builds on request/preview/refresh behavior, and US5 completes management and lifecycle workflows.
- **Polish (Phase 8)**: T028–T030 depend on the story implementations they reconcile.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2; standalone MVP slice for connection-backed insertion and reader display.
- **US2 (P2)**: Depends on US1 preview, insertion, and result configuration flows.
- **US3 (P2)**: Depends on US1 persisted results and US2 source normalization where those sources are enabled.
- **US4 (P3)**: Depends on US1 preview and US3 refresh behavior.
- **US5 (P3)**: Depends on US1 connection entities and US2 Sheets ownership support.

### Parallel Opportunities

- In Phase 2, T003 and T004 can be developed independently after T002's schema decisions are fixed; T005 follows route module creation.
- In US1, T006 can proceed independently from server tasks; T007 and T008 can be developed in separate command/route files after foundational types/models exist.
- In US2, T012 and T014 can proceed in parallel after US1; T013 integrates the service and preview contract.
- In US3, T018, T019, and T020 can proceed in parallel after T017 settles the result contract and cached-read behavior.
- In US4, T021 establishes the sanitized snapshot shape, followed by T022 and T023.
- In US5, T024 and T025 can proceed in parallel after the team preference/API shape is available; T026 and T027 follow lifecycle/ownership persistence.

## Parallel Example: User Story 1

```text
Task T006: Define and register the shared dataTable node in shared/types/DataTable.ts and shared/editor/nodes/DataTable.ts
Task T007: Implement bounded CSV/JSON parsing in server/commands/dataTables/fetchSource.ts and server/commands/dataTables/parseResponse.ts
Task T008: Implement collection-aware connection RPCs in server/routes/api/dataConnections/dataConnections.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1 connection-backed preview, insertion, and cached reader rendering.
3. Validate US1's independent test criterion and deliver the P1 workflow.

### Incremental Delivery

1. Add US2 public URL and Google Sheets sources.
2. Add US3 refresh, reader controls, shares, downloads, and static exports.
3. Add US4 diagnostics and repair actions.
4. Add US5 admin lifecycle, private-network preference, and Sheets ownership management.
5. Complete the cross-cutting checks in Phase 8.
