---

description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/ (rest-api, authorization, session-admission, kubectl-access, events-webhook), quickstart.md

**Tests**: Included. plan.md and research.md R16 prescribe unit, integration and e2e coverage, and AGENTS.md requires tests for changed behaviour. Tests are behavioural only (no coverage-padding tests). Within each story, write the tests first and confirm they fail.

**Organization**: Tasks are grouped by user story. Stories follow the plan's Phasing (API and gate in Foundational; then US1, US3, US2, US4, US5, US6, US7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US7, per spec.md
- All paths are relative to the repository root.

## Conventions that apply to every task

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto` or openapi output. Run `make update` (T009, T013 and any task that changes types).
- Do not touch `go.mod` / `go.work`. No new third-party modules.
- Staging packages must not import `k8s.io/kubernetes`.
- Field constraints are defined in `data-model.md`. Tasks cite them as `data-model.md <Entity>.<field>` and do not restate them.
- Errors follow the FR-036 contract in `contracts/rest-api.md` (state the rule and the remedy).

## Path Conventions

Monorepo layout from plan.md "Source Code". Key roots: `staging/src/k8s.io/api/access/v1alpha1/`, `pkg/apis/access/`, `pkg/registry/access/`, `pkg/kubeapiserver/workloadaccess/`, `plugin/pkg/auth/authorizer/workloadaccess/`, `plugin/pkg/admission/workloadaccess/`, `pkg/controller/workloadaccess/`, `staging/src/k8s.io/kubectl/pkg/cmd/access/`, `test/integration/workloadaccess/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package skeletons.

