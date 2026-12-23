---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/hr-api.md

**Tests**: Included because the repository requires behavior-focused tests for logic changes and the plan specifies PHPUnit and Vitest coverage.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation of each story after shared prerequisites are complete.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the same phase because it uses separate files and has no incomplete-task dependency
- **[Story]**: User story label from `spec.md`
- Every implementation and test task names its target file path

## Path Conventions

- Bundled app source: `apps/offboarding/`
- Narrow integration seams: `apps/files/`, `apps/files_trashbin/`, `apps/files_versions/`, and `apps/dav/`
- Feature acceptance scenarios: `specs/001-offboarding-handover/quickstart.md`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the app boundary and resolve the cross-subsystem design gate before implementation.

- [X] T001 Record provisional Files preview/transfer and DAV out-of-office seams, share-transfer semantics, PDF dependency decision, and telemetry integration point in `specs/001-offboarding-handover/research.md`; explicitly note that maintainer approval was unavailable
- [X] T002 [P] Create the bundled app metadata and namespace registration in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/AppInfo/Application.php`
- [X] T003 [P] Register the app's navigation and delegated administration entry in `apps/offboarding/appinfo/app.php` and `apps/offboarding/lib/Settings/Admin.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence, authorization, API conventions, and job registration required by all stories.

**Checkpoint**: Complete T001-T007 before beginning user-story implementation. T001 is a design gate for the Files and DAV integration tasks.

- [X] T004 Create the initial app database migration and migration registration in `apps/offboarding/lib/Migration/Version3600Date20261222000000.php` and `apps/offboarding/appinfo/info.xml`
- [X] T005 [P] Add shared OCS response, error, and pagination definitions to `apps/offboarding/openapi.json`
- [X] T006 [P] Add the shared permission service and unit coverage in `apps/offboarding/lib/Service/PermissionService.php` and `apps/offboarding/tests/Unit/Service/PermissionServiceTest.php`; enforce instance-admin, offboarding-admin, delegated-user-admin, and scoped team-lead access server-side before protected actions
- [X] T007 Register `DuePlanJob`, `PersonalFolderReminderJob`, and `CallbackRetryJob` in `apps/offboarding/lib/BackgroundJob/DuePlanJob.php`, `apps/offboarding/lib/BackgroundJob/PersonalFolderReminderJob.php`, `apps/offboarding/lib/BackgroundJob/CallbackRetryJob.php`, and `apps/offboarding/appinfo/info.xml`

---

## Phase 3: User Story 1 - Plan a colleague’s departure (Priority: P1) 🎯 MVP

**Goal**: Allow authorized managers to create, view, change, and cancel one scheduled plan per leaver, with correct cutoff semantics and notices.

**Independent Test**: Create a plan as an authorized scoped manager and verify the leaver and enabled successor see the right details and receive notices; edit and cancel before cutoff; verify unauthorized, disabled-successor, self-successor, duplicate-open-plan, and immediate-date cases.

### Tests for User Story 1

- [X] T008 [P] [US1] Add plan lifecycle, date/time, immediate-cutoff, duplicate-open-plan, and concurrent transition tests in `apps/offboarding/tests/Unit/Service/PlanServiceTest.php` and `apps/offboarding/tests/Unit/Service/CutoffTimeServiceTest.php`
- [X] T009 [P] [US1] Add plan authorization and enabled-successor rejection tests in `apps/offboarding/tests/Unit/Service/PermissionServiceTest.php`
- [X] T010 [P] [US1] Add OCS plan create/update/cancel and scoped-read controller tests in `apps/offboarding/tests/Integration/Controller/PlansControllerTest.php`

### Implementation for User Story 1

