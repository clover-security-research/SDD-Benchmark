---

description: "Task list for the Data Rooms feature (bundled app datarooms)"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but the repository rules (AGENTS.md "Tests") require tests for every logic change, and plan.md / research.md R-20 plan PHPUnit, Vitest and Behat tests per story. Test tasks therefore come before implementation in every story phase. Write them first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. The phases follow the stacked-PR split in plan.md "Delivery Plan". US8 (P3) comes last by priority. Everything US1–US7 need from it (config lexicon, defaults) is in Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Include exact file paths in descriptions

## Conventions used in this file

- App root: `apps/datarooms/` (namespace `OCA\DataRooms`). Abbreviated below as `A/`. So `A/lib/Service/RoomService.php` means `apps/datarooms/lib/Service/RoomService.php`.
- Every new file gets the SPDX header `SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors` / `SPDX-License-Identifier: AGPL-3.0-or-later` (AGENTS.md "License headers").
- After adding any PHP class, regenerate `A/composer/composer/autoload_*.php` and run `build/autoloaderchecker.sh` (AGENTS.md).
- **Data-model citations**: `data-model.md Entity.field` refers to the field row in the entity's table in [data-model.md](./data-model.md). Entity names map to its headings as follows: `Room` = "Room — datarooms_rooms", `Member` = "Deal-team member — datarooms_members", `BidderGroup` = "Bidder group — datarooms_groups", `Grant` = "Grant — datarooms_grants", `Participant` = "Participant (visitor) — datarooms_participants", `NdaAcceptance` = "NDA acceptance — datarooms_nda_accepts", `SignIn` = "Sign-in state — datarooms_signin", `RoomNode` = "Node (index entry) — datarooms_nodes", `RoomEvent` = "Room event — datarooms_events", `AppConfig` = "App configuration (IAppConfig, lexicon-declared)". Constraints are not repeated here. A task only adds a constraint when it narrows the canonical one.
- Table names follow data-model.md, which is canonical (`datarooms_nda_accepts`, not the `datarooms_nda_acceptances` used in research.md R-08).
- Deal-team API paths are relative to `/ocs/v2.php/apps/datarooms/api/v1` ([contracts/deal-team-api.md](./contracts/deal-team-api.md)). Visitor API paths are relative to `/ocs/v2.php/apps/datarooms/api/v1/visitor/{roomToken}` ([contracts/visitor-api.md](./contracts/visitor-api.md)).
- Every public identifier is a 24-character `ISecureRandom::CHAR_ALPHANUMERIC` string (research.md R-05). Internal `id` values never leave the server.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app skeleton and register it everywhere the monorepo expects bundled apps (research.md R-01)

- [X] T001 Create `A/appinfo/info.xml` with id `datarooms`, namespace `DataRooms`, `<nextcloud min-version="36" max-version="36"/>`, `<lib>imagick</lib>`, category `files`, plus placeholder sections for background-jobs, settings, activity and navigation that later tasks fill in
- [X] T002 [P] Add app icons `A/img/app.svg` and `A/img/app-dark.svg`, each with its `.license` file
- [X] T003 Create `A/lib/AppInfo/Application.php` (`App` + `IBootstrap`, `APP_ID = 'datarooms'`) with empty `register()`/`boot()` that later tasks extend
- [X] T004 [P] Add `datarooms` to `shippedApps` only, not to `defaultEnabled`, in `core/shipped.json`. This makes the app ship disabled (FR-070, US8-1)
- [X] T005 [P] Whitelist `!/apps/datarooms` in `.gitignore`, add `<directory name="apps/datarooms"/>` to `psalm.xml`, and add an `/apps/datarooms` owner line to `.github/CODEOWNERS`
- [X] T006 [P] Add `datarooms` entries `init` (`src/files-init.ts`), `main` (`src/main.ts`), `visitor` (`src/visitor.ts`) and `settings-admin` (`src/settings-admin.ts`) to `vite.config.ts`, and create these four entry files as empty stubs under `A/src/`
- [X] T007 Generate the Composer autoloader in `A/composer/` (`composer.json`, `composer/autoload_*.php`, modelled on `apps/files_reminders/composer/`) and run `build/autoloaderchecker.sh`
- [X] T008 [P] Register the Behat suite `datarooms_features`: create `build/integration/datarooms_features/` and a `DataRoomsContext` skeleton in `build/integration/features/bootstrap/DataRoomsContext.php` (enable app, create users/folders, call OCS endpoints, read Mailpit/FakeSMTP mails), wire it in `build/integration/behat.php`, and add `'datarooms_features'` to the test-suite matrix in `.github/workflows/integration-sqlite.yml`
- [X] T009 [P] Create the PHPUnit test layout `A/tests/Unit/` and `A/tests/Db/` and check that `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` picks them up. Add a Vitest example spec `A/src/services/api.spec.ts` that runs under `npm run test -- apps/datarooms`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, configuration, core entities, permission matrix, audit and event recording that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T010 [P] Table-driven test over every action key × role (admin, editor, viewer, non-member) from contracts/deal-team-api.md "Authorisation". Assert non-member → not-found, insufficient role → forbidden, and that `require()` throws before any callback runs. File: `A/tests/Unit/Service/RoomPermissionServiceTest.php`
- [X] T011 [P] DB test that the migration creates all 9 tables with the unique indexes from data-model.md and that table names fit the 27-character limit, in `A/tests/Db/MigrationTest.php`
- [X] T012 [P] DB tests for `RoomMapper` (`findByPublicId`, `findByFileId`, `findForUser`), `MemberMapper` (uniqueness of data-model.md `Member.user_id` per room) and `RoomEventMapper` insert/query, in `A/tests/Db/RoomMapperTest.php`, `A/tests/Db/MemberMapperTest.php` and `A/tests/Db/RoomEventMapperTest.php`
- [X] T013 [P] Unit test that the config lexicon declares every key with the type and default from data-model.md `AppConfig.create_groups`, `AppConfig.default_watermark_template`, `AppConfig.default_participant_limit`, `AppConfig.max_bidder_groups`, `AppConfig.code_email_sender_name` and `AppConfig.webhook_allowed_private_origins`, in `A/tests/Unit/ConfigLexiconTest.php`

### Implementation for Foundational

