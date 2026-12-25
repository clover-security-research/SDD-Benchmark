# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) requires unit, integration and e2e tests, and the spec's "Independent Test" sections define them. Test tasks may be written before their implementation tasks; they should fail first.

**Organization**: Tasks are grouped by user story. Phases 1 and 2 are shared; user-story phases follow spec.md priority (P1 first, then P2).

**Citations**: Constrained fields cite `data-model.md` by `Entity.field`. Entity names are the `data-model.md` headings. Do not restate the constraint unless the task narrows it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1 to US7; US8 for the enablement story)
- Every task names exact file paths. Paths follow plan.md Project Structure.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons so later tasks land in the layout from plan.md

- [X] T001 Create the public API package skeleton with license header in `staging/src/k8s.io/api/workloadaccess/v1alpha1/doc.go` and `staging/src/k8s.io/api/workloadaccess/v1alpha1/register.go` (plan.md Project Structure; research R-01)
- [X] T002 [P] Create the internal group skeleton in `pkg/apis/workloadaccess/doc.go`, `pkg/apis/workloadaccess/register.go`, `pkg/apis/workloadaccess/install/install.go` and `pkg/apis/workloadaccess/v1alpha1/doc.go`, modelled on `pkg/apis/lifecycle` (plan.md; research "Repository facts")
- [X] T003 [P] Create package skeletons with `doc.go` in `pkg/auth/workloadaccess/doc.go`, `pkg/registry/workloadaccess/rest/doc.go`, `pkg/registry/workloadaccess/request/doc.go`, `pkg/registry/workloadaccess/policy/doc.go`, `pkg/registry/workloadaccess/recording/doc.go` and `pkg/controller/workloadaccess/doc.go` (plan.md Project Structure)
- [X] T004 [P] Create `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` with the command tree registered only when `KUBECTL_EXPERIMENTAL_WORKLOAD_ACCESS=1` is set (contracts/kubectl.md Enablement; spec A11)
- [X] T005 [P] Create `test/integration/workloadaccess/doc.go` so the integration package builds (plan.md Testing)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, gate, validation, grant math and storage that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Declare the `WorkloadAccessRequests` feature gate in `pkg/features/kube_features.go` as Alpha, version 1.39, default false (FR-039; research R-11)
- [X] T007 Define the public v1alpha1 types in `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go`: `WorkloadAccessRequest` spec and status, the `Target` union, `WorkloadAccessPolicy`, `Session`, and the event shape. Follow `contracts/api.md` and the `data-model.md` entities `WorkloadAccessRequest`, `Target`, `Namespace Policy`, `Session` and `Request Event`
- [X] T008 Run `make update` to generate deepcopy, protobuf, openapi, swagger, conversion, defaults, clientset and applyconfigurations for the group into `staging/src/k8s.io/api/workloadaccess/v1alpha1/zz_generated.*` and `staging/src/k8s.io/api/workloadaccess/v1alpha1/generated.pb.go`. Do not hand-edit these files (AGENTS.md)
- [X] T009 Define internal types in `pkg/apis/workloadaccess/types.go`, register them in `pkg/apis/workloadaccess/register.go` and `pkg/apis/workloadaccess/install/install.go`, add conversion in `pkg/apis/workloadaccess/v1alpha1/conversion.go`, and set the default `spec.duration` to `1h` in `pkg/apis/workloadaccess/v1alpha1/defaults.go` (`data-model.md` `WorkloadAccessRequest.spec.duration`)
- [X] T010 Write spec validation in `pkg/apis/workloadaccess/validation/validation.go`. Rules, each citing `data-model.md`: at least one target with exactly one kind (`WorkloadAccessRequest.spec.targets[]`, `Target`); verbs drawn from `exec`, `attach`, `port-forward`, with node targets limited to `exec` and `attach` (`WorkloadAccessRequest.spec.verbs[]`); duration in (0, 8h] (`WorkloadAccessRequest.spec.duration`); non-empty reason (`WorkloadAccessRequest.spec.reason`); severity `sev1` to `sev4` (`WorkloadAccessRequest.spec.severity`); session limit `>= 1` (`WorkloadAccessRequest.spec.sessionLimit`). Each message names the field and the rule
- [X] T011 [P] Add table-driven validation tests in `pkg/apis/workloadaccess/validation/validation_test.go` for every rule in T010, including the node-target verb refusal (FR-023)
- [X] T012 Register the group behind the gate in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go` so it is absent from discovery and returns 404 when the gate is off (contracts/api.md Gate and registration; FR-039)
- [X] T013 Implement the effective-grant function in `pkg/auth/workloadaccess/grant.go`: targets and verbs are the intersection of `status.grant` and `spec`; end is `grant.approvedAt + min(grant.duration, spec.duration)`; active only when phase is Active and now < end (`data-model.md` "Effective grant"; research R-04). The authorizer, session gate and controller all call this one function
- [X] T014 [P] Add unit tests for narrowing, widening and the 8h ceiling in `pkg/auth/workloadaccess/grant_test.go`
- [X] T015 Implement the JIT namespace check in `pkg/auth/workloadaccess/jit.go`: a namespace is JIT only when labelled `workloadaccess.k8s.io/jit=true` (`data-model.md` "JIT Namespace"; FR-040)
- [X] T016 Implement pod-to-target matching in `pkg/auth/workloadaccess/target.go`: pod by name, workload by owner chain (current and future pods), and node by its debug pod named from the request UID (`data-model.md` "Target"; FR-002; edge cases)
- [X] T017 [P] Add tests in `pkg/auth/workloadaccess/target_test.go`: a replacement pod is covered by its workload target; a pod-name target is refused after the pod is gone; a workload with no pods is accepted; a node target maps to its debug pod
- [X] T018 Implement request event recording in `pkg/registry/workloadaccess/request/events.go`: namespaced event objects owned by the request (garbage-collected with it), with types `Filed` through `RecordingFailed` and a field diff for `Updated` (`data-model.md` "Request Event"; FR-015, FR-042; research R-12)
- [X] T019 Implement the request REST storage in `pkg/registry/workloadaccess/request/storage.go` on the generic registry, with the main resource and the `status` subresource, under the etcd prefix for `workloadaccessrequests` (plan.md Storage). Other subresources are added in their story phases
- [X] T020 Add audit annotation keys in `pkg/auth/workloadaccess/audit.go`: `workloadaccess.k8s.io/request`, `/requester`, `/approver` and `/session`, written with `audit.AddAuditAnnotations` (contracts/api.md Audit; FR-043)

**Checkpoint**: `make test WHAT=./pkg/apis/workloadaccess/...` and `make test WHAT=./pkg/auth/workloadaccess/...` pass, and `make verify` shows no generated-file drift. User-story work can now start.

---

## Phase 3: User Story 1 - Engineer gets time-bound shell access to a production pod (Priority: P1) 🎯 MVP

**Goal**: File a request, approve it as a different user, then open a recorded `exec` session with standard client commands

**Independent Test**: In a JIT namespace, an engineer with `view` files an `exec` request for a pod and a different user approves it. `exec` succeeds, `attach` and `port-forward` are refused, the session appears on the request with requester and approver named, and self-approval is rejected.

### Tests for User Story 1

- [X] T021 [P] [US1] Add unit tests in `pkg/registry/workloadaccess/request/approval_test.go`: self-approval is refused with 403 and "approver must differ from requester" (FR-007, SC-005); approving a non-Pending request returns 422; a stale `resourceVersion` returns 409 (research R-03)
- [X] T022 [P] [US1] Add unit tests in `pkg/auth/workloadaccess/authorizer_test.go`: Allow for `create` and `get` on `pods/exec` of a covered pod with an active grant; NoOpinion for `attach` and `port-forward` when not approved; NoOpinion for Secrets and ConfigMaps; never Deny (FR-017, FR-018; research R-05)
- [ ] T023 [P] [US1] Add integration test `test/integration/workloadaccess/exec_flow_test.go` covering the US1 Independent Test end to end, including a request-scoped exec without approval being refused

### Implementation for User Story 1

- [X] T024 [US1] Implement the request strategy in `pkg/registry/workloadaccess/request/strategy.go`: set `spec.requester` (name, UID, groups) from the authenticated user, ignore any client value, and make it immutable (`data-model.md` `WorkloadAccessRequest.spec.requester`; FR-001). Record the `Filed` event on create
- [X] T025 [US1] Implement the Approve path in `pkg/registry/workloadaccess/request/approval.go`: require `approve` on `workloadaccessrequests/approval` in the request namespace (research R-02; FR-006, FR-038); reject a self-approval (FR-007); copy `spec` into `status.grant` with approver name and UID, `approvedAt`, and `approvedGeneration` set to `metadata.generation` (`data-model.md` "Approval change rule"; FR-008); move phase to Active; use a `resourceVersion` compare-and-swap (research R-03)
- [X] T026 [US1] Wire the `.../workloadaccessrequests/{name}/approval` subresource in `pkg/registry/workloadaccess/request/storage.go` (contracts/api.md Approval subresource)
- [X] T027 [US1] Record the `Approved` event and the audit annotations for approval in `pkg/registry/workloadaccess/request/approval.go` (FR-042, FR-043)
- [X] T028 [US1] Implement the JIT authorizer in `pkg/auth/workloadaccess/authorizer.go`: Allow only for `create` or `get` on `pods/exec`, `pods/attach` and `pods/portforward` when the effective grant covers the pod with that verb and the namespace is JIT; NoOpinion otherwise; never Deny (research R-05; FR-017, FR-018, FR-040)
- [X] T029 [US1] Add the JIT authorizer to the authorizer union in `pkg/kubeapiserver/authorizer/config.go`, behind the gate, so standing RBAC decisions are unchanged (FR-041)
- [X] T030 [US1] Implement the session gate in the `Connect` path of `ExecREST`, `AttachREST` and `PortForwardREST` in `pkg/registry/core/pod/rest/subresources.go`. Read the request live from storage, not the watch cache. Refuse on any read or decode error (fail closed; research R-05; plan Constraints). Check phase Active, `now < end`, JIT label and verb coverage. Refusal messages follow `contracts/api.md` "Session refusals"
- [X] T031 [US1] Create the `Session` record and establish the recording for exec in `pkg/registry/core/pod/rest/session_recording.go` before admitting the stream. Record id, request name and UID, requester, approver, verb, target and `startedAt`. On recording failure, refuse with "session recording could not be established; session not started" (`data-model.md` "Session" and "Recording"; FR-027, FR-029)
- [X] T032 [US1] Increment `status.sessionCount` by compare-and-swap in the session gate in `pkg/registry/core/pod/rest/subresources.go`. A session counts from `startedAt` (`data-model.md` `WorkloadAccessRequest.status.sessionCount`; FR-019)
- [X] T033 [US1] Emit `SessionStarted` and `SessionEnded` events and audit annotations for exec sessions in `pkg/registry/core/pod/rest/session_recording.go` (FR-042, FR-043)
- [X] T034 [US1] Add `kubectl access request` and `kubectl access approve` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go`. Pass server error messages through unchanged (contracts/kubectl.md)

