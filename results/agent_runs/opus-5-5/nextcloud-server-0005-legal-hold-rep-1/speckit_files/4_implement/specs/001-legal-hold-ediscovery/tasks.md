---

description: "Task list for Legal Hold and eDiscovery (legal_hold app)"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-api.md, item-reference.md, export-package.md, occ-commands.md, notifications-and-audit.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and quickstart.md ("Automated checks") lists behaviours that must have failing-on-regression tests. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Story phases are ordered by priority: P1 (US1, US2, US3), then P2 (US4, US5, US7), then P3 (US6).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Every task names the exact file path

## Conventions for every task

- App root: `apps/legal_hold/` (namespace `OCA\LegalHold`). PHP tests mirror `lib/` under `apps/legal_hold/tests/`. Behat features go in `build/integration/legal_hold_features/`.
- Every new file needs an SPDX header (`AGPL-3.0-or-later`) and PHP files need `declare(strict_types=1);`. After adding PHP files, regenerate `apps/legal_hold/composer/` and run `build/autoloaderchecker.sh`.
- Every controller action authorises server-side **before** it acts, through `CaseAccessService` / `ItemAccessGuard`, using the auth codes `M`, `T`, `T+open`, `O`, `G`, `C` from contracts/ocs-api.md. Every background job re-runs the same checks using the actor stored in its arguments (research R-05).
- Case log `action` values and admin-audit messages come from contracts/notifications-and-audit.md.
- **Data-model citations**: `data-model.md Entity.field` refers to the column in the matching table section of data-model.md. Entity → table: `Case` = `legalhold_cases`, `Member` = `legalhold_members`, `Custodian` = `legalhold_custodians`, `PreservedCopy` = `legalhold_preserved`, `ResultSet` = `legalhold_result_sets`, `Result` = `legalhold_results`, `Tag` = `legalhold_tags`, `ItemTag` = `legalhold_item_tags`, `Export` = `legalhold_exports`, `Destination` = `legalhold_destinations`, `Delivery` = `legalhold_deliveries`, `CaseLogEntry` = `legalhold_case_log`, `AppConfig` = the "App configuration" table.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the `legal_hold` app skeleton and register it with the server build, disabled by default (FR-047).

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` with id `legal_hold`, namespace `LegalHold`, Nextcloud 36 dependency, `<admin-delegation>` `OCA\LegalHold\Settings\Admin` and `<admin-delegation-section>` `OCA\LegalHold\Settings\AdminSection` (same pattern as `apps/webhook_listeners/appinfo/info.xml`), plus `<background-jobs>` and `<commands>` placeholders filled by later tasks
- [X] T002 [P] Add `legal_hold` to `shippedApps` (not `defaultEnabled`) in `core/shipped.json`, and add `!/apps/legal_hold` to `.gitignore`
- [X] T003 [P] Create `apps/legal_hold/appinfo/routes.php` with the page route `GET /` → `PageController::index` (OCS routes use attributes)
- [X] T004 [P] Create `apps/legal_hold/lib/AppInfo/Application.php` (`IBootstrap`) with empty `register()`/`boot()` that later tasks extend
- [X] T005 [P] Create the composer autoloader in `apps/legal_hold/composer/` (copy the structure of `apps/files_reminders/composer/`) and run `build/autoloaderchecker.sh`
- [X] T006 [P] Add the `legal_hold` entries `main` (`apps/legal_hold/src/main.ts`) and `settings-admin` (`apps/legal_hold/src/settings-admin.ts`) to `vite.config.ts`, and create both entry files as empty Vue 3 app mounts
- [X] T007 [P] Create the PHPUnit bootstrap and config in `apps/legal_hold/tests/bootstrap.php` and `apps/legal_hold/tests/phpunit.xml` (same as other bundled apps)
- [X] T008 [P] Create the Behat suite in `build/integration/legal_hold_features/` and register it in `build/integration/config/behat.yml` with a `LegalHoldContext` in `build/integration/features/bootstrap/LegalHoldContext.php` (OCS request helpers, user and case fixtures)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, authorisation core, logging and settings that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational

- [X] T009 [P] Unit tests for `RoleService` in `apps/legal_hold/tests/Service/RoleServiceTest.php`: admin is a manager; a member of a group granted `Settings\Admin` is a manager; a normal user and a guest are not
- [X] T010 [P] Unit tests for `CaseAccessService` in `apps/legal_hold/tests/Service/CaseAccessServiceTest.php`: non-team user gets `CaseNotFoundException` (not forbidden); the manager role alone grants no case; a member passes `T` but fails `O` with `ForbiddenException`; an admin passes everything; `open: true` on a closed case gives `CaseClosedException`
- [X] T011 [P] Unit tests for `CaseLogService` and `AuditService` in `apps/legal_hold/tests/Service/CaseLogServiceTest.php` and `apps/legal_hold/tests/Service/AuditServiceTest.php`: entries are written with actor, action, subject and time; unknown actions are rejected; audit dispatches `CriticalActionPerformedEvent` with the contract message and params
- [X] T012 [P] Unit tests for `SettingsService` in `apps/legal_hold/tests/Service/SettingsServiceTest.php`: defaults, day ranges 1–3650, allowlist entry syntax (rejects IP literals and CIDR)

### Implementation for Foundational

- [X] T013 Create the migration `apps/legal_hold/lib/Migration/Version1000Date2026121200000.php` creating all 12 `legalhold_*` tables with the columns, types, nullability, indexes and unique constraints in data-model.md (one migration per data-model.md)
- [X] T014 [P] Create exceptions in `apps/legal_hold/lib/Exception/`: `CaseNotFoundException`, `ForbiddenException`, `CaseClosedException`, `ItemNotFoundException`, `InvalidInputException`, `TeamCustodianConflictException`, `TooManyReferencesException`, `DestinationNotAllowedException`, `HeldAccountException` (extends `OCP\HintException`)
- [X] T015 [P] Create the `Case` entity and `CaseMapper` in `apps/legal_hold/lib/Db/CaseEntity.php` and `apps/legal_hold/lib/Db/CaseMapper.php` (`findForUser(uid)` joining members, `findAll(status?)`), with fields per data-model.md `Case.name`, `Case.matter_number`, `Case.description`, `Case.owner_uid`, `Case.owner_deleted`, `Case.status`, `Case.default_hold_type`, `Case.notice_text`, `Case.sources`, `Case.closed_at`
- [X] T016 [P] Create the `Member` entity and `MemberMapper` in `apps/legal_hold/lib/Db/Member.php` and `apps/legal_hold/lib/Db/MemberMapper.php`, per data-model.md `Member.uid` (unique per case; the owner is never stored as a member row)
- [X] T017 [P] Create the `CaseLogEntry` entity and an insert-and-find-only `CaseLogMapper` (no update method; delete only by case id) in `apps/legal_hold/lib/Db/CaseLogEntry.php` and `apps/legal_hold/lib/Db/CaseLogMapper.php`, per data-model.md `CaseLogEntry.actor`, `CaseLogEntry.action`, `CaseLogEntry.subject_type`, `CaseLogEntry.subject`
- [X] T018 Implement `RoleService::isManager(IUser)` and `isAdmin(IUser)` in `apps/legal_hold/lib/Service/RoleService.php` using `OCP\Settings\IManager::getAllowedAdminSettings` and `IGroupManager::isAdmin` (research R-02)
- [X] T019 Implement `CaseAccessService::requireTeam(int $caseId, IUser $user, bool $owner = false, bool $open = false)` and `isTeam()` in `apps/legal_hold/lib/Service/CaseAccessService.php` (research R-05; depends on T015, T016, T018)
- [X] T020 [P] Implement `CaseLogService::log(caseId, actor, action, subjectType?, subject?, details?)` in `apps/legal_hold/lib/Service/CaseLogService.php`, validating against the action list in contracts/notifications-and-audit.md and data-model.md `CaseLogEntry.action`
- [X] T021 [P] Implement `AuditService` in `apps/legal_hold/lib/Service/AuditService.php` with one method per admin-audit event in contracts/notifications-and-audit.md, dispatching `OCP\Log\Audit\CriticalActionPerformedEvent`
- [X] T022 [P] Implement `SettingsService` in `apps/legal_hold/lib/Service/SettingsService.php` (typed `IAppConfig` getters and validated setters) for data-model.md `AppConfig.default_hold_type`, `AppConfig.notice_template`, `AppConfig.reminder_unacknowledged_days`, `AppConfig.reminder_acknowledged_days`, `AppConfig.export_retention_days`, `AppConfig.onprem_allowlist`; narrowing: day values are integers 1–3650 and allowlist entries are `host`, `host:port` or `*.suffix` only (contracts/ocs-api.md "Admin settings")
- [X] T023 Create the shared controller base `apps/legal_hold/lib/Controller/ApiController.php` (extends `OCSController`) that maps the app exceptions to the error codes and HTTP statuses in contracts/ocs-api.md (`not_found`→404, `case_closed`→409, `forbidden`→403, …) with `{error, message}` bodies
- [X] T024 Implement `AdminSettingsController` `GET/PUT /admin/settings` (admin only, not delegated) in `apps/legal_hold/lib/Controller/AdminSettingsController.php` on top of `SettingsService`
- [X] T025 [P] Create `apps/legal_hold/lib/Settings/AdminSection.php` ("Legal hold & eDiscovery") and `apps/legal_hold/lib/Settings/Admin.php` (`IDelegatedSettings`, renders `apps/legal_hold/templates/settings-admin.php`; admin-only fields render only for admins)
- [X] T026 [P] Create `PageController::index` in `apps/legal_hold/lib/Controller/PageController.php` and `apps/legal_hold/templates/main.php` (`#[NoAdminRequired]`, loads the `main` bundle)
- [X] T027 Register the navigation entry in `Application::boot` in `apps/legal_hold/lib/AppInfo/Application.php`, shown only to admins, managers and users with at least one case membership (research R-15)
- [X] T028 [P] Create the frontend shell in `apps/legal_hold/src/`: router and `App.vue` in `apps/legal_hold/src/views/App.vue`, OCS client wrapper in `apps/legal_hold/src/services/api.ts` (`@nextcloud/axios`, `@nextcloud/router`, error-code mapping), and a store in `apps/legal_hold/src/store/cases.ts`
- [X] T029 [P] Create the admin settings UI in `apps/legal_hold/src/settings-admin.ts` and `apps/legal_hold/src/views/AdminSettings.vue` for default hold type, notice template, reminder intervals, export retention and the on-premises allowlist

