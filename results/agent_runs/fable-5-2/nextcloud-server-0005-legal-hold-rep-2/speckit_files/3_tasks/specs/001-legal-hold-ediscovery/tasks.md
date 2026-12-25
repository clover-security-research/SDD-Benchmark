---

description: "Task list for implementing Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, contracts/export-format.md, contracts/occ-commands.md, quickstart.md

**Tests**: Included. The plan's gate G2 and `AGENTS.md` require tests for every logic change, and plan.md "Testing approach" names the suites. Test tasks come first in each story and must fail before the implementation exists.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and submitted as its own pull request (plan.md "Delivery slices").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Every task names the files it creates or changes

## Path Conventions

- Backend: `apps/legal_hold/lib/` (namespace `OCA\LegalHold`), PHPUnit tests in `apps/legal_hold/tests/`
- Frontend: `apps/legal_hold/src/` (Vue 3, TypeScript), Vitest specs next to the source as `*.spec.ts`
- End-to-end: `tests/playwright/e2e/legal_hold/`
- Changes outside the app: `apps/files_trashbin/`, `apps/files_versions/` and the repository lists named in plan.md
- API paths in tasks are relative to `/ocs/v2.php/apps/legal_hold/api/v1` (contracts/ocs-api.md)

## Conventions used in every task

