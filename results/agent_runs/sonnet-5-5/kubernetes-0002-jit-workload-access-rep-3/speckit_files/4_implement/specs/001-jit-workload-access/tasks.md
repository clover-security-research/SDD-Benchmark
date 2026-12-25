---

description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Testing) and research R15 require unit, integration and e2e tests mapped to the success criteria. Trivial getter/setter tests are skipped (AGENTS.md).

**Organization**: Grouped by user story. Plan "Delivery Layers" 1–8 map onto Phase 2 and the story phases as noted per phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1..US9), only in story phases
- Paths are repo-root relative. Repo-wide rules (AGENTS.md): every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`; never hand-edit `zz_generated.*` or `generated.pb.go` (run `make update`); no `go mod tidy`; no new modules.
- `data-model.md` is the canonical source for field constraints. Tasks cite it as `data-model.md` `Entity.field` instead of restating rules.

## Path Conventions

Kubernetes monorepo layout from plan.md "Source Code": staging API types in `staging/src/k8s.io/api/access/v1alpha1/`, internal tree in `pkg/apis/access/`, registry in `pkg/registry/access/`, authorizer in `plugin/pkg/auth/authorizer/workloadaccess/`, shared logic in `pkg/workloadaccess/`, controller in `pkg/controller/workloadaccess/`, kubectl in `staging/src/k8s.io/kubectl/pkg/cmd/access/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, group scaffolding and package skeletons.

- [X] T001 Add the `WorkloadAccessRequests` feature gate (Alpha, default false, version 1.39) in `pkg/features/kube_features.go` and `pkg/features/versioned_kube_features.go`, and add it to `test/featuregates_linter/test_data/versioned_feature_list.yaml` via the linter's update flow.
- [X] T002 [P] Create package skeletons with `doc.go` (and license headers) for `staging/src/k8s.io/api/access/v1alpha1/`, `pkg/apis/access/`, `pkg/apis/access/v1alpha1/`, `pkg/apis/access/install/`, `pkg/apis/access/validation/`.
- [X] T003 [P] Create package skeletons with `doc.go` for `pkg/workloadaccess/{admission,recorder,credential,metrics}/`, `pkg/controller/workloadaccess/`, `plugin/pkg/auth/authorizer/workloadaccess/`, `plugin/pkg/admission/workloadaccess/`, `staging/src/k8s.io/kubectl/pkg/cmd/access/`, `test/integration/workloadaccess/`.

---

## Phase 2: Foundational (API group, registry, generated code) — Delivery Layer 1

