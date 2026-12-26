# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The specification does not ask for them, but `AGENTS.md` requires tests for every logic change and the plan names the tests that prove each risk. Write them first and see them fail.

**Organization**: Tasks are grouped by user story. A component used by several stories is built in the first story that needs it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md (US1 to US10)
- `R1`…`R21` are decisions in research.md, `FR-…`/`SC-…` requirements in spec.md

## Conventions for every task

- **Paths**: `lib/`, `src/`, `tests/`, `appinfo/` and `templates/` without a prefix mean `apps/datarooms/…`. All other paths start at the repository root. PHP namespace: `OCA\DataRooms`, tests `OCA\DataRooms\Tests`.
- **Entities**: *per data-model.md* followed by `Entity.field` refers to the definition of that field in data-model.md, which is the only source for type, length, nullability, uniqueness and values:

| Entity | Section in data-model.md | Entity | Section in data-model.md |
|--------|--------------------------|--------|--------------------------|
| `Room` | `datarooms_rooms` | `Session` | `datarooms_sessions` |
| `NdaVersion` | `datarooms_nda_versions` | `Item` | `datarooms_items` |
| `NdaAcceptance` | `datarooms_nda_accepts` | `RoomEvent` | `datarooms_events` |
| `TeamMember` | `datarooms_team` | `Webhook` | `datarooms_webhooks` |
| `BidderGroup` | `datarooms_groups` | `Delivery` | `datarooms_deliveries` |
| `Grant` | `datarooms_grants` | `Lock` | `datarooms_locks` |
| `Participant` | `datarooms_participants` | `Metric` | `datarooms_metrics` |
| `SignIn` | `datarooms_signins` | | |

- **Entity classes** use the attributes in `OCP\AppFramework\ORM\Attribute` and extend `OCP\AppFramework\ORM\Repository` for access, as `apps/oauth2/lib/Db/Client.php` and `ClientMapper.php` do (R20). Conditional updates use the query builder.
- **Generated files** (`apps/datarooms/composer/`, `openapi.json`, `apps/datarooms/openapi.json`, `dist/`) are only regenerated in the last task of each phase, so that [P] tasks do not collide. The same holds for `appinfo/info.xml` and `lib/AppInfo/Application.php`: only tasks naming them edit them.
- Every new file gets an SPDX header (AGPL-3.0-or-later). Permission checks run before the operation they guard. All user-visible text goes through l10n.
- Commits follow Conventional Commits with scope `datarooms` and the `Assisted-by` trailer; agents never add `Signed-off-by`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A bundled, disabled app that the repository's tools know about

**Precondition for the contributor, not an agent task**: open the discussion ticket listed in plan.md before the first pull request. Until it is settled, the tasks assume: `poppler-utils` is acceptable, `OC\Net` classifiers are used directly, PDF downloads are image-only.

- [ ] T001 Create `appinfo/info.xml` (id `datarooms`, namespace `DataRooms`, version, category, PHP/Nextcloud 36 dependency, navigation entry to the deal-team page), `lib/AppInfo/Application.php` (`IBootstrap`, constant `APP_ID`) and `apps/datarooms/img/app.svg` plus `app-dark.svg`
- [ ] T002 Create the app autoloader files `apps/datarooms/composer/composer.json`, `composer.lock` and `autoload.php` following `apps/sharing/composer/`, then generate the rest with `build/autoloaderchecker.sh`
- [ ] T003 [P] Register the app in `.gitignore` (`!/apps/datarooms`) and in `core/shipped.json` under `shippedApps` only, **not** `defaultEnabled` (FR-055, R1)
- [ ] T004 [P] Add `apps/datarooms` to `psalm.xml`, `psalm-strict.xml` and `build/rector-strict.php`, following the entries of `apps/sharing`
- [ ] T005 [P] Add `apps/datarooms` to `REUSE.toml` (images, `openapi.json`, l10n), `.tx/config` and `.github/CODEOWNERS` (use the owners of `/apps/sharing` until the ticket names maintainers)
- [ ] T006 [P] Register a `datarooms` suite with path `datarooms_features` and context `DataRoomsContext` in `build/integration/behat.php` and `.github/workflows/integration-sqlite.yml`, and create `build/integration/features/bootstrap/DataRoomsContext.php` with steps for enabling the app and sending OCS and anonymous requests with a separate cookie jar per visitor
- [ ] T007 Run `php occ app:enable datarooms`, `build/autoloaderchecker.sh`, `composer run psalm` and `composer run psalm:strict`; fix findings in `apps/datarooms/`

