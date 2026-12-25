---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, occ-commands.md, item-reference-and-exports.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change and plan.md requires test-first work for access control and preservation. Write each test task first and confirm it fails before the implementation tasks of the same story.

**Organization**: Tasks are grouped by user story. The eight delivery slices in plan.md map to phases as: slice 1 = Phase 3 (US1), slice 2 = Phase 4 (US2), slice 3 = Phase 5 (US3) and Phase 6 (US4), slice 4 = Phase 7 (US5), slice 5 = Phase 8 (US6), slice 6 = Phase 9 (US7), slice 7 = Phase 10 (US8), slice 8 = Phase 11 (US9). Each slice should be its own PR (see the FLAG in plan.md: open an upstream discussion ticket first).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US9)
- All paths are relative to the repository root. `app/` below means `apps/legal_hold/`.
- Every new PHP file starts with the SPDX AGPL-3.0-or-later header (`AGENTS.md`). Run `build/autoloaderchecker.sh` after adding PHP files (run it at the end of each slice and again in T109).
- Constrained fields are cited as `data-model.md` plus `table.column`; the canonical constraint lives only in data-model.md.
- Comments in code document the code only, never the process (`AGENTS.md`). Commits use Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by`.

## Path Conventions

- PHP backend: `apps/legal_hold/lib/`, tests in `apps/legal_hold/tests/`
- Vue 3 + TypeScript front end: `apps/legal_hold/src/` (layout of `apps/files_reminders`)
- Core touches: `lib/unstable/Files/Events/`, `apps/files_trashbin/`, `apps/files_versions/`, `core/shipped.json`, `lib/composer/composer/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and tooling