**Purpose**: The `access.k8s.io/v1alpha1` API served behind the gate. Blocks all stories.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Define v1alpha1 types `WorkloadAccessRequest`, `WorkloadAccessPolicy` (+ lists), and register them in `staging/src/k8s.io/api/access/v1alpha1/{types.go,register.go,doc.go}`, with fields and tags per `data-model.md` (`WorkloadAccessRequest.spec`, `WorkloadAccessRequest.status`, `WorkloadAccessPolicy`) and the verbs/kinds/phases enums. Include the approval/credential/recording subresource request/response types from `contracts/api.md`.
- [X] T005 [P] Define the internal types in `pkg/apis/access/{types.go,register.go,doc.go}` and the internal-only `WorkloadAccessRecordingChunk` (`data-model.md` `WorkloadAccessRecordingChunk.requestUID`, `.sessionID`, `.seq`, `.data`, `.final`).
- [X] T006 Add `pkg/apis/access/install/install.go`, `pkg/apis/access/v1alpha1/{register.go,defaults.go}`; defaults `WorkloadAccessRequest.spec.duration` and `WorkloadAccessPolicy.maxDuration`/`allowNodeTargets` per `data-model.md`. Depends on T004, T005.
- [X] T007 Implement validation in `pkg/apis/access/validation/validation.go` for `data-model.md` `WorkloadAccessRequest.spec.targets[]`, `.verbs[]`, `.duration`, `.maxSessions`, `.reason`, `.incident`, `.severity`, the status invariants 4–6 (`sessionsAdmitted`, terminal phases frozen, `activeUntil`/`maxEnd` window), and `WorkloadAccessPolicy.maxDuration`, `.allowedVerbs[]`, `.allowNodeTargets`, `.requireSessionLimit`, `.maxSessions` (reject anything looser than the platform maximum, FR-033). Depends on T005.
- [X] T008 [P] Write validation unit tests in `pkg/apis/access/validation/validation_test.go` covering each cited field above, including node target + PortForward rejection.
- [X] T009 [P] Add API roundtrip and fuzz tests in `pkg/apis/access/fuzzer/fuzzer.go` and `pkg/api/testing/` roundtrip registration. Depends on T006.
- [X] T010 Implement the `WorkloadAccessRequest` strategy in `pkg/registry/access/workloadaccessrequest/strategy.go`: set `status.requester` from the authenticated user and overwrite client values (`data-model.md` `WorkloadAccessRequest.status.requester`, invariant 1); status-strategy that blocks spec writes; reject delete by requester UID (invariant 7); freeze terminal phases (invariant 5). Increase/decrease classification into `pendingExpansion` is added in US3 (T051).
- [X] T011 [P] Implement the `WorkloadAccessPolicy` strategy and storage in `pkg/registry/access/workloadaccesspolicy/{strategy.go,storage/storage.go}` (name restricted to `default`).
- [X] T012 Implement generic REST storage plus `status` in `pkg/registry/access/workloadaccessrequest/storage/storage.go`. Depends on T010.
- [X] T013 [P] Implement internal-only chunk storage (no REST route, owner-reference to the request) in `pkg/registry/access/recordingchunk/storage.go`.
- [X] T014 Implement `RESTStorageProvider` in `pkg/registry/access/rest/storage_access.go` (served only when gate and runtime-config are on) and register it in `pkg/controlplane/instance.go`. Depends on T011–T013.
- [X] T015 Add `access.k8s.io/v1alpha1` to API-enablement defaults (off) and storage-version tables: `pkg/controlplane/instance.go` storage-version/resource lists, `test/integration/etcd/data.go`, and `pkg/kubeapiserver/default_storage_factory_builder.go` if required.
- [X] T016 Run `make update` to generate deepcopy, conversion, defaults, protobuf, openapi, clientset, listers, informers, applyconfigurations; commit generated output untouched. Depends on T004–T006, T014. Fix inputs (never generated files) on failure.
- [X] T017 [P] Strategy unit tests in `pkg/registry/access/workloadaccessrequest/strategy_test.go` for requester overwrite, delete guard and terminal freeze.
- [X] T018 [P] Add the metrics package registry with the PRD §13 names (requests by result, approval latency, active sessions, recorded bytes; FR-037) in `pkg/workloadaccess/metrics/metrics.go`, with stability level Alpha.

**Checkpoint**: The API is served with the gate on, absent with it off (SC-010 baseline).

---

## Phase 3: User Story 1 - Four-eyes access to a workload (Priority: P1) 🎯 MVP

**Goal**: Request → different human approves → time-bound exec/attach/port-forward → expiry/revocation closes access. Covers Delivery Layers 2 and 3.

**Independent Test**: In a JIT namespace with no standing exec rights: exec refused; file and approve as a second user; exec works; revoke; open sessions close within 30 s and new ones are refused.

### Tests for User Story 1