**Checkpoint**: The app can be enabled and is disabled on a fresh instance

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, role check, audit and event recording that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T008 Create migration `lib/Migration/Version1000Date20261228100000.php` with the tables `datarooms_rooms`, `datarooms_team`, `datarooms_nda_versions` and `datarooms_events`, their unique keys and lookup indexes, following the conventions in data-model.md (no foreign keys, nullable booleans, Oracle-safe strings)
- [ ] T009 [P] Create backed enums in `lib/Model/`: `RoomState.php` for data-model.md `Room.state`, `AccessLevel.php` for data-model.md `Room.max_level` and `Grant.level`, `TeamRole.php` for data-model.md `TeamMember.role`, `EventType.php` for data-model.md `RoomEvent.type`
- [ ] T010 Create `lib/Db/Room.php` and `lib/Db/RoomRepository.php`, constrained per data-model.md `Room.id`, `Room.public_id`, `Room.token`, `Room.name`, `Room.root_file_id`, `Room.root_storage_id`, `Room.creator_uid`, `Room.owner_uid`, `Room.principal_uid`, `Room.max_level`, `Room.state`, `Room.opens_at`, `Room.closes_at`, `Room.closes_at_tz`, `Room.closed_at`, `Room.ended_by_owner_at`, `Room.access_epoch`, `Room.index_version`, `Room.watermark_template`, `Room.current_nda_id`, `Room.created_at`; atomic increments for epoch and index version
- [ ] T011 [P] Create `lib/Db/TeamMember.php` and `lib/Db/TeamMemberRepository.php`, constrained per data-model.md `TeamMember.id`, `TeamMember.room_id`, `TeamMember.uid`, `TeamMember.role`, `TeamMember.added_by`, `TeamMember.created_at`
- [ ] T012 Create `lib/Db/RoomEvent.php` and `lib/Db/RoomEventRepository.php`, constrained per data-model.md `RoomEvent.id`, `RoomEvent.public_id`, `RoomEvent.room_id`, `RoomEvent.type`, `RoomEvent.occurred_at`, `RoomEvent.participant_id`, `RoomEvent.group_id`, `RoomEvent.email`, `RoomEvent.group_name`, `RoomEvent.file_id`, `RoomEvent.document_name`, `RoomEvent.document_number`, `RoomEvent.view_id`, `RoomEvent.page`, `RoomEvent.duration`, `RoomEvent.first_page_ms`
- [ ] T013 [P] Create `lib/ConfigLexicon.php` with all keys, types and defaults from contracts/admin-api.md, plus `tests/ConfigLexiconTest.php` for the defaults
- [ ] T014 [P] Write `tests/Middleware/RoomRoleMiddlewareTest.php`: no role → 404, role too low → 403, instance admin without a role → 404, method without `#[RoomRole]` refused, room taken from the path only
- [ ] T015 Implement `lib/Attribute/RoomRole.php`, `lib/Service/Access/RoomRoleService.php` and `lib/Middleware/RoomRoleMiddleware.php`: resolve room and role from `datarooms_team` before each deal-team method, and refuse methods without the attribute except those marked as room-independent (`GET/POST /rooms`, folder-owner and admin routes) (FR-015)
- [ ] T016 [P] Implement `lib/Service/AuditLogger.php`, dispatching `CriticalActionPerformedEvent` with the operation names in contracts/admin-api.md, and `tests/Service/AuditLoggerTest.php` proving that codes, secrets and webhook credentials are never part of the message (FR-049)
- [ ] T017 Implement `lib/Service/Activity/EventRecorder.php` (one insert per event with copies of email, group and document; a repeated `page.viewed` for the same view and page is ignored; any other failed insert throws) and `tests/Service/Activity/EventRecorderTest.php` (R17)
- [ ] T018 [P] Create `lib/ResponseDefinitions.php` with the Psalm types for room, team member and refusal used in contracts/deal-team-api.md
- [ ] T019 Register middleware and config lexicon in `lib/AppInfo/Application.php`; regenerate the autoloader and run `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and the same with `pgsql`

**Checkpoint**: Foundation ready

---

## Phase 3: User Story 1 - Open a room from an existing deal folder (Priority: P1) 🎯 MVP

**Goal**: A person who may share a folder turns it into a Draft room, uploads an NDA, builds the deal team and opens the room; the folder owner knows and can end it.

**Independent Test**: Create a room from an own folder, a received folder with share permission and a team folder (stubbed in automated tests); files stay in place, refused cases create no row, and no address gives outsiders anything while the room is a Draft. Quickstart scenario 1.

### Tests for User Story 1

- [ ] T020 [P] [US1] Write `tests/Service/Room/RoomPolicyTest.php` covering each check in R3: creator groups, links disabled, excluded group, home folder, federated share, end-to-end encryption, per-user encryption keys, no share permission, `canSeeContent()`, download restriction caps `max_level`, enforced link lifetime, `RestrictInteractionEvent` for creator and folder owner
- [ ] T021 [P] [US1] Write `tests/Service/Room/RoomServiceTest.php`: creation, equal/inner/outer folder refused, second overlap check after commit withdraws the higher ID, opening without NDA refused, `effectiveState()` at one second before and exactly at `closes_at` and `opens_at`, ended room cannot be opened
- [ ] T022 [P] [US1] Write `tests/Service/Room/OwnershipServiceTest.php`: owner row protected, only the owner transfers and only to a room admin, successor order when the owner's account is disabled or deleted
- [ ] T023 [P] [US1] Write `tests/Service/Room/RoomFileAccessTest.php`: folder read through the principal without changing `IUserSession`, creator lost, no principal left, foreign mounts
- [ ] T024 [P] [US1] Write `build/integration/datarooms_features/rooms.feature`: creation and each refusal reason of `POST /rooms`, role table for room and team routes, folder-owner routes disclose only the listed fields, `closes_at` and NDA rules

### Implementation for User Story 1

- [ ] T025 [P] [US1] Create `lib/Db/NdaVersion.php` and `lib/Db/NdaVersionRepository.php`, constrained per data-model.md `NdaVersion.id`, `NdaVersion.public_id`, `NdaVersion.room_id`, `NdaVersion.version`, `NdaVersion.mime`, `NdaVersion.sha256`, `NdaVersion.size`, `NdaVersion.created_by`, `NdaVersion.created_at`
- [ ] T026 [P] [US1] Implement `lib/Service/Room/FolderOwnerResolver.php`: home storage → owner; team folder → managing accounts, behind a check that `groupfolders` is enabled; other ownerless mounts → room creator. Confirm the team-folder API against its Nextcloud 36 version. Test with a stub in `tests/Service/Room/FolderOwnerResolverTest.php`
- [ ] T027 [US1] Implement `lib/Service/Room/RoomPolicy.php` with the ordered checks of R3 and machine-readable reasons from contracts/deal-team-api.md; read `core/shareapi_allow_links` directly for the instance-wide switch (FR-001, FR-002)
- [ ] T028 [US1] Implement `lib/Service/Room/RoomFileAccess.php`: access principal, choice of the next principal, foreign-mount rule (R4, FR-006); uses T026
- [ ] T029 [US1] Implement `lib/Service/Room/RoomService.php`: create, list, read, update, `effectiveState(now)`, open, close, and the final ending by the folder owner (data-model.md `Room.ended_by_owner_at`), with the validation rules in data-model.md for names, times and nesting; closing raises data-model.md `Room.access_epoch` and records `room.closed`; audit entries (FR-004, FR-005)
- [ ] T030 [P] [US1] Implement `lib/Service/Document/PopplerRenderer.php` (`pdfinfo`, `pdftoppm` through `IBinaryFinder` and `Symfony\Component\Process\Process` with argument array, time limit, page and size limits of R21) and `tests/Service/Document/PopplerRendererTest.php` with valid, encrypted, corrupt, empty and huge-page fixtures in `tests/data/` (R9)
- [ ] T031 [US1] Implement `lib/Service/Visitor/NdaService.php` for upload and versions: PDF or plain text up to 10 MB checked by content, unchanged bytes in app data `nda/<room>/<version>` with SHA-256, unrenderable PDF refused through T030, `current_nda_id` switched in the same transaction, audit; with `tests/Service/Visitor/NdaServiceTest.php`
- [ ] T032 [US1] Implement `lib/Service/Room/OwnershipService.php`: deal-team add, change, remove, transfer, succession, with `RestrictInteractionEvent` using `UserReceiver` (FR-007)
- [ ] T033 [US1] Implement `lib/Notification/Notifier.php` for: room created on your folder, room ended by folder owner, ownership passed to you, folder unavailable (FR-003)
- [ ] T034 [US1] Implement `lib/Listener/AccountListener.php` for deleted and disabled accounts and `lib/Listener/RootFolderListener.php` for a deleted root folder (close room, notify admins), with tests in `tests/Listener/` (data-model.md, Life-cycle effects)
- [ ] T035 [US1] Implement `lib/Controller/RoomController.php` (rooms, open, close, NDA upload; no delete yet), `lib/Controller/TeamController.php` and `lib/Controller/OwnedRoomController.php` as OCS routes per contracts/deal-team-api.md, each with `#[RoomRole]` or an explicit folder-owner check; ending needs password confirmation
- [ ] T036 [US1] Implement `lib/Controller/PageController.php`, `templates/main.php` and `lib/Listener/LoadFilesScriptsListener.php`; register these, the notifier and the listeners of this story in `lib/AppInfo/Application.php`
- [ ] T037 [US1] Create the deal-team interface shell `src/main.ts`, `src/dealteam/App.vue`, `src/dealteam/router.ts`, `src/dealteam/stores/rooms.ts`, `src/dealteam/api.ts` and `src/dealteam/views/RoomList.vue`, and add the `datarooms` entries `main` and `init-files` to `vite.config.ts`
- [ ] T038 [US1] Implement `src/shared/CreateRoomDialog.vue` (name, deadline with time zone, NDA, team; shows refusal reasons) and the Files action **Turn into data room** in `src/init-files.ts` for single folders with share permission, with `src/init-files.spec.ts` and `src/shared/CreateRoomDialog.spec.ts` (R19)
- [ ] T039 [US1] Implement `src/dealteam/views/RoomSettings.vue` (name, times with zone, NDA, watermark text with its mandatory placeholders, open, close), `src/dealteam/views/DealTeam.vue` and `src/dealteam/views/OwnedRooms.vue` with vitest specs for role-dependent controls and validation
- [ ] T040 [US1] Write `tests/playwright/e2e/datarooms/create-room.spec.ts` with page objects in `tests/playwright/support/sections/DataRoomPage.ts` and `tests/playwright/support/fixtures/data-room-page.ts`: create from Files, upload NDA, add a colleague, open
- [ ] T041 [US1] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and walk through its scenario 1 on a live instance, including one real team folder

