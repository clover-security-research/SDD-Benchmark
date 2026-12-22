---

description: "Task list for Just-in-Time Workload Access (WorkloadAccessRequest)"
---

# Tasks: Just-in-Time Workload Access (WorkloadAccessRequest)

**Input**: Design documents from `specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R20), data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives an independent test per story, plan.md/research R20 define the test
layering, quickstart §4 maps integration tests to FRs, and AGENTS.md requires relevant tests. Test tasks
come first in each story phase and should fail before the implementation tasks land.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as an
increment. All paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md (US1–US8)
- Field citations of the form `data-model.md WorkloadAccessRequest.spec.duration` point at the canonical
  constraint. Tasks do not restate those constraints unless they narrow them.

## Path Conventions

Kubernetes monorepo (plan.md "Project Structure"). External types, client code, the proxy observer/relay,
shared helpers and kubectl live in `staging/src/k8s.io/...` and must not import `k8s.io/kubernetes`.
Registry, authorizer, admission and controllers live in `pkg/` and `plugin/`. Generated files
(`zz_generated.*`, `generated.pb.go`, clients, listers, informers, applyconfigs, openapi) come from
`make update` only. Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gates and command/controller names everything else hangs off.

- [X] T001 Add the `WorkloadAccessRequests` feature gate (Alpha, default false, introduced 1.39, versioned spec) in pkg/features/kube_features.go (contracts/configuration-and-notifications.md)
- [X] T002 Run `hack/update-featuregates.sh` to regenerate test/compatibility_lifecycle/reference/versioned_feature_list.yaml (depends on T001)
- [X] T003 [P] Add `WorkloadAccessRequestController = "workload-access-request-controller"` and `WorkloadAccessNodeDebugController = "workload-access-node-debug-controller"` in cmd/kube-controller-manager/names/controller_names.go
- [X] T004 [P] Add `AccessRequests FeatureGate = "KUBECTL_ACCESS"` in staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go, accepting both `1` and `true` for this gate only (research R18), with cases in staging/src/k8s.io/kubectl/pkg/cmd/util/helpers_test.go
- [X] T005 Create the `kubectl access` parent command in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go and register it in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go only when `AccessRequests` is enabled, so it is otherwise `unknown command` (contracts/kubectl-access.md; depends on T004)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The `access.k8s.io/v1alpha1` API group served end to end (types, generated code, validation,
storage, printers, RBAC, admission/controller skeletons) plus the integration-test harness. Wiring follows
the `lifecycle.k8s.io` precedent (commit `fc558fb4e9f`, research R1).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API types and generated code

- [X] T006 [P] Create external types in staging/src/k8s.io/api/access/v1alpha1/doc.go, register.go and types.go: `WorkloadAccessRequest`, `WorkloadAccessRecording`, `WorkloadAccessPolicy` (+Lists), `WorkloadAccessDecision`, `WorkloadAccessTokenRequest` (contracts/api-access-v1alpha1.md), and sub-types `RequesterInfo`, `AccessTarget`, `BoundTarget`, `ApprovedScope`, `ApprovalRecord`, `DecisionRecord`, `Session`, `RecordingHeader` with enums `AccessVerb`, `TargetKind`, `Severity`, `Phase`, `SessionPhase`, `AuthPath`. Encode list-map keys, max-items and enum declarative-validation tags for data-model.md `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.severity`, `AccessTarget.kind`, `WorkloadAccessRequest.status.amendmentApprovals`, `WorkloadAccessRequest.status.sessions`, `Session.phase`, `Session.authPath`, `WorkloadAccessPolicy.spec.allowedVerbs`
- [X] T007 [P] Create internal types mirroring T006 in pkg/apis/access/doc.go, pkg/apis/access/register.go and pkg/apis/access/types.go
- [X] T008 Create pkg/apis/access/install/install.go and pkg/apis/access/v1alpha1/doc.go, register.go, defaults.go with defaults for data-model.md `WorkloadAccessRequest.spec.duration`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowNodeTargets` (depends on T006, T007)
- [X] T009 Register the group in pkg/api/testing/install.go, pkg/controlplane/import_known_versions.go, cmd/kube-apiserver/app/aggregator.go (priority entry), pkg/kubeapiserver/default_storage_factory_builder.go, hack/lib/init.sh, pkg/kubectl/cmd/convert/import_known_versions.go, pkg/printers/internalversion/import_known_versions.go, cmd/kube-controller-manager/app/import_known_versions.go and staging/src/k8s.io/api/roundtrip_test.go (depends on T008)
- [X] T010 Run `make update` to generate deepcopy, conversion, defaulters, protobuf, openapi, declarative validation, clientset, listers, informers and applyconfigurations under staging/src/k8s.io/api/access/v1alpha1/ and staging/src/k8s.io/client-go/; never hand-edit the output (depends on T006–T009)

### Validation and shared helpers

