# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (realtime.md, http-api.md), quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and plan.md R11 names the test files and frameworks. Test tasks sit in the same phase as the code they cover.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented, tested, and shipped behind the feature flag (FR-039).

**Citations**: Tasks that implement a constrained field cite `data-model.md` as `Entity.field`. Tasks state only the rule the task adds or narrows; the canonical definition stays in `data-model.md`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- File paths are repository-relative

## Path Conventions

- **API (Django)**: `apps/api/plane/`
- **Realtime (Hocuspocus, Node)**: `apps/live/src/`, tests in `apps/live/tests/`
- **Editor (TipTap)**: `packages/editor/src/`
- **Web client (MobX stores, UI)**: `apps/web/store/`, `apps/web/core/`
- **Locales**: `packages/i18n/src/locales/<lang>/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Close the open verification items from research.md before code depends on them

- [X] T001 Install dependencies (`pnpm install`) and confirm from the installed `@hocuspocus/server` package the per-connection `readOnly` change and single-connection close APIs; record the result under R3a in `specs/001-live-coedit/research.md`
- [X] T002 [P] Confirm whether Hocuspocus awareness states can be rewritten server-side before broadcast, and record the result under R5a in `specs/001-live-coedit/research.md` (if not, the plan is to drop mismatched `user` fields)
- [X] T003 [P] Confirm what the existing single-writer path does today in `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/hooks/use-yjs-setup.ts`, and record it in `specs/001-live-coedit/research.md` (plan Assumptions: flag-off behaviour must equal current behaviour)
- [X] T004 [P] Add `LIVE_COEDIT_ENABLED=0` (default off, FR-039, research R2) to `apps/api/.env.example` and `apps/live/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The two rollout gates (environment and per-workspace flag). Every user story runs behind them, so they must exist first.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create `apps/api/plane/db/models/feature_flag.py` (COPYRIGHT header) with `WorkspaceFeatureFlag`: `workspace` FK to Workspace, `feature` string (value `live_coedit`), `enabled` boolean, unique `(workspace, feature)`, per `data-model.md` `WorkspaceFeatureFlag.workspace`, `WorkspaceFeatureFlag.feature`, `WorkspaceFeatureFlag.enabled`. Export it from `apps/api/plane/db/models/__init__.py`
- [X] T006 Generate the migration with `uv run python manage.py makemigrations db -n workspace_feature_flag` in `apps/api` (confirm the app label first), then commit the new file in `apps/api/plane/db/migrations/` and the updated `apps/api/migrations_lockfile.txt` (AGENTS.md; never edit the lockfile by hand)
- [X] T007 Create `apps/api/plane/utils/feature_flags.py` with `is_live_coedit_enabled(workspace)`. It returns true only when env `LIVE_COEDIT_ENABLED` is set and the `live_coedit` `WorkspaceFeatureFlag` row for the workspace has `enabled` true (`data-model.md` `WorkspaceFeatureFlag.enabled`; research R2). It returns false when the env flag is unset, whatever the row says
- [X] T008 Create `apps/api/plane/app/views/feature.py` with `GET /api/workspaces/{slug}/features/live_coedit/` returning `{"enabled": bool}` (contracts/http-api.md, Feature flag), and register the route in `apps/api/plane/app/urls/workspace.py`
- [X] T009 [P] Create contract test `apps/api/plane/tests/contract/app/test_feature_flag.py`: env unset returns false; env set with row absent or disabled returns false; both set returns true; non-member is denied
- [X] T010 [P] Create unit test `apps/api/plane/tests/unit/utils/test_feature_flags.py` for `is_live_coedit_enabled` covering the same four cases
- [X] T011 [P] Add `LIVE_COEDIT_ENABLED` parsing (default `0`) to `apps/live/src/env.ts`
- [X] T012 Create `apps/live/src/lib/feature-flag.ts`: `isLiveCoeditEnabled(workspaceSlug)` returns false without calling the API when the env flag is off; otherwise it calls `GET /api/workspaces/{slug}/features/live_coedit/` through `apps/live/src/services/api.service.ts` (contracts/realtime.md, Feature gate). Depends on T011
- [X] T013 [P] Create `apps/live/tests/lib/feature-flag.test.ts` (vitest): env off means no API call and false; env on with API `enabled: false` means false; env on with API `enabled: true` means true
- [X] T014 [P] Create `apps/web/store/live-coedit-feature.store.ts` (MobX) that loads the feature endpoint once per workspace and exposes `isEnabled`; register it in `apps/web/store/root.store.ts`
- [X] T015 [P] Add the store unit test next to the store, using the existing web test setup, covering loading, false-by-default, and a single request per workspace

**Checkpoint**: Foundation ready. Both gates exist, and user story work can begin.

---

## Phase 3: User Story 1 - Multiple people edit the same page at once (Priority: P1) 🎯 MVP

**Goal**: Two or more editors change the same page live and converge. Viewers see changes but cannot edit. Access is re-checked every 4 minutes (FR-010).

**Independent Test**: Open one page as two editors and one viewer. Type in each editor's session and confirm all three sessions show the same content within a few seconds. Confirm the viewer's session cannot make a change.

### Tests for User Story 1

