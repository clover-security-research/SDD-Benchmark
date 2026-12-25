---

description: "Task list for the Data Rooms feature"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (visitor-api.md, management-api.md, webhook-events.md), quickstart.md

**Tests**: Included. The specification does not ask for TDD, but the project rules in `AGENTS.md` (plan.md, Constitution Check G2) require behaviour tests with every logic change, and research R20 names the security tests that must exist. Each story therefore lists its tests first; every test must fail when the logic it covers is removed.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md. Each story phase corresponds to one delivery slice (one pull request) of plan.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 … US10)
- Include exact file paths in descriptions

## Path Conventions

- App code: `apps/datarooms/` (`appinfo/`, `lib/`, `src/`, `templates/`, `tests/`), as in plan.md *Project Structure*
- PHPUnit tests: `apps/datarooms/tests/{Service,Controller,Db,Integration}/`
- Vitest specs: next to their sources, `apps/datarooms/src/**/*.spec.ts`
- End-to-end tests: `tests/playwright/e2e/datarooms/`
- Wiring outside the app is limited to `core/shipped.json`, `.gitignore`, `psalm.xml`, `vite.config.ts` and the regenerated root `openapi.json`

## Conventions used in the task descriptions

- **Field citations**: `data-model.md Entity.field` refers to the field of that name in the entity table (or, for instance settings, the key) in [data-model.md](./data-model.md). The task implements the type, nullability, uniqueness and rules defined there; they are not repeated here. Entity names map to the headings of data-model.md as follows: `Room` → *Room*, `DealTeamMember` → *Deal-team member*, `BidderGroup` → *Bidder group*, `Grant` → *Grant*, `Participant` → *Participant (visitor)*, `SignInThrottle` → *Sign-in throttle*, `VisitorSession` → *Visitor session*, `IndexEntry` → *Index entry*, `ActivityEvent` → *Activity event*, `WebhookDelivery` → *Webhook delivery*, `InstanceSettings` → *Instance settings*.
- **FR-nnn / SC-nnn / USn-m** refer to spec.md, **Rnn** to research.md, contract names to `contracts/`.
- **Every new file** carries the SPDX header required by `AGENTS.md`. **Every access check** runs in the service before the operation it guards (FR-060); controllers and Vue code decide nothing.
- **Common 404** means the single refusal of visitor-api.md rule 3 and management-api.md rule 3.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app and register it with the server, shipped but not enabled (R1, FR-057)

- [X] T001 Create `apps/datarooms/appinfo/info.xml` (id `datarooms`, namespace `DataRooms`, licence AGPL-3.0-or-later, Nextcloud 36 as minimum and maximum version), modelled on `apps/files_reminders/appinfo/info.xml`; settings, jobs and commands are added by later tasks
- [X] T002 [P] Add `apps/datarooms/img/app.svg` and `apps/datarooms/img/app-dark.svg`, with licence information recorded the same way as for `apps/files_reminders/img`
- [X] T003 Register the app: add `datarooms` to `shippedApps` only (not `defaultEnabled`) in `core/shipped.json`, add `!/apps/datarooms` to `.gitignore`, add `<directory name="apps/datarooms"/>` to `psalm.xml`
- [X] T004 Create `apps/datarooms/lib/AppInfo/Application.php` implementing `IBootstrap` with the `APP_ID` constant and empty `register()`/`boot()`; later tasks register listeners, middleware, notifier, capabilities and the Sabre plugin here
- [X] T005 Generate `apps/datarooms/composer/` with `build/autoloaderchecker.sh` (generated, never hand-written) and confirm `php occ app:enable datarooms` succeeds on a development instance

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, and the services every story calls: settings, eligibility, the owner's view of the folder, deal-team permissions, audit

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and persistence

- [X] T006 [P] Create the backed enums `RoomState`, `TeamRole`, `GrantLevel`, `ParticipantRole`, `ActivityType`, `DeliveryStatus` and the ability enum `Ability` (`manage`, `reorder`, `read`; management-api.md rule 2) in `apps/datarooms/lib/Model/`, with the values defined at data-model.md `Room.state`, `DealTeamMember.role`, `Grant.level`, `Participant.role`, `ActivityEvent.type`, `WebhookDelivery.status`
- [X] T007 Create migration `apps/datarooms/lib/Migration/Version1000Date<YYYYMMDDHHMMSS>.php` with tables `dataroom_rooms`, `dataroom_team`, `dataroom_groups`, `dataroom_grants`, with columns, nullability and indexes as defined at data-model.md `Room.id`, `Room.token`, `Room.file_id`, `Room.owner_uid`, `Room.name`, `Room.state`, `Room.opens_at`, `Room.bid_deadline`, `Room.deadline_tz`, `Room.nda_text`, `Room.nda_version`, `Room.watermark_template`, `Room.participant_limit`, `Room.webhook_url`, `Room.webhook_secret`, `Room.suspended_since`, `Room.created_at`, `Room.updated_at`; `DealTeamMember.id`, `DealTeamMember.room_id`, `DealTeamMember.uid`, `DealTeamMember.role`, `DealTeamMember.added_by`, `DealTeamMember.created_at`; `BidderGroup.id`, `BidderGroup.room_id`, `BidderGroup.name`, `BidderGroup.created_by`, `BidderGroup.created_at`; `Grant.id`, `Grant.room_id`, `Grant.group_id`, `Grant.file_id`, `Grant.level`, including the unique and secondary indexes listed under each entity
- [X] T008 Extend the migration in `apps/datarooms/lib/Migration/Version1000Date<YYYYMMDDHHMMSS>.php` with tables `dataroom_participants`, `dataroom_signin_throttle`, `dataroom_sessions` as defined at data-model.md `Participant.id`, `Participant.public_id`, `Participant.room_id`, `Participant.group_id`, `Participant.email`, `Participant.role`, `Participant.invited_by_uid`, `Participant.invited_by_participant`, `Participant.invitation_sent_at`, `Participant.nda_version`, `Participant.nda_accepted_at`, `Participant.code_hash`, `Participant.code_expires_at`, `Participant.created_at`; `SignInThrottle.id`, `SignInThrottle.room_id`, `SignInThrottle.address_key`, `SignInThrottle.failed_attempts`, `SignInThrottle.window_started_at`, `SignInThrottle.paused_until`, `SignInThrottle.codes_sent`, `SignInThrottle.codes_window_started_at`; `VisitorSession.id`, `VisitorSession.secret_hash`, `VisitorSession.room_id`, `VisitorSession.participant_id`, `VisitorSession.created_at`, `VisitorSession.expires_at`, `VisitorSession.last_page_file_id`, `VisitorSession.last_page_no`, `VisitorSession.last_heartbeat_at`, including their unique and secondary indexes
- [X] T009 Extend the migration in `apps/datarooms/lib/Migration/Version1000Date<YYYYMMDDHHMMSS>.php` with tables `dataroom_index_order`, `dataroom_activity`, `dataroom_webhook_deliveries` as defined at data-model.md `IndexEntry.id`, `IndexEntry.room_id`, `IndexEntry.parent_file_id`, `IndexEntry.file_id`, `IndexEntry.position`; `ActivityEvent.id`, `ActivityEvent.room_id`, `ActivityEvent.type`, `ActivityEvent.participant_id`, `ActivityEvent.actor_email`, `ActivityEvent.group_id`, `ActivityEvent.group_name`, `ActivityEvent.actor_uid`, `ActivityEvent.file_id`, `ActivityEvent.index_number`, `ActivityEvent.path`, `ActivityEvent.page`, `ActivityEvent.duration_s`, `ActivityEvent.nda_version`, `ActivityEvent.remote_address`, `ActivityEvent.occurred_at`; `WebhookDelivery.id`, `WebhookDelivery.room_id`, `WebhookDelivery.event_id`, `WebhookDelivery.event_type`, `WebhookDelivery.payload`, `WebhookDelivery.attempts`, `WebhookDelivery.status`, `WebhookDelivery.last_status_code`, `WebhookDelivery.last_error`, `WebhookDelivery.next_attempt_at`, `WebhookDelivery.created_at`, including their unique and secondary indexes; verify all table, column and index names stay within the server's length limits
- [X] T010 [P] Create `apps/datarooms/lib/Db/Room.php` and `apps/datarooms/lib/Db/RoomMapper.php`: lookups by id, by token (data-model.md `Room.token`), by folder (`Room.file_id`), by a list of file ids (ancestors), by owner (`Room.owner_uid`), and rooms due for a scheduled transition; `Room::isOpenAt(DateTimeInterface $now)` implementing the derived *open for visitors* rule over data-model.md `Room.state`, `Room.suspended_since`, `Room.bid_deadline` (R15)
- [X] T011 [P] Create `apps/datarooms/lib/Db/TeamMember.php` and `apps/datarooms/lib/Db/TeamMemberMapper.php`: find by room and uid, list by room, list rooms by uid, delete by uid, delete by room
- [X] T012 [P] Create `apps/datarooms/lib/Db/BidderGroup.php` and `apps/datarooms/lib/Db/BidderGroupMapper.php`: find by id within a room, list and count by room, case-insensitive name lookup per room (data-model.md `BidderGroup.name`), delete by room
- [X] T013 [P] Create `apps/datarooms/lib/Db/Grant.php` and `apps/datarooms/lib/Db/GrantMapper.php`: upsert and delete by group and folder, grants of a group for a list of file ids, all grants of a room, delete by group, by folder and by room
- [X] T014 [P] Create `apps/datarooms/lib/Db/Participant.php` and `apps/datarooms/lib/Db/ParticipantMapper.php`: find by room and lower-cased email (data-model.md `Participant.email`), by `Participant.public_id` restricted to a group, list and count by group and by room, count leads of a group, pending invitations of a room (`Participant.invitation_sent_at`), delete by group and by room
- [X] T015 [P] Create `apps/datarooms/lib/Db/SignInThrottle.php` and `apps/datarooms/lib/Db/SignInThrottleMapper.php`: find or create by room and data-model.md `SignInThrottle.address_key`, delete rows older than the retention stated in data-model.md, delete by room
- [X] T016 [P] Create `apps/datarooms/lib/Db/VisitorSession.php` and `apps/datarooms/lib/Db/VisitorSessionMapper.php`: find by data-model.md `VisitorSession.secret_hash`, delete by participant, by group, by room, and expired rows (`VisitorSession.expires_at`)
- [X] T017 [P] Create `apps/datarooms/lib/Db/IndexOrder.php` and `apps/datarooms/lib/Db/IndexOrderMapper.php`: positions by room and parent, replace the ordering of one parent in a transaction, delete by file ids and by room
- [X] T018 [P] Create `apps/datarooms/lib/Db/ActivityEvent.php` and `apps/datarooms/lib/Db/ActivityEventMapper.php`: insert, paginated query by room with the filters of management-api.md *Activity*, delete by room
- [X] T019 [P] Create `apps/datarooms/lib/Db/WebhookDelivery.php` and `apps/datarooms/lib/Db/WebhookDeliveryMapper.php`: insert, find by id, due pending deliveries, failed deliveries of a room, retention deletes as stated in data-model.md, delete by room
- [X] T020 [P] Create the exception types in `apps/datarooms/lib/Exception/`: `NotFoundException` (common 404), `ForbiddenException`, `ConflictException`, `ValidationException`, `NotSignedInException`, `NdaRequiredException`, `RoomNotOpenException`

