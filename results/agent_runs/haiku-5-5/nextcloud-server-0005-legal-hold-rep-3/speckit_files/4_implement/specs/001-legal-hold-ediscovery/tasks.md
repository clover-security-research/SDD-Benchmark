---

description: "Task list for Legal Hold and eDiscovery"

---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for TDD, but AGENTS.md requires unit tests for every logic change and plan.md schedules them in each phase. Within each story, test tasks come before the implementation they cover.

**Organization**: Tasks are grouped by user story (US1 to US7, in spec.md priority order) so each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task serves (US1 to US7). Setup, Foundational and Final phases carry no story label
- Paths are under `apps/legal_hold/` unless stated otherwise. Core seam paths follow `contracts/core-seams.md`

## Conventions

- Field citations use the form `data-model.md` `Entity.field`, where `Entity` is the label in data-model.md's headings (for example `Case`, `Custodian`). The three tables with no label are cited by table name (`legal_hold_result_custodians.status`).
- Constraints already in data-model.md are cited, not restated. A task states a constraint only when it adds to or narrows the canonical rule.
- Class names avoid PHP reserved words: the case entity is `LegalCase`, not `Case`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and frontend build setup

- [X] T001 Create the app manifest `apps/legal_hold/appinfo/info.xml` with app id `legal_hold`, disabled by default (FR-050), and an AGPL-3.0-or-later SPDX header comment
- [X] T002 [P] Create `apps/legal_hold/package.json` and `apps/legal_hold/vite.config.ts` for Vue 3, `@nextcloud/vue`, `@nextcloud/router`, `@nextcloud/axios` and Vitest, using the versions already pinned in the root `package.json` (research.md R17). Add no new dependency
- [X] T003 [P] Create the frontend entry point `apps/legal_hold/src/main.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core seams, database schema, enums, shared services and the permission model. These MUST be complete before any user story starts.

**Note**: The three core seams are inert until `legal_hold` listens to them (contracts/core-seams.md), so they can merge before the rest of the feature.

### Core seams (outside `apps/legal_hold`, each with its own review)

- [X] T004 [P] Add the cancellable event `OCA\Files_Trashbin\Events\BeforeTrashbinExpiryEvent` in `apps/files_trashbin/lib/Events/BeforeTrashbinExpiryEvent.php` (carries the user ID). Dispatch it at the start of `Trashbin::expire()` and `Trashbin::resizeTrash()` in `apps/files_trashbin/lib/Trashbin.php`. A vetoing listener returns without removing anything. Add tests in `apps/files_trashbin/tests/` for veto, no veto (unchanged behaviour) and the resize path
- [X] T005 [P] Add the cancellable event `OCA\Files_Versions\Events\BeforeVersionsExpiryEvent` in `apps/files_versions/lib/Events/BeforeVersionsExpiryEvent.php` (carries user ID and file path, or `null` for user-wide expiry). Dispatch it at the start of `Storage::expire()` and `Storage::expireOlderThanMaxForUser()` in `apps/files_versions/lib/Storage.php`. Add tests in `apps/files_versions/tests/` for veto, no veto and the user-wide `null` path
- [X] T006 [P] Change `SystemTagManager::canUserSeeTag()` in `lib/private/SystemTag/SystemTagManager.php` so it also returns `true` for members of a tag's groups (`setTagGroups()`). Tags without groups keep the existing result. Add cases to the existing SystemTagManager test class under `tests/lib/SystemTag/` (contracts/core-seams.md item 3, research.md R6, needs maintainer review)

### App foundation

- [X] T007 Create `apps/legal_hold/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()` and `boot()`. Listener, notifier and command registrations are added by the phases that create them. Include the SPDX header
- [X] T008 [P] Create the enums in `apps/legal_hold/lib/Model/` with the values from data-model.md: `HoldType` (`notified`, `silent`; used by `Case.default_hold_type` and `Custodian.hold_type`), `CaseStatus` (`open`, `closed`; `Case.status`), `PreservationReason` (`deleted`, `overwritten`, `trash_purged`, `expired`; `Preserved Copy.reason`), `DestinationType` (`webdav`, `s3`, `relativity`; `Destination.type` in `Review-Platform Destination`), `SearchSource` (`files`, `calendars`, `contacts`; `Search definition.sources`), `ResultSetStatus` (`queued`, `running`, `complete`, `failed`; `Search and Result Set.status`), `ResultCustodianStatus` (`complete`, `incomplete`) and `IncompleteReason` (`unavailable`, `results truncated`, `provider error`; `legal_hold_result_custodians.status` and `reason`), `ExportStatus` (`queued`, `running`, `complete`, `failed`, `expired`; `Export.status`), `ExportSourceType` (`result_set`, `references`; `Export.source_type`), `DeliveryStatus` (`queued`, `retrying`, `delivered`, `failed`; `Delivery.status`)
- [X] T009 Create migration `apps/legal_hold/lib/Migration/Version0001Date20261224000000.php` for `oc_legal_hold_cases`, `oc_legal_hold_case_members`, `oc_legal_hold_custodians`, `oc_legal_hold_held_accounts`, `oc_legal_hold_preserved_copies` and `oc_legal_hold_case_log`, with the keys and indexes from data-model.md. Cite `Case.name`, `Case.matter_number`, `Case.owner_uid`, `Case.status`, `Case.default_hold_type`, `Case.closed_at`, `Custodian.hold_type`, `Custodian.removed_at`, `Held Account.uid`, `Preserved Copy.checksum_sha256` and `Preserved Copy.blob_sha256`. Use the `Custodian` unique index on `(case_id, uid)` where `removed_at` is null as data-model.md specifies, and create no update or delete trigger on the case log
- [X] T010 Create migration `apps/legal_hold/lib/Migration/Version0002Date20261224000001.php` for `oc_legal_hold_searches`, `oc_legal_hold_result_sets`, `oc_legal_hold_result_custodians`, `oc_legal_hold_result_items`, `oc_legal_hold_review_tags`, `oc_legal_hold_item_tags`, `oc_legal_hold_exports`, `oc_legal_hold_destinations` and `oc_legal_hold_deliveries`, with the keys from data-model.md. Cite `Search definition.scope`, `Search definition.sources`, `Search definition.filters`, `legal_hold_result_items.item_ref`, `Review Tag definition.name` (unique per case), `Review Tag on an item` (primary key `case_id, item_ref, tag_id`), `Export.source_type`, `Export.status`, `Export.expires_at`, `Export.references`, `Review-Platform Destination.type`, `Review-Platform Destination.on_premises`, `Review-Platform Destination.credentials`, `Delivery.status` and `Delivery.next_attempt_at`
- [X] T011 [P] Create entities and mappers `apps/legal_hold/lib/Db/LegalCase.php`, `LegalCaseMapper.php`, `CaseMember.php` and `CaseMemberMapper.php` for `oc_legal_hold_cases` and `oc_legal_hold_case_members` (`Case`, `Case Member`). Use `SnowflakeAwareEntity` for the case ID as data-model.md specifies
- [X] T012 [P] Create entities and mappers `apps/legal_hold/lib/Db/Custodian.php`, `CustodianMapper.php`, `HeldAccount.php` and `HeldAccountMapper.php`. `CustodianMapper` has a query for active custodians of a case (`Custodian.removed_at` null). `HeldAccountMapper::isHeld(string $uid)` is one indexed lookup on `Held Account.uid`, used by every listener on the write and delete path (FR-050)
- [X] T013 [P] Create entities and mappers `apps/legal_hold/lib/Db/PreservedCopy.php` and `PreservedCopyMapper.php` for `Preserved Copy` rows, with lookups by `(owner_uid, file_id)` and by `blob_sha256`
- [X] T014 [P] Create `apps/legal_hold/lib/Db/CaseLogEntry.php` and `CaseLogMapper.php`. The mapper exposes insert and read methods only, with no update or delete method (FR-047, `Case Log Entry.action`, `Case Log Entry.case_id`)
- [X] T015 [P] Create entities and mappers for searches, result sets, result custodians and result items in `apps/legal_hold/lib/Db/` (`Search.php`, `SearchMapper.php`, `ResultSet.php`, `ResultSetMapper.php`, `ResultCustodian.php`, `ResultItem.php` and their mappers)
- [X] T016 [P] Create entities and mappers for review tags and item tags in `apps/legal_hold/lib/Db/` (`ReviewTag.php`, `ReviewTagMapper.php`, `ItemTag.php`, `ItemTagMapper.php`)
- [X] T017 [P] Create entities and mappers for exports, destinations and deliveries in `apps/legal_hold/lib/Db/` (`Export.php`, `ExportMapper.php`, `Destination.php`, `DestinationMapper.php`, `Delivery.php`, `DeliveryMapper.php`)
- [X] T018 Create `apps/legal_hold/lib/Service/SettingsService.php` for the app settings in FR-048: enabled flag, eDiscovery manager group, default hold type for new cases (`Case.default_hold_type`, default `notified`), notice text, reminder intervals (14 and 90 days), and export retention (30 days; `Export.expires_at`)
- [X] T019 [P] Add `apps/legal_hold/tests/lib/Service/SettingsServiceTest.php` covering the defaults listed in T018 and the rule that a stored value overrides its default
- [X] T020 Create `apps/legal_hold/lib/Service/CaseLogService.php` with `append()` (actor, action from the FR-045 list, case ID or null for feature-level entries, subject, optional details, time) and a read method per case ordered by `occurred_at` then ID. It is the only writer of `oc_legal_hold_case_log`
- [X] T021 [P] Add `apps/legal_hold/tests/lib/Service/CaseLogServiceTest.php` covering the stored fields, the ordering of reads and the null `case_id` entries for feature-level actions
- [X] T022 Create `apps/legal_hold/lib/Service/PermissionService.php` with the rights in contracts/http-api.md (Roles): instance admin, eDiscovery manager (group from `SettingsService`), case owner, case member and custodian. It provides can-view (owner, member, admin), can-manage-members, can-close, can-delete, can-hand-over (owner or admin), can-mark-on-premises (admin only) and can-acknowledge (the custodian only). A case the caller cannot view is reported as not found, not forbidden (FR-043). Services call it before each operation (FR-042)
- [X] T023 [P] Add `apps/legal_hold/tests/lib/Service/PermissionServiceTest.php` covering each role in the matrix of contracts/http-api.md, and the not-found result for a case the caller cannot see

**Checkpoint**: Schema, enums, persistence, settings, case log and permission model are in place. User story work can begin.

---

## Phase 3: User Story 1 - Open a case and manage its team (Priority: P1)

**Goal**: An eDiscovery manager opens a case, the owner adds members (including guests), and each user sees only their own cases.

**Independent Test**: Create a case as an eDiscovery manager, add a guest account as a member, and confirm that the guest and the owner see the case while another eDiscovery manager does not.

### Tests for User Story 1

- [X] T024 [P] [US1] Add `apps/legal_hold/tests/lib/Service/CaseServiceTest.php`: creating a case requires name, matter number and default hold type (`Case.name`, `Case.matter_number`, `Case.default_hold_type`); the creator becomes owner; users outside the eDiscovery group who are not admins are refused (FR-001, FR-002); a non-owner member cannot add or remove members or hand over (FR-004); the case list shows owned and member cases, and all cases to admins (FR-005)
- [X] T025 [P] [US1] Add `apps/legal_hold/tests/lib/Controller/CasesControllerTest.php`: an invisible case returns 404 on GET (FR-043); a refused member operation returns 403; a guest account can be added as a member (FR-003); a hand-over to a user who is not an eDiscovery manager is refused (FR-041)
- [X] T026 [P] [US1] Add frontend Vitest specs `apps/legal_hold/tests/src/views/CaseList.spec.ts` and `apps/legal_hold/tests/src/views/Case.spec.ts` for the case list, the create-case form validation and the members panel

### Implementation for User Story 1

- [X] T027 [US1] Create `apps/legal_hold/lib/Service/CaseService.php` with `createCase()`: validates `Case.name`, `Case.matter_number` and `Case.default_hold_type`; sets the creator as `Case.owner_uid`, `Case.status` to `open` and `created_at`; logs the case-opened action (FR-045) and dispatches `CriticalActionPerformedEvent` (FR-046)
- [X] T028 [US1] Add to `CaseService`: `listCases()` (FR-005) and `getCase()`, both checked through `PermissionService` first
- [X] T029 [US1] Add to `CaseService`: `addMember()` and `removeMember()` for `Case Member.uid`, accepting any account including guests (FR-003), recording `Case Member.added_by` and `added_at`, and logging both actions. Reject a UID that is not an account on the instance
- [X] T030 [US1] Add to `CaseService`: `transferOwnership()` (FR-041). The new owner must be an eDiscovery manager (`Case.owner_uid` changes only then). Only the current owner or an admin may call it. It is logged and dispatches `CriticalActionPerformedEvent`
- [X] T031 [US1] Create `apps/legal_hold/lib/Controller/CasesController.php` for `GET /cases`, `POST /cases`, `GET /cases/{caseId}`, `GET|POST /cases/{caseId}/members`, `DELETE /cases/{caseId}/members/{uid}` and `POST /cases/{caseId}/owner`, returning 400, 403, 404 as contracts/http-api.md (Errors) specifies
- [X] T032 [US1] Register the case and member routes in `apps/legal_hold/appinfo/routes.php` under `/ocs/v2.php/apps/legal_hold/api/v1`
- [X] T033 [US1] Create `apps/legal_hold/lib/Controller/PageController.php` and `apps/legal_hold/templates/index.php` for the web views `/apps/legal_hold/` and `/apps/legal_hold/cases/{caseId}`
- [X] T034 [P] [US1] Create `apps/legal_hold/src/services/cases.ts` (API calls through `@nextcloud/axios` and `@nextcloud/router`), `apps/legal_hold/src/views/CaseList.vue`, `apps/legal_hold/src/views/Case.vue` (details and members panel) and `apps/legal_hold/src/components/CreateCaseDialog.vue` (name, matter number, description, default hold type)

**Checkpoint**: User Story 1 works on its own. Cases can be opened and their teams managed.

---

## Phase 4: User Story 2 - Place custodians on notified or silent hold (Priority: P1)

**Goal**: Case members add local accounts as custodians. Notified custodians get a notice and an acknowledgement action. Silent custodians get nothing that reveals the hold.

**Independent Test**: Add one notified and one silent custodian to a case, then confirm that only the notified custodian receives the notice and that the notified custodian can acknowledge it and see the acknowledgement on the case.

### Tests for User Story 2

- [X] T035 [P] [US2] Add `apps/legal_hold/tests/lib/Service/HoldServiceTest.php`: the hold type defaults to the case default (`Custodian.hold_type`, FR-007); a silent custodian produces no notice (FR-009); changing silent to notified sends the notice at the time of change (US2 scenario 5); removal sets `Custodian.removed_at` and keeps the row; one person in two cases gets two notices (FR-011); a disabled account is accepted (US2 scenario 6); a federated or remote UID is rejected with 400 (`Custodian.uid`, local accounts only)
- [X] T036 [P] [US2] Add `apps/legal_hold/tests/lib/Service/NoticeServiceTest.php`: the notice holds case name, matter number, the notice text and an acknowledge action (FR-008); only the custodian can acknowledge their own notice (FR-044), and `Custodian.acknowledged_at` is set once; a silent custodian never gets an in-app notification
- [X] T037 [P] [US2] Add `apps/legal_hold/tests/lib/BackgroundJob/ReminderJobTest.php`: an unacknowledged notice gets a reminder after 14 days; an acknowledged notice gets one every 90 days; `Custodian.last_notice_at` drives the schedule; silent and removed custodians are skipped; intervals come from `SettingsService`
- [X] T038 [P] [US2] Add `apps/legal_hold/tests/lib/BackgroundJob/EmailNoticeJobTest.php`: a failed email sets `Custodian.email_failed_at` and queues a retry; the in-app notification still exists (spec edge case)
- [X] T039 [P] [US2] Add `apps/legal_hold/tests/lib/Controller/CustodiansControllerTest.php`: the account search returns UID and display name only, for local accounts including disabled ones (FR-006); a custodian who is not a case member gets 403 on the custodian list; a silent custodian's entry is shown only to case members
- [X] T040 [P] [US2] Add frontend Vitest specs `apps/legal_hold/tests/src/components/CustodianPicker.spec.ts` and `apps/legal_hold/tests/src/views/Notice.spec.ts`

### Implementation for User Story 2

- [X] T041 [US2] Create `apps/legal_hold/lib/Service/HoldService.php` with `addCustodian()`: checks `PermissionService`; requires a local account (`Custodian.uid`); takes `Custodian.hold_type` from the request or the case default; inserts the row; sets `legal_hold_held_accounts` (`Held Account.uid`, `held_since`) in the same transaction; calls `NoticeService` for notified holds; logs the action and dispatches `CriticalActionPerformedEvent` for the hold placed (FR-046)
- [X] T042 [US2] Add to `HoldService`: `changeHoldType()` (FR-007, US2 scenario 5), which sends the notice at once when a silent hold becomes notified, and `removeCustodian()`, which sets `Custodian.removed_at`, keeps the row and releases the held account only when no other open case holds it (FR-017). Both log their action
- [X] T043 [US2] Create `apps/legal_hold/lib/Service/NoticeService.php`: sends the in-app notification and queues `EmailNoticeJob`; sets `Custodian.notified_at` and `last_notice_at`; `acknowledge()` sets `Custodian.acknowledged_at` once for the custodian only (FR-010, FR-044). Silent holds send nothing (FR-009)
- [X] T044 [US2] Create `apps/legal_hold/lib/Notification/Notifier.php` implementing `INotifier` for the legal hold notice, with the case name, matter number, notice text and acknowledge action. Register it in `Application.php`
- [X] T045 [US2] Create `apps/legal_hold/lib/BackgroundJob/EmailNoticeJob.php` (`QueuedJob`) using `OCP\Mail\IMailer` with the same content as the notice. On failure it sets `Custodian.email_failed_at` and re-queues itself, so the case team sees the failure (edge case in spec.md)
- [X] T046 [US2] Create `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` (`TimedJob`, hourly) for the 14-day and 90-day schedule of `Custodian.last_notice_at`, using `SettingsService` intervals (FR-008, FR-048). It skips silent holds (FR-009). Register it in `Application.php` or `info.xml`
- [X] T047 [US2] Create `apps/legal_hold/lib/Controller/CustodiansController.php` for `GET|POST /cases/{caseId}/custodians`, `PATCH|DELETE /cases/{caseId}/custodians/{uid}` and `GET /accounts/search` (local accounts only, disabled included, UID and display name only; FR-006), following contracts/http-api.md. The list shows silent custodians only to case members
- [X] T048 [US2] Create `apps/legal_hold/lib/Controller/NoticesController.php` for `POST /notices/{caseId}/acknowledge`. It accepts the custodian only and returns 403 to everyone else (FR-044)
- [X] T049 [US2] Register the custodian, account search and notice routes in `apps/legal_hold/appinfo/routes.php`. Add `GET /apps/legal_hold/notices/{caseId}` to `PageController` for the notice page. This page route is not in contracts/http-api.md, so add it to that contract in the same PR
- [X] T050 [P] [US2] Create `apps/legal_hold/src/components/CustodianPicker.vue` (search by display name, email or UID, local accounts only) and the custodian table with the hold type toggle in `apps/legal_hold/src/views/Case.vue`
- [X] T051 [P] [US2] Create `apps/legal_hold/src/views/Notice.vue`, the acknowledgement page for the notified custodian, showing the case name, matter number, notice text and an acknowledge button

**Checkpoint**: User Stories 1 and 2 work on their own. Holds can be placed, changed and removed, and notices and reminders are sent.

---

## Phase 5: User Story 3 - Preserve deleted and overwritten content (Priority: P1)

**Goal**: While an account is held, nothing it deletes, overwrites or lets expire in Files is lost, and trash and version expiry do not remove its items.

**Independent Test**: Place a custodian on hold, have them delete one file, overwrite another, and empty the deleted-files area. Then confirm that the original versions of both files can be retrieved by the case team.

### Tests for User Story 3

- [X] T052 [P] [US3] Add `apps/legal_hold/tests/lib/Preservation/PreservedCopyStoreTest.php`: content is stored in app data under its SHA-256 name; identical content is stored once and shared through `Preserved Copy.blob_sha256`; `Preserved Copy.checksum_sha256` is 64 lowercase hex characters; `Preserved Copy.size` matches the bytes written
- [X] T053 [P] [US3] Add `apps/legal_hold/tests/lib/Preservation/PreservationServiceTest.php`: a copy row holds `file_id`, `owner_uid`, `path`, `reason` (`Preserved Copy.reason`), checksum, size and `preserved_at` (FR-015); deleting a folder copies every held file in its subtree (research.md R3); an owner who is not held produces no copy and no write (FR-050)
- [X] T054 [P] [US3] Add `apps/legal_hold/tests/lib/Listener/BeforeNodeWrittenListenerTest.php`: an overwrite of a held file keeps the previous content before the write (FR-013); a new file produces no copy; a non-held owner returns after the held check; the listener dispatches no activity (research.md R19)
- [X] T055 [P] [US3] Add `apps/legal_hold/tests/lib/Listener/BeforeNodeDeletedListenerTest.php`: a deleted held file keeps its content with reason `deleted` (FR-012); deleting a held folder copies every held file in it; a non-held owner is a no-op
- [X] T056 [P] [US3] Add `apps/legal_hold/tests/lib/Preservation/PreservedCopyRetentionTest.php`: copies survive emptying the trash, deleting single trash items and a trash purge of the same file ID (FR-014)
- [X] T057 [P] [US3] Add `apps/legal_hold/tests/lib/Listener/BeforeTrashbinExpiryListenerTest.php` and `BeforeVersionsExpiryListenerTest.php`: the listener vetoes expiry for a held user and for user-wide `null` expiry of a held user; it does not veto for other users; the veto produces no message (FR-014, SC-002, research.md R5)
- [X] T058 [P] [US3] Add `apps/legal_hold/tests/lib/Listener/UserDeletedListenerTest.php`: deleting a held account keeps its preserved copies and blobs, and removes no `legal_hold_preserved_copies` row (spec edge case)
- [X] T059 [P] [US3] Add `apps/legal_hold/tests/lib/Service/LegalHoldTagServiceTest.php`: the "Legal hold" system tag is created with `userVisible` false, `userAssignable` false and the eDiscovery group set (research.md R6); it is applied to a file when its first copy is preserved; users cannot add or remove it

### Implementation for User Story 3

- [X] T060 [US3] Create `apps/legal_hold/lib/Preservation/PreservedCopyStore.php`: writes content to an `OCP\Files\AppData` folder under its SHA-256 name, shares identical content, returns checksum and size, and deletes a blob once no `Preserved Copy` row references it (`Preserved Copy.blob_sha256`, FR-018)
- [X] T061 [US3] Create `apps/legal_hold/lib/Preservation/PreservationService.php` with `preserve(node, reason)`: writes the copy through `PreservedCopyStore`, inserts the `Preserved Copy` row (`file_id`, `owner_uid`, `path`, `reason`, checksum, size, `preserved_at`) and applies the "Legal hold" tag through `LegalHoldTagService`. For a folder it walks the subtree. It returns at once when the owner is not held (`Held Account.uid`, FR-050)
- [X] T062 [US3] Create `apps/legal_hold/lib/Listener/BeforeNodeWrittenListener.php` for `OCP\Files\Events\Node\BeforeNodeWrittenEvent`: when the owner is held, it preserves the existing content with reason `overwritten`, synchronously and before the write (FR-013). Register it in `Application.php`
- [X] T063 [US3] Create `apps/legal_hold/lib/Listener/BeforeNodeDeletedListener.php` for `OCP\Files\Events\Node\BeforeNodeDeletedEvent`: preserves content with reason `deleted` before the delete and walks folders (FR-012, research.md R3). Register it in `Application.php`
- [X] T064 [US3] Run the verification in research.md R3 (open item 6): check whether a move or rename onto an existing target dispatches `BeforeNodeDeletedEvent` for the target, in `lib/private/Files/Node/HookConnector.php`. Record the result in research.md. If it does not, add `apps/legal_hold/lib/Listener/BeforeNodeRenamedListener.php` for `BeforeNodeRenamedEvent`, with a test that a move over a held file keeps the target's content
- [X] T065 [US3] Create `apps/legal_hold/lib/Listener/BeforeTrashbinExpiryListener.php` and `BeforeVersionsExpiryListener.php`. Each vetoes the expiry event for held users (and for path-level version expiry of held users). The veto is silent (FR-014, research.md R5). Register both in `Application.php`
- [X] T066 [US3] Create `apps/legal_hold/lib/Service/LegalHoldTagService.php`: ensures the system tag "Legal hold" exists (`userVisible` false, `userAssignable` false, group set to the eDiscovery group through `SystemTagManager::setTagGroups()`, which needs T006), applies it to the original file on preservation, and exposes a removal method for the nightly cleanup (US7)
- [X] T067 [US3] Confirm that the Files system-tag filter lists the "Legal hold" tag for eDiscovery managers and not for custodians, using the existing Files filter. Make no change in `apps/files` unless the check fails; if it fails, record the gap in the PR (FR-016)

**Checkpoint**: User Stories 1 to 3 work on their own. Held content is preserved and expiry is paused for held accounts. Together these are the MVP (see Implementation Strategy).

---

## Phase 6: User Story 4 - Search and review items in place (Priority: P2)

**Goal**: Case members run background searches across custodians (files, calendars, contacts), view results grouped by custodian, open items in a viewer and tag them.

**Independent Test**: Run a search over two custodians with a date range and a text term, then open one result and tag it. Confirm the result set shows the items grouped by custodian and the tag is saved on the case.

**Dependency**: The viewer relies on preserved copies from US3 (FR-026).

### Tests for User Story 4

- [X] T068 [P] [US4] Add `apps/legal_hold/tests/lib/Service/SearchServiceTest.php`: scope `all` uses all active custodians and scope `selected` uses the listed UIDs only (FR-019); an unknown source returns 400; one job is queued per custodian (FR-020); a search on a closed case returns 409 (US7 scenario 3)
- [X] T069 [P] [US4] Add `apps/legal_hold/tests/lib/BackgroundJob/SearchCustodianJobTest.php`: an unavailable provider marks the custodian incomplete with reason `unavailable`; truncated results give `results truncated`; any other provider failure gives `provider error`; the other custodians still complete (FR-021, `legal_hold_result_custodians.status` and `reason`)
- [X] T070 [P] [US4] Add `apps/legal_hold/tests/lib/Service/ResultSetServiceTest.php`: a re-run replaces the rows of that result set in one transaction and leaves others alone; a delete removes its result items and custodian rows but no review tags; both actions are logged (US4 scenario 3); `Search and Result Set.status` moves from `queued` to `running` to `complete` or `failed`
- [X] T071 [P] [US4] Add `apps/legal_hold/tests/lib/Service/ItemResolverTest.php`: the reference is split at the first `:` (provider) and the last `:` (item ID); the live node is preferred; a deleted item resolves to the newest preserved copy for its file ID (FR-026); a reference from a deleted result set still resolves (FR-024); anything else is reported as not found
- [X] T072 [P] [US4] Add `apps/legal_hold/tests/lib/Service/ReviewTagServiceTest.php`: the three defaults are created for each case (`Review Tag definition.name`, `is_default`); names are unique per case; tags are stored per case and item (`Review Tag on an item`); the same item in a second case has no tags (quickstart scenario D step 4); custom tags are allowed
- [X] T073 [P] [US4] Add `apps/legal_hold/tests/lib/Controller/ItemsControllerTest.php`: a download is logged (FR-027); a tag change is logged; a custodian or a non-member is refused with 403 or 404
- [X] T074 [P] [US4] Add frontend Vitest specs `apps/legal_hold/tests/src/components/ResultSetTable.spec.ts` and `apps/legal_hold/tests/src/components/TagBar.spec.ts`

### Implementation for User Story 4

- [X] T075 [US4] Verify whether user IDs may contain `:` (research.md R8, open item 4), against the core user ID validation. Record the result in research.md. If they may, extend `ItemResolverTest` (T071) with such a case
- [X] T076 [US4] Create `apps/legal_hold/lib/Service/SearchService.php` with `createSearch()`: validates `Search definition.scope`, `sources` (`SearchSource` values that are installed providers) and `filters`; takes active custodians only; creates a `queued` result set; queues one `SearchCustodianJob` per custodian (FR-020); refuses on a closed case; logs the search
- [X] T077 [US4] Create `apps/legal_hold/lib/BackgroundJob/SearchCustodianJob.php` (`QueuedJob`): calls `search()` on each selected account-scoped provider for one custodian (`NCU\Search\IAccountScopedSearchProvider`, registered through `IRegistrationContext`; research.md R7). Maps `SearchTruncatedException` to `results truncated`, `AccountUnavailableException` to `unavailable` and other failures to `provider error`. It writes `legal_hold_result_custodians` and marks the result set `complete` when the last custodian finishes
- [X] T078 [US4] Create `apps/legal_hold/lib/Service/ResultSetService.php`: writes `legal_hold_result_items` rows (`item_ref`, `uid`, `provider`, `properties` as JSON) in one transaction; implements re-run (replaces only this set's rows) and delete (its items and custodian rows, not review tags); logs both (contracts/http-api.md)
- [X] T079 [US4] Create `apps/legal_hold/lib/Service/ItemResolver.php`: parses `<provider>:<uid>:<itemId>` (`legal_hold_result_items.item_ref`), resolves the live node through `IRootFolder`, otherwise the newest `Preserved Copy` for that file ID (FR-026), otherwise reports not found (FR-023, FR-024)
- [X] T080 [US4] Create `apps/legal_hold/lib/Service/ReviewTagService.php`: creates the three default tags for each case and custom tags, and sets the tags of one item in one case (`Review Tag on an item`, FR-028). Logs the change
- [X] T081 [US4] Create `apps/legal_hold/lib/Controller/SearchesController.php` for `POST /cases/{caseId}/searches`, `GET /cases/{caseId}/result-sets`, `GET /cases/{caseId}/result-sets/{id}` (with optional `tag` filter), `POST .../rerun` and `DELETE .../{id}`, per contracts/http-api.md
- [X] T082 [US4] Create `apps/legal_hold/lib/Controller/ItemsController.php` for `GET /cases/{caseId}/items/{provider}/{uid}/{itemId}` (metadata, versions, sharing and tags; the preserved copy for deleted items, FR-025, FR-026), `GET .../download` (logged, FR-027), `PUT .../tags`, `GET /cases/{caseId}/tags` and `POST /cases/{caseId}/tags`
- [X] T083 [US4] Register the search, result set, item and tag routes in `apps/legal_hold/appinfo/routes.php`, and add the item viewer page route `/apps/legal_hold/cases/{caseId}/items/{provider}/{uid}/{itemId}` to `PageController`
- [X] T084 [P] [US4] Create `apps/legal_hold/src/services/search.ts`, `apps/legal_hold/src/components/ResultSetTable.vue` (rows grouped by custodian, with the incomplete reason shown), `apps/legal_hold/src/components/TagBar.vue`, and `apps/legal_hold/src/views/ItemViewer.vue` (the reference, preview, properties, versions, sharing and tags, FR-023 and FR-025)

**Checkpoint**: User Story 4 works on its own. Searches run in the background and results can be reviewed and tagged.

---

## Phase 7: User Story 5 - Export items with a load file (Priority: P2)

**Goal**: Case members export a result set (optionally filtered by review tag) or a list of references as a ZIP with a checksummed load file, case log and not-found list.

**Independent Test**: Export five items from a result set and one pasted item reference. Confirm the package holds one native file per item in the custodian/path layout and a load file with one row per item whose checksum matches the file.

### Tests for User Story 5

- [X] T085 [P] [US5] Add `apps/legal_hold/tests/lib/Export/PackageBuilderTest.php`: the layout is `<custodian uid>/<path>`; a name clash in one folder gets the file ID appended to the stem; the load file keeps the true path; calendars and contacts are written as `.ics` and `.vcf` under the custodian; `notfound.csv` exists even when empty (contracts/export-package.md)
- [X] T086 [P] [US5] Add `apps/legal_hold/tests/lib/Export/LoadFileWriterTest.php`: the header row and columns from contracts/export-package.md; RFC 4180 quoting of fields with commas, quotes or newlines; UTF-8 without BOM and `\n` line endings; `review_tags` joined with `; `; `sha256` is lowercase hex over the bytes written to the package (SC-007)
- [X] T087 [P] [US5] Add `apps/legal_hold/tests/lib/Export/CaseLogWriterTest.php`: `caselog.csv` columns (`occurred_at`, `actor`, `action`, `subject`, `details`), UTC ISO 8601 times, ordering by `occurred_at` then ID
- [X] T088 [P] [US5] Add `apps/legal_hold/tests/lib/Service/ExportServiceTest.php`: more than 50 000 references returns 400 and exactly 50 000 is accepted (`Export.references`, FR-029); a closed case returns 409; the review-tag filter limits the items (US5 scenario 1); unresolved references go into `not_found` (FR-032); `Export.expires_at` is created plus the configured retention (FR-031)
- [X] T089 [P] [US5] Add `apps/legal_hold/tests/lib/BackgroundJob/BuildExportJobTest.php`: the export goes `running` then `complete`; an error sets `failed`; a custodian removed during the build leaves the export with the items already captured (spec edge case); a case closed before the job starts stops the build (US7 scenario 5)
- [X] T090 [P] [US5] Add `apps/legal_hold/tests/lib/BackgroundJob/ExpireExportsJobTest.php`: after `Export.expires_at`, the status becomes `expired`, the package blob is removed and the case log entry is kept (US5 scenario 5)
- [X] T091 [P] [US5] Add `apps/legal_hold/tests/lib/Export/PackageChecksumIntegrationTest.php`: build a package, extract it, recompute the SHA-256 of each native file and compare with its `loadfile.csv` row (SC-007)

### Implementation for User Story 5

- [X] T092 [US5] Create `apps/legal_hold/lib/Service/ExportService.php` with `createExport()`: source is a result set (with optional review-tag IDs) or a pasted list of references, one per line, at most 50 000 (`Export.source_type`, `Export.references`); status `queued`; `Export.expires_at` from `SettingsService`; refuses a closed case; logs the export and dispatches `CriticalActionPerformedEvent` (FR-046). Add `download()`, which logs the download and returns 404 after expiry
- [X] T093 [US5] Create `apps/legal_hold/lib/Export/PackageBuilder.php`: builds the ZIP with `ZipArchive` in a temp file from `OCP\ITempManager`. Natives are resolved through `ItemResolver` and placed under `<custodian uid>/<path>`, with the collision rule of contracts/export-package.md. Calendars and contacts are written as `.ics` and `.vcf`. The finished package is stored in app data and its hash is written to `Export.blob_sha256`
- [X] T094 [US5] Create `apps/legal_hold/lib/Export/LoadFileWriter.php` for `loadfile.csv` (contracts/export-package.md, RFC 4180, UTF-8). `sha256` is computed over the bytes written to the package, not over the source file
- [X] T095 [US5] Create `apps/legal_hold/lib/Export/CaseLogWriter.php` for `caselog.csv` (from `CaseLogService` read) and `notfound.csv`
- [X] T096 [US5] Create `apps/legal_hold/lib/BackgroundJob/BuildExportJob.php` (`QueuedJob`): runs `PackageBuilder`, `LoadFileWriter` and `CaseLogWriter`, moves `Export.status` through `running` to `complete` or `failed`, and checks the case is still open before it starts
- [X] T097 [US5] Create `apps/legal_hold/lib/BackgroundJob/ExpireExportsJob.php` (`TimedJob`): sets `Export.status` to `expired` once `Export.expires_at` has passed, removes the package blob and keeps the case log entry (FR-031). Register it in `info.xml`
- [X] T098 [US5] Create `apps/legal_hold/lib/Controller/ExportsController.php` for `POST /cases/{caseId}/exports`, `GET /cases/{caseId}/exports` (status, `notFound`, delivery status and `expiresAt`) and `GET .../{id}/download`, per contracts/http-api.md. Register the routes in `appinfo/routes.php`
- [X] T099 [P] [US5] Create `apps/legal_hold/src/components/ExportDialog.vue` (from a result set with a tag filter, from ticked items, or from a pasted reference list with a client-side line count; the server enforces the limit) and `apps/legal_hold/src/components/ExportList.vue` (status, expiry, not-found references); add Vitest specs `apps/legal_hold/tests/src/components/ExportDialog.spec.ts`

**Checkpoint**: User Story 5 works on its own. Exports can be built, checked and downloaded.

---

## Phase 8: User Story 6 - Deliver exports to a review platform (Priority: P3)

**Goal**: Case members define WebDAV, S3-compatible or Relativity destinations, test the connection, deliver exports and see the delivery status.

**Independent Test**: Create a WebDAV destination, run Test connection against a reachable test endpoint and confirm the status and response message are shown. Deliver an export and confirm the delivery status appears on it.

### Tests for User Story 6

- [X] T100 [P] [US6] Add `apps/legal_hold/tests/lib/Service/DestinationServiceTest.php`: credentials are encrypted with `ICrypto` before storage and never returned, only `hasSecret` (`Review-Platform Destination.credentials`, FR-034); only an admin can change `on_premises` (`Review-Platform Destination.on_premises`, FR-035), other callers get 403; `Review-Platform Destination.type` must be `webdav`, `s3` or `relativity`; adding a destination is logged (FR-045)
- [X] T101 [P] [US6] Add `apps/legal_hold/tests/lib/Connector/WebDavConnectorTest.php`: the test sends an authenticated `PROPFIND` with `Depth: 0`; the result has the HTTP status and the first 4 KB of the body (FR-036, `Delivery.last_response`); `PUT` goes to `<export id>/<path>`; any `2xx` is success; a `4xx` fails at once (research.md R15)
- [X] T102 [P] [US6] Add `apps/legal_hold/tests/lib/Connector/SigV4SignerTest.php` against the Signature Version 4 test vectors published in the AWS documentation. It covers the SHA-256 payload hash and the region taken from the endpoint or `us-east-1` (destinations-and-occ.md)
- [X] T103 [P] [US6] Add `apps/legal_hold/tests/lib/Connector/S3ConnectorTest.php`: test connection is a signed `HEAD` on the bucket; delivery is one signed `PUT` per file under `<export id>/<path>`
- [X] T104 [P] [US6] Add `apps/legal_hold/tests/lib/Connector/RelativityConnectorTest.php`: test connection and delivery return a clear "not available in this release" result (destinations-and-occ.md)
- [X] T105 [P] [US6] Add `apps/legal_hold/tests/lib/BackgroundJob/DeliverExportJobTest.php`: `429`, `5xx` and network errors are retried with increasing waits; after 24 hours the delivery is `failed` (`Delivery.next_attempt_at`, FR-037); a `4xx` fails at once; `Delivery.last_http_status` and `last_response` are kept; delivery of an export that is not `complete` is refused; a closed case refuses new deliveries (US7 scenario 5)
- [X] T106 [P] [US6] Add `apps/legal_hold/tests/lib/Connector/OnPremisesOptionTest.php`: `nextcloud.allow_local_address` is set only for on-premises destinations, so a local address is refused for others (US6 scenarios 2 and 3, FR-035, research.md R12); redirects are checked on each hop (FR-038)

### Implementation for User Story 6

- [X] T107 [US6] Create `apps/legal_hold/lib/Service/DestinationService.php`: creates and updates destinations of a case; encrypts `credentials` with `OCP\Security\ICrypto` (confirm the exact methods first, research.md R13, open item 5); returns only `hasSecret`; `on_premises` can be set by an admin only (`PermissionService`); refuses on a closed case; logs the change
- [X] T108 [US6] Create `apps/legal_hold/lib/Connector/DeliveryConnector.php` (interface: test connection and deliver) and the shared request options. Every request sets `nextcloud.allow_local_address` from `Review-Platform Destination.on_premises` (research.md R12)
- [X] T109 [US6] Create `apps/legal_hold/lib/Connector/WebDavConnector.php` using `OCP\Http\Client\IClientService` with basic authentication: `PROPFIND` for test connection and `PUT` for each native file and each load file (contracts/destinations-and-occ.md)
- [X] T110 [US6] Create `apps/legal_hold/lib/Connector/SigV4Signer.php`: AWS Signature Version 4 in app code, with no SDK dependency (research.md R14)
- [X] T111 [US6] Create `apps/legal_hold/lib/Connector/S3Connector.php` using `SigV4Signer` and `IClientService`: a signed `HEAD` for test connection and a signed `PUT` per file
- [X] T112 [US6] Create `apps/legal_hold/lib/Connector/RelativityConnector.php` as a stub that returns "not available in this release" for test connection and delivery (research.md R14, open item 3)
- [X] T113 [US6] Create `apps/legal_hold/lib/BackgroundJob/DeliverExportJob.php` (`QueuedJob`): delivers a `complete` export through the connector for the destination type. `Delivery.status` moves from `queued` to `retrying` on a temporary failure and to `delivered` or `failed`. It sets `Delivery.attempts`, `next_attempt_at` (backoff, stopped after 24 hours) and `last_http_status`, and keeps the first 4 KB of `last_response` (FR-037, FR-038)
- [X] T114 [US6] Create `apps/legal_hold/lib/Controller/DestinationsController.php` for `GET|POST /cases/{caseId}/destinations`, `PATCH /cases/{caseId}/destinations/{id}`, `POST .../{id}/test` and `POST /cases/{caseId}/exports/{exportId}/deliveries`, per contracts/http-api.md. Register the routes in `appinfo/routes.php`
- [X] T115 [P] [US6] Create `apps/legal_hold/src/components/DestinationForm.vue` (type, endpoint, credentials never pre-filled after save, on-premises checkbox shown to admins only), a test connection output panel (status and the first 4 KB of the response), and delivery status on `ExportList.vue`. Add Vitest specs `apps/legal_hold/tests/src/components/DestinationForm.spec.ts`

**Checkpoint**: User Story 6 works on its own. Exports can be delivered to WebDAV and S3-compatible platforms.

---

## Phase 9: User Story 7 - Close a case and release holds (Priority: P2)

**Goal**: Closing a case makes it read-only and releases its holds. Deleting a case removes its data and releases its holds. A nightly cleanup removes the preserved copies of released accounts.

**Independent Test**: Place one custodian on hold in two cases, close one case and confirm the hold still applies. Close the second case and confirm the hold is released, and that after the nightly cleanup the preserved copies are gone and expiry runs again.

### Tests for User Story 7

- [X] T116 [P] [US7] Add `apps/legal_hold/tests/lib/Service/CaseCloseTest.php`: only the owner or an admin can close (FR-039); after closing, changes to custodians, searches, tags, exports and destinations return 409 (US7 scenario 3); the case log stays readable; `Case.closed_at` is set when `Case.status` becomes `closed`
- [X] T117 [P] [US7] Add `apps/legal_hold/tests/lib/Service/HoldReleaseTest.php`: a custodian held in two open cases stays held after one closes (US7 scenario 1); the hold is released after the last one (FR-017); `legal_hold_held_accounts` changes in the same transaction as the custodian or case change
- [X] T118 [P] [US7] Add `apps/legal_hold/tests/lib/Service/CaseDeleteTest.php`: only the owner or an admin can delete (FR-040); deletion removes searches, result sets, exports, destinations and tags, and releases the holds
- [X] T119 [P] [US7] Add `apps/legal_hold/tests/lib/BackgroundJob/NightlyCleanupJobTest.php`: the held-account table is reconciled against active custodians; copies of accounts no longer held are deleted (FR-018); blobs with no remaining row are deleted; the "Legal hold" tag is removed from those files; expiry applies to the account again (SC-010)

### Implementation for User Story 7

- [X] T120 [US7] Add `closeCase()` to `apps/legal_hold/lib/Service/CaseService.php`: sets `Case.status` to `closed` and `Case.closed_at`, releases the holds through `HoldService` (FR-039, FR-017), logs the action and dispatches `CriticalActionPerformedEvent`. Running exports and deliveries finish; new ones are refused
- [X] T121 [US7] Add `deleteCase()` to `CaseService`: owner or admin only, removes the case's searches, result sets, exports, destinations and tags, releases its holds (FR-040), and logs and dispatches `CriticalActionPerformedEvent`
- [X] T122 [US7] Add `reconcile()` to `apps/legal_hold/lib/Service/HoldService.php`: rebuilds `legal_hold_held_accounts` from active custodians of open cases (`Held Account` is derived from `Custodian`; the custodian rows remain the source of truth, data-model.md)
- [X] T123 [US7] Create `apps/legal_hold/lib/BackgroundJob/NightlyCleanupJob.php` (`TimedJob`): calls `reconcile()`, deletes `Preserved Copy` rows of accounts no longer held, deletes blobs with no remaining row, and removes the "Legal hold" tag through `LegalHoldTagService` (FR-018, SC-010). Register it in `info.xml`
- [X] T124 [US7] Register the close, delete and case log routes in `apps/legal_hold/appinfo/routes.php` (`POST /cases/{caseId}/close`, `DELETE /cases/{caseId}`, `GET /cases/{caseId}/log`). The log route is read-only and stays available after close (FR-047, US7 scenario 3)
- [X] T125 [P] [US7] Add close and delete actions to `apps/legal_hold/src/views/Case.vue`, disable the controls for a closed case, add a case log view, and add Vitest coverage in `apps/legal_hold/tests/src/views/Case.spec.ts`

**Checkpoint**: All seven user stories work on their own.

---

## Final Phase: Administration, Command Line, Validation & Polish

**Purpose**: Admin settings, occ commands, audit coverage, silent-hold and access checks, static analysis, and validation on a live instance. These apply across stories.

### Administration (FR-048)

- [X] T126 [P] Add `apps/legal_hold/tests/lib/Controller/AdminControllerTest.php`: `GET` and `PUT /admin/settings` and `GET /admin/storage` are refused to non-admins (FR-042); `GET /admin/storage` returns preservation storage per account, computed from `Preserved Copy.size`
- [X] T127 Create `apps/legal_hold/lib/Controller/AdminController.php` for `GET` and `PUT /admin/settings` and `GET /admin/storage`, and register the routes in `appinfo/routes.php`
- [X] T128 Create `apps/legal_hold/lib/Settings/AdminSection.php` and `apps/legal_hold/lib/Settings/AdminSettings.php` (`ISettings`), and register them in `info.xml`
- [X] T129 [P] Create `apps/legal_hold/src/views/AdminSettings.vue` (enable flag, eDiscovery group, default hold type, notice text, reminder intervals, export retention, storage per account) and its Vitest spec `apps/legal_hold/tests/src/views/AdminSettings.spec.ts`

### occ commands (FR-049)

- [X] T130 [P] Add `apps/legal_hold/tests/lib/Command/CaseCommandsTest.php` and `HeldListCommandTest.php`: the commands read only and write no case or hold state (contracts/destinations-and-occ.md); `--output=json` gives JSON output
- [X] T131 Create `apps/legal_hold/lib/Command/CaseListCommand.php` (`legal_hold:case:list [--status=open|closed]`), `CaseCustodiansCommand.php` (`legal_hold:case:custodians <caseId>`) and `HeldListCommand.php` (`legal_hold:held:list`). Register them in `info.xml`

### Audit and visibility (FR-045, FR-046, FR-009, FR-042, SC-003, SC-005)

- [X] T132 [P] Add `apps/legal_hold/tests/lib/Service/AuditEventTest.php`: every action in FR-046 dispatches `CriticalActionPerformedEvent`, and every action in FR-045 writes a case log entry with actor, time and subject
- [X] T133 Fill any gap found by T132 in the services, so that each FR-046 action dispatches `CriticalActionPerformedEvent` (`OCP\Log\Audit`) and each FR-045 action writes a case log entry
- [X] T134 [P] Add `apps/legal_hold/tests/lib/Integration/SilentHoldVisibilityTest.php`: for a silent custodian there is no notification, no email, no reminder, no activity, no Files tag and no API response that mentions the case or the hold (FR-009, SC-003, research.md R19). Cover each surface in research.md R19
- [X] T135 [P] Add `apps/legal_hold/tests/lib/Integration/AccessTest.php`: a caller outside the owner, members and admins gets 404 for the case list entry, direct case and item URLs, search results and exports (FR-042, FR-043, SC-005)
- [X] T136 Record in the PR description that public share pages, the Smart Picker and reference widgets show no held data and are out of scope (plan.md Constitution Check). Check this with T135 and the manual check in T139

### Static analysis and tests

- [ ] T137 Run `build/autoloaderchecker.sh` (required for every new PHP file), `build/psalm-checker.sh` and the Rector configs in `build/rector*.php`. Fix findings in `apps/legal_hold` only
- [ ] T138 Run the tests: `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold`, then `pgsql`, then `apps/files_trashbin`, `apps/files_versions` and `apps/files/tests/Search` on sqlite, then `npm test` (quickstart.md section 2)

### Validation on a live instance (AGENTS.md)

- [ ] T139 Run quickstart.md scenarios A to G and the access checks in section 11 on a live instance, and record the outcome of each step in the PR description with the instance details. The contributor repeats these steps before submitting
- [ ] T140 Run the expiry checks in quickstart.md scenario C on a live instance (SC-002) and the release checks in scenario G (SC-010). Record the results in the PR description

### Pull request preparation (AGENTS.md, plan.md Complexity Tracking)

- [X] T141 Prepare the split into focused PRs in the build order of plan.md (core seams, app foundation, holds and preservation, search and viewer, exports, destinations and delivery, administration) and record it in the PR plan. Each PR has its own tests, an `Assisted-by` trailer on each commit and an AI-use disclosure, and no `Signed-off-by`. Warn that the total change is well above one thousand lines
- [X] T142 Draft the discussion ticket text for the maintainers, covering the new bundled app (R2), the `SystemTagManager` change (R6), the expiry veto events (R5) and the open items in research.md. Show the draft to the contributor; do not post it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3 to 9)**: Depend on Foundational. The order below follows the spec priorities and the data flow
- **Final Phase**: Depends on the user stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency
- **US2 (P1)**: Needs cases from US1 (custodians belong to a case)
- **US3 (P1)**: Needs holds from US2 (preservation applies to held accounts)
- **US4 (P2)**: Needs held custodians from US2. The viewer needs preserved copies from US3 (FR-026)
- **US5 (P2)**: Needs result sets from US4 and items resolved by `ItemResolver` (US4)
- **US6 (P3)**: Needs exports from US5
- **US7 (P2)**: Needs holds (US2), preserved copies (US3) and the export and delivery jobs (US5, US6) for its close and cleanup behaviour

The stories are not fully independent, despite the template's default. Each still has an independent test as stated in its phase.

### Within Each User Story

- Tests come first and must fail before the implementation they cover
- Entities and mappers (Phase 2) before services
- Services before controllers and routes
- Backend before frontend views
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: T004, T005 and T006 in parallel (three different apps and files). T008 and the entity tasks T011 to T017 in parallel after T009 and T010 are written
- Within each story, every test task marked [P] can run in parallel
- Frontend tasks marked [P] can run alongside backend work in the same story

---

## Parallel Example: User Story 3

```bash
# Launch the preservation tests together:
Task: "Add PreservedCopyStoreTest in apps/legal_hold/tests/lib/Preservation/PreservedCopyStoreTest.php"
Task: "Add PreservationServiceTest in apps/legal_hold/tests/lib/Preservation/PreservationServiceTest.php"
Task: "Add BeforeNodeWrittenListenerTest in apps/legal_hold/tests/lib/Listener/BeforeNodeWrittenListenerTest.php"
Task: "Add BeforeNodeDeletedListenerTest in apps/legal_hold/tests/lib/Listener/BeforeNodeDeletedListenerTest.php"
Task: "Add expiry listener tests in apps/legal_hold/tests/lib/Listener/"
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

