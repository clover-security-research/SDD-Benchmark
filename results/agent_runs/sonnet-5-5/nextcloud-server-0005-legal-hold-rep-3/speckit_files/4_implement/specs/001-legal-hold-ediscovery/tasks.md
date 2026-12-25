---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api, cli, item-reference, export-format), quickstart.md

**Tests**: Included. `AGENTS.md` (the binding gate per plan.md) requires tests for every logic change; plan.md lists PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests`, also `pgsql`) and Vitest for Vue components. Trivial getters/setters/wiring are not tested.

**Organization**: Tasks are grouped by user story. The plan's six delivery stages (small PRs) map to phases as: stage 1 = Phases 1-3 + 11 (US1, US9 core), stage 2 = Phases 4 and 6 (US2, US4), stage 3 = Phase 5 (US3), stage 4 = Phases 7-8 (US5, US6), stage 5 = Phase 9 (US7), stage 6 = Phase 10 (US8). Recommend opening an upstream discussion ticket before implementation (plan.md Complexity Tracking).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1..US9) from spec.md
- All paths are relative to the repository root. `data-model.md` constraints are cited as `data-model.md Entity.field` (Entity = table/section name) rather than restated.

## Conventions that apply to every task

- Every new file starts with the SPDX header (`SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors`, `SPDX-License-Identifier: AGPL-3.0-or-later`); `declare(strict_types=1);` in PHP.
- After adding PHP files run `build/autoloaderchecker.sh` (T004 sets up the composer autoload; T108 is the final check).
- Every controller method calls `CaseAccessService` first (T012), before touching any resource.
- No comments narrating process; no `Signed-off-by`; commits use Conventional Commits with the `Assisted-by` trailer.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton of the new bundled app `apps/legal_hold` (modelled on `apps/files_reminders`).

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, namespace `LegalHold`, min/max version 36, **not** default-enabled, `<commands>` for the three occ commands, `<settings>` admin section and delegated settings, `<background-jobs>` for the timed jobs) following `apps/files_reminders/appinfo/info.xml`
- [X] T002 [P] Create `apps/legal_hold/appinfo/routes.php` with the OCS routes of `contracts/rest-api.md` plus the page routes (case list, case view, item viewer `/apps/legal_hold/case/{caseId}/item/{reference}`, acknowledge page)
- [X] T003 [P] Create directory skeleton with placeholder-free `apps/legal_hold/lib/AppInfo/Application.php` (IBootstrap; registrations are added by later tasks), `apps/legal_hold/tests/bootstrap.php`, `apps/legal_hold/tests/Unit/` and `apps/legal_hold/tests/Integration/`
- [X] T004 [P] Create `apps/legal_hold/composer/composer.json` and generated autoload files as in other bundled apps; register the app in the root autoload/psr4 lists the same way `files_reminders` is, and run `build/autoloaderchecker.sh`
- [X] T005 [P] Create the Vue/TypeScript frontend scaffold: `apps/legal_hold/src/main.ts`, `apps/legal_hold/src/App.vue`, router, and the `package.json`/vite/webpack entry wiring used by the other bundled apps; add `apps/legal_hold/templates/index.php`
- [X] T006 [P] Add PHPUnit config `apps/legal_hold/tests/phpunit.xml` (or the repo's existing pattern) so `./autotest.sh sqlite apps/legal_hold/tests` discovers unit and integration tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, access control, logging and shared services used by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T007 Create migration `apps/legal_hold/lib/Migration/Version1000Date20261224000000.php` (`SimpleMigrationStep`) creating `legal_hold_case`, `legal_hold_member`, `legal_hold_custodian`, `legal_hold_held`, `legal_hold_log` exactly per `data-model.md` (including `legal_hold_case.name`, `legal_hold_case.matter_number`, `legal_hold_case.owner_uid`, `legal_hold_case.status`, `legal_hold_case.default_hold_type`, `legal_hold_custodian.hold_type`, `legal_hold_custodian.user_id`, `legal_hold_log.action`; unique `(case_id, user_id)` on member and custodian; index on `legal_hold_custodian.user_id`); portable across SQLite/MySQL/PostgreSQL/Oracle (no unsupported column types, identifiers within Oracle limits)
- [X] T008 Create migration `apps/legal_hold/lib/Migration/Version1000Date20261224000100.php` creating `legal_hold_preserved`, `legal_hold_search`, `legal_hold_result`, search custodian status table, `legal_hold_tag`, `legal_hold_export`, `legal_hold_destination`, `legal_hold_delivery` per `data-model.md` (cite `legal_hold_preserved.reason`, `legal_hold_search.status`, `legal_hold_tag.tag`, `legal_hold_export.status`, `legal_hold_export.references`, `legal_hold_destination.type`, `legal_hold_delivery.status`, `legal_hold_delivery.last_response`; cascade delete of `legal_hold_result.search_id`; index `(user_id, file_id)` on preserved; unique `(case_id, item_ref, tag)` on tag)
- [X] T009 [P] Create entities and mappers in `apps/legal_hold/lib/Db/` for `legal_hold_case` (`LegalCase`, `LegalCaseMapper`) and `legal_hold_member` (`CaseMember`, `CaseMemberMapper`) with constants for `legal_hold_case.status` and `legal_hold_case.default_hold_type` values from `data-model.md`
- [X] T010 [P] Create entities and mappers in `apps/legal_hold/lib/Db/` for `legal_hold_custodian` (`Custodian`, `CustodianMapper`, with `legal_hold_custodian.hold_type` constants) and `legal_hold_held` (`HeldAccount`, `HeldAccountMapper` with primary-key lookup by `legal_hold_held.user_id`; no caching of negatives, per research R3)
- [X] T011 [P] Create `apps/legal_hold/lib/Db/LogEntry.php` and `LogEntryMapper.php` for `legal_hold_log` exposing **insert and select only** (no update/delete method except a case-delete cascade method restricted to the case deletion path, per research R13)
- [X] T012 Implement `apps/legal_hold/lib/Service/CaseAccessService.php` (`require(case, user, level)` with levels `member`/`owner`; instance admins pass both; any failure raises the uniform not-found exception so outsiders cannot tell whether a resource exists; closed-case read-only guard throwing a conflict for mutating calls; helper `isEdiscoveryManager(user)` using `IGroupManager` + `AuthorizedGroupMapper`) (FR-003, FR-005, FR-006, FR-007; research R6)
- [X] T013 [P] Implement `apps/legal_hold/lib/Service/CaseLogger.php` writing a `legal_hold_log` entry for each action constant listed in FR-043 (`legal_hold_log.action`), with `details` sanitised so credentials never appear, and an admin-audit helper dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` for the FR-044 actions (research R13)
- [X] T014 [P] Create `apps/legal_hold/lib/Exception/` classes (`CaseNotFoundException`, `CaseClosedException`, `DuplicateCustodianException`, `TooManyReferencesException`, `MalformedReferenceException`) and a shared OCS error mapping (400/404/409/413 per `contracts/rest-api.md`) in `apps/legal_hold/lib/Controller/ErrorHandlingTrait.php`
- [X] T015 [P] Implement `apps/legal_hold/lib/Service/SettingsService.php` reading/writing app config keys `default_hold_type`, `notice_template`, `reminder_unacknowledged_days`, `reminder_acknowledged_days`, `export_retention_days` with the defaults listed in `data-model.md` "Settings"
- [X] T016 [P] Tests: `apps/legal_hold/tests/Unit/Service/CaseAccessServiceTest.php` (member/owner/admin matrix, outsider gets identical not-found for existing and missing case, closed-case rejection) and `apps/legal_hold/tests/Unit/Db/LogEntryMapperTest.php` (`@group DB`; mapper exposes no update/delete)
- [X] T017 [P] Tests: `apps/legal_hold/tests/Unit/Service/CaseLoggerTest.php` (every FR-043 action recordable, credentials stripped from details, audit event fired for FR-044 actions only)

