# Tasks: Live Data Tables

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths are repository-relative. Field citations use the model’s record names and descriptive field labels where no identifier exists. [P] marks independent work within the indicated batch. Use collocated Vitest suites, controlled sources and disposable databases.

## Phase 1 — Setup

Prepare the existing monorepo and reproducible acceptance environment.

- [X] T001 Verify Node engines and Yarn dependencies in package.json with yarn install, then prepare PostgreSQL, Redis, OAuth callback and disposable teams per specs/001-live-data-tables/quickstart.md.
- [X] T002 [P] Define versioned source, draft, result, failure and RPC envelope types from contracts/interfaces.md in shared/types/liveTables.ts, separating private configuration from public labels and projected values.
- [X] T003 [P] Build deterministic inventory, CSV, paginated, failing and delayed HTTP fixtures with request counters and mock Sheets accounts in server/test/liveTables.ts.

## Phase 2 — Foundational prerequisites

Block story work until storage, access checks and bounded transport are available.

- [X] T004 Generate reversible additive migrations via yarn sequelize migration:create --name=live-data-tables in server/migrations/ and register models in server/models/index.ts as introduced. Cover all data-model.md records, UUIDs, timestamps, team-scoped foreign keys, uniqueness, lookup, due, ownership and cleanup indexes. Verify migrate, rollback and reapply.
- [X] T005 [P] Implement data-model.md `Team preferences.reachInternal`, `Team preferences.policy generation` and `Team preferences.rollout membership` in server/models/Team.ts. Combine enrollment with default-on LIVE_DATA_TABLES_ENABLED in server/env.ts and expose effective eligibility in server/presenters/team.ts.
- [X] T006 [P] Implement data-model.md `Binding.team`, `Binding.document`, `Binding.block`, `Binding.approved source fingerprint`, `Binding.generation`, `Binding.author approval`, `Binding.state`, `Binding.stoppedAt`, `Binding.retainUntil`, `Binding.connection` and `Binding.grant` in server/models/LiveTableBinding.ts.
- [X] T007 [P] Implement data-model.md `Audience.binding`, `Audience.reader UUID`, `Audience.shared sentinel`, `Audience.lastViewedAt`, `Audience.nextDueAt`, `Audience.retrieval key`, `Audience.pinned success ID` and `Audience.last attempt ID` in server/models/LiveTableAudience.ts. Persist the access path for later authorization.
- [X] T008 [P] Implement data-model.md `Retrieval.team`, `Retrieval.keyed digest`, `Retrieval.lease owner`, `Retrieval.expiry`, `Retrieval.monotonic fence`, `Retrieval.latest automatic success ID` and `Retrieval.unreferenced expiry` in server/models/LiveTableRetrieval.ts and immutable `Retrieval.selected field values by key`, `Retrieval.success time`, `Retrieval.row count` and `Retrieval.truncation reason` per data-model.md in server/models/LiveTableSuccess.ts.
- [X] T009 Implement authenticated document resolution, canonical IDs, current block lookup, read/edit/download checks, uniform missing responses and rollout guards in server/policies/liveTable.ts. Mount gated Koa routers in server/routes/api/index.ts as added.
- [X] T010 Add opt-in destination checks in server/utils/fetch.ts and server/utils/requestFilteringAgent/index.ts for all DNS answers and connected addresses including mapped IPv4. Enforce plan.md reach exclusions, approved cloud gateways and equivalent proxy checks or fail closed. Suppress sensitive logs and preserve unrelated callers.
- [X] T011 Implement shared GET handling in server/utils/liveTableFetch.ts with normalized base containment, ordered query composition, traversal and ambiguous encoding rejection, exact origin and segment checks, per-hop authorization and header rebuilding, cancellation, aggregate decoded stream and time limits, redirect/page caps, cycle detection and next-link precedence per plan.md. Destroy abandoned streams and distinguish incomplete from failed loads.

**Checkpoint** — Migrations round-trip and every source adapter can use one guarded transport.

## Phase 3 — US1 Publish inventory from a reusable connection (P1, MVP)

Enable admin configuration, editor publication and guest reading. Independently verify Warehouse eligibility, Sales denial, 50 preview rows, 80 published rows labeled “In stock” and private guest controls.

### Tests