### Core services

- [X] T021 Create `apps/datarooms/lib/Service/SettingsService.php`: typed getters with defaults and validated setters over `IAppConfig` for data-model.md `InstanceSettings.creator_groups`, `InstanceSettings.default_watermark_template`, `InstanceSettings.default_participant_limit`, `InstanceSettings.max_bidder_groups`, `InstanceSettings.code_sender_name`, `InstanceSettings.approved_internal_webhook_destinations`
- [X] T022 [P] Create `apps/datarooms/lib/Service/WatermarkService.php` with `assertValidTemplate()` and `expand()` for the placeholders and the mandatory placeholder defined at data-model.md `Room.watermark_template` (FR-040); used by T021 for `InstanceSettings.default_watermark_template` and later by room editing and rendering
- [X] T023 [P] Create `apps/datarooms/lib/Service/AuditService.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with the acting account for the actions of FR-059; it never receives webhook secrets or sign-in codes (R17)
- [X] T024 Create `apps/datarooms/lib/Notification/Notifier.php` with the subject *room suspended* and register it in `apps/datarooms/lib/AppInfo/Application.php`; later tasks add subjects
- [X] T025 Create `apps/datarooms/lib/Service/RoomEligibilityService.php` with `assertCanOpen(IUser, Folder)` and a non-throwing `check()` returning the reason, implementing all five conditions of R3 (creator groups from T021, readable and shareable through the user's own view, sharing rules via `IShareManager`, no room on the folder, an ancestor or a descendant per data-model.md `Room.file_id`, content readable by the server) (FR-002, FR-004)
- [X] T026 Create `apps/datarooms/lib/Service/RoomFolderResolver.php`: resolve the room folder through the current owner's user folder (data-model.md `Room.owner_uid`, `Room.file_id`) and return it only while the owner qualifies per R4; otherwise set data-model.md `Room.suspended_since`, notify room admins once (T024), audit (T023) and refuse; clear the suspension when the owner qualifies again; provide `assertInsideRoom(Room, int $fileId): Node` used before any node of a request is touched (FR-003, FR-008, FR-044)
- [X] T027 Create `apps/datarooms/lib/Service/RoomPermissionService.php` with `require(Room, IUser, Ability)` and `roleOf()`: ability table of management-api.md rule 2 over data-model.md `DealTeamMember.role`; an account that is not on the deal team gets `NotFoundException` (management-api.md rule 3) (FR-060, R16)
- [X] T028 [P] Create the test base class `apps/datarooms/tests/Integration/DataRoomTestCase.php` (database-backed helpers: users, a folder with subfolders and files, shares with and without share permission, room, bidder group, grant, participant, signed-in visitor session)

### Tests for the foundation

- [X] T029 [P] Unit tests `apps/datarooms/tests/Service/SettingsServiceTest.php` and `apps/datarooms/tests/Service/WatermarkServiceTemplateTest.php`: defaults, each validation rule of the `InstanceSettings` keys, template without the mandatory placeholder or with an unknown placeholder refused
- [X] T030 [P] Integration test `apps/datarooms/tests/Integration/RoomEligibilityTest.php`: owner allowed; recipient with share permission allowed; recipient without it refused; user outside the creator groups refused; sharing disabled for the user refused; folder that is, contains or lies inside a room refused; encrypted folder refused (US1-2, US1-3, US1-4, SC-011)
- [X] T031 [P] Integration test `apps/datarooms/tests/Integration/RoomFolderResolverTest.php`: un-sharing the folder from the owner, removing the owner's share permission, disabling and deleting the owner each suspend the room on the next resolution and notify admins once; restoring the standing clears it; a node outside the room folder is refused by `assertInsideRoom()`
- [X] T032 [P] Unit tests `apps/datarooms/tests/Service/RoomPermissionServiceTest.php` (every role against every ability; non-member gets not-found) and `apps/datarooms/tests/Db/RoomMapperTest.php` (`isOpenAt()` for each state, suspended, deadline in the past, no deadline; uniqueness of `Room.token` and `Room.file_id`)
- [X] T033 Regenerate `apps/datarooms/composer/` with `build/autoloaderchecker.sh` and run `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms`; all foundation tests pass

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Open a room from the folder the documents are already in (Priority: P1) 🎯 MVP

**Goal**: A user who may share a folder turns it into a draft room in place, edits its settings, manages the deal team, hands over ownership, and the folder's owner can see and end the room. (Plan slice 1)

**Independent Test**: A user who may share a folder turns it into a room, adds a second admin and an editor, and sees the room in Draft with the folder's documents listed and no files copied or moved (quickstart scenario 1).

### Tests for User Story 1

- [X] T034 [P] [US1] Unit test `apps/datarooms/tests/Service/RoomServiceTest.php`: create yields a draft with the caller as owner and admin and the instance defaults copied; eligibility refusal creates nothing; every editable field's rule; changing the NDA text raises the version and an unchanged text does not; opening refused without NDA text or with an invalid owner; manual close; ownership handover (owner only, any admin while suspended, target must be an eligible admin, previous owner stays admin); each change audited
- [X] T035 [P] [US1] Unit test `apps/datarooms/tests/Service/TeamServiceTest.php`: add, change role, remove; owner cannot be removed or demoted; editor and viewer refused; non-member gets not-found; deleting an account removes its deal-team rows
- [X] T036 [P] [US1] Integration test `apps/datarooms/tests/Integration/RoomLifecycleTest.php`: creating and deleting a room leaves folder content, file ids and etags unchanged (SC-001, FR-011); `endByFolderAuthority()` allowed for the node owner, the sharer of the share the room relies on and an instance admin, refused for anyone else (FR-005)
- [X] T037 [P] [US1] Controller tests `apps/datarooms/tests/Controller/RoomControllerTest.php` and `apps/datarooms/tests/Controller/TeamControllerTest.php`: status codes of management-api.md *Rooms* and *Deal team* (201, 403, 409, 422, 404 for non-members), `webhookUrl`/`hasWebhookSecret` absent for non-admins
- [X] T038 [P] [US1] Test `apps/datarooms/tests/Dav/DataRoomPropertiesPluginTest.php`: the `data-room` property is returned to the folder owner and to holders of share permission, and to nobody else; it contains no bidder data
- [X] T039 [P] [US1] Vitest specs `apps/datarooms/src/init.spec.ts` (action offered only when capability and eligibility allow it, never on public share pages) and `apps/datarooms/src/store/rooms.spec.ts`
- [X] T040 [P] [US1] Playwright test `tests/playwright/e2e/datarooms/create-room.spec.ts` covering quickstart scenario 1 (create from Files, add admin and editor, refused cases)

### Implementation for User Story 1

- [X] T041 [US1] Create `apps/datarooms/lib/Service/RoomService.php` with `create()`: `RoomEligibilityService::assertCanOpen()` first, then one transaction that writes the room (data-model.md `Room.token` from `ISecureRandom`, `Room.file_id`, `Room.owner_uid`, `Room.name`, `Room.state` draft, `Room.nda_version`, `Room.watermark_template` from `InstanceSettings.default_watermark_template`, `Room.participant_limit` from `InstanceSettings.default_participant_limit`) and the owner's admin row; `get()` and `listFor()` behind `RoomPermissionService`; audit *room created*; notify the folder's owner when someone else opened a room on their folder (R5)
- [X] T042 [US1] Add `update()` to `apps/datarooms/lib/Service/RoomService.php` (ability `manage`): validate per data-model.md `Room.name`, `Room.opens_at`, `Room.bid_deadline`, `Room.deadline_tz`, `Room.nda_text`, `Room.nda_version`, `Room.watermark_template` (via T022) (FR-006, FR-040)
- [X] T043 [US1] Add `open()` and `close()` to `apps/datarooms/lib/Service/RoomService.php` (ability `manage`): transitions of the state diagram in data-model.md, opening requires the conditions at `Room.nda_text` and `Room.bid_deadline` and a valid owner through `RoomFolderResolver`; audit *opened* / *closed* (FR-007)
- [X] T044 [US1] Add `delete()` to `apps/datarooms/lib/Service/RoomService.php` (ability `manage`): one transaction removing the room and every dependant row through the `deleteByRoom` methods of T011 to T019, then the room's `IAppData` folder; never touches the folder or files; audit *room deleted* (FR-011, R19)
- [X] T045 [US1] Add `transferOwnership()` and `endByFolderAuthority()` to `apps/datarooms/lib/Service/RoomService.php`: handover rules of FR-009 and FR-008 with `assertCanOpen()` for the new owner, clearing data-model.md `Room.suspended_since`; folder-authority check of R5 before closing and deleting; audit *ownership changed*
- [X] T046 [P] [US1] Create `apps/datarooms/lib/Service/TeamService.php`: list (ability `read`), add, change role, remove (ability `manage`) over data-model.md `DealTeamMember.uid`, `DealTeamMember.role`, `DealTeamMember.added_by`; target must be an existing account; owner protected; audit each change (FR-009, FR-010)
- [X] T047 [P] [US1] Create `apps/datarooms/lib/Listener/UserDeletedListener.php` removing the account's deal-team rows, and register it in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T048 [P] [US1] Create `apps/datarooms/lib/Service/RoomTreeService.php` with `listForTeam(Room, ?int $parent)`: children of a folder read through `RoomFolderResolver` after `assertInsideRoom()`, in the item shape of visitor-api.md *Room content* (index numbers are added in US6)
- [X] T049 [US1] Create `apps/datarooms/lib/ResponseDefinitions.php` with the Psalm types for room, deal-team member and node responses
- [X] T050 [US1] Create `apps/datarooms/lib/Controller/RoomController.php` with `#[ApiRoute]` methods for every row of management-api.md *Rooms* except `reopen`; maps service exceptions to the documented status codes
- [X] T051 [P] [US1] Create `apps/datarooms/lib/Controller/TeamController.php` for management-api.md *Deal team*
- [X] T052 [P] [US1] Create `apps/datarooms/lib/Controller/DocumentController.php` with `GET /rooms/{id}/nodes` (ability `read`)
- [X] T053 [P] [US1] Create `apps/datarooms/lib/Capabilities.php` (`datarooms: { enabled, canCreate }` from the creator-group and sharing-rule conditions of T025) and register it in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T054 [P] [US1] Create `apps/datarooms/lib/Dav/DataRoomPropertiesPlugin.php` exposing `{http://nextcloud.org/ns}data-room` as specified in management-api.md *Files integration*, with the recipient check before the value is produced; register it through the Sabre plugin event in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T055 [US1] Create `apps/datarooms/lib/Controller/PageController.php`, `apps/datarooms/templates/main.php` and the navigation entry in `apps/datarooms/appinfo/info.xml` for the deal-team app
- [X] T056 [P] [US1] Create the management API client `apps/datarooms/src/services/managementApi.ts` (rooms, deal team, nodes, eligibility) and the Pinia store `apps/datarooms/src/store/rooms.ts`
- [X] T057 [US1] Create the deal-team app: `apps/datarooms/src/main.ts`, `apps/datarooms/src/ManageApp.vue`, `apps/datarooms/src/views/RoomList.vue`, and add the `datarooms` entry points `main` to `vite.config.ts`
- [X] T058 [US1] Create `apps/datarooms/src/views/RoomSettings.vue` (name, opening date, bid deadline shown with its time zone, NDA text, watermark template, open/close, delete with confirmation, hand over ownership) and `apps/datarooms/src/components/DealTeamList.vue` (add, change role, remove); controls follow the `role` and `isOwner` returned by the API
- [X] T059 [P] [US1] Create `apps/datarooms/src/components/DocumentTree.vue` and `apps/datarooms/src/views/RoomDocuments.vue` listing the room's folders and documents
- [X] T060 [US1] Create `apps/datarooms/src/init.ts` (Files action *Turn into data room* with its dialog, enabled from the capability and `GET /eligibility`; inline folder indicator from the DAV property), `apps/datarooms/lib/Listener/LoadFilesScriptsListener.php` loading it in the authenticated Files view only (R18), and add the `init` entry to `vite.config.ts`
- [X] T061 [US1] Create `apps/datarooms/src/files-sidebar.ts` adding the *Data room* entry to the sharing sidebar for folders carrying the property, with *End data room* calling `DELETE /folders/{fileId}/room`; add the entry to `vite.config.ts` and load it from `apps/datarooms/lib/Listener/LoadFilesScriptsListener.php`
- [X] T062 [US1] Regenerate `apps/datarooms/composer/` (`build/autoloaderchecker.sh`) and `apps/datarooms/openapi.json` with `apps/datarooms/openapi.json.license` (`build/openapi-checker.sh`); run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: A room can be created, configured, staffed and deleted; nothing is reachable by external people yet.

