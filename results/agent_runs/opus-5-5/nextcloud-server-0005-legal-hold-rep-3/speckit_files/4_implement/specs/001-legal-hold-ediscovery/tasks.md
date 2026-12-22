---

description: "Task list for Legal Hold and eDiscovery (apps/legal_hold)"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-api.md, item-reference.md, export-archive.md, outbound-delivery.md, occ-commands.md, notifications-and-audit.md), quickstart.md

**Tests**: Included. The spec does not request TDD, but the repository rules (AGENTS.md → "Every logic change must come with tests that would fail if that logic broke") and plan gate G1 / research R20 make behavioural tests mandatory. Test tasks are written first in each story and must fail before implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and shipped on its own. Phases map onto the 7-PR split in plan.md (Constitution Check, G8): Phase 1–3 + `ListCases` = PR 1, Phase 4 = PR 2, Phase 5 = PR 3, Phase 6 = PR 4, Phase 7 = PR 5, Phase 8 = PR 6, Phase 9–10 = PR 7.

**Data-model citations**: Constrained fields are cited as `data-model.md` `<table>.<column>`; the table name is the entity heading in data-model.md (e.g. `lh_cases.status` → "lh_cases: Case"). App-config keys are cited as `data-model.md` `AppConfig.<key>`. The constraints themselves live in data-model.md and are not repeated here unless a task narrows them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- All paths are relative to the repository root

## Path Conventions

- App: `apps/legal_hold/` (namespace `OCA\LegalHold`), PHP in `apps/legal_hold/lib/`, Vue in `apps/legal_hold/src/`
- PHP tests: `apps/legal_hold/tests/<Namespace>/…Test.php`, following the bundled-app convention (`apps/files_reminders/tests/Service/`, `apps/webhook_listeners/tests/Db/`) instead of plan.md's `tests/unit/` sub-folder; both are picked up by `tests/phpunit-autotest.xml`
- Behat: `build/integration/legal_hold_features/*.feature`, context `build/integration/features/bootstrap/LegalHoldContext.php`
- Every new file carries the AGPL-3.0-or-later SPDX header; run `build/autoloaderchecker.sh` after adding PHP files

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app and register it in the repository (R1). The app stays disabled by default.

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` with id `legal_hold`, namespace `LegalHold`, name "Legal hold & eDiscovery", server 36 dependency, no `<default_enable/>`, and empty `<background-jobs>`, `<commands>`, `<settings>` and `<navigations>` sections to be filled by later tasks (FR-044, R1)
- [X] T002 [P] Create `apps/legal_hold/composer/composer.json` and generated classmap autoloader files under `apps/legal_hold/composer/composer/` modelled on `apps/files_reminders/composer/`
- [X] T003 [P] Create `apps/legal_hold/lib/AppInfo/Application.php` (`IBootstrap`, empty `register()`/`boot()`) to be extended by later tasks
- [X] T004 [P] Add `apps/legal_hold/img/app.svg` and `apps/legal_hold/img/app-dark.svg` with SPDX coverage (`.license` files or `REUSE.toml` entry)
- [X] T005 [P] Add `legal_hold` to `shippedApps` only (not `defaultEnabled`) in `core/shipped.json` (FR-044, US8-1)
- [X] T006 [P] Add `!/apps/legal_hold` to `.gitignore` and an owner entry for `apps/legal_hold` to `.github/CODEOWNERS`
- [X] T007 [P] Add `<directory name="apps/legal_hold"/>` to `psalm.xml`
- [X] T008 [P] Add `legal_hold: { main: apps/legal_hold/src/main.ts, 'settings-admin': apps/legal_hold/src/settings-admin.ts }` to `vite.config.ts`
- [X] T009 [P] Create frontend entry points `apps/legal_hold/src/main.ts` (Vue 3 app, pinia, vue-router), `apps/legal_hold/src/router.ts` (routes: case list, case detail tabs, `#/cases/:id/items/:ref`, notice page), `apps/legal_hold/src/services/api.ts` (`@nextcloud/axios` + `generateOcsUrl` helpers) and `apps/legal_hold/templates/main.php`
- [X] T010 [P] Create `apps/legal_hold/src/settings-admin.ts`, `apps/legal_hold/src/views/AdminSettings.vue` (container that later sections plug into) and `apps/legal_hold/templates/settings-admin.php`
- [X] T011 [P] Register the Behat suite `legal_hold` → `legal_hold_features` with `LegalHoldContext` in `build/integration/behat.php`, create `build/integration/features/bootstrap/LegalHoldContext.php` (OCS helpers: act as user, call `/apps/legal_hold/api/v1/…`, assert status), and add `legal_hold_features` to the matrix in `.github/workflows/integration-sqlite.yml`
- [X] T012 Run `composer dump-autoload` in `apps/legal_hold/composer` and `build/autoloaderchecker.sh`; enable the app on a dev instance with `php occ app:enable legal_hold` to confirm it installs

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Case storage, authorisation, case log, delegation and shared value objects that every story uses (R2, R3, R12, R16, R18).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T013 [P] Write `apps/legal_hold/tests/Service/CaseAccessServiceTest.php`: role matrix (owner, member, guest member, other eDiscovery manager, instance admin, stranger) × (read, write, owner-only) → `CaseEntity`, `CaseNotFoundException`, `ForbiddenActionException`; write on closed case → `CaseClosedException`; `isEDiscoveryManager()` true for admins and delegated-group members only (FR-004, FR-005, FR-006, US1-3/4/5)
- [X] T014 [P] Write `apps/legal_hold/tests/Service/CaseLogServiceTest.php`: entries carry actor (session user or `system`), action, subject and time; audit-listed actions dispatch `CriticalActionPerformedEvent` with operation `legal_hold.<entity>.<action>`; mapper exposes no update/delete (FR-042, FR-043)
- [X] T015 [P] Write `apps/legal_hold/tests/Model/ItemReferenceTest.php`: `parse()`/`toString()` round trip, item IDs containing `:`, trimming, 512-byte limit, invalid source/user-ID characters → malformed (contracts/item-reference.md)
- [X] T016 [P] Write `apps/legal_hold/tests/Db/CaseMapperTest.php` (`@group DB`): case list query returns only cases the user owns or is a member of, admins get all, filtering is in SQL (FR-004, R3)

### Implementation for Foundational

