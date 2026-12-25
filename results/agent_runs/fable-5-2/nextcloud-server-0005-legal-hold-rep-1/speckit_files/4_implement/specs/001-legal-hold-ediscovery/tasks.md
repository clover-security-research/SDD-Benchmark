---

description: "Task list for the Legal Hold and eDiscovery feature"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check and test strategy (and the repository rules in `AGENTS.md`) require every logic change to come with tests, so each story has test tasks. Write them first and see them fail before implementing.

**Organization**: Tasks are grouped by user story. Stories appear in priority order (P1: US1 to US3, P2: US4, US5, US6, US8, P3: US7, US9). The delivery slice of plan.md that each phase belongs to is named in the phase header; each slice is one pull request.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Every task names the files it creates or changes
- **Field citations**: `data-model.md` `Entity.field` refers to the column or key `field` in the section of [data-model.md](data-model.md) for that entity, using the entity names of its "Relationships" diagram (`Case`, `CaseMember`, `Custodian`, `PreservedCopy`, `Search`, `SearchCustodian`, `ResultRow`, `ReviewTag`, `ItemTag`, `Export`, `ExportItem`, `Destination`, `Delivery`, `LogEntry`) plus `AppConfig.<key>` for the "App configuration" table and `ItemReference` for the "Item reference" section. Types, lengths, nullability and allowed values are taken from there and are not repeated here.
- **Research and contract citations**: `R<n>` is a section of [research.md](research.md); contract files are in [contracts/](contracts/).

## Path Conventions

- New app: `apps/legal_hold/` (`appinfo/`, `lib/`, `src/`, `tests/`), namespace `OCA\LegalHold`
- Core changes: `lib/private/`, `lib/public/`, `apps/files_trashbin/`, `apps/files_versions/`, with tests under `tests/lib/` and the apps' `tests/`
- End-to-end tests: `tests/playwright/e2e/legal_hold/`
- All paths are relative to the repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app and register it so that it loads, builds and is analysed. Part of slice 2.

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, namespace `LegalHold`, `<types><filesystem/></types>`, Nextcloud 36 only, no navigation, settings, commands or jobs yet) and the icons `apps/legal_hold/img/app.svg` and `apps/legal_hold/img/app-dark.svg`, following `apps/files_reminders/appinfo/info.xml` (R1)
- [X] T002 Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()` and `boot()`
- [X] T003 Register the app in `core/shipped.json` (`shippedApps` only, not `defaultEnabled`), `.gitignore` (`!/apps/legal_hold`), `psalm.xml` (project directory) and `REUSE.toml` (icons), next to the entries for `files_reminders`
- [X] T004 [P] Add the `legal_hold` entries `main`, `settings` and `notice` to `vite.config.ts` and create the stub entry files `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/settings.ts` and `apps/legal_hold/src/notice.ts`
- [X] T005 Run `build/autoloaderchecker.sh` to generate `apps/legal_hold/composer/` and commit the generated autoloader (repeat after every task that adds a PHP file)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The case record, the two access and logging choke points, and the app shell that every story builds on. Part of slice 2.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225120000.php` with the tables `legal_hold_cases` (all columns and indexes of `data-model.md` `Case.id`, `Case.name`, `Case.matter_number`, `Case.description`, `Case.owner_id`, `Case.status`, `Case.default_hold_type`, `Case.notice_text`, `Case.created_at`, `Case.closed_at`), `legal_hold_case_members` (`data-model.md` `CaseMember.id`, `CaseMember.case_id`, `CaseMember.user_id`, `CaseMember.added_by`, `CaseMember.added_at`, with its unique key and index) and `legal_hold_log` (`data-model.md` `LogEntry.id`, `LogEntry.case_id`, `LogEntry.actor_id`, `LogEntry.action`, `LogEntry.subject_type`, `LogEntry.subject`, `LogEntry.details`, `LogEntry.created_at`, with its index)
- [X] T007 [P] Create entity and mapper `apps/legal_hold/lib/Db/LegalCase.php` and `apps/legal_hold/lib/Db/CaseMapper.php` (`case` is a reserved word in PHP, hence `LegalCase`), with backed enums `apps/legal_hold/lib/Db/CaseStatus.php` for `data-model.md` `Case.status` and `apps/legal_hold/lib/Db/HoldType.php` for `data-model.md` `Case.default_hold_type`; mapper queries: by ID, by owner, by member, all
- [X] T008 [P] Create entity and mapper `apps/legal_hold/lib/Db/CaseMember.php` and `apps/legal_hold/lib/Db/CaseMemberMapper.php` for `data-model.md` `CaseMember.case_id` and `CaseMember.user_id` (find one, list by case, list case IDs by user, delete)
- [X] T009 [P] Create entity and mapper `apps/legal_hold/lib/Db/LogEntry.php` and `apps/legal_hold/lib/Db/LogEntryMapper.php`: insert, paged read by case newest first, delete by case; no update method (`data-model.md` `LogEntry.action`, `LogEntry.subject_type`, `LogEntry.actor_id`)
- [X] T010 [P] Create `apps/legal_hold/lib/Access/Role.php` (enum `owner`, `member`, `admin-observer`) and `apps/legal_hold/lib/Access/CaseContext.php` (case, role, acting user ID; helpers `isTeam()`, `isOwnerOrAdmin()`, `isOpen()`) (R8)
- [X] T011 Create `apps/legal_hold/lib/Settings/Section.php` (section `legal_hold`, *Legal hold & eDiscovery*) and `apps/legal_hold/lib/Settings/Manager.php` implementing `IDelegatedSettings` whose `getAuthorizedAppConfig()` lists exactly `data-model.md` `AppConfig.default_hold_type`, `AppConfig.notice_template`, `AppConfig.reminder_unacknowledged_days`, `AppConfig.reminder_acknowledged_days` and `AppConfig.export_retention_days`, and nothing that matches `AppConfig.approved_onprem_addresses` or `AppConfig.marker_tag_id`; register both in `apps/legal_hold/appinfo/info.xml` (form content follows in US9) (R12)
- [X] T012 Create `apps/legal_hold/lib/Access/CaseAccess.php`: the only code that loads a case for a request; evaluates the role from the database on every call; throws the same `OCSNotFoundException` (fixed message) for a missing case and for an outsider; offers `requireView()`, `requireTeam()`, `requireOwnerOrAdmin()`, `requireOpenTeam()` (403 with reason `case_closed` on a closed case) and `isManager()` (instance admin or authorised for `Settings\Manager`), as in the "Uniform responses" table of `contracts/api.md` (depends on T007, T008, T010, T011)
- [X] T013 [P] Create `apps/legal_hold/lib/Audit/CaseLog.php` with `record(caseId, actorId, action, subjectType, subject, details)` writing through `LogEntryMapper` inside the caller's transaction, rejecting detail keys that carry credentials or response bodies (`data-model.md` `LogEntry.details`) (R15)
- [X] T014 [P] Create `apps/legal_hold/lib/Audit/AuditLog.php` dispatching `CriticalActionPerformedEvent` with operation identifiers `legal_hold.<subject>.<action>` for the actions of FR-058 (R15)
- [X] T015 [P] Create `apps/legal_hold/lib/ResponseDefinitions.php` with the Psalm array shapes for case, member and log entry responses
- [X] T016 Create `apps/legal_hold/lib/Controller/PageController.php` and `apps/legal_hold/appinfo/routes.php` with the catch-all page route below `/apps/legal_hold/` that returns the empty single-page shell (no case data in the page), and register the app menu entry in `apps/legal_hold/lib/AppInfo/Application.php` so that it is shown only to managers, case team members and instance admins (R18, "Pages" in `contracts/api.md`)
- [X] T017 [P] Create the front-end shell: `apps/legal_hold/src/main.ts` (Vue app, Pinia), `apps/legal_hold/src/router/index.ts` (history mode below `/apps/legal_hold/`), `apps/legal_hold/src/App.vue` and `apps/legal_hold/src/services/api.ts` (typed OCS client for `/ocs/v2.php/apps/legal_hold/api/v1` that always sends item references as the `ref` parameter); no `v-html` anywhere (R18)
- [X] T018 [P] Unit and database tests for the foundation in `apps/legal_hold/tests/Access/CaseAccessTest.php` (each role, outsider and missing case give identical errors, role change effective on the next call, closed case) and `apps/legal_hold/tests/Audit/CaseLogTest.php` (insert-only, secret keys rejected)

