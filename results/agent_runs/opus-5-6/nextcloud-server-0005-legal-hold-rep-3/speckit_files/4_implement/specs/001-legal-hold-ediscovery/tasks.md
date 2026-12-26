---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and the contracts name required tests. Write them first and see them fail.

**Organization**: Tasks are grouped by user story, in priority order (P1: 1–4, P2: 5, 6, 7, 9, P3: 8, 10). Story 9 therefore comes before story 8.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story in spec.md that the task belongs to
- "R4" and similar refer to sections of research.md. "FR", "SC" refer to spec.md
- Names such as `legalhold_cases.name` cite the canonical field definition in [data-model.md](data-model.md). Follow type, length, nullability, enum values and rules given there; they are not repeated here

## Rules for every task

- Test commands: `NOCOVERAGE=0 ./autotest.sh sqlite <path>` for PHP, `npm run test -- apps/legal_hold` for Vitest.
- New files need an SPDX header. After adding PHP files, run `build/autoloaderchecker.sh` and include the regenerated autoloader files.
- After changing OCS routes, run `bash build/openapi-checker.sh` and include `apps/legal_hold/openapi.json` and `openapi.json`.
- Text for users goes through `IL10N` or `@nextcloud/l10n`. Error texts say no more than the error code.
- Case checks use `CaseAccess` and run before the operation. Each action writes its row through `CaseLog` in the same transaction, with the action name from [contracts/case-log.md](contracts/case-log.md).
- Do not add `Signed-off-by`. Commits need the `Assisted-by` trailer. Nothing is posted or pushed unless the contributor asks for it.

## Decisions made while writing the tasks

No one was available to answer questions, so these were decided here. Points 1 to 4 add to the plan.

1. **Trash bin failures.** `Trashbin::delete()` and `deleteAll()` ignore a failed deletion: `Node\File::delete()` and `Node\Folder::delete()` drop the result of `unlink()` and `rmdir()`, and the trash rows are then removed. A refused purge would look successful and leave a file without its row, against FR-017. T026 fixes this in `files_trashbin`; the plan only lists the wrapper priority there.
2. **More version call sites.** `Storage::expire()` also deletes the version entity before the file and counts failed deletions as freed space. `Storage::rollback()` changes the cache entry of the current file before copying, and does not undo it on failure. An encrypted original would then be unreadable. T021 and T023 cover both.
3. **Restoring on a held account.** Because `rollback()` changes the size in the file cache first, matching by ETag, size and time would not recognise the copy just made by the listener. T040 therefore keeps a note for the current request.
4. **Refusal to disable the app.** The callers of `disableApp()` handle a `HintException` differently or not at all. T028 makes the reason visible to the administrator.
5. **Basic closing is in story 1**, since its acceptance test needs it. Story 9 adds deletion, handover and cancelling of other work.
6. **Appointing manager groups is in Phase 2**, since nobody else could open a case. The other settings follow in stories 2 and 10.
7. **Platform approval by API is in story 8**, since delivery to internal platforms needs it. Its interface is in story 10.

---

## Phase 1: Setup

**Purpose**: The app exists, can be enabled and is known to the repository's tools.

- [X] T001 Prepare the environment: run `git submodule update --init`, check that `php --version` is 8.3 or later, and run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests` and the same for `apps/files_trashbin/tests` to record the results before any change
- [X] T002 Create the app skeleton: `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, namespace `LegalHold`, type `filesystem`, no `<navigation>` entry because the menu entry depends on the user, see T052), `apps/legal_hold/img/app.svg`, `apps/legal_hold/img/app-dark.svg` and an empty `apps/legal_hold/lib/AppInfo/Application.php` implementing `IBootstrap`, following `apps/webhook_listeners`
- [X] T003 Create `apps/legal_hold/composer/composer.json` and `apps/legal_hold/composer/autoload.php` like those of `apps/webhook_listeners/composer`, then generate `apps/legal_hold/composer/composer/` with `build/autoloaderchecker.sh`
- [X] T004 Register the app in `core/shipped.json` (`shippedApps` only, not `defaultEnabled`), `.gitignore`, `psalm.xml` (sources and tests), `REUSE.toml`, `.tx/config`, `.github/CODEOWNERS` (`@nextcloud/server-backend` until the contributor names owners) and in the app list of `build/integration/features/provisioning-v1.feature`
- [X] T005 [P] Create minimal entry points `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/notice.ts` and `apps/legal_hold/src/settings-admin.ts`, add them to `vite.config.ts` as `main`, `notice` and `settings-admin`, and check that `npm run build` succeeds
- [X] T006 [P] Add the Behat suite `legal_hold` to `build/integration/behat.php`, the folder `build/integration/legal_hold_features/`, the matrix entry in `.github/workflows/integration-sqlite.yml`, and `build/integration/features/bootstrap/LegalHoldContext.php` with steps to enable the app, appoint a manager group, open a case, add a custodian and run cron

**Checkpoint**: `occ app:enable legal_hold` works, and the app is off on a new installation (FR-064).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, access check, log and basic settings that every story uses.

**⚠️ CRITICAL**: No user story can be completed before this phase, except the changes in sibling components (T020 to T029, T087 to T089), which do not depend on it.

### Tests

- [X] T007 [P] Write `apps/legal_hold/tests/Access/CaseAccessTest.php`: every role from [contracts/http-api.md](contracts/http-api.md) against open, closed, deleted and unknown cases; identical exception for unknown and forbidden; removed member, removed manager role and disabled owner lose access on the next call (FR-005, FR-007)
- [X] T008 [P] Write `apps/legal_hold/tests/Service/CaseLogTest.php`: row in the same transaction, action fails if the row cannot be written, audit event only after commit, line breaks removed from audit messages, mapper refuses `update` and `delete`
- [X] T009 [P] Write `apps/legal_hold/tests/Service/SettingsServiceTest.php` (defaults, limits, unknown groups refused) and `apps/legal_hold/tests/Controller/AdminControllerTest.php` (only instance admins, not delegated admins or managers)

### Implementation