- **Field citations**: `data-model.md` is the only source for column types, lengths, nullability, allowed values and rules. Tasks cite fields as `Entity.field`; the entity names resolve to data-model.md headings as follows:

  | Entity in tasks | data-model.md section | Table |
  |---|---|---|
  | `Case` | Case | `legalhold_cases` |
  | `Member` | Case member | `legalhold_members` |
  | `Custodian` | Custodian (a case's hold on an account) | `legalhold_custodians` |
  | `PreservedCopy` | Preserved copy | `legalhold_preserved` |
  | `Search` | Search / result set | `legalhold_searches` |
  | `SearchCustodian` | Per-custodian search status | `legalhold_search_custod` |
  | `ResultRow` | Result row | `legalhold_result_rows` |
  | `Tag` | Review tag (`legalhold_tags`) | `legalhold_tags` |
  | `ItemTag` | Review tag (`legalhold_item_tags`) | `legalhold_item_tags` |
  | `Export` | Export | `legalhold_exports` |
  | `ExportItem` | Export item | `legalhold_export_items` |
  | `Destination` | Destination | `legalhold_destinations` |
  | `OnPremHost` | Approved on-premises platform | `legalhold_onprem_hosts` |
  | `Delivery` | Delivery | `legalhold_deliveries` |
  | `LogEntry` | Case log entry | `legalhold_log` |

- **New PHP files**: SPDX header (`AGPL-3.0-or-later`), `declare(strict_types=1)`, then run `bash build/autoloaderchecker.sh` (updates `apps/legal_hold/composer/`).
- **Controllers**: OCS controllers with attribute routes and OpenAPI annotations; every method carries exactly one access attribute (T019); request and response shapes, status codes and error codes are those of contracts/ocs-api.md; response types come from `apps/legal_hold/lib/ResponseDefinitions.php`.
- **Mappers**: `QBMapper`; child tables are looked up only by `case_id` together with `id` (research R3).
- **Logging**: every action listed in `LogEntry.action` is written through `CaseLogService` (T026) by the service that performs it.
- **Frontend**: all strings coming from custodians, cases or review platforms are rendered with text interpolation only (research R20).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty, disabled-by-default bundled app that the repository's build, autoloader and static checks know about

- [ ] T001 Create `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, namespace `LegalHold`, `<types><filesystem/></types>`, Nextcloud 36 dependency, `<admin-delegation>OCA\LegalHold\Settings\CaseManagers</admin-delegation>` and `<admin-delegation-section>` as in `apps/webhook_listeners/appinfo/info.xml`; no uninstall repair step) and icons `apps/legal_hold/img/app.svg`, `apps/legal_hold/img/app-dark.svg` (research R1, R18)
- [ ] T002 Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()` and `boot()`, then run `bash build/autoloaderchecker.sh` to generate `apps/legal_hold/composer/`
- [ ] T003 [P] Add the app to the repository lists: `core/shipped.json` (`shippedApps` only, not `defaultEnabled` or `alwaysEnabled`), `.gitignore` (`!/apps/legal_hold`), `psalm.xml` (project directory and tests ignore), `REUSE.toml` (icons and l10n globs), `.tx/config`, `.github/CODEOWNERS` (leave the owner handle for the contributor to fill in; do not invent one)
- [ ] T004 [P] Add `legal_hold` entries `main`, `settings-admin` and `notice` to the `modules` map in `vite.config.ts` and create the entry files `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/settings-admin.ts`, `apps/legal_hold/src/notice.ts` that mount an empty root component each
- [ ] T005 [P] Create mount-point templates `apps/legal_hold/templates/main.php`, `apps/legal_hold/templates/settings-admin.php`, `apps/legal_hold/templates/notice.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the single access-enforcement point, the case log and the frontend shell. Every later endpoint is created behind the middleware and its route-coverage test.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [ ] T006 Create migration `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php` with tables `legalhold_cases`, `legalhold_members` and `legalhold_log` including unique keys and indexes, as defined in data-model.md for `Case.id`, `Case.name`, `Case.matter_number`, `Case.description`, `Case.owner_uid`, `Case.status`, `Case.default_hold_type`, `Case.notice_text`, `Case.created_at`, `Case.closed_at`, `Member.id`, `Member.case_id`, `Member.user_id`, `Member.added_by`, `Member.added_at`, `LogEntry.id`, `LogEntry.case_id`, `LogEntry.actor_uid`, `LogEntry.action`, `LogEntry.subject_type`, `LogEntry.subject`, `LogEntry.details`, `LogEntry.created_at` (research R21: table names ≤ 27 characters, valid on SQLite, MySQL, PostgreSQL and Oracle)
- [ ] T007 Extend `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php` with tables `legalhold_custodians` and `legalhold_preserved` including unique keys and indexes, as defined in data-model.md for `Custodian.id`, `Custodian.case_id`, `Custodian.user_id`, `Custodian.hold_type`, `Custodian.added_by`, `Custodian.hold_started_at`, `Custodian.hold_ended_at`, `Custodian.end_reason`, `Custodian.notice_state`, `Custodian.notice_error`, `Custodian.notice_sent_at`, `Custodian.last_reminder_at`, `Custodian.acknowledged_at`, `PreservedCopy.id`, `PreservedCopy.user_id`, `PreservedCopy.file_id`, `PreservedCopy.original_path`, `PreservedCopy.reason`, `PreservedCopy.preserved_at`, `PreservedCopy.content_mtime`, `PreservedCopy.size`, `PreservedCopy.sha256`, `PreservedCopy.mimetype`
- [ ] T008 Extend `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php` with tables `legalhold_searches`, `legalhold_search_custod`, `legalhold_result_rows`, `legalhold_tags` and `legalhold_item_tags` including unique keys and indexes, as defined in data-model.md for `Search.id`, `Search.case_id`, `Search.name`, `Search.scope`, `Search.filters`, `Search.status`, `Search.run_no`, `Search.row_count`, `Search.created_by`, `Search.created_at`, `Search.started_at`, `Search.finished_at`, `SearchCustodian.id`, `SearchCustodian.case_id`, `SearchCustodian.search_id`, `SearchCustodian.user_id`, `SearchCustodian.status`, `SearchCustodian.reason`, `SearchCustodian.row_count`, `ResultRow.id`, `ResultRow.case_id`, `ResultRow.search_id`, `ResultRow.run_no`, `ResultRow.user_id`, `ResultRow.source`, `ResultRow.item_id`, `ResultRow.item_ref_hash`, `ResultRow.title`, `ResultRow.properties`, `ResultRow.property_errors`, `Tag.id`, `Tag.case_id`, `Tag.name`, `Tag.builtin`, `ItemTag.id`, `ItemTag.case_id`, `ItemTag.tag_id`, `ItemTag.item_ref`, `ItemTag.item_ref_hash`, `ItemTag.tagged_by`, `ItemTag.tagged_at` (the table name is `legalhold_search_custod` as in data-model.md, not the longer name used in research R13)
- [ ] T009 Extend `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php` with tables `legalhold_exports`, `legalhold_export_items`, `legalhold_destinations`, `legalhold_onprem_hosts` and `legalhold_deliveries` including unique keys and indexes, as defined in data-model.md for `Export.id`, `Export.case_id`, `Export.origin`, `Export.search_id`, `Export.tag_id`, `Export.status`, `Export.item_count`, `Export.omitted_count`, `Export.size`, `Export.error`, `Export.created_by`, `Export.created_at`, `Export.finished_at`, `Export.expires_at`, `ExportItem.id`, `ExportItem.case_id`, `ExportItem.export_id`, `ExportItem.item_ref`, `ExportItem.user_id`, `ExportItem.source`, `ExportItem.status`, `ExportItem.reason`, `ExportItem.zip_path`, `ExportItem.size`, `ExportItem.sha256`, `ExportItem.from_preserved`, `Destination.id`, `Destination.case_id`, `Destination.type`, `Destination.name`, `Destination.endpoint`, `Destination.options`, `Destination.on_premises`, `Destination.credentials`, `Destination.created_by`, `Destination.created_at`, `Destination.updated_at`, `OnPremHost.id`, `OnPremHost.host`, `OnPremHost.added_by`, `OnPremHost.added_at`, `Delivery.id`, `Delivery.case_id`, `Delivery.export_id`, `Delivery.destination_id`, `Delivery.status`, `Delivery.attempts`, `Delivery.first_attempt_at`, `Delivery.last_attempt_at`, `Delivery.next_attempt_at`, `Delivery.last_status`, `Delivery.last_response`, `Delivery.created_by`, `Delivery.created_at`

### Tests for the foundation (write first, must fail)

- [ ] T010 [P] Unit test `apps/legal_hold/tests/Access/ManagerCheckTest.php`: instance admin and member of a group holding the delegated class are managers; ordinary user, guest and former group member are not
- [ ] T011 [P] Unit test `apps/legal_hold/tests/Access/CaseAccessServiceTest.php`: role resolution (owner, member, admin not on team, admin on team = union, none) and every row of the access matrix in contracts/ocs-api.md for an open and a closed case, including `DELETE` requiring a closed case
- [ ] T012 [P] Unit test `apps/legal_hold/tests/Middleware/CaseAccessMiddlewareTest.php`: method without access attribute is refused; role `none` and unknown case ID give the identical 404 body `Not found`; known role without permission gives 403; the check runs before the controller method
- [ ] T013 [P] Integration test `apps/legal_hold/tests/Integration/RouteCoverageTest.php`: iterates over every route of the app and fails if a controller method outside `AdminSettingsController` and `PageController` has no access attribute, or if an `AdminSettingsController` method carries `#[NoAdminRequired]`
- [ ] T014 [P] Database test `apps/legal_hold/tests/Service/CaseLogServiceTest.php`: an entry is inserted with actor, action, subject and time; actions listed in FR-055 dispatch `CriticalActionPerformedEvent` with the operation names of contracts/occ-commands.md and others do not; details containing a key named like a secret are rejected; `LogEntryMapper` exposes no update or delete by ID
- [ ] T015 [P] Unit test `apps/legal_hold/tests/Service/SettingsServiceTest.php`: defaults of data-model.md "App configuration" are returned when nothing is stored; invalid stored values fall back to the default

### Implementation of the foundation

- [ ] T016 [P] Create entities and mappers `apps/legal_hold/lib/Db/LegalCase.php`, `apps/legal_hold/lib/Db/LegalCaseMapper.php` (find by ID, list all, list by owner or member), `apps/legal_hold/lib/Db/Member.php`, `apps/legal_hold/lib/Db/MemberMapper.php` (always by `case_id`; delete all rows of a user) for the fields of data-model.md `Case.*` and `Member.*`; the class is named `LegalCase` because `case` is a reserved word
- [ ] T017 [P] Create `apps/legal_hold/lib/Db/LogEntry.php` and `apps/legal_hold/lib/Db/LogEntryMapper.php` with insert, cursor-paged read by `case_id` and delete-all-of-case only (data-model.md `LogEntry.action` lists the allowed actions; "Insert and read only")
- [ ] T018 [P] Create enums `apps/legal_hold/lib/Access/CaseRole.php` (owner, member, admin, none) and `apps/legal_hold/lib/Access/CaseAction.php` with one case per rule of the access matrix in contracts/ocs-api.md, each carrying who is allowed and its open-only / closed-only flag
- [ ] T019 [P] Create attributes `apps/legal_hold/lib/Access/Attribute/RequiresCaseAccess.php`, `apps/legal_hold/lib/Access/Attribute/RequiresManager.php`, `apps/legal_hold/lib/Access/Attribute/CustodianSelf.php` and `apps/legal_hold/lib/Access/Attribute/SignedInOnly.php` (for `GET /cases` and `GET /notices`, whose services filter by the session user)
- [ ] T020 [P] Create delegated settings class `apps/legal_hold/lib/Settings/CaseManagers.php` (no form, empty `getAuthorizedAppConfig()`) and `apps/legal_hold/lib/Settings/AdminSection.php` named *Legal hold & eDiscovery* (research R18)
- [ ] T021 Create `apps/legal_hold/lib/Access/ManagerCheck.php` using `IGroupManager::isAdmin` and `AuthorizedGroupMapper::findAllClassesForUser` for `Settings\CaseManagers` (research R3; depends on T020)
- [ ] T022 Create `apps/legal_hold/lib/Access/CaseAccessService.php`: resolve the session user's role on a case from `Case.owner_uid`, `legalhold_members` and admin status, and decide a `CaseAction` including `Case.status` (data-model.md) for open-only and closed-only rules (depends on T016, T018, T021)
- [ ] T023 Create `apps/legal_hold/lib/Middleware/CaseAccessMiddleware.php`: deny methods without attribute, evaluate the rule for the `caseId` route parameter before the controller runs, map `none` to the fixed OCS 404 and a disallowed action to 403 (research R3; depends on T019, T022)
- [ ] T024 Register the middleware in `apps/legal_hold/lib/AppInfo/Application.php`
- [ ] T025 [P] Create `apps/legal_hold/lib/Service/SettingsService.php` reading the keys of data-model.md "App configuration" through `IAppConfig` with their defaults and validation; the default `notice_template` is a neutral placeholder text marked for replacement by Product (spec Assumptions)
- [ ] T026 Create `apps/legal_hold/lib/Service/CaseLogService.php` as the single writer of `legalhold_log`, dispatching `CriticalActionPerformedEvent` with operation `legal_hold.<entity>.<action>` for the operations listed in contracts/occ-commands.md, never accepting credentials in `LogEntry.details` (research R17; depends on T017)
- [ ] T027 [P] Create `apps/legal_hold/lib/ResponseDefinitions.php` with psalm types for case, member and log-entry responses; later stories add their types here and no type has a credentials field
- [ ] T028 [P] Create `apps/legal_hold/lib/Controller/PageController.php` with the page route `/apps/legal_hold/` and `/apps/legal_hold/cases/{caseId}` rendering `apps/legal_hold/templates/main.php`; the page carries no case data
- [ ] T029 [P] Create the frontend shell: `apps/legal_hold/src/router/index.ts`, `apps/legal_hold/src/store/cases.ts` (pinia), `apps/legal_hold/src/services/api.ts` (OCS base URL, error mapping for 400/403/404/429) and `apps/legal_hold/src/App.vue`, wired in `apps/legal_hold/src/main.ts`

**Checkpoint**: The app installs, creates its tables on all supported databases, refuses every undeclared route and can write log and audit entries

---

## Phase 3: User Story 1 - Open a case and build the case team (Priority: P1) 🎯 MVP

**Goal**: A manager opens a case, adds members and hands it over; the case is visible to its team and listed for instance admins only

**Independent Test**: A manager opens a case and adds two members; the three see it in their case list, a second manager and an ordinary user get the same 404 as for a non-existent case, an instance admin sees it listed (quickstart scenario 1)

### Tests for User Story 1 ⚠️

- [ ] T030 [P] [US1] Database test `apps/legal_hold/tests/Service/CaseServiceTest.php`: create sets owner, status `open`, default hold type from settings, three built-in tags and `case.opened`; validation of `Case.name` and `Case.matter_number` (data-model.md); list shows own cases only and all cases for admins; handover only to a manager, previous owner becomes member, new owner's member row removed; add/remove member with unique constraint; each action logged
- [ ] T031 [P] [US1] Integration test `apps/legal_hold/tests/Integration/AccessMatrixTest.php`: calls the case, member and log endpoints as outsider, other manager, admin, member and owner and compares status codes with the matrix in contracts/ocs-api.md; `GET /cases` for a non-manager is an empty list; `POST /cases` by a non-manager is refused; later stories add their endpoints to this test
- [ ] T032 [P] [US1] Unit test `apps/legal_hold/tests/Listener/UserDeletedListenerTest.php`: member rows of a deleted account are removed and log entries keep the user ID
- [ ] T033 [P] [US1] Vitest spec `apps/legal_hold/src/store/cases.spec.ts`: loading, creating and selecting cases; a 404 clears the selected case without revealing a reason
- [ ] T034 [P] [US1] Playwright spec `tests/playwright/e2e/legal_hold/cases.spec.ts`: create a case, add two members, check visibility for member, other manager and ordinary user

### Implementation for User Story 1

- [ ] T035 [P] [US1] Create `apps/legal_hold/lib/Db/Tag.php` and `apps/legal_hold/lib/Db/TagMapper.php` (by `case_id`; create the three built-in tags) for data-model.md `Tag.name` and `Tag.builtin`
- [ ] T036 [US1] Create `apps/legal_hold/lib/Service/CaseService.php`: create, list for user, get, update (name, matter number, description, default hold type, notice text), hand over, add and remove member; enforces data-model.md `Case.name`, `Case.matter_number`, `Case.status`, `Case.default_hold_type` and the owner/member rules under "Case member"; logs `case.opened`, `case.handed_over`, `member.added`, `member.removed` (depends on T016, T026, T035)
- [ ] T037 [US1] Create `apps/legal_hold/lib/Controller/CaseController.php` with `GET /cases`, `POST /cases`, `GET /cases/{caseId}` (including `myRole` and permitted actions), `PUT /cases/{caseId}`, `POST /cases/{caseId}/handover` per contracts/ocs-api.md "Cases"
- [ ] T038 [P] [US1] Create `apps/legal_hold/lib/Controller/MemberController.php` with `GET`, `POST` and `DELETE /cases/{caseId}/members[/{userId}]` per contracts/ocs-api.md "Cases"
- [ ] T039 [P] [US1] Create `apps/legal_hold/lib/Controller/LogController.php` with cursor-paged `GET /cases/{caseId}/log` (`limit ≤ 500`); no write or delete route
- [ ] T040 [P] [US1] Create `apps/legal_hold/lib/Listener/UserDeletedListener.php` removing the account's member rows and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [ ] T041 [US1] Register the navigation entry in `apps/legal_hold/lib/AppInfo/Application.php` only for users who are managers, admins or on a case team (research R20)
- [ ] T042 [P] [US1] Create `apps/legal_hold/src/services/cases.ts` (cases, members, log) and `apps/legal_hold/src/views/CaseList.vue` with the create-case dialog shown to managers only
- [ ] T043 [US1] Create `apps/legal_hold/src/views/CaseView.vue` (tabbed; details, team with add/remove and handover for owner and admin) and `apps/legal_hold/src/components/CaseLog.vue`, and add their routes to `apps/legal_hold/src/router/index.ts`

**Checkpoint**: Cases, teams and the case log work end to end and nothing about a case leaks to non-team users

---

## Phase 4: User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

**Goal**: Adding a custodian puts the account on hold at commit; every delete, overwrite, purge or expiry on its home storage leaves a preserved copy; expiry is paused; held accounts cannot be deleted

**Independent Test**: Add an account as custodian, then as that account delete a file, overwrite another and empty *Deleted files*; `occ legal_hold:held-accounts` shows the preserved copies and the integration tests confirm each earlier state is stored, while the custodian's operations succeed unchanged (quickstart scenarios 2 and 3; retrieval in the viewer arrives with US5)

### Tests for User Story 2 ⚠️

- [ ] T044 [P] [US2] Test `apps/files_trashbin/tests/Events/BeforeTrashExpiredEventTest.php`: `Trashbin::expire()` removes nothing when a listener calls `skipExpiry()` and expires as before when none does; the event is not dispatched when a user empties their own trash
- [ ] T045 [P] [US2] Test `apps/files_versions/tests/Events/BeforeVersionsExpiredEventTest.php`: `Storage::expire()` and `Storage::expireOlderThanMaxForUser()` remove nothing when a listener calls `skipExpiry()` and behave as before otherwise
- [ ] T046 [P] [US2] Database test `apps/legal_hold/tests/Service/HoldServiceTest.php`: an account is held iff it has a custodian row with `Custodian.hold_ended_at` null (data-model.md); a hold added after a negative answer in the same process is seen; positive answers are memoised
- [ ] T047 [P] [US2] Database test `apps/legal_hold/tests/Service/CustodianServiceTest.php`: add is one transaction and the account is held when it returns; account must exist and may be disabled; at most once per case; default type from the case; silent refused for owner or member of the same case; `custodian_is_admin` warning; remove ends only this case's hold with `Custodian.end_reason` `removed`; re-adding reactivates the row with a new `Custodian.hold_started_at`; `hold.placed` / `hold.released` audited only for the first and last hold of the account; adding a member with a silent hold in the case is refused
- [ ] T048 [P] [US2] Integration test `apps/legal_hold/tests/Integration/PreservationTest.php` on the real filesystem with trashbin and versions enabled and disabled: every row of the table in research R6 (delete file, delete folder, each overwrite path, trash purge, version purge, expiry), delete with `X-NC-Skip-Trashbin`, 0-byte file, `.part` and `uploads/` ignored, move into another user's shared folder, ownership transfer, version rollback, hold added mid-process, non-held account untouched and costing one query, and refusal of the operation when the copy cannot be written
- [ ] T049 [P] [US2] Integration test `apps/legal_hold/tests/Integration/HoldPeriodTest.php`: overlapping cases with different start times; entitlement `PreservedCopy.preserved_at >= Custodian.hold_started_at` (data-model.md "Entitlement"); cleanup keeps rows another active hold is entitled to and removes the rest and orphaned blobs
- [ ] T050 [P] [US2] Integration test `apps/legal_hold/tests/Integration/ExpiryPauseTest.php`: trash and version expiry skip a held account and run again after the last hold ends
- [ ] T051 [P] [US2] Integration test `apps/legal_hold/tests/Integration/AccountDeletionTest.php`: deleting a held account throws, no other listener ran, account and files are intact, the message does not mention a hold, `legal_hold.account.deletion_refused` is audited; deletion works after release
- [ ] T052 [P] [US2] Unit tests `apps/legal_hold/tests/Controller/CustodianControllerTest.php` (picker: ≥ 2 characters, ≤ 25 results, disabled accounts included, nothing about other holds) and `apps/legal_hold/tests/Command/HeldAccountsTest.php` (columns and `--output` formats of contracts/occ-commands.md); add the custodian endpoints to `apps/legal_hold/tests/Integration/AccessMatrixTest.php`

### Implementation for User Story 2

- [ ] T053 [P] [US2] Create `apps/files_trashbin/lib/Events/BeforeTrashExpiredEvent.php` (`getUser()`, `skipExpiry()`, `shouldExpire()`) and dispatch it at the top of `expire()` in `apps/files_trashbin/lib/Trashbin.php`, returning without expiring when a listener skipped (contracts/occ-commands.md; run `bash build/autoloaderchecker.sh`)
- [ ] T054 [P] [US2] Create `apps/files_versions/lib/Events/BeforeVersionsExpiredEvent.php` and dispatch it at the top of `expire()` and `expireOlderThanMaxForUser()` in `apps/files_versions/lib/Storage.php` (contracts/occ-commands.md; run `bash build/autoloaderchecker.sh`)
- [ ] T055 [P] [US2] Create `apps/legal_hold/lib/Db/Custodian.php` and `apps/legal_hold/lib/Db/CustodianMapper.php` (by `case_id`; active row for case and user; "has active row for user"; active rows of a user with start times) for data-model.md `Custodian.hold_type`, `Custodian.hold_started_at`, `Custodian.hold_ended_at`, `Custodian.end_reason`, `Custodian.notice_state`, `Custodian.notice_error`, `Custodian.notice_sent_at`, `Custodian.last_reminder_at`, `Custodian.acknowledged_at`
- [ ] T056 [P] [US2] Create `apps/legal_hold/lib/Db/PreservedCopy.php` and `apps/legal_hold/lib/Db/PreservedCopyMapper.php` (insert; newest entitled row for user, file ID and hold start; usage per user; rows without an entitled active hold) for data-model.md `PreservedCopy.file_id`, `PreservedCopy.original_path`, `PreservedCopy.reason`, `PreservedCopy.preserved_at`, `PreservedCopy.content_mtime`, `PreservedCopy.size`, `PreservedCopy.sha256`, `PreservedCopy.mimetype`
- [ ] T057 [US2] Create `apps/legal_hold/lib/Service/HoldService.php`: `isHeld(userId)` as one indexed query at call time, memoising positive answers only (research R5; depends on T055)
- [ ] T058 [US2] Create `apps/legal_hold/lib/Service/CustodianService.php`: picker search over all accounts, add, change hold type, remove, list; applies the rules under data-model.md "Custodian → Rules" for `Custodian.user_id`, `Custodian.hold_type`, `Custodian.hold_started_at`, `Custodian.hold_ended_at`, `Custodian.end_reason`; logs `custodian.added`, `custodian.removed`, `hold.type_changed` and audits `hold.placed` / `hold.released` per account (depends on T055, T057)
- [ ] T059 [US2] Refuse adding a team member whose hold in the same case is silent in `apps/legal_hold/lib/Service/CaseService.php` (data-model.md "Custodian → Rules", FR-029)
- [ ] T060 [P] [US2] Create `apps/legal_hold/lib/Storage/PreservedStore.php`: stream content into a temporary appdata file while hashing, then rename to `preserved/<user_id>/<sha256[0:2]>/<sha256>` or discard if the blob exists; open and delete blobs (data-model.md "Preserved copy", research R8)
- [ ] T061 [US2] Create `apps/legal_hold/lib/Storage/PreservationService.php`: given a held account's storage path and a reason from data-model.md `PreservedCopy.reason`, store the blob and insert the row for a file or every file of a folder; throw when the copy cannot be written; track "expiry run in progress" per account (depends on T056, T057, T060)
- [ ] T062 [US2] Create `apps/legal_hold/lib/Storage/PreservationWrapper.php` implementing the table and target-side `moveFromStorage` rule of research R6 for paths under `files/`, `files_trashbin/files/`, `files_trashbin/versions/` and `files_versions/`, failing closed (depends on T061)
- [ ] T063 [US2] Create `apps/legal_hold/lib/Listener/BeforeFileSystemSetupListener.php` adding the wrapper with priority 0 on every mount, and register it in `apps/legal_hold/lib/AppInfo/Application.php` (research R6)
- [ ] T064 [P] [US2] Create `apps/legal_hold/lib/Listener/BeforeTrashExpiredListener.php` and `apps/legal_hold/lib/Listener/BeforeVersionsExpiredListener.php` calling `skipExpiry()` for held accounts and marking the expiry run for others, and register them in `apps/legal_hold/lib/AppInfo/Application.php` (depends on T053, T054, T057)
- [ ] T065 [P] [US2] Create `apps/legal_hold/lib/Listener/BeforeUserDeletedListener.php` registered with the highest priority, throwing `HintException` with a message that does not mention legal hold and auditing `legal_hold.account.deletion_refused` (research R9); register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [ ] T066 [US2] Create nightly `apps/legal_hold/lib/BackgroundJob/CleanupJob.php` applying data-model.md "Preserved copy → Retention (FR-016)" and register it in `apps/legal_hold/appinfo/info.xml`
- [ ] T067 [US2] Create `apps/legal_hold/lib/Controller/CustodianController.php` with `GET /cases/{caseId}/custodian-picker`, `GET`, `POST`, `PUT` and `DELETE /cases/{caseId}/custodians[/{custodianId}]` per contracts/ocs-api.md "Custodians", and add the custodian response type to `apps/legal_hold/lib/ResponseDefinitions.php`
- [ ] T068 [P] [US2] Create `apps/legal_hold/lib/Command/HeldAccounts.php` (`legal_hold:held-accounts`) per contracts/occ-commands.md and register it in `apps/legal_hold/appinfo/info.xml`
- [ ] T069 [P] [US2] Create `apps/legal_hold/src/services/custodians.ts` and `apps/legal_hold/src/components/CustodianPicker.vue` (debounced search, disabled and admin accounts labelled)
- [ ] T070 [US2] Add the custodians tab to `apps/legal_hold/src/views/CaseView.vue`: list with hold type and start, add with hold type choice, admin warning, remove; and Playwright spec `tests/playwright/e2e/legal_hold/custodians.spec.ts` covering add, delete-as-custodian and remove

**Checkpoint**: A hold preserves from the moment the custodian is added. US1 + US2 are the minimum useful product (plan.md delivery slices 1–3)

---

## Phase 5: User Story 3 - Notify custodians, or keep the hold silent (Priority: P2)

**Goal**: Notified custodians get notification and email at once, acknowledge while signed in and receive reminders; silently held custodians can observe no difference

**Independent Test**: Add one custodian with a notified and one with a silent hold; the first receives notice and email and can acknowledge; the second sees no difference anywhere (quickstart scenario 4)

### Tests for User Story 3 ⚠️

- [ ] T071 [P] [US3] Unit test `apps/legal_hold/tests/Service/NoticeServiceTest.php`: notified add sends notification and mail with case name, matter number, notice text (case text, else template) and acknowledge link; text is escaped for mail; no address, disabled account or mailer error sets `Custodian.notice_state` `failed` with a fixed `Custodian.notice_error` and the hold stays active; silent sends nothing; `silent → notified` sends now; `notified → silent`, removal and case close withdraw the notification and set `withdrawn`; the notice contains only its own case's hold date
- [ ] T072 [P] [US3] Unit test `apps/legal_hold/tests/BackgroundJob/ReminderJobTest.php`: reminder after the configured unacknowledged and acknowledged intervals measured from `Custodian.notice_sent_at` / `Custodian.last_reminder_at`; none for silent, ended or withdrawn holds; changed intervals are used
- [ ] T073 [P] [US3] Unit test `apps/legal_hold/tests/Controller/NoticeControllerTest.php`: `GET /notices` lists only the session user's notified, active holds; acknowledge by the custodian stores `Custodian.acknowledged_at` and logs `notice.acknowledged`; acknowledge by anyone else, for a silent or ended hold is the fixed 404
- [ ] T074 [P] [US3] Integration test `apps/legal_hold/tests/Integration/SilentHoldTest.php`: structured comparison of a silently held account and a control account over file listing and WebDAV properties, tags, storage info, notifications, activity, capabilities, navigation entries and `GET /notices`, before and after a team member opens an item's provider data; no difference allowed
- [ ] T075 [P] [US3] Playwright spec `tests/playwright/e2e/legal_hold/notices.spec.ts`: notified custodian sees the notification, opens the notice page and acknowledges; the team sees the acknowledgement time

### Implementation for User Story 3

- [ ] T076 [US3] Create `apps/legal_hold/lib/Service/NoticeService.php`: send after commit through `OCP\Notification\IManager` and `IMailer`, record data-model.md `Custodian.notice_state`, `Custodian.notice_error`, `Custodian.notice_sent_at`, withdraw with `markProcessed`, acknowledge setting `Custodian.acknowledged_at`; logs `notice.sent`, `notice.failed`, `notice.acknowledged` (research R12)
- [ ] T077 [P] [US3] Create `apps/legal_hold/lib/Notification/Notifier.php` rendering the hold notice and reminder as plain text with a link to `/apps/legal_hold/notices/{noticeId}`, and register it in `apps/legal_hold/lib/AppInfo/Application.php`
- [ ] T078 [US3] Call `NoticeService` from `apps/legal_hold/lib/Service/CustodianService.php` on add, on the hold type transitions of data-model.md "Custodian → Hold type transitions" and on removal
- [ ] T079 [P] [US3] Create daily `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` using `reminder_days_unacknowledged` and `reminder_days_acknowledged` (data-model.md "App configuration") and updating `Custodian.last_reminder_at`; register it in `apps/legal_hold/appinfo/info.xml`
- [ ] T080 [US3] Create `apps/legal_hold/lib/Controller/NoticeController.php` with `GET /notices` and `POST /notices/{noticeId}/acknowledge` (`#[CustodianSelf]`) per contracts/ocs-api.md "Notices", add the notice page route `/apps/legal_hold/notices/{noticeId}` to `apps/legal_hold/lib/Controller/PageController.php`, and add both endpoints to `apps/legal_hold/tests/Integration/AccessMatrixTest.php`
- [ ] T081 [P] [US3] Create `apps/legal_hold/src/views/NoticeView.vue` and `apps/legal_hold/src/services/notices.ts`, mounted from `apps/legal_hold/src/notice.ts`: case name, matter number, notice text as plain text, this case's hold date, acknowledge button
- [ ] T082 [US3] Extend the custodians tab in `apps/legal_hold/src/views/CaseView.vue` with notice state, delivery failure reason, acknowledgement time and the hold type switch, and add the case notice text field to the case details form

**Checkpoint**: Notified and silent holds behave as specified; silent holds are covered by an automated comparison

---

## Phase 6: User Story 4 - Search the custodians' data (Priority: P2)

**Goal**: A team member builds one search over the case's custodians and sources; it runs in the background one custodian at a time and is kept as a result set grouped by custodian

**Independent Test**: With two custodians holding known files and calendar entries, run a search with a date range and a term; the result set has exactly the matching items, grouped by custodian, with item references (quickstart scenario 5)

### Tests for User Story 4 ⚠️

- [ ] T083 [P] [US4] Unit test `apps/legal_hold/tests/Item/ItemRefTest.php`: grammar and rejection rules of contracts/export-format.md "Item reference" (split at the first two colons, colons in the item ID, unknown source, invalid user ID characters, empty or > 1,024-byte item ID, whitespace trimming) and a stable SHA-256 hash of the canonical reference
- [ ] T084 [P] [US4] Unit test `apps/legal_hold/tests/Service/FilterValidatorTest.php`: unknown source, property not in the provider's searchable properties, operator not allowed for the property type, depth > 5, > 50 comparisons and malformed trees are rejected; `content` is accepted only when the files provider lists it; valid trees become `ISearchOperator` trees
- [ ] T085 [P] [US4] Database test `apps/legal_hold/tests/Service/SearchServiceTest.php`: a scope naming a non-custodian or ended custodian is rejected and nothing is stored; `"all"` expands to the active custodians; states follow data-model.md `Search.status`; re-run keeps the old rows until the new run finishes; delete removes rows and leaves tags
- [ ] T086 [P] [US4] Database test `apps/legal_hold/tests/BackgroundJob/SearchJobTest.php` with fake providers: one custodian per execution and re-queue; pages of 500; custodian removed before its turn is `skipped`; `AccountUnavailableException`, `SearchTruncatedException` and the `search_row_cap` give `incomplete` with a reason while other custodians complete; `Search.run_no` switches and old rows are deleted at the end
- [ ] T087 [P] [US4] Vitest spec `apps/legal_hold/src/components/FilterBuilder.spec.ts`: builds the filter tree of contracts/ocs-api.md from the sources' property definitions and offers content search only when the source lists it
- [ ] T088 [P] [US4] Add the search endpoints to `apps/legal_hold/tests/Integration/AccessMatrixTest.php` (admin not on the team gets no results; closed case allows reading, refuses create, re-run and delete)

### Implementation for User Story 4

- [ ] T089 [P] [US4] Create value object `apps/legal_hold/lib/Item/ItemRef.php` (parse, format, hash) per contracts/export-format.md "Item reference"
- [ ] T090 [P] [US4] Create `apps/legal_hold/lib/Db/Search.php`, `apps/legal_hold/lib/Db/SearchMapper.php`, `apps/legal_hold/lib/Db/SearchCustodian.php`, `apps/legal_hold/lib/Db/SearchCustodianMapper.php`, `apps/legal_hold/lib/Db/ResultRow.php`, `apps/legal_hold/lib/Db/ResultRowMapper.php` (batch insert, cursor-paged read by search, run and custodian, delete by run) for data-model.md `Search.scope`, `Search.filters`, `Search.status`, `Search.run_no`, `SearchCustodian.status`, `SearchCustodian.reason`, `ResultRow.source`, `ResultRow.item_id`, `ResultRow.item_ref_hash`, `ResultRow.title`, `ResultRow.properties`, `ResultRow.property_errors`
- [ ] T091 [US4] Create `apps/legal_hold/lib/Service/FilterValidator.php`: validate a per-source filter tree against `IAccountScopedSearchProvider::getProperties()` and build the operator tree with `OC\Files\Search\SearchComparison` / `SearchBinaryOperator` (research R2, R13)
- [ ] T092 [US4] Create `apps/legal_hold/lib/Service/SearchService.php`: list sources with properties, create (scope and filters validated before anything is stored), get, list, page rows, re-run, delete; logs `search.run`, `search.rerun`, `search.deleted` (depends on T055, T090, T091)
- [ ] T093 [US4] Create `apps/legal_hold/lib/BackgroundJob/SearchJob.php` as described in research R13, writing `SearchCustodian.status` and `SearchCustodian.reason` and truncating row values to the lengths of data-model.md `ResultRow.item_id` and `ResultRow.title` (longer item IDs are recorded as a property error, not stored cut)
- [ ] T094 [US4] Create `apps/legal_hold/lib/Controller/SearchController.php` with `GET /cases/{caseId}/sources`, `GET` and `POST /cases/{caseId}/searches`, `GET /cases/{caseId}/searches/{searchId}`, `GET …/rows`, `POST …/rerun`, `DELETE` per contracts/ocs-api.md "Search and result sets", and add the response types to `apps/legal_hold/lib/ResponseDefinitions.php`
- [ ] T095 [P] [US4] Create `apps/legal_hold/src/services/searches.ts` and `apps/legal_hold/src/components/FilterBuilder.vue` (scope, sources, per-source filter tree)
- [ ] T096 [US4] Create `apps/legal_hold/src/components/ResultTable.vue` (grouped by custodian, completeness and reason, item reference, source, properties, row selection) and add the searches tab with status polling, re-run and delete to `apps/legal_hold/src/views/CaseView.vue`
- [ ] T097 [US4] Playwright spec `tests/playwright/e2e/legal_hold/search.spec.ts`: build a search, run background jobs, see grouped results

**Checkpoint**: Searches cover only current custodians of the case and report incompleteness per custodian

---

## Phase 7: User Story 5 - Review items in place (Priority: P3)

**Goal**: A reviewer opens an item by reference, sees current state, preview, properties, versions and sharing status, falls back to an entitled preserved copy, downloads the original and tags it for the case

**Independent Test**: Open an item by its reference, tag it *Responsive*, delete the file as the custodian and confirm the item still opens from its preserved copy; a reference to a non-custodian account answers exactly like a missing item (quickstart scenario 6)

### Tests for User Story 5 ⚠️

- [ ] T098 [P] [US5] Unit test `apps/legal_hold/tests/Item/ItemAccessServiceTest.php`: malformed reference, unknown source, non-existent account, account that is not a custodian of this case, ended custodian, custodian of another case only, closed case and actor not on the team all throw the same `ItemNotFoundException`; non-custodian accounts additionally log `item.refused`; a current custodian passes
- [ ] T099 [P] [US5] Unit test `apps/legal_hold/tests/Service/ItemServiceTest.php`: live item from the provider; missing file falls back to the newest preserved copy with `PreservedCopy.preserved_at >= Custodian.hold_started_at` and state `preserved`; a copy from before this case's hold is `unavailable`; versions combine live versions and entitled copies; nothing is written to the item
- [ ] T100 [P] [US5] Database test `apps/legal_hold/tests/Service/TagServiceTest.php`: tag set and removed per case and reference with `ItemTag.tagged_by` and `ItemTag.tagged_at`; tags of case A are not returned for case B; custom tag name limits of data-model.md `Tag.name` and uniqueness per case; tags survive re-run and deletion of a result set
- [ ] T101 [P] [US5] Integration test `apps/legal_hold/tests/Integration/ItemEndpointsTest.php`: hand-crafted references (other account, non-existent account, malformed, extra colons) against view, preview, download and tag return a body identical to that of a missing item; download is `attachment`, `application/octet-stream`, `nosniff`; preview is an image or 404 and never the file itself; `item.opened` and `item.downloaded` are logged; add the item and tag endpoints to `apps/legal_hold/tests/Integration/AccessMatrixTest.php`
- [ ] T102 [P] [US5] Vitest spec `apps/legal_hold/src/utils/itemRef.spec.ts`: client-side parsing and URL encoding of references containing colons, `%` and `/`

### Implementation for User Story 5

- [ ] T103 [P] [US5] Create `apps/legal_hold/lib/Item/ItemNotFoundException.php` and map it to the fixed OCS 404 in `apps/legal_hold/lib/Middleware/CaseAccessMiddleware.php`
- [ ] T104 [US5] Create `apps/legal_hold/lib/Item/ItemAccessService.php` with `authorize(case, itemRef, actor): ItemRef` as the only path from a reference to provider or preserved data (research R4; depends on T055, T089, T103)
- [ ] T105 [P] [US5] Create `apps/legal_hold/lib/Db/ItemTag.php` and `apps/legal_hold/lib/Db/ItemTagMapper.php` (by `case_id`; tags for a list of reference hashes) for data-model.md `ItemTag.item_ref`, `ItemTag.item_ref_hash`, `ItemTag.tagged_by`, `ItemTag.tagged_at`
- [ ] T106 [US5] Create `apps/legal_hold/lib/Service/ItemService.php`: describe, versions, sharing status, preview through `IPreview` and read-only content stream for a live item or entitled preserved copy (research R14; depends on T056, T060, T104); logs `item.opened`, `item.downloaded`
- [ ] T107 [US5] Create `apps/legal_hold/lib/Service/TagService.php`: list and create case tags enforcing data-model.md `Tag.name`, set and remove item tags after `ItemAccessService::authorize`; logs `tag.set`, `tag.removed` (depends on T035, T104, T105)
- [ ] T108 [US5] Create `apps/legal_hold/lib/Controller/ItemController.php` with `GET /cases/{caseId}/item`, `…/item/preview`, `…/item/download`, `PUT` and `DELETE …/item/tags`, all taking `ref` as query or body parameter and carrying `#[UserRateLimit]`, per contracts/ocs-api.md "Items"
- [ ] T109 [P] [US5] Create `apps/legal_hold/lib/Controller/TagController.php` with `GET` and `POST /cases/{caseId}/tags`
- [ ] T110 [US5] Add this case's tags and the `tag` filter to the rows endpoint in `apps/legal_hold/lib/Service/SearchService.php` and `apps/legal_hold/lib/Controller/SearchController.php` by joining on `ResultRow.item_ref_hash` = `ItemTag.item_ref_hash` (data-model.md)
- [ ] T111 [US5] Add the viewer page route `/apps/legal_hold/cases/{caseId}/items/{itemRef}` with requirement `.+` to `apps/legal_hold/lib/Controller/PageController.php`; the page reveals nothing and the API decides
- [ ] T112 [P] [US5] Create `apps/legal_hold/src/utils/itemRef.ts`, `apps/legal_hold/src/services/items.ts` and `apps/legal_hold/src/components/TagChips.vue`
- [ ] T113 [US5] Create `apps/legal_hold/src/views/ItemViewer.vue` (server-rendered preview image or generic icon, properties as text, versions, sharing status, reference, tags, download, *preserved copy* and *unavailable* states; one "not found" view for every refusal), add its route to `apps/legal_hold/src/router/index.ts`, and show tags and open-item links in `apps/legal_hold/src/components/ResultTable.vue`
- [ ] T114 [US5] Playwright spec `tests/playwright/e2e/legal_hold/item-viewer.spec.ts`: open by reference, tag, custodian deletes the file, item opens as preserved copy; uploaded HTML and SVG files execute nothing in the viewer

**Checkpoint**: Item access is bound to the case's current custodians on every route

---

## Phase 8: User Story 6 - Export items with a load file (Priority: P3)

**Goal**: A team member exports a result set (optionally by tag) or a list of references as a ZIP with originals, `loadfile.csv`, `omitted.csv` and `caselog.csv`, downloadable by the team until it expires

**Independent Test**: Export all items tagged *Responsive*, download the ZIP and verify every listed item is present, each checksum matches and exported + omitted equals requested (quickstart scenario 7)

### Tests for User Story 6 ⚠️

- [ ] T115 [P] [US6] Unit test `apps/legal_hold/tests/Export/PathAllocatorTest.php`: path table, per-segment sanitising and the ` (<n>)` uniqueness rule of contracts/export-format.md "Paths of originals", including `..` segments, reserved characters, 255-byte segments keeping the extension, and a live file and preserved copy with the same path
- [ ] T116 [P] [US6] Unit test `apps/legal_hold/tests/Export/CsvWriterTest.php`: every field quoted, `"` doubled, CRLF, header row, UTF-8; values starting with `=`, `+`, `-`, `@`, tab or carriage return get a leading `'`
- [ ] T117 [P] [US6] Unit test `apps/legal_hold/tests/Export/ArchiveBuilderTest.php`: archive layout and the columns of `loadfile.csv`, `omitted.csv` and `caselog.csv` per contracts/export-format.md; `sha256` and `size` equal the bytes in the archive; archives above 4 GiB and above 65,535 entries are readable (ZIP64)
- [ ] T118 [P] [US6] Database test `apps/legal_hold/tests/Service/ExportServiceTest.php`: from a result set with and without tag; from pasted text and arrays with whitespace and empty lines; 50,001 references refused with `too_many_references`; malformed and non-custodian references stored as omitted with `ExportItem.reason` `malformed` / `not_in_case`; download refused after `Export.expires_at` even before cleanup; `export.created` and `export.downloaded` logged
- [ ] T119 [P] [US6] Database test `apps/legal_hold/tests/BackgroundJob/ExportJobTest.php`: item access is checked again at build time; custodian removed meanwhile becomes `not_in_case`; item neither live nor preserved becomes `unavailable`; read failure becomes `read_error` without failing other items; `Export.item_count + Export.omitted_count` equals the number requested; preserved copies honour the case's hold start; expired exports are deleted and marked `expired` by the cleanup job
- [ ] T120 [P] [US6] Add the export endpoints to `apps/legal_hold/tests/Integration/AccessMatrixTest.php` (download allowed on a closed case until expiry; create refused when closed; non-team 404)

### Implementation for User Story 6

- [ ] T121 [US6] Verify with the `3rdparty` submodule checked out that `ZipStreamer` can write ZIP64 to an arbitrary output stream; otherwise use `\ZipArchive` on an `ITempManager` file copied into appdata, and record the outcome in `specs/001-legal-hold-ediscovery/research.md` R15
- [ ] T122 [P] [US6] Create `apps/legal_hold/lib/Db/Export.php`, `apps/legal_hold/lib/Db/ExportMapper.php`, `apps/legal_hold/lib/Db/ExportItem.php`, `apps/legal_hold/lib/Db/ExportItemMapper.php` (batch insert, paged read by status, expired exports) for data-model.md `Export.origin`, `Export.status`, `Export.item_count`, `Export.omitted_count`, `Export.error`, `Export.expires_at`, `ExportItem.item_ref`, `ExportItem.status`, `ExportItem.reason`, `ExportItem.zip_path`, `ExportItem.sha256`, `ExportItem.from_preserved`
- [ ] T123 [P] [US6] Create `apps/legal_hold/lib/Export/PathAllocator.php` per contracts/export-format.md "Paths of originals"
- [ ] T124 [P] [US6] Create `apps/legal_hold/lib/Export/CsvWriter.php` per contracts/export-format.md CSV rules and "Spreadsheet safety"
- [ ] T125 [US6] Create `apps/legal_hold/lib/Export/ArchiveBuilder.php`: stream originals into `exports/<case_id>/<id>.zip` in appdata, hashing the bytes as written, then add `loadfile.csv`, `omitted.csv` and `caselog.csv` (research R15; depends on T121, T123, T124)
- [ ] T126 [US6] Create `apps/legal_hold/lib/Service/ExportService.php`: create from `searchId` (+ `tagId`) or `refs` with the 50,000 limit, running `ItemAccessService::authorize` per reference and storing failures as omitted; list, get with paged omitted items, download with expiry check using `export_retention_days` (data-model.md "App configuration") for `Export.expires_at` (depends on T104, T122)
- [ ] T127 [US6] Create `apps/legal_hold/lib/BackgroundJob/ExportJob.php` re-authorising every item, reading content through `ItemService` and setting data-model.md `Export.status`, `ExportItem.status` and `ExportItem.reason` (depends on T106, T125, T126)
- [ ] T128 [US6] Extend `apps/legal_hold/lib/BackgroundJob/CleanupJob.php` to delete archives past `Export.expires_at` and mark the export `expired`
- [ ] T129 [US6] Create `apps/legal_hold/lib/Controller/ExportController.php` with `GET` and `POST /cases/{caseId}/exports`, `GET /cases/{caseId}/exports/{exportId}` and `…/download` per contracts/ocs-api.md "Exports", and add the response types to `apps/legal_hold/lib/ResponseDefinitions.php`
- [ ] T130 [P] [US6] Create `apps/legal_hold/src/services/exports.ts` and `apps/legal_hold/src/components/ExportDialog.vue` (from result set with optional tag, from ticked rows, from pasted references with a line count and the 50,000 limit)
- [ ] T131 [US6] Add the exports tab (status, counts, omitted list with reasons, expiry, download) to `apps/legal_hold/src/views/CaseView.vue` and Playwright spec `tests/playwright/e2e/legal_hold/export.spec.ts`

**Checkpoint**: Exports are complete, accounted for and never contain data of non-custodians

---

## Phase 9: User Story 7 - Deliver exports to a review platform (Priority: P4)

**Goal**: A team member configures a WebDAV, S3-compatible or Relativity destination, tests it and delivers an export; internal addresses are reachable only for admin-approved hosts, including through redirects

**Independent Test**: Create a destination against a test endpoint, run *Test connection*, deliver an export and see the status; every internal address is refused without a request being sent until an admin approves the host (quickstart scenario 8)

### Tests for User Story 7 ⚠️

- [ ] T132 [P] [US7] Unit test `apps/legal_hold/tests/Delivery/EndpointPolicyTest.php`: `http`, user-info and missing host refused; loopback, private, link-local, unique-local and IPv4-mapped IPv6 forms, `localhost` names and names resolving to mixed public and private addresses refused; same with `allow_local_remote_servers` enabled; approved host allowed only with the on-premises flag, exact lower-case `host[:port]` match per data-model.md `OnPremHost.host`; flag without approval refused
- [ ] T133 [P] [US7] Unit test `apps/legal_hold/tests/Delivery/GuardedHttpClientTest.php`: redirects never followed automatically; each hop checked; at most 5 hops; redirect to an internal address stops with no request; credentials sent only to the configured or an approved host; the vetted address is pinned; `allow_local_address` set only for approved on-premises hosts
- [ ] T134 [P] [US7] Unit test `apps/legal_hold/tests/Delivery/ResponseSanitizerTest.php`: at most 4,096 bytes read, non-printable bytes replaced, secret values masked, HTTP stack exceptions mapped to fixed texts
- [ ] T135 [P] [US7] Database test `apps/legal_hold/tests/Service/DestinationServiceTest.php`: credentials encrypted at rest and absent from every returned value and log entry; changing `Destination.endpoint`, `Destination.type` or `Destination.on_premises` without credentials gives `credentials_required`; endpoint policy applied on save; `destination.added`, `destination.changed`, `destination.removed`, `destination.tested` logged without secrets
- [ ] T136 [P] [US7] Unit tests `apps/legal_hold/tests/Delivery/Adapter/WebDavAdapterTest.php`, `apps/legal_hold/tests/Delivery/Adapter/S3AdapterTest.php`, `apps/legal_hold/tests/Delivery/Adapter/RelativityAdapterTest.php`: request method, URL and authentication for test and deliver; every request goes through `GuardedHttpClient`
- [ ] T137 [P] [US7] Database test `apps/legal_hold/tests/BackgroundJob/DeliveryJobTest.php`: states of data-model.md `Delivery.status`; retry delays 1, 5, 15, 60, 120, 240 … minutes via `Delivery.next_attempt_at`; `failed` 24 h after `Delivery.first_attempt_at`; policy re-checked on every attempt; destination and export of different cases refused; expired export fails the delivery; `Delivery.last_response` sanitised
- [ ] T138 [P] [US7] Add the destination, test and delivery endpoints to `apps/legal_hold/tests/Integration/AccessMatrixTest.php` and assert that no destination response contains a credentials field; unit test `apps/legal_hold/tests/Controller/AdminSettingsControllerTest.php` for the on-premises host endpoints (admin only, delegated manager refused, host normalised)

### Implementation for User Story 7

- [ ] T139 [US7] Verify with the `3rdparty` submodule checked out that the AWS SDK signer can sign a request that is then sent through another client; otherwise restrict S3 delivery as described in research R16, and record the outcome in `specs/001-legal-hold-ediscovery/research.md` R16
- [ ] T140 [P] [US7] Create `apps/legal_hold/lib/Db/Destination.php`, `apps/legal_hold/lib/Db/DestinationMapper.php`, `apps/legal_hold/lib/Db/OnPremHost.php`, `apps/legal_hold/lib/Db/OnPremHostMapper.php`, `apps/legal_hold/lib/Db/Delivery.php`, `apps/legal_hold/lib/Db/DeliveryMapper.php` for data-model.md `Destination.type`, `Destination.endpoint`, `Destination.options`, `Destination.on_premises`, `Destination.credentials`, `OnPremHost.host`, `Delivery.status`, `Delivery.attempts`, `Delivery.first_attempt_at`, `Delivery.next_attempt_at`, `Delivery.last_status`, `Delivery.last_response`; the `Destination` entity never serialises `credentials`
- [ ] T141 [US7] Create `apps/legal_hold/lib/Delivery/EndpointPolicy.php` implementing step 1 of research R16 with `OC\Net\IpAddressClassifier` and `HostnameClassifier`, independent of `allow_local_remote_servers`, returning the vetted addresses (depends on T140)
- [ ] T142 [P] [US7] Create `apps/legal_hold/lib/Delivery/ResponseSanitizer.php` implementing step 4 of research R16
- [ ] T143 [US7] Create `apps/legal_hold/lib/Delivery/GuardedHttpClient.php` implementing steps 2 and 3 of research R16 on `IClientService`; it is the only HTTP client used by the app (depends on T141, T142)
- [ ] T144 [P] [US7] Create `apps/legal_hold/lib/Delivery/Adapter/IDestinationAdapter.php` (`test()`, `deliver()`) and `apps/legal_hold/lib/Delivery/Adapter/WebDavAdapter.php` (`PROPFIND` depth 0; `PUT` with basic auth)
- [ ] T145 [P] [US7] Create `apps/legal_hold/lib/Delivery/Adapter/S3Adapter.php` (`HEAD` bucket; signed `PUT` object sent through `GuardedHttpClient`) following the outcome of T139
- [ ] T146 [P] [US7] Create `apps/legal_hold/lib/Delivery/Adapter/RelativityAdapter.php` (authenticated `GET`; bearer-token HTTPS upload) with the assumed contract isolated behind the interface and flagged for confirmation with the design partner (plan.md "Requirements not fully met")
- [ ] T147 [US7] Create `apps/legal_hold/lib/Service/DestinationService.php`: create, update, delete, list and test; validates data-model.md `Destination.type`, `Destination.endpoint`, `Destination.options`; encrypts `Destination.credentials` with `ICrypto` using `#[SensitiveParameter]` on every carrier; applies the re-entry rule under data-model.md "Destination"; runs `EndpointPolicy` on save and test (depends on T140, T143, T144)
- [ ] T148 [US7] Create `apps/legal_hold/lib/Service/DeliveryService.php` (start a delivery for an export and destination of the same case, list per export) and `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php` with the back-off of research R16 using `IJobList::scheduleAfter`; logs `delivery.started`, `delivery.delivered`, `delivery.failed` and audits `legal_hold.delivery.started` / `legal_hold.delivery.finished`
- [ ] T149 [US7] Create `apps/legal_hold/lib/Controller/DestinationController.php` (`GET`, `POST`, `PUT`, `DELETE /cases/{caseId}/destinations[/{destinationId}]` with password confirmation on create and update, rate-limited `POST …/test`) and `apps/legal_hold/lib/Controller/DeliveryController.php` (`POST` and `GET /cases/{caseId}/exports/{exportId}/deliveries`) per contracts/ocs-api.md "Destinations and deliveries", and add response types without a credentials field to `apps/legal_hold/lib/ResponseDefinitions.php`
- [ ] T150 [US7] Create `apps/legal_hold/lib/Controller/AdminSettingsController.php` with `GET`, `POST` and `DELETE /admin/onprem-hosts[/{id}]` (no `#[NoAdminRequired]`, password confirmation, host stored per data-model.md `OnPremHost.host`, audited as `legal_hold.onprem_host.added` / `legal_hold.onprem_host.removed`)
- [ ] T151 [P] [US7] Create `apps/legal_hold/src/services/destinations.ts`, `apps/legal_hold/src/components/DestinationForm.vue` (write-only credential fields, re-entry when endpoint, type or on-premises flag changes, test result as plain text, `endpoint_not_approved` message) and `apps/legal_hold/src/components/DeliveryStatus.vue`
- [ ] T152 [US7] Add the destinations tab and the deliver action with delivery status on each export to `apps/legal_hold/src/views/CaseView.vue`

**Checkpoint**: Delivery works for public endpoints and approved on-premises hosts only; the endpoint policy tests cover SC-011

---

## Phase 10: User Story 8 - Close the case and release holds (Priority: P4)

**Goal**: Owner or admin closes a case; its holds end, it becomes read-only, and a closed case can be deleted

**Independent Test**: Close a case with two custodians, one also held by another open case; the first account's preserved copies are removed by the next cleanup, the second stays held, the closed case is readable but not changeable (quickstart scenario 9)

### Tests for User Story 8 ⚠️

- [ ] T153 [P] [US8] Database test `apps/legal_hold/tests/Service/CaseCloseDeleteTest.php`: close sets `Case.status` `closed` and `Case.closed_at` and ends every custodian hold with `Custodian.end_reason` `case_closed` in one transaction; pending notices withdrawn; an account also held by another open case stays held; `hold.released` audited only for accounts with no remaining hold; no reopening; delete refused for an open case; delete removes every row with the case ID and the export archives and leaves preserved copies to the cleanup rule; `legal_hold.case.deleted` audited and written to the server log
- [ ] T154 [P] [US8] Extend `apps/legal_hold/tests/Integration/AccessMatrixTest.php` with the close and delete endpoints and a full pass over every endpoint on a closed case (reads allowed, every open-only action 403, delete requires password confirmation)

### Implementation for User Story 8

- [ ] T155 [US8] Add `close()` to `apps/legal_hold/lib/Service/CaseService.php` per data-model.md "Case → State" and `Custodian.hold_ended_at` / `Custodian.end_reason`, calling `NoticeService` to withdraw notices; logs `case.closed`
- [ ] T156 [US8] Add `delete()` to `apps/legal_hold/lib/Service/CaseService.php` removing all rows with the `case_id` across every mapper and the case's export archives in one service call (data-model.md "Relationships", last paragraph)
- [ ] T157 [US8] Add `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}` (password confirmation) to `apps/legal_hold/lib/Controller/CaseController.php`
- [ ] T158 [US8] Add close and delete actions with confirmation for owner and admin, and the read-only presentation of a closed case (write controls hidden according to the permitted actions returned by the API), to `apps/legal_hold/src/views/CaseView.vue` and `apps/legal_hold/src/views/CaseList.vue`; Playwright spec `tests/playwright/e2e/legal_hold/close.spec.ts`

**Checkpoint**: The case lifecycle is complete and releasing one case never removes what another is entitled to

---

## Phase 11: User Story 9 - Administer and audit (Priority: P5)

**Goal**: Instance admins set defaults, approve on-premises platforms, see preservation usage, use the command line, disable the feature with confirmation and find every case action in the audit log

**Independent Test**: Delegate the section to a group and confirm its members can open cases; change template and intervals and confirm new notices use them; confirm case actions appear in the admin audit log (quickstart scenario 10)

### Tests for User Story 9 ⚠️

- [ ] T159 [P] [US9] Extend `apps/legal_hold/tests/Controller/AdminSettingsControllerTest.php`: settings read and write with validation of every key of data-model.md "App configuration"; preservation usage per held account; disable requires `confirm: true`; every `/admin/*` method refused for a delegated manager
- [ ] T160 [P] [US9] Unit tests `apps/legal_hold/tests/Command/CasesTest.php`, `apps/legal_hold/tests/Command/CustodiansTest.php`, `apps/legal_hold/tests/Command/MetricsTest.php`, `apps/legal_hold/tests/Command/DisableTest.php`: columns, `--status` filter, `--output` formats and exit codes of contracts/occ-commands.md; `legal_hold:disable` lists held accounts, asks unless `--confirm`, and leaves preserved blobs and tables in place
- [ ] T161 [P] [US9] Database test `apps/legal_hold/tests/Service/MetricsServiceTest.php`: exactly the aggregate figures of FR-056 and no case name, matter number or user ID in the output
- [ ] T162 [P] [US9] Integration test `apps/legal_hold/tests/Integration/AuditCoverageTest.php`: every operation name in contracts/occ-commands.md "Admin audit log operations" is dispatched by the action that should cause it, with who, case or account, and no credential in any parameter; unit test `apps/legal_hold/tests/Listener/AppDisableListenerTest.php` for `legal_hold.preservation.stopped` with the number of held accounts and the `preservation.interrupted` log entry per open case on re-enable

### Implementation for User Story 9

- [ ] T163 [US9] Add validated writes for the keys of data-model.md "App configuration" to `apps/legal_hold/lib/Service/SettingsService.php`
- [ ] T164 [US9] Extend `apps/legal_hold/lib/Controller/AdminSettingsController.php` with `GET` and `PUT /admin/settings`, `GET /admin/preservation-usage` and `POST /admin/disable` (`confirm: true`, password confirmation) per contracts/ocs-api.md "Administration"
- [ ] T165 [P] [US9] Create `apps/legal_hold/lib/Settings/Admin.php` (not delegatable, renders `apps/legal_hold/templates/settings-admin.php`, provides initial state including whether `admin_audit` is enabled) and register it in `apps/legal_hold/appinfo/info.xml`
- [ ] T166 [P] [US9] Create `apps/legal_hold/lib/Service/MetricsService.php` computing the figures of FR-056 (research R19)
- [ ] T167 [P] [US9] Create `apps/legal_hold/lib/Command/Cases.php`, `apps/legal_hold/lib/Command/Custodians.php` and `apps/legal_hold/lib/Command/Metrics.php` per contracts/occ-commands.md and register them in `apps/legal_hold/appinfo/info.xml`
- [ ] T168 [US9] Create `apps/legal_hold/lib/Command/Disable.php` (`legal_hold:disable [--confirm]`) and `apps/legal_hold/lib/Listener/AppDisableListener.php` auditing `legal_hold.preservation.stopped` and recording the time preservation stopped; on the next enable write `preservation.interrupted` to each open case's log (research R18); register both in `apps/legal_hold/appinfo/info.xml` and `apps/legal_hold/lib/AppInfo/Application.php`
- [ ] T169 [US9] Create `apps/legal_hold/src/views/AdminSettings.vue` and `apps/legal_hold/src/services/admin.ts`, mounted from `apps/legal_hold/src/settings-admin.ts`: defaults, notice template as plain text, reminder intervals, export retention, approved on-premises hosts, preservation usage per account, disable button with held-account list and password confirmation, warning when `admin_audit` is off, and the known limits from plan.md "Requirements not fully met by this plan" that admins must know (unencrypted preserved copies, per-user-key encryption, fixed `trashbin_size`, generic app disabling)
- [ ] T170 [US9] Playwright spec `tests/playwright/e2e/legal_hold/admin.spec.ts`: delegate the section to a group and open a case as a group member; change defaults and see a new case use them; a delegated manager cannot reach the admin page

**Checkpoint**: All nine stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Generated artefacts, static checks and validation on a live instance

- [ ] T171 Generate `apps/legal_hold/openapi.json` and `apps/legal_hold/openapi.json.license` and update the root `openapi.json` with `composer run openapi`; the files must be unchanged on a second run
- [ ] T172 [P] Run `composer run psalm` and fix findings in `apps/legal_hold/lib/`; confirm the only private APIs used are those listed in plan.md "Complexity Tracking"
- [ ] T173 [P] Run `npm run lint -- apps/legal_hold` and `npm test -- apps/legal_hold` and fix findings in `apps/legal_hold/src/`
- [ ] T174 Run `bash build/autoloaderchecker.sh` and confirm `apps/legal_hold/composer/`, `apps/files_trashbin/composer/` and `apps/files_versions/composer/` are up to date; check every new file for its SPDX header against `REUSE.toml`
- [ ] T175 Run `npm run build` and commit the regenerated `dist/` entries for `legal_hold`
- [ ] T176 Run the PHP suites of quickstart.md "Automated checks" on SQLite and PostgreSQL for `apps/legal_hold/tests`, `apps/files_trashbin/tests` and `apps/files_versions/tests`
- [ ] T177 Run `npx playwright test tests/playwright/e2e/legal_hold` and walk through scenarios 1–10 of `specs/001-legal-hold-ediscovery/quickstart.md` on a live instance, noting every deviation
- [ ] T178 [P] Run the performance spot checks of `specs/001-legal-hold-ediscovery/quickstart.md` (SC-013, SC-007) and record the figures in the pull request description
- [ ] T179 Hand the nine "Security decisions to review by hand" of `specs/001-legal-hold-ediscovery/plan.md` to the contributor with the file and test that implements each, for manual verification before submission (gate G9)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User stories (Phases 3–11)**: depend on Foundational, and on each other as listed below
- **Polish (Phase 12)**: depends on the stories being delivered

### User Story Dependencies

```text
Foundational
└── US1 cases and team (P1)
    ├── US2 hold and preservation (P1)
    │   ├── US3 notices and silent holds (P2)
    │   ├── US4 search (P2)
    │   │   └── US5 item viewer and tags (P3)
    │   │       └── US6 exports (P3)
    │   │           └── US7 destinations and delivery (P4)
    │   └── US8 close and delete (P4)   (withdrawing notices needs US3; deleting exports needs US6)
    └── US9 administration (P5)          (commands and usage need US2; on-premises host UI needs US7)
```

- **US1**: only the foundation.
- **US2**: needs cases (US1). T053 and T054 (events in `files_trashbin` and `files_versions`) depend on nothing and can be submitted as their own pull requests at any time.
- **US3**: needs custodians (US2).
- **US4**: needs custodians (US2). Independent of US3.
- **US5**: needs `ItemRef` and the rows endpoint (US4) and preserved copies (US2).
- **US6**: needs item access and `ItemService` (US5) and result sets (US4).
- **US7**: needs exports (US6).
- **US8**: needs US2; if delivered before US3 or US6, T155 and T156 cover only the tables that exist and are completed when those stories land.
- **US9**: can start after US2; T169's on-premises host list needs T150 (US7).

### Within Each User Story

- Tests first; they must fail before the implementation
- Entities and mappers → services → background jobs → controllers → frontend
- A controller is added together with its rows in `AccessMatrixTest.php`

### Parallel Opportunities

- Setup: T003, T004, T005
- Foundational: the test tasks T010–T015 together; T016–T020, T025, T027–T029 together
- After US2: US3, US4, US8 and US9 can be worked on by different people
- Inside each story, tasks marked [P] touch different files

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Database test apps/legal_hold/tests/Service/CaseServiceTest.php"
Task: "Integration test apps/legal_hold/tests/Integration/AccessMatrixTest.php"
Task: "Unit test apps/legal_hold/tests/Listener/UserDeletedListenerTest.php"
Task: "Vitest spec apps/legal_hold/src/store/cases.spec.ts"
Task: "Playwright spec tests/playwright/e2e/legal_hold/cases.spec.ts"

# After CaseService (T036):
Task: "MemberController in apps/legal_hold/lib/Controller/MemberController.php"
Task: "LogController in apps/legal_hold/lib/Controller/LogController.php"
Task: "UserDeletedListener in apps/legal_hold/lib/Listener/UserDeletedListener.php"
Task: "services/cases.ts and views/CaseList.vue"
```

## Parallel Example: User Story 2

```bash
# Independent of each other and of the app:
Task: "BeforeTrashExpiredEvent in apps/files_trashbin (T053)"
Task: "BeforeVersionsExpiredEvent in apps/files_versions (T054)"
Task: "Custodian entity and mapper (T055)"
Task: "PreservedCopy entity and mapper (T056)"
Task: "PreservedStore (T060)"
```

## Parallel Example: User Story 7

```bash
# After GuardedHttpClient (T143):
Task: "WebDavAdapter (T144)"
Task: "S3Adapter (T145)"
Task: "RelativityAdapter (T146)"
Task: "DestinationForm.vue and DeliveryStatus.vue (T151)"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1) → validate with quickstart scenario 1
3. Phase 4 (US2) → validate with quickstart scenarios 2 and 3