- [X] T001 Register feature gate `WorkloadAccessRequests` (Alpha, 1.39, default false) in `pkg/features/kube_features.go` and add its entry to `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (plan.md Constitution Check).
- [X] T002 [P] Create the staging API package skeleton `staging/src/k8s.io/api/access/v1alpha1/` (`doc.go` with `+k8s:` tags for deepcopy, protobuf, openapi, validation-gen; `register.go` registering the three kinds in group `access.k8s.io`). Follow `staging/src/k8s.io/api/lifecycle/` as the template. Wire the new group into the same staging module lists that `lifecycle` appears in (grep for `lifecycle.k8s.io` in `hack/`, `staging/publishing/`, `pkg/api/legacyscheme` users).
- [X] T003 [P] Create the internal API package skeleton `pkg/apis/access/` (`doc.go`, `register.go`, `install/install.go`) and register the group in `pkg/controlplane/instance.go` import list and in `pkg/api/testing` roundtrip group lists, following `pkg/apis/lifecycle/`.
- [X] T004 [P] Create empty-package skeletons with `doc.go` and boilerplate for `pkg/kubeapiserver/workloadaccess/{state,session,recording}/`, `plugin/pkg/auth/authorizer/workloadaccess/`, `plugin/pkg/admission/workloadaccess/`, `pkg/controller/workloadaccess/{debugpod,metrics}/` and `staging/src/k8s.io/kubectl/pkg/cmd/access/`, and `test/integration/workloadaccess/` (with `main_test.go` using `framework.EtcdMain`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, registry, validation, gate-controlled serving, state cache, bootstrap RBAC. All user stories depend on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API types

- [X] T005 [P] Define external types in `staging/src/k8s.io/api/access/v1alpha1/types.go`: `WorkloadAccessRequest` (spec, status), `Session`, `WorkloadAccessPolicy`, `WorkloadAccessRecording`, `WorkloadAccessApproval` (`{action, message}`), `WorkloadAccessToken` request/response (`{token, expirationTimestamp}`), `FieldDiff`. Field shapes and constraints come from data-model.md: `WorkloadAccessRequest.spec.targets`, `.spec.verbs`, `.spec.duration`, `.spec.maxSessions`, `.spec.reason`, `.spec.incidentRef`, `.spec.severity`, `.status.phase`, `.status.requester`, `.status.approver`, `.status.approvedAt`, `.status.activeUntil`, `.status.endedAt`, `.status.retainUntil`, `.status.resolvedTargets`, `.status.pendingWidening`, `.status.lastUpdateDiff`, `.status.sessionsAdmitted`, `.status.nextSessionIndex`, `.status.sessions`, `.status.recordedBytes`, `.status.conditions`; `Session.*`; `WorkloadAccessPolicy.requiredMaxSessions`, `.maxDuration`, `.allowedVerbs`, `.allowNodeTargets`; `WorkloadAccessRecording.spec.requestName`, `.sessionIndex`, `.sequence`, `.encoding`, `.data`, `.final`. Add `+genclient`, `+k8s:openapi-gen` and enum tags.
- [X] T006 Define internal types in `pkg/apis/access/types.go` mirroring T005 (depends on T005).
- [X] T007 [P] Add defaulting in `pkg/apis/access/v1alpha1/defaults.go`: `WorkloadAccessRequest.spec.duration` default per data-model.md and `WorkloadAccessPolicy.allowNodeTargets` default per data-model.md. Add `pkg/apis/access/v1alpha1/defaults_test.go` covering the defaults (spec US1-5).
- [X] T008 Add constants shared across components in `pkg/apis/access/helpers.go`: opt-in label `access.k8s.io/jit=required`, request label `access.k8s.io/request`, session label `access.k8s.io/session`, grant-token `Extra` key `access.k8s.io/grant-request`, audit annotation keys from `contracts/events-webhook.md`, the 8 h platform maximum, the 24 h pending expiry and 10 min escalation constants.
- [X] T009 Run `make update` to generate deepcopy, conversion, defaults, protobuf, openapi, clientset, listers, informers, applyconfigurations and the API docs for the group. Commit generated output unmodified. Fix type tags in T005/T006 (not generated files) if generation fails.

### Validation

- [X] T010 [P] Write table-driven validation tests in `pkg/apis/access/validation/validation_test.go` for every constrained field in data-model.md: `WorkloadAccessRequest.spec.targets`, `.spec.verbs`, `.spec.duration`, `.spec.maxSessions`, `.spec.reason`, `.spec.incidentRef`, `.spec.severity`, plus `WorkloadAccessPolicy.requiredMaxSessions`, `.maxDuration`, `.allowedVerbs`, and `WorkloadAccessPolicy` name `default`; cover the Node-target verb restriction (FR-019) and the error-message contract (FR-036).
- [X] T011 Implement `pkg/apis/access/validation/validation.go` for create/update of requests, policies and recordings, honouring the same cited fields as T010. Recordings are immutable after create (data-model.md `WorkloadAccessRecording.spec.data`, `.spec.encoding`, `.spec.final`). Tighten-only checks for policy updates (US3-5).

### Registry and serving

- [X] T012 Create registry skeleton in `pkg/registry/access/rest/storage_access.go` (`RESTStorageProvider`, `GroupName`, resource map for requests, `requests/status`, policies, recordings) and register it in `pkg/controlplane/instance.go` only when the gate is on and the group version is enabled (`contracts/rest-api.md`, SC-008). Store definitions in `pkg/registry/access/{workloadaccessrequest,workloadaccesspolicy,workloadaccessrecording}/storage/storage.go` using the generic registry.
- [X] T013 Implement strategies in `pkg/registry/access/workloadaccessrequest/strategy.go`. `PrepareForCreate` overwrites `WorkloadAccessRequest.status.requester` from the authenticated caller, including UID and groups, and sets `phase=Pending` (FR-001, R10). `PrepareForUpdate` makes `status.requester` immutable and rejects spec updates by anyone but the requester UID (FR-010). Spec-level update semantics for widening and narrowing are added in US4. Add `strategy_test.go` covering client-supplied requester override and non-requester update rejection (US1-6, US4-6).
- [X] T014 [P] Implement strategies and storage for policy (`pkg/registry/access/workloadaccesspolicy/strategy.go`, name `default` only) and recording (`pkg/registry/access/workloadaccessrecording/strategy.go`, create restricted to apiserver/controller identity, immutable) per `contracts/rest-api.md`.
- [X] T015 Add the `status` subresource REST in `pkg/registry/access/workloadaccessrequest/storage/status.go`. Writes are limited to the apiserver and controller identities. Status writes must use `resourceVersion` CAS (`contracts/rest-api.md`).
- [X] T016 Add the `approval` subresource REST in `pkg/registry/access/workloadaccessrequest/storage/approval.go` with the action body `{approve|deny|revoke, message}`. Enforce: caller UID differs from `status.requester.uid` and both are non-empty (FR-007, R10); refuse `system:` users, service accounts and `system:masters` (FR-008); non-`Pending` requests cannot be approved or denied and return 409 (FR-009); on approve set `WorkloadAccessRequest.status.approver`, `.status.approvedAt` and `.status.activeUntil` server-side, with `phase=Active`; reject approval of requests with a Node target and name `nodeapproval` in the message. Handle `revoke` (phase `Revoked`, `endedAt` set). Add `approval_test.go` covering self-approval by UID with same name different UID, empty UID, system identity, repeated approval, and approval after expiry.
- [X] T017 Add deletion protection in `pkg/registry/access/workloadaccessrequest/strategy.go` and `.../workloadaccessrecording/strategy.go` (`BeforeDelete`, and the `DeleteCollection` path): reject unless `now >= WorkloadAccessRequest.status.retainUntil`, except for the controller and namespace-controller identities (R11, FR-025). Message per `contracts/rest-api.md` "Deletion". Add `delete_test.go` covering requester, namespace admin, controller identity and namespace teardown.
- [X] T018 Add pending-expiry handling data path: in `approval.go` (T016) reject approval when the request's pending window (24 h constant from T008) has elapsed (data-model.md state transitions).

### State cache and bootstrap RBAC

- [X] T019 [P] Implement the informer-backed live state cache in `pkg/kubeapiserver/workloadaccess/state/cache.go`: shared informer over requests in all namespaces, a Namespace-label lookup for `access.k8s.io/jit=required`, `HasSynced()`, an index by requester UID, a pod-ownership resolver (Pod → ReplicaSet → workload, compared by UID against `WorkloadAccessRequest.status.resolvedTargets`), and a subscribe API for change notifications used by the closer (US1) and token filter (US5). Add `cache_test.go` including a forged owner reference whose UID does not match.
- [X] T020 [P] Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: aggregation rules for `admin` (requests all, `approval` update with `approve`/`deny`/`revoke`, policies all, recordings get/list/watch), `view` (requests get/list/watch only), the new `workload-access-requester` role, and the `system:controller:workload-access-controller` role per `contracts/authorization.md`. `nodeapproval` stays in no bootstrap role. Update the golden files under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` via the repo's documented update flag, and add a test in `bootstrappolicy` asserting `view` has no recordings access (FR-023, SC-009).
- [X] T021 Gate everything off by default: add an apiserver test in `test/integration/workloadaccess/gate_off_test.go` asserting that with the gate off no `access.k8s.io` discovery is served and the authorizer mode, filter and admission are not installed (SC-008). This is finalised after T033/T045 install those pieces.