- [X] T011 [US1] Implement `OffboardingPlan` and `ActiveLeaverPlan` entities, mappers, and migration constraints in `apps/offboarding/lib/Db/OffboardingPlan.php`, `apps/offboarding/lib/Db/OffboardingPlanMapper.php`, `apps/offboarding/lib/Db/ActiveLeaverPlan.php`, `apps/offboarding/lib/Db/ActiveLeaverPlanMapper.php`, and `apps/offboarding/lib/Migration/Version3600Date20261222000000.php`; use `data-model.md` as canonical for `OffboardingPlan.id`, `OffboardingPlan.leaver_uid`, `OffboardingPlan.successor_uid`, `OffboardingPlan.creator_uid`, `OffboardingPlan.connector_id`, `OffboardingPlan.source`, `OffboardingPlan.last_working_day`, `OffboardingPlan.cutoff_local_time`, `OffboardingPlan.instance_timezone`, `OffboardingPlan.cutoff_at`, `OffboardingPlan.status`, `OffboardingPlan.created_at`, `OffboardingPlan.updated_at`, `OffboardingPlan.cutoff_started_at`, `OffboardingPlan.completed_at`, `OffboardingPlan.version`, `ActiveLeaverPlan.leaver_uid`, `ActiveLeaverPlan.plan_id`, and `ActiveLeaverPlan.created_at`
- [X] T012 [US1] Implement serialized plan create/update/cancel, active-leaver occupancy, successor validation, instance-timezone cutoff calculation, and same-day/past immediate execution in `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Service/CutoffTimeService.php`
- [X] T013 [US1] Add authenticated plan CRUD, plan detail, successor-picker, and manager-scope routes in `apps/offboarding/lib/Controller/PlansController.php` and `apps/offboarding/appinfo/routes.php`
- [X] T014 [US1] Add plan and administration endpoint schemas to `apps/offboarding/openapi.json`
- [X] T015 [P] [US1] Implement the plan creation, editing, cancellation, status, and successor selection views in `apps/offboarding/src/views/PlanForm.vue`, `apps/offboarding/src/views/PlanDetails.vue`, and `apps/offboarding/src/services/plans.ts`
- [X] T016 [US1] Add configurable default cutoff time, team-lead plan-start setting, and offboarding-admin group configuration in `apps/offboarding/lib/Settings/Admin.php`, `apps/offboarding/lib/Service/SettingsService.php`, and `apps/offboarding/src/views/AdminSettings.vue`
- [X] T017 [US1] Implement leaver/successor plan visibility and in-app plus email notifications for creation, material changes, and successor assignment in `apps/offboarding/lib/Notification/Notifier.php`, `apps/offboarding/lib/Service/PlanNotificationService.php`, and `apps/offboarding/lib/Service/PlanQueryService.php`

**Checkpoint**: User Story 1 works independently; plan scope, uniqueness, timing, and notifications are enforced by server-side services.

---

## Phase 4: User Story 2 - Prepare and preview the handover (Priority: P1)

**Goal**: Give the successor a live read-only preview while enabling the leaver to protect, download, and annotate personal folders privately.

**Independent Test**: With an open plan, confirm the successor can preview current files, trash, and versions and share items without changing them; confirm the leaver can mark/unmark and download personal folders and add notes; confirm other viewers receive only personal-folder counts and sizes.

### Tests for User Story 2

- [X] T018 [P] [US2] Add personal subtree collapse, visibility privacy, and note access tests in `apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php` and `apps/offboarding/tests/Unit/Service/HandoverNoteServiceTest.php`
- [ ] T019 [P] [US2] Add preview read-only, trash/version visibility, and allowed-share integration tests in `apps/offboarding/tests/Integration/Service/PreviewServiceTest.php`
- [ ] T020 [P] [US2] Add Files mount read-only enforcement tests in `apps/files/tests/Integration/Config/OffboardingPreviewMountTest.php`

### Implementation for User Story 2

