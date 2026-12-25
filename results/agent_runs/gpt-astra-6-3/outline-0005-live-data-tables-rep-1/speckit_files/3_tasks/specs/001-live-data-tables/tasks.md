# Tasks: Live Data Tables

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths start at repository root. [P] identifies concurrent work within the batches below. Use strict TypeScript, existing dependencies and collocated Vitest suites. Field citations use camelCase for prose-only fields, source discriminators for variants and DataConnection for its collection join. Apply the model’s common PostgreSQL key, timestamp, scoping, relationship and deletion rules to every record.

## Phase 1: Setup

**Goal** — Prepare reproducible environments.

**Independent check** — Confirm isolated database, Redis and controlled upstream counters are available.

- [ ] T001 [P] Verify package.json engines and yarn.lock with yarn install --immutable and prepare separate development and test services per specs/001-live-data-tables/quickstart.md.
- [ ] T002 [P] Build reusable clock, role, collection, delayed HTTP and Google fixtures with request counters in server/test/liveDataTableFixtures.ts per specs/001-live-data-tables/quickstart.md.

## Phase 2: Foundational prerequisites

**Goal** — Support inert content and trusted server execution before enabling writers.

**Independent check** — Round-trip disabled nodes, migrate both databases and verify denied requests produce zero outbound traffic.

- [ ] T003 [P] Implement shared discriminated validation and inert unknown versions in shared/types/liveDataTable.ts following [data-model.md](data-model.md) `LiveDataTable.blockId`, `LiveDataTable.version`, `LiveDataTable.source`, `LiveDataTable.arrayPath`, `LiveDataTable.columns`, `LiveDataTable.intervalMinutes` and [data-model.md](data-model.md) `connection.connectionId`, `connection.path` and [data-model.md](data-model.md) `link.url`, `link.format` and [data-model.md](data-model.md) `sheets.spreadsheetId`, `sheets.sheetId`, `sheets.range`, `sheets.authorId`.
- [ ] T004 [P] Define LIVE_DATA_TABLES_ENABLED in server/env.ts and centralize operator precedence, injected UTC clock, partner allowlist and both plan release boundaries in server/policies/liveDataTableRelease.ts. Expose eligibility through server/presenters/team.ts.
- [ ] T005 [P] Generate additive create-live-data-tables migration via Yarn Sequelize CLI in server/migrations/ using specs/001-live-data-tables/data-model.md for all records, indexes, joins, pending intents and cascades. Run yarn db:migrate for development and test.
- [ ] T006 Register selectable atom readers across app, server and collaboration schemas in shared/editor/nodes/LiveDataTable.ts and shared/editor/nodes/index.ts. Use shared/editor/plugins/RepairPlugin.ts for missing and duplicate IDs and fresh paste IDs without granting access.
- [ ] T007 [P] Implement encrypted replacement, collection join and network policy persistence in server/models/DataConnection.ts and server/models/Team.ts per [data-model.md](data-model.md) `DataConnection.teamId`, `DataConnection.creatorId`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authKind`, `DataConnection.keyName`, `DataConnection.credentials`, `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, `DataConnection.generation`, `DataConnection.deletedAt`, `DataConnection.connectionId`, `DataConnection.collectionId` and [data-model.md](data-model.md) `Team preference.reachInternalServices`, `Team preference.policyGeneration`.
- [ ] T008 [P] Implement grant and binding lifecycle records in server/models/SourceApproval.ts and server/models/TableBinding.ts per [data-model.md](data-model.md) `SourceApproval.teamId`, `SourceApproval.documentId`, `SourceApproval.blockId`, `SourceApproval.approvingMemberId`, `SourceApproval.sourceKind`, `SourceApproval.connectionId`, `SourceApproval.accountId`, `SourceApproval.spreadsheetId`, `SourceApproval.sheetId`, `SourceApproval.approvedRectangle`, `SourceApproval.consentGeneration`, `SourceApproval.revokedAt` and [data-model.md](data-model.md) `TableBinding.documentId`, `TableBinding.blockId`, `TableBinding.teamId`, `TableBinding.configDigest`, `TableBinding.generation`, `TableBinding.approvalId`, `TableBinding.state`, `TableBinding.freezeReason`, `TableBinding.frozenAt`, `TableBinding.expiresAt`.
- [ ] T009 [P] Implement durable claims, encrypted reusable data and audience snapshots in server/models/RetrievalGroup.ts and server/models/TableResult.ts per [data-model.md](data-model.md) `RetrievalGroup.teamId`, `RetrievalGroup.requestDigest`, `RetrievalGroup.claimedSequence`, `RetrievalGroup.leaseUntil`, `RetrievalGroup.lastAttemptAt`, `RetrievalGroup.nextDueAt`, `RetrievalGroup.normalizedResponse`, `RetrievalGroup.successTime` and [data-model.md](data-model.md) `TableResult.bindingId`, `TableResult.audienceKey`, `TableResult.groupId`, `TableResult.compatibilityDigest`, `TableResult.rows`, `TableResult.truncationReason`, `TableResult.lastSuccessAt`, `TableResult.lastViewedAt`, `TableResult.lastPublishedSequence`, `TableResult.status`, `TableResult.safeErrorCode`.
- [ ] T010 [P] Extend server/utils/fetch.ts and server/utils/requestFilteringAgent/index.ts with opt-in validated DNS pinning, IPv4/IPv6 exclusions, private network and gateway checks per contracts/interfaces.md. Preserve unrelated defaults.
- [ ] T011 Register models in server/models/index.ts and enforce canonical document, team, editor, reader, current node, approval, audience and release checks in server/policies/liveDataTable.ts. Reject mismatches during event lag.
- [ ] T012 Build server/utils/liveTableRequest.ts around the guarded transport for all operations. Enforce source URL and header rules, per-hop reauthorization before credentials, manual redirects, next precedence, cycle detection, cumulative streamed wire/decoded limits, abort and cleanup per specs/001-live-data-tables/contracts/interfaces.md.
- [ ] T013 Mount authenticated validated RPC routers in server/routes/api/index.ts with shared strict schemas, standard errors, private no-store responses and independent preview/force throttles with retry delay in server/routes/api/liveTables/schema.ts.

