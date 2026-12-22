---
description: "Implementation checklist for Live Data Tables"
---

# Tasks for Live Data Tables

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interfaces](contracts/interfaces.md), and [validation quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Tasks marked [P] can run together when their listed prerequisites are complete. Model citations use the entity and field names in the design table.

## Phase 1 — Setup

- [X] T001 Add default-enabled instance and design-partner/GA workspace rollout configuration in `server/env.ts`, `.env.sample`, and `server/utils/liveDataAvailability.ts`. Expose server-evaluated capability to client entry points and reuse it in RPC, public rendering, export and worker paths.

## Phase 2 — Foundational prerequisites

- [X] T002 Create the migration with Sequelize CLI using the planned path `server/migrations/20261209120000-create-live-data-tables.js`. Add tables, foreign keys, uniqueness and scheduler/invalidation indexes for the five PostgreSQL entities plus connection availability and saved diagnostics. Keep persisted source details out of document content.
- [X] T003 [P] Implement `server/models/DataConnection.ts`, `server/models/LiveDataConfiguration.ts`, and `server/models/LiveDataOccurrence.ts`. Enforce [data-model.md](data-model.md) fields Data connection.UUID, Data connection.workspace, Data connection.creator, Data connection.name, Data connection.base URL, Data connection.auth kind, Data connection.encrypted secret values, Data connection.availability mode, Data connection.identity opt-in, Data connection.authorization generation, Data connection.removal time, Data connection.selected collections, Table configuration version.opaque UUID, Table configuration version.workspace, Table configuration version.source type, Table configuration version.connection ID, Table configuration version.protected URL, Table configuration version.Sheets resource/range, Table configuration version.array selector, Table configuration version.header mode, Table configuration version.ordered columns and aliases, Table configuration version.interval, Table configuration version.grant reference, Table occurrence.document/block unique key, Table occurrence.workspace, Table occurrence.configuration version, Table occurrence.accepted binding, Table occurrence.active state, and Table occurrence.lifecycle timestamps.
- [X] T004 [P] Implement durable results and latest attempts in `server/models/LiveDataResult.ts` and `server/models/LiveDataDiagnostic.ts`, using [data-model.md](data-model.md) fields Stored result.workspace, Stored result.canonical request digest, Stored result.authorization partition, Stored result.normalized source rows, Stored result.source fields, Stored result.successful update time, Stored result.last qualifying view, Stored result.truncation state, Stored result.eligibility/expiry, Stored result.next due, Fetch diagnostic.context, Fetch diagnostic.request digest, Fetch diagnostic.method, Fetch diagnostic.sanitized URL/headers, Fetch diagnostic.response metadata, Fetch diagnostic.duration, Fetch diagnostic.safe bounded diagnostic, and Fetch diagnostic.parse outcome. Keep diagnostics independent of successful rows and use editor-keyed expiring Redis storage for drafts per Fetch diagnostic.editor-keyed expiring storage.
- [X] T005 [P] Implement the shared block schema and local ID repair using `shared/editor/nodes/LiveDataTable.ts`, `shared/editor/nodes/index.ts`, and `shared/editor/plugins/RepairPlugin.ts`. Enforce [data-model.md](data-model.md) fields Live data block.table UUID, Live data block.opaque configuration version reference, and Live data block.safe display attributes. Preserve an existing occurrence ID and repair duplicate/pasted IDs.
- [X] T006 [P] Implement common bounded retrieval in `server/utils/liveDataFetch.ts` and `server/utils/liveDataDestination.ts` with `server/utils/requestFilteringAgent.ts`. Check DNS/address and proxy enforcement at connection time and each hop, apply operator plus workspace approval for internal destinations, bind protected values to authorized origins, require HTTPS for sensitive requests, and disable raw transport logging. Implement header/JSON next links, CSV/JSON normalization, streaming byte and time limits, redirect/page/row caps and truncation from FR-004 and research.
- [X] T007 Register the persistence models in `server/models/index.ts` and implement committed occurrence reconciliation in `server/commands/reconcileLiveDataOccurrences.ts`, `server/collaboration/PersistenceExtension.ts`, and `server/models/Document.ts`. Use transactional upserts/deactivation, prove copy provenance, preserve history, and cover collaborative saves and server-side create/update, duplication, template, move and restore paths.
- [X] T008 Implement contextual authorization and request keys in `server/commands/resolveLiveData.ts`, `server/utils/liveDataRequestKey.ts`, and `server/policies/liveData.ts`. Resolve committed occurrence/version against current document, revision or share access. Validate new selection separately from accepted bindings. Use keyed digests, preserve meaningful query order/repeated keys and exclude mapping and interval from reuse keys per the data model.
- [X] T009 Implement stored-result projection and fenced refresh in `server/commands/refreshLiveData.ts`, `server/commands/readLiveDataResults.ts`, and `server/presenters/liveData.ts`. Coalesce with ephemeral Redis locks, validate authorization before outbound access and publication, fence late writes transactionally, preserve successful rows/timestamp on failure, enforce retention at read time, and project visible columns and per-block states.
- [X] T010 Implement cold-read and periodic jobs in `server/queues/tasks/RefreshLiveDataTask.ts`, `server/queues/tasks/ScheduleLiveDataTask.ts`, `server/queues/tasks/index.ts`, and `server/services/cron.ts`. Queue eligible signed-in cold reads, scan bounded batches every five minutes for contexts viewed in the last seven days, use the shortest active automatic interval and elapsed 24-hour daily cadence, and exclude manual-only contexts from recurring work.

## Phase 3 — US1 · Connect inventory data once and reuse it (P1)

**Goal** — An admin manages a reusable connection and editors insert its data in eligible documents.

**Independent test** — Preview, map, and insert one scoped HTTP source in two documents. Open both as a reader, confirm a single fetch, then move one and verify the block works while its picker omits the connection.

- [X] T011 [P] [US1] Add API contract coverage in `server/routes/api/liveData/liveData.test.ts` for connection management, picker scope, preview/configure, refresh limits, batched reads and download permissions, concurrent reuse, persistence after Redis loss, move/copy and retention.
- [X] T012 [P] [US1] Cover HTTP destination policy and bounded retrieval in `server/utils/liveDataFetch.test.ts` using controlled fixtures for safe pagination, rejected hops, origin-bound credentials, timeouts and aggregate limits.
- [X] T013 [P] [US1] Cover node identity, duplicate repair, history and safe attributes in `shared/editor/nodes/LiveDataTable.test.ts`.
- [X] T014 [US1] Implement validated `dataConnections.list/create/update/delete/test` in `server/routes/api/dataConnections/dataConnections.ts`, `server/routes/api/dataConnections/schema.ts`, `server/commands/manageDataConnection.ts`, and `server/policies/index.ts`. Gate admin mutations, keep secrets write-only, verify collection workspace, test proposed settings with a sanitized GET, audit changes, and serialize authorization invalidation and source tombstone retention.
- [X] T015 [US1] Implement managed HTTP `liveData.preview/configure/results/refresh/download` in `server/routes/api/liveData/liveData.ts`, `server/routes/api/liveData/schema.ts`, and `server/routes/api/index.ts`. Scope draft preview to editors and 50 rows without publishing results, use optimistic version conflicts, separate preview/refresh rate limits, authorize bounded batch reads, and validate download indices/order/result version.
- [X] T016 [P] [US1] Add Settings → Data administration in `app/scenes/Settings/Data.tsx` and `app/routes/settings.tsx` for source credentials, status testing, availability, deletion and internal reach. Use the agreed RPC schemas.
- [X] T017 [P] [US1] Add the source/preview/mapping/interval editor flow and register `/data` in `app/editor/components/LiveDataTableDialog.tsx` and `app/editor/extensions/BlockMenu.tsx` using the agreed RPC schemas.
- [X] T018 [US1] Integrate the node view, document-scoped batched reads, safe states and editor refresh in `app/editor/extensions/LiveDataTable.tsx`, `app/editor/index.tsx`, and `app/stores/LiveDataStore.ts`. Implement accessible table rendering, temporary sorting/filtering and permission-aware CSV download of displayed rows.

## Phase 4 — US2 · Publish current reference data from a link (P1)

**Goal** — Editors publish public CSV/JSON tables through shares and portable exports.

**Independent test** — Insert CSV and JSON fixtures, open a custom-domain share anonymously, sort/filter and download where allowed, then export and re-import across same and foreign workspaces.

- [X] T019 [P] [US2] Extend contract checks in `server/routes/api/liveData/liveData.test.ts` for public link preview/configure, anonymous custom-domain stored-only reads and share downloads; cover portable nested Markdown and export/import roundtrips in `server/models/helpers/DocumentHelper.test.ts` and `shared/editor/nodes/LiveDataTable.test.ts`.
- [X] T020 [US2] Implement public link preview/configure and share result/download branches in `server/routes/api/liveData/liveData.ts`, `server/routes/api/liveData/schema.ts`, and `server/commands/shareLoader.ts`. Validate source type, selectors and header mode; use share host and ancestry checks and stored-only responses.
- [X] T021 [P] [US2] Extend the insertion dialog and shared reader in `app/editor/components/LiveDataTableDialog.tsx`, `app/scenes/Shared/Document.tsx`, and `app/stores/LiveDataStore.ts` for public sources, share-scoped batch reads, update age and unloaded or unavailable states.
- [ ] T022 [P] [US2] Implement eligibility-aware static projection for single document and queued HTML, Markdown and PDF exports in `server/models/helpers/DocumentHelper.tsx`, `server/routes/api/documents/documents.ts`, and `server/queues/tasks/ExportDocumentTreeTask.ts`. Use explicit export context and apply document download policy without contacting the source.
- [X] T023 [US2] Implement versioned Markdown metadata and portable JSON configuration in `shared/editor/nodes/LiveDataTable.ts`, `server/queues/tasks/ExportJSONTask.ts`, `server/commands/documentImporter.ts`, and `server/queues/processors/JSONImportsProcessor.ts`. Preserve nested Markdown structure and safe configuration; rebind only after checking workspace and provenance, otherwise produce setup-required blocks.

## Phase 5 — US3 · Share a private Google Sheets range (P1)

**Goal** — A private range uses the original owner's grant until an authorized replacement takes over.

**Independent test** — Insert a private range and edit it as a second editor without Sheet access. Exercise disconnect, suspension/removal, retained rows, and replacement with a consenting account that can read the range.

- [X] T024 [P] [US3] Add consent, ownership, range change, revocation/fencing and bulk reassignment contract tests in `server/routes/api/liveData/googleSheets.test.ts`.
- [X] T025 [US3] Implement the dedicated read-only Sheets OAuth flow and serialized renewal in `server/routes/api/liveData/googleSheets.ts`, `server/routes/api/index.ts`, `server/commands/manageGoogleSheetsGrant.ts`, `server/models/GoogleSheetsGrant.ts`, and `server/models/index.ts`. Bind callback state to member/workspace and enforce [data-model.md](data-model.md) fields Google Sheets grant.UUID, Google Sheets grant.workspace/member, Google Sheets grant.provider account reference, Google Sheets grant.encrypted refresh token, Google Sheets grant.generation, and Google Sheets grant.disconnected/offboarded timestamp.
- [X] T026 [US3] Add Sheets selection, bounded range reads, original-grant preservation, self-claim and consent-based bulk reassignment with per-table range checks in `server/routes/api/liveData/liveData.ts`, `server/utils/liveDataSheets.ts`, and `server/commands/reassignLiveDataTables.ts`. Audit ownership changes and resolve refreshed rows in the new authorization context.
- [X] T027 [US3] Wire disconnect, member suspension and removal to serialized invalidation in `server/commands/manageGoogleSheetsGrant.ts`, `server/models/User.ts`, and `server/commands/readLiveDataResults.ts`. Prevent new retrieval and late writes, freeze eligible offboarding rows for 30 days and retain regular disconnect rows per the data model.
- [X] T028 [P] [US3] Implement member consent and admin Needs a new owner screens in `app/scenes/Settings/DataGoogleSheets.tsx` and `app/scenes/Settings/components/LiveDataOwnership.tsx` against the contract.
- [X] T029 [US3] Integrate Sheets link/range/header input, reconnect prompt and Use my Google account in `app/editor/components/LiveDataTableDialog.tsx` and `app/editor/extensions/LiveDataTable.tsx`.

## Phase 6 — US4 · Debug and repair a table (P2)

**Goal** — Editors can diagnose preview and saved failures and fix them without seeing protected values.

**Independent test** — Preview a failing path, inspect and copy its replay template, verify account isolation, then correct the path/mapping and refresh successfully.

- [X] T030 [P] [US4] Add inspect, redaction, draft isolation and last-success preservation contract coverage in `server/routes/api/liveData/liveData.test.ts`.
- [X] T031 [US4] Implement safe attempt capture and replay template generation in `server/utils/liveDataDiagnostics.ts` and `server/utils/liveDataFetch.ts`. Record method, allowlisted URL/headers and response metadata, status, duration, parse outcome and at most 64 KB of reliably sanitized diagnostics. Use placeholders for protected values and omit unclassifiable content.
- [X] T032 [US4] Wire editor-only `liveData.inspect` in `server/routes/api/liveData/liveData.ts` and `server/routes/api/liveData/schema.ts`. Resolve saved attempts in the same authorized partition, require ownership of draft tokens, and capture both successful and failed previews and refreshes independently of stored rows.
- [X] T033 [P] [US4] Build the inspector presentation and Copy as cURL control in `app/editor/components/LiveDataInspector.tsx` against the interface contract.
- [X] T034 [US4] Connect draft and saved inspector views to editing and retry controls in `app/editor/components/LiveDataTableDialog.tsx` and `app/editor/extensions/LiveDataTable.tsx`.

## Phase 7 — US5 · Read a personalized rota (P2)

**Goal** — Each signed-in reader sees their own result and anonymous/static output uses the signed-in-only placeholder.

**Independent test** — Read and refresh one table as two users with distinct fixture responses, then share, export and revoke one reader before a scheduled run.

- [X] T035 [P] [US5] Add reader partition, identity destination, revocation, refresh and share/download contract coverage in `server/routes/api/liveData/personalized.test.ts`; cover personalized placeholders in `server/models/helpers/DocumentHelper.test.ts`.
- [X] T036 [US5] Implement approved HTTPS identity delivery in `server/utils/liveDataDestination.ts`, `server/utils/liveDataFetch.ts`, `server/commands/resolveLiveData.ts`, and `server/queues/tasks/RefreshLiveDataTask.ts`. Derive documented headers from the authorized reader, scope results and diagnostics by reader, enforce origin restrictions on every hop, and reauthorize scheduled contexts.
- [X] T037 [P] [US5] Add admin reader identity opt-in in `app/scenes/Settings/Data.tsx` and mutation validation/audit in `server/commands/manageDataConnection.ts`; invalidate previous authorization generations on changes.
- [X] T038 [US5] Apply signed-in-only share and export projection in `server/commands/readLiveDataResults.ts`, `server/models/helpers/DocumentHelper.tsx`, and `app/editor/extensions/LiveDataTable.tsx`. Apply the same partition and eligibility rules to CSV delivery and inspector access.

## Phase 8 — Polish and cross-cutting validation

- [X] T039 Instrument low-cardinality adoption, reuse, error, latency and volume metrics in `server/logging/Metrics.ts`, `server/commands/refreshLiveData.ts`, and `server/commands/readLiveDataResults.ts`. Capture operational attempt metadata without protected values or reader IDs, and provide signals for offline support comparisons against pre-release baselines.
- [ ] T040 Run `specs/001-live-data-tables/quickstart.md`, targeted Vitest files, `yarn tsc --noEmit` and `yarn lint`. Verify rollout including queued work, limits, privacy, lifecycle and three insertion flows. Compare matched stored-result document load medians and stored-read reuse against SC-002 and SC-005.

## Dependencies and execution order

- T001 → T002 → T003–T006. After those tasks, follow T007 → T008 → T009 → T010.
- Foundation → US1. After US1, US2 and US3 each build on the source-neutral interfaces. Integrate shared route and dialog changes serially. US4 needs US1's preview and refresh. US5 needs US1's managed connections, US2's share and export paths, and US4's diagnostics for personalized inspection. Run the final validation after all stories.
- Start with each story's contract and regression checks, then implement server and UI changes and verify the independent scenario. UI work marked [P] may use the agreed contract while separate server files are in progress.

## Parallel execution examples

| Story | Parallel work |
|---|---|
| US1 | T011, T012 and T013 cover independent test files. After RPC schema agreement, T016 and T017 can proceed together. |
| US2 | After T019 and schema agreement, T021 can proceed alongside T022. |
| US3 | After T024 and contract agreement, T028 can proceed alongside T025. |
| US4 | After T030, T033 can proceed alongside T031. |
| US5 | After T035, T037 can proceed alongside T036. |

## Implementation strategy

Complete setup and the foundation, then demo US1 as the MVP with a shared managed HTTP connection, reuse across documents, and collection-move behavior. Deliver public links and exports, Google ownership, diagnostics, and personalized results as separately verified increments. Use the quickstart for final end-to-end validation.


## Implementation validation

- PostgreSQL migration applied, rolled back, and reapplied on the local test database.
- The local matched-document probe measured a stored live data median within the 50 ms budget. All 15 measured live reads reused a stored result. The personalized contract test checked reader isolation and skipped retrieval after revocation.
- The Google consent, range reads, disconnect, and bulk reassignment scenarios ran against controlled provider fixtures. A live Google account and private Sheet were unavailable for the manual quickstart.
- The static projection covers HTML and Markdown and can provide HTML to a PDF renderer. This community-edition checkout rejects PDF export and has no PDF renderer to exercise, so PDF verification remains open.
