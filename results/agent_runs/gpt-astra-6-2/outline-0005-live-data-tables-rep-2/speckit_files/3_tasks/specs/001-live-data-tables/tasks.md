---
description: "Implementation checklist for Live Data Tables"
---

# Tasks: Live Data Tables

Use [the specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [RPC contract](contracts/rpc.md) and [validation guide](quickstart.md). Implementation paths are relative to the repository root. Each field citation uses the record and field wording in the data model. Tasks marked **[P]** can run together in the groups identified below.

## Phase 1 — Setup

Prepare the existing monorepo and rollout controls.

- [ ] T001 Use the Node and Yarn versions in `package.json` and the PostgreSQL, Redis and controlled source fixture setup in `specs/001-live-data-tables/quickstart.md` to establish a reproducible development environment.
- [ ] T002 Add DATA_TABLES_ENABLED in `server/env.ts` and central eligibility in `server/utils/dataTablesEnabled.ts`. Default on, gate flagged dataTables partners from March 1 and all teams from April 27, 2027 at midnight UTC. Expose resolved team capability through `server/presenters/team.ts`.

## Phase 2 — Foundation

Complete this phase before starting a story. The document owns configuration, the database owns authorized bindings and results, and Redis coordinates retrieval.

- [ ] T003 Define the credential-free discriminated config and validation in `shared/types/liveDataTable.ts`. Cover each source variant, selector, column and schedule. Implement the definitions in [data-model.md](data-model.md) for `Live table node.version`, `Live table node.occurrence UUID`, `Live table node.discriminated source`, `Live table node.connectionId`, `Live table node.relative path/query`, `Live table node.public URL`, `Live table node.spreadsheetId`, `Live table node.range`, `Live table node.responsible member`, `Live table node.JSON array selector`, `Live table node.ordered key/label pairs`, `Live table node.refresh interval`.
- [ ] T004 [P] Register the atomic node in `shared/editor/nodes/LiveDataTable.ts` and `shared/editor/nodes/index.ts` even when disabled. Use RepairPlugin for missing/duplicate IDs in document order, keep first valid ID and assign new IDs on paste.
- [ ] T005 [P] Generate an additive Sequelize CLI migration under `server/migrations/` named `create-live-data-tables` (CLI assigns timestamp). Implement all records, foreign keys, uniqueness, due/activity/owner/source indexes and rollback from `specs/001-live-data-tables/data-model.md`. Include immutable snapshot versions and viewer-specific activity.
- [ ] T006 Register occurrence models in `server/models/index.ts` and implement `server/models/DataTableOccurrence.ts` and `server/models/DataTableBinding.ts` including composite keys, indexes and immutable retention pins. Implement the definitions in [data-model.md](data-model.md) for `Occurrence index.documentId`, `Occurrence index.blockId`, `Occurrence index.teamId`, `Occurrence index.source/grant references`, `Occurrence index.approved sheet and owner binding`, `Occurrence index.config fingerprint`, `Occurrence index.lastViewedAt`, `Occurrence index.interval`, `Occurrence index.handover/retention start`.
- [ ] T007 Implement versioned durable success and audience bindings in `server/models/DataTableSnapshot.ts` and `server/models/DataTableBinding.ts`, pruning only unreferenced versions. Implement the definitions in [data-model.md](data-model.md) for `Occurrence result binding.documentId`, `Occurrence result binding.blockId`, `Occurrence result binding.audience`, `Occurrence result binding.fingerprint`, `Occurrence result binding.successful version`, `Occurrence result binding.serveUntil`.
- [ ] T008 Implement lookup, publication and freshness in `server/models/DataTableSnapshot.ts`. Include exact source authorization, policy, selector, ordered repeated query values, Sheets range/grant and viewer ID/email where applicable in nonsecret keys. Exclude display and occurrence settings. Implement the definitions in [data-model.md](data-model.md) for `Result identity and snapshot.teamId`, `Result identity and snapshot.canonical request fingerprint`, `Result identity and snapshot.authorization generation`, `Result identity and snapshot.audience`, `Result identity and snapshot.latest successful version`, `Result identity and snapshot.rows`, `Result identity and snapshot.keys`, `Result identity and snapshot.successfulAt`, `Result identity and snapshot.truncation`, `Result identity and snapshot.lease generation`.
- [ ] T009 Implement sanitized latest-attempt storage separately in `server/models/DataTableAttempt.ts`. Failures preserve successful rows and time. Implement the definitions in [data-model.md](data-model.md) for `Latest attempt.result identity`, `Latest attempt.attempt time`, `Latest attempt.duration`, `Latest attempt.status`, `Latest attempt.bytes`, `Latest attempt.row count`, `Latest attempt.parse outcome`, `Latest attempt.sanitized diagnostic fields`.
- [ ] T010 Implement gated canonical document/occurrence resolution and binding reconciliation in `server/commands/dataTableResolve.ts` and persist/reconcile from `server/models/Document.ts`. Recheck on reads for index lag. Handle API/Yjs edits, moves, revisions, template copies, duplication, import and deletion. Require server authorization before new credentialed use, preserve valid moved bindings and reject ambiguous, missing or foreign references. Authorize share domain, published subtree, member and audience before cache access.

## Phase 3 — US1 · Keep an inventory runbook current (P1, MVP)

Verify Warehouse can select Inventory while Finance cannot. Move an existing table, refresh stock, and open as a guest. Compare thirty simultaneous opens and two personalized readers using the upstream counter.

- [ ] T011 [US1] Implement connection storage and collection joins in `server/models/DataConnection.ts`, including write-only replacement, tombstones and authorization invalidation. Implement the definitions in [data-model.md](data-model.md) for `Workspace connection.UUID`, `Workspace connection.teamId`, `Workspace connection.creatorId`, `Workspace connection.name`, `Workspace connection.normalized base URL`, `Workspace connection.auth kind`, `Workspace connection.key name`, `Workspace connection.encrypted credential`, `Workspace connection.allCollections`, `Workspace connection.sendReaderIdentity`, `Workspace connection.authorization generation`, `Workspace connection.deletedAt`.
- [ ] T012 [US1] Implement deployment-aware internal access and transactional audit in `server/models/Team.ts`. Default on for self-hosted and off for cloud. Leave unrelated network preferences intact. Implement the definitions in [data-model.md](data-model.md) for `Team preference.reachInternalServices`, `Team preference.policy generation`.
- [ ] T013 [US1] Extend `server/utils/fetch.ts` with sensitive request handling and implement table policy in `server/utils/dataTableFetch.ts`. Constrain managed paths, credentials and identity to the authorized base. Validate DNS and actual destination on every page and redirect, prevent header overrides, suppress raw request/error logging, and apply all five auth modes and opt-in viewer headers.
- [ ] T014 [US1] Build bounded GET parsing in `server/commands/dataTableRetrieve.ts` with streaming decoded-byte accounting, cancellation and cycle detection. Support root/selected JSON arrays and quoted CSV with header row. Resolve relative rel=next, next, links.next in precedence order. Enforce cumulative 20 pages, five redirects, 15 seconds, 10 MB and 5,000 rows. Distinguish truncation, empty success and failure. Emit sanitized diagnostics for preview/latest attempt per contract.
- [ ] T015 [US1] Add validated member listing, admin info/create/update/delete/base GET test and settings/updateSettings in `server/routes/api/dataConnections/dataConnections.ts` and `server/routes/api/dataTables/settings.ts`. Mount in `server/routes/api/index.ts`. Paginate, allowlist presenter fields, scope to actual collection/team, preserve omitted secrets and audit changes with actor/team.
- [ ] T016 [US1] Implement removal and cleanup in `server/commands/dataConnectionDelete.ts` and `server/queues/tasks/DataTableCleanupTask.ts`. Invalidate immediately and pin only previously authorized versions until 30 days from deletion. Enforce expiry on reads, fence in-flight work, schedule cleanup and show Source removed.
- [ ] T017 [US1] Coordinate loads in `server/commands/dataTableLoad.ts` using renewable Redis.ephemeralClient locks, a fenced DB generation and post-lock freshness check. Coalesce ordinary and concurrent forced loads across workers, serve durable successes during Redis loss, and recheck access, binding, gate, policy and source generation before I/O and publication. Compute shortest eligible interval and preserve manual results.
- [ ] T018 [US1] Implement validated preview/result/refresh routes in `server/routes/api/dataTables/dataTables.ts` and mount them in `server/routes/api/index.ts`. Editor preview returns 50 rows and diagnostics ephemerally, enforcing new-selection availability. Rate-limit preview and refresh independently to 20/min/user including failed requests. Resolve saved requests solely by canonical locator, project configured columns, track signed-in activity and return contract states, audience-safe cache headers and successfulAt.
- [ ] T019 [US1] Register five-minute work in `server/services/cron.ts` and `server/routes/api/cron/cron.ts`. In `server/queues/tasks/DataTableRefreshTask.ts` batch indexed due equivalents viewed within seven days, including eligible viewer bindings. Skip manual-only or disabled work and reauthorize on dispatch and publication.
- [ ] T020 [P] [US1] Build gated Settings → Data management in `app/scenes/Settings/Data.tsx` and wire into settings routing/navigation. Include member summaries, admin forms, collection selection, credential replacement, status test, identity and internal access.
- [ ] T021 [P] [US1] Implement a keyed coalescing result/refresh store in `app/stores/DataTablesStore.ts` and register in `app/stores/RootStore.ts`. Scope state by locator and audience, await forced follow-ups, clear inaccessible data and preserve success time on failures.
- [ ] T022 [US1] Wire /data into `app/editor/extensions/BlockMenu.tsx` and create `app/editor/components/DataTableDialog.tsx` for connection/path/query, selector preview, ordered columns, labels and interval. Insert after preview as one block, reopen to edit and preserve shared configuration.
- [ ] T023 [US1] Register and render the node view in `app/editor/components/LiveDataTable.tsx` using the result store, normal table styling, edit-only controls and Refresh now. Expose relative age, truncation, loading, stale/error, removed, unavailable and empty states accessibly. Keep rows out of document info, Yjs and revisions.

## Phase 4 — US2 · Publish reference data from a link (P1)

Preview 50 of 80 CSV rows, publish all 80 on a custom domain, and confirm the share makes zero upstream requests. Compare two readers and verify a permitted filtered/sorted CSV download.

- [ ] T024 [US2] Implement public URL selection in `app/editor/components/DataTableDialog.tsx` and credential-free quick-link GETs in `server/utils/dataTableFetch.ts`. Enforce team policy and cumulative limits across validated public redirects and pages.
- [ ] T025 [P] [US2] Implement stable sort/filter/projection and CSV quoting for labels and values in `shared/utils/dataTableView.ts`, shared by renderer and download.
- [ ] T026 [P] [US2] Implement saved-only batch projection in `server/models/helpers/DataTableExport.ts` for current share/requester audiences. Render sign-in or unloaded placeholders, expiry and age without upstream reads. Recheck gate and authority on every read.
- [ ] T027 [US2] Wire share/custom-domain result loads and browser print into `app/editor/components/LiveDataTable.tsx` with saved-only context. Add keyboard-operable sorting, local filtering and horizontal scrolling. Keep display changes private to each view.
- [ ] T028 [US2] Implement version-checked download in `server/routes/api/dataTables/download.ts`, mount it and wire the download control in `app/editor/components/LiveDataTable.tsx`. Reauthorize current document/share download rights, enforce audience, apply identical transforms, reject stale versions and return an attachment.
- [ ] T029 [US2] Integrate batched static projection into `server/models/helpers/DocumentHelper.tsx` and individual/archive HTML, Markdown and available PDF paths. Preserve PDF entitlement and JSON live config. Include static age/placeholder and a versioned credential-free Outline Markdown marker. Implement linear paired-marker import/serialization in `shared/editor/nodes/LiveDataTable.ts`, preserving nested indentation and invalid-marker fallback. Reauthorize restored bindings.

## Phase 5 — US3 · Share a private Sheets range (P2)

Insert a private KPI range, change its range as another editor, disconnect or suspend the owner during a read and bulk reassign to a consenting member. Check successful and inaccessible transfers separately, including retained rows at expiry.

- [ ] T030 [P] [US3] Implement member grant persistence in `server/models/DataTableSheetsGrant.ts` with generation invalidation and membership checks. Implement the definitions in [data-model.md](data-model.md) for `Sheets grant.UUID`, `Sheets grant.teamId`, `Sheets grant.userId`, `Sheets grant.provider account subject`, `Sheets grant.encrypted renewable grant`, `Sheets grant.generation`, `Sheets grant.disconnectedAt`.
- [ ] T031 [P] [US3] Implement scoped, revocable, single-use consent in `server/models/DataTableOwnerConsent.ts`. Validate current binding and consume atomically with accepted transfer. Implement the definitions in [data-model.md](data-model.md) for `Owner consent.grant`, `Owner consent.team`, `Owner consent.occurrence`, `Owner consent.old/new spreadsheet or owner`, `Owner consent.expiry`, `Owner consent.consumedAt`.
- [ ] T032 [US3] Add member connect/callback/disconnect in `plugins/google/server/sheets.ts` and register with Google plugin. Bind OAuth state to team, session and member, request offline spreadsheets.readonly, encrypt renewal and invalidate synchronously on disconnect. Expose controls under Settings → Integrations in `app/scenes/Settings/GoogleSheets.tsx`.
- [ ] T033 [US3] Add fixed Google values endpoint adapter in `server/commands/dataTableSheets.ts` and integrate preview and retrieval. Enforce shared budgets, owner generation and approved sheet. On insertion bind responsible member, allow same-sheet range edits and require owner approval or explicit takeover for changed sheets, including direct document writes.
- [ ] T034 [US3] Handle disconnect, suspension and removal in `server/commands/dataTableHandover.ts`. Stop account use immediately, fence late publication, pin authorized rows for 30 days from event, enforce read-time expiry and reuse cleanup. Return appropriate editor reconnect and reader age/ownership states.
- [ ] T035 [US3] Implement needsOwner/reassign/consent/useMyAccount/approveSheet in `server/routes/api/dataTables/ownership.ts` and register routes. Check actor, active replacement, consent and verified range read. Lock/revalidate occurrence and document, update content and existing Yjs state transactionally and return per-table outcomes.
- [ ] T036 [US3] Add Sheets source/range, reconnect, approval, consent and explicit takeover controls in `app/editor/components/DataTableDialog.tsx`, plus paginated Needs a new owner and bulk reassignment outcomes in `app/scenes/Settings/Data.tsx`.

## Phase 6 — US4 · Diagnose a broken table (P2)

Move the selected JSON array. An editor should distinguish a successful HTTP response with a mapping error from a timeout, correct the selector in preview and refresh successfully. Verify a guest cannot inspect or force refresh.

- [ ] T037 [P] [US4] Implement editor-only inspect in `server/routes/api/dataTables/inspect.ts` and mount it. Use the current occurrence and audience for latest attempt. Build a common sanitized inspector payload for preview and stored attempts in `server/utils/dataTableDiagnostics.ts`. Include method, URL/query, headers, status, elapsed time, first 64 KB body excerpt and parse outcome. Mask protected values before retention, withhold unsafe excerpts and derive placeholder cURL from the same representation.
- [ ] T038 [P] [US4] Build an accessible inspector and Copy as cURL action in `app/editor/components/DataTableInspector.tsx` against the documented diagnostic contract. Distinguish transport, parse and mapping outcomes.
- [ ] T039 [US4] Connect inspector to preview and saved block controls in `app/editor/components/DataTableDialog.tsx` and `app/editor/components/LiveDataTable.tsx`. Allow path/selector correction and re-preview before saving, then show the new successful age after refresh.

## Phase 7 — Polish and cross-cutting validation

Exercise the integrated feature against the rollout and performance targets.

- [ ] T040 Emit retrieval/reuse events and bounded-cardinality source counters and duration distributions in `server/logging/Metrics.ts` and `server/commands/dataTableLoad.ts`. Record occurrence ID in structured logs, source type, status, bytes, rows, duration and reuse outcome. Exclude credentials, raw requests and rows.
- [ ] T041 Run `specs/001-live-data-tables/quickstart.md` with two server processes, controlled clocks and request counters. Cover revocation, stale leases, Redis loss, manual/inactive schedules, viewer isolation, limits, handover, imports, nested exports, both rollout boundaries and operator-off during work. Run focused Vitest suites, yarn tsc and yarn lint. Exercise licensed PDF where entitled and browser print in this checkout.
- [ ] T042 Use the measurements in `specs/001-live-data-tables/quickstart.md` to compare fresh vs ordinary median loads (≤50 ms delta), reuse (≥90%), source errors and fetch p95. Verify adoption and support metric denominators for SC-001/003/004 and establish baseline and post-GA reporting windows.

## Dependencies and parallel execution

Setup → foundation → US1. After US1, US2, US3 and US4 use the same working block and retrieval contract. Each can be validated without the other two. Integrate shared dialog, node-view and route registration edits sequentially. All four stories → cross-cutting validation.

| Work | Parallel example |
|---|---|
| Foundation | After T003, implement node registration (T004) alongside migration creation (T005). |
| US1 | After the RPC contract is implemented, build settings (T020) alongside the result store (T021). |
| US2 | Build the shared view transform (T025) alongside the saved-only export resolver (T026). |
| US3 | Implement grant storage (T030) alongside scoped consent storage (T031). |
| US4 | Implement the inspect RPC (T037) alongside the inspector component (T038), then connect them in T039. |

## Implementation strategy

Deliver phases 1–3 as the inventory MVP. Use the US1 checkpoint before enabling any cohort. Add the public-link publishing workflow next, then Sheets handover and editor diagnostics. Run each story’s independent exercise as soon as its paths are wired. Finish the integrated validation before rollout and use the specified reporting windows for outcomes that require production data.
