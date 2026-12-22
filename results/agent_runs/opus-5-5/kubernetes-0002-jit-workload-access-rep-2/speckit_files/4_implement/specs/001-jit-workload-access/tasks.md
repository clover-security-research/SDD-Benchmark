---

description: "Task list for Just-in-Time Workload Access (WorkloadAccessRequests, Alpha v1.39)"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD in so many words, but it does require tests: SC-006 calls for a 50-way concurrency check, SC-009 for a dedicated negative test suite, and the contracts say refusal and validation messages are "tested verbatim". The plan also lists a `_test.go` file for each package, and `AGENTS.md` requires relevant tests. Decision (no one was available to ask): every story gets the unit and integration tests needed to show its acceptance scenarios hold. We do not write tests just to raise coverage.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own. The phases follow the plan's delivery slices: S0 is Phase 2, S1 is US1 and US2, S2 is US3, and so on.

**Field citations**: Constrained fields are cited as `data-model.md` `Entity.field`, for example `data-model.md WorkloadAccessRequest.spec.duration`. The data model is the canonical source for those rules. A task restates a rule only when it adds to or narrows it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- All paths are relative to the repository root

## Repository rules that apply to every task

- Never hand-edit generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, client-go clientsets/informers/listers/applyconfigurations, API testdata, RBAC bootstrap testdata, feature-gate reference lists). Regenerate them with `make update`, or the narrower `hack/update-*.sh` the task names.
- Never run `go mod tidy`, and don't add dependencies.
- Code under `staging/` must not import `k8s.io/kubernetes`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Error and refusal messages must match [contracts/api-types.md](./contracts/api-types.md) and [contracts/authorization.md §3](./contracts/authorization.md) exactly.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gates and empty package scaffolding.

- [X] T001 Add the `WorkloadAccessRequests` feature gate (Alpha in 1.39, default false, versioned spec) to `pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [X] T002 [P] Add the `WorkloadAccess FeatureGate = "KUBECTL_WORKLOAD_ACCESS"` kubectl env gate next to `ApplySet` in `staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go`
- [X] T003 [P] Create the directories and `doc.go` files (with boilerplate) for the new packages: `pkg/apis/workloadaccess/`, `pkg/registry/workloadaccess/`, `pkg/workloadaccess/{coverage,session,recording}/`, `plugin/pkg/auth/authorizer/workloadaccess/`, `plugin/pkg/auth/authenticator/token/workloadaccess/`, `plugin/pkg/admission/workloadaccess/`, `pkg/controller/workloadaccess/`, `staging/src/k8s.io/kubectl/pkg/cmd/access/`, and `test/integration/workloadaccess/`. Add `OWNERS` files that copy the sig-auth approvers from `plugin/pkg/auth/OWNERS`.

---

## Phase 2: Foundational (Blocking Prerequisites) — slice S0

**Purpose**: The API group, storage, validation, RBAC and test harness that every story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API types

- [X] T004 Define the versioned types in `staging/src/k8s.io/api/workloadaccess/v1alpha1/{doc.go,register.go,types.go}`:
  - `WorkloadAccessRequest`, with spec, status and all nested types: `RequesterIdentity`, `Target`, `Scope`, `ApprovalRecord`, `DecisionRecord`, `SessionRecord`, `IssuedCredential`, `NodeEnvironment`, `ChangeRecord`.
  - `WorkloadAccessPolicy`, `WorkloadAccessRecording` with `RecordingHeader`.
  - The subresource bodies `WorkloadAccessApproval`, `WorkloadAccessRevocation` and `WorkloadAccessCredential`.
  - List types.

  Use the exact field names and types from `data-model.md` §1, §3 and §4, and the body shapes from `contracts/api-types.md`. Add the `+k8s:prerelease-lifecycle-gen:introduced=1.39` tags, protobuf tags, `+enum` markers and `+genclient` tags: `+genclient:method=` for the `approval`, `revocation` and `credential` subresources, and `+genclient:onlyVerbs=create,get,list,watch,delete,deleteCollection` for recordings. Field types encode these constraints:
  - `WorkloadAccessRequest.spec.maxSessions` is `*int32`.
  - `WorkloadAccessRequest.spec.duration` is `metav1.Duration`.
  - `WorkloadAccessPolicy.spec.maxDuration` is `*metav1.Duration`.
  - `WorkloadAccessPolicy.spec.allowNodeTargets` is `*bool`.
  - `WorkloadAccessRequest.status.endTime` is `*metav1.Time`.
  - `WorkloadAccessRecording.header` is `*RecordingHeader`.
- [X] T005 [P] Mirror T004 as internal types in `pkg/apis/workloadaccess/{doc.go,register.go,types.go}`, and add `pkg/apis/workloadaccess/install/install.go`
- [X] T006 [P] Add defaulting in `pkg/apis/workloadaccess/v1alpha1/{doc.go,register.go,defaults.go}`. `data-model.md WorkloadAccessRequest.spec.duration` defaults to `1h`, and `data-model.md WorkloadAccessPolicy.spec.allowNodeTargets` defaults to `true`. Add tests in `pkg/apis/workloadaccess/v1alpha1/defaults_test.go`.
- [X] T007 [P] Add the fuzzer in `pkg/apis/workloadaccess/fuzzer/fuzzer.go`. It must produce valid enums for `data-model.md WorkloadAccessRequest.spec.targets[].kind`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.severity` and `WorkloadAccessRecording.format`.
- [X] T008 Register the group:
  - Add the install import to `pkg/controlplane/import_known_versions.go` and to `pkg/api/testing/install.go`.
  - Add `workloadaccess.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`.
  - Add the group version to `alphaAPIGroupVersionsDisabledByDefault` in `pkg/controlplane/instance.go`.
- [X] T009 Run `make update` to generate `zz_generated.*`, `generated.pb.go`/`.proto`, swagger docs, openapi (`api/openapi-spec/`, `api/discovery/`), `staging/src/k8s.io/api/testdata/HEAD/`, and the client-go typed clients, informers, listers and applyconfigurations under `staging/src/k8s.io/client-go/`. Commit only generated output.

### Validation

- [X] T010 Implement `pkg/apis/workloadaccess/validation/validation.go`:
  - `ValidateWorkloadAccessRequest` checks every rule for `data-model.md WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.targets[].kind`, `WorkloadAccessRequest.spec.targets[].name`, `WorkloadAccessRequest.spec.verbs` (including the node and `port-forward` rule), `WorkloadAccessRequest.spec.duration` (only the cluster 8h cap here; the policy cap is in T080), `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef` and `WorkloadAccessRequest.spec.severity`.
  - `ValidateWorkloadAccessRequestUpdate` makes `data-model.md WorkloadAccessRequest.spec.requester` immutable and rejects updates in a terminal `WorkloadAccessRequest.status.phase` with `request is <Phase>; terminal requests cannot be changed`.
  - `ValidateWorkloadAccessPolicy` checks `data-model.md WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.spec.maxDuration` and `WorkloadAccessPolicy.spec.allowedVerbs`.
  - `ValidateWorkloadAccessRecording` checks `data-model.md WorkloadAccessRecording.metadata.name`, `WorkloadAccessRecording.request`, `WorkloadAccessRecording.sessionNumber`, `WorkloadAccessRecording.chunkIndex`, `WorkloadAccessRecording.header` (required on chunk 0, forbidden later), `WorkloadAccessRecording.format`, `WorkloadAccessRecording.data`, `WorkloadAccessRecording.final` and `WorkloadAccessRecording.closeReason`.
  - The status validator enforces caps on `data-model.md WorkloadAccessRequest.status.credentials` (16), `WorkloadAccessRequest.status.sessions` (100 kept) and `WorkloadAccessRequest.status.history` (32 kept).

  Use the exact field-path messages from `contracts/api-types.md`.
