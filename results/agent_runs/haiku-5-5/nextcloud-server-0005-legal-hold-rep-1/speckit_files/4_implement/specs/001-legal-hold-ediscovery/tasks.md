# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires unit or integration tests for every logic change and a regression test for every bug fix, and plan.md's Testing section sets PHPUnit and Vitest coverage per phase. Test tasks sit at the start of each story phase and should be written and seen failing before the implementation they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own. Phases follow spec priority: P1 (US1, US2), then P2 (US3, US4, US5, US7), then P3 (US6).

**Reference**: `data-model.md` is the canonical source for field constraints. Tasks cite it as `` `data-model.md` `Entity.field` `` and do not restate unchanged constraints.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US7)
- Every task names its file path

## Path Conventions

- App root: `apps/legal_hold/` (plan.md, Source Code)
- Unit tests: `apps/legal_hold/tests/Unit/`; integration tests: `apps/legal_hold/tests/Integration/`
- Cross-app changes (separate small PR, first): `lib/public/Files/Events/`, `apps/files_trashbin/`, `apps/files_versions/`
- Run tests with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and tooling. No user story work starts before this phase is done.

- [ ] T001 Create app manifest `apps/legal_hold/appinfo/info.xml` with id `legal_hold`, dependencies on files, dav, systemtags, settings and admin_audit, and the `occ` commands and background jobs to be registered (plan.md, Project Structure)
- [ ] T002 [P] Create `apps/legal_hold/appinfo/routes.php` with the OCS group `/api/v1` and the frontend page route `/apps/legal_hold/` (contracts/rest-api.md, Conventions)
- [ ] T003 Create `apps/legal_hold/lib/AppInfo/Application.php` with service and listener registration stubs (plan.md, Project Structure); depends on T001
- [X] T004 Confirm how core enables bundled apps by default, starting from `lib/private/App/AppManager.php`, and make sure `legal_hold` is not in that default set (FR-046); record the mechanism used in the PR description
- [ ] T005 [P] Inspect the build and test setup of an existing bundled app (for example `apps/files_trashbin`, `apps/files_versions`) and create `apps/legal_hold/package.json` and its build and test configuration using the root pins (`vue` ^3.5.46, `@nextcloud/vue` ^9.15.0, `@nextcloud/files` ^4.1.1); add no new third-party dependency (research.md, D-16, open item 7)
- [ ] T006 [P] Create `apps/legal_hold/README.md` (short admin overview) and the `apps/legal_hold/l10n/` directory (plan.md, Project Structure)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Case tables, the single access-control service and the append-only case log. Every user story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Migration `apps/legal_hold/lib/Migration/Version0001Date20261224000000.php` creating `legal_hold_cases` with the fields of `data-model.md` `Case.name`, `Case.matter_number`, `Case.description`, `Case.owner_uid`, `Case.status`, `Case.default_hold_type`, `Case.created_at`, `Case.closed_at`
- [X] T008 [P] Migration `apps/legal_hold/lib/Migration/Version0002Date20261224000000.php` creating `legal_hold_members` with `data-model.md` `Case member.uid` and `Case member.role`, unique on (`case_id`, `uid`), plus `added_by` and `added_at`
- [X] T009 [P] Migration `apps/legal_hold/lib/Migration/Version0003Date20261224000000.php` creating `legal_hold_case_log` with `data-model.md` `Case log entry.occurred_at`, `Case log entry.actor_uid`, `Case log entry.action`, `Case log entry.subject_type`, `Case log entry.subject_id`, `Case log entry.details`
- [X] T010 [P] Entities and mappers `apps/legal_hold/lib/Db/Case.php`, `CaseMapper.php`, `CaseMember.php`, `CaseMemberMapper.php`, `CaseLogEntry.php`, `CaseLogEntryMapper.php` for the three tables above, with no update or delete method on the log mapper (`data-model.md` `Case log entry`)
- [X] T011 [P] Write failing unit tests for `CaseAccessService` in `apps/legal_hold/tests/Unit/Service/CaseAccessServiceTest.php`: member passes, non-member gets the same 404 body as a missing case, owner-only checks refuse members, instance admin passes (contracts/rest-api.md, Conventions; FR-007)
- [X] T012 Implement `apps/legal_hold/lib/Service/CaseAccessService.php` with `requireMember`, `requireOwner` and `requireAdminOrMember`, called before any work; a missing case and an unauthorised user get the same 404 response (research.md, D-13; FR-007)
- [X] T013 [P] Write failing unit tests for `CaseLogService` in `apps/legal_hold/tests/Unit/Service/CaseLogServiceTest.php`: each record call writes one row with actor, time and subject; no update or delete path exists (data-model.md `Case log entry`)
- [X] T014 Implement `apps/legal_hold/lib/Service/CaseLogService.php` with an append-only `record(caseId, actorUid, action, subjectType, subjectId, details)` written in the caller's transaction (FR-042)
- [X] T015 Implement `apps/legal_hold/lib/Service/CaseService.php` create and get: the name is trimmed and must be non-empty (`data-model.md` `Case.name`), owner is the opener, status starts `open` (FR-001, FR-002); the opener is written as `Case member.role` `owner`
- [X] T016 [P] Frontend shell in `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/App.vue` and `apps/legal_hold/src/services/api.ts` (OCS client with the `OCS-APIRequest` header, standard envelope handling; contracts/rest-api.md, Conventions)
- [ ] T017 Run `build/autoloaderchecker.sh` after the PHP classes above are added (AGENTS.md)

**Checkpoint**: Foundation ready. Case creation, access checks and the case log exist. User stories can start.

---

## Phase 3: User Story 1 - Place custodians on hold and preserve their data (Priority: P1) 🎯 MVP

**Goal**: A case team places custodians on a notified or silent hold. Deleted and overwritten content of held accounts is preserved, trash and version expiry pause for them, and notices go only to notified custodians.

**Independent Test**: Create a case, add one notified and one silent custodian, delete and overwrite files as each. Confirm the earlier content is recoverable by the case team, that trash and version expiry do not remove it, and that only the notified custodian received a notice.

### Cross-app hook (separate small PR, merged before the legal_hold listeners rely on it)

