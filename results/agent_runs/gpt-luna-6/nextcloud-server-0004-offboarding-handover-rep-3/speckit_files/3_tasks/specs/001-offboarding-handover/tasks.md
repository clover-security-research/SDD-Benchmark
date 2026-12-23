---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from /specs/001-offboarding-handover/

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, contracts/hr-events.md, quickstart.md

**Tests**: Include PHPUnit behavioral and integration coverage and Vitest coverage for UI behavior, as requested by the design documents. Implement test tasks before their corresponding behavior tasks.

**Organization**: Tasks are grouped by user story. Source paths follow the bundled app and cross-app integration layout in plan.md.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the bundled app entry points and frontend shell.

- [ ] T001 Create the app descriptor and capability metadata in apps/offboarding/appinfo/info.xml
- [ ] T002 Register app bootstrap, services, event listeners, and job classes in apps/offboarding/lib/AppInfo/Application.php
- [ ] T003 Create the app settings and plan page entry templates in apps/offboarding/templates/admin.php and apps/offboarding/templates/plans.php

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Build shared persistence, authorization, and workflow primitives required by every story.

- [ ] T004 [P] Add unit tests for plan state transitions, immediate cutoff dates, and concurrent open-plan creation in apps/offboarding/tests/unit/Service/PlanServiceTest.php
- [ ] T005 Implement plan entity, mapper, and initial migration for all Offboarding Plan fields using their canonical definitions in data-model.md: Offboarding Plan.id, Offboarding Plan.leaver_uid, Offboarding Plan.successor_uid, Offboarding Plan.creator_uid, Offboarding Plan.source, Offboarding Plan.connector_id, Offboarding Plan.last_working_day, Offboarding Plan.cutoff_at, Offboarding Plan.status, Offboarding Plan.open_key, Offboarding Plan.created_at, Offboarding Plan.updated_at, Offboarding Plan.cutoff_started_at, Offboarding Plan.completed_at, Offboarding Plan.failure_code, and Offboarding Plan.failure_message in apps/offboarding/lib/Db/OffboardingPlan.php, apps/offboarding/lib/Db/OffboardingPlanMapper.php, and apps/offboarding/lib/Migration/Version0001Date20261222000000.php
- [ ] T006 Implement transactional plan creation and state transitions, including the unique open_key conflict reload, in apps/offboarding/lib/Service/PlanService.php
- [ ] T007 [P] Add authorization tests for instance admins, delegated administrators, scoped team leads, and permitted plan viewers in apps/offboarding/tests/unit/Service/OffboardingAuthorizerTest.php
- [ ] T008 Implement server-side plan and file authorization checks in apps/offboarding/lib/Service/OffboardingAuthorizer.php
- [ ] T009 Add stable typed administrative audit operations for plan changes, cutoff progress, retries, and connector security/lifecycle events in apps/offboarding/lib/Audit/OffboardingAuditEvent.php and apps/admin_audit/lib/Operation.php
- [ ] T010 Register bounded timed and queued job dispatch for due plans, reminders, cutoff work, and callbacks in apps/offboarding/lib/BackgroundJob/DispatchDueWork.php and apps/offboarding/appinfo/info.xml

**Checkpoint**: Shared plan persistence, state transitions, authorization, audit operations, and background dispatch are available to all stories.

---

## Phase 3: User Story 1 - Schedule an offboarding plan (Priority: P1) - MVP

**Goal**: Authorized plan managers can create, view, update, and cancel the single open plan for a leaver, with correct cutoff timing, visibility, settings, and notifications.

**Independent Test**: Create a future-dated plan as an authorized manager and verify creator, leaver, and successor visibility; update and cancel it before cutoff; verify duplicate submissions update the same plan and unauthorized or invalid requests are denied. Verify today/past dates start cutoff immediately.

### Tests for User Story 1

- [ ] T011 [P] [US1] Add OCS contract tests for plan visibility, create/update/cancel, invalid successor, and cutoff-start conflicts in apps/offboarding/tests/integration/Controller/PlanControllerTest.php
- [ ] T012 [P] [US1] Add Vitest coverage for plan status, dates, and manager actions in apps/offboarding/tests/js/views/PlansView.spec.ts

### Implementation for User Story 1

