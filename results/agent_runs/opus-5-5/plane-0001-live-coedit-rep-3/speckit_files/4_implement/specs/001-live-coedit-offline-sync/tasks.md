---

description: "Task list for Live Co-edit — Real-time Collaborative Editing & Offline Sync"
---

# Tasks: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit-offline-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (live-websocket-protocol.md, rest-api.md, access-events.md, export-template.schema.json), quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature with each package's existing framework, and plan gate G5 / research R14 define the test set: pytest via `docker-compose-test.yml` for `apps/api` (contract tests named `plane/tests/contract/app/test_*_app.py`, unit tests under `plane/tests/unit/`), vitest for `apps/live` and `packages/editor`. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (spec.md US1–US7, in priority order) so each story can be implemented and tested as its own increment. Rollout gating follows plan.md "Rollout phases": hardening is always on; user-facing behavior is behind `FEATURE_COEDIT` + `COEDIT_PHASES`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths. `data-model.md` references (e.g. `data-model.md PageVersion.kind`) are the canonical source of field constraints; they are not repeated here.

## Path Conventions

Monorepo (plan.md "Project Structure"): Django API in `apps/api/plane/`, Hocuspocus live server in `apps/live/src/` (tests in `apps/live/tests/`), editor in `packages/editor/src/`, shared types in `packages/types/src/`, web app in `apps/web/`, portal in `apps/space/`, strings in `packages/i18n/src/locales/<lang>/`.

**Rules that apply to every task** (not repeated per task): new `.py/.ts/.tsx` files start with the `COPYRIGHT.txt` header; JS deps use `catalog:` / `workspace:*`; migrations are generated only with `uv run python manage.py makemigrations db -n <name>` (from `apps/api`) and committed with `apps/api/migrations_lockfile.txt`; locale changes use the `translate` skill and must keep every locale's keys identical to `en`; page content never appears in logs.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration surface every story reads (research R7, R3, R8, R12)

- [X] T001 Add settings `FEATURE_COEDIT` (bool, env default off), `COEDIT_PHASES` (comma list parsed to a set of `presence,offline,embeds,versions,export,catchup`), `LIVE_SERVER_SECRET_KEY`, `PAGE_VERSION_RETENTION_DAYS=30`, `PAGE_VERSION_DAILY_RETENTION_DAYS=365`, `PAGE_CHANGE_RETENTION_DAYS=30` in apps/api/plane/settings/common.py
- [X] T002 [P] Extend the zod env schema with `FEATURE_COEDIT`, `COEDIT_PHASES`, `LIVE_SERVER_SECRET_KEY`, `LIVE_MAX_MESSAGE_BYTES` (2097152), `LIVE_MAX_DOCUMENT_BYTES` (10485760), `LIVE_MAX_MSGS_PER_SEC` (100), `LIVE_EXPORT_WORKERS` (2), `LIVE_EXPORT_QUEUE_MAX`, `LIVE_ASSET_ORIGINS` (comma list of origins) in apps/live/src/env.ts
- [X] T003 [P] Document the new variables with their defaults (same `LIVE_SERVER_SECRET_KEY` required in both apps) in apps/api/.env.example and apps/live/.env.example

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Flags, shared types, close codes, server-owned identity, audit logging and the signed API↔live channel that several stories build on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T004 [P] Contract test for `X-Plane-Live-Signature` verification (valid, expired > 60 s, wrong page id, tampered body, missing header → treated as unsigned and `coedit.signature_invalid` logged without body) per contracts/rest-api.md §A3 in apps/api/plane/tests/contract/app/test_live_signature_app.py
- [X] T005 [P] Vitest for HMAC signing (`t=<unix>,v1=<hex>` over `t + "." + page_id + "." + sha256(body)`, byte-for-byte compatible with the Python verifier) in apps/live/tests/lib/live-signature.test.ts

### Implementation for Foundational

- [X] T006 Expose `is_coedit_enabled` and `coedit_phases` (instance config key `FEATURE_COEDIT` overriding the env default, research R7) in the instance configuration variables under apps/api/plane/utils/instance_config_variables/ and the instance config response under apps/api/plane/license/api/views/ (contracts/rest-api.md §A11)
- [X] T007 [P] Add `is_coedit_enabled: boolean` and `coedit_phases: string[]` to `IInstanceConfig` in packages/types/src/instance/base.ts
- [X] T008 [P] Create shared co-edit types in packages/types/src/page/coedit.ts (exported from packages/types/src/page/index.ts): `CoeditServerMessage`, `CoeditClientMessage`, `CoeditAwarenessState` exactly as contracts/live-websocket-protocol.md §4–§5, `TSyncStatus` (`data-model.md` §4 `SyncStatus`), `TQuarantineReason` (`data-model.md` §4 `plane-coedit-quarantine.reason`), and `ECoeditCloseCode` (1007, 1009, 4001, 4004, 4005, 4006)
- [X] T009 [P] Create the `plane.security` audit logger helper `log_security_event(event, **fields)` (JSON via python-json-logger; rejects/strips any `content`/`description_*` keys) in apps/api/plane/utils/security_log.py and register the logger in apps/api/plane/settings/common.py LOGGING
- [X] T010 [P] Implement `verify_live_signature(request, page_id) -> bool` (constant-time compare, ≤ 60 s skew, logs `coedit.signature_invalid` via security_log on failure) in apps/api/plane/utils/live_signature.py
- [X] T011 [P] Implement `signLivePayload(pageId, body)` returning the `X-Plane-Live-Signature` header value using `env.LIVE_SERVER_SECRET_KEY` in apps/live/src/lib/live-signature.ts
- [X] T012 [P] Add close codes `INVALID_DATA 1007`, `MESSAGE_TOO_BIG 1009`, `ACCESS_REVOKED 4004`, `SESSION_EXPIRED 4005`, `RATE_LIMITED 4006` (contracts/live-websocket-protocol.md §2) to `CloseCode` in apps/live/src/types/admin-commands.ts
- [X] T013 [P] Extend `HocusPocusServerContext` into `CoeditConnectionContext` with `data-model.md CoeditConnectionContext.userId`, `.profile`, `.audience`, `.workspaceSlug`, `.projectId`, `.access` (typed as `data-model.md AccessState.level`, `.validatedAt`, `.consecutiveFailures`, `.inFlight`), `.rate`, `.contributedSinceStore` in apps/live/src/types/index.ts
- [X] T014 Capture the server-owned profile in `onAuthenticate`: require token `id` to equal `/api/users/me/`.id, set `context.profile` from `/users/me` (`data-model.md CoeditConnectionContext.profile`; email is never stored), `context.audience="member"`, `context.projectId` only from the `live-access` response, and log `coedit.connection_rejected` (no content) on every refusal with the uniform reason "Page access denied" in apps/live/src/lib/auth.ts (depends on T013)
- [X] T015 [P] Add a `coedit.*` stateless router: zod-parse inbound `CoeditClientMessage`, dispatch to registered handlers, ignore unknown `coedit.*` types with a warning, and provide `sendCoedit(connection, CoeditServerMessage)` in apps/live/src/lib/stateless.ts
- [X] T016 [P] Add `isCoeditEnabled()` / `isCoeditPhaseEnabled(phase)` helpers reading `env.FEATURE_COEDIT` / `env.COEDIT_PHASES` in apps/live/src/lib/coedit-flags.ts
- [X] T017 [P] Add `useCoeditFlags()` hook returning `{ enabled, isPhaseEnabled(phase) }` from the instance store's `is_coedit_enabled` / `coedit_phases` in apps/web/hooks/use-coedit-flags.ts

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Multiple people edit the same page live (Priority: P1) 🎯 MVP