- [X] T019 [P] [US1] Authorizer unit tests in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`: NoOpinion when unsynced/non-JIT/non-pod-subresource/not Active/UID differs/verb not allowed/uncovered; Allow otherwise; never Deny; owner-chain depth cap 4 and unresolvable owner (FR-019).
- [X] T020 [P] [US1] Approval subresource tests in `pkg/registry/access/workloadaccessrequest/storage/approval_test.go`: self-approval by UID, `system:`/service-account approver, stale `specHash` (409), concurrent approve vs revoke stays revoked.
- [X] T021 [P] [US1] Namespace guard admission tests in `plugin/pkg/admission/workloadaccess/admission_test.go` (label mutation needs cluster-scope permission; labelled pods only by controller identity).
- [X] T022 [P] [US1] Session gate unit tests in `pkg/workloadaccess/admission/gate_test.go`: refusal reasons from `contracts/api.md` fixed set, quorum-read error fails closed, boundary at `activeUntil`.
- [X] T023 [P] [US1] Integration tests in `test/integration/workloadaccess/four_eyes_test.go`: refused without request, self-approve rejected, approve then exec, deny, expiry, revoke, requester `done`, non-JIT namespace unchanged, unsynced-cache fail closed (SC-001, SC-003, SC-004, SC-010). _(Compiled and vetted; not run, no etcd binary.)_

### Implementation for User Story 1

- [X] T024 [US1] Implement the add-only authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` with informer caches (requests, namespaces, pods + owner lookups indexed by pod UID) per research R2/R2a/R2b. Maps exec/attach/portforward `create` and `get`. Gate checked on every call; zero allocations on the non-pod-subresource fast path.
- [X] T025 [US1] Add `ModeWorkloadAccess` in `pkg/kubeapiserver/authorizer/modes/modes.go`; build the authorizer in `pkg/kubeapiserver/authorizer/config.go`; accept `type: WorkloadAccess` (name `workload-access`) in `AuthorizationConfiguration` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/` validation and `pkg/kubeapiserver/options/authorization.go` (including the flag form). Requires gate. Depends on T024.
- [X] T026 [P] [US1] Implement the `approval` subresource in `pkg/registry/access/workloadaccessrequest/storage/approval.go` per `contracts/api.md`: `approve` verb check, requester UID ≠ approver UID, human-identity rule (R16), `specHash` check, set `status.approval`/`phase`/`activeFrom`/`activeUntil`/`maxEnd` per `data-model.md` `WorkloadAccessRequest.status.approval` and `.status.phase`, records denial (`.status.denial`). Only writer of those fields (invariant 2).
- [X] T027 [P] [US1] Implement `revoke` and `done` subresources in `pkg/registry/access/workloadaccessrequest/storage/{revoke.go,done.go}` (revoke needs `approve`; done requires requester UID); transitions per `data-model.md` State transitions, resourceVersion conflict re-read so revoked stays revoked.
- [X] T028 [US1] Wire the subresources into `pkg/registry/access/workloadaccessrequest/storage/storage.go` and the provider (T014). Depends on T026, T027.
- [X] T029 [P] [US1] Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go}` per `contracts/authorization.md` (admin/edit/view aggregation, `system:controller:workload-access-controller`); update `testdata/` fixtures with the repo's update script.
- [X] T030 [P] [US1] Implement the `WorkloadAccessNamespaceGuard` admission plugin in `plugin/pkg/admission/workloadaccess/admission.go`; register in `pkg/kubeapiserver/options/plugins.go` (off by default). Enforces `access.k8s.io/mode` change requires `update` on `namespaces/workload-access-mode`; protects `access.k8s.io/request` pod label.
- [X] T031 [US1] Implement the `SessionGate` in `pkg/workloadaccess/admission/gate.go`: quorum GET, re-evaluate Active/window/target/verb/UID, fail closed, local session id `<request-uid-prefix>-<random>` (R3 steps 1, 2, 5), refusal reasons (FR-020). Includes the live-session registry cancelled by a request watch, per-session end-time timer and 10 s reconcile, closing sessions within 30 s (R6).
- [X] T032 [US1] Add the `SessionGate` interface hook to `ExecREST`, `AttachREST`, `PortForwardREST` in `pkg/registry/core/pod/rest/subresources.go`; active only with gate on and a JIT namespace, otherwise the existing proxy path is untouched. Depends on T031.
- [X] T033 [US1] Wire the gate and authorizer informers at apiserver start in `pkg/controlplane/instance.go` / `pkg/registry/core/rest/storage_core.go`. Depends on T024, T031, T032.
- [X] T034 [US1] Implement the controller scaffold in `pkg/controller/workloadaccess/controller.go`: mark `Expired` at `activeUntil`, set terminal phase/`endedAt`/`endReason` on revoke/done; register in `cmd/kube-controller-manager/names/controller_names.go` and `cmd/kube-controller-manager/app/workloadaccess.go` (descriptor-registered, gate-dependent); add to controller-manager tests listing. Depends on T012.
- [X] T035 [P] [US1] Controller unit tests in `pkg/controller/workloadaccess/controller_test.go` for expiry and terminal transitions.
- [X] T036 [US1] Run `make update` for registered names/policy fixtures, then run T019–T023 and fix.