- [X] T016 [P] [US1] Create `apps/live/tests/integration/coedit-convergence.test.ts` (vitest): two `@hocuspocus/provider` clients against a test server converge to identical `Y.Doc` state for concurrent edits in the same and in different paragraphs (SC-001, SC-002, FR-002, FR-003)
- [X] T017 [P] [US1] Create `apps/live/tests/lib/access-recheck.test.ts` covering the contracts/realtime.md table: 200 with `read_only: false` makes no change; 200 with `read_only: true` downgrades and sends `access_changed` `downgraded`; 404 closes with 4403 and sends `removed`; 5xx or timeout keeps the connection until 5 minutes pass, then closes with 4503 and sends `unknown`; page deleted closes with 4409 and sends `page_unavailable` (FR-010, SC-006)
- [X] T018 [P] [US1] Create `apps/live/tests/extensions/edit-guard.test.ts`: an update on a read-only connection is refused and the client gets `{"type":"edit_refused","reason":"read_only"}` (FR-004)
- [X] T019 [P] [US1] Create `apps/live/tests/lib/coedit-gate.test.ts`: with the flag off, the extension set matches today's single-writer set, with no re-check timer and no edit guard (FR-039)
- [X] T020 [P] [US1] Create `apps/api/plane/tests/contract/app/test_live_access_recheck.py`: the existing `PageLiveAccessEndpoint` returns 200 `read_only: true` for a downgraded viewer, 404 for a removed user, and 404 for a page the user cannot view (contracts/http-api.md, Access)

### Implementation for User Story 1

- [X] T021 [US1] Update `apps/live/src/lib/auth.ts`: when the flag is on, call the access endpoint with `action=view` and then `action=edit`, set `connectionConfig.readOnly`, and force read-only for guests (contracts/realtime.md, Connection; research R10). Store the session fields in `EditSession` (`data-model.md` `EditSession.user_id`, `EditSession.workspace_slug`, `EditSession.page_id`, `EditSession.project_id`, `EditSession.access`). The flag-off path must not change
- [X] T022 [P] [US1] Create `apps/live/src/lib/edit-session.ts`: the in-memory session with `EditSession.access` (`edit` or `view`) and `EditSession.last_access_check_at`, and the state transitions `connecting`, `editing`, `viewing`, `closed` (`data-model.md` `EditSession`, State transitions)
- [X] T023 [US1] Create `apps/live/src/lib/access-recheck.ts`: a per-connection timer that calls `PageLiveAccessEndpoint` with `action=view` every 4 minutes, updates `EditSession.last_access_check_at` on success, and applies the contracts/realtime.md result table. It closes with 4503 when 5 minutes pass without a success. The timer is cleared on disconnect. Depends on T022
- [X] T024 [US1] Create `apps/live/src/extensions/edit-guard.ts`: refuse client updates on a read-only connection and send `edit_refused` with reason `read_only` as a stateless message (contracts/realtime.md, Presence and errors; FR-004). Register it in `apps/live/src/extensions/index.ts`. Depends on T022
- [X] T025 [US1] Wire the re-check into the connection lifecycle in `apps/live/src/hocuspocus.ts`: start on connect, stop on disconnect, and send `access_changed` and `page_unavailable` through `apps/live/src/lib/stateless.ts`. Close with the codes in contracts/realtime.md (4401, 4403, 4409, 4503). Depends on T001, T023, T024
- [X] T026 [US1] Add the error codes for refused edits and re-check failures to `apps/live/src/lib/errors.ts`. Log through `@plane/logger` with IDs and status codes only, never page content (contracts/realtime.md, Errors)
- [X] T027 [US1] Update `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/hooks/use-yjs-setup.ts` so the editor goes read-only when the server says so, and handles the `access_changed` and `edit_refused` stateless messages (FR-004, US1 scenarios 4 and 5)
- [X] T028 [P] [US1] Extend `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts` for read-only mode and for the `access_changed` and `edit_refused` messages
- [X] T029 [US1] In the web page editor container under `apps/web/core/` that mounts `use-collaborative-editor` (locate with a search for that hook), mount the co-edit path only when `live-coedit-feature.store` is enabled. Otherwise keep the existing editor (FR-039). Depends on T014
- [X] T030 [US1] Show the refusal and access-change messages as toasts from `@plane/blocks/toast` in the editor container under `apps/web/core/` (FR-004, FR-010)
- [X] T031 [P] [US1] Add the new user-facing strings (edit refused, access changed as downgraded, removed, or unknown, page unavailable) to `packages/i18n/src/locales/en/page.json`. Sync the other locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Story 1 works with the flag on, and the flag-off path is unchanged (T019). It is the MVP increment.

---

## Phase 4: User Story 2 - See who else is on the page (Priority: P1)

**Goal**: Participants see each other's name, avatar, section, and cursor. A joiner sees current participants and the last 30 minutes of activity.

**Independent Test**: Open a page as two users. Each sees the other's name, avatar, and cursor position within a couple of seconds, and moving the cursor updates the other session.

**Depends on**: User Story 1 (connection and read-only state)

### Tests for User Story 2

- [X] T032 [P] [US2] Create `apps/live/tests/extensions/presence.test.ts`: the server overwrites `user.name` and `user.avatar` from the authenticated context. Client-supplied `user` fields are dropped. Email never appears. Guests get name and avatar only (FR-015, FR-009)
- [X] T033 [P] [US2] Create `apps/live/tests/extensions/activity-history.test.ts`: join, leave, and presence events are pushed to the Redis list; the list is trimmed to 200; the key expires 30 minutes after the last write; a history request returns newest first, at most 200 entries, each at most 30 minutes old (FR-016; contracts/realtime.md, Stateless)

### Implementation for User Story 2