## Phase 3: User Story 1 — Keep a runbook current (P1, MVP)

**Goal** — Deliver admin connections and shared scheduled JSON tables.

**Independent check** — Run Inventory and Timing in quickstart.md. Verify 50 preview rows, 80 guest rows, one retrieval across 30 pages, move survival, forced refresh and deletion cutoff.

- [ ] T014 [P] [US1] Cover directory, admin CRUD, test GET, policy, secret replacement, collection selection and audit contracts in server/routes/api/dataConnections/LiveDataTable.test.ts.
- [ ] T015 [P] [US1] Cover preview, configure, list and refresh contracts including slug resolution, forged input, throttling, guest access and independent copies in server/routes/api/liveTables/LiveDataTable.test.ts.
- [ ] T016 [P] [US1] Exercise transport limits, pagination, blocked destinations and credential containment with controlled fixtures in server/utils/LiveDataTableRequest.test.ts.
- [ ] T017 [P] [US1] Exercise concurrent claims across workers, failure spacing, manual isolation, expiry, cache eviction and late publication with real PostgreSQL and Redis in server/commands/LiveDataTableRefresh.test.ts.
- [ ] T018 [US1] Implement admin and member policies in server/policies/dataConnection.ts and transactional credential rotation, deletion, generation invalidation and actor/team/time audits in server/commands/dataConnectionUpdate.ts.
- [ ] T019 [US1] Implement all dataConnections methods in server/routes/api/dataConnections/dataConnections.ts and allowlisted settings and directory responses in server/presenters/dataConnection.ts including filtered pagination and guarded base tests.
- [ ] T020 [P] [US1] Build Settings → Data directory, admin forms, network switch and collection picker with app/stores/DataConnectionsStore.ts and app/scenes/Settings/Data.tsx. Register the route in app/routes/index.tsx.
- [ ] T021 [P] [US1] Implement bounded paginated JSON array discovery, field validation, nulls, empty arrays, lookahead truncation and independent key mapping in server/utils/liveTableMapping.ts.
- [ ] T022 [US1] Implement expiring single-use configure intents in server/commands/liveTableConfigure.ts and persisted reconciliation in server/queues/processors/LiveDataTableProcessor.ts for collaborative/API saves, revisions, restores, moves, copies, templates and deletions. Match actor, digest and generation, preserve established grants and invalidate superseded work.
- [ ] T023 [US1] Build canonical group and compatibility digests in server/utils/liveTableDigest.ts per model transition 3. Reproject label/order edits without advancing success and hide incompatible rows.
- [ ] T024 [US1] Implement Redis.ephemeralClient coalescing and transactional NO_KEY_UPDATE claims in server/commands/liveTableRefresh.ts. Join loads, reuse authorized fresh material, fence retries, release locks before I/O and recheck rights before dispatch.
- [ ] T025 [US1] Publish per mapping in server/commands/liveTablePublish.ts with ordered locks, live authority, sequence and generation checks. Preserve compatible successes on error, replace on empty success and invalidate clients without values after commit.
- [ ] T026 [US1] Dispatch five-minute checks in server/services/cron.ts and server/queues/tasks/LiveDataTableRefreshTask.ts. Track seven-day activity, shortest automatic interval, participation changes, abandoned claims and nonfatal after-commit insertion, resume and forced work. Exclude manual snapshots from automatic fan-out.
- [ ] T027 [US1] Freeze deleted sources immediately in server/commands/liveTableFreeze.ts and enforce read cutoff plus batched purge in server/queues/tasks/LiveDataTableCleanupTask.ts. Retain placeholders, discard obsolete group data and diagnostics and run cleanup while disabled.
- [ ] T028 [US1] Implement liveTables.preview, configure, list and refresh in server/routes/api/liveTables/liveTables.ts and server/presenters/liveTable.ts. Keep previews transient, validate block sets, batch indexed saved reads, return permitted actions and enqueue eligible work without blocking cached responses.
- [ ] T029 [P] [US1] Implement session-scoped KeyedCoalescedFetch batching, invalidation and permission/config reset in app/stores/LiveTablesStore.ts and register in app/stores/RootStore.ts.
- [ ] T030 [P] [US1] Build accessible connection selection, array preview, ordered labels, schedule and generation conflict handling in app/editor/components/LiveDataTableDialog.tsx. Apply accepted settings through collaborative transactions only.
- [ ] T031 [US1] Wire eligible editor /data discovery in app/editor/menus/block.tsx and responsive semantic windowed node view in app/editor/components/LiveDataTable.tsx with deferred reads, relative success, truncation, loading, empty, failure, stale, removal, manual prompts and Refresh now.

