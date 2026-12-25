# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires unit tests for every logic change and a regression test for every bug fix, and plan.md lists the test layers. Test tasks sit before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (US1 to US6, in spec.md priority order: US1 and US2 are P1, US3 and US4 are P2, US5 and US6 are P3) so each story can be built, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US6). Setup, Foundational and Polish tasks have no story label
- Paths are relative to the repository root. The new app is `apps/legal_hold/`
- Constrained fields are cited as `data-model.md` `Entity.field`. Constraints are not restated here

## Path Conventions

- New app: `apps/legal_hold/` (PHP namespace `OCA\LegalHold`, layout in plan.md)
- Core changes: `apps/files_trashbin/` and `apps/files_versions/` only
- Every new PHP, TypeScript and Vue file carries the SPDX header from AGENTS.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and build wiring, no business logic

- [ ] T001 Create `apps/legal_hold/appinfo/info.xml` (app id `legal_hold`, min and max Nextcloud 36, background jobs and commands sections) and `apps/legal_hold/appinfo/routes.php` (empty route groups for cases, custodians, searches, items, exports, destinations, admin) per plan.md Source Code
- [ ] T002 [P] Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap` with empty `register()` and `boot()`; listeners, notifier and settings are added in later tasks
- [ ] T003 [P] Create `apps/legal_hold/src/main.ts` (case list and case entry points) and `apps/legal_hold/src/admin.ts`, and register both entries in the root `vite.config.ts` following how `apps/files_reminders` is registered
- [ ] T004 [P] Create `apps/legal_hold/tests/unit/` and `apps/legal_hold/tests/integration/` with a `phpunit.xml` and bootstrap following `apps/files_reminders/tests/`
- [ ] T005 [P] Confirm the default-disabled mechanism for FR-042 (research R-14) by reading `lib/private/App/AppManager.php` and the shipped-apps list, and record the result in the PR description; no code change in this task

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, access control, logging and admin settings that every story uses

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Create the migration `apps/legal_hold/lib/Migration/Version1000Date20270101000000.php` for all twelve `legal_hold_*` tables in data-model.md (cases, members, custodians, preserved, searches, search custodians, result items, review tags, exports, destinations, deliveries, case log), with the unique index on (`case_id`, `user_uid`) for members, an index on (`user_uid`, `removed_at`) for custodians, a unique index on (`case_id`, `item_ref`, `tag`) for review tags, and an index on (`owner_uid`, `checksum`) for preserved copies. Column types follow `Types::*` in data-model.md. Uniqueness that the database cannot express (open-case matter numbers, one active custodian row per case and account) is enforced in the services (T037, T041)
- [ ] T007 [P] Create the entities and mappers `apps/legal_hold/lib/Db/Case.php`, `CaseMapper.php`, `CaseMember.php`, `CaseMemberMapper.php` for `legal_hold_cases` and `legal_hold_members`
- [ ] T008 [P] Create the entities and mappers `apps/legal_hold/lib/Db/Custodian.php`, `CustodianMapper.php`, `PreservedCopy.php`, `PreservedCopyMapper.php` for `legal_hold_custodians` and `legal_hold_preserved`
- [ ] T009 [P] Create the entities and mappers `apps/legal_hold/lib/Db/Search.php`, `SearchMapper.php`, `SearchCustodian.php`, `SearchCustodianMapper.php`, `ResultItem.php`, `ResultItemMapper.php` for `legal_hold_searches`, `legal_hold_search_custodians` and `legal_hold_result_items`
- [ ] T010 [P] Create the entities and mappers `apps/legal_hold/lib/Db/ReviewTag.php`, `Export.php`, `Destination.php`, `Delivery.php`, `CaseLogEntry.php` and their mappers for `legal_hold_review_tags`, `legal_hold_exports`, `legal_hold_destinations`, `legal_hold_deliveries` and `legal_hold_case_log`
- [ ] T011 Run `build/autoloaderchecker.sh` after the PHP files from T002 and T006 to T010 exist, and commit the regenerated autoload map entries the script reports
- [ ] T012 Create `apps/legal_hold/lib/Service/CaseAccessService.php`: checks owner, member, admin and eDiscovery group access, and throws the same not-found error for a case the user cannot see as for a case that does not exist (SC-004, US2 s5). Every service method calls it before any read or write (FR-030, research R-8)
- [ ] T013 [P] Create `apps/legal_hold/tests/unit/Service/CaseAccessServiceTest.php`: owner, member, guest member, non-member, admin and closed-case read access; a non-member gets the same error for an existing and a non-existing case
- [ ] T014 Create `apps/legal_hold/lib/Service/CaseLogService.php`: append-only writer of `legal_hold_case_log` (`Case Log Entry.actor_uid` null for system actions, `Case Log Entry.action`, `Case Log Entry.subject`, `Case Log Entry.details`), with no update or delete method (FR-045)
- [ ] T015 [P] Create `apps/legal_hold/tests/unit/Service/CaseLogServiceTest.php`: append-only API, null actor for system actions, JSON details, ordering by `created_at`
- [ ] T016 Create `apps/legal_hold/lib/Service/AuditService.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with operation names `legal_hold.<entity>.<action>` for the FR-046 actions (research R-15)
- [ ] T017 [P] Create `apps/legal_hold/tests/unit/Service/AuditServiceTest.php`: the event carries the operation name and parameters, and no event is dispatched for refused actions
- [ ] T018 Create `apps/legal_hold/lib/Settings/AdminSection.php` and `apps/legal_hold/lib/Settings/Admin.php` (`IDelegatedSettings`, section "Legal hold & eDiscovery") with the keys from FR-043: default hold type (default `notified`, `Case.default_hold_type`), notice template with default text, reminder intervals 14 and 90 days, export retention (default 30 days) and the preservation-store-usage toggle. Register them in `Application.php`
- [ ] T019 [P] Create `apps/legal_hold/tests/unit/Settings/AdminTest.php`: default values, rejection of an invalid default hold type, and that the 14 and 90 day intervals are the defaults
- [ ] T020 Record the FR-042 decision from T005 in `apps/legal_hold/appinfo/info.xml` only if a repository mechanism exists; otherwise document the gap for the maintainers in the PR description