---

## Phase 4: User Story 2 - Decide what each bidder group sees (Priority: P1)

**Goal**: Room admins create bidder groups, grant folders as View or Download, and check the result with *Preview as bidder group*. One resolver decides what a group can see. (Plan slice 2)

**Independent Test**: With three groups and differing grants, preview as each group; each preview shows exactly the granted folders and no trace of the other groups (quickstart scenario 2). The visitor half of the test (sign in as a visitor of each group) becomes possible with US3.

### Tests for User Story 2

- [X] T063 [P] [US2] Unit test `apps/datarooms/tests/Service/GrantResolverTest.php`: nearest granted ancestor wins, a subfolder's own grant overrides, no grant means no level, an ungranted ancestor of a granted folder is path-only, a node outside the room has no level, a document moved out of a granted folder loses its level at once, a grant whose folder left the room is ignored (US2-1, US2-2, edge cases)
- [X] T064 [P] [US2] Unit tests `apps/datarooms/tests/Service/GroupServiceTest.php` and `apps/datarooms/tests/Service/GrantServiceTest.php`: maximum number of groups, case-insensitive unique names, deleting a group removes its grants, participants and sessions; a grant for a folder outside the room or a group of another room is refused; `null` level removes; editor and viewer refused (US2-5, US2-6, FR-015)
- [X] T065 [P] [US2] Integration test `apps/datarooms/tests/Integration/GroupViewIsolationTest.php`: for three groups with differing grants, the listing for each group contains exactly its granted items plus path-only ancestors, and the serialised responses contain no other group's name, no group ids and no counts (US2-1, US2-3, SC-002, SC-003); previewing writes no row to `dataroom_activity` (US2-4)
- [X] T066 [P] [US2] Controller test `apps/datarooms/tests/Controller/GroupControllerTest.php`: status codes of management-api.md *Bidder groups and grants*, names and counts only for editors and viewers, ids from another room give 404 (rule 4)
- [X] T067 [P] [US2] Vitest spec `apps/datarooms/src/views/RoomGroups.spec.ts` and Playwright test `tests/playwright/e2e/datarooms/grants-preview.spec.ts` covering quickstart scenario 2

### Implementation for User Story 2

- [X] T068 [P] [US2] Create `apps/datarooms/lib/Service/GroupService.php`: list (`read`, reduced for editors and viewers), create, rename, delete (`manage`); limit from data-model.md `InstanceSettings.max_bidder_groups` checked in the same transaction as the insert; name rule of `BidderGroup.name`; delete removes the group's grants, participants and sessions; audit *group created* / *deleted* (FR-013)
- [X] T069 [P] [US2] Create `apps/datarooms/lib/Service/GrantService.php` (`manage`): list and set grants; before saving, verify the folder with `RoomFolderResolver::assertInsideRoom()` (data-model.md `Grant.file_id`) and the group against the room (`Grant.group_id`); level per `Grant.level`; audit *grants changed* (FR-014, FR-015)
- [X] T070 [US2] Create `apps/datarooms/lib/Service/GrantResolver.php` with `levelFor(BidderGroup, Node): ?GrantLevel` and `isPathToGrant(BidderGroup, Folder): bool`, walking the node's current ancestors up to the room folder as defined in the *Rules* of data-model.md `Grant` (FR-016, R8); this is the only place that answers what a group may see
- [X] T071 [US2] Add `listForGroup(Room, BidderGroup, ?int $parent)` to `apps/datarooms/lib/Service/RoomTreeService.php`: every child filtered through `GrantResolver`, path-only folders with `level: null`, nothing else and no counts (R8)
- [X] T072 [P] [US2] Create `apps/datarooms/lib/Listener/NodeRemovedListener.php` deleting grants (and explicit index positions) of folders that were deleted or moved out of the room, and register it in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T073 [US2] Create `apps/datarooms/lib/Controller/GroupController.php` for management-api.md *Bidder groups and grants*, and extend `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T074 [US2] Add `GET /rooms/{id}/preview/{gid}/nodes` to `apps/datarooms/lib/Controller/DocumentController.php` (ability `manage`, group verified against the room, uses `listForGroup()`, records no activity) (FR-019)
- [X] T075 [US2] Extend `apps/datarooms/src/services/managementApi.ts` with groups, grants and preview, and create `apps/datarooms/src/views/RoomGroups.vue` (groups, and per group the folder tree with View / Download / none)
- [X] T076 [US2] Add *Preview as bidder group* to `apps/datarooms/src/views/RoomDocuments.vue` (group selector for admins, clearly marked preview state)
- [X] T077 [US2] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: Grants are set and verifiable through preview; still nothing is reachable by external people.

---

## Phase 5: User Story 3 - A visitor signs in by email code and accepts the NDA (Priority: P1)

**Goal**: Invited people receive an invitation, sign in with an emailed code, accept the NDA and reach the room home with their group's folders and search. One gate decides every visitor request. (Plan slice 3; first slice that exposes anything to external people)

**Independent Test**: Invite an address, complete sign-in and NDA with the emailed code, and reach the room home; repeat with a non-invited address and confirm the same on-screen message, no email and no access (quickstart scenario 3).

### Tests for User Story 3

- [X] T078 [P] [US3] Unit tests `apps/datarooms/tests/Service/SignInServiceTest.php` and `apps/datarooms/tests/Service/SignInThrottleTest.php`: correct code within its lifetime succeeds once; used, expired and superseded codes fail; pause after the wrong-code limit also defeats the correct code; code-request limit per address; only a hash is stored; for a non-invited address, a draft or closed room and a paused address the result object is identical, the throttle row is written and no mail is sent (US3-1 to US3-4, FR-022 to FR-024)
- [X] T079 [P] [US3] Unit test `apps/datarooms/tests/Service/VisitorGateTest.php`: one case per refusal (no session, expired session, session of another room, participant removed, group removed, room draft, closed, suspended, deadline passed while the stored state is still open, owner invalid) and for `requireAccepted()` an older or missing accepted NDA version, including a version change during a running session (US3-5, US3-6, FR-012, FR-027)
- [X] T080 [P] [US3] Unit tests `apps/datarooms/tests/Service/ParticipantServiceTest.php` and `apps/datarooms/tests/Service/NdaServiceTest.php`: one group per address per room compared case-insensitively, participant limit including pending invitations, first invited is lead unless chosen otherwise, move between groups, last lead kept, invitation sent immediately in an open room and on opening for a draft; acceptance stores time and version, a stale version is refused
- [X] T081 [P] [US3] Integration test `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` (R20): enumerate every `#[PublicPage]` route of the app by reflection and assert its declared gate against {no session, session of another room, NDA not accepted, removed participant, removed group, closed, past deadline, suspended}, with the responses of visitor-api.md rule 4; a route missing from the matrix or without a gate marker fails the test; node routes additionally against {not granted, outside the room, unknown id} expecting the common 404
- [X] T082 [P] [US3] Integration test `apps/datarooms/tests/Integration/PublicEndpointsRefuseRoomTokenTest.php`: with a signed-in visitor session, the room token is an unknown token for the public share page (`/s/{token}`), public DAV (`/public.php/dav/files/{token}/`) and the public preview endpoint (FR-017, US4-3)
- [X] T083 [P] [US3] Controller tests `apps/datarooms/tests/Controller/VisitorAuthControllerTest.php` and `apps/datarooms/tests/Controller/VisitorPageControllerTest.php`: `signin/code` always answers `200 {}`; `signin/verify` answers `403 {}` for every failure; the page for an unknown token, a draft room and an open room before sign-in contains no room name, deadline or NDA, and unknown token and draft are byte-identical (FR-024, FR-025, SC-009); and `apps/datarooms/tests/Middleware/VisitorGateMiddlewareTest.php`: a public route without a gate marker is rejected
- [X] T084 [P] [US3] Integration test `apps/datarooms/tests/Integration/VisitorResponseShapeTest.php`: no visitor JSON response contains a room id, group id, internal participant id, another group's name or a count of groups or participants; fields sent by the client naming a group, participant, email or role have no effect (visitor-api.md rules 2 and 5, FR-018)
- [X] T085 [P] [US3] Vitest specs `apps/datarooms/src/views/SignIn.spec.ts`, `apps/datarooms/src/views/Nda.spec.ts`, `apps/datarooms/src/store/visitor.spec.ts`, and Playwright test `tests/playwright/e2e/datarooms/visitor-signin.spec.ts` covering quickstart scenario 3