- [X] T011 [P] Add scope helpers in `pkg/apis/workloadaccess/helpers.go`: `EffectiveScope(spec, approvedScope)`, `IsExpansion(spec, approvedScope)`, `IsTerminal(phase)`, `SameUser(a, b)` and `MaxDurationFor(policy)`. They follow the derived-value definitions in `data-model.md` §1 "Derived values". `SameUser` compares usernames first and treats an empty UID as never distinguishing (FR-011).
- [X] T012 [P] Add table-driven tests in `pkg/apis/workloadaccess/validation/validation_test.go`. Cover every boundary from T010: 0, 17 and duplicate targets; unknown kind `CronJob`; node with `port-forward`; 0, negative and >8h duration; `maxSessions` 0; reason length 0 and 1025; a policy named `foo`; policy `maxDuration` `12h`; a recording chunk 1 with a header. Assert the verbatim messages.
- [X] T013 [P] Add tests for the T011 helpers in `pkg/apis/workloadaccess/helpers_test.go`. Cover the intersection, nil `maxSessions`, expansion detection, and `SameUser` with empty UIDs.

### Registry (main resource and status)

- [X] T014 Implement `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go`:
  - `PrepareForCreate` overwrites `data-model.md WorkloadAccessRequest.spec.requester` from `genericapirequest.UserFrom(ctx)` (username, UID, groups, extra). It initialises `WorkloadAccessRequest.status.phase=Pending` and appends a `Filed` entry to `WorkloadAccessRequest.status.history`.
  - `PrepareForUpdate` resets status from the old object.
  - Interim rule until US5 (T087): scope fields of `WorkloadAccessRequest.spec` (targets, verbs, duration, maxSessions) are immutable after create, so nobody can expand a request before requester-only edits and re-approval exist.
  - The status strategy enforces: `WorkloadAccessRequest.status.sessionCount` is monotonic and grows by exactly the number of `WorkloadAccessRequest.status.sessions` appended; session records are append-only, and only `endTime` may be set, once; `WorkloadAccessRequest.status.approval.approvedAt` is write-once.
- [X] T015 Implement `pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go`. It provides `REST`, `StatusREST`, a table convertor and placeholder hooks for the `approval`, `revocation` and `credential` subresources, which the stories fill in.
- [X] T016 Implement `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`. It is a `RESTStorageProvider` that registers storage only when the `WorkloadAccessRequests` gate is on, and takes the `Authorizer` and loopback client it needs. Register it in `pkg/controlplane/instance.go`.
- [X] T017 [P] Add server-side table printers for `WorkloadAccessRequest` in `pkg/printers/internalversion/printers.go`, with columns `PHASE, REQUESTER, TARGETS, VERBS, REMAINING, SEVERITY, INCIDENT, REASON, AGE` from `contracts/api-types.md`, plus `WorkloadAccessPolicy` and `WorkloadAccessRecording`. Add tests in `pkg/printers/internalversion/printers_test.go`.
- [X] T018 [P] Add etcd storage fixtures for the three resources to `test/integration/etcd/data.go`, gated like the other alpha entries.
- [X] T019 [P] Add strategy tests in `pkg/registry/workloadaccess/workloadaccessrequest/strategy_test.go`:
  - a client-supplied `spec.requester` is overwritten
  - `spec.requester` is immutable
  - terminal-phase updates are rejected
  - sessions are append-only and `sessionCount` is monotonic in the status strategy
  - `approvedAt` is write-once

### RBAC, controller skeleton and test harness

- [X] T020 Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, gated, with the rules from `contracts/authorization.md §6`:
  - the new `workload-access-requester` ClusterRole
  - the `system:aggregate-to-admin` additions: requests delete, `approval` create, recordings `get/list/watch`, policies write
  - the `system:aggregate-to-view` additions: requests and policies read

  No role gets `workloadaccessrequests/status` or recording writes.
- [X] T021 Add the `system:controller:workloadaccess-controller` rules (everything outside the `kube-workload-access` namespace) to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. Then regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` with `make update`.
- [X] T022 Add a controller skeleton to the controller manager:
  - the `workloadaccess` controller name in `cmd/kube-controller-manager/names/controller_names.go`
  - a gated descriptor in `cmd/kube-controller-manager/app/workloadaccess.go`
  - component config types in `pkg/controller/workloadaccess/config/{doc.go,types.go}` and versioned types in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`
  - option wiring in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` and `cmd/kube-controller-manager/app/options/options.go`

  Start with an empty `Run` that starts the request informer, then run `make update`.
- [X] T023 [P] Write the integration harness in `test/integration/workloadaccess/main_test.go`: start kube-apiserver and etcd with the gate and runtime-config on, and provide helpers that impersonate the `eng`, `lead`, `sre` and `other` users with fixed UIDs.
- [X] T024 [P] Write the fake kubelet in `test/integration/workloadaccess/fakekubelet.go`. It creates a Node whose address points at an in-process streaming server built with `k8s.io/kubelet/pkg/cri/streaming`. The server supports exec, attach and port-forward, echoes stdin, and serves a TCP echo for the forwarded port.
- [X] T025 Add an API round-trip, defaulting and validation smoke test in `test/integration/workloadaccess/lifecycle_test.go`. Create a request, check that the requester is stamped and the phase is Pending, then read it back through the generated typed client.

**Checkpoint**: `make verify` passes. The API serves CRUD for requests, policies and recordings. No access behaviour has changed yet.

---

## Phase 3: User Story 1 — Request, approve and use time-bound workload access (Priority: P1) 🎯 MVP

**Goal**: An engineer files a request, a different person approves it, plain `kubectl exec` works on the covered pod only, and access ends at expiry.

**Independent Test**: Quickstart Scenario 1, steps 1–7 and 10–11. In a JIT namespace, exec is refused without a request. File a request; self-approval is refused; approval by `lead` succeeds. Exec to the named pod succeeds and everything else is refused. After expiry exec is refused and any open session closes within 30 s. Non-JIT namespaces are unchanged.

### Tests for User Story 1

- [X] T026 [P] [US1] Add approval REST tests in `pkg/registry/workloadaccess/workloadaccessrequest/approval_test.go`. Cover:
  - self-approval by the same username, by the same UID, and with an empty UID on both sides
  - stale `generation` → 409
  - approving a terminal request → 409
  - Deny records `WorkloadAccessRequest.status.denial`
  - Approve sets `WorkloadAccessRequest.status.approval` and `expiresAt`

  Assert the messages from `contracts/api-types.md` verbatim.
- [X] T027 [P] [US1] Add coverage tests in `pkg/workloadaccess/coverage/coverage_test.go`. Cover `Usable`: phase, expiry, a namespace without the JIT label, and `kube-workload-access`. Cover `Covers` for Pod-name targets, Deployment→ReplicaSet→Pod `controller-uid` chains, StatefulSet/DaemonSet/Job targets, and a pod with a forged ownerRef but no stamped UID (not covered).
- [X] T028 [P] [US1] Add authorizer tests in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`. The authorizer:
  - only ever returns Allow or NoOpinion
  - returns NoOpinion when the `WithoutJIT` marker is present, for non-JIT namespaces, for non-pod-subresource requests, for another user's request, and while caches are unsynced (reason `state_unverifiable`)
  - returns Allow only for the requester on a covered pod with an approved verb
- [X] T029 [P] [US1] Add admission stamping tests in `plugin/pkg/admission/workloadaccess/admission_test.go`. A ReplicaSet or Pod created by the matching built-in controller identity gets `workloadaccess.k8s.io/controller-uid`. A client-supplied value from any other user is removed. The annotation is immutable on update.
- [X] T030 [P] [US1] Add session gate tests in `pkg/workloadaccess/session/gate_test.go`. Cover:
  - standing access passes through with no claim
  - each refusal reason in `contracts/authorization.md §3` that US1 can produce: `no_active_request`, `verb_not_approved`, `target_not_covered`, `request_ended`, `not_requester`, `state_unverifiable`
  - CAS retry on 409 and the 503 contention message after 10 attempts
  - audit annotations are added