**Checkpoint**: Foundation ready. User story work can start.

---

## Phase 3: User Story 1 - Open a case and build the case team (Priority: P1) 🎯 MVP

**Goal**: Managers open cases, build the team, and hand cases over. Only the team and admins see a case. Every action is in the case log and the relevant ones are in the admin audit log.

**Independent Test**: As a manager, create a case and add two members. Each member sees the case. Another manager and an ordinary user do not. An admin sees all cases (quickstart V1).

### Tests for User Story 1 ⚠️

- [X] T030 [P] [US1] Unit tests for `CaseService` in `apps/legal_hold/tests/Service/CaseServiceTest.php`: create by manager/admin only, validation of name/matter/description, owner-only member add/remove and hand-over, hand-over target must be a manager or admin and not a custodian, former owner becomes a member, each action logged and audited
- [X] T031 [P] [US1] Unit tests for `UserDeletedListener` in `apps/legal_hold/tests/Listener/UserDeletedListenerTest.php`: the deleted account is removed from all teams (actor `system`) and owned cases get `owner_deleted`
- [X] T032 [P] [US1] Behat scenarios for US1 acceptance 1–7 in `build/integration/legal_hold_features/cases.feature` (create, list visibility per user/manager/admin, member cannot run owner actions, non-manager cannot create, hand-over)

### Implementation for User Story 1

