---
description: "Task list for Just-in-Time Workload Access Requests"
---

# Tasks: Just-in-Time Workload Access Requests

**Input**: Design documents from `/specs/001-workload-access-requests/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/, quickstart.md

**Organization**: Tasks are grouped by user story to enable incremental implementation and validation. The specification defines independent test criteria but does not explicitly request repository test-writing tasks.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the default-off feature switch used to guard the alpha API and enforcement path.

- [x] T001 Add the default-off alpha `WorkloadAccessRequests` feature gate in `pkg/features/kube_features.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define and serve the common API resources and lifecycle storage needed by all user stories.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [x] T002 [P] Define the versioned request, policy, event, and session API types and validation markers in `staging/src/k8s.io/api/access/v1alpha1/types.go`; use `data-model.md` as canonical for `WorkloadAccessRequest.spec.targets[]`, `WorkloadAccessRequest.spec.actions[]`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentReference`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.status.requester`, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.submittedAt`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.expiresAt`, `WorkloadAccessRequest.status.endedAt`, `WorkloadAccessRequest.status.approver`, `WorkloadAccessRequest.status.decision`, `WorkloadAccessRequest.status.activeSessionCount`, `WorkloadAccessRequest.status.sessionsAdmitted`, `WorkloadAccessRequest.status.conditions[]`, `WorkloadAccessRequest.status.observedGeneration`, `WorkloadAccessPolicy.enabled`, `WorkloadAccessPolicy.maxDuration`, `WorkloadAccessPolicy.allowedActions[]`, `WorkloadAccessPolicy.requireSessionLimit`, `WorkloadAccessPolicy.maxSessions`, `WorkloadAccessPolicy.allowNodeTargets`, `WorkloadAccessPolicy.generation`, `WorkloadAccessEvent.requestRef`, `WorkloadAccessEvent.type`, `WorkloadAccessEvent.actor`, `WorkloadAccessEvent.eventTime`, `WorkloadAccessEvent.fieldChanges[]`, `WorkloadAccessEvent.reason`, `WorkloadAccessEvent.message`, `WorkloadAccessEvent.sessionRef`, `WorkloadAccessSession.requestRef`, `WorkloadAccessSession.requester`, `WorkloadAccessSession.approver`, `WorkloadAccessSession.targetRef`, `WorkloadAccessSession.action`, `WorkloadAccessSession.startedAt`, `WorkloadAccessSession.endedAt`, `WorkloadAccessSession.phase`, `WorkloadAccessSession.terminationReason`, `WorkloadAccessSession.recordingRef`, `WorkloadAccessSession.recordingDigest`, `WorkloadAccessSession.recordedBytes`, `WorkloadAccessSession.portForward[]`, and `WorkloadAccessSession.apiServerID`.
- [ ] T003 Add internal API types, scheme registration, conversions, defaults, and field validation in `pkg/apis/access/`; implement `data-model.md` invariants for `WorkloadAccessRequest.spec.targets[]`, `WorkloadAccessRequest.spec.actions[]`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentReference`, `WorkloadAccessRequest.spec.severity`, and `WorkloadAccessRequest.status.requester`, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.expiresAt`, `WorkloadAccessRequest.status.endedAt`, `WorkloadAccessRequest.status.approver`, and `WorkloadAccessRequest.status.decision`.
- [x] T004 Run `make update` to generate API deep-copy, conversion, OpenAPI, client, informer, and lister sources for `staging/src/k8s.io/api/access/v1alpha1/` and `staging/src/k8s.io/client-go/access/` from the API source definitions.
- [x] T005 Implement namespaced REST storage, strategies, and API group/version registration for the request, policy, event, and session resources in `pkg/registry/access/rest/` and `pkg/controlplane/apiserver/apis.go`, guarded by `WorkloadAccessRequests`.
- [x] T006 Wire the access API scheme and install its group into API-server storage and discovery in `pkg/controlplane/apiserver/` and `pkg/controlplane/instance.go`.

**Checkpoint**: The gated API group and common resource storage are available; story implementation can begin.

---

## Phase 3: User Story 1 - Request and use workload access (Priority: P1) 🎯 MVP

**Goal**: Let an engineer file a scoped request, receive approval from another authorized person, and use only approved pod streaming actions and targets.

**Independent Test**: In an opted-in namespace, submit a request, approve it as another user, then verify an allowed action on a covered pod succeeds while an unapproved action, target, or user is refused. Confirm namespaces without an enabled policy retain existing authorization.