**Checkpoint**: Rooms can be created, managed and opened by the deal team; no visitor route exists yet

---

## Phase 4: User Story 2 - Invite bidder groups and grant folders (Priority: P1)

**Goal**: Bidder groups with separate grants, invited leads, and a preview that shows exactly what a group will get.

**Independent Test**: Give two groups different grants and compare tree, list, search and direct IDs through the preview API with the grants; resolver and bulk form agree. Quickstart scenario 2, steps 1 and 4. Visitor routes are compared from US3 on.

### Tests for User Story 2

- [ ] T042 [P] [US2] Write `tests/Service/Access/GrantResolverTest.php`: nearest grant wins, subfolder override, moved in, moved within, moved out, nested inner room, withheld item, foreign mount, `max_level` cap, identical exception for missing and ungranted; live and bulk form give the same result on generated trees
- [ ] T043 [P] [US2] Write `tests/Service/Index/IndexSynchronizerTest.php`: first sync in natural order, only changed branches read, later items at the end, folder move keeps `public_id`, change without event, principal switch marks new items withheld
- [ ] T044 [P] [US2] Write `tests/Service/Index/IndexNumberingTest.php`: same number for all groups, folder exclusive to one group numbered last and per group, ungranted container around one group's folder, nested exclusive folders, no gap or number that depends on another exclusive group (R13)
- [ ] T045 [P] [US2] Write `tests/Service/Visitor/ParticipantServiceTest.php`: address normalisation and IDN, reactivation, overlap flag, last place taken once under two conditional updates, resend, deal team may remove the last lead, failed mail stored as status
- [ ] T046 [P] [US2] Write `build/integration/datarooms_features/groups.feature`: groups, grants and `dryRun`, all-or-nothing grant changes, participants, nested IDs of another room → 404, role table, preview records no event

### Implementation for User Story 2

- [ ] T047 [US2] Create migration `lib/Migration/Version1000Date20261228110000.php` with `datarooms_items`, `datarooms_groups`, `datarooms_grants` and `datarooms_participants`, their unique keys and indexes from data-model.md
- [ ] T048 [P] [US2] Create `lib/Db/Item.php` and `lib/Db/ItemRepository.php`, constrained per data-model.md `Item.id`, `Item.public_id`, `Item.room_id`, `Item.file_id`, `Item.parent_file_id`, `Item.is_folder`, `Item.name`, `Item.mime`, `Item.size`, `Item.uploaded_at`, `Item.position`, `Item.etag`, `Item.withheld`
- [ ] T049 [P] [US2] Create `lib/Db/BidderGroup.php` and `lib/Db/BidderGroupRepository.php`, constrained per data-model.md `BidderGroup.id`, `BidderGroup.public_id`, `BidderGroup.room_id`, `BidderGroup.name`, `BidderGroup.participant_limit`, `BidderGroup.participant_count`, `BidderGroup.lead_count`, `BidderGroup.invite_window_start`, `BidderGroup.invite_count`, `BidderGroup.created_at`; counters change only through conditional updates (R14)
- [ ] T050 [P] [US2] Create `lib/Db/Grant.php` and `lib/Db/GrantRepository.php`, constrained per data-model.md `Grant.id`, `Grant.room_id`, `Grant.group_id`, `Grant.file_id`, `Grant.level`, `Grant.created_by`, `Grant.created_at`
- [ ] T051 [P] [US2] Create `lib/Db/Participant.php`, `lib/Db/ParticipantRepository.php` and enums `lib/Model/ParticipantRole.php`, `ParticipantStatus.php`, `MailStatus.php`, constrained per data-model.md `Participant.id`, `Participant.public_id`, `Participant.room_id`, `Participant.group_id`, `Participant.email`, `Participant.email_norm`, `Participant.role`, `Participant.status`, `Participant.invited_by_uid`, `Participant.invited_by_participant_id`, `Participant.invited_by_label`, `Participant.mail_status`, `Participant.overlap`, `Participant.invited_at`, `Participant.removed_at`
- [ ] T052 [US2] Implement `lib/Service/Index/IndexSynchronizer.php` (etag comparison, separate comparison of foreign mounts, withheld items after a principal switch) and call it from `lib/Listener/NodeListener.php` on file events (R13, R4)
- [ ] T053 [US2] Implement `lib/Service/Access/GrantResolver.php` with live and bulk form and `lib/Service/Access/ItemNotFoundException.php`; exclude inner rooms after a move and notify both rooms' admins through `NodeListener` and `Notifier` (R5, FR-013, FR-017)
- [ ] T054 [US2] Implement `lib/Service/Index/IndexNumbering.php`: audience, exclusive folders, cache per room and index version (FR-043, FR-044)
- [ ] T055 [US2] Implement `lib/Service/Index/IndexService.php`: items, tree, search and folder totals for either the full room or one group, returning the `Item` schema of contracts/visitor-api.md; synchronises first, computes sums only over granted items, and hides ungranted parents (FR-012, FR-014, FR-018)
- [ ] T056 [US2] Implement `lib/Service/Access/GrantService.php`: groups (create, rename, delete within `max_groups_per_room`) and transactional grant changes with `dryRun` and `numbersChanged`, level capped by data-model.md `Room.max_level`, `RoomPolicy` checked when raising to Download, index version raised, audit; test in `tests/Service/Access/GrantServiceTest.php` (FR-016, FR-017)
- [ ] T057 [P] [US2] Implement `lib/Service/Visitor/MailService.php` with the invitation mail of contracts/visitor-api.md, and `tests/Service/Visitor/MailServiceTest.php` proving that inviter and group names are absent (FR-031)
- [ ] T058 [US2] Implement `lib/Service/Visitor/ParticipantService.php`: invite, change role, remove, resend for an actor object (account or participant), limits by conditional updates in the same transaction, `RestrictInteractionEvent` with `EmailReceiver`, overlap notification to room admins, mail after commit, audit (FR-029, FR-032, FR-033)
- [ ] T059 [US2] Implement `lib/Controller/GroupController.php`, `ParticipantController.php`, `GrantController.php`, `ItemController.php` (items, tree, search, release; order and index follow in US7) and `PreviewController.php` (room, tree, items, search) per contracts/deal-team-api.md; register `NodeListener` in `lib/AppInfo/Application.php` and extend `lib/ResponseDefinitions.php`
- [ ] T060 [P] [US2] Implement `src/shared/ItemTree.vue`, `src/shared/ItemList.vue` and `src/shared/types.ts` for deal team, preview and visitor, with the group name shown next to exclusive numbers only when supplied; vitest specs
- [ ] T061 [US2] Implement `src/dealteam/views/Groups.vue`, `Participants.vue` and `Grants.vue` with stores: warnings that new files become visible at once, that other file types leave unmarked with Download (FR-039), and that numbers will change; alerts for overlap and failed mail; vitest specs for the warnings
- [ ] T062 [US2] Implement `src/dealteam/views/Documents.vue` (all items, release of withheld items) and `src/dealteam/views/PreviewAsGroup.vue` with a permanent preview banner (FR-019)
- [ ] T063 [US2] Write `tests/playwright/e2e/datarooms/groups-and-grants.spec.ts`: two groups, different grants, preview shows only the granted part
- [ ] T064 [US2] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 2, steps 1 and 4

