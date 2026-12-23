---
description: "Task list for the Offboarding and Handover feature"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, and `contracts/`

**Tests**: Include PHP unit/integration and Vue tests because the implementation plan specifies them; validate runtime behavior on a disposable live instance as described in `quickstart.md`.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Phase 1: Setup

**Purpose**: Resolve maintainer-facing design decisions and initialize the bundled app.

- [X] T001 Record conservative implementation decisions for the Files preview/transfer integration, open-ended DAV absence support, unsigned setup-event policy, and app disable/uninstall behavior in `research.md`. Maintainer review was unavailable; the recorded decisions are not maintainer approval.
- [X] T002 [P] Create the bundled app skeleton, metadata, route/job registration points, and Vue entry points under `apps/offboarding/appinfo/`, `apps/offboarding/lib/`, `apps/offboarding/src/`, `apps/offboarding/templates/`, and `apps/offboarding/tests/`.
- [X] T003 Add app navigation and permission declarations for the plan and administration pages in `apps/offboarding/appinfo/`.

---

## Phase 2: Foundational

**Purpose**: Provide shared persistence, authorization, response handling, and background-job infrastructure required by all stories.

**⚠️ CRITICAL**: Complete this phase before user-story implementation.

- [X] T004 [P] Add shared OCS response/error handling and route registration for authenticated app operations in `apps/offboarding/lib/Controller/` and `apps/offboarding/appinfo/routes.php`.
- [X] T005 [P] Add reusable authorization service and unit tests for instance administrators, delegated administrators, subadmins/team leads, participants, and hidden-resource responses in `apps/offboarding/lib/Service/AuthorizationService.php` and `apps/offboarding/tests/Unit/Service/AuthorizationServiceTest.php`.
- [X] T006 Add app-owned database migration and mapper conventions for transactional writes, schema versioning, and unique/open-plan constraints in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`.
- [X] T007 Add shared background-job registration, due-work scheduling, and lease/lock helpers in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/BackgroundJob/`.
- [X] T008 Add common Vue API client, permission-aware page bootstrap, and UI test setup in `apps/offboarding/src/` and `apps/offboarding/tests/Unit/`.

**Checkpoint**: Shared app services, persistence patterns, authorization, and job registration are available.

---

## Phase 3: User Story 1 - Schedule an offboarding plan (Priority: P1) 🎯 MVP

**Goal**: Authorized actors can create, inspect, update, and cancel one open plan per leaver; participants see the plan and receive notices.

**Independent Test**: Create a plan for an account within the actor's authority and verify its successor, cutoff, status, source, visibility, and notices; confirm unauthorized requests reveal no plan data and a second request updates the open plan.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add plan lifecycle, cutoff-time, uniqueness, and authorization service tests in `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`.
- [ ] T010 [P] [US1] Add OCS contract/controller tests for create, list, read, edit, cancel, hidden plans, and conflicts in `apps/offboarding/tests/Integration/Controller/PlanControllerTest.php`.
- [X] T011 [P] [US1] Add plan page and role-filtered rendering tests in `apps/offboarding/tests/Unit/PlanPage.test.ts`.

### Implementation for User Story 1

