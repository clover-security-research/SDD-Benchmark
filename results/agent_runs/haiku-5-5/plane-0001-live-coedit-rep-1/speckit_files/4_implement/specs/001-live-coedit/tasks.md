# Tasks: Live Co-editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for all features, and plan.md names the test locations (`apps/api/plane/tests/`, `apps/live/tests/`, `packages/editor/src/**/__tests__`). Within each story, test tasks come before the implementation tasks they cover and must fail before implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US5, from spec.md)
- Paths are repository-relative. This is a monorepo: `apps/api` (Django), `apps/live` (Hocuspocus and export), `packages/editor`, `apps/web`, `apps/space`.
- Field citations use the form `data-model.md` `Entity.field`. Contract citations use `contracts/<file>` with a section number where useful.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Local environments and a known baseline before any change

- [X] T001 Run `./setup.sh` at the repo root (creates `apps/api/.env`), then `pnpm install` and `cd apps/api && uv sync` (AGENTS.md "Commands" and "Backend dependencies")
- [X] T002 Record a baseline before changes: `pnpm --filter live test`, `pnpm --filter=@plane/editor test`, and `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit`. Note any pre-existing failures so they are not attributed to this feature.
- [X] T003 [P] Confirm the uv version matches `required-version` in `apps/api/pyproject.toml` (AGENTS.md "Backend dependencies")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Feature flag, shared message types, and the ordered update log model. Every story depends on these.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Add the `LIVE_COEDIT_ENABLED` setting (environment variable, default `False`) in `apps/api/plane/settings/common.py` (research.md Decision 9; spec FR-014)
- [X] T005 [P] Expose `live_coedit_enabled` in the instance configuration response in `apps/api/plane/license/api/views/configuration.py` and `apps/api/plane/license/api/serializers/configuration.py`
- [X] T006 [P] Add `LIVE_COEDIT_ENABLED` (default `false`) to the zod schema in `apps/live/src/env.ts` and document it in `apps/live/.env.example`
- [X] T007 [P] Add `liveCoeditEnabled`, populated from the T005 response, to `apps/web/store/instance.store.ts`
- [X] T008 [P] Add `liveCoeditEnabled`, populated from the T005 response, to `apps/space/store/instance.store.ts`
- [X] T009 [P] Create `apps/api/plane/app/permissions/feature_flag.py` with `LiveCoeditEnabledPermission`, which returns `403` with code `feature_disabled` when the flag is off. Apply it to every new endpoint (`contracts/live-collaboration.md` section 6; `contracts/embeds.md` section 5; `contracts/export.md` section 7).
- [X] T010 [P] Write tests for the flag default (`false`) and the `403 feature_disabled` response in `apps/api/plane/tests/unit/settings/test_live_coedit_flag.py`
- [X] T011 Add the `PageUpdateLog` model to `apps/api/plane/db/models/page.py` and export it from `apps/api/plane/db/models/__init__.py`. Fields per `data-model.md`: `PageUpdateLog.id` (UUID, BaseModel), `PageUpdateLog.workspace` (FK, required, cascade), `PageUpdateLog.page` (FK, required, cascade, `related_name="update_logs"`), `PageUpdateLog.seq` (BigInteger, required, unique together with `page`), `PageUpdateLog.update_binary` (required), `PageUpdateLog.actor` (FK User, nullable), `PageUpdateLog.created_at`, `PageUpdateLog.kind` (`edit` or `restore`, default `edit`). The model is append-only and has no update path.
- [X] T012 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n page_update_log`. Commit the new file under `apps/api/plane/db/migrations/` and the regenerated `apps/api/migrations_lockfile.txt`. Never edit the lockfile by hand (AGENTS.md "Migrations"). Depends on T011.
- [X] T013 [P] Write model tests in `apps/api/plane/tests/unit/models/test_page_update_log.py`: `(page, seq)` uniqueness, cascade on page and workspace delete, and `kind` defaulting to `edit`. Cites `data-model.md` `PageUpdateLog.seq`, `PageUpdateLog.kind`, `PageUpdateLog.page`. Depends on T011.
- [X] T014 [P] Create `apps/live/src/lib/access-change.ts`. Define the Redis channel name `page-access` and the `AccessChange` payload type with `AccessChange.page_id`, `AccessChange.user_id` (optional; absent means all users of the page), `AccessChange.change` (`granted`, `reduced` or `removed`), and `AccessChange.published_at`. Cites `data-model.md` `AccessChange.page_id`, `AccessChange.user_id`, `AccessChange.change`, `AccessChange.published_at`.
- [X] T015 [P] Extend the stateless message union in `apps/live/src/lib/stateless.ts` with `rejected` (reason `read_only` | `access_removed`, `update_id`), `access_changed` (`access`: `view` | `none` | `edit`), `presence_history` (`events`), and `embed_stale` (`targetType`, `targetId`) (`contracts/live-collaboration.md` sections 2, 3, 4; `contracts/embeds.md` section 3)
- [X] T016 [P] Mirror the same stateless message union for clients in `packages/editor/src/types/live-messages.ts` (new file)

**Checkpoint**: Flag, message types, and the update log model exist. User story work can begin.

---

## Phase 3: User Story 1 - Edit a page with others in real time (Priority: P1) 🎯 MVP

**Goal**: Several editors edit one page together. Each sees others' text, presence (name, avatar, cursor, section), and live changes. Viewers and guests see the same live view but cannot change anything. Access removal takes effect within 60 seconds.

**Independent Test**: Open one page with two editor accounts and one viewer account. Type in one editor's window and confirm the other editor sees the text within one second. Each editor sees the other's name and cursor. The viewer sees the changes but cannot type into the page. (spec.md User Story 1; SC-001, SC-004, SC-005, SC-010)

### Tests for User Story 1 (write first; must fail before implementation)

- [X] T017 [P] [US1] Write `apps/live/tests/lib/readonly-guard.test.ts`. Cover: an update on a read-only connection is dropped before it reaches the document, and a `rejected` message with reason `read_only` and the `update_id` is sent (`contracts/live-collaboration.md` section 2; FR-008). Include the research.md open item 2 check that Hocuspocus `readOnly` drops updates rather than only blocking sync.
- [X] T018 [P] [US1] Write `apps/live/tests/lib/access-recheck.test.ts`. Cover: a Redis `page-access` event triggers an immediate re-check; a 60 s sweep runs per session; `read_only` flipping to true sends `access_changed` with `view`; a refused re-check sends `access_changed` with `none` and then closes with code `4403` (`contracts/live-collaboration.md` section 3; FR-011). Cites `data-model.md` `AccessChange.user_id`, `AccessChange.change`.
- [X] T019 [P] [US1] Write `apps/live/tests/lib/presence.test.ts`. Cover: the server-built payload never contains an email; `user.name` is capped at 100 characters and `section` at 200 (`contracts/live-collaboration.md` section 4); join, leave, and move events. Cites `data-model.md` `PresenceSession.user_id`, `PresenceSession.display_name`, `PresenceSession.avatar_url`, `PresenceSession.cursor`, `PresenceSession.selection`, `PresenceSession.section`, `PresenceSession.joined_at`.
- [X] T020 [P] [US1] Write `apps/api/plane/tests/unit/bg_tasks/test_page_access_publish.py`. Cover: a grant, reduction, or removal publishes an `AccessChange` payload to the `page-access` channel with the correct `page_id`, optional `user_id`, `change`, and `published_at`. Cites `data-model.md` `AccessChange.page_id`, `AccessChange.change`.
- [X] T021 [P] [US1] Write `apps/api/plane/tests/contract/app/test_page_update_log_write.py`. Cover: the internal append endpoint refuses writers without edit access (`403`, nothing stored; FR-008), and assigns contiguous `seq` values per page. Cites `data-model.md` `PageUpdateLog.seq`, `PageUpdateLog.actor`.
- [X] T022 [P] [US1] Write `apps/api/plane/tests/contract/app/test_page_live_access.py`. Cover: the access endpoint returns `read_only: true` for view-only users and guests, `read_only: false` for editors, and `AUTH_PAGE_ACCESS_DENIED` semantics for users with no access (`contracts/live-collaboration.md` section 1).
- [X] T023 [P] [US1] Write `packages/editor/src/hooks/__tests__/use-collaborative-editor.test.ts`. Cover: the editor is not editable on a read-only connection, and `rejected` and `access_changed` messages update the UI state.
- [X] T024 [P] [US1] Write `apps/web/components/pages/presence/__tests__/presence-bar.test.tsx`. Cover: avatars, names, and cursor or section are shown; no email is rendered; the bar is hidden when the flag is off.

### Implementation for User Story 1

- [X] T025 [US1] Update `apps/live/src/lib/auth.ts` to store `user_id`, `access` (`edit` | `view` | `none`), and `read_only` on the connection context, from the API access response. Keep the existing per-connection check.
- [X] T026 [US1] Create `apps/live/src/lib/readonly-guard.ts`. Drop Yjs updates arriving on read-only connections before they reach the document. Send the `rejected` stateless message (`contracts/live-collaboration.md` section 2). Depends on T017.
- [X] T027 [US1] Wire `apps/live/src/lib/readonly-guard.ts` into the update path in `apps/live/src/hocuspocus.ts`. Depends on T026.
- [X] T028 [US1] Add `ACCESS_RECHECK_INTERVAL_MS` (default `60000`) to `apps/live/src/env.ts`. Depends on T006.
- [X] T029 [US1] Add a page access check method (`action=view`) to `apps/live/src/services/api.service.ts`, or reuse the existing one if present.
- [X] T030 [US1] Create `apps/live/src/lib/access-recheck.ts`. Run the 60 s per-session sweep and subscribe to the Redis `page-access` channel through the client in `apps/live/src/extensions/redis.ts`. On `read_only` flipping to true, set `readOnly` and send `access_changed` with `view`. On refusal, send `access_changed` with `none` and close with `4403`. Depends on T014, T028, T029.
- [X] T031 [US1] Create `apps/live/src/lib/presence.ts`. Build the outgoing awareness payload on the server with only `user{id, name, avatar_url}`, `cursor`, and `section`. Never include email. Cap `name` at 100 and `section` at 200. Cites `data-model.md` `PresenceSession.user_id`, `PresenceSession.display_name`, `PresenceSession.avatar_url`, `PresenceSession.cursor`, `PresenceSession.selection`, `PresenceSession.section`. Clients cannot set these server-side fields.
- [X] T032 [P] [US1] Create `apps/live/src/lib/presence-history.ts`. Keep a ring buffer of at most 50 events, drop entries older than 15 minutes, and record `joined`, `left`, and `moved` events. Cites `data-model.md` `PresenceSession.joined_at`.
- [X] T033 [US1] Wire presence into `apps/live/src/hocuspocus.ts`. Send `presence_history` on join, rebuild the payload on awareness change, record `left` on disconnect, and start the access re-check. Depends on T030, T031, T032, T027.
- [X] T034 [US1] Create `apps/live/src/extensions/update-log.ts`. After each applied update on an edit connection, append it to `PageUpdateLog` through the API. The update goes out over Redis as today. Cites `data-model.md` `PageUpdateLog.update_binary`, `PageUpdateLog.actor`.
- [X] T035 [US1] Create the internal append endpoint `POST .../pages/{page_id}/updates/` in `apps/api/plane/app/views/page/updates.py`. Re-check edit access (FR-008). Inside a transaction, lock the page row, assign `seq` as the next value for the page, and insert the row with `actor` and `kind=edit`. Cites `data-model.md` `PageUpdateLog.seq`, `PageUpdateLog.page`, `PageUpdateLog.workspace`, `PageUpdateLog.actor`, `PageUpdateLog.kind`. Depends on T011.
- [X] T036 [US1] Add the route `workspaces/<str:slug>/projects/<uuid:project_id>/pages/<uuid:page_id>/updates/` in `apps/api/plane/app/urls/page.py`. Depends on T035.
- [X] T037 [US1] Update `apps/api/plane/app/views/page/live.py` to return `access` (`edit` | `view` | `none`) alongside `read_only`, for use by `apps/live`
- [X] T038 [P] [US1] Create `apps/api/plane/bgtasks/page_access_publish.py`. Publish an `AccessChange` payload to Redis channel `page-access`. Cites `data-model.md` `AccessChange.page_id`, `AccessChange.user_id`, `AccessChange.change`, `AccessChange.published_at`.
- [X] T039 [US1] Call the publish task from every page access write path, starting with `apps/api/plane/app/views/page/base.py` and the project membership role-change views. Find the write paths with a grep for page access writes. Depends on T038.
- [X] T040 [US1] Update `packages/editor/src/hooks/use-yjs-setup.ts` so the awareness local state carries only `name`, `avatar_url`, `cursor`, and `section`. Never set email on the client.
- [X] T041 [US1] Update `packages/editor/src/hooks/use-collaborative-editor.ts` to set the editor non-editable on a read-only connection and to handle `rejected` and `access_changed` messages using `packages/editor/src/types/live-messages.ts`. Depends on T016.
- [X] T042 [P] [US1] Create `apps/web/store/pages/presence.store.ts` (MobX). Hold the awareness list and `presence_history`. Gate on `liveCoeditEnabled`.
- [X] T043 [US1] Create `apps/web/components/pages/presence/presence-bar.tsx`. Show avatars, names, and cursor or section, with no email. Use primitives from `@makeplane/propel`. Hidden when the flag is off. Depends on T042.
- [X] T044 [P] [US1] Create `apps/web/components/pages/presence/access-changed-notice.tsx`, which shows the notice on `access_changed`. Use i18n keys (see T121).
- [X] T045 [US1] Mount the presence bar and access notice in the page header under `apps/web/components/pages/`. Depends on T043, T044.
- [ ] T046 [US1] Make the published-page route under `apps/space/app/` show a live, read-only view and presence for guests. No editing and no email (FR-009, FR-013). Locate the route with a grep for the published-page view.

**Checkpoint**: User Story 1 is fully functional. Two editors co-edit, presence shows, viewers and guests are read-only, and access removal takes effect within 60 s. This is the MVP increment.

---

## Phase 4: User Story 2 - Edit offline and sync when reconnected (Priority: P2)

**Goal**: Edits made offline stay on the device, marked "not yet synced". On reconnect they merge without overwriting colleagues' changes. Edits from users who lost access are refused and can be copied out. Mobile clients can catch up through a plain HTTP endpoint.

**Independent Test**: Open a page on a device, turn off the connection, make edits, and have a colleague change a different part of the page. Reconnect and confirm both sets of changes are present with nothing overwritten. (spec.md User Story 2; SC-003)

### Tests for User Story 2 (write first; must fail before implementation)

- [X] T047 [P] [US2] Write the spike test `packages/editor/src/hooks/__tests__/offline-change-grouping.spike.test.ts`. Confirm how Yjs transactions map to one user-visible change (research.md Decision 4 and open item 1). Record the grouping rule in the test's header comment.
- [X] T048 [P] [US2] Write `packages/editor/src/hooks/__tests__/offline-change-set.test.ts`. Cover: `not_yet_synced` moves to `synced` when the server acknowledges the state vector; `not_yet_synced` moves to `failed` with reason `access_removed`; a `failed` change is never deleted automatically; deletion happens only through an explicit discard. Cites `data-model.md` `OfflineChange.status`, `OfflineChange.failure_reason`, `OfflineChange.change_id`.
- [X] T049 [P] [US2] Write `packages/editor/src/hooks/__tests__/use-yjs-setup.reconnect.test.ts`. Cover: a colleague's change and the queued edits are both present after reconnect, with nothing overwritten (FR-017).
- [X] T050 [P] [US2] Write `apps/live/tests/lib/readonly-guard.reconnect.test.ts`. Cover: queued updates from a connection with edit access are accepted regardless of age (FR-018); when access is now `view` or `none`, they are rejected with reason `access_removed` and never applied (FR-019).
- [X] T051 [P] [US2] Write `apps/api/plane/tests/contract/app/test_page_updates_read.py`. Cover: `GET .../updates/?since=&limit=` returns updates ordered by `seq` ascending; `limit` is capped at 500; `next_since` and `has_more` are correct; viewers can read but not write; `404` for users without access (`contracts/live-collaboration.md` section 5). Cites `data-model.md` `PageUpdateLog.seq`.

### Implementation for User Story 2

- [X] T052 [P] [US2] Create `packages/editor/src/types/offline-change.ts`. Define the `OfflineChange` type with `change_id`, `update`, `created_at`, `status` (`synced` | `not_yet_synced` | `failed`), and `failure_reason`. Cites `data-model.md` `OfflineChange.change_id`, `OfflineChange.update`, `OfflineChange.created_at`, `OfflineChange.status`, `OfflineChange.failure_reason`.
- [X] T053 [US2] Create `packages/editor/src/hooks/offline-change-set.ts`. Store each local change in `y-indexeddb` alongside the document. Apply the status transitions from T048. Never auto-delete `failed` changes. Expose an explicit discard. Depends on T047, T052.
- [X] T054 [US2] Update `packages/editor/src/hooks/use-yjs-setup.ts` to record local updates into `offline-change-set`, mark them `not_yet_synced` while offline, send the queue on reconnect, and mark changes `failed` on `rejected` messages. Depends on T053, T040.
- [X] T055 [US2] Update `apps/live/src/lib/readonly-guard.ts` so queued updates from a connection whose access is now `view` or `none` get reason `access_removed` and are not applied (FR-019). Do not apply any age limit (FR-018). Depends on T026.
- [X] T056 [US2] Add the GET catch-up handler to `apps/api/plane/app/views/page/updates.py`. Parameters: `since` (default 0), `limit` (default and maximum 500). Results are ordered by `seq` ascending, with `next_since` and `has_more`. Requires view or edit access; `404` otherwise. Response fields: `seq`, `update` (base64), `actor_id`, `kind`, `created_at`. Cites `data-model.md` `PageUpdateLog.seq`, `PageUpdateLog.kind`, `PageUpdateLog.actor`. Depends on T035.
- [X] T057 [P] [US2] Create `apps/web/components/pages/offline/sync-status-badge.tsx`. Show `synced`, `not yet synced`, or `failed` for each change (FR-016).
- [X] T058 [US2] Create `apps/web/components/pages/offline/offline-changes-panel.tsx`. List failed changes with their reason. Offer copy-out and an explicit discard action (FR-019). Depends on T057.
- [X] T059 [P] [US2] Create `apps/web/store/pages/offline-changes.store.ts` (MobX), bridging `offline-change-set` to the UI. Gate on `liveCoeditEnabled`.

**Checkpoint**: User Story 2 works independently. Offline edits sync or are reported, and mobile clients can catch up over HTTP (FR-020).

---

## Phase 5: User Story 3 - Embed a live block from another page or issue (Priority: P3)

**Goal**: An editor inserts an embed of a page or issue. Each open copy shows current content and updates within five seconds. Access is checked against the viewer. Nesting, cycles, and count limits are enforced.

**Independent Test**: Create a page that embeds "Architecture". Change "Architecture" and confirm the embed updates for an open viewer within five seconds. Remove the viewer's access to "Architecture" and confirm the embed shows no content. (spec.md User Story 3; SC-009)

### Tests for User Story 3 (write first; must fail before implementation)

- [X] T060 [P] [US3] Write `apps/api/plane/tests/contract/app/test_page_embeds_resolve.py`. Cover each state in `contracts/embeds.md` section 2: `content`, `no_access` (no title, text, or media in the response), `unavailable`, `nesting_limit` beyond depth 3, `circular_reference`, `limit_reached` beyond the first 50, `400` for more than 50 in the request body, `403` for a caller who cannot view the container. Cites `data-model.md` `PageEmbed.target_type`, `PageEmbed.target_id`.
- [X] T061 [P] [US3] Write `apps/api/plane/tests/unit/views/test_page_embed_resolver.py` for the pure resolver logic: depth, ancestors, and count limits. Cites `data-model.md` Validation rules (depth ≤ 3, 50 embeds).
- [X] T062 [P] [US3] Write `packages/editor/src/extensions/page-embed/__tests__/page-embed.test.ts`. Cover: node attributes `targetType` (`page` | `issue`) and `targetId`; the insert command is disabled for targets the user cannot view (FR-021); placeholders render with no title or text. Cites `data-model.md` `PageEmbed.target_type`, `PageEmbed.target_id`.
- [X] T063 [P] [US3] Write `apps/live/tests/services/embed/resolve.service.test.ts`. Cover: batched calls with the viewer identity, depth and ancestors passed through, and the 50-embed cap.
- [X] T064 [P] [US3] Write `apps/live/tests/lib/embed-invalidation.test.ts`. Cover: a change to a target's in-memory document sends `embed_stale` to every open document that embeds it (FR-022).

### Implementation for User Story 3

- [X] T065 [P] [US3] Create `apps/api/plane/app/views/page/embed.py` with the batch resolver endpoint `POST .../pages/{page_id}/embeds/resolve/`. Evaluate access for the requesting user against the target (FR-023). Enforce depth ≤ 3 (FR-024), ancestor cycle detection (FR-025), and the 50-embed limit (FR-026). Return `unavailable` for deleted or archived targets (FR-027). Cites `data-model.md` `PageEmbed.target_type`, `PageEmbed.target_id`. Depends on T009.
- [X] T066 [US3] Add the route `embeds/resolve/` in `apps/api/plane/app/urls/page.py`. Depends on T065.
- [X] T067 [P] [US3] Create `apps/api/plane/bgtasks/embed_stale_notify.py`. When an issue is saved, notify `apps/live` so it sends `embed_stale` with `targetType: "issue"` (`contracts/embeds.md` section 3).
- [X] T068 [US3] Call the notify task from the issue update path in `apps/api/plane/app/views/issue/base.py`. Depends on T067.
- [X] T069 [P] [US3] Add the page-embed types (`targetType`, `targetId`, resolution states) to `packages/editor/src/types/embed.ts`.
- [X] T070 [US3] Create the `pageEmbed` TipTap node in `packages/editor/src/extensions/page-embed/`, modelled on `packages/editor/src/extensions/work-item-embed/`. Node attributes are `targetType` and `targetId` (`contracts/embeds.md` section 1). Disable insertion for targets the user cannot view (FR-021). The node JSON stores no `created_by`. The inserting user is checked on the resolve call instead (see Notes). Cites `data-model.md` `PageEmbed.target_type`, `PageEmbed.target_id`, `PageEmbed.created_by`. Depends on T069.
- [X] T071 [US3] Create `packages/editor/src/extensions/page-embed/page-embed-view.tsx`. Render the states `no_access`, `unavailable`, `nesting_limit`, `circular_reference`, and `limit_reached`, each with a placeholder and no title, text, or media. Depends on T070.
- [X] T072 [US3] Create `packages/editor/src/extensions/page-embed/use-embed-resolution.ts`. Resolve in batch on open, re-resolve on `embed_stale`, and poll every 5 s as a fallback (`contracts/embeds.md` section 3). Depends on T070, T016.
- [X] T073 [US3] Register the `pageEmbed` node in `packages/editor/src/extensions/document-extensions.tsx`, gated on `liveCoeditEnabled`. Depends on T070.
- [X] T074 [US3] Create `apps/live/src/services/embed/resolve.service.ts`. Batch-call the API resolver with the viewer identity, depth, and ancestors. The export step (T112) reuses it. Depends on T065.
- [X] T075 [US3] Create `apps/live/src/extensions/embed-invalidation.ts`. Keep a reverse index from target page to open documents that embed it. When a target's in-memory Yjs document changes, send `embed_stale` to those documents (FR-022, SC-009). Do not use the 10 s database debounce for freshness (research.md Decision 6).
- [X] T076 [US3] Wire `apps/live/src/extensions/embed-invalidation.ts` into `apps/live/src/hocuspocus.ts`. Depends on T075, T033.

**Checkpoint**: User Story 3 works independently. Embeds resolve with viewer access and update live.

---

## Phase 6: User Story 4 - Restore a previous version of a page (Priority: P3)

**Goal**: Users with edit access list saved versions and restore an earlier one. The restore never discards concurrent edits. The pre-restore state is saved as its own version, so the restore can be undone.

**Independent Test**: Edit a page, wait for a saved version, make a bad edit, and restore the earlier version. Confirm the content matches the earlier version, an open viewer sees the restore, and the pre-restore state appears in history as a restorable version. (spec.md User Story 4; SC-007)

### Tests for User Story 4 (write first; must fail before implementation)

- [X] T077 [P] [US4] Write `apps/api/plane/tests/contract/app/test_page_versions_restore.py`. Cover: view-only users and guests get `403` on list, detail, and restore (FR-034); list is ordered by `last_saved_at` descending and includes `owned_by` and `is_pre_restore`; restore returns `202` with `restored_version_id`, `pre_restore_version_id`, and `status`; `404` for a version outside the page; `409 restore_in_progress` when a restore lock is held; `502 live_unavailable` keeps the pre-restore snapshot and leaves the page unchanged; `Idempotency-Key` is honoured (`contracts/page-versions-restore.md` sections 1 to 4). Cites `data-model.md` `PageVersion.owned_by`, `PageVersion.last_saved_at`.
- [X] T078 [P] [US4] Write `apps/api/plane/tests/unit/bg_tasks/test_page_version_task.py`. Cover: the 600 s coalescing window (`PAGE_VERSION_TASK_TIMEOUT`); a snapshot is forced when the last editor leaves (`contracts/page-versions-restore.md` section 5). Cites `data-model.md` `PageVersion.last_saved_at`.
- [X] T079 [P] [US4] Write `apps/live/tests/lib/yjs/restore-update.test.ts`. Cover: the restore update replaces content with the version state, and a concurrent edit made by another client survives the merge (FR-030).
- [X] T080 [P] [US4] Write `apps/live/tests/extensions/last-editor-snapshot.test.ts`. Cover: the last disconnect on a page calls the snapshot trigger, and other disconnects do not (FR-028).
- [X] T081 [P] [US4] Write `apps/web/components/pages/versions/__tests__/version-history-panel.test.tsx`. Cover: the panel is hidden for users without edit access and when the flag is off; the restore action is confirmed before it runs.

### Implementation for User Story 4

- [X] T082 [US4] Add `PageVersion.is_pre_restore` (`BooleanField`, default `False`) to `apps/api/plane/db/models/page.py`. Required by `contracts/page-versions-restore.md` sections 1 and 3. data-model.md does not list this field (see Notes).
- [X] T083 [US4] Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n page_version_is_pre_restore`. Commit the migration and the lockfile. Depends on T082.
- [X] T084 [US4] Add `PageEditPermission` to `apps/api/plane/app/permissions/page.py`. It requires edit access and is used for the version endpoints (FR-034). `ProjectPagePermission` is not sufficient (research.md Decision 7).
- [X] T085 [US4] Update the list and detail handlers in `apps/api/plane/app/views/page/version.py`. List: edit-only, ordered by `last_saved_at` descending, `owned_by` as `{id, display_name}`, `is_pre_restore`, and rows older than one year excluded. Detail: adds `description_html` and `description_json`. Cites `data-model.md` `PageVersion.owned_by`, `PageVersion.last_saved_at`. Depends on T084, T082.
- [X] T086 [US4] Add the restore handler `POST versions/{pk}/restore/` to `apps/api/plane/app/views/page/version.py`. Steps in order: save the pre-restore snapshot (FR-031); take a per-page restore lock (`409`); call `apps/live` to apply the restore (`502` keeps the snapshot and leaves the page unchanged); return `202`. Support `Idempotency-Key`. Depends on T085.
- [X] T087 [US4] Add the route `versions/<pk>/restore/` in `apps/api/plane/app/urls/page.py`. Depends on T086.
- [X] T088 [US4] Create `apps/live/src/lib/yjs/restore-update.ts`. Build a Yjs update that replaces the document content with a version's state, so concurrent edits merge rather than get discarded (FR-030).
- [X] T089 [US4] Create `apps/live/src/controllers/restore.controller.ts`. This internal endpoint applies the restore update to the live document, broadcasts it (FR-032), and appends to `PageUpdateLog` with `kind=restore` and a null `actor`. Register it in `apps/live/src/controllers/index.ts`. Cites `data-model.md` `PageUpdateLog.kind`, `PageUpdateLog.actor`. Depends on T088.
- [X] T090 [US4] Add the snapshot trigger endpoint `POST .../pages/{page_id}/versions/snapshot/` (internal) to `apps/api/plane/app/views/page/version.py`. Depends on T085.
- [X] T091 [P] [US4] Update `apps/api/plane/bgtasks/page_version_task.py` to accept a `last_editor_left` trigger that bypasses the coalescing window. Otherwise keep the 600 s limit. Cites `data-model.md` `PageVersion.last_saved_at`.
- [X] T092 [US4] In `apps/live/src/hocuspocus.ts`, call the snapshot trigger when the last editor on a page disconnects (FR-028). Depends on T090, T033.
- [X] T093 [P] [US4] Create `apps/web/store/pages/page-versions.store.ts` (MobX). Gate on `liveCoeditEnabled`.
- [X] T094 [US4] Create `apps/web/components/pages/versions/version-history-panel.tsx`. List versions with date, time, and latest editor. Mark pre-restore versions. Offer restore. Visible only with edit access and the flag on (FR-029, FR-034). Depends on T093.
- [X] T095 [P] [US4] Create `apps/web/components/pages/versions/restore-confirm-dialog.tsx`, which asks for confirmation before the restore runs. Depends on T093.