**Checkpoint**: The US1 Independent Test passes against a test cluster. The MVP is usable: file, approve, exec.

---

## Phase 4: User Story 2 - Team lead approves, lists and revokes access (Priority: P1)

**Goal**: Team leads list requests in their namespace, deny with a reason, and revoke access so open sessions close within 30 seconds

**Independent Test**: With one pending and one active request in a namespace, the team lead lists both, approves the pending one, revokes the active one, and confirms the open session closes within 30 seconds and no new session is admitted.

### Tests for User Story 2

- [X] T035 [P] [US2] Add unit tests in `pkg/registry/workloadaccess/request/approval_test.go`: deny requires a reason (`data-model.md` `WorkloadAccessRequest.status.denial`); a denied request never grants access; a new request is needed to try again (FR-009; spec A8)
- [ ] T036 [P] [US2] Add integration test `test/integration/workloadaccess/revoke_test.go`: revoke closes an open exec session within 30 seconds and refuses new sessions (SC-004); a team lead with admin in `payments` cannot approve in `checkout` (FR-038); a view-only user cannot approve, update or revoke (FR-037)
- [ ] T037 [P] [US2] Add unit tests in `pkg/registry/core/pod/rest/session_registry_test.go`: revoke closes every stream for the request UID; a dropped watch is caught by the 10-second reconcile; a stream registered while revoke runs is closed (research R-07; edge case "revocation while opening")