**Checkpoint**: API serves requests, policies and recordings with validation, four-eyes approval, deletion protection and bootstrap roles. User stories can begin.

---

## Phase 3: User Story 1 - File, approve and use time-bound access (Priority: P1) 🎯 MVP

**Goal**: File, approve and use time-bound exec/attach/port-forward on pods and workloads. Revocation and expiry end access and close open sessions within 30 s.

**Independent Test**: In an opted-in namespace with no standing exec, alice files, exec is denied, bob approves, exec works, bob revokes, exec is denied and the open session closes (quickstart Scenario 1).

### Tests for User Story 1

- [X] T022 [P] [US1] Authorizer decision-table tests in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`: Allow only when all five conditions in `contracts/authorization.md` hold; never Deny; expiry boundary (`now == activeUntil` denies); unsynced cache returns NoOpinion; non-opted-in namespace returns NoOpinion; overlapping requests; workload ownership with forged owner-reference UID; UID (not name) match; verbs mismatch.
- [X] T023 [P] [US1] Session reservation tests in `pkg/kubeapiserver/workloadaccess/session/reserve_test.go` (run with `-race`): CAS conflict retry, 10-retry cap giving 429, release on connect failure that does not reuse `nextSessionIndex`, expired or revoked request refusal.
- [X] T024 [P] [US1] Session registry and closer tests in `pkg/kubeapiserver/workloadaccess/session/registry_test.go`: cancel on revoke or expiry through a watch event, the 5 s ticker fallback with a fake clock, narrowing does not cancel an open session.
- [X] T025 [P] [US1] Integration test in `test/integration/workloadaccess/core_loop_test.go`: the quickstart Scenario 1 sequence including self-approval rejection, default 1 h duration, 8 h rejection and a non-opted-in namespace unchanged. Includes expiry with the controller stopped (FR-018) and refusal until `HasSynced` after apiserver restart.

### Implementation for User Story 1

- [X] T026 [US1] Implement the authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` per `contracts/authorization.md`: reads the state cache (T019), checks expiry against the clock inside the decision, selects the covering request (most permissive, then earliest approval, R3), and stores the chosen request in the request context via a helper in `pkg/kubeapiserver/workloadaccess/state/context.go`.
- [X] T027 [US1] Add authorizer mode `WorkloadAccess` in `pkg/kubeapiserver/authorizer/modes/modes.go` and wire it after RBAC in `pkg/kubeapiserver/authorizer/config.go` (gated). Add the option's validation and help text in `pkg/kubeapiserver/options/authorization.go` and a `config_test.go` case that the mode is rejected when the gate is off.
- [X] T028 [US1] Wire the state cache lifecycle (start informers, expose to authorizer, admission and filters) in `pkg/controlplane/apiserver/` post-start hook, gated.
- [X] T029 [US1] Implement slot reservation in `pkg/kubeapiserver/workloadaccess/session/reserve.go` per `contracts/session-admission.md` steps 2–3 and 6: CAS update of `WorkloadAccessRequest.status.sessions`, `.sessionsAdmitted`, `.nextSessionIndex`; release to phase `Failed`; 429 messages from the contract.
- [X] T030 [US1] Implement the in-process session registry and closer in `pkg/kubeapiserver/workloadaccess/session/registry.go`: register a cancel function per session, subscribe to cache changes, 5 s ticker fallback, cancel on revoke/expiry only (R4, FR-018).
- [X] T031 [US1] Wrap `Connect` for exec, attach and portforward in `pkg/registry/core/pod/rest/subresources.go`: when a covering request is in context, run reservation, add audit annotations `workloadaccess.k8s.io/request`, `/approver` and `/session` through `audit.AddAuditAnnotations` (R6), register the session, mark `Established` on upgrade success, and write `endTime` and `endReason` on end. When no covering request is in context, behaviour is unchanged. Gate the wrapper so the gate-off path is byte-for-byte unchanged (SC-008).
- [X] T032 [US1] Update `pkg/registry/core/pod/rest/subresources_test.go` with a regression case for the non-JIT path and a case for the JIT path using fakes.
- [X] T033 [US1] Add the `workload-access` controller skeleton for expiry bookkeeping in `pkg/controller/workloadaccess/controller.go`: informer on requests, mark `Active` requests `Expired` at `activeUntil`, mark unanswered `Pending` requests `Expired` after 24 h, set `WorkloadAccessRequest.status.endedAt` and `.status.retainUntil` (R11, retention duration from config). Add `controller_test.go` with a fake clock.
- [X] T034 [US1] Register the controller descriptor in `cmd/kube-controller-manager/app/workloadaccess.go` and the controller list in `cmd/kube-controller-manager/names/controller_names.go` and `cmd/kube-controller-manager/app/controllermanager.go` (gated), plus the retention option in the controller-manager config (`pkg/controller/workloadaccess/config/` and `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`). Run `make update` for the config types (T009 rules apply).
- [X] T035 [US1] Add a minimal kubectl surface for the core loop in `staging/src/k8s.io/kubectl/pkg/cmd/access/`: `access.go` (group command), `request.go`, `approve.go`, `deny.go`, `revoke.go`, `done.go`, `list.go`, `describe.go` per `contracts/kubectl-access.md`, using the dynamic/typed client, with 403 hints from `contracts/rest-api.md` (FR-035, FR-036). `done` is the requester ending their own request (revoke action).
- [X] T036 [US1] Register the group in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` behind `KUBECTL_ACCESS` (accept `1` and `true`) with `cmdutil.AccessCommands` in `staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go` (R14). Add a test that the group is absent when unset.
- [X] T037 [P] [US1] Unit tests for the kubectl commands in `staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go` (flags to request mapping, `--deployment`/`--pod`/`--node`, table output of `list`).

**Checkpoint**: US1 works end to end and is the MVP. Sessions are not yet recorded; US2 closes that before the feature is considered shippable, since FR-022 forbids unrecorded sessions.

---

## Phase 4: User Story 3 - Single-session and policy-constrained requests (Priority: P2)

**Goal**: Session limits enforced under concurrency, plus per-namespace policy. Placed before US2 because it exercises the reservation path built in US1 and requires no recording code.

**Independent Test**: Policy with `requiredMaxSessions: 1`, a request with no limit is rejected, two concurrent session starts admit exactly one, a failed connect does not burn the slot (quickstart Scenario 3).

### Tests for User Story 3

- [X] T038 [P] [US3] Concurrency test in `test/integration/workloadaccess/session_limit_test.go`: 1,000 repeated concurrent starts with `maxSessions=1` never admit more than one (SC-006), a failed connect releases the slot, and an open session survives hitting the limit.
- [X] T039 [P] [US3] Policy admission tests in `pkg/registry/access/workloadaccessrequest/policy_test.go`: each violated rule (`WorkloadAccessPolicy.requiredMaxSessions`, `.maxDuration`, `.allowedVerbs`, `.allowNodeTargets`) produces a rejection that names the rule, and the policy is not applied retroactively to approved requests (R12).

### Implementation for User Story 3

- [X] T040 [US3] Enforce the session limit in `pkg/kubeapiserver/workloadaccess/session/reserve.go` (T029): refuse at `sessionsAdmitted >= maxSessions` (data-model.md `WorkloadAccessRequest.spec.maxSessions`, `.status.sessionsAdmitted`), including on the CAS retry path.
- [X] T041 [US3] Evaluate the namespace policy during create and widening in `pkg/registry/access/workloadaccessrequest/strategy.go` through a lookup in `pkg/registry/access/workloadaccessrequest/policy.go`. Messages follow `contracts/rest-api.md` (FR-030, FR-036). The policy object itself is already served (T014).
- [X] T042 [US3] Reject policy updates that would raise platform limits or add verbs outside the platform set in `pkg/apis/access/validation/validation.go` (US3-5, data-model.md `WorkloadAccessPolicy.maxDuration`, `.allowedVerbs`). Extend T010 tests accordingly.
- [X] T043 [P] [US3] Add `--max-sessions` handling and policy hints to `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` error output.

**Checkpoint**: US1 and US3 work independently.

---

## Phase 5: User Story 2 - Every session is recorded and reviewable (Priority: P1)

**Goal**: All sessions are recorded fail-closed, attributable and replayable, with retention.

**Independent Test**: Run an exec session under an approved request, replay it with matching output and timing, confirm audit annotations, confirm `view` cannot read recordings (quickstart Scenario 2).

### Tests for User Story 2

- [X] T044 [P] [US2] Recording writer tests in `pkg/kubeapiserver/workloadaccess/recording/writer_test.go`: chunking at 256 KiB compressed or 5 s (data-model.md `WorkloadAccessRecording.spec.data`), naming `<request>-s<index>-<seq>` (data-model.md `WorkloadAccessRecording.metadata.name`), distinct recordings for concurrent sessions (US2-2), buffer overflow, store failure after retries and per-request byte cap each cancelling the session with the contract message, final chunk flag, and a slow store not delaying first output (US2-6).
- [X] T045 [P] [US2] Replay reader tests in `pkg/kubeapiserver/workloadaccess/recording/reader_test.go` (ordering by `spec.sequence`, frame timing deltas, port-forward frames carry only open/close, port and byte counts).
- [X] T046 [P] [US2] Integration test in `test/integration/workloadaccess/recording_test.go`: recording exists for each admitted session, `view`-only user gets 403 on recordings and a user with the recordings permission can read them (FR-023, SC-009), audit annotations are present (FR-026, SC-004), and recordings are not deletable before `retainUntil`.
- [X] T047 [P] [US2] Retention controller test in `pkg/controller/workloadaccess/retention_test.go`: expired request plus recordings removed after retention (US2-7) and not before.

### Implementation for User Story 2

- [X] T048 [US2] Implement the chunk writer in `pkg/kubeapiserver/workloadaccess/recording/writer.go`: bounded ring buffer, async gzip+jsonl flush off the prompt path, owner reference to the request, labels `access.k8s.io/request` and `access.k8s.io/session`, `WorkloadAccessRecording.spec.requestName`, `.sessionIndex`, `.sequence`, `.encoding`, `.final`, per-request byte cap (default 64 MiB) tracked through `WorkloadAccessRequest.status.recordedBytes`, and fail-closed cancellation (R5, FR-022).
- [X] T049 [US2] Implement stream tees for exec/attach (stdin, stdout, stderr, resize/error channels) and port-forward (open/close, port, byte counts only) in `pkg/kubeapiserver/workloadaccess/recording/tee.go`.
- [X] T050 [US2] Hook the tee and writer into the `Connect` wrapper from T031 in `pkg/registry/core/pod/rest/subresources.go`. Write the session's `recordingRef`, `chunkCount`, `bytes` and `Terminated`/`RecordingFailed` end reason (data-model.md `Session.recordingRef`, `Session.endReason`) and send the user-visible message `session ended: recording could not be stored (<reason>)`.
- [X] T051 [US2] Implement the replay reader in `pkg/kubeapiserver/workloadaccess/recording/reader.go` (shared by tests) and the client-side `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` with `--session N` (default latest), sleeping by frame deltas. It cannot import apiserver code, so keep the frame decoding in a small `staging/src/k8s.io/kubectl/pkg/cmd/access/frames.go` and keep the two formats in step through a shared fixture in T045 and `replay_test.go`.
- [X] T052 [US2] Add retention deletion to the controller in `pkg/controller/workloadaccess/retention.go`: stamp `retainUntil` (done in T033) and delete the request, with recordings removed by owner GC, once `now >= retainUntil`. Run as the controller identity that the deletion protection exempts (T017).
- [X] T053 [P] [US2] Add metrics `workload_access_active_sessions` and `workload_access_recorded_bytes_total` in `pkg/controller/workloadaccess/metrics/metrics.go` (shared registration) and update them from the session and recording paths (`contracts/events-webhook.md`, FR-033). Add metrics tests.

**Checkpoint**: US1, US2 and US3 deliver the full pod flow.

---

## Phase 6: User Story 4 - Keep a request current during an incident (Priority: P2)

**Goal**: Narrowing is immediate; widening is held pending until re-approved; open sessions are never interrupted by updates.

**Independent Test**: Quickstart Scenario 4.

### Tests for User Story 4

- [X] T054 [P] [US4] Strategy tests in `pkg/registry/access/workloadaccessrequest/update_test.go`: classify added target, added verb, longer duration, higher or removed `maxSessions` as widening (held in `status.pendingWidening`, spec reverted); removed target or verb, shorter duration and lower limit as narrowing (applied); requester and first approval time immutable; total beyond approval + 8 h rejected (data-model.md `WorkloadAccessRequest.status.activeUntil`); non-requester spec update rejected.
- [X] T055 [P] [US4] Approval-promotes-pending tests in `pkg/registry/access/workloadaccessrequest/storage/approval_test.go` (extend T016 file): approver must differ from requester, `approvedAt` unchanged, `activeUntil` recomputed within the 8 h cap.
- [X] T056 [P] [US4] Integration test in `test/integration/workloadaccess/update_test.go`: new target unusable until approval, narrowing effective at once, open session survives both, `done` revokes (US4-1 to US4-5).

### Implementation for User Story 4

- [X] T057 [US4] Implement the spec diff and widening/narrowing classifier in `pkg/registry/access/workloadaccessrequest/diff.go` and apply it in `PrepareForUpdate` (`strategy.go`), populating `WorkloadAccessRequest.status.pendingWidening` and `.status.lastUpdateDiff` (R9, FR-011, FR-012).
- [X] T058 [US4] Extend the `approval` subresource (`pkg/registry/access/workloadaccessrequest/storage/approval.go`) so `approve` on an `Active` request with `pendingWidening` promotes the pending spec (FR-011), and `deny` discards it. Phase-terminal rules from FR-009 still apply to non-pending requests without a pending widening.
- [X] T059 [US4] Emit `RequestUpdated` with the field diff from the controller by detecting `lastUpdateDiff` changes in `pkg/controller/workloadaccess/events.go` (central, idempotent emission per R13). Reuse in US7 for the other event types.
- [X] T060 [P] [US4] Show pending widening and `lastUpdateDiff` in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go`, and make `approve` indicate when it is approving a widening.