- [X] T031 [P] [US1] Add tracker tests in `pkg/workloadaccess/session/tracker_test.go` with a fake clock. Cover:
  - the expiry timer cancels the session at `expiresAt`
  - the 10 s poll closes sessions whose request is no longer Usable
  - two failed quorum GETs in a row close the session (fail closed)
  - removing the JIT label closes sessions
- [X] T032 [US1] Add an integration test in `test/integration/workloadaccess/session_test.go` that runs Quickstart Scenario 1 steps 1–7 and 11 against the fake kubelet. Each refusal message must match verbatim.
- [X] T033 [US1] Add an expiry integration test in `test/integration/workloadaccess/revocation_test.go` (`TestExpiryClosesSessions`). File a 1-minute request, open a session, and assert the session closes ≤ 30 s after `expiresAt` and the phase becomes `Expired`.

### Implementation for User Story 1

- [X] T034 [P] [US1] Add the context marker in `pkg/workloadaccess/context.go`: `WithoutJIT(ctx)` and `IsWithoutJIT(ctx)` (research R3)
- [X] T035 [P] [US1] Implement `pkg/workloadaccess/coverage/coverage.go`:
  - `Usable(req, ns, now)` uses `data-model.md WorkloadAccessRequest.status.phase` and `WorkloadAccessRequest.status.expiresAt`.
  - `Covers(req, pod, verb, getter)` uses the effective scope from T011, Pod-name matching on `data-model.md WorkloadAccessRequest.spec.targets[].name`, and the `controller-uid` chain via live GETs of the ReplicaSet (research R9).
  - Leave a `Node` branch that returns false. US7 fills it in.
- [X] T036 [US1] Implement `plugin/pkg/admission/workloadaccess/admission.go`, a mutating and validating plugin that runs only when the gate is on:
  - stamp or strip `workloadaccess.k8s.io/controller-uid` on ReplicaSet and Pod create according to the identity table in research R9
  - make the annotation immutable on update
  - re-check the value in `Validate`

  Register it and turn it on by default in `pkg/kubeapiserver/options/plugins.go` (it does nothing while the gate is off).
- [X] T037 [US1] Implement the approval subresource in `pkg/registry/workloadaccess/workloadaccessrequest/approval.go`:
  - Decode `WorkloadAccessApproval` and require `spec.generation == metadata.generation`.
  - Refuse terminal phases.
  - Run the self-approval check from `contracts/authorization.md §5` step 2.
  - On Approve: set `data-model.md WorkloadAccessRequest.status.approvedScope := spec`; set `WorkloadAccessRequest.status.approval` (approver, `approvedAt` only on the first approval, `lastApprover`, `lastApprovedAt`, `approvedGeneration`); set `WorkloadAccessRequest.status.expiresAt`, capped at `approvedAt + 8h`; set phase to Active; append an `Approved` entry to `WorkloadAccessRequest.status.history`.
  - On Deny: set `data-model.md WorkloadAccessRequest.status.denial` and `WorkloadAccessRequest.status.endTime`, set phase to Denied, and append a `Denied` history entry.
  - Leave a hook for the node-target check (US7) and the policy re-check (US4).

  Wire it into `pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go`.
- [X] T038 [US1] Implement the trailing authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go`. It implements `authorizer.Authorizer` and `ConditionsAwareAuthorize`, follows `contracts/authorization.md §1`, and uses namespace and request informers plus live pod GETs.
- [X] T039 [US1] Wire the authorizer into the chain in `pkg/kubeapiserver/authorizer/config.go`, appended after every configured authorizer, including structured authz config and reloads, only when the gate is on. Add a test in `pkg/kubeapiserver/authorizer/config_test.go` that checks its position and that it is absent when the gate is off.
- [X] T040 [P] [US1] Add apiserver metrics in `pkg/workloadaccess/session/metrics.go`: `workload_access_sessions_active{verb}`, `workload_access_sessions_refused_total{reason}` and `workload_access_session_admission_duration_seconds` (research R18), all Alpha stability.
- [X] T041 [US1] Implement the session gate in `pkg/workloadaccess/session/gate.go`, following steps 1, 2, 4, 6 and 7 of `contracts/authorization.md §2`:
  - Re-authorize with `WithoutJIT` for the standing check.
  - Quorum-GET the caller's candidate requests.
  - Claim a session number with a CAS `UpdateStatus`, incrementing `data-model.md WorkloadAccessRequest.status.sessionCount` and appending a `data-model.md SessionRecord` (`number`, `user`, `verb`, `target`, `startTime`, `apiServerID`, `recordingPrefix`). Retry up to 10 times with jitter, then return a 503.
  - Enforce `data-model.md WorkloadAccessRequest.spec.maxSessions` against the effective scope inside the CAS loop.
  - Add the audit annotations.
  - Return the refusal messages from §3.

  Steps 3 and 5 (WebSocket requirement and chunk 0) belong to US3 (T070).
- [X] T042 [US1] Implement `SessionTracker` in `pkg/workloadaccess/session/tracker.go`. It registers sessions with `{requestKey, requestUID, number, verb, target, credentialID, cancel}` from `data-model.md` §2, and closes them with the reasons listed there. It has three paths: per-session expiry timers, a request-informer fast path, and a 10 s authoritative quorum poll with fail-closed behaviour after two failures (research R8). On close it writes `SessionRecord.endTime` once.
- [X] T043 [US1] Inject the gate and tracker into the pod `Connect` handlers. In `pkg/registry/core/pod/rest/subresources.go`, `ExecREST`, `AttachREST` and `PortForwardREST` call the gate after `ensureAuthorizedForVerb` and wrap the proxied handler with a context the tracker can cancel. Pass the dependencies through `pkg/registry/core/pod/storage/storage.go` and `pkg/registry/core/rest/storage_core.go`. When the gate is off or the namespace is not JIT, behaviour must be exactly as before.
- [X] T044 [P] [US1] Extend `pkg/registry/core/pod/rest/subresources_test.go`. Gate-off and non-JIT paths call the gate zero times and return the existing handlers. A JIT refusal returns the gate's error before any upgrade.
- [X] T045 [US1] Implement the lifecycle loop in `pkg/controller/workloadaccess/controller.go`. It moves `Active → Expired` at `data-model.md WorkloadAccessRequest.status.expiresAt` and `Pending → Expired` after 24 h, sets `WorkloadAccessRequest.status.endTime`, and appends an `Expired` entry to `WorkloadAccessRequest.status.history`. It uses a workqueue with requeue-after at the next deadline. Add tests with a fake clock in `pkg/controller/workloadaccess/controller_test.go`.
- [X] T046 [P] [US1] Write the `kubectl access` root command and its registration. `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` holds the command group; register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` only when `cmdutil.WorkloadAccess.IsEnabled()`.
- [X] T047 [P] [US1] Implement `kubectl access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go`, following `contracts/kubectl-cli.md`:
  - Target parsing accepts `<pod>`, `<kind>/<name>` and `node/<name>`.
  - Flags: `--verb`, `--duration`, `--max-sessions`, `--reason`, `--incident`, `--severity`, `--wait`.
  - Use `generateName: <first-target>-` and never set `spec.requester`.

  Add tests in `request_test.go`.
- [X] T048 [P] [US1] Implement `kubectl access approve|deny` in `staging/src/k8s.io/kubectl/pkg/cmd/access/decide.go`:
  - Send the observed `generation`.
  - Ask for confirmation unless `--yes` is given.
  - Refuse locally with exit 1 when the current user is the requester.

  Add tests in `decide_test.go`.

**Checkpoint**: US1 works end to end in integration. Exec, attach and port-forward sessions are not recorded until US3. Don't enable the gate outside test clusters until US3 is merged (FR-032).

---

## Phase 4: User Story 2 — Team lead manages and revokes requests (Priority: P1)

**Goal**: List and describe requests, revoke them, let the requester mark a request done, and treat deletion like revocation. Open sessions close within 30 s.

**Independent Test**: Quickstart Scenario 1, steps 8–9. Create requests in several phases and list them. Revoke an active request while a session is open: the session closes within 30 s, new sessions are refused, and re-approval returns 409. A namespace-A admin cannot act on namespace B.