- [ ] T013 [US1] Implement plan list/detail/create/update/cancel OCS routes and controller using PlanService and OffboardingAuthorizer in apps/offboarding/appinfo/routes.php and apps/offboarding/lib/Controller/PlanController.php
- [ ] T014 [US1] Persist and expose settings with team leads enabled by default, an 18:00 instance-timezone cutoff default, the default message naming the leaver and successor, and delegated administrators in apps/offboarding/lib/Service/SettingsService.php, apps/offboarding/lib/Controller/AdminSettingsController.php, and apps/offboarding/lib/Settings/Admin.php
- [ ] T015 [US1] Build plan list and detail views with status, permitted viewer details, and manager actions in apps/offboarding/src/views/PlansView.vue and apps/offboarding/src/views/PlanDetail.vue
- [ ] T016 [US1] Send in-app and email notifications to the leaver and successor for plan creation and material changes in apps/offboarding/lib/Notification/Notifier.php and apps/offboarding/lib/Notification/PlanNotificationProvider.php
- [ ] T017 [US1] Add plan progress activity updates for the leaver and successor in apps/offboarding/lib/Notification/ActivityNotifier.php

**Checkpoint**: A future plan can be scheduled, updated, viewed by authorized people, and cancelled before cutoff.

---

## Phase 4: User Story 2 - Prepare personal items and handover notes (Priority: P1)

**Goal**: The leaver can classify personal folders, download them together, and write folder notes while other viewers receive only private-item aggregates.

**Independent Test**: Mark a nested folder personal, add a note to a work folder, and download the personal archive before cutoff. Verify descendant handling, privacy-filtered counts and sizes, successor note visibility, and rejection of preparation actions after cutoff starts.

### Tests for User Story 2

- [ ] T018 [P] [US2] Add service and OCS tests for nested personal folders, aggregate privacy, cutoff restrictions, and archive access in apps/offboarding/tests/unit/Service/PersonalItemsServiceTest.php and apps/offboarding/tests/integration/Controller/PreparationControllerTest.php
- [ ] T019 [P] [US2] Add Vitest coverage for leaver personal-item and note controls in apps/offboarding/tests/js/views/PreparationView.spec.ts

### Implementation for User Story 2

- [ ] T020 [P] [US2] Implement personal-folder designation entity, mapper, and persistence using canonical definitions in data-model.md: Personal Folder Designation.id, Personal Folder Designation.plan_id, Personal Folder Designation.file_id, and Personal Folder Designation.created_at in apps/offboarding/lib/Db/PersonalFolderDesignation.php, apps/offboarding/lib/Db/PersonalFolderDesignationMapper.php, and apps/offboarding/lib/Migration/Version0002Date20261222000000.php
- [ ] T021 [P] [US2] Implement handover-note entity, mapper, and persistence using canonical definitions in data-model.md: Handover Note.id, Handover Note.plan_id, Handover Note.file_id, Handover Note.body, Handover Note.created_at, and Handover Note.updated_at in apps/offboarding/lib/Db/HandoverNote.php, apps/offboarding/lib/Db/HandoverNoteMapper.php, and apps/offboarding/lib/Migration/Version0002Date20261222000000.php
- [ ] T022 [US2] Implement authorized personal-folder and note services, nested descendant resolution, overlap collapse, and privacy-filtered aggregates through Files APIs in apps/offboarding/lib/Service/PersonalItemsService.php, apps/offboarding/lib/Service/HandoverNotesService.php, and apps/offboarding/lib/Files/PersonalItemsAdapter.php
- [ ] T023 [US2] Implement preparation OCS routes for marking/unmarking folders, listing private details or aggregates, and reading/updating notes in apps/offboarding/lib/Controller/PreparationController.php and apps/offboarding/appinfo/routes.php
- [ ] T024 [US2] Build the leaver preparation view for folder designations, personal-item aggregates, and work-folder notes in apps/offboarding/src/views/PreparationView.vue
- [ ] T025 [US2] Stream all designated personal folders as one authorized pre-cutoff ZIP archive in apps/offboarding/lib/Controller/PersonalArchiveController.php
- [ ] T026 [US2] Schedule the three-day cutoff reminder and deliver it to the leaver in apps/offboarding/lib/BackgroundJob/PersonalItemsReminderJob.php and apps/offboarding/lib/Notification/Notifier.php

