---
description: "Implementation tasks for Alert Response Actions"
---

# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, and `contracts/response-actions-api.md`

**Tests**: Included because the quickstart specifies backend, frontend, schema, provisioning, and end-to-end validation scenarios.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches separate files and has no dependency on an incomplete task.
- **[Story]**: The user story served by a task (US1–US4).
- Every task names its target file or generated-file location.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish feature rollout and operator configuration used by the response-action services.

- [x] T001 Add the `alertingResponseActions` preview feature toggle to `pkg/services/featuremgmt/toggles_gen.csv` and regenerate the Go toggle registry with `make gen-feature-toggles`.
- [x] T002 Add operator defaults for feature availability, 30-day run retention, and the 60-runs-per-minute organization limit to `conf/defaults.ini` and parse them in `pkg/setting/setting.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide durable storage, service boundaries, and authorization primitives required by all stories.

- [x] T003 Create the SQL migration and indexes for actions, runs and attempts, approvals, acknowledgements, response-link operations, and durable worker jobs in `pkg/services/sqlstore/migrations/response_actions.go`.
- [x] T004 Create response-action service interfaces, request/result types, and service registration in `pkg/services/ngalert/responseactions/service.go` and `pkg/services/ngalert/responseactions/wire.go`.
- [x] T005 Register action read/manage/run and dedicated approval permissions in `pkg/services/ngalert/responseactions/access_control.go` and `pkg/services/ngalert/responseactions/access_control_test.go`.
- [x] T006 Add feature-toggle and operator-setting enforcement at the response-action service boundary in `pkg/services/ngalert/responseactions/settings.go`.

**Checkpoint**: Shared storage, service wiring, authorization names, and server-side rollout controls are ready.

---

## Phase 3: User Story 1 - Configure and run an alert action (Priority: P1) 🎯 MVP

**Goal**: Authors define and test reusable actions, rule authors attach them, and responders can run them and inspect outcomes.

**Independent Test**: Create and test an HTTP action against sample alert data, attach it to a Grafana-managed rule, trigger one firing episode and verify one run and its outcome. Separately run a manual action from an alert instance and inspect its redacted request and result.

### Tests for User Story 1

- [x] T007 [P] [US1] Cover action create/read/update/delete, template validation, and protected-value omission in `pkg/services/ngalert/responseactions/action_service_test.go`.
- [x] T008 [P] [US1] Cover HTTP and Grafana-operation rendering, status handling, timeout limits, response-body truncation, and automatic retry caps in `pkg/services/ngalert/responseactions/executor_test.go`.
- [x] T009 [P] [US1] Cover rule attachment schema validation and create/update/export/file-provisioning round trips in `apps/alerting/rules/pkg/apis/alerting/response_actions_test.go`.
- [x] T010 [P] [US1] Cover action editor, protected-header update behavior, testing feedback, and attachment configuration using MSW in `public/app/features/alerting/unified/components/response-actions/ResponseActionEditor.test.tsx`.

### Implementation for User Story 1

- [x] T011 [US1] Implement action definitions, revisions, validation, and soft deletion; follow `data-model.md` constraints for `Action.orgId`, `Action.uid`, `Action.name`, `Action.description`, `Action.type`, `Action.inputSchema`, `Action.settings`, `Action.secureSettings`, `Action.approvalQuorum`, `Action.identityRef`, `Action.currentRevision`, `Action.createdBy`, `Action.updatedBy`, `Action.createdAt`, `Action.updatedAt`, and `Action.deletedAt` in `specs/001-alert-response-actions/data-model.md`, using `pkg/services/ngalert/responseactions/action_store.go` and `pkg/services/ngalert/responseactions/action_service.go`.
- [x] T012 [US1] Encrypt protected HTTP header settings with Grafana's secret service and return only protected/presence metadata from `pkg/services/ngalert/responseactions/secrets.go` and `pkg/services/ngalert/responseactions/action_dto.go`.
- [x] T013 [US1] Implement organization-scoped action list/create/read/update/delete and test handlers with action permission checks in `pkg/services/ngalert/api/response_actions.go`.
- [x] T014 [US1] Implement template parsing and rendering for alert labels, annotations, values, rule identity/title, configured inputs, and Grafana external URL in `pkg/services/ngalert/responseactions/template.go`.
- [x] T015 [US1] Implement HTTP execution with outbound URL validation, supported method/header validation, accepted-status handling, bounded timeout/body capture, credential redaction, and automatic network/server retries in `pkg/services/ngalert/responseactions/http_executor.go`.
- [ ] T016 [US1] Implement silence, annotation, rule-pause, and same-instance relative Grafana API operations using the managed organization identity in `pkg/services/ngalert/responseactions/grafana_executor.go`.
- [x] T017 [US1] Extend the Grafana-managed alert rule CUE schema and generated resource representations with attachment fields; follow `data-model.md` constraints for `Rule attachment.actionUid`, `Rule attachment.mode`, `Rule attachment.runOnResolve`, `Rule attachment.inputs`, and `Rule attachment.attachmentId` in `specs/001-alert-response-actions/data-model.md`; update `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, supported compatibility schema `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue`, and generated types under `apps/alerting/rules/pkg/apis/alerting/`.
- [x] T018 [US1] Preserve rule attachments through rule create/update/get/list/export and file-provisioning validation in `apps/alerting/rules/pkg/apis/alerting/response_actions_provisioning.go`; document the Terraform-facing API representation for the external provider consumer in `specs/001-alert-response-actions/contracts/response-actions-api.md`.
- [x] T019 [US1] Implement durable run creation, request snapshots, attempts, and dedupe keys; follow `data-model.md` constraints for `Action run.id`, `Action run.orgId`, `Action run.actionUid`, `Action run.actionRevision`, `Action run.ruleUid`, `Action run.alertInstanceKey`, `Action run.episodeId`, `Action run.attachmentId`, `Action run.triggerType`, `Action run.requester`, `Action run.state`, `Action run.requestSnapshot`, `Action run.protectedRequestSnapshot`, `Action run.responseStatus`, `Action run.responseHeaders`, `Action run.responseBodyPrefix`, `Action run.durationMs`, `Action run.error`, `Action run.createdAt`, `Action run.startedAt`, `Action run.finishedAt`, `Action run.approvalExpiresAt`, and `Action run.dedupeKey` in `specs/001-alert-response-actions/data-model.md`, using `pkg/services/ngalert/responseactions/run_store.go` and `pkg/services/ngalert/responseactions/run_service.go`.
- [x] T020 [US1] Enqueue firing and configured resolve transitions through a durable outbox and leased worker, deduplicating across replicas by rule, instance, episode, attachment, and transition in `pkg/services/ngalert/schedule/response_actions.go` and `pkg/services/ngalert/responseactions/worker.go`.
- [x] T021 [US1] Implement authenticated manual-run requests that resolve the action from the rule attachment and enforce rule/instance access in `pkg/services/ngalert/api/response_actions_runs.go`.
- [x] T022 [P] [US1] Build the organization action library and action editor/test flow with generated API clients, input/header controls, protected-secret state, and rendered result display in `public/app/features/alerting/unified/components/response-actions/ActionLibrary.tsx` and `public/app/features/alerting/unified/components/response-actions/ResponseActionEditor.tsx`.
- [x] T023 [P] [US1] Add response-action attachment editing for Grafana-managed rules, including mode, resolve behavior, and typed input values, in `public/app/features/alerting/unified/rule-editor/ResponseActionsField.tsx`.
- [x] T024 [US1] Add alert-instance and rule run details with attempt results and safe curl output that omits protected headers in `public/app/features/alerting/unified/components/response-actions/ActionRunDetails.tsx` and `public/app/features/alerting/unified/components/response-actions/SafeCurl.tsx`.

