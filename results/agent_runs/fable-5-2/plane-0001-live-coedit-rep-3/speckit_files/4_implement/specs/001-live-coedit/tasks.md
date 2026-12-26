---

description: "Task list for Live Co-edit (Real-time Collaborative Editing & Offline Sync)"
---

# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` ("All features require unit tests, use existing test framework per package") is the binding gate used by plan.md's Constitution Check, research R13 fixes the test approach, and SC-010 requires an enforcement suite. Test tasks are listed first in each story; write them alongside the implementation and make sure they fail before the code they cover exists.

**Organization**: Tasks are grouped by user story. Stories follow the spec's priority order, which is also the release order of `PageCollaborationSetting.released_phase` (plan.md "Delivery phases").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are included in every task

## Path Conventions

Monorepo (pnpm/turbo), paths from the repository root:

- Django API: `apps/api/plane/…`, tests in `apps/api/plane/tests/{contract/app,unit}/`
- Live server: `apps/live/src/…`, tests in `apps/live/tests/…`
- Editor package: `packages/editor/src/…`, tests in `__tests__` folders next to the code
- Shared types / services / strings: `packages/types/src`, `packages/services/src`, `packages/i18n/src/locales`
- Web app: `apps/web/…`; public space app: `apps/space/…` (neither has a test runner — testable logic goes in packages, UI is validated with quickstart.md)

## Conventions that apply to every task

- New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header.
- Every new behaviour is gated by the capability named in the story's phase header (from `capabilities(workspace)` in data-model.md); with the capability absent the code path behaves as it does today (US1-7).
- Field types, defaults, choices, uniqueness and size limits are defined once in [data-model.md](./data-model.md); tasks cite `Entity.field` there instead of repeating them. Wire formats are defined in [contracts/](./contracts/).
- Locale strings: add to `en` first, then every other locale using the `translate` skill; `pnpm --filter=@plane/i18n sync:check` must pass.
- A denial that must not confirm existence is a 404 (contracts/api-rest.md conventions).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, dependencies and deployment plumbing that the rest of the work assumes

- [X] T001 Add settings `LIVE_SERVER_SECRET_KEY`, `LIVE_COEDIT_ENABLED` (default off) and `LIVE_COEDIT_MAX_PHASE` (default 0, clamp 0–7) in `apps/api/plane/settings/common.py` and document them in `apps/api/.env.example`
- [X] T002 [P] Add the new bounds and intervals to `apps/live/src/env.ts` and `apps/live/.env.example` with the defaults in contracts/live-http.md "Bounds": `PDF_EXPORT_TIMEOUT_MS`, PDF output size, images per export, embeds per page, embed depth, embed source fetch timeout (5 s), catch-up response size, sync point token size, guest sockets per published page, `LIVE_VERSION_INTERVAL_SECONDS` (600), `LIVE_VERSION_IDLE_SECONDS` (60)
- [X] T003 [P] Add `@tiptap/extension-collaboration-caret` (same 3.31.3 line as the other Tiptap packages) to the catalog in `pnpm-workspace.yaml` and as a `catalog:` dependency in `packages/editor/package.json`; run `pnpm install`
- [X] T004 [P] Block `/api/internal/*` from outside in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce` (respond 404 before the API reverse proxy)
- [X] T005 [P] Add the new API and live environment variables from T001/T002 to `deployments/cli/community/variables.env`, `deployments/cli/community/docker-compose.yml`, `deployments/aio/community/variables.env`, and the `deployments/kubernetes/community` and `deployments/swarm/community` manifests that already carry `LIVE_SERVER_SECRET_KEY`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan phase 0 — the per-workspace switch and capabilities, the single access decision, the secret-authenticated internal API, typed server messages, and the one database migration that every story's tables come from

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model and migration (one migration for the `db` app)

- [X] T006 [P] Create the `PageCollaborationSetting` model in `apps/api/plane/db/models/page_collaboration.py` per data-model.md `PageCollaborationSetting.workspace`, `PageCollaborationSetting.is_enabled`, `PageCollaborationSetting.released_phase`, `PageCollaborationSetting.export_templates_enabled` and `PageCollaborationSetting.version_interval_seconds` (table `page_collaboration_settings`); enforce the `released_phase` range and `version_interval_seconds` minimum from data-model.md with model validators
- [X] T007 Extend `PageVersion` in `apps/api/plane/db/models/page.py` per data-model.md `PageVersion.kind`, `PageVersion.embeds_data`, `PageVersion.contributors`, `PageVersion.restored_from`, `PageVersion.restored_by` and `PageVersion.save_key`, including the conditional unique constraint on (`page`, `save_key`), the check constraint tying `PageVersion.kind = restore` to `PageVersion.restored_from`/`PageVersion.restored_by`, and the (`page`, `-last_saved_at`) index listed under "Constraints and rules"
- [X] T008 Add the `PageEmbed` model to `apps/api/plane/db/models/page.py` per data-model.md `PageEmbed.workspace`, `PageEmbed.page`, `PageEmbed.source_type`, `PageEmbed.source_identifier`, `PageEmbed.block_id` and `PageEmbed.created_by` (table `page_embeds`), with the conditional unique constraint, the self-embed check constraint and the (`source_type`, `source_identifier`) index from data-model.md
- [X] T009 Add the `PageExportTemplate` model to `apps/api/plane/db/models/page.py` per data-model.md `PageExportTemplate.workspace`, `PageExportTemplate.name`, `PageExportTemplate.definition`, `PageExportTemplate.schema_version` and `PageExportTemplate.is_default` (table `page_export_templates`), with conditional unique constraints for the per-workspace name and the single default
- [X] T010 Export the new models from `apps/api/plane/db/models/__init__.py`, then generate the single migration with `uv run python manage.py makemigrations db -n live_coedit` in `apps/api/plane/db/migrations/` and commit the rewritten `apps/api/migrations_lockfile.txt` (depends on T006–T009)

### API: capabilities, access decision, internal API

- [X] T011 [P] Implement `capabilities(workspace)` and `workspace_has_export_templates(workspace)` in `apps/api/plane/utils/page_collaboration.py` exactly as the "Derived, not stored" rule under `PageCollaborationSetting` in data-model.md describes (instance switch, `PageCollaborationSetting.is_enabled`, phase names up to `PageCollaborationSetting.released_phase` capped by `LIVE_COEDIT_MAX_PHASE`, `export_templates` gated by `PageCollaborationSetting.export_templates_enabled`)
- [X] T012 [P] Implement `resolve_page_access(user, slug, page_id)` in `apps/api/plane/utils/permissions/page_access.py` as the single Grants stand-in (research R2): returns `edit` / `view` / none plus the page's project id from existing membership and page rules (reuse the rules in `apps/api/plane/utils/permissions/page.py` and the current `PageLiveAccessEndpoint`), using one indexed query on the primary database
- [X] T013 [P] Implement the secret-key authentication class in `apps/api/plane/authentication/live_service.py`: header `live-server-secret-key` compared in constant time with `settings.LIVE_SERVER_SECRET_KEY`, 401 when missing, wrong or unset; no session, no CSRF
- [X] T014 Extend `PageLiveAccessEndpoint` in `apps/api/plane/app/views/page/live.py` to use `resolve_page_access`, return `user` and `capabilities` for `action=view`, and emit the `Server-Timing: access;dur=<ms>` header, per contracts/api-rest.md "live-access" (depends on T011, T012)
- [X] T015 Add `PageCollaborationSettingSerializer` to `apps/api/plane/app/serializers/page.py`, the GET/PATCH view in `apps/api/plane/app/views/page/collaboration_setting.py` (member read, admin write, `released_phase` capped by `LIVE_COEDIT_MAX_PHASE`), export it from `apps/api/plane/app/views/__init__.py` and route `workspaces/<slug>/page-collaboration-settings/` in `apps/api/plane/app/urls/page.py`, per contracts/api-rest.md and data-model.md `PageCollaborationSetting.released_phase` / `PageCollaborationSetting.version_interval_seconds` (depends on T010, T011)
- [X] T016 Create the internal route tree: `apps/api/plane/internal/__init__.py`, `apps/api/plane/internal/urls.py`, `apps/api/plane/internal/views/__init__.py` and `apps/api/plane/internal/views/live.py` with a base view using T013's authentication and the `GET pages/<page_id>/` page-details endpoint; mount it at `api/internal/live/` in `apps/api/plane/urls.py` (contracts/api-rest.md "Internal API")

### Live server: session context, typed messages, internal client

- [X] T017 [P] Upgrade `requireSecretKey` in `apps/live/src/lib/auth-middleware.ts` to a constant-time comparison (`crypto.timingSafeEqual` over equal-length digests) and refuse when the configured key is empty
- [X] T018 [P] Extend `HocusPocusServerContext` in `apps/live/src/types/index.ts` to the Participant session fields in data-model.md "In-memory (per connection)": `userId`, `displayName`, `avatarUrl`, `email`, `isGuest`, `documentType`, `workspaceSlug`, `projectId`, `access`, `capabilities`, `decidedAt`
- [X] T019 [P] Add typed server → client stateless messages to `apps/live/src/lib/stateless.ts`: a discriminated union and JSON encoder for `presence_roster`, `presence_history`, `embeds_resolved`, `version_saved`, `version_restored`, `sync_rejected`, `page_unavailable` (contracts/collaboration-socket.md), plus send-to-connection and broadcast-to-document helpers that leave the legacy string events untouched
- [X] T020 [P] Create the secret-key client for `/api/internal/live/` in `apps/live/src/services/internal-api.service.ts` (base on `apps/live/src/services/api.service.ts`; sends `live-server-secret-key`; typed errors following `apps/live/src/lib/errors.ts`) with the page-details call
- [X] T021 Extend `apps/live/src/services/user.service.ts` to parse the extended live-access response (`project_id`, `read_only`, `user`, `capabilities`) with a zod schema (depends on T018)
- [X] T022 Rework `onAuthenticate` in `apps/live/src/lib/auth.ts` to make exactly one access call per connection (drop `GET /api/users/me/`), reject `AUTH_USER_MISMATCH` when the token's user id differs from the decided identity, fill the session context from T018 and set `connectionConfig.readOnly` from the decision, with the failure reasons in contracts/collaboration-socket.md (depends on T021)

### Shared types, client and the workspace switch

- [X] T023 [P] Add capability and collaboration-setting types (`TPageCapability`, `TPageCollaborationSetting`) to `packages/types/src/page/core.ts`
- [X] T024 [P] Add `PageCollaborationSettingService` (GET/PATCH) in `packages/services/src/workspace/page-collaboration-setting.service.ts`, exported from `packages/services/src/workspace/index.ts` (depends on T023)
- [X] T025 Hold the workspace's collaboration setting and capabilities in MobX in `apps/web/store/pages/project-page.store.ts` (fetch through T024) and make `apps/web/hooks/use-page-flag.ts` return capability-derived flags instead of constants (depends on T024)
- [X] T026 Build the workspace collaboration settings page — feature switch, released phase, version interval — in `apps/web/components/workspace/settings/collaboration-settings.tsx` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/collaboration/page.tsx`, register the route in `apps/web/app/routes/core.ts`, admin-only, using `@makeplane/propel` primitives (depends on T025)
- [X] T027 [P] Add the settings strings to `packages/i18n/src/locales/en/workspace-settings.json` and every other locale's `workspace-settings.json`