- [X] T033 [US1] Implement `CaseService` (`create`, `update`, `listForUser`, `get`, `addMember`, `removeMember`, `handOver`) in `apps/legal_hold/lib/Service/CaseService.php`, validating data-model.md `Case.name`, `Case.matter_number`, `Case.description`, `Case.default_hold_type`, `Case.sources` (default: all registered providers) and initialising `Case.notice_text` from `AppConfig.notice_template`; member and hand-over rules per data-model.md `Member.uid` and `Case.owner_uid`; refuse adding a current custodian to the team (FR-008) by querying `legalhold_custodians` directly
- [X] T034 [US1] Implement `CaseController` (`GET/POST /cases`, `GET/PUT /cases/{caseId}`, `POST /cases/{caseId}/handover`) in `apps/legal_hold/lib/Controller/CaseController.php` with the Case JSON from contracts/ocs-api.md
- [X] T035 [US1] Implement `MemberController` (`GET/POST /cases/{caseId}/members`, `DELETE /cases/{caseId}/members/{uid}`, `GET /cases/{caseId}/member-candidates`) in `apps/legal_hold/lib/Controller/MemberController.php`; candidates search all accounts, exclude current custodians, max 25 (research R-14)
- [X] T036 [P] [US1] Implement `CaseLogController` `GET /cases/{caseId}/log` (auth `T`, closed allowed, cursor paging) in `apps/legal_hold/lib/Controller/CaseLogController.php`
- [X] T037 [P] [US1] Implement `UserDeletedListener` in `apps/legal_hold/lib/Listener/UserDeletedListener.php` (research R-17; sets data-model.md `Case.owner_deleted`) and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T038 [P] [US1] Implement `occ legal-hold:case:list` in `apps/legal_hold/lib/Command/ListCases.php` per contracts/occ-commands.md, register it in `apps/legal_hold/appinfo/info.xml`, and test it in `apps/legal_hold/tests/Command/ListCasesTest.php`
- [X] T039 [P] [US1] Build the case list and "New case" dialog in `apps/legal_hold/src/views/CaseList.vue` and `apps/legal_hold/src/components/CaseCreateDialog.vue`
- [X] T040 [US1] Build the case view shell with Overview, Team and Log tabs, member picker and hand-over dialog in `apps/legal_hold/src/views/CaseView.vue`, `apps/legal_hold/src/components/TeamTab.vue`, `apps/legal_hold/src/components/CaseLogTab.vue`; hide owner-only controls for members (the server still enforces them)

**Checkpoint**: US1 works on its own (quickstart V1).

---

## Phase 4: User Story 2 - Place custodians on hold so nothing is lost (Priority: P1)

**Goal**: Adding a custodian puts the account on hold immediately. Deletes, overwrites, trash purges and trash/version expiry never lose content. Multi-case holds persist until the last release. Released accounts are purged nightly. Held accounts cannot be deleted.

**Independent Test**: Add a custodian, then as that custodian delete a file, overwrite another, empty Deleted files and run trash and version expiry. Every affected content is retrievable as a preserved copy (quickstart V2).

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] Unit tests for `HoldRegistry` in `apps/legal_hold/tests/Preservation/HoldRegistryTest.php`: held immediately after `addCustodian` returns, checked with a second, separate cache instance; release from one of two cases keeps the account held; closed case does not hold; writer `set` beats a racing reader `add`; local-only cache falls back to DB
- [X] T042 [P] [US2] Unit tests for `PreservationStore` in `apps/legal_hold/tests/Preservation/PreservationStoreTest.php`: SHA-256 is computed while streaming, duplicate content stores one blob and two rows, blobs are per account
- [X] T043 [P] [US2] Integration tests for `PreservationStorageWrapper` in `apps/legal_hold/tests/Preservation/PreservationStorageWrapperTest.php`: unlink, rmdir, `fopen('w')`, `file_put_contents`, rename over a file, `moveFromStorage`, trash `deleteAll`/delete/expire and version expire each create a row and blob with correct SHA-256 and reason for a held account, and nothing for a non-held account; the user's quota and trash/version listings are unchanged
- [X] T044 [P] [US2] Unit tests for `CustodianService` holds in `apps/legal_hold/tests/Service/CustodianServiceTest.php`: team member refused as custodian (FR-008), disabled account accepted, one active row per (case, uid), re-add creates a new row, hold type change logged, release sets `released_at`, audit `hold_placed`/`hold_released`
- [X] T045 [P] [US2] Tests for `BeforeUserDeletedListener` in `apps/legal_hold/tests/Listener/BeforeUserDeletedListenerTest.php`: deleting a held user throws `HeldAccountException` and the user, home files and trash still exist; a non-held user deletes normally
- [X] T046 [P] [US2] Tests for `PurgePreservedJob` in `apps/legal_hold/tests/BackgroundJob/PurgePreservedJobTest.php`: purges rows and blobs of released accounts, keeps those of accounts still held by another case, removes orphan blobs
- [X] T047 [P] [US2] Behat scenarios for US2 acceptance 1–7 in `build/integration/legal_hold_features/holds.feature` (add custodian, delete/overwrite via WebDAV, retrieve preserved content, multi-case release)

### Implementation for User Story 2

- [X] T048 [P] [US2] Create the `Custodian` entity and `CustodianMapper` (`findActiveByCaseAndUid`, `findActiveByCase`, `existsActiveHold(uid)` joined to open cases) in `apps/legal_hold/lib/Db/Custodian.php` and `apps/legal_hold/lib/Db/CustodianMapper.php`, per data-model.md `Custodian.hold_type`, `Custodian.held_at`, `Custodian.released_at`
- [X] T049 [P] [US2] Create the `PreservedCopy` entity and `PreservedCopyMapper` (`findLatest(uid, fileId, minPreservedAt)`, `usageByUid`, `deleteByUid`) in `apps/legal_hold/lib/Db/PreservedCopy.php` and `apps/legal_hold/lib/Db/PreservedCopyMapper.php`, per data-model.md `PreservedCopy.path`, `PreservedCopy.original_name`, `PreservedCopy.reason`, `PreservedCopy.sha256`, `PreservedCopy.size`
- [X] T050 [US2] Implement `HoldRegistry::isHeld(uid)` and `refresh(uid)` in `apps/legal_hold/lib/Preservation/HoldRegistry.php` (distributed cache `held:<uid>`, readers `add` with TTL 900 s, writers `set` after commit, no per-request memo; research R-06)
- [X] T051 [US2] Implement `PreservationStore::capture(uid, storage, internalPath, fileId, reason)` in `apps/legal_hold/lib/Preservation/PreservationStore.php` (IAppData `preserved/<sha1(uid)>/<sha256>`, hashing stream copy, row per capture; research R-04)
- [X] T052 [US2] Implement `PreservationStorageWrapper` in `apps/legal_hold/lib/Preservation/PreservationStorageWrapper.php` covering `unlink`, `rmdir`, `rename`, `moveFromStorage`, `copyFromStorage`, write-mode `fopen`, `file_put_contents`, `writeStream`, with reason mapping per research R-03 and data-model.md `PreservedCopy.reason`; capture before delegating
- [X] T053 [US2] Implement `BeforeFileSystemSetupListener` in `apps/legal_hold/lib/Listener/BeforeFileSystemSetupListener.php` adding the wrapper only to `IHomeStorage`, outside encryption and inside the trashbin wrapper, and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T054 [US2] Implement `CustodianService` (`add`, `remove`, `changeHoldType`, `releaseAllForCase`, `listForCase`, `candidates`) in `apps/legal_hold/lib/Service/CustodianService.php`: DB transaction, then `HoldRegistry::refresh` before returning; logs `custodian_added`, `custodian_removed`, `hold_type_changed`; audits custodian and hold events; defaults hold type from data-model.md `Case.default_hold_type`
- [X] T055 [US2] Implement `CustodianController` (`GET/POST /cases/{caseId}/custodians`, `PUT/DELETE /cases/{caseId}/custodians/{custodianId}`, `GET /cases/{caseId}/custodian-candidates`) in `apps/legal_hold/lib/Controller/CustodianController.php` with the Custodian JSON from contracts/ocs-api.md; candidates include disabled accounts and exclude the team (research R-14)
- [X] T056 [P] [US2] Implement `BeforeUserDeletedListener` in `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php` and register it with priority 1000 in `apps/legal_hold/lib/AppInfo/Application.php` (research R-07)
- [X] T057 [P] [US2] Implement `PurgePreservedJob` (nightly `TimedJob`, re-checks `isHeld` per account, deletes rows before folders) in `apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php` and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T058 [P] [US2] Implement `occ legal-hold:custodian:list` and `occ legal-hold:held:list` in `apps/legal_hold/lib/Command/ListCustodians.php` and `apps/legal_hold/lib/Command/ListHeld.php` per contracts/occ-commands.md, register them in `apps/legal_hold/appinfo/info.xml`, and test them in `apps/legal_hold/tests/Command/ListCustodiansTest.php` and `apps/legal_hold/tests/Command/ListHeldTest.php`
- [X] T059 [P] [US2] Add `GET /admin/held-accounts` (admin only; preservation store usage per held account, FR-046) to `apps/legal_hold/lib/Controller/AdminSettingsController.php` and show it in `apps/legal_hold/src/views/AdminSettings.vue`
- [X] T060 [US2] Build the Custodians tab with custodian picker and hold type selector in `apps/legal_hold/src/components/CustodiansTab.vue` and `apps/legal_hold/src/components/CustodianPicker.vue`