- [ ] T012 [US1] Implement the `OffboardingPlan` schema, indexes, entity, and mapper in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`; use the canonical field definitions in `specs/001-offboarding-handover/data-model.md` for `OffboardingPlan.id`, `OffboardingPlan.leaver_uid`, `OffboardingPlan.successor_uid`, `OffboardingPlan.last_working_day`, `OffboardingPlan.cutoff_at`, `OffboardingPlan.instance_timezone`, `OffboardingPlan.status`, `OffboardingPlan.source`, `OffboardingPlan.creator_uid`, `OffboardingPlan.creator_connector_id`, `OffboardingPlan.open_leaver_uid`, `OffboardingPlan.cutoff_started_at`, `OffboardingPlan.version`, `OffboardingPlan.created_at`, and `OffboardingPlan.updated_at`.
- [X] T013 [US1] Implement plan creation/update/cancel lifecycle, enabled-successor validation, immediate due handling for today/past dates, instance-timezone cutoff calculation, and optimistic version checks in `apps/offboarding/lib/Service/PlanService.php`.
- [X] T014 [US1] Implement plan authorization and role-filtered plan retrieval through `apps/offboarding/lib/Service/AuthorizationService.php` and `apps/offboarding/lib/Service/PlanService.php`, checking authority before protected plan reads or mutations.
- [X] T015 [US1] Implement plan list/detail/create/update/cancel OCS operations and validation responses in `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/appinfo/routes.php`.
- [ ] T016 [US1] Implement the participant plan list/detail and authorized management form in `apps/offboarding/src/` and `apps/offboarding/templates/`.
- [X] T017 [US1] Implement in-app and email plan creation/change/cancellation notices for the leaver, successor, and relevant parties in `apps/offboarding/lib/Notification/` and `apps/offboarding/lib/Service/PlanService.php`.

**Checkpoint**: A plan can be scheduled and managed independently, with authorization and participant notices enforced.

---

## Phase 4: User Story 2 - Prepare the handover (Priority: P1)

**Goal**: The successor reviews read-only current work and notes while the leaver manages personal-folder designations, exports, and handover notes.

**Independent Test**: With an open plan, verify successor read-only access to files, deleted items, and versions; verify the leaver can mark/unmark folders, export one archive, and edit notes; verify other roles see only aggregate personal-folder information.

### Tests for User Story 2

- [ ] T018 [P] [US2] Add personal-folder, note, export, and privacy-filter service tests in `apps/offboarding/tests/Unit/Service/PreparationServiceTest.php`.
- [ ] T019 [P] [US2] Add preview read/write denial and Files-context integration tests in `apps/offboarding/tests/Integration/Files/HandoverPreviewTest.php`.
- [ ] T020 [P] [US2] Add preparation page and folder-note rendering tests in `apps/offboarding/tests/Unit/PreparationPageTest.ts`.

### Implementation for User Story 2

- [ ] T021 [US2] Implement the `PersonalFolderDesignation` and `HandoverNote` schema, entities, and mappers in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`; cite `specs/001-offboarding-handover/data-model.md` for `PersonalFolderDesignation.id`, `PersonalFolderDesignation.plan_id`, `PersonalFolderDesignation.file_id`, `PersonalFolderDesignation.marked_at`, `PersonalFolderDesignation.state`, `PersonalFolderDesignation.size_bytes_snapshot`, `PersonalFolderDesignation.removed_at`, `HandoverNote.id`, `HandoverNote.plan_id`, `HandoverNote.file_id`, `HandoverNote.body`, `HandoverNote.created_at`, and `HandoverNote.updated_at`.
- [X] T022 [US2] Implement leaver-only folder marking/unmarking, nested-selection normalization, aggregate count/size filtering, and note create/update/read rules in `apps/offboarding/lib/Service/PreparationService.php`.
- [X] T023 [US2] Implement personal-folder and note OCS operations with cutoff-state checks and object-level authorization in `apps/offboarding/lib/Controller/PreparationController.php` and `apps/offboarding/appinfo/routes.php`.
- [X] T024 [US2] Implement one queued or streamed archive export for the leaver's marked folders, including nested contents, in `apps/offboarding/lib/Service/PersonalFolderExportService.php` and `apps/offboarding/lib/BackgroundJob/`.
- [ ] T025 [US2] Implement the read-only live preview adapter for files, deleted items, and versions through the maintainer-approved Files integration; deny writes/deletes and expose preview navigation in every affected Files context under `apps/offboarding/` and the agreed Files integration path.
- [ ] T026 [US2] Implement the successor preparation view and leaver folder/note/export controls in `apps/offboarding/src/` and `apps/offboarding/templates/`, with personal folder names and contents rendered only for the leaver.
- [X] T027 [US2] Implement the three-day-before-cutoff personal-folder reminder job and notification in `apps/offboarding/lib/BackgroundJob/` and `apps/offboarding/lib/Notification/`.

