# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-workload-access-jit/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec's Independent Test sections and SC-001 to SC-010 call for test matrices, and plan.md names unit, integration and e2e suites. Within each story, test tasks come before the implementation they check.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Include exact file paths in descriptions
- Constrained fields are cited as `data-model.md` `Entity.field`. Tasks do not restate the canonical rule.

## Path Conventions

Paths are in-tree Kubernetes paths from plan.md, "Source Code". Generated artifacts (`zz_generated.*`, `generated.pb.go`, `generated.proto`, OpenAPI, clientset, listers, informers) are produced by `make update` and are never hand-edited (AGENTS.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the Phase 0 open items that block wiring and types. These come from plan.md "Open items carried into tasks" and research.md "Summary of open verifications". Each task records its outcome in `specs/001-workload-access-jit/research.md` under the matching R-number.

- [X] T001 Re-run the repo-wide grep for `access.k8s.io` in `staging/`, `pkg/` and `cmd/` and record the result under R1 in `specs/001-workload-access-jit/research.md`
- [X] T002 Read the authorizer chain assembly in `pkg/kubeapiserver/authorizer/config.go` (around lines 121-146) and `staging/src/k8s.io/apiserver/pkg/authorization/union/union.go`; record where the JIT authorizer is inserted after RBAC, and what happens when a webhook authorizer is configured, under R2 in `specs/001-workload-access-jit/research.md`
- [X] T003 Check whether the service-account signer in `pkg/serviceaccount` can mint `workloadaccess.k8s.io/*` custom claims without changing its public interface; record under R3 in `specs/001-workload-access-jit/research.md`. If not, the wrapper in T080 is the design.
- [X] T004 Check how the audit stage handles upgraded connections (`ResponseStarted` versus `ResponseComplete`) in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go`; record under R6 in `specs/001-workload-access-jit/research.md`. This decides whether session end needs an explicit audit event (T035).
- [X] T005 Confirm whether zstd is already vendored (`vendor/modules.txt`); record under R7 in `specs/001-workload-access-jit/research.md`. Default to `compress/gzip` when it is not, as R7 says.
- [X] T006 Confirm the authenticator union order where `authenticatorConfig` is built in `cmd/kube-apiserver/app/`; record under R11 in `specs/001-workload-access-jit/research.md`
- [X] T007 [P] Add the Alpha feature gate `WorkloadAccessRequests` (version 1.39, default false) to `pkg/features/kube_features.go` and its versioned entry in `pkg/features/versioned_kube_features.go`
- [X] T008 [P] Create the API group skeleton `staging/src/k8s.io/api/access/v1alpha1/doc.go` and `staging/src/k8s.io/api/access/v1alpha1/register.go` with the license header from `hack/boilerplate/boilerplate.go.txt`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, validation, shared state, storage and gate wiring. Every user story depends on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T009 Define the request and target types in `staging/src/k8s.io/api/access/v1alpha1/types.go`: `WorkloadAccessRequest` spec and status, `Target`, and the phase, verb, severity and condition enums. Constrained fields: `data-model.md` `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentReference`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.spec.sessionLimit`, `WorkloadAccessRequest.spec.requester`, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.approver`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.endedAt`, `WorkloadAccessRequest.status.endReason`, `WorkloadAccessRequest.status.denial`, `WorkloadAccessRequest.status.sessionsStarted`, `WorkloadAccessRequest.status.conditions`, `Target.pod.name`, `Target.workload.kind`, `Target.workload.name`, `Target.node.name`
- [X] T010 Define the policy, session and recording types in `staging/src/k8s.io/api/access/v1alpha1/types.go` (same file as T009, so not parallel). Constrained fields: `data-model.md` `WorkloadAccessPolicy.spec.requireSessionLimit`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedVerbs`, `WorkloadAccessPolicy.spec.allowNodeTargets`, `WorkloadAccessSession.spec.requestName`, `WorkloadAccessSession.spec.sequence`, `WorkloadAccessSession.spec.user`, `WorkloadAccessSession.spec.verb`, `WorkloadAccessSession.spec.target`, `WorkloadAccessSession.status.startedAt`, `WorkloadAccessSession.status.endedAt`, `WorkloadAccessSession.status.state`, `WorkloadAccessSession.status.bytesIn`, `WorkloadAccessSession.status.bytesOut`, `WorkloadAccessSession.status.bytesErr`, `WorkloadAccessSession.status.bytes`, `WorkloadAccessSession.status.port`, `WorkloadAccessRecording.spec.sequence`, `WorkloadAccessRecording.spec.offsetMillis`, `WorkloadAccessRecording.spec.channel`, `WorkloadAccessRecording.spec.encoding`, `WorkloadAccessRecording.spec.data`
- [X] T011 Run `make update` to generate deepcopy, protobuf (`generated.proto`, `generated.pb.go`), OpenAPI and client code for `staging/src/k8s.io/api/access/v1alpha1/`. Do not hand-edit generated output. Do not run `go mod tidy`; no new module is planned.
- [X] T012 Create the internal types in `pkg/apis/access/types.go`, `pkg/apis/access/register.go` and `pkg/apis/access/install/install.go`, and register the group in the apiserver install list (`pkg/master/import_known_versions.go`). Run `make update` for `pkg/apis/access/zz_generated.*`.
- [X] T013 Implement the shared request validation in `pkg/apis/access/validation/validation.go`: exactly one of pod, workload or node per target (`Target.pod.name`, `Target.workload.kind`, `Target.workload.name`, `Target.node.name`); at least one target (`WorkloadAccessRequest.spec.targets`); verbs are a subset, and node targets accept only `exec` and `attach` (`WorkloadAccessRequest.spec.verbs`); duration above 0 and at most 8h (`WorkloadAccessRequest.spec.duration`); reason length (`WorkloadAccessRequest.spec.reason`); incident reference length (`WorkloadAccessRequest.spec.incidentReference`); severity enum (`WorkloadAccessRequest.spec.severity`); session limit at least 1 (`WorkloadAccessRequest.spec.sessionLimit`). Add table-driven cases in `pkg/apis/access/validation/validation_test.go`.
- [X] T014 Implement the request state machine in `pkg/workloadaccess/state.go`: phases Pending, Active, Denied, Revoked, Completed and Expired, with the transition rules in data-model.md. Effective end is `status.approvedAt` plus `spec.duration`. Cover the transitions and the terminal states in `pkg/workloadaccess/state_test.go`. Constrained fields: `data-model.md` `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.endReason`.
- [X] T015 [P] Implement target coverage in `pkg/workloadaccess/target.go`: a pod is covered by a pod target by name, and by a workload target through its owner chain (Pod to ReplicaSet to Deployment, or Pod to controller for StatefulSet, DaemonSet and Job). Constrained fields: `data-model.md` `Target.pod.name`, `Target.workload.kind`, `Target.workload.name`. Unit tests in `pkg/workloadaccess/target_test.go`, including a replacement pod covered by the same workload target.
- [X] T016 [P] Implement the recording chunk codec in `pkg/workloadaccess/recording/writer.go` and `pkg/workloadaccess/recording/reader.go`: fixed 256 KiB uncompressed chunks, gzip (or zstd if T005 confirms it), flush on full or after 2 s idle. Constrained fields: `data-model.md` `WorkloadAccessRecording.spec.sequence`, `WorkloadAccessRecording.spec.offsetMillis`, `WorkloadAccessRecording.spec.channel`, `WorkloadAccessRecording.spec.encoding`, `WorkloadAccessRecording.spec.data`. Round-trip and gap-detection tests in `pkg/workloadaccess/recording/recording_test.go`.
- [X] T017 [P] Register storage for `workloadaccessrequests`, `workloadaccesspolicies`, `workloadaccesssessions` and `workloadaccessrecordings` in `pkg/kubeapiserver/default_storage_factory_builder.go`, behind the `WorkloadAccessRequests` gate
- [ ] T018 Implement the fail-closed informer gate in `pkg/workloadaccess/informer.go`: informers for `WorkloadAccessRequest` and `WorkloadAccessPolicy` and a `HasSynced` check. Session admission and authentication refuse with the "still loading after restart" 503 until both have synced (contracts/api.md, R4).
- [X] T019 [P] Implement the refusal message builders in `pkg/workloadaccess/refusal.go`, one function per cause in the "Refusal responses" table of `specs/001-workload-access-jit/contracts/api.md`. Each message names the cause and the next step (FR-048). Table-driven test in `pkg/workloadaccess/refusal_test.go`.
- [X] T020 Implement the session registry skeleton in `pkg/workloadaccess/session/registry.go`: open streams keyed by request UID, with `Register`, `Unregister` and `CloseRequest(uid, reason)`. Close logic is added in US2.
- [X] T021 Wire the JIT authorizer into the union after RBAC in `pkg/kubeapiserver/authorizer/config.go` and `pkg/kubeapiserver/authorizer/modes/`, behind the gate. Return NoOpinion for now. Add a `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go` skeleton. The logic is in US1.
- [ ] T022 Extend `pkg/registry/core/pod/rest/subresources_test.go` with gate-off cases: exec, attach and port-forward behave exactly as before when the gate is off or the namespace is not labelled `access.k8s.io/jit=true` (FR-015, SC-007)

**Checkpoint**: Foundation ready. Types generate, validation and state tests pass, and the gate is wired with no behaviour change.

---

## Phase 3: User Story 1 - Request, approve, use and recording of time-bound workload access (Priority: P1) 🎯 MVP

**Goal**: An engineer files a request, a different approver approves it, the engineer opens recorded exec, attach or port-forward sessions to covered targets, and everything else is refused with a specific reason.

**Independent Test**: In a `access.k8s.io/jit=true` namespace, file a request for one pod with `exec` for 30 minutes as the engineer, approve it as a different user, open an exec session, run a command, end it, and confirm the session has a recording and the correct requester and approver. An exec attempt without an approved request is refused.

### Tests for User Story 1 ⚠️

> Write these first. They must fail before the implementation below.

- [X] T023 [P] [US1] Unit tests for the JIT authorizer in `pkg/kubeapiserver/authorizer/workloadaccess/authorizer_test.go`: non-JIT namespace gives NoOpinion; covering active request gives Allow; no covering request, pending request, and verb not in request each give a Deny with the message from `pkg/workloadaccess/refusal.go`. Map `pods/exec`, `pods/attach` and `pods/portforward` to `exec`, `attach` and `port-forward`.
- [ ] T024 [P] [US1] Unit tests for the create strategy in `pkg/registry/access/workloadaccessrequest/strategy_test.go`: `spec.requester` is set from the authenticated user and a client value is refused; targets that do not exist are refused at filing (`Target.pod.name`, `Target.workload.name`, `Target.node.name`); a multi-namespace request is refused.
- [ ] T025 [P] [US1] Unit tests for the approve subresource in `pkg/registry/access/workloadaccessrequest/approve_test.go`: self-approval refused and request stays Pending; approval sets `status.approver` and `status.approvedAt`; denial sets `status.denial` and phase Denied.
- [ ] T026 [US1] Integration test `test/integration/access/request_lifecycle_test.go` covering quickstart Scenario A: refused without a request, refused while pending, self-approval refused, approved by a different user, exec admitted, session recorded with requester and approver, uncovered pod and unapproved verb refused.

### Implementation for User Story 1

- [X] T027 [US1] Implement the request REST storage in `pkg/registry/access/workloadaccessrequest/rest.go` and `pkg/registry/access/workloadaccessrequest/strategy.go`: set `spec.requester` from the authenticated user and ignore or refuse a client value (`WorkloadAccessRequest.spec.requester`); check that targets exist when filed (`Target.pod.name`, `Target.workload.kind`, `Target.workload.name`, `Target.node.name`); validate with T013; initial phase Pending (`WorkloadAccessRequest.status.phase`).
- [X] T028 [US1] Implement the approve subresource in `pkg/registry/access/workloadaccessrequest/approve.go`: body `{decision, denial}`; refuse when approver equals requester (`WorkloadAccessRequest.status.approver`); on approval set `WorkloadAccessRequest.status.approver` and `WorkloadAccessRequest.status.approvedAt` and move to Active; on denial set `WorkloadAccessRequest.status.denial` and move to Denied. RBAC on `workloadaccessrequests/approve` in the namespace.
- [X] T029 [US1] Implement the covering-request decision in `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go`: read the namespace label `access.k8s.io/jit=true` from the informer cache; find an Active request for the requester whose targets cover the pod (T015) and whose `WorkloadAccessRequest.spec.verbs` include the verb; otherwise Deny with the refusal from T019. Non-JIT namespaces get NoOpinion.
- [ ] T030 [US1] Implement session admission in `pkg/registry/core/pod/rest/subresources.go`: for exec, attach and port-forward in a JIT namespace, live-read the request (quorum read), check the state and the effective end, then CAS-increment `WorkloadAccessRequest.status.sessionsStarted` on `resourceVersion` and take the sequence from that value (R4). Refuse on conflict by re-reading and retrying. Constrained fields: `WorkloadAccessSession.spec.sequence`, `WorkloadAccessSession.spec.requestName`, `WorkloadAccessSession.spec.user`, `WorkloadAccessSession.spec.verb`, `WorkloadAccessSession.spec.target`.
- [ ] T031 [US1] In `pkg/registry/core/pod/rest/subresources.go`, write the `WorkloadAccessSession` object with `WorkloadAccessSession.status.startedAt` before forwarding the stream. If the write fails, refuse with 503 (FR-028). Owner reference to the request (R12).
- [ ] T032 [US1] Add the exec and attach stream tap in `pkg/registry/core/pod/rest/subresources.go`: wrap the upgraded connection, parse the multiplexed channel byte into `WorkloadAccessRecording.spec.channel` (`stdin`, `stdout`, `stderr`, `error`, `mixed`), and write chunks through `pkg/workloadaccess/recording/writer.go` (T016). Constrained fields: `WorkloadAccessRecording.spec.sequence`, `WorkloadAccessRecording.spec.offsetMillis`, `WorkloadAccessRecording.spec.encoding`, `WorkloadAccessRecording.spec.data`. Owner reference to the session.
- [ ] T033 [US1] Add the port-forward tap in `pkg/registry/core/pod/rest/subresources.go`: record open, close, `WorkloadAccessSession.status.port` and byte counts in `WorkloadAccessSession.status.bytes` (FR-026). No stream content is stored.
- [ ] T034 [US1] Finalise sessions in `pkg/registry/core/pod/rest/subresources.go` in a deferred call with a fresh context: set `WorkloadAccessSession.status.endedAt`, the byte counts (`WorkloadAccessSession.status.bytesIn`, `WorkloadAccessSession.status.bytesOut`, `WorkloadAccessSession.status.bytesErr`) and `WorkloadAccessSession.status.state` to Closed or Incomplete (spec edge case: stream ended abnormally).
- [ ] T035 [US1] Add audit annotations `access.k8s.io/request`, `access.k8s.io/approver` and `access.k8s.io/session` for session start and end using `AddAuditAnnotation` (R6, FR-027, FR-046). Add an explicit session-end audit event only if T004 shows the stage does not cover upgraded streams.
- [ ] T036 [US1] Write history events for Filed, Approved, Denied, SessionStarted and SessionEnded (contracts/events-and-notifications.md) with actor, sequence and time. Storage is the decision recorded in the Decisions section below. Put the write helper in `pkg/workloadaccess/events.go`.
- [X] T037 [US1] Implement `kubectl access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` with the flags in contracts/kubectl-access.md (`--pod`, `--workload`, `--node`, `--verbs`, `--duration`, `--reason`, `--incident`, `--severity`, `--session-limit`). It rejects multi-namespace requests client-side with the server message and prints the request name on stdout.
- [X] T038 [US1] Register the `access` command group in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` only when `KUBECTL_ACCESS=1` is set, so `kubectl` is unchanged otherwise (contracts/kubectl-access.md)

**Checkpoint**: User Story 1 works on its own. The quickstart Scenario A passes.

---

## Phase 4: User Story 2 - Revoke access and close open sessions (Priority: P1)

**Goal**: Revocation, completion and expiry stop new sessions at once and close open sessions within 30 s.

**Independent Test**: With an active request and an open exec session, revoke the request. A new session is refused and the open one closes within 30 s.

### Tests for User Story 2 ⚠️

- [X] T039 [P] [US2] Unit tests for the session registry in `pkg/workloadaccess/session/registry_test.go`: `CloseRequest` closes every stream for the UID; a phase change triggers close; the 5 s timer closes streams whose `approvedAt` plus `spec.duration` has passed.
- [ ] T040 [US2] Integration test `test/integration/access/revoke_test.go` covering quickstart Scenario B: revoke with an open session closes it within 30 s and new sessions are refused with the revoked message; complete behaves the same; a short-duration request expires and closes its session.

### Implementation for User Story 2

- [X] T041 [US2] Implement the revoke subresource in `pkg/registry/access/workloadaccessrequest/revoke.go`: approver only; sets `WorkloadAccessRequest.status.endedAt` and `WorkloadAccessRequest.status.endReason` = Revoked and moves phase to Revoked; refuse on an ended request.
- [X] T042 [P] [US2] Implement the complete subresource in `pkg/registry/access/workloadaccessrequest/complete.go`: requester only; sets `WorkloadAccessRequest.status.endReason` = Completed and phase Completed; refuse on an ended request.
- [ ] T043 [US2] Add the watch and timer close path to `pkg/workloadaccess/session/registry.go`: an informer on `WorkloadAccessRequest` closes streams when phase becomes Revoked, Completed or Expired; a 5 s timer also compares now with the effective end from `WorkloadAccessRequest.status.approvedAt` and `WorkloadAccessRequest.spec.duration` (R5, FR-024).
- [ ] T044 [US2] Make the authorizer and admission refuse with the expired, revoked or completed refusal from T019 when phase is not Active or the effective end has passed, even while the credential's own lifetime is valid (FR-023, FR-025). Covers `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go` and `pkg/registry/core/pod/rest/subresources.go`.
- [X] T045 [US2] Implement the expiry controller in `pkg/controller/workloadaccess/expiry.go`: when the effective end has passed and phase is Active, set `WorkloadAccessRequest.status.phase` = Expired, `WorkloadAccessRequest.status.endedAt` and `WorkloadAccessRequest.status.endReason` = Expired, and write the Expired event (system actor). Register it in `cmd/kube-controller-manager/app/controllermanager.go`.

**Checkpoint**: User Stories 1 and 2 both work. Access can be ended promptly, which is required before any operator enables the gate.

---

## Phase 5: User Story 3 - Team lead approves and monitors their own team's requests (Priority: P1)

**Goal**: A namespace lead lists, approves and denies requests in their own namespace, sees the history, and is refused elsewhere.

**Independent Test**: As the lead for namespace A, list, approve and deny requests in A. The same actions against namespace B are refused.

### Tests for User Story 3 ⚠️

- [ ] T046 [US3] Integration test `test/integration/access/approval_scope_test.go` covering quickstart Scenario E: a lead of namespace A can approve, deny, list and get in A; the same calls against B are refused (SC-005); denial reason is visible to the requester.

### Implementation for User Story 3

- [X] T047 [P] [US3] Implement `kubectl access list` in `staging/src/k8s.io/kubectl/pkg/cmd/access/list.go` with `--pending`, `--mine` and `--all-namespaces`. Output shows requester, targets, verbs, duration, reason, incident reference and severity (US3 AS1).
- [X] T048 [P] [US3] Implement `kubectl access get` in `staging/src/k8s.io/kubectl/pkg/cmd/access/get.go`: the request, the field-level history of updates, and the denial reason for the requester (`WorkloadAccessRequest.status.denial`).
- [X] T049 [P] [US3] Implement `kubectl access approve` and `kubectl access deny --reason` in `staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/deny.go`, calling the subresource from T028.
- [X] T050 [US3] Make the cross-namespace approval refusal name the cause and the next step (FR-048, contracts/api.md). RBAC gives only a generic Forbidden, so this needs a decision. Record the option chosen in research.md and implement it in `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go` or the approve handler. See the Decisions section.
- [ ] T051 [US3] Verify that approval rights are namespaced: no ClusterRole binding in the approve path grants cross-namespace approval, except for the cluster operator (bootstrap roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`, FR-013). Add the check to `test/integration/access/approval_scope_test.go`.

**Checkpoint**: Team leads can run their own approval queue. Cross-namespace isolation is tested.

---

## Phase 6: User Story 4 - Keep an active request current during an incident (Priority: P2)

**Goal**: The requester changes targets, verbs and duration on an active request. Changes take effect at once, open sessions continue, and each change writes an update record with a field-level diff.

**Independent Test**: With an active 30-minute request for one pod, add a second pod and extend to 90 minutes. A session to the second pod opens with no new approval, an open session is not interrupted, and an Updated event with a diff exists.

### Tests for User Story 4 ⚠️

- [ ] T052 [US4] Integration test `test/integration/access/update_test.go` covering quickstart Scenario C: adding a target allows a session without approval; duration over 8h refused; an open session is not interrupted; an Updated event carries the diff; updates to an ended request are refused.

### Implementation for User Story 4

- [ ] T053 [US4] Implement the update path in `pkg/registry/access/workloadaccessrequest/strategy.go`: allow spec changes to targets, verbs, duration, sessionLimit and reason only on an Active request and only by the requester (FR-018, FR-022). Refuse duration above 8h total (`WorkloadAccessRequest.spec.duration`). Refuse ended requests with "file a new request".
- [X] T054 [US4] Write the field-level diff in `pkg/workloadaccess/diff.go`: each changed field with old and new values, attributed to the requester, with a sequence number. Store through the history helper from T036.
- [ ] T055 [US4] Ensure changes take effect immediately and do not close sessions: the authorizer reads targets and verbs from the informer (T029), and session admission reads them live (T030). Changes do not call the session registry's close path. Constrained field: `WorkloadAccessRequest.spec.targets`.
- [X] T056 [P] [US4] Implement `kubectl access update` in `staging/src/k8s.io/kubectl/pkg/cmd/access/update.go` with `--add-pod`, `--add-workload`, `--remove-pod`, `--remove-workload`, `--verbs`, `--duration` and `--reason`.

**Checkpoint**: Active requests can be kept current during an incident without refiling.

---

## Phase 7: User Story 5 - Single-session requests for regulated namespaces (Priority: P2)

**Goal**: A namespace policy can require a session limit, cap duration, restrict verbs and disallow node targets. A session limit of N admits exactly N sessions.

**Independent Test**: Set a policy requiring a session limit in a namespace. A request without a limit is refused. A request with limit 1 is approved, one session opens, and a second attempt is refused.

### Tests for User Story 5 ⚠️

- [ ] T057 [P] [US5] Unit tests for policy checks in `pkg/registry/access/workloadaccessrequest/policy_test.go`: each violated rule (session limit required, max duration, verb disallowed, node target disallowed) gives a 422 that names the rule.
- [ ] T058 [US5] Integration test `test/integration/access/policy_test.go` covering quickstart Scenario D, including two simultaneous sessions under limit 1 with exactly one admitted (spec edge case, R4).

### Implementation for User Story 5

- [ ] T059 [US5] Implement the policy REST storage in `pkg/registry/access/workloadaccesspolicy/rest.go` and `pkg/registry/access/workloadaccesspolicy/strategy.go`: namespaced, single object named `default`, RBAC for the namespace admin only. Constrained fields: `WorkloadAccessPolicy.spec.requireSessionLimit`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedVerbs`, `WorkloadAccessPolicy.spec.allowNodeTargets`.
- [ ] T060 [US5] Enforce the policy in the request create and update strategy in `pkg/registry/access/workloadaccessrequest/strategy.go`: refuse with the policy refusal from T019 that names the violated rule (FR-033). Covers session limit required (`WorkloadAccessRequest.spec.sessionLimit`), max duration (`WorkloadAccessRequest.spec.duration`) and verb restriction (`WorkloadAccessRequest.spec.verbs`).
- [ ] T061 [US5] Enforce the session limit in session admission in `pkg/registry/core/pod/rest/subresources.go`: refuse when `WorkloadAccessRequest.status.sessionsStarted` has reached `WorkloadAccessRequest.spec.sessionLimit`; when unset, the limit is the duration (FR-007). The refusal names the limit.
- [ ] T062 [P] [US5] Register the policy storage and the `workloadaccesspolicies` RBAC rules in `pkg/kubeapiserver/default_storage_factory_builder.go` and the bootstrap roles under `plugin/pkg/auth/` (no code change if T017 covers it).

**Checkpoint**: Regulated namespaces can enforce one-session-per-approval.

---

## Phase 8: User Story 6 - Debug a node the team's workloads run on (Priority: P2)

**Goal**: A node request is approvable by a namespace approver only when one of the namespace's pods runs on the node. Otherwise a cluster operator must approve. Approved node requests open a recorded session in a node debug pod that is removed when the request ends.

**Independent Test**: Schedule a pod from namespace A on node X. A node request for X is approvable by an A approver. A request for node Y with no A pods is refused for the A approver and approvable by a cluster operator. A node session is recorded.

### Tests for User Story 6 ⚠️

- [ ] T063 [P] [US6] Unit tests for the node approval scope in `pkg/registry/access/workloadaccessrequest/approve_node_test.go`: namespace approver approves when a namespace pod runs on the node (pod informer, `spec.nodeName`); refused otherwise with the message that a cluster operator must approve; a node request with `port-forward` is refused at filing.
- [ ] T064 [US6] e2e test `test/e2e/access/node_test.go` tagged `[Feature:WorkloadAccessRequests]`, covering quickstart Scenario F: approval scope, node debug session recorded, node debug pod removed when the request ends.

### Implementation for User Story 6

- [ ] T065 [US6] Enforce node-target rules: node requests accept only `exec` and `attach` (`WorkloadAccessRequest.spec.verbs`, `Target.node.name`); `allowNodeTargets` from the namespace policy refuses node targets (`WorkloadAccessPolicy.spec.allowNodeTargets`). Put the checks in `pkg/registry/access/workloadaccessrequest/strategy.go`.
- [ ] T066 [US6] Implement the node approval scope check in `pkg/registry/access/workloadaccessrequest/approve.go` (R9, FR-034): list pods in the request's namespace with `spec.nodeName` equal to the target node, from the pod informer. Set the `NodeApprovalScope` entry in `WorkloadAccessRequest.status.conditions`. Refuse a namespace approver when no such pod exists. Cluster operators may approve any node request.
- [X] T067 [P] [US6] Implement the node debug pod template in `pkg/workloadaccess/nodedebug/pod.go`, mirroring `generateNodeDebugPod` in `staging/src/k8s.io/kubectl/pkg/cmd/debug/debug.go` (R9): pinned to the node, `hostPID`, `hostIPC`, `hostNetwork`, privileged container. Duplicated, not imported from kubectl (R9).
- [X] T068 [US6] Implement the node debug lifecycle controller in `pkg/controller/workloadaccess/nodedebug.go`: create the pod on approval, label it with the request UID, set an owner reference to the request, delete it when the request ends (FR-035), and write `NodeDebugCreated` and `NodeDebugRemoved` events. Register in `cmd/kube-controller-manager/app/controllermanager.go`.
- [ ] T069 [US6] Route node sessions in `pkg/registry/core/pod/rest/subresources.go`: for a node request, resolve the node debug pod by its request UID label and admit the session against `Target.node.name` (quickstart F5). Record it as in US1.
- [ ] T070 [P] [US6] Implement `--node` on `kubectl access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` (node verbs limited to exec and attach, client-side message matches the server).

**Checkpoint**: Node incidents can be handled under the same approval, recording and expiry rules.

---

## Phase 9: User Story 7 - Replay and review a recorded incident (Priority: P2)

**Goal**: Anyone with read access to the request in the namespace can list sessions and replay one with original timing. Recordings are removed after retention.

**Independent Test**: Record an exec session. As a user with `view` only, list the sessions and replay one with original timing. A user without read access is refused.

### Tests for User Story 7 ⚠️

- [ ] T071 [US7] Integration test `test/integration/access/replay_test.go` covering quickstart Scenario A7 to A9: a `view`-only reviewer can list sessions and replay; a user without read access on the request is refused; a gap in chunk sequence stops replay and is reported.
- [X] T072 [P] [US7] Unit test for the retention controller in `pkg/controller/workloadaccess/retention_test.go`: a request is deleted at `WorkloadAccessRequest.status.endedAt` plus retention; not before.

### Implementation for User Story 7

- [X] T073 [US7] Implement read-only REST storage for sessions in `pkg/registry/access/workloadaccesssession/rest.go` (get, list, watch) and for recordings in `pkg/registry/access/workloadaccessrecording/rest.go` (get, list). Readable through the request's namespace RBAC (contracts/api.md, FR-029). Constrained fields: `WorkloadAccessSession.spec.sequence`, `WorkloadAccessRecording.spec.sequence`.
- [ ] T074 [US7] Implement the replay reader in `pkg/workloadaccess/recording/reader.go` for ordering by `WorkloadAccessRecording.spec.sequence`, timing from `WorkloadAccessRecording.spec.offsetMillis`, and stopping at a gap with a report (data-model.md validation).
- [X] T075 [P] [US7] Implement `kubectl access sessions` in `staging/src/k8s.io/kubectl/pkg/cmd/access/sessions.go`: sequence, user, verb, target, start and end, state (`WorkloadAccessSession.status.state`).
- [X] T076 [US7] Implement `kubectl access replay NAME --session N` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` (FR-030): output to stdout with original timing; a timing summary to stderr unless `--no-delay` is set.
- [X] T077 [US7] Implement the retention controller in `pkg/controller/workloadaccess/retention.go`: delete the request at end plus retention (default 30 days, `--workloadaccess-retention` in `cmd/kube-controller-manager/app/options/`). Sessions and recording chunks go with it through owner references (R12, FR-031).

**Checkpoint**: Post-incident review works, and recordings expire with their request.

---

## Phase 10: User Story 8 - Terminal services open sessions for an engineer (Priority: P2)

**Goal**: A requester obtains a grant token for an active request. A terminal service uses it to act as the requester, limited to that request's targets and verbs, and it stops working when the request ends.

**Independent Test**: With an active request, the engineer gets a token. A test client opens an exec session to a covered pod with it. The same token is refused for an uncovered pod and after revocation.

### Tests for User Story 8 ⚠️

- [ ] T078 [P] [US8] Unit tests for the grant-token authenticator in `pkg/kubeapiserver/authenticator/workloadaccess/authenticator_test.go`: a token without the request claim passes through; an invalid signature or expiry gives 401; a UID mismatch gives 401; an ended request gives 401 even when the token's `exp` is valid; the reserved escalation name is refused.
- [ ] T079 [US8] Integration test `test/integration/access/token_test.go` covering quickstart Scenario H: no token when the request is not Active; token opens a covered session recorded as the requester; uncovered pod refused; token refused after revocation; a target added by an update is admitted.

### Implementation for User Story 8

- [ ] T080 [US8] Implement the token signer wrapper in `pkg/workloadaccess/token/signer.go` if T003 found the signer cannot take custom claims. Claims are in contracts/tokens-and-authn.md.
- [ ] T081 [US8] Implement the token subresource in `pkg/registry/access/workloadaccessrequest/token.go`: requester only; refuse unless phase is Active (FR-036); `exp` is min(`WorkloadAccessRequest.status.approvedAt` plus 8h, effective end) (FR-039); response is a TokenRequest-shaped body.
- [ ] T082 [US8] Implement the grant-token authenticator in `pkg/kubeapiserver/authenticator/workloadaccess/authenticator.go`: verify signature, issuer, audience and expiry; check the request UID claim; check phase Active and the effective end (FR-025); return the requester as the user with `Extra` key `workloadaccess.k8s.io/request`; refuse the reserved `system:workloadaccess-escalation` subject. Place it ahead of the service-account authenticator as decided by T006 (R11).
- [ ] T083 [US8] Restrict coverage to the request named in the token's `Extra` key in `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go` (FR-037), so a token never reaches targets or verbs outside its request.
- [X] T084 [P] [US8] Implement `kubectl access token NAME` in `staging/src/k8s.io/kubectl/pkg/cmd/access/token.go`, printing the token on stdout.

**Checkpoint**: Terminal services can act for an engineer under the same request limits.

---

## Phase 11: User Story 9 - Escalation and notification for sev1 requests (Priority: P3)

**Goal**: A sev1 request with no decision for 10 minutes is approved as the reserved escalation identity, only when escalation is enabled. Lifecycle events are delivered to an optional notification URL.

**Independent Test**: With escalation enabled, file a sev1 request and wait 10 minutes. It becomes Active with the escalation identity as approver and an Escalated event. With a notification URL configured, filing, approval, update and revocation each produce a POST.

### Tests for User Story 9 ⚠️

- [ ] T085 [P] [US9] Unit tests for the escalation controller in `pkg/controller/workloadaccess/escalation_test.go`: sev1 pending for 10 minutes is escalated; sev2 is unchanged; a request already decided is not escalated; with escalation disabled (the default) a sev1 stays Pending.
- [X] T086 [P] [US9] Unit tests for the notifier in `pkg/workloadaccess/notify/notifier_test.go`: payload matches contracts/events-and-notifications.md; `reason` is omitted by default; a full queue drops the oldest event and counts it; a timeout retries up to 3 times.

### Implementation for User Story 9

- [ ] T087 [US9] Implement the escalation controller in `pkg/controller/workloadaccess/escalation.go`, behind `--workloadaccess-escalation-enabled` (default false) in `cmd/kube-controller-manager/app/options/`. Constrained fields: `WorkloadAccessRequest.status.approver` (set to `system:workloadaccess-escalation`), `WorkloadAccessRequest.spec.severity` (sev1 only), `WorkloadAccessRequest.status.approvedAt`. Writes the Escalated event with the reserved actor (FR-043).
- [X] T088 [US9] Implement the notifier in `pkg/workloadaccess/notify/notifier.go`: a bounded async queue, 5 s timeout, up to 3 attempts with backoff, TLS verification on, and the URL never logged with credentials (contracts/events-and-notifications.md, FR-042). Use `--workloadaccess-notification-url` on kube-apiserver in `cmd/kube-apiserver/app/options/`.
- [ ] T089 [US9] Call the notifier on filed, approved, denied, updated, revoked, completed, expired and escalated (FR-040, FR-042). Delivery is best-effort and never blocks request handling.

**Checkpoint**: Sev1 incidents do not wait on a sleeping approver when the operator has opted in, and events reach operators.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, audit verification, regression, and documentation of the Alpha limits.

- [ ] T090 [P] Implement the metrics in `pkg/workloadaccess/metrics/metrics.go`: `workloadaccess_requests_total`, `workloadaccess_approval_latency_seconds`, `workloadaccess_active_sessions`, `workloadaccess_recording_bytes_total`, `workloadaccess_session_refusals_total`, `workloadaccess_notification_failures_total`, `workloadaccess_notification_dropped_total`. Labels use outcome and cause only, never names or namespaces (contracts/api.md, FR-047).
- [ ] T091 Verify audit coverage end to end (FR-046): creation, approval, denial, update, revocation, completion, and session start and end appear at metadata level, and session entries carry the request and approver. Add the check to `test/integration/access/request_lifecycle_test.go`.
- [X] T092 [P] Add the known-limitations text to the `kubectl access` help in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`: recordings are readable by anyone with `view`; `kubectl auth can-i` does not reflect JIT coverage; standing RBAC removal is the operator's job (spec Assumptions, quickstart Known limitations).
- [ ] T093 Run the gate-off regression: the existing access-control suites pass without modification (SC-007). Run `make test WHAT=./pkg/registry/core/pod/rest` and the existing authorization integration suites.
- [ ] T094 Run the quickstart automated checks: `make test WHAT=./pkg/kubeapiserver/authorizer/workloadaccess`, `make test WHAT=./pkg/registry/access/...`, `make test WHAT=./pkg/workloadaccess/...`, `make test WHAT=./pkg/controller/workloadaccess`, `make test-integration WHAT=./test/integration/access`.
- [ ] T095 Run `make update` followed by `make verify` and confirm that generated files, boilerplate on every new `.go` file, and gofmt are clean. Confirm `go.mod` and `go.work` are unchanged.
- [ ] T096 Walk through quickstart Scenarios A to I manually or on the e2e cluster and record any mismatch against the expected results in `specs/001-workload-access-jit/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T006 must finish before the types and wiring they gate (T009, T021, T077, T080, T082).
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational.
  - US1 (P1) is the MVP.
  - US2 (P1) depends on US1 (it closes sessions that US1 registers).
  - US3 (P1) depends on US1 (the approve subresource).
  - US4 (P2) depends on US1 and US2.
  - US5 (P2) depends on US1 (admission) and US4 (update strategy).
  - US6 (P2) depends on US1, US2 and US5 (`allowNodeTargets`).
  - US7 (P2) depends on US1 (recordings exist).
  - US8 (P2) depends on US1 and US2 (token must end with the request).
  - US9 (P3) depends on US3 (approval path) and US1 (events).
- **Polish (Final Phase)**: Depends on the desired user stories.

### User Story Dependencies

- Stories US2, US3, US5, US7 and US8 are independently testable once US1 is in place. US4 is independent of US5 to US9.
- Story-level dependencies are on the shared hooks in US1 (admission, authorizer, history events), not on each other's behaviour.

### Within Each User Story

- Tests first and failing (for example, T023 to T025 before T027 to T030).
- Storage and strategy before subresources.
- Subresources before admission and the stream tap.
- kubectl commands after the server endpoint they call.

### Parallel Opportunities

- Setup: T007 and T008 can run together.
- Foundational: T015, T016, T017 and T019 touch different files and can run together after T009 to T014.
- US1 tests: T023, T024 and T025 can run together.
- US3 kubectl: T047, T048 and T049 can run together.
- US6: T063 and T067 can run together.
- US9: T085 and T086 can run together.
- Different user stories can be worked on by different developers once Foundational is complete.

---

## Parallel Example: User Story 1

```bash
# Launch the unit tests for US1 together:
Task: "Unit tests for the JIT authorizer in pkg/kubeapiserver/authorizer/workloadaccess/authorizer_test.go"
Task: "Unit tests for the create strategy in pkg/registry/access/workloadaccessrequest/strategy_test.go"
Task: "Unit tests for the approve subresource in pkg/registry/access/workloadaccessrequest/approve_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (including the Phase 0 spikes T001 to T006)
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart Scenario A and `make test-integration WHAT=./test/integration/access`

Do not enable the gate in any cluster after the MVP alone. Access that cannot be revoked breaks the feature's security goal, so US2 must land before any operator enables it.

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 and US2: request, use, record, revoke and expire (core P1 slice)
3. US3: team lead approval queue (P1)
4. US4, US5, US6, US7, US8 (P2) in that order, each independently testable
5. US9 (P3), shippable disabled
6. Polish: metrics, audit verification, regression, docs text

---

## Decisions taken during task generation

No user was available, so these choices were made here. Each one can be changed.

1. **Tests included.** The spec's Independent Test sections and SC-001 to SC-010 call for test matrices, and plan.md names unit, integration and e2e suites.
2. **Phase 0 spikes first (T001 to T006).** plan.md says these must be resolved before tasks are generated. They are made tasks so they run first and record their results in research.md. The task list does not assume the outcomes.
3. **R1 is clear.** A grep at generation time found no existing `access.k8s.io` references in `staging/`, `pkg/` or `cmd/`. T001 repeats the check before the types commit.
4. **Constitution not applied.** `.specify/memory/constitution.md` is still the unfilled template, so it adds no principles or gates. This is the same finding plan.md recorded.
5. **History events are not Kubernetes Events.** data-model.md says updates and lifecycle changes are "appended to request history", and FR-041 needs them watchable. Core Events have a default TTL of about one hour, which is shorter than the 30-day retention (FR-031). T036 therefore stores history as objects owned by the request, removed through the same owner-reference path as sessions. This is not in plan.md, so the owner should confirm it.
6. **Cross-namespace approval message (T050) is open.** FR-048 and contracts/api.md ask for a specific refusal when an approver lacks rights in a namespace. RBAC returns NoOpinion, which gives only a generic Forbidden, and the approve handler runs after authorization. T050 requires a choice: an authorizer-side message, or accepting the generic RBAC text and documenting it. The choice must be recorded in research.md.
7. **Compression.** `compress/gzip` is the default (R7) unless T005 confirms zstd is vendored.
8. **Node debug template is duplicated, not imported (R9).** Importing `kubectl` code from `pkg/` is avoided, following research.md.
9. **Escalation is off by default (FR-043).** The `system:workloadaccess-escalation` identity is refused as a token subject (T082).

---

## Decisions taken during implementation

1. **The JIT gate runs before RBAC, not after (T021).** The apiserver union returns on the first Allow or Deny, so an RBAC grant for `pods/exec` in a JIT namespace would never reach the JIT authorizer. The gate sits after `system:masters` (break-glass) and before the configured modes. The approval refusal (T050) sits after all configured modes, so it never blocks an approver RBAC allows.
2. **Storage lives in `pkg/registry/access/storage` (T027, T059, T073).** One package holds the strategy, request, policy, and read-only session and recording stores. The provider is `pkg/registry/access/rest`. Clients get get/list/watch only for sessions and recordings. The apiserver writes them through the raw store.
3. **Refusal from the authorizer is 403 Deny, not 503 (T018 note).** An authorizer cannot return 503, so an unsynced cache fails closed with 403 and the "still loading" message.
4. **SPDY sessions in JIT namespaces are refused.** They cannot be recorded, so the refusal tells the user to use WebSocket.
5. **Not done in this pass.** Grant-token issuance and authenticator (T078 to T083), history events (T036), metrics (T090), node-target routing and approval scope (T065, T066, T069), policy enforcement on request create and update (T057, T060, T061), informer gate (T018), gate-off and integration/e2e suites (T022, T026, T040, T046, T052, T058, T064, T071, T079, T093, T094, T096), escalation flags (T087), notifier wiring (T089), audit verification (T091), and `make verify` (T095).

## Notes

- `[P]` means different files and no dependency on an incomplete task.
- `[Story]` maps each task to its user story for traceability.
- Each user story is independently completable and testable, and has a checkpoint.
- Commit after each task or logical group.
- Stop at any checkpoint to validate a story on its own.
- Avoid same-file conflicts: T009 and T010 share `types.go`, and T030 to T034 share `subresources.go`, so they run in sequence.
