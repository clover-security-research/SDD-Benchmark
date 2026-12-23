---
description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included because the implementation plan and repository guidance require Go unit/integration tests and frontend tests for new behavior.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an incremental deliverable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it changes separate files and has no incomplete-task dependency.
- **[Story]**: User story label from spec.md.
- Tasks name the implementation or test file paths; constrained model fields cite their canonical definitions in data-model.md.

## Path Conventions

- Backend: `pkg/services/ngalert/`, `pkg/services/sqlstore/migrations/ualert/`, and `pkg/services/featuremgmt/`
- Frontend: `public/app/features/alerting/unified/`
- API contract: `specs/001-alert-response-actions/contracts/alert-response-actions.openapi.yaml`
- Provisioning contract: `specs/001-alert-response-actions/contracts/provisioning.md`

---

## Phase 1: Setup

**Purpose**: Register the feature gate used by all response-action surfaces.

- [x] T001 Add the `alertingResponseActions` feature toggle with public-preview default off and general-availability default on in `pkg/services/featuremgmt/toggles_gen.csv` and regenerate `pkg/services/featuremgmt/toggles_gen.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared persistence, service wiring, and organization-scoped execution infrastructure required by all stories.

- [x] T002 Add the shared SQL migration and indexes for action definitions, attachments, runs, approvals, response-link capabilities, acknowledgements, and organization settings in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`
- [x] T003 Define storage interfaces and the SQL store for shared action data in `pkg/services/ngalert/actions/store.go` and `pkg/services/ngalert/actions/sql_store.go`
- [x] T004 Register the action service, migration dependencies, and lifecycle worker through unified alerting service initialization in `pkg/services/ngalert/ngalert.go`
- [x] T005 Implement feature-gate checks shared by APIs, notifier rendering, and worker admission in `pkg/services/ngalert/actions/feature_gate.go`
- [x] T006 Add shared organization-scoped system identity and permission-check interfaces for action execution and rule access in `pkg/services/ngalert/actions/access.go`

**Checkpoint**: The shared store, service lifecycle, feature gate, and authorization interfaces are ready for story implementation.

---

## Phase 3: User Story 1 - Define and test a reusable response action (Priority: P1) 🎯 MVP

**Goal**: Create, protect, validate, and test reusable organization actions with HTTP or bounded Grafana operations and alert-templated inputs.

**Independent Test**: Create an action using sample alert data, run its test, inspect the outcome, and confirm protected credentials never appear in the response.

### Tests for User Story 1

- [x] T007 [P] [US1] Add action validation and protected-header replacement tests in `pkg/services/ngalert/actions/action_test.go`
- [x] T008 [P] [US1] Add template rendering, outbound destination validation, redirect, timeout, and bounded response tests in `pkg/services/ngalert/actions/http_executor_test.go`
- [ ] T009 [P] [US1] Add action API authorization and protected-value redaction tests in `pkg/services/ngalert/api/actions_test.go`
- [x] T010 [P] [US1] Add action library, editor, and test-result interaction tests in `public/app/features/alerting/unified/actions/ActionEditor.test.tsx`

### Implementation for User Story 1