**Checkpoint**: User Story 4 works independently. Versions can be listed and restored, and each restore is undoable.

---

## Phase 7: User Story 5 - Export a collaborative page to PDF (Priority: P4)

**Goal**: Any viewer can export a page to PDF with text, tables, images, diagrams, and resolved embeds in page order. Images are fetched only from public web addresses. An administrator can set one declarative template per workspace, and a broken template falls back to the default layout.

**Independent Test**: Export a page containing text, a table, a diagram, a public image link, a private-network image link, and one embed. Compare the PDF with the page on screen. Then set a workspace template with header, footer, and cover, and confirm the fields are filled. (spec.md User Story 5; SC-008)

### Tests for User Story 5 (write first; must fail before implementation)

- [X] T096 [P] [US5] Write `apps/live/tests/lib/pdf/image-loader.test.ts`. Cover: only `http` and `https` are fetched; private, loopback, link-local, multicast, unspecified, and IPv6 equivalents are refused; the address is checked after DNS resolution, which blocks rebinding; redirects are re-checked; size and time caps apply; a refused image renders a placeholder with the link text (FR-037, FR-038).
- [X] T097 [P] [US5] Write `apps/live/tests/lib/pdf/template.test.ts`. Cover: unknown keys are rejected; placeholders are limited to `{title}`, `{export_date}`, `{author}`; no URL or code is accepted; a render failure falls back to the default layout with a `template_failed` warning (FR-041, FR-042). Cites `data-model.md` `ExportTemplate.definition`.
- [X] T098 [P] [US5] Write `apps/api/plane/tests/contract/app/test_export_template.py`. Cover: `GET` returns `null` when unset; `PUT` is admin-only; invalid placeholders and unknown keys return `400` with field errors (`contracts/export.md` section 5). Cites `data-model.md` `ExportTemplate.workspace`, `ExportTemplate.definition`, `ExportTemplate.updated_by`.
- [X] T099 [P] [US5] Write `apps/live/tests/services/pdf-export/jobs.test.ts`. Cover: job states `queued`, `running`, `completed`, `failed`; progress stages; timeout at 120 s gives `failed` with `code = "timeout"`; only the requester can read the status (FR-043).
- [X] T100 [P] [US5] Write `apps/live/tests/lib/pdf/render-order.test.ts`. Cover: content renders in document order; a denied embed renders the `no_access` placeholder with no title or text (FR-039).