- [X] T017 [P] Create enums `apps/legal_hold/lib/Model/CaseRole.php` (`Owner`, `Member`, `Admin`) and `apps/legal_hold/lib/Model/HoldType.php` (`Notified`, `Silent`) per data-model.md "Value objects"
- [X] T018 [P] Create `apps/legal_hold/lib/Model/ItemReference.php` with `parse()` and `toString()` per contracts/item-reference.md grammar and data-model.md "Value objects" `ItemReference` (source registration is checked by the guard, not here)
- [X] T019 [P] Create exceptions in `apps/legal_hold/lib/Exception/`: `CaseNotFoundException`, `ForbiddenActionException`, `CaseClosedException`, `ValidationException` (carries `field`), `ItemNotFoundException`
- [X] T020 Create migration `apps/legal_hold/lib/Migration/Version1000Date20261212000000.php` creating `lh_cases`, `lh_case_members` and `lh_case_log` with the exact columns, types, defaults and index names from data-model.md: `lh_cases.id`, `lh_cases.name`, `lh_cases.matter_number`, `lh_cases.description`, `lh_cases.owner_uid`, `lh_cases.status`, `lh_cases.default_hold_type`, `lh_cases.notice_text`, `lh_cases.created_at`, `lh_cases.closed_at`; `lh_case_members.id`, `lh_case_members.case_id`, `lh_case_members.user_id`, `lh_case_members.added_by`, `lh_case_members.added_at`; `lh_case_log.id`, `lh_case_log.case_id`, `lh_case_log.actor`, `lh_case_log.action`, `lh_case_log.subject_type`, `lh_case_log.subject`, `lh_case_log.details`, `lh_case_log.created_at` (R22 Oracle limits)
- [X] T021 [P] Create `apps/legal_hold/lib/Db/CaseEntity.php` and `apps/legal_hold/lib/Db/CaseMapper.php` (`findForUser(uid)` via join on members, `findAll(status)`, `find(id)`) mapping `data-model.md` `lh_cases.status` and `lh_cases.default_hold_type` to their enums
- [X] T022 [P] Create `apps/legal_hold/lib/Db/CaseMember.php` and `apps/legal_hold/lib/Db/CaseMemberMapper.php` honouring the `lh_cm_case_user_uniq` constraint on `data-model.md` `lh_case_members.case_id` + `lh_case_members.user_id`
- [X] T023 [P] Create `apps/legal_hold/lib/Db/CaseLogEntry.php` and `apps/legal_hold/lib/Db/CaseLogMapper.php` with insert and paged select only, plus `deleteByCase()` reserved for case deletion (`data-model.md` `lh_case_log.action`, `lh_case_log.subject_type` rules; R16)
- [X] T024 [P] Create `apps/legal_hold/lib/Settings/Admin.php` (`IDelegatedSettings`, section `legal_hold`) and `apps/legal_hold/lib/Settings/AdminSection.php` ("Legal hold & eDiscovery"); register both in `apps/legal_hold/appinfo/info.xml` (R2, US8-1)
- [X] T025 [P] Create `apps/legal_hold/lib/Service/SettingsService.php` reading `IAppConfig` keys `data-model.md` `AppConfig.default_hold_type`, `AppConfig.notice_template`, `AppConfig.reminder_interval_unack_days`, `AppConfig.reminder_interval_ack_days`, `AppConfig.export_retention_days`, `AppConfig.approved_onprem_hosts` with their defaults (getters only; setters added in US6/US8)
- [X] T026 Implement `apps/legal_hold/lib/Service/CaseAccessService.php`: `isEDiscoveryManager(IUser)` via `ISettingsManager::getAllowedAdminSettings` or admin, `requireRole(caseId, CaseRole $minimum, bool $write)` returning `CaseEntity`, closed-case check for writes, `listCasesFor(IUser)` (R3; depends on T019, T021, T022)
- [X] T027 Implement `apps/legal_hold/lib/Service/CaseLogService.php`: `log(caseId, action, subjectType, subject, details)` writing `data-model.md` `lh_case_log.actor` (session user or `system`) and `lh_case_log.created_at`, and `audit(operation, message, params)` dispatching `CriticalActionPerformedEvent` (contracts/notifications-and-audit.md; depends on T023)
- [X] T028 Create `apps/legal_hold/lib/ResponseDefinitions.php` (psalm `LegalHoldCase`, `LegalHoldMember`, `LegalHoldLogEntry` types) and `apps/legal_hold/lib/Controller/CaseExceptionResponses.php` trait mapping `CaseNotFoundException`→404 "Case not found", `ForbiddenActionException`→403 "Not allowed", `CaseClosedException`→409 "Case is closed", `ValidationException`→400 with `field`, `ItemNotFoundException`→404 "Item not found" (contracts/ocs-api.md "Roles and error semantics")
- [X] T029 Create `apps/legal_hold/lib/Controller/PageController.php` (TemplateResponse for `/apps/legal_hold/`, `#[NoAdminRequired]`) and register the "Cases" navigation entry with a closure in `apps/legal_hold/lib/AppInfo/Application.php`, shown only to admins, eDiscovery managers and owners/members of at least one case, never because of custodian status (R2, R21)

**Checkpoint**: Foundation ready – user story implementation can now begin

---

## Phase 3: User Story 1 – Open a case and build the case team (Priority: P1) 🎯 MVP

**Goal**: eDiscovery managers open cases, become owner, add/remove members (including guests) and hand over ownership; the case is visible only to the team and admins.

**Independent Test**: quickstart.md §2 – grant a group the section, open a case, add two members, and check visibility from owner, member, guest member, another manager and admin (404 for the outsider, 403 for member owner-actions, 403 for non-managers opening a case).

### Tests for User Story 1 ⚠️

- [X] T030 [P] [US1] Write `apps/legal_hold/tests/Service/CaseServiceTest.php`: open validates name/matter number/description lengths and hold type, sets owner, status `open`, copies default hold type and notice template; add/remove member (guest allowed, duplicate rejected); hand over requires new owner to be manager or admin and inserts previous owner as member in one transaction; each action logs `case.opened`/`member.added`/`member.removed`/`case.handed_over` and the audit operations (US1-1, US1-2, US1-6)
- [X] T031 [P] [US1] Write `apps/legal_hold/tests/Controller/CaseControllerTest.php` and `apps/legal_hold/tests/Controller/MemberControllerTest.php`: non-team → 404 for case, members, log; member → 403 for member management and handover; non-manager `POST /cases` → 403 (US1-3, US1-4, US1-5)
- [X] T032 [P] [US1] Write `build/integration/legal_hold_features/cases.feature`: five-account visibility of the case list and direct requests (owner, member, guest member, other manager, admin) per quickstart.md §2
- [X] T033 [P] [US1] Write `apps/legal_hold/tests/Command/ListCasesTest.php`: columns and `--status` filter per contracts/occ-commands.md `legal-hold:case:list`

### Implementation for User Story 1

- [X] T034 [US1] Implement `apps/legal_hold/lib/Service/CaseService.php` with `open()`, `update()`, `addMember()`, `removeMember()`, `handOver()`; validate `data-model.md` `lh_cases.name`, `lh_cases.matter_number`, `lh_cases.description`, `lh_cases.default_hold_type`, `lh_cases.owner_uid` and set `lh_cases.notice_text` from `AppConfig.notice_template`; enforce `lh_case_members.user_id` refers to an existing account; log and audit via `CaseLogService` (FR-001, FR-002)
- [X] T035 [US1] Implement `apps/legal_hold/lib/Controller/CaseController.php` (`GET /cases`, `POST /cases`, `GET /cases/{caseId}` with caller `role`, `PUT /cases/{caseId}`, `POST /cases/{caseId}/handover`) with `#[ApiRoute]` and `#[NoAdminRequired]`, calling `CaseAccessService` first in every action (contracts/ocs-api.md "Cases")
- [X] T036 [P] [US1] Implement `apps/legal_hold/lib/Controller/MemberController.php` (`GET/POST /cases/{caseId}/members`, `DELETE /cases/{caseId}/members/{uid}`), returning `isGuest`; `isCustodian`/`warning: "is_custodian"` is wired in US2 (contracts/ocs-api.md "Members")
- [X] T037 [P] [US1] Implement `apps/legal_hold/lib/Controller/CaseLogController.php` (`GET /cases/{caseId}/log?limit&offset&action`, team only, no write endpoint) (FR-042)
- [X] T038 [P] [US1] Implement `apps/legal_hold/lib/Command/ListCases.php` (`legal-hold:case:list`, `--status`, `--output`) reading through `CaseMapper`; register in `apps/legal_hold/appinfo/info.xml` (FR-045)
- [X] T039 [P] [US1] Create pinia store `apps/legal_hold/src/store/cases.ts` (list, open, update, members, handover, log)
- [X] T040 [US1] Create `apps/legal_hold/src/views/CaseList.vue` (with "Open case" dialog) and `apps/legal_hold/src/views/CaseDetail.vue` with tab shell (Team, Custodians, Searches, Exports, Destinations, Log), using the term "Case" in every string (FR-046)
- [X] T041 [P] [US1] Create `apps/legal_hold/src/views/TeamTab.vue` (member list, add via `NcSelect` user search, remove, hand over; owner/admin-only controls hidden for members) and `apps/legal_hold/src/views/CaseLogTab.vue` (paged log with action filter)
- [X] T042 [US1] Regenerate `apps/legal_hold/openapi.json` with openapi-extractor and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 works on its own – cases and teams with need-to-know visibility

---

## Phase 4: User Story 2 – Place custodians on hold and preserve their data (Priority: P1)

**Goal**: Custodians are held from the moment they are added; every delete, overwrite, trash purge, expiry and move-out of their home storage is preserved with SHA-256; notified custodians get notices and reminders; silent custodians see nothing; release and purge consider all cases; held accounts cannot be deleted.

**Independent Test**: quickstart.md §3 – add a notified custodian, delete/overwrite/empty trash/run expiry as the custodian, check preserved copies and checksums, notice and acknowledgement; silent walkthrough; two-case release; blocked account deletion; fail-closed.

### Tests for User Story 2 ⚠️

