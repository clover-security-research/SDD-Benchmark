---

description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: `plan.md`, `spec.md`; supporting details in `research.md`, `data-model.md`, `contracts/api.md`, and `quickstart.md`.

**Tests**: No separate test tasks are listed because the feature specification does not explicitly request test-first implementation. Each story has an independent test criterion, and implementation should follow Kubernetes contributor test requirements.

**Organization**: Tasks are grouped by user story, in specification priority order. Each task names its repository paths.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature gate and built-in API group integration points.

- [ ] T001 [P] Add the alpha `WorkloadAccess` feature gate, disabled by default, in `pkg/features/kube_features.go`.
- [ ] T002 [P] Create the `workloadaccess.k8s.io/v1alpha1` API group and scheme registration in `staging/src/k8s.io/api/workloadaccess/v1alpha1/register.go` and `pkg/apis/workloadaccess/register.go`.
- [ ] T003 Register the WorkloadAccess API provider and discovery priority in `pkg/controlplane/apiserver/apis.go` and `cmd/kube-apiserver/app/aggregator.go`, gated by `WorkloadAccess`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide shared storage and policy evaluation used by the request, admission, and session paths.

- [ ] T004 Implement the registry storage provider and construct request, policy, and session REST storage in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`.
- [ ] T005 [P] Add shared namespace opt-in and policy evaluation helpers in `pkg/registry/workloadaccess/policy/evaluator.go`, enforcing `data-model.md` definitions for `WorkloadAccessPolicy.maxDuration`, `WorkloadAccessPolicy.requireSessionLimit`, `WorkloadAccessPolicy.maxSessions`, `WorkloadAccessPolicy.allowedActions`, and `WorkloadAccessPolicy.allowNodeTargets`.
- [ ] T006 [P] Define durable request/session read, compare-and-swap, and local stream-cancellation interfaces in `pkg/registry/workloadaccess/storage/interfaces.go`; keep `WorkloadAccessRequest.activeSessions` server-managed per `data-model.md`.

**Checkpoint**: The feature gate, API provider, storage assembly, policy evaluator, and shared storage interfaces are ready for story work.

---

## Phase 3: User Story 1 - Request and use temporary workload access (Priority: P1) 🎯 MVP

**Goal**: Let a user file a scoped request and admit ordinary workload commands only when an active matching grant allows the target and action.

**Independent Test**: In an opted-in namespace, create a request as the requester, verify its authenticated identity and scope, verify workload streaming is denied before approval, and after approval verify only covered targets and actions work until the grant ends. The approval endpoint is delivered in User Story 2.

### Implementation for User Story 1

- [ ] T007 [US1] Define public and internal `WorkloadAccessRequest` API types in `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go` and `pkg/apis/workloadaccess/types.go`; follow `data-model.md` definitions for `WorkloadAccessRequest.requester`, `WorkloadAccessRequest.targets`, `WorkloadAccessRequest.actions`, `WorkloadAccessRequest.duration`, `WorkloadAccessRequest.reason`, `WorkloadAccessRequest.incidentReference`, `WorkloadAccessRequest.severity`, and `WorkloadAccessRequest.sessionLimit`.
- [ ] T008 [US1] Implement request defaulting and field validation in `pkg/apis/workloadaccess/validation/validation.go`, applying the canonical constraints for `WorkloadAccessRequest.targets`, `WorkloadAccessRequest.actions`, `WorkloadAccessRequest.duration`, `WorkloadAccessRequest.reason`, `WorkloadAccessRequest.incidentReference`, `WorkloadAccessRequest.severity`, and `WorkloadAccessRequest.sessionLimit` in `data-model.md`.
- [ ] T009 [US1] Implement authenticated request creation and request-authorized get/list REST storage in `pkg/registry/workloadaccess/request/storage.go` and derive `WorkloadAccessRequest.requester` from `user.Info` rather than client input.
- [ ] T010 [P] [US1] Implement resolution of named Pods and workload-owned current/future Pods to concrete Pod UIDs in `pkg/registry/workloadaccess/target/resolver.go`.
- [ ] T011 [P] [US1] Implement the opted-in namespace JIT authorizer for `pods/exec`, `pods/attach`, and `pods/portforward` in `pkg/kubeapiserver/authorizer/workloadaccess.go`; preserve the existing authorization path when the feature gate or namespace opt-in is absent.
- [ ] T012 [US1] Recheck live request scope and reserve session capacity before proxying `exec`, `attach`, or `port-forward` in `pkg/registry/core/pod/rest/subresources.go` and `pkg/registry/workloadaccess/session/admission.go`; deny unapproved actions, targets, expired grants, and full session limits.

**Checkpoint**: Request filing and access enforcement work for an approved grant; no grant permits access before approval or outside its active scope.

---

## Phase 4: User Story 2 - Review, revoke, and end a request (Priority: P1)

**Goal**: Give authorized reviewers a complete decision workflow and reliably end access on denial, completion, revocation, escalation, or expiry.

**Independent Test**: Review a pending request as an authorized approver, verify self-approval and unauthorized decisions fail, then approve or deny it. Revoke or complete an active request and verify no new session is admitted and active sessions close within 30 seconds; verify expiry has the same effect.

### Implementation for User Story 2

- [ ] T013 [US2] Implement request status transitions and append-only event history in `pkg/registry/workloadaccess/request/strategy.go` and `pkg/registry/workloadaccess/request/history.go`, following `data-model.md` for `WorkloadAccessRequest.phase`, `WorkloadAccessRequest.decision`, `WorkloadAccessRequest.approvedAt`, `WorkloadAccessRequest.expiresAt`, `WorkloadAccessRequest.activeSessions`, `WorkloadAccessRequest.history`, and `WorkloadAccessRequest.conditions`.
- [ ] T014 [US2] Implement approval and denial subresources with distinct-authorized-approver checks, decision identity/time, and node-approval authorization hook in `pkg/registry/workloadaccess/request/approval.go`; record the approver identity, decision, and decision time in `WorkloadAccessRequest.decision` as specified by `data-model.md` and `spec.md`.
- [ ] T015 [US2] Implement requester completion and authorized approver revocation subresources in `pkg/registry/workloadaccess/request/lifecycle.go`, rejecting invalid and terminal-state transitions.
- [ ] T016 [US2] Implement expiry reconciliation and cross-replica session cancellation within 30 seconds in `pkg/controller/workloadaccess/expiry_controller.go` and `pkg/registry/workloadaccess/session/cancellation.go`.
- [ ] T017 [US2] Implement the sev1 no-human-decision escalation rule and record automated approval attribution and escalation history in `pkg/controller/workloadaccess/escalation_controller.go`.
- [ ] T018 [US2] Deliver committed filing, decision, update, revocation, session, and escalation events to the configured webhook with bounded retries in `pkg/controller/workloadaccess/notification_controller.go`.

**Checkpoint**: Request decisions are reviewable and auditable, and every terminal transition blocks new sessions and cancels active sessions within the specified bound.

---

## Phase 5: User Story 4 - Record and review incident sessions (Priority: P1)

**Goal**: Persist attributable session metadata and durable recordings, provide authorized review and replay, and enforce retention.

**Independent Test**: Open `exec`, `attach`, and `port-forward` sessions under a request; verify metadata and recordings match each action's requirements, request readers can review them, interactive replay preserves timing, and cleanup removes records after retention.

### Implementation for User Story 4

- [ ] T019 [US4] Define public and internal `WorkloadAccessSession` types in `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go` and `pkg/apis/workloadaccess/types.go`; follow `data-model.md` for `WorkloadAccessSession.requestUID`, `WorkloadAccessSession.requester`, `WorkloadAccessSession.approver`, `WorkloadAccessSession.target`, `WorkloadAccessSession.action`, `WorkloadAccessSession.startedAt`, `WorkloadAccessSession.endedAt`, `WorkloadAccessSession.ports`, `WorkloadAccessSession.bytesIn`, `WorkloadAccessSession.bytesOut`, `WorkloadAccessSession.recordingReference`, `WorkloadAccessSession.recordingDigest`, `WorkloadAccessSession.retentionDeadline`, and `WorkloadAccessSession.phase`.
- [ ] T020 [US4] Implement server-managed session metadata creation, update, and request-reader-authorized listing in `pkg/registry/workloadaccess/session/storage.go`; reject client create, update, patch, and delete operations.
- [ ] T021 [P] [US4] Implement the durable encrypted recording-sink interface and recorder initialization in `pkg/registry/workloadaccess/recording/sink.go` and `pkg/registry/workloadaccess/recording/recorder.go`; fail session admission if recording cannot be initialized.
- [ ] T022 [US4] Mediate and record timestamped interactive I/O and port-forward connection metadata/byte counts in `pkg/registry/core/pod/rest/recording.go`, `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`, and `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtunnel.go`.
- [ ] T023 [US4] Implement authorized recording retrieval, original-timing replay, digest verification, and retention cleanup in `pkg/registry/workloadaccess/session/recording.go` and `pkg/controller/workloadaccess/retention_controller.go`.

**Checkpoint**: Each admitted session has a readable, attributable session record and an action-appropriate durable recording subject to configured retention.

---

## Phase 6: User Story 3 - Adapt access as an incident changes (Priority: P2)

**Goal**: Allow requesters to change active request scope while applying changes to new sessions immediately and preserving existing sessions.

**Independent Test**: Update an active request's targets, actions, or duration; verify new sessions use the accepted scope, existing sessions remain open, invalid policy changes are rejected, and readers can inspect field-level history.

### Implementation for User Story 3

- [ ] T024 [US3] Implement active-request update authorization, mutable field selection, and policy revalidation in `pkg/registry/workloadaccess/request/update.go`.
- [ ] T025 [US3] Append field-level before/after change summaries to request history and publish updates to request watchers in `pkg/registry/workloadaccess/request/history.go` and `pkg/registry/workloadaccess/request/update.go`.
- [ ] T026 [US3] Ensure accepted scope changes are consulted for every new session while existing session cancellation remains reserved for request end in `pkg/registry/workloadaccess/session/admission.go` and `pkg/registry/workloadaccess/session/cancellation.go`.

**Checkpoint**: New sessions use the revised request immediately; active sessions continue, and invalid updates leave the prior grant unchanged.

---

## Phase 7: User Story 5 - Request node access during a node incident (Priority: P2)

**Goal**: Support request-bound node inspection through a temporary debug Pod, with approval authority based on namespace pod placement.

**Independent Test**: Approve a node request as a namespace approver when a pod from that namespace is on the node; verify a node without such a pod requires cluster-operator approval. Verify port-forward is rejected and request end removes the debug environment and access.

### Implementation for User Story 5

- [ ] T027 [US5] Extend target validation and request approval checks for node placement, namespace eligibility, cluster-operator escalation, and prohibition of node `port-forward` in `pkg/registry/workloadaccess/target/node.go` and `pkg/registry/workloadaccess/request/approval.go`.
- [ ] T028 [US5] Implement creation of a request-bound, node-pinned debug Pod with restricted host access and request lifetime ownership in `pkg/controller/workloadaccess/node_environment_controller.go`.
- [ ] T029 [US5] Connect node `exec` and `attach` through the recorded session path and remove the temporary Pod and streams on completion, revocation, or expiry in `pkg/registry/workloadaccess/session/node.go` and `pkg/controller/workloadaccess/node_environment_controller.go`.

**Checkpoint**: Node sessions are scoped, attributable, recorded, and cleaned up with their request; namespace approval follows the required placement check.

---

## Phase 8: User Story 6 - Use a terminal service on an engineer's behalf (Priority: P2)

**Goal**: Let the authenticated requester mint a short-lived request-scoped credential for an external terminal service.

**Independent Test**: Obtain a credential for an active request and use it for an allowed session; verify different-user, out-of-scope, expired, revoked, and scope-changed uses are denied.

### Implementation for User Story 6

- [ ] T030 [US6] Implement requester-only token issuance and signed audience-bound claims in `pkg/registry/workloadaccess/request/token.go`; bind claims to `Terminal-service credential.requester`, `Terminal-service credential.requestUID`, `Terminal-service credential.scopeDigest`, `Terminal-service credential.audience`, `Terminal-service credential.issuedAt`, and `Terminal-service credential.expiresAt` as specified in `data-model.md`.
- [ ] T031 [US6] Validate terminal-service credentials against current request identity, phase, expiry, and scope on each session admission in `pkg/registry/workloadaccess/session/token_authenticator.go`; return non-cacheable token responses and prevent token values from entering logs or audit history.

**Checkpoint**: Terminal services can open only sessions allowed by the live request and cannot retain access after its scope or status changes.

---

## Phase 9: User Story 7 - Set namespace guardrails and monitor access (Priority: P3)

**Goal**: Let operators enable and opt in namespaces, let namespace admins configure policy, and expose cluster activity measures.

**Independent Test**: Enable the gate and namespace opt-in, apply each policy limit, and verify conflicting requests, updates, and sessions are rejected. Verify operators can inspect request outcomes, approval latency, active sessions, and recording volume; non-opted-in namespaces retain existing behavior.

### Implementation for User Story 7

- [ ] T032 [US7] Define public/internal `WorkloadAccessPolicy` types and singleton `default` storage in `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go`, `pkg/apis/workloadaccess/types.go`, and `pkg/registry/workloadaccess/policy/storage.go`; follow `data-model.md` for `WorkloadAccessPolicy.maxDuration`, `WorkloadAccessPolicy.requireSessionLimit`, `WorkloadAccessPolicy.maxSessions`, `WorkloadAccessPolicy.allowedActions`, and `WorkloadAccessPolicy.allowNodeTargets`.
- [ ] T033 [US7] Enforce operator-controlled namespace opt-in and policy application for creates, active-request updates, and new sessions in `pkg/registry/workloadaccess/policy/admission.go` and `pkg/registry/workloadaccess/session/admission.go`.
- [ ] T034 [US7] Add operator options for recording retention and durable sink plus HTTPS notification webhook endpoint and credentials in `pkg/kubeapiserver/options/workloadaccess.go` and `cmd/kube-apiserver/app/options/options.go`.
- [ ] T035 [US7] Expose low-cardinality request outcome, approval latency, active session, and recording volume metrics in `pkg/registry/workloadaccess/metrics/metrics.go` and wire them into the control plane.

**Checkpoint**: Operators control feature availability and observe the required measures; namespace policy guardrails constrain every relevant workflow.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Complete generated API artifacts, user-facing workflow documentation, and cross-story integration details.

- [ ] T036 Regenerate API deepcopy, conversion, OpenAPI, client, and protobuf artifacts through `make update`; review generated `staging/src/k8s.io/api/workloadaccess/v1alpha1/zz_generated.deepcopy.go` and `pkg/apis/workloadaccess/v1/zz_generated.conversion.go` outputs without hand-editing generated files.
- [ ] T037 [P] Update `specs/001-jit-workload-access/quickstart.md` to match the implemented API, permissions, feature-gate configuration, recording sink, notification options, and terminal-service credential flow.
- [ ] T038 Review fail-closed errors, audit annotations, webhook redaction, and API error causes across `pkg/registry/workloadaccess/request/approval.go`, `pkg/registry/core/pod/rest/subresources.go`, and `pkg/kubeapiserver/authorizer/workloadaccess.go`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Tasks T001 and T002 are independent; T003 follows API group registration and feature-gate availability.
- **Foundational (Phase 2)**: Depends on Setup. T005 and T006 can proceed in parallel once the package layout is established; registry storage assembly depends on API registration.
- **User Stories (Phase 3+)**: Depend on the foundational phase. Complete them in priority order for incremental delivery.
- **Polish (Phase 10)**: Depends on all implementation stories; generated outputs must follow API type changes.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. User Story 2 supplies the approval decision endpoint needed to exercise its approved-access path end to end.
- **User Story 2 (P1)**: Builds on request storage and grant admission from User Story 1; completes the grant lifecycle.
- **User Story 4 (P1)**: Uses active request decisions and cancellation semantics from User Stories 1 and 2.
- **User Story 3 (P2)**: Uses request update authorization and session admission from User Stories 1 and 2; its updates integrate with User Story 4 history and session state.
- **User Story 5 (P2)**: Uses request decisions from User Story 2 and session recording from User Story 4.
- **User Story 6 (P2)**: Uses active request validation from User Story 1 and session admission from User Story 4.
- **User Story 7 (P3)**: Its policy evaluator is foundational; this story completes policy API, operator configuration, opt-in integration, and metrics for the full workflow.

### Parallel Opportunities

- T001 and T002 can run in parallel; T005 and T006 can run in parallel after the package skeleton exists.
- In User Story 1, T010 and T011 touch separate files and can proceed in parallel after the API type shape is agreed; T012 depends on both resolver and authorizer interfaces.
- In User Story 4, T021 can proceed in parallel with T019/T020, while T022 depends on the recorder and session metadata interfaces.
- In User Story 7, policy API/storage, operator options, and metrics are separate work areas after shared types and wiring decisions are settled.
- Different story teams can work in parallel after Phase 2 only where the listed story dependencies are satisfied; the approval, recording, node, and credential flows have explicit cross-story dependencies.

### Parallel Example: User Story 1

```text
Task: T010 Resolve workload references to current and future Pods in pkg/registry/workloadaccess/target/resolver.go
Task: T011 Add the opted-in namespace JIT authorizer in pkg/kubeapiserver/authorizer/workloadaccess.go

