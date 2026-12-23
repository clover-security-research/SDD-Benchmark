---

description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/response-actions-api.md, quickstart.md

**Tests**: No test tasks are included because the feature specification does not explicitly request TDD or test-first work.

**Organization**: Tasks are grouped by user story so each feature increment can be implemented and validated independently where its dependencies allow.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the same phase because it edits different files and has no dependency on incomplete tasks.
- **[Story]**: User story label (`US1`–`US4`) for traceability.
- Tasks identify the implementation file paths. Data-model field citations point to canonical constraints in `data-model.md`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the feature gate and prepare shared service/API integration points.

- [ ] T001 Register `alertingResponseActions` in `pkg/services/featuremgmt/toggles_gen.csv` and regenerate `pkg/services/featuremgmt/toggles_gen.go`, `pkg/services/featuremgmt/toggles_gen.json`, and the frontend flag outputs with `make gen-feature-toggles`.
- [ ] T002 [P] Create the response-actions service entry point and register it with unified alerting and server dependency injection in `pkg/services/ngalert/responseactions/service.go`, `pkg/services/ngalert/ngalert.go`, `pkg/server/wire.go`, and generated `pkg/server/wire_gen.go`.
- [ ] T003 [P] Define versioned response-action API request/response types and register the route group in `pkg/services/ngalert/api/api_response_actions_types.go`, `pkg/services/ngalert/api/api_response_actions.go`, and `pkg/services/ngalert/api/api.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared authorization and API/client plumbing required by all stories.

- [ ] T004 Add organization read, write, and approval RBAC actions and rule-folder access checks in `pkg/services/ngalert/accesscontrol/response_actions.go` and `pkg/services/ngalert/accesscontrol/models.go`.
- [ ] T005 Gate response-action API and service operations on the feature toggle and organization enablement in `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/responseactions/service.go`.
- [ ] T006 Generate the response-actions API client and expose typed hooks through `public/app/features/alerting/unified/api/responseActionsApi.ts` using the versioned schemas in `pkg/services/ngalert/api/api_response_actions_types.go`.

**Checkpoint**: Shared feature access, permissions, service wiring, and API plumbing are ready for story work.

---

## Phase 3: User Story 1 - Configure and run alert actions (Priority: P1) 🎯 MVP

**Goal**: Let action authors define and test reusable actions, attach them to Grafana-managed rules, and execute manual or idempotent automatic runs with safe, visible outcomes.

**Independent Test**: Create and test a web request action with sample alert data, attach it in automatic mode and verify only one run is created per firing episode; attach a manual action, run it from an active alert, and inspect its outcome. Confirm secure values are not readable from action or run views.

### Implementation for User Story 1

- [ ] T007 [US1] Add action, rule-action attachment, and action-run tables with tenant keys, lookup indexes, and automatic-event uniqueness in `pkg/services/sqlstore/migrations/ualert/response_actions.go`, registered in `pkg/services/sqlstore/migrations/ualert/ualert.go`; use canonical field constraints from `specs/001-alert-response-actions/data-model.md` for `Action.orgId`, `Action.uid`, `Action.name`, `Action.description`, `Action.type`, `Action.inputs`, `Action.config`, `Action.secureSettings`, `Action.approvalPolicy`, `Action.createdBy`, `Action.createdAt`, `Action.updatedBy`, `Action.updatedAt`, `Action.version`, `Rule Action Attachment.orgId`, `Rule Action Attachment.uid`, `Rule Action Attachment.ruleUid`, `Rule Action Attachment.actionUid`, `Rule Action Attachment.mode`, `Rule Action Attachment.runOnResolve`, `Rule Action Attachment.inputValues`, `Rule Action Attachment.createdBy`, `Rule Action Attachment.updatedAt`, `Action Run.orgId`, `Action Run.uid`, `Action Run.actionUid`, `Action Run.actionVersion`, `Action Run.ruleUid`, `Action Run.attachmentUid`, `Action Run.alertInstanceKey`, `Action Run.alertLabels`, `Action Run.alertAnnotations`, `Action Run.alertValues`, `Action Run.trigger`, `Action Run.requesterId`, `Action Run.state`, `Action Run.approvalRequired`, `Action Run.approvalQuorum`, `Action Run.approvalDeadline`, `Action Run.renderedRequest`, `Action Run.responseStatus`, `Action Run.responseHeaders`, `Action Run.responseBodyPreview`, `Action Run.error`, `Action Run.durationMs`, `Action Run.attemptCount`, `Action Run.createdAt`, `Action Run.startedAt`, `Action Run.finishedAt`, `Action Run.expiresAt`, and the uniqueness key `Action Run.firingEpisodeKey`.
- [ ] T008 [US1] Implement action and attachment domain types, input/config validation, approval-policy shape validation, and organization-scoped persistence in `pkg/services/ngalert/responseactions/action.go`, `pkg/services/ngalert/responseactions/attachment.go`, and `pkg/services/ngalert/responseactions/store.go`.
- [ ] T009 [US1] Implement action library list/create/read/update/delete operations with secret encryption, write-only secure fields, omission-preserves and explicit-clear update behavior in `pkg/services/ngalert/responseactions/actions.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T010 [US1] Render web-request templates from alert labels, annotations, values, rule metadata, inputs, and Grafana URL, then validate the rendered destination and redirects with Grafana’s managed HTTP/network controls in `pkg/services/ngalert/responseactions/render.go` and `pkg/services/ngalert/responseactions/http_executor.go`.
- [ ] T011 [US1] Implement web-request execution and supported Grafana operations (`createSilence`, `addAnnotation`, `pauseRule`, and `grafanaApiRequest`) under the organization service identity in `pkg/services/ngalert/responseactions/http_executor.go` and `pkg/services/ngalert/responseactions/grafana_executor.go`.
- [ ] T012 [US1] Implement action test execution for sample alerts and authorized live instances, returning redacted headers, at most 4 KiB of response content, status, and duration without creating a run in `pkg/services/ngalert/responseactions/test.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T013 [US1] Persist rule attachment updates through the Grafana-managed rule save/delete lifecycle, validate action ownership and inputs, and enforce rule edit access in `pkg/services/ngalert/responseactions/attachments.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T014 [US1] Create durable automatic runs keyed by organization, rule, alert instance, firing episode, attachment, and trigger phase; claim each run once across replicas and support run-on-resolve in `pkg/services/ngalert/responseactions/automatic.go` and `pkg/services/ngalert/responseactions/worker.go`.
- [ ] T015 [US1] Implement manual run requests from active alert instances and run-on-resolve configuration, enforcing rule access, per-organization execution limits, run snapshots, retry policy, and informational terminal-outcome logging in `pkg/services/ngalert/responseactions/manual.go`, `pkg/services/ngalert/responseactions/worker.go`, and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T016 [P] [US1] Build the organization action library and editor for action type, typed inputs, secure fields, approval policy, and action test preview in `public/app/features/alerting/unified/components/response-actions/ActionLibraryPage.tsx` and `public/app/features/alerting/unified/components/response-actions/ActionEditor.tsx`.
- [ ] T017 [US1] Add action attachment mode, inputs, and run-on-resolve controls to the Grafana-managed rule editor in `public/app/features/alerting/unified/rule-editor/ResponseActionsField.tsx` and `public/app/features/alerting/unified/rule-editor/RuleEditor.tsx`.
- [ ] T018 [US1] Add manual run controls and the initial run-result view to alert-instance and rule details in `public/app/features/alerting/unified/triage/ResponseActions.tsx` and `public/app/features/alerting/unified/components/response-actions/RunDetails.tsx`.