### Foundational tests

- [X] T028 [P] Unit tests for `capabilities` / `workspace_has_export_templates` (instance switch off, workspace off, each phase, max-phase cap) in `apps/api/plane/tests/unit/utils/test_page_collaboration.py`
- [X] T029 [P] Unit tests for `resolve_page_access` (member, guest with and without `guest_view_all_features`, private page owner/non-owner, outsider, archived, cross-workspace) in `apps/api/plane/tests/unit/utils/test_page_access.py`
- [X] T030 [P] Extend `apps/api/plane/tests/contract/app/test_page_live_access_app.py`: `user` and `capabilities` in the response, empty capabilities when off, 404 on every denial, `Server-Timing` header present, single-query assertion for the decision (SC-005)
- [X] T031 [P] Contract tests for the settings endpoint (member GET, admin PATCH, non-admin 403, phase cap, interval minimum) in `apps/api/plane/tests/contract/app/test_page_collaboration_setting_app.py`
- [X] T032 [P] Contract tests for internal authentication (missing, wrong, unset key → 401; session cookie alone → 401; correct key → 200) in `apps/api/plane/tests/contract/app/test_internal_live_auth_app.py`
- [X] T033 [P] Update `apps/live/tests/lib/auth.test.ts` and `apps/live/tests/services/user.service.test.ts` for the single access call, session context, user mismatch and failure reasons; add `apps/live/tests/lib/auth-middleware.test.ts` and `apps/live/tests/lib/stateless.test.ts`

**Checkpoint**: A workspace admin can switch the feature on; a connection carries one access decision with identity and capabilities; the live server can call the API with its service credential. With the switch off nothing has changed.

---

## Phase 3: User Story 1 - Several people edit the same page at once (Priority: P1) 🎯 MVP

**Goal**: Multiple editors converge on identical content in near real time; viewers watch live but cannot change the page by any route; accepted changes survive access changes, crashes and unloads. Capability: `multi_writer`.

**Independent Test**: Open one page as two editors and one viewer; type in both editor sessions at once and confirm all three converge while the viewer cannot change anything (quickstart.md scenario 1a–1f).

### Tests for User Story 1

- [X] T034 [P] [US1] Integration test in `apps/live/tests/integration/multi-writer.test.ts` (style of `hocuspocus-v3.test.ts`): two editor providers typing concurrently in different paragraphs and at the same position converge; a late joiner sees current content; update-to-receipt latency across two server instances is measured against SC-002
- [X] T035 [P] [US1] Enforcement suite in `apps/live/tests/integration/enforcement.test.ts`: a view-only connection's document updates and page stateless events are discarded and never broadcast; a no-access connection fails authentication and receives no document, awareness or stateless message; access is not re-evaluated mid-session but is on reconnect (FR-003 – FR-006, SC-010). Later stories append their routes to this file
- [X] T036 [P] [US1] Unit and integration tests for the write-ahead log (append before ack, trim after store, replay on load, duplicate entries harmless) in `apps/live/tests/extensions/write-ahead-log.test.ts`
- [X] T037 [P] [US1] Tests for the database extension (store uses the service credential and sends contributors; 409 → `page_unavailable` and no further stores; 413 → sessions told and closed) in `apps/live/tests/extensions/database.test.ts`
- [X] T038 [P] [US1] Contract tests for internal description load/store (binary load, 404 deleted, store with contributors, 409 archived/deleted, 413 too large, row lock) in `apps/api/plane/tests/contract/app/test_internal_live_description_app.py`
- [X] T039 [P] [US1] Unit tests for the live notify task (`page_unavailable` call with secret header, failure logged and retried, no call when `LIVE_URL` is unset) in `apps/api/plane/tests/unit/bg_tasks/test_live_notify_task.py`