After both interfaces are agreed:
Task: T012 Recheck scope and reserve session capacity in pkg/registry/core/pod/rest/subresources.go
```

### Parallel Example: User Story 4

```text
Task: T019 Define WorkloadAccessSession API types in staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go
Task: T021 Implement the durable recording sink in pkg/registry/workloadaccess/recording/sink.go
```

## Implementation Strategy

### MVP First (User Story 1 with its approval prerequisite)

1. Complete Phase 1 and Phase 2.
2. Implement User Story 1 request storage and access enforcement.
3. Implement the minimum User Story 2 approval endpoint required to activate a request.
4. Validate request filing, separate-person approval, approved scope enforcement, and expiry/revocation behavior.
5. Add recording (User Story 4) before enabling the feature for operational use, since recording is mandatory for admitted sessions.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver User Story 1 with the approval path from User Story 2.
3. Complete the remaining User Story 2 lifecycle, then User Story 4 recording and retention.
4. Add User Stories 3, 5, and 6 as independent increments after their dependencies.
5. Complete User Story 7 policy and operations controls, then cross-cutting polish.

### Parallel Team Strategy

1. Complete API and storage setup together.
2. Split target resolution and authorization work in User Story 1; coordinate their interfaces before stream admission integration.
3. Once request and decision schemas stabilize, split recording sink work from session metadata work in User Story 4.
4. Assign policy, node lifecycle, and terminal credential work to separate contributors after their stated prerequisites are available.

## Notes

- `[P]` marks tasks that can run in parallel without editing the same files or depending on unfinished work.
- Story labels follow the user-story numbering and priority in `spec.md`.
- Data-model field constraints are cited in implementing tasks so `data-model.md` remains canonical.
- Generated files are produced through repository generation workflows and are never hand-edited.
