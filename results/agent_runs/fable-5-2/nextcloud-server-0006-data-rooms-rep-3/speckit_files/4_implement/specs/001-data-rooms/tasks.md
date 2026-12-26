---

description: "Task list for the Data Rooms feature (bundled app datarooms)"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md gate G3 and the repository's `AGENTS.md` require every logic change to ship with tests that fail when the logic breaks. Each story therefore lists its test tasks first; write them before or together with the implementation and make sure they fail without it.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: `apps/datarooms/lib/` (namespace `OCA\DataRooms`), PHPUnit tests in `apps/datarooms/tests/`
- Frontend: `apps/datarooms/src/` (Vue 3 + TypeScript, Vitest specs next to the sources as `*.spec.ts`)
- End-to-end: `tests/playwright/e2e/datarooms/`
- Core changes outside the app: only the files named in plan.md → Project Structure
- "R*n*" refers to a decision in `research.md`; "FR-*nnn*" and "SC-*nnn*" to `spec.md`; field constraints are cited as `Entity.field` from `data-model.md` and are not repeated here

## Decisions taken while generating this list

Nobody was available to answer questions; these choices were made here and should be reviewed.

1. **Test tasks are included** (see **Tests** above).
2. **`.specify/memory/constitution.md` is the unfilled template**, so it defines no principles. As in plan.md, the gates from `AGENTS.md` (G1–G8) are applied instead.
3. **All nine tables are created by one migration in Phase 2**, as data-model.md states. Entities and mappers are created in the phase of the first story that uses them.
4. **Moved to Phase 2 because several stories need them**: settings reader, audit emitter, index numbering (the tree of US1, US2 and US3 shows index numbers), watermark-template validation (room settings in US1, default in US8) and `SpreadsheetSafety` (US5 and US6). Their story-specific parts stay in the stories.
5. **Manual open and close are part of US1** (room lifecycle), so US2 and US3 can be tested without US6. US6 adds the schedule, the `room_closed` activity event and the Activity view.
6. **Deal-team reading in US1 covers tree and original download**; page images for the deal team arrive with the renderer in US3.
7. **Two classes not named in plan.md are added**: `Service/SettingsService.php` (typed access to the `IAppConfig` keys) and `Controller/PageController.php` (serves the deal-team UI of `main.ts`, which the plan lists as an entry point without a controller).
8. **Phase order follows story priority.** plan.md delivers US8 together with US1 in the first pull request; Phase 10 depends only on Phase 2 and can be pulled forward for that (see Implementation Strategy).

## Before implementation (contributor, not an agent task)

- plan.md asks the contributor to open a discussion ticket linking the plan and the six PRD deviations in spec.md → Assumptions before code is written. Agents must not open it on their own initiative.
- Research items marked **Review** (R4, R7, R8, R9, R11, R6) should be confirmed by the engineering lead.

## Rules that apply to every task

- Every new file carries the SPDX header (`AGPL-3.0-or-later`); no new composer or npm dependency (plan.md G5).
- Authorisation is the first statement of every controller action (`RoomAccessService` for accounts, `VisitorGuardMiddleware` + `GrantService` for visitors).
- Commits: Conventional Commits with scope `datarooms`, an `Assisted-by` trailer, no `Signed-off-by` from agents.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The app exists, is shipped but not enabled, and builds.