## Phase 4: User Story 2 — Publish a reference table from a link (P1)

**Goal** — Publish saved link results across shares and portable formats.

**Independent check** — Run Public file in quickstart.md with two sessions, revoked custom-domain share and offline source. Verify visible CSV order and one block per reimport.

- [ ] T032 [P] [US2] Cover link preview, share list and download contracts including revoked shares, stale versions and unauthorized indices in server/routes/api/liveTables/LiveDataTableSharing.test.ts.
- [ ] T033 [P] [US2] Cover nested Markdown round trips after empty paragraphs, malformed markers, JSON and offline static projection in server/models/helpers/LiveDataTableExport.test.ts.
- [ ] T034 [US2] Extend server/utils/liveTableMapping.ts and server/commands/liveTableConfigure.ts for validated direct links, bounded @fast-csv/parse headers, malformed input and JSON. Add From a link to app/editor/components/LiveDataTableDialog.tsx.
- [ ] T035 [US2] Resolve active shares using documents.info conventions and custom hosts in server/routes/api/liveTables/liveTables.ts. Record shared activity only, forbid retrieval and editor actions and render unloaded notices in app/editor/components/LiveDataTable.tsx.
- [ ] T036 [US2] Implement liveTables.download in server/routes/api/liveTables/liveTables.ts with download policy, audience, success version and ordered index validation, quoted mapped labels and formula neutralization.
- [ ] T037 [US2] Add local stable sorting, filtering and authorized visible CSV controls in app/editor/components/LiveDataTable.tsx. Reset on audience or version change.
- [ ] T038 [US2] Project current requester snapshots without retrieval in server/models/helpers/DocumentHelper.tsx, server/queues/tasks/ExportHTMLZipTask.ts and server/queues/tasks/ExportMarkdownZipTask.ts including PDF rendering. Keep server/queues/tasks/ExportJSONTask.ts configuration-only.
- [ ] T039 [US2] Implement escaped paired v1 Markdown fallback in shared/editor/nodes/LiveDataTable.ts and linear same-parent bounded marker parsing in shared/editor/rules/liveDataTable.ts. Separate leading blank lines, preserve malformed content and route Markdown/JSON imports through destination checks and reconnection.

## Phase 5: User Story 3 — Share a private spreadsheet responsibly (P1)

