---

description: "Task list for Live Co-edit — Real-time Collaborative Editing & Offline Sync"
---

# Tasks: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit-offline-sync/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R15), data-model.md, contracts/ (live-websocket-protocol, rest-api, internal-live-api, pdf-export-http, export-template-schema), quickstart.md

**Tests**: Included. `AGENTS.md` says "All features require unit tests", plan.md lists the test files for each layer (pytest contract/unit for `apps/api`, vitest for `apps/live`, `packages/editor`, `apps/web`), and SC-004 requires automated revocation tests. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story, so each story can be built and tested on its own behind its `FEATURE_COEDIT` phase (plan.md → Phase Rollout Mapping).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US7)
- Every task names exact file paths. Every new `.py`, `.ts` and `.tsx` file needs the `COPYRIGHT.txt` header (`AGENTS.md`, `COPYRIGHT_CHECK.md`).

## Decisions made while generating tasks (no one was available to answer)

- **D1 – Tests are in scope** for the reasons above.
- **D2 – All persistent models are in Phase 2.** data-model.md says the feature ships in **one** migration (`coedit_live_state_updates_templates`). So every model and model extension is created in the Foundational phase, even models that only one story uses (`PageOfflineDraft` → US2, `PageExportTemplate` → US6).
- **D3 – Story phase order follows spec priority, not rollout order.** The order is US1 (P1, `multiwriter`), US2 (P1, `offline`), US3 (P2, `presence`), US4 (P2, `versions`), US5 (P3, `embeds`), US6 (P3, `export`), US7 (P3, `catchup`). The flag order in FR-042 is about the release sequence, and each phase can be enabled on its own.
- **D4 – Translations ship with each story.** Each story adds its `en` keys and syncs every locale with the `translate` skill in the same story, so `pnpm --filter=@plane/i18n sync:check --ci` stays green at every checkpoint (FR-044, R14).
- **D5 – Restore idempotency storage.** The contract asks for a 24 h `idempotency_key` but no model stores it. The task stores it in the Django cache (Redis) under `coedit:restore-idem:{user_id}:{idempotency_key}` with a 24 h TTL, which avoids a second migration.
- **D6 – Django → live HTTP client.** The plan has no file for the restore call. Task T076 adds `apps/api/plane/utils/coedit/live_client.py` for it.
- **D7 – Constant-time secret check in live.** The current `requireSecretKey` uses `!==`, but internal-live-api.md requires a constant-time comparison. T018 fixes this as a foundational task.
- **D8 – Portal UI is out of scope** (research R11). US6 delivers only the server-side portal export endpoints.

## Path Conventions