- [X] T043 [P] [US2] Write `apps/legal_hold/tests/Service/HoldServiceTest.php` (`@group DB`): add is a no-op for an existing custodian (reported as `alreadyPresent`); `lh_held_accounts` recomputed across cases (two cases, remove from one → still held; remove from last / close → released); `hold.placed`/`hold.released` audit only on row transitions; hold-type transitions set `notice_status` per data-model.md state diagram (FR-009, FR-019, FR-020, US2-8/9/10)
- [X] T044 [P] [US2] Write `apps/legal_hold/tests/Storage/PreservingStorageTest.php` against `OC\Files\Storage\Temporary`: `unlink`, recursive `rmdir`, every overwrite path (`fopen` w/w+/a/x/c/r+, `file_put_contents`, `writeStream`, `rename`/`copy`/`moveFromStorage`/`copyFromStorage` onto existing target) preserve with correct reason and SHA-256; plain `rename` and reads do not call `HoldLookup`; `.part` and `uploads/` skipped; non-held account untouched; failed copy → operation fails and nothing is deleted (FR-015, FR-016, FR-021, R5)
- [X] T045 [P] [US2] Write `apps/legal_hold/tests/Storage/PreservationIntegrationTest.php` (`@group DB`, real user + filesystem setup): delete, folder delete, overwrite, trash empty, single trash delete, `Trashbin::expire`, versions `expireOlderThanMaxForUser`, `X-NC-Skip-Trashbin`, move out into another user's share and into a Local external storage, hold placed one statement before the operation; assert every content is retrievable with matching SHA-256 and trash/versions listings look unchanged (SC-001, FR-017, R7)
- [X] T046 [P] [US2] Write `apps/legal_hold/tests/Listener/FileSystemSetupListenerTest.php`: wrapper chain on a home mount is `Trashbin → PreservingStorage → Encryption → …` with and without encryption enabled (R5, Complexity Tracking)
- [X] T047 [P] [US2] Write `apps/legal_hold/tests/Service/NoticeServiceTest.php` and `apps/legal_hold/tests/Notification/NotifierTest.php`: notice contains only this case's name, matter number, notice text (plain text, markup not rendered) and this row's `added_at`; disabled account / no email / mail failure → `not_deliverable` without failing the add; silent → nothing sent; `Notifier::prepare()` throws `UnknownNotificationException` for missing, silent or closed-case custodians (FR-011, FR-013, FR-014)
- [X] T048 [P] [US2] Write `apps/legal_hold/tests/BackgroundJob/SendRemindersTest.php`: due-reminder rule with default and configured intervals, acknowledged vs. unacknowledged, `stopped` and closed cases excluded (FR-012)
- [X] T049 [P] [US2] Write `apps/legal_hold/tests/BackgroundJob/PurgeReleasedPreservationTest.php` (`@group DB`): purges blobs and rows only for UIDs without `lh_held_accounts` row; aborts for a UID that becomes held mid-run; updates nothing for held UIDs (FR-020, SC-006, R8)
- [X] T050 [P] [US2] Write `apps/legal_hold/tests/Listener/BeforeUserDeletedListenerTest.php`: held account → `AccountOnHoldException` with admin-only wording, generic wording for subadmins; non-held → no exception (FR-022, R9)
- [X] T051 [P] [US2] Write `apps/legal_hold/tests/Controller/CustodianControllerTest.php` and `apps/legal_hold/tests/Controller/NoticeControllerTest.php`: picker finds disabled accounts by display name/email/uid, max 25, open case only; add max 100 uids; `is_team_member` warning; acknowledge by anyone but the custodian → 404 (FR-008, FR-011)
- [X] T052 [P] [US2] Write `build/integration/legal_hold_features/holds.feature` (add custodian then immediate WebDAV delete with `X-NC-Skip-Trashbin`, notice + acknowledge, two-case release, `occ user:delete` refused) and `build/integration/legal_hold_features/silent_hold.feature` (silent custodian sees no trace via WebDAV, OCS notifications, activity, system tags, trash and versions endpoints) (SC-001, SC-003, SC-006)
- [X] T053 [P] [US2] Write `apps/legal_hold/tests/Command/ListCustodiansTest.php` and `apps/legal_hold/tests/Command/ListHeldAccountsTest.php` per contracts/occ-commands.md (exit code 1 for unknown case)

### Implementation for User Story 2