### Implementation for User Story 2

- [X] T038 [US2] Implement the Deny path in `pkg/registry/workloadaccess/request/approval.go`: require `approve` in the namespace, require a reason, write `status.denial` (denier name and UID, reason, `deniedAt`), and move phase to Denied. The reason is required (`data-model.md` `WorkloadAccessRequest.status.denial`; state machine; FR-009)
- [X] T039 [US2] Implement revoke through the `status` subresource in `pkg/registry/workloadaccess/request/status_strategy.go` and `pkg/registry/workloadaccess/request/storage.go`. Only a holder of `approve` in the namespace may move Active to Revoked (FR-038, FR-016)
- [X] T040 [US2] Implement the stream registry in `pkg/registry/core/pod/rest/session_registry.go`, keyed by request UID. Register each stream before the state check. Drive it by a watch on the request and reconcile every 10 seconds against the live object. On Revoked, Done or Expired, close every stream and record `SessionEnded` with `endReason` `Revoked` (`data-model.md` `Session.endReason`; research R-07; FR-020; SC-004)
- [X] T041 [US2] Register admitted streams and deregister them on close in the `Connect` path of `pkg/registry/core/pod/rest/subresources.go`
- [X] T042 [US2] Implement the lifecycle controller in `pkg/controller/workloadaccess/controller.go`: lapse Pending requests with no decision after 24 hours (FR-010; spec A7); move Active requests past their end to Expired for display and events (FR-022; research R-08); for `sev1` requests pending 10 minutes, set `status.escalatedAt` and record `Escalated`, without approving (FR-045; spec A1)
- [X] T043 [US2] Register the lifecycle controller behind the gate in `cmd/kube-controller-manager/app/` (plan.md Project Structure)
- [X] T044 [US2] Add `kubectl access list`, `kubectl access deny` and `kubectl access revoke` in `staging/src/k8s.io/kubectl/pkg/cmd/access/list.go`, `deny.go` and `revoke.go` (contracts/kubectl.md; FR-037, FR-038)