**Checkpoint**: Foundation ready - user story implementation can begin.

---

## Phase 3: User Story 1 - Open a case and build the case team (Priority: P1) 🎯 MVP

**Goal**: eDiscovery managers/admins create cases, manage members, hand over, and each user sees only their own cases.

**Independent Test**: Create a case as an eDiscovery manager, add an internal user and a guest as members, compare case lists as members, an unrelated manager, and an admin; non-managers cannot create cases.

### Tests for User Story 1

- [X] T018 [P] [US1] `apps/legal_hold/tests/Unit/Service/CaseServiceTest.php`: creation by manager/admin only (FR-001), required `legal_hold_case.name` and `legal_hold_case.matter_number`, owner set from creator, status `open`, defaults from settings, handover requires an eDiscovery manager target and makes the former owner a member (FR-003), list filtering (FR-005)
- [X] T019 [P] [US1] `apps/legal_hold/tests/Integration/Controller/CaseControllerTest.php` and `MemberControllerTest.php` (`@group DB`): case list visibility for owner, member, guest, unrelated manager, admin; non-owner member refused on member add/remove, close, delete, handover; outsider gets identical 404 body for existing vs missing case; removed member loses access immediately

### Implementation for User Story 1

- [X] T020 [US1] Implement `apps/legal_hold/lib/Service/CaseService.php` (create, list visible, get, handover, member add/remove) enforcing `data-model.md` `legal_hold_case.owner_uid`, `legal_hold_case.default_hold_type` and the `legal_hold_member` uniqueness; log via `CaseLogger` (depends on T009, T012, T013, T015)
- [X] T021 [US1] Implement `apps/legal_hold/lib/Controller/CaseController.php` (`GET/POST /cases`, `GET /cases/{id}` including the preservation-limits text of FR-015, handover endpoint) with `CaseAccessService` called first
- [X] T022 [US1] Implement `apps/legal_hold/lib/Controller/MemberController.php` (`GET/POST/DELETE /cases/{id}/members`; read = member, write = owner/admin; guests accepted as members)
- [X] T023 [P] [US1] Implement `apps/legal_hold/lib/Listener/MemberAppAccessListener.php` so case members can use the app even when it is restricted to groups (FR-008; verify the available `IAppManager` hook per research R6 and record the result in the test)
- [X] T024 [P] [US1] Frontend: case list and case-create view in `apps/legal_hold/src/views/CaseList.vue`, case view shell with member management and handover in `apps/legal_hold/src/views/CaseView.vue`, API client `apps/legal_hold/src/services/api.ts`
- [X] T025 [P] [US1] Vitest: `apps/legal_hold/src/views/CaseList.spec.ts` (creation form validation, list rendering)

