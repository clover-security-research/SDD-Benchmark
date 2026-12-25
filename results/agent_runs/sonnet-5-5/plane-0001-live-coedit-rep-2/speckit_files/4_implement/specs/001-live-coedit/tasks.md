---

description: "Task list for Live Co-edit (Real-time Collaborative Editing & Offline Sync)"
---

# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, live-server.md, export-template.schema.json), quickstart.md

**Tests**: Included. plan.md and quickstart.md call for vitest (`apps/live`, `packages/editor`) and pytest (`apps/api`) tests, and AGENTS.md requires unit tests for all features.

**Organization**: Tasks are grouped by user story (US1..US7, in spec priority order) so each story can be implemented and tested independently behind the single `FEATURE_COEDIT` flag.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US7); none for Setup, Foundational, Polish
- Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- `data-model.md` is the canonical source of field constraints; tasks cite `data-model.md` `Entity.field` instead of restating constraints

## Path Conventions

Web-app monorepo (see plan.md "Project Structure"): `apps/live/src`, `apps/api/plane`, `apps/web`, `packages/editor/src`, `packages/types/src`, `packages/i18n/src/locales`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Flag, configuration and shared types used by every story

- [X] T001 Add `FEATURE_COEDIT` and `COEDIT_*` settings (defaults per data-model.md "Settings") to `apps/api/plane/settings/common.py` and `apps/api/.env.example`
- [X] T002 [P] Add `FEATURE_COEDIT` and limit variables (MAX_UPDATE_BYTES, MAX_MSGS_PER_SEC, MAX_EDITORS, REVOCATION_INTERVAL_MS, MAX_OFFLINE_DAYS, SNAPSHOT_INTERVAL_S, PRESENCE_HISTORY_S, EXPORT_WS_CONCURRENCY) to the env schema in `apps/live/src/env.ts` and `apps/live/.env.example`
- [X] T003 [P] Add shared types (capability, embed ref/result, version kind/contributor, export template, presence state, stateless message unions, catch-up response) in `packages/types/src/page/coedit.ts` and export from `packages/types/src/page/index.ts`
- [X] T004 [P] Expose `is_coedit_enabled` from `GET /instances/` in `apps/api/plane/license/api/views/instance.py` and the instance type in `packages/types/src/instance/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared building blocks that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Extract the logic of `PageLiveAccessEndpoint` into `evaluate_page_capability(user, workspace_slug, page_id) -> edit|read|none` in `apps/api/plane/app/permissions/page.py` (single permission entry point, research D2); keep the existing 404-on-denial behaviour
- [X] T006 Refactor `apps/api/plane/app/views/page/live.py` to call `evaluate_page_capability`, keep the response shape from contracts/http-api.md, and 404 identically on any denial
- [X] T007 [P] Pytest contract tests for `live-access` and `evaluate_page_capability` (member/guest/private page/non-member/other workspace, FR-036) in `apps/api/plane/tests/contract/app/test_page_live_access.py`
- [X] T008 [P] Add structured audit helper (`{event,userId,pageId,workspaceId,outcome,at}`, no content) in `apps/api/plane/utils/coedit_audit.py` (FR-035)
- [X] T009 [P] Add live audit logger with the same event schema in `apps/live/src/lib/audit.ts` and unit test `apps/live/tests/lib/audit.test.ts` (asserts no content fields)
- [X] T010 [P] Add additive close codes (4401, 4403, 4408, 4409, 4413) in `apps/live/src/types/admin-commands.ts` and stateless message zod schemas (client→server validated, unknown dropped) in `apps/live/src/lib/stateless.ts`
- [X] T011 Add flag gate to `apps/live/src/extensions/index.ts` so new extensions register only when `FEATURE_COEDIT` is on; flag off keeps current behaviour (FR-034)
- [X] T012 [P] Add DRF/URL helper `coedit_enabled` guard (404 when flag off) in `apps/api/plane/app/permissions/coedit.py` for all new endpoints

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Multiple people edit the same page live (Priority: P1) 🎯 MVP

**Goal**: Concurrent editing converges for all participants; read-only users cannot write; access changes take effect ≤60 s; abusive input is bounded.

**Independent Test**: Two editors and one read-only viewer on one page; concurrent typing converges; viewer's edits are rejected server-side; removing an editor closes their socket within 60 s (quickstart scenarios 1–2).

### Tests for User Story 1

- [X] T013 [P] [US1] Integration test (`@hocuspocus/provider`): two-editor convergence incl. same-paragraph edits (FR-001) in `apps/live/tests/integration/coedit-convergence.test.ts`
- [X] T014 [P] [US1] Integration test: read-only connection's updates are discarded server-side and `read-only` stateless message sent (FR-003) in `apps/live/tests/integration/coedit-readonly.test.ts`
- [X] T015 [P] [US1] Integration test: single-page scope and client-supplied author/permission fields ignored (FR-004, FR-005) in `apps/live/tests/integration/coedit-scope-authorship.test.ts`
- [X] T016 [P] [US1] Unit tests for size/rate/editor-cap limits and offending-connection-only close in `apps/live/tests/extensions/limits.test.ts`
- [X] T017 [P] [US1] Integration test: periodic recheck and pushed revoke close with 4403 within window, read-only flip on role downgrade, reconnect denied (FR-006, FR-007) in `apps/live/tests/integration/coedit-revocation.test.ts`
- [X] T018 [P] [US1] Pytest tests that role change / member removal / page private / lock / archive / delete publish a revoke event in `apps/api/plane/tests/contract/app/test_page_revocation.py`

### Implementation for User Story 1

- [X] T019 [P] [US1] Implement per-connection limits (max message bytes, token bucket, `COEDIT_MAX_PAGE_BYTES` cap on store) in `apps/live/src/lib/limits.ts` (FR-008)
- [X] T020 [US1] Implement `beforeHandleMessage`/`onConnect` guards using `limits.ts` (close 4413/4408/4409, `update-rejected` stateless) in `apps/live/src/extensions/limits.ts`; set WebSocket `maxPayload` in `apps/live/src/hocuspocus.ts`
- [X] T021 [US1] Extend `apps/live/src/lib/auth.ts`: flag gate, editor-cap check (excess → read-only, 4409 on refusal), store verified `userId`/cookie/display data in connection context, ignore client-supplied author claims; audit `access_denied`
- [X] T022 [US1] Implement `permission-recheck` extension (jittered re-call of `live-access?action=view` every `REVOCATION_INTERVAL_MS`, close 4403 on 404, flip `readOnly`, audit `revocation_disconnect`) in `apps/live/src/extensions/permission-recheck.ts`
- [X] T023 [US1] Reject inbound document updates from read-only/revoked connections server-side and send `read-only` stateless message in `apps/live/src/extensions/limits.ts` (depends on T020)
- [X] T024 [US1] Record contributors from verified `context.userId` in `onChange` into a per-document set in `apps/live/src/extensions/contributors.ts` (FR-004; persisted by US5)
- [X] T025 [P] [US1] Add internal revoke endpoint `POST /live/internal/pages/{id}/revoke` (secret-key middleware, closes matching connections on all nodes via Redis admin channel) in `apps/live/src/controllers/internal-page.controller.ts` and register in `apps/live/src/controllers/index.ts`
- [X] T026 [US1] Revoke publishing: Celery task in `apps/api/plane/bgtasks/revocation_task.py` plus signals on project member role/active change and page access/lock/archive/delete in `apps/api/plane/db/signals/` (register in `apps/api/plane/db/apps.py`); calls T025 endpoint
- [X] T027 [P] [US1] Editor read-only notice and handling of `read-only`/`update-rejected`/4403 close (keep local copy, notify) in `packages/editor/src/core/hooks/use-yjs-setup.ts`
- [X] T028 [P] [US1] Add US1 strings (read-only notice, access revoked, too many editors, rate limited, too large) to `packages/i18n/src/locales/en/` and all other locales via the `translate` skill (FR-037)

**Checkpoint**: US1 fully functional and independently testable (MVP)

---

## Phase 4: User Story 2 - See who is here (Priority: P2)

**Goal**: Sanitized presence with cursors/names; guests get anonymous counts only; stale presence disappears ≤30 s.

**Independent Test**: Three accounts see each other's cursors and names; WebSocket frames contain no `email`/`id`; guest receives only `presence-count`; closing a tab removes cursor ≤30 s (quickstart scenario 3).

### Tests for User Story 2

- [X] T029 [P] [US2] Unit tests for awareness sanitizer (strip id/email, overwrite name/avatar from context, length/type checks, malformed dropped) in `apps/live/tests/lib/awareness-sanitizer.test.ts`
- [X] T030 [P] [US2] Integration test: late joiner gets current set; guest receives only `presence-count`; disconnect clears awareness ≤30 s; multi-tab user in `apps/live/tests/integration/coedit-presence.test.ts`

### Implementation for User Story 2

- [X] T031 [P] [US2] Implement decode/validate/re-encode awareness sanitizer (schema from contracts/live-server.md) in `apps/live/src/lib/awareness-sanitizer.ts` (FR-012)
- [X] T032 [US2] Implement `presence` extension: sanitize inbound awareness, do not forward to guests and send `presence-count` instead, 30 s outdated timeout, Redis presence list limited to sanitized fields with TTL `PRESENCE_HISTORY_S` (FR-013, FR-014) in `apps/live/src/extensions/presence.ts`; register in `apps/live/src/extensions/index.ts`
- [X] T033 [P] [US2] Render remote cursors/selections with name labels and guest presence-count indicator in `packages/editor/src/core/extensions/collaboration-cursor/` and `apps/web/core/components/pages/editor/`
- [X] T034 [P] [US2] Add presence strings to all locales in `packages/i18n/src/locales/*/` via the `translate` skill

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Edit offline and merge cleanly on reconnect (Priority: P2)

**Goal**: Offline edits merge idempotently; replay is authorized with current permission; stale queues require review; rejected changes are kept locally.

**Independent Test**: Offline edit + concurrent colleague edit merges without loss; replay twice has no duplicates; revoked user's replay is rejected and kept locally; `offlineSince` >30 d shows review dialog (quickstart scenario 4).

### Tests for User Story 3

- [X] T035 [P] [US3] Integration test: offline update replay merges with concurrent edits and replaying twice is a no-op (FR-009, FR-011) in `apps/live/tests/integration/coedit-offline-replay.test.ts`
- [X] T036 [P] [US3] Integration test: replay by a revoked/read-only user is rejected with `update-rejected` and audited `offline_replay_rejected` (FR-010) in `apps/live/tests/integration/coedit-offline-auth.test.ts`
- [X] T037 [P] [US3] Unit test: `offlineSince` older than `MAX_OFFLINE_DAYS` yields write-blocked connection + `offline-review-required`; `offlineReviewed=1` lifts the gate in `apps/live/tests/lib/offline-age.test.ts`
- [X] T038 [P] [US3] Editor unit tests for offline metadata `{offlineSince,lastSyncedSeq}` handling in `packages/editor/src/core/hooks/use-yjs-setup.test.ts`

### Implementation for User Story 3

- [X] T039 [US3] Parse `offlineSince`/`offlineReviewed` handshake params, apply max-offline-age gate and send `offline-review-required` in `apps/live/src/lib/auth.ts`
- [X] T040 [US3] Audit `offline_replay_rejected` when updates from a permission-denied connection are dropped in `apps/live/src/extensions/limits.ts` (depends on T023)
- [X] T041 [US3] Track `offlineSince`/`lastSyncedSeq` in IndexedDB metadata, send handshake params, keep local doc on rejection in `packages/editor/src/core/hooks/use-yjs-setup.ts`
- [X] T042 [P] [US3] Offline review/merge dialog (diff local vs server, confirm → reconnect with `offlineReviewed=1`) in `apps/web/core/components/pages/offline-review-modal.tsx`
- [X] T043 [P] [US3] "Changes not applied, kept locally" banner with copy/export of the local content in `apps/web/core/components/pages/rejected-changes-banner.tsx`
- [X] T044 [P] [US3] Add offline strings to all locales in `packages/i18n/src/locales/*/` via the `translate` skill

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Embed live content (Priority: P3)

**Goal**: Embeds stored as references and resolved per viewer with depth/cycle/size/time limits; no leakage of unreadable sources.

**Independent Test**: Embed B in A, edit B → A updates ≤5 s; user without access to B sees a generic placeholder and no B title in DOM; A→B→A and 5-deep chains yield placeholders (quickstart scenario 5).

### Tests for User Story 4

- [X] T045 [P] [US4] Pytest contract tests for `POST /workspaces/{slug}/pages/embeds/resolve/` (ok, no_access==missing indistinguishable, depth, cycle, size, time, ≤50 refs, container 404, work-item allow-list, cross-workspace, flag off 404) in `apps/api/plane/tests/contract/app/test_page_embed_resolve.py`
- [X] T046 [P] [US4] Editor unit tests for `pageEmbed`/`workItemEmbed` nodes storing references only in `packages/editor/src/core/extensions/embeds/embeds.test.ts`

### Implementation for User Story 4

- [X] T047 [US4] Implement resolver service (visited-set cycle detection incl. container, depth `COEDIT_EMBED_MAX_DEPTH`, 256 KiB total, 2 s budget, per-ref `evaluate_page_capability`, allow-listed work-item fields) in `apps/api/plane/app/views/page/embed_resolver.py`
- [X] T048 [US4] Implement resolve endpoint with request validation and audit in `apps/api/plane/app/views/page/embed.py`; route in `apps/api/plane/app/urls/page.py`
- [X] T049 [P] [US4] Add `pageEmbed {pageId, blockId?}` and `workItemEmbed {workItemId}` Tiptap nodes (reference-only attributes; HTML/JSON serialization emits no resolved content, FR-018) in `packages/editor/src/core/extensions/embeds/`
- [X] T050 [US4] Embed node view: call resolver, 5 s ETag poll, refresh on `embed-source-changed`, generic placeholders for `no_access|limit|missing` in `packages/editor/src/core/extensions/embeds/embed-node-view.tsx` and `apps/web/core/services/page/page-embed.service.ts`
- [X] T051 [P] [US4] Emit `embed-source-changed` stateless hint when a source page doc changes in `apps/live/src/extensions/embed-hints.ts`; register in `apps/live/src/extensions/index.ts`
- [X] T052 [P] [US4] Embed insertion UI (page/work-item picker via slash command) in `apps/web/core/components/pages/editor/embed-picker.tsx`
- [X] T053 [P] [US4] Add embed strings to all locales in `packages/i18n/src/locales/*/` via the `translate` skill

**Checkpoint**: US4 independently functional

---

## Phase 7: User Story 5 - Version history and restore (Priority: P3)

**Goal**: Periodic/idle versions with contributors; restore executed inside the live document, converges all clients, preserves pre-restore state, audited.

**Independent Test**: Make edits, snapshot, bad edit, restore → all clients show restored content ≤5 s; history lists `pre_restore` and `restore` entries with actor; non-editor restore refused (quickstart scenario 6).

### Tests for User Story 5

- [X] T054 [P] [US5] Pytest contract tests for versions list (contributors, retention for admins), preview, restore (202/403/404/409/503) in `apps/api/plane/tests/contract/app/test_page_version_restore.py`
- [X] T055 [P] [US5] Pytest unit tests for retention (prune only beyond 90 d **and** newest 100) and skipped 600 s merge for flag-on pages in `apps/api/plane/tests/unit/bg_tasks/test_page_version_task.py`
- [X] T056 [P] [US5] Integration test: restore converges all clients, saves `pre_restore` then `restore` versions, concurrent restores serialized (409), restore ≤5 s in `apps/live/tests/integration/coedit-restore.test.ts`
- [X] T057 [P] [US5] Unit tests for periodic/idle snapshot scheduling in `apps/live/tests/extensions/versioning.test.ts`

### Implementation for User Story 5

- [X] T058 [US5] Extend `PageVersion` in `apps/api/plane/db/models/page.py` with `PageVersion.kind`, `PageVersion.restored_from`, `PageVersion.seq` and `PageVersion.contributors` (through model `PageVersionContributor`) per `data-model.md`; restore actor derives from `owned_by` (`data-model.md` `PageVersion.restored_by`)
- [X] T059 [US5] Generate migration with `uv run python manage.py makemigrations db -n page_version_kind_contributors` (updates `apps/api/migrations_lockfile.txt`; do not hand-edit) in `apps/api/plane/db/migrations/`
- [X] T060 [US5] Extend `apps/api/plane/bgtasks/page_version_task.py`: accept `kind` and contributors, skip 600 s merge for flag-on pages, add Celery beat pruning task for retention (FR-022)
- [X] T061 [US5] Extend `apps/api/plane/app/views/page/version.py`: list fields (`kind`, contributors, `restored_from`), `retention` for admins, service-secret `POST .../versions/` for live snapshots, and `POST .../versions/{id}/restore/` (edit permission, audit, calls live internal restore); routes in `apps/api/plane/app/urls/page.py`
- [X] T062 [US5] Implement `versioning` extension (snapshot every `SNAPSHOT_INTERVAL_S` while changed and on idle/unload, contributors from T024) in `apps/live/src/extensions/versioning.ts`; register in `apps/live/src/extensions/index.ts`
- [X] T063 [US5] Implement restore as new Yjs transaction on the live doc with per-page Redis lock, `pre_restore` then `restore` versions, `restored` stateless broadcast in `apps/live/src/services/page/restore.service.ts` and `POST /live/internal/pages/{id}/restore` in `apps/live/src/controllers/internal-page.controller.ts`
- [X] T064 [P] [US5] History panel with version list, contributors, read-only preview in `apps/web/core/components/pages/version/` and MobX store in `apps/web/store/pages/page-version.store.ts`
- [X] T065 [P] [US5] Restore confirmation dialog and `restored` toast handling in `apps/web/core/components/pages/version/restore-modal.tsx`
- [X] T066 [P] [US5] Add version/restore strings to all locales in `packages/i18n/src/locales/*/` via the `translate` skill

**Checkpoint**: US5 independently functional

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P3)

**Goal**: SSRF-safe, resource-bounded PDF export with permitted embeds and validated declarative templates.

**Independent Test**: Export a page with image, table and embed with and without an approved template; internal-address images become placeholders; malformed template rejected on save (quickstart scenario 7).

### Tests for User Story 6

- [X] T067 [P] [US6] Unit tests for safe-fetch (loopback, private, link-local, CGNAT, ULA, metadata, IPv4-mapped IPv6, redirect re-validation, size/time/MIME limits, DNS pinning) in `apps/live/tests/lib/safe-fetch.test.ts`
- [X] T068 [P] [US6] Unit tests for template validation (schema, nesting, field allow-list, size) shared between save and render in `apps/live/tests/lib/pdf/template-validate.test.ts`
- [X] T069 [P] [US6] Pytest contract tests for export-template CRUD (admin-only writes, members see approved only, 400 `{errors:[{path,message}]}`, plan gate, audit, cross-workspace) in `apps/api/plane/tests/contract/app/test_export_template.py`
- [X] T070 [P] [US6] Integration test for `POST /live/pdf-export` (templateId, embed placeholders, concurrency 429, timeout 504, failed image placeholder) in `apps/live/tests/integration/pdf-export-coedit.test.ts`

### Implementation for User Story 6

- [X] T071 [P] [US6] Implement DNS-pinned public-only fetch with manual redirects (max 3), size/time caps, MIME allow-list and sharp verification in `apps/live/src/lib/net/safe-fetch.ts` (FR-024)
- [X] T072 [US6] Pre-fetch images via safe-fetch and render as data URIs with placeholder fallback in `apps/live/src/lib/pdf/` image node and `apps/live/src/services/pdf-export/`
- [X] T073 [P] [US6] Add `ExportTemplate` model with `ExportTemplate.name`, `ExportTemplate.definition`, `ExportTemplate.is_approved` per `data-model.md` in `apps/api/plane/db/models/export_template.py` and export from `apps/api/plane/db/models/__init__.py`
- [X] T074 [US6] Generate migration with `uv run python manage.py makemigrations db -n export_template` (updates `apps/api/migrations_lockfile.txt`; do not hand-edit) in `apps/api/plane/db/migrations/`
- [X] T075 [US6] Implement JSON-schema validation of `ExportTemplate.definition` against `contracts/export-template.schema.json` (save-time) in `apps/api/plane/utils/export_template_validation.py`
- [X] T076 [US6] Implement admin-only template CRUD in `apps/api/plane/app/views/workspace/export_template.py` with serializer, plan gate, audit `template_change`; routes in `apps/api/plane/app/urls/workspace.py`
- [X] T077 [P] [US6] Implement live-side template validator and declarative renderer (cover/header/footer blocks, fields title/date/author/page_number, block-count cap) in `apps/live/src/lib/pdf/template-renderer.ts`
- [X] T078 [US6] Extend `apps/live/src/controllers/pdf-export.controller.ts` and `apps/live/src/services/pdf-export/`: `templateId` (approved only), embed resolution via resolver with exporter's cookie, render timeout/output/page-count caps, per-workspace Redis semaphore (`export:ws:<id>`), audit `export`; keep entry point reusable by published-page download/archive (FR-028)
- [X] T079 [P] [US6] Export template picker in the export dialog in `apps/web/core/components/pages/` and admin template management UI in `apps/web/core/components/workspace/export-templates/`
- [X] T080 [P] [US6] Add export/template strings to all locales in `packages/i18n/src/locales/*/` via the `translate` skill

**Checkpoint**: US6 independently functional

---

## Phase 9: User Story 7 - Catch up without a live connection (Priority: P4)

**Goal**: Ordered, paged, permission-checked update log for mobile clients, consistent with live.

**Independent Test**: Request `updates?since=<seq>` as authorized user → only newer updates in order; applying them reaches current state; unauthorized/unknown page → identical 404 (quickstart scenario 8).

### Tests for User Story 7

- [X] T081 [P] [US7] Pytest contract tests for `GET /workspaces/{slug}/pages/{page_id}/updates/` (ordering, paging `next`/`head`, `snapshot_required`, limit ≤200, identical 404, throttle `page_catchup`) in `apps/api/plane/tests/contract/app/test_page_catchup.py`
- [X] T082 [P] [US7] Integration test: update-log appends accepted updates only with server-set author, `seq` message, no gaps/duplicates when switching live↔catch-up (FR-031) in `apps/live/tests/integration/coedit-update-log.test.ts`

### Implementation for User Story 7

- [X] T083 [US7] Add `PageUpdate` model (`PageUpdate.page`, `PageUpdate.workspace`, `PageUpdate.seq`, `PageUpdate.update`, `PageUpdate.author`) per `data-model.md` in `apps/api/plane/db/models/page.py`; export in `apps/api/plane/db/models/__init__.py`
- [X] T084 [US7] Generate migration with `uv run python manage.py makemigrations db -n page_update` (updates `apps/api/migrations_lockfile.txt`; do not hand-edit) in `apps/api/plane/db/migrations/`
- [X] T085 [US7] Add service-secret batch-append endpoint for page updates (seq assigned in a single writer path, author server-set) in `apps/api/plane/app/views/page/catchup.py`; route in `apps/api/plane/app/urls/page.py`
- [X] T086 [US7] Implement `update-log` extension (post-authorization append in ≤1 s batches, ack before persistence, `seq` stateless message) in `apps/live/src/extensions/update-log.ts` and API client in `apps/live/src/services/page/update-log.service.ts`; register in `apps/live/src/extensions/index.ts`
- [X] T087 [US7] Implement `GET .../pages/{page_id}/updates/` (read capability via `evaluate_page_capability`, `since`/`limit`/`next`/`head`, snapshot fallback for compacted or >500-update gaps, identical 404, throttle scope `page_catchup` default 60/min/user) in `apps/api/plane/app/views/page/catchup.py`; add throttle class in `apps/api/plane/app/throttles/`
- [X] T088 [US7] Compaction Celery task folding updates beyond the horizon into the newest snapshot (sets `PageVersion.seq`, per `data-model.md`) in `apps/api/plane/bgtasks/page_update_compaction_task.py`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T089 [P] Flag-off regression run: existing live and API suites pass unchanged with `FEATURE_COEDIT=0` (SC-010); fix any regressions in `apps/live/` and `apps/api/`
- [X] T090 [P] Durability: lower store debounce for flag-on (2 s / 10 s max), flush on unload/SIGTERM, restart/eviction reopen test (FR-032, FR-033) in `apps/live/src/extensions/database.ts` and `apps/live/tests/integration/coedit-durability.test.ts`
- [X] T091 [P] Security review pass: assert no page content in logs, workspace scoping (FR-036), no embed content in versions/snapshots (FR-018) via tests in `apps/live/tests/integration/coedit-security.test.ts` and `apps/api/plane/tests/contract/app/test_coedit_security.py`
- [X] T092 [P] Verify COPYRIGHT headers on all new `.py/.ts/.tsx` files and run `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, `cd apps/api && uv run ruff check .`
- [X] T093 Run all quickstart.md manual scenarios 1–8 with `FEATURE_COEDIT=1` and record results against SC-001..SC-010

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (P1)** → **US2, US3** (both extend US1's connection/auth plumbing: T021, T023) → **US4, US5, US6, US7**
- **Polish**: after desired stories complete

### User Story Dependencies

- **US1**: only Foundational
- **US2**: Foundational + T021 (connection context); otherwise independent
- **US3**: depends on US1 limits/auth (T021, T023) for replay authorization
- **US4**: Foundational (T005); live hint (T051) optional, independent of US1–US3
- **US5**: US1 contributors (T024); migration T059 before T060–T063
- **US6**: Foundational; embed placeholders in PDF use US4 resolver (T047/T048) — export degrades to placeholders until US4 lands
- **US7**: Foundational; migration T084 before T085–T088; `PageVersion.seq` (T058) needed by T088
- Migrations T059, T074, T084 touch the same app: create sequentially (US5 → US6 → US7) to keep `migrations_lockfile.txt` consistent

### Within Each Story

Tests first (must fail), then models/migrations, services, endpoints/extensions, UI, i18n.

### Parallel Opportunities

- Setup T002–T004 together; Foundational T007–T010, T012 together
- All test tasks within a story are [P]
- After US1, US2/US3/US4 can proceed in parallel; US5, US6, US7 can proceed in parallel except for the sequential migrations noted above
- UI and i18n tasks within a story are [P] with backend work

## Parallel Example: User Story 1

```bash
Task: "Integration test convergence in apps/live/tests/integration/coedit-convergence.test.ts"
Task: "Integration test read-only in apps/live/tests/integration/coedit-readonly.test.ts"
Task: "Unit tests limits in apps/live/tests/extensions/limits.test.ts"
Task: "Implement limits in apps/live/src/lib/limits.ts"
Task: "Internal revoke endpoint in apps/live/src/controllers/internal-page.controller.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational → Phase 3 US1
2. **STOP and VALIDATE** with quickstart scenarios 1–2 and the flag-off regression (T089)
3. Demo behind `FEATURE_COEDIT`

### Incremental Delivery (spec phase order)

US1 (core+access) → US2 (presence) → US3 (offline) → US4 (embeds) → US5 (versions) → US6 (export) → US7 (catch-up); validate each independently and keep the flag-off path unchanged throughout.

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Constrained fields are cited from `data-model.md` (T058, T073, T083); do not duplicate their constraints in code comments or tasks
- Commit after each task or logical group; never log page content