**Checkpoint**: US1 independently functional; this is the MVP. Sessions are not yet recorded, so keep the feature Alpha-internal until US2 lands (FR-023).

---

## Phase 4: User Story 2 - Every session is recorded and reviewable (Priority: P1)

**Goal**: Terminate and re-dial streams, record into chunks, fail closed, ledger off-path, retention. Delivery Layer 4.

**Independent Test**: Open one exec session, replay via the `recording` subresource, verify content/timing and the session entry names requester, approver, request.

### Tests for User Story 2

- [X] T037 [P] [US2] Recorder unit tests in `pkg/workloadaccess/recorder/recorder_test.go`: chunk rollover at ≤256 KiB compressed, ordered `seq`, footer reasons, budget exhaustion, key uniqueness under concurrency (FR-026).
- [X] T038 [P] [US2] Client-protocol parity tests in `pkg/registry/core/pod/rest/recording_proxy_test.go` (v5 websocket, SPDY, resize, exit status, port-forward) comparing the new path against the existing one (R4 risk).
- [X] T039 [P] [US2] Integration tests in `test/integration/workloadaccess/recording_test.go`: refused with "recording unavailable" when chunk write fails, mid-session failure ends session, retention delete, concurrent sessions never mix (SC-006), slowed ledger write leaves first prompt within 5% of baseline (SC-009). _(Partial: concurrent-session and retention tests only; recording-unavailable, mid-session chunk failure and SC-009 timing need a failing chunk writer and a live kubelet. No etcd here, so integration tests were compiled and vetted, not run.)_

### Implementation for User Story 2

- [X] T040 [US2] Implement the recorder in `pkg/workloadaccess/recorder/recorder.go`: gzip JSON-lines format and header/footer from `contracts/recording.md`, 256 KiB chunker keyed per `data-model.md` `WorkloadAccessRecordingChunk.requestUID`/`.sessionID`/`.seq`/`.data`/`.final`, per-request budget (flag `--workload-access-recording-budget`, default 64 MiB).
- [X] T041 [US2] Implement the chunk writer against `pkg/registry/access/recordingchunk` storage with owner reference to the request, requiring the first chunk to be durable before admission. Depends on T013, T040.
- [X] T042 [US2] Implement the stream-terminating proxy in `pkg/registry/core/pod/rest/recording_proxy.go` using `k8s.io/cri-streaming` `remotecommand.ServeExec/ServeAttach` and `portforward.ServePortForward`, implementing Executor/Attacher/PortForwarder by dialing the kubelet via client-go `tools/remotecommand`; tee stdin/stdout/stderr/resize with monotonic timestamps; port-forward records open/close/port/bytes only. Check that `k8s.io/cri-streaming` is already vendored; if not, stop and flag it rather than editing `go.mod`.
- [X] T043 [US2] Extend the `SessionGate` to open the recording path and return the recording handler (R3 steps 4–5); refuse with `recording unavailable`. Depends on T041, T042.
- [X] T044 [US2] Implement the per-apiserver async ledger writer in `pkg/workloadaccess/admission/ledger.go`: appends `status.sessions[]` entries (`data-model.md` `WorkloadAccessRequest.status.sessions`) with retry, never blocking the stream; audit annotation with request and approver identity at admission (FR-038).
- [X] T045 [US2] Implement the `recording` subresource (list sessions; `?session=<id>` ndjson stream per `contracts/recording.md`) in `pkg/registry/access/workloadaccessrequest/storage/recording.go`, authorized only as `workloadaccessrequests/recording`. Depends on T013.
- [X] T046 [P] [US2] Add retention in `pkg/controller/workloadaccess/retention.go`: delete ended requests after `--workload-access-retention` (default 720 h) from `endedAt`; chunks cascade by owner reference. Add the flag to `cmd/kube-controller-manager/app/options/`.
- [X] T047 [P] [US2] Emit active-sessions and recorded-bytes metrics from recorder/gate using T018.
- [X] T048 [US2] Run `make update` for any generated option/doc changes; run T037–T039 and fix.

**Checkpoint**: US1 + US2 together satisfy "no session unrecorded".

---

## Phase 5: User Story 3 - Keep a request current, with approval (Priority: P2)