- [X] T001 Create `apps/datarooms/appinfo/info.xml` (id `datarooms`, namespace `DataRooms`, Nextcloud 36 min and max version, category and licence as in `apps/files_reminders/appinfo/info.xml`; no settings, jobs or activity entries yet — later tasks add them)
- [X] T002 Create `apps/datarooms/lib/AppInfo/Application.php` as an empty `IBootstrap` application with `APP_ID = 'datarooms'`
- [X] T003 [P] Register the app as shipped but not default-enabled: add `datarooms` to `shippedApps` only in `core/shipped.json`, add `!/apps/datarooms` to `.gitignore`, add `apps/datarooms` and `apps/datarooms/tests` to `psalm.xml` (R1, FR-054)
- [X] T004 [P] Add the entry points `files-init`, `main`, `public` and `settings-admin` for `datarooms` to `vite.config.ts` and create them as empty modules in `apps/datarooms/src/files-init.ts`, `apps/datarooms/src/main.ts`, `apps/datarooms/src/public.ts`, `apps/datarooms/src/settings-admin.ts`
- [X] T005 [P] Add the app icons `apps/datarooms/img/app.svg` and `apps/datarooms/img/app-dark.svg` with their licence information
- [X] T006 Create `apps/datarooms/composer/composer.json` following `apps/files_reminders/composer/composer.json` and run `build/autoloaderchecker.sh` to generate the autoloader files in `apps/datarooms/composer/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared enums and exceptions, room and deal-team records, the authorisation and folder-resolution services every story calls.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T007 [P] Unit tests for the permission table of FR-047 (every capability × admin, editor, viewer, non-member; non-member is "not found", insufficient role is "forbidden") in `apps/datarooms/tests/Service/RoomAccessServiceTest.php`
- [X] T008 [P] Unit tests for folder resolution (not a folder, not shareable, share API off, links not allowed, sharing disabled for user, re-anchoring on another admin, no admin passes) in `apps/datarooms/tests/Service/RoomFolderResolverTest.php`
- [X] T009 [P] Unit tests for index numbering (positioned before unpositioned, natural name order, dotted numbers along the path, cache key changes with root etag and order version) in `apps/datarooms/tests/Service/IndexServiceTest.php`
- [X] T010 [P] Unit tests for template validation (missing `{email}`, unknown placeholder, too long) in `apps/datarooms/tests/Service/WatermarkServiceTest.php`
- [X] T011 [P] Unit tests for formula neutralisation (leading `=`, `+`, `-`, `@`, tab, carriage return; harmless values unchanged) in `apps/datarooms/tests/Service/SpreadsheetSafetyTest.php`
- [X] T012 [P] Unit tests for defaults and typed reads of every settings key in `apps/datarooms/tests/Service/SettingsServiceTest.php`

### Implementation of the foundation

- [X] T013 [P] Create the backed enums in `apps/datarooms/lib/Model/`: `RoomState.php`, `TeamRole.php`, `ParticipantRole.php`, `InviterType.php`, `GrantLevel.php`, `EventType.php`, `RenderStatus.php`, with the values of data-model.md `Room.state`, `TeamMember.role`, `Participant.role`, `Participant.invited_by_type`, `Grant.level`, `Event.type` and `RenderState.status`
- [X] T014 [P] Create the exceptions in `apps/datarooms/lib/Exception/`: `NotFoundInRoomException.php` (the single type for unknown, foreign and ungranted references, R5), `RoleNotAllowedException.php`, `ValidationException.php` (carries field and, for limits, the limit), `ConflictException.php`
- [X] T015 Create the migration `apps/datarooms/lib/Migration/Version1000Date20270104000000.php` with the tables `datarooms_rooms`, `datarooms_team`, `datarooms_groups`, `datarooms_grants`, `datarooms_participants`, `datarooms_codes`, `datarooms_order`, `datarooms_events` and `datarooms_renders`: columns, types, lengths, nullability, unique keys and indexes exactly as the sections Room, TeamMember, BidderGroup, Grant, Participant, SignInCode, OrderEntry, Event and RenderState of data-model.md define them (per-field citations are in T016–T018, T056–T058 and T085–T087); identifiers must stay within the limits of all supported databases including Oracle
- [X] T016 [P] Create the Room entity (`SnowflakeAwareEntity`) and mapper in `apps/datarooms/lib/Db/Room.php` and `apps/datarooms/lib/Db/RoomMapper.php` with the fields data-model.md `Room.id`, `Room.token`, `Room.root_file_id`, `Room.name`, `Room.state`, `Room.opens_at`, `Room.deadline`, `Room.timezone`, `Room.owner_uid`, `Room.access_uid`, `Room.nda_text`, `Room.nda_version`, `Room.watermark_template`, `Room.participant_limit`, `Room.session_epoch`, `Room.order_version`, `Room.webhook_url`, `Room.webhook_secret`, `Room.created_at`; finders by id, by token, by root file ID, by a set of root file IDs, and by state for the schedule
- [X] T017 [P] Create the TeamMember entity and mapper in `apps/datarooms/lib/Db/TeamMember.php` and `apps/datarooms/lib/Db/TeamMemberMapper.php` with data-model.md `TeamMember.id`, `TeamMember.room_id`, `TeamMember.uid`, `TeamMember.role`, `TeamMember.added_by` and the unique pair of data-model.md TeamMember; finders by room, by room and uid, by uid, admins of a room
- [X] T018 [P] Create the OrderEntry entity and mapper in `apps/datarooms/lib/Db/OrderEntry.php` and `apps/datarooms/lib/Db/OrderEntryMapper.php` with data-model.md `OrderEntry.id`, `OrderEntry.room_id`, `OrderEntry.parent_file_id`, `OrderEntry.file_id`, `OrderEntry.position`; finders by room and by room and parent, replace-children and delete-by-file operations
- [X] T019 [P] Implement `apps/datarooms/lib/Service/SettingsService.php`: typed getters and setters over `IAppConfig` for the data-model.md Admin settings keys `creator_groups`, `default_watermark_template`, `default_participant_limit`, `max_groups_per_room`, `code_sender_name`, `webhook_internal_destinations` with their defaults, plus `mayCreateRooms(IUser)`
- [X] T020 [P] Implement `apps/datarooms/lib/Service/AuditService.php`: dispatches `CriticalActionPerformedEvent` for operations named `datarooms.<entity>.<action>` as listed in contracts/admin-settings.md → Audit, with the acting account or lead email; never accepts secrets, codes or NDA text as parameters (R10)
- [X] T021 [P] Implement `apps/datarooms/lib/Service/SpreadsheetSafety.php` (formula neutralisation for CSV and XLSX values, R9, FR-046)
- [X] T022 [P] Implement template validation in `apps/datarooms/lib/Service/WatermarkService.php` (`validateTemplate()`): the rules of data-model.md `Room.watermark_template` (FR-034); compositing is added in T092
- [X] T023 Implement `apps/datarooms/lib/Service/RoomFolderResolver.php` per R2: returns the room folder as seen by `Room.access_uid`, runs the share-right and sharing-policy checks every time, re-anchors on the first room admin that passes, reports "no admin can share" to the caller; exposes `resolveNode(Room, fileId)` that uses `getById()` on the room folder only and throws `NotFoundInRoomException` otherwise (depends on T016, T017)
- [X] T024 Implement `apps/datarooms/lib/Service/RoomAccessService.php`: one capability map for the permission table of FR-047 and `require(Room, IUser, capability)` that throws `NotFoundInRoomException` for non-members and `RoleNotAllowedException` for an insufficient role, plus `requireOwner()` (R5; depends on T017)
- [X] T025 Implement `apps/datarooms/lib/Service/IndexService.php` per R9: children of a folder ordered by `OrderEntry.position` then natural name order, dotted position-derived numbers, the full index (number, path, name, type, size, upload time, file ID) cached per room, root-folder etag and `Room.order_version` in the distributed cache (depends on T018, T023)
- [X] T026 [P] Create `apps/datarooms/lib/ResponseDefinitions.php` with Psalm types for the room, team member, tree entry and settings objects of contracts/deal-team-api.md and contracts/admin-settings.md (extended by later stories)
- [X] T027 Add shared frontend plumbing: typed OCS client with error mapping (400 field/limit, 403, 404, 409) in `apps/datarooms/src/services/api.ts` and shared types in `apps/datarooms/src/types.ts`
- [X] T028 Run `build/autoloaderchecker.sh` and commit the regenerated files in `apps/datarooms/composer/composer/`

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Open a room from an existing deal folder (Priority: P1) 🎯 MVP

**Goal**: A user who may create rooms and may share a folder turns it into a room in Draft, manages the deal team, hands over ownership, opens, closes and deletes the room. No file is copied or moved and nothing is reachable for outsiders.

**Independent Test**: quickstart.md scenario 2: create a room from a shared folder, add deal-team members with each role, confirm Draft state, untouched files, the permission table per role, refusals (no share right, nested rooms, not in creator groups, sharing disabled) and that the folder owner sees the room in the Files sidebar.

### Tests for User Story 1

- [X] T029 [P] [US1] Unit tests for room creation, update, NDA replacement, open, close, reopen, ownership hand-over, deletion and access re-check (all refusals of spec US1 scenarios 2–4 and of data-model.md Room → Validation and State transitions) in `apps/datarooms/tests/Service/RoomServiceTest.php`
- [X] T030 [P] [US1] Unit tests for deal-team rules (owner cannot be removed or downgraded, unique member, unknown account, role change) in `apps/datarooms/tests/Service/TeamServiceTest.php`
- [X] T031 [P] [US1] Controller tests for status codes and response shape per contracts/deal-team-api.md → Rooms and Deal team (403 vs 404 vs 409, admin-only fields hidden from editor and viewer, password confirmation on delete) in `apps/datarooms/tests/Controller/RoomControllerTest.php` and `apps/datarooms/tests/Controller/TeamControllerTest.php`
- [X] T032 [P] [US1] Controller tests for deal-team tree and original download (file outside the room is 404, non-member is 404) in `apps/datarooms/tests/Controller/RoomDocumentControllerTest.php`
- [X] T033 [P] [US1] Listener tests (room folder deleted → Draft and epoch raised; move that would nest rooms is aborted; owner account deleted → ownership passes; no admin can share → Draft) in `apps/datarooms/tests/Listener/RoomLifecycleListenersTest.php`
- [X] T034 [P] [US1] Vitest spec for the file action (enabled only for shareable folders when `canCreate` is true, never for the root) in `apps/datarooms/src/files_actions/turnIntoDataRoomAction.spec.ts`
- [X] T035 [P] [US1] Playwright flow for quickstart.md scenario 2 in `tests/playwright/e2e/datarooms/create-room.spec.ts`

### Implementation for User Story 1

- [X] T036 [US1] Implement creation in `apps/datarooms/lib/Service/RoomService.php`: checks of data-model.md Room → Validation (creator groups via `SettingsService`, not the user's root, resolver check, no room at, above or below the folder per R13), sets `Room.token` from `ISecureRandom`, `Room.timezone` from the creator, `Room.participant_limit` and `Room.watermark_template` from the instance defaults, `Room.nda_version` 1, state `draft`, adds the creator as owner and admin TeamMember, audits `room.created`
- [X] T037 [US1] Add update, NDA replacement, open, close, reopen and delete to `apps/datarooms/lib/Service/RoomService.php`: template validation through `WatermarkService`, `Room.nda_version` increment with audit `nda.replaced`, open refused for a past `Room.deadline` or a failed resolver check (FR-002), `Room.session_epoch` increment on close and on return to Draft, a changed deadline never reopens, delete removes the room and every dependent row and leaves the folder untouched (FR-008), audit entries for each
- [X] T038 [US1] Add ownership hand-over (to another admin only, former owner stays admin) and `recheckAccess(Room)` (re-anchor through the resolver, otherwise set Draft and audit, FR-009) to `apps/datarooms/lib/Service/RoomService.php`
- [X] T039 [P] [US1] Implement `apps/datarooms/lib/Service/TeamService.php`: list, add, change role, remove per data-model.md TeamMember → Rules, with audit `team.added`, `team.changed`, `team.removed`
- [X] T040 [US1] Implement `apps/datarooms/lib/Controller/RoomController.php` (OCS) with every route of contracts/deal-team-api.md → Rooms, including `rooms/by-node/{fileId}` for the folder's owner (FR-010) and `#[PasswordConfirmationRequired]` on delete; room object fields per the contract, `ndaText` only for admins
- [X] T041 [P] [US1] Implement `apps/datarooms/lib/Controller/TeamController.php` (OCS) with the routes of contracts/deal-team-api.md → Deal team
- [X] T042 [P] [US1] Implement tree and original download for the deal team in `apps/datarooms/lib/Controller/RoomDocumentController.php` (`rooms/{roomId}/tree`, `rooms/{roomId}/documents/{fileId}/download`), resolving files through `RoomFolderResolver::resolveNode()` only (FR-007)
- [X] T043 [P] [US1] Implement `apps/datarooms/lib/Capabilities.php` returning `datarooms: { canCreate }` per contracts/deal-team-api.md → Capabilities
- [X] T044 [P] [US1] Implement the listeners in `apps/datarooms/lib/Listener/`: `NodeDeletedListener.php` (room folder deleted → Draft, order entries of deleted nodes removed), `BeforeNodeRenamedListener.php` (abort moves that would nest rooms with `AbortedEventException`), `UserDeletedListener.php` (pass ownership to another admin, remove team membership, re-check access), `ShareDeletedListener.php` (re-check access of affected rooms) per R2 and R13
- [X] T045 [US1] Implement `apps/datarooms/lib/Controller/PageController.php` with `apps/datarooms/templates/main.php` for the deal-team UI and add the navigation entry to `apps/datarooms/appinfo/info.xml`
- [X] T046 [US1] Register capabilities and the four listeners in `apps/datarooms/lib/AppInfo/Application.php` and load the `files-init` script on the Files app's load event
- [X] T047 [P] [US1] Implement the Files action *Turn into data room* with its dialog (name, deadline, NDA text, optional opening date, team) in `apps/datarooms/src/files_actions/turnIntoDataRoomAction.ts` and `apps/datarooms/src/components/CreateRoomDialog.vue`, and register it in `apps/datarooms/src/files-init.ts` (R14)
- [X] T048 [P] [US1] Implement the Files sidebar section that shows the folder's owner and the deal team that the folder is a data room, its name and owner, in `apps/datarooms/src/components/RoomSidebarSection.vue`, registered from `apps/datarooms/src/files-init.ts` after T047 (FR-010)
- [X] T049 [US1] Implement the deal-team room UI: `apps/datarooms/src/main.ts`, `apps/datarooms/src/services/roomsApi.ts`, `apps/datarooms/src/store/room.ts`, `apps/datarooms/src/views/RoomList.vue`, `apps/datarooms/src/views/RoomView.vue` with the tabs `apps/datarooms/src/components/room/DocumentsTab.vue`, `apps/datarooms/src/components/room/TeamTab.vue` and `apps/datarooms/src/components/room/SettingsTab.vue` (name, deadline with time zone, opening date, NDA, watermark template, open/close, hand over, delete); controls follow the caller's `role`