- [X] T018 [US1] Verify expiry call sites (research.md, D-2, open item 4): read `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` and `apps/files_versions/lib/BackgroundJob/ExpireVersions.php` and check whether an event in `lib/public/Files/Events/` already fits; record the result in research.md open item 4
- [X] T019 [P] [US1] Write failing tests in `apps/files_trashbin/tests/` and `apps/files_versions/tests/` showing that expiry skips a user whose `BeforeUserExpiryEvent` was cancelled and runs for every other user
- [X] T020 [US1] Create `lib/public/Files/Events/BeforeUserExpiryEvent.php`, a cancelable event that carries the user ID and is dispatched once per user before that user's expiry (research.md, D-2)
- [ ] T021 [US1] Dispatch `BeforeUserExpiryEvent` per user in `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` and honour cancellation in the expire path of `apps/files_trashbin/lib/Trashbin.php` (FR-015)
- [ ] T022 [US1] Dispatch `BeforeUserExpiryEvent` per user in `apps/files_versions/lib/BackgroundJob/ExpireVersions.php` and honour cancellation in `apps/files_versions/lib/Storage.php` (FR-015)
- [ ] T023 [US1] Run `build/autoloaderchecker.sh` for `lib/public/Files/Events/BeforeUserExpiryEvent.php`

### Tests for User Story 1 (write first, see them fail)

- [X] T024 [P] [US1] Write failing unit tests for `HoldService` in `apps/legal_hold/tests/Unit/Service/HoldServiceTest.php`: `Account hold state.open_case_count` goes 0 to 1 places the hold, back to 0 releases it, a second open case keeps the hold, a closed case releases it (FR-017, US1 scenario 7)
- [X] T025 [P] [US1] Write failing unit tests for `CustodianService` in `apps/legal_hold/tests/Unit/Service/CustodianServiceTest.php`: add notified or silent with the case default, a second active row for the same `Custodian.uid` is refused, hold type change logs `hold_type_changed`, removal sets `Custodian.removed_at` and releases the hold when it was the last open case (FR-009, FR-016)
- [X] T026 [P] [US1] Write failing unit tests for `NoticeService` in `apps/legal_hold/tests/Unit/Service/NoticeServiceTest.php`: a notified custodian gets one notice row, one notification and one email; a silent custodian gets zero rows, zero notifications and zero emails (FR-012, SC-005)
- [X] T027 [P] [US1] Write failing unit tests for `PreservationService` in `apps/legal_hold/tests/Unit/Service/PreservationServiceTest.php`: a copy is written once per SHA-256 to `IAppData`, `Preserved copy.ref_count` tracks references, a copy is made only for a held account, a failed write sets `Preserved copy.failed_reason` and warns the admin rather than dropping silently (spec edge case, FR-013, FR-014)
- [X] T028 [P] [US1] Write failing unit tests for `NoticeReminderJob` in `apps/legal_hold/tests/Unit/BackgroundJob/NoticeReminderJobTest.php`: 14-day reminder for unacknowledged notices, 90-day reminder for acknowledged notices, `Notice and acknowledgement.last_reminder_at` updated, silent custodians never selected (FR-011, SC-005)
- [X] T029 [P] [US1] Write failing unit tests for `ReleaseCleanupJob` in `apps/legal_hold/tests/Unit/BackgroundJob/ReleaseCleanupJobTest.php`: copies with `Preserved copy.ref_count` 0 for released accounts are deleted, a blob still referenced by another row is kept (FR-017, SC-004)
- [X] T030 [P] [US1] Write failing unit tests for `legal_hold:holds:list` and `legal_hold:custodians:list` in `apps/legal_hold/tests/Unit/Command/` covering output columns, `--output=json`, exit code 1 for a missing case, and the `no longer exists` marker (contracts/occ-commands.md)

### Migrations, entities and mappers

- [X] T031 [US1] Migration `apps/legal_hold/lib/Migration/Version0004Date20261224000000.php` creating `legal_hold_custodians` with `data-model.md` `Custodian.uid`, `Custodian.hold_type`, `Custodian.added_by`, `Custodian.added_at`, `Custodian.removed_at`; the active-row uniqueness on (`case_id`, `uid`) is enforced as the data model's "unique while `removed_at` is null" rule (research.md, decision list at the end)
- [X] T032 [P] [US1] Migration `apps/legal_hold/lib/Migration/Version0005Date20261224000000.php` creating `legal_hold_holds` with `data-model.md` `Account hold state.uid` (primary key), `Account hold state.held_since`, `Account hold state.open_case_count`
- [X] T033 [P] [US1] Migration `apps/legal_hold/lib/Migration/Version0006Date20261224000000.php` creating `legal_hold_notices` with `data-model.md` `Notice and acknowledgement.sent_at`, `Notice and acknowledgement.acknowledged_at`, `Notice and acknowledgement.last_reminder_at`, `Notice and acknowledgement.notice_text`, keyed by `case_id` and `custodian_id`
- [X] T034 [P] [US1] Migration `apps/legal_hold/lib/Migration/Version0007Date20261224000000.php` creating `legal_hold_preserved` with `data-model.md` `Preserved copy.uid`, `Preserved copy.file_id`, `Preserved copy.path`, `Preserved copy.sha256`, `Preserved copy.size`, `Preserved copy.reason`, `Preserved copy.preserved_at`, `Preserved copy.ref_count`, `Preserved copy.failed_reason`
- [X] T035 [P] [US1] Entities and mappers in `apps/legal_hold/lib/Db/` for `Custodian.php`, `CustodianMapper.php`, `AccountHold.php`, `AccountHoldMapper.php`, `Notice.php`, `NoticeMapper.php`, `PreservedCopy.php`, `PreservedCopyMapper.php`

### Hold, custodian and notice services

- [X] T036 [US1] Implement `apps/legal_hold/lib/Service/HoldService.php`: place and release, updating `Account hold state.open_case_count` in the same transaction as the custodian change; read through a short-lived cache, invalidated on change (research.md, D-4; FR-017)
- [X] T037 [US1] Implement `apps/legal_hold/lib/Service/CustodianService.php`: add, remove and change hold type, writing `custodian_added`, `custodian_removed`, `hold_type_changed`, `hold_placed`, `hold_released` to the case log through `CaseLogService` (FR-009, FR-042, US7 scenario 5)
- [X] T038 [US1] Implement user search for custodians in `apps/legal_hold/lib/Controller/CustodiansController.php` at `GET /users/search`, matching display name, email and user ID and including disabled accounts (FR-008)
- [X] T039 [US1] Implement `apps/legal_hold/lib/Controller/CustodiansController.php` for `GET`, `POST` (add `uids[]` with `holdType`), `PATCH` (change hold type) and `DELETE` on `/cases/{caseId}/custodians`, each calling `CaseAccessService` first (contracts/rest-api.md)
- [X] T040 [US1] Implement `apps/legal_hold/lib/Notification/Notifier.php` as an `INotifier` with the subject, message and Acknowledge action from contracts/notifications.md
- [X] T041 [US1] Implement `apps/legal_hold/lib/Service/NoticeService.php`: for a notified custodian only, write the `Notice and acknowledgement.notice_text` snapshot and queue the notification and email after the custodian row commits; one notice per case (FR-010, FR-016, contracts/notifications.md)
- [X] T042 [US1] Implement `apps/legal_hold/lib/BackgroundJob/NoticeJob.php` as a `QueuedJob` that sends the notification and the email through `IMailer` and `IEMailTemplate`, and logs `notice_sent` (contracts/notifications.md, Failure handling)
- [X] T043 [US1] Implement the acknowledge endpoint `POST /cases/{caseId}/custodians/{uid}/acknowledge` in `apps/legal_hold/lib/Controller/CustodiansController.php`: only the custodian can acknowledge, a silent custodian is refused, `Notice and acknowledgement.acknowledged_at` is set and `notice_acknowledged` is logged (contracts/notifications.md, Acknowledgement)
- [X] T044 [US1] Implement `apps/legal_hold/lib/BackgroundJob/NoticeReminderJob.php` as a daily `TimedJob` for 14-day and 90-day reminders, with the intervals read from the admin settings (FR-011, FR-044)