### Implementation for User Story 1

- [x] T007 [P] [US1] Implement request creation and pending-state initialization, capturing requester identity from authenticated `user.Info` and emitting the submitted lifecycle record in `pkg/registry/access/rest/workloadaccessrequest.go`; follow `data-model.md` for `WorkloadAccessRequest.status.requester`, `WorkloadAccessRequest.status.phase`, and `WorkloadAccessRequest.status.submittedAt`.
- [x] T008 [P] [US1] Implement approve and deny REST subresources with RBAC checks, stable UID self-decision rejection, decision attribution, and state transitions in `pkg/registry/access/rest/decision.go`; follow `data-model.md` for `WorkloadAccessRequest.status.approver`, `WorkloadAccessRequest.status.decision`, `WorkloadAccessRequest.status.approvedAt`, and `WorkloadAccessRequest.status.phase`.
- [x] T009 [US1] Resolve named pod UIDs and supported workload ownership/current pod placement for request targets in `pkg/registry/access/targetresolver/`; enforce `data-model.md` constraints for `WorkloadAccessRequest.spec.targets[]` and `WorkloadAccessSession.targetRef`.
- [x] T010 [US1] Add a JIT authorizer for opted-in namespace `pods/exec`, `pods/attach`, and `pods/portforward` requests, including both `get` and `create` checks, and delegate all other requests to the configured authorizer in `pkg/controlplane/apiserver/`; enforce `data-model.md` for `WorkloadAccessRequest.spec.actions[]`, `WorkloadAccessRequest.status.requester`, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.expiresAt`, and `WorkloadAccessRequest.status.observedGeneration`.
- [x] T011 [US1] Register `kubectl access request create`, `get`, `list`, `approve`, and `deny` commands using the staged Cobra command framework in `staging/src/k8s.io/kubectl/pkg/cmd/access/request/` and `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`.
- [x] T012 [US1] Implement CLI request flags, server-backed validation output, and human-readable plus `-o json` request display in `staging/src/k8s.io/kubectl/pkg/cmd/access/request/create.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/request/get.go`; expose constraints defined by `data-model.md` for `WorkloadAccessRequest.spec.targets[]`, `WorkloadAccessRequest.spec.actions[]`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentReference`, and `WorkloadAccessRequest.spec.severity`.

**Checkpoint**: A requester can file and use approved in-scope pod access, while out-of-scope attempts and self-approval fail.

---

## Phase 4: User Story 2 - Review, update, and end an incident request (Priority: P1)

**Goal**: Let approvers review and end requests, let requesters adjust an active scope or complete it, and enforce current namespace policy.

**Independent Test**: Approve a request, update its targets and duration as the requester, confirm the new scope applies to new sessions and is visible in history, then revoke or complete it and verify new sessions are refused and open sessions close within 30 seconds.

### Implementation for User Story 2

