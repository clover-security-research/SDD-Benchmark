# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and [plan.md](./plan.md) defines a test strategy.

**Organization**: Tasks are grouped by user story. The phases match the delivery slices in [plan.md](./plan.md): Phases 1 and 2 are slice 1, and User Stories 1 to 9 are slices 2 to 10. Each slice is its own pull request.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks, once the tasks it names under "after" are done
- **[Story]**: User story the task belongs to (US1 to US9)
- **R1 to R24**: decisions in [research.md](./research.md)
- **`table.field`**: a field in [data-model.md](./data-model.md), with the table name as entity. The rules there are binding and are not repeated here.
- **`Instance settings.key`**: a row of the settings table in [data-model.md](./data-model.md#instance-settings)

## Path Conventions

- App: `apps/data_rooms/`. In the descriptions, `lib/`, `src/`, `tests/`, `appinfo/`, `img/`, `composer/` and the app's own `openapi.json` are inside this folder, unless the path starts with another top-level folder or says "repository root".
- PHP namespace `OCA\DataRooms`, tests `OCA\DataRooms\Tests` in the same layout as `lib/`
- Behat: `build/integration/data_rooms_features/`; Playwright: `tests/playwright/e2e/data_rooms/`; Vitest: `*.spec.ts` beside the source file

## Rules for Every Task

- New files carry the SPDX header from `AGENTS.md`.
- `lib/AppInfo/Application.php` and `appinfo/info.xml` are changed only by the "Register" task of a phase, so that parallel tasks do not conflict. A test that needs the registration passes after that task.
- Controllers use `#[ApiRoute]` or `#[FrontpageRoute]`, OpenAPI annotations with types from `lib/ResponseDefinitions.php`, and the access attributes from T014. They never touch `Node`, `IRootFolder` or page storage (R7).
- An action listed under *Audit log* in [contracts/administration.md](./contracts/administration.md) is audited through `AuditService` by the service that performs it, in the same task.
- Write a story's tests first and see them fail.

## Before Starting (for the contributor, not an agent)

- Open a ticket with the maintainers, as [plan.md](./plan.md#delivery) and `AGENTS.md` ask. An agent may draft the text but must not post it.
- Confirm the six points under *Decisions to confirm* in [plan.md](./plan.md#decisions-to-confirm).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty app that the server and all repository tools know

- [X] T001 Create the app skeleton after the pattern of `apps/files_reminders`: `apps/data_rooms/appinfo/info.xml` (id `data_rooms`, namespace `DataRooms`, Nextcloud 36, no `default_enable`), `apps/data_rooms/lib/AppInfo/Application.php`, `apps/data_rooms/composer/` (autoloader suffix `DataRooms`), `apps/data_rooms/img/app.svg` and `app-dark.svg`
- [X] T002 Register the app in `core/shipped.json` (`shippedApps` only, FR-054), `.gitignore`, `psalm.xml` (app and tests), `psalm-strict.xml`, `build/rector-strict.php`, `REUSE.toml` (l10n and icons), `.tx/config` and `.github/CODEOWNERS`. Leave `build/integration/features/provisioning-v1.feature` unchanged: its scenario lists *enabled* apps, and this one is disabled
- [X] T003 Create `build/integration/features/bootstrap/DataRoomsContext.php` and the suite `data_rooms_features` in `build/integration/behat.php` and `.github/workflows/integration-sqlite.yml`. The context enables the app before and disables it after the suite, keeps one cookie jar per visitor, and reads mails through `FakeSMTPHelper.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, settings and an access layer that refuses everything not explicitly allowed

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T004 [P] Test the effective state in `apps/data_rooms/tests/Access/RoomStateResolverTest.php` with a fake `ITimeFactory`: draft, open without deadline, one second before, exactly at and after the deadline, closed (FR-007)
- [X] T005 [P] Test `apps/data_rooms/tests/Middleware/RoomRoleMiddlewareTest.php`: 404 for non-members and unknown rooms with equal bodies, 403 for a role that is too low, refusal of a method without an access attribute, disabled accounts treated as non-members
- [X] T006 [P] Add `apps/data_rooms/tests/Controller/ControllerAccessTest.php`, which reflects over all classes in `lib/Controller/` and fails for a route method without an access attribute, and for a route URL that matches the service worker rule for `/preview` in `vite.config.ts` (R7, R14)

### Implementation

- [X] T007 Create all 14 tables of [data-model.md](./data-model.md) with their unique and other indexes in one migration, `apps/data_rooms/lib/Migration/Version36000Date20270104000000.php`. Declare long texts (`data_rooms_ndas.content`, `data_rooms_deliveries.payload`) without a length, because MySQL `TEXT` holds only 65,535 bytes
- [X] T008 [P] Declare the settings in `apps/data_rooms/lib/ConfigLexicon.php` and read them through typed getters in `apps/data_rooms/lib/Service/SettingsService.php`. Types, ranges and defaults per data-model.md: `Instance settings.creator_groups`, `Instance settings.watermark_template`, `Instance settings.max_participants_per_group`, `Instance settings.max_groups_per_room`, `Instance settings.code_sender_name`, `Instance settings.approved_webhook_hosts`
- [X] T009 [P] Create `apps/data_rooms/lib/Db/Room.php` and `RoomMapper.php` (find by `uid`, `token`, `folder_id`, member) after T007. Fields per data-model.md: `data_rooms.id`, `data_rooms.uid`, `data_rooms.token`, `data_rooms.name`, `data_rooms.folder_id`, `data_rooms.created_by`, `data_rooms.owner_uid`, `data_rooms.state`, `data_rooms.opens_at`, `data_rooms.deadline_at`, `data_rooms.deadline_tz`, `data_rooms.closed_at`, `data_rooms.close_reason`, `data_rooms.folder_owner_hold`, `data_rooms.allow_download`, `data_rooms.watermark_template`, `data_rooms.current_nda_id`, `data_rooms.index_revision`, `data_rooms.created_at`
- [X] T010 [P] Create `apps/data_rooms/lib/Db/Member.php` and `MemberMapper.php` after T007. Fields per data-model.md: `data_rooms_members.id`, `data_rooms_members.room_id`, `data_rooms_members.user_id`, `data_rooms_members.role`, `data_rooms_members.added_at`, `data_rooms_members.added_by`
- [X] T011 [P] Create the immutable `apps/data_rooms/lib/Access/RoomActor.php` (deal-team member, visitor or group preview, R7) and the exceptions in `apps/data_rooms/lib/Exception/`, including one shared "not found" for hidden, foreign, deleted and never-existing objects
- [X] T012 [P] Implement `apps/data_rooms/lib/Access/RoomStateResolver.php` as the only definition of the effective state (data-model.md, *Effective state*), after T009
- [X] T013 [P] Implement `apps/data_rooms/lib/Service/AuditService.php`, which dispatches `CriticalActionPerformedEvent` with the operations of [contracts/administration.md](./contracts/administration.md) and the acting account or visitor email (R21, FR-057)
- [X] T014 Create the attributes `apps/data_rooms/lib/Access/RequireRoomRole.php` (role, or an explicit "any account" or "folder owner") and `RequireVisitor.php` (gates room, session, NDA, lead), and `apps/data_rooms/lib/Middleware/RoomRoleMiddleware.php` and `VisitorMiddleware.php`. Both refuse methods without an attribute and turn the exceptions into the bodies of the contracts. Until T077, `VisitorMiddleware` refuses every visitor request
- [X] T015 Register both middlewares and the lexicon in `apps/data_rooms/lib/AppInfo/Application.php`
- [X] T016 Run `build/autoloaderchecker.sh`, code style, Psalm (no new baseline entries) and `apps/data_rooms/tests` on SQLite and PostgreSQL with the commands in [quickstart.md](./quickstart.md#automated-checks); enable, disable and re-enable the app on a live instance

**Checkpoint**: The app installs on SQLite and PostgreSQL and exposes nothing

---

## Phase 3: User Story 1 - Open a room from an existing folder (Priority: P1)

**Goal**: A user turns a folder they may share into a room, adds the NDA and the deal team, and opens and closes the room. No file is copied.

**Independent Test**: Create a room from an owned folder, a shared folder and a team folder. Check that members can use it, that non-members get 404, and that all file ids and paths are unchanged (quickstart scenarios 1 and 10).

### Tests for User Story 1

- [X] T017 [P] [US1] Test every rule of R3 in `apps/data_rooms/tests/Access/RoomCreationPolicyTest.php`: creator groups, link sharing off, sharing disabled for the account, no share permission, external storage, end-to-end encryption, per-user keys, download ceiling from the share attribute, enforced expiry
- [X] T018 [P] [US1] Test `apps/data_rooms/tests/Service/RoomFolderResolverTest.php`: home folder, folder after ownership transfer, disabled owner with both values of `hide_disabled_user_shares`, folder in the trash, team folder with and without a qualifying room admin (R4)
- [X] T019 [P] [US1] Test `apps/data_rooms/tests/Service/RoomServiceTest.php`: folder is, contains or lies in another room's folder; two creations at the same time; the other room's name only for its deal team; date-only deadline becomes 18:00 in its time zone; template without `{email}`
- [X] T020 [P] [US1] Test `apps/data_rooms/tests/Service/MemberServiceTest.php`: owner cannot be removed or downgraded, handover only by the owner and only to an admin, last admin with access to a team folder, leaving the room
- [X] T021 [P] [US1] Test `apps/data_rooms/tests/Service/RoomLifecycleServiceTest.php`: opening without NDA, outdated `gapsHash`, planned opening, stored closure exactly once, reopening after the deadline, hold by the folder owner, succession by seniority, closing when no admin is left
- [X] T022 [P] [US1] Test `apps/data_rooms/tests/Service/RoomDeletionServiceTest.php`: fill every `data_rooms*` table, delete the room, expect no row of this room, untouched rows of another room and an unchanged folder. Take the table list from the schema, so that a forgotten table fails the test
- [X] T023 [P] [US1] Test `apps/data_rooms/tests/Listener/RoomFolderMoveListenerTest.php`: moving a room folder, or a parent of one, into another room folder is aborted; other moves pass (R5)
- [X] T024 [P] [US1] Write `build/integration/data_rooms_features/rooms.feature` for all acceptance scenarios of the story through the API, including direct `POST /rooms` without permission and each role against each endpoint

### Implementation for User Story 1

- [X] T025 [P] [US1] Implement `apps/data_rooms/lib/Service/RoomFolderResolver.php` (R4): resolve the room folder by file id for each request, independent of the creator, and name the folder owner
- [X] T026 [P] [US1] Implement `apps/data_rooms/lib/Access/RoomCreationPolicy.php` (R3), returning either a refusal reason or the download ceiling and the latest allowed deadline
- [X] T027 [P] [US1] Create `apps/data_rooms/lib/Db/Nda.php` and `NdaMapper.php`. Fields per data-model.md: `data_rooms_ndas.id`, `data_rooms_ndas.uid`, `data_rooms_ndas.room_id`, `data_rooms_ndas.version`, `data_rooms_ndas.content`, `data_rooms_ndas.published_by`, `data_rooms_ndas.published_at`
- [X] T028 [US1] Implement `apps/data_rooms/lib/Service/RoomService.php`: create, read, list and update rooms with the overlap check under one exclusive lock (R5) and `not_allowed`, `not_shareable`, `overlaps_room`, `unsupported_folder`. Enforce data-model.md `data_rooms.name`, `data_rooms.folder_id`, `data_rooms.deadline_at`, `data_rooms.deadline_tz`, `data_rooms.allow_download` and `data_rooms.watermark_template`. Notify the folder owner if this is someone else (FR-004). After T025, T026
- [X] T029 [US1] Implement `apps/data_rooms/lib/Service/MemberService.php`: add, change and remove members, leave, hand over ownership; enforce data-model.md `data_rooms_members.role` and `data_rooms.owner_uid`, with 409 `is_owner` and `last_folder_access`. After T025
- [X] T030 [US1] Implement publishing and listing of versions in `apps/data_rooms/lib/Service/NdaService.php`; publishing sets `data_rooms.current_nda_id` in the same transaction. Enforce data-model.md `data_rooms_ndas.content` and `data_rooms_ndas.version`. After T027
- [X] T031 [US1] Implement `apps/data_rooms/lib/Service/RoomLifecycleService.php`: opening check with `gapsHash` (gap list empty until T115), open, plan, close, reopen, end and release by the folder owner, succession (R20). Enforce the state diagram and data-model.md `data_rooms.state`, `data_rooms.opens_at`, `data_rooms.close_reason`, `data_rooms.folder_owner_hold`. After T028, T029, T030
- [X] T032 [US1] Implement `apps/data_rooms/lib/Service/RoomDeletionService.php`: remove the room and all dependent rows of every `data_rooms*` table in one transaction and leave the folder alone (FR-010). After T028
- [X] T033 [US1] Add `apps/data_rooms/lib/BackgroundJob/RoomLifecycleJob.php` (every 5 minutes: due openings and stored closures) and the daily `CleanUpJob.php` (succession for accounts that vanished without an event), tested in `tests/BackgroundJob/CleanUpJobTest.php`. A planned opening whose conditions no longer hold does not happen, and the admins are notified. After T031
- [X] T034 [US1] Add `apps/data_rooms/lib/Listener/RoomFolderMoveListener.php` (abort nesting, R5), `RoomFolderUnavailableListener.php` (notify room admins once) and `AccountChangeListener.php` (succession on deletion and disabling). After T031
- [X] T035 [P] [US1] Implement `apps/data_rooms/lib/Notification/Notifier.php` for: room opened on your folder, ownership passed to you, room closed without admin, planned opening failed, folder unavailable
- [X] T036 [US1] Implement `apps/data_rooms/lib/Controller/RoomController.php`, `MemberController.php` and `NdaController.php` for the *Rooms*, *Deal team* and *NDA* sections of [contracts/deal-team-api.md](./contracts/deal-team-api.md), without `/acceptances`. The visitor link is returned only to admins. After T031, T032
- [X] T037 [US1] Implement `apps/data_rooms/lib/Controller/PageController.php` with the deal-team page and its initial state
- [X] T038 [P] [US1] Create the Files actions *Turn into data room* and *Open data room* in `apps/data_rooms/src/files-init.ts` with `src/components/CreateRoomDialog.vue`, a listener that loads the script in `lib/Listener/LoadFilesScriptsListener.php`, and the entry `init` in `vite.config.ts`. Offer the action only for folders with share permission and never on public pages. Cover the conditions in `src/files-init.spec.ts`
- [X] T039 [US1] Register listeners, notifier, jobs and navigation in `apps/data_rooms/lib/AppInfo/Application.php` and `apps/data_rooms/appinfo/info.xml`. After T033, T034, T035, T037, T038
- [X] T040 [US1] Create the deal-team app: `apps/data_rooms/src/main.ts`, `src/services/api.ts`, `src/store/room.ts`, and in `src/views/` `RoomList.vue`, `RoomSettings.vue`, `DealTeam.vue` and `NdaEditor.vue`; add the entry `main` to `vite.config.ts`. Show the time zone with each deadline, folder-owner rooms with *End room*, warnings of the opening check, and a deletion warning. After T036
- [X] T041 [P] [US1] Write `tests/playwright/e2e/data_rooms/open-room.spec.ts`: folder in Files to Open room with NDA and a second admin
- [X] T042 [US1] Regenerate `apps/data_rooms/openapi.json` and the root `openapi.json`, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 1 and the room deletion of scenario 10 on a live instance

**Checkpoint**: Rooms can be created, managed, opened, closed and deleted. Visitors still cannot enter.

---

## Phase 4: User Story 2 - Decide what each bidder group sees (Priority: P1)

**Goal**: Room admins grant folders to bidder groups and check the result as that group.

**Independent Test**: Give three groups different grants and compare the tree of `asGroup` for each with the expected folders. Access by real visitors is added to the same feature file in User Stories 3 and 4.

### Tests for User Story 2

- [X] T043 [P] [US2] Test `apps/data_rooms/tests/Access/GrantResolverTest.php` with a data provider: no grant, inheritance, *No access* below a grant, a grant below *No access*, View below Download, download ceiling, folder moved out of the room and back
- [X] T044 [P] [US2] Test `apps/data_rooms/tests/Service/RoomTreeServiceTest.php`: mounted folders, received shares and other room folders are left out; a file change or reorder leads to a new cache entry; the cached tree contains no grants (R6)
- [X] T045 [P] [US2] Test `apps/data_rooms/tests/Service/RoomContentServiceTest.php`: visible roots without parent id, name or path (FR-014), and the same exception for hidden, foreign and unknown file ids
- [X] T046 [P] [US2] Test `apps/data_rooms/tests/Service/GroupServiceTest.php`: limit with parallel requests, a limit lowered below current use, duplicate name, group of another room, dependents removed on deletion
- [X] T047 [P] [US2] Write `build/integration/data_rooms_features/grants.feature`: three groups as in quickstart scenario 2, checking that `asGroup` responses contain no foreign name, number, count or id, that only admins can use them, and that Activity stays empty

### Implementation for User Story 2

- [X] T048 [P] [US2] Create `apps/data_rooms/lib/Db/Group.php` and `GroupMapper.php`. Fields per data-model.md: `data_rooms_groups.id`, `data_rooms_groups.uid`, `data_rooms_groups.room_id`, `data_rooms_groups.name`, `data_rooms_groups.created_at`
- [X] T049 [P] [US2] Create `apps/data_rooms/lib/Db/Grant.php` and `GrantMapper.php`. Fields per data-model.md: `data_rooms_grants.id`, `data_rooms_grants.group_id`, `data_rooms_grants.folder_id`, `data_rooms_grants.room_id`, `data_rooms_grants.level`
- [X] T050 [US2] Implement `apps/data_rooms/lib/Access/GrantResolver.php` (R8 and *Effective level* in data-model.md) for a whole tree and for the live ancestor chain of one file. After T049
- [X] T051 [US2] Implement `apps/data_rooms/lib/Service/GroupService.php`: create under the limit `Instance settings.max_groups_per_room`, rename, and delete with grants, participants and sessions. Always look a group up together with its room. After T048
- [X] T052 [US2] Implement `apps/data_rooms/lib/Service/GrantService.php`: matrix with own and effective levels, set and remove. Enforce data-model.md `data_rooms_grants.folder_id` and `data_rooms_grants.level`, with 409 `download_not_allowed`. After T050
- [X] T053 [US2] Implement `apps/data_rooms/lib/Service/RoomTreeService.php` (R6): read the file cache of the room folder's storage, never cross mounts, cache the unfiltered tree by room, root etag and `index_revision`
- [X] T054 [US2] Implement numbering in `apps/data_rooms/lib/Service/IndexService.php`: folders first, then natural name order, computed on the unfiltered tree so that numbers are the same for everyone (R9). Manual order follows in T114. After T053
- [X] T055 [US2] Implement `apps/data_rooms/lib/Service/RoomContentService.php` as the only way to content (R7): tree for a `RoomActor`, and lookup of one document by storage, path and grant on live data. After T050, T054
- [X] T056 [US2] Implement `apps/data_rooms/lib/Controller/GroupController.php`, `GrantController.php` and `GET /rooms/{uid}/tree` with `asGroup` in `ContentController.php`, following [contracts/deal-team-api.md](./contracts/deal-team-api.md). After T051, T052, T055
- [X] T057 [US2] Create `apps/data_rooms/src/views/BidderGroups.vue`, `GrantMatrix.vue`, `Documents.vue` and `GroupPreview.vue`, and the shared `src/components/RoomTree.vue` with search on the loaded tree. State on the grant screen that images and other file types download without a watermark. After T056
- [X] T058 [P] [US2] Cover tree search and inherited or explicit levels in `apps/data_rooms/src/components/RoomTree.spec.ts` and `src/views/GrantMatrix.spec.ts`
- [X] T059 [US2] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and do steps 1 and 6 of quickstart scenario 2 on a live instance with the preview

**Checkpoint**: Grants are enforced and can be checked with the preview

---

## Phase 5: User Story 3 - Sign in and accept the NDA (Priority: P1)

**Goal**: Invited people sign in with an emailed code, accept the NDA and see the room home.

**Independent Test**: Invite an address, sign in with the mailed code, accept the NDA, and confirm that every visitor endpoint refuses before both steps are complete (quickstart scenario 3).

### Tests for User Story 3

- [X] T060 [P] [US3] Test `apps/data_rooms/tests/Service/SignInServiceTest.php`: expired, used and replaced codes; count across codes; pause of 15 minutes; 5 mails per hour; more than 5 parallel attempts; identical results and stored rows for addresses that were not invited (FR-019 to FR-022)
- [X] T061 [P] [US3] Test `apps/data_rooms/tests/Service/VisitorSessionServiceTest.php`: end after 12 hours without extension, session of another room, pending session limited to choosing its own participation, choice cannot be changed (R10, R12)
- [X] T062 [P] [US3] Test `apps/data_rooms/tests/Middleware/VisitorMiddlewareTest.php`: every row of *Common answers* in [contracts/visitor-api.md](./contracts/visitor-api.md) in the given order; removal of participant or group, new NDA and deadline between two requests; a logged-in Nextcloud account changes nothing
- [X] T063 [P] [US3] Test `apps/data_rooms/tests/Service/ParticipantServiceTest.php`: first participant must lead, last lead, limit with parallel requests, address normalisation, overlap reported to admins only, invitations held in Draft and sent once on opening
- [X] T064 [P] [US3] Write `build/integration/data_rooms_features/sign_in.feature` for all acceptance scenarios of the story, including equal answers for uninvited addresses and the room token on `/s/`, public DAV, `publicpreview` and the OCS share API (FR-016)

### Implementation for User Story 3

- [X] T065 [P] [US3] Create `apps/data_rooms/lib/Db/Participant.php` and `ParticipantMapper.php`. Fields per data-model.md: `data_rooms_participants.id`, `data_rooms_participants.uid`, `data_rooms_participants.room_id`, `data_rooms_participants.group_id`, `data_rooms_participants.email`, `data_rooms_participants.role`, `data_rooms_participants.invited_by_type`, `data_rooms_participants.invited_by`, `data_rooms_participants.invited_at`, `data_rooms_participants.invite_status`
- [X] T066 [P] [US3] Create `apps/data_rooms/lib/Db/NdaAcceptance.php` and `NdaAcceptanceMapper.php`. Fields per data-model.md: `data_rooms_nda_accepts.id`, `data_rooms_nda_accepts.room_id`, `data_rooms_nda_accepts.nda_id`, `data_rooms_nda_accepts.participant_uid`, `data_rooms_nda_accepts.email`, `data_rooms_nda_accepts.group_name`, `data_rooms_nda_accepts.accepted_at`
- [X] T067 [P] [US3] Create `apps/data_rooms/lib/Db/SignIn.php` and `SignInMapper.php` with conditional updates that count an attempt and consume a code (R11). Fields per data-model.md: `data_rooms_signin.id`, `data_rooms_signin.room_id`, `data_rooms_signin.email_hash`, `data_rooms_signin.code_hash`, `data_rooms_signin.code_expires_at`, `data_rooms_signin.failed_attempts`, `data_rooms_signin.paused_until`, `data_rooms_signin.sent_count`, `data_rooms_signin.sent_window_start`, `data_rooms_signin.updated_at`
- [X] T068 [P] [US3] Create `apps/data_rooms/lib/Db/VisitorSession.php` and `VisitorSessionMapper.php`. Fields per data-model.md: `data_rooms_sessions.id`, `data_rooms_sessions.token_hash`, `data_rooms_sessions.room_id`, `data_rooms_sessions.email`, `data_rooms_sessions.participant_id`, `data_rooms_sessions.created_at`, `data_rooms_sessions.expires_at`
- [X] T069 [P] [US3] Create `apps/data_rooms/lib/Db/Activity.php` and `ActivityMapper.php`. Fields per data-model.md: `data_rooms_activity.id`, `data_rooms_activity.uid`, `data_rooms_activity.room_id`, `data_rooms_activity.occurred_at`, `data_rooms_activity.type`, `data_rooms_activity.participant_uid`, `data_rooms_activity.email`, `data_rooms_activity.group_uid`, `data_rooms_activity.group_name`, `data_rooms_activity.view_uid`, `data_rooms_activity.file_id`, `data_rooms_activity.version`, `data_rooms_activity.path`, `data_rooms_activity.index_number`, `data_rooms_activity.page`, `data_rooms_activity.seconds`, `data_rooms_activity.serve_ms`
- [X] T070 [US3] Implement `apps/data_rooms/lib/Service/ActivityService.php` with recording of *signed in* and *NDA accepted*, copying email and group name (FR-047). After T069
- [X] T071 [P] [US3] Implement `apps/data_rooms/lib/Mail/InvitationMail.php` (room name and **Join room**, the same whoever invites, FR-031), `SignInCodeMail.php` (sender name from `Instance settings.code_sender_name`) and `DeferredMailer.php` (send after the response, or pad all responses to 2 seconds, R11)
- [X] T072 [US3] Implement `apps/data_rooms/lib/Service/ParticipantService.php` for room admins: list with `alsoIn`, invite, change role, remove with sessions, invite again. Enforce data-model.md `data_rooms_participants.email`, `data_rooms_participants.role`, `data_rooms_participants.invite_status` and `Instance settings.max_participants_per_group`. Take the per-group lock by updating the group's row first in the transaction, so that it also holds with file locking switched off. After T065
- [X] T073 [US3] Implement `apps/data_rooms/lib/BackgroundJob/SendInvitationJob.php` with sent and failed status, queue waiting invitations when a room opens in `lib/Service/RoomLifecycleService.php`, and fill `mailWarning` in the opening check. After T072, T071
- [X] T074 [US3] Implement `apps/data_rooms/lib/Service/VisitorSessionService.php` with the cookie from [contracts/visitor-api.md](./contracts/visitor-api.md) and pending sessions (R10, R12). After T068
- [X] T075 [US3] Implement `apps/data_rooms/lib/Service/SignInService.php` (R11). Enforce data-model.md `data_rooms_signin.code_expires_at`, `data_rooms_signin.failed_attempts`, `data_rooms_signin.paused_until` and `data_rooms_signin.sent_count`. `calculateHMAC()` returns 64 raw bytes: store it as hex in `data_rooms_signin.code_hash`, and its SHA-256 as hex in the shorter `data_rooms_signin.email_hash`. After T074, T071, T070
- [X] T076 [US3] Add acceptance and the list of acceptances to `apps/data_rooms/lib/Service/NdaService.php`, with 409 `nda_outdated` and an activity row, and `GET …/acceptances` to `lib/Controller/NdaController.php`. After T066, T070
- [X] T077 [US3] Complete `apps/data_rooms/lib/Middleware/VisitorMiddleware.php` with the gate order of R7, read from the database for each request, and `Cache-Control: private, no-store` on every answer. After T074, T076
- [X] T078 [US3] Implement `apps/data_rooms/lib/Controller/ParticipantController.php` following [contracts/deal-team-api.md](./contracts/deal-team-api.md). After T072
- [X] T079 [US3] Implement `VisitorSessionController.php`, `VisitorNdaController.php`, `VisitorContentController.php` (`GET /` and `GET /tree`) and `VisitorPageController.php` in `apps/data_rooms/lib/Controller/`, following [contracts/visitor-api.md](./contracts/visitor-api.md), with the limits per source and brute force protection. Before sign-in the page contains only the token and the sign-in step (R23). After T075, T077
- [X] T080 [US3] Remove expired sessions and idle sign-in rows in `apps/data_rooms/lib/BackgroundJob/CleanUpJob.php`, and extend `tests/BackgroundJob/CleanUpJobTest.php`
- [X] T081 [US3] Create the visitor app: `apps/data_rooms/src/room.ts`, `src/services/visitorApi.ts` and in `src/views/visitor/` `SignIn.vue`, `ChooseGroup.vue`, `NdaAcceptance.vue`, `RoomHome.vue` (folders, index numbers, deadline with zone) and `RoomClosed.vue`; add the entry `room` to `vite.config.ts`. Render the NDA with `marked` and `dompurify` in `src/components/NdaText.vue`. After T079
- [X] T082 [P] [US3] Test in `apps/data_rooms/src/components/NdaText.spec.ts` that scripts, event handlers, remote images and `javascript:` links are removed
- [X] T083 [US3] Create `apps/data_rooms/src/views/RoomParticipants.vue` with inviter, invitation status, overlap and *Send again*, and show acceptances in `src/views/NdaEditor.vue`. After T078, T076
- [X] T084 [P] [US3] Write `tests/playwright/e2e/data_rooms/sign-in.spec.ts`: from the invitation link to the room home, and choosing between two groups
- [X] T085 [US3] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 3 and step 4 of scenario 2 on a live instance

**Checkpoint**: Visitors can enter and see their folders, but cannot open documents yet

---

## Phase 6: User Story 4 - Read and download watermarked documents (Priority: P1) 🎯 MVP

**Goal**: Every page and every PDF delivered carries the reader's own details, and documents open fast.

**Independent Test**: Two visitors of different groups open and download the same PDF, DOCX and PNG, in sequence and at the same time. Every page carries only the current reader's details (quickstart scenario 4).

- [X] T086 [US4] Measure the approach of R13 before building on it: render the first pages of a 300-page PDF with Imagick at 150 dpi, then serve one stored page with a GD watermark to 40 parallel readers. Record figures and any changed parameter under R13 in `specs/001-data-rooms/research.md`. This can start as soon as Phase 1 is done. If 2 seconds at the 95th percentile are out of reach, stop and report

### Tests for User Story 4

- [X] T087 [P] [US4] Test `apps/data_rooms/tests/Rendering/WatermarkRendererTest.php`: all placeholders, non-Latin names, missing glyphs, long names, international email domains, unchanged input image (R14)
- [X] T088 [P] [US4] Test `apps/data_rooms/tests/Rendering/PageRendererTest.php` and `OfficeConverterTest.php` with small fixtures: page count, raster images, wrong magic bytes, corrupt and password-protected PDF, no converter, nothing written beside the original
- [X] T089 [P] [US4] Test `apps/data_rooms/tests/Rendering/PageStoreTest.php`: parallel requests render a block once, a changed file gets a new version, stored pages are encrypted when server-side encryption is on, and files are the same after deliveries to two readers (SC-004)
- [X] T090 [P] [US4] Test `apps/data_rooms/tests/Rendering/JpegPdfWriterTest.php`: valid PDF with the right page count and sizes, no original text or metadata
- [X] T091 [P] [US4] Test view and page recording in `apps/data_rooms/tests/Service/ActivityServiceTest.php`: one view per session, document and version in 30 minutes; seconds capped by the time that has passed and only for pages of this session; a failed write stops the delivery (R17)
- [X] T092 [P] [US4] Write `build/integration/data_rooms_features/documents.feature`: View and Download grants, 403, identical 404 bodies, `version_changed`, `preparing`, `cannot_render` without the original, grant removed between two pages, response headers, and the download ceiling for the deal team

### Implementation for User Story 4

- [X] T093 [P] [US4] Create `apps/data_rooms/lib/Db/Document.php` and `DocumentMapper.php`. Fields per data-model.md: `data_rooms_documents.id`, `data_rooms_documents.room_id`, `data_rooms_documents.file_id`, `data_rooms_documents.version`, `data_rooms_documents.status`, `data_rooms_documents.failure_reason`, `data_rooms_documents.page_count`, `data_rooms_documents.prepared_pages`, `data_rooms_documents.last_used_at`
- [X] T094 [P] [US4] Implement `apps/data_rooms/lib/Rendering/OfficeConverter.php`: conversion provider or LibreOffice with its own profile, always with a destination in the app's data (R13)
- [X] T095 [P] [US4] Implement `apps/data_rooms/lib/Rendering/PageRenderer.php`: PDF and raster images to JPEG with type checks and resource limits (R13)
- [X] T096 [P] [US4] Implement `apps/data_rooms/lib/Rendering/WatermarkRenderer.php` on a copy of the page, never stored (R14), using data-model.md `data_rooms.watermark_template`
- [X] T097 [P] [US4] Implement the streaming `apps/data_rooms/lib/Rendering/JpegPdfWriter.php` (R15)
- [X] T098 [US4] Implement `apps/data_rooms/lib/Rendering/PageStore.php`: versions, blocks of 10 pages under a lock, encryption, failure reasons, etag comparison before and after rendering (R13). After T086, T093, T094, T095
- [X] T099 [US4] Add `apps/data_rooms/lib/BackgroundJob/PrepareDocumentJob.php` and `lib/Listener/FileChangeListener.php`: prepare documents when a room opens and when they change in an Open room, to the extent given in R13. Trigger the first from `lib/Service/RoomLifecycleService.php`. After T098
- [X] T100 [US4] Add views, pages, downloads, time spent and `serve_ms` to `apps/data_rooms/lib/Service/ActivityService.php` (R17). Enforce data-model.md `data_rooms_activity.view_uid`, `data_rooms_activity.seconds` and `data_rooms_activity.serve_ms`
- [X] T101 [US4] Add document details, marked pages and downloads to `apps/data_rooms/lib/Service/RoomContentService.php`: check access, write the activity row for visitors, then mark and send. The deal team is marked with account email or name and "Deal team" and is not recorded (FR-039); `asGroup` uses the group's grants. After T098, T096, T097, T100
- [X] T102 [US4] Add the document, time, page and download endpoints to `apps/data_rooms/lib/Controller/VisitorContentController.php` and `lib/Controller/ContentController.php`, following both API contracts. Originals are sent as attachment with `nosniff` and a restrictive content security policy. After T101
- [X] T103 [US4] Remove pages unused for 30 days in `apps/data_rooms/lib/BackgroundJob/CleanUpJob.php` and the pages of a deleted room in `lib/Service/RoomDeletionService.php`, and extend `tests/Service/RoomDeletionServiceTest.php` and `tests/BackgroundJob/CleanUpJobTest.php` accordingly. After T098
- [X] T104 [US4] Implement `apps/data_rooms/lib/SetupChecks/RenderingSupport.php` (Imagick with PDF, FreeType, Office converter) and use its result for `rendererWarnings` in the opening check. After T099, which changes the same service
- [X] T105 [US4] Register the file change listener and the setup check in `apps/data_rooms/lib/AppInfo/Application.php`. After T099, T104
- [X] T106 [US4] Create the viewer for both sides in `apps/data_rooms/src/components/viewer/`: `PageViewer.vue` (pages loaded as needed, reload on a new version, text selection and printing disabled, time per page), `FileCard.vue` and `DownloadButton.vue` (repeats while `preparing`); use it in `src/views/visitor/RoomHome.vue`, `src/views/RoomDocuments.vue` and `src/views/GroupPreview.vue`. After T102
- [X] T107 [P] [US4] Test page loading, version change, failure messages and time reporting in `apps/data_rooms/src/components/viewer/PageViewer.spec.ts`
- [X] T108 [P] [US4] Write `tests/playwright/e2e/data_rooms/viewer.spec.ts`: two visitors one after the other in the same browser profile with the service worker active, and the message for a document that cannot be rendered
- [X] T109 [US4] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenarios 2 and 4 on a live instance, including 40 parallel readers (SC-002)

**Checkpoint**: Smallest usable product. Before this point the app must not be used with real documents.

---

## Phase 7: User Story 5 - Cite documents by index number (Priority: P2)

**Goal**: Everyone sees the same number for the same document, editors can reorder, and each side downloads its own index.

**Independent Test**: Reorder nested folders, then compare the index files of the deal team and of two groups (quickstart scenario 5).

### Tests for User Story 5

- [X] T110 [P] [US5] Test `apps/data_rooms/tests/Service/IndexServiceTest.php`: *4.2.7*, manual order, additions at the end, items moved to another folder, outdated order, and the gap check per group including roots below a hidden parent (R9)
- [X] T111 [P] [US5] Test `apps/data_rooms/tests/Export/IndexXlsxTest.php` and `IndexPdfTest.php`: only granted entries, paths starting at the visible root, no totals, `=1+1.pdf` as text (R16)
- [X] T112 [P] [US5] Write `build/integration/data_rooms_features/index.feature`: reordering per role, exports as deal team and two groups, and opening with unconfirmed and with changed gaps

### Implementation for User Story 5

- [X] T113 [P] [US5] Create `apps/data_rooms/lib/Db/Position.php` and `PositionMapper.php`. Fields per data-model.md: `data_rooms_positions.id`, `data_rooms_positions.room_id`, `data_rooms_positions.parent_id`, `data_rooms_positions.file_id`, `data_rooms_positions.position`
- [X] T114 [US5] Add manual order to `apps/data_rooms/lib/Service/IndexService.php`, increasing `data_rooms.index_revision` with each reorder, with 409 `out_of_date`. After T113
- [X] T115 [US5] Add the gap check per group to `apps/data_rooms/lib/Service/IndexService.php` and return `gaps` and `gapsHash` in the opening check of `lib/Service/RoomLifecycleService.php`, also for planned openings (FR-044). After T114
- [X] T116 [P] [US5] Implement `apps/data_rooms/lib/Export/IndexXlsx.php` (`zipstreamer`) and `IndexPdf.php` (text pages through `JpegPdfWriter`) with number, path, size and upload date (R16)
- [X] T117 [US5] Add `PUT /rooms/{uid}/order/{folderId}` and the index downloads, with `asGroup`, to `apps/data_rooms/lib/Controller/ContentController.php`, and the index downloads for visitors to `lib/Controller/VisitorContentController.php`. All read through `RoomContentService`. After T115, T116
- [X] T118 [US5] Add reordering by drag and by keyboard to `apps/data_rooms/src/views/RoomDocuments.vue`, *Download index* to it and to `src/views/visitor/RoomHome.vue`, and the gap list with confirmation as `src/components/OpeningCheck.vue` to `src/views/RoomSettings.vue`. After T117
- [X] T119 [US5] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 5 on a live instance

**Checkpoint**: Citations work across groups, and gaps are shown before opening

---

## Phase 8: User Story 6 - Bidder leads manage their own team (Priority: P2)

**Goal**: Leads invite, promote and remove people of their own group without the deal team.

**Independent Test**: As a lead, manage the own group, then try the same with ids of another group and expect answers as for ids that do not exist (quickstart scenario 6).

### Tests for User Story 6

- [X] T120 [P] [US6] Extend `apps/data_rooms/tests/Service/ParticipantServiceTest.php`: actions by a lead stay in the lead's own group, two leads who demote each other at the same time leave one lead, inviter recorded as visitor
- [X] T121 [P] [US6] Write `build/integration/data_rooms_features/my_team.feature` for all acceptance scenarios: foreign and unknown participant ids with identical answers, an added `groupUid` without effect, members refused, an invitation of someone in Ostara without any hint, limit and last lead

### Implementation for User Story 6

- [X] T122 [US6] Add lead actions to `apps/data_rooms/lib/Service/ParticipantService.php`, which take the group only from the `RoomActor` (FR-028), use the same invitation as the deal team, and enforce data-model.md `data_rooms_participants.invited_by_type`, `data_rooms_participants.invited_by` and the last-lead rule for visitors
- [X] T123 [US6] Implement `apps/data_rooms/lib/Controller/VisitorTeamController.php` following *My team* in [contracts/visitor-api.md](./contracts/visitor-api.md), without group parameter, overlap or delivery status. After T122
- [X] T124 [US6] Create `apps/data_rooms/src/views/visitor/MyTeam.vue`, shown only to leads, with the limit and clear messages for `already_member`, `limit_reached` and `last_lead`. After T123
- [X] T125 [P] [US6] Write `tests/playwright/e2e/data_rooms/my-team.spec.ts`: a lead invites a person, makes them a lead and removes them
- [X] T126 [US6] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 6 on a live instance

**Checkpoint**: Bidder groups run their own teams

---

## Phase 9: User Story 7 - Follow activity and close the room (Priority: P2)

**Goal**: The deal team sees and exports who read what. The room ends at its deadline and can be reopened.

**Independent Test**: Perform known visitor actions and compare them with Activity and CSV; let a deadline pass with cron stopped (quickstart scenario 7).

### Tests for User Story 7

- [X] T127 [P] [US7] Extend `apps/data_rooms/tests/Service/ActivityServiceTest.php`: filters, stable paging while rows are added, summary per group and participant, events of removed participants and groups
- [X] T128 [P] [US7] Test `apps/data_rooms/tests/Export/ActivityCsvTest.php`: quoting, and values that start like a formula (R16)
- [X] T129 [P] [US7] Write `build/integration/data_rooms_features/activity.feature`: every event type against the right person, all deal-team roles allowed, visitors refused, nothing in the general activity stream, refusal right after the deadline without cron, reopening with a new deadline and without one

### Implementation for User Story 7

- [X] T130 [US7] Add filtered lists with cursor and the summary to `apps/data_rooms/lib/Service/ActivityService.php` and `lib/Db/ActivityMapper.php`
- [X] T131 [P] [US7] Implement the streaming `apps/data_rooms/lib/Export/ActivityCsv.php` (R16)
- [X] T132 [US7] Implement `apps/data_rooms/lib/Controller/ActivityController.php` with list, summary and CSV, following [contracts/deal-team-api.md](./contracts/deal-team-api.md). After T130, T131
- [X] T133 [US7] Create `apps/data_rooms/src/views/RoomActivity.vue` with filters, summary and CSV export, and offer the export in the deletion warning of `src/views/RoomSettings.vue` (FR-010). After T132
- [X] T134 [US7] Handle the deadline in the interface: `apps/data_rooms/src/services/visitorApi.ts` leads to `RoomClosed.vue` on `room_closed` from any request, and `src/views/RoomSettings.vue` offers *Reopen* with a new deadline or none. Cover the first in `src/services/visitorApi.spec.ts`
- [X] T135 [US7] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 7 on a live instance

**Checkpoint**: Scope of the design-partner beta (4 February 2027) is complete

---

## Phase 10: User Story 8 - Send activity to the deal CRM (Priority: P3)

**Goal**: Room activity reaches the CRM signed and in time, and no unapproved internal host is ever contacted.

**Independent Test**: Receive each event type at a test receiver and verify signature and retries, then try internal addresses with and without approval (quickstart scenario 8).

### Tests for User Story 8

- [X] T136 [P] [US8] Test `apps/data_rooms/tests/Webhook/WebhookTargetGuardTest.php`: IPv4, IPv6, mapped addresses, link-local and metadata addresses, several addresses with one internal, local names, user name in the URL, other schemes, approval with and without port
- [X] T137 [P] [US8] Test `apps/data_rooms/tests/Webhook/WebhookClientTest.php` against a local receiver: pinned address after changed name resolution, check of each redirect, at most 3 redirects, `https` to `http` refused, body cut at 4096 bytes, connection through a proxy (R18)
- [X] T138 [P] [US8] Test `apps/data_rooms/tests/Webhook/WebhookDispatcherTest.php`: payload and signature per event type, same id for retries, retries after 2, 10 and 30 minutes, final failure, pending deliveries dropped when the webhook changes, `room.closed` sent once
- [X] T139 [P] [US8] Write `build/integration/data_rooms_features/webhook.feature` with `allow_local_remote_servers` on: refused internal address, secret never returned, changed host needs the secret again, admins only

### Implementation for User Story 8

- [X] T140 [P] [US8] Create `apps/data_rooms/lib/Db/Webhook.php` and `WebhookMapper.php`. Fields per data-model.md: `data_rooms_webhooks.room_id`, `data_rooms_webhooks.url`, `data_rooms_webhooks.secret`, `data_rooms_webhooks.updated_by`, `data_rooms_webhooks.updated_at`
- [X] T141 [P] [US8] Create `apps/data_rooms/lib/Db/Delivery.php` and `DeliveryMapper.php`. Fields per data-model.md: `data_rooms_deliveries.id`, `data_rooms_deliveries.uid`, `data_rooms_deliveries.room_id`, `data_rooms_deliveries.payload`, `data_rooms_deliveries.status`, `data_rooms_deliveries.attempts`, `data_rooms_deliveries.next_attempt_at`, `data_rooms_deliveries.last_status`, `data_rooms_deliveries.last_error`, `data_rooms_deliveries.created_at`
- [X] T142 [P] [US8] Implement `apps/data_rooms/lib/Webhook/WebhookTargetGuard.php` (R18): classify every resolved address, honour only `Instance settings.approved_webhook_hosts`, ignore `allow_local_remote_servers`
- [X] T143 [US8] Implement `apps/data_rooms/lib/Webhook/WebhookClient.php` as the only code that contacts a webhook, with address pinning and its own redirect handling (R18). After T142
- [X] T144 [US8] Implement `apps/data_rooms/lib/Webhook/WebhookDispatcher.php` and `lib/BackgroundJob/DeliverWebhookJob.php` with the headers and payloads of [contracts/webhook.md](./contracts/webhook.md) (R19). Neither the secret nor response bodies are logged. After T143, T140, T141
- [X] T145 [US8] Queue events from `apps/data_rooms/lib/Service/ActivityService.php` (sign-in, NDA, first page of a view, download) and from the closing in `lib/Service/RoomLifecycleService.php`. A failure to queue must not affect the visitor. After T144
- [X] T146 [US8] Implement `apps/data_rooms/lib/Service/WebhookService.php` and `lib/Controller/WebhookController.php` following the *Webhook* section of [contracts/deal-team-api.md](./contracts/deal-team-api.md). Enforce data-model.md `data_rooms_webhooks.url` and `data_rooms_webhooks.secret`; the test event has sample values only. After T144
- [X] T147 [US8] Remove failed deliveries after 30 days in `apps/data_rooms/lib/BackgroundJob/CleanUpJob.php`, and extend `tests/BackgroundJob/CleanUpJobTest.php`
- [X] T148 [US8] Create `apps/data_rooms/src/views/RoomIntegrations.vue`: warning for `http`, secret that can only be replaced or removed, test result as plain text, failed deliveries, and a hint when approval is needed. Test in `RoomIntegrations.spec.ts` that markup in a response is shown as text. After T146
- [X] T149 [US8] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 8 on a live instance; until User Story 9, set approved hosts with `occ config:app:set`

**Checkpoint**: The CRM receives activity, and the internal network stays out of reach

---

## Phase 11: User Story 9 - Set instance-wide defaults (Priority: P3)

**Goal**: Administrators control creation, limits, defaults and approved hosts.

**Independent Test**: Change each setting as instance admin and as delegated administrator, and check effect, refusal and audit entry (quickstart scenario 9).

### Tests for User Story 9

- [X] T150 [P] [US9] Test `apps/data_rooms/tests/Service/SettingsServiceTest.php`: ranges, template without `{email}`, unknown groups, host formats without wildcards, audit entry with old and new value
- [X] T151 [P] [US9] Test `apps/data_rooms/tests/Service/StatsServiceTest.php`: median and percentile, instance without rooms, no personal data in the result
- [X] T152 [P] [US9] Write `build/integration/data_rooms_features/administration.feature`: creation limited to a group, delegated administrator changes defaults, but neither reads nor changes approved hosts through the app's API or the provisioning API (R22)

### Implementation for User Story 9

- [X] T153 [US9] Add validated and audited writes to `apps/data_rooms/lib/Service/SettingsService.php`. Enforce data-model.md `Instance settings.max_participants_per_group`, `Instance settings.max_groups_per_room` and `Instance settings.approved_webhook_hosts`
- [X] T154 [P] [US9] Implement `apps/data_rooms/lib/Listener/AppConfigAuditListener.php`, which audits changes through the app config API without repeating those from `SettingsService` (R22)
- [X] T155 [P] [US9] Implement `apps/data_rooms/lib/Service/StatsService.php` (FR-058)
- [X] T156 [US9] Implement `apps/data_rooms/lib/Controller/AdminController.php` following the *Settings API* in [contracts/administration.md](./contracts/administration.md); `/webhook-hosts` has neither `#[AuthorizedAdminSetting]` nor `#[NoAdminRequired]`. Let `ControllerAccessTest` accept these admin rules as an access rule. After T153, T155
- [X] T157 [P] [US9] Implement `apps/data_rooms/lib/Settings/AdminSection.php` and `Admin.php` (`IDelegatedSettings` with an empty list of app config keys)
- [X] T158 [P] [US9] Implement `apps/data_rooms/lib/Command/ListRooms.php`, `End.php` (with `--release`) and `Stats.php`, following [contracts/administration.md](./contracts/administration.md), and test `End` in `tests/Command/EndTest.php`
- [X] T159 [US9] Register settings, section, commands and listener in `apps/data_rooms/appinfo/info.xml` and `lib/AppInfo/Application.php`. After T154, T157, T158
- [X] T160 [US9] Create `apps/data_rooms/src/settings-admin.ts` and `src/views/AdminSettings.vue` with password confirmation, and approved hosts only for instance admins; add the entry `settings-admin` to `vite.config.ts`. After T156
- [X] T161 [US9] Regenerate both `openapi.json` files, run all checks of [quickstart.md](./quickstart.md#automated-checks), build `dist/`, and walk through quickstart scenario 9 on a live instance

**Checkpoint**: All user stories work

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Prove the promises that span several stories

- [X] T162 [P] Write `build/integration/data_rooms_features/isolation.feature` (SC-003): three groups with different grants; collect every visitor answer, file, header, error and mail, and search them for foreign names, numbers, counts and ids. Compare the list of tested endpoints with `apps/data_rooms/openapi.json`, so that a new endpoint fails until it is covered
- [X] T163 [P] Write `build/integration/data_rooms_features/revocation.feature` (SC-007): with a running session, withdraw a grant, remove the participant, remove the group, publish an NDA, close and delete the room, and repeat every kind of request after each
- [X] T164 [P] Write `build/integration/data_rooms_features/audit.feature`: one entry for every operation in [contracts/administration.md](./contracts/administration.md) with the acting person, and no secret, code or token in any log (FR-053, FR-057)
- [X] T165 [P] Check keyboard use, focus, contrast, screen reader labels and narrow screens of all views in `apps/data_rooms/src/views/`, and fix what fails. Page images need a label with document and page number
- [X] T166 Repeat the measurement with 40 readers of a 300-page PDF on the release candidate (SC-002) and add the figures under R13 in `specs/001-data-rooms/research.md`
- [X] T167 Review access attributes, middlewares, sign-in, webhook guard and file delivery in `apps/data_rooms/lib/` against FR-013 to FR-029, FR-036 and FR-050, and hand the findings to the contributor for their own check
- [X] T168 [P] Complete the description in `apps/data_rooms/appinfo/info.xml`, and draft for the contributor the administration notes for the separate `nextcloud/documentation` repository: server needs, background job worker, team folders, external storage, unmarked images. Do not post them
- [X] T169 Run all of [quickstart.md](./quickstart.md), including scenario 10, on SQLite and PostgreSQL, and once with server-side encryption on

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─► US2 ─► US3 ─► US4 (MVP) ─┬─► US5 ─┐
                                                         ├─► US6 ─┤
                                                         ├─► US7 ─┼─► Polish
                                                         ├─► US8 ─┤
                                                         └─► US9 ─┘
```

- **US1 to US4 are strictly ordered**: grants need a room, visitors need grants, and reading needs visitors. Each can still be tested on its own as described in its phase.
- **US5 to US9 depend only on US1 to US4** and can be built in any order or in parallel.
- **Beta**: US1 to US7. If time runs short before the feature freeze, US8 and US9 can move.
- **Polish** needs every story that is to be released. T162 and T163 are worth starting after US4 and extending with each story.

### Shared Files Between Parallel Stories

| File | Changed in |
|---|---|
| `lib/Service/RoomLifecycleService.php` | US5 (T115), US8 (T145) |
| `lib/Service/ActivityService.php` | US7 (T130), US8 (T145) |
| `lib/BackgroundJob/CleanUpJob.php` | US8 (T147) |
| `src/views/RoomSettings.vue` | US5 (T118), US7 (T133, T134) |
| `src/views/visitor/RoomHome.vue` | US5 (T118), US6 (link to *My team*, T124) |
| `lib/ResponseDefinitions.php`, both `openapi.json`, `dist/` | All; regenerate after merging instead of resolving conflicts by hand |

### Within Each Story

Tests, then entities, services, controllers, registration, frontend and finally the closing checks. "After" in a task names its direct prerequisites within the phase.

### Requirement Coverage

| Requirements | Implementing tasks |
|---|---|
| FR-001 to FR-005 (creating rooms, folder owner) | T025, T026, T028, T034, T035, T038 |
| FR-006, FR-007 (states, deadline) | T012, T031, T033, T077, T134 |
| FR-008, FR-009 (deal team, read access) | T029, T014, T055, T101 |
| FR-010 (deletion) | T032, T103, T133 |
| FR-011 to FR-014 (groups, grants, hidden parents) | T050, T051, T052, T055 |
| FR-015 to FR-017 (enforcement, room link) | T014, T055, T077, T064 |
| FR-018 (preview as group) | T056, T057, T101, T117 |
| FR-019 to FR-022 (codes) | T067, T071, T075, T079 |
| FR-023, FR-024 (NDA) | T030, T076, T077 |
| FR-025, FR-026 (sessions, current state) | T074, T077 |
| FR-027 to FR-033 (participants, *My team*) | T072, T073, T078, T083, T122, T123 |
| FR-034 to FR-040 (viewer, watermark, downloads) | T096, T097, T098, T101, T102, T106; template: T028 |
| FR-041 to FR-044 (index) | T054, T114, T115, T116, T117 |
| FR-045 to FR-047 (activity) | T070, T100, T130, T131, T132 |
| FR-048 to FR-053 (webhook) | T142, T143, T144, T145, T146, T148 |
| FR-054 to FR-056 (administration) | T002, T153, T156, T157, T160 |
| FR-057 (audit log) | T013, T154, and every service that performs an audited action; proved by T164 |
| FR-058 (metrics) | T100, T155, T158 |

---

## Parallel Examples

| Story | Can run together |
|---|---|
| Foundational | T004, T005, T006; then T008, T009, T010, T011, T013 |
| US1 | T017 to T024; then T025, T026, T027, T035, T038 |
| US2 | T043 to T047; then T048, T049 |
| US3 | T060 to T064; then T065, T066, T067, T068, T069, T071 |
| US4 | T086 early, beside US1 to US3; T087 to T092; then T093, T094, T095, T096, T097 |
| US5 | T110, T111, T112; then T113, T116 |
| US6 | T120, T121; T125 beside T124 |
| US7 | T127, T128, T129; then T130, T131 |
| US8 | T136 to T139; then T140, T141, T142 |
| US9 | T150, T151, T152; then T154, T155, T157, T158 |

---

## Implementation Strategy

### MVP First

A room is useful only when bidders can read marked documents in it, so the MVP is **User Stories 1 to 4**, not User Story 1 alone.

1. Complete Phases 1 and 2.
2. Measure rendering (T086) early, since it is the largest technical risk.
3. Complete US1, US2, US3 and US4 in order, each as its own pull request.
4. **Stop and validate** with quickstart scenarios 1 to 4 before any real document is used.

### Incremental Delivery

1. US5, US6 and US7 complete the beta of 4 February 2027.
2. US8 and US9 follow before the feature freeze of 18 February 2027.
3. Polish runs on the release candidate.

US1, US3 and US4 are likely to exceed the size that `AGENTS.md` recommends for a pull request. A split between backend and frontend, with the backend first, is the natural one.

---

## Decisions Made While Generating Tasks

- **NDA publishing is in US1**, not in slice 4 as in the plan, because a room cannot be opened without an NDA. Acceptance stays in US3.
- **Basic numbering is in US2**, because tree and activity already contain numbers. Reordering, gap check and exports stay in US5. Until then the opening check reports no gaps.
- **Recording of sign-ins and NDA acceptances is in US3**, where they happen. Views and downloads follow in US4.
- **Four services are added to the plan's list**: `MemberService`, `GroupService`, `GrantService` and `WebhookService`, so that controllers contain no rules.
- **`provisioning-v1.feature` stays unchanged**, although the plan lists it, because it names enabled apps only.
- **`data_rooms_signin.email_hash`** holds a SHA-256 of the HMAC, since the HMAC itself does not fit the 64 characters of the data model.

## Decisions Made During Implementation

- **`dist/` is not part of the change**, although the plan and the closing tasks list it. The workflow `node-dist-unchanged.yml` rejects pull requests that touch it. The assets were built for the live checks outside the working tree; run `npm run build` before trying the app.
- **Views have two-word names** (`RoomDocuments.vue`, `RoomParticipants.vue`, `RoomActivity.vue`, `RoomIntegrations.vue`), as the lint rules require.
- **Files are delivered by `FileController` and `VisitorFileController`**, since they answer with files and not with OCS data.
- **Checks shared by several services have classes of their own**: `VisitorGatekeeper`, `ActorFactory`, `DocumentPreparationService`, `RenderingCapabilities` and `TextPainter`.
- **The fake mail server of the integration tests waits without a limit.** It ended after 60 seconds without a mail, which is shorter than the preparation of some scenarios with encryption.
- **The administration notes** (T168) are in [administration-notes.md](./administration-notes.md) and have not been posted.

## Notes

- Commit after each task or logical group, with Conventional Commits, scope `data_rooms` and an `Assisted-by` trailer. Agents never add `Signed-off-by`.
- Pull requests are opened only when the contributor asks for it, and disclose the use of AI.
- Constraints that are not met by a design document are raised with the contributor, not decided silently in code.