**Checkpoint**: US4 works without changing the authorizer, which still reads only `spec` and `status.activeUntil`.

---

## Phase 7: User Story 5 - Terminal services act for an engineer (Priority: P2)

**Goal**: Grant tokens bounded by live request state that open sessions and do nothing else.

**Independent Test**: Quickstart Scenario 5.

### Tests for User Story 5

- [X] T061 [P] [US5] Token minting tests in `pkg/registry/access/workloadaccessrequest/storage/token_test.go`: only the requester (UID) on an `Active` request, others 403, non-active 403, expiry `min(approvedAt+8h, requested ttl)`.
- [X] T062 [P] [US5] Authenticator and filter tests in `pkg/kubeapiserver/authenticator/workloadaccess_test.go` and `pkg/kubeapiserver/workloadaccess/filter/filter_test.go`: signature, audience and claim validation, `user.Info` equals the requester with the `Extra` marker, filter allows only `create` on `pods/exec|attach|portforward` and otherwise 403 `grant tokens may only open sessions`, unsynced cache or non-active request gives 403 `request state is not current; retry shortly`.
- [X] T063 [P] [US5] Integration test in `test/integration/auth/workloadaccess_token_test.go`: token opens a session, is refused after revoke, expiry, narrowing and session-limit exhaustion, still works after an extension, is refused for `get pods`, and is refused after restart until synced (US5-1 to US5-6).