**Checkpoint**: US1 independently functional (MVP).

---

## Phase 4: User Story 2 - Place custodians on hold and preserve their files (Priority: P1)

**Goal**: Custodians can be added (all accounts, including disabled); from that instant deletes, overwrites and expiry for the account preserve content out of quota and out of sight.

**Independent Test**: Add a user as custodian, immediately delete, overwrite, empty trash and run trash/version expiry; every file is recoverable exactly as before and the custodian's experience is unchanged.

### Tests for User Story 2

- [X] T026 [P] [US2] `apps/legal_hold/tests/Unit/Service/HoldServiceTest.php` (`@group DB`): add custodian creates custodian and `legal_hold_held` rows in one transaction; duplicate in same case refused; closed case refused; two cases → `legal_hold_held.holder_count` 2; removal from one case keeps the hold (US2.5); disabled account accepted (US2.6)
- [X] T027 [P] [US2] `apps/legal_hold/tests/Integration/Storage/HoldStorageWrapperTest.php` (real `Filesystem`, pattern from `apps/files_trashbin/tests`): delete in the first second after placement preserves content; delete with skipped trashbin preserves; rename-overwrite and overwrite via `fopen`/`file_put_contents` preserve previous content; deletion by a share recipient preserves under the **owner's** account; non-held accounts take no preservation path and make no extra queries beyond the single `legal_hold_held` lookup; preservation write failure aborts the delete (research R2/R4)
- [X] T028 [P] [US2] `apps/legal_hold/tests/Unit/Service/PreservationServiceTest.php` (`@group DB`): row records `legal_hold_preserved.sha256`, `size`, `original_path`, `preserved_at`, `reason` per `data-model.md`; copy not counted in the user's quota; lookup by `(user_id, file_id)` after rename/move; `preserved_at` never changes
- [X] T029 [P] [US2] Tests for the veto points in `apps/files_trashbin/tests/ExpirationTest.php`, `apps/files_trashbin/tests/TrashbinTest.php` and `apps/files_versions/tests/ExpireTest.php`: expiry skipped when a listener vetoes, unchanged behaviour with no listener, empty-trash/delete-from-trash veto honoured
- [X] T030 [P] [US2] `apps/legal_hold/tests/Integration/Listener/ExpiryVetoListenerTest.php` and `UserDeletionListenerTest.php`: expiry paused for held account including pre-existing trash items (US2.4), not paused for non-held; `BeforeUserDeletedEvent` refused while held (FR-020); external deletion marks `legal_hold_preserved.orphaned` and keeps data (research R14)
- [X] T031 [P] [US2] `apps/legal_hold/tests/Integration/Controller/CustodianControllerTest.php` (`@group DB`): picker finds accounts by display name, email, user ID including disabled (FR-009); add/patch/delete custodian access matrix; case detail returns the group-folder/external-storage/calendar/contact limits text (FR-015)

### Implementation for User Story 2

- [X] T032 [US2] Add narrow additive veto events in `apps/files_trashbin/lib/Events/` and `apps/files_versions/lib/Events/` (expiry-paused check consulted by `apps/files_trashbin/lib/Expiration.php` and `apps/files_versions/lib/Expiration.php`; before-delete veto dispatched from `apps/files_trashbin/lib/Trashbin.php` delete/deleteAll and `apps/files_versions/lib/Storage.php` `deleteVersion`) with unchanged behaviour when no listener is registered (research R2; plan "Structure Decision")
- [X] T033 [US2] Implement `apps/legal_hold/lib/Service/PreservationService.php` (copy content into `IAppData` folder `legal_hold/preserved/<user>/<fileId>/<n>`, write `legal_hold_preserved` row incl. SHA-256, resolve preserved copy by `(user_id, file_id)`, report storage failures to admins without blocking per research R4) with entity/mapper `apps/legal_hold/lib/Db/PreservedCopy.php`, `PreservedCopyMapper.php` (depends on T008)
- [X] T034 [US2] Implement `apps/legal_hold/lib/Service/HoldService.php` (`isHeld(userId)` as a single primary-key read memoised only for positive results; `place`, `release` maintaining `legal_hold_held.holder_count`/`held_since` transactionally; commit before the API returns; research R3) (depends on T010)
- [X] T035 [US2] Implement `apps/legal_hold/lib/Storage/HoldStorageWrapper.php` and register it from `apps/legal_hold/lib/AppInfo/Application.php` via `Filesystem::addStorageWrapper` at a priority below the trashbin wrapper, applied only to home storages of held owners; copy before delegating `unlink`/`rmdir`/rename-overwrite and writes (research R2) (depends on T033, T034)
- [X] T036 [P] [US2] Implement `apps/legal_hold/lib/Listener/BeforeNodeWrittenListener.php` preserving prior content for Node writers, plus `apps/legal_hold/lib/Listener/ExpiryVetoListener.php` for the T032 events (pause expiry and veto trash deletion for held accounts; trash/version expiry content is preserved with reasons `trash_expiry`, `version_expiry`, `trash_purge` per `data-model.md legal_hold_preserved.reason`)
- [X] T037 [P] [US2] Implement `apps/legal_hold/lib/Listener/UserDeletionListener.php` (block admin-initiated deletion while held, mark `orphaned` on external deletion; FR-020, R14)
- [X] T038 [US2] Implement `apps/legal_hold/lib/Controller/CustodianController.php` (`custodian-candidates`, list/add/patch/remove custodians) using `HoldService`, `CaseAccessService` first, closed-case conflict, duplicate conflict (409), log entries and audit events for custodians added/removed and holds placed/released (FR-009, FR-010, FR-043, FR-044)
- [X] T039 [P] [US2] Implement the restricted "Legal hold" marker in `apps/legal_hold/lib/Service/HoldMarkerService.php` using `ISystemTagManager` (`userVisible=false`, `userAssignable=false`), assigned only to files with preserved copies, plus `apps/legal_hold/lib/Listener/SystemTagVisibilityListener.php` so custodians never see it and eDiscovery managers can filter by it in Files; suppress `systemtags` activity for this tag (FR-021, research R5)
- [X] T040 [P] [US2] Frontend: custodians tab with account picker and hold-type selector plus the preservation-limits notice in `apps/legal_hold/src/views/CustodiansTab.vue`; Vitest `apps/legal_hold/src/views/CustodiansTab.spec.ts`