- [X] T010 Create the migration for all 18 tables in `apps/legal_hold/lib/Migration/Version1000Date20261226000000.php` with the columns, unique keys and indexes of [data-model.md](data-model.md). Smallint enums get PHP backed enums in `apps/legal_hold/lib/Db/` with the entity that uses them. Give indexes explicit names, and respect `MigrationService::ensureOracleConstraints()` (for example, booleans must be nullable)
- [X] T011 [P] Create entity and mapper for cases in `apps/legal_hold/lib/Db/LegalCase.php` (`case` is reserved in PHP) and `apps/legal_hold/lib/Db/LegalCaseMapper.php`, including `lockForUpdate()`. Fields defined in [data-model.md](data-model.md): `legalhold_cases.public_id`, `legalhold_cases.name`, `legalhold_cases.matter_number`, `legalhold_cases.description`, `legalhold_cases.owner_uid`, `legalhold_cases.status`, `legalhold_cases.default_hold_type`, `legalhold_cases.notice_text`, `legalhold_cases.created_at`, `legalhold_cases.closed_at`, `legalhold_cases.deleted_at`
- [X] T012 [P] Create `apps/legal_hold/lib/Db/Member.php`, `MemberMapper.php`, `ScopeEntry.php`, `ScopeEntryMapper.php`, `Custodian.php` and `CustodianMapper.php` in `apps/legal_hold/lib/Db/`. Fields defined in [data-model.md](data-model.md): `legalhold_members.case_id`, `legalhold_members.uid`, `legalhold_members.added_by`, `legalhold_members.added_at`; Fields defined in [data-model.md](data-model.md): `legalhold_scope.case_id`, `legalhold_scope.type`, `legalhold_scope.value`; Fields defined in [data-model.md](data-model.md): `legalhold_custodians.case_id`, `legalhold_custodians.uid`, `legalhold_custodians.hold_type`, `legalhold_custodians.active_key`, `legalhold_custodians.placed_by`, `legalhold_custodians.placed_at`, `legalhold_custodians.released_at`, `legalhold_custodians.notice_sent_at`, `legalhold_custodians.notice_text`, `legalhold_custodians.email_status`, `legalhold_custodians.acknowledged_at`, `legalhold_custodians.next_reminder_at`
- [X] T013 [P] Create `apps/legal_hold/lib/Db/LogEntry.php` and `apps/legal_hold/lib/Db/LogEntryMapper.php`, whose `update()` and `delete()` throw. Fields defined in [data-model.md](data-model.md): `legalhold_log.case_id`, `legalhold_log.case_public_id`, `legalhold_log.actor_uid`, `legalhold_log.action`, `legalhold_log.custodian_uid`, `legalhold_log.reference`, `legalhold_log.details`, `legalhold_log.created_at`
- [X] T014 Implement `apps/legal_hold/lib/Service/SettingsService.php` on `IAppConfig` with typed getters and validated setters. Fields defined in [data-model.md](data-model.md): `App settings.manager_groups`, `App settings.default_hold_type`, `App settings.notice_template`, `App settings.reminder_days_open`, `App settings.reminder_days_acknowledged`, `App settings.export_retention_days`, `App settings.cleanup_hour`, `App settings.low_space_bytes`, `App settings.low_space_percent`. Changes go to the audit log as `legal_hold.settings.changed`
- [X] T015 Implement `apps/legal_hold/lib/Access/CaseAccess.php`, `apps/legal_hold/lib/Access/Role.php` and the exceptions in `apps/legal_hold/lib/Exception/`; read the case, membership and manager groups anew for each request
- [X] T016 Implement `apps/legal_hold/lib/Service/CaseLog.php` per [contracts/case-log.md](contracts/case-log.md) and R20, collecting `CriticalActionPerformedEvent`s and dispatching them after the commit
- [X] T017 Implement `apps/legal_hold/lib/Controller/ALegalHoldOCSController.php` and `apps/legal_hold/lib/Middleware/ErrorMiddleware.php`, which turn the app's exceptions into the `code` and `message` answers of [contracts/http-api.md](contracts/http-api.md), and handle `limit` and `cursor`; register the middleware in `apps/legal_hold/lib/AppInfo/Application.php`; cover it in `apps/legal_hold/tests/Middleware/ErrorMiddlewareTest.php`
- [X] T018 Implement `GET` and `PUT /admin/settings` with password confirmation in `apps/legal_hold/lib/Controller/AdminController.php`
- [X] T019 Implement `apps/legal_hold/lib/Settings/AdminSection.php` and `apps/legal_hold/lib/Settings/Admin.php` (`ISettings`, not `IDelegatedSettings`, R19), register them in `apps/legal_hold/appinfo/info.xml`, and build the choice of manager groups in `apps/legal_hold/src/views/AdminSettings.vue`, with a note that group administrators can thereby appoint managers

**Checkpoint**: An instance admin can appoint a manager group; T007, T008 and T009 pass.

---

## Phase 3: User Story 1 - Open a case and preserve custodians' files (Priority: P1) 🎯 MVP

**Goal**: A manager opens a case and places an account on hold. From then on, no content in its home is lost until the last hold ends.

**Independent Test**: Hold an account; delete, overwrite, purge and expire files; compare the SHA-256 of all preserved copies with the originals. Release the hold, run the cleanup and check that the copies are gone.

**⚠️** Do not offer holds to users before T056 has passed. "On hold" without preservation is worse than no feature.

### Changes in sibling components (separate pull requests, plan slices 1–4)

- [X] T020 [P] [US1] Extend `apps/files_versions/tests/StorageTest.php`, `apps/files_versions/tests/VersioningTest.php` and `apps/files_versions/tests/Versions/VersionManagerTest.php`, and create `apps/files_versions/tests/Sabre/VersionFileTest.php`: with a storage wrapper refusing `unlink` and writes, cache entry, version entity and current file (also encrypted) stay usable for deletion, both expiry paths and restore; an aborted restore changes nothing; DAV reports failed restores
- [X] T021 [US1] Fix deletion in `apps/files_versions/lib/Storage.php`: `deleteVersion()` returns the result of `unlink()` and removes the cache entry only on success; `deleteRevision()` throws on failure; `delete()`, `expire()` and `expireOlderThanMaxForUser()` delete the version entity only after the file is really gone, and count freed space only then (R6)
- [X] T022 [US1] Add `apps/files_versions/lib/Events/BeforeVersionRestoredEvent.php` and dispatch it in `rollback()` of `apps/files_versions/lib/Versions/VersionManager.php` before the backend is called; `AbortedEventException` makes `rollback()` return `false`
- [X] T023 [US1] Report failed restores: `apps/files_versions/lib/Sabre/VersionFile.php` throws when `rollback()` returns `false`, and `rollback()` in `apps/files_versions/lib/Storage.php` puts the previous cache values of the current file back when copying fails (depends on T021, T022)
- [X] T024 [P] [US1] Extend `apps/files_trashbin/tests/StorageTest.php` and `apps/files_trashbin/tests/TrashbinTest.php`: a refused purge of one item, of its versions and of the whole trash keeps the trash rows, reports an error over DAV, and the items can still be restored
- [X] T025 [US1] Change the wrapper priority from 1 to 0 in `setupStorage()` of `apps/files_trashbin/lib/Storage.php` and in `apps/files_trashbin/lib/Listener/EventListener.php` (R3)
- [X] T026 [US1] In `apps/files_trashbin/lib/Trashbin.php`, make `delete()`, `deleteVersions()` and `deleteAll()` check that nodes are gone before removing trash rows, dispatching `NodeDeletedEvent` or recreating folders, and signal failure with an ordinary exception; check that `apps/files_trashbin/lib/Sabre/TrashRoot.php` and `apps/files_trashbin/lib/Sabre/AbstractTrash.php` pass it on, and that `deleteExpiredFiles()` continues with the next item
- [X] T027 [P] [US1] Add `lib/public/App/Events/BeforeAppDisabledEvent.php` (`@since 36.0.0`) and dispatch it at the start of `disableApp()` in `lib/private/App/AppManager.php`, before any state changes; test in `tests/lib/App/AppManagerTest.php` that a throwing listener leaves the app enabled
- [X] T028 [US1] Return the hint of a `HintException` from `disableApp()` to the administrator in `apps/provisioning_api/lib/Controller/AppsController.php` and `apps/appstore/lib/Controller/ApiController.php`, check that `core/Command/App/Disable.php` prints it, and add a test to `apps/provisioning_api/tests/Controller/AppsControllerTest.php` (depends on T027)
- [X] T029 [P] [US1] Turn a `HintException` from `$targetUser->delete()` into an `OCSException` with its hint in `deleteUser()` of `apps/provisioning_api/lib/Controller/UsersController.php`, with a test in `apps/provisioning_api/tests/Controller/UsersControllerTest.php`

### Tests