- [X] T012 [P] [US1] Cover member summaries, admin CRUD, draft/saved tests, reach defaults, collection scoping, credential replacement, masked responses and audits in server/routes/api/dataConnections/dataConnections.test.ts.
- [X] T013 [P] [US1] Exercise preview, bind, results, refresh and CSV contracts in server/routes/api/liveTables/liveTables.test.ts with slug IDs, stale revisions, forged settings, role and download boundaries, independent 21st-call limits and personalized isolation.
- [X] T014 [P] [US1] Check versioned node round trips, missing and duplicate ID repair across peers and unchanged revisions on refresh in shared/editor/nodes/LiveDataTable.test.ts.
- [X] T015 [P] [US1] Exercise each hop, reach modes, identity headers, pagination, stream limits, empty and malformed JSON, missing fields, stale fallback and deletion deadlines in server/commands/liveTableRetrieve.test.ts with fake time.

### Implementation

- [X] T016 [US1] Implement data-model.md `DataConnection.team`, `DataConnection.creator`, `DataConnection.name`, `DataConnection.HTTP(S) base`, `DataConnection.auth mode`, `DataConnection.key name`, `DataConnection.Encrypted secret payload`, `DataConnection.sendReaderIdentity`, `DataConnection.allCollections`, `DataConnection.scoped collection join`, `DataConnection.auth generation` and `DataConnection.deletedAt` in server/models/DataConnection.ts and server/models/DataConnectionCollection.ts. Use encrypted replacement, compatible omission and atomic mode changes.
- [X] T017 [US1] Validate data-model.md `liveDataTable node v1.blockId`, `liveDataTable node v1.source`, `liveDataTable node v1.connectionId`, `liveDataTable node v1.relative path/query`, `liveDataTable node v1.public URL`, `liveDataTable node v1.spreadsheetId`, `liveDataTable node v1.A1 range`, `liveDataTable node v1.authorId`, `liveDataTable node v1.format`, `liveDataTable node v1.array path segments`, `liveDataTable node v1.field keys`, `liveDataTable node v1.labels` and `liveDataTable node v1.interval minutes` in shared/editor/nodes/LiveDataTable.ts. Register the configuration-only leaf in shared/editor/nodes/index.ts and repair IDs via shared/editor/plugins/RepairPlugin.ts even when disabled.
- [X] T018 [US1] Implement admin and member policies in server/policies/dataConnection.ts and all FR-002 modes in server/utils/liveTableConnection.ts. Reject userinfo and reserved conflicts, attach verified reader headers only when enabled and omit identity for base tests.
- [X] T019 [US1] Implement validated list, info, create, update, delete, test and setReach in server/routes/api/dataConnections/dataConnections.ts with safe server/presenters/dataConnection.ts, test rate limiting, generation checks, actor/team audits, immediate invalidation and deletion freeze.
- [X] T020 [US1] Add gated Settings → Data navigation and member list, admin scope, auth replacement, identity, reach, test status and delete forms in app/scenes/Settings/Data.tsx and app/stores/DataConnectionsStore.ts.
- [X] T021 [US1] Reconcile committed content and lazy reads in server/commands/liveTableBind.ts and server/models/Document.ts. Require editor authorization and collection eligibility for new selections, preserve moves and compatible presentation edits, retire absent blocks and detach incompatible pointers including shared data after personalization.
- [X] T022 [US1] Parse root and nested JSON arrays, discover fields, project selected scalar keys only and handle empty, invalid, truncated and missing selections in server/utils/liveTableParse.ts. Implement stable sort and filter across all rows in shared/utils/liveTableView.ts.
- [X] T023 [US1] Build canonical keyed digests per data-model.md and audience-specific insertion, preview, fresh read and forced load paths in server/commands/liveTableRetrieve.ts. Keep previews unpublished, pin manual results and check authority, generations, fence and current node before commit and delivery. Use short scoped NO_KEY_UPDATE locks outside network calls and nonfatal afterCommit scheduling.
- [X] T024 [US1] Implement strict Zod schemas and preview, bind, batched results and refresh in server/routes/api/liveTables/schema.ts and server/routes/api/liveTables/liveTables.ts. Enforce separate per-user limits and Retry-After. Present ordered rows, opaque IDs, timestamps, incomplete, stale, unavailable and removed states with editor-only remedies in server/presenters/liveTable.ts.
- [X] T025 [US1] Implement download-authorized UTF-8 CSV in server/commands/liveTableCsv.ts and server/routes/api/liveTables/liveTables.ts with current snapshot validation, selected sort keys, shared view logic, displayed headers, quoting and formula protection.
- [X] T026 [US1] Register app/stores/LiveTablesStore.ts in app/stores/RootStore.ts, batch visible reads, coalesce by audience and block with KeyedCoalescedFetch and discard superseded responses. Clear rows on ID-only access, rollout and source events in app/components/WebsocketProvider.tsx and server/queues/processors/WebsocketsProcessor.ts.
- [X] T027 [US1] Add gated /data and From a connection in app/editor/menus/block.tsx and app/editor/LiveTableSettings.tsx with eligible picker, path, array preview, column selection, reorder, rename, cadence, edit and retry guidance. Save via editor transactions and bind after persistence.
- [X] T028 [US1] Mount app/editor/LiveTableView.tsx for the leaf with ordinary responsive table styles, horizontal scrolling, accessible local controls, paging, CSV, relative age, No rows, incomplete and dated failure states, editor-only settings and Refresh now. Verify quickstart.md scenario 1 on mobile and desktop.