**Checkpoint**: The successor can prepare from a read-only preview while the leaver controls private folders and handover notes.

---

## Phase 5: User Story 3 - Complete cutoff and continue work (Priority: P1)

**Goal**: Due plans run ordered, resumable cutoff steps that disable access, remove personal data, transfer work and responsibilities, configure absence, and produce a report.

**Independent Test**: Run a due plan on a disposable live instance; confirm access revocation, permanent private-data removal, retained work/share/group continuity, replacement absence, a complete report, and safe retry from an injected failed step.

### Tests for User Story 3

- [ ] T028 [P] [US3] Add ordered-step, lease recovery, stop-on-failure, and retry-idempotency tests in `apps/offboarding/tests/Unit/Service/CutoffServiceTest.php`.
- [ ] T029 [P] [US3] Add integration tests for account/token/device actions, personal-data/version removal, files/shares/groups transfer, and DAV absence in `apps/offboarding/tests/Integration/Service/CutoffIntegrationTest.php`.
- [ ] T030 [P] [US3] Add report snapshot and authorized print-view tests in `apps/offboarding/tests/Integration/Controller/ReportControllerTest.php`.

### Implementation for User Story 3

- [ ] T031 [US3] Implement the `CutoffStep` schema, entity, and mapper in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`; cite `specs/001-offboarding-handover/data-model.md` for `CutoffStep.id`, `CutoffStep.plan_id`, `CutoffStep.sequence`, `CutoffStep.step_key`, `CutoffStep.status`, `CutoffStep.attempt_count`, `CutoffStep.started_at`, `CutoffStep.completed_at`, `CutoffStep.checkpoint`, `CutoffStep.result`, `CutoffStep.error_code`, `CutoffStep.error_message`, and `CutoffStep.lease_until`.
- [X] T032 [US3] Implement fixed ordered step creation, due-plan claiming, lease recovery, per-step checkpoint/result persistence, first-failure stopping, and retry-from-failure orchestration in `apps/offboarding/lib/Service/CutoffService.php` and `apps/offboarding/lib/BackgroundJob/CutoffJob.php`.
- [ ] T033 [US3] Implement the access-revocation step for account disablement, sessions, app passwords, remembered logins, and registered-device wipe requests in `apps/offboarding/lib/Service/Cutoff/DisableAccessStep.php`.
- [ ] T034 [US3] Implement permanent removal of designated folders and their versions without trash or transfer, recording sanitized counts and outcomes in `apps/offboarding/lib/Service/Cutoff/RemovePersonalDataStep.php`.
- [ ] T035 [US3] Implement deterministic dated handover-folder creation and resumable transfer of retained files using the approved Files integration in `apps/offboarding/lib/Service/Cutoff/TransferFilesStep.php`.
- [ ] T036 [US3] Implement outgoing user, group, mail, federated, and public share reconciliation, including pre-cutoff preview shares and per-type outcome capture, in `apps/offboarding/lib/Service/Cutoff/ReconcileSharesStep.php`.
- [ ] T037 [US3] Implement incoming-share transfer for leaver-group members and notifications to other incoming-share owners in `apps/offboarding/lib/Service/Cutoff/ReconcileSharesStep.php` and `apps/offboarding/lib/Notification/`.
- [ ] T038 [US3] Implement successor group membership and group-admin transfer while preserving the leaver's memberships and excluding `admin` in `apps/offboarding/lib/Service/Cutoff/TransferGroupsStep.php`.
- [ ] T039 [US3] Implement the open-ended replacement absence using the maintainer-approved DAV integration and configured message template in `apps/offboarding/lib/Service/Cutoff/SetAbsenceStep.php`.
- [X] T040 [US3] Implement `HandoverReport` persistence and report snapshot generation in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Service/ReportService.php`; cite `specs/001-offboarding-handover/data-model.md` for `HandoverReport.id`, `HandoverReport.plan_id`, `HandoverReport.snapshot`, and `HandoverReport.created_at`.
- [X] T041 [US3] Implement authorized print-ready report rendering and browser Print/Save as PDF access for the creator, successor, and authorized administrators in `apps/offboarding/lib/Controller/ReportController.php`, `apps/offboarding/templates/`, and `apps/offboarding/src/`.
- [X] T042 [US3] Implement failed-plan inspection and retry-from-first-failed-step operations in `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/lib/Service/CutoffService.php`.
- [ ] T043 [US3] Validate cutoff, failure injection, and retry behavior on a disposable live instance using scenarios in `specs/001-offboarding-handover/quickstart.md`.