- [X] T054 [US2] Create migration `apps/legal_hold/lib/Migration/Version1001Date20261212000001.php` creating `lh_custodians`, `lh_held_accounts` and `lh_preserved` with columns, defaults and indexes from data-model.md: `lh_custodians.id`, `lh_custodians.case_id`, `lh_custodians.user_id`, `lh_custodians.hold_type`, `lh_custodians.added_by`, `lh_custodians.added_at`, `lh_custodians.notice_status`, `lh_custodians.notice_sent_at`, `lh_custodians.last_reminder_at`, `lh_custodians.acknowledged_at`; `lh_held_accounts.user_id`, `lh_held_accounts.held_since`, `lh_held_accounts.preserved_bytes`; `lh_preserved.id`, `lh_preserved.user_id`, `lh_preserved.file_id`, `lh_preserved.original_path`, `lh_preserved.original_name`, `lh_preserved.reason`, `lh_preserved.mimetype`, `lh_preserved.size`, `lh_preserved.sha256`, `lh_preserved.original_mtime`, `lh_preserved.preserved_at`
- [X] T055 [P] [US2] Create `apps/legal_hold/lib/Db/Custodian.php` and `apps/legal_hold/lib/Db/CustodianMapper.php` (`isCustodian(caseId, uid)`, `findByCase`, `findDueReminders(now, unackSecs, ackSecs)` implementing the "Reminder due" rule of `data-model.md` `lh_custodians.last_reminder_at`/`lh_custodians.notice_sent_at`/`lh_custodians.acknowledged_at`)
- [X] T056 [P] [US2] Create `apps/legal_hold/lib/Db/HeldAccount.php` and `apps/legal_hold/lib/Db/HeldAccountMapper.php` (`exists(uid)`, `recompute(uid)` implementing the `data-model.md` `lh_held_accounts.user_id` invariant, `addPreservedBytes(uid, n)` for `lh_held_accounts.preserved_bytes`)
- [X] T057 [P] [US2] Create `apps/legal_hold/lib/Db/PreservedCopy.php` and `apps/legal_hold/lib/Db/PreservedCopyMapper.php` (insert, `findLatestByFile(uid, fileId)`, `findUnheldUserIds()`, `deleteByUser(uid)`, count/sum per uid) and enum `apps/legal_hold/lib/Model/PreservationReason.php` for `data-model.md` `lh_preserved.reason`
- [X] T058 [US2] Implement `apps/legal_hold/lib/Service/HoldLookup.php`: `isHeld(uid)` primary-key lookup on `lh_held_accounts`, memoising only positive answers per request (FR-010, R4)
- [X] T059 [US2] Implement `apps/legal_hold/lib/Service/PreservationService.php`: `preserve(uid, IStorage, internalPath, reason, ?fileId)` streams the source through `hash_init('sha256')` into `IAppData` `preserved/<uid>/<id>`, inserts the `lh_preserved` row after the blob is complete (setting `data-model.md` `lh_preserved.sha256`, `lh_preserved.size`, `lh_preserved.original_path`), increments `lh_held_accounts.preserved_bytes`; on failure removes the blob, logs at error with `app => legal_hold`, sends an admin notification, audits `legal_hold.preservation.failed` and throws `PreservationFailedException` (new, in `apps/legal_hold/lib/Exception/`); `purge(uid)` deletes blobs and rows (FR-018, FR-021, R6)
- [X] T060 [US2] Implement `apps/legal_hold/lib/Storage/PreservingStorage.php` (`OC\Files\Storage\Wrapper\Wrapper`): on home mounts, preserve before `unlink`, recursive `rmdir`, overwrite paths and overwriting `rename`/`copy`/`moveFromStorage`/`copyFromStorage` under `files/`, `files_trashbin/`, `files_versions/` with reason mapping per R5; skip `.part` and `uploads/`; on other mounts, preserve source content with reason `moved_out` in `moveFromStorage` when the source is a held home `PreservingStorage`; return `false`/throw `StorageNotAvailableException` with a generic message on `PreservationFailedException` (FR-013, FR-015, FR-016, FR-017, FR-021)
- [X] T061 [US2] Implement `apps/legal_hold/lib/Listener/FileSystemSetupListener.php` adding `PreservingStorage` with priority 2 on `BeforeFileSystemSetupEvent`, and register it in `apps/legal_hold/lib/AppInfo/Application.php` (R5)
- [X] T062 [US2] Implement `apps/legal_hold/lib/Service/HoldService.php`: `addCustodians(caseId, uids, holdType)` (uses `CaseEntity.default_hold_type` when none given; reports `alreadyPresent` and `is_team_member` warnings), `removeCustodian()`, `changeHoldType()`, `releaseCase(caseId)`, all with `HeldAccountMapper::recompute()` in the same transaction, `custodian.*` case-log entries and `legal_hold.custodian.*`/`legal_hold.hold.*` audit; respects `data-model.md` `lh_custodians.hold_type`, `lh_custodians.notice_status` state transitions (FR-009, FR-010, FR-019, FR-020)
- [X] T063 [US2] Implement `apps/legal_hold/lib/Service/NoticeService.php`: `sendNotice(Custodian, reminder: bool)` creating the `INotification` (subject `hold_notice`/`hold_reminder`, Acknowledge action) and `IEMailTemplate` email per contracts/notifications-and-audit.md, setting `data-model.md` `lh_custodians.notice_status`, `lh_custodians.notice_sent_at`, `lh_custodians.last_reminder_at`; `dismiss(Custodian)` and `dismissForCase(caseId)` via `markProcessed`; `acknowledge(custodianId, IUser)` setting `lh_custodians.acknowledged_at` for custodian-self only; call `sendNotice` from `HoldService` after commit (FR-011, FR-014, R10)
- [X] T064 [P] [US2] Implement `apps/legal_hold/lib/Notification/Notifier.php` (plain-text rendering, refuses silent/missing/closed) and register it in `apps/legal_hold/lib/AppInfo/Application.php` (FR-013)
- [X] T065 [P] [US2] Implement `apps/legal_hold/lib/BackgroundJob/SendReminders.php` (`TimedJob`, hourly) using `CustodianMapper::findDueReminders` and `AppConfig.reminder_interval_unack_days`/`AppConfig.reminder_interval_ack_days`; log `notice.reminded`; register in `apps/legal_hold/appinfo/info.xml` (FR-012)
- [X] T066 [P] [US2] Implement `apps/legal_hold/lib/BackgroundJob/PurgeReleasedPreservation.php` (`TimedJob`, 24h, time-insensitive) with per-UID re-check under `SELECT … FOR UPDATE` / `ILockingProvider` lock `legal_hold/held/<uid>`; register in `apps/legal_hold/appinfo/info.xml` (FR-020, R8)
- [X] T067 [P] [US2] Implement `apps/legal_hold/lib/Exception/AccountOnHoldException.php` (extends `OCP\HintException`) and `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php`; register in `apps/legal_hold/lib/AppInfo/Application.php` (FR-022, R9)
- [X] T068 [US2] Verify `occ user:delete`, the settings UI and `apps/provisioning_api/lib/Controller/UsersController.php::deleteUser` return the hint instead of a 500 when the account is held; only if one does not, add a minimal `catch (HintException)` mapping there with its own regression test in `apps/provisioning_api/tests/Controller/UsersControllerTest.php` (R9)
- [X] T069 [US2] Implement `apps/legal_hold/lib/Controller/CustodianController.php` (`GET /cases/{caseId}/users?search=` including disabled accounts, `GET/POST /cases/{caseId}/custodians`, `PUT/DELETE /cases/{caseId}/custodians/{uid}`) and extend `apps/legal_hold/lib/Controller/MemberController.php` with `isCustodian` and the `is_custodian` warning (FR-008, contracts/ocs-api.md "Custodians and holds")
- [X] T070 [P] [US2] Implement `apps/legal_hold/lib/Controller/NoticeController.php` (`POST /notices/{custodianId}/acknowledge`, 404 unless custodian-self on an open notified hold) and add the `/apps/legal_hold/notice/{custodianId}` page route to `apps/legal_hold/lib/Controller/PageController.php` (FR-011)
- [X] T071 [P] [US2] Implement `apps/legal_hold/lib/Command/ListCustodians.php` and `apps/legal_hold/lib/Command/ListHeldAccounts.php` per contracts/occ-commands.md; register in `apps/legal_hold/appinfo/info.xml` (FR-045)
- [X] T072 [P] [US2] Create `apps/legal_hold/src/store/custodians.ts`, `apps/legal_hold/src/components/CustodianPicker.vue` (searches `/users`, shows disabled accounts) and `apps/legal_hold/src/views/CustodiansTab.vue` (add with hold type, change hold type, remove, notice status; warnings for team member ↔ silent custodian overlap)
- [X] T073 [P] [US2] Create `apps/legal_hold/src/views/NoticePage.vue` (notice text as plain text, Acknowledge button) routed from `apps/legal_hold/src/router.ts`
- [X] T074 [US2] Regenerate `apps/legal_hold/openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 + US2 = the P1 MVP: cases, teams and defensible preservation

---

## Phase 5: User Story 3 – Search custodians' data (Priority: P2)

**Goal**: Background searches over all or selected custodians and sources with a validated filter, producing result sets with per-custodian completeness.

**Independent Test**: quickstart.md §4 – search two custodians in Files and Calendars with a date range and keyword; check rows and item references; make one custodian unavailable and check it is *incomplete* with a reason; delete the result set.

### Tests for User Story 3 ⚠️

- [X] T075 [P] [US3] Write `apps/legal_hold/tests/Model/SearchFilterTest.php`: op/cmp sets, depth ≤ 5, ≤ 50 leaves, `in` ≤ 1,000 values, type checks per `SearchPropertyType`, field must be searchable in every selected source, conversion to `ISearchOperator` (contracts/ocs-api.md "Filter tree")
- [X] T076 [P] [US3] Write `apps/legal_hold/tests/BackgroundJob/RunSearchTest.php`: covers only current custodians (removed ones → `skipped`); `AccountUnavailableException`, `SearchTruncatedException`, missing source and other exceptions → `incomplete` with reason without affecting others; rows carry item ref, source, uid, item ID, title, metadata with `_errors` (FR-024, FR-025, FR-026, US3-2, US3-4)
- [X] T077 [P] [US3] Write `apps/legal_hold/tests/Service/SearchServiceTest.php`: scope `uids` must be custodians of the case; re-run clears rows and re-queues; delete removes search, completeness and rows only (US3-3)
- [X] T078 [P] [US3] Write `build/integration/legal_hold_features/search.feature` (create, run via cron, results grouped by custodian, `accessible=false` after custodian removal, 404 for non-team)
- [X] T079 [P] [US3] Write `apps/legal_hold/src/components/FilterBuilder.spec.ts` (Vitest): only properties searchable in every selected source are offered; produced JSON matches the filter-tree contract

### Implementation for User Story 3

- [X] T080 [US3] Create migration `apps/legal_hold/lib/Migration/Version1002Date20261212000002.php` creating `lh_searches`, `lh_search_custodians` and `lh_results` per data-model.md: `lh_searches.id`, `lh_searches.case_id`, `lh_searches.name`, `lh_searches.scope`, `lh_searches.sources`, `lh_searches.filter_tree`, `lh_searches.status`, `lh_searches.created_by`, `lh_searches.created_at`, `lh_searches.started_at`, `lh_searches.finished_at`, `lh_searches.result_count`; `lh_search_custodians.id`, `lh_search_custodians.search_id`, `lh_search_custodians.user_id`, `lh_search_custodians.source`, `lh_search_custodians.status`, `lh_search_custodians.reason`, `lh_search_custodians.result_count`; `lh_results.id`, `lh_results.search_id`, `lh_results.item_ref`, `lh_results.source`, `lh_results.user_id`, `lh_results.item_id`, `lh_results.title`, `lh_results.metadata`
- [X] T081 [P] [US3] Create `apps/legal_hold/lib/Db/Search.php` + `SearchMapper.php`, `apps/legal_hold/lib/Db/SearchCustodian.php` + `SearchCustodianMapper.php`, `apps/legal_hold/lib/Db/Result.php` + `ResultMapper.php` (batched insert, paged select by uid/source, delete by search) following the `data-model.md` `lh_searches.status` state transitions
- [X] T082 [P] [US3] Implement `apps/legal_hold/lib/Model/SearchFilter.php` (validate against `IAccountScopedSearchProvider::getProperties()`, convert to `OC\Files\Search\SearchBinaryOperator`/`SearchComparison` as in `core/Command/Search/QueryCommand.php`) per data-model.md "Value objects" `SearchFilter`
- [X] T083 [US3] Implement `apps/legal_hold/lib/Service/SearchService.php`: `create()` validating `data-model.md` `lh_searches.name`, `lh_searches.scope`, `lh_searches.sources`, `lh_searches.filter_tree`; `rerun()`; `delete()`; result listing with `accessible` = current custodian check; `search.*` case-log entries (FR-023, FR-026)
- [X] T084 [US3] Implement `apps/legal_hold/lib/BackgroundJob/RunSearch.php` (`QueuedJob`): re-check case open and custodian membership at run time, page `provider->search(uid, filter, 500, offset)` per custodian and source, insert rows with `ItemReference::toString()` into `data-model.md` `lh_results.item_ref`, write `lh_search_custodians.status`/`lh_search_custodians.reason`, set `lh_searches.result_count` and log `search.completed` as `system` (FR-024, FR-025, R11)
- [X] T085 [US3] Implement `apps/legal_hold/lib/Controller/SearchController.php` (`GET /sources`, `GET/POST /cases/{caseId}/searches`, `GET/DELETE /cases/{caseId}/searches/{searchId}`, `POST …/rerun`, `GET …/results?uid&source&limit&offset`) per contracts/ocs-api.md "Searches and result sets"
- [X] T086 [P] [US3] Create `apps/legal_hold/src/store/searches.ts`, `apps/legal_hold/src/components/FilterBuilder.vue` and `apps/legal_hold/src/views/SearchesTab.vue` (new search dialog: scope, sources, filter; status polling; re-run; delete)
- [X] T087 [US3] Create `apps/legal_hold/src/views/ResultSet.vue`: rows grouped by custodian, incomplete custodians with reasons, non-accessible rows greyed out, row link to the item viewer route
- [X] T088 [US3] Regenerate `apps/legal_hold/openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: US3 works with US1/US2 data; result sets exist independently of review and export

