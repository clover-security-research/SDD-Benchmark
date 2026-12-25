---

description: "Task list for Live Co-edit (Real-time Collaborative Editing & Offline Sync)"
---

# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, contracts/realtime-protocol.md, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and quickstart.md lists the automated suites (multi-client convergence, read-only rejection, revocation ≤ 30 s, embed placeholder, restore, SSRF-blocked export, sync paging, flag-off 404). Tests precede implementation within each story.

**Organization**: Tasks are grouped by user story. Phases follow priority order (P1 → P2 → P3), so US3 (P1) precedes US2 (P2). Story IDs match spec.md numbering.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md
- Every new `.py`, `.ts`, `.tsx` file MUST carry the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- Field constraints are defined only in `data-model.md`; tasks cite `data-model.md` `Entity.field` instead of restating them
- HTTP/WebSocket shapes, status codes and close codes are defined only in `contracts/`; tasks cite the contract

## Path Conventions

Monorepo (plan.md): `apps/live/src/`, `apps/api/plane/`, `packages/editor/src/`, `apps/web/`, `apps/space/`, `packages/i18n/src/locales/`. Live tests mirror `src` under `apps/live/tests/`; API tests under `apps/api/plane/tests/{unit,contract}/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Flag plumbing and test scaffolding shared by all stories

- [X] T001 Add `FEATURE_COEDIT` (and the limit settings named in research.md D3/D4/D10: access TTL, revalidation interval, update size/rate, export concurrency/queue depth, `EXPORT_IMAGE_ALLOWED_HOSTS`, `OFFLINE_MAX_AGE_DAYS`) to `apps/api/plane/settings/common.py`, `apps/api/.env.example`, and `apps/live/src/env.ts`
- [X] T002 [P] Create `apps/api/plane/utils/feature_flags.py` with `is_coedit_enabled(workspace)` as the single reader (research.md D11) and a unit test in `apps/api/plane/tests/unit/utils/test_feature_flags.py`
- [X] T003 [P] Expose the flag to the web app through the instance/config endpoint in `apps/api/plane/license/api/views/instance.py` and the matching instance type in `packages/types/src/instance/`
- [X] T004 [P] Add multi-client test helpers (start Hocuspocus test server, create N `@hocuspocus/provider` clients, stub `live-access`) in `apps/live/tests/helpers/multi-client.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The single access seam, shared persistence, and the extension registration point every story relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Implement `get_page_capability(user, workspace_slug, page_id)` (research.md D2; edit / read-only / none, wrapping current role/owner/private/guest rules) in `apps/api/plane/app/permissions/page_capability.py`, with unit tests in `apps/api/plane/tests/unit/permissions/test_page_capability.py`
- [X] T006 Refactor `apps/api/plane/app/views/page/live.py` `live-access` to use `get_page_capability()`, return `ttl_seconds` per contracts/http-api.md "Access", return 404 on denial and when the flag is off; extend the existing contract tests in `apps/api/plane/tests/contract/app/test_page_live_access.py`
- [X] T007 Add models and fields in `apps/api/plane/db/models/page.py` per data-model.md: `PageVersion.kind`, `PageVersion.server_version`, `PageVersion.contributors`, `PageVersion.restored_from`, `PageUpdateLog` (`server_version`, `update`, `author`, `client_update_id`), `PageSyncState` (`head_version`, `compaction_floor`), `PageAuditEvent` (`action`, `metadata`), `PageExportTemplate` (`name`, `definition`, `is_default`), `PageExportJob` (`status`, `error_code`, `result_asset`); honour the unique constraints and indexes defined there; export them from `apps/api/plane/db/models/__init__.py`
- [X] T008 Generate the migration with `uv run python manage.py makemigrations db -n live_coedit` in `apps/api/plane/db/migrations/`, and commit the regenerated `apps/api/migrations_lockfile.txt` (never hand-edit it)
- [X] T009 [P] Add `PageAuditEvent` writer helper (insert-only, rate-limit-able, no content in `metadata`; cites data-model.md `PageAuditEvent.action`) in `apps/api/plane/utils/page_audit.py` with unit tests in `apps/api/plane/tests/unit/utils/test_page_audit.py`
- [X] T010 [P] Add a Redis publisher for the `plane:access_changed` channel (contracts/realtime-protocol.md "Internal") in `apps/api/plane/utils/access_events.py`
- [X] T011 [P] Create `apps/live/src/lib/access-cache.ts`: TTL cache of `live-access` results keyed by user+page, honouring `ttl_seconds`, with explicit invalidation; unit tests in `apps/live/tests/lib/access-cache.test.ts`
- [X] T012 [P] Create the internal service-to-service auth guard (`LIVE_SERVER_SECRET_KEY`) for `/live/internal/*` routes in `apps/live/src/lib/internal-auth.ts` with tests in `apps/live/tests/lib/internal-auth.test.ts`
- [X] T013 Wire flag-gated extension registration in `apps/live/src/extensions/index.ts` (new extensions registered only when `FEATURE_COEDIT` is on; flag off ⇒ current behaviour, FR-010) and add a flag-off regression test in `apps/live/tests/extensions/index.test.ts`
- [X] T014 Add structured `@plane/logger` event helpers (`coedit.access_denied`, `edit_rejected`, `revocation_applied`, `restore`, `template_changed`, `export_failed`; research.md D12) in `apps/live/src/lib/coedit-events.ts`

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Multiple people edit the same page live (Priority: P1) 🎯 MVP