**Checkpoint**: The US2 Independent Test passes. Revocation closes open sessions within the 30-second budget.

---

## Phase 5: User Story 8 - Namespace opts in without changing other namespaces (Priority: P1)

**Goal**: Show that the gate and the JIT label change nothing outside JIT namespaces, and that removing the label stops grants at once

**Independent Test**: In a cluster with the gate on, compare access results for an existing user in a non-JIT namespace and a JIT namespace before and after labelling. Non-JIT results match the gate-off cluster.

### Tests for User Story 8

- [ ] T045 [P] [US8] Add integration test `test/integration/workloadaccess/feature_gate_test.go`: with the gate off, the group is absent from discovery and requests return 404; the request type is unavailable (US8-1; FR-039)
- [ ] T046 [P] [US8] Add integration test `test/integration/workloadaccess/non_jit_test.go`: for a user with standing `exec`, access in a non-JIT namespace is identical with the gate on and off (SC-007; US8-2; FR-040)
- [ ] T047 [P] [US8] Add integration test `test/integration/workloadaccess/scope_test.go`: an active request cannot read or modify Secrets, ConfigMaps or other pods; removing the JIT label stops grants at once (FR-018, FR-040; spec A10; US8-3)

### Implementation for User Story 8

- [X] T048 [US8] Check the JIT label on every session decision in `pkg/registry/core/pod/rest/subresources.go`. Refuse with "namespace NS is no longer labelled for just-in-time access" when it is missing (spec A10; `data-model.md` "JIT Namespace")

**Checkpoint**: All US8 tests pass. The feature changes no access decision outside JIT namespaces.

---

## Phase 6: User Story 3 - Requester widens or narrows an active request during an incident (Priority: P2)

**Goal**: Narrowing applies at once. Widening or extending needs a different approver. Open sessions are never interrupted.

**Independent Test**: With an active request on one pod, the requester adds a workload target and extends the duration by one hour. The new target is refused until a different user approves. Then it is usable and the new end time applies. An open session keeps running throughout.

### Tests for User Story 3

- [X] T049 [P] [US3] Add unit tests in `pkg/registry/workloadaccess/request/diff_test.go`: field-level diff for targets, verbs, duration and session limit, with `path`, `old` and `new` (FR-015)
- [ ] T050 [P] [US3] Add integration test `test/integration/workloadaccess/update_test.go`: narrowing applies at once; an added target is not usable until a different user approves; an open session survives every update; a total duration over 8 hours is refused; done closes sessions within 30 seconds (FR-011 to FR-014, FR-016; US3-1 to US3-5)

### Implementation for User Story 3