- [X] T030 [P] [US1] Write `apps/legal_hold/tests/Storage/EncryptedStreamTest.php` and `apps/legal_hold/tests/Storage/BlobStoreTest.php`: empty files, exact chunk boundaries, large streams with constant memory; truncated, reordered, exchanged and changed chunks are detected; identical content of one account is stored once, of two accounts twice; crashed `writing` rows are cleaned up
- [X] T031 [P] [US1] Write `apps/legal_hold/tests/Preservation/HoldGuardTest.php`: read inside a transaction, no cache between calls, a failed lookup counts as held, exact user ID
- [X] T032 [P] [US1] Write `apps/legal_hold/tests/Preservation/PreservationStorageTest.php` with one case for every row of the operations and failure tables in [contracts/preservation.md](contracts/preservation.md), on local and object storage, including `.part` files, folders with unscanned files, moves out through `SharedStorage`, `completeChunkedWrite()`, and accounts not on hold
- [X] T033 [P] [US1] Write `apps/legal_hold/tests/Preservation/WrapperOrderTest.php`: order of the full wrapper stack with encryption on and off, and readable copies when encryption is on (R3)
- [X] T034 [P] [US1] Write `apps/legal_hold/tests/BackgroundJob/CleanupTest.php` and `apps/legal_hold/tests/BackgroundJob/StorePendingCopiesTest.php`: two overlapping holds, release and new hold during the cleanup, reused content, repeated runs, log wording "no longer kept for this case"
- [X] T035 [P] [US1] Write `apps/legal_hold/tests/Service/CaseServiceTest.php` and `apps/legal_hold/tests/Service/CustodianServiceTest.php`: who may open cases, defaults, active only once per case, disabled accounts accepted and preserved (FR-010), new row after removal, closing releases all, refused with per-user encryption keys, simultaneous close and add
- [X] T036 [P] [US1] Write `build/integration/legal_hold_features/preservation.feature` following quickstart scenarios 1 and 3: DAV delete, overwrite, chunked upload, folder delete, purge, version delete and restore, `trashbin:expire`, `versions:expire`, a sharing recipient deleting, moving out, `files:transfer-ownership`

### Implementation: storage and preservation

- [X] T037 [US1] Implement chunked AES-256-GCM encryption as streams in `apps/legal_hold/lib/Storage/EncryptedStream.php`, authenticating object ID, chunk index and final-chunk marker (R8)
- [X] T038 [US1] Implement `apps/legal_hold/lib/Storage/BlobStore.php` on `IAppData`, with `apps/legal_hold/lib/Db/Blob.php` and `apps/legal_hold/lib/Db/BlobMapper.php`: write from a stream with SHA-256 on the way, read, delete with the key cleared first, row lock when content is reused. Fields defined in [data-model.md](data-model.md): `legalhold_blobs.kind`, `legalhold_blobs.uid`, `legalhold_blobs.dedup_key`, `legalhold_blobs.state`, `legalhold_blobs.sha256`, `legalhold_blobs.size`, `legalhold_blobs.wrapped_key`, `legalhold_blobs.created_at` (depends on T037)
- [X] T039 [P] [US1] Create `apps/legal_hold/lib/Db/PreservedCopy.php`, `PreservedCopyMapper.php`, `CopyLink.php` and `CopyLinkMapper.php` in `apps/legal_hold/lib/Db/`. The only permitted update is `pending → stored`. Every query for a case joins the links of its active custodian row (FR-022). Fields defined in [data-model.md](data-model.md): `legalhold_copies.uid`, `legalhold_copies.file_id`, `legalhold_copies.source_file_id`, `legalhold_copies.origin`, `legalhold_copies.path`, `legalhold_copies.name`, `legalhold_copies.path_hash`, `legalhold_copies.mimetype`, `legalhold_copies.size`, `legalhold_copies.mtime`, `legalhold_copies.created`, `legalhold_copies.etag`, `legalhold_copies.reason`, `legalhold_copies.actor_uid`, `legalhold_copies.state`, `legalhold_copies.blob_id`, `legalhold_copies.preserved_at`; Fields defined in [data-model.md](data-model.md): `legalhold_copy_links.copy_id`, `legalhold_copy_links.custodian_id`
- [X] T040 [US1] Implement `apps/legal_hold/lib/Preservation/HoldGuard.php` (R5), including a note for the current request of content already preserved before a version restore
- [X] T041 [US1] Implement `apps/legal_hold/lib/Preservation/CopyRecorder.php`: store content, or record it as `pending`, and link it to all active custodian rows in one transaction; recognise content already stored for the same holds; complete `pending` copies on demand (depends on T038, T039, T040)
- [X] T042 [US1] Implement `apps/legal_hold/lib/Preservation/PreservationStorage.php` with every operation of [contracts/preservation.md](contracts/preservation.md), defining `completeChunkedWrite()` explicitly and walking folders with `opendir()` on the storage. On mounts other than homes, handle only `moveFromStorage()` from a held home, also through jails (R2, R4)
- [X] T043 [US1] Register the wrapper with priority 1 for `BeforeFileSystemSetupEvent` in `apps/legal_hold/lib/Listener/FileSystemSetupListener.php` and `apps/legal_hold/lib/AppInfo/Application.php` (depends on T042, T025)
- [X] T044 [US1] Implement `apps/legal_hold/lib/Listener/BeforeVersionRestoredListener.php`, which preserves the current content and aborts the restore on failure, and register it in `apps/legal_hold/lib/AppInfo/Application.php` (depends on T022, T041)
- [X] T045 [US1] Implement `apps/legal_hold/lib/BackgroundJob/StorePendingCopies.php` for every cron pass, reading directly from the storage without locks or events, and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T046 [US1] Implement `apps/legal_hold/lib/BackgroundJob/Cleanup.php` per the section "Cleanup" of [contracts/preservation.md](contracts/preservation.md), once a day at the configured hour, and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T047 [US1] Implement `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php` (runs before the listener of `files_trashbin`, neutral `HintException`) and `apps/legal_hold/lib/Listener/BeforeAppDisabledListener.php`, register them, and test both in `apps/legal_hold/tests/Listener/BlockingListenersTest.php` (R10, FR-025; depends on T027)
- [X] T048 [US1] Implement `apps/legal_hold/lib/SetupChecks/SystemCron.php` and `apps/legal_hold/lib/SetupChecks/EncryptionMode.php` with tests in `apps/legal_hold/tests/SetupChecks/`, and register them (R8, R14)

### Implementation: cases and custodians

- [X] T049 [US1] Implement creating, changing, listing and closing in `apps/legal_hold/lib/Service/CaseService.php`; closing requires confirmation and releases all custodians in one transaction holding the lock on the case row
- [X] T050 [US1] Implement adding, listing and removing custodians in `apps/legal_hold/lib/Service/CustodianService.php`: until story 4 only by owner or instance admin; the hold is reported only after the commit (FR-014); the answer never mentions other cases (FR-013); refused if files cannot be read in the background (R8)
- [X] T051 [US1] Implement the routes for listing, opening, reading, changing and closing cases and reading the log in `apps/legal_hold/lib/Controller/CaseController.php`, and `GET`, `POST`, `DELETE` for custodians in `apps/legal_hold/lib/Controller/CustodianController.php`, per [contracts/http-api.md](contracts/http-api.md), with controller tests in `apps/legal_hold/tests/Controller/CaseControllerTest.php` and `CustodianControllerTest.php`
- [X] T052 [US1] Implement `apps/legal_hold/lib/Controller/PageController.php` and the menu entry through `INavigationManager` in `apps/legal_hold/lib/AppInfo/Application.php`, only for managers, instance admins and people on a case; everyone else gets the standard "not found" page
- [X] T053 [US1] Build `apps/legal_hold/src/views/CaseList.vue`, `CaseOverview.vue` and `Log.vue` in `apps/legal_hold/src/views/`, `apps/legal_hold/src/services/api.ts`, `apps/legal_hold/src/components/CreateCaseDialog.vue` and `apps/legal_hold/src/components/AddCustodianDialog.vue`, with the scope of holds stated (FR-026) and confirmation that copies may be permanently removed that night (FR-023); add Vitest files next to the sources
- [X] T054 [US1] Implement `occ legal_hold:accounts:list` in `apps/legal_hold/lib/Command/ListAccounts.php` per [contracts/cli.md](contracts/cli.md), with a test in `apps/legal_hold/tests/Command/ListAccountsTest.php`; register it in `apps/legal_hold/appinfo/info.xml`
- [X] T055 [US1] Write `apps/legal_hold/tests/Preservation/LargeScaleTest.php` (group `SLOWDB`): 10,000 files deleted, overwritten, moved, purged and expired directly after the hold, all contents recovered with matching checksums (SC-001)
- [X] T056 [US1] Run `build/integration/legal_hold_features/preservation.feature` and scenarios 1 and 3 of `specs/001-legal-hold-ediscovery/quickstart.md` on SQLite and PostgreSQL, with encryption on, and with S3 as primary storage; fix all deviations and record the results in the pull request

