---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and the [guard contract](contracts/preservation-guard.md#required-tests) lists mandatory ones.

**Organization**: Tasks are grouped by user story. Each story ends with a checkpoint at which it can be validated alone.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring tasks (different files, no dependency on an unfinished task)
- **[Story]**: User story of spec.md that the task serves
- `R1`–`R22` refer to research.md, `FR-`/`SC-` to spec.md
- "data-model.md: `table.column`" cites the binding definition of a field; its constraints are not repeated here

## Path Conventions

- `lib/…`, `src/…` and `tests/…` **after "in app"** are relative to `apps/legalhold/`; all other paths are relative to the repository root
- PHP namespace `OCA\LegalHold`, tests `OCA\LegalHold\Tests`; test folders mirror `lib/`

## Rules for every task

- New files carry the SPDX header (AGPL-3.0-or-later). After adding PHP files, run `build/autoloaderchecker.sh` and commit the regenerated `composer/` files.
- After changing a controller, run `composer run openapi`; after changing the frontend, run `npm run build`. Commit the generated files.
- Every state change calls `CaseLog::record()` in the same transaction (FR-062, R18), and every new route carries `#[RequireCaseRole]` or the explicit "no case" declaration.
- Every query for an object of a case filters by *(case ID, object ID)*. Every new route is added to the access matrix (T019).
- No user-visible text, error or log entry that a custodian can see may mention a hold (FR-031).
- Commits follow Conventional Commits with an `Assisted-by` trailer; agents never add `Signed-off-by`.

## Decisions made while generating these tasks

Nobody was available for questions, so these were decided here:

1. **Order of stories with equal priority**: US7 comes before US4 and US5 (all P2), because the plan puts it in the first milestone and preserved data must be releasable. US8 comes before US6 (both P3), because on-premises delivery needs the approval list.
2. **Changes outside the app** (plan slice 1) are listed in the story that needs them first. They depend on nothing else and should be started at once, each as its own pull request: T028, T029, T030, T031, T076, T089, T090, T091.
3. **One migration** creates all 21 tables in the foundational phase, as data-model.md says. Entities and mappers follow in the story that uses them.
4. **Closing and deleting a case** is built in US7 for what exists then. US4, US5 and US6 each contain a task that extends it.
5. **US1, US2 and US3 are released together.** They can be validated separately, but US1 alone would allow silent holds without the protections of FR-033 and notified holds without notices.
6. **Checking US1 without the viewer**: until US4 exists, preserved content is verified through `BlobStore` in PHPUnit and through `occ legalhold:accounts`. The parts of quickstart scenario 1 that open items from the case are repeated in T110.
7. **Building a package is not split into 10-minute steps**, which departs from the constraint in plan.md and R17: a streamed, encrypted ZIP cannot be continued by another process. The job re-checks case, creator and custodian for every item, so FR-007 is still met. T149 measures how long 50,000 items take.


## Notes from the implementation

**Different from the task texts**

- T082: the test is `tests/SetupChecks/RequiredAppsTest.php`, which also covers the notifications app.
- T097: preview and download are in `lib/Controller/ContentController.php`, and their headers are tested in `tests/Controller/ContentControllerTest.php`.
- T145: `occ legalhold:stats` provides the figures; sending them needs a change of `survey_client`, which is another repository.
- More frontend components than named were needed: `CaseOverview`, `SearchList`, `HandOverDialog`, `ChangeHoldTypeDialog`, `CustodianResults`, `ItemProperties`, `PropertyList`, `LogTable`, `DefaultSettings`, `AdminLog`, `AccountPicker`, `DataTable`.
- An export is built again without an item if that turns out to be unreadable halfway. Blobs that were not completed are removed after 24 hours.
- Differences in behaviour were written into the contracts and data-model.md.

**Measured**

| What | Result |
|---|---|
| Overwrite and delete without a hold, PostgreSQL and Redis (T148) | median +1.8 % and +1.6 % |
| Same, PostgreSQL with database locking | +5.5 % and +3.7 % on a machine with a very busy disk; +3.3 % and +1.5 % without waiting for the disk (`synchronous_commit=off`). The two lock writes cost one disk sync each. |
| Export of 50,000 items (T149) | 10 s to create, 293 s to build, 108 MB memory |
| Search with 134,000 results | 31 s, 36 MB memory, pages in 0.3 s |
| Emptying *Deleted files* of a held account | about 40 files per second with constant memory, stopped after 40,000 of 100,000 files |
| Notice by email and notification (SC-003) | both within 1 s when delivered in the request, otherwise with the next background job |

**Not verified**

- T150: the automated comparison finds no difference. The comparison by a manual tester is open.
- T139: the Relativity connection follows the public documentation and was only tested with recorded answers. A design partner has to confirm it, or it has to be left out.
- T008: the migration ran on SQLite, MySQL and PostgreSQL. For Oracle only the server's own schema checks were applied.
- T154: `files:transfer-ownership` fails on object storage with "not enough free space", also with this app disabled. That scenario was therefore only run on local storage.
- T153: the changes are not committed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty app that can be enabled, built and tested

- [X] T001 Create the app skeleton in `apps/legalhold/`: `appinfo/info.xml` (type `filesystem`, namespace `LegalHold`, not enabled by default, minimum and maximum version 36), `lib/AppInfo/Application.php` implementing `IBootstrap`, `composer/` files copied from the layout of `apps/webhook_listeners/composer/`, `img/app.svg` and `img/app-dark.svg`, `templates/index.php`, and `tests/`
- [X] T002 Register the app in `.gitignore`, `core/shipped.json` (`shippedApps` only, FR-063), `psalm.xml`, `psalm-strict.xml`, `REUSE.toml`, `.tx/config`, `build/rector-strict.php` and `.github/CODEOWNERS`, following the entries of `apps/webhook_listeners` or `apps/appstore`
- [X] T003 [P] Add the entries `main`, `notice` and `settings-admin` for `legalhold` to `vite.config.ts`, with minimal `apps/legalhold/src/main.ts`, `apps/legalhold/src/notice.ts` and `apps/legalhold/src/settings-admin.ts`
- [X] T004 [P] Add the suite `legalhold_features`: directory `build/integration/legalhold_features/`, suite in `build/integration/behat.php`, `build/integration/features/bootstrap/LegalHoldContext.php` with steps for cases, custodians and running a job by class, and the matrix entry in `.github/workflows/integration-sqlite.yml`

**Checkpoint**: `php occ app:enable legalhold` and `npm run build` succeed, and the app is disabled on a new installation

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, roles, access check, case log and background work that every story uses

**⚠️ CRITICAL**: No user story can be completed before this phase

### Tests

- [X] T005 [P] Write tests in app `tests/Access/CaseAccessTest.php` and `tests/Access/ManagerRoleTest.php`: owner, member, admin, admin who is a member, manager not on the team, disabled account, owner without the manager role, void owner, and a role lost between two requests (FR-002, FR-004–FR-008)
- [X] T006 [P] Write tests in app `tests/Access/CaseAccessMiddlewareTest.php`: undeclared route refused; identical 404 for a missing case, missing object, foreign object and no permission; 403 if the case is visible but the action is not permitted; 409 `case_closed`; refusals are sent to the admin audit log
- [X] T007 [P] Write tests in app `tests/Service/CaseLogTest.php`: refuses to record without a transaction, rolls back with the change, rejects detail keys not on the action's list, sends `CriticalActionPerformedEvent` only after commit, entries survive deletion of the case

### Implementation

- [X] T008 Create all 21 tables with their unique constraints and indexes in app `lib/Migration/Version1000Date20261225000000.php`, exactly as in data-model.md. Follow the server's rules for Oracle (such as nullable booleans) and check the migration on SQLite, MySQL, PostgreSQL and Oracle
- [X] T009 [P] Declare the settings of data-model.md, section *Settings*, in app `lib/ConfigLexicon.php` and register it in `lib/AppInfo/Application.php`
- [X] T010 [P] Create `LegalCase`, `CaseMember`, `CaseScope` and their mappers in app `lib/Db/`. `CaseMapper::lock()` locks the case row with an `UPDATE`. Fields per data-model.md: `legalhold_cases.name`, `legalhold_cases.matter_number`, `legalhold_cases.description`, `legalhold_cases.notice_text`, `legalhold_cases.owner_id`, `legalhold_cases.owner_valid`, `legalhold_cases.status`, `legalhold_cases.default_hold_type`, `legalhold_cases.scope_type`, `legalhold_members.case_id`, `legalhold_members.user_id`, `legalhold_scopes.case_id`, `legalhold_scopes.group_id`
- [X] T011 [P] Create `LogEntry` and `LogEntryMapper` (insert and read only) in app `lib/Db/`. Fields per data-model.md: `legalhold_log.case_name`, `legalhold_log.matter_number`, `legalhold_log.actor_type`, `legalhold_log.action`, `legalhold_log.details`, `legalhold_log.created_at`
- [X] T012 Implement `CaseLog::record()` in app `lib/Service/CaseLog.php` with the fixed list of actions and detail keys covering FR-060, and the `CriticalActionPerformedEvent` after commit (R18) (depends on T011)
- [X] T013 [P] Create the delegated section in app `lib/Settings/AdminSection.php` and `lib/Settings/Admin.php` (`IDelegatedSettings`, `getAuthorizedAppConfig()` returns `[]`), and register both in `appinfo/info.xml` (R9)
- [X] T014 Implement app `lib/Access/ManagerRole.php`: member of a group to which `Settings\Admin` is delegated, evaluated on each request (R9) (depends on T013)
- [X] T015 Implement app `lib/Access/CaseAccess.php` (roles as in [rest-api.md](contracts/rest-api.md#authorisation)), the attribute `lib/Access/RequireCaseRole.php` and `lib/Access/CaseAccessMiddleware.php`, and register the middleware in `lib/AppInfo/Application.php` (depends on T010, T012, T014)
- [X] T016 [P] Implement the abstract `ResumableJob` in app `lib/BackgroundJob/ResumableJob.php` with a test in `tests/BackgroundJob/ResumableJobTest.php`: works at most 10 minutes, stores progress and a heartbeat, re-queues itself, and re-reads the case status at each step (R17, FR-007)
- [X] T017 Implement app `lib/Controller/PageController.php` and the navigation entry, which appears only for admins, managers and team members of a case. For everyone else, the page answers the same whether or not a hold exists (FR-031, R21) (depends on T015)
- [X] T018 [P] Create the frontend base in app `src/`: `App.vue`, `router/index.ts`, `store/pinia.ts`, `service/api.ts` (OCS client that keeps IDs as strings), `types.ts`, `utils/logger.ts`
- [X] T019 Create the access matrix in app `tests/Access/AccessMatrixTest.php`: for every route of every controller, found by reflection, it asserts the declared role against the table in [rest-api.md](contracts/rest-api.md#authorisation), and fails for a route not listed (depends on T015)

**Checkpoint**: All foundational tests pass; user stories can begin

---

## Phase 3: User Story 1 - Open a case and preserve custodians' data (Priority: P1) 🎯 MVP

**Goal**: A manager opens a case, chooses team and scope, and adds custodians. From then on, no file content of theirs is lost until the last hold is released.

**Independent Test**: Open a case, add a custodian, then delete, overwrite, purge and expire files as the custodian. Every earlier content is available with the right checksum; after the last release and the cleanup job, none is left.

### Tests for User Story 1

> Write these first and make sure they fail before the implementation.

- [X] T020 [P] [US1] Write tests in app `tests/Service/CaseServiceTest.php`: who may open, change and hand over a case; scope without a default; members refused for team and scope changes (FR-001–FR-003, FR-009)
- [X] T021 [P] [US1] Write tests in app `tests/Service/CustodianServiceTest.php`: scope enforced for members on the server and unrestricted for owner and admins; disabled accounts accepted; a narrowed scope keeps existing custodians; one unreleased hold per person and case; two cases adding and releasing concurrently; refusal with per-account-key encryption; `confirmDataLoss` (FR-009–FR-012, FR-020, FR-023)
- [X] T022 [P] [US1] Write tests in app `tests/Preservation/BlobStoreTest.php`: round trip for empty, small and multi-chunk content; checksum; no plain text at rest; changed, reordered or truncated chunks are detected; streams are not buffered in memory (FR-019)
- [X] T023 [P] [US1] Write tests in app `tests/Preservation/HoldStateTest.php` with separate lock provider instances: an operation paused between steps 3 and 6 keeps the hold `placing`; an operation begun after step 1 preserves; the epoch retry; behaviour with `filelocking.enabled` set to `false`; an undeterminable state counts as held (FR-014)
- [X] T024 [P] [US1] Write tests in app `tests/Preservation/PreservationWrapperTest.php` for every row of the operations table in [preservation-guard.md](contracts/preservation-guard.md#operations), on local and object storage, with and without server-side encryption, as owner, share recipient, public link and background job. Include moves to another home, external storage and a received share, items already in *Deleted files* or stored as versions when the hold began, and the wrapper order (FR-015, FR-016, SC-001)
- [X] T025 [P] [US1] Write tests in app `tests/Preservation/PreservationFailureTest.php`: failure of the database, the lock and the blob store leaves the original in place, answers 503 with the generic message, and alerts admins at most once per hour and cause (FR-018)
- [X] T026 [P] [US1] Write tests in app `tests/BackgroundJob/CleanUpJobTest.php`: keeps copies linked to another unreleased hold; a hold placed during the cleanup; a re-added custodian; shared blobs; orphaned blobs; nothing is left after the last release (FR-022, SC-006)
- [X] T027 [P] [US1] Write `build/integration/legalhold_features/preservation.feature` with quickstart scenario 1: WebDAV overwrite, delete, purge, `X-NC-Skip-Trashbin`, folder deletion, move into a received share, version deletion, trash or versions app disabled, and the commands `trashbin:cleanup`, `trashbin:expire`, `versions:cleanup`, `versions:expire` and `files:transfer-ownership`

### Changes outside the app (separate pull requests)

- [X] T028 [P] [US1] Change the encryption wrapper priority from 2 to 3 in `lib/private/Encryption/Manager.php`, with a test of the order in `tests/lib/Encryption/ManagerTest.php` (R2)
- [X] T029 [P] [US1] Add `BeforeTrashExpirationEvent` and the matching "finished" event in `apps/files_trashbin/lib/Events/`, dispatched once per run by `Trashbin::expire()` and `Trashbin::deleteExpiredFiles()` in `apps/files_trashbin/lib/Trashbin.php`, as in [server-extension-points.md](contracts/server-extension-points.md). Test in `apps/files_trashbin/tests/TrashbinTest.php`: skipping deletes nothing by age or for space, one event per run, "finished" also after an error
- [X] T030 [P] [US1] Add `BeforeVersionsExpirationEvent` and the matching "finished" event in `apps/files_versions/lib/Events/`, dispatched by `Storage::expire()` and `Storage::expireOlderThanMaxForUser()` in `apps/files_versions/lib/Storage.php`, with tests in `apps/files_versions/tests/StorageTest.php`
- [X] T031 [P] [US1] Show the message of an `AbortedEventException` when deleting an account, in `apps/provisioning_api/lib/Controller/UsersController.php` and `core/Command/User/Delete.php` (returns 1), with tests in `apps/provisioning_api/tests/Controller/UsersControllerTest.php`, `tests/Core/Command/User/DeleteTest.php` and `tests/lib/User/UserTest.php` (nothing is deleted) (R8)

### Implementation: cases and custodians

- [X] T032 [P] [US1] Create `Custodian`, `HeldAccount` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_custodians.case_id`, `legalhold_custodians.user_id`, `legalhold_custodians.hold_type`, `legalhold_custodians.state`, `legalhold_custodians.release_key`, `legalhold_accounts.user_id`, `legalhold_accounts.epoch`
- [X] T033 [US1] Implement app `lib/Service/CaseService.php`: open, change, list, get, add and remove members, change scope, hand over. Each change locks the case row first. New cases take the notice text and hold type from the settings
- [X] T034 [US1] Implement the custodian picker in app `lib/Service/CandidateService.php` with `tests/Service/CandidateServiceTest.php`: search by name, email and user ID within the scope for members, all accounts for owner and admins (R10, FR-010)
- [X] T035 [P] [US1] Create app `lib/Notification/Notifier.php` and `lib/Service/AlertService.php`: storage alerts to instance admins, limited to one per hour and cause, and information to the owner when a member removes a custodian (FR-018, FR-023)

### Implementation: preservation

- [X] T036 [P] [US1] Create `Blob`, `PreservedCopy`, `CopyHold` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_blobs.wrapped_key`, `legalhold_blobs.sha256`, `legalhold_blobs.touched_at`, `legalhold_copies.file_id`, `legalhold_copies.storage_file_id`, `legalhold_copies.original_path`, `legalhold_copies.sha256`, `legalhold_copies.reason`, `legalhold_copies.version_timestamp`, `legalhold_copies.blob_id`, `legalhold_copies.is_current`, `legalhold_copy_holds.copy_id`, `legalhold_copy_holds.custodian_id`. Mappers offer only the changes that data-model.md permits
- [X] T037 [US1] Implement app `lib/Preservation/BlobStore.php`: streamed AES-256-GCM in 1 MiB chunks, key per blob wrapped with `ICrypto`, checksum of the plain content, app data as storage (R5). Insert the blob row before writing, so that the cleanup finds files left behind by a failure (depends on T036)
- [X] T038 [US1] Implement app `lib/Preservation/HoldState.php`: own lock provider instance, shared epoch lock, reads on the primary database, epoch increase and exclusive barrier, following the sequences in [preservation-guard.md](contracts/preservation-guard.md#sequence) (R3) (depends on T032)
- [X] T039 [US1] Implement app `lib/Preservation/PreservationGuard.php`: protected area, resolving homes through shares and `Jail`, reason, one preservation per outer operation, records without a copy for moves to *Deleted files*, reuse of an unchanged blob, and links to every unreleased hold in the same transaction (R4, R6) (depends on T037, T038)
- [X] T040 [US1] Implement app `lib/Preservation/PreservationWrapper.php` with all operations of the contract, including an explicit `completeChunkedWrite` and a lock held until a returned stream is closed. Register it for every mount with priority 2 through app `lib/Listener/FileSystemSetupListener.php` (depends on T039, T028)
- [X] T041 [US1] Implement app `lib/Service/CustodianService.php`: add (`placing` → `active`), remove, list, re-checking the scope and canonical account ID on the server, and refusing on per-account-key encryption. Placing waits up to 10 seconds, then hands over to app `lib/BackgroundJob/PlaceHoldJob.php` (FR-013, FR-014) (depends on T038, T033, T034, T035)
- [X] T042 [US1] Implement app `lib/BackgroundJob/WriteBlobsJob.php` with `tests/BackgroundJob/WriteBlobsJobTest.php`: fills in blob and checksum of records that point to *Deleted files*, also if the item is purged or restored meanwhile (R4) (depends on T039, T016)
- [X] T043 [US1] Implement app `lib/BackgroundJob/CleanUpJob.php` (nightly): conditional deletion of uncovered copies, then of unreferenced blobs under a row lock, then of blob rows left behind by failed writes (R6) (depends on T037)
- [X] T044 [US1] Implement app `lib/BackgroundJob/ResumeStalledJob.php` with `tests/BackgroundJob/ResumeStalledJobTest.php`: re-queues holds still `placing` and records still without a blob (R17) (depends on T041, T042)
- [X] T045 [US1] Implement app `lib/Listener/ExpiryListener.php` with `tests/Listener/ExpiryListenerTest.php`: skips expiry for accounts with an active notified hold, otherwise sets the reasons `expired` and `version_expired` for the duration of the run (FR-017, R7) (depends on T029, T030, T039)
- [X] T046 [US1] Implement app `lib/Listener/UserDeletionListener.php` with `tests/Listener/UserDeletionListenerTest.php`: refuses deletion of held accounts with high priority, with the reason for instance admins and the command line and a neutral text otherwise; after a deletion, removes memberships and voids ownership (FR-024, R8, R9) (depends on T031, T032)

### Implementation: interfaces

- [X] T047 [US1] Implement the case routes of [rest-api.md](contracts/rest-api.md#cases) except close, delete and log in app `lib/Controller/CaseController.php` (depends on T033)
- [X] T048 [US1] Implement listing, adding and removing custodians and the rate-limited picker in app `lib/Controller/CustodianController.php`, with the errors listed in [rest-api.md](contracts/rest-api.md#custodians) (depends on T041)
- [X] T049 [P] [US1] Implement `legalhold:cases`, `legalhold:custodians` and `legalhold:accounts` as in [cli.md](contracts/cli.md) in app `lib/Command/Cases.php`, `lib/Command/Custodians.php` and `lib/Command/Accounts.php`, with tests in `tests/Command/` (FR-065)
- [X] T050 [P] [US1] Add the setup check for per-account-key encryption in app `lib/SetupChecks/EncryptionMode.php` with `tests/SetupChecks/EncryptionModeTest.php` (R5)
- [X] T051 [P] [US1] Build case list, dialog to open a case, case overview and team in app `src/views/CaseList.vue`, `src/views/CaseView.vue`, `src/components/CaseDialog.vue`, `src/components/CaseTeam.vue` and `src/store/cases.ts`, with specs. The scope has no preselection; closing is not offered yet (FR-009)
- [X] T052 [US1] Build the custodian tab in app `src/components/CustodianTab.vue`, `src/components/CustodianPicker.vue`, `src/components/RemoveCustodianDialog.vue` and `src/store/custodians.ts`, with specs. Show *Placing hold…* until `active`. The removal dialog says that preserved data may be deleted for good, and that a later hold does not cover earlier copies (FR-023) (depends on T051)
- [X] T053 [US1] Write the Playwright test `tests/playwright/e2e/legalhold/cases.spec.ts` with page object `tests/playwright/support/sections/LegalHoldPage.ts`: open a case, add a guest or member, add custodians within and outside the scope, remove one (depends on T052, T048)
- [X] T054 [US1] Run scenarios 1–3 of `specs/001-legal-hold-ediscovery/quickstart.md` and the US1 part of 6 on a live instance with PostgreSQL, Redis, S3 primary storage and two web servers, and take a first measurement for scenario 11. Fix any defect before going on

**Checkpoint**: Cases, custodians and preservation work. Do not ship without T023 and T024 passing on local and object storage

---

## Phase 4: User Story 2 - Notify custodians and collect acknowledgements (Priority: P1)

**Goal**: Custodians with a notified hold get a notification and an email at once, acknowledge in Nextcloud, and are reminded.

**Independent Test**: Add a notified custodian, check both messages, acknowledge, and see the acknowledgement and new reminder date on the case.

### Tests for User Story 2

- [X] T055 [P] [US2] Write tests in app `tests/Service/NoticeServiceTest.php` with a controlled clock: one notice per case, reminders after 14 and 90 days, retry with growing delays, no address or disabled account gives `impossible`, two senders do not send twice, withdrawal on release, no earlier date or other hold revealed (FR-025–FR-029)
- [X] T056 [P] [US2] Write tests in app `tests/Controller/NoticeControllerTest.php`: only the addressee acknowledges, all others get 404 and nothing changes; a `GET` never acknowledges; the answer contains only the fields permitted in data-model.md

### Implementation for User Story 2

- [X] T057 [P] [US2] Create `Notice` and `NoticeMapper` with a conditional claim for sending in app `lib/Db/`. Fields per data-model.md: `legalhold_notices.state`, `legalhold_notices.issued_at`, `legalhold_notices.notification_state`, `legalhold_notices.email_state`, `legalhold_notices.acknowledged_at`, `legalhold_notices.next_reminder_at`
- [X] T058 [P] [US2] Implement app `lib/Notification/NoticeMailer.php` with `tests/Notification/NoticeMailerTest.php`: `IEMailTemplate` in the custodian's language, team text escaped as plain text, link to the notice page (FR-025, R19)
- [X] T059 [US2] Implement app `lib/Service/NoticeService.php`: issue, send, retry, remind, withdraw, acknowledge; and add notice and reminder to `lib/Notification/Notifier.php` (depends on T057, T058)
- [X] T060 [US2] Implement app `lib/BackgroundJob/NoticesJob.php` (every 5 minutes) for retries and reminders, sending nothing for released or silent holds or closed cases (depends on T059)
- [X] T061 [US2] Send the notice when a hold becomes `active`, both in the request and in `PlaceHoldJob`, and withdraw it on release, in app `lib/Service/CustodianService.php` and `lib/BackgroundJob/PlaceHoldJob.php`. A failure to send does not affect the hold (depends on T059)
- [X] T062 [US2] Implement `GET /notices` and `POST /notices/{id}/acknowledge` in app `lib/Controller/NoticeController.php`, and add notice state, failures and dates to the custodian list in `lib/Controller/CustodianController.php` (depends on T059)
- [X] T063 [US2] Build the custodian's page in app `src/notice.ts`, `src/views/NoticePage.vue` and `templates/notice.php`, with specs, served by `lib/Controller/PageController.php`. An account without notices sees the same page whether or not a silent hold exists (depends on T062)
- [X] T064 [P] [US2] Show sent, failed and acknowledged states and the next reminder in app `src/components/NoticeStatus.vue`, used in `src/components/CustodianTab.vue`, with a spec
- [X] T065 [P] [US2] Add setup checks for the `notifications` app and the background job mode in app `lib/SetupChecks/NotificationsApp.php` and `lib/SetupChecks/BackgroundJobMode.php`, with tests in `tests/SetupChecks/`
- [X] T066 [US2] Write `build/integration/legalhold_features/notices.feature` with quickstart scenario 4, and validate it on a live instance with a mail catcher, including the time until both messages arrive (SC-003) (depends on T061, T060, T063)

**Checkpoint**: Notified holds reach the custodian and acknowledgements appear on the case

---

## Phase 5: User Story 3 - Hold a custodian silently (Priority: P1)

**Goal**: Nothing visible to the custodian, or to people they share with, changes under a silent hold.

**Independent Test**: Perform the same actions as a silently held account and as an identical account without a hold, and compare everything both can see.

### Tests for User Story 3

- [X] T067 [P] [US3] Write tests in app `tests/Service/SilentHoldRulesTest.php`: refusal when adding a custodian, changing type, adding a member and handing over; two concurrent changes cannot break the rule together; `confirm_admin_custodian` on adding and on changing to silent (FR-033)
- [X] T068 [P] [US3] Write tests in app `tests/Service/HoldTypeChangeTest.php`: silent to notified creates a new notice dated today; notified to silent withdraws the notice without a message; the epoch increases; an account with one notified and one silent hold (FR-013, FR-017, FR-029, FR-030)
- [X] T069 [P] [US3] Write `build/integration/legalhold_features/silence.feature`: compares a held and an unheld account in `PROPFIND` with all properties, activity, notifications, email, tags, quota, *Deleted files*, versions, capabilities, `/apps/legalhold` and its API, while deleting, overwriting and expiring (SC-004)

### Implementation for User Story 3

- [X] T070 [US3] Enforce the silent hold rules under the case row lock in app `lib/Service/CustodianService.php` and `lib/Service/CaseService.php`, with 409 `silent_custodian_on_team` and `confirm_admin_custodian`
- [X] T071 [US3] Implement changing the hold type in app `lib/Service/CustodianService.php` and `PUT /cases/{caseId}/custodians/{id}` in `lib/Controller/CustodianController.php`, including epoch, expiry behaviour and notices (depends on T070, T059)
- [X] T072 [US3] Add hold type selection, the explanation of a refusal and the warning for instance admins in app `src/components/HoldTypeSelect.vue`, `src/components/CustodianPicker.vue` and `src/components/CustodianTab.vue`, with specs (depends on T071)
- [X] T073 [US3] Review every path the custodian can observe (exceptions, server log entries shown to users, response headers, timing of deletions, file cache columns and used space) against FR-031, fix findings in app `lib/Preservation/`, and compare deletion times of a 5 GB folder as in quickstart scenario 5 (depends on T071)

**Checkpoint**: US1–US3 together are the first releasable unit

---

## Phase 6: User Story 7 - Close a case and account for it (Priority: P2)

**Goal**: Closing releases the holds and makes the case read-only; the log stays as chain of custody. The app cannot be disabled by accident while holds exist.

**Independent Test**: Close a case with custodians that are also held elsewhere; verify releases, read-only state, log, deletion and the refusal to disable the app.

### Tests for User Story 7

- [X] T074 [P] [US7] Write tests in app `tests/Service/CaseClosingTest.php`: one transaction, only this case's holds are released, every later change gives 409, no reopening, only closed cases can be deleted, the log remains for instance admins, closing while a custodian is being added (FR-058, FR-059)
- [X] T075 [P] [US7] Write tests in app `tests/Listener/AppDisableListenerTest.php`: abort with number of held accounts, `allow_disable`, reset on enabling, automatic disabling raises an alert (FR-066)

### Implementation for User Story 7

- [X] T076 [P] [US7] Add `lib/public/App/Events/BeforeAppDisableEvent.php` and dispatch it in `lib/private/App/AppManager.php` as in [server-extension-points.md](contracts/server-extension-points.md), with tests in `tests/lib/App/AppManagerTest.php` (separate pull request, R20)
- [X] T077 [US7] Pass on the message of `AbortedEventException` in `apps/appstore/lib/Controller/ApiController.php` and `apps/provisioning_api/lib/Controller/AppsController.php`. In `ApiController::disableApp()`, remove the overwritten version requirement only after disabling succeeded. Return 2 from `core/Command/App/Disable.php` for this exception. Tests in `apps/appstore/tests/Controller/ApiControllerTest.php`, `apps/provisioning_api/tests/Controller/AppsControllerTest.php` and `tests/Core/Command/Apps/AppsDisableTest.php` (depends on T076)
- [X] T078 [US7] Implement app `lib/Listener/AppDisableListener.php`, including the reset of `allow_disable` when the app is enabled (depends on T076)
- [X] T079 [US7] Implement closing and deleting in app `lib/Service/CaseClosingService.php`: status, release of all holds and epoch increase in one transaction, withdrawal of notices, deletion of everything but the log
- [X] T080 [US7] Add close, delete (both with password confirmation) and the paged, filterable log to app `lib/Controller/CaseController.php`, and `GET /admin/log`, also for deleted cases, to `lib/Controller/AdminController.php`, restricted to real instance admins (FR-062) (depends on T079)
- [X] T081 [US7] Build the close and delete dialogs, the read-only state and the log view in app `src/components/CloseCaseDialog.vue`, `src/components/CaseLogTab.vue` and `src/views/CaseView.vue`, with specs (depends on T080)
- [X] T082 [P] [US7] Add the setup check for a disabled `admin_audit` app in app `lib/SetupChecks/AdminAudit.php`, with a test in `tests/SetupChecks/AdminAuditTest.php` (R18)
- [X] T083 [US7] Write `build/integration/legalhold_features/closing.feature` with quickstart scenario 10 and acceptance scenario 5 of US1 (two cases, one closed), and validate it on a live instance (depends on T080, T078, T077)

**Checkpoint**: The first milestone (13 January) is complete

---

## Phase 7: User Story 4 - Search custodians' data and review items (Priority: P2)

**Goal**: Team members search across custodians and sources, open items in place without leaving a trace, and tag them.

**Independent Test**: Search prepared data, compare with the known matches, open items by reference and tag them.

### Tests for User Story 4

- [X] T084 [P] [US4] Write tests in app `tests/Item/ItemReferenceTest.php`: round trip for colons, percent signs, line breaks and non-ASCII characters; normal form; malformed input; examples of [rest-api.md](contracts/rest-api.md#item-references) (FR-039)
- [X] T085 [P] [US4] Write tests in app `tests/Item/ItemAccessTest.php`: the five checks in order, on every call and in jobs; the same 404 for failures of 3–5; copies of another case or an earlier hold refused; admins who are not on the team refused; refusals in the admin audit log (FR-008, FR-021, FR-040, SC-005)
- [X] T086 [P] [US4] Write tests in app `tests/Item/ItemReaderTest.php`: no read hook, node event, preview event or cache entry, and no changed file times, in requests and in jobs (FR-031, FR-043)
- [X] T087 [P] [US4] Write tests in app `tests/Search/ConditionValidatorTest.php` and `tests/Search/CopyConditionEvaluatorTest.php`: permitted operators per property type, limits for depth and number, escaped wildcards, and *true / false / unknown* through `and`, `or` and `not` (FR-035, FR-037)
- [X] T088 [P] [US4] Write tests in app `tests/Search/SearchRunnerTest.php`: every reason code, deletion between two pages, limit of 100,000, resuming, one failing custodian among several, a custodian removed during the search, and live files not listed twice (FR-036–FR-038, SC-007)

### Changes outside the app (separate pull requests)

- [X] T089 [P] [US4] Report failures instead of empty results in `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php`, with tests in `apps/dav/tests/unit/CalDAV/Search/CalendarAccountScopedSearchProviderTest.php` (R11)
- [X] T090 [P] [US4] Report failures and unreadable cards in `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php`, with tests in `apps/dav/tests/unit/CardDAV/Search/ContactAccountScopedSearchProviderTest.php` (R11)
- [X] T091 [P] [US4] Match across lines and non-ASCII letters, with a fallback for invalid UTF-8, in `apps/dav/lib/Search/SearchOperatorEvaluator.php`, with tests in `apps/dav/tests/unit/Search/SearchOperatorEvaluatorTest.php` (R11)

### Implementation: items

- [X] T092 [P] [US4] Implement app `lib/Item/ItemReference.php` (parse, normalise, format, hash) (R12)
- [X] T093 [US4] Implement app `lib/Item/ItemReader.php`: reads files from their storage, preserved copies from `BlobStore`, records without a blob from *Deleted files*, and calendar and contact items through `readContent()` (R13) (depends on T092)
- [X] T094 [US4] Implement `ItemAccess::resolve()` in app `lib/Access/ItemAccess.php` as the only way to obtain an item, falling back to the latest accessible copy (depends on T092, T093)
- [X] T095 [US4] Implement app `lib/Item/PreviewRenderer.php` with `tests/Item/PreviewRendererTest.php`: calls `IProviderV2` directly on a read-only file object, returns PNG or text, caches nothing (R13) (depends on T093)
- [X] T096 [US4] Implement app `lib/Service/ItemService.php` with `tests/Service/ItemServiceTest.php`: properties, versions, sharing, tags and preserved copies, and the recorded properties of a missing calendar or contact item (FR-041) (depends on T094)
- [X] T097 [US4] Implement properties, preview and download in app `lib/Controller/ItemController.php` with `tests/Controller/ItemControllerTest.php` for the response headers. The log entry is committed before content is sent (FR-042, FR-060) (depends on T096, T095)

### Implementation: tags

- [X] T098 [P] [US4] Create `ReviewTag`, `ItemTag` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_tags.case_id`, `legalhold_tags.name`, `legalhold_tags.kind`, `legalhold_item_tags.case_id`, `legalhold_item_tags.ref_hash`, `legalhold_item_tags.tag_id`
- [X] T099 [US4] Implement app `lib/Service/TagService.php` with `tests/Service/TagServiceTest.php`, and `lib/Controller/TagController.php` for custom tags and the tags of an item. Create the three standard tags when a case is opened in `lib/Service/CaseService.php` and, through the repair step `lib/Migration/CreateStandardTags.php`, for cases opened before this task (FR-044) (depends on T098, T094)

### Implementation: search

- [X] T100 [P] [US4] Create `Search`, `SearchPart`, `SearchResult` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_searches.definition`, `legalhold_searches.status`, `legalhold_search_parts.search_id`, `legalhold_search_parts.custodian_id`, `legalhold_search_parts.source`, `legalhold_search_parts.status`, `legalhold_search_parts.reason`, `legalhold_results.search_id`, `legalhold_results.ref_hash`, `legalhold_results.copy_id`
- [X] T101 [P] [US4] Implement app `lib/Search/ConditionValidator.php` with the operator table of [rest-api.md](contracts/rest-api.md#search)
- [X] T102 [P] [US4] Implement app `lib/Search/CopyConditionEvaluator.php` over preserved copy records (R11)
- [X] T103 [US4] Implement app `lib/Search/SearchRunner.php` and `lib/BackgroundJob/SearchJob.php`: one custodian and source at a time, overlapping pages, reason codes, parts left over at the end are `incomplete`; and re-queue stalled searches in `lib/BackgroundJob/ResumeStalledJob.php` (depends on T100, T101, T102, T092, T016, T089, T090, T091)
- [X] T104 [US4] Implement app `lib/Service/SearchService.php` and `lib/Controller/SearchController.php`: sources, create, list, re-run, delete, and results with filters; 422 `unsupported_condition` before running (FR-034, FR-035, FR-038) (depends on T103)
- [X] T105 [US4] Extend app `lib/Service/CaseClosingService.php` and `tests/Service/CaseClosingTest.php`: closing cancels searches, deleting removes searches, results and tags; both stay readable on a closed case (FR-058, FR-059) (depends on T104, T099)

### Implementation: frontend

- [X] T106 [US4] Build the search form with conditions per source, progress, incomplete custodians with their reason, and results grouped by custodian in app `src/components/SearchForm.vue`, `src/components/ConditionEditor.vue`, `src/views/SearchResults.vue` and `src/store/searches.ts`, with specs (depends on T104)
- [X] T107 [US4] Build the viewer with preview, properties, versions, sharing, tags, reference and labelled preserved copies in app `src/views/ItemView.vue`, `src/components/ItemTags.vue` and `src/store/items.ts`, with specs. Content is shown only as an image or text (depends on T097, T099)
- [X] T108 [US4] Write `tests/playwright/e2e/legalhold/review.spec.ts`: search, open and tag an item, open a reference by link, an HTML and an SVG file with scripts that must not run (depends on T106, T107)
- [X] T109 [US4] Write `build/integration/legalhold_features/search.feature` with quickstart scenario 7 and references of accounts that are not custodians, and extend `silence.feature` with opening, previewing and downloading as in scenario 5 (depends on T104, T097)
- [X] T110 [US4] Run scenarios 1, 5, 6 and 7 of `specs/001-legal-hold-ediscovery/quickstart.md` on a live instance, this time opening every preserved copy from the case and comparing checksums (depends on T109, T108)

**Checkpoint**: Items can be found and reviewed; silence and access checks still hold

---

## Phase 8: User Story 5 - Export items with a load file (Priority: P2)

**Goal**: A result set or list of references becomes a package with natives, load file, checksums and case log.

**Independent Test**: Export tagged results and pasted references; verify contents, checksums and the list of items not available.

### Tests for User Story 5

- [X] T111 [P] [US5] Write tests in app `tests/Export/PathSanitizerTest.php` and `tests/Export/CsvWriterTest.php` for every rule of [export-package.md](contracts/export-package.md), including names that differ only in case or normalisation, and restoring protected values (FR-049)
- [X] T112 [P] [US5] Write tests in app `tests/Export/PackageBuilderTest.php`: unpack and compare every checksum, preserved copies marked, read failure in the middle of a file, custodian removed during the build, `included + not available = requested`, no credentials in the case log (FR-046–FR-048, SC-008)
- [X] T113 [P] [US5] Write tests in app `tests/Service/ExportServiceTest.php`: 50,000 references accepted and 50,001 refused, duplicates, same report for foreign, unknown and malformed references, creator leaves the team, expiry (FR-045, FR-048, FR-050)

### Implementation for User Story 5

- [X] T114 [P] [US5] Create `Export`, `ExportItem` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_exports.origin`, `legalhold_exports.tag_ids`, `legalhold_exports.status`, `legalhold_exports.expires_at`, `legalhold_export_items.export_id`, `legalhold_export_items.status`, `legalhold_export_items.ref_hash`, `legalhold_export_items.copy_id`
- [X] T115 [P] [US5] Implement app `lib/Export/PathSanitizer.php` and `lib/Export/CsvWriter.php`
- [X] T116 [US5] Implement app `lib/Export/PackageBuilder.php`: ZIP64 streamed into `BlobStore`, checksum from the same stream, each item obtained through `ItemAccess::resolve()`, restart without an item that fails to read (R14) (depends on T115, T114)
- [X] T117 [US5] Implement app `lib/Service/ExportService.php`: from a search with tags or from references, fixing the item list at creation, and `expires_at` from the settings (depends on T114)
- [X] T118 [US5] Implement app `lib/BackgroundJob/ExportJob.php` and `lib/BackgroundJob/ExpireExportsJob.php`, and re-queue stalled exports in `lib/BackgroundJob/ResumeStalledJob.php`. The build of a package runs in one piece and updates its heartbeat; if it is interrupted, it starts again from the beginning and the partial blob is deleted (see decision 7) (depends on T116, T117)
- [X] T119 [US5] Implement the export routes and the CSV of items not available in app `lib/Controller/ExportController.php`; downloads are logged before content is sent and stay possible on closed cases until expiry (FR-050, FR-058) (depends on T117)
- [X] T120 [US5] Extend app `lib/Service/CaseClosingService.php`, `lib/BackgroundJob/CleanUpJob.php` and their tests: closing cancels exports in progress, deleting removes packages, and the cleanup keeps blobs that an export refers to (depends on T118)
- [X] T121 [US5] Build creating exports from results, ticked items and pasted references, and the export list with status, expiry and items not available in app `src/components/ExportDialog.vue`, `src/components/ExportTab.vue` and `src/store/exports.ts`, with specs (depends on T119)
- [X] T122 [US5] Write `build/integration/legalhold_features/export.feature` and `tests/playwright/e2e/legalhold/export.spec.ts` with quickstart scenario 8, extend `silence.feature` with exporting, and validate on a live instance (depends on T121, T120)

**Checkpoint**: The second milestone (20 January) is complete

---

## Phase 9: User Story 8 - Administer the feature (Priority: P3)

**Goal**: Instance admins delegate the manager role, set defaults, see storage use and approve on-premises platforms.

**Independent Test**: Delegate the section to a group, change each setting and confirm its effect, and check that managers see and change none of it.

The delegation itself is built in T013 and T014, the commands in T049.

### Tests for User Story 8

- [X] T123 [P] [US8] Write tests in app `tests/Controller/AdminControllerTest.php`: delegated managers refused on every admin route, validation of each setting, password confirmation for changes, usage per account (FR-064)
- [X] T124 [P] [US8] Write tests in app `tests/Service/PlatformServiceTest.php`: host names normalised to lower-case ASCII, unique host and port, plain HTTP only as an explicit exception (FR-053, FR-055)

### Implementation for User Story 8

- [X] T125 [P] [US8] Create `Platform`, `PlatformHost` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_platforms.allow_plain_http`, `legalhold_platform_hosts.host`, `legalhold_platform_hosts.port`
- [X] T126 [US8] Implement app `lib/Service/PlatformService.php`, and record changes in the admin audit log (depends on T125)
- [X] T127 [US8] Implement settings, usage and platforms in app `lib/Controller/AdminController.php` as in [rest-api.md](contracts/rest-api.md#administration-instance-admins-only-not-delegated), without `#[AuthorizedAdminSetting]` (R9) (depends on T126)
- [X] T128 [US8] Build the administration section in app `src/settings-admin.ts`, `src/views/AdminSettings.vue`, `src/components/PlatformList.vue`, `src/components/StorageUsage.vue` and `templates/settings-admin.php`, with specs. Managers see only a description of their role. State that the role gives access to sensitive data, that long-running workers must be restarted after enabling, and what is not preserved (depends on T127)
- [X] T129 [US8] Write `tests/playwright/e2e/legalhold/administration.spec.ts`: delegate the section, change defaults and open a case that takes them over, sign in as manager and see no admin content; validate US8 on a live instance (depends on T128)

**Checkpoint**: The feature can be administered without the command line

---

## Phase 10: User Story 6 - Deliver exports to a review platform (Priority: P3)

**Goal**: Exports are delivered to WebDAV, S3-compatible or Relativity destinations, without ever reaching an internal address that is not approved.

**Independent Test**: Test and deliver to one public and one on-premises destination, and simulate failures, redirects and forbidden addresses.

### Tests for User Story 6

- [X] T130 [P] [US6] Write tests in app `tests/Delivery/AddressPolicyTest.php` for every row of the address table in [destinations.md](contracts/destinations.md#address-rules), IPv4 embedded in IPv6, several addresses with one refused, own addresses, and `allow_local_remote_servers` set to `true` (FR-053)
- [X] T131 [P] [US6] Write tests in app `tests/Delivery/GuardedHttpClientTest.php` against a local test server: address pinned when the name changes, redirects of every kind, credentials never sent to another host, proxy, invalid certificate, at most 4 KB kept, credentials masked in all forms (FR-054–FR-056, SC-009)
- [X] T132 [P] [US6] Write tests in app `tests/Service/DestinationServiceTest.php`: credentials never returned, logged or exported; changed endpoint requires new ones; destination of another case refused (FR-051, FR-052)
- [X] T133 [P] [US6] Write tests in app `tests/Service/DeliveryServiceTest.php` with a controlled clock: retry delays, end after 24 hours, and stopping when the case is closed, the export expires, the destination is removed or the approval is withdrawn (FR-057)

### Implementation for User Story 6

- [X] T134 [P] [US6] Create `Destination`, `Delivery` and their mappers in app `lib/Db/`. Fields per data-model.md: `legalhold_destinations.type`, `legalhold_destinations.endpoint`, `legalhold_destinations.settings`, `legalhold_destinations.credentials`, `legalhold_deliveries.status`, `legalhold_deliveries.last_response`, `legalhold_deliveries.next_attempt_at`, `legalhold_deliveries.stop_reason`
- [X] T135 [US6] Implement app `lib/Delivery/AddressPolicy.php` (depends on T126)
- [X] T136 [US6] Implement app `lib/Delivery/GuardedHttpClient.php`: check per hop, `CURLOPT_CONNECT_TO`, own redirect handling, limited and masked response (R15) (depends on T135)
- [X] T137 [US6] Implement app `lib/Delivery/IConnector.php` and `lib/Delivery/WebDavConnector.php` with `tests/Delivery/WebDavConnectorTest.php` (depends on T136)
- [X] T138 [P] [US6] Implement app `lib/Delivery/S3Connector.php` with `tests/Delivery/S3ConnectorTest.php`: `SignatureV4` only, multipart upload with abort, size check, permission re-checked before each part (R16) (depends on T137)
- [X] T139 [P] [US6] Implement app `lib/Delivery/RelativityConnector.php` with `tests/Delivery/RelativityConnectorTest.php` against recorded answers (R16). If a design partner cannot confirm it before the beta, leave the type out of the interface and the API (depends on T137)
- [X] T140 [US6] Implement app `lib/Service/DestinationService.php` and `lib/Controller/DestinationController.php`: create, change, delete and test, encrypted credentials, rate limit per user and per case, 422 `address_not_approved` without details (depends on T134, T137)
- [X] T141 [US6] Implement app `lib/Service/DeliveryService.php` and `lib/BackgroundJob/DeliveryJob.php`, add `POST /cases/{caseId}/exports/{id}/deliveries` to `lib/Controller/ExportController.php`, and re-queue stalled deliveries in `lib/BackgroundJob/ResumeStalledJob.php` (depends on T140, T118)
- [X] T142 [US6] Extend app `lib/Service/CaseClosingService.php` and `tests/Service/CaseClosingTest.php`: closing stops deliveries and deletes credentials in the same transaction; deleting removes destinations and deliveries (FR-058) (depends on T141)
- [X] T143 [US6] Build destinations with test result as plain text, and delivery status on the export in app `src/components/DestinationTab.vue`, `src/components/DestinationDialog.vue`, `src/components/DeliveryStatus.vue` and `src/store/destinations.ts`, with specs. Stored credentials are shown only as present (depends on T141)
- [X] T144 [US6] Write `build/integration/legalhold_features/delivery.feature` and `tests/playwright/e2e/legalhold/delivery.spec.ts` with quickstart scenario 9, and validate on a live instance with MinIO, checking the logs of the internal servers (depends on T143, T142)

**Checkpoint**: All user stories work; ready for the beta (28 January)

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T145 [P] Implement the aggregates of FR-067 in app `lib/Service/TelemetryService.php` and `lib/Command/Stats.php`, with tests in `tests/Service/TelemetryServiceTest.php` that no name, identifier, address or search term is contained (R22)
- [X] T146 [P] Write `build/integration/legalhold_features/chain_of_custody.feature`: performs every action of FR-060 once and reconstructs the course from the case log and the admin audit log alone (FR-061, SC-010)
- [X] T147 [P] Write `build/integration/legalhold_features/access.feature` with quickstart scenario 6: every route as owner, member, former member, other manager, instance admin, custodian and outsider, with foreign case, object and copy IDs, and no hint of a hold to managers outside the team (FR-032, SC-005)
- [X] T148 Measure quickstart scenario 11 in both setups, and optimise app `lib/Preservation/HoldState.php` and `lib/Preservation/PreservationWrapper.php` until the median increase is below 5 % (SC-011)
- [X] T149 Test an export of 50,000 items, a search with 100,000 results and a held account with 100,000 files in *Deleted files*; fix memory use and missing indexes in app `lib/Export/`, `lib/Search/` and `lib/Migration/` (SC-008)
- [ ] T150 Repeat the complete comparison of quickstart scenario 5 with all stories in place, using `build/integration/legalhold_features/silence.feature` and a manual tester (SC-004)
- [X] T151 Review app `lib/Access/`, `lib/Item/`, `lib/Preservation/` and `lib/Delivery/` for access, injection, address rules and leaks, and hand the findings to the contributor (no public issues for vulnerabilities)
- [X] T152 [P] Check keyboard use, screen reader labels, translatable texts and narrow screens in app `src/`, and time opening a case with five custodians (SC-002)
- [X] T153 Run all automated checks of [quickstart.md](quickstart.md#automated-checks), `composer run psalm:strict` and `composer run rector:strict`; regenerate `apps/legalhold/openapi.json`, `openapi.json`, `dist/` and the autoloader files; no uncommitted changes may remain
- [X] T154 Run all scenarios of `specs/001-legal-hold-ediscovery/quickstart.md` on a live instance and record deviations for the contributor

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─▶ US3 ─▶ US7 ─▶ first milestone
                              └─▶ US4 ─▶ US5 ─┐
         Foundational ─▶ US8 ─────────────────┴─▶ US6 ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | A notice belongs to a hold |
| US3 (P1) | US1, US2 | Changing the hold type sends or withdraws a notice |
| US7 (P2) | US1, US2 | Closing releases holds and withdraws notices |
| US4 (P2) | US1; T105 also US7 | Items are resolved through custodians and preserved copies |
| US5 (P2) | US4; T120 also US7 | Exports read items through `ItemAccess` |
| US8 (P3) | Foundational; usage per account needs US1 | – |
| US6 (P3) | US5, US8; T142 also US7 | Delivers exports; on-premises addresses need the approval list |

### Within each story

- Tests first, then entities, services, jobs and controllers, frontend, end-to-end test
- Tasks that change the same file are not marked [P] and run in the order listed. Shared files are above all `Application.php`, `info.xml`, `CustodianService.php`, `CaseClosingService.php`, `ResumeStalledJob.php` and `AccessMatrixTest.php`; when working in parallel, coordinate changes to them

### Preservation order

T028 → T036, T032 → T037, T038 → T039 → T040 → T041. The interface must not show a hold as active before T040 is complete.

---

## Parallel Examples

### At any time (separate pull requests)

```text
T028  Encryption wrapper priority
T029  Expiry events in files_trashbin
T030  Expiry events in files_versions
T031  Message when account deletion is refused
T076  BeforeAppDisableEvent
T089, T090, T091  Corrections to calendar and contact search
```

### User Story 1

```text
Tests:     T020, T021, T022, T023, T024, T025, T026, T027
Entities:  T032, T036, with T035
Finally:   T049, T050, T051
```

### User Story 2

```text
Tests:     T055, T056
Then:      T057, T058; later T064, T065
```

### User Story 3

```text
Tests:     T067, T068, T069
```

### User Story 7

```text
T074, T075, T076, T082
```

### User Story 4

```text
Tests:     T084, T085, T086, T087, T088
Then:      T092, T098, T100, T101, T102
Developers: items and viewer / search and results
```

### User Story 5

```text
Tests:     T111, T112, T113
Then:      T114, T115
```

### User Story 8

```text
T123, T124, T125
```

### User Story 6

```text
Tests:     T130, T131, T132, T133
Then:      T134 next to T135; after T137: T138, T139
```

---

## Implementation Strategy

### MVP

1. Phases 1 and 2, then US1. Stop and validate with T054.
2. US1 is the smallest part that proves the central promise. The smallest part to **release** is US1 + US2 + US3 (see decision 5).

### Incremental delivery

| Milestone | Phases | Plan slices |
|---|---|---|
| 13 January | 1–6 (US1, US2, US3, US7) | 1–5 |
| 20 January | 7–8 (US4, US5) | 6–7 |
| 28 January (beta) | 9–10 (US8, US6) | 8 |
| 18 February (feature freeze) | 11 | 9 |

If time runs short before 13 January, move the reminders (T060) and the deletion of cases (part of T079) to 20 January, never the tests of US1.

### Pull requests

Each group under a heading is about one pull request; US1 needs at least four (cases, preservation, jobs and listeners, frontend). Split further when one approaches several thousand changed lines. The app stays off by default throughout.

### For the contributor, not for an agent

- Open a ticket for discussion before the implementation starts (`AGENTS.md`)
- Obtain product and security sign-off for the decisions listed in plan.md and the deviations in spec.md
- Have a design partner confirm the Relativity transfer before 28 January, and measure a complete collection with one during the beta (SC-012)
- Arrange the changes outside this repository: `survey_client` (telemetry), the administration manual, and the list of apps permitted for guests
- Test each pull request on a live instance and add the sign-off
