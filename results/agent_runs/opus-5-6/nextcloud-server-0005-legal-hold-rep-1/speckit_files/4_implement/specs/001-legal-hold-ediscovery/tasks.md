# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and the plan names the risks they must cover. Write the tests of a story first and see them fail.

**Organization**: Tasks are grouped by user story. Each story ends in a state that can be tested by itself.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no dependency on unfinished tasks)
- **[Story]**: User story of [spec.md](spec.md) the task belongs to
- Paths are relative to the repository root. `R1` to `R17` are sections of [research.md](research.md)
- `legal_hold_<table>.<column>` and `IAppConfig.<key>` name a field in [data-model.md](data-model.md), which holds its constraints. Tasks do not repeat them

## Rules for every task

- **New PHP files**: SPDX header, then run `build/autoloaderchecker.sh` and include the generated files under `apps/*/composer/` or `lib/composer/`.
- **Routes**: Declared as attributes on the controller. Types go to `apps/legal_hold/lib/ResponseDefinitions.php`; run `build/openapi-checker.sh` after each change to an endpoint.
- **Wiring**: Only the tasks named "Register …" edit `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/appinfo/info.xml` after setup.
- **Checks first**: Services obtain a case only from `CaseAccess::require()`. Jobs do the same before each step.
- **Log**: Every action on a case calls `CaseLog::record()` in the transaction of the change, or before content is returned (R17).
- **Commits**: Conventional Commits with an `Assisted-by` trailer. Never add `Signed-off-by`. Do not open issues or pull requests without being asked.

## Decisions made while writing the tasks

Nobody was available to answer questions. These points were open in the design documents:

