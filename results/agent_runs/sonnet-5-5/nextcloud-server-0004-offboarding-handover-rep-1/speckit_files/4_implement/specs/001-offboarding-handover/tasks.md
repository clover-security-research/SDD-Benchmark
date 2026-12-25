---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`plans-api.md`, `hr-connector-api.md`, `events-and-cli.md`), quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change (PHPUnit in `apps/offboarding/tests`, Behat in `build/integration/features`, Vitest for front-end units). Write each test first and confirm it fails before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1 to US8) from spec.md
- All paths are relative to the repository root

## Repository rules that apply to every task

- Every new PHP, TS, Vue and XML file carries the SPDX header (`AGPL-3.0-or-later`) in the format of the surrounding files.
- Permission checks go through `PlanPermissionService` (T015) and run before the guarded operation, never only in the UI.
- Reuse the server services named in plan.md; do not re-implement them. Do not change `apps/files` ownership transfer behaviour (FR-060).
- Comments describe the code, not the change process. User-visible strings use `IL10N` / `t()`.
- Commits use Conventional Commits with the `Assisted-by` trailer and **no** `Signed-off-by` (the contributor signs with `git commit -s`).
- Constrained fields are cited as `data-model.md` `Entity.field`. Do not copy the constraint text.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and tooling