**Goal**: Concurrent multi-writer editing converges; read-only users cannot write by any path; revoked users lose access ≤ 30 s.

**Independent Test**: Two editors + one viewer on one page type concurrently → identical content; viewer's crafted updates are rejected; downgrading/removing a user stops their edits ≤ 30 s (quickstart scenarios 1 and 2).

### Tests for User Story 1

- [X] T015 [P] [US1] Convergence test (2–3 providers, concurrent same-position and different-paragraph edits, cross-node via Redis) in `apps/live/tests/integration/convergence.test.ts`
- [X] T016 [P] [US1] Read-only rejection test (raw provider sending a sync update; dropped, not broadcast, `edit_rejected` stateless, audit logged) in `apps/live/tests/extensions/update-guard.test.ts`
- [X] T017 [P] [US1] Oversize/rate/identity-spoof tests (contracts/realtime-protocol.md "Messages"; 4005 after threshold) in `apps/live/tests/lib/rate-limit.test.ts`
- [X] T018 [P] [US1] Revocation tests (role downgrade ⇒ `readOnly` in place; removal ⇒ close 4004; both ≤ 30 s with fake timers; Redis `access_changed` triggers immediate re-check) in `apps/live/tests/extensions/access-revalidator.test.ts`
- [X] T019 [P] [US1] Django tests that member removal, role change, page permission change, lock, and deletion publish `access_changed` in `apps/api/plane/tests/unit/signals/test_access_changed_signals.py`

### Implementation for User Story 1

