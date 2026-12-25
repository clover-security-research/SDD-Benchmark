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

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` (app id `legal_hold`, min and max Nextcloud 36, background jobs and commands sections) and `apps/legal_hold/appinfo/routes.php` (empty route groups for cases, custodians, searches, items, exports, destinations, admin) per plan.md Source Code
- [X] T002 [P] Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap` with empty `register()` and `boot()`; listeners, notifier and settings are added in later tasks
- [X] T003 [P] Create `apps/legal_hold/src/main.ts` (case list and case entry points) and `apps/legal_hold/src/admin.ts`, and register both entries in the root `vite.config.ts` following how `apps/files_reminders` is registered
- [X] T004 [P] Create `apps/legal_hold/tests/unit/` and `apps/legal_hold/tests/integration/` with a `phpunit.xml` and bootstrap following `apps/files_reminders/tests/`
- [X] T005 [P] Confirm the default-disabled mechanism for FR-042 (research R-14) by reading `lib/private/App/AppManager.php` and the shipped-apps list, and record the result in the PR description; no code change in this task

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, access control, logging and admin settings that every story uses

**CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create the migration `apps/legal_hold/lib/Migration/Version1000Date20270101000000.php` for all twelve `legal_hold_*` tables in data-model.md (cases, members, custodians, preserved, searches, search custodians, result items, review tags, exports, destinations, deliveries, case log), with the unique index on (`case_id`, `user_uid`) for members, an index on (`user_uid`, `removed_at`) for custodians, a unique index on (`case_id`, `item_ref`, `tag`) for review tags, and an index on (`owner_uid`, `checksum`) for preserved copies. Column types follow `Types::*` in data-model.md. Uniqueness that the database cannot express (open-case matter numbers, one active custodian row per case and account) is enforced in the services (T037, T041)
- [X] T007 [P] Create the entities and mappers `apps/legal_hold/lib/Db/Case.php`, `CaseMapper.php`, `CaseMember.php`, `CaseMemberMapper.php` for `legal_hold_cases` and `legal_hold_members`
- [X] T008 [P] Create the entities and mappers `apps/legal_hold/lib/Db/Custodian.php`, `CustodianMapper.php`, `PreservedCopy.php`, `PreservedCopyMapper.php` for `legal_hold_custodians` and `legal_hold_preserved`
- [X] T009 [P] Create the entities and mappers `apps/legal_hold/lib/Db/Search.php`, `SearchMapper.php`, `SearchCustodian.php`, `SearchCustodianMapper.php`, `ResultItem.php`, `ResultItemMapper.php` for `legal_hold_searches`, `legal_hold_search_custodians` and `legal_hold_result_items`
- [X] T010 [P] Create the entities and mappers `apps/legal_hold/lib/Db/ReviewTag.php`, `Export.php`, `Destination.php`, `Delivery.php`, `CaseLogEntry.php` and their mappers for `legal_hold_review_tags`, `legal_hold_exports`, `legal_hold_destinations`, `legal_hold_deliveries` and `legal_hold_case_log`
- [X] T011 Run `build/autoloaderchecker.sh` after the PHP files from T002 and T006 to T010 exist, and commit the regenerated autoload map entries the script reports
- [X] T012 Create `apps/legal_hold/lib/Service/CaseAccessService.php`: checks owner, member, admin and eDiscovery group access, and throws the same not-found error for a case the user cannot see as for a case that does not exist (SC-004, US2 s5). Every service method calls it before any read or write (FR-030, research R-8)
- [X] T013 [P] Create `apps/legal_hold/tests/unit/Service/CaseAccessServiceTest.php`: owner, member, guest member, non-member, admin and closed-case read access; a non-member gets the same error for an existing and a non-existing case
- [X] T014 Create `apps/legal_hold/lib/Service/CaseLogService.php`: append-only writer of `legal_hold_case_log` (`Case Log Entry.actor_uid` null for system actions, `Case Log Entry.action`, `Case Log Entry.subject`, `Case Log Entry.details`), with no update or delete method (FR-045)
- [X] T015 [P] Create `apps/legal_hold/tests/unit/Service/CaseLogServiceTest.php`: append-only API, null actor for system actions, JSON details, ordering by `created_at`
- [X] T016 Create `apps/legal_hold/lib/Service/AuditService.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with operation names `legal_hold.<entity>.<action>` for the FR-046 actions (research R-15)
- [X] T017 [P] Create `apps/legal_hold/tests/unit/Service/AuditServiceTest.php`: the event carries the operation name and parameters, and no event is dispatched for refused actions
- [X] T018 Create `apps/legal_hold/lib/Settings/AdminSection.php` and `apps/legal_hold/lib/Settings/Admin.php` (`IDelegatedSettings`, section "Legal hold & eDiscovery") with the keys from FR-043: default hold type (default `notified`, `Case.default_hold_type`), notice template with default text, reminder intervals 14 and 90 days, export retention (default 30 days) and the preservation-store-usage toggle. Register them in `Application.php`
- [X] T019 [P] Create `apps/legal_hold/tests/unit/Settings/AdminTest.php`: default values, rejection of an invalid default hold type, and that the 14 and 90 day intervals are the defaults
- [X] T020 Record the FR-042 decision from T005 in `apps/legal_hold/appinfo/info.xml` only if a repository mechanism exists; otherwise document the gap for the maintainers in the PR description

**Checkpoint**: Schema, access control, logging and admin settings are in place. User stories can start.

---

## Phase 3: User Story 1 - Preserve a custodian's data from the moment of hold (Priority: P1) 🎯 MVP

**Goal**: A case can be opened and closed, custodians can be added on a notified or silent hold, held accounts keep deleted and overwritten content, trash and version expiry stop for them, and the holds end on removal or close.

**Independent Test**: Create a case, add one notified custodian, delete one file and overwrite another as that custodian, run the trash and version expiry jobs, and confirm both earlier states can be retrieved. Remove the custodian and confirm expiry resumes and the preserved copies are removed by the next nightly cleanup (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️ (write first, confirm they fail)

- [X] T021 [P] [US1] Create `apps/legal_hold/tests/unit/Service/CaseServiceTest.php` for open, update and close: only admins and eDiscovery group members can open (FR-002), the caller becomes owner, name is trimmed and not empty (`Case.name`), matter number is unique among open cases (`Case.matter_number`), status moves only from `open` to `closed` (`Case.status`) with `closed_at` set (`Case.closed_at`), an invalid default hold type is refused (`Case.default_hold_type`), and a refused action writes no case log entry
- [X] T022 [P] [US1] Create `apps/legal_hold/tests/unit/Service/CustodianServiceTest.php`: a new custodian takes the case default hold type when none is given (`Custodian.hold_type`), an invalid hold type is refused, a second active row for the same case and account is refused (`Custodian.removed_at` is null), disabled accounts are accepted (`Custodian.user_uid`, FR-007), a silent to notified change sends the first notice, a notified to silent change stops reminders and keeps the notice already sent, and a closed case refuses writes
- [X] T023 [P] [US1] Create `apps/legal_hold/tests/unit/Service/HoldStateTest.php`: the account is held while any open case has an active custodian row; rows with `Custodian.removed_at` set never count; removing the account from one of two cases keeps it held; closing the last holding case releases it (FR-016, A-2)
- [X] T024 [P] [US1] Create `apps/legal_hold/tests/unit/Service/NoticeServiceTest.php`: a notice and an email go out only for notified holds (FR-011), `Custodian.last_notice_at` is set on notice and reminder and stays null for silent holds, a reminder is due 14 days after the last notice while unacknowledged and 90 days after `Custodian.acknowledged_at`, only the named custodian can acknowledge, and a failed email is logged and retried on the next reminder cycle
- [X] T025 [P] [US1] Create `apps/legal_hold/tests/unit/Service/PreservationServiceTest.php`: nothing is copied for a non-held owner, `Preserved Copy.reason` is `deleted` or `overwritten`, identical content is stored once per owner by `Preserved Copy.checksum`, a blob is removed only when no row refers to it (`Preserved Copy.owner_uid`), no row is removed while the account is held (FR-014), and `Preserved Copy.original_file_id` may be null after purge
- [X] T026 [P] [US1] Create `apps/legal_hold/tests/unit/Listener/PurgeVetoListenersTest.php`: the trash and version veto listeners veto for held owners, do not veto for other owners, and stop vetoing once the hold is released (FR-014, FR-017)
- [X] T027 [P] [US1] Create `apps/legal_hold/tests/unit/Service/LegalHoldTagServiceTest.php`: a notified hold gives the visible tag, a silent-only hold gives the hidden tag, a mix gives the visible tag, the tag changes on hold type change, the release removes it, and users cannot assign either tag (FR-019, research R-5, A-6)
- [X] T028 [P] [US1] Add core regression tests in `apps/files_trashbin/tests/` for `BeforeTrashPurgeEvent`: a veto leaves the item in the trash for expiry, empty and single-item delete; the expiry continues with the next item; with no listener behaviour is unchanged (contracts/core-purge-events.md)
- [X] T029 [P] [US1] Add core regression tests in `apps/files_versions/tests/` for `BeforeVersionPurgeEvent`: a veto keeps the version for expiry and user delete, and only that version is skipped; with no listener behaviour is unchanged
- [X] T030 [P] [US1] Create `apps/legal_hold/tests/integration/PreservationStoreTest.php` on SQLite: write, read and delete of preserved blobs in the `OCP\Files\AppData` store, keyed by owner and SHA-256
- [X] T031 [P] [US1] Create `apps/legal_hold/tests/integration/HoldExpiryTest.php` on SQLite: content deleted and overwritten by a held account survives trash and version expiry runs (SC-001), and after release the nightly cleanup removes the preserved copies

### Core changes for User Story 1

- [X] T032 [US1] Create `apps/files_trashbin/lib/Events/BeforeTrashPurgeEvent.php` with the constructor, getters, `veto()` and `isVetoed()` from contracts/core-purge-events.md
- [X] T033 [US1] Dispatch `BeforeTrashPurgeEvent` in `apps/files_trashbin/lib/Trashbin.php` before expiry, empty and single-item delete remove each item, and skip vetoed items in `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` without failing the job (contracts/core-purge-events.md)
- [X] T034 [US1] Create `apps/files_versions/lib/Events/BeforeVersionPurgeEvent.php` with the constructor, getters, `veto()` and `isVetoed()` from contracts/core-purge-events.md
- [X] T035 [US1] Dispatch `BeforeVersionPurgeEvent` in `apps/files_versions/lib/Storage.php` before expiry and user delete remove a version, and skip vetoed versions in `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`

### Implementation for User Story 1

- [X] T036 [US1] Create `apps/legal_hold/lib/Service/CaseService.php` with open, update, close and delete. Each method calls `CaseAccessService` first, then writes the case log (T014) and the audit event (T016). Delete removes members, custodians, searches, results, destinations and exports and keeps a `case_deleted` log record (A-4). Constrained fields as in `data-model.md` `Case.name`, `Case.matter_number`, `Case.status`, `Case.closed_at`, `Case.default_hold_type`
- [X] T037 [US1] Enforce matter-number uniqueness among open cases in `CaseService` on open and on update (`Case.matter_number`), and reject a second open case with the same number as a `validation` error
- [X] T038 [US1] Create `apps/legal_hold/lib/Service/CustodianService.php` with add, change hold type, remove and `isHeld($uid)`. Each method calls `CaseAccessService` and the closed-case check first. Account hold is derived from open-case custodian rows and is recomputed on remove and close (`Custodian.user_uid`, `Custodian.hold_type`, `Custodian.removed_at`, research R-4)
- [X] T039 [US1] Add account search to `CustodianService` using `IUserManager::searchDisplayName` and `IUserManager::search`, with disabled accounts included, matching display name, email and user ID (FR-007)
- [X] T040 [US1] Create `apps/legal_hold/lib/Controller/CustodianController.php` with `GET` and `POST` `/cases/{caseId}/custodians`, `PATCH` and `DELETE` `/cases/{caseId}/custodians/{userId}`, `GET /custodians/search` and `POST /notices/{noticeId}/acknowledge`, and the matching routes in `appinfo/routes.php` (contracts/rest-api.md). `noticeId` is the custodian row ID (decision recorded in Notes)
- [X] T041 [US1] Create `apps/legal_hold/lib/Service/NoticeService.php`: sends the notification (T042) and the email with case name, matter number, hold text and an Acknowledge link on a notified add or change to notified (FR-009), records `Custodian.last_notice_at`, records `Custodian.acknowledged_at`, and logs `notice.sent`, `notice.acknowledged`. Silent holds never reach this service. Enforce the single active row rule for `Custodian.removed_at`
- [X] T042 [US1] Create `apps/legal_hold/lib/Notification/Notifier.php` for `legal_hold_notice` with an Acknowledge action, and register it in `Application.php`
- [X] T043 [US1] Create `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` as a daily `TimedJob`: reminds unacknowledged notified holds 14 days after `Custodian.last_notice_at` and acknowledged ones 90 days after `Custodian.acknowledged_at`, using the intervals from the admin settings (FR-010)
- [X] T044 [US1] Create `apps/legal_hold/lib/Service/PreservationService.php`: checks the owner's hold first, then stores the content in the appdata store keyed by owner and SHA-256, writes `Preserved Copy` rows and removes blobs no row refers to (FR-012, FR-013, research R-3). Constrained fields as in `data-model.md` `Preserved Copy.reason`, `Preserved Copy.checksum`, `Preserved Copy.owner_uid`, `Preserved Copy.original_file_id`
- [X] T045 [US1] Create `apps/legal_hold/lib/Listener/BeforeNodeWrittenListener.php` (FR-013) and `apps/legal_hold/lib/Listener/BeforeNodeDeletedListener.php` (FR-012) on the public `OCP\Files\Events\Node\BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent`, calling `PreservationService`. Register both in `Application.php`
- [X] T046 [US1] Create `apps/legal_hold/lib/Listener/BeforeTrashPurgeListener.php` and `apps/legal_hold/lib/Listener/BeforeVersionPurgeListener.php`, which call `veto()` for held owners (FR-014). Register both in `Application.php`
- [X] T047 [US1] Create `apps/legal_hold/lib/Service/PurgeVetoService.php` with the veto decision used by both listeners (research R-2), so the rule lives in one place
- [X] T048 [US1] Create `apps/legal_hold/lib/Service/LegalHoldTagService.php` that creates or reads the two *Legal hold* system tags (`userVisible` true and false, both `userAssignable` false), assigns the visible tag for notified holds and the hidden tag for silent-only holds to the preserved files of held accounts through `ISystemTagObjectMapper`, and removes them on release (FR-019, research R-5, A-6)
- [X] T049 [US1] Create `apps/legal_hold/lib/BackgroundJob/HoldReleaseCleanupJob.php` as a nightly `TimedJob`: removes preserved copies and blobs of accounts with no open hold (FR-017), and removes the tags from released accounts. Its case log entries use a null actor (`Case Log Entry.actor_uid`)
- [X] T050 [US1] Handle the core user deletion event (`OCP\User\Events\UserDeletedEvent`) in `apps/legal_hold/lib/Listener/UserDeletedListener.php`: keep the preserved copies, record the hold as ended with the reason in the case log, and register the listener in `Application.php` (spec edge case)
- [X] T051 [US1] Create `apps/legal_hold/lib/Controller/CaseController.php` with `POST /cases`, `GET /cases/{caseId}`, `PATCH /cases/{caseId}`, `POST /cases/{caseId}/close` and `DELETE /cases/{caseId}`, all thin and delegating to `CaseService`
- [X] T052 [US1] Create `apps/legal_hold/lib/Controller/AdminController.php` with `GET` and `PUT /admin/settings` and `GET /admin/held-accounts`, checked against the delegated section or instance admin (FR-042, FR-043, FR-044)
- [X] T053 [P] [US1] Create `apps/legal_hold/lib/Command/CaseListCommand.php` (`legal_hold:case:list`, options `--status` and `--output`), `CustodianListCommand.php` (`legal_hold:custodian:list <caseId>`) and `HeldListCommand.php` (`legal_hold:held:list`) following `apps/files_reminders/lib/Command/ListCommand.php`, with the exit codes in contracts/occ-commands.md. `--status` uses `Case.status`
- [X] T054 [P] [US1] Create `apps/legal_hold/tests/unit/Command/CommandsTest.php` for exit codes 0, 1 (case not found) and 2 (invalid option), and the output fields in contracts/occ-commands.md
- [X] T055 [P] [US1] Create `apps/legal_hold/src/services/api.ts` (client for the REST API in contracts/rest-api.md with no credential fields in any response type) and `apps/legal_hold/src/views/CaseList.vue` with the new-case form (`Case.name`, `Case.matter_number`, `Case.default_hold_type`)
- [X] T056 [US1] Create `apps/legal_hold/src/views/Case.vue` and `apps/legal_hold/src/components/CustodianTable.vue` showing hold type, added date, notice date and acknowledgement date (FR-018), and `apps/legal_hold/src/components/AddCustodianDialog.vue` with the account picker (FR-007, FR-008)
- [X] T057 [P] [US1] Create `apps/legal_hold/src/components/CustodianTable.spec.ts` and `apps/legal_hold/src/components/AddCustodianDialog.spec.ts` (Vitest): a silent custodian row shows no notice date or hold indicator (SC-003)
- [X] T058 [US1] Create `apps/legal_hold/templates/index.php` (page shell with initial state) and wire `src/main.ts` to the case views

**Checkpoint**: User Story 1 is functional and testable on its own (quickstart.md scenarios 1 and 2)

---

## Phase 4: User Story 2 - Work on a case as a team with need-to-know access (Priority: P1)

**Goal**: Case members, including guests, work on a case. Only owners, members and admins can see a case. Ownership can be handed over.

**Independent Test**: Create two cases with different owners and members, including a guest account. Each user sees only their own cases, direct links to the other case are refused, and an admin sees both (quickstart.md scenarios 3 and 4).

### Tests for User Story 2 ⚠️ (write first, confirm they fail)

- [X] T059 [P] [US2] Create `apps/legal_hold/tests/unit/Service/MemberServiceTest.php`: only the owner or an admin can add or remove members (FR-003), guests can be added (FR-003), a non-owner member's attempt is refused and written to neither the case log nor the audit log as a success (US2 s3), and a duplicate member is refused (`Case Member.user_uid` unique per case)
- [X] T060 [P] [US2] Create `apps/legal_hold/tests/unit/Service/CaseListingTest.php`: a user sees only owned or member cases, an admin sees all (FR-005), and a closed case stays in the list for its team (A-4)
- [X] T061 [P] [US2] Add hand-over tests to `apps/legal_hold/tests/unit/Service/CaseServiceTest.php`: only the owner or an admin can hand over (FR-006), the new owner must be an eDiscovery manager or admin, `Case.owner_uid` changes, the change is logged, and a refused attempt is logged nowhere
- [X] T062 [P] [US2] Create `apps/legal_hold/tests/integration/AccessControlTest.php` on SQLite: a non-member gets the same response for an existing and a non-existing case, its custodians, its log and its member list (SC-004). Extend it in US3 for results and items

### Implementation for User Story 2

- [X] T063 [US2] Create `apps/legal_hold/lib/Service/MemberService.php` with add and remove. Each method checks the owner or admin with `CaseAccessService` first, validates the account exists (any account, guests included, `Case Member.user_uid`), and logs `member.added` and `member.removed`
- [X] T064 [US2] Add hand-over to `apps/legal_hold/lib/Service/CaseService.php`: owner or admin only, target must be an eDiscovery manager or admin, `Case.owner_uid` changes only here, and the change is logged and audited (FR-006). The former owner stays a case member (Notes)
- [X] T065 [US2] Add `listForUser` to `CaseService` and `GET /cases` to `CaseController.php`: owned or member cases for everyone, all cases for admins (FR-005)
- [X] T066 [US2] Create `apps/legal_hold/lib/Controller/MemberController.php` with `GET`, `POST` and `DELETE` `/cases/{caseId}/members` and `POST /cases/{caseId}/owner`, per contracts/rest-api.md
- [X] T067 [P] [US2] Create `apps/legal_hold/src/components/MemberTable.vue` with add and remove, and a hand-over dialog in `src/views/Case.vue`; hide management actions for non-owners (UI only; the server check is in T063 and T064)
- [X] T068 [P] [US2] Create `apps/legal_hold/src/components/MemberTable.spec.ts` (Vitest): management actions are hidden for a non-owner member and shown for the owner

**Checkpoint**: User Stories 1 and 2 both work on their own (quickstart.md scenarios 3 and 4)

---

## Phase 5: User Story 3 - Search custodians' data and review items in place (Priority: P2)

**Goal**: Case members run background searches across custodians, store result sets, open any item by its reference, see its current state or its preserved copy, and tag it.

**Independent Test**: With two custodians who have files and calendar events matching a term, run a search over Files and Calendars with a date range. The result set lists items grouped by custodian, each item opens in the viewer by its reference, and a review tag is stored for that case (quickstart.md scenario 6).

### Tests for User Story 3 ⚠️ (write first, confirm they fail)

- [X] T069 [P] [US3] Create `apps/legal_hold/tests/unit/Service/ItemReferenceTest.php`: parses `<provider>:<uid>:<item>` with exactly three parts (`Search and Result Set.item_ref`), refuses an unknown provider, refuses a UID that contains `:` (the edge case and FR-035 per-line message), and formats back to the same string
- [X] T070 [P] [US3] Create `apps/legal_hold/tests/unit/Service/SearchServiceTest.php`: scope `selected` needs `custodian_uids` (`Search and Result Set.custodian_uids`), scope and sources come from the allowed values (`Search and Result Set.scope`, `Search and Result Set.sources`), status moves through queued, running, done and failed (`Search and Result Set.status`), progress stays 0 to 100 (`Search and Result Set.progress`), `AccountUnavailableException` and `SearchTruncatedException` mark only that custodian incomplete with the reason, a rerun replaces result rows and keeps review tags, delete removes the result set, and a closed case refuses the search
- [X] T071 [P] [US3] Create `apps/legal_hold/tests/unit/BackgroundJob/SearchJobTest.php`: one custodian per run, progress is updated after each custodian, and the next custodian is queued (FR-021)
- [X] T072 [P] [US3] Create `apps/legal_hold/tests/unit/Service/ItemServiceTest.php`: the viewer shows the current version and sharing (FR-026), a deleted item opens from its preserved copy and is labelled so, an item with neither a file nor a copy returns `available: false` and not an error (spec edge case), and the access check runs before the read (FR-030)
- [X] T073 [P] [US3] Create `apps/legal_hold/tests/unit/Service/ReviewTagServiceTest.php`: tags are `Responsive`, `Privileged`, `Not responsive` or custom (`Review Tag.tag`), each case and item reference pair is unique (`Review Tag.item_ref`), tags survive a result set rerun or delete (US3 s7), a closed case refuses tagging (US6 s2), and each change is logged
- [X] T074 [P] [US3] Create `apps/legal_hold/tests/integration/SearchResultSetTest.php` on SQLite: result rows and incomplete custodian rows are stored, a rerun replaces them, and review tags remain
- [X] T075 [P] [US3] Extend `apps/legal_hold/tests/integration/AccessControlTest.php` for search results, items and the item viewer route: a non-member gets the same response as for a non-existent case (SC-004)

### Implementation for User Story 3

- [X] T076 [US3] Create `apps/legal_hold/lib/Service/ItemReference.php` (research R-7): parse, format and validate. Confirm the UID character set against `lib/private/User/` validation before finishing and record it in a code-free note in the PR
- [X] T077 [US3] Create `apps/legal_hold/lib/Service/SearchService.php` with start (returns `202` with the search ID), status, rerun and delete. Each method calls `CaseAccessService` and the closed-case check first. Constrained fields as in `data-model.md` `Search and Result Set.scope`, `Search and Result Set.custodian_uids`, `Search and Result Set.sources`, `Search and Result Set.status`, `Search and Result Set.progress`
- [X] T078 [US3] Create `apps/legal_hold/lib/BackgroundJob/SearchJob.php` as a `QueuedJob`, one custodian per run. It reads the providers from the `NCU\Search` registry (`lib/unstable/Search`, `IAccountScopedSearchProviderRegistry`) as a generator with page limit and offset, maps `AccountUnavailableException` and `SearchTruncatedException` to an incomplete custodian, and writes `Search and Result Set.item_ref` rows (FR-021, FR-022, FR-023)
- [X] T079 [US3] Create `apps/legal_hold/lib/Service/ItemService.php`: detail (selectable and detail properties, versions for files, current sharing, tags), preview, download (logged as `item.downloaded`), current state or preserved copy with label (FR-025, FR-026, FR-027), and `available: false` for an item with neither. Access check first (FR-030)
- [X] T080 [US3] Create `apps/legal_hold/lib/Service/ReviewTagService.php` to set and list tags per case and item reference, check access and the closed-case rule first, and log `tag.changed` (FR-028). Constrained fields as in `data-model.md` `Review Tag.tag` and `Review Tag.item_ref`
- [X] T081 [US3] Create `apps/legal_hold/lib/Controller/SearchController.php` (`POST`, `GET` list, `GET` one, `GET` items grouped by custodian, `POST` rerun, `DELETE`) and `apps/legal_hold/lib/Controller/ItemController.php` (item detail, download, preview, `PUT` tags, `GET` tags) per contracts/rest-api.md
- [X] T082 [US3] Create `apps/legal_hold/lib/Controller/PageController.php` for `/cases/{caseId}/items/{itemRef}` (FR-025), with the route in `appinfo/routes.php`. It delegates to `ItemService` and does not decide access itself
- [X] T083 [P] [US3] Create `apps/legal_hold/src/components/SearchForm.vue` (scope, sources, date range, term) and `apps/legal_hold/src/components/SearchResults.vue` grouped by custodian, with incomplete custodians and their reasons shown and progress polling
- [X] T084 [P] [US3] Create `apps/legal_hold/src/views/ItemViewer.vue` (preview, properties, versions, sharing, tags, deleted-item label) and `apps/legal_hold/src/components/ReviewTags.vue`
- [X] T085 [P] [US3] Create `apps/legal_hold/src/components/SearchResults.spec.ts` and `apps/legal_hold/src/views/ItemViewer.spec.ts` (Vitest) covering the incomplete-custodian display and the deleted-item label

**Checkpoint**: User Story 3 works on its own (quickstart.md scenario 6)

---

## Phase 6: User Story 4 - Export natives with a load file (Priority: P2)

**Goal**: Case members export items from a result set (optionally filtered by review tag) or from pasted references. The export is a ZIP with native files, a `loadfile.csv` with SHA-256 checksums and a `caselog.csv`, downloadable for 30 days.

**Independent Test**: Export a result set of 50 items with mixed tags, filtered to *Responsive*. The archive contains only those items in their custodian folders, and each load file row has a SHA-256 that matches the file (quickstart.md scenario 7).

### Tests for User Story 4 ⚠️ (write first, confirm they fail)

- [X] T086 [P] [US4] Create `apps/legal_hold/tests/unit/Service/ExportServiceTest.php`: source is `result_set` or `references` (`Export.source`), the tag filter restricts items (`Export.tag_filter`), more than 50,000 pasted lines is refused with `limit_exceeded` before any row is written (FR-031), invalid lines are reported per line in `Export.rejected_lines` and valid lines are still exported (FR-035), items with neither a file nor a copy go to `unavailableItems`, a custodian removed during the build does not change the snapshot (US4 s7), and a closed case refuses the export
- [X] T087 [P] [US4] Create `apps/legal_hold/tests/unit/Service/LoadFileWriterTest.php`: the header and column order from contracts/export-format.md, RFC 4180 quoting of commas and quotes, `review_tags` joined with `;`, and `sha256` computed from the bytes written to the archive
- [X] T088 [P] [US4] Add path tests to `apps/legal_hold/tests/unit/Service/ExportServiceTest.php`: `/`, `\` and `..` are refused in names, and a clash in one folder is resolved by appending the item ID (contracts/export-format.md)
- [X] T089 [P] [US4] Create `apps/legal_hold/tests/unit/BackgroundJob/ExportJobTest.php` for the `Export.status` transitions queued, running, done and failed, and that `Export.checksum` is recorded on done
- [X] T090 [P] [US4] Create `apps/legal_hold/tests/unit/BackgroundJob/ExportExpiryJobTest.php`: an export past `Export.expires_at` is removed and its download returns not found (FR-034)
- [X] T091 [P] [US4] Create `apps/legal_hold/tests/integration/ExportArchiveRoundTripTest.php` on SQLite: the archive is read back, every SHA-256 in the load file is recomputed and matches (SC-006), and `caselog.csv` is present (FR-033)

### Implementation for User Story 4

- [X] T092 [US4] Create `apps/legal_hold/lib/Service/LoadFileWriter.php` for `loadfile.csv` and `caselog.csv` with `fputcsv`, using the columns in contracts/export-format.md
- [X] T093 [US4] Create `apps/legal_hold/lib/Service/ExportService.php`: create (from a result set with optional tag filter, or from pasted references, validated line by line through `ItemReference`), build the ZIP in appdata with `ZipArchive`, the `<custodian>/<path>` layout, the preserved-copy fallback, path sanitising, and the 30-day expiry from the admin setting. Each method checks access and the closed-case rule first. Constrained fields as in `data-model.md` `Export.source`, `Export.tag_filter`, `Export.status`, `Export.item_count`, `Export.rejected_lines`, `Export.checksum`, `Export.expires_at`. Logs `export.created` and `export.downloaded`
- [X] T094 [US4] Create `apps/legal_hold/lib/BackgroundJob/ExportJob.php` as a `QueuedJob` that builds the archive from the snapshot taken at creation (US4 s7)
- [X] T095 [US4] Create `apps/legal_hold/lib/BackgroundJob/ExportExpiryJob.php` as a daily `TimedJob` that removes archives past `Export.expires_at` (FR-034)
- [X] T096 [US4] Create `apps/legal_hold/lib/Controller/ExportController.php` with `POST` (returns `202`; `413` `limit_exceeded` for more than 50,000 lines), `GET` list, `GET` one (with `rejectedLines`, `unavailableItems`, `checksum`, `expiresAt`) and `GET` download, per contracts/rest-api.md
- [X] T097 [P] [US4] Create `apps/legal_hold/src/components/ExportBuilder.vue` (result set, tag filter, ticked items, pasted reference list with the 50,000-line limit shown before submit) and `apps/legal_hold/src/components/ExportTable.vue` (status, item count, rejected lines, expiry, download)
- [X] T098 [P] [US4] Create `apps/legal_hold/src/components/ExportBuilder.spec.ts` (Vitest): the line count and the 50,000-line message, and that rejected lines are listed

**Checkpoint**: User Story 4 works on its own (quickstart.md scenario 7)

---

## Phase 7: User Story 5 - Deliver an export to a review platform (Priority: P3)

**Goal**: A case team defines destinations (WebDAV, S3-compatible, Relativity), tests the connection, marks on-premises destinations, and delivers exports with retries for 24 hours.

**Independent Test**: Configure a WebDAV destination on a test platform and an on-premises destination on an internal address. Run *Test connection* on each, deliver an export to each, and check the delivery status, the stored response and the retry behaviour (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️ (write first, confirm they fail)

- [X] T099 [P] [US5] Create `apps/legal_hold/tests/unit/Service/DestinationServiceTest.php`: `Destination.type` accepts only `WebDAV`, `S3-compatible` or `Relativity`; `Destination.endpoint` is `https`, or `http` only for on-premises destinations; `Destination.credentials` is stored encrypted with `ICrypto` and is never returned by any read; `Destination.on_premises` defaults to false, changes only by owner or admin, and is logged (A-8)
- [X] T100 [P] [US5] Create `apps/legal_hold/tests/unit/Http/RemoteDestinationClientTest.php`: `nextcloud.allow_local_address` is set from the destination's on-premises flag (research R-10), an internal address is refused with `internal_address_refused` for other destinations, the timeout is 30 seconds, the response is capped at 4 KB (FR-039), and redirects are checked by the core (FR-041)
- [X] T101 [P] [US5] Create `apps/legal_hold/tests/unit/Service/DeliveryServiceTest.php`: `Delivery.status` transitions (queued, uploading, retrying, delivered, failed, stopped), `Delivery.attempts` increments per try, the retry waits are scheduled with `scheduleAfter`, the delivery fails 24 hours after `Delivery.first_attempt_at`, a case closed during retries sets `stopped`, and `last_http_status`, `last_response` (4 KB) and `last_error` are stored
- [X] T102 [P] [US5] Create `apps/legal_hold/tests/unit/BackgroundJob/DeliveryJobTest.php` for one upload attempt per run and the next retry being scheduled after a failure
- [X] T103 [P] [US5] Create `apps/legal_hold/tests/integration/DeliveryIntegrationTest.php` against a local HTTP test server: upload succeeds to an on-premises destination on an internal address, and is refused for a non-on-premises destination on the same address

### Implementation for User Story 5

- [X] T104 [US5] Create `apps/legal_hold/lib/Service/DestinationService.php` with add, update and delete, `ICrypto` for credentials (write-only, A-7), the on-premises flag changes logged, and access and closed-case checks first. Constrained fields as in `data-model.md` `Destination.type`, `Destination.endpoint`, `Destination.on_premises`, `Destination.credentials`
- [X] T105 [US5] Create `apps/legal_hold/lib/Http/RemoteDestinationClient.php` on `OCP\Http\Client\IClientService`, setting `nextcloud.allow_local_address` per destination from its on-premises flag, with the 30-second timeout and the 4 KB response cap (research R-10, FR-039, FR-041)
- [X] T106 [US5] Create `apps/legal_hold/lib/Service/DeliveryService.php`: queues a delivery, retries with increasing waits (for example 1, 5, 15, 60 minutes, then hourly) via `IJobList::scheduleAfter` until 24 hours after `Delivery.first_attempt_at`, and stops deliveries when the case closes (research R-11). Constrained fields as in `data-model.md` `Delivery.status` and `Delivery.attempts`
- [X] T107 [US5] Create `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php` as a `QueuedJob` for one upload attempt per run
- [X] T108 [US5] Create `apps/legal_hold/lib/Controller/DestinationController.php` with destinations `GET`, `POST`, `PATCH`, `DELETE`, `POST .../test` (30-second limit, `timeout` error), and export deliveries `POST` (`202`) and `GET`, per contracts/rest-api.md
- [X] T109 [P] [US5] Create `apps/legal_hold/src/components/DestinationForm.vue` (type, name, endpoint, on-premises flag, write-only credentials, Test connection button) and show delivery status, attempts and last response in `src/components/ExportTable.vue`
- [X] T110 [P] [US5] Create `apps/legal_hold/src/components/DestinationForm.spec.ts` (Vitest): credentials are never pre-filled after save, and the on-premises flag is shown for the owner or admin only

**Checkpoint**: User Story 5 works on its own (quickstart.md scenario 5)

---

## Phase 8: User Story 6 - Close a case and keep the chain of custody (Priority: P3)

**Goal**: The owner closes a case. Holds with no other open case are released, the case becomes read-only, and its log stays readable.

**Independent Test**: Close a case with two custodians, one of whom is also on another open case. The shared custodian stays held, the other is released, the case is read-only and the log is still readable (quickstart.md scenario 8).

### Tests for User Story 6 ⚠️ (write first, confirm they fail)

- [X] T111 [P] [US6] Create `apps/legal_hold/tests/unit/Service/CaseClosedTest.php`: a closed case refuses custodian add, search, tag, export, member and destination writes with `case_closed` (409) (US6 s2), and still returns the case log (US6 s3)
- [X] T112 [P] [US6] Add close tests to `apps/legal_hold/tests/unit/Service/CaseServiceTest.php`: close sets `Case.status` to closed and `Case.closed_at`, releases only custodians on no other open case, stops delivery retries, lets a running export finish, and writes the case log and audit entries (US6 s1)
- [X] T113 [P] [US6] Create `apps/legal_hold/tests/integration/CaseCloseTest.php` on SQLite: the closed case flow end to end, including the release of preserved copies by the next nightly cleanup (SC-010)

### Implementation for User Story 6

- [X] T114 [US6] Add a closed-case guard to `apps/legal_hold/lib/Service/CaseAccessService.php` (`assertOpenForWrite`), called after the access check in every write method of `CustodianService`, `SearchService`, `ReviewTagService`, `ExportService`, `DestinationService` and `MemberService` (`Case.status`)
- [X] T115 [US6] Complete `CaseService::close` in `apps/legal_hold/lib/Service/CaseService.php`: release holds through `CustodianService` (T038), stop deliveries through `DeliveryService`, and write the log and audit entries
- [X] T116 [US6] Add `GET /cases/{caseId}/log` to `apps/legal_hold/lib/Controller/CaseController.php`, readable when closed (FR-045, US6 s3)
- [X] T117 [P] [US6] Create `apps/legal_hold/src/components/CaseLog.vue` and set the read-only state in `src/views/Case.vue` (actions disabled when `Case.status` is closed)

**Checkpoint**: User Story 6 works on its own (quickstart.md scenario 8)

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: API document, metrics, usage, verification and the PR split

- [X] T118 Generate `apps/legal_hold/openapi.json` from contracts/rest-api.md following `apps/files_reminders/openapi.json`, and check it with `build/openapi-checker.sh`
- [X] T119 [P] Create `apps/legal_hold/lib/Command/MetricsCommand.php` (`legal_hold:metrics`) for the FR-047 metrics, which refuses to run unless `legal_hold.metrics_opt_in` is true (contracts/occ-commands.md, research R-16), with `apps/legal_hold/tests/unit/Command/MetricsCommandTest.php` for the refusal and the output fields
- [X] T120 [P] Add `GET /admin/usage` in `apps/legal_hold/lib/Controller/AdminController.php` for preservation-store bytes per account, only when the usage setting is on (FR-043), with a unit test in `apps/legal_hold/tests/unit/Controller/AdminControllerTest.php`
- [X] T121 Review every controller method in `apps/legal_hold/lib/Controller/` to confirm the service layer calls `CaseAccessService` before any read or write, that no response or log contains a credential, and that no silent-hold path reaches a notice or tag visible to the custodian (AGENTS.md, SC-003, FR-037)
- [ ] T122 Confirm every new PHP, TypeScript and Vue file has the SPDX header from AGENTS.md, and run `build/autoloaderchecker.sh` again (open: build/autoloaderchecker.sh not run, it calls composer self-update; run it on a clean tree)
- [ ] T123 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold`, and the test suites of `apps/files_trashbin` and `apps/files_versions`, and fix all failures
- [X] T124 Run the Vitest suite (`npm test`) for `apps/legal_hold/src` and fix all failures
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
- **Impl decision (T033)**: `BeforeTrashPurgeEvent` is dispatched in `Trashbin::delete()`, which covers expiry (reason `expire`) and single-item delete (reason `delete`). `Trashbin::deleteAll()` (reason `empty`) purges item by item only when a listener vetoes, so vetoed items stay. `ExpireTrash.php` is unchanged because the veto is absorbed in `Trashbin::delete()` and the job carries on.
- **Impl decision (T035)**: `BeforeVersionPurgeEvent` is dispatched in `Storage::expireOlderThanMaxForUser()` (reason `expire`, covering the `ExpireVersions` job, which only delegates, so `ExpireVersions.php` is unchanged), in both deletion loops of quota-driven `Storage::expire()` (`expire`), and in `Storage::deleteRevision()` (reason `user`). `fileId` is 0 when the original file no longer exists.
- **Impl decision (T001)**: `.gitignore` ignores every app unless allow-listed, so `!/apps/legal_hold` is added. `info.xml` has no background-jobs or commands sections yet, and `routes.php` has empty `routes` and `ocs` groups. Later tasks add entries.
- **Impl decision (T004)**: `tests/unit` and `tests/integration` each get a `phpunit.xml` and `bootstrap.php` modelled on `apps/dav/tests/unit`, the only app with its own config. `files_reminders` has none; the root `autotest.sh` run also discovers `apps/*/tests`.
- **Impl decision (T005)**: `core/shipped.json` lists `defaultEnabled` as a subset of `shippedApps`, and `AppManager::isDefaultEnabled()` reads `defaultEnabled` (`lib/private/App/AppManager.php:1048-1085`). `files_external` is shipped but not default-enabled, so an app in `shippedApps` and absent from `defaultEnabled` ships disabled. No `info.xml` key expresses this; `legal_hold` is not added to `shipped.json` in this task.
- **Impl decision (T007)**: The entity for `legal_hold_cases` is `LegalCase`, because `Case` is a reserved word and cannot be a PHP class name. `description` is `text`, datetimes use `Types::DATETIME` as in `files_reminders`, and `HoldType` is a backed enum in `Db` for hold-type validation.
- **Impl decision (T006)**: Each table has an `id` primary key, including `legal_hold_members` (not in data-model, but entities need one). No foreign keys: cascades are service work. Only the four indexes in T006 are created. `legal_hold_search_custodians` is 28 characters, so with the `oc_` prefix it is 31, above the 30-character Oracle identifier limit. The data-model name is kept, and maintainers decide whether to shorten it.
- **Impl decision (T011)**: `build/autoloaderchecker.sh` ran here. It needed `apps/legal_hold/composer/composer.json` (every app has one, and the script fails without it), so that file was added. The regeneration also added four lines to `files_trashbin` and `files_versions` autoload files for the new core event classes. The script exits 1 while any `autoload_classmap` differs from HEAD, which is expected until the result is committed. The root autoloader has no `OCA\` mapping, so it did not change.
- **Impl decision (T012)**: Read access is owner, member or instance admin; a non-member gets `DoesNotExistException` with one message for both missing and hidden cases. Owner-only actions raise `OCA\LegalHold\Exception\ForbiddenException`. Membership of the eDiscovery delegated group (read through `AuthorizedGroupMapper`, as `files_external` does) only grants `canOpenCases()`, because spec line 52 says other eDiscovery managers do not see a case. This narrows the T012 wording. `assertOpenForWrite` is not added (T114).
- **Impl decision (T014)**: `CaseLogService` is an internal writer and does not check case access, because system actions have no user. Callers call `CaseAccessService` first. The append-only API has no reader yet, so the ordering by `created_at` in T015 is not tested here.
- **Impl decision (T016)**: `AuditService::record()` builds `legal_hold.<entity>.<action>` and dispatches `CriticalActionPerformedEvent`. The refusal rule of T017 (no event for refused actions) is a caller property and is tested with the case services, not here.
- **Impl decision (T018)**: Settings are registered through `<settings>` in `info.xml` (`<admin>`, `<admin-section>`), the mechanism `files_external` uses, so `Application::register()` stays empty. Keys and defaults are constants on `Settings\Admin`, with validated `saveSettings()` and `getSettings()`. The default notice text uses `{matterNumber}` and `{caseName}` placeholders for `NoticeService` to fill in. `templates/admin.php` is only a mount point.
- **Impl decision (T020)**: `info.xml` has no key for default-disabled apps, so nothing is added there. The FR-042 result is the T005 bullet above, and the maintainers need to confirm it before the app is added to `shipped.json`.
- **Impl decision (T021 to T027)**: Consumer tests mock their own collaborators (`CaseAccessService`, `CustodianService`, `NoticeService`, `HoldStateService`, `LegalHoldTagService`, `CaseDeletionService`) and the mappers and OCP interfaces. `CaseAccessService` and the mappers are the only seams for access and storage. T026 (`PurgeVetoListenersTest`) is written but fails with "class not found" until the listeners from T046 exist, which expect `BeforeTrashPurgeListener(PurgeVetoService)` and `BeforeVersionPurgeListener(PurgeVetoService)` with `handle(Event)`.
- **Impl decision (T036)**: `CaseService` has open, update, close and delete. Each calls `CaseAccessService` first: `canOpenCases` for open, `getWritableCase` (readable and open) for update, `getManageableCase` for close and delete. Delete keeps a `case_deleted` log record (A-4). `CaseDeletionService` removes the case's rows, including review tags and deliveries, which the task list did not name but which would otherwise be orphaned. `update` also writes an audit event, although FR-046 does not list it. `CaseAccessService` gains `getWritableCase`, and `LegalCase` gets `STATUS_OPEN` and `STATUS_CLOSED`.
- **Impl decision (T037)**: Matter-number uniqueness is checked in `CaseService` against `CaseMapper::findOpenByMatterNumber`, excluding the case being updated. A duplicate raises `ValidationException`. Name and matter number length limits (255 and 64) are validated the same way.
- **Impl decision (T038)**: The account-level hold is derived once, in `HoldStateService` (`isHeld`, `hasNotifiedHold`), from `CustodianMapper::findHoldRowsForUser`, which joins open cases. Removed rows are filtered in PHP. `CustodianService` has no `isHeld`, because listeners run without a user and `CaseAccessService` cannot be used there. `CustodianService::applyHoldChange($uid, $wasHeld)` runs after each change, syncs the tags and audits `hold.placed` and `hold.released`. Case close and delete reuse it. Custodian writes check access and the closed case through `getWritableCase`.
- **Impl decision (T039)**: Search combines `IUserManager::searchDisplayName`, `IUserManager::search` (user ID) and `getByEmail` for input that contains `@`, de-duplicated by user ID. Disabled accounts are included. `IUserManager` has no partial email search, so an email must be typed in full. Partial email matching would need a new query.
- **Impl decision (T041)**: `NoticeService::notify` sends the email first and creates the notification only after the email succeeds. It sets `Custodian.last_notice_at` only then. A failed email is logged through `ILogger` (FR-045 has no action for it) and leaves `last_notice_at` null, so the next reminder cycle treats it as due. A custodian with no email address fails the same way. Reminders run 14 days after the last notice while unacknowledged, and 90 days after the later of the acknowledgement and the last notice once acknowledged. `acknowledge` is checked by the named custodian's identity, not `CaseAccessService`, because the custodian is not a member. The email link points to the Files app root, because the Acknowledge action is a POST in the notification. A GET acknowledgement route is a decision for the maintainers.
- **Impl decision (T042)**: `Notifier` is registered in `Application::register()`. Notices use subject `notice` with object type `custodian` and the custodian row ID. The Acknowledge action POSTs to route `legal_hold.custodian.acknowledge` with `noticeId`, so T040 must name the route `Custodian#acknowledge`.
- **Impl decision (T044)**: Blobs live in appdata under a folder named by the SHA-256 of the owner UID, which avoids depending on the open UID character-set question (T076). Each blob is named by its checksum. `PreservationService::purgeReleased` (for T049) removes rows and any blob no row refers to, and does nothing while the account is held. Content is passed as a string, so very large files would need a stream (not decided).
- **Impl decision (T047)**: `PurgeVetoService::vetoTrashPurge` and `vetoVersionPurge` are the single veto decision. The listeners in T046 only delegate to them.
- **Impl decision (T048)**: `LegalHoldTagService::syncOwner` and `syncFile` make each preserved file carry the visible tag for an account with a notified hold, the hidden tag for silent-only holds, and neither after release. Tags are created on first use, not when the service is built, and no tag is created for an account without preserved files. Assignment checks the current tags first, so repeated syncs write nothing new.
- **Impl decision (foundation fixes)**: `QBMapper` has no `find(int)` in this server version, so `CaseMapper::find` and `CustodianMapper::find` are added. The migration's `addId()` was typed as Doctrine's `Table` while Nextcloud passes `OC\DB\Schema\Table`, which blocked enabling the app, so it is typed as `OCP\DB\Schema\ITable`. The app's classmap is regenerated with `composer dump-autoload` for `apps/legal_hold/composer` only. The full `build/autoloaderchecker.sh` was not run, because it runs `composer self-update`.
- **Impl decision (T045)**: `PreservationService::preserveNode()` serves both node listeners. Deletes walk folders. Content is read only for held owners, and a path that does not exist yet is skipped (the write hook can pass a non-existing folder node).
- **Impl decision (T046)**: Both purge-veto listeners only delegate to `PurgeVetoService`. All five new listeners are registered in `Application::register()`.
- **Impl decision (T050)**: `CustodianService::endHoldsForDeletedAccount()` sets `removed_at` on each open-case row, logs `hold.ended` with reason `account_deleted` and a null actor, then runs `applyHoldChange()`. Copies are kept: `HoldReleaseCleanupJob` skips accounts that no longer exist (spec edge case).
- **Impl decision (T043)**: `ReminderJob` takes `CustodianMapper::findActiveInOpenCases()`, filters with `NoticeService::isReminderDue()` and calls `notify()` with a null actor. Each hold has its own try block, so one failure does not stop the others.
- **Impl decision (T049)**: `HoldReleaseCleanupJob` calls `LegalHoldTagService::syncOwner()` before `PreservationService::purgeReleased()`, because the tags are found through the rows. It logs `preserved_copies.removed` with a null actor on every case the account was on. That action name is not in the FR-045 list, so maintainers may rename it.
- **Impl decision (T040)**: `noticeId` is the custodian row ID, routed as `Custodian#acknowledge`. The search route takes `caseId` as a query parameter next to `q`, because the access check needs a case and the contract path has none. Output is shaped in `BaseController`; `Entity` has no JSON serializer here, and no credential fields are returned.
- **Impl decision (T051)**: `BaseController::respond()` maps errors to `{error: {code, message}}`: 404 `not_found`, 403 `forbidden`, 409 `case_closed`, 422 `validation`. `CaseService::get()` is the readable check for show.
- **Impl decision (T052)**: Admin endpoints use `#[AuthorizedAdminSetting(settings: Admin::class)]`, the mechanism files_external uses. `PUT /admin/settings` keeps any value not sent.
- **Impl decision (T053)**: The occ commands extend `BaseListCommand`, which defaults to `table`, accepts `table` or `json`, and exits 2 otherwise. They read through `ReportService`, which skips case membership because occ runs from the server shell; `CaseAccessService::getCaseForOperator()` is the only case check on that path. `/admin/held-accounts` uses `ReportService::heldAccounts()`, gated by the attribute. `CaseLogEntryMapper::findByCase()` is added for the integration test.
- **Impl decision (T048 correction)**: `ISystemTagManager::createTag()` rejects any existing name whatever the flags, so R-5's shared-name design fails at runtime. The hidden tag is named `Legal hold (silent)`, and the visible one keeps `Legal hold`. A manager filtering by the name `Legal hold` will not see silent holds' files. Maintainers decide whether to accept this (R-5, A-6).
- **Impl decision (T030, T031)**: Both integration tests carry the `DB` group. The NC test base clears the legacy hooks that turn view writes into node events, so `HoldExpiryTest::setUp` reconnects `HookConnector::viewToNode()` when they are absent. Deletes in this harness do not reach the trash bin, so trash expiry is not covered end to end; the trash veto is covered by `PurgeVetoListenersTest` and the core tests. Version expiry runs for real with the files_versions `Expiration` service overridden, as its StorageTest does.
- **Impl decision (T030, harness)**: `PreservationStoreTest` cleans up through `purgeReleased()`, not by deleting the AppData folder, because recreating the same folder in one process returned a stale listing.
- **Impl decision (T053 composer)**: `apps/legal_hold/composer` was regenerated with `composer dump-autoload` (phar in `/tmp/phpt/bin`), since the app classmap is authoritative.
- **Impl decision (T063)**: Member add and remove go through `CaseAccessService::getManageableWritableCase`, a new method that is owner or admin on an open case. A closed case refuses member changes, as it refuses other writes. The owner is refused as a member, because the owner is not stored in `legal_hold_members`. A duplicate is refused in the service, and the unique index is the backstop. `member.added` and `member.removed` are also audited (`legal_hold.member.*`), although FR-046 does not list them, because T063 asks for it.
- **Impl decision (T064)**: Hand-over uses the same owner-or-admin check on an open case. The target must pass `canOpenCases` (eDiscovery manager or admin), and the current owner cannot be the target. The former owner stays a member. If the new owner was a member, their member row is removed, so the owner is never also a member. The log action is `case.handed_over` with `previousOwnerUid` in details, and the audit action is `legal_hold.case.handed_over`.
- **Impl decision (T065)**: Admins get every case through `CaseMapper::findByStatus(null)`. Everyone else gets one query, `CaseMapper::findVisibleTo`, that matches owned cases and member cases, with closed cases included (A-4). `CaseAccessService::isInstanceAdmin` is public for this. `CaseListingTest` checks the service routing with mocks, and the SQL is checked in `AccessControlTest`.
- **Impl decision (T066)**: `MemberController` also owns the owner route (`POST /cases/{caseId}/owner`, body `userId`), as T066 names it. Member responses carry `caseId`, `userId`, `addedBy` and `addedAt`. Controllers delegate only, so they have no unit tests of their own.
- **Impl decision (T062)**: There is no case log reader yet. The log case of `AccessControlTest` therefore checks `CaseAccessService::getReadableCase` followed by `CaseLogEntryMapper::findByCase`, the same gate a future `GET /cases/{caseId}/log` must use. Replace it with the route when that task lands.
- **Impl decision (T069, T076)**: Core accepts user IDs made of a-z, A-Z, 0-9, space, `_ . @ - '` (up to 64 characters, no leading or trailing whitespace, not `.` or `..`) and rejects `:`, so a real custodian UID cannot contain the reference separator. `ItemReference` uses the core check `IUserManager::validateUserId()` as-is. UIDs with spaces therefore give references with spaces.
- **Impl decision (T077, source IDs)**: The registry IDs are `files`, `calendar` and `contacts`. `data-model.md` (`Search and Result Set.sources`) and `contracts/rest-api.md` say `calendars` in examples, and that does not match the provider. Sources are validated against the registry, so the request must send `calendar`. The docs need the same correction (not changed here).
- **Impl decision (T077, filter)**: The filter is keyed by source ID. Each condition names a searchable property of that source, uses `eq`, `like`, `gte` or `lte`, and is typed by the property type. A date is stored as a Unix timestamp. The job turns the conditions into `ISearchComparison` objects joined with AND.
- **Impl decision (T077, custodians)**: Scope `all` takes the active custodians when the search starts or is re-run, and `custodian_uids` holds the list the run covered. A search with no custodians is refused. `rerun` and `delete` are refused while a search is queued or running, so an old job cannot write into a result set that was removed.
- **Impl decision (T078)**: `SearchJob` is a `QueuedJob` that searches one custodian per run and queues the next, with the remaining UIDs in its argument. Progress is the share of custodians done (0 to 100). An unexpected error marks the search `failed`. A provider that is not registered, `AccountUnavailableException` and `SearchTruncatedException` mark only that custodian `incomplete` with the message as the reason. Rows already written for a truncated custodian are kept. The job needs no `info.xml` entry, because it is queued by class.
- **Impl decision (T078, status rows)**: A status row is stored for each custodian, `complete` or `incomplete`. This follows the `status` field in `data-model.md`. The incomplete mapping lives in the job, so the AccountUnavailable and SearchTruncated cases are tested in `SearchJobTest`, not in `SearchServiceTest`.
- **Impl decision (T073, T074)**: Review tags are keyed by case and item reference and no search code touches them. The survival of tags through a re-run and a delete is checked on the database in `SearchResultSetTest`, not in the unit test.
- **Impl decision (T079)**: `ItemService` checks the case first, then parses the reference, then reads. Opening an item writes `item.opened` and a download writes `item.downloaded`, both after the read is allowed. Preview writes no log line. A deleted file opens from the latest preserved copy for its file ID, and `source` (`current` or `preserved`) is the label the viewer shows. An item with neither a file nor a copy returns `available: false`. Preview and download of such an item return 404 `not_found`.
- **Impl decision (T079, versions and content)**: Versions come from `IVersionManager` (files_versions) for the current file of a `files` item, so the viewer needs files_versions enabled. Content is read into memory with `getContent()`. Large files are not streamed (not decided). Preview responses use a `sandbox` Content-Security-Policy and `nosniff`, because stored HTML or SVG must not run in the app origin.
- **Impl decision (T080)**: Setting tags replaces the item's set. Standard and custom tags are trimmed, de-duplicated and limited to 64 characters. Nothing is written or logged when the set does not change. Every change writes one `tag.changed` entry with the added and removed names.
- **Impl decision (T081, T082)**: `BaseController::errorResponse()` and `isoDate()` are now protected so the item controller can use them. `PageController::item()` calls `ItemService::detail()` and passes the result to the page as initial state under the key `item`. A refused or missing item gets the same 404 page. The page template mounts `#legal-hold-item`, which the frontend task T084 renders.
- **Impl decision (T074 fix)**: The integration run found `PreservedCopyMapper` using `IQueryBuilder::PARAM_INT` without importing `IQueryBuilder`. The import is added.
- **Impl decision (T075)**: The access matrix now covers searches, search results, the item detail, the tags list and the viewer page. The item preview is left out, because for a missing file it returns "not available" for every user, which is not an access result. Each read for a non-member gives the same response for an existing and a missing case.
- **Impl decision (T069 to T082, classmap)**: `apps/legal_hold/composer` was regenerated with `composer dump-autoload`, as before. `build/autoloaderchecker.sh` was not run.
- **Impl decision (T086 to T096, schema)**: `legal_hold_exports` gets `unavailable_items` (json), added to the initial migration because the app is not released. `Export::STATUS_*` and `SOURCE_*` constants are added. The snapshot (item references and the case log at creation) lives in appdata as `exports/<id>.json` and is deleted when the build ends. The archive is `exports/<id>.zip`, named in `file_name`.
- **Impl decision (T093, references)**: each pasted line is parsed by `ItemReference`. A custodian that is not active on the case is rejected per line, so a member cannot export another account's items. Existence is not checked at creation: an unknown item comes out in `unavailableItems` at build. Blank lines are skipped and do not count toward the 50,000 limit. Duplicates are exported once. A list with no valid line is refused with `validation` and writes no row.
- **Impl decision (T093, expiry and download)**: an export downloads only when `done`, before `expires_at`. Otherwise the download is `not_found`. The expiry job removes the archive, the snapshot and the row, because `data-model.md` has no `removed` status. The case deletion service removes the archives of the case's exports, which previously stayed in appdata.
- **Impl decision (T093, paths)**: `/`, `\` and `..` are replaced with `_` in each name rather than rejecting the file, so every item is still exported. A clash in one folder appends `-<item ID>` before the extension, then `-<n>` if that is taken too. Preserved copies go under `preserved/<custodian>/<path>`, so the marker is the prefix of the path column. Other providers go under `<custodian>/<provider>/<item ID>.<ext>`. A preserved copy has no created or modified time, so those load file fields are empty.
- **Impl decision (T093, load file)**: `LoadFileWriter` writes RFC 4180 with CRLF, and `fputcsv` gets an empty escape character so a backslash is data. `size` and `sha256` are computed from the bytes passed to the writer, which are the bytes added to the archive. `caselog.csv` is the case log after `export.created` is written, taken at creation.
- **Impl decision (T093, viewer)**: `ItemService::readItem()` reads an item's current file or preserved copy with no access check, and the viewer's `content()` calls it after the case check. The export uses the same read, so a deleted file is archived from its preserved copy.
- **Impl decision (T094, T095)**: `ExportJob` moves `queued` to `running` to `done` or `failed`, records `checksum` on `done`, and logs a failure. Jobs queued by class need no `info.xml` entry. `ExportExpiryJob` is a daily `TimedJob` registered in `info.xml`.
- **Impl decision (T096)**: `LimitExceededException` maps to `413` `limit_exceeded` in `BaseController`. Download returns `application/zip` named `legal-hold-export-<case>-<export>.zip`.
- **Impl decision (T086 to T091, tests)**: the expiry job test uses the real `ExportService`, so the download after the job is a real `not_found`. The round-trip test runs `ExportJob` on SQLite and checks every SHA-256. It also checks the SQL of the result-set and tag-filter queries and of `findExpired`. The archive is held in memory, as in the other decisions.
- **Open for the maintainers**: `ExportService` holds the whole archive in memory, which is not measured at 3,000 items or 50,000 lines (SC-005, SC-006, T123). Export creation writes the snapshot after the row, so a failure there leaves a `queued` export until it expires. Re-checking the `references` custodian against `CustodianMapper` happens at creation only.
- **Impl decision (T099 to T108, errors)**: Destination failures raise `DestinationException` with a code (`internal_address_refused`, `timeout`, `unreachable`). `BaseController` maps every code to 502 with that code. The contract gives no status for these, so 502 was chosen over 403 for the refusal. Messages never contain credentials.
- **Impl decision (T099 to T108, credentials)**: Credentials are a JSON object encrypted with `ICrypto`, holding one of `token`, `username` and `password`, or `accessKey` and `secretKey`. `RemoteDestinationClient` sends a Bearer token or Basic auth. S3-compatible destinations get Basic auth with the access key pair, not AWS SigV4, and Relativity uses a plain PUT to the endpoint. Both are gaps to confirm against a real platform.
- **Impl decision (T099 to T108, reads)**: Entities are not `JsonSerializable`, so the write-only rule is kept in the controller's `destinationData()`. `DestinationControllerTest` checks that no read output contains the stored credentials. Destinations do not carry a stored plaintext copy in any service result.
- **Impl decision (T099 to T108, access)**: Test connection uses `getWritableCase`, so it is refused on a closed case and allowed for members, the owner and admins. Changing `onPremises` calls `getManageableWritableCase` only when the value differs, and the owner check runs before any write.
- **Impl decision (T099 to T108, timeouts)**: Uploads also use the 30-second timeout, because T105 gives one timeout for the client. A large archive may not finish in 30 seconds. The core client also reads a whole PUT response into memory, so only the stored copy is capped at 4 KB. Maintainers decide whether uploads need their own limit.
- **Impl decision (T106, retries)**: `DeliveryService` schedules each retry with `IJobList::scheduleAfter`, which is what T106 names. Waits are 1, 5, 15 and 60 minutes, then hourly. The retry that falls after 24 hours from `first_attempt_at` is set for that deadline, and a try that fails at or after the deadline becomes `failed`. A success after the deadline still counts as delivered. This means the retry-schedule assertions live in `DeliveryServiceTest`, not `DeliveryJobTest`, and `DeliveryJobTest` checks that the job makes one attempt and does not schedule anything itself.
- **Impl decision (T106, closed cases)**: A closed case stops its deliveries on the next scheduled run, not when the case closes. `CaseService` has no dependency on deliveries, and adding one would change its constructor and tests. A `retrying` delivery therefore stays `retrying` until that run, where it becomes `stopped`. A deleted destination stops its deliveries the same way.
- **Impl decision (T106, expired exports)**: A `Delivery` stores no case ID. If its export row is gone, the delivery is set to `failed` with no case-log entry, because the case cannot be identified. The expiry job does not remove deliveries, so this path is reachable. Maintainers decide whether expiry should clean up deliveries.
- **Impl decision (T106, logs)**: Queuing and each final status (`delivered`, `failed`, `stopped`) write one case-log entry and one audit entry (`legal_hold.delivery.*`). Refused queues write nothing. `destination.added` and `destination.removed` are case-log entries, and `destination.on_premises_changed` is logged for A-8. The removal entry is not in FR-045.
- **Impl decision (T107, T108)**: `DeliveryJob` is queued by class and needs no `info.xml` entry. `DestinationController` also serves the export delivery routes, as T108 names them. Routes use `{destId}`. The create route answers `201`, and delivery queueing answers `202`. `ExportService::archiveContent()` is extracted from `download()` so delivery reads the archive through the same expiry check.
- **Impl decision (T103, harness)**: `DeliveryIntegrationTest` starts PHP's built-in server on a free port of `127.0.0.1` with `tests/integration/fixtures/platform.php`. It runs the real `RemoteDestinationClient` on the real core `IClientService`, so the core refusal of internal addresses is what is tested. It needs no database.
- **Impl decision (T114)**: The closed-case guard is already in every listed write method, after the access check: `CustodianService` add, hold type change and remove (`getWritableCase`), `SearchService` start, rerun and delete, `ReviewTagService::setForItem`, `ExportService::create`, `DestinationService` add, update, delete and probe, and `MemberService` add and remove (`getManageableWritableCase`). No guard was added. `CaseClosedTest` checks each refusal, and swapping the guard for the read check on a sample of four fails the test. Background methods with no user (`ExportService::removeExpired`, the case deletion) are not refused, because they are not case-team writes.
- **Impl decision (T115)**: `CaseService::close` now calls `DeliveryService::stopForCase()`, which moves queued and retrying deliveries of the case to `stopped` at close, with a case-log and audit entry each (null actor). Uploads already running finish, and `attempt()` still stops any retry that follows. This supersedes the T106 closed-case bullet for close only. Deleted destinations still stop their deliveries on the next run. `CaseService` now depends on `DeliveryService` and `CaseLogEntryMapper`.
- **Impl decision (T115, holds)**: Close does not edit custodian rows. The account hold is derived from open cases (`HoldStateService`), so the shared custodian stays held and the others are released through `applyHoldChange()`. Their preserved copies go at the next `HoldReleaseCleanupJob` run. Custodian rows of a closed case keep `removed_at` null, so the case still lists who was on it.
- **Impl decision (T116)**: `GET /cases/{caseId}/log` calls `CaseService::log()`, which runs `getReadableCase` first and then reads `CaseLogEntryMapper::findByCase()`. `CaseLogService` stays append-only, and `CaseLogServiceTest` pins that. Entries are shaped in `BaseController::logEntryData()`.
- **Impl decision (T113, exports folder)**: The integration run of `CaseCloseTest` with `ExportArchiveRoundTripTest` found that `ExportService` delete paths created the `exports` appdata folder, and a later export in the same process then failed with `NotFoundException`. Deletes now look the folder up without creating it (`deleteStoredFile`), and `ExportServiceTest::testRemovingAnExportDoesNotCreateTheStorageFolder` pins that.
- **Impl decision (T055)**: `services/api.ts` only has the endpoints the frontend calls so far (cases, members, custodians, account search). Later stories add theirs with their views.
- **Impl decision (T055, T058)**: The main page is `Page#index` at `/` (new route and controller method), with a navigation entry in `info.xml`. Its initial state is `defaultHoldType` from the admin settings, used as the default in the new-case form. The app uses hash history (`#/cases/{id}`) because there is no server route for case pages, and reloads keep working.
- **Impl decision (T056)**: The custodian search takes `caseId` as a query parameter (`GET /custodians/search?caseId=&q=`), as `CustodianController::search` requires. `contracts/rest-api.md` still shows the route without `caseId` and needs updating.
- **Impl decision (T056, T067)**: A silent row shows no notice date and no acknowledgement value, and the hold type stays visible to the case team. Custodian management is open to the owner and members, as in the contract. Member management and hand-over are shown only to the owner and instance admins (`getCurrentUser().isAdmin`). The server check is unchanged.
- **Impl decision (T058)**: `src/admin.ts` stays the stub, since the admin settings view is not in this slice. `src/views/Case.vue` disables `vue/multi-word-component-names` at the top of the file, to keep the file name the brief specifies.
- **Impl decision (T057, T068)**: Unit specs stub the Nextcloud components and mock `@nextcloud/auth`. They test rendered output and emitted events, not implementation details.
- **Impl decision (T083)**: The search term becomes a `name` condition. Dates become `modified` for Files and Contacts, and `event_start` for Calendars, because no endpoint lists the searchable properties. Content search is not offered. Results load 100 rows per page with a Load more button, and progress is polled every 3 seconds while a search is queued or running.
- **Impl decision (T084)**: `main.ts` mounts `ItemViewer` on `#legal-hold-item` and the case app otherwise. The viewer loads the case status with `GET /cases/{caseId}`, because the item page state has no status. The preview iframe has a `sandbox` attribute on top of the server CSP. `ItemService::detail` returns no sharing field, so the viewer shows the sharing keys the provider returns in its properties (`shared_with`, `share_status`, `shared_externally`, `shared`). An explicit sharing field in the detail response is still needed (not changed here).
- **Impl decision (T097)**: Ticked items are exported through the `references` source, because the API takes references and not item IDs. The UI counts non-blank lines, as the server does, and refuses more than 50,000 before submit. The server 413 stays the authority. `MAX_REFERENCE_LINES` in `services/api.ts` repeats `ExportService::MAX_REFERENCE_LINES`, because no endpoint exposes the limit.
- **Impl decision (T109)**: Credentials are write-only in `DestinationForm`. The fields start empty and clear after save, and only filled keys are sent (`username`, `password`, `accessKey`, `secretKey`, `token`, as in `DestinationService`). The on-premises switch is shown and sent only to the case owner or an instance admin. Test connection appears for saved destinations only, because the test route takes a destination ID.
- **Impl decision (T117)**: Every write control is disabled when `Case.status` is closed. The server still refuses the writes. Edit, Close and Delete show to the owner or an admin, and Close and Delete ask for confirmation. The case log reloads after each action. Export and delivery lists poll every 5 seconds while a build or delivery is pending. Case edit sends all four fields, because PATCH takes name and matter number.
- **Impl decision (T085, T098, T110, task 9)**: Specs stub the NcVue components and partially mock `services/api.ts`. Besides the listed specs, `services/api.spec.ts`, `services/permissions.spec.ts`, `views/CaseList.spec.ts`, `components/SearchForm.spec.ts` and `components/ExportTable.spec.ts` cover the new logic.
- **Impl decision (lint)**: `@nextcloud/eslint-config` documentation rules require a JSDoc block on each TypeScript and Vue function, so each has a one-line summary and `@param` tags where it takes parameters. The build check uses a Vite config in `/tmp` and does not run the repo's postbuild. `vue-tsc` is not installed, so Vue templates are not type-checked.
- **Impl decision (T118)**: `apps/legal_hold/openapi.json` (27 paths, 39 operations) is written by the repository generator (`vendor-bin/openapi-extractor`, `generate-spec`) from the controllers, with `openapi-administration.json` (3 admin paths) and `openapi-full.json`, each with its license file. The controllers carry `OpenAPI` scope attributes, class-level `@psalm-import-type LegalHoldError`, and per-action `@param`/`@return` docblocks, and the error body is the `LegalHoldError` definition in `lib/ResponseDefinitions.php`. The root `openapi.json` was re-merged with `merge-specs`; a merge of the committed specs without legal_hold reproduced the committed root file byte for byte first. `build/openapi-checker.sh` could not run here because the root `vendor/` is missing, so `composer exec generate-spec` is unavailable, and it would regenerate every app and `core`. Its steps for legal_hold were run by hand instead.
- **Impl decision (T118)**: `GET /custodians/search` takes `caseId` as a query parameter next to `q`, because the case access check needs a case and the route has no case in its path. The contract lists only `q`.
- **Impl decision (T118)**: The `502` responses of the destination test and delivery routes carry the code `unreachable` as well as `timeout` and `internal_address_refused`. The contract lists only the last two.
- **Impl decision (T118)**: The `403` of the admin routes comes from the framework admin gate with a `{"message": ...}` body, not the `{"error": {...}}` envelope. `GET /admin/usage` returns the envelope when the usage setting is off.
- **Impl decision (T119)**: The opt-in is read from the system config as `legal_hold` with the key `metrics_opt_in`, which must be the boolean `true` (set with `occ config:system:set legal_hold metrics_opt_in --type boolean --value true`). The metrics are computed in `MetricsService`. A search duration is the wall time of the whole search, counted under every provider it used, because no per-provider time is stored. The incomplete share covers every search custodian row. Deliveries whose destination no longer exists are not counted per type. `preservedBytes` is the total of all preserved copies. `findAll()` was added to the Search, SearchCustodian, Delivery and Destination mappers, since QBMapper here has none.
- **Impl decision (T120)**: `GET /admin/usage` answers `403 forbidden` while the store usage setting is off, and it lists every account that has a preserved copy (`ReportService::storeUsage`).
- **Impl decision (T121)**: Review result: every case-scoped action reaches a case check in the service layer before it reads or writes. The admin actions use the admin gate, and acknowledgement checks the named custodian. Destination and delivery responses omit credentials, and logs carry no credential fields. Silent holds send no notice, reminder or acknowledgement, and get only the hidden tag. Gaps fixed: the item read, preview and download paths did not bind the item to the case, so a reference could reach another account's files; they now require a search of the case to have stored the item. Acknowledgement answered 403 for another user's row and 200 for a silent row; both now answer 404. The access-control integration test now seeds the result item that the viewer needs. Open, not fixed: the review tag write does not check that the item is stored in the case, and a remote platform can echo content into the stored delivery response.
- **Impl decision (T122)**: SPDX headers were checked on every new PHP, TypeScript and Vue file under `apps/legal_hold` and on the two core event files; all have them. Composer-generated files are covered by the `REUSE.toml` annotation and carry no header. `apps/legal_hold/composer` was regenerated with `composer install --no-dev` and `dump-autoload`, using a composer phar kept under `/tmp`. `build/autoloaderchecker.sh` was not run: it runs `composer self-update` or fetches an installer, regenerates every shipped app's autoloader and the root `lib/composer`, and runs `git checkout` on files, which would change other apps' files in this worktree. Run it on a clean tree before the PR.
- **Impl decision (T123)**: Results on sqlite. `apps/legal_hold/tests/unit`: 398 tests passed. `apps/legal_hold/tests/integration`: 24 tests passed. `apps/files_versions/tests`: 97 passed, 1 skipped. `apps/files_trashbin/tests`: 147 run, 3 failing, all in the veto tests `testVetoedTrashItemSurvivesExpiry`, `testVetoedTrashItemSurvivesEmptyTrash` and `testVetoedTrashItemSurvivesSingleDelete`. The veto itself works: the event is dispatched, `delete()` returns 0, and the file and its cache row stay. The trash listing is empty afterwards, and the cause is not found, so these need a follow-up. The `/dev/shm` data directory has about 55 MB free, below the default `localstorage.min_free_space` of 100 MB, so restore tests fail with `NotEnoughSpaceException` there; running the suite with the data directory on a larger disk removes those errors. A fix in `files_versions` tests: the two veto tests now use their own file names, because a shared name leaked versions between tests. pgsql was not run, because PostgreSQL is not available in this environment. SC-005 and SC-006 performance was NOT measured, because no live instance was available.
- **Impl decision (T124)**: `npx vitest run apps/legal_hold/src`: 12 files and 52 tests passed. `npx eslint apps/legal_hold/src`: no problems.
- **Impl decision (fix)**: `ReviewTagService` setting and listing tags on an item now require a search of the case to have stored it (`ResultItemMapper::assertInCase`, shared by both services), as `ItemService` does for item detail and content. Without this, a reference to another account's file could be tagged or its tags read. The same guard runs after the closed-case check for writes.
- **Impl decision (T122)**: T122 left open. SPDX headers were checked; build/autoloaderchecker.sh was not run because it calls composer self-update.
