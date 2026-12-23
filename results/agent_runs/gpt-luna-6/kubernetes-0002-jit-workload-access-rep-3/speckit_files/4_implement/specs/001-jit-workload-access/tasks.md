---
description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/workload-access-api.md, quickstart.md

**Tests**: Include API, CLI, and integration tests because the feature specification defines independent test scenarios and measurable outcomes.

**Organization**: Tasks are grouped by user story so each behavior can be implemented and checked at its story checkpoint.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes separate files and has no unfinished dependency.
- **[Story]**: User story served by the task.
- Every task names the repository file path(s) it changes.

## Path Conventions

This feature is implemented in the Kubernetes repository using staged API types, kube-apiserver registry and connect paths, and built-in kubectl commands as defined in `plan.md`.

---

## Phase 1: Setup

**Purpose**: Establish the disabled-by-default feature switch and public API group identity.

- [X] T001 Add the `WorkloadAccess` alpha feature gate, defaulting to disabled, in `pkg/features/kube_features.go`
- [X] T002 [P] Define and register the `workloadaccess.k8s.io/v1alpha1` API group in `staging/src/k8s.io/api/workloadaccess/v1alpha1/register.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared API, storage, identity, and recording foundations required by all user stories.

- [X] T003 Define public policy, request, session, event, and credential API types in `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go`; preserve the canonical field constraints in `data-model.md` for `WorkloadAccessPolicy.spec.enabled`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedActions`, `WorkloadAccessPolicy.spec.requireMaxSessions`, `WorkloadAccessPolicy.spec.maxSessions`, `WorkloadAccessPolicy.spec.allowNodeTargets`, `WorkloadAccessPolicy.spec.notificationDestinationRef`, `WorkloadAccessRequest.spec.requester.username`, `WorkloadAccessRequest.spec.requester.uid`, `WorkloadAccessRequest.spec.requester.groups`, `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.actions`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.status.state`, `WorkloadAccessRequest.status.decision`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.expiresAt`, `WorkloadAccessRequest.status.sessionsStarted`, `WorkloadAccessRequest.status.activeSessionRefs`, `WorkloadAccessRequest.status.conditions`, `WorkloadAccessSession.spec.requestUID`, `WorkloadAccessSession.spec.requester`, `WorkloadAccessSession.spec.approverUID`, `WorkloadAccessSession.spec.target`, `WorkloadAccessSession.spec.action`, `WorkloadAccessSession.spec.openedAt`, `WorkloadAccessSession.spec.clientType`, `WorkloadAccessSession.status.state`, `WorkloadAccessSession.status.startedAt`, `WorkloadAccessSession.status.endedAt`, `WorkloadAccessSession.status.endReason`, `WorkloadAccessSession.status.recordingRef`, `WorkloadAccessSession.status.portForwardSummary`, `WorkloadAccessEvent.eventType`, `WorkloadAccessEvent.actor`, `WorkloadAccessEvent.timestamp`, `WorkloadAccessEvent.changedFields`, `WorkloadAccessEvent.deliveryOutcome`, `WorkloadAccessCredential.spec.requestUID`, `WorkloadAccessCredential.spec.requesterUID`, `WorkloadAccessCredential.spec.tokenHash`, `WorkloadAccessCredential.spec.issuedAt`, `WorkloadAccessCredential.spec.expiresAt`, and `WorkloadAccessCredential.status.revokedAt`
- [X] T004 Add internal API types, version conversions, and scheme registration in `pkg/apis/workloadaccess/types.go`, `pkg/apis/workloadaccess/v1alpha1/conversion.go`, and `pkg/apis/workloadaccess/install/install.go`
- [X] T005 Generate API deepcopy and related generated artifacts from the staged API sources by running `make update`; generated outputs include `staging/src/k8s.io/api/workloadaccess/v1alpha1/zz_generated.deepcopy.go`
- [X] T006 Add feature-gated API installation and shared REST storage wiring in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go` and `pkg/kubeapiserver/workloadaccess/install.go`
- [X] T007 Add shared request identity extraction and authorization context helpers in `pkg/kubeapiserver/workloadaccess/identity.go`
- [X] T008 Define the shared cluster-local recording-store interface, encryption/configuration boundary, and fail-closed initialization in `pkg/kubeapiserver/workloadaccess/recording/store.go` and `pkg/kubeapiserver/workloadaccess/recording/config.go`
- [X] T009 Add common immutable event creation and request-read authorization helpers in `pkg/registry/workloadaccess/event/event.go` and `pkg/registry/workloadaccess/authorization.go`

**Checkpoint**: The gated API group, internal types, shared identity helpers, and recording-store boundary are available to story implementations.

---

## Phase 3: User Story 1 - Request and use workload access (Priority: P1) 🎯 MVP

**Goal**: File a request, record a separate human approval, and use only its approved actions and targets through ordinary pod streaming commands.

**Independent Test**: In an opted-in namespace, create a request, approve it as a different identity, then confirm only the approved requester, targets, actions, and active period can open recorded sessions.

### Tests for User Story 1

- [X] T010 [P] [US1] Add request and policy validation tests for caller-set identity, duration, actions, target kinds, severity, session limits, and policy restrictions in `pkg/apis/workloadaccess/validation/validation_test.go`
- [X] T011 [P] [US1] Add request state and approval strategy tests for allowed transitions, approver identity capture, and UID-based self-approval rejection in `pkg/registry/workloadaccess/request/strategy_test.go`
- [X] T012 [P] [US1] Add atomic concurrent session-limit admission tests in `pkg/registry/workloadaccess/request/storage/storage_test.go`
- [ ] T013 [P] [US1] Add end-to-end request, approval, scope denial, and ordinary exec integration scenarios in `test/integration/workloadaccess/request_access_test.go`
- [X] T014 [P] [US1] Add built-in create, list, describe, approve, and deny command tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go`

