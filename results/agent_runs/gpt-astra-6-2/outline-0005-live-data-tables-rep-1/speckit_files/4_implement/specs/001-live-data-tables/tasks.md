---
description: Implementation tasks for Live Data Tables
---

# Tasks: Live Data Tables

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for implementation decisions, [the model](data-model.md) for invariants and [the contracts](contracts/interfaces.md) for RPC and interchange behavior. Paths are repository-relative. Model citations use the record and descriptive field names from the model table. Migration filenames take the timestamp assigned by Sequelize CLI.

## Phase 1 · Setup

- [X] T001 Check Node and Yarn against `package.json` and run the disposable database and fixture setup in `specs/001-live-data-tables/quickstart.md`.
- [X] T002 Define effective availability in `server/env.ts`, `server/presenters/env.ts` and the existing TeamFlag registry. Default DATA_TABLES_ENABLED to true, restrict dataTables cohort writes to operators and expose effective access for the client.

## Phase 2 · Foundation

Complete these shared authority and retrieval primitives before building the story flows.

- [X] T003 [P] Define the portable schema in `shared/types/liveDataTable.ts`, implement and register the atom in `shared/editor/nodes/LiveDataTable.ts` and `shared/editor/nodes/index.ts`, and use RepairPlugin for missing or colliding IDs. Preserve unknown versions as inert blocks. Follow data-model.md `Live definition v1.block UUID`, `Live definition v1.version`, `Live definition v1.discriminated source`, `Live definition v1.connection ID and relative path/query`, `Live definition v1.public absolute URL`, `Live definition v1.sheet ID/range and owner reference`, `Live definition v1.JSON path segments`, `Live definition v1.ordered unique column keys and display labels`, `Live definition v1.refresh choice`.
- [X] T004 [P] Generate additive migrations with Sequelize CLI under `server/migrations/` for the records and joins in `specs/001-live-data-tables/data-model.md`. Apply canonical UUID foreign keys, UTC timestamps, compound uniqueness, due/expiry indexes and tombstone-safe deletion. Verify migrate/rollback on disposable PostgreSQL.
- [X] T005 Implement and register Sequelize records in `server/models/DataConnection.ts`, `server/models/DataConnectionCollection.ts`, `server/models/DataTableBinding.ts`, `server/models/DataTableResult.ts` and `server/models/DataTableActivity.ts`. Implement data-model.md `Data connection.ID`, `Data connection.team`, `Data connection.creator`, `Data connection.name`, `Data connection.normalized HTTP(S) base`, `Data connection.auth kind`, `Data connection.optional credential parameter name`, `Data connection.encrypted credential payload`, `Data connection.identity boolean`, `Data connection.availability mode`, `Data connection.generation`, `Data connection.deletion and retention dates`, `Data connection.connection and collection`; `Publication binding.document ID`, `Publication binding.block ID`, `Publication binding.team`, `Publication binding.authorized source generation`, `Publication binding.request fingerprint`, `Publication binding.approved owner/range reference`, `Publication binding.last viewed`, `Publication binding.schedule`, `Publication binding.next due`, `Publication binding.server-issued provenance`; `Activity and retention.binding and identity`, `Activity and retention.lastViewedAt`, `Activity and retention.nextDueAt`, `Activity and retention.expiresAt`.
- [X] T006 Implement scoped request keys and durable attempt state in `server/commands/dataTableResult.ts` per data-model.md `Result and attempt.team`, `Result and attempt.effective request fingerprint`, `Result and attempt.access generation`, `Result and attempt.identity partition`, `Result and attempt.normalized credential-free source locator`, `Result and attempt.source/grant ID and version`, `Result and attempt.effective query`, `Result and attempt.parser/array selection`, `Result and attempt.selected key set`, `Result and attempt.reader ID/email version`, `Result and attempt.selected keys/typed scalar rows`, `Result and attempt.truncated flag`, `Result and attempt.successfulAt`, `Result and attempt.last attempt ID/outcome/time`, `Result and attempt.writer generation`. Preserve meaningful query order and keep presentation metadata outside the key.
- [X] T007 Implement document read/update/download and current-block resolution in `server/policies/dataTable.ts` and `server/commands/dataTableBinding.ts`. Stage version-checked configuration transactionally, require a matching persisted node and authorized binding, resolve slugs to UUIDs and recheck team, source generation, identity and expiry on reads.
- [X] T008 Reconcile bindings on collaborative persistence, first save, RPC updates, restores, templates, copies and imports through `server/models/helpers/DocumentHelper.tsx` and document write entry points. Preserve moves, reauthorize derived copies and pasted selections, reject stale authority and keep foreign references inert.
- [X] T009 [P] Implement feature-scoped GET transport in `server/utils/dataTableFetch.ts` and `server/utils/fetch.ts`. Check availability and resolved destination at each connection, redirect and continuation, confine credentials/identity to origin and paths to the configured base, enforce installation limits and trusted proxy policy, suppress sensitive transport logs and cancel streams against cumulative time, decoded-byte and redirect budgets.
- [X] T010 [P] Implement streaming CSV and bounded JSON selection in `server/utils/dataTableParser.ts`. Handle multiline fields, blank/duplicate headers, literal nested segments, empty versus malformed data, ordered columns, preview cap, continuation precedence and row/page lookahead from FR-006–007. Connect parser and transport through the retrieval coordinator below.
- [X] T011 Implement renewable Redis leases and monotonic PostgreSQL writer fencing in `server/commands/dataTableRetrieve.ts`. Join equivalent attempts across workers and forced requests, including failures. Recheck live authority before dispatch and commit, cancel on lease loss, serve durable successes during outages, and preserve success age on failure. Use the shared transport/parser for bounded paginated reads.