### Preservation and listeners

- [X] T045 [US1] Implement `apps/legal_hold/lib/Service/PreservationService.php`: store content as a blob in `IAppData` named by `Preserved copy.sha256`, write the metadata row, keep reference counts, record `failed_reason` and warn the admin when the store is full (FR-013, FR-014, spec edge case)
- [X] T046 [US1] Implement `apps/legal_hold/lib/Listener/BeforeNodeDeletedListener.php`: for a held account, preserve the content before the trash move with `Preserved copy.reason` `deleted` (FR-013)
- [X] T047 [US1] Verify `BeforeNodeWrittenEvent` coverage across WebDAV PUT, web upload, OCS and desktop sync (research.md, D-3, open item 3); record the result in research.md, then implement `apps/legal_hold/lib/Listener/BeforeNodeWrittenListener.php` to preserve the previous content with `Preserved copy.reason` `overwritten` (FR-014). If a write path does not fire the event, the copy moves into the storage layer, and this is noted in the PR
- [X] T048 [US1] Implement `apps/legal_hold/lib/Listener/BeforeUserExpiryListener.php`: cancel `BeforeUserExpiryEvent` for accounts with an `Account hold state` row where `open_case_count` is above 0 (FR-015)
- [X] T049 [US1] Restricted hold tag in `apps/legal_hold/lib/Service/PreservationService.php`: attach a system tag with `userVisible=false` and `userAssignable=false` to files that have preserved copies, and remove it on release (FR-018; research.md, D-5)
- [X] T050 [US1] Release flow in `apps/legal_hold/lib/Service/HoldService.php`: clear the restricted tag immediately on release and leave copies to `ReleaseCleanupJob` (research.md, D-18; FR-017)
- [X] T051 [US1] Implement `apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php` as a nightly `TimedJob` that deletes preserved copies with `Preserved copy.ref_count` 0 for released accounts and their unreferenced blobs (FR-017, SC-004)
- [ ] T052 [US1] Integration tests in `apps/legal_hold/tests/Integration/PreservationIntegrationTest.php`: delete and overwrite as a held account create copies; trash and version expiry leave copies in place; a silent custodian sees no restricted tag (`canUserSeeTag` false) and no notice (SC-002, SC-003, SC-005)

### occ, settings and admin view

- [X] T053 [P] [US1] Implement `apps/legal_hold/lib/Command/HoldsList.php` (`legal_hold:holds:list`) and `apps/legal_hold/lib/Command/CustodiansList.php` (`legal_hold:custodians:list`) per contracts/occ-commands.md and register them in `appinfo/info.xml`
- [ ] T054 [P] [US1] Add the hold notice template, reminder interval and export retention fields to `apps/legal_hold/lib/Settings/Admin.php` and `apps/legal_hold/lib/Controller/AdminController.php` (`GET`/`PUT /admin/settings`), and `GET /admin/preservation-usage` per account (FR-044, contracts/rest-api.md, Admin settings)

### Frontend

- [X] T055 [P] [US1] Write failing Vitest tests for the custodian panel in `apps/legal_hold/src/tests/CustodianPanel.spec.ts`: adding a notified or silent custodian sends the hold type, the panel shows hold type and notice state, no hold indicator is rendered for custodians
- [X] T056 [US1] Implement `apps/legal_hold/src/views/CustodianPanel.vue` with custodian search, hold type selector, change and remove actions

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md, US1).

---

## Phase 4: User Story 2 - Open and run a case with a controlled case team (Priority: P1)

**Goal**: Eligible users open cases; the owner controls members, lifecycle and handover; everyone else gets the same 404 whether or not the case exists.

**Independent Test**: Open a case as a legal-section user, add a member and a guest as member. A third user who is not on the case cannot see the case, its custodians or its items.

### Tests for User Story 2 (write first)

- [X] T057 [P] [US2] Write failing unit tests for `CasesController` in `apps/legal_hold/tests/Unit/Controller/CasesControllerTest.php`: opening a case is refused with 403 and no case is created for a user who is neither admin nor in the legal section (US2 scenario 2); a missing case and a no-access case return the same 404 body
- [X] T058 [P] [US2] Write failing unit tests for `CaseService` lifecycle in `apps/legal_hold/tests/Unit/Service/CaseServiceTest.php`: open sets owner and `open`; close sets `closed` and `Case.closed_at` and releases holds; delete is refused with 409 while `Case.status` is `open`; handover moves owner and keeps the previous owner as member; a member cannot close, delete, hand over or manage members (FR-004, FR-005)
- [X] T059 [P] [US2] Write failing unit tests for `UserDeletedListener` in `apps/legal_hold/tests/Unit/Listener/UserDeletedListenerTest.php`: the member role is removed and `member_removed` logged; preserved copies are kept; custodians of the removed account are flagged `no longer exists` (spec edge cases, D-17)
- [X] T060 [P] [US2] Integration tests in `apps/legal_hold/tests/Integration/CaseAccessIntegrationTest.php`: access matrix across owner, member, guest member, non-member and instance admin; a non-member's requests guessing case IDs and item references return the same 404 (SC-006)

### Implementation

