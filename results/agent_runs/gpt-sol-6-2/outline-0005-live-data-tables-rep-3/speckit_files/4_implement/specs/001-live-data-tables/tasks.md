---
description: "Implementation tasks for Live Data Tables"
---

# Tasks for Live Data Tables

Inputs are [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [research.md](research.md), [quickstart.md](quickstart.md), and [interfaces.yaml](contracts/interfaces.yaml). Paths in tasks are repository-relative. Proposed field names in model citations identify the corresponding prose definitions in data-model.md.

## Phase 1 — Setup

- [X] T001 Confirm the supported Node and Yarn versions in `package.json`, provision PostgreSQL and Redis, and prepare controlled HTTP and OAuth fixtures and workspace roles using `specs/001-live-data-tables/quickstart.md`.
- [X] T002 Define instance enablement, managed cohort enrollment, and feature-scoped internal destination configuration in `server/env.ts`, with safe UI eligibility exposed through `server/presenters/env.ts` and `app/env.ts`. Enforce eligibility at UI discovery and API entry. Use deployment enrollment for March 1, 2027 design-partner access and April 27, 2027 general availability in 1.15.

## Phase 2 — Foundational

- [X] T003 Define validated source variants, safe DTOs and result states from interfaces.yaml in `shared/types/LiveData.ts`. Implement the document block constraints from data-model.md for `LiveDataTable.blockId`, `LiveDataTable.source`, `LiveDataTable.format`, `LiveDataTable.jsonArrayPath`, `LiveDataTable.columns` (ordered source keys and labels), `LiveDataTable.refreshPolicy`, `LiveDataTable.connectionId`, `LiveDataTable.requestTarget`, `LiveDataTable.publicUrl`, `LiveDataTable.spreadsheetId`, `LiveDataTable.range`, `LiveDataTable.credentialOwnerId`, and `LiveDataTable.rangeGrantId`.
- [X] T004 Generate baseline Sequelize migration `server/migrations/20261209070000-create-live-data-bindings-and-results.js` and implement `server/models/LiveDataBinding.ts` and `server/models/LiveDataResult.ts`. Apply data-model.md constraints for `LiveDataBinding.documentId`, `LiveDataBinding.blockId`, `LiveDataBinding.workspaceId`, `LiveDataBinding.configurationGeneration`, `LiveDataBinding.status`, `LiveDataBinding.sourceAuthorizationGeneration`, `LiveDataBinding.fetchKey`, `LiveDataBinding.lastViewedAt`, `LiveDataResult.fetchKey`, `LiveDataResult.rows`, `LiveDataResult.columns`, `LiveDataResult.updatedAt`, `LiveDataResult.rowCount`, `LiveDataResult.byteCount`, `LiveDataResult.truncationReason`, and `LiveDataResult.attemptSequence`. Index source, due activity, fetch-key and expiry lookups.
- [X] T005 [P] Implement the configuration-only node in `shared/editor/nodes/LiveDataTable.ts`, document-local identity repair in `shared/editor/plugins/LiveDataIdentity.ts` using RepairPlugin, and client/server registration in `app/editor/index.tsx` and `server/editor/index.ts`. Preserve configuration through revisions and assign new IDs to copies.
- [X] T006 [P] Implement bounded read-only HTTP transport in `server/utils/liveDataFetch.ts` using `server/utils/fetch.ts`. Enforce cumulative deadline, streaming byte budget, redirect and page limits, pagination precedence, cycle rejection, per-hop and connect-time destination policy, origin confinement, HTTPS rules and redacted logging before transport.
- [X] T007 [P] Implement CSV header parsing, validated JSON array selection, ordered column projection, preview and publication row limits and truncation in `server/utils/liveDataParse.ts`. Handle empty and malformed input distinctly.
- [X] T008 Implement committed binding reconciliation and current-revision validation in `server/commands/liveDataReconcile.ts` and wire document saves, collaboration, duplication, templates, moves and imports through `server/models/Document.ts` and `server/models/helpers/DocumentHelper.tsx`. Use canonical document IDs, preserve authorized moves, revalidate destination scope, clear removed schedules and grants, and queue follow-ups non-fatally after commit.
- [X] T009 Implement durable success lookup, sanitized attempt handoff, fencing and Redis ephemeral leases in `server/commands/liveDataRetrieve.ts`. Implement the data-model.md definition of `LiveDataResult.fetchKey` using workspace, source kind/generation, normalized request, format/selectors, mapping and authorization context, including grant and viewer identity generations where applicable. Separate preview from publication and recheck generations before writing.
- [X] T010 Implement result resolution and shared API policy scaffolding in `server/commands/liveDataResolve.ts`, `server/policies/liveData.ts`, `server/routes/api/liveData/schema.ts` and `server/routes/api/index.ts`. Batch bounded block IDs, check current document/source/audience eligibility, support snapshot-only callers and redact public configuration through `server/presenters/document.ts`.
- [X] T011 Implement due scans, fetch jobs and retention cleanup in `server/queues/tasks/LiveDataScanTask.ts`, `server/queues/tasks/LiveDataFetchTask.ts` and `server/queues/tasks/LiveDataPruneTask.ts`. Run scans at least every five minutes for shared automatic tables viewed within seven days, use the shortest eligible interval, reload personalized viewer context on demand, and honor deployment gates at entry and before fetch.

## Phase 3 — US1 (P1) Publish a table from a reusable connection

**Independent test.** Insert equivalent scoped connections in two runbooks, verify one saved fetch serves both, check two personalized readers and anonymous exclusion, then delete the connection and verify expiry after 30 days.

- [X] T012 [US1] Generate `server/migrations/20261209070100-create-data-connections.js` and implement `server/models/DataConnection.ts` with data-model.md constraints for `DataConnection.id`, `DataConnection.workspaceId`, `DataConnection.creatorId`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authKind`, `DataConnection.encryptedAuth`, `DataConnection.forwardIdentity`, `DataConnection.collectionIds`, `DataConnection.reachInternalServices`, `DataConnection.sourceGeneration`, and `DataConnection.deletedAt`.
- [X] T013 [US1] Implement managed source resolution and lifecycle in `server/commands/dataConnection.ts`. Enforce collection selection scope, credential rotation, approved internal reachability defaults, identity permission and TLS, generation invalidation, transactional audits and credential erasure with audience-bound tombstone retention.
- [X] T014 [US1] Implement all six dataConnections RPCs in `server/routes/api/dataConnections/dataConnections.ts` and register them in `server/routes/api/index.ts`. Use `server/policies/dataConnection.ts` and `server/presenters/dataConnection.ts` for paginated member listing, admin settings and read-only draft/saved testing with redacted output.
- [X] T015 [P] [US1] Build Settings → Data in `app/scenes/Settings/Data.tsx`, register it in `app/routes/settings.tsx`, and use coalesced loading in `app/stores/DataConnectionsStore.ts` for scoping, auth and identity controls, reachability, tests, rotation and deletion.
- [X] T016 [P] [US1] Build the /data picker, managed preview and column/schedule editor in `app/editor/components/LiveDataPicker.tsx` and `app/editor/extensions/BlockMenu.tsx`. Use the preview RPC contract and keep unsaved preview separate from persisted rows.
- [X] T017 [US1] Implement preview, results and refresh RPCs in `server/routes/api/liveData/liveData.ts`. Apply independent 20/minute user quotas to preview and refresh using ephemeral Redis. Return available rows without waiting, enqueue only eligible automatic reads, and coalesce explicit refresh independently of freshness.
- [X] T018 [US1] Wire batched loading and result rendering into `app/stores/LiveDataStore.ts`, `app/editor/components/LiveDataTable.tsx` and `app/editor/components/NodeViewRenderer.tsx`. Render unloaded, empty, stale, removed and setup states, age, truncation and permitted editor controls.

## Phase 4 — US2 (P1) Publish and export a table from a public link

**Independent test.** Insert public CSV using /data, let the table refresh, publish on a custom domain, sort/filter and download, and export all four formats. Verify shares and exports make zero upstream requests.

- [X] T019 [US2] Add public HTTPS CSV/JSON quick links to `app/editor/components/LiveDataPicker.tsx` and `server/commands/liveDataPublicSource.ts`. Authorize quick-link inserts and rebinds, enforce public transport on every hop and reuse scheduled result retrieval.
- [X] T020 [US2] Generate `server/migrations/20261209070200-create-live-data-publications.js` and implement `server/models/LiveDataPublication.ts`. Apply data-model.md constraints for `LiveDataPublication.shareId`, `LiveDataPublication.documentId`, `LiveDataPublication.blockId`, `LiveDataPublication.configurationGeneration`, `LiveDataPublication.actorId`, and `LiveDataPublication.approvedContext`.
- [X] T021 [US2] Implement liveData.publicationUpdate in `server/routes/api/liveData/liveData.ts` and grant resolution in `server/commands/liveDataPublication.ts`. Require publisher and private-source approval, invalidate grants on relevant configuration or audience changes, and use existing public/custom-domain share resolution for snapshot-only common results.
- [X] T022 [US2] Add publication controls in `app/editor/components/LiveDataPublication.tsx` and extend `app/editor/components/LiveDataTable.tsx` for share context, local sort/filter, timestamps and permission-checked CSV actions. Implement liveData.csv in `server/routes/api/liveData/liveData.ts` using full eligible rows and configured column order.
- [X] T023 [P] [US2] Add static snapshot materialization and safe configuration handling to `server/models/helpers/DocumentHelper.tsx`, `server/converters/DocumentConverter.ts`, and `server/queues/tasks/ExportJSONTask.ts`. Wire HTML, Markdown, PDF and JSON through their normal export paths and apply existing download and PDF edition checks. Use only the permitted common snapshot or signed-in exporter's eligible viewer snapshot.
- [X] T024 [P] [US2] Implement nested-block-safe Markdown serialization and parsing with safe Outline metadata in `shared/editor/nodes/LiveDataTable.ts` and `shared/editor/plugins/LiveDataMarkdown.ts`. Preserve configuration across Markdown and JSON re-import through `server/commands/liveDataReconcile.ts`, with fresh IDs, destination checks and explicit rebinding where needed.

## Phase 5 — US3 (P2) Publish a Google Sheets range and transfer ownership

**Independent test.** Publish a restricted range, read it without Google access, edit mapping as another user, verify owner consent for a new range, then transfer and test offboarding and reassignment.

- [X] T025 [US3] Generate `server/migrations/20261209070300-create-live-data-google-grants.js` and add `server/models/LiveDataGoogleGrant.ts` and `server/models/LiveDataGoogleRangeGrant.ts`. Apply data-model.md constraints for `LiveDataGoogleGrant.memberId`, `LiveDataGoogleGrant.workspaceId`, `LiveDataGoogleGrant.providerSubject`, `LiveDataGoogleGrant.encryptedTokens`, `LiveDataGoogleGrant.state`, `LiveDataGoogleGrant.generation`, `LiveDataGoogleRangeGrant.grantId`, `LiveDataGoogleRangeGrant.spreadsheetId`, `LiveDataGoogleRangeGrant.range`, and `LiveDataGoogleRangeGrant.configurationGeneration` and `LiveDataGoogleRangeGrant.bindingId`.
- [X] T026 [P] [US3] Add separate member/workspace-bound Sheets read-only consent and callback in `plugins/google/server/auth/sheets.ts` and register with `plugins/google/server/index.ts`. Encrypt tokens and keep sign-in consent separate.
- [X] T027 [US3] Implement exact-range consent and ownership lifecycle in `server/commands/liveDataGoogle.ts`. Preserve owners on mapping/schedule edits, validate before source changes or transfers, handle disconnect, suspension and removal immediately, freeze eligible results with expiry and admin early removal, and resume after per-range incoming-owner approval.
- [X] T028 [US3] Implement Sheets retrieval in `server/utils/liveDataSheets.ts` and connect it to `server/commands/liveDataRetrieve.ts`. Check owner and grant generation before provider access and result commit, cap mapped rows at 5,000 and integrate Sheets owner approval with `server/commands/liveDataPublication.ts`.
- [X] T029 [US3] Add googleConnect, googleDisconnect, googleAuthorizeRange and googleReassign in `server/routes/api/liveData/google.ts` and register the router in `server/routes/api/liveData/liveData.ts`. Support editor self-transfer and admin bulk reassignment with per-block outcomes.
- [X] T030 [US3] Implement Sheets insertion, consent, transfer and reconnect in `app/editor/components/LiveDataGoogle.tsx` and `app/editor/components/LiveDataPicker.tsx`, plus admin reassignment and frozen-row removal in `app/scenes/Settings/DataGoogle.tsx`.

## Phase 6 — US4 (P2) Diagnose and fix a table

**Independent test.** Preview a malformed mapping, confirm safe diagnostics and cURL, correct and refresh it, and verify readers retain the original snapshot on failure and cannot invoke editor actions.

- [X] T031 [US4] Generate `server/migrations/20261209070400-create-live-data-inspections.js` and implement `server/models/LiveDataInspection.ts`. Apply data-model.md constraints for `LiveDataInspection.fetchContext`, `LiveDataInspection.attemptSequence`, `LiveDataInspection.timestamp`, `LiveDataInspection.method`, `LiveDataInspection.url`, `LiveDataInspection.requestHeaders`, `LiveDataInspection.responseHeaders`, `LiveDataInspection.responseStatus`, `LiveDataInspection.duration`, `LiveDataInspection.parseOutcome`, `LiveDataInspection.excerpt`, and `LiveDataInspection.curlPlaceholders`. Keep the latest attempt and prune unreferenced records.
- [X] T032 [P] [US4] Implement diagnostic sanitization in `server/utils/liveDataInspection.ts` with safe header fields, redacted query values, optional safe excerpts bounded to 64 KB and shell-quoted cURL placeholders for credentials and viewer identifiers.
- [X] T033 [US4] Integrate sanitized attempt writes and ephemeral preview diagnostics in `server/commands/liveDataRetrieve.ts` and `server/routes/api/liveData/liveData.ts`. Implement liveData.inspect with editor, source and viewer checks. Preserve the last eligible result and original timestamp on retrieval failure.
- [X] T034 [US4] Build preview and saved-table inspection and recovery UI in `app/editor/components/LiveDataInspector.tsx`, `app/editor/components/LiveDataPicker.tsx` and `app/editor/components/LiveDataTable.tsx`. Show safe failure reasons, parse details and copyable cURL to authorized editors.

## Phase 7 — Polish and cross-cutting verification

- [X] T035 Instrument table and source identifiers, status, duration, bytes, rows and reuse in `server/commands/liveDataRetrieve.ts` and `server/logging/Metrics.ts`. Capture errors by source, p95 fetch duration and result reuse. Track workspace adoption, incident deduplication and stale-ticket trends against SC-001 through SC-005 using existing event and metrics infrastructure.
- [ ] T036 Execute `specs/001-live-data-tables/quickstart.md` against the implementation, including slug canonicalization, concurrent retrieval and revocation, Redis loss, disablement with queued work, cross-workspace imports, nested Markdown round trips, public redaction and permission checks. Run repository type, lint and format checks from `package.json`, compare warm-page latency, and capture SC-006 release exercise results.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish is the delivery order. US2 uses the shared worker, block and results UI delivered through US1. US3 uses the source adapter, publication grant and result paths. US4 extends saved and preview retrieval across the three sources. Each acceptance scenario can be validated with its own fixtures and prior shared infrastructure.

- Foundation example — T005, T006 and T007 can proceed together after the shared types and model work.
- US1 example — T015 and T016 can proceed together after the connection contract is wired. Complete T017 before integrating saved results in T018.
- US2 example — T023 and T024 can proceed together after the snapshot and publication interfaces are stable. Keep export integration edits separate from the Markdown parser and import reconciliation.
- US3 example — Develop the OAuth callback in T026 alongside the model work in T025 using the grant contract, then integrate it in T027.
- US4 example — Develop the pure sanitizer in T032 alongside persistence in T031, then integrate both in T033.

## Implementation strategy

Deliver US1 after setup and foundation as the MVP. Validate scoped managed connections, preview, durable reuse, personalized isolation and removal before adding public quick links and exports, Sheets ownership, and editor diagnostics in order. Validate each story against its acceptance scenarios and use the quickstart for cross-story verification.