## Phase 4 — US2 Keep a linked report current (P1)

Publish public files and coordinate automatic refresh. Independently open 30 equivalent due pages, expect one healthy retrieval and zero fresh reads, then verify a manual copy changes only on force.

### Tests

- [X] T029 [P] [US2] Cover public preview/bind, secret-free requests, quoted and header-only CSV, ambiguous headers and JSON links in server/routes/api/liveTables/links.test.ts.
- [X] T030 [P] [US2] Simulate separate workers, 30 mixed intervals, cache flush, expired leases, late writers, manual pins, inactivity and first due sweep in server/queues/tasks/RefreshLiveTablesTask.test.ts.
- [X] T031 [P] [US2] Verify batching, forced follow-up after success or rejection, audience isolation and invalidation in app/stores/LiveTablesStore.test.ts.

### Implementation

- [X] T032 [US2] Add public URL validation and credential-free guarded requests in server/utils/liveTableLink.ts and server/commands/liveTableRetrieve.ts. Reject secret-bearing links and parse CSV with @fast-csv/parse in server/utils/liveTableParse.ts under shared bounds.
- [X] T033 [US2] Coordinate Redis.ephemeralClient and PostgreSQL leases in server/commands/liveTableLease.ts and server/commands/liveTableRetrieve.ts. Recheck freshness on acquisition, reload winners, retry expired leases, fence writes and queue forced follow-ups even after failure.
- [X] T034 [US2] Page active due audiences by digest in server/queues/tasks/RefreshLiveTablesTask.ts. Revalidate original access and reader identity, use shortest active automatic interval, fan out compatible successes, retry failures next sweep and resume inactive readers on open in server/commands/liveTableRetrieve.ts.
- [X] T035 [US2] Register the five-minute interval, exhaustive zero stagger and Bull sweep in server/queues/tasks/base/CronTask.ts and server/services/cron.ts. Skip disabled work and purge expired pointers and unreferenced payloads without deleting unresolved ownership.
- [X] T036 [US2] Wire From a link, CSV/JSON preview and manual versus automatic updates in app/editor/LiveTableSettings.tsx and app/stores/LiveTablesStore.ts. Verify quickstart.md scenario 2 including cache loss and separate readers.

## Phase 5 — US3 Share and transfer a private spreadsheet (P1)

Publish under revocable member consent. Independently verify KPIs!A1:H40 for a viewer without Google access, suspend the author and transfer only accessible tables.

### Tests

- [X] T037 [P] [US3] Cover connect, callback replay, scope, disconnect, reconnect and blocked renewal after offboarding in plugins/google/server/sheets.test.ts.
- [X] T038 [P] [US3] Test preview, narrowing, requestApproval, approve, takeOwnership, consent, needsOwner and transfer contracts in server/routes/api/liveTables/ownership.test.ts. Reload collaborative state after partial transfer, race suspension with retrieval and advance through expiry.

### Implementation