**Goal** — Publish approved ranges and recover ownership safely.

**Independent check** — Run Sheets in quickstart.md. Check unchanged author, blocked expansion, disconnect, suspension during retrieval, mixed reassignment and expiry.

- [ ] T040 [P] [US3] Cover sheets.connect, callback and disconnect contracts including replay, wrong team and insufficient scope in plugins/google/server/LiveDataTable.test.ts.
- [ ] T041 [P] [US3] Cover approve, takeover, needsOwner and reassign contracts including both-axis containment, delayed revocation and partial failures in server/routes/api/liveTables/LiveDataTableSheets.test.ts.
- [ ] T042 [US3] Implement encrypted member consent storage in server/models/SheetsAccount.ts per [data-model.md](data-model.md) `SheetsAccount.teamId`, `SheetsAccount.memberId`, `SheetsAccount.providerSubject`, `SheetsAccount.accessToken`, `SheetsAccount.refreshToken`, `SheetsAccount.expiry`, `SheetsAccount.scopes`, `SheetsAccount.revokedAt`, `SheetsAccount.generation` and register in server/models/index.ts.
- [ ] T043 [US3] Implement APP-only sheets.connect and disconnect in server/routes/api/sheets/sheets.ts and separate read-only OAuth callback in plugins/google/server/google.ts via server/utils/oauth.ts with single-use session/team state and membership checks before renewal.
- [ ] T044 [US3] Build fixed-endpoint approved Sheets reads in server/utils/liveTableSheets.ts with stable tab resolution, explicit bounds, subset checks before preview or retrieval, header mapping and authorized lookahead under shared budgets.
- [ ] T045 [US3] Implement liveTables.approve and takeover in server/routes/api/liveTables/liveTables.ts and server/commands/liveTableOwnership.ts. Bind insertion to member, preserve author for edits, require fresh consent for expansion and verified read before atomic generation-checked collaborative transfer. Keep prior state on failure.
- [ ] T046 [US3] Enforce synchronous disconnect and departure checks in server/policies/liveDataTable.ts and server/queues/processors/LiveDataTableProcessor.ts. Override indefinite disconnect freeze on departure, revoke reusable data and expire from departure via server/commands/liveTableFreeze.ts.
- [ ] T047 [US3] Implement admin paginated needsOwner and batch reassign in server/routes/api/liveTables/liveTables.ts with value-free references, per-item consent and access checks, independent outcomes, expiry cancellation and refresh on success.
- [ ] T048 [P] [US3] Add member connect, disconnect and reconnect in app/scenes/Settings/Integrations/GoogleSheets.tsx and admin Needs a new owner selection and batch results in app/scenes/Settings/Data.tsx.
- [ ] T049 [P] [US3] Wire From Google Sheets, validated display link, range approval, Reconnect Google and Use my Google account into app/editor/components/LiveDataTableDialog.tsx and app/editor/components/LiveDataTable.tsx.

## Phase 6: User Story 4 — Show each reader their shifts (P2)

**Goal** — Isolate identity-bearing requests and every derived view.

**Independent check** — Run Identity in quickstart.md with two readers and an anonymous visitor. Check headers, scheduled results, downloads, sign-in notice and mid-flight revocation.

- [ ] T050 [P] [US4] Cover per-reader list, refresh, share, download and export isolation in server/routes/api/liveTables/LiveDataTableIdentity.test.ts.
- [ ] T051 [P] [US4] Cover scheduled actual-reader checks, identity changes and late responses in server/queues/tasks/LiveDataTableIdentity.test.ts.
- [ ] T052 [US4] Expose Send reader identity in app/scenes/Settings/Data.tsx and server/routes/api/dataConnections/dataConnections.ts. Invalidate old scopes on change and derive audience and identity version from authenticated membership in server/utils/liveTableDigest.ts.
- [ ] T053 [US4] Inject verified X-Outline-User-Email and X-Outline-User-Id only within connection scope in server/utils/liveTableRequest.ts. Revalidate actual reader on scheduled dispatch, every hop and publication in server/commands/liveTableRefresh.ts and server/commands/liveTablePublish.ts.
- [ ] T054 [US4] Require exact audience across results, attempts, CSV and exports in server/policies/liveDataTable.ts and server/presenters/liveTable.ts. Return sign-in only on personalized shares and clear previous session data in app/stores/LiveTablesStore.ts and app/editor/components/LiveDataTable.tsx.

