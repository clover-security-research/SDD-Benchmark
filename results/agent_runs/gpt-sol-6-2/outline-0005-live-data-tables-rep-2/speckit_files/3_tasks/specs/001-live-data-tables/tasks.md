---
description: "Implementation checklist for Live Data Tables"
---

# Tasks for Live Data Tables

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [validation guide](quickstart.md).

**Paths** are relative to the repository root unless they refer to a design document. New implementation paths are proposed. Use Yarn and the existing TypeScript, Koa, Sequelize, Redis/Bull, React/MobX, and ProseMirror/Yjs stack.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable PostgreSQL/Redis workspace and request-counting HTTP fixtures described in `specs/001-live-data-tables/quickstart.md`, using `.env.sample` and `package.json` for local setup.
- [ ] T002 Define the default-enabled instance switch and phased workspace eligibility in `server/env.ts`, `.env.sample`, and `server/utils/liveDataGate.ts`. Expose effective eligibility to the client through `server/presenters/team.ts` and `app/models/Team.ts`.

## Phase 2 — Foundational

- [ ] T003 [P] Define typed source, configuration and result-state discriminants and shared limits in `shared/types/LiveDataTable.ts`. Implement `data-model.md` rules for **Live table node v1.Per-document block UUID**, **Live table node v1.discriminated connection/public URL/Sheets source**, **Live table node v1.optional structured row selector**, **Live table node v1.ordered column key/label pairs**, **Live table node v1.interval**, and **Live table node v1.designated Sheets owner reference**.
- [ ] T004 [P] Implement the feature-scoped destination policy in `server/utils/liveDataDestination.ts` using `server/utils/requestFilteringAgent.ts`. Enforce operator approval for private workspace connections, public-only editor links, validated address pinning and equivalent checks for proxy egress. Apply cloud and self-hosted preference defaults.
- [ ] T005 [P] Implement safe diagnostic metadata, excerpt omission reasons and sanitized cURL rendering in `server/utils/liveDataDiagnostics.ts`. Apply the 64 KB excerpt limit, redact protected URL/header values and reflected secrets, and keep raw request and response content out of logs.
- [ ] T006 Implement the GET-only bounded reader and parsers in `server/utils/liveDataHttp.ts` and `server/utils/liveDataProjection.ts`. Apply destination checks at each hop, forward credentials and identity only to the configured origin, enforce the page/redirect/time/byte/row limits while consuming data, and resolve Link then JSON next then links.next against the last validated URL. Distinguish cycles, unsafe destinations, timeouts, oversized responses, HTTP and parse failures, valid empty data and truncation. Keep parsed rows independent of display projection.

## Phase 3 — User Story 1 (P1) — Publish from a workspace connection

**Goal** — A workspace admin saves a reusable connection and editors publish projected rows through /data.

**Independent test** — Publish one authenticated inventory request in two documents, open both as a reader without a source account, verify reuse, and move one document to check that its existing reference loads while the picker follows the destination collection.