- [X] T034 [US2] Create `apps/live/src/extensions/presence.ts`: replace the awareness `user` field with the server-set identity from the context. Use the R5a result from T002: if rewriting is not possible, drop mismatched updates. Guests get name and avatar only. Cite `data-model.md` `Presence` (`user.name`, `user.avatar`, section, cursor, selection). Email is never sent
- [X] T035 [US2] Create `apps/live/src/lib/activity-history.ts` on the Redis client in `apps/live/src/redis.ts`: key `liveco:activity:{page_id}`, `LPUSH` on each event, `LTRIM` to 200, `EXPIRE` 30 minutes after the last write. Cite `data-model.md` `ActivityEvent.type` (`join`, `leave`, `presence`), `ActivityEvent.user` (`display_name` and `avatar` only), `ActivityEvent.section`, `ActivityEvent.at`, and the Limits
- [X] T036 [US2] Record join and leave events in `apps/live/src/extensions/presence.ts` (connect and disconnect hooks) through `apps/live/src/lib/activity-history.ts`. Remove a disconnected participant's cursor so it disappears within 30 seconds (US2 scenario 4). Depends on T034, T035
- [X] T037 [US2] Handle the stateless `activity_history_request` in `apps/live/src/lib/stateless.ts` and reply with `activity_history` (contracts/realtime.md, Stateless). Depends on T035
- [X] T038 [US2] Derive `section` from the heading the cursor sits under and send it in the awareness state, in `packages/editor/src/hooks/use-collaborative-editor.ts` (research R5). Cite `data-model.md` `Presence` (section)
- [X] T039 [US2] Create `apps/web/store/pages/live-presence.store.ts` (MobX) for participants, cursors, and sections, and register it with the page store setup used by `apps/web/store/pages/`
- [X] T040 [US2] Request the activity history once on join through the stateless message and load it into the presence store (FR-016; US2 scenario 3). Depends on T037, T039
- [X] T041 [US2] Render the participant list with avatars, sections, and cursor colour in the page editor header under `apps/web/core/`. Show guests by name and avatar only. Depends on T039
- [X] T042 [P] [US2] Add unit tests for `apps/web/store/pages/live-presence.store.ts` using the existing web test setup
- [X] T043 [P] [US2] Add the presence and history strings to `packages/i18n/src/locales/en/page.json`. Sync the other locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Presence and late-joiner history work on top of User Story 1.

---

## Phase 5: User Story 3 - Keep editing while offline and sync later (Priority: P2)

**Goal**: Offline edits stay on the device, show as waiting to sync, and merge on reconnect with no age limit. Edits are kept if access was removed.

**Independent Test**: Put a device offline, make edits, and have a colleague edit another part of the page. Bring the device back online. Confirm both sets of edits show on all sessions and none are lost.

**Depends on**: User Story 1 (Yjs merge and `onAuthenticate` refusal)

### Tests for User Story 3

- [X] T044 [P] [US3] Create `packages/editor/src/hooks/__tests__/offline-sync-state.test.ts`: `pending` is true when the local state vector is ahead of the acknowledged one; the status moves through `waiting`, `syncing`, `synced`; a batch is cleared only after server acknowledgement; `blocked_by_access` is set on refusal (`data-model.md` `OfflineChangeBatch.pending`, `OfflineChangeBatch.status`; research R4)
- [X] T045 [P] [US3] Create `apps/live/tests/integration/offline-reconnect.test.ts`: a client with local updates reconnects and the server returns only the missing updates; a reconnect refused by `onAuthenticate` applies nothing (FR-013, FR-014, SC-004)
- [X] T046 [P] [US3] Add a test case in `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts` that a reload with unsynced edits keeps them in IndexedDB and sends them on reconnect (US3 scenario 6)

### Implementation for User Story 3

- [X] T047 [US3] Create `packages/editor/src/hooks/offline-sync-state.ts`: after each sync step, record the server's state vector as the acknowledged vector. Compute `pending` with a `Y.encodeStateVector` comparison. Clear the batch only after acknowledgement. Cite `data-model.md` `OfflineChangeBatch.page_id`, `OfflineChangeBatch.pending`, `OfflineChangeBatch.status`
- [X] T048 [US3] Update `packages/editor/src/hooks/use-yjs-setup.ts` to use `offline-sync-state.ts`. When `onAuthenticate` refuses a reconnect (404 or read-only denial for edit), keep the IndexedDB updates and set `blocked_by_access` (FR-014). Depends on T047
- [X] T049 [US3] Confirm that no age-based rejection exists in `apps/live/src/extensions/database.ts` or in `onAuthenticate` in `apps/live/src/lib/auth.ts`. Remove any found (FR-013; spec Assumptions: offline edits have no maximum age)
- [X] T050 [US3] Warn the user before any offline edit is discarded when local storage is full, and never drop unsynced edits silently. Implement in `packages/editor/src/hooks/offline-sync-state.ts` (spec Edge Cases)
- [X] T051 [US3] Show the "changes waiting to sync" indicator in the page editor header under `apps/web/core/` (FR-012; US3 scenario 1), and the blocked-access message with the statement that edits are kept on the device (FR-014). Depends on T047
- [X] T052 [P] [US3] Add the waiting, syncing, and blocked strings to `packages/i18n/src/locales/en/page.json`. Sync the other locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Offline edits merge on reconnect, and blocked edits are kept on the device.

---

## Phase 6: User Story 4 - Restore an earlier version of a page (Priority: P2)

**Goal**: Editors preview and restore past versions while others type. Versions are recorded every 5 minutes of active editing and after 60 seconds idle. The version that a restore replaces is kept.

**Independent Test**: Make several edits over time so the history has at least three versions. Restore an older one and confirm all open sessions show it, and the previous current version is still listed.

**Depends on**: User Story 1 (live document for CRDT apply)

### Tests for User Story 4