**Checkpoint**: Cutoff is durable and retryable; transferred work remains usable and the report accounts for all required outcomes.

---

## Phase 6: User Story 4 - Let an HR system manage plans (Priority: P2)

**Goal**: Administrators configure HR connectors; authenticated, idempotent events create/update/cancel plans and HR can receive or poll status.

**Independent Test**: Configure a connector, submit valid signed events, replay an event ID, try ambiguous account matches and invalid signatures, and verify plan changes, callback retries, and authenticated polling.

### Tests for User Story 4

- [ ] T044 [P] [US4] Add HMAC, timestamp-window, setup-preview, connector-state, and event-idempotency tests in `apps/offboarding/tests/Unit/Service/HrEventServiceTest.php`.
- [ ] T045 [P] [US4] Add webhook/status-polling and outbound callback retry contract tests in `apps/offboarding/tests/Integration/Controller/HrWebhookControllerTest.php` and `apps/offboarding/tests/Integration/Service/StatusCallbackServiceTest.php`.
- [ ] T046 [P] [US4] Add connector management and event-delivery UI tests in `apps/offboarding/tests/Unit/ConnectorSettingsTest.ts`.

### Implementation for User Story 4

- [ ] T047 [US4] Implement `HRConnector` and `HREvent` schema, entities, and mappers in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`; cite `specs/001-offboarding-handover/data-model.md` for `HRConnector.id`, `HRConnector.name`, `HRConnector.product`, `HRConnector.field_mapping`, `HRConnector.state`, `HRConnector.secret_ciphertext`, `HRConnector.default_callback_url`, `HRConnector.created_by`, `HRConnector.created_at`, `HRConnector.updated_at`, `HRConnector.last_authenticated_at`, `HREvent.id`, `HREvent.connector_id`, `HREvent.external_event_id`, `HREvent.event_type`, `HREvent.received_at`, `HREvent.occurred_at`, `HREvent.signed_at`, `HREvent.payload_hash`, `HREvent.leaver_uid`, `HREvent.successor_uid`, `HREvent.plan_id`, `HREvent.state`, `HREvent.callback_url`, and `HREvent.latest_callback_result`.
- [X] T048 [US4] Implement raw-body bounded webhook parsing, timestamped HMAC-SHA256 verification, constant-time comparison, primary-email resolution, unsigned setup preview, signed promotion to live, idempotent receipt processing, and plan application in `apps/offboarding/lib/Controller/HrWebhookController.php` and `apps/offboarding/lib/Service/HrEventService.php`.
- [X] T049 [US4] Implement connector credential encryption, one-time secret display on create/rotate, pause/resume/delete, field mapping validation, and delivery inspection in `apps/offboarding/lib/Service/HrConnectorService.php` and `apps/offboarding/lib/Controller/ConnectorController.php`.
- [ ] T050 [US4] Implement `StatusCallback` and `CallbackAttempt` persistence in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`; cite `specs/001-offboarding-handover/data-model.md` for `StatusCallback.id`, `StatusCallback.callback_event_id`, `StatusCallback.plan_id`, `StatusCallback.originating_hr_event_id`, `StatusCallback.connector_id`, `StatusCallback.destination_url`, `StatusCallback.status`, `StatusCallback.step`, `StatusCallback.message`, `StatusCallback.state`, `StatusCallback.created_at`, `CallbackAttempt.id`, `CallbackAttempt.callback_id`, `CallbackAttempt.attempt_number`, `CallbackAttempt.scheduled_at`, `CallbackAttempt.attempted_at`, `CallbackAttempt.http_status`, `CallbackAttempt.result`, and `CallbackAttempt.error_summary`.
- [ ] T051 [US4] Implement signed outbound callback delivery, HTTPS/egress validation, increasing retry delays capped at 24 hours, sanitized attempt history, and connector-authenticated status polling in `apps/offboarding/lib/Service/StatusCallbackService.php`, `apps/offboarding/lib/BackgroundJob/CallbackJob.php`, and `apps/offboarding/lib/Controller/HrWebhookController.php`.
- [ ] T052 [US4] Implement administrator connector list/detail/create/pause/resume/delete/rotate and recent event/callback views in `apps/offboarding/src/`, `apps/offboarding/lib/Controller/ConnectorController.php`, and `apps/offboarding/templates/`.
- [ ] T053 [US4] Validate signed/unsigned setup events, duplicate delivery, matching, callback retry, and poll behavior against a controlled receiver using `specs/001-offboarding-handover/quickstart.md`.