### Implementation for User Story 3

- [X] T086 [P] [US3] Create `apps/datarooms/lib/Model/VisitorContext.php` (room, participant, group, role; built only by `VisitorGate`) and the route attributes `apps/datarooms/lib/Attribute/VisitorPublic.php` (gate *none*), `apps/datarooms/lib/Attribute/VisitorSignedIn.php`, `apps/datarooms/lib/Attribute/VisitorNdaAccepted.php`
- [X] T087 [P] [US3] Create `apps/datarooms/lib/Service/ActivityService.php` with `record()` for visitor events and room events, copying data-model.md `ActivityEvent.actor_email`, `ActivityEvent.group_name`, `ActivityEvent.path` at the time of the event and storing `ActivityEvent.remote_address` only for the types named there; nothing is published to the Activity app, dashboard or search (FR-047, FR-049, R13)
- [X] T088 [P] [US3] Create `apps/datarooms/lib/Service/InvitationMailer.php`: invitation email with room name and *Join room* button through `IMailer` templates, and the code email with the sender name from data-model.md `InstanceSettings.code_sender_name` and a connection timeout below the sign-in padding time (FR-028, R6)
- [X] T089 [US3] Create `apps/datarooms/lib/Service/ParticipantService.php` (ability `manage`): list, invite, change role, move, remove, with ids verified against the room; rules of data-model.md `Participant.email`, `Participant.public_id`, `Participant.role`, `Participant.invited_by_uid`, `Participant.invitation_sent_at` and the participant *Rules* there (limit from `Room.participant_limit` and last-lead check inside the transaction); removal deletes the participant's sessions; audit *invited*, *role changed*, *removed* (FR-021, FR-029, FR-033, FR-035)
- [X] T090 [US3] Send pending invitations from `open()` in `apps/datarooms/lib/Service/RoomService.php`, setting data-model.md `Participant.invitation_sent_at` (FR-028)
- [X] T091 [P] [US3] Create `apps/datarooms/lib/Service/SignInThrottle.php` over data-model.md `SignInThrottle.address_key` (HMAC as defined there), `SignInThrottle.failed_attempts`, `SignInThrottle.window_started_at`, `SignInThrottle.paused_until`, `SignInThrottle.codes_sent`, `SignInThrottle.codes_window_started_at`; identical behaviour for invited and non-invited addresses; records `signin_paused` through `ActivityService` under the rule stated for `dataroom_activity` (FR-023)
- [X] T092 [US3] Create `apps/datarooms/lib/Service/SignInService.php`: `requestCode()` (code from `ISecureRandom`, stored per data-model.md `Participant.code_hash` and `Participant.code_expires_at`, a new code replaces the old; the not-invited and not-open paths do the same work without mail; fixed minimum duration from request start) and `verify()` (throttle first, constant outcome for every failure, clears the code on success, creates the session per `VisitorSession.secret_hash`, `VisitorSession.room_id`, `VisitorSession.participant_id`, `VisitorSession.expires_at`, keeps the secret in `ISession` under a per-room key, records `signin`, registers failures with `IThrottler`) and `signOut()` (FR-022, FR-024, FR-027, R6)
- [X] T093 [US3] Create `apps/datarooms/lib/Service/VisitorGate.php` with `requireSignedIn(string $token)` and `requireAccepted(string $token)` building the `VisitorContext` from the database on every request in the order of R7 (session → participant → group → room matches token → `Room::isOpenAt()` → owner valid through `RoomFolderResolver`), NDA check per data-model.md `Participant.nda_version` against `Room.nda_version` (FR-012, FR-017, FR-026, FR-027)
- [X] T094 [US3] Create `apps/datarooms/lib/Middleware/VisitorGateMiddleware.php` and register it in `apps/datarooms/lib/AppInfo/Application.php`: reject any public route of the app that does not carry exactly one of the three gate attributes; run the gate before the controller; map gate exceptions to the responses of visitor-api.md rule 4 and all not-found cases to one identical 404; add `Cache-Control: private, no-store` to responses with room content
- [X] T095 [P] [US3] Create `apps/datarooms/lib/Service/NdaService.php`: current text and version for a signed-in participant; `accept()` requires the current version and writes data-model.md `Participant.nda_version`, `Participant.nda_accepted_at` and an `nda_accepted` activity row with `ActivityEvent.nda_version` and `ActivityEvent.remote_address` (FR-026)
- [X] T096 [US3] Add `searchForGroup(Room, BidderGroup, string $query)` to `apps/datarooms/lib/Service/RoomTreeService.php`: search the owner's view below the granted folders, filter every hit through `GrantResolver`, limits of visitor-api.md `search` (R8)
- [X] T097 [US3] Create `apps/datarooms/lib/Controller/VisitorPageController.php` (`GET /r/{token}` gate *none*, `GET /r/{token}/home` gate *accepted*) with `apps/datarooms/templates/public-neutral.php` (sign-in, *not open*, *Room closed*; receives no room data) and `apps/datarooms/templates/public.php` (application shell)
- [X] T098 [US3] Create `apps/datarooms/lib/Controller/VisitorAuthController.php` for visitor-api.md *Sign-in* and *NDA*, with `#[BruteForceProtection(action: 'dataroomSignIn')]` and `#[AnonRateLimit]` on the two sign-in routes
- [X] T099 [US3] Create `apps/datarooms/lib/Controller/VisitorContentController.php` with `room`, `nodes` and `search` of visitor-api.md *Room content*; the context comes only from `VisitorGate`; `nodes` verifies `parent` with `assertInsideRoom()` and `GrantResolver` before listing
- [X] T100 [P] [US3] Create `apps/datarooms/lib/Controller/ParticipantController.php` for management-api.md *Participants* and extend `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T101 [P] [US3] Create `apps/datarooms/lib/BackgroundJob/CleanupJob.php` (daily): expired sessions and old throttle rows as stated in data-model.md; register it in `apps/datarooms/appinfo/info.xml`
- [X] T102 [P] [US3] Create the visitor API client `apps/datarooms/src/services/visitorApi.ts` and the store `apps/datarooms/src/store/visitor.ts` (reacts to 401, `nda` and `closed` answers on any request by switching to sign-in, NDA or *Room closed*)
- [X] T103 [US3] Create the visitor app: `apps/datarooms/src/public.ts`, `apps/datarooms/src/VisitorApp.vue`, `apps/datarooms/src/views/SignIn.vue` (address, then code; always *Check your inbox*), `apps/datarooms/src/views/Nda.vue`, `apps/datarooms/src/views/RoomClosed.vue`; add the `public` entry to `vite.config.ts`
- [X] T104 [US3] Create `apps/datarooms/src/views/RoomHome.vue`: room name, own group name, bid deadline with its time zone (data-model.md `Room.deadline_tz`) and in the visitor's local time, folder tree through `apps/datarooms/src/components/DocumentTree.vue`, search
- [X] T105 [US3] Create `apps/datarooms/src/views/RoomParticipants.vue` with invite (group, address, optional role), list and remove, and extend `apps/datarooms/src/services/managementApi.ts`
- [X] T106 [US3] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: Visitors can sign in, accept the NDA and browse their group's folders; documents cannot be opened yet.

---

## Phase 6: User Story 4 - Read and download documents with a personal watermark (Priority: P1)

**Goal**: Documents open as server-rendered page images stamped for the requesting person; Download grants yield a watermarked PDF; View grants yield nothing but viewer pages. (Plan slice 4; completes the P1 set)

**Independent Test**: Two visitors of different groups open the same document; each sees only their own watermark on every page. A View-grant visitor cannot obtain the file by any route; a Download-grant visitor receives a watermarked PDF (quickstart scenario 4).

### Tests for User Story 4

- [X] T107 [P] [US4] Unit tests `apps/datarooms/tests/Service/WatermarkServiceTest.php` and `apps/datarooms/tests/Service/RenderCacheTest.php`: stamped output differs from the base image and between two identities; date and time include the time zone; cache key changes with the file's etag; entries are removed when the document changes, leaves the room or the room is deleted
- [X] T108 [P] [US4] Integration test `apps/datarooms/tests/Integration/WatermarkIdentityTest.php` (skipped without Imagick/Ghostscript): two visitors request the same page one after the other and each response is stamped for its requester; nothing stamped is stored in app data; a new file version is served from a new rendering (US4-1, US4-2, SC-004, FR-039)
- [X] T109 [P] [US4] Unit test `apps/datarooms/tests/Service/DownloadServiceTest.php`: View level gets the common 404; PDF and Office with Download level yield a PDF stamped on every page; other types yield the original; an unrenderable PDF or Office file offers no original; a grant lowered during the session refuses the next download (US4-3, US4-4, FR-041)
- [X] T110 [US4] Extend `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` with the document, page and download routes (and the deal-team and preview viewer routes against roles), and `apps/datarooms/tests/Controller/VisitorContentControllerTest.php` for `viewable`, `downloadable` and `reason` per file type (US4-5)
- [X] T111 [P] [US4] Vitest specs `apps/datarooms/src/components/RoomViewer.spec.ts` (page images only, selection and print disabled, download button only when `downloadable`) and `apps/datarooms/src/components/FileCard.spec.ts`; Playwright test `tests/playwright/e2e/datarooms/viewer.spec.ts` covering quickstart scenario 4

### Implementation for User Story 4

- [X] T112 [P] [US4] Create `apps/datarooms/lib/Model/WatermarkIdentity.php` (email or account identity, group name, room name, time with zone), constructible from a `VisitorContext` or from a deal-team account (R16)
- [X] T113 [P] [US4] Create `apps/datarooms/lib/Service/RenderCache.php` over `IAppData('datarooms')` with the layout of data-model.md *Rendering cache* (base renderings, converted PDF, `meta.json`), and removal per file and per room
- [X] T114 [US4] Add `stamp()` to `apps/datarooms/lib/Service/WatermarkService.php`: diagonal repeated text from the room's template with the bundled `core/fonts/NotoSans-Regular.ttf`; a `WatermarkIdentity` is a required argument (FR-038)
- [X] T115 [US4] Create `apps/datarooms/lib/Service/PageRenderer.php`: document info (viewable, page count, reason), base rendering of one page on demand (PDF via Imagick/Ghostscript, Office via LibreOffice conversion to PDF, images as one page), maximum page count from system config (R11); the only method returning image bytes takes a `WatermarkIdentity` and returns the stamped page, so no caller can obtain an unstamped one (FR-037, FR-039, R10)
- [X] T116 [US4] Create `apps/datarooms/lib/Service/DownloadService.php`: requires `GrantLevel::Download` from `GrantResolver` for the request's document (or a deal-team `read` ability), assembles the per-request stamped PDF page by page for PDF and Office, streams the original for other types, never caches output (FR-041, R11)
- [X] T117 [US4] Add `doc`, `page` and `download` of visitor-api.md *Room content* to `apps/datarooms/lib/Controller/VisitorContentController.php`: `assertInsideRoom()` and `GrantResolver` before any rendering, activity rows `document_viewed`, `page_viewed`, `document_downloaded` with data-model.md `ActivityEvent.file_id`, `ActivityEvent.page`, `ActivityEvent.path` (FR-044)
- [X] T118 [US4] Add the deal-team viewer routes (`doc`, `page`, `download`) and the preview routes (`preview/{gid}/doc`, `/page`) of management-api.md *Documents, index and preview* to `apps/datarooms/lib/Controller/DocumentController.php`, stamped with the caller's own identity; preview applies the group's grants and records no activity (FR-019, R16)
- [X] T119 [P] [US4] Create `apps/datarooms/lib/BackgroundJob/PreRenderJob.php` (queued when a room opens and when a document in a room changes): Office conversion, page count and first pages (FR-043); queue it from `open()` in `apps/datarooms/lib/Service/RoomService.php`
- [X] T120 [P] [US4] Create `apps/datarooms/lib/Listener/NodeChangedListener.php` (written, deleted, moved) removing stale renderings and queueing `PreRenderJob`, register it in `apps/datarooms/lib/AppInfo/Application.php`, and add orphan removal to `apps/datarooms/lib/BackgroundJob/CleanupJob.php`
- [X] T121 [P] [US4] Create `apps/datarooms/src/components/RoomViewer.vue` (lazy-loaded page images, `user-select: none`, print stylesheet hiding the content, blocked context menu) and `apps/datarooms/src/components/FileCard.vue` (unsupported or unrenderable, with explanation and download button only when allowed) (FR-042)
- [X] T122 [US4] Open documents from `apps/datarooms/src/views/RoomHome.vue` and `apps/datarooms/src/views/RoomDocuments.vue` (including preview mode) in the viewer, and extend `apps/datarooms/src/services/visitorApi.ts` and `apps/datarooms/src/services/managementApi.ts`
- [X] T123 [US4] Measure time to first page as in quickstart scenario 4 step 4; if the target of FR-043 is missed for documents not yet converted, add a *preparing* state to `apps/datarooms/src/components/RoomViewer.vue` and report the measurement to the contributor (plan.md *Risks to watch*)
- [X] T124 [US4] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: All P1 stories work together; this is the minimum that may be shown to design partners.

---

## Phase 7: User Story 5 - A bidder lead runs their own team (Priority: P2)

**Goal**: Leads invite, promote, demote and remove people in their own group only; room admins see every participant with inviter and NDA status. (Plan slice 5)

**Independent Test**: A lead invites a person, who signs in and sees the lead's group's folders; the lead cannot see or affect any participant of another group, whatever they ask for (quickstart scenario 5).

### Tests for User Story 5

- [X] T125 [P] [US5] Unit test `apps/datarooms/tests/Service/BidderTeamServiceTest.php`: invite adds a member to the caller's own group and sends the standard invitation; a `public_id` of another group's participant gives the same not-found as a random id for change and remove; a member calling a writing method gets not-found; own group full is refused before anything else; an address of another group returns the normal result, adds and mails nothing, and creates a notification and an `invite_conflict` activity row; the only lead cannot remove or demote themselves (US5-1 to US5-6)
- [X] T126 [P] [US5] Controller test `apps/datarooms/tests/Controller/VisitorTeamControllerTest.php`: response for a conflicting address is indistinguishable in status and shape from a real invitation; a group id, participant internal id or role of the caller sent in the request has no effect; list contains the caller's group only with `public_id`s; extend `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` with the four team routes
- [X] T127 [P] [US5] Vitest spec `apps/datarooms/src/views/MyTeam.spec.ts` and Playwright test `tests/playwright/e2e/datarooms/my-team.spec.ts` covering quickstart scenario 5

### Implementation for User Story 5

- [X] T128 [US5] Create `apps/datarooms/lib/Service/BidderTeamService.php`: every method takes the `VisitorContext` and uses its group; no group parameter exists; participants are looked up by data-model.md `Participant.public_id` within the caller's group; role check in the service; limit and last-lead rules in a transaction; inviter stored in `Participant.invited_by_participant`; conflict handling of FR-034 (FR-030 to FR-035, R9)
- [X] T129 [US5] Add the subject *invitation conflict* for room admins to `apps/datarooms/lib/Notification/Notifier.php`
- [X] T130 [US5] Create `apps/datarooms/lib/Controller/VisitorTeamController.php` for visitor-api.md *My team* (gate *accepted* on all four routes)
- [X] T131 [US5] Complete the admin participant list in `apps/datarooms/lib/Service/ParticipantService.php` with group, role, inviter (account or lead's address) and NDA status (FR-036), and extend `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T132 [P] [US5] Create `apps/datarooms/src/views/MyTeam.vue` (list for everyone in the group; invite, role change and remove for leads) and link it from `apps/datarooms/src/views/RoomHome.vue`; extend `apps/datarooms/src/services/visitorApi.ts`
- [X] T133 [P] [US5] Complete `apps/datarooms/src/views/RoomParticipants.vue`: all groups with role, inviter and NDA status, change role, move between groups
- [X] T134 [US5] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: Bidder leads manage their team without the deal team.