- [X] T011 Implement static validation in pkg/apis/access/validation/validation.go (`ValidateWorkloadAccessRequest`, `...Update`, `...StatusUpdate`, `ValidateWorkloadAccessRecording`, `ValidateWorkloadAccessPolicy`) for data-model.md `WorkloadAccessRequest.spec.requester` (immutable on update), `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.duration` (the >0 and ≤8h bounds only; the policy maximum is checked in admission, T039), `WorkloadAccessRequest.spec.sessionLimit`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `AccessTarget.kind`, `AccessTarget.name`, `WorkloadAccessRequest.status.amendmentApprovals`, `WorkloadAccessRequest.status.sessions`, `WorkloadAccessRequest.status.nextSessionIndex`, `Session.id`, `Session.index`, `Session.verb`, `Session.phase`, `Session.authPath`, `Session.tokenID`, `WorkloadAccessRecording.metadata.name`, `WorkloadAccessRecording.spec.requestName`, `WorkloadAccessRecording.spec.requestUID`, `WorkloadAccessRecording.spec.sequence`, `WorkloadAccessRecording.spec.format`, `WorkloadAccessRecording.spec.header`, `WorkloadAccessRecording.spec.data`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedVerbs` and the WorkloadAccessPolicy singleton-name rule (data-model.md §4 "Validation"; message from research R14) (depends on T010)
- [X] T012 [P] Table-driven tests for T011, including declarative-validation equivalence, in pkg/apis/access/validation/validation_test.go
- [X] T013 [P] Add shared helpers and constants in pkg/apis/access/helpers.go with tests in pkg/apis/access/helpers_test.go: `IsJITNamespace` (data-model.md §7 namespace label `access.k8s.io/mode`), `IsTerminalPhase`, `IsActive(req, now)` (data-model.md `WorkloadAccessRequest.status.expirationTime`), `SameUser` (UID and username, username-only fallback with warning, research R5), `IsGrantIdentity` (group `system:workloadaccess`), plus constants for the debug namespace `workload-access-system`, node-debug labels, condition types and the reserved audience `workloadaccess.access.k8s.io`

### Registry and serving

- [X] T014 Implement the request strategy in pkg/registry/access/workloadaccessrequest/strategy.go: `PrepareForCreate` sets data-model.md `WorkloadAccessRequest.spec.requester` from the authenticated user, `WorkloadAccessRequest.status.phase` to `Pending` and `WorkloadAccessRequest.status.nextSessionIndex` to 1; `PrepareForUpdate` copies status from the old object (FR-046) and bumps generation on spec change; terminal-phase spec edits are rejected (error contract "Terminal phase edit"); a status strategy for `/status`. Tests in pkg/registry/access/workloadaccessrequest/strategy_test.go
- [X] T015 Implement storage in pkg/registry/access/workloadaccessrequest/storage/storage.go (main `REST` with short name `war`, `StatusREST`, field selectors `spec.requester.username` and `status.phase`), with a pre-update hook that returns 403 `only the requester ("<user>") may modify this request` when the caller fails `SameUser` or `IsGrantIdentity` (FR-016, research R5). Tests in pkg/registry/access/workloadaccessrequest/storage/storage_test.go (depends on T014)
- [X] T016 [P] Implement pkg/registry/access/workloadaccessrecording/strategy.go and storage/storage.go; every update fails with `workloadaccessrecordings are immutable` (data-model.md §3 WorkloadAccessRecording "Rules"). Tests alongside
- [X] T017 [P] Implement pkg/registry/access/workloadaccesspolicy/strategy.go and storage/storage.go. Tests alongside
- [X] T018 Add the gated `RESTStorageProvider` in pkg/registry/access/rest/storage_access.go (served only with the feature gate and `--runtime-config=access.k8s.io/v1alpha1=true`) and register it in pkg/controlplane/instance.go, updating pkg/controlplane/instance_test.go (depends on T015–T017)
- [X] T019 [P] Add table printers for the three kinds in pkg/printers/internalversion/printers.go with columns from contracts/kubectl-access.md (`list`), tests in pkg/printers/internalversion/printers_test.go
- [X] T020 [P] Add storage fixtures for the three resources in test/integration/etcd/data.go

### RBAC, admission and controller skeletons

- [X] T021 [P] Add feature-gated bootstrap roles from contracts/authorization-and-rbac.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (`workload-access-requester`, `workload-access-recording-reader`, `workload-access-node-approver`, aggregation into `admin` and `view`) and controller_policy.go (`system:controller:workload-access-request-controller` with status update, events, `nodes` get and cluster-scoped `delete` on `workloadaccessrequests` and `workloadaccessrecordings` for retention; `system:controller:workload-access-node-debug`), then regenerate plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*-featuregates.yaml golden files
- [X] T022 [P] Create the `WorkloadAccess` admission plugin skeleton in plugin/pkg/admission/workloadaccess/admission.go (no-op when the gate is off; wires namespace and policy listers and an in-process authorizer) and add it to the default-on list in pkg/kubeapiserver/options/plugins.go, updating pkg/kubeapiserver/options/plugins_test.go
- [X] T023 [P] Add the kube-controller-manager component config `WorkloadAccessControllerConfiguration` (retention 720h, node debug image `busybox:1.37`, notification config path, escalation contacts; contracts/configuration-and-notifications.md) in pkg/controller/workloadaccess/config/types.go, pkg/controller/workloadaccess/config/v1alpha1/{defaults.go,conversion.go,register.go}, staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go and pkg/controller/apis/config/types.go, plus flags in cmd/kube-controller-manager/app/options/workloadaccesscontroller.go; rerun `make update`
- [X] T024 Create the request controller skeleton (request informer, workqueue, injectable clock) in pkg/controller/workloadaccess/request/controller.go and its gated descriptor in cmd/kube-controller-manager/app/access.go (mirroring lifecycle.go), registered in cmd/kube-controller-manager/app/controller_descriptor.go and listed in cmd/kube-controller-manager/app/controllermanager_test.go (depends on T003, T023)

### Integration-test harness

- [X] T025 Create test/integration/workloadaccess/main_test.go and framework_test.go: start N kube-apiservers on one shared etcd with the gate, runtime config and authorization `Node,WorkloadAccess,RBAC`; a fake kubelet streaming endpoint based on the existing remotecommand test server; impersonating clients for alice/bob/carol/sam and the namespace/RoleBinding setup from quickstart.md §2

**Checkpoint**: `access.k8s.io/v1alpha1` is served, validated and stored; RBAC roles exist; user stories can start.

---

## Phase 3: User Story 1 - Request, approve and use time-bound exec access (Priority: P1) 🎯 MVP

**Goal**: File → second-person approve → plain `kubectl exec` works on covered targets → revoke/expiry
stops new sessions and closes open ones within 30 s. Non-JIT namespaces unchanged.

**Independent Test**: In a JIT namespace with no standing exec, file a request, approve as a second user,
exec into the target pod, revoke, and confirm the session closes and new sessions are refused
(quickstart.md §2 rows 1–3, 5–7, 9, 19).

### Tests for User Story 1

- [X] T026 [P] [US1] Authorizer unit tests for every row of the decision table in contracts/authorization-and-rbac.md (never `Deny`, NoOpinion for non-streaming and non-JIT, unsynced reason) in plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go
- [X] T027 [P] [US1] Coverage unit tests (pod UID mismatch after recreate, forged and dangling controller ownerReferences, Deployment→ReplicaSet→Pod chain, StatefulSet/DaemonSet/Job) in pkg/registry/access/workloadaccessrequest/sessiongate/coverage_test.go
- [X] T028 [P] [US1] Approve/revoke handler unit tests (self-approval by matching UID or username, `system:workloadaccess`/`system:serviceaccounts`/`system:nodes` rejected, generation mismatch 409 with `details.causes`, concurrent decisions → one 409) in pkg/registry/access/workloadaccessrequest/decision/approve_test.go
- [X] T029 [P] [US1] Session gate and tracker unit tests with fake storage and fake clock (reservation assigns unique id/index, 256 cap, 503 on CAS conflict, header-chunk failure → `Failed`, revoke/expiry/out-of-scope cancel, informer staleness > 20 s cancels) in pkg/registry/access/workloadaccessrequest/sessiongate/gate_test.go and tracker_test.go
- [X] T030 [P] [US1] Integration `TestRequestLifecycle` (US1 scenarios 1–5, refusal message names namespace) in test/integration/workloadaccess/lifecycle_test.go
- [X] T031 [P] [US1] Integration `TestNonJITNamespaceUnchanged` (FR-002, FR-003, US1-6) in test/integration/workloadaccess/nonjit_test.go
- [X] T032 [P] [US1] Integration `TestFailClosedBeforeSync` (FR-025) in test/integration/workloadaccess/failclosed_test.go
- [X] T033 [P] [US1] Integration `TestOwnerChainForgery` and `TestPodRecreatedSameName` (FR-026) in test/integration/workloadaccess/coverage_test.go
- [X] T034 [P] [US1] Integration `TestRevokeExpireClosesSessions` (FR-024, SC-005; real 30 s bound) in test/integration/workloadaccess/revoke_test.go

### Implementation for User Story 1

- [X] T035 [US1] Implement coverage in pkg/registry/access/workloadaccessrequest/sessiongate/coverage.go per research R8: a getter interface (live client for the gate, listers for the authorizer); Pod targets match name and data-model.md `BoundTarget.uid`; workload targets resolve the controller ownerReference chain by UID with every hop present; `BindTargets` resolves current UIDs for `AccessTarget.kind` Pod/Deployment/StatefulSet/DaemonSet/Job at approval (Node handled in T096)
- [X] T036 [US1] Implement the approve handler in pkg/registry/access/workloadaccessrequest/decision/approve.go with `GuaranteedUpdate`: phase and caller rules from contracts/api-access-v1alpha1.md "Decision handler semantics", generation binding via `WorkloadAccessDecision.observedGeneration` (409 template from the error contract), fresh policy read (FR-009), and on first approval set data-model.md `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.approval` (`ApprovalRecord.approver`, `ApprovalRecord.approvedTime`, `ApprovalRecord.approvedGeneration`), `WorkloadAccessRequest.status.approvedScope` (`ApprovedScope.targets` bound via T035, `ApprovedScope.approvedGeneration`) and `WorkloadAccessRequest.status.expirationTime`. Amendment approval is T081; node permission is T095 (depends on T035)
- [X] T037 [US1] Implement the revoke handler in pkg/registry/access/workloadaccessrequest/decision/revoke.go: Approved → Revoked, setting data-model.md `WorkloadAccessRequest.status.decision` and `WorkloadAccessRequest.status.endedTime`
- [X] T038 [US1] Expose `approve` and `revoke` as create-only subresources taking `WorkloadAccessDecision` in pkg/registry/access/workloadaccessrequest/storage/storage.go and pkg/registry/access/rest/storage_access.go (depends on T036, T037)
- [X] T039 [US1] Enforce namespace policy on request create and update in plugin/pkg/admission/workloadaccess/admission.go: data-model.md `WorkloadAccessPolicy.spec.maxDuration` against `WorkloadAccessRequest.spec.duration`, and `WorkloadAccessPolicy.spec.allowedVerbs` against `WorkloadAccessRequest.spec.verbs`; tests in plugin/pkg/admission/workloadaccess/admission_test.go
- [X] T040 [US1] Build the authorizer's informer index (Approved requests in JIT namespaces keyed by namespace + requester username, namespace lister, combined synced flag) in plugin/pkg/auth/authorizer/workloadaccess/index.go
- [X] T041 [US1] Implement the allow-or-abstain authorizer in plugin/pkg/auth/authorizer/workloadaccess/authorizer.go per the decision table in contracts/authorization-and-rbac.md, using T035 coverage over listers (depends on T040)
- [X] T042 [US1] Register authorizer type `WorkloadAccess`: allow it (at most once, no options) in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go; add the mode in pkg/kubeapiserver/authorizer/modes/modes.go; construct it next to `Node` in pkg/kubeapiserver/authorizer/reload.go and config.go; fail startup with `authorizer type "WorkloadAccess" requires feature gate WorkloadAccessRequests` in pkg/kubeapiserver/options/authorization.go; tests in modes_test.go and authorization_test.go (depends on T041)
- [X] T043 [US1] Implement the session gate in pkg/registry/access/workloadaccessrequest/sessiongate/gate.go per research R7 steps 1–4: non-JIT passthrough; consistent read; active/expiry/requester/coverage check with live reads; rate-limited `StandingAccessInJITNamespace` warning event when only standing RBAC applies; reservation in one `GuaranteedUpdate` appending to data-model.md `WorkloadAccessRequest.status.sessions` with `Session.id`, `Session.index` (from `WorkloadAccessRequest.status.nextSessionIndex`), `Session.verb`, `Session.target`, `Session.podRef`, `Session.user`, `Session.authPath` = `User`, `Session.apiServerID`, `Session.phase` = `Reserved`, `Session.startTime`; 403 at the 256 cap and 503 + `Retry-After: 1` on conflict/storage error (contracts/api-access-v1alpha1.md "Pod streaming endpoints"); audit annotations from the contract
- [X] T044 [US1] Register each session for recording before admission in pkg/registry/access/workloadaccessrequest/sessiongate/sink.go: a `RecordingSink` writing chunk 0 through the loopback client as `system:apiserver` with data-model.md `WorkloadAccessRecording.metadata.name`, `WorkloadAccessRecording.metadata.labels`, `WorkloadAccessRecording.metadata.ownerReferences`, `WorkloadAccessRecording.spec.requestName`, `WorkloadAccessRecording.spec.requestUID`, `WorkloadAccessRecording.spec.sessionID`, `WorkloadAccessRecording.spec.sequence` (0), `WorkloadAccessRecording.spec.format`, `WorkloadAccessRecording.spec.header`; on failure set `Session.phase` = `Failed` and refuse with 503 (FR-034). Streaming capture is added in T069
- [X] T045 [US1] Implement `SessionTracker` in pkg/registry/access/workloadaccessrequest/sessiongate/tracker.go per research R12 (request UID → live sessions with cancel; informer handler cancels on terminal/deleted/out-of-scope/`Terminated`; 5 s expiry ticker; 20 s staleness fail-closed), writing data-model.md `Session.phase` (`Ended`/`Terminated`), `Session.endTime` and `Session.endReason`, and sending the "session ended: …" message on the error channel
- [X] T046 [US1] Add a `SessionGate` hook to `ExecREST`, `AttachREST` and `PortForwardREST` in pkg/registry/core/pod/rest/subresources.go; construct gate and tracker with the loopback client and inject them from pkg/registry/core/rest/storage_core.go when the gate is enabled; tests in pkg/registry/core/pod/rest/subresources_test.go (depends on T043–T045)
- [X] T047 [US1] Implement expiry in pkg/controller/workloadaccess/request/expiry.go (Approved → Expired at data-model.md `WorkloadAccessRequest.status.expirationTime`, set `WorkloadAccessRequest.status.endedTime`, via `/status`) with fake-clock tests in expiry_test.go
- [X] T048 [P] [US1] Implement `kubectl access request` (flags from contracts/kubectl-access.md, `--wait`) in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go with request_test.go
- [X] T049 [P] [US1] Implement `kubectl access approve` (fetch, summary, confirm or `--yes`, send observed generation, print server message on 409) and `kubectl access revoke` in staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go and revoke.go with tests

**Checkpoint**: US1 independent test passes; T030–T034 green.

---

## Phase 4: User Story 2 - Team leads manage their team's requests (Priority: P1)

**Goal**: Namespace admins list, approve, deny and revoke their team's requests without the platform team;
requesters can withdraw with `done`.

**Independent Test**: As a user with only `admin` in namespace A, list/approve/deny/revoke in A and fail
to do any of it in B (quickstart.md §2 rows 4, 5, 8, 15).

### Tests for User Story 2

- [X] T050 [P] [US2] Deny and done handler unit tests (deny identity rules, done requester-only, grant identity rejected) in pkg/registry/access/workloadaccessrequest/decision/deny_done_test.go
- [X] T051 [P] [US2] Integration test for US2 scenarios 1–5 (list fields, approver and audit recorded, cross-namespace approve refused, stale approval 409 shows current generation, `done` revokes) in test/integration/workloadaccess/teamlead_test.go

### Implementation for User Story 2

- [X] T052 [US2] Implement the deny handler in pkg/registry/access/workloadaccessrequest/decision/deny.go: Pending → Denied with data-model.md `WorkloadAccessRequest.status.decision` and `WorkloadAccessRequest.status.endedTime`, same caller rules as approve (amendment denial is T082)
- [X] T053 [US2] Implement the done handler in pkg/registry/access/workloadaccessrequest/decision/done.go: requester only via `SameUser`, grant identities rejected, Pending/Approved → Revoked with data-model.md `WorkloadAccessRequest.status.decision` (`action=Done`) and `WorkloadAccessRequest.status.endedTime`
- [X] T054 [US2] Expose `deny` and `done` subresources in pkg/registry/access/workloadaccessrequest/storage/storage.go and pkg/registry/access/rest/storage_access.go (depends on T052, T053)
- [X] T055 [P] [US2] Implement `kubectl access list` (`--mine` via field selector `spec.requester.username`, `--state`, `-A`, columns from the contract) in staging/src/k8s.io/kubectl/pkg/cmd/access/list.go with list_test.go
- [X] T056 [P] [US2] Implement `kubectl access describe` (requester, approvals, approved scope, requested scope, sessions table, conditions, events) in staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go with describe_test.go; the diff section is added in T085
- [X] T057 [P] [US2] Implement `kubectl access deny` and `kubectl access done` in staging/src/k8s.io/kubectl/pkg/cmd/access/deny.go and done.go with tests

**Checkpoint**: US1 and US2 both pass independently.

---

## Phase 5: User Story 3 - Every session is recorded and reviewable (Priority: P1)

**Goal**: exec/attach input and output, and port-forward connection metadata, are captured into immutable
chunks; reviewers replay with original timing; recordings are protected until retention ends.

**Independent Test**: Open two concurrent sessions under one request, run distinct commands, end them,
replay each and confirm both are complete, distinct and attributed (quickstart.md §2 rows 10–12).

### Tests for User Story 3

- [X] T058 [P] [US3] Codec round-trip tests for `exec.v1` and `portforward.v1` in staging/src/k8s.io/component-helpers/auth/workloadaccess/recording_test.go
- [X] T059 [P] [US3] `StreamObserver` tests (nil observer unchanged; stdin/stdout/stderr/resize frames timestamped) in staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator_test.go
- [X] T060 [P] [US3] Port-forward relay tests (per-connection open/close, port, requestID, byte counts, no payload stored) in staging/src/k8s.io/apiserver/pkg/util/proxy/recordingportforward_test.go
- [X] T061 [P] [US3] Recording sink tests (flush at 256 KiB or 5 s, backoff, abort at 60 s or 8 MiB, gap flag and condition, final chunk) in pkg/registry/access/workloadaccessrequest/sessiongate/sink_test.go
- [X] T062 [P] [US3] Admission protection tests (recording create only by `system:apiserver`, unknown sessionID rejected, updates rejected, deletes need cluster-scoped permission, GC deletes allowed) in plugin/pkg/admission/workloadaccess/protection_test.go
- [X] T063 [P] [US3] Integration `TestConcurrentSessionsRecording` (50 sessions, SC-003) and `TestRecordingFailureTerminatesSession` (failing loopback writes, FR-034) in test/integration/workloadaccess/recording_test.go
- [X] T064 [P] [US3] Integration `TestRecordingProtection` (`view` sees session list but 403 on recordings; `admin` cannot delete; cluster operator can) in test/integration/workloadaccess/protection_test.go

### Implementation for User Story 3

- [X] T065 [P] [US3] Implement the `exec.v1` and `portforward.v1` frame encoders/decoders per contracts/recording-format.md in staging/src/k8s.io/component-helpers/auth/workloadaccess/recording.go (shared by the apiserver sink and kubectl replay; component-helpers is importable from both)
- [X] T066 [P] [US3] Add an optional `StreamObserver` option to the stream translator in staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go (nil keeps today's behaviour; research R10)
- [X] T067 [P] [US3] Implement the SPDY-terminating port-forward recording relay used through `TunnelingHandler` in staging/src/k8s.io/apiserver/pkg/util/proxy/recordingportforward.go (research R10)
- [X] T068 [US3] Route JIT sessions through the translator with observer (exec/attach) or the relay (port-forward) and refuse legacy SPDY with the 400 message from the contract, setting data-model.md `Session.phase` to `Active` on upgrade and `Failed` on upgrade failure, in pkg/registry/access/workloadaccessrequest/sessiongate/gate.go and pkg/registry/core/pod/rest/subresources.go (depends on T066, T067)
- [X] T069 [US3] Extend pkg/registry/access/workloadaccessrequest/sessiongate/sink.go to stream frames via T065 into chunks with data-model.md `WorkloadAccessRecording.spec.startOffset`, `WorkloadAccessRecording.spec.endOffset`, `WorkloadAccessRecording.spec.data`, `WorkloadAccessRecording.spec.final`; retry with backoff; abort the session at 60 s or 8 MiB unflushed (`Session.endReason` = `RecordingFailed`); patch `Session.recordingGap`, `Session.recordingChunks` and the `RecordingGap` condition in `WorkloadAccessRequest.status.conditions` (depends on T065, T068)
- [X] T070 [US3] Implement recording and request protection in plugin/pkg/admission/workloadaccess/admission.go (research R11): recording create only by `system:apiserver` with data-model.md `WorkloadAccessRecording.spec.sessionID` matching an existing session and `WorkloadAccessRecording.spec.requestUID` matching the ownerRef; no updates; deleting a recording or request requires cluster-scoped `delete` on `workloadaccessrecordings` via in-process authorize, except GC deletes after owner deletion; 403 message from the error contract, taking the retain-until time from the `access.k8s.io/retain-until` annotation when present
- [X] T071 [US3] Implement retention GC in pkg/controller/workloadaccess/request/retention.go with retention_test.go: on terminal requests set annotation `access.k8s.io/retain-until` = data-model.md `WorkloadAccessRequest.status.endedTime` + configured retention (informational only; protection never trusts it), and delete the request once that time passes so GC removes its recordings (FR-038)
- [X] T072 [P] [US3] Implement `kubectl access replay` (session list without `--session`, header, original timing, `--show-input`, port-forward table, `[recording gap]` marker) in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go with replay_test.go (depends on T065)

**Checkpoint**: US1–US3 (the P1 set) are complete; regulated design partners can evaluate.

---

## Phase 6: User Story 4 - Keep a request current during an incident (Priority: P2)

**Goal**: Narrowing takes effect immediately; widening becomes a pending amendment that needs re-approval;
open sessions on still-approved scope continue.

**Independent Test**: With an active request and an open session, add a target and extend; the session
keeps running, the new target is refused until a second user approves, then works (quickstart.md §2 row 14).

### Tests for User Story 4

- [X] T073 [P] [US4] Strategy tests for per-field intersection, `AmendmentPending`, mixed narrow/widen edits and narrowed-to-nothing in pkg/registry/access/workloadaccessrequest/strategy_amend_test.go
- [X] T074 [P] [US4] Scope diff tests in staging/src/k8s.io/component-helpers/auth/workloadaccess/diff_test.go
- [X] T075 [P] [US4] Integration `TestAmendNarrowWiden` (US4 scenarios 1–5, SC-009) in test/integration/workloadaccess/amend_test.go

### Implementation for User Story 4

- [X] T076 [P] [US4] Implement the field-level scope diff (spec vs approvedScope, `+`/`-` per field, JSON rendering truncated to 1 KiB for event notes) in staging/src/k8s.io/component-helpers/auth/workloadaccess/diff.go
- [X] T077 [US4] Implement the narrowing intersection in `PrepareForUpdate` in pkg/registry/access/workloadaccessrequest/strategy.go per data-model.md §1 "Narrowing intersection" over `ApprovedScope.targets`, `ApprovedScope.verbs`, `ApprovedScope.duration`, `ApprovedScope.sessionLimit`, setting the `AmendmentPending` entry of `WorkloadAccessRequest.status.conditions`, recomputing `WorkloadAccessRequest.status.expirationTime` and updating `WorkloadAccessRequest.status.observedGeneration`
- [X] T078 [US4] Enforce the total active-time cap on update in plugin/pkg/admission/workloadaccess/admission.go per data-model.md §1 "Total time cap" for `WorkloadAccessRequest.spec.duration`, using the policy and first approval time (error contract "Over 8h / policy max")
- [X] T079 [US4] Add the amendment path to pkg/registry/access/workloadaccessrequest/decision/approve.go: allowed while `AmendmentPending=True`, bind newly added targets, set `approvedScope` from spec, append to data-model.md `WorkloadAccessRequest.status.amendmentApprovals`, recompute `WorkloadAccessRequest.status.expirationTime` under the cap, clear `AmendmentPending`; tests in approve_test.go
- [X] T080 [US4] Add amendment denial to pkg/registry/access/workloadaccessrequest/decision/deny.go: on Approved with `AmendmentPending`, reset spec to the approved scope, clear the condition, stay Approved (data-model.md "Request state machine"); tests in deny_done_test.go
- [X] T081 [US4] Emit `RequestUpdated` (diff note via T076), `AmendmentApproved` and `AmendmentDenied` events from the request controller in pkg/controller/workloadaccess/request/events.go with events_test.go (depends on T076)
- [X] T082 [P] [US4] Implement `kubectl access amend` (add/remove target and verb, duration, session limit; reports immediate vs pending parts) in staging/src/k8s.io/kubectl/pkg/cmd/access/amend.go with amend_test.go
- [X] T083 [US4] Add the diff section to `kubectl access describe` and show the diff in `approve` (and the new diff on 409) in staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go and approve.go (depends on T076)

**Checkpoint**: US4 passes; US1–US3 still green.

---

## Phase 7: User Story 5 - One approval, one session (Priority: P2)

**Goal**: Session limits hold exactly under concurrency across API servers; namespaces can require a limit.

**Independent Test**: Policy requires a limit; request with limit 1; many concurrent attempts; exactly one
admitted (quickstart.md §2 row 13).

### Tests for User Story 5

- [X] T084 [P] [US5] Reservation tests for limit counting by phase (`Failed` excluded; an ended session does not free a slot) in pkg/registry/access/workloadaccessrequest/sessiongate/limit_test.go
- [X] T085 [P] [US5] Integration `TestSessionLimitAcrossAPIServers` (3 apiservers, 100 attempts, N ∈ {1,3}; plus 20 concurrent with N=1) in test/integration/workloadaccess/sessionlimit_test.go
- [X] T086 [P] [US5] Admission tests for `requireSessionLimit` on create and on amendments that remove the limit in plugin/pkg/admission/workloadaccess/policy_test.go

### Implementation for User Story 5

- [X] T087 [US5] Enforce data-model.md `ApprovedScope.sessionLimit` inside the reservation `GuaranteedUpdate` in pkg/registry/access/workloadaccessrequest/sessiongate/gate.go, counting sessions per data-model.md §2 "Counting for the session limit" over `Session.phase`; 403 `session limit (N) reached for request <ns>/<name>`
- [X] T088 [US5] Enforce data-model.md `WorkloadAccessPolicy.spec.requireSessionLimit` against `WorkloadAccessRequest.spec.sessionLimit` on create and update in plugin/pkg/admission/workloadaccess/admission.go (error contract "Policy requires session limit")

**Checkpoint**: SC-004 passes in 100% of runs.

---

## Phase 8: User Story 6 - Node-level debugging (Priority: P3)

**Goal**: Node targets approvable only with the cluster-scoped `nodetargets` permission; an operator-owned
debug pod gives the requester a recorded sysadmin shell and is removed within 60 s.

**Independent Test**: File a node request; namespace admin approval is refused; a node approver approves;
exec into the debug environment; revoke; debug pod is gone (quickstart.md §2 row 16).

### Tests for User Story 6

- [X] T089 [P] [US6] Node approval tests (resourceName order `<node>` → `pool:<label>` → any, recorded basis, error message) in pkg/registry/access/workloadaccessrequest/decision/node_test.go
- [X] T090 [P] [US6] Node-debug controller tests (pod spec matches kubectl `ProfileSysadmin` security fields, deletion on terminal/out-of-scope/cordon/delete/UID change, `NodeDebugReady=False` when the namespace is missing or not privileged) in pkg/controller/workloadaccess/nodedebug/controller_test.go
- [X] T091 [P] [US6] Integration `TestNodeTargetApprovalAndDebugPod` (US6 scenarios 1–6) in test/integration/workloadaccess/node_test.go

### Implementation for User Story 6

- [X] T092 [US6] Add the Node cross-field rules for data-model.md `AccessTarget.kind` (Node) and `AccessTarget.name` (node-name validation) with `WorkloadAccessRequest.spec.verbs` in pkg/apis/access/validation/validation.go (error contract "Node + portforward"), with cases in validation_test.go
- [X] T093 [US6] Reject node targets unless the namespace is JIT and data-model.md `WorkloadAccessPolicy.spec.allowNodeTargets` permits them in plugin/pkg/admission/workloadaccess/admission.go
- [X] T094 [US6] Add the node-approval check to pkg/registry/access/workloadaccessrequest/decision/approve.go (in-process authorize verb `approve` on cluster-scoped `nodetargets`, research R9 order), recording data-model.md `ApprovalRecord.nodeApprovalBasis` and binding the Node UID into `BoundTarget.uid`; pass the authorizer in from pkg/registry/access/rest/storage_access.go
- [X] T095 [US6] Extend pkg/registry/access/workloadaccessrequest/sessiongate/coverage.go so a pod in `workload-access-system` with the node-debug labels maps to its request's Node target, unusable when the node is cordoned, deleted or UID-changed
- [X] T096 [US6] Accept node-debug pods (exec/attach only) in plugin/pkg/auth/authorizer/workloadaccess/authorizer.go and index.go and in pkg/registry/access/workloadaccessrequest/sessiongate/gate.go (depends on T095)
- [X] T097 [US6] Implement the node-debug controller in pkg/controller/workloadaccess/nodedebug/controller.go and podspec.go: one pod per (request, node) in `workload-access-system` with labels and name from data-model.md §6 "Node debug environment", spec per research R9 with the configured image, delete within 60 s (informer + 15 s resync), `NodeDebugReady` condition via `/status`; no Pod Security changes (FR-031)
- [X] T098 [US6] Register the gated node-debug controller descriptor in cmd/kube-controller-manager/app/access.go and cmd/kube-controller-manager/app/controller_descriptor.go (depends on T097)
- [X] T099 [P] [US6] Implement `kubectl access exec NAME --node NODE` (find debug pod by labels, wait on `NodeDebugReady`, exec) in staging/src/k8s.io/kubectl/pkg/cmd/access/exec.go with exec_test.go

**Checkpoint**: SC-007 node cases pass.

---

## Phase 9: User Story 7 - Terminal services act for an engineer (Priority: P3)

**Goal**: A per-request grant credential opens sessions only within the request's live approved scope and
is useless for anything else.

**Independent Test**: Mint a credential; open a session; confirm it cannot read secrets, create pods or
act on requests; revoke and see the session close within 30 s; extend and see the credential keep working
(quickstart.md §2 row 17).

### Tests for User Story 7

- [X] T100 [P] [US7] Claims, generator and validator tests (issuer, reserved audience, `exp` cap, no embedded scope) in pkg/serviceaccount/workloadaccess/token_test.go
- [X] T101 [P] [US7] Authenticator scoping tests (only pod streaming connects in the token namespace or `workload-access-system` authenticate; everything else unauthenticated) in pkg/serviceaccount/workloadaccess/authenticator_test.go
- [X] T102 [P] [US7] Table test that every write path (main update, approve, deny, revoke, done, token) rejects `system:workloadaccess` callers in pkg/registry/access/workloadaccessrequest/grantidentity_test.go
- [X] T103 [P] [US7] Integration `TestGrantCredentialScope` (US7 scenarios 1–5) in test/integration/workloadaccess/grant_test.go

### Implementation for User Story 7

- [X] T104 [P] [US7] Implement claims, generator (existing SA token signer, including external signer) and validator per contracts/grant-credential.md in pkg/serviceaccount/workloadaccess/claims.go, generator.go and validator.go
- [X] T105 [US7] Implement the token authenticator producing the user, groups and extra from contracts/grant-credential.md in pkg/serviceaccount/workloadaccess/authenticator.go (depends on T104)
- [X] T106 [US7] Wire the authenticator in pkg/kubeapiserver/authenticator/config.go and fail startup when `--api-audiences` contains `workloadaccess.access.k8s.io` in pkg/kubeapiserver/options/authentication.go with authentication_test.go (depends on T105)
- [X] T107 [US7] Implement the `token` subresource in pkg/registry/access/workloadaccessrequest/token/rest.go (requester only, Approved only, `expirationSeconds` clamped per contracts/api-access-v1alpha1.md, `GrantIssued` event with tokenID and expiry only, data-model.md §5) and expose it in storage.go and pkg/registry/access/rest/storage_access.go (depends on T104)
- [X] T108 [US7] Treat grant identities as the requester only for the referenced request UID in plugin/pkg/auth/authorizer/workloadaccess/authorizer.go and pkg/registry/access/workloadaccessrequest/sessiongate/gate.go, setting data-model.md `Session.authPath` = `GrantCredential` and `Session.tokenID`, plus the `access.k8s.io/auth-path` audit annotation
- [X] T109 [P] [US7] Implement `kubectl access token` (stdout only, `--expiration`) in staging/src/k8s.io/kubectl/pkg/cmd/access/token.go with token_test.go

**Checkpoint**: Grant credential is scoped and live-checked; SC-005 holds for credential sessions.

---

## Phase 10: User Story 8 - Notifications and fast escalation for sev1 (Priority: P3)

**Goal**: All lifecycle and session events are visible via `kubectl access watch` and an optional hook;
sev1 requests escalate after 10 minutes without ever being approved by the system.

**Independent Test**: File a sev1 request and leave it; after 10 minutes an escalation event and hook
notification exist and the request is still Pending (quickstart.md §2 row 18).

### Tests for User Story 8

- [X] T110 [P] [US8] Escalation tests with fake clock (fires once, never changes phase) in pkg/controller/workloadaccess/request/escalation_test.go
- [X] T111 [P] [US8] Notifier tests (allow-listed payload with no recording data, tokens, token IDs, groups or extra; backoff up to 5 min then drop + metric) in pkg/controller/workloadaccess/request/notifier_test.go
- [X] T112 [P] [US8] Integration `TestEscalationNeverApproves` and `TestNotificationPayloadAllowList` in test/integration/workloadaccess/notify_test.go

### Implementation for User Story 8

- [X] T113 [US8] Emit `Filed`, `Approved`, `Denied`, `Revoked`, `Done` and `Expired` events (`events.k8s.io/v1`, `regarding` = request) in pkg/controller/workloadaccess/request/events.go
- [X] T114 [US8] Emit `SessionStarted`, `SessionEnded` and `RecordingGap` events from the apiserver with a loopback event recorder in pkg/registry/access/workloadaccessrequest/sessiongate/events.go, called from gate.go, tracker.go and sink.go
- [X] T115 [US8] Implement sev1 escalation in pkg/controller/workloadaccess/request/escalation.go: a Pending `sev1` request older than 10 min without `Escalated` gets the `Escalated` condition, event and hook notification; phase is never changed (FR-014, FR-049)
- [X] T116 [US8] Implement the notification hook in pkg/controller/workloadaccess/request/notifier.go (kubeconfig from `--workload-access-notification-config`, `WorkloadAccessNotification` payload from the allow-list in contracts/configuration-and-notifications.md, escalation contacts, at-least-once delivery) and feed it from events.go (depends on T113)
- [X] T117 [P] [US8] Implement `kubectl access watch [NAME]` over events with `regarding.kind=WorkloadAccessRequest` in staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go with watch_test.go

**Checkpoint**: All user stories independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, e2e, verification and the final quickstart run.

- [X] T118 [P] Add ALPHA metrics from research R17 (`workload_access_active_sessions`, `workload_access_recorded_bytes_total`, `workload_access_session_refusals_total`, `workload_access_recording_flush_failures_total`) in pkg/registry/access/workloadaccessrequest/sessiongate/metrics.go and (`workload_access_requests_total`, `workload_access_approval_latency_seconds`) in pkg/controller/workloadaccess/request/metrics.go (FR-051)
- [X] T119 [P] Add e2e coverage for the real-kubelet path and node debug, tagged `[Feature:WorkloadAccessRequests] [FeatureGate:WorkloadAccessRequests] [Alpha]`, in test/e2e/auth/workload_access.go
- [X] T120 [P] Add a randomized authorizer test asserting the authorizer never returns `Deny` and never allows anything but the three streaming subresources (FR-003, SC-007) in plugin/pkg/auth/authorizer/workloadaccess/authorizer_fuzz_test.go
- [X] T121 Run `make update` and confirm a clean tree, then `make verify` (boilerplate, gofmt, golint, typecheck, codegen, api-lint, featuregates, RBAC golden files) and fix findings in the offending source files
- [X] T122 Run quickstart.md §1 (unit and integration), §2 (manual local-up-cluster table) and §3 (disable/rollback) against the tree and record results in specs/001-jit-workload-access/quickstart.md only if a step's expected output changed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. T010 (`make update`) gates everything
  that uses generated clients; T023 reruns `make update` for component config.
- **User stories (Phase 3–10)**: depend on Foundational.
- **Polish (Phase 11)**: depends on the stories being shipped.

### User Story Dependencies

- **US1 (P1)**: Foundational only. Provides approve/revoke, authorizer, gate, tracker and chunk-0 registration.
- **US2 (P1)**: Foundational; testable alone via the API. Its kubectl commands are more useful with US1's `request`/`approve`.
- **US3 (P1)**: needs US1's gate and sink (T043–T046).
- **US4 (P2)**: needs US1 approve (T036) and US2 deny (T052); T083 extends US2's describe.
- **US5 (P2)**: needs US1's reservation (T043). Its integration test benefits from US3 recording but does not require it.
- **US6 (P3)**: needs US1 (approve, coverage, authorizer, gate) and US3 (sessions must be recorded).
- **US7 (P3)**: needs US1 (authorizer, gate) and US2 (done/deny paths for the rejection table).
- **US8 (P3)**: needs the request controller skeleton (T024); T114 touches US1/US3 gate, tracker and sink files.

### Within Each User Story

- Tests first (they should fail), then handlers/strategy, then wiring into storage/apiserver, then kubectl.
- Tasks editing the same file are sequential even across stories: strategy.go (T014 → T077),
  approve.go (T036 → T079 → T094), deny.go (T052 → T080), admission.go (T039 → T070 → T078 → T088 → T093),
  gate.go (T043 → T068 → T087 → T096 → T108), sink.go (T044 → T069), coverage.go (T035 → T095),
  storage.go (T015 → T038 → T054 → T107), events.go (T081 → T113 → T116), describe.go (T056 → T083),
  approve kubectl (T049 → T083).

### Parallel Opportunities

- Setup: T003, T004 in parallel with T001.
- Foundational: T006/T007 together; after T010: T012, T013, T016, T017, T019, T020, T021, T022, T023 in parallel.
- Each story's test tasks marked [P] run together.
- kubectl subcommands (T048, T049, T055–T057, T072, T082, T099, T109, T117) are separate files and can run alongside server work.
- Staging pieces for US3 (T065, T066, T067) run in parallel; T104 for US7 can start any time after Foundational.
- After US1, US2/US3/US5 can proceed in parallel by different people; US6/US7/US8 after their prerequisites.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Authorizer unit tests in plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go"
Task: "Coverage unit tests in pkg/registry/access/workloadaccessrequest/sessiongate/coverage_test.go"
Task: "Approve/revoke tests in pkg/registry/access/workloadaccessrequest/decision/approve_test.go"
Task: "Integration TestRequestLifecycle in test/integration/workloadaccess/lifecycle_test.go"
Task: "Integration TestNonJITNamespaceUnchanged in test/integration/workloadaccess/nonjit_test.go"

# kubectl alongside server work:
Task: "kubectl access request in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go"
Task: "kubectl access approve/revoke in staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go, revoke.go"
```

