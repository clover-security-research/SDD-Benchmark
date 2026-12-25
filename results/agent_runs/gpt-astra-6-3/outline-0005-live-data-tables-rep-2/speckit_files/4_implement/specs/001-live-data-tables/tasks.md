# Tasks: Live Data Tables

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [contracts/api.md](contracts/api.md) and [quickstart.md](quickstart.md). Paths start at repository root. Field references preserve the record and descriptive field names in [data-model.md](data-model.md). Apply its UUID, timestamp, team isolation and transition rules throughout.

## Format and path conventions

Sequential IDs give execution order. [P] marks independent work within the indicated wave. Story labels identify acceptance scope. Write collocated Vitest checks first and pass them before leaving each phase.

## Phase 1: Setup

- [X] T001 Verify Node and Yarn pins in package.json, install immutably and prepare isolated PostgreSQL, Redis, partner clock and test accounts per specs/001-live-data-tables/quickstart.md.

- [X] T002 Build counted HTTP fixtures with pagination, delays, streaming and configurable response shapes in server/test/dataTableSource.ts.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Implement the default-on operator switch in server/env.ts and UTC partner allowlist and GA boundaries from FR-18 in server/utils/dataTablesEnabled.ts, exposing effective capability via server/presenters/team.ts.

- [X] T004 [P] Define strict versioned Zod settings and safe result DTOs in shared/types/liveDataTable.ts following data-model.md `LiveDataTable node v1.blockId`, `LiveDataTable node v1.source union`, `LiveDataTable node v1.ordered unique field keys with labels`, `LiveDataTable node v1.interval minutes`, `LiveDataTable node v1.connectionId`, `LiveDataTable node v1.relative path/query`, `LiveDataTable node v1.absolute public URL`, `LiveDataTable node v1.spreadsheetId`, `LiveDataTable node v1.A1 range`, `LiveDataTable node v1.authorId`, `LiveDataTable node v1.array of property/index segments`.

- [X] T005 Generate transactional migrations with yarn sequelize migration:create for each persistence task below, starting with server/models/TableBinding.ts and revision grants. Add lineage indexes and uniqueness following data-model.md `TableBinding.teamId`, `TableBinding.documentId`, `TableBinding.blockId`, `TableBinding.canonical settings digest`, `TableBinding.source lineage`, `TableBinding.generation`, `TableBinding.active flag`, `TableBinding.revision reference`, `TableBinding.verified grant`.

- [X] T006 Implement digest records and immutable success versions in server/models/TableResult.ts with encrypted payloads and deadline indexes following data-model.md `TableResult.teamId`, `TableResult.keyed request digest`, `TableResult.generation`, `TableResult.lease expiry`, `TableResult.lastSuccessAt`, `TableResult.encrypted normalized rows and headings`, `TableResult.partial reason`, `TableResult.latestAttemptAt`, `TableResult.sanitized failure code`, `TableResult.encrypted masked diagnostics`, `TableResult.grace deadlines`.

- [X] T007 Add audience uniqueness, due and fanout indexes and compatible success references in server/models/TableUsage.ts following data-model.md `TableUsage.bindingId`, `TableUsage.audience`, `TableUsage.viewerId`, `TableUsage.lastViewedAt`, `TableUsage.resultId`, `TableUsage.interval`, `TableUsage.nextDueAt`.

- [X] T008 Register models in server/models/index.ts and implement gated current-document authorization in server/policies/dataTable.ts. Resolve slugs to UUIDs, check membership, block presence and read/edit scope before lookup. Require strict validated POST, CSRF, private no-store responses and safe errors across all RPCs in server/routes/api/dataTables/schema.ts.

**Checkpoint** — Migrate the test database and confirm disabled access fails before lookup.

## Phase 3: User Story 1 - Publish inventory from a reusable connection (Priority: P1)

**Goal** — Publish inventory from a reusable connection.

**Independent test** — Connect a test inventory source, publish a warehouse table and change the source quantity. Verify scenario 1 in [quickstart.md](quickstart.md).

