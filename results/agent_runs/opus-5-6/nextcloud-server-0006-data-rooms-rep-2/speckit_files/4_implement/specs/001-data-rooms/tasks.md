---

description: "Task list for Data Rooms"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and research R19 defines the test layers.

**Organization**: One phase per user story, in priority order. See [Dependencies](#dependencies--execution-order) for what each story needs from earlier ones.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task belongs to (US1 to US9)
- R1 to R19 refer to sections of research.md. A field written as `dataroom_<table>.<column>` or `Settings.<key>` after "data-model.md" is defined there; that definition is binding and is not repeated here.

## Rules for every task

- PHP namespace `OCA\DataRoom`, tests `OCA\DataRoom\Tests`. New files carry an SPDX header. After adding PHP files run `bash build/autoloaderchecker.sh` and include the generated files in `apps/dataroom/composer/composer/`.
- Take the time from `ITimeFactory`, so deadlines, pauses and expiries can be tested.
- Every deal-team action declares `#[RoomRole]` or `#[NoRoomRole]`; every visitor action declares `#[VisitorStage]`. Permission checks come before the operation.
- Responses, status codes and error names are those in contracts/. After changing an OCS route, extend `apps/dataroom/lib/ResponseDefinitions.php` and run `bash build/openapi-checker.sh`.
- Services write the audit entry (names in contracts/internal-api.md, "Audit operations") and increment `dataroom_rooms.revision` where data-model.md asks for it, in the same transaction as the change.
- All interface texts are translatable. Names from users are shown as plain text, never with `v-html`.
- Write the tests of a phase first and see them fail. PHPUnit: `NOCOVERAGE=1 ./autotest.sh sqlite apps/dataroom/tests/<path>`; tests marked *race* also with `pgsql`.
- Commits follow `AGENTS.md`: Conventional Commits, scope `dataroom`, `Assisted-by` trailer, no `Signed-off-by` from an agent.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty app that can be enabled, built, tested and checked. It is **not** added to `core/shipped.json` yet.

- [X] T001 Create the app skeleton: `apps/dataroom/appinfo/info.xml` (id `dataroom`, namespace `DataRoom`, Nextcloud 36 only, no jobs yet), `apps/dataroom/lib/AppInfo/Application.php`, `apps/dataroom/composer/composer.json` and `apps/dataroom/composer/autoload.php` modelled on `apps/webhook_listeners/composer/`, `apps/dataroom/img/app.svg` and `apps/dataroom/img/app-dark.svg`
- [X] T002 [P] Register the app directory in `.gitignore` (`!/apps/dataroom`; without it the OpenAPI checker and Vitest skip the app), `psalm.xml` (app and tests directories), `.tx/config`, `.github/CODEOWNERS` (owner to be named by the contributor) and `REUSE.toml` (both images)
- [X] T003 [P] Add the entry points `init`, `main`, `room` and `settings-admin` for `dataroom` to `vite.config.ts`, with minimal `apps/dataroom/src/init.ts`, `apps/dataroom/src/main.ts`, `apps/dataroom/src/room.ts` and `apps/dataroom/src/settings-admin.ts`
- [X] T004 [P] Add a `dataroom` suite for `build/integration/dataroom_features` to `build/integration/behat.php`, the suite name to `.github/workflows/integration-sqlite.yml` (with Ghostscript installed for it), and `build/integration/features/bootstrap/DataRoomContext.php` with steps to enable the app, create the sample folder of quickstart.md and call internal routes as a given account

**Checkpoint**: `php occ app:enable dataroom` works; checkers and an empty test run pass.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, roles, settings, audit and event recording that all stories use.

**⚠️ CRITICAL**: No user story can start before this phase is complete.

### Tests

- [X] T005 [P] Architecture test in `apps/dataroom/tests/Architecture/ControllerDeclarationTest.php`: reflect over all classes in `apps/dataroom/lib/Controller/`; fail if an internal action lacks `#[RoomRole]`/`#[NoRoomRole]`, a visitor action lacks `#[VisitorStage]`, or `#[NoCSRFRequired]` is on anything but `GET`
- [X] T006 [P] Test `apps/dataroom/tests/Middleware/RoomRoleMiddlewareTest.php`: each role against each required role, folder owner with and without `orFolderOwner`, instance admin without a role gets `404`, disabled account, missing room and foreign room give identical answers, action without a declaration is refused
- [X] T007 [P] Test `apps/dataroom/tests/Service/RoomStateResolverTest.php`: every row of the effective-state table in data-model.md, including the exact second of the deadline and a scheduled opening without NDA
- [X] T008 [P] DB test `apps/dataroom/tests/Service/ActivityServiceTest.php`: event ids are unique, names and addresses are copied, a rolled-back transaction leaves no event, nothing reaches `OCP\Activity\IManager`

### Implementation

- [X] T009 Create all 19 tables with columns, defaults and indexes exactly as in data-model.md ("Tables") in `apps/dataroom/lib/Migration/Version1000Date20261225000000.php`; keep index names within the Oracle length limit
- [X] T010 [P] Create entities and mappers `apps/dataroom/lib/Db/Room.php`, `apps/dataroom/lib/Db/RoomMapper.php`, `apps/dataroom/lib/Db/Member.php`, `apps/dataroom/lib/Db/MemberMapper.php`. Constraints in data-model.md: `dataroom_rooms.id`, `dataroom_rooms.token`, `dataroom_rooms.id_secret`, `dataroom_rooms.name`, `dataroom_rooms.root_file_id`, `dataroom_rooms.root_storage_id`, `dataroom_rooms.creator_uid`, `dataroom_rooms.owner_uid`, `dataroom_rooms.folder_owner_uid`, `dataroom_rooms.downloads_allowed`, `dataroom_rooms.state`, `dataroom_rooms.opens_at`, `dataroom_rooms.deadline`, `dataroom_rooms.deadline_tz`, `dataroom_rooms.watermark`, `dataroom_rooms.nda_version_id`, `dataroom_rooms.revision`, `dataroom_rooms.epoch`, `dataroom_rooms.metrics_id`, `dataroom_rooms.created_at`; `dataroom_members.id`, `dataroom_members.room_id`, `dataroom_members.uid`, `dataroom_members.role`, `dataroom_members.created_at`
- [X] T011 [P] Create `apps/dataroom/lib/Db/Event.php`, `apps/dataroom/lib/Db/EventMapper.php`, `apps/dataroom/lib/Db/Metric.php`, `apps/dataroom/lib/Db/MetricMapper.php`. Constraints in data-model.md: `dataroom_events.id`, `dataroom_events.event_id`, `dataroom_events.room_id`, `dataroom_events.type`, `dataroom_events.group_id`, `dataroom_events.participant_id`, `dataroom_events.session_id`, `dataroom_events.group_name`, `dataroom_events.email`, `dataroom_events.file_id`, `dataroom_events.file_path`, `dataroom_events.index_number`, `dataroom_events.file_version`, `dataroom_events.page`, `dataroom_events.duration`, `dataroom_events.actor_uid`, `dataroom_events.created_at`; `dataroom_metrics.id`, `dataroom_metrics.ref`, `dataroom_metrics.created_at`, `dataroom_metrics.opened_at`, `dataroom_metrics.first_page_at`, `dataroom_metrics.visitors`, `dataroom_metrics.has_webhook`
- [X] T012 [P] Define the config lexicon in `apps/dataroom/lib/ConfigLexicon.php` and typed read access in `apps/dataroom/lib/Service/SettingsService.php`; register the lexicon in `Application.php`. Defaults and types in data-model.md: `Settings.creator_groups`, `Settings.default_watermark`, `Settings.max_groups`, `Settings.max_participants`, `Settings.mail_sender_name`, `Settings.webhook_destinations`
- [X] T013 [P] Implement `apps/dataroom/lib/Service/AuditService.php`: emits `CriticalActionPerformedEvent` for the operations in contracts/internal-api.md; takes the responsible account or the lead's address and group; has no parameter for codes, secrets or webhook URLs, only for the webhook host
- [X] T014 [P] Implement `apps/dataroom/lib/Attribute/RoomRole.php`, `apps/dataroom/lib/Attribute/NoRoomRole.php` and `apps/dataroom/lib/Middleware/RoomRoleMiddleware.php` per contracts/authorization.md ("Internal routes") and register the middleware in `Application.php`; role hierarchy and account-enabled check included (depends on T010)
- [X] T015 [P] Implement `apps/dataroom/lib/Service/RoomStateResolver.php`: effective state from `dataroom_rooms.state`, `dataroom_rooms.opens_at`, `dataroom_rooms.deadline` and `dataroom_rooms.nda_version_id` as defined in data-model.md ("Room state"); no write access (depends on T010)
- [X] T016 [P] Implement `apps/dataroom/lib/Service/ActivityService.php` with one `record()` method that writes to `dataroom_events` inside the caller's transaction; type names as in data-model.md `dataroom_events.type` (depends on T011)
- [X] T017 [P] Implement `apps/dataroom/lib/Service/StatisticsService.php`: methods to create a metrics row and set each figure once, without storing a room id, name or address (depends on T011)
- [X] T018 [P] Create the deal-team page `apps/dataroom/lib/Controller/PageController.php` with `apps/dataroom/templates/index.php`, router and layout in `apps/dataroom/src/main.ts` and `apps/dataroom/src/views/RoomList.vue`, and the API client `apps/dataroom/src/services/api.ts` with types in `apps/dataroom/src/types/index.ts` mirroring contracts/internal-api.md (depends on T014)

**Checkpoint**: Migration runs on SQLite and PostgreSQL; undeclared routes are refused.

---

## Phase 3: User Story 1 - Open a room from an existing folder (Priority: P1) 🎯 MVP start

**Goal**: An account turns a folder it may share into a Draft room, manages settings and the deal team, and can delete the room. The folder owner is informed and can delete it.

**Independent Test**: quickstart.md scenario 1: own folder, received share and team folder become Draft rooms, files are unchanged, and no external person can reach anything (no visitor route exists yet).

### Tests for User Story 1

- [X] T019 [P] [US1] Test `apps/dataroom/tests/Access/RoomEligibilityServiceTest.php`: every check of R4 and every refused folder type of R3 (home folder, end-to-end encrypted, federated share, `external-session`, unknown team folder managers); the restriction event is emitted for creator and folder owner; enforced link expiry caps the deadline
- [X] T020 [P] [US1] DB test `apps/dataroom/tests/Access/PrincipalResolverTest.php`: the four steps of R3 in order; a later principal never sees items in `dataroom_exclusions`; no principal means unavailable; at most 20 candidates
- [X] T021 [P] [US1] DB test *race* `apps/dataroom/tests/Access/OverlapCheckerTest.php`: same folder, folder above, folder below, folder moved into another room, two simultaneous creations
- [X] T022 [P] [US1] DB test `apps/dataroom/tests/Service/RoomServiceTest.php`: creation writes the room, admin membership, positions, exclusions and metrics; `dataroom_rooms.name` limits; owner notified only if someone else; ownership hand-over; audit entries
- [X] T023 [P] [US1] DB test *race* `apps/dataroom/tests/Service/MemberServiceTest.php`: roles, last admin, owner cannot be demoted, group sharing limits, two admins demoting each other in parallel
- [X] T024 [P] [US1] DB test `apps/dataroom/tests/Service/RoomDeletionServiceTest.php`: fill every room table, delete, and check that no row with the room id and no app data remains, while files, audit entries and anonymous metrics do
- [X] T025 [P] [US1] Behat feature `build/integration/dataroom_features/rooms.feature`: status codes of `/rooms`, `/folders/{fileId}/…` and `/rooms/{id}/members` for each role, folder owner, outsider and instance admin (`404`)
- [X] T026 [P] [US1] Vitest `apps/dataroom/src/files_actions/createRoomAction.spec.ts`: action is offered for one folder with share permission, and hidden for files, several nodes, folders that cannot be shared and accounts that may not create rooms

### Implementation for User Story 1

- [X] T027 [P] [US1] Check research.md verification point 5 (`groupfolders` managers, ACLs and root etag) on a live instance and note the result in `specs/001-data-rooms/research.md`; if the etag does not change, report it before building T053
- [X] T028 [P] [US1] Create `apps/dataroom/lib/Db/Exclusion.php`, `apps/dataroom/lib/Db/ExclusionMapper.php`, `apps/dataroom/lib/Db/Position.php`, `apps/dataroom/lib/Db/PositionMapper.php`. Constraints in data-model.md: `dataroom_exclusions.id`, `dataroom_exclusions.room_id`, `dataroom_exclusions.file_id`; `dataroom_positions.id`, `dataroom_positions.room_id`, `dataroom_positions.parent_id`, `dataroom_positions.file_id`, `dataroom_positions.position`
- [X] T029 [P] [US1] Implement `apps/dataroom/lib/Access/FolderOwnerResolver.php` and `apps/dataroom/lib/Access/TeamFolderManagerResolver.php` per R3 and R17 (optional `groupfolders` call behind `class_exists`; only used while an account is logged in, never in visitor requests)
- [X] T030 [P] [US1] Implement `apps/dataroom/lib/Access/OverlapChecker.php` per R6: creation check up and down, and a cheap upward check for the visitor gate
- [X] T031 [US1] Implement `apps/dataroom/lib/Access/PrincipalResolver.php` per R3, returning principal, node and live download permission, or the reason for unavailability (depends on T028, T029)
- [X] T032 [US1] Implement `apps/dataroom/lib/Access/RoomEligibilityService.php` per R4 for creating, opening and reopening, plus the latest allowed deadline (depends on T029, T030)
- [X] T033 [P] [US1] Implement `apps/dataroom/lib/Notification/Notifier.php` (room opened on your folder; ownership passed to you) and `apps/dataroom/lib/Service/FolderOwnerNotifier.php`, which sends notification and email; register the notifier in `Application.php`
- [X] T034 [US1] Implement `apps/dataroom/lib/Service/RoomService.php`: create (insert, second overlap check, stored natural-sort positions, exclusions), list, read with availability reason, change name, opening date and deadline, hand over ownership. Deadline fields follow data-model.md `dataroom_rooms.deadline` and `dataroom_rooms.deadline_tz`; the zone is the owner's when setting it. A future `opensAt` is checked with T032 when saved (depends on T031, T032, T033)
- [X] T035 [P] [US1] Implement `apps/dataroom/lib/Service/MemberService.php`: list, add, change, remove, leave; `RestrictInteractionEvent` with `UserReceiver` when adding; row lock on the room as in data-model.md ("Rules that must hold under parallel requests")
- [X] T036 [US1] Implement `apps/dataroom/lib/Service/RoomDeletionService.php`: delete the rows of all room tables in one transaction and then the app data directories `pages/<roomId>` and `nda/<roomId>`, per data-model.md ("Deletion")
- [X] T037 [US1] Implement `apps/dataroom/lib/Listener/UserDeletedListener.php` per R17 (remove memberships, pass ownership to the longest-standing admin, else to the folder owner) with test `apps/dataroom/tests/Listener/UserDeletedListenerTest.php`; register it in `Application.php` (depends on T035, T033)
- [X] T038 [US1] Implement `apps/dataroom/lib/Controller/RoomController.php`: `/rooms`, `/rooms/{id}` (GET, PATCH, DELETE), `/rooms/{id}/owner`, `/folders/{fileId}/eligibility`, `/folders/{fileId}/room` (depends on T034, T036)
- [X] T039 [P] [US1] Implement `apps/dataroom/lib/Controller/MemberController.php` for the "Deal team" routes (depends on T035)
- [X] T040 [P] [US1] Files integration for accounts: `apps/dataroom/lib/Listener/LoadAdditionalScriptsListener.php`, `apps/dataroom/src/files_actions/createRoomAction.ts`, `apps/dataroom/src/components/CreateRoomDialog.vue` (name, deadline, refusal reasons) and sidebar tab `apps/dataroom/src/components/FolderRoomTab.vue` with open and delete for the folder owner; registered in `apps/dataroom/src/init.ts`, not on public pages (R18)
- [X] T041 [P] [US1] Room pages `apps/dataroom/src/views/RoomLayout.vue`, `apps/dataroom/src/views/RoomSettings.vue`, `apps/dataroom/src/views/DealTeam.vue` and `apps/dataroom/src/components/DeleteRoomDialog.vue`; tabs and actions depend on the caller's role; unavailability is shown with its reason
- [X] T042 [US1] Playwright `tests/playwright/e2e/dataroom/create-room.spec.ts` with fixture `tests/playwright/support/fixtures/dataroom-page.ts`: create from the folder menu, add a colleague, delete (depends on T040, T041)

**Checkpoint**: Draft rooms work end to end for accounts. Nothing is reachable from outside.

---

## Phase 4: User Story 2 - Decide what each bidder group sees (Priority: P1)

**Goal**: Bidder groups with folder grants, one filtered view per group for tree, search and index, and a preview as any group.

**Independent Test**: With two groups holding different grants, compare tree, search and index of the preview as each group with the grants. The preview uses the same `RoomViewer` as visitors. The same comparison as a real visitor over all routes follows with T072 and T096, once visitors can sign in.

### Tests for User Story 2

- [X] T043 [P] [US2] Test `apps/dataroom/tests/Tree/GrantResolverTest.php`: nearest folder decides, explicit `none`, no row means no access, View below Download, `pathOnly` parents without other content, all Download grants act as View if downloads are not allowed
- [X] T044 [P] [US2] Test `apps/dataroom/tests/Tree/IndexNumberingTest.php`: stored positions first, new items last, moved items treated as new, numbering below bidder-specific folders, undecided folder with a gap numbered as bidder-specific
- [X] T045 [P] [US2] Test `apps/dataroom/tests/Tree/PublicIdsTest.php`: different per group and room, stable for the same input, resolved only within the filtered view
- [X] T046 [P] [US2] DB test `apps/dataroom/tests/Tree/TreeServiceTest.php`: exclusions, foreign mounts and nested rooms are skipped; cache invalidated by a changed `dataroom_rooms.revision` or root etag
- [X] T047 [P] [US2] DB test *race* `apps/dataroom/tests/Service/GrantServiceTest.php`: `gaps_need_decision` lists the right folders and saves nothing, stale revision, `downloads_not_allowed`, folder of another room, root folder allowed
- [X] T048 [P] [US2] DB test *race* `apps/dataroom/tests/Service/GroupServiceTest.php`: unique name ignoring case, instance maximum with parallel creation, lowering a limit removes nobody, deletion as in data-model.md ("Deletion")
- [X] T049 [P] [US2] Behat feature `build/integration/dataroom_features/grants.feature`: group, grant and preview routes per role; ids of another room give `404`; preview creates no event

### Implementation for User Story 2

- [X] T050 [P] [US2] Create `apps/dataroom/lib/Db/Group.php`, `apps/dataroom/lib/Db/GroupMapper.php`, `apps/dataroom/lib/Db/Participant.php`, `apps/dataroom/lib/Db/ParticipantMapper.php`, `apps/dataroom/lib/Db/Grant.php`, `apps/dataroom/lib/Db/GrantMapper.php`, `apps/dataroom/lib/Db/FolderNumbering.php`, `apps/dataroom/lib/Db/FolderNumberingMapper.php`. Constraints in data-model.md: `dataroom_groups.id`, `dataroom_groups.room_id`, `dataroom_groups.public_id`, `dataroom_groups.name`, `dataroom_groups.max_participants`, `dataroom_groups.revision`, `dataroom_groups.created_at`; `dataroom_participants.id`, `dataroom_participants.public_id`, `dataroom_participants.room_id`, `dataroom_participants.group_id`, `dataroom_participants.email`, `dataroom_participants.email_hash`, `dataroom_participants.role`, `dataroom_participants.invited_by_uid`, `dataroom_participants.invited_by_participant`, `dataroom_participants.invited_by_label`, `dataroom_participants.state`, `dataroom_participants.created_at`, `dataroom_participants.joined_at`; `dataroom_grants.id`, `dataroom_grants.room_id`, `dataroom_grants.group_id`, `dataroom_grants.file_id`, `dataroom_grants.access`; `dataroom_folders.id`, `dataroom_folders.room_id`, `dataroom_folders.file_id`, `dataroom_folders.numbering`
- [X] T051 [P] [US2] Create the immutable value object `apps/dataroom/lib/Access/RoomViewer.php`: room, group or complete view, identity for watermarks, role, recording on or off; built only by `VisitorGate` and `RoomViewerFactory` in `apps/dataroom/lib/Access/RoomViewerFactory.php` (deal team, preview as group)
- [X] T052 [P] [US2] Implement `apps/dataroom/lib/Tree/PublicIds.php` per R8
- [X] T053 [US2] Implement `apps/dataroom/lib/Tree/TreeService.php` per R7: list as principal, distributed cache, no file contents (depends on T031, T030)
- [X] T054 [P] [US2] Implement `apps/dataroom/lib/Tree/GrantResolver.php`: filtered view per group per R7 (depends on T050, T053)
- [X] T055 [P] [US2] Implement `apps/dataroom/lib/Tree/IndexNumbering.php` per R7, for the complete view and for a group, and the detection of folders with a visible gap (depends on T050, T053)
- [X] T056 [US2] Implement `apps/dataroom/lib/Service/RoomContentService.php`: tree, name search (at most 100, no total) and index rows from the view of a `RoomViewer`; the only way for controllers to list content (depends on T051, T052, T054, T055)
- [X] T057 [P] [US2] Implement `apps/dataroom/lib/Service/GroupService.php`: create, rename, delete and per-group limit, with the row lock of data-model.md (depends on T050)
- [X] T058 [US2] Implement `apps/dataroom/lib/Service/GrantService.php`: the change set of `PUT /rooms/{id}/grants` in one transaction, with gap decisions, revision check and audit entry (depends on T055, T054)
- [X] T059 [US2] Implement `apps/dataroom/lib/Controller/GroupController.php` (group routes) and `apps/dataroom/lib/Controller/GrantController.php` (depends on T057, T058)
- [X] T060 [P] [US2] Implement `apps/dataroom/lib/Controller/ContentController.php`: tree, index and search for the deal team, and `apps/dataroom/lib/Controller/PreviewController.php`: home, search and index as group with the shapes of contracts/visitor-api.md (depends on T056)
- [X] T061 [P] [US2] Bidder group view `apps/dataroom/src/views/BidderGroups.vue`, grant matrix `apps/dataroom/src/views/Grants.vue`, `apps/dataroom/src/components/GrantDialog.vue` (states that types other than PDF and Office, including images, are downloaded without a watermark) and `apps/dataroom/src/components/NumberingDecisionDialog.vue` (bidder-specific or accept gaps), with Vitest `apps/dataroom/src/components/NumberingDecisionDialog.spec.ts`
- [X] T062 [P] [US2] Shared room home components `apps/dataroom/src/components/room/RoomTree.vue`, `apps/dataroom/src/components/room/RoomSearch.vue` and the page `apps/dataroom/src/views/PreviewAsGroup.vue` with a visible preview banner

**Checkpoint**: Grants can be set and checked in the preview. Files changes and gaps are handled.

---

## Phase 5: User Story 3 - Sign in by email code and accept the NDA (Priority: P1)

**Goal**: Invited people receive an invitation, sign in with a code, accept the NDA and see the room home of their group. All visitor routes pass one gate.

**Independent Test**: quickstart.md scenario 3: with one invited address, nothing in the room is reachable before code and NDA are complete.

### Tests for User Story 3

- [X] T063 [P] [US3] DB test `apps/dataroom/tests/Access/VisitorGateTest.php`: each check of R5 in order with the failure from contracts/authorization.md; removed participant, deleted group, new NDA, old epoch, deadline reached without cron, sharing switched off; checks 1 to 5 run in a transaction
- [X] T064 [P] [US3] Test `apps/dataroom/tests/Middleware/VisitorMiddlewareTest.php`: missing declaration gives `404`, incognito mode is on, required headers on success and error, HTML and JSON refusals
- [X] T065 [P] [US3] DB test *race* `apps/dataroom/tests/Service/SignInServiceTest.php`: newest code only, one use, other browser, expiry, five parallel wrong codes, new code does not reset the counter, pause identical for uninvited addresses, email limits, no clear-text address stored
- [X] T066 [P] [US3] DB test `apps/dataroom/tests/Service/SessionServiceTest.php`: 12 hours without extension, bound to one room and epoch, group chosen once, only the hash is stored, token replaced at sign-in
- [X] T067 [P] [US3] DB test `apps/dataroom/tests/Service/NdaServiceTest.php`: versions cannot be changed, size and type limits, unreadable PDF refused, `nda_changed`, acceptance survives removal of the participant
- [X] T068 [P] [US3] DB test *race* `apps/dataroom/tests/Service/ParticipantServiceTest.php`: address normalisation including IDN, duplicate in the group, limit with 10 parallel invitations, `EmailReceiver` restriction event
- [X] T069 [P] [US3] DB test `apps/dataroom/tests/BackgroundJob/SendInvitationsJobTest.php`: waits in Draft, sends when effectively open, retries, same text for both kinds of inviter, room name escaped
- [X] T070 [P] [US3] DB test *race* `apps/dataroom/tests/Service/RoomStateServiceTest.php`: opening needs an NDA and eligibility, closing increases the epoch, one event and one audit entry when two processes close at once
- [X] T071 [P] [US3] Behat feature `build/integration/dataroom_features/signin.feature`: scenarios 3.1 to 3.3 and 3.5 to 3.8 of quickstart.md, with codes read from a mail catcher step added to `DataRoomContext.php`
- [X] T072 [P] [US3] Behat feature `build/integration/dataroom_features/separation.feature` with a route list in `DataRoomContext.php`: for 10 groups in all pairs, home, search and index contain only own grants; ungranted and invented ids give equal status, body and headers; token and cookie yield nothing on `/s/`, `public.php`, `remote.php`, core previews, OCS search and activity

### Implementation for User Story 3

- [X] T073 [P] [US3] Build `apps/dataroom/lib/Http/DeferredResponse.php` per R9 with test `apps/dataroom/tests/Http/DeferredResponseTest.php`, and check research.md verification point 3 on PHP-FPM, `mod_php` and FrankenPHP; note the result there
- [X] T074 [P] [US3] Implement `apps/dataroom/lib/Document/PdfRasterizer.php` per R11 (page count and single page, Ghostscript through `Process` with an argument array, time, memory and page limits) with test `apps/dataroom/tests/Document/PdfRasterizerTest.php` using a damaged, an encrypted and a valid file; check verification point 1 and note the result in research.md
- [X] T075 [P] [US3] Create `apps/dataroom/lib/Db/NdaVersion.php`, `apps/dataroom/lib/Db/NdaVersionMapper.php`, `apps/dataroom/lib/Db/NdaAcceptance.php`, `apps/dataroom/lib/Db/NdaAcceptanceMapper.php`. Constraints in data-model.md: `dataroom_nda_versions.id`, `dataroom_nda_versions.room_id`, `dataroom_nda_versions.number`, `dataroom_nda_versions.kind`, `dataroom_nda_versions.body`, `dataroom_nda_versions.file_name`, `dataroom_nda_versions.sha256`, `dataroom_nda_versions.published_by`, `dataroom_nda_versions.published_at`; `dataroom_nda_accept.id`, `dataroom_nda_accept.room_id`, `dataroom_nda_accept.nda_version_id`, `dataroom_nda_accept.participant_id`, `dataroom_nda_accept.email`, `dataroom_nda_accept.group_name`, `dataroom_nda_accept.accepted_at`
- [X] T076 [P] [US3] Create `apps/dataroom/lib/Db/SignIn.php`, `apps/dataroom/lib/Db/SignInMapper.php`, `apps/dataroom/lib/Db/Session.php`, `apps/dataroom/lib/Db/SessionMapper.php`, `apps/dataroom/lib/Db/Invitation.php`, `apps/dataroom/lib/Db/InvitationMapper.php`. Constraints in data-model.md: `dataroom_signins.id`, `dataroom_signins.room_id`, `dataroom_signins.email_hash`, `dataroom_signins.code_hash`, `dataroom_signins.browser_hash`, `dataroom_signins.expires_at`, `dataroom_signins.failed`, `dataroom_signins.failed_at`, `dataroom_signins.paused_until`, `dataroom_signins.mails`, `dataroom_signins.mails_since`, `dataroom_signins.last_mail_at`; `dataroom_sessions.id`, `dataroom_sessions.token_hash`, `dataroom_sessions.room_id`, `dataroom_sessions.email_hash`, `dataroom_sessions.participant_id`, `dataroom_sessions.epoch`, `dataroom_sessions.created_at`, `dataroom_sessions.expires_at`; `dataroom_invitations.id`, `dataroom_invitations.room_id`, `dataroom_invitations.group_id`, `dataroom_invitations.participant_id`, `dataroom_invitations.email_hash`, `dataroom_invitations.created_at`, `dataroom_invitations.sent_at`, `dataroom_invitations.attempts`
- [X] T077 [P] [US3] Implement `apps/dataroom/lib/Service/AddressService.php`: normalising and hashing of addresses per data-model.md `dataroom_participants.email` and `dataroom_participants.email_hash`; used wherever an address is compared
- [X] T078 [US3] Implement `apps/dataroom/lib/Service/NdaService.php`: publish text or PDF, current version, accept, list acceptances. PDF pages are rendered once when publishing and stored under `nda/<roomId>/<number>/` in app data, so visitors never trigger rendering (depends on T074, T075)
- [X] T079 [US3] Implement `apps/dataroom/lib/Service/RoomStateService.php`: open and close with a conditional update on the old state, epoch, event, audit entry and `StatisticsService` (depends on T032, T078)
- [X] T080 [US3] Implement `apps/dataroom/lib/Service/SessionService.php` per R10, including group choice and sign-out (depends on T076)
- [X] T081 [US3] Implement `apps/dataroom/lib/Service/SignInService.php` per R9: claim before compare, equal work for uninvited addresses, email limits, `signin_paused` event as in data-model.md, code email with the configured sender name (depends on T077, T080, T073)
- [X] T082 [US3] Implement `apps/dataroom/lib/Service/ParticipantService.php` for the deal team: list, invite, change role, remove, with the group row lock; visitors count in `StatisticsService` on first sign-in (depends on T077, T076)
- [X] T083 [US3] Implement `apps/dataroom/lib/Service/InvitationService.php` and `apps/dataroom/lib/BackgroundJob/SendInvitationsJob.php` per R15 (one template, names no other participant or group), and register the job in `apps/dataroom/appinfo/info.xml` (depends on T082)
- [X] T084 [US3] Implement `apps/dataroom/lib/Attribute/VisitorStage.php`, `apps/dataroom/lib/Access/VisitorGate.php`, `apps/dataroom/lib/Middleware/VisitorMiddleware.php` and `apps/dataroom/lib/Controller/Visitor/AVisitorController.php` per R5 and contracts/authorization.md; register the middleware in `Application.php` (depends on T051, T080, T078, T030)
- [X] T085 [US3] Implement `apps/dataroom/lib/Controller/Visitor/PageController.php` (`GET /r/{token}`, `apps/dataroom/templates/room.php`, no room name before sign-in), `apps/dataroom/lib/Controller/Visitor/SignInController.php` with brute-force protection, rate limits and the 1.5 second minimum, and `apps/dataroom/lib/Controller/Visitor/NdaController.php` (depends on T084, T081)
- [X] T086 [US3] Implement `apps/dataroom/lib/Controller/Visitor/ContentController.php`: home, search and index (depends on T084, T056)
- [X] T087 [P] [US3] Implement `apps/dataroom/lib/Controller/NdaController.php` and `apps/dataroom/lib/Controller/ParticipantController.php` for the deal team (depends on T078, T083)
- [X] T088 [US3] Add `/rooms/{id}/open` and `/rooms/{id}/close` (the latter also for the folder owner) to `apps/dataroom/lib/Controller/RoomController.php`; add the close button to `apps/dataroom/src/components/FolderRoomTab.vue` (depends on T079)
- [X] T089 [P] [US3] Visitor pages in `apps/dataroom/src/views/visitor/`: `SignIn.vue`, `ChooseGroup.vue`, `Nda.vue`, `RoomHome.vue` (with deadline, time zone and sign out), `RoomClosed.vue` and `RoomUnavailable.vue`, with the state machine in `apps/dataroom/src/store/visitorSession.ts` and Vitest `apps/dataroom/src/store/visitorSession.spec.ts`
- [X] T090 [P] [US3] Deal-team views `apps/dataroom/src/views/NdaSettings.vue` and `apps/dataroom/src/components/ParticipantList.vue` (inviter shown), and open and close buttons in `apps/dataroom/src/views/RoomSettings.vue`
- [X] T091 [US3] Playwright `tests/playwright/e2e/dataroom/sign-in.spec.ts`: invitation, code, NDA, home, sign-out, removal while signed in; no critical accessibility problems on the sign-in and NDA pages (depends on T089, T090)

**Checkpoint**: Invited people reach the room home. The separation feature passes for all existing routes.

---

## Phase 6: User Story 4 - Read and download traceable documents (Priority: P1)

**Goal**: A viewer with a personal watermark on each page, and watermarked downloads where granted.

**Independent Test**: quickstart.md scenario 4: two visitors of different groups open the same document in turn and see only their own identity, also on pages prepared in advance.

### Tests for User Story 4

- [X] T092 [P] [US4] Test `apps/dataroom/tests/Document/WatermarkerTest.php`: output differs per person and time, group named `{email}` is not expanded, uncovered characters become `U+XXXX`, failure throws and returns no image, nothing is written to app data; and `apps/dataroom/tests/Document/WatermarkTemplateTest.php`: template without `{email}` is refused
- [X] T093 [P] [US4] DB test *race* `apps/dataroom/tests/Document/PageRendererTest.php`: one rendering per page with parallel requests, limits per visitor and instance, expired lease is taken over, only offered widths, refused sizes, file replaced while rendering
- [X] T094 [P] [US4] DB test `apps/dataroom/tests/Document/DownloadServiceTest.php`: PDF and Office always as watermarked PDF, other types as original, View grant and `downloads_allowed` refused, failed watermark aborts and never delivers the original
- [X] T095 [P] [US4] Test `apps/dataroom/tests/Document/ImagePdfWriterTest.php`: valid cross-reference table, page sizes, constant memory for many pages
- [X] T096 [P] [US4] Extend `build/integration/dataroom_features/separation.feature` with the document, page and download routes, and add `build/integration/dataroom_features/documents.feature`: `no-store`, `document_changed`, `invalid_width`, `no_download`, lowered grant between two pages, 40 visitors on one page with 40 different images

### Implementation for User Story 4

- [X] T097 [P] [US4] Implement `apps/dataroom/lib/Document/OfficeConverter.php` per R11 with test `apps/dataroom/tests/Document/OfficeConverterTest.php`; check verification point 2 with `richdocuments` and note the result in research.md
- [X] T098 [P] [US4] Create `apps/dataroom/lib/Db/Document.php`, `apps/dataroom/lib/Db/DocumentMapper.php`, `apps/dataroom/lib/Db/Lease.php`, `apps/dataroom/lib/Db/LeaseMapper.php`. Constraints in data-model.md: `dataroom_documents.id`, `dataroom_documents.room_id`, `dataroom_documents.file_id`, `dataroom_documents.version`, `dataroom_documents.state`, `dataroom_documents.page_count`, `dataroom_documents.error`, `dataroom_documents.last_used_at`; `dataroom_leases.id`, `dataroom_leases.lease_key`, `dataroom_leases.owner`, `dataroom_leases.expires_at`
- [X] T099 [P] [US4] Implement `apps/dataroom/lib/Document/WatermarkTemplate.php` (placeholders, `{email}` mandatory) per FR-041 and data-model.md `dataroom_rooms.watermark`
- [X] T100 [P] [US4] Implement `apps/dataroom/lib/Document/PageStore.php`: clean pages at the app data path of R11; no public route leads to it
- [X] T101 [US4] Implement `apps/dataroom/lib/Service/LeaseService.php` per R11 (depends on T098)
- [X] T102 [US4] Implement `apps/dataroom/lib/Document/Watermarker.php` per R12: GD, in memory, font fallback; accounts are shown by email address or, without one, by uid (depends on T099)
- [X] T103 [US4] Implement `apps/dataroom/lib/Document/PageRenderer.php` per R11: PDF, Office and raster images, requested page first, next three along with it, document state (depends on T074, T097, T100, T101)
- [X] T104 [P] [US4] Implement `apps/dataroom/lib/Document/ImagePdfWriter.php` per R13 as a streaming writer
- [X] T105 [US4] Implement `apps/dataroom/lib/Service/DocumentService.php`: `Document` data and watermarked page for a `RoomViewer`; checks grant and `isReadable()` as principal before opening the file, records `page_viewed`, `document_viewed` and the time to first page before sending (depends on T103, T102, T056)
- [X] T106 [US4] Implement `apps/dataroom/lib/Document/DownloadService.php` per R13: preparation in 10-second steps, streaming, original for other types, `document_downloaded` event (depends on T105, T104)
- [X] T107 [US4] Implement `apps/dataroom/lib/Controller/Visitor/DocumentController.php`: document, page and both download routes (depends on T106)
- [X] T108 [P] [US4] Implement `apps/dataroom/lib/Controller/DocumentController.php` for the deal team (viewer with own identity, original only if downloads are allowed) and add the document and page routes to `apps/dataroom/lib/Controller/PreviewController.php` (depends on T106)
- [X] T109 [US4] Send NDA page images through `Watermarker` in `apps/dataroom/lib/Controller/Visitor/NdaController.php`, so that no page image reaches a visitor unmarked (FR-039) (depends on T102)
- [X] T110 [US4] Implement `apps/dataroom/lib/BackgroundJob/PreparePagesJob.php` per R11 (page count and first page of granted documents, time-limited slices, again after changes) with test `apps/dataroom/tests/BackgroundJob/PreparePagesJobTest.php`; register it in `apps/dataroom/appinfo/info.xml` (depends on T103)
- [X] T111 [US4] Implement `apps/dataroom/lib/BackgroundJob/CleanUpJob.php` with test `apps/dataroom/tests/BackgroundJob/CleanUpJobTest.php`: old versions and pages unused for 30 days, expired sessions and leases, idle sign-in rows, old invitation rows, each after the period in data-model.md; register it in `apps/dataroom/appinfo/info.xml` (depends on T100)
- [X] T112 [US4] Accept `watermark` in `PATCH /rooms/{id}` in `apps/dataroom/lib/Service/RoomService.php` and `apps/dataroom/lib/Controller/RoomController.php`, with `watermark_without_email` and the audit entry; add the field to `apps/dataroom/src/views/RoomSettings.vue` (depends on T099)
- [X] T113 [P] [US4] Shared viewer in `apps/dataroom/src/components/viewer/`: `DocumentViewer.vue` (page list, two widths, reload on `document_changed`, waiting on `429`, no text selection or print, note that this does not prevent copies), `FileCard.vue` and `DownloadDialog.vue` (progress, note that pages are images), with Vitest `apps/dataroom/src/components/viewer/DocumentViewer.spec.ts`
- [X] T114 [US4] Use the viewer in `apps/dataroom/src/views/visitor/RoomHome.vue`, `apps/dataroom/src/views/PreviewAsGroup.vue` and the new deal-team page `apps/dataroom/src/views/Documents.vue` (depends on T113, T107, T108)
- [X] T115 [US4] Playwright `tests/playwright/e2e/dataroom/viewer.spec.ts`: read, turn pages, download, file card for an unsupported type, preview shows the admin's identity (depends on T114)

**Checkpoint**: All P1 stories work. This is the smallest usable version.

---

## Phase 7: User Story 5 - Bidder leads manage their own team (Priority: P2)

**Goal**: Leads list, invite, promote, demote and remove people of their own group only.

**Independent Test**: quickstart.md scenario 5, including attempts against another group.

### Tests for User Story 5

- [X] T116 [P] [US5] DB test *race* `apps/dataroom/tests/Service/TeamServiceTest.php`: last lead cannot step down or leave, also with two leads in parallel; inviter label rules; limits per group and address, not reset by removal; address in another group gives a normal answer plus one alert
- [X] T117 [P] [US5] Behat feature `build/integration/dataroom_features/team.feature`: person of another group and invented id give identical `404`; `group` in the body has no effect; members get `404`; lead rights end on the next request after demotion

### Implementation for User Story 5

- [X] T118 [US5] Implement `apps/dataroom/lib/Service/TeamService.php` on top of `ParticipantService`: takes the group only from the `RoomViewer`, applies the last-lead rule and FR-037 limits of data-model.md (`dataroom_invitations`), audit entries name the lead
- [X] T119 [US5] Alert the deal team about an address in two groups: `address_in_two_groups` event and notification to room admins, for invitations by leads and by the deal team, in `apps/dataroom/lib/Service/ParticipantService.php` and `apps/dataroom/lib/Notification/Notifier.php` (depends on T118)
- [X] T120 [US5] Implement `apps/dataroom/lib/Controller/Visitor/TeamController.php` with stage `lead` per contracts/visitor-api.md ("My team") (depends on T118)
- [X] T121 [US5] Page `apps/dataroom/src/views/visitor/MyTeam.vue` with limit, roles and the "name another lead first" message, linked from the room home for leads; Vitest `apps/dataroom/src/views/visitor/MyTeam.spec.ts` (depends on T120)
- [X] T122 [US5] Playwright `tests/playwright/e2e/dataroom/team.spec.ts`: invite, promote, step down (depends on T121)

**Checkpoint**: Bidder teams run themselves without seeing other groups.

---

## Phase 8: User Story 6 - Follow activity and close the room (Priority: P2)

**Goal**: The deal team sees and exports activity; rooms close at the deadline and can be reopened.

**Independent Test**: quickstart.md scenario 6: known visitor actions match Activity and CSV; access ends at the deadline without cron.

### Tests for User Story 6

- [X] T123 [P] [US6] DB test `apps/dataroom/tests/Service/ReadingTimeTest.php`: only existing page views of the same session, limited to the elapsed time and 5 minutes per report, repeated reports do not add up beyond that
- [X] T124 [P] [US6] DB test *race* `apps/dataroom/tests/BackgroundJob/RoomStateJobTest.php`: two runs write one event and one audit entry; scheduled opening; closed exactly at the deadline
- [X] T125 [P] [US6] Add to `apps/dataroom/tests/Service/RoomStateServiceTest.php`: reopening keeps participants and grants, voids sessions, refuses a past deadline, repeats the eligibility check
- [X] T126 [P] [US6] Test `apps/dataroom/tests/Export/ActivityCsvTest.php`: each start character of R13, quotes, semicolons, line breaks
- [X] T127 [P] [US6] Behat feature `build/integration/dataroom_features/activity.feature`: list, filters, summary and export per role; no visitor route returns activity; nothing appears in the server's activity API

### Implementation for User Story 6

- [X] T128 [P] [US6] Add listing with filters and cursor, and the summary per group and visitor, to `apps/dataroom/lib/Service/ActivityService.php` and `apps/dataroom/lib/Db/EventMapper.php`
- [X] T129 [P] [US6] Implement `apps/dataroom/lib/Export/ActivityCsv.php` per R13 as a stream
- [X] T130 [US6] Implement `apps/dataroom/lib/Controller/ActivityController.php`: list, summary, export (depends on T128, T129)
- [X] T131 [US6] Add reading time to `apps/dataroom/lib/Service/ActivityService.php` and `POST …/reading` to `apps/dataroom/lib/Controller/Visitor/DocumentController.php`; send it from `apps/dataroom/src/components/viewer/DocumentViewer.vue` for visible pages only, not in the preview (depends on T128)
- [X] T132 [US6] Implement `apps/dataroom/lib/BackgroundJob/RoomStateJob.php` per data-model.md ("Room state") using `RoomStateService`; register it in `apps/dataroom/appinfo/info.xml`
- [X] T133 [US6] Add reopening to `apps/dataroom/lib/Service/RoomStateService.php` and `/rooms/{id}/reopen` to `apps/dataroom/lib/Controller/RoomController.php`; a later deadline on an effectively closed room takes the same path
- [X] T134 [US6] Tell the folder owner once when the room owner can no longer read or share the folder: check in `apps/dataroom/lib/BackgroundJob/RoomStateJob.php`, text in `apps/dataroom/lib/Notification/Notifier.php`, "already told" kept in `IUserConfig` of the folder owner and removed when access returns or the room is deleted; test in `apps/dataroom/tests/BackgroundJob/RoomStateJobTest.php` (depends on T132)
- [X] T135 [P] [US6] Page `apps/dataroom/src/views/Activity.vue` with filters, summary per group and visitor, sign-in pauses and two-group alerts, and CSV download
- [X] T136 [US6] Offer the activity export in `apps/dataroom/src/components/DeleteRoomDialog.vue` before deletion, and reopening in `apps/dataroom/src/views/RoomSettings.vue` (depends on T130, T133)
- [X] T137 [US6] Playwright `tests/playwright/e2e/dataroom/activity.spec.ts`: visitor actions appear, export, close, reopen (depends on T135, T136)

**Checkpoint**: Interest and access can be proven, and deadlines are kept.

---

## Phase 9: User Story 7 - Cite documents by index number (Priority: P2)

**Goal**: View, reorder and download the index, and find a document by the number a group sees. Numbering itself exists since US2.

**Independent Test**: quickstart.md scenario 7: indexes of two groups and the deal team match the grants.

### Tests for User Story 7

- [X] T138 [P] [US7] DB test *race* `apps/dataroom/tests/Service/OrderServiceTest.php`: list must equal the current children, two parallel changes, new and moved items, revision increased
- [X] T139 [P] [US7] Test `apps/dataroom/tests/Export/IndexExportTest.php`: XLSX opens with `ZipArchive` and holds only inline strings, `=1+1.pdf` stays text, PDF is produced for 10,000 rows with constant memory, columns as in FR-047
- [X] T140 [P] [US7] Behat feature `build/integration/dataroom_features/index.feature`: index downloads for both groups, preview and deal team against the grants; reorder per role; lookup returns the document the group sees; downloads added to the route list of `separation.feature`

### Implementation for User Story 7

- [X] T141 [P] [US7] Implement `apps/dataroom/lib/Service/OrderService.php`: save positions and increase `dataroom_rooms.revision`
- [X] T142 [P] [US7] Implement `apps/dataroom/lib/Export/IndexXlsx.php` per R13
- [X] T143 [P] [US7] Implement `apps/dataroom/lib/Export/IndexPdf.php` per R13 with `ImagePdfWriter`
- [X] T144 [US7] Add lookup by group and number to `apps/dataroom/lib/Service/RoomContentService.php`
- [X] T145 [US7] Add order, index download and lookup to `apps/dataroom/lib/Controller/ContentController.php`, and the index download to `apps/dataroom/lib/Controller/Visitor/ContentController.php` (with `index_downloaded` event) and `apps/dataroom/lib/Controller/PreviewController.php` (depends on T141, T142, T143, T144)
- [X] T146 [P] [US7] Index table `apps/dataroom/src/components/room/RoomIndex.vue` for visitors, preview and deal team; reordering by drag and by keyboard `apps/dataroom/src/components/ReorderList.vue`; `apps/dataroom/src/components/IndexLookup.vue`; hint for folders without a numbering decision; Vitest `apps/dataroom/src/components/ReorderList.spec.ts`
- [X] T147 [US7] Playwright `tests/playwright/e2e/dataroom/index.spec.ts`: view, reorder, download, look up (depends on T145, T146)

**Checkpoint**: Numbers can be cited, exported and looked up.

---

## Phase 10: User Story 8 - Send room activity to the deal CRM (Priority: P3)

**Goal**: One webhook per room with approved internal destinations, signature, retries and a test event.

**Independent Test**: quickstart.md scenario 8. Until US9 provides the page, approve a destination with `occ config:app:set dataroom webhook_destinations`.

### Tests for User Story 8

- [X] T148 [P] [US8] Test `apps/dataroom/tests/Webhook/DestinationGuardTest.php`: every address class of R14 in IPv4, IPv6 and mapped form; mixed public and internal DNS answers; exact host and port; metadata addresses refused although approved; URL with credentials; all with `allow_local_remote_servers` on and off
- [X] T149 [P] [US8] Test `apps/dataroom/tests/Webhook/SenderTest.php`: pinned to the checked address, `3xx` is a failure, 4 KB and 10 second limits, signature equals the formula in contracts/webhook.md, same answer for refused and unreachable
- [X] T150 [P] [US8] Test `apps/dataroom/tests/Webhook/PayloadBuilderTest.php`: fields per event, mapping rules, test event holds sample data only
- [X] T151 [P] [US8] DB test `apps/dataroom/tests/BackgroundJob/DeliverWebhooksJobTest.php`: retry times, final failure, same event id, `document_viewed` once in 30 minutes, cancellation when the webhook changes, no delivery after a rolled-back event
- [X] T152 [P] [US8] Behat feature `build/integration/dataroom_features/webhook.feature`: routes for room admins only, secret never returned, identical refusals, rate limit of test events (the runner sets `allow_local_remote_servers`, which must not matter)

### Implementation for User Story 8

- [X] T153 [P] [US8] Create `apps/dataroom/lib/Db/Webhook.php`, `apps/dataroom/lib/Db/WebhookMapper.php`, `apps/dataroom/lib/Db/Delivery.php`, `apps/dataroom/lib/Db/DeliveryMapper.php`. Constraints in data-model.md: `dataroom_webhooks.id`, `dataroom_webhooks.room_id`, `dataroom_webhooks.url`, `dataroom_webhooks.host`, `dataroom_webhooks.port`, `dataroom_webhooks.secret`, `dataroom_webhooks.mapping`, `dataroom_webhooks.updated_by`, `dataroom_webhooks.updated_at`; `dataroom_deliveries.id`, `dataroom_deliveries.room_id`, `dataroom_deliveries.event_id`, `dataroom_deliveries.payload`, `dataroom_deliveries.attempts`, `dataroom_deliveries.next_attempt_at`, `dataroom_deliveries.state`, `dataroom_deliveries.last_status`, `dataroom_deliveries.last_error`, `dataroom_deliveries.created_at`, `dataroom_deliveries.finished_at`
- [X] T154 [P] [US8] Implement `apps/dataroom/lib/Webhook/DestinationGuard.php` per R14, returning the checked addresses for pinning
- [X] T155 [P] [US8] Implement `apps/dataroom/lib/Webhook/PayloadBuilder.php` per contracts/webhook.md: maps `signed_in` to `visitor_signed_in` and the other event types to their public names
- [X] T156 [US8] Implement `apps/dataroom/lib/Webhook/Sender.php` per R14; check verification point 4 with and without proxy and note the result in research.md (depends on T154)
- [X] T157 [US8] Implement `apps/dataroom/lib/Service/WebhookService.php`: set, change, remove (cancels pending deliveries), secret unchanged when omitted, test event with limit per room, `has_webhook` figure, audit entry with host only (depends on T153, T156, T155)
- [X] T158 [US8] Implement `apps/dataroom/lib/Webhook/Outbox.php` and call it from `ActivityService::record()` in the same transaction (depends on T153, T155)
- [X] T159 [US8] Implement `apps/dataroom/lib/BackgroundJob/DeliverWebhooksJob.php` (time-sensitive, destination checked before each attempt); register it in `apps/dataroom/appinfo/info.xml`; delete finished rows after 30 days in `apps/dataroom/lib/BackgroundJob/CleanUpJob.php` (depends on T158, T156)
- [X] T160 [US8] Implement `apps/dataroom/lib/Controller/WebhookController.php` per contracts/internal-api.md ("Webhook") (depends on T157)
- [X] T161 [US8] Tab `apps/dataroom/src/views/Integrations.vue`: address with warning for `http`, secret, field mapping, test result as plain text, deliveries; Vitest `apps/dataroom/src/views/Integrations.spec.ts` (depends on T160)

**Checkpoint**: Events arrive signed at an approved CRM; unapproved internal addresses are never contacted.

---

## Phase 11: User Story 9 - Administer data rooms on the instance (Priority: P3)

**Goal**: Settings page with delegation, approved webhook destinations, statistics and setup checks.

**Independent Test**: quickstart.md scenario 9 as instance admin, delegated admin and ordinary account.

### Tests for User Story 9

- [X] T162 [P] [US9] Test `apps/dataroom/tests/Service/SettingsServiceTest.php`: validation of each key in data-model.md ("Settings"), template without `{email}`, unknown group, loopback destination cannot be approved, one audit entry per change
- [X] T163 [P] [US9] Test `apps/dataroom/tests/Settings/AdminTest.php`: `getAuthorizedAppConfig()` is empty; destinations are absent from the data for delegated admins
- [X] T164 [P] [US9] Behat feature `build/integration/dataroom_features/admin.feature`: settings, destinations and statistics as full admin, delegated admin and account; destinations through `provisioning_api` refused for delegated admins; disabling the app ends visitor access

### Implementation for User Story 9

- [X] T165 [US9] Add validated writing to `apps/dataroom/lib/Service/SettingsService.php`. Constraints and allowed editors in data-model.md: `Settings.creator_groups`, `Settings.default_watermark`, `Settings.max_groups`, `Settings.max_participants`, `Settings.mail_sender_name`, `Settings.webhook_destinations`
- [X] T166 [P] [US9] Implement `apps/dataroom/lib/Settings/AdminSection.php` and `apps/dataroom/lib/Settings/Admin.php` as `IDelegatedSettings` per R16 with `apps/dataroom/templates/settings-admin.php`; register both in `apps/dataroom/appinfo/info.xml`
- [X] T167 [US9] Implement `apps/dataroom/lib/Controller/AdminController.php` per contracts/internal-api.md ("Administration"); actions carry `#[NoRoomRole]` (depends on T165, T166)
- [X] T168 [P] [US9] Add aggregated figures of FR-065 to `apps/dataroom/lib/Service/StatisticsService.php` and `apps/dataroom/lib/Command/Stats.php` with test `apps/dataroom/tests/Command/StatsTest.php`; register the command in `apps/dataroom/appinfo/info.xml`
- [X] T169 [P] [US9] Implement `apps/dataroom/lib/SetupChecks/GhostscriptCheck.php`, `apps/dataroom/lib/SetupChecks/ConversionCheck.php` and `apps/dataroom/lib/SetupChecks/CronCheck.php` with test `apps/dataroom/tests/SetupChecks/SetupChecksTest.php`; register them in `Application.php`
- [X] T170 [US9] Page `apps/dataroom/src/views/AdminSettings.vue`, mounted by `apps/dataroom/src/settings-admin.ts`: groups, template, limits, sender name, statistics, and destinations for full admins with password confirmation (depends on T167)
- [X] T171 [US9] Playwright `tests/playwright/e2e/dataroom/admin.spec.ts`: change settings; the folder menu entry disappears for an excluded account (depends on T170)

**Checkpoint**: All stories work.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Release gates over all stories.

- [X] T172 Compare the route list in `build/integration/features/bootstrap/DataRoomContext.php` with all routes of the app and complete `build/integration/dataroom_features/separation.feature`, so that every visitor route is covered for all pairs of 10 groups (SC-002, SC-003). **Release gate**
- [X] T173 [P] Create the room of quickstart.md ("Scale check") with a script outside the repository, measure SC-005, SC-009 and SC-010 and the watermark time per page on PHP-FPM, and fix what misses its target in `apps/dataroom/lib/Tree/` or `apps/dataroom/lib/Document/`
- [X] T174 [P] Run all *race* and mapper tests on PostgreSQL and MySQL, and the migration on Oracle in CI; correct differences in `apps/dataroom/lib/Db/` and `apps/dataroom/lib/Migration/Version1000Date20261225000000.php`
- [X] T175 [P] Check keyboard use, focus order, contrast and dark mode of the visitor pages in `apps/dataroom/src/views/visitor/` and the viewer in `apps/dataroom/src/components/viewer/`; page images carry a text alternative with document and page number
- [X] T176 Review access control, sign-in, rendering and webhook code (`apps/dataroom/lib/Access/`, `apps/dataroom/lib/Middleware/`, `apps/dataroom/lib/Document/`, `apps/dataroom/lib/Webhook/`) against contracts/authorization.md and hand the findings to the contributor, who must verify access logic personally (`AGENTS.md`) and request a security review. Do not publish findings
- [X] T177 Run all commands of quickstart.md ("Automated checks") and fix the findings; commit the generated `apps/dataroom/openapi.json`, `openapi.json` and `apps/dataroom/composer/composer/` files
- [X] T178 Run quickstart.md scenarios 1 to 9 on a live instance and correct `specs/001-data-rooms/quickstart.md` where steps differ; the contributor repeats them
- [X] T179 Add `dataroom` to `shippedApps` only, not to `defaultEnabled` or `alwaysEnabled`, in `core/shipped.json` (depends on T172, T176, T177, T178)

---

## Dependencies & Execution Order

### Phases

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─┬─▶ US4 ─▶ US6
                │                 │         ├─▶ US5
                │                 │         └─▶ US8
                │                 └─▶ US7
                └─▶ US9
                                    all ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | grants belong to a room and its tree |
| US3 | US2 | participants belong to a group; the home shows the group's view |
| US4 | US3 | pages are made for a signed-in visitor; reuses T074 |
| US5 | US3 | leads are visitors |
| US6 | US3; T131 needs US4 | reading time belongs to page views |
| US7 | US2; T143 needs T104 from US4; visitor download needs US3 | |
| US8 | US3; view and download events need US4; T159 extends T111 | |
| US9 | Foundational; its effects show in the other stories | |

The stories are not fully independent, because a visitor needs a room, a group and a sign-in. Each still ends in a state that can be tested alone.

### Within a story

Tests first, then entities, services, controllers, user interface, Playwright. Dependencies beyond this order are named in the task.

Files changed by several tasks, which must not be edited in parallel: `Application.php`, `appinfo/info.xml`, `ResponseDefinitions.php`, `RoomController.php`, `Notifier.php`, `ActivityService.php`, `DataRoomContext.php`. [P] tasks that only add a registration line there should be merged one after another.

## Parallel Examples

Tests at the start of each story can all be written in parallel. Beyond that:

| Phase | Together |
|---|---|
| Setup | T002, T003, T004 after T001 |
| Foundational | T010, T011, T012, T013 after T009; then T014, T015, T016, T017 |
| US1 | T028, T029, T030, T033; later T040 with T041 |
| US2 | T050, T051, T052; after T053: T054, T055; T061 with T062 |
| US3 | T073, T074, T075, T076, T077; T089 with T090 |
| US4 | T097, T098, T099, T100, T104; T113 beside the back end |
| US5 | T116, T117 |
| US6 | T128, T129, T135 |
| US7 | T141, T142, T143, T146 |
| US8 | T153, T154, T155 |
| US9 | T166, T168, T169 |
| Stories | after US3: US4 and US5; after US4: US6, US7, US8; US9 at any time |

## Implementation Strategy

### MVP

US1 alone gives Draft rooms without visitors, which is a good first demo but of no use to a deal. The smallest usable version is **US1 to US4**, all P1. Stop after each checkpoint and validate the story with quickstart.md.

### Pull requests

`AGENTS.md` asks for small pull requests and for a ticket before complex work. The contributor should open that ticket first.

| PR in plan.md | Tasks |
|---|---|
| 1 | Phases 1 to 3; better split into Setup with Foundational, US1 back end and US1 user interface |
| 2 | Phase 4 |
| 3 | Phase 5; better split into gate, sign-in and sessions, then NDA, participants and invitations |
| 4 | Phase 6; better split into rendering and viewer, then downloads |
| 5 to 8 | Phases 7 to 10, one each |
| 9 | Phases 11 and 12 |

## Decisions made while generating the tasks

Nobody was available to answer questions. These points were not settled, or not consistent, in the design documents:

| Point | Decision | Tasks |
|---|---|---|
| The preview belongs to US2 but shows pages, which exist from US4 | Tree, search and index preview in US2, pages in US4 | T060, T108 |
| US2's independent test needs visitors | US2 is tested through the preview; the visitor test runs in US3 and US4 | T049, T072, T096 |
| A PDF NDA (US3) needs page rendering (US4) | `PdfRasterizer` is built in US3. NDA pages are rendered when publishing; if that fails, publishing is refused with `422 render_failed` | T074, T078 |
| The contract does not say whether NDA pages carry a watermark | They do, because FR-039 covers every page delivered to a visitor | T109 |
| Closing a room in Draft is not defined | `409 invalid_state`; the folder owner can delete a Draft room | T079 |
| R4 repeats the eligibility check on opening, but a scheduled opening has no acting account | Checked when the opening date is saved; the visitor gate keeps checking the instance-wide rules | T034 |
| The spec wants the folder owner told when the room owner loses access; the plan has no design for it | Checked in `RoomStateJob`; remembered in `IUserConfig`, so the tables stay as designed | T134 |
| Watermark identity of accounts without an email address | The uid is used | T102 |

## Notes

- Results of the live checks (T027, T073, T074, T097, T156) go into research.md, "Open verification points". Verification point 6 (audit entries of bulk invitations) is checked with T083.
- If a live check contradicts the design, stop and report it before building on it.