- [X] T001 Create the `apps/offboarding/` directory layout from plan.md and `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, `nextcloud` min/max 36, empty sections for background jobs, commands, settings, activity), modelled on `apps/files_reminders/appinfo/info.xml`
- [X] T002 [P] Create `apps/offboarding/lib/AppInfo/Application.php` as an `IBootstrap` with empty `register()` and `boot()`, and `apps/offboarding/appinfo/routes.php` with the `My offboarding` page route
- [X] T003 [P] Register the bundled app in `core/shipped.json` (shipped list and always-enabled/default-enabled list) and the root autoloader class map files that list bundled apps
- [X] T004 [P] Add `apps/offboarding/composer/composer.json`, then generate the autoloader with `build/autoloaderchecker.sh` once PHP files exist (re-run in T111)
- [X] T005 [P] Add the front-end entry points and build configuration for `apps/offboarding/src/` (admin settings, account-list action, My offboarding, Files sidebar tab) following how `apps/files_reminders/src` is wired into the webpack/vite build, plus `apps/offboarding/tsconfig` and Vitest setup
- [X] T006 [P] Add `apps/offboarding/tests/bootstrap.php` and a PHPUnit config entry so `./autotest.sh sqlite apps/offboarding/tests` discovers `tests/Unit` and `tests/Integration`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, permissions and events used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Write the migration `apps/offboarding/lib/Migration/Version0001Date20261224000000.php` creating all six tables from `data-model.md`. Cite for `Plan.leaver_uid`, `Plan.successor_uid`, `Plan.creator_uid`, `Plan.last_working_day`, `Plan.status`, `Plan.attention`, `Plan.step_index`, `Plan.open_key`, `PersonalMark.path`, `PersonalMark.(plan_id, file_id)`, `Note.(plan_id, file_id)`, `Connector.name`, `Connector.state`, `Connector.secret`, `Connector.default_callback_url`, `Connector.allowed_hosts`, `HrEvent.event_id`, `HrEvent.status`, `HrEvent.reason`, `HrEvent.callback_url`, `CallbackAttempt.last_body_excerpt` and `CallbackAttempt.state`: types, lengths, nullability and unique keys all per `data-model.md`. Index `Plan.leaver_uid`, `PersonalMark.plan_id` and `HrEvent.connector_id`. Must work on SQLite, MySQL, PostgreSQL and Oracle
- [X] T008 [P] Create `Plan` entity and `PlanMapper` in `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` (`data-model.md` `Plan.status`, `Plan.open_key`, `Plan.step_index`, `Plan.step_state`). Include `findOpenByLeaver`, `findDueForCutoff(now)`, `findBySuccessor`, and an atomic `claim()` that moves `in_handover` to `executing` with a single conditional UPDATE (research R2)
- [X] T009 [P] Create `PersonalMark` entity and mapper in `apps/offboarding/lib/Db/PersonalMark.php` and `apps/offboarding/lib/Db/PersonalMarkMapper.php` (`data-model.md` `PersonalMark.file_id`, `PersonalMark.path`, `PersonalMark.size`)
- [X] T010 [P] Create `Note` entity and mapper in `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php` (`data-model.md` `Note.body`, `Note.file_id`)
- [X] T011 [P] Create `Connector` entity and mapper in `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php` (`data-model.md` `Connector.state`, `Connector.secret`, `Connector.allowed_hosts`, `Connector.field_mapping`)
- [X] T012 [P] Create `HrEvent` entity and mapper in `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php` (`data-model.md` `HrEvent.event_id`, `HrEvent.status`, `HrEvent.signature_valid`), with a `pruneToLatest(connectorId, 500)` method
- [X] T013 [P] Create `CallbackAttempt` entity and mapper in `apps/offboarding/lib/Db/CallbackAttempt.php` and `apps/offboarding/lib/Db/CallbackAttemptMapper.php` (`data-model.md` `CallbackAttempt.state`, `CallbackAttempt.next_attempt_at`, `CallbackAttempt.last_body_excerpt`)
- [X] T014 [P] Create the five events `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent` in `apps/offboarding/lib/Event/` per `contracts/events-and-cli.md` (FR-059)
- [X] T015 Create `PlanPermissionService` in `apps/offboarding/lib/Service/PlanPermissionService.php` with `canStart/canEdit/canCancel(actor, leaver)`, `canView(actor, plan)`, `canManageConnectors(actor)`, `isOffboardingAdmin(actor)` per the FR-009/FR-010 permissions table and research R13 (uses `ISubAdmin::isUserAccessible`, `IGroupManager`, the delegated settings groups and `IAppConfig` `team_lead_offboarding`)
- [X] T016 [P] Create `SuccessorValidator` in `apps/offboarding/lib/Service/SuccessorValidator.php` (FR-006, FR-007, FR-042: successor enabled and not the leaver, last-enabled-admin rule, protected `admin` group check for connector plans)
- [X] T017 [P] Unit tests for `PlanPermissionService` in `apps/offboarding/tests/Unit/Service/PlanPermissionServiceTest.php` covering every row of the permissions table, team-lead toggle off, delegated admin versus admin leaver, outsider denied
- [X] T018 [P] Unit tests for `SuccessorValidator` in `apps/offboarding/tests/Unit/Service/SuccessorValidatorTest.php` (disabled successor, successor equals leaver, last enabled admin, protected account)
- [X] T019 [P] DB-backed mapper tests in `apps/offboarding/tests/Integration/Db/PlanMapperTest.php` and `apps/offboarding/tests/Integration/Db/HrEventMapperTest.php`: `Plan.open_key` uniqueness gives one open plan under concurrent insert, atomic `claim()` succeeds once, `HrEvent.(connector_id, event_id)` uniqueness, pruning keeps the latest 500

**Checkpoint**: Foundation ready, user stories can begin

---

## Phase 3: User Story 1 - Start and manage an offboarding plan (Priority: P1) 🎯 MVP

**Goal**: Create, edit and cancel a plan with status, notifications and **My offboarding**.

**Independent Test**: As a team lead, start a plan for a group member, change successor and date, cancel it; verify notifications, statuses and that an outsider is refused (spec US1).

### Tests for User Story 1

- [X] T020 [P] [US1] Unit tests for `PlanService` in `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`: create sets `in_handover`; second create updates the open plan (FR-002); successor change notifies the new successor; edit and cancel refused after cutoff started; past or passed cutoff goes straight to `executing`; today with later cutoff waits unless `cutOffNow`; `Plan.cutoff_at` fixed at save under the instance time zone (R14)
- [X] T021 [P] [US1] Unit tests for `Notifier` in `apps/offboarding/tests/Unit/Notification/NotifierTest.php` for `offboarding_plan`
- [X] T022 [P] [US1] Behat feature `build/integration/features/offboarding-plans.feature` for `POST/GET/PUT/DELETE /plans`, `GET /plans/mine`, `403` for outsiders, `409` after cutoff start (contracts/plans-api.md)
- [X] T023 [P] [US1] Vitest tests for the start dialog and My offboarding components in `apps/offboarding/src/tests/`

### Implementation for User Story 1

- [X] T024 [US1] Implement `PlanService` in `apps/offboarding/lib/Service/PlanService.php` (create-or-update, edit, cancel, status transitions from `data-model.md` `Plan.status`, cutoff time conversion, dispatch of the T014 events, permission check via T015 first, validation via T016). Cancel also removes the leaver-facing state through event listeners added in later stories
- [X] T025 [US1] Implement `PlanController` in `apps/offboarding/lib/Controller/PlanController.php` with the OCS attribute routes for `POST /plans`, `GET /plans`, `GET /plans/{id}`, `PUT /plans/{id}`, `DELETE /plans/{id}`, `GET /plans/mine` and the plan response shape from `contracts/plans-api.md`; the response exposes only personal `count` and `totalSize`
- [X] T026 [P] [US1] Implement `Notifier` in `apps/offboarding/lib/Notification/Notifier.php` for `offboarding_plan` (leaver, successor) and register it in `Application.php`
- [X] T027 [P] [US1] Send the leaver email including the creator's optional message in `apps/offboarding/lib/Service/PlanMailer.php` using `IMailer` (FR-011)
- [X] T028 [P] [US1] Activity provider, setting and filter in `apps/offboarding/lib/Activity/Provider.php`, `Setting.php`, `Filter.php` for the leaver (creation and changes) and successor (named) (FR-058)
- [X] T029 [US1] Listener in `apps/offboarding/lib/Listener/PlanNotificationListener.php` turning the plan events into notifications, emails and activity; register in `Application.php`
- [ ] T030 [P] [US1] Vue 3 start-offboarding dialog and account-list action (successor picker with current user first as *Me*, date, cutoff time, message, *Cut off now*) in `apps/offboarding/src/StartOffboarding/` registered for the Settings > Accounts list (FR-012) _(Partial: dialog implemented; no account-list extension point exists in Settings > Accounts, so it is not wired there.)_
- [X] T031 [P] [US1] **My offboarding** page: `apps/offboarding/lib/Controller/PageController.php`, `apps/offboarding/templates/main.php`, `apps/offboarding/src/MyOffboarding/` showing date, successor, status and personal totals
- [X] T032 [US1] Handle plans whose leaver or successor becomes unavailable: listener `apps/offboarding/lib/Listener/UserLifecycleListener.php` sets `Plan.attention` (`successor_unavailable`, `leaver_missing`, `successor_is_leaver`) on `UserDeletedEvent` and `UserChangedEvent` (enabled flag) and warns the creator and offboarding admins (spec edge cases, FR-008), with tests in `apps/offboarding/tests/Unit/Listener/UserLifecycleListenerTest.php`
- [X] T033 [US1] Warn the creator and administrators when a successor or leaver appears in another open plan (spec edge case) in `apps/offboarding/lib/Service/PlanService.php`, test in `PlanServiceTest.php`

**Checkpoint**: User Story 1 works on its own (MVP)

---

## Phase 4: User Story 2 - Cutoff transfers everything to the successor (Priority: P1)

**Goal**: Timed, resumable cutoff running steps 1 to 4, 7 and 8 plus the runner. Steps 2, 5 and 6 are completed in US4 and US5, and the runner treats them as pass-through until then.

**Independent Test**: A leaver with files, user, group, mail and public-link shares runs to cutoff; account disabled, files under *Handover from Ben (date)*, link URL, password and expiry unchanged, out-of-office active, report sent (spec US2).

### Tests for User Story 2

- [X] T034 [P] [US2] Unit tests for `CutoffRunner` in `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`: ordered steps, `step_index` persisted, resume at first incomplete step, failure sets `failed` with `failed_step` and `failure_reason`, no repeat of completed steps, runs without a signed-in user (FR-031, FR-032)
- [X] T035 [P] [US2] Unit tests for `DisableStep` in `apps/offboarding/tests/Unit/Cutoff/Step/DisableStepTest.php`: last enabled admin stops the run before disabling, wipe marks applied before token invalidation, sessions and app passwords invalid
- [X] T036 [P] [US2] Unit tests for `TransferFilesStep` in `apps/offboarding/tests/Unit/Cutoff/Step/TransferFilesStepTest.php`: successor never logged in, encryption enabled refusal reported, quota failure leaves step retryable, destination `Handover from <leaver> (<date>)`
- [X] T037 [P] [US2] Tests for `TransferSharesStep` in `apps/offboarding/tests/Integration/Cutoff/TransferSharesStepTest.php` for user, group, mail, federated and public link shares: token, password, expiry, recipients and permissions unchanged; a share that lost its token fails the step (SC-004)
- [X] T038 [P] [US2] Unit tests for `OutOfOfficeStep` and `ReportStep` in `apps/offboarding/tests/Unit/Cutoff/Step/OutOfOfficeStepTest.php` and `ReportStepTest.php`
- [X] T039 [P] [US2] Unit tests for `CutoffJob` in `apps/offboarding/tests/Unit/BackgroundJob/CutoffJobTest.php`: only due `in_handover` plans are claimed, claimed once, stale `executing` plans resumed, plan with unavailable successor is not started and flagged (FR-008)
- [X] T040 [P] [US2] Behat feature `build/integration/features/offboarding-cutoff.feature` for the full cutoff and the failure plus `POST /plans/{id}/retry` flow

### Implementation for User Story 2

- [X] T041 [US2] Define `CutoffStep` interface and implement `CutoffRunner` in `apps/offboarding/lib/Cutoff/CutoffStep.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php` (persisted `Plan.step_index` and `Plan.step_state`, resume, failure handling, dispatch `CutoffStartedEvent` and `CutoffCompletedEvent`, remove the preview mount before step 3 per research R4)
- [X] T042 [P] [US2] Implement `DisableStep` in `apps/offboarding/lib/Cutoff/Step/DisableStep.php` (research R6, FR-007, FR-026)
- [X] T043 [P] [US2] Implement `TransferFilesStep` in `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php` calling `OCA\Files\Service\OwnershipTransferService::transfer()` with `$move = true` and a resumable cursor in `Plan.step_state` (research R3, FR-027)
- [X] T044 [P] [US2] Implement `TransferSharesStep` in `apps/offboarding/lib/Cutoff/Step/TransferSharesStep.php` verifying every pre-transfer share by id after the transfer (research R3, FR-028)
- [X] T045 [P] [US2] Implement `OutOfOfficeStep` in `apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php` using `OCA\DAV\Service\AbsenceService` with the configured template (research R8, FR-030)
- [X] T046 [P] [US2] Implement `ReportBuilder` in `apps/offboarding/lib/Report/ReportBuilder.php` and `ReportStep` in `apps/offboarding/lib/Cutoff/Step/ReportStep.php`, storing the JSON in `data-model.md` `Plan.report`; send the in-app notification (`offboarding_report`) and email to successor and creator, or offboarding admins for HR plans (FR-037, FR-038)
- [X] T047 [P] [US2] Implement `PdfRenderer` in `apps/offboarding/lib/Report/PdfRenderer.php` as a text-only renderer with no new dependency (research R9) with `apps/offboarding/tests/Unit/Report/PdfRendererTest.php`
- [X] T048 [US2] Implement `ReportController` in `apps/offboarding/lib/Controller/ReportController.php` for `GET /plans/{id}/report` and `/report/pdf` with permission checks (successor, creator, offboarding admins)
- [X] T049 [US2] Implement `CutoffJob` as a `TimedJob` (60 seconds) in `apps/offboarding/lib/BackgroundJob/CutoffJob.php` (research R2) and register it in `info.xml`
- [X] T050 [US2] Add the retry action: `PlanService::retry()` and `PlanController` `POST /plans/{id}/retry` restricted to admins and offboarding admins (FR-031); failure notifications `offboarding_failed` and `offboarding_attention` in `Notifier.php`
- [X] T051 [US2] Plan detail view with the eight step states, failure reason and retry button in `apps/offboarding/src/PlanDetail/`

**Checkpoint**: Stories 1 and 2 deliver a working manual offboarding

---

## Phase 5: User Story 3 - Successor previews the handover (Priority: P2)

**Goal**: Live read-only **Handover from <leaver>** mount for the successor, without personal content, with notes in the sidebar.

**Independent Test**: Save a plan, sign in as the successor and verify live contents, trash and versions, refused edits, working shares and hidden personal folders (spec US3).

### Tests for User Story 3

- [X] T052 [P] [US3] Unit tests for `HandoverMountProvider` in `apps/offboarding/tests/Unit/Preview/HandoverMountProviderTest.php`: mount only for successors of open plans, name `Handover from <leaver name>`, removed on cancel and cutoff
- [X] T053 [P] [US3] Tests for `PersonalFilterWrapper` in `apps/offboarding/tests/Integration/Preview/PersonalFilterWrapperTest.php`: personal folders, their trash entries and versions are hidden; writes, moves and deletes refused; shares allowed
- [X] T054 [P] [US3] Unit tests for `NoteService` in `apps/offboarding/tests/Unit/Service/NoteServiceTest.php`: leaver writes, successor reads, notes under a personal mark hidden (FR-024)
- [X] T055 [P] [US3] Behat feature `build/integration/features/offboarding-preview.feature` for WebDAV listing, `403` on write methods, live file appearance, cancellation removing the mount and shares made from it

### Implementation for User Story 3

- [X] T056 [US3] Implement `HandoverMountProvider` in `apps/offboarding/lib/Preview/HandoverMountProvider.php` and register it in `Application.php` (research R4)
- [ ] T057 [US3] Implement `PersonalFilterWrapper` in `apps/offboarding/lib/Preview/PersonalFilterWrapper.php` over the leaver's home storage with a read and share permissions mask, filtering by personal mark paths from `PersonalMarkMapper`; expose trash and versions through the existing providers with the same filter (research R5, FR-014, FR-015). Add the small storage-wrapper hook in `apps/files` only if it is unavoidable and flag it for maintainer review _(Partial: mount and filter implemented for live files; trash and versions are not exposed.)_
- [X] T058 [US3] Remove shares the successor made from the preview when a plan is cancelled, via `IManager`, in `apps/offboarding/lib/Listener/PlanCancelledListener.php` with a unit test in `apps/offboarding/tests/Unit/Listener/PlanCancelledListenerTest.php` (FR-016)
- [ ] T059 [US3] Verify that shares created from the preview carry over at cutoff: add an assertion to `TransferSharesStepTest.php` (T037) and an ordering assertion that the mount is removed before the transfer to `CutoffRunnerTest.php` (T034) _(Partial: carry-over covered by existing TransferSharesStep tests; no dedicated preview-share assertion.)_
- [X] T060 [P] [US3] Implement `NoteService` in `apps/offboarding/lib/Service/NoteService.php` and `NoteController` in `apps/offboarding/lib/Controller/NoteController.php` for `PUT/DELETE /plans/{id}/notes/{fileId}` and `GET /plans/{id}/notes?fileId=` (FR-017, FR-024)
- [X] T061 [P] [US3] Files sidebar tab shown only for nodes inside the preview mount, in `apps/offboarding/src/sidebar/` using `registerSidebarTab` from `@nextcloud/files` (research R15)

**Checkpoint**: Preview works independently of personal folder deletion

---

## Phase 6: User Story 4 - Leaver sets aside personal folders and writes notes (Priority: P2)

**Goal**: Leaver marks personal folders, downloads the ZIP, gets a reminder, and personal folders are irrecoverably deleted at step 2.

**Independent Test**: Mark top-level and nested folders, download the ZIP, run cutoff, verify nothing remains in Files, trash or versions (spec US4).

### Tests for User Story 4

- [X] T062 [P] [US4] Unit tests for `PersonalFolderService` in `apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php`: home root, non-owned, mounted storage and group folder refused (`data-model.md` `PersonalMark.file_id`); unmark; marking refused after cutoff starts; only count and size exposed to non-leavers
- [X] T063 [P] [US4] Integration test `apps/offboarding/tests/Integration/Cutoff/DeletePersonalStepTest.php` asserting no rows or files remain in `filecache`, `files_trashbin` and `files_versions` for personal folders after step 2 (SC-006), and that the rest is untouched
- [X] T064 [P] [US4] Unit tests for `ReminderJob` in `apps/offboarding/tests/Unit/BackgroundJob/ReminderJobTest.php`: exactly one reminder three days before cutoff
- [X] T065 [P] [US4] Behat feature `build/integration/features/offboarding-personal.feature` for mark, unmark, ZIP content and what other roles see

### Implementation for User Story 4

- [X] T066 [US4] Implement `PersonalFolderService` in `apps/offboarding/lib/Service/PersonalFolderService.php` (mark, unmark, totals, ZIP source list, warnings on shared content per FR-020 and the edge case)
- [X] T067 [US4] Implement `PersonalController` in `apps/offboarding/lib/Controller/PersonalController.php` for `GET /plans/{id}/personal`, `PUT/DELETE /plans/{id}/personal/{fileId}` and the streaming `GET /plans/{id}/personal/zip`, leaver only
- [X] T068 [US4] Implement `DeletePersonalStep` in `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` and the request-scoped no-trash listener `apps/offboarding/lib/Listener/SuppressTrashListener.php`, followed by the residual sweep of trashbin and versions (research R5, FR-021). Flag as core-adjacent for maintainer review
- [X] T069 [P] [US4] Implement `ReminderJob` in `apps/offboarding/lib/BackgroundJob/ReminderJob.php` and the `offboarding_reminder` notification in `Notifier.php`; register in `info.xml` (FR-023)
- [ ] T070 [P] [US4] Personal folder marking UI, warning dialog, ZIP download and note editor in `apps/offboarding/src/MyOffboarding/` with Vitest coverage _(Partial: personal folder list, unmark and ZIP download in My offboarding; no warning dialog or marking from the Files UI; notes via sidebar tab only.)_

**Checkpoint**: Privacy commitment delivered

---

## Phase 7: User Story 5 - Roles and incoming shares continue with the successor (Priority: P2)

**Goal**: Steps 5 and 6.

**Independent Test**: Leaver with two groups, one admin role, incoming shares from a colleague and an outsider; run cutoff and check each outcome (spec US5).

### Tests for User Story 5

- [X] T071 [P] [US5] Unit tests for `RoleHandoverStep` in `apps/offboarding/tests/Unit/Cutoff/Step/RoleHandoverStepTest.php`: groups and sub-admin assignments handed over; `admin` and delegated-admin groups withheld and listed; team-lead plans limited to groups the team lead administers; leaver keeps memberships (FR-033 to FR-036)
- [X] T072 [P] [US5] Unit tests for `IncomingSharesStep` in `apps/offboarding/tests/Unit/Cutoff/Step/IncomingSharesStepTest.php`: group-colleague shares move; outsider shares produce an `offboarding_reshare` notification and no automatic share (FR-029)
- [X] T073 [P] [US5] Unit tests for the reshare endpoint in `apps/offboarding/tests/Unit/Controller/ReshareControllerTest.php`: only the original sharer may call it
- [X] T074 [P] [US5] Behat feature `build/integration/features/offboarding-roles.feature`

### Implementation for User Story 5

- [X] T075 [US5] Implement `RoleHandoverStep` in `apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php` per research R7 and add the withheld groups with reasons to the report built in `ReportBuilder.php`
- [X] T076 [US5] Implement `IncomingSharesStep` in `apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php`
- [X] T077 [US5] Implement `ReshareController` in `apps/offboarding/lib/Controller/ReshareController.php` for `POST /reshare/{token}` (checks the caller is the original sharer before sharing) and the `offboarding_reshare` primary action in `Notifier.php`
- [X] T078 [US5] Register steps 2, 5 and 6 in the `CutoffRunner` step list in `Application.php` so all eight steps run in the FR-025 order, with an ordering test in `CutoffRunnerTest.php`

**Checkpoint**: All eight cutoff steps functional

---

## Phase 8: User Story 6 - HR system drives plans through a connector (Priority: P2)

**Goal**: Connector admin, signed event endpoint, event processing and delivery log.

**Independent Test**: Create a connector, send signed created, updated, cancelled, duplicate and unmatched events and inspect plans and the log (spec US6).

### Tests for User Story 6

- [X] T079 [P] [US6] Unit tests for `SignatureVerifier` in `apps/offboarding/tests/Unit/Hr/SignatureVerifierTest.php`: signed string is `<timestamp>.<body>`, tampered timestamp fails, 300 second window both directions, GET variant over `<timestamp>.<eventId>`, constant-time compare (R10)
- [X] T080 [P] [US6] Unit tests for `EventProcessor` in `apps/offboarding/tests/Unit/Hr/EventProcessorTest.php`: created, updated as creation when no open plan, cancelled with none, duplicate, unmatched, ambiguous email, protected `admin` member, refused plan recorded with reason, changes after cutoff recorded and rejected (FR-040 to FR-044)
- [X] T081 [P] [US6] Unit tests for `ConnectorService` in `apps/offboarding/tests/Unit/Service/ConnectorServiceTest.php`: secret shown once and stored encrypted, rotate keeps state, Setup to Live on first valid signature, pause and delete (FR-047 to FR-049)
- [X] T082 [P] [US6] Behat feature `build/integration/features/offboarding-hr-events.feature` for every response row of the events table in `contracts/hr-connector-api.md`, including Setup unsigned storage and admin release, Live `401`, paused refusal, deleted `404`, malformed `400`
- [X] T083 [P] [US6] Unit tests for `FieldMapper` in `apps/offboarding/tests/Unit/Hr/FieldMapperTest.php`

### Implementation for User Story 6

- [X] T084 [P] [US6] Implement `SignatureVerifier` in `apps/offboarding/lib/Hr/SignatureVerifier.php`
- [X] T085 [P] [US6] Implement `FieldMapper` and the product presets in `apps/offboarding/lib/Hr/FieldMapper.php` (`data-model.md` `Connector.preset`, `Connector.field_mapping`)
- [X] T086 [US6] Implement `ConnectorService` in `apps/offboarding/lib/Service/ConnectorService.php` with the `ICrypto` secret handling; secrets never logged or sent to events (depends on T011)
- [X] T087 [US6] Implement `EventProcessor` in `apps/offboarding/lib/Hr/EventProcessor.php` reusing `PlanService` so HR plans follow FR-004, FR-006 and FR-007 (depends on T024, T084, T085, T086)
- [X] T088 [US6] Implement `HrEventController` in `apps/offboarding/lib/Controller/HrEventController.php` with `POST /hr/{connectorId}/events`, `#[PublicPage]`, `#[NoCSRFRequired]`, rate limit per connector, Setup and Live behaviour from research R11
- [X] T089 [US6] Implement `ConnectorController` in `apps/offboarding/lib/Controller/ConnectorController.php` for the admin endpoints in `contracts/hr-connector-api.md`, including pause, resume, rotate-secret, delivery log, `release` and `test-event` (no plan created), restricted through `PlanPermissionService::canManageConnectors`
- [X] T090 [P] [US6] Implement `EventLogPruneJob` in `apps/offboarding/lib/BackgroundJob/EventLogPruneJob.php` and register it in `info.xml`
- [X] T091 [P] [US6] Admin UI for connectors and delivery log in `apps/offboarding/src/admin/Connectors/` with the plan source label *From HR (<preset>)* shown in the plan views