This is a monorepo web app: `apps/api/plane/` (Django), `apps/live/src/` (Hocuspocus), `apps/web/` (React/MobX), `apps/admin/`, `apps/proxy/`, and `packages/{editor,types,services,constants,i18n}/src/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared constants and types that every later phase imports.

- [X] T001 Add the `LIVE_SERVER_SECRET_KEY` setting (read from env; must match `apps/live`) to `apps/api/plane/settings/common.py`, and document it in `apps/api/.env.example` next to the existing `LIVE_URL`
- [X] T002 [P] Register the instance configuration keys `data-model.md` → Instance configuration keys `FEATURE_COEDIT`, `FEATURE_COEDIT_WORKSPACES` and `COEDIT_EXPORT_IMAGE_HOSTS` (env default, category like the existing `ENABLE_*` keys) in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T003 [P] Add the live env vars `COEDIT_MAX_MESSAGE_BYTES` (2 MiB), `COEDIT_RATE_PER_SEC` (60), `COEDIT_RATE_BURST` (300), `COEDIT_STORE_DEBOUNCE_MS` (2000), `COEDIT_STORE_MAX_DEBOUNCE_MS` (5000), `COEDIT_EXPORT_WORKERS` (2) and `COEDIT_EXPORT_RATE_PER_MIN` (10), all optional with these defaults, to the zod schema in `apps/live/src/env.ts`, and document them in `apps/live/.env.example`
- [X] T004 [P] Create `packages/constants/src/coedit.ts` with the phase names (`multiwriter, presence, offline, embeds, versions, export, catchup`), the phase prerequisites (everything except `export` requires `multiwriter`, plan.md), the shared limits (embed depth 3, 50 embeds per render, 30-day offline window, awareness 4 KiB, section 120 chars, 1 MiB resync batch) and the stateless message type names from `contracts/live-websocket-protocol.md`. Re-export it from `packages/constants/src/index.ts`
- [X] T005 [P] Create `packages/types/src/page/coedit.ts` with types for: phases; every server→client stateless payload (`persisted`, `access_changed`, `manual_merge_required`, `presence_identities`, `presence_snapshot`, `embed_invalidate`, `restored`); the embed resolve request and response; the export template definition (`contracts/export-template-schema.md`); the catch-up response; the offline draft request and response; and the version list item with `version_type`, `contributors`, `source_version` and `restored_by`. Re-export it from `packages/types/src/page/index.ts`
- [X] T006 [P] Make the Caddy proxy return 404 for `/api/internal/*` and `/live/internal/*` in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce` (`contracts/internal-live-api.md`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The single migration, the flag, the shared access helper, the internal trust boundary, event publishing and audit. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational

- [X] T007 [P] Unit tests for `coedit_phases(workspace)`: empty flag means no phases, a phase whose prerequisite is disabled is dropped, the `FEATURE_COEDIT_WORKSPACES` allow-list is applied, and an empty allow-list means all workspaces. File: `apps/api/plane/tests/unit/coedit/test_flags.py` (create `apps/api/plane/tests/unit/coedit/__init__.py`)
- [X] T008 [P] Unit tests for the signed version token: round-trip, forged signature, token for another page, `s` greater than the current seq. File: `apps/api/plane/tests/unit/coedit/test_version_token.py`
- [X] T009 [P] Unit tests for `get_page_access(user, slug, page_id)`. Cover owner, member, guest viewer, private page of another user, locked page, archived page, a page linked to several projects, and a nonexistent page. Each case asserts `can_read`, `can_edit`, `is_locked`, `is_archived` and `project_id`. Match the current `PageLiveAccessEndpoint` behaviour so the refactor is safe. File: `apps/api/plane/tests/unit/coedit/test_page_access.py`
- [X] T010 [P] Contract tests for the internal surface. Without the `live-server-secret-key` header or with a wrong value, every `/api/internal/live/*` route returns 401. `POST /api/internal/live/audit/` accepts at most 500 events and returns 202, and writes `CoeditAuditEvent` rows whose actor is taken from `actor_id` in the body. File: `apps/api/plane/tests/contract/app/test_coedit_internal_live_app.py`

### Implementation for Foundational

- [X] T011 Add `PageLiveState`, `PageUpdate` and `PageOfflineDraft`, and extend `PageVersion`, in `apps/api/plane/db/models/page.py`. Use these fields and constraints exactly as defined in `data-model.md`:
  - `PageLiveState.page`, `PageLiveState.workspace`, `PageLiveState.seq`, `PageLiveState.last_update_at`, `PageLiveState.last_version_seq`, `PageLiveState.last_auto_version_at` and `PageLiveState.compacted_before_seq`, with no soft delete.
  - `PageUpdate.page`, `PageUpdate.workspace`, `PageUpdate.seq` (unique together with page), `PageUpdate.update` and `PageUpdate.actor_ids`, with the `(page, seq)` index and no soft delete.
  - `PageVersion.version_type`, `PageVersion.seq_at_capture`, `PageVersion.contributors`, `PageVersion.source_version` and `PageVersion.restored_by`, plus the partial `UniqueConstraint` from data-model.md → PageVersion **Constraint**.
  - `PageOfflineDraft.page`, `PageOfflineDraft.draft_page`, `PageOfflineDraft.workspace`, `PageOfflineDraft.owned_by`, `PageOfflineDraft.client_draft_id` (unique together with `owned_by`) and `PageOfflineDraft.offline_since`.
- [X] T012 [P] Create `apps/api/plane/db/models/coedit.py` with two models, using the fields and constraints defined in `data-model.md`:
  - `PageExportTemplate`: `PageExportTemplate.workspace`, `PageExportTemplate.name` (unique per workspace among non-deleted rows), `PageExportTemplate.description`, `PageExportTemplate.definition`, `PageExportTemplate.is_default` (partial unique, at most one per workspace) and `PageExportTemplate.schema_version`.
  - `CoeditAuditEvent`: `CoeditAuditEvent.workspace`, `CoeditAuditEvent.actor` (nullable), `CoeditAuditEvent.event_type` (choices), `CoeditAuditEvent.page_id` (plain UUID, not a FK), `CoeditAuditEvent.metadata` and `CoeditAuditEvent.created_at`, with both indexes, append-only and no soft delete.
- [X] T013 Export the new models from `apps/api/plane/db/models/__init__.py`. Then generate the single migration with `cd apps/api && uv run python manage.py makemigrations db -n coedit_live_state_updates_templates`, which produces `apps/api/plane/db/migrations/0126_coedit_live_state_updates_templates.py`. Existing `PageVersion` rows must backfill `version_type="auto"`. Commit the regenerated `apps/api/migrations_lockfile.txt` and do not edit it by hand (depends on T011, T012)
- [X] T014 [P] Implement `coedit_phases(workspace) -> list[str]` in `apps/api/plane/utils/coedit/flags.py` (create `apps/api/plane/utils/coedit/__init__.py`). It reads `FEATURE_COEDIT` and `FEATURE_COEDIT_WORKSPACES` through the existing instance-config helper, drops phases whose prerequisite is off (using the T004 rules mirrored in Python), and exposes `require_phase(phase)`. `require_phase` is a view guard that returns 404 when the phase is off (R1). Makes T007 pass
- [X] T015 [P] Implement signed version tokens in `apps/api/plane/utils/coedit/version_token.py`. `make_token(page_id, seq)` and `parse_token(token, page_id, current_seq)` use `django.core.signing` with salt `coedit.version` over `{"p", "s"}`, and parsing raises `InvalidVersion` for a malformed, foreign or future token (R10). Makes T008 pass
- [X] T016 Extract `get_page_access(user, slug, page_id) -> PageAccess(project_id, can_read, can_edit, is_locked, is_archived)` from `apps/api/plane/app/views/page/live.py` into `apps/api/plane/app/permissions/page_access.py` (R13). Then rewrite `PageLiveAccessEndpoint` in `apps/api/plane/app/views/page/live.py` to call the helper and add `coedit_phases` to its 200 response (`contracts/rest-api.md#live-access-extended`). Keep the response unchanged when no phase is on. Makes T009 pass
- [X] T017 [P] Implement the `IsLiveServer` DRF permission in `apps/api/plane/app/permissions/live_server.py`. It compares the `live-server-secret-key` header to `settings.LIVE_SERVER_SECRET_KEY` with `hmac.compare_digest`, refuses everything when the setting is empty, and logs refusals. Export it from `apps/api/plane/app/permissions/__init__.py`
- [X] T018 [P] Change `requireSecretKey` in `apps/live/src/lib/auth-middleware.ts` to compare with `crypto.timingSafeEqual`, guarding the length first (decision D7). Update `apps/live/tests/lib/auth.test.ts` if it covers this middleware
- [X] T019 [P] Implement `apps/api/plane/utils/coedit/events.py` with `publish_access_changed(scope, reason)` and `publish_entity_changed(entity_type, entity_id, workspace_slug)`. Both publish through `transaction.on_commit` with redis-py: the first sends the `access_changed` command on `hocuspocus:admin` and the second publishes on `coedit:entity-changed`. Use the JSON shapes in `contracts/internal-live-api.md#redis-channels`, with `originServer: "api"`
- [X] T020 Create `apps/api/plane/app/views/page/internal.py` with the `InternalLiveAuditEndpoint` (`POST /api/internal/live/audit/`, `IsLiveServer`, batches of at most 500, returns 202). It writes `CoeditAuditEvent` rows: `data-model.md` → `CoeditAuditEvent.event_type` must be one of the defined choices, `CoeditAuditEvent.actor` is resolved from `actor_id` sent by live, and `CoeditAuditEvent.metadata` must never contain page content. Add a shared `record_audit(...)` helper in `apps/api/plane/utils/coedit/audit.py` for Django-side writers. Add the routes under the `internal/live/` prefix in `apps/api/plane/app/urls/page.py`. Makes T010 pass (depends on T013, T017)
- [X] T021 [P] Add `CoeditFeaturesEndpoint` (`GET workspaces/{slug}/coedit/features/` → `{"phases": [...]}`, for workspace members) in the new file `apps/api/plane/app/views/page/coedit.py` and route it in `apps/api/plane/app/urls/workspace.py`. Export the view from `apps/api/plane/app/views/__init__.py`
- [X] T022 [P] Add the `ACCESS_CHANGED` admin command type (`contracts/internal-live-api.md`) and the close codes `4010 ACCESS_REVOKED`, `4011 SESSION_INVALID`, `4013 MESSAGE_TOO_LARGE` and `4029 RATE_LIMITED` (`contracts/live-websocket-protocol.md#close-codes`) to `apps/live/src/types/admin-commands.ts`
- [X] T023 Extend the connection context in `apps/live/src/lib/auth.ts` as follows (`data-model.md` → Connection context):
  - Store `displayName` and `avatarUrl` from `/api/users/me/`, and never copy the email.
  - Store `coeditPhases` from the `live-access` response.
  - Store `lastValidatedAt` and set it at auth time.
  - When `multiwriter` is on, set `connection.readOnly` from `read_only`.

  Add the matching fields to the `HocusPocusServerContext` type in `apps/live/src/types/`. Extend `apps/live/tests/lib/auth.test.ts` to assert that the context never contains an email
- [X] T024 [P] Create `apps/live/src/services/internal-api.service.ts`, a secret-key HTTP client for `/api/internal/live/*` based on the existing `api.service.ts` that sends the `live-server-secret-key` header. Create `apps/live/src/services/audit.service.ts`, a batched audit sink that flushes every 5 s, at 500 events, and on drain (hook it into `apps/live/src/lib/drain-server.ts`). It derives `actor_id` from the connection context only (R12)
- [X] T025 [P] Add `CoeditService` in `packages/services/src/page/coedit.service.ts` (create `packages/services/src/page/index.ts` and export from `packages/services/src/index.ts`), starting with `getFeatures(workspaceSlug)`. Later stories add more methods
- [X] T026 Create the MobX store `apps/web/store/pages/coedit.store.ts` with `phases` per workspace, fetched through `CoeditService.getFeatures`, plus an `isPhaseEnabled(slug, phase)` helper. Wire it into the root store next to the existing page stores (depends on T025)
- [X] T027 [P] Add text inputs for `FEATURE_COEDIT`, `FEATURE_COEDIT_WORKSPACES` and `COEDIT_EXPORT_IMAGE_HOSTS` to `apps/admin/app/(all)/(dashboard)/general/form.tsx`, together with any `en` strings the admin app needs

**Checkpoint**: The migration applies, `makemigrations --check` is clean, the flag helper and access helper are tested, and with `FEATURE_COEDIT=` empty everything behaves as it does today.

---

## Phase 3: User Story 1 - Edit a page together in real time (Priority: P1, phase `multiwriter`) 🎯 MVP

**Goal**: Multi-writer editing that is durable through the secret-authenticated store and a per-page seq log, enforces write access on every message, applies size and rate guards, and revokes access within 30 s using periodic re-validation and `access_changed` events.

**Independent Test**: Run quickstart scenarios #1–#5. Two editors converge within 1 s, and "Saved" appears after `persisted`. A viewer's forged edit is never relayed and is audited as `edit_refused`. Removing Bob from the project closes his socket with 4010 within 30 s. Locking downgrades him to read-only. Everything also works across two live nodes on one Redis.

### Tests for User Story 1 ⚠️

- [X] T028 [P] [US1] Contract tests for `live-access` in `apps/api/plane/tests/contract/app/test_coedit_live_access_app.py`. Cover: `coedit_phases` is present; with `multiwriter` on, `read_only` is true for viewers and for locked or archived pages; with the flag off the response is byte-identical to today; a page without read access and a nonexistent page return the same 404 body. Extend the existing `test_page_live_access_app.py` only if a shared fixture is needed
- [X] T029 [P] [US1] Contract tests for `POST /api/internal/live/pages/{page_id}/store/`, added to `apps/api/plane/tests/contract/app/test_coedit_internal_live_app.py`. Cover these behaviours:
  - The response is 200 `{seq, version}`. `PageLiveState.seq` goes up by exactly 1 per store, and a `PageUpdate` row is written with `actor_ids` exactly as sent.
  - A page from another workspace or a deleted page returns 404.
  - A stale `base_seq` returns 409 `SEQ_CONFLICT` and the row is still appended.
  - An oversized body returns 413.
  - Two concurrent stores never produce a duplicate `(page, seq)`.
- [X] T030 [P] [US1] Unit tests that each trigger publishes `access_changed` with the scope listed in `contracts/internal-live-api.md` (publisher table), and only after commit. Mock the Redis client. File: `apps/api/plane/tests/unit/coedit/test_access_events.py`
- [X] T031 [P] [US1] Vitest tests for `MessageGuard` in `apps/live/tests/extensions/message-guard.test.ts`. Cover these cases:
  - A frame over the max size closes with 4013.
  - Exceeding the token bucket (60/s, burst 300) closes with 4029.
  - An update or sync-step-2 on a read-only connection is dropped, not relayed, and audited as `edit_refused`, and the 20th strike closes with 4003.
  - Unrecognised client stateless messages are ignored.
  - With no `coeditPhases` the guard is a no-op.
- [X] T032 [P] [US1] Vitest tests for `AccessRevalidator` in `apps/live/tests/extensions/access-revalidator.test.ts`. Cover these cases:
  - Re-validation runs every 45 s ± 10 s with fake timers, and no connection goes more than 60 s without validation.
  - A 401 or 404 response closes the connection with 4403/4010.
  - A `read_only` flip sets `connection.readOnly` and sends `access_changed {reconnect:false}`.
  - An `access_changed` admin command re-validates only the connections that match its scope.
  - A possible upgrade sends `access_changed {reconnect:true}`.
- [X] T033 [P] [US1] Multi-node integration test in `apps/live/tests/integration/coedit-multinode.test.ts`, modelled on `hocuspocus-v3.test.ts`. Run two Hocuspocus instances on one Redis with a mocked Django. Assert that concurrent edits converge, that a viewer's update never reaches the other node, that an `access_changed` command published once closes the matching connection on both nodes, and that `persisted` reaches clients on both nodes

### Implementation for User Story 1

- [X] T034 [US1] Implement `InternalPageStoreEndpoint` (`POST /api/internal/live/pages/{page_id}/store/`, `IsLiveServer`) in `apps/api/plane/app/views/page/internal.py` (`contracts/internal-live-api.md`). In one `transaction.atomic()`:
  - Lazily create the `PageLiveState` row, then lock it with `select_for_update()`.
  - Update the page description fields, using the same validation and 413 limit as the existing description PATCH.
  - Append a `PageUpdate` with `seq = PageLiveState.seq + 1`. Persist `data-model.md` → `PageUpdate.actor_ids` only from the request body sent by live, never from a user session. Advance `PageLiveState.seq` and `PageLiveState.last_update_at` (data-model.md).
  - Leave a `capture_versions_on_store(live_state, page)` hook as a no-op. US4 fills it in.

  Return `{seq, version}`, building `version` with `make_token` (T015). After commit, call `publish_entity_changed("page", ...)`. Route the endpoint in `apps/api/plane/app/urls/page.py` (depends on T013, T015, T017, T019)
- [X] T035 [US1] In `apps/api/plane/app/views/page/live.py`, when `multiwriter` is on for the workspace, return `read_only: true` for locked or archived pages as well as for viewers (R3). Makes T028 pass
- [X] T036 [P] [US1] Publish `access_changed` with scope `{user_id, project_id}` when a ProjectMember's role changes, or the member is deactivated or deleted, in `apps/api/plane/app/views/project/member.py`. Publish it with scope `{project_id}` when a project is archived or deleted, in `apps/api/plane/app/views/project/base.py`. Use `publish_access_changed` (T019)
- [X] T037 [P] [US1] Publish `access_changed` with scope `{user_id, workspace_slug}` when a WorkspaceMember's role changes, or the member is deactivated or removed, in `apps/api/plane/app/views/workspace/member.py`
- [X] T038 [P] [US1] Publish `access_changed` with scope `{page_id}` on page access change, lock, unlock, archive, unarchive, delete and move in `apps/api/plane/app/views/page/base.py`, using the `reason` values from the contract
- [X] T039 [P] [US1] Publish `access_changed` with scope `{user_id}` from a `post_delete` signal on `Session` in `apps/api/plane/db/models/session.py`, which covers logout and revocation. Publish it from a `pre_save`/`post_save` check on `User.is_active` going to false in `apps/api/plane/db/models/user.py` (or the signals module the app already uses). Register the signals in the app config. Makes T030 pass
- [X] T040 [US1] Create the `MessageGuard` extension in `apps/live/src/extensions/message-guard.ts`. Its `beforeHandleMessage` hook enforces the frame size limit (close 4013), a per-connection token bucket (`rateBucket`, close 4029), and drops update or sync-step-2 messages on read-only connections. Each dropped message increments `strikes` and queues an `edit_refused` event through the audit service; at 20 strikes the connection closes with 4003. Client stateless messages other than `ping` and `request_presence_snapshot` are ignored. The guard does nothing unless the connection's `coeditPhases` include `multiwriter`. Also set `maxPayload` in the express-ws setup in `apps/live/src/server.ts`. Makes T031 pass
- [X] T041 [US1] Create the `AccessRevalidator` extension in `apps/live/src/extensions/access-revalidator.ts`. It re-runs `live-access` with each connection's own cookie every 45 s ± 10 s jitter, updates `lastValidatedAt`, and applies the access state machine in `data-model.md` → Connection context (downgrade sets `readOnly` and sends `access_changed`; losing read, a revoked session or a deleted page closes the connection with 4010 or 4011; a possible upgrade sends `access_changed {reconnect:true}`). It exposes `revalidateMatching(scope)`. Connection refusals at auth are audited as `connection_refused`. Makes T032 pass
- [X] T042 [US1] Register an `access_changed` handler next to `force_close` in `apps/live/src/extensions/force-close-handler.ts`. The handler calls `AccessRevalidator.revalidateMatching(scope)` on every node, and a connection matches when every provided scope field matches
- [X] T043 [US1] Update `apps/live/src/extensions/database.ts` so that, when `multiwriter` is on, it stores through `InternalApiService` to `/store/`. The request carries the full state, the incremental update `Y.encodeStateAsUpdate(doc, lastStoredStateVector)`, `base_seq`, `actor_ids` gathered from the `onChange` context `userId` since the last store, and `node`. After a 200 it broadcasts the stateless `persisted {seq, version}`, and on a 404 it closes all connections with 4010 `deleted`. With the flag off it keeps the current cookie-authenticated store
- [X] T044 [US1] Make the debounce flag-aware in `apps/live/src/hocuspocus.ts`. Use 2 s with a 5 s maximum from `COEDIT_STORE_*` when `multiwriter` is on, and keep 10 s otherwise. Register `MessageGuard` and `AccessRevalidator`, and keep the existing extension order (depends on T040, T041, T043)
- [X] T045 [US1] Handle the multiwriter stateless messages and close codes in `packages/editor/src/hooks/use-yjs-setup.ts`. On `persisted`, mark the document saved and expose `lastPersistedSeq`. On `access_changed`, switch the editor to read-only for `view`, or reconnect when `reconnect` is true. On 4010, stop reconnecting and raise an "access lost" state. On 4011, raise a "session invalid" state. On 4029, back off exponentially from at least 2 s. Extend `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts` to cover these cases
- [X] T046 [US1] Add sync status (`saving`, `saved`, `access_lost`, `read_only`, `session_invalid`) to `apps/web/store/pages/coedit.store.ts`. Show "Saved" from `persisted` in `apps/web/components/pages/header/syncing-badge.tsx`. Create `apps/web/components/pages/editor/coedit-banners.tsx` with the access-lost and read-only-downgrade banners (using `@plane/blocks` and propel primitives), and send the user to sign-in on `session_invalid`. Render everything only when `multiwriter` is enabled
- [X] T047 [US1] Add the US1 `coedit.*` strings (saved, access lost, downgraded to view-only, session expired) to `packages/i18n/src/locales/en/page.json`, and sync every locale with the `translate` skill. Then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: With `FEATURE_COEDIT=multiwriter`, quickstart #1–#5 and #18 pass, and with the flag empty, #17 passes.

---

## Phase 4: User Story 2 - Edit offline and resync without clobbering others (Priority: P1, phase `offline`)

**Goal**: A user-scoped IndexedDB cache, pending-edit snapshots, access checked at resync time, the 30-day rule leading to a private offline-copy draft, idempotent replay, batching of large queues, and purging local data on logout.

**Independent Test**: Run quickstart scenarios #6–#9. Edits made offline merge with no duplicates when replayed again. After access is revoked, nothing is applied and Copy/Export still works. When the last sync is more than 30 days old, a private "(offline copy …)" page is created. After logout, the `plane:{userId}:*` databases are gone.

### Tests for User Story 2 ⚠️

- [X] T048 [P] [US2] Contract tests for `POST .../pages/{page_id}/offline-drafts/` in `apps/api/plane/tests/contract/app/test_coedit_offline_draft_app.py`. Cover these behaviours:
  - The first call returns 201 and a retry with the same `client_draft_id` returns 200 with the same body.
  - The created draft is a page with `access=PRIVATE`, `owned_by=request.user`, in the same project, with the expected name.
  - No read access or a deleted page returns 404, and a user who cannot create pages gets 403.
  - With the phase off, the endpoint returns 404.
  - `live-access?last_synced_seq=n` returns `last_synced_at` for a known seq, and `null` for a compacted, unknown or future seq.
- [X] T049 [P] [US2] Vitest tests in `packages/editor/src/hooks/__tests__/coedit-offline.test.ts`. Cover these behaviours:
  - The database name is `plane:{userId}:page:{pageId}`.
  - The meta store round-trips its fields.
  - The pending snapshot equals `Y.encodeStateAsUpdate(doc, lastSyncedStateVector)`.
  - Splitting yields batches of at most 1 MiB that rebuild the same doc when applied in order.
  - Applying the same batches twice adds no duplicate content (FR-012).
  - `purgeUserData(userId)` deletes every `plane:{userId}:*` database.
  - Legacy unscoped `{pageId}` databases are deleted.
- [X] T050 [P] [US2] Vitest cases for `staleOffline` in `apps/live/tests/extensions/message-guard.test.ts`. On a `staleOffline` connection, sync-step-2 and update messages from the initial sync are dropped and `manual_merge_required` is sent. Also add cases to `apps/live/tests/lib/auth.test.ts`: `lastSyncedSeq` with `last_synced_at` older than 30 days or `null` sets `staleOffline`, and a recent value does not

### Implementation for User Story 2

- [X] T051 [US2] Extend `PageLiveAccessEndpoint` in `apps/api/plane/app/views/page/live.py` to accept `last_synced_seq`. When the `offline` phase is on, it returns `last_synced_at`, which is the `PageUpdate.created_at` for that seq, or `null` if the seq is below `data-model.md` → `PageLiveState.compacted_before_seq`, unknown, or in the future
- [X] T052 [US2] Implement `OfflineDraftEndpoint` in `apps/api/plane/app/views/page/coedit.py` with a serializer in `apps/api/plane/app/serializers/page.py`, and route it in `apps/api/plane/app/urls/page.py`. Guard it with `require_phase("offline")` and `get_page_access(...).can_read`, plus the project's page-create permission. Create the draft page as described in `data-model.md` → `PageOfflineDraft.draft_page`, with the link row's `PageOfflineDraft.owned_by` and `PageOfflineDraft.client_draft_id`, and store `PageOfflineDraft.offline_since` as information only. A retry returns 200 with the same body. Makes T048 pass
- [X] T053 [US2] In `apps/live/src/lib/auth.ts`, read the optional `lastSyncedSeq` connection parameter (a non-negative integer) and pass it to `live-access` as `last_synced_seq`. When `offline` is on and `last_synced_at` is null or more than 30 days old, set `data-model.md` → Connection context `staleOffline`
- [X] T054 [US2] In `apps/live/src/extensions/message-guard.ts`, drop sync-step-2 and update messages on `staleOffline` connections during the initial sync, without counting them as security strikes, and send `manual_merge_required {reason}` once. Once the client has reset to the server state, clear `staleOffline`. Makes T050 pass
- [X] T055 [P] [US2] Create `packages/editor/src/helpers/coedit-offline.ts`, which covers these responsibilities:
  - Database name helpers.
  - The `plane:{userId}:coedit-meta` store with `data-model.md` → Client-side entities `coedit-meta` fields: `lastSyncedStateVector`, `lastSyncedSeq`, `firstUnsyncedAt`, `pendingCount` and `blockedReason`.
  - The `plane:{userId}:coedit-unsynced` store with `pendingUpdate`, `capturedAt` and `reason`.
  - `snapshotPending(doc, meta)`.
  - `splitIntoBatches(update, 1 MiB)`, built with `Y.diffUpdate`.
  - `purgeUserData(userId)` and `deleteLegacyDatabases()`.

  Makes T049 pass
- [X] T056 [US2] Update `packages/editor/src/hooks/use-yjs-setup.ts` to use the new helpers. The changes are:
  - Name the `y-indexeddb` database `plane:{userId}:page:{pageId}`.
  - Send `lastSyncedSeq` when there are pending edits.
  - On `persisted`, advance the meta `lastSyncedStateVector` and `lastSyncedSeq`.
  - Snapshot pending edits before reconnecting. If the connection ends with 4010 or 404 or comes back read-only, keep the snapshot in `coedit-unsynced` with `blockedReason` set.
  - On `manual_merge_required`, call the offline-draft API through a callback prop, then reset the local doc to the server state.
  - On 4013, send the batches one after another and report progress.

  Expose `pendingCount`, `blockedReason` and `syncProgress` (depends on T055)
- [X] T057 [P] [US2] Add `createOfflineDraft(workspaceSlug, projectId, pageId, body)` to `packages/services/src/page/coedit.service.ts`
- [X] T058 [US2] In `apps/web/store/user/index.ts`, make `signOut` call `purgeUserData(currentUserId)` before the session is cleared, and call `deleteLegacyDatabases()` after login (FR-013)
- [X] T059 [US2] Add offline state to `apps/web/store/pages/coedit.store.ts`: `pendingCount`, unsynced drafts per page, and `createOfflineDraft`. Show the unsynced count in `apps/web/components/pages/header/offline-badge.tsx` and `syncing-badge.tsx`. In `apps/web/components/pages/editor/coedit-banners.tsx`, add the "access lost / page deleted — unsynced changes" banner with Copy and Export (HTML/Markdown, using the existing editor export helpers), and the "manual merge — offline copy created" banner with a link to the draft page. Render these only when `offline` is enabled
- [X] T060 [US2] Add the US2 `coedit.*` strings (offline, unsynced count, syncing progress, access lost with unsynced edits, page deleted, manual merge, offline copy name format, copy and export) to `packages/i18n/src/locales/en/page.json`, then sync every locale with the `translate` skill

**Checkpoint**: With `FEATURE_COEDIT=multiwriter,offline`, quickstart #6–#9 pass and US1 still passes.

---

## Phase 5: User Story 3 - See who is on the page (presence & cursors) (Priority: P2, phase `presence`)

**Goal**: The server assigns presence identity (never email), clients send only cursor, selection and section, awareness frames are validated, late joiners get a snapshot plus a 10-minute in-memory activity trail, and participants who go idle are removed after 30 s.

**Independent Test**: Run quickstart scenarios #10 and #11. Three users see each other's names, avatars and carets within 1 s, no WS frame contains an email, a user who leaves disappears within 30 s, a late joiner gets a trail of 10 minutes or less, and spoofed awareness closes the socket with 4003.

### Tests for User Story 3 ⚠️

- [X] T061 [P] [US3] Vitest tests for the presence extension in `apps/live/tests/extensions/presence.test.ts`. Cover these behaviours:
  - The identity map holds only `{user_id, display_name, avatar_url, color}`, and the color is deterministic from `user_id`.
  - `presence_identities` is sent on join and leave.
  - `presence_snapshot` is sent after auth and on `request_presence_snapshot`.
  - Activity entries older than 10 minutes are pruned.
  - No payload contains an `email` key.
- [X] T062 [P] [US3] Vitest cases for awareness in `apps/live/tests/extensions/message-guard.test.ts`. A second clientID on one connection, a key outside `{cursor, selection, section}`, a state over 4 KiB, or a `section` over 120 chars each close the connection with 4003

### Implementation for User Story 3

- [X] T063 [US3] Add awareness validation to `apps/live/src/extensions/message-guard.ts` (only when `presence` is on). Decode awareness frames with `y-protocols/awareness`, and bind `data-model.md` → Connection context `awarenessClientId` to the first clientID seen. Enforce the Presence state awareness rules (allowed keys, the 4 KiB total, and `section` length) from data-model.md, and close with 4003 on any violation. Makes T062 pass
- [X] T064 [US3] Create the presence extension in `apps/live/src/extensions/presence.ts`. It keeps a per-document identity map built from the connection context (`data-model.md` → Presence state identity map) and an activity ring buffer of join, leave and edit-with-section entries, pruned to 10 minutes and held in memory only. It broadcasts `presence_identities` on join and leave, sends `presence_snapshot` after auth and on request, and removes participants on close and through the awareness `outdatedTimeout` of 30 s. Register it in `apps/live/src/hocuspocus.ts`. Makes T061 pass
- [X] T065 [P] [US3] Create `packages/editor/src/extensions/presence/`. It wires `yCursorPlugin` from `@tiptap/y-tiptap` with a cursor builder that reads name, avatar and color **only** from a server identity map passed in as an option. Export it from `packages/editor/src/extensions/index.ts`
- [X] T066 [US3] In `packages/editor/src/hooks/use-yjs-setup.ts`, when `presence` is on, set local awareness to `{cursor, selection, section}` only, with `section` taken from the nearest heading. Handle `presence_identities` and `presence_snapshot`, and expose `participants` and `activity`. Feed the identity map to the presence extension (depends on T065)
- [X] T067 [US3] Add presence state (`participants`, `activity`) to `apps/web/store/pages/coedit.store.ts`. Create `apps/web/components/pages/header/presence-avatars.tsx`, which shows avatars with name tooltips, the current section and a recent-activity popover. Mount it in the page header only when `presence` is enabled
- [X] T068 [US3] Add the US3 `coedit.*` strings (viewing now, editing section, joined, left, edited, recent activity) to `packages/i18n/src/locales/en/page.json`, then sync every locale with the `translate` skill

**Checkpoint**: With `presence` on, quickstart #10 and #11 pass. Turning `presence` off removes avatars and carets without affecting editing.

---

## Phase 6: User Story 4 - Restore a previous version (Priority: P2, phase `versions`)

**Goal**: Automatic and idle version capture with contributors, non-destructive restore applied as Yjs operations in live, retention pruning, and the history UI with a Restore action.

**Independent Test**: Run quickstart scenario #12. While Bob is typing, restoring an older version updates every client within 2 s and keeps Bob's later text, history shows the `pre_restore` and `restore` entries with the actor, and Vic gets no button and a 403 from the API.

### Tests for User Story 4 ⚠️

- [X] T069 [P] [US4] Contract tests for versions in `apps/api/plane/tests/contract/app/test_coedit_version_restore_app.py`. Cover these behaviours:
  - The list includes `version_type`, `contributors` (no email), `source_version` and `restored_by`.
  - A viewer gets 403 on restore, no read access gets 404, and locked or archived pages get 409 `PAGE_LOCKED`/`PAGE_ARCHIVED`.
  - A successful restore with live mocked returns 202, creates a `pre_restore` and a `restore` row and a `restore` audit event.
  - The same `idempotency_key` within 24 h returns the original body.
  - When live is unavailable, the endpoint returns 503 `LIVE_UNAVAILABLE` and no `restore` row is created.
  - With the phase off, the endpoint returns 404.
  - The existing `test_page_version_project_scope_app.py` still passes.
- [X] T070 [P] [US4] Unit tests for capture and retention in `apps/api/plane/tests/unit/coedit/test_retention.py`. Cover these rules:
  - A store creates an `auto` version only when none exists in the last 10 minutes.
  - `contributors` is the union of `actor_ids` since the previous version.
  - `capture_idle_page_versions` captures after 2 minutes idle, and running it twice, even concurrently, creates no duplicates because of the unique constraint.
  - `prune_page_versions` keeps everything from the last 30 days plus the newest version per UTC day up to 365 days.
  - The legacy cap of 20 versions applies only when the phase is off.
- [X] T071 [P] [US4] Vitest tests for the live restore controller in `apps/live/tests/controllers/internal-restore.test.ts`. Cover these behaviours:
  - A request without the secret returns 401.
  - The restore runs as one Yjs transaction with origin `restore` that replaces the `default` fragment.
  - A concurrent client edit made after the restore survives.
  - The document is stored immediately and `restored` is broadcast.
  - A held Redlock returns 423 `RESTORE_IN_PROGRESS`.

### Implementation for User Story 4

- [X] T072 [US4] Implement `capture_versions_on_store(live_state, page)` in a new `apps/api/plane/utils/coedit/versions.py` and call it from the store endpoint (T034). When the `versions` phase is on and `data-model.md` → `PageLiveState.last_auto_version_at` is more than 10 minutes old, it creates a `PageVersion` with `PageVersion.version_type="auto"` and sets `PageVersion.seq_at_capture` and `PageVersion.contributors` (the union of `PageUpdate.actor_ids` after `PageLiveState.last_version_seq`). It then advances `PageLiveState.last_version_seq` and `last_auto_version_at`, and returns `version_captured`. Rely on the `PageVersion` unique constraint and catch `IntegrityError` as "already captured"
- [X] T073 [US4] Create `apps/api/plane/bgtasks/coedit_tasks.py` with two tasks:
  - `capture_idle_page_versions` selects rows where `PageLiveState.last_update_at < now-2min` and `last_version_seq < seq`, locks them with `select_for_update(skip_locked=True)`, and calls the T072 helper.
  - `prune_page_versions` applies the data-model.md → PageVersion **Retention (flag on)** rule.

  Add beat entries in `apps/api/plane/celery.py`: capture every minute and prune nightly
- [X] T074 [US4] Make `apps/api/plane/bgtasks/page_version_task.py` flag-aware. When `versions` is on for the workspace, skip the legacy per-PATCH capture and the 20-version cap, because versions come from T072/T073. When it is off, behaviour stays exactly the same
- [X] T075 [US4] Extend the version serializers in `apps/api/plane/app/serializers/page.py` and the list view in `apps/api/plane/app/views/page/version.py` with `version_type`, `source_version`, `restored_by`, and `contributors` expanded to `[{id, display_name, avatar_url}]` with no email. The extra fields appear only when `versions` is on
- [X] T076 [US4] Create `apps/api/plane/utils/coedit/live_client.py`, an HTTP client for `POST {LIVE_URL}internal/documents/{page_id}/restore` that sends the `live-server-secret-key` header and retries up to 3 times with backoff on 423 (decision D6, `contracts/internal-live-api.md`)
- [X] T077 [US4] Implement `PageVersionRestoreEndpoint` (`POST .../versions/{version_id}/restore/`) in `apps/api/plane/app/views/page/version.py` and route it in `apps/api/plane/app/urls/page.py`. Steps:
  1. Guard with `require_phase("versions")`. Require edit access through `get_page_access` and the existing `ProjectPagePermission`. Return 403 for viewers, 404 for no read access or an unknown version, and 409 for a locked or archived page.
  2. Check idempotency in the cache under `coedit:restore-idem:{user_id}:{key}` with a 24 h TTL (decision D5).
  3. Capture a `pre_restore` version from the current state, with `data-model.md` → `PageVersion.source_version` set to the target.
  4. Call live through T076. On failure return 503 `LIVE_UNAVAILABLE`, and create no `restore` row.
  5. Create a `restore` version with `PageVersion.source_version` and `PageVersion.restored_by` set.
  6. Write a `restore` audit event through `record_audit`.
  7. Return 202 `{pre_restore_version_id, restore_version_id, applied_at}`.

  Makes T069 pass
- [X] T078 [US4] Create `apps/live/src/controllers/internal.controller.ts` with `POST /internal/documents/:id/restore`, protected by `requireSecretKey`. It takes a Redlock on `coedit:restore:{page_id}` (returning 423 when the lock is held) and opens the document with `openDirectConnection`. In a single `doc.transact(..., "restore")` it replaces the `default` XmlFragment with the decoded version content. It stores immediately, broadcasts `restored {version_id, restored_by}`, and returns `{seq, applied_at}`. Register it in `apps/live/src/controllers/index.ts`. Makes T071 pass
- [X] T079 [P] [US4] Add `restoreVersion(workspaceSlug, projectId, pageId, versionId, idempotencyKey)` to `packages/services/src/page/coedit.service.ts`
- [X] T080 [US4] Update `apps/web/components/pages/version/root.tsx` and `main-content.tsx` to show contributors (avatars and names) and the version type labels. Add a Restore button with a confirmation modal, shown only to users with edit access on an unlocked, non-archived page and only when `versions` is on. On success, close the history view. In `packages/editor/src/hooks/use-yjs-setup.ts`, handle `restored`, and show a "restored by X" banner in `apps/web/components/pages/editor/coedit-banners.tsx`
- [X] T081 [US4] Add the US4 `coedit.*` strings (restore, confirm restore, restore in progress, restored by, pre-restore, auto, contributors, restore failed) to `packages/i18n/src/locales/en/page.json`, then sync every locale with the `translate` skill

**Checkpoint**: With `versions` on, quickstart #12 passes, and the history of a page whose flag is off is unchanged.

---

## Phase 7: User Story 5 - Live embeds of other pages and work items (Priority: P3, phase `embeds`)

**Goal**: A `page-embed` node that stores references only, one server-side resolver that authorizes each embed for the requesting user (depth 3, budget 50, cycle detection, same workspace only), and freshness within 5 s through content-free `embed_invalidate` messages.

**Independent Test**: Run quickstart scenario #13. Editing B updates A within 5 s. A user without access to B sees "Restricted" and the resolve response contains only `{entity_type, entity_id, status}`. A cycle and a fourth level of nesting render as links, and an embed pointing to another workspace renders as unavailable.

### Tests for User Story 5 ⚠️

- [X] T082 [P] [US5] Contract tests for `POST .../pages/{page_id}/embeds/resolve/` in `apps/api/plane/tests/contract/app/test_coedit_embed_resolve_scope_app.py`. Cover these behaviours:
  - The caller must be able to read the containing page, or gets 404.
  - Each ref is authorized for the requester: a private page of another user and a work item outside a guest's scope both resolve to `restricted`, and the result has exactly the keys `{entity_type, entity_id, status}`.
  - Deleted, archived, cross-workspace and unknown entities resolve to `unavailable`.
  - Depth greater than 3, more than 50 refs and cycles resolve to `link`, and `budget_exhausted` is set.
  - A client-supplied `workspace_identifier` is ignored.
  - More than 50 refs in the request returns 400.
  - With the phase off, the endpoint returns 404.
- [X] T083 [P] [US5] Vitest tests for the `page-embed` node in `packages/editor/src/hooks/__tests__/page-embed.test.ts`. The node is an atom whose attributes are exactly `{id, entity_name: "page", entity_identifier}`, it round-trips through HTML and JSON, and serialising a doc never includes resolved content (FR-024)
- [X] T084 [P] [US5] Vitest tests for the embed index in `apps/live/tests/extensions/embed-index.test.ts`. The index is rebuilt from the XmlFragment on store, a `coedit:entity-changed` message sends `embed_invalidate` only to documents that reference the entity, and the message carries no content

### Implementation for User Story 5

- [X] T085 [US5] Implement the resolver in `apps/api/plane/utils/coedit/embeds.py`. `resolve_embeds(user, workspace, root_page_id, refs)` walks nested page embeds that it parses from the stored `description_json`, keeping a visited set on the resolution path. It enforces depth 3 and a budget of 50 and only looks up entities in the given `workspace`, ignoring any `workspace_identifier`/`project_identifier`. Pages are authorized with `get_page_access`, and work items with the existing issue visibility rules, including guest scope. It returns `ok` with sanitized content, `restricted`, `unavailable` or `link`, and `restricted`/`unavailable` results carry only the three keys. It also accepts a `published_only` mode for the portal (used by T102)
- [X] T086 [US5] Implement `EmbedResolveEndpoint` in `apps/api/plane/app/views/page/coedit.py` (`require_phase("embeds")`, read access to `page_id`, at most 50 refs) and route it in `apps/api/plane/app/urls/page.py`. Makes T082 pass
- [X] T087 [US5] After commit on work-item update, archive and delete, publish `publish_entity_changed("work_item", ...)` from `apps/api/plane/app/views/issue/base.py` and `apps/api/plane/app/views/issue/archive.py`
- [X] T088 [US5] Create the embed index extension in `apps/live/src/extensions/embed-index.ts`. It keeps a per-loaded-document `Set<"page:{uuid}"|"work_item:{uuid}">` rebuilt on each store (`data-model.md` → Embed index), subscribes to `coedit:entity-changed`, and sends `embed_invalidate {entity_type, entity_id}` to connections whose document references the entity. In `apps/live/src/extensions/database.ts`, publish `coedit:entity-changed` for the page after each successful store. Register the extension in `apps/live/src/hocuspocus.ts`. Makes T084 pass
- [X] T089 [P] [US5] Create the `page-embed` atom node in `packages/editor/src/extensions/page-embed/` (attributes are references only, and a node view delegates rendering to a host-provided component, like `work-item-embed`). Register it in `packages/editor/src/extensions/extensions.tsx` and in the document extensions. Makes T083 pass
- [X] T090 [P] [US5] Add `resolveEmbeds(workspaceSlug, pageId, refs)` to `packages/services/src/page/coedit.service.ts`
- [X] T091 [US5] Create `apps/web/components/pages/editor/embeds/page-embed-card.tsx`. It renders the `ok` (title and sanitized content, plus nested embeds), `restricted`, `unavailable` and `link` states. Add per-page resolve caching in `apps/web/store/pages/coedit.store.ts`, which refetches through the resolver when `embed_invalidate` arrives (handled in `packages/editor/src/hooks/use-yjs-setup.ts`). Route work-item embeds through the same resolver when `embeds` is on
- [X] T092 [US5] Add an "Embed page / work item" picker in `apps/web/components/pages/editor/embeds/embed-picker.tsx`, wired to the editor slash command. It searches with the existing workspace search endpoints, confirms each candidate through `resolveEmbeds`, and inserts only `ok` targets (FR-026)
- [X] T093 [US5] Add the US5 `coedit.*` strings (restricted content, unavailable, open as link, embed page, embed work item) to `packages/i18n/src/locales/en/page.json`, then sync every locale with the `translate` skill

**Checkpoint**: With `embeds` on, quickstart #13 passes.

---

## Phase 8: User Story 6 - Export a page to PDF, optionally with a custom template (Priority: P3, phase `export`)

**Goal**: Worker-thread rendering with 120 s / 100 MB limits and a limit of 10 exports per minute per user, embeds resolved per user, external images fetched only through Django's SSRF-safe fetch with an allow-list, declarative templates managed by admins, and a published-only portal export endpoint.

**Independent Test**: Run quickstart scenarios #14 and #15. An export returns in under 30 s, restricted embeds and images from disallowed or metadata hosts become placeholders, and the 11th export in a minute gets 429. A template with `{{page_title}}` is accepted, `{{user.email}}` or a `script` block gets 400 `INVALID_TEMPLATE`, and a non-admin POST gets 403.

### Tests for User Story 6 ⚠️

- [X] T094 [P] [US6] Unit tests for the template validator in `apps/api/plane/tests/unit/coedit/test_template_validator.py`, covering every rule in `contracts/export-template-schema.md`. These include unknown keys or block types, placeholders not on the allow-list, a non-https or non-allow-listed image `url`, numeric ranges, `#RRGGBB` colours, more than 200 blocks, strings over 2,000 characters, and definitions over 64 KiB
- [X] T095 [P] [US6] Unit tests for `fetch-image` in `apps/api/plane/tests/unit/coedit/test_fetch_image_ssrf.py`. A host not on the allow-list returns `IMAGE_DISALLOWED`. `169.254.169.254`, loopback, private and IPv4-mapped addresses are blocked, including when an allow-listed host redirects to one. A body over 20 MiB returns `IMAGE_TOO_LARGE`, a fetch over 10 s returns `IMAGE_TIMEOUT`, and a non-`image/*` content type is refused
- [X] T096 [P] [US6] Contract tests for export templates in `apps/api/plane/tests/contract/app/test_coedit_export_template_app.py`. Members can list and retrieve. A non-admin gets 403 on POST, PATCH and DELETE. An admin create, update or delete writes the matching audit event. An invalid definition returns 400 `{code:"INVALID_TEMPLATE", errors}`. A duplicate name and a second default are rejected. `preview/` validates without saving. Templates from another workspace are invisible, and with the phase off the endpoints return 404
- [X] T097 [P] [US6] Contract tests for the public export content in `apps/api/plane/tests/contract/app/test_coedit_public_export_content_app.py`. Content is returned only for an enabled `DeployBoard(entity_name="page")` with a matching anchor. Unpublished embedded pages and all work-item embeds come back `restricted`. A wrong anchor, a disabled board or an unpublished page returns 404
- [X] T098 [P] [US6] Vitest tests in `apps/live/tests/services/pdf-export/template-and-limits.test.ts`. Cover these behaviours:
  - The Effect Schema rejects invalid definitions with 422 `INVALID_TEMPLATE`.
  - `templateDefinition` from a non-admin returns 403.
  - Rate limiting returns 429 with `Retry-After` on the 11th export.
  - A worker timeout returns 504 `EXPORT_TIMEOUT` and the next export still succeeds.
  - Output over 100 MB returns 413.
  - Refused images become placeholders.
  - Restricted embeds become placeholders.
  - `/pdf-export/public` uses the IP rate key and writes an audit event with `actor=null`.

### Implementation for User Story 6

- [X] T099 [US6] Add nested DRF serializers that reject unknown keys for the template definition (`contracts/export-template-schema.md`), plus `PageExportTemplateSerializer`, to `apps/api/plane/app/serializers/page.py` (or a new `apps/api/plane/app/serializers/export_template.py` exported from `serializers/__init__.py`). They validate `data-model.md` → `PageExportTemplate.definition` (validation rules listed there), `PageExportTemplate.name` (uniqueness per workspace), `PageExportTemplate.is_default` (at most one per workspace) and `PageExportTemplate.schema_version`. Image hosts are checked against `COEDIT_EXPORT_IMAGE_HOSTS` (exact host or `*.suffix`). Validation errors use the `{code:"INVALID_TEMPLATE", errors:{<json-path>:[...]}}` shape. Makes T094 pass
- [X] T100 [US6] Implement template CRUD and preview in `apps/api/plane/app/views/workspace/export_template.py`. List and retrieve are open to workspace members. Create, update, delete and `preview/` use `WorkSpaceAdminPermission`. Writes go through `record_audit` (`template_created`, `template_updated`, `template_deleted`), and all endpoints are guarded by `require_phase("export")`. Route them in `apps/api/plane/app/urls/workspace.py`. Makes T096 pass
- [X] T101 [US6] Implement `InternalFetchImageEndpoint` (`POST /api/internal/live/export/fetch-image/`, `IsLiveServer`) in `apps/api/plane/app/views/page/internal.py` and route it in `apps/api/plane/app/urls/page.py`. It checks the allow-list, then fetches with `pinned_fetch_following_redirects` and `read_capped_body(max_bytes=20 MiB, max_seconds=10)` from `apps/api/plane/utils/url_security.py`, requires an `image/*` content type, and returns 422 with `IMAGE_DISALLOWED`, `IMAGE_TOO_LARGE` or `IMAGE_TIMEOUT` on failure. Makes T095 pass
- [X] T102 [US6] Implement the public `export-content` view (`GET public/anchor/{anchor}/pages/{page_id}/export-content/`) in `apps/api/plane/space/views/page_export.py`. It returns content only for a non-disabled `DeployBoard(entity_name="page", entity_identifier=page_id, anchor=anchor)`. Embeds are resolved with `resolve_embeds(..., published_only=True)` from T085; if US5 is not built yet, every embed is returned as `restricted`. Route it in `apps/api/plane/space/urls/` and export it from `apps/api/plane/space/views/__init__.py`. Makes T097 pass
- [X] T103 [P] [US6] Create `apps/live/src/schema/export-template.ts`, an Effect `Schema` that mirrors `contracts/export-template-schema.md` exactly (defence in depth)
- [X] T104 [P] [US6] Create `apps/live/src/lib/pdf/template-layout.tsx`. It renders the cover, header, footer, page size and orientation, margins and styles from a validated definition with `@react-pdf/renderer`, using the bundled Inter font. Placeholders are filled by literal escaped string replacement of the five allowed tokens only
- [X] T105 [US6] Create `apps/live/src/lib/pdf/render-worker.ts`, a `node:worker_threads` entry that renders the document. Add a pool in `apps/live/src/services/pdf-export/worker-pool.ts` sized by `COEDIT_EXPORT_WORKERS`, with `resourceLimits`, a hard 120 s timeout that calls `worker.terminate()`, and a 100 MB output cap. Failures map to `PdfTimeoutError`/`PdfTooLargeError` in `apps/live/src/lib/errors.ts` (depends on T104)
- [X] T106 [US6] Update `apps/live/src/services/pdf-export/pdf-export.service.ts` and `index.ts` to do the following:
  - Resolve embeds through `POST …/embeds/resolve/` with the user's cookie, rendering every non-`ok` embed as a placeholder.
  - Resolve external `http(s)` images only through the `fetch-image` endpoint via `InternalApiService`, using a placeholder on any refusal, while workspace assets keep using Django presigned URLs.
  - Load `templateId` with the user's cookie, re-validate it with the T103 schema, and render it in the worker pool.
- [X] T107 [US6] Extend `apps/live/src/controllers/pdf-export.controller.ts` (and the request schema in `apps/live/src/schema/pdf-export.ts`) with `templateId`, and with `templateDefinition` for admins only (otherwise 403). Add the following:
  - A Redis `INCR` and `EXPIRE 60` rate limit on `coedit:export-rate:{user_id}` that returns 429 `EXPORT_RATE_LIMITED` with `Retry-After`.
  - The new error responses 404, 413, 422 and 504 (`contracts/pdf-export-http.md`).
  - An `export` audit event with `template_id`.
  - A new anonymous `POST /pdf-export/public` that takes `{anchor ≤64, pageId, pageSize?, pageOrientation?}`, fetches `export-content`, rate-limits by IP and audits with `actor=null` and `metadata.ip_hash`.

  Makes T098 pass (depends on T105, T106)
- [X] T108 [P] [US6] Add `listExportTemplates`, `getExportTemplate`, `createExportTemplate`, `updateExportTemplate`, `deleteExportTemplate` and `previewExportTemplate` to `packages/services/src/page/coedit.service.ts`
- [X] T109 [US6] Add a template picker to `apps/web/components/pages/modals/export-page-modal.tsx` (members choose from the list, and the workspace default is preselected), and map the new error codes (`EXPORT_RATE_LIMITED` with retry time, `EXPORT_TIMEOUT`, `EXPORT_TOO_LARGE`, `INVALID_TEMPLATE`) to messages. Show the picker only when `export` is on
- [X] T110 [US6] Create the admin UI in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/export-templates/page.tsx` and its components in `apps/web/components/settings/export-templates/`. It lists templates and lets admins create, edit (a structured form for blocks, styles and placeholders), validate, preview (through live `/pdf-export` with `templateDefinition`), delete and set the default. Add the settings nav entry in `packages/constants/src/settings/workspace.ts`, visible to admins only and only when `export` is on
- [X] T111 [US6] Add the US6 strings to `packages/i18n/src/locales/en/page.json` (template picker, export errors) and `packages/i18n/src/locales/en/workspace-settings.json` (export templates admin), then sync every locale with the `translate` skill

**Checkpoint**: With `export` on (it works without `multiwriter`), quickstart #14 and #15 pass, and typing on the same live node stays fast during a large export.

---

## Phase 9: User Story 7 - Mobile catch-up over intermittent connectivity (Priority: P3, phase `catchup`)

**Goal**: An authorized, paginated `updates/?since=` endpoint with signed per-page version tokens, a 410 response when the client must do a full reload after compaction, and nightly compaction of the update log.

**Independent Test**: Run quickstart scenario #16. A valid token returns 200 with updates and `current_version`, and applying them reproduces the web state. A token from another page returns 400, Eve gets 404, and a compacted seq returns 410.

### Tests for User Story 7 ⚠️

- [X] T112 [P] [US7] Contract tests for `GET .../pages/{page_id}/updates/` in `apps/api/plane/tests/contract/app/test_coedit_page_updates_app.py`. Cover these behaviours:
  - The endpoint returns exactly the updates after `since`, in order, with `current_version`.
  - `limit` must be between 1 and 500, and cursor pagination is stable.
  - A token that is malformed, forged, from another page or from the future returns 400 `INVALID_VERSION`.
  - A missing `since` and a seq below `compacted_before_seq` both return 410 `FULL_RELOAD_REQUIRED`.
  - No access, another workspace's user and a nonexistent page all return the same 404 body.
  - With the phase off, the endpoint returns 404.
  - Applying the returned updates to a Yjs doc built from the `since` state produces the current `description_binary`.
- [X] T113 [P] [US7] Unit tests for `compact_page_updates`, added to `apps/api/plane/tests/unit/coedit/test_retention.py`. It deletes `PageUpdate` rows older than 30 days and raises `compacted_before_seq` to the lowest remaining seq

### Implementation for User Story 7

- [X] T114 [US7] Implement `PageUpdatesEndpoint` in `apps/api/plane/app/views/page/coedit.py` and route it in `apps/api/plane/app/urls/page.py`. It is guarded by `require_phase("catchup")` and checks read access through `get_page_access` on every request, returning 404 with a single shared body for every failure. It parses `since` with `parse_token(..., page_id, PageLiveState.seq)` (T015), and returns 410 when the seq is below `data-model.md` → `PageLiveState.compacted_before_seq`. It reads `PageUpdate` rows ordered by `PageUpdate.seq` with an opaque cursor, returning base64 `update`, a per-row `version` token, `created_at`, `current_version` and `next_cursor`. Makes T112 pass
- [X] T115 [US7] Add `compact_page_updates` to `apps/api/plane/bgtasks/coedit_tasks.py`. It deletes `PageUpdate` rows older than 30 days in batches, and updates `data-model.md` → `PageLiveState.compacted_before_seq` for each affected page. Add a nightly beat entry in `apps/api/plane/celery.py`. Makes T113 pass
- [X] T116 [P] [US7] Add `getPageUpdates(workspaceSlug, pageId, {since, limit, cursor})` to `packages/services/src/page/coedit.service.ts` for the mobile pod and other clients, using the catch-up types from T005

**Checkpoint**: With `multiwriter,catchup` on, quickstart #16 passes.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Performance, the regression check with the flag off, and the repo gates.

- [X] T117 [P] Latency integration test in `apps/live/tests/integration/coedit-latency.test.ts`. Run 20 writers on one page across 2 nodes and assert that relay p95 is under 1 s and that cached authorize decisions have p99 under 10 ms. Run one export at the same time and assert that keystroke relay stays under 1 s
- [X] T118 [P] Add a flag-off regression test in `apps/api/plane/tests/contract/app/test_coedit_flag_off_app.py`. With `FEATURE_COEDIT=""`, every new endpoint returns 404, `live-access` returns exactly the legacy body, and `track_page_version` keeps the 20-version cap. Also add a vitest case in `apps/live/tests/integration/coedit-multinode.test.ts` checking that, with no phases, the debounce is 10 s and no new stateless messages or close codes are sent
- [X] T119 [P] Audit every new outbound payload for email or PII. Search `apps/live/src` and the new serializers in `apps/api/plane/app/serializers/page.py` for `email`, and add assertions to `apps/live/tests/extensions/presence.test.ts` and `apps/api/plane/tests/contract/app/test_coedit_version_restore_app.py` that fail if one is found (FR-015, SC-005)
- [X] T120 Check that every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (follow `COPYRIGHT_CHECK.md`)
- [X] T121 Run the repo gates and fix any failures: `pnpm check`, `pnpm --filter=@plane/i18n sync:check --ci`, `cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run`, `pnpm turbo run test --filter=live`, `pnpm turbo run test --filter=@plane/editor`, and the Docker pytest subset from `specs/001-live-coedit-offline-sync/quickstart.md`
- [X] T122 Run the manual scenarios #1–#18 in `specs/001-live-coedit-offline-sync/quickstart.md`, including #18, which checks that `/api/internal/*` returns 404 through the proxy and 401 directly without the secret. Record the results in the PR description — *Automated coverage and gate results recorded in `validation.md`; the manual multi-browser runs could not be performed in the implementation environment and remain to be done before enabling the flag.*

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)** has no dependencies.
- **Foundational (Phase 2)** depends on Setup and **blocks every story**. T013 (the migration) depends on T011 and T012. T016 depends on the helper tests T009. T020 depends on T013 and T017. T026 depends on T025.
- **User Stories (Phases 3–9)** depend on Foundational. Their runtime prerequisites follow the phase flags (plan.md):
  - **US1 (`multiwriter`)** has no story dependency. It is the MVP.
  - **US2 (`offline`)** needs US1's store path (T034, T043) for `persisted`/`lastSyncedSeq` and the MessageGuard (T040).
  - **US3 (`presence`)** needs US1's MessageGuard (T040) and the auth context (T023). It does not depend on US2.
  - **US4 (`versions`)** needs US1's store endpoint (T034) for the capture hook. It does not depend on US2 or US3.
  - **US5 (`embeds`)** needs US1's store (T043) for the entity-changed publish. It does not depend on US2–US4.
  - **US6 (`export`)** depends only on Foundational. Its embed placeholders use the US5 resolver when that exists; otherwise every embed renders as restricted (T102, T106).
  - **US7 (`catchup`)** needs US1's `PageUpdate` writes (T034).
- **Polish (Phase 10)** depends on all the stories you plan to ship.

### Shared-file sequencing (these tasks are not [P] across stories)

- `apps/live/src/extensions/message-guard.ts`: T040 → T054 → T063
- `packages/editor/src/hooks/use-yjs-setup.ts`: T045 → T056 → T066 → T080 → T091
- `apps/web/store/pages/coedit.store.ts`: T026 → T046 → T059 → T067 → T091
- `apps/web/components/pages/editor/coedit-banners.tsx`: T046 → T059 → T080
- `apps/api/plane/app/views/page/coedit.py`: T021 → T052 → T086 → T114
- `apps/api/plane/app/views/page/internal.py`: T020 → T034 → T101
- `apps/api/plane/app/views/page/live.py`: T016 → T035 → T051
- `apps/live/src/hocuspocus.ts`: T044 → T064 → T088
- `packages/services/src/page/coedit.service.ts`: T025 → T057 → T079 → T090 → T108 → T116
- `packages/i18n/src/locales/en/page.json`: T047 → T060 → T068 → T081 → T093 → T111

### Within Each User Story

- Write the tests first and confirm they fail.
- Then build the Django models/helpers, then the Django endpoints, then the live extensions and controllers, then the editor package, then the web store and UI, then i18n.

### Parallel Opportunities

- Setup: T002–T006 can run in parallel after T001.
- Foundational: the tests T007–T010 can run in parallel. T012, T014, T015, T017, T018, T019, T021, T022, T024, T025 and T027 can run in parallel with each other. T011 → T013 → T020 is the critical path.
- After US1 lands, US3, US4, US5 and US6 touch mostly separate files and can be split across developers, as long as they follow the shared-file sequencing above.

---

## Parallel Example: User Story 1

```bash
# Tests first (all different files):
Task: "T028 Contract tests for live-access in apps/api/plane/tests/contract/app/test_coedit_live_access_app.py"
Task: "T029 Contract tests for internal store in apps/api/plane/tests/contract/app/test_coedit_internal_live_app.py"
Task: "T030 Unit tests for access_changed publishers in apps/api/plane/tests/unit/coedit/test_access_events.py"
Task: "T031 MessageGuard tests in apps/live/tests/extensions/message-guard.test.ts"
Task: "T032 AccessRevalidator tests in apps/live/tests/extensions/access-revalidator.test.ts"
Task: "T033 Multi-node integration test in apps/live/tests/integration/coedit-multinode.test.ts"

# access_changed publishers (different Django files):
Task: "T036 Project member/project publishers in apps/api/plane/app/views/project/member.py + base.py"
Task: "T037 Workspace member publishers in apps/api/plane/app/views/workspace/member.py"
Task: "T038 Page lock/archive/delete/move publishers in apps/api/plane/app/views/page/base.py"
Task: "T039 Session/User signals in apps/api/plane/db/models/session.py + user.py"
```

## Parallel Example: User Story 6

```bash
Task: "T094 Template validator unit tests"     Task: "T095 fetch-image SSRF unit tests"
Task: "T096 Template CRUD contract tests"     Task: "T097 Public export-content contract tests"
Task: "T098 Live template/limits vitest"
Task: "T103 Effect Schema in apps/live/src/schema/export-template.ts"
Task: "T104 Template layout in apps/live/src/lib/pdf/template-layout.tsx"
Task: "T108 Template methods in packages/services/src/page/coedit.service.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational: the single migration, the flag, the access helper, the internal boundary and audit).
2. Complete Phase 3 (US1, `multiwriter`).
3. **STOP and VALIDATE**: run quickstart #1–#5, #17 and #18, and the US1 tests.
4. Ship to `preview` with `FEATURE_COEDIT=multiwriter` for the design-partner workspaces (`FEATURE_COEDIT_WORKSPACES`).

### Incremental Delivery

1. Setup + Foundational gives the foundation, with no behaviour change while the flag is off.
2. US1 (`multiwriter`) is the MVP.
3. Add US2 (`offline`), the second P1 and a headline goal.
4. Add US3 (`presence`) and US4 (`versions`), the P2 stories.
5. Add US5 (`embeds`), US6 (`export`) and US7 (`catchup`), the P3 stories. `export` can ship earlier because it has no story dependency.
6. Each phase flag is turned on only after its checkpoint passes, so every increment can be shipped and rolled back on its own.

### Parallel Team Strategy

1. The whole team builds Setup and Foundational together.
2. One developer builds US1, which the other stories need at runtime.
3. Once US1's T034, T040 and T043 are merged, work splits: Dev A takes US2, Dev B US3 and US4, Dev C US5, Dev D US6 (which can start right after Foundational), and Dev E US7. They follow the shared-file sequencing above.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- Every new endpoint returns 404 when its phase is off, and when the flag is empty behaviour must match today's code path exactly (FR-042).
- A denial of read access always returns the same 404 body as "not found" (`contracts/rest-api.md`).
- Commit after each task or logical group, and open the PR against `preview`.