- [X] T014 Create the single migration `A/lib/Migration/Version1000Date20261212000000.php`. It creates all tables in data-model.md (`datarooms_rooms`, `datarooms_members`, `datarooms_groups`, `datarooms_grants`, `datarooms_participants`, `datarooms_nda_accepts`, `datarooms_signin`, `datarooms_nodes`, `datarooms_events`) with exactly the column types, lengths, nullability, unique keys and indexes given there for every `Room.*`, `Member.*`, `BidderGroup.*`, `Grant.*`, `Participant.*`, `NdaAcceptance.*`, `SignIn.*`, `RoomNode.*` and `RoomEvent.*` field
- [X] T015 [P] Create `A/lib/ConfigLexicon.php` declaring the keys data-model.md `AppConfig.create_groups`, `AppConfig.default_watermark_template`, `AppConfig.default_participant_limit`, `AppConfig.max_bidder_groups`, `AppConfig.code_email_sender_name` and `AppConfig.webhook_allowed_private_origins` (research.md R-17). Register it with `registerConfigLexicon()` in `A/lib/AppInfo/Application.php`
- [X] T016 [P] Create the `Room` entity and `RoomMapper` in `A/lib/Db/Room.php` and `A/lib/Db/RoomMapper.php`. Typed properties cover every column of data-model.md `Room`. Add constants for data-model.md `Room.state` (Draft/Open/Closed) and a helper `isEffectivelyOpen(int $now)` implementing the effective-state rule from the data-model.md Room "State transitions" (Open, before data-model.md `Room.deadline_at`, not data-model.md `Room.unavailable`). Mapper methods: `findByPublicId`, `findByFileId`, `findAllFileIds`, `findForUser(uid)` (join on members), `findDueToOpen(now)`, `findDueToClose(now)`
- [X] T017 [P] Create the `Member` entity and `MemberMapper` in `A/lib/Db/Member.php` and `A/lib/Db/MemberMapper.php`. Add role constants for data-model.md `Member.role`. Mapper methods: `findByRoomAndUser`, `findByRoom`, `countAdmins`, `findByUser`, `deleteByRoom`
- [X] T018 [P] Create the `RoomEvent` entity and `RoomEventMapper` in `A/lib/Db/RoomEvent.php` and `A/lib/Db/RoomEventMapper.php`. Add type constants for data-model.md `RoomEvent.type`. Mapper methods: `insert`, `findByRoom(filters, limit, offset)`, `deleteByRoom`
- [X] T019 Create `A/lib/Service/RoomPermissionService.php` with `require(Room, IUser, string $action): Member` and `getRole()`. It encodes the FR-060 deal-team matrix with the action keys from contracts/deal-team-api.md "Authorisation". A non-member gets `RoomNotFoundException` (→ 404, so the room's existence is not revealed) and an insufficient role gets `ForbiddenException` (→ 403) (research.md R-18; depends on T016, T017)
- [X] T020 [P] Create the exception types `A/lib/Exception/RoomNotFoundException.php`, `A/lib/Exception/ForbiddenException.php` and `A/lib/Exception/ValidationException.php` (the last carries the machine `error` code such as `not_shareable`). Add a shared trait `A/lib/Controller/ErrorResponseTrait.php` that maps them to OCS `404 {"message":"Not found"}`, `403` and `400 {"error": code}`
- [X] T021 [P] Create `A/lib/Service/AuditLogger.php`. It dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with the actor and room public id for each message listed in contracts/deal-team-api.md "Admin audit messages (FR-072)", with one method per message
- [X] T022 Create `A/lib/Service/ActivityService.php` with `record(Room, int $type, array $attrs): RoomEvent`. It persists a row for the fields in data-model.md `RoomEvent.participant_id`, `RoomEvent.group_id`, `RoomEvent.user_id`, `RoomEvent.file_id`, `RoomEvent.node_name`, `RoomEvent.page`, `RoomEvent.view_id` and `RoomEvent.duration_s`. US5 adds index numbers and US7 adds listing, activity-stream publishing and webhook dispatch (depends on T018)
- [X] T023 [P] Create `A/lib/ResponseDefinitions.php` with psalm-type stubs `DataRoomsRoom`, `DataRoomsBidderGroup`, `DataRoomsGrant`, `DataRoomsParticipant`, `DataRoomsIndexEntry` and `DataRoomsVisitorEntry`, shaped like the "Common objects" in contracts/deal-team-api.md and "Entry (visitor)" in contracts/visitor-api.md

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Open a room from an existing deal folder (Priority: P1) 🎯 MVP

**Goal**: A member of an allowed group turns a folder they may re-share into a Draft room, manages the deal team, transfers ownership and deletes the room, without copying files

**Independent Test**: As a user allowed to create rooms who holds re-share permission on a shared folder, create a room in under 2 minutes, add another account as editor, and confirm that editor sees the Draft room. No file is duplicated, and the Files sidebar shows a link share labelled *Data room: …* created by the opener (quickstart.md scenarios 2–5, 23)

### Tests for User Story 1 ⚠️

- [X] T024 [P] [US1] Unit tests for `RoomShareService`: the share is created through `IShareManager::createShare()` with `sharedBy` = actor, READ, `hideDownload`, a random undisclosed password, label and `datarooms/room` attribute. Share-manager refusals map to `not_shareable` / `link_sharing_disabled`. `replaceShare()` creates the new share before deleting the old one. `getRootFolder()` throws "unavailable" when the share or node is gone. File: `A/tests/Unit/Service/RoomShareServiceTest.php`
- [X] T025 [P] [US1] Unit tests for `RoomService` covering:
  - create: `not_a_folder`, `not_shareable`, `already_room`, `nested_room` for ancestor and descendant, `invalid_deadline`, `invalid_template`, and 403 when outside `create_groups`
  - update: changed NDA text bumps the version
  - open: `nda_missing`
  - close, and reopen with `invalid_deadline`
  - transfer: `not_admin`, `not_shareable`
  - reconnect
  - delete: removes rows from all 9 tables and the link share, and leaves the files untouched

  File: `A/tests/Unit/Service/RoomServiceTest.php`
- [X] T026 [P] [US1] Unit tests for `MemberService`: add (`unknown_user`, `already_member`), role change and removal (`last_admin`, `owner_must_be_admin`, `is_owner`), in `A/tests/Unit/Service/MemberServiceTest.php`
- [X] T027 [P] [US1] Controller tests asserting that `RoomPermissionService::require()` is called before any service call and that the error codes, statuses and payload shape match contracts/deal-team-api.md "Rooms" and "Deal team". Files: `A/tests/Unit/Controller/RoomApiControllerTest.php` and `A/tests/Unit/Controller/MemberApiControllerTest.php`
- [X] T028 [P] [US1] Unit tests for the lifecycle listeners: folder deleted or share deleted marks data-model.md `Room.unavailable` and notifies the deal team; share transferred updates data-model.md `Room.share_id`; a deleted user loses membership; a deleted owner passes ownership to the longest-standing admin. File: `A/tests/Unit/Listener/RoomLifecycleListenersTest.php`
- [X] T029 [P] [US1] Behat scenarios for US1-1 … US1-7: create on a re-shareable shared folder, refusal without re-share, nested/duplicate refusal, refusal outside the create groups, deal-team roles, transfer and delete. File: `build/integration/datarooms_features/rooms.feature`
- [X] T030 [P] [US1] Vitest spec for the *Turn into data room* action's `enabled()` logic: folder only, `Permission.SHARE`, `can_create`, not already a room. File: `A/src/files-init.spec.ts`

### Implementation for User Story 1

- [X] T031 [US1] Implement `A/lib/Service/RoomShareService.php` (research.md R-02, R-03) with `createShare(Folder, IUser, Room)`, `replaceShare(Room, IUser)`, `deleteShare(Room)` and `getRootFolder(Room): Folder` (resolves the folder through `$share->getNode()`). It stores the full share id in data-model.md `Room.share_id`
- [X] T032 [US1] Implement creation in `A/lib/Service/RoomService.php`:
  - creation right from data-model.md `AppConfig.create_groups`
  - folder resolution and nesting checks per research.md R-04, inside a transaction, against data-model.md `Room.file_id`
  - validation of data-model.md `Room.name`, `Room.deadline_at`, `Room.opens_at`, `Room.deadline_tz` (default: owner's time zone), `Room.watermark_template` (default from data-model.md `AppConfig.default_watermark_template`) and `Room.nda_text`
  - generate data-model.md `Room.public_id`, set data-model.md `Room.owner_uid` and `Room.created_by`, add the creator as admin member, then call `RoomShareService::createShare()`

  Depends on T031
- [X] T033 [US1] Add `update()`, `open()`, `close()`, `reopen()`, `transfer()`, `reconnect()` and `delete()` to `A/lib/Service/RoomService.php`:
  - state transitions per the data-model.md Room "State transitions" on `Room.state`
  - an NDA text change increments data-model.md `Room.nda_version`
  - `open` requires a non-empty data-model.md `Room.nda_text`
  - `transfer` requires an admin target and re-creates the share as the target (R-03)
  - `delete` removes the link share and every row with this room id in all 9 tables
  - each action calls `AuditLogger`
- [X] T034 [P] [US1] Implement `A/lib/Service/MemberService.php` (add/change/remove members, transfer helper) enforcing the invariants listed under data-model.md "Deal-team member" for `Member.role` and `Room.owner_uid`, with audit calls
- [X] T035 [US1] Implement `A/lib/Controller/RoomApiController.php`: `GET/POST /rooms`, `GET/PUT/DELETE /rooms/{roomId}`, `POST …/open|close|reopen|transfer|reconnect` with `#[ApiRoute]`, `#[NoAdminRequired]`, the permission check first, and the `Room` shape from contracts/deal-team-api.md, including `myRole`, `folder` and `visitorUrl`. The webhook block stays null until US7
- [X] T036 [US1] Implement `A/lib/Controller/MemberApiController.php` (`GET/POST /rooms/{roomId}/members`, `PUT/DELETE /rooms/{roomId}/members/{userId}`) per contracts/deal-team-api.md "Deal team"
- [X] T037 [P] [US1] Implement the lifecycle listeners `A/lib/Listener/NodeDeletedListener.php`, `A/lib/Listener/ShareDeletedListener.php`, `A/lib/Listener/ShareTransferredListener.php` and `A/lib/Listener/UserDeletedListener.php` (research.md R-15, R-03, data-model.md "Deal-team member" owner-deletion rule). Register them in `A/lib/AppInfo/Application.php`
- [X] T038 [P] [US1] Implement `A/lib/Notification/Notifier.php` for the "room unavailable" notification to deal-team members, registered in `A/lib/AppInfo/Application.php`
- [X] T039 [US1] Create `A/lib/BackgroundJob/RoomStateJob.php` (`TimedJob`, 300 s, time-sensitive) that opens Draft rooms whose data-model.md `Room.opens_at` has passed (FR-004). Declare it in `A/appinfo/info.xml`. US7 adds closing
- [X] T040 [P] [US1] Implement `A/lib/Listener/LoadAdditionalScriptsListener.php`. It loads the `datarooms-init` script and provides initial state `can_create` and `room_folder_ids` (contracts/deal-team-api.md "Capabilities / initial state")
- [X] T041 [P] [US1] Implement the *Turn into data room* file action plus creation dialog (name, deadline + time zone, opening date, NDA text, watermark template) in `A/src/files-init.ts` and `A/src/components/CreateRoomDialog.vue`. Show server error codes as translated messages
- [X] T042 [P] [US1] Create the API client `A/src/services/api.ts` (rooms and members first; later stories extend it) using `@nextcloud/axios` and `generateOcsUrl`
- [X] T043 [US1] Implement the deal-team app page: `A/lib/Controller/PageController.php` (`#[FrontpageRoute]` `/`), `A/templates/main.php`, `A/src/main.ts`, `A/src/views/RoomList.vue` and `A/src/views/RoomDetail.vue` (tab shell, Overview/Settings tab with open/close/reopen/transfer/reconnect/delete and an unavailable banner), and `A/src/components/DealTeamTab.vue`. Add the navigation entry in `A/appinfo/info.xml`
- [X] T044 [US1] Fill the `DataRoomsRoom` psalm type in `A/lib/ResponseDefinitions.php` and regenerate `A/openapi.json` with `composer run openapi`

**Checkpoint**: US1 is fully functional. Rooms exist and can be managed by the deal team.

---

## Phase 4: User Story 2 - Bidder groups and need-to-know grants (Priority: P1)

**Goal**: Room admins create bidder groups, set View/Download grants per folder, and preview the room as any group. A single `GrantResolver` decides visibility on every path

**Independent Test**: Create Northwind, Ostara and Helix with the US2-1 grants. *Preview as bidder group* for each shows exactly the granted folders and documents, and nothing of other groups (quickstart.md scenarios 6–7)

### Tests for User Story 2 ⚠️

- [X] T045 [P] [US2] Table-driven tests for `GrantResolver` covering:
  - nearest-ancestor wins, and a subfolder View overrides a parent Download (US2-2)
  - container ancestors are visible but not downloadable, and only their visible children are listed
  - ungranted nodes are invisible
  - nodes outside the room root and nodes of another room are invisible
  - the US2-1 Helix example

  File: `A/tests/Unit/Service/GrantResolverTest.php`
- [X] T046 [P] [US2] Unit tests for `BidderGroupService` (`group_limit_reached` at `max_bidder_groups` checked in the transaction, case-insensitive `duplicate_name`, `limit_below_count`, delete cascade to grants) and `GrantService` (set/replace/remove, node outside room → not found), in `A/tests/Unit/Service/BidderGroupServiceTest.php` and `A/tests/Unit/Service/GrantServiceTest.php`
- [X] T047 [P] [US2] DB tests for `BidderGroupMapper`, `GrantMapper` and `RoomNodeMapper` (lazy `getOrCreate` and uniqueness per room) in `A/tests/Db/BidderGroupMapperTest.php`, `A/tests/Db/GrantMapperTest.php` and `A/tests/Db/RoomNodeMapperTest.php`
- [X] T048 [P] [US2] Controller tests for groups, grants and the tree. `asGroup` requires `preview_as_group` (admin only), and payloads expose only public ids. Files: `A/tests/Unit/Controller/BidderGroupApiControllerTest.php` and `A/tests/Unit/Controller/IndexApiControllerTreeTest.php`
- [X] T049 [P] [US2] Behat scenarios for US2-1 … US2-4 through the deal-team API including `tree?asGroup=`, in `build/integration/datarooms_features/grants.feature`

### Implementation for User Story 2

- [X] T050 [P] [US2] Create the `BidderGroup` entity and mapper in `A/lib/Db/BidderGroup.php` and `A/lib/Db/BidderGroupMapper.php`, covering data-model.md `BidderGroup.public_id`, `BidderGroup.name` and `BidderGroup.participant_limit`, with `findByPublicId(room, publicId)`, `findByRoom`, `countByRoom` and `existsByName` (case-insensitive)
- [X] T051 [P] [US2] Create the `Grant` entity and mapper in `A/lib/Db/Grant.php` and `A/lib/Db/GrantMapper.php`, covering data-model.md `Grant.level` and `Grant.file_id` (unique per group), with `findMapForGroup(groupId): array<fileId, level>`, `findByRoom` and `deleteByGroup`
- [X] T052 [P] [US2] Create the `RoomNode` entity and mapper in `A/lib/Db/RoomNode.php` and `A/lib/Db/RoomNodeMapper.php`, covering data-model.md `RoomNode.public_id` and `RoomNode.sort_order`, with `getOrCreate(roomId, fileId)`, `findByPublicId(roomId, publicId)` and `findByFileIds`
- [X] T053 [US2] Implement `A/lib/Service/RoomNodeService.php`. It maps a node public id to a `Node` inside the room root via `getFirstNodeById` (containment proof) and back, assigning public ids lazily. Unknown ids and ids from other rooms throw `RoomNotFoundException` (depends on T031, T052)
- [X] T054 [US2] Implement `A/lib/Service/GrantResolver.php` per data-model.md "Effective access for group G on node N" and research.md R-09. It provides `forGroup(Room, BidderGroup): GroupAccess` (grant map loaded once per request) with `level(Node): VIEW|DOWNLOAD|CONTAINER|null`, `isVisible(Node)` and `visibleChildren(Folder)`, and is the only place visibility is decided (depends on T051, T053)
- [X] T055 [US2] Implement `A/lib/Service/BidderGroupService.php` (create with data-model.md `BidderGroup.participant_limit` defaulting from data-model.md `AppConfig.default_participant_limit`, and the room limit from data-model.md `AppConfig.max_bidder_groups`; rename; delete cascading grants) and `A/lib/Service/GrantService.php` (set/remove a grant with data-model.md `Grant.level`, checking data-model.md `Grant.file_id` lies in the room root). Both call `AuditLogger`
- [X] T056 [US2] Implement `A/lib/Controller/BidderGroupApiController.php` (`GET/POST/PUT/DELETE /rooms/{roomId}/groups…`, `GET/PUT /rooms/{roomId}/grants`) per contracts/deal-team-api.md "Bidder groups and grants"
- [X] T057 [US2] Implement `GET /rooms/{roomId}/tree?parent=&asGroup=` in `A/lib/Controller/IndexApiController.php`. Without `asGroup` it lists all children for the deal team. With `asGroup` it lists exactly the `GrantResolver`-visible children (FR-014). Index endpoints follow in US5
- [X] T058 [P] [US2] Implement the frontend `A/src/components/BidderGroupsTab.vue` (groups CRUD + folder tree × group grant matrix with View/Download/none) and `A/src/views/PreviewAsGroup.vue` (room home rendered from `tree?asGroup=`), and extend `A/src/services/api.ts`
- [X] T059 [US2] Fill the `DataRoomsBidderGroup` and `DataRoomsGrant` psalm types in `A/lib/ResponseDefinitions.php` and regenerate `A/openapi.json`

**Checkpoint**: US1 + US2 work. Grant decisions are centralised and can be previewed.

---

## Phase 5: User Story 3 - Visitor sign-in with email code and NDA (Priority: P1)

**Goal**: The deal team invites visitors into bidder groups. Visitors sign in with a 6-digit email code, accept the NDA and reach a room home showing only their group's folders. Every visitor request is re-validated by a fail-closed middleware

**Independent Test**: Invite an address, complete sign-in and NDA acceptance, and confirm access. An uninvited address gets an identical *Check your inbox* response and no email (quickstart.md scenarios 8–10, 21)

### Tests for User Story 3 ⚠️

- [X] T060 [P] [US3] Unit tests for `SignInService` covering:
  - codes are 6 digits, stored only hashed, valid for 10 minutes and single use
  - a new code invalidates the previous one
  - after 5 failures in the window even a correct code is refused for 15 minutes
  - failure counting is identical for uninvited addresses
  - removed participants and non-Open rooms never get a session

  File: `A/tests/Unit/Service/SignInServiceTest.php`
- [X] T061 [P] [US3] Unit tests for `VisitorContextMiddleware` covering each failure case → uniform response:
  - unknown, Draft or unavailable room → 404
  - Closed room or deadline passed → 410
  - no session, session older than 12 h, removed participant or deleted group → 401 and session key cleared
  - NDA version missing → 403 with `ndaVersion`
  - a public controller method without `#[VisitorRoute]` fails closed
  - a session for room A gives nothing in room B

  File: `A/tests/Unit/Middleware/VisitorContextMiddlewareTest.php`
- [X] T062 [P] [US3] Controller tests that `POST /signin/code` returns a byte-identical body and status for invited, uninvited, removed and non-Open inputs and does only constant work (normalise, hash, rate-limit, enqueue), and that `POST /signin/verify` returns the same 401 for every failure kind and calls `throttle()`. File: `A/tests/Unit/Controller/VisitorSignInApiControllerTest.php`
- [X] T063 [P] [US3] Unit tests for `ParticipantService` deal-team operations (`invalid_email`, `participant_limit_reached` checked in the transaction, `email_in_other_group`, re-invite reactivates a removed row, remove, resend) and for `NdaService` (accept only the current version; acceptance is stored with its email). Files: `A/tests/Unit/Service/ParticipantServiceTest.php` and `A/tests/Unit/Service/NdaServiceTest.php`
- [X] T064 [P] [US3] Unit tests for `VisitorRoomApiController`: `home`, `tree` and `search` return only the visitor's group's visible entries, a hidden parent and a random id give byte-identical 404s, and payloads contain no other group's data (FR-015, FR-016). File: `A/tests/Unit/Controller/VisitorRoomApiControllerTest.php`
- [X] T065 [P] [US3] Behat scenarios for US3-1 … US3-7 plus the "participant removed / group deleted mid-session" edge case, using the mail catcher, in `build/integration/datarooms_features/signin.feature`
- [X] T066 [P] [US3] Vitest specs for the visitor sign-in/NDA flow state machine (email → check inbox → code → NDA → home; 401 → back to sign-in; 410 → closed page) in `A/src/visitor/stores/session.spec.ts`

### Implementation for User Story 3

- [X] T067 [P] [US3] Create the `Participant` entity and mapper in `A/lib/Db/Participant.php` and `A/lib/Db/ParticipantMapper.php`, covering data-model.md `Participant.public_id`, `Participant.email` (unique per room), `Participant.role`, `Participant.status`, `Participant.invited_by_type` and `Participant.invited_by`, with `findByEmail(room, email)`, `findByPublicId(room, id)`, `findByGroup`, `countActiveByGroup` and `markRemovedByGroup`
- [X] T068 [P] [US3] Create the `NdaAcceptance` entity and mapper in `A/lib/Db/NdaAcceptance.php` and `A/lib/Db/NdaAcceptanceMapper.php`, covering data-model.md `NdaAcceptance.nda_version` (unique per participant) and `NdaAcceptance.email`
- [X] T069 [P] [US3] Create the `SignIn` entity and mapper in `A/lib/Db/SignIn.php` and `A/lib/Db/SignInMapper.php`, covering data-model.md `SignIn.email_hash`, `SignIn.code_hash`, `SignIn.code_expires_at`, `SignIn.failed_count`, `SignIn.window_started_at` and `SignIn.locked_until`
- [X] T070 [US3] Implement `A/lib/Service/InvitationMailer.php` (`IMailer::createEMailTemplate()`, sender name from data-model.md `AppConfig.code_email_sender_name`). It sends the invitation (room name, inviter display, *Join room* link to `/apps/datarooms/r/{roomToken}`) and the code email (6-digit code, 10-minute validity). Neither mentions other groups (contracts/visitor-api.md "Invitation and code emails")
- [X] T071 [US3] Implement `A/lib/Service/ParticipantService.php` for deal-team operations: invite, change role/group, remove, resend. It normalises and validates data-model.md `Participant.email`, enforces data-model.md `BidderGroup.participant_limit` against active participants in the inviting transaction, enforces one group per address per room, reactivates removed rows, sends the invitation and calls `AuditLogger` (depends on T067, T070)
- [X] T072 [US3] Extend `BidderGroupService::delete()` in `A/lib/Service/BidderGroupService.php` so participants of the deleted group are set to removed per data-model.md `Participant.status` (rows kept for attribution)
- [X] T073 [US3] Implement `A/lib/Controller/ParticipantApiController.php` (`GET/POST /rooms/{roomId}/participants`, `PUT/DELETE …/{participantId}`, `POST …/resend`) per contracts/deal-team-api.md "Participants"
- [X] T074 [P] [US3] Create the attribute `A/lib/Attribute/VisitorRoute.php` (`requireNda: bool`) and `A/lib/Service/VisitorSession.php` (per-room `ISession` key `datarooms.visitor.<roomPublicId>` → `{participantId, signedInAt}`; start with session-id regeneration; clear)
- [X] T075 [US3] Implement `A/lib/Middleware/VisitorContextMiddleware.php` per research.md R-06 and contracts/visitor-api.md "Uniform responses". It runs before every visitor controller method, checks the effective room state via `Room::isEffectivelyOpen()`, participant status, group existence, the 12 h session age and the current NDA version from data-model.md `Room.nda_version`, and exposes a `VisitorContext` (room, participant, group, `GroupAccess`). Public controllers in the app that lack the attribute fail closed. Register it in `A/lib/AppInfo/Application.php` (depends on T054, T067, T068, T074)
- [X] T076 [US3] Implement `A/lib/Service/SignInService.php` per research.md R-07, keyed by data-model.md `SignIn.email_hash`. It issues codes into data-model.md `SignIn.code_hash` / `SignIn.code_expires_at`, verifies with the lockout rules on `SignIn.failed_count` / `SignIn.window_started_at` / `SignIn.locked_until`, updates data-model.md `Participant.last_signin_at`, and records a `signin` event via `ActivityService`
- [X] T077 [US3] Implement `A/lib/BackgroundJob/SendSignInCodeJob.php` (`QueuedJob`). It looks up the active participant of an Open room, issues the code and mails it. Any other input is discarded silently
- [X] T078 [US3] Implement `A/lib/Controller/VisitorSignInApiController.php` (`POST /signin/code`, `POST /signin/verify`, `POST /signout`) with `#[PublicPage]`, `#[BruteForceProtection(action: 'datarooms_signin')]`, `#[AnonRateLimit(limit: 10, period: 600)]` and a per-address `ILimiter` bucket on the email hash. The code endpoint always returns `200 {"status":"check_inbox"}` after enqueueing
- [X] T079 [US3] Implement `A/lib/Service/NdaService.php` (current text and version, accept for the current version, record an `nda_accepted` event) and `A/lib/Controller/VisitorRoomApiController.php` (`GET /nda`, `POST /nda/accept`, `GET /home`, `GET /tree`, `GET /search`). The last three use `#[VisitorRoute(requireNda: true)]` and `GrantResolver`, and return the visitor `Entry` shape without numbers (US5 adds them)
- [X] T080 [P] [US3] Implement `A/lib/BackgroundJob/CleanupJob.php` (`TimedJob`, daily). It deletes `datarooms_signin` rows inactive for 24 h per data-model.md `SignIn.updated_at` and purges `datarooms_nodes` rows whose file left the room. Declare it in `A/appinfo/info.xml`
- [X] T081 [US3] Implement the visitor page `A/lib/Controller/VisitorPageController.php` (`GET /r/{roomToken}`, `#[PublicPage]`, guest layout; initial state `{roomToken, roomName, deadline, deadlineTimeZone, signedIn, ndaRequired}` with the room name only for Open rooms) and `A/templates/visitor.php`
- [X] T082 [P] [US3] Implement the visitor SPA shell and views: `A/src/visitor.ts`, `A/src/visitor/stores/session.ts`, `A/src/visitor/services/visitorApi.ts`, `A/src/visitor/views/SignIn.vue`, `A/src/visitor/views/Nda.vue`, `A/src/visitor/views/RoomHome.vue` (granted folders, deadline in the room time zone), `A/src/visitor/views/RoomClosed.vue` and `A/src/visitor/views/RoomNotAvailable.vue`
- [X] T083 [P] [US3] Implement the deal-team `A/src/components/ParticipantsTab.vue` (all groups: group, role, inviter, NDA status, last sign-in; invite/change/remove/resend) and extend `A/src/services/api.ts`
- [X] T084 [US3] Fill the `DataRoomsParticipant` and `DataRoomsVisitorEntry` psalm types in `A/lib/ResponseDefinitions.php` and regenerate `A/openapi.json`

**Checkpoint**: US1–US3 work. Visitors can sign in and browse their granted tree.

---

## Phase 6: User Story 4 - Watermarked reading and downloading (Priority: P1)

**Goal**: Documents open as server-rendered page images carrying a per-request personal watermark. Under Download grants, PDF/Office documents download as watermarked raster PDFs. No path yields an original or un-watermarked copy under a View grant

**Independent Test**: Two visitors from different groups open the same 300-page PDF. Each sees only their own watermark and the first page shows in under 2 s. A View-grant visitor cannot obtain the file through the viewer, `/s/<token>`, public WebDAV, public preview or zip download (quickstart.md scenarios 11–14)

### Tests for User Story 4 ⚠️

- [X] T085 [P] [US4] Unit tests for `Watermarker`:
  - substitutes `{email}`, `{group}`, `{datetime}` (room time zone) and `{room}` from the requesting identity only
  - deal-team identity uses the account display name/email
  - output differs per requester for the same base image
  - nothing watermarked is ever written to the cache

  File: `A/tests/Unit/Service/Render/WatermarkerTest.php`
- [X] T086 [P] [US4] Unit tests for `PageCache` and `DocumentRenderer`:
  - cache keys use file id + etag + width, so a new etag never reuses old pages
  - rendering happens under a lock
  - a rendering failure raises a per-page error with no fallback image
  - Office conversion is used only when an `IConversionManager` provider exists, otherwise the file is unsupported

  Files: `A/tests/Unit/Service/Render/PageCacheTest.php` and `A/tests/Unit/Service/Render/DocumentRendererTest.php`
- [X] T087 [P] [US4] Unit test for `WatermarkedPdfBuilder`: every page of the output carries the downloader's watermark and the result is a raster PDF. File: `A/tests/Unit/Service/Render/WatermarkedPdfBuilderTest.php`
- [X] T088 [P] [US4] Controller tests for `VisitorDocumentController`:
  - authorisation via `GrantResolver` happens before any renderer call
  - invisible, foreign and non-existent nodes give byte-identical 404s
  - `download` under a View grant → 404
  - original bytes are served only for unconvertible types under a Download grant
  - headers are `Cache-Control: private, no-store` and `Content-Disposition: inline`
  - the beacon caps the duration

  File: `A/tests/Unit/Controller/VisitorDocumentControllerTest.php`
- [X] T089 [P] [US4] Controller tests for `DealTeamFileController` (`room.read_documents` / `room.download` checked first; pages watermarked with the account identity, FR-046) in `A/tests/Unit/Controller/DealTeamFileControllerTest.php`
- [X] T090 [P] [US4] Behat access-path scenarios for US4-3 and SC-003. Under a View grant, `…/download`, `/s/<token>`, `public.php/dav/files/<token>/…`, `/apps/files_sharing/publicpreview/<token>` and the zip download all refuse. Helix requesting an Ostara node page gets a byte-identical 404. File: `build/integration/datarooms_features/access_paths.feature`
- [X] T091 [P] [US4] Vitest spec for viewer hardening (FR-044): text selection disabled, Ctrl/Cmd+P intercepted, context menu and drag prevented, next-page prefetch. File: `A/src/visitor/components/DocumentViewer.spec.ts`

### Implementation for User Story 4

- [X] T092 [P] [US4] Implement `A/lib/Service/Render/PageCache.php`. It stores un-watermarked PNG pages and converted PDFs in `IAppData` at `render/<fileId>-<etag>/<width>/<page>.png` and `pdf/<fileId>-<etag>.pdf` (data-model.md "Render cache"), and is never reachable over HTTP
- [X] T093 [US4] Implement `A/lib/Service/Render/DocumentRenderer.php` (research.md R-10). It provides `meta(File)` (page count, renderable, mimetype) and `basePage(File, page, width ∈ {1024,1600})` using Imagick for PDF and images and `IConversionManager` for Office, rendering under an `ILockingProvider` lock with failures logged (depends on T092)
- [X] T094 [P] [US4] Implement `A/lib/Service/Render/Watermarker.php`. It renders a diagonal, semi-transparent text watermark from data-model.md `Room.watermark_template` for a given identity and timezone (data-model.md `Room.deadline_tz`), composited per request and encoded WebP (JPEG fallback)
- [X] T095 [US4] Implement `A/lib/Service/Render/WatermarkedPdfBuilder.php` (research.md R-11). It streams a raster PDF from the 1600 px base pages, watermarked per page for the downloader, and raises the time limit (depends on T093, T094)
- [X] T096 [US4] Implement `A/lib/Controller/VisitorDocumentController.php` with `#[PublicPage]` and `#[VisitorRoute(requireNda: true)]`, per contracts/visitor-api.md "Documents":
  - `GET /r/{roomToken}/doc/{nodeId}/meta`: opens a view (data-model.md `RoomEvent.view_id`) and records `document_viewed`
  - `GET …/page/{n}`: records `page_viewed`
  - `POST …/views/{viewId}/beacon`: capped data-model.md `RoomEvent.duration_s`
  - `GET …/download`: records `document_downloaded`; watermarked PDF for PDF/Office/images, original otherwise, 404 under View
- [X] T097 [US4] Implement document endpoints in `A/lib/Controller/DealTeamFileController.php` (`GET /rooms/{roomId}/doc/{nodeId}/meta|page/{n}|download`) with the permission check first and the account-identity watermark. Record deal-team viewer usage with data-model.md `RoomEvent.user_id` (A-15)
- [X] T098 [P] [US4] Implement `A/lib/BackgroundJob/PrerenderJob.php` (first 3 pages) and `A/lib/Listener/NodeWrittenListener.php`, which queues pre-rendering for files inside Open rooms. Also queue pre-rendering from `RoomService::open()` in `A/lib/Service/RoomService.php`
- [X] T099 [P] [US4] Implement `A/lib/BackgroundJob/CleanupRenderCacheJob.php`. It removes cache entries of deleted files and rooms and of old etags. Declare it in `A/appinfo/info.xml`
- [X] T100 [P] [US4] Implement `A/lib/SetupChecks/RenderingAvailable.php` (Imagick loaded, ImageMagick PDF policy, Ghostscript present) and register it in `A/lib/AppInfo/Application.php`
- [X] T101 [P] [US4] Implement the viewer components:
  - `A/src/visitor/components/DocumentViewer.vue`: page images, per-page error state, hardening CSS (`user-select:none`, `@media print`), visibility-based beacon
  - `A/src/visitor/components/FileCard.vue`: unsupported types, with download only when `canDownload`
  - deal-team reuse in `A/src/components/DealTeamViewer.vue`

**Checkpoint**: All P1 stories (US1–US4) work. This is the minimum shippable data room.

---

## Phase 7: User Story 5 - Room index (Priority: P2)

**Goal**: Positional index numbers (e.g. *4.2.7*), editor reordering, deal-team full index and visitor group-renumbered index, downloadable as PDF and XLSX

**Independent Test**: Reorder two documents as an editor and the numbers update. A visitor's index download lists exactly their group's items with contiguous numbers matching the room view (quickstart.md scenario 15)

### Tests for User Story 5 ⚠️

- [X] T102 [P] [US5] Unit tests for `IndexService` covering:
  - positional numbering (US5-1)
  - manual order via data-model.md `RoomNode.sort_order` with unordered items after it in natural name order
  - reorder bumps data-model.md `Room.order_revision`
  - the cache key changes with root etag or revision
  - group view renumbered over visible siblings with no gaps (US5-3, A-7)
  - deal-team view complete (US5-4)

  File: `A/tests/Unit/Service/IndexServiceTest.php`
- [X] T103 [P] [US5] Unit tests for `XlsxWriter` (valid SpreadsheetML zip, inline strings, cells safe against formula injection) and `PdfWriter` (one row per entry with number, path, size and upload date), in `A/tests/Unit/Service/IndexExporter/XlsxWriterTest.php` and `A/tests/Unit/Service/IndexExporter/PdfWriterTest.php`
- [X] T104 [P] [US5] Controller tests: `PUT /index/order` allowed for admin and editor and refused for viewer; `asGroup` admin only; visitor `GET /index` and index files contain only granted entries. Files: `A/tests/Unit/Controller/IndexApiControllerTest.php` and `A/tests/Unit/Controller/VisitorIndexTest.php`
- [X] T105 [P] [US5] Behat scenarios for US5-1 … US5-4 in `build/integration/datarooms_features/index.feature`

### Implementation for User Story 5

- [X] T106 [US5] Implement `A/lib/Service/IndexService.php` (research.md R-12):
  - `fullIndex(Room)` cached in `ICacheFactory::createDistributed('datarooms')` under `index/<room>/<root etag>/<order_revision>` (data-model.md `Room.order_revision`)
  - `groupIndex(Room, GroupAccess)` renumbered over visible siblings
  - `reorder(Room, parentNode, orderedNodeIds)` writing data-model.md `RoomNode.sort_order`
  - `numbersFor(Room, Node, ?GroupAccess)`
- [X] T107 [P] [US5] Implement `A/lib/Service/IndexExporter/XlsxWriter.php` (`ZipArchive` + `XMLWriter`, columns number/path/size/upload date) and `A/lib/Service/IndexExporter/PdfWriter.php` (Imagick text drawing with `core/fonts/NotoSans-Regular.ttf`, paginated)
- [X] T108 [US5] Add `GET /rooms/{roomId}/index?asGroup=` (`number` = group number with `groupNumber` echoed under `asGroup`) and `PUT /rooms/{roomId}/index/order` (`index.reorder`) to `A/lib/Controller/IndexApiController.php`, and add numbers to the `tree` response
- [X] T109 [US5] Add `GET /rooms/{roomId}/index.{pdf|xlsx}` to `A/lib/Controller/DealTeamFileController.php` and `GET /r/{roomToken}/index.{pdf|xlsx}` to `A/lib/Controller/VisitorDocumentController.php`. The visitor version is group-filtered and group-numbered and records an `index_downloaded` event
- [X] T110 [US5] Add `GET /index` to `A/lib/Controller/VisitorRoomApiController.php` and fill `number` in visitor `Entry` results of `home`, `tree` and `search` from `IndexService::groupIndex`
- [X] T111 [US5] Extend `ActivityService::record()` in `A/lib/Service/ActivityService.php` to capture data-model.md `RoomEvent.index_full` and `RoomEvent.index_group` at event time for document events
- [X] T112 [P] [US5] Implement `A/src/components/IndexTab.vue` (numbered tree, drag-and-drop reorder for admin/editor, PDF/XLSX download) and `A/src/visitor/views/RoomIndex.vue` plus index download buttons in the visitor room header in `A/src/visitor/views/RoomHome.vue`
- [X] T113 [US5] Fill the `DataRoomsIndexEntry` psalm type in `A/lib/ResponseDefinitions.php` and regenerate `A/openapi.json`

**Checkpoint**: US5 works. Documents can be cited by number everywhere.

---

## Phase 8: User Story 6 - Bidder self-service team (*My team*) (Priority: P2)

**Goal**: Bidder leads invite, promote/demote and remove people in their own group only. The group is always derived from the session participant

**Independent Test**: As a lead, invite three people and promote one; they can sign in. The lead cannot see or affect any other group, and a member cannot manage anyone (quickstart.md scenario 16)

### Tests for User Story 6 ⚠️

- [X] T114 [P] [US6] Unit tests for `TeamService` covering:
  - the target group always comes from the lead's participant (a client group value is ignored)
  - an address in any group of the room → generic `cannot_invite`
  - another group's or an unknown participant id → identical not-found
  - `participant_limit_reached`
  - a lead can remove the last lead, including themselves
  - the inviter is recorded as a participant

  File: `A/tests/Unit/Service/TeamServiceTest.php`
- [X] T115 [P] [US6] Controller tests: a member gets `403 {"message":"Not allowed"}` on every write, the list is own-group only, and no endpoint accepts a group id. File: `A/tests/Unit/Controller/VisitorTeamApiControllerTest.php`
- [X] T116 [P] [US6] Behat scenarios for US6-1 … US6-6 including identifier tampering across groups, in `build/integration/datarooms_features/team.feature`

### Implementation for User Story 6

- [X] T117 [US6] Implement `A/lib/Service/TeamService.php`. It provides list, invite, change role and remove, scoped to `VisitorContext->group`. It reuses `ParticipantService`'s normalisation, limit and reactivation logic, narrowed to the lead's own group, and records data-model.md `Participant.invited_by_type` = participant and `Participant.invited_by` = the lead's public id, with audit calls (actor = participant public id)
- [X] T118 [US6] Add the lead variant of the invitation (inviter shown as the lead's email, identical layout) to `A/lib/Service/InvitationMailer.php`
- [X] T119 [US6] Implement `A/lib/Controller/VisitorTeamApiController.php` (`GET/POST /team`, `PUT/DELETE /team/{participantId}`) with `#[PublicPage]` and `#[VisitorRoute(requireNda: true)]`, the role check for writes, and the response shape from contracts/visitor-api.md "My team"
- [X] T120 [P] [US6] Implement `A/src/visitor/views/MyTeam.vue` (read-only list for members; invite/promote/demote/remove for leads) and extend `A/src/visitor/services/visitorApi.ts`
- [X] T121 [US6] Show "invited by" with a participant inviter (lead email) in `A/src/components/ParticipantsTab.vue` and the `invitedBy` object in `A/lib/Controller/ParticipantApiController.php` (FR-033, US6-6)

**Checkpoint**: US6 works. Bidders manage their own teams without deal-team involvement.

---

## Phase 9: User Story 7 - Activity, CRM webhook and closing (Priority: P2)

**Goal**: The deal team sees and exports activity, events reach a signed per-room webhook with SSRF protection, and rooms close automatically at the deadline

**Independent Test**: Generate sign-in, view and download events. They appear in Activity and the CSV export and arrive at the webhook with a valid signature, and visitors see no activity. After the deadline every visitor path is closed within 5 minutes (quickstart.md scenarios 17–20)

### Tests for User Story 7 ⚠️

- [X] T122 [P] [US7] Unit tests for `ActivityService` listing (filters by group, participant, type and since; pagination; group/participant public ids and names) and activity-stream publishing to deal-team members only, in `A/tests/Unit/Service/ActivityServiceTest.php`
- [X] T123 [P] [US7] Unit test for `CsvExporter`: cells starting with `=`, `+`, `-`, `@`, tab or CR are prefixed with `'`, and output is streamed. File: `A/tests/Unit/Service/CsvExporterTest.php`
- [X] T124 [P] [US7] Unit tests for `WebhookDestinationValidator`: only http/https, no userinfo, `IRemoteHostValidator` refusal for local, loopback, link-local and private hosts, and exact-origin allowlist match from data-model.md `AppConfig.webhook_allowed_private_origins`. File: `A/tests/Unit/Service/WebhookDestinationValidatorTest.php`
- [X] T125 [P] [US7] Unit tests for `WebhookService` covering:
  - the payload validates against the JSON Schema in contracts/webhook-event.md for every event type
  - headers `X-Datarooms-Event`, `X-Datarooms-Delivery` (stable across retries), `X-Datarooms-Timestamp` and `X-Datarooms-Signature` = HMAC-SHA256 of `<ts>.<body>` (only when a secret is set)
  - `allow_redirects=false`, and a 3xx counts as failure
  - `nextcloud.allow_local_address` is true only for allowlisted origins
  - the test send returns `{success,statusCode}` only

  File: `A/tests/Unit/Service/WebhookServiceTest.php`
- [X] T126 [P] [US7] Unit tests for `WebhookDeliveryJob` (retries at +5, +10, +15 min via `scheduleAfter`, drop after the 4th failure, last status stored) and the `RoomStateJob` closing branch (persists Closed, records `room_closed`, triggers the webhook), in `A/tests/Unit/BackgroundJob/WebhookDeliveryJobTest.php` and `A/tests/Unit/BackgroundJob/RoomStateJobTest.php`
- [X] T127 [P] [US7] Controller tests: activity is readable by all deal-team roles and by no visitor route; webhook endpoints are admin only; the secret is never returned (`hasSecret` only); `invalid_url` / `destination_not_allowed`. Files: `A/tests/Unit/Controller/ActivityApiControllerTest.php` and `A/tests/Unit/Controller/WebhookApiControllerTest.php`
- [X] T128 [P] [US7] Behat scenarios for US7-1, US7-2, US7-5, US7-6 and US7-7: activity, CSV, private-destination refusal, deadline closing on every visitor path and reopen. File: `build/integration/datarooms_features/activity_webhook_closing.feature`

### Implementation for User Story 7

- [X] T129 [US7] Extend `A/lib/Service/ActivityService.php` with `list(Room, filters)`, publishing through `OCP\Activity\IManager` to deal-team members only (FR-073), and enqueueing `WebhookDeliveryJob` for webhook-relevant event types when data-model.md `Room.webhook_url` is set
- [X] T130 [P] [US7] Implement `A/lib/Activity/Provider.php` and `A/lib/Activity/Setting.php` and declare them in `A/appinfo/info.xml`
- [X] T131 [P] [US7] Implement `A/lib/Service/CsvExporter.php` (streamed, formula-injection-safe)
- [X] T132 [US7] Implement `A/lib/Controller/ActivityApiController.php` (`GET /rooms/{roomId}/activity`) and `GET /rooms/{roomId}/activity.csv` in `A/lib/Controller/DealTeamFileController.php`, per contracts/deal-team-api.md "Activity"
- [X] T133 [P] [US7] Implement `A/lib/Service/WebhookDestinationValidator.php` (research.md R-14) using data-model.md `AppConfig.webhook_allowed_private_origins` and `IRemoteHostValidator`
- [X] T134 [US7] Implement `A/lib/Service/WebhookService.php`:
  - builds the payload from `RoomEvent`, using data-model.md `RoomEvent.index_full` / `RoomEvent.index_group` for `indexNumber` / `groupIndexNumber`
  - decrypts data-model.md `Room.webhook_secret` with `ICrypto` and signs the request
  - sends via `IClientService` with a 10 s timeout and no redirects
  - stores data-model.md `Room.webhook_last_status` (0 = network error) and `Room.webhook_last_at`
  - provides `sendTest()` (depends on T133)
- [X] T135 [US7] Implement `A/lib/BackgroundJob/WebhookDeliveryJob.php` (`QueuedJob`, argument `{room_id, event_id, attempt}` per data-model.md "Webhook delivery") with the retry schedule from contracts/webhook-event.md
- [X] T136 [US7] Implement `A/lib/Controller/WebhookApiController.php` (`PUT /rooms/{roomId}/webhook`, where an omitted secret means unchanged and the secret is stored encrypted in data-model.md `Room.webhook_secret`; `POST …/webhook/test`) with validation of data-model.md `Room.webhook_url` on save and test and an audit call on URL change. Fill the `webhook` block of the `Room` response in `A/lib/Controller/RoomApiController.php`
- [X] T137 [US7] Extend `A/lib/BackgroundJob/RoomStateJob.php` to close Open rooms past data-model.md `Room.deadline_at` (persist state, record `room_closed`, dispatch the webhook, audit). Make `RoomService::close()` in `A/lib/Service/RoomService.php` record and dispatch the same way
- [X] T138 [P] [US7] Implement `A/src/components/ActivityTab.vue` (filters by group, visitor and type; group and full index numbers; CSV export) and `A/src/components/IntegrationsTab.vue` (URL, write-only secret field, *Send test event* showing success + status code only, last delivery status), and extend `A/src/services/api.ts`
- [X] T139 [US7] Regenerate `A/openapi.json` for the activity and webhook endpoints

**Checkpoint**: US7 works. The deal team can track activity, the CRM gets events, and rooms close on time.

---

## Phase 10: User Story 8 - Instance administration (Priority: P3)

**Goal**: The instance admin (or delegated admin) configures creation groups, defaults, limits, sender name and allowed private webhook origins under Administration → Data rooms. Every change is audited

**Independent Test**: Restrict creation to `corpdev` and change the limits. They are enforced and recorded in `data/audit.log`. The app is disabled after installation (quickstart.md scenario 1)

### Tests for User Story 8 ⚠️

- [X] T140 [P] [US8] Controller tests for `AdminSettingsApiController`:
  - validation: limits ≥ 1, template contains `{email}`, origins are `http(s)://host[:port]` without path
  - `allowLocalRemoteServers` is read-only
  - one `CriticalActionPerformedEvent` per change
  - `#[AuthorizedAdminSetting]` lets delegated admins through and refuses other users

  File: `A/tests/Unit/Controller/AdminSettingsApiControllerTest.php`
- [X] T141 [P] [US8] Behat scenarios: the app is listed as disabled after install (US8-1); settings changes are enforced for room creation, group limit and participant limit (US8-2). File: `build/integration/datarooms_features/admin.feature`

### Implementation for User Story 8

- [X] T142 [P] [US8] Implement `A/lib/Settings/AdminSection.php` (`IIconSection` *Data rooms*) and `A/lib/Settings/Admin.php` (`IDelegatedSettings`, initial state from the lexicon keys), and declare both in `A/appinfo/info.xml`
- [X] T143 [US8] Implement `A/lib/Controller/AdminSettingsApiController.php` (`GET|PUT /admin/settings`). It reads and writes data-model.md `AppConfig.create_groups`, `AppConfig.default_watermark_template`, `AppConfig.default_participant_limit`, `AppConfig.max_bidder_groups`, `AppConfig.code_email_sender_name` and `AppConfig.webhook_allowed_private_origins`, using the validation in contracts/deal-team-api.md "Instance administration", reports system config `allow_local_remote_servers` read-only, and calls `AuditLogger`
- [X] T144 [P] [US8] Implement the admin settings UI `A/templates/settings-admin.php`, `A/src/settings-admin.ts` and `A/src/views/AdminSettings.vue` (group picker, defaults, limits, sender name, origin list, warning when `allow_local_remote_servers` is set)
- [X] T145 [US8] Regenerate `A/openapi.json` for the admin settings endpoint

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Quality gates and validation across stories

- [X] T146 [P] Run `composer run openapi` and confirm `git diff --exit-code apps/datarooms/openapi.json`. Add `A/openapi.json.license`
- [X] T147 [P] Run `build/autoloaderchecker.sh` and regenerate `A/composer/composer/autoload_classmap.php` / `autoload_static.php` if anything is missing
- [X] T148 [P] Run psalm (`composer run psalm -- apps/datarooms`), `composer run cs:check` and `npm run lint` / `npm run stylelint` for `apps/datarooms`, and fix every finding in `apps/datarooms/`
- [X] T149 [P] Check that every new file under `apps/datarooms/` and `build/integration/datarooms_features/` has an SPDX header (or a `.license` file for SVG/JSON) with `reuse lint`, and that no hand-written files exist in `A/l10n/` (Transifex-managed)
- [X] T150 Cross-path security review against SC-003/SC-004/FR-016. Check that every `#[PublicPage]` method in `A/lib/Controller/` carries `#[VisitorRoute]`, and that no response, error or identifier exposes internal ids, other groups' names or counts. Add a regression test in `A/tests/Unit/Middleware/VisitorRouteCoverageTest.php` that reflects over all controllers
- [X] T151 Performance check for SC-002 (first page < 2 s p95 with 40 concurrent visitors from different groups on a 300-page PDF). Tune DPI per width bucket, lock granularity and prerender count in `A/lib/Service/Render/DocumentRenderer.php` as needed
- [X] T152 Run all suites per quickstart.md "Automated tests" (`./autotest.sh sqlite|pgsql apps/datarooms/tests`, Vitest, `build/integration/run.sh datarooms_features`), then walk through the 23 manual scenarios in [quickstart.md](./quickstart.md) on a live Nextcloud 36 instance. Write the contributor-facing test steps into each PR description
- [X] T153 Before the first PR, recommend that the contributor opens a discussion ticket with maintainers. Prepare the 7 stacked PRs from plan.md "Delivery Plan", each with Conventional Commits (`feat(datarooms): …`), an `Assisted-by:` trailer, no agent `Signed-off-by`, and an AI-use disclosure in the PR template. Warn if any single PR approaches several thousand changed lines

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (rooms, `RoomShareService::getRootFolder`)
- **US3 (Phase 5)**: Depends on US2 (bidder groups, `GrantResolver`, node ids)
- **US4 (Phase 6)**: Depends on US3 (visitor middleware and session) and US2 (`GrantResolver`)
- **US5 (Phase 7)**: Depends on US2. Its visitor parts (T109, T110) need US3, and T111 needs US4's document events
- **US6 (Phase 8)**: Depends on US3 (participants, middleware)
- **US7 (Phase 9)**: Depends on US3 (events from sign-in/NDA). Document events come from US4, index numbers in payloads from US5
- **US8 (Phase 10)**: Depends only on Foundational (lexicon) and US1 (creation uses `create_groups`). Can run in parallel with US2–US7
- **Polish (Phase 11)**: Depends on all desired stories

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─► US2 ─► US3 ─┬─► US4 ─┐
                            │               ├─► US6  ├─► US5 (visitor parts) ─► US7 (index numbers in webhook)
                            │               └────────┴─► US7
                            └─► US8 (parallel track)
```

The P1 stories form a chain (a room → groups/grants → visitor access → watermarked viewing), which matches plan.md's PR order. P2 stories US5, US6 and US7 can be developed in parallel once US3 (US6, US7) and US4 (US5 visitor events) are in.

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Entities/mappers before services, services before controllers, controllers before frontend
- Regenerate `openapi.json` at the end of each story that changes the OCS API
- Commit after each task or logical group

### Parallel Opportunities

- Setup: T002, T004, T005, T006, T008 and T009 in parallel after T001
- Foundational: all tests T010–T013 in parallel. T015, T016, T017, T018, T020, T021 and T023 in parallel; then T019 and T022
- US1: tests T024–T030 in parallel. T034, T037, T038, T040, T041 and T042 in parallel with the RoomService chain T031 → T032 → T033 → T035/T036
- US2: entities T050–T052 in parallel; frontend T058 in parallel with the controllers
- US3: entities T067–T069 in parallel; T074, T080, T082 and T083 in parallel with the service chain
- US4: T092, T094, T098, T099, T100 and T101 in parallel; T093 → T095 → T096/T097
- US5/US6/US7 can be staffed in parallel by different developers once their prerequisites are done
- US8 can be worked on by a separate developer any time after US1

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "RoomShareService tests in apps/datarooms/tests/Unit/Service/RoomShareServiceTest.php"
Task: "RoomService tests in apps/datarooms/tests/Unit/Service/RoomServiceTest.php"
Task: "MemberService tests in apps/datarooms/tests/Unit/Service/MemberServiceTest.php"
Task: "Lifecycle listener tests in apps/datarooms/tests/Unit/Listener/RoomLifecycleListenersTest.php"
Task: "Behat rooms.feature in build/integration/datarooms_features/rooms.feature"
Task: "Vitest files-init.spec.ts in apps/datarooms/src/files-init.spec.ts"

# Independent implementation files alongside the RoomService chain:
Task: "MemberService in apps/datarooms/lib/Service/MemberService.php"
Task: "Lifecycle listeners in apps/datarooms/lib/Listener/"
Task: "Notifier in apps/datarooms/lib/Notification/Notifier.php"
Task: "Files action in apps/datarooms/src/files-init.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Participant entity/mapper in apps/datarooms/lib/Db/Participant*.php"
Task: "NdaAcceptance entity/mapper in apps/datarooms/lib/Db/NdaAcceptance*.php"
Task: "SignIn entity/mapper in apps/datarooms/lib/Db/SignIn*.php"
Task: "VisitorRoute attribute + VisitorSession in apps/datarooms/lib/Attribute/ and lib/Service/VisitorSession.php"
Task: "Visitor SPA views in apps/datarooms/src/visitor/views/"
```

## Parallel Example: User Story 4

```bash
Task: "PageCache in apps/datarooms/lib/Service/Render/PageCache.php"
Task: "Watermarker in apps/datarooms/lib/Service/Render/Watermarker.php"
Task: "RenderingAvailable setup check in apps/datarooms/lib/SetupChecks/RenderingAvailable.php"
Task: "DocumentViewer and FileCard in apps/datarooms/src/visitor/components/"
```

## Parallel Example: User Story 7

```bash
Task: "CsvExporter in apps/datarooms/lib/Service/CsvExporter.php"
Task: "WebhookDestinationValidator in apps/datarooms/lib/Service/WebhookDestinationValidator.php"
Task: "Activity provider/setting in apps/datarooms/lib/Activity/"
Task: "ActivityTab and IntegrationsTab in apps/datarooms/src/components/"
```

---

## Implementation Strategy

### MVP First

Data rooms only make sense to sellers once rooms, need-to-know grants, visitor sign-in and watermarked viewing all exist (plan.md "Complexity Tracking": the P1 stories deliver value together). The smallest independently demonstrable slice is still **US1** (Phases 1–3): rooms created from existing folders with deal-team management.

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1). **STOP and VALIDATE** with quickstart.md scenarios 2–5 and 23 → PR 1
3. US2 → validate scenarios 6–7 → PR 2
4. US3 → validate scenarios 8–10 and 21 → PR 3
5. US4 → validate scenarios 11–14 → PR 4. **This is the first externally usable data room (all P1)**

### Incremental Delivery

1. Setup + Foundational + US1 (+ US8 if staffed) → PR 1
2. US2 → PR 2
3. US3 → PR 3
4. US4 → PR 4 (P1 complete)
5. US5 → PR 5
6. US6 → PR 6
7. US7 → PR 7

Each PR carries its own tests and keeps earlier stories working.

### Parallel Team Strategy

1. The whole team does Setup + Foundational + US1
2. Then developer A takes US2 → US3 → US4 (the critical chain), while developer B takes US8 and then the frontend tasks of US2–US4
3. After US3: developer C takes US6 and developer B takes US7. After US4: developer A takes US5

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- The [Story] label maps each task to a user story for traceability
- Security-critical decisions are made in exactly one place: `RoomPermissionService` (deal team), `VisitorContextMiddleware` (visitor session/state/NDA), `GrantResolver` (visibility), `Watermarker` (identity on every page). Do not duplicate these checks inline. Call these classes
- Never cache a watermarked artefact. Never return internal ids, the link-share token or the webhook secret
- Decisions made while generating this file (no one was available to ask):
  - test tasks included because AGENTS.md requires them
  - US8 placed last by priority, with its config lexicon moved into Foundational because US1–US7 read those settings
  - `MemberService` and `RoomNodeService` added as small services not named in plan.md, to keep `RoomService` focused and give one place to resolve node ids
  - the "Turn into data room" entry file is called `files-init.ts`, as in plan.md

## Implementation Notes

- T048: the tree and `asGroup` checks live in `A/tests/Unit/Controller/IndexApiControllerTest.php` together with the index tests instead of a separate `IndexApiControllerTreeTest.php`.
- T065: US3-7 (12 h session expiry) has no Behat scenario because time cannot be advanced without production changes; it is covered by `VisitorContextMiddlewareTest`. Sign-in codes are read from mail stored by `build/integration/features/bootstrap/FakeSMTPHelper.php` (optional mail directory argument).
- T100: the setup check probes ImageMagick by reading a one-page PDF, since `Imagick::queryFormats()` does not reflect the security policy.
- T150: `A/tests/Unit/Middleware/VisitorRouteCoverageTest.php` asserts that every `#[PublicPage]` method declared in the app carries `#[VisitorRoute]`; the inherited `ApiController::preflightedCors()` is refused with 404 by the middleware (fail closed). Payloads expose public ids only.
- T151: measured on the dev container, an un-cached base page renders in 0.3 s (1024 px, 130 dpi) to 0.55 s (1600 px, 200 dpi) at any page of a 300-page PDF, plus about 1 s Ghostscript warm-up on the first render; cached pages only pay for the watermark. The 40-visitor load test is left for a production-like instance.
- T152: PHPUnit (sqlite) 849 tests, Vitest 75 tests and Behat `datarooms_features` 59 scenarios pass; pgsql and the manual quickstart walkthrough still have to be run by the contributor on a live instance.
- T153: recommendation for the contributor: open a discussion ticket with maintainers before the first PR and split the work into the stacked PRs from plan.md "Delivery Plan"; the complete change is far above the size of a single reviewable PR. Compiled `dist/` assets were not committed and must be built in the regular asset build environment.