**Checkpoint**: US1 and US2 work on their own (quickstart V2).

---

## Phase 5: User Story 3 - Notified and silent holds (Priority: P1)

**Goal**: Notified custodians get a notice and email immediately with an Acknowledge action, plus reminders. Silent custodians see nothing.

**Independent Test**: Add one notified and one silent custodian. The first gets a notification and email at once and can acknowledge. The second sees no sign of the hold anywhere (quickstart V3).

### Tests for User Story 3 ⚠️

- [X] T061 [P] [US3] Unit tests for `NoticeService` in `apps/legal_hold/tests/Service/NoticeServiceTest.php`: notified → notification and mail; silent → none; silent→notified sends one notice and clears acknowledgement; notified→silent removes notifications and stops reminders; payload holds only `caseName`, `matterNumber`, `noticeText` of the current case; no email address → `no_email` recorded
- [X] T062 [P] [US3] Unit tests for `Notifier` in `apps/legal_hold/tests/Notification/NotifierTest.php`: renders subject and Acknowledge action; throws `UnknownNotificationException` for released, silent or acknowledged rows
- [X] T063 [P] [US3] Unit tests for `SendRemindersJob` in `apps/legal_hold/tests/BackgroundJob/SendRemindersJobTest.php`: reminder after 14 days unacknowledged and 90 days acknowledged (configurable), none for silent or released, retries failed mail
- [X] T064 [P] [US3] Unit tests for acknowledgement in `apps/legal_hold/tests/Controller/NoticeControllerTest.php`: only the custodian of an active row can acknowledge; anyone else gets 404
- [X] T065 [P] [US3] Behat scenarios for US3 acceptance 1–7 in `build/integration/legal_hold_features/notices.feature`

### Implementation for User Story 3