**Goal**: Multi-writer editing with per-message access enforcement, ≤ 30 s revalidation, immediate access-change events across nodes, lock/archive read-only, and size/flood limits (FR-001–FR-008). Server hardening is always on; access-changed messaging is behind `FEATURE_COEDIT`.

**Independent Test**: quickstart.md scenarios 1–4 and 16 — two editors on two live nodes converge; a read-only viewer's forced edit is rejected and reverted; removing/downgrading an editor or locking the page takes effect within 30 s (also with Redis pub/sub paused); a 3 MiB frame gets 1009 and a flood gets `coedit.throttled` then 4006.

### Tests for User Story 1 ⚠️

- [X] T018 [P] [US1] Contract test for `live-access` returning `role`, `is_locked`, `is_archived`, `read_only=true` for locked/archived pages, uniform 404 for missing/wrong-workspace/unreadable, 401 without session (contracts/rest-api.md §A1) in apps/api/plane/tests/contract/app/test_page_live_access_app.py
- [X] T019 [P] [US1] Contract test that every emitter in contracts/access-events.md publishes the specified `event` and scope fields on `plane:live:access` only after commit (mock `redis_instance().publish`; rolled-back transaction publishes nothing; publish failure does not fail the request) in apps/api/plane/tests/contract/app/test_access_event_app.py
- [X] T020 [P] [US1] Vitest for AccessGuard: revalidation every 20 s ± 5 s, coalescing per `(userId, pageId)`, outcomes (unchanged / read_only flip / 404 → 4004 / 401 or user mismatch → 4005 / two transport failures → read), stale > 30 s rejects writes, `connection.readOnly === (level !== "edit")`, Redis event triggers immediate revalidation and never grants access, unknown event/`v` ignored, message size → 4001, flood → `coedit.throttled` then 4006 (fake timers) in apps/live/tests/extensions/access-guard.test.ts
- [X] T021 [P] [US1] Integration test with two real `@hocuspocus/provider` clients against a real server + Redis: concurrent same-sentence edits converge; read-only client's update is dropped, never stored/forwarded, and it receives `coedit.edit_rejected`; mocked `live-access` flip to 404 closes with 4004 within 30 s using fake timers in apps/live/tests/integration/coedit.test.ts

### Implementation for User Story 1