**Checkpoint**: Separation per bidder is proven at service and preview level

---

## Phase 5: User Story 3 - Sign in with an email code and accept the NDA (Priority: P1)

**Goal**: An invited person proves the address, accepts the NDA and reaches the room home; nobody else learns anything.

**Independent Test**: Sign in with an invited and an uninvited address, wrong and expired codes, and an unaccepted NDA; every visitor route refuses before the right stage. Quickstart scenarios 2 (rest) and 3.

### Tests for User Story 3

- [ ] T065 [P] [US3] Write `tests/Controller/Visitor/VisitorRouteCoverageTest.php`: by reflection, every controller in `lib/Controller/Visitor/` extends `AVisitorController`, every public route method declares `#[VisitorAccess]`, and only the sign-in and page methods use stage Link
- [ ] T066 [P] [US3] Write `tests/Middleware/VisitorAccessMiddlewareTest.php`: order of checks and each refusal in contracts/visitor-api.md, `room_closed` before `sign_in_required`, deadline by clock, stale epoch, removed participant, superseded NDA, public links disabled while the visitor also has a Nextcloud session, identical answer for Draft and unknown token
- [ ] T067 [P] [US3] Write `tests/Service/Visitor/SignInServiceTest.php`: same writes for invited and uninvited, 10-minute expiry, single use, new code replaces old, 5th failure pauses 15 minutes, new code does not reset, 5 codes per hour, attempt counted before comparison, no readable code or address stored
- [ ] T068 [P] [US3] Write `tests/Service/Visitor/SessionServiceTest.php`: session ID regenerated, only the hash stored, 12-hour limit not extended, one room and one group, revocation, choice of group only from the pending proof
- [ ] T069 [P] [US3] Write `tests/Controller/Visitor/VisitorIsolationTest.php` with 10 groups and a data provider over all visitor routes, comparing status, headers and body for foreign and random IDs (SC-003); US4, US5 and US7 add their routes
- [ ] T070 [P] [US3] Write `build/integration/datarooms_features/signin.feature` using `FakeSMTPHelper`, and extend `DataRoomsContext.php` to switch rate limits and brute-force protection on for tagged scenarios: full sign-in, pause, parallel guesses, every route before NDA acceptance, and the room token tried at `/s/`, `public.php/dav/files/` and public previews (FR-011)

### Implementation for User Story 3