**Checkpoint**: HR event processing follows the documented webhook contract and shares the manual plan lifecycle safely.

---

## Phase 7: User Story 5 - Oversee, audit, and report offboarding (Priority: P2)

**Goal**: Authorized administrators oversee plans and connectors, inspect failures and delivery history, and review durable audit records and completion reports.

**Independent Test**: Review open, completed, failed, and HR-created plans as administrators and team leads; verify authority boundaries, audit outcomes, delivery inspection, retry controls, and report contents.

### Tests for User Story 5

- [ ] T054 [P] [US5] Add delegated administration, audit filtering, connector inspection, and retry authorization tests in `apps/offboarding/tests/Integration/Controller/AdminControllerTest.php`.
- [ ] T055 [P] [US5] Add admin settings, audit history, and plan status UI tests in `apps/offboarding/tests/Unit/AdminPageTest.ts`.

### Implementation for User Story 5

- [ ] T056 [US5] Implement `OffboardingAuditEntry` append-only schema, entity, and mapper in `apps/offboarding/lib/Migration/` and `apps/offboarding/lib/Db/`; cite `specs/001-offboarding-handover/data-model.md` for `OffboardingAuditEntry.id`, `OffboardingAuditEntry.plan_id`, `OffboardingAuditEntry.connector_id`, `OffboardingAuditEntry.hr_event_id`, `OffboardingAuditEntry.actor_uid`, `OffboardingAuditEntry.action`, `OffboardingAuditEntry.occurred_at`, `OffboardingAuditEntry.outcome`, and `OffboardingAuditEntry.details`.
- [X] T057 [US5] Implement sanitized audit recording for plan changes, cutoff start/step/retry/completion, HR receipt/result, and connector state/credential changes in `apps/offboarding/lib/Service/AuditService.php` and the relevant plan, cutoff, and connector services.
- [X] T058 [US5] Implement administrator settings for team-lead plan access, default cutoff time, and absence template in `apps/offboarding/lib/Controller/SettingsController.php`, `apps/offboarding/lib/Service/SettingsService.php`, and `apps/offboarding/src/`.
- [ ] T059 [US5] Implement authorized admin plan/connector lists, status and failed-step inspection, delivery/callback history, audit history, and retry controls in `apps/offboarding/lib/Controller/AdminController.php`, `apps/offboarding/lib/Service/AdminOverviewService.php`, and `apps/offboarding/src/`.
- [ ] T060 [US5] Validate delegated administration boundaries, audit entries, failure inspection, and report access on a disposable live instance using `specs/001-offboarding-handover/quickstart.md`.

**Checkpoint**: Administrators can oversee the lifecycle without gaining access to personal folder names or contents.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Run repository checks and verify cross-story behavior before handoff.