**Checkpoint**: A configured and tested action can be attached to an editable Grafana-managed rule, triggered manually or once per automatic episode, and reviewed with credentials redacted.

---

## Phase 4: User Story 2 - Respond from a notification (Priority: P1)

**Goal**: Allow notification recipients to confirm acknowledge and silence responses without a Grafana account, while requiring Grafana authentication and permission for run/approval links.

**Independent Test**: Render a notification with acknowledgement and duration-based silence controls, confirm each from an unauthenticated browser, and verify the response result. Verify link previews do not mutate state, expired/disabled links fail safely, and run links require sign-in.

### Implementation for User Story 2

- [ ] T019 [US2] Add acknowledgement, response-link-use, and organization-settings tables in `pkg/services/sqlstore/migrations/ualert/response_actions_links.go`, registered in `pkg/services/sqlstore/migrations/ualert/ualert.go`; use canonical fields in `specs/001-alert-response-actions/data-model.md` for `Acknowledgement.responder`, `Acknowledgement.orgId`, `Acknowledgement.alert-instance identity`, `Acknowledgement.comment`, `Acknowledgement.creation time`, `Response Link Use.hashed opaque token identifier`, `Response Link Use.token scope`, `Response Link Use.expiry`, `Response Link Use.confirmation outcome`, `Organization Settings.orgId`, `Organization Settings.feature enablement`, `Organization Settings.response-link enablement`, `Organization Settings.run-history retention duration`, and `Organization Settings.per-organization execution limit`.
- [ ] T020 [US2] Implement organization feature, response-link, retention, and execution-limit setting reads/updates with administrator authorization and positive-limit/valid-retention checks in `pkg/services/ngalert/responseactions/settings.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T021 [US2] Issue signed response links scoped to organization, active alert instance, operation, and normalized parameters; store only token hashes and enforce expiry and single-use confirmation in `pkg/services/ngalert/responseactions/links.go`.
- [ ] T022 [US2] Add a read-only response-link landing GET and confirmation-only POST that revalidate organization settings and alert/rule state, set no-store/no-referrer headers, and return a clear unavailable result for stale, altered, or disabled links in `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T023 [US2] Apply idempotent alert acknowledgements and instance-, rule-, or explicit-label-scoped silences with validated duration, matchers, and comment after confirmation in `pkg/services/ngalert/responseactions/responses.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T024 [US2] Extend Grafana-managed notification template controls and sample preview for acknowledge, parameterized silence, authenticated run, and authenticated approval links across Slack, Microsoft Teams, email, and webhook output in `pkg/services/ngalert/notifier/templates.go`, `pkg/services/ngalert/api/api_alertmanager.go`, and `public/app/features/alerting/unified/api/templateApi.ts`.
- [ ] T025 [US2] Add the response-link confirmation page and organization response-link enablement controls in `public/app/features/alerting/unified/components/response-actions/ResponseLinkConfirmationPage.tsx` and `public/app/features/alerting/unified/components/response-actions/ResponseActionSettings.tsx`.

**Checkpoint**: Anonymous recipients can confirm only scoped acknowledge/silence responses; link previews are read-only and action/approval controls remain authenticated.

---

## Phase 5: User Story 3 - Approve a sensitive action (Priority: P1)

**Goal**: Keep approval-required runs pending until the snapshotted quorum of distinct eligible approvers approves; support safe duplicate approval, rejection, and expiration outcomes.

**Independent Test**: Request a run requiring two approvals; verify requester self-approval is rejected, a duplicate approval returns the already-approved result, two distinct eligible approvals execute exactly once, and rejection or the two-hour deadline prevents execution.

### Implementation for User Story 3

- [ ] T026 [US3] Add approval records with per-run approver uniqueness in `pkg/services/sqlstore/migrations/ualert/response_actions_approvals.go`, registered in `pkg/services/sqlstore/migrations/ualert/ualert.go`; use canonical constraints from `specs/001-alert-response-actions/data-model.md` for `Approval.orgId`, `Approval.runUid`, `Approval.approverId`, `Approval.decision`, `Approval.comment`, and `Approval.createdAt`.
- [ ] T027 [US3] Implement transactional approval, duplicate-approval idempotency, requester exclusion, distinct-user quorum transitions, rejection, and two-hour pending-run expiry in `pkg/services/ngalert/responseactions/approvals.go` and `pkg/services/ngalert/responseactions/worker.go`.
- [ ] T028 [US3] Add permission-checked approve and reject endpoints that return `alreadyApprovedByYou` for duplicate approval and never execute rejected or expired runs in `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T029 [US3] Add pending-run approval controls, approver history, rejection state, and expiry display to the run details UI in `public/app/features/alerting/unified/components/response-actions/RunDetails.tsx` and `public/app/features/alerting/unified/components/response-actions/ApprovalControls.tsx`.
- [ ] T030 [US3] Connect authenticated notification approval links to Grafana sign-in and the approval endpoints while preserving approval permission checks in `pkg/services/ngalert/api/api_response_actions.go` and `public/app/features/alerting/unified/components/response-actions/ApprovalLinkPage.tsx`.