- [x] T013 [P] [US2] Implement namespaced policy validation and policy-generation tracking in `pkg/apis/access/validation/validation.go` and `pkg/registry/access/rest/workloadaccesspolicy.go`; follow `data-model.md` for `WorkloadAccessPolicy.enabled`, `WorkloadAccessPolicy.maxDuration`, `WorkloadAccessPolicy.allowedActions[]`, `WorkloadAccessPolicy.requireSessionLimit`, `WorkloadAccessPolicy.maxSessions`, `WorkloadAccessPolicy.allowNodeTargets`, and `WorkloadAccessPolicy.generation`.
- [x] T014 [US2] Implement requester-only scope patch and completion plus approver-only revocation in `pkg/registry/access/rest/scope.go` and `pkg/registry/access/rest/transition.go`; apply `data-model.md` invariants for `WorkloadAccessRequest.spec.targets[]`, `WorkloadAccessRequest.spec.actions[]`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.expiresAt`, and `WorkloadAccessRequest.status.endedAt`.
- [x] T015 [US2] Append sanitized field-level update and terminal lifecycle entries as part of accepted scope and transition mutations in `pkg/registry/access/rest/events.go`; follow `data-model.md` for `WorkloadAccessEvent.requestRef`, `WorkloadAccessEvent.type`, `WorkloadAccessEvent.actor`, `WorkloadAccessEvent.eventTime`, `WorkloadAccessEvent.fieldChanges[]`, `WorkloadAccessEvent.reason`, `WorkloadAccessEvent.message`, and `WorkloadAccessEvent.sessionRef`.
- [ ] T016 [US2] Implement expiry and access-ending reconciliation, including immediate denial of new streams and cancellation of active stream handles within 30 seconds, in `pkg/controller/access/expiry/` and `pkg/controlplane/apiserver/`; maintain `data-model.md` fields `WorkloadAccessRequest.status.expiresAt`, `WorkloadAccessRequest.status.endedAt`, `WorkloadAccessRequest.status.activeSessionCount`, `WorkloadAccessRequest.status.sessionsAdmitted`, `WorkloadAccessRequest.status.conditions[]`, and `WorkloadAccessRequest.status.observedGeneration`.
- [x] T017 [US2] Add `kubectl access request update`, `complete`, and `revoke` commands with field-level change and resulting-expiration output in `staging/src/k8s.io/kubectl/pkg/cmd/access/request/update.go`, `complete.go`, and `revoke.go`.

**Checkpoint**: Updates affect only new admissions; completion, revocation, expiry, and invalidating policy changes end access according to the lifecycle contract.

---

## Phase 5: User Story 3 - Review session history (Priority: P1)

**Goal**: Record admitted sessions, expose request-scoped history, replay interactive streams, and retain recordings for the configured period.

**Independent Test**: Open exec/attach and port-forward sessions under a request; verify request-scoped reader permissions, requester and approver attribution, timestamps, interactive replay order/timing, port-forward port and byte counts, fail-closed recording, and deletion after retention.

### Implementation for User Story 3

- [ ] T018 [P] [US3] Implement immutable event and session persistence strategies and request-scoped event/session listing in `pkg/registry/access/rest/events.go`, `sessions.go`, and `storage_access.go`; follow `data-model.md` for `WorkloadAccessEvent.requestRef`, `WorkloadAccessEvent.type`, `WorkloadAccessEvent.actor`, `WorkloadAccessEvent.eventTime`, `WorkloadAccessEvent.fieldChanges[]`, `WorkloadAccessEvent.reason`, `WorkloadAccessEvent.message`, `WorkloadAccessEvent.sessionRef`, and `WorkloadAccessSession.requestRef`, `WorkloadAccessSession.requester`, `WorkloadAccessSession.approver`, `WorkloadAccessSession.targetRef`, `WorkloadAccessSession.action`, `WorkloadAccessSession.startedAt`, `WorkloadAccessSession.endedAt`, `WorkloadAccessSession.phase`, `WorkloadAccessSession.terminationReason`, `WorkloadAccessSession.recordingRef`, `WorkloadAccessSession.recordingDigest`, `WorkloadAccessSession.recordedBytes`, `WorkloadAccessSession.portForward[]`, and `WorkloadAccessSession.apiServerID`.
- [x] T019 [US3] Implement the HTTPS/mTLS recording sink client, bounded streaming frame transport, reserve/finalize/replay/delete operations, and actionable 503 handling in `pkg/controlplane/apiserver/recording/`; follow `contracts/recording-sink.md` and `data-model.md` for the `Recording object` and `WorkloadAccessSession.recordingRef`, `WorkloadAccessSession.recordingDigest`, and `WorkloadAccessSession.recordedBytes`.
- [x] T020 [US3] Add API-server recording sink URL, CA/client certificate/key, and retention configuration with validation in `pkg/kubeapiserver/options/` and `pkg/kubeapiserver/`; implement settings from `contracts/recording-sink.md`.
- [ ] T021 [US3] Wrap every exec, attach, and port-forward proxy/upgrade path at the pod REST streaming boundary, create session metadata before admission, stream recordings with bounded memory, and fail closed on recorder failure in `pkg/registry/core/pod/rest/subresources.go` and `pkg/controlplane/apiserver/recording/`; preserve `data-model.md` for `WorkloadAccessSession.action`, `WorkloadAccessSession.startedAt`, `WorkloadAccessSession.endedAt`, `WorkloadAccessSession.phase`, `WorkloadAccessSession.terminationReason`, `WorkloadAccessSession.portForward[]`, and `WorkloadAccessSession.apiServerID`.
- [ ] T022 [US3] Implement request-authorized event/session history and recording replay endpoints, preserving interactive frame order and timing while returning port-forward metadata only, in `pkg/registry/access/rest/history.go` and `pkg/controlplane/apiserver/recording/replay.go`.
- [x] T023 [US3] Implement retention reconciliation that deletes expired sink objects and applies the API metadata retention policy in `pkg/controller/access/retention/`; follow `data-model.md` for `WorkloadAccessSession.recordingRef` and `Recording object` retention semantics.
- [ ] T024 [US3] Add `kubectl access request events`, `request sessions`, and `session replay` commands with request-scoped access errors in `staging/src/k8s.io/kubectl/pkg/cmd/access/request/history.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/session/replay.go`.

**Checkpoint**: Every admitted stream has durable, attributable session metadata and recording behavior; authorized readers can inspect and replay it.

---

## Phase 6: User Story 4 - Use an engineer's request through a terminal service (Priority: P2)

**Goal**: Issue a short-lived credential for an active request that remains tied to the engineer and is checked against live request state on every stream.

**Independent Test**: Obtain a credential as the requester, use it for an allowed terminal-service session, reject an out-of-scope attempt and use after expiry/revocation, and verify extending the request does not extend the issued credential.

### Implementation for User Story 4

- [ ] T025 [P] [US4] Implement requester-only credential issuance with audience-bound signed claims and expiry capped by requested lifetime, request expiry, and eight hours after approval in `pkg/registry/access/rest/credential.go`; implement `data-model.md` `RequestBoundCredential` issuer, audience, subject UID/name, request UID, issued-at, and expiry fields.
- [ ] T026 [US4] Add the request-bound credential authenticator and live request/policy recheck integration in `pkg/authentication/requestbound/` and `pkg/controlplane/apiserver/`; ensure the credential maps to the requester identity in `data-model.md` `RequestBoundCredential` and `WorkloadAccessRequest.status.requester`.
- [ ] T027 [US4] Add `kubectl access credential NAME --audience AUDIENCE` with explicit machine-readable-only token output and no credential logging in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go`.