### Implementation for User Story 5

- [X] T101 [P] [US5] Add the `ExportTemplate` model to `apps/api/plane/db/models/workspace.py`. Fields per data-model.md: `workspace` (OneToOne), `definition` (JSON), `updated_by` (FK User), `updated_at`. Cites `data-model.md` `ExportTemplate.workspace`, `ExportTemplate.definition`, `ExportTemplate.updated_by`, `ExportTemplate.updated_at`.
- [X] T102 [US5] Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n export_template`. Commit the migration and the lockfile. Depends on T101.
- [X] T103 [US5] Create `apps/api/plane/app/views/workspace/export_template.py` with `GET` and `PUT` on `export-template/`. `PUT` is admin-only. Validate `definition` against the `contracts/export.md` section 5 schema: unknown keys rejected, placeholders limited, `400` with field errors. Cites `data-model.md` `ExportTemplate.definition`, `ExportTemplate.updated_by`. Depends on T101, T009.
- [X] T104 [US5] Add the route `export-template/` in `apps/api/plane/app/urls/workspace.py`. Depends on T103.
- [X] T105 [P] [US5] Create `apps/live/src/lib/pdf/template.ts`. Define the declarative schema and the renderer input. It has no code paths and makes no network calls (FR-041).
- [X] T106 [P] [US5] Create `apps/live/src/lib/pdf/image-loader.ts`. Accept only `http` and `https`. Resolve DNS first with `dns/promises`, refuse private, loopback, link-local, multicast, and unspecified addresses (IPv4 and IPv6), and connect to the validated address to avoid rebinding. Re-check each redirect. Cap size and time. Return a placeholder with the link text on refusal (FR-037, FR-038).
- [X] T107 [US5] Update `apps/live/src/lib/pdf/node-renderers.tsx`. Image nodes use the guarded loader and scale to page width (FR-037). Embed nodes use the resolved states from `apps/live/src/services/embed/resolve.service.ts`. Depends on T106, T074.
- [X] T108 [US5] Update `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`. Render header, footer, and cover from the template, filling `{title}`, `{export_date}`, and `{author}`. On a template error, use the default layout, set `template_applied=false`, and still produce the PDF (FR-042). Depends on T105, T107.
- [X] T109 [P] [US5] Create `apps/live/src/services/pdf-export/job-store.ts`. Track job state and progress stages (`resolving_embeds`, `loading_images`, `rendering`, `done`). Enforce the 120 s timeout. Restrict status reads and downloads to the requester (FR-043).
- [X] T110 [US5] Update the existing export service in `apps/live/src/services/pdf-export/` to fetch the template from the API, resolve embeds, record progress, and collect warnings. Depends on T109, T074, T108.
- [X] T111 [US5] Update `apps/live/src/controllers/pdf-export.controller.ts`. `POST /pdf-export` returns `202` with `job_id` and `status_url`. Add `GET /pdf-export/jobs/{job_id}`. Check view access against the API before queuing (FR-035). Depends on T110.
- [X] T112 [US5] Add an internal warning endpoint to `apps/api/plane/app/views/workspace/export_template.py`. It notifies workspace administrators when a template could not be applied (FR-042), reusing the existing notification task pattern in `apps/api/plane/bgtasks/notification_task.py`. Depends on T103.
- [X] T113 [P] [US5] Create `apps/web/components/pages/export/export-progress.tsx`, which shows progress while a job runs (FR-043).
- [X] T114 [P] [US5] Create `apps/web/components/pages/export/export-error.tsx`, which shows a clear message when a job fails.
- [X] T115 [US5] Create `apps/web/components/pages/export/export-template-settings.tsx` for the administrator template editor (FR-040). Depends on T103.
- [X] T116 [P] [US5] Create `apps/web/store/pages/export.store.ts` (MobX). Gate the template and job status features on `liveCoeditEnabled`. When the flag is off, the existing export is unchanged (FR-014).

**Checkpoint**: User Story 5 works independently. Exports match the page, images are safe, and templates fall back correctly.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Retention, i18n, flag-off regression, performance evidence, and quality gates

- [X] T117 [P] Create `apps/api/plane/bgtasks/page_retention_task.py`. Delete `PageVersion` and `PageUpdateLog` rows older than one year (FR-033). Cites `data-model.md` `PageUpdateLog` rules and `PageVersion.last_saved_at`. Register the task in the Celery beat schedule in `apps/api/plane/celery.py`.
- [X] T118 [P] Write `apps/api/plane/tests/unit/bg_tasks/test_page_retention_task.py`. Cover: rows older than one year are deleted; rows inside the year are kept. Depends on T117.
- [X] T119 Write the flag-off regression tests `apps/api/plane/tests/contract/app/test_live_coedit_flag_off.py` and `apps/live/tests/lib/flag-off.test.ts`. Cover: with `LIVE_COEDIT_ENABLED=false`, existing multi-editor editing works and no data is lost, and new endpoints return `403 feature_disabled` (FR-014).
- [X] T120 [P] Write the latency checks in `apps/live/tests/integration/live-coedit-latency.test.ts`. Cover: SC-001 (one-second propagation), SC-010 (presence within 2 s), and SC-006 (open for editing under 2 s). Record results in the PR description.
- [X] T121 [P] Add all new UI strings to `packages/i18n/src/locales/en/pages.json`. Mirror them to every locale with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check` (AGENTS.md "Translations").
- [X] T122 [P] Verify that every new `.py`, `.ts`, and `.tsx` file has the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).
- [X] T123 Confirm the migrations match the lockfile: `cd apps/api && uv run python manage.py makemigrations --check` and `uv run ruff check .` (AGENTS.md "Migrations").
- [X] T124 Run `pnpm check` (format, lint, types), `pnpm --filter live test`, and `pnpm --filter=@plane/editor test`. Fix any failures this feature introduced.
- [X] T125 Run the API suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`.
- [ ] T126 Walk through `specs/001-live-coedit/quickstart.md` scenarios 1 to 6 and record the results in the PR description. Include the flag-on and flag-off paths.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3, P1)**: Depends on Foundational. No dependency on other stories. This is the MVP.
- **User Story 2 (Phase 4, P2)**: Depends on Foundational and on US1 components (`readonly-guard.ts`, `use-yjs-setup.ts` awareness changes, `PageUpdateLog` writes).
- **User Story 3 (Phase 5, P3)**: Depends on Foundational and on US1 (`hocuspocus.ts` wiring, `use-collaborative-editor.ts`).
- **User Story 4 (Phase 6, P3)**: Depends on Foundational and on US1 (live document and `PageUpdateLog` writes).
- **User Story 5 (Phase 7, P4)**: Depends on US3 (`resolve.service.ts`) and on Foundational.
- **Polish (Phase 8)**: Depends on the stories it covers.

### Story Dependencies

Stories follow the priority order in spec.md (US1, US2, US3, US4, US5). Each story has its own checkpoint and test criteria. Stories US3 and US4 can run in parallel with each other once US1 is complete.

### Within Each User Story

- Tests come first and must fail before implementation.
- Types and models before services.
- Services before endpoints and UI.
- Migrations are generated one at a time, because each run rewrites `apps/api/migrations_lockfile.txt`.

### Parallel Opportunities

- Setup: T003 alongside T001 and T002.
- Foundational: T004 to T008, T010, T013, T014, T015, and T016 touch different files.
- US1 tests (T017 to T024) can all run in parallel.
- US2 tests (T047 to T051) can run in parallel.
- US3 tests (T060 to T064) can run in parallel.
- US4 tests (T077 to T081) can run in parallel.
- US5 tests (T096 to T100) can run in parallel.
- Different user stories can be staffed in parallel after US1 is complete.

---

## Parallel Example: User Story 1

```bash
# Write all US1 tests together:
Task: "T017 readonly-guard test in apps/live/tests/lib/readonly-guard.test.ts"
Task: "T018 access-recheck test in apps/live/tests/lib/access-recheck.test.ts"
Task: "T019 presence test in apps/live/tests/lib/presence.test.ts"
Task: "T020 access publish test in apps/api/plane/tests/unit/bg_tasks/test_page_access_publish.py"