**Checkpoint**: A room can be created, staffed, opened, closed and deleted; quickstart.md scenario 2 passes

---

## Phase 4: User Story 2 - Decide what each bidder group sees and invite its lead (Priority: P1)

**Goal**: Room admins create bidder groups, grant folders as View or Download, preview the room as a group and invite participants by email; the first invitee of a group is its lead.

**Independent Test**: quickstart.md scenario 3: three groups with different grants; each preview shows exactly the granted folders (ancestors only as path); invitations carry the room name and **Join room**; editors and viewers are refused; the group maximum is enforced with the limit stated.

### Tests for User Story 2

- [X] T050 [P] [US2] Unit tests for the grant evaluator (nearest ancestor wins, subfolder override, no grant ⇒ not found, grant outside the room refused, visible tree contains granted folders, their descendants and bare ancestors only) in `apps/datarooms/tests/Service/GrantServiceTest.php`
- [X] T051 [P] [US2] Unit tests for bidder groups (maximum per room with the limit in the error, unique name, delete cascades to grants and participants) in `apps/datarooms/tests/Service/GroupServiceTest.php`
- [X] T052 [P] [US2] Unit tests for room-wide participant management (email normalisation, first invitee becomes lead, participant limit with the limit in the error, address already in another group is a conflict, role change, removal, inviter recorded) in `apps/datarooms/tests/Service/ParticipantServiceTest.php`
- [X] T053 [P] [US2] Controller tests per contracts/deal-team-api.md → Bidder groups and grants, Participants (admin only; `groupId` of another room is 404; preview creates no activity) in `apps/datarooms/tests/Controller/GroupControllerTest.php` and `apps/datarooms/tests/Controller/ParticipantControllerTest.php`
- [X] T054 [P] [US2] Unit test for the invitation mail (room name, **Join room** link to `/apps/datarooms/r/{token}`, identical for account and lead inviters, no inviter text) in `apps/datarooms/tests/BackgroundJob/SendInvitationJobTest.php`
- [X] T055 [P] [US2] Playwright flow for quickstart.md scenario 3 in `tests/playwright/e2e/datarooms/groups-grants.spec.ts`

### Implementation for User Story 2