**Checkpoint**: Terminal-service sessions have the requester's identity and scope, and issued credentials never widen or outlive their request authorization.

---

## Phase 7: User Story 5 - Debug an eligible node during an incident (Priority: P2)

**Goal**: Support policy-approved node requests through a server-managed debug pod, with namespace or cluster approval determined by current pod placement.

**Independent Test**: Approve a node with a pod from the request namespace as a namespace approver and verify a recorded exec/attach session; for a node without such a pod, reject namespace approval and require cluster approval. Verify revocation removes the debug pod and closes streams.

### Implementation for User Story 5

- [ ] T028 [US5] Implement node target validation, approval-time namespace pod-placement evaluation, and cluster-only approval when no qualifying pod exists in `pkg/registry/access/targetresolver/` and `pkg/registry/access/rest/decision.go`; follow `data-model.md` constraints for `WorkloadAccessRequest.spec.targets[]`, `WorkloadAccessRequest.spec.actions[]`, and `WorkloadAccessPolicy.allowNodeTargets`.
- [ ] T029 [US5] Implement controller-owned debug pod creation pinned to the approved node, requester-only exec/attach authorization, active stream association, and cleanup on completion, revocation, expiry, or recording failure in `pkg/controller/access/nodesessions/` and `pkg/controlplane/apiserver/`; follow `data-model.md` `WorkloadAccessEvent.type` values `NodeSessionCreated` and `NodeSessionRemoved`.
- [ ] T030 [US5] Add `kubectl access node-session NAME` to request server creation and print the managed pod reference for standard exec/attach use in `staging/src/k8s.io/kubectl/pkg/cmd/access/nodesession.go`.

**Checkpoint**: Node access is limited to managed debug pods, approved actions, eligible approval authority, and the request lifecycle.

---

## Phase 8: User Story 6 - Follow incident decisions and escalation (Priority: P3)

**Goal**: Expose durable lifecycle events to readers and configured notification destinations, escalate undecided sev1 requests after ten minutes, and report bounded aggregate metrics.

**Independent Test**: Follow request lifecycle events and receive configured notifications, verify sev1 escalation occurs after ten minutes without approval, and inspect aggregate metrics without identity labels.

### Implementation for User Story 6