- [X] T051 [US3] Classify updates in `pkg/registry/workloadaccess/request/strategy.go` `PrepareForUpdate`: narrowing takes effect at once; widening leaves phase Active and the grant unchanged until approval. Enforce total duration of at most 8 hours from approval (FR-011 to FR-013; `data-model.md` `WorkloadAccessRequest.spec.duration`; `data-model.md` "Approval change rule")
- [X] T052 [US3] Implement the field diff in `pkg/registry/workloadaccess/request/diff.go` and emit an `Updated` event with it from the update path in `pkg/registry/workloadaccess/request/strategy.go` (FR-015, FR-042)
- [X] T053 [US3] Approve a pending change in `pkg/registry/workloadaccess/request/approval.go`: copy `spec` into `status.grant` and set `approvedGeneration`. Return 422 when there is no pending change. The approver sees the diff (FR-012, FR-015; contracts/api.md)
- [X] T054 [US3] Implement Done in `pkg/registry/workloadaccess/request/status_strategy.go`: the requester moves Active to Done, which revokes the request and triggers stream closure through the registry (FR-016, FR-020)
- [X] T055 [US3] Add `kubectl access update` and `kubectl access done` in `staging/src/k8s.io/kubectl/pkg/cmd/access/update.go` and `done.go`. `approve` shows the field diff before approving (contracts/kubectl.md; FR-011, FR-015, FR-016)

**Checkpoint**: The US3 Independent Test passes.

---

## Phase 7: User Story 4 - Compliance requires one approval for one recorded session (Priority: P2)

**Goal**: A namespace policy can require a session limit, cap duration, restrict verbs and node targets. Requests that break it are refused with the rule named.

**Independent Test**: In a namespace whose policy requires a session limit of 1, a request without a limit is refused, a request with a limit of 1 is accepted, one session opens, and a second is refused.

### Tests for User Story 4

- [X] T056 [P] [US4] Add unit tests in `pkg/registry/workloadaccess/policy/evaluate_test.go`: each refusal names its rule. Covers `requireSessionLimit`, `maxDuration` (message states the maximum), `allowedVerbs` and `allowNodeTargets` (FR-035, FR-036, SC-009)
- [ ] T057 [P] [US4] Add integration test `test/integration/workloadaccess/policy_test.go`: US4 scenarios 1 to 3, and a session limit of 1 admits one session and refuses the second (FR-019)

### Implementation for User Story 4

- [X] T058 [US4] Implement the `WorkloadAccessPolicy` storage in `pkg/registry/workloadaccess/policy/storage.go` and `pkg/registry/workloadaccess/policy/strategy.go`. Name is `default`; writes need `update` on `workloadaccesspolicies` in the namespace (contracts/api.md Namespace policy; FR-035)
- [X] T059 [US4] Implement policy evaluation in `pkg/registry/workloadaccess/policy/evaluate.go`, refusing with the named rule: `data-model.md` `Namespace Policy.requireSessionLimit`, `Namespace Policy.maxDuration` (at most 8h), `Namespace Policy.allowedVerbs`, `Namespace Policy.allowNodeTargets` (FR-036)
- [X] T060 [US4] Run policy evaluation on create and update in `pkg/registry/workloadaccess/request/strategy.go` (FR-036)
- [X] T061 [US4] Enforce the session limit in the session gate in `pkg/registry/core/pod/rest/subresources.go`: refuse with "session limit N reached for request NS/NAME" when `status.sessionCount` reaches `data-model.md` `WorkloadAccessRequest.spec.sessionLimit`. An open session is not counted as ended (FR-019; edge case)
- [X] T062 [US4] Add `--session-limit` to `kubectl access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` (contracts/kubectl.md)

**Checkpoint**: The US4 Independent Test passes.

---

## Phase 8: User Story 5 - Engineer debugs a node their workloads run on (Priority: P2)

**Goal**: Node access is approvable by a namespace approver only when a pod from the namespace runs on the node. Otherwise only a cluster operator can approve it. Approval yields a node debug environment that is removed when the request ends.

**Independent Test**: Create a node target for a node that runs a pod from the requesting namespace, approve it as a namespace approver, and open an exec session into the debug environment. Repeat with a node that has no such pod and confirm a namespace approver is refused.

### Tests for User Story 5

- [X] T063 [P] [US5] Add unit tests in `pkg/registry/workloadaccess/request/node_approval_test.go`: a namespace approver is allowed when the node runs a pod from the namespace; refused otherwise, with a message naming the cluster operator path; a cluster-scoped approver is allowed (FR-024; spec A15)
- [ ] T064 [P] [US5] Add integration test `test/integration/workloadaccess/node_test.go`: a node target with `exec` and `port-forward` is refused at filing (FR-023); the node approval rule holds; the debug pod exists in `workloadaccess-system` while active and is removed on revoke and on expiry (FR-025, FR-026; US5-1 to US5-4)

### Implementation for User Story 5