- [X] T053 [P] [US4] Create `apps/api/plane/tests/unit/bg_tasks/test_page_version_throttle.py`: a snapshot every 5 minutes of active editing; one at the end of 60 seconds idle; throttled per page, not per user (FR-022; research R7)
- [X] T054 [P] [US4] Create `apps/api/plane/tests/unit/bg_tasks/test_page_version_retention.py`: the 20-version cap no longer deletes versions of live-coedit pages, and retention is at least 1 year (FR-026)
- [X] T055 [P] [US4] Create `apps/api/plane/tests/contract/app/test_page_version_restore.py`: edit access returns 202 with `restored_version` and `replaced_version`; view-only returns 403 `Restore requires edit access`; a hidden page returns 404; the replaced version is listed afterwards (FR-024, FR-025; US4 scenario 5)
- [X] T056 [P] [US4] Create `apps/live/tests/lib/restore.test.ts`: a restore applied while another client types keeps both changes and converges; two restores apply in arrival order and each is recorded (US4 scenario 3; spec Edge Cases)

### Implementation for User Story 4

- [X] T057 [US4] Remove the 20-version cap for live-coedit pages in `apps/api/plane/bgtasks/cleanup_task.py` (`get_page_versions_queryset`, the `row_num__gt=20` filter). Keep versions at least 1 year, and rely on the existing cascade when a page is deleted (`data-model.md` `PageVersion` Retention and Count limit; FR-026)
- [X] T058 [US4] Update `apps/api/plane/bgtasks/page_version_task.py`: replace the per-user 600-second coalescing with per-page throttling (5 minutes active, 60 seconds idle). Set `PageVersion.owned_by` to the member who caused the snapshot. Reject a live-coedit version without `PageVersion.description_binary` (`data-model.md` `PageVersion.description_binary`, `PageVersion.owned_by`; research R7)
- [X] T059 [US4] Log the `description_binary` size of each recorded version as IDs and sizes only, with no content, in `apps/api/plane/bgtasks/page_version_task.py` (research R7 storage measurement; plan Risks)
- [X] T060 [US4] Call the throttled version recording from `apps/live/src/extensions/database.ts` (`onStoreDocument`) and from the idle timer (research R7; plan Phase C). Depends on T058
- [X] T061 [US4] Add `POST .../versions/{pk}/restore/` to `apps/api/plane/app/views/page/version.py`. Require edit access (403 for view-only). Return 404 for an unknown or hidden page. Record the current content as a new version first, with `PageVersion.owned_by` set to the requester. Then apply the chosen version through the live server, or write `description_binary` directly with `updated_at` bumped when no session is open. The chosen version is never changed (contracts/http-api.md; FR-024, FR-025; `data-model.md` `PageVersion` Restore and Immutability). Depends on T058
- [X] T062 [US4] Register the restore route in `apps/api/plane/app/urls/page.py` near the existing version routes (lines 63 to 70)
- [X] T063 [US4] Create `apps/live/src/lib/restore.ts`: apply restored content as a Yjs change to the open document so it merges with concurrent edits (FR-024; research R7 step 3)
- [X] T064 [US4] Add the internal restore route to `apps/live/src/controllers/collaboration.controller.ts`, which calls `apps/live/src/lib/restore.ts`. Depends on T063
- [X] T065 [US4] Build the version history UI under `apps/web/core/`: list with time and author, preview without changing the page, and a restore action shown only with edit access (FR-023; US4 scenarios 1, 5)
- [X] T066 [US4] Show restore success and failure as toasts from `@plane/blocks/toast`, and show the restored content to open sessions. Depends on T061, T065
- [X] T067 [P] [US4] Add the version history and restore strings to `packages/i18n/src/locales/en/page.json`. Sync the other locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Restore works for all open sessions, and the replaced version can itself be restored.

---

## Phase 7: User Story 5 - Embed a live block from another page or issue (Priority: P3)

**Goal**: An embed block shows the current content of a page or work item, with access decided separately for each viewer. Nesting goes 3 levels deep, cycles are caught, and unavailable sources show a placeholder.

**Independent Test**: Create page A with an embed of page B. Edit B and confirm the change shows in A's embed without editing A. Confirm a user who can see A but not B sees a restricted placeholder.

**Depends on**: User Story 1 (editing and access foundations)

### Tests for User Story 5

- [X] T068 [P] [US5] Create `apps/api/plane/tests/unit/utils/test_embed_resolver.py`: nesting stops at depth 3 with `depth_exceeded`; a repeated source gives `cycle`; a deleted or archived source gives `unavailable`; a restricted source carries no title, text, or image data; a guest sees only published sources (FR-007, FR-009, FR-019 to FR-021)
- [X] T069 [P] [US5] Create `apps/api/plane/tests/contract/app/test_embeds_resolve.py`: more than 50 embeds returns 400; each embed gets its own decision; access to the container does not grant access to a source; a restricted result has no `content` (FR-008, SC-007; contracts/http-api.md, Embeds)
- [X] T070 [P] [US5] Create `packages/editor/src/extensions/page-embed/__tests__/page-embed.test.ts`: the node stores only `source_type` and `source_id`, and writing a resolved result into the document is refused (FR-018; `data-model.md` `EmbedBlock`)

### Implementation for User Story 5