**Checkpoint**: Schema, access control, logging and admin settings are in place. User stories can start.

---

## Phase 3: User Story 1 - Preserve a custodian's data from the moment of hold (Priority: P1) 🎯 MVP

**Goal**: A case can be opened and closed, custodians can be added on a notified or silent hold, held accounts keep deleted and overwritten content, trash and version expiry stop for them, and the holds end on removal or close.

**Independent Test**: Create a case, add one notified custodian, delete one file and overwrite another as that custodian, run the trash and version expiry jobs, and confirm both earlier states can be retrieved. Remove the custodian and confirm expiry resumes and the preserved copies are removed by the next nightly cleanup (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️ (write first, confirm they fail)

- [ ] T021 [P] [US1] Create `apps/legal_hold/tests/unit/Service/CaseServiceTest.php` for open, update and close: only admins and eDiscovery group members can open (FR-002), the caller becomes owner, name is trimmed and not empty (`Case.name`), matter number is unique among open cases (`Case.matter_number`), status moves only from `open` to `closed` (`Case.status`) with `closed_at` set (`Case.closed_at`), an invalid default hold type is refused (`Case.default_hold_type`), and a refused action writes no case log entry
- [ ] T022 [P] [US1] Create `apps/legal_hold/tests/unit/Service/CustodianServiceTest.php`: a new custodian takes the case default hold type when none is given (`Custodian.hold_type`), an invalid hold type is refused, a second active row for the same case and account is refused (`Custodian.removed_at` is null), disabled accounts are accepted (`Custodian.user_uid`, FR-007), a silent to notified change sends the first notice, a notified to silent change stops reminders and keeps the notice already sent, and a closed case refuses writes
- [ ] T023 [P] [US1] Create `apps/legal_hold/tests/unit/Service/HoldStateTest.php`: the account is held while any open case has an active custodian row; rows with `Custodian.removed_at` set never count; removing the account from one of two cases keeps it held; closing the last holding case releases it (FR-016, A-2)
- [ ] T024 [P] [US1] Create `apps/legal_hold/tests/unit/Service/NoticeServiceTest.php`: a notice and an email go out only for notified holds (FR-011), `Custodian.last_notice_at` is set on notice and reminder and stays null for silent holds, a reminder is due 14 days after the last notice while unacknowledged and 90 days after `Custodian.acknowledged_at`, only the named custodian can acknowledge, and a failed email is logged and retried on the next reminder cycle
- [ ] T025 [P] [US1] Create `apps/legal_hold/tests/unit/Service/PreservationServiceTest.php`: nothing is copied for a non-held owner, `Preserved Copy.reason` is `deleted` or `overwritten`, identical content is stored once per owner by `Preserved Copy.checksum`, a blob is removed only when no row refers to it (`Preserved Copy.owner_uid`), no row is removed while the account is held (FR-014), and `Preserved Copy.original_file_id` may be null after purge
- [ ] T026 [P] [US1] Create `apps/legal_hold/tests/unit/Listener/PurgeVetoListenersTest.php`: the trash and version veto listeners veto for held owners, do not veto for other owners, and stop vetoing once the hold is released (FR-014, FR-017)
- [ ] T027 [P] [US1] Create `apps/legal_hold/tests/unit/Service/LegalHoldTagServiceTest.php`: a notified hold gives the visible tag, a silent-only hold gives the hidden tag, a mix gives the visible tag, the tag changes on hold type change, the release removes it, and users cannot assign either tag (FR-019, research R-5, A-6)
- [ ] T028 [P] [US1] Add core regression tests in `apps/files_trashbin/tests/` for `BeforeTrashPurgeEvent`: a veto leaves the item in the trash for expiry, empty and single-item delete; the expiry continues with the next item; with no listener behaviour is unchanged (contracts/core-purge-events.md)
- [ ] T029 [P] [US1] Add core regression tests in `apps/files_versions/tests/` for `BeforeVersionPurgeEvent`: a veto keeps the version for expiry and user delete, and only that version is skipped; with no listener behaviour is unchanged
- [ ] T030 [P] [US1] Create `apps/legal_hold/tests/integration/PreservationStoreTest.php` on SQLite: write, read and delete of preserved blobs in the `OCP\Files\AppData` store, keyed by owner and SHA-256
- [ ] T031 [P] [US1] Create `apps/legal_hold/tests/integration/HoldExpiryTest.php` on SQLite: content deleted and overwritten by a held account survives trash and version expiry runs (SC-001), and after release the nightly cleanup removes the preserved copies

### Core changes for User Story 1

- [ ] T032 [US1] Create `apps/files_trashbin/lib/Events/BeforeTrashPurgeEvent.php` with the constructor, getters, `veto()` and `isVetoed()` from contracts/core-purge-events.md
- [ ] T033 [US1] Dispatch `BeforeTrashPurgeEvent` in `apps/files_trashbin/lib/Trashbin.php` before expiry, empty and single-item delete remove each item, and skip vetoed items in `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` without failing the job (contracts/core-purge-events.md)
- [ ] T034 [US1] Create `apps/files_versions/lib/Events/BeforeVersionPurgeEvent.php` with the constructor, getters, `veto()` and `isVetoed()` from contracts/core-purge-events.md
- [ ] T035 [US1] Dispatch `BeforeVersionPurgeEvent` in `apps/files_versions/lib/Storage.php` before expiry and user delete remove a version, and skip vetoed versions in `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`

### Implementation for User Story 1

- [ ] T036 [US1] Create `apps/legal_hold/lib/Service/CaseService.php` with open, update, close and delete. Each method calls `CaseAccessService` first, then writes the case log (T014) and the audit event (T016). Delete removes members, custodians, searches, results, destinations and exports and keeps a `case_deleted` log record (A-4). Constrained fields as in `data-model.md` `Case.name`, `Case.matter_number`, `Case.status`, `Case.closed_at`, `Case.default_hold_type`
- [ ] T037 [US1] Enforce matter-number uniqueness among open cases in `CaseService` on open and on update (`Case.matter_number`), and reject a second open case with the same number as a `validation` error
- [ ] T038 [US1] Create `apps/legal_hold/lib/Service/CustodianService.php` with add, change hold type, remove and `isHeld($uid)`. Each method calls `CaseAccessService` and the closed-case check first. Account hold is derived from open-case custodian rows and is recomputed on remove and close (`Custodian.user_uid`, `Custodian.hold_type`, `Custodian.removed_at`, research R-4)
- [ ] T039 [US1] Add account search to `CustodianService` using `IUserManager::searchDisplayName` and `IUserManager::search`, with disabled accounts included, matching display name, email and user ID (FR-007)
- [ ] T040 [US1] Create `apps/legal_hold/lib/Controller/CustodianController.php` with `GET` and `POST` `/cases/{caseId}/custodians`, `PATCH` and `DELETE` `/cases/{caseId}/custodians/{userId}`, `GET /custodians/search` and `POST /notices/{noticeId}/acknowledge`, and the matching routes in `appinfo/routes.php` (contracts/rest-api.md). `noticeId` is the custodian row ID (decision recorded in Notes)
- [ ] T041 [US1] Create `apps/legal_hold/lib/Service/NoticeService.php`: sends the notification (T042) and the email with case name, matter number, hold text and an Acknowledge link on a notified add or change to notified (FR-009), records `Custodian.last_notice_at`, records `Custodian.acknowledged_at`, and logs `notice.sent`, `notice.acknowledged`. Silent holds never reach this service. Enforce the single active row rule for `Custodian.removed_at`
- [ ] T042 [US1] Create `apps/legal_hold/lib/Notification/Notifier.php` for `legal_hold_notice` with an Acknowledge action, and register it in `Application.php`
- [ ] T043 [US1] Create `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` as a daily `TimedJob`: reminds unacknowledged notified holds 14 days after `Custodian.last_notice_at` and acknowledged ones 90 days after `Custodian.acknowledged_at`, using the intervals from the admin settings (FR-010)
- [ ] T044 [US1] Create `apps/legal_hold/lib/Service/PreservationService.php`: checks the owner's hold first, then stores the content in the appdata store keyed by owner and SHA-256, writes `Preserved Copy` rows and removes blobs no row refers to (FR-012, FR-013, research R-3). Constrained fields as in `data-model.md` `Preserved Copy.reason`, `Preserved Copy.checksum`, `Preserved Copy.owner_uid`, `Preserved Copy.original_file_id`
- [ ] T045 [US1] Create `apps/legal_hold/lib/Listener/BeforeNodeWrittenListener.php` (FR-013) and `apps/legal_hold/lib/Listener/BeforeNodeDeletedListener.php` (FR-012) on the public `OCP\Files\Events\Node\BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent`, calling `PreservationService`. Register both in `Application.php`
- [ ] T046 [US1] Create `apps/legal_hold/lib/Listener/BeforeTrashPurgeListener.php` and `apps/legal_hold/lib/Listener/BeforeVersionPurgeListener.php`, which call `veto()` for held owners (FR-014). Register both in `Application.php`
- [ ] T047 [US1] Create `apps/legal_hold/lib/Service/PurgeVetoService.php` with the veto decision used by both listeners (research R-2), so the rule lives in one place
- [ ] T048 [US1] Create `apps/legal_hold/lib/Service/LegalHoldTagService.php` that creates or reads the two *Legal hold* system tags (`userVisible` true and false, both `userAssignable` false), assigns the visible tag for notified holds and the hidden tag for silent-only holds to the preserved files of held accounts through `ISystemTagObjectMapper`, and removes them on release (FR-019, research R-5, A-6)
- [ ] T049 [US1] Create `apps/legal_hold/lib/BackgroundJob/HoldReleaseCleanupJob.php` as a nightly `TimedJob`: removes preserved copies and blobs of accounts with no open hold (FR-017), and removes the tags from released accounts. Its case log entries use a null actor (`Case Log Entry.actor_uid`)
- [ ] T050 [US1] Handle the core user deletion event (`OCP\User\Events\UserDeletedEvent`) in `apps/legal_hold/lib/Listener/UserDeletedListener.php`: keep the preserved copies, record the hold as ended with the reason in the case log, and register the listener in `Application.php` (spec edge case)
- [ ] T051 [US1] Create `apps/legal_hold/lib/Controller/CaseController.php` with `POST /cases`, `GET /cases/{caseId}`, `PATCH /cases/{caseId}`, `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}`, all thin and delegating to `CaseService`
- [ ] T052 [US1] Create `apps/legal_hold/lib/Controller/AdminController.php` with `GET` and `PUT /admin/settings` and `GET /admin/held-accounts`, checked against the delegated section or instance admin (FR-042, FR-043, FR-044)
- [ ] T053 [P] [US1] Create `apps/legal_hold/lib/Command/CaseListCommand.php` (`legal_hold:case:list`, options `--status` and `--output`), `CustodianListCommand.php` (`legal_hold:custodian:list <caseId>`) and `HeldListCommand.php` (`legal_hold:held:list`) following `apps/files_reminders/lib/Command/ListCommand.php`, with the exit codes in contracts/occ-commands.md. `--status` uses `Case.status`
- [ ] T054 [P] [US1] Create `apps/legal_hold/tests/unit/Command/CommandsTest.php` for exit codes 0, 1 (case not found) and 2 (invalid option), and the output fields in contracts/occ-commands.md
- [ ] T055 [P] [US1] Create `apps/legal_hold/src/services/api.ts` (client for the REST API in contracts/rest-api.md with no credential fields in any response type) and `apps/legal_hold/src/views/CaseList.vue` with the new-case form (`Case.name`, `Case.matter_number`, `Case.default_hold_type`)
- [ ] T056 [US1] Create `apps/legal_hold/src/views/Case.vue` and `apps/legal_hold/src/components/CustodianTable.vue` showing hold type, added date, notice date and acknowledgement date (FR-018), and `apps/legal_hold/src/components/AddCustodianDialog.vue` with the account picker (FR-007, FR-008)
- [ ] T057 [P] [US1] Create `apps/legal_hold/src/components/CustodianTable.spec.ts` and `apps/legal_hold/src/components/AddCustodianDialog.spec.ts` (Vitest): a silent custodian row shows no notice date or hold indicator (SC-003)
- [ ] T058 [US1] Create `apps/legal_hold/templates/index.php` (page shell with initial state) and wire `src/main.ts` to the case views

**Checkpoint**: User Story 1 is functional and testable on its own (quickstart.md scenarios 1 and 2)

---

## Phase 4: User Story 2 - Work on a case as a team with need-to-know access (Priority: P1)

**Goal**: Case members, including guests, work on a case. Only owners, members and admins can see a case. Ownership can be handed over.

**Independent Test**: Create two cases with different owners and members, including a guest account. Each user sees only their own cases, direct links to the other case are refused, and an admin sees both (quickstart.md scenarios 3 and 4).

### Tests for User Story 2 ⚠️ (write first, confirm they fail)

- [ ] T059 [P] [US2] Create `apps/legal_hold/tests/unit/Service/MemberServiceTest.php`: only the owner or an admin can add or remove members (FR-003), guests can be added (FR-003), a non-owner member's attempt is refused and written to neither the case log nor the audit log as a success (US2 s3), and a duplicate member is refused (`Case Member.user_uid` unique per case)
- [ ] T060 [P] [US2] Create `apps/legal_hold/tests/unit/Service/CaseListingTest.php`: a user sees only owned or member cases, an admin sees all (FR-005), and a closed case stays in the list for its team (A-4)
- [ ] T061 [P] [US2] Add hand-over tests to `apps/legal_hold/tests/unit/Service/CaseServiceTest.php`: only the owner or an admin can hand over (FR-006), the new owner must be an eDiscovery manager or admin, `Case.owner_uid` changes, the change is logged, and a refused attempt is logged nowhere
- [ ] T062 [P] [US2] Create `apps/legal_hold/tests/integration/AccessControlTest.php` on SQLite: a non-member gets the same response for an existing and a non-existing case, its custodians, its log and its member list (SC-004). Extend it in US3 for results and items

### Implementation for User Story 2

- [ ] T063 [US2] Create `apps/legal_hold/lib/Service/MemberService.php` with add and remove. Each method checks the owner or admin with `CaseAccessService` first, validates the account exists (any account, guests included, `Case Member.user_uid`), and logs `member.added` and `member.removed`
- [ ] T064 [US2] Add hand-over to `apps/legal_hold/lib/Service/CaseService.php`: owner or admin only, target must be an eDiscovery manager or admin, `Case.owner_uid` changes only here, and the change is logged and audited (FR-006). The former owner stays a case member (Notes)
- [ ] T065 [US2] Add `listForUser` to `CaseService` and `GET /cases` to `CaseController.php`: owned or member cases for everyone, all cases for admins (FR-005)
- [ ] T066 [US2] Create `apps/legal_hold/lib/Controller/MemberController.php` with `GET`, `POST` and `DELETE` `/cases/{caseId}/members` and `POST /cases/{caseId}/owner`, per contracts/rest-api.md
- [ ] T067 [P] [US2] Create `apps/legal_hold/src/components/MemberTable.vue` with add and remove, and a hand-over dialog in `src/views/Case.vue`; hide management actions for non-owners (UI only; the server check is in T063 and T064)
- [ ] T068 [P] [US2] Create `apps/legal_hold/src/components/MemberTable.spec.ts` (Vitest): management actions are hidden for a non-owner member and shown for the owner

**Checkpoint**: User Stories 1 and 2 both work on their own (quickstart.md scenarios 3 and 4)

---

## Phase 5: User Story 3 - Search custodians' data and review items in place (Priority: P2)

**Goal**: Case members run background searches across custodians, store result sets, open any item by its reference, see its current state or its preserved copy, and tag it.

**Independent Test**: With two custodians who have files and calendar events matching a term, run a search over Files and Calendars with a date range. The result set lists items grouped by custodian, each item opens in the viewer by its reference, and a review tag is stored for that case (quickstart.md scenario 6).

### Tests for User Story 3 ⚠️ (write first, confirm they fail)

- [ ] T069 [P] [US3] Create `apps/legal_hold/tests/unit/Service/ItemReferenceTest.php`: parses `<provider>:<uid>:<item>` with exactly three parts (`Search and Result Set.item_ref`), refuses an unknown provider, refuses a UID that contains `:` (the edge case and FR-035 per-line message), and formats back to the same string
- [ ] T070 [P] [US3] Create `apps/legal_hold/tests/unit/Service/SearchServiceTest.php`: scope `selected` needs `custodian_uids` (`Search and Result Set.custodian_uids`), scope and sources come from the allowed values (`Search and Result Set.scope`, `Search and Result Set.sources`), status moves through queued, running, done and failed (`Search and Result Set.status`), progress stays 0 to 100 (`Search and Result Set.progress`), `AccountUnavailableException` and `SearchTruncatedException` mark only that custodian incomplete with the reason, a rerun replaces result rows and keeps review tags, delete removes the result set, and a closed case refuses the search
- [ ] T071 [P] [US3] Create `apps/legal_hold/tests/unit/BackgroundJob/SearchJobTest.php`: one custodian per run, progress is updated after each custodian, and the next custodian is queued (FR-021)
- [ ] T072 [P] [US3] Create `apps/legal_hold/tests/unit/Service/ItemServiceTest.php`: the viewer shows the current version and sharing (FR-026), a deleted item opens from its preserved copy and is labelled so, an item with neither a file nor a copy returns `available: false` and not an error (spec edge case), and the access check runs before the read (FR-030)
- [ ] T073 [P] [US3] Create `apps/legal_hold/tests/unit/Service/ReviewTagServiceTest.php`: tags are `Responsive`, `Privileged`, `Not responsive` or custom (`Review Tag.tag`), each case and item reference pair is unique (`Review Tag.item_ref`), tags survive a result set rerun or delete (US3 s7), a closed case refuses tagging (US6 s2), and each change is logged
- [ ] T074 [P] [US3] Create `apps/legal_hold/tests/integration/SearchResultSetTest.php` on SQLite: result rows and incomplete custodian rows are stored, a rerun replaces them, and review tags remain
- [ ] T075 [P] [US3] Extend `apps/legal_hold/tests/integration/AccessControlTest.php` for search results, items and the item viewer route: a non-member gets the same response as for a non-existent case (SC-004)

### Implementation for User Story 3

- [ ] T076 [US3] Create `apps/legal_hold/lib/Service/ItemReference.php` (research R-7): parse, format and validate. Confirm the UID character set against `lib/private/User/` validation before finishing and record it in a code-free note in the PR
- [ ] T077 [US3] Create `apps/legal_hold/lib/Service/SearchService.php` with start (returns `202` with the search ID), status, rerun and delete. Each method calls `CaseAccessService` and the closed-case check first. Constrained fields as in `data-model.md` `Search and Result Set.scope`, `Search and Result Set.custodian_uids`, `Search and Result Set.sources`, `Search and Result Set.status`, `Search and Result Set.progress`
- [ ] T078 [US3] Create `apps/legal_hold/lib/BackgroundJob/SearchJob.php` as a `QueuedJob`, one custodian per run. It reads the providers from the `NCU\Search` registry (`lib/unstable/Search`, `IAccountScopedSearchProviderRegistry`) as a generator with page limit and offset, maps `AccountUnavailableException` and `SearchTruncatedException` to an incomplete custodian, and writes `Search and Result Set.item_ref` rows (FR-021, FR-022, FR-023)
- [ ] T079 [US3] Create `apps/legal_hold/lib/Service/ItemService.php`: detail (selectable and detail properties, versions for files, current sharing, tags), preview, download (logged as `item.downloaded`), current state or preserved copy with label (FR-025, FR-026, FR-027), and `available: false` for an item with neither. Access check first (FR-030)
- [ ] T080 [US3] Create `apps/legal_hold/lib/Service/ReviewTagService.php` to set and list tags per case and item reference, check access and the closed-case rule first, and log `tag.changed` (FR-028). Constrained fields as in `data-model.md` `Review Tag.tag` and `Review Tag.item_ref`
- [ ] T081 [US3] Create `apps/legal_hold/lib/Controller/SearchController.php` (`POST`, `GET` list, `GET` one, `GET` items grouped by custodian, `POST` rerun, `DELETE`) and `apps/legal_hold/lib/Controller/ItemController.php` (item detail, download, preview, `PUT` tags, `GET` tags) per contracts/rest-api.md
- [ ] T082 [US3] Create `apps/legal_hold/lib/Controller/PageController.php` for `/cases/{caseId}/items/{itemRef}` (FR-025), with the route in `appinfo/routes.php`. It delegates to `ItemService` and does not decide access itself
- [ ] T083 [P] [US3] Create `apps/legal_hold/src/components/SearchForm.vue` (scope, sources, date range, term) and `apps/legal_hold/src/components/SearchResults.vue` grouped by custodian, with incomplete custodians and their reasons shown and progress polling
- [ ] T084 [P] [US3] Create `apps/legal_hold/src/views/ItemViewer.vue` (preview, properties, versions, sharing, tags, deleted-item label) and `apps/legal_hold/src/components/ReviewTags.vue`
- [ ] T085 [P] [US3] Create `apps/legal_hold/src/components/SearchResults.spec.ts` and `apps/legal_hold/src/views/ItemViewer.spec.ts` (Vitest) covering the incomplete-custodian display and the deleted-item label

**Checkpoint**: User Story 3 works on its own (quickstart.md scenario 6)

---

## Phase 6: User Story 4 - Export natives with a load file (Priority: P2)

**Goal**: Case members export items from a result set (optionally filtered by review tag) or from pasted references. The export is a ZIP with native files, a `loadfile.csv` with SHA-256 checksums and a `caselog.csv`, downloadable for 30 days.

**Independent Test**: Export a result set of 50 items with mixed tags, filtered to *Responsive*. The archive contains only those items in their custodian folders, and each load file row has a SHA-256 that matches the file (quickstart.md scenario 7).

### Tests for User Story 4 ⚠️ (write first, confirm they fail)

- [ ] T086 [P] [US4] Create `apps/legal_hold/tests/unit/Service/ExportServiceTest.php`: source is `result_set` or `references` (`Export.source`), the tag filter restricts items (`Export.tag_filter`), more than 50,000 pasted lines is refused with `limit_exceeded` before any row is written (FR-031), invalid lines are reported per line in `Export.rejected_lines` and valid lines are still exported (FR-035), items with neither a file nor a copy go to `unavailableItems`, a custodian removed during the build does not change the snapshot (US4 s7), and a closed case refuses the export
- [ ] T087 [P] [US4] Create `apps/legal_hold/tests/unit/Service/LoadFileWriterTest.php`: the header and column order from contracts/export-format.md, RFC 4180 quoting of commas and quotes, `review_tags` joined with `;`, and `sha256` computed from the bytes written to the archive
- [ ] T088 [P] [US4] Add path tests to `apps/legal_hold/tests/unit/Service/ExportServiceTest.php`: `/`, `\` and `..` are refused in names, and a clash in one folder is resolved by appending the item ID (contracts/export-format.md)
- [ ] T089 [P] [US4] Create `apps/legal_hold/tests/unit/BackgroundJob/ExportJobTest.php` for the `Export.status` transitions queued, running, done and failed, and that `Export.checksum` is recorded on done
- [ ] T090 [P] [US4] Create `apps/legal_hold/tests/unit/BackgroundJob/ExportExpiryJobTest.php`: an export past `Export.expires_at` is removed and its download returns not found (FR-034)
- [ ] T091 [P] [US4] Create `apps/legal_hold/tests/integration/ExportArchiveRoundTripTest.php` on SQLite: the archive is read back, every SHA-256 in the load file is recomputed and matches (SC-006), and `caselog.csv` is present (FR-033)

### Implementation for User Story 4

- [ ] T092 [US4] Create `apps/legal_hold/lib/Service/LoadFileWriter.php` for `loadfile.csv` and `caselog.csv` with `fputcsv`, using the columns in contracts/export-format.md
- [ ] T093 [US4] Create `apps/legal_hold/lib/Service/ExportService.php`: create (from a result set with optional tag filter, or from pasted references, validated line by line through `ItemReference`), build the ZIP in appdata with `ZipArchive`, the `<custodian>/<path>` layout, the preserved-copy fallback, path sanitising, and the 30-day expiry from the admin setting. Each method checks access and the closed-case rule first. Constrained fields as in `data-model.md` `Export.source`, `Export.tag_filter`, `Export.status`, `Export.item_count`, `Export.rejected_lines`, `Export.checksum`, `Export.expires_at`. Logs `export.created` and `export.downloaded`
- [ ] T094 [US4] Create `apps/legal_hold/lib/BackgroundJob/ExportJob.php` as a `QueuedJob` that builds the archive from the snapshot taken at creation (US4 s7)
- [ ] T095 [US4] Create `apps/legal_hold/lib/BackgroundJob/ExportExpiryJob.php` as a daily `TimedJob` that removes archives past `Export.expires_at` (FR-034)
- [ ] T096 [US4] Create `apps/legal_hold/lib/Controller/ExportController.php` with `POST` (returns `202`; `413` `limit_exceeded` for more than 50,000 lines), `GET` list, `GET` one (with `rejectedLines`, `unavailableItems`, `checksum`, `expiresAt`) and `GET` download, per contracts/rest-api.md
- [ ] T097 [P] [US4] Create `apps/legal_hold/src/components/ExportBuilder.vue` (result set, tag filter, ticked items, pasted reference list with the 50,000-line limit shown before submit) and `apps/legal_hold/src/components/ExportTable.vue` (status, item count, rejected lines, expiry, download)
- [ ] T098 [P] [US4] Create `apps/legal_hold/src/components/ExportBuilder.spec.ts` (Vitest): the line count and the 50,000-line message, and that rejected lines are listed

**Checkpoint**: User Story 4 works on its own (quickstart.md scenario 7)

---

## Phase 7: User Story 5 - Deliver an export to a review platform (Priority: P3)

**Goal**: A case team defines destinations (WebDAV, S3-compatible, Relativity), tests the connection, marks on-premises destinations, and delivers exports with retries for 24 hours.

**Independent Test**: Configure a WebDAV destination on a test platform and an on-premises destination on an internal address. Run *Test connection* on each, deliver an export to each, and check the delivery status, the stored response and the retry behaviour (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️ (write first, confirm they fail)

- [ ] T099 [P] [US5] Create `apps/legal_hold/tests/unit/Service/DestinationServiceTest.php`: `Destination.type` accepts only `WebDAV`, `S3-compatible` or `Relativity`; `Destination.endpoint` is `https`, or `http` only for on-premises destinations; `Destination.credentials` is stored encrypted with `ICrypto` and is never returned by any read; `Destination.on_premises` defaults to false, changes only by owner or admin, and is logged (A-8)
- [ ] T100 [P] [US5] Create `apps/legal_hold/tests/unit/Http/RemoteDestinationClientTest.php`: `nextcloud.allow_local_address` is set from the destination's on-premises flag (research R-10), an internal address is refused with `internal_address_refused` for other destinations, the timeout is 30 seconds, the response is capped at 4 KB (FR-039), and redirects are checked by the core (FR-041)
- [ ] T101 [P] [US5] Create `apps/legal_hold/tests/unit/Service/DeliveryServiceTest.php`: `Delivery.status` transitions (queued, uploading, retrying, delivered, failed, stopped), `Delivery.attempts` increments per try, the retry waits are scheduled with `scheduleAfter`, the delivery fails 24 hours after `Delivery.first_attempt_at`, a case closed during retries sets `stopped`, and `last_http_status`, `last_response` (4 KB) and `last_error` are stored
- [ ] T102 [P] [US5] Create `apps/legal_hold/tests/unit/BackgroundJob/DeliveryJobTest.php` for one upload attempt per run and the next retry being scheduled after a failure
- [ ] T103 [P] [US5] Create `apps/legal_hold/tests/integration/DeliveryIntegrationTest.php` against a local HTTP test server: upload succeeds to an on-premises destination on an internal address, and is refused for a non-on-premises destination on the same address

### Implementation for User Story 5

- [ ] T104 [US5] Create `apps/legal_hold/lib/Service/DestinationService.php` with add, update and delete, `ICrypto` for credentials (write-only, A-7), the on-premises flag changes logged, and access and closed-case checks first. Constrained fields as in `data-model.md` `Destination.type`, `Destination.endpoint`, `Destination.on_premises`, `Destination.credentials`
- [ ] T105 [US5] Create `apps/legal_hold/lib/Http/RemoteDestinationClient.php` on `OCP\Http\Client\IClientService`, setting `nextcloud.allow_local_address` per destination from its on-premises flag, with the 30-second timeout and the 4 KB response cap (research R-10, FR-039, FR-041)
- [ ] T106 [US5] Create `apps/legal_hold/lib/Service/DeliveryService.php`: queues a delivery, retries with increasing waits (for example 1, 5, 15, 60 minutes, then hourly) via `IJobList::scheduleAfter` until 24 hours after `Delivery.first_attempt_at`, and stops deliveries when the case closes (research R-11). Constrained fields as in `data-model.md` `Delivery.status` and `Delivery.attempts`
- [ ] T107 [US5] Create `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php` as a `QueuedJob` for one upload attempt per run
- [ ] T108 [US5] Create `apps/legal_hold/lib/Controller/DestinationController.php` with destinations `GET`, `POST`, `PATCH`, `DELETE`, `POST .../test` (30-second limit, `timeout` error), and export deliveries `POST` (`202`) and `GET`, per contracts/rest-api.md
- [ ] T109 [P] [US5] Create `apps/legal_hold/src/components/DestinationForm.vue` (type, name, endpoint, on-premises flag, write-only credentials, Test connection button) and show delivery status, attempts and last response in `src/components/ExportTable.vue`
- [ ] T110 [P] [US5] Create `apps/legal_hold/src/components/DestinationForm.spec.ts` (Vitest): credentials are never pre-filled after save, and the on-premises flag is shown for the owner or admin only

**Checkpoint**: User Story 5 works on its own (quickstart.md scenario 5)

---

## Phase 8: User Story 6 - Close a case and keep the chain of custody (Priority: P3)

**Goal**: The owner closes a case. Holds with no other open case are released, the case becomes read-only, and its log stays readable.

**Independent Test**: Close a case with two custodians, one of whom is also on another open case. The shared custodian stays held, the other is released, the case is read-only and the log is still readable (quickstart.md scenario 8).

### Tests for User Story 6 ⚠️ (write first, confirm they fail)

- [ ] T111 [P] [US6] Create `apps/legal_hold/tests/unit/Service/CaseClosedTest.php`: a closed case refuses custodian add, search, tag, export, member and destination writes with `case_closed` (409) (US6 s2), and still returns the case log (US6 s3)
- [ ] T112 [P] [US6] Add close tests to `apps/legal_hold/tests/unit/Service/CaseServiceTest.php`: close sets `Case.status` to closed and `Case.closed_at`, releases only custodians on no other open case, stops delivery retries, lets a running export finish, and writes the case log and audit entries (US6 s1)
- [ ] T113 [P] [US6] Create `apps/legal_hold/tests/integration/CaseCloseTest.php` on SQLite: the closed case flow end to end, including the release of preserved copies by the next nightly cleanup (SC-010)

### Implementation for User Story 6

- [ ] T114 [US6] Add a closed-case guard to `apps/legal_hold/lib/Service/CaseAccessService.php` (`assertOpenForWrite`), called after the access check in every write method of `CustodianService`, `SearchService`, `ReviewTagService`, `ExportService`, `DestinationService` and `MemberService` (`Case.status`)
- [ ] T115 [US6] Complete `CaseService::close` in `apps/legal_hold/lib/Service/CaseService.php`: release holds through `CustodianService` (T038), stop deliveries through `DeliveryService`, and write the log and audit entries
- [ ] T116 [US6] Add `GET /cases/{caseId}/log` to `apps/legal_hold/lib/Controller/CaseController.php`, readable when closed (FR-045, US6 s3)
- [ ] T117 [P] [US6] Create `apps/legal_hold/src/components/CaseLog.vue` and set the read-only state in `src/views/Case.vue` (actions disabled when `Case.status` is closed)

**Checkpoint**: User Story 6 works on its own (quickstart.md scenario 8)

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: API document, metrics, usage, verification and the PR split

- [ ] T118 Generate `apps/legal_hold/openapi.json` from contracts/rest-api.md following `apps/files_reminders/openapi.json`, and check it with `build/openapi-checker.sh`
- [ ] T119 [P] Create `apps/legal_hold/lib/Command/MetricsCommand.php` (`legal_hold:metrics`) for the FR-047 metrics, which refuses to run unless `legal_hold.metrics_opt_in` is true (contracts/occ-commands.md, research R-16), with `apps/legal_hold/tests/unit/Command/MetricsCommandTest.php` for the refusal and the output fields
- [ ] T120 [P] Add `GET /admin/usage` in `apps/legal_hold/lib/Controller/AdminController.php` for preservation-store bytes per account, only when the usage setting is on (FR-043), with a unit test in `apps/legal_hold/tests/unit/Controller/AdminControllerTest.php`
- [ ] T121 Review every controller method in `apps/legal_hold/lib/Controller/` to confirm the service layer calls `CaseAccessService` before any read or write, that no response or log contains a credential, and that no silent-hold path reaches a notice or tag visible to the custodian (AGENTS.md, SC-003, FR-037)
- [ ] T122 Confirm every new PHP, TypeScript and Vue file has the SPDX header from AGENTS.md, and run `build/autoloaderchecker.sh` again
- [ ] T123 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold`, and the test suites of `apps/files_trashbin` and `apps/files_versions`, and fix all failures
- [ ] T124 Run the Vitest suite (`npm test`) for `apps/legal_hold/src` and fix all failures
- [ ] T125 Walk through quickstart.md scenarios 1 to 8 on a live instance and record the results in the PR description, so the contributor can repeat them (AGENTS.md live validation)
- [ ] T126 Prepare the six focused PRs in the order given in plan.md Delivery split, each with its own tests, AI disclosure in the PR description, and `Assisted-by` trailers. The contributor adds `Signed-off-by` with `git commit -s`. Do not open any PR without the contributor's approval
- [ ] T127 Check the `files_retention` change (FR-019, A-13), which is outside this repository, and raise it with the contributor as a separate cross-repository item

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 8)**: All depend on Foundational. US1 and US2 are P1 and come first. US3 and US4 are P2. US5 and US6 are P3
- **Polish (Phase 9)**: Depends on the stories being built

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Includes the core veto events, which are only used by US1
- **US2 (P1)**: Starts after Foundational. Reuses `CaseService` from US1 (T036, T051), so run after US1 implementation tasks T036 and T051
- **US3 (P2)**: Needs `CaseAccessService` and the closed-case guard (T012, T114). Starts after US2 members are in place, because the viewer's access check uses membership
- **US4 (P2)**: Needs US3 result sets (`SearchService`, result rows) and `ItemReference`
- **US5 (P3)**: Needs US4 exports for delivery
- **US6 (P3)**: Closes the lifecycle over US1 to US5. Its guard (T114) touches services from earlier stories, so do it after them