### Implementation for User Story 1

- [X] T015 [US1] Implement policy and request field validation in `pkg/apis/workloadaccess/validation/validation.go` using `data-model.md` definitions for `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedActions`, `WorkloadAccessPolicy.spec.maxSessions`, `WorkloadAccessRequest.spec.requester.username`, `WorkloadAccessRequest.spec.requester.uid`, `WorkloadAccessRequest.spec.requester.groups`, `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.actions`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, and `WorkloadAccessRequest.spec.maxSessions`
- [X] T016 [P] [US1] Implement operator-managed policy REST storage and policy update strategy in `pkg/registry/workloadaccess/policy/strategy.go` and `pkg/registry/workloadaccess/policy/storage/storage.go`
- [X] T017 [US1] Implement request REST storage, create strategy, status strategy, and approve/deny transitions in `pkg/registry/workloadaccess/request/strategy.go` and `pkg/registry/workloadaccess/request/storage/storage.go` using `data-model.md` definitions for `WorkloadAccessRequest.status.state`, `WorkloadAccessRequest.status.decision`, and `WorkloadAccessRequest.status.approvedAt`
- [X] T018 [US1] Register policy and request resources, status subresource, and namespace/cluster approval authorization in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`
- [X] T019 [US1] Implement compare-and-swap session reservation and request-bound session/start-event persistence in `pkg/registry/workloadaccess/request/session_admission.go` and `pkg/registry/workloadaccess/session/storage/storage.go` using `data-model.md` definitions for `WorkloadAccessRequest.status.sessionsStarted`, `WorkloadAccessRequest.status.activeSessionRefs`, `WorkloadAccessSession.spec.requestUID`, `WorkloadAccessSession.spec.requester`, `WorkloadAccessSession.spec.approverUID`, `WorkloadAccessSession.spec.target`, `WorkloadAccessSession.spec.action`, `WorkloadAccessSession.spec.openedAt`, `WorkloadAccessSession.spec.clientType`, and `WorkloadAccessSession.status.state`
- [X] T020 [US1] Implement pod and workload target resolution by object UID and controller owner chain in `pkg/registry/core/pod/target_resolution.go`
- [ ] T021 [US1] Implement JIT connect admission for exec, attach, and port-forward while preserving existing RBAC and disabled/non-opted behavior in `pkg/registry/core/pod/rest/authorize.go` and `pkg/registry/core/pod/rest/subresources.go`
- [ ] T022 [US1] Implement timestamped exec/attach stream recording and port-forward connection/byte metadata through the configured store in `pkg/registry/core/pod/rest/recording.go`
- [ ] T023 [US1] Add session audit annotations and immutable Filed, Approved, Denied, SessionStarted, and SessionEnded events in `pkg/registry/workloadaccess/event/event.go` and `pkg/registry/core/pod/rest/authorize.go`
- [X] T024 [US1] Implement built-in `kubectl access` request create, list, describe, approve, and deny workflows in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` and register them in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`

**Checkpoint**: A requester can complete the core approval flow, use normal pod commands within scope, and every admitted stream is recorded and attributable.

---

## Phase 4: User Story 2 - Adjust or end an active request (Priority: P1)

**Goal**: Apply requester updates to future sessions, preserve open sessions on update, and end access through completion, revocation, or expiry with bounded shutdown.

**Independent Test**: Update an active request and inspect its field-level event, then complete, revoke, or expire it and verify new sessions are denied and active streams close within 30 seconds.

### Tests for User Story 2

- [X] T025 [P] [US2] Add active request update, completion, revocation, expiry, event, and 30-second shutdown tests in `pkg/registry/workloadaccess/request/lifecycle_test.go`
- [X] T026 [P] [US2] Add notification retry and sev1 escalation tests proving delivery failure or timeout never grants access in `pkg/controller/workloadaccess/notification/notification_test.go`
- [ ] T027 [P] [US2] Add cross-replica stream cancellation integration scenarios for request completion, revocation, and expiry in `test/integration/workloadaccess/revocation_test.go`
- [X] T028 [P] [US2] Add update, complete, revoke, and event-watch command tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/request_lifecycle_test.go`