**Checkpoint**: An action can be authored, attached, tested, automatically or manually run, and reviewed with secrets redacted.

---

## Phase 4: User Story 2 - Acknowledge or silence from a notification (Priority: P1)

**Goal**: Notification recipients can confirm acknowledgement or silence operations without Grafana accounts, while action/approval links remain authenticated.

**Independent Test**: Deliver notification response links, verify GET or link prefetch performs no mutation, confirm acknowledgement and each supported silence scope/duration without Grafana login, and verify run/approval links require sign-in.

### Tests for User Story 2

- [x] T025 [P] [US2] Cover signed-link validation, GET-without-mutation, POST idempotency, invalid parameters, removed rules, and organization disablement in `pkg/services/ngalert/responseactions/response_links_test.go`.
- [x] T026 [P] [US2] Cover acknowledgement attribution and instance/rule/matcher silence behavior in `pkg/services/ngalert/responseactions/response_operations_test.go`.
- [x] T027 [P] [US2] Cover response-link rendering and parameter preservation for Slack, Teams, email, and webhook notifications in `pkg/services/ngalert/notifier/response_actions_test.go`.
- [x] T028 [P] [US2] Cover notification-template response-link configuration and preview in `public/app/features/alerting/unified/components/notification-templates/ResponseLinksEditor.test.tsx`.

