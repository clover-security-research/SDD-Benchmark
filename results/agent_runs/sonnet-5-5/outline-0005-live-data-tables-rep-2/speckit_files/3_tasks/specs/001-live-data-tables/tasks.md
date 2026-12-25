---

description: "Task list for Live Data Tables"
---

# Tasks: Live Data Tables

**Input**: Design documents from `/specs/001-live-data-tables/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, contracts/document-node.md

**Tests**: The spec does not request TDD. Collocated Vitest tests (plan.md "Testing", AGENTS.md) are included for the security-critical and business-logic modules only, written alongside implementation. No new test directories.

**Organization**: Tasks are grouped by user story. Stories US1 and US2 are both P1; US2 builds on the read path delivered in US1's foundation but is independently testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` + `Entity.field` instead of repeating them.

## Path Conventions

Outline monorepo: `shared/`, `server/`, `app/`, `plugins/` at repository root (see plan.md Project Structure).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, flags and dependencies

- [ ] T001 [P] Add enums and interfaces (`DataTableSourceType`, `DataTableRefreshInterval`, `DataTableConfig`, column type, state union) in `shared/types/dataTables.ts`, matching `contracts/document-node.md` and `data-model.md` (Data Table block configuration: `refreshInterval`)
- [ ] T002 [P] Add `TeamPreference.ReachInternalServices` (boolean) to `shared/types/team.ts` per `data-model.md` `TeamPreference.ReachInternalServices`, and add it to the `teams.update` preferences schema in `server/routes/api/teams/schema.ts`
- [ ] T003 [P] Add `DATA_TABLES_ENABLED` (default true) to `server/env.ts` and expose it in the public client environment (`server/presenters/env.ts`) per research.md R11
- [ ] T004 [P] Implement shared pure helpers in `shared/utils/dataTables.ts`: path validation/joining (reject absolute URLs, `//`, `@`, `..` after decoding; FR-009) and refresh interval to seconds math; add `shared/utils/dataTables.test.ts` covering escape attempts
- [ ] T005 Check `package.json` for an existing CSV parser; if none, add a small streaming one with `yarn add` and update `yarn.lock` (research.md R9)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, node, fetcher, cache and policies that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Create migration for `data_connections` (indexes on `teamId`) via `yarn sequelize migration:create --name=create-data-connections` in `server/migrations/`, columns per `data-model.md` `DataConnection.id`, `DataConnection.teamId`, `DataConnection.createdById`, `DataConnection.name`, `DataConnection.baseUrl`, `DataConnection.authType`, `DataConnection.authName`, `DataConnection.secret`, `DataConnection.sendReaderIdentity`, `DataConnection.availability`, `DataConnection.collectionIds`, `DataConnection.deletedAt`
- [ ] T007 Create migration for `data_table_results` in `server/migrations/` with the unique `(teamId, cacheKey)`, `(connectionId)`, `(authorId)` and partial `(lastViewedAt)` indexes from `data-model.md`, columns per `data-model.md` `DataTableResult.cacheKey`, `DataTableResult.sourceType`, `DataTableResult.rows`, `DataTableResult.columns`, `DataTableResult.truncated`, `DataTableResult.status`, `DataTableResult.snapshot`, `DataTableResult.ttlSeconds`, `DataTableResult.retainUntil` and the remaining fields
- [ ] T008 [P] Implement `DataConnection` model in `server/models/DataConnection.ts` (paranoid, `@Encrypted` secret never serialized, URL normalization/validation of `data-model.md` `DataConnection.baseUrl`, length rule from `DataConnection.name`, enum values from `DataConnection.authType` and `DataConnection.availability`, array replaced not mutated for `DataConnection.collectionIds`); register in `server/models/index.ts`
- [ ] T009 [P] Implement `DataTableResult` model in `server/models/DataTableResult.ts` (row cap from `data-model.md` `DataTableResult.rows`, `DataTableResult.status` enum, last-good-rows retention); register in `server/models/index.ts`
- [ ] T010 [P] Add `IntegrationService.GoogleSheets` to `shared/types.ts` and any server enum usages so a per-user `IntegrationAuthentication` row can be stored (research.md R6)
- [ ] T011 [P] Implement `dataConnection` policy in `server/policies/dataConnection.ts` (read for non-guest members; update/delete/test admin only) and register in `server/policies/index.ts`
- [ ] T012 [P] Implement presenters `server/presenters/dataConnection.ts` (never includes `secret`; exposes `hasSecret` to admins only) and `server/presenters/dataTableResult.ts`; register in `server/presenters/index.ts`
- [ ] T013 [P] Implement `data_table` node in `shared/editor/nodes/DataTable.tsx` per `contracts/document-node.md` (atom block, attrs, `toDOM` using only `sanitizeUrl()`, Markdown comment + static table serialization/parsing); register in `shared/editor/nodes/index.ts` and extension set
- [ ] T014 [P] Implement `shared/editor/plugins/DataTableIdPlugin.ts` as a `RepairPlugin` assigning missing and deduplicating `tableId`; add test `shared/editor/plugins/DataTableIdPlugin.test.ts`
- [ ] T015 [P] Implement `server/utils/dataTables/cacheKey.ts` (SHA-256 key including team, source, normalized URL, accept, viewer for reader identity or spreadsheet/range/author for Sheets per research.md R3; target `data-model.md` `DataTableResult.cacheKey`) with `cacheKey.test.ts` proving isolation across workspaces and viewers
- [ ] T016 [P] Implement `server/utils/dataTables/parsers.ts` (JSON array pick by `jsonPath`, CSV with first-row headers, 5,000 row cut with `truncated` flag per `data-model.md` `DataTableResult.rows` and `DataTableResult.truncated`) with `parsers.test.ts`
- [ ] T017 [P] Implement `server/utils/dataTables/snapshot.ts` (mask credential headers, `Authorization`, API-key query params, `Set-Cookie`; 64 KB body cap per `data-model.md` `DataTableResult.snapshot`; cURL builder from masked snapshot) with `snapshot.test.ts` asserting no secret appears in any output
- [ ] T018 Implement `server/utils/dataTables/DataTableFetcher.ts`: build URL from base + validated path, credentials only on the connection host, manual redirects (5 hops) and pagination (next header, `next`/`links.next`; 20 pages), 15 s timeout, 10 MB streaming limit, SSRF options from `ReachInternalServices` with metadata and link-local deny list, cross-host hops refused for connection tables (FR-009, FR-010, FR-015–FR-019). Depends on T015–T017
- [ ] T019 Add `server/utils/dataTables/DataTableFetcher.test.ts` covering redirect credential stripping, cross-host refusal, private/metadata address refusal (including deny list winning when private access is on, research.md R1 open check), size/time/page/row limits; extend the vendored agent in `server/utils/fetch.ts` if the deny list does not win
- [ ] T020 Implement `server/utils/dataTables/resolveTable.ts` (re-validate config at fetch/preview time: connection scoped to the document's team, missing/deleted → "Source removed"; never trust ids from content; FR-024) with `resolveTable.test.ts` including cross-workspace connection id
- [ ] T021 Implement result service in `server/utils/dataTables/` (e.g. `results.ts`): get-or-create result by cache key, `MutexLock` single-flight fetch via `Redis.ephemeralClient`, shortest interval `data-model.md` `DataTableResult.ttlSeconds`, `lastViewedAt` update, keep last good rows on error, structured fetch log without secrets (FR-020, FR-021, FR-034)
- [ ] T022 Scaffold `server/routes/api/dataTables/` (`index.ts`, `schema.ts`) and `server/routes/api/dataConnections/` (`index.ts`, `schema.ts`) and mount both in the API router; apply `DATA_TABLES_ENABLED` guard
- [ ] T023 [P] Add MobX models/stores `app/models/DataConnection.ts`, `app/stores/DataConnectionsStore.ts`, `app/stores/DataTablesStore.ts` (use `CoalescedFetch`/`KeyedCoalescedFetch`; batch `dataTables.info` per document); register in `app/stores/RootStore.ts`

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Admin connects a source and an editor adds a live table (Priority: P1) 🎯 MVP

**Goal**: Admin manages connections; editors insert connection-backed tables that refresh on schedule or on demand.

**Independent Test**: Create a connection to a test API, insert a table, change source data, and see the update after the interval or "Refresh now".

### Tests for User Story 1

- [ ] T024 [P] [US1] API tests for connection CRUD, secret never returned, admin-only access, member list in `server/routes/api/dataConnections/dataConnections.test.ts`
- [ ] T025 [P] [US1] API tests for `dataTables.info`, `preview`, `refresh` (edit permission, rate limit 20/min, connection availability, cross-team 404) in `server/routes/api/dataTables/dataTables.test.ts`
- [ ] T026 [P] [US1] Task tests for cron selection (7-day activity rule, manual-only excluded, reader-identity results skipped) in `server/queues/tasks/RefreshDataTablesTask.test.ts`

### Implementation for User Story 1

- [ ] T027 [US1] Implement `dataConnections.list|info|create|update|delete|test` in `server/routes/api/dataConnections/dataConnections.ts`; blank secret on update keeps the existing one, collection list replaced on update, `test` uses the fetcher's SSRF rules (FR-001–FR-004)
- [ ] T028 [US1] Add audit events `dataConnections.create|update|delete` (without secrets) in `server/models/Event.ts` event types and emit them from the routes (FR-034)
- [ ] T029 [US1] Implement `dataTables.info` in `server/routes/api/dataTables/dataTables.ts` (batch ≤50 tableIds, state mapping, never waits when a result exists, background refresh trigger for signed-in readers, `lastViewedAt` update)
- [ ] T030 [US1] Implement `dataTables.preview` and `dataTables.refresh` with edit-permission check, shared `RateLimiter`, and connection availability check against the document's collection (FR-024, FR-025)
- [ ] T031 [US1] Enforce availability on insert/connection change in the document persistence path (diff table configs against the stored document in `documents.update` and collaboration persistence; fall back to neutralizing unauthorized new/changed connection attributes) per research.md R5; test in `server/commands/` or the persistence module's test file
- [ ] T032 [US1] Implement `RefreshDataTablesTask` (CronTask) in `server/queues/tasks/RefreshDataTablesTask.ts` and `RefreshDataTableTask` in `server/queues/tasks/RefreshDataTableTask.ts` (lock, non-fatal enqueueing, research.md R10)
- [ ] T033 [P] [US1] Build settings scene `app/scenes/Settings/DataSources.tsx` (list for members; create/edit/test/delete for admins; secret write-only; "Reach internal services" toggle placeholder wired in US7); register route and sidebar entry
- [ ] T034 [P] [US1] Build `app/components/DataTable/DataTableView.tsx` (NodeView: table render, loading/empty/error states, "Updated … ago", editor-only "Refresh now", polling on interval while visible) and a status component `app/components/DataTable/DataTableStatus.tsx`
- [ ] T035 [US1] Build insert dialog in `app/components/DataTable/InsertDataTableDialog.tsx` and connection picker `app/components/DataTable/ConnectionPicker.tsx` (only connections available for the collection, path with query string, 50-row preview, JSON array chooser, column pick/rename, refresh interval options from T001, truncation notice)
- [ ] T036 [US1] Add the "/data" block menu entry and hide it when `DATA_TABLES_ENABLED` is false in `shared/editor/menus/block.tsx` (or the matching menu file) and wire the dialog

**Checkpoint**: US1 independently functional (MVP)

---

## Phase 4: User Story 2 - Readers, shared-page visitors and exports (Priority: P1)

**Goal**: Everyone who can read sees tables without source access; shares and exports use cache only.

**Independent Test**: View as viewer, guest and anonymous visitor; export HTML, Markdown, PDF and JSON.

### Tests for User Story 2

- [ ] T037 [P] [US2] Tests for share access (only tables in documents included in the share, cache only, "not_loaded", custom-domain share) in `server/routes/api/dataTables/dataTables.share.test.ts`
- [ ] T038 [P] [US2] Tests for static table export (HTML, Markdown round trip with comment, JSON keeps config) in `server/models/helpers/DocumentHelper.test.ts`

### Implementation for User Story 2

- [ ] T039 [US2] Extend `dataTables.info` for `shareId`/anonymous: load shared document tree, extract table ids, serve cached results only, never write or read reader-identity keys (FR-022); in `server/routes/api/dataTables/dataTables.ts`
- [ ] T040 [US2] Implement `dataTables.download` (CSV of visible columns, existing document download permission; FR-013) in `server/routes/api/dataTables/dataTables.ts`
- [ ] T041 [US2] Render static tables for latest cached results in HTML, Markdown and PDF exports in `server/models/helpers/DocumentHelper.tsx` (and the PDF/HTML export path); keep configuration in JSON export; static fallback for plain text/email (FR-031)
- [ ] T042 [US2] Regenerate `tableId` on copy/duplicate/template/import in `server/models/helpers/DocumentHelper.tsx` and the duplicate/import commands in `server/commands/`; table config keeps no access grant (FR-007, FR-024)
- [ ] T043 [US2] Ensure document presenters and collaboration payloads carry only table config, no rows or secrets (FR-032) — verify in `server/presenters/document.ts` with a test
- [ ] T044 [US2] Client: client-side sort/filter (unsaved), "Data not loaded yet", read-only share view without refresh control, last-good-result display on error, column-change flags, "Download CSV" in `app/components/DataTable/DataTableView.tsx`
- [ ] T045 [US2] Disabled-feature placeholder behavior (last result shown, no fetches) in `app/components/DataTable/DataTableView.tsx` and `server/routes/api/dataTables/dataTables.ts`

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Inspector (Priority: P2)

**Goal**: Editors diagnose their own tables without seeing secrets.

**Independent Test**: Break a path as a non-admin editor and diagnose via the inspector; verify masking.

- [ ] T046 [P] [US3] Tests for `dataTables.inspect` (403 for non-editors, masked credentials, insert-preview config input, 64 KB body cap) in `server/routes/api/dataTables/dataTables.inspect.test.ts`
- [ ] T047 [US3] Implement `dataTables.inspect` in `server/routes/api/dataTables/dataTables.ts` returning masked request, status, timing, response headers, first 64 KB body, parse result and `curl` string (FR-029, FR-030)
- [ ] T048 [US3] Build `app/components/DataTable/InspectorDialog.tsx` with "Copy as cURL"; open from the table menu and from the insert dialog preview

---

## Phase 6: User Story 4 - Quick table from a public link (Priority: P2)

**Goal**: Zero-setup tables from public CSV/JSON links.

**Independent Test**: Insert from a public CSV link; verify an internal address is refused.

- [ ] T049 [P] [US4] Tests for link source and internal-address refusal in `server/utils/dataTables/DataTableFetcher.link.test.ts`
- [ ] T050 [US4] Support `sourceType=link` in `resolveTable.ts` and `DataTableFetcher.ts` (http/https only, same address rules, no credentials; FR-019)
- [ ] T051 [US4] Add "Link to a file" tab to `app/components/DataTable/InsertDataTableDialog.tsx` with a clear error for refused addresses

---

## Phase 7: User Story 5 - Google Sheets tables (Priority: P2)

**Goal**: Tables from a sheet range using the author's Google account.

**Independent Test**: Connect Google, add a Sheets table, read as a user with no sheet access, change range as another editor.

- [ ] T052 [P] [US5] Tests for sheets reads, author persistence on edit, access probe refusal, reconnect state in `server/utils/dataTables/sheets.test.ts`
- [ ] T053 [US5] Add incremental `spreadsheets.readonly` scope request, token refresh helper and "my access" probe in `plugins/google/server/` (research.md R6)
- [ ] T054 [US5] Implement `server/utils/dataTables/sheets.ts` (calls `sheets.googleapis.com` only with the author's refreshed token; `needs_reconnect` state; row cap) and hook into `resolveTable.ts` and the fetcher
- [ ] T055 [US5] Implement `dataTables.googleCheck` and enforce FR-026 on spreadsheet/range change in preview, refresh and the persistence diff (T031) in `server/routes/api/dataTables/dataTables.ts`
- [ ] T056 [US5] Build Sheets tab (link, range, "Connect Google", "Reconnect Google", "Use my Google account") in `app/components/DataTable/InsertDataTableDialog.tsx` and table menu; author unchanged when another editor edits

---

## Phase 8: User Story 6 - Reader identity (Priority: P3)

**Goal**: Per-viewer rows for connections with "Send reader identity".

**Independent Test**: Two members see their own rows; share visitors and exports see none.

- [ ] T057 [P] [US6] Tests for per-viewer isolation, no identity for anonymous/export/background in `server/utils/dataTables/results.test.ts`
- [ ] T058 [US6] Send email and user id only for the signed-in viewer in `DataTableFetcher.ts` (same host only); key includes viewer (`data-model.md` `DataTableResult.viewerId`); skip in cron, shares and exports (FR-006, R7)
- [ ] T059 [US6] Add the "Send reader identity" toggle (`data-model.md` `DataConnection.sendReaderIdentity`) with explanatory copy in `app/scenes/Settings/DataSources.tsx`

---

## Phase 9: User Story 7 - Governance, internal access and offboarding (Priority: P3)

**Goal**: Admin controls, "Source removed" handling and "Needs a new owner".

**Independent Test**: Delete a connection, suspend a Sheets author, toggle the preference.

- [ ] T060 [P] [US7] Tests for preference default (`!env.isCloudHosted`), admin-only change with audit event, and effect on fetcher in `server/models/Team.test.ts` and `server/routes/api/teams/teams.test.ts`
- [ ] T061 [P] [US7] Tests for offboarding processor and reassign in `server/queues/processors/DataTableOwnerProcessor.test.ts`
- [ ] T062 [US7] Implement effective `ReachInternalServices` getter in `server/models/Team.ts` and audit event emission on change in `server/routes/api/teams/teams.ts` (research.md R2, FR-018)
- [ ] T063 [US7] On connection delete set `retainUntil` to deletion plus 30 days on its results (`data-model.md` `DataTableResult.retainUntil`) and implement `CleanupDataTableResultsTask` in `server/queues/tasks/CleanupDataTableResultsTask.ts` (FR-005)
- [ ] T064 [US7] Implement `DataTableOwnerProcessor` in `server/queues/processors/DataTableOwnerProcessor.ts`: on `users.suspend`/`users.delete` remove the user's GoogleSheets authentication and mark tables as needing an owner (research.md R6, FR-028)
- [ ] T065 [US7] Implement `dataTables.needsOwner` and `dataTables.reassign` (target user's Google connection required, `dataTables.reassign` audit event; document bulk update in a transaction with request context) in `server/routes/api/dataTables/dataTables.ts`
- [ ] T066 [US7] Add "Reach internal services" toggle and "Needs a new owner" bulk reassign UI in `app/scenes/Settings/DataSources.tsx` and `app/components/DataTable/NeedsOwnerList.tsx`; render "Source removed" state in `DataTableView.tsx`

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T067 [P] Verify JSDoc on all exports and run `yarn lint`, `yarn format`, `yarn tsc` across changed files
- [ ] T068 [P] Security pass: confirm no secret in logs, presenters, events, snapshots, or Sentry extras; confirm 404 for cross-team connection ids (SC-008)
- [ ] T069 Performance check: `dataTables.info` served from Postgres without source access when a result exists (SC-002, SC-005, SC-006)
- [ ] T070 Run the scenarios in `specs/001-live-data-tables/quickstart.md` end to end

---

## Dependencies & Execution Order

- **Setup (Phase 1)** → **Foundational (Phase 2)** → user stories → **Polish**.
- **US1 (P1)**: starts after Phase 2; MVP.
- **US2 (P1)**: after Phase 2; shares `dataTables.info` and `DataTableView.tsx` with US1, so sequence T039–T045 after T029 and T034.
- **US3**: after Phase 2; UI piece depends on T035 for the insert-preview entry.
- **US4**: after Phase 2; extends T035 dialog.
- **US5**: after Phase 2 and T031 (diff enforcement); extends T035 dialog.
- **US6**: after US1 (T029–T030).
- **US7**: after US1; T064–T066 also depend on US5 (Google authentication).

Within each story: tests alongside implementation, models → services → endpoints → UI.

## Parallel Examples

- Setup: T001–T004 together.
- Foundational: T008–T017 together after migrations (T006, T007) and T001; T023 in parallel with server work.
- US1: T024–T026 tests together; T033 and T034 together.
- After Phase 2, US3, US4, US5 and US7 server work can proceed in parallel by different developers (they share `dataTables.ts` and the insert dialog, so coordinate merges).

## Implementation Strategy

1. Complete Phases 1–2.
2. Deliver US1 (MVP), validate with a test API.
3. Add US2 (read path for everyone), then US3 and US4, then US5, then US6 and US7.
4. Finish with Polish, keeping the feature behind `DATA_TABLES_ENABLED`.

## Notes

- Commit after each task or logical group; no new directories for tests; do not create new `.md` files other than Spec Kit documents.