- [X] T020 [P] [US1] Implement per-connection token-bucket and size limiter in `apps/live/src/lib/rate-limit.ts` (thresholds from T001 settings; offending-client escalation to 4005)
- [X] T021 [US1] Update `apps/live/src/lib/auth.ts`: flag check, verify cookie user == token `id`, use `access-cache` (T011), set `connection.readOnly`, store connection context (`userId`, `workspaceSlug`, `pageId`, `projectId`, `readOnly`, `capabilityCheckedAt`), uniform `AUTH_PAGE_ACCESS_DENIED` failure
- [X] T022 [US1] Implement `apps/live/src/extensions/update-guard.ts` (`beforeHandleMessage`): drop sync updates from read-only connections, enforce size/rate via T020, take identity only from connection context, emit audit/log events (T014); register in `apps/live/src/extensions/index.ts`
- [X] T023 [US1] Implement `apps/live/src/extensions/access-revalidator.ts`: jittered 15 s per-document batched re-check de-duplicated per user+page, subscribe to `plane:access_changed`, on deny send `force_close` + close 4004, on downgrade set `readOnly` and send `capability_changed {readOnly}`; register in `apps/live/src/extensions/index.ts`
- [X] T024 [P] [US1] Add `post_save`/`post_delete` signal handlers that publish via T010 for member, role, page access/permission, lock, and delete changes in `apps/api/plane/db/signals/page_access.py` and register them in the app config
- [X] T025 [US1] Extend `apps/live/src/` `onStateless` handling to ignore client→server stateless events when `readOnly` and to send `edit_rejected` (already partly present; align with the contract)
- [X] T026 [P] [US1] Handle close codes 4004/4005 and `capability_changed`/`edit_rejected` stateless messages in `packages/editor/src/hooks/use-yjs-setup.ts` (stop reconnect, keep local copy, expose read-only state) with tests in `packages/editor/src/hooks/use-yjs-setup.test.ts`
- [X] T027 [P] [US1] Show "you are now read-only" notice and revoked notice in `apps/web/core/components/pages/editor/` and add the strings to every locale in `packages/i18n/src/locales/*/` (use the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`)
- [X] T028 [US1] Verify durability and rehydration (FR-009): test that a store/restart cycle reloads `Page.description_binary` exactly in `apps/live/tests/integration/persistence.test.ts`; fix the Database extension in `apps/live/src/extensions/` if it does not

**Checkpoint**: US1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 3 - Edit offline and resync (Priority: P1)

**Goal**: Offline edits persist on-device and merge on reconnect after an access re-check; stale edits need review; hostile queues are rejected.

**Independent Test**: Edit offline while another user edits online; reconnect; both changes present. Revoked user keeps local copy with "copy out" dialog (quickstart scenario 4).

### Tests for User Story 3

- [X] T029 [P] [US3] Idempotent replay and two-device simultaneous-resync merge test in `apps/live/tests/integration/offline-resync.test.ts`
- [X] T030 [P] [US3] Reconnect-after-revocation test (rejected, local doc preserved) and malformed/oversized/foreign-identity update rejection test in `apps/live/tests/integration/offline-rejection.test.ts`
- [X] T031 [P] [US3] Client hook tests for `lastSyncedAt`, 30-day review gate, and denied-copy-out state in `packages/editor/src/hooks/use-offline-gate.test.ts`

### Implementation for User Story 3

- [X] T032 [US3] Add per-resync volume cap (FR-020) to `apps/live/src/extensions/update-guard.ts` reusing the limiter from T020 (shared validation path with live edits)
- [X] T033 [US3] Persist `lastSyncedAt` and implement the review gate (hold queued updates, send only after explicit confirmation; threshold from the server-published `OFFLINE_MAX_AGE_DAYS`) in `packages/editor/src/hooks/use-yjs-setup.ts`; extract logic to `packages/editor/src/hooks/use-offline-gate.ts`
- [X] T034 [P] [US3] Publish `OFFLINE_MAX_AGE_DAYS` via the instance config in `apps/api/plane/license/api/views/instance.py` and `packages/types/src/instance/`
- [X] T035 [P] [US3] Build the offline review dialog and the access-lost "copy out" dialog in `apps/web/core/components/pages/editor/offline-review-modal.tsx` and `.../offline-copy-out-modal.tsx`
- [X] T036 [P] [US3] Add dialog strings to all locales in `packages/i18n/src/locales/*/` (`translate` skill; `sync:check`)
- [X] T037 [US3] Ensure reconnect re-runs `onAuthenticate` and surfaces the denied state to the hook (`packages/editor/src/hooks/use-yjs-setup.ts`, `apps/live/src/lib/auth.ts`), preserving the local IndexedDB doc

**Checkpoint**: US1 and US3 work independently

---

## Phase 5: User Story 2 - See who else is here (Priority: P2)

**Goal**: Cursors, names, avatars shown to other members; no email; server-built identity; stale presence cleared ≤ 30 s.

**Independent Test**: Two users see each other's name/avatar/cursor; a late third user sees both; awareness payloads contain no email (quickstart scenario 3).

### Tests for User Story 2

- [X] T038 [P] [US2] Awareness filter tests: whitelist `{cursor, selection}`, identity overwritten (spoof attempt), > 1 KiB dropped, no email field, late-joiner receives current set, stale removal ≤ 30 s, in `apps/live/tests/extensions/awareness-filter.test.ts`
- [X] T039 [P] [US2] Guest-isolation test (a guest/anonymous participant is never delivered member awareness; members get no guest identity) in `apps/live/tests/extensions/awareness-guest.test.ts`

### Implementation for User Story 2

- [X] T040 [US2] Implement `apps/live/src/extensions/awareness-filter.ts` rebuilding each state as `{user:{id,name,avatar,color}, cursor, selection}` from connection context (contracts/realtime-protocol.md "Awareness"), size cap, and removal on socket close; register in `apps/live/src/extensions/index.ts`
- [X] T041 [US2] Add guest isolation to `apps/live/src/extensions/awareness-filter.ts` (FR-014; guests receive no sockets per research.md D5, so the filter must also refuse any non-member awareness)
- [X] T042 [P] [US2] Ensure `live-access` / auth context supplies display name and avatar only (no email) in `apps/api/plane/app/views/page/live.py` and `apps/live/src/lib/auth.ts`
- [X] T043 [P] [US2] Update the presence UI to render only name/avatar/cursor/selection in `packages/editor/src/core/components/` collaboration-cursor and the page header avatars in `apps/web/core/components/pages/`
- [X] T044 [P] [US2] Client sets only `{cursor, selection}` on its awareness state in `packages/editor/src/hooks/use-yjs-setup.ts`

**Checkpoint**: US2 independently verifiable

---

## Phase 6: User Story 4 - Restore a previous version (Priority: P2)

**Goal**: Automatic snapshots every 5 min / idle, edit-only history, restore converging for all clients ≤ 5 s with audit and undo.

**Independent Test**: Edit, snapshot, bad edit, restore; clients converge; audit row and pre-restore version exist (quickstart scenario 6).

### Tests for User Story 4

- [X] T045 [P] [US4] Contract tests for versions list/detail/restore (edit-only; read-only ⇒ 404; locked/archived ⇒ 409; audit row written; flag off ⇒ 404) in `apps/api/plane/tests/contract/app/test_page_versions_restore.py`
- [X] T046 [P] [US4] Retention task unit tests (data-model.md `PageVersion.kind` rules: delete auto/idle older than 90 d except newest 50; keep pre_restore/restore_point) in `apps/api/plane/tests/unit/bgtasks/test_page_version_retention.py`
- [X] T047 [P] [US4] Live tests: restore applies a CRDT update that converges with concurrent edits, stores a pre-restore snapshot, broadcasts `restore_applied`, and requires the internal secret, in `apps/live/tests/controllers/restore.controller.test.ts`
- [X] T048 [P] [US4] Snapshot timer test (5-minute active interval and idle trigger) in `apps/live/tests/extensions/version-snapshots.test.ts`

### Implementation for User Story 4

- [X] T049 [US4] Implement `apps/live/src/extensions/version-snapshots.ts` (5 min of active editing + idle via `afterUnloadDocument`; sets `PageVersion.kind` values `auto`/`idle` and `PageVersion.contributors` per data-model.md); register in `apps/live/src/extensions/index.ts`
- [X] T050 [P] [US4] Extend snapshot ingest and add the retention Celery beat task in `apps/api/plane/bgtasks/page_version_task.py` and schedule it in `apps/api/plane/celery.py`
- [X] T051 [US4] Implement `apps/live/src/controllers/restore.controller.ts` for `POST /live/internal/restore` (contracts/realtime-protocol.md): pre-restore snapshot, delete-all + insert-from-target in one Yjs transaction, broadcast via Redis, persist; register the route
- [X] T052 [US4] Extend `apps/api/plane/app/views/page/version.py` with edit-capability-gated list/detail/restore per contracts/http-api.md "Versions" (calls the live internal endpoint, sets `PageVersion.restored_from` and `kind=pre_restore`, writes `PageAuditEvent` with `action=restore` via T009); add routes in `apps/api/plane/app/urls/page.py`
- [X] T053 [P] [US4] Version history list/preview/restore UI (visible to edit capability only) in `apps/web/core/components/pages/version/`
- [X] T054 [P] [US4] Handle `restore_applied` stateless message in `packages/editor/src/hooks/use-yjs-setup.ts` (toast; no reload)
- [X] T055 [P] [US4] Add restore/history strings to all locales in `packages/i18n/src/locales/*/` (`translate` skill; `sync:check`)

**Checkpoint**: US4 independently verifiable

---

## Phase 7: User Story 5 - Embed live content from another page or issue (Priority: P3)

**Goal**: Reference-only embeds resolved per viewer with depth/cycle/size limits and typed placeholders.

**Independent Test**: Embed B in A; edit B → A updates; view A as a user without access to B → placeholder only and A's stored content contains no B text (quickstart scenario 5).

### Tests for User Story 5

- [X] T056 [P] [US5] Contract tests for `POST pages/<page_id>/embeds/resolve/` (`ok`/`no_access`/`unavailable`/`cycle`/`depth`/`limit`; ≤ 20 embeds; 256 KiB total; issue access; unpublished source on published page; flag off ⇒ 404; `html` only when `ok`) in `apps/api/plane/tests/contract/app/test_page_embeds_resolve.py`
- [X] T057 [P] [US5] Unit tests for the resolver (depth 3, cycle set, size and count caps) in `apps/api/plane/tests/unit/utils/test_embed_resolver.py`
- [X] T058 [P] [US5] Editor extension tests: node serialises only `{type, id}`; placeholders render per status in `packages/editor/src/extensions/page-embed/page-embed.test.ts`

### Implementation for User Story 5

- [X] T059 [US5] Implement the resolver (viewer-evaluated via `get_page_capability()` / issue access, cycle detection, limits, guest/published rule FR-026) in `apps/api/plane/utils/embed_resolver.py`
- [X] T060 [US5] Implement the resolve endpoint in `apps/api/plane/app/views/page/embed.py` and route in `apps/api/plane/app/urls/page.py`
- [X] T061 [P] [US5] Create the `pageEmbed` TipTap node (reference-only, modelled on `work-item-embed`) with views and placeholders in `packages/editor/src/extensions/page-embed/` and register it in the editor extension list
- [X] T062 [P] [US5] Add the insert-embed slash/menu command and the per-viewer fetch hook in `packages/editor/src/extensions/page-embed/` and `apps/web/core/components/pages/editor/`
- [X] T063 [P] [US5] Ensure version detail and snapshot serialisation keep embeds as reference nodes only in `apps/api/plane/app/views/page/version.py` and `apps/live/src/extensions/version-snapshots.ts` (FR-023)
- [X] T064 [P] [US5] Add embed placeholder/insert strings to all locales in `packages/i18n/src/locales/*/` (`translate` skill; `sync:check`)

**Checkpoint**: US5 independently verifiable

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P3)

**Goal**: Authorised, SSRF-safe, bounded PDF export with admin-managed declarative templates, usable by Portal and Vault.

**Independent Test**: Export a page with an image to `http://169.254.169.254/` and an embed; PDF completes with placeholder, no request made, embeds per exporting user (quickstart scenario 7).

### Tests for User Story 6

- [X] T065 [P] [US6] SSRF fetcher tests (private/link-local/metadata IPs, DNS pinning, redirect off-allowlist, magic-byte check, byte/pixel/count/time caps) in `apps/live/tests/services/pdf-export/safe-image-fetcher.test.ts`
- [X] T066 [P] [US6] Template schema tests (unknown keys, URLs, expressions rejected; placeholders limited to `{{title}} {{date}} {{author}}`; size cap per data-model.md `PageExportTemplate.definition`) in `apps/live/tests/lib/pdf/template/schema.test.ts` and `apps/api/plane/tests/unit/utils/test_export_template_schema.py`
- [X] T067 [P] [US6] Contract tests for export create/status/download and template CRUD (read capability; requester-only status; 429 + `Retry-After` when queue full; admin + enterprise-only templates; `400 {errors:[{path,message}]}`; template-change audit; uniqueness per data-model.md `PageExportTemplate.name`) in `apps/api/plane/tests/contract/app/test_page_export.py`
- [X] T068 [P] [US6] Queue/worker tests (bounded concurrency and depth, job timeout, failure yields `failed` with `error_code`, event loop not blocked) in `apps/live/tests/services/pdf-export/export-queue.test.ts`

### Implementation for User Story 6

- [X] T069 [P] [US6] Implement the SSRF-safe fetcher in `apps/live/src/services/pdf-export/safe-image-fetcher.ts` (port `plane.utils.ip_address.is_blocked_ip` logic; allowlist = workspace storage host + `EXPORT_IMAGE_ALLOWED_HOSTS`; `sharp` validation; limits from research.md D10) and replace the bare `fetch()` in `apps/live/src/services/pdf-export/pdf-export.service.ts`; failures yield a placeholder image
- [X] T070 [P] [US6] Implement the `zod` template schema, renderer and placeholder substitution in `apps/live/src/lib/pdf/template/` (schema per contracts/http-api.md "Export"); apply header/footer/cover/styles in `apps/live/src/services/pdf-export/`
- [X] T071 [US6] Implement the bounded export queue and worker-thread/child-process pool in `apps/live/src/services/pdf-export/export-queue.ts`; update `apps/live/src/controllers/pdf-export.controller.ts` to accept the Django-issued `jobId`, enqueue, and report status; resolve embeds with the exporting user's credentials via the resolve endpoint (depends on T060)
- [X] T072 [P] [US6] Mirror the template validator in Python in `apps/api/plane/utils/export_template_schema.py` (cites data-model.md `PageExportTemplate.definition`)
- [X] T073 [US6] Implement export job create/status and template CRUD in `apps/api/plane/app/views/page/export.py` (read capability via `get_page_capability()`; `PageExportJob.status` transitions and 24 h expiry per data-model.md; owner-only download via `PageExportJob.result_asset`; template writes audited as `template_changed`); add routes in `apps/api/plane/app/urls/page.py`
- [X] T074 [P] [US6] Add an expiry Celery task for `PageExportJob` in `apps/api/plane/bgtasks/page_export_task.py` and schedule it in `apps/api/plane/celery.py`
- [X] T075 [P] [US6] Export dialog (template, page size, orientation; delayed/failed messaging) in `apps/web/core/components/pages/` and admin template management UI under `apps/web/core/components/workspace/settings/`
- [X] T076 [P] [US6] Point the Portal "download this page" at the same export endpoint in `apps/space/` page view (same access rules; Vault archive caller uses the same endpoint)
- [X] T077 [P] [US6] Add export/template strings to all locales in `packages/i18n/src/locales/*/` (`translate` skill; `sync:check`)
- [X] T078 [US6] Load-isolation check for SC-009: script/test running 50 simultaneous exports against a live test server and measuring edit latency in `apps/live/tests/performance/export-load.test.ts`

**Checkpoint**: US6 independently verifiable

---

## Phase 9: User Story 7 - Catch up on mobile without a live connection (Priority: P3)

**Goal**: Ordered, paged, access-checked HTTP catch-up and submit over a per-page update log with monotonic `server_version`.

**Independent Test**: Record a version, edit elsewhere, `GET sync/?since=` returns exactly the missing updates in order; non-members get 404; stale `since` gets 410 `reset` (quickstart scenario 8).

### Tests for User Story 7

- [X] T079 [P] [US7] Contract tests for `GET sync` (ordering, empty when current, `limit` ≤ 500, `has_more`, 410 reset below compaction floor, 404 no-access/other workspace, immediate refusal after revocation) in `apps/api/plane/tests/contract/app/test_page_sync_get.py`
- [X] T080 [P] [US7] Contract tests for `POST sync` (read-only ⇒ 404; author always session user, author field rejected; idempotency via data-model.md `PageUpdateLog.client_update_id`; size limit per `PageUpdateLog.update`; 409 `stale_requires_confirmation`; 413/422/429) in `apps/api/plane/tests/contract/app/test_page_sync_post.py`
- [X] T081 [P] [US7] Live tests for the update-log extension (each stored update gets the next `server_version`, concurrent allocation is gap-free and unique) in `apps/live/tests/extensions/update-log.test.ts`
- [X] T082 [P] [US7] Live tests for `POST /live/internal/apply-updates` (secret required, validator applied, socket clients receive the updates) in `apps/live/tests/controllers/apply-updates.controller.test.ts`
- [X] T083 [P] [US7] Compaction unit test (entries older than the retention window folded; `PageSyncState.compaction_floor` advanced) in `apps/api/plane/tests/unit/bgtasks/test_update_log_compaction.py`

### Implementation for User Story 7

- [X] T084 [US7] Implement `apps/live/src/extensions/update-log.ts` appending accepted updates with `server_version` allocated under the `PageSyncState` row lock (via an internal Django endpoint or a shared DB path, as chosen in implementation) and set `PageUpdateLog.author` from connection context; register in `apps/live/src/extensions/index.ts`
- [X] T085 [US7] Implement `POST /live/internal/apply-updates` in `apps/live/src/controllers/apply-updates.controller.ts` (secret-authenticated; same validator, size and rate limits as live edits; author = `authorId` supplied by Django)
- [X] T086 [US7] Implement `GET`/`POST` sync in `apps/api/plane/app/views/page/sync.py` per contracts/http-api.md "Mobile catch-up", with access checked on every request via `get_page_capability()`, 30-day stale rule from `OFFLINE_MAX_AGE_DAYS`, per-user rate limiting, and audit events for denials; add routes in `apps/api/plane/app/urls/page.py`
- [X] T087 [P] [US7] Implement update-log compaction and retention Celery task in `apps/api/plane/bgtasks/update_log_compaction.py` and schedule it in `apps/api/plane/celery.py`
- [X] T088 [P] [US7] Latency check for SC-010 (1,000 changes catch-up < 5 s) as a pytest marker test in `apps/api/plane/tests/contract/app/test_page_sync_perf.py`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T089 [P] Verify flag-off behaviour end to end (all new endpoints 404, no new extensions registered, editor hides new UI, existing page tests unchanged) via `apps/api/plane/tests/contract/app/test_coedit_flag_off.py` and `apps/live/tests/extensions/index.test.ts`
- [X] T090 [P] Add operational metrics for the success criteria (propagation latency, access-check latency, revocation time, export duration) via the existing OTLP setup in `apps/api/plane/utils/otlp_endpoints.py` and live logger fields in `apps/live/src/lib/coedit-events.ts` (FR-043)
- [X] T091 [P] Add the `PageAuditEvent` retention/index review and security-event coverage test (denied access, rejected edits, revocations, restores, template changes, export failures all recorded) in `apps/api/plane/tests/unit/utils/test_page_audit_coverage.py`
- [X] T092 [P] Confirm no email or private profile fields appear in presence, embeds, versions, exports, or sync responses (SC-007) with a cross-surface test in `apps/api/plane/tests/contract/app/test_coedit_privacy.py`
- [X] T093 Run `pnpm fix`, `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, and confirm every new `.py/.ts/.tsx` file has the COPYRIGHT header
- [X] T094 Run the full automated suites and manual scenarios in `specs/001-live-coedit/quickstart.md` (live/editor vitest, api pytest via `docker-compose-test.yml`) and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Phase 1; blocks all stories
- **US1 (Phase 3)**: after Phase 2 — MVP
- **US3 (Phase 4)**: after Phase 2; builds on `update-guard.ts` and `use-yjs-setup.ts` from US1 (T032 depends on T022/T020; T033 on T026)
- **US2 (Phase 5)**: after Phase 2; shares `extensions/index.ts` and `use-yjs-setup.ts` with US1 (sequence edits to the same files)
- **US4 (Phase 6)**: after Phase 2; T052 depends on T051; T054 depends on T026
- **US5 (Phase 7)**: after Phase 2; independent of other stories except T063 which touches US4 files (do after T049/T052)
- **US6 (Phase 8)**: after Phase 2; T071 depends on T060 (embed resolution) and T069/T070
- **US7 (Phase 9)**: after Phase 2; T084/T085 reuse the limiter from T020 and validator from T022
- **Polish (Phase 10)**: after the desired stories

### Within Each Story

- Tests first (must fail), then models/helpers → services/extensions → endpoints → UI
- Tasks editing the same file (`apps/live/src/extensions/index.ts`, `use-yjs-setup.ts`, `apps/api/plane/app/urls/page.py`, `apps/live/src/lib/auth.ts`) are not marked [P] against each other

### Parallel Opportunities

- Phase 1: T002, T003, T004
- Phase 2: T009–T012 after T007/T008
- US1 tests T015–T019 together; T020, T024, T026, T027 in parallel
- After Phase 2, different developers can take US1/US3, US2/US4, US5, US6, US7 (coordinating on shared files)
- Within US6: T065–T068 together; T069, T070, T072 together

## Parallel Example: User Story 1

```bash
Task: "Convergence test in apps/live/tests/integration/convergence.test.ts"
Task: "Read-only rejection test in apps/live/tests/extensions/update-guard.test.ts"
Task: "Revocation tests in apps/live/tests/extensions/access-revalidator.test.ts"
Task: "Django access_changed signal tests in apps/api/plane/tests/unit/signals/test_access_changed_signals.py"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1): live editing, read-only enforcement, revocation ≤ 30 s
3. **Stop and validate** with quickstart scenarios 1–2; release behind `FEATURE_COEDIT`

### Incremental Delivery (matches the PRD rollout)

1. Foundation → US1 (core editing) → US3 (offline; also P1) → US2 (presence) → US4 (versions/restore) → US5 (embeds) → US6 (export) → US7 (mobile sync)
2. Each story is independently releasable and testable; stop at any checkpoint

### Decisions recorded while generating

- Implementation decisions: `live-access` keeps today's payload when `FEATURE_COEDIT` is off (flag-off = current behaviour; all *new* endpoints 404); Django creates the `pre_restore` snapshot and the live server applies the CRDT restore; the update log is appended through a secret-authenticated Django internal endpoint (`/api/live/internal/pages/<id>/updates/`); `is_enterprise()` is always true (no plan concept in this repo); close codes 4004/4005 travel in the `force_close` stateless message because Hocuspocus v3 `close()` does not send custom codes.
- Tests included (AGENTS.md mandates them; quickstart lists them), though spec.md does not demand TDD.
- All new models/migration are in Foundational (T007/T008) because several stories share `PageAuditEvent` and `PageVersion` and a single migration avoids lockfile conflicts.
- US3 (P1) is ordered before US2 (P2) to follow priority order.

## Notes

- [P] = different files, no dependency on an incomplete task
- Commit after each task or logical group; run `pnpm fix` before PRs (target branch `preview`)
- Avoid vague tasks and same-file conflicts between [P] tasks