## Parallel Example: User Story 3

```bash
Task: "Recording codec in staging/src/k8s.io/component-helpers/auth/workloadaccess/recording.go"
Task: "StreamObserver in staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go"
Task: "Port-forward relay in staging/src/k8s.io/apiserver/pkg/util/proxy/recordingportforward.go"
```

## Parallel Example: User Story 7

```bash
Task: "Claims/generator/validator in pkg/serviceaccount/workloadaccess/"
Task: "kubectl access token in staging/src/k8s.io/kubectl/pkg/cmd/access/token.go"
Task: "Integration TestGrantCredentialScope in test/integration/workloadaccess/grant_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup, Phase 2 Foundational.
2. Phase 3 (US1). Stop and run its independent test plus T030–T034.
3. Note: US1 alone registers every session (chunk 0) and fails closed, but captures no stream content.
   Do not offer it to regulated partners until US3 lands. The shippable Alpha minimum is US1 + US2 + US3 (all P1).

### Incremental Delivery (matches plan.md delivery slices)

1. Slice 1–2: Setup, Foundational, US2 handlers and RBAC.
2. Slice 3: US1 authorizer/gate/tracker, US3 recording, US5 limits.
3. Slice 4: request controller work (expiry, retention, US4 events, US8).
4. Slice 5: US7 grant credentials.
5. Slice 6: US6 node targets.
6. Slice 7: remaining kubectl, e2e, Polish.

### Parallel Team Strategy

After Foundational: one person on authorizer/gate (US1→US5), one on recording (US3 staging pieces first),
one on decision handlers and amendments (US2→US4), one on kubectl. US6/US7/US8 follow.

---

## Notes

- Decisions made while generating tasks (no one was available to ask):
  - Tests are included (see header).
  - Shared recording codec and scope diff go in `staging/src/k8s.io/component-helpers/auth/workloadaccess/`,
    because both kube-apiserver (`pkg/`) and kubectl (staging) need them and kubectl must not import `pkg/`.
  - Request lifecycle events (`Filed`, `RequestUpdated`, …) are emitted by the KCM request controller from
    informer deltas; session events are emitted by kube-apiserver, which owns the sessions.
  - Retention protection in admission requires the cluster-scoped `delete` permission for every early
    delete; the KCM-written `access.k8s.io/retain-until` annotation only feeds the error message, since
    the apiserver does not know the KCM retention flag.
  - The total-time cap (FR-021) is checked in admission rather than the strategy because it needs the policy.
  - All bootstrap ClusterRoles land in Foundational (T021) to avoid churning the golden files per story.
- Decisions made during implementation (no one was available to ask):
  - The feature gate is introduced at 1.38, not 1.39: `DefaultKubeBinaryVersion` in this tree is 1.38, so a
    1.39 gate could not be enabled. `prerelease-lifecycle-gen` uses `introduced=1.38` to match.
  - Validation is handwritten only (`+k8s:validation-gen=false` on `pkg/apis/access/v1alpha1`); there is no
    declarative-validation equivalence test (T012).
  - The built-in authorizer type `WorkloadAccess` must be named `workloadaccess` in an
    `AuthorizationConfiguration`, like every other built-in type; contracts/authorization-and-rbac.md was
    updated. The staging config validation needed no change, since the generic once/no-options rule applies.
  - The session gate tells standing RBAC from a JIT grant by re-authorizing with the `WorkloadAccess`
    authorizer bypassed through a context key, so it never trusts the authorizer's cache.
  - The session tracker polls each request with live sessions every 5 s with a live read instead of using
    an informer (deviates from research R12); a request that cannot be read for 20 s closes its sessions
    (`ViewStale`), which keeps the fail-closed bound.
  - Sessions in JIT namespaces always stream through the API server, even when the kubelet supports
    websockets, because only the API server can record them. Legacy SPDY clients get 400 with an upgrade hint.
  - A header-chunk failure marks the session `Failed` without a `RecordingGap`, since nothing was streamed.
  - Request deletion is free while no session was ever started; otherwise it needs the cluster-scoped
    `delete` on `workloadaccessrecordings`.
  - The token subresource is served only when the API server has a service account issuer (same rule as
    `serviceaccounts/token`).
  - Node-debug pods set `automountServiceAccountToken: false` on top of the kubectl sysadmin profile; Windows
    nodes report `NodeUnavailable`.
  - The pod-level debug RBAC role `system:controller:workload-access-node-debug` is not bound by default;
    the operator binds it in `workload-access-system` (quickstart.md).
  - Notifications dropped after the 5-minute retry window or on a full queue increment an extra ALPHA metric
    `workload_access_notifications_dropped_total`.
- [P] tasks touch different files and have no incomplete dependencies.
- Commit after each task or logical group; squash review fixes into the commit they fix (AGENTS.md).