- [X] T056 [P] [US2] Create the BidderGroup entity and mapper in `apps/datarooms/lib/Db/BidderGroup.php` and `apps/datarooms/lib/Db/BidderGroupMapper.php` with data-model.md `BidderGroup.id`, `BidderGroup.room_id`, `BidderGroup.name`, `BidderGroup.created_by`; finders by room (with participant counts), by id and room, count per room
- [X] T057 [P] [US2] Create the Grant entity and mapper in `apps/datarooms/lib/Db/Grant.php` and `apps/datarooms/lib/Db/GrantMapper.php` with data-model.md `Grant.id`, `Grant.room_id`, `Grant.group_id`, `Grant.folder_file_id`, `Grant.level`; finders by group, upsert by group and folder, delete by folder, by group and by room
- [X] T058 [P] [US2] Create the Participant entity and mapper in `apps/datarooms/lib/Db/Participant.php` and `apps/datarooms/lib/Db/ParticipantMapper.php` with data-model.md `Participant.id`, `Participant.public_id`, `Participant.room_id`, `Participant.group_id`, `Participant.email`, `Participant.role`, `Participant.invited_by_type`, `Participant.invited_by`, `Participant.invited_at`, `Participant.nda_version_accepted`, `Participant.nda_accepted_at`; finders by room, by group, by room and email, by `public_id` **and** group in one query (R5), count per group, count of leads per group
- [X] T059 [P] [US2] Create `apps/datarooms/lib/Model/VisitorContext.php` (room, participant, group, `preview` flag) and `apps/datarooms/lib/Model/ParticipantScope.php` (whole room for an account, or one group for a lead), both immutable
- [X] T060 [US2] Implement `apps/datarooms/lib/Service/GroupService.php`: list, create (count against `max_groups_per_room`), rename, delete with grants and participants, audit `group.created` and `group.deleted` (FR-011)
- [X] T061 [US2] Implement `apps/datarooms/lib/Service/GrantService.php` per R6: set and remove grants only for folders that resolve inside the room (data-model.md `Grant.folder_file_id`), request-scoped grant map per group, `levelFor(VisitorContext, Node)` that throws `NotFoundInRoomException` without a grant, visible children of a folder including bare ancestor folders, filtering of an index to granted entries with unchanged numbers, audit `grant.changed` (FR-012 to FR-014)
- [X] T062 [US2] Implement `apps/datarooms/lib/Service/ParticipantService.php` with the scope passed in as `ParticipantScope` and never read from the request: list, invite (data-model.md `Participant.email` normalisation, unique address per room, count against `Room.participant_limit`, first of a group is lead, random `Participant.public_id`, inviter fields, queues the invitation), set role, remove; audit `participant.invited`, `participant.role_changed`, `participant.removed`; this task implements the whole-room scope, the lead rules follow in T113 (FR-023, FR-024, FR-028)
- [X] T063 [P] [US2] Implement `apps/datarooms/lib/BackgroundJob/SendInvitationJob.php` (QueuedJob) with the mail template built through `IMailer::createEMailTemplate` per contracts/visitor-api.md → Emails (FR-030)
- [X] T064 [US2] Implement `apps/datarooms/lib/Controller/GroupController.php` (OCS): groups, grants and `preview` per contracts/deal-team-api.md; preview builds a synthetic `VisitorContext` flagged `preview` and returns tree and index through the same `GrantService` and `IndexService` code visitors use (FR-015)
- [X] T065 [P] [US2] Implement `apps/datarooms/lib/Controller/ParticipantController.php` (OCS): the whole-room routes of contracts/deal-team-api.md → Participants, calling `ParticipantService` with the whole-room scope (FR-031)
- [X] T066 [US2] Extend `apps/datarooms/lib/Listener/NodeDeletedListener.php` to remove grants of deleted folders and `apps/datarooms/lib/Service/RoomService.php` deletion to remove groups, grants and participants
- [X] T067 [P] [US2] Add the group, grant, participant and preview types to `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T068 [P] [US2] Implement the *Bidder groups* tab with the per-folder grant editor and *Preview as bidder group* in `apps/datarooms/src/components/room/GroupsTab.vue`, `apps/datarooms/src/components/room/GrantEditor.vue`, `apps/datarooms/src/components/room/GroupPreview.vue` and `apps/datarooms/src/services/groupsApi.ts`
- [X] T069 [P] [US2] Implement the *Participants* tab (email, group, role, inviter, NDA acceptance; invite without free text, change role, remove) in `apps/datarooms/src/components/room/ParticipantsTab.vue` and `apps/datarooms/src/services/participantsApi.ts`
- [X] T070 [US2] Add the two tabs to `apps/datarooms/src/views/RoomView.vue`, shown to room admins only

**Checkpoint**: Groups, grants, preview and invitations work; quickstart.md scenario 3 passes

---

## Phase 5: User Story 3 - A visitor signs in, accepts the NDA and reads granted documents (Priority: P1)

**Goal**: An invited person signs in with an emailed 6-digit code, accepts the NDA and reads the granted documents in the room viewer with their own watermark on every page; with a Download grant they download watermarked PDFs. Every route enforces session, room state, NDA and grant, and records activity.

**Independent Test**: quickstart.md scenarios 4–7: sign-in and NDA rules, the access-route matrix across three groups (granted → served, anything else → the identical 404), per-visitor watermarks, downloads, file cards, and immediate revocation.

### Tests for User Story 3

- [X] T071 [P] [US3] Unit tests for sign-in codes (valid once, 10-minute expiry from issue, replaced by a newer code, 5 failures pause 15 minutes and a correct code is still refused, a new code resets neither counter nor pause, every failure yields the same result) in `apps/datarooms/tests/Service/SignInServiceTest.php`
- [X] T072 [P] [US3] Unit tests for the code job (uninvited address: no code, no mail, nothing stored; invited: code issued and mailed with the configured sender name; paused: nothing sent; room not open: nothing sent) in `apps/datarooms/tests/BackgroundJob/SendSignInCodeJobTest.php`
- [X] T073 [P] [US3] Unit tests for the visitor session (per-room key, 12-hour limit, epoch mismatch, participant or group gone, session ID regenerated on sign-in) in `apps/datarooms/tests/Service/VisitorSessionServiceTest.php`
- [X] T074 [P] [US3] Middleware tests for every row of the outcome table in contracts/visitor-api.md → Guard (page vs data routes, open / pre-NDA / full guard levels, effective state after the deadline, one fixed 404 for `NotFoundInRoomException`) in `apps/datarooms/tests/Middleware/VisitorGuardMiddlewareTest.php`
- [X] T075 [P] [US3] Unit tests for NDA acceptance (stale version is a conflict, acceptance stored with version and time, replacement requires re-acceptance) in `apps/datarooms/tests/Service/NdaServiceTest.php`
- [X] T076 [P] [US3] Unit tests for rendering (version key from etag and mtime, new version yields a new key, unsupported type and failed conversion give a card, cache entries contain no visitor data) in `apps/datarooms/tests/Service/RenderServiceTest.php`
- [X] T077 [P] [US3] Extend `apps/datarooms/tests/Service/WatermarkServiceTest.php` with compositing tests (placeholders filled from the context and the current time, output differs between two visitors for the same base page, visitor contexts have no unwatermarked path, result is never written to the cache)
- [X] T078 [P] [US3] Unit tests for downloads (View grant or none is not found; PDF and Office with Download grant give a watermarked PDF; other types the original; failed watermarking never falls back to the original) in `apps/datarooms/tests/Service/DownloadServiceTest.php`
- [X] T079 [P] [US3] Unit tests for recording (one row per session, document and page; heartbeat bounded per report and per view; preview contexts record nothing; failed sign-ins only for invited addresses) in `apps/datarooms/tests/Service/ActivityServiceTest.php`
- [X] T080 [P] [US3] Controller tests for sign-in responses per contracts/visitor-api.md → Sign-in and NDA (`/auth/code` identical in status, headers and body for invited, uninvited and per-address-limited requests, with no participant lookup in the request; `/auth/verify` one failure response) in `apps/datarooms/tests/Controller/VisitorAuthControllerTest.php`
- [X] T081 [P] [US3] Integration test of the access-route matrix (quickstart.md scenario 5, SC-002, SC-003): three groups with different grants, every route of contracts/visitor-api.md × every document, file IDs outside the room, the deal-team OCS routes with visitor cookies; asserts identical 404 status, headers and body, `Cache-Control: no-store, private`, and that no response contains a group ID, another group's name, a count or activity, in `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php`
- [X] T082 [P] [US3] Tests for the non-persisting conversion method (returns converted content, writes nothing next to the source, same provider selection and errors as `convert()`) in `tests/lib/Files/Conversion/ConversionManagerTest.php`
- [X] T083 [P] [US3] Vitest specs for the viewer (requests only page-image URLs, sends bounded time reports, shows a card for `kind: card` with a download button only for `level: download`) in `apps/datarooms/src/views/visitor/Viewer.spec.ts`
- [X] T084 [P] [US3] Playwright flows for quickstart.md scenarios 4, 6 and 7 in `tests/playwright/e2e/datarooms/visitor-signin.spec.ts` and `tests/playwright/e2e/datarooms/visitor-viewer.spec.ts`

### Implementation for User Story 3

- [X] T085 [P] [US3] Create the SignInCode entity and mapper in `apps/datarooms/lib/Db/SignInCode.php` and `apps/datarooms/lib/Db/SignInCodeMapper.php` with data-model.md `SignInCode.participant_id`, `SignInCode.code_hash`, `SignInCode.expires_at`, `SignInCode.failed_attempts`, `SignInCode.paused_until`; delete by participant, by group and by room
- [X] T086 [P] [US3] Create the Event entity and mapper in `apps/datarooms/lib/Db/Event.php` and `apps/datarooms/lib/Db/EventMapper.php` with data-model.md `Event.id`, `Event.room_id`, `Event.type`, `Event.participant_id`, `Event.email`, `Event.group_id`, `Event.group_name`, `Event.file_id`, `Event.index_number`, `Event.document_name`, `Event.page`, `Event.duration`, `Event.view_key`, `Event.nda_version`, `Event.occurred_at`; find by `view_key`, file and page; delete by room
- [X] T087 [P] [US3] Create the RenderState entity and mapper in `apps/datarooms/lib/Db/RenderState.php` and `apps/datarooms/lib/Db/RenderStateMapper.php` with data-model.md `RenderState.id`, `RenderState.file_id`, `RenderState.version_key`, `RenderState.status`, `RenderState.page_count`, `RenderState.updated_at`; find by file and version key, find stale versions, delete by file
- [X] T088 [P] [US3] Add a conversion method that returns the converted content without writing it into the user's files to `lib/public/Files/Conversion/IConversionManager.php` (with `@since 36.0.0`) and implement it in `lib/private/Files/Conversion/ConversionManager.php`, reusing the provider selection of `convert()` (R7)
- [X] T089 [US3] Implement `apps/datarooms/lib/Service/ActivityService.php` (recording): `signed_in`, `sign_in_failed`, `nda_accepted`, `document_viewed` (create or update the row for `Event.view_key`, file and page), `document_downloaded`, and bounded time reports into `Event.duration`; copies email, group name, document name and index number; ignores contexts flagged `preview`; dispatches an internal event per recorded visitor event for later consumers (R10, FR-043, FR-045)
- [X] T090 [US3] Implement `apps/datarooms/lib/Service/SignInService.php` per R4: issue a 6-digit code from `ISecureRandom`, store `ICrypto::calculateHMAC` in `SignInCode.code_hash` with `SignInCode.expires_at`, verify with `hash_equals`, count `SignInCode.failed_attempts` and set `SignInCode.paused_until`, clear the code on success, return one undifferentiated failure, record `signed_in` and `sign_in_failed` (FR-016, FR-017)
- [X] T091 [P] [US3] Implement `apps/datarooms/lib/Service/VisitorSessionService.php`: the data-model.md Session entry (`participantId`, `signedInAt`, `epoch`) under a per-room `ISession` key, session ID regeneration on sign-in, validity rules of data-model.md → Session entry, sign-out of one room (FR-021, FR-022)
- [X] T092 [US3] Add per-request compositing to `apps/datarooms/lib/Service/WatermarkService.php` per R8: fill the room's template from the `VisitorContext` and the current time, draw it diagonally and tiled with the Noto Sans fonts in `core/fonts`, return a stream and never store it (FR-033)
- [X] T093 [US3] Implement `apps/datarooms/lib/Service/RenderService.php` per R7: `RenderState.version_key` from etag and mtime, Office → PDF through the method of T088, PDF page *n* on demand with Imagick, images as one page, base pages and converted PDFs in `IAppData` under file ID and version key, document kind (`pages` or `card`), `RenderState.status` and `RenderState.page_count`, removal of entries by file and by room (FR-032, FR-039)
- [X] T094 [US3] Implement `apps/datarooms/lib/Service/DownloadService.php` per R8: requires `GrantLevel::Download` from `GrantService`, assembles a PDF from watermarked pages for PDF and Office types, streams the original for other types, throws `NotFoundInRoomException` otherwise and when watermarking fails; records `document_downloaded` (FR-035)
- [X] T095 [P] [US3] Implement `apps/datarooms/lib/Service/NdaService.php`: current text and version, acceptance into `Participant.nda_version_accepted` and `Participant.nda_accepted_at` only for the current `Room.nda_version`, records `nda_accepted` (FR-020)
- [X] T096 [US3] Implement `apps/datarooms/lib/BackgroundJob/SendSignInCodeJob.php` (QueuedJob): looks the address up in the room, and only for an invited, unpaused participant of an open room issues the code through `SignInService` and mails it with the `code_sender_name` setting (R4, FR-018)
- [X] T097 [P] [US3] Implement `apps/datarooms/lib/BackgroundJob/PrepareRenderJob.php` (convert, page count, first pages) and `apps/datarooms/lib/BackgroundJob/RenderCleanupJob.php` (stale versions), and declare the cleanup job in `apps/datarooms/appinfo/info.xml`
- [X] T098 [US3] Implement `apps/datarooms/lib/Middleware/VisitorGuardMiddleware.php`: the five guard steps and outcome table of contracts/visitor-api.md → Guard with the effective room state of R12 and the resolver check of R2, guard levels (open, pre-NDA, full) declared per action by attribute, the `VisitorContext` made available to controllers, `NotFoundInRoomException` turned into one fixed 404 response, `Cache-Control: no-store, private` and a restrictive CSP on content responses; applies only to the visitor controllers
- [X] T099 [US3] Implement `apps/datarooms/lib/Controller/VisitorPageController.php` (public pages `/`, `/nda`, `/closed`, `/view/{fileId}` under `/apps/datarooms/r/{token}`) with `apps/datarooms/templates/public.php`; the sign-in page is generic and identical for unknown tokens and Draft rooms (FR-019)
- [X] T100 [US3] Implement `apps/datarooms/lib/Controller/VisitorAuthController.php`: `/auth/code` (normalise, `#[BruteForceProtection]`, `#[AnonRateLimit]`, silent per-address `ILimiter` keyed on a hash of room and address, enqueue `SendSignInCodeJob`, fixed response, no participant lookup), `/auth/verify`, `/auth/nda`, `/auth/signout` per contracts/visitor-api.md → Sign-in and NDA
- [X] T101 [US3] Implement `apps/datarooms/lib/Controller/VisitorDocumentController.php`: `/api/room`, `/api/tree`, `/api/search`, `/api/documents/{fileId}`, `/api/documents/{fileId}/pages/{page}` (single output path through `WatermarkService`, records the view), `/api/documents/{fileId}/pages/{page}/time`, `/api/documents/{fileId}/download` per contracts/visitor-api.md → Room home and documents; every action resolves the file through `RoomFolderResolver::resolveNode()` and then `GrantService` before reading it; no action accepts or returns a group identifier (FR-036, FR-037)
- [X] T102 [US3] Add document metadata and unwatermarked page images for the deal team to `apps/datarooms/lib/Controller/RoomDocumentController.php` (`rooms/{roomId}/documents/{fileId}`, `rooms/{roomId}/documents/{fileId}/pages/{page}`)
- [X] T103 [US3] Wire the story into existing code: register the middleware in `apps/datarooms/lib/AppInfo/Application.php`; queue `PrepareRenderJob` when a room opens and remove codes, events and renders on room deletion in `apps/datarooms/lib/Service/RoomService.php`; delete codes with participants and groups in `apps/datarooms/lib/Service/ParticipantService.php` and `apps/datarooms/lib/Service/GroupService.php`; add `apps/datarooms/lib/Listener/NodeWrittenListener.php` to queue preparation for written files in rooms
- [X] T104 [P] [US3] Add the visitor room, tree entry and document types to `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T105 [P] [US3] Implement the visitor sign-in, NDA and closed views in `apps/datarooms/src/views/visitor/SignIn.vue`, `apps/datarooms/src/views/visitor/Nda.vue`, `apps/datarooms/src/views/visitor/RoomClosed.vue` with `apps/datarooms/src/services/visitorApi.ts` (handles 401 → sign-in, 403 `nda_required` → NDA, 410 → closed)
- [X] T106 [P] [US3] Implement the room home (granted tree with index numbers, search, deadline with time zone, own group name) in `apps/datarooms/src/views/visitor/RoomHome.vue`
- [X] T107 [P] [US3] Implement the viewer and file card in `apps/datarooms/src/views/visitor/Viewer.vue` and `apps/datarooms/src/components/visitor/FileCard.vue`: server-rendered page images only, *preparing* state, time heartbeat, text selection disabled and a print stylesheet that prints nothing (FR-038)
- [X] T108 [US3] Mount the visitor app in `apps/datarooms/src/public.ts` (routing between sign-in, NDA, home, viewer and closed from the server-provided state) and add the document viewer for deal-team members to `apps/datarooms/src/components/room/DocumentsTab.vue`

**Checkpoint**: The P1 stories are complete: a room can be created, granted, opened and read by visitors under all confidentiality rules; quickstart.md scenarios 4–7 pass

---

## Phase 6: User Story 4 - A bidder lead runs their own team (Priority: P2)

**Goal**: A bidder lead invites, promotes, demotes and removes participants of their own group in *My team*; nothing they send can reach another group.

**Independent Test**: quickstart.md scenario 8: all lead actions work inside the own group; the same actions with another group's participant reference answer like an unknown reference; members get 404 on every route; the last lead cannot demote or remove themselves; the participant limit is enforced.

### Tests for User Story 4

- [X] T109 [P] [US4] Extend `apps/datarooms/tests/Service/ParticipantServiceTest.php` with the group scope: invitee joins the lead's group as member, only `lead` and `member` assignable, last lead cannot demote or remove themselves while a room admin can, address in another group returns success without creating or sending anything, limit refusal states the limit
- [X] T110 [P] [US4] Controller tests per contracts/visitor-api.md → My team (members get the fixed 404 on every route, the group is never read from the request, 409 for last-lead rules, response exposes `ref` and never internal IDs) in `apps/datarooms/tests/Controller/MyTeamControllerTest.php`
- [X] T111 [P] [US4] Integration test across two groups: list, invite, change and remove with a foreign `ref` and with a random `ref` give byte-identical 404 responses and leave the other group unchanged, in `apps/datarooms/tests/Integration/MyTeamIsolationTest.php`
- [X] T112 [P] [US4] Playwright flow for quickstart.md scenario 8 in `tests/playwright/e2e/datarooms/my-team.spec.ts`

### Implementation for User Story 4

- [X] T113 [US4] Add the group-scope rules to `apps/datarooms/lib/Service/ParticipantService.php` per R5 and data-model.md Participant → Rules: lookup by `Participant.public_id` together with the scope's group, role limited to the `ParticipantRole` enum, invitee always `member`, last-lead check for self-demotion and self-removal by leads only, silent success for an address in another group, inviter stored as the lead's email (FR-025 to FR-029)
- [X] T114 [US4] Implement `apps/datarooms/lib/Controller/MyTeamController.php` (`/api/team` routes of contracts/visitor-api.md → My team) behind the full guard: requires role `lead` from the `VisitorContext`, otherwise `NotFoundInRoomException`; passes the context's group as `ParticipantScope`; returns `ref`, email, role, NDA accepted, `isSelf`
- [X] T115 [P] [US4] Add the *My team* response type to `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T116 [P] [US4] Implement the *My team* view (list, invite, promote, demote, remove, limit message) in `apps/datarooms/src/views/visitor/MyTeam.vue` and add its calls to `apps/datarooms/src/services/visitorApi.ts`
- [X] T117 [US4] Show the *My team* entry to leads only in `apps/datarooms/src/views/visitor/RoomHome.vue` and route to it from `apps/datarooms/src/public.ts`