- [X] T071 [US5] Create `apps/api/plane/utils/embed_resolver.py`: for each embed, make a separate viewer decision (`ProjectPagePermission` semantics for pages, work-item visibility for work items). Follow nested embeds to depth 3, track a `visited` set for cycles, and return `status`, `depth`, and `content` as `ok`, `restricted`, `unavailable`, `cycle`, or `depth_exceeded`. Cite `data-model.md` `EmbedBlock.source_type`, `EmbedBlock.source_id`, and the EmbedBlock resolution result (`status`, `content`, `depth`)
- [X] T072 [US5] Apply the guest rule in `apps/api/plane/utils/embed_resolver.py`: guests see only published sources, using the checks in `apps/api/plane/app/views/page/base.py` (research R10; FR-009)
- [X] T073 [US5] Verify that the work-item resolver returns the current title, status, and description, and fix it if not (plan Risks: work-item content source to confirm in Phase D; US5 scenario 2). Implement in `apps/api/plane/utils/embed_resolver.py`. Depends on T071
- [X] T074 [US5] Create `apps/api/plane/app/views/embed.py` with `POST /api/workspaces/{slug}/embeds/resolve/`. Reject more than 50 embeds with 400. Return the `results` shape from contracts/http-api.md. Register the route in `apps/api/plane/app/urls/workspace.py`. Depends on T071, T072
- [X] T075 [US5] Create the `page-embed` TipTap atom node in `packages/editor/src/extensions/page-embed/`, with attributes `source_type` (`page` or `work_item`) and `source_id` (UUID) only (`data-model.md` `EmbedBlock.source_type`, `EmbedBlock.source_id`). Register it in `packages/editor/src/extensions/index.ts` and add `PAGE_EMBED` to `packages/editor/src/constants/extension.ts`
- [X] T076 [US5] Render resolved results in the `page-embed` node view, including the "already shown above" cycle marker and the "nested content not shown" depth marker. Reuse the output rendering in `packages/editor/src/extensions/work-item-embed/` (contracts/http-api.md; US5 scenarios 4, 6)
- [X] T077 [US5] Create `packages/editor/src/hooks/use-embed-resolution.ts`: re-request resolution every 5 seconds while the page is visible (research R6). Depends on T074
- [X] T078 [P] [US5] Add the embed marker strings (already shown above, nested content not shown, restricted, source unavailable) to `packages/i18n/src/locales/en/editor.json`. Sync the other locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Embeds resolve per viewer, and the restricted and cycle cases hold.

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P3)

**Goal**: PDF export with resolved embeds, resized images, and an optional declarative workspace template. The export has a 60-second deadline.

**Independent Test**: Export a page with text, a table, two external images, and one embed with no template, and confirm all of it appears. Then apply a template and confirm the header, footer, cover, and computed fields.

**Depends on**: User Story 5 (embed resolution) and the existing PDF exporter

### Tests for User Story 6

- [X] T079 [P] [US6] Create `apps/api/plane/tests/unit/utils/test_export_template.py`: the validator accepts only the allowlisted elements (`header`, `footer`, `cover`, `section_styles`) and the computed fields `page_title`, `export_date`, `author`; it enforces size and count limits; it names the offending field; nothing is saved on failure (FR-030, FR-031; `data-model.md` `ExportTemplate.definition`, Validation rules)
- [X] T080 [P] [US6] Create `apps/api/plane/tests/contract/app/test_export_template.py`: admin PUT returns 200 with `version`; non-admin PUT returns 403; invalid PUT returns 422 with `errors`, and no version is applied partially (FR-029; US6 scenario 5; contracts/http-api.md)
- [X] T081 [P] [US6] Create `apps/live/tests/services/pdf-export/export-deadline.test.ts`: an export past 60 seconds returns 408 `export_timeout`; the template version is pinned at start even if a new version is uploaded mid-export (FR-031, FR-032)
- [X] T082 [P] [US6] Create `apps/live/tests/services/pdf-export/image-normalize.test.ts`: images are resized and converted, and an unretrievable image becomes a labeled placeholder listed in `missing_images` (FR-028)
- [X] T083 [P] [US6] Create `apps/live/tests/services/pdf-export/embed-resolution.test.ts`: embeds resolve with the exporter's identity, and a restricted embed renders as a placeholder with no source content (US6 scenario 2; FR-007)

### Implementation for User Story 6

- [X] T084 [US6] Create `apps/api/plane/db/models/export.py` (COPYRIGHT header) with `ExportTemplate`: `workspace` FK unique, `version` integer, `definition` JSON, `uploaded_by` FK User. Also `ExportJob`: `page` FK, `requested_by` FK User, `template_version` nullable integer, `status` (`running`, `succeeded`, `failed`, `timed_out`), `missing_images` JSON list, `started_at`, `finished_at`. Cite `data-model.md` for each `ExportTemplate.*` and `ExportJob.*` field. Export from `apps/api/plane/db/models/__init__.py`
- [X] T085 [US6] Generate the migration with `makemigrations db -n live_coedit_export` in `apps/api`, and commit `apps/api/migrations_lockfile.txt` with it. Depends on T084 and T006. Run after T006 and before T099 in sequence, never in parallel, because they share the `db` app
- [X] T086 [US6] Create `apps/api/plane/utils/export_template.py`: the allowlist validator for elements, computed fields, and size and count limits. It rejects anything that would run code or make network requests (FR-030, FR-031; `data-model.md` `ExportTemplate.definition`)
- [X] T087 [US6] Create `apps/api/plane/app/views/export/template.py` with `GET` and `PUT /api/workspaces/{slug}/export-template/`. Only administrators can write. A valid upload increments `ExportTemplate.version`. A refused upload returns 422 with `errors` and stores nothing (`data-model.md` `ExportTemplate.version`; contracts/http-api.md). Register the route in `apps/api/plane/app/urls/workspace.py`. Depends on T084, T086
- [X] T088 [US6] In `apps/live/src/services/pdf-export/pdf-export.service.ts`, read the template version when the export starts and use it throughout. Record an `ExportJob` with `template_version`, `started_at`, and `finished_at`. Enforce the 60-second deadline with `apps/live/src/services/pdf-export/effect-utils.ts` (FR-031, FR-032; research R9). Depends on T087
- [X] T089 [US6] Resolve embeds in the export through `POST /api/workspaces/{slug}/embeds/resolve/` with the exporter's identity, before rendering. Restricted and unavailable embeds render as labeled placeholders (FR-027; research R9 step 1). Depends on T074, T088
- [X] T090 [US6] Create `apps/live/src/services/pdf-export/image-normalize.ts`: resize and convert images to JPEG with `sharp` at a fixed maximum edge. Use a labeled placeholder for an image that cannot be retrieved, and record its asset ID in `ExportJob.missing_images` (FR-028; research R9 step 2)
- [X] T091 [US6] Create `apps/live/src/lib/pdf/template-renderer.tsx` (COPYRIGHT header) that applies the header, footer, cover, section styles, and computed fields `page_title`, `export_date`, and `author`. It makes no network calls and reads only the exported page. Wire it into `apps/live/src/lib/pdf/plane-pdf-exporter.tsx` (FR-029, FR-031)
- [X] T092 [US6] Update `apps/live/src/controllers/pdf-export.controller.ts` to return the `X-Export-Report` header (`missing_images`, `template_version`, and embed counts), 408 `export_timeout`, and 422 for an invalid template (contracts/http-api.md, Export). Keep the existing body fields. Depends on T088, T089, T090, T091
- [X] T093 [US6] Add the export and template UI (export action, download on success, missing-image report, and template errors) under `apps/web/core/`. Depends on T092
- [X] T094 [P] [US6] Add the export and template strings to `packages/i18n/src/locales/en/page.json`. Sync the other locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Export produces the embedded, resized, and templated PDF within the deadline.