- [X] T061 [US2] Verify guest account representation (research.md, D-13, open item 1): read the user backend and group membership code and record the finding in `specs/001-legal-hold-ediscovery/research.md`; the case team treats guests as ordinary users, and only the role decides what they can do
- [X] T062 [US2] Delegated legal section in `apps/legal_hold/lib/Settings/Admin.php`: implement `IDelegatedSettings` with `#[AuthorizedAdminSetting]`, and register the section when the app is enabled (FR-046; research.md, D-15)
- [X] T063 [US2] Add the open-case check to `apps/legal_hold/lib/Service/CaseAccessService.php` (`canOpenCase`): instance admin or member of the delegated legal section (FR-002)
- [X] T064 [US2] Implement the lifecycle in `apps/legal_hold/lib/Service/CaseService.php`: open with `Case.default_hold_type` from the admin default, close (owner only; `Case.status` to `closed`, `Case.closed_at` set, holds released through `HoldService`, `case_closed` logged), delete (only from `closed`, else 409), handover (owner only; `Case member.role` changes, previous owner kept as `member` if still on the team) (FR-001, FR-002, FR-005; data-model.md state transitions)
- [X] T065 [US2] Implement member management in `apps/legal_hold/lib/Service/CaseService.php`: add any instance account including guests and remove members, keeping exactly one `owner` in `Case member.role`, logging `member_added` and `member_removed` (FR-003)
- [X] T066 [US2] Implement `apps/legal_hold/lib/Controller/CasesController.php` for `GET /cases` (own or member cases, admins all), `POST /cases`, `GET`, `PUT` (refused with 423 when closed), `POST .../close`, `DELETE`, `POST .../handover`, each calling `CaseAccessService` first (contracts/rest-api.md; FR-006)
- [X] T067 [US2] Implement the members endpoints `GET`, `POST` and `DELETE /cases/{caseId}/members` in `apps/legal_hold/lib/Controller/CasesController.php`, owner only (FR-003, FR-004; the plan does not list a separate members controller, so members live here)
- [X] T068 [US2] Implement `apps/legal_hold/lib/Listener/UserDeletedListener.php` with the behaviour tested in T059 (spec edge cases, research.md D-17)
- [X] T069 [US2] Admin settings in `apps/legal_hold/lib/Settings/Admin.php` and `apps/legal_hold/lib/Controller/AdminController.php`: enable state is handled by app management, `default_hold_type` default for new cases (FR-044, contracts/rest-api.md)
- [X] T070 [P] [US2] Implement `apps/legal_hold/lib/Command/CasesList.php` (`legal_hold:cases:list`) per contracts/occ-commands.md with a unit test for its output and `--status` filter, and register it in `appinfo/info.xml`

### Frontend

- [X] T071 [P] [US2] Write failing Vitest tests in `apps/legal_hold/src/tests/CaseList.spec.ts` for the case list showing only the user's cases
- [X] T072 [P] [US2] Implement `apps/legal_hold/src/views/CaseList.vue` (FR-006)
- [X] T073 [P] [US2] Implement `apps/legal_hold/src/views/CaseDetail.vue` with the open-case dialog (name, matter number, description, default hold type), the read-only state when closed, and owner-only close, delete and handover actions (FR-001, FR-004)
- [X] T074 [P] [US2] Add the member panel to `apps/legal_hold/src/views/CaseDetail.vue` with add (guests allowed) and remove, shown for the owner only; the server check remains authoritative (FR-003)

**Checkpoint**: User Stories 1 and 2 both work independently. The MVP is complete here.

---

## Phase 5: User Story 3 - Search the custodians' files, calendars and contacts (Priority: P2)

**Goal**: Background searches across custodians and sources, stored as result sets grouped by custodian, with incomplete custodians marked.

**Independent Test**: Two custodians with matching files and calendar entries. Run a Files and Calendars search with a date range. The result set lists only matches, is grouped by custodian, and marks a custodian incomplete when a source reports unavailable data.

### Tests for User Story 3 (write first)

- [X] T075 [P] [US3] Write failing unit tests for `SearchService` in `apps/legal_hold/tests/Unit/Service/SearchServiceTest.php`: a `selected` scope naming a non-custodian is refused before queueing (US3 scenario 5); one job per (result set, custodian, source); re-run replaces rows; delete removes only the result set and its rows (FR-023)
- [X] T076 [P] [US3] Write failing unit tests for `SearchJob` in `apps/legal_hold/tests/Unit/BackgroundJob/SearchJobTest.php`: an unavailable source marks that custodian `incomplete` with reason `unavailable`; a truncated result marks `truncated`; other custodians are unaffected (FR-021; US3 scenarios 2 and 3)

### Migrations, entities and mappers

- [X] T077 [US3] Migration `apps/legal_hold/lib/Migration/Version0008Date20261224000000.php` creating `legal_hold_searches` with `data-model.md` `Search definition.scope`, `Search definition.scope_uids`, `Search definition.sources`, `Search definition.filters`, `Search definition.created_by`
- [X] T078 [P] [US3] Migration `apps/legal_hold/lib/Migration/Version0009Date20261224000000.php` creating `legal_hold_result_sets` with `data-model.md` `Result set.status` and `Result set.run_count`, plus `started_at` and `completed_at`
- [X] T079 [P] [US3] Migration `apps/legal_hold/lib/Migration/Version0010Date20261224000000.php` creating `legal_hold_result_custodians` with `data-model.md` `Result incompleteness.status`, `Result incompleteness.reason` and `Result incompleteness.checked_at`
- [X] T080 [P] [US3] Migration `apps/legal_hold/lib/Migration/Version0011Date20261224000000.php` creating `legal_hold_result_items` with `data-model.md` `Result item.item_ref`, `Result item.uid`, `Result item.source`, `Result item.item_id`, `Result item.properties` and `Result item.deleted_at_search`, unique on (`result_set_id`, `item_ref`), cascading on result set delete
- [X] T081 [P] [US3] Entities and mappers in `apps/legal_hold/lib/Db/` for search, result set, result custodian and result item

### Verification and implementation

- [X] T082 [US3] Verify provider behaviour (research.md, D-7, open item 6): read `lib/public/Search/IProvider.php` and the Files, Calendars and Contacts providers in `apps/dav/lib/Search/` for account scope, unavailable reporting and result limits; record the result in research.md
- [X] T083 [US3] Implement `apps/legal_hold/lib/Service/SearchService.php`: validate scope and sources, queue one `SearchJob` per (result set, custodian, source) and mark the result set `queued` (FR-019, FR-020)
- [X] T084 [US3] Implement `apps/legal_hold/lib/BackgroundJob/SearchJob.php` as a `QueuedJob`: run one custodian and one source through that custodian's account-scoped `OCP\Search\IProvider`, write `Result item` rows with the selectable properties, and record each `Result incompleteness` outcome (FR-021, FR-022; research.md, D-7)
- [X] T085 [US3] In `apps/legal_hold/lib/BackgroundJob/SearchJob.php`, for the Files source also read `legal_hold_preserved` rows of the custodian and write them with `Result item.deleted_at_search` true (FR-026; research.md, D-8)
- [X] T086 [US3] Mark `Result set.status` `complete` when every job finishes and `cancelled` when the case closes while it runs, with the cancellation logged; wire the cancel into `CaseService` close (spec edge case)
- [X] T087 [US3] Implement `apps/legal_hold/lib/Controller/SearchController.php` for `POST /cases/{caseId}/searches` (400 for a custodian not on the case), `GET` result sets and detail with incomplete reasons, paged `GET` items grouped by custodian, `POST .../rerun` and `DELETE`; each calls `CaseAccessService` first and logs `search_run`
- [X] T088 [P] [US3] Integration test in `apps/legal_hold/tests/Integration/SearchIntegrationTest.php`: two custodians, Files and Calendars with a date range; result lists only matches, grouped by custodian, incomplete custodian marked with its reason