# Build independent US1 modules together:
Task: "T032 presence history in apps/live/src/lib/presence-history.ts"
Task: "T038 access publish task in apps/api/plane/bgtasks/page_access_publish.py"
Task: "T042 presence store in apps/web/store/pages/presence.store.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1 (T017 to T046)
4. **STOP and VALIDATE**: Run the User Story 1 independent test and quickstart scenario 1 (quickstart.md)
5. Demo or ship behind the flag if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: test independently, MVP
3. US2: offline sync and mobile catch-up, test independently
4. US3: embeds, test independently
5. US4: versions and restore, test independently
6. US5: export and template, test independently
7. Polish: retention, i18n, regression, quality gates

Each story keeps the flag gate, so any increment can be turned off without losing data (FR-014).

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- [Story] labels map each task to its user story for traceability.
- Each story has its own checkpoint, so it can be validated alone.
- Verify tests fail before implementing.
- Migrations are generated one at a time; never edit `apps/api/migrations_lockfile.txt` by hand.
- Commit after each task or logical group.

### Decisions made while generating these tasks

No one was available to answer, so these choices were made and are recorded here.

1. **Test tasks are included.** AGENTS.md requires unit tests for all features, and plan.md names the test locations. The ordering is test-first within each story.
2. **Mobile catch-up is in US2, not a separate phase.** plan.md lists it as Phase 7, but spec.md User Story 2 acceptance scenario 5 and FR-020 cover it, so it belongs with the offline story.
3. **Presence is in US1.** FR-004 to FR-006 sit under live co-editing, and plan.md Phase 2 groups them with US1.
4. **`PageUpdateLog` is in Foundational.** The live write path (US1), the catch-up read (US2), and restore (US4) all depend on it. `ExportTemplate` is in US5 because only export uses it.
5. **FR-014 is read as plan.md Decision 1 reads it.** With the flag off, the new behaviour is hidden and the existing multi-editor path keeps working. research.md asked for product confirmation before tasks were generated. That confirmation was not available, so this reading is used. If product meant a literal single-writer mode, US1 and the flag tasks (T004 to T009) must change.
6. **Inserting user is checked on the resolve call, not stored in the node.** data-model.md lists `PageEmbed.created_by`, but the node JSON in `contracts/embeds.md` section 1 has only `targetType` and `targetId`. The contract is followed (see T070).
7. **Gaps for `/speckit-analyze` to check:**
   - `PageVersion.is_pre_restore` appears in `contracts/page-versions-restore.md` but not in the data-model.md PageVersion table. T082 adds it from the contract.
   - Retention for `PageUpdateLog` is in data-model.md but not in spec.md FR-033, which covers versions only. T117 covers both tables.