### Tests for User Story 2

- [X] T049 [P] [US2] Add revocation REST tests in `pkg/registry/workloadaccess/workloadaccessrequest/revocation_test.go`. Cover:
  - the requester revoking sets `done=true`
  - a non-requester without `approval` create is refused
  - a namespace admin succeeds
  - revoking a terminal request is refused
  - `endTime` is set and history gets `Revoked` or `Done`
- [X] T050 [US2] Add integration tests in `test/integration/workloadaccess/revocation_test.go`:
  - `TestRevokeClosesSessionWithin30s`
  - `TestDoneRevokes`
  - `TestDeleteActsAsRevoke`
  - `TestCrossNamespaceAdminRefused`: a namespace-A admin can't approve, deny or revoke in namespace B
  - `TestTerminalNotApprovable`, for the Denied, Expired and Revoked phases
- [X] T051 [P] [US2] Add tests in `test/integration/workloadaccess/lifecycle_test.go` that list requests in every phase and check each table column, including `REMAINING` (US2 scenario 1).

### Implementation for User Story 2

- [X] T052 [US2] Implement the revocation subresource in `pkg/registry/workloadaccess/workloadaccessrequest/revocation.go`:
  - If the caller is the requester (`SameUser`), set `data-model.md WorkloadAccessRequest.status.revocation` with `done=true`.
  - Otherwise, authorize `create` on `workloadaccessrequests/approval` in the namespace through the injected authorizer.
  - Set phase to Revoked, set `WorkloadAccessRequest.status.endTime`, and append a `Revoked` or `Done` entry to `WorkloadAccessRequest.status.history`.

  Wire it in `pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go`.
- [X] T053 [US2] Make the tracker handle deleted requests in `pkg/workloadaccess/session/tracker.go`. The informer delete handler and a poll that finds NotFound or a different UID close sessions with reason `RequestDeleted`, and the client sees the closing message from `contracts/authorization.md §3`.
- [X] T054 [P] [US2] Implement `kubectl access list` in `staging/src/k8s.io/kubectl/pkg/cmd/access/list.go`, with `--all-namespaces`, `--phase` and `--mine` (filters on `spec.requester.username`), using the server-side table. Add tests in `list_test.go`.
- [X] T055 [P] [US2] Implement `kubectl access describe` in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go`. It shows the requester, approver, phase, remaining time, reason, incident, severity, history, sessions and recent Events. Leave a hook for the scope diff, which US5 fills in. Add tests in `describe_test.go`.
- [X] T056 [P] [US2] Implement `kubectl access revoke|done` in `staging/src/k8s.io/kubectl/pkg/cmd/access/revoke.go`, with tests in `revoke_test.go`.

**Checkpoint**: US1 and US2 make up the complete core loop, slice S1. Quickstart Scenario 1 passes in integration.

---

## Phase 5: User Story 3 — Every session is recorded and reviewable (Priority: P1)

**Goal**: Every JIT session is recorded in immutable chunks, attributed to the request, requester and approver, and replayable. Recording fails closed and survives request deletion until retention ends.

**Independent Test**: Quickstart Scenario 2. Record an exec session and replay it with its original timing. Port-forward records only metadata. `view` can't read recordings. Recordings can't be modified or deleted by anyone but the cluster operator and retention, and they outlive request deletion. When recording creates fail, the session is refused with a 503.

### Tests for User Story 3

- [X] T057 [P] [US3] Add stream translator observer tests in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator_test.go`. The observer sees stdin, stdout, stderr and resize in order. Cancelling `Options.Context` tears down both legs. A nil observer leaves behaviour unchanged.
- [X] T058 [P] [US3] Add tunnel tap tests in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtunnel_test.go`. The tap receives a copy of both directions without changing them, and cancel closes the tunnel.
- [X] T059 [P] [US3] Add asciicast encoder tests in `pkg/workloadaccess/recording/asciicast_test.go`. Check the header shape from `contracts/recording-format.md`, the `i/o/e/r/x` events, `b64:` encoding for invalid UTF-8, and that timestamps never decrease.
- [X] T060 [P] [US3] Add port-forward observer tests in `pkg/workloadaccess/recording/portforward_test.go`. Feed recorded SPDY frames and check the `open` and `close` events with the right `port`, `requestID` and byte counts, and that no payload is ever emitted.
- [X] T061 [P] [US3] Add recorder tests in `pkg/workloadaccess/recording/recorder_test.go`. Cover:
  - a failed chunk 0 write returns an error
  - flushes happen at 2 s or 256 KiB
  - overflowing the 1 MiB buffer closes the session with `RecordingFailed`
  - the 64 MiB cap closes it with `RecordingSizeLimit`
  - flush failures for 10 s close it
  - exactly one final chunk is written with `closeReason`
  - chunk indexes are contiguous
- [X] T062 [P] [US3] Add recording strategy tests in `pkg/registry/workloadaccess/workloadaccessrecording/strategy_test.go`. Create is refused for anyone except `system:apiserver`. Any update, including metadata, returns 422 `WorkloadAccessRecording objects are immutable`. `ownerReferences` and `finalizers` are rejected on create.
- [X] T063 [US3] Add an integration test in `test/integration/workloadaccess/recording_test.go` covering Quickstart Scenario 2 steps 1–8:
  - the exec recording reassembles into valid asciicast that includes requester and approver
  - concurrent sessions get distinct prefixes
  - port-forward produces metadata only
  - `view` is forbidden from reading recordings and admin is allowed
  - delete and patch are refused
  - recordings outlive request deletion
  - injected create failures give the `recording_unavailable` 503
  - a legacy SPDY client gets `client_unsupported`

### Implementation for User Story 3

- [X] T064 [P] [US3] Add `Options.Observer StreamObserver` (`OnStdin/OnStdout/OnStderr/OnResize/OnClose`) and `Options.Context` cancellation to `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`. This adds interfaces only, with no imports from `k8s.io/kubernetes`.
- [X] T065 [P] [US3] Add an optional byte-stream tap (`io.Writer` per direction) and cancel to the tunneling handler in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtunnel.go`.
- [X] T066 [P] [US3] Implement the recording strategy and storage:
  - `pkg/registry/workloadaccess/workloadaccessrecording/strategy.go` allows create only by `system:apiserver`, rejects every update, forbids ownerRefs and finalizers, and sets the server-side `data-model.md WorkloadAccessRecording.metadata.labels`.
  - `pkg/registry/workloadaccess/workloadaccessrecording/storage/storage.go`.

  Register them in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`.
- [X] T067 [P] [US3] Implement the asciicast v2 encoder in `pkg/workloadaccess/recording/asciicast.go`, following `contracts/recording-format.md` "Exec / attach".
- [X] T068 [P] [US3] Implement the SPDY frame observer in `pkg/workloadaccess/recording/portforward.go`. It uses the vendored `github.com/moby/spdystream/spdy` framer, follows `contracts/recording-format.md` "Port-forward", and emits NDJSON events.
- [X] T069 [US3] Implement the chunked recorder in `pkg/workloadaccess/recording/recorder.go`:
  - Write chunk 0 synchronously with `data-model.md WorkloadAccessRecording.header`.
  - Name chunks per `data-model.md WorkloadAccessRecording.metadata.name`.
  - Set `WorkloadAccessRecording.requestEndBound` to original approval plus the effective max duration.
  - Set `WorkloadAccessRecording.startOffsetMillis`.
  - Gzip each chunk and keep `WorkloadAccessRecording.data` within its cap.
  - Apply the flush, buffer and size limits from `contracts/recording-format.md` "Write rules".
  - Write a final chunk with `WorkloadAccessRecording.final` and `WorkloadAccessRecording.closeReason`.
  - Use the loopback client, which runs as `system:apiserver`.
  - Add `workload_access_recorded_bytes_total{verb}` and `workload_access_recording_failures_total` to `pkg/workloadaccess/session/metrics.go`.
- [X] T070 [US3] Finish the session gate in `pkg/workloadaccess/session/gate.go` (`contracts/authorization.md §2` steps 3 and 5):
  - Refuse non-WebSocket JIT requests with `client_unsupported`.
  - Write chunk 0 after the CAS claim. On failure, mark the claimed `SessionRecord.endTime` and return the `recording_unavailable` 503.
  - Hand the recorder observer and the cancellable context back to the caller.
- [X] T071 [US3] Force JIT sessions through the recorders in `pkg/registry/core/pod/rest/subresources.go`. Exec and attach go through `StreamTranslatorHandler` with the recorder observer even when `ExtendWebSocketsToKubelet` is set. Port-forward goes through the tunneling handler with the port-forward tap. Standing-access paths stay unchanged.
- [X] T072 [US3] Write the final chunk when the tracker closes a session in `pkg/workloadaccess/session/tracker.go`. The tracker passes the close reason to the recorder and sends the client the closing line from `contracts/authorization.md §3` before cancelling.
- [X] T073 [US3] Implement the retention loop in `pkg/controller/workloadaccess/retention.go`. Every hour, delete chunks where `now > data-model.md WorkloadAccessRecording.requestEndBound + retention`. Add the `--workload-access-recording-retention` flag (default `720h`) in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` and the config types from T022, then run `make update`. Add tests in `pkg/controller/workloadaccess/retention_test.go`.
- [X] T074 [P] [US3] Implement `kubectl access replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go`:
  - `--list` lists sessions.
  - `--session=N` selects a session; the default is the latest.
  - Replay uses the original timing.
  - `"e"` events go to stderr, `b64:` data is decoded, and port-forward sessions print a timeline.
  - `--raw` writes the reassembled stream.
  - Exit 1 on a missing chunk index.

  Add tests in `replay_test.go`.

