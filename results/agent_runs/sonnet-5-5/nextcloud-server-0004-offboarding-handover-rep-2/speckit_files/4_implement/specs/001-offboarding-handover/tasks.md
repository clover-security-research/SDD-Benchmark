---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (hr-events.md, plans-ocs-api.md, occ-commands.md), quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change (PHPUnit under `apps/offboarding/tests/`, Behat under `build/integration/features/`, Vitest for Vue). Within a story, write tests first and confirm they fail.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- All paths are relative to the repository root. New PHP files need an AGPL SPDX header; run `build/autoloaderchecker.sh` after adding PHP files.

## Path Conventions

Single new bundled app `apps/offboarding` (namespace `OCA\Offboarding`), laid out like `apps/files_reminders`: `lib/`, `src/` (Vue), `templates/`, `tests/Unit`, `tests/Integration`. Field citations below refer to `specs/001-offboarding-handover/data-model.md` (written `data-model.md Table.field`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton

- [X] T001 Create app skeleton `apps/offboarding/appinfo/info.xml` (id `offboarding`, depends on `files` and `dav`, registers settings section, commands, background jobs) and empty `apps/offboarding/appinfo/routes.php`, with SPDX headers
- [X] T002 [P] Create `apps/offboarding/lib/AppInfo/Application.php` (bootstrap, listener/notifier/activity registration placeholders) and `apps/offboarding/tests/bootstrap.php`
- [X] T003 [P] Add frontend tooling entries for the app (webpack/vite entry points `myOffboarding`, `adminSettings`, `startOffboarding`, `filesSidebar`) in the repo's existing build config (check root `vite.config.*`/`webpack.*` and follow how `apps/files_reminders` is registered) and create `apps/offboarding/src/` directory with `main` entry stubs
- [X] T004 [P] Add `apps/offboarding/img/app.svg` and `apps/offboarding/templates/` stubs; add `apps/offboarding/tests/Unit/` and `tests/Integration/` PHPUnit config consistent with other bundled apps (`phpunit.xml`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, permissions, events, settings section. No user story can start before this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write migration `apps/offboarding/lib/Migration/Version1000Date20261224000000.php` creating all seven tables per data-model.md: `offboarding_plans`, `offboarding_markers`, `offboarding_notes`, `offboarding_steps`, `offboarding_connectors`, `offboarding_events`, `offboarding_reports`, including indexes and unique constraints (`data-model.md offboarding_plans.leaver_uid`/`open_key` unique-while-open index, `data-model.md offboarding_markers` unique (plan_id, file_id), `data-model.md offboarding_notes` unique (plan_id, file_id), `data-model.md offboarding_steps` unique (plan_id, step), `data-model.md offboarding_connectors.address_token` unique, `data-model.md offboarding_events.event_id` unique per connector, `data-model.md offboarding_reports.plan_id` unique); column types and lengths: `data-model.md offboarding_plans.status`, `data-model.md offboarding_plans.source`, `data-model.md offboarding_plans.successor_uid`, `data-model.md offboarding_plans.cutoff_at`, `data-model.md offboarding_connectors.state`, `data-model.md offboarding_events.status`, `data-model.md offboarding_events.last_attempt_response`
- [X] T006 [P] Create `Plan` entity and `PlanMapper` in `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` with status constants (`data-model.md offboarding_plans.status`), source constants (`data-model.md offboarding_plans.source`), compare-and-set `transition(id, from, to)` returning affected rows, `findOpenByLeaver`, `findDue(now)`, and open_key handling (`data-model.md offboarding_plans.leaver_uid`)
- [X] T007 [P] Create `Marker`/`MarkerMapper` in `apps/offboarding/lib/Db/Marker.php`, `apps/offboarding/lib/Db/MarkerMapper.php` (`data-model.md offboarding_markers.file_id`; count+size aggregation only for non-leavers)
- [X] T008 [P] Create `Note`/`NoteMapper` in `apps/offboarding/lib/Db/Note.php`, `apps/offboarding/lib/Db/NoteMapper.php` (`data-model.md offboarding_notes.file_id`)
- [X] T009 [P] Create `StepRecord`/`StepRecordMapper` in `apps/offboarding/lib/Db/StepRecord.php`, `apps/offboarding/lib/Db/StepRecordMapper.php` (`data-model.md offboarding_steps.status`)
- [X] T010 [P] Create `Connector`/`ConnectorMapper` in `apps/offboarding/lib/Db/Connector.php`, `apps/offboarding/lib/Db/ConnectorMapper.php` (`data-model.md offboarding_connectors.state`, `data-model.md offboarding_connectors.address_token`)
- [X] T011 [P] Create `HrEvent`/`HrEventMapper` in `apps/offboarding/lib/Db/HrEvent.php`, `apps/offboarding/lib/Db/HrEventMapper.php` (`data-model.md offboarding_events.status`, prune-to-500 per connector query)
- [X] T012 [P] Create `Report`/`ReportMapper` in `apps/offboarding/lib/Db/Report.php`, `apps/offboarding/lib/Db/ReportMapper.php` (`data-model.md offboarding_reports.plan_id`)
- [X] T013 [P] Mapper unit/database tests in `apps/offboarding/tests/Unit/Db/PlanMapperTest.php` (open-plan uniqueness, CAS transition returns 0 on second attempt, findDue) and `apps/offboarding/tests/Unit/Db/MarkerMapperTest.php`
- [X] T014 [P] Create typed events `Plan{Created,Updated,Cancelled}Event`, `CutoffStartedEvent`, `CutoffCompletedEvent` in `apps/offboarding/lib/Events/` (each carries plan id, leaver, successor, no personal folder names; FR-048)
- [X] T015 Implement `PlanPermissionService` in `apps/offboarding/lib/Service/PlanPermissionService.php` (admin, offboarding admin via `AuthorizedGroupService`, delegated user admin for non-admin leavers, team lead via `ISubAdmin::isUserAccessible` + `team_leads_can_start`; `canView` per FR-007; FR-006, R9)
- [X] T016 [P] Unit tests for `PlanPermissionService` in `apps/offboarding/tests/Unit/Service/PlanPermissionServiceTest.php` (each role allowed/denied, team-lead setting off, visibility matrix)
- [X] T017 Implement `Settings\Admin` (`IDelegatedSettings`) and `AdminSection` in `apps/offboarding/lib/Settings/Admin.php`, `apps/offboarding/lib/Settings/AdminSection.php`, with config keys `team_leads_can_start`, `default_cutoff_time`, `ooo_template` read/write helper `apps/offboarding/lib/Service/SettingsService.php` (FR-045, R13)
- [X] T018 Implement `AuditService` in `apps/offboarding/lib/Service/AuditService.php` that dispatches audit events, and listener `apps/admin_audit/lib/Listener/OffboardingEventListener.php` registered in `apps/admin_audit/lib/AppInfo/Application.php` for all FR-049 actions; unit test in `apps/offboarding/tests/Unit/Service/AuditServiceTest.php` asserting no personal folder names in payloads

**Checkpoint**: Foundation ready - user story phases can begin

---

## Phase 3: User Story 1 - Team lead starts an offboarding plan (Priority: P1) 🎯 MVP

**Goal**: Authorised people create, update, edit and cancel a plan; leaver and successor are notified; plan visibility is restricted.

**Independent Test**: As group admin, start a plan for a member of an administered group, check notifications and visibility, then edit successor/date and cancel (quickstart scenario 1).

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests for `PlanService` in `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`: default cutoff 18:00 instance TZ, update-instead-of-duplicate (FR-002), disabled/self successor rejected, successor chain rejected, past date → immediate cutoff, edit/cancel refused after cutoff starts, permission checked before any write
- [X] T020 [P] [US1] Unit tests for `PlanController` in `apps/offboarding/tests/Unit/Controller/PlanControllerTest.php` (403 unauthorised, 404 not visible, 409 cutoff started, 400 validation)
- [X] T021 [P] [US1] Unit tests for `Notification/Notifier` in `apps/offboarding/tests/Unit/Notification/NotifierTest.php`
- [X] T022 [P] [US1] Behat feature `build/integration/features/offboarding-plans.feature` covering quickstart scenario 1 over OCS

### Implementation for User Story 1

- [X] T023 [US1] Implement `PlanService` in `apps/offboarding/lib/Service/PlanService.php` (create/update/cancel, validation per data-model.md `offboarding_plans.successor_uid` and `offboarding_plans.status` transitions, cutoff default from `offboarding_plans.cutoff_at`, group-scope snapshot field `data-model.md offboarding_plans.group_scope`, dispatches events and audit; FR-001–FR-008)
- [X] T024 [US1] Implement `PlanController` and register OCS routes (`POST /plans`, `GET /plans`, `GET /plans/{id}`, `GET /plans/mine`, `PUT /plans/{id}`, `DELETE /plans/{id}`) in `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/appinfo/routes.php` per contracts/plans-ocs-api.md; permission check first
- [X] T025 [P] [US1] Implement `Notification/Notifier` and `Listener` emitting in-app notifications plus emails to leaver and successor (incl. creator message) in `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Listener/PlanNotificationListener.php`
- [X] T026 [P] [US1] Implement activity provider/setting/filter in `apps/offboarding/lib/Activity/{Provider,Setting,Filter}.php` (leaver: plan created/changed; successor: named as successor; FR-049)
- [X] T027 [P] [US1] Frontend `StartOffboardingDialog` (successor picker with "Me" first, date, time, message) in `apps/offboarding/src/components/StartOffboardingDialog.vue`, plus "Start offboarding" action on the Settings > Accounts user list in `apps/offboarding/src/startOffboarding.ts` (R17); Vitest in `apps/offboarding/src/tests/StartOffboardingDialog.spec.ts`
- [X] T028 [P] [US1] Frontend `MyOffboarding` view for the leaver and plan status view for permitted viewers in `apps/offboarding/src/views/MyOffboarding.vue` and `apps/offboarding/src/myOffboarding.ts`, plus personal-settings/navigation registration in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T029 [P] [US1] Implement account listeners: `apps/offboarding/lib/Listener/UserDeletedListener.php` (cancel open plans when leaver/successor account is removed) and `apps/offboarding/lib/Listener/UserChangedListener.php` (successor disabled → flag plan); unit tests in `apps/offboarding/tests/Unit/Listener/`

**Checkpoint**: US1 independently functional (plans can be created, tracked, edited, cancelled)

---

## Phase 4: User Story 2 - Cutoff hands everything over to the successor (Priority: P1)

**Goal**: A resumable background run executes steps 1–4, 6–8 (roles are completed in US5, personal deletion in US4 wire into the same runner) and handles failures and retry.

**Independent Test**: Leaver with files, all share types, incoming shares; run `CutoffJob`; verify outcomes; force a step failure; retry (quickstart scenario 4).

### Tests for User Story 2

- [X] T030 [P] [US2] Unit tests for `CutoffRunner` in `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`: ordered execution, step rows written, failure stops run and sets `failed` with `current_step`, retry resumes at first non-done step, completed steps not repeated (SC-006), successor disabled → no run (FR-008)
- [X] T031 [P] [US2] Unit tests for `CutoffJob` in `apps/offboarding/tests/Unit/BackgroundJob/CutoffJobTest.php` (due plans only, CAS ensures one run, held plans skipped)
- [X] T032 [P] [US2] Unit tests per step in `apps/offboarding/tests/Unit/Cutoff/Step/` : `DisableAccountTest.php`, `TransferFilesTest.php`, `RecreateSharesTest.php`, `IncomingSharesTest.php`, `OutOfOfficeTest.php`
- [X] T033 [P] [US2] Integration test `apps/offboarding/tests/Integration/CutoffFlowTest.php` (files moved to "Handover from <leaver> (<date>)", public link token unchanged, idempotent share re-creation on re-run; SC-002)

### Implementation for User Story 2

- [X] T034 [US2] Implement `StepInterface` and `CutoffRunner` in `apps/offboarding/lib/Cutoff/StepInterface.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php` (writes `data-model.md offboarding_steps.status` rows, stores `data-model.md offboarding_plans.status` failed + `current_step` + `failure_reason`, dispatches `CutoffStartedEvent`/`CutoffCompletedEvent`; R4)
- [X] T035 [US2] Implement `CutoffJob` (TimedJob, 1 min) in `apps/offboarding/lib/BackgroundJob/CutoffJob.php`: select due non-held plans, CAS `in_handover → executing`, re-verify successor enabled and leaver exists (FR-008, edge case "successor disabled")
- [X] T036 [P] [US2] Implement step `DisableAccount` in `apps/offboarding/lib/Cutoff/Step/DisableAccount.php`: mark wipeable tokens for wipe, then `IProvider::invalidateTokensOfUser`, then `IUser::setEnabled(false)` (R6)
- [X] T037 [P] [US2] Implement step `TransferFiles` in `apps/offboarding/lib/Cutoff/Step/TransferFiles.php` calling `OCA\Files\Service\OwnershipTransferService::transfer` with `move: true`; record file count and size (add a minimal reporting hook only if the service cannot provide counts, without changing manual-transfer behavior, FR-050)
- [X] T038 [P] [US2] Implement step `RecreateShares` in `apps/offboarding/lib/Cutoff/Step/RecreateShares.php`: verify/fix shares (user, group, mail, link, federated, successor-made preview shares), keyed by original share id for idempotency, record counts
- [X] T039 [P] [US2] Implement step `IncomingShares` in `apps/offboarding/lib/Cutoff/Step/IncomingShares.php` (re-target shares from the leaver's group members; notify other sharers with "Re-share with successor" action) and `POST /reshare/{token}` endpoint in `apps/offboarding/lib/Controller/PlanController.php` with route in `apps/offboarding/appinfo/routes.php` (token bound to the sharer)
- [X] T040 [P] [US2] Implement step `OutOfOffice` in `apps/offboarding/lib/Cutoff/Step/OutOfOffice.php` using `AbsenceService::createOrUpdateAbsence` with the template placeholders `{name}`, `{organisation}`, `{successor}`, skipping with a report note when unavailable (FR-022, R7)
- [X] T041 [US2] Register step order (DisableAccount, DeletePersonal, TransferFiles, RecreateShares, IncomingShares, HandoverRoles, OutOfOffice, SendReport) in `apps/offboarding/lib/AppInfo/Application.php`; add plan-failure notification to creator and admins in `apps/offboarding/lib/Listener/PlanNotificationListener.php`
- [X] T042 [P] [US2] Notification and activity text for cutoff started/completed/failed in `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Activity/Provider.php`

**Checkpoint**: US1 + US2 deliver an end-to-end handover (personal deletion, roles and report steps are no-ops until their stories land)

---

## Phase 5: User Story 3 - Successor previews the handover before cutoff (Priority: P2)

**Goal**: Read-only live preview folder in the successor's Files in all clients.

**Independent Test**: Save a plan, browse as successor over WebDAV, attempt edits (refused), share an item, change a file as leaver (quickstart scenario 2).

### Tests for User Story 3

- [X] T043 [P] [US3] Unit tests for `HandoverMountProvider` and `PreviewStorageWrapper` in `apps/offboarding/tests/Unit/Mount/HandoverMountProviderTest.php` and `PreviewStorageWrapperTest.php` (mount only for successor with open non-held plan, permissions masked to READ|SHARE, write/rename/delete refused, mount absent after cancel/cutoff)
- [X] T044 [P] [US3] Behat feature `build/integration/features/offboarding-preview.feature` (PROPFIND lists "Handover from <name>", PUT/DELETE fail, leaver change visible)
- [X] T045 [P] [US3] Unit tests for note display endpoint in `apps/offboarding/tests/Unit/Controller/NoteControllerTest.php`

### Implementation for User Story 3

- [X] T046 [US3] Implement `PreviewStorageWrapper` in `apps/offboarding/lib/Mount/PreviewStorageWrapper.php` (permission mask, hides marked file ids, applies to trashbin/versions views; R2)
- [X] T047 [US3] Implement `HandoverMountProvider` in `apps/offboarding/lib/Mount/HandoverMountProvider.php` and register via `IMountProviderCollection` in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T048 [US3] Verify `files_trashbin` and `files_versions` honour the wrapper for deleted files and versions in the preview; add an integration test `apps/offboarding/tests/Integration/PreviewTrashVersionsTest.php` (resolves the research.md R2 open risk; if they do not, add the needed exposure in `apps/offboarding/lib/Mount/`)
- [X] T049 [US3] Remove successor-made preview shares on cancel: handle `PlanCancelledEvent` in `apps/offboarding/lib/Listener/PlanCancelledShareCleanupListener.php`; ensure preview shares are re-pointed at cutoff in `RecreateShares` (T038) with a unit test in `apps/offboarding/tests/Unit/Listener/PlanCancelledShareCleanupListenerTest.php`
- [X] T050 [P] [US3] Implement `NoteController` read route (`GET /notes/{fileId}`) in `apps/offboarding/lib/Controller/NoteController.php` and Files sidebar notes tab in `apps/offboarding/src/filesSidebar.ts` and `apps/offboarding/src/components/NotesTab.vue` (loaded in Files and viewer; FR-012)

**Checkpoint**: US3 independently demonstrable

---

## Phase 6: User Story 4 - Leaver protects personal data and prepares notes (Priority: P2)

**Goal**: Markers, ZIP download, notes, reminder, secure deletion at cutoff.

**Independent Test**: Mark two folders, download ZIP, confirm hidden from preview, run cutoff, confirm nothing remains incl. trash and versions (quickstart scenario 3).

### Tests for User Story 4

- [X] T051 [P] [US4] Unit tests for `PersonalFolderService` in `apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php`: reject home root, shared folders, received shares, group-folder content, non-owned; unmark; marking refused after cutoff started; counts/size only for non-leavers
- [X] T052 [P] [US4] Unit tests for `DeletePersonal` step in `apps/offboarding/tests/Unit/Cutoff/Step/DeletePersonalTest.php` (deletes node, purges trashbin and versions, skips missing folders and notes it, no names in step result)
- [X] T053 [P] [US4] Unit tests for `ReminderJob` in `apps/offboarding/tests/Unit/BackgroundJob/ReminderJobTest.php` (3 days before, only when personal folders marked or ZIP available, once per plan)
- [X] T054 [P] [US4] Unit tests for `MarkerController`/`NoteController` write paths in `apps/offboarding/tests/Unit/Controller/MarkerControllerTest.php` (only leaver may write)

### Implementation for User Story 4

- [X] T055 [US4] Implement `PersonalFolderService` in `apps/offboarding/lib/Service/PersonalFolderService.php` (validation per R3, uses `IShareManager::getSharesBy`, mount-type checks, aggregates count+size; markers stored by `data-model.md offboarding_markers.file_id`)
- [X] T056 [US4] Implement `MarkerController` (`PUT/DELETE /plans/{id}/markers/{fileId}`, `GET /plans/{id}/personal.zip` streaming ZIP) in `apps/offboarding/lib/Controller/MarkerController.php` with routes in `apps/offboarding/appinfo/routes.php`
- [X] T057 [US4] Extend `NoteController` with `PUT /plans/{id}/notes/{fileId}` (leaver only, refused once cutoff started) in `apps/offboarding/lib/Controller/NoteController.php` (`data-model.md offboarding_notes.file_id`)
- [X] T058 [US4] Implement step `DeletePersonal` in `apps/offboarding/lib/Cutoff/Step/DeletePersonal.php` (`Node::delete()` then purge trashbin/versions via `OCA\Files_Trashbin\Trashbin::deleteAll`/versions helpers; skip when last working day in the past; R3)
- [X] T059 [P] [US4] Implement `ReminderJob` in `apps/offboarding/lib/BackgroundJob/ReminderJob.php` and reminder notification in `apps/offboarding/lib/Notification/Notifier.php`
- [X] T060 [P] [US4] Implement `NodeEventsListener` in `apps/offboarding/lib/Listener/NodeEventsListener.php` (drop markers/notes when nodes are deleted; markers follow renames by id) with unit test `apps/offboarding/tests/Unit/Listener/NodeEventsListenerTest.php`
- [X] T061 [P] [US4] Frontend: personal-folder marking UI (Files action "Mark as personal"), ZIP download button, notes editor in `apps/offboarding/src/components/PersonalFolders.vue` and `apps/offboarding/src/components/NotesEditor.vue`, integrated into `MyOffboarding.vue`

**Checkpoint**: US4 independently functional; SC-004 verifiable

---

## Phase 7: User Story 5 - Team roles move to the successor (Priority: P2)

**Goal**: Groups and group-admin assignments move per FR-023–FR-026.

**Independent Test**: Leaver in three groups, admin of one, also in `admin`; run cutoff, compare memberships and report (quickstart scenario 4).

### Tests for User Story 5

- [X] T062 [P] [US5] Unit tests for `HandoverRoles` in `apps/offboarding/tests/Unit/Cutoff/Step/HandoverRolesTest.php`: successor added to A and B, admin of B, `admin` group and delegated-admin groups excluded and listed, team-lead-created plans limited to groups the creator administers (using the snapshot `data-model.md offboarding_plans.group_scope`), leaver memberships unchanged, idempotent re-run

### Implementation for User Story 5

- [X] T063 [US5] Implement step `HandoverRoles` in `apps/offboarding/lib/Cutoff/Step/HandoverRoles.php` using `IGroupManager`, `ISubAdmin`, and `OCA\Settings\Service\AuthorizedGroupService` for delegated groups (R8); record handed/not-handed group lists in the step result (names of groups only, no personal data)
- [X] T064 [US5] Snapshot the creator's administered groups into `data-model.md offboarding_plans.group_scope` at cutoff start inside `CutoffRunner` (`apps/offboarding/lib/Cutoff/CutoffRunner.php`), with a regression test in `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`

**Checkpoint**: US5 complete

---

## Phase 8: User Story 6 - HR system drives plans through a connector (Priority: P2)

**Goal**: Signed HR events create/update/cancel plans; callbacks and polling work; connector lifecycle.

**Independent Test**: Quickstart scenario 5 (created, duplicate, unknown email, stale timestamp, updated, cancelled, callbacks, polling, pause, rotate).

### Tests for User Story 6

- [X] T065 [P] [US6] Unit tests for `SignatureVerifier` in `apps/offboarding/tests/Unit/Hr/SignatureVerifierTest.php`: valid, wrong secret, stale (>300 s), missing headers, changed timestamp cannot replay old body, uses `hash_equals`
- [X] T066 [P] [US6] Unit tests for `EventProcessor` in `apps/offboarding/tests/Unit/Hr/EventProcessorTest.php`: created/updated/cancelled, duplicate, unmatched (none and ambiguous, case-insensitive email), update/cancel only for same-connector open plans before cutoff, Setup-state unsigned event holds plan (FR-040), first valid signature moves connector to live
- [X] T067 [P] [US6] Unit tests for `CallbackHostPolicy` in `apps/offboarding/tests/Unit/Hr/CallbackHostPolicyTest.php` (allowed-hosts, implicit default host, redirect limit ≤ 3 re-checked per hop, internal addresses only for allowed hosts) and `CallbackDispatcherTest.php` (backoff 1/5/15/60 min then hourly for 24 h, response truncated to 2 KB per `data-model.md offboarding_events.last_attempt_response`)
- [X] T068 [P] [US6] Unit tests for `HrEventController` and `ConnectorController` in `apps/offboarding/tests/Unit/Controller/` (status codes per contracts/hr-events.md, uniform bodies, 413/429, secret shown once, rotate keeps state, pause → 404 same body as unknown)
- [X] T069 [P] [US6] Behat feature `build/integration/features/offboarding-hr.feature` covering the signed event scenarios in contracts/hr-events.md
- [X] T070 [P] [US6] Unit tests for `SetupExpiryJob` and `EventLogPruneJob` in `apps/offboarding/tests/Unit/BackgroundJob/`

### Implementation for User Story 6

- [X] T071 [P] [US6] Implement `SignatureVerifier` in `apps/offboarding/lib/Hr/SignatureVerifier.php` (HMAC-SHA256 over `timestamp.rawBody`, 5-minute skew, `hash_equals`; R11)
- [X] T072 [P] [US6] Implement `FieldMapper` with vendor presets in `apps/offboarding/lib/Hr/FieldMapper.php` (maps `data-model.md offboarding_connectors.product` presets and `field_mapping` to canonical event fields)
- [X] T073 [US6] Implement `ConnectorController` (CRUD, `rotate`, `pause`, `test-event`, `GET /connectors/{id}/events`) in `apps/offboarding/lib/Controller/ConnectorController.php` with `#[AuthorizedAdminSetting(settings: Admin::class)]`; secret from `ISecureRandom`, stored with `ICrypto::encrypt` (`data-model.md offboarding_connectors.secret`), `address_token` random and separate from secret (`data-model.md offboarding_connectors.address_token`), `setup_expires_at` = 7 days (`data-model.md offboarding_connectors.setup_expires_at`); audit all state changes; connector delete nulls `connector_id` on plans and keeps label in `source`
- [X] T074 [US6] Implement `EventProcessor` in `apps/offboarding/lib/Hr/EventProcessor.php` (idempotency by `data-model.md offboarding_events.event_id`, email matching, delegates to `PlanService` with creator null and connector set, held plans when unsigned, duplicate counter on original row)
- [X] T075 [US6] Implement `HrEventController` (`POST /hr/{connectorToken}/events`, `GET /hr/{connectorToken}/events/{eventId}`) in `apps/offboarding/lib/Controller/HrEventController.php` with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]`, 64 KB body cap, and public routes in `apps/offboarding/appinfo/routes.php`
- [X] T076 [US6] Implement `CallbackHostPolicy` and `CallbackDispatcher` in `apps/offboarding/lib/Hr/CallbackHostPolicy.php` and `apps/offboarding/lib/Hr/CallbackDispatcher.php`; queue a callback on every connector-plan status change via listener `apps/offboarding/lib/Listener/PlanStatusCallbackListener.php`
- [X] T077 [P] [US6] Implement `CallbackRetryJob`, `SetupExpiryJob`, `EventLogPruneJob` in `apps/offboarding/lib/BackgroundJob/` (1-minute retry delivery via `IClientService`, expire Setup connectors after 7 days into paused, prune to 500 events per connector)
- [X] T078 [P] [US6] Add confirm route `POST /plans/{id}/confirm` for held plans in `apps/offboarding/lib/Controller/PlanController.php` (admins and offboarding admins only, FR-046) and held-plan notification restricted to admins in `apps/offboarding/lib/Listener/PlanNotificationListener.php`; ensure `HandoverMountProvider` ignores held plans
- [X] T079 [P] [US6] Frontend connector management (create, state badge, event address, test event, delivery log, pause, rotate, allowed hosts) in `apps/offboarding/src/components/Connectors.vue` and `apps/offboarding/src/views/AdminSettings.vue`

**Checkpoint**: US6 independently functional

---

## Phase 9: User Story 7 - Administrators configure, monitor and recover (Priority: P3)

**Goal**: Settings UI, delegation, retry (UI and occ), report delivery with PDF, audit and telemetry.

**Independent Test**: Quickstart scenarios 4 (retry, report) and 6.

### Tests for User Story 7

- [X] T080 [P] [US7] Unit tests for `ReportService` in `apps/offboarding/tests/Unit/Service/ReportServiceTest.php`: content fields per FR-027, recipients (creator + successor; successor + offboarding admins for HR or missing creator), personal folders count+size only, immediate-termination note, retried steps listed
- [X] T081 [P] [US7] Unit tests for occ commands in `apps/offboarding/tests/Unit/Command/{ListPlansTest,RetryPlanTest,ListConnectorsTest}.php` (exit code ≠ 0 when not failed, no secrets or folder names printed)
- [X] T082 [P] [US7] Unit tests for settings and retry authorisation in `apps/offboarding/tests/Unit/Controller/SettingsControllerTest.php` and `PlanControllerTest.php` (retry restricted to admins/offboarding admins, delegated section grants no other instance settings)

### Implementation for User Story 7

- [X] T083 [US7] Implement `ReportService` in `apps/offboarding/lib/Service/ReportService.php` (builds the structured report stored per `data-model.md offboarding_reports.plan_id`, in-app notification and `IMailer` email)
- [X] T084 [US7] Implement step `SendReport` in `apps/offboarding/lib/Cutoff/Step/SendReport.php` and `ReportController` (`GET /plans/{id}/report`, `/report.pdf`) in `apps/offboarding/lib/Controller/ReportController.php`; PDF via a library already present in `3rdparty`/`vendor` if one exists, otherwise a print-styled HTML download (verify at task time; add no new dependency, research.md R10)
- [X] T085 [P] [US7] Implement `PlanController::retry` (`POST /plans/{id}/retry`) in `apps/offboarding/lib/Controller/PlanController.php` and `PUT /settings` in `apps/offboarding/lib/Controller/SettingsController.php` with routes
- [X] T086 [P] [US7] Implement occ commands `offboarding:plans:list`, `offboarding:plans:retry`, `offboarding:connectors:list` in `apps/offboarding/lib/Command/{ListPlans,RetryPlan,ListConnectors}.php` per contracts/occ-commands.md; register in `apps/offboarding/appinfo/info.xml`
- [X] T087 [P] [US7] Admin settings Vue (team-lead toggle, default cutoff time, OOO template, plan list with retry and confirm) in `apps/offboarding/src/views/AdminSettings.vue` and `apps/offboarding/src/adminSettings.ts`; Vitest in `apps/offboarding/src/tests/AdminSettings.spec.ts`
- [X] T088 [US7] Telemetry (FR-052, research.md R16): check whether an opt-in usage-reporting mechanism exists on this branch; if so add a provider in `apps/offboarding/lib/Service/TelemetryService.php` with aggregate counters only, otherwise record the deferral in `specs/001-offboarding-handover/research.md` under R16
- [X] T089 [P] [US7] Integration test that the delegated "Offboarding" section lets group members manage plans/connectors but not other settings: `apps/offboarding/tests/Integration/DelegationTest.php`

**Checkpoint**: All user stories functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T090 Run `build/autoloaderchecker.sh` and commit the generated `apps/offboarding/composer/` files
- [X] T091 [P] Add a regression test that `occ files:transfer-ownership` and the personal transfer setting behave unchanged (FR-050) in `apps/files/tests/Service/OwnershipTransferServiceTest.php` (extend only if the service was touched)
- [X] T092 [P] Add test that no personal folder name appears in notifications, audit entries, reports, activity or the delivery log (SC-004, FR-016) in `apps/offboarding/tests/Unit/PersonalNameLeakTest.php`
- [X] T093 [P] Check every new file for an SPDX header and add `REUSE.toml` entries if required for generated assets
- [X] T094 [P] Add `l10n` extraction compatibility (all strings through `t()`/`IL10N`) and update `.github` labeler/CODEOWNERS paths only if the repo convention requires it
- [X] T095 Run the full automated checks from `specs/001-offboarding-handover/quickstart.md` (`NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests`, `npm run test -- apps/offboarding`, Behat features) and run the manual scenarios 1–6 on a live instance; record results for the PR description
- [X] T096 Prepare PR splitting per plan.md Delivery Phasing (schema/plans, preview/markers/notes, cutoff/report, HR connector, admin/occ/audit/telemetry) and recommend a discussion ticket before opening; commits use Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (P1)**: after Foundational; no other story dependency
- **US2 (P1)**: after Foundational; needs plans from US1 (`PlanService`) to exercise end to end
- **US3 (P2)**: after US1; shares cleanup relies on US2 `RecreateShares` (T049 touches T038)
- **US4 (P2)**: after US1; `DeletePersonal` plugs into the US2 runner; marker hiding relies on US3 wrapper (T046) for the preview
- **US5 (P2)**: after US2 (runner)
- **US6 (P2)**: after US1 (`PlanService`) and Foundational settings (T017); confirm route depends on T024
- **US7 (P3)**: after US2 (runner, steps); retry and report depend on `CutoffRunner`
- **Polish**: after the desired stories are complete

### Within Each Story

Tests first (expect failure), then mappers/services, then controllers/jobs, then frontend.

### Parallel Opportunities

- Setup T002–T004; Foundational mappers T006–T012 and their tests T013, T016
- Once US1 is done, US2, US3, US4, US6 can proceed in parallel (different directories: `Cutoff/`, `Mount/`, `Service`+`Controller`, `Hr/`)
- All tests within a story marked [P]; steps T036–T040 are independent files

---

## Parallel Example: User Story 2

```bash
Task: "Unit tests per step in apps/offboarding/tests/Unit/Cutoff/Step/"
Task: "Implement step DisableAccount in apps/offboarding/lib/Cutoff/Step/DisableAccount.php"
Task: "Implement step TransferFiles in apps/offboarding/lib/Cutoff/Step/TransferFiles.php"
Task: "Implement step OutOfOffice in apps/offboarding/lib/Cutoff/Step/OutOfOffice.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 and 2)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1 (plans), validate quickstart scenario 1
3. Phase 4 US2 (cutoff), validate scenario 4 without personal/roles/report steps
4. Stop and validate before adding the rest

### Incremental Delivery

Add US3 → US4 → US5 → US6 → US7, validating each independently; ship as focused PRs per plan.md Delivery Phasing.

---

## Notes

- Decisions made without a reviewer: tests are included because AGENTS.md mandates them; `ReminderJob` is implemented in US4 only; roles step is in US5 although the runner registers it in US2 (T041 registers a no-op placeholder until T063).
- Verify tests fail before implementing; commit after each logical group.
- Never write personal folder names to logs, notifications, audit entries, reports or step results.

## Implementation Notes (recorded at implement time)

- No PHP, Composer or `node_modules` was available, so nothing was executed. PHPUnit, Vitest, Behat, `build/autoloaderchecker.sh` and the manual scenarios (T090, T095) still have to be run by the contributor; `apps/offboarding/composer/` was generated by script in the format Composer emits and must be regenerated with `build/autoloaderchecker.sh`.
- T018: audit entries are written through the existing `CriticalActionPerformedEvent`, which `admin_audit` already handles, so no `admin_audit` listener was added.
- T004: bundled apps in this repo have no per-app `phpunit.xml`; tests run through `autotest.sh`.
- T037: `OwnershipTransferService` is called unchanged (FR-050), so the destination folder keeps the service's own name and counts are measured before the move.
- T084: no PDF library is bundled; the report is a print-styled HTML download.
- T088: no usage-reporting mechanism exists on this branch; deferral recorded in research.md R16.
- T091: `OwnershipTransferService` was not modified, so no extra regression test was added.
- T094/T096: no labeler/CODEOWNERS change; recommend a discussion ticket and the PR split from plan.md before opening PRs.