- [X] T021 [US2] Implement `PersonalFolder` and `HandoverNote` entities, mappers, and schema in `apps/offboarding/lib/Db/PersonalFolder.php`, `apps/offboarding/lib/Db/PersonalFolderMapper.php`, `apps/offboarding/lib/Db/HandoverNote.php`, `apps/offboarding/lib/Db/HandoverNoteMapper.php`, and `apps/offboarding/lib/Migration/Version3600Date20261222000000.php`; use `data-model.md` as canonical for `PersonalFolder.id`, `PersonalFolder.plan_id`, `PersonalFolder.node_id`, `PersonalFolder.path_snapshot`, `PersonalFolder.marked_at`, `PersonalFolder.unmarked_at`, `PersonalFolder.deleted_at`, `PersonalFolder.size_snapshot`, `HandoverNote.id`, `HandoverNote.plan_id`, `HandoverNote.node_id`, `HandoverNote.note`, `HandoverNote.created_at`, and `HandoverNote.updated_at`
- [X] T022 [US2] Implement leaver-only mark/unmark, subtree collapse, aggregate count/size projection, and one-archive download in `apps/offboarding/lib/Service/PersonalFolderService.php` and `apps/offboarding/lib/Controller/PersonalFoldersController.php`
- [X] T023 [US2] Implement leaver-owned folder notes and successor-only matching-folder note projection in `apps/offboarding/lib/Service/HandoverNoteService.php` and `apps/offboarding/lib/Controller/HandoverNotesController.php`
- [ ] T024 [US2] Implement the live preview mount and node-level read-only enforcement for supported Files access methods in `apps/files/lib/Config/OffboardingPreviewMountProvider.php` and `apps/files/lib/Storage/OffboardingPreviewStorage.php`
- [ ] T025 [US2] Add supported Trashbin and Versions preview adapters that expose deleted items and older versions without direct table access in `apps/files_trashbin/lib/Trash/OffboardingTrashPreviewProvider.php` and `apps/files_versions/lib/Versions/OffboardingVersionPreviewProvider.php`
- [ ] T026 [US2] Implement successor sharing for preview items and preserve those shares for transferred items through the approved Files integration seam in `apps/files/lib/Service/OffboardingPreviewShareService.php`
- [X] T027 [US2] Register preview, personal-folder, download, and note routes with story-specific authorization in `apps/offboarding/appinfo/routes.php` and `apps/offboarding/lib/Controller/PreviewController.php`
- [X] T028 [P] [US2] Implement the leaver personal-folder and note controls and successor preview UI in `apps/offboarding/src/views/PersonalFolders.vue`, `apps/offboarding/src/views/HandoverPreview.vue`, and `apps/offboarding/src/services/preview.ts`
- [X] T029 [US2] Schedule and deliver the three-day personal-folder reminder when marked folders remain in `apps/offboarding/lib/BackgroundJob/PersonalFolderReminderJob.php` and `apps/offboarding/lib/Service/PlanNotificationService.php`

**Checkpoint**: User Story 2 works independently; path and content details remain inaccessible to every viewer except the leaver.

---

## Phase 5: User Story 3 - Complete the handover at cutoff (Priority: P1)

**Goal**: Execute an ordered, durable cutoff that revokes access, removes personal data, transfers eligible work and roles, sets out-of-office, and delivers a retry-aware report.

**Independent Test**: Run a due plan on a live instance and verify account revocation, permanent personal-data removal, files/shares/groups/out-of-office/report; force a step failure and confirm later steps stop and retry resumes from the failed step.

### Tests for User Story 3

- [X] T030 [P] [US3] Add cutoff ordering, lock arbitration, step failure, and retry-resume tests in `apps/offboarding/tests/Unit/Service/CutoffOrchestratorTest.php`
- [ ] T031 [P] [US3] Add account credential/session revocation and remote-wipe integration tests in `apps/offboarding/tests/Integration/Service/AccountAccessServiceTest.php`
- [ ] T032 [P] [US3] Add permanent personal-folder deletion, transfer filtering, share continuity, and role handling integration tests in `apps/offboarding/tests/Integration/Service/CutoffTransferServiceTest.php`
- [X] T033 [P] [US3] Add report data and repeat-safe PDF generation tests in `apps/offboarding/tests/Unit/Service/HandoverReportServiceTest.php`
- [ ] T034 [P] [US3] Add open-ended absence behavior tests for the approved DAV integration API in `apps/dav/tests/Integration/Service/OffboardingAbsenceServiceTest.php`

### Implementation for User Story 3