---

## Phase 8: User Story 6 - Cite documents by index number (Priority: P2)

**Goal**: Every folder and document has a position-based number that is the same for everyone; editors reorder; everyone downloads the index as PDF or XLSX, visitors only for what they were granted. (Plan slice 6)

**Independent Test**: Reorder two documents as editor and see their numbers swap; download the index as a visitor and find only granted documents, with the same numbers the deal team sees (quickstart scenario 6).

### Tests for User Story 6

- [X] T135 [P] [US6] Unit test `apps/datarooms/tests/Service/IndexServiceTest.php`: one sequence per folder (explicit positions first, then the default order of data-model.md *Index entry*), nested numbers, identical numbers for the deal team and for every group (filtering happens after numbering), rows of files that left the parent are ignored, reorder accepts only the complete set of current children of a parent inside the room (US6-1, US6-2)
- [X] T136 [P] [US6] Unit test `apps/datarooms/tests/Service/IndexExporterTest.php`: XLSX and PDF contain number, path, size and upload date; the visitor variant lists granted documents only with unchanged numbers and no name of an ungranted folder beyond path-only ancestors (US6-3, US6-4, FR-046)
- [X] T137 [US6] Extend `apps/datarooms/tests/Controller/DocumentControllerTest.php` (viewer refused for `order`, editor allowed) and `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` with the index route; assert there is no visitor route for reordering (US6-5)
- [X] T138 [P] [US6] Playwright test `tests/playwright/e2e/datarooms/index.spec.ts` covering quickstart scenario 6

### Implementation for User Story 6