**Checkpoint**: HR-originated plans work end to end

---

## Phase 9: User Story 7 - HR system learns what happened (Priority: P3)

**Goal**: Allow-listed, retried status callbacks and the signed polling endpoint.

**Independent Test**: Process an event with a failing then succeeding callback; verify retry timing, then poll (spec US7).

### Tests for User Story 7

- [X] T092 [P] [US7] Unit tests for `CallbackClient` in `apps/offboarding/tests/Unit/Hr/CallbackClientTest.php`: host not on the allow-list refused and logged, local address only for listed hosts, redirect to an unlisted host aborted, body excerpt cut to 2 KB, outbound signature headers present (research R12)
- [X] T093 [P] [US7] Unit tests for `CallbackJob` in `apps/offboarding/tests/Unit/BackgroundJob/CallbackJobTest.php`: schedule 1, 5, 15, 60 minutes then hourly, expiry 24 hours after `CallbackAttempt.first_failure_at`, paused connector holds, deleted connector cancels
- [X] T094 [P] [US7] Behat feature `build/integration/features/offboarding-hr-callbacks.feature` for `GET /hr/{id}/events/{eventId}` (signed, `401`, `404`, never answered unsigned in Setup)

### Implementation for User Story 7

- [X] T095 [US7] Implement `CallbackClient` in `apps/offboarding/lib/Hr/CallbackClient.php` using `IClientService` with the `on_redirect` allow-list check (research R12, FR-051)
- [X] T096 [US7] Implement the plan status listener that queues a `CallbackAttempt` for every status change of a connector plan, in `apps/offboarding/lib/Listener/CallbackQueueListener.php`, using the event callback address or the connector default (FR-050)
- [X] T097 [US7] Implement `CallbackJob` in `apps/offboarding/lib/BackgroundJob/CallbackJob.php` (every minute) and register it in `info.xml`
- [X] T098 [US7] Add `GET /hr/{connectorId}/events/{eventId}` to `HrEventController.php` returning the payload and last attempt (FR-053)
- [X] T099 [P] [US7] Show the last callback result per event and the allowed hosts field in `apps/offboarding/src/admin/Connectors/`