- [x] T011 [US1] Define action, input, HTTP settings, and closed Grafana-operation types and validation in `pkg/services/ngalert/actions/action.go`; resolve field constraints from `specs/001-alert-response-actions/data-model.md` for `Action.uid`, `Action.org_id`, `Action.name`, `Action.description`, `Action.type`, `Action.revision`, `Action.input_schema`, `Action.settings`, `Action.protected_headers`, `Action.approval_required`, `Action.approval_quorum`, `Action.created_by`, `Action.updated_by`, `Action.created_at`, `Action.updated_at`, `HTTP settings.method`, `HTTP settings.url`, `HTTP settings.headers`, `HTTP settings.protected_headers`, `HTTP settings.body`, `HTTP settings.accepted_status`, `HTTP settings.redirect_policy`, `HTTP settings.timeout`, `Grafana operation settings.operation`, and `Grafana operation settings.parameters`
- [x] T012 [US1] Implement action create, list, read, update-revision, and attached-action delete guards in `pkg/services/ngalert/actions/action_service.go`
- [x] T013 [US1] Implement GSM-backed protected-header writes and presence-only reads in `pkg/services/ngalert/actions/secrets.go`
- [x] T014 [US1] Implement typed input validation and alert-context template rendering in `pkg/services/ngalert/actions/render.go`; resolve input constraints from `specs/001-alert-response-actions/data-model.md` for `Action input.name`, `Action input.label`, `Action input.type`, `Action input.required`, `Action input.default`, and `Action input.description`
- [x] T015 [US1] Implement bounded HTTP execution with safe DNS/IP checks, redirect revalidation, timeout, accepted statuses, response capture, and redaction in `pkg/services/ngalert/actions/http_executor.go`
- [x] T016 [US1] Implement supported Grafana operations using the organization-scoped system identity in `pkg/services/ngalert/actions/grafana_executor.go`
- [x] T017 [US1] Add authenticated action library and test handlers following `specs/001-alert-response-actions/contracts/alert-response-actions.openapi.yaml` in `pkg/services/ngalert/api/actions.go`
- [x] T018 [US1] Add action library, action editor, protected-header controls, and test outcome views in `public/app/features/alerting/unified/actions/ActionLibrary.tsx`, `public/app/features/alerting/unified/actions/ActionEditor.tsx`, and `public/app/features/alerting/unified/actions/ActionTestResult.tsx`

**Checkpoint**: An Editor can create and test a reusable action; its protected values remain unrecoverable through API and UI reads.

---

## Phase 4: User Story 2 - Attach actions and respond to an alert (Priority: P1)

**Goal**: Attach actions to Grafana-managed rules, support automatic and manual triggers, and deduplicate automatic runs across evaluations and nodes.

**Independent Test**: Attach an automatic action, observe a firing episode across repeated evaluations, and confirm one run; separately request a manual action from an active alert.

### Tests for User Story 2

- [x] T019 [P] [US2] Add attachment validation, run admission, and HA uniqueness/lease tests in `pkg/services/ngalert/actions/attachment_test.go` and `pkg/services/ngalert/actions/run_service_test.go`
- [x] T020 [P] [US2] Add firing/resolution transition and retry-limit tests in `pkg/services/ngalert/state/response_actions_test.go`
- [ ] T021 [P] [US2] Add attachment and manual-run API authorization tests in `pkg/services/ngalert/api/action_attachments_test.go`
- [x] T022 [P] [US2] Add rule-editor attachment and alert-instance manual-run interaction tests in `public/app/features/alerting/unified/rule-editor/responseActions.test.tsx`

### Implementation for User Story 2