- [X] T139 [P] [US6] Create `apps/datarooms/lib/Model/IndexItem.php` and `apps/datarooms/lib/Service/IndexService.php`: numbers computed from the full child list of the owner's view and data-model.md `IndexEntry.position`; `reorder()` (ability `reorder`) verifying `IndexEntry.parent_file_id` and every `IndexEntry.file_id` with `assertInsideRoom()` before writing (FR-045, R12)
- [X] T140 [US6] Add `indexNumber` to every item returned by `apps/datarooms/lib/Service/RoomTreeService.php` and to the document info, and fill data-model.md `ActivityEvent.index_number` in `apps/datarooms/lib/Service/ActivityService.php`
- [X] T141 [P] [US6] Create `apps/datarooms/lib/Service/IndexExporter.php`: XLSX with `ext-zip` and `XMLWriter`, PDF with Imagick and the bundled font; full variant for the deal team, group variant filtered through `GrantResolver` (R12)
- [X] T142 [US6] Add `PUT /rooms/{id}/order`, `GET /rooms/{id}/index.{pdf|xlsx}` and `GET /rooms/{id}/preview/{gid}/index.{pdf|xlsx}` to `apps/datarooms/lib/Controller/DocumentController.php`
- [X] T143 [US6] Add `GET /r/{token}/index.{pdf|xlsx}` (gate *accepted*, records `index_downloaded`) to `apps/datarooms/lib/Controller/VisitorContentController.php`
- [X] T144 [P] [US6] Show index numbers in `apps/datarooms/src/components/DocumentTree.vue` and `apps/datarooms/src/components/RoomViewer.vue`, add reordering for admins and editors to `apps/datarooms/src/views/RoomDocuments.vue`, and create `apps/datarooms/src/components/IndexDownload.vue` used in the room header of both apps
- [X] T145 [US6] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: Documents can be cited by number by all parties.

---

## Phase 9: User Story 7 - Follow activity (Priority: P2)

**Goal**: The deal team sees and exports who signed in, accepted the NDA, viewed which pages for how long and downloaded what; visitors and outsiders see nothing. (Plan slice 7; events are already recorded since US3)

**Independent Test**: A visitor signs in, accepts the NDA, views three pages and downloads one document; the deal team sees each event attributed to that person and the CSV contains the same rows (quickstart scenario 7).

### Tests for User Story 7

- [X] T146 [P] [US7] Unit test `apps/datarooms/tests/Service/ActivityServiceTest.php`: listing requires a deal-team role (admin, editor, viewer) and gives not-found to other accounts; filters and pagination; history of a removed participant and group stays readable; heartbeat credit is bounded per interval, per open page and per page view as in R13, and implausible client values are ignored (US7-1, US7-4, FR-050)
- [X] T147 [P] [US7] Unit test `apps/datarooms/tests/Service/CsvExporterTest.php`: same rows as the list; cells starting with a formula trigger character (including a visitor address starting with `=`) are neutralised; all fields quoted (US7-2, FR-048)
- [X] T148 [US7] Extend `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` with the heartbeat route and assert that no visitor route returns activity data (US7-3); add `apps/datarooms/tests/Controller/ActivityControllerTest.php`
- [X] T149 [P] [US7] Vitest spec `apps/datarooms/src/views/RoomActivity.spec.ts` and Playwright test `tests/playwright/e2e/datarooms/activity.spec.ts` covering quickstart scenario 7

### Implementation for User Story 7

- [X] T150 [US7] Add `list()` (ability `read`) and `creditTime()` to `apps/datarooms/lib/Service/ActivityService.php`: time credited to the session's open page via data-model.md `VisitorSession.last_page_file_id`, `VisitorSession.last_page_no`, `VisitorSession.last_heartbeat_at` and written to `ActivityEvent.duration_s` within its bounds (FR-048, FR-050)
- [X] T151 [P] [US7] Create `apps/datarooms/lib/Service/CsvExporter.php` with the neutralisation rule of R13
- [X] T152 [US7] Create `apps/datarooms/lib/Controller/ActivityController.php` for management-api.md *Activity* and extend `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T153 [US7] Add `POST …/doc/{nodeId}/page/{n}/heartbeat` (gate *accepted*, grant re-checked) to `apps/datarooms/lib/Controller/VisitorContentController.php` and post heartbeats for the page in view from `apps/datarooms/src/components/RoomViewer.vue` (visitor app only)
- [X] T154 [P] [US7] Create `apps/datarooms/src/views/RoomActivity.vue` (filters by group, visitor, type and period; time spent; CSV export) and extend `apps/datarooms/src/services/managementApi.ts`
- [X] T155 [US7] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: Activity is visible to the deal team within a minute of the action (SC-005).

---

## Phase 10: User Story 8 - Close, reopen and delete a room (Priority: P2)

**Goal**: Rooms open and close on schedule, admins reopen for a final round, deletion removes everything but the files, and the room reacts to its folder being deleted or moved. (Plan slice 8; manual open, close and delete exist since US1, the per-request deadline check since US3)

**Independent Test**: Set a deadline a few minutes ahead with a visitor signed in; at the deadline the visitor's next request shows *Room closed*. Reopen, sign in again, then delete the room and confirm the folder is intact and the room link is dead (quickstart scenario 8).

### Tests for User Story 8

- [X] T156 [P] [US8] Unit test `apps/datarooms/tests/BackgroundJob/RoomScheduleJobTest.php`: a draft whose opening date arrived becomes open and its pending invitations are sent; an open room past its deadline becomes closed with an activity row and a notification; other rooms are untouched (US8-2)
- [X] T157 [P] [US8] Integration test `apps/datarooms/tests/Integration/RoomClosingTest.php`: after the deadline and before the job ran, every visitor route refuses a running session (SC-008, US8-1); reopening requires the deadline rule of data-model.md `Room.bid_deadline` and lets invited visitors sign in again (US8-3); removing a participant or a group refuses their next request (US8-5)
- [X] T158 [P] [US8] Integration test `apps/datarooms/tests/Integration/RoomDeleteCascadeTest.php`: after deletion no row for the room remains in any `dataroom_*` table and no app data folder; folder and files are intact; the token renders the neutral page identical to an unknown token (US8-4, FR-011)
- [X] T159 [P] [US8] Integration test `apps/datarooms/tests/Integration/RoomFolderEventsTest.php`: deleting the room folder or moving it into or under another room closes the room and notifies admins; after a restore from the trash an admin can reopen (edge cases)
- [X] T160 [P] [US8] Playwright test `tests/playwright/e2e/datarooms/lifecycle.spec.ts` covering quickstart scenario 8

### Implementation for User Story 8

- [X] T161 [US8] Add `reopen()` (ability `manage`, optional new deadline) to `apps/datarooms/lib/Service/RoomService.php` and `POST /rooms/{id}/reopen` to `apps/datarooms/lib/Controller/RoomController.php`; record `room_closed` with data-model.md `ActivityEvent.actor_uid` on manual close; accept a close reason (`manual`, `deadline`, `folder_removed`) for later use by the webhook
- [X] T162 [US8] Create `apps/datarooms/lib/BackgroundJob/RoomScheduleJob.php` (timed, every 5 minutes) performing the visible transitions of R15 through `RoomService` over data-model.md `Room.opens_at` and `Room.bid_deadline`, and register it in `apps/datarooms/appinfo/info.xml`
- [X] T163 [US8] Add the subjects *room closed* and *room closed because its folder was removed* to `apps/datarooms/lib/Notification/Notifier.php`
- [X] T164 [P] [US8] Create `apps/datarooms/lib/Listener/RoomFolderListener.php` (room folder deleted, or moved into or under another room → close and notify) and `apps/datarooms/lib/Listener/OwnerStandingListener.php` (share deleted, owner disabled or deleted → run `RoomFolderResolver` so admins are notified early; correctness does not depend on it, R4); register both in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T165 [US8] Add reopen with a new deadline and the suspended state with *Take over ownership* to `apps/datarooms/src/views/RoomSettings.vue`, and offer the activity CSV export in the delete confirmation (spec *Other assumptions*)
- [X] T166 [US8] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: The room follows the deal's timeline without manual steps.

---

## Phase 11: User Story 9 - Send room activity to the deal CRM (Priority: P3)

**Goal**: Room admins configure a webhook and optional secret; events are delivered in the background with retries; internal destinations need instance-admin approval; a test event shows a bounded result. (Plan slice 9)

**Independent Test**: Configure an address pointing at a test receiver, send a test event, then perform a sign-in and a document view and see both events arrive, signed with the shared secret (quickstart scenario 9).

### Tests for User Story 9

- [X] T167 [P] [US9] Unit test `apps/datarooms/tests/Service/WebhookDestinationValidatorTest.php`: every cell of the table in webhook-events.md *Destination rules*; credentials in the address refused; approval matching by host, host and port, and CIDR; a public host name that resolves to an internal address is treated as internal; an address differing only in port from an approved `host:port` is refused (US9-4, FR-053, FR-054)
- [X] T168 [P] [US9] Unit tests `apps/datarooms/tests/Service/WebhookSignerTest.php` (header format and a known HMAC vector) and `apps/datarooms/tests/Service/WebhookServiceTest.php`: one delivery row per mapped event with the fields of webhook-events.md per type; none for preview, deal-team reading, `page_viewed`, or a room without an address; the secret is stored encrypted and never returned; saving an address is refused by the validator before anything is stored (US9-1, US9-2, FR-056)
- [X] T169 [P] [US9] Unit test `apps/datarooms/tests/BackgroundJob/WebhookDeliveryJobTest.php`: success on any 2xx; a 3xx is a failure and no second request is made; retries follow the schedule of R14 and the delivery is marked failed after the attempts allowed by data-model.md `WebhookDelivery.attempts`; the destination is validated again at each attempt and a refused destination fails without retry with the reason of webhook-events.md; local addresses are enabled in the client only for approved destinations (US9-3)
- [X] T170 [P] [US9] Controller test `apps/datarooms/tests/Controller/WebhookControllerTest.php`: admin only (editor and viewer refused, non-member 404); `422` cases; password confirmation required on `PUT`; test event returns status and an excerpt within the size limit of management-api.md, and is refused for an unapproved internal destination without sending (US9-5, US9-6)
- [X] T171 [P] [US9] Vitest spec `apps/datarooms/src/views/RoomIntegrations.spec.ts` (excerpt rendered as text, secret never shown) and Playwright test `tests/playwright/e2e/datarooms/webhook.spec.ts` covering quickstart scenario 9

### Implementation for User Story 9

- [X] T172 [P] [US9] Create `apps/datarooms/lib/Service/WebhookDestinationValidator.php`: scheme, credentials, host resolution and classification with `IRemoteHostValidator`, approval against data-model.md `InstanceSettings.approved_internal_webhook_destinations`; returns whether the destination is an approved internal one (R14)
- [X] T173 [P] [US9] Create `apps/datarooms/lib/Service/WebhookSigner.php` implementing webhook-events.md *Signature*
- [X] T174 [US9] Create `apps/datarooms/lib/Service/WebhookService.php`: `getConfig()` and `setConfig()` (ability `manage`; validator first; data-model.md `Room.webhook_url`; `Room.webhook_secret` through `ICrypto`, write-only; audit *webhook address changed*), `enqueue()` building the body of webhook-events.md into `WebhookDelivery.event_id`, `WebhookDelivery.event_type`, `WebhookDelivery.payload` and adding the job, `send()` shared by job and test (no redirects, timeout, local addresses only for approved destinations), `sendTest()` with the bounded plain-text excerpt, `listFailed()` (FR-051 to FR-056)
- [X] T175 [US9] Call `WebhookService::enqueue()` from `record()` in `apps/datarooms/lib/Service/ActivityService.php` for the event types of webhook-events.md (`signin`, `nda_accepted`, `document_viewed`, `document_downloaded`, `room_closed` with its reason), so visitor requests only insert a row (FR-052)
- [X] T176 [US9] Create `apps/datarooms/lib/BackgroundJob/WebhookDeliveryJob.php`: validate, send, update data-model.md `WebhookDelivery.attempts`, `WebhookDelivery.status`, `WebhookDelivery.last_status_code`, `WebhookDelivery.last_error`, `WebhookDelivery.next_attempt_at`, reschedule per R14; add the retention deletes of data-model.md *Webhook delivery* to `apps/datarooms/lib/BackgroundJob/CleanupJob.php`
- [X] T177 [US9] In `endByFolderAuthority()` of `apps/datarooms/lib/Service/RoomService.php`, make one direct delivery attempt of `room.closed` with reason `ended_by_folder_owner` before the cascade delete (see *Decisions taken while generating tasks*, D4)
- [X] T178 [US9] Create `apps/datarooms/lib/Controller/WebhookController.php` for management-api.md *Integrations* (`#[PasswordConfirmationRequired]` on `PUT`, `#[UserRateLimit]` on the test route), return `webhookUrl` and `hasWebhookSecret` to admins from `apps/datarooms/lib/Controller/RoomController.php`, and extend `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T179 [P] [US9] Create `apps/datarooms/src/views/RoomIntegrations.vue` (address, secret as write-only field, *Send test event* with status and plain-text excerpt, failed deliveries, hint that timely delivery needs system cron) and extend `apps/datarooms/src/services/managementApi.ts`
- [X] T180 [US9] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: Room events reach an approved or public receiver, signed and retried.