### Implementation for User Story 2

- [X] T029 [US2] Implement active request updates with policy revalidation and field-level old/new event values in `pkg/registry/workloadaccess/request/strategy.go` and `pkg/registry/workloadaccess/request/storage/storage.go`
- [X] T030 [US2] Implement requester completion, approver revocation, and expiry transitions in `pkg/registry/workloadaccess/request/lifecycle.go` and `pkg/registry/workloadaccess/request/strategy.go`
- [ ] T031 [US2] Implement request watch fanout, ten-second revalidation fallback, and stream cancellation across API-server replicas within the 30-second bound in `pkg/kubeapiserver/workloadaccess/sessions.go` and `pkg/registry/core/pod/rest/recording.go`
- [X] T032 [US2] Implement lifecycle notification dispatch with retry/backoff and sev1 ten-minute escalation that leaves requests pending in `pkg/controller/workloadaccess/notification/controller.go`
- [ ] T033 [US2] Register notification controller inputs and operator destination configuration in `pkg/kubeapiserver/workloadaccess/notification_config.go`
- [X] T034 [US2] Implement built-in request update, complete, revoke, and event-watch commands in `staging/src/k8s.io/kubectl/pkg/cmd/access/request_lifecycle.go`

**Checkpoint**: Updates affect new admissions, and all request-ending paths deny new sessions and stop existing sessions within the required bound.

---

## Phase 5: User Story 3 - Review incident sessions (Priority: P2)

**Goal**: Let authorized viewers inspect request session history and replay selected exec or attach recordings, with port-forward metadata review.

**Independent Test**: As an authorized viewer, inspect a request's sessions and replay one exec/attach session with timestamps and original timing; confirm an unauthorized viewer is denied and port-forward review shows connection metadata only.

### Tests for User Story 3

- [X] T035 [P] [US3] Add request-read authorization tests for session, event, and replay operations in `pkg/registry/workloadaccess/authorization_test.go`
- [X] T036 [P] [US3] Add replay ordering, original timing, port-forward metadata, and recording-store failure tests in `pkg/registry/workloadaccess/session/replay_test.go`
- [ ] T037 [P] [US3] Add session history, unauthorized read, and replay integration scenarios in `test/integration/workloadaccess/replay_test.go`
- [X] T038 [P] [US3] Add session listing and individual replay command tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/session_test.go`

### Implementation for User Story 3

- [X] T039 [US3] Implement session and event get/list/watch storage with parent-request read authorization in `pkg/registry/workloadaccess/session/storage/storage.go` and `pkg/registry/workloadaccess/event/storage/storage.go`
- [X] T040 [US3] Implement individual recording replay streaming with timestamps and original timing, plus metadata-only port-forward review, in `pkg/registry/workloadaccess/session/replay.go`
- [X] T041 [US3] Register session, replay, and event resources and subresources in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`
- [X] T042 [US3] Implement request-end retention cleanup for session/event metadata, credential references, recording references, and stored payloads in `pkg/controller/workloadaccess/retention/controller.go`
- [X] T043 [US3] Implement built-in session history and individual replay commands in `staging/src/k8s.io/kubectl/pkg/cmd/access/session.go`