**Checkpoint**: Preservation works on its own. Not yet for real users: notices, silence and members follow in stories 2 to 4.

---

## Phase 4: User Story 2 - Send, acknowledge and follow up hold notices (Priority: P1)

**Goal**: Notified custodians get their notice at once, can acknowledge it and are reminded.

**Independent Test**: Add a notified custodian, check notification and email, acknowledge as that person, and move the clock to check the reminders.

### Tests

- [X] T057 [P] [US2] Write `apps/legal_hold/tests/Service/NoticeServiceTest.php`: content per FR-027, one notice per case, HTML in the team's text stays text, missing address, failed email with retries for 24 hours, no notice for silent holds
- [X] T058 [P] [US2] Write `apps/legal_hold/tests/BackgroundJob/SendRemindersTest.php` with a simulated clock: 14 and 90 days, changed intervals, no reminder after removal, change to silent or closing, no duplicate after a crash
- [X] T059 [P] [US2] Write `apps/legal_hold/tests/Controller/NoticeControllerTest.php`: other accounts and invented IDs get the same 404, opening does not acknowledge, acknowledging twice keeps the first time
- [X] T060 [P] [US2] Write `build/integration/legal_hold_features/notices.feature` following quickstart scenario 5

### Implementation

- [X] T061 [US2] Implement `apps/legal_hold/lib/Service/NoticeService.php` with `IMailer` and `INotificationManager`: send right after the commit, record the text sent and the email status, withdraw notices (R15). The text comes from the case or else from the instance template, and names the person who placed the hold (FR-031). It fills the notice fields of the custodian row cited in T012
- [X] T062 [US2] Implement `apps/legal_hold/lib/Notification/Notifier.php` and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T063 [US2] Call `NoticeService` in `apps/legal_hold/lib/Service/CustodianService.php` when a notified custodian is added or removed, and in `apps/legal_hold/lib/Service/CaseService.php` when a case is closed (depends on T061)
- [X] T064 [US2] Implement `apps/legal_hold/lib/BackgroundJob/SendReminders.php` (hourly, also retries failed emails) and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T065 [US2] Implement `POST /notices/{id}/acknowledge` and the page `GET /notice/{id}` in `apps/legal_hold/lib/Controller/NoticeController.php`; the page must work without access to the case and for guests
- [X] T066 [US2] Build the notice page in `apps/legal_hold/src/notice.ts` and `apps/legal_hold/src/views/Notice.vue`, and show the notice, email and acknowledgement status and an editor for the notice text in `apps/legal_hold/src/views/CaseOverview.vue`
- [X] T067 [US2] Add notice template, default hold type and reminder intervals to `apps/legal_hold/src/views/AdminSettings.vue`
- [X] T068 [US2] Run `build/integration/legal_hold_features/notices.feature` and scenario 5 of `specs/001-legal-hold-ediscovery/quickstart.md`, and measure that notices go out within 1 minute (SC-002)

**Checkpoint**: Notified holds are complete.

---

## Phase 5: User Story 3 - Hold someone silently (Priority: P1)

**Goal**: Nothing in Nextcloud lets a silent custodian find out about the hold.

**Independent Test**: Give two accounts identical content, hold one silently, perform the same actions in both, and compare everything the account holders can see.

### Tests

- [X] T069 [P] [US3] Write `build/integration/legal_hold_features/silence.feature`, comparing a held and an unheld account per quickstart scenario 2: PROPFIND, quota, trash, versions, tags, capabilities, activity, notifications, menu, and error messages, also after expiry and when preservation fails
- [X] T070 [P] [US3] Extend `apps/legal_hold/tests/Service/CustodianServiceTest.php`: silent custodian who is owner or member refused in every order and with simultaneous requests, warning for instance admins, both directions of type changes, no notice, reminder or email
- [X] T071 [P] [US3] Write `apps/legal_hold/tests/Controller/UniformAnswersTest.php`, which calls every route as someone not on the case and compares status, headers and body for existing and invented cases, items and notices; new routes must be added automatically by reading the route attributes (SC-004)

### Implementation

- [X] T072 [US3] Implement the rules of FR-012 in `apps/legal_hold/lib/Service/ConflictGuard.php`, called with the case row locked, and use it in `apps/legal_hold/lib/Service/CustodianService.php`
- [X] T073 [US3] Add changing the hold type to `apps/legal_hold/lib/Service/CustodianService.php` (`confirmNotice`, FR-033) and `confirmAdmin` when adding, and `PUT /cases/{case}/custodians/{userId}` to `apps/legal_hold/lib/Controller/CustodianController.php`, per [contracts/http-api.md](contracts/http-api.md)
- [X] T074 [US3] Add the hold type, the warnings for instance admins and for both directions of change to `apps/legal_hold/src/components/AddCustodianDialog.vue` and `apps/legal_hold/src/components/ChangeHoldTypeDialog.vue`
- [X] T075 [US3] Remove every difference found by T069 in `apps/legal_hold/lib/Preservation/` and `apps/legal_hold/lib/Listener/`, and check that refused operations give the same DAV error as a full disk (R5)
- [X] T076 [US3] Run `build/integration/legal_hold_features/silence.feature` and scenario 2 of `specs/001-legal-hold-ediscovery/quickstart.md`, including the timing comparison for 1, 100 and 10,000 files, and record the numbers in the pull request (SC-003)

**Checkpoint**: Silent holds are safe to use.

---

## Phase 6: User Story 4 - Let paralegals and outside counsel work on the case (Priority: P1)

**Goal**: Members, including guests, add custodians themselves, but only from the scope set by the owner.

**Independent Test**: Set a scope, sign in as a guest member, and check that only people in the scope can be found and added.

### Tests

- [X] T077 [P] [US4] Write `apps/legal_hold/tests/Access/CustodianScopeTest.php`: users, groups, empty scope, group left before adding, outside and unknown accounts give the same answer and log entry; search by name, email and user ID; no route around it (FR-009)
- [X] T078 [P] [US4] Write `apps/legal_hold/tests/Service/MemberServiceTest.php`: silent custodian refused, only owner and instance admin, instance admin joining is logged, removal takes effect on the next request
- [X] T079 [P] [US4] Write `build/integration/legal_hold_features/roles.feature` following quickstart scenario 4, with a guest account in `build/integration/guests_features/legal_hold.feature`

### Implementation