**Checkpoint**: The leaver can prepare personal items and notes, and other viewers cannot inspect personal names or contents.

---

## Phase 5: User Story 3 - Review the handover before cutoff (Priority: P1)

**Goal**: The successor receives a live, read-only preview through supported Files clients and WebDAV, with notes, deleted items, versions, and share carryover.

**Independent Test**: Preview current files, deleted items, older versions, and notes as the successor through web and WebDAV; confirm source writes/deletes are denied, sharing remains possible, and the preview is replaced by the transferred folder after cutoff.

### Tests for User Story 3

- [ ] T027 [P] [US3] Prototype and validate an authorized read-only preview extension point across Files root, WebDAV, desktop/mobile-compatible access, trashbin, and versions before implementation; record executable coverage in apps/offboarding/tests/integration/Files/PreviewArchitectureTest.php
- [ ] T028 [P] [US3] Add Files integration tests for live source updates, source write/delete denial, notes, and share carryover in apps/offboarding/tests/integration/Files/HandoverPreviewTest.php

### Implementation for User Story 3

- [ ] T029 [US3] Implement the successor preview mount and Files-root entry backed by current Files APIs in apps/offboarding/lib/Files/HandoverPreviewAdapter.php and apps/files/lib/Mount/HandoverPreviewMountProvider.php
- [ ] T030 [P] [US3] Enforce read-only source operations while allowing successor shares that can be reconciled at cutoff in apps/files_sharing/lib/Service/HandoverPreviewShareService.php
- [ ] T031 [P] [US3] Expose eligible deleted items and older versions in the authorized preview through existing trashbin and versions services in apps/files_trashbin/lib/Preview/HandoverDeletedItemsProvider.php and apps/files_versions/lib/Preview/HandoverVersionsProvider.php
- [ ] T032 [US3] Add folder-note display and transition the preview mount to the successor's dated handover folder when transfer completes in apps/offboarding/lib/Files/HandoverPreviewAdapter.php and apps/files/lib/Mount/HandoverPreviewMountProvider.php
- [ ] T033 [US3] Expose the preview consistently through DAV/WebDAV and verify it remains read-only for WebDAV clients in apps/dav/lib/Connector/HandoverPreviewConnector.php

**Checkpoint**: The successor can inspect current handover content through supported Files access without changing the leaver's source.

---

## Phase 6: User Story 4 - Complete cutoff and continue the work (Priority: P1)

**Goal**: Cutoff disables the leaver, permanently removes personal items, transfers eligible files/shares/roles, configures indefinite out-of-office, and produces a resumable audited report.

**Independent Test**: Execute cutoff on a prepared disposable plan and verify revocation, remote-wipe requests, personal-data deletion, file/share/group outcomes, indefinite out-of-office, report delivery, and failed-step retry without repeating completed steps.

### Tests for User Story 4

- [ ] T034 [P] [US4] Add cutoff orchestration tests for ordered steps, idempotent item reconciliation, failure stop, and retry from the failed step in apps/offboarding/tests/unit/Service/CutoffServiceTest.php
- [ ] T035 [P] [US4] Add integration tests for deletion privacy, account/token/device actions, file/share/group transfer, indefinite absence, and report access in apps/offboarding/tests/integration/Service/CutoffIntegrationTest.php

### Implementation for User Story 4