### Frontend

- [X] T089 [P] [US3] Implement `apps/legal_hold/src/views/SearchBuilder.vue` with scope, sources and filters, and the queued state
- [X] T090 [P] [US3] Implement `apps/legal_hold/src/views/ResultSet.vue` grouped by custodian, showing incomplete reasons, re-run and delete actions
- [X] T091 [P] [US3] Write Vitest tests in `apps/legal_hold/src/tests/ResultSet.spec.ts` for grouping and incomplete display

**Checkpoint**: User Story 3 works independently: a search produces a result set on a case.

---

## Phase 6: User Story 4 - Review items in place and tag them (Priority: P2)

**Goal**: Reviewers open an item by its reference in a viewer that shows current state, or the preserved copy if deleted, and tag items per case.

**Independent Test**: Open an item, check preview, metadata, versions and sharing, tag it, download it. Edit it in Files and reopen it to see the newer version. Delete it and confirm it opens from the preserved copy.

### Tests for User Story 4 (write first)

- [X] T092 [P] [US4] Write failing unit tests for `ItemResolver` in `apps/legal_hold/tests/Unit/Service/ItemResolverTest.php`: parse `<source>:<uid>:<item ID>`; a malformed reference is not found; a custodian not on the case is refused; the current node is returned, or the preserved copy when the node is gone; resolution works after the result set that found it is deleted (FR-024, FR-029, SC-010)
- [X] T093 [P] [US4] Write failing unit tests for `ReviewTagService` in `apps/legal_hold/tests/Unit/Service/ReviewTagServiceTest.php`: the latest row wins; a custom tag is stored on the case; a tag set in one case is not visible in another case; each change is logged (US4 scenarios 4 and 6; FR-028)

### Migrations, entities and services

- [X] T094 [US4] Migration `apps/legal_hold/lib/Migration/Version0012Date20261224000000.php` creating `legal_hold_tags` with `data-model.md` `Review tag.item_ref`, `Review tag.tag`, `Review tag.set_by` and `Review tag.set_at`
- [X] T095 [P] [US4] Migration `apps/legal_hold/lib/Migration/Version0013Date20261224000000.php` creating `legal_hold_case_tags` with `case_id`, `name` and `created_by`, the case tag list described under `data-model.md` `Review tag`
- [X] T096 [P] [US4] Entities and mappers in `apps/legal_hold/lib/Db/` for review tags and case tags
- [X] T097 [US4] Implement `apps/legal_hold/lib/Service/ItemResolver.php`: parse the reference, check the custodian is on the case, resolve the current node by file ID through `IRootFolder`, fall back to the preserved copy (research.md, D-9)
- [X] T098 [US4] Implement `apps/legal_hold/lib/Service/ReviewTagService.php`: set and remove the current tag per (`case_id`, `item_ref`) with `Review tag.tag` values `Responsive`, `Privileged`, `Not responsive` or a case custom tag; log each change (FR-028)
- [ ] T099 [US4] Implement `apps/legal_hold/lib/Controller/ItemController.php` for `GET /cases/{caseId}/items/{itemRef}` (preview, properties, versions, sharing, tags, and `state: deleted` for a preserved copy; FR-025, FR-026) and log `item_opened`; each call uses `CaseAccessService` and `ItemResolver`
- [X] T100 [US4] In `apps/legal_hold/lib/Controller/ItemController.php` add `GET .../download` (original file, logged as `item_downloaded`; FR-027) and the tag endpoints `PUT` and `DELETE .../tag`, plus `GET` and `POST /cases/{caseId}/tags` (contracts/rest-api.md)
- [ ] T101 [P] [US4] Integration test in `apps/legal_hold/tests/Integration/ItemViewerIntegrationTest.php`: after an edit the viewer shows the new version; after a delete it shows the preserved copy labelled deleted; a tag from one case does not appear in another case (US4 independent test)

### Frontend

- [ ] T102 [US4] Implement `apps/legal_hold/src/views/ItemViewer.vue` with preview, metadata, versions, current sharing, review tags and download
- [X] T103 [P] [US4] Write Vitest tests in `apps/legal_hold/src/tests/ItemViewer.spec.ts` for the tag buttons showing the latest tag and the deleted label

**Checkpoint**: User Story 4 works independently: items open and are tagged per case.

---

## Phase 7: User Story 5 - Export a production with a load file (Priority: P2)

**Goal**: Background ZIP exports of natives in custodian folders, a `loadfile.csv` with checksums and tags, and `caselog.csv`, downloadable for 30 days.

**Independent Test**: Export items tagged `Responsive` from a result set. Check that natives are in custodian folders, the load file has one row per item with each SHA-256, and the case log is included. Export the same references through "Export selected" and get the same items.

### Tests for User Story 5 (write first)

- [X] T104 [P] [US5] Write failing unit tests for `LoadFileWriter` in `apps/legal_hold/tests/Unit/Export/LoadFileWriterTest.php`: header and column order from contracts/export-package.md; RFC 4180 quoting of commas, quotes and newlines; `not found` rows with empty path and sha256; header-only file for an empty export
- [X] T105 [P] [US5] Write failing unit tests for `CaseLogCsvWriter` in `apps/legal_hold/tests/Unit/Export/CaseLogCsvWriterTest.php` for the column set in contracts/export-package.md and empty `details`
- [X] T106 [P] [US5] Write failing unit tests for `ZipPackager` in `apps/legal_hold/tests/Unit/Export/ZipPackagerTest.php`: natives under `natives/<uid>/<path>/`; two items with the same path get distinct names with the item ID appended; no native is overwritten
- [X] T107 [P] [US5] Write failing unit tests for `ExportService` in `apps/legal_hold/tests/Unit/Service/ExportServiceTest.php`: references are trimmed, blank lines ignored, duplicates exported once; more than 50,000 non-blank entries refused before the export is created (413; US5 scenario 3); unknown references go to `Export.not_found_refs`; `Export.expires_at` is 30 days after creation
- [X] T108 [P] [US5] Write failing unit tests for `ExportJob` in `apps/legal_hold/tests/Unit/BackgroundJob/ExportJobTest.php`: a native whose SHA-256 differs after writing fails the export; current state is used unless the item is deleted, then the preserved copy (FR-034); a cancelled case stops the job