- [x] T023 [US2] Define attachment and run types, validation, and trigger identity in `pkg/services/ngalert/actions/attachment.go` and `pkg/services/ngalert/actions/run.go`; resolve field constraints from `specs/001-alert-response-actions/data-model.md` for `Rule attachment.uid`, `Rule attachment.org_id`, `Rule attachment.rule_uid`, `Rule attachment.action_uid`, `Rule attachment.action_revision`, `Rule attachment.mode`, `Rule attachment.run_on_resolve`, `Rule attachment.input_values`, `Rule attachment.provenance`, `Rule attachment.created_by`, `Rule attachment.updated_by`, `Alert instance.org_id`, `Alert instance.rule_uid`, `Alert instance.alert_fingerprint`, `Alert instance.episode_starts_at`, `Alert instance.trigger`, `Alert instance.labels`, `Alert instance.annotations`, `Alert instance.values`, `Alert instance.rule_title`, `Alert instance.rule_identity`, `Alert instance.grafana_base_url`, `Action run.uid`, `Action run.org_id`, `Action run.action_uid`, `Action run.action_revision`, `Action run.attachment_uid`, `Action run.rule_uid`, `Action run.alert_fingerprint`, `Action run.episode_starts_at`, `Action run.trigger`, `Action run.requester_uid`, `Action run.state`, `Action run.requested_at`, `Action run.started_at`, `Action run.completed_at`, `Action run.approval_deadline`, `Action run.action_snapshot`, `Action run.input_snapshot`, `Action run.request_summary`, `Action run.response_status`, `Action run.response_headers`, `Action run.response_body_prefix`, `Action run.duration_ms`, `Action run.attempt_count`, `Action run.error`, `Action run.lease_owner`, and `Action run.lease_expires_at`
- [x] T024 [US2] Implement attach, update, detach, and Grafana-managed-rule validation in `pkg/services/ngalert/actions/attachment_service.go`
- [x] T025 [US2] Implement durable manual and automatic run admission with atomic episode deduplication and organization rate admission in `pkg/services/ngalert/actions/run_service.go`
- [x] T026 [US2] Connect firing and resolution transitions to durable automatic run admission in `pkg/services/ngalert/state/response_actions.go`
- [x] T027 [US2] Implement leased worker execution and bounded automatic HTTP retries with run-id idempotency in `pkg/services/ngalert/actions/worker.go`
- [x] T028 [US2] Add attachment and manual-run routes following `specs/001-alert-response-actions/contracts/alert-response-actions.openapi.yaml` in `pkg/services/ngalert/api/action_attachments.go`
- [x] T029 [US2] Add rule-editor action attachment controls and alert-instance manual-run entry points in `public/app/features/alerting/unified/rule-editor/responseActions.tsx` and `public/app/features/alerting/unified/alerting/AlertActions.tsx`

**Checkpoint**: Manual runs use the selected alert context and automatic runs are created once per instance episode, including resolution when opted in.

---

## Phase 5: User Story 3 - Require approval for risky actions (Priority: P1)

**Goal**: Hold protected runs until a quorum of distinct eligible users approves, and prevent execution after rejection or expiry.

**Independent Test**: Request an action with quorum two; prove requester and duplicate approvals do not count, then approve with two eligible users and verify one execution.

### Tests for User Story 3

- [x] T030 [P] [US3] Add concurrent quorum, duplicate approver, requester exclusion, rejection, and expiry tests in `pkg/services/ngalert/actions/approval_service_test.go`
- [ ] T031 [P] [US3] Add approval and rejection API authorization tests in `pkg/services/ngalert/api/action_approvals_test.go`
- [x] T032 [P] [US3] Add pending-approval and approval-history interaction tests in `public/app/features/alerting/unified/actions/RunApproval.test.tsx`

### Implementation for User Story 3

- [x] T033 [US3] Define approval decision and quorum persistence types in `pkg/services/ngalert/actions/approval.go`; resolve field constraints from `specs/001-alert-response-actions/data-model.md` for `Approval.run_uid`, `Approval.approver_uid`, `Approval.decision`, `Approval.timestamp`, and `Approval.comment`
- [x] T034 [US3] Implement atomic approve/reject, requester exclusion, distinct-user quorum, and two-hour expiry transitions in `pkg/services/ngalert/actions/approval_service.go`
- [x] T035 [US3] Add approve and reject run endpoints following `specs/001-alert-response-actions/contracts/alert-response-actions.openapi.yaml` in `pkg/services/ngalert/api/action_approvals.go`
- [x] T036 [US3] Add pending state, approval count, and approval decision controls to run details in `public/app/features/alerting/unified/actions/RunApproval.tsx`

**Checkpoint**: A run requiring approval executes only after its configured eligible quorum is reached before expiry.

---

## Phase 6: User Story 4 - Acknowledge or silence alerts from notifications (Priority: P1)

**Goal**: Provide confirmation-gated acknowledge and silence links for chat-only responders and authenticated run/approval links for Grafana users.