- [ ] T036 [US4] Implement persisted ordered cutoff steps and per-item results using canonical definitions in data-model.md: Cutoff Step.id, Cutoff Step.plan_id, Cutoff Step.step_key, Cutoff Step.sequence, Cutoff Step.status, Cutoff Step.attempt_count, Cutoff Step.idempotency_key, Cutoff Step.started_at, Cutoff Step.completed_at, Cutoff Step.safe_result, Cutoff Step.failure_code, Cutoff Step.failure_message, Cutoff Item Result.step_id, Cutoff Item Result.item_type, Cutoff Item Result.item_id, Cutoff Item Result.state, and Cutoff Item Result.safe_outcome in apps/offboarding/lib/Db/CutoffStep.php, apps/offboarding/lib/Db/CutoffItemResult.php, apps/offboarding/lib/Db/CutoffStepMapper.php, and apps/offboarding/lib/Migration/Version0003Date20261222000000.php
- [ ] T037 [US4] Implement cutoff orchestration that records each step, stops on failure, reconciles partial side effects, and resumes only from the failed step in apps/offboarding/lib/Service/CutoffService.php and apps/offboarding/lib/BackgroundJob/RunCutoffStepJob.php
- [ ] T038 [P] [US4] Disable the leaver, revoke sessions and credentials, and request remote wipe through supported account and token APIs in apps/offboarding/lib/Service/AccountCutoffAdapter.php
- [ ] T039 [P] [US4] Inventory, exclude, and permanently delete personal folders and versions without recoverable trash placement through Files APIs in apps/offboarding/lib/Files/PersonalDeletionAdapter.php
- [ ] T040 [US4] Transfer non-personal files to the dated successor folder and reconcile supported outgoing/incoming shares, including preview-created shares in apps/offboarding/lib/Files/OwnershipTransferAdapter.php and apps/files/lib/Service/HandoverOwnershipTransferService.php
- [ ] T041 [P] [US4] Add successor group memberships and group-admin assignments while retaining the disabled leaver's memberships and excluding instance-admin membership in apps/offboarding/lib/Service/GroupCutoffAdapter.php
- [ ] T042 [P] [US4] Extend DAV absence persistence and service APIs with an indefinite absence state and no scheduled end event in apps/dav/lib/Db/Absence.php, apps/dav/lib/Service/AbsenceService.php, and apps/dav/lib/BackgroundJob/EndAbsenceJob.php
- [ ] T043 [US4] Implement the handover report entity and summary persistence using canonical definitions in data-model.md: Handover Report.id, Handover Report.plan_id, Handover Report.generated_at, Handover Report.summary, and Handover Report.pdf_storage_id in apps/offboarding/lib/Db/HandoverReport.php, apps/offboarding/lib/Db/HandoverReportMapper.php, and apps/offboarding/lib/Migration/Version0003Date20261222000000.php
- [ ] T044 [US4] Render escaped report DTO data as a secured PDF after locking and reviewing the compatible renderer dependency, and expose authorized report metadata/download routes in apps/offboarding/lib/Service/ReportService.php, apps/offboarding/lib/Controller/ReportController.php, and apps/offboarding/lib/Pdf/ReportPdfRenderer.php
- [ ] T045 [US4] Deliver completion reports in-app and by email to the creator and successor, including transfer/deletion counts, role outcomes, manual admin handling, and retries in apps/offboarding/lib/Notification/ReportNotifier.php
- [ ] T046 [US4] Implement authorized administrator inspection and retry controls for failed cutoff steps in apps/offboarding/lib/Controller/AdminPlansController.php and apps/offboarding/src/views/AdminPlansView.vue

**Checkpoint**: Cutoff completes with auditable outcomes, and administrators can resume a failed run without repeating completed steps.

---

## Phase 7: User Story 5 - Let an HR system manage plans (Priority: P2)

**Goal**: HR connectors securely create, update, and cancel plans, deduplicate events, report unmatched accounts, and deliver retryable callbacks.

**Independent Test**: Create a setup connector, send unsigned mapping events and a valid signed event, then exercise create/update/cancel, duplicate and unmatched events, secret rotation, callback retries, status polling, and the 500-event log limit.

### Tests for User Story 5

- [ ] T047 [P] [US5] Add tests for connector lifecycle, HMAC timestamps, one-time credentials, email matching, idempotency, and callback URL validation in apps/offboarding/tests/unit/Service/HrConnectorServiceTest.php
- [ ] T048 [P] [US5] Add inbound event, polling, callback retry, duplicate acknowledgement, and log-limit contract tests in apps/offboarding/tests/integration/Controller/HrEventControllerTest.php and apps/offboarding/tests/integration/Controller/HrAdminControllerTest.php
- [ ] T049 [P] [US5] Add Vitest coverage for connector configuration and delivery outcomes in apps/offboarding/tests/js/views/ConnectorsView.spec.ts

### Implementation for User Story 5