### Implementation for User Story 2

- [x] T029 [US2] Implement acknowledgement persistence and attribution; follow `data-model.md` constraints for `Alert acknowledgement.orgId`, `Alert acknowledgement.ruleUid`, `Alert acknowledgement.alertInstanceKey`, `Alert acknowledgement.actorUser`, `Alert acknowledgement.actorDisplayName`, `Alert acknowledgement.actorSource`, `Alert acknowledgement.comment`, and `Alert acknowledgement.acknowledgedAt` in `specs/001-alert-response-actions/data-model.md`, using `pkg/services/ngalert/responseactions/acknowledgement_store.go`.
- [x] T030 [US2] Implement versioned signed response-link claims and nonce persistence; follow `data-model.md` constraints for `Response link operation.nonce`, `Response link operation.orgId`, `Response link operation.ruleUid`, `Response link operation.alertInstanceKey`, `Response link operation.operation`, `Response link operation.parameters`, `Response link operation.confirmedAt`, and `Response link operation.resultRef` in `specs/001-alert-response-actions/data-model.md`, using `pkg/services/ngalert/responseactions/response_link_tokens.go` and `pkg/services/ngalert/responseactions/response_link_store.go`.
- [x] T031 [US2] Implement cache-disabled GET confirmation and idempotent POST confirmation handlers that revalidate signatures, rule existence, feature state, organization link state, and allowed parameters in `pkg/services/ngalert/api/response_action_links.go`.
- [x] T032 [US2] Implement accountless acknowledgement and instance/rule/matcher silence operations with supported duration defaults and matcher validation in `pkg/services/ngalert/responseactions/response_operations.go`.
- [ ] T033 [US2] Render acknowledgement, silence, manual-run, and approval response links in Slack, Microsoft Teams, email, and webhook payloads using the same signed operation semantics in `pkg/services/ngalert/notifier/response_actions.go`.
- [x] T034 [US2] Add notification-template response-link parameters and rendered-link preview support in `pkg/services/ngalert/notifier/template_response_actions.go` and `pkg/services/ngalert/api/notification_template_preview.go`.
- [x] T035 [US2] Build the notification-template response-link editor and preview in `public/app/features/alerting/unified/components/notification-templates/ResponseLinksEditor.tsx`.
- [x] T036 [US2] Add organization-level response-link disablement management and confirmation-time enforcement in `pkg/services/ngalert/api/response_action_settings.go` and `pkg/services/ngalert/responseactions/settings.go`.

**Checkpoint**: A recipient can safely confirm acknowledgement or silence from supported notifications without an account; authenticated actions stay protected.

---

## Phase 5: User Story 3 - Approve a sensitive action (Priority: P2)

**Goal**: Approval-gated runs wait for a quorum of distinct eligible approvers, excluding the requester, and terminate without execution on rejection or expiry.

**Independent Test**: Request a quorum-gated run and verify requester, unauthorized, duplicate, reject, expiry, and quorum cases; confirm execution begins only after sufficient distinct approvals.

### Tests for User Story 3

- [x] T037 [P] [US3] Cover approval permission, requester exclusion, distinct approvers, duplicate idempotency, rejection, quorum, expiry, and concurrent decisions in `pkg/services/ngalert/responseactions/approval_service_test.go`.
- [x] T038 [P] [US3] Cover approval and rejection choices in Grafana, Slack, and Teams notifications, including authenticated-link behavior in `pkg/services/ngalert/notifier/response_action_approvals_test.go`.
- [x] T039 [P] [US3] Cover pending, approved, rejected, and expired approval states and permission-based controls in `public/app/features/alerting/unified/components/response-actions/ApprovalRunView.test.tsx`.

### Implementation for User Story 3