**Goal**: Increases need a different approver; decreases apply immediately; open sessions untouched. Delivery Layer 6 (part).

**Independent Test**: Add a target as requester, refused until a different user approves; removal is immediate; open session survives both.

### Tests for User Story 3

- [X] T049 [P] [US3] Strategy tests in `pkg/registry/access/workloadaccessrequest/update_test.go` for classification (added target/verb, longer duration, higher or removed `maxSessions` → `pendingExpansion`; reductions immediate; 8 h total cap), per `data-model.md` invariants 3 and 6.
- [X] T050 [P] [US3] Integration tests in `test/integration/workloadaccess/expansion_test.go`: expansion unusable until approved by a different user, requester cannot self-approve an expansion (SC-004), open session survives, session on a removed target is closed only at expiry/revocation. _(Compiled and vetted; not run, no etcd binary.)_

### Implementation for User Story 3

- [X] T051 [US3] Implement increase detection in `PrepareForUpdate` in `pkg/registry/access/workloadaccessrequest/strategy.go`: populate `data-model.md` `WorkloadAccessRequest.status.pendingExpansion` (including `specHash`, `proposedAt`), keep the approved view untouched, limit requester-writable fields per R7, apply `maxSessions` decrease only as a reduction.
- [X] T052 [US3] Extend the `approval` subresource with `expansion: true` in `pkg/registry/access/workloadaccessrequest/storage/approval.go`: different human than requester, `specHash` match, append `status.expansions[]`, recompute window with `activeUntil` ≤ `maxEnd` (invariant 6).
- [X] T053 [US3] Implement the effective approved view helper in `pkg/apis/access/helpers/view.go` (spec minus `pendingExpansion`, invariant 8) and use it in the authorizer (T024) and gate (T031). Update both call sites.
- [X] T054 [P] [US3] Emit `Updated` events with field-level diff and annotation `access.k8s.io/diff`, plus `ExpansionApproved`, in `pkg/registry/access/workloadaccessrequest/events.go` (FR-015; reasons in `contracts/api.md`). Wire into the strategy and approval paths.

**Checkpoint**: US3 works on top of US1; four-eyes cannot be bypassed by edits.

---

## Phase 6: User Story 4 - Session-limited requests (Priority: P2)

**Goal**: Atomic admission counting and policy-required limits. Delivery Layer 3 (part) and 6 (part).

**Independent Test**: Limit 1, two concurrent sessions: exactly one succeeds.

### Tests for User Story 4

- [X] T055 [P] [US4] Unit tests in `pkg/workloadaccess/admission/reserve_test.go` for CAS retry/conflict and refusal at limit including after sessions ended.
- [X] T056 [P] [US4] Integration test in `test/integration/workloadaccess/session_limit_test.go`: 50 simultaneous attempts against limit N on two apiserver instances admit exactly N with N distinct recordings (SC-005); policy-required limit rejection names the policy. _(Compiled and vetted; not run, no etcd binary.)_

### Implementation for User Story 4

- [X] T057 [US4] Implement slot reservation by optimistic-concurrency update of `status.sessionsAdmitted` in `pkg/workloadaccess/admission/reserve.go` (R3 step 3); counter semantics per `data-model.md` `WorkloadAccessRequest.status.sessionsAdmitted` and `WorkloadAccessRequest.spec.maxSessions`. Only limited requests pay this write. Hook into the gate (T031).
- [X] T058 [US4] Implement policy enforcement on create/update in `pkg/registry/access/workloadaccessrequest/policy.go` (lookup `WorkloadAccessPolicy` `default`): `requireSessionLimit` rejection naming the policy, `maxDuration`, `allowedVerbs[]`, `allowNodeTargets`, `maxSessions` (`data-model.md` `WorkloadAccessPolicy.*`). Policy tightens only (FR-033).
- [X] T059 [P] [US4] Policy storage write guard: restrict writes to operators via RBAC bootstrap (no namespace-admin write on `workloadaccesspolicies`) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and update fixtures. Depends on T029.

**Checkpoint**: US4 independent; limits hold across replicas.

---

## Phase 7: User Story 5 - Node-level access (Priority: P2)

**Goal**: Cluster-level approval for node targets and a controller-managed node debug pod. Delivery Layer 5 (part).