- [ ] T007 [P] [US1] Cover the `dataConnections` RPC contract in `server/routes/api/dataConnections/dataConnections.test.ts`, including session/admin gates, member list metadata, collection availability, write-only replacements, test and audit behavior.
- [ ] T008 [P] [US1] Cover the signed-in `liveTables.preview/results/refresh` contracts in `server/routes/api/liveTables/liveTables.test.ts`, including slug resolution, viewer/editor permissions, separate rate limits, unsaved preview, separate personalized results, concurrent misses, mixed intervals and stale retention.
- [ ] T009 [P] [US1] Cover bounded HTTP reads and projection in `server/utils/liveDataHttp.test.ts`, including approved private destinations, unsafe hops, origin isolation, parser outcomes, and exact and exceeded traversal limits.
- [ ] T010 [P] [US1] Cover JSON/Yjs configuration, duplicate block ID repair, and authorized copy/move, revision and unresolved import behavior in `shared/editor/nodes/LiveDataTable.test.ts` and `server/utils/liveDataBindings.test.ts`.
- [ ] T011 [US1] Implement connection and availability models in `server/models/DataConnection.ts` and `server/models/DataConnectionAvailability.ts` with `server/migrations/20261209000000-create-live-data-connections.js`. Implement `data-model.md` rules for **Data connection.ID**, **Data connection.team**, **Data connection.creator**, **Data connection.name**, **Data connection.base URL**, **Data connection.auth kind**, **Data connection.protected field name**, **Data connection.encrypted auth values**, **Data connection.identity forwarding flag**, **Data connection.availability mode**, **Data connection.access generation**, **Data connection.removed at**, and **Connection availability.Connection and collection IDs**. Reuse the encrypted decorator and enforce same-team unique availability pairs.
- [ ] T012 [US1] Implement result, binding, interest and attempt storage in `server/models/LiveDataBinding.ts`, `server/models/LiveDataResult.ts`, `server/models/LiveDataRefreshInterest.ts`, `server/models/LiveDataAttempt.ts`, and `server/migrations/20261209000100-create-live-data-results.js`. Register models and implement the indexed uniqueness, lifecycle and retention rules from `data-model.md` for **Table binding.Team**, **Table binding.document**, **Table binding.block UUID**, **Table binding.config fingerprint**, **Table binding.validated connection or member grant reference**, **Table binding.state**, **Saved result.Team**, **Saved result.request fingerprint and audience**, **Saved result.access generation**, **Saved result.parsed rows**, **Saved result.fetched at**, **Saved result.truncation**, **Saved result.success version**, **Saved result.last attempt reference**, **Refresh interest.Binding**, **Refresh interest.result key**, **Refresh interest.last authorized signed-in view**, **Refresh interest.interval**, **Refresh interest.next due time**, **Inspection record.Request/access association**, **Inspection record.attempt ID**, **Inspection record.outcome**, **Inspection record.bounded sanitized metadata**, **Inspection record.optional sanitized excerpt**, and **Inspection record.timestamps**.
- [ ] T013 [US1] Implement admin connection CRUD, candidate or saved base-URL tests, member listing, collection eligibility, reader forwarding opt-in and audited workspace private-access settings in `server/routes/api/dataConnections/dataConnections.ts`, `server/routes/api/dataConnections/schema.ts`, `server/policies/dataConnection.ts`, `server/presenters/dataConnection.ts`, and `server/routes/api/index.ts`. Make removal and generation changes transactional and prevent credential disclosure.
- [ ] T014 [P] [US1] Build Settings → Data and its navigation in `app/scenes/Settings/Data.tsx`, `app/routes/settings.tsx`, and `app/stores/DataConnectionsStore.ts`. Support connection testing, write-only secret inputs, availability, identity forwarding and the effective internal-services preference.
- [ ] T015 [P] [US1] Register the versioned node and portable configuration codec in `shared/editor/nodes/LiveDataTable.ts`, `shared/editor/nodes/index.ts`, and `shared/editor/lib/markdown/rules.ts`. Use RepairPlugin for duplicate IDs, preserve portable configuration through JSON and Markdown, and validate structural round trips in lists and blockquotes.
- [ ] T016 [US1] Implement first-use and background binding reconciliation in `server/utils/liveDataBindings.ts` and `server/queues/tasks/ReconcileLiveDataBindingsTask.ts`. Resolve authoritative document/revision configuration using canonical document IDs. Preserve authorized provenance for moves, copies and templates, and require explicit rebinding on foreign imports.
- [ ] T017 [US1] Implement batched saved-result resolution, audience-aware fingerprints, shortest applicable freshness and Redis ephemeral coalescing in `server/utils/liveDataResults.ts`. Fence publication and recheck gate, binding, generation and authorization before write. Preserve last success and original timestamp after same-key failures. Allow signed-in loading on miss, including manual-only. Enforce removal grace and credential cutoff at read time.
- [ ] T018 [US1] Wire reconciliation on committed document changes and recently viewed refresh and retention in `server/queues/tasks/RefreshLiveDataTask.ts`, `server/services/cron.ts`, and `server/routes/api/cron/cron.ts`. Dispatch by minute for cloud and self-hosted installations, expire seven-day interest and 30-day revoked results, and recheck the associated reader for personalized work.
- [ ] T019 [US1] Implement preview, results and refresh in `server/routes/api/liveTables/liveTables.ts`, `server/routes/api/liveTables/schema.ts`, `server/presenters/liveDataResult.ts`, and `server/routes/api/index.ts`. Apply existing document/revision policies, 50-row actor-bound previews, separate 20/minute limits and explicit freshness bypass with in-flight joining. Keep previews out of saved results.
- [ ] T020 [US1] Implement the /data editor flow in `app/editor/menus/block.tsx`, `app/editor/extensions/index.ts`, and `app/editor/components/LiveDataTableDialog.tsx`. Preview connection paths/queries, choose JSON rows, select and rename columns, configure interval, and insert or reconfigure the block with editor access.
- [ ] T021 [US1] Wire the authenticated node view and batched result state in `app/editor/components/LiveDataTableView.tsx`, `app/stores/LiveDataResultsStore.ts`, and `app/scenes/Document/components/DataLoader.tsx`. Render projected plain-text cells, timestamps and lifecycle states with coalesced lookups, accessible local sorting/filtering and editor refresh controls.

## Phase 4 — User Story 2 (P2) — Publish from a file link

**Goal** — Editors publish CSV or JSON links and readers can use eligible saved rows in shares and exports.