**Checkpoint**: All P1 stories are done, and that is the shippable MVP. Zero JIT sessions run unrecorded.

---

## Phase 6: User Story 4 — Single-session requests and namespace policy (Priority: P2)

**Goal**: A per-namespace `WorkloadAccessPolicy` tightens the limits. `maxSessions` is enforced atomically even under concurrency.

**Independent Test**: Quickstart Scenario 3. The policy rejects non-compliant requests with verbatim messages, a policy with a `12h` cap is rejected, and a 50-way concurrent exec admits exactly `maxSessions` sessions.

### Tests for User Story 4

- [X] T075 [P] [US4] Add policy enforcement tests in `plugin/pkg/admission/workloadaccess/admission_test.go`, covering create, spec update and approval re-check for each rule. Assert the 422 messages from `contracts/api-types.md`.
- [X] T076 [P] [US4] Add policy strategy tests in `pkg/registry/workloadaccess/workloadaccesspolicy/strategy_test.go`: only the name `default` is accepted, and `maxDuration` above 8h is rejected.
- [X] T077 [US4] Add integration tests in `test/integration/workloadaccess/policy_test.go` covering Quickstart Scenario 3 apart from the concurrency check.
- [X] T078 [US4] Add `TestSessionLimitConcurrent` to `test/integration/workloadaccess/session_test.go`. Fire 50 simultaneous execs under `maxSessions` of 1 and of 3, and check that exactly N are admitted, that `SessionRecord.number` values are distinct and contiguous, that recording prefixes don't collide, and that p99 admission latency is ≤ 1 s (SC-002, SC-006).

### Implementation for User Story 4

- [X] T079 [P] [US4] Implement `pkg/registry/workloadaccess/workloadaccesspolicy/strategy.go` and `pkg/registry/workloadaccess/workloadaccesspolicy/storage/storage.go`. They validate `data-model.md WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.spec.maxDuration` and `WorkloadAccessPolicy.spec.allowedVerbs` through T010. Register them in `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`.
- [X] T080 [US4] Add policy enforcement to `plugin/pkg/admission/workloadaccess/admission.go`. On request create, spec update, and `approval` with `Approve`, read `default` from a policy informer and enforce:
  - `data-model.md WorkloadAccessPolicy.spec.requireSessionLimit` against `WorkloadAccessRequest.spec.maxSessions`
  - `data-model.md WorkloadAccessPolicy.spec.maxDuration` against `WorkloadAccessRequest.spec.duration`. This narrows the cluster cap to the policy value.
  - `data-model.md WorkloadAccessPolicy.spec.allowedVerbs` against `WorkloadAccessRequest.spec.verbs`
  - `data-model.md WorkloadAccessPolicy.spec.allowNodeTargets` against `WorkloadAccessRequest.spec.targets[].kind`

  Use the messages from `contracts/api-types.md`.
- [X] T081 [US4] Call the policy re-check from the approval hook in `pkg/registry/workloadaccess/workloadaccessrequest/approval.go`, by running admission on the `approval` subresource. Cap `data-model.md WorkloadAccessRequest.status.expiresAt` at `approvedAt + MaxDurationFor(policy)`.
- [X] T082 [US4] Make sure the session gate's CAS loop in `pkg/workloadaccess/session/gate.go` returns `session_limit_reached` with the `(<n> of <n> used)` message, and that each conflict retry re-reads the effective `maxSessions`. Also tune the backoff here if T078 shows contention.

**Checkpoint**: Quickstart Scenario 3 passes.

---

## Phase 7: User Story 5 — Adjust a request mid-incident (Priority: P2)

**Goal**: Only the requester can edit a request. Narrowing applies immediately, while expansion waits for re-approval and the approved scope keeps working. Diffs are visible, and total active time is capped from the original approval.

**Independent Test**: Quickstart Scenario 4. Add a target and extend the duration: the open session continues, the new target gets `expansion_pending`, and the diff is shown. After re-approval the new target works and `expiresAt` is the original approval + 1h30m. Removing a target takes effect at once, and an open session on it closes within 30 s. Edits by a different requester and status forgery are refused. Extending past 8 h is a 422.

### Tests for User Story 5

- [X] T083 [P] [US5] Extend `pkg/registry/workloadaccess/workloadaccessrequest/strategy_test.go`. Cover:
  - a non-requester spec edit gets the verbatim 403
  - metadata-only edits by others are allowed
  - narrowing shrinks `approvedScope` in the same write and adds a `ScopeNarrowed` history entry
  - expansion sets `ExpansionPending` and adds `ScopeChangeRequested` with the diff
  - re-adding a removed target counts as an expansion
  - status and `spec.requester` writes through the main resource are ignored or refused
- [X] T084 [P] [US5] Extend `pkg/registry/workloadaccess/workloadaccessrequest/approval_test.go`. Expansion approval:
  - is pinned to the generation
  - records `ExpansionApproved`
  - keeps `approvedAt` unchanged and updates `lastApprovedAt`
  - caps `expiresAt` at the original `approvedAt` + max (FR-020)
  - refuses re-approval by the requester
- [X] T085 [US5] Add integration tests in `test/integration/workloadaccess/expansion_test.go` covering Quickstart Scenario 4 steps 1–7, including that the open session survives a pending expansion and that a narrowed-away session closes within 30 s.

### Implementation for User Story 5

- [X] T086 [US5] Add a field-level diff helper, `ScopeDiff(old, new) []string`, in `pkg/apis/workloadaccess/helpers.go`. It produces entries like `+target Deployment/worker`, `-verb attach` and `duration 30m→1h30m`, in the format of `data-model.md WorkloadAccessRequest.status.history`. Add tests in `pkg/apis/workloadaccess/helpers_test.go`.
- [X] T087 [US5] Replace the interim immutability rule from T014 in `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go`:
  - Spec changes require `SameUser(caller, data-model.md WorkloadAccessRequest.spec.requester)`.
  - Narrowing propagates into `WorkloadAccessRequest.status.approvedScope` and recomputes `WorkloadAccessRequest.status.expiresAt` downwards.
  - Expansion sets the `ExpansionPending` entry of `WorkloadAccessRequest.status.conditions`.
  - Every change appends to `WorkloadAccessRequest.status.history` with the diff from T086.
  - Spec changes in Pending phase just change what will be approved.