## Phase 3 · US1 · Keep inventory current in a runbook (P1, MVP)

**Independent test.** Connect a collection-scoped fixture, publish two renamed/selected columns to a guest and force a refresh after changing stock. Thirty equivalent documents issue one GET. Personalized readers see distinct results.

- [X] T012 [P] [US1] Cover connection list/info, draft/saved test, CRUD, internal reach, collection moves and permissions in `server/routes/api/dataConnections/dataConnections.test.ts` using the interface matrix.
- [X] T013 [P] [US1] Cover configure/preview/results/refresh, slug IDs, preview isolation, separate 20/minute action limits, reader partitions and obsolete bindings in `server/routes/api/dataTables/dataTables.test.ts`.
- [X] T014 [P] [US1] Exercise simultaneous automatic and forced calls, late completion after removal, cache eviction, schedule boundaries, retry/backoff and retained copies with controlled clocks and separate sessions in `server/commands/dataTableRetrieve.test.ts`.
- [X] T015 [US1] Implement member-safe list and admin info/test/create/update/delete/setInternalReach RPCs with Zod schemas, policy checks, audit and route registration in `server/routes/api/dataConnections/dataConnections.ts` and `server/routes/api/index.ts`. Support all five authentication modes, write-only replacement, collection joins, bounded test GET and conditional reader headers. Apply data-model.md `Team settings.operator rollout`, `Team settings.internal-reach preference`, `Team settings.access generation` and `Activity and retention.actor`, `Activity and retention.team and source IDs`.
- [X] T016 [US1] Implement connection removal and retained-generation purge in `server/commands/dataConnectionDelete.ts` and `server/queues/tasks/PurgeDataTablesTask.ts`. Erase credentials, invalidate writers, enforce the original 30-day cutoff on reads and copies, and clean expired rows, activity and diagnostics even while retrieval is disabled.
- [X] T017 [US1] Implement and register validated preview/configure/results/refresh in `server/routes/api/dataTables/dataTables.ts` and `server/routes/api/index.ts`. Return contract envelopes, keep preview transient, queue initial reads after commit, rate limit preview and force independently, serve batched saved rows immediately and enqueue eligible misses. Include separate block descriptors in `server/presenters/document.ts`.
- [X] T018 [US1] Implement bounded five-minute scans in `server/queues/tasks/RefreshDataTablesTask.ts`, `server/queues/tasks/base/CronTask.ts`, `server/services/cron.ts` and `server/routes/api/cron/schema.ts`; wire hosted cron dispatch. Use shortest active auto interval, seven-day activity, current reader authority, backoff and dispatch/retry gates. Exclude manual-only from scheduled work.
- [X] T019 [P] [US1] Add Settings → Data navigation and member/admin views in `app/scenes/Settings/Data.tsx`, including connection test feedback, credential replacement, scope selection, deletion and workspace reach controls.
- [X] T020 [P] [US1] Implement batched hydration, keyed coalesced loads, forced refresh and mutation state in `app/stores/DataTablesStore.ts` and wire into the root store.
- [X] T021 [US1] Register /data and the connection picker via `app/editor/menus/block.tsx` and `app/editor/components/DataTableDialog.tsx`. Implement authorized preview, nested selection, ordered keys, labels, schedule, insertion and revision-checked reconfiguration.
- [X] T022 [US1] Wire the atom to a responsive, accessible node view in `app/editor/extensions/LiveDataTable.tsx` with ordinary table styling, bounded rendering, relative success age, empty/unloaded/truncated/failure/removed states, editor-only refresh and inert disabled rendering.