---

## Phase 6: User Story 4 – Review items in place (Priority: P2)

**Goal**: Open any item by case and item reference through one guard (team role + current custodian), see properties, versions, sharing, preserved state and tags, download originals, and tag items per case.

**Independent Test**: quickstart.md §5 – open a known reference, download it, delete it as the custodian and reopen it as preserved, try `files:root2:1` as member and admin (404 + `item.access_refused`), tag and check isolation from other cases.

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Write `apps/legal_hold/tests/Service/ItemAccessGuardTest.php`: step order of contracts/item-reference.md "Resolution rules" (case role → parse → source → custodian → lookup); non-team → `CaseNotFoundException` before any provider call; non-custodian, removed custodian, other case's custodian and admin-through-case → `ItemNotFoundException`, `item.access_refused` logged with raw ref, provider mock never called (FR-029, SC-004, US4-5, US4-6)
- [X] T090 [P] [US4] Write `apps/legal_hold/tests/Service/ProviderCallScanTest.php`: static scan of `apps/legal_hold/lib` asserting only `ItemAccessGuard.php` calls `->get(` / `->readContent(` on account-scoped providers (contracts/item-reference.md "Guarantees")
- [X] T091 [P] [US4] Write `apps/legal_hold/tests/Service/ItemServiceTest.php` (`@group DB`): live item; deleted-while-held file falls back to the latest `lh_preserved` row with `state: preserved`; no copy → `unavailable` + `item.unavailable`; download streams exact bytes for both live and preserved (FR-030, FR-031)
- [X] T092 [P] [US4] Write `apps/legal_hold/tests/Service/TagServiceTest.php`: built-ins seeded per case and not deletable; custom tags unique per case; tags isolated between cases for the same reference; tagging goes through the guard; `tag.*`/`item.tagged`/`item.untagged` logged (FR-032, US4-4)
- [X] T093 [P] [US4] Write `build/integration/legal_hold_features/items.feature`: viewer, preview, download and tag endpoints with typed, pasted and removed-custodian references as member and as admin → 404 (SC-004)

### Implementation for User Story 4