**Checkpoint**: Request readers can find and replay individual sessions, while recording data follows the same access and retention rules as its request.

---

## Phase 6: User Story 4 - Request node-level incident access (Priority: P2)

**Goal**: Enforce node-target approval eligibility and provide a server-managed diagnostic pod tied to the approved node and request.

**Independent Test**: Approve a node target as a namespace approver when a namespace pod is on that node; verify exec/attach works only in the diagnostic pod. Repeat without such a pod and confirm only cluster-wide approval can approve.

### Tests for User Story 4

- [X] T044 [P] [US4] Add node target/action validation and namespace pod-on-node approval eligibility tests in `pkg/registry/workloadaccess/request/node_approval_test.go`
- [ ] T045 [P] [US4] Add diagnostic pod pinning, ownership, cleanup, and forbidden direct-mutation tests in `pkg/registry/core/pod/node_diagnostic_test.go`
- [ ] T046 [P] [US4] Add node request and approval integration scenarios for namespace and cluster approvers in `test/integration/workloadaccess/node_access_test.go`

### Implementation for User Story 4

- [X] T047 [US4] Enforce node target policy and exec/attach-only validation, including namespace approver eligibility at decision time, in `pkg/registry/workloadaccess/request/node_approval.go`
- [ ] T048 [US4] Implement request-owned diagnostic pod creation pinned to the approved node, fixed diagnostic profile, and requester mutation protection in `pkg/registry/core/pod/node_diagnostic.go`
- [ ] T049 [US4] Resolve approved Node targets to their diagnostic pod for JIT connect admission and clean up the pod when the request ends in `pkg/registry/core/pod/target_resolution.go` and `pkg/registry/workloadaccess/request/lifecycle.go`
- [X] T050 [US4] Add node target selection and node-scope display to built-in request create and describe commands in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`

**Checkpoint**: Node access is limited to the approved node's request-owned diagnostic environment and follows normal recording and shutdown behavior.

---

## Phase 7: User Story 5 - Use an approved request through a terminal service (Priority: P2)

**Goal**: Issue a short-lived request-scoped bearer credential that authenticates terminal-service sessions as the original requester and rechecks live request scope.

**Independent Test**: Obtain a credential for an active request, open a terminal-service session, verify requester/request attribution and scope, then confirm expiry or revocation blocks new sessions.

### Tests for User Story 5

- [X] T051 [P] [US5] Add credential issuance, hash-only storage, expiry, revocation, and request-scope authentication tests in `pkg/kubeapiserver/workloadaccess/credential/authenticator_test.go`
- [X] T052 [P] [US5] Add token subresource authorization and credential record tests in `pkg/registry/workloadaccess/credential/storage/storage_test.go`
- [ ] T053 [P] [US5] Add terminal-service credential session attribution and post-revocation denial integration scenarios in `test/integration/workloadaccess/terminal_credential_test.go`
- [X] T054 [P] [US5] Add request-scoped credential command tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/token_test.go`

### Implementation for User Story 5