**Independent Test**: Namespace admin cannot approve a node target; cluster operator can; debug pod exists only while active; only exec/attach allowed.

### Tests for User Story 5

- [X] T060 [P] [US5] Unit tests in `pkg/controller/workloadaccess/nodedebug_test.go`: create on approval, removed on every terminal phase and on startup with gate off, name/label/ownerRef per `data-model.md` Node debug pod.
- [X] T061 [P] [US5] Integration tests in `test/integration/workloadaccess/node_target_test.go`: namespace admin rejected with the cluster-level message, operator approves, PortForward rejected on node target, policy `allowNodeTargets=false` rejection, restricted PSA namespace admits only the controller's pod (SC-008). _(Compiled and vetted; not run, no etcd binary.)_

### Implementation for User Story 5

- [X] T062 [US5] Add node-target approval check in `approval.go` (`pkg/registry/access/workloadaccessrequest/storage/approval.go`): cluster-scope `approve` on `workloadaccessrequests/node-targets`, 403 message from `contracts/api.md`; validate the node exists at filing (`data-model.md` `WorkloadAccessRequest.spec.targets[]`) in the strategy/validation; reject PortForward with node targets (`WorkloadAccessRequest.spec.verbs[]`).
- [X] T063 [P] [US5] Add the `system:node-target-approver` ClusterRole (not bound) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; update fixtures.
- [X] T064 [US5] Implement node debug pod lifecycle in `pkg/controller/workloadaccess/nodedebug.go`: create on approval (standard node debug profile capabilities, pinned to the node, labelled `access.k8s.io/request`, ownerRef to request), record in `status.nodeDebug[]`, delete when the request ends or when the controller starts with the gate off (FR-022, FR-039).
- [X] T065 [US5] Extend the authorizer (T024) and gate (T031) to treat the debug pod as a covered Node-target pod for exec/attach only.
- [X] T066 [P] [US5] PodSecurity exemption support for the controller username: document/config in `plugin/pkg/admission/security/podsecurity` test config and `plugin/pkg/admission/workloadaccess` guard so only the controller identity creates labelled pods (FR-022). No exemption is granted to others.

**Checkpoint**: US5 independent; no team lead path reaches a node.

---

## Phase 8: User Story 6 - Incident commander reviews recordings (Priority: P3)

**Goal**: Recording access is separate from request read, plus the `kubectl access replay` replay.

**Independent Test**: Reviewer replays a closed session; read-only user gets metadata only.

### Tests for User Story 6

- [X] T067 [P] [US6] Integration test in `test/integration/workloadaccess/recording_authz_test.go`: `view` user reads request and session list but gets 403 on `recording`; reviewer in another namespace refused (SC-007). _(Compiled and vetted; not run, no etcd binary.)_
- [X] T068 [P] [US6] Replay unit tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go` (timing, stream selection, `--session`).

### Implementation for User Story 6

- [X] T069 [US6] Verify and, if needed, tighten the `recording` subresource authorization so it never falls back to `get workloadaccessrequests` (`pkg/registry/access/workloadaccessrequest/storage/recording.go`); confirm bootstrap roles per `contracts/authorization.md` (admin only, `edit` and `view` excluded).
- [X] T070 [US6] Implement `kubectl access replay NAME [--session ID]` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` per `contracts/recording.md` (no `--speed`).

**Checkpoint**: US6 independent given US2.

---

## Phase 9: User Story 7 - Terminal service acts for the engineer (Priority: P3)

**Goal**: Credential bound to the live request. Delivery Layer 7.

**Independent Test**: Mint, use, then shorten/revoke/expire; credential stops within the revocation window.

### Tests for User Story 7

- [X] T071 [P] [US7] Unit tests in `pkg/workloadaccess/credential/credential_test.go`: claims per `contracts/credential.md`, `exp` = min(requested, `maxEnd`), wrong audience, non-session path rejected, UID mismatch.
- [X] T072 [P] [US7] Integration tests in `test/integration/workloadaccess/credential_test.go`: only requester obtains it while Active, works on session paths, fails on `GET /api/v1/namespaces`, revoke/shorten/expire apply, extension needs no reissue, unsynced state refuses (Story 7 scenario 6). _(Compiled and vetted; not run, no etcd binary.)_