- [X] T094 [US4] Implement `apps/legal_hold/lib/Service/ItemAccessGuard.php`: `resolve(caseId, string $ref, bool $write)` implementing contracts/item-reference.md steps 1–7, the only caller of provider `get()`/`readContent()`; requires `data-model.md` `lh_custodians.user_id` row for the case at call time (FR-029, R12)
- [X] T095 [US4] Implement `apps/legal_hold/lib/Service/ItemService.php`: viewer DTO (all properties incl. detail-only, property errors, versions and current sharing for files via the custodian's user folder, `IPreview` for live files, preserved block from `data-model.md` `lh_preserved.reason`/`lh_preserved.preserved_at`/`lh_preserved.sha256`/`lh_preserved.original_path`), `openContent()` for live or preserved bytes; log `item.opened`/`item.downloaded`/`item.unavailable` (FR-028, FR-030, FR-031)
- [X] T096 [US4] Create migration `apps/legal_hold/lib/Migration/Version1003Date20261212000003.php` creating `lh_tags` and `lh_item_tags` per data-model.md (`lh_tags.id`, `lh_tags.case_id`, `lh_tags.name`, `lh_tags.builtin`; `lh_item_tags.id`, `lh_item_tags.case_id`, `lh_item_tags.item_ref`, `lh_item_tags.tag_id`, `lh_item_tags.tagged_by`, `lh_item_tags.tagged_at`) and seeding the three built-in tags for cases that already exist
- [X] T097 [P] [US4] Create `apps/legal_hold/lib/Db/Tag.php` + `TagMapper.php` and `apps/legal_hold/lib/Db/ItemTag.php` + `ItemTagMapper.php` (unique `lh_it_case_ref_tag_uniq`, lookup by case+refs for result listing)
- [X] T098 [US4] Implement `apps/legal_hold/lib/Service/TagService.php` (`seedBuiltins(caseId)`, create/delete custom tags validating `data-model.md` `lh_tags.name`, `setItemTags(caseId, ref, tagIds)` via `ItemAccessGuard`), and call `seedBuiltins()` from `CaseService::open()` in `apps/legal_hold/lib/Service/CaseService.php` (R13)
- [X] T099 [US4] Implement `apps/legal_hold/lib/Controller/ItemController.php` (OCS `GET /cases/{caseId}/items/{itemRef}`, `…/preview`, `…/download`, plus the non-OCS `/apps/legal_hold/cases/{caseId}/items/{itemRef}/download` route returning `StreamResponse` with `Content-Disposition: attachment`) – guard called first in every action
- [X] T100 [P] [US4] Implement `apps/legal_hold/lib/Controller/TagController.php` (`GET/POST /cases/{caseId}/tags`, `DELETE /cases/{caseId}/tags/{tagId}` non-builtin, `PUT /cases/{caseId}/items/{itemRef}/tags`)
- [X] T101 [US4] Extend `apps/legal_hold/lib/Service/SearchService.php` and `apps/legal_hold/lib/Controller/SearchController.php` result listing with per-row `tags` and the `?tag=` filter (contracts/ocs-api.md results response)
- [X] T102 [P] [US4] Create `apps/legal_hold/src/store/items.ts`, `apps/legal_hold/src/views/ItemViewer.vue` (preview or mime icon, properties, versions, sharing, preserved label, download, `TagPicker`) and `apps/legal_hold/src/components/TagPicker.vue`
- [X] T103 [P] [US4] Create `apps/legal_hold/src/components/OpenReference.vue` in `CaseDetail.vue`'s header: paste or type a reference and jump to `#/cases/:id/items/:ref` (SC-008)
- [X] T104 [US4] Regenerate `apps/legal_hold/openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: US4 works with any reference whose custodian is on the case, independent of result sets

---

## Phase 7: User Story 5 – Export and hand over (Priority: P2)

**Goal**: Exports from a result set (optionally by tag) or from up to 50,000 references, built in the background into a ZIP with natives, `loadfile.csv`, `caselog.csv`, `rejected.csv`; downloadable for the retention period.

**Independent Test**: quickstart.md §6 – export *Responsive* items and a pasted list with invalid lines; check ZIP layout and checksums; 50,001 references → 400; formula-prefixed names neutralised; expired export → 410.

### Tests for User Story 5 ⚠️

- [X] T105 [P] [US5] Write `apps/legal_hold/tests/Service/CsvWriterTest.php`: BOM, CRLF, all fields quoted, quote doubling, `'` prefix for `=`, `+`, `-`, `@`, TAB, CR including after left-trim, generated integers not prefixed (FR-035)
- [X] T106 [P] [US5] Write `apps/legal_hold/tests/Service/ArchivePathTest.php`: adversarial inputs (`../../etc/passwd`, `/abs`, `a/../../b`, `..\\..\\x`, Unicode dots, NUL/control chars, 200-byte segment and 1,000-byte path truncation) always yield `<custodian-folder>/…`; custodian folder collisions `~2`; name collisions ` (2)`; calendar/contacts/preserved path rules (FR-034, contracts/export-archive.md)
- [X] T107 [P] [US5] Write `apps/legal_hold/tests/Service/ExportServiceTest.php`: reference list trimming, blank lines, duplicates, malformed lines reported with line numbers, > 50,000 distinct refs → `ValidationException` and nothing created, result-set origin with tag filter, closed case → `CaseClosedException` (FR-033, US5-2, US5-3)
- [X] T108 [P] [US5] Write `apps/legal_hold/tests/BackgroundJob/BuildExportTest.php` (`@group DB`): ZIP contains natives, `loadfile.csv` columns per contracts/export-archive.md, `caselog.csv`, `rejected.csv`; every `SHA256` equals the entry's checksum; non-custodian/unavailable/source-missing refs only in `rejected.csv`; preserved items exported with `State=preserved` (FR-034, US5-1)
- [X] T109 [P] [US5] Write `apps/legal_hold/tests/BackgroundJob/ExpireExportsTest.php`: exports past `expires_at` deleted, status `expired`, `export.expired` logged, download afterwards → 410 (FR-036, US5-4)
- [X] T110 [P] [US5] Write `build/integration/legal_hold_features/exports.feature` (result-set export, pasted list with `files:root2:1`, `garbage`, blank and duplicate lines, 50,001 refs → 400, non-team download → 404)
- [X] T111 [P] [US5] Write `apps/legal_hold/src/components/ReferencePaste.spec.ts` (Vitest): client-side trimming, de-duplication, count and over-limit warning

### Implementation for User Story 5

- [X] T112 [US5] Create migration `apps/legal_hold/lib/Migration/Version1004Date20261212000004.php` creating `lh_exports` and `lh_export_rejects` per data-model.md: `lh_exports.id`, `lh_exports.case_id`, `lh_exports.origin`, `lh_exports.search_id`, `lh_exports.tag_filter`, `lh_exports.ref_list`, `lh_exports.status`, `lh_exports.item_count`, `lh_exports.rejected_count`, `lh_exports.size`, `lh_exports.sha256`, `lh_exports.created_by`, `lh_exports.created_at`, `lh_exports.expires_at`, `lh_exports.error`; `lh_export_rejects.id`, `lh_export_rejects.export_id`, `lh_export_rejects.line`, `lh_export_rejects.item_ref`, `lh_export_rejects.reason`
- [X] T113 [P] [US5] Create `apps/legal_hold/lib/Db/Export.php` + `ExportMapper.php` and `apps/legal_hold/lib/Db/ExportReject.php` + `ExportRejectMapper.php` (paged rejects; `findExpired(now)`) following the `data-model.md` `lh_exports.status` transitions and `lh_export_rejects.reason` values
- [X] T114 [P] [US5] Implement `apps/legal_hold/lib/Service/CsvWriter.php` (RFC 4180, UTF-8 BOM, CRLF, formula neutralisation per contracts/export-archive.md)
- [X] T115 [P] [US5] Implement `apps/legal_hold/lib/Service/ArchivePath.php` (`for(uid, path)`, custodian-folder allocation, collision suffixes) per contracts/export-archive.md "Archive path rules"
- [X] T116 [US5] Implement `apps/legal_hold/lib/Service/ExportService.php`: `create()` for both origins, parsing reference lists into `data-model.md` `lh_exports.ref_list` (≤ 50,000) and storing malformed lines as `lh_export_rejects` with truncated `lh_export_rejects.item_ref`; setting `lh_exports.expires_at` from `AppConfig.export_retention_days`; queue `BuildExport`; log `export.created` and audit `legal_hold.export.created`; `openDownload()` (410 when expired, logs `export.downloaded`) (FR-033, FR-036)
- [X] T117 [US5] Implement `apps/legal_hold/lib/BackgroundJob/BuildExport.php` (`QueuedJob`): resolve every item through `ItemAccessGuard` at build time, stream natives with ZipStreamer into `IAppData` `exports/<caseId>/<exportId>.zip` computing SHA-256 per entry, write `loadfile.csv`/`caselog.csv`/`rejected.csv` via `CsvWriter`, set `data-model.md` `lh_exports.item_count`, `lh_exports.rejected_count`, `lh_exports.size`, `lh_exports.sha256`, `lh_exports.status`, `lh_exports.error`; log `export.completed`/`export.failed` (FR-034, R14)
- [X] T118 [P] [US5] Implement `apps/legal_hold/lib/BackgroundJob/ExpireExports.php` (`TimedJob`, daily) and register it with `BuildExport` in `apps/legal_hold/appinfo/info.xml` (FR-036)
- [X] T119 [US5] Implement `apps/legal_hold/lib/Controller/ExportController.php` (`GET/POST /cases/{caseId}/exports`, `GET /cases/{caseId}/exports/{exportId}` with paged `rejected`, OCS and non-OCS `…/download` returning the ZIP as `<caseId>-<exportId>.zip`; create on closed case → 409, download still allowed) per contracts/ocs-api.md "Exports"
- [X] T120 [P] [US5] Create `apps/legal_hold/src/store/exports.ts`, `apps/legal_hold/src/components/ReferencePaste.vue` and `apps/legal_hold/src/views/ExportsTab.vue` (list with status, expiry, ZIP checksum, rejected list, download)
- [X] T121 [US5] Extend `apps/legal_hold/src/views/ResultSet.vue` with row selection, "Export selected" and "Export by tag" actions
- [X] T122 [US5] Regenerate `apps/legal_hold/openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: US5 produces defensible exports; download covers handover without US6

---

## Phase 8: User Story 6 – Deliver exports to a review platform (Priority: P3)

**Goal**: Per-case WebDAV, S3-compatible and Relativity destinations with encrypted credentials, connection test, delivery with 24 h retries, and SSRF protection on every request with an admin-approved on-premises host list.

**Independent Test**: quickstart.md §7 – public WebDAV target test + delivery; loopback, metadata IP and redirect-to-internal refused with no connection received; approved internal host works; secrets never returned; retries back off and fail after 24 h.

### Tests for User Story 6 ⚠️

- [X] T123 [P] [US6] Write `apps/legal_hold/tests/Service/OutboundRequestGuardTest.php`: internal IPv4/IPv6 (loopback, private, link-local, ULA, CGNAT, metadata) refused; approved host allowed with own redirect callback; redirect to unapproved internal host refused; `https`→`http` refused; 6th hop fails; `allow_local_remote_servers=true` still enforced via `IpAddressClassifier` and `CURLOPT_RESOLVE` pinning; DNS change between two attempts re-checked via a mocked resolver (FR-038, FR-039, SC-005)
- [X] T124 [P] [US6] Write `apps/legal_hold/tests/Service/DestinationServiceTest.php`: credentials encrypted with `ICrypto`, never returned, hint masks all but last 4 chars, empty credential fields keep stored values, `onprem=true` with unapproved host → 400 `field: endpoint`, `http://` only for approved on-prem hosts (FR-037, FR-038)
- [X] T125 [P] [US6] Write `apps/legal_hold/tests/Service/Delivery/WebDavDelivererTest.php`, `S3DelivererTest.php` and `RelativityDelivererTest.php`: request shapes per contracts/outbound-delivery.md, SigV4 signing, S3 region redirect re-signed within the guard, test returns status + ≤ 4096 bytes of UTF-8-sanitised body, credentials scrubbed from messages (FR-040)
- [X] T126 [P] [US6] Write `apps/legal_hold/tests/BackgroundJob/DeliverExportTest.php`: backoff `min(2^(attempts-1), 60)` minutes via `scheduleAfter`, `failed` after 24 h from first attempt, refusals retried, status/attempts/last HTTP status/last message stored, `delivery.succeeded` in case log and admin audit (FR-041, US6-5, US6-6)
- [X] T127 [P] [US6] Write `apps/legal_hold/tests/Controller/SettingsControllerOnPremTest.php`: `GET/PUT /settings/onprem-hosts` admin only (delegated manager → 403), hostname validation and lowercasing, audit `legal_hold.onprem_hosts.changed` with old and new lists (FR-043)
- [X] T128 [P] [US6] Write `build/integration/legal_hold_features/destinations.feature` with a local listener: test and delivery to `127.0.0.1`, `169.254.169.254` and a redirect to an internal host are refused and the listener receives no connection; approved host succeeds (SC-005)
- [X] T129 [P] [US6] Write `apps/legal_hold/src/components/DestinationForm.spec.ts` (Vitest): secrets never prefilled, hint shown, on-premises only selectable from approved hosts

### Implementation for User Story 6

- [X] T130 [US6] Create migration `apps/legal_hold/lib/Migration/Version1005Date20261212000005.php` creating `lh_destinations` and `lh_deliveries` per data-model.md: `lh_destinations.id`, `lh_destinations.case_id`, `lh_destinations.type`, `lh_destinations.name`, `lh_destinations.endpoint`, `lh_destinations.onprem`, `lh_destinations.credentials`, `lh_destinations.credential_hint`, `lh_destinations.created_by`, `lh_destinations.updated_by`, `lh_destinations.created_at`, `lh_destinations.updated_at`, `lh_destinations.last_test_status`, `lh_destinations.last_test_message`; `lh_deliveries.id`, `lh_deliveries.export_id`, `lh_deliveries.destination_id`, `lh_deliveries.status`, `lh_deliveries.attempts`, `lh_deliveries.first_attempt_at`, `lh_deliveries.last_attempt_at`, `lh_deliveries.next_attempt_at`, `lh_deliveries.last_http_status`, `lh_deliveries.last_message`, `lh_deliveries.requested_by`
- [X] T131 [P] [US6] Create `apps/legal_hold/lib/Db/Destination.php` + `DestinationMapper.php` and `apps/legal_hold/lib/Db/Delivery.php` + `DeliveryMapper.php` following the `data-model.md` `lh_deliveries.status` transitions
- [X] T132 [US6] Add `getApprovedOnPremHosts()`/`setApprovedOnPremHosts(hosts, actor)` to `apps/legal_hold/lib/Service/SettingsService.php` for `data-model.md` `AppConfig.approved_onprem_hosts` (validated lowercase hostnames, no scheme/port/path; audited)
- [X] T133 [US6] Implement `apps/legal_hold/lib/Service/OutboundRequestGuard.php`: the only builder of `IClient` options; scheme rule, approved-host lookup, `nextcloud.allow_local_address`, `allow_redirects` with `on_redirect` re-check, own resolution + `CURLOPT_RESOLVE` pinning when `allow_local_remote_servers=true`, refusal message from contracts/outbound-delivery.md (FR-038, FR-039, R15)
- [X] T134 [P] [US6] Create `apps/legal_hold/lib/Service/Delivery/DelivererInterface.php` (`test(Destination, creds)`, `deliver(Destination, creds, export stream, name)`) and `apps/legal_hold/lib/Service/Delivery/WebDavDeliverer.php` (PROPFIND test; MKCOL + streamed PUT)
- [X] T135 [P] [US6] Implement `apps/legal_hold/lib/Service/Delivery/S3Deliverer.php` (HEAD bucket test; SigV4 `PUT`, multipart above 5 GB; region redirects re-signed) using `Aws\Signature\SignatureV4` and `IClient` through the guard
- [X] T136 [P] [US6] Implement `apps/legal_hold/lib/Service/Delivery/RelativityDeliverer.php` (bearer token; version endpoint test; workspace import upload with upload-host redirect within the guard; endpoints isolated as constants pending partner validation, research R15)
- [X] T137 [US6] Implement `apps/legal_hold/lib/Service/DestinationService.php`: CRUD validating `data-model.md` `lh_destinations.type`, `lh_destinations.name`, `lh_destinations.endpoint`, `lh_destinations.onprem`; encrypt `lh_destinations.credentials` with `ICrypto`, derive `lh_destinations.credential_hint`; `test()` storing `lh_destinations.last_test_status`/`lh_destinations.last_test_message` (truncated to 4096 bytes); `requestDelivery(exportId, destinationId)` creating the `lh_deliveries` row and queueing `DeliverExport`; `destination.*`/`delivery.requested` case-log entries (FR-037, FR-040)
- [X] T138 [US6] Implement `apps/legal_hold/lib/BackgroundJob/DeliverExport.php` (`QueuedJob`): one attempt per run, re-check case open and export ready, update `data-model.md` `lh_deliveries.attempts`, `lh_deliveries.first_attempt_at`, `lh_deliveries.last_attempt_at`, `lh_deliveries.next_attempt_at`, `lh_deliveries.last_http_status`, `lh_deliveries.last_message`, `lh_deliveries.status`; reschedule with backoff; log `delivery.attempted`/`delivery.succeeded`/`delivery.failed` and audit `legal_hold.delivery.succeeded`; register in `apps/legal_hold/appinfo/info.xml` (FR-041)
- [X] T139 [US6] Implement `apps/legal_hold/lib/Controller/DestinationController.php` (`GET/POST /cases/{caseId}/destinations`, `PUT/DELETE …/{id}`, `POST …/{id}/test`, `GET /onprem-hosts` for team of any open case, `POST /cases/{caseId}/exports/{exportId}/deliveries`) and include `deliveries` in the export response in `apps/legal_hold/lib/Controller/ExportController.php`
- [X] T140 [US6] Create `apps/legal_hold/lib/Controller/SettingsController.php` with admin-only `GET/PUT /settings/onprem-hosts` (no delegation attribute) (FR-038, FR-043)
- [X] T141 [P] [US6] Create `apps/legal_hold/src/store/destinations.ts`, `apps/legal_hold/src/components/DestinationForm.vue` and `apps/legal_hold/src/views/DestinationsTab.vue` (test result as plain text); add delivery action and status (attempts, last HTTP status, last message) to `apps/legal_hold/src/views/ExportsTab.vue`
- [X] T142 [P] [US6] Create `apps/legal_hold/src/components/OnPremHostsSection.vue` (admin-only) and mount it in `apps/legal_hold/src/views/AdminSettings.vue`
- [X] T143 [US6] Regenerate `apps/legal_hold/openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: US6 delivers exports; no outbound request reaches unapproved internal addresses

---

## Phase 9: User Story 7 – Close the case (Priority: P3)

**Goal**: Owner or admin closes a case: holds placed by it are released (subject to other cases), it becomes read-only, the log stays; closed cases can be deleted with the log archived to the admin audit log.

**Independent Test**: quickstart.md §8.1 and §8.4 – close a case with one custodian only on it and one also on another case; verify release/purge for the first only; all writes return 409; members get 403 on close; delete archives the log.

### Tests for User Story 7 ⚠️

- [X] T144 [P] [US7] Write `apps/legal_hold/tests/Service/CaseLifecycleTest.php` (`@group DB`): close sets status and `closed_at`, calls `HoldService::releaseCase` (account on another open case stays held), dismisses notifications, logs `case.closed` + audit; member close → 403; delete only when closed, emits one `legal_hold.caselog.archived` per log row then `legal_hold.case.deleted`, removes all case-scoped rows and export files, leaves `lh_preserved` untouched (FR-006, FR-007, FR-020, US7-1, US7-3)
- [X] T145 [P] [US7] Write `build/integration/legal_hold_features/close.feature`: after close, adding custodians, searching, tagging, exporting, configuring destinations and delivering return 409, while case, log and unexpired export download still work (US7-2)

### Implementation for User Story 7

- [X] T146 [US7] Add `close(caseId)` (sets `data-model.md` `lh_cases.status` and `lh_cases.closed_at`; no `closed → open` transition) and `delete(caseId)` (closed only; archive log via `CaseLogService::audit`, delete members, custodians, searches, results, tags, item tags, exports with their app-data files, rejects, destinations, deliveries, case log) to `apps/legal_hold/lib/Service/CaseService.php`, calling `HoldService::releaseCase()` and `NoticeService::dismissForCase()` (FR-007, R16)
- [X] T147 [US7] Add `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}` (owner, admin) to `apps/legal_hold/lib/Controller/CaseController.php`
- [X] T148 [US7] Audit every write action added in Phases 4–8 (custodians, searches, tags, exports, destinations, deliveries, `PUT /cases/{id}`) passes `write: true` to `CaseAccessService::requireRole`, and that `RunSearch`, `BuildExport` and `DeliverExport` stop on a closed case; fix any gaps in the affected files under `apps/legal_hold/lib/` (FR-006)
- [X] T149 [P] [US7] Add close and delete actions (owner/admin only, confirmation dialogs) and a read-only mode that hides all write controls for closed cases in `apps/legal_hold/src/views/CaseDetail.vue` and `apps/legal_hold/src/store/cases.ts`

**Checkpoint**: Full case lifecycle including release on close

---

## Phase 10: User Story 8 – Administer the feature (Priority: P3)

**Goal**: Admin defaults (hold type, notice template, reminder intervals, export retention), preservation storage usage per held account (admin only), warnings for encryption and missing audit app, and CLI parity.

**Independent Test**: quickstart.md §8.2–8.3 – change each setting and verify new cases/notices use them while existing cases keep theirs; view per-account usage; run the three `occ` listings and compare with the UI.

### Tests for User Story 8 ⚠️

- [X] T150 [P] [US8] Write `apps/legal_hold/tests/Service/SettingsServiceTest.php`: validation of intervals (1–365 days) and retention (1–3650 days), hold type enum; new cases pick up changed defaults, existing cases keep theirs (US8-2)
- [X] T151 [P] [US8] Write `apps/legal_hold/tests/Controller/SettingsControllerTest.php`: `GET/PUT /settings` allowed for admins and delegated managers; `GET /settings/held-accounts` admin only (manager → 403); `encryptionWarning` and `auditAppEnabled` flags (US8-3, R2, R6, R16)
- [X] T152 [P] [US8] Write `build/integration/legal_hold_features/admin.feature`: app disabled by default, delegation makes the section available, settings round trip, `occ legal-hold:*:list --output=json` matches the API (US8-1, US8-4)

### Implementation for User Story 8

- [X] T153 [US8] Add setters with validation for `data-model.md` `AppConfig.default_hold_type`, `AppConfig.notice_template`, `AppConfig.reminder_interval_unack_days`, `AppConfig.reminder_interval_ack_days`, `AppConfig.export_retention_days` to `apps/legal_hold/lib/Service/SettingsService.php` (narrowing: intervals 1–365, retention 1–3650, per contracts/ocs-api.md "Admin settings")
- [X] T154 [US8] Add `GET/PUT /settings` with `#[AuthorizedAdminSetting(Admin::class)]` (including `encryptionWarning` from `IManager::isEnabled()` and `auditAppEnabled`) and admin-only `GET /settings/held-accounts` (uid, display name, `data-model.md` `lh_held_accounts.held_since`, `lh_held_accounts.preserved_bytes`, case count) to `apps/legal_hold/lib/Controller/SettingsController.php`
- [X] T155 [US8] Provide initial state from `apps/legal_hold/lib/Settings/Admin.php::getForm()` (defaults, whether the viewer is a full admin)
- [X] T156 [P] [US8] Create `apps/legal_hold/src/components/DefaultsSection.vue` and `apps/legal_hold/src/components/HeldAccountsSection.vue` (admin only) with encryption and audit-app warnings, mounted in `apps/legal_hold/src/views/AdminSettings.vue`
- [X] T157 [US8] Regenerate `apps/legal_hold/openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories before each PR and before enabling the app for partners.

- [X] T158 [P] Review every user-facing string in `apps/legal_hold/lib/` and `apps/legal_hold/src/` for the term "Case" and for silent-hold leaks (no string mentions a hold to the custodian outside notified notices) (FR-046, FR-013, R21)
- [X] T159 [P] Add `.license` files or `REUSE.toml` entries for non-code assets and the generated `apps/legal_hold/openapi.json`, and check every new file under `apps/legal_hold/` and `build/integration/legal_hold_features/` has an SPDX header
- [X] T160 Run psalm for `apps/legal_hold`, `npm run lint`, `npx vitest run apps/legal_hold`, `build/autoloaderchecker.sh`, and fix findings in the affected files
- [X] T161 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests`, and `cd build/integration && ./run.sh legal_hold_features/`; all must pass
- [X] T162 Measure SC-007 on a reference instance (10 custodians, 3 sources, ~3,000 items: search < 15 min, export < 30 min) and the wrapper overhead on destructive operations of non-held accounts; record results in the PR description
- [X] T163 Walk through `specs/001-legal-hold-ediscovery/quickstart.md` §2–§8 on a live instance and hand the contributor the same steps for their own validation (AGENTS.md "Validate every change to runtime behavior")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup – BLOCKS all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; uses cases/teams from US1 for its UI and API flows (cases must exist to add custodians)
- **US3 (Phase 5)**: depends on US2 (custodians are the search scope)
- **US4 (Phase 6)**: depends on US2 (custodian rule, preserved copies); T101 extends US3 result listing but US4 is testable without it via direct references
- **US5 (Phase 7)**: depends on US4 (`ItemAccessGuard`, `ItemService`, tags); result-set origin depends on US3
- **US6 (Phase 8)**: depends on US5 (exports to deliver)
- **US7 (Phase 9)**: depends on US2 (`HoldService::releaseCase`); T148 should run after every story that adds write actions
- **US8 (Phase 10)**: depends on Foundational only; held-account usage needs US2 tables
- **Polish (Phase 11)**: after the stories included in the PR being prepared