**Independent test** — Insert a public CSV, open its custom-domain share signed out, and verify display labels, timestamp and local sorting/filtering with zero upstream requests. Check eligible CSV and static exports.

- [ ] T022 [P] [US2] Cover public-link preview and CSV download contracts in `server/routes/api/liveTables/LiveDataDownload.test.ts`, including CSV headers, projected column order, personalized eligibility and denied downloads.
- [ ] T023 [P] [US2] Cover saved-only public/custom-domain shares and export contracts in `server/routes/api/shares/LiveDataShare.test.ts` and `server/queues/tasks/LiveDataExport.test.ts`. Check uncached and personalized placeholders, authorized queued exports and nested Markdown/JSON re-import.
- [ ] T024 [US2] Wire public CSV/JSON preview through the public-only reader in `server/routes/api/liveTables/liveTables.ts` and `server/utils/liveDataResults.ts`. Add the URL source picker in `app/editor/components/LiveDataTableDialog.tsx` with CSV first-row headers and JSON array selection.
- [ ] T025 [US2] Add saved-only CSV download with existing document download authorization and requester audience validation in `server/routes/api/liveTables/liveTables.ts` and `server/utils/liveDataCsv.ts`. Stream only the saved configured projection in display order, independent of local filters and sorts.
- [ ] T026 [US2] Add the shared saved-only publication resolver in `server/utils/liveDataPublication.ts`. Integrate it with `server/routes/shares.ts`, `server/routes/api/shares/shares.ts`, and `app/editor/components/LiveDataTableView.tsx` for timestamped read-only public rendering, local sorting/filtering, appropriate placeholders and shared-cache isolation.
- [ ] T027 [US2] Use saved-only static projections for exports in `server/routes/api/documents/documents.ts`, `server/queues/tasks/ExportTask.ts`, `server/queues/tasks/ExportDocumentTreeTask.ts`, and `shared/editor/lib/markdown/serializer.ts`. Propagate and reauthorize the requester for queued personalized output. Preserve JSON configuration and pair the Markdown marker with its fallback table. Reuse the HTML projection for PDF in the supported edition and preserve its edition gate.

## Phase 5 — User Story 3 (P2) — Publish a private Google Sheets range

**Goal** — A table reads a private range through its designated member, with immediate credential cutoff and consented reassignment.

**Independent test** — Open a private range as a teammate without spreadsheet access, edit it as someone other than its owner, then suspend the owner and verify fetch cutoff, saved-result grace and reassignment.

- [ ] T028 [P] [US3] Cover connect/callback/disconnect, ownership and reassignment contracts in `server/routes/api/googleSheets/LiveDataGoogleSheets.test.ts` and `server/routes/api/liveTables/LiveDataOwnership.test.ts`, including one-time state/consent, range/config races, suspended or removed users, and grace expiry.
- [ ] T029 [P] [US3] Implement grant and consent storage in `server/models/GoogleSheetsGrant.ts`, `server/models/LiveDataOwnerConsent.ts`, and `server/migrations/20261209000200-create-live-data-google-grants.js`. Implement `data-model.md` rules for **Google grant.Team**, **Google grant.member**, **Google grant.provider account identifier**, **Google grant.encrypted OAuth tokens**, **Google grant.expiry**, **Google grant.status**, **Google grant.generation**, and **Google grant.revoked at**, including active-grant uniqueness and single-use consent tied to member, table, range and config hash.
- [ ] T030 [US3] Implement read-only Google OAuth with encrypted offline grants, session-bound one-time callback state, status-only responses and disconnect invalidation in `server/routes/api/googleSheets/googleSheets.ts`, `server/routes/api/googleSheets/schema.ts`, and `server/routes/api/index.ts`.
- [ ] T031 [US3] Implement the bounded Sheets values adapter in `server/utils/liveDataSheets.ts` and integrate it in `server/utils/liveDataResults.ts` and `server/utils/liveDataBindings.ts`. Validate sheet IDs and ranges through the designated eligible grant, use first-row headers and common row cap, and keep the owner on edits unless a validated takeover commits.
- [ ] T032 [US3] Implement needsOwner, consent and reassign contracts in `server/routes/api/liveTables/liveTables.ts`, `server/routes/api/liveTables/schema.ts`, and `server/commands/liveDataReassignOwner.ts`. List affected active tables for admins, verify consent and access per range, recheck config generation on commit, and report per-table outcomes. Enforce immediate cutoff and 30-day saved-result grace for disconnect, suspension and removal.
- [ ] T033 [P] [US3] Build the Google Sheets integration settings scene in `app/scenes/Settings/GoogleSheets.tsx`, `app/scenes/Settings/Integrations.tsx`, and `app/routes/settings.tsx` for connect/disconnect and grant status.
- [ ] T034 [P] [US3] Add Sheets link/range, reconnect and validated Use my Google account controls in `app/editor/components/LiveDataTableDialog.tsx` and `app/editor/components/LiveDataTableView.tsx`. Add admin Needs a new owner and replacement consent flows in `app/scenes/Settings/Data.tsx` and `app/scenes/Settings/components/LiveDataOwnership.tsx`.