- [X] T055 [US5] Implement credential API storage, token-hash-only persistence, and expiry constraints in `pkg/registry/workloadaccess/credential/storage/storage.go` using `data-model.md` definitions for `WorkloadAccessCredential.spec.requestUID`, `WorkloadAccessCredential.spec.requesterUID`, `WorkloadAccessCredential.spec.tokenHash`, `WorkloadAccessCredential.spec.issuedAt`, `WorkloadAccessCredential.spec.expiresAt`, and `WorkloadAccessCredential.status.revokedAt`
- [X] T056 [US5] Implement requester-authorized token subresource issuance and one-time raw credential response in `pkg/registry/workloadaccess/request/token.go`
- [ ] T057 [US5] Implement request credential authentication and live request-state/scope revalidation in `pkg/kubeapiserver/workloadaccess/credential/authenticator.go` and register it in `pkg/kubeapiserver/authenticator/config.go`
- [X] T058 [US5] Register credential resource and request token subresource storage in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`
- [X] T059 [US5] Implement the built-in terminal-service credential acquisition command in `staging/src/k8s.io/kubectl/pkg/cmd/access/token.go`

**Checkpoint**: Terminal-service sessions use the human requester's identity and cannot outlive or exceed the current request grant.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Validate global safety properties and the documented Alpha workflow across all stories.

- [ ] T060 [P] Add disabled-feature and non-opted-in namespace regression coverage proving existing access behavior is unchanged in `test/integration/workloadaccess/feature_disabled_test.go`
- [ ] T061 [P] Add API-server admission latency and request-state lookup benchmarks for opted-in and non-opted-in namespaces in `pkg/registry/core/pod/rest/authorize_bench_test.go`
- [ ] T062 Validate the request, approval, recording, replay, revocation, node, and terminal credential workflows in `specs/001-jit-workload-access/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the feature gate and API group.
- **Foundational (Phase 2)**: Depends on Setup; blocks all user story work because it establishes the shared types, storage, identity, and recording boundary.
- **User Stories (Phases 3-7)**: Depend on the foundational phase. User Story 1 is the MVP base; User Stories 2-5 build on request/session admission and recording behavior from User Story 1.
- **Polish (Final Phase)**: Depends on the safety behavior in the user stories being implemented; disabled-mode regression and performance work can start after the connect admission path exists.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on other stories.
- **User Story 2 (P1)**: Depends on User Story 1 request state, events, and admitted stream lifecycle.
- **User Story 3 (P2)**: Depends on User Story 1 session records and recording output; adds viewer access and replay.
- **User Story 4 (P2)**: Depends on User Story 1 approval, connect admission, session recording, and target resolution.
- **User Story 5 (P2)**: Depends on User Story 1 request scope, connect admission, and session attribution.

### Within Each User Story

- Write the listed story tests first and confirm they fail for the missing behavior before implementation.
- Implement validation and storage before the behavior that consumes those resources.
- Preserve existing authorization and fail-closed recording behavior at every connect admission.
- Run the independent test criteria at the story checkpoint before proceeding.

### Parallel Opportunities

- Setup T001 and T002 can run in parallel.
- Public type generation and internal API conversion can proceed as their dependencies allow; independent unit/integration/CLI test files within a story are marked `[P]`.
- Within User Story 1, policy storage (T016) can proceed separately from request storage (T017); test tasks T010-T014 touch distinct test files.
- For User Stories 2-5, the test tasks marked `[P]` touch separate test files and can be prepared together; implementation tasks must respect the dependencies in the task order.
- After User Story 1, User Stories 2-5 can be assigned to separate owners for planning or implementation slices, but their integration checkpoints require User Story 1 behavior to be available.
- Polish T060 and T061 touch separate files and can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Prepare independent tests in parallel before implementing the story:
Task: "Add request and policy validation tests in pkg/apis/workloadaccess/validation/validation_test.go"
Task: "Add request state and approval strategy tests in pkg/registry/workloadaccess/request/strategy_test.go"
Task: "Add atomic concurrent session-limit admission tests in pkg/registry/workloadaccess/request/storage/storage_test.go"
Task: "Add request flow integration scenarios in test/integration/workloadaccess/request_access_test.go"
Task: "Add built-in access command tests in staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including request validation, separate human approval, scoped connect admission, and recording.
3. Verify the User Story 1 independent test criteria, including rejection outside request scope and concurrent session limits.
4. Deliver the Alpha MVP with the feature disabled by default and namespace opt-in required.

### Incremental Delivery

1. Deliver User Story 1 as the core JIT approval and recorded-session increment.
2. Add User Story 2 for request updates, lifecycle shutdown, and notifications.
3. Add User Story 3 for authorized session history, replay, and retention.
4. Add User Story 4 for restricted node diagnostics.
5. Add User Story 5 for terminal-service credentials and requester attribution.
6. Complete cross-cutting disabled-mode and performance validation.

## Notes

- `[P]` marks work in separate files with no unfinished dependencies.
- Every story task carries its `[US#]` label; setup, foundation, and polish tasks do not.
- Data-model citations identify the canonical field definition; task-specific additions must remain compatible with those definitions.
- Generated API files are produced by `make update` and are not edited by hand.