- [X] T080 [US4] Implement `apps/legal_hold/lib/Service/MemberService.php` using `ConflictGuard`, and the member routes in `apps/legal_hold/lib/Controller/MemberController.php`
- [X] T081 [US4] Implement `apps/legal_hold/lib/Access/CustodianScope.php` (check and limited search) and the scope and `custodian-candidates` routes in `apps/legal_hold/lib/Controller/ScopeController.php`
- [X] T082 [US4] Let members add and remove custodians in `apps/legal_hold/lib/Service/CustodianService.php`, checked by `CustodianScope`, with `custodian.refused` logged; instance admins must join first (depends on T081)
- [X] T083 [US4] Remove memberships, scope entries and manager appointments of deleted accounts and groups in `apps/legal_hold/lib/Listener/IdentityDeletedListener.php`, with a test in `apps/legal_hold/tests/Listener/IdentityDeletedListenerTest.php` (R10)
- [X] T084 [US4] Build `apps/legal_hold/src/components/MemberList.vue`, `ScopeEditor.vue` and `CustodianPicker.vue` in `apps/legal_hold/src/components/`, include them in `apps/legal_hold/src/views/CaseOverview.vue`, and hide what the role does not allow
- [X] T085 [US4] Write `tests/playwright/e2e/legal_hold/case.spec.ts` with a page object in `tests/playwright/support/sections/LegalHoldPage.ts`: open a case, set the scope, add a member, and add custodians as that member
- [X] T086 [US4] Run `build/integration/legal_hold_features/roles.feature` and scenario 4 of `specs/001-legal-hold-ediscovery/quickstart.md`, and time the task of SC-005

**Checkpoint**: All P1 stories are complete. This is the smallest scope for the beta.

---

## Phase 7: User Story 5 - Search across custodians (Priority: P2)

**Goal**: Search the files, calendars and contacts of all custodians in the background, with an honest statement of completeness.

**Independent Test**: Search accounts with known content and compare the result set with the expected list; make a source fail and check that the custodian is *incomplete*.

### Changes in the search providers (separate pull request, plan slice 5)

- [X] T087 [P] [US5] Report missing data in `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` per the table in R13, test-first in `apps/dav/tests/unit/CalDAV/Search/CalendarAccountScopedSearchProviderTest.php`
- [X] T088 [P] [US5] Report missing data in `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php` per R13, test-first in `apps/dav/tests/unit/CardDAV/Search/ContactAccountScopedSearchProviderTest.php`
- [X] T089 [P] [US5] Report mounts that failed to load in `apps/files/lib/Search/FileAccountScopedSearchProvider.php` per R13, test-first in `apps/files/tests/Search/FileAccountScopedSearchProviderTest.php`

### Tests

- [X] T090 [P] [US5] Write `apps/legal_hold/tests/Item/ItemReferenceTest.php`, pinning the table and parsing rules of [contracts/item-reference.md](contracts/item-reference.md), including the 4,000-byte limit and invalid UTF-8
- [X] T091 [P] [US5] Write `apps/legal_hold/tests/Search/ConditionValidatorTest.php`: every operator per type, `path` and `shared_externally` limits, unknown fields, modification date on calendars, content search without full-text search
- [X] T092 [P] [US5] Write `apps/legal_hold/tests/Search/SearchRunnerTest.php`: several pages, item deleted between two pages, restart limit, every kind of exception gives `incomplete`, custodian removed or case closed while running, cancelled, resumed after a crash, disabled accounts searched like any other (FR-010)
- [X] T093 [P] [US5] Write `apps/legal_hold/tests/Search/CopySearchTest.php`: every searchable property, copies of another case never found, "content not checked" mark

### Implementation

- [X] T094 [US5] Implement `apps/legal_hold/lib/Item/ItemReference.php` (parse, encode, canonical form, hash)
- [X] T095 [P] [US5] Create `apps/legal_hold/lib/Db/Search.php`, `SearchMapper.php`, `SearchStatus.php`, `SearchStatusMapper.php`, `SearchResult.php` and `SearchResultMapper.php` in `apps/legal_hold/lib/Db/`. Fields defined in [data-model.md](data-model.md): `legalhold_searches.case_id`, `legalhold_searches.name`, `legalhold_searches.created_by`, `legalhold_searches.created_at`, `legalhold_searches.status`, `legalhold_searches.query`, `legalhold_searches.heartbeat_at`, `legalhold_searches.finished_at`; Fields defined in [data-model.md](data-model.md): `legalhold_search_status.search_id`, `legalhold_search_status.uid`, `legalhold_search_status.source`, `legalhold_search_status.status`, `legalhold_search_status.reason`, `legalhold_search_status.count`, `legalhold_search_status.duration_ms`; Fields defined in [data-model.md](data-model.md): `legalhold_results.search_id`, `legalhold_results.reference`, `legalhold_results.reference_hash`, `legalhold_results.uid`, `legalhold_results.source`, `legalhold_results.owner`, `legalhold_results.title`, `legalhold_results.copy_id`, `legalhold_results.content_unchecked`, `legalhold_results.properties`
- [X] T096 [US5] Implement `apps/legal_hold/lib/Search/ConditionValidator.php` and the list of sources with allowed operators (FR-035)
- [X] T097 [US5] Implement `apps/legal_hold/lib/Search/CopySearch.php` on `PreservedCopyMapper` (FR-037)
- [X] T098 [US5] Implement `apps/legal_hold/lib/Search/SearchRunner.php` and `apps/legal_hold/lib/BackgroundJob/RunSearch.php`: pages of 1,000 with one overlapping row, checks of case and custodian for each page, heartbeat (R13, R14; depends on T094, T095, T097)
- [X] T099 [US5] Implement `apps/legal_hold/lib/BackgroundJob/RequeueStale.php` for searches, register it in `apps/legal_hold/appinfo/info.xml`, and test it in `apps/legal_hold/tests/BackgroundJob/RequeueStaleTest.php`
- [X] T100 [US5] Implement the routes under "Search and result sets" of [contracts/http-api.md](contracts/http-api.md) in `apps/legal_hold/lib/Service/SearchService.php` and `apps/legal_hold/lib/Controller/SearchController.php`, except the tag filter (T115), with tests in `apps/legal_hold/tests/Controller/SearchControllerTest.php`
- [X] T101 [US5] Build `apps/legal_hold/src/views/Search.vue`, `apps/legal_hold/src/components/ConditionBuilder.vue` and `apps/legal_hold/src/components/ResultList.vue`: conditions per source, results by custodian, incomplete custodians prominent with reason, marks for preserved copies; add Vitest files
- [X] T102 [US5] Write `build/integration/legal_hold_features/search.feature`, including an unavailable external storage, and run it with quickstart scenario 6, steps 1 and 2 (SC-006)

**Checkpoint**: Searching works without the viewer or export.

---

## Phase 8: User Story 6 - Review items in place (Priority: P2)

**Goal**: Open an item by reference, see preview, properties, versions and sharing, tag and download it, without leaving a trace.

**Independent Test**: Open references of a custodian and of someone who is not a custodian of the case; only the first opens.

### Tests

- [X] T103 [US6] Check first whether `IPreview` accepts nodes in app data (R11), with `apps/legal_hold/tests/Item/PreviewServiceTest.php`; if not, use the fallback of R11 in T110 and record the result in `specs/001-legal-hold-ediscovery/research.md`
- [X] T104 [P] [US6] Write `apps/legal_hold/tests/Item/ItemResolverTest.php`: every step and answer of [contracts/item-reference.md](contracts/item-reference.md), `IUserManager` never called for non-custodians, instance admin not on the case refused, latest copy of this case only
- [X] T105 [P] [US6] Write `apps/legal_hold/tests/Item/EvidenceReaderTest.php`: no lock, no event, no change of dates; overwriting during a read works and never yields mixed content
- [X] T106 [P] [US6] Write `apps/legal_hold/tests/Controller/ItemFileControllerTest.php`: headers for HTML, SVG and PDF, log row before the first byte, access removed, closed case
- [X] T107 [P] [US6] Write `apps/legal_hold/tests/Service/TagServiceTest.php`: built-in tags cannot be removed, tags of other cases invisible and refused