- [ ] T071 [US3] Create migration `lib/Migration/Version1000Date20261228120000.php` with `datarooms_nda_accepts`, `datarooms_signins`, `datarooms_sessions` and `datarooms_locks`, their unique keys and indexes from data-model.md
- [ ] T072 [P] [US3] Create `lib/Db/NdaAcceptance.php` and `lib/Db/NdaAcceptanceRepository.php`, constrained per data-model.md `NdaAcceptance.id`, `NdaAcceptance.room_id`, `NdaAcceptance.participant_id`, `NdaAcceptance.nda_version_id`, `NdaAcceptance.email`, `NdaAcceptance.group_name`, `NdaAcceptance.accepted_at`
- [ ] T073 [P] [US3] Create `lib/Db/SignIn.php` and `lib/Db/SignInRepository.php` with the conditional updates of R7, constrained per data-model.md `SignIn.id`, `SignIn.room_id`, `SignIn.address_hash`, `SignIn.code_hash`, `SignIn.code_expires_at`, `SignIn.failed_count`, `SignIn.paused_until`, `SignIn.sent_count`, `SignIn.sent_window_start`, `SignIn.updated_at`
- [ ] T074 [P] [US3] Create `lib/Db/Session.php` and `lib/Db/SessionRepository.php`, constrained per data-model.md `Session.id`, `Session.token_hash`, `Session.room_id`, `Session.group_id`, `Session.participant_id`, `Session.access_epoch`, `Session.created_at`, `Session.expires_at`
- [ ] T075 [P] [US3] Create `lib/Db/Lock.php`, `lib/Db/LockRepository.php` and `lib/Service/LockService.php` (claim, expiry takeover, release by owner only, counted slots), constrained per data-model.md `Lock.lock_key`, `Lock.owner`, `Lock.expires_at`; test in `tests/Service/LockServiceTest.php` (R14)
- [ ] T076 [P] [US3] Implement `lib/Http/DeferredResponse.php`: complete body with length, session closed, `fastcgi_finish_request()` when available, then the closure; without FPM the caller can demand a fixed answer time; test in `tests/Http/DeferredResponseTest.php` (R8)
- [ ] T077 [US3] Implement `lib/Service/Visitor/SessionService.php` per R6 (FR-027)
- [ ] T078 [US3] Implement `lib/Service/Visitor/SignInService.php` per R7 and add the code mail to `lib/Service/Visitor/MailService.php` with the configured sender name and no room name (FR-021, FR-022, FR-023, FR-024)
- [ ] T079 [US3] Implement `lib/Attribute/VisitorAccess.php`, `lib/Model/VisitorContext.php` and `lib/Middleware/VisitorAccessMiddleware.php`: refuse undeclared methods, run the checks in the order of R5, turn exceptions into the fixed answers, set no-store and noindex headers on every answer (FR-010, FR-020, FR-028)
- [ ] T080 [US3] Make `ParticipantService`, `GrantService` (group deletion) and `RoomService::close()` delete sessions and unused codes in the same transaction, in `lib/Service/Visitor/ParticipantService.php`, `lib/Service/Access/GrantService.php` and `lib/Service/Room/RoomService.php`, with cases in their tests (data-model.md, Life-cycle effects)
- [ ] T081 [P] [US3] Implement `lib/Model/WatermarkIdentity.php` and `lib/Service/Document/Watermarker.php`: diagonal text from the room template with data-model.md `Room.watermark_template` placeholders, time with zone, font per script from `core/fonts`, `U+XXXX` for missing glyphs, in memory only; test in `tests/Service/Document/WatermarkerTest.php` (R11, FR-036, FR-038)
- [ ] T082 [US3] Implement `lib/Service/Document/PageCache.php` (unmarked pages in app data, single-flight through `LockService`, offered widths only; NDA pages use the key `nda-<version id>` in place of the file ID) and `lib/Service/Document/PageDelivery.php` with `lib/Http/MarkedPageResponse.php` as the only way page bytes leave the app, always requiring a `WatermarkIdentity`; test in `tests/Service/Document/PageDeliveryTest.php` that a failed watermark sends no image (FR-037, FR-040)
- [ ] T083 [US3] Extend `lib/Service/Visitor/NdaService.php` with reading as text or marked pages and acceptance (event `nda.accepted`, 409 for a superseded version), with cases in `tests/Service/Visitor/NdaServiceTest.php` (FR-026)
- [ ] T084 [US3] Implement `lib/Controller/Visitor/AVisitorController.php`, `PageController.php`, `SignInController.php` (`DeferredResponse`, `#[BruteForceProtection]`, `#[AnonRateLimit]`, no reset on success), `NdaController.php` and `RoomController.php` (room, items, tree, search through `IndexService`) in `lib/Controller/Visitor/`, and `templates/visitor.php` with the neutral title, per contracts/visitor-api.md (FR-025)
- [ ] T085 [US3] Implement `lib/BackgroundJob/CleanUpJob.php` for expired sessions, sign-in rows, locks and grants whose folder no longer exists, with `tests/BackgroundJob/CleanUpJobTest.php`; register the job in `appinfo/info.xml` and the visitor middleware in `lib/AppInfo/Application.php`
- [ ] T086 [US3] Create `src/visitor.ts`, `src/visitor/App.vue`, `router.ts`, `api.ts` (handles every refusal code centrally), `views/SignIn.vue` (address, code, choice of group), `views/Nda.vue` with the recording notice, `views/RoomHome.vue` using the shared tree and list, sign-out and *Room closed* view, plus the `visitor` entry in `vite.config.ts`; vitest specs for refusals and the sign-in steps
- [ ] T087 [US3] Write `tests/playwright/e2e/datarooms/visitor-sign-in.spec.ts` and `tests/playwright/support/utils/visitor-mail.ts`, a helper that captures outgoing mail of the test server without a new npm package
- [ ] T088 [US3] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms`, its scenarios 2 and 3, and the comparison of 100 response times under PHP-FPM and once under mod_php

**Checkpoint**: Visitors reach a room home with granted folders only; nothing is accessible before sign-in and NDA

---

## Phase 6: User Story 4 - Read and download watermarked documents (Priority: P1)

**Goal**: Fast page-image viewer with a personal watermark, and watermarked PDF downloads.

**Independent Test**: Two visitors from different groups open the same 300-page document at the same time; compare watermarks, opening time and downloads. Quickstart scenario 4.

### Tests for User Story 4

- [ ] T089 [P] [US4] Write `tests/Service/Document/DocumentPreparerTest.php`: PDF, image, Office with provider, with LibreOffice and with neither; encrypted, corrupt, empty and oversized files; revision changes with file ID, etag, size and renderer version
- [ ] T090 [P] [US4] Write `tests/Controller/Visitor/DocumentControllerTest.php`: grant checked for every page of an open view, View grant never yields a file, invalid width and page, stale `rev` → 409, event inserted before bytes and a failed insert delivers nothing, foreign view ID → `not_found`
- [ ] T091 [P] [US4] Write `tests/Service/Document/ImagePdfWriterTest.php` (output valid for `pdfinfo`, page count and sizes, constant memory with 300 pages) and `tests/Service/Document/DownloadServiceTest.php` (not prepared → 409, watermark failure sends no byte, original only for other types)
- [ ] T092 [P] [US4] Write `build/integration/datarooms_features/documents.feature`: parallel page requests of two visitors, download by grant level, broken documents, deal-team download capped by `max_level`, preview without download; add the document routes to `tests/Controller/Visitor/VisitorIsolationTest.php`

### Implementation for User Story 4

- [ ] T093 [P] [US4] Implement `lib/Service/Document/OfficeConverter.php`: `IConversionManager` first, then LibreOffice through `Process` with a throwaway hardened profile and time limit; result stored under `converted/`; test in `tests/Service/Document/OfficeConverterTest.php` (R10)
- [ ] T094 [P] [US4] Implement `lib/Service/Document/ImageRenderer.php`: GD, and Imagick only for types GD cannot read, with a pixel limit checked before decoding; test in `tests/Service/Document/ImageRendererTest.php` (R9)
- [ ] T095 [US4] Implement `lib/Service/Document/DocumentPreparer.php`: type decision, revision, page data, conversion state (ready, running, cannot prepare), one preparation per visitor and `max_parallel_renders` through `LockService` (FR-035, FR-042)
- [ ] T096 [US4] Implement `lib/BackgroundJob/PrepareDocumentsJob.php`: convert new or changed files in granted folders and render the first 5 pages, bounded per run; test in `tests/BackgroundJob/PrepareDocumentsJobTest.php`; register in `appinfo/info.xml` (SC-002)
- [ ] T097 [P] [US4] Implement the streaming `lib/Service/Document/ImagePdfWriter.php` with JPEG pages and no author data (R12)
- [ ] T098 [US4] Implement `lib/Service/Document/DownloadService.php` and `lib/Http/MarkedPdfResponse.php`: preparation in slices of at most 10 s, marking while streaming, original for other types as attachment with `nosniff` (FR-039, FR-040)
- [ ] T099 [US4] Implement `lib/Controller/Visitor/DocumentController.php` (views, pages, download prepare, download) per contracts/visitor-api.md, checking `GrantResolver` live on each request and recording `document.viewed`, `page.viewed`, `document.downloaded` and data-model.md `RoomEvent.first_page_ms` through `EventRecorder` before delivery (SC-005)
- [ ] T100 [US4] Add document views, pages and original download to `lib/Controller/ItemController.php` and views and pages to `lib/Controller/PreviewController.php`: marked with the account's name, nothing recorded, no download in preview (FR-008, FR-019)
- [ ] T101 [US4] Extend `lib/BackgroundJob/CleanUpJob.php` to remove prepared pages and conversions unused for 30 days or of old revisions, with a case in `tests/BackgroundJob/CleanUpJobTest.php`
- [ ] T102 [US4] Implement `src/shared/viewer/PageViewer.vue`: page placeholders from sizes, lazy loading by width, polling on 202, reload on 409, messages for unavailable documents, no text selection or printing (FR-041), keyboard and screen-reader labels; `src/shared/viewer/FileCard.vue`; vitest specs
- [ ] T103 [US4] Use the viewer in all three contexts: `src/visitor/views/Document.vue` with download progress, `src/dealteam/views/Document.vue` with original download, and `src/dealteam/views/PreviewAsGroup.vue` with the download button disabled
- [ ] T104 [US4] Write `tests/playwright/e2e/datarooms/viewer.spec.ts`: open, scroll, download, unsupported type, password-protected file
- [ ] T105 [US4] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 4, measuring the first page of the 300-page document against SC-002

**Checkpoint**: All P1 stories work together; this is the smallest version usable for a real deal

---

## Phase 7: User Story 5 - Bidder lead manages their own team (Priority: P2)

**Goal**: Leads invite, promote, demote and remove people in their own group without the deal team.

**Independent Test**: As a lead, perform every team action in the own group, then try each with another group's identifiers. Quickstart scenario 5.

### Tests for User Story 5

- [ ] T106 [P] [US5] Write `tests/Controller/Visitor/TeamControllerTest.php`: group only from the session, foreign participant → `not_found`, member → `forbidden`, a demoted lead loses the right on the next request, identical answer for an address in another group
- [ ] T107 [P] [US5] Write `build/integration/datarooms_features/my-team.feature`: all actions, limit message, last lead, 50 invitations per day including removed people, two parallel invitations for one place; add the team routes to `tests/Controller/Visitor/VisitorIsolationTest.php`

### Implementation for User Story 5

- [ ] T108 [US5] Extend `lib/Service/Visitor/ParticipantService.php` with the lead's rules: daily window through data-model.md `BidderGroup.invite_window_start` and `BidderGroup.invite_count`, last-lead protection through data-model.md `BidderGroup.lead_count`, inviter label for the deal team; cases in `tests/Service/Visitor/ParticipantServiceTest.php` (FR-033, FR-034)
- [ ] T109 [US5] Implement `lib/Controller/Visitor/TeamController.php` with `#[VisitorAccess(leadOnly: true)]` per contracts/visitor-api.md, showing deal-team inviters only as "Deal team" (FR-014, FR-030)
- [ ] T110 [US5] Implement `src/visitor/views/MyTeam.vue` with route and navigation entry for leads only, limit display and confirmations; vitest spec `src/visitor/views/MyTeam.spec.ts`
- [ ] T111 [US5] Write `tests/playwright/e2e/datarooms/my-team.spec.ts`: invite, promote, remove
- [ ] T112 [US5] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 5, including that the deal team sees inviter and overlap alert