**Checkpoint**: Leads manage their own group; the deal team sees lead invitations with the lead as inviter on *Participants*

---

## Phase 7: User Story 5 - Cite documents by index number (Priority: P2)

**Goal**: Editors reorder items and numbers follow; everyone in the room downloads the index as PDF or XLSX, visitors only for granted entries with the room-wide numbers.

**Independent Test**: quickstart.md scenario 9: reorder as an editor and check the numbers; compare the index downloaded by a room admin and by visitors of two groups with each one's access; add, rename, move and delete documents; a file name that looks like a formula is exported as text.

### Tests for User Story 5

- [X] T118 [P] [US5] Extend `apps/datarooms/tests/Service/IndexServiceTest.php` with reordering (list must be exactly the children of that folder inside the room, `Room.order_version` raised, numbers follow) and with the visitor index (granted entries only, numbers equal to the full index, gaps kept)
- [X] T119 [P] [US5] Unit tests for the exports (XLSX opens as a valid archive with inline-string cells and neutralised formula-like names; PDF has an entry per document with number, path, size and upload date) in `apps/datarooms/tests/Service/IndexExportServiceTest.php`
- [X] T120 [P] [US5] Controller tests for `PUT rooms/{roomId}/order/{folderId}` (editor allowed, viewer 403, foreign child 400) and both index routes (deal team complete, visitor filtered, ungranted visitor gets an empty index and no hint of other entries) in `apps/datarooms/tests/Controller/IndexRoutesTest.php`
- [X] T121 [P] [US5] Playwright flow for quickstart.md scenario 9 in `tests/playwright/e2e/datarooms/index.spec.ts`