- [ ] T031 [US6] Implement durable event outbox delivery to the configured notification webhook with bounded retries and sanitized payloads in `pkg/controller/access/notifications/`; use the lifecycle event fields in `data-model.md` `WorkloadAccessEvent.requestRef`, `WorkloadAccessEvent.type`, `WorkloadAccessEvent.actor`, `WorkloadAccessEvent.eventTime`, `WorkloadAccessEvent.fieldChanges[]`, `WorkloadAccessEvent.reason`, and `WorkloadAccessEvent.message`.
- [x] T032 [US6] Implement ten-minute escalation reconciliation for undecided sev1 requests, persist `Escalated` events, and leave requests pending until a different human decides in `pkg/controller/access/escalation/`; follow `data-model.md` `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.status.phase`, and `WorkloadAccessEvent.type`.
- [ ] T033 [US6] Add optional notification webhook URL and mTLS configuration with validation in `pkg/kubeapiserver/options/` and `pkg/kubeapiserver/`, following `contracts/recording-sink.md`.
- [ ] T034 [US6] Register aggregate request outcome, approval duration, active session, and recording byte metrics with bounded labels, and add request/session UIDs to applicable audit annotations in `pkg/controlplane/apiserver/` and `pkg/controller/access/`; conform to `contracts/api.md` metric names and attribution requirements.

**Checkpoint**: Readers can follow durable lifecycle events, configured notifications retry independently of access decisions, and escalation never grants access.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Keep the implementation guide aligned with the completed API, CLI, and operator configuration.

- [ ] T035 [P] Update `specs/001-workload-access-requests/quickstart.md` with final API-server options, policy and RBAC setup, CLI output, sink readiness behavior, lifecycle verification, and metric names.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the feature gate is needed by all gated API and control-plane paths.
- **Foundational (Phase 2)**: Depends on the feature gate; blocks all user stories. Run `make update` after source API definitions and before consuming generated clients.
- **User Stories (Phases 3–8)**: Depend on Phase 2. Implement in priority order for incremental delivery; later stories may proceed in parallel after shared API/storage foundations, subject to file ownership.
- **Polish (Phase 9)**: Depends on all desired story behavior and configuration being stable.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 only; MVP request, approval, and pod stream authorization.
- **US2 (P1)**: Depends on Phase 2; shares request lifecycle and authorizer with US1, so implement after US1's request and authorization paths.
- **US3 (P1)**: Depends on Phase 2; shares stream admission with US1 and access-ending cancellation with US2, so integrate after those paths.
- **US4 (P2)**: Depends on US1 live request authorization and US3 recording/session attribution.
- **US5 (P2)**: Depends on US1 decision/authorization and US3 recording, plus US2 lifecycle cleanup.
- **US6 (P3)**: Depends on the event and session records from US2/US3; notification delivery does not block request decisions.

### Parallel Opportunities

- T002 can be developed alongside T001 because the API source and feature-gate files are separate; T003 follows T002, and T004 follows both.
- In US1, T007, T008, and T009 work in separate registry/resolver files; T010 integrates their request state and target results, while CLI work can proceed against the contract.
- In US2, T013 policy work can proceed alongside US1 CLI work; T017 can proceed against the API contract while T014–T016 are implemented.
- In US3, sink client/config work (T019–T020) can proceed independently of history CLI work (T024); T021 depends on both the authorizer and recorder interfaces.
- US4 credential CLI work (T027), US5 CLI work (T030), and US6 notification/metrics work (T031–T034) can be split across separate files after their API dependencies are agreed.

## Parallel Example: User Story 1

```text
Task: T007 Implement request creation in pkg/registry/access/rest/workloadaccessrequest.go
Task: T008 Implement approval and denial in pkg/registry/access/rest/decision.go
Task: T009 Implement target resolution in pkg/registry/access/targetresolver/
Task: T011 Implement request workflow commands in staging/src/k8s.io/kubectl/pkg/cmd/access/request/
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2, including generated client sources via `make update`.
2. Complete Phase 3: request creation, distinct human approval/denial, and opted-in pod streaming enforcement.
3. Independently validate the US1 scenario in `spec.md` and the request/approval/use sequence in `quickstart.md`.
4. Deliver the P1 request-and-use path before adding updates, recording history, credentials, node access, or notifications.

### Incremental Delivery

1. Add US2 lifecycle updates, policy enforcement, expiry, completion, and revocation.
2. Add US3 durable session recording, history, replay, and retention.
3. Add US4 terminal-service credentials and US5 managed node debugging.
4. Add US6 notifications, escalation, and aggregate metrics.
5. Update and follow `quickstart.md` after the desired stories are implemented.

## Notes

- `[P]` marks tasks that can proceed in parallel because they work in separate files without an unfinished dependency.
- `[US#]` maps each story task to its user story in `spec.md`.
- Field constraints and lifecycle invariants are cited at the implementing task from `data-model.md`; generated files are produced only with `make update`.
- Repository tests are not broken out as tasks because the specification does not explicitly request test-writing tasks; use each story's independent test criterion for implementation validation.