### Implementation for User Story 1

- [X] T040 [US1] Add `GET` and `PATCH pages/<page_id>/description/` to `apps/api/plane/internal/views/live.py` and `apps/api/plane/internal/urls.py` per contracts/api-rest.md: `select_for_update` on the page row, 409 for archived/deleted, 413 at the existing size limit, `updated_by` taken from `contributors` only (FR-018); while the `versions` capability is not released, enqueue the legacy `track_page_version` task so history keeps working
- [X] T041 [US1] Add description load/store calls (with `contributors`) to `apps/live/src/services/internal-api.service.ts`
- [X] T042 [US1] Implement the Redis write-ahead log in `apps/live/src/extensions/write-ahead-log.ts` per data-model.md Redis key `live:wal:<page_id>`: append each update accepted from a client connection with its contributing user id, trim after a successful store, replay remaining entries on document load
- [X] T043 [US1] Rework `apps/live/src/extensions/database.ts`: when `multi_writer` is on, fetch and store through the internal API with the service credential and the contributor ids collected since the last store (keep the cookie path when it is off); on 409 broadcast `page_unavailable`, stop storing and discard pending changes; on 413 tell sessions and close (depends on T041, T042)
- [X] T044 [US1] Register the write-ahead log in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts` ahead of the database extension, and make sure read-only connections never contribute to the log or the contributor set
- [X] T045 [P] [US1] Create `apps/live/src/controllers/internal.controller.ts` with `POST /internal/pages/:pageId/unavailable` (secret key; 202; broadcasts `page_unavailable` across instances using the existing cross-server channel) and register it in `apps/live/src/controllers/index.ts`
- [X] T046 [P] [US1] Create `apps/api/plane/bgtasks/live_notify_task.py` with a Celery task that posts `unavailable` to the live server's internal endpoint (secret header, short timeout, logged failures)
- [X] T047 [US1] Call the notify task from the archive and delete actions in `apps/api/plane/app/views/page/base.py` (depends on T046)
- [X] T048 [P] [US1] Add the server message types (`TServerStatelessMessage` union mirroring contracts/collaboration-socket.md) and a parser to `packages/editor/src/types/collaboration.ts` and `packages/editor/src/helpers/get-document-server-event.ts`, with tests in `packages/editor/src/helpers/__tests__/get-document-server-event.test.ts`
- [X] T049 [US1] Handle `page_unavailable` in `apps/web/hooks/use-realtime-page-events.tsx` and `apps/web/components/pages/editor/page-root.tsx`: make the editor read-only and show a "page no longer available" notice (`@plane/blocks/toast`); strings in `packages/i18n/src/locales/*/page.json`
- [X] T050 [US1] Confirm the off path: with no capabilities, `apps/live/src/lib/auth.ts`, `apps/live/src/extensions/database.ts` and `apps/web/components/pages/editor/editor-body.tsx` take today's code paths; add an off-switch case to `apps/live/tests/integration/multi-writer.test.ts` (US1-7)

**Checkpoint**: Multi-writer editing works end to end and is safe against viewers, outsiders, crashes and mid-session access changes. This is the MVP.

---

## Phase 4: User Story 2 - See who else is here and where they are working (Priority: P2)

**Goal**: Labelled cursors and selections, a presence list with name, avatar, email and section for every participant including viewers and guests on published pages, removal on leave, and 5 minutes of presence history for late joiners. Capability: `presence`.

**Independent Test**: Three sessions (two editors, one viewer) see each other's identity and position; a fourth session sees current participants and recent activity; a guest on the published page sees the same list (quickstart.md scenario 2).

### Tests for User Story 2

- [X] T051 [P] [US2] Tests for the presence extension in `apps/live/tests/extensions/presence.test.ts`: roster bound to authenticated identity, awareness update for a client id the connection does not own is dropped, client-sent identity fields ignored, removal on close and on awareness timeout, history limited to 5 minutes with key TTL, guests listed as "Guest" with empty email, nothing sent without the capability
- [X] T052 [P] [US2] Tests for guest sessions in `apps/live/tests/lib/auth-published-page.test.ts`: `published_page` with a valid anchor is always read-only; unknown anchor, feature off and guest cap (`AUTH_TOO_MANY_GUESTS`) are refused; append guest cases to `apps/live/tests/integration/enforcement.test.ts`
- [X] T053 [P] [US2] Contract tests for `GET /api/public/anchor/<anchor>/pages/live-access/` (200 shape; 404 for unknown, disabled, non-page anchor, deleted or archived page; throttled) in `apps/api/plane/tests/contract/app/test_space_page_live_access_app.py`
- [X] T054 [P] [US2] Vitest for `usePresence` (roster + awareness → participants with cursor and section; own entry excluded; collapse beyond 5) in `packages/editor/src/hooks/__tests__/use-presence.test.ts`

### Implementation for User Story 2

- [X] T055 [US2] Implement `apps/live/src/extensions/presence.ts` per research R5 and data-model.md Redis keys `live:roster:<page_id>` and `live:presence:<page_id>`: server-authoritative roster from the session context, awareness ownership check, `presence_roster` broadcast on change, join/leave/section events trimmed to 5 minutes on every write, `presence_history` sent once to a new connection; register it in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts`
- [X] T056 [P] [US2] Add the published-page anchor endpoint in `apps/api/plane/space/views/page.py` and `apps/api/plane/space/urls/page.py` (export from `apps/api/plane/space/views/__init__.py`, include in `apps/api/plane/space/urls/__init__.py`) per contracts/api-rest.md "Public API", resolving `DeployBoard` rows with `entity_name="page"` and using the existing public throttle
- [X] T057 [US2] Add anchor access to `apps/live/src/services/user.service.ts` and the `published_page` document type to `apps/live/src/lib/auth.ts`: token `{"anchor"}`, always read-only, `isGuest` true and `userId` null, refused without the `presence` capability, capped per page and per client address (depends on T056)
- [X] T058 [P] [US2] Add presence types (`TPresenceParticipant`, `TPresenceEvent`, awareness `cursor` / `section` shape) to `packages/editor/src/types/collaboration.ts` and `packages/types/src/page/core.ts`
- [X] T059 [P] [US2] Create the caret extension wrapper in `packages/editor/src/extensions/collaboration-caret/index.ts` and `packages/editor/src/extensions/collaboration-caret/caret-view.ts` on `@tiptap/extension-collaboration-caret`: label and colour come from the roster, never from client awareness; styles in `packages/editor/src/styles/`
- [X] T060 [US2] Implement `packages/editor/src/hooks/use-presence.ts` (roster and history messages + awareness → presence model; publishes only `cursor` and `section`, the section taken from the nearest heading with the label limit in contracts/collaboration-socket.md) and export it from `packages/editor/src/index.ts` (depends on T058)
- [X] T061 [US2] Wire the caret extension and presence into `packages/editor/src/hooks/use-collaborative-editor.ts` behind the `presence` capability; let read-only editors publish awareness (depends on T059, T060)
- [X] T062 [US2] Add presence state (participants, recent events) to `apps/web/store/pages/page-editor-info.ts`
- [X] T063 [US2] Build the presence avatars with name, avatar, email and section, a "+N" popover beyond 5, and a recent-activity list in `apps/web/components/pages/editor/header/presence-list.tsx`; mount it in `apps/web/components/pages/editor/header/root.tsx` (depends on T062)
- [X] T064 [US2] Create the read-only published page view with presence in `apps/space/app/pages/[anchor]/page.tsx` and `apps/space/components/pages/published-page-view.tsx`, connect with `documentType=published_page`, and add the `pages/:anchor` route to `apps/space/app/routes.ts` (depends on T057, T061)
- [X] T065 [P] [US2] Add presence strings to `packages/i18n/src/locales/en/page.json` and every other locale's `page.json`

**Checkpoint**: Presence works for editors, viewers and guests, on top of Story 1.

---

## Phase 5: User Story 3 - Edit offline and merge cleanly on reconnect (Priority: P3)

**Goal**: Editing continues offline on an already-opened page, unsynced changes survive restarts and are visibly pending, reconnect merges both sides exactly once regardless of age, and changes from someone whose edit access was removed stay on the device and are not applied. Capability: `offline`.

**Independent Test**: Two devices on one page; disconnect one, edit on both, reconnect; both sets of edits are on both devices (quickstart.md scenario 3).

### Tests for User Story 3

- [X] T066 [P] [US3] Extend `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts`: user-scoped cache key, `pending` set on unacknowledged local update and cleared on sync, marker survives re-creation, `rejected` set when a reconnect yields view-only or refusal while pending, sync-state transitions from data-model.md "Client sync state"
- [X] T067 [P] [US3] Vitest for `packages/editor/src/helpers/offline-cache.ts` in `packages/editor/src/helpers/__tests__/offline-cache.test.ts`: naming, sign-out cleanup removes only that user's clean caches, caches with `pending` or `rejected` are kept, copy-unsynced-content output
- [X] T068 [P] [US3] Integration test in `apps/live/tests/integration/resync.test.ts`: offline edits merge with concurrent online edits; updates created more than 7 days ago are accepted (SC-004); the same batch delivered twice appears once (FR-019); two offline devices both merge; reconnect after edit access was removed applies nothing and yields `sync_rejected` `read_only`; an oversized batch is rejected whole with `document_too_large` and the shared document is unchanged; changes are attributed to the reconnect identity (FR-018). Append the resync route to `apps/live/tests/integration/enforcement.test.ts`

### Implementation for User Story 3

- [X] T069 [P] [US3] Create `packages/editor/src/helpers/offline-cache.ts`: cache name per data-model.md "On the device" (`plane-page:<user_id>:<page_id>`), read/write of the `pending` and `rejected` meta entries, `clearUserOfflineCaches(userId)` honouring the never-remove rule, `getUnsyncedContent()` returning the local document as HTML/text; export from `packages/editor/src/index.ts`
- [X] T070 [US3] Update `packages/editor/src/hooks/use-yjs-setup.ts`: user-scoped persistence key, migrate nothing from the old page-id key (delete it), maintain the `pending` marker from provider unsynced-change state, re-authenticate on every reconnect, enter `rejected` (reason + time) when the handshake is view-only or refused while pending and stop sending local edits, expose sync state `synced | pending | syncing | rejected` (depends on T069)
- [X] T071 [P] [US3] Add sync-state types to `packages/editor/src/types/collaboration.ts` and surface the state and `sync_rejected` message through `packages/editor/src/hooks/use-collaborative-editor.ts`
- [X] T072 [US3] Enforce all-or-nothing resync in `apps/live/src/hocuspocus.ts` (`beforeHandleMessage`): apply a client's sync batch as one transaction, reject it whole with `sync_rejected` `document_too_large` when the result would exceed the content size limit, and answer a read-only connection's document update with `sync_rejected` `read_only` while discarding it
- [X] T073 [US3] Add sync state to `apps/web/store/pages/page-editor-info.ts` and build the "changes pending sync" indicator in `apps/web/components/pages/editor/header/sync-indicator.tsx`, mounted in `apps/web/components/pages/editor/header/root.tsx` (FR-015)
- [X] T074 [US3] Build the rejected-changes notice with the reason and a "copy unsynced content" action in `apps/web/components/pages/editor/rejected-changes-notice.tsx`, mounted in `apps/web/components/pages/editor/page-root.tsx`; nothing is deleted automatically (FR-020)
- [X] T075 [US3] Call `clearUserOfflineCaches` from the sign-out flow in `apps/web/store/user/index.ts` and pass the signed-in user id into the editor's Yjs setup from `apps/web/components/pages/editor/editor-body.tsx`
- [X] T076 [P] [US3] Add offline, pending and rejected strings to `packages/i18n/src/locales/en/page.json` and every other locale's `page.json`

**Checkpoint**: Offline editing and resync work on the web client; the socket behaviour that the mobile app relies on is covered by T068.

---

## Phase 6: User Story 4 - Embed a live block from another page or an issue (Priority: P4)

**Goal**: Editors insert embeds of pages and issues that show current content, refresh on source change, nest to depth 3, and degrade to placeholders for loops, excess depth and missing sources. Capability: `embeds`.

**Independent Test**: Embed page B in page A, change B, see A update; repeat with an issue and with a nested embed (quickstart.md scenario 4).

### Tests for User Story 4

- [X] T077 [P] [US4] Unit tests for the resolver in `apps/live/tests/services/embeds/embed-resolver.test.ts`: depth 3, loop → `cycle`, fourth level → `depth`, deleted/archived/unregistered → `unavailable`, 50-embed and 5 s budgets yield `unavailable` for the remainder, issue shape, output matches `embeds_resolved` in contracts/collaboration-socket.md
- [X] T078 [P] [US4] Tests for the embeds extension in `apps/live/tests/extensions/embeds.test.ts`: `embeds_resolved` on join, re-resolve and broadcast within the 2 s debounce after a page source changes and after `source-changed` (SC-007), `live:embedders` membership maintained, nothing sent to unauthenticated connections
- [X] T079 [P] [US4] Contract tests for the embed registry in `apps/api/plane/tests/contract/app/test_page_embed_app.py`: create needs edit on the page and view on the source in the same workspace, idempotent tuple, self-embed 400, unseen source 404 (indistinguishable from missing), list needs view, delete needs edit, capability off
- [X] T080 [P] [US4] Contract tests for the internal embed endpoints (registered embeds, source content for page and issue, 404 deleted/archived, embedders) and for reconciliation on store in `apps/api/plane/tests/contract/app/test_internal_live_embeds_app.py`
- [X] T081 [P] [US4] Vitest for the page embed node (reference-only attributes, parse/serialize, read-only view shows resolved content or placeholder by reason) in `packages/editor/src/extensions/__tests__/page-embed.test.ts`

### Implementation for User Story 4

- [X] T082 [P] [US4] Add `PageEmbedSerializer` to `apps/api/plane/app/serializers/page.py` and the registry endpoints (POST idempotent, GET list, DELETE) in `apps/api/plane/app/views/page/embed.py`, exported from `apps/api/plane/app/views/__init__.py` and routed in `apps/api/plane/app/urls/page.py`, per contracts/api-rest.md "Embeds" and the creation rules under data-model.md `PageEmbed.source_type`, `PageEmbed.source_identifier`, `PageEmbed.block_id` and `PageEmbed.created_by`; both access checks go through `resolve_page_access` and the existing issue visibility rules
- [X] T083 [US4] Add to `apps/api/plane/internal/views/live.py` and `apps/api/plane/internal/urls.py`: `GET pages/<page_id>/embeds/`, `GET embed-sources/<source_type>/<source_identifier>/` (page: title + stored document; issue: identifier, name, state, description) and `GET …/embedders/`, per contracts/api-rest.md "Internal API"
- [X] T084 [US4] Reconcile the registry on store in the internal description `PATCH` in `apps/api/plane/internal/views/live.py`: soft-delete `PageEmbed` rows whose `PageEmbed.block_id` (data-model.md) is no longer present among the embed node ids of the stored document
- [X] T085 [US4] Extend `apps/api/plane/bgtasks/live_notify_task.py` with a `source-changed` task and call it when an issue's name, state or description changes from `apps/api/plane/app/views/issue/base.py` (only when the issue has `PageEmbed` rows)
- [X] T086 [US4] Add embed calls (registered embeds, source content, embedders) to `apps/live/src/services/internal-api.service.ts`
- [X] T087 [US4] Implement `apps/live/src/services/embeds/embed-resolver.ts` per research R7: walk embed nodes, resolve only registered embeds, recurse to the configured depth, ancestor-chain loop detection, budgets from `apps/live/src/env.ts`, placeholders with reason, short-lived asset URLs limited to assets attached to the registered source (depends on T086)
- [X] T088 [US4] Implement `apps/live/src/extensions/embeds.ts`: send `embeds_resolved` to a connection after authentication, maintain data-model.md Redis key `live:embedders:<source_type>:<source_id>` on load/unload, re-resolve and broadcast (debounced 2 s) when a loaded source page changes; register in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts` (depends on T087)
- [X] T089 [US4] Add `POST /internal/source-changed` to `apps/live/src/controllers/internal.controller.ts` (202; re-resolve for loaded embedders across instances and broadcast)
- [X] T090 [P] [US4] Add embed types (`TPageEmbed`, `TResolvedEmbed`, placeholder reasons) to `packages/types/src/page/core.ts` and `packages/editor/src/types/embed.ts`
- [X] T091 [P] [US4] Add `PageEmbedService` (register, list, remove) in `packages/services/src/page/page-embed.service.ts` with `packages/services/src/page/index.ts`, exported from `packages/services/src/index.ts`
- [X] T092 [P] [US4] Create the `page-embed-component` node in `packages/editor/src/extensions/page-embed/extension-config.ts`, `packages/editor/src/extensions/page-embed/extension.tsx`, `packages/editor/src/extensions/page-embed/page-embed-view.tsx` and `packages/editor/src/extensions/page-embed/index.ts`: reference attributes only (`entity_type`, `entity_identifier`, `id`), read-only view rendering resolved content, nested embeds and placeholders; add to `packages/editor/src/extensions/core-without-props.ts` so the server schema knows the node
- [X] T093 [P] [US4] Update `packages/editor/src/extensions/work-item-embed/extension.tsx` and `packages/editor/src/extensions/work-item-embed/types.ts` to render resolved issue content (identifier, name, state, description; not editable — FR-008) when resolved data is supplied
- [X] T094 [US4] Wire embed data into `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/extensions/document-extensions.tsx`: keep the latest `embeds_resolved` payload in editor storage, feed both embed views, add "embed page" / "embed work item" slash commands in `packages/editor/src/extensions/slash-commands/command-items-list.tsx` that call an `onEmbedRegister` handler before inserting the node (depends on T092, T093)
- [X] T095 [US4] Provide the embed handlers from `apps/web/components/pages/editor/editor-body.tsx` (source picker reusing the existing entity search, register through T091, insert only on success, remove registration on delete) and thin wrappers in `apps/web/services/page/project-page.service.ts`
- [X] T096 [P] [US4] Add embed and placeholder strings to `packages/i18n/src/locales/en/editor.json` and every other locale's `editor.json`

**Checkpoint**: Live embeds work in the web editor and, through the shared editor package, in the published view from Story 2.

---

## Phase 7: User Story 5 - Browse version history and restore an earlier version (Priority: P5)

**Goal**: Full versions are saved on an interval and on idle, never pruned; viewers can browse; editors can restore; a restore reaches every connected participant without disconnecting anyone and is recorded. Capability: `versions`.

**Independent Test**: Edit across several automatic saves, restore an earlier version, confirm all sessions show the restored content and history is intact (quickstart.md scenario 5).

### Tests for User Story 5

- [X] T097 [P] [US5] Tests for the scheduler in `apps/live/tests/extensions/versions.test.ts`: interval version only when changed, idle and unload versions, per-workspace interval, `save_key` stable for the same state, one writer under the store lock (FR-034), `version_saved` broadcast, embeds included only when `embeds` is released
- [X] T098 [P] [US5] Tests for restore in `apps/live/tests/services/versions/restore.service.test.ts` and `apps/live/tests/integration/restore.test.ts`: `pre_restore` then forward change then `restore` version; a concurrent typist and an offline editor converge; connections stay open; `version_restored` within 2 s (SC-008); 423 on a concurrent restore; 409 archived/locked/deleted. Append the restore route to `apps/live/tests/integration/enforcement.test.ts`
- [X] T099 [P] [US5] Extend `apps/api/plane/tests/contract/app/test_page_version_project_scope_app.py` and add `apps/api/plane/tests/contract/app/test_page_version_restore_app.py`: list/detail fields, restore 200 for editors, 403 for guests and view-only members, 404 unseen page, 400 `PAGE_LOCKED` / `PAGE_ARCHIVED`, 404 with the feature off, 503 and no change when the live server is unreachable
- [X] T100 [P] [US5] Contract tests for internal version create/fetch (idempotent on `save_key`, kind/restore consistency, `owned_by` rule) in `apps/api/plane/tests/contract/app/test_internal_live_versions_app.py`, and unit tests for the legacy task gate in `apps/api/plane/tests/unit/bg_tasks/test_page_version_task.py`

### Implementation for User Story 5

- [X] T101 [US5] Add `POST pages/<page_id>/versions/` and `GET pages/<page_id>/versions/<pk>/` to `apps/api/plane/internal/views/live.py` and `apps/api/plane/internal/urls.py` per contracts/api-rest.md, writing data-model.md `PageVersion.kind`, `PageVersion.embeds_data`, `PageVersion.contributors`, `PageVersion.restored_from`, `PageVersion.restored_by` and `PageVersion.save_key`; idempotent on `PageVersion.save_key` (200 with the existing row); `owned_by` per the rule in data-model.md; versions are never updated after creation
- [X] T102 [US5] Gate `apps/api/plane/bgtasks/page_version_task.py`: the merge-and-prune legacy path runs only for workspaces without the `versions` capability, and never prunes for a workspace with the feature enabled; remove the legacy enqueue added in T040 once `versions` is released for the workspace
- [X] T103 [US5] Update the version serializers in `apps/api/plane/app/serializers/page.py` and `apps/api/plane/app/views/page/version.py`: list adds `kind`, `restored_from`, `restored_by`, `contributors`; detail adds `embeds_data`; add the restore endpoint (edit access checked at request time through `resolve_page_access`, lock/archive codes, delegate to the live server, 503 on failure) and its route in `apps/api/plane/app/urls/page.py`, per contracts/api-rest.md "Versions"
- [X] T104 [US5] Add version create/fetch calls to `apps/live/src/services/internal-api.service.ts`
- [X] T105 [US5] Implement `apps/live/src/extensions/versions.ts` per research R8 and data-model.md Redis key `live:version:<page_id>`: interval and idle/unload cuts inside the store lock, `PageVersion.save_key` computed as defined in data-model.md, embeds from `EmbedResolver` when `embeds` is released, contributors since the last cut, `version_saved` broadcast; register in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts` (depends on T104)
- [X] T106 [US5] Implement `apps/live/src/services/versions/restore.service.ts`: per-page restore lock (423), save `pre_restore`, replace body and title as one forward Yjs transaction built from the version's content, store immediately, create the `restore` version, broadcast `version_restored` (depends on T104)
- [X] T107 [US5] Add `POST /internal/pages/:pageId/restore` to `apps/live/src/controllers/internal.controller.ts` per contracts/live-http.md, with a zod body schema in `apps/live/src/schema/restore.ts` (depends on T106)
- [X] T108 [P] [US5] Add version fields (`kind`, `restored_from`, `restored_by`, `contributors`, `embeds_data`) and the restore response type to `packages/types/src/page/core.ts`; align `apps/web/services/page/project-page-version.service.ts` with the restore response
- [X] T109 [US5] Update the history UI in `apps/web/components/pages/version/main-content.tsx`, `apps/web/components/pages/version/root.tsx` and `apps/web/components/pages/version/editor.tsx`: show version kind and time, "restored by … from …" entries, render saved embeds from `embeds_data`, hide restore without edit access, refresh the list on `version_saved` / `version_restored` (no reload)
- [X] T110 [P] [US5] Add version-kind and restore strings to `packages/i18n/src/locales/en/page.json` and every other locale's `page.json`

**Checkpoint**: History is saved automatically and never pruned with the feature on; restore converges for everyone.

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P6)

**Goal**: Anyone who can view a page gets a PDF matching the page, with images (or placeholders) and embeds, bounded in time and size; enterprise workspaces apply data-only templates; guests download published pages; services can render archives. Capabilities: `export`, `export_templates`.

**Independent Test**: Export a page with formatting, images and an embed, with and without a template, and compare with the on-screen page (quickstart.md scenario 6).

### Tests for User Story 6

- [X] T111 [P] [US6] Unit tests for the template validator in `apps/api/plane/tests/unit/utils/test_export_template_validator.py`: every rule row in contracts/export-template.md, unknown key, unknown token, unterminated `{{`, oversized body, foreign-workspace logo, rejection list shape
- [X] T112 [P] [US6] Contract tests for template CRUD in `apps/api/plane/tests/contract/app/test_page_export_template_app.py` (member read, admin write, 403 without `export_templates`, 400 with failing paths, single default, unique name) and for the internal template fetch in `apps/api/plane/tests/contract/app/test_internal_live_export_template_app.py`
- [X] T113 [P] [US6] Extend `apps/live/tests/schema/pdf-export.test.ts` and add `apps/live/tests/schema/export-template.test.ts` (same cases as T111, so both validators agree; token substitution is single-pass)
- [X] T114 [P] [US6] Extend `apps/live/tests/lib/pdf/pdf-rendering.test.ts`: embed blocks in place, image placeholder, cover/header/footer with substituted fields, values never treated as markup
- [X] T115 [P] [US6] Service and controller tests in `apps/live/tests/services/pdf-export/pdf-export.service.test.ts` and `apps/live/tests/controllers/pdf-export.controller.test.ts`: view access required (404 for outsiders), unretrievable image → placeholder, external image URLs never fetched, 504 at the deadline, 413 at the output and image caps, template applied / invalid stored template fails with explanation, published route (anchor, rate limit, 404), internal route (secret key)

### Implementation for User Story 6

- [X] T116 [P] [US6] Implement the closed-schema validator in `apps/api/plane/utils/export_template_validator.py` per contracts/export-template.md and data-model.md `PageExportTemplate.definition` / `PageExportTemplate.schema_version`, returning `{path, rule}` entries
- [X] T117 [US6] Add `PageExportTemplateSerializer` (validates on save) to `apps/api/plane/app/serializers/page.py` and CRUD views in `apps/api/plane/app/views/page/export_template.py`, exported from `apps/api/plane/app/views/__init__.py` and routed at `workspaces/<slug>/page-export-templates/` in `apps/api/plane/app/urls/page.py`, per contracts/api-rest.md "Export templates" and data-model.md `PageExportTemplate.name`, `PageExportTemplate.definition`, `PageExportTemplate.is_default` and `PageExportTemplate.workspace`; writes require `workspace_has_export_templates` (depends on T116)
- [X] T118 [US6] Add `GET export-templates/<pk>/?workspace=<slug>` to `apps/api/plane/internal/views/live.py` and `apps/api/plane/internal/urls.py`, and expose `PageCollaborationSetting.export_templates_enabled` (data-model.md) in the settings UI from T026 in `apps/web/components/workspace/settings/collaboration-settings.tsx`
- [X] T119 [P] [US6] Create the closed zod schema, token check and single-pass substitution in `apps/live/src/schema/export-template.ts` mirroring contracts/export-template.md
- [X] T120 [P] [US6] Extend `apps/live/src/schema/pdf-export.ts` with `templateId` and `includeEmbeds`, plus the published and internal request bodies from contracts/live-http.md
- [X] T121 [P] [US6] Extend the renderers in `apps/live/src/lib/pdf/node-renderers.tsx`, `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`, `apps/live/src/lib/pdf/styles.ts` and `apps/live/src/lib/pdf/types.ts`: page and issue embed blocks rendered in place (with nested embeds and placeholders), a visible image placeholder, cover page, header, footer and template styles
- [X] T122 [US6] Extend `apps/live/src/services/pdf-export/pdf-export.service.ts` and `apps/live/src/services/pdf-export/types.ts`: explicit view-access decision (same call as a live view session), embed resolution through `EmbedResolver` when `embeds` is released and `includeEmbeds` is true, placeholder instead of dropping a failed image, no fetch of absolute external URLs, overall deadline and output/image caps from `apps/live/src/env.ts` mapped to 504/413, template fetch through `apps/live/src/services/internal-api.service.ts` with re-validation and substitution (`author` = page owner's display name, `export_date` in the workspace timezone) (depends on T119–T121)
- [X] T123 [US6] Update `apps/live/src/controllers/pdf-export.controller.ts`: member route with the new fields and statuses; `POST /pdf-export/published` (anchor, anonymous, per-address rate limit, default template only when allowed); `POST /internal/pdf-export` (secret key, `requestedBy`) — all three sharing the one pipeline (FR-041) (depends on T122)
- [X] T124 [P] [US6] Add template and export types to `packages/types/src/page/core.ts`; add `PageExportTemplateService` in `packages/services/src/page/page-export-template.service.ts` and server-export/published-download calls to `packages/services/src/live.service.ts`
- [X] T125 [US6] Update `apps/web/components/pages/modals/export-page-modal.tsx`: use the server export for PDF when `export` is on (in-browser renderer stays the fallback when off), template picker when `export_templates` is on, clear messages for 413/504/400 (depends on T124)
- [X] T126 [US6] Build the export template manager (list, create, edit JSON definition with per-path validation errors, set default, delete) in `apps/web/components/workspace/settings/export-templates-manager.tsx`, mounted on the collaboration settings page from T026 (admin only, `export_templates` capability)
- [X] T127 [US6] Add the "download this page" button to `apps/space/components/pages/published-page-view.tsx`, calling the published export (depends on T064, T123)
- [X] T128 [P] [US6] Add export and template strings to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/workspace-settings.json` and every other locale's matching files

**Checkpoint**: Member export, published download and service export share one bounded pipeline; templates cannot do anything beyond layout.

---

## Phase 9: User Story 7 - Catch up on a page over an unreliable mobile connection (Priority: P7)

**Goal**: A client without a live session asks for everything after a sync point and gets an incremental or full update plus the next point, under the same view-access decision. Capability: `catch_up`.

**Independent Test**: Record a sync point, edit elsewhere, request catch-up from that point, confirm the client's copy matches the page (quickstart.md scenario 7).

### Tests for User Story 7

- [X] T129 [P] [US7] Unit tests for the codec in `apps/live/tests/lib/sync-point.test.ts`: round trip, undecodable, oversized, unsupported format version → "full"
- [X] T130 [P] [US7] Controller tests in `apps/live/tests/controllers/catch-up.controller.test.ts`: no point → full; older point → incremental that brings a fresh Yjs document level with the page; up to date → empty update and the same point; garbage point → full; applying a response twice is a no-op; no view access → 404 with no content; capability off; 413 at the response bound; 429 when rate limited

### Implementation for User Story 7

- [X] T131 [P] [US7] Implement `apps/live/src/lib/sync-point.ts` per data-model.md "Sync point (computed, not stored)": encode/decode `base64url(format-version byte ‖ state vector)` with the size limit from `apps/live/src/env.ts`
- [X] T132 [P] [US7] Add the request and response schemas to `apps/live/src/schema/catch-up.ts` per contracts/live-http.md
- [X] T133 [US7] Implement `apps/live/src/controllers/catch-up.controller.ts` (`POST /pages/:pageId/catch-up`) and register it in `apps/live/src/controllers/index.ts`: session cookie, view-access decision through `apps/live/src/services/user.service.ts`, `catch_up` capability, document from memory or loaded through the internal API with the write-ahead log replayed, incremental diff or full state (including the "no smaller than full" case), response bound, rate limit, no session held (depends on T131, T132)
- [X] T134 [P] [US7] Add catch-up request/response types to `packages/types/src/page/core.ts` and a `catchUp` call to `packages/services/src/live.service.ts` for clients in this repository and as the reference for the mobile app

**Checkpoint**: All seven stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Gates, measurements and documentation that span stories

- [X] T135 [P] Document the new environment variables, the Redis append-only requirement for write-ahead-log durability (research R3) and the proxy rule in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`
- [X] T136 [P] Add a load script reporting the p99 of `Server-Timing: access;dur` on the live-access endpoint (SC-005) in `apps/api/plane/tests/smoke/live_access_timing.py`
- [X] T137 [P] Review `apps/live/tests/integration/enforcement.test.ts` and `apps/api/plane/tests/contract/app/test_page_version_restore_app.py` against SC-010: every editing path (live, resync, restore, internal routes without the key) has a view-only and a no-access case
- [X] T138 Run `pnpm fix` then `pnpm check` and resolve every finding across `apps/live`, `apps/web`, `apps/space`, `packages/editor`, `packages/types`, `packages/services`, `packages/i18n`
- [X] T139 Run `pnpm --filter=@plane/i18n sync:check` and fix any locale under `packages/i18n/src/locales/` that is missing keys
- [X] T140 Run `cd apps/api && uv run ruff check .`, the migration lockfile test `apps/api/plane/tests/unit/db/test_migrations_lockfile.py`, and the copyright header check for all new `.py`, `.ts`, `.tsx` files
- [X] T141 Run the automated checks and manual scenarios 1–7 in `specs/001-live-coedit/quickstart.md`, raising `released_phase` one step at a time to confirm later capabilities stay hidden, and record the SC-002, SC-005, SC-007 and SC-008 measurements

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: depends on Foundational; blocks every later story (plan.md: "Phase 0 and 1 are prerequisites for everything else")
- **US2 – US7 (Phases 4–9)**: each depends on US1; release order is fixed by `released_phase`, build order is flexible as noted below
- **Polish (Phase 10)**: after the stories being shipped

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ──────────────┐
                              ├─▶ US3               │
                              ├─▶ US4 ─ ─ ─┐        │
                              ├─▶ US5 ◀─ ─ ┤(soft)  │
                              ├─▶ US6 ◀─ ─ ┘  ◀─────┘ (T127 needs the space view from US2)
                              └─▶ US7
```

- **US2**: needs only US1.
- **US3**: needs only US1; independent of US2.
- **US4**: needs only US1. Guest rendering of embeds uses the space view from US2 if present.
- **US5**: needs US1. Soft dependency on US4: versions store resolved embeds only when `embeds` is released (T105 checks the capability, so US5 can be built and tested first).
- **US6**: needs US1. Soft dependency on US4 for embeds in PDFs (same capability check in T122); T127 (guest download button) needs T064 from US2 — the published export route itself (T123) does not.
- **US7**: needs US1 only (write-ahead log and internal load).

### Within Each User Story

- Tests are written with the code they cover and must fail before it exists
- API models/serializers → API views/urls → live internal-API client → live extensions/services → live controllers → shared types/services → editor package → app UI → strings
- Tasks touching `apps/api/plane/internal/views/live.py`, `apps/live/src/services/internal-api.service.ts`, `apps/live/src/controllers/internal.controller.ts`, `apps/live/src/hocuspocus.ts`, `apps/api/plane/app/serializers/page.py`, `apps/api/plane/app/urls/page.py`, `packages/types/src/page/core.ts` and the `page.json` locale files are shared across stories: run them sequentially when stories are developed in parallel

### Parallel Opportunities

- Setup: T002–T005 together
- Foundational: T006 alongside T007→T008→T009 (same file, sequential); T011–T013 together; T017–T020 together; T023, T027 together; all of T028–T033 together
- Each story's test tasks are all [P]
- After US1: US2, US3, US4, US5 and US7 can be staffed in parallel, subject to the shared files listed above; US6 can start in parallel and pick up embeds when US4 lands

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Integration test in apps/live/tests/integration/multi-writer.test.ts"
Task: "Enforcement suite in apps/live/tests/integration/enforcement.test.ts"
Task: "Write-ahead log tests in apps/live/tests/extensions/write-ahead-log.test.ts"
Task: "Database extension tests in apps/live/tests/extensions/database.test.ts"
Task: "Internal description contract tests in apps/api/plane/tests/contract/app/test_internal_live_description_app.py"
Task: "Live notify task tests in apps/api/plane/tests/unit/bg_tasks/test_live_notify_task.py"

# Independent implementation files together:
Task: "internal.controller.ts with POST /internal/pages/:pageId/unavailable"
Task: "live_notify_task.py Celery task"
Task: "Server message types and parser in packages/editor"
```

## Parallel Example: User Story 2

```bash
Task: "Published-page anchor endpoint in apps/api/plane/space/views/page.py"
Task: "Presence types in packages/editor/src/types/collaboration.ts"
Task: "Caret extension in packages/editor/src/extensions/collaboration-caret/"
Task: "Presence strings in packages/i18n/src/locales/*/page.json"
```

## Parallel Example: User Story 3

```bash
Task: "offline-cache.ts helper in packages/editor/src/helpers/"
Task: "Sync-state types in packages/editor/src/types/collaboration.ts"
Task: "Resync integration test in apps/live/tests/integration/resync.test.ts"
```

## Parallel Example: User Story 4

```bash
Task: "Embed registry endpoints in apps/api/plane/app/views/page/embed.py"
Task: "page-embed-component node in packages/editor/src/extensions/page-embed/"
Task: "Resolved issue rendering in packages/editor/src/extensions/work-item-embed/"
Task: "PageEmbedService in packages/services/src/page/page-embed.service.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Scheduler tests in apps/live/tests/extensions/versions.test.ts"
Task: "Restore contract tests in apps/api/plane/tests/contract/app/test_page_version_restore_app.py"
Task: "Version types in packages/types/src/page/core.ts"
```

## Parallel Example: User Story 6

```bash
Task: "Template validator in apps/api/plane/utils/export_template_validator.py"
Task: "Template schema in apps/live/src/schema/export-template.ts"
Task: "PDF request schema in apps/live/src/schema/pdf-export.ts"
Task: "Renderers in apps/live/src/lib/pdf/"
```

## Parallel Example: User Story 7

```bash
Task: "Sync-point codec in apps/live/src/lib/sync-point.ts"
Task: "Catch-up schemas in apps/live/src/schema/catch-up.ts"
Task: "Catch-up types and client in packages/types and packages/services"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (switch, capabilities, access decision, internal API, migration)
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 with `released_phase = 1`; enforcement suite green
5. Release to a pilot workspace with `released_phase = 1`