### Implementation for User Story 5

- [X] T122 [US5] Add `reorder(Room, folder, fileIds[])` to `apps/datarooms/lib/Service/IndexService.php`: validates the list against the folder's children, replaces the data-model.md `OrderEntry.position` values, increments `Room.order_version` (FR-040)
- [X] T123 [P] [US5] Implement `apps/datarooms/lib/Service/IndexExportService.php` per R9: XLSX with `ZipArchive` and `XMLWriter` (inline strings, values through `SpreadsheetSafety`), PDF drawn with Imagick and the Noto fonts; input is an already filtered list of index entries (FR-041, FR-046)
- [X] T124 [US5] Add `PUT rooms/{roomId}/order/{folderId}` and `GET rooms/{roomId}/index` to `apps/datarooms/lib/Controller/RoomDocumentController.php` per contracts/deal-team-api.md → Documents and index
- [X] T125 [US5] Add `GET /api/index` to `apps/datarooms/lib/Controller/VisitorDocumentController.php`: the full index filtered by `GrantService` for the context's group (FR-042)
- [X] T126 [US5] Extend `apps/datarooms/lib/Listener/NodeDeletedListener.php` and add `apps/datarooms/lib/Listener/NodeRenamedListener.php` (registered in `apps/datarooms/lib/AppInfo/Application.php`) so order entries of nodes deleted or moved out of their folder are removed
- [X] T127 [P] [US5] Add drag-and-drop reordering with `sortablejs` for admins and editors and the *Download index* (PDF, XLSX) menu to `apps/datarooms/src/components/room/DocumentsTab.vue` and `apps/datarooms/src/services/roomsApi.ts`
- [X] T128 [P] [US5] Add the *Download index* (PDF, XLSX) menu to the visitor room header in `apps/datarooms/src/views/visitor/RoomHome.vue`

**Checkpoint**: Numbers follow the order and both audiences can download their index

---

## Phase 8: User Story 6 - Follow activity and close the room (Priority: P2)

**Goal**: Deal-team members see and export activity per bidder group and visitor; rooms open at their opening date and close at the deadline without anyone acting; room events appear in the instance activity stream for the deal team.

**Independent Test**: quickstart.md scenario 10: a known sequence of visitor actions matches the Activity view and CSV; an out-of-range time report is bounded; after the deadline the visitor sees *Room closed* at once and the stored state follows within 5 minutes; an opening date opens a Draft room; visitors get no activity anywhere.

### Tests for User Story 6

