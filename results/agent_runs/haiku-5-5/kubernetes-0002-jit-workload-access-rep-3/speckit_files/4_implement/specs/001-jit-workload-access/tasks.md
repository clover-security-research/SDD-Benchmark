# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and quickstart.md define unit, integration and e2e checks, and AGENTS.md asks for relevant tests. Tests cover the security decisions only, not coverage padding. Within each story, test tasks come before the implementation tasks they check.

**Organization**: Tasks are grouped by user story (spec.md, priorities P1 to P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task serves (US1 to US7). Setup, Foundational and Polish tasks have no story label
- Field citations use the form `(data-model.md, Entity.field)`

## Path Conventions

Kubernetes in-tree layout, per plan.md "Source Code":

- Public API: `staging/src/k8s.io/api/access/v1alpha1/`
- Internal API: `pkg/apis/access/`
- Registry: `pkg/registry/access/`, `pkg/registry/core/pod/rest/`
- Shared runtime: `pkg/workloadaccess/`
- Controller: `pkg/controller/workloadaccess/`, `cmd/kube-controller-manager/app/workloadaccess.go`
- kubectl: `staging/src/k8s.io/kubectl/pkg/cmd/access/`
- Tests: `test/integration/workloadaccess/`, `test/e2e/workloadaccess/`

Every new `.go` file starts with the license header from `hack/boilerplate/boilerplate.go.txt`. Never hand-edit `zz_generated.*` or `generated.pb.go`; run `make update`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package skeletons the rest of the feature builds on.

- [X] T001 Create the public group skeleton `staging/src/k8s.io/api/access/v1alpha1/doc.go` and `staging/src/k8s.io/api/access/v1alpha1/register.go` registering `access.k8s.io/v1alpha1`, following `staging/src/k8s.io/api/storagemigration/`
- [X] T002 [P] Create the internal group skeleton `pkg/apis/access/register.go` and `pkg/apis/access/install/install.go`, following `pkg/apis/storagemigration/`
- [X] T003 [P] Create `pkg/workloadaccess/identity/identity.go` with the controller identity constant `system:serviceaccount:kube-system:workloadaccess-controller`, the only identity the PSA exemption names (FR-030)
- [X] T004 [P] Create `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` as the command root, registered only when `KUBECTL_WORKLOAD_ACCESS=1` (plan A-8, research R-10)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, validation, shared decision and admission logic, and storage scaffolding. All user stories depend on this phase.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Add the `WorkloadAccessRequests` feature gate (Alpha, v1.39, default false) in `pkg/features/kube_features.go` (FR-043)
- [X] T006 Define the public v1alpha1 types in `staging/src/k8s.io/api/access/v1alpha1/types.go`: WorkloadAccessRequest, WorkloadAccessSession, WorkloadAccessGrant, WorkloadAccessPolicy, the Target variants (pod, workload, node) and their list types, with the field names in `specs/001-jit-workload-access/data-model.md`
- [X] T007 Define the internal types in `pkg/apis/access/types.go`, and conversion and defaulting in `pkg/apis/access/v1alpha1/conversion.go` and `pkg/apis/access/v1alpha1/defaults.go`. Default the request duration to 3600 seconds (data-model.md, `WorkloadAccessRequest.spec.durationSeconds`)
- [X] T008 Run `make update` to generate `staging/src/k8s.io/api/access/v1alpha1/zz_generated.*`, `staging/src/k8s.io/api/access/v1alpha1/generated.pb.go`, openapi and API docs for the access group. Depends on T006 and T007
- [X] T009 Implement schema-level validation in `pkg/apis/access/validation/validation.go`:
  - Exactly one Target variant per target (data-model.md, `Target.pod.name`, `Target.workload.kind`, `Target.workload.name`, `Target.node.name`)
  - `spec.targets[]` size and uniqueness (data-model.md, `WorkloadAccessRequest.spec.targets[]`)
  - `spec.verbs[]` enum and uniqueness, with node targets limited to `exec` and `attach` (data-model.md, `WorkloadAccessRequest.spec.verbs[]`)
  - `spec.durationSeconds`, `spec.reason`, `spec.incidentRef`, `spec.severity`, `spec.maxSessions` (data-model.md, each `WorkloadAccessRequest.spec.<field>`)
  - Policy name and bounds (data-model.md, `WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedVerbs[]`)
- [X] T010 Unit tests for schema validation in `pkg/apis/access/validation/validation_test.go`, covering duration bounds, target variant exclusivity, port-forward on a node target, and the policy name rule. Depends on T009
- [X] T011 Register the access group in `cmd/kube-apiserver/app/` behind the `WorkloadAccessRequests` gate and `--runtime-config=access.k8s.io/v1alpha1`, using `pkg/apis/access/install/install.go` (contracts/workloadaccess-api.md §1)
- [X] T012 Implement the requester-setting strategy in `pkg/registry/access/workloadaccessrequest/strategy.go`: the apiserver sets `spec.requester` from the authenticated caller on create, ignores any client value, and rejects later changes (data-model.md, `WorkloadAccessRequest.spec.requester`; FR-002). Clients cannot write `status` (data-model.md, `WorkloadAccessRequest.status.phase`)
- [X] T013 Implement the request storage in `pkg/registry/access/workloadaccessrequest/storage.go`, with subresources `approve`, `deny`, `revoke`, `complete` and `grants`, plus `status`. Depends on T012
- [X] T014 [P] Implement read-only storage for sessions in `pkg/registry/access/workloadaccesssession/storage.go`, with no user create, update or delete (contracts/workloadaccess-api.md §1)
- [X] T015 [P] Implement storage for grants in `pkg/registry/access/workloadaccessgrant/storage.go`, with list limited to the caller's own grants (contracts/workloadaccess-api.md §1)
- [X] T016 [P] Implement storage for policies in `pkg/registry/access/workloadaccesspolicy/storage.go`, with the name fixed to `default` (research R-9)
- [X] T017 [P] Implement the internal recording-chunk storage in `pkg/registry/access/workloadaccessrecordingchunk/storage.go`. It is not served publicly, and each chunk has an owner reference to its request so deletion cascades (data-model.md, `WorkloadAccessRecordingChunk.metadata.ownerReferences`; FR-035)
- [X] T018 [P] Implement the request state guard in `pkg/registry/access/workloadaccessrequest/transitions.go`. Denied, Revoked, Completed and Expired are terminal and never reactivate (data-model.md, `WorkloadAccessRequest.status.phase`; FR-047)
- [X] T019 [P] Implement the decision core in `pkg/workloadaccess/decision/decision.go`. Given the caller, verb, target pod (owner chain and nodeName) and namespace label `access.k8s.io/just-in-time`, it returns the admitting request or the named refusal from contracts/workloadaccess-api.md §3.3. Uses `WorkloadAccessRequest.status.phase` and `WorkloadAccessRequest.status.expiresAt` (data-model.md). Refusal messages are fixed strings, not built from the caller's input
- [X] T020 [P] Implement session admission in `pkg/workloadaccess/admit/admit.go`: compare-and-swap on `status.sessionsAdmitted` using resourceVersion, bounded retries, and session creation only after the swap succeeds (research R-3; data-model.md, `WorkloadAccessRequest.status.sessionsAdmitted`)
- [X] T021 [P] Implement the recorder chunker and writer in `pkg/workloadaccess/recording/chunker.go` and `pkg/workloadaccess/recording/writer.go`: chunks up to 256 KiB, flushed when full or after 1 second, with a bounded queue that applies back-pressure and never drops data (research R-4). Each chunk carries a contiguous `seq`, `offsetMillis`, `channel` and `data` (data-model.md, `WorkloadAccessRecordingChunk.spec.seq`, `WorkloadAccessRecordingChunk.spec.offsetMillis`, `WorkloadAccessRecordingChunk.spec.channel`, `WorkloadAccessRecordingChunk.spec.data`)
- [X] T022 [P] Implement the open-stream registry in `pkg/workloadaccess/streams/registry.go`, which tracks open streams per request and closes all streams for a request when its state changes (FR-022)
- [X] T023 Create the controller skeleton in `pkg/controller/workloadaccess/controller.go` with informers on requests, sessions and policies, and register it in `cmd/kube-controller-manager/app/workloadaccess.go` following `cmd/kube-controller-manager/app/lifecycle.go`. Gated by the feature gate. Depends on T005

**Checkpoint**: Types, validation, decision and admission core and storage are in place. User stories can start.

---

## Phase 3: User Story 1 - Engineer gets approved pod shell access during an incident (Priority: P1) 🎯 MVP

**Goal**: In a JIT namespace, an engineer with `view` and the requester role files an exec request for one pod, a different user approves it, the engineer opens a recorded shell, and access ends at expiry.

**Independent Test**: In a namespace labelled `access.k8s.io/just-in-time: "true"`, with the engineer holding only `view` and the requester role, file a request for one pod, approve it as a different user, and open one exec session. Verify the session succeeds, a recording exists, and both requester and approver are on the request. Let the request expire and verify the next exec is refused.

### Tests for User Story 1 (write first, ensure they fail before implementation)

- [X] T024 [P] [US1] Unit tests in `pkg/workloadaccess/decision/decision_test.go` for a named pod match, a deleted named pod granting nothing new, refusals that name the missing target or verb, and an expired request refused with the expiry message
- [X] T025 [P] [US1] Integration test `test/integration/workloadaccess/exec_flow_test.go`: an engineer with no standing exec files a request (pending, exec refused), a different user approves it, exec is admitted and recorded, the session shows requester and approver, and after expiry the next exec is refused
- [X] T026 [P] [US1] Regression test in `pkg/registry/core/pod/rest/subresources_test.go`: with the gate off, or the namespace unlabelled, exec, attach and port-forward behave exactly as before, with no request lookup (FR-043, FR-044)

### Implementation for User Story 1

- [X] T027 [US1] Implement create-time checks in `pkg/registry/access/workloadaccessrequest/create.go`: refuse filing in a namespace without the JIT label with the exact 403 message in contracts/workloadaccess-api.md §1.1, set phase `Pending`, apply the duration default, and require a reason (data-model.md, `WorkloadAccessRequest.spec.reason`; FR-001, FR-006). Depends on T013, T018
- [X] T028 [US1] Implement the approve subresource in `pkg/registry/access/workloadaccessrequest/approve.go`: refuse self-approval using `spec.requester.uid` (FR-009), require `approve` RBAC in the request's namespace (FR-008), move `Pending` to `Active`, and set `status.approval`, `status.approvedAt` and `status.expiresAt` = approvedAt + `spec.durationSeconds` (data-model.md, `WorkloadAccessRequest.status.approval`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.expiresAt`). Non-pending requests get 409 (contracts §1.2). Depends on T013, T018
- [X] T029 [P] [US1] Add the `workloadaccess-requester` ClusterRole in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: create, get, list, watch, update and patch on requests, and create on grants, with no approval rights (FR-045, contracts §7)
- [X] T030 [US1] Add JIT admission to the pod subresources in `pkg/registry/core/pod/rest/subresources.go`, in `ExecREST.Connect`, `AttachREST.Connect` and the port-forward `Connect`. When the gate is on and the namespace is labelled, call the decision core (T019) and session admission (T020) before proxying. Refusals return 403 with the named reason. Other paths are unchanged (FR-019, FR-020, FR-043). Depends on T019, T020
- [X] T031 [US1] Wrap admitted exec and attach streams with the recorder in `pkg/registry/core/pod/rest/subresources.go` and `pkg/workloadaccess/recording/stream.go`. Tap stdin, stdout and stderr by the v4/v5 channel byte with timestamps. Start the recorder before the stream is admitted, and refuse the session if it cannot start (FR-032, FR-033, research R-2). Depends on T021, T030
- [X] T032 [US1] Manage session lifecycle in `pkg/workloadaccess/admit/admit.go`: create the WorkloadAccessSession with `spec.requestName`, `spec.verb`, `spec.target`, `status.requester`, `status.approver` and `status.startedAt`, then set `status.endedAt` and phase `Closed` when the stream ends (data-model.md, `WorkloadAccessSession.spec.verb`, `WorkloadAccessSession.spec.target`, `WorkloadAccessSession.status.requester`, `WorkloadAccessSession.status.approver`, `WorkloadAccessSession.status.phase`; FR-031). Depends on T020
- [X] T033 [US1] Add audit annotations `access.k8s.io/request`, `access.k8s.io/approver`, `access.k8s.io/session`, `access.k8s.io/requester`, `access.k8s.io/verb` and `access.k8s.io/event` (`session.start`, `session.end`, `session.refused`) via `AddAuditAnnotation` in `staging/src/k8s.io/apiserver/pkg/audit/context.go`, from `pkg/registry/core/pod/rest/subresources.go` (contracts/notification-events.md §3; FR-036). Depends on T030
- [X] T034 [US1] Implement expiry in `pkg/controller/workloadaccess/expiry.go`: move `Active` to `Expired` when now is at or past `status.expiresAt` (data-model.md, `WorkloadAccessRequest.status.expiresAt`; FR-048). Depends on T023
- [X] T035 [US1] Emit Kubernetes Events for WorkloadAccessRequested, WorkloadAccessApproved and WorkloadAccessExpired in `pkg/controller/workloadaccess/events.go` (contracts/notification-events.md §1; FR-025). Depends on T023
- [X] T036 [US1] Add `kubectl access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` (flags `--namespace`, `--pod`, `--verb`, `--duration`, `--reason`, `--incident-ref`, `--severity`, `--node`) and `kubectl access approve` in `staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go`. Depends on T004

**Checkpoint**: US1 works end to end. An engineer can file, get approved, open a recorded exec, and be refused after expiry.

---

## Phase 4: User Story 2 - Team lead approves, denies and revokes within their own namespace (Priority: P1)

**Goal**: A team lead with admin in their namespace approves, denies and revokes requests there, and has no rights elsewhere. Revocation closes open sessions within 30 seconds.

**Independent Test**: With two team namespaces, a team lead in one approves a request there and cannot approve, list or revoke requests in the other. Revoke an open session and confirm it closes within 30 seconds.

### Tests for User Story 2 (write first, ensure they fail before implementation)

- [X] T037 [P] [US2] Integration test `test/integration/workloadaccess/approval_rbac_test.go`: approval works in the request's namespace, is refused in another namespace, and a requester cannot approve their own request regardless of roles (FR-008, FR-009; contracts §1.2)
- [X] T038 [P] [US2] Integration test `test/integration/workloadaccess/revoke_test.go`: revocation stops new sessions at once, closes open sessions within 30 seconds, refuses a session still being established, and refuses approval of an expired or withdrawn request without reactivating it (FR-022, FR-047; spec edge cases)
- [X] T039 [P] [US2] Unit tests in `pkg/registry/access/workloadaccessrequest/deny_test.go` for denial requiring a reason, self-denial being refused, and the denial record (FR-011)

### Implementation for User Story 2

- [X] T040 [US2] Implement the deny subresource in `pkg/registry/access/workloadaccessrequest/deny.go`: require a non-empty reason, refuse self-denial, move `Pending` to `Denied`, and record `status.denial` with the denier, time and reason (data-model.md, `WorkloadAccessRequest.status.denial`; FR-011)
- [X] T041 [US2] Implement the revoke subresource in `pkg/registry/access/workloadaccessrequest/revoke.go`: require `approve` in the namespace, move `Active` to `Revoked`, record `status.revocation`, and close the request's streams through the registry (data-model.md, `WorkloadAccessRequest.status.revocation`; FR-022). Depends on T022
- [X] T042 [US2] Implement the complete subresource in `pkg/registry/access/workloadaccessrequest/complete.go`: requester only, moves `Active` to `Completed` immediately, records `status.completedAt`, and closes streams (data-model.md, `WorkloadAccessRequest.status.completedAt`; FR-018)
- [X] T043 [US2] Refuse approval of an expired or withdrawn request in `pkg/registry/access/workloadaccessrequest/approve.go` with 409 and leave the phase unchanged, so the request is never reactivated (spec edge case; FR-047). Depends on T028
- [X] T044 [US2] Make revocation close streams within 30 seconds in `pkg/workloadaccess/streams/registry.go` and `pkg/registry/core/pod/rest/subresources.go`. Refuse a session that is not fully established at revocation time, and close an established one. Depends on T022, T030
- [X] T045 [US2] Add aggregated admin rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `update` on the `approve`, `deny` and `revoke` subresources, aggregated to `admin` using the pattern at line 391 (FR-046, contracts §7)
- [X] T046 [US2] Emit WorkloadAccessDenied and WorkloadAccessRevoked as Warning events and WorkloadAccessCompleted as a Normal event in `pkg/controller/workloadaccess/events.go` (contracts/notification-events.md §1). Depends on T035
- [X] T047 [US2] Add `kubectl access deny`, `kubectl access revoke` and `kubectl access complete` in `staging/src/k8s.io/kubectl/pkg/cmd/access/`. Depends on T036

**Checkpoint**: The namespace owner approves, denies and revokes. Revocation closes sessions in time.

---

## Phase 5: User Story 3 - Engineer widens an active request during an incident (Priority: P2)

**Goal**: The requester narrows an active request at once. Widening is held until a different user approves it. The open session keeps running.

**Independent Test**: With an active request that has an open session, add a target and extend the duration. Verify the open session is unaffected, the change is held until a different user approves it, and the approver sees a field-level diff.

### Tests for User Story 3 (write first, ensure they fail before implementation)

- [X] T048 [P] [US3] Unit tests in `pkg/registry/access/workloadaccessrequest/scope_test.go` for narrowing versus widening classification (subset of previous set and no duration growth), and for a mixed change being split (FR-013, FR-014)
- [ ] T049 [P] [US3] Integration test `test/integration/workloadaccess/scope_change_test.go`: narrowing applies at once, widening is held in `pendingChange`, an added target is refused naming the target, the approver sees the diff and reason, the requester cannot approve their own change, an open session is not interrupted, and an extension past `maxExpiresAt` returns 422 (FR-014 to FR-017; contracts §1.7)

### Implementation for User Story 3

- [X] T050 [US3] Implement the scope classifier in `pkg/registry/access/workloadaccessrequest/scope.go`. Narrowing applies to `spec` immediately. Widening goes to `status.pendingChange` and does not change `spec`, so `spec` always holds the approved scope the decision core reads. A mixed change applies its narrowing part and holds its widening part (data-model.md, `WorkloadAccessRequest.status.pendingChange`; FR-013, FR-014). Depends on T013
- [X] T051 [US3] Enforce update rules in `pkg/registry/access/workloadaccessrequest/strategy.go` PrepareForUpdate: only the requester can patch scope, `spec.requester` stays immutable, and clients cannot write `status` directly (data-model.md, `WorkloadAccessRequest.spec.requester`; FR-002). Depends on T012
- [X] T052 [US3] Enforce the 8-hour ceiling in `pkg/registry/access/workloadaccessrequest/scope.go`, computing the ceiling from `status.maxExpiresAt` set at first approval as originalApprovedAt + 8h. Refuse extensions past it with 422 naming the ceiling (data-model.md, `WorkloadAccessRequest.status.maxExpiresAt`; FR-017, contracts §1.7). Depends on T050
- [X] T053 [US3] Handle pending-change approval in `pkg/registry/access/workloadaccessrequest/approve.go`: the approver must differ from the change author, apply the widening to `spec`, clear `status.pendingChange`, and append to history (data-model.md, `WorkloadAccessRequest.status.pendingChange`, `WorkloadAccessRequest.status.history[]`; FR-014). Depends on T028, T050
- [X] T054 [US3] Append field-level diffs to `status.history[]` in `pkg/registry/access/workloadaccessrequest/history.go`, capped at 64 entries with the requester, time and diff recorded (data-model.md, `WorkloadAccessRequest.status.history[]`; FR-015)
- [X] T055 [US3] Emit WorkloadAccessChangeRequested (with the reason and diff) and WorkloadAccessChangeApplied (with the diff) in `pkg/controller/workloadaccess/events.go` (contracts/notification-events.md §1–2; FR-015). Depends on T035
- [X] T056 [US3] Extend `pkg/workloadaccess/decision/decision_test.go` with the case where a pending widening does not admit a target outside the approved scope. Depends on T024
- [X] T057 [US3] Add `kubectl access update` in `staging/src/k8s.io/kubectl/pkg/cmd/access/update.go` for scope changes, and show the pending diff in `kubectl access approve`. Depends on T036

**Checkpoint**: Narrowing is immediate, widening needs a second person, and open sessions are unaffected.

---

## Phase 6: User Story 4 - Compliance officer enforces single-session requests (Priority: P2)

**Goal**: A namespace policy can require a session limit, cap duration, restrict verbs and disallow node targets. The limit is exact under concurrency.

**Independent Test**: With a policy requiring a session limit, file a request without one (refused). File one with limit 1, open one session, and verify a second is refused.

### Tests for User Story 4 (write first, ensure they fail before implementation)

- [X] T058 [P] [US4] Unit tests in `pkg/registry/access/workloadaccesspolicy/policy_test.go` for each policy rule (`requireMaxSessions`, `maxDurationSeconds`, `allowedVerbs`, `allowNodeTargets`), each refusal naming the violated rule (FR-042; spec US4-4)
- [X] T059 [P] [US4] Integration test `test/integration/workloadaccess/session_limit_test.go`: a required limit is enforced at filing, a limit of 1 refuses the second session, two simultaneous sessions with one slot admit exactly one, and the limit counts admitted rather than open sessions (FR-021; A-10)

### Implementation for User Story 4

- [X] T060 [US4] Implement the policy strategy in `pkg/registry/access/workloadaccesspolicy/strategy.go`: the name must be `default` (data-model.md, `WorkloadAccessPolicy.metadata.name`) and writes are limited to the namespace admin (research R-9). Depends on T016
- [X] T061 [US4] Enforce policy at create and scope change in `pkg/registry/access/workloadaccessrequest/policy.go`. Require `spec.maxSessions` when `WorkloadAccessPolicy.spec.requireMaxSessions` is true, enforce `WorkloadAccessPolicy.spec.maxDurationSeconds` and `WorkloadAccessPolicy.spec.allowedVerbs[]`, and refuse node targets when `WorkloadAccessPolicy.spec.allowNodeTargets` is false. Refusals return 422 naming the rule and policy `default` (contracts §1.1, §1.7). Depends on T027, T050
- [X] T062 [US4] Enforce the session limit in `pkg/workloadaccess/admit/admit.go`: refuse once `status.sessionsAdmitted` reaches `spec.maxSessions` with the message "has reached its session limit", bound the CAS retries, and count admitted sessions (data-model.md, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.status.sessionsAdmitted`; FR-021; A-10). Depends on T020
- [X] T063 [US4] Grant namespace admins write access to policies in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (contracts §7). Depends on T045

**Checkpoint**: Policy-constrained namespaces refuse violating requests, and the session limit holds under concurrency.

---

## Phase 7: User Story 5 - Engineer gets a shell on a node during a node-level incident (Priority: P2)

**Goal**: A team lead approves a node request only when a pod from the team's namespace runs on that node. The engineer then gets a recorded shell in the node-level environment.

**Independent Test**: With a team namespace that has a pod on node X, request node access to X, have the team lead approve it, and open an exec session on the node debug environment. Then request node Y, which has no pod from the namespace, and verify the team lead cannot approve it.

### Tests for User Story 5 (write first, ensure they fail before implementation)

- [X] T064 [P] [US5] Unit tests in `pkg/registry/access/workloadaccessrequest/node_test.go`: a namespace approver can approve only when a pod from the namespace has `spec.nodeName` equal to the target node, a cluster operator is not limited by this check, and node targets with `port-forward` are refused at validation (FR-027, FR-028)
- [ ] T065 [P] [US5] Integration test `test/integration/workloadaccess/node_test.go`: approval succeeds with a pod on the node, is refused without one, exec reaches the debug pod and is recorded, the request stays valid after the last pod leaves the node, and a request is refused when the policy disallows node targets (contracts §1.2; spec US5-5)
- [X] T066 [P] [US5] Integration test `test/integration/workloadaccess/node_psa_test.go`: a restricted-level namespace admits the controller's debug pod only through the exemption for the controller identity, and other identities are refused (FR-030)

### Implementation for User Story 5

- [X] T067 [US5] Implement the node pod-presence check in `pkg/registry/access/workloadaccessrequest/node.go`: a field-selected pod list in the request namespace with `spec.nodeName` equal to the target node. Refuse a namespace approver with the 403 message in contracts §1.2 when none is found. Cluster operators bypass this check (data-model.md, `Target.node.name`; FR-028). Depends on T028
- [X] T068 [US5] Make the node target cover only the controller debug pod for this request on this node in `pkg/workloadaccess/decision/decision.go`, and check request state rather than pod presence, so the approval stays valid after the last pod leaves (data-model.md, `Target.node.name`; research R-6; spec US5-5). Depends on T019
- [X] T069 [US5] Create and delete the node debug pod in `pkg/controller/workloadaccess/nodedebug.go`: on approval, create a pod in the request namespace with `nodeName` set and the host-namespace shape of the default node profile in `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go`. Label it `access.k8s.io/request` and `access.k8s.io/controller`, set an owner reference to the request, and delete it when the request ends (FR-029; research R-6). Depends on T023
- [X] T070 [US5] Add the `--workload-access-allow-node-targets` flag, default false, in `cmd/kube-controller-manager/app/workloadaccess.go`, and refuse node targets unless both the flag and `WorkloadAccessPolicy.spec.allowNodeTargets` allow them (research R-6; plan Key Design Decision 6). Depends on T061
- [X] T071 [US5] Add `kubectl access request --node` handling in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go`, enforcing `exec` and `attach` only on node targets. Depends on T036

**Checkpoint**: Node access works behind an explicit enable, approval is limited to the team's own nodes, and the PSA exemption stays scoped to the controller identity.

---

## Phase 8: User Story 6 - Terminal service opens sessions for an engineer (Priority: P2)

**Goal**: A terminal service gets a short-lived grant for an active request and opens recorded sessions for the requester. Grants follow the request's live state.

**Independent Test**: Obtain a grant for an active request, use it as a bearer credential to open an exec session, and verify the session is attributed to the engineer and recorded. Revoke the request and verify the same grant is refused.

### Tests for User Story 6 (write first, ensure they fail before implementation)

- [X] T072 [P] [US6] Unit tests in `pkg/workloadaccess/grant/token_test.go`: tokens are 256-bit random values and only their SHA-256 hash is stored (research R-5)
- [X] T073 [P] [US6] Integration test `test/integration/workloadaccess/grant_test.go`: a grant opens an attributed, recorded exec; revoke, expiry or completion returns 401 even before the grant's own expiry; a shortened request changes the grant's effect; use against another request returns 403; the token is absent from later reads; a grant is refused for a non-active request (409) and for a non-requester (403) (FR-037 to FR-041; contracts §1.6, §4)

### Implementation for User Story 6

- [X] T074 [US6] Implement the grant token in `pkg/workloadaccess/grant/token.go`: a random 256-bit bearer token, returned once, with only its SHA-256 hash stored (data-model.md, `WorkloadAccessGrant.status.tokenHash`). Depends on T072
- [X] T075 [US6] Implement grant issuance in `pkg/registry/access/workloadaccessgrant/create.go`: `POST` on `workloadaccessrequests/{name}/grants`, only for the requester of an `Active` request, with `spec.requestName` and `spec.requesterUID` set and `spec.expiresAt` = min(issue time + lifetime, `WorkloadAccessRequest.status.expiresAt`), never past `WorkloadAccessRequest.status.maxExpiresAt` (data-model.md, `WorkloadAccessGrant.spec.requestName`, `WorkloadAccessGrant.spec.requesterUID`, `WorkloadAccessGrant.spec.expiresAt`; FR-037, FR-041). Depends on T015, T074
- [X] T076 [US6] Implement the grant authenticator in `pkg/workloadaccess/grant/authenticator.go`. Read request state from the informer and return 401 with the grant-refused message for ended requests, and 401 when state cannot be confirmed (A-11). Return 403 when the grant is used against another request (FR-040). Set `access.k8s.io/request` and `access.k8s.io/grant` extras. Never trust the grant's own claims (data-model.md, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.expiresAt`; contracts §4). Depends on T074
- [X] T077 [US6] Register the grant authenticator in `cmd/kube-apiserver/app/` behind the gate, alongside the existing authenticators. Depends on T011, T076
- [X] T078 [US6] Attribute grant-authenticated sessions to the requester and approver, and add the `access.k8s.io/grant` audit annotation, in `pkg/workloadaccess/admit/admit.go` and `pkg/registry/core/pod/rest/subresources.go` (FR-038). Depends on T033, T076
- [X] T079 [US6] Add `kubectl access grant` in `staging/src/k8s.io/kubectl/pkg/cmd/access/grant.go`. Depends on T036

**Checkpoint**: Terminal services can use grants, and grants stop when the request ends.

---

## Phase 9: User Story 7 - Stakeholder replays a responder's session after the incident (Priority: P3)

**Goal**: A user with only `view` in the namespace lists a request's sessions and replays a recording with its original timing.

**Independent Test**: After a session, have a user with only `view` list the request's sessions and replay one recording with the original timing. Verify the output matches what the responder typed and saw.

### Tests for User Story 7 (write first, ensure they fail before implementation)

- [X] T080 [P] [US7] Integration test `test/integration/workloadaccess/recording_read_test.go`: a `view`-only user lists sessions with requester, approver, target, verb and time range, reads recording chunks in order with cursor paging, and a user without namespace read access gets 403 (FR-034, FR-046; contracts §2)
- [X] T081 [P] [US7] Unit tests in `pkg/workloadaccess/recording/replay_test.go` for replay timing: gaps between chunks follow `offsetMillis` (data-model.md, `WorkloadAccessRecordingChunk.spec.offsetMillis`; FR-034)

### Implementation for User Story 7

- [X] T082 [US7] Implement the session read path in `pkg/registry/access/workloadaccesssession/storage.go`: get and list return requester, approver, target, verb, `status.startedAt`, `status.endedAt` and `status.phase` (data-model.md, `WorkloadAccessSession.status.startedAt`, `WorkloadAccessSession.status.endedAt`; FR-031). Depends on T014
- [X] T083 [US7] Implement the recording subresource in `pkg/registry/access/workloadaccesssession/recording.go`: `GET` with `cursor` and `limit`, returning chunks ordered by `spec.seq` with `nextCursor` and base64 data. Refuse 403 without `get` (data-model.md, `WorkloadAccessRecordingChunk.spec.seq`, `WorkloadAccessRecordingChunk.spec.data`; contracts §2; FR-034). Depends on T017, T082
- [X] T084 [US7] Add `view` aggregation in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `get`, `list` and `watch` on requests and sessions, and `get` on the session recording subresource (FR-046). Depends on T063
- [X] T085 [US7] Add `kubectl access sessions` and `kubectl access replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/sessions.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go`, replaying with original timing from `offsetMillis` (A-7; contracts §2). Depends on T036

**Checkpoint**: Post-incident review works from `view` alone.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Behavior that spans stories, plus release verification.

- [X] T086 [P] Implement the retention controller in `pkg/controller/workloadaccess/retention.go`: delete requests 30 days after their terminal timestamp (`completedAt`, `revocation.at`, `expiresAt` or `denial.at`), with `--workload-access-recording-retention` defaulting to `720h` in `cmd/kube-controller-manager/app/workloadaccess.go` (data-model.md, Retention; FR-035). Depends on T023
- [X] T087 [P] Implement sev1 escalation in `pkg/controller/workloadaccess/escalation.go`: after 10 minutes pending, emit WorkloadAccessEscalated, set condition `EscalationSent` in `status.conditions[]`, leave the phase unchanged, and grant nothing (data-model.md, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.status.conditions[]`; FR-024; A-3). Depends on T035
- [X] T088 [P] Implement the webhook notifier in `pkg/controller/workloadaccess/notify.go`: POST the payload in contracts/notification-events.md §2 with a stable `eventId`, bounded retries, condition `NotificationFailed` after the last attempt, and the destination set by `--workload-access-notification-kubeconfig`. Delivery failure never blocks requests or sessions (FR-026). Depends on T035
- [X] T089 [P] Handle mid-session storage failure in `pkg/workloadaccess/recording/writer.go` and `pkg/registry/core/pod/rest/subresources.go`: close the stream, set the session to `Failed` (data-model.md, `WorkloadAccessSession.status.phase`), set condition `RecordingFailure` on the request, and keep stored chunks readable (A-9; FR-033). Depends on T031
- [X] T090 Run the gate-off and non-JIT regression tests: `make test WHAT=./pkg/registry/core/pod/rest GOFLAGS=-v` (quickstart S1). Depends on T026, T030
- [X] T091 Add `test/integration/workloadaccess/four_eyes_test.go` to confirm no path grants access before a different user approves: approve, widen and grant issuance (SC-005; FR-012). Depends on T053, T075
- [X] T092 Verify in `test/integration/workloadaccess/node_psa_test.go` that the PSA exemption is scoped to `system:serviceaccount:kube-system:workloadaccess-controller` (FR-030; quickstart security checks). Depends on T003, T066
- [ ] T093 Add the `hack/boilerplate/boilerplate.go.txt` license header to all new `.go` files under `pkg/`, `staging/`, `cmd/` and `test/`, then run `make update` and `make verify`. Do not run `go mod tidy` (AGENTS.md)
- [ ] T094 Run the quickstart scenarios S1 to S11 in `specs/001-jit-workload-access/quickstart.md` against a local cluster with the gate enabled, and record results. Depends on all story phases

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 9)**: Depend on Foundational. US1 and US2 are P1. US3 to US6 are P2. US7 is P3
- **Polish (Phase N)**: Depends on the stories it references

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Standalone MVP
- **US2 (P1)**: Starts after Foundational. Builds on the US1 approve path (T028) and the US1 event emitter (T035)
- **US3 (P2)**: Starts after Foundational. Builds on US1 approval (T028)
- **US4 (P2)**: Starts after Foundational. Uses the US3 scope classifier (T050) for policy at scope change
- **US5 (P2)**: Starts after Foundational. Uses the US1 approve path (T028) and the US4 policy node check (T061)
- **US6 (P2)**: Starts after Foundational. Uses the US1 admission path (T030) and US2 revoke and complete (T041, T042)
- **US7 (P3)**: Starts after Foundational. Uses the US1 recorder (T031)

### Within Each User Story

- Tests come first and must fail before implementation
- Strategy and storage before subresource handlers
- Handlers before controller and events
- Core implementation before the kubectl commands

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel
- Foundational: T014 to T022 touch different packages and can run in parallel once T013 and T009 exist
- Per story: test tasks marked [P] can run in parallel
- Across stories: once Foundational is done, the stories can be staffed in parallel, with the cross-story dependencies noted above
- Polish: T086, T087, T088 and T089 touch different files and can run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "Unit tests in pkg/workloadaccess/decision/decision_test.go (T024)"
Task: "Integration test test/integration/workloadaccess/exec_flow_test.go (T025)"
Task: "Regression test in pkg/registry/core/pod/rest/subresources_test.go (T026)"

# Launch the independent US1 implementation files together:
Task: "Requester ClusterRole in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (T029)"
Task: "Approve subresource in pkg/registry/access/workloadaccessrequest/approve.go (T028)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the US1 independent test and quickstart S2
5. Enable only in a test cluster with the gate on

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: core request, approve and recorded exec (MVP)
3. US2: team-owned deny, revoke and complete
4. US3 and US4: scope changes and policy
5. US5 and US6: node targets (off by default) and grants
6. US7 and Polish: replay, retention, escalation, notifications and verification

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Every constrained field in data-model.md is cited by at least one implementing task using `WorkloadAccessRequest.<field>`, `WorkloadAccessSession.<field>`, `Target.<variant>` or another `Entity.field` from data-model.md
- Node targets stay off by default. Enabling them needs the owners' A-4 decisions (spec.md Assumptions, research O-4), which are not tasks in this list
- The migration guide promised by the PRD is an Alpha deliverable (spec A-15) and is not in this list
- Each story is independently testable as its Independent Test describes

## Decisions made for this task list (no reviewer available)

1. **Tests included.** The plan's Testing section and quickstart.md define them, and AGENTS.md asks for relevant tests. They are limited to security decisions
2. **Constitution not used as a gate.** `.specify/memory/constitution.md` is still the unfilled template (research R-11). AGENTS.md is used as the binding guidance
3. **Mixed scope changes are split.** A change that both narrows and widens applies the narrowing part at once and holds the widening part in `status.pendingChange`. `spec` always holds the approved scope, because data-model.md does not define a separate approved-scope field
4. **Node targets ship disabled.** Both the gate-level policy flag and `--workload-access-allow-node-targets` default to off, per research R-6. No task enables them by default
5. **Recording and grant stories depend on earlier stories.** US6 depends on US1 admission and US2 end states. US7 depends on the US1 recorder. Each still has its own independent test