| Point | Decision |
|---|---|
| The plan delivers extension points first (slices 1 and 2) | Each is placed in the first story that needs it, so that stories stay testable. [Delivery](#pull-requests) maps tasks to the plan's slices |
| Closing a case belongs to US8, but US1 scenarios 4 and 5 need it | US1 builds closing as far as ending holds. US8 adds stopping of other work, removal of credentials and deletion |
| Relativity has no confirmed upload contract | The adapter is a separate, blocked task (T151). Until it is done, the type is not offered |
| `DBLockingProvider` stores keys of at most 64 characters, and user IDs can have 64 | The lock key is `legal_hold/` plus a hash of the user ID, shortened so that the whole key fits into 64 characters |
| Restoring a version changes the file cache before it overwrites the file (R6), so the wrapper would read the content wrongly | The listener keeps the account lock and marks the path as preserved for exactly the overwrite that follows |
| What happens to team membership when an account is deleted is not specified | Membership and range entries are removed, so that a new account with the same user ID does not inherit access |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An installable, empty app that all checks know about

- [X] T001 Draft the ticket text the plan asks for (core changes, "Departures from the PRD" and open points from `specs/001-legal-hold-ediscovery/research.md`) and hand it to the contributor, who opens the ticket. Do not post it. Core changes and the departures should be confirmed before the pull requests that contain them
- [X] T002 Prepare the checkout as described in `specs/001-legal-hold-ediscovery/quickstart.md` (submodules, `composer install`, `npm ci`, installed instance) and run the existing suites of `apps/files_trashbin/tests`, `apps/files_versions/tests`, `apps/files/tests` and `apps/dav/tests/unit` once, to know which failures exist already
- [X] T003 Create the app skeleton: `apps/legal_hold/appinfo/info.xml` (namespace `LegalHold`, types `filesystem` and `prevent_group_restriction`, server version 36, no `default_enable`), `apps/legal_hold/lib/AppInfo/Application.php`, `apps/legal_hold/composer/`, `apps/legal_hold/img/app.svg`, `apps/legal_hold/img/app-dark.svg`, `apps/legal_hold/l10n/.gitkeep`, following `apps/files_reminders`
- [X] T004 Register the app in `.gitignore`, `core/shipped.json` (only `shippedApps`, not `defaultEnabled`), `psalm.xml` (including tests), `REUSE.toml`, `.tx/config` and `.github/CODEOWNERS`
- [X] T005 [P] Add the entry points `main`, `notice` and `settings-admin` for `legal_hold` to `vite.config.ts`, with minimal `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/notice.ts`, `apps/legal_hold/src/settings-admin.ts` and `apps/legal_hold/src/logger.ts`
- [X] T006 [P] Add a `legal_hold` suite to `build/integration/behat.php` and `.github/workflows/integration-sqlite.yml`, with `build/integration/features/bootstrap/LegalHoldContext.php` (enable the app, create users and groups, OCS requests as a user) and a first scenario in `build/integration/legal_hold/app.feature`: disabled after installation, can be enabled, cannot be limited to a group

**Checkpoint**: `occ app:enable legal_hold` works; Psalm, REUSE and autoloader checks pass

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Case identity, access, log and the eDiscovery right, which every story uses

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Tests

- [X] T007 [P] Write `apps/legal_hold/tests/Access/CaseAccessTest.php`: table test of every permission in `contracts/ocs-api.md` × owner, member, instance admin, instance admin who is a member, stranger × open, closed, deleted and unknown case. Include an owner without the eDiscovery right and the three answers 404, 403 and 409
- [X] T008 [P] Write `apps/legal_hold/tests/Case/CaseLogTest.php`: entry and change are rolled back together, the audit event is dispatched, and credentials in details are rejected
- [X] T009 [P] Write `apps/legal_hold/tests/Item/ItemReferenceTest.php`: all examples and rules under "Parsing" in `contracts/item-reference.md`, including colons, `%25`, `%3A`, 2,048 and 2,049 bytes, and round trips
- [X] T010 [P] Write `apps/legal_hold/tests/Controller/AdminControllerTest.php`: settings can be read and changed by instance admins only, not by managers or delegated admins; invalid groups, types and intervals are refused

### Implementation

- [X] T011 Create `apps/legal_hold/lib/Migration/Version1000Date20270104000000.php` with the tables for cases, members and log, following `data-model.md`: `legal_hold_cases.public_id`, `legal_hold_cases.name`, `legal_hold_cases.matter_number`, `legal_hold_cases.description`, `legal_hold_cases.owner_uid`, `legal_hold_cases.status`, `legal_hold_cases.default_hold_type`, `legal_hold_cases.range_type`, `legal_hold_cases.notice_text`, `legal_hold_cases.created_at`, `legal_hold_cases.closed_at`; `legal_hold_members.case_id`, `legal_hold_members.uid`, `legal_hold_members.added_by`, `legal_hold_members.added_at`; `legal_hold_log.case_id`, `legal_hold_log.actor_uid`, `legal_hold_log.actor_type`, `legal_hold_log.action`, `legal_hold_log.target_type`, `legal_hold_log.target_id`, `legal_hold_log.details`, `legal_hold_log.created_at`
- [X] T012 Create the entities and mappers `LegalCase`/`CaseMapper`, `Member`/`MemberMapper` and `LogEntry`/`LogEntryMapper` in `apps/legal_hold/lib/Db/`. `CaseMapper` can lock a case row in a transaction and lists only the cases a user may see. `LogEntryMapper` offers insert and paged reading only and refuses update and delete (depends on T011)
- [X] T013 [P] Create `apps/legal_hold/lib/ConfigLexicon.php` with the keys and defaults from "App configuration" in `data-model.md`: `IAppConfig.manager_groups`, `IAppConfig.default_hold_type`, `IAppConfig.notice_template`, `IAppConfig.reminder_unacknowledged_days`, `IAppConfig.reminder_acknowledged_days`, `IAppConfig.export_retention_days`
- [X] T014 [P] Implement `apps/legal_hold/lib/Item/ItemReference.php` as an immutable value with parsing, formatting and the hash used by the tables, following `contracts/item-reference.md`
- [X] T015 Implement `apps/legal_hold/lib/Access/ManagerRight.php`: instance admin, or member of a group in `IAppConfig.manager_groups` (`data-model.md`), evaluated at each call; not through `IDelegatedSettings` (R12) (depends on T013)
- [X] T016 Implement `apps/legal_hold/lib/Access/CaseAccess.php` and `apps/legal_hold/lib/Access/Permission.php`: `require(caseId, uid, permission)` as the only way to load a case, reading from the primary database and applying the permission table in `contracts/ocs-api.md` (depends on T012, T015)
- [X] T017 Implement `apps/legal_hold/lib/Case/CaseLog.php`: `record()` for users, system and command line, requires an open transaction for changes, dispatches `CriticalActionPerformedEvent` (R17). It writes `legal_hold_log.actor_uid`, `legal_hold_log.actor_type` and `legal_hold_log.details` as defined in `data-model.md` (depends on T012)
- [X] T018 Implement `apps/legal_hold/lib/Controller/ErrorMiddleware.php` with the exceptions in `apps/legal_hold/lib/Exception/`: the uniform 404, 403, 409, 412 and 422 answers of `contracts/ocs-api.md`, identical in body and headers for missing and forbidden cases, with unknown case IDs counted by brute-force protection. Test in `apps/legal_hold/tests/Controller/ErrorMiddlewareTest.php` (depends on T016)
- [X] T019 Implement `GET` and `PUT /admin/settings` in `apps/legal_hold/lib/Controller/AdminController.php` with password confirmation, and the settings page in `apps/legal_hold/lib/Settings/Admin.php`, `apps/legal_hold/lib/Settings/AdminSection.php` and `apps/legal_hold/templates/settings-admin.php`. Validate `IAppConfig.manager_groups`, `IAppConfig.default_hold_type`, `IAppConfig.notice_template`, `IAppConfig.reminder_unacknowledged_days`, `IAppConfig.reminder_acknowledged_days` and `IAppConfig.export_retention_days` as defined in `data-model.md` (depends on T015)
- [X] T020 Build the settings form in `apps/legal_hold/src/views/AdminSettings.vue`, opened by `apps/legal_hold/src/settings-admin.ts`. State that the right gives access to the data of all accounts (depends on T005, T019)
- [X] T021 Register config lexicon, middleware and settings in `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/appinfo/info.xml` (depends on T013, T018, T019)

**Checkpoint**: An instance admin can give a group the eDiscovery right; the access matrix passes

---

## Phase 3: User Story 1 - Open a case and preserve custodians' files (Priority: P1) 🎯 MVP

**Goal**: A manager opens a case and places people on hold. Whatever they remove from their home storage is kept until no hold needs it.

**Independent Test**: Quickstart scenario 1: remove content in every way, compare the checksums of the copies, end the holds, run the cleanup and check that nothing is left.

### Tests for User Story 1

- [X] T022 [P] [US1] Extend `tests/lib/App/AppManagerTest.php` and `tests/Core/Command/User/DeleteTest.php`: a listener that throws leaves the app enabled and nothing changed; `occ user:delete` refuses while `legal_hold` is enabled but not loaded, and works in all other cases
- [X] T023 [P] [US1] Extend `apps/files_versions/tests/Versions/VersionManagerTest.php`: `BeforeVersionRestoredEvent` comes before the backend call, and an exception stops the restore
- [X] T024 [P] [US1] Write `apps/files/tests/Command/Object/PutTest.php` and `apps/files/tests/Command/Object/DeleteTest.php`: the event is dispatched only for objects that belong to a file, and an exception leaves the object unchanged
- [X] T025 [P] [US1] Write `apps/legal_hold/tests/Preservation/ProtectedBlobStoreTest.php`: round trip for 0 bytes, 1 byte, exactly 1 MiB and several chunks; altered, reordered, missing and truncated chunks are detected; no plain text is stored
- [X] T026 [P] [US1] Write `apps/legal_hold/tests/Preservation/HomePathResolverTest.php`: home, share of a home (jail), external storage, group folder, upload chunks, and a user's own file whose name ends in `.part`
- [X] T027 [P] [US1] Write `apps/legal_hold/tests/Hold/HoldGateTest.php` with a second process in `apps/legal_hold/tests/Hold/hold_gate_process.php`: a hold is not confirmed while an earlier operation runs, later operations see the pending hold, reads go to the primary database, and both locking providers and a 64-character user ID work
- [X] T028 [P] [US1] Write `apps/legal_hold/tests/Preservation/PreservationWrapperTest.php`: one data-driven test over every removal path in quickstart scenario 1 (reason, checksum, original path, actor), for local and object storage, with and without encryption. For every path a failing store must leave the content in place and show only the general error
- [X] T029 [P] [US1] Write `apps/legal_hold/tests/Hold/HoldServiceTest.php`: all state changes in `data-model.md`, two cases for one account, re-adding before and after the cleanup, simultaneous adding, team member as custodian, and unavailable preservation
- [X] T030 [P] [US1] Write `apps/legal_hold/tests/BackgroundJob/CleanupJobTest.php`: table test of holds and copies in any order of ending, re-adding and cleanup; parallel runs; an orphan younger and older than 24 hours
- [X] T031 [P] [US1] Write `apps/legal_hold/tests/Case/CaseServiceTest.php`: opening, required fields, only managers and instance admins, list per user, and closing one of two cases that hold the same account
- [X] T032 [P] [US1] Write `build/integration/legal_hold/preservation.feature` with its steps in `build/integration/features/bootstrap/LegalHoldContext.php`: delete, overwrite, skip trash, empty trash, delete and restore a version, delete as share recipient, move out, the `occ` commands of quickstart scenario 1, and the refusals under "Bypasses"

### Extension points

- [X] T033 [P] [US1] Add `lib/public/App/Events/BeforeAppDisableEvent.php` (`@since 36.0.0`) and dispatch it in `lib/private/App/AppManager.php::disableApp()` before anything changes
- [X] T034 [P] [US1] Add `apps/files_versions/lib/Events/BeforeVersionRestoredEvent.php` and dispatch it in `apps/files_versions/lib/Versions/VersionManager.php::rollback()` before the backend is called (R6)
- [X] T035 [P] [US1] Add `apps/files/lib/Event/BeforeRawObjectModifiedEvent.php` and dispatch it in `apps/files/lib/Command/Object/Put.php` and `apps/files/lib/Command/Object/Delete.php` directly before the write or removal, if `ObjectUtil::objectExistsInDb()` finds a file
- [X] T036 [P] [US1] Make `core/Command/User/Delete.php` refuse while `legal_hold` is enabled but not loaded, with a message for the administrator (R8)

### Preservation

- [X] T037 [US1] Create `apps/legal_hold/lib/Migration/Version1000Date20270104000100.php` with the tables for holds and copies, following `data-model.md`: `legal_hold_holds.case_id`, `legal_hold_holds.uid`, `legal_hold_holds.hold_type`, `legal_hold_holds.state`, `legal_hold_holds.started_at`, `legal_hold_holds.ended_at`, `legal_hold_holds.added_by`, `legal_hold_holds.notice_sent_at`, `legal_hold_holds.reminded_at`, `legal_hold_holds.acknowledged_at`, `legal_hold_holds.mail_status`; `legal_hold_copies.uid`, `legal_hold_copies.file_id`, `legal_hold_copies.origin_file_id`, `legal_hold_copies.origin_path`, `legal_hold_copies.reason`, `legal_hold_copies.actor_uid`, `legal_hold_copies.size`, `legal_hold_copies.mimetype`, `legal_hold_copies.mtime`, `legal_hold_copies.sha256`, `legal_hold_copies.blob_name`, `legal_hold_copies.created_at`; `legal_hold_copy_holds.copy_id`, `legal_hold_copy_holds.hold_id`
- [X] T038 [US1] Create `Hold`/`HoldMapper` and `PreservedCopy`/`PreservedCopyMapper` in `apps/legal_hold/lib/Db/`, with conditional state changes, "deletable" and "visible to a case" exactly as defined in `data-model.md` for `legal_hold_holds.state` and `legal_hold_copy_holds.hold_id` (depends on T037)
- [X] T039 [P] [US1] Implement `apps/legal_hold/lib/Preservation/ProtectedBlobStore.php` in app data: streamed writing and reading, AES-256-GCM in 1 MiB chunks, wrapped random key, authenticated order and end, SHA-256 and size while writing, complete verification before content is handed out (R5)
- [X] T040 [P] [US1] Implement `apps/legal_hold/lib/Preservation/HomePathResolver.php`: storage and path to account and home path, protected folders, and the `.part` rule (R2)
- [X] T041 [US1] Implement `apps/legal_hold/lib/Hold/HoldRegistry.php`: current holds of an account from the primary database, in a transaction if replicas are configured, never cached (R3) (depends on T038)
- [X] T042 [P] [US1] Implement `apps/legal_hold/lib/Hold/HoldGate.php`: shared lock for operations, exclusive lock with a time limit for confirming, own `DBLockingProvider` with `cacheSharedLocks: false` when there is no memory cache lock, also when file locking is disabled. The key is `legal_hold/` plus a shortened hash of the user ID, at most 64 characters in total (R3)
- [X] T043 [US1] Implement `apps/legal_hold/lib/Preservation/Preserver.php`: read, write, compare size, then insert the copy and one link per current hold in one transaction; folders file by file; the rule for repeated copies in R4. It fills `legal_hold_copies.origin_file_id`, `legal_hold_copies.origin_path`, `legal_hold_copies.reason`, `legal_hold_copies.actor_uid` and `legal_hold_copies.sha256` as defined in `data-model.md` (depends on T039, T038)
- [X] T044 [US1] Implement `apps/legal_hold/lib/Preservation/PreservationWrapper.php` with all intercepted methods of R2 and the sequence under "Preservation" in `plan.md`. The target's wrapper checks the source of a move; paths already preserved by an outer call are skipped; for streams opened for writing, the lock stays until the stream is closed. Failures end in `GenericFileException` with the text from `contracts/server-integration.md` (depends on T040, T041, T042, T043)
- [X] T045 [US1] Implement `apps/legal_hold/lib/Listener/BeforeVersionRestoredListener.php`: preserve the current content, keep the shared lock, and mark the path so that `PreservationWrapper` skips exactly the overwrite that follows. Release both when the restore ends or fails (depends on T044, T034)

### Holds and cases

- [X] T046 [US1] Implement `apps/legal_hold/lib/Hold/HoldService.php`: `add()`, `remove()` and `changeType()`, with the case row locked for the member check. `add()` commits `pending`, confirms through `HoldGate` within 20 seconds and otherwise returns pending. It re-activates an ended hold with its original start and logs the gap, and refuses in user-key encryption mode. Members cannot add anyone yet, because a new case has an empty range. Fields: `legal_hold_holds.hold_type`, `legal_hold_holds.state`, `legal_hold_holds.started_at`, `legal_hold_holds.ended_at` and `legal_hold_holds.added_by` in `data-model.md` (depends on T042, T041)
- [X] T047 [US1] Implement `apps/legal_hold/lib/BackgroundJob/ConfirmHoldJob.php`, which confirms pending holds that `HoldService` could not, and test it in `apps/legal_hold/tests/BackgroundJob/ConfirmHoldJobTest.php` (depends on T046)
- [X] T048 [US1] Implement `apps/legal_hold/lib/Case/CaseService.php`: open, list, read, change, and close as far as ending the case's holds. Validate `legal_hold_cases.name`, `legal_hold_cases.matter_number`, `legal_hold_cases.description`, `legal_hold_cases.notice_text`, `legal_hold_cases.default_hold_type` and `legal_hold_cases.status` as defined in `data-model.md` (depends on T046)
- [X] T049 [US1] Implement `apps/legal_hold/lib/BackgroundJob/CleanupJob.php`: finalize ended holds, delete copies whose holds are all finalized with a check immediately before removal, collect orphaned content, log per case without naming others (R4, R16) (depends on T043, T046)
- [X] T050 [P] [US1] Implement `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php`, `apps/legal_hold/lib/Listener/BeforeAppDisableListener.php` and `apps/legal_hold/lib/Listener/BeforeRawObjectModifiedListener.php` (R8), with tests in `apps/legal_hold/tests/Listener/`. Only instance admins and the command line learn the reason (depends on T041, T033, T035)
- [X] T051 [P] [US1] Implement `apps/legal_hold/lib/Service/AdminAlerts.php` and `apps/legal_hold/lib/Notification/Notifier.php` for failed preservation: at most one alert per account and hour, never to the custodian, and an entry in each case that holds the account. Test in `apps/legal_hold/tests/Service/AdminAlertsTest.php` (depends on T017, T041)
- [X] T052 [P] [US1] Implement `apps/legal_hold/lib/SetupChecks/PreservationAvailable.php`: encryption mode, app data writable, background jobs by cron, notifications app; test in `apps/legal_hold/tests/SetupChecks/PreservationAvailableTest.php`
- [X] T053 [US1] Register the storage wrapper (priority 0, every mount), listeners (user deletion with high priority), notifier, setup check and jobs in `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/appinfo/info.xml`. CI enables every bundled app, so the existing suites from T002 must still pass with the wrapper active (depends on T044, T045, T047, T049, T050, T051, T052)

### Interface, API and commands

- [X] T054 [US1] Implement the case, close and log endpoints in `apps/legal_hold/lib/Controller/CaseController.php`, following `contracts/ocs-api.md` (depends on T048)
- [X] T055 [US1] Implement the custodian endpoints in `apps/legal_hold/lib/Controller/CustodianController.php`: list, candidates for the owner (name, email address, user ID, disabled accounts), add with 201 or 202, change type, and remove with confirmation; test in `apps/legal_hold/tests/Controller/CustodianControllerTest.php` (depends on T046)
- [X] T056 [US1] Implement `apps/legal_hold/lib/Controller/PageController.php` with `apps/legal_hold/templates/main.php`, and a navigation entry only for people who can open or see a case (depends on T048)
- [X] T057 [P] [US1] Implement `apps/legal_hold/lib/Command/Cases.php`, `apps/legal_hold/lib/Command/Custodians.php` and `apps/legal_hold/lib/Command/Accounts.php` following `contracts/server-integration.md`, with tests in `apps/legal_hold/tests/Command/`, and add them to `apps/legal_hold/appinfo/info.xml` (depends on T053)
- [X] T058 [P] [US1] Add `GET /admin/storage` to `apps/legal_hold/lib/Controller/AdminController.php` and show storage per account in `apps/legal_hold/src/views/AdminSettings.vue` (depends on T038)
- [X] T059 [US1] Build the application frame: `apps/legal_hold/src/App.vue`, `apps/legal_hold/src/router.ts`, `apps/legal_hold/src/services/api.ts`, `apps/legal_hold/src/stores/cases.ts`, `apps/legal_hold/src/views/CaseList.vue` and `apps/legal_hold/src/components/CaseForm.vue` (depends on T054, T056)
- [X] T060 [US1] Build `apps/legal_hold/src/views/CaseOverview.vue`, `apps/legal_hold/src/components/CustodianList.vue`, `apps/legal_hold/src/components/AddCustodianDialog.vue` (hold type always shown, warning for a silent instance admin), `apps/legal_hold/src/components/ReleaseDialog.vue` and `apps/legal_hold/src/views/CaseLog.vue`, with component tests next to them (depends on T059, T055)
- [X] T061 [US1] Write `tests/playwright/e2e/legal_hold/cases.spec.ts` with `tests/playwright/support/sections/LegalHoldPage.ts` and `tests/playwright/support/fixtures/legal-hold-page.ts`: open a case, add custodians, remove one, close the case (depends on T060)
- [X] T062 [US1] Run quickstart scenario 1 with "Race", "Failure" and "Bypasses" on a live instance, for local storage, S3, encryption with master key, Redis and database locking. Correct deviations in `apps/legal_hold/lib/Preservation/` and `apps/legal_hold/lib/Hold/`

**Checkpoint**: Content is preserved and released correctly. Notices are still missing, so use only test accounts

---

## Phase 4: User Story 2 - Notify custodians, or keep the hold silent (Priority: P1)

**Goal**: Notified custodians get a notice at once and acknowledge it. Silent custodians can find nothing.

**Independent Test**: Quickstart scenario 2: one notified and one silent custodian; compare the silent account with one that is not on hold.

### Tests for User Story 2

- [X] T063 [P] [US2] Extend `apps/files_trashbin/tests/TrashbinTest.php` and `apps/files_versions/tests/VersioningTest.php`: pausing stops age limits and version thinning in every entry point; removal for lack of space goes on; without a listener nothing changes
- [X] T064 [P] [US2] Write `apps/legal_hold/tests/Notice/NoticeServiceTest.php`: sending, missing address, failed email, acknowledging twice or as someone else, change of type in both directions, two cases with one notice each, a date from this case only, and markup or links in the text shown as plain text
- [X] T065 [P] [US2] Write `apps/legal_hold/tests/BackgroundJob/RemindersJobTest.php`: both intervals, changed settings, silent, ended and closed cases, parallel runs
- [X] T066 [P] [US2] Write `build/integration/legal_hold/silence.feature` with its steps in `build/integration/features/bootstrap/LegalHoldContext.php`: compare the responses of WebDAV, OCS, trash, versions, quota, activity, notifications, tags and settings for a silently held account and one not on hold, including failed deletion of the account and a request to a notice page

### Implementation for User Story 2

- [X] T067 [P] [US2] Add `apps/files_trashbin/lib/Events/BeforeTrashExpirationEvent.php` with `pauseAgeBasedExpiration()` and use it in `apps/files_trashbin/lib/Trashbin.php::expire()`; removal for lack of space continues (R7)
- [X] T068 [P] [US2] Add `apps/files_versions/lib/Events/BeforeVersionsExpirationEvent.php` and use it in `apps/files_versions/lib/Storage.php::expire()` and `expireOlderThanMaxForUser()`, with the same meaning (R7)
- [X] T069 [US2] Implement `apps/legal_hold/lib/Listener/PauseExpirationListener.php`: pause only if the account has a notified hold; test in `apps/legal_hold/tests/Listener/PauseExpirationListenerTest.php` (depends on T067, T068)
- [X] T070 [US2] Implement `apps/legal_hold/lib/Notice/NoticeService.php`: send directly after confirmation, withdraw, acknowledge. The owner is named as contact. Fields: `legal_hold_holds.notice_sent_at`, `legal_hold_holds.acknowledged_at`, `legal_hold_holds.mail_status`, `legal_hold_cases.notice_text` and `IAppConfig.notice_template` in `data-model.md` (R16)
- [X] T071 [US2] Add notices and reminders to `apps/legal_hold/lib/Notification/Notifier.php` and create `apps/legal_hold/lib/Notice/NoticeMail.php`; both show the case team's text as plain text and lead to the notice page (depends on T070)
- [X] T072 [US2] Call `NoticeService` from `apps/legal_hold/lib/Hold/HoldService.php`, `apps/legal_hold/lib/BackgroundJob/ConfirmHoldJob.php` and `apps/legal_hold/lib/Case/CaseService.php`: when a hold is confirmed, changed, ended or its case closed. Nothing is ever sent for silent holds (depends on T070)
- [X] T073 [P] [US2] Implement `apps/legal_hold/lib/BackgroundJob/RetryNoticeMailJob.php` and `apps/legal_hold/lib/BackgroundJob/RemindersJob.php` using `legal_hold_holds.reminded_at`, `IAppConfig.reminder_unacknowledged_days` and `IAppConfig.reminder_acknowledged_days` from `data-model.md`. Each step is claimed by a conditional update (depends on T071)
- [X] T074 [US2] Implement the notice page and acknowledgement in `apps/legal_hold/lib/Controller/NoticeController.php`, `apps/legal_hold/templates/notice.php`, `apps/legal_hold/src/notice.ts` and `apps/legal_hold/src/views/Notice.vue`. Opening the page does not acknowledge; everyone but the custodian gets the 404 of an unknown notice (depends on T070)
- [X] T075 [US2] Show notice, email and acknowledgement status in `apps/legal_hold/src/components/CustodianList.vue`, and the warning for notified to silent in `apps/legal_hold/src/components/ChangeHoldTypeDialog.vue` (depends on T072)
- [X] T076 [US2] Register the listener and jobs of this story in `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/appinfo/info.xml` (depends on T069, T073)
- [X] T077 [US2] Write `tests/playwright/e2e/legal_hold/notice.spec.ts` and run quickstart scenario 2 on a live instance with a mail catcher (depends on T074, T075, T076)

**Checkpoint**: Notified and silent holds behave as specified

---

## Phase 5: User Story 3 - Work as a case team that includes outside counsel (Priority: P2)

**Goal**: The owner builds a team and sets the range from which members choose custodians.

**Independent Test**: Quickstart scenario 3: a guest finds and adds only people in the range and learns nothing about others.

### Tests for User Story 3

- [X] T078 [P] [US3] Write `apps/legal_hold/tests/Case/MemberServiceTest.php`: add, remove, hand over only to someone with the right, custodian as member, simultaneous adding as member and custodian, instance admin joins, and changes after closing
- [X] T079 [P] [US3] Write `apps/legal_hold/tests/Access/CustodianRangeTest.php`: empty range, selection of groups and accounts, all accounts, person leaves the group, disabled account, and the same answer for unknown accounts and those outside the range
- [X] T080 [P] [US3] Write `apps/legal_hold/tests/Controller/RouteAccessTest.php`: reads all routes of the app by reflection and checks each for every role and for open, closed, foreign and unknown case. A route without an expectation fails the test, so later stories must add theirs

### Implementation for User Story 3

- [X] T081 [US3] Create `apps/legal_hold/lib/Migration/Version1000Date20270104000200.php` and `RangeEntry`/`RangeEntryMapper` in `apps/legal_hold/lib/Db/`, following `data-model.md`: `legal_hold_range.case_id`, `legal_hold_range.type`, `legal_hold_range.target_id`
- [X] T082 [US3] Implement `apps/legal_hold/lib/Access/CustodianRange.php` for searching and checking accounts, using `legal_hold_cases.range_type`, `legal_hold_range.type` and `legal_hold_range.target_id` from `data-model.md` (depends on T081)
- [X] T083 [US3] Implement `apps/legal_hold/lib/Case/MemberService.php`: members, joining as instance admin, handover and range; it respects `legal_hold_members.uid` and `legal_hold_cases.owner_uid` as defined in `data-model.md`, with the case row locked (depends on T081)
- [X] T084 [US3] Enforce the range in `apps/legal_hold/lib/Hold/HoldService.php::add()` and use it for candidates in `apps/legal_hold/lib/Controller/CustodianController.php`, with rate limit and `404 account_not_available` (depends on T082)
- [X] T085 [US3] Add the endpoints for members, range and handover to `apps/legal_hold/lib/Controller/CaseController.php`; `all` without confirmation returns 412 with the warning (depends on T083)
- [X] T086 [US3] Notify the owner when a member adds or removes a custodian or changes a hold type, in `apps/legal_hold/lib/Hold/HoldService.php` and `apps/legal_hold/lib/Notification/Notifier.php`. Do not notify an owner about their own actions (depends on T084)
- [X] T087 [P] [US3] Implement `apps/legal_hold/lib/Listener/AccountDeletedListener.php`, which removes memberships and range entries of deleted accounts and groups and logs it, and register it in `apps/legal_hold/lib/AppInfo/Application.php`; test in `apps/legal_hold/tests/Listener/AccountDeletedListenerTest.php` (depends on T083)
- [X] T088 [US3] Build `apps/legal_hold/src/views/CaseTeam.vue`, `apps/legal_hold/src/components/CustodianRangeForm.vue` (warning for *all accounts*) and `apps/legal_hold/src/components/HandoverDialog.vue` (depends on T085)
- [X] T089 [US3] Write `build/integration/legal_hold/team.feature` with its steps in `build/integration/features/bootstrap/LegalHoldContext.php` and run quickstart scenario 3 on a live instance, also with a guest account of the guests app (depends on T084, T088)

**Checkpoint**: Outside counsel can work within the range the owner sets

---

## Phase 6: User Story 4 - Search custodians' data (Priority: P2)

**Goal**: Members search files, calendars and contacts in the background and see whether the result is complete.

**Independent Test**: Quickstart scenario 4, steps 1 and 2: known data in two accounts, with one source broken at a time.

### Tests for User Story 4

- [X] T090 [P] [US4] Write `apps/dav/tests/unit/CalDAV/Search/CalendarAccountScopedSearchProviderTest.php`: failed listing, failed calendar, damaged object and object without UID yield the readable results and then the reasons; a weekly meeting that began before the range is found
- [X] T091 [P] [US4] Write `apps/dav/tests/unit/CardDAV/Search/ContactAccountScopedSearchProviderTest.php`: failed listing and unreadable cards are reported; a second search in the same process sees new address books
- [X] T092 [P] [US4] Extend `apps/files/tests/Search/FileAccountScopedSearchProviderTest.php`: failed, unavailable and not fully scanned mounts and an unavailable full-text index are reported
- [X] T093 [P] [US4] Write `tests/lib/Search/AccountScopedSearchProviderRegistryTest.php` and `tests/Core/Command/Search/QueryCommandTest.php`: a provider that cannot be loaded can be told apart from an unknown one; the command prints results, then reasons, and returns 1
- [X] T094 [P] [US4] Write `apps/legal_hold/tests/Search/FilterCompilerTest.php`: all operators, limits on depth and count, unsupported fields, `event_date` as overlap, time zones, and wildcards in values
- [X] T095 [P] [US4] Write `apps/legal_hold/tests/Search/SearchServiceTest.php` and `apps/legal_hold/tests/BackgroundJob/SearchJobTest.php`: each provider with each failure is never *complete*; removed custodian, lost rights, closed case, data changed between pages, stopped worker, re-run while reading

### Search providers

- [X] T096 [US4] Add `lib/unstable/Search/Exceptions/SearchIncompleteException.php` with a list of reasons, and describe the contract in `lib/unstable/Search/IAccountScopedSearchProvider.php` as in `contracts/server-integration.md`
- [X] T097 [P] [US4] Make `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` report failures after the readable results and derive its time range from `event_end >=` with `event_start <=` (R10) (depends on T096)
- [X] T098 [P] [US4] Make `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php` report failures and stop keeping address books between searches (R10) (depends on T096)
- [X] T099 [P] [US4] Make `apps/files/lib/Search/FileAccountScopedSearchProvider.php` report failed, unavailable and not fully scanned mounts and full-text failures (R10) (depends on T096)
- [X] T100 [P] [US4] Show results and then reasons in `core/Command/Search/QueryCommand.php`, and make providers that failed to load visible in `lib/private/Search/AccountScopedSearchProviderRegistry.php` and `lib/unstable/Search/IAccountScopedSearchProviderRegistry.php` (depends on T096)

### Searches in the app

- [X] T101 [US4] Create `apps/legal_hold/lib/Migration/Version1000Date20270104000300.php` with the search tables, following `data-model.md`: `legal_hold_searches.case_id`, `legal_hold_searches.name`, `legal_hold_searches.created_by`, `legal_hold_searches.created_at`, `legal_hold_searches.finished_at`, `legal_hold_searches.status`, `legal_hold_searches.generation`, `legal_hold_searches.sources`, `legal_hold_searches.scope`, `legal_hold_searches.filters`; `legal_hold_search_parts.search_id`, `legal_hold_search_parts.uid`, `legal_hold_search_parts.source`, `legal_hold_search_parts.status`, `legal_hold_search_parts.reason`, `legal_hold_search_parts.item_count`, `legal_hold_search_parts.attempts`, `legal_hold_search_parts.heartbeat_at`; `legal_hold_results.search_id`, `legal_hold_results.generation`, `legal_hold_results.uid`, `legal_hold_results.source`, `legal_hold_results.item_ref`, `legal_hold_results.ref_hash`, `legal_hold_results.title`, `legal_hold_results.properties`, `legal_hold_results.property_errors`, `legal_hold_results.preserved`
- [X] T102 [US4] Create `Search`/`SearchMapper`, `SearchPart`/`SearchPartMapper` and `Result`/`ResultMapper` in `apps/legal_hold/lib/Db/`; mappers load by case and ID (depends on T101)
- [X] T103 [P] [US4] Implement `apps/legal_hold/lib/Search/FilterCompiler.php`: the filter format of `contracts/ocs-api.md` to `ISearchOperator` per source; calendars need both dates
- [X] T104 [US4] Implement `apps/legal_hold/lib/Search/SearchService.php`: create, re-run into a new generation, delete, list, results and sources with their notes. Validate `legal_hold_searches.scope`, `legal_hold_searches.sources` and `legal_hold_searches.filters` as defined in `data-model.md` (depends on T102, T103)
- [X] T105 [US4] Implement `apps/legal_hold/lib/BackgroundJob/SearchJob.php`: one part at a time, overlapping pages, checks of case, person and custodian before each page and when storing it, heartbeat and retries as defined in `data-model.md` for `legal_hold_search_parts.status`, `legal_hold_search_parts.attempts` and `legal_hold_search_parts.heartbeat_at`. Mark `legal_hold_results.preserved` by the rule in `contracts/item-reference.md` (R10) (depends on T104, T100)
- [X] T106 [US4] Implement `apps/legal_hold/lib/Controller/SearchController.php` following `contracts/ocs-api.md`, add its routes to `apps/legal_hold/tests/Controller/RouteAccessTest.php`, and stop queued searches in `apps/legal_hold/lib/Case/CaseService.php::close()` (depends on T105)
- [X] T107 [US4] Build `apps/legal_hold/src/views/SearchList.vue`, `apps/legal_hold/src/views/SearchResults.vue` (grouped by custodian, *incomplete* with source and reason) and `apps/legal_hold/src/components/SearchForm.vue` (only supported properties, with the notes on calendars, contacts and calendars not searched), with component tests (depends on T106)
- [X] T108 [US4] Write `build/integration/legal_hold/search.feature` with its steps in `build/integration/features/bootstrap/LegalHoldContext.php` and run quickstart scenario 4, steps 1 and 2, on a live instance (depends on T107)

**Checkpoint**: Result sets state for each custodian whether they are complete

---

## Phase 7: User Story 5 - Review items in place (Priority: P2)

**Goal**: Reviewers open items by reference, see current state, versions and sharing, download originals and tag them, without leaving traces.

**Independent Test**: Quickstart scenario 4, steps 3 and 4: an existing file, a deleted file, a calendar item and an item of a person outside the case, opened by address without a search.

### Tests for User Story 5

- [X] T109 [P] [US5] Extend `apps/files/tests/Search/FileAccountScopedSearchProviderTest.php`, `apps/dav/tests/unit/CalDAV/Search/CalendarAccountScopedSearchProviderTest.php` and `apps/dav/tests/unit/CardDAV/Search/ContactAccountScopedSearchProviderTest.php`: `readContent()` of files emits no node events and takes no locks; its result cannot be changed; read errors are thrown, not returned as missing
- [X] T110 [P] [US5] Write `apps/legal_hold/tests/Item/ItemResolverTest.php`: the order of checks in `contracts/item-reference.md`; pending and ended holds; user IDs that differ only in case; copies of another case are neither shown nor mentioned; damaged copy; canonical reference; refused attempts are logged
- [X] T111 [P] [US5] Write `apps/legal_hold/tests/Item/EvidencePreviewServiceTest.php` and `apps/legal_hold/tests/Controller/ItemControllerTest.php`: HTML and SVG with scripts, headers of every content route, and public links not usable
- [X] T112 [P] [US5] Write `apps/legal_hold/tests/Item/TagServiceTest.php`: built-in and custom tags, two spellings of one reference, and tags of another case

### Implementation for User Story 5

- [X] T113 [P] [US5] Add `apps/files/lib/Search/ReadOnlyFile.php`, which reads through the storage, and return it from `readContent()` in `apps/files/lib/Search/FileAccountScopedSearchProvider.php` (R11)
- [X] T114 [P] [US5] Throw on read errors in `get()` and `readContent()` of `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` and `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php` (R10)
- [X] T115 [US5] Create `apps/legal_hold/lib/Migration/Version1000Date20270104000400.php`, and `Tag`/`TagMapper` and `ItemTag`/`ItemTagMapper` in `apps/legal_hold/lib/Db/`, following `data-model.md`: `legal_hold_tags.case_id`, `legal_hold_tags.name`, `legal_hold_tags.builtin`; `legal_hold_item_tags.case_id`, `legal_hold_item_tags.item_ref`, `legal_hold_item_tags.ref_hash`, `legal_hold_item_tags.tag_id`, `legal_hold_item_tags.tagged_by`, `legal_hold_item_tags.tagged_at`. Cases that already exist also get the built-in tags
- [X] T116 [P] [US5] Implement `apps/legal_hold/lib/Item/EvidenceFile.php`: one read-only form for live files, versions and preserved copies, with size, checksum and change detection (R11). Preserved copies are verified completely first
- [X] T117 [US5] Implement `apps/legal_hold/lib/Item/ItemResolver.php` following "Resolving" and "Preservation marker" in `contracts/item-reference.md`, as the only code that turns a reference into content (depends on T116, T113, T114)
- [X] T118 [US5] Implement `apps/legal_hold/lib/Item/EvidencePreviewService.php`: calls preview providers directly with `EvidenceFile` and returns a re-encoded image or plain text only (R11) (depends on T116)
- [X] T119 [US5] Implement `apps/legal_hold/lib/Item/TagService.php`; create the built-in tags when `apps/legal_hold/lib/Case/CaseService.php` opens a case. Validate `legal_hold_tags.name` and use the canonical `legal_hold_item_tags.item_ref` as defined in `data-model.md` (depends on T115, T117)
- [X] T120 [US5] Implement `apps/legal_hold/lib/Controller/ItemController.php` with the endpoints and content routes in `contracts/ocs-api.md` (`ref` as parameter, no route starting with `/preview`), the viewer route in `apps/legal_hold/lib/Controller/PageController.php`, and their entries in `apps/legal_hold/tests/Controller/RouteAccessTest.php` (depends on T118, T119)
- [X] T121 [US5] Build `apps/legal_hold/src/views/ItemViewer.vue`, `apps/legal_hold/src/components/ItemProperties.vue`, `apps/legal_hold/src/components/ItemVersions.vue`, `apps/legal_hold/src/components/PreservedCopies.vue` and `apps/legal_hold/src/components/TagPicker.vue`, with component tests. All content is shown as text or image; the viewer says what is not preserved and what no longer exists. Results link to it from `apps/legal_hold/src/views/SearchResults.vue` if US4 is present (depends on T120)
- [X] T122 [US5] Write `tests/playwright/e2e/legal_hold/viewer.spec.ts`, add opening, previewing and downloading as a reviewer to `build/integration/legal_hold/silence.feature`, and run quickstart scenario 4, steps 3 and 4, on a live instance (depends on T121)

**Checkpoint**: Items open by reference for the right people only, and custodians see no trace

---

## Phase 8: User Story 6 - Export with a load file (Priority: P2)

**Goal**: Members export a result set or a list of references as an archive with load file and case log.

**Independent Test**: Quickstart scenario 5, steps 1 and 2: a pasted list that mixes valid references, deleted items and people outside the case.

### Tests for User Story 6

- [X] T123 [P] [US6] Write `apps/legal_hold/tests/Export/ArchivePathTest.php` and `apps/legal_hold/tests/Export/CsvWriterTest.php`: hostile names, reserved names, length limits, duplicates after normalisation, and every formula prefix with a round trip through `escaped_columns`
- [X] T124 [P] [US6] Write `apps/legal_hold/tests/Export/ExportBuilderTest.php`: included plus not included equals requested; every reason in `contracts/export-format.md`; checksum of the content in the archive; deleted file from the latest visible copy; removed custodian; interrupted build
- [X] T125 [P] [US6] Write `apps/legal_hold/tests/Controller/ExportControllerTest.php`: 50,000 and 50,001 lines, malformed references, duplicates, filter by tag, download after removal from the team, after closing and after expiry

### Implementation for User Story 6

- [X] T126 [US6] Create `apps/legal_hold/lib/Migration/Version1000Date20270104000500.php`, and `Export`/`ExportMapper` and `ExportItem`/`ExportItemMapper` in `apps/legal_hold/lib/Db/`, following `data-model.md`: `legal_hold_exports.case_id`, `legal_hold_exports.name`, `legal_hold_exports.created_by`, `legal_hold_exports.created_at`, `legal_hold_exports.status`, `legal_hold_exports.blob_name`, `legal_hold_exports.size`, `legal_hold_exports.sha256`, `legal_hold_exports.item_count`, `legal_hold_exports.excluded_count`, `legal_hold_exports.expires_at`, `legal_hold_exports.heartbeat_at`; `legal_hold_export_items.export_id`, `legal_hold_export_items.position`, `legal_hold_export_items.requested_ref`, `legal_hold_export_items.status`, `legal_hold_export_items.reason`
- [X] T127 [P] [US6] Implement `apps/legal_hold/lib/Export/ArchivePath.php` following "Names in the archive" in `contracts/export-format.md`
- [X] T128 [P] [US6] Implement `apps/legal_hold/lib/Export/CsvWriter.php` following "CSV rules" in `contracts/export-format.md`
- [X] T129 [US6] Implement `apps/legal_hold/lib/Export/ExportBuilder.php`: ZipStreamer with ZIP64 straight into `ProtectedBlobStore`, items only through `ItemResolver`, CSV files last (R14). It sets `legal_hold_export_items.status` and `legal_hold_export_items.reason` as defined in `data-model.md` (depends on T126, T127, T128)
- [X] T130 [US6] Implement `apps/legal_hold/lib/Export/ExportService.php`: create from a result set, a tag filter or a list; read, delete and open for download. `legal_hold_exports.expires_at` follows `IAppConfig.export_retention_days` (`data-model.md`) (depends on T126)
- [X] T131 [US6] Implement `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php` (checks before every item, restarts from the beginning) and `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php`, with tests in `apps/legal_hold/tests/BackgroundJob/`, and register the latter in `apps/legal_hold/appinfo/info.xml`. States: `legal_hold_exports.status` and `legal_hold_exports.heartbeat_at` in `data-model.md` (depends on T129, T130)
- [X] T132 [US6] Implement `apps/legal_hold/lib/Controller/ExportController.php` with the download route, following `contracts/ocs-api.md`, add its routes to `apps/legal_hold/tests/Controller/RouteAccessTest.php`, and stop queued exports in `apps/legal_hold/lib/Case/CaseService.php::close()` (depends on T131)
- [X] T133 [US6] Build `apps/legal_hold/src/views/ExportList.vue`, `apps/legal_hold/src/views/ExportDetails.vue` (items not included, with reason), `apps/legal_hold/src/components/ExportDialog.vue` and `apps/legal_hold/src/components/PasteReferences.vue`, and add ticking and **Export selected** to `apps/legal_hold/src/views/SearchResults.vue` (depends on T132)
- [X] T134 [US6] Write `build/integration/legal_hold/export.feature` with its steps in `build/integration/features/bootstrap/LegalHoldContext.php` and run quickstart scenario 5, steps 1 and 2, on a live instance, including 50,000 items (depends on T133)

**Checkpoint**: Every requested item is in the export with a correct checksum or listed with a reason

---

## Phase 9: User Story 7 - Deliver to a review platform (Priority: P3)

**Goal**: Members deliver exports to WebDAV and S3 platforms; internal addresses only after approval by an instance admin.

**Independent Test**: Quickstart scenario 5, steps 3 to 5: deliver to a public and an approved internal test server, then try addresses that are not approved, directly and by redirect.

### Tests for User Story 7

- [X] T135 [P] [US7] Write `apps/legal_hold/tests/Delivery/AddressPolicyTest.php`: table test of public, private, loopback, link-local, mapped IPv6 and unusual notations; hosts with mixed addresses; approved host with another port; `allow_local_remote_servers` enabled
- [X] T136 [P] [US7] Write `apps/legal_hold/tests/Delivery/GuardedHttpClientTest.php` with the local server `apps/legal_hold/tests/Delivery/server.php`: redirects, more than five redirects, changing DNS answers, proxy, invalid certificate, and credentials and content withheld from other addresses. A blocked address gets no connection at all
- [X] T137 [P] [US7] Write `apps/legal_hold/tests/Delivery/SecretMaskerTest.php`: plain, URL-encoded and Base64 secrets, a secret across the 4 KB limit, received access tokens, and binary answers
- [X] T138 [P] [US7] Write `apps/legal_hold/tests/Delivery/DestinationServiceTest.php` and `apps/legal_hold/tests/BackgroundJob/DeliverJobTest.php`: credentials never returned, new ones needed after a change of address; retry times, end after 24 hours, and every reason to stop

### Implementation for User Story 7

- [X] T139 [US7] Create `apps/legal_hold/lib/Migration/Version1000Date20270104000600.php`, and `Destination`/`DestinationMapper`, `Delivery`/`DeliveryMapper` and `Platform`/`PlatformMapper` in `apps/legal_hold/lib/Db/`, following `data-model.md`: `legal_hold_destinations.case_id`, `legal_hold_destinations.name`, `legal_hold_destinations.created_by`, `legal_hold_destinations.type`, `legal_hold_destinations.address`, `legal_hold_destinations.upload_addresses`, `legal_hold_destinations.on_premises`, `legal_hold_destinations.options`, `legal_hold_destinations.credentials`; `legal_hold_deliveries.case_id`, `legal_hold_deliveries.export_id`, `legal_hold_deliveries.destination_id`, `legal_hold_deliveries.created_by`, `legal_hold_deliveries.status`, `legal_hold_deliveries.attempts`, `legal_hold_deliveries.next_attempt_at`, `legal_hold_deliveries.give_up_at`, `legal_hold_deliveries.http_status`, `legal_hold_deliveries.last_message`; `legal_hold_platforms.host`, `legal_hold_platforms.port`, `legal_hold_platforms.added_by`, `legal_hold_platforms.added_at`
- [X] T140 [US7] Implement `apps/legal_hold/lib/Delivery/AddressPolicy.php`: steps 1 to 3 of the check in `contracts/destinations.md`, with `IpAddressClassifier` directly and the approved `legal_hold_platforms.host` and `legal_hold_platforms.port` (`data-model.md`) (depends on T139)
- [X] T141 [P] [US7] Implement `apps/legal_hold/lib/Delivery/SecretMasker.php` following "Messages to the case team" in `contracts/destinations.md`
- [X] T142 [US7] Implement `apps/legal_hold/lib/Delivery/GuardedHttpClient.php`: steps 4 and 5 and "Who receives credentials and content" in `contracts/destinations.md`, with `CURLOPT_CONNECT_TO` and no automatic redirects (R15) (depends on T140)
- [X] T143 [P] [US7] Implement `apps/legal_hold/lib/Delivery/IDestinationAdapter.php` and `apps/legal_hold/lib/Delivery/WebDavAdapter.php`, with a test in `apps/legal_hold/tests/Delivery/WebDavAdapterTest.php` (depends on T142)
- [X] T144 [US7] Implement `apps/legal_hold/lib/Delivery/S3Adapter.php`: AWS SDK with `GuardedHttpClient` as `http_handler`, path-style addresses, and multipart upload aborted on failure, with a test in `apps/legal_hold/tests/Delivery/S3AdapterTest.php` (depends on T143)
- [X] T145 [US7] Implement `apps/legal_hold/lib/Delivery/DestinationService.php`: create, change, delete and test, offering only types that have an adapter. Validate `legal_hold_destinations.type`, `legal_hold_destinations.address`, `legal_hold_destinations.upload_addresses`, `legal_hold_destinations.on_premises` and `legal_hold_destinations.credentials` as defined in `data-model.md` (depends on T142, T141, T143)
- [X] T146 [US7] Implement `apps/legal_hold/lib/Delivery/DeliveryService.php` and `apps/legal_hold/lib/BackgroundJob/DeliverJob.php` following "Delivery" in `contracts/destinations.md`, using `legal_hold_deliveries.status`, `legal_hold_deliveries.next_attempt_at`, `legal_hold_deliveries.give_up_at` and `legal_hold_deliveries.last_message` from `data-model.md` (depends on T145)
- [X] T147 [P] [US7] Add the endpoints for approved platforms to `apps/legal_hold/lib/Controller/AdminController.php` and the list to `apps/legal_hold/src/views/AdminSettings.vue`. Validate `legal_hold_platforms.host` and `legal_hold_platforms.port` as defined in `data-model.md` (depends on T139)
- [X] T148 [US7] Implement `apps/legal_hold/lib/Controller/DestinationController.php` and add deliveries to `apps/legal_hold/lib/Controller/ExportController.php`, following `contracts/ocs-api.md`, with a rate limit for tests. Add the routes to `apps/legal_hold/tests/Controller/RouteAccessTest.php`; stop deliveries and delete credentials in `apps/legal_hold/lib/Case/CaseService.php::close()` (depends on T146)
- [X] T149 [US7] Build `apps/legal_hold/src/views/DestinationList.vue`, `apps/legal_hold/src/components/DestinationForm.vue` and `apps/legal_hold/src/components/DeliveryStatus.vue`, and add **Deliver** to `apps/legal_hold/src/views/ExportDetails.vue`. Answers of platforms are shown as plain text (depends on T148)
- [X] T150 [US7] Run quickstart scenario 5, steps 3 to 5, on a live instance while capturing network traffic, and correct deviations in `apps/legal_hold/lib/Delivery/` (depends on T149, T144, T147)
- [ ] T151 [US7] **Blocked until the transfer contract is confirmed with a design partner** (`specs/001-legal-hold-ediscovery/research.md`, open point 1): implement `apps/legal_hold/lib/Delivery/RelativityAdapter.php` with a test in `apps/legal_hold/tests/Delivery/RelativityAdapterTest.php`. Do not guess the interface. FR-050 stays incomplete until this is done (depends on T145)

**Checkpoint**: Exports reach approved platforms and nothing else inside the network

---

## Phase 10: User Story 8 - Close a case and account for it (Priority: P3)

**Goal**: Closing ends everything the case does and makes it read-only. Closed cases can be deleted; the log stays.

**Independent Test**: Quickstart scenario 6: close a case while a search, an export and a delivery run, then compare the case log with `audit.log`.

### Tests for User Story 8

- [X] T152 [P] [US8] Extend `apps/legal_hold/tests/Case/CaseServiceTest.php`: closing with work in every state, no way back, only closed cases can be deleted, everything listed under "Removal" in `data-model.md` is gone and nothing else, and the log stays for instance admins only
- [X] T153 [P] [US8] Write `build/integration/legal_hold/closing.feature` with its steps in `build/integration/features/bootstrap/LegalHoldContext.php`: work through a whole case and check that every action listed in FR-060 is in the case log and in `audit.log`, without credentials or mention of other cases

### Implementation for User Story 8

- [X] T154 [US8] Complete `close()` in `apps/legal_hold/lib/Case/CaseService.php`: change `legal_hold_cases.status` and `legal_hold_cases.closed_at` (`data-model.md`), end holds, stop work and delete credentials in one transaction with the case row locked. Running jobs notice it at their next step
- [X] T155 [US8] Implement deletion in `apps/legal_hold/lib/Case/CaseService.php` and `DELETE /cases/{caseId}` in `apps/legal_hold/lib/Controller/CaseController.php`, following "Removal" in `data-model.md`. Content is removed after the transaction; the cleanup collects what is left (depends on T154)
- [X] T156 [US8] Compare all calls of `CaseLog::record()` in `apps/legal_hold/lib/` with FR-060 and add what is missing, including refused references, hold gaps, preservation failures and removed copies
- [X] T157 [US8] Complete `apps/legal_hold/src/views/CaseLog.vue` (paging, actor, item) and `apps/legal_hold/src/views/CaseOverview.vue`: read-only display of closed cases, and `apps/legal_hold/src/components/DeleteCaseDialog.vue` (depends on T155)
- [X] T158 [US8] Run quickstart scenario 6 on a live instance and extend `tests/playwright/e2e/legal_hold/cases.spec.ts` with a closed case (depends on T157, T156)

**Checkpoint**: A matter can be worked through from hold to deletion

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: What concerns several stories

- [X] T159 [P] Implement `apps/legal_hold/lib/Service/UsageTotals.php` (totals only, FR-065) with a test in `apps/legal_hold/tests/Service/UsageTotalsTest.php`. Connecting it to the survey client belongs to that repository (R17)
- [X] T160 Measure file operations as described under "Performance" in `specs/001-legal-hold-ediscovery/quickstart.md`. If accounts not on hold lose more than 5 percent, improve `apps/legal_hold/lib/Preservation/PreservationWrapper.php` and `apps/legal_hold/lib/Hold/HoldGate.php` without caching hold state. Report the times for large deletions to the contributor
- [X] T161 [P] Run `apps/legal_hold/tests` on SQLite, MySQL, PostgreSQL and Oracle, and correct `apps/legal_hold/lib/Migration/` and `apps/legal_hold/lib/Db/`
- [X] T162 [P] Check all views in `apps/legal_hold/src/` for keyboard use, labels, contrast, small screens and translatable text
- [X] T163 Review access and outgoing connections against `specs/001-legal-hold-ediscovery/contracts/`: each route in `apps/legal_hold/lib/Controller/`, each job in `apps/legal_hold/lib/BackgroundJob/`, no other HTTP client in `apps/legal_hold/lib/Delivery/`. Give the findings to the contributor, who has to verify them
- [X] T164 [P] Complete the description in `apps/legal_hold/appinfo/info.xml`: what is preserved and what is not, requirements, who can see silent holds, and that the guests app must allow this app
- [X] T165 Run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `composer run cs:check`, `composer run psalm`, `composer run psalm:ocp`, `composer run psalm:ncu`, `npm run lint`, `npm run stylelint` and `npm run test`, and correct what they report in `apps/legal_hold/` and the changed files
- [X] T166 Run all scenarios of `specs/001-legal-hold-ediscovery/quickstart.md` once more on a fresh instance with two web servers and a database replica, and hand the results and the steps to repeat them to the contributor (depends on T160, T161, T163, T165)

---

## Dependencies & Execution Order

### Phases

```text
Setup ─► Foundational ─► US1 ─┬─► US2
                              ├─► US3
                              ├─► US4 ┄┐
                              ├─► US5 ─┴► US6 ─► US7
                              └─► US8 (completes closing for every story present)
All chosen stories ─► Polish
```

| Story | Needs | Works without |
|---|---|---|
| US1 | Foundational | all others |
| US2 | US1 | US3 to US8 |
| US3 | US1 | US2, US4 to US8. Steps for owner notifications use the notifier from US1 |
| US4 | US1 | US2, US3, US5 to US8 |
| US5 | US1 | US4: items open by reference |
| US6 | US5 | US4: exports from a pasted list; exporting a result set needs US4 |
| US7 | US6 | US2 to US4 |
| US8 | US1 | Others; best done last, because it covers their data |

T080 belongs to US3. If US4 or US5 is built before US3, build that test first.

### Within a story

Tests, then migrations and mappers, services, jobs, controllers, interface, and last the validation on a live instance.

### Files changed by several stories

Do not work on these in parallel: `apps/legal_hold/lib/AppInfo/Application.php`, `apps/legal_hold/appinfo/info.xml`, `apps/legal_hold/lib/Case/CaseService.php`, `apps/legal_hold/lib/Hold/HoldService.php`, `apps/legal_hold/lib/Notification/Notifier.php`, `apps/legal_hold/lib/ResponseDefinitions.php`, `apps/legal_hold/openapi.json`, `apps/legal_hold/tests/Controller/RouteAccessTest.php`, `build/integration/features/bootstrap/LegalHoldContext.php`, and the search providers in `apps/dav` and `apps/files` (US4 and US5).

---

## Parallel Examples

```text
Foundational  T007, T008, T009, T010        then  T013, T014
US1           T022 to T032            then  T033, T034, T035, T036
              T039, T040, T042                then  T050, T051, T052
US2           T063, T064, T065, T066   then  T067, T068
US3           T078, T079, T080
US4           T090 to T095                then  T097, T098, T099, T100
US5           T109, T110, T111, T112      then  T113, T114, T116
US6           T123, T124, T125          then  T127, T128
US7           T135, T136, T137, T138
US8           T152, T153
Polish        T159, T161, T162, T164
```

---

## Implementation Strategy

### MVP first

1. Setup and Foundational
2. US1
3. **Stop and validate** with quickstart scenario 1

This MVP is for demonstration and testing only. As the plan states, the app must not be recommended for production before US1, US2, US3 and US8 are complete: holds need notices, access limits and a way to end them.

### Incremental delivery

1. US1, US2, US3 and US8: preservation that can be used in production
2. US4, US5 and US6: search, review and export
3. US7: delivery, with Relativity when its contract is confirmed

If US8 is built before US4 to US7, those stories extend closing and deletion themselves, including the tests from T152.

### Pull requests

One pull request per slice of the plan. Split further if one approaches several thousand lines.

| Slice in plan.md | Tasks |
|---|---|
| 1. Extension points | T022 to T024, T033 to T036, T063, T067, T068 |
| 2. Search providers and read-only access | T090 to T093, T096 to T100, T109, T113, T114 |
| 3. Skeleton, access, log, settings | T003 to T021 |
| 4. Holds and preservation (US1) | Other tasks of phase 3, in two parts: T037 to T045 with their tests, then the rest |
| 5. Notices (US2) | Other tasks of phase 4 |
| 6. Team and range (US3) | Phase 5 |
| 7. Search (US4) | Other tasks of phase 6 |
| 8. Viewer and tags (US5) | Other tasks of phase 7 |
| 9. Exports (US6) | Phase 8 |
| 10. Delivery (US7) | Phase 9; T151 separately |
| 11. Closing and deletion (US8) | Phase 10 |

---

## Notes

- Mark a task as done only after its tests pass
- Stop at each checkpoint and test the story by itself
- If a task contradicts a design document, the document applies. Correct the task