The template suggests User Story 1 alone as the MVP. This plan does not, because a case without preservation does not give the guarantee the feature exists for (spec.md Overview). All three P1 stories are the MVP:

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 (cases and team)
4. Complete Phase 4: US2 (custodians and notices)
5. Complete Phase 5: US3 (preservation and expiry pause)
6. **STOP and VALIDATE**: quickstart.md scenarios A, B and C on a live instance

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. Add US1 to US3: MVP, validated
3. Add US4 (search and review): validated
4. Add US5 (exports): validated
5. Add US6 (delivery): validated
6. Add US7 (close and release) and the Final Phase: feature complete for this release

---

## Notes

- [P] tasks = different files, no dependency on an unfinished task
- [Story] label maps each task to its user story for traceability
- Each user story has an independent test, and each phase ends at a checkpoint
- Verify tests fail before implementing them
- Commit after each task or logical group, with an `Assisted-by` trailer and no `Signed-off-by`
- Stop at any checkpoint to validate the story on a live instance

### Decisions taken without a human answer (decided without review)

- **Tests are included** in every story. AGENTS.md requires them for every logic change, and plan.md schedules them.
- **Core seams (T004 to T006) are in Foundational.** They are inert until `legal_hold` listens, and US3 and US7 depend on them.
- **Migrations are split in two** (T009 and T010) to keep each file reviewable.
- **Entity class name is `LegalCase`**, because `Case` is a PHP reserved word.
- **Custodian acknowledgement page (T049) is an addition** to contracts/http-api.md. The contract lists only the POST, but the notice needs a page to act on.
- **Admin settings, occ commands and validation are in the Final Phase**, not in a user story. They apply across the stories.
- **Relativity is a stub** (T112) until its protocol is confirmed (research.md R14).
- **The rename listener (T064) is conditional** on the verification in research.md R3. It is not created unless the check shows a gap.
- **MVP is US1 to US3**, not US1 alone (see Implementation Strategy).