**Checkpoint**: Leads work without deal-team help

---

## Phase 8: User Story 6 - Follow activity (Priority: P2)

**Goal**: The deal team sees and exports who opened what and for how long.

**Independent Test**: Perform known visitor actions and compare the activity view and CSV with them. Quickstart scenario 6, step 1.

### Tests for User Story 6

- [ ] T113 [P] [US6] Write `tests/Service/Activity/ActivityServiceTest.php`: filters, stable cursor with equal times, summary per group and visitor, removed visitors still attributed, time spent bounded to 30 s per heartbeat and to elapsed server time, foreign view refused
- [ ] T114 [P] [US6] Write `tests/Service/Activity/CsvWriterTest.php`: BOM, quoting, and an apostrophe before each dangerous first character listed in contracts/deal-team-api.md (FR-048)
- [ ] T115 [P] [US6] Write `build/integration/datarooms_features/activity.feature`: each action appears once, all deal-team roles may read, visitors are refused on every activity route, nothing in the general activity stream

### Implementation for User Story 6

- [ ] T116 [P] [US6] Implement the streaming `lib/Service/Activity/CsvWriter.php` with one cell-escaping function
- [ ] T117 [US6] Implement `lib/Service/Activity/ActivityService.php`: list, summary, export rows, `addTime()` updating data-model.md `RoomEvent.duration` of the visitor's own `page.viewed` event (FR-046, FR-047)
- [ ] T118 [US6] Implement `lib/Controller/ActivityController.php` (list, summary, export) and add `POST /views/{viewId}/time` to `lib/Controller/Visitor/DocumentController.php`
- [ ] T119 [US6] Implement `src/dealteam/views/Activity.vue` (filters, summary, paging, CSV) and send the heartbeat from `src/visitor/views/Document.vue` only while the page is visible; vitest specs, including that preview and deal-team viewer send none
- [ ] T120 [US6] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 6, step 1, opening the CSV in a spreadsheet program

**Checkpoint**: Activity is complete, attributable and exportable

---

## Phase 9: User Story 7 - Cite documents by index number (Priority: P2)

**Goal**: Editors order the index; everybody downloads the part they may see. Numbering itself exists since US2.

**Independent Test**: Reorder, then download the index as the deal team and as two groups with different grants and compare. Quickstart scenario 6, step 2.

### Tests for User Story 7

- [ ] T121 [P] [US7] Write `tests/Service/Index/IndexServiceOrderTest.php`: complete child list required, stale `indexVersion` → conflict, items of another folder refused, numbers follow
- [ ] T122 [P] [US7] Write `tests/Service/Index/IndexExporterTest.php`: only granted rows, path starts at the topmost granted folder, totals over granted items, text cells for `=2+2.pdf`, no author or hidden data in XLSX and PDF properties, XLSX readable by `ZipArchive` and an XML parser
- [ ] T123 [P] [US7] Write `build/integration/datarooms_features/index.feature`: editor may reorder, viewer may not, index current right after a file change, two groups compared; add the index route to `tests/Controller/Visitor/VisitorIsolationTest.php`

### Implementation for User Story 7

- [ ] T124 [US7] Add reordering to `lib/Service/Index/IndexService.php`, changing data-model.md `Item.position` and raising data-model.md `Room.index_version` in one transaction (FR-043)
- [ ] T125 [US7] Implement `lib/Service/Index/IndexExporter.php`: XLSX through `ZipArchive` with inline strings, PDF through `ImagePdfWriter` with pages drawn by GD, in the same number, path, size and upload date columns (FR-045)
- [ ] T126 [US7] Add order and index download to `lib/Controller/ItemController.php`, index to `lib/Controller/PreviewController.php` and `GET /index` to `lib/Controller/Visitor/RoomController.php`
- [ ] T127 [US7] Add reordering by drag and by keyboard for editors to `src/dealteam/views/Documents.vue`, reload on conflict, and index download in the deal-team, preview and visitor views; vitest specs
- [ ] T128 [US7] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 6, step 2

**Checkpoint**: Numbers can be cited and exported without revealing other groups

---

## Phase 10: User Story 8 - Close, reopen and delete a room (Priority: P2)

**Goal**: Complete life cycle: scheduled opening and closing, reopening, deletion. Enforcement of the deadline exists since US3.

**Independent Test**: Let a deadline pass with an active session and cron stopped, reopen, then delete the room and check the folder. Quickstart scenario 6, steps 3 to 6.

### Tests for User Story 8

- [ ] T129 [P] [US8] Extend `tests/Service/Room/RoomServiceTest.php`: reopening with new or no deadline, ended room refused, policy checked again, old epoch invalid, deletion removes every row and app-data folder and leaves the files
- [ ] T130 [P] [US8] Write `tests/BackgroundJob/RoomStateJobTest.php`: transition persisted once with one `room.closed` event also when run twice or late, failed scheduled opening returns to unscheduled Draft with notification
- [ ] T131 [P] [US8] Write `build/integration/datarooms_features/lifecycle.feature`: deadline without cron, reopening, `shareapi_allow_links` off and on, deletion with wrong and right `confirmName`