US1 alone gives a case container with nothing to hold; the smallest useful release is US1 + US2, "a hold that preserves" (plan.md delivery slices 1–3).

### Incremental Delivery

One pull request per slice of plan.md "Delivery slices", each keeping the app disabled by default:

1. Setup + Foundational + US1
2. T044, T045, T053, T054 as two small pull requests to `files_trashbin` and `files_versions`
3. Rest of US2
4. US3 → 5. US4 → 6. US5 → 7. US6 → 8. US7 → 9. US8 and US9, then Polish

### Parallel Team Strategy

After US2: one developer on US3, one on US4 → US5 → US6 → US7, one on US8 and US9.

---

## Notes

- **Before starting**: `AGENTS.md` asks for a ticket to align with maintainers on a change of this size (plan gate G7). Opening it is the contributor's action; no task here does it.
- **Decisions made while generating this list** (nobody was available to confirm):
  - Tests are included, because plan.md and `AGENTS.md` require them.
  - All 15 tables are created by one migration in the foundation, as data-model.md states, even though the stories are delivered in slices.
  - `SettingsService` (read side), the delegated settings class and `ManagerCheck` are foundational because US1 needs them; the admin write side stays in US9.
  - `legal_hold:held-accounts` is built in US2 so that story can be verified on its own; the other commands stay in US9.
  - The on-premises host API is built in US7 so that story is testable on its own; its settings UI is in US9.
  - A fourth attribute `SignedInOnly` is added for the two endpoints the contract marks "signed in", so that deny-by-default has no exceptions among the OCS controllers.
  - The entity class for a case is `LegalCase`, since `Case` cannot be a PHP class name.
- **Open points inherited from the plan**: Relativity upload contract (T146), ZIP and S3 library behaviour (T121, T139), default notice text from Product (T025), FR-060 and FR-056 partial coverage (plan.md "Requirements not fully met by this plan").
- `.specify/memory/constitution.md` is an unfilled template; the gates applied are those plan.md takes from `AGENTS.md`.
- Commit after each task or logical group, with an `Assisted-by` trailer and no `Signed-off-by` (left to the contributor).