**Checkpoint**: US1 + US2 work; preservation is verifiable via quickstart step 3.

---

## Phase 5: User Story 3 - Notified and silent holds (Priority: P1)

**Goal**: Notified custodians get notice + email + Acknowledge within a minute and periodic reminders; silent holds leave no trace on any custodian-facing surface.

**Independent Test**: Add one notified and one silent custodian; notified one receives and acknowledges; walk custodian surfaces for the silent one and find nothing.

### Tests for User Story 3

- [X] T041 [P] [US3] `apps/legal_hold/tests/Unit/Service/NoticeServiceTest.php`: notice contains only its own case's name, matter number, text and `legal_hold_custodian.added_at`; two notified cases → two notices; custodian in a notified and a silent case reveals nothing of the silent one (FR-025/FR-026); silent→notified sends immediately, notified→silent stops reminders (FR-027)
- [X] T042 [P] [US3] `apps/legal_hold/tests/Unit/BackgroundJob/ReminderJobTest.php`: unacknowledged reminder after 14 days, acknowledged after 90, configurable via settings, repeats until release, never delays initial notices
- [X] T043 [P] [US3] `apps/legal_hold/tests/Integration/Controller/AcknowledgeControllerTest.php`: only the authenticated custodian can acknowledge; silent or non-custodian gets 404; acknowledgement stored, shown on the case and logged (FR-024)
- [X] T044 [P] [US3] `apps/legal_hold/tests/Integration/SilentHoldInvisibilityTest.php`: for a silent custodian, no notification, mail, activity entry, system tag, quota change, or trash message results from delete/overwrite/empty-trash (SC-003)

### Implementation for User Story 3

- [X] T045 [US3] Implement `apps/legal_hold/lib/Service/NoticeService.php` (compose notice from template/case text, send `INotification` and `IEMailTemplate` mail with Acknowledge button, update `legal_hold_custodian.notice_sent_at`/`last_reminder_at`) and `apps/legal_hold/lib/Notification/Notifier.php`; notifications app treated as optional (research R11)
- [X] T046 [US3] Implement `apps/legal_hold/lib/BackgroundJob/NoticeJob.php` (`QueuedJob`, per custodian-case, queued when a notified hold is placed or changed so it runs within one minute under the worker) and wire it into `HoldService`/`CustodianController` from T034/T038
- [X] T047 [P] [US3] Implement `apps/legal_hold/lib/BackgroundJob/ReminderJob.php` (hourly `TimedJob`, intervals from `SettingsService`)
- [X] T048 [US3] Implement `apps/legal_hold/lib/Controller/AcknowledgeController.php` (`POST /cases/{id}/acknowledge` and the authenticated page route) setting `legal_hold_custodian.acknowledged_at`, logging "notice acknowledged"
- [X] T049 [P] [US3] Frontend: acknowledgement page `apps/legal_hold/src/views/Acknowledge.vue`, acknowledgement state column in `CustodiansTab.vue`

**Checkpoint**: P1 stories (US1-US3) complete.

---

## Phase 6: User Story 4 - Release holds and close the case (Priority: P2)

**Goal**: Removing a custodian or closing a case releases holds (only if no other open case holds the account), resumes expiry, purges preserved data nightly, makes the case read-only.

**Independent Test**: Hold two accounts, remove one, close the case; expiry resumes, nightly cleanup removes preserved copies, case is read-only and log intact.

### Tests for User Story 4

- [X] T050 [P] [US4] `apps/legal_hold/tests/Unit/Service/ReleaseServiceTest.php` (`@group DB`): removal releases only the last holder; multi-case removal leaves `legal_hold_held` row; `released_at` set; closing releases all custodians; custodian result rows deleted (FR-019, FR-017)
- [X] T051 [P] [US4] `apps/legal_hold/tests/Unit/BackgroundJob/PreservationCleanupJobTest.php`: preserved rows and app-data files removed for accounts without a `legal_hold_held` row, kept for held ones; orphaned rows handled (SC-008)
- [X] T052 [P] [US4] `apps/legal_hold/tests/Integration/Controller/CaseLifecycleTest.php`: closed case rejects members/custodians/searches/exports/deliveries/tags with 409 but allows viewing case, log and downloading unexpired exports; delete refused on open case; delete of closed case writes an admin audit entry