### Incremental Delivery

Each later story is released by raising `released_phase` by one, in the spec's order: presence (2) → offline (3) → embeds (4) → versions (5) → export (6) → catch-up (7). After each: run that story's quickstart scenario with the phase set to its number and confirm higher capabilities stay hidden. Code for a later phase may merge earlier; it stays dark until its phase is released.

### Parallel Team Strategy

1. Everyone: Setup + Foundational, then US1 (API, live and client halves can be split).
2. After US1: one stream each for US2 (presence + space view), US3 (offline, mostly `packages/editor`), US4 (embeds), US5 (versions), with US7 as a small independent item; US6 follows US4 or runs alongside it.
3. Agree an owner for each shared file listed under "Within Each User Story" to avoid conflicts.

---

## Notes

- Decisions taken while generating tasks (nobody was available to ask):
  - **Tests are included** on the strength of `AGENTS.md` and plan.md's gate, although the spec does not ask for TDD.
  - **All schema changes are one foundational migration** (T006–T010), as plan.md states, even though `PageEmbed`, the `PageVersion` fields and `PageExportTemplate` are first used in US4, US5 and US6. Unused tables are inert until their phase is released.
  - **Version history between phases 1 and 4**: plan.md moves persistence to the internal store in phase 1 but the live version scheduler arrives in phase 5. T040 keeps the legacy version task running for workspaces whose `versions` capability is not yet released, and T102 stops it pruning for any workspace with the feature enabled, so "never pruned while the feature is on" (data-model.md) holds and no workspace is left without history. This needs the plan owner's confirmation.
  - **Catch-up path**: research R10 asks for the path to be aligned with the PRD at this step; the PRD was not available, so T133 uses the path in contracts/live-http.md. Confirm against the PRD before the mobile team builds on it.
  - **Mobile client** work (local queue, catch-up consumer) is outside this repository; T068 and T130 cover the server contracts it relies on.
  - **Publish links** are created by the Portal PRD; tests and quickstart seed `DeployBoard` rows directly (research R12).