## Phase 4 · US2 · Publish a public dataset from a link (P1)

**Independent test.** Preview 50 rows from a public 51-row CSV and display all 51 on mobile. Sort and filter as one reader, verify reset on reopen and isolation from a second reader, then download the permitted visible rows in display order.

- [X] T023 [P] [US2] Cover credential-free link preview/insertion, quoted CSV, pagination limits and denied destinations in `server/utils/dataTableFetch.test.ts`.
- [X] T024 [P] [US2] Cover CSV RPC download policy, share restrictions, obsolete versions, hidden columns, sorting/filtering, quoting and formula neutralization in `server/routes/api/dataTables/csv.test.ts`.
- [X] T025 [US2] Add the public-link source adapter in `server/commands/dataTableLink.ts` and register it in preview/configure/retrieval. Validate absolute credential-free HTTP(S) URLs, start with fresh headers and apply reach policy to every hop.
- [X] T026 [US2] Add From a link to `app/editor/components/DataTableDialog.tsx` using the same CSV/JSON preview and publish flow without a workspace connection.
- [X] T027 [US2] Implement deterministic display projection in `shared/utils/dataTableView.ts`, keyboard-operable local sort/filter and mobile overflow in `app/editor/extensions/LiveDataTable.tsx`. Keep controls in mounted view state and submit current criteria/version for download.
- [X] T028 [US2] Add dataTables.csv to `server/routes/api/dataTables/dataTables.ts`. Reauthorize download, validate version/keys/operators, apply shared projection across all displayed rows and emit spreadsheet-safe CSV.

## Phase 5 · US3 · Share a finance sheet and transfer ownership (P2)

**Independent test.** Publish a private range, propose and approve a replacement, disconnect and explicitly take over. Suspend an owner and verify bulk reassignment returns separate authorized and denied outcomes.

- [X] T029 [P] [US3] Cover OAuth state, grant lifecycle and bounded range reads in `plugins/google/server/api/sheets.test.ts`.
- [X] T030 [P] [US3] Cover preview/configure approval, takeover, needsOwner/reassign, hard deletion, late writers and retention in `server/routes/api/dataTables/ownership.test.ts`.
- [X] T031 [US3] Add member Sheets connect/callback/disconnect with serialized token renewal in `plugins/google/server/api/sheets.ts` and add approval persistence in `server/models/DataTableApproval.ts`. Implement data-model.md `Google grant and approval.member-owned IntegrationAuthentication`, `Google grant and approval.team/provider`, `Google grant and approval.encrypted tokens`, `Google grant and approval.scope`, `Google grant and approval.grant generation`, `Google grant and approval.active/disconnected status`, `Google grant and approval.owner`, `Google grant and approval.grant`, `Google grant and approval.document/block`, `Google grant and approval.exact sheet/range`, `Google grant and approval.pending replacement range`, `Google grant and approval.explicit recipient consent`.
- [X] T032 [US3] Add the grant-scoped, read-only Sheets adapter in `server/commands/dataTableSheets.ts`. Use bounded windows and lookahead, publish under creator consent, preserve owner on edits, stage changed ranges until exact approval and validate access before atomic takeover.
- [X] T033 [US3] Wire approval, takeover, paginated needsOwner and versioned bulk reassign in `server/routes/api/dataTables/dataTables.ts`. Recheck admin, visibility, active recipient consent and range per item. Wire immediate suspension/removal invalidation and noncredential tombstones through `server/models/User.ts`; preserve dated rows under the applicable lifecycle cutoff.
- [X] T034 [US3] Add personal account settings in `plugins/google/client/SheetsSettings.tsx`, Sheets selection/approval in `app/editor/components/DataTableDialog.tsx`, reconnect/takeover in `app/editor/extensions/LiveDataTable.tsx` and Needs a new owner bulk actions in `app/scenes/Settings/Data.tsx`. Register integration UI and show item-level outcomes.

## Phase 6 · US4 · Diagnose a broken table (P2)

**Independent test.** As an editor, distinguish a failed request from a successful response with a missing nested array, correct the selection and refresh. Confirm a reader cannot inspect either attempt.