### Implementation for User Story 5

- [X] T064 [US5] Add grant-token claims and generation/validation in `pkg/serviceaccount/` (new `grant_claims.go`, audience `access.k8s.io/grant`, claim `kubernetes.io/workloadaccessrequest`), reusing the existing signing key and `JWTTokenGenerator` plumbing. Token-scope claim may only intersect.
- [X] T065 [US5] Implement the `token` subresource in `pkg/registry/access/workloadaccessrequest/storage/token.go` (requester-only, `Active`-only), wired with the generator from T064 in `pkg/registry/access/rest/storage_access.go`.
- [X] T066 [US5] Implement the grant-token authenticator in `pkg/kubeapiserver/authenticator/workloadaccess.go` and add it to the authenticator union in `pkg/kubeapiserver/authenticator/config.go` (gated). It always reloads live request state (R7).
- [X] T067 [US5] Implement the handler filter in `pkg/kubeapiserver/workloadaccess/filter/filter.go` and insert it directly after authentication in `pkg/controlplane/apiserver/config.go` (gated).
- [X] T068 [US5] Extend the authorizer (T026) to enforce condition 5 of `contracts/authorization.md`: when the grant marker is present, the marker's request must be the covering request.
- [X] T069 [P] [US5] Document in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go` that tokens can be requested via the `token` subresource (no new kubectl verb, per `contracts/kubectl-access.md`). Skip if `describe` output has no natural place, and record that in the PR description.

**Checkpoint**: US5 works independently of US4 and US6.

---

## Phase 8: User Story 6 - Node-level debugging (Priority: P3)

**Goal**: Cluster-level approval of node targets, controller-created debug pods, a narrow PSA exemption.

**Independent Test**: Quickstart Scenario 6.

### Tests for User Story 6

- [X] T070 [P] [US6] Parity test in `pkg/controller/workloadaccess/debugpod/profile_test.go` asserting the pod spec matches kubectl's `sysadmin` profile output for the same node (R8 mitigation).
- [X] T071 [P] [US6] Nodeapproval tests in `pkg/registry/access/workloadaccessrequest/storage/nodeapproval_test.go`: requires `approve` on `workloadaccessrequests/nodeapproval` with an empty namespace, namespace admin gets 403 with the cluster-level hint, `approval` rejects node-target requests, node-ness is read from the stored object not from the body.
- [X] T072 [P] [US6] PSA exemption tests in `staging/src/k8s.io/pod-security-admission/admission/admission_test.go` for a generic `ExemptionFunc` hook (additive to static exemptions), and in `plugin/pkg/admission/workloadaccess/admission_test.go` for the narrow rule (controller username, name `wad-<request>-<node>`, label, `spec.nodeName`, approved active request with that node target).
- [X] T073 [P] [US6] Controller tests in `pkg/controller/workloadaccess/nodes_test.go`: debug pod created on approval, deleted on end, on revocation and on node deletion (request becomes `Unusable`).
- [X] T074 [P] [US6] Integration test in `test/integration/auth/workloadaccess_node_test.go`: restricted-PSA namespace pod admitted for an approved node request, same pod refused for an unapproved request, other users' pods unaffected (US6-1 to US6-5).

### Implementation for User Story 6

- [X] T075 [US6] Implement the `nodeapproval` subresource in `pkg/registry/access/workloadaccessrequest/storage/nodeapproval.go`, authorizing with an empty-namespace attribute through the request-info override described in R8, sharing the approve/deny/revoke logic with `approval.go`. Register in T012's resource map. Add `data-model.md`-cited validation for `WorkloadAccessRequest.spec.verbs` with Node targets (already in T011) to the update path, and enforce `WorkloadAccessPolicy.allowNodeTargets` (T041).
- [X] T076 [US6] Port the sysadmin profile builder to `pkg/controller/workloadaccess/debugpod/profile.go` with a comment pointing at the kubectl source of truth and why it is copied.
- [X] T077 [US6] Implement node debug-pod lifecycle in `pkg/controller/workloadaccess/nodes.go`: create `wad-<request>-<node>` with label `access.k8s.io/request`, owner reference and `spec.nodeName` on approval, set condition `NodeDebugPodsReady` (data-model.md `WorkloadAccessRequest.status.conditions`), delete on end or node removal, and mark `Unusable` when the node is gone.
- [X] T078 [US6] Add the generic `ExemptionFunc(ctx, attrs) bool` hook to `staging/src/k8s.io/pod-security-admission/admission/admission.go` (no `k8s.io/kubernetes` import).
- [X] T079 [US6] Implement `plugin/pkg/admission/workloadaccess/admission.go`: validate debug pod shape against the approved request and provide the exemption function to PSA (`contracts/authorization.md`, R8). Register the plugin in `pkg/kubeapiserver/options/plugins.go` and `pkg/kubeapiserver/options/admission.go` (gated), and set the callback in `plugin/pkg/admission/security/podsecurity/admission.go`.
- [X] T080 [P] [US6] Update `staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go` and `deny.go` to use `nodeapproval` when any target is a Node and to surface the cluster-level hint on 403 (`contracts/kubectl-access.md`).

**Checkpoint**: US6 works independently.

---

## Phase 9: User Story 7 - Notifications and escalation (Priority: P3)

**Goal**: Events for every lifecycle transition, optional webhook, sev1 escalation after 10 min without approving anything.

**Independent Test**: Quickstart Scenario 7.

### Tests for User Story 7

- [X] T081 [P] [US7] Event emission tests in `pkg/controller/workloadaccess/events_test.go` for Filed, Approved, Denied, RequestUpdated, Revoked, Expired, Escalated and SessionTerminated, with types per `contracts/events-webhook.md`, emitted once per transition.
- [X] T082 [P] [US7] Webhook tests in `pkg/controller/workloadaccess/webhook_test.go`: JSON body shape, 5 s timeout, 3 retries with backoff, failures logged and counted and never changing access state, `Escalated` sent once.
- [X] T083 [P] [US7] Escalation tests in `pkg/controller/workloadaccess/escalation_test.go` with a fake clock: sev1 pending at 10 min sets condition `Escalated` once (data-model.md `WorkloadAccessRequest.status.conditions`), non-sev1 does not escalate, answered requests do not, and the request is never approved.
- [X] T084 [P] [US7] Metrics tests in `pkg/controller/workloadaccess/metrics/metrics_test.go` for `workload_access_requests_total{result}` and `workload_access_approval_latency_seconds`.

### Implementation for User Story 7

- [X] T085 [US7] Extend `pkg/controller/workloadaccess/events.go` (from T059) to all event types, derived from status and phase deltas.
- [X] T086 [US7] Implement the webhook sender in `pkg/controller/workloadaccess/webhook.go`, with option `--workload-access-webhook-url` wired through the config types and `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` (T034). Run `make update` for config changes.
- [X] T087 [US7] Implement escalation in `pkg/controller/workloadaccess/escalation.go` with a delayed work queue keyed by request UID (R13).
- [X] T088 [US7] Add `workload_access_requests_total` and `workload_access_approval_latency_seconds` to `pkg/controller/workloadaccess/metrics/metrics.go`, register the metrics, and add them to the stable-metrics list at `test/instrumentation/testdata/` if the repo's instrumentation verify requires it.
- [X] T089 [P] [US7] Implement `staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go` (tail events for a request or the namespace) with a test.

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T090 [P] API roundtrip and fuzz coverage: add the new group to `pkg/api/testing/` roundtrip tests and confirm `pkg/apis/access/v1alpha1` roundtrip passes.
- [X] T091 [P] e2e test `test/e2e/auth/workload_access.go` (feature-tagged, Alpha): quickstart Scenarios 1 and 2.
- [X] T092 [P] SC-008 regression: run existing `test/integration/auth` and pod exec suites with the gate on and no opted-in namespace. Add a note in `test/integration/workloadaccess/gate_off_test.go` if any suite needs a gate flag. Finalise T021.
- [X] T093 [P] SC-007 benchmark in `test/integration/workloadaccess/latency_test.go` (median time-to-first-prompt delta ≤ 250 ms with and without a request).
- [X] T094 Security pass: confirm that the authorizer never returns Deny (FR-015), that nothing besides exec/attach/portforward on covered pods is granted (FR-016), that recordings are in no `view` path (FR-023), and that no system identity can approve (FR-008). Add any missing test to the test files above rather than creating new trivial ones.
- [X] T095 Run `make update` then `make verify` and fix findings that come from source changes (never edit generated files). Include boilerplate, import restrictions, API-lint (`api-rules` violation list updates require a justification in the PR) and the feature-gate lists.
- [X] T096 Run the unit and integration commands from the "Automated checks" block of `quickstart.md`, then run quickstart Scenarios 1–7 against a local cluster and record outcomes in the PR description.
- [X] T097 [P] Add user-facing documentation notes (PR description draft, not a repository Markdown file) listing the Alpha limits: per-request recording byte cap, 1000-session cap, UID-less authenticators cannot approve, `KUBECTL_ACCESS`, and operator steps (remove standing exec, label namespaces, bind `nodeapproval`).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: none.
- **Foundational (2)**: after Setup. Blocks all stories. T005 → T006 → T009; T010 → T011; T012 → T013–T018; T019 and T020 can proceed alongside the registry tasks once T009 is done.
- **US1 (3)**: after Foundational. MVP.
- **US3 (4)**: after US1's reservation (T029), as it extends T029 and the strategy.
- **US2 (5)**: after US1's `Connect` wrapper (T031). Recording is mandatory before shipping any session path to users (FR-022), so schedule it right after US1.
- **US4 (6)**: after Foundational and the strategy (T013). Independent of US1's session path but verified by it.
- **US5 (7)**: after US1 (authorizer and cache). Independent of US2–US4.
- **US6 (8)**: after Foundational, T016 and the controller skeleton (T033). Uses T078 (PSA hook) before T079.
- **US7 (9)**: after the controller skeleton (T033) and T059.
- **Polish (10)**: after the desired stories.

### Within Each Story

- Tests first, confirmed failing, then implementation.
- Types before registry, registry before controller and kubectl.
- Any change to types (T005/T006) requires re-running `make update` (T009).

### Parallel Opportunities

- Setup T002, T003 and T004 run in parallel.
- Foundational T005 and T007/T010 (different files) in parallel, as are T014, T019 and T020.
- All tests inside a story marked [P] run in parallel.
- After Foundational, US4, US5 and US6 can run in parallel by different developers (they touch distinct files, except the shared `approval.go` that US4 and US6 both extend: sequence T058 before T075).
- `kubectl` tasks in different files within a story can run in parallel.

---

## Parallel Example: User Story 1

```text
# Tests together:
Task: "Authorizer decision-table tests in plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go"
Task: "Session reservation tests in pkg/kubeapiserver/workloadaccess/session/reserve_test.go"
Task: "Session registry and closer tests in pkg/kubeapiserver/workloadaccess/session/registry_test.go"