- [X] T035 [US3] Implement `CutoffStep` entity, mapper, ordered step keys, and migration schema in `apps/offboarding/lib/Db/CutoffStep.php`, `apps/offboarding/lib/Db/CutoffStepMapper.php`, and `apps/offboarding/lib/Migration/Version3600Date20261222000000.php`; use `data-model.md` as canonical for `CutoffStep.id`, `CutoffStep.plan_id`, `CutoffStep.sequence`, `CutoffStep.step_key`, `CutoffStep.status`, `CutoffStep.started_at`, `CutoffStep.finished_at`, `CutoffStep.attempt_count`, `CutoffStep.cursor`, `CutoffStep.result_summary`, `CutoffStep.error_code`, and `CutoffStep.error_message`
- [X] T036 [US3] Implement durable ordered step orchestration, pre-transfer leaver/successor validation, one-step-at-a-time persistence, failure stopping, and retry from the first failed step in `apps/offboarding/lib/Service/CutoffOrchestrator.php`, `apps/offboarding/lib/Db/CutoffStepMapper.php`, and the due-plan job `apps/offboarding/lib/BackgroundJob/DuePlanJob.php`
- [ ] T037 [US3] Implement user disable, session/app-password/remembered-login revocation, and registered-device remote-wipe request through supported account APIs in `apps/offboarding/lib/Service/AccountAccessService.php`
- [ ] T038 [US3] Implement permanent marked-folder deletion, including trash and version cleanup, through approved Files/Trashbin/Versions service seams in `apps/offboarding/lib/Service/PersonalDataDeletionService.php`, `apps/files_trashbin/lib/Trash/OffboardingPermanentDeletionService.php`, and `apps/files_versions/lib/Versions/OffboardingVersionDeletionService.php`
- [ ] T039 [US3] Implement resumable non-personal file transfer into the dated handover folder and outgoing share recreation through the approved Files seam in `apps/files/lib/Service/OffboardingTransferService.php`
- [ ] T040 [US3] Implement incoming-share transfer for eligible group owners and sharer notification with one-step re-share action for other incoming shares in `apps/files/lib/Service/OffboardingIncomingShareService.php`
- [ ] T041 [US3] Implement successor group membership and group-admin assignment transfer while retaining leaver memberships and excluding the instance-admin group in `apps/offboarding/lib/Service/GroupRoleHandoverService.php`
- [ ] T042 [US3] Add the approved open-ended DAV absence operation with configurable replacement-message input in `apps/dav/lib/Service/OffboardingAbsenceService.php`
- [X] T043 [US3] Implement the `HandoverReport` entity, mapper, immutable summary, persistence, and idempotent PDF renderer adapter with remote resources disabled in `apps/offboarding/lib/Db/HandoverReport.php`, `apps/offboarding/lib/Db/HandoverReportMapper.php`, `apps/offboarding/lib/Service/HandoverReportService.php`, `apps/offboarding/lib/Service/ReportPdfRenderer.php`, and `apps/offboarding/lib/Migration/Version3600Date20261222000000.php`; use `data-model.md` as canonical for `HandoverReport.id`, `HandoverReport.plan_id`, `HandoverReport.summary`, `HandoverReport.pdf_content`, and `HandoverReport.created_at`
- [X] T044 [US3] Deliver completion reports in-app and by email to the human creator and successor, or the HR connector creator and successor, and expose authorized PDF download in `apps/offboarding/lib/Service/PlanNotificationService.php` and `apps/offboarding/lib/Controller/ReportsController.php`
- [ ] T045 [US3] Replace the pre-cutoff preview with the dated transferred-files view and expose cutoff step progress, failed-step details, retry, and successor-remediation actions in `apps/offboarding/lib/Controller/CutoffController.php` and `apps/offboarding/src/views/CutoffProgress.vue`
- [X] T046 [US3] Register due-plan scheduling and cutoff retry routes in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`

**Checkpoint**: User Story 3 works independently; cutoff is durable, ordered, visible, and safe to retry without repeating completed steps.

---

## Phase 6: User Story 4 - Manage offboarding from an HR system (Priority: P2)

**Goal**: Let administrators configure HR connectors and process authenticated, idempotent events with status polling, delivery logs, and retryable callbacks.

**Independent Test**: Submit signed create/update/cancel events for uniquely matched accounts; replay same and changed event identifiers; exercise setup/live auth, stale signatures, unmatched users, callback retries, polling, and connector administration.

### Tests for User Story 4

- [X] T047 [P] [US4] Add HMAC canonicalization, timestamp-window, constant-time comparison, setup-to-live, idempotency, and changed-payload tests in `apps/offboarding/tests/Unit/Service/HrEventServiceTest.php` and `apps/offboarding/tests/Unit/Service/HrSignatureServiceTest.php`
- [X] T048 [P] [US4] Add signed HR event service behavior and poll endpoint response-contract tests in `apps/offboarding/tests/Unit/Service/HrEventServiceTest.php` and `apps/offboarding/tests/Integration/Controller/HrEventsControllerTest.php`
- [X] T049 [P] [US4] Add callback URL validation, retry schedule, response-excerpt cap, and expiry tests in `apps/offboarding/tests/Unit/Service/CallbackServiceTest.php`
- [X] T050 [P] [US4] Add connector administration and delivery-log authorization tests for the 500-event-capped controller flow in `apps/offboarding/tests/Integration/Controller/ConnectorsControllerTest.php`

### Implementation for User Story 4

- [X] T051 [US4] Implement `HrConnector`, `HrEvent`, and `CallbackAttempt` entities, mappers, unique constraints, and migration schema in `apps/offboarding/lib/Db/HrConnector.php`, `apps/offboarding/lib/Db/HrConnectorMapper.php`, `apps/offboarding/lib/Db/HrEvent.php`, `apps/offboarding/lib/Db/HrEventMapper.php`, `apps/offboarding/lib/Db/CallbackAttempt.php`, `apps/offboarding/lib/Db/CallbackAttemptMapper.php`, and `apps/offboarding/lib/Migration/Version3600Date20261222000000.php`; use `data-model.md` as canonical for `HrConnector.id`, `HrConnector.name`, `HrConnector.status`, `HrConnector.product`, `HrConnector.field_mapping`, `HrConnector.secret_ciphertext`, `HrConnector.secret_version`, `HrConnector.default_callback_url`, `HrConnector.creator_uid`, `HrConnector.created_at`, `HrConnector.updated_at`, `HrConnector.deleted_at`, `HrEvent.id`, `HrEvent.connector_id`, `HrEvent.event_id`, `HrEvent.payload_digest`, `HrEvent.event_type`, `HrEvent.sanitized_payload`, `HrEvent.processing_status`, `HrEvent.plan_id`, `HrEvent.message`, `HrEvent.callback_url`, `HrEvent.received_at`, `HrEvent.processed_at`, `CallbackAttempt.id`, `CallbackAttempt.event_id`, `CallbackAttempt.attempt_number`, `CallbackAttempt.scheduled_at`, `CallbackAttempt.attempted_at`, `CallbackAttempt.status`, `CallbackAttempt.http_status`, `CallbackAttempt.response_excerpt`, and `CallbackAttempt.error_code`
- [X] T052 [US4] Implement connector create/read/update/pause/resume/delete/rotate operations with encrypted one-time secrets in `apps/offboarding/lib/Service/HrConnectorService.php` and `apps/offboarding/lib/Controller/ConnectorsController.php`
- [X] T053 [US4] Implement raw-body HMAC verification, setup/live signature policy, timestamp checking, payload mapping, unique-primary-email matching, idempotent event acceptance, and changed-digest review status in `apps/offboarding/lib/Service/HrEventService.php` and `apps/offboarding/lib/Controller/HrEventsController.php`
- [X] T054 [US4] Implement signed event polling and authenticated newest-first connector delivery logs capped at 500 records with callback attempt metadata in `apps/offboarding/lib/Db/HrEventMapper.php`, `apps/offboarding/lib/Db/CallbackAttemptMapper.php`, and `apps/offboarding/lib/Controller/HrEventsController.php`
- [X] T055 [US4] Implement callback scheme/DNS/IP/redirect validation, platform HTTP delivery, 2 KiB sanitized excerpts, and the contract retry schedule in `apps/offboarding/lib/Service/CallbackService.php` and `apps/offboarding/lib/BackgroundJob/CallbackRetryJob.php`
- [ ] T056 [US4] Emit HR-created plan status callbacks and direct HR-created completion report delivery to the connector creator in `apps/offboarding/lib/Service/HrPlanStatusService.php` and `apps/offboarding/lib/Service/PlanNotificationService.php`
- [X] T057 [US4] Register versioned signed HR event, polling, connector, and delivery routes with request/response schemas in `apps/offboarding/appinfo/routes.php` and `apps/offboarding/openapi.json`
- [X] T058 [P] [US4] Implement connector setup, mapping, secret rotation, status, and delivery-log administration views in `apps/offboarding/src/views/Connectors.vue`, `apps/offboarding/src/views/ConnectorDeliveries.vue`, and `apps/offboarding/src/services/connectors.ts`

**Checkpoint**: User Story 4 works independently; replay and callback failures remain inspectable and never apply the same event twice.

---

## Phase 7: User Story 5 - Review access, activity, and outcomes (Priority: P2)

**Goal**: Provide append-only administrative audit, relevant user activity, connector history visibility, and opted-in aggregate operational measures.

**Independent Test**: Create/change/cancel/execute plans and alter connector lifecycle; verify each action and cutoff result appears in authorized audit views, relevant users see their activity, connector admins see recent outcomes, and telemetry emits only opted-in aggregates.

### Tests for User Story 5

- [X] T059 [P] [US5] Add append-only plan/step/connector event and administrative authorization tests in `apps/offboarding/tests/Unit/Service/AuditServiceTest.php` and `apps/offboarding/tests/Integration/Controller/AuditControllerTest.php`
- [X] T060 [P] [US5] Add user-facing activity visibility tests for leaver and successor audiences in `apps/offboarding/tests/Unit/Service/ActivityServiceTest.php`
- [X] T061 [P] [US5] Add opted-in aggregate-only telemetry and no-identifiers tests in `apps/offboarding/tests/Unit/Service/TelemetryServiceTest.php`

### Implementation for User Story 5

- [X] T062 [US5] Implement `PlanEvent` entity, mapper, and append-only schema in `apps/offboarding/lib/Db/PlanEvent.php`, `apps/offboarding/lib/Db/PlanEventMapper.php`, and `apps/offboarding/lib/Migration/Version3600Date20261222000000.php`; use `data-model.md` as canonical for `PlanEvent.id`, `PlanEvent.plan_id`, `PlanEvent.connector_id`, `PlanEvent.hr_event_id`, `PlanEvent.actor_type`, `PlanEvent.actor_uid`, `PlanEvent.event_type`, `PlanEvent.details`, and `PlanEvent.created_at`
- [X] T063 [US5] Implement authorized audit query and append-only lifecycle/step recording, mirroring security-sensitive actions to Nextcloud audit events in `apps/offboarding/lib/Service/AuditService.php` and `apps/offboarding/lib/Controller/AuditController.php`
- [X] T064 [US5] Implement relevant leaver/successor activity events using Nextcloud Activity APIs in `apps/offboarding/lib/Service/ActivityService.php` and `apps/offboarding/lib/Activity/Provider.php`
- [X] T065 [US5] Implement connector audit history and recent delivery/callback outcome panels in `apps/offboarding/src/views/AuditHistory.vue` and `apps/offboarding/src/views/ConnectorDeliveries.vue`
- [ ] T066 [US5] Implement opt-in instance-level aggregate derivation and submission through the maintainer-approved telemetry seam without user, connector, plan, or file identifiers in `apps/offboarding/lib/Service/TelemetryService.php`
- [X] T067 [US5] Add authorized audit routes with response definitions and publish user activity through Nextcloud's Activity API in `apps/offboarding/lib/Controller/AuditController.php`, `apps/offboarding/appinfo/routes.php`, and `apps/offboarding/openapi.json`

**Checkpoint**: User Story 5 works independently; audit history is append-only and telemetry is aggregate-only and opt-in.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate integration behavior, operational instructions, and generated API definitions across the feature.

- [X] T068 [P] Update live-instance acceptance procedures and setup prerequisites in `specs/001-offboarding-handover/quickstart.md`
- [X] T069 [P] Complete app-wide OpenAPI request/response definitions and validate `apps/offboarding/openapi.json` against all registered routes
- [ ] T070 Verify dependency metadata, license/security review outcome, and renderer configuration in `apps/offboarding/composer.json` and `apps/offboarding/lib/Service/ReportPdfRenderer.php`
- [ ] T071 Run `build/autoloaderchecker.sh` for each new PHP file under `apps/offboarding/`, `apps/files/`, `apps/files_trashbin/`, `apps/files_versions/`, and `apps/dav/`
- [ ] T072 Execute the full feature PHPUnit and Vitest suites and complete live-instance scenarios in `apps/offboarding/tests/` and `specs/001-offboarding-handover/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No code dependencies. T001 is a required maintainer design alignment gate before Files/DAV integration work starts.
- **Foundational (Phase 2)**: Depends on Phase 1; provides shared app registration, permission checks, API conventions, and job registration.
- **User Stories (Phases 3-7)**: Depend on Phase 2. Stories 1, 2, and 3 are P1; stories 4 and 5 are P2. Story 2 depends on plan visibility and lifecycle contracts from US1; Story 3 depends on plan state, personal-folder, and Files preview rules from US1/US2; Story 4 reuses US1 plan operations and US3 reports/status callbacks; Story 5 records events emitted by all stories and therefore completes after their event points are integrated.
- **Polish (Phase 8)**: Depends on all accepted user stories and their integrations.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independently establishes plans and lifecycle.
- **US2 (P1)**: Starts after Phase 2 and US1 plan contracts; requires a plan to attach preview, personal folders, and notes.
- **US3 (P1)**: Starts after Phase 2 and US1/US2 contracts; cutoff consumes plan, personal-folder, and preview state.
- **US4 (P2)**: Starts after Phase 2 and US1 plan operations; final callback/report integration depends on US3 status and report services.
- **US5 (P2)**: Starts after Phase 2; its audit/activity/telemetry services can be developed in parallel, with final event wiring dependent on each story's lifecycle actions.