### Implementation

- [X] T108 [US6] Implement `apps/legal_hold/lib/Item/EvidenceReader.php` for live files, versions and preserved copies, and for calendar entries and contacts through their providers (R11)
- [X] T109 [US6] Implement `apps/legal_hold/lib/Item/ItemResolver.php` as the only way from a reference to an item (FR-040, FR-041; depends on T108, T094)
- [X] T110 [US6] Implement `apps/legal_hold/lib/Item/PreviewService.php`, which returns raster images only and removes its temporary nodes (depends on T103)
- [X] T111 [P] [US6] Create `apps/legal_hold/lib/Db/Tag.php`, `TagMapper.php`, `TagItem.php` and `TagItemMapper.php` in `apps/legal_hold/lib/Db/`. Fields defined in [data-model.md](data-model.md): `legalhold_tags.case_id`, `legalhold_tags.name`, `legalhold_tags.builtin`; Fields defined in [data-model.md](data-model.md): `legalhold_tag_items.tag_id`, `legalhold_tag_items.case_id`, `legalhold_tag_items.reference`, `legalhold_tag_items.reference_hash`, `legalhold_tag_items.tagged_by`, `legalhold_tag_items.tagged_at`
- [X] T112 [US6] Implement `apps/legal_hold/lib/Service/TagService.php`, create the built-in tags in `apps/legal_hold/lib/Service/CaseService.php`, and add them on first use to cases opened before this story was installed
- [X] T113 [US6] Implement the item and tag routes in `apps/legal_hold/lib/Controller/ItemController.php` and `apps/legal_hold/lib/Controller/TagController.php`, with the checksum of the files source as `clientChecksum` (FR-048)
- [X] T114 [US6] Implement preview and download in `apps/legal_hold/lib/Controller/ItemFileController.php` with the headers of [contracts/http-api.md](contracts/http-api.md) (FR-044), and the item page address in `apps/legal_hold/lib/Controller/PageController.php`
- [X] T115 [US6] Add filtering by tag to `apps/legal_hold/lib/Db/SearchResultMapper.php` and `apps/legal_hold/lib/Controller/SearchController.php`, and tags to `apps/legal_hold/src/components/ResultList.vue`
- [X] T116 [US6] Build `apps/legal_hold/src/views/Item.vue` and `apps/legal_hold/src/components/TagPicker.vue`: reference to copy, preserved-copy label with date, versions, sharing, client checksum labelled as supplied by the client, all metadata as plain text; add Vitest files
- [X] T117 [US6] Write `build/integration/legal_hold_features/review.feature` (foreign and invented references, deleted file, tags of two cases) and extend `build/integration/legal_hold_features/silence.feature` with reviewing, previewing and downloading
- [X] T118 [US6] Write `tests/playwright/e2e/legal_hold/review.spec.ts` with an HTML and an SVG file containing a script, and run quickstart scenario 6, step 3

**Checkpoint**: References open in place, also without a search.

---

## Phase 9: User Story 7 - Export with a load file (Priority: P2)

**Goal**: Export a result set or a list of references as a ZIP with load file and case log.

**Independent Test**: Export known items, compare `sha256sum` of the files with `loadfile.csv`, and account for every requested line.

### Tests

- [X] T119 [P] [US7] Write `apps/legal_hold/tests/Export/PathSanitizerTest.php`: every rule under "Names" of [contracts/export-format.md](contracts/export-format.md), including `..`, backslashes, reserved names, Unicode forms and custodian folders
- [X] T120 [P] [US7] Write `apps/legal_hold/tests/Export/LoadFileWriterTest.php`: exact columns and bytes, formula characters, `escaped_fields`, every reason, empty columns for `not_available`
- [X] T121 [P] [US7] Write `apps/legal_hold/tests/Export/ExportBuilderTest.php`: gaps, repeated references, result marked as preserved copy, custodian removed while running, case closed, too little space, resumed after a crash, exported plus gaps equals requested (SC-007)

### Implementation

- [X] T122 [US7] Check that `ZipStreamer` in `3rdparty` can write to a given stream with ZIP64 (R16), and record the result and any alternative in `specs/001-legal-hold-ediscovery/research.md`
- [X] T123 [P] [US7] Create `apps/legal_hold/lib/Db/Export.php`, `ExportMapper.php`, `ExportItem.php` and `ExportItemMapper.php` in `apps/legal_hold/lib/Db/`. Fields defined in [data-model.md](data-model.md): `legalhold_exports.case_id`, `legalhold_exports.created_by`, `legalhold_exports.created_at`, `legalhold_exports.status`, `legalhold_exports.item_count`, `legalhold_exports.gap_count`, `legalhold_exports.blob_id`, `legalhold_exports.size`, `legalhold_exports.heartbeat_at`, `legalhold_exports.expires_at`; Fields defined in [data-model.md](data-model.md): `legalhold_export_items.export_id`, `legalhold_export_items.position`, `legalhold_export_items.requested`, `legalhold_export_items.reference`, `legalhold_export_items.copy_id`, `legalhold_export_items.status`, `legalhold_export_items.reason`, `legalhold_export_items.exported_path`, `legalhold_export_items.sha256`, `legalhold_export_items.size`
- [X] T124 [P] [US7] Implement `apps/legal_hold/lib/Export/PathSanitizer.php`
- [X] T125 [P] [US7] Implement `apps/legal_hold/lib/Export/LoadFileWriter.php` and `apps/legal_hold/lib/Export/CaseLogWriter.php` with shared CSV output in `apps/legal_hold/lib/Export/CsvWriter.php`
- [X] T126 [US7] Implement `apps/legal_hold/lib/Export/ExportBuilder.php` and `apps/legal_hold/lib/BackgroundJob/BuildExport.php`: resolve every item through `ItemResolver`, copy it to a temporary file first, check the space needed, store the ZIP in `BlobStore` (depends on T122, T123, T124, T125, T109)
- [X] T127 [US7] Implement `apps/legal_hold/lib/BackgroundJob/ExpireExports.php` with a test in `apps/legal_hold/tests/BackgroundJob/ExpireExportsTest.php`, register it in `apps/legal_hold/appinfo/info.xml`, and add exports to `apps/legal_hold/lib/BackgroundJob/RequeueStale.php`
- [X] T128 [US7] Implement the export routes and the download, refusing expired exports, in `apps/legal_hold/lib/Service/ExportService.php` and `apps/legal_hold/lib/Controller/ExportController.php`, with tests in `apps/legal_hold/tests/Controller/ExportControllerTest.php`; inserting 50,000 rows must happen in batches
- [X] T129 [US7] Build `apps/legal_hold/src/views/Exports.vue` and `apps/legal_hold/src/components/ExportDialog.vue`: from ticked items, tag or pasted list, number of gaps, expiry date, and a note that the case log names silent custodians
- [X] T130 [US7] Write `build/integration/legal_hold_features/export.feature`, run quickstart scenario 6, steps 4 and 5, and record time, memory and temporary space for 50,000 references (SC-008)

**Checkpoint**: Hold to hand-over works with a manual download.

---

## Phase 10: User Story 9 - Close the case (Priority: P2)

**Goal**: Closing ends all work and leaves a readable record. Closed cases can be deleted; the log stays.

**Independent Test**: Close a case whose custodians are partly held by another case and check holds, access and log.