---

## Phase 9: User Story 7 - Catch up on changes without a live connection (Priority: P3)

**Goal**: An authorized client gets every change after version N in order, or is told to fetch the full page when N is outside retention. It can also send its own waiting changes.

**Independent Test**: Make changes from another session. From a client with no live connection, request changes since a known point. Confirm that all later changes come back in order and that applying them rebuilds the current page.

**Depends on**: User Story 1 (live write path), User Story 3 (same sync rules)

### Tests for User Story 7

- [X] T095 [P] [US7] Create `apps/api/plane/tests/unit/models/test_page_update_log.py`: `seq` increases per page and never goes backward; `(page, seq)` is unique; `actor` may be null for server-side restores (`data-model.md` `PageUpdateLog.seq`, `PageUpdateLog.actor`; Validation rules)
- [X] T096 [P] [US7] Create `apps/api/plane/tests/contract/app/test_page_updates.py`: GET `since_seq` returns only changes after N, in order; an out-of-retention N returns 410 `fetch_full_page`; no access returns 404 with no content; POST by view-only returns 403 and applies nothing; a stale POST returns 409 `fetch_full_page`; a valid POST returns 200 with `applied` and `head_seq` (FR-033 to FR-035; contracts/http-api.md, Catch-up)
- [X] T097 [P] [US7] Create `apps/live/tests/integration/update-log-rebuild.test.ts`: applying the updates returned by the catch-up API to an empty `Y.Doc` rebuilds the current page (SC-012; quickstart US7 step 4)

### Implementation for User Story 7

- [X] T098 [US7] Add `PageUpdateLog` to `apps/api/plane/db/models/page.py` (COPYRIGHT header is already present in that file, so only add the model): `workspace` FK cascade, `page` FK cascade on permanent delete, `seq` bigint, `update` binary, `actor` FK User nullable, `created_at`. Unique `(page, seq)` and an index on `(page, seq)`. Cite `data-model.md` `PageUpdateLog.workspace`, `PageUpdateLog.page`, `PageUpdateLog.seq`, `PageUpdateLog.update`, `PageUpdateLog.actor`, `PageUpdateLog.created_at`, and the Constraints. Export it from `apps/api/plane/db/models/__init__.py`
- [X] T099 [US7] Generate the migration with `makemigrations db -n page_update_log` in `apps/api`, and commit `apps/api/migrations_lockfile.txt` with it. Depends on T098, and runs after T085 in sequence
- [X] T100 [US7] Create `apps/api/plane/app/views/page/updates.py` with the internal append path. It assigns `seq` for the page under a row lock on the page and writes one `PageUpdateLog` row per committed update, with `actor` null for server-side restores (`data-model.md` `PageUpdateLog.seq`; research R8). Depends on T099
- [X] T101 [US7] In `apps/live/src/extensions/database.ts`, batch each committed Yjs update from `onChange` and send it through `apps/live/src/services/api.service.ts` to the append path (research R8). Depends on T100
- [X] T102 [US7] Add the GET `.../updates/?since_seq=` handler to `apps/api/plane/app/views/page/updates.py`: return updates after `since_seq` in order, with nothing at or before it. Return 410 `{"action": "fetch_full_page"}` when `since_seq` is older than the earliest retained entry, and 404 for callers who cannot view the page (contracts/http-api.md, Catch-up; FR-033, FR-034). Depends on T100
- [X] T103 [US7] Add the POST `.../updates/` handler to `apps/api/plane/app/views/page/updates.py`. Only edit access is allowed (403 with nothing applied otherwise). Return 409 `fetch_full_page` when the page has changed and the updates cannot be applied, and otherwise 200 with `applied` and `head_seq`. Apply the FR-013 and FR-014 rules: no age limit, and access checked at the time of the request (FR-035). Depends on T100
- [X] T104 [US7] Register the GET and POST routes in `apps/api/plane/app/urls/page.py`. Depends on T102, T103
- [X] T105 [US7] Trim `PageUpdateLog` rows to the same 1-year retention as the page versions in `apps/api/plane/bgtasks/cleanup_task.py`. Rely on the cascade for permanent deletion (`data-model.md` `PageUpdateLog` Validation rules; FR-026)