### Tests

- [X] T009 [P] [US1] Cover all dataConnections methods, admin boundaries, replacement, audits, collection moves and deletion deadlines in server/routes/api/dataConnections/dataConnections.test.ts.

- [X] T010 [P] [US1] Cover preview, bind, results and refresh contracts, conflicts, slug persistence, revoked access, limits and rollout in server/routes/api/dataTables/dataTables.test.ts.

- [X] T011 [P] [US1] Exercise quickstart scenario 5 HTTP boundaries, pagination, network policy, prefix confinement and credential containment in server/utils/dataTableFetch.test.ts.

- [X] T012 [P] [US1] Verify settings-only serialization and collaborative ID repair in shared/editor/nodes/LiveDataTable.test.ts.

### Implementation

- [X] T013 [US1] Implement deployment defaults and queued authority invalidation in server/models/Team.ts following data-model.md `Team preferences.reachInternalServices`, `Team preferences.policy epoch`.

- [X] T014 [US1] Persist encrypted connections and selected collection joins in server/models/DataConnection.ts with deletion tombstones following data-model.md `DataConnection.teamId`, `DataConnection.creatorId`, `DataConnection.name`, `DataConnection.HTTP(S) base URL`, `DataConnection.auth kind`, `DataConnection.key name`, `DataConnection.encrypted replacement-only credential JSON`, `DataConnection.sendIdentity`, `DataConnection.allCollections`, `DataConnection.authorizationVersion`, `DataConnection.deletedAt`, `DataConnection.connectionId`, `DataConnection.collectionId`.

- [X] T015 [US1] Build bounded GET in server/utils/dataTableFetch.ts beside server/utils/fetch.ts. Enforce plan prefix, collision, proxy and resolved address rules on every hop, rebuild FR-02 auth only within scope, abort streamed overflow and timeouts, enforce redirect limits and suppress raw logging.

- [X] T016 [US1] Implement continuation priority, relative links, loop detection, aggregate limits and lookahead per plan in server/utils/dataTablePages.ts. Decode CSV with @fast-csv/parse and bounded JSON, discover nested arrays and distinguish empty, malformed and missing fields.

- [X] T017 [US1] Implement member list and document picker, admin info/create/update/delete/test and setInternalAccess in server/routes/api/dataConnections/dataConnections.ts with server/presenters/dataConnection.ts. Test draft or saved overrides, enforce replacement, audit actor/team, invalidate incompatible work and freeze deleted sources with read-time expiry.

- [X] T018 [US1] Register the atom in shared/editor/nodes/index.ts and implement inert fallback and RepairPlugin identity repair in shared/editor/nodes/LiveDataTable.ts.

- [X] T019 [US1] Stage editor approvals and reconcile matching commits in server/commands/tableBindingReconciler.ts across server/commands/documentUpdater.ts and collaborative persistence. Normalize IDs, reject stale generations, preserve moves, remove inactive usage, detach incompatible results and populate once after commit with nonfatal enqueue.

- [X] T020 [US1] Implement initial and forced loads in server/commands/loadDataTable.ts. Recheck authority before calls and writes, preserve dated success on failures, validate each projection separately and return only selected columns via server/presenters/dataTable.ts.

- [X] T021 [US1] Mount both routers in server/routes/api/index.ts and implement preview, bind, results and refresh in server/routes/api/dataTables/dataTables.ts with separate Redis.ephemeralClient rolling limits, Retry-After, unpublished previews and selection checks. Preserve safe settings in server/presenters/document.ts.

- [X] T022 [P] [US1] Wire Settings → Data in app/scenes/Settings/Data.tsx with member metadata, admin forms, test status, network preference and deletion controls.

- [X] T023 [P] [US1] Implement batched authorized results, invalidation on scope changes and coalesced forced follow-up in app/stores/DataTablesStore.ts and register in app/stores/RootStore.ts.