### Migration, entities and implementation

- [X] T109 [US5] Migration `apps/legal_hold/lib/Migration/Version0014Date20261224000000.php` creating `legal_hold_exports` with `data-model.md` `Export.source_type`, `Export.source_ref`, `Export.tag_filter`, `Export.reference_list`, `Export.not_found_refs`, `Export.status`, `Export.blob_name`, `Export.archive_sha256`, `Export.archive_size`, `Export.item_count`, `Export.created_by`, `Export.created_at`, `Export.expires_at`, `Export.downloaded_at`
- [X] T110 [P] [US5] Entities and mappers `apps/legal_hold/lib/Db/Export.php` and `ExportMapper.php`
- [X] T111 [US5] Implement `apps/legal_hold/lib/Export/LoadFileWriter.php` per contracts/export-package.md (FR-033)
- [X] T112 [P] [US5] Implement `apps/legal_hold/lib/Export/CaseLogCsvWriter.php` per contracts/export-package.md (FR-042)
- [X] T113 [US5] Implement `apps/legal_hold/lib/Export/ZipPackager.php` on `ZipArchive` (`ext-zip`) writing the natives layout and the name-collision rule in contracts/export-package.md (research.md, D-10)
- [X] T114 [US5] Implement `apps/legal_hold/lib/Service/ExportService.php`: queue from a result set with an optional `Export.tag_filter`, or from a reference list stored in `Export.reference_list` with the 50,000 limit and `Export.not_found_refs` (FR-030, FR-031)
- [X] T115 [US5] Implement `apps/legal_hold/lib/BackgroundJob/ExportJob.php` as a `QueuedJob`: build the archive in `IAppData`, verify every native's SHA-256 after writing, set `Export.archive_sha256`, `Export.archive_size`, `Export.item_count` and `Export.status` (FR-032, FR-033, FR-034; SC-009)
- [ ] T116 [US5] Verify export memory and time for 50,000 small files with `ZipArchive` (research.md, D-10, verify first); if it is too slow, chunk into several archives and record that on the export
- [X] T117 [P] [US5] Implement `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php` as a daily `TimedJob` that sets `Export.status` to `expired` and removes the blob after `Export.expires_at` (FR-032)
- [X] T118 [US5] Implement `apps/legal_hold/lib/Controller/ExportController.php` for `POST /cases/{caseId}/exports` (from a result set), `POST .../exports/references` (413 above the limit), `GET` list with status and expiry, and `GET .../download` (410 after expiry; logged as `export_downloaded` and in the admin audit log); each call uses `CaseAccessService` first and logs `export_created`
- [X] T119 [US5] Cancel running exports when the case closes in `apps/legal_hold/lib/Service/CaseService.php`, mark `Export.status` `cancelled` and log it (contracts/rest-api.md, close)
- [X] T120 [P] [US5] Integration test in `apps/legal_hold/tests/Integration/ExportIntegrationTest.php`: export of `Responsive`-tagged items; each native's SHA-256 matches the load file row; the case log CSV is in the archive (SC-009)

### Frontend

- [X] T121 [P] [US5] Implement `apps/legal_hold/src/views/Exports.vue` with export from result set and tag filter, the "Export selected" reference paste, status, expiry and download
- [X] T122 [P] [US5] Write Vitest tests in `apps/legal_hold/src/tests/Exports.spec.ts` for the reference list limit message

**Checkpoint**: User Story 5 works independently: exports build in the background and download within 30 days.

---

## Phase 8: User Story 7 - Keep a defensible case log (Priority: P2)

**Goal**: Every action in FR-042 is logged with actor, time and subject; admin audit receives the FR-043 subset; the log is viewable and exportable.

**Independent Test**: Perform each kind of action on a test case and confirm each appears in the case log with the right actor, time and subject, and that the admin audit log has the FR-043 subset.

### Tests for User Story 7 (write first)

- [X] T123 [P] [US7] Write failing integration tests in `apps/legal_hold/tests/Integration/CaseLogIntegrationTest.php` covering every action listed in FR-042 and asserting one entry each with actor, time and subject (SC-008; some actions depend on US6 and are completed there)
- [X] T124 [P] [US7] Write failing unit tests for the admin audit mapping in `apps/legal_hold/tests/Unit/Service/CaseLogAdminAuditTest.php`: only the FR-043 actions are sent to the admin audit logger, with the context keys that `admin_audit` expects (research.md, D-14)

### Implementation

- [X] T125 [US7] Verify the `admin_audit` logger entry point and context keys (research.md, D-14, open item 2) by reading `apps/admin_audit/lib/AuditLogger.php`; record the result in research.md
- [X] T126 [US7] Implement the FR-043 mapping in `apps/legal_hold/lib/Service/CaseLogService.php` (case opened, closed, deleted, handed over; custodian added and removed; hold placed and released; export created; delivery) through the existing logger
- [X] T127 [US7] Add any missing log calls across the services built in earlier phases so that every FR-042 action is written once (member changes, notices sent and acknowledged, searches, items opened and downloaded, tags, exports, destinations)
- [X] T128 [US7] Implement `apps/legal_hold/lib/Controller/CaseLogController.php` for `GET /cases/{caseId}/log` (paged) and `GET /cases/{caseId}/log.csv` (the same format as `caselog.csv`), visible to members and admins; calls `CaseAccessService` first
- [X] T129 [P] [US7] Implement `apps/legal_hold/src/views/CaseLog.vue` with a paged view of the log

**Checkpoint**: User Story 7 is complete. The log is complete for all actions except the destination and delivery actions, which finish in User Story 6.

---

## Phase 9: User Story 6 - Deliver an export to a review platform (Priority: P3)

**Goal**: Destinations for WebDAV, S3-compatible and Relativity with encrypted credentials, an outbound guard against internal addresses, Test connection, and delivery retries for 24 hours.

**Independent Test**: Add a destination, run Test connection against a test endpoint, deliver an export and confirm the archive is on the endpoint. Make the endpoint unavailable and confirm retries are scheduled and shown.

### Tests for User Story 6 (write first)

