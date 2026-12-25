---

description: "Task list for Live Co-edit (Real-time Collaborative Editing & Offline Sync)"
---

# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/live-protocol.md, quickstart.md

**Tests**: Included. The plan and `AGENTS.md` require unit tests for every feature (vitest in `apps/live/tests` and `packages/editor`; pytest `unit`/`contract` in `apps/api/plane/tests`).

**Organization**: Tasks are grouped by user story (US1–US7, priority order) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- Constraints on model fields are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them

## Path Conventions

Web-application monorepo (see plan.md "Source Code"): `apps/live/src`, `apps/live/tests`, `apps/api/plane`, `packages/editor/src/core`, `packages/types`, `packages/constants`, `packages/i18n/src/locales`, `apps/web`, `apps/space`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Constants, shared types, and test scaffolding

- [X] T001 [P] Add `FEATURE_COEDIT` constant, capability modes (`edit`/`read`), live close codes (4401/4403/4404/4409/4413/4429) and embed limits (depth 3, 50 embeds) in `packages/constants/src/coedit.ts` and export from the package index
- [X] T002 [P] Add shared types for Capability, stateless messages (`replay_meta`, `restore_request`, `restored`, `capability`, `replay_rejected`, `page_state`), EmbedRef, ResolvedEmbed, ExportTemplate, and catch-up response in `packages/types/src/coedit.ts` and export from the package index
- [X] T003 [P] Add env config for `FEATURE_COEDIT`, `FEATURE_COEDIT_WORKSPACES`, replay size cap (10 MB), and rate-limit settings to `apps/live/src/env.ts`, `apps/live/.env.example`, `apps/api/.env.example`, and `apps/api/plane/settings/common.py`
- [X] T004 [P] Create vitest helper utilities (fake Hocuspocus connection/context, fake Redis, fake API client) in `apps/live/tests/helpers/coedit.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Flag, data model, capability guard, limits, audit, and internal API that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement `is_enabled(flag, workspace)` reading `FEATURE_COEDIT` and the `FEATURE_COEDIT_WORKSPACES` slug override in `apps/api/plane/utils/feature_flags.py`, with unit tests in `apps/api/plane/tests/unit/utils/test_feature_flags.py`
- [X] T006 Extend `PageVersion` in `apps/api/plane/db/models/page.py` with fields `kind`, `contributors`, `restored_from`, `created_by` per data-model.md `PageVersion.kind`, `PageVersion.contributors`, `PageVersion.restored_from`, `PageVersion.created_by`; add `Page.last_seq` and `Page.compacted_seq` per data-model.md `PageUpdateLog` (State paragraph)
- [X] T007 Create models `PageUpdateLog`, `PageUpdateReview`, `ExportTemplate`, `CoeditAuditEvent` in `apps/api/plane/db/models/coedit.py` (extend `BaseModel`, `workspace` FK, register in `apps/api/plane/db/models/__init__.py`), implementing data-model.md `PageUpdateLog.seq`, `PageUpdateLog.update_binary`, `PageUpdateLog.user`, `PageUpdateReview.status`, `PageUpdateReview.update_binary`, `PageUpdateReview.reviewed_by`, `ExportTemplate.name`, `ExportTemplate.definition`, `ExportTemplate.is_default`, `CoeditAuditEvent.event`, `CoeditAuditEvent.metadata` (depends on T006)
- [X] T008 Generate the migration with `uv run python manage.py makemigrations db -n live_coedit` in `apps/api/plane/db/migrations/` and commit the updated `apps/api/migrations_lockfile.txt` (depends on T007)
- [X] T009 [P] Add unit tests for model constraints (unique `(page, seq)`, one default template per workspace, unique template name among non-deleted) in `apps/api/plane/tests/unit/models/test_coedit_models.py` (depends on T008)
- [X] T010 [P] Implement service-authenticated internal audit endpoint `POST internal/coedit-audit/` (header `x-api-key`, 201) and a `record_audit_event()` helper writing `CoeditAuditEvent` (cite data-model.md `CoeditAuditEvent.event`, `CoeditAuditEvent.metadata`; metadata must carry no page content) in `apps/api/plane/app/views/page/coedit_audit.py`, route in `apps/api/plane/app/urls/page.py`, contract tests in `apps/api/plane/tests/contract/app/test_coedit_audit.py` (depends on T008)
- [X] T011 Extend `live-access` in `apps/api/plane/app/views/page/live.py` to return `coedit_enabled` and keep identical 404 bodies for denial/non-existent; add a shared `require_coedit_enabled` decorator returning 404 when the flag is off for new endpoints; contract tests in `apps/api/plane/tests/contract/app/test_live_access.py` (depends on T005)
- [X] T012 [P] Implement capability cache (in-process + Redis, TTL 15 s, key `coedit:cap:<userId>:<pageId>`) and `revalidate()` helper in `apps/live/src/lib/capability.ts` with unit tests in `apps/live/tests/unit/capability.test.ts`
- [X] T013 [P] Implement per-connection and per-user token-bucket rate limiter (Redis counter `coedit:rate:<userId>`) and message-size checks in `apps/live/src/lib/rate-limit.ts` with unit tests in `apps/live/tests/unit/rate-limit.test.ts`
- [X] T014 [P] Implement audit emitter calling `internal/coedit-audit/` in `apps/live/src/extensions/audit.ts` and an API client method in `apps/live/src/services/page` (e.g. `coedit.service.ts`), with unit tests in `apps/live/tests/unit/audit.test.ts` (depends on T010)
- [X] T015 [P] Add zod schemas for stateless messages and export errors in `apps/live/src/schema/coedit.ts` with unit tests in `apps/live/tests/unit/schema-coedit.test.ts` (depends on T002)
- [X] T016 Extend `apps/live/src/lib/auth.ts` to use the capability cache, set `context.capability` (`mode`, `validatedAt`, `expiresAt`) and `connection.readOnly`, refuse with close code 4409 when the flag is off and 4403 when refused, never carrying capability across reconnects, and emit `connection_refused` audit events (depends on T011, T012, T014)
- [X] T017 Create `apps/live/src/extensions/capability-guard.ts` with an `onChange`/`beforeHandleMessage` gate that drops and closes on repeated violations from non-edit capability, plus a jittered 30 s per-document revalidation timer that downgrades to read-only or closes with 4403; register new extensions flag-gated in `apps/live/src/extensions/index.ts` (depends on T012, T013, T016)
- [X] T018 Extend `apps/live/src/extensions/force-close-handler.ts` to handle the `capability_changed {docId?, userId?, workspaceId?}` Redis admin command by revalidating matching connections immediately (downgrade → `{type:"capability"}`; revoke → close 4403 + `access_revoked` audit), with unit tests in `apps/live/tests/unit/force-close-handler.test.ts` (depends on T017)
- [X] T019 [P] Publish `capability_changed` / `force_close` admin commands from Django on role change, project/workspace member removal, user deactivation, and page lock/archive/delete/access change via signals in `apps/api/plane/app/signals/coedit.py` (register in the app config), with unit tests in `apps/api/plane/tests/unit/signals/test_coedit_signals.py` (depends on T005)
- [X] T020 [P] Add the baseline i18n keys structure for co-edit UI strings (presence, restore notice, offline rejection, embed placeholder, export errors) to `en` in `packages/i18n/src/locales/en/editor.json`; the per-locale sync happens in T078

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Multiple people edit the same page live (Priority: P1) 🎯 MVP

**Goal**: Authorized multi-writer editing with convergence, read-only enforcement, revocation within 60 s, rate/size limits, durable persistence, flag-off parity.

**Independent Test**: Two editors converge on identical content within ~1 s; read-only viewer receives updates but edits never reach others; non-member refused; revoking an editor downgrades/closes the socket within 60 s; flag off keeps single-writer behavior.

### Tests for User Story 1

- [X] T021 [P] [US1] Integration test: two editors converge and a read-only connection's update is dropped, not forwarded or persisted, in `apps/live/tests/integration/coedit-multiwriter.test.ts`
- [X] T022 [P] [US1] Integration test: join refusal for no-access user, revalidation downgrade/close within the window (fake timers), and reconnect re-authorizing from scratch in `apps/live/tests/integration/coedit-revocation.test.ts`
- [X] T023 [P] [US1] Unit tests for message-size close (4413), rate abuse close (4429), and flag-off passthrough in `apps/live/tests/unit/capability-guard.test.ts`
- [X] T024 [P] [US1] Yjs convergence property test (concurrent edits from N≤25 clients) in `packages/editor/src/core/tests/convergence.test.ts`

### Implementation for User Story 1

- [X] T025 [US1] Configure `maxPayload` (2 MB) and wire rate limiter into the connection lifecycle (close 4413/4429 and `rate`-violation audit) in `apps/live/src/server.ts` and `apps/live/src/extensions/capability-guard.ts` (depends on T013, T017)
- [X] T026 [P] [US1] Handle `page_state` (locked/archived/deleted) by broadcasting `{type:"page_state"}`, downgrading or closing 4404, in `apps/live/src/extensions/capability-guard.ts` and the existing page-event handlers
- [X] T027 [P] [US1] Implement internal endpoint `POST internal/pages/<page_id>/updates/` appending `PageUpdateLog` rows under `Page` row lock and incrementing `Page.last_seq` (cite data-model.md `PageUpdateLog.seq`, `PageUpdateLog.update_binary`, `PageUpdateLog.user`; `user` is the authenticated session user, never payload-claimed; reject updates over the field limit) in `apps/api/plane/app/views/page/live.py`, route in `apps/api/plane/app/urls/page.py`, contract tests in `apps/api/plane/tests/contract/app/test_page_update_log.py`
- [X] T028 [US1] Persist acknowledged updates (batched ≤250 ms, `context.userId` as author) via the internal updates endpoint from the Database extension in `apps/live/src/extensions/` (existing database extension) and ensure idle documents unload and reload fully from DB (FR-040/042), with a unit test in `apps/live/tests/unit/update-persistence.test.ts` (depends on T027)
- [X] T029 [P] [US1] Enable multi-writer mode in the web page editor when `coedit_enabled` from `live-access` is true, preserving the existing single-writer path when false, in `apps/web` page editor collaboration hook (locate via `live-access` usage) and `packages/editor/src/core/hooks/use-collaborative-editor.ts`; handle `capability` stateless messages by switching the editor to read-only and showing an i18n notice
- [X] T030 [US1] Verify flag-off regression: add a test asserting identical single-writer behavior and 404 on new endpoints in `apps/live/tests/integration/coedit-flag-off.test.ts` and `apps/api/plane/tests/contract/app/test_coedit_flag_off.py` (depends on T011, T025)

**Checkpoint**: US1 fully functional and independently testable (MVP)

---

## Phase 4: User Story 2 - Presence and cursors (Priority: P2)

**Goal**: Privacy-safe presence (no email, guest isolation, ≤24 h history filtered by access).

**Independent Test**: Three accounts see names/avatars/cursors with no emails in awareness frames; a late joiner sees current participants; a published-page guest neither receives nor emits member presence.

### Tests for User Story 2

- [X] T031 [P] [US2] Unit tests for awareness sanitizer allow-list (strips email and unknown keys, limits read-only to cursor fields) in `apps/live/tests/unit/presence.test.ts`
- [X] T032 [P] [US2] Integration test: late-join participant set, guest isolation both directions, history excludes users who lost access and expires at 24 h in `apps/live/tests/integration/coedit-presence.test.ts`

### Implementation for User Story 2

- [X] T033 [US2] Implement `apps/live/src/extensions/presence.ts`: server-side awareness sanitizer (allow-list `{user:{name,color,avatar}, section, cursor, selection}`), guest/public connections neither receive nor emit member awareness (honoring a workspace opt-in to show guests), register in `apps/live/src/extensions/index.ts`
- [X] T034 [US2] Add Redis presence history `coedit:presence:<pageId>` (same allow-list, TTL 24 h, filtered by current capability at read time) and serve it to late joiners in `apps/live/src/extensions/presence.ts` (depends on T033, T012)
- [X] T035 [P] [US2] Render presence list, remote cursors with name/color, and current section in `packages/editor/src/core/extensions/` (collaboration cursor config) and `apps/web` page header presence component; strings via i18n keys

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Offline edit and clean resync (Priority: P2)

**Goal**: Durable on-device queue, idempotent authenticated replay, rejection with local copy preserved, 30-day age gate with review hold.

**Independent Test**: Offline edit + concurrent online edit both survive reconnect; double replay is a no-op; replay after revocation is rejected with a notice and local copy retained; replays are attributed to the session user.

### Tests for User Story 3

- [X] T036 [P] [US3] Unit tests for replay gates (size cap → `too_large`, >30 days → `held_for_review`, read-only → `no_permission`, attribution ignores payload claims, idempotent double apply) in `apps/live/tests/unit/offline-replay.test.ts`
- [X] T037 [P] [US3] Editor offline tests (persisted queue survives reload, local copy preserved after `replay_rejected`) in `packages/editor/src/core/tests/offline.test.ts`
- [X] T038 [P] [US3] Contract tests for held replay review (list/approve/discard authorization) in `apps/api/plane/tests/contract/app/test_page_update_review.py`

### Implementation for User Story 3

- [X] T039 [US3] Implement `apps/live/src/extensions/offline-replay.ts`: handle `replay_meta`, enforce size gate (10 MB) and age gate, park >30 day updates through the API into `PageUpdateReview` (cite data-model.md `PageUpdateReview.status`, `PageUpdateReview.update_binary`; `user` is the session user), drop updates from non-edit connections and send `replay_rejected` to the submitter only, emit `replay_rejected` audit events; register in `apps/live/src/extensions/index.ts` (depends on T014, T017, T015)
- [X] T040 [P] [US3] Implement review endpoints (list pending, approve → applies as a normal update through live by an editor/admin, discard; set `PageUpdateReview.reviewed_by` per data-model.md) in `apps/api/plane/app/views/page/update_review.py`, route in `apps/api/plane/app/urls/page.py` (depends on T008)
- [X] T041 [P] [US3] Add IndexedDB persistence (`y-indexeddb`, add dependency via `catalog:`) and `replay_meta` sending on reconnect in `packages/editor/src/core/hooks/use-offline-persistence.ts`; wire into the collaborative editor hook
- [X] T042 [US3] Handle `replay_rejected` in the client: keep the local copy, show a notice with copy-out action, and surface held-for-review state in `packages/editor/src/core/hooks/use-collaborative-editor.ts` and `apps/web` page editor UI (depends on T041)

**Checkpoint**: US1–US3 work independently

---

## Phase 6: User Story 4 - Version history and restore (Priority: P3)

**Goal**: Automatic versions (5 min / idle), restore as a new live change, notifications, audit, retention.

**Independent Test**: Edit, wait for a version, delete text, restore; all clients converge on restored content; the pre-restore version exists; a read-only user gets 403.

### Tests for User Story 4

- [X] T043 [P] [US4] Unit tests for snapshot cadence (5 min active, 30 s idle debounce), Redlock single-writer, and contributors list in `apps/live/tests/unit/versioning.test.ts`
- [X] T044 [P] [US4] Integration test: restore applies as a Yjs transaction, pre-restore version saved first, concurrent restores both recorded, `restored` broadcast, read-only refused in `apps/live/tests/integration/coedit-restore.test.ts`
- [X] T045 [P] [US4] Contract tests for versions list fields and restore endpoint (202/403/404, flag off 404) in `apps/api/plane/tests/contract/app/test_page_version_restore.py`
- [X] T046 [P] [US4] Unit test for retention task (prunes only beyond 90 days, cascade on hard delete) in `apps/api/plane/tests/unit/bgtasks/test_coedit_tasks.py`

### Implementation for User Story 4

- [X] T047 [US4] Implement `apps/live/src/extensions/versioning.ts`: snapshots every 5 min of activity and 30 s after idle (debounced in `onStoreDocument`), Redlock key `page-version:<pageId>`, writing `PageVersion.kind` (`auto`/`idle`) and `PageVersion.contributors` per data-model.md; register in `apps/live/src/extensions/index.ts`
- [X] T048 [US4] Implement restore in `apps/live/src/extensions/versioning.ts`: on `restore_request` (edit capability required, else `{type:"error", code:"forbidden"}`) acquire lock → save `pre_restore` version → apply restored state as a Yjs transaction on the live doc → broadcast `restored {versionId, by, at}` → emit `version_restored` audit event; set `PageVersion.kind`, `PageVersion.restored_from`, `PageVersion.created_by` per data-model.md (depends on T047)
- [X] T049 [P] [US4] Extend versions list serializer with `kind`, `contributors`, `created_by` and add `POST …/versions/<id>/restore/` (edit permission → 403 otherwise; proxies to the live service with `LIVE_SERVER_SECRET_KEY`; 202 `{version_id}`) in `apps/api/plane/app/views/page/version.py`, serializers under `apps/api/plane/app/serializers/page.py`, route in `apps/api/plane/app/urls/page.py`
- [X] T050 [P] [US4] Add live-service internal restore controller invoked by the API in `apps/live/src/controllers/` (e.g. `restore.controller.ts`), authenticated by the shared secret, register in the controllers index
- [X] T051 [P] [US4] Implement retention task (prune beyond 90 days only; versions removed with permanent page deletion) in `apps/api/plane/bgtasks/coedit_tasks.py` and schedule in `apps/api/plane/celery.py`
- [X] T052 [P] [US4] Build version history list/restore UI with contributors and restore notice toast in `apps/web` page version components (locate under `apps/web/core/components/pages/version`), using i18n keys; embeds remain references (FR-023)

**Checkpoint**: US4 independently functional

---

## Phase 7: User Story 5 - Live embeds with per-viewer access (Priority: P3)

**Goal**: Reference-only embed nodes resolved per viewer, with depth/cycle/count limits and a uniform placeholder.

**Independent Test**: Embed B in A; edits to B show in A; a viewer without access to B sees the uniform placeholder in live view, late join and export; cycles and depth >3 show placeholders.

### Tests for User Story 5

- [X] T053 [P] [US5] Unit tests for `embed_access` (page and issue access, deleted/archived/missing/no-access indistinguishable) in `apps/api/plane/tests/unit/utils/test_embed_access.py`
- [X] T054 [P] [US5] Contract tests for `POST embeds/resolve/` (≤50 refs, depth >3 rejected, `unavailable` carries no other keys, per-viewer results) in `apps/api/plane/tests/contract/app/test_embeds_resolve.py`
- [X] T055 [P] [US5] Unit tests for the live embed resolver (depth 3, cycle detection, 50-embed cap, uniform placeholder) in `apps/live/tests/unit/embeds.test.ts`
- [X] T056 [P] [US5] Editor test that the embed node serializes only `{type, id}` and never stores resolved content in `packages/editor/src/core/tests/embed-node.test.ts`

### Implementation for User Story 5

- [X] T057 [US5] Implement per-viewer access evaluation in `apps/api/plane/utils/embed_access.py` returning `{state:"ok",…}` or the uniform `{state:"unavailable"}` (work items require project membership of the viewer)
- [X] T058 [US5] Implement `POST embeds/resolve/` (flag-gated, `path` depth ≤3 enforced, ≤50 refs) in `apps/api/plane/app/views/page/embed.py` with route in `apps/api/plane/app/urls/page.py` (depends on T057)
- [X] T059 [P] [US5] Implement the resolver in `apps/live/src/lib/embeds/index.ts` (visited-set cycle detection, depth ≤3, max 50 per page, calls the resolve endpoint with the viewer's credentials) (depends on T058)
- [X] T060 [P] [US5] Add reference-only embed node (attrs `{type: "page" | "issue", id}`) with placeholder and live-updating render in `packages/editor/src/core/extensions/embed/` and register in the editor extension list; render via the resolve endpoint per viewer, including late-join and snapshot display
- [X] T061 [US5] Ensure late-join and version/snapshot display paths resolve embeds per viewer and never persist resolved output into page binary/HTML/versions (FR-023) in `apps/live/src/extensions/versioning.ts` and `apps/live/src/lib/embeds/index.ts`, with a test in `apps/live/tests/integration/coedit-embeds.test.ts` (depends on T047, T059)

**Checkpoint**: US5 independently functional

---

## Phase 8: User Story 6 - PDF export with templates (Priority: P3)

**Goal**: Per-viewer PDF export with SSRF-safe images, bounded resources, declarative enterprise templates, guest-safe published download.

**Independent Test**: Export a page with image + embed matches on-screen content; no-access embed shows a placeholder; internal-IP and redirect-to-internal images become placeholders; template applies header/footer/cover with title/date/author; non-admin cannot edit templates; oversize export returns 413.

### Tests for User Story 6

- [X] T062 [P] [US6] Unit tests for the image fetcher (private/link-local/loopback/metadata IPs, DNS pinning, redirect re-validation, 5 MB, MIME allow-list, ≤30 images, 5 s timeout) in `apps/live/tests/unit/pdf-image-fetch.test.ts`
- [X] T063 [P] [US6] Unit tests for template zod schema and renderer (only `{{title}}`, `{{date}}`, `{{author}}`, style allow-list, no URLs, ≤64 KB, no eval) in `apps/live/tests/unit/pdf-template.test.ts`
- [X] T064 [P] [US6] Unit tests for export concurrency pool (per-user 2, per-workspace 5, global cap, 60 s timeout, 50-page cap → `export_busy`/`export_timeout`/`export_too_large`) in `apps/live/tests/unit/pdf-export-limits.test.ts`
- [X] T065 [P] [US6] Contract tests for export-template CRUD (admin only 403, non-enterprise 402/403, field-level 400s, one default, unique name) in `apps/api/plane/tests/contract/app/test_export_template.py`

### Implementation for User Story 6

- [X] T066 [P] [US6] Implement SSRF-safe image fetcher mirroring `plane.utils.url_security` rules (resolve → block private IPs → pin IP → manual redirect re-validation; only public hosts or the product's asset domain) in `apps/live/src/lib/pdf/image-fetch.ts`; failures yield placeholders
- [X] T067 [P] [US6] Implement strict template zod schema (header/footer/cover/section styles, token allow-list, style property allow-list, ≤64 KB) in `apps/live/src/schema/export-template.ts` and a schema-to-react-pdf renderer in `apps/live/src/lib/pdf/template-renderer.ts` (validated on render; never `eval`s)
- [X] T068 [P] [US6] Implement export-template API (GET/POST `export-templates/`, GET/PATCH/DELETE `export-templates/<id>/`; workspace-admin only; enterprise plan check via the existing plan-gating helper; server-side validation mirroring the schema; emit `template_changed` audit) enforcing data-model.md `ExportTemplate.definition`, `ExportTemplate.name`, `ExportTemplate.is_default` in `apps/api/plane/app/views/page/export_template.py`, serializer in `apps/api/plane/app/serializers/`, routes in `apps/api/plane/app/urls/page.py`
- [X] T069 [US6] Extend `apps/live/src/lib/pdf` and `apps/live/src/controllers/pdf-export.controller.ts` to resolve embeds per exporting viewer (using the shared resolver, T059), apply image fetcher and optional `template_id`, enforce bounded concurrency pool/timeout/page cap with error codes `export_too_large|export_timeout|export_busy|template_invalid` (HTTP 413/504/429/400), and emit `export` audit events (depends on T059, T066, T067)
- [X] T070 [P] [US6] Add `POST pages/<page_id>/export/pdf/` in the API that authorizes the user and streams from the live service in `apps/api/plane/app/views/page/export.py`, with route in `apps/api/plane/app/urls/page.py`, and a contract test in `apps/api/plane/tests/contract/app/test_page_export.py`
- [X] T071 [P] [US6] Add published-page guest download `GET /api/public/anchor/<anchor>/download/` (published content only, guest viewer identity, no embeds beyond published content) in `apps/api/plane/space/views/` with route in `apps/api/plane/space/urls/`, and the "Download PDF" button in `apps/space` published page UI
- [X] T072 [P] [US6] Add export button (template picker) and error messages in `apps/web` page actions, and the template admin UI in `apps/web` workspace settings, using i18n keys

**Checkpoint**: US6 independently functional

---

## Phase 9: User Story 7 - Mobile catch-up (Priority: P4)

**Goal**: Read-only, per-request authorized change feed in bounded pages with reset signaling.

**Independent Test**: `GET …/changes/?since=N` returns exactly the later changes in order; no-access and missing pages give identical 404; future/malformed `since` → 400; POST → 405; stale `since` → `reset_required`.

### Tests for User Story 7

- [X] T073 [P] [US7] Contract tests for the changes endpoint (ordering, `limit` ≤200, `has_more`/`next_since`, `reset_required`, 400 `invalid_since`, 401, identical 404, 405 on non-GET, access revoked mid-use, flag off 404) in `apps/api/plane/tests/contract/app/test_page_changes.py`
- [X] T074 [P] [US7] Unit test for compaction (rows older than 30 days removed, `Page.compacted_seq` advanced) in `apps/api/plane/tests/unit/bgtasks/test_update_log_compaction.py`

### Implementation for User Story 7

- [X] T075 [US7] Implement `GET workspaces/<slug>/pages/<page_id>/changes/` (GET only, auth + read access evaluated per request on the primary DB, data-model.md `PageUpdateLog.seq` ordering, base64 `update`, identical non-informative 404) in `apps/api/plane/app/views/page/catchup.py`, route in `apps/api/plane/app/urls/page.py`
- [X] T076 [US7] Implement compaction task (remove rows older than 30 days, record `Page.compacted_seq`) in `apps/api/plane/bgtasks/coedit_tasks.py` and schedule in `apps/api/plane/celery.py` (same file as T051; apply after it)
- [X] T077 [P] [US7] Add changes-endpoint API client and types usage in `packages/services` (or the existing page service under `packages/services/src/`) so clients can page through `next_since` and handle `reset_required`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T078 [P] Add i18n keys for all new strings to every locale in `packages/i18n/src/locales/<lang>/editor.json` using the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T079 [P] Add a load/latency test for join authz (<10 ms p99 with cache) and 25-editor propagation (≤1 s p95) in `apps/live/tests/perf/coedit-latency.test.ts`
- [X] T080 [P] Security review pass: verify no email in awareness/audit, uniform 404/placeholder bodies, template/image SSRF cases, rate limits; record results in `specs/001-live-coedit/checklists/security.md`
- [X] T081 Run `pnpm check`, `pnpm turbo run test --filter=live --filter=@plane/editor`, and the API pytest `unit or contract` suite per quickstart.md; fix failures
- [X] T082 Execute the manual scenarios in `specs/001-live-coedit/quickstart.md` (including flag-off) and confirm each story's independent test (verified through the automated equivalents of each scenario; no running stack was available)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all stories
- **US1 (P1)** → MVP; **US2, US3 (P2)**, **US4, US5, US6 (P3)**, **US7 (P4)** each start after Foundational
- **Polish (Phase 10)**: after desired stories complete

### User Story Dependencies

- **US1**: Foundational only
- **US2**: Foundational (capability, T012); extends the same `index.ts` registration as US1
- **US3**: Foundational + the capability guard; client work extends US1's collaborative editor hook (T029)
- **US4**: Foundational; restore uses the live doc from US1
- **US5**: Foundational; US6 export and US4 snapshot display reuse the resolver (T059)
- **US6**: T059 (resolver from US5) required for embed resolution in export
- **US7**: Foundational data model; `PageUpdateLog` rows are written by US1 (T027/T028), so US7 data is meaningful once US1 is done

### Within Each Story

Tests first (they should fail), then models/services, then endpoints/extensions, then UI.

### Parallel Opportunities

- Setup: T001–T004 in parallel
- Foundational: T005, T009–T010, T012–T015, T019, T020 in parallel once their prerequisites exist
- Each story's test tasks are [P]; API-side and live-side tasks within a story touch different files and can run in parallel
- After Foundational, US2/US3/US4/US5/US7 can proceed in parallel by different developers; US6 waits for T059

## Parallel Example: User Story 1

```bash
Task: "Integration test multi-writer in apps/live/tests/integration/coedit-multiwriter.test.ts"
Task: "Integration test revocation in apps/live/tests/integration/coedit-revocation.test.ts"
Task: "Convergence property test in packages/editor/src/core/tests/convergence.test.ts"
Task: "Internal updates endpoint in apps/api/plane/app/views/page/live.py"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational → Phase 3 US1
2. **Stop and validate**: run quickstart scenarios 1, 2, and 9 (flag off)
3. Demo behind `FEATURE_COEDIT`

### Incremental Delivery

1. Foundation + US1 (MVP) → US2 + US3 (P2) → US4, US5, US6 (P3) → US7 (P4), matching spec rollout phases
2. Each story ships behind the flag and adds value without breaking earlier stories

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- Several tasks edit `apps/live/src/extensions/index.ts`, `apps/api/plane/app/urls/page.py`, and `coedit_tasks.py`; serialize those edits even when marked [P] across stories
- Never hand-edit `apps/api/migrations_lockfile.txt`; only `makemigrations` writes it
- Commit after each task or logical group