- [X] T024 [US1] Add gated /data connection flow to app/editor/menus/block.tsx and app/editor/components/DataTableWizard.tsx with path, preview, array selection, ordered labels, all intervals, retry guidance and reload on conflict.

- [X] T025 [US1] Register app/editor/nodes/LiveDataTable.tsx with responsive windowed table styles, escaped cells, relative timestamps, empty/partial/stale/unavailable/unloaded/removed states and editor-only configuration and Refresh now.

## Phase 4: User Story 2 - Add and read a public dataset (Priority: P1)

**Goal** — Add and read a public dataset.

**Independent test** — Insert a public regions file and open the document as a viewer and through a custom-domain share. Verify scenario 2 in [quickstart.md](quickstart.md).

### Tests

- [X] T026 [P] [US2] Verify public link isolation, covering and revoked shares, custom domains and CSV rights in server/routes/api/dataTables/dataTables.test.ts.

- [X] T027 [P] [US2] Check stable ordering, hidden key rejection and filter parity in shared/utils/tableView.test.ts.

### Implementation

- [X] T028 [US2] Add credential-free public URL retrieval to server/utils/dataTableFetch.ts and link selection to app/editor/components/DataTableWizard.tsx using the same policy and parser.

- [X] T029 [US2] Resolve covering shares with loadPublicShare and host team in server/policies/dataTable.ts. Include safe settings in shared document payloads and enforce saved-only results without scheduling in server/routes/api/dataTables/dataTables.ts.

- [X] T030 [US2] Implement stable sort and case-insensitive substring filtering in shared/utils/tableView.ts and saved-only dataTables.csv in server/routes/api/dataTables/dataTables.ts with download checks, visible keys, UTF-8 quoting and formula neutralization.

- [X] T031 [US2] Add per-view accessible sort/filter and ordered CSV download to app/editor/nodes/LiveDataTable.tsx. Pass share context through app/stores/DataTablesStore.ts and hide visitor actions that require editing.

## Phase 5: User Story 3 - Keep repeated and personal tables current (Priority: P1)

**Goal** — Keep repeated and personal tables current.

**Independent test** — Open thirty copies of one release table concurrently and compare two members’ rota tables. Verify scenario 3 in [quickstart.md](quickstart.md).

### Tests

- [X] T032 [P] [US3] Simulate thirty concurrent opens, mixed intervals, eviction, dormant resume, retries and revoked queued authority in server/queues/tasks/RefreshDataTablesTask.test.ts.

- [X] T033 [P] [US3] Check identity headers, account changes, anonymous sign-in and cross-team isolation in server/routes/api/dataTables/dataTables.test.ts.

### Implementation

- [X] T034 [US3] Enable identity opt-in in app/scenes/Settings/Data.tsx and derive both FR-10 headers from the current authorized viewer in server/utils/dataTableFetch.ts. Reject anonymous personal lookup with sign-in state.

- [X] T035 [US3] Implement data-model.md transition 3 digest and shortest active freshness in server/commands/loadDataTable.ts. Combine automatic reads via ephemeral Redis leases and durable generation checks, serve warm snapshots immediately and isolate personal usage and attempts.

- [X] T036 [US3] Record signed-in views and resume due usage in server/routes/api/dataTables/dataTables.ts. Implement indexed five-minute scans, manual exclusion, viewer reauthorization, retry suppression until next tick and ID/generation-only jobs in server/queues/tasks/RefreshDataTablesTask.ts.

- [X] T037 [US3] Extend interval and staggering in server/queues/tasks/base/CronTask.ts and register internal and external execution in server/services/cron.ts, server/routes/api/cron/schema.ts and server/routes/api/cron/cron.ts.

- [X] T038 [US3] Add bounded cleanup for expired frozen references, orphan versions and diagnostics in server/queues/tasks/CleanupDataTablesTask.ts and register alongside refresh.

## Phase 6: User Story 4 - Share and transfer a private Sheet (Priority: P1)