- The open risks in research.md ("Open risks to review") are implemented as the spec states and are not mitigated by any task here; they remain for the product and security owners.
- `.specify/memory/constitution.md` is still the unfilled template, so no constitutional constraints were applied beyond `AGENTS.md`.
- [P] tasks touch different files and have no dependency on an incomplete task
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Decisions and results recorded during implementation (nobody was available to ask):
  - **Checklist gate**: `checklists/requirements.md` was 16/16 checked, so implementation proceeded without a prompt.
  - **T005**: `deployments/kubernetes/community` and `deployments/swarm/community` carry no `LIVE_SERVER_SECRET_KEY` manifest today, so there was nothing to extend there. The CLI compose file now also passes `LIVE_BASE_URL` / `LIVE_BASE_PATH` to the API (default `http://live:3000`), because restore and the change signals need the API to reach the live server.
  - **Cross-service details the contracts left open** (internal page-details fields, `versions/latest/`, `export-templates/default/`, the internal asset-URL route, `save_key` = `<page_id>:[pre:|res:]<48 hex of sha256(state vector)>`, restore pass-through of 404/409/423) were fixed during implementation and are covered by the contract tests on both sides.
  - **Guest cap (T057)** is counted per live-server instance from its open connections, not across instances.
  - **Content size limit (T072)** is `LIVE_DOCUMENT_MAX_BYTES` (default 5 MB, to be kept at or below the API's `FILE_SIZE_LIMIT`).
  - **Embed reconciliation (T084)** leaves registry rows younger than 2 minutes alone, so a store landing between registration and node insertion cannot drop a fresh embed.
  - **Legacy version task**: it read `page.description`, which does not exist on `Page`, and so created no versions; fixed to `description_json` as part of T102.
  - **T141 results**: automated suites — API pytest 2330 passed (Docker test stack); live Vitest 663 passed, 1 failed with Redis (`tests/integration/hocuspocus-v3.test.ts` title case: it edits the title through a server-side direct connection, which the unchanged `title-sync.ts` does not save; the suite is skipped without Redis); editor 143 passed; services 40 passed; `pnpm check` 56/56; `sync:check` in sync. Quickstart scenarios 1–7 and the feature-off path were driven programmatically against a real Django API and a real live server (sockets and HTTP, real session cookies) and passed after one fix (embed sources stored as HTML only resolved with empty content). **Not exercised**: the browser UI of `apps/web` and `apps/space`, image bytes inside PDFs against real object storage, two live instances in one end-to-end run, and stepping `released_phase` one phase at a time in the UI (capability gating per phase is covered by unit and contract tests only).
  - **Measurements**: SC-002 update-to-receipt across two instances p95 3.4–5.7 ms (n=40, integration test). SC-005 `Server-Timing: access;dur` p99 22.6 ms over HTTP on Django's development server in Docker (target not confirmed there); `resolve_page_access` in-process p99 7.2 ms — needs measuring on a production-like server with `apps/api/plane/tests/smoke/live_access_timing.py`. SC-007 issue change → `embeds_resolved` 0.42–0.53 s; page source edit ≈ 2.3 s. SC-008 restore request → every session restored ≈ 1.1 s end to end (155–178 ms inside the live server).