## Phase 6 — User Story 4 (P3) — Diagnose and repair a broken table

**Goal** — Editors inspect eligible failures, repair the configuration and refresh the table.

**Independent test** — Preview a failing authenticated path, inspect the sanitized details, correct it and insert the table. Cause a refresh failure to verify stale rows and original timestamp, then repair and refresh successfully.

- [ ] T035 [P] [US4] Cover the inspect RPC contract in `server/routes/api/liveTables/LiveDataInspect.test.ts` for edit authorization, preview-handle expiry, personalized isolation, sanitized cURL and omitted excerpts.
- [ ] T036 [P] [US4] Cover diagnostic rendering and repair interactions in `app/editor/components/LiveDataInspector.test.tsx` for failure outcomes, copy controls and return to configuration.
- [ ] T037 [US4] Implement last-eligible-attempt and actor-bound preview inspection in `server/routes/api/liveTables/liveTables.ts`, `server/routes/api/liveTables/schema.ts`, and `server/presenters/liveDataAttempt.ts`. Recheck edit and audience access, expose method, safe headers/URL, timing, status, parse outcome and excerpt omission reason, and format copyable sanitized cURL.
- [ ] T038 [US4] Wire Inspect, Copy as cURL and repair entry points in `app/editor/components/LiveDataInspector.tsx`, `app/editor/components/LiveDataTableDialog.tsx`, and `app/editor/components/LiveDataTableView.tsx`.

## Phase 7 — Polish and cross-cutting validation

- [ ] T039 Instrument creation/adoption, source error rate, p95 fetch latency, reuse, terminal load outcomes and support tags in `server/utils/liveDataTelemetry.ts` and `server/utils/liveDataResults.ts`. Include table, source type, status, duration, bytes and rows without secrets or reader identity. Define denominators for adoption and tagged support volume.
- [ ] T040 Run the acceptance matrix and rollout review in `specs/001-live-data-tables/quickstart.md`. Verify kill-switch and workspace gating across APIs, workers, settings, and rendering. Measure the ≤50 ms median overhead, ≥90% normal reuse and one ordinary fetch for 30 equivalent documents per interval. Record PDF verification against the supported edition and track adoption and support outcomes on the specification's observation windows and rollout dates.
- [ ] T041 Run the collocated feature suites, `yarn tsc --noEmit`, and `yarn lint` via `package.json`. Verify keyboard and mobile behavior on `app/editor/components/LiveDataTableView.tsx`.

## Dependencies and execution order

Setup → Foundation → US1 → US2, US3, and US4 → Polish. Deliver in priority order. US2 uses the US1 node, resolver and editor but can be validated with a public fixture and no saved connection. US3 uses the US1 binding, resolver and editor but can be validated with a standalone Google fixture. US4 uses US1 attempt storage and editor flow and can be validated on a workspace connection. Complete shared path changes sequentially where phases overlap.

Within each story, write its contract and regression tests first. Establish storage and policy before wiring endpoints, then integrate the UI. For US1, T014 [US4] [US3] [US2] [US1] starts after T013, T015 needs only the foundation, T016 depends on T012 and T015, T017 depends on T013 and T016, and T018/T019 follow T017. T020 needs T015/T019, and T021 follows the shared editor and result contracts. For US2, T024 and T025 share the router and should run sequentially, then T026 precedes T027. For US3, T030 follows T029, T031 follows T030, and T032 follows T031. For US4, T038 follows T037.

## Parallel examples

- **US1** — Write T007, T008, T009 [US1] and T010 concurrently. After T013, the Settings work in T014 can proceed alongside the node work in T015 or binding work in T016 once their prerequisites are ready.
- **US2** — Write the download coverage in T022 alongside the publication coverage in T023 before integrating the paths.
- **US3** — Write T028 while preparing the independent grant storage in T029 once the contract is agreed. After T032, T033 and T034 can proceed together in separate settings and editor files.
- **US4** — Write the inspector contract and UI tests in T035 and T036 concurrently.

## Implementation strategy

Complete Setup, Foundation and US1 first. Validate connection publishing, permission boundaries and reuse before demoing the MVP. Add file publishing and saved-only distribution, Google ownership, then editor diagnostics. Validate each story with its own fixture and finish with the operational and performance checks. Keep phased workspace eligibility in place until the planned rollout checkpoints are met.