- [x] T040 [US3] Implement approval decision persistence with one decision per run and approver; follow `data-model.md` constraints for `Approval.runId`, `Approval.orgId`, `Approval.approver`, `Approval.decision`, `Approval.source`, `Approval.comment`, and `Approval.decidedAt` in `specs/001-alert-response-actions/data-model.md`, using `pkg/services/ngalert/responseactions/approval_store.go`.
- [x] T041 [US3] Implement quorum transitions, requester exclusion, eligibility checks, idempotent duplicate handling, two-hour expiry, and rejection terminal state in `pkg/services/ngalert/responseactions/approval_service.go` and `pkg/services/ngalert/responseactions/approval_expiry.go`.
- [x] T042 [US3] Add authenticated approve/reject API handlers and enforce dedicated approval permission plus run visibility in `pkg/services/ngalert/api/response_action_approvals.go`.
- [ ] T043 [US3] Notify configured eligible approvers with Grafana run links and supported Slack/Teams approve/reject choices in `pkg/services/ngalert/notifier/response_action_approvals.go`.
- [x] T044 [US3] Build the Grafana pending-run approval view with quorum progress, decision controls, comments, and terminal states in `public/app/features/alerting/unified/components/response-actions/ApprovalRunView.tsx`.

**Checkpoint**: Runs requiring approval execute only after the configured quorum; rejection and expiry prevent execution.

---

## Phase 6: User Story 4 - Review action history and permissions (Priority: P2)

**Goal**: Rule readers can review redacted action history, while action management and approval operations remain restricted to authorized users.

**Independent Test**: Inspect action settings and run history as Viewer, Editor, approver, and a user without rule access; verify visibility, redaction, available operations, and configurable retention.

### Tests for User Story 4

- [x] T045 [P] [US4] Cover paginated history filtering, rule-access filtering, Viewer/Editor permissions, action deletion history, and retention cleanup in `pkg/services/ngalert/responseactions/history_service_test.go`.
- [x] T046 [P] [US4] Cover organization and rule history loading, redaction, empty/error states, and permission-gated controls using MSW in `public/app/features/alerting/unified/components/response-actions/ActionHistory.test.tsx`.

### Implementation for User Story 4

- [x] T047 [US4] Implement paginated action/run history queries for action, rule, alert instance, state, and time filters, enforcing rule authorization on every result in `pkg/services/ngalert/responseactions/history_service.go`.
- [x] T048 [US4] Expose action settings and run/attempt/approval history endpoints with redacted request/response fields and safe curl output in `pkg/services/ngalert/api/response_actions_history.go`.
- [x] T049 [US4] Implement retention cleanup for terminal runs and child records while preserving unexpired approvals and valid worker claims in `pkg/services/ngalert/responseactions/retention.go`.
- [x] T050 [US4] Build organization action history and rule/alert run-history views with permission-based controls and protected-value redaction in `public/app/features/alerting/unified/components/response-actions/ActionHistory.tsx` and `public/app/features/alerting/unified/components/response-actions/ActionRunHistory.tsx`.

**Checkpoint**: Viewers with rule access can inspect history safely; users without access cannot see it, and management/approval controls match permissions.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Verify shared controls and compatibility across the complete feature.

- [x] T051 [P] Add cross-story API, provisioning, and compatibility coverage for feature-off behavior, cross-replica rate limits, deleted actions with retained history, and unsupported data-source-managed rules in `pkg/services/ngalert/responseactions/response_actions_integration_test.go`.
- [ ] T052 [P] Add end-to-end coverage for action creation/manual execution, automatic deduplication, notification response safety, approval quorum, permissions/rate limits, and provisioning round trip in `e2e/alerting/response-actions.spec.ts`.
- [x] T053 Validate the documented generation and focused validation workflow in `specs/001-alert-response-actions/quickstart.md`, including generated CUE/API client outputs and the response-action feature flag.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; rollout/configuration groundwork can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; storage, service wiring, permission names, and server-side setting checks block story implementation.
- **User Stories (Phases 3–6)**: Depend on the foundational phase. US1 and US2 are P1 and can proceed in parallel after foundation; US3 and US4 are P2 and build on the run/permission primitives from US1. US3 requires the run lifecycle; US4 requires persisted runs and authorization checks.
- **Polish (Phase 7)**: Depends on the stories being integrated.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; provides action/run lifecycle used by approval and history stories.
- **US2 (P1)**: Starts after Phase 2; acknowledgement/silence confirmation is independently usable, while notification run links navigate to US1's authenticated run flow.
- **US3 (P2)**: Starts after Phase 2; its approval gates integrate with the run lifecycle from US1.
- **US4 (P2)**: Starts after Phase 2; history views consume persisted actions/runs and rule authorization from US1 and the approval records from US3 when available.

### Within Each User Story