- [X] T130 [P] [US6] Write failing unit tests for `OutboundHttpGuard` in `apps/legal_hold/tests/Unit/Destination/OutboundHttpGuardTest.php`: an internal address is refused unless `Destination.on_premises` is true (FR-038); a redirect to an internal host is refused on that hop (FR-040); the resolved IP is checked, not only the host name (research.md, D-11)
- [X] T131 [P] [US6] Write failing unit tests for the delivery schedule in `apps/legal_hold/tests/Unit/Service/DeliveryServiceTest.php`: backoff of 1, 5, 15, 30 and 60 minutes then hourly; `Delivery.first_failed_at` starts the 24-hour window; `Delivery.status` becomes `failed` after 24 hours; `Delivery.last_response` keeps only the first 4 KB (FR-041)
- [X] T132 [P] [US6] Write failing unit tests for `DestinationService` in `apps/legal_hold/tests/Unit/Service/DestinationServiceTest.php`: credentials are stored encrypted with `ICrypto` in `Destination.credentials_encrypted` and never returned; `Destination.on_premises` defaults to false; `destination_added` logged
- [X] T133 [P] [US6] Write failing unit tests for the three adapters in `apps/legal_hold/tests/Unit/Destination/`: Test connection returns the HTTP status and the first 4 KB of the response (FR-039)

### Migrations, entities and implementation

- [X] T134 [US6] Migration `apps/legal_hold/lib/Migration/Version0015Date20261224000000.php` creating `legal_hold_destinations` with `data-model.md` `Destination.type`, `Destination.name`, `Destination.endpoint`, `Destination.on_premises`, `Destination.credentials_encrypted`, `Destination.created_by`, `Destination.created_at`
- [X] T135 [P] [US6] Migration `apps/legal_hold/lib/Migration/Version0016Date20261224000000.php` creating `legal_hold_deliveries` with `data-model.md` `Delivery.status`, `Delivery.attempts`, `Delivery.first_failed_at`, `Delivery.next_attempt_at`, `Delivery.last_http_status`, `Delivery.last_response`, `Delivery.delivered_at`
- [X] T136 [P] [US6] Entities and mappers `apps/legal_hold/lib/Db/Destination.php`, `DestinationMapper.php`, `Delivery.php`, `DeliveryMapper.php`
- [X] T137 [US6] Verify `IRemoteHostValidator` coverage of private ranges and DNS rebinding (research.md, D-11, open item 5); record the result in research.md; the guard resolves the IP itself if the validator does not
- [X] T138 [US6] Implement `apps/legal_hold/lib/Destination/OutboundHttpGuard.php`: check each request and each redirect hop, follow redirects manually through `IClientService`, and refuse internal addresses unless on-premises (FR-037, FR-038, FR-040)
- [X] T139 [US6] Implement `apps/legal_hold/lib/Destination/DestinationAdapter.php` interface with `testConnection` and `upload`
- [X] T140 [P] [US6] Implement `apps/legal_hold/lib/Destination/WebDavAdapter.php` for `DestinationAdapter`
- [X] T141 [P] [US6] Implement `apps/legal_hold/lib/Destination/S3CompatibleAdapter.php` for `DestinationAdapter`
- [X] T142 [P] [US6] Implement `apps/legal_hold/lib/Destination/RelativityAdapter.php` for `DestinationAdapter`
- [X] T143 [US6] Implement `apps/legal_hold/lib/Service/DestinationService.php`: create and update with `ICrypto`, credentials write-only, `destination_added` logged (FR-035, FR-036)
- [X] T144 [US6] Implement the delivery schedule and state in `apps/legal_hold/lib/Service/DeliveryService.php` per the tests in T131 (FR-041; research.md, D-12)
- [X] T145 [US6] Implement `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php` as a `QueuedJob` that uploads the archive and records the response (FR-040, FR-041)
- [X] T146 [US6] Implement `apps/legal_hold/lib/BackgroundJob/DeliveryRetryJob.php` as a `TimedJob` every 5 minutes that picks up due deliveries (`Delivery.next_attempt_at`)
- [X] T147 [US6] Implement `apps/legal_hold/lib/Controller/DestinationController.php` for `GET`, `POST`, `PUT`, `DELETE` on destinations and `POST .../test` (refused for internal addresses unless on-premises; response within 30 s for responsive endpoints; SC-011; FR-039)
- [X] T148 [US6] Add `POST` and `GET /cases/{caseId}/exports/{exportId}/deliveries` to `apps/legal_hold/lib/Controller/ExportController.php`, logging `delivery_made` and showing status and last response on the export (FR-041)
- [X] T149 [P] [US6] Integration test in `apps/legal_hold/tests/Integration/DeliveryIntegrationTest.php`: delivery reaches a test endpoint; an unavailable endpoint schedules retries and shows their status (US6 independent test)

### Frontend

- [X] T150 [P] [US6] Implement `apps/legal_hold/src/views/Destinations.vue` with add, Test connection (status and response shown), and no credential display after save
- [X] T151 [P] [US6] Show delivery status and last response on the export in `apps/legal_hold/src/views/Exports.vue`
- [X] T152 [P] [US6] Write Vitest tests in `apps/legal_hold/src/tests/Destinations.spec.ts` that credentials are never rendered after save

**Checkpoint**: All user stories are functional.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Telemetry, hygiene and live-instance validation