- [ ] T050 [P] [US5] Implement connector entity, mapper, and persistence using canonical definitions in data-model.md: HR Connector.id, HR Connector.name, HR Connector.product, HR Connector.field_mapping, HR Connector.default_callback_url, HR Connector.encrypted_secret, HR Connector.state, HR Connector.created_by, HR Connector.created_at, and HR Connector.updated_at in apps/offboarding/lib/Db/HrConnector.php, apps/offboarding/lib/Db/HrConnectorMapper.php, and apps/offboarding/lib/Migration/Version0004Date20261222000000.php
- [ ] T051 [US5] Implement connector administration service and OCS routes for create, pause, delete, secret rotation, mapping, and callback host policy in apps/offboarding/lib/Service/HrConnectorService.php and apps/offboarding/lib/Controller/HrAdminController.php
- [ ] T052 [P] [US5] Implement HR event and callback-attempt persistence using canonical definitions in data-model.md: HR Event.id, HR Event.connector_id, HR Event.event_id, HR Event.event_type, HR Event.received_at, HR Event.payload, HR Event.matched_leaver_uid, HR Event.matched_successor_uid, HR Event.plan_id, HR Event.processing_status, HR Event.processing_message, HR Event.callback_url, Callback Attempt.attempt_number, Callback Attempt.scheduled_at, Callback Attempt.attempted_at, Callback Attempt.http_status, Callback Attempt.delivery_state, and Callback Attempt.response_excerpt in apps/offboarding/lib/Db/HrEvent.php, apps/offboarding/lib/Db/CallbackAttempt.php, apps/offboarding/lib/Db/HrEventMapper.php, and apps/offboarding/lib/Migration/Version0004Date20261222000000.php
- [ ] T053 [US5] Implement public HR event receipt with raw-body HMAC-SHA256 verification, five-minute timestamp checks, setup-to-live transition, lifecycle rejection, and idempotent event transaction in apps/offboarding/lib/Controller/HrEventController.php and apps/offboarding/lib/Service/HrEventService.php
- [ ] T054 [US5] Match unique primary emails and apply create/update/cancel through the shared PlanService, recording ambiguous or missing matches without plan mutation in apps/offboarding/lib/Service/HrAccountMatcher.php and apps/offboarding/lib/Service/HrEventService.php
- [ ] T055 [P] [US5] Queue callbacks with bounded increasing retries for 24 hours, 2 KiB response excerpts, redirect disabling, and authorized status polling in apps/offboarding/lib/BackgroundJob/DeliverHrCallbackJob.php, apps/offboarding/lib/Service/HrCallbackService.php, and apps/offboarding/lib/Controller/HrStatusController.php
- [ ] T056 [US5] Implement connector event log and admin views exposing at most the latest 500 events and their latest callback result in apps/offboarding/lib/Controller/HrAdminController.php and apps/offboarding/src/views/ConnectorsView.vue
- [ ] T057 [US5] Implement administrator overview metrics for plan volume, HR volume, time to cutoff, failures by step, and preview use in apps/offboarding/lib/Controller/AdminMetricsController.php and apps/offboarding/src/views/AdminOverview.vue

**Checkpoint**: HR events follow the manual plan rules, duplicate deliveries have no second effect, and operators can inspect callback outcomes.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify cross-app behavior, generated PHP autoloading, and the documented end-to-end workflow.

- [ ] T058 [P] Add cross-story integration coverage for authorization, privacy, audit entries, and state transitions in apps/offboarding/tests/integration/OffboardingWorkflowTest.php
- [ ] T059 Run the required PHP autoloader checker for new app PHP files with build/autoloaderchecker.sh
- [ ] T060 Validate the completed workflow on a disposable Nextcloud 36 instance using the scenarios in specs/001-offboarding-handover/quickstart.md, including Files clients, WebDAV, cutoff recovery, and HR callbacks

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Establishes the app descriptor, bootstrap, and entry templates.
- **Foundational (Phase 2)**: Depends on setup completion and blocks every user story with common plan persistence, authorization, audit, and job dispatch.
- **User Stories (Phases 3-7)**: Start after the foundational checkpoint. Complete in priority order for incremental delivery; parallel work is possible where task markers and dependencies allow.
- **Polish (Phase 8)**: Depends on all selected stories being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story and defines the authenticated plan workflow.
- **User Story 2 (P1)**: Uses Phase 2 plan authorization and the plan API from US1; can be implemented after the plan service/API contract is available.
- **User Story 3 (P1)**: Uses the plan and successor authorization from Phase 2/US1. Its share carryover adapter must be coordinated with US4 transfer work. The preview architecture test is a gate before preview implementation.
- **User Story 4 (P1)**: Uses the plan service and personal designation data from US1/US2. Its transfer step must consume the preview-share reconciliation contract from US3. The indefinite DAV absence and preview/deletion/transfer extension points require maintainer alignment before implementation, as recorded in plan.md.
- **User Story 5 (P2)**: Uses Phase 2 persistence and authorization plus US1 PlanService semantics; it can proceed once the shared manual plan service is available.
- **Maintainer discussion gate**: Before cross-app preview, permanent deletion, transfer recovery, or indefinite DAV absence implementation begins, align the extension points with maintainers as required by plan.md and the repository contribution guidance.