**Checkpoint**: Catch-up returns ordered changes, refuses stale positions with 410, and checks access on every request.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks and rollout safety that span every story

- [X] T106 Confirm the COPYRIGHT header on every new `.py`, `.ts`, and `.tsx` file, as checked by `COPYRIGHT_CHECK.md`
- [X] T107 [P] Run `pnpm --filter=@plane/i18n sync:check --ci` and confirm all locales match `en`
- [X] T108 [P] Confirm that no log line in the new code carries page content. Check `apps/live/src/lib/` and `apps/api/plane/app/views/` for logs of bodies, titles, or updates (contracts/http-api.md, Errors)
- [X] T109 Run the flag-off regression: with `LIVE_COEDIT_ENABLED` unset, the existing editor tests pass unchanged (quickstart.md section 5; FR-039)
- [X] T110 Run `pnpm check` (format, lint, types) and `pnpm turbo run test --filter=live` and `--filter=@plane/editor`, and fix any failures
- [X] T111 Run the API unit and contract suites with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit`, then the full suite, then `docker compose -f docker-compose-test.yml down -v`
- [ ] T112 Walk through quickstart.md sections 3 and 4 with the flags on, and record the result of each success criterion (SC-001 to SC-012) in `specs/001-live-coedit/quickstart.md` or the PR description
- [X] T113 [P] Update `specs/001-live-coedit/research.md` with the R3a and R5a results and the storage measurements from T059, and mark the open items as closed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 gate T023 and T034
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Story 1 (Phase 3, P1)**: Depends on Foundational. MVP
- **User Story 2 (Phase 4, P1)**: Depends on User Story 1 (connection and read-only state)
- **User Story 3 (Phase 5, P2)**: Depends on User Story 1 (merge and refusal path)
- **User Story 4 (Phase 6, P2)**: Depends on User Story 1 (live document for CRDT apply). Independent of US2 and US3
- **User Story 5 (Phase 7, P3)**: Depends on User Story 1. Independent of US2 to US4
- **User Story 6 (Phase 8, P3)**: Depends on User Story 5 (embed resolution in export)
- **User Story 7 (Phase 9, P3)**: Depends on User Story 1 (write path). Ships last and can be deferred without blocking US1 to US6
- **Polish (Final Phase)**: Depends on the stories being shipped

### Story-level dependency graph

```text
Setup -> Foundational -> US1 -+-> US2
                              +-> US3
                              +-> US4
                              +-> US5 -> US6
                              +-> US7 (after US3 rules)