- [X] T035 [P] [US4] Cover inspect and inline preview authorization, personalized isolation, replacement and expiration in `server/routes/api/dataTables/inspect.test.ts`.
- [X] T036 [P] [US4] Verify echoed protected values and identity are masked throughout the sample and copied command using `server/utils/dataTableInspector.test.ts`.
- [X] T037 [US4] Capture and sanitize attempts in `server/utils/dataTableInspector.ts` and `server/models/DataTableInspection.ts` before persistence/display. Follow data-model.md `Inspector.bounded sanitized request/response sample`, `Inspector.method`, `Inspector.URL`, `Inspector.status`, `Inspector.elapsed time`, `Inspector.parse outcome`, `Inspector.binding/preview`, `Inspector.attempt and identity`. Include query, headers and first 64 KB, withhold uninspectable content and produce shell-quoted placeholder cURL.
- [X] T038 [US4] Wire sanitized preview and latest-attempt inspection to `server/routes/api/dataTables/dataTables.ts` and the retrieval coordinator. Replace previous samples, expire abandoned diagnostics within 24 hours and authorize editor/current identity per lookup.
- [X] T039 [US4] Integrate the preview and inserted-block inspector in `app/editor/components/DataTableInspector.tsx` with masked fields, copy action and path/array correction followed by preview or refresh.

## Phase 7 · US5 · Publish and export a reference table (P2)

**Independent test.** With the source offline, open a custom-domain share, revoke it, and export selected rows to HTML, Markdown and PDF. Re-import Outline Markdown/JSON, verifying one restored definition and destination authorization.

- [X] T040 [P] [US5] Cover saved-only results, revoked/domain/ancestry mismatches, no snapshot, personalized placeholders and no activity side effects in `server/routes/api/dataTables/share.test.ts`.
- [X] T041 [P] [US5] Cover nested blocks, escaping, empty cells, malformed markers, paste collisions and Markdown/JSON round trips in `shared/editor/nodes/LiveDataTable.test.ts`.
- [X] T042 [P] [US5] Cover single-document, revision and archive export projections, historical access changes and sensitive-field exclusions in `server/queues/tasks/ExportTask.test.ts` and `server/routes/api/documents/documents.test.ts`.
- [X] T043 [US5] Integrate saved-only resolution in `server/routes/api/dataTables/dataTables.ts` and shared document responses. Recheck active share/domain/ancestry/current node, never enqueue work, and render saved age, sign-in or Data not loaded yet in `app/editor/extensions/LiveDataTable.tsx` without editor controls.
- [X] T044 [US5] Implement full saved projection in `server/converters/dataTableProjection.ts`; wire single/revision exports, archive `server/queues/tasks/ExportTask.ts`, print and PDF-enabled export entry points. Apply current authority to historical nodes, escape selected headers/cells, use only the authenticated reader’s partition for private exports and exclude diagnostics and credentials.
- [X] T045 [US5] Implement versioned, bounded adjacent Markdown marker/static-table serialization and parsing in `shared/editor/nodes/LiveDataTable.ts` and `shared/editor/plugins/dataTableMarkdown.ts`. Preserve list/quote structure and static fallback. Keep definition in JSON and validate imported references against destination authority.

## Phase 8 · Polish and release validation

- [X] T046 [P] Instrument lookup/retrieval counts, status, source type, duration, bytes, rows, table ID and reuse through `server/logging/Metrics.ts` and `server/logging/Logger.ts`. Support source error rates, reuse ratio and p95 with bounded metric labels. Verify control-plane audit events and secret-free output.
- [X] T047 Run the suites and manual scenarios in `specs/001-live-data-tables/quickstart.md`, including two-client repair, queued-work disable, stream budget boundaries, real Sheets consent and PDF-enabled export. Run TypeScript, lint and formatting checks; record observed results and environmental gaps there.
- [X] T048 Record the rollout and measurement procedure in `specs/001-live-data-tables/quickstart.md`: compare matched warm median page loads and counted reuse, exercise unaided inspector recovery, and assign reporting windows/denominators for adoption and support outcomes SC-001–006. Validate the March 1 design-partner gate, April 2 freeze and April 27 target against acceptance before broad enablement.

T047 and T048 record local validation and the rollout procedure. External acceptance evidence and dated go/no-go decisions are tracked in quickstart.md.

## Dependencies and implementation strategy

Setup → Foundation → US1 (MVP) → US2, US3, US4 and US5 → release validation. Each later story can be accepted against the connection MVP without completing another later story. Sequence overlapping edits to the shared RPC router, editor dialog and node view. The complete P1 release also includes US2.

Complete each phase’s independent test before promoting its increment. Within a story, write the listed tests first, verify the missing behavior, implement in checklist order and rerun the focused suites. [P] marks work on independent files once its prerequisites are ready.

## Parallel execution examples

- **US1** — develop T012 and T013 concurrently against the documented contracts.
- **US2** — develop T023 and T024 concurrently against the documented contracts.
- **US3** — develop T029 and T030 concurrently against the documented contracts.
- **US4** — develop T035 and T036 concurrently against the documented contracts.
- **US5** — develop T040 and T041 concurrently against the documented contracts.