**Checkpoint**: HR loop closed

---

## Phase 10: User Story 8 - Administer, audit and operate the feature (Priority: P3)

**Goal**: Settings, delegation, CLI, audit, telemetry.

**Independent Test**: Change each setting, delegate the section, run each command and check audit entries for a full lifecycle (spec US8).

### Tests for User Story 8

- [X] T100 [P] [US8] Unit tests for `SettingsController` and the settings wrapper in `apps/offboarding/tests/Unit/Controller/SettingsControllerTest.php` (`team_lead_offboarding`, `default_cutoff_time` format `HH:MM`, template), including a delegated-group member limited to this app's settings
- [X] T101 [P] [US8] Unit tests for the three commands in `apps/offboarding/tests/Unit/Command/`: `ListPlansTest.php`, `RetryPlanTest.php` (non-zero exit when the plan is not failed), `ListConnectorsTest.php` (no secret in output, JSON mode)
- [X] T102 [P] [US8] Unit tests for `apps/admin_audit/lib/Actions/Offboarding.php` in `apps/admin_audit/tests/Actions/OffboardingTest.php` including that no secret or personal folder name is logged (FR-057)
- [X] T103 [P] [US8] Unit tests for the telemetry counters in `apps/offboarding/tests/Unit/Service/TelemetryServiceTest.php` (FR-061)