## Phase 7: User Story 5 — Diagnose a broken table (P2)

**Goal** — Give editors safe, actionable diagnostics.

**Independent check** — Run Recovery in quickstart.md. Verify editor-only redacted attempts, unchanged preview state, stale rows and timestamp advancement after correction.

- [ ] T055 [P] [US5] Cover liveTables.inspect and preview contracts for editors, other audiences, readers and shares in server/routes/api/liveTables/LiveDataTableInspection.test.ts.
- [ ] T056 [P] [US5] Cover encoded echoes, cookies, identity, unsafe samples and shell quoting in server/utils/LiveDataTableInspection.test.ts.
- [ ] T057 [US5] Implement latest-attempt persistence in server/models/Inspection.ts per [data-model.md](data-model.md) `Inspection.bindingId`, `Inspection.audienceKey`, `Inspection.sequence`, `Inspection.sanitizedRequest`, `Inspection.responseSample`, `Inspection.outcome` and register in server/models/index.ts.
- [ ] T058 [US5] Capture contract request/response fields and parse outcome in server/utils/liveTableInspection.ts and server/utils/liveTableRequest.ts. Scrub before sample clipping, persistence or output, withhold unsafe bodies and build placeholder-based shell-quoted cURL.
- [ ] T059 [US5] Persist sequence-fenced saved attempts independently of success in server/commands/liveTablePublish.ts. Return transient preview details and editor-only current-audience inspect in server/routes/api/liveTables/liveTables.ts.
- [ ] T060 [US5] Add keyboard-accessible inspection, Copy as cURL, field corrections, retry timing and stale recovery in app/editor/components/LiveDataTableDialog.tsx and app/editor/components/LiveDataTable.tsx. Clear transient diagnostics on close or permission loss.

## Phase 8: Polish & cross-cutting concerns

**Goal** — Validate release safety and measurable outcomes.

**Independent check** — Use Operations and acceptance measurements in quickstart.md and distinguish pre-release evidence from post-launch tracking.

- [ ] T061 [P] Implement content-free FR-24 load events and low-cardinality error, reuse and retrieval-only p95 metrics in server/logging/liveDataTable.ts and instrument server/commands/liveTableRefresh.ts and server/presenters/liveTable.ts. Exclude source details from error reporting.
- [ ] T062 [P] Verify operator defaults, UTC rollout boundaries, cancellation during queued and active work, disabled OAuth/export and retained inert nodes in server/policies/LiveDataTableRelease.test.ts.
- [ ] T063 Run yarn test LiveDataTable, yarn tsc and yarn lint per specs/001-live-data-tables/quickstart.md. Reload persisted records and repeat all seven scenarios including mobile, keyboard and custom-domain flows.
- [ ] T064 Measure matched page latency, reuse, due ticks, privacy and editor trial outcomes per specs/001-live-data-tables/quickstart.md. Verify reporting supports SC-01–04 adoption and separate support denominators and quarterly baseline in specs/001-live-data-tables/spec.md.

## Dependencies & execution order

Setup → Foundation → US1 → {US2, US3, US4, US5} → Polish.

US1 provides the binding, request and publication paths. Each later story can start with US1 fixtures. Complete US2 before checking personalized exports in US4 and US4 before checking personalized inspection in US5. Merge overlapping router, view and command edits in phase order. Keep unsupported source kinds and identity settings closed until their handlers are ready.

Within each phase start contract checks before implementation. Complete each consecutive [P] batch after preceding prerequisites and before the next serial task. Run each story’s independent check before accepting it.

## Parallel examples

| Story | Concurrent tasks |
| --- | --- |
| US1 | T014–T017 cover separate contracts and infrastructure. Later pair T020 with T021 and T029 with T030. |
| US2 | T032 checks share and download policy while T033 checks portability. |
| US3 | Pair T040 with T041, then T048 with T049 after ownership APIs. |
| US4 | T050 covers interactive access while T051 checks worker identity. |
| US5 | T055 checks endpoint access while T056 checks sanitization. |

## Implementation strategy

Validate the connection MVP through T031 in a controlled workspace. Deploy inert readers before enabling writers. Add link distribution and Sheets ownership as separate P1 increments, then identity and diagnostics. Keep production exposure subject to the release gates and all acceptance checks. Roll back exposure first and retain schema, readers and expiry cleanup.
