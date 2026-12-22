---

description: "Task list for the Data Rooms feature (apps/datarooms)"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (deal-team-api.md, visitor-api.md, webhook-events.md, admin-settings.md), quickstart.md

**Tests**: INCLUDED. The repository rules (AGENTS.md → "Tests") require behaviour tests for every logic change, and plan.md → "Security-critical requirements → enforcement point → mandatory tests" lists regression tests that must fail without each rule. Test tasks are written first in each story phase and must fail before the implementation task they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Phases map onto the 7-PR split in research.md R18 (Phase 1–3 ≈ PR 1, Phase 4 ≈ PR 2, Phase 5 ≈ PR 3, Phase 6 ≈ PR 4, Phase 7 ≈ PR 5, Phase 8 ≈ PR 6, Phase 9 ≈ PR 7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Field citations such as `data-model.md dr_rooms.name` refer to the table section and column in [data-model.md](./data-model.md); that file is the canonical source for types, lengths, nullability, enum values and validation rules.

## Path Conventions

- App: `apps/datarooms/` (PHP namespace `OCA\DataRooms`, backend in `lib/`, frontend in `src/`, PHPUnit in `tests/`)
- Vitest specs: `*.spec.ts` next to the source file under `apps/datarooms/src/`
- Behat: `build/integration/datarooms_features/` with context `build/integration/features/bootstrap/DataRoomsContext.php`
- Every new file carries the SPDX header (`SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors`, `SPDX-License-Identifier: AGPL-3.0-or-later`)
- Run `build/autoloaderchecker.sh` after adding PHP files (AGENTS.md)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Bundled app skeleton and registration points outside the app (research.md R1 wiring checklist)

- [X] T001 Create `apps/datarooms/appinfo/info.xml` (id `datarooms`, namespace `DataRooms`, name/summary/description, licence AGPL-3.0-or-later, `<nextcloud min-version="36" max-version="36"/>`, category `files`, empty `<background-jobs>`, `<settings>`, `<activity>` sections to be filled by later tasks) following `apps/files_reminders/appinfo/info.xml`
- [X] T002 [P] Add `!/apps/datarooms` to the app exceptions in `.gitignore`
- [X] T003 [P] Add `datarooms` to `shippedApps` (not `defaultEnabled`) in `core/shipped.json` (contracts/admin-settings.md → App enablement, FR-048)
- [X] T004 [P] Add the `datarooms` entry group `{ 'files-init', main, visitor, 'settings-admin' }` pointing at `apps/datarooms/src/*.ts` in `vite.config.ts` (research.md R13)
- [X] T005 [P] Add app icons `apps/datarooms/img/app.svg` and `apps/datarooms/img/app-dark.svg` (with `.license` files as for other bundled apps)
- [X] T006 Create the app autoloader `apps/datarooms/composer/composer.json` (PSR-4 `OCA\\DataRooms\\` → `../lib/`, classmap-authoritative) and generate `apps/datarooms/composer/autoload.php` + `apps/datarooms/composer/composer/*` like `apps/files_reminders/composer/`
- [X] T007 [P] Create `apps/datarooms/lib/AppInfo/Application.php` (`App implements IBootstrap`, `APP_ID = 'datarooms'`, empty `register()`/`boot()` to be extended by later tasks)
- [X] T008 [P] Create PHPUnit bootstrap `apps/datarooms/tests/bootstrap.php` and `apps/datarooms/tests/phpunit.xml` mirroring an existing bundled app, and add fixtures `apps/datarooms/tests/fixtures/sample.pdf` (3 pages), `sample.docx`, `sample.png` (with `.license` files)
- [X] T009 [P] Create the Behat suite skeleton: directory `build/integration/datarooms_features/`, context `build/integration/features/bootstrap/DataRoomsContext.php` (OCS helpers for deal-team routes, visitor cookie jar, mail-catcher reader), register `->withSuite($ocsSuite('datarooms', 'datarooms_features', 'DataRoomsContext'))` in `build/integration/behat.php`, and add `datarooms_features` to the suite matrix in `.github/workflows/integration-sqlite.yml`
- [X] T010 [P] Create page templates (mount points only) `apps/datarooms/templates/main.php`, `apps/datarooms/templates/visitor.php`, `apps/datarooms/templates/settings-admin.php`
- [X] T011 Run `build/autoloaderchecker.sh` and `php occ app:enable datarooms` on the dev instance to confirm the empty app installs and enables (depends on T001, T006, T007)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities shared by all stories, permission model, backing-user resolution, settings, audit, event recording, index numbering

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and entities

- [X] T012 Create migration `apps/datarooms/lib/Migration/Version1000Date2026121200000.php` (`SimpleMigrationStep`) creating all 10 tables with exactly the columns, types, lengths, nullability, primary keys, indexes and unique indexes defined in data-model.md for `dr_rooms`, `dr_members`, `dr_ndas`, `dr_groups`, `dr_grants`, `dr_participants`, `dr_codes`, `dr_sessions`, `dr_positions`, `dr_events` (including unique `data-model.md dr_rooms.token`, unique `dr_rooms.file_id`, unique (`dr_members.room_id`, `dr_members.user_id`), unique (`dr_ndas.room_id`, `dr_ndas.version`), unique (`dr_groups.room_id`, `dr_groups.name`), unique (`dr_grants.group_id`, `dr_grants.file_id`), unique (`dr_participants.room_id`, `dr_participants.email`), unique `dr_codes.participant_id`, unique `dr_sessions.token_hash`, unique (`dr_positions.room_id`, `dr_positions.file_id`), index (`dr_events.room_id`, `dr_events.created_at`)); bump `<version>` in `apps/datarooms/appinfo/info.xml`
- [X] T013 [P] Create enums/value objects in `apps/datarooms/lib/Model/`: `RoomState.php` (values per `data-model.md dr_rooms.state`), `MemberRole.php` (`data-model.md dr_members.role`), `GrantLevel.php` (`data-model.md dr_grants.level`), `ParticipantRole.php` (`data-model.md dr_participants.role`), `InviterType.php` (`data-model.md dr_participants.invited_by_type`), `EventType.php` (string values per `data-model.md dr_events.type`), each with API string mapping (`draft|open|closed`, `admin|editor|viewer`, `view|download`, `lead|member`)
- [X] T014 [P] Create `Room` entity and `RoomMapper` (`findById`, `findByToken`, `findByFileId`, `findByFileIds`, `findForUser` via `dr_members`) in `apps/datarooms/lib/Db/Room.php` and `apps/datarooms/lib/Db/RoomMapper.php`; `jsonSerialize` MUST NOT include `data-model.md dr_rooms.webhook_secret`
- [X] T015 [P] Create `Member` entity and `MemberMapper` (`find(roomId, userId)`, `findByRoom`, `countAdmins`, `findEarliestAdmins`, `deleteByUser`) in `apps/datarooms/lib/Db/Member.php` and `apps/datarooms/lib/Db/MemberMapper.php`
- [X] T016 [P] Create `Nda` entity and `NdaMapper` (`findCurrent(roomId, version)`, `findLatestVersion`) in `apps/datarooms/lib/Db/Nda.php` and `apps/datarooms/lib/Db/NdaMapper.php`
- [X] T017 [P] Create `Position` entity and `PositionMapper` (`findByRoom`, `replaceSiblingOrder`) in `apps/datarooms/lib/Db/Position.php` and `apps/datarooms/lib/Db/PositionMapper.php`
- [X] T018 [P] Create `RoomEvent` entity and `RoomEventMapper` (`insert`, `findFiltered(roomId, groupId?, participantId?, type?, since?, limit, offset)`, `deleteByRoom`) in `apps/datarooms/lib/Db/RoomEvent.php` and `apps/datarooms/lib/Db/RoomEventMapper.php`
- [X] T019 [P] Create exceptions `NotFoundException`, `ForbiddenException`, `ConflictException`, `ValidationException`, `RoomNotOpenException`, `RoomClosedException`, `SignedOutException`, `NdaRequiredException`, `DownloadNotAllowedException` in `apps/datarooms/lib/Exception/` (each carrying a translatable user message where the contracts require a "clear message")

### Permission model and middleware

- [X] T020 [P] Write data-provider test covering every cell of the FR-046 matrix (actions × room admin/editor/viewer/bidder lead/bidder member) in `apps/datarooms/tests/Model/PermissionMatrixTest.php`
- [X] T021 [P] Create `apps/datarooms/lib/Model/Permission.php` (enum: `ROOM_MANAGE`, `GROUPS_GRANTS`, `ORGANISE`, `PARTICIPANTS`, `ACTIVITY_READ`, `INTEGRATIONS`, `READ`, `DOWNLOAD`, `INDEX_DOWNLOAD`) and `apps/datarooms/lib/Model/PermissionMatrix.php` (`allows(MemberRole, Permission): bool`) so T020 passes
- [X] T022 [P] Create attributes `apps/datarooms/lib/Attribute/RequireRoomPermission.php` (`Permission $permission`) and `apps/datarooms/lib/Attribute/RequireVisitor.php` (`bool $lead = false`, `bool $requireNda = true`)
- [X] T023 [P] Write `apps/datarooms/tests/Middleware/RoomPermissionMiddlewareTest.php`: non-member → 404 identical to unknown room; wrong role → 403; allowed role → method runs; check happens in `beforeController` (method body never invoked on refusal); a `{groupId}` route parameter not belonging to `{roomId}` → 404
- [X] T024 Implement `apps/datarooms/lib/Middleware/RoomPermissionMiddleware.php` (reads `roomId` route param, loads caller's `dr_members` row, checks `PermissionMatrix`, stores the resolved `Room`/`Member` in a request-scoped `apps/datarooms/lib/Model/RoomContext.php`, maps exceptions to OCS 404/403 in `afterException`) and register it in `apps/datarooms/lib/AppInfo/Application.php` (depends on T021, T022)

### Backing user, settings, audit, events, index numbering

- [X] T025 [P] Write `apps/datarooms/tests/Service/BackingNodeResolverTest.php`: owner with read + `PERMISSION_SHARE` → owner's node; owner without `PERMISSION_SHARE` → falls back to earliest-added admin who passes; owner disabled/deleted → fallback; nobody passes → room unavailable (`no_backing_user`); node missing → `folder_deleted`; moved folder still resolved by file id
- [X] T026 Implement `apps/datarooms/lib/Service/BackingNodeResolver.php` (`resolveRoot(Room): Folder`, `resolveNodeInRoom(Room, int fileId): Node` returning `NotFoundException` for anything outside the room root, `userCanShare(string uid, int fileId): bool`) per research.md R2, writing `data-model.md dr_rooms.unavailable_reason` when resolution fails and clearing it when it succeeds again
- [X] T027 [P] Write `apps/datarooms/tests/Service/SettingsServiceTest.php` (defaults, `canCreate` for empty list = all accounts and for group-restricted list, participant-limit bounds)
- [X] T028 Implement `apps/datarooms/lib/Service/SettingsService.php` over `IAppConfig` with the keys, defaults and validation of contracts/admin-settings.md (`createGroups`, `defaultWatermark`, `defaultParticipantLimit`, `maxParticipantLimit`, `maxGroupsPerRoom`, `mailSenderName`, `webhookLocalAllowlist`) and `canCreate(IUser): bool`
- [X] T029 [P] Implement `apps/datarooms/lib/Service/AuditLogger.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` (message + parameters, never secrets) with a unit test `apps/datarooms/tests/Service/AuditLoggerTest.php` asserting the dispatched event and that a passed secret key is dropped
- [X] T030 [P] Implement `apps/datarooms/lib/Service/ActivityService.php` `record(...)` writing `dr_events` rows with the snapshot columns `data-model.md dr_events.email`, `dr_events.group_name`, `dr_events.index_number` filled at write time and `data-model.md dr_events.type` restricted to `EventType`; a `isPreview` flag MUST make `record()` a no-op (FR-013); test in `apps/datarooms/tests/Service/ActivityServiceTest.php` (snapshots survive participant deletion, preview writes nothing)
- [X] T031 [P] Write `apps/datarooms/tests/Service/IndexServiceTest.php`: depth-first numbering (`4.2.7`), positioned items before unpositioned, unpositioned natural-sorted by name, numbers identical regardless of caller, cache key changes with root etag and `positions_version`
- [X] T032 Implement `apps/datarooms/lib/Service/IndexService.php` (`getIndex(Room): IndexEntry[]` computing `{number, fileId, path, isFolder, size, uploadedAt}` per data-model.md "Index entry", ordering by `data-model.md dr_positions.position`, cached in distributed `ICache` under the key from data-model.md "Non-table state" using `data-model.md dr_rooms.positions_version`; `getNumber(Room, fileId)`) and `apps/datarooms/lib/Model/IndexEntry.php` (depends on T017, T026)
- [X] T033 [P] Create `apps/datarooms/lib/ResponseDefinitions.php` with Psalm types `DataRoomsRoom`, `DataRoomsMember`, `DataRoomsGroup`, `DataRoomsGrant`, `DataRoomsParticipant`, `DataRoomsVisitorTree`, `DataRoomsDocument`, `DataRoomsEvent`, `DataRoomsWebhook`, `DataRoomsAdminSettings` exactly as shaped in contracts/deal-team-api.md, contracts/visitor-api.md and contracts/admin-settings.md

### Frontend foundation

- [X] T034 [P] Create `apps/datarooms/src/shared/logger.ts` (`getLoggerBuilder().setApp('datarooms')`), `apps/datarooms/src/shared/types.ts` (TS types mirroring T033), and `apps/datarooms/src/services/api.ts` (`@nextcloud/axios` + `generateOcsUrl('apps/datarooms/api/v1/…')` helpers)
- [X] T035 [P] Create the authenticated app page `apps/datarooms/lib/Controller/PageController.php` (`#[FrontpageRoute('GET', '/')]`, `#[NoAdminRequired]`, initial state `canCreate`), app entry `apps/datarooms/src/main.ts` with a router and empty `apps/datarooms/src/views/RoomList.vue`, and navigation entry in `apps/datarooms/appinfo/info.xml`

**Checkpoint**: Foundation ready — `./autotest.sh sqlite apps/datarooms/tests` passes; user story implementation can begin

---

## Phase 3: User Story 1 - Turn a deal folder into a room and set up the deal team (Priority: P1) 🎯 MVP

**Goal**: A permitted user turns a folder they may re-share into a *Draft* room (no copy, no share), manages the deal team and ownership, and can delete the room; rooms survive the creator leaving.

**Independent Test**: Create a room from an own folder and from a folder shared with re-share; confirm refusal without re-share and for nested folders; add/change/remove members per role; confirm Draft state, unchanged files, no `oc_share` row, audit entries (quickstart.md scenarios 1–3).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T036 [P] [US1] Write `apps/datarooms/tests/Service/RoomServiceTest.php`: create on own folder and on shared folder with re-share → Draft, caller owner + admin, NDA version 1; refused without `PERMISSION_SHARE` (403), when caller not allowed by `SettingsService::canCreate` (403), on a file (400), on a folder that is a room / inside a room / contains a room (409); name length and deadline validation; no `IShareManager::createShare` call and no file writes; delete removes all dependent rows (members, ndas, groups, grants, participants, codes, sessions, positions, events) in one transaction and leaves the folder untouched; audit events dispatched for create/delete/owner change
- [X] T037 [P] [US1] Write `apps/datarooms/tests/Service/MemberServiceTest.php`: add admin/editor/viewer; adding refused when acting admin lacks share permission; duplicate member → 409; last admin cannot be removed or demoted; owner cannot be removed/demoted; ownership only to another admin; audit dispatched for each change
- [X] T038 [P] [US1] Write `apps/datarooms/tests/Listener/UserDeletedListenerTest.php` and `apps/datarooms/tests/Listener/NodeDeletedListenerTest.php`: owner deleted → ownership transferred to earliest-added remaining admin (audit-logged), memberships removed; room root deleted → `unavailable_reason = folder_deleted`
- [X] T039 [P] [US1] Write `apps/datarooms/tests/Controller/RoomApiControllerTest.php` and `apps/datarooms/tests/Controller/MemberApiControllerTest.php` asserting status codes and `DataRoomsRoom`/member payload shapes from contracts/deal-team-api.md (Rooms, Deal team), and that `webhookSecret` never appears
- [X] T040 [P] [US1] Write Behat `build/integration/datarooms_features/room.feature`: create from shared folder with/without re-share, nested refusal, member management, last-admin refusal, room delete keeps files, no share row for the room folder

### Implementation for User Story 1

- [X] T041 [US1] Implement `apps/datarooms/lib/Service/NdaService.php` `setText(Room, string text, uid)` creating a new `dr_ndas` row only when the text differs and updating `data-model.md dr_rooms.nda_version` (`data-model.md dr_ndas.version`, `dr_ndas.text` as plain text)
- [X] T042 [US1] Implement `apps/datarooms/lib/Service/RoomService.php`: `create()` enforcing the creation preconditions of data-model.md `dr_rooms` "Validation" (caller allowed, folder, `PERMISSION_SHARE`, no room on/above/below via `filecache.path` prefix + parent walk), generating `data-model.md dr_rooms.token` with `ISecureRandom` alphanumeric, setting `data-model.md dr_rooms.file_id`, `dr_rooms.owner_uid`, `dr_rooms.created_by`, `dr_rooms.name`, `dr_rooms.state` (Draft), `dr_rooms.opens_at`, `dr_rooms.deadline_at`, `dr_rooms.deadline_tz` (owner's `core/timezone`, research.md R12), `dr_rooms.watermark_template` (from `SettingsService::defaultWatermark`), creating the creator's admin `dr_members` row and the first NDA via `NdaService`; `update()` (name, dates, NDA text, watermark template); `delete()` in one transaction removing all dependent rows; `transferOwnership()` (target must be admin per `data-model.md dr_members.role`); each mutating method calls `AuditLogger` (FR-008) (depends on T041)
- [X] T043 [US1] Implement `apps/datarooms/lib/Service/MemberService.php` (`add`, `changeRole`, `remove`) enforcing data-model.md `dr_members` "Rules" (≥1 admin, owner stays admin, acting admin's own share permission via `BackingNodeResolver::userCanShare`, unique `data-model.md dr_members.user_id` per room, `dr_members.added_by`, `dr_members.added_at`) with audit logging (FR-006/008)
- [X] T044 [US1] Implement `apps/datarooms/lib/Controller/RoomApiController.php` routes `GET /rooms`, `GET /capabilities`, `POST /rooms`, `GET/PUT/DELETE /rooms/{roomId}`, `POST /rooms/{roomId}/owner` per contracts/deal-team-api.md "Rooms" with `#[ApiRoute]`, `#[NoAdminRequired]`, `#[RequireRoomPermission]` and OpenAPI docblocks (depends on T042)
- [X] T045 [US1] Implement `apps/datarooms/lib/Controller/MemberApiController.php` routes `GET/POST /rooms/{roomId}/members`, `PUT/DELETE /rooms/{roomId}/members/{userId}` per contracts/deal-team-api.md "Deal team" (depends on T043)
- [X] T046 [P] [US1] Implement `apps/datarooms/lib/Listener/UserDeletedListener.php` (remove memberships, transfer ownership to earliest-added remaining admin, audit) and `apps/datarooms/lib/Listener/NodeDeletedListener.php` (room root deleted → `data-model.md dr_rooms.unavailable_reason` = `folder_deleted`) and register both in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T047 [P] [US1] Implement Files action *Turn into data room* in `apps/datarooms/src/files-init.ts` (only for folders with share permission and when `canCreate` initial state is true; opens a create dialog `apps/datarooms/src/components/CreateRoomDialog.vue` with name, deadline (shown with time zone), opening date, NDA text) plus `apps/datarooms/lib/Listener/LoadAdditionalScriptsListener.php` registered for the Files `LoadAdditionalScriptsEvent` and providing the `canCreate` initial state; Vitest `apps/datarooms/src/files-init.spec.ts` for the enabled() condition
- [X] T048 [P] [US1] Implement deal-team UI: `apps/datarooms/src/views/RoomList.vue` (rooms with state and unavailable warning), `apps/datarooms/src/views/RoomSettings.vue` (name, dates with time zone, NDA text, watermark template, delete with confirmation), `apps/datarooms/src/components/DealTeam.vue` (members, roles, ownership transfer, user picker), `apps/datarooms/src/store/rooms.ts` (pinia); all strings via `t('datarooms', …)`, user text via `{{ }}` only (FR-049); Vitest specs next to the store
- [X] T049 [US1] Run `build/autoloaderchecker.sh`, the US1 PHPUnit tests and `build/integration/datarooms_features/room.feature`; validate quickstart.md scenarios 1–3 on the live instance

**Checkpoint**: User Story 1 is fully functional and testable independently (rooms in Draft with deal team)

---

## Phase 4: User Story 2 - Bidder groups, grants and visitor sign-in (Priority: P1)

**Goal**: Room admins create bidder groups, set View/Download folder grants, preview as a group, open/close the room and invite participants; visitors sign in by email code, accept the NDA and see only their group's granted folders.

**Independent Test**: With two groups holding different grants, sign in as a visitor of each and confirm each sees only its grants on every route (home, tree, search, guessed ids) and no trace of the other group (quickstart.md scenarios 4–7, 15).

### Tests for User Story 2 ⚠️

- [X] T050 [P] [US2] Write `apps/datarooms/tests/Service/GrantResolverTest.php`: nearest-ancestor grant wins (Download parent / View child → View); file inherits parent folder; no grant → not visible; ancestors of granted folders are navigation-only; another group's grants are never used; file ids outside the room and non-existent ids yield the same `NotFoundException`
- [X] T051 [P] [US2] Write `apps/datarooms/tests/Service/GroupServiceTest.php`: create/rename/delete; limit from `SettingsService::maxGroupsPerRoom` (409 at limit); duplicate name 409; participant limit above instance maximum → 400; delete removes grants, participants, codes, sessions; grant only on folders inside the room (404 outside, 400 for files), `null` level removes grant; audit for group and grant changes (FR-014)
- [X] T052 [P] [US2] Write `apps/datarooms/tests/Service/ParticipantServiceTest.php`: email lower-cased and validated; first participant of a group is lead; same email in another group of the room → 409; group full → 409 (effective limit = group limit or instance default); last lead cannot be demoted/removed; removal deletes the participant's sessions and code; invitation mail sent; audit with inviter (FR-027)
- [X] T053 [P] [US2] Write `apps/datarooms/tests/Service/SignInServiceTest.php`: invited address in open room → code mailed, hash stored, expires in 600 s; new code invalidates previous; code works once; 5 wrong codes → `locked_until` set and a 6th attempt with the correct code is refused; lock survives a new code request; uninvited address, non-open room, locked address and per-address rate limit hit → no mail and identical response body; response padded to the 1500 ms floor (inject clock/sleeper)
- [X] T054 [P] [US2] Write `apps/datarooms/tests/Middleware/VisitorMiddlewareTest.php`: each failing precondition (no session, expired session, participant removed, group deleted, room deleted, room draft/closed/deadline passed/unavailable, NDA version mismatch on content routes, non-lead on lead routes) produces the denial state from contracts/visitor-api.md "Uniform responses"; NDA routes accessible without accepted NDA
- [X] T055 [P] [US2] Write `apps/datarooms/tests/Service/TreeServiceTest.php` and `apps/datarooms/tests/Controller/VisitorApiControllerTest.php`: tree/search for ungranted folder, foreign file id and random id return the identical 404 body; navigation-only nodes contain no documents and no ungranted siblings; `canDownload` follows grant level; `me` exposes only own group name and never group ids; preview-as-group returns the same tree and writes no events
- [X] T056 [P] [US2] Write `apps/datarooms/tests/Service/RoomStateTest.php` for manual open/close in `RoomService`: open requires `nda_version > 0`, room available and deadline not passed (409 otherwise); close records `room.closed` event and audit
- [X] T057 [P] [US2] Write Behat `build/integration/datarooms_features/isolation.feature`: two groups with different grants; each visitor signs in via mail catcher code, accepts NDA, sees only own grants; requests for the other group's file ids via tree/search/document return identical 404; `/s/<token>` and `public.php/dav` give nothing for the room folder; removing the participant ends access on next request

### Implementation for User Story 2

- [X] T058 [P] [US2] Create `BidderGroup`/`BidderGroupMapper`, `Grant`/`GrantMapper` (`findByGroupAsMap(roomId, groupId): array<fileId, level>`), `Participant`/`ParticipantMapper` (`findInGroup(id, groupId)`, `findByRoomAndEmail`, `countByGroup`, `countLeads`), `SignInCode`/`SignInCodeMapper`, `VisitorSession`/`VisitorSessionMapper` (`findByTokenHash`, `deleteByParticipant`, `deleteByGroup`, `deleteByRoom`) in `apps/datarooms/lib/Db/`
- [X] T059 [US2] Implement `apps/datarooms/lib/Service/GrantResolver.php` per research.md R3: loads one group's grants once per request, `effectiveLevel(Room, groupId, Node): ?GrantLevel` by nearest ancestor-or-self folder (`data-model.md dr_grants.level`, `dr_grants.file_id`), `isNavigationOnly()`, `assertVisible()` throwing the uniform `NotFoundException` (depends on T058)
- [X] T060 [US2] Implement `apps/datarooms/lib/Service/GroupService.php` (create/rename/delete with limit from `SettingsService`, unique `data-model.md dr_groups.name`, `data-model.md dr_groups.participant_limit` ≤ instance maximum, cascade delete of grants/participants/codes/sessions; `setGrant(room, groupId, fileId, ?level)` validating that `data-model.md dr_grants.file_id` is a folder inside the room via `BackingNodeResolver`; audit logging) (depends on T058)
- [X] T061 [US2] Implement `apps/datarooms/lib/Service/InvitationMailer.php` (`IMailer` template with room name and *Join room* button linking to `/apps/datarooms/r/{token}`, sender name from `SettingsService::mailSenderName`, `IL10N` for the recipient's default language, no group information) and `sendCode()` for code mails
- [X] T062 [US2] Implement `apps/datarooms/lib/Service/ParticipantService.php` (`invite(room, groupId, email, role, inviterType, inviter)`, `changeRole`, `remove`) enforcing data-model.md `dr_participants` "Rules" and fields `data-model.md dr_participants.email` (lower-case, `IMailer::validateMailAddress`, unique per room), `dr_participants.role` (first is lead), `dr_participants.invited_by_type`, `dr_participants.invited_by`, `dr_participants.invited_at`, effective limit from `data-model.md dr_groups.participant_limit` or `SettingsService::defaultParticipantLimit`; removal deletes sessions/code; audit (FR-027) (depends on T058, T061)
- [X] T063 [US2] Implement `apps/datarooms/lib/Service/SignInService.php` per research.md R5: `requestCode(room, email)` (always the same work, `ILimiter` 3 per 15 min keyed by `sha256(roomId|email)`, swallow limit hits, pad to `CODE_RESPONSE_FLOOR_MS = 1500`), storing `data-model.md dr_codes.code_hash` (`IHasher`), `dr_codes.expires_at`, `dr_codes.sent_at`; `verify(room, email, code)` checking `data-model.md dr_codes.locked_until` before the hash, incrementing `dr_codes.failed_attempts` and locking at 5, clearing `code_hash` on success, updating `data-model.md dr_participants.last_sign_in_at`, recording `visitor.signed_in` via `ActivityService` (depends on T061, T062)
- [X] T064 [US2] Implement `apps/datarooms/lib/Service/VisitorSessionService.php` (`ISession::regenerateId()`, 64-char random token, store `data-model.md dr_sessions.token_hash` (sha256) and `dr_sessions.expires_at` (absolute 12 h), plain token in `ISession` key `datarooms.visitor.<roomToken>`; `resolve()`, `signOut()`) and `apps/datarooms/lib/Model/VisitorContext.php` (room, participant, group, preview flag)
- [X] T065 [US2] Extend `apps/datarooms/lib/Service/NdaService.php` with `current(Room)` and `accept(participant, version)` refusing non-current versions, storing `data-model.md dr_participants.nda_version` and `dr_participants.nda_accepted_at`, and recording `nda.accepted` with `data-model.md dr_events.nda_version`
- [X] T066 [US2] Implement `apps/datarooms/lib/Middleware/VisitorMiddleware.php` for `#[RequireVisitor]` methods performing the ordered checks of contracts/visitor-api.md (session → participant → group → room exists, open, `deadline_at` not passed, backing user valid → NDA → lead), mapping exceptions to the uniform responses, and register it in `apps/datarooms/lib/AppInfo/Application.php` (depends on T063–T065)
- [X] T067 [US2] Implement `apps/datarooms/lib/Service/TreeService.php`: deal-team full tree and visitor tree/search (`VisitorTree` shape of contracts/visitor-api.md) built from `BackingNodeResolver`, `GrantResolver` and `IndexService` numbers; search via the backing user's folder search restricted to granted subtrees (depends on T059)
- [X] T068 [US2] Extend `apps/datarooms/lib/Service/RoomService.php` with `open()` (requires `data-model.md dr_rooms.nda_version` > 0, available, deadline not passed) and `close(reason)` (state per `data-model.md dr_rooms.state`, `room.opened`/`room.closed` events, audit) per the data-model.md state transitions
- [X] T069 [US2] Add `POST /rooms/{roomId}/open` and `POST /rooms/{roomId}/close` to `apps/datarooms/lib/Controller/RoomApiController.php` per contracts/deal-team-api.md
- [X] T070 [P] [US2] Implement `apps/datarooms/lib/Controller/GroupApiController.php` (groups CRUD, `GET/PUT /rooms/{roomId}/grants`, `GET /rooms/{roomId}/preview/{groupId}/tree` using a preview `VisitorContext` that never records events) per contracts/deal-team-api.md "Bidder groups and grants" (depends on T060, T067)
- [X] T071 [P] [US2] Implement `apps/datarooms/lib/Controller/ParticipantApiController.php` (`GET/POST /rooms/{roomId}/participants`, `PUT/DELETE /rooms/{roomId}/participants/{id}`, `groupId` always checked to belong to `roomId`) per contracts/deal-team-api.md "Participants" (depends on T062)
- [X] T072 [US2] Implement `apps/datarooms/lib/Controller/VisitorPageController.php` (`#[PublicPage]` `GET /r/{token}`: unknown token → standard 404 page; draft/unavailable → *Room not open*; closed → *Room closed*; otherwise `templates/visitor.php` with initial state) and `apps/datarooms/lib/Controller/VisitorAuthController.php` (`code`, `verify`, `signout`, `GET/POST nda`) with `#[BruteForceProtection(action: 'datarooms_code')]`, `#[AnonRateLimit(limit: 10, period: 900)]` and `throttle()` on failure per contracts/visitor-api.md "Sign-in" (depends on T063–T066)
- [X] T073 [US2] Implement `apps/datarooms/lib/Controller/VisitorApiController.php` routes `me`, `tree`, `search` per contracts/visitor-api.md with `#[RequireVisitor]` (depends on T066, T067)
- [X] T074 [P] [US2] Implement deal-team UI `apps/datarooms/src/views/BidderGroups.vue`, `apps/datarooms/src/views/GrantEditor.vue` (folder tree with per-group View/Download/none, guidance that folder names must not reveal other bidders), *Preview as bidder group* in `apps/datarooms/src/views/GroupPreview.vue`, `apps/datarooms/src/views/Participants.vue` (invite into any group as lead/member, role change, removal), open/close buttons in `apps/datarooms/src/views/RoomSettings.vue`; Vitest specs for GrantEditor level changes
- [X] T075 [P] [US2] Implement visitor UI entry `apps/datarooms/src/visitor.ts` with `apps/datarooms/src/views/VisitorSignIn.vue` (email → *Check your inbox* → code), `apps/datarooms/src/views/VisitorNda.vue` (NDA text as plain text, accept), `apps/datarooms/src/views/VisitorHome.vue` (folder tree with index numbers, navigation-only folders, search, deadline with time zone, sign out), handling `signed_out`/`nda_required`/`not_open`/`closed` states; Vitest spec for state routing
- [X] T076 [US2] Run US2 PHPUnit tests and `build/integration/datarooms_features/isolation.feature`; validate quickstart.md scenarios 4–7 and 15 on the live instance

**Checkpoint**: User Stories 1 and 2 form the minimum viable data room

---

## Phase 5: User Story 3 - Watermarked reading and downloads (Priority: P1)

**Goal**: Visitors and deal-team members read documents as server-rendered page images carrying their own watermark; Download grants deliver watermarked PDFs (PDF/Office) or originals (other types); View grants never yield originals.

**Independent Test**: As visitors of two groups, open and download the same document; each copy carries only that visitor's identity; View-only content is never obtainable as original; first page < 2 s p95 (quickstart.md scenarios 8–9 and performance check).

### Tests for User Story 3 ⚠️

- [X] T077 [P] [US3] Write `apps/datarooms/tests/Service/Rendering/WatermarkerTest.php`: template placeholders `{email}`, `{group}`, `{datetime}`, `{room}` replaced as plain text (markup stays literal); two visitors get different overlays on the same cached page; deal-team identity uses account email or uid and "Deal team"
- [X] T078 [P] [US3] Write `apps/datarooms/tests/Service/Rendering/PageCacheTest.php` and `apps/datarooms/tests/Service/Rendering/PageRendererTest.php`: cache writer never receives visitor data; cache keyed by file id + etag so a new version misses the old cache; page count stored in `meta.json`; corrupt/encrypted/unsupported input → `failed`/`unsupported` status, never original bytes; uses `tests/fixtures/sample.pdf|docx|png` (skip with reason when Imagick/LibreOffice missing)
- [X] T079 [P] [US3] Write `apps/datarooms/tests/Service/VisitorDocumentServiceTest.php`: page/document/download for ungranted, foreign and random file ids → identical 404; View grant download → `DownloadNotAllowedException`; Download grant on PDF/Office → watermarked PDF builder invoked; other types → original stream; view/page/download record `document.viewed`, `page.viewed` (duration capped to elapsed wall-clock), `document.downloaded`; rendering unavailable + Download grant on PDF/Office → refused
- [X] T080 [P] [US3] Write `apps/datarooms/tests/BackgroundJob/PrepareDocumentJobTest.php` and `apps/datarooms/tests/BackgroundJob/CleanupJobTest.php`: open room enqueues preparation for documents in granted folders; written file under open room enqueues; cleanup deletes stale etag directories, page caches of deleted rooms, expired codes and sessions
- [X] T081 [P] [US3] Write Behat `build/integration/datarooms_features/viewer.feature`: page image and download responses for two visitors differ, View-grant download 403, ungranted page 404, `Cache-Control: no-store, private`

### Implementation for User Story 3

- [X] T082 [P] [US3] Implement `apps/datarooms/lib/Service/Rendering/DocumentConverter.php` (PDF as is; Office → PDF via `IConversionManager` when a PDF provider exists, else `preview_libreoffice_path` `--convert-to pdf` in a temp dir like `lib/private/Preview/Office.php`; images passed to renderer) per research.md R7
- [X] T083 [P] [US3] Implement `apps/datarooms/lib/Service/Rendering/PageCache.php` over `IAppData` (`pages/<fileId>/<etag>/meta.json`, `<page>-<width>.jpg`, widths 800/1600 only) per data-model.md "Non-table state"
- [X] T084 [US3] Implement `apps/datarooms/lib/Service/Rendering/PageRenderer.php` (Imagick + Ghostscript one page at a time, GD via `OCP\Image` for images, serialised per file with `ILockingProvider`/memcache lock, statuses `ready|preparing|unsupported|failed`) writing only un-watermarked pages to `PageCache` (FR-030) (depends on T082, T083)
- [X] T085 [P] [US3] Implement `apps/datarooms/lib/Service/Rendering/Watermarker.php` (GD `imagettftext`, −30°, tiled, semi-transparent, `core/fonts/NotoSans-Regular.ttf`, `strtr()` of `data-model.md dr_rooms.watermark_template` placeholders, date/time in the viewer's zone)
- [X] T086 [US3] Implement `apps/datarooms/lib/Service/Rendering/WatermarkedPdfBuilder.php` (Imagick assembles watermarked page images into a raster PDF, research.md R8) (depends on T084, T085)
- [X] T087 [US3] Implement `apps/datarooms/lib/Service/VisitorDocumentService.php` (`document()`, `page()`, `download()`, `startView()`, `recordPage()` using `GrantResolver`, `PageRenderer`, `Watermarker`, `WatermarkedPdfBuilder`, `ActivityService`; event fields `data-model.md dr_events.file_id`, `dr_events.index_number`, `dr_events.page`, `dr_events.duration_ms`) and the deal-team variant without grant checks and with account identity (FR-035) in `apps/datarooms/lib/Service/DealTeamDocumentService.php` (depends on T086)
- [X] T088 [US3] Add visitor routes `GET /visitor/{token}/documents/{fileId}`, `POST /visitor/{token}/views`, `POST /visitor/{token}/views/{viewId}/pages` to `apps/datarooms/lib/Controller/VisitorApiController.php` and binary routes `GET /r/{token}/documents/{fileId}/pages/{page}` and `GET /r/{token}/documents/{fileId}/download` (in `apps/datarooms/lib/Controller/VisitorPageController.php` or a new `VisitorFileController.php`) returning `FileDisplayResponse`/`StreamResponse` with `Cache-Control: no-store, private` per contracts/visitor-api.md (depends on T087)
- [X] T089 [US3] Implement `apps/datarooms/lib/Controller/DocumentController.php` deal-team routes `GET /rooms/{roomId}/tree`, `GET /rooms/{roomId}/documents/{fileId}`, binary `pages/{page}` and `download` per contracts/deal-team-api.md "Documents, index, viewer" (depends on T087)
- [X] T090 [P] [US3] Implement `apps/datarooms/lib/BackgroundJob/PrepareDocumentJob.php` (`QueuedJob`), enqueue it from `RoomService::open()` for documents in granted folders and from `apps/datarooms/lib/Listener/NodeWrittenListener.php` for files under an open room; register listener and job in `Application.php`/`info.xml`
- [X] T091 [P] [US3] Implement `apps/datarooms/lib/BackgroundJob/CleanupJob.php` (`TimedJob`, daily: stale etag dirs, deleted rooms' page caches, expired `dr_codes`/`dr_sessions`) and trigger room page-cache removal from `RoomService::delete()` (FR-034); register in `info.xml`
- [X] T092 [P] [US3] Implement `apps/datarooms/lib/SetupChecks/RenderingAvailable.php` (warns when Imagick/Ghostscript PDF read is unavailable) registered in `Application.php`, with test `apps/datarooms/tests/SetupChecks/RenderingAvailableTest.php`
- [X] T093 [P] [US3] Implement `apps/datarooms/src/views/VisitorViewer.vue` and shared `apps/datarooms/src/components/PageViewer.vue` (page images at 800/1600 px, lazy loading, view heartbeats, `user-select: none`, `@media print` hides content, `beforeprint` handler, context menu and image drag suppressed, file card with name/index number/size/date and download button only when `canDownload`) and the deal-team document view `apps/datarooms/src/views/DocumentView.vue`; Vitest spec for the file-card/download-button logic
- [X] T094 [US3] Run US3 tests and `viewer.feature`; validate quickstart.md scenarios 8–9 and the SC-006 performance check on the live instance

**Checkpoint**: The P1 stories (US1–US3) are complete; the room is usable for a real deal

---

## Phase 6: User Story 4 - Bidder self-service team (*My team*) (Priority: P2)

**Goal**: Bidder leads list, invite, promote, demote and remove participants of their own group only; deal team sees every participant with inviter and NDA status.

**Independent Test**: As a lead, manage own group up to the limit; attempts on another group's participants or into another group are refused as not found (quickstart.md scenario 10).

### Tests for User Story 4 ⚠️

- [X] T095 [P] [US4] Write `apps/datarooms/tests/Service/TeamServiceTest.php`: group always taken from the caller's participant row; other group's participant id → `NotFoundException` with no change; invite adds member with `invited_by_type = participant`; email already in room → `email_taken` without naming the group; group full → `group_full`; last lead protection; removed participant's sessions deleted
- [X] T096 [P] [US4] Write `apps/datarooms/tests/Controller/TeamApiControllerTest.php`: member (non-lead) → 404 on all `/team` routes; request bodies containing `groupId` are ignored
- [X] T097 [P] [US4] Write Behat `build/integration/datarooms_features/my-team.feature`: lead invites, promotes, demotes, removes; tampering with an Ostara participant id → 404 and no change; group limit enforced; removed participant denied on next request

### Implementation for User Story 4

- [X] T098 [US4] Implement `apps/datarooms/lib/Service/TeamService.php` delegating to `ParticipantService` with the group fixed from `VisitorContext` (participant lookups `WHERE id = ? AND group_id = <own>` via `ParticipantMapper::findInGroup`), setting `data-model.md dr_participants.invited_by_type` = participant and `dr_participants.invited_by` = lead's email snapshot
- [X] T099 [US4] Implement `apps/datarooms/lib/Controller/TeamApiController.php` (`GET/POST /visitor/{token}/team`, `PUT/DELETE /visitor/{token}/team/{participantId}`) with `#[RequireVisitor(lead: true)]` per contracts/visitor-api.md "My team" (depends on T098)
- [X] T100 [P] [US4] Implement `apps/datarooms/src/views/MyTeam.vue` (shown only for leads; list, invite, promote/demote, remove, clear messages for `group_full`, `email_taken`, `last_lead`) and add the *My team* entry to `apps/datarooms/src/views/VisitorHome.vue`; Vitest spec for lead-only visibility
- [X] T101 [P] [US4] Extend `apps/datarooms/src/views/Participants.vue` with inviter (deal-team user or participant email), invitation date and NDA status columns (FR-026)
- [X] T102 [US4] Run US4 tests and `my-team.feature`; validate quickstart.md scenario 10 on the live instance

**Checkpoint**: Bidder leads manage their own team without the deal team

---

## Phase 7: User Story 5 - Room index (Priority: P2)

**Goal**: Editors and admins reorder folders/documents; position-derived numbers update; everyone downloads the index (PDF/XLSX), visitors filtered to their grants with stable global numbers.

**Independent Test**: Reorder as editor and confirm numbers change; download the index as visitors of two groups and as deal team; visitor index contains only granted items with the same numbers (quickstart.md scenario 11).

### Tests for User Story 5 ⚠️

- [X] T103 [P] [US5] Write `apps/datarooms/tests/Service/IndexReorderTest.php`: reorder by editor/admin updates numbers and bumps `positions_version`; viewer → 403 via middleware; `fileIds` not children of `parentId` → 400/404; visitor index is the global index filtered by grants (gaps kept, identical numbers across groups); deal-team index lists everything
- [X] T104 [P] [US5] Write `apps/datarooms/tests/Service/IndexExporter/XlsxIndexWriterTest.php` and `PdfIndexWriterTest.php`: XLSX is a valid zip with all text as `inlineStr` (a `=HYPERLINK()` name stays text); PDF contains one line per entry; both contain only the passed entries
- [X] T105 [P] [US5] Extend Behat `build/integration/datarooms_features/isolation.feature` with index downloads per group (no other group's folders in either format)

### Implementation for User Story 5

- [X] T106 [US5] Add `reorder(Room, parentId, fileIds)` to `apps/datarooms/lib/Service/IndexService.php` writing `data-model.md dr_positions.position` for siblings and incrementing `data-model.md dr_rooms.positions_version`, and `getVisitorIndex(Room, groupId)` filtering through `GrantResolver`
- [X] T107 [P] [US5] Implement `apps/datarooms/lib/Service/IndexExporter/XlsxIndexWriter.php` (minimal SpreadsheetML with `ZipArchive`, `inlineStr` cells; columns index number, path, size, upload date) per research.md R9
- [X] T108 [P] [US5] Implement `apps/datarooms/lib/Service/IndexExporter/PdfIndexWriter.php` (Imagick text pages with `core/fonts/NotoSans-Regular.ttf`)
- [X] T109 [US5] Add `PUT /rooms/{roomId}/order` and binary `GET /rooms/{roomId}/index.{pdf|xlsx}` to `apps/datarooms/lib/Controller/DocumentController.php`, and visitor `GET /r/{token}/index.{pdf|xlsx}` (records `index.downloaded`) to the visitor binary controller from T088 (depends on T106–T108)
- [X] T110 [P] [US5] Add drag-and-drop sibling reordering (admins/editors only) to the deal-team tree in `apps/datarooms/src/views/RoomDocuments.vue` and index download buttons there and in `apps/datarooms/src/views/VisitorHome.vue`; Vitest spec for the order payload
- [X] T111 [US5] Run US5 tests; validate quickstart.md scenario 11 on the live instance

**Checkpoint**: Documents are citable by stable index numbers

---

## Phase 8: User Story 6 - Activity, webhook and closing (Priority: P2)

**Goal**: Deal team views and exports activity per group/visitor; events mirror to the activity app and to a signed per-room webhook with SSRF-safe delivery; rooms open/close on schedule and can be reopened.

**Independent Test**: Generate visitor activity, check the Activity view and CSV, deliver signed webhooks to a test endpoint, let the deadline pass and confirm the room closes and visitor access ends (quickstart.md scenarios 12–14).

### Tests for User Story 6 ⚠️

- [X] T112 [P] [US6] Write `apps/datarooms/tests/Service/CsvExporterTest.php`: cells starting with `=`, `+`, `-`, `@`, tab or CR are prefixed with `'`; quoting of commas/quotes/newlines
- [X] T113 [P] [US6] Write `apps/datarooms/tests/Service/WebhookClientTest.php`: local/private host refused unless in the allow-list or `allow_local_remote_servers`; redirects not followed and counted as failure; test excerpt ≤ 1024 chars with control characters stripped; connection errors mapped to `Could not connect`/`Timeout`/`Destination not allowed`; HMAC-SHA256 over `timestamp + "." + body` only when a secret is set
- [X] T114 [P] [US6] Write `apps/datarooms/tests/Service/WebhookServiceTest.php` and `apps/datarooms/tests/BackgroundJob/WebhookDeliveryJobTest.php`: secret encrypted with `ICrypto` and never returned (`hasSecret` only); `secret` omitted = unchanged, `null` = removed; URL scheme validated; URL change audited without secret; payload per contracts/webhook-events.md for every event type (`id = evt_<eventId>`); retries at +5/+10/+15 min then `webhook_status = failed`
- [X] T115 [P] [US6] Write `apps/datarooms/tests/BackgroundJob/RoomScheduleJobTest.php` and extend `apps/datarooms/tests/Service/RoomStateTest.php`: `opens_at` reached opens a Draft room with NDA; `deadline_at` reached closes with `room.closed` (`reason: deadline`) event, webhook enqueue and audit; reopen requires a future deadline (400 otherwise) and lets remaining participants sign in again
- [X] T116 [P] [US6] Write `apps/datarooms/tests/Controller/ActivityApiControllerTest.php` and `apps/datarooms/tests/Activity/ProviderTest.php`: filters by group/participant/type; admin/editor/viewer allowed; no visitor route returns events; activity app events published only to deal-team members
- [X] T117 [P] [US6] Write Behat `build/integration/datarooms_features/webhook.feature`: local URL refused at save without allow-list; test event shows status and excerpt; activity list contains sign-in, NDA, view, download for the visitor

### Implementation for User Story 6

- [X] T118 [US6] Extend `apps/datarooms/lib/Service/ActivityService.php` with `list(room, filters)` and publishing each recorded event to `OCP\Activity\IManager` for every deal-team member (FR-041) and enqueueing `WebhookDeliveryJob` for webhook event types when the room has a webhook URL
- [X] T119 [P] [US6] Implement `apps/datarooms/lib/Activity/Provider.php` and `apps/datarooms/lib/Activity/Setting.php` ("Data room events") and register them in `apps/datarooms/appinfo/info.xml`
- [X] T120 [P] [US6] Implement `apps/datarooms/lib/Service/CsvExporter.php` (FR-039 escaping)
- [X] T121 [US6] Implement `apps/datarooms/lib/Controller/ActivityApiController.php` (`GET /rooms/{roomId}/activity` and binary `GET /rooms/{roomId}/activity.csv`) per contracts/deal-team-api.md "Activity" (depends on T118, T120)
- [X] T122 [US6] Implement `apps/datarooms/lib/Service/WebhookClient.php` (`IClientService`, `allow_redirects => false`, timeout 10 s, `nextcloud.allow_local_address` only for allow-listed hosts, signature headers, streamed 1024-byte excerpt) per contracts/webhook-events.md "Delivery" and research.md R11
- [X] T123 [US6] Implement `apps/datarooms/lib/Service/WebhookService.php` (`get`, `save(url, secret)` validating `data-model.md dr_rooms.webhook_url` scheme/length and destination at save, storing `data-model.md dr_rooms.webhook_secret` with `ICrypto::encrypt()`, audit of URL changes; `buildPayload(event)` from `dr_events` snapshots; `markStatus()` updating `data-model.md dr_rooms.webhook_status` and `dr_rooms.webhook_status_at`; `sendTest()`) (depends on T122)
- [X] T124 [US6] Implement `apps/datarooms/lib/BackgroundJob/WebhookDeliveryJob.php` (`QueuedJob`, args `{roomId, eventId, attempt}`, reschedule with `IJobList::scheduleAfter()` at +5/+10/+15 min, then drop and mark failed) (depends on T123)
- [X] T125 [US6] Implement `apps/datarooms/lib/Controller/WebhookApiController.php` (`GET/PUT /rooms/{roomId}/webhook`, `POST /rooms/{roomId}/webhook/test`) per contracts/deal-team-api.md "Integrations" (depends on T123)
- [X] T126 [US6] Add `reopen(Room, deadline)` to `apps/datarooms/lib/Service/RoomService.php` (validates new `data-model.md dr_rooms.deadline_at` > now and `dr_rooms.opens_at` < deadline, sets `dr_rooms.deadline_tz`) and route `POST /rooms/{roomId}/reopen` in `apps/datarooms/lib/Controller/RoomApiController.php`
- [X] T127 [US6] Implement `apps/datarooms/lib/BackgroundJob/RoomScheduleJob.php` (`TimedJob`, 60 s, time-sensitive; opens due Draft rooms with NDA, closes rooms past `deadline_at` with reason `deadline`) and register it in `apps/datarooms/appinfo/info.xml` (depends on T068)
- [X] T128 [P] [US6] Implement `apps/datarooms/src/views/Activity.vue` (filters per group/visitor/type, time spent, CSV export link) and `apps/datarooms/src/views/Integrations.vue` (URL, write-only secret with replace/remove, status and last failure, *Send test event* showing status and excerpt rendered as text), reopen-with-deadline dialog in `apps/datarooms/src/views/RoomSettings.vue`; Vitest specs for secret handling (never prefilled)
- [X] T129 [US6] Run US6 tests and `webhook.feature`; validate quickstart.md scenarios 12–14 on the live instance

**Checkpoint**: Traceability and CRM integration complete

---

## Phase 9: User Story 7 - Instance administration (Priority: P3)

**Goal**: Instance and delegated admins configure creators, defaults, limits, sender name and local-webhook allow-list; the app ships disabled; every change is audited.

**Independent Test**: Change each setting and confirm it applies to new rooms/actions and is audit-logged; restricted creators lose the Files action and get 403 on `POST /rooms` (quickstart.md scenario 16).

### Tests for User Story 7 ⚠️

- [X] T130 [P] [US7] Write `apps/datarooms/tests/Controller/AdminSettingsControllerTest.php`: GET returns defaults; PUT validates each key per contracts/admin-settings.md (unknown groups, template length, limit ordering, `maxGroupsPerRoom` 1–500, host syntax); each changed key dispatches one audit event; non-admin without delegation refused
- [X] T131 [P] [US7] Write `apps/datarooms/tests/Settings/AdminTest.php` (form, section, delegation) and add a `RoomApiControllerTest` case: user outside `createGroups` → 403 on `POST /rooms` and `canCreate: false`

### Implementation for User Story 7

- [X] T132 [P] [US7] Implement `apps/datarooms/lib/Settings/Admin.php` (`IDelegatedSettings`) and `apps/datarooms/lib/Settings/AdminSection.php` and register `<admin>`, `<admin-section>`, `<admin-delegation>`, `<admin-delegation-section>` in `apps/datarooms/appinfo/info.xml`
- [X] T133 [US7] Implement `apps/datarooms/lib/Controller/AdminSettingsController.php` (`GET/PUT /api/v1/admin/settings`, `#[AuthorizedAdminSetting(settings: Admin::class)]`, audit per changed key via `AuditLogger`) using `SettingsService` validation (depends on T132)
- [X] T134 [P] [US7] Implement `apps/datarooms/src/settings-admin.ts` and `apps/datarooms/src/views/AdminSettings.vue` (group picker, watermark template, limits, sender name, allow-list editor); Vitest spec for validation messages
- [X] T135 [US7] Validate quickstart.md scenario 16 and US7-1 (app disabled → no Files action, navigation entry, routes or jobs) on the live instance

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Spec sync, static analysis, translations, end-to-end validation

- [X] T136 [P] Generate `apps/datarooms/openapi.json` (`composer exec generate-spec`) and regenerate the merged root `openapi.json`; run `build/openapi-checker.sh`
- [X] T137 [P] Run `build/autoloaderchecker.sh`, `composer run cs:fix`, `composer run psalm` (fix findings in `apps/datarooms/lib/`) and `npm run lint` / `npm run stylelint` for `apps/datarooms/src/`
- [X] T138 [P] Verify SPDX headers on every new file (`reuse lint`) including fixtures, icons and `openapi.json.license`
- [X] T139 [P] Audit all Vue templates in `apps/datarooms/src/` for `v-html` (must be none) and all strings for `t('datarooms', …)`/`n(...)`; audit all PHP user-facing strings for `IL10N` (FR-049)
- [X] T140 Security review pass over the plan.md "Security-critical requirements" table: confirm each listed test exists and fails when its rule is removed (mutation check by temporarily disabling the rule locally)
- [X] T141 [P] Optional Playwright e2e test for viewer hardening (selection/print disabled) in `apps/datarooms/tests/e2e/viewer.spec.ts` if the repository's Playwright setup supports bundled apps
- [X] T142 Run the full suites from quickstart.md "Automated tests" (`./autotest.sh sqlite` and `pgsql` for `apps/datarooms/tests`, `npx vitest run apps/datarooms`, `build/integration/run.sh datarooms_features/`) and all 16 manual scenarios plus the performance check
- [X] T143 Prepare the tracking issue text and the 7-PR split (research.md R18) for the contributor; each PR description discloses AI assistance, commits use Conventional Commits with the `Assisted-by` trailer and no agent `Signed-off-by` (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; needs rooms to exist, so in practice after US1's `RoomService::create()` (T042) — tests can seed rooms through mappers to stay independent
- **US3 (Phase 5)**: Depends on US2 (`GrantResolver`, `VisitorMiddleware`, visitor controllers); deal-team viewer parts only need US1
- **US4 (Phase 6)**: Depends on US2 (`ParticipantService`, `VisitorMiddleware`)
- **US5 (Phase 7)**: Depends on Foundational `IndexService`; visitor index export needs US2 `GrantResolver`
- **US6 (Phase 8)**: Depends on Foundational `ActivityService.record()`; meaningful visitor events need US2/US3; schedule job needs US2 `open()/close()`
- **US7 (Phase 9)**: Depends on Foundational `SettingsService` only — can run in parallel with US2–US6
- **Polish (Phase 10)**: After all desired stories

### User Story Dependency Graph

```text
Setup → Foundational ─┬─► US1 ─► US2 ─┬─► US3
                      │               ├─► US4
                      │               ├─► US5 (visitor export)
                      │               └─► US6 (visitor events, schedule)
                      └─► US7 (independent)
```

### Within Each User Story

- Tests first; they must fail before implementation
- Entities/mappers → services → middleware → controllers → frontend
- Run `build/autoloaderchecker.sh` after adding PHP files
- Story checkpoint (live-instance validation) before moving on

### Parallel Opportunities

- Setup: T002–T005, T007–T010 in parallel
- Foundational: entities T013–T019 in parallel; T020/T023/T025/T027/T031 tests in parallel; T029, T030, T033, T034, T035 in parallel
- US1: tests T036–T040 in parallel; T046, T047, T048 in parallel after services
- US2: tests T050–T057 in parallel; T070, T071 in parallel; UI T074, T075 in parallel
- US3: tests T077–T081 in parallel; T082, T083, T085 in parallel; T090–T093 in parallel
- US4/US5/US6/US7 can be staffed in parallel once US2 is done (US7 earlier)

---

## Parallel Example: User Story 2

```bash
# Tests for User Story 2 together:
Task: "GrantResolverTest in apps/datarooms/tests/Service/GrantResolverTest.php"
Task: "SignInServiceTest in apps/datarooms/tests/Service/SignInServiceTest.php"
Task: "VisitorMiddlewareTest in apps/datarooms/tests/Middleware/VisitorMiddlewareTest.php"
Task: "Behat isolation.feature in build/integration/datarooms_features/isolation.feature"

# Controllers once services exist:
Task: "GroupApiController in apps/datarooms/lib/Controller/GroupApiController.php"
Task: "ParticipantApiController in apps/datarooms/lib/Controller/ParticipantApiController.php"
```

## Parallel Example: User Story 3

```bash
Task: "DocumentConverter in apps/datarooms/lib/Service/Rendering/DocumentConverter.php"
Task: "PageCache in apps/datarooms/lib/Service/Rendering/PageCache.php"
Task: "Watermarker in apps/datarooms/lib/Service/Rendering/Watermarker.php"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup + Phase 2 Foundational
2. Phase 3 (US1): rooms in Draft with deal team — first demoable increment
3. Phase 4 (US2): isolated visitor access — **minimum viable data room** (spec: "Together with Story 1 this is the minimum viable data room")
4. **STOP and VALIDATE** with quickstart.md scenarios 1–7 and 15
5. Phase 5 (US3) completes the P1 set needed by design partners

### Incremental Delivery (matches research.md R18 PR split)

1. PR 1: Setup + Foundational + US1
2. PR 2: US2
3. PR 3: US3
4. PR 4: US4
5. PR 5: US5
6. PR 6: US6
7. PR 7: US7 + Polish

Open the tracking issue before PR 1 (AGENTS.md: complex features need a ticket first). Warn when any single PR approaches several thousand changed lines.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Every visitor-facing refusal for "outside room / not granted / non-existent" uses the same 404 body (FR-011); never add a distinguishing message
- Commit after each task or logical group using Conventional Commits scope `datarooms`
- Decision recorded here (no stakeholder available): `IndexService` numbering and `ActivityService::record()` were moved into Foundational because US2 (index numbers in the tree, sign-in/NDA events) and US3 (view events) need them; US5 and US6 extend them with reorder/export and listing/webhook.

### Implementation decisions (recorded during `/speckit-implement`, no stakeholder available)

- **Document conversion**: `DocumentConverter` runs LibreOffice (`soffice --headless`) through `proc_open` instead of `IConversionManager`, because the conversion providers write their result into the user's files and room documents must stay untouched (FR-005).
- **Page views**: `page.viewed` events are stored in `dr_events` and sent to webhooks, but not mirrored to the activity app to avoid flooding deal-team streams; sign-ins, NDA acceptances, document opens/downloads and room state changes are mirrored.
- **Routing**: the deal-team app uses hash routing (`/apps/datarooms/#/rooms/{id}/…`) so that no extra server routes are needed per view; the visitor page `/r/{token}` switches screens without a router.
- **Views renamed for lint**: `Activity.vue`, `Integrations.vue` and `Participants.vue` are `RoomActivity.vue`, `RoomIntegrations.vue` and `RoomParticipants.vue` (`vue/multi-word-component-names`). The Files action lives in `src/actions/createRoomAction.ts`, registered by `src/files-init.ts`.
- **Empty NDA**: a room created without NDA text has `ndaVersion = 0` and cannot be opened (manually or by schedule) until an NDA is saved.
- **Visitor index**: the visitor index is computed by `GrantResolver::filterIndex()` (global numbers, gaps kept) to avoid a circular dependency between `IndexService` and `GrantResolver`; visitor search matches index names and numbers only, not file contents.
- **Webhook URLs**: both `http` and `https` are accepted; local and private destinations need the admin allow-list (or `allow_local_remote_servers`).
- **Binary routes**: page images, downloads, index and CSV exports live in non-OCS controllers (`DocumentFileController`, `VisitorFileController`, `ActivityExportController`) and send `Cache-Control: no-store, private`.
- **Time zones**: deadlines and opening dates are entered in the browser's time zone, which is stored as `deadlineTz`; visitors' watermarks and exports use the room time zone (`Room::getTimeZone()`, UTC fallback), deal-team exports the user's time zone.
- **Watermark placeholders**: `{email}`, `{group}`, `{datetime}`, `{room}`.
- **T141 (optional Playwright test)**: not added. The repository's Playwright suite lives in `tests/playwright/e2e/<app>` and needs a running server with rendered pages; viewer hardening is covered by `viewer.feature` and the Vitest specs instead. A Playwright spec can follow once it can be validated against a live instance.

### Validation status

- PHPUnit (`apps/datarooms/tests`, SQLite): 294 tests pass (1 skipped: LibreOffice is not installed in the test image); PostgreSQL run still to be done by the contributor.
- Vitest (`apps/datarooms/src`): 61 tests pass; ESLint and stylelint clean; the four `datarooms-*` Vite entries build.
- php-cs-fixer clean; psalm findings in `apps/datarooms/lib` fixed except reports caused by analysing the app path alone (`\OC`, `OCA\Files\Event\LoadAdditionalScriptsEvent`), which a full `composer run psalm` resolves.
- `build/autoloaderchecker.sh` passes; `openapi*.json` generated and merged into the root `openapi.json` (additions only).
- Security table (plan.md): each listed rule was disabled temporarily and its test failed (FR-005, 010, 011, 012, 016, 018, 039, 043, 046, `no-store`).
- **Not run here**: Behat `datarooms_features/` and the manual quickstart.md scenarios (T051, T079, T097, T102, T111, T129, T135, T142) need a live instance with mail catching, cron and LibreOffice; the contributor must run them before opening PRs.

### Tracking issue and PR split (T143)

Tracking issue text (to be opened by the contributor before PR 1):

> **Virtual data rooms for M&A due diligence (bundled app `datarooms`)**
> Deal teams turn a folder into a data room, invite bidders into isolated bidder groups that only see granted folders, and track views and downloads. Visitors sign in with an emailed code, accept an NDA and see watermarked page images; nothing is shared through the sharing API. Delivered as seven PRs (below). Feedback welcome on the app scope, the LibreOffice dependency for office documents and the visitor authentication model.
>
> Assisted by ClaudeCode:claude-opus-5-5

| PR | Scope | Main paths |
|---|---|---|
| 1 | Setup, foundation, US1 rooms + deal team + Files action | `appinfo/`, `lib/Db`, `lib/Migration`, `lib/Service/{Room,Member,Index,Activity,…}`, `src/{main,files-init}.ts`, room views |
| 2 | US2 bidder groups, grants, visitor sign-in, NDA, tree | `GroupService`, `GrantResolver`, `SignInService`, `VisitorMiddleware`, visitor views, `isolation.feature` |
| 3 | US3 rendering, watermarking, viewer, downloads | `lib/Service/Rendering`, `DocumentDelivery`, `PageViewer.vue`, `viewer.feature` |
| 4 | US4 *My team* for bidder leads | `TeamService`, `TeamApiController`, `MyTeam.vue`, `my-team.feature` |
| 5 | US5 ordering and index export | `IndexService::reorder`, `IndexExporter/*`, `RoomDocuments.vue` |
| 6 | US6 activity, CSV, webhooks, schedule | `ActivityApiController`, `CsvExporter`, `Webhook*`, `RoomScheduleJob`, `webhook.feature` |
| 7 | US7 admin settings + polish | `Settings/*`, `AdminSettingsController`, `AdminSettings.vue`, `openapi*.json` |

Every PR: Conventional Commits with scope `datarooms`, an `Assisted-by: ClaudeCode:claude-opus-5-5` trailer, no agent `Signed-off-by` (the contributor signs with `git commit -s`), AI-assistance disclosure in the description, and live-instance test steps. PRs 1–3 are each expected to approach several thousand lines; split further (e.g. migrations/entities separately from services) if review asks for it.