- [X] T153 Implement `apps/legal_hold/lib/Telemetry/Reporter.php` for opt-in metrics (open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, deliveries per destination type) with unit tests (FR-047)
- [ ] T154 [P] Run `build/autoloaderchecker.sh` for every new PHP file in `apps/legal_hold/` and `lib/public/Files/Events/` (AGENTS.md)
- [ ] T155 [P] Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold`, then fix failures
- [X] T156 [P] Check every new file under `apps/legal_hold/` and `lib/public/Files/Events/BeforeUserExpiryEvent.php` for an SPDX `AGPL-3.0-or-later` header, and that no garbled characters or dead code remain (AGENTS.md)
- [ ] T157 [P] Verify SC-007 in a staging run with `apps/legal_hold/tests/Integration/SearchIntegrationTest.php` as the base: 10 custodians and 3 sources, measuring the time to a complete result set (research.md, D-7)
- [ ] T158 Run quickstart.md on a live Nextcloud 36 instance for User Stories 1 to 7 and record the results in the PR descriptions
- [ ] T159 Update research.md open items 1 to 7 with the findings recorded by T018, T047, T061, T082, T125, T137 and T116

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 9)**: Depend on Foundational. US1 and US2 are P1 and come first. US3, US4, US5 and US7 are P2. US6 is P3 and depends on US5 exports.
- **Polish (Final Phase)**: Depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational. Its cross-app hook (T018 to T023) is a separate PR that merges first.
- **US2 (P1)**: Depends on Foundational. It shares `CaseService` with US1's release path (`HoldService`), so it integrates with US1 at the release step.
- **US3 (P2)**: Depends on US1 (holds, preserved copies for the Files preserved-search path) and US2 (case access).
- **US4 (P2)**: Depends on US3 (result rows) and US1 (preserved copies for deleted items).
- **US5 (P2)**: Depends on US3 and US4 (review tags, item references).
- **US7 (P2)**: Logging is written as each story is built; this phase completes and verifies it.
- **US6 (P3)**: Depends on US5 (exports and archives to deliver).

### Within Each User Story

- Tests before implementation
- Migrations and entities before services
- Services before controllers
- Backend before frontend

### Parallel Opportunities

- Setup: T002, T005 and T006 run in parallel
- Foundational: T008 to T010 and T013 run in parallel; T016 runs alongside the service work
- US1: the three migrations T032 to T034, the entity files T035, and the unit tests T024 to T030 run in parallel
- US3: migrations T078 to T080 and entities T081 run in parallel
- US5: the writers T111 and T112 run in parallel, and the tests T104 to T108 run together
- US6: the three adapters T140 to T142 run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch the unit tests for User Story 1 together:
Task: "Failing unit tests for HoldService in apps/legal_hold/tests/Unit/Service/HoldServiceTest.php"
Task: "Failing unit tests for CustodianService in apps/legal_hold/tests/Unit/Service/CustodianServiceTest.php"
Task: "Failing unit tests for NoticeService in apps/legal_hold/tests/Unit/Service/NoticeServiceTest.php"
Task: "Failing unit tests for PreservationService in apps/legal_hold/tests/Unit/Service/PreservationServiceTest.php"

# Launch the migrations for User Story 1 together:
Task: "Migration Version0005 for legal_hold_holds"
Task: "Migration Version0006 for legal_hold_notices"
Task: "Migration Version0007 for legal_hold_preserved"
```

---

## Implementation Strategy

### MVP First (User Story 1 and User Story 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1, after the cross-app PR (T018 to T023) is merged
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: holds, preservation and access control on a live instance (quickstart.md, US1 and US2)

### Incremental Delivery

Follow the six PRs in plan.md: foundation and access (US2, with the case log core), holds and preservation (US1), search (US3), review (US4), exports (US5, with US7's log completion), delivery (US6). Each PR adds value and keeps the earlier stories working.

---

## Notes

- `[P]` tasks touch different files and have no dependencies on incomplete tasks
- `[Story]` labels map each task to a user story for traceability
- Each story has a checkpoint and can be tested on its own
- Write a test and see it fail before implementing the behaviour it covers
- Commit after each task or logical group, with the `Assisted-by` trailer and the contributor's own `Signed-off-by`
- Before Phase 1, the contributor opens a discussion ticket for the feature (plan.md, Constitution Check; AGENTS.md). This is a human action and is not a task here.

### Decisions made without a reviewer

These were chosen by the task generator because nobody was available to answer. Each one can be redirected.

1. **Tests included.** The template makes them optional, but AGENTS.md and plan.md require them for every logic change, so every story phase carries test tasks.
2. **Story order.** Phases follow spec priority (US1, US2, then P2 in spec order US3, US4, US5, US7, then US6). US7 is placed after US5 because its logging is written as each story is built.
3. **Members live in `CasesController`.** plan.md does not list a members controller, so the member endpoints are added to `CasesController` (T067).
4. **Account removal is in US2.** `UserDeletedListener` (T068) handles case roles and custodian flags, so it sits with the case-access story.
5. **Notice job added.** plan.md has no job for sending a notice after a custodian row commits, so `NoticeJob` (T042) is added to queue the send, as contracts/notifications.md requires.
6. **Unique active custodian.** `data-model.md` says unique on (`case_id`, `uid`) while `removed_at` is null. T031 enforces that in the service layer, since a plain unique index cannot express it across databases.
7. **Cross-app hook first.** The `BeforeUserExpiryEvent` work (T018 to T023) is a separate small PR, as plan.md's delivery order requires.
8. **Open research items.** Verification tasks (T018, T047, T061, T082, T125, T137, T116) record their findings in `research.md`, and T159 collects them.
9. **Security review.** plan.md asks for a security review of the destination PR (US6). This is a human step, and the contributor should request it before PR 6 is merged.
10. **Frontend tooling.** T005 follows the build and test setup of an existing bundled app, pinned to the root versions, and adds no new dependency.

---

## Dependency and Coverage Check

Every constrained field in `data-model.md` is cited in at least one implementing task:

- Case: `name`, `matter_number`, `owner_uid`, `status`, `default_hold_type`, `closed_at`, `description`, `created_at`. Tasks T007, T015, T064, T066.
- Case member: `uid`, `role`. Tasks T008, T015, T065.
- Custodian: `uid`, `hold_type`, `removed_at`. Tasks T031, T037, T039.
- Account hold state: `uid`, `held_since`, `open_case_count`. Tasks T032, T036, T048.
- Notice and acknowledgement: `sent_at`, `acknowledged_at`, `last_reminder_at`, `notice_text`. Tasks T033, T041, T043, T044.
- Preserved copy: `uid`, `file_id`, `path`, `sha256`, `size`, `reason`, `preserved_at`, `ref_count`, `failed_reason`. Tasks T034, T045, T046, T047, T051.
- Search definition: `scope`, `scope_uids`, `sources`, `filters`, `created_by`. Tasks T077, T083, T087.
- Result set: `status`, `run_count`. Tasks T078, T086, T087.
- Result incompleteness: `status`, `reason`, `checked_at`. Tasks T079, T084.
- Result item: `item_ref`, `uid`, `source`, `item_id`, `properties`, `deleted_at_search`. Tasks T080, T084, T085.
- Review tag: `item_ref`, `tag`, `set_by`, `set_at`. Tasks T094, T098.
- Export: `source_type`, `source_ref`, `tag_filter`, `reference_list`, `not_found_refs`, `status`, `blob_name`, `archive_sha256`, `archive_size`, `item_count`, `created_by`, `created_at`, `expires_at`, `downloaded_at`. Tasks T109, T114, T115, T117, T118.
- Destination: `type`, `name`, `endpoint`, `on_premises`, `credentials_encrypted`, `created_by`, `created_at`. Tasks T134, T143, T147.
- Delivery: `status`, `attempts`, `first_failed_at`, `next_attempt_at`, `last_http_status`, `last_response`, `delivered_at`. Tasks T135, T144, T146.
- Case log entry: `occurred_at`, `actor_uid`, `action`, `subject_type`, `subject_id`, `details`. Tasks T009, T010, T014.

**Format check**: every task above starts with `- [ ] T###`, uses `[P]` only for parallelizable work, carries a `[USn]` label only in story phases, and names a file path.