- [X] T065 [US5] Implement the node approval rule in `pkg/registry/workloadaccess/request/approval.go`: at approval time, check the pod informer index on `spec.nodeName` for pods in the request namespace. A namespace approver may approve only when at least one exists. Otherwise require a cluster-scoped `approve` on `workloadaccessrequests/approval` (research R-09; FR-024; spec A6)
- [ ] T066 [US5] Record the node-rule decision on the request (node name, matching pod count, approver) in `pkg/registry/workloadaccess/request/approval.go` so it is visible in the request history (FR-024)
- [X] T067 [US5] Implement the node debug pod controller in `pkg/controller/workloadaccess/nodedebug.go`. Create one pod per approved node request in `workloadaccess-system`, scheduled to `nodeName`, with the host access of the `sysadmin` profile in `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go`. Name it from the request UID and add a finalizer. Delete it on any request end (`data-model.md` "Node Debug Environment"; FR-025, FR-026)
- [ ] T068 [US5] Map the node target to its debug pod in `pkg/auth/workloadaccess/target.go` so exec and attach reach only that pod, and only under its request (`data-model.md` `Target` node; FR-025)
- [ ] T069 [US5] Configure the Pod Security exemption for `workloadaccess-system` in the admission configuration `test/integration/workloadaccess/admission_config.yaml` used by the integration harness, and keep the requester namespace at the restricted level (research R-09; spec A17)

**Checkpoint**: The US5 Independent Test passes.

---

## Phase 9: User Story 6 - Stakeholder replays an incident session for review (Priority: P2)

**Goal**: Every session is recorded for exec, attach and port-forward. Users with read access list and replay recordings with original timing.

**Independent Test**: After a session is recorded, a view-only user lists the request's sessions and replays one with original timing. A user without read access is refused.

### Tests for User Story 6

- [ ] T070 [P] [US6] Add unit tests in `pkg/registry/workloadaccess/recording/chunks_test.go`: chunks are ordered and at most 256 KiB, offsets are in milliseconds from `startedAt`, and reaching the 64 MiB cap ends the session with `RecordingCapExceeded` (`data-model.md` `Recording.chunks[]`, `Recording.bytes`; research R-06)
- [ ] T071 [P] [US6] Add integration test `test/integration/workloadaccess/replay_test.go`: a view-only user lists sessions and replays with original timing; a user without read access is refused; attach and port-forward are recorded per FR-028; a mid-session recording failure ends the session and logs `RecordingFailed` (FR-029, FR-030)

### Implementation for User Story 6

- [ ] T072 [US6] Implement chunked recording storage in `pkg/registry/workloadaccess/recording/storage.go` under a dedicated etcd prefix, owned by the request. Each chunk is at most 256 KiB with a millisecond offset. `completedAt` is set at session end (`data-model.md` `Recording.chunks[]`; research R-06; FR-031)
- [ ] T073 [US6] Extend recording in `pkg/registry/core/pod/rest/session_recording.go` to attach stdin, stdout and stderr, and to port-forward open and close, port and byte counts (FR-028)
- [ ] T074 [US6] Handle mid-session recording failure in `pkg/registry/core/pod/rest/session_recording.go`: end the session with `endReason` `RecordingFailed` or `RecordingCapExceeded` (`data-model.md` `Session.endReason`, `Recording.bytes`), set `status.recordingError`, and emit `RecordingFailed` (FR-029)
- [ ] T075 [US6] Implement the sessions list and recording read subresources in `pkg/registry/workloadaccess/request/sessions.go`, authorized by `get` on the request (contracts/api.md; FR-030)
- [X] T076 [US6] Implement recording retention in `pkg/controller/workloadaccess/retention.go`: remove recordings 30 days after the request ends by default. Expose the period as a flag in `cmd/kube-controller-manager/app/` (FR-031)
- [ ] T077 [US6] Add `kubectl access sessions` and `kubectl access replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/sessions.go` and `replay.go`. Replay uses original timing and does not require a TTY (contracts/kubectl.md; SC-006)

**Checkpoint**: The US6 Independent Test passes.

---

## Phase 10: User Story 7 - Web console opens a terminal for an engineer (Priority: P2)

**Goal**: A requester obtains a credential bound to an active request. The credential is limited by the request's current state and is never reissued on update.

**Independent Test**: With an active request, the requester obtains a credential and uses it from a separate client to exec into a covered pod (succeeds) and an uncovered pod (refused). After revoke, the covered pod is refused even though the credential has not expired.