- [X] T022 [US1] Extend `PageLiveAccessEndpoint` to return `role`, `is_locked`, `is_archived` and set `read_only=true` when locked or archived, reading from the primary DB, using the read/edit rules in `data-model.md` §1.1 "Access rules"; update the docstring that explained why lock/archive were excluded in apps/api/plane/app/views/page/live.py
- [X] T023 [P] [US1] Implement `publish_access_event(event, workspace_id, project_id=None, page_id=None, user_id=None)` that registers a `transaction.on_commit` publish of the contracts/access-events.md message (`v: 1`, ≤ 1 KiB) to `plane:live:access` via `plane.settings.redis.redis_instance()`, logging failures to `plane.security` without raising, in apps/api/plane/utils/live_events.py
- [X] T024 [US1] Publish `page_access_changed`, `page_locked`/`page_unlocked`, `page_archived`/`page_unarchived` (one per affected page including descendants) and `page_deleted` (destroy and move between projects) from `PageViewSet` in apps/api/plane/app/views/page/base.py (depends on T023)
- [X] T025 [P] [US1] Publish `project_member_changed` on project member role update, deactivate, remove and leave in apps/api/plane/app/views/project/member.py (depends on T023)
- [X] T026 [P] [US1] Publish `project_guest_view_changed` when `guest_view_all_features` changes on project update in apps/api/plane/app/views/project/base.py (depends on T023)
- [X] T027 [P] [US1] Publish `workspace_member_removed` on workspace member remove/leave/deactivate in apps/api/plane/app/views/workspace/member.py (depends on T023)
- [X] T028 [P] [US1] Publish `user_deactivated` on account deactivation in apps/api/plane/app/views/user/base.py (depends on T023)
- [X] T029 [P] [US1] Publish `session_revoked` on sign-out in apps/api/plane/authentication/views/app/signout.py and apps/api/plane/authentication/views/space/signout.py, and on password change in the password views under apps/api/plane/authentication/views/ (depends on T023)
- [X] T030 [P] [US1] Extend the `live-access` response typing with `role`, `is_locked`, `is_archived` and add a `revalidateAccess(cookie, workspaceSlug, pageId)` call returning `ok | read_only | not_found | unauthorized | transport_error` in apps/live/src/services/user.service.ts
- [X] T031 [US1] Implement the `AccessGuard` extension in apps/live/src/extensions/access-guard.ts: initialise `data-model.md AccessState` on `onAuthenticate`/`connected`; per-connection revalidation timer (20 s ± 5 s jitter, one in-flight check per `(node, userId, pageId)`) following the `data-model.md` §2.1 state machine and both invariants; on level change set `connection.readOnly` and send `coedit.access_changed` with the matching `reason`; on revoke send `force_close` (`access_revoked` / `session_expired`) then close 4004/4005; subscribe to `plane:live:access` with the `redisManager` ioredis subscriber and immediately revalidate matched connections per the contracts/access-events.md table (rules 1–3); log `coedit.access_revoked` (depends on T013, T014, T030)
- [X] T032 [US1] Add `beforeHandleMessage` enforcement to apps/live/src/extensions/access-guard.ts: reject any message while `data-model.md AccessState.level` is `revoked` or stale; for Sync Step 2/Update from a read-only connection drop it, send `coedit.edit_rejected {reason}` and log `coedit.change_rejected`; reject updates that would push `encodeStateAsUpdate(doc)` size (cached, refreshed in `onChange`) past `LIVE_MAX_DOCUMENT_BYTES` with close 4001; sliding-window rate counter (`data-model.md CoeditConnectionContext.rate`) above `LIVE_MAX_MSGS_PER_SEC` for 10 s → `coedit.throttled` + reject updates, 5 s more → close 4006; decode errors → close 1007 (depends on T031)
- [X] T033 [P] [US1] Set `wsOptions.maxPayload = env.LIVE_MAX_MESSAGE_BYTES` on the express-ws instance in apps/live/src/server.ts
- [X] T034 [US1] Register `AccessGuard` before the database extension (and after logger) in apps/live/src/extensions/index.ts and wire it in apps/live/src/hocuspocus.ts (depends on T031, T032)
- [X] T035 [US1] Handle `coedit.access_changed` (toggle editable), `coedit.edit_rejected` (discard local divergent state and resync from the server so the view returns to authoritative content), `coedit.throttled` and `force_close` 4004/4005 (stop reconnecting; expose an `accessState` callback) in packages/editor/src/hooks/use-yjs-setup.ts
- [X] T036 [P] [US1] Add a vitest case for `edit_rejected` resync and 4004 no-reconnect handling in packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts
- [X] T037 [US1] Add `accessLevel` / `accessChangeReason` observables and actions fed by the editor callbacks to apps/web/store/pages/base-page.ts
- [X] T038 [US1] Create the "access changed" banner (propel/blocks components; read-only vs. removed wording; sign-in prompt for session expiry), shown only when `useCoeditFlags().enabled`, in apps/web/components/pages/editor/access-changed-banner.tsx and mount it in the page editor root under apps/web/components/pages/editor/
- [X] T039 [P] [US1] Add `en` strings for access-changed, read-only, session-expired and throttled messages to packages/i18n/src/locales/en/page.json and propagate the same keys to every other locale under packages/i18n/src/locales/*/page.json

**Checkpoint**: User Story 1 is fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Edit offline and merge on reconnect (Priority: P1)

**Goal**: Durable offline editing with a four-state sync indicator, server-attributed replay, idempotent merge with no age cutoff, and client-side quarantine with copy/download when edits cannot be applied (FR-009–FR-014). UI gated by `COEDIT_PHASES` `offline`.

**Independent Test**: quickstart.md scenarios 5–7 — offline edits survive tab close and merge with a colleague's online edits on reconnect; contributors include the reconnecting user; after a downgrade or page deletion nothing is applied and Copy/Download returns the offline text; 14-day-old edits still merge.

### Tests for User Story 2 ⚠️

- [X] T040 [P] [US2] Vitest for `SyncStatusManager` transitions between `synced | syncing | offline_unsynced | sync_failed` from provider status, `unsyncedChanges` and `navigator.onLine` in packages/editor/src/core/sync/__tests__/sync-status.test.ts
- [X] T041 [P] [US2] Vitest for the quarantine store (save with each reason, list, dismiss, HTML/Markdown export, never auto-replayed) using an in-memory IndexedDB shim in packages/editor/src/core/sync/__tests__/quarantine.test.ts
- [X] T042 [P] [US2] Contract test that signed `contributors` on the description PATCH are added to Redis set `page:{id}:contributors` (1-day TTL) while unsigned `contributors`/author fields are ignored and `request.user` is used instead in apps/api/plane/tests/contract/app/test_page_description_signed_app.py
- [X] T043 [P] [US2] Integration test: a client that edited while disconnected reconnects and its diff merges with concurrent edits; replaying the same update twice changes nothing; the database extension reports only the authenticated user id as contributor; reconnect as read-only yields `coedit.edit_rejected` and nothing is stored, in apps/live/tests/integration/offline-replay.test.ts

### Implementation for User Story 2

- [X] T044 [P] [US2] Implement `SyncStatusManager` (subscribe/unsubscribe, current `TSyncStatus`) in packages/editor/src/core/sync/sync-status.ts
- [X] T045 [P] [US2] Implement the `plane-coedit-quarantine` IndexedDB store keyed `[pageId, createdAt]` with records per `data-model.md` §4 `plane-coedit-quarantine` (`pageId`, `workspaceSlug`, `reason`, `update`, `html`, `createdAt`), plus `quarantineLocalState(doc, serverStateVector, reason)` computing `Y.encodeStateAsUpdate(localDoc, serverStateVector)` and `exportQuarantine(entry, "html" | "md")` in packages/editor/src/core/sync/quarantine.ts
- [X] T046 [US2] Update packages/editor/src/hooks/use-yjs-setup.ts: never send updates before `authenticated`; wire `SyncStatusManager`; on `coedit.edit_rejected`, `coedit.access_changed {level:"read"}` with unsynced changes, close 4004 (`access_lost`), close 4001 (`too_large`) or page-not-found on reconnect (`page_deleted`), quarantine the local diff, clear the page's `y-indexeddb` database and reload server state; on 1009 split queued diffs into chunks under `LIVE_MAX_MESSAGE_BYTES` and retry once before quarantining `too_large`; on 4005 keep IndexedDB and surface sign-in; on 4006 reconnect after 10 s; expose `onSyncStatusChange` and `onQuarantine` callbacks (replaces the simple resync from T035 when the `offline` phase is enabled) (depends on T044, T045)
- [X] T047 [US2] Track `data-model.md CoeditConnectionContext.contributedSinceStore` on accepted updates and send the set of contributing `userId`s as `contributors` with an `X-Plane-Live-Signature` header (via `signLivePayload`) on the description PATCH in apps/live/src/extensions/database.ts
- [X] T048 [US2] Accept `contributors` on the description PATCH only when `verify_live_signature` passes and add them (else `request.user.id`) to Redis set `page:{id}:contributors` with 1-day TTL; ignore any author identity in the body, in apps/api/plane/app/views/page/base.py (`PagesDescriptionViewSet`)
- [X] T049 [US2] Add `syncStatus` and `quarantinedEntries` observables plus `dismissQuarantine` action to apps/web/store/pages/base-page.ts, fed by the editor callbacks
- [X] T050 [P] [US2] Replace the two badges with a four-state indicator (synced / syncing / "offline — changes saved on this device" / sync failed) shown when the `offline` phase is enabled in apps/web/components/pages/header/offline-badge.tsx and apps/web/components/pages/header/syncing-badge.tsx
- [X] T051 [P] [US2] Create the quarantine banner explaining the reason (access changed / page deleted / too large) with Copy and Download (.html / .md) actions and Dismiss, in apps/web/components/pages/editor/quarantine-banner.tsx and mount it in the page editor root
- [X] T052 [P] [US2] Add `en` strings for the sync states and quarantine reasons/actions to packages/i18n/src/locales/en/page.json and the same keys to every other locale

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - See who is on the page (presence) (Priority: P2)

**Goal**: Server-sanitized presence (identity from the server, no contact data), cursors/selections/section, 10-minute in-memory recent activity, guest anonymity on published pages, and a read-only portal viewer (FR-015–FR-020). UI gated by `COEDIT_PHASES` `presence`; sanitization is always on.

**Independent Test**: quickstart.md scenarios 8–9 — three members see each other's real names/cursors; a spoofed `user.name`/`user.email` is overwritten and no email is in any frame; a late joiner gets presence plus recent activity; an anonymous guest on the published page sees only a viewer count and receives no Awareness frames.

### Setup for User Story 3

- [X] T053 [US3] Add `@tiptap/extension-collaboration-caret` 3.31.3 to the catalog in pnpm-workspace.yaml and as `catalog:` in packages/editor/package.json, then run `pnpm install`

### Tests for User Story 3 ⚠️

- [X] T054 [P] [US3] Vitest for the presence sanitizer: `user` overwritten from `data-model.md CoeditConnectionContext.profile` (fields per `data-model.md PresenceEntry.user.id`, `.user.name`, `.user.avatar`, `.user.color`), unknown keys dropped, `data-model.md PresenceEntry.section` length enforced, `PresenceEntry.cursor` passed through opaque, 16 KiB cap, clientID bound to first connection, recent-activity expiry after 10 min, `coedit.presence_snapshot` on join, guest awareness dropped in apps/live/tests/extensions/presence.test.ts
- [X] T055 [P] [US3] Vitest that a guest socket's `send` drops every Awareness frame and still receives sync and `coedit.viewers` in apps/live/tests/extensions/guest-socket-filter.test.ts
- [X] T056 [P] [US3] Contract test for `GET public/anchor/{anchor}/pages/live-access/`: 200 with `read_only: true` only for a live `DeployBoard(entity_name="page")`, 404 otherwise; and `deploy_board_changed` publishing on publish/unpublish, in apps/api/plane/tests/contract/app/test_public_page_live_access_app.py

### Implementation for User Story 3

- [X] T057 [P] [US3] Implement `PublicPageLiveAccessEndpoint` (contracts/rest-api.md §A2) in apps/api/plane/space/views/page.py, route it in new apps/api/plane/space/urls/page.py and include it from apps/api/plane/space/urls/__init__.py
- [X] T058 [P] [US3] Publish `deploy_board_changed` (workspace, page) on page publish/unpublish in the deploy-board view in apps/api/plane/app/views/project/base.py
- [X] T059 [P] [US3] Add `publicPageLiveAccess(anchor)` to apps/live/src/services/user.service.ts
- [X] T060 [US3] Add `published_page` to `USER_DOCUMENT_TYPES` and its `onAuthenticate` branch (requires `anchor`, calls the public live-access, always `readOnly`, `data-model.md CoeditConnectionContext.audience` = `guest`, no profile) in apps/live/src/lib/auth.ts; revalidate guest connections on `deploy_board_changed` in apps/live/src/extensions/access-guard.ts (depends on T057, T059)
- [X] T061 [US3] Implement apps/live/src/extensions/presence.ts: `sanitizeAwareness(message, connection)` per research R4 steps 1–5 producing `data-model.md PresenceEntry` (server-written `user`, color from `hash(userId)` palette), applying via `applyAwarenessUpdate(..., connection)`; per-document `data-model.md RecentActivityEntry` map (in memory, 10-min expiry, leave events propagated with `broadcastToDocument` stateless messages, nothing written to Redis keys or DB); send `coedit.presence_snapshot` to joiners; send `coedit.viewers` (total to guests, guest count to members) on connect/disconnect
- [X] T062 [US3] Call `sanitizeAwareness` from `AccessGuard.beforeHandleMessage` for Awareness messages (drop for guests) and register the presence extension in apps/live/src/extensions/access-guard.ts and apps/live/src/extensions/index.ts (depends on T061)
- [X] T063 [US3] Wrap guest sockets' `send` to drop outbound Awareness frames in apps/live/src/controllers/collaboration.controller.ts
- [X] T064 [US3] Create the caret/selection extension using `@tiptap/extension-collaboration-caret` (labels with name + color) and section tracking (nearest heading id/text, truncated per `data-model.md PresenceEntry.section`) written to awareness `section`, in packages/editor/src/extensions/collaboration-caret.ts and add it to the collaborative editor extensions when presence is enabled (depends on T053)
- [X] T065 [P] [US3] Add `avatar` to `TUserDetails` (display-only; server overwrites) in packages/editor/src/types/config.ts
- [X] T066 [US3] Handle `coedit.presence_snapshot` and `coedit.viewers` and expose awareness states via an `onPresenceChange` callback in packages/editor/src/hooks/use-yjs-setup.ts
- [X] T067 [US3] Add `presentUsers`, `recentActivity` and `guestCount` observables to apps/web/store/pages/page-editor-info.ts
- [X] T068 [US3] Create the presence strip (avatars, names, current section tooltip, anonymous "Guest" entries, recent-activity popover) in apps/web/components/pages/header/presence-strip.tsx and mount it in apps/web/components/pages/header/root.tsx when the `presence` phase is enabled
- [X] T069 [P] [US3] Create `PublishedPageStore` (connection status, viewer count) in apps/space/store/published-page.store.ts and register it in apps/space/store/root.store.ts
- [X] T070 [US3] Create the read-only published page viewer that connects with `documentType=published_page&anchor=<anchor>` using the read-only document editor and shows only the viewer count in apps/space/app/[workspaceSlug]/pages/[anchor]/page.tsx (depends on T069)
- [X] T071 [P] [US3] Add `en` strings for the presence strip, recent activity, "Guest" and viewer count to packages/i18n/src/locales/en/page.json (and space strings to the namespace used by apps/space) with the same keys in every locale

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - Restore a previous version (Priority: P2)

**Goal**: Deduplicated active/idle version capture with contributors and retention, read-only preview, restore through the live connection with fresh authorization, pre-restore snapshot and page activity (FR-021–FR-028). Gated by `COEDIT_PHASES` `versions`.

**Independent Test**: quickstart.md scenario 10 — after 3 min editing + 2 min idle exactly one version appears across 2 nodes; restoring an earlier version while ed2 types converges both clients, creates a `pre_restore` version and a "restored" activity; a viewer's restore is refused.

### Tests for User Story 4 ⚠️

- [X] T072 [P] [US4] Unit tests for `capture_page_version`: active capture after ≥ 10 min, idle capture only when its Redis token is current, skip when `content_hash` unchanged, one version under concurrent tasks (row lock), contributors drained from Redis in apps/api/plane/tests/unit/bg_tasks/test_page_version_capture.py
- [X] T073 [P] [US4] Unit tests for `prune_page_versions` (keep all < 30 days, newest per day up to 365 days, never delete `pre_restore` < 30 days, settings respected) in apps/api/plane/tests/unit/bg_tasks/test_page_retention.py
- [X] T074 [P] [US4] Contract tests for restore (201 body, `pre_restore` version, `PageActivity`, audit line; 404 uniform without read; 403 `PAGE_EDIT_FORBIDDEN` read-only; 400 `PAGE_LOCKED`/`PAGE_ARCHIVED`) and for version list fields (`kind`, `capture_reason`, contributors without email, `restored_from`) and activity list (read access required) in apps/api/plane/tests/contract/app/test_page_restore_app.py
- [X] T075 [P] [US4] Vitest for the restore handler: flushes the debounced store, calls the API with the user's cookie (never the cached level), applies via `updateYFragment` with origin `restore`, broadcasts `coedit.restored`, maps 403/404/400 to `coedit.restore_result {ok:false}`, ≤ 1 in flight per connection; integration case with a concurrent typist converging in apps/live/tests/extensions/restore.test.ts

### Implementation for User Story 4

- [X] T076 [US4] Add `data-model.md PageVersion.kind`, `PageVersion.capture_reason`, `PageVersion.content_hash`, `PageVersion.contributors`, `PageVersion.restored_from` and the indexes listed under `data-model.md` §1.2 to `PageVersion` in apps/api/plane/db/models/page.py, then generate migration `page_version_coedit_fields` under apps/api/plane/db/migrations/ with apps/api/migrations_lockfile.txt
- [X] T077 [US4] Add the `PageActivity` model with `data-model.md PageActivity.page`, `PageActivity.workspace`, `PageActivity.project`, `PageActivity.actor`, `PageActivity.verb`, `PageActivity.metadata`, `PageActivity.epoch` (`db_table = "page_activities"`, ordered `-created_at`) in apps/api/plane/db/models/page.py, export it from apps/api/plane/db/models/__init__.py, and generate migration `page_activity` (depends on T076)
- [X] T078 [US4] Replace `track_page_version` with `capture_page_version(page_id, reason)` implementing research R8 (active ≥ 10 min, idle token `page:{id}:idle_token`, `transaction.atomic()` + `select_for_update`, sha256 skip, drain `page:{id}:contributors` into `data-model.md PageVersion.contributors`, set `PageVersion.owned_by` to the last contributor) and remove the max-20 rule in apps/api/plane/bgtasks/page_version_task.py (depends on T076)
- [X] T079 [US4] Schedule `capture_page_version(reason="active")` and the idle `apply_async(countdown=120)` with a fresh idle token on each description PATCH, replacing the `track_page_version` call, in apps/api/plane/app/views/page/base.py (depends on T078)
- [X] T080 [P] [US4] Implement `prune_page_versions` per `data-model.md` §1.2 "Retention" in apps/api/plane/bgtasks/page_retention_task.py and add a daily entry to `app.conf.beat_schedule` in apps/api/plane/celery.py (beat schedule lives in celery.py, not settings)
- [X] T081 [P] [US4] Extend the page version serializers with `kind`, `capture_reason`, `restored_from` and `contributors` expanded to `[{id, display_name, avatar_url}]` (no email), and add `PageActivitySerializer` (actor `{id, display_name, avatar_url}`, `metadata`) in apps/api/plane/app/serializers/page.py (depends on T076, T077)
- [X] T082 [US4] Add `PageVersionRestoreEndpoint` per contracts/rest-api.md §A5 (fresh edit check from primary DB, page row lock, `PageVersion(kind="pre_restore", restored_from=…)`, `PageActivity(verb="restored", metadata={source_version_id, pre_restore_version_id})`, `coedit.restore` audit log) and return the new fields from list/detail in apps/api/plane/app/views/page/version.py (depends on T081)
- [X] T083 [P] [US4] Add `PageActivityEndpoint` (read access, cursor-paginated) per contracts/rest-api.md §A6 in apps/api/plane/app/views/page/activity.py (depends on T081)
- [X] T084 [US4] Route `…/versions/{version_id}/restore/` and `…/pages/{page_id}/activity/` in apps/api/plane/app/urls/page.py and export the views from apps/api/plane/app/views/__init__.py (depends on T082, T083)
- [X] T085 [US4] Implement the `coedit.restore` handler per research R9 steps 2–5 (refuse for non-edit connections with `reason:"forbidden"`, log `coedit.restore`) in apps/live/src/extensions/restore.ts and register it with the stateless router in apps/live/src/lib/stateless.ts and apps/live/src/extensions/index.ts
- [X] T086 [P] [US4] Add `TPageVersion` fields (`kind`, `capture_reason`, `contributors`, `restored_from`) and `TPageActivity` to packages/types/src/page/core.ts
- [X] T087 [US4] Add a `restoreVersion(versionId)` method that sends `coedit.restore` with a `request_id` and resolves on `coedit.restore_result`, plus `coedit.restored` handling (notify) in packages/editor/src/hooks/use-yjs-setup.ts
- [X] T088 [US4] Add `restoreVersion` action and `lastRestore` state to apps/web/store/pages/base-page.ts, and `fetchActivity` to apps/web/services/page/project-page.service.ts
- [X] T089 [US4] Show contributors and capture reason in the version list and a restore confirmation (enabled only with edit access while connected; shows refusal reasons) in apps/web/components/pages/version/root.tsx and apps/web/components/pages/version/main-content.tsx
- [X] T090 [P] [US4] Create the page activity tab listing "restored" entries with actor, time and source version in apps/web/components/pages/navigation-pane/tab-panels/activity.tsx and register it in apps/web/components/pages/navigation-pane/tab-panels/root.tsx and index.ts
- [X] T091 [P] [US4] Add `en` strings for version metadata, restore confirm/result and activity to packages/i18n/src/locales/en/page.json with the same keys in every locale

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Live embeds of other pages and work items (Priority: P3)

**Goal**: Page and work-item embeds resolved with the viewer's own access, a uniform restricted placeholder, depth ≤ 3 with cycle detection, < 5 s page-embed updates, and the published-audience rule for guests (FR-029–FR-033). Gated by `COEDIT_PHASES` `embeds`.

**Independent Test**: quickstart.md scenario 11 — ed2 sees B's embed update within 5 s; ed1 and the viewer get the identical placeholder and B's title is absent from every response; A → B → A and depth > 3 render as links.

### Tests for User Story 5 ⚠️

- [X] T092 [P] [US5] Contract tests for `POST workspaces/{slug}/embeds/resolve/` (identical `restricted` body for no access / missing / deleted / archived / other workspace; ≤ 50 refs, dedupe, order preserved; `ETag`/304; 120/min throttle) and `POST public/anchor/{anchor}/embeds/resolve/` (ok only for sources with their own live DeployBoard) in apps/api/plane/tests/contract/app/test_embeds_resolve_app.py
- [X] T093 [P] [US5] Vitest for the embed resolver (depth > 3 → link, repeated ancestor key → link, each level resolved separately) in packages/editor/src/extensions/page-embed/__tests__/resolver.test.ts

### Implementation for User Story 5

- [X] T094 [US5] Implement `EmbedResolveEndpoint` per contracts/rest-api.md §A7 using the same read rules as the page and work-item read endpoints (`data-model.md` §1.1 "Access rules" for pages), with a 120/min user throttle, in apps/api/plane/app/views/page/embed.py and route it in apps/api/plane/app/urls/workspace.py
- [X] T095 [P] [US5] Implement the public anchor embeds resolve per contracts/rest-api.md §A8 in apps/api/plane/space/views/page.py and route it in apps/api/plane/space/urls/page.py
- [X] T096 [P] [US5] Add `TEmbedRef` / `TEmbedResolveResult` types to packages/types/src/page/core.ts
- [X] T097 [P] [US5] Add `resolveEmbeds(workspaceSlug, refs, etag?)` client in apps/web/services/page/page-embed.service.ts and export it from apps/web/services/page/index.ts
- [X] T098 [US5] Create the `page-embed` tiptap node storing only `{entity_type, entity_id, workspace_slug?}` attrs, its node view (restricted placeholder "This content is unavailable or you don't have access to it.", link fallback), the depth/ancestor-set resolver, and a read-only multiplexed `HocuspocusProvider` for the source page using the viewer's identity (not persisted to IndexedDB) in packages/editor/src/extensions/page-embed/ (extension.tsx, node-view.tsx, resolver.ts, read-only-provider.ts, index.ts)
- [X] T099 [US5] Render the restricted placeholder for `restricted` results and poll `resolveEmbeds` every 4 s while visible with `If-None-Match` in packages/editor/src/extensions/work-item-embed/extension.tsx
- [X] T100 [US5] Register `page-embed` and an insert command whose picker uses the existing access-scoped page/work-item search in packages/editor/src/extensions/document-extensions.tsx and packages/editor/src/extensions/slash-commands/
- [X] T101 [US5] Supply embed handlers (search, resolve, enabled only for the `embeds` phase) to the editor in apps/web/hooks/pages/use-extended-editor-extensions.ts and to the version preview in apps/web/components/pages/version/editor.tsx so previews resolve embeds for the viewer
- [X] T102 [P] [US5] Add `en` strings for embed insert, placeholder and link fallback to packages/i18n/src/locales/en/editor.json with the same keys in every locale

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P3)

**Goal**: Isolated, bounded PDF rendering with SSRF-safe images, per-exporter embeds, admin-managed declarative templates, and a guest portal download (FR-034–FR-038). The SSRF guard and worker pool are always on; templates, embeds-in-PDF and portal download are gated by `COEDIT_PHASES` `export`.

**Independent Test**: quickstart.md scenarios 12–14 — only the uploaded and public HTTPS images are embedded, blocked ones are captioned links with `export.fetch_blocked` logs and no private-IP connections; admin templates fill all 5 fields, non-admin/oversized/invalid templates are rejected; 250-page/120-image exports return 422 and concurrent exports do not slow typing.

### Setup for User Story 6

- [X] T103 [US6] Run `uv add jsonschema==4.26.0` in apps/api to promote it to a direct dependency (commit apps/api/pyproject.toml and apps/api/uv.lock)

### Tests for User Story 6 ⚠️

- [X] T104 [P] [US6] Vitest for `safeFetch`: rejects http, non-default port, loopback/RFC1918/ULA/link-local/169.254.169.254/CGNAT/multicast/unspecified/IPv4-mapped IPv6, DNS rebinding (pinned lookup), redirect to private IP, > 3 redirects, > 10 MiB body, > 40 MP, unsupported type; accepts a public PNG in apps/live/tests/lib/safe-fetch.test.ts
- [X] T105 [P] [US6] Vitest for template zod validation and literal placeholder fill (only the 5 fields; `{{secret}}` rejected; no expression evaluation) and fallback header in apps/live/tests/lib/pdf/template.test.ts
- [X] T106 [P] [US6] Vitest for the worker pool (60 s timeout terminates worker → `EXPORT_TIMEOUT`, queue cap → `EXPORT_QUEUE_FULL`, image and page limits → `EXPORT_LIMIT_EXCEEDED`, embed restricted placeholder and depth/cycle) in apps/live/tests/services/pdf-export/worker-pool.test.ts
- [X] T107 [P] [US6] Contract tests for page export templates (members list/retrieve; non-admin write → 403; schema violation → 400 `TEMPLATE_INVALID`; > 1 MiB → 413; one default per workspace; unique name; soft delete; `export.template_changed` audit line) in apps/api/plane/tests/contract/app/test_page_export_template_app.py

### Implementation for User Story 6

- [X] T108 [US6] Create `PageExportTemplate` with `data-model.md PageExportTemplate.workspace`, `PageExportTemplate.name`, `PageExportTemplate.definition`, `PageExportTemplate.is_default`, `PageExportTemplate.schema_version` (including the per-workspace name uniqueness and partial default constraint) in apps/api/plane/db/models/page_export_template.py, export it from apps/api/plane/db/models/__init__.py, and generate migration `page_export_template`
- [X] T109 [US6] Copy specs/001-live-coedit-offline-sync/contracts/export-template.schema.json to apps/api/plane/app/serializers/schemas/page_export_template_v1.json and add `PageExportTemplateSerializer` validating `data-model.md PageExportTemplate.definition` with `jsonschema` and the serialized-size limit (413 when exceeded) in apps/api/plane/app/serializers/page.py (depends on T103, T108)
- [X] T110 [US6] Implement `PageExportTemplateViewSet` per contracts/rest-api.md §A10 (writes require active workspace ADMIN; each write logs `export.template_changed` with actor, template id, action) in apps/api/plane/app/views/workspace/export_template.py and route it in apps/api/plane/app/urls/workspace.py (depends on T109)
- [X] T111 [P] [US6] Add the public page content endpoint (published page description by anchor, 404 unless a live page DeployBoard exists) used by the portal export in apps/api/plane/space/views/page.py and apps/api/plane/space/urls/page.py
- [X] T112 [P] [US6] Implement `safeFetch(url, limits)` per research R12 "External images" (BlockList, single DNS resolution with pinned `lookup`, manual redirects re-checked, streamed size cap, 10 s timeout, `sharp` type sniff with `limitInputPixels`) returning a buffer or a typed failure, logging `export.fetch_blocked` without content, in apps/live/src/lib/safe-fetch.ts
- [X] T113 [P] [US6] Implement the zod mirror of contracts/export-template.schema.json, the 1 MiB check and literal fill of `{{page_title}}`, `{{export_date}}`, `{{page_author}}`, `{{workspace_name}}`, `{{exported_by}}` in apps/live/src/lib/pdf/template.ts
- [X] T114 [P] [US6] Implement the PDF embed renderer (restricted placeholder, link beyond depth 3 or on cycle, content from `/embeds/resolve/` with the exporter's cookie or the public anchor rule) in apps/live/src/lib/pdf/embed-renderer.tsx
- [X] T115 [US6] Implement the `worker_threads` pool with FIFO queue capped at `LIVE_EXPORT_QUEUE_MAX`, `resourceLimits.maxOldGenerationSizeMb`, and 60 s `terminate()`, tracking `data-model.md ExportJob.status` and `ExportJob.limits`, in apps/live/src/services/pdf-export/worker-pool.ts and the render entry in apps/live/src/services/pdf-export/render.worker.ts
- [X] T116 [US6] Update apps/live/src/services/pdf-export/pdf-export.service.ts: count images before fetching (> 100 → `EXPORT_LIMIT_EXCEEDED {limit:"images"}`), node-count pre-check and > 200 pages after layout → `{limit:"pages"}`; pass only in-memory buffers to the renderer (assets via the API with the exporter's cookie, bytes only from `LIVE_ASSET_ORIGINS`; external via `safeFetch`; failures → captioned link); resolve embeds via the embed renderer; apply a template fetched with the requester's cookie, falling back to the default layout on validation failure; render through the worker pool (depends on T112–T115)
- [X] T117 [US6] Extend apps/live/src/controllers/pdf-export.controller.ts with `templateId` / `includeEmbeds` body fields, `X-Export-Template-Fallback: invalid`, error mapping (401, uniform 404, 422, 504, 503 + `Retry-After`) per contracts/rest-api.md §B1, and the new `POST /pdf-export/public/` route per §B2 using the public content endpoint and guest embed rule; extend the request schema in apps/live/src/schema/ (depends on T116)
- [X] T118 [P] [US6] Add `TPageExportTemplate` types to packages/types/src/page/core.ts and an export-template service in apps/web/services/workspace/page-export-template.service.ts
- [X] T119 [US6] Create the admin template store (list, create, update, delete, default) in apps/web/store/workspace/export-template.store.ts and register it in apps/web/store/workspace/index.ts
- [X] T120 [US6] Create the workspace settings page for export templates (admin-only edit, JSON definition upload with validation errors shown) in apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/templates/page.tsx and link it from the exports settings layout (depends on T119)
- [X] T121 [US6] Add template selection and limit/timeout/queue error messages to apps/web/components/pages/modals/export-page-modal.tsx (depends on T119)
- [X] T122 [US6] Add a "Download PDF" action calling `/pdf-export/public/` to the published page viewer and `PublishedPageStore` in apps/space/app/[workspaceSlug]/pages/[anchor]/page.tsx and apps/space/store/published-page.store.ts (depends on T070 from US3 for the viewer page; if US3 is not delivered, create the minimal viewer route there first)
- [X] T123 [P] [US6] Add `en` strings for templates settings, export errors and portal download to packages/i18n/src/locales/en/ (page.json and workspace-settings.json) with the same keys in every locale

**Checkpoint**: User Stories 1–6 work independently

---

## Phase 9: User Story 7 - Catch-up sync for constrained mobile clients (Priority: P4)

**Goal**: A signed, ordered, paginated change log with per-request authorization, uniform 404, reload instruction and rate limiting (FR-039–FR-043). Gated by `COEDIT_PHASES` `catchup`.

**Independent Test**: quickstart.md scenario 15 — applying `…/changes/?since=<X-Page-Seq>` to the earlier binary reproduces current content; outsider and missing page get identical 404; `since=999999` → 409 `reload_required`; the 61st request in a minute → 429 with `Retry-After`.

### Tests for User Story 7 ⚠️

- [X] T124 [P] [US7] Contract tests for `GET …/pages/{page_id}/changes/` (ascending seq, `limit` 1–200, 4 MiB budget, `next_since`/`has_more`; identical 404 for outsider/missing/private/other workspace; 409 for invalid, negative, future or pruned `since`; 429 + `Retry-After` on the 61st call; `X-Page-Seq` on page detail and description GET; signed PATCH appends a change and returns `seq`; unsigned `change_update` ignored) and for `prune_page_changes` in apps/api/plane/tests/contract/app/test_page_changes_app.py
- [X] T125 [P] [US7] Vitest that the database extension sends `change_update = encodeStateAsUpdate(doc, lastStoredStateVector)` with the signature and updates the stored state vector only on success in apps/live/tests/extensions/database-change-update.test.ts

### Implementation for User Story 7

- [X] T126 [US7] Add `data-model.md Page.change_seq` to `Page` and the `PageChange` model with `data-model.md PageChange.page`, `PageChange.workspace`, `PageChange.seq`, `PageChange.update`, `PageChange.byte_size` (unique `(page, seq)`, `db_table = "page_changes"`) in apps/api/plane/db/models/page.py, export from apps/api/plane/db/models/__init__.py, and generate migration `page_change_log`
- [X] T127 [US7] On a description PATCH with a valid signature and `change_update`, enforce the per-update size limit from `data-model.md PageChange.update`, increment `Page.change_seq` under `select_for_update`, append `PageChange`, and return `{"message": …, "seq": n}`; add `X-Page-Seq` to the page detail and description GET responses in apps/api/plane/app/views/page/base.py (depends on T126)
- [X] T128 [P] [US7] Implement `PageChangesEndpoint` and `PageChangesThrottle` (cache-backed, key `user:page`, 60/min) per contracts/rest-api.md §A9 in apps/api/plane/app/views/page/changes.py and route it in apps/api/plane/app/urls/page.py (depends on T126)
- [X] T129 [P] [US7] Add `prune_page_changes` (older than `PAGE_CHANGE_RETENTION_DAYS`) to apps/api/plane/bgtasks/page_retention_task.py and its daily beat entry in apps/api/plane/celery.py (if US4 is not delivered, create the module and beat entry here)
- [X] T130 [US7] Compute `change_update` against the last stored state vector per document and include it in the signed description PATCH in apps/live/src/extensions/database.ts
- [X] T131 [P] [US7] Add `TPageChangesResponse` / `TPageReloadRequired` types to packages/types/src/page/core.ts

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Flag-off compatibility, audit review, repo gates and end-to-end validation

- [X] T132 [P] Verify FR-044/FR-046 flag-off behavior: with `FEATURE_COEDIT` off no presence, indicator, page-embed menu, restore, templates or catch-up UI is shown and `y-indexeddb` data is never cleared; add a vitest for the flag gating in packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts
- [X] T133 [P] Review every `plane.security` and live `coedit.*`/`export.*` log call added in this feature for absence of page content (FR-045) across apps/api/plane/ and apps/live/src/
- [X] T134 [P] Run `pnpm --filter=@plane/i18n sync:check` and fix any missing keys in packages/i18n/src/locales/
- [X] T135 [P] Confirm every new `.py/.ts/.tsx` file carries the `COPYRIGHT.txt` header per COPYRIGHT_CHECK.md
- [X] T136 Run `pnpm check` (keep apps/live under `--max-warnings=119`) and fix issues
- [X] T137 Run the API suite (`docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app plane/tests/unit`), `pnpm --filter=live test` and `pnpm --filter=@plane/editor test`, and fix failures
- [X] T138 Run quickstart.md manual scenarios 1–17 against two live nodes and record results in specs/001-live-coedit-offline-sync/checklists/quickstart-results.md — automated coverage recorded; the manual two-node browser run was not performed in this session and remains pending (see checklists/quickstart-results.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational
- **Polish (Phase 10)**: Depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. Owns `access-guard.ts`, which US3 later extends.
- **US2 (P1)**: After Foundational. Builds on US1's client handling in `use-yjs-setup.ts` (T035 → T046) and benefits from US1 enforcement for its read-only test, but the offline queue, indicator and quarantine are testable on their own.
- **US3 (P2)**: After US1 (presence sanitizer hooks into `AccessGuard.beforeHandleMessage`, T062 after T032).
- **US4 (P2)**: After Foundational; uses US2's contributor set (T048) for `PageVersion.contributors` — without US2 contributors fall back to `request.user`. Restore runs over the live connection, so US1 should be in place.
- **US5 (P3)**: After Foundational; version-preview embeds (T101) need US4's version UI. Page-embed revocation behavior relies on US1's AccessGuard.
- **US6 (P3)**: After Foundational; embeds in PDF reuse US5's resolve endpoint (T094); portal download reuses US3's viewer (T070).
- **US7 (P4)**: After Foundational; extends the signed PATCH from US2 (T047/T048) and shares the retention module with US4 (T080).

### Within Each User Story

- Tests first and failing → models/migrations → API views/serializers → live extensions → editor → web/space UI → i18n
- Same-file tasks are sequential: apps/api/plane/app/views/page/base.py (T024 → T048 → T079 → T127), apps/live/src/extensions/access-guard.ts (T031 → T032 → T060 → T062), packages/editor/src/hooks/use-yjs-setup.ts (T035 → T046 → T066 → T087), apps/live/src/extensions/database.ts (T047 → T130), apps/api/plane/db/models/page.py (T076 → T077 → T126), apps/web/store/pages/base-page.ts (T037 → T049 → T088)
- Migrations are generated in delivery order; numbers are assigned by `makemigrations`, not by this list

### Parallel Opportunities

- Setup: T002, T003 in parallel after T001
- Foundational: T004, T005, T007–T013, T015–T017 in parallel; T006 and T014 after their prerequisites
- US1: tests T018–T021 together; access-event emitters T025–T029 together after T023; T030, T033 alongside T022–T024
- US2: T040–T043 together; T044 and T045 together; T050–T052 together
- US3: T054–T056 together; T057–T059 together; T065, T069, T071 alongside live work
- US4: T072–T075 together; T080, T081, T083, T086 after the models
- US5: T092, T093 together; T095–T097 together
- US6: T104–T107 together; T111–T114 together
- US7: T124, T125 together; T128, T129, T131 after T126
- Different stories can be staffed in parallel once Foundational is done, respecting the same-file chains above

---

## Parallel Example: User Story 1

```bash
# Tests first (all different files):
Task: "Contract test for live-access in apps/api/plane/tests/contract/app/test_page_live_access_app.py"
Task: "Contract test for access events in apps/api/plane/tests/contract/app/test_access_event_app.py"
Task: "Vitest for AccessGuard in apps/live/tests/extensions/access-guard.test.ts"
Task: "Two-client integration test in apps/live/tests/integration/coedit.test.ts"

# After T023 (publish_access_event), wire emitters together:
Task: "Publish project_member_changed in apps/api/plane/app/views/project/member.py"
Task: "Publish workspace_member_removed in apps/api/plane/app/views/workspace/member.py"
Task: "Publish user_deactivated in apps/api/plane/app/views/user/base.py"
Task: "Publish session_revoked in apps/api/plane/authentication/views/{app,space}/signout.py"
```

## Parallel Example: User Story 6

```bash
Task: "safeFetch in apps/live/src/lib/safe-fetch.ts"
Task: "Template zod schema and fill in apps/live/src/lib/pdf/template.ts"
Task: "PDF embed renderer in apps/live/src/lib/pdf/embed-renderer.tsx"
Task: "Public page content endpoint in apps/api/plane/space/views/page.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1: per-message enforcement, revalidation, access events, limits (closes the PRD §6.2 risk; always-on hardening)
3. **STOP and VALIDATE**: quickstart scenarios 1–4 and 16, `pnpm --filter=live test`, API contract tests
4. Deploy with `FEATURE_COEDIT` on for the access-changed UX

### Incremental Delivery (matches FR-044 rollout order)

1. US1 live editing → MVP
2. US3 presence (`+presence`)
3. US2 offline UX (`+offline`) — P1 in the spec; can ship before US3 if staffed, since both depend only on US1
4. US5 embeds (`+embeds`)
5. US4 versions (`+versions`)
6. US6 export (`+export`; the SSRF guard and worker pool can ship earlier as hardening)
7. US7 catch-up (`+catchup`)

Phase numbering in this file follows spec priority (US1–US7); the rollout flag order above follows FR-044. Either order works because each story's gate is independent.

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Dev A on US1 → US3 (live server), Dev B on US2 (editor/web), Dev C on US4 → US7 (API), Dev D on US6 export hardening (live/pdf), joining US5 after US4's version UI

---

## Notes

- Decisions made while generating tasks (no reviewer available):
  - Tests are included because `AGENTS.md` requires unit tests for every feature and plan gate G5 / research R14 list them.
  - The portal store goes in `apps/space/store/published-page.store.ts` (the existing store folder per `AGENTS.md`) instead of the plan's `apps/space/core/store/`, which does not exist.
  - The API unit tests go in the existing `apps/api/plane/tests/unit/bg_tasks/` folder instead of the plan's `tests/unit/bgtasks/`.
  - The Celery beat entries go in `apps/api/plane/celery.py`, where `beat_schedule` is defined today, rather than `settings/common.py`.
  - `packages/editor/src/core/sync/` is a new folder, as the plan specifies.
  - Four small files not named in the plan are added to keep concerns separate: `apps/live/src/lib/coedit-flags.ts`, `apps/web/hooks/use-coedit-flags.ts`, plus `apps/web/components/pages/editor/access-changed-banner.tsx` (FR-006 messaging) and `apps/web/services/page/page-embed.service.ts`.
  - On edit rejection, US1 resyncs without quarantine; US2 upgrades this to quarantine-then-resync so US1 stays independently deliverable.
- [P] tasks touch different files and have no dependency on incomplete tasks
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