### Implementation for User Story 4

- [X] T053 [US4] Extend `HoldService` with release logic and implement `apps/legal_hold/lib/Service/CaseLifecycleService.php` (`close`, `delete`) releasing all custodians in one transaction, setting `legal_hold_case.status` and `closed_at`, removing results of released custodians, logging and auditing (FR-007, FR-018, FR-019)
- [X] T054 [US4] Add close/delete endpoints to `apps/legal_hold/lib/Controller/CaseController.php` (owner/admin, 409 on invalid state per `contracts/rest-api.md`)
- [X] T055 [P] [US4] Implement `apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php` (nightly `TimedJob`) removing preserved data for accounts with no hold (FR-018)
- [X] T056 [P] [US4] Frontend: close/delete actions with confirmation and read-only rendering of closed cases in `apps/legal_hold/src/views/CaseView.vue`

**Checkpoint**: Hold lifecycle complete.

---

## Phase 7: User Story 5 - Search custodians' files, calendars and contacts (Priority: P2)

**Goal**: Background search per custodian over available sources with filters, progress and incomplete markers.

**Independent Test**: Two custodians with known files/events; search with date and text filter; verify items, grouping, and an incomplete custodian with reason.

### Tests for User Story 5

- [X] T057 [P] [US5] `apps/legal_hold/tests/Unit/Service/SearchServiceTest.php`: scope limited to this case's active custodians (never a non-custodian, US5.6), available sources/properties only for installed providers (US5.5), re-run replaces results, delete removes set, each logged
- [X] T058 [P] [US5] `apps/legal_hold/tests/Unit/BackgroundJob/SearchJobTest.php`: one custodian per run with re-queue and progress update, provider exception or truncation marks `incomplete` with reason, results store reference/custodian/source/property snapshot (FR-029, FR-030)
- [X] T059 [P] [US5] `apps/legal_hold/tests/Integration/Controller/SearchControllerTest.php` (`@group DB`): access matrix, `GET /cases/{id}/sources`, results grouped by custodian, removed custodian's results gone

### Implementation for User Story 5

- [X] T060 [P] [US5] Create entities/mappers `apps/legal_hold/lib/Db/Search.php`, `SearchMapper.php`, `SearchResult.php`, `SearchResultMapper.php`, `SearchCustodianStatus.php`, `SearchCustodianStatusMapper.php` (cite `data-model.md legal_hold_search.status`, `legal_hold_search.scope`, `legal_hold_search.sources`, `legal_hold_search.filters`)
- [X] T061 [US5] Implement `apps/legal_hold/lib/Service/SearchService.php` (validate scope against case custodians, discover sources via `IProvider`/`IFilteringProvider` and `FilterDefinition`, create/re-run/delete) (research R7)
- [X] T062 [US5] Implement `apps/legal_hold/lib/BackgroundJob/SearchJob.php` (`QueuedJob` re-queued per custodian, runs providers `files`, `calendar`, `contacts` as the custodian user, builds item references via `ItemReferenceParser` from T066 formatting helper, records incomplete status)
- [X] T063 [US5] Implement `apps/legal_hold/lib/Controller/SearchController.php` (`searches`, `rerun`, `results`, `sources`) with `CaseAccessService` first
- [X] T064 [P] [US5] Frontend: search builder, progress and grouped results in `apps/legal_hold/src/views/SearchTab.vue`; Vitest `apps/legal_hold/src/views/SearchTab.spec.ts`

**Checkpoint**: Search works on top of US1/US2.

---

## Phase 8: User Story 6 - Review items in place and tag them (Priority: P2)

**Goal**: Open items by stable reference in a viewer with preview, properties, versions, sharing; download original; per-case tags.

**Independent Test**: Open items from a result set, from a pasted reference, and a deleted item; tag; download; verify refusals for outsiders and non-custodian references.

### Tests for User Story 6

- [X] T065 [P] [US6] `apps/legal_hold/tests/Unit/Service/ItemReferenceParserTest.php` per `contracts/item-reference.md`: exactly three parts, percent-encoded `:`/`%`/`/` in user ID round-trips, unknown source → `unknown_source`, extra separators → `malformed`, format/parse symmetry
- [X] T066 [P] [US6] `apps/legal_hold/tests/Unit/Service/ItemResolverTest.php` (`@group DB`): resolves without a result set, requires current custodian of that case (`not_custodian` otherwise), falls back to the preserved copy by `(user_id, file_id)` (`not_found` when none), removed custodian no longer resolves (FR-033)
- [X] T067 [P] [US6] `apps/legal_hold/tests/Integration/Controller/ItemControllerTest.php` and `TagControllerTest.php`: outsider gets identical 404 for existing and missing items; case member with non-custodian reference refused and logged; download original; default tags seeded; tags stored per case and absent in other cases; tag length per `data-model.md legal_hold_tag.tag`

### Implementation for User Story 6