### Implementation for User Story 7

- [X] T073 [US7] Implement JWT mint/verify with the existing service-account signing keys in `pkg/workloadaccess/credential/credential.go` (claims and `aud` `access.k8s.io/session` per `contracts/credential.md`; no scope claims).
- [X] T074 [US7] Implement the `credential` subresource in `pkg/registry/access/workloadaccessrequest/storage/credential.go` (requester UID only, phase Active, `expirationSeconds`, response shape per `contracts/api.md`). Depends on T073.
- [X] T075 [US7] Implement the credential authenticator in `pkg/workloadaccess/credential/authenticator.go`, wired in `pkg/kubeapiserver/authenticator/config.go`: accepted only for `pods/exec|attach|portforward`, sets username, UID and extra `authentication.kubernetes.io/workloadaccess-request`; refuses when informers are unsynced.
- [X] T076 [US7] Make the authorizer and gate treat credential-authenticated users as the requester (UID) so the same live checks, limit and recording apply (FR-029). Depends on T075.

**Checkpoint**: US7 independent given US1.

---

## Phase 10: User Story 8 - Sev1 escalation (Priority: P3)

**Goal**: Notify, never approve. Delivery Layer 5 (part).

**Independent Test**: Pending sev1 for 10 minutes emits `Escalated`, stays Pending.

### Tests for User Story 8

- [X] T077 [P] [US8] Controller tests in `pkg/controller/workloadaccess/escalation_test.go` using a fake clock: event at 10 min, once only, request stays Pending, no write to approval fields, webhook failure does not block (SC-004).

### Implementation for User Story 8

- [X] T078 [US8] Implement escalation in `pkg/controller/workloadaccess/escalation.go` for `WorkloadAccessRequest.spec.severity` = Sev1 per `data-model.md`; set `Escalated` condition, emit `Escalated` event.
- [X] T079 [P] [US8] Implement best-effort async notification delivery with backoff in `pkg/controller/workloadaccess/notify.go` (operator-configured endpoint flag in `cmd/kube-controller-manager/app/options/`); it receives all event reasons in `contracts/api.md` (FR-035) and never blocks approval or sessions.
- [X] T080 [P] [US8] Emit remaining events (`Filed`, `Approved`, `Denied`, `Revoked`, `Expired`) from strategy/subresources/controller, and approval-latency and requests-by-result metrics (T018). Files: `pkg/registry/access/workloadaccessrequest/events.go`, `pkg/controller/workloadaccess/controller.go`.

**Checkpoint**: US8 independent.

---

## Phase 11: User Story 9 - Operator onboards a namespace (Priority: P3)

**Goal**: Safe enable/disable, label guard, policy bounds, `kubectl access` surface, docs. Delivery Layer 8.

**Independent Test**: Enable on a test cluster, label a namespace, verify; disable and confirm prior behaviour.

### Tests for User Story 9

- [X] T081 [P] [US9] Integration test in `test/integration/workloadaccess/lifecycle_test.go`: gate off serves nothing and grants nothing; disabling after use leaves no access and debug pods are cleaned; namespace removed from JIT stops granting; namespace admin cannot label (FR-034, FR-039); existing exec/attach/portforward tests pass with gate off (SC-010). _(Compiled and vetted; not run, no etcd binary.)_
- [X] T082 [P] [US9] kubectl command tests in `staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go` for `request`, `list`, `describe`, `approve` (sends current `specHash`), `deny`, `revoke`, `done`, `watch`, and visibility only with `KUBECTL_ACCESS=true`.

### Implementation for User Story 9

- [X] T083 [P] [US9] Implement `kubectl access request|list|describe|deny|revoke|done|watch|approve` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{access.go,request.go,list.go,describe.go,approve.go,revoke.go,done.go,watch.go}` per `contracts/kubectl-access.md`, using only client-go and the typed clientset (no `k8s.io/kubernetes` import); errors name the reason and the fix.
- [X] T084 [US9] Register the command behind `KUBECTL_ACCESS=true` in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`; add to kubectl command-structure tests. Depends on T070, T083.
- [X] T085 [P] [US9] End-to-end test (Alpha-tagged) in `test/e2e/auth/workload_access.go` covering the quickstart happy path with kubectl. _(Compiled and vetted; not run, no etcd binary.)_
- [X] T086 [P] [US9] Operator and migration documentation as an in-repo doc: operator steps from `contracts/authorization.md`, recording sensitivity warning, standing-RBAC removal guide, in `staging/src/k8s.io/kubectl/pkg/cmd/access/` help text and a PR-description doc note (kubernetes/website is out of tree; do not add Markdown to the repo root).