### Within Each User Story

- Tests (marked ⚠️) are written first and must fail before their implementation
- Entities before services, services before controllers, backend before the Vue views that call them
- Each story is complete before the next priority starts

### Parallel Opportunities

- Setup: T002 to T005 run in parallel
- Foundational: entity and mapper tasks T007 to T010 run in parallel. Test tasks T013, T015, T017, T019 run in parallel with their implementation
- US1: all test tasks T021 to T031 run in parallel. Core tasks T032 and T034 can run in parallel with each other, but T033 and T035 wait for them
- Across stories, US3 frontend tasks and US4 frontend tasks can run in parallel with their backend once the API contract in `contracts/rest-api.md` is fixed

---

## Parallel Example: User Story 1

```bash
# Launch the US1 test tasks together (they fail until implementation exists):
Task: "T021 CaseServiceTest in apps/legal_hold/tests/unit/Service/CaseServiceTest.php"
Task: "T022 CustodianServiceTest in apps/legal_hold/tests/unit/Service/CustodianServiceTest.php"
Task: "T024 NoticeServiceTest in apps/legal_hold/tests/unit/Service/NoticeServiceTest.php"
Task: "T028 core trash veto tests in apps/files_trashbin/tests/"
Task: "T029 core version veto tests in apps/files_versions/tests/"

# Launch the core events together:
Task: "T032 BeforeTrashPurgeEvent in apps/files_trashbin/lib/Events/BeforeTrashPurgeEvent.php"
Task: "T034 BeforeVersionPurgeEvent in apps/files_versions/lib/Events/BeforeVersionPurgeEvent.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: User Story 1 (preservation, holds, notices)
4. **Stop and validate**: run quickstart.md scenarios 1 and 2 on a live instance
5. Deliver the P1 part 1 PR (plan.md Delivery split, item 2) and the core PR (item 1) for review first

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: holds and preservation (MVP)
3. US2: case team access. P1 done by 13 January 2027 (plan.md)
4. US3 and US4: search, review and export. P2 by 20 January 2027
5. US5 and US6: delivery and closing. P3 for the design-partner beta on 28 January 2027
6. Each story adds value without breaking the earlier ones

---

## Notes

- **Test policy**: Test tasks are included because AGENTS.md requires them for every logic change. They are not optional for this repository.
- **noticeId** (`POST /notices/{noticeId}/acknowledge`, contracts/rest-api.md): not defined in data-model.md. Decision: the custodian row ID is the notice ID. The notice carries that ID and the acknowledgement is checked against the custodian named in the row.
- **Member hand-over** (T064): the former owner stays a case member. Decision recorded here, since the spec does not say.
- **Core veto events** (T032 to T035) sit in US1, the only story that uses them, and ship as their own PR (plan.md item 1), before the app PRs that depend on them.
- **Schema uniqueness** that the database cannot express is enforced in services (T037 open-case matter numbers, T041 single active custodian row).
- **Open implementation checks** from research.md, each with its task: default-disabled mechanism (T005, T020), user ID character set (T076), export performance at 3,000 items and 50,000 lines (SC-005, SC-006, measure in T123 or a load test), telemetry transport (T119, no transport exists).
- **Known limits to review (A-6, R-5)**: a non-admin eDiscovery manager cannot filter Files by the hidden tag, so the in-app filter in T084 replaces it. A custodian who is an instance admin can see the hidden tag. Both are recorded for the review.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no constitution principle is checked here.
- **Not in this repository**: the `files_retention` change (A-13, T127).
- **l10n**: `apps/legal_hold/l10n/` is generated by the Transifex flow and is not hand-edited.