### Implementation for User Story 8

- [ ] T132 [US8] Add reopening and deletion to `lib/Service/Room/RoomService.php`: transaction over all room tables existing at that point, then app-data removal, retried by `CleanUpJob` if it fails; audit (FR-009)
- [ ] T133 [US8] Implement `lib/BackgroundJob/RoomStateJob.php` and register it in `appinfo/info.xml`; add the failed-opening subject to `lib/Notification/Notifier.php` (R5)
- [ ] T134 [US8] Add `DELETE /rooms/{room}` with `confirmName` and reopening answers to `lib/Controller/RoomController.php`
- [ ] T135 [US8] Add scheduled opening, reopening and `src/dealteam/components/DeleteRoomDialog.vue` (warning, activity export offered first when available) to `src/dealteam/views/RoomSettings.vue`; vitest specs
- [ ] T136 [US8] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 6, steps 3 to 6

**Checkpoint**: Rooms can be run from start to end

---

## Phase 11: User Story 9 - Send room activity to the deal CRM (Priority: P3)

**Goal**: Room events reach one webhook per room, never an unapproved internal address.

**Independent Test**: Connect a public, an approved internal and an unapproved internal endpoint. Approval is set with `php occ config:app:set datarooms webhook_allowed_hosts` until US10 adds the page. Quickstart scenario 7, steps 1 to 4.

### Tests for User Story 9

- [ ] T137 [P] [US9] Write `tests/Service/Webhook/WebhookTargetValidatorTest.php`: matrix of IPv4, IPv6, mapped, link-local, metadata and mixed DNS answers, `http` and `https`, approved host with other port, credentials in the address; every case with `allow_local_remote_servers` on and off
- [ ] T138 [P] [US9] Write `tests/Service/Webhook/WebhookSenderTest.php`: pinned address, redirects not followed, 5 s limit, 2 KB cut, signature over timestamp and body, body per event as in contracts/webhook.md, retry times, claimed once, address checked again per attempt, inline attempts paused after 3 timeouts
- [ ] T139 [P] [US9] Write `build/integration/datarooms_features/webhook.feature` with a local receiver: refusals with the global setting on, approved host works, secret never returned, credentials cleared when the host changes, test limits

### Implementation for User Story 9

- [ ] T140 [US9] Create migration `lib/Migration/Version1000Date20261228130000.php` with `datarooms_webhooks` and `datarooms_deliveries`, their unique keys and indexes from data-model.md
- [ ] T141 [P] [US9] Create `lib/Db/Webhook.php` and `lib/Db/WebhookRepository.php`, constrained per data-model.md `Webhook.id`, `Webhook.room_id`, `Webhook.url`, `Webhook.secret`, `Webhook.host_label`, `Webhook.last_status`, `Webhook.last_error`, `Webhook.last_success_at`, `Webhook.consecutive_failures`
- [ ] T142 [P] [US9] Create `lib/Db/Delivery.php`, `lib/Db/DeliveryRepository.php` with conditional claim, and `lib/Model/DeliveryStatus.php`, constrained per data-model.md `Delivery.id`, `Delivery.public_id`, `Delivery.room_id`, `Delivery.event_id`, `Delivery.status`, `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.claimed_until`, `Delivery.http_status`
- [ ] T143 [US9] Implement `lib/Service/Webhook/WebhookTargetValidator.php` per R15, returning the checked address (FR-051, FR-052)
- [ ] T144 [US9] Implement `lib/Service/Webhook/WebhookSender.php` per R15, R16 and contracts/webhook.md, with fixed error texts and details only in the server log without credentials (FR-053)
- [ ] T145 [US9] Implement `lib/Service/Webhook/WebhookService.php`: save, remove, test, encrypted storage, masked output, audit with host and port; test in `tests/Service/Webhook/WebhookServiceTest.php` (FR-050, FR-054)
- [ ] T146 [US9] Make `lib/Service/Activity/EventRecorder.php` write a delivery row in the same transaction for the five webhook events, and start the first attempt after the response: through `DeferredResponse` for JSON answers, and through the same post-response step in `lib/Http/MarkedPdfResponse.php` for downloads; without FPM leave it to the job. Cases in `tests/Service/Activity/EventRecorderTest.php`
- [ ] T147 [US9] Implement `lib/BackgroundJob/WebhookRetryJob.php` (retries, final failure with notification to room admins) with `tests/BackgroundJob/WebhookRetryJobTest.php`, register it in `appinfo/info.xml`, and extend `lib/BackgroundJob/CleanUpJob.php` for old deliveries and `RoomService` deletion for both tables
- [ ] T148 [US9] Implement `lib/Controller/WebhookController.php` per contracts/deal-team-api.md with limits per account and per room
- [ ] T149 [US9] Implement `src/dealteam/views/Webhook.vue`: address, secret, test result as plain text, delivery failures; vitest spec
- [ ] T150 [US9] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 7, steps 1 to 4

**Checkpoint**: CRM integration works without opening the internal network

---

## Phase 12: User Story 10 - Set instance defaults (Priority: P3)

**Goal**: Admin section for defaults, approved hosts, metrics and setup checks.

**Independent Test**: Change each setting as instance admin, delegated admin and ordinary user; check effect, refusal and audit entry. Quickstart scenario 7, step 5.

### Tests for User Story 10

- [ ] T151 [P] [US10] Write `tests/Controller/AdminControllerTest.php` and `tests/Settings/AdminTest.php`: limits per key, unknown key and hosts key refused in `PUT /settings`, `getAuthorizedAppConfig()` is `[]`
- [ ] T152 [P] [US10] Write `tests/Service/MetricsServiceTest.php`: median, p95, visitors per room, webhook share, no names or IDs in the output
- [ ] T153 [P] [US10] Write `build/integration/datarooms_features/admin.feature`: instance admin, delegated admin and user on each route, approved hosts through the app's API and the provisioning API, audit entry, new defaults applied to new groups only

### Implementation for User Story 10

- [ ] T154 [US10] Create migration `lib/Migration/Version1000Date20261228140000.php` with `datarooms_metrics`, and `lib/Db/Metric.php` with `lib/Db/MetricRepository.php`, constrained per data-model.md `Metric.id`, `Metric.metric`, `Metric.value`, `Metric.created_at`
- [ ] T155 [US10] Implement `lib/Settings/AdminSection.php`, `lib/Settings/Admin.php` (`IDelegatedSettings`), `templates/settings-admin.php` and `lib/Controller/AdminController.php` per contracts/admin-api.md, with validation and audit (FR-055, FR-056)
- [ ] T156 [US10] Implement `lib/Service/MetricsService.php` and `lib/OpenMetrics/DataRoomsMetric.php`; record samples from `RoomService` creation and `DocumentController`, and remove old ones in `CleanUpJob` (FR-057, R18)
- [ ] T157 [P] [US10] Implement `lib/SetupChecks/PopplerCheck.php`, `OfficeConverterCheck.php`, `MailCheck.php`, `AppRestrictionCheck.php` and `EncryptionModeCheck.php` with tests in `tests/SetupChecks/`
- [ ] T158 [US10] Register settings, section and metrics exporter in `appinfo/info.xml` and the setup checks in `lib/AppInfo/Application.php`
- [ ] T159 [US10] Implement `src/settings-admin.ts` and `src/settings/AdminSettings.vue` (approved hosts read-only for delegated admins, metrics) and add the `settings-admin` entry to `vite.config.ts`; vitest spec
- [ ] T160 [US10] Regenerate autoloader, OpenAPI files and `dist/`; run all checks in quickstart.md for `apps/datarooms` and its scenario 7, step 5