- [X] T001 Create the `apps/legal_hold/` skeleton per plan.md (directories `appinfo`, `lib/{AppInfo,Controller,Db,Service,Storage,Listener,Delivery,BackgroundJob,Command,Notification,Settings,Migration,Exception}`, `src`, `img`, `l10n`, `tests/{Unit,Integration,stress}`) and write `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, namespace `LegalHold`, `min-version`/`max-version` 36, AGPL, name/summary/description, placeholders for settings, commands and background jobs) modelled on `apps/files_reminders/appinfo/info.xml`
- [X] T002 Add `legal_hold` to the `shipped` list in `core/shipped.json` and do not add it to `defaultEnabled` or `alwaysEnabled`
- [X] T003 [P] Add the front-end toolchain for the app (Vue 3, TypeScript, Vitest, `@nextcloud/*` packages already present in the repo's `package.json`; verify every package name against the existing dependencies) following the build config used by `apps/files_reminders` (`package.json` workspace entry or root build config, `tsconfig`, Vitest config) and create `apps/legal_hold/src/main.ts`
- [X] T004 [P] Create `apps/legal_hold/tests/bootstrap.php` and a PHPUnit config in `apps/legal_hold/tests/` that load the server test bootstrap and enable the app, modelled on `apps/files_reminders/tests`
- [X] T005 [P] Add `apps/legal_hold/img/app.svg` and `apps/legal_hold/img/app-dark.svg` icons with SPDX/REUSE entries as required (`REUSE.toml` if used for images)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database, shared services, authorisation base, routing and bootstrap needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Write the migration `apps/legal_hold/lib/Migration/Version1000Date20261224000000.php` (`SimpleMigrationStep`) creating every table of data-model.md with names ≤ 27 characters, the listed unique keys and indexes, and the constrained columns implemented as defined in data-model.md: `legalhold_cases.status`, `legalhold_cases.default_hold_type`, `legalhold_cases.name`, `legalhold_cases.matter_number`, `legalhold_cases.description`, `legalhold_custodians.hold_type`, `legalhold_preserved.reason`, `legalhold_searches.status`, `legalhold_exports.status`, `legalhold_destinations.type`, `legalhold_deliveries.status`, `legalhold_deliveries.last_response`, `legalhold_members` UNIQUE(`case_id`,`uid`), `legalhold_custodians` UNIQUE(`case_id`,`uid`), `legalhold_tags` UNIQUE(`case_id`,`name`)
- [X] T007 [P] Write `apps/legal_hold/tests/Integration/MigrationTest.php` asserting every data-model.md table and unique index exists after the migration (sqlite and pgsql)
- [X] T008 [P] Create `Case`, `Member`, `Custodian`, `HeldAccount` entities and mappers in `apps/legal_hold/lib/Db/` (`CaseEntity.php`, `CaseMapper.php`, `Member.php`, `MemberMapper.php`, `Custodian.php`, `CustodianMapper.php`, `HeldAccount.php`, `HeldAccountMapper.php`) mapped to `legalhold_cases`, `legalhold_members`, `legalhold_custodians`, `legalhold_held`; unique-key violations must surface as a typed exception so concurrent adds yield one row
- [X] T009 [P] Create `Preserved`, `SearchRun`, `SearchCustodian`, `ResultItem` entities and mappers in `apps/legal_hold/lib/Db/` mapped to `legalhold_preserved`, `legalhold_searches`, `legalhold_search_custs`, `legalhold_results`
- [X] T010 [P] Create `ReviewTag`, `ItemTag`, `Export`, `ExportUnresolved`, `Destination`, `Delivery` entities and mappers in `apps/legal_hold/lib/Db/` mapped to `legalhold_tags`, `legalhold_item_tags`, `legalhold_exports`, `legalhold_export_unres`, `legalhold_destinations`, `legalhold_deliveries`
- [X] T011 [P] Create `LogEntry` entity and `LogEntryMapper` in `apps/legal_hold/lib/Db/` for `legalhold_log` exposing only insert and read methods (no update or delete; FR-042)
- [X] T012 [P] Create domain exceptions in `apps/legal_hold/lib/Exception/` (`CaseClosedException`, `NotCustodianException`, `InvalidItemReferenceException`, `SilentMemberConflictException`, `ExportTooLargeException`, `DestinationBlockedException`, `AccessDeniedException`, `CaseNotFoundException`) each carrying the stable code listed in contracts/http-api.md
- [X] T013 [P] Write unit test `apps/legal_hold/tests/Unit/Service/CaseLogServiceTest.php` (append writes actor/action/subject/time; service has no update or delete method; listing is ordered and scoped to the case) and `AdminAuditServiceTest.php` (dispatches `CriticalActionPerformedEvent` with the expected message per FR-041 action)
- [X] T014 Implement `apps/legal_hold/lib/Service/CaseLogService.php` (append-only; FR-040, FR-042) and `apps/legal_hold/lib/Service/AdminAuditService.php` (dispatches `OCP\Log\Audit\CriticalActionPerformedEvent`; FR-041)
- [X] T015 [P] Write unit tests `apps/legal_hold/tests/Unit/Service/CaseAccessServiceTest.php` covering roles from contracts/http-api.md (Manager, Owner, Member, Admin, Custodian): owner/member allowed; instance admin not a member allowed only for case read and log; stranger refused; refusal happens before existence is revealed (403 before 404)
- [X] T016 Implement `apps/legal_hold/lib/Service/CaseAccessService.php` (role resolution; `requireMember`, `requireOwnerOrAdmin`, `requireManager` using `IGroupManager` and the delegated group; closed-case guard `requireOpen` throwing `CaseClosedException`) used by every controller and service
- [X] T017 Create `apps/legal_hold/lib/AppInfo/Application.php` (`IBootstrap`, `APP_ID = 'legal_hold'`) with empty registration hooks to be filled by later stories, and `apps/legal_hold/appinfo/routes.php` with the page route `/` and the OCS route block base `/ocs/v2.php/apps/legal_hold/api/v1`
- [X] T018 [P] Create an OCS error-response helper (stable `code` and `message` body per contracts/http-api.md) in `apps/legal_hold/lib/Controller/ApiErrorTrait.php` mapping the exceptions of T012 to HTTP 400/403/404/409
- [X] T019 [P] Create the front-end shell in `apps/legal_hold/src/`: `App.vue`, router with case list, case view and item viewer routes, an API client module `src/api/client.ts` using `@nextcloud/axios` and `@nextcloud/router`, shared types `src/types.ts`, and `apps/legal_hold/lib/Controller/PageController.php` (authenticated, serves the SPA for `/`, `/cases/{caseId}` and `/cases/{caseId}/items/{itemRef}`)
- [X] T020 Run `build/autoloaderchecker.sh` and commit the generated `apps/legal_hold/composer/` files for the foundational PHP files

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Open a case and build the case team (Priority: P1) 🎯 MVP

**Goal**: Managers open cases, manage the case team and hand over; need-to-know visibility holds.

**Independent Test**: Create a case, add two members (one guest), and verify the case appears in exactly those three users' lists and an instance admin's list, and not in another manager's list.

### Tests for User Story 1 ⚠️ (write first, confirm they fail)

- [X] T021 [P] [US1] Unit tests `apps/legal_hold/tests/Unit/Service/CaseServiceTest.php`: create validates `legalhold_cases.name`, `legalhold_cases.matter_number`, `legalhold_cases.description` per data-model.md; only admins or delegated-group members may create (US1-4); opener becomes owner with status `open`; case-opened entries in case log and admin audit; handover only to a delegated-group member and logs; non-owner member cannot add/remove members, close, delete or hand over (US1-3)
- [X] T022 [P] [US1] Integration test `apps/legal_hold/tests/Integration/CaseVisibilityTest.php`: case list contains exactly owner, members (including a guest) and an instance admin; another manager sees nothing; admin who is not a member can read case and log but gets refusal on items, searches and exports (FR-005); admin self-add as member is logged
- [X] T023 [P] [US1] Controller tests `apps/legal_hold/tests/Unit/Controller/CaseControllerTest.php` and `MemberControllerTest.php`: statuses 403 for no access, 404 only after the access check, 409 on closed case, stable error codes

### Implementation for User Story 1

- [X] T024 [US1] Implement `apps/legal_hold/lib/Service/CaseService.php` (create, list by visibility, get, hand over, member add/remove, admin self-add logging) with validation of `legalhold_cases.name`, `legalhold_cases.matter_number`, `legalhold_cases.description`, `legalhold_cases.default_hold_type` as in data-model.md and the default hold type from settings (`IAppConfig`); logs through `CaseLogService` and `AdminAuditService`
- [X] T025 [US1] Implement `apps/legal_hold/lib/Controller/CaseController.php` (GET/POST `/cases`, GET `/cases/{id}`, POST `/cases/{id}/handover`) and `apps/legal_hold/lib/Controller/MemberController.php` (GET/POST/DELETE `/cases/{id}/members[/{uid}]`) with attributes for CSRF and authenticated-only access; register routes in `apps/legal_hold/appinfo/routes.php`
- [X] T026 [P] [US1] Implement `apps/legal_hold/lib/Controller/LogController.php` (GET `/cases/{id}/log`, Member and Admin) and register its route
- [X] T027 [P] [US1] Implement the delegated section: `apps/legal_hold/lib/Settings/Section.php`, `apps/legal_hold/lib/Settings/DelegatedSection.php` (`IDelegatedSettings`, name "Legal hold & eDiscovery") and declare both in `apps/legal_hold/appinfo/info.xml`; unit test in `apps/legal_hold/tests/Unit/Settings/DelegatedSectionTest.php`
- [X] T028 [P] [US1] Front end: case list and create-case dialog in `apps/legal_hold/src/views/CaseList.vue` and `src/components/CreateCaseDialog.vue` (name, matter number labelled "Matter number", description, default hold type)
- [X] T029 [P] [US1] Front end: case view shell with team tab (add/remove members with account picker, hand over) and log tab in `apps/legal_hold/src/views/CaseView.vue`, `src/components/TeamTab.vue`, `src/components/LogTab.vue`; show the scope limitation text of FR-018 on the case view
- [X] T030 [P] [US1] Vitest component tests `apps/legal_hold/src/components/__tests__/CreateCaseDialog.spec.ts` and `TeamTab.spec.ts` (field validation, owner-only actions hidden for members)
- [ ] T031 [US1] Run the US1 test files and the quickstart scenario 1; run `build/autoloaderchecker.sh`

**Checkpoint**: User Story 1 is fully functional and testable independently

---

## Phase 4: User Story 2 - Place custodians on hold so nothing is lost (Priority: P1)

**Goal**: Held accounts lose nothing on delete, overwrite, trash purge or expiry; holds are immediate and multi-case aware.

**Independent Test**: Add a custodian, delete a file, overwrite another, empty trash, run trash and version expiry; everything is recoverable. Remove the custodian; expiry resumes and cleanup purges copies.

### Tests for User Story 2 ⚠️ (write first, confirm they fail)

- [X] T032 [P] [US2] Unit test `apps/legal_hold/tests/Unit/Service/HoldServiceTest.php`: `isHeld` reads the database each call, fails closed on DB error, `case_count` tracks open cases only (`legalhold_held.case_count`, `legalhold_held.since`), multi-case holds stay held until the last release (FR-012), concurrent add yields one custodian row, removal at zero releases and sets `legalhold_preserved.purge_after`
- [X] T033 [P] [US2] Unit tests `apps/legal_hold/tests/Unit/Storage/PreservingStorageTest.php`: unlink, rmdir (recursive), rename over an existing target, rename out of/inside `files_trashbin`/`files_versions` removal paths, `file_put_contents`, `fopen` write modes, `copy` over existing target, `writeStream`, `touch`/`truncate` each preserve prior content before the operation; no copy for unheld accounts or new files; failure to preserve aborts the operation with a generic exception, logs and notifies admins (FR-016); a delete of a file with identical content and mtime stores one blob and an additional reason row (`legalhold_preserved.reason`)
- [X] T034 [P] [US2] Unit test `apps/legal_hold/tests/Unit/Listener/ExpiryVetoListenerTest.php`: vetoes for held accounts for kinds `trash` and `versions`, does nothing for unheld accounts
- [X] T035 [P] [US2] Tests in `apps/files_trashbin/tests/` and `apps/files_versions/tests/` (existing test directories): expiry of a user is skipped entirely and removes nothing when a listener vetoes `BeforeUserDataExpiryEvent`; normal expiry unchanged without veto
- [X] T036 [P] [US2] Integration test `apps/legal_hold/tests/Integration/HoldLifecycleTest.php`: scenarios US2-1 to US2-8 including disabled custodian, hold on files already in trash/versions (backfill), release at last case, nightly cleanup removing copies and tags (SC-010)
- [X] T037 [P] [US2] Unit tests `apps/legal_hold/tests/Unit/Service/PreservedStoreTest.php` (blob keyed by SHA-256 + file id + mtime, metadata row, `open()` only after `ItemAccessService`/hold check, storage outside user quota) and `MarkerTagTest.php` (notified: visible non-assignable `Legal hold` tag; silent: invisible tag; no tag assigned for instance-admin silent custodians; tags removed when last hold ends; users cannot add or remove it)
- [X] T038 [P] [US2] Stress script `apps/legal_hold/tests/stress/preservation_loop.php` and `apps/legal_hold/tests/stress/README` usage comment block: several concurrent PHP processes performing at least 10,000 deletes/overwrites for a held account, starting immediately after custodian add, then verifying every prior content is recoverable (SC-001)

### Implementation for User Story 2

- [X] T039 [P] [US2] Add the experimental event `lib/unstable/Files/Events/BeforeUserDataExpiryEvent.php` (`NCU\Files\Events`, `getUserId()`, `getKind()` with `trash`|`versions`, `veto()`, `isVetoed()`, `@since 36.0.0`) and regenerate the classmap in `lib/composer/composer/` via `build/autoloaderchecker.sh`
- [X] T040 [US2] Dispatch `BeforeUserDataExpiryEvent` per user and skip the user when vetoed in `apps/files_trashbin/lib/Trashbin.php` (`expire`) and `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php`
- [X] T041 [US2] Dispatch `BeforeUserDataExpiryEvent` per user and skip when vetoed in `apps/files_versions/lib/Storage.php` (`expire`, `expireOlderThanMaxForUser`) and `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`
- [X] T042 [US2] Implement `apps/legal_hold/lib/Service/HoldService.php` (`isHeld(uid)` single indexed query with fail-closed; `addCustodian`, `removeCustodian`, `releaseCase` all transactional with `legalhold_held`; `getMarkerTagIds()`; lookup of held accounts for admins) using the mappers of T008
- [X] T043 [US2] Implement `apps/legal_hold/lib/Service/PreservedStore.php` (stream copy into `IAppData` at `preserved/<custodian-hash>/<id>`, SHA-256 while streaming, metadata via `PreservedMapper`, dedupe per SHA-256 + file id + mtime, `open()`, `markForPurge(uid)`, `purge(uid)`) storing `legalhold_preserved.reason`, `legalhold_preserved.sha256`, `legalhold_preserved.purge_after` per data-model.md
- [X] T044 [US2] Implement `apps/legal_hold/lib/Storage/PreservingStorage.php` (extends `OC\Files\Storage\Wrapper\Wrapper`; intercepts operations listed in research D2; consults `HoldService::isHeld`; fail closed with generic exception, log and admin alert) and register it with `Filesystem::addStorageWrapper` for home storages in `apps/legal_hold/lib/AppInfo/Application.php` with a priority below trashbin/versions
- [X] T045 [P] [US2] Implement `apps/legal_hold/lib/Listener/ExpiryVetoListener.php` and register it for `BeforeUserDataExpiryEvent` in `Application.php`
- [X] T046 [P] [US2] Implement marker tags in `apps/legal_hold/lib/Service/MarkerTagService.php` (`ISystemTagManager` and `ISystemTagObjectMapper`, visible non-assignable tag and invisible silent tag, skip for instance-admin silent custodians, removal when last hold ends) plus the Files filter backed by the app table in `apps/legal_hold/lib/Listener/` and `apps/legal_hold/src/files-filter.ts` for case team and admins
- [X] T047 [US2] Implement `apps/legal_hold/lib/BackgroundJob/BackfillHoldJob.php` (QueuedJob: copies existing trash and version content of a newly held account into the preserved store and applies marker tags)
- [X] T048 [P] [US2] Implement `apps/legal_hold/lib/BackgroundJob/PreservedCleanupJob.php` (nightly TimedJob; deletes preserved rows and blobs with `purge_after` in the past for accounts no longer held, never for held accounts)
- [X] T049 [US2] Implement `apps/legal_hold/lib/Service/CustodianService.php` (add with case-open check, hold type default from the case, concurrent-add handling, remove, removing the custodian's rows from result sets, logging and audit for held/released) and `apps/legal_hold/lib/Controller/CustodianController.php` (GET/POST/PATCH/DELETE `/cases/{id}/custodians[/{uid}]`), plus `apps/legal_hold/lib/Controller/AccountController.php` for GET `/accounts/search` (query ≥ 3 characters, ≤ 25 results, includes disabled accounts; FR-007) citing the picker rules in data-model.md validation rules
- [X] T050 [US2] Implement `apps/legal_hold/lib/Listener/UserDeletedListener.php` (`BeforeUserDeletedEvent`: keep or copy the held account's home content into the preserved store, keep custodian row, mark account unavailable via `legalhold_custodians.unavailable_at`, notify case owner) and register it
- [X] T051 [P] [US2] Front end: custodians tab in `apps/legal_hold/src/components/CustodiansTab.vue` (picker, notice text, hold-type selector, remove, display of the FR-018 limitation) and tests `CustodiansTab.spec.ts`
- [ ] T052 [US2] Run US2 tests on sqlite and pgsql, the stress script and quickstart scenario 2; run `build/autoloaderchecker.sh`

**Checkpoint**: User Stories 1 and 2 work independently (MVP preservation)

---

## Phase 5: User Story 3 - Notified holds with acknowledgement and reminders (Priority: P1)

**Goal**: Notified custodians get an immediate notice, can acknowledge, and receive reminders.

**Independent Test**: Add a notified custodian, verify notification and email arrive, acknowledge, verify the case shows it and the reminder interval becomes 90 days.

### Tests for User Story 3 ⚠️

- [X] T053 [P] [US3] Unit tests `apps/legal_hold/tests/Unit/Service/NoticeServiceTest.php`: notice sent at once with case name, matter number, case text and Acknowledge action; `legalhold_custodians.notice_sent_at` recorded; one notice per case for multi-case custodians; missing email recorded in the case log while the notification is still sent; acknowledge allowed only for the custodian's own session and logged; `legalhold_custodians.acknowledged_at` set
- [X] T054 [P] [US3] Unit tests `apps/legal_hold/tests/Unit/BackgroundJob/ReminderJobTest.php`: 14-day reminders until acknowledged, then 90 days, intervals from settings, not suppressed by out-of-office, silent custodians never reminded, `legalhold_custodians.last_reminder_at` updated, reminders within a day of due date (SC-003)
- [X] T055 [P] [US3] Unit tests `apps/legal_hold/tests/Unit/Notification/NotifierTest.php` and `apps/legal_hold/tests/Unit/Controller/NoticeControllerTest.php` (other users refused; closed case refused)

### Implementation for User Story 3

- [X] T056 [US3] Implement `apps/legal_hold/lib/Service/NoticeService.php` (OCP Notification object type `legal_hold_notice`, object id = custodian row id; email through `IMailer`; text built only from that case's data) and `apps/legal_hold/lib/Notification/Notifier.php` (registered in `Application.php`; filters by hold type)
- [X] T057 [US3] Implement `apps/legal_hold/lib/BackgroundJob/SendNoticeJob.php` (QueuedJob scheduled immediately by `CustodianService` on add and on silent→notified change) and `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` (hourly TimedJob); declare in `info.xml`
- [X] T058 [US3] Implement `apps/legal_hold/lib/Controller/NoticeController.php` (POST `/notices/{custodianId}/acknowledge`, custodian-only) and register route
- [X] T059 [P] [US3] Show notice time and acknowledgement time per custodian in `apps/legal_hold/src/components/CustodiansTab.vue` and extend `CustodiansTab.spec.ts`
- [ ] T060 [US3] Run US3 tests and quickstart scenario 3; run `build/autoloaderchecker.sh`

**Checkpoint**: Notified holds work end to end

---

## Phase 6: User Story 4 - Silent holds that stay silent (Priority: P1)

**Goal**: Silent custodians see no trace of the hold on any surface; silent/member exclusion is enforced.

**Independent Test**: Place an account on silent hold and compare every user-facing surface against an unheld control account.

### Tests for User Story 4 ⚠️

- [X] T061 [P] [US4] Unit tests `apps/legal_hold/tests/Unit/Service/SilentHoldRulesTest.php`: refuse silent custodian who is a member and refuse member who is a silent custodian on both add paths and on hold-type change to silent (`SilentMemberConflictException`); allow notified custodian who is owner or member; silent→notified sends a notice at that moment, notified→silent stops reminders; a notice for one case never mentions another case (US4-5)
- [X] T062 [P] [US4] Integration test `apps/legal_hold/tests/Integration/SilentHoldSurfaceTest.php` comparing a silent custodian against an unheld control across OCS/DAV/Files API responses for notifications, trash and version listings, system tags, quota, activity, sharing and settings (SC-002), including generic storage error when preservation fails
- [X] T063 [P] [US4] Behat scenario `build/integration/features/legal-hold-silent.feature` (with any new step definitions in `build/integration/features/bootstrap/`) for the surface comparison over HTTP

### Implementation for User Story 4

- [X] T064 [US4] Enforce FR-006 in `apps/legal_hold/lib/Service/CaseService.php` (member add) and `apps/legal_hold/lib/Service/CustodianService.php` (custodian add and hold-type PATCH), including notice trigger on silent→notified and reminder stop on notified→silent
- [X] T065 [US4] Ensure no activity, notification, mail or share is produced for silent custodians: audit every listener, notifier and the marker-tag assignment in `apps/legal_hold/lib/` for hold-type checks; make `PreservingStorage` throw only generic errors for silent holds; verify the app registers no UI, settings or navigation entry for non-members in `Application.php`
- [ ] T066 [US4] Run US4 tests and quickstart scenario 4; run `build/autoloaderchecker.sh`

**Checkpoint**: P1 stories complete

---

## Phase 7: User Story 5 - Search custodians' files, calendars and contacts (Priority: P2)

**Goal**: Background searches across custodians and sources produce result sets with stable references and incomplete flags.

**Independent Test**: With two custodians holding known files and events, run a search with a date filter and phrase and verify exact results grouped by custodian.

### Tests for User Story 5 ⚠️

- [X] T067 [P] [US5] Unit tests `apps/legal_hold/tests/Unit/Service/ItemReferenceParserTest.php`: `<provider>:<custodian>:<item>` grammar of contracts/item-reference-and-exports.md, user IDs containing `:`, split resolved against the case's current custodians, malformed references rejected with `invalid_item_reference`
- [X] T068 [P] [US5] Unit tests `apps/legal_hold/tests/Unit/Service/SearchServiceTest.php` and `apps/legal_hold/tests/Unit/BackgroundJob/SearchJobTest.php`: one custodian at a time with chained jobs (`legalhold_searches.status`), scope refused for non-custodians (US5-5), `AccountUnavailableException` and `SearchTruncatedException` produce `legalhold_search_custs.incomplete` with reason, missing provider skipped with reason, content filter unavailable message when no content property, rerun with `supersede` or `keep`, delete removes the set but keeps log entries
- [X] T069 [P] [US5] Integration test `apps/legal_hold/tests/Integration/SearchResultsTest.php`: result rows carry reference, custodian, provider and properties; results are grouped by custodian; SC-005-style data-volume smoke test with a reduced size

### Implementation for User Story 5

- [X] T070 [US5] Implement `apps/legal_hold/lib/Service/ItemReferenceParser.php` per research D9 and the contracts file
- [X] T071 [US5] Implement `apps/legal_hold/lib/Service/SearchService.php` and `apps/legal_hold/lib/BackgroundJob/SearchJob.php` using `NCU\Search\IAccountScopedSearchProviderRegistry` and `IAccountScopedSearchProvider::getProperties()`; store `legalhold_searches.scope`, `legalhold_searches.sources`, `legalhold_searches.filter`, result rows in `legalhold_results`, per-custodian outcomes in `legalhold_search_custs`; log searches run
- [X] T072 [US5] Implement `apps/legal_hold/lib/Controller/SearchController.php` (POST/GET/DELETE `/cases/{id}/searches[/{sid}]`, POST rerun, GET results paginated and grouped, GET `/search/properties`) with member and open-case checks before any work, and register routes
- [X] T073 [P] [US5] Front end: searches tab with filter builder driven by `/search/properties`, progress, grouped results with incomplete badges in `apps/legal_hold/src/components/SearchesTab.vue`, `src/components/FilterBuilder.vue`, `src/components/ResultList.vue`, and Vitest specs for them
- [ ] T074 [US5] Run US5 tests and quickstart scenario 5; run `build/autoloaderchecker.sh`

**Checkpoint**: Search works independently of review and export

---

## Phase 8: User Story 6 - Review items in place (Priority: P2)

**Goal**: Open any item of a current custodian by reference, view, tag, download; all behind one need-to-know check.

**Independent Test**: Open an item by direct link, tag it, delete the file as custodian, reopen it from the preserved copy.

### Tests for User Story 6 ⚠️

- [X] T075 [P] [US6] Unit tests `apps/legal_hold/tests/Unit/Service/ItemAccessServiceTest.php`: order of checks (parse, owner/member, current custodian) before any data is read; non-member (including admin who is not a member) refused; non-custodian account refused with a case-log entry; removed custodian refused; closed case yields read-only handles
- [X] T076 [P] [US6] Authorisation matrix integration test `apps/legal_hold/tests/Integration/AuthorisationMatrixTest.php` over every item endpoint of contracts/http-api.md (view, download, preview, tags) and the search/export entry points: non-members, members referencing non-custodians, admins without membership, custodians themselves; 100% refused (SC-008)
- [X] T077 [P] [US6] Unit tests `apps/legal_hold/tests/Unit/Service/ReviewServiceTest.php` (built-in tags Responsive, Privileged, Not responsive per `legalhold_tags.name`/`legalhold_tags.builtin`, custom tags per case, tag apply/remove logged with actor, time and reference) and `apps/legal_hold/tests/Unit/Controller/ItemControllerTest.php` (current state, preserved-copy fallback for deleted files, download logged, malformed reference message)

### Implementation for User Story 6

- [X] T078 [US6] Implement `apps/legal_hold/lib/Service/ItemAccessService.php` (`resolve(caseId, itemRef, actor)` per research D8, logs refusals) and use it first in every item path
- [X] T079 [US6] Implement `apps/legal_hold/lib/Service/ReviewService.php` and `apps/legal_hold/lib/Controller/ReviewTagController.php` (GET/POST `/cases/{id}/tags`, PUT/DELETE `/cases/{id}/items/{itemRef}/tags/{tagId}`), seeding the built-in tags on case creation in `CaseService`
- [X] T080 [US6] Implement `apps/legal_hold/lib/Controller/ItemController.php` (GET item data with properties, versions for files, sharing status and tags; GET download; GET preview; pages served by `PageController`), resolving live nodes through the custodian's `IRootFolder` and falling back to `PreservedStore::open()`; every open, download and tag writes a case-log entry
- [X] T081 [P] [US6] Front end: item viewer in `apps/legal_hold/src/views/ItemViewer.vue` with preview, properties, versions, sharing status, tag picker, download, and clear "not a valid item reference" and refusal states; Vitest spec
- [ ] T082 [US6] Run US6 tests and quickstart scenario 6; run `build/autoloaderchecker.sh`

**Checkpoint**: Review works independently

---

## Phase 9: User Story 7 - Export with a load file and download (Priority: P2)

**Goal**: Background exports producing a checksum-verified ZIP with natives, load file and case log.

**Independent Test**: Tag items, export Responsive ones, download and verify checksums; paste references with a deleted item, an invalid one and 50,001 lines.

### Tests for User Story 7 ⚠️

- [X] T083 [P] [US7] Unit tests `apps/legal_hold/tests/Unit/Service/ExportServiceTest.php`: source from result set with tag filter or reference list; more than 50,000 lines rejects the whole request (`export_too_large`); unresolved references stored in `legalhold_export_unres` with reasons, rest exported; every reference passes `ItemAccessService`; creation and download logged, creation audited; retention from settings and `legalhold_exports.expires_at` unchanged for existing exports; `legalhold_exports.status` transitions including retryable failure
- [X] T084 [P] [US7] Unit tests `apps/legal_hold/tests/Unit/BackgroundJob/ExportJobTest.php` and `ExportExpiryJobTest.php`: ZIP layout `<custodian>/<path>`, `loadfile.csv` column order and formula-injection quoting, `caselog.csv`, SHA-256 matches bytes in the ZIP, preserved copy exported for a deleted item with its metadata, progress updated, expiry removes ZIP and keeps the record
- [X] T085 [P] [US7] Integration test `apps/legal_hold/tests/Integration/ExportChecksumTest.php`: 1,000-item export with all checksums matching and every item included or listed unresolved (SC-007)

### Implementation for User Story 7

- [X] T086 [US7] Implement `apps/legal_hold/lib/Service/ExportService.php` (validation, reference resolution, record creation, retry) and `apps/legal_hold/lib/Controller/ExportController.php` (POST/GET `/cases/{id}/exports[/{eid}]`, POST retry, GET download) with routes
- [X] T087 [US7] Implement `apps/legal_hold/lib/BackgroundJob/ExportJob.php` (streaming ZIP via the repository's ZIP streaming dependency into `IAppData`, flat memory, SHA-256 computed while writing) and `apps/legal_hold/lib/BackgroundJob/ExportExpiryJob.php`
- [X] T088 [P] [US7] Front end: exports tab with create from result set/tag filter or pasted list, progress, unresolved references, download in `apps/legal_hold/src/components/ExportsTab.vue` and Vitest spec
- [ ] T089 [US7] Run US7 tests and quickstart scenario 7; run `build/autoloaderchecker.sh`

**Checkpoint**: Exports work independently

---

## Phase 10: User Story 8 - Deliver exports to a review platform (Priority: P3)

**Goal**: Deliver exports to WebDAV, S3-compatible and Relativity destinations without SSRF bypass.

**Independent Test**: Test connection and deliver to a local WebDAV test server, then make it fail and verify retries and final status; loopback refused until admin approval.

### Tests for User Story 8 ⚠️

- [X] T090 [P] [US8] Unit tests `apps/legal_hold/tests/Unit/Delivery/SafeHttpClientFactoryTest.php`: no local-address option for non-approved destinations; approved on-premises client bound to the approved host; redirect to another host refused and credentials never forwarded; redirect to internal address from non-approved destination refused
- [X] T091 [P] [US8] Unit tests `apps/legal_hold/tests/Unit/Delivery/WebDavClientTest.php`, `S3ClientTest.php` (SigV4 PUT), `RelativityClientTest.php`: test connection returns status and message truncated per `legalhold_deliveries.last_response`
- [X] T092 [P] [US8] Unit tests `apps/legal_hold/tests/Unit/Service/DestinationServiceTest.php` and `DeliveryServiceTest.php`: endpoint rules from `legalhold_destinations.endpoint` (https, http only when approved on-premises), editing the endpoint clears `legalhold_destinations.on_premises`, `legalhold_destinations.approved_by`, `legalhold_destinations.approved_at`; credentials stored with `ICrypto` and never returned (`legalhold_destinations.credentials`); case members cannot set approval, admin endpoint can; retries with backoff until `legalhold_deliveries.deadline_at`, success ends retrying, `legalhold_deliveries.status` transitions; tests and deliveries logged, deliveries audited

### Implementation for User Story 8

- [X] T093 [US8] Implement `apps/legal_hold/lib/Delivery/SafeHttpClientFactory.php` and the `DestinationClient` interface in `apps/legal_hold/lib/Delivery/DestinationClient.php` per research D13
- [X] T094 [P] [US8] Implement `apps/legal_hold/lib/Delivery/WebDavClient.php`, `apps/legal_hold/lib/Delivery/S3Client.php`, `apps/legal_hold/lib/Delivery/RelativityClient.php` (existing HTTP client only; no new SDK)
- [X] T095 [US8] Implement `apps/legal_hold/lib/Service/DestinationService.php`, `apps/legal_hold/lib/Service/DeliveryService.php`, `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php`, and `apps/legal_hold/lib/Controller/DestinationController.php` (case routes and test endpoint) with the admin-only `PUT /admin/destinations/{did}/on-premises` in `apps/legal_hold/lib/Controller/AdminController.php`; register routes
- [X] T096 [P] [US8] Front end: destinations tab (credentials write-only, on-premises status, test connection) and delivery status on exports in `apps/legal_hold/src/components/DestinationsTab.vue` and `ExportsTab.vue`; admin approval control in the admin settings view; Vitest spec
- [ ] T097 [US8] Run US8 tests and quickstart scenario 8; run `build/autoloaderchecker.sh`

**Checkpoint**: Delivery works independently

---

## Phase 11: User Story 9 - Close, delete and administer (Priority: P3)

**Goal**: Case lifecycle end, admin settings, occ tooling, app-disable guard and telemetry.

**Independent Test**: Close a case with two custodians, one held elsewhere; the other stays held, the case is read-only, the log remains.

### Tests for User Story 9 ⚠️

- [X] T098 [P] [US9] Unit tests `apps/legal_hold/tests/Unit/Service/CaseLifecycleTest.php`: close releases custodians (still-held accounts stay held), sets closure time and read-only state; every mutating service call except delete is refused on closed cases (`case_closed`/409); viewing the log, result sets, tags and unexpired exports still works; delete only for closed cases by owner or admin with audit entry
- [X] T099 [P] [US9] Unit tests `apps/legal_hold/tests/Unit/Settings/AdminSettingsTest.php` and `apps/legal_hold/tests/Unit/Controller/AdminControllerTest.php`: defaults, notice template, reminder intervals and export retention apply to new cases, notices and exports only; GET `/admin/preserved-usage` returns bytes per account from `legalhold_preserved`
- [X] T100 [P] [US9] Unit tests `apps/legal_hold/tests/Unit/Command/ListCasesTest.php`, `ListCustodiansTest.php`, `ListHeldAccountsTest.php` for contracts/occ-commands.md (output formats, exit code 1 for an unknown case, read-only)
- [X] T101 [P] [US9] Unit tests `apps/legal_hold/tests/Unit/Listener/AppDisableGuardTest.php` and `apps/legal_hold/tests/Unit/Service/TelemetryServiceTest.php` (aggregate counts and durations only; no identities or content)

### Implementation for User Story 9

- [X] T102 [US9] Implement close and delete in `apps/legal_hold/lib/Service/CaseService.php` and routes POST `/cases/{id}/close`, DELETE `/cases/{id}` in `CaseController.php`; deleting removes the case's working data and leaves the admin audit entry; `HoldService::releaseCase` marks preserved rows for purge and removes tags when the last hold ends
- [X] T103 [P] [US9] Implement `apps/legal_hold/lib/Settings/AdminSettings.php` (default hold type, notice template, reminder intervals, export retention via `IAppConfig`), `apps/legal_hold/lib/Controller/AdminController.php` (GET/PUT `/admin/settings`, GET `/admin/preserved-usage`) and the admin settings Vue view `apps/legal_hold/src/views/AdminSettings.vue`
- [X] T104 [P] [US9] Implement `apps/legal_hold/lib/Command/ListCases.php`, `ListCustodians.php`, `ListHeldAccounts.php` (`legal-hold:cases`, `legal-hold:custodians`, `legal-hold:held`) and declare them in `apps/legal_hold/appinfo/info.xml`
- [ ] T105 [US9] Implement the app-disable guard (FR-045). First confirm the hook point: inspect `lib/private/App/AppManager.php`, `core/Command/App/Disable.php` and `apps/settings/lib/Controller/AppSettingsController.php`; implement the confirmation (explicit flag on `occ app:disable`, confirmation in the app management UI) with the smallest core change, `apps/legal_hold/lib/Listener/AppDisableGuard.php`, and an admin audit entry on disablement while holds are active; record the chosen hook and exact flag name in research.md D17 and contracts/occ-commands.md
- [X] T106 [P] [US9] Implement `apps/legal_hold/lib/Service/TelemetryService.php` exposing aggregate counts and durations only (FR-046) through the existing opt-in telemetry mechanism
- [X] T107 [P] [US9] Front end: close, delete and handover actions in the case view `apps/legal_hold/src/views/CaseView.vue`, read-only state for closed cases across all tabs, with Vitest coverage
- [ ] T108 [US9] Run US9 tests and quickstart scenario 9; run `build/autoloaderchecker.sh`

**Checkpoint**: All user stories complete

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Release-gating verification and hygiene

- [X] T109 Run `build/autoloaderchecker.sh` and confirm the generated autoload files and `lib/composer/composer/` classmaps are committed and complete
- [X] T110 [P] Confirm every new file has the SPDX AGPL-3.0-or-later header (and REUSE entries for images and any non-code assets) and no garbled characters
- [ ] T111 [P] Add `apps/legal_hold/l10n/` source strings via the project's translation tooling for all user-facing front-end and PHP strings (translation catalogues are generated by the Transifex flow; do not hand-write translations)
- [ ] T112 [P] Run static analysis and lint on the app (`composer run psalm` or the repository's equivalent, `composer run cs:check`, `npm run lint`, `npm run typescript:check`) and fix findings in the app's files only
- [ ] T113 Run the full suites `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests`, plus `apps/files_trashbin` and `apps/files_versions` tests, and the Vitest suite for the app
- [ ] T114 Run the SC-001 stress script (T038), the SC-002 silent-hold comparison (T062/T063) and the SC-008 authorisation matrix (T076) as release gates and record the results in the PR description
- [ ] T115 Walk through all quickstart.md scenarios on a live Nextcloud instance and note remaining manual steps for the contributor (`AGENTS.md` requires the human contributor to validate on a live instance)
- [X] T116 Review the surfaces rule of `AGENTS.md`: confirm the app is intentionally wired only into the authenticated UI (public share pages, Smart Picker and reference widgets are not surfaces, research D14) and that guest accounts use the normal authenticated UI
- [X] T117 Check the PR size per slice and, if any slice approaches several thousand changed lines, split it further before opening it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational only
- **US2 (Phase 4)**: Depends on Foundational; uses the custodian row model, needs US1 `CaseService` and `CaseController` for a case to exist (use factories in tests)
- **US3 (Phase 5)**: Depends on US2 (`CustodianService`)
- **US4 (Phase 6)**: Depends on US1 (members) and US2 (custodians); the notice trigger on hold-type change depends on US3
- **US5 (Phase 7)**: Depends on US2; its `ItemReferenceParser` is reused by US6 and US7
- **US6 (Phase 8)**: Depends on US2 (`PreservedStore`) and US5 (`ItemReferenceParser`)
- **US7 (Phase 9)**: Depends on US6 (`ItemAccessService`, tags) and US5
- **US8 (Phase 10)**: Depends on US7
- **US9 (Phase 11)**: Close and delete depend on US2; telemetry and settings touch US3, US5, US7, US8 data; the disable guard is independent
- **Polish (Phase 12)**: After all desired stories

### Within Each User Story

- Tests first and failing, then entities/services, then controllers and routes, then front end, then the story verification task
- Tasks touching the same file (`CaseService.php`, `CustodianService.php`, `CustodiansTab.vue`, `ExportsTab.vue`, `Application.php`, `routes.php`, `info.xml`) are not parallel with each other

### Parallel Opportunities

- Phase 1: T003, T004, T005
- Phase 2: T007, T008, T009, T010, T011, T012, T013, T015, T018, T019 after T006 (the entity tasks need the migration only for tests)
- US1: T021, T022, T023 together; T026, T027, T028, T029, T030 together after T025
- US2: all test tasks T032 to T038 together; T039 with T043; T045, T046, T048, T051 together
- After US2, the front-end and test work of US3 and US5 can proceed in parallel by different developers

---

## Parallel Example: User Story 2

```bash
# Tests first, together:
Task: "Unit test HoldService in apps/legal_hold/tests/Unit/Service/HoldServiceTest.php"
Task: "Unit tests PreservingStorage in apps/legal_hold/tests/Unit/Storage/PreservingStorageTest.php"
Task: "Unit test ExpiryVetoListener in apps/legal_hold/tests/Unit/Listener/ExpiryVetoListenerTest.php"
Task: "Stress script in apps/legal_hold/tests/stress/preservation_loop.php"

# Then independent implementation files together:
Task: "ExpiryVetoListener in apps/legal_hold/lib/Listener/ExpiryVetoListener.php"
Task: "MarkerTagService in apps/legal_hold/lib/Service/MarkerTagService.php"
Task: "PreservedCleanupJob in apps/legal_hold/lib/BackgroundJob/PreservedCleanupJob.php"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 (US1) then Phase 4 (US2): cases plus preservation is the smallest releasable value (the core legal duty)
3. Stop and validate: US1 and US2 independent tests, SC-001 stress run
4. Phases 5 and 6 (US3, US4) complete the P1 set; do not release holds to design partners without US3/US4 because hold type is a case-level decision

### Incremental Delivery (one PR per slice)

1. Setup + Foundational + US1 (slice 1), with the core ticket opened upstream first
2. US2 (slice 2, includes the small core event change), US3+US4 (slice 3), US5 (slice 4), US6 (slice 5), US7 (slice 6), US8 (slice 7), US9 (slice 8)
3. Each slice must keep earlier slices' tests green and be validated on a live instance by the contributor

### Parallel Team Strategy

After Foundational: one developer on US1 and the front-end shell, one on US2 (wrapper, core event), then US3/US5 split once `CustodianService` exists.

---

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- Verify tests fail before implementing
- Commit after each task or logical group using Conventional Commits and the `Assisted-by` trailer; the contributor adds `Signed-off-by` with `git commit -s`
- Research D17 flags the app-disable hook point as unresolved; T105 resolves it first
- The data-model.md table names (`legalhold_held`, `legalhold_results`, `legalhold_export_unres`) are authoritative where research.md uses slightly different names