### Tests for User Story 7

- [ ] T078 [P] [US7] Add integration test `test/integration/workloadaccess/credential_test.go`: the credential identifies requester and request; it is refused for pending and denied requests; after revoke it is refused although unexpired; it is not reissued on update (US7-1 to US7-5; FR-032 to FR-034; SC-008)
- [ ] T079 [P] [US7] Add unit tests in `pkg/registry/workloadaccess/request/credentials_test.go`: expiry is the lesser of token TTL and `approvedAt + 8h` (`data-model.md` "Request Credential" Expiry; FR-034)

### Implementation for User Story 7

- [ ] T080 [US7] Implement the credentials subresource in `pkg/registry/workloadaccess/request/credentials.go`: `create` on `workloadaccessrequests/credentials`, requester only (403), active requests only (409) (contracts/api.md Credentials subresource; FR-032)
- [ ] T081 [US7] Mint the token in `pkg/registry/workloadaccess/request/credentials.go` with `extra` claims naming the request and its UID, with expiry as in T079 and no reissue on update (`data-model.md` "Request Credential" Subject, Extra claim and Expiry; research R-10; FR-033, FR-034)
- [ ] T082 [US7] Read the request identity from `UserInfo.Extra` in the session gate in `pkg/registry/core/pod/rest/subresources.go`, and check current request state for every session, not only at expiry (`data-model.md` "Request Credential"; FR-021; spec A3)
- [ ] T083 [US7] Add `kubectl access credential` in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go` (contracts/kubectl.md; FR-032)

**Checkpoint**: The US7 Independent Test passes.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Notifications, metrics, audit verification, migration guide, end-to-end validation

- [ ] T084 [P] Implement the notification sender in `pkg/controller/workloadaccess/notify.go`: POST JSON events to the endpoint from the `--workload-access-notification-config` flag on kube-controller-manager. At least once delivery, 5 attempts with exponential backoff, then a `NotificationFailed` event. Optional, so nothing is sent when unset (contracts/notifications.md; FR-044)
- [ ] T085 [P] Add component-base metrics in `pkg/auth/workloadaccess/metrics.go` and `pkg/controller/workloadaccess/metrics.go`: `workload_access_requests_total{result}`, `workload_access_approval_latency_seconds`, `workload_access_active_sessions`, `workload_access_recording_bytes_total` (research R-12; FR-046)
- [ ] T086 Add the audit contract test in `test/integration/workloadaccess/audit_test.go`: annotation keys appear on approval, update, revoke and session start and end, and the session start links to the request and its approver (contracts/api.md Audit; FR-043)
- [ ] T087 [P] Write the migration guide for removing standing access from JIT namespaces in `specs/001-jit-workload-access/migration-guide.md`. Cover the node debug exemption and the approval rules (FR-041; spec A9)
- [ ] T088 [P] Add e2e tests in `test/e2e/auth/workloadaccess_flow_test.go`, gated by the feature gate, covering file, approve, exec, revoke, replay and node debug (plan.md Testing; quickstart.md)
- [ ] T089 Run `make update`, then `make verify` across `staging/src/k8s.io/api/workloadaccess/`, `pkg/` and `test/` for the new packages. Confirm no generated-file drift and the license header on every new `.go` file (AGENTS.md)
- [ ] T090 Run the steps in `specs/001-jit-workload-access/quickstart.md` against a test cluster built with the gate on, and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational. Priority order: US1, US2, US8 (all P1), then US3 to US7 (all P2)
- **Polish (Phase N)**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Provides the approval path, JIT authorizer and exec session gate that other stories extend
- **US2 (P1)**: Depends on US1 (approval and session gate). Adds deny, revoke, the stream registry and the lifecycle controller
- **US8 (P1)**: Depends on US1 and US2. Verifies that nothing changes outside JIT namespaces and adds the per-decision label check
- **US3 (P2)**: Depends on US1 and US2 (the stream registry closes sessions on Done)
- **US4 (P2)**: Depends on US1 (session counter). Independent of US3
- **US5 (P2)**: Depends on US1 and US2 (approval and revocation). Independent of US3, US4
- **US6 (P2)**: Depends on US1 (exec recording). Independent of US3 to US5
- **US7 (P2)**: Depends on US1 and US2 (session gate and revocation). Independent of US3 to US6

### Within Each User Story

- Tests may be written first and should fail before implementation
- Storage and strategy before approval and subresources
- Subresources before session gate changes
- Session gate before kubectl commands

### Parallel Opportunities

- Setup tasks T002 to T005 touch different files and run in parallel
- Within each story, test tasks marked [P] run in parallel
- After Foundational, US4, US5, US6 and US7 can proceed in parallel if staffed, since they touch different files apart from `subresources.go` and `strategy.go`, which need serial merges

---

## Parallel Example: User Story 1

```bash
# Tests for US1, together:
Task: "Unit tests for approval rules in pkg/registry/workloadaccess/request/approval_test.go"
Task: "Unit tests for the JIT authorizer in pkg/auth/workloadaccess/authorizer_test.go"
Task: "Integration test in test/integration/workloadaccess/exec_flow_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the US1 Independent Test
5. Stack the remaining slices in the plan.md delivery order

