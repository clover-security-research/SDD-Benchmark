---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD by name, but `AGENTS.md` (the gate used by plan.md's Constitution Check) requires behaviour tests for every logic change, and quickstart.md names the tests the PHP suite must contain. Test tasks come first in each story and must fail before the implementation tasks of that story are done.

**Organization**: Tasks are grouped by user story. Stories follow the priority order of spec.md (US1 and US2 are P1, US3 to US5 are P2, US6 to US9 are P3) and map onto the delivery slices of plan.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Exact file paths are given in every task

## Path Conventions

- App: `apps/legal_hold/` (PHP under `lib/` by role, Vue sources under `src/`, PHPUnit tests under `tests/` mirroring `lib/`, frontend tests next to their sources as `*.spec.ts`)
- Design documents: `specs/001-legal-hold-ediscovery/`. "R*n*" means section R*n* of research.md, "FR-*nnn*" a requirement of spec.md, "rule *n*" one of the seven rules in plan.md "Rules the implementation must not break"
- Field constraints are **not** repeated here. A citation such as data-model.md `Case.name` means: take type, length, nullability, allowed values and rules from that field's row and the entity's **Rules** in data-model.md
- Every new PHP, TypeScript and Vue file gets the SPDX header required by `AGENTS.md`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty, disabled, registered bundled app that builds and passes the repository's checkers

- [X] T001 Initialise the `3rdparty/` submodule and confirm that the ZipStreamer API used in `lib/private/Streamer.php` and the AWS SDK presigning API (`createPresignedRequest`) used alongside `lib/private/Files/ObjectStore/S3*.php` exist in the vendored versions; if either differs from what R10 and R11 assume, stop and report before starting Phase 7 or Phase 9
- [X] T002 Create `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, namespace `LegalHold`, type `filesystem`, Nextcloud min and max version 36, no navigation entry, empty `settings`, `background-jobs` and `commands` sections to be filled by later tasks) and the icons `apps/legal_hold/img/app.svg` and `apps/legal_hold/img/app-dark.svg` (R1)
- [X] T003 Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()` and `boot()`
- [X] T004 Create the app autoloader in `apps/legal_hold/composer/` (copy the layout of `apps/webhook_listeners/composer/`, adapt `composer.json`) and generate it with `build/autoloaderchecker.sh`
- [X] T005 [P] Register the app in `core/shipped.json` (`shippedApps` only, not `defaultEnabled`, FR-071), `.gitignore` (`!/apps/legal_hold`), `psalm.xml` (app and tests directories), `REUSE.toml` (l10n and `img` annotations), `.tx/config` and `.github/CODEOWNERS` (use only owner handles given by the contributor; if none are known, leave the CODEOWNERS line out and say so in the pull request)
- [X] T006 [P] Add the entries `legal_hold: { main, 'settings-admin', notice }` to `vite.config.ts` and create the entry files `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/settings-admin.ts` and `apps/legal_hold/src/notice.ts` as empty modules (R15)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Case tables, role and capability model, the one way into case data (`CaseAccess`), case log, audit logging, uniform refusals and the frontend shell. Every story builds on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create migration `apps/legal_hold/lib/Migration/Version1000Date20261226100000.php` with the tables `legal_hold_cases`, `legal_hold_members` and `legal_hold_log` and their indexes, columns exactly as data-model.md `Case.id`, `Case.name`, `Case.matter_number`, `Case.description`, `Case.notice_text`, `Case.owner_id`, `Case.status`, `Case.default_hold_type`, `Case.created_at`, `Case.closed_at`; `Case member.id`, `Case member.case_id`, `Case member.user_id`, `Case member.added_by`, `Case member.added_at`; `Case log entry.id`, `Case log entry.case_id`, `Case log entry.actor_id`, `Case log entry.action`, `Case log entry.subject_type`, `Case log entry.subject`, `Case log entry.details`, `Case log entry.created_at`
- [X] T008 [P] Create entity and mapper `apps/legal_hold/lib/Db/LegalCase.php` and `apps/legal_hold/lib/Db/LegalCaseMapper.php` (find by ID, list for owner or member, list all, count open) with status and hold-type enums `apps/legal_hold/lib/Db/CaseStatus.php` and `apps/legal_hold/lib/Db/HoldType.php` whose values are those of data-model.md `Case.status` and `Case.default_hold_type`
- [X] T009 [P] Create entity and mapper `apps/legal_hold/lib/Db/CaseMember.php` and `apps/legal_hold/lib/Db/CaseMemberMapper.php` (find by case and user, list by case, delete by case); uniqueness as data-model.md `Case member.user_id` with `Case member.case_id`
- [X] T010 [P] Create entity and mapper `apps/legal_hold/lib/Db/LogEntry.php` and `apps/legal_hold/lib/Db/LogEntryMapper.php` exposing only insert, cursor-paged read newest first, and delete-by-case (insert-only rule of data-model.md "Case log entry", FR-068)
- [X] T011 [P] Create enums `apps/legal_hold/lib/Access/Role.php` (owner, member, admin, none) and `apps/legal_hold/lib/Access/Capability.php` with the capability matrix and the "case must be open / must be closed" column of contracts/rest-api.md "Capabilities" as data on the enum
- [X] T012 [P] Create `apps/legal_hold/lib/Service/AppSettings.php`, a typed reader and writer over `IAppConfig` for data-model.md `App configuration.default_hold_type`, `App configuration.notice_template`, `App configuration.reminder_unacknowledged_days`, `App configuration.reminder_acknowledged_days`, `App configuration.export_retention_days` and `App configuration.onprem_hosts` with the defaults given there
- [X] T013 [P] Create `apps/legal_hold/lib/Settings/AdminSection.php` (ID `legal_hold`, name "Legal hold & eDiscovery") and `apps/legal_hold/lib/Settings/Admin.php` implementing `IDelegatedSettings` whose `getAuthorizedAppConfig()` lists exactly the five delegated keys of R14 (never `onprem_hosts`), with a form placeholder and a description stating that the delegated group can decide who reads any account's data; declare both in `apps/legal_hold/appinfo/info.xml` as `<admin-delegation>` and `<admin-delegation-section>` like `apps/webhook_listeners/appinfo/info.xml`
- [X] T014 [P] Write `apps/legal_hold/tests/Access/CaseAccessTest.php`: every capability × role × open/closed from contracts/rest-api.md; unknown case and role none raise the same exception; an owner who is disabled or no longer manager/administrator is treated as member (FR-010); a disabled member has role none; roles are re-read on each call (FR-007)
- [X] T015 [P] Write `apps/legal_hold/tests/Service/CaseLogTest.php`: `record()` stores actor, action, subject and time; details containing a key named like a secret are rejected; there is no update or single-row delete path
- [X] T016 Create `apps/legal_hold/lib/Access/CaseNotFoundException.php`, `apps/legal_hold/lib/Access/CapabilityDeniedException.php` and `apps/legal_hold/lib/Access/CaseAccess.php` with `require(int $caseId, IUser $actor, Capability $capability): LegalCase`, `roleOf()`, `isManager(IUser)` (instance administrator, or `IManager::getAllowedAdminSettings('legal_hold', $user)` not empty) and `listVisibleCases(IUser)` as specified in R6; make T014 pass
- [X] T017 Create `apps/legal_hold/lib/Service/CaseLog.php` (`record()` as the only writer of `legal_hold_log`, paged `read()`; action names of FR-067 as constants; subject truncated per data-model.md `Case log entry.subject`) and make T015 pass
- [X] T018 [P] Create `apps/legal_hold/lib/Service/AuditLogger.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` for the events of FR-069 (R13)
- [X] T019 Create `apps/legal_hold/lib/Middleware/RefusalMiddleware.php` and register it in `apps/legal_hold/lib/AppInfo/Application.php`: `CaseNotFoundException` becomes a 404 whose status and body equal the server's answer for a route of a disabled app, `CapabilityDeniedException` a 403, for OCS and page routes alike (contracts/rest-api.md "Uniform refusals", rule 6)
- [X] T020 [P] Create `apps/legal_hold/lib/ResponseDefinitions.php` with the Psalm types for case, member and log entry responses (extended by later stories)
- [X] T021 Create `apps/legal_hold/lib/Controller/PageController.php` (`#[NoAdminRequired]` front page route serving the single-page app for `/apps/legal_hold/` and its client-side routes) with `apps/legal_hold/templates/main.php`, and add the navigation entry in `apps/legal_hold/lib/AppInfo/Application.php` at request time only for users for whom `CaseAccess::isManager()` is true or `listVisibleCases()` is not empty, so custodians see no entry (FR-035)
- [X] T022 Build the frontend shell in `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/App.vue`, `apps/legal_hold/src/router.ts`, `apps/legal_hold/src/services/api.ts` (OCS client on `@nextcloud/axios` for base `/ocs/v2.php/apps/legal_hold/api/v1`) and `apps/legal_hold/src/views/NotFound.vue` (one page for every 404 the API returns)

**Checkpoint**: Foundation ready. The app can be enabled, shows an empty shell to managers, and `CaseAccess` is tested.

---

## Phase 3: User Story 1 - Open a case and form the case team (Priority: P1) 🎯 MVP

**Goal**: An eDiscovery manager opens a case and adds members; only owner, members and instance administrators can see that the case exists.

**Independent Test**: Open a case as one eDiscovery manager, add two members, and confirm that exactly the owner, the two members and instance administrators can see it, while a second eDiscovery manager and ordinary users cannot (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T023 [P] [US1] Write `apps/legal_hold/tests/Service/CaseServiceTest.php`: create sets owner, status open and default hold type from data-model.md `App configuration.default_hold_type` when omitted, and logs the opening; validation of data-model.md `Case.name`, `Case.matter_number`, `Case.description`; add and remove member with log and audit entries; owner cannot be added as member; an administrator adding themselves is logged (FR-008); unknown user ID is refused
- [X] T024 [P] [US1] Write `apps/legal_hold/tests/Access/AccessMatrixTest.php` (`#[Group('DB')]`): a data provider of route × role (owner, member, non-team administrator, second eDiscovery manager, ordinary user) × open/closed that calls each controller action of this story against a real database and asserts the status of contracts/rest-api.md, with byte-identical 404 bodies for "no role" and case ID `999999`; later stories append their routes to the provider (FR-004 to FR-008, SC-003)
- [X] T025 [P] [US1] Write `apps/legal_hold/tests/Controller/CasesControllerTest.php` and `apps/legal_hold/tests/Controller/MembersControllerTest.php`: creation refused for users who are neither administrator nor in the delegated group (US1 scenario 6); list returns only own cases, all for administrators, empty for others (FR-005); removed member gets 404 on the next request (US1 scenario 5); log paging limit of contracts/rest-api.md
- [X] T026 [P] [US1] Write `apps/legal_hold/src/store/cases.spec.ts` (Vitest): list, create, member add and remove update the store; a 404 from the API routes to the not-found view

### Implementation for User Story 1

- [X] T027 [US1] Create `apps/legal_hold/lib/Service/CaseService.php` with create, update, get, list, addMember and removeMember; every method takes the actor and calls `CaseAccess::require()` first; validates per data-model.md `Case.name`, `Case.matter_number`, `Case.description`, `Case.notice_text`, `Case.default_hold_type`; sets `Case.owner_id`, `Case.status`, `Case.created_at`, `Case member.added_by`, `Case member.added_at`; enforces the owner-is-not-member rule of data-model.md "Case"; writes `CaseLog` and `AuditLogger` entries (FR-001 to FR-008, FR-067, FR-069)
- [X] T028 [US1] Create `apps/legal_hold/lib/Controller/CasesController.php` with the OCS routes `GET /cases`, `POST /cases` (`#[AuthorizedAdminSetting(settings: Settings\Admin::class)]`), `GET /cases/{caseId}` (returns the caller's role and capabilities), `PUT /cases/{caseId}` and `GET /cases/{caseId}/log` of contracts/rest-api.md "Cases"
- [X] T029 [US1] Create `apps/legal_hold/lib/Controller/MembersController.php` with `GET`, `POST` and `DELETE /cases/{caseId}/members[/{userId}]`; responses mark members whose account is disabled or gone as inactive (edge case "Case member's guest account is disabled or deleted")
- [X] T030 [P] [US1] Create the Pinia store `apps/legal_hold/src/store/cases.ts` (cases, current case with role and capabilities, members, log pages) and make T026 pass
- [X] T031 [US1] Create `apps/legal_hold/src/views/CaseList.vue` and `apps/legal_hold/src/components/NewCaseDialog.vue` (name, matter number, description, default hold type; shown only to eDiscovery managers) and add the route to `apps/legal_hold/src/router.ts`
- [X] T032 [US1] Create `apps/legal_hold/src/views/CaseDetail.vue` (details, edit, tab navigation for later stories) and `apps/legal_hold/src/components/TeamPanel.vue` (owner, members, inactive marker, add and remove shown only with the `manageMembers` capability the server reported)
- [X] T033 [P] [US1] Create `apps/legal_hold/src/views/CaseLog.vue` (paged, newest first, plain-text rendering of subject and details)
- [X] T034 [US1] Extend `apps/legal_hold/lib/ResponseDefinitions.php` for this story, generate `apps/legal_hold/openapi.json` and update the root `openapi.json`, run `build/autoloaderchecker.sh`, and make T023 to T025 pass with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests`

**Checkpoint**: US1 is functional and testable on its own (delivery slice 1).

---

## Phase 4: User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

**Goal**: Adding an account as custodian puts it on hold at once; everything deleted, overwritten or expired in its home storage is kept as a preserved copy until the last hold is released.

**Independent Test**: Add an account as custodian, then delete a file, overwrite another, empty *Deleted files* and let trash and version expiry run. Every earlier state still exists under `files_legalhold/` with a `legal_hold_preserved` row, and the custodian's listings and storage usage are unchanged (quickstart.md scenario 2; opening the copies in the viewer needs US5).

### Tests for User Story 2 ⚠️

- [X] T035 [P] [US2] Write `apps/files_trashbin/tests/Events/BeforeTrashExpiredEventTest.php`: `Trashbin::expire()` dispatches the event once per user and run; `skip()` leaves out `deleteExpiredFiles()` but not the space-driven `deleteFiles()` (contracts/occ-commands.md "Events added to other bundled apps")
- [X] T036 [P] [US2] Write `apps/files_versions/tests/Events/BeforeVersionsExpiredEventTest.php`: dispatched from `Storage::expireOlderThanMaxForUser()` and before the interval-based part of `Storage::expire()`; `skip()` leaves the quota branch active
- [X] T037 [P] [US2] Write `apps/legal_hold/tests/Service/HoldRegistryTest.php` (`#[Group('DB')]`): held exactly while a row with data-model.md `Custodian.released_at` null exists; a hold placed after a negative answer in the same process is seen by the next call (rule 3, FR-016); release from one of two cases keeps the account held (FR-015); a positive answer is memoised
- [X] T038 [P] [US2] Write `apps/legal_hold/tests/Service/CustodianServiceTest.php`: add creates one active row and the hold is in force on return; second active row for the same case and account refused; disabled accounts allowed, unknown ones refused; owner or member of the same case refused and the reverse (FR-011); refused while server-side encryption is enabled (R3.5); remove sets `Custodian.released_at` only for this case; picker matches display name, email and user ID, includes disabled accounts and flags instance administrators (FR-012)
- [X] T039 [P] [US2] Write `apps/legal_hold/tests/Storage/PreservationWrapperTest.php` (`#[Group('DB')]`, real file system setup through the public file API): for a held account, delete, overwrite, empty trash, single trash delete, trash expiry, version expiry, quota-driven cleanup, move to another storage, folder delete and delete by a share recipient each leave the earlier content under `files_legalhold/` with a `legal_hold_preserved` row carrying the right data-model.md `Preserved copy.reason`; file IDs are kept on moves; nothing happens for an unheld account; a hold placed after the storage was mounted is honoured by the next operation; folder sizes of `files/` and `files_trashbin/` equal those of an unheld control account; writes, renames and deletes under `files_legalhold/` from outside the wrapper are refused (FR-017 to FR-024, SC-001)
- [X] T040 [P] [US2] Write `apps/legal_hold/tests/Storage/PreservationFailureTest.php`: when the move or copy into `files_legalhold/` fails, the delete or overwrite fails, the content is still there and an alert is raised for the case teams concerned and instance administrators (FR-022)
- [X] T041 [P] [US2] Write `apps/legal_hold/tests/Storage/WrapperCoverageTest.php`: every public method of `OCP\Files\Storage\IStorage` is listed in the wrapper as either guarded or pass-through, so a new storage method fails the test (plan.md Risks); and the overwrite path skips its own copy only when `files_versions/<path>.v<mtime>` exists, failing if the versions app changes that naming (R3.3)
- [X] T042 [P] [US2] Write `apps/legal_hold/tests/BackgroundJob/PurgePreservedJobTest.php` and `apps/legal_hold/tests/BackgroundJob/IndexPreservedJobTest.php`: purge removes copies and rows only for accounts that are not held when the batch runs, keeps them after add-remove-add, and writes an audit entry (FR-025, rule 7); index adds one row per file of a preserved folder and fills data-model.md `Preserved copy.sha256`
- [X] T043 [P] [US2] Write `apps/legal_hold/tests/Listener/ListenersTest.php`: the expiry listeners call `skip()` only for held accounts; `BeforeUserDeletedEvent` for a held account throws a `HintException` telling the administrator to have the hold released, and passes for an unheld one (FR-019, FR-026)

### Implementation for User Story 2

- [X] T044 [P] [US2] Create `apps/files_trashbin/lib/Events/BeforeTrashExpiredEvent.php` (`getUser()`, `skip()`, `isSkipped()`), dispatch it in `Trashbin::expire()` in `apps/files_trashbin/lib/Trashbin.php` before `deleteExpiredFiles()`, regenerate `apps/files_trashbin/composer/` with `build/autoloaderchecker.sh`, and make T035 pass (R3.1; own pull request, slice 0)
- [X] T045 [P] [US2] Create `apps/files_versions/lib/Events/BeforeVersionsExpiredEvent.php`, dispatch it in `apps/files_versions/lib/Storage.php` at the two places named in R3.1, regenerate `apps/files_versions/composer/`, and make T036 pass (own pull request, slice 0)
- [X] T046 [US2] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261226110000.php` with `legal_hold_custodians` and `legal_hold_preserved` and their indexes, columns exactly as data-model.md `Custodian.id`, `Custodian.case_id`, `Custodian.user_id`, `Custodian.hold_type`, `Custodian.added_by`, `Custodian.added_at`, `Custodian.released_at`, `Custodian.notice_sent_at`, `Custodian.last_notice_at`, `Custodian.notice_email_state`, `Custodian.acknowledged_at`, `Custodian.was_notified`; `Preserved copy.id`, `Preserved copy.user_id`, `Preserved copy.original_file_id`, `Preserved copy.preserved_file_id`, `Preserved copy.parent_id`, `Preserved copy.is_folder`, `Preserved copy.path`, `Preserved copy.reason`, `Preserved copy.size`, `Preserved copy.sha256`, `Preserved copy.preserved_at`
- [X] T047 [P] [US2] Create `apps/legal_hold/lib/Db/Custodian.php` and `apps/legal_hold/lib/Db/CustodianMapper.php` (active row by case and user, list by case including released, active by user, release all of a case, count of open cases per account) using the `HoldType` enum for data-model.md `Custodian.hold_type`
- [X] T048 [P] [US2] Create `apps/legal_hold/lib/Db/PreservedCopy.php`, `apps/legal_hold/lib/Db/PreservationReason.php` (values of data-model.md `Preserved copy.reason`) and `apps/legal_hold/lib/Db/PreservedCopyMapper.php` (insert, set hash, find by account and original file ID, find unhashed, accounts with rows, delete by account); no other update path (data-model.md "Preserved copy" rules)
- [X] T049 [US2] Create `apps/legal_hold/lib/Service/HoldRegistry.php` with `isHeld(string $uid)` as the single indexed query of R3.2, memoising positive answers only, plus `heldAccounts()`; make T037 pass
- [X] T050 [US2] Create `apps/legal_hold/lib/Service/CustodianService.php` with search (picker over `IUserManager::searchDisplayName()`, `search()` and `getByEmail()`), add, setHoldType, remove and list; `CaseAccess::require()` first; add runs in a committed transaction and enforces the rules of data-model.md "Custodian" (`Custodian.case_id` with `Custodian.user_id` and `Custodian.released_at`, default of `Custodian.hold_type` from `Case.default_hold_type`, FR-011, R3.5); log and audit entries including "hold placed" and "hold released" when the account's held state changes (FR-012 to FR-016, FR-069); make T038 pass
- [X] T051 [US2] Extend `CaseService::addMember()` in `apps/legal_hold/lib/Service/CaseService.php` to refuse an account that is an active custodian of the same case, with a case in `apps/legal_hold/tests/Service/CaseServiceTest.php` (FR-011)
- [X] T052 [US2] Create `apps/legal_hold/lib/Storage/PreservedStore.php`: allocates the target `files_legalhold/<yyyy>/<mm>/<row id>/<original name>` (data-model.md "Files outside the database"), moves or copies into it inside the same storage, updates the file cache with `getUpdater()->renameFromStorage()`, inserts the row with data-model.md `Preserved copy.user_id`, `Preserved copy.original_file_id`, `Preserved copy.preserved_file_id`, `Preserved copy.is_folder`, `Preserved copy.path`, `Preserved copy.reason`, `Preserved copy.size`, `Preserved copy.preserved_at`, queues `IndexPreservedJob`, and offers the purge of one account's directory and rows
- [X] T053 [US2] Create `apps/legal_hold/lib/Storage/PreservationWrapper.php` extending `OC\Files\Storage\Wrapper\Wrapper` with the four behaviours of the R3 table (delete becomes move; write to an existing file copies first unless R3.3 applies; overwriting targets of rename and copy operations; `files_legalhold/` refused to everyone but the wrapper and the purge), consulting `HoldRegistry::isHeld()` at the moment of each destructive operation and never on reads or trash moves; on failure return failure for the original operation; make T039 and T041 pass (rules 2 and 3)
- [X] T054 [US2] Register the wrapper for `IHomeStorage` storages through `BeforeFileSystemSetupEvent::addStorageWrapper()` in `apps/legal_hold/lib/AppInfo/Application.php` with a priority that places it inside the trash bin wrapper (R3, rule 2)
- [X] T055 [US2] Create `apps/legal_hold/lib/Notification/Notifier.php` with the subject "preservation failed" (case name only for team members; no file content), register it in `apps/legal_hold/lib/AppInfo/Application.php`, and raise it from `PreservationWrapper` to the owners and members of the open cases holding the account and to instance administrators; make T040 pass (FR-022)
- [X] T056 [P] [US2] Create `apps/legal_hold/lib/BackgroundJob/IndexPreservedJob.php` (queued; per-file rows with data-model.md `Preserved copy.parent_id` for preserved folders, SHA-256 into `Preserved copy.sha256`) (R3.4)
- [X] T057 [P] [US2] Create `apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php` (nightly, time-insensitive `TimedJob`; re-check `isHeld()` immediately before each batch; audit entry) and register it in `apps/legal_hold/appinfo/info.xml`; make T042 pass (R3.6)
- [X] T058 [P] [US2] Create `apps/legal_hold/lib/Listener/TrashExpiryListener.php`, `apps/legal_hold/lib/Listener/VersionsExpiryListener.php` and `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php`, register them in `apps/legal_hold/lib/AppInfo/Application.php`, and make T043 pass (R3.1, R3.7)
- [X] T059 [P] [US2] Create `apps/legal_hold/lib/SetupChecks/EncryptionIncompatible.php` and register it in `apps/legal_hold/lib/AppInfo/Application.php` (R3.5)
- [X] T060 [P] [US2] Create `apps/legal_hold/lib/Service/PreservationInfo.php` with `isHeld()` and `hasPreservedCopies()` as in contracts/occ-commands.md "Service for other apps", not exposed over HTTP or DAV (FR-027, R4)
- [X] T061 [US2] Create `apps/legal_hold/lib/Controller/CustodiansController.php` with `GET /cases/{caseId}/custodian-search` (term length, result cap and `#[UserRateLimit]` of contracts/rest-api.md), `GET`, `POST`, `PUT` and `DELETE /cases/{caseId}/custodians[/{custodianId}]`; append the routes to `apps/legal_hold/tests/Access/AccessMatrixTest.php`
- [X] T062 [US2] Create `apps/legal_hold/src/views/Custodians.vue`, `apps/legal_hold/src/components/CustodianPicker.vue` (warns when the chosen account is an instance administrator, edge case "Custodian is an instance administrator") and `apps/legal_hold/src/store/custodians.ts` with `apps/legal_hold/src/store/custodians.spec.ts`; add the tab to `apps/legal_hold/src/views/CaseDetail.vue`
- [ ] T063 [US2] Run `apps/legal_hold/tests/Storage/` against object-store primary storage with the configuration of `.github/workflows/phpunit-object-store-primary.yml` and fix cache-size or file-ID differences found (plan.md Risks)
- [X] T064 [US2] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, run `build/autoloaderchecker.sh`, and run the suites of `apps/legal_hold/tests`, `apps/files_trashbin/tests` and `apps/files_versions/tests`

**Checkpoint**: US1 and US2 work; a hold preserves data (delivery slices 0 and 2).

---

## Phase 5: User Story 3 - Notify custodians or keep the hold silent (Priority: P2)

**Goal**: A notified custodian gets the notice at once by notification and email and acknowledges it explicitly; a silently held custodian can find no trace of the hold.

**Independent Test**: Add one custodian with a notified and one with a silent hold. The first receives the notice and can acknowledge it; the second sees no difference in any screen, client, notification, email or activity record (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T065 [P] [US3] Write `apps/legal_hold/tests/Service/NoticeServiceTest.php`: a notified add sends notification and email in the same call and sets data-model.md `Custodian.notice_sent_at`, `Custodian.last_notice_at`, `Custodian.notice_email_state` and `Custodian.was_notified`; no address and send failure are recorded as the matching `Custodian.notice_email_state` and the notification still exists; a silent add sends nothing; markup, links and script in case name, matter number or notice text arrive as literal text in both channels (FR-033); a notice for case B contains nothing of case A (FR-032); silent to notified sends at once; notified to silent marks the notification processed and reports `alreadyNotified` (FR-034)
- [X] T066 [P] [US3] Write `apps/legal_hold/tests/Controller/NoticesControllerTest.php`: `GET` never changes data-model.md `Custodian.acknowledged_at`; only the custodian themselves can open or acknowledge; any other user, an unknown ID, a released custodian and a silent hold get the same 404; acknowledgement is a CSRF-protected `POST`, is logged in the case log and is idempotent (FR-029)
- [X] T067 [P] [US3] Write `apps/legal_hold/tests/BackgroundJob/SendRemindersJobTest.php`: unacknowledged reminded after data-model.md `App configuration.reminder_unacknowledged_days`, acknowledged after `App configuration.reminder_acknowledged_days`; none for silent, released or closed-case custodians; failed emails are retried; each reminder is logged (FR-030, FR-031)
- [X] T068 [P] [US3] Write `apps/legal_hold/tests/Silence/SilentHoldDiffTest.php` (`#[Group('DB')]`): for a silently held account and an unheld control account with the same files and the same deletions, compare WebDAV `PROPFIND` with all properties on the files root, OCS capabilities, quota, trash listing, versions listing, notifications and activity, and the app's navigation entry; assert no difference (FR-035, SC-005, R7)

### Implementation for User Story 3

- [X] T069 [US3] Create `apps/legal_hold/lib/Service/NoticeService.php`: builds the notice from data-model.md `App configuration.notice_template`, `Case.name`, `Case.matter_number` and `Case.notice_text` of its own case only; sends the notification and the plain-text email (`IMailer`, plain-text methods of `IEMailTemplate`); writes the notice fields of data-model.md "Custodian"; send, remind, withdraw (`IManager::markProcessed()`), acknowledge; logs notices sent, reminded and acknowledged (R8); make T065 pass
- [X] T070 [US3] Add the hold-notice and reminder subjects to `apps/legal_hold/lib/Notification/Notifier.php` with plain subject and message and a link to `/apps/legal_hold/notices/{id}`
- [X] T071 [US3] Call `NoticeService` from `add()` and `setHoldType()` in `apps/legal_hold/lib/Service/CustodianService.php` after the hold is committed, and from `remove()` to withdraw a pending notification; return the notice state and `alreadyNotified` through `apps/legal_hold/lib/Controller/CustodiansController.php` (FR-028, FR-034)
- [X] T072 [US3] Create `apps/legal_hold/lib/Controller/NoticesController.php` (`GET /notices/{custodianId}` page, `POST /notices/{custodianId}/acknowledge`) with `apps/legal_hold/templates/notice.php`, `apps/legal_hold/src/notice.ts` and `apps/legal_hold/src/views/Notice.vue` rendering every value by text interpolation; make T066 pass
- [X] T073 [P] [US3] Create `apps/legal_hold/lib/BackgroundJob/SendRemindersJob.php` (daily `TimedJob`) and register it in `apps/legal_hold/appinfo/info.xml`; make T067 pass
- [X] T074 [US3] Show hold type, notice time, email state ("no email could be sent"), acknowledgement time, the hold-type switch and the "already informed" warning in `apps/legal_hold/src/views/Custodians.vue`
- [X] T075 [US3] Make T068 pass; fix any difference it finds in the component that causes it; then regenerate `apps/legal_hold/openapi.json` and the root `openapi.json` and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 to US3 work (delivery slice 3).

---

## Phase 6: User Story 4 - Search across custodians (Priority: P2)

**Goal**: A case team member searches all or selected custodians in files, calendars and contacts and gets a stored result set grouped by custodian.

**Independent Test**: With two custodians on a case, run a search with a date range and a term; the result set lists matching items of exactly those custodians with their properties at search time (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T076 [P] [US4] Write `apps/legal_hold/tests/Access/ItemReferenceTest.php`: parse and format round trip for the three examples of contracts/item-reference.md; native IDs containing `:` and `%` are encoded; unknown characters, empty parts, a third colon, over-long parts and upper-case providers are rejected without calling any provider (R5)
- [X] T077 [P] [US4] Write `apps/legal_hold/tests/Service/SearchFilterTest.php`: the example of contracts/rest-api.md "Filter" becomes the expected `ISearchOperator` tree; `like` values are escaped; the limits of data-model.md `Search.filter` (depth, comparison count, searchable properties, value type) and the value length of the contract are enforced; a field unknown to one selected source is reported for that source only
- [X] T078 [P] [US4] Write `apps/legal_hold/tests/Service/SearchServiceTest.php`: create validates data-model.md `Search.scope_users` against the active custodians of the case (one foreign user ID refuses the whole request) and `Search.sources` against registered providers; re-run raises `Search.generation`; delete removes rows of all generations and nothing else
- [X] T079 [P] [US4] Write `apps/legal_hold/tests/BackgroundJob/RunSearchJobTest.php` with fake providers: only accounts that are active custodians when the job runs are searched, also when one was released after creation (FR-038); pages of 500, resume from data-model.md `Search.progress` after the time box; `AccountUnavailableException`, `SearchTruncatedException` and other errors set data-model.md `Per-custodian completeness.state` and `Per-custodian completeness.reason` for that custodian only; data-model.md `Result row.preserved` is false for items outside the custodian's home storage (FR-041); the old generation is removed when the new one completes; the job stops when the case is no longer open
- [X] T080 [P] [US4] Write `apps/legal_hold/src/services/itemReference.spec.ts`: encode and decode match the PHP rules, and the URL path segment is percent-encoded once more

### Implementation for User Story 4

- [X] T081 [US4] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261226120000.php` with `legal_hold_searches`, `legal_hold_search_cust` and `legal_hold_results` and their indexes, columns exactly as data-model.md `Search.id`, `Search.case_id`, `Search.name`, `Search.scope_all`, `Search.scope_users`, `Search.sources`, `Search.filter`, `Search.status`, `Search.generation`, `Search.progress`, `Search.created_by`, `Search.created_at`, `Search.started_at`, `Search.finished_at`; `Per-custodian completeness.id`, `Per-custodian completeness.search_id`, `Per-custodian completeness.generation`, `Per-custodian completeness.user_id`, `Per-custodian completeness.source`, `Per-custodian completeness.state`, `Per-custodian completeness.reason`, `Per-custodian completeness.item_count`; `Result row.id`, `Result row.search_id`, `Result row.case_id`, `Result row.generation`, `Result row.user_id`, `Result row.source`, `Result row.item_ref`, `Result row.title`, `Result row.properties`, `Result row.preserved`
- [X] T082 [P] [US4] Create `apps/legal_hold/lib/Db/Search.php`, `apps/legal_hold/lib/Db/SearchStatus.php` (values of data-model.md `Search.status`) and `apps/legal_hold/lib/Db/SearchMapper.php`
- [X] T083 [P] [US4] Create `apps/legal_hold/lib/Db/SearchCustodian.php` and `apps/legal_hold/lib/Db/SearchCustodianMapper.php` (states of data-model.md `Per-custodian completeness.state`)
- [X] T084 [P] [US4] Create `apps/legal_hold/lib/Db/ResultRow.php` and `apps/legal_hold/lib/Db/ResultRowMapper.php` (batch insert, cursor paging by search, generation and custodian, delete by generation, by search, by case and custodian, by case)
- [X] T085 [P] [US4] Create `apps/legal_hold/lib/Access/ItemReference.php` (value object with `parse()`, `format()` and `fromNative()` implementing the pattern of R5) and make T076 pass
- [X] T086 [P] [US4] Create `apps/legal_hold/lib/Service/SearchFilter.php` (validation against `getProperties()` and conversion to `ISearchOperator`) and make T077 pass (R9)
- [X] T087 [US4] Create `apps/legal_hold/lib/Service/SearchService.php` with sources (providers of `NCU\Search\IAccountScopedSearchProviderRegistry` with their properties), create, get with completeness, results, rerun and delete; `CaseAccess::require()` first; queues `RunSearchJob`; logs searches run, re-run and deleted; make T078 pass
- [X] T088 [US4] Create `apps/legal_hold/lib/BackgroundJob/RunSearchJob.php` (queued, time-boxed, self-re-queueing, one custodian at a time, case-open and still-custodian check before each batch) as in R9; store `title` and `properties` per data-model.md `Result row.title` and `Result row.properties`; make T079 pass
- [X] T089 [US4] Extend `CustodianService::remove()` in `apps/legal_hold/lib/Service/CustodianService.php` to delete that custodian's result rows of the case, with a case in `apps/legal_hold/tests/Service/CustodianServiceTest.php` (FR-065)
- [X] T090 [US4] Create `apps/legal_hold/lib/Controller/SearchesController.php` with the seven routes of contracts/rest-api.md "Search and result sets" (result page limit as given there) and append them to `apps/legal_hold/tests/Access/AccessMatrixTest.php`
- [X] T091 [P] [US4] Create `apps/legal_hold/src/services/itemReference.ts` and make T080 pass
- [X] T092 [US4] Create `apps/legal_hold/src/views/Search.vue` with `apps/legal_hold/src/components/FilterBuilder.vue` (scope all or selected custodians, sources labelled "Files", "Calendars", "Contacts", filter built from the properties the server reports) and `apps/legal_hold/src/store/searches.ts`
- [X] T093 [US4] Create `apps/legal_hold/src/views/ResultSet.vue` (grouped by custodian, incomplete marker with reason, "not covered by preservation" marker, re-run, delete, row selection, link to the item reference) and add both views to `apps/legal_hold/src/router.ts` and `apps/legal_hold/src/views/CaseDetail.vue`
- [X] T094 [US4] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 to US4 work.

---

## Phase 7: User Story 5 - Review items in place (Priority: P2)

**Goal**: A case team member opens an item by reference in its current state, tags it and downloads the original. A reference is honoured only for current custodians of the case.

**Independent Test**: Open an item of a case custodian by reference, tag it and download it. A reference naming an account that is not a custodian of the case is refused exactly like an unknown one (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T095 [P] [US5] Write `apps/legal_hold/tests/Access/ItemAccessTest.php`: the six conditions of contracts/item-reference.md "Resolution" in order; steps 1 to 4 fail without any provider call; non-team administrator refused (FR-008); closed case refused; account that is custodian only of another case refused; item not visible to the named account refused; a file in that account's trash or `files_legalhold/` resolves with `deleted` set; a preserved-copy ID of another account does not resolve; every failure raises the same exception and writes `item_refused` with the reference truncated; resolution never reads `legal_hold_results` (FR-044 to FR-046)
- [X] T096 [P] [US5] Write `apps/legal_hold/tests/Access/ItemPathsTest.php` (`#[Group('DB')]`): view, preview, download and tag, each called as owner and as member with `files:<non-custodian>:<existing file id>`, return the same status and body as for a non-existing file ID and leave one `item_refused` entry each (SC-004); later stories append export request and export build
- [X] T097 [P] [US5] Write `apps/legal_hold/tests/Service/ReviewServiceTest.php`: built-in tags exist for a new case and cannot be deleted; custom tag name rules of data-model.md `Review tag definition.name`; tags set in one case are not returned in another (FR-048); setting a tag requires a successful resolve; set and remove are logged
- [X] T098 [P] [US5] Write `apps/legal_hold/tests/Controller/ItemsControllerTest.php`: details carry properties, versions, share status, `deleted`, `preserved` and this case's tags; download is an attachment with `application/octet-stream` and `nosniff`; preview is server-rendered or 404; after view, preview and download the item's mtime, etag and version list are unchanged and the custodian has no new activity or notification (FR-036, FR-049); `item_opened` and `item_downloaded` are logged

### Implementation for User Story 5

- [X] T099 [US5] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261226130000.php` with `legal_hold_tags` and `legal_hold_item_tags` and their indexes, columns exactly as data-model.md `Review tag definition.id`, `Review tag definition.case_id`, `Review tag definition.name`, `Review tag definition.builtin`; `Review tag assignment.id`, `Review tag assignment.case_id`, `Review tag assignment.tag_id`, `Review tag assignment.item_ref`, `Review tag assignment.user_id`, `Review tag assignment.set_by`, `Review tag assignment.set_at`
- [X] T100 [P] [US5] Create `apps/legal_hold/lib/Db/Tag.php`, `apps/legal_hold/lib/Db/TagMapper.php`, `apps/legal_hold/lib/Db/ItemTag.php` and `apps/legal_hold/lib/Db/ItemTagMapper.php`; every query takes the case ID (data-model.md "Review tag assignment" rules)
- [X] T101 [US5] Add lookups to `apps/legal_hold/lib/Storage/PreservedStore.php`: find a file ID inside one account's home storage under `files_trashbin/` or `files_legalhold/` or through data-model.md `Preserved copy.original_file_id`, list preserved earlier contents of a file, and open a read stream, all scoped to the given account
- [X] T102 [US5] Create `apps/legal_hold/lib/Access/ItemNotFoundException.php`, `apps/legal_hold/lib/Access/ItemAction.php`, `apps/legal_hold/lib/Access/ResolvedItem.php` (state fields of contracts/item-reference.md) and `apps/legal_hold/lib/Access/ItemAccess.php` with `resolve(LegalCase $case, IUser $actor, string $reference, ItemAction $action): ResolvedItem` as in R6; map the exception to the uniform 404 in `apps/legal_hold/lib/Middleware/RefusalMiddleware.php`; make T095 pass (rule 1, rule 6)
- [X] T103 [US5] Create `apps/legal_hold/lib/Service/ReviewService.php` (tag definitions, set and remove through `ItemAccess::resolve()`, tags for a list of references, `Review tag assignment.user_id` taken from the reference) and create the built-in tags in `CaseService::create()` in `apps/legal_hold/lib/Service/CaseService.php`; make T097 pass
- [X] T104 [US5] Create `apps/legal_hold/lib/Controller/ItemsController.php` with details, preview (`OCP\IPreview`) and download (`version` parameter covering live versions and preserved earlier contents) of contracts/rest-api.md "Items", each calling `CaseAccess::require()` then `ItemAccess::resolve()` before anything else; make T098 pass
- [X] T105 [US5] Create `apps/legal_hold/lib/Controller/TagsController.php` with the tag routes of contracts/rest-api.md "Items", add `tags` to the result rows returned by `apps/legal_hold/lib/Controller/SearchesController.php`, and append the item and tag routes to `apps/legal_hold/tests/Access/AccessMatrixTest.php`; make T096 pass
- [X] T106 [US5] Add the viewer page route `/apps/legal_hold/cases/{caseId}/items/{itemRef}` with a `.+` requirement to `apps/legal_hold/lib/Controller/PageController.php`, authorised like the item details route (FR-043)
- [X] T107 [US5] Extend `CustodianService::remove()` in `apps/legal_hold/lib/Service/CustodianService.php` to delete that custodian's review tags of the case, with a case in `apps/legal_hold/tests/Service/CustodianServiceTest.php` (FR-065)
- [X] T108 [US5] Create `apps/legal_hold/src/views/ItemViewer.vue` (reference shown, server-rendered preview only, all properties, versions, share status, deleted and not-preserved markers, download) with `apps/legal_hold/src/components/TagPicker.vue` and `apps/legal_hold/src/store/items.ts`; add the route to `apps/legal_hold/src/router.ts` and tag display and filter to `apps/legal_hold/src/views/ResultSet.vue`
- [X] T109 [US5] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 to US5 work (delivery slice 4 with US4).

---

## Phase 8: User Story 6 - Export with a load file (Priority: P3)

**Goal**: The case team exports the items of a result set, optionally filtered by tag, or a list of references, as an archive with originals, load file and case log, downloadable for a limited time.

**Independent Test**: Tag three items *Responsive*, export them, and check that the archive holds the three originals in per-custodian folders, a load file whose checksums match, and the case log (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T110 [P] [US6] Write `apps/legal_hold/tests/Export/EntryNamerTest.php`: `../`, absolute paths, backslashes, control characters, empty and dot segments, over-long segments and hostile user IDs always give an entry inside the custodian's folder; duplicates get ` (2)`, ` (3)` before the extension; calendar and contact entries follow contracts/export-archive.md (FR-053)
- [X] T111 [P] [US6] Write `apps/legal_hold/tests/Export/CsvWriterTest.php`: BOM, quoting, doubled quotes and CRLF of contracts/export-archive.md; fields beginning with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe
- [X] T112 [P] [US6] Write `apps/legal_hold/tests/Export/ArchiveBuilderTest.php`: for an archive built from files, a trashed file, a preserved copy, a calendar item and a contact, every `sha256` and `size` in `loadfile.csv` equals the entry at `archive_path`; columns and their order match the contract; `caselog.csv` and `report.csv` are present (FR-051, SC-009)
- [X] T113 [P] [US6] Write `apps/legal_hold/tests/Service/ExportServiceTest.php` and `apps/legal_hold/tests/Controller/ExportsControllerTest.php`: the limit of data-model.md `Export.requested_count` is accepted at the limit and refused one above; result-set export with data-model.md `Export.tag_filter`; download only for status ready, before data-model.md `Export.expires_at`, and only for someone on the team at download time (US6 scenario 6); attachment and `nosniff` headers; `export_downloaded` logged
- [X] T114 [P] [US6] Write `apps/legal_hold/tests/BackgroundJob/BuildExportJobTest.php` and `apps/legal_hold/tests/BackgroundJob/ExpireExportsJobTest.php`: each reference is resolved at build time with the creator's current role; malformed references are reported as `malformed`, every other failure with the single text of contracts/export-archive.md; a creator who left the team fails the export; a build error or a case closed during the build leaves no archive and sets data-model.md `Export.status` and `Export.failure_reason`; expiry removes archive, request list and report and sets status expired (FR-052, FR-054)

### Implementation for User Story 6

- [X] T115 [US6] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261226140000.php` with `legal_hold_exports` and its indexes, columns exactly as data-model.md `Export.id`, `Export.case_id`, `Export.name`, `Export.source_type`, `Export.search_id`, `Export.tag_filter`, `Export.requested_count`, `Export.item_count`, `Export.skipped_count`, `Export.size`, `Export.status`, `Export.failure_reason`, `Export.created_by`, `Export.created_at`, `Export.finished_at`, `Export.expires_at`
- [X] T116 [P] [US6] Create `apps/legal_hold/lib/Db/Export.php`, `apps/legal_hold/lib/Db/ExportStatus.php` (values of data-model.md `Export.status`) and `apps/legal_hold/lib/Db/ExportMapper.php` (by case, expired and ready, in progress by case, delete by case)
- [X] T117 [P] [US6] Create `apps/legal_hold/lib/Export/EntryNamer.php` and make T110 pass
- [X] T118 [P] [US6] Create `apps/legal_hold/lib/Export/CsvWriter.php` and make T111 pass
- [X] T119 [US6] Create `apps/legal_hold/lib/Export/ArchiveBuilder.php`: ZIP64 through the vendored ZipStreamer to a temporary file, hashing the bytes while they are written, `loadfile.csv`, `caselog.csv` (from `CaseLog`) and `report.csv` as in contracts/export-archive.md; make T112 pass (R10)
- [X] T120 [US6] Create `apps/legal_hold/lib/Service/ExportService.php`: create from a result set with tag filter or from a reference list (count and length checks only), request list stored as `exports/<caseId>/<exportId>.refs` in app data, report and archive access, removal; `CaseAccess::require()` first; logs exports created and downloaded and writes the audit entry; `Export.expires_at` from data-model.md `App configuration.export_retention_days` at build time
- [X] T121 [US6] Create `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php`: loads the creator, checks the case is open, resolves every reference through `ItemAccess::resolve()` with the export action, streams through `ArchiveBuilder`, writes `<exportId>.report.json`, moves the finished archive into app data and deletes partial output on failure or cancellation; append "export request" and "export build" to `apps/legal_hold/tests/Access/ItemPathsTest.php`; make T114 pass
- [X] T122 [P] [US6] Create `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php` (daily) and register it in `apps/legal_hold/appinfo/info.xml`
- [X] T123 [US6] Create `apps/legal_hold/lib/Controller/ExportsController.php` with list, create, get, report and the download page route of contracts/rest-api.md "Exports"; append the routes to `apps/legal_hold/tests/Access/AccessMatrixTest.php`; make T113 pass
- [X] T124 [US6] Create `apps/legal_hold/src/views/Exports.vue` (status, counts, expiry, report, download), `apps/legal_hold/src/components/ExportDialog.vue` (from result set with tag filter, from ticked rows, from a pasted list with a client-side line count) and `apps/legal_hold/src/store/exports.ts`; add **Export** actions to `apps/legal_hold/src/views/ResultSet.vue`
- [X] T125 [US6] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 to US6 work (delivery slice 5).

---

## Phase 9: User Story 7 - Deliver exports to a review platform (Priority: P3)

**Goal**: The case team configures a destination (WebDAV, S3-compatible, Relativity), tests it and delivers an export; internal addresses are reachable only for hosts the instance administrator approved.

**Independent Test**: Set up a WebDAV destination, test it, deliver an export and confirm the archive arrives intact and the delivery status is shown on the export (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [X] T126 [P] [US7] Write `apps/legal_hold/tests/Destination/EndpointGuardTest.php`: refused are loopback, private, link-local, CGNAT, unique-local, multicast and reserved addresses in IPv4 and IPv6 forms, decimal and hexadecimal host forms, the instance's own host and addresses, a DNS answer with one private address among public ones, `http` for non-approved hosts, and URLs with credentials; results are the same with `allow_local_remote_servers` off and on; an on-premises destination passes only while its `host:port` is in data-model.md `App configuration.onprem_hosts` at that moment (FR-058, FR-059, SC-011)
- [X] T127 [P] [US7] Write `apps/legal_hold/tests/Destination/GuardedHttpTest.php`: redirects are followed by hand, at most three, each target re-checked, and a redirect to each address class of T126 fails without a request being sent to it; credentials are not sent to another origin; the connection is pinned to the validated addresses; `allow_local_address` is never set; the response is cut to the size of data-model.md `Delivery.last_response` and the destination's secrets are replaced (FR-060, rules 4 and 5)
- [X] T128 [P] [US7] Write `apps/legal_hold/tests/Destination/TransportsTest.php`: WebDAV `PUT` and `PROPFIND` depth 0 with basic authentication; S3 sends only presigned requests through `GuardedHttp`, performs no network I/O through the SDK and reports a region redirect as a failure naming the region; Relativity sends a bearer token to the configured origin only (R11)
- [X] T129 [P] [US7] Write `apps/legal_hold/tests/Controller/DestinationsControllerTest.php`: no response, log entry or error contains credentials, only `hasCredentials`; changing data-model.md `Destination.endpoint` or `Destination.type` without credentials is refused (FR-057); data-model.md `Destination.on_premises` is accepted only for an approved host; guard refusals name the rule and not the resolved address; test connection returns status code and truncated text and is limited to 5 per minute per user and destination (FR-056, FR-061)
- [X] T130 [P] [US7] Write `apps/legal_hold/tests/BackgroundJob/DeliverExportJobTest.php`: success sets delivered; failure re-schedules at 1, 5, 15 and 60 minutes and then every 3 hours and ends as failed 24 hours after data-model.md `Delivery.first_attempt_at`; the guard runs on every attempt, so a host removed from the approved list fails the next attempt; attempts stop when the case is closed; a failed delivery started again creates a new row (FR-062)
- [X] T131 [P] [US7] Write `apps/legal_hold/tests/Controller/AdminControllerTest.php` for the approved hosts: readable and writable by instance administrators only, 403 for a delegated eDiscovery manager; entries normalised per data-model.md `App configuration.onprem_hosts`; wildcards refused; every change audited (FR-059, FR-069, FR-073)

### Implementation for User Story 7

- [X] T132 [US7] Create migration `apps/legal_hold/lib/Migration/Version1000Date20261226150000.php` with `legal_hold_destinations` and `legal_hold_deliveries` and their indexes, columns exactly as data-model.md `Destination.id`, `Destination.case_id`, `Destination.type`, `Destination.name`, `Destination.endpoint`, `Destination.options`, `Destination.credentials`, `Destination.on_premises`, `Destination.created_by`, `Destination.created_at`, `Destination.updated_at`; `Delivery.id`, `Delivery.case_id`, `Delivery.export_id`, `Delivery.destination_id`, `Delivery.status`, `Delivery.attempts`, `Delivery.first_attempt_at`, `Delivery.last_attempt_at`, `Delivery.next_attempt_at`, `Delivery.last_status_code`, `Delivery.last_response`, `Delivery.started_by`, `Delivery.created_at`
- [X] T133 [P] [US7] Create `apps/legal_hold/lib/Db/Destination.php`, `apps/legal_hold/lib/Db/DestinationType.php` (values of data-model.md `Destination.type`) and `apps/legal_hold/lib/Db/DestinationMapper.php`; the entity never serialises `Destination.credentials`
- [X] T134 [P] [US7] Create `apps/legal_hold/lib/Db/Delivery.php`, `apps/legal_hold/lib/Db/DeliveryStatus.php` (values of data-model.md `Delivery.status`) and `apps/legal_hold/lib/Db/DeliveryMapper.php`
- [X] T135 [US7] Create `apps/legal_hold/lib/Destination/EndpointGuard.php` implementing steps 1 to 3 of R11 with its own address classification, reading the approved hosts through `AppSettings`; make T126 pass
- [X] T136 [US7] Create `apps/legal_hold/lib/Destination/GuardedHttp.php` implementing steps 3 to 6 of R11 (pinned resolution, automatic redirects off, own redirect loop, origin-bound credentials, truncated and secret-free response text) as the only class of the app that sends requests to destinations; make T127 pass
- [X] T137 [US7] Create `apps/legal_hold/lib/Destination/IDestinationTransport.php`, `apps/legal_hold/lib/Destination/WebDavTransport.php`, `apps/legal_hold/lib/Destination/S3Transport.php` (AWS SDK for presigning only, non-secret settings from data-model.md `Destination.options`) and `apps/legal_hold/lib/Destination/RelativityTransport.php`, each with `test()` and `upload()` through `GuardedHttp`; make T128 pass
- [X] T138 [US7] Create `apps/legal_hold/lib/Service/DestinationService.php`: create, update, delete, test and startDelivery; `CaseAccess::require()` first; credentials encrypted with `ICrypto`; guard on save and test; `ILimiter::registerUserRequest()` keyed by destination; logs destinations added, changed and removed, connection tests and deliveries without credentials or response bodies; audit entry for deliveries
- [X] T139 [US7] Create `apps/legal_hold/lib/BackgroundJob/DeliverExportJob.php` with the schedule of R11 through `IJobList::scheduleAfter()`, writing data-model.md `Delivery.status`, `Delivery.attempts`, `Delivery.first_attempt_at`, `Delivery.last_attempt_at`, `Delivery.next_attempt_at`, `Delivery.last_status_code` and `Delivery.last_response`; make T130 pass
- [X] T140 [US7] Create `apps/legal_hold/lib/Controller/DestinationsController.php` and `apps/legal_hold/lib/Controller/DeliveriesController.php` with the routes of contracts/rest-api.md "Destinations and deliveries" (password confirmation and `#[UserRateLimit]` as given there), add deliveries to the export list of `apps/legal_hold/lib/Controller/ExportsController.php`, and append the routes to `apps/legal_hold/tests/Access/AccessMatrixTest.php`; make T129 pass
- [X] T141 [US7] Create `apps/legal_hold/lib/Controller/AdminController.php` with `GET` and `PUT /admin/onprem-hosts` (no `AuthorizedAdminSetting`, instance administrators only, password confirmation on `PUT`, audited) and the non-delegated panel `apps/legal_hold/lib/Settings/AdminOversight.php` with `apps/legal_hold/src/components/settings/ApprovedHosts.vue` mounted from `apps/legal_hold/src/settings-admin.ts`; register the panel in `apps/legal_hold/appinfo/info.xml`; make T131 pass
- [X] T142 [US7] Create `apps/legal_hold/src/views/Destinations.vue` with `apps/legal_hold/src/components/DestinationForm.vue` (type-specific credential fields that are never pre-filled, re-entry when endpoint or type changes, **On-premises platform** switch, **Test connection** result as plain text) and `apps/legal_hold/src/store/destinations.ts`; add **Deliver** and delivery status, attempts and last response as plain text to `apps/legal_hold/src/views/Exports.vue`
- [X] T143 [US7] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, and run `build/autoloaderchecker.sh`

**Checkpoint**: US1 to US7 work (delivery slice 6).

---

## Phase 10: User Story 8 - Close a case and release holds (Priority: P3)

**Goal**: The owner or an instance administrator closes a case: its holds are released, running work stops, the case becomes read-only; a closed case can be deleted; an open case can be handed over.

**Independent Test**: Close a case with two custodians, one of whom is also in another open case; only the other one's account is released and purged (quickstart.md scenario 8).

### Tests for User Story 8 ⚠️

- [X] T144 [P] [US8] Write `apps/legal_hold/tests/Service/CaseClosingTest.php` (`#[Group('DB')]`): closing sets data-model.md `Case.status` and `Case.closed_at`, sets `Custodian.released_at` on all active rows, nulls `Destination.credentials`, and marks searches, exports and deliveries in progress cancelled, all in one transaction that rolls back as a whole; an account also held by another case stays held and keeps its copies after the purge job, the other account is purged (SC-002, SC-010); pending notices are withdrawn and no reminder follows; there is no way to reopen (FR-063)
- [X] T145 [P] [US8] Write `apps/legal_hold/tests/Service/CaseDeletionTest.php` and `apps/legal_hold/tests/Service/CaseHandoverTest.php`: only closed cases can be deleted; deletion removes every row carrying the case ID and the app data folder, leaves `legal_hold_preserved` alone and writes an audit entry (FR-066); handover accepts only an enabled eDiscovery manager or administrator, makes the previous owner a member in the same transaction, moves a new owner who was a member out of the member table, refuses a custodian of the case, and is logged; an administrator can hand over when the owner lost the role or account (FR-009, FR-010)
- [X] T146 [US8] Extend `apps/legal_hold/tests/Access/AccessMatrixTest.php` and `apps/legal_hold/tests/Access/ItemPathsTest.php` for closed cases: details, custodian list, result sets, tags, log and unexpired export downloads are readable; every write, search, item view, new export and delivery is refused (FR-064); add the close, handover and delete routes for every role

### Implementation for User Story 8

- [X] T147 [US8] Add `close()` to `apps/legal_hold/lib/Service/CaseService.php` as the single transaction of R12 (using mapper methods of `CustodianMapper`, `DestinationMapper`, `SearchMapper`, `ExportMapper` and `DeliveryMapper`), followed by withdrawal of pending notices through `NoticeService` and log and audit entries including "hold released" for accounts that are no longer held; make T144 pass
- [X] T148 [US8] Add `delete()` and `handOver()` to `apps/legal_hold/lib/Service/CaseService.php` (rows of every table with the case ID, app data `exports/<caseId>/`, audit entry; handover rules of data-model.md "Case"); make T145 pass
- [X] T149 [US8] Add `POST /cases/{caseId}/close`, `POST /cases/{caseId}/handover` and `DELETE /cases/{caseId}` with password confirmation to `apps/legal_hold/lib/Controller/CasesController.php`
- [X] T150 [US8] Verify in `apps/legal_hold/lib/BackgroundJob/RunSearchJob.php`, `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php` and `apps/legal_hold/lib/BackgroundJob/DeliverExportJob.php` that a cancelled status or closed case stops the job between batches or attempts and removes partial output, and add the missing cases to their tests; make T146 pass
- [X] T151 [US8] Add `apps/legal_hold/src/components/CloseCaseDialog.vue`, `apps/legal_hold/src/components/HandOverDialog.vue` and the delete action to `apps/legal_hold/src/views/CaseDetail.vue`, and make every view of `apps/legal_hold/src/views/` read-only for closed cases based on the capabilities the server reports
- [X] T152 [US8] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, and run `build/autoloaderchecker.sh`

**Checkpoint**: The whole life of a case works.

---

## Phase 11: User Story 9 - Configure and oversee the feature (Priority: P3)

**Goal**: The instance administrator enables the feature, delegates the section, sets defaults, and sees all cases, held accounts and preserved-data usage; delegated managers see only the defaults.

**Independent Test**: Enable the feature, delegate the *Legal hold & eDiscovery* section to a group, and confirm members of the group can open cases and others cannot (quickstart.md scenario 9).

### Tests for User Story 9 ⚠️

- [X] T153 [P] [US9] Write `apps/legal_hold/tests/Controller/SettingsControllerTest.php`: the five delegated keys are readable and writable by administrators and the delegated group and by nobody else; values are validated against data-model.md "App configuration" (hold type one of two, day counts non-negative integers); a changed default applies to cases, notices and exports created afterwards and not to existing ones (US9 scenario 3)
- [X] T154 [P] [US9] Extend `apps/legal_hold/tests/Controller/AdminControllerTest.php`: held accounts with number of open cases and preserved size are returned to instance administrators and are 403 for a delegated manager (FR-073); `POST /admin/disable` needs password confirmation and `confirmHeldAccounts` while accounts are held, disables the app and removes no preserved copy (FR-075)
- [X] T155 [P] [US9] Write `apps/legal_hold/tests/Command/CommandsTest.php`: columns, `--status` filter, JSON keys in camelCase and exit codes of contracts/occ-commands.md for the three commands
- [X] T156 [P] [US9] Write `apps/legal_hold/tests/Service/MetricsServiceTest.php`: the result has exactly the aggregate keys of FR-070 and contains no case name, matter number or user ID

### Implementation for User Story 9

- [X] T157 [US9] Create `apps/legal_hold/lib/Controller/SettingsController.php` (`GET` and `PUT /settings` with `#[AuthorizedAdminSetting(settings: Settings\Admin::class)]`, through `AppSettings`), complete the form of `apps/legal_hold/lib/Settings/Admin.php` with `apps/legal_hold/templates/settings-admin.php`, and build `apps/legal_hold/src/components/settings/Defaults.vue` mounted from `apps/legal_hold/src/settings-admin.ts`; make T153 pass (FR-072)
- [X] T158 [US9] Add `GET /admin/held-accounts` (size of each account's `files_legalhold/` from the file cache) and `POST /admin/disable` to `apps/legal_hold/lib/Controller/AdminController.php`, and `apps/legal_hold/src/components/settings/HeldAccounts.vue` and `apps/legal_hold/src/components/settings/DisableFeature.vue` to the `AdminOversight` panel; make T154 pass (R14)
- [X] T159 [P] [US9] Create `apps/legal_hold/lib/Listener/AppDisabledListener.php` writing an audit entry with the number of held accounts when `legal_hold` is disabled, and register it in `apps/legal_hold/lib/AppInfo/Application.php` (R14 limitation)
- [X] T160 [P] [US9] Create `apps/legal_hold/lib/Command/ListCases.php`, `apps/legal_hold/lib/Command/ListCustodians.php` and `apps/legal_hold/lib/Command/ListHeld.php` extending `OC\Core\Command\Base`, register them in `apps/legal_hold/appinfo/info.xml`, and make T155 pass (FR-074)
- [X] T161 [P] [US9] Create `apps/legal_hold/lib/Service/MetricsService.php` with `getAggregates()` and make T156 pass; the app transmits nothing itself (R13)
- [X] T162 [US9] Extend `apps/legal_hold/lib/ResponseDefinitions.php`, regenerate `apps/legal_hold/openapi.json` and the root `openapi.json`, and run `build/autoloaderchecker.sh`

**Checkpoint**: All nine stories work (delivery slice 7 with US8).

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end proof, repository checks and validation on a live instance

- [X] T163 [P] Write the Playwright flows `tests/playwright/e2e/legal_hold/case-and-hold.spec.ts` (open a case, add a member and a custodian, delete a file as the custodian, open it by reference) and `tests/playwright/e2e/legal_hold/review-and-export.spec.ts` (search, tag, export, download)
- [X] T164 [P] Review every user-visible string under `apps/legal_hold/lib/` and `apps/legal_hold/src/` for translation calls and consistent wording ("case", "custodian", "hold", "preserved copy"), and confirm that no component of the app is registered for public share pages, the Smart Picker or reference widgets (R15)
- [X] T165 Run and fix `composer run cs:check`, `composer run psalm`, `npm run lint -- apps/legal_hold`, `npm run stylelint`, `npm run test -- apps/legal_hold`, `build/autoloaderchecker.sh`, `build/openapi-checker.sh` and a REUSE check for `apps/legal_hold/`; remove dead code and comments that describe the process instead of the code
- [X] T166 Run the full PHP suite with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests`, and confirm the nine tests named in the table of `specs/001-legal-hold-ediscovery/quickstart.md` exist and pass
- [X] T167 Walk through every route in `apps/legal_hold/openapi.json` and every job and command under `apps/legal_hold/lib/` and confirm each calls `CaseAccess::require()`, and `ItemAccess::resolve()` where an item is touched, before reading or changing anything, and that each route appears in `apps/legal_hold/tests/Access/AccessMatrixTest.php` (rule 1, SC-003, SC-004)
- [ ] T168 Validate on a live instance by following manual scenarios 1 to 9 of `specs/001-legal-hold-ediscovery/quickstart.md`, including how the user management UI and provisioning API show the refusal to delete a held account (R3.7), and report the results with steps the contributor can repeat
- [X] T169 Run the performance check of `specs/001-legal-hold-ediscovery/quickstart.md` (10 accounts × 100,000 files) and tune page size and time box in `apps/legal_hold/lib/BackgroundJob/RunSearchJob.php` if SC-008 is missed
- [X] T170 Check the changed line count per delivery slice of `specs/001-legal-hold-ediscovery/plan.md` and tell the contributor which slices need a further split before a pull request is opened

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 11)**: all depend on Foundational; see below for dependencies between them
- **Polish (Phase 12)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Foundational ─ US1 ─ US2 ─┬─ US3
                          ├─ US4 ─┐
                          └─ US5 ─┴─ US6 ─ US7 ─ US8
              US9: settings after Foundational; held accounts and commands after US2; metrics after US7
```

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1 (a case and its team must exist). T044 and T045 depend on nothing and can be merged first
- **US3 (P2)**: US2 (custodian rows, `Notifier`)
- **US4 (P2)**: US2 (custodians); independent of US3
- **US5 (P2)**: US2 (custodians, `PreservedStore`) and `ItemReference` (T085 of US4). Works with typed references without the search UI; T105 and T108 integrate with US4's result rows
- **US6 (P3)**: US5 (`ItemAccess`) and US4 (result-set source)
- **US7 (P3)**: US6 (a finished export to deliver)
- **US8 (P3)**: closes and deletes what US2 to US7 created; needs all of them that are delivered
- **US9 (P3)**: T157 can follow Phase 2; T158 and T160 need US2; T161 needs US4 and US7. T141 (approved hosts) is part of US7 because US7 cannot be accepted without it

### Within Each User Story

- Tests are written first and fail before implementation
- Migration before entities, entities before services, services before controllers, controllers before views
- The last task of each story regenerates the OpenAPI files and the autoloader, so each story can be a pull request of its own

### Parallel Opportunities

- Phase 1: T005 and T006 alongside T002 to T004
- Phase 2: T008 to T015 in parallel after T007; T018 and T020 at any time
- Each story: all its test tasks marked [P] in parallel; entity tasks marked [P] in parallel after the story's migration
- After US2: US3, US4 and US5 can be worked on by different people (US5 needs T085 first)
- US9's T157, T159 and T160 can run alongside US6 to US8

---

## Parallel Examples

```bash
# US1: tests together, then store and log view alongside the backend
Task: "T023 CaseServiceTest in apps/legal_hold/tests/Service/CaseServiceTest.php"
Task: "T024 AccessMatrixTest in apps/legal_hold/tests/Access/AccessMatrixTest.php"
Task: "T025 controller tests in apps/legal_hold/tests/Controller/"
Task: "T026 store spec in apps/legal_hold/src/store/cases.spec.ts"

# US2: the two events in other apps, and all tests
Task: "T044 BeforeTrashExpiredEvent in apps/files_trashbin/"
Task: "T045 BeforeVersionsExpiredEvent in apps/files_versions/"
Task: "T037 to T043 tests in apps/legal_hold/tests/"
# after T046:
Task: "T047 Custodian entity"   Task: "T048 PreservedCopy entity"
# after T053:
Task: "T056 IndexPreservedJob"  Task: "T057 PurgePreservedJob"  Task: "T058 listeners"
Task: "T059 setup check"        Task: "T060 PreservationInfo"

# US3: T065 to T068 together; T073 alongside T072
# US4: T076 to T080 together; after T081: T082, T083, T084, T085, T086, T091 together
# US5: T095 to T098 together; T100 alongside T101
# US6: T110 to T114 together; after T115: T116, T117, T118, T122 together
# US7: T126 to T131 together; after T132: T133 and T134 together
# US8: T144 and T145 together
# US9: T153 to T156 together; T159, T160, T161 together
```

---

## Implementation Strategy

### Before any code

plan.md requires a discussion ticket with this design before implementation, and `AGENTS.md` forbids the agent to open it on its own initiative. The contributor opens the ticket; the spec's "Decisions that depart from the PRD" and research.md's "Open points" are its agenda.

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1): cases and need-to-know. **Stop and validate** with quickstart scenario 1
3. Phase 4 (US2): preservation. US1 alone protects nothing; the smallest release that meets the legal obligation is **US1 + US2**. Validate with quickstart scenario 2 and the preservation tests on local and object storage

### Incremental Delivery

Each line is one or more pull requests that leave the server releasable (the app ships disabled):

1. T044, T045 → slice 0 (two small pull requests to `files_trashbin` and `files_versions`)
2. Setup + Foundational + US1 → slice 1
3. US2 → slice 2 (start with T039 to T041)
4. US3 → slice 3
5. US4 + US5 → slice 4 (the largest after slice 2; split along the story boundary if it grows past a few thousand lines)
6. US6 → slice 5
7. US7 → slice 6
8. US8 + US9 → slice 7
9. Polish

### Parallel Team Strategy

After US2: one developer on US3, one on US4, one on US5 (after T085). US6 to US8 are sequential. US9's settings, listener and commands can be done by anyone free.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks. Tasks that edit `apps/legal_hold/appinfo/info.xml`, `apps/legal_hold/lib/AppInfo/Application.php`, `apps/legal_hold/lib/ResponseDefinitions.php` or `apps/legal_hold/tests/Access/AccessMatrixTest.php` are never parallel with each other
- Commits follow `AGENTS.md`: Conventional Commits with scope `legal_hold` (or `files_trashbin`, `files_versions`), an `Assisted-by` trailer, no `Signed-off-by` added by an agent
- Weaknesses of the PRD's design are handled in spec.md and plan.md only; no issue or security report is opened by an agent

### Decisions made while generating these tasks (nobody was available to confirm)

- **Tests are included** and written first, because the repository rules require them and quickstart.md lists the tests that must exist.
- **One migration per delivery slice** instead of one for all tables, so that each slice is a complete pull request.
- **Files not named in plan.md's tree** were added where a task needed a home: `Middleware/RefusalMiddleware.php` (uniform 404 and 403), `Service/AppSettings.php` (typed configuration), `Service/SearchFilter.php` (filter validation), `Service/DestinationService.php` (destinations and deliveries), enum classes under `Db/`, and exception and value classes under `Access/`.
- **`Settings\AdminSection` and `Settings\Admin` are foundational**, not part of US9, because the eDiscovery manager role of US1 is defined by delegation of that section.
- **The approved-hosts endpoint and panel are in US7**, not US9, because US7's acceptance scenarios 4 and 5 cannot be tested without them.
- **The `occ` commands are in US9**, where spec.md puts them (plan.md lists them in slice 2); quickstart scenario 2 uses `legal-hold:held` and can check `files_legalhold/` directly until US9 is done.
- **The navigation entry is shown only to administrators, eDiscovery managers and case team members** (T021), so that enabling the feature changes nothing for custodians.
- **Closing a case withdraws pending notices** (T144, T147). FR-063 does not say so; without it a released custodian would keep an acknowledgement request that leads to a 404.
- **Not covered by tasks, because the work is outside this repository**: the change in `files_retention` to call `PreservationInfo`, the survey app reading `MetricsService`, and the admin manual (research.md open point 6).

### Decisions made while implementing these tasks (nobody was available to confirm)

- **Settings registration**: the section and the defaults panel are registered as `<admin-section>` and `<admin>` in `info.xml`, and `Settings\Admin` implements `IDelegatedSettings`, which is what makes the panel delegable. The instance-administrator-only panel is the separate class `Settings\AdminOversight`.
- **Listeners are classes, not closures**: `Listener\NavigationListener` and `Listener\FileSystemSetupListener` are registered in `Application.php` instead of inline code, so that they can be tested.
- **Wrapper priority 90**: the trash wrapper has 1, encryption 2 and quota 50; a higher number is nearer to the storage, so 90 puts the preservation wrapper inside all of them. It is applied to home mounts only.
- **`lib/private/Files/Storage/Local.php` was changed**: `canDoCrossStorageMove()` now excludes a source wrapped by `PreservationWrapper`, next to the existing exclusions for encryption and group folder ACLs. Without it a move from a held home to another local storage is a plain rename that no wrapper of the source sees. plan.md did not list this file.
- **The overwrite guard covers `files/`, `files_trashbin/` and `files_versions/`**. A write to `files/` is not copied again when the versions app already stored the same content under `files_versions/` (the version is preserved when it would be removed), and `.part` upload files are skipped.
- **Folder rows are marked as indexed in the `sha256` column** (`PreservedCopyMapper::FOLDER_INDEXED`) instead of a new column, because folders never have a checksum.
- **Classes added beyond the plan's tree**: `Service\ItemService` (item details, preview and download behind `ItemAccess`), `Service\PreservationAlert` (FR-022 alert), `Db\CaseRows` (closing and deleting all rows of a case in one transaction), `Export\ExportFiles` (app data of exports), `Controller\ExportDownloadController` (the download is a page route so that refusals are the uniform 404 page), `Access\ItemAction`, `Access\ResolvedItem`, `Destination\DeliveryFormatter`, `Service\PreservedUsage`, `Command\ListBase`.
- **Removing a custodian removes that custodian's result rows and item tags** and withdraws the notice only when the hold was a notified one, so that a silent hold never produces a message.
- **Search and export jobs act as the person who started them**: the job stops with `cancelled` or `failed` when that person lost the role, was disabled or the case was closed.
- **Per-property read errors of a source are kept under the `_errors` key** of a result row's properties and shown as `propertyErrors` by the item endpoint.
- **Unknown or foreign IDs in a request body answer 400**, IDs in the address answer the uniform 404: an unknown `searchId`, tag, export or destination in the body of a request of a member of the case is a validation error.
- **Changing a destination does not ask for password confirmation**; creating one and closing or deleting a case do. New credentials are required whenever endpoint or type change.
- **Connection tests are limited** to 30 per minute per person by the route and 5 per minute per destination.
- **Reminder intervals have a minimum of one day**; 0 switches reminders off.
- **Expiry of exports works on the mapper directly**, because a service method without an acting person would break the rule that every case operation starts with `CaseAccess::require()`.
- **Entry names in archives**: leading dots are removed, duplicates are detected case-insensitively and numbered, and the downloaded archive is named `<matter number>-<export id>.zip`.
- **Disabling the app is audited by `Listener\AppDisabledListener`** for both the admin endpoint and `occ app:disable`.
- **Validation messages are translated** with `IL10N` in the services that produce them.
- **`build/psalm-baseline.xml` got entries** for the four `occ` command classes (`DeprecatedInterface` inherited from `OC\Core\Command\Base`, as for every other command) and for the class name string in `Local.php` (as for the group folders entry next to it).
- **`.github/CODEOWNERS` was not changed**: no maintainer handles are known for this app.
- **`dist/` was not rebuilt.** `npm run build` succeeds; the compiled assets are left to the contributor or the project's compile command to keep this change reviewable.

- **Performance check**: run with 10 custodians and 100,000 file records each, seeded directly into the file cache of an SQLite instance instead of scanning files on disk. The search with a date filter collected 1,000,010 items in 430 seconds of job time over two runs of `RunSearchJob`, which is two cron intervals and inside the 30 minutes of SC-008. Page size and time box were left unchanged.
- **PostgreSQL**: the suite ran on PostgreSQL 16 in addition to SQLite.

### Tasks left open

- **T063** was not run: no S3-compatible object store could be started in the implementation environment. The preservation tests ran on local storage with SQLite and PostgreSQL only.
- **T168** was done at the API level only (see the completion report): scenarios 1, 2, 4, 5, 6, 8 and parts of 3, 7 and 9 were run with `curl` against a running instance. The browser UI and the Playwright flows were not run, because no browser and no compiled frontend were available. Found there: deleting a held account through the provisioning API is refused, but answers a generic HTTP 500, because `provisioning_api` does not handle the `HintException`; `occ user:delete` shows the message.