- [X] T068 [US6] Implement `apps/legal_hold/lib/Service/ItemReferenceParser.php` (format and parse per `contracts/item-reference.md`; returns reason codes `malformed`, `unknown_source`) (FR-031)
- [X] T069 [US6] Implement `apps/legal_hold/lib/Service/ItemResolver.php` (current state first, fallback to `PreservationService`; versions and sharing status for files; calendar/contact properties from providers) (FR-032, FR-033)
- [X] T070 [P] [US6] Create `apps/legal_hold/lib/Db/ReviewTag.php`, `ReviewTagMapper.php` (cite `data-model.md legal_hold_tag.tag`, `legal_hold_tag.item_ref`) and `apps/legal_hold/lib/Service/TagService.php` (seed Responsive/Privileged/Not responsive per case, custom per-case tags) (FR-035)
- [X] T071 [US6] Implement `apps/legal_hold/lib/Controller/ItemController.php` (viewer data, download original; refusal logged, generic response for team, 404 for outsiders) and `apps/legal_hold/lib/Controller/TagController.php`
- [X] T072 [P] [US6] Frontend: viewer page `apps/legal_hold/src/views/ItemViewer.vue` (preview, properties, versions, sharing, tags, download) and the page route/template for `/apps/legal_hold/case/{caseId}/item/{reference}`; Vitest `ItemViewer.spec.ts`

**Checkpoint**: Review flow works.

---

## Phase 9: User Story 7 - Export a production set with a load file (Priority: P2)

**Goal**: Background ZIP export with natives, load file, case log and unresolved report, downloadable by the team until retention ends.

**Independent Test**: Export Responsive items and a pasted list with an invalid and a non-custodian reference; check layout, checksums, case log, `unresolved.csv`, expiry.

### Tests for User Story 7

- [X] T073 [P] [US7] `apps/legal_hold/tests/Unit/Service/LoadFileWriterTest.php` per `contracts/export-format.md`: header and columns, ISO 8601 UTC dates, `;`-separated tags, cells starting with `= + - @ TAB CR` prefixed with `'`
- [X] T074 [P] [US7] `apps/legal_hold/tests/Unit/Service/ExportServiceTest.php`: more than 50,000 references → `TooManyReferencesException`; malformed, non-custodian and unresolvable lines go to `unresolved.csv` with reasons while others export; tag filter; path traversal sanitised; duplicate custodian/path gets ` (2)` suffix; `sha256` matches bytes written (SC-007)
- [X] T075 [P] [US7] `apps/legal_hold/tests/Integration/BackgroundJob/ExportJobTest.php` and `ExportExpiryJobTest.php`: ZIP layout `natives/<custodian>/<path>`, `loadfile.csv`, `case-log.csv`, calendar/contacts as `.ics`/`.vcf`; expired export not downloadable and data removed
- [X] T076 [P] [US7] `apps/legal_hold/tests/Integration/Controller/ExportControllerTest.php`: non-team download refused (404), download still allowed after case closed until expiry, removed member loses access to download immediately

### Implementation for User Story 7

- [X] T077 [P] [US7] Create `apps/legal_hold/lib/Db/Export.php` and `ExportMapper.php` (cite `data-model.md legal_hold_export.status`, `legal_hold_export.source_type`, `legal_hold_export.references`, `legal_hold_export.unresolved`, `legal_hold_export.expires_at`)
- [X] T078 [P] [US7] Implement `apps/legal_hold/lib/Service/LoadFileWriter.php` (CSV via `fputcsv` with formula neutralisation) and `apps/legal_hold/lib/Service/ArchivePathSanitizer.php` (strip `..`, leading `/`, control chars; collision suffixes) (FR-037, research R10)
- [X] T079 [US7] Implement `apps/legal_hold/lib/Service/ExportService.php` (create from result set/tag filter or reference list, enforce the 50,000 limit, resolve every reference through `ItemResolver`, log creation, audit "export created") (depends on T069, T077)
- [X] T080 [US7] Implement `apps/legal_hold/lib/BackgroundJob/ExportJob.php` (`QueuedJob`, `ZipArchive` on a temp file, store in `IAppData`, status transitions) and `apps/legal_hold/lib/BackgroundJob/ExportExpiryJob.php` (daily, uses `export_retention_days`) (FR-038)
- [X] T081 [US7] Implement `apps/legal_hold/lib/Controller/ExportController.php` (list/create/get/download; case access checked on every request; 413 for too many references; log "export downloaded")
- [X] T082 [P] [US7] Frontend: exports tab with result-set/tag and pasted-reference creation, unresolved report and download in `apps/legal_hold/src/views/ExportsTab.vue`; Vitest `ExportsTab.spec.ts`

**Checkpoint**: Production sets can be exported.

---

## Phase 10: User Story 8 - Deliver an export to a review platform (Priority: P3)

**Goal**: Destinations (WebDAV, S3, Relativity), test connection, delivery with 24 h retries, SSRF-safe with admin-approved on-prem hosts.

**Independent Test**: Create a destination, test, deliver to a stub, force failures to see retries; unapproved internal address and redirect are blocked.

### Tests for User Story 8