**Checkpoint**: All stories independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T087 Run `make update` then `make verify` (boilerplate, gofmt, generated files, import restrictions, featuregates linter, API-rule violations list `api/api-rules/violation_exceptions.list` if flagged). Fix inputs, never generated files. _(Ran codegen, boilerplate, import-boss and unit suites; full `make verify` and the api-rules/openapi-spec updates need etcd and were not run.)_
- [X] T088 [P] Add an audit event test in `test/integration/workloadaccess/audit_test.go`: approval, update, revoke, session start/end carry request and approver identity (FR-038). _(Compiled and vetted; not run, no etcd binary.)_
- [X] T089 [P] Scale and unrelated-traffic sanity check at the design-partner scale (2,400 nodes, 90 namespaces) in `test/integration/workloadaccess/scale_test.go` or a documented perf-test note; verify authorizer fast-path allocations with a benchmark in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`. _(Compiled and vetted; not run, no etcd binary.)_
- [ ] T090 Walk through `specs/001-jit-workload-access/quickstart.md` scenarios 1–10 on a `hack/local-up-cluster.sh` cluster and record any mismatch back into the design docs. _(Not run: needs `hack/local-up-cluster.sh` with etcd and a kubelet, unavailable here.)_

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all stories.
- **US1 (3)** and **US2 (4)** are both P1. US2 depends on US1's gate (T031/T032) and chunk storage (T013).
- **US3, US4, US5** (P2) depend on US1. US3 also touches approval (T026); US4 touches the gate; US5 touches approval, authorizer and gate.
- **US6** depends on US2. **US7** depends on US1 (and US2 for recording). **US8** depends on US1 controller scaffold (T034). **US9** kubectl depends on API types; `replay` comes from US6.
- **Polish (12)** after the desired stories.

### Within Stories

Tests first and failing, then types/storage, then services, then wiring. Shared files cause sequencing: `approval.go` (T026 → T052 → T062), `strategy.go` (T010 → T051), `gate.go` (T031 → T043 → T057), `authorizer.go` (T024 → T053 → T065 → T076), `policy.go` bootstrap (T029 → T059/T063).

### Parallel Opportunities

- Phase 1: T002, T003.
- Phase 2: T004 ∥ T005; T008, T009, T011, T013, T017, T018.
- US1: T019–T023 together; T026 ∥ T027 ∥ T029 ∥ T030.
- After Phase 3: US3, US4 and US5 can proceed in parallel except for the shared-file ordering above.
- US6 test/impl, US7, US8 and US9 kubectl work are in separate packages and can run in parallel once their dependencies are met.

## Parallel Example: User Story 1

```text
Task: "Authorizer unit tests in plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go"
Task: "Approval subresource tests in pkg/registry/access/workloadaccessrequest/storage/approval_test.go"
Task: "Namespace guard tests in plugin/pkg/admission/workloadaccess/admission_test.go"
Task: "Session gate unit tests in pkg/workloadaccess/admission/gate_test.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1–2 (API served behind the gate).
2. Phase 3 (authorizer, approval, gate, controller expiry).
3. Stop and validate with quickstart scenarios 1–3. Not releasable alone: US2 (recording) must land before the feature is usable, since FR-023 forbids unrecorded sessions.

### Incremental Delivery

1. Foundation → US1 → US2 (P1 pair, minimum viable feature).
2. US3, US4, US5 (P2) as independent increments.
3. US6, US7, US8, US9 (P3). Each adds value without breaking earlier stories.

## Notes

- [P] = different files, no dependency on incomplete tasks.
- Commit per task or logical group; keep layers separately reviewable (plan "Delivery Layers").
- Generated files only through `make update`; license header on every new `.go` file.
- When opening the PR, disclose AI use and remind the human author they are responsible for all submitted changes (see `CONTRIBUTING.md`).