# Then in parallel (different packages):
Task: "Implement the authorizer in plugin/pkg/auth/authorizer/workloadaccess/authorizer.go"
Task: "Implement slot reservation in pkg/kubeapiserver/workloadaccess/session/reserve.go"
```

## Parallel Example: User Story 6

```text
Task: "Parity test in pkg/controller/workloadaccess/debugpod/profile_test.go"
Task: "PSA exemption tests in staging/src/k8s.io/pod-security-admission/admission/admission_test.go"
Task: "Nodeapproval tests in pkg/registry/access/workloadaccessrequest/storage/nodeapproval_test.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 (API, gate, registry, four-eyes approval, cache, roles).
2. Phase 3 (US1). Validate with quickstart Scenario 1.
3. Do not enable for users before Phase 5 (US2): sessions must be recorded (FR-022). Treat US1 + US2 as the shippable MVP, with US1 alone as the first review slice.

### Incremental Delivery (PR-sized, matches plan.md Phasing)

1. API and gate (Phases 1–2).
2. Core loop (US1) then session limit and policy (US3).
3. Recording (US2).
4. Updates (US4).
5. Tokens (US5).
6. Node access (US6).
7. Notifications, escalation, retention polish, e2e (US7, Phase 10).

Each slice must keep the gate-off path unchanged and pass `make verify`.

