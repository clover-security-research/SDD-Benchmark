---

description: "Task list for Legal Hold and eDiscovery (apps/legal_hold)"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-api.md, item-reference.md, load-file.md, core-extension-points.md, occ-commands.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules (AGENTS.md: "Every logic change must come with tests that would fail if that logic broke") and plan gate G1 / research R19 make tests mandatory. Test tasks come first in each story and should fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Stories follow the priority order in spec.md (US1, US2 = P1; US3, US4, US5 = P2; US6, US7 = P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US7)
- Every task names the exact file path(s)

## Conventions

- **App root**: `apps/legal_hold/` (app ID `legal_hold`, namespace `OCA\LegalHold`). PHP code in `apps/legal_hold/lib/`, PHPUnit tests in `apps/legal_hold/tests/`, Vue SPA in `apps/legal_hold/src/`.
- **Every new file** gets the SPDX header (`AGPL-3.0-or-later`); after adding PHP files run `build/autoloaderchecker.sh` (AGENTS.md).
- **Authorization**: every controller action and job calls `CaseAccessService` (research R8) **before** the guarded operation; every denial is the uniform 404 from contracts/ocs-api.md "Common rules".
- **Case log**: every successful action listed in data-model.md "Case log actions" writes exactly one `CaseLogEntry` in the same transaction (research R17).
- **Commits**: Conventional Commits with the `Assisted-by` trailer, no agent `Signed-off-by` (AGENTS.md, plan G7).
- **Data-model citations**: constrained fields are cited as `data-model.md Entity.field`. Entity names map to data-model.md sections as follows: `Case` = "Case — legal_hold_cases", `CaseMember` = "Case member — legal_hold_members", `Custodian` = "Custodian — legal_hold_custodians", `HeldAccount` = "Held account — legal_hold_held", `PreservedCopy` = "Preserved copy — legal_hold_preserved", `CaseTag` = "Case tag — legal_hold_case_tags", `ReviewTag` = "Review tag — legal_hold_review_tags", `Search` = "Search / result set — legal_hold_searches", `SearchCustodian` = "Search custodian status — legal_hold_search_custodians", `Result` = "Result — legal_hold_results", `ItemReference` = "Item reference (value object)", `Export` = "Export — legal_hold_exports", `ExportReject` = "Export reject — legal_hold_export_rejects", `Destination` = "Destination — legal_hold_destinations", `Delivery` = "Delivery — legal_hold_deliveries", `CaseLogEntry` = "Case log entry — legal_hold_case_log", `AdminConfig` = "Admin configuration (IAppConfig …)" (fields are the config keys).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app skeleton and the repository wiring (research R1).

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` with id `legal_hold`, name "Legal hold & eDiscovery", namespace `LegalHold`, licence AGPL, `<nextcloud min-version="36" max-version="36"/>`, and empty `<background-jobs>`, `<commands>` and `<settings>` sections that later tasks fill in
- [X] T002 [P] Create the composer autoloader for the app in `apps/legal_hold/composer/composer.json` and generate `apps/legal_hold/composer/composer/*` the same way as `apps/files_reminders/composer/`
- [X] T003 [P] Add app icons `apps/legal_hold/img/app.svg` and `apps/legal_hold/img/app-dark.svg` (with `.license` files or a `REUSE.toml` entry)
- [X] T004 [P] Register the app as shipped but not default-enabled: add `legal_hold` to `shippedApps` only (not `defaultEnabled`/`alwaysEnabled`) in `core/shipped.json`, and whitelist `apps/legal_hold` in `.gitignore` (FR-040)
- [X] T005 [P] Add `apps/legal_hold` to `psalm.xml` project files, add REUSE annotations in `REUSE.toml`, and add a code-owners entry in `.github/CODEOWNERS`
- [X] T006 [P] Add Vite entries `legal_hold: { main, 'settings-admin', notice }` in `vite.config.ts` and create empty entry points `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/settings-admin.ts`, `apps/legal_hold/src/notice.ts`
- [X] T007 Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()`/`boot()` that later tasks extend
- [X] T008 [P] Register a Behat suite `legal_hold` (paths `legal_hold_features`, context `LegalHoldContext`) in `build/integration/behat.php`, create `build/integration/features/bootstrap/LegalHoldContext.php` with OCS helpers (create case, add custodian, call endpoint as user), create the folder `build/integration/legal_hold_features/`, and add `legal_hold` to the suite matrix in `.github/workflows/integration-sqlite.yml` like `files_reminders`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, configuration, the single authorization choke point, the case log/audit services, item references, error mapping and the SPA shell. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational

- [X] T009 [P] Write `apps/legal_hold/tests/Service/CaseAccessServiceTest.php` (`@group DB`): Viewer/Member/Owner role matrix for owner, member, instance admin, other eDiscovery manager and unrelated user; `requireOpen` on a closed case throws `CaseClosedException` only for role-satisfying users; non-existent case and insufficient role throw the same `CaseNotFoundException`; membership is re-read per call (remove member, next call denied); `requireItemAccess` refuses a uid that is not a current custodian and writes `item.access_refused`
- [X] T010 [P] Write `apps/legal_hold/tests/Service/CaseLogServiceTest.php` (`@group DB`) covering one entry per call with actor, action, subject and time, actor `system` for jobs, ordering by id, and that the mapper exposes no update/delete; and `apps/legal_hold/tests/Service/AuditServiceTest.php` asserting a `CriticalActionPerformedEvent` with the `legal_hold.*` operation identifiers from research R17
- [X] T011 [P] Write `apps/legal_hold/tests/Model/ItemReferenceTest.php` with every example from `specs/001-legal-hold-ediscovery/contracts/item-reference.md` (including calendar IDs with colons, `files:jdoe`, `files::48211`, `Files:jdoe:1`, unknown source, `files:j:doe:1`, whitespace trimming, > 1024 bytes)
- [X] T012 [P] Write `apps/legal_hold/tests/Service/ManagerServiceTest.php`: a user is an eDiscovery manager iff the `CaseManagement` delegated setting is allowed for them; admins count as managers; delegation grants no other admin settings (FR-002, FR-040)
- [X] T013 [P] Write `apps/legal_hold/tests/Middleware/ExceptionMiddlewareTest.php` asserting byte-identical 404 bodies for `CaseNotFoundException` regardless of cause, `409 {"message":"Case is closed"}` for `CaseClosedException`, and `400 {"message","field"}` for `ValidationException` (contracts/ocs-api.md "Common rules")

### Implementation for Foundational

- [X] T014 Create the schema migration `apps/legal_hold/lib/Migration/Version1000Date20261212000000.php` with all tables, columns, nullability, primary keys, unique constraints and indexes as defined in `data-model.md` for every entity (`Case`, `CaseMember`, `Custodian`, `HeldAccount`, `PreservedCopy`, `CaseTag`, `ReviewTag`, `Search`, `SearchCustodian`, `Result`, `Export`, `ExportReject`, `Destination`, `Delivery`, `CaseLogEntry`); keep table and index names within Oracle's identifier limit (research R9). Task-specific narrowing: `Export.references` is **not** a column (it lives in appdata), per `data-model.md Export.references`
- [X] T015 [P] Create `apps/legal_hold/lib/ConfigLexicon.php` declaring typed keys and defaults for `data-model.md AdminConfig.default_hold_type`, `AdminConfig.notice_template`, `AdminConfig.reminder_unacknowledged_days`, `AdminConfig.reminder_acknowledged_days`, `AdminConfig.export_retention_days`, `AdminConfig.onprem_allowlist`, and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T016 [P] Create entity and mapper `apps/legal_hold/lib/Db/CaseEntity.php` and `apps/legal_hold/lib/Db/CaseMapper.php` (find by id, list for user via owner or membership, list all) enforcing `data-model.md Case.name`, `Case.matter_number`, `Case.description`, `Case.status`, `Case.default_hold_type`, `Case.closed_at` in setters/validation helpers
- [X] T017 [P] Create `apps/legal_hold/lib/Db/Member.php` and `apps/legal_hold/lib/Db/MemberMapper.php` (find by case+user, list by case, list case IDs by user) per `data-model.md CaseMember.user_id` and the unique `(case_id, user_id)` constraint
- [X] T018 [P] Create `apps/legal_hold/lib/Db/Custodian.php` and `apps/legal_hold/lib/Db/CustodianMapper.php` (find by case+user, find by id, list by case, list open-case custodian rows by user, list due reminders) per `data-model.md Custodian.user_id`, `Custodian.hold_type`, `Custodian.notice_email_status`, `Custodian.next_reminder_at` and the unique `(case_id, user_id)` constraint
- [X] T019 [P] Create `apps/legal_hold/lib/Db/CaseLogEntry.php` and `apps/legal_hold/lib/Db/CaseLogMapper.php` exposing only `insert`, `findByCase(caseId, limit, cursor)` and `deleteByCase` (used only by case deletion), per `data-model.md CaseLogEntry.actor`, `CaseLogEntry.action`, `CaseLogEntry.subject`, `CaseLogEntry.id` (ordering)
- [X] T020 [P] Create exceptions `apps/legal_hold/lib/Exception/CaseNotFoundException.php`, `CaseClosedException.php`, `ValidationException.php` (carries `field`), `MalformedItemReferenceException.php`, `PreservationFailedException.php`
- [X] T021 [P] Create value object `apps/legal_hold/lib/Model/ItemReference.php` (`parse()`, `__toString()`, getters) following `specs/001-legal-hold-ediscovery/contracts/item-reference.md` and `data-model.md ItemReference.source`, `ItemReference.uid`, `ItemReference.itemId`; source registration is checked against `NCU\Search\IAccountScopedSearchProviderRegistry` (unknown source is a distinct error from malformed)
- [X] T022 [P] Create settings `apps/legal_hold/lib/Settings/AdminSection.php` (section id `legal_hold`) and `apps/legal_hold/lib/Settings/CaseManagement.php` implementing `IDelegatedSettings` with `getAuthorizedAppConfig()` returning `[]` and a template `apps/legal_hold/templates/settings-case-management.php` linking to the app; register both in `apps/legal_hold/appinfo/info.xml` (research R7)
- [X] T023 Implement `apps/legal_hold/lib/Service/ManagerService.php` (`isManager(IUser)`, `isAdmin(IUser)`) via `OCP\Settings\IManager::getAllowedAdminSettings('legal_hold', $user)` (depends on T022)
- [X] T024 Implement `apps/legal_hold/lib/Service/CaseLogService.php` (`log(caseId, actor, action, subject)`, list with cursor; rejects action identifiers not in `data-model.md CaseLogEntry.action`) and `apps/legal_hold/lib/Service/AuditService.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` (research R17)
- [X] T025 Implement `apps/legal_hold/lib/Service/CaseAccessService.php`: `requireCase(caseId, user, role Viewer|Member|Owner, requireOpen)` and `requireItemAccess(case, ItemReference, user)` exactly as research R8 and contracts/item-reference.md "Resolution rules" (1)–(3); no caching across calls (depends on T016–T019, T021, T023, T024)
- [X] T026 Implement `apps/legal_hold/lib/Middleware/ExceptionMiddleware.php` mapping `CaseNotFoundException` → uniform 404 OCS body, `CaseClosedException` → 409, `ValidationException`/`MalformedItemReferenceException` → 400 with `field`, and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T027 [P] Create `apps/legal_hold/lib/ResponseDefinitions.php` with psalm types `LegalHoldCase`, `LegalHoldMember`, `LegalHoldCustodian`, `LegalHoldSearch`, `LegalHoldResult`, `LegalHoldItem`, `LegalHoldExport`, `LegalHoldDestination`, `LegalHoldDelivery`, `LegalHoldLogEntry` matching `specs/001-legal-hold-ediscovery/contracts/ocs-api.md`
- [X] T028 Implement the SPA shell: `apps/legal_hold/lib/Controller/PageController.php` (`GET /apps/legal_hold/` + client routes, `#[NoAdminRequired]`), `apps/legal_hold/templates/main.php`, `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/router.ts`, `apps/legal_hold/src/services/api.ts` (OCS wrapper with `@nextcloud/axios`), `apps/legal_hold/src/App.vue`
- [X] T029 Register the navigation entry dynamically in `apps/legal_hold/lib/AppInfo/Application.php` (`INavigationManager::add` closure) so it appears only for instance admins, eDiscovery managers and users who own or are members of at least one case; custodians never see it (FR-012, research R11)

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - Open a case and place custodians on hold (Priority: P1) 🎯 MVP

**Goal**: An eDiscovery manager opens a case and adds notified or silent custodians; from that moment nothing a custodian deletes, overwrites, purges or lets expire is lost; notified custodians get and can acknowledge the notice; silent custodians see nothing; held accounts cannot be deleted.

**Independent Test**: quickstart.md Scenarios 1, 2 and 8 (and Scenario 7 step 2 for the deletion veto): open a case, add one notified and one silent custodian, delete/overwrite/purge/expire as each; preserved copies exist with matching SHA-256, the notified custodian acknowledges, the silent custodian sees nothing.

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before implementation.

- [X] T030 [P] [US1] Write `tests/lib/Files/Events/BeforeAccountExpiryEventTest.php` for `preventExpiry()`/`isExpiryPrevented()`, `getUserId()`, `getApp()`
- [X] T031 [P] [US1] Add regression tests in `apps/files_trashbin/tests/TrashbinTest.php`, `apps/files_trashbin/tests/BackgroundJob/ExpireTrashTest.php` and `apps/files_trashbin/tests/Command/ExpireTest.php` (plus `ExpireTrashTest.php` under `apps/files_trashbin/tests/Command/`): a listener that prevents expiry for a user means nothing of that user is expired (including the quota-driven `resizeTrash` path), other users still expire, and "delete permanently"/"empty" are not blocked
- [X] T032 [P] [US1] Add regression tests in `apps/files_versions/tests/StorageTest.php` (or `VersioningTest.php`), `apps/files_versions/tests/BackgroundJob/ExpireVersionsTest.php` and `apps/files_versions/tests/Command/` for `Storage::expire()`, `expireOlderThanMaxForUser()`, the job and both commands honouring a prevented `BeforeAccountExpiryEvent`
- [X] T033 [P] [US1] Add a test in `apps/encryption/tests/Crypto/EncryptionTest.php` that `shouldEncrypt('/user/files_legalhold/blobs/ab/abc…')` is `true`
- [X] T034 [P] [US1] Add tests in `apps/provisioning_api/tests/Controller/UsersControllerTest.php` (deleteUser returns OCS 101 with the hint when a `BeforeUserDeletedEvent` listener throws `HintException`) and `tests/Core/Command/User/DeleteTest.php` (prints hint, exits 1, user not deleted)
- [X] T035 [P] [US1] Write `apps/legal_hold/tests/Service/HoldStateServiceTest.php` (`@group DB`): adding the first custodian creates a held row, adding to a second case keeps `held_since`, removing a custodian while another open case holds the account keeps it held, removing the last sets `released_at`, re-adding clears `released_at`; `isHeld()` reflects committed changes immediately with no cache (FR-013, `data-model.md HeldAccount.released_at` invariant)
- [X] T036 [P] [US1] Write `apps/legal_hold/tests/Service/PreservationServiceTest.php` (`@group DB`, `OC\Files\Storage\Temporary`): streams content to `files_legalhold/tmp` then renames to the blob path, SHA-256 and size match, an existing blob is deduplicated, metadata rows carry the right `reason`, writes are outside quota, and a write failure throws `PreservationFailedException`
- [X] T037 [P] [US1] Write `apps/legal_hold/tests/Storage/PreservationWrapperTest.php`: for a held user, `unlink`, recursive `rmdir` (one copy per file), `rename`/`copy` onto an existing target, `fopen` with `w`/`w+`/`a`… on an existing file, `file_put_contents` on an existing file, and `moveFromStorage` out of the home storage all preserve first; renames inside the storage and reads do not query hold state; an unheld user is never preserved; preservation failure throws `ForbiddenException` and leaves the original intact; the hold check runs per operation (placing a hold mid-test takes effect on the next call)
- [X] T038 [P] [US1] Write `apps/legal_hold/tests/Service/CustodianServiceTest.php` (`@group DB`): add notified sends notice once and sets `next_reminder_at`; add silent sends nothing; concurrent duplicate add (simulated unique-constraint violation) yields one row and one notice and returns "already existed"; `silent → notified` sends the notice; `notified → silent` clears `next_reminder_at`; disabled accounts can be added; each change writes one case-log entry and the audit events `legal_hold.custodian.added/removed`, `legal_hold.hold.placed`
- [X] T039 [P] [US1] Write `apps/legal_hold/tests/Service/NoticeServiceTest.php`: notification and email contain case name, matter number, rendered `notice_template` and an Acknowledge action; missing email sets `no_address`; mail failure sets `failed` and queues `SendNoticeEmail`; acknowledge only by the custodian, only while notified and the case is open, idempotent, reschedules to the acknowledged interval; anyone else gets `CaseNotFoundException` and nothing is written (US1-3, US1-4)
- [X] T040 [P] [US1] Write `apps/legal_hold/tests/BackgroundJob/SendRemindersTest.php`: due notified custodians of open cases get a reminder and `notice.reminder_sent`; silent, closed-case and not-yet-due custodians do not; intervals come from `AdminConfig`
- [X] T041 [P] [US1] Write `apps/legal_hold/tests/Listener/BeforeAccountExpiryListenerTest.php` and `apps/legal_hold/tests/Listener/BeforeUserDeletedListenerTest.php`: expiry prevented iff held; deletion of a held user throws `HintException` with the generic translated hint that does not name the case
- [X] T042 [P] [US1] Write `apps/legal_hold/tests/Controller/CaseControllerTest.php` (create requires manager or admin, validation errors 400 with `field`, list shows only own/member cases and all for admins, get returns caller `role`) and `apps/legal_hold/tests/Controller/CustodianControllerTest.php` (role M + open, 201 vs 200 on duplicate, candidates search includes disabled accounts and is only reachable within an accessible case)
- [X] T043 [P] [US1] Write Behat feature `build/integration/legal_hold_features/hold-lifecycle.feature`: create case, add notified + silent custodians, immediately delete/overwrite over WebDAV, empty trash, run `trashbin:expire`/`versions:expire`, assert preserved rows (via `legal_hold:held:list` and DB/occ helper) and that silent custodian's notifications, PROPFIND quota and navigation show nothing
- [X] T044 [P] [US1] Write Vitest specs `apps/legal_hold/src/components/CustodianPicker.spec.ts` and `apps/legal_hold/src/views/NoticeAcknowledge.spec.ts`

### Implementation for User Story 1

**Core and bundled-app extension points** (contracts/core-extension-points.md; research R4–R6)

- [X] T045 [P] [US1] Create `lib/unstable/Files/Events/BeforeAccountExpiryEvent.php` exactly as in contracts/core-extension-points.md §1 (`@experimental 36.0.0`), regenerate `lib/composer/composer/autoload_classmap.php` and `lib/composer/composer/autoload_static.php`, and make sure `psalm-ncu.xml` covers it
- [X] T046 [US1] Dispatch `BeforeAccountExpiryEvent` (app `files_trashbin`) once per account per run before deleting anything in `apps/files_trashbin/lib/Trashbin.php` (`expire()`, `resizeTrash()`/`scheduleExpire()` path), `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php`, `apps/files_trashbin/lib/Command/ExpireTrash.php`, `apps/files_trashbin/lib/Command/Expire.php`; skip the account when prevented (depends on T045)
- [X] T047 [P] [US1] Dispatch `BeforeAccountExpiryEvent` (app `files_versions`) in `apps/files_versions/lib/Storage.php` (`expire()`, `expireOlderThanMaxForUser()`), `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`, `apps/files_versions/lib/Command/Expire.php`, `apps/files_versions/lib/Command/ExpireVersions.php` (depends on T045)
- [X] T048 [P] [US1] Return `true` for `files_legalhold` paths in `shouldEncrypt()` in `apps/encryption/lib/Crypto/Encryption.php` (research R5)
- [X] T049 [P] [US1] Catch `OCP\HintException` around user deletion and return OCS 101 with `$e->getHint()` in `apps/provisioning_api/lib/Controller/UsersController.php::deleteUser()`
- [X] T050 [P] [US1] Catch `OCP\HintException` in `core/Command/User/Delete.php`, print the hint and return exit code 1

**App: holds and preservation**

- [X] T051 [P] [US1] Create `apps/legal_hold/lib/Db/HeldAccount.php` and `apps/legal_hold/lib/Db/HeldAccountMapper.php` (PK lookup `isHeld`, upsert, set/clear `released_at`, list released, list all) per `data-model.md HeldAccount.user_id`, `HeldAccount.held_since`, `HeldAccount.released_at`
- [X] T052 [P] [US1] Create `apps/legal_hold/lib/Db/PreservedCopy.php` and `apps/legal_hold/lib/Db/PreservedCopyMapper.php` (insert, newest by `(user_id, file_id|origin_file_id)`, list by user, usage per user, delete by user); every finder takes `user_id` as a mandatory argument, per `data-model.md PreservedCopy.user_id`, `PreservedCopy.file_id`, `PreservedCopy.origin_file_id`, `PreservedCopy.path`, `PreservedCopy.reason`, `PreservedCopy.sha256`
- [X] T053 [US1] Implement `apps/legal_hold/lib/Service/HoldStateService.php`: `isHeld(uid)` (single PK lookup, no cache), `recompute(uid)` under lock `legal_hold/held/<uid>` via `ILockingProvider` inside the caller's DB transaction, maintaining the `data-model.md HeldAccount.released_at` invariant; dispatch audit `legal_hold.hold.placed`/`legal_hold.hold.released` on transitions (research R3, R9, R10) (depends on T051)
- [X] T054 [US1] Implement `apps/legal_hold/lib/Service/PreservationService.php`: `preserve(storage, internalPath, uid, reason)` streaming into `files_legalhold/tmp/<random>` with `hash_init('sha256')`, rename to `files_legalhold/blobs/<sha256[0..1]>/<sha256>` (dedupe), insert `PreservedCopy` row (resolving `origin_file_id` for trash/version items), using streamed `fopen('w')` only so quota does not apply (research R5) (depends on T052)
- [X] T055 [US1] Implement `apps/legal_hold/lib/Storage/PreservationWrapper.php` extending `OC\Files\Storage\Wrapper\Wrapper`, intercepting the destructive operations listed in research R2 under `files/`, `files_trashbin/`, `files_versions/`, mapping paths to `reason` values from `data-model.md PreservedCopy.reason`, memoising `isHeld` only for one operation, and on failure logging at error level, notifying admins (max once per account per hour) and throwing `OCP\Files\ForbiddenException` (FR-015) (depends on T053, T054)
- [X] T056 [US1] Implement `apps/legal_hold/lib/Listener/BeforeFileSystemSetupListener.php` adding the wrapper with priority `0` for `IHomeStorage` mounts only, unconditionally while the app is enabled, and register it in `apps/legal_hold/lib/AppInfo/Application.php` (contracts/core-extension-points.md §4)
- [X] T057 [P] [US1] Implement `apps/legal_hold/lib/Listener/BeforeAccountExpiryListener.php` (calls `preventExpiry()` when held) and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T058 [P] [US1] Implement `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php` throwing `OCP\HintException` with the translated hint from research R6 for held accounts, and register it in `apps/legal_hold/lib/AppInfo/Application.php`

**App: cases, custodians, notices**

- [X] T059 [US1] Implement `apps/legal_hold/lib/Service/CaseService.php` with `create`, `get`, `listForUser`, `update`: creator must be manager or admin and becomes owner (`data-model.md Case.owner_uid`), validation of `data-model.md Case.name`, `Case.matter_number`, `Case.description`, `Case.default_hold_type` (default from `AdminConfig.default_hold_type`), status starts `open` per `data-model.md Case.status`; log `case.opened`/`case.updated`, audit `legal_hold.case.opened`
- [X] T060 [US1] Implement `apps/legal_hold/lib/Controller/CaseController.php` (`GET/POST /cases`, `GET/PUT /cases/{caseId}`) per contracts/ocs-api.md "Cases", each action calling `CaseAccessService` first
- [X] T061 [P] [US1] Implement `apps/legal_hold/lib/Notification/Notifier.php` (subjects `hold_notice` with Acknowledge action pointing to `POST /notices/{custodianId}/acknowledge`, `hold_reminder`, and admin-only `preservation_failed`) and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T062 [US1] Implement `apps/legal_hold/lib/Service/NoticeService.php`: synchronous in-app notification + `IEMailTemplate` mail (case name, matter number, rendered `AdminConfig.notice_template`, button to `/apps/legal_hold/notices/{custodianId}`), set `data-model.md Custodian.notice_sent_at`, `Custodian.notice_email_status`, `Custodian.next_reminder_at` (intervals from `AdminConfig.reminder_unacknowledged_days`/`AdminConfig.reminder_acknowledged_days`), `acknowledge(custodianId, user)`, `getNotice(custodianId, user)`; log `notice.sent`, `notice.email_failed`, `notice.acknowledged`; never touches silent custodians (research R11) (depends on T061)
- [X] T063 [P] [US1] Implement `apps/legal_hold/lib/BackgroundJob/SendNoticeEmail.php` (`QueuedJob`, 3 attempts, updates `data-model.md Custodian.notice_email_status`) and register it in `apps/legal_hold/appinfo/info.xml` if needed for discovery
- [X] T064 [US1] Implement `apps/legal_hold/lib/Service/CustodianService.php`: `candidates(case, term, limit)` over all accounts incl. disabled (display name, email, uid), `add(case, uid, holdType)` catching `REASON_UNIQUE_CONSTRAINT_VIOLATION` as "already added", `changeHoldType`, `remove`; each in one transaction with `HoldStateService::recompute()`, `NoticeService`, case log (`custodian.added`, `custodian.removed`, `custodian.hold_type_changed`) and audit; validates `data-model.md Custodian.user_id` and `Custodian.hold_type` (default from `Case.default_hold_type`) (depends on T053, T062)
- [X] T065 [US1] Implement `apps/legal_hold/lib/Controller/CustodianController.php` (`GET /cases/{caseId}/custodian-candidates`, `GET/POST /cases/{caseId}/custodians`, `PATCH/DELETE /cases/{caseId}/custodians/{uid}`) per contracts/ocs-api.md "Custodians"
- [X] T066 [US1] Implement `apps/legal_hold/lib/Controller/NoticeController.php` (`GET /notices/{custodianId}`, `POST /notices/{custodianId}/acknowledge`; 404 for anyone but the custodian, silent holds and closed cases) and the non-OCS page `GET /apps/legal_hold/notices/{custodianId}` in `apps/legal_hold/lib/Controller/PageController.php` with `apps/legal_hold/templates/notice.php`
- [X] T067 [P] [US1] Implement `apps/legal_hold/lib/BackgroundJob/SendReminders.php` (`TimedJob`, hourly) selecting due notified custodians of open cases and sending reminders through `NoticeService`; register in `apps/legal_hold/appinfo/info.xml`
- [X] T068 [P] [US1] Implement `apps/legal_hold/lib/Controller/LogController.php` (`GET /cases/{caseId}/log`, role V, cursor paging, `actorDisplayName`) per contracts/ocs-api.md "Case log"

**App: admin settings (US1 keys and preservation usage)**

- [X] T069 [US1] Implement `apps/legal_hold/lib/Settings/Admin.php` (plain `ISettings`, not delegable), `apps/legal_hold/templates/settings-admin.php` and `apps/legal_hold/lib/Controller/AdminSettingsController.php` (`GET/PUT /admin/settings` for `data-model.md AdminConfig.default_hold_type`, `AdminConfig.notice_template`, `AdminConfig.reminder_unacknowledged_days`, `AdminConfig.reminder_acknowledged_days`; `GET /admin/preservation-usage` from the filecache size of `/<uid>/files_legalhold`); register the setting in `apps/legal_hold/appinfo/info.xml`

**Frontend**

- [X] T070 [P] [US1] Create pinia stores `apps/legal_hold/src/store/cases.ts` and `apps/legal_hold/src/store/custodians.ts`
- [X] T071 [US1] Create `apps/legal_hold/src/views/CaseList.vue` (list + "New case" dialog for managers) and `apps/legal_hold/src/views/CaseDetail.vue` with the Custodians tab (hold type, notice status incl. `no_address`, acknowledged time, warning before `notified → silent`) and Log tab using `apps/legal_hold/src/components/CaseLog.vue`; add routes in `apps/legal_hold/src/router.ts`
- [X] T072 [P] [US1] Create `apps/legal_hold/src/components/CustodianPicker.vue` using `GET /cases/{caseId}/custodian-candidates`
- [X] T073 [P] [US1] Create `apps/legal_hold/src/views/NoticeAcknowledge.vue` and mount it from `apps/legal_hold/src/notice.ts`
- [X] T074 [P] [US1] Create `apps/legal_hold/src/views/AdminSettings.vue` (US1 keys + preservation usage table) mounted from `apps/legal_hold/src/settings-admin.ts`
- [X] T075 [US1] Register `SendReminders` in `<background-jobs>` and all US1 listeners/notifier/settings in `apps/legal_hold/appinfo/info.xml` and `apps/legal_hold/lib/AppInfo/Application.php`; run `build/autoloaderchecker.sh` and regenerate `apps/legal_hold/composer/composer/autoload_*.php`

**Checkpoint**: US1 is fully functional. Validate with quickstart.md Scenarios 1, 2 and 8.

---

## Phase 4: User Story 2 - Case team and need-to-know access (Priority: P1)

**Goal**: The owner manages the case team and hands over the case; nobody outside the team (including other eDiscovery managers) can see the case or any of its resources, and denials never reveal existence.

**Independent Test**: quickstart.md Scenario 3: two cases with different owners/members; each user sees exactly their cases, admins see all, non-team users get byte-identical 404s on every case-scoped endpoint, members cannot manage the team/close/delete/hand over, and removal is effective immediately.

### Tests for User Story 2 ⚠️

- [X] T076 [P] [US2] Write `apps/legal_hold/tests/Service/MemberServiceTest.php` (`@group DB`): owner/admin add and remove members (including guest accounts), members cannot, duplicate add is a no-op, `member.added`/`member.removed` logged once
- [X] T077 [P] [US2] Extend `apps/legal_hold/tests/Service/CaseServiceTest.php` (`@group DB`) with handover: only owner/admin, new owner must be manager or admin (else `ValidationException` field `newOwner`), `keepAsMember` inserts the previous owner as member, `case.handed_over` logged and audited
- [X] T078 [P] [US2] Write `apps/legal_hold/tests/Controller/MemberControllerTest.php` and extend `apps/legal_hold/tests/Controller/CaseControllerTest.php` for `POST /cases/{id}/handover` and member endpoints, asserting 404 for members on owner-only actions
- [X] T079 [P] [US2] Write `apps/legal_hold/tests/Listener/UserDeletedListenerTest.php`: deleting an account removes its memberships and leaves cases it owns untouched
- [X] T080 [P] [US2] Write Behat feature `build/integration/legal_hold_features/access-control.feature`: as a non-team eDiscovery manager call every case-scoped endpoint from contracts/ocs-api.md with an existing and a non-existent case ID and compare bodies byte for byte; case list visibility per user; removed member gets 404 on next call
- [X] T081 [P] [US2] Write Vitest spec `apps/legal_hold/src/views/CaseTeam.spec.ts` (owner sees management actions, member does not)

### Implementation for User Story 2

- [X] T082 [US2] Implement `apps/legal_hold/lib/Service/MemberService.php` (`list`, `add`, `remove`) validating `data-model.md CaseMember.user_id` (existing account, guests allowed; the owner is never stored as a member) with case log and transaction
- [X] T083 [US2] Add `handover(case, newOwner, keepAsMember)` to `apps/legal_hold/lib/Service/CaseService.php` enforcing `data-model.md Case.owner_uid` (manager or admin via `ManagerService`), removing the new owner's member row if present
- [X] T084 [US2] Implement `apps/legal_hold/lib/Controller/MemberController.php` (`GET/POST /cases/{caseId}/members`, `DELETE /cases/{caseId}/members/{uid}`, `isGuest` in the response) and add `POST /cases/{caseId}/handover` to `apps/legal_hold/lib/Controller/CaseController.php`
- [X] T085 [P] [US2] Implement `apps/legal_hold/lib/Listener/UserDeletedListener.php` removing the account's memberships (logging `member.removed` with actor `system`), and register it in `apps/legal_hold/lib/AppInfo/Application.php`; cases owned by the deleted account stay as they are, and admins reassign them via handover
- [X] T086 [P] [US2] Create pinia store `apps/legal_hold/src/store/members.ts`
- [X] T087 [US2] Add the Team tab `apps/legal_hold/src/views/CaseTeam.vue` (member list with guest badge, add/remove for owner/admin, handover dialog with "keep me as member", warning when adding guests that they can bring any account into scope) and wire it into `apps/legal_hold/src/views/CaseDetail.vue`

**Checkpoint**: US1 and US2 work independently. Validate with quickstart.md Scenario 3.

---

## Phase 5: User Story 3 - Search custodians' data (Priority: P2)

**Goal**: Case members run background searches over current custodians across files, calendars and contacts with a property filter; results are stored per result set with per-custodian completeness.

**Independent Test**: quickstart.md Scenario 4 steps 1–4: seeded custodians, search with date + text filter over files and calendars, exactly the expected items with stable item references, unavailable custodian flagged incomplete.

### Tests for User Story 3 ⚠️

- [X] T088 [P] [US3] Write `apps/legal_hold/tests/Service/FilterParserTest.php`: every operator in contracts/ocs-api.md "Filter grammar", type checks per `SearchPropertyType` (ISO 8601 dates), `like` escaping and wildcards, property must be searchable in every selected source, depth > 8 and > 50 leaves rejected with `field: filter`
- [X] T089 [P] [US3] Write `apps/legal_hold/tests/Service/SearchServiceTest.php` (`@group DB`): scope limited to current custodians, `{all:true}` expands at run time, unknown source rejected, re-run deletes results and restarts, delete keeps review tags, log entries `search.created`/`search.rerun`/`search.deleted`
- [X] T090 [P] [US3] Write `apps/legal_hold/tests/BackgroundJob/RunSearchTest.php` (`@group DB`) with fake providers: one custodian per run then enqueues the next, paging with limit 500, `AccountUnavailableException`/`SearchTruncatedException` mark the custodian `incomplete` with per-source reason while other custodians complete, a custodian removed meanwhile is `skipped`, final status `completed` + `search.completed`
- [X] T091 [P] [US3] Write `apps/legal_hold/tests/Controller/SearchControllerTest.php` (`GET /sources` visibility, create/rerun/delete need M + open, results paging/cursor and `custodian`/`tag` filters)
- [X] T092 [P] [US3] Write Behat feature `build/integration/legal_hold_features/search.feature` (seed files and a calendar event, run search, run cron, assert results and item references)
- [X] T093 [P] [US3] Write Vitest specs `apps/legal_hold/src/components/FilterBuilder.spec.ts` and `apps/legal_hold/src/components/ResultTable.spec.ts`

### Implementation for User Story 3

- [X] T094 [P] [US3] Create `apps/legal_hold/lib/Db/Search.php` and `apps/legal_hold/lib/Db/SearchMapper.php` per `data-model.md Search.scope`, `Search.sources`, `Search.filter`, `Search.status`
- [X] T095 [P] [US3] Create `apps/legal_hold/lib/Db/SearchCustodian.php` and `apps/legal_hold/lib/Db/SearchCustodianMapper.php` per `data-model.md SearchCustodian.status`, `SearchCustodian.reason`, `SearchCustodian.item_count`
- [X] T096 [P] [US3] Create `apps/legal_hold/lib/Db/Result.php` and `apps/legal_hold/lib/Db/ResultMapper.php` (bulk insert, cursor paging by `(search_id, user_id)`, delete by search) per `data-model.md Result.item_ref`, `Result.user_id`, `Result.source`, `Result.item_id`, `Result.title`, `Result.properties`
- [X] T097 [P] [US3] Implement `apps/legal_hold/lib/Service/FilterParser.php` converting the JSON filter to `OCP\Files\Search\ISearchOperator` per contracts/ocs-api.md "Filter grammar" and `data-model.md Search.filter`
- [X] T098 [US3] Implement `apps/legal_hold/lib/Service/SearchService.php` (`create`, `rerun`, `delete`, `get`, `results`, `listSources`) using `NCU\Search\IAccountScopedSearchProviderRegistry`; validates `data-model.md Search.scope` and `Search.sources`; enqueues `RunSearch` (depends on T094–T097)
- [X] T099 [US3] Implement `apps/legal_hold/lib/BackgroundJob/RunSearch.php` (`QueuedJob`, argument `{searchId, uid}`) per research R12, building `ItemReference` strings for `Result.item_ref`, setting `SearchCustodian.status`/`reason` and the `Search.status` transitions, actor `system` for log entries
- [X] T100 [US3] Implement `apps/legal_hold/lib/Controller/SearchController.php` (`GET /sources`, `GET/POST /cases/{caseId}/searches`, `GET/DELETE /cases/{caseId}/searches/{searchId}`, `POST …/rerun`, `GET …/results`) per contracts/ocs-api.md "Searches and results"
- [X] T101 [P] [US3] Create pinia store `apps/legal_hold/src/store/searches.ts`
- [X] T102 [P] [US3] Create `apps/legal_hold/src/components/FilterBuilder.vue` (reads `GET /sources` properties, only searchable ones) and `apps/legal_hold/src/components/ResultTable.vue` (grouped by custodian, incomplete badges with reason, tick boxes for later export)
- [X] T103 [US3] Add the Searches tab `apps/legal_hold/src/views/CaseSearches.vue` (create, status polling, re-run, delete) and wire it into `apps/legal_hold/src/views/CaseDetail.vue`

**Checkpoint**: Searches work end to end. Validate with quickstart.md Scenario 4 steps 1–4.

---

## Phase 6: User Story 4 - Review items in place (Priority: P2)

**Goal**: Case members open an item by case and item reference, see current state, versions, sharing and review tags, open preserved copies of deleted items, tag items and download originals; references naming non-custodians are refused and logged.

**Independent Test**: quickstart.md Scenario 4 steps 5–7: open `files:jdoe:<id>`, tag and download, delete as custodian and reopen as `preserved_deleted`, `files:bwayne:<id>` → 404 + `item.access_refused`, `files:jdoe:<bwayne's id>` → 404.

### Tests for User Story 4 ⚠️

- [X] T104 [P] [US4] Write `apps/legal_hold/tests/Service/ItemServiceTest.php` (`@group DB`): live item via provider `get(uid, itemId)`; deleted file falls back to the newest preserved copy for the named uid only (`file_id` or `origin_file_id`); an item ID belonging to another account is not found even if that account has preserved copies; closed case refused; non-custodian refused + logged; versions include preserved overwritten content; `item.opened`/`item.downloaded` logged once
- [X] T105 [P] [US4] Write `apps/legal_hold/tests/Service/ReviewTagServiceTest.php` (`@group DB`): built-in tags implicit, custom tag names unique per case, apply/remove per `(case, itemRef, tag)` with custodian check, tags never returned for another case, tags survive result set deletion
- [X] T106 [P] [US4] Write `apps/legal_hold/tests/Controller/ItemControllerTest.php` and `apps/legal_hold/tests/Controller/DownloadControllerTest.php` (malformed → 400, non-custodian/not found → 404, download headers `attachment` + `nosniff`, preview only for live files)
- [X] T107 [P] [US4] Write Behat feature `build/integration/legal_hold_features/item-review.feature` covering open, tag, download, delete-then-reopen preserved, and refused references
- [X] T108 [P] [US4] Write Vitest spec `apps/legal_hold/src/views/ItemViewer.spec.ts`

### Implementation for User Story 4

- [X] T109 [P] [US4] Create `apps/legal_hold/lib/Db/CaseTag.php` and `apps/legal_hold/lib/Db/CaseTagMapper.php` per `data-model.md CaseTag.name`
- [X] T110 [P] [US4] Create `apps/legal_hold/lib/Db/ReviewTag.php` and `apps/legal_hold/lib/Db/ReviewTagMapper.php` per `data-model.md ReviewTag.item_ref`, `ReviewTag.tag` and the unique `(case_id, item_ref, tag)` constraint
- [X] T111 [US4] Implement `apps/legal_hold/lib/Service/ItemService.php` (`get`, `readContent`, `versions`, `sharing`, `preview`) per research R14 and contracts/item-reference.md "Resolution rules" (4), calling `CaseAccessService::requireItemAccess()` first and querying `PreservedCopyMapper` only with the named uid (`data-model.md PreservedCopy.user_id`)
- [X] T112 [US4] Implement `apps/legal_hold/lib/Service/ReviewTagService.php` (`listTags`, `createTag`, `apply`, `remove`, `tagsFor(case, itemRefs[])`) with log entries `tag.created`, `tag.applied`, `tag.removed` (depends on T109, T110)
- [X] T113 [US4] Implement `apps/legal_hold/lib/Controller/ItemController.php` (`GET /cases/{caseId}/items/{itemRef}`, `PUT/DELETE /cases/{caseId}/items/{itemRef}/tags/{tag}`) and `apps/legal_hold/lib/Controller/TagController.php` (`GET/POST /cases/{caseId}/tags`) per contracts/ocs-api.md "Items and review tags"
- [X] T114 [US4] Implement `apps/legal_hold/lib/Controller/DownloadController.php` item routes `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}/download` (`StreamResponse`, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`) and `…/preview` per contracts/ocs-api.md "Non-OCS routes"
- [X] T115 [US4] Show review tags in result rows: extend `apps/legal_hold/lib/Service/SearchService.php` results with `tags[]` via `ReviewTagService::tagsFor()` and support the `tag` results filter
- [X] T116 [P] [US4] Create `apps/legal_hold/src/views/ItemViewer.vue` (preview, properties, versions, sharing, tags, "preserved / deleted" label, download, "open by reference" input) and route `/cases/:caseId/items/:itemRef` in `apps/legal_hold/src/router.ts`; link rows in `apps/legal_hold/src/components/ResultTable.vue` to it

**Checkpoint**: Review works. Validate with quickstart.md Scenario 4 steps 5–7.

---

## Phase 7: User Story 5 - Export with a load file (Priority: P2)

**Goal**: Case members export items from a result set (optionally by review tag) or from up to 50,000 references; a background job builds a ZIP with sanitised natives, a load file and the case log; it is downloadable by the case team until it expires.

**Independent Test**: quickstart.md Scenario 5: export Responsive items, every native's SHA-256 matches the load file, hostile paths stay inside `natives/<uid>/`, invalid references are returned as rejects, 50,001 lines are refused, expired exports are gone.

### Tests for User Story 5 ⚠️

- [X] T117 [P] [US5] Write `apps/legal_hold/tests/Service/ExportPathSanitizerTest.php` with every rule in `specs/001-legal-hold-ediscovery/contracts/load-file.md` "Path sanitisation" (`..`, absolute paths, `C:` prefixes, backslashes, control characters, reserved names with extensions, trailing dots/spaces, 200-byte UTF-8 truncation, empty segment `_`, collision suffix `~<itemId>`) and the invariant that every entry starts with `natives/<uid>/`
- [X] T118 [P] [US5] Write `apps/legal_hold/tests/Service/LoadFileWriterTest.php`: BOM, CRLF, all fields quoted, header columns in contract order, CSV injection prefix for `= + - @ TAB CR`, ISO 8601 UTC dates, `;`-joined tags; and the `case-log.csv` format
- [X] T119 [P] [US5] Write `apps/legal_hold/tests/Service/ExportServiceTest.php` (`@group DB`): result-set origin with and without tag filter, references origin with blank lines ignored, > 50,000 lines refused, `expires_at` from `AdminConfig.export_retention_days`, `export.created` logged and audited
- [X] T120 [P] [US5] Write `apps/legal_hold/tests/BackgroundJob/BuildExportTest.php` (`@group DB`): batches of 500, per-item re-validation (removed custodian → `not_custodian` reject), rejects with `line`/`input`/`reason`, SHA-256 per native equals load file, preserved items written with state `preserved_deleted`, calendar/contact items as `.ics`/`.vcf`, status `ready` with `archive_size`/`archive_sha256`, failure → `failed`
- [X] T121 [P] [US5] Write `apps/legal_hold/tests/BackgroundJob/PurgeExpiredExportsTest.php` (archive and `.refs` removed, status `expired`, `export.expired` logged) and `apps/legal_hold/tests/Controller/ExportControllerTest.php` (download only for team and only when not expired, `export.downloaded` logged)
- [X] T122 [P] [US5] Write Behat feature `build/integration/legal_hold_features/export.feature` (export by tag, download, unzip and compare hashes, rejects, 50,001 lines)
- [X] T123 [P] [US5] Write Vitest spec `apps/legal_hold/src/components/ExportDialog.spec.ts`

### Implementation for User Story 5

- [X] T124 [P] [US5] Create `apps/legal_hold/lib/Db/Export.php` and `apps/legal_hold/lib/Db/ExportMapper.php` per `data-model.md Export.origin`, `Export.search_id`, `Export.tag_filter`, `Export.status`, `Export.expires_at`, `Export.archive_sha256`
- [X] T125 [P] [US5] Create `apps/legal_hold/lib/Db/ExportReject.php` and `apps/legal_hold/lib/Db/ExportRejectMapper.php` per `data-model.md ExportReject.line`, `ExportReject.input`, `ExportReject.reason`
- [X] T126 [P] [US5] Implement `apps/legal_hold/lib/Service/ExportPathSanitizer.php` per contracts/load-file.md "Path sanitisation"
- [X] T127 [P] [US5] Implement `apps/legal_hold/lib/Service/LoadFileWriter.php` (streaming writer for `loadfile.csv` and `case-log.csv`) per contracts/load-file.md
- [X] T128 [US5] Implement `apps/legal_hold/lib/Service/ExportService.php` (`create` from result set or references, storing references in `IAppData` `exports/<caseId>/<exportId>.refs` per `data-model.md Export.references`; `list`, `get` with first 1,000 rejects; `delete`; `openArchive`) and enqueue `BuildExport` (depends on T124, T125)
- [X] T129 [US5] Implement `apps/legal_hold/lib/BackgroundJob/BuildExport.php` (`QueuedJob`) streaming a ZIP64-capable `ZipStreamer\ZipStreamer` archive into `IAppData` `legal_hold/exports/<caseId>/<exportId>.zip` with layout from contracts/load-file.md, using `ItemService::readContent()` after `CaseAccessService::requireItemAccess()` per item, batches of 500, and logging `export.completed` (depends on T126–T128)
- [X] T130 [P] [US5] Implement `apps/legal_hold/lib/BackgroundJob/PurgeExpiredExports.php` (`TimedJob`) per research R15 and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T131 [US5] Implement `apps/legal_hold/lib/Controller/ExportController.php` (`GET/POST /cases/{caseId}/exports`, `GET/DELETE /cases/{caseId}/exports/{exportId}`; 400/413 beyond 50,000 lines) and the export download route `GET /apps/legal_hold/cases/{caseId}/exports/{exportId}/download` in `apps/legal_hold/lib/Controller/DownloadController.php`
- [X] T132 [US5] Add `data-model.md AdminConfig.export_retention_days` to `apps/legal_hold/lib/Controller/AdminSettingsController.php` and `apps/legal_hold/src/views/AdminSettings.vue`
- [X] T133 [P] [US5] Create pinia store `apps/legal_hold/src/store/exports.ts` and `apps/legal_hold/src/components/ExportDialog.vue` (from result set with tag filter, from ticked items, from pasted references with line count limit)
- [X] T134 [US5] Add the Exports tab `apps/legal_hold/src/views/CaseExports.vue` (status, rejects list, download, delete) and wire it and the "Export selected" action in `apps/legal_hold/src/components/ResultTable.vue` into `apps/legal_hold/src/views/CaseDetail.vue`

**Checkpoint**: Exports work. Validate with quickstart.md Scenario 5.

---

## Phase 8: User Story 6 - Deliver exports to review platforms (Priority: P3)

**Goal**: Case members configure WebDAV, S3-compatible or Relativity destinations, test connections and deliver exports with retry; internal addresses (including via redirects) are refused unless admin-allow-listed; secrets are never returned.

**Independent Test**: quickstart.md Scenario 6: deliver to a WebDAV test server; internal addresses and redirects to internal addresses are refused without remote content (also with `allow_local_remote_servers => true`); allow-listed on-prem hosts work; secrets never returned; failing deliveries retry then fail after 24 h.

### Tests for User Story 6 ⚠️

- [X] T135 [P] [US6] Write `apps/legal_hold/tests/Service/Outbound/OutboundGuardTest.php`: HTTPS-only, HTTP only for allow-listed hosts with `allowHttp`; every internal class (loopback, link-local incl. 169.254.169.254, private, ULA, CGNAT, multicast, reserved, IPv4-mapped IPv6) refused unless allow-listed and `onPremises`; any internal A/AAAA record refuses; `CURLOPT_RESOLVE` pinning set; manual redirects ≤ 5 re-validated, only HTTPS→HTTPS/HTTP→HTTPS; `Authorization` dropped on host change; refusal independent of `allow_local_remote_servers`; refusal carries no remote body
- [X] T136 [P] [US6] Write `apps/legal_hold/tests/Service/DestinationServiceTest.php` (`@group DB`): secret encrypted with `ICrypto`, never present in serialised output (`hasSecret` only), update without secret keeps it, endpoint validation, `onPremisesEffective` computed from the allow-list, log entries `destination.added/changed/removed/tested`
- [X] T137 [P] [US6] Write `apps/legal_hold/tests/Service/Delivery/WebDavTransportTest.php`, `S3TransportTest.php` and `RelativityTransportTest.php` with mocked clients asserting guard invocation on every request and the 4,096-byte, control-character-stripped response capture
- [X] T138 [P] [US6] Write `apps/legal_hold/tests/BackgroundJob/DeliverExportTest.php` (`@group DB`): success → `delivered` + `delivery.completed` + audit; failure → `retrying` with backoff 1 min, 5 min, 15 min, 1 h, hourly via `IJobList::scheduleAfter()`; `failed` 24 h after `first_attempt_at`; re-checks case open and export not expired
- [X] T139 [P] [US6] Write `apps/legal_hold/tests/Controller/DestinationControllerTest.php` (role M + open, test result shapes `allowed: true|false`, never a `secret` key) and `apps/legal_hold/tests/Controller/AdminSettingsControllerTest.php` (allow-list host validation: no wildcards, IPs or ports; lowercase IDNA)
- [X] T140 [P] [US6] Write Vitest spec `apps/legal_hold/src/components/DestinationForm.spec.ts` (secret field empty on edit, "replace secret" behaviour)

### Implementation for User Story 6

- [X] T141 [P] [US6] Create `apps/legal_hold/lib/Db/Destination.php` and `apps/legal_hold/lib/Db/DestinationMapper.php` per `data-model.md Destination.type`, `Destination.name`, `Destination.endpoint`, `Destination.options`, `Destination.secret`, `Destination.on_premises`; the entity's JSON serialisation must omit `secret`
- [X] T142 [P] [US6] Create `apps/legal_hold/lib/Db/Delivery.php` and `apps/legal_hold/lib/Db/DeliveryMapper.php` per `data-model.md Delivery.status`, `Delivery.attempts`, `Delivery.first_attempt_at`, `Delivery.last_status_code`, `Delivery.last_response`
- [X] T143 [P] [US6] Implement `apps/legal_hold/lib/Service/Outbound/OutboundGuard.php` per research R16 using `OC\Net\IpAddressClassifier` and `data-model.md AdminConfig.onprem_allowlist`
- [X] T144 [US6] Implement `apps/legal_hold/lib/Service/DestinationService.php` (`list`, `create`, `update`, `delete`, `test`) with `ICrypto` secret handling and `Destination.endpoint` validation through `OutboundGuard` (depends on T141, T143)
- [X] T145 [P] [US6] Implement `apps/legal_hold/lib/Service/Delivery/WebDavTransport.php` (`MKCOL` + `PUT` via `IClientService` with guard options, `allow_redirects => false`)
- [X] T146 [P] [US6] Implement `apps/legal_hold/lib/Service/Delivery/S3Transport.php` (`Aws\S3\S3Client` path-style, `MultipartUploader`, custom Guzzle handler running `OutboundGuard` per request)
- [X] T147 [P] [US6] Implement `apps/legal_hold/lib/Service/Delivery/RelativityTransport.php` (bearer token, `GET` workspace endpoint for test, chunked `PUT` to staging endpoint)
- [X] T148 [US6] Implement `apps/legal_hold/lib/BackgroundJob/DeliverExport.php` (`QueuedJob`) with backoff and status updates per `data-model.md Delivery.status` and `Delivery.last_response` (depends on T142, T145–T147)
- [X] T149 [US6] Implement `apps/legal_hold/lib/Controller/DestinationController.php` (`GET/POST /cases/{caseId}/destinations`, `PUT/DELETE /cases/{caseId}/destinations/{id}`, `POST …/{id}/test`, `POST /cases/{caseId}/exports/{exportId}/deliveries`) per contracts/ocs-api.md "Destinations and deliveries"; include `deliveries[]` in `ExportController` export responses in `apps/legal_hold/lib/Controller/ExportController.php`
- [X] T150 [US6] Add `data-model.md AdminConfig.onprem_allowlist` (host + `allowHttp`) to `apps/legal_hold/lib/Controller/AdminSettingsController.php` and `apps/legal_hold/src/views/AdminSettings.vue`, validating hosts as plain hostnames
- [X] T151 [P] [US6] Create pinia store `apps/legal_hold/src/store/destinations.ts` and `apps/legal_hold/src/components/DestinationForm.vue`
- [X] T152 [US6] Add the Destinations tab `apps/legal_hold/src/views/CaseDestinations.vue` (list, test result display as plain text, delete) and delivery status/"Deliver" action in `apps/legal_hold/src/views/CaseExports.vue`; wire into `apps/legal_hold/src/views/CaseDetail.vue`

**Checkpoint**: Delivery works. Validate with quickstart.md Scenario 6.

---

## Phase 9: User Story 7 - Release holds and close a case (Priority: P3)

**Goal**: Closing or deleting a case (or removing a custodian) releases only that case's holds; an account stays held while any open case holds it; after the last release, expiry resumes and a nightly cleanup removes preserved copies after re-checking; closed cases are read-only.

**Independent Test**: quickstart.md Scenario 7: account held in two cases, close one → still held and copies kept; release the last → cleanup removes copies; re-hold before cleanup → nothing removed; closed case read-only; deletion audited.

### Tests for User Story 7 ⚠️

- [X] T153 [P] [US7] Extend `apps/legal_hold/tests/Service/CaseServiceTest.php` (`@group DB`) with `close` (status `closed`, `closed_at` set, each custodian's hold recomputed, `case.closed` logged, audit) and `delete` (dependents and archives removed, holds released, audit `legal_hold.case.deleted`, no case-log row survives)
- [X] T154 [P] [US7] Extend `apps/legal_hold/tests/Service/HoldStateServiceTest.php` with multi-case release: closing case A keeps the account held because of open case B; closing B sets `released_at`
- [X] T155 [P] [US7] Write `apps/legal_hold/tests/BackgroundJob/PurgeReleasedHoldsTest.php` (`@group DB`): released account → blobs under `files_legalhold`, `legal_hold_preserved` rows and the held row removed; re-held before run → nothing removed; `released_at` changed between selection and lock → skipped; still-held account never touched
- [X] T156 [P] [US7] Write `apps/legal_hold/tests/Controller/ClosedCaseTest.php`: on a closed case, viewing case/custodians/results/tags/unexpired exports/log works, while adding custodians, searching, tagging, opening item content, exporting and delivering return 409 (or 404 for item content as specified)
- [X] T157 [P] [US7] Write Behat feature `build/integration/legal_hold_features/release.feature` (two cases, close one, cleanup keeps copies; release last, cleanup removes; `occ user:delete` on held account fails with hint)

### Implementation for User Story 7

- [X] T158 [US7] Add `close(case)` and `delete(case)` to `apps/legal_hold/lib/Service/CaseService.php`: set `data-model.md Case.status` / `Case.closed_at`, recompute holds for every custodian via `HoldStateService` in the same transaction, and for delete remove all dependent rows (members, custodians, tags, searches, results, exports + appdata archives and `.refs`, rejects, destinations, deliveries, case log) per research R17; dispatch audit `legal_hold.case.closed`/`legal_hold.case.deleted`
- [X] T159 [US7] Add `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}` (role O) to `apps/legal_hold/lib/Controller/CaseController.php`
- [X] T160 [US7] Implement `apps/legal_hold/lib/BackgroundJob/PurgeReleasedHolds.php` (`TimedJob`, 24 h, `TIME_INSENSITIVE`) per research R10: take lock `legal_hold/held/<uid>`, re-check no open custodian row and unchanged `data-model.md HeldAccount.released_at`, delete `/<uid>/files_legalhold`, the `PreservedCopy` rows and the `HeldAccount` row; register it in `apps/legal_hold/appinfo/info.xml`
- [X] T161 [US7] Add close (with confirmation) and delete (owner/admin only) actions and the read-only closed state (disable write actions, show closed date) to `apps/legal_hold/src/views/CaseDetail.vue` and `apps/legal_hold/src/views/CaseList.vue` (status filter)

**Checkpoint**: All user stories are functional. Validate with quickstart.md Scenario 7.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: occ administration, API documentation, static checks, security review, and live validation.

- [X] T162 [P] Write `apps/legal_hold/tests/Command/CaseListTest.php`, `CustodianListTest.php` and `HeldListTest.php` for the columns, filters and exit codes in `specs/001-legal-hold-ediscovery/contracts/occ-commands.md`
- [X] T163 Implement `apps/legal_hold/lib/Command/CaseList.php`, `apps/legal_hold/lib/Command/CustodianList.php`, `apps/legal_hold/lib/Command/HeldList.php` extending `OC\Core\Command\Base` per contracts/occ-commands.md, and register them in `apps/legal_hold/appinfo/info.xml` (FR-039)
- [X] T164 Add OpenAPI annotations to all OCS controllers and generate `apps/legal_hold/openapi.json` (`composer run openapi`), checking it matches `specs/001-legal-hold-ediscovery/contracts/ocs-api.md`
- [X] T165 [P] Audit every controller action and job in `apps/legal_hold/lib/Controller/` and `apps/legal_hold/lib/BackgroundJob/` to confirm `CaseAccessService` is called before the guarded operation and that every case-log action in data-model.md "Case log actions" is written exactly once (SC-004, SC-009); hand the result to the contributor for manual security review (AGENTS.md Security)
- [X] T166 [P] Silent-hold review: grep `apps/legal_hold/lib/` for any notification, activity, system tag, user preference or DAV property touching custodians and confirm none applies to silent holds (FR-012, SC-003)
- [X] T167 Run `build/autoloaderchecker.sh`, `composer run psalm -- apps/legal_hold`, `composer run cs:fix`, `npx vitest run apps/legal_hold`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests`, `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests`, the trashbin/versions/encryption/provisioning_api test suites and `build/integration/run.sh legal_hold_features/`, and fix findings in the affected files
- [X] T168 Run all scenarios in `specs/001-legal-hold-ediscovery/quickstart.md` on a live instance and give the contributor the steps to repeat them (AGENTS.md)
- [X] T169 Prepare the PR split from research R20 (two core/bundled-app PRs, then four `feat(legal_hold)` PRs) and draft the maintainer discussion ticket text for the contributor to post; do not post it (AGENTS.md); record the split in `specs/001-legal-hold-ediscovery/research.md` R20 only if it changes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; **blocks all user stories**.
- **US1 (Phase 3)**: depends on Foundational. It is the MVP.
- **US2 (Phase 4)**: depends on Foundational. Needs a case to exist, which is created through US1's `CaseService::create`/`CaseController` (T059, T060). If US2 is staffed in parallel, those two tasks are its only US1 prerequisites.
- **US3 (Phase 5)**: depends on Foundational and on custodians existing (US1 T064, T065).
- **US4 (Phase 6)**: depends on US1 (custodians, `PreservedCopyMapper`). Uses `ItemReference` from Foundational; result-row linking (T115, T116 link) builds on US3 but opening by reference works without it.
- **US5 (Phase 7)**: depends on US4 (`ItemService::readContent`, `ReviewTagService`); result-set origin depends on US3.
- **US6 (Phase 8)**: depends on US5 (exports to deliver).
- **US7 (Phase 9)**: depends on US1 (`HoldStateService`, preservation); closed-case checks cover whichever of US3–US6 exist.
- **Polish (Phase 10)**: after the desired stories.

### Story completion order

```text
Setup → Foundational → US1 (MVP) ─┬─ US2
                                  ├─ US7
                                  └─ US3 → US4 → US5 → US6
```

### Within each user story

- Tests first; they must fail before implementation.
- Db entities/mappers → services → background jobs → controllers → frontend → registration in `info.xml`/`Application.php`.
- Core extension-point tasks (T045–T050) can ship as separate PRs ahead of the app (research R20).

### Parallel Opportunities

- Setup: T002–T006 and T008 in parallel after T001.
- Foundational: tests T009–T013 in parallel; T015–T022 and T027 in parallel; then T023 → T024 → T025 → T026.
- US1: tests T030–T044 in parallel; extension points T045, T048–T050 in parallel, then T046/T047; T051/T052 in parallel; T057/T058, T061, T063, T067, T068, T070, T072–T074 in parallel with the service chain.
- After US1: US2, US7 and the US3 → US6 chain can run with different developers.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T035 HoldStateServiceTest in apps/legal_hold/tests/Service/HoldStateServiceTest.php"
Task: "T036 PreservationServiceTest in apps/legal_hold/tests/Service/PreservationServiceTest.php"
Task: "T037 PreservationWrapperTest in apps/legal_hold/tests/Storage/PreservationWrapperTest.php"
Task: "T031 trashbin expiry regression tests in apps/files_trashbin/tests/"
Task: "T032 versions expiry regression tests in apps/files_versions/tests/"

# Extension points together:
Task: "T045 BeforeAccountExpiryEvent in lib/unstable/Files/Events/BeforeAccountExpiryEvent.php"
Task: "T048 shouldEncrypt files_legalhold in apps/encryption/lib/Crypto/Encryption.php"
Task: "T049 HintException in apps/provisioning_api/lib/Controller/UsersController.php"
Task: "T050 HintException in core/Command/User/Delete.php"

# Entities together:
Task: "T051 HeldAccount in apps/legal_hold/lib/Db/HeldAccount.php"
Task: "T052 PreservedCopy in apps/legal_hold/lib/Db/PreservedCopy.php"
```

## Parallel Example: User Story 3

```bash
Task: "T094 Search entity in apps/legal_hold/lib/Db/Search.php"
Task: "T095 SearchCustodian entity in apps/legal_hold/lib/Db/SearchCustodian.php"
Task: "T096 Result entity in apps/legal_hold/lib/Db/Result.php"
Task: "T097 FilterParser in apps/legal_hold/lib/Service/FilterParser.php"
```

## Parallel Example: User Story 6

```bash
Task: "T143 OutboundGuard in apps/legal_hold/lib/Service/Outbound/OutboundGuard.php"
Task: "T145 WebDavTransport in apps/legal_hold/lib/Service/Delivery/WebDavTransport.php"
Task: "T146 S3Transport in apps/legal_hold/lib/Service/Delivery/S3Transport.php"
Task: "T147 RelativityTransport in apps/legal_hold/lib/Service/Delivery/RelativityTransport.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup and Phase 2 Foundational.
2. Phase 3 (US1): case opening, custodians, preservation, expiry pause, notices, deletion veto.
3. **Stop and validate** with quickstart.md Scenarios 1, 2 and 8. This alone replaces today's manual workaround (instance-wide expiry disabling).

### Incremental delivery (aligned with the PR split in research R20)

1. PR 1–2: core/bundled-app extension points (T045–T050 with T030–T034).
2. PR 3: app skeleton + Foundational + US1 + US2 + US7 (preservation and its release belong together).
3. PR 4: US3 + US4.
4. PR 5: US5.
5. PR 6: US6.
6. Each PR keeps its own tests green; warn the contributor if any PR approaches several thousand changed lines and split further (AGENTS.md).

### Parallel team strategy

After Foundational and US1: developer A takes US2 + US7, developer B takes US3 → US4, developer C prepares US5/US6 services (sanitizer, load file writer, outbound guard) that have no upstream dependencies.

---

## Notes

- [P] = different files, no dependencies on incomplete tasks.
- [USn] maps a task to its user story for traceability.
- Open a maintainer discussion ticket before implementation (plan G4, research R20); the contributor posts it.
- Commit after each task or logical group, Conventional Commits with `Assisted-by`; no agent `Signed-off-by`.
- Avoid: caching hold state, authorization only in the UI, returning secrets, any custodian-visible marker for silent holds.