- [X] T039 [US3] Implement data-model.md `Sheets grant and approval.member`, `Sheets grant and approval.team`, `Sheets grant and approval.provider`, `Sheets grant and approval.encrypted tokens`, `Sheets grant and approval.expiry`, `Sheets grant and approval.generation` and `Sheets grant and approval.revokedAt` in server/models/IntegrationAuthentication.ts.
- [X] T040 [US3] Persist data-model.md `Sheets grant and approval.grant generation`, `Sheets grant and approval.document`, `Sheets grant and approval.block`, `Sheets grant and approval.spreadsheet`, `Sheets grant and approval.tab`, `Sheets grant and approval.normalized authorized rectangle`, `Sheets grant and approval.pending request` and `Sheets grant and approval.consenting candidate` in server/models/LiveTableApproval.ts and server/models/LiveTableConsent.ts.
- [X] T041 [US3] Register own-account googleSheets.connect/disconnect and separate spreadsheets.readonly callback in plugins/google/server/sheets.ts with single-use session/team state, exact redirect and current membership and scope checks before token use or renewal.
- [X] T042 [US3] Integrate fixed-origin Sheets values reads in server/utils/liveTableSheets.ts and server/commands/liveTableRetrieve.ts. Parse links and A1, check grant and rectangle before preview or fetch, preserve author on narrowing, pad blanks and validate headers and limits.
- [X] T043 [US3] Handle disconnect, reconnect, suspension and removal in server/commands/liveTableRevoke.ts and server/models/User.ts. Stop use immediately, fence in-flight work, apply model retention precedence and enforce deadlines on reads before cleanup.
- [X] T044 [US3] Verify exact pending approvals, scoped candidate consent and per-table access in server/commands/liveTableTransfer.ts. Atomically switch verified grants under document lock with revision checks, withTrailingNode and DocumentHelper.applyToState, preserving failed bindings.
- [X] T045 [US3] Add validated requestApproval, approve, takeOwnership, consent, paginated needsOwner and bulk transfer routes in server/routes/api/liveTables/liveTables.ts with role checks and per-table outcomes.
- [X] T046 [US3] Add member Google Sheets integration in plugins/google/app/Sheets.tsx, sheet selection, approval, Reconnect Google and Use my Google account in app/editor/LiveTableSettings.tsx and Needs a new owner consent and admin transfer flows in app/scenes/Settings/Data.tsx. Run quickstart.md scenario 3.

## Phase 6 — US4 Diagnose a broken report (P2)

Let editors correct a failed preview or changed array. Independently verify masked cURL for a missing path and warning clearance after a corrected refresh.

### Tests

- [X] T047 [P] [US4] Test inspect permissions, preview expiry, attempt ordering, cross-reader denial and exclusion from results in server/routes/api/liveTables/inspect.test.ts.
- [X] T048 [P] [US4] Exercise echoed and encoded secrets, identity, cookies, sensitive keys, uncertain fragments, truncation and shell quoting in server/utils/liveTableRedact.test.ts.

### Implementation

- [X] T049 [US4] Implement data-model.md `Inspection.binding generation`, `Inspection.preview ID`, `Inspection.requesting editor`, `Inspection.audience`, `Inspection.attempt sequence` and `Inspection.sanitized diagnostic fields` in server/models/LiveTableInspection.ts with latest-only replacement and preview expiration.
- [X] T050 [US4] Capture bounded contract diagnostics through server/utils/liveTableFetch.ts and server/commands/liveTableRetrieve.ts. Redact before storage, drop unsafe fragments and build shell-quoted cURL with visible substitutions in server/utils/liveTableRedact.ts.
- [X] T051 [US4] Add validated editor-only inspect in server/routes/api/liveTables/liveTables.ts for current eligible attempts or own preview, including safe method, URL, headers, status, timing, body excerpt and parse outcome.
- [ ] T052 [US4] Add Inspect and Copy as cURL in app/editor/LiveTableInspect.tsx from preview and saved errors, link to setting corrections and clear warnings on recovery. Run quickstart.md scenario 4 including the nine-of-ten editor trial.

## Phase 7 — US5 Distribute and reuse reports (P2)

Support saved-only public and offline reading. Independently take the fixture offline, open both share types, export all formats and restore authorized settings without source traffic on distribution.

### Tests