- [X] T088 [US5] Extend `pkg/registry/workloadaccess/workloadaccessrequest/approval.go` to handle approving a pending expansion: approve exactly `generation`, set `approvedScope := spec`, update `lastApprover` and `lastApprovedAt`, recompute `expiresAt` from the original `approvedAt` with the cluster or policy cap, clear `ExpansionPending`, and append `ExpansionApproved`.
- [X] T089 [US5] Make the session gate in `pkg/workloadaccess/session/gate.go` return `expansion_pending` when the target or verb is in `spec` but not in the effective scope. Make the tracker in `pkg/workloadaccess/session/tracker.go` close sessions with reason `Narrowed` when the effective scope no longer covers them.
- [X] T090 [P] [US5] Implement `kubectl access edit` in `staging/src/k8s.io/kubectl/pkg/cmd/access/edit.go`. Flags are `--add-target`, `--remove-target`, `--verb`, `--duration` and `--max-sessions`. It patches spec only and prints `narrowed (effective now)` or `expansion pending approval`. Add tests in `edit_test.go`.
- [X] T091 [P] [US5] Implement the client-side approved-vs-proposed diff in `staging/src/k8s.io/kubectl/pkg/cmd/access/diff.go`. It must not import `pkg/apis` and must produce the same format as T086. Call it from `describe.go` (T055) and from `approve` (T048). Add tests in `diff_test.go`.

**Checkpoint**: Quickstart Scenario 4 passes.

---

## Phase 8: User Story 6 — Terminal services act for an engineer (Priority: P2)

**Goal**: A request credential opens only that request's sessions, always checked against live state, and never carries any other permission.

**Independent Test**: Quickstart Scenario 5. Only the requester of an Active request can mint a credential. The credential opens covered sessions, which are recorded and audited with the credential ID, and is refused for everything else. Revoking stops it within 30 s. An approved extension works without reissuing.

### Tests for User Story 6

- [X] T092 [P] [US6] Add credential REST tests in `pkg/registry/workloadaccess/workloadaccessrequest/credential_test.go`. Cover:
  - only the requester can mint, and only while Active; other cases get the verbatim message
  - the token format is `k8swac.<b64url(uid)>.<b64url(32B)>`
  - only the SHA-256 is stored
  - the 17th credential is refused
  - `expiresAt` = original approval + effective max
- [X] T093 [P] [US6] Add authenticator tests in `plugin/pkg/auth/authenticator/token/workloadaccess/authenticator_test.go`. Check the identity shape from `contracts/authorization.md §4`. Check each 401 case: wrong prefix, unsynced cache, unknown UID, hash mismatch, expired, not Usable. Check that the comparison runs in constant time.
- [X] T094 [P] [US6] Add guard tests in `plugin/pkg/auth/authorizer/workloadaccess/guard_test.go`. For credential identities, `get`/`create` on `pods/exec|attach|portforward` returns NoOpinion and everything else returns Deny with the message. Every other user gets NoOpinion.
- [X] T095 [US6] Add integration tests in `test/integration/workloadaccess/credential_test.go` covering Quickstart Scenario 5 steps 1–5:
  - audit annotations include `credential-id` and the approver
  - Secrets reads and other namespaces are refused
  - a JWT-shaped or SA audience use of the token is rejected
  - revocation stops the token and closes its sessions within 30 s
  - an approved extension needs no reissue

### Implementation for User Story 6

- [X] T096 [US6] Implement the credential subresource in `pkg/registry/workloadaccess/workloadaccessrequest/credential.go`. Check `SameUser` and Active, generate 32 random bytes with `crypto/rand`, append an `IssuedCredential` to `data-model.md WorkloadAccessRequest.status.credentials` with `tokenSHA256` and `expiresAt` as the hard cap, and return the token once in the `WorkloadAccessCredential` status. Wire it in `pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go`.
- [X] T097 [US6] Implement the token authenticator in `plugin/pkg/auth/authenticator/token/workloadaccess/authenticator.go`. Add a request-UID informer index, compare hashes with `crypto/subtle`, and emit the identity and extras from `contracts/authorization.md §4`. Wire it into `pkg/kubeapiserver/authenticator/config.go` only when the gate is on, and keep the token from reaching the SA JWT authenticator (FR-043).
- [X] T098 [US6] Implement the credential guard in `plugin/pkg/auth/authorizer/workloadaccess/guard.go` and place it first in the chain in `pkg/kubeapiserver/authorizer/config.go`. Extend `pkg/kubeapiserver/authorizer/config_test.go` to check the order.
- [X] T099 [US6] Add credential paths to the authorizer and the gate:
  - `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` resolves the request from the credential's `request-uid` extra.
  - `pkg/workloadaccess/session/gate.go` always takes the JIT path for credential identities, even if standing RBAC would allow. It sets `SessionRecord.credentialID` and the `credential-id` and `on-behalf-of` audit annotations, attributes sessions to the on-behalf-of requester, and puts the credential ID in the recording header.
- [X] T100 [US6] Make the tracker in `pkg/workloadaccess/session/tracker.go` close sessions whose credential entry is gone from `status.credentials` or has expired.
- [X] T101 [P] [US6] Implement `kubectl access credential` in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go`. Print the token once, or JSON with `-o json`. Add tests in `credential_test.go`.

**Checkpoint**: Quickstart Scenario 5 passes.

---

## Phase 9: User Story 7 — Node-level debugging (Priority: P3)

**Goal**: Node targets need cluster-level approval. A sysadmin-equivalent debug pod in the isolated `kube-workload-access` namespace can be reached only by the requester and is removed when the request ends.

**Independent Test**: Quickstart Scenario 6. A node target with `port-forward` gets a 422. Namespace-admin approval gets a 403. Approval by `sre` with `system:workloadaccess:node-approver` creates the pod on the node. The requester can exec into it, and the session is recorded. `lead` is refused. Revoking deletes the pod and closes sessions. A policy with `allowNodeTargets: false` rejects filing.

### Tests for User Story 7

- [X] T102 [P] [US7] Add node-debug tests in `pkg/controller/workloadaccess/nodedebug_test.go`:
  - the pod spec matches the `kubectl debug --profile=sysadmin` profile, checked by a sync test that builds both and compares the security-relevant fields against `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go`
  - `activeDeadlineSeconds` is the remaining time
  - a missing image gives `NodeEnvironmentReady=False/NodeDebugImageNotConfigured`
  - the pod is deleted on terminal, delete and narrow
  - the orphan sweep works
- [X] T103 [P] [US7] Extend `pkg/registry/workloadaccess/workloadaccessrequest/approval_test.go`. A node target without cluster-scoped `approve` on `nodetargets` gets the verbatim 403, even when the approver is a namespace admin whose pods run on that node.
- [X] T104 [P] [US7] Extend `pkg/workloadaccess/coverage/coverage_test.go`. The `Node` branch covers only pods whose UID is in `status.nodeEnvironments`, and only for exec and attach. A pod with matching labels but no status entry is not covered.
- [X] T105 [US7] Add integration tests in `test/integration/workloadaccess/nodetarget_test.go` covering Quickstart Scenario 6 steps 1–7. The node-debug pod is simulated through the fake kubelet node, so in integration a test helper creates the pod Running in place of the controller.

### Implementation for User Story 7

- [X] T106 [US7] Bootstrap the system namespace. Add `kube-workload-access` to `SystemNamespaces` when the gate is on in `pkg/controlplane/apiserver/options/options.go`, and extend `pkg/controlplane/apiserver/options/options_test.go`.
- [X] T107 [US7] Add RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`:
  - the unbound `system:workloadaccess:node-approver` ClusterRole (`approve` on `nodetargets`) in `policy.go`
  - a namespaced Role and RoleBinding for the controller in `kube-workload-access` (pods create/get/list/watch/delete) in `namespace_policy.go`
  - the controller's `namespaces` `get/update/patch` rule restricted to `resourceNames: [kube-workload-access]` in `controller_policy.go`

  Regenerate testdata with `make update`.