### Decisions recorded while generating tasks

- US3 is sequenced before US2 despite its priority label because it depends only on the reservation code, and US2 depends on the `Connect` wrapper plus the writer. Both remain independently testable.
- The tasks spell out `kubectl` commands in each story rather than a separate kubectl phase, so each story is demonstrable from the CLI.
- Where the plan leaves exact files open (registry storage file names, controller option files), paths follow the neighbouring in-tree `lifecycle` and `eviction` examples. Adjust to the real tree during implementation without changing the task's intent.

### Decisions recorded during implementation

- The gate is registered at 1.38 (Alpha), not 1.39: the tree's binary version is 1.38, so a 1.39 gate could not be enabled in tests.
- The authorizer cannot return a context, so a filter puts a mutable holder in the request context and the authorizer publishes the covering request into it (`state.WithCoveringHolderFilter`).
- `workload-access-requester` also gets `update` on `approval`. Approve and deny still need the `approve`/`deny` verbs, checked in the REST handler, and a requester may only revoke their own request. This is how `kubectl access done` works.
- The grant-token filter wraps the endpoint handler, so it runs after authorization. The authenticator refuses tokens while the cache is unsynced (401). The authorizer's condition 5 covers the ordering.
- Exec/attach recordings are decoded per channel for websocket v4/v5 clients. SPDY clients are recorded raw (ch 0 = client to server, ch 1 = server to client).
- Strategy, update, policy, retention and approval tests live in `pkg/registry/access/workloadaccessrequest/strategy_test.go` instead of separate files. Node-approval routing is covered there and in `test/integration/workloadaccess`.
- Integration tests cannot exec because the test apiserver has no kubelet. They check authorization through SubjectAccessReview, and slot reservation through `session.Reserver` directly.
- T095: all code generators ran (protobuf for the new group only), `hack/update-openapi-spec.sh` ran, and the gofmt, boilerplate (new files), import-boss, import-aliases, featuregates, api-groups and prerelease-lifecycle-tag checks pass. A full `make verify` was not run.
- T096: the quickstart unit and integration commands were run through `go test`. Scenarios 1 and 5 are covered by integration tests. Scenarios 2, 3, 4, 6 and 7 are covered by unit and integration tests at the API layer, and were not run against a local cluster with a kubelet.

---

## Notes

- [P] tasks = different files, no dependency on incomplete tasks.
- [Story] label maps each task to its user story for traceability.
- Commit after each task or logical group, keeping slices reviewable. Per AGENTS.md, no `@mentions`, no `fixes #` keywords.
- When the PR is opened, disclose AI use, and remind the human author that they are responsible for all submitted changes (`CONTRIBUTING.md`).
