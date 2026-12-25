---

description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md and research.md (D19) require unit, roundtrip/fuzz, integration and one e2e test, and SC-006 needs gate-on/off regression runs. Tests are non-trivial behaviour tests only (AGENTS.md).

**Organization**: Grouped by user story. Stories are P1 (US1, US2), P2 (US3-US6), P3 (US7, US8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: US1..US8, user-story phases only
- Paths are relative to the repo root. `specs/001-jit-workload-access/` is abbreviated `$SPEC`.

## Repo rules that apply to every task

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*` or `generated.pb.go`; run `make update`. Never run `go mod tidy`.
- `staging/` must not import `k8s.io/kubernetes`.
- Field constraints live in `$SPEC/data-model.md`; tasks cite `data-model.md` `Entity.field` instead of restating them.
- Error messages follow the shapes in `$SPEC/contracts/rest-api.md`.

## Phase 1: Setup

- [ ] T001 Add feature gate `WorkloadAccessRequests` (Alpha 1.39, default off) in `pkg/features/kube_features.go` and `pkg/features/versioned_kube_features.go`, then regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `make update`
- [ ] T002 [P] Create package skeletons with `doc.go` and OWNERS where precedent exists (copy the `lifecycle`/`evictionrequest` layout): `staging/src/k8s.io/api/access/v1alpha1/`, `pkg/apis/access/{,v1alpha1,validation,install}/`, `pkg/registry/access/`, `pkg/workloadaccess/{session,recorder,hook}/`, `pkg/controller/workloadaccess/`, `plugin/pkg/auth/authorizer/workloadaccess/`, `plugin/pkg/admission/workloadaccess/`, `staging/src/k8s.io/kubectl/pkg/cmd/access/`, `test/integration/workloadaccess/`
- [ ] T003 [P] Add shared constants (label `access.k8s.io/mode=jit`, `access.k8s.io/request|session|user-uid` labels, credential issuer `kubernetes.io/workload-access`, extra key `authentication.k8s.io/workload-access-request`, chunk size 256 KiB, staleness 5 s, watchdog 20 s, CAS retries 10) in `pkg/workloadaccess/constants.go`

---

## Phase 2: Foundational (blocks all stories)

**Purpose**: API group, storage, validation, strategy and the shared session registry that every story builds on.

- [ ] T004 Define public v1alpha1 types `WorkloadAccessRequest`, `WorkloadAccessPolicy`, `WorkloadAccessRecording`, `WorkloadAccessApproval`, `WorkloadAccessCredentialRequest`, `Session` in `staging/src/k8s.io/api/access/v1alpha1/types.go` with `register.go`, following `$SPEC/data-model.md` field names and tags
- [ ] T005 Define internal types and `register.go` in `pkg/apis/access/types.go`; add `install/install.go`, `v1alpha1/{register.go,defaults.go}` (defaults: `WorkloadAccessRequest.duration`, `WorkloadAccessPolicy.allowNodeTargets` per data-model.md)
- [ ] T006 Register the group in the API install paths (`pkg/api/legacyscheme` consumers, `pkg/controlplane/apiserver/` storage provider list, `pkg/controlplane/instance.go`), gated by `WorkloadAccessRequests` and `--runtime-config=access.k8s.io/v1alpha1`
- [ ] T007 Run `make update` to generate deepcopy, conversion, defaults, protobuf, clientset/listers/informers/applyconfigurations, OpenAPI and discovery under `staging/src/k8s.io/client-go/*/access/` and `api/`; commit generated output unedited
- [ ] T008 [P] Validation for requests in `pkg/apis/access/validation/validation.go`, implementing constraints from data-model.md `WorkloadAccessRequest.targets`, `WorkloadAccessRequest.verbs`, `WorkloadAccessRequest.duration`, `WorkloadAccessRequest.maxSessions`, `WorkloadAccessRequest.reason`, `WorkloadAccessRequest.incidentRef`, `WorkloadAccessRequest.severity`; error text per `$SPEC/contracts/rest-api.md` (portforward with Node, duration over limit)
- [ ] T009 [P] Validation for policy in `pkg/apis/access/validation/policy.go`, implementing data-model.md `WorkloadAccessPolicy.name`, `WorkloadAccessPolicy.maxDuration`, `WorkloadAccessPolicy.requireSessionLimit`, `WorkloadAccessPolicy.allowedVerbs`, `WorkloadAccessPolicy.allowNodeTargets` (reject values looser than hard limits)
- [ ] T010 [P] Validation for recordings and session status in `pkg/apis/access/validation/recording.go`, implementing data-model.md `WorkloadAccessRecording.events`, `WorkloadAccessRecording.sessionID`, `WorkloadAccessRecording.sequence`, `WorkloadAccessRecording.final`, `WorkloadAccessRequest.sessions`, `Session.id`, `Session.closeReason`, `WorkloadAccessRequest.nextSessionID` (monotonic), plus the immutability and ~256 KiB size bound on `WorkloadAccessRecording`
- [ ] T011 [P] API roundtrip and fuzz coverage: add the group to `pkg/api/testing/` fuzzer funcs and `staging/src/k8s.io/api/roundtrip_test.go` testdata (generated under `staging/src/k8s.io/api/testdata/` by `make update`); unit tests for T008-T010 in `pkg/apis/access/validation/*_test.go`
- [ ] T012 Generic-registry storage and strategies for the three resources in `pkg/registry/access/{workloadaccessrequest,workloadaccesspolicy,workloadaccessrecording}/` and `pkg/registry/access/rest/storage_access.go`: main resource drops `status` writes (FR-043), sets `WorkloadAccessRequest.requester` on create from request context and rejects its change (FR-001), recomputes `WorkloadAccessRequest.specHash` on every spec change, and `/status` subresource
- [ ] T013 [P] Session registry core in `pkg/workloadaccess/session/registry.go`: informer-fed cache of requests and namespace labels, `Active(request, now)` evaluation (approved ∧ now < approvedAt + effective duration ∧ not revoked), staleness tracking (5 s bound, 20 s watchdog), fail-closed on unknown state (FR-018)
- [ ] T014 [P] Effective-access helper `status.approved ∩ spec` (research D2) in `pkg/workloadaccess/session/effective.go`, including pod-to-target coverage for Pod and workload owners (Deployment, StatefulSet, DaemonSet, Job) with future pods covered; unit tests in `effective_test.go` and `registry_test.go`
- [ ] T015 [P] Registry unit tests (create sets requester, status writes dropped, specHash changes, requester immutable) in `pkg/registry/access/workloadaccessrequest/strategy_test.go`
- [ ] T016 Add integration test harness (single API server with gate and runtime-config, authorization config with `WorkloadAccess` first) in `test/integration/workloadaccess/main_test.go` and `util.go`

**Checkpoint**: group served, objects can be created and validated, registry can answer "is this request active".

---

## Phase 3: User Story 1 - Four-eyes emergency shell access (P1) 🎯 MVP

**Goal**: File, approve (different human), exec with ordinary kubectl, revoke/expire closes access.

**Independent Test**: In a JIT namespace without standing exec: exec refused; approve as second user, exec works; revoke, open session closes within 30 s and new exec refused. (`$SPEC/quickstart.md` §1)

### Tests for US1

- [ ] T017 [P] [US1] Approval rules unit tests (self-approval, service account, system identity, stale `observedSpecHash`, deny) in `pkg/registry/access/workloadaccessrequest/approval_test.go`
- [ ] T018 [P] [US1] Authorizer table tests per `$SPEC/contracts/authz-and-credential.md` (unlabelled namespace, stale cache, wrong verb, uncovered pod, expired, denied, non-requester ⇒ NoOpinion) in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`
- [ ] T019 [P] [US1] Controller sync tests (conditions Pending/Approved/Denied/Active/Expired/Revoked, `endedAt` set once) in `pkg/controller/workloadaccess/controller_test.go`
- [ ] T020 [US1] Integration tests in `test/integration/workloadaccess/approval_test.go`, `exec_test.go`, `revoke_test.go`: acceptance scenarios 1-7 of US1, revocation closing a live session ≤ 30 s, expiry with the controller stopped (research D19)

### Implementation for US1

- [ ] T021 [US1] `approval` subresource REST in `pkg/registry/access/workloadaccessrequest/approval.go`: RBAC verb `approve`; reject same UID, service accounts and `system:` identities, stale hash (409), write `status.approval` and `status.approved`; applies policy (FR-006) with messages from `$SPEC/contracts/rest-api.md`
- [ ] T022 [US1] `revoke` subresource REST in `pkg/registry/access/workloadaccessrequest/revoke.go`: approver/admin via RBAC verb `revoke`, requester allowed through the authorizer (`done`, FR-014); sets Revoked condition and `endedAt`
- [ ] T023 [US1] Namespace policy enforcement on create/update/approval in `pkg/registry/access/workloadaccessrequest/policy.go` (FR-006; reads `WorkloadAccessPolicy.maxDuration`, `.allowedVerbs`, `.requireSessionLimit`, `.allowNodeTargets` as defined in data-model.md)
- [ ] T024 [US1] Allow-only authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` using T013/T014: Allow requester for covered `create|get` on `pods/exec|attach|portforward`, annotate the context with the request ref, otherwise NoOpinion; never Deny non-credential users (FR-019)
- [ ] T025 [US1] Register mode `WorkloadAccess` in `pkg/kubeapiserver/authorizer/config.go` and `pkg/kubeapiserver/authorizer/modes/modes.go`; fail startup when the gate is on and it is not first in the chain; wire into `staging/src/k8s.io/apiserver` authorization-config validation if required
- [ ] T026 [US1] Minimal `CONNECT` admission plugin in `plugin/pkg/admission/workloadaccess/admission.go`: re-evaluate request state from a quorum read, refuse with `cannot determine state of workload access request <name>; refusing` when unknown; register in `pkg/kubeapiserver/options/plugins.go`; session CAS is added in US3
- [ ] T027 [US1] Live-revocation loop in `pkg/workloadaccess/session/cancel.go`: per-API-server registry of open sessions keyed by request, cancelled on informer revoke/target/verb removal and by local end-time timers (D10); hook into pod `exec|attach|portforward` handlers via `pkg/registry/core/pod/rest/` when gated
- [ ] T028 [US1] Controller skeleton in `pkg/controller/workloadaccess/controller.go`: conditions, expiry bookkeeping, `endedAt`; register in `cmd/kube-controller-manager/app/controller_descriptor.go`, `cmd/kube-controller-manager/app/workloadaccess.go`, `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` (gate-guarded)
- [ ] T029 [US1] Metrics `workload_access_requests_total` and `workload_access_approval_duration_seconds` in `pkg/controller/workloadaccess/metrics.go` (`$SPEC/contracts/events-and-hook.md`)
- [ ] T030 [US1] Events `Filed`, `Approved`, `Denied`, `Revoked`, `Expired` emitted by the registry and controller in `pkg/controller/workloadaccess/events.go` (FR-037)
- [ ] T031 [US1] Audit annotations `access.k8s.io/request|approver|session` set by the admission plugin (FR-040) in `plugin/pkg/admission/workloadaccess/audit.go`
- [ ] T032 [P] [US1] kubectl `request`, `list`, `describe`, `approve`, `deny`, `revoke`, `done`, `watch` in `staging/src/k8s.io/kubectl/pkg/cmd/access/*.go`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` only when `KUBECTL_ACCESS=1`; exit codes and flags per `$SPEC/contracts/kubectl-access.md`
- [ ] T033 [P] [US1] kubectl unit tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/*_test.go` (command absent without env var, flags, exit code 2 on refusal)
- [ ] T034 [US1] Alpha-gated e2e `[Feature:WorkloadAccessRequests]` (request→approve→exec→revoke) in `test/e2e/auth/workload_access.go`

**Checkpoint**: US1 works end to end; this is the MVP.

---

## Phase 4: User Story 2 - Recorded and attributable sessions (P1)

**Goal**: Every admitted session is recorded and replayable; recording failure fails closed.

**Independent Test**: Exec, type commands, close; replay matches typed/printed content. (`$SPEC/quickstart.md` §2)

### Tests for US2

- [ ] T035 [P] [US2] Recorder unit tests (256 KiB chunking, per-session/per-request bounds, async flush, failure closes session, unique chunk names) in `pkg/workloadaccess/recorder/recorder_test.go`
- [ ] T036 [P] [US2] Broker unit tests (stdin/stdout/stderr/resize separation over SPDY and WebSocket, port-forward emits open/close/ports/bytes only) in `pkg/registry/core/pod/rest/broker_test.go`
- [ ] T037 [US2] Integration tests in `test/integration/workloadaccess/recording_test.go`: content and timing, two simultaneous sessions without interleaving, recording storage failure refusing a new session (503) and closing a running one, audit event fields

### Implementation for US2

- [ ] T038 [US2] Recording storage in `pkg/registry/access/workloadaccessrecording/`: create only by the recorder identity, never updated, ownerReference to request and labels per data-model.md `WorkloadAccessRecording.metadata`; read-only for users
- [ ] T039 [US2] Recorder in `pkg/workloadaccess/recorder/recorder.go`: chunking, offsets, async writes with bounded queue, `final` chunk, bytes accounting into `WorkloadAccessRequest.recordedBytes`, operator-configurable limits (defaults 64 MiB/session, 256 MiB/request) via apiserver options in `pkg/controlplane/apiserver/options/`
- [ ] T040 [US2] Stream broker in `pkg/registry/core/pod/rest/broker.go`: terminate client streams with `k8s.io/cri-streaming` server code and re-originate to the kubelet with `client-go/tools/remotecommand`; used only when the admission annotation marks a JIT session; ordinary sessions untouched (SC-006)
- [ ] T041 [US2] Port-forward capture (open/close times, ports, byte counts, no payload) in `pkg/registry/core/pod/rest/portforward_broker.go`
- [ ] T042 [US2] Session lifecycle accounting via `sessions` subresource in `pkg/registry/access/workloadaccessrequest/sessions.go`: start (append `Session`, set `startedAt`), flush counters, close with `Session.closeReason` values from data-model.md; system identities only; honour `WorkloadAccessRequest.sessions` cap
- [ ] T043 [US2] Extend admission so session start fails when the recorder cannot start (503 message per `$SPEC/contracts/rest-api.md`) in `plugin/pkg/admission/workloadaccess/admission.go`
- [ ] T044 [US2] `replay` subresource in `pkg/registry/access/workloadaccessrequest/replay.go` streaming ordered chunks, and `kubectl access replay NAME [--session N]` with original timing in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` (+ test)
- [ ] T045 [US2] Metrics `workload_access_active_sessions`, `workload_access_recording_bytes_total`, `workload_access_session_admission_duration_seconds` in `pkg/workloadaccess/session/metrics.go`; benchmark p95 added overhead < 250 ms (SC-009) in `test/integration/workloadaccess/latency_test.go`

**Checkpoint**: US1 + US2 satisfy the core compliance purpose.

---

## Phase 5: User Story 3 - Single-session approvals (P2)

**Goal**: Session limit holds under concurrency and across API servers.

**Independent Test**: Policy requires limit; request with limit 1; second session refused, including two simultaneous. (`$SPEC/quickstart.md` §3)

- [ ] T046 [P] [US3] CAS and limit unit tests (conflict retry with jitter up to 10, limit N, ID uniqueness) in `plugin/pkg/admission/workloadaccess/cas_test.go`
- [ ] T047 [US3] Integration test: two API servers on one etcd, 50 parallel attempts against limit N admit ≤ N, IDs unique, in `test/integration/workloadaccess/limit_test.go`
- [ ] T048 [US3] Session CAS in `plugin/pkg/admission/workloadaccess/cas.go` via `sessions` subresource on a quorum read: check `WorkloadAccessRequest.maxSessions`, allocate `WorkloadAccessRequest.nextSessionID`, bump `sessionsAdmitted` and start the recording in one write; refusal text `session limit 1 reached for request <name>`
- [ ] T049 [US3] Policy `requireSessionLimit` enforced at create/approve (extends T023) and metric `workload_access_session_admission_conflicts_total` in `pkg/workloadaccess/session/metrics.go`

---

## Phase 6: User Story 4 - Adjust a request mid-incident (P2)

**Goal**: Reductions immediate, expansions inert until approved by another user.

**Independent Test**: Add target and extend duration; original access intact; additions inert until approval. (`$SPEC/quickstart.md` §4)

- [ ] T050 [P] [US4] Strategy matrix unit tests (each reduction and each expansion in FR-011/FR-012, `approved ∩ spec`) in `pkg/registry/access/workloadaccessrequest/update_test.go`
- [ ] T051 [P] [US4] Controller tests for `pendingExpansion` diff computation in `pkg/controller/workloadaccess/expansion_test.go`
- [ ] T052 [US4] Update semantics in `pkg/registry/access/workloadaccessrequest/strategy.go`: recompute `WorkloadAccessRequest.specHash`, keep expansions in `spec` but inert, apply policy and limits as for new requests (FR-013), never interrupt open sessions
- [ ] T053 [US4] Controller computes `WorkloadAccessRequest.pendingExpansion` and emits `RequestUpdated` (field-level diff) and `ExpansionApproved` in `pkg/controller/workloadaccess/expansion.go`
- [ ] T054 [US4] Approval of expansions through the existing `approval` subresource (re-approve updates `approved` and `approval.specHash`) in `pkg/registry/access/workloadaccessrequest/approval.go`
- [ ] T055 [US4] `kubectl access request --update` and pending diff in `describe` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{request,describe}.go`
- [ ] T056 [US4] Integration test in `test/integration/workloadaccess/update_test.go` (open session survives update; expansion inert; approve activates; stale approval rejected)

---

## Phase 7: User Story 5 - Terminal-service credentials (P2)

**Goal**: A token that identifies the requester/request, grants nothing by itself, and is refused for everything but sessions.

**Independent Test**: Mint, open session, revoke, refused immediately; `get pods` refused. (`$SPEC/quickstart.md` §5)

- [ ] T057 [P] [US5] Authenticator tests (expiry `approvedAt + 8h`, wrong issuer, not accepted as service-account token, extra key set) in `pkg/kubeapiserver/authenticator/workloadaccess_test.go`
- [ ] T058 [P] [US5] Credential-guard authorizer tests (Deny anything but session verbs, Deny on unknown state, impersonate denied) in `plugin/pkg/auth/authorizer/workloadaccess/credential_test.go`
- [ ] T059 [US5] `credential` subresource in `pkg/registry/access/workloadaccessrequest/credential.go`: caller UID must equal `WorkloadAccessRequest.requester` UID and request Active, else 403; signs JWT with claims per data-model.md "Grant credential"; audited (FR-036)
- [ ] T060 [US5] Token authenticator in `pkg/kubeapiserver/authenticator/workloadaccess.go` wired in `config.go`: user = requester plus extra `authentication.k8s.io/workload-access-request`
- [ ] T061 [US5] Credential guard inside the authorizer (`plugin/pkg/auth/authorizer/workloadaccess/credential.go`) and admission CAS support for `viaCredential` sessions in `plugin/pkg/admission/workloadaccess/admission.go`
- [ ] T062 [US5] `kubectl access credential NAME` in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go` (+ test)
- [ ] T063 [US5] Integration test in `test/integration/workloadaccess/credential_test.go`: extension needs no new token, revoke refuses immediately, other operations forbidden, non-requester cannot mint

---

## Phase 8: User Story 6 - Team leads approve for their own team (P2)

**Goal**: Namespace-scoped approval via built-in roles; no cross-namespace reach.

**Independent Test**: Two namespaces, two leads; each approves only in their own. (SC-007)

- [ ] T064 [US6] Add `workload-access-requester` role and extend `view` and `admin` per FR-042/FR-029 (view: requests but not recordings or replay; admin: approve, revoke, recordings) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; add the controller role in `controller_policy.go`
- [ ] T065 [US6] Regenerate RBAC testdata `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/{cluster-roles.yaml,controller-roles.yaml,cluster-role-bindings.yaml}` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true` and review the diff; roles must be present only when the gate is on
- [ ] T066 [US6] Integration test in `test/integration/workloadaccess/rbac_test.go`: cross-namespace approve, revoke and recording read all refused (SC-007); node approval not granted by namespace `admin`

---

## Phase 9: User Story 7 - Node access (P3)

**Goal**: Node targets need cluster-level approval and get a labelled debug pod that works under PSA `restricted`.

**Independent Test**: Namespace approver refused, cluster approver succeeds, exec works, debug pod gone after end. (`$SPEC/quickstart.md` §6)

- [ ] T067 [P] [US7] Controller tests for debug-pod create/remove, `nodeDebugPods` bookkeeping, labelling in `pkg/controller/workloadaccess/nodedebug_test.go`
- [ ] T068 [P] [US7] Admission tests: only the controller identity may set label `access.k8s.io/request` on pods (create and update) in `plugin/pkg/admission/workloadaccess/podlabel_test.go`; PSA exemption tests in `plugin/pkg/admission/security/podsecurity/` scoped to the controller identity and labelled pod
- [ ] T069 [US7] Cluster-level approval check for `Node` targets in `pkg/registry/access/workloadaccessrequest/approval.go` (message per `$SPEC/contracts/rest-api.md`); verbs reject `portforward` (FR-020) already via T008
- [ ] T070 [US7] Node debug pod management in `pkg/controller/workloadaccess/nodedebug.go`, equivalent to `kubectl debug node/<name> --profile=sysadmin`, labelled and owner-referenced, removed on end; events `NodeDebugPodCreated|Removed`
- [ ] T071 [US7] Pod label protection (admission op 2 in `$SPEC/contracts/authz-and-credential.md`) in `plugin/pkg/admission/workloadaccess/podlabel.go`
- [ ] T072 [US7] Narrow PSA `restricted` exemption for the controller's labelled debug pod in `plugin/pkg/admission/security/podsecurity/admission.go`, with no path for other users or workloads
- [ ] T073 [US7] Authorizer coverage of node debug pods as exec/attach targets in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` and `pkg/workloadaccess/session/effective.go`
- [ ] T074 [US7] Integration test in `test/integration/workloadaccess/node_test.go` (PSA `restricted` namespace, debug pod cleanup, label forgery refused)

---

## Phase 10: User Story 8 - Reviewing an incident afterwards (P3)

**Goal**: `view` sees metadata and sessions, never recording content; retention and delete protection hold.

**Independent Test**: `view` user reads request and sessions, recordings refused; recording-reader role replays. (`$SPEC/quickstart.md` §2)

- [ ] T075 [P] [US8] Delete-protection and retention unit tests in `pkg/registry/access/workloadaccessrequest/delete_test.go` and `pkg/controller/workloadaccess/gc_test.go`
- [ ] T076 [US8] Delete protection in `pkg/registry/access/workloadaccessrequest/strategy.go` and the recording strategy: namespace-level users refused until `endedAt` + retention, message per `$SPEC/contracts/rest-api.md`; deletion of an active request treated as revoke
- [ ] T077 [US8] Retention GC in `pkg/controller/workloadaccess/gc.go` with operator-configurable retention (default 720h) in `pkg/controller/workloadaccess/config/` and `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`
- [ ] T078 [US8] Recording-reader permission: separate RBAC resources for `workloadaccessrecordings` and `workloadaccessrequests/replay` kept out of `view` (verified by T065 testdata)
- [ ] T079 [US8] Encryption check: warn/fail at startup in `pkg/controlplane/apiserver/` when the encryption config covers `secrets` but not `workloadaccessrecordings.access.k8s.io` (FR-030, research D14)
- [ ] T080 [US8] Integration test in `test/integration/workloadaccess/review_test.go`: `view` vs reader vs requester, delete refused before retention, GC afterwards

---

## Phase 11: Escalation, hook, polish

- [ ] T081 [P] Sev1 escalation after 10 min and `Escalated` condition/event in `pkg/controller/workloadaccess/escalation.go`; operator-designated escalation group may approve (never auto-approve, FR-038); tests in `escalation_test.go`
- [ ] T082 [P] Notification hook (`notificationURL`, `caBundle`, `timeout`, bounded retries, no recording content) in `pkg/workloadaccess/hook/hook.go` per `$SPEC/contracts/events-and-hook.md`; tests in `hook_test.go`
- [ ] T083 Remaining events `SessionClosed` with reason in `pkg/controller/workloadaccess/events.go`
- [ ] T084 Namespace deletion ends access immediately (research D20) in `pkg/workloadaccess/session/registry.go` with a test
- [ ] T085 SC-006 regression: run existing `plugin/pkg/auth/authorizer/rbac`, `pkg/registry/core/pod/rest`, `plugin/pkg/admission/security/podsecurity` and `pkg/kubeapiserver/authorizer` suites with the gate on and off; fix any diff
- [ ] T086 Run `make update` then `make verify`; resolve generated-file, boilerplate, import-restriction and feature-list findings
- [ ] T087 Walk through `$SPEC/quickstart.md` on a local cluster and fix discrepancies in code or in the quickstart

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 → stories. Phase 2 blocks everything.
- **US1** first (MVP). **US2** depends on US1's admission plugin and the `sessions` path (T026, T027); T042/T043 extend US1 files.
- **US3** depends on US2's `sessions` subresource (T042). **US4** depends on US1 approval (T021) only. **US5** depends on US1's authorizer/admission (T024, T026) and T042 for `viaCredential`. **US6** depends on US1 subresource names. **US7** depends on US1 approval and US2 session path. **US8** depends on US2 recordings and US6 roles.
- Same-file edits are sequenced, not [P]: `approval.go` (T021→T054→T069), `admission.go` (T026→T043→T061), `authorizer.go` (T024→T073), `strategy.go` (T012→T052→T076).
- Suggested delivery (plan.md): API+gate+storage → approval/update → authorizer+admission+CAS → broker+recorder → credentials → RBAC+retention → kubectl → node debug → escalation/hook/metrics.

## Parallel Opportunities

- Phase 2: T008, T009, T010 together; then T011, T013, T014, T015.
- US1 tests T017-T019 together; T032/T033 (kubectl) alongside T024-T031 (server side).
- US2: T035/T036 together; T038 and T039 in parallel before T040.
- US5: T057/T058 together. US7: T067/T068 together. Phase 11: T081/T082 together.
- After Phase 2 and US1, US4, US5 and US6 can proceed in parallel by different people.

## Implementation Strategy

**MVP**: Phases 1-3 (US1). Stop and validate with quickstart §1. Then add US2, since recording is the compliance purpose and the P1 pair is the minimum shippable alpha. Add US3-US6 (P2) incrementally, then US7, US8, and Phase 11. Each story must pass its Independent Test before the next starts.

## Notes

- Tests are written before implementation within a story and must fail first.
- Commit per task or small group; keep PR slices to the delivery order above.