```

### Within Each User Story

- Tests are written in the same phase and must fail before the code they cover is complete
- Contracts and models before services
- Services before endpoints and controllers
- Core implementation before the UI

### Shared-file ordering

- **Migrations**: T006, T085, and T099 all touch the `db` app. Run them in that order, never in parallel, so `apps/api/migrations_lockfile.txt` stays consistent (AGENTS.md)
- **`apps/api/plane/app/urls/page.py`**: T062 (US4) and T104 (US7) edit the same file. Do them in sequence
- **`apps/api/plane/bgtasks/cleanup_task.py`**: T057 (US4) and T105 (US7) edit the same file. Do them in sequence

### Parallel Opportunities

- Setup: T002, T003, T004 run in parallel
- Foundational: T009, T010, T011, T013, T014, T015 run in parallel after T005 to T008 are in place
- Within each story, all test tasks marked [P] run in parallel
- Stories US2 to US5 can start in parallel once US1 is merged, given separate owners

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "T016 coedit-convergence.test.ts in apps/live/tests/integration/"
Task: "T017 access-recheck.test.ts in apps/live/tests/lib/"
Task: "T018 edit-guard.test.ts in apps/live/tests/extensions/"
Task: "T019 coedit-gate.test.ts in apps/live/tests/lib/"
Task: "T020 test_live_access_recheck.py in apps/api/plane/tests/contract/app/"

# Launch the independent implementation files together:
Task: "T022 edit-session.ts in apps/live/src/lib/"
Task: "T031 en/page.json strings in packages/i18n/src/locales/en/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001 to T004)
2. Complete Phase 2: Foundational (T005 to T015). This blocks all stories
3. Complete Phase 3: User Story 1 (T016 to T031)
4. **STOP and VALIDATE**: run quickstart.md US1, with the flag on and off
5. Ship behind the flag to one workspace

### Incremental Delivery

1. Setup + Foundational: gates are in place
2. US1: live co-edit with access re-check (MVP)
3. US2: presence and late-joiner history
4. US3: offline sync
5. US4: version restore
6. US5: embeds, then US6: export (depends on US5)
7. US7: catch-up, last, and deferrable

Each story is shipped behind `LIVE_COEDIT_ENABLED` and the workspace flag, so it can be paused without losing work.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map each task to a user story for traceability
- Each user story is independently testable against its Independent Test
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story on its own

### Decisions made while generating these tasks (no reviewer was available)

1. **Tests included.** AGENTS.md requires unit tests for every feature, and plan R11 names the test files. Test tasks sit beside the code they cover.
2. **Flags first.** Both gates (env `LIVE_COEDIT_ENABLED` and the `WorkspaceFeatureFlag` row) are in Foundational, because every story runs behind them (FR-039).
3. **File locations for new modules** follow plan.md. Choices where plan.md left the file open: `WorkspaceFeatureFlag` in a new `apps/api/plane/db/models/feature_flag.py`; `PageUpdateLog` in `page.py` (plan wording); `ExportTemplate` and `ExportJob` in a new `export.py`; the resolver in `apps/api/plane/utils/embed_resolver.py`; the restore apply in `apps/live/src/lib/restore.ts`; the export `sharp` step in `apps/live/src/services/pdf-export/image-normalize.ts`.
4. **Migration app label.** Tasks assume the `db` app. T006 says to confirm it before running.
5. **Version recording.** Tasks follow FR-022 as written, with periodic snapshots. The research R7 idea of skipping unchanged content is not in these tasks. It is a possible later optimisation to measure first (T059).
6. **Not a task: Grants mapping.** Platform (authz) reviewers must confirm the mapping from "Grants" to `ProjectPagePermission` before US1 ships (plan Risks). This is a human sign-off, not code.
7. **Not a task: mobile client.** The spec and plan keep the mobile offline client out of scope. US7 covers the server API only.
8. **Verification gates.** T001 and T002 can change the design of T023 and T034. If Hocuspocus cannot change `readOnly` or rewrite awareness, revisit those tasks before implementing them.

### Implementation decisions (recorded during /speckit-implement, no reviewer available)

9. **Read-only at connect and on re-check (T001, R3a).** `readOnly` is changed on the open connection (`connection.readOnly`). `edit_refused` and `access_changed` are sent by the server as stateless messages, because Hocuspocus only sends a sync status on refusal.
10. **Presence identity (T002, R5a).** Hocuspocus cannot rewrite awareness before broadcast. Chosen approach: the server sends an identity roster (clientID to server-known name and avatar) and the web client renders names from the roster, not from awareness `user`. In addition, `beforeHandleMessage` closes the connection when an awareness `user` carries any field other than `name` and `avatar` (for example an email), so no extra identity data is ever broadcast. Owner sign-off is still needed for the authz mapping (item 6).
11. **Flag-off path (T003, R4a).** The existing single-writer path has no lock and already refuses server-side updates on read-only connections. No change is made to it when the flag is off.
12. **Feature gate (T007, T012, T014).** Both gates are required, and only an explicit `enabled: true` counts as on (fail closed). The live server forwards the user's cookie to the flag endpoint, which needs a session.
13. **Page-deleted signal (T023, T025).** `PageLiveAccessEndpoint` returns 404 for a deleted page, the same as for removed access, so `page_unavailable` and close 4409 are not reachable yet. Deleted pages therefore currently close as `removed` (4403). Follow-up for the API owner: return 410 for deleted or archived pages on the live-access endpoint.
14. **Editor location (T029, T030, T041, T051, T065, T093).** `apps/web/core/` does not exist in this repository. The equivalent containers are under `apps/web/components/pages/`, and `apps/web/store/` is used for stores.
15. **Editor flag (T027 to T031).** The editor reacts to co-edit messages only when the co-edit flag is passed in, so flag-off behaviour is unchanged even if the server sends them.
16. **Stateless presence roster (T034, T037, T040).** The server sends `presence_roster` to each local connection (not broadcast over Redis), and history uses the `activity_history` shape in contracts/realtime.md. Presence covers participants on the local server instance only; a shared identity store is needed before multi-instance rollout.
17. **Live throttle and idle snapshot (T053 to T060).** The API records a live snapshot at most every 5 minutes, and schedules a 60-second idle check that records only if the content changed. No extra live-server call is needed because the description PATCH already runs the recording path (T060).
18. **Restore semantics (T061, T063, T064).** The restore is applied on the open document as a block-level replacement, so typing in blocks the restore does not change is kept. Typing inside a rewritten block can be lost from the live page; the pre-restore snapshot keeps it. This is narrower than the spec's "both kept" wording (US4 scenario 3): a text-level merge is a follow-up. A restore with no open session writes the version binary directly and appends a catch-up row (actor null).
19. **Catch-up conflict rule (T103) vs FR-013.** A stale POST (base sequence ahead of the head, or older than the retained history) returns 409 `fetch_full_page`. The client keeps its batch on the device and re-sends after fetching. Offline edits still have no age limit. If FR-013 should win, change the rule to merge instead of refusing.
20. **Catch-up append (T101).** The live server logs each committed client update once (from the writing connection), batches per page for 250 ms, retries 5 times on 429 or 5xx, and never logs content. A restore applied to an open document is logged with the restoring user as actor, not null.
21. **ExportJob (T088).** The live server has no database access, so export jobs are created and finished through two small API endpoints (`export-jobs/`). A job-create failure fails the export; a job-finish failure still returns the PDF and logs IDs.
22. **Embeds (T071 to T074).** A page's content is `Page.description_json`. A guest sees a page only when it is public and they own it or the project allows guests to view all features. Work items follow the existing `issue_hidden_from_guest` rule, which is narrower than FR-009's wording and needs a reviewer decision. Depth numbering follows the contract (top-level depth 1, content shown to depth 3, depth_exceeded at 4), which differs from the data model's 0-to-3 wording. A request resolves at most 200 sources.
23. **Migrations.** `0126_workspace_feature_flag`, `0127_live_coedit_export`, `0128_page_update_log` were generated with makemigrations; `migrations_lockfile.txt` was updated by the tool.
24. **Open items for owners (not closed by code).** Authz sign-off on the Grants mapping (item 6); R5a presence-identity sign-off (item 10); storage measurement of `description_binary` sizes during rollout (research R7a); native review of the machine-drafted translations in the 21 non-English locales; the pre-existing `track_page_version` flag-off branch that reads `page.description`, which is not a field on `Page` (found, not changed, since flag-off behaviour must stay as it is).
25. **T112 not ticked.** The quickstart walkthrough needs browsers and a measured environment. Section 6 of quickstart.md records the status of each success criterion (SC-001 to SC-012) honestly; SC-001, SC-003, SC-005 and SC-011 are not verified by any automated check.