- [X] T083 [P] [US8] `apps/legal_hold/tests/Unit/Http/RedirectCheckingClientTest.php`: unapproved destination blocked for internal, loopback, link-local endpoints and for a redirect to such an address; approved on-prem limited to approved host (lowercase host and resolved IP) or public addresses with re-check at each hop; redirect loop cap
- [X] T084 [P] [US8] `apps/legal_hold/tests/Unit/Service/DestinationServiceTest.php`: credentials encrypted with `ICrypto` and never returned, logged or exported; member can only set `legal_hold_destination.onprem_requested`; only the admin endpoint sets `onprem_approved`, `approved_by`, `approved_host`
- [X] T085 [P] [US8] `apps/legal_hold/tests/Unit/Service/DeliveryServiceTest.php` and `apps/legal_hold/tests/Unit/BackgroundJob/DeliveryJobTest.php`: backoff schedule (1m, 5m, 30m, 2h, 6h, then 6h) until `legal_hold_delivery.deadline_at` then `failed`; `legal_hold_delivery.last_response` truncated to 4096 bytes and non-text replaced; status shown per export; S3 path uses the same endpoint check
- [X] T086 [P] [US8] `apps/legal_hold/tests/Integration/Controller/DestinationControllerTest.php`: test connection returns HTTP status and first 4 KB; access matrix; approve-onprem admin-only

### Implementation for User Story 8

- [X] T087 [P] [US8] Create `apps/legal_hold/lib/Db/Destination.php`, `DestinationMapper.php`, `Delivery.php`, `DeliveryMapper.php` (cite `data-model.md legal_hold_destination.type`, `legal_hold_destination.credentials`, `legal_hold_delivery.status`, `legal_hold_delivery.last_response`)
- [X] T088 [US8] Implement `apps/legal_hold/lib/Http/RedirectCheckingClient.php` (`IClientService` with `allow_redirects=false`, manual redirect following, per-hop `IRemoteHostValidator::isValid`, approved-host rule) (FR-040, research R12)
- [X] T089 [US8] Implement `apps/legal_hold/lib/Service/DestinationService.php` (CRUD, `ICrypto` credentials, test connection for WebDAV/S3/Relativity with 4 KB response cap) and `apps/legal_hold/lib/Service/DeliveryService.php` (upload ZIP; S3 through the vendored `3rdparty/aws/aws-sdk-php` with the same endpoint check)
- [X] T090 [US8] Implement `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php` (retry via `IJobList` with backoff, 24 h deadline, status updates, logging and audit of deliveries)
- [X] T091 [US8] Implement `apps/legal_hold/lib/Controller/DestinationController.php` (case destinations CRUD, `/test`, `POST /cases/{id}/exports/{eid}/deliveries`) and `apps/legal_hold/lib/Controller/AdminDestinationController.php` (`POST /admin/destinations/{did}/approve-onprem`, instance admin only, audited)
- [X] T092 [P] [US8] Frontend: destinations tab and delivery status on exports in `apps/legal_hold/src/views/DestinationsTab.vue`; Vitest `DestinationsTab.spec.ts` (credential field write-only)

**Checkpoint**: All user-facing stories complete.

---

## Phase 11: User Story 9 - Administration, audit and oversight (Priority: P3)

**Goal**: Admin enablement, delegation, defaults, preservation usage, occ listings, case log view and audit coverage.

**Independent Test**: Enable and delegate, change a default, run each occ command, perform one action of each kind and verify case log and admin audit log.

### Tests for User Story 9

- [X] T093 [P] [US9] `apps/legal_hold/tests/Unit/Command/CasesCommandTest.php`, `CustodiansCommandTest.php`, `HeldAccountsCommandTest.php` per `contracts/cli.md`: columns, `--status`, `--output=json|plain`, exit code 1 and message for unknown case ID, read-only
- [X] T094 [P] [US9] `apps/legal_hold/tests/Integration/Controller/AdminControllerTest.php`: settings read/write admin-only (also via delegated section), preservation usage per account with holding case IDs
- [X] T095 [P] [US9] `apps/legal_hold/tests/Integration/LogCoverageTest.php`: performs one action of every FR-043 kind and asserts a log entry (who, when, what, item); admin views of a case are logged; log has no edit/delete path while the case exists; FR-044 actions emit audit events (SC-009)
- [X] T096 [P] [US9] `apps/legal_hold/tests/Integration/AppDisabledTest.php`: with the app disabled no wrapper, listener, hold or preservation is active; non-held accounts trigger no behaviour change (FR-048, US9.1)

### Implementation for User Story 9

- [X] T097 [P] [US9] Implement `apps/legal_hold/lib/Command/ListCases.php`, `ListCustodians.php`, `ListHeldAccounts.php` (`legal-hold:cases`, `legal-hold:custodians`, `legal-hold:held-accounts`) and register in `info.xml`
- [X] T098 [P] [US9] Implement `apps/legal_hold/lib/Settings/Admin.php` (`IDelegatedSettings`), `AdminSection.php` and `apps/legal_hold/templates/admin.php`; registers the "Legal hold & eDiscovery" section when enabled (FR-045)
- [X] T099 [US9] Implement `apps/legal_hold/lib/Controller/AdminController.php` (`GET/PUT /admin/settings`, `GET /admin/preservation`) using `SettingsService` and `PreservedCopyMapper`
- [X] T100 [P] [US9] Implement `apps/legal_hold/lib/Controller/LogController.php` (`GET /cases/{id}/log`, member/admin; logs instance-admin views of cases, including silent cases)
- [X] T101 [P] [US9] Frontend: admin settings page `apps/legal_hold/src/views/AdminSettings.vue` (defaults, notice template, intervals, retention, preservation usage) and log tab `apps/legal_hold/src/views/LogTab.vue`; Vitest `AdminSettings.spec.ts`
- [X] T102 [P] [US9] Telemetry (FR-047, lowest priority): if the server telemetry hook exists, add `apps/legal_hold/lib/Telemetry/MetricsProvider.php` reporting open cases, held accounts, preserved bytes, median search duration per source, incomplete-custodian share, deliveries per destination type, opt-in only; otherwise record the missing hook as a follow-up in `specs/001-legal-hold-ediscovery/research.md` (R15)