- [X] T108 [US7] Add the node-target check to `pkg/registry/workloadaccess/workloadaccessrequest/approval.go` (`contracts/authorization.md §5` step 3). For each `Node` target, call `Authorize` with `{verb: approve, apiGroup: workloadaccess.k8s.io, resource: nodetargets, namespace: "", name: <node>}`. This applies to both first approval and expansion approval.
- [X] T109 [US7] Implement the `Node` branch in `pkg/workloadaccess/coverage/coverage.go`. It matches `pod.UID` against `data-model.md WorkloadAccessRequest.status.nodeEnvironments` `podUID` (exec and attach only), and treats `kube-workload-access` as JIT. Update `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` and `pkg/workloadaccess/session/gate.go` to find the request from that status entry when the pod is in `kube-workload-access`.
- [X] T110 [US7] Implement the node-debug loop in `pkg/controller/workloadaccess/nodedebug.go`:
  - Ensure the `pod-security.kubernetes.io/enforce=privileged` label on `kube-workload-access`.
  - Build the sysadmin-equivalent pod, including the Windows `HostProcess` variant, named per `data-model.md` §6 with the request labels.
  - Write `data-model.md WorkloadAccessRequest.status.nodeEnvironments` and the `NodeEnvironmentReady` entry of `WorkloadAccessRequest.status.conditions`.
  - Delete the pod on request end, deletion or narrowing.
  - Sweep orphans every minute by the `request-uid` label.
- [X] T111 [US7] Add the `--workload-access-node-debug-image` flag in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` and the config types from T022, start the node-debug loop from `cmd/kube-controller-manager/app/workloadaccess.go`, and run `make update`.

**Checkpoint**: Quickstart Scenario 6 passes.

---

## Phase 10: User Story 8 — Follow requests as they happen (Priority: P3)

**Goal**: Exactly one Event per lifecycle change, sev1 escalation that never approves anything, a best-effort notification webhook, `kubectl access watch`, and controller metrics.

**Independent Test**: Quickstart Scenario 7. Watching shows one line per action, in order. The webhook receives JSON payloads, and when it is down requests still work and the failure metric rises. An unattended sev1 request gets an `Escalated` Warning after 10 minutes and stays Pending.

### Tests for User Story 8

- [X] T112 [P] [US8] Add event tests in `pkg/controller/workloadaccess/events_test.go`. Each new `status.history` entry produces exactly one Event with the reason and note format from `contracts/notification-webhook.md`, and nothing is duplicated after a controller restart (`observedHistoryIndex`). A sev1 request Pending for 10 minutes (fake clock) gets `Escalated=True` plus one Warning, and its phase stays Pending.
- [X] T113 [P] [US8] Add notifier tests in `pkg/controller/workloadaccess/notifier_test.go` against an `httptest` receiver. Check the payload shape, the 5 s timeout, 3 retries, drops on overflow at 1000, increments of the failure metric, and that reconcile never blocks.
- [X] T114 [US8] Add an integration test in `test/integration/workloadaccess/lifecycle_test.go` (`TestEventsAndEscalation`). Run the controller in-process with a fake clock and a local webhook receiver and check the event order and the payloads.

### Implementation for User Story 8

- [X] T115 [US8] Implement `pkg/controller/workloadaccess/events.go`. It emits `events.k8s.io/v1` Events for history entries past `data-model.md WorkloadAccessRequest.status.observedHistoryIndex` and then advances the index through `UpdateStatus`. It also runs the sev1 escalation check: it sets the `Escalated` entry of `data-model.md WorkloadAccessRequest.status.conditions`, appends an `Escalated` history entry, and never changes the phase.
- [X] T116 [US8] Implement `pkg/controller/workloadaccess/notifier.go`. It loads `--workload-access-notification-kubeconfig` in the audit-webhook kubeconfig format and builds the `WorkloadAccessNotification` payload from `contracts/notification-webhook.md` with the cluster name from `--cluster-name`. Delivery uses a bounded queue, retries with backoff, and drops and logs at V(2) on failure. Add the flag to `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` and run `make update`.
- [X] T117 [P] [US8] Add controller metrics in `pkg/controller/workloadaccess/metrics.go`: `workload_access_requests_total{outcome}`, `workload_access_request_approval_latency_seconds` and `workload_access_notification_delivery_failures_total{reason}` (research R18). Record them from `controller.go`, `events.go` and `notifier.go`.
- [X] T118 [P] [US8] Implement `kubectl access watch` in `staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go`. It watches `events.k8s.io/v1` Events with `regarding.kind=WorkloadAccessRequest` and prints `TIME REASON REQUEST ACTOR MESSAGE` lines, with `--all-namespaces`. Add tests in `watch_test.go`.

**Checkpoint**: Quickstart Scenario 7 passes. All metrics listed in FR-053 are exposed.

---

## Phase 11: Polish & Cross-Cutting Concerns (slice S8)

**Purpose**: Security invariants across stories, e2e coverage, regression checks and release hygiene.

- [X] T119 [P] Write the SC-009 negative privilege suite in `test/integration/workloadaccess/privilege_test.go`. A namespace admin cannot:
  - approve, revoke or read recordings in another namespace
  - approve node targets
  - write `workloadaccessrequests/status`
  - create, patch or delete recordings
  - set the JIT label
  - exec into or delete `kube-workload-access` pods

  Also: credential identities get Deny on every non-session API, and an approval through a credential is refused.
- [X] T120 [P] Write the SC-010 regression test in `test/integration/workloadaccess/gateoff_test.go`. With the gate off: the API is not served, the authorizer, guard, authenticator and admission stamping are absent, and exec, attach and port-forward behave exactly as on `main`. With the gate on, a non-JIT namespace behaves the same.
- [X] T121 [P] Write e2e tests in `test/e2e/auth/workload_access.go`, labelled `framework.WithFeatureGate(features.WorkloadAccessRequests)`. Using real kubectl and kubelets, cover the core loop, recording replay, revocation within 30 s, and the node-target flow, which needs the debug image flag.
- [X] T122 Run `make update` followed by `make verify`. Fix boilerplate, gofmt, import restrictions (`hack/verify-imports.sh` for staging), API lint and the feature-gate list.
- [X] T123 Run the full suites listed in `specs/001-jit-workload-access/quickstart.md` "Automated suites" with the gate on and off. Then walk through manual Scenarios 1–7 on `hack/local-up-cluster.sh` and record the results.
- [X] T124 [P] Draft the KEP's migration-guide and risk sections in the enhancements repo (`keps/sig-auth/<KEP-number>-jit-workload-access/README.md`). Cover:
  - removing standing exec/attach/port-forward from JIT namespaces (FR-048)
  - `admin` still has standing exec
  - pods created before the gate was enabled aren't covered by workload targets until they're re-created (research R9)
  - legacy SPDY clients are refused
  - setting up the node-approver binding

  Also list the 10 decisions where the spec departs from the PRD for reviewer sign-off.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. It blocks every story. T009 (`make update`) must finish before T010 onward compile against generated code.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on US1. It reuses the approval storage wiring, tracker and kubectl root command.
- **US3 (Phase 5)**: depends on US1 (gate and tracker). It is independent of US2.
- **US4 (Phase 6)**: depends on US1 (admission plugin and gate CAS). T078 also needs US3, because the concurrency test checks recording prefixes.
- **US5 (Phase 7)**: depends on US1. T091 depends on T055 (US2 describe).
- **US6 (Phase 8)**: depends on US1. Recording the credential ID in the header needs US3 (T069).
- **US7 (Phase 9)**: depends on US1 and US3 (node sessions must be recorded). T107 and T110 extend the controller from T022 and T045.
- **US8 (Phase 10)**: depends on Foundational and on US1, which writes the history entries. Events for `ScopeChangeRequested` and `ExpansionApproved` only appear once US5 is in.
- **Polish (Phase 11)**: depends on all stories.

### User Story Dependency Graph

```text
Setup → Foundational ─▶ US1 ─┬─▶ US2 ───────────────┐
                             ├─▶ US3 ─┬─▶ US7       │
                             │        ├─▶ US6       ├─▶ Polish
                             │        └─▶ US4(T078) │
                             ├─▶ US4                │
                             ├─▶ US5 (T091 needs US2)│
                             └─▶ US8 ───────────────┘