8. **The constitution is an unfilled template.** `.specify/memory/constitution.md` defines no principles, so no constitution gate applies. AGENTS.md rules are used instead.

## Implementation notes (/speckit-implement)

Recorded by the coordinator when the tasks were run. Tasks are marked `[X]` when their code and tests are in the tree and the relevant suite passed.

### Verification

- Baseline before changes (clean HEAD, after building workspace packages): `apps/live` 74 passed, 3 skipped; `@plane/editor` 23 passed.
- After changes: `apps/live` 219 passed, 4 skipped (25 files); `@plane/editor` 53 passed; `apps/web` 19 passed; `pnpm check` passed; `pnpm check:types` passed for live, editor, web and space; `@plane/i18n sync:check` passed; `ruff check` passed.
- API: Docker suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` passed with 1797 tests. The full suite was run before the last flag-off test was added. The new `test_live_coedit_flag_off.py` (13 tests) passed on its own.

### Decisions made during implementation

1. Restore is a live-side call. The API posts to `{LIVE_URL}/restore/` with the `live-server-secret-key` header, the requester's `Cookie` on that request only, and the fields `page_id`, `workspace_slug`, `project_id`, `version_id`, `actor_id`, `description_binary`, `description_html`.
2. Embed freshness: apps/live subscribes to the Redis channel `embed-stale` (payload `{target_type, target_id}`), and keeps an HTTP route as well. Freshness comes from the in-memory document, not the 10 s database save.
3. `update_id` is the SHA-256 of the raw Yjs update bytes. `access_removed` is used only when edit access was downgraded during the session; otherwise `read_only`.
4. Flag off: no new extensions or endpoints. New endpoints return 403 `feature_disabled`. The read-only guard still drops updates, as Hocuspocus already does, but sends no message.
5. External image fetches in PDF export always use the SSRF guard, even with the flag off. This changes flag-off behaviour for private or unsafe external images, which now show link placeholders. Workspace asset images are unchanged.
6. Pre-existing bug fixed: `track_page_version` read `page.description`, which does not exist, so snapshots were never saved. It now reads `description_json`.
7. Version list, detail and restore require edit access regardless of the flag (FR-034).
8. Instance config: `live_coedit_enabled` is returned from `apps/api/plane/license/api/views/instance.py` (the stores read `/api/instances/`), not from the configuration endpoint named in T005.
9. Translations: the repo namespace is `packages/i18n/src/locales/<lang>/page.json`, so the new keys went there instead of `pages.json` (T121).
10. Offline: a `rejected` message marks every pending change `failed` with `access_removed`, because the client cannot match `update_id` to a change. Discard is allowed only for `failed` changes. Copy-out extracts readable text, and is disabled when there is none.
11. Export jobs are held in memory in `apps/live`, so status and download must reach the same instance (sticky routing) or move to shared storage.
12. `apps/web` had no test runner, so vitest and happy-dom were added as devDependencies with a `test` script. The lockfile changed.

### Not done, and why

- T046 (published-page live view in `apps/space`): `apps/space` has no published-page route (it only has issue and project routes). Building one is a product decision, so it was not built.
- T126 (quickstart walkthrough and PR-recorded results): needs a running stack with two editor accounts and one viewer. Not run in this environment.
- T120 (latency checks): the test file exists and skips unless `LIVE_COEDIT_STACK_URL`, `LIVE_COEDIT_PAGE_ID` and `LIVE_COEDIT_EDITOR_TOKENS` are set. No latency numbers were recorded.
- Presence identity (FR-005, T031): the server strips email and caps `name` and `section`, but Hocuspocus relays client awareness unchanged, so a client can set its own display name or avatar. Email is never sent. Closing the gap needs a custom awareness path.
- `pageEmbedHandler` is not passed in `apps/web`, and there is no embed insert UI yet. The node, the placeholder states and the resolve hook exist and are tested.