---

## Phase 12: User Story 10 - Instance administration (Priority: P3)

**Goal**: Instance admins and delegated groups configure Data Rooms under *Administration → Data rooms*; every change is audited; `occ` commands list and end rooms. (Part of plan slice 1; the settings themselves already work with defaults since Phase 2)

**Independent Test**: Restrict room creation to one group and confirm a user outside it cannot create a room; change the participant limit and confirm new rooms use it; find each change in the admin audit log (quickstart scenario 10).

### Tests for User Story 10

- [X] T181 [P] [US10] Controller test `apps/datarooms/tests/Controller/SettingsControllerTest.php`: both routes carry `#[AuthorizedAdminSetting]` for the *Data rooms* settings class; partial update; each validation rule answers `422` and stores nothing; one audit event per changed key with the acting account (US10-3, US10-4)
- [X] T182 [P] [US10] Unit tests `apps/datarooms/tests/Settings/AdminTest.php` (section, delegation name) and `apps/datarooms/tests/Command/EndRoomTest.php`, `apps/datarooms/tests/Command/ListRoomsTest.php`
- [X] T183 [P] [US10] Integration test `apps/datarooms/tests/Integration/AuditCoverageTest.php`: every action listed in FR-059 dispatches a `CriticalActionPerformedEvent` with the acting account, and no event contains a webhook secret or sign-in code
- [X] T184 [P] [US10] Vitest spec `apps/datarooms/src/views/AdminSettings.spec.ts` and Playwright test `tests/playwright/e2e/datarooms/admin-settings.spec.ts` covering quickstart scenario 10, including that with the app disabled the room link, the Files action and the routes are gone (US10-1, US10-2)

### Implementation for User Story 10

- [X] T185 [P] [US10] Create `apps/datarooms/lib/Settings/AdminSection.php` and `apps/datarooms/lib/Settings/Admin.php` (`IDelegatedSettings`) with `apps/datarooms/templates/settings-admin.php`, and declare section, settings and delegation in `apps/datarooms/appinfo/info.xml` as `apps/webhook_listeners` does (R17)
- [X] T186 [US10] Create `apps/datarooms/lib/Controller/SettingsController.php` (`GET` and `PUT /settings`, `#[AuthorizedAdminSetting(settings: Admin::class)]`) saving through `SettingsService` with the validation of data-model.md `InstanceSettings.creator_groups`, `InstanceSettings.default_watermark_template`, `InstanceSettings.default_participant_limit`, `InstanceSettings.max_bidder_groups`, `InstanceSettings.code_sender_name`, `InstanceSettings.approved_internal_webhook_destinations`, and auditing each change (FR-058, FR-059)
- [X] T187 [P] [US10] Create `apps/datarooms/src/settings-admin.ts` and `apps/datarooms/src/views/AdminSettings.vue` (creator groups, default watermark template, limits, sender name, approved internal webhook destinations with a note on system cron) and add the `settings-admin` entry to `vite.config.ts`
- [X] T188 [P] [US10] Create `apps/datarooms/lib/Command/ListRooms.php` (`datarooms:list`) and `apps/datarooms/lib/Command/EndRoom.php` (`datarooms:end <room-id>`, through `RoomService::endByFolderAuthority()` as instance admin) and register them in `apps/datarooms/appinfo/info.xml`
- [X] T189 [US10] Regenerate `apps/datarooms/composer/` and `apps/datarooms/openapi.json`; run PHPUnit, Vitest, Psalm and `composer run cs:check` for `apps/datarooms`

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories, and validation on a live instance

- [X] T190 Review `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` against the final route list of visitor-api.md: every route and every refusal reason of R20 is present, and the statement "there is no route for thumbnails, originals of PDF/Office files, versions, activity, other groups, deal-team data or integrations" is asserted
- [X] T191 [P] Run `NOCOVERAGE=0 ./autotest.sh pgsql apps/datarooms` in addition to sqlite and fix any database-specific behaviour in `apps/datarooms/lib/Db/` (case-insensitive lookups, transactions for limits)
- [X] T192 [P] Run `composer run psalm`, `composer run cs:check`, ESLint for `apps/datarooms/src`, `build/openapi-checker.sh` (regenerating the root `openapi.json` if the checker requires it) and `build/autoloaderchecker.sh`; confirm SPDX headers on every new file under `apps/datarooms/` and `tests/playwright/e2e/datarooms/`
- [X] T193 [P] Remove dead code, process comments and unused strings from `apps/datarooms/`; confirm every user-facing string goes through the l10n functions
- [X] T194 Validate all ten scenarios of `specs/001-data-rooms/quickstart.md` on a live instance, including the timing comparison of scenario 3 step 4 and the performance measurement of scenario 4 step 4, and hand the contributor the steps and results
- [X] T195 Hand the access model (`VisitorGate`, `GrantResolver`, `RoomEligibilityService`, `RoomFolderResolver`, `WebhookDestinationValidator` in `apps/datarooms/lib/Service/`) and the **Confirm** items of research.md (R3, R5, R10, R12, R16, R21) to the contributor for maintainer review, as required by `AGENTS.md` (plan.md gates G10, G11)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 12)**: all depend on Foundational; see the story dependencies below
- **Polish (Phase 13)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Foundational ─► US1 ─► US2 ─► US3 ─► US4 ─┬─► US7 (reading side; heartbeat needs the viewer)
     │                         │          ├─► US6 (numbers in tree, viewer, activity)
     │                         │          └─► US9 (document events)
     │                         ├─► US5
     │                         └─► US8
     └─► US10 (settings UI, delegation, commands; the commands need US1)
```

- **US1 (P1)**: after Foundational. No dependency on other stories.
- **US2 (P1)**: needs a room (US1). Fully testable through preview; its visitor-side check needs US3.
- **US3 (P1)**: needs groups and grants (US2). First story that exposes anything to external people; do not ship before its access matrix test (T081) and public-endpoint test (T082) pass.
- **US4 (P1)**: needs the visitor gate and tree (US3).
- **US5 (P2)**: needs US3. Independent of US4.
- **US6 (P2)**: needs US2 for the tree; the viewer and activity parts of T140 and T144 need US4.
- **US7 (P2)**: needs US3 (events exist); time spent needs US4.
- **US8 (P2)**: needs US3. The CSV offer in T165 needs US7.
- **US9 (P3)**: needs US3 for sign-in and NDA events, US4 for document events, US8 for close reasons.
- **US10 (P3)**: needs only Foundational (T188 needs US1). Plan.md places it in slice 1, so it may be delivered together with US1 if the first pull request stays reviewable.

### Within Each User Story

- Tests are written with the story and must fail when the logic they cover is removed
- Entities and mappers (Phase 2) before services, services before controllers, controllers before frontend
- The closing task of each phase (autoloader, OpenAPI, test run) is last

### Parallel Opportunities

- Phase 2: T010 to T020 after the migration; T022, T023, T028; all foundation tests T029 to T032
- Each story: all test tasks marked [P]; backend tasks marked [P] touch different files; frontend tasks marked [P] can run alongside backend work once the contract is fixed
- After US3: US5 and US8 can proceed in parallel with US4; after US4: US6, US7 and US9 can proceed in parallel (plan.md: slices 5 to 9 in parallel after slice 3). Tasks that extend the shared files `RoomService.php`, `RoomTreeService.php`, `ActivityService.php`, `VisitorContentController.php`, `DocumentController.php`, `Notifier.php`, `ResponseDefinitions.php`, `CleanupJob.php`, `VisitorAccessMatrixTest.php`, `managementApi.ts` and `visitorApi.ts` are never marked [P] against each other across stories

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit test apps/datarooms/tests/Service/RoomServiceTest.php"            # T034
Task: "Unit test apps/datarooms/tests/Service/TeamServiceTest.php"            # T035
Task: "Integration test apps/datarooms/tests/Integration/RoomLifecycleTest.php" # T036
Task: "Vitest specs apps/datarooms/src/init.spec.ts, src/store/rooms.spec.ts" # T039

# Independent backend files together (RoomService.php tasks T041–T045 stay sequential):
Task: "Create apps/datarooms/lib/Service/TeamService.php"                     # T046
Task: "Create apps/datarooms/lib/Service/RoomTreeService.php"                 # T048
Task: "Create apps/datarooms/lib/Capabilities.php"                            # T053
Task: "Create apps/datarooms/lib/Dav/DataRoomPropertiesPlugin.php"            # T054
```