### Tests

- [X] T131 [P] [US9] Write `apps/legal_hold/tests/Service/CaseClosingTest.php`: queued and running searches and exports stop, every write and item route gives 409 apart from the exceptions in [contracts/http-api.md](contracts/http-api.md), deletion leaves log and case record, handover rules of FR-003 and FR-012
- [X] T132 [P] [US9] Write `build/integration/legal_hold_features/closing.feature` with a custodian held by two cases

### Implementation

- [X] T133 [US9] Cancel queued and running searches and exports when closing in `apps/legal_hold/lib/Service/CaseService.php`, and let `apps/legal_hold/lib/BackgroundJob/RunSearch.php` and `apps/legal_hold/lib/BackgroundJob/BuildExport.php` stop at the next item
- [X] T134 [US9] Implement deleting a closed case in `apps/legal_hold/lib/Service/CaseService.php` per the section "Removal" of [data-model.md](data-model.md), including exports and their content
- [X] T135 [US9] Implement handing over in `apps/legal_hold/lib/Service/CaseService.php` using `ConflictGuard`; instance admins can also hand over the case of a disabled owner
- [X] T136 [US9] Add `DELETE /cases/{case}` and `PUT /cases/{case}/owner` to `apps/legal_hold/lib/Controller/CaseController.php`
- [X] T137 [US9] Build `apps/legal_hold/src/components/CloseCaseDialog.vue`, `DeleteCaseDialog.vue` and `HandOverDialog.vue` in `apps/legal_hold/src/components/`, and make all views read-only for closed cases
- [X] T138 [US9] Run `build/integration/legal_hold_features/closing.feature`, and check that the copies are gone after the next cleanup and those of the other case remain (SC-010)

**Checkpoint**: All P2 stories are complete (feature freeze on 18 February 2027).

---

## Phase 11: User Story 8 - Deliver to a review platform (Priority: P3)

**Goal**: Deliver exports to WebDAV, S3-compatible or Relativity destinations without letting the server be used against internal systems.

**Independent Test**: Deliver to a public platform, an approved internal one and an unapproved internal one; only the last is refused, and it sees no connection.

### Tests

- [X] T139 [P] [US8] Write `apps/legal_hold/tests/Delivery/GuardedClientTest.php` with a listening socket, covering every item of "Required tests" in [contracts/outbound-connections.md](contracts/outbound-connections.md) (SC-009)
- [X] T140 [P] [US8] Write `apps/legal_hold/tests/Delivery/WebDavAdapterTest.php`, `S3AdapterTest.php` and `RelativityAdapterTest.php` in `apps/legal_hold/tests/Delivery/` against local test servers: test, upload, error answers, S3 never asking for credentials elsewhere
- [X] T141 [P] [US8] Write `apps/legal_hold/tests/Service/DestinationServiceTest.php` and `apps/legal_hold/tests/BackgroundJob/DeliverTest.php`: credentials never returned or logged, new credentials after changes, withdrawn approval, retry times, stop on expiry, removal and closing

### Implementation

- [X] T142 [P] [US8] Create `apps/legal_hold/lib/Db/Destination.php`, `DestinationMapper.php`, `Delivery.php`, `DeliveryMapper.php`, `Platform.php` and `PlatformMapper.php` in `apps/legal_hold/lib/Db/`. Fields defined in [data-model.md](data-model.md): `legalhold_destinations.case_id`, `legalhold_destinations.name`, `legalhold_destinations.type`, `legalhold_destinations.address`, `legalhold_destinations.options`, `legalhold_destinations.credentials`, `legalhold_destinations.on_premises`, `legalhold_destinations.created_by`, `legalhold_destinations.created_at`, `legalhold_destinations.removed_at`; Fields defined in [data-model.md](data-model.md): `legalhold_deliveries.export_id`, `legalhold_deliveries.destination_id`, `legalhold_deliveries.created_by`, `legalhold_deliveries.created_at`, `legalhold_deliveries.status`, `legalhold_deliveries.attempts`, `legalhold_deliveries.next_attempt_at`, `legalhold_deliveries.heartbeat_at`, `legalhold_deliveries.last_http_status`, `legalhold_deliveries.last_message`; Fields defined in [data-model.md](data-model.md): `legalhold_platforms.host`, `legalhold_platforms.port`, `legalhold_platforms.label`, `legalhold_platforms.approved_by`, `legalhold_platforms.approved_at`
- [X] T143 [US8] Implement `apps/legal_hold/lib/Delivery/GuardedClient.php` and `apps/legal_hold/lib/Delivery/ResponseSanitizer.php` per [contracts/outbound-connections.md](contracts/outbound-connections.md); no other class may open connections
- [X] T144 [US8] Implement `apps/legal_hold/lib/Service/PlatformService.php` and the `/admin/platforms` routes in `apps/legal_hold/lib/Controller/AdminController.php`, writing approval and withdrawal to the audit log (FR-054)
- [X] T145 [US8] Implement `apps/legal_hold/lib/Delivery/WebDavAdapter.php` with the interface `apps/legal_hold/lib/Delivery/IDeliveryAdapter.php` (R18; depends on T143)
- [X] T146 [US8] Implement `apps/legal_hold/lib/Delivery/S3Adapter.php` with the AWS SDK, a handler that calls `GuardedClient`, and static credentials only (R17; depends on T145 for the interface)
- [X] T147 [US8] Implement `apps/legal_hold/lib/Delivery/RelativityAdapter.php` (R18); offer the type only after the check with a partner's instance in T171 (depends on T145 for the interface)
- [X] T148 [US8] Implement `apps/legal_hold/lib/Service/DestinationService.php` and `apps/legal_hold/lib/Controller/DestinationController.php`: managing and testing destinations, 10 tests per user in 10 minutes (FR-052, FR-053, FR-057)
- [X] T149 [US8] Implement `apps/legal_hold/lib/BackgroundJob/Deliver.php` and `POST /cases/{case}/exports/{id}/deliveries` in `apps/legal_hold/lib/Controller/ExportController.php`, checking case, export, destination and approval before every attempt; add deliveries to `apps/legal_hold/lib/BackgroundJob/RequeueStale.php` (FR-058)
- [X] T150 [US8] Cancel deliveries on closing, make destinations unusable, and delete both with the case in `apps/legal_hold/lib/Service/CaseService.php`; extend `apps/legal_hold/tests/Service/CaseClosingTest.php`
- [X] T151 [US8] Build `apps/legal_hold/src/components/DestinationForm.vue` and `DeliveryStatus.vue` in `apps/legal_hold/src/components/`, include them in `apps/legal_hold/src/views/Exports.vue`, and show platform answers as plain text
- [X] T152 [US8] Write `build/integration/legal_hold_features/delivery.feature` and run quickstart scenario 7

**Checkpoint**: Exports can be delivered without a manual upload.

---

## Phase 12: User Story 10 - Administer the feature (Priority: P3)

**Goal**: Instance admins control the defaults, approve platforms and watch the space used.

**Independent Test**: Change each setting as an instance admin and check its effect; the same as an eDiscovery manager is refused.

### Tests

- [X] T153 [P] [US10] Write `apps/legal_hold/tests/BackgroundJob/CheckSpaceTest.php` and `apps/legal_hold/tests/SetupChecks/FreeSpaceTest.php`: both thresholds, unknown free space, one warning until the state changes
- [X] T154 [P] [US10] Write `apps/legal_hold/tests/Service/TelemetryServiceTest.php`: exactly the totals of FR-067, no names or IDs
- [X] T155 [P] [US10] Write `apps/legal_hold/tests/Command/ListCasesTest.php` and `apps/legal_hold/tests/Command/ListCustodiansTest.php` per [contracts/cli.md](contracts/cli.md)