### Within Each User Story

- Behavioral tests precede their implementation tasks.
- Persistence precedes services that use it; services precede controllers and views.
- Cutoff adapters are invoked only through the persisted ordered step runner.
- HR event effects and event idempotency records commit together; callbacks are queued after commit.

### Parallel Opportunities

- T004 and T007 can be authored in parallel because they cover separate plan and authorization test files.
- T011 and T012, T018 and T019, T027 and T028, T034 and T035, and T047-T049 target separate test files and can be authored in parallel.
- T020 and T021 create separate persistence entities; T030 and T031 extend separate Files integrations; T038, T039, T041, and T042 implement distinct cutoff adapters after the step contract is set.
- T050 and T052 persist separate connector/event entities; T055 is separate callback delivery work after event persistence and connector policy are available.
- Do not parallelize tasks that edit the same route, migration, or controller file without reconciling the shared change.

## Parallel Examples

### User Story 1

After the foundational plan service exists, author the separate OCS behavior and Vue view tests together:

Task T011: Plan OCS contract tests in apps/offboarding/tests/integration/Controller/PlanControllerTest.php
Task T012: Plan view tests in apps/offboarding/tests/js/views/PlansView.spec.ts

### User Story 2

The personal designation and note persistence implementations use separate entities and service boundaries:

Task T020: Personal folder persistence in apps/offboarding/lib/Db/PersonalFolderDesignation.php
Task T021: Handover note persistence in apps/offboarding/lib/Db/HandoverNote.php

### User Story 3

Once the preview mount boundary is established, trashbin/version exposure and share behavior use separate app integrations:

Task T030: Preview share behavior in apps/files_sharing/lib/Service/HandoverPreviewShareService.php
Task T031: Deleted item and version providers in apps/files_trashbin/lib/Preview/HandoverDeletedItemsProvider.php and apps/files_versions/lib/Preview/HandoverVersionsProvider.php

### User Story 4

After the cutoff step contract is established, isolated adapters can be implemented in parallel:

Task T038: Account and token cutoff adapter in apps/offboarding/lib/Service/AccountCutoffAdapter.php
Task T041: Group cutoff adapter in apps/offboarding/lib/Service/GroupCutoffAdapter.php
Task T042: Indefinite DAV absence support in apps/dav/lib/Service/AbsenceService.php

### User Story 5

Once connector policy and migration boundaries are agreed, connector and event persistence are separate:

Task T050: HR connector persistence in apps/offboarding/lib/Db/HrConnector.php
Task T052: HR event and callback-attempt persistence in apps/offboarding/lib/Db/HrEvent.php and apps/offboarding/lib/Db/CallbackAttempt.php

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 for plan creation, update, cancellation, visibility, cutoff timing, and notifications.
3. Validate User Story 1 independently using its OCS scenarios and a disposable Nextcloud instance.
4. Deliver the scheduling workflow as the first usable increment.

### Incremental Delivery

1. Add US1 to schedule and manage plans.
2. Add US2 for personal item preparation and notes.
3. Add US3 for live read-only preview.
4. Add US4 for cutoff, recovery, and reporting.
5. Add US5 for HR integration.

Each increment retains the prior story behavior and its independent acceptance criteria.

## Notes

- Every task uses the required checklist format with a sequential ID, applicable parallel/story labels, and a repository path.
- Data-model field citations point to the canonical entity definitions in data-model.md; constraint prose is not duplicated.
- [P] marks work on separate files that has no dependency on incomplete tasks.
- Story completion checkpoints use the independent test criteria defined in each phase.