**Checkpoint**: All stories functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story hardening and verification.

- [ ] T103 [P] Generate `apps/legal_hold/openapi.json` for all OCS endpoints (add OpenAPI attributes to controllers and run the repo's openapi generation; commit the result)
- [ ] T104 [P] Add Behat/Cypress end-to-end scenarios under `apps/legal_hold/tests/` (or `build/integration/`) covering quickstart steps 2, 3, 4 and 8
- [ ] T105 [P] Performance check for SC-010: benchmark delete/overwrite on a non-held account with the app enabled versus disabled; document the result in `specs/001-legal-hold-ediscovery/quickstart.md` notes (target under 2%)
- [ ] T106 Security review pass: every controller calls `CaseAccessService` first; identical 404 bodies; no credentials in logs/responses; silent-hold surfaces (quickstart step 4) re-walked
- [ ] T107 [P] Add l10n source strings via the repo's translation tooling (no hand-edited translation files) and an `apps/legal_hold/README.md`/`CHANGELOG` entry if other bundled apps have them
- [ ] T108 Run `build/autoloaderchecker.sh`, `composer run cs:check`/`lint`, and `npm run lint` for the new app; fix findings
- [ ] T109 Run the full suite: `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests`, `./autotest.sh pgsql apps/legal_hold/tests`, plus `apps/files_trashbin/tests` and `apps/files_versions/tests`
- [ ] T110 Validate on a live instance by executing every step of `specs/001-legal-hold-ediscovery/quickstart.md`; record outcomes for the contributor, who must repeat the validation themselves

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** needs Phase 2 only.
- **US2 (4)** needs US1 (cases, access) and Phase 2.
- **US3 (5)** needs US2 (custodians, `HoldService`).
- **US4 (6)** needs US2 (holds, preservation) and extends `HoldService` and `CaseController`.
- **US5 (7)** needs US2 custodians; uses `ItemReferenceParser` (T068, US6) - build T068 first or implement it in Phase 7 ahead of T062.
- **US6 (8)** needs US2 (preserved copies) and benefits from US5 (result sets) but is independently testable via pasted references.
- **US7 (9)** needs US6 (`ItemResolver`, tags) and US5 for result-set exports.
- **US8 (10)** needs US7 (exports).
- **US9 (11)** admin parts can start after Phase 2; occ commands need US1/US2 tables; log tab needs Phase 2 only.
- **Polish (12)** after desired stories.

### Within Each Story

Tests first (must fail), then entities/mappers → services → jobs/listeners → controllers → frontend.

### Task-level notes

- T020 depends on T009, T012, T013, T015; T035 on T033 and T034; T079 on T069 and T077.
- T062 uses the reference formatter from T068; schedule T068 before T062.
- T053 and T054 edit files created in T034 and T021; do not run in parallel with them.

### Parallel Opportunities

- Phase 1: T002-T006 in parallel after T001.
- Phase 2: T009, T010, T011 together; T013-T015 together; T016/T017 together once their targets exist.
- Within each story all `[P]` test tasks run together; entity tasks marked `[P]` run together.
- After US2, US3 and US4 can proceed in parallel; US5 and US6 can proceed in parallel; US8 and US9 can proceed in parallel with each other.

## Parallel Example: User Story 2

```text
Task: "HoldService tests in apps/legal_hold/tests/Unit/Service/HoldServiceTest.php"
Task: "HoldStorageWrapper tests in apps/legal_hold/tests/Integration/Storage/HoldStorageWrapperTest.php"
Task: "Veto event tests in apps/files_trashbin/tests/ExpirationTest.php and apps/files_versions/tests/ExpireTest.php"
Task: "Frontend custodians tab in apps/legal_hold/src/views/CustodiansTab.vue"
```

## Implementation Strategy

### MVP First

1. Phases 1-2, then US1 (cases and team) → validate. Note that US1 alone is a thin MVP; the first *valuable* increment is US1 + US2 (preservation), since preservation is the legal obligation.
2. Add US3 (notices/silent) before any production use: a leaking silent hold is worse than none.

### Incremental Delivery (matches plan.md PR stages)

1. Stage 1: Phases 1-3 and the US9 core (T097-T100) → admin and occ.
2. Stage 2: US2 + US4 (veto events in `files_trashbin`/`files_versions` as their own reviewable change).
3. Stage 3: US3. Stage 4: US5 + US6. Stage 5: US7. Stage 6: US8.
4. Each stage keeps the app disabled by default, so partial stages cannot affect existing instances.

## Notes

- Decisions made without a human, recorded here: tests are included because `AGENTS.md` mandates them; all tables are created in the foundational phase to keep migrations ordered, while entities/mappers are created within their stories; telemetry (FR-047) is conditional on an existing hook (research R15); the item-reference parser is placed in US6 but is required earlier by US5's `SearchJob` (see ordering note).
- Tasks marked [P] touch different files and have no dependency on incomplete tasks.