**Checkpoint**: Pending runs execute once only after quorum; self-approval, duplicate decisions, rejection, and expiry follow their specified outcomes.

---

## Phase 6: User Story 4 - Review what happened (Priority: P2)

**Goal**: Make safe action history available from alert instances, rules, and an organization-wide run-history area, with request reproduction and configurable retention.

**Independent Test**: Review successful and failed runs as an associated rule reader, verify request/result/approval details and redaction, copy the safe request as curl, verify users without rule access cannot view it, and confirm expired records are removed.

### Implementation for User Story 4

- [ ] T031 [US4] Implement filtered run-list and run-detail queries with per-record rule-folder authorization and alert-instance/rule/action/state/time filters in `pkg/services/ngalert/responseactions/history.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T032 [US4] Implement redacted request serialization and Copy as curl output from the persisted safe request snapshot, ensuring secure values are never fetched from secret storage in `pkg/services/ngalert/responseactions/request_copy.go` and `pkg/services/ngalert/api/api_response_actions.go`.
- [ ] T033 [US4] Implement retention cleanup using organization-configured retention with a 30-day default and remove only expired run history in `pkg/services/ngalert/responseactions/retention.go` and `pkg/services/ngalert/responseactions/service.go`.
- [ ] T034 [US4] Build run history list and detail views, including request, status, response headers/body preview, duration, errors, requester, trigger, and approvals, in `public/app/features/alerting/unified/components/response-actions/RunHistoryPage.tsx` and `public/app/features/alerting/unified/components/response-actions/RunDetails.tsx`.
- [ ] T035 [US4] Add run-history navigation from alert-instance timeline and rule details, plus the organization-wide response-action history route in `public/app/features/alerting/unified/triage/ResponseActions.tsx`, `public/app/features/alerting/unified/components/response-actions/RunHistoryPage.tsx`, and `public/app/features/alerting/unified/routes.tsx`.
- [ ] T036 [US4] Add administrator controls for run-history retention and per-organization execution limits to `public/app/features/alerting/unified/components/response-actions/ResponseActionSettings.tsx` and `public/app/features/alerting/unified/routes.tsx`.

**Checkpoint**: Rule readers can find authorized run details from all required entry points, reproduce safe requests, and observe history retention behavior.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Close shared integration gaps across completed stories.

- [ ] T037 Reconcile generated API/client schemas, feature-toggle outputs, response-action routes, and migration registration with `specs/001-alert-response-actions/contracts/response-actions-api.md`, `specs/001-alert-response-actions/quickstart.md`, `pkg/services/featuremgmt/toggles_gen.csv`, and `public/app/features/alerting/unified/api/responseActionsApi.ts`.
- [ ] T038 Confirm feature toggle, organization settings, organization execution limit, secret redaction, outbound request policy, and no-script execution constraints are enforced at service boundaries in `pkg/services/ngalert/responseactions/service.go`, `pkg/services/ngalert/responseactions/http_executor.go`, and `pkg/services/ngalert/api/api_response_actions.go`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Starts with toggle registration and shared service/API integration points.
- **Foundational (Phase 2)**: Depends on Phase 1; provides shared feature gates, RBAC, and generated client access before story work.
- **User Stories (Phase 3+)**: Depend on Phase 2. US1 establishes action execution and durable runs; US2 provides independent notification acknowledge/silence behavior; US3 depends on US1 run creation and worker transitions; US4 depends on US1 run snapshots and uses US3 approval history when present.
- **Polish (Phase 7)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2 and is the MVP; no dependency on other stories.
- **US2 (P1)**: Can start after Phase 2. Its acknowledge/silence link path is independent; authenticated Run/Approve notification controls integrate with US1 and US3 endpoints as those become available.
- **US3 (P1)**: Requires US1's run records and execution worker; implement after the run lifecycle in US1 is available.
- **US4 (P2)**: Requires US1's run records and safe request snapshots; approval details are populated when US3 is complete.

### Within Each User Story

- Complete its persistence and domain tasks before dependent service/API/UI tasks.
- Generate and consume API clients after the endpoint contract types are registered.
- Finish core execution or response handling before adding UI entry points.
- Keep shared-file changes to `api_response_actions.go`, `RunDetails.tsx`, and `ResponseActions.tsx` coordinated when working in parallel.

### Parallel Opportunities

- In Phase 1, T002 and T003 can proceed in parallel after T001 defines the gate name.
- In Phase 2, T004 and T006 can proceed in parallel; T005 consumes the shared service and API setup.
- In US1, T016 can proceed in parallel with backend work once T006 is complete; T017 depends on attachment API work, and T018 depends on the initial run endpoint.
- In US2, T021 and T024 can proceed in parallel after the shared route types are established; T022 depends on T021, and T023 depends on T022's confirmation flow.
- In US3, T026 can proceed alongside UI/API contract refinement; T027 depends on T026 and US1 run state, while T029 can proceed after the approval response shape is known.
- In US4, T032 and T033 can proceed in parallel after the run model is stable; T034 and T035 share UI files and should be coordinated.

---

## Parallel Example: User Story 1

```bash
# Once the API types and action model are established, action UI and request rendering can proceed separately:
Task: "Build the organization action library and editor in public/app/features/alerting/unified/components/response-actions/ActionLibraryPage.tsx and ActionEditor.tsx"
Task: "Render and validate web-request templates in pkg/services/ngalert/responseactions/render.go and http_executor.go"