**Checkpoint**: All user stories are functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Proof across all stories

- [ ] T161 Confirm that `tests/Controller/Visitor/VisitorIsolationTest.php` covers every route in contracts/visitor-api.md and that `tests/Service/Room/RoomServiceTest.php` checks deletion against the full list of 15 tables minus `datarooms_locks` and `datarooms_metrics`, which hold no room data
- [ ] T162 Create a room with 50 groups of 25 participants and 10,000 documents on a live instance (quickstart.md, scenario 8), measure room home and reordering against SC-010, and fix queries that grow with items or groups in `lib/Service/Index/` and `lib/Service/Access/GrantResolver.php`
- [ ] T163 [P] Write administrator notes in `apps/datarooms/README.md` for later transfer to the documentation repository: `poppler-utils`, Office conversion, PHP-FPM recommended, unmarked page cache not covered by server-side encryption, image-only downloads, webhook approval
- [ ] T164 [P] Check keyboard use, focus order, contrast and labels of the views in `src/visitor/`, `src/dealteam/` and `src/settings/`, and fix findings
- [ ] T165 Review all controllers in `lib/Controller/` against FR-010 to FR-015 and the risk table in plan.md; hand findings about existing Nextcloud code to the contributor, not to a public issue
- [ ] T166 Run every automated check and all scenarios of specs/001-data-rooms/quickstart.md on SQLite and PostgreSQL, and record deviations for the contributor, who repeats the live test

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)** → **Foundational (Phase 2)** → user stories → **Polish (Phase 13)**

### User Story Dependencies

The stories can be *tested* on their own, but they are not independent to build: a visitor needs a room, a group and a session.

```text
Setup → Foundational → US1 → US2 → US3 ─┬→ US4 ─┬→ US6
                         │              │       ├→ US7
                         │              │       └→ US9
                         │              ├→ US5
                         │              └→ US8
                         └→ US10 (settings part; metrics after US4 and US9)
```

| Story | Needs | Reason |
|-------|-------|--------|
| US1 | Foundational | |
| US2 | US1 | Groups and grants belong to a room |
| US3 | US2 | Participants, grants and listing; NDA rendering from US1 |
| US4 | US3 | Visitor session, page cache and watermark |
| US5 | US3 | Lead's session; participant rules from US2 |
| US6 | US4 | View and page events |
| US7 | US3, US4 | Visitor route; `ImagePdfWriter` (T097) |
| US8 | US3 | Sessions and codes that closing ends |
| US9 | US4 | Events and post-response step for downloads |
| US10 | US1 | Settings; metrics (T156) also need US4 and US9 |

### Within Each User Story

- Tests first, failing; then migration → entities → services → controllers → interface → end-to-end test → verification
- The verification task closes the story: nothing is merged before it passes

### Mapping to the pull requests in plan.md

| Pull request | Tasks |
|--------------|-------|
| 1 Skeleton | T001–T019 |
| 2 Rooms | US1 without interface (T020–T035) |
| 3 Index | T043, T044, T047, T048, T052, T054 |
| 4 Groups and grants | Rest of US2 without interface |
| 5 Visitor access | US3 without interface; the rendering core (T081, T082) goes in as its own pull request before it |
| 6, 7 Documents, download | US4 without interface; T091, T097 and T098 form number 7 |
| 8 Deal-team interface | T036–T041, T060–T064 |
| 9 Visitor interface | T086–T088, T102–T105 |
| 10, 11, 12 | US6, US5, US9 |
| 13 Admin and rest | US7, US8, US10, one pull request each |

Two decisions differ from the plan's order. Rendering and watermarking start before document delivery, because a PDF NDA must be checked on upload (US1) and shown as marked pages (US3). Scheduled closing, index export and admin settings are split by story, since together they would be too large to review. If pull request 3 precedes 4, T047 is divided so that each pull request creates only its own tables. For the beta, T155 must be merged together with US9 so that Hanseatic and Albis can be approved.

### Parallel Opportunities

- Setup: T003 to T006
- Foundational: after T008 and T009, the entities; T013, T016 and T018 at any time
- Each story: all its test tasks, then its entities
- After US3: US4, US5 and US8 by different people; after US4: US6, US7 and US9
- The settings part of US10 any time after US1
- When stories run side by side, `appinfo/info.xml`, `Application.php`, `ItemController.php`, `RoomService.php`, `CleanUpJob.php` and generated files need coordination

---

## Parallel Examples

```bash
# US1: tests, then independent components
T020 RoomPolicyTest | T021 RoomServiceTest | T022 OwnershipServiceTest | T023 RoomFileAccessTest | T024 rooms.feature
T025 NdaVersion | T026 FolderOwnerResolver | T030 PopplerRenderer

# US2: tests, then entities after migration T047
T042 | T043 | T044 | T045 | T046
T048 Item | T049 BidderGroup | T050 Grant | T051 Participant

# US3: tests, then entities and helpers after migration T071
T065 | T066 | T067 | T068 | T069 | T070
T072 NdaAcceptance | T073 SignIn | T074 Session | T075 Lock | T076 DeferredResponse | T081 Watermarker

# US4: tests, then renderers
T089 | T090 | T091 | T092
T093 OfficeConverter | T094 ImageRenderer | T097 ImagePdfWriter

# US5 to US10: tests of each story
T106 | T107
T113 | T114 | T115          # T116 CsvWriter alongside T117
T121 | T122 | T123
T129 | T130 | T131
T137 | T138 | T139           # then T141 | T142 after T140
T151 | T152 | T153       # then T157 alongside T155
```

---

## Implementation Strategy

### MVP First

1. Phases 1 and 2
2. Phase 3 (US1): first demonstrable increment, for the deal team only
3. **STOP and VALIDATE** with quickstart scenario 1
4. Phases 4 to 6 (US2 to US4): the smallest version that may be used with real bidders. Do not invite outsiders before the checkpoint of US4

### Incremental Delivery

1. **Beta, 4 February 2027**: US1 to US4, then US6, US5, US9 and the settings part of US10, following the plan's beta column
2. **Feature freeze, 18 February 2027**: US7 (reordering and export), US8 (scheduled opening, reopening, deletion), metrics and setup checks. Manual closing and exact enforcement of the deadline are already part of US1 and US3
3. If time gets short, move index export, metrics and scheduled opening. Never shorten access checks, watermarking or the webhook target check

---

## Notes

- Commit after each task or logical group; stop at any checkpoint to validate
- The app stays disabled by default until and after release
- Comments in code describe the code, not these tasks