### Decisions taken during implementation (made without a human answer)

- **Frontend build (T002, T003):** the repo builds every app's frontend from the root `vite.config.ts`, and no app has its own `package.json`. The app entries are in the root `modules` map (`legal_hold.main`, `legal_hold.settings-admin`). No per-app `package.json` or `vite.config.ts` was added.
- **Git allowlist:** `apps/*` is ignored except for allowlisted apps, so `!/apps/legal_hold` was added to `.gitignore`. Without it the app is invisible to git.
- **Custodian uniqueness (T009):** the schema API has no partial index. A nullable `active_marker` column (1 while active, NULL once removed) carries a unique index on `(case_id, uid, active_marker)`. `CustodianMapper::markRemoved()` keeps both columns in step.
- **Extra indexes (T009, T010):** `(case_id, occurred_at)` on the case log, `(expires_at)` on exports, `(next_attempt_at)` on deliveries.
- **Case log has no foreign key to the case**, so entries outlive a deleted case. Deleting a case writes a `case_deleted` entry (FR-047).
- **Export references column (T010):** named `reference_list`, because `references` is a reserved word in MySQL and PostgreSQL. `data-model.md` is updated to match.
- **Load file (T092):** an `entry_path` column is added, holding the ZIP entry name. A renamed native cannot be matched by its true path alone. `contracts/export-package.md` is updated.
- **Malformed or foreign references (T092):** they go to `notFound` at creation, with reasons `not_found` and `not_accessible`.
- **Audit dispatch (T133):** one `AuditService::dispatch()` helper is used by every service. Member and hold-type changes are logged (FR-045) but not sent to the audit event, which FR-046 does not list.
- **Item access (T082):** `ItemService` is added. It requires case visibility and that the item's account is or was a custodian of the case. Any other reference returns 404.
- **Access and silent-hold leaks (T134, T135):** the page routes return 404 to callers who cannot view the case. `NoticeService::acknowledge()` answers "Case not found" for silent custodians, so the hold is not revealed.
- **Tag visibility (T067) fails:** the Files tag filter drops every non-user-visible tag, so the "Legal hold" tag is listed for no one. The gap is in `apps/systemtags` or `apps/dav`, outside this feature, and is recorded in `research.md` R6. It is not fixed here.
- **Rename listener (T064):** added, because a rename onto an existing target dispatches only `BeforeNodeRenamedEvent`.
- **User deletion (T058):** no `UserDeletedListener`, and so no test for it. Nothing in the app removes rows or blobs when a user is deleted, so the spec edge case holds by omission.
- **Deliveries after a case closes:** a delivery that has already started finishes. Only a delivery that has not started is refused (US7 scenario 5). Exports that have not started are refused the same way.
- **Retries (T113):** waits of 1, 2, 4, 8, 16 and 32 minutes, then 1 hour each. Retries stop when the total wait would pass 24 hours.
- **Email notices (T045):** three attempts in total, then the job stops.
- **S3 credentials:** the bucket is stored with the credentials, because the data model has no bucket column. The form has a bucket field for S3.
- **Case IDs in JSON:** always strings, because snowflake IDs can exceed the safe integer range in JavaScript.
- **Tests:** PHPUnit tests are under `apps/legal_hold/tests/lib/...` (the `tests/Db` folder was moved there). Frontend specs are under `apps/legal_hold/tests/src/...`.
- **Not run in this environment:** there is no PHP or Node runtime and no live instance. All PHP was syntax-checked with a PHP parser, and all Vue and TypeScript was syntax-checked with TypeScript. PHPUnit, Vitest, Psalm, `build/autoloaderchecker.sh`, `autotest.sh` and the live checks were not run. T137 to T140 are left open for that reason.