# Once the automatic run key is settled, these separate entry points can proceed in parallel:
Task: "Add rule attachment controls in public/app/features/alerting/unified/rule-editor/ResponseActionsField.tsx"
Task: "Add run-result detail view in public/app/features/alerting/unified/components/response-actions/RunDetails.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): action authoring/testing, rule attachment, and manual/automatic execution.
3. Validate the US1 independent test criteria from this phase and the scenarios in `specs/001-alert-response-actions/quickstart.md`.
4. Deliver the MVP before adding notification controls, quorum approval, and expanded history views.

### Incremental Delivery

1. Complete shared setup and foundations.
2. Deliver US1 as the core response-action MVP.
3. Add US2 notification acknowledgement and silence controls.
4. Add US3 approval quorum and decision flow on top of US1 runs.
5. Add US4 history entry points, safe request copy, and retention.
6. Complete Phase 7 cross-cutting reconciliation.

### Parallel Team Strategy

1. Complete Phase 1 and Phase 2 together.
2. Assign US1 to the core implementation owner; frontend action authoring can proceed alongside the backend after the API types stabilize.
3. Start US2 independently after Phase 2, coordinating its authenticated links with US1 and US3 endpoints.
4. Start US3 after US1 run state and US4 after US1 safe snapshots are available.

## Notes

- Every implementation task has a concrete file path and a user-story label where required.
- `[P]` is used only when the task can proceed independently in different files.
- Tests are not listed as tasks because the feature specification does not explicitly request test-first work.
- Constrained data-model fields are cited in their corresponding schema tasks; `data-model.md` remains the canonical source for unchanged field constraints.