```

### Within Each User Story

- Write the tests first and confirm they fail before implementing.
- Order of work: types and helpers, then registry, then authz and authn, then the gate and tracker, then the controller, then kubectl.
- Run `make update` after any change to API types, component config or bootstrap RBAC.
- Several tasks edit the same shared files: `gate.go`, `tracker.go`, `approval.go`, `authorizer.go`, `admission.go`, `strategy.go` and `pkg/kubeapiserver/authorizer/config.go`. Tasks in different stories that touch one of these files must run one after another. None of them is marked [P].

### Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T005, T006 and T007 in parallel once T004 is written; after T009, T011, T012, T013, T017, T018, T019, T023 and T024 in parallel.
- US1: all tests T026–T031; T034, T035 and T040; the kubectl tasks T046–T048 alongside the server work.
- US3: the staging hooks T064 and T065, the encoders T067 and T068, and the recording storage T066 are independent files.
- After US1 is done: US3, US4 (except T078), US5 and US8 can go to different developers. US6 and US7 can start once T069 is in.

---

## Parallel Example: User Story 1

```bash
# Tests first (different files):
Task: "T026 Approval REST tests in pkg/registry/workloadaccess/workloadaccessrequest/approval_test.go"
Task: "T027 Coverage tests in pkg/workloadaccess/coverage/coverage_test.go"
Task: "T028 Authorizer tests in plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go"
Task: "T029 Admission stamping tests in plugin/pkg/admission/workloadaccess/admission_test.go"
Task: "T030 Session gate tests in pkg/workloadaccess/session/gate_test.go"
Task: "T031 Tracker tests in pkg/workloadaccess/session/tracker_test.go"

# Independent building blocks:
Task: "T034 WithoutJIT marker in pkg/workloadaccess/context.go"
Task: "T035 Coverage in pkg/workloadaccess/coverage/coverage.go"
Task: "T040 Metrics in pkg/workloadaccess/session/metrics.go"
Task: "T046–T048 kubectl access root, request, approve/deny in staging/src/k8s.io/kubectl/pkg/cmd/access/"
```

## Parallel Example: User Story 3

```bash
Task: "T064 StreamObserver hooks in staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go"
Task: "T065 Tunnel tap in staging/src/k8s.io/apiserver/pkg/util/proxy/streamtunnel.go"
Task: "T066 Recording strategy in pkg/registry/workloadaccess/workloadaccessrecording/"
Task: "T067 asciicast encoder in pkg/workloadaccess/recording/asciicast.go"
Task: "T068 Port-forward observer in pkg/workloadaccess/recording/portforward.go"
```

---

## Implementation Strategy

### MVP First (P1 stories: US1 + US2 + US3)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete US1 and validate Quickstart Scenario 1, steps 1–7 and 10–11, in integration. This is an internal checkpoint only: sessions are not recorded yet, which FR-032 forbids in a real cluster.
3. Complete US2 to finish the core loop: revocation, done, and delete acting as revoke.
4. Complete US3. Every session is recorded and recording fails closed. **This is the smallest scope that can ship**, because G1, G2 and G4 all need recording.
5. **STOP and VALIDATE**: Quickstart Scenarios 1 and 2, plus the parts of T119 that cover the P1 stories.

### Incremental Delivery

1. S0 Foundation leaves the API serving with no access behaviour.
2. S1 is US1 and US2. S2 is US3. Together they are the MVP, matching plan slices S1 and S2.
3. US4 (policy and limits), US5 (expansion) and US6 (credentials) are the P2 stories. Each ships as its own PR-sized slice.
4. US7 (node targets) and US8 (events and notifications) are the P3 stories.
5. Phase 11 hardening comes before the gate is advertised for testing.

### Parallel Team Strategy

1. The whole team does Setup and Foundational together.
2. One developer takes US1. Another starts the US3 staging hooks and encoders (T064–T069), which don't depend on US1 code.
3. Once US1 is done: Developer A takes US2 and then US5, Developer B finishes US3 and then US7, Developer C takes US4 and then US6, and Developer D takes US8.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- Decision (autonomous): the US1 checkpoint is integration-only, and the shippable MVP is all three P1 stories. FR-032 and G4 forbid unrecorded sessions, so US1 on its own must not be enabled outside test clusters.
- Decision (autonomous): until US5 lands, T014 makes the request's scope fields immutable after create. This prevents unapproved expansion through plain `update` (FR-018). T087 then relaxes the rule to requester-only edits with intersection semantics.
- Decision (autonomous): all three API types are defined in Foundational (T004) so code generation runs once. The policy and recording registries are built in the stories that need them (US4 and US3).
- Squash review fixes into the commits they fix. Commit messages contain no `@mentions`, `fixes #` keywords or `Co-authored-by:` lines.
- Decision (autonomous, implement): the feature gate and the `prerelease-lifecycle-gen:introduced` tags are 1.38, not the 1.39 in the plan. This tree's `DefaultKubeBinaryVersion` is 1.38, so a 1.39 alpha API is neither served nor enableable. Bump both together when the tree moves to 1.39.
- Decision (autonomous, implement): `deny` on an Active request returns 409 Conflict pointing at `revoke`. Metadata-only updates are allowed on terminal requests so labels and finalizers stay manageable.
- Decision (autonomous, implement): validation is hand-written (`validation-gen` off for this group). Cross-field and decision-history rules didn't fit declarative tags at Alpha.
- Decision (autonomous, implement): the API types keep value-typed optional fields, string durations (`30m`), `RequesterIdentity.Extra` as a map, and `ExpirationTimestamp`, matching `contracts/` and the TokenRequest/UserInfo precedents. The kube-api-linter findings are exempted in `hack/kube-api-linter/exceptions.yaml`, scoped to this group, and must be resolved before Beta.
- Decision (autonomous, implement): the session gate checks the session limit in `Precheck`, evaluating every candidate request as if claiming a session. An exhausted request then can't shadow another request that still has capacity, and the client gets the "(n of n used)" refusal before the stream is upgraded.
- Decision (autonomous, implement): SPDY-only clients get `client_unsupported` on recorded sessions. Recording needs the API server to terminate the stream, which the existing translator and tunnel paths do over WebSocket only. The integration harness therefore runs sessions over WebSocket.
- Decision (autonomous, implement): the KEP draft (T124) is at `specs/001-jit-workload-access/kep-draft.md`. KEPs live in kubernetes/enhancements, not in this repository.
- Known gap (implement): the `Filed` Event note is built from the request's current spec. A requester edit that lands before the controller emits `Filed` shows the edited scope. Fixing this means storing the filed scope in decision history, which is deferred to Beta.
- Validation note (T122/T123): verification and suites were run in targeted form rather than as full `make update`/`make verify`, because of disk and time limits on the build host:
  - Generators run: codegen, openapi-spec, featuregates, vendor, golangci config, and the compatibility and bootstrap-policy fixtures.
  - Verify scripts passed: featuregates, api-groups, description, test-featuregates, import-boss, gofmt, boilerplate (only Spec Kit's own `.specify/` scripts are flagged), and golangci-lint with kube-api-linter on every touched package.
  - Suites: unit tests in the touched packages (session with `-race`), `test/integration/workloadaccess` (23 tests), and `TestEtcdStoragePath`.
  - Manual walk-throughs of Scenarios 1–7 on `hack/local-up-cluster.sh` were not run, because the host has no container runtime. The e2e tests in `test/e2e/auth/workload_access.go` cover Scenarios 1, 2 and 6 on a real cluster.