- [ ] T061 [P] Run the PHP unit/integration suites and Vue tests for `apps/offboarding/tests/`, fixing failures in the corresponding `apps/offboarding/` implementation files.
- [X] T062 [P] Run `npm run build` for the app interface in `apps/offboarding/` and resolve build errors in its Vue/TypeScript sources.
- [X] T063 Run `build/autoloaderchecker.sh` from the repository root after adding PHP files under `apps/offboarding/`.
- [ ] T064 Run the complete live-instance validation in `specs/001-offboarding-handover/quickstart.md`, including Files contexts, permission boundaries, cutoff, retry, HR callbacks, and audit/report review.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 is a prerequisite for implementation because the plan requires maintainer agreement on cross-subsystem contracts. T002-T003 establish the app and may proceed in parallel with design-ticket discussion.
- **Foundational (Phase 2)**: Depends on app scaffolding; authorization, persistence, routing, and job foundations block story implementation.
- **User Stories**: US1 follows the foundation. US2 builds on open-plan lifecycle from US1. US3 builds on US1 plans and US2 personal-folder designations/preview shares. US4 applies the US1 plan lifecycle. US5 oversees the records and operations established by US1, US3, and US4.
- **Polish (Phase 8)**: Depends on all selected stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes the plan lifecycle used by later stories.
- **US2 (P1)**: Starts after US1 plan lifecycle; adds folder preparation and preview behavior.
- **US3 (P1)**: Starts after US1 and US2; consumes plan, designation, and preview collaboration data.
- **US4 (P2)**: Starts after US1 plan lifecycle; HR creates/updates the same plans and reports status.
- **US5 (P2)**: Starts after US1, US3, and US4 data is available for oversight and reporting.

### Parallel Opportunities

- T002 and T003 can proceed independently; after the foundation, story test files marked `[P]` can be authored in parallel.
- Within US1, plan UI tests and controller/service tests can proceed in parallel; notification UI and backend work can be split after the plan service contract is fixed.
- Within US2, preview adapter work and personal-folder/note service work can proceed in parallel after maintainer integration decisions; their tests are separately scoped.
- Within US3, independent cutoff step adapters (access, personal data, files, shares, groups, absence) can be implemented in parallel after the ordered-step service contract is fixed.
- Within US4, inbound event processing, connector administration UI, and callback persistence/delivery can proceed in parallel after the event and connector model contract is fixed.
- Within US5, admin UI and audit query work can proceed in parallel after audit event shapes and settings API are fixed.

## Parallel Examples

### User Story 1

```text
T009 plan lifecycle service tests
T010 OCS plan controller tests
T011 plan page rendering tests
```

### User Story 2

```text
T018 preparation service tests
T019 Files preview integration tests
T020 preparation page tests
```

### User Story 3

```text
T033 access revocation step
T034 personal-data removal step
T035 retained-file transfer step
T038 group transfer step
T039 absence step
```

### User Story 4

```text
T044 HR event service tests
T045 webhook and callback contract tests
T046 connector UI tests
```

### User Story 5

```text
T054 admin controller tests
T055 admin page tests
```

## Implementation Strategy

### MVP First

1. Complete Phase 1, including maintainer agreement on integration boundaries.
2. Complete Phase 2 foundational work.
3. Complete Phase 3 (US1) to deliver authorized plan scheduling, updates, cancellation, and notices.
4. Validate US1 independently against its test criteria before extending the workflow.

### Incremental Delivery

1. Add US2 preparation and privacy controls.
2. Add US3 cutoff orchestration and reports.
3. Add US4 HR integration.
4. Add US5 administrator oversight and audit views.
5. Complete cross-story automated and live-instance validation.

## Notes

- `[P]` means the task touches a separate file set and has no dependency on incomplete work.
- `[US#]` identifies the user story served by that task.
- Data-model field citations point to the canonical constraints; do not duplicate those constraints in implementation task text.
- Implement authorization in services before loading or mutating protected plan data.
- Use approved public Nextcloud integration boundaries and avoid direct writes to other apps' tables.
- Validate runtime changes on a disposable live Nextcloud instance; follow `specs/001-offboarding-handover/quickstart.md`.