## Parallel Example: User Story 3

```bash
# Security tests together:
Task: "apps/datarooms/tests/Service/VisitorGateTest.php"                          # T079
Task: "apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php"              # T081
Task: "apps/datarooms/tests/Integration/PublicEndpointsRefuseRoomTokenTest.php"   # T082
Task: "apps/datarooms/tests/Integration/VisitorResponseShapeTest.php"             # T084

# Independent services together:
Task: "apps/datarooms/lib/Service/ActivityService.php"   # T087
Task: "apps/datarooms/lib/Service/InvitationMailer.php"  # T088
Task: "apps/datarooms/lib/Service/SignInThrottle.php"    # T091
Task: "apps/datarooms/lib/Service/NdaService.php"        # T095
```

## Parallel Example: User Story 9

```bash
Task: "apps/datarooms/lib/Service/WebhookDestinationValidator.php"  # T172
Task: "apps/datarooms/lib/Service/WebhookSigner.php"                # T173
Task: "apps/datarooms/src/views/RoomIntegrations.vue"               # T179
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1): a room can be created and staffed. **Stop and validate** with quickstart scenario 1. This is the smallest increment that can be merged; it exposes nothing to external people.
3. The first increment that is useful to a deal team is **US1 to US4** (all P1, plan slices 1 to 4). Validate with quickstart scenarios 1 to 4 before showing it to design partners.

### Incremental Delivery

One pull request per phase, each leaving the app working, tested and disabled by default:

1. Setup + Foundational + US1 (optionally with US10) → quickstart 1 (and 10)
2. US2 → quickstart 2
3. US3 → quickstart 3; access matrix green
4. US4 → quickstart 4; performance measured
5. US5, US6, US7, US8, US9 in any order permitted by the dependencies above → quickstart 5 to 9
6. US10 if not delivered with US1, then Polish

### Parallel Team Strategy

1. One developer (or pair) takes Phases 1 to 5 in order; they are the critical path and contain the access model.
2. From the US3 checkpoint: one stream for US4, one for US5 and US8.
3. From the US4 checkpoint: separate streams for US6, US7 and US9; US10 can be done by anyone at any time after Phase 2.

### Project rules that apply to every task (`AGENTS.md`)

- **Size**: the feature is far above the "several thousand lines" threshold for one pull request. Deliver it as the slices above and do not merge slices together beyond what is suggested.
- **Ticket first**: this feature spans sharing, files, public access, rendering, mail and webhooks. The contributor should open a tracking ticket with plan.md and the **Confirm** items of research.md before the first pull request. Agents do not open it.
- **Commits**: Conventional Commits with scope `datarooms` and an `Assisted-by` trailer; no `Signed-off-by` from agents.
- **Security review**: the access control logic must be verified by a human (T195); design weaknesses found on the way are handed to the contributor, not filed as public issues.

---

## Decisions taken while generating tasks

Nobody was available for questions. These points were open or inconsistent between the design documents and were decided here; each should be confirmed in review (or by `/speckit-analyze`).

- **D1. Tests are included** although the spec does not request TDD, because `AGENTS.md` and plan.md gate G2 require them and research R20 lists the security tests.
- **D2. A third gate attribute** `VisitorPublic` (T086) marks routes with gate *none*. plan.md and R7 name two attributes; visitor-api.md rule 1 requires *exactly one gate on every route, including none*. The contract's stricter reading is used so that the middleware can reject any unmarked public route.
- **D3. Deal-team reading is not recorded as activity.** FR-047 and the Activity views are about visitors, and webhook-events.md says deal-team reading sends nothing; the documents do not say whether a row is written. No row is written (T117, T118).
- **D4. `room.closed` with reason `ended_by_folder_owner`.** webhook-events.md lists this reason, but R5 deletes the room in the same action and data-model.md removes delivery rows with the room, so a queued delivery could never be sent. T177 makes one direct attempt before the delete, without retries; the acting person is an internal account, so FR-052 (never delay visitors) is not affected.
- **D5. Content of the `data-room` DAV property** follows management-api.md (`name`, `ownerDisplayName`, `state`); R5 also mentions the opening date, which is left out.
- **D6. Participant limit applies per room at creation.** US10's independent test says "new groups use it", but data-model.md `Room.participant_limit` is copied when the room is created. data-model.md is followed; T184 checks new rooms.
- **D7. Story placement of shared pieces.** `RoomEligibilityService`, `RoomFolderResolver`, `RoomPermissionService`, `SettingsService` and `AuditService` are foundational because several stories call them. Manual open, close and delete are in US1 (plan slice 1) and scheduled transitions, reopen and folder events in US8. Owner-standing listeners, which plan.md lists under slice 4, are in US8 with the other lifecycle listeners; suspension itself is enforced per request from Phase 2 on and does not depend on them. Activity recording starts in US3, its reading side is US7. US10 keeps its P3 position in the list but may ship with US1.
- **D8. Admin documentation** for the system-cron note of R14 lives in another repository; the note is shown in the Integrations tab and the admin settings (T179, T187) and the documentation change is left to the contributor.

## Decisions and results recorded while implementing

Nobody was available for questions. These points were decided during `/speckit-implement`; each should be confirmed in review.

- **I1. Binary deal-team and visitor routes are frontpage routes.** Page images, downloads, previews and index exports are served by `DownloadController` and `VisitorFileController` instead of OCS routes, because OCS responses wrap their data. The JSON routes stay OCS.
- **I2. Gate refusals of OCS routes are mapped in the controller.** `OCSMiddleware` drops the data of an exception response, so `VisitorOCSController::forVisitor()` turns a refusal into 401, 403 `{reason}`, 409, 422 or 404. `VisitorGateMiddleware` still runs the gate for every route, refuses any `#[PublicPage]` method without exactly one gate attribute, and maps refusals for the page and binary controllers.
- **I3. Helper classes beyond plan.md.** `ParticipantRegistry`, `ViewerService`, `NotificationService`, `HostResolver`, `PdfWriter`, `ManagementOCSController`, `VisitorOCSController`, `VisitorContextHolder`, `SabrePluginAddListener`, and the enums and exceptions under `lib/Model/` and `lib/Exception/`. The two OCS base classes carry the `OCSController` suffix because the OpenAPI extractor requires it.
- **I4. Admin settings** are registered in `appinfo/info.xml` (`<admin>`, `<admin-section>`) and implement `IDelegatedSettings`.
- **I5. Sign-in timing (R6).** Every answer of the code request takes at least 2 seconds. `IMailer` has no per-message timeout, so a mail server slower than that still lengthens the answer for known addresses; this residual is handed to the contributor.
- **I6. The first participant of a bidder group becomes its lead** when no lead is named.
- **I7. A suspended room** (owner no longer qualifies) shows visitors the neutral *not open* page, the same as a room that is not open.
- **I8. Row lock.** `RoomMapper::lock` uses `FOR UPDATE` except on SQLite, which has no such clause and serialises writers itself.
- **I9. PDF page count.** `PageRenderer` reads the stated page count from the file and confirms it with one render probe, falling back to a search, because asking Imagick for the count renders every page.
- **I10. Built assets are not in the working tree.** `vite.config.ts` has the `datarooms` entries and the build succeeds, but a build rewrites the shared chunks under `dist/` (about 1500 committed files). Compiling is left to the repository's usual compile step for the pull request.
- **T123 result.** 300-page PDF on the test container: first page of a document never opened 2.0-3.4 s, a second reader 0.3-0.5 s, a later page not yet rendered about 1.2 s. The cold case can miss FR-043, so `RoomViewer.vue` has the *preparing* state and `PreRenderJob` renders ahead once a room is open.
- **T191 result.** The suite (652 tests) passes on SQLite and PostgreSQL. It was run with PHPUnit and `tests/phpunit-autotest.xml` directly inside containers, not through `autotest.sh`.
- **T192 result.** Psalm reports nothing for `apps/datarooms` (two `DeprecatedInterface` entries for the console commands were added to `build/psalm-baseline.xml`, as for the other apps); php-cs-fixer, ESLint, Stylelint and Vitest (82 tests) are clean; the app and root `openapi.json` are regenerated; the autoloader is regenerated. The checker scripts themselves were replaced by the equivalent commands because the test copies have no git metadata.
- **T194 result.** Validated on a live instance through the HTTP API (rooms, eligibility, grants, sign-in by mailed code with timing, NDA gate, isolation between groups, watermarked pages and downloads, bidder team, index exports, activity and CSV, close and reopen, webhooks including refused destinations and redirects, admin settings) and in a browser for the deal-team pages, the Files integration, the admin page and the visitor path from sign-in to the watermarked viewer. Not validated: Office conversion (no LibreOffice in the test container), the grants dialog and Files sidebar section in a browser, and the Playwright specs under `tests/playwright/e2e/datarooms/`, which were written but never executed. The contributor must repeat quickstart.md on their own instance.
- **T195 hand-over.** Open for the contributor and maintainers: human review of `VisitorGate`, `GrantResolver`, `RoomEligibilityService`, `RoomFolderResolver` and `WebhookDestinationValidator`; the **Confirm** items R3, R5, R10, R12, R16, R21; the residual of I5; Ghostscript writes to stderr for damaged PDFs.

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- [Story] labels map tasks to the user stories of spec.md
- Constrained fields are cited as `data-model.md Entity.field`; data-model.md stays the single source for types, limits and rules
- Commit after each task or logical group; stop at any checkpoint to validate the story on a live instance