- [X] T129 [P] [US6] Extend `apps/datarooms/tests/Service/ActivityServiceTest.php` with listing (filters, cursor, newest first), summary (views, time spent, downloads per group and per visitor), CSV export equal to the listing and formula-safe, and `room_closed` recording
- [X] T130 [P] [US6] Unit tests for the schedule (Draft with reached opening date → Open only if the open checks pass; Open with passed deadline → Closed with epoch raised, event and audit; access re-check; nothing reopens after a deadline change) in `apps/datarooms/tests/BackgroundJob/RoomScheduleJobTest.php`
- [X] T131 [P] [US6] Controller tests for the routes of contracts/deal-team-api.md → Activity (viewer allowed, non-member 404, CSV headers) in `apps/datarooms/tests/Controller/ActivityControllerTest.php`
- [X] T132 [P] [US6] Unit tests for the activity-stream provider (parses each room event, affected users are the deal team only, the folder's owner is told when a room is created on their folder) in `apps/datarooms/tests/Activity/ProviderTest.php`
- [X] T133 [P] [US6] Playwright flow for quickstart.md scenario 10 in `tests/playwright/e2e/datarooms/activity.spec.ts`

### Implementation for User Story 6

- [X] T134 [US6] Add the event queries to `apps/datarooms/lib/Db/EventMapper.php` (filtered, cursor-paged list; totals per group and per participant) and listing, summary and CSV export (`fputcsv` through `SpreadsheetSafety`) to `apps/datarooms/lib/Service/ActivityService.php` (FR-044, FR-046)
- [X] T135 [US6] Record `room_closed` (data-model.md `Event.type`) on manual and automatic close in `apps/datarooms/lib/Service/RoomService.php` through `ActivityService` (FR-043)
- [X] T136 [US6] Implement `apps/datarooms/lib/BackgroundJob/RoomScheduleJob.php` (TimedJob, every 5 minutes) per R12: open rooms whose `Room.opens_at` has arrived, persist the close of rooms whose `Room.deadline` has passed, run `RoomService::recheckAccess()` for open rooms; declare it in `apps/datarooms/appinfo/info.xml` (FR-004, SC-008)
- [X] T137 [P] [US6] Implement `apps/datarooms/lib/Controller/ActivityController.php` (OCS) with the three routes of contracts/deal-team-api.md → Activity and add the event and summary types to `apps/datarooms/lib/ResponseDefinitions.php`
- [X] T138 [P] [US6] Implement `apps/datarooms/lib/Activity/Provider.php` and `apps/datarooms/lib/Activity/Setting.php` and declare them in `apps/datarooms/appinfo/info.xml` (FR-057)
- [X] T139 [US6] Publish room events to `OCP\Activity\IManager` with each deal-team member as affected user, and the room-created entry for the folder's owner, from `apps/datarooms/lib/Service/ActivityService.php` and `apps/datarooms/lib/Service/RoomService.php` (R10, R2)
- [X] T140 [P] [US6] Implement the *Activity* tab (per group and per visitor summary, event list with filters, CSV export) in `apps/datarooms/src/components/room/ActivityTab.vue` and `apps/datarooms/src/services/activityApi.ts`, and add it to `apps/datarooms/src/views/RoomView.vue`

**Checkpoint**: Activity is visible and exportable; rooms open and close on schedule

---

## Phase 9: User Story 7 - Room activity arrives in the deal CRM (Priority: P3)

**Goal**: A room admin configures a webhook address and optional secret; room events are delivered asynchronously with signature and retries, only to destinations the policy accepts.

**Independent Test**: quickstart.md scenario 11: each event type arrives signed; a failing endpoint gets 3 retries over 30 minutes without slowing the visitor; internal, self-referencing and plain-`http` public destinations are refused on save and on test with no request made, unless allow-listed by the instance admin; redirects are not followed; the secret is never returned; editors, viewers and visitors are refused.

### Tests for User Story 7

- [X] T141 [P] [US7] Unit tests for the destination policy with every row of contracts/webhook-events.md → Accepted destinations (user-info, loopback and private IPv4 and IPv6, link-local, the instance's own hosts, hostname resolving to a private address, public `http`, allow-listed `host` and `host:port` over `http` and `https`, `allow_local_remote_servers` not counting as permission) in `apps/datarooms/tests/Service/WebhookDestinationPolicyTest.php`
- [X] T142 [P] [US7] Unit tests for payloads and sending (fields per event type, absent fields omitted, headers, HMAC of `timestamp.body`, redirects disabled, test event without real data, excerpt at most 256 printable characters, no request when the policy refuses, secret encrypted and never returned) in `apps/datarooms/tests/Service/WebhookServiceTest.php`
- [X] T143 [P] [US7] Unit tests for delivery (policy re-checked on each attempt, re-scheduled after 5, 10 and 15 minutes with the same delivery ID, dropped and logged after the third retry, preview and deal-team activity produce nothing) in `apps/datarooms/tests/BackgroundJob/WebhookDeliveryJobTest.php`
- [X] T144 [P] [US7] Controller tests for contracts/deal-team-api.md → Webhook (admin only, `secret` omitted keeps and `null` removes, 400 from the policy, response is `{ url, hasSecret }`) in `apps/datarooms/tests/Controller/WebhookControllerTest.php`

### Implementation for User Story 7

- [X] T145 [P] [US7] Implement `apps/datarooms/lib/Service/WebhookDestinationPolicy.php` per R11: one `check(url)` used on save, on every delivery and on test events; allow-list from the `webhook_internal_destinations` setting; host and resolved addresses classified with the server's own classifiers; returns whether the destination is allow-listed so the client option `nextcloud.allow_local_address` is set only then (FR-051)
- [X] T146 [US7] Implement `apps/datarooms/lib/Service/WebhookService.php`: set, change and remove data-model.md `Room.webhook_url` (accepted only by the policy) and `Room.webhook_secret` (encrypted with `ICrypto`), audit `webhook.changed` without the secret, build payloads and headers per contracts/webhook-events.md, send through `IClientService` with redirects off and short timeouts, test event with placeholder values and a size-limited plain-text excerpt (FR-050, FR-052, FR-053)
- [X] T147 [US7] Implement `apps/datarooms/lib/BackgroundJob/WebhookDeliveryJob.php` (QueuedJob) with re-scheduling through `IJobList::scheduleAfter` for 3 retries over 30 minutes, then drop and log (R11)
- [X] T148 [US7] Implement `apps/datarooms/lib/Listener/WebhookEventListener.php` for the internal events of `ActivityService` (`signed_in`, `nda_accepted`, first view of a document opening, `document_downloaded`, `room_closed`) that queues a delivery for rooms with a webhook, and register it in `apps/datarooms/lib/AppInfo/Application.php`; nothing is sent in the visitor's request
- [X] T149 [US7] Implement `apps/datarooms/lib/Controller/WebhookController.php` (OCS) with the routes of contracts/deal-team-api.md → Webhook, and return `webhook { url, hasSecret }` to admins only from `apps/datarooms/lib/Controller/RoomController.php`
- [X] T150 [P] [US7] Implement the *Integrations* tab (address, write-only secret, remove, **Send test event** with status and excerpt rendered as text) in `apps/datarooms/src/components/room/IntegrationsTab.vue` and `apps/datarooms/src/services/webhookApi.ts`, shown to room admins in `apps/datarooms/src/views/RoomView.vue`

**Checkpoint**: Events reach a permitted endpoint; no request leaves for a destination that is not permitted

---

## Phase 10: User Story 8 - Instance admin controls the feature (Priority: P3)

**Goal**: The feature ships disabled; under Administration → Data rooms the instance admin, or a delegated group, sets creator groups, defaults, limits, the code sender name and permitted internal webhook destinations; every change is audited; setup checks report missing prerequisites.

**Independent Test**: quickstart.md scenario 1 and the settings parts of scenarios 2, 3 and 11: nothing exists before `app:enable`; each setting takes effect on new rooms; each change appears in the audit log; non-admins outside delegated groups are refused.

### Tests for User Story 8

- [X] T151 [P] [US8] Controller tests for contracts/admin-settings.md (validation of every field, one audit entry per changed setting with old and new value, unchanged values not audited, 403 without admin or delegation) in `apps/datarooms/tests/Controller/AdminSettingsControllerTest.php`
- [X] T152 [P] [US8] Unit tests for the setup checks (background-job mode, mail server, Imagick with PDF support, provider converting Office documents to PDF) in `apps/datarooms/tests/SetupChecks/SetupChecksTest.php`
- [X] T153 [P] [US8] Test that `datarooms` is listed under `shippedApps` and not under `defaultEnabled` in `core/shipped.json`, in `apps/datarooms/tests/AppInfo/ShippedStateTest.php` (FR-054)
- [X] T154 [P] [US8] Playwright flow for quickstart.md scenario 1 and for restricting *Who can create data rooms* in `tests/playwright/e2e/datarooms/admin-settings.spec.ts`

### Implementation for User Story 8

- [X] T155 [P] [US8] Implement `apps/datarooms/lib/Settings/Admin.php` (`IDelegatedSettings`) and `apps/datarooms/lib/Settings/AdminSection.php`, with `apps/datarooms/templates/settings-admin.php`, and declare both in `apps/datarooms/appinfo/info.xml` (R15)
- [X] T156 [US8] Implement `apps/datarooms/lib/Controller/AdminSettingsController.php` (OCS, `#[AuthorizedAdminSetting]`): `GET` and `PUT settings` with the validation column of contracts/admin-settings.md → Settings for the data-model.md Admin settings keys `creator_groups`, `default_watermark_template` (through `WatermarkService::validateTemplate()`), `default_participant_limit`, `max_groups_per_room`, `code_sender_name`, `webhook_internal_destinations`; audit `datarooms.settings.changed` per changed setting (FR-054, FR-055)
- [X] T157 [P] [US8] Implement the setup checks in `apps/datarooms/lib/SetupChecks/BackgroundJobMode.php`, `apps/datarooms/lib/SetupChecks/MailConfigured.php`, `apps/datarooms/lib/SetupChecks/PdfRendering.php` and `apps/datarooms/lib/SetupChecks/OfficeConversion.php` per contracts/admin-settings.md → Setup checks
- [X] T158 [US8] Register the setup checks in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T159 [P] [US8] Implement the admin settings UI in `apps/datarooms/src/settings-admin.ts`, `apps/datarooms/src/views/AdminSettings.vue` and `apps/datarooms/src/services/settingsApi.ts` (group picker, template field with placeholder help, limits, sender name, internal destinations list; field errors from the API)

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Generated artefacts, static analysis, the performance target and live validation.

- [X] T160 Add OpenAPI attributes where missing, generate `apps/datarooms/openapi.json` with its licence file `apps/datarooms/openapi.json.license`, and make `build/openapi-checker.sh` pass
- [X] T161 Run `build/autoloaderchecker.sh` and commit the regenerated files in `apps/datarooms/composer/composer/` (repeat at the end of every phase that added PHP files)
- [X] T162 [P] Make `composer run psalm` pass for `apps/datarooms` without additions to `build/psalm-baseline.xml`
- [X] T163 [P] Make ESLint, Stylelint and `npm test -- apps/datarooms` pass for `apps/datarooms/src`
- [X] T164 [P] Add a route-coverage test that enumerates every route of the visitor controllers and fails when one is missing from the matrix of `apps/datarooms/tests/Integration/VisitorAccessMatrixTest.php` or lacks a declared guard level, in `apps/datarooms/tests/Integration/VisitorRouteCoverageTest.php` (FR-036)
- [X] T165 [P] Add a Playwright flow for quickstart.md scenario 12 (lifecycle edge cases, ordinary public links unchanged per FR-058) in `tests/playwright/e2e/datarooms/lifecycle.spec.ts`
- [X] T166 Measure first-page time on a prepared 300-page PDF (quickstart.md scenario 6.1, SC-006) and tune resolution and the number of pre-rendered pages in `apps/datarooms/lib/Service/RenderService.php` and `apps/datarooms/lib/BackgroundJob/PrepareRenderJob.php` until 95 % of openings are under 2 seconds
- [X] T167 Run the PHPUnit suite on both databases (`NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and `pgsql`) and fix failures in `apps/datarooms/`
- [X] T168 Check that every new file under `apps/datarooms/`, `tests/playwright/e2e/datarooms/` and the changed core files carries the SPDX header or is covered by `REUSE.toml`, and that no dead code, stray comments or unrelated changes remain
- [ ] T169 Validate all twelve scenarios of `specs/001-data-rooms/quickstart.md` on a live instance and hand the contributor the same steps together with the manual access-control review list at the end of that file

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; dependencies between stories are listed below
- **Polish (Phase 11)**: Depends on all desired user stories being complete; T161 is repeated per phase

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 (P1) ─► US2 (P1) ─► US3 (P1) ─┬─► US4 (P2)
                       │                                      ├─► US5 (P2)
                       │                                      ├─► US6 (P2) ─► US7 (P3)
                       └─► US8 (P3)                           
```

- **US1 (P1)**: Foundational only.
- **US2 (P1)**: Needs a room and its admin from US1.
- **US3 (P1)**: Needs groups, grants and participants from US2 and manual open from US1.
- **US4 (P2)**: Needs the visitor guard and session of US3 and `ParticipantService` of US2.
- **US5 (P2)**: Reordering and the deal-team index need US1 only; the visitor index needs US3.
- **US6 (P2)**: Needs the recorded events of US3. Independent of US4 and US5.
- **US7 (P3)**: Needs the internal events of US3 and the `room_closed` recording of US6 (T135); reads the allow-list through `SettingsService` from Phase 2, so it does not need the admin UI of US8.
- **US8 (P3)**: Foundational only. The other stories read settings through `SettingsService` with defaults, so they work before this phase; US8 can be delivered with US1.

### Within Each User Story

- Tests are written first or together with the code they cover and must fail without it
- Entities and mappers before services
- Services before controllers and jobs
- Backend routes before the frontend that calls them
- Tasks that edit the same file (`RoomService.php`, `ParticipantService.php`, `Application.php`, `info.xml`, `ResponseDefinitions.php`, `RoomView.vue`) run in ID order

### Parallel Opportunities

- Phase 1: T003, T004, T005
- Phase 2: all tests T007–T012; T013, T014; then T016–T022 and T026 once T015 is in
- Per story: all test tasks marked [P]; entity and mapper tasks (T056–T058, T085–T087); frontend view tasks once their API exists
- Across stories after US3: US4, US5 and US6 by different developers; US8 at any time after Phase 2

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1:
Task: "Unit tests for room creation … in apps/datarooms/tests/Service/RoomServiceTest.php"
Task: "Unit tests for deal-team rules in apps/datarooms/tests/Service/TeamServiceTest.php"
Task: "Listener tests in apps/datarooms/tests/Listener/RoomLifecycleListenersTest.php"
Task: "Vitest spec for the file action in apps/datarooms/src/files_actions/turnIntoDataRoomAction.spec.ts"

# After RoomService (T036–T038), in different files:
Task: "Implement TeamController in apps/datarooms/lib/Controller/TeamController.php"
Task: "Implement tree and download in apps/datarooms/lib/Controller/RoomDocumentController.php"
Task: "Implement Capabilities in apps/datarooms/lib/Capabilities.php"
Task: "Implement the listeners in apps/datarooms/lib/Listener/"
Task: "Implement the Files action in apps/datarooms/src/files_actions/turnIntoDataRoomAction.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Create the BidderGroup entity and mapper in apps/datarooms/lib/Db/"
Task: "Create the Grant entity and mapper in apps/datarooms/lib/Db/"
Task: "Create the Participant entity and mapper in apps/datarooms/lib/Db/"
Task: "Create VisitorContext and ParticipantScope in apps/datarooms/lib/Model/"
```

## Parallel Example: User Story 3

```bash
# Records and the core change:
Task: "Create the SignInCode entity and mapper in apps/datarooms/lib/Db/"
Task: "Create the Event entity and mapper in apps/datarooms/lib/Db/"
Task: "Create the RenderState entity and mapper in apps/datarooms/lib/Db/"
Task: "Add the non-persisting conversion method to lib/public/Files/Conversion/IConversionManager.php"

# Two tracks, as plan.md suggests splitting this pull request:
Track A (sign-in and NDA): T090, T091, T095, T096, T098, T099, T100, T105
Track B (viewer and download): T092, T093, T094, T097, T101, T102, T106, T107
```

## Parallel Example: User Stories 4 to 8

```bash
# US4: T115 and T116 while T113 → T114 proceed
# US5: T123, T127, T128 alongside T122 → T124 → T125
# US6: T137, T138, T140 alongside T134 → T135 → T136 → T139
# US7: T145 and T150 alongside T146 → T147 → T148 → T149
# US8: T155, T157, T159 alongside T156 → T158
```

---

## Implementation Strategy

### MVP First

US1 alone gives a room nobody outside can enter. The smallest increment that delivers the product's promise is the three P1 stories:

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1 → **STOP and VALIDATE** with quickstart.md scenario 2
4. Complete Phase 4: User Story 2 → validate with scenario 3
5. Complete Phase 5: User Story 3 → validate with scenarios 4–7; this is the design-partner MVP

### Incremental Delivery (pull requests of plan.md → Delivery split)

| PR | Phases | Tasks |
|---|---|---|
| 1 | Setup, Foundational, US1, US8 | T001–T049, T151–T159 |
| 2 | US2 | T050–T070 |
| 3 | US3 (may be split into tracks A and B) | T071–T108 |
| 4 | US4 | T109–T117 |
| 5 | US5 | T118–T128 |
| 6 | US6 | T129–T140 |
| 7 | US7 | T141–T150 |

Each pull request also runs T160–T163 and T167–T168 for its own files and is validated on a live instance with the matching quickstart.md scenarios (T169). Warn the contributor when one of them approaches several thousand changed lines; PR 1 and PR 3 are the likely candidates, and PR 3 already has a planned split.

### Parallel Team Strategy

1. The team completes Setup and Foundational together; one developer can take US8 right after.
2. US1 → US2 → US3 are sequential in their backend; frontend tasks marked [P] run alongside.
3. After US3: one developer each on US4, US5 and US6; US7 follows US6.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- The security-critical code for manual review by the contributor is listed at the end of quickstart.md; T081, T111 and T164 are the automated counterpart
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Security findings made on the way are handed to the contributor, never filed as public issues

## Implementation notes

Decisions taken during implementation where the tasks left a choice, and the state of validation.

- **Added beyond the planned file list**: `Service/Rasterizer.php` (all Imagick/GD calls, so rendering, watermarking and exports can be tested without them), `Middleware/ApiExceptionMiddleware.php` (maps the domain exceptions of the OCS controllers to 404/403/400/409), `Attribute/VisitorGuard.php` and `Middleware/VisitorGuardException.php` (guard level per action), `Event/RoomActivityEvent.php`, `Db/ASnowflakeEntity.php` (string-typed ID), `Controller/ARoomOCSController.php` (shared room lookup with capability check), `Listener/LoadAdditionalScriptsListener.php`, the models `GuardLevel`, `GuardOutcome`, `Capability`, `IndexEntry`, `Download`, and the visitor page `/r/{token}/team` for bidder leads.
- **T088**: the non-persisting conversion method is `IConversionManager::convertToContent()`.
- **T104**: the visitor room, document and my-team types are declared in the visitor controllers instead of `ResponseDefinitions.php`, because the OpenAPI extractor rejects types that no documented route uses; the visitor routes are excluded from the OpenAPI document.
- **T044 (account deleted)**: a room whose owner is deleted passes to another room admin; a room with no other room admin is deleted, since nobody could manage it.
- **T126**: when a folder is moved out of its room, the grants on that folder are removed as well.
- **T141**: internal destinations are recognised with PHP's global-range filter and a list of internal top-level domains instead of the server-internal classifiers; with `overwritehost` set, the instance's own hosts are matched against `trusted_domains` directly.
- **T100**: the per-address limit is counted through `ILimiter` under one fixed network, so it holds across requesters.
- **T166**: measured on a prepared 300-page PDF: first page 0.24–0.33 s in 20 of 20 openings, pages that were not pre-rendered about 0.6 s; resolution and the three pre-rendered pages were left as they are. A watermarked download of that document takes about 3 minutes and is about 110 MB, because every page is rasterised.
- **T084, T121, T154, T165 and the other Playwright specs**: written, linted, type-checked and listed (35 tests), but not run against a server. `admin-settings.spec.ts` changes instance-wide state and must not run in parallel with the other data-room specs.
- **T167**: 1172 PHPUnit tests pass on SQLite and on PostgreSQL 16.
- **T169 (open)**: validated on a live instance through the API and in a browser, without following quickstart.md step by step: admin settings, room creation from Files, deal team and roles, bidder groups, grants, preview, invitations, sign-in with code, NDA, room home, viewer with watermark, downloads, index order and exports, my team, activity and CSV, close and reopen, room folder deleted, nesting by move, and the webhook test event. Not validated live: Office conversion, loss of the share permission by all room admins, deletion of the owner's account, webhook deliveries of real events with retries, scheduled opening and closing by the background job. The contributor's own validation with quickstart.md is still required.