**Independent Test**: Fetch and preview a response URL without changing alert state, then confirm acknowledge/silence and verify authenticated actions require sign-in.

### Tests for User Story 4

- [x] T037 [P] [US4] Add signed capability binding, one-time consumption, invalidation, preview safety, and acknowledgement attribution tests in `pkg/services/ngalert/actions/response_links_test.go`
- [x] T038 [P] [US4] Add notification helper rendering and feature-gate tests in `pkg/services/ngalert/notifier/response_actions_test.go`
- [ ] T039 [P] [US4] Add response confirmation GET/POST and link-disablement tests in `pkg/services/ngalert/api/response_links_test.go`

### Implementation for User Story 4

- [x] T040 [US4] Define capability and acknowledgement records in `pkg/services/ngalert/actions/response_link.go`; resolve field constraints from `specs/001-alert-response-actions/data-model.md` for `Response link capability.nonce_hash`, `Response link capability.org_id`, `Response link capability.rule_uid`, `Response link capability.alert_fingerprint`, `Response link capability.episode`, `Response link capability.operation`, `Response link capability.canonical_scope`, `Response link capability.duration`, `Response link capability.matchers`, `Response link capability.comment`, `Response link capability.created_at`, `Response link capability.consumed_at`, `Response link capability.invalidation_reason`, `Acknowledgement.org_id`, `Acknowledgement.rule_uid`, `Acknowledgement.alert_fingerprint`, `Acknowledgement.episode`, `Acknowledgement.responder_identity`, `Acknowledgement.source`, `Acknowledgement.comment`, and `Acknowledgement.timestamp`
- [x] T041 [US4] Implement signed immutable capability creation, single-use consumption, invalidation, and alert/rule validation in `pkg/services/ngalert/actions/response_link_service.go`
- [x] T042 [US4] Implement read-only confirmation GET and explicit same-origin confirmation POST handlers in `pkg/services/ngalert/api/response_links.go`
- [ ] T043 [US4] Add acknowledge, silence-duration, scope, matcher, comment, and manual-action link helpers to notification templates in `pkg/services/ngalert/notifier/response_actions.go`
- [x] T044 [US4] Expose alert-instance acknowledgement records and response actions in the alert timeline in `pkg/services/ngalert/api/response_actions_timeline.go` and `public/app/features/alerting/unified/alerting/AlertResponseTimeline.tsx`

**Checkpoint**: Link previews are read-only, confirmed response capabilities can be used only once, and run/approval links use Grafana authentication.

---

## Phase 7: User Story 5 - Review and reproduce what happened (Priority: P2)

**Goal**: Show authorized users durable run history and redacted request/result details across alert, rule, and organization views.

**Independent Test**: Inspect successful and failed runs from alert, rule, and organization history and confirm approvals, diagnostics, retention, and secret placeholders.

### Tests for User Story 5

- [ ] T045 [P] [US5] Add run list/detail access scoping, redaction, response-body cap, and reproduction-command tests in `pkg/services/ngalert/actions/history_test.go`
- [x] T046 [P] [US5] Add run history, detail, and placeholder command interaction tests in `public/app/features/alerting/unified/actions/RunHistory.test.tsx`

### Implementation for User Story 5

- [x] T047 [US5] Implement authorized run history queries and action/rule/alert navigation filters in `pkg/services/ngalert/actions/history.go`
- [x] T048 [US5] Implement redacted request/response projections and placeholder-only reproducible command generation in `pkg/services/ngalert/actions/run_projection.go`
- [x] T049 [US5] Add run list and detail routes following `specs/001-alert-response-actions/contracts/alert-response-actions.openapi.yaml` in `pkg/services/ngalert/api/action_runs.go`
- [x] T050 [US5] Add run history lists, detail view, approvals, request/response information, and error display in `public/app/features/alerting/unified/actions/RunHistory.tsx` and `public/app/features/alerting/unified/actions/RunDetails.tsx`
- [x] T051 [US5] Add run history entry points to alert timeline and rule details in `public/app/features/alerting/unified/alerting/AlertResponseTimeline.tsx` and `public/app/features/alerting/unified/rule-editor/ResponseActionHistory.tsx`

