# Tasks: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit-offline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request TDD, but AGENTS.md requires unit tests for every feature, and the contracts list the test files per story. Each story's test tasks come before its implementation tasks.

**Organization**: Tasks are grouped by user story (US1–US7, priorities from spec.md) to enable independent implementation and testing of each story. All work is behind `FEATURE_COEDIT` (default off, FR-010).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Paths are repository-relative. Where a path is marked "locate with …", the exact file is an existing one that the task names by search, because the design documents do not fix it.
- Citations in the form `data-model.md \`Entity.field\`` point at the canonical field definition.

## Path Conventions

- **Django API**: `apps/api/plane/` (models in `db/models/page.py`, views in `app/views/page/`, tasks in `bgtasks/`)
- **Live server**: `apps/live/src/` and `apps/live/tests/` (Hocuspocus, Vitest)
- **Editor and shared packages**: `packages/editor/src/`, `packages/services/src/`, `packages/i18n/src/locales/`
- **Apps**: `apps/web/`, `apps/space/`, `apps/admin/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify the assumptions the design marks **Verify**, and add the feature flag.

- [ ] T001 Verify the Hocuspocus 3.x and client assumptions marked **Verify** in `specs/001-live-coedit-offline/research.md` (R-002: per-connection `readOnly` change and close from the server; R-003: `onAwarenessUpdate` can filter before relay; R-005: provider unsynced state for pending markers; R-008: server-side `doc.transact` persisted by `storeDocument`). Record each outcome in research.md under its R-ID. Dependent tasks read these outcomes.
- [ ] T002 [P] Verify R-012 and R-013 in `specs/001-live-coedit-offline/research.md`: that the instance configuration endpoint in `apps/api/plane/license/api/views/instance.py` is reachable without workspace context, and that the published-page path (`Page.access == PUBLIC_ACCESS`, views in `apps/api/plane/space/views/`) is the one the spec means by "published". Record outcomes in research.md.
- [ ] T003 [P] Add the `FEATURE_COEDIT` setting, default `"0"`, to `apps/api/plane/settings/common.py`, following the `ENABLE_READ_REPLICA` pattern (R-012, FR-010).
- [ ] T004 [P] Add optional, default-off `FEATURE_COEDIT` to the zod schema in `apps/live/src/env.ts` (R-012, FR-010).
- [ ] T005 Expose `FEATURE_COEDIT` to the web app through `InstanceConfigurationSerializer` in `apps/api/plane/license/api/views/instance.py`. If T002 shows the endpoint is not reachable without workspace context, use the user-me endpoint instead (R-012). Depends on T002.

**Checkpoint**: Verify outcomes are recorded and the flag exists on both servers. No story work starts before this.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the ordered change log, and the flag gate. These MUST be complete before any user story. Tasks in this phase edit `apps/api/plane/db/models/page.py` one after another, so they are not marked [P].

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T006 Add `change_seq` as `BigIntegerField(default=0)` to `Page` in `apps/api/plane/db/models/page.py` (data-model.md `Page.change_seq`).
- [ ] T007 Add `trigger` (`CharField(16)`, choices `auto` and `restore`, default `auto`) and `change_seq` (`BigIntegerField(null=True)`) to `PageVersion` in `apps/api/plane/db/models/page.py` (data-model.md `PageVersion.trigger`, `PageVersion.change_seq`).
- [ ] T008 Create the `PageChange` model in `apps/api/plane/db/models/page.py`, inheriting `BaseModel`: `workspace` FK (data-model.md `PageChange.workspace`); `page` FK with `related_name="page_changes"` (`PageChange.page`); `seq` `BigIntegerField` (`PageChange.seq`); `author` FK to `AUTH_USER_MODEL` with `SET_NULL`, nullable (`PageChange.author`); `update_binary` `BinaryField` (`PageChange.update_binary`); `update_hash` `CharField(64)` (`PageChange.update_hash`); `kind` `CharField(16)`, choices `edit` and `restore`, default `edit` (`PageChange.kind`). Add the `created_at` index used for the 30-day cleanup (`PageChange.created_at`). Add `UniqueConstraint` `page_change_unique_page_seq` on `(page, seq)` and `page_change_unique_page_hash` on `(page, update_hash)`.
- [ ] T009 Create the `ExportTemplate` model in `apps/api/plane/db/models/page.py`, inheriting `BaseModel`: `workspace` FK with `related_name="export_templates"`, CASCADE (data-model.md `ExportTemplate.workspace`); `name` `CharField(120)` (`ExportTemplate.name`); `definition` `JSONField` (`ExportTemplate.definition`); `schema_version` `PositiveSmallIntegerField(default=1)` (`ExportTemplate.schema_version`); `is_active` `BooleanField(default=False)` (`ExportTemplate.is_active`) with the partial `UniqueConstraint` `export_template_one_active_per_workspace` on `workspace` where `is_active=True` and `deleted_at` is null; `uploaded_by` FK with `SET_NULL`, nullable (`ExportTemplate.uploaded_by`).
- [ ] T010 Generate the migration: run `uv run python manage.py makemigrations <app> -n coedit_foundation` in `apps/api` (`<app>` is the label of `plane/db`; confirm with `showmigrations`). Commit the new file under `apps/api/plane/db/migrations/` together with the rewritten `apps/api/migrations_lockfile.txt`. Do not edit the lockfile by hand (AGENTS.md).
- [ ] T011 Create the feature-flag helpers: `apps/live/src/lib/coedit/flag.ts` (reads `FEATURE_COEDIT` from `apps/live/src/env.ts`) and `apps/api/plane/utils/coedit.py` (`is_coedit_enabled()` reading the setting from T003).
- [ ] T012 [P] Add Redis key helpers in `apps/live/src/lib/coedit/keys.ts` for `coedit:presence:{pageId}`, `coedit:activity:{pageId}`, `coedit:dirty:{pageId}`, and `coedit:snapshot-lock:{pageId}` (data-model.md "Ephemeral entities" and "Dirty marker").
- [ ] T013 [P] Write the failing unit test `apps/live/tests/lib/coedit/flag.test.ts` and `apps/api/plane/tests/unit/utils/test_coedit_flag.py`. With the flag off, the new code paths are not registered and the existing behavior is unchanged (FR-010).
- [ ] T014 Make `apps/live/src/lib/coedit/flag.ts` and `apps/api/plane/utils/coedit.py` pass T013. Gate new extension and route registration behind them so the flag-off path is unchanged.
- [ ] T015 Write the failing unit test `apps/api/plane/tests/unit/bg_tasks/test_page_change_task.py`. Cover: `seq` is assigned under a row lock on `Page` and increments `Page.change_seq` by one (data-model.md `PageChange.seq`); a duplicate `update_hash` for the same page returns the existing row and creates no new one (FR-022, data-model.md `PageChange.update_hash`); the author is set to null when the user is deleted (data-model.md `PageChange.author`).
- [ ] T016 Implement `apps/api/plane/bgtasks/page_change_task.py` (new): in one transaction, lock the `Page` row with `select_for_update`, set `seq = Page.change_seq + 1`, store `PageChange`, and return the existing row on a duplicate hash. Make T015 pass. The writer is called synchronously from the ingest view in T017. Clients never supply `seq` (data-model.md `PageChange.seq`).
- [ ] T017 Add the change-ingest route `POST workspaces/<slug>/projects/<project_id>/pages/<page_id>/changes/` in `apps/api/plane/app/views/page/changes.py` (new), registered in `apps/api/plane/app/urls/page.py`. Accept `update_binary` (base64), `update_hash`, `author_id`, and `kind`. Restrict it to live-server service credentials, using the same internal-auth mechanism the live server already uses for `PageLiveAccessEndpoint`. Call the writer from T016.
- [ ] T018 [P] Add the live-server client `apps/live/src/services/page/page-change.service.ts` (new), modelled on `apps/live/src/services/user.service.ts`, that calls the ingest route in T017.

**Checkpoint**: Schema, migration, change writer, ingest route, and flag gate are in place. User stories can now start.

---

## Phase 3: User Story 1 — Edit a Page Together in Real Time (Priority: P1) 🎯 MVP

**Goal**: Several users with edit access edit the same page at once and converge. Read-only users see changes live and cannot change the page. Access is re-checked, so a revoked edit stops within 60 s (FR-001..FR-007).

**Independent Test**: Open the same page in two edit sessions and one read-only session. Type in one edit session and confirm the others update without reload. Attempt an edit from the read-only session and confirm it is refused and not saved.

### Tests for User Story 1 ⚠️ (write first; they must fail before the implementation)

- [ ] T019 [P] [US1] Contract test `apps/api/plane/tests/contract/app/test_page_live_access.py`: `?action=view` and `?action=edit` return the right answers for edit, read-only, and guest users; no access returns 404 with no content (FR-005, contracts/live-collaboration.md "Connection").
- [ ] T020 [P] [US1] Vitest `apps/live/tests/lib/coedit/revalidation.test.ts`: edit loss sets `readOnly` within one 30 s interval; read loss closes with code 4004; two consecutive failed checks revoke edit (fail closed); read is kept until 60 s of failures (FR-003, FR-004, research R-002).
- [ ] T021 [P] [US1] Vitest `apps/live/tests/lib/coedit/capacity.test.ts`: the 26th edit session on a page opens read-only with `coedit.write-refused` reason `edit_capacity`; read-only sessions do not count toward the limit of 25 (contracts/live-collaboration.md "Edit capacity").
- [ ] T022 [P] [US1] Vitest integration `apps/live/tests/integration/coedit-readonly.test.ts`: a write from a read-only connection is not applied and not persisted by `storeDocument`; a read-only user receives live changes; a refused connection returns no page content (FR-002, FR-005, research R-001).
- [ ] T023 [P] [US1] Vitest integration `apps/live/tests/integration/coedit-convergence.test.ts`: two edit sessions change different paragraphs at the same time, and then the same sentence; all sessions end with identical content, and no non-conflicting change is lost (FR-006, SC-002 sample).
- [ ] T024 [P] [US1] Vitest `apps/live/tests/extensions/database-change-log.test.ts`: each accepted batch is posted to the ingest route with the session's `userId` as author (FR-007, data-model.md `PageChange.author`). A malformed update that fails `Y.decodeUpdate` is rejected, logged, and not posted (data-model.md `PageChange.update_binary`).

### Implementation for User Story 1

- [ ] T025 [US1] Update `apps/api/plane/app/views/page/live.py`: keep the existing view and edit answers. Read from the primary database, without caching, so a revocation is not missed on a lagging replica (research R-002). Make T019 pass.
- [ ] T026 [US1] Create `apps/live/src/lib/coedit/revalidation.ts`: every 30 s per connection, call `getPageAccess` (`apps/live/src/services/user.service.ts`) with `action=view` and `action=edit`. Apply the rules in contracts/live-collaboration.md "Access revalidation" and research R-002. Make T020 pass.
- [ ] T027 [US1] Track per-connection live session state in `apps/live/src/lib/auth.ts`: `connectionId`, `userId`, `pageId`, `workspaceSlug`, `cookie`, `accessLevel` (`edit | read | guest`), `lastCheckedAt`, `consecutiveFailures` (data-model.md "Live session").
- [ ] T028 [US1] Wire revalidation into `apps/live/src/hocuspocus.ts`: start on connect, stop on disconnect. On edit loss set `connection.readOnly = true`. On read loss close with code 4004 `ACCESS_REVOKED`. Use the mechanism confirmed by T001.
- [ ] T029 [US1] Create `apps/live/src/lib/coedit/capacity.ts`: count edit sessions per page against the limit of 25. Over the limit, open the session read-only and send `coedit.write-refused` with reason `edit_capacity`. Make T021 pass. Read-only embed connections are excluded (see T073).
- [ ] T030 [US1] Create `apps/live/src/lib/coedit/write-refusal.ts`: send `coedit.write-refused` with `reason` of `read_only`, `access_revoked`, or `edit_capacity`, using `connection.sendStateless` (contracts/live-collaboration.md "Stateless messages").
- [ ] T031 [US1] Update `apps/live/src/extensions/database.ts`: after an accepted update, validate it with `Y.decodeUpdate` (reject and log if malformed), then post the batch with the session author through `page-change.service.ts` (T018). Set `update_hash` as the SHA-256 of the update (data-model.md `PageChange.update_hash`). Refused writes must never reach `storeDocument` (research R-001). Make T024 pass.
- [ ] T032 [US1] Update `packages/editor/src/hooks/use-yjs-setup.ts`: handle `coedit.write-refused`, show the refusal, leave local content unchanged, and make the editor read-only for read-only sessions.
- [ ] T033 [US1] Add English strings for the read-only, access-revoked, and edit-capacity messages to `packages/i18n/src/locales/en/` (use the existing editor namespace, found with `rg`). Use the `translate` skill for the other locales, then run `pnpm --filter=@plane/i18n sync:check`.
- [ ] T034 [US1] Show the read-only state and the refusal toast in the page editor in `apps/web/` (locate with `rg -l "use-collaborative-editor" apps/web`).

**Checkpoint**: User Story 1 works on its own with the flag on. Edit and read-only sessions converge, refusals are not saved, and revocation is enforced within 60 s.

---

## Phase 4: User Story 2 — See Who Else Is on the Page (Priority: P2)

**Goal**: Participants see each other's name, avatar, cursor, selection, and section. Guests see only a viewer count. New joiners see recent activity from the last 30 minutes (FR-011..FR-016).

**Independent Test**: With three sessions open, confirm each shows the other two with names, avatars, and cursors. Close one and confirm its presence disappears within 30 s. Open a fourth and confirm it shows the current participants and activity. A guest sees a count only.

### Tests for User Story 2 ⚠️

- [ ] T035 [P] [US2] Vitest `apps/live/tests/lib/coedit/awareness-allowlist.test.ts`: forbidden keys (`email`, `phone`, `contact*`, and any key not on the allow-list) are dropped and logged. A sender that sends a forbidden key is refused. Guests receive no awareness relay (FR-012, FR-014, contracts/live-collaboration.md "Awareness").
- [ ] T036 [P] [US2] Vitest `apps/live/tests/lib/coedit/presence-expiry.test.ts`: presence is removed on disconnect and at the latest 30 s after the last heartbeat (FR-016, data-model.md "Presence session").
- [ ] T037 [P] [US2] Vitest `apps/live/tests/lib/coedit/activity-store.test.ts`: entries older than 30 minutes are trimmed on write; the set is capped at 200; each entry carries only `actorId`, `displayName`, `type`, `sectionId`, and `at` (FR-015, data-model.md "Activity entry").
- [ ] T038 [P] [US2] Vitest `packages/editor/src/hooks/__tests__/use-presence.test.ts`: the client sets only the allow-listed awareness fields, and `sectionId` follows the current heading (FR-011, FR-012).

### Implementation for User Story 2

- [ ] T039 [US2] Create `apps/live/src/lib/coedit/presence-allowlist.ts`: the allow-list is `userId`, `name`, `avatarUrl`, `color`, `cursor`, `selection`, `sectionId`. Drop any other field and log it. Make T035 pass (research R-003).
- [ ] T040 [US2] Register the awareness hook in `apps/live/src/hocuspocus.ts` (using the mechanism confirmed by T001) to filter updates before relay. Guest connections receive no awareness relay (FR-013, FR-014).
- [ ] T041 [US2] Create `apps/live/src/lib/coedit/presence-store.ts`: a Redis hash at `coedit:presence:{pageId}`, with a 30 s TTL refreshed by heartbeat and removed on close. Never write email or contact fields (data-model.md "Presence session"; FR-012, FR-016). Make T036 pass.
- [ ] T042 [US2] Create `apps/live/src/lib/coedit/viewer-count.ts`: send guest sessions only `coedit.viewer-count` (`{ count }`), never identities (FR-014, contracts/live-collaboration.md "Stateless messages").
- [ ] T043 [US2] Create `apps/live/src/lib/coedit/activity-store.ts`: a Redis sorted set at `coedit:activity:{pageId}`, scored by epoch ms, trimmed to 30 minutes on write, capped at 200 entries. Send `coedit.activity` on join. Make T037 pass (FR-015).
- [ ] T044 [US2] Record activity from `apps/live/src/hocuspocus.ts` (join and leave) and `apps/live/src/extensions/database.ts` (edit batches) through `activity-store.ts`.
- [ ] T045 [P] [US2] Create `packages/editor/src/hooks/use-presence.ts`: set only the allow-listed awareness fields, with `sectionId` from the current heading. Make T038 pass (FR-011, FR-012).
- [ ] T046 [US2] Build the presence UI (participant avatars and names, cursors through the existing `collaboration-cursor`, current section, and recent activity) in the page editor header in `apps/web/` (locate with `rg -l "collaboration-cursor\|CollaborationCursor" apps/web packages/editor`).
- [ ] T047 [US2] Show the guest viewer count in the published page view in `apps/space/` (locate with `rg -l "published" apps/space`).
- [ ] T048 [US2] Add English strings for presence labels and the activity history to `packages/i18n/src/locales/en/`. Use the `translate` skill for the other locales, then run `pnpm --filter=@plane/i18n sync:check`.

**Checkpoint**: Presence, guest suppression, and recent activity work with the flag on. User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 — Edit Offline and Resync Without Losing Work (Priority: P2)

**Goal**: Edits made offline are kept on the device as pending. On reconnect they merge without removing colleagues' changes. Edits from users who lost access are not merged, and the user is told why (FR-017..FR-023).

**Independent Test**: Go offline, edit, and let a colleague edit the same page online. Reconnect and confirm both sets of changes are present, the user's edits are no longer pending, and no colleague edit is removed.

### Tests for User Story 3 ⚠️

- [ ] T049 [P] [US3] Vitest `packages/editor/src/hooks/__tests__/use-pending-changes.test.ts`: a local update is pending until the server acknowledges it, and is removed only on acknowledgment or explicit discard. A refused entry stays with its reason (FR-017, FR-021, data-model.md "Pending change").
- [ ] T050 [P] [US3] Vitest `packages/services/src/__tests__/indexedDB-pending.test.ts`: pending entries store `{updateId, createdAt, ackedAt?}`. A storage-quota error is surfaced as a warning before the edit can be lost (Edge Cases).
- [ ] T051 [P] [US3] Vitest integration `apps/live/tests/integration/coedit-offline-resync.test.ts`: reconnect merges pending edits; colleague edits remain; a re-sent update does not duplicate content (FR-022, `update_hash`); edits from seven days ago are merged when access is still held (FR-019, FR-023).
- [ ] T052 [P] [US3] Vitest `apps/live/tests/lib/coedit/resync-access.test.ts`: when a user has lost edit access, none of their pending edits are merged, the reason is returned, and the edits stay on the device (FR-020).

### Implementation for User Story 3

- [ ] T053 [US3] Extend `packages/services/src/indexedDB.service.ts` with a pending-change store per document: `{updateId, createdAt, ackedAt?}` entries (data-model.md "Pending change"), plus acknowledge, discard, and quota-error surfacing. Make T050 pass (FR-021).
- [ ] T054 [US3] Update `packages/editor/src/hooks/use-yjs-setup.ts`: mark each local update pending until the provider reports it synced (research R-005, using the outcome of T001). Show the pending indicator, and warn on storage-full before the edit is lost.
- [ ] T055 [US3] Create `packages/editor/src/hooks/use-pending-changes.ts`: expose status (`pending`, `acked`, or `refused` with a reason), plus discard and copy-out actions for refused edits. Make T049 pass.
- [ ] T056 [US3] Create `apps/live/src/lib/coedit/resync-access.ts`: before accepting pending updates on reconnect, re-check edit access with the revalidation check from T026. If edit access is gone, refuse the merge with `coedit.write-refused` reason `access_revoked` and apply none of the updates (FR-020). Make T052 pass.
- [ ] T057 [US3] Make `apps/live/src/extensions/database.ts` idempotent: skip any update whose `update_hash` is already stored for the page (FR-022, data-model.md `PageChange.update_hash`). Make T051 pass.
- [ ] T058 [US3] Show the pending indicator, the refusal reason, the copy-out action, and the discard action in the page editor in `apps/web/`.
- [ ] T059 [US3] Add English strings for pending, refused, storage-full, copy-out, and discard to `packages/i18n/src/locales/en/`. Use the `translate` skill for the other locales, then run `pnpm --filter=@plane/i18n sync:check`.

**Checkpoint**: Offline edits persist, resync merges without losing colleagues' changes, and revoked users' edits are kept on the device.

---

## Phase 6: User Story 4 — Restore an Earlier Version After a Bad Edit (Priority: P2)

**Goal**: Users with read access can list and open versions. Users with edit access can restore one. A restore is applied to all sessions within 2 s, merges with live typing, is all-or-nothing, and is recorded as a new version (FR-031..FR-037).

**Independent Test**: Make several edits, wait for versions to be recorded, restore an earlier one, and confirm the page matches it. Restore the version from just before the restore to confirm undo works.

### Tests for User Story 4 ⚠️

- [ ] T060 [P] [US4] Pytest unit `apps/api/plane/tests/unit/bg_tasks/test_page_version_cadence.py`: a version is created 30 s after the last change; a version is created at most every five minutes while changes continue; no duplicate version under the lock; at most 288 auto versions per page per day; `trigger=auto` and `change_seq` are set (FR-031, data-model.md `PageVersion.trigger`, `PageVersion.change_seq`, research R-007).
- [ ] T061 [P] [US4] Pytest contract `apps/api/plane/tests/contract/app/test_page_version_restore.py`: read users can list and open versions; the list has `owned_by` with only `id` and `display_name` (no email); a read-only user's restore returns 403 (FR-033); a restore creates a pre-restore auto version and a restore version (FR-035); a live-server failure returns 409 or 503 and records no restore version (FR-037).
- [ ] T062 [P] [US4] Pytest unit `apps/api/plane/tests/unit/bg_tasks/test_cleanup_page_versions.py`: versions are kept for 365 days; the newest version per page is always kept; the 20-version cap is removed (FR-036).
- [ ] T063 [P] [US4] Vitest `apps/live/tests/lib/restore.test.ts`: two simulated clients, one restoring while the other types. The restore merges with the typing, and no session is left with stale content. If the transaction fails, nothing is stored and no restored status is sent (FR-034, FR-037, research R-008).

### Implementation for User Story 4

- [ ] T064 [US4] Rewrite the cadence in `apps/api/plane/bgtasks/page_version_task.py`: a Redis dirty marker at `coedit:dirty:{pageId}`, a Celery task scheduled with `countdown=30`, a five-minute maximum gap, a lock at `coedit:snapshot-lock:{pageId}`, and a daily cap of 288 auto versions per page. Set `trigger` and `change_seq` (data-model.md `PageVersion.trigger`, `PageVersion.change_seq`). Remove the 600 s same-owner coalescing (research R-007). Make T060 pass.
- [ ] T065 [US4] In the ingest view `apps/api/plane/app/views/page/changes.py`, set the dirty marker and schedule the snapshot task from T064 after each stored change.
- [ ] T066 [US4] Update `apps/api/plane/app/views/page/version.py`: the list returns `last_saved_at`, `owned_by` (`id` and `display_name` only), `trigger`, and `change_seq`, newest first. Retrieve returns `description_html` and `description_json` read-only (contracts/page-versions.md).
- [ ] T067 [US4] Add the restore action to `apps/api/plane/app/views/page/version.py`: check edit access (403 otherwise); take a forced pre-restore snapshot with `trigger=auto`; call the live restore with a 10 s timeout; on success record `PageVersion` with `trigger=restore` and return the response; map failures to 409 `restore_partial_refused` or 503 `live_unavailable` (contracts/page-versions.md). Make T061 pass.
- [ ] T068 [US4] Add the route `versions/<pk>/restore/` in `apps/api/plane/app/urls/page.py`.
- [ ] T069 [US4] Add the version and restore serializers in `apps/api/plane/app/serializers/page.py`. `owned_by` must not expose email.
- [ ] T070 [US4] Update `apps/api/plane/bgtasks/cleanup_task.py`: remove the 20-version cap, keep versions for 365 days, and always keep the newest version per page (FR-036, contracts/page-versions.md "Retention"). Make T062 pass.
- [ ] T071 [US4] Create `apps/live/src/lib/restore.ts`: load the document, apply the target version's Yjs state inside one `doc.transact`, replacing the `Y.XmlFragment` content rather than running a text diff (research R-008). Persist with `storeDocument`, write a `PageChange` with `kind=restore` and `author` set to the requester (data-model.md `PageChange.kind`, `PageChange.author`), and send `coedit.restore` with `applied`. On any failure, store nothing and send `failed`. Make T063 pass.
- [ ] T072 [US4] Create `apps/live/src/controllers/restore.ts` (new): an internal POST endpoint that the API calls with service credentials and that invokes `restore.ts`. It returns the acknowledgment the API waits for (contracts/page-versions.md step 3).
- [ ] T073 [US4] Add the page version client (list, get, restore) to `packages/services/src/` (locate the existing page service with `rg -l "pages" packages/services/src`).
- [ ] T074 [US4] Build the version history panel in `apps/web/` (locate with `rg -il "version" apps/web/core`): list with time and last author, read-only open for all readers, and a restore action shown only to edit users.
- [ ] T075 [US4] Add English strings for version history and restore to `packages/i18n/src/locales/en/`. Use the `translate` skill for the other locales, then run `pnpm --filter=@plane/i18n sync:check`.

**Checkpoint**: Versions are recorded on the required cadence, restores are merged and all-or-nothing, and they are recorded as new versions.

---

## Phase 7: User Story 5 — Embed Live Content From Another Page or Issue (Priority: P3)

**Goal**: An editor can insert an embed of a page or issue they can read. The embed shows current content, updates within 5 s, and is shown only to users who can read the target. Nesting is limited to three levels, with placeholders for cycles and depth overflow (FR-024..FR-030).

**Independent Test**: Embed one page in another and change the referenced page. Confirm the embed updates. View the host page as a user without access to the referenced page and confirm no content is shown.

### Tests for User Story 5 ⚠️

- [ ] T076 [P] [US5] Pytest contract `apps/api/plane/tests/contract/app/test_page_embeds_resolve.py`: a viewer without access gets `no_access` and no content; a deleted target gets `unavailable`; depth 4 gets `depth_limit`; A→B→A gets `cycle`; a guest gets `not_published` for an unpublished target; a guest gets `no_access` for an issue; more than 50 targets returns 400 `too_many_targets` (FR-026..FR-030, contracts/embeds.md).
- [ ] T077 [P] [US5] Vitest `packages/editor/src/extensions/page-embed/__tests__/page-embed.test.tsx`: renders each status; content is read-only inside the host page (FR-029).
- [ ] T078 [P] [US5] Vitest `packages/editor/src/hooks/__tests__/use-embed-resolution.test.ts`: batch resolve; issue polling every 3 s; page embeds use a read-only live connection; re-resolve to `no_access` on close code 4004 (FR-025, contracts/embeds.md "Live updates").
- [ ] T079 [P] [US5] Vitest `apps/live/tests/lib/coedit/read-only-capacity.test.ts`: read-only embed connections do not count toward the limit of 25 editors (research R-009).

### Implementation for User Story 5

- [ ] T080 [US5] Create `apps/api/plane/app/views/page/embeds.py` with the `resolve` action: resolve each target against the viewer's own access, with a limit of 50 targets. Apply nesting up to three levels, cycle detection along the ancestor chain, and the guest rules (contracts/embeds.md). Make T076 pass.
- [ ] T081 [US5] Add the route `embeds/resolve/` in `apps/api/plane/app/urls/page.py`, and the request and response serializers in `apps/api/plane/app/serializers/page.py`.
- [ ] T082 [US5] Create the `page-embed` node in `packages/editor/src/extensions/page-embed/`, modelled on `packages/editor/src/extensions/work-item-embed/`. Attributes are `targetType` (`page` or `issue`) and `targetId` (data-model.md "Embed Block"). Register it in `packages/editor/src/extensions/index.ts` and add the `TExtensions` entry in `packages/editor/src/constants/extension.ts`. Make T077 pass.
- [ ] T083 [US5] Refuse the insert command in the page-embed node unless the inserting user can read the target now (FR-024). Use the resolve endpoint.
- [ ] T084 [US5] Create `packages/editor/src/hooks/use-embed-resolution.ts`: batch resolve, poll issue embeds every 3 s, open a read-only live connection for page embeds, and re-resolve on close code 4004. Make T078 pass.
- [ ] T085 [US5] Update `apps/live/src/lib/coedit/capacity.ts` so read-only embed connections are excluded from the edit count. Make T079 pass.
- [ ] T086 [US5] Render the guest placeholders (`not_published`, `no_access`, `unavailable`, `depth_limit`, `cycle`) in the published page view in `apps/space/` (locate with `rg -l "published" apps/space`).
- [ ] T087 [US5] Add English strings for the embed placeholders to `packages/i18n/src/locales/en/`. Use the `translate` skill for the other locales, then run `pnpm --filter=@plane/i18n sync:check`.

**Checkpoint**: Embeds resolve per viewer, update within 5 s, and never leak content.

---

## Phase 8: User Story 6 — Export a Page to PDF With Embeds and Images (Priority: P3)

**Goal**: A reader can export a page to PDF with text, images, and visible embeds. Image fetching is SSRF-safe with time and size limits. Administrators can upload a declarative template that is validated at upload (FR-038..FR-046).

**Independent Test**: Export a page with text, several images, and an embed. Then apply a template and confirm the header, footer, cover, and computed fields appear.

### Tests for User Story 6 ⚠️

- [ ] T088 [P] [US6] Vitest `apps/live/tests/lib/pdf/safe-fetch.test.ts`: private, loopback, link-local, and metadata addresses are refused for IPv4 and IPv6; a redirect to a private address is refused; the connected IP is re-checked, which covers DNS rebinding (FR-040, research R-010).
- [ ] T089 [P] [US6] Vitest `apps/live/tests/lib/pdf/limits.test.ts`: an image over 10 s or 20 MB becomes a placeholder; an export over 60 s or 200 pages fails with no partial file (FR-039, FR-041).
- [ ] T090 [P] [US6] Vitest `apps/live/tests/lib/pdf/template-render.test.ts`: header, footer, cover, styles, and the three computed fields appear (FR-042, contracts/pdf-export-templates.md).
- [ ] T091 [P] [US6] Vitest `apps/live/tests/lib/pdf/guest-export.test.ts`: a guest can export only published pages and sees only content they may see (FR-046).
- [ ] T092 [P] [US6] Pytest unit `apps/api/plane/tests/unit/utils/test_export_template_validation.py`: each rejection case in contracts/pdf-export-templates.md produces a path and a message. The cases are an unknown key, an external URL, an unknown computed field, a font outside the allow-list, a non-hex colour, and a definition over 64 KB. Covers `ExportTemplate.definition` and `ExportTemplate.schema_version` (FR-043, FR-044).
- [ ] T093 [P] [US6] Pytest contract `apps/api/plane/tests/contract/app/test_export_template_upload.py`: an admin gets 201 and the new template becomes the only active one; a non-admin gets 403; an invalid template gets 400 with `errors` and stores nothing (FR-044, data-model.md `ExportTemplate.is_active`).

### Implementation for User Story 6

- [ ] T094 [US6] Create `apps/live/src/lib/pdf/safe-fetch.ts`: accept only `http` and `https`; resolve the host and check the connected address, not just the hostname, against private, loopback, link-local, and metadata ranges for IPv4 and IPv6, using a custom `lookup`; follow redirects manually and re-check each hop; apply 10 s and 20 MB per image. Make T088 pass (FR-040, FR-041).
- [ ] T095 [US6] Replace the plain `fetch(url)` in `apps/live/src/services/pdf-export/pdf-export.service.ts` (around line 186) with `safe-fetch.ts`. A failed or refused image becomes a placeholder box at its position (FR-039).
- [ ] T096 [US6] Enforce the export limits in `apps/live/src/services/pdf-export/`: 60 s total and 200 pages. Exceeding either fails the whole export with `export_timeout` or `export_too_large`, delivers no partial file, and streams the PDF without storing it (FR-041, FR-045). Make T089 pass.
- [ ] T097 [US6] Create `apps/live/src/lib/pdf/template-render.ts`: render the header, footer, cover, and styles from the declarative definition. Fill only `page.title`, `export.date`, and `page.author`. Provide the layout fields `page.number` and `page.count` for footers (contracts/pdf-export-templates.md). Make T090 pass.
- [ ] T098 [US6] Update `apps/live/src/services/pdf-export/` to accept `templateId`, fetch the active template from the API, resolve embeds with the viewer's access (contracts/embeds.md), and apply the guest published-only rule. Make T091 pass (FR-042, FR-046).
- [ ] T099 [US6] Create `apps/api/plane/utils/export_template_validation.py`: the validator from contracts/pdf-export-templates.md. It allows only the listed top-level keys, only the three computed fields, no URLs, file references, code, or template expressions, a font allow-list, hex colours, and a 64 KB size limit (data-model.md `ExportTemplate.definition`, `ExportTemplate.schema_version`). Make T092 pass.
- [ ] T100 [US6] Create `apps/api/plane/app/views/page/export_template.py`: upload (POST, workspace admin only) and get-active (GET). On create, deactivate the previous active template in the same transaction, so the partial unique constraint holds (data-model.md `ExportTemplate.is_active`, `ExportTemplate.workspace`, `ExportTemplate.uploaded_by`). Return 201, or 400 with `errors` listing each `path` and `message`. Make T093 pass.
- [ ] T101 [US6] Add the export template serializer in `apps/api/plane/app/serializers/page.py`. `name` is `CharField(120)` (data-model.md `ExportTemplate.name`). Register the routes `export-templates/` in `apps/api/plane/app/urls/page.py`.
- [ ] T102 [US6] Build the template upload screen in `apps/admin/` (locate with `rg -l "workspace" apps/admin`).
- [ ] T103 [US6] Add English strings for the export UI and template screen to `packages/i18n/src/locales/en/`. Use the `translate` skill for the other locales, then run `pnpm --filter=@plane/i18n sync:check`.

**Checkpoint**: Exports are SSRF-safe and limited. Templates are declarative and validated at upload.

---

## Phase 9: User Story 7 — Catch Up Without a Live Connection (Priority: P3)

**Goal**: A client with page access that cannot hold a live session can ask for every change after a version it knows, in order. If that version is too old, it gets the full state with its version identifier (FR-047..FR-049).

**Independent Test**: Record a known sequence number, make changes from another session, then request changes since that number. Confirm the returned changes bring the page to its current content.

### Tests for User Story 7 ⚠️

- [ ] T104 [P] [US7] Pytest contract `apps/api/plane/tests/contract/app/test_page_changes_catchup.py`: ordered replay (US7 scenario 1); full state with `version_id` when `since` is too old (scenario 2); 404 with no content without access (scenario 3); `since_ahead_of_head` returns 400; `invalid_since` returns 400; `limit` is capped at 500 (contracts/page-changes.md).

### Implementation for User Story 7

- [ ] T105 [US7] Add the GET catch-up action to `apps/api/plane/app/views/page/changes.py`: incremental mode in `seq` order with `has_more` and `next_since`; full mode when `since` is older than the earliest retained `seq`; `author` with `id` and `display_name` only; base64 updates (contracts/page-changes.md). Make T104 pass (FR-047..FR-049).
- [ ] T106 [US7] Add the change serializers in `apps/api/plane/app/serializers/page.py` and register the route `changes/` in `apps/api/plane/app/urls/page.py` (the POST route from T017 stays on the same path).
- [ ] T107 [US7] Update `apps/api/plane/bgtasks/cleanup_task.py` to delete `PageChange` rows older than 30 days by `created_at` (research R-006, data-model.md `PageChange.created_at`). Make sure the earliest retained `seq` used by T105 comes from this table.

**Checkpoint**: Catch-up returns ordered changes, or full state when needed, and enforces the same access rules as live sessions.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Operational metrics, flag-off regression, validation, and release checks.

- [ ] T108 [P] Implement the operational metrics in FR-050 (conflict rate, offline resync success rate, access-check time, export failures per reporting period) in `apps/live/src/lib/coedit/metrics.ts` (new) and `apps/api/plane/utils/coedit_metrics.py` (new).
- [ ] T109 [P] Run the existing `apps/live` Vitest suite and the `apps/api` pytest suite with `FEATURE_COEDIT` off, and confirm they pass with no change in behaviour (FR-010, AGENTS.md "Testing").
- [ ] T110 Run the scenarios in `specs/001-live-coedit-offline/quickstart.md` against the dev stack and record results in that file.
- [ ] T111 Measure version storage against the risk in research R-007 (about 288 auto versions per page per day). Record the figure in research.md under R-007.
- [ ] T112 Add the `COPYRIGHT.txt` header to every new `.py`, `.ts`, and `.tsx` file, as checked by `COPYRIGHT_CHECK.md`.
- [ ] T113 Confirm `apps/api/migrations_lockfile.txt` matches the migration graph (`migration-check.yml`), and that `uv lock` leaves `apps/api/uv.lock` unchanged. No dependencies are added (plan.md).
- [ ] T114 Run `pnpm check`, `pnpm --filter=@plane/i18n sync:check --ci`, `uv run ruff check .` in `apps/api`, and the Docker suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 must finish before any task that relies on a Verify outcome (T028, T040, T054, T071).
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phases 3–9)**: Each depends on Foundational.
  - US1 (P1) is the MVP. US2, US3, and US4 depend on US1's live server changes and on the change log (US2 uses the same connections; US3 merges through the US1 access path and ingest; US4 restores into the open document).
  - US5 depends on US1 (read-only connections and capacity) and US2 (none directly).
  - US6 depends on US5 (embeds appear in exports) and the Foundational template model.
  - US7 depends only on the Foundational `PageChange` log.
- **Polish (Phase 10)**: Depends on the stories being built.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency.
- **US2 (P2)**: After US1 (uses its connections and capacity code). Independent of US3 and US4.
- **US3 (P2)**: After US1 (uses the revalidation check and idempotent ingest).
- **US4 (P2)**: After US1 (restore is applied to open documents). Independent of US2 and US3.
- **US5 (P3)**: After US1 (read-only connections). Independent of US2 to US4.
- **US6 (P3)**: After US5 (embeds in exports). The image-fetch work in T094–T096 is independent of US5.
- **US7 (P3)**: After Foundational only.

### Within Each User Story

- Tests come first and must fail before implementation.
- Models before services, services before endpoints, endpoints before UI.
- The story is complete before the next priority starts.

### Parallel Opportunities

- Setup: T002, T003, and T004 can run in parallel.
- Foundational: T012 and T013 can run in parallel with each other; T018 can run in parallel with T016 and T017.
- Each story's test tasks marked [P] can run in parallel.
- US7 can run in parallel with US2 to US6 once Foundational is done.
- US6's image-fetch tasks (T088, T094–T096) can start before US5 finishes.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together (they fail until implemented):
Task: "Contract test apps/api/plane/tests/contract/app/test_page_live_access.py"
Task: "Vitest apps/live/tests/lib/coedit/revalidation.test.ts"
Task: "Vitest apps/live/tests/lib/coedit/capacity.test.ts"
Task: "Vitest integration apps/live/tests/integration/coedit-readonly.test.ts"
Task: "Vitest integration apps/live/tests/integration/coedit-convergence.test.ts"
Task: "Vitest apps/live/tests/extensions/database-change-log.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (including the Verify outcomes).
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: Run the US1 independent test with `FEATURE_COEDIT=1`. Confirm convergence, refusal of read-only writes, and revocation within 60 s.

### Incremental Delivery

1. Setup + Foundational: foundation ready, flag off by default.
2. Add US1: test independently. This is the MVP.
3. Add US2 (presence), US3 (offline), and US4 (versions) in priority order. Each is tested on its own.
4. Add US5 (embeds), US6 (export), and US7 (catch-up).
5. Polish: metrics, flag-off regression, quickstart, and release checks.

### Parallel Team Strategy

1. Team completes Setup and Foundational together.
2. After US1: developer A takes US2, developer B takes US3, and developer C takes US4.
3. US5, US6, and US7 follow, with US7 on the API side only.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- [Story] labels map tasks to user stories for traceability.
- Every story must be independently completable and testable.
- Commit after each task or logical group. New `.py`, `.ts`, and `.tsx` files need the `COPYRIGHT.txt` header.
- Run `makemigrations` for schema changes. Do not hand-edit `apps/api/migrations_lockfile.txt`.
- Open PRs against `preview`.

### Decisions taken while generating tasks (no clarification was possible)

1. **Tests included.** The spec does not request TDD, but AGENTS.md requires unit tests for every feature and the contracts name the test files, so each story has test tasks before its implementation.
2. **Change ingest is a POST on the `changes/` route** (T017), restricted to live-server credentials. The contracts define only the GET on that route. The live server must write `PageChange` rows, and the design does not name a route for this.
3. **Writes are synchronous.** The change writer runs inside the ingest request (T016). The plan allowed a Celery wrapper, but a synchronous write keeps `seq` ordering and the duplicate check simple.
4. **Verify items come first** (T001–T002). The research marks several Hocuspocus and client behaviours as unconfirmed. Tasks that depend on them name T001 as a prerequisite. If a Verify item fails, the fallback in research.md applies.
5. **Locate-by-search paths.** Some UI and client locations are not fixed by the design. Those tasks give a search command instead of a guessed path.
6. **Mobile client** is outside this repository (R-011). Only the server catch-up endpoint (US7) is in scope.