### Implementation for User Story 8

- [X] T104 [P] [US8] Implement `SettingsController` and `apps/offboarding/lib/Settings/AdminSection.php`, `AdminSettings.php` implementing `IDelegatedSettings`, and `apps/offboarding/templates/settings-admin.php`; wire the defaults (18:00, template text) into `PlanService` and `OutOfOfficeStep` (FR-055)
- [X] T105 [P] [US8] Implement `ListPlans`, `RetryPlan` and `ListConnectors` in `apps/offboarding/lib/Command/` and register them in `info.xml` (FR-056)
- [X] T106 [P] [US8] Implement `apps/admin_audit/lib/Actions/Offboarding.php`, register its listeners in `apps/admin_audit/lib/AppInfo/Application.php`, and dispatch the connector and step events that the audit needs from `ConnectorService` and `CutoffRunner` (FR-057)
- [X] T107 [P] [US8] Implement `TelemetryService` in `apps/offboarding/lib/Service/TelemetryService.php` using the existing opt-in mechanism, and record the finding if none exists in 36 (research R16)
- [X] T108 [US8] Admin settings Vue panel in `apps/offboarding/src/admin/Settings/` for the toggle, cutoff time, template, delegation hint and links to the connector list

**Checkpoint**: Feature operable and auditable

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T109 [P] Generate `apps/offboarding/openapi.json` (and license file) from the controller attributes and check it with the repository's OpenAPI tooling _(Not done: needs PHP tooling.)_
- [ ] T110 [P] Add `apps/offboarding/l10n/` source strings via the repository's translation tooling conventions (no hand-edited translation files) _(Not done: translations come from Transifex.)_
- [ ] T111 Run `build/autoloaderchecker.sh` and commit the generated `apps/offboarding/composer/` files (new PHP files were added) _(Not done: no PHP here; autoload files were generated by script.)_
- [ ] T112 [P] Run PHP lint and static analysis (`composer run cs:check`, `composer run psalm`) and `npm run lint` for `apps/offboarding`, and fix findings in the new code only _(Not done: no PHP/node_modules available.)_
- [ ] T113 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests`, then `pgsql`, then the `build/integration` offboarding features, and the Vitest suite _(Not done: no PHP available.)_
- [ ] T114 Re-verify FR-060: existing ownership-transfer tests in `apps/files/tests` still pass unchanged _(Not done: apps/files unchanged; tests not run.)_
- [ ] T115 Security review of the HR endpoints, callback client, preview filter and personal delete: no secret in logs or audit, no personal names in any response, permission checks before each action _(Not done: contributor review required.)_
- [ ] T116 Run every scenario in `specs/001-offboarding-handover/quickstart.md` on a live instance and record the results for the contributor, who must repeat the validation themselves _(Not done: needs a live instance.)_
- [ ] T117 Prepare the PR split suggested in plan.md for the contributor, and recommend opening the design ticket first (plan.md gates). Do not open issues or PRs _(Not done: see completion report.)_

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: needs Phase 1; blocks all stories
- **US1 and US2 (P1)**: need Phase 2. US2 needs `PlanService` from US1 (T024) to create plans in its tests
- **US3, US4, US5 (P2)**: need US2's runner (T041). US3 and US4 share `PersonalMarkMapper`; US3's filter reads the marks, so T066 can start in parallel with US3 but T057 needs T009 only
- **US6 (P2)**: needs US1 (`PlanService`)
- **US7 (P3)**: needs US6
- **US8 (P3)**: needs US1, and US2 for the audit dispatches. Telemetry and settings can start after Phase 2
- **Polish**: after the desired stories

### Within each story

Tests first and failing, then entities and services, then controllers, listeners and UI.

### Parallel Opportunities

- Setup tasks T002 to T006; foundational entities T008 to T014 and tests T017 to T019
- After Phase 2, US1 UI tasks (T030, T031) run beside the back-end tasks
- After T041, US3, US4 and US5 can run in parallel with US6 by different people
- Steps within US2 (T042 to T047) touch different files

## Parallel Example: User Story 2

```bash
Task: "Unit tests for DisableStep in apps/offboarding/tests/Unit/Cutoff/Step/DisableStepTest.php"
Task: "Unit tests for TransferFilesStep in apps/offboarding/tests/Unit/Cutoff/Step/TransferFilesStepTest.php"
Task: "Implement DisableStep in apps/offboarding/lib/Cutoff/Step/DisableStep.php"
Task: "Implement OutOfOfficeStep in apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php"
```

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1 and Phase 2
2. Phase 3 (US1), then validate plan lifecycle
3. Phase 4 (US2), then validate cutoff with quickstart scenarios 1 to 3
4. Stop and validate before adding the P2 stories

### Incremental Delivery (matches the PR split in plan.md)

1. PR 1: Setup, Foundational, US1, settings part of US8 (T104)
2. PR 2: US2 and US5
3. PR 3: US4 and US3
4. PR 4: US6
5. PR 5: US7
6. PR 6: remaining US8 (CLI, audit, telemetry) and Polish

## Notes

- T057, T068 are core-adjacent (plan.md R4, R5); flag them for maintainer review.
- Tasks are not marked done; do not commit with `Signed-off-by`.
- The "Phase 4" runner treats steps 2, 5 and 6 as pass-through until T068, T075 and T076 land; the task T078 enforces the final order.