### Implementation

- [X] T156 [US10] Implement `apps/legal_hold/lib/Service/StorageService.php`, `apps/legal_hold/lib/BackgroundJob/CheckSpace.php` (hourly, notifies instance admins through `apps/legal_hold/lib/Notification/Notifier.php`) and `apps/legal_hold/lib/SetupChecks/FreeSpace.php`, and register them (R8)
- [X] T157 [US10] Add `GET /admin/storage` to `apps/legal_hold/lib/Controller/AdminController.php`, extending `apps/legal_hold/tests/Controller/AdminControllerTest.php` (depends on T156)
- [X] T158 [US10] Implement `apps/legal_hold/lib/Command/ListCases.php` and `apps/legal_hold/lib/Command/ListCustodians.php`, and register them in `apps/legal_hold/appinfo/info.xml` (FR-066)
- [X] T159 [P] [US10] Implement `getTotals()` in `apps/legal_hold/lib/Service/TelemetryService.php` (R22)
- [X] T160 [US10] Complete `apps/legal_hold/src/views/AdminSettings.vue` with export retention, cleanup hour, space thresholds, approved platforms and storage per account
- [X] T161 [US10] Write `tests/playwright/e2e/legal_hold/admin.spec.ts` and run quickstart scenario 8

**Checkpoint**: All stories are complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T162 [P] Measure quickstart scenario 9 with the app on and off; at most 5 % difference (SC-011). Correct `apps/legal_hold/lib/Preservation/` if it is exceeded
- [X] T163 [P] Write `build/integration/legal_hold_features/log.feature`: the full journey, with every action of [contracts/case-log.md](contracts/case-log.md) in the case log and in `audit.log` (SC-012, FR-063)
- [X] T164 [P] Write `apps/legal_hold/tests/ArchitectureTest.php`: only `GuardedClient` opens connections, only `ItemResolver` and `SearchRunner` use the search providers' data for a case, only `LogEntryMapper` writes to `legalhold_log`
- [X] T165 [P] Check keyboard use, screen reader labels and contrast of all views in `apps/legal_hold/src/`, and correct them
- [X] T166 [P] Describe for administrators in `apps/legal_hold/README.md`: limits from the plan ("Known Limits"), system cron, encryption mode, space needed, allowing guests, what a group administrator of a manager group can do. The contributor can use this text for the admin manual, which is in another repository
- [X] T167 Run `apps/legal_hold/tests` on MySQL/MariaDB, PostgreSQL and Oracle through the CI configuration, and correct differences in `apps/legal_hold/lib/Db/` and `apps/legal_hold/lib/Migration/`
- [X] T168 Run `composer run cs:check`, `composer run psalm`, `npm run lint`, `npm run stylelint`, `build/autoloaderchecker.sh` and `bash build/openapi-checker.sh`, and correct all findings in `apps/legal_hold/` without adding to `build/psalm-baseline.xml`
- [X] T169 Review `apps/legal_hold/lib/Access/`, `Preservation/`, `Item/` and `Delivery/` in `apps/legal_hold/lib/` against the table "Security and Privacy Focus" in [plan.md](plan.md); give findings to the contributor, not to a public issue
- [X] T170 Check with the `files_retention` app that expired files disappear normally and their content is preserved, and record the result under R9 in `specs/001-legal-hold-ediscovery/research.md` (FR-024)
- [ ] T171 For the contributor: check Relativity delivery with a design partner (upload limit, multipart names, on-premises paths) and the full journey (SC-013); record the result under R18 in `specs/001-legal-hold-ediscovery/research.md`. If it fails, remove Relativity from the types offered in `apps/legal_hold/src/components/DestinationForm.vue` and `apps/legal_hold/lib/Service/DestinationService.php`
- [X] T172 Run all of `specs/001-legal-hold-ediscovery/quickstart.md` on a new instance built from the final state, and record deviations

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─> Foundational ─> US1 ─┬─> US2 ─> US3 ─> US4 ─> P1 complete (beta)
                              ├─> US5 ─> US6 ─> US7 ─> US9 ─> US8
                              └─> US10 (platform section and delivery totals after US8)
All stories ─> Polish
```

- **US1** needs only the foundation. Its sibling changes (T020 to T029) and those of US5 (T087 to T089) can start on day one.
- **US2, US3, US4** need US1. They can overlap, with two exceptions: T073 (US3) sends a notice when a hold becomes notified and therefore needs T061 (US2), and T080 (US4) needs T072 (US3).
- **US5** needs US1 for preserved copies.
- **US6** needs T094 and T100 from US5; the latter only for T115. The plan lists references before search. Here `ItemReference` moves to US5, and the resolver stays in US6, so that each story can be tested alone.
- **US7** needs the resolver (US6) and result sets (US5).
- **US9** needs US5 and US7 for the work to cancel. **US8** needs US7, and T150 needs US9.
- **US10** needs US1 for storage, and T144 (US8) for the platform section of T160. The median search duration and delivery totals of T159 need US5 and US8.

### Within a story

Tests first, then entities, services, controllers and interface. The last task of each story validates it as a whole. Tasks changing `Application.php`, `info.xml`, `CaseService.php`, `CustodianService.php`, `RequeueStale.php`, `AdminController.php` or `CaseOverview.vue` are not marked [P] and must not run at the same time.

### Pull requests

One concern for each pull request, following the slices in [plan.md](plan.md):

| Plan slice | Tasks |
|---|---|
| 1 `files_versions` | T020–T023 |
| 2 `files_trashbin` | T024–T026 |
| 3 Core | T027, T028 |
| 4 `provisioning_api` | T029 |
| 5 Search providers | T087–T089 |
| 6 Skeleton | T002–T019 |
| 7 Preservation | T030–T034, T037–T048 (split: storage, wrapper, jobs), T055 |
| 8 Custodians and cases | T035, T036, T049–T054, T056, US3, US4 |
| 9 Notices | US2 |
| 10–12 | US6, US5, US7 |
| 8 (closing) | US9 |
| 13 | US8 (split: client, adapters, destinations) |
| 14 | US10 |

Slices 9 and 8 overlap: merge T061 before T073.

## Parallel Examples

```text
Foundational:  T007 | T008 | T009          then T011 | T012 | T013
US1 siblings:  T020 | T024 | T027 | T029
US1 tests:     T030 | T031 | T032 | T033 | T034 | T035 | T036
US2:           T057 | T058 | T059 | T060
US3:           T069 | T070 | T071
US4:           T077 | T078 | T079
US5:           T087 | T088 | T089         and T090 | T091 | T092 | T093
US6:           T104 | T105 | T106 | T107
US7:           T119 | T120 | T121          then T123 | T124 | T125
US9:           T131 | T132
US8:           T139 | T140 | T141
US10:          T153 | T154 | T155
Polish:        T162 | T163 | T164 | T165 | T166
```

## Implementation Strategy

1. **MVP: US1** (T001–T056). Proves preservation, the part that cannot be repaired later. Use it for internal testing only.
2. **Beta: US1–US4**. All P1 stories, planned for 28 January 2027. If time is short, reduce the scope, not the tests of preservation and silence.
3. **Feature freeze: add US5, US6, US7, US9**, planned for 18 February 2027.
4. **Then US8 and US10**. Until US8, exports are downloaded and uploaded by hand.

Stop at each checkpoint, run the last task of the story and have the contributor test it on a live instance as well.

Before starting, the contributor should open the ticket recommended in the plan (storage wrapper, wrapper order, new public events). It has not been opened.