- [X] T053 [P] [US5] Verify standard, descendant and custom-domain results and CSV, revoked or unrelated shares, missing blocks, mutation denial, recursive privacy and zero source calls in server/routes/api/liveTables/shares.test.ts.
- [X] T054 [P] [US5] Cover nested Markdown pairs, unsupported metadata, static fallback, JSON round trips and ordinary tables in shared/editor/nodes/LiveDataTableMarkdown.test.ts.
- [X] T055 [P] [US5] Test direct and queued exports, personalized placeholders, paste, duplication, templates, revision restore, cross-team imports and moves in server/models/helpers/LiveTableExport.test.ts.

### Implementation

- [X] T056 [US5] Extend server/policies/liveTable.ts and server/routes/api/liveTables/liveTables.ts to verify active share coverage and download rights before saved-only lookup and delivery, record shared activity for revalidated sweeps and return unloaded or signIn placeholders.
- [X] T057 [US5] Recursively strip private attrs from public document and share HTML in server/presenters/document.ts and server/models/helpers/DocumentHelper.tsx. Pass share context in app/stores/LiveTablesStore.ts and render saved rows with age and no mutation controls in app/editor/LiveTableView.tsx.
- [X] T058 [US5] Build an export-only saved projection in server/models/helpers/DocumentHelper.tsx for escaped static HTML, supported PDF, Markdown and authorized JSON. Preserve eligible metadata, omit public private settings and replace personalized or unavailable rows with explicit placeholders.
- [X] T059 [US5] Wire the projection into server/routes/api/documents/documents.ts and server/queues/tasks/ExportDocumentTreeTask.ts with existing edition and download checks.
- [X] T060 [US5] Serialize liveDataTable:v1 base64url metadata with escaped fallback in shared/editor/nodes/LiveDataTable.ts and parse as one block in shared/editor/plugins/LiveDataTableMarkdown.ts. Register the parser, validate size/schema, preserve unsupported fallback and handle list and quote prefixes separately.
- [X] T061 [US5] Route imported, pasted, duplicated, templated and restored references through server/commands/liveTableBind.ts and app/editor/LiveTableSettings.tsx for local reauthorization or reconnection. Confirm unchanged moves retain authority while pickers follow destination scope in quickstart.md scenario 5.

## Phase 8 — Polish and cross-cutting concerns

- [X] T062 [P] Emit one safe lookup event per view or load in server/commands/liveTableRetrieve.ts and server/logging/Logger.ts with FR-019 fields, no URLs or content, including reuse and failures. Verify fixture counts and connection audits.
- [X] T063 [P] Check keyboard access, mobile overflow, localization extraction and ordinary table regressions in app/editor/LiveTableView.tsx and app/editor/LiveTableSettings.tsx.
- [X] T064 Implement reporting queries in server/scripts/liveTableMetrics.ts for source errors, p95 duration, reuse, adoption and support outcomes per SC-001–005. Separate support failures per load, tagged tickets per 1,000 tables and quarter-over-quarter stale tickets. Compare matched warm pages and 30-page fixture counts against quickstart.md budgets.
- [X] T065 Verify switch-off during queued and in-flight work, client clearing, preserved parsing and reactivation per specs/001-live-data-tables/quickstart.md scenario 6. Check server/env.ts rollout configuration for schema and compatible readers before writes, partner access March 1 and targeted GA April 27, 2027.
- [X] T066 Run all changed collocated suites individually with yarn test, yarn tsc and scoped Oxlint and oxfmt checks from package.json. Resolve regressions and record measured acceptance outcomes against specs/001-live-data-tables/quickstart.md, separating future production metrics.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish is the recommended integration order. US2 and US3 each require US1. US4 and US5 can start with US1 fixtures and complete cross-source checks after US2 and US3. Neither P2 story requires the other. Serialize edits to shared routers, retrieval and settings files. Run each story’s tests before implementation and again at its checkpoint.

## Parallel examples

After T001 run T002 with T003. After migration design run T005–T008 together. Within each story launch these isolated test batches together.

| Story | Concurrent tasks |
|---|---|
| US1 | T012–T015 |
| US2 | T029–T031 |
| US3 | T037 and T038 |
| US4 | T047 and T048 |
| US5 | T053–T055 |

## Implementation strategy

Validate the Warehouse runbook through T028 as the internal MVP. Add linked refresh and Sheets incrementally, then diagnostics and distribution. Keep incomplete paths gated. Run the full acceptance matrix before rollout and measure adoption at GA +60 days and support trends after the first full quarter.