### Incremental Delivery

1. Setup and Foundational give a gate-off build with no behaviour change
2. US1 adds file, approve and exec (MVP)
3. US2 adds deny, revoke and the 30-second closure
4. US8 proves non-JIT namespaces are unchanged before anything wider ships
5. US3 to US7 each add a story, each validated on its own

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- [Story] labels map each task to its spec.md user story for traceability
- Every constrained field in `data-model.md` is cited by `Entity.field` in at least one implementing task: T010 (spec targets, verbs, duration, reason, severity, sessionLimit), T024 (spec.requester), T038 (status.denial), T040 (Session.endReason), T051 (spec.duration), T059 (Namespace Policy fields), T061 (spec.sessionLimit), T068 (Target node), T072 and T074 (Recording chunks and bytes), T081 (Request Credential expiry)
- Generated files come only from `make update`. Never hand-edit `zz_generated.*` or `generated.pb.go`
- A6 requires a security review of the node path before Beta. This is not a task in Alpha

### Decisions made without a reviewer

- **Tests included.** plan.md Testing and the spec's Independent Test sections require them
- **Priority order.** US1, US2 and US8 come first as P1. US8's gate and label checks are a precondition for every story, so their implementation sits in Foundational and T048 plus the verification tests sit in US8's phase
- **Lifecycle controller in US2.** Lapse, expiry and escalation (FR-010, FR-022, FR-045) are timed state that sits next to revocation closure, so they are placed with US2
- **Recording split.** Exec recording is in US1 because FR-029 refuses a session that cannot be recorded. Attach, port-forward and replay are in US6
- **kubectl split.** Each command ships with the story that needs it
- **Migration guide location.** `specs/001-jit-workload-access/migration-guide.md`, next to the other feature documents
- **PSA exemption file.** Not pinned in the plan. T069 picks it when the harness is written, per research R-09's open item
- **Status at the end of this run.** The 58 tasks marked [X] have their code in the tree, and their unit tests pass with `go test`. The 32 open tasks are: the integration and e2e tests (T023, T036, T045 to T047, T050, T057, T064, T071, T078, T086, T088), the revoke stream-registry unit tests (T037), the recording chunk tests (T070) and credential tests (T079), node-rule history (T066), node-to-pod mapping in the authorizer (T068), the PSA exemption (T069), stdio recording and its tee (T072 to T074), the sessions and recording read subresources (T075), credentials and token minting (T080 to T082), the replay and credential kubectl commands (T077, T083), at-least-once notification delivery (T084), apiserver metrics (T085), the migration guide (T087), `make verify` (T089) and the quickstart run (T090)
- **Controller RBAC added.** `system:controller:workloadaccess-controller` is in the bootstrap policy so the KCM controller is not 403 at startup. Its fixtures were regenerated with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`
- **Conversion is generated.** `pkg/apis/workloadaccess/v1alpha1` has no hand-written `conversion.go` because the fields map one to one. Defaults stay hand-written in `defaults.go`
- **Session and recording reads are top-level resources.** The contract names subresources. Top-level read-only resources were simpler to register in the Alpha slice. Moving them to subresources is an API change to make before Alpha ships
- **Identity from the request context.** The session gate reads the caller from the request context, not from `UserInfo.Extra`. This matches the authorizer and keeps one identity path
- **Recording starts with a handshake chunk.** Each session writes a handshake chunk before it is admitted, so an unrecordable session is refused (FR-029). The stdio tee that writes the rest is still open
- **Notification delivery is best effort across restarts.** Events from a window where the controller was down are not replayed, which is a gap against the at-least-once requirement. It is recorded here so it is not forgotten