**Goal** — Share and transfer a private Sheet.

**Independent test** — Publish a private KPI range, edit it as a colleague and suspend its author. Verify scenario 4 in [quickstart.md](quickstart.md).

### Tests

- [X] T039 [P] [US4] Test single-use callback state, scope, renewal and disconnect in plugins/google/server/sheets.test.ts.

- [X] T040 [P] [US4] Test googleStatus, disconnect, bind takeover, needsOwner, proposeTransfer and acceptTransfer with mixed outcomes, row boundaries and suspension races in server/routes/api/dataTables/dataTables.test.ts.

### Implementation

- [X] T041 [US4] Persist linked authorization and active uniqueness in server/models/SheetsGrant.ts following data-model.md `Sheets grant.teamId`, `Sheets grant.userId`, `Sheets grant.provider subject`, `Sheets grant.IntegrationAuthentication id`, `Sheets grant.grant generation`, `Sheets grant.state`, `Sheets grant.disconnectedAt`, `Sheets grant.offboardedAt`.

- [X] T042 [US4] Persist pending batches in server/models/SheetsTransfer.ts following data-model.md `Transfer records.proposer`, `Transfer records.successor`, `Transfer records.accepted binding versions`, `Transfer records.expiry`, `Transfer records.individual outcomes`.

- [X] T043 [US4] Implement both /auth/google-sheets routes in plugins/google/server/sheets.ts using session-bound state, member/team checks and separate read-only IntegrationAuthentication. Add googleStatus and local-first disconnect in server/routes/api/dataTables/dataTables.ts.

- [X] T044 [US4] Implement fixed-endpoint bounded ranges with headings and lookahead in server/commands/loadSheet.ts. Lock renewal, recheck active grant per call and integrate preview and load in server/commands/loadDataTable.ts.

- [X] T045 [US4] Freeze immediately on disconnect, suspension or removal via server/models/User.ts and server/models/SheetsGrant.ts. Apply transition 5 deadlines on reads and allow verified same-subject reconnect.

- [X] T046 [US4] Implement admin needsOwner/proposeTransfer and named successor acceptTransfer in server/routes/api/dataTables/dataTables.ts. Preserve authorship on edits and atomically commit verified takeover or consented transfer with initial rows and individual outcomes in server/commands/transferSheet.ts.

- [X] T047 [P] [US4] Wire consent and disconnect in app/scenes/Settings/GoogleSheets.tsx and Needs a new owner, proposals, acceptance and outcomes in app/scenes/Settings/Data.tsx.

- [X] T048 [P] [US4] Add Sheets range selection and Use my Google account in app/editor/components/DataTableWizard.tsx and editor Reconnect Google in app/editor/nodes/LiveDataTable.tsx.

## Phase 7: User Story 5 - Diagnose a failed table (Priority: P2)

**Goal** — Diagnose a failed table.

**Independent test** — Preview a missing path and then change the shape of a previously valid response. Verify scenario 5 in [quickstart.md](quickstart.md).

### Tests

- [X] T049 [P] [US5] Test inspect and preview audience restrictions, mapping failures and recovery in server/routes/api/dataTables/dataTables.test.ts.

- [X] T050 [P] [US5] Verify echoed secrets, cookies, identity, truncation and shell quoting in server/utils/tableDiagnostics.test.ts.

### Implementation

- [X] T051 [US5] Capture contract attempt fields and bounded body in server/utils/tableDiagnostics.ts. Mask before storage, omit uncertain fragments and generate placeholder cURL with shell escaping.

- [X] T052 [US5] Integrate safe capture across HTTP and Sheets in server/commands/loadDataTable.ts. Persist latest encrypted attempt separately from success and return isolated preview diagnostics and editor-only inspect in server/routes/api/dataTables/dataTables.ts.

- [X] T053 [US5] Expose Inspect from preview and block menu through app/editor/components/TableInspect.tsx with copy action, affected fields, correction and refresh that clears resolved warnings.