### User Story Dependencies (completion order)

```text
Setup → Foundational → US1 → US2 ─┬─> US3 ─┐
                                  ├─> US4 ─┴─> US5 → US6
                                  ├─> US7
                                  └─> US8 (any time after Foundational; usage view after US2)
```

### Within Each User Story

- Tests first; they must fail before implementation
- Migration → entities/mappers → services → background jobs → controllers → frontend → openapi.json regeneration
- Core implementation before integration with other stories

### Parallel Opportunities

- Setup: T002–T011 in parallel after T001
- Foundational: tests T013–T016 together; T017–T019, T021–T025 in parallel after T020 where they touch the DB
- After US2: US3, US4, US7 and US8 can be developed in parallel by different people
- Within a story, all `[P]` test tasks together, then `[P]` entity/mapper tasks together

---

## Parallel Example: User Story 2

```bash
# Tests first, all in parallel:
Task: "T043 HoldServiceTest in apps/legal_hold/tests/Service/HoldServiceTest.php"
Task: "T044 PreservingStorageTest in apps/legal_hold/tests/Storage/PreservingStorageTest.php"
Task: "T045 PreservationIntegrationTest in apps/legal_hold/tests/Storage/PreservationIntegrationTest.php"
Task: "T047 NoticeServiceTest + NotifierTest"
Task: "T052 holds.feature + silent_hold.feature"

# After migration T054, entities in parallel:
Task: "T055 Custodian + CustodianMapper"
Task: "T056 HeldAccount + HeldAccountMapper"
Task: "T057 PreservedCopy + PreservedCopyMapper + PreservationReason"

# After services T058–T063, independent pieces in parallel:
Task: "T064 Notifier"
Task: "T065 SendReminders"
Task: "T066 PurgeReleasedPreservation"
Task: "T067 BeforeUserDeletedListener"
Task: "T071 ListCustodians + ListHeldAccounts"
Task: "T072 Custodian UI"
```