**Checkpoint**: Users with rule-read access can inspect retained run outcomes without gaining action mutation or execution access.

---

## Phase 8: User Story 6 - Manage access and deploy actions consistently (Priority: P2)

**Goal**: Provide organization settings, rate/retention administration, provisioning workflows, and consistent role enforcement.

**Independent Test**: Exercise Viewer, Editor, approver, and administrator permissions, provision an action and attachment, and verify organization limits and disabled response links.

### Tests for User Story 6

- [x] T052 [P] [US6] Add organization setting validation, cross-node rate limiting, and retention cleanup tests in `pkg/services/ngalert/actions/settings_service_test.go`
- [ ] T053 [P] [US6] Add provisioning reconciliation, secure-value reference, and unsupported-rule rejection tests in `pkg/services/ngalert/provisioning/response_actions_test.go`
- [x] T054 [P] [US6] Add organization settings and permission-state interaction tests in `public/app/features/alerting/unified/actions/ActionSettings.test.tsx`

### Implementation for User Story 6

- [x] T055 [US6] Define organization response settings and validation in `pkg/services/ngalert/actions/settings.go`; resolve field constraints from `specs/001-alert-response-actions/data-model.md` for `Organization response settings.org_id`, `Organization response settings.response_links_enabled`, `Organization response settings.executions_per_minute`, `Organization response settings.history_retention_days`, `Organization response settings.updated_by`, and `Organization response settings.updated_at`
- [x] T056 [US6] Implement settings reads/writes, shared execution-rate admission, and retention cleanup in `pkg/services/ngalert/actions/settings_service.go`
- [x] T057 [US6] Enforce organization, folder, rule, action, run, and approval permissions on every API operation in `pkg/services/ngalert/api/response_action_permissions.go`
- [ ] T058 [US6] Implement file-based action provisioning and secure-value reference resolution in `pkg/services/ngalert/provisioning/response_actions.go`
- [ ] T059 [US6] Implement Grafana-managed rule attachment provisioning, export/import, reconciliation, and detach-before-delete validation in `pkg/services/ngalert/provisioning/rule_response_actions.go`
- [x] T060 [US6] Add organization settings endpoints following `specs/001-alert-response-actions/contracts/alert-response-actions.openapi.yaml` in `pkg/services/ngalert/api/action_settings.go`
- [x] T061 [US6] Add organization response-action settings UI and permission-aware controls in `public/app/features/alerting/unified/actions/ActionSettings.tsx`
- [x] T062 [US6] Generate and consume the response-action API client from the OpenAPI contract using the documented client workflow in `packages/grafana-api-clients/` and add any generated-client wrapper in `public/app/features/alerting/unified/api/responseActionsApi.ts`

**Checkpoint**: Provisioned and interactive action configurations obey the same validation/access rules, organization settings, rate limits, and retention policy.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate the completed feature across stories and preserve the implementation contract.