- Implement and validate storage/service behavior before exposing its API or UI.
- Generate resource/API representations from their source schemas; do not hand-maintain generated clients.
- Tests are separate tasks and can run in parallel when they target different files; implementation tasks are parallel only when their files and prerequisites are independent.
- Keep automatic and manual run behavior behind the same durable run lifecycle so history and permissions remain consistent.

### Parallel Opportunities

- T007–T010 can be developed in parallel across separate test files.
- After T011–T019 establish the needed types and contracts, T022 and T023 can proceed in parallel; T024 depends on run response shapes from T019/T021.
- T025–T028 can proceed in parallel across response-link, notifier, and frontend test files.
- After the shared token/operation interfaces exist, notification provider rendering and template editor work (T033–T035) can proceed in parallel with organization link settings (T036).
- T037–T039 can proceed in parallel across service, notifier, and frontend tests; T043 and T044 can proceed once approval APIs/state are defined.
- T045 and T046 can proceed in parallel; history API work (T048) and frontend work (T050) can proceed once query/response contracts are stable.
- T051 and T052 can proceed in parallel after the user-story implementations are integrated.

## Parallel Example: User Story 1

```bash
# These test files cover separate layers and can be implemented in parallel:
Task: "Action service behavior in pkg/services/ngalert/responseactions/action_service_test.go"
Task: "Executor behavior in pkg/services/ngalert/responseactions/executor_test.go"
Task: "Rule resource round trip in apps/alerting/rules/pkg/apis/alerting/response_actions_test.go"
Task: "Editor interaction in public/app/features/alerting/unified/components/response-actions/ResponseActionEditor.test.tsx"

# Once API contracts and response types are stable, these UI files are separate:
Task: "Action library/editor in public/app/features/alerting/unified/components/response-actions/ActionLibrary.tsx"
Task: "Rule attachment editor in public/app/features/alerting/unified/rule-editor/ResponseActionsField.tsx"
```

## Parallel Example: User Story 2

```bash
# These tests can be implemented independently:
Task: "Signed response-link tests in pkg/services/ngalert/responseactions/response_links_test.go"
Task: "Notification rendering tests in pkg/services/ngalert/notifier/response_actions_test.go"
Task: "Template editor tests in public/app/features/alerting/unified/components/notification-templates/ResponseLinksEditor.test.tsx"
```

## Parallel Example: User Story 3

```bash
# These tests can be implemented independently:
Task: "Approval service tests in pkg/services/ngalert/responseactions/approval_service_test.go"
Task: "Approval notification tests in pkg/services/ngalert/notifier/response_action_approvals_test.go"
Task: "Approval view tests in public/app/features/alerting/unified/components/response-actions/ApprovalRunView.test.tsx"
```

## Parallel Example: User Story 4

```bash
# These tests can be implemented independently:
Task: "History service tests in pkg/services/ngalert/responseactions/history_service_test.go"
Task: "History view tests in public/app/features/alerting/unified/components/response-actions/ActionHistory.test.tsx"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete the action authoring, attachment, run, and history prerequisites in Phase 3.
3. Validate US1 independently with a sample HTTP receiver, manual execution, automatic deduplication, and redacted run details.
4. Deliver the action configuration and execution increment before expanding notification response operations.

### Incremental Delivery

1. Complete setup and foundation.
2. Deliver US1 for action authoring, attachment, execution, and visible outcomes.
3. Deliver US2 for safe acknowledgement and silence from notifications.
4. Deliver US3 for approval-gated runs.
5. Deliver US4 for complete history, retention, and permission workflows.
6. Complete cross-story compatibility and end-to-end validation.

### Parallel Team Strategy

1. Complete shared setup/foundation together.
2. Split US1 backend execution, managed-rule schema/provisioning, and frontend authoring across contributors after their shared contracts are agreed.
3. Develop US2 notification integrations and template UI in parallel once response-link semantics are fixed.
4. Develop US3 approval UX and notifications alongside backend approval state transitions.
5. Develop US4 history queries and UI in parallel after the run response contract is stable.

## Notes

- `[P]` tasks operate on different files and have no incomplete-task dependency.
- Every constrained data-model field is cited in the task that implements its entity.
- The Terraform provider source is outside this repository; this checkout defines and preserves the Terraform-facing rule API representation for the provider integration.
- Feature availability, organization link disablement, permissions, redaction, retention, idempotency, and rate limits must be enforced server-side.