**Checkpoint**: The app enables, migrates on SQLite and PostgreSQL, and shows an empty page to an admin; user story work can begin

---

## Phase 3: User Story 1 - Open a case and assemble the case team (Priority: P1) 🎯 MVP

**Goal**: An eDiscovery manager opens a case and adds members; only the team and instance admins can see that the case exists. Slice 2.

**Independent Test**: As a manager, open a case and add two members; the case is in the case list of exactly these three accounts plus instance admins, and every request by anyone else, including another manager, gets the same answer as for a case that does not exist (quickstart scenario 1).

### Tests for User Story 1 ⚠️

- [X] T019 [P] [US1] Database-backed tests in `apps/legal_hold/tests/Service/CaseServiceTest.php`: create (owner, status `open`, log and audit entries), validation of `data-model.md` `Case.name` and `Case.matter_number`, update, handover to a manager only, add and remove member, owner not stored as member
- [X] T020 [P] [US1] Route-by-role matrix in `apps/legal_hold/tests/Access/RouteMatrixTest.php`: enumerate every registered route of the app, fail when a route has no row, and assert status and identical not-found bodies for outsider, other manager, member, owner, observer admin and custodian; add the rows for the case, member and log routes (plan.md "Test strategy")
- [X] T021 [P] [US1] Controller tests in `apps/legal_hold/tests/Controller/CaseControllerTest.php` and `apps/legal_hold/tests/Controller/MemberControllerTest.php`: non-manager cannot open a case, member cannot do owner actions (403), removed member loses access on the next request, case list contents per account
- [X] T022 [P] [US1] Playwright flow in `tests/playwright/e2e/legal_hold/case-team.spec.ts`: create case, add members, visibility for a second manager

### Implementation for User Story 1

- [X] T023 [US1] Implement `apps/legal_hold/lib/Service/CaseService.php`: `create()` (default hold type from `data-model.md` `AppConfig.default_hold_type` when not given), `update()` (open cases only), `handover()`, `addMember()`, `removeMember()`, `listFor()`; every change records to `CaseLog` and, for FR-058 actions, `AuditLog`, in one transaction
- [X] T024 [US1] Implement `apps/legal_hold/lib/Controller/CaseController.php` with `GET /cases`, `POST /cases` (manager check through `CaseAccess::isManager()` before anything is read or written), `GET /cases/{caseId}`, `PUT /cases/{caseId}`, `POST /cases/{caseId}/handover` and `GET /cases/{caseId}/log` (paged, newest first), as in "Cases and team" of `contracts/api.md`
- [X] T025 [P] [US1] Implement `apps/legal_hold/lib/Controller/MemberController.php` with `GET`, `POST` and `DELETE /cases/{caseId}/members[/{userId}]` (owner or admin; any account including guests can be added)
- [X] T026 [P] [US1] Create the Pinia store `apps/legal_hold/src/store/cases.ts` and the view `apps/legal_hold/src/views/CaseList.vue` with `apps/legal_hold/src/components/NewCaseDialog.vue` (name, matter number, description, default hold type, notice text)
- [X] T027 [US1] Create `apps/legal_hold/src/views/CaseDetail.vue` with the tabs `apps/legal_hold/src/components/CaseTeam.vue` (add, remove, hand over; owner actions hidden for members) and `apps/legal_hold/src/components/CaseLogList.vue`, and add the routes to `apps/legal_hold/src/router/index.ts`
- [X] T028 [US1] Generate `apps/legal_hold/openapi.json` (with `apps/legal_hold/openapi.json.license`) from the controller annotations and add the app to the root `openapi.json` build; `build/openapi-checker.sh` passes

**Checkpoint**: Cases and teams work and the access matrix passes; this is the first pull request (slice 2)

---

## Phase 4: User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

**Goal**: Adding an account as custodian puts it on hold at once; whatever is deleted, overwritten or would expire in its home storage is kept until the last case releases it. Slices 1 (core) and 3 (app).

**Independent Test**: Add a custodian, then immediately delete a file, overwrite another, empty *Deleted files* and run trash and version expiry; every earlier content exists as a preserved copy with the original bytes, and the custodian's experience is unchanged (quickstart scenario 2; until US5 provides the viewer, the copies are checked through the storage tests and the rows of `legal_hold_preserved`).

### Core changes (slice 1, its own pull request, no dependency on the app)

- [X] T029 [P] [US2] Change the encryption wrapper priority from 2 to 3 in `lib/private/Encryption/Manager.php` and add a test in `tests/lib/Encryption/ManagerTest.php` asserting the order encryption (3) above a wrapper at 2 above trashbin (1) (R4)
- [X] T030 [US2] Add the internal interface `lib/private/Files/Storage/ICrossStorageMoveVeto.php` (a source wrapper can veto the direct cross-storage move for a source path) and honour it in `canDoCrossStorageMove()` of `lib/private/Files/Storage/Local.php` and in `moveFromStorage()` of `lib/private/Files/ObjectStore/ObjectStoreStorage.php`; regenerate `lib/composer/` with `build/autoloaderchecker.sh` (R4)
- [X] T031 [P] [US2] Tests for the veto in `tests/lib/Files/Storage/LocalTest.php` and `tests/lib/Files/ObjectStore/ObjectStoreStorageTest.php`: vetoed source goes through the wrapped source (its `unlink` is called), non-vetoed source keeps the direct rename
- [X] T032 [P] [US2] Add the public event `lib/public/Files/Events/BeforeAccountDataExpiredEvent.php` (user ID, kind `trash` or `versions`, `preventExpiry()`, `isExpiryPrevented()`, `@since 36.0.0`) and regenerate `lib/composer/` (R6)
- [X] T033 [P] [US2] Dispatch the event before expiring an account in `apps/files_trashbin/lib/Trashbin.php` (`expire()`, `resizeTrash()` scheduling) and `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php`, skipping the account when prevented; tests in `apps/files_trashbin/tests/TrashbinTest.php` and `apps/files_trashbin/tests/BackgroundJob/ExpireTrashTest.php`
- [X] T034 [P] [US2] Dispatch the event before expiring an account in `apps/files_versions/lib/Storage.php` (`expire()`, `expireOlderThanMaxForUser()`) and `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`, skipping the account when prevented; tests in `apps/files_versions/tests/StorageTest.php` and `apps/files_versions/tests/BackgroundJob/ExpireVersionsTest.php`

### Tests for User Story 2 ⚠️