## Phase 8: User Story 6 - Reuse and export tables (Priority: P2)

**Goal** — Reuse and export tables.

**Independent test** — Duplicate a document and round-trip it through Markdown and JSON. Verify scenario 6 in [quickstart.md](quickstart.md).

### Tests

- [X] T054 [P] [US6] Test nested list and quote Markdown round trips, malformed fallback and independent IDs in shared/editor/nodes/LiveDataTable.test.ts.

- [X] T055 [P] [US6] Verify provenance, revoked grants, restores, templates and cross-team imports in server/commands/tableBindingReconciler.test.ts.

- [X] T056 [P] [US6] Check offline static formats, private personal rows and JSON configuration in server/queues/tasks/ExportDocumentTreeTask.test.ts.

### Implementation

- [X] T057 [US6] Implement transition 2 signed team provenance and origin checks in server/commands/tableBindingReconciler.ts. Revalidate historical grants on restore and require fresh selection for unverified or unavailable sources.

- [X] T058 [US6] Mint independent bindings in server/commands/documentDuplicator.ts and server/commands/documentImporter.ts, keep templates dormant until instantiation and route paste through verified copy in app/editor/nodes/LiveDataTable.tsx.

- [X] T059 [US6] Pair versioned base64url metadata with adjacent Markdown snapshot in shared/editor/nodes/LiveDataTable.ts. Emit leading blank separately and consume valid pairs once in a linear parser pass, preserving readable fallback.

- [X] T060 [US6] Build temporary saved-only projections in server/commands/exportDataTables.ts for server/routes/api/documents/documents.ts and server/queues/tasks/ExportDocumentTreeTask.ts before HTML, PDF and Markdown serialization. Restrict personal rows to own private exports and retain signed settings in server/queues/tasks/ExportJSONTask.ts.

- [X] T061 [US6] Render all permitted saved rows without virtualization or upstream activity for browser print and Save as PDF in app/editor/nodes/LiveDataTable.tsx.

## Phase 9: Polish and cross-cutting concerns

- [X] T062 Instrument FR-19 safe load fields and aggregate source errors, reuse and retrieval p95 in server/utils/dataTableMetrics.ts and server/commands/loadDataTable.ts.

- [X] T063 Run focused yarn test suites above, yarn tsc and yarn lint per specs/001-live-data-tables/quickstart.md. Exercise all seven scenarios including operator disablement across workers, exports and UI, and fix regressions.

- [X] T064 Record paired performance, concurrency, isolation and ten-editor repair results in specs/001-live-data-tables/quickstart.md and define SC-01–03 cohort, load and quarterly support reports for post-release measurement.

## Dependencies & execution order

Setup → Foundation → US1 → {US2, US3} → US4 → {US5, US6} → Polish.

US2 builds on publication. US3 needs the same loader and must preserve US2 share isolation. Merge their shared route edits in ID order. US4 uses scheduled authorization and the picker. US5 and US6 need all source types and can proceed independently with coordinated editor changes. Apply T003 to every new entry point including jobs and exports. Run each phase’s independent check before integrating dependents.

## Parallel examples by story

| Story | Concurrent tasks after prerequisites |
|---|---|
| US1 | T009–T012 cover separate contracts and layers. After T021 pair T022 with T023. |
| US2 | T026 API permissions and T027 view transforms |
| US3 | T032 worker scheduling and T033 audience isolation |
| US4 | T039 consent and T040 transfers. After T046 pair T047 with T048. |
| US5 | T049 inspector access and T050 redaction |
| US6 | T054 editor, T055 binding and T056 export checks |

## Implementation strategy

For the MVP, complete T001–T025 and demonstrate inventory publication, refresh and move retention in a gated fixture. Keep incomplete source options hidden. Deliver public links, scheduled reuse and Sheets in successive P1 increments. Add diagnostics and portability before release. Split parallel waves by file ownership and serialize changes to common modules. Use T062–T064 for release evidence and schedule longitudinal measurements for their specified windows.