- [x] T063 [P] Update `specs/001-alert-response-actions/quickstart.md` with final local setup, generated-client, and focused validation commands if implementation paths or commands differ
- [x] T064 Review feature-gate coverage, sanitized logging, secret redaction, and outbound destination validation in `pkg/services/ngalert/actions/http_executor.go`, `pkg/services/ngalert/api/response_links.go`, and `pkg/services/ngalert/notifier/response_actions.go`
- [x] T065 Run the focused backend and frontend validation scenarios documented in `specs/001-alert-response-actions/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the feature toggle must exist before gated surfaces are wired.
- **Foundational (Phase 2)**: Depends on Setup; the shared SQL store, service lifecycle, feature gate, and access interfaces block all stories.
- **User Stories (Phase 3+)**: Depend on Phase 2. Complete the P1 stories before the P2 history and administration stories for the recommended MVP rollout; story boundaries otherwise allow parallel work after shared foundation.
- **Polish (Phase 9)**: Depends on all selected stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independently delivers reusable action creation and testing.
- **US2 (P1)**: Starts after Phase 2; uses the action library from US1, so complete US1 before attachment and trigger integration.
- **US3 (P1)**: Starts after Phase 2 and builds on US2 run admission; complete US2 before approval-gated execution.
- **US4 (P1)**: Starts after Phase 2 and uses US2 manual-run and alert context; it can proceed in parallel with US3 after those interfaces are established.
- **US5 (P2)**: Starts after Phase 2 and consumes run and approval records from US2/US3; complete those record shapes before history views.
- **US6 (P2)**: Starts after Phase 2; provisioning uses US1 actions and US2 attachments, while settings and authorization can proceed independently.

### Within Each User Story

- Tests are written before implementation tasks for that story.
- Data types and validation precede services; services precede API and UI integration.
- Backend API contract remains the frontend integration boundary; generate the client from the OpenAPI contract before final UI wiring.
- Model implementation tasks cite constrained fields by exact entity and field in `data-model.md`.

### Parallel Opportunities

- T007–T010, T019–T022, T030–T032, T037–T039, T045–T046, and T052–T054 can be worked on concurrently within their stories because each targets distinct test files.
- After foundational completion, US1 and US6 settings work can proceed in parallel; US4 capability/notifier work can proceed alongside US3 approval work.
- Frontend and backend implementation tasks within a story can proceed in parallel after their API/model boundary is agreed; tasks modifying the same file should remain sequential.

### Dependency Graph

```text
Setup (T001)
  -> Foundation (T002-T006)
       -> US1 (T007-T018)
            -> US2 (T019-T029)
                 -> US3 (T030-T036)
                 -> US4 (T037-T044)
                 -> US5 (T045-T051), after run/approval record shapes
            -> US6 (T052-T062), with provisioning attachment work after US2
       -> US4 capability/notifier work can begin alongside US1/US3
Polish (T063-T065) follows all selected stories
```

## Parallel Example: User Story 1

```text
Task: "Add action validation and protected-header replacement tests in pkg/services/ngalert/actions/action_test.go"
Task: "Add template rendering, outbound destination validation, redirect, timeout, and bounded response tests in pkg/services/ngalert/actions/http_executor_test.go"
Task: "Add action API authorization and protected-value redaction tests in pkg/services/ngalert/api/actions_test.go"
Task: "Add action library, editor, and test-result interaction tests in public/app/features/alerting/unified/actions/ActionEditor.test.tsx"
```

## Implementation Strategy

### MVP First (User Stories 1–4)

1. Complete Setup and Foundational phases.
2. Complete US1 to create and test protected reusable actions.
3. Complete US2 to attach and run actions from alert episodes.
4. Complete US3 and US4 to add approval gates and safe notification responses.
5. Validate those journeys independently before expanding the feature.

### Incremental Delivery

1. Setup + Foundation → feature-gated shared persistence and service lifecycle.
2. US1 → action library and test execution.
3. US2 → rule attachments, manual runs, and HA-safe automatic runs.
4. US3/US4 → approvals and confirmed notification responses.
5. US5 → cross-surface run history and reproduction.
6. US6 → administration, provisioning, settings, and retention controls.

### Suggested MVP Scope

US1 is the smallest independently testable MVP. A usable operational MVP that runs actions from alerts requires US1 and US2; approvals and notification responses are separate P1 increments.

## Notes

- Every task uses a checkbox, sequential task ID, required story label for story work, and explicit implementation/test file paths.
- `[P]` marks tasks that can run concurrently without editing the same files or depending on incomplete work.
- The field citations on model implementation tasks use `specs/001-alert-response-actions/data-model.md` as the canonical source; do not copy unchanged constraints into task prose.
- The feature toggle generator, API client generation, and focused validation are completed through their repository workflows when implementing those tasks.