- [X] T035 [P] [US2] Database-backed tests in `apps/legal_hold/tests/Hold/HoldRegistryTest.php` and `apps/legal_hold/tests/Hold/HoldServiceTest.php`: held in two cases stays held after one release, at most one active row per case and account, re-add creates a new row, team member cannot be custodian and the reverse (FR-008), closed case refused, hold visible to a second connection right after commit
- [X] T036 [P] [US2] Storage tests in `apps/legal_hold/tests/Preservation/HoldStorageWrapperTest.php` on a real local home storage with trashbin and versions enabled: delete, folder delete, overwrite by part-file rename and in place, emptying the trash, permanent delete of one trash item, version deletion, move out of the home storage, store failure leaves the original and returns the ordinary failure, account not on hold untouched with exactly one query per destructive operation and none on reads, wrapper order
- [X] T037 [P] [US2] Tests in `apps/legal_hold/tests/Preservation/PreservationStoreTest.php` (row and blob created as one unit, hash while copying, `NULL` hash after a move then filled by the job, blobs outside any user's tree) and `apps/legal_hold/tests/Preservation/ProtectedPathTest.php`
- [X] T038 [P] [US2] Tests in `apps/legal_hold/tests/BackgroundJob/PurgeReleasedJobTest.php` (released account purged and marker removed, re-held account skipped, re-hold between batches stops the purge) and `apps/legal_hold/tests/Listener/ListenersTest.php` (expiry prevented only for held accounts, deletion of a held account refused)
- [X] T039 [P] [US2] Controller tests in `apps/legal_hold/tests/Controller/CustodianControllerTest.php` (picker finds by display name, email and user ID including disabled accounts, minimum length, 25 results, team of an open case only) and custodian rows in `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T040 [P] [US2] Tests in `apps/legal_hold/tests/Hold/MarkerServiceTest.php`: tag is invisible and not assignable, assigned when a copy is recorded, removed on release

### Implementation for User Story 2

- [X] T041 [US2] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225120100.php` with `legal_hold_custodians` (`data-model.md` `Custodian.id`, `Custodian.case_id`, `Custodian.user_id`, `Custodian.hold_type`, `Custodian.added_by`, `Custodian.added_at`, `Custodian.released_at`, `Custodian.released_by`, `Custodian.notice_sent_at`, `Custodian.notice_channels`, `Custodian.notice_error`, `Custodian.acknowledged_at`, `Custodian.last_reminder_at`, with both indexes) and `legal_hold_preserved` (`data-model.md` `PreservedCopy.id`, `PreservedCopy.user_id`, `PreservedCopy.file_id`, `PreservedCopy.path`, `PreservedCopy.name`, `PreservedCopy.reason`, `PreservedCopy.preserved_at`, `PreservedCopy.size`, `PreservedCopy.sha256`, `PreservedCopy.mtime`, with both indexes)
- [X] T042 [P] [US2] Create `apps/legal_hold/lib/Db/Custodian.php` and `apps/legal_hold/lib/Db/CustodianMapper.php` (active row by case and user, list by case including released, `existsActiveForUser()`, release all of a case; `data-model.md` `Custodian.hold_type` uses `Db\HoldType`, `Custodian.released_at` decides "active")
- [X] T043 [P] [US2] Create `apps/legal_hold/lib/Db/PreservedCopy.php`, `apps/legal_hold/lib/Db/PreservedCopyMapper.php` and the enum `apps/legal_hold/lib/Db/PreservationReason.php` for `data-model.md` `PreservedCopy.reason` (latest by user and file ID, list by user, batch delete by user, users with copies, usage per user)
- [X] T044 [US2] Implement `apps/legal_hold/lib/Hold/HoldRegistry.php`: `isHeld(uid)` as one indexed query on `data-model.md` `Custodian.user_id` and `Custodian.released_at`, no negative caching; `heldAccounts()` (R2)
- [X] T045 [US2] Implement `apps/legal_hold/lib/Hold/HoldService.php`: `addCustodian()` (default from the case, refusals of the "Rules" under Custodian in data-model.md, account lock `legal_hold/account/<uid>` around the insert), `changeHoldType()`, `removeCustodian()` (sets `data-model.md` `Custodian.released_at` and `Custodian.released_by`), each with case log and audit entries "hold placed" and "hold released" only when the account-wide state changes (R2, R16)
- [X] T046 [US2] Refuse adding a case member who is an active custodian of the same case in `apps/legal_hold/lib/Service/CaseService.php` (FR-008)
- [X] T047 [P] [US2] Implement `apps/legal_hold/lib/Preservation/ProtectedPath.php`: classifies paths inside a home storage as protected (`files/`, `files_trashbin/files/`, `files_trashbin/versions/`, `files_versions/`) and excludes upload part files (R3)
- [X] T048 [US2] Implement `apps/legal_hold/lib/Preservation/PreservationStore.php`: `preserveByMove()` and `preserveByCopy()` into `appdata_<instanceid>/legal_hold/preserved/<bucket>/<id>` with `moveFromStorage` / `copyFromStorage`, writing the `PreservedCopy` row and the blob as one unit and queueing hashing for moved content (`data-model.md` `PreservedCopy.sha256`), `open()`, `delete()` (R5)
- [X] T049 [US2] Implement `apps/legal_hold/lib/Preservation/HoldStorageWrapper.php` implementing `ICrossStorageMoveVeto`: for held accounts, move on `unlink`, `rmdir` and the delete half of a move out; move the existing target before `rename`, `copy`, `moveFromStorage`, `copyFromStorage` onto it; copy before `file_put_contents`, `writeStream` and writing `fopen` on an existing file; skip when the versions app just stored the same state; on any failure return the storage's ordinary failure and leave the original (R3, FR-016)
- [X] T050 [US2] Register the wrapper for every `IHomeStorage` at priority 2 in `apps/legal_hold/lib/AppInfo/Application.php` (R4)
- [X] T051 [P] [US2] Implement `apps/legal_hold/lib/BackgroundJob/HashPreservedJob.php` (queued; fills `data-model.md` `PreservedCopy.sha256` for moved content)
- [X] T052 [P] [US2] Implement `apps/legal_hold/lib/Listener/PreventExpiryListener.php` (for `BeforeAccountDataExpiredEvent`) and `apps/legal_hold/lib/Listener/RefuseAccountDeletionListener.php` (throws in `BeforeUserDeletedEvent` for held accounts, running before the trashbin's listener), and register both in `apps/legal_hold/lib/AppInfo/Application.php` (R6)
- [X] T053 [US2] Implement `apps/legal_hold/lib/Hold/MarkerService.php`: creates the invisible, non-assignable system tag once and stores its ID in `data-model.md` `AppConfig.marker_tag_id`; `mark(fileId)` called from `PreservationStore` for live files, `unmarkAll(uid)` (R7)
- [X] T054 [US2] Implement `apps/legal_hold/lib/BackgroundJob/PurgeReleasedJob.php` (nightly `TimedJob`, registered in `apps/legal_hold/appinfo/info.xml`): accounts with copies or marker but no active custodian row, per-account lock, re-check before each batch, then `MarkerService::unmarkAll()` (R16)
- [X] T055 [US2] Implement `apps/legal_hold/lib/Controller/CustodianController.php` with the routes of "Custodians" in `contracts/api.md` (picker rate limited, team of an open case; list also for the observer)
- [X] T056 [US2] Create `apps/legal_hold/src/components/CaseCustodians.vue` and `apps/legal_hold/src/components/CustodianPicker.vue` (add with hold type, change hold type, remove with a confirmation that states preserved copies are removed at the next nightly cleanup, released history) and add the tab to `apps/legal_hold/src/views/CaseDetail.vue`
- [X] T057 [US2] Extend `apps/legal_hold/lib/ResponseDefinitions.php` and regenerate `apps/legal_hold/openapi.json` for the custodian routes

**Checkpoint**: Holds preserve from the first operation after they are saved, across cases, and release cleanly

---

## Phase 5: User Story 3 - Notify custodians, or hold them silently (Priority: P1)

**Goal**: Notified custodians get a notification and an email at once and acknowledge as themselves; silent custodians can find no trace of the hold. Slice 4.

**Independent Test**: Add one notified and one silent custodian; the first has notification and email within a minute and can acknowledge, the second sees no difference from an account that is not on hold (quickstart scenario 3).

### Tests for User Story 3 ⚠️

- [X] T058 [P] [US3] Tests in `apps/legal_hold/tests/Notification/NoticeServiceTest.php`: notice sent in the request for a notified hold, content limited to the case (name, matter number, text, `data-model.md` `Custodian.added_at` as start) and never another case's data, email failure recorded in `data-model.md` `Custodian.notice_channels` and `Custodian.notice_error` and queued for retry, no email address or disabled account, silent sends nothing, `silent → notified` resets and sends, `notified → silent` sends nothing, release notice for notified only
- [X] T059 [P] [US3] Tests in `apps/legal_hold/tests/BackgroundJob/ReminderJobTest.php`: unacknowledged and acknowledged intervals from `data-model.md` `AppConfig.reminder_unacknowledged_days` and `AppConfig.reminder_acknowledged_days`, no reminder for silent, released or closed-case rows
- [X] T060 [P] [US3] Tests in `apps/legal_hold/tests/Controller/NoticeControllerTest.php`: `GET /notices` returns only the caller's active notified rows, acknowledge by another account or for a silent row is the same 404, the notice page GET changes nothing, one notice per case; add the rows to `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T061 [P] [US3] Silent-hold test in `apps/legal_hold/tests/Notification/SilentHoldTest.php`: for a silent custodian, adding, preserving, marking and releasing create no notification, mail, activity event or change of file ETag and mtime, and the storage figures are unchanged (FR-027)
- [X] T062 [P] [US3] Playwright flow in `tests/playwright/e2e/legal_hold/notices.spec.ts`: notice arrives, acknowledge link signed out and as another account does nothing, acknowledging as the custodian shows the time on the case

### Implementation for User Story 3

- [X] T063 [US3] Implement `apps/legal_hold/lib/Notification/NoticeService.php`: `sendHoldNotice()`, `sendReminder()`, `sendReleaseNotice()`, `acknowledge()`; builds the notice only from the case and the custodian row of that case, text from `data-model.md` `Case.notice_text` falling back to `AppConfig.notice_template`; updates `Custodian.notice_sent_at`, `Custodian.acknowledged_at`, `Custodian.last_reminder_at`; case log entries for sent, failed and acknowledged (R11)
- [X] T064 [P] [US3] Implement `apps/legal_hold/lib/Notification/Notifier.php` (hold notice with the Acknowledge action, reminder, end of hold; plain text) and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T065 [P] [US3] Implement `apps/legal_hold/lib/Notification/NoticeMailer.php` with `IEMailTemplate` (plain-text notice body, link to `/apps/legal_hold/notice/{custodianId}`) and the shipped, translatable default notice text
- [X] T066 [P] [US3] Implement `apps/legal_hold/lib/BackgroundJob/SendNoticeJob.php` (queued retry of a failed email) and `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` (daily `TimedJob`), registered in `apps/legal_hold/appinfo/info.xml`
- [X] T067 [US3] Call `NoticeService` from `apps/legal_hold/lib/Hold/HoldService.php` after the transaction committed: on add and on `silent → notified`, and the release notice on removal of a notified custodian; nothing for silent (FR-021, FR-026, FR-029)
- [X] T068 [US3] Implement `apps/legal_hold/lib/Controller/NoticeController.php` (`GET /notices`, `POST /notices/{custodianId}/acknowledge`, both selecting only the session user's notified rows) and the sign-in-protected page route `/apps/legal_hold/notice/{custodianId}` in `apps/legal_hold/appinfo/routes.php` and `apps/legal_hold/lib/Controller/PageController.php`
- [X] T069 [P] [US3] Create the notice page `apps/legal_hold/src/notice.ts` and `apps/legal_hold/src/views/Notice.vue` (shows the notice as text; acknowledging is an explicit POST)
- [X] T070 [US3] Show notice state per custodian (sent, channels that failed, acknowledged with time) and the notice text field of the case in `apps/legal_hold/src/components/CaseCustodians.vue`
- [X] T071 [US3] Run the silent-hold review of quickstart scenario 3 on a live instance and record the outcome, including the marker side effects of R7, in `specs/001-legal-hold-ediscovery/quickstart.md`; if the marker leaks, restrict `apps/legal_hold/lib/Hold/MarkerService.php` to notified-only accounts as R7 describes

**Checkpoint**: All P1 stories work together: the first demonstrable increment (slices 1 to 4)

---

## Phase 6: User Story 4 - Search across the custodians of a case (Priority: P2)

**Goal**: One background search over all or selected custodians and the installed sources produces a stored result set with stable item references. Slice 6.

**Independent Test**: In a case with three custodians, search *Files* and *Calendar* with a date range and a term; rows of exactly these custodians appear grouped by custodian, each with an item reference (quickstart scenario 4).

### Tests for User Story 4 ⚠️

- [X] T072 [P] [US4] Unit tests in `apps/legal_hold/tests/Item/ItemRefTest.php`: split at the first two separators only, item IDs with `:`, `/`, `@` and spaces, trimming, maximum length, unknown source, unparsable input (`data-model.md` `ItemReference`, `contracts/item-reference.md`)
- [X] T073 [P] [US4] Unit tests in `apps/legal_hold/tests/Search/SearchFilterBuilderTest.php`: only properties declared searchable by every chosen source, operator valid for the property type, nested `and`/`or`/`not`, unknown field rejected, content search not offered without full-text search
- [X] T074 [P] [US4] Tests in `apps/legal_hold/tests/Search/SearchRunnerTest.php` and `apps/legal_hold/tests/BackgroundJob/RunSearchJobTest.php` with fake providers: one custodian at a time, paging, cursor re-queue, `AccountUnavailableException` and `SearchTruncatedException` mark only that custodian `incomplete`, scope intersected with active custodians at run time, removed custodian `skipped`, unavailable source, re-run replaces rows when the new run has finished writing, job stops on a closed case or when the creator left the team
- [X] T075 [P] [US4] Controller tests in `apps/legal_hold/tests/Controller/SearchControllerTest.php` (400 for an invalid filter, custodians of other cases ignored, stored rows readable on a closed case) and search rows in `apps/legal_hold/tests/Access/RouteMatrixTest.php`

### Implementation for User Story 4

- [X] T076 [US4] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225120200.php` with `legal_hold_searches` (`data-model.md` `Search.id`, `Search.case_id`, `Search.name`, `Search.scope_all`, `Search.sources`, `Search.filter`, `Search.status`, `Search.created_by`, `Search.created_at`, `Search.started_at`, `Search.finished_at`, `Search.row_count`, `Search.run_cursor`), `legal_hold_search_cust` (`data-model.md` `SearchCustodian.id`, `SearchCustodian.search_id`, `SearchCustodian.user_id`, `SearchCustodian.selected`, `SearchCustodian.state`, `SearchCustodian.reason`) and `legal_hold_result_rows` (`data-model.md` `ResultRow.id`, `ResultRow.search_id`, `ResultRow.case_id`, `ResultRow.item_ref`, `ResultRow.item_ref_hash`, `ResultRow.user_id`, `ResultRow.source`, `ResultRow.title`, `ResultRow.properties`), with their indexes and unique keys
- [X] T077 [P] [US4] Create `apps/legal_hold/lib/Db/Search.php`, `apps/legal_hold/lib/Db/SearchMapper.php` and the enum `apps/legal_hold/lib/Db/SearchStatus.php` for `data-model.md` `Search.status`
- [X] T078 [P] [US4] Create `apps/legal_hold/lib/Db/SearchCustodian.php`, `apps/legal_hold/lib/Db/SearchCustodianMapper.php` and the enum `apps/legal_hold/lib/Db/SearchCustodianState.php` for `data-model.md` `SearchCustodian.state`
- [X] T079 [P] [US4] Create `apps/legal_hold/lib/Db/ResultRow.php` and `apps/legal_hold/lib/Db/ResultRowMapper.php` (batch insert, cursor-paged read by search and custodian, replace rows of a search, delete by search; `data-model.md` `ResultRow.item_ref_hash` computed from `ResultRow.item_ref`)
- [X] T080 [P] [US4] Implement the value object `apps/legal_hold/lib/Item/ItemRef.php` (`parse()`, `__toString()`, `hash()`) per `data-model.md` `ItemReference`
- [X] T081 [US4] Implement `apps/legal_hold/lib/Search/SearchFilterBuilder.php`: validates the JSON filter tree of `contracts/api.md` against the providers' declared searchable properties and builds `ISearchOperator` objects (R9)
- [X] T082 [US4] Implement `apps/legal_hold/lib/Search/SearchService.php`: sources with searchable and listed properties from `IAccountScopedSearchProviderRegistry`, create (stores scope in `SearchCustodian.selected`), re-run, delete, with case log entries
- [X] T083 [US4] Implement `apps/legal_hold/lib/Search/SearchRunner.php` and `apps/legal_hold/lib/BackgroundJob/RunSearchJob.php`: per custodian and provider, page size 500, batch writes, time budget with `data-model.md` `Search.run_cursor`, neutral reasons in `SearchCustodian.reason`, authorisation re-check of creator and case state (R9, R14)
- [X] T084 [US4] Implement `apps/legal_hold/lib/Controller/SearchController.php` with the routes of "Searches and result sets" in `contracts/api.md`
- [X] T085 [P] [US4] Create `apps/legal_hold/src/store/searches.ts`, `apps/legal_hold/src/components/CaseSearches.vue` and `apps/legal_hold/src/components/SearchBuilder.vue` (custodian scope, sources, filter conditions from the declared properties) and add the tab to `apps/legal_hold/src/views/CaseDetail.vue`
- [X] T086 [US4] Create `apps/legal_hold/src/views/ResultSet.vue` (rows grouped by custodian with item reference, source, properties and owner, incomplete and skipped custodians with reason, re-run and delete) and its route in `apps/legal_hold/src/router/index.ts`
- [X] T087 [US4] Extend `apps/legal_hold/lib/ResponseDefinitions.php` and regenerate `apps/legal_hold/openapi.json` for the search routes

**Checkpoint**: Searches run in the background and result sets stay on the case

---

## Phase 7: User Story 5 - Review items in place (Priority: P2)

**Goal**: A case member opens an item by reference, sees preview, properties, versions, preserved copies and review tags, tags it and downloads it; references to accounts that are not custodians of the case are refused like missing items. Slice 7.

**Independent Test**: Open, tag and download an item by reference as a member; the same reference in another case, and a reference to a non-custodian, both return the uniform not-found and are logged (quickstart scenario 5).

### Tests for User Story 5 ⚠️

- [X] T088 [P] [US5] Tests in `apps/legal_hold/tests/Item/ItemRefResolverTest.php`: resolves only for an active custodian of this case, released custodian, custodian of another case, non-custodian and missing item give the identical result, account-related refusals write `item.refused`, states `live`, `deleted`, `preserved`, `gone` in that lookup order, reference not in any result set resolves, calendar item ID containing `:`
- [X] T089 [P] [US5] Tests in `apps/legal_hold/tests/Item/FilesItemAccessorTest.php`: reading, preview and version listing leave the custodian's file ETag, mtime, activity and sharing untouched (FR-028); `preserved` parameter must belong to the account in the reference
- [X] T090 [P] [US5] Controller tests in `apps/legal_hold/tests/Controller/ItemControllerTest.php`, `apps/legal_hold/tests/Controller/TagControllerTest.php` and `apps/legal_hold/tests/Controller/DownloadControllerTest.php`: observer admin gets 403 until member, closed case 403 `case_closed`, download headers (`attachment`, `nosniff`, restrictive CSP), tags visible only within the case, built-in tags not deletable, open and download logged; add the rows to `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T091 [P] [US5] Playwright flow in `tests/playwright/e2e/legal_hold/item-review.spec.ts`: open from a result row and from a pasted reference, tag, download, refused reference looks like a missing item

### Implementation for User Story 5

- [X] T092 [US5] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225120300.php` with `legal_hold_review_tags` (`data-model.md` `ReviewTag.id`, `ReviewTag.case_id`, `ReviewTag.name`, `ReviewTag.builtin`) and `legal_hold_item_tags` (`data-model.md` `ItemTag.id`, `ItemTag.case_id`, `ItemTag.tag_id`, `ItemTag.item_ref`, `ItemTag.item_ref_hash`, `ItemTag.set_by`, `ItemTag.set_at`), with unique keys and index, creating the three built-in tags for existing cases
- [X] T093 [P] [US5] Create `apps/legal_hold/lib/Db/ReviewTag.php`, `apps/legal_hold/lib/Db/ReviewTagMapper.php`, `apps/legal_hold/lib/Db/ItemTag.php` and `apps/legal_hold/lib/Db/ItemTagMapper.php` (tags by case and `data-model.md` `ItemTag.item_ref_hash`, bulk lookup for a page of result rows)
- [X] T094 [P] [US5] Implement `apps/legal_hold/lib/Item/ResolvedItem.php` (reference, state, properties, content source) and `apps/legal_hold/lib/Item/FilesItemAccessor.php` (read-only access through `IRootFolder`, `IPreview`, `IVersionManager`, lookup in the custodian's *Deleted files*, latest preserved copy by file ID) (R10)
- [X] T095 [US5] Implement `apps/legal_hold/lib/Item/ItemRefResolver.php`: `resolve(CaseContext, string $ref)` as the single entry to custodian data, applying the "Resolution rule" of `contracts/item-reference.md` on every call and returning one uniform not-found for every failure (R8)
- [X] T096 [US5] Implement `apps/legal_hold/lib/Service/ReviewTagService.php` (built-in tags created with the case, custom tags per case, set and remove by case and reference after resolving it, case log entries) and call it from `create()` in `apps/legal_hold/lib/Service/CaseService.php`
- [X] T097 [US5] Implement `apps/legal_hold/lib/Controller/ItemController.php` (`GET /cases/{caseId}/item`, `GET …/item/versions`) and `apps/legal_hold/lib/Controller/TagController.php` (item tags and case tags) per "Items" in `contracts/api.md`, logging `item.opened`
- [X] T098 [US5] Implement `apps/legal_hold/lib/Controller/DownloadController.php` with the binary routes `item/preview` and `item/download` in `apps/legal_hold/appinfo/routes.php` (original, version or preserved copy; `Content-Disposition: attachment`, `nosniff`, restrictive CSP; logs `item.downloaded`) (R10)
- [X] T099 [US5] Return review tags with result rows in `apps/legal_hold/lib/Controller/SearchController.php` and keep them across re-runs and deleted result sets (US4 scenario 5)
- [X] T100 [US5] Create `apps/legal_hold/src/views/ItemViewer.vue` (preview image, properties as text, versions and preserved copies, sharing, tags, download, "deleted" and "no longer available" states) with the route `/cases/:caseId/items/:itemRef` (percent-encoded reference) in `apps/legal_hold/src/router/index.ts`, and add tagging and item links to `apps/legal_hold/src/views/ResultSet.vue`
- [X] T101 [US5] Extend `apps/legal_hold/lib/ResponseDefinitions.php` and regenerate `apps/legal_hold/openapi.json` for the item and tag routes

**Checkpoint**: Items open in place under the per-case custodian check, and every access is in the case log

---

## Phase 8: User Story 6 - Export items with a load file (Priority: P2)

**Goal**: Export the items of a result set, optionally by review tag, or a list of references, as a ZIP with natives, `loadfile.csv` and `caselog.csv`. Slice 8.

**Independent Test**: Tag items *Responsive*, export by that tag, download; every native is under its custodian folder, the load file lists every item with the specified columns and each checksum matches (quickstart scenario 6).

### Tests for User Story 6 ⚠️

- [X] T102 [P] [US6] Unit tests in `apps/legal_hold/tests/Export/PackagePathTest.php` (traversal segments, absolute and drive-prefixed names, control characters, custodian folder from unusual user IDs, collision suffixes) and `apps/legal_hold/tests/Export/CsvWriterTest.php` (RFC 4180 quoting, BOM, CRLF, formula prefix for every trigger character, reversal recovers the value), per `contracts/export-package.md`
- [X] T103 [P] [US6] Unit tests in `apps/legal_hold/tests/Export/RefListParserTest.php`: per-line outcome `ok`, `invalid`, `duplicate`, blank lines ignored, more than 50,000 non-empty lines refused before anything is stored
- [X] T104 [P] [US6] Tests in `apps/legal_hold/tests/Export/ExportServiceTest.php` and `apps/legal_hold/tests/BackgroundJob/BuildExportJobTest.php`: export from a search with and without tag filter, references resolved again at build time (custodian released in between becomes `unavailable`, same as non-existent), deleted item exported from its preserved copy and marked, `gone` item listed as not exported, ZIP entries match load-file size and SHA-256, `caselog.csv` present, job stops on a closed case or when the creator left the team, `data-model.md` `Export.expires_at` set from `AppConfig.export_retention_days`
- [X] T105 [P] [US6] Tests in `apps/legal_hold/tests/BackgroundJob/ExpireExportsJobTest.php` and `apps/legal_hold/tests/Controller/ExportControllerTest.php` (expired export 404 and package removed, download by outsider 404, download allowed on a closed case, report per line) and export rows in `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T106 [P] [US6] Playwright flow in `tests/playwright/e2e/legal_hold/export.spec.ts`: export by tag, **Export selected** with a pasted list, report, download

### Implementation for User Story 6

- [X] T107 [US6] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225120400.php` with `legal_hold_exports` (`data-model.md` `Export.id`, `Export.case_id`, `Export.origin`, `Export.search_id`, `Export.tag_id`, `Export.status`, `Export.item_count`, `Export.size`, `Export.sha256`, `Export.created_by`, `Export.created_at`, `Export.finished_at`, `Export.expires_at`, `Export.error`) and `legal_hold_export_items` (`data-model.md` `ExportItem.id`, `ExportItem.export_id`, `ExportItem.line_no`, `ExportItem.item_ref`, `ExportItem.state`, `ExportItem.reason`, `ExportItem.package_path`, `ExportItem.size`, `ExportItem.sha256`, `ExportItem.from_preserved`), with the index
- [X] T108 [P] [US6] Create `apps/legal_hold/lib/Db/Export.php`, `apps/legal_hold/lib/Db/ExportMapper.php`, `apps/legal_hold/lib/Db/ExportItem.php`, `apps/legal_hold/lib/Db/ExportItemMapper.php` and the enums `apps/legal_hold/lib/Db/ExportStatus.php` (`data-model.md` `Export.status`), `apps/legal_hold/lib/Db/ExportOrigin.php` (`data-model.md` `Export.origin`) and `apps/legal_hold/lib/Db/ExportItemState.php` (`data-model.md` `ExportItem.state`)
- [X] T109 [P] [US6] Implement `apps/legal_hold/lib/Export/PackagePath.php` (custodian folder, segment normalisation, `_calendar/` and `_contacts/` names, collision suffix) per "Paths inside the package" of `contracts/export-package.md`
- [X] T110 [P] [US6] Implement `apps/legal_hold/lib/Export/CsvWriter.php` per "Formula-safe values" and the CSV conventions of `contracts/export-package.md`
- [X] T111 [P] [US6] Implement `apps/legal_hold/lib/Export/RefListParser.php` (text or list input, per-line outcome, 50,000 limit from the "Rules" under Export in data-model.md)
- [X] T112 [US6] Implement `apps/legal_hold/lib/Export/PackageWriter.php`: streams natives into a `ZipStreamer` archive in `appdata_<instanceid>/legal_hold/exports/<caseId>/<exportId>.zip` while hashing, `.ics` and `.vcf` for calendar and contact items, then writes `loadfile.csv` and `caselog.csv` with the columns of `contracts/export-package.md` (R14)
- [X] T113 [US6] Implement `apps/legal_hold/lib/Export/ExportService.php` (create from search with optional tag or from references, storing one `ExportItem` per requested line, case log and audit entries, availability check against `data-model.md` `Export.expires_at` and `Export.status`) and `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php` (resolves every reference through `ItemRefResolver` at build time, re-checks creator and case state, records outcome per item and the package hash in `data-model.md` `Export.sha256`)
- [X] T114 [P] [US6] Implement `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php` (nightly; deletes expired packages and sets `data-model.md` `Export.status` to `expired`), registered in `apps/legal_hold/appinfo/info.xml`
- [X] T115 [US6] Implement `apps/legal_hold/lib/Controller/ExportController.php` (routes of "Exports" in `contracts/api.md`, 400 stating the limit) and the export download route in `apps/legal_hold/lib/Controller/DownloadController.php` and `apps/legal_hold/appinfo/routes.php` (logs `export.downloaded`)
- [X] T116 [US6] Create `apps/legal_hold/src/components/CaseExports.vue`, `apps/legal_hold/src/components/ExportSelectedDialog.vue` (ticked rows or pasted list) and `apps/legal_hold/src/components/ExportReport.vue`, add "Export" with tag filter to `apps/legal_hold/src/views/ResultSet.vue` and the tab to `apps/legal_hold/src/views/CaseDetail.vue`
- [X] T117 [US6] Extend `apps/legal_hold/lib/ResponseDefinitions.php` and regenerate `apps/legal_hold/openapi.json` for the export routes

**Checkpoint**: Downloadable exports with verifiable load files

---

## Phase 9: User Story 8 - Close a case and release its holds (Priority: P2)

**Goal**: The owner closes a case; its custodians are released, the case becomes a read-only record, and a closed case can be deleted. Slice 9.

**Independent Test**: Close a case with two custodians, one also held by another open case; only the other is released and purged, the case cannot be changed and its log stays readable (quickstart scenario 8).

### Tests for User Story 8 ⚠️

- [X] T118 [P] [US8] Database-backed tests in `apps/legal_hold/tests/Service/CaseCloseTest.php`: status change and release of all custodians in one transaction, account in another open case stays held, notified custodians get the end-of-hold notice and silent ones nothing, log and audit entries, no reopening
- [X] T119 [P] [US8] Tests in `apps/legal_hold/tests/Access/ClosedCaseTest.php`: every content and change route refused on a closed case (custodians, searches, re-run, tags, new exports, items), stored data readable (details, team, custodian history, rows, tags, log, unexpired export download); add closed-case columns to `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T120 [P] [US8] Tests in `apps/legal_hold/tests/Service/CaseDeleteTest.php`: open case not deletable, deletion removes all rows keyed by the case and the export packages, the deletion stays in the audit log, member cannot delete

### Implementation for User Story 8

- [X] T121 [US8] Implement `close()` in `apps/legal_hold/lib/Service/CaseService.php`: sets `data-model.md` `Case.status` and `Case.closed_at` and releases every custodian row in the same transaction, then sends release notices through `NoticeService` after commit (FR-052)
- [X] T122 [US8] Implement `delete()` in `apps/legal_hold/lib/Service/CaseService.php`: closed cases only; removes members, custodian rows, searches, result rows, tags, exports with their packages and the log; audit entry (FR-053)
- [X] T123 [US8] Add `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}` (owner or admin) to `apps/legal_hold/lib/Controller/CaseController.php` and regenerate `apps/legal_hold/openapi.json`
- [X] T124 [US8] Add close and delete with confirmation, and the read-only state of all tabs, to `apps/legal_hold/src/views/CaseDetail.vue` and its tab components in `apps/legal_hold/src/components/`

**Checkpoint**: The full P1 and P2 flow from opening to closing a case works

---

## Phase 10: User Story 7 - Deliver an export to the review platform (Priority: P3)

**Goal**: Destinations per case, a connection test and background delivery, with no request to internal addresses unless an instance admin approved that exact origin. Slices 10 and 11.

**Independent Test**: Deliver an export to a test WebDAV server and see the status on the export; a destination at an unapproved internal address causes no request at all (quickstart scenario 7).

### Tests for User Story 7 ⚠️

- [X] T125 [P] [US7] Unit tests in `apps/legal_hold/tests/Delivery/EgressGuardTest.php` covering the decision table of `contracts/destination-egress.md`: every internal address class including IPv4-mapped forms, the metadata address and the instance's own hosts, names resolving to any internal address, `http` refused, approved origin exact on scheme, host and port, removed approval, `allow_local_remote_servers` ignored
- [X] T126 [P] [US7] Tests in `apps/legal_hold/tests/Delivery/GuardedClientTest.php` (no automatic redirects, at most 3 followed, each hop checked, credentials only to the configured origin, refused request never sent and returns the fixed message) and `apps/legal_hold/tests/Delivery/ResponseMessageTest.php` (4 KB limit, invalid bytes and control characters removed)
- [X] T127 [P] [US7] Tests in `apps/legal_hold/tests/Controller/DestinationControllerTest.php`: credentials never returned (`hasCredentials` only), changed endpoint clears them and blocks use, on-premises flag refused without approval, destination usable only within its case, no credentials in case log, audit log or exceptions; add the rows to `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T128 [P] [US7] Tests in `apps/legal_hold/tests/BackgroundJob/DeliverExportJobTest.php` and adapter tests in `apps/legal_hold/tests/Delivery/AdaptersTest.php`: retry schedule until 24 hours after `data-model.md` `Delivery.first_attempt_at`, deleted destination or expired export ends as `failed` with reason, address re-validated on every attempt, manual retry of failed deliveries only, export and destination of the same case
- [X] T129 [P] [US7] Tests in `apps/legal_hold/tests/Controller/SettingsControllerTest.php` for the approved-address endpoints: instance admin only, a delegated manager is refused and cannot write `data-model.md` `AppConfig.approved_onprem_addresses` through the app config API

### Implementation for User Story 7

- [X] T130 [US7] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225120500.php` with `legal_hold_destinations` (`data-model.md` `Destination.id`, `Destination.case_id`, `Destination.type`, `Destination.name`, `Destination.endpoint`, `Destination.options`, `Destination.credentials`, `Destination.on_premises`, `Destination.created_by`, `Destination.created_at`, `Destination.updated_at`) and `legal_hold_deliveries` (`data-model.md` `Delivery.id`, `Delivery.case_id`, `Delivery.export_id`, `Delivery.destination_id`, `Delivery.status`, `Delivery.attempts`, `Delivery.first_attempt_at`, `Delivery.last_attempt_at`, `Delivery.next_attempt_at`, `Delivery.last_status`, `Delivery.last_message`, `Delivery.started_by`, `Delivery.created_at`), with both indexes
- [X] T131 [P] [US7] Create `apps/legal_hold/lib/Db/Destination.php`, `apps/legal_hold/lib/Db/DestinationMapper.php`, `apps/legal_hold/lib/Db/Delivery.php`, `apps/legal_hold/lib/Db/DeliveryMapper.php` and the enums `apps/legal_hold/lib/Db/DestinationType.php` (`data-model.md` `Destination.type`) and `apps/legal_hold/lib/Db/DeliveryStatus.php` (`data-model.md` `Delivery.status`); `Destination.credentials` is never part of any serialised output
- [X] T132 [P] [US7] Implement `apps/legal_hold/lib/Delivery/ApprovedAddresses.php` (reads and writes `data-model.md` `AppConfig.approved_onprem_addresses`, origin normalisation and exact comparison) and the instance-admin-only endpoints `GET`, `POST`, `DELETE /settings/approved-addresses` in `apps/legal_hold/lib/Controller/SettingsController.php`
- [X] T133 [US7] Implement `apps/legal_hold/lib/Delivery/EgressGuard.php`: own address classification and the decision table of `contracts/destination-egress.md`, connection pinned to the checked address (R13)
- [X] T134 [US7] Implement `apps/legal_hold/lib/Delivery/GuardedClient.php` on `IClientService` (core protection on, `allow_local_address` only for an approved on-premises origin, manual redirects with per-hop check, credentials only to the endpoint's origin) and `apps/legal_hold/lib/Delivery/ResponseMessage.php` (`data-model.md` `Delivery.last_message` limit and plain-text conversion)
- [X] T135 [P] [US7] Create `apps/legal_hold/lib/Delivery/IDestinationAdapter.php` (`test()`, `deliver()`) and implement `apps/legal_hold/lib/Delivery/WebDavAdapter.php` (authenticated `PROPFIND`, chunk-free `PUT`)
- [X] T136 [P] [US7] Implement `apps/legal_hold/lib/Delivery/S3Adapter.php` with the vendored AWS SDK and a custom HTTP handler that routes every request through `GuardedClient`, path-style addressing, multipart upload; verify region redirects go through the guard (R13 Confirm a)
- [X] T137 [US7] Implement `apps/legal_hold/lib/Controller/DestinationController.php` (routes of "Destinations and deliveries" in `contracts/api.md`; credentials encrypted with `ICrypto` into `data-model.md` `Destination.credentials` and cleared when `Destination.endpoint` changes; `Destination.on_premises` only for an approved origin; `#[UserRateLimit]` on changes and test; log and audit entries without secrets)
- [X] T138 [US7] Implement `apps/legal_hold/lib/Controller/DeliveryController.php` (start and retry) and `apps/legal_hold/lib/BackgroundJob/DeliverExportJob.php` (re-queue with the schedule of `contracts/destination-egress.md` using `data-model.md` `Delivery.next_attempt_at` and `Delivery.attempts`, re-validation per attempt, case log and audit entries)
- [X] T139 [US7] Remove destinations and deliveries in `delete()` of `apps/legal_hold/lib/Service/CaseService.php` and refuse destination changes, tests and deliveries on closed cases; extend `apps/legal_hold/tests/Service/CaseDeleteTest.php`
- [X] T140 [US7] Create `apps/legal_hold/src/components/CaseDestinations.vue` (add, edit with credential re-entry after an endpoint change, on-premises flag, test connection result as text) and add **Deliver**, status, attempts and last message to `apps/legal_hold/src/components/CaseExports.vue`
- [X] T141 [US7] Create `apps/legal_hold/lib/Settings/Admin.php` (not delegable) with the approved on-premises addresses list in `apps/legal_hold/src/settings.ts` and `apps/legal_hold/src/views/AdminSettings.vue`, registered in `apps/legal_hold/appinfo/info.xml`
- [ ] T142 [US7] Implement `apps/legal_hold/lib/Delivery/RelativityAdapter.php` (bearer token, behind `IDestinationAdapter`) once the design partner's API details are available, with tests in `apps/legal_hold/tests/Delivery/RelativityAdapterTest.php`; until then keep the type hidden in `apps/legal_hold/lib/Controller/DestinationController.php` (slice 11, R13 Confirm b)
- [X] T143 [US7] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json`, and run the egress scenarios of quickstart scenario 7 on a live instance, recording the outcome in `specs/001-legal-hold-ediscovery/quickstart.md`

**Checkpoint**: Exports are delivered without manual transfer, and SC-009 holds

---

## Phase 11: User Story 9 - Configure and oversee the feature (Priority: P3)

**Goal**: Admins and delegated managers set defaults; admins see preservation usage; server administrators list cases, custodians and held accounts with `occ`. Slice 5 (can be delivered any time after Phase 3; the usage listing needs Phase 4).

**Independent Test**: Assign the settings section to a group; its members can open cases and change the four settings, new cases and notices use them, and the three `occ` listings work (quickstart scenario 9).

### Tests for User Story 9 ⚠️

- [X] T144 [P] [US9] Tests in `apps/legal_hold/tests/Controller/SettingsControllerTest.php`: manager can read and write the four settings with validation, non-manager refused, preservation usage for instance admins only; add the settings rows to `apps/legal_hold/tests/Access/RouteMatrixTest.php`
- [X] T145 [P] [US9] Command tests in `apps/legal_hold/tests/Command/CasesTest.php`, `apps/legal_hold/tests/Command/CustodiansTest.php` and `apps/legal_hold/tests/Command/HeldAccountsTest.php`: columns, `--status`, output formats and exit codes of `contracts/occ-commands.md`
- [X] T146 [P] [US9] Tests in `apps/legal_hold/tests/SetupChecks/SetupChecksTest.php` and a defaults test in `apps/legal_hold/tests/Service/DefaultsTest.php` (changed default hold type, notice template, reminder intervals and export retention apply to the next case, notice, reminder and export)

### Implementation for User Story 9

- [X] T147 [US9] Implement `GET /settings`, `PUT /settings` (manager; validates `data-model.md` `AppConfig.default_hold_type`, `AppConfig.notice_template`, `AppConfig.reminder_unacknowledged_days`, `AppConfig.reminder_acknowledged_days`, `AppConfig.export_retention_days`) and `GET /settings/preservation-usage` (instance admin) in `apps/legal_hold/lib/Controller/SettingsController.php`
- [X] T148 [US9] Complete the delegated form of `apps/legal_hold/lib/Settings/Manager.php` with `apps/legal_hold/src/views/ManagerSettings.vue`, and add the per-account preservation usage to `apps/legal_hold/src/views/AdminSettings.vue` and `apps/legal_hold/lib/Settings/Admin.php` (created here if Phase 10 has not been done)
- [X] T149 [P] [US9] Implement `apps/legal_hold/lib/Command/Cases.php`, `apps/legal_hold/lib/Command/Custodians.php` and `apps/legal_hold/lib/Command/HeldAccounts.php` per `contracts/occ-commands.md` and register them in `apps/legal_hold/appinfo/info.xml`
- [X] T150 [P] [US9] Implement `apps/legal_hold/lib/SetupChecks/EncryptionMode.php` (per-user-key encryption unsupported, R5) and `apps/legal_hold/lib/SetupChecks/NotificationsApp.php`, registered in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T151 [US9] Regenerate `apps/legal_hold/openapi.json` for the settings routes and verify on a live instance that `occ user:delete` and the LDAP cleanup report the refusal for a held account (R6 Confirm), noting the result in `specs/001-legal-hold-ediscovery/quickstart.md`

**Checkpoint**: All user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Requirements and checks that span stories

- [X] T152 [P] Implement `apps/legal_hold/lib/Service/MetricsService.php` with `aggregates()` returning only the six aggregate numbers of FR-059, and tests in `apps/legal_hold/tests/Service/MetricsServiceTest.php` asserting that no case name, matter number or account identifier is contained (R17, slice 11)
- [X] T153 [P] Vitest tests for front-end logic in `apps/legal_hold/src/services/api.spec.ts` and `apps/legal_hold/src/store/cases.spec.ts` (reference encoding in links and parameters, filter tree building, role-dependent actions)
- [X] T154 [P] Completeness test in `apps/legal_hold/tests/Audit/LoggedActionsTest.php`: every action of FR-057 produces a case log entry with actor, time and subject, and every action of FR-058 an audit event
- [X] T155 Benchmark delete and overwrite throughput with the app enabled and no holds (SC-013) and a search over 10 custodians with 100,000 files each (SC-006), and record method and numbers in `specs/001-legal-hold-ediscovery/quickstart.md` (R2 Confirm, R9)
- [X] T156 Run `composer run psalm`, `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `npm run lint` and the SPDX header check over `apps/legal_hold/` and the touched core files, and fix what they report
- [X] T157 Run all scenarios of `specs/001-legal-hold-ediscovery/quickstart.md` on a live instance with SQLite and PostgreSQL, including the automated checks listed there

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: the core tasks T029 to T034 depend on nothing and can start at once; the app tasks depend on US1 and on the core tasks
- **US3 (Phase 5)**: depends on US2
- **US4 (Phase 6)**: depends on US2
- **US5 (Phase 7)**: depends on US4 (`ItemRef`, result rows) and US2 (preserved copies)
- **US6 (Phase 8)**: depends on US5
- **US8 (Phase 9)**: depends on US3 (release notices) and US6 (packages removed on delete)
- **US7 (Phase 10)**: depends on US6; T142 depends on external API details
- **US9 (Phase 11)**: depends on US1; the usage listing and `held-accounts` depend on US2
- **Polish (Phase 12)**: depends on the stories it covers

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3 ───────────────┐
                            │       └→ US4 → US5 → US6 ─┬→ US8
                            │                           └→ US7
                            └→ US9 (usage and held-accounts after US2)
core tasks T029–T034 ───────→ US2
```

The stories are layered rather than independent: a case is needed for a hold, a hold for a search, a result or reference for review, review for export. Each story is still testable on its own once the ones before it are in place.

### Within Each User Story

- Tests first; they must fail before the implementation
- Migration, then entities and mappers, then services, then controllers, then the front end
- Access checks before the operation they guard, on the server
- After every new PHP file: `build/autoloaderchecker.sh`; after every controller change: regenerate `apps/legal_hold/openapi.json`

### Parallel Opportunities

- Phase 2: T007 to T010 and T013 to T015 in parallel after T006; T017 and T018 alongside
- US2: all core tasks T029, T031 to T034 in parallel (T031 after T030); test tasks T035 to T040 in parallel; T042, T043, T047, T051, T052 in parallel
- In every story, the tasks marked [P] in the test block run in parallel, as do entity tasks and the pure helper classes (`PackagePath`, `CsvWriter`, `RefListParser`, adapters)
- After US2, US3 and US4 can be worked on by different people; after US6, US7 and US8; US9 at any time after US1

---

## Parallel Example: User Story 2

```bash
# Core changes (slice 1), independent of the app:
Task: "T029 Change the encryption wrapper priority in lib/private/Encryption/Manager.php"
Task: "T032 Add lib/public/Files/Events/BeforeAccountDataExpiredEvent.php"

# Then, once T032 is in:
Task: "T033 Dispatch the event in apps/files_trashbin/lib/Trashbin.php and ExpireTrash.php"
Task: "T034 Dispatch the event in apps/files_versions/lib/Storage.php and ExpireVersions.php"

# App tests written together before the implementation:
Task: "T035 HoldRegistryTest and HoldServiceTest in apps/legal_hold/tests/Hold/"
Task: "T036 HoldStorageWrapperTest in apps/legal_hold/tests/Preservation/"
Task: "T038 PurgeReleasedJobTest and ListenersTest"

# Entities after the migration T041:
Task: "T042 Custodian entity and mapper in apps/legal_hold/lib/Db/"
Task: "T043 PreservedCopy entity and mapper in apps/legal_hold/lib/Db/"
```

## Parallel Example: User Story 6

```bash
Task: "T109 PackagePath in apps/legal_hold/lib/Export/PackagePath.php"
Task: "T110 CsvWriter in apps/legal_hold/lib/Export/CsvWriter.php"
Task: "T111 RefListParser in apps/legal_hold/lib/Export/RefListParser.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1
4. **Stop and validate**: quickstart scenario 1 and the access matrix
5. Submit as slice 2

US1 alone delivers the access boundary but no hold. The first increment worth demonstrating to legal teams is US1 to US3 (slices 1 to 4, all P1 stories).

### Incremental Delivery

One pull request per slice of plan.md, each with its tests and leaving the instance working:

1. Slice 1: T029 to T034 (core)
2. Slice 2: Phases 1 to 3
3. Slice 3: rest of Phase 4
4. Slice 4: Phase 5 → demonstrable P1 increment
5. Slice 5: Phase 11 (may be moved up to here, as plan.md orders it)
6. Slices 6 to 8: Phases 6, 7, 8
7. Slice 9: Phase 9
8. Slice 10: Phase 10 without T142
9. Slice 11: T142 and T152

A slice that grows past roughly 1,500 changed lines is split again before it is submitted.

### Parallel Team Strategy

1. Everyone: Setup and Foundational; one person takes the core tasks T029 to T034 in parallel
2. After US2: one person on US3, one on US4 → US5 → US6, one on US9
3. After US6: US7 and US8 in parallel

---

## Notes

- [P] tasks have their main files to themselves and do not depend on unfinished tasks. Several of them also add a registration line or a matrix row to a shared file (`apps/legal_hold/lib/AppInfo/Application.php`, `apps/legal_hold/appinfo/info.xml`, `apps/legal_hold/appinfo/routes.php`, `apps/legal_hold/lib/ResponseDefinitions.php`, `apps/legal_hold/openapi.json`, `apps/legal_hold/tests/Access/RouteMatrixTest.php`); make those small edits one after the other when working in parallel.
- Every new file carries the SPDX header (AGPL-3.0-or-later). Commits use Conventional Commits with scope `legal_hold` (or the touched core component) and the `Assisted-by` trailer; the agent adds no `Signed-off-by`.
- Runtime behaviour of each slice is validated on a live instance with the matching quickstart scenario before it is submitted; the contributor repeats that validation themselves.
- Before the first slice is submitted, the contributor should open a ticket to agree on R3, R4 and R13 with the server maintainers, as R19 recommends.

### Decisions taken while generating the tasks

Nobody was available for questions; these choices were made here and can be revised.

- **Tests are included**, because plan.md and the repository rules require them, although the specification does not ask for TDD by name.
- **Phase order follows priority** (US8 before US7 and US9). plan.md delivers the settings slice (US9) earlier; this is allowed by the dependencies and noted under "Incremental Delivery".
- **The delegated settings class is foundational** (T011), not part of US9, because "eDiscovery manager" (FR-002) is defined by it and US1 cannot be tested without it. Its form and the settings API stay in US9.
- **The approved on-premises address list and its admin page are part of US7** (T132, T141), since US7 scenario 6 cannot be shown without them; US9 adds the remaining settings and the usage listing.
- **Release notices on custodian removal are in US3** (T067), release on closing in US8 (T121), so that FR-029 holds as soon as notices exist.
- **Migrations are one per phase** that introduces tables, so that each slice migrates on its own.
- **Names not fixed by plan.md**: the entity class `LegalCase` (`case` is reserved in PHP), `ICrossStorageMoveVeto`, `ReviewTagService`, `ApprovedAddresses`, the enum classes in `Db/`, the listener and setup-check class names, and the Vue component names.
- **US2 scenario 2** is implemented in the reading of R3 (content is preserved and retrievable from the first second; the physical copy is made when something would destroy the trash item).
- **`MetricsService`** (FR-059) belongs to no user story and is in the final phase; sending the numbers is done by the telemetry app in its own repository (R17).
- **The Relativity adapter** (T142) waits for the design partner's API documentation; the type stays hidden until it is complete.

### Decisions taken while implementing

Nobody was available for questions; these choices were made during implementation and can be revised.

- **T142 stays open.** The Relativity adapter needs the design partner's API documentation, which is not available. The destination type is refused with `400` by `DestinationService` and is not offered in the interface.
- **T090**: the tests for the tag and download endpoints are in `apps/legal_hold/tests/Controller/ItemControllerTest.php`, since the three controllers share one fixture and the same access rules; there is no separate `TagControllerTest.php` or `DownloadControllerTest.php`.
- **T071**: the marker is kept away from accounts with a silent hold, and markers set earlier are removed when a hold of the account becomes silent. The outcome is recorded in quickstart.md.
- **T155, T157**: method, numbers and the limits of what was run are in the validation record of quickstart.md. The live scenarios were run in full on SQLite and in a condensed pass on PostgreSQL; the comparison of notifications and emails for silent holds and the LDAP cleanup could not be run on the available instance.
- **Core changes beyond plan.md**, found while testing: `OC\Files\Storage\Wrapper\Encryption::moveFromStorage()` announces a move to the wrappers of the source, so that content moved out of a held account is recorded as moved and not as deleted; `Common::isDirectMoveVetoed()` is public for that.
- **The hold storage wrapper is registered on `BeforeFileSystemSetupEvent`**, as the trash bin does, instead of at boot.
- **`HostResolver` falls back to the system resolver** when DNS has no record, so that on-premises platforms named in the server's hosts file can be reached; the addresses pass the same checks.
- **Empty maps in API answers** (`options`, `properties`, `propertyErrors`) are sent as empty JSON arrays, as PHP encodes them; the front end handles both forms.