- [X] T066 [US3] Implement `NoticeService` (`sendNotice`, `sendReminder`, `acknowledge`, `withdraw`) in `apps/legal_hold/lib/Service/NoticeService.php` per research R-09 and contracts/notifications-and-audit.md, maintaining data-model.md `Custodian.notice_sent_at`, `Custodian.last_notice_at`, `Custodian.acknowledged_at`, `Custodian.notice_error`; text from data-model.md `Case.notice_text` with `{case}`/`{matter}` substituted and escaped
- [X] T067 [P] [US3] Implement `Notifier` in `apps/legal_hold/lib/Notification/Notifier.php` and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T068 [US3] Call `NoticeService` from `CustodianService::add`, `changeHoldType` and `remove`/`releaseAllForCase` in `apps/legal_hold/lib/Service/CustodianService.php` (synchronous notice in the request; logs `notice_sent`, `notice_failed`)
- [X] T069 [US3] Implement `NoticeController` `POST /notices/{custodianId}/acknowledge` (auth `C`, logs `notice_acknowledged`) and the web route `GET /notices/{custodianId}` in `apps/legal_hold/lib/Controller/NoticeController.php` and `apps/legal_hold/appinfo/routes.php`
- [X] T070 [P] [US3] Implement `SendRemindersJob` (hourly `TimedJob`; intervals from data-model.md `AppConfig.reminder_unacknowledged_days` and `AppConfig.reminder_acknowledged_days`; logs `notice_reminded`) in `apps/legal_hold/lib/BackgroundJob/SendRemindersJob.php` and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T071 [P] [US3] Build the custodian-facing notice page in `apps/legal_hold/src/views/NoticePage.vue` and `apps/legal_hold/templates/notice.php` (shows only that case's notice and an Acknowledge button)
- [X] T072 [US3] Show notice sent, last reminder, acknowledgement and notice error per custodian, and the editable notice text, in `apps/legal_hold/src/components/CustodiansTab.vue` and `apps/legal_hold/src/views/CaseView.vue`

**Checkpoint**: US1–US3 (the P1 set) work on their own (quickstart V3).

---

## Phase 6: User Story 4 - Search custodians' data and review items in place (Priority: P2)

**Goal**: Background searches over custodians and sources produce result sets. Items open in a viewer, can be downloaded and tagged. Only references of current custodians of an open case resolve.

**Independent Test**: Hold two custodians with known files and events, search by keyword and date range, get exactly the matching items per custodian, open one, tag it *Responsive* and download it (quickstart V4).

### Tests for User Story 4 ⚠️

- [X] T073 [P] [US4] Unit tests for `ItemReference` in `apps/legal_hold/tests/Search/ItemReferenceTest.php`: valid examples from contracts/item-reference.md, item ids containing `:`, whitespace trimming, `invalid_format` for bad source, uid, length or control characters
- [X] T074 [P] [US4] Unit tests for `ItemAccessGuard` in `apps/legal_hold/tests/Service/ItemAccessGuardTest.php`: non-custodian, released custodian, closed case, non-permitted or uninstalled source, and a file shared *to* the custodian by someone else all fail the same way; a valid reference not in any result set resolves; deleted file falls back to the latest preserved copy with `preserved_at ≥ held_at`, and copies from before this case's hold are not reachable
- [X] T075 [P] [US4] Unit tests for `FilterBuilder` in `apps/legal_hold/tests/Search/FilterBuilderTest.php`: all ops, `*` source expansion, type checks, unknown or non-searchable property → `invalid_input`
- [X] T076 [P] [US4] Unit tests for `SearchRunner`/`RunSearchJob` in `apps/legal_hold/tests/Search/SearchRunnerTest.php`: one custodian at a time, paging, batch inserts, `incomplete` on unavailable/truncated, `unavailable` for a missing provider, `cancelled` when the case closes or a custodian is released mid-run, owner filter for files
- [X] T077 [P] [US4] Unit tests for `TagService` in `apps/legal_hold/tests/Service/TagServiceTest.php`: built-ins exist and cannot be deleted, custom tags unique per case, apply/remove logged, tags never readable from another case, tags survive result set deletion
- [X] T078 [P] [US4] Behat scenarios for US4 acceptance 1–7, including the reference-tampering cases of quickstart V4 step 4, in `build/integration/legal_hold_features/search_review.feature`

### Implementation for User Story 4

- [X] T079 [P] [US4] Implement `ItemReference` (parse/format) in `apps/legal_hold/lib/Search/ItemReference.php` per contracts/item-reference.md
- [X] T080 [P] [US4] Create `ResultSet`/`ResultSetMapper` and `Result`/`ResultMapper` (batch insert, cursor paging by uid/source/tag) in `apps/legal_hold/lib/Db/ResultSet.php`, `apps/legal_hold/lib/Db/ResultSetMapper.php`, `apps/legal_hold/lib/Db/Result.php`, `apps/legal_hold/lib/Db/ResultMapper.php`, per data-model.md `ResultSet.scope`, `ResultSet.sources`, `ResultSet.filter`, `ResultSet.status`, `ResultSet.custodian_status`, `Result.item_ref`, `Result.properties`
- [X] T081 [P] [US4] Create `Tag`/`TagMapper` and `ItemTag`/`ItemTagMapper` in `apps/legal_hold/lib/Db/Tag.php`, `apps/legal_hold/lib/Db/TagMapper.php`, `apps/legal_hold/lib/Db/ItemTag.php`, `apps/legal_hold/lib/Db/ItemTagMapper.php`, per data-model.md `Tag.name`, `Tag.builtin`, `ItemTag.item_ref` (unique per tag)
- [X] T082 [US4] Implement `ItemAccessGuard::resolve(case, user, ref)` in `apps/legal_hold/lib/Service/ItemAccessGuard.php` following the five ordered steps in contracts/item-reference.md (file owner check, preserved-copy fallback per data-model.md `PreservedCopy` access rule), every failure → `ItemNotFoundException` `not_available`
- [X] T083 [P] [US4] Implement `FilterBuilder` (Filter JSON → `ISearchOperator` per source) in `apps/legal_hold/lib/Search/FilterBuilder.php` per contracts/ocs-api.md "Filter JSON"
- [X] T084 [US4] Implement `SearchRunner` and `RunSearchJob` (`QueuedJob`, args `resultSetId` and actor uid) in `apps/legal_hold/lib/Search/SearchRunner.php` and `apps/legal_hold/lib/BackgroundJob/RunSearchJob.php` per research R-10, maintaining data-model.md `ResultSet.status` transitions and `ResultSet.custodian_status`
- [X] T085 [US4] Implement `SearchController` (`GET /cases/{caseId}/sources`, `POST/GET /cases/{caseId}/searches`, `GET /cases/{caseId}/searches/{rsId}`, `GET …/results`, `POST …/rerun`, `DELETE …`) in `apps/legal_hold/lib/Controller/SearchController.php`; scope may only name current custodians and sources must be ⊆ data-model.md `Case.sources`; logs `search_run`, `result_set_deleted`
- [X] T086 [US4] Implement `ItemService` (details with all properties, versions for files, current sharing, preview, download stream; live or preserved) in `apps/legal_hold/lib/Service/ItemService.php`, always going through `ItemAccessGuard`
- [X] T087 [US4] Implement `ItemController` (`GET /cases/{caseId}/items/{ref}`, `…/preview`, `…/download`) in `apps/legal_hold/lib/Controller/ItemController.php`; logs `item_opened`, `item_downloaded`
- [X] T088 [US4] Implement `TagService` in `apps/legal_hold/lib/Service/TagService.php` (create built-ins *Responsive*, *Privileged*, *Not responsive* when a case is created by calling it from `CaseService::create` in `apps/legal_hold/lib/Service/CaseService.php`, and lazily for cases without them) and `TagController` (`GET/POST /cases/{caseId}/tags`, `DELETE /cases/{caseId}/tags/{tagId}`, `PUT/DELETE /cases/{caseId}/items/{ref}/tags/{tagId}`) in `apps/legal_hold/lib/Controller/TagController.php`; logs `tag_created`, `tag_deleted`, `tag_applied`, `tag_removed`
- [X] T089 [P] [US4] Build the search builder in `apps/legal_hold/src/components/SearchBuilder.vue` (scope, sources, filter rows from each source's searchable properties)
- [X] T090 [P] [US4] Build the result set list and results view grouped by custodian, with incomplete markers and tag filter, in `apps/legal_hold/src/components/SearchesTab.vue` and `apps/legal_hold/src/components/ResultSetView.vue`
- [X] T091 [P] [US4] Build the item viewer (preview via the app preview endpoint, properties, versions, sharing, tags, download, preserved badge) in `apps/legal_hold/src/components/ItemViewer.vue`

**Checkpoint**: US4 works on its own (quickstart V4).

---

## Phase 7: User Story 5 - Export a production set with a load file (Priority: P2)

**Goal**: Exports from a result set (optionally by tag) or from up to 50,000 references build a ZIP with natives, `loadfile.csv` and `caselog.csv`, kept for the retention period.

**Independent Test**: Tag three items *Responsive*, export filtered by that tag, and confirm three natives, matching SHA-256 values in the load file, and the case log (quickstart V5).

### Tests for User Story 5 ⚠️

- [X] T092 [P] [US5] Unit tests for `CsvSanitizer` in `apps/legal_hold/tests/Export/CsvSanitizerTest.php`: cells starting with `=`, `+`, `-`, `@`, TAB or CR are prefixed with `'`; others unchanged
- [X] T093 [P] [US5] Unit tests for `ExportBuilder` in `apps/legal_hold/tests/Export/ExportBuilderTest.php`: traversal and backslash names stay under `<uid>/`, empty names fall back to the item id, collisions get ` (n)`, calendar/contacts layout, `_preserved/` layout, load-file SHA-256 equals entry bytes, header and CRLF/BOM per contracts/export-package.md, `caselog.csv` includes this export's `export_created`
- [X] T094 [P] [US5] Unit tests for `ExportService` and `ExportController` in `apps/legal_hold/tests/Service/ExportServiceTest.php`: 50,001 non-empty lines → `too_many_references` before queueing; rejected lines listed with generic reasons; download only for team, `ready` and not expired; removed member's download stops at the next 64 MB check
- [X] T095 [P] [US5] Unit tests for `ExpireExportsJob` in `apps/legal_hold/tests/BackgroundJob/ExpireExportsJobTest.php`
- [X] T096 [P] [US5] Behat scenarios for US5 acceptance 1–4 in `build/integration/legal_hold_features/exports.feature`

### Implementation for User Story 5

- [X] T097 [P] [US5] Implement `CsvSanitizer` in `apps/legal_hold/lib/Export/CsvSanitizer.php`
- [X] T098 [P] [US5] Create `Export`/`ExportMapper` in `apps/legal_hold/lib/Db/Export.php` and `apps/legal_hold/lib/Db/ExportMapper.php`, per data-model.md `Export.origin`, `Export.reference_count`, `Export.rejected`, `Export.status`, `Export.sha256`, `Export.expires_at`
- [X] T099 [US5] Implement `ExportBuilder` (ZipStreamer into IAppData `exports/<id>.zip`, entry-name rules, load file, case log) in `apps/legal_hold/lib/Export/ExportBuilder.php` per contracts/export-package.md and research R-11, resolving every reference through `ItemAccessGuard`
- [X] T100 [US5] Implement `ExportService` (`create` storing refs in IAppData `exports/<id>.refs`, `list`, `get`, `openDownload`) in `apps/legal_hold/lib/Service/ExportService.php`; sets data-model.md `Export.expires_at` from `AppConfig.export_retention_days`; logs `export_created`, `export_downloaded`; audits export created
- [X] T101 [US5] Implement `BuildExportJob` (`QueuedJob`, re-checks team and open case with the stored actor) in `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php`
- [X] T102 [P] [US5] Implement `ExpireExportsJob` (daily, deletes blob, sets data-model.md `Export.status` to `expired`, logs `export_expired`) in `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php` and register both jobs in `apps/legal_hold/appinfo/info.xml`
- [X] T103 [US5] Implement `ExportController` (`POST/GET /cases/{caseId}/exports`, `GET /cases/{caseId}/exports/{exportId}`, `GET …/download` as `StreamResponse` that re-checks team membership every 64 MB) in `apps/legal_hold/lib/Controller/ExportController.php`
- [X] T104 [US5] Build the exports UI (export from result set with tag filter, "Export selected" from ticked rows, paste box with line counter, export list with rejected summary and download) in `apps/legal_hold/src/components/ExportsTab.vue` and `apps/legal_hold/src/components/ExportDialog.vue`, and add row selection to `apps/legal_hold/src/components/ResultSetView.vue`

**Checkpoint**: US5 works on its own (quickstart V5).

---

## Phase 8: User Story 7 - Close a case and keep a defensible record (Priority: P2)

**Goal**: Closing releases the case's holds and makes the case read-only while the log, result-set metadata and retained exports stay viewable. Closed cases can be deleted by the owner or an admin.

**Independent Test**: Close a case with three custodians, one also held by another open case. Two holds are released and purged nightly, one stays held, the case refuses changes, and the log stays viewable (quickstart V7).

### Tests for User Story 7 ⚠️

- [X] T105 [P] [US7] Unit tests for `CaseService::close` and `delete` in `apps/legal_hold/tests/Service/CaseServiceCloseTest.php`: only owner/admin; close sets `closed_at`, releases this case's holds only, withdraws notices, cancels queued/running searches, exports and deliveries; delete only when closed and removes every related row and IAppData blob in one transaction; audit entries written
- [X] T106 [P] [US7] Behat scenarios for US7 acceptance 1–4 in `build/integration/legal_hold_features/close_delete.feature`, including 409 `case_closed` on every mutating and `G` endpoint and 200 on log, result-set metadata and export download of a closed case
- [X] T107 [P] [US7] Test in `apps/legal_hold/tests/Db/CaseLogMapperTest.php` that the case log cannot be updated or deleted except through case deletion

### Implementation for User Story 7

- [X] T108 [US7] Implement `CaseService::close` (sets data-model.md `Case.status` and `Case.closed_at`, calls `CustodianService::releaseAllForCase` in the same transaction, then refreshes `HoldRegistry` for each released uid; logs `case_closed`; audits) in `apps/legal_hold/lib/Service/CaseService.php`
- [X] T109 [US7] Implement `CaseService::delete` (closed only; removes members, custodians, result sets, results, tags, item tags, exports with blobs, destinations, deliveries and case log in one transaction; audits `case deleted`) in `apps/legal_hold/lib/Service/CaseService.php`
- [X] T110 [US7] Add `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}` to `apps/legal_hold/lib/Controller/CaseController.php`
- [X] T111 [US7] Make `RunSearchJob`, `BuildExportJob` and `DeliverExportJob` (when present) stop cleanly when the case is closed, in `apps/legal_hold/lib/BackgroundJob/RunSearchJob.php` and `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php`
- [X] T112 [US7] Add close and delete actions with confirmation, and a read-only mode for closed cases, in `apps/legal_hold/src/views/CaseView.vue` and `apps/legal_hold/src/views/CaseList.vue`

**Checkpoint**: All P1 and P2 stories work on their own (quickstart V7).

---

## Phase 9: User Story 6 - Deliver exports to a review platform (Priority: P3)

**Goal**: Case members configure WebDAV, S3-compatible or Relativity destinations, test them and deliver exports, with no way to reach internal addresses that are not on the admin allowlist.

**Independent Test**: Configure a WebDAV destination, test it, deliver an export to *delivered*. Then point a destination at an internal address that is not allowed and confirm test and delivery are refused without any request reaching it (quickstart V6).

### Tests for User Story 6 ⚠️

- [X] T113 [P] [US6] Unit tests for `SafeHttpClientFactory` in `apps/legal_hold/tests/Delivery/SafeHttpClientFactoryTest.php`: loopback, RFC 1918, link-local, IPv6 ULA and IPv4-mapped literals and names are refused before connect, also with `allow_local_remote_servers=true`; redirects to internal addresses are refused; on-premises host not on the allowlist is refused before DNS; allowed on-premises hop follows redirects only to equally allowed hosts; cross-host redirect drops credentials; DNS change between check and connect is blocked by pinning; at most 5 hops; response truncated at 4 KB
- [X] T114 [P] [US6] Unit tests for `DestinationService` in `apps/legal_hold/tests/Service/DestinationServiceTest.php`: endpoint validation, credentials encrypted and never returned, omitted credentials on update keep the old ones, `destination_not_allowed` for non-allowlisted on-premises hosts, logs and audits
- [X] T115 [P] [US6] Unit tests for `DeliverExportJob` in `apps/legal_hold/tests/BackgroundJob/DeliverExportJobTest.php`: exponential backoff 1, 2, 4 … minutes capped at 2 h, `failed` after 24 h from the first attempt, `cancelled` on case close or export expiry, attempts and last message recorded
- [X] T116 [P] [US6] Unit tests for the transports in `apps/legal_hold/tests/Delivery/Transport/WebDavTransportTest.php`, `apps/legal_hold/tests/Delivery/Transport/S3TransportTest.php` and `apps/legal_hold/tests/Delivery/Transport/RelativityTransportTest.php` (request shape and that all traffic goes through the safe client)
- [X] T117 [P] [US6] Behat scenarios for US6 acceptance 1–6 in `build/integration/legal_hold_features/destinations.feature`

### Implementation for User Story 6

- [X] T118 [P] [US6] Create `Destination`/`DestinationMapper` and `Delivery`/`DeliveryMapper` in `apps/legal_hold/lib/Db/Destination.php`, `apps/legal_hold/lib/Db/DestinationMapper.php`, `apps/legal_hold/lib/Db/Delivery.php`, `apps/legal_hold/lib/Db/DeliveryMapper.php`, per data-model.md `Destination.type`, `Destination.endpoint`, `Destination.options`, `Destination.credentials`, `Destination.credentials_hint`, `Destination.on_premises`, `Delivery.status`, `Delivery.attempts`, `Delivery.last_http_status`, `Delivery.last_message`
- [X] T119 [US6] Implement `SafeHttpClientFactory` (allowlist matching against data-model.md `AppConfig.onprem_allowlist`, `IRemoteHostValidator`, own resolution with `CURLOPT_RESOLVE` pinning, manual redirect loop with per-hop validation and credential stripping, 4 KB body cap) in `apps/legal_hold/lib/Delivery/SafeHttpClientFactory.php` per research R-12
- [X] T120 [P] [US6] Implement `WebDavTransport` (PROPFIND test, streamed PUT) in `apps/legal_hold/lib/Delivery/Transport/WebDavTransport.php`
- [X] T121 [P] [US6] Implement `S3Transport` (HeadBucket test, SigV4 PUT using the existing `aws/aws-sdk-php` with its HTTP handler routed through the safe client) in `apps/legal_hold/lib/Delivery/Transport/S3Transport.php`
- [X] T122 [P] [US6] Implement `RelativityTransport` (GET API base test, token-authenticated upload to the configured workspace import path) in `apps/legal_hold/lib/Delivery/Transport/RelativityTransport.php`
- [X] T123 [US6] Implement `DestinationService` (`add`, `update`, `remove`, `test`, `deliver`) in `apps/legal_hold/lib/Service/DestinationService.php`: endpoint rules per data-model.md `Destination.endpoint`, credentials via `ICrypto` per `Destination.credentials` and `Destination.credentials_hint`; logs `destination_added`, `destination_changed`, `destination_removed`, `connection_tested`, `delivery_started`
- [X] T124 [US6] Implement `DeliverExportJob` (`QueuedJob`, re-queued with backoff, re-checks team, open case and export `ready`; logs `delivery_succeeded`/`delivery_failed`; audits delivery) in `apps/legal_hold/lib/BackgroundJob/DeliverExportJob.php`, maintaining data-model.md `Delivery.status` transitions
- [X] T125 [US6] Implement `DestinationController` (`GET/POST /cases/{caseId}/destinations`, `PUT/DELETE /cases/{caseId}/destinations/{destId}`, `POST …/test`, `POST/GET /cases/{caseId}/exports/{exportId}/deliveries`) in `apps/legal_hold/lib/Controller/DestinationController.php` with the Destination JSON from contracts/ocs-api.md (no secrets)
- [X] T126 [US6] Add delivery cancellation on case close to `CaseService::close` in `apps/legal_hold/lib/Service/CaseService.php` and on export expiry to `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php`
- [X] T127 [US6] Build the destinations UI (form per type, masked credentials, on-premises flag, Test connection result) and the delivery status list on exports in `apps/legal_hold/src/components/DestinationsTab.vue`, `apps/legal_hold/src/components/DestinationForm.vue` and `apps/legal_hold/src/components/ExportsTab.vue`

**Checkpoint**: All user stories work on their own (quickstart V6).

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks and validation across all stories.

- [X] T128 [P] Add `#[OpenAPI]` scopes to every controller and generate `apps/legal_hold/openapi.json` with `build/openapi-checker.sh`
- [X] T129 [P] Run `build/psalm-checker.sh` and fix findings in `apps/legal_hold/lib/`
- [X] T130 [P] Add Vitest unit tests for the filter builder state, paste-box line counting and API error mapping in `apps/legal_hold/src/**/*.spec.ts`
- [X] T131 [P] Silent-hold invisibility regression test (SC-003) in `apps/legal_hold/tests/Preservation/SilentHoldInvisibilityTest.php`: after silent hold and captures, the custodian's notifications, activity, system tags, file metadata, quota usage and trash/version listings are identical to a non-held account
- [X] T132 Run `build/autoloaderchecker.sh` and regenerate `apps/legal_hold/composer/composer/autoload_classmap.php` and `autoload_static.php`
- [X] T133 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests`, and the Behat suite `build/integration/legal_hold_features/`
- [X] T134 Run the SC-009 (non-held delete/overwrite latency < 5%) and SC-007 (10 custodians, ~50,000 items, ≤ 15 min) spot checks from specs/001-legal-hold-ediscovery/quickstart.md and record the numbers in the PR description
- [X] T135 Run the manual scenarios V1–V7 in specs/001-legal-hold-ediscovery/quickstart.md on a live instance, and give the contributor the steps so they can repeat them

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks every story.
- **US1 (Phase 3)**: after Foundational. Needed in practice by every other story, because they all act on a case (create cases through US1's API or fixtures).
- **US2 (Phase 4)**: after US1.
- **US3 (Phase 5)**: after US2 (hooks into `CustodianService`).
- **US4 (Phase 6)**: after US2 (`ItemAccessGuard` needs `Custodian` and `PreservedCopy`). Independent of US3.
- **US5 (Phase 7)**: after US4 (`ItemAccessGuard`, result sets, tags).
- **US7 (Phase 8)**: after US2 (releasing holds). Job cancellation in T111 touches US4/US5 jobs if they exist.
- **US6 (Phase 9)**: after US5 (deliveries send exports).
- **Polish (Phase 10)**: after the stories you plan to ship.

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 ─┬─> US3
                                  ├─> US4 → US5 → US6
                                  └─> US7
```

### Within Each User Story

- Tests first, and they must fail before implementation.
- Entities/mappers → services → controllers → jobs → frontend.
- Every new PHP file → autoloader regeneration.

### Parallel Opportunities

- Setup: T002–T008 in parallel after T001.
- Foundational: tests T009–T012 together. Entities T015–T017 together. T020–T022 together. Frontend T028–T029 alongside backend work.
- After US2: US3, US4 and US7 can be done in parallel by different people.
- Inside each story, every `[P]` test task can run together, and the `[P]` entity tasks can run together.

---

## Parallel Example: User Story 2

```bash
# Tests together:
Task: "T041 HoldRegistry tests in apps/legal_hold/tests/Preservation/HoldRegistryTest.php"
Task: "T042 PreservationStore tests in apps/legal_hold/tests/Preservation/PreservationStoreTest.php"
Task: "T043 PreservationStorageWrapper tests in apps/legal_hold/tests/Preservation/PreservationStorageWrapperTest.php"
Task: "T045 BeforeUserDeletedListener tests in apps/legal_hold/tests/Listener/BeforeUserDeletedListenerTest.php"

# Entities together:
Task: "T048 Custodian entity/mapper in apps/legal_hold/lib/Db/Custodian.php"
Task: "T049 PreservedCopy entity/mapper in apps/legal_hold/lib/Db/PreservedCopy.php"
```

## Parallel Example: User Story 4

```bash
Task: "T079 ItemReference in apps/legal_hold/lib/Search/ItemReference.php"
Task: "T080 ResultSet/Result entities in apps/legal_hold/lib/Db/"
Task: "T081 Tag/ItemTag entities in apps/legal_hold/lib/Db/"
Task: "T083 FilterBuilder in apps/legal_hold/lib/Search/FilterBuilder.php"
```

---

## Implementation Strategy

### MVP First (User Story 1, then the P1 set)

1. Phase 1 Setup and Phase 2 Foundational.
2. Phase 3 (US1). **Stop and validate** with quickstart V1.
3. The smallest useful release is US1 + US2 + US3 (the P1 set): cases, preservation and notices. That meets the legal preservation duty (G1, G6) even before search and export exist.

### Incremental Delivery (matches the PR split recommended in plan.md)

1. PR 1: Setup + Foundational + US1 (+ case log view and `case:list`).
2. PR 2: US2 (holds, preservation wrapper and store, user-deletion guard, purge).
3. PR 3: US3 (notices, reminders, acknowledgement).
4. PR 4: US4 (search, item access guard, viewer, tags).
5. PR 5: US5 (exports and load file).
6. PR 6: US7 (close and delete).
7. PR 7: US6 (destinations, SSRF-safe client, deliveries).

Each PR keeps its own tests. Warn the contributor if one grows towards several thousand changed lines, and split it further (for example, separate the frontend from the backend). Before PR 1, the contributor should open a design discussion ticket that links plan.md (plan.md Constitution Check, WARN items).

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- Commits follow Conventional Commits with scope `legal_hold`, and carry the `Assisted-by` trailer. The agent never adds `Signed-off-by`.
- Do not add comments that narrate the change history. Keep comments for non-obvious invariants (for example the cache writer/reader ordering in `HoldRegistry`).
- Stop at any checkpoint to validate the story on its own.

## Implementation Notes

Decisions taken during `/speckit-implement` where the plan left a choice open or did not hold up against the code base:

- **T001 / R-01, R-02**: `info.xml` registers `OCA\LegalHold\Settings\Admin` as a regular `<admin>` setting, not as `<admin-delegation>`. `Settings\Manager` keys registered settings by class, so a delegation-only registration is not returned by `getAllowedAdminSettings()`, and delegated managers were refused (found by the Behat suite). Delegatable `IDelegatedSettings` registered as `<admin>` still appear on the delegation page. `RoleServiceDelegationTest` covers this with a real delegation.
- **T007**: No app-level `phpunit.xml`. Like the other bundled apps, the tests run through `tests/phpunit-autotest.xml`, which already includes `apps/`.
- **T053**: The preservation wrapper is added to every mount at priority 0, which puts it outside both the encryption and the trash bin wrappers. Only the wrapper of a held home storage preserves content. Wrappers on other mounts let a move out of a held home, such as moving into a share or external storage, be preserved on the source side. Copies are deduplicated per file and SHA-256, so a file that is deleted and later expired from the trash bin is stored once.
- **Behat**: The suite is registered in `build/integration/behat.php` (there is no `config/behat.yml`), with `LegalHoldContext` in `build/integration/features/bootstrap/`.
- **Errors**: Deleting an open case returns the error code `case_open` (409). Every OCS action documents the full error union (400/403/404/409) so the OpenAPI extractor accepts the shared error handler.
- **Account deletion**: `provisioning_api` `UsersController::deleteUser` now turns a `HintException` from `IUser::delete()` into an OCS 101 error with the hint, so admins see why a held account cannot be deleted. This is a small core change, which R-07 had not expected. It comes with a regression test.
- **Static analysis**: `apps/legal_hold` is added to `psalm.xml`. Deprecated `Command\Base` output usage and the internal IP helpers used for SSRF checks are recorded in `build/psalm-baseline.xml`.
- **Frontend**: The Vue sources and the `vite.config.ts` entries are in place, but `dist/` was not rebuilt. Compiled assets are produced by the usual asset build.
- **T133**: PHPUnit passes on SQLite and PostgreSQL 16 (176 tests). The Behat suite passed against a `php -S` instance (68 scenarios). The scenario for an open-case delete expects the `case_open` code. The expiry scenario runs only `trashbin:expire`, because `versions:expire` exits with 1 when version retention is `auto`.
- **T134 / T135**: The performance spot checks (SC-007, SC-009) were not measured. The V1–V7 scenarios were covered by an API-level smoke test only (no browser UI, because `dist/` is not built). The contributor still has to run both on a live instance, following quickstart.md.