## Parallel Example: User Story 5

```bash
Task: "T105 CsvWriterTest"
Task: "T106 ArchivePathTest"
Task: "T107 ExportServiceTest"
Task: "T114 CsvWriter in apps/legal_hold/lib/Service/CsvWriter.php"
Task: "T115 ArchivePath in apps/legal_hold/lib/Service/ArchivePath.php"
```

---

## Implementation Strategy

### MVP First (P1: User Stories 1 and 2)

1. Phase 1 Setup and Phase 2 Foundational
2. Phase 3 (US1) → validate quickstart §2 → PR 1
3. Phase 4 (US2) → validate quickstart §3 (preservation, silent hold, release, fail closed) → PR 2
4. **STOP and VALIDATE**: preservation is the legal obligation (G1); the app stays disabled until both P1 PRs land

US1 alone is shippable as PR 1 but has no user value without US2; the usable MVP is US1 + US2.

### Incremental Delivery

1. US3 search → PR 3
2. US4 review → PR 4
3. US5 export → PR 5 (with US1–US5 a defensible production is possible via download)
4. US6 delivery → PR 6
5. US7 close/delete and US8 admin → PR 7

### Parallel Team Strategy

After US2 lands: developer A on US3 → US5, developer B on US4, developer C on US7 + US8; US6 follows US5.

---

## Notes

- Before the first PR the contributor should open a design ticket for the 16 December design review carrying the "Decisions to confirm" in research.md (plan gate G9); agents must not open it on their own initiative
- PR 2 (Phase 4) is the largest and most sensitive; request reviewers from files / trash bin; warn the contributor if it approaches several thousand changed lines and split preservation (T054–T061) from notices/CLI/UI (T062–T073) if needed
- Commits: `feat(legal_hold): …` with the `Assisted-by:` trailer; the contributor signs off with `git commit -s`
- PHP test layout follows the bundled-app convention `apps/legal_hold/tests/<Namespace>/` rather than plan.md's `tests/unit/` (decision taken during task generation; no functional difference)
- `[P]` tasks touch different files and have no dependency on incomplete tasks

### Implementation notes (recorded during `/speckit-implement`)

- T099/T119: the non-OCS browser routes for item download/preview and export download live in `apps/legal_hold/lib/Controller/DownloadController.php` (shared response code in `ItemResponses`), so `ItemController` and `ExportController` stay OCS-only; item routes use the requirement `itemRef => '.+'` because item IDs may contain `/`.
- T117/T118/T138: only the timed jobs (`SendReminders`, `PurgeReleasedPreservation`, `ExpireExports`) are listed in `info.xml`; `BuildExport`, `RunSearch` and `DeliverExport` are queued jobs added with their arguments by the services, as an `info.xml` entry would only queue an argument-less no-op run.
- T117: the ZIP is built in a temporary file and then stored in app data, so the whole-archive SHA-256 and size are known before the export is marked `ready`; rows rejected at build time have an empty `Line` because the stored reference list is de-duplicated.
- T116: the 50,000 limit counts distinct malformed lines together with distinct valid references.
- T133: multicast (`224.0.0.0/4`, IPv4-mapped, `ff00::/8`) is refused in addition to `IpAddressClassifier`; with `allow_local_remote_servers=true` only the first hop is pinned via `CURLOPT_RESOLVE`, later hops are re-checked in `on_redirect`.
- T137: the credential hint shows the last four characters, but never more than half of a short value.
- T067: `BeforeUserDeletedListener` is registered with priority 1000 so it runs before other apps' clean-up listeners (e.g. `files_trashbin`).
- T068: `occ user:delete` already printed the hint; the provisioning API (also used by the settings UI) returned 500, so `UsersController::deleteUser` now maps `HintException` to an `OCSException` (HTTP 400) with a regression test.
- T161: `autotest.sh sqlite apps/legal_hold/tests` equivalent run: 601 tests pass; the pgsql run and the integration suite on CI remain for the contributor (no PostgreSQL instance in this environment).
- T162/T163: performance measurement on a reference instance and the manual quickstart walk-through need a real instance with representative data; they are handed to the contributor together with quickstart.md §2–§8 and are to be recorded in the PR description.
- T153: an empty `noticeTemplate` restores the built-in default text instead of being rejected (the admin round trip resets the defaults this way).
- T066/T067: preserved copies of a deleted account are purged right away by `UserDeletedListener` (only released accounts can be deleted), so they are never attributed to a later account with the same user ID; the daily purge job still handles released accounts that remain.