### Within Each User Story

- Write story tests before the corresponding implementation tasks; use distinct test and source files for parallel tasks.
- Implement persistence before services, services before controllers/routes, and controllers before the related UI integration.
- Keep Files and DAV behavior behind maintainer-approved subsystem seams; do not write their storage tables directly.

### Parallel Opportunities

- T002 and T003 can run in parallel after T001; T005 and T006 can run in parallel after T004.
- In each story, the independent test files marked `[P]` can be prepared in parallel; story implementation follows those tests.
- US2 trash/version adapters can be implemented in parallel once T001 and the preview contract are approved.
- US3 account access, report generation, and DAV absence adapters can be implemented in parallel after T035-T036 interfaces are agreed.
- US4 connector UI can proceed in parallel with backend implementation after the API schemas are established.
- US5 audit/activity/telemetry components can be developed in parallel, then wired to story lifecycle services.

## Parallel Example: User Story 2

```bash
# After US1 and the preview contract are available:
Task: "Add personal-folder and note service tests in apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php and apps/offboarding/tests/Unit/Service/HandoverNoteServiceTest.php"
Task: "Add preview mount enforcement tests in apps/files/tests/Integration/Config/OffboardingPreviewMountTest.php"
Task: "Implement trash preview adapter in apps/files_trashbin/lib/Trash/OffboardingTrashPreviewProvider.php"
Task: "Implement version preview adapter in apps/files_versions/lib/Versions/OffboardingVersionPreviewProvider.php"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2, including the maintainer design alignment gate.
2. Complete Phase 3 (US1), including behavior tests.
3. Validate plan permissions, uniqueness, cutoff timing, notices, edits, and cancellation independently.
4. Treat US1 as the first demonstrable increment; do not enable cutoff transfer until US2/US3 integration work is complete.

### Incremental Delivery

1. Complete Setup and Foundational tasks.
2. Deliver US1 plan lifecycle and authorization.
3. Add US2 preview and personal-data controls, then US3 cutoff and recovery.
4. Add US4 HR integration and US5 audit, activity, and telemetry.
5. Complete live-instance scenarios from `specs/001-offboarding-handover/quickstart.md` for all released behavior.

### Parallel Team Strategy

After shared app conventions and story contracts are established, separate work by story and integration boundary: Files preview, Files transfer, DAV absence, connector API, and admin UI use different files. Serialize shared migration edits and coordinate modifications to `apps/offboarding/appinfo/routes.php` and `apps/offboarding/openapi.json`.

## Notes

- `[P]` means the task touches separate files and has no dependency on an incomplete task in its phase.
- Story labels map directly to the user stories in `specs/001-offboarding-handover/spec.md`.
- `data-model.md` is canonical for every cited constrained field; task-specific validation must preserve those definitions.
- The design ticket, integration contracts, and live-instance validation are prerequisites for shipping runtime behavior.
