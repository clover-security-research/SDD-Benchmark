---

description: "Task list for Just-in-Time Workload Access (WorkloadAccessRequest)"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api-access-v1alpha1.md, authorization.md, grant-credential.md, kubectl-access.md, operator-config.md), quickstart.md

**Tests**: Included. The spec gives an Independent Test and acceptance scenarios per story, plan.md §Testing and quickstart.md §2–§5 name the unit, integration and e2e tests, and AGENTS.md requires relevant tests. Tests target invariants and acceptance scenarios, not coverage.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1…US7)
- Paths are repository-relative (Kubernetes monorepo; see plan.md §Project Structure)

## Conventions that apply to every task

- Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, clientsets, listers, informers, applyconfigurations, openapi or `types_swagger_doc_generated.go`; regenerate with `make update`.
- Never edit `go.mod`/`go.work` (no new dependencies are needed).
- Staging code (`staging/src/k8s.io/...`) must not import `k8s.io/kubernetes`.
- Field constraints are canonical in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them. User-facing messages are canonical in `contracts/api-access-v1alpha1.md` and `contracts/authorization.md`; use their text verbatim.
- Everything is behind feature gate `WorkloadAccessRequests` (and `WorkloadAccessNodeTargets` for Node targets); with the gate off, behaviour must be identical to today.

## Decisions made while generating tasks (nobody available to answer)

- **Admission plugin split into files**: plan.md lists a single `plugin/pkg/admission/workloadaccess/admission.go`. Tasks keep `admission.go` as the dispatcher and put each responsibility in its own file in the same package (`podmarker.go`, `labelguard.go`, `recordings.go`, `deletion.go`, `policy.go`, `nodedebug.go`) so stories can work on them in parallel.
- **Request deletion protection without a duplicated retention flag**: retention (`--workload-access-recording-retention`) is a kube-controller-manager flag; the apiserver does not know it. Admission therefore refuses DELETE of a request that is active, or that has `status.sessionsOpened > 0`, unless the caller is the workload-access controller service account (which deletes only after retention) or passes the cluster-scoped `delete workloadaccessrequests/retention-override` check (research R-17). The 403 message names the retention end computed from `status.endTime` + the default 720h, with "(controller-configured)" appended.
- **Controller skeleton is foundational**: the KCM controller is needed by US2 (retention), US3 (conditions/Events), US4 (amendment diff) and US7 (node debug pods), so its skeleton and KCM wiring are in Phase 2; behaviours land in each story.
- **Session gate split across stories**: US1 adds slot reservation (unique session ID, attribution, 1 000-entry cap, tracker closure); US2 adds recording and the SPDY refusal; US5 adds the `maxSessions` check in the same CAS; US6 adds credential binding.
- **Integration tests need a stream endpoint**: `test/integration` has no kubelet, so a fake kubelet streaming server is added in Phase 2 so sessions can actually open and be recorded.
- **Migration guide (FR-005)**: plan.md places it out of tree (KEP + website). The in-tree part is `kubectl access standing` (Polish phase); the guide text itself is not a task in this repository.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gates, API group skeleton and configuration surface that everything else builds on.

- [X] T001 Add feature gates `WorkloadAccessRequests` and `WorkloadAccessNodeTargets` (Alpha 1.39, default false; `WorkloadAccessNodeTargets` declared as depending on `WorkloadAccessRequests`) in `pkg/features/kube_features.go`, then run `make update` so `test/featuregates_linter/test_data/versioned_feature_list.yaml` is regenerated
- [X] T002 [P] Create the external API group skeleton `staging/src/k8s.io/api/access/v1alpha1/doc.go` and `staging/src/k8s.io/api/access/v1alpha1/register.go` (group `access.k8s.io`, version `v1alpha1`, `+groupName`, `+k8s:protobuf-gen`, `+k8s:openapi-gen`, `+k8s:prerelease-lifecycle-gen` tags) per research R-1
- [X] T003 [P] Create the internal API group skeleton `pkg/apis/access/doc.go`, `pkg/apis/access/register.go`, `pkg/apis/access/install/install.go`, `pkg/apis/access/v1alpha1/doc.go` and `pkg/apis/access/v1alpha1/register.go` (conversion/defaulter-gen tags pointing at `k8s.io/api/access/v1alpha1`)
- [X] T004 Register `access.k8s.io/v1alpha1` with codegen and known-version lists: `hack/lib/init.sh` (`KUBE_AVAILABLE_GROUP_VERSIONS`), `pkg/controlplane/import_known_versions.go` (install import), and the round-trip/fixture lists in `staging/src/k8s.io/api/roundtrip_test.go` (depends on T002, T003)
- [X] T005 [P] Add kube-apiserver options in `pkg/controlplane/apiserver/options/workloadaccess.go` with `workloadaccess_test.go`: flags `--workload-access-max-duration`, `--workload-access-allowed-verbs`, `--workload-access-require-max-sessions`, `--workload-access-allow-node-targets`, `--workload-access-max-session-recording-bytes`, `--workload-access-max-namespace-recording-bytes`, `--workload-access-node-debug-namespace` with defaults from `contracts/operator-config.md`; `Validate()` rejects max duration > 8h, verbs outside {exec, attach, portforward}, and a non-DNS-label namespace; wire `AddFlags`/`Validate` into `pkg/controlplane/apiserver/options/options.go`
- [X] T006 [P] Add `WorkloadAccessControllerConfiguration` (recording retention, node-debug namespace, node-debug image, notification webhook config path, escalation interval; defaults from `contracts/operator-config.md`) in `pkg/controller/workloadaccess/config/types.go`, `pkg/controller/workloadaccess/config/v1alpha1/{doc.go,register.go,defaults.go}`, external type in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, field in `pkg/controller/apis/config/types.go`, and flags in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` (registered in `cmd/kube-controller-manager/app/options/options.go`); follow the `garbagecollector` config layout; run `make update`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, validation, codegen, registry for requests, shared coverage logic, admission/controller skeletons and the integration test harness.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T007 Define external types in `staging/src/k8s.io/api/access/v1alpha1/types.go`: `WorkloadAccessRequest`/`List`, `WorkloadAccessRequestSpec`, `RequesterInfo`, `Target`, `Verb`, `Severity`, `WorkloadAccessRequestStatus`, `ApprovalRecord`, `ApprovedScope`, `AmendmentStatus`, `FieldChange`, `NodeDebugPodRef`, `Session`, `SessionTarget`, `SessionEndReason`; `WorkloadAccessRecording`/`List` with `RecordingHeader`, `RecordingEvent`; `WorkloadAccessPolicy`/`List`; the write-only approval input `status.approvalRequest{decision, generation, message}` from `contracts/api-access-v1alpha1.md`; constants for condition types (`Approved`, `Denied`, `Revoked`, `Expired`, `AmendmentPending`, `NodeDebugReady`), label `access.k8s.io/mode`, annotation `access.k8s.io/verified-controller` and node-debug pod labels from `data-model.md` §Pod annotations / labels; `+genclient` tags with subresources `status`, `approval`, `token`; `+k8s:prerelease-lifecycle-gen:introduced=1.39`. Encode type-level constraints from `data-model.md` for `WorkloadAccessRequest.spec.requester`, `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.targets[].kind`, `WorkloadAccessRequest.spec.targets[].name`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.relinquished`, `WorkloadAccessRequest.status.conditions`, `WorkloadAccessRequest.status.approvals`, `WorkloadAccessRequest.status.firstApprovalTime`, `WorkloadAccessRequest.status.approvedScope`, `WorkloadAccessRequest.status.approvedGeneration`, `WorkloadAccessRequest.status.pendingAmendment`, `WorkloadAccessRequest.status.endTime`, `WorkloadAccessRequest.status.sessionsOpened`, `WorkloadAccessRequest.status.sessions`, `WorkloadAccessRequest.status.recordedBytes`, `WorkloadAccessRequest.status.nodeDebugPods`, `WorkloadAccessRequest.status.lastEscalationTime`, `Session.id`, `Session.user`, `Session.viaCredential`, `Session.credentialID`, `Session.verb`, `Session.target`, `Session.ports`, `Session.approvers`, `Session.startTime`, `Session.endTime`, `Session.endReason`, `Session.apiServerID`, `Session.recordedBytes`, `Session.chunks`, `WorkloadAccessRecording.spec.requestRef`, `WorkloadAccessRecording.spec.sessionID`, `WorkloadAccessRecording.spec.chunkIndex`, `WorkloadAccessRecording.spec.header`, `WorkloadAccessRecording.spec.events`, `WorkloadAccessRecording.spec.final`, `WorkloadAccessPolicy.spec.requireMaxSessions`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedVerbs`, `WorkloadAccessPolicy.spec.allowNodeTargets` (enums as typed string constants, optional fields as pointers)
- [X] T008 Define the matching internal types in `pkg/apis/access/types.go` and add them to `addKnownTypes` in `pkg/apis/access/register.go` (same field set and `data-model.md` citations as T007; depends on T007)
- [X] T009 [P] Implement defaulting in `pkg/apis/access/v1alpha1/defaults.go` with `defaults_test.go` for `data-model.md` `WorkloadAccessRequest.spec.duration`, `WorkloadAccessPolicy.spec.allowedVerbs` and `WorkloadAccessPolicy.spec.allowNodeTargets` (depends on T007)
- [X] T010 [P] Implement derived-value helpers in `pkg/apis/access/helpers.go` with table tests in `pkg/apis/access/helpers_test.go`: `EffectiveScope`, `EffectiveEnd`, `IsActive`, `IsTerminal`, `Phase` (Pending/Active/Denied/Revoked/Expired for the printer column) and `RequesterMatches(user.Info, RequesterInfo)` implementing the UID → username → reject rule of research R-4, exactly as defined in `data-model.md` §Derived values over `WorkloadAccessRequest.status.approvedScope`, `WorkloadAccessRequest.status.firstApprovalTime`, `WorkloadAccessRequest.spec.maxSessions` (unset = ∞), `WorkloadAccessRequest.spec.duration` and `WorkloadAccessRequest.spec.relinquished`; tests must cover intersection of targets/verbs, min of duration and maxSessions, the 8h cap measured from first approval, and empty scope when relinquished (depends on T008)
- [X] T011 Implement validation in `pkg/apis/access/validation/validation.go` with `validation_test.go`: `ValidateWorkloadAccessRequest`, `ValidateWorkloadAccessRequestUpdate`, `ValidateWorkloadAccessRequestStatusUpdate`, `ValidateApprovalRequest`, `ValidateWorkloadAccessRecording`, `ValidateWorkloadAccessRecordingUpdate` (always rejects), `ValidateWorkloadAccessPolicy`/`Update`, per `data-model.md` §Validation summary and the Rules columns for `WorkloadAccessRequest.metadata.name`, `WorkloadAccessRequest.spec.requester`, `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.targets[].kind` (Node accepted only when `WorkloadAccessNodeTargets` is enabled, passed in as a validation option), `WorkloadAccessRequest.spec.targets[].name`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.relinquished`, `WorkloadAccessRequest.status.approvals`, `WorkloadAccessRequest.status.firstApprovalTime`, `WorkloadAccessRequest.status.sessionsOpened`, `WorkloadAccessRequest.status.sessions`, `WorkloadAccessRecording.metadata.name`, `WorkloadAccessRecording.spec.chunkIndex`, `WorkloadAccessRecording.spec.header` (chunk 0 only), `WorkloadAccessRecording.spec.events`, `WorkloadAccessPolicy.metadata.name` (must be `default`), `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedVerbs`; policy/ceiling checks are NOT here (admission, US5). Field paths in errors must match `contracts/api-access-v1alpha1.md` (e.g. `spec.verbs[1]`) (depends on T008)
- [X] T012 [P] Add the API fuzzer in `pkg/apis/access/fuzzer/fuzzer.go` (keeps `WorkloadAccessRequest.status.sessionsOpened` ≥ len of `WorkloadAccessRequest.status.sessions` and valid enums so round-trip passes) and register it in `pkg/api/testing/fuzzer.go` (depends on T008)
- [X] T013 Run `make update` to generate deepcopy, conversion, defaulters, protobuf, openapi, clientset/listers/informers/applyconfigurations and swagger docs for `access.k8s.io/v1alpha1`; regenerate API compatibility fixtures under `staging/src/k8s.io/api/testdata/HEAD/` with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true make test WHAT=./staging/src/k8s.io/api`; add any required entries to `api/api-rules/violation_exceptions.list` only via `make update`; confirm `hack/verify-codegen.sh` is clean (depends on T009–T012)
- [X] T014 [P] Implement shared coverage logic in `pkg/workloadaccess/coverage/coverage.go` with `coverage_test.go` per research R-11: `Resolver` over listers (pods, ReplicaSets, Deployments, StatefulSets, DaemonSets, Jobs); `Covers(req, pod, verb)` for `Pod` targets (name match in the request namespace) and workload targets (requires the admission-stamped `access.k8s.io/verified-controller` annotation from `data-model.md` §Pod annotations / labels plus a verified controller chain with UID match, existing owner and selector match; Pod→ReplicaSet→Deployment, or Pod→StatefulSet/DaemonSet/Job); Node targets return not-covered until US7; `PickRequest` choosing earliest `WorkloadAccessRequest.status.firstApprovalTime` then name (`data-model.md`). Tests: forged owner reference carrying the real owner UID but no marker → not covered; marker present but UID mismatch → not covered; re-parented pod re-evaluated; non-Deployment ReplicaSet chain → not covered (depends on T013)
- [X] T015 Implement request registry strategy in `pkg/registry/access/workloadaccessrequest/strategy.go` with `strategy_test.go`: `PrepareForCreate` overwrites `data-model.md` `WorkloadAccessRequest.spec.requester` from the authenticated caller (CSR pattern; uses `genericapirequest.UserFrom`) and clears status; `PrepareForUpdate` preserves status and `WorkloadAccessRequest.spec.requester`, bumps `metadata.generation` on spec change; status strategy preserves spec; `GetResetFields` for spec/status; validation hooks from T011 (depends on T013)
- [X] T016 Implement request storage in `pkg/registry/access/workloadaccessrequest/storage/storage.go` with `storage_test.go`: `REST` (short name `war`, no `all` category, table convertor) and `StatusREST`; wrap `Update` so a spec change by anyone other than the requester (per `RequesterMatches` from T010) returns 403 and a spec change on a terminal request returns 422, both with the messages in `contracts/api-access-v1alpha1.md` §Main resource update rules (depends on T015)
- [X] T017 [P] Add printer columns `REQUESTER`, `TARGETS`, `VERBS`, `DURATION`, `SEVERITY`, `MAX-SESSIONS`, `STATE`, `AGE` for `WorkloadAccessRequest` in `pkg/printers/internalversion/printers.go` with cases in `pkg/printers/internalversion/printers_test.go` (STATE from `Phase` in T010) (depends on T013)
- [X] T018 Add the `RESTStorageProvider` in `pkg/registry/access/rest/storage_access.go` (serves `workloadaccessrequests` + `/status` only when gate `WorkloadAccessRequests` is on; recordings, policies and other subresources are added by later stories), register it in `pkg/controlplane/instance.go`, and keep `access.k8s.io/v1alpha1` disabled by default in the default API resource config (depends on T016)
- [X] T019 [P] Create the admission plugin skeleton `plugin/pkg/admission/workloadaccess/admission.go` with `admission_test.go`: plugin name `WorkloadAccess`, `ValidationInterface` + `MutationInterface`, `WantsExternalKubeInformerFactory`, `WantsAuthorizer`, `WantsFeatures` (no-op when the gate is off), dispatch by resource to per-concern handlers added later; register in `pkg/kubeapiserver/options/plugins.go` in `AllOrderedPlugins` and default-on only when the gate is enabled (depends on T013)
- [X] T020 [P] Create the controller skeleton `pkg/controller/workloadaccess/controller.go` with `controller_test.go` (informers for requests, pods in the node-debug namespace, events/v1 recorder, rate-limited workqueue, `Run`/`sync` with no behaviours yet) and register it in kube-controller-manager: `cmd/kube-controller-manager/app/workloadaccess.go`, controller name `workload-access-controller` in `cmd/kube-controller-manager/names/controller_names.go`, descriptor in `cmd/kube-controller-manager/app/controllermanager.go` gated on `WorkloadAccessRequests`; add `system:controller:workloadaccess-controller` role/binding in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` with rules from `contracts/authorization.md` and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/controller-roles-featuregates.yaml` and `controller-role-bindings.yaml` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy` (depends on T006, T013)
- [X] T021 Create the integration harness in `test/integration/workloadaccess/main_test.go` and `test/integration/workloadaccess/helpers_test.go`: start kube-apiserver with `WorkloadAccessRequests=true`, `--runtime-config=access.k8s.io/v1alpha1=true`, `--authorization-mode=Node,WorkloadAccess,RBAC`, the `WorkloadAccess` admission plugin, token-file users (alice, bob, carol, a service account); helpers to create a JIT namespace (as cluster-admin), bind `workload-access-requester`/`view`/`admin`, create Deployments and controller-made pods; a fake kubelet: a Node whose `status.daemonEndpoints` points at an `httptest` server serving exec/attach/portforward with the `k8s.io/streaming` remotecommand/portforward server so sessions complete end to end; a fake clock hook for expiry tests (depends on T018, T019)

**Checkpoint**: API serves `workloadaccessrequests` behind the gate; no authorization or session behaviour yet.

---

## Phase 3: User Story 1 - Request, approve and use time-bound exec in a JIT namespace (Priority: P1) 🎯 MVP (with US2)

**Goal**: Second-person approval of a request yields exec/attach/port-forward on exactly the covered pods and verbs for exactly the requester, ending at expiry.

**Independent Test**: In a JIT namespace where the engineer has only `view` + `workload-access-requester`, exec is denied before approval, allowed after approval for the named pod and verb only, and denied again after expiry (spec US1).

**⚠️ Note**: Sessions admitted in this phase are not yet recorded (US2). Do not enable US1 in a non-test cluster without US2 — invariant I-4.

### Tests for User Story 1

> Write these first; they must fail before implementation.

- [X] T022 [P] [US1] Authorizer unit tests in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`: non-session attributes → NoOpinion; non-JIT namespace → NoOpinion; informers unsynced → NoOpinion with the "not yet synchronized" reason; no request / pending / expired / verb-not-covered → NoOpinion with each reason from `contracts/authorization.md`; other user → NoOpinion; requester match by UID and by username → Allow; asserts the authorizer never returns Deny
- [X] T023 [P] [US1] Approval handler unit tests in `pkg/registry/access/workloadaccessrequest/storage/approval_test.go`: self-approval by same UID, by same username without UID, identity incomparable, service account without the `serviceaccount-approval` grant, generation mismatch → 409, terminal (Denied/Revoked/time-expired) → 409, grant-credential caller → 403, missing namespace `approve` → 403; successful `Approve` sets approver username/UID and first approval time
- [X] T024 [P] [US1] Admission unit tests in `plugin/pkg/admission/workloadaccess/podmarker_test.go` (client-supplied marker stripped; marker stamped only for the matching built-in controller identity per owner kind; immutable on UPDATE; only in JIT namespaces) and `plugin/pkg/admission/workloadaccess/labelguard_test.go` (namespace admin with namespaced `update namespaces` cannot add/change/remove `access.k8s.io/mode`; cluster-admin can)
- [X] T025 [P] [US1] Session gate and tracker unit tests in `pkg/registry/access/session/gate_test.go` and `pkg/registry/access/session/tracker_test.go`: no covering request → nil (caller keeps today's handler); 50 concurrent `Admit` calls on one request get 50 distinct IDs 1..50; 1 000-entry cap refusal message; CAS conflict retried then 503 with `Retry-After: 2`; tracker closes a session within one tick after expiry (fake clock) and writes the close message to the error channel
- [X] T026 [P] [US1] Integration test `TestLifecycle` in `test/integration/workloadaccess/lifecycle_test.go` covering spec US1 acceptance 1–8: denial message points at `kubectl access request`; self-approval rejected; approval by bob records approver and allows alice exec within 5 s; attach on same pod and exec on another pod denied; carol denied; access denied after expiry and an open exec stream closed within 30 s; non-JIT namespace behaves as plain RBAC; new pod of the targeted Deployment covered, hand-made pod with forged owner reference not covered

### Implementation for User Story 1

- [X] T027 [US1] Implement the verified-controller marker in `plugin/pkg/admission/workloadaccess/podmarker.go` per research R-11a (JIT namespaces only; strip client value on CREATE; stamp controller-ref UID only for `system:serviceaccount:kube-system:{replicaset,statefulset,daemon-set,job}-controller` or `system:kube-controller-manager`; reject changes on UPDATE) and dispatch to it from `admission.go`
- [X] T028 [P] [US1] Implement the JIT label guard in `plugin/pkg/admission/workloadaccess/labelguard.go` per research R-18 (cluster-scoped `update jitnamespaces.access.k8s.io/<ns>` check via the injected authorizer; message from R-18) and dispatch to it from `admission.go` (FR-002)
- [X] T029 [US1] Implement `ApprovalREST` in `pkg/registry/access/workloadaccessrequest/storage/approval.go` and wire it into `storage.go` and `pkg/registry/access/rest/storage_access.go` as `workloadaccessrequests/approval`: decision `Approve` from Pending only; in-handler authorization per research R-3 (namespace-scoped verb `approve`; service-account refusal unless cluster-scoped `approve` on `workloadaccessrequests/serviceaccount-approval`); self-approval via `RequesterMatches` (R-4) plus refusal for callers carrying the grant-credential extra; `status.approvalRequest.generation` must equal `metadata.generation`; terminal or time-expired requests rejected; on success, in one `GuaranteedUpdate`, set `data-model.md` `WorkloadAccessRequest.status.conditions` (`Approved=True`), append to `WorkloadAccessRequest.status.approvals`, set `WorkloadAccessRequest.status.firstApprovalTime`, `WorkloadAccessRequest.status.approvedScope` (copy of spec) and `WorkloadAccessRequest.status.approvedGeneration`; `status.approvalRequest` is never persisted; all error texts from `contracts/api-access-v1alpha1.md` §Approval subresource input
- [X] T030 [US1] Implement the `WorkloadAccess` authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` per research R-7 and `contracts/authorization.md` §Authorization mode: attribute filter (`pods` exec/attach/portforward, verbs `create`/`get`), JIT namespace check via namespace lister, indexes `namespace/requesterUID` and `namespace/requesterName`, `IsActive` + `EffectiveScope` + `coverage.Covers`, Allow reason `allowed by WorkloadAccessRequest <ns>/<name>`, NoOpinion reasons verbatim from the contract; never Deny; exposes `HasSynced`
- [X] T031 [US1] Wire the authorization mode: add `ModeWorkloadAccess` in `pkg/kubeapiserver/authorizer/modes/modes.go`; construct it with shared informers in `pkg/kubeapiserver/authorizer/config.go` and fail startup with `authorization mode WorkloadAccess requires feature gate WorkloadAccessRequests` when the gate is off; accept it in `pkg/kubeapiserver/options/authorization.go`; allow `type: WorkloadAccess` in `AuthorizationConfiguration` by passing it through the allowed-types list into `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` (no `k8s.io/kubernetes` import); register its informers so the existing `informer-sync` readyz check covers them (research R-10)
- [X] T032 [US1] Implement slot reservation in `pkg/registry/access/session/gate.go` per research R-12 steps 1–3 and 5 (recording step 4 is US2; `maxSessions` check is US5): find the caller's active covering requests, `coverage.PickRequest`, quorum `GuaranteedUpdate` that re-checks active/scope/coverage on the fresh object, increments `data-model.md` `WorkloadAccessRequest.status.sessionsOpened`, appends to `WorkloadAccessRequest.status.sessions` a `Session` with `Session.id`, `Session.user`, `Session.verb`, `Session.target`, `Session.ports`, `Session.approvers`, `Session.startTime`, `Session.apiServerID`; bounded jittered retries (5×) then 503 + `Retry-After: 2`; refusal at the `WorkloadAccessRequest.status.sessions` cap; audit annotations `access.k8s.io/request`, `access.k8s.io/request-uid`, `access.k8s.io/session`, `access.k8s.io/approver`; messages from `contracts/authorization.md` §Session admission
- [X] T033 [US1] Implement the per-apiserver session tracker in `pkg/registry/access/session/tracker.go` per research R-15: register sessions with cancel funcs keyed by request UID; re-evaluate on request informer events and on a 5 s ticker; close sessions whose request is no longer active or whose pod/verb left the effective scope, writing the closure message from `contracts/authorization.md` to the v5 error channel first; at close, record `data-model.md` `Session.endTime` and `Session.endReason` via `GuaranteedUpdate`
- [X] T034 [US1] Hook the gate into pod `Connect` in `pkg/registry/core/pod/rest/subresources.go` (`ExecREST`, `AttachREST`, `PortForwardREST` call `session.Gate.Admit` only when the gate is on; nil result → existing handler unchanged) and inject gate/tracker dependencies in `pkg/registry/core/rest/storage_core.go`; extend `pkg/registry/core/pod/rest/subresources_test.go` to assert unchanged behaviour with the gate off and with no covering request
- [X] T035 [US1] Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per `contracts/authorization.md` §Built-in RBAC: additions to `system:aggregate-to-admin` (requests get/list/watch/create/update/patch/delete, `approval` get/update/patch, verb `approve`, `workloadaccesspolicies` all; no `status`, no `token`), to `system:aggregate-to-view` (requests and policies get/list/watch; no recordings), and new ClusterRole `workload-access-requester`; all gated on `WorkloadAccessRequests`; regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`
- [X] T036 [P] [US1] Add `kubectl access` root, `request` and `approve` in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`, `request.go`, `approve.go` with `request_test.go`, `approve_test.go`, per `contracts/kubectl-access.md` (request: `--pod/--deployment/--statefulset/--daemonset/--job` repeatable, `--verb`, `--for`, `--reason` required, `--incident`, `--severity`, `--max-sessions`, `--name`, `--wait`; approve: one-screen summary, sends the displayed `generation`, `--message`, `--yes`, `--amendment` auto-detect stub); register under `KUBECTL_ACCESS=1` in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` using a new `cmdutil.FeatureGate` value in `staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go`

**Checkpoint**: US1 acceptance scenarios pass in integration; sessions are attributed but not yet recorded.

---

## Phase 4: User Story 2 - Every session is recorded and reviewable by the right people (Priority: P1) 🎯 MVP (with US1)

**Goal**: Every admitted session is recorded (fail closed), attributable, replayable, readable only by recording readers, and tamper-resistant for the retention period.

**Independent Test**: Two exec sessions and one port-forward under one request produce three distinct recordings attributed to request, requester and approver; they replay with original timing; a `view` user cannot read content but sees session metadata (spec US2).

### Tests for User Story 2

- [X] T037 [P] [US2] Recorder unit tests in `pkg/registry/access/session/recorder_test.go` (fake clock, fake store): chunk flush at 256 KiB or 5 s; back-pressure after 4 buffered chunks (reads paused, nothing dropped); flush failure retried then session closed ≤30 s with `session closed: recording failed: <err>`; per-session and per-namespace caps close the session with the size-limit message; final chunk carries end time and reason
- [X] T038 [P] [US2] Stream tee unit tests in `pkg/registry/access/session/tee_test.go`: v5 channel demux records stdin/stdout/stderr/resize with monotonic offsets; port-forward records open/close, ports and byte counts with no payload bytes stored
- [X] T039 [P] [US2] Admission unit tests in `plugin/pkg/admission/workloadaccess/recordings_test.go` (recording create/delete allowed only for `system:apiserver` and the controller SA; namespace admin and requester refused) and `plugin/pkg/admission/workloadaccess/deletion_test.go` (request delete refused while active → 409, and with sessions opened → 403, both with contract messages; allowed for retention-override holder and controller SA)
- [X] T040 [P] [US2] Integration tests `TestRecording` and `TestRecordingFailClosed` in `test/integration/workloadaccess/recording_test.go` per quickstart.md §3 (3 recordings with distinct session IDs; `view` forbidden on recordings but sees `status.sessions`; recording-reader read succeeds and audit event carries `access.k8s.io/recording-read`; requester/admin cannot modify or delete recordings or the request; an admission webhook rejecting recording creates makes the session refused; failure mid-session closes the stream ≤30 s; SPDY client refused with the 400 message)

### Implementation for User Story 2

- [X] T041 [P] [US2] Implement recording registry in `pkg/registry/access/workloadaccessrecording/strategy.go` (create-only; every update rejected; no status) and `pkg/registry/access/workloadaccessrecording/storage/storage.go` (short name `warec`; adds audit annotation `access.k8s.io/recording-read` on get/list/watch), with `strategy_test.go`; constraints from `data-model.md` `WorkloadAccessRecording.metadata.name`, `WorkloadAccessRecording.metadata.labels`, `WorkloadAccessRecording.metadata.ownerReferences`, `WorkloadAccessRecording.spec.events`; register `workloadaccessrecordings` in `pkg/registry/access/rest/storage_access.go`
- [X] T042 [US2] Implement the recorder in `pkg/registry/access/session/recorder.go` per research R-14: chunk naming and labels per `data-model.md` `WorkloadAccessRecording.metadata.name` and `WorkloadAccessRecording.metadata.labels`; owner reference per `WorkloadAccessRecording.metadata.ownerReferences`; chunk 0 sets `WorkloadAccessRecording.spec.header` (requester, approvers in force, verb, target, tty, terminal size, start time, apiserver ID — FR-045); each chunk sets `WorkloadAccessRecording.spec.requestRef`, `WorkloadAccessRecording.spec.sessionID`, `WorkloadAccessRecording.spec.chunkIndex`, `WorkloadAccessRecording.spec.events`; last chunk sets `WorkloadAccessRecording.spec.final`; writes in-process through the registry as the apiserver; caps from `--workload-access-max-session-recording-bytes`/`--workload-access-max-namespace-recording-bytes` (T005); at session end only, update `data-model.md` `Session.recordedBytes`, `Session.chunks` and `WorkloadAccessRequest.status.recordedBytes` with `GuaranteedUpdate`; on failure or cap, signal the tracker (T033) with `Session.endReason` `RecordingFailed`/`RecordingLimit`
- [X] T043 [US2] Implement stream tees in `pkg/registry/access/session/tee.go` per research R-13: wrap the stream translator's client-side endpoints for exec/attach (v5 channels) and count port-forward bytes per data stream via the `k8s.io/streaming` SPDY framer in read-only mode
- [X] T044 [US2] Make admitted sessions recorded in `pkg/registry/access/session/gate.go` and `pkg/registry/core/pod/rest/subresources.go`: refuse SPDY upgrades for gated sessions with the 400 message from `contracts/authorization.md`; create chunk 0 before the stream is established and refuse with 503 `session refused: recording could not be started: <err>` on failure (research R-12 step 4; best-effort mark the reserved `Session.endReason` as `RecordingFailed` per `data-model.md`); force apiserver-side translation (`translator.NewStreamTranslatorHandler` / `translator.NewTunnelingHandler`) regardless of `ExtendWebSocketsToKubelet`; attach tees from T043 and the recorder from T042
- [X] T045 [P] [US2] Implement recording lock-down in `plugin/pkg/admission/workloadaccess/recordings.go` and request deletion protection in `plugin/pkg/admission/workloadaccess/deletion.go` per research R-17 and the deletion decision at the top of this file (uses `data-model.md` `WorkloadAccessRequest.status.sessionsOpened` and `WorkloadAccessRequest.status.endTime`); dispatch both from `admission.go`
- [X] T046 [US2] Add ClusterRole `workload-access-recording-reader` (`workloadaccessrecordings` get/list/watch; label `rbac.authorization.k8s.io/aggregate-to-admin: "true"`) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, confirm `view` gets nothing on recordings, and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` (depends on T035)
- [X] T047 [US2] Implement retention GC in `pkg/controller/workloadaccess/retention.go` with `retention_test.go`: delete terminal requests once `data-model.md` `WorkloadAccessRequest.status.endTime` + `--workload-access-recording-retention` has passed (recordings follow via owner-reference GC); register the handler in `controller.go` (FR-050)
- [X] T048 [P] [US2] Add `kubectl access replay NAME [--session N]` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` with `replay_test.go` per research R-23 and `contracts/kubectl-access.md` (list chunks by label, order by `WorkloadAccessRecording.spec.chunkIndex` from `data-model.md`, honour the `offsetMicros` timing inside `WorkloadAccessRecording.spec.events`, print port-forward metadata; no `--speed`)

**Checkpoint**: US1 + US2 together are the MVP: approved, attributed, recorded sessions with fail-closed recording.

---

## Phase 5: User Story 3 - Team lead manages pending and active requests (Priority: P2)

**Goal**: List, describe, approve, deny, revoke, finish requests; every transition emits an Event; sev1 escalation and the notification hook.

**Independent Test**: As a namespace admin, list, describe, approve, deny and revoke requests; each transition has its Event and audit entry (spec US3).

### Tests for User Story 3

- [X] T049 [P] [US3] Extend `pkg/registry/access/workloadaccessrequest/storage/approval_test.go` for `Deny` (Pending only) and `Revoke` (Pending or Active) decisions and rejection of every decision on Denied/Revoked/Expired
- [X] T050 [P] [US3] Controller unit tests in `pkg/controller/workloadaccess/controller_test.go`, `escalation_test.go` and `notifier_test.go`: `Expired` set at effective end; `relinquished` → `Revoked` reason `RequesterDone`; one Event per transition with the reasons from research R-22; sev1 pending escalates at 10 min then every 10 min and never changes conditions; hook payload matches `contracts/operator-config.md` and never contains recording data
- [X] T051 [P] [US3] Integration tests in `test/integration/workloadaccess/management_test.go` (revoke and `done` close open session ≤30 s; terminal requests not approvable; Events for filing/approval/denial/revocation/expiry/session start/end) and `test/integration/workloadaccess/authz_test.go` (`TestNamespaceBoundary` pod-target half: admin in `payments` cannot approve in `search`; `TestStatusLockdown`: `admin` gets 403 on `workloadaccessrequests/status`)

### Implementation for User Story 3

- [X] T052 [US3] Add `Deny` and `Revoke` decisions to `pkg/registry/access/workloadaccessrequest/storage/approval.go` per `contracts/api-access-v1alpha1.md` (setting `data-model.md` `WorkloadAccessRequest.status.conditions` and appending to `WorkloadAccessRequest.status.approvals`); `Revoke` uses the same `approve` authorization as approval
- [X] T053 [US3] Implement lifecycle reconciliation and Events in `pkg/controller/workloadaccess/controller.go`: set `Expired` at `EffectiveEnd`; on `data-model.md` `WorkloadAccessRequest.spec.relinquished` set `Revoked` with reason `RequesterDone`; maintain `WorkloadAccessRequest.status.endTime`; emit `RequestFiled`, `RequestApproved`, `RequestDenied`, `RequestRevoked`, `RequestExpired`, `RequestCompleted` from old/new diffs ("diff unavailable" after restart) per research R-22
- [X] T054 [P] [US3] Implement the notification hook client in `pkg/controller/workloadaccess/notifier.go` (kubeconfig file from `--workload-access-notification-webhook-config`, `k8s.io/apiserver/pkg/util/webhook.GenericWebhook`, retry with backoff, JSON `WorkloadAccessNotification` per `contracts/operator-config.md`; no recording content) and send every lifecycle Event through it from `controller.go`
- [X] T055 [US3] Implement sev1 escalation in `pkg/controller/workloadaccess/escalation.go` per research R-21 using `--workload-access-escalation-interval` and `data-model.md` `WorkloadAccessRequest.status.lastEscalationTime`; emits `EscalationNeeded` Event and hook message with `audience: [namespace-approvers, cluster-approvers]`; never approves (FR-018)
- [X] T056 [P] [US3] Emit `SessionStarted`, `SessionEnded`, `SessionRefused` Events from the apiserver via an events/v1 recorder on the loopback client in `pkg/registry/access/session/events.go`, called from `gate.go` and `tracker.go`
- [X] T057 [P] [US3] Add the `WorkloadAccessRequest` describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with a case in `describe_test.go` (spec, effective scope, approvals history, sessions metadata, recent Events)
- [X] T058 [P] [US3] Add `kubectl access list`, `describe`, `deny`, `revoke`, `done`, `watch` in `staging/src/k8s.io/kubectl/pkg/cmd/access/list.go`, `describe.go`, `deny.go`, `revoke.go`, `done.go`, `watch.go` with `_test.go` files, per `contracts/kubectl-access.md` (list columns from spec US3 acceptance 1; `done` patches `spec.relinquished=true`; `watch` uses events.k8s.io/v1 with a field selector on `regarding`)

**Checkpoint**: Full lifecycle operable from kubectl; Events and hook messages for every transition.

---

## Phase 6: User Story 4 - Requester adapts a live request as the incident changes shape (Priority: P2)

**Goal**: Reductions apply immediately; expansions wait for a second person while the approved scope keeps working; open covered sessions never interrupted.

**Independent Test**: Shrink an active request and see it apply at once; grow it and see the prior scope still usable and the growth usable only after another person approves (spec US4).

### Tests for User Story 4

- [X] T059 [P] [US4] Unit tests for `ApproveAmendment`/`DenyAmendment` (self-approval refused, stale generation 409, extension capped at first approval + 8h) in `pkg/registry/access/workloadaccessrequest/storage/approval_test.go` and for amendment diff/normalisation in `pkg/controller/workloadaccess/amendment_test.go`
- [X] T060 [P] [US4] Integration test `TestAmendments` in `test/integration/workloadaccess/amendment_test.go` per quickstart.md §3 (reductions immediate and uncovered session closed ≤30 s; expansions pending with prior scope usable and covered sessions uninterrupted; approve by other user makes expansion usable; `RequestUpdated` Event carries field diff and state)

### Implementation for User Story 4

- [X] T061 [US4] Implement amendment tracking in `pkg/controller/workloadaccess/amendment.go`, called from `controller.go`: when spec ⊄ approved scope while active, set `AmendmentPending=True` and `data-model.md` `WorkloadAccessRequest.status.pendingAmendment` (diff, observed generation, since); after reductions normalise `WorkloadAccessRequest.status.approvedScope` := spec ∩ approvedScope (research R-2); emit `RequestUpdated` with field diff and `state=applied|pending-approval`, plus hook message
- [X] T062 [US4] Add `ApproveAmendment` and `DenyAmendment` decisions to `pkg/registry/access/workloadaccessrequest/storage/approval.go` per `contracts/api-access-v1alpha1.md` (approve copies spec into `data-model.md` `WorkloadAccessRequest.status.approvedScope` and `WorkloadAccessRequest.status.approvedGeneration`; duration capped against `WorkloadAccessRequest.status.firstApprovalTime`; deny sets `AmendmentPending=False` reason `Denied`); emit `AmendmentApproved`/`AmendmentDenied` from `controller.go`
- [X] T063 [P] [US4] Add `kubectl access amend` in `staging/src/k8s.io/kubectl/pkg/cmd/access/amend.go` with `amend_test.go` (`--add-…`/`--remove-…` target and verb flags, `--for`, `--max-sessions N|unset`; prints applied vs awaiting approval), make `approve --amendment` auto-detect `AmendmentPending` in `approve.go`, and show the `+`/`-` diff with its state in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`

**Checkpoint**: Live requests can be reshaped without refiling and without bypassing four-eyes.

---

## Phase 7: User Story 5 - Namespace enforces single-session, one-approval-one-session policy (Priority: P2)

**Goal**: Namespace policy and cluster ceilings at filing and amendment; `maxSessions` exact under concurrency across apiservers.

**Independent Test**: With a policy requiring max sessions and `maxSessions: 1`, fire many concurrent session attempts under one approved request and verify exactly one succeeds (spec US5).

### Tests for User Story 5

- [X] T064 [P] [US5] Admission unit tests in `plugin/pkg/admission/workloadaccess/policy_test.go`: missing `maxSessions` when required; duration above policy or ceiling; verb outside allowed verbs; tighter-of ceiling and policy; enforced on CREATE and spec UPDATE but not status; error text matches `contracts/api-access-v1alpha1.md`
- [X] T065 [P] [US5] Extend `pkg/registry/access/session/gate_test.go`: 100 concurrent `Admit` with `maxSessions: 1` → exactly one success, rest get the session-limit message; closing a session does not free a slot
- [X] T066 [P] [US5] Integration test `TestSessionLimitMultiServer` in `test/integration/workloadaccess/sessionlimit_test.go` per research R-25 (3 apiservers sharing etcd, 100 concurrent attempts, exactly 1 admitted; trial count from `WA_SESSION_TRIALS`, default 20)

### Implementation for User Story 5

- [X] T067 [P] [US5] Implement policy registry in `pkg/registry/access/workloadaccesspolicy/strategy.go` and `pkg/registry/access/workloadaccesspolicy/storage/storage.go` (short name `wap`) with `strategy_test.go`, enforcing `data-model.md` `WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedVerbs` via T011 validation; register in `pkg/registry/access/rest/storage_access.go`
- [X] T068 [US5] Implement policy/ceiling enforcement in `plugin/pkg/admission/workloadaccess/policy.go` per research R-19: effective policy = tighter of kube-apiserver ceilings (T005) and `data-model.md` `WorkloadAccessPolicy.spec.requireMaxSessions`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedVerbs`; checked against `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.verbs` on CREATE and spec-changing UPDATE only (policy changes never touch active approvals); dispatch from `admission.go` (depends on T067)
- [X] T069 [US5] Enforce `maxSessions` inside the reservation CAS in `pkg/registry/access/session/gate.go`: refuse when `data-model.md` `WorkloadAccessRequest.status.sessionsOpened` ≥ effective `WorkloadAccessRequest.spec.maxSessions` (min with `approvedScope`) with the 403 session-limit message from `contracts/authorization.md`

**Checkpoint**: "One approval, one session" holds across apiservers.

---

## Phase 8: User Story 6 - Terminal service opens sessions for an engineer (Priority: P3)

**Goal**: Requester-only grant credentials that open sessions only, are checked against live request state on every use, survive approved extensions, and die with the request.

**Independent Test**: Mint a credential, exec from another client; it works only within the current approved scope, stops ≤30 s after revoke/expiry, survives an approved extension, and can do nothing but open sessions (spec US6).

### Tests for User Story 6

- [X] T070 [P] [US6] Unit tests in `pkg/serviceaccount/workloadaccess_test.go` (claims, audience isolation from the SA authenticator, `exp` cap, user.Info extras) and `plugin/pkg/auth/authorizer/workloadaccess/scope_test.go` (credential callers denied for `get pods`, `get secrets`, discovery, `/version`, `selfsubjectreviews`; session attributes delegate to `WorkloadAccess` only and NoOpinion becomes Deny; callers without the extra pass through)
- [X] T071 [P] [US6] Token REST unit tests in `pkg/registry/access/workloadaccessrequest/storage/token_test.go` (non-requester 403, inactive 409, non-empty client audiences/expiration 422, audit annotation `access.k8s.io/token-jti`)
- [X] T072 [P] [US6] Integration test `TestGrantCredential` in `test/integration/workloadaccess/credential_test.go` per quickstart.md §3, including restarting an apiserver and presenting the credential before informer sync (refused with retry message, never allowed)

### Implementation for User Story 6

- [X] T073 [P] [US6] Implement grant-credential claims, generator and token authenticator in `pkg/serviceaccount/workloadaccess.go` per `contracts/grant-credential.md` and `data-model.md` §Grant credential (not stored) claims `iss`, `aud`, `sub`, `exp` (bounded by `WorkloadAccessRequest.status.firstApprovalTime`), `jti`, `access.k8s.io`; validates signature/audience/exp only, never live state
- [X] T074 [US6] Implement `TokenREST` in `pkg/registry/access/workloadaccessrequest/storage/token.go` and register `workloadaccessrequests/token` in `storage.go` and `pkg/registry/access/rest/storage_access.go`: requester-only (R-4 rule), active-only, server-chosen audience/expiry, uses the service-account signer (including `ExternalServiceAccountTokenSigner`), audit annotation `access.k8s.io/token-jti` (depends on T073)
- [X] T075 [US6] Add the workload-access token authenticator to the union when the gate is on in `pkg/kubeapiserver/authenticator/config.go` (and its option plumbing in `pkg/kubeapiserver/options/authentication.go`) (depends on T073)
- [X] T076 [US6] Implement the credential-scope guard in `plugin/pkg/auth/authorizer/workloadaccess/scope.go` per research R-8 and `contracts/authorization.md` §Credential-scope guard, and wrap the whole authorizer union with it in `pkg/kubeapiserver/authorizer/config.go`
- [X] T077 [US6] Bind credentials to their request: in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` require the credential's request UID to match (research R-7 item 4); in `pkg/registry/access/session/gate.go` consider only the bound request for credential callers and set `data-model.md` `Session.viaCredential` and `Session.credentialID`
- [X] T078 [P] [US6] Add `kubectl access token NAME` in `staging/src/k8s.io/kubectl/pkg/cmd/access/token.go` with `token_test.go`; add `workloadaccessrequests/token` `create` to `workload-access-requester` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` if not already present from T035 and regenerate `testdata/cluster-roles-featuregates.yaml`

**Checkpoint**: Terminal services and bots can open sessions without ever holding the engineer's broader rights.

---

## Phase 9: User Story 7 - Node-level debugging (Priority: P3)

**Goal**: Cluster-approved node access through a privileged debug pod in an operator-owned namespace, reachable only by the requester, recorded, and removed when the request ends.

**Independent Test**: A namespace admin cannot approve a Node-target request; a cluster-level approver can; the debug pod appears only after approval, only the requester can exec into it, sessions are recorded, and the pod is removed ≤60 s after the request ends (spec US7).

### Tests for User Story 7

- [X] T079 [P] [US7] Unit tests: node-target approval scope in `pkg/registry/access/workloadaccessrequest/storage/approval_test.go` (namespace admin refused with the node message even if their pods run on the node; cluster-scoped approver accepted; also for amendments adding a Node); node coverage in `pkg/workloadaccess/coverage/coverage_test.go`; debug pod lifecycle in `pkg/controller/workloadaccess/nodedebug_test.go`; node-debug namespace lock and Node-target switches in `plugin/pkg/admission/workloadaccess/nodedebug_test.go`
- [X] T080 [P] [US7] Integration test `TestNodeTargets` in `test/integration/workloadaccess/nodetarget_test.go` per quickstart.md §3 (plus `TestNamespaceBoundary` node half in `authz_test.go`), with `WorkloadAccessNodeTargets=true`

### Implementation for User Story 7

- [X] T081 [US7] Add the Node branch to `pkg/workloadaccess/coverage/coverage.go` per research R-11 (pod in the node-debug namespace, request/node labels from `data-model.md` §Pod annotations / labels, `spec.nodeName` match, controller marker from research R-20)
- [X] T082 [US7] Require cluster-scoped `approve` (namespace `""`) for any request or amendment containing a Node target in `pkg/registry/access/workloadaccessrequest/storage/approval.go` per research R-3, recording `nodeScope` in `data-model.md` `WorkloadAccessRequest.status.approvals`; also for `Revoke`
- [X] T083 [US7] Extend `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` to handle the configured node-debug namespace (request resolved from the pod's `access.k8s.io/request-uid` label; requester-only)
- [X] T084 [P] [US7] Implement node-target switches and namespace lock in admission: in `plugin/pkg/admission/workloadaccess/policy.go` reject Node targets when the `WorkloadAccessNodeTargets` gate is off, `--workload-access-allow-node-targets=false`, or `data-model.md` `WorkloadAccessPolicy.spec.allowNodeTargets` is false; in new `plugin/pkg/admission/workloadaccess/nodedebug.go` reject pod CREATE/UPDATE/DELETE and `pods/ephemeralcontainers` in the node-debug namespace from anyone but the controller SA and cluster-scoped admins (research R-20); dispatch from `admission.go`
- [X] T085 [US7] Implement node debug pods in `pkg/controller/workloadaccess/nodedebug.go` per research R-20 and FR-037–FR-040: on active Node target create `wa-<uid8>-<node>` in `--workload-access-node-debug-namespace` mirroring `kubectl debug node --profile=sysadmin` (reuse the profile from `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go` only if importable without staging→`k8s.io/kubernetes` issues; otherwise replicate the spec), labels per `data-model.md` §Pod annotations / labels, `activeDeadlineSeconds` = remaining effective duration; maintain `data-model.md` `WorkloadAccessRequest.status.nodeDebugPods` and condition `NodeDebugReady`; delete within 60 s of request end (informer + 10 s resync); no PSA exemption added anywhere
- [X] T086 [US7] Add ClusterRole `workload-access-node-approver` (not aggregated) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per `contracts/authorization.md`, regenerate `testdata/cluster-roles-featuregates.yaml`
- [X] T087 [P] [US7] Add `--node NAME` to `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` (default verb `exec`, rejects `portforward` client-side with the server's wording) with cases in `request_test.go`

**Checkpoint**: All seven stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, audit safeguards, operator tooling, gate-off behaviour, e2e and full verification.

- [X] T088 [P] Add ALPHA metrics from `contracts/operator-config.md` §Metrics: controller-side (`workload_access_requests_total`, `workload_access_approval_latency_seconds`, `workload_access_escalations_total`) in `pkg/controller/workloadaccess/metrics.go`, apiserver-side (`workload_access_active_sessions`, `workload_access_recorded_bytes_total`, `workload_access_session_refusals_total`, `workload_access_recording_failures_total`) in `pkg/registry/access/session/metrics.go`; low-cardinality labels only (FR-058)
- [X] T089 [P] Log a startup warning when the gate is on and the loaded audit policy would record `workloadaccessrecordings` reads at level `None` (research R-16) in `pkg/controlplane/apiserver/config.go`, with a unit test
- [X] T090 [P] Add `kubectl access standing [-n NS | -A]` in `staging/src/k8s.io/kubectl/pkg/cmd/access/standing.go` with `standing_test.go` per `contracts/operator-config.md` §Standing-access report (FR-005)
- [X] T091 [P] Integration test `TestFeatureOff` in `test/integration/workloadaccess/featureoff_test.go` (gate off or namespace unlabelled → identical RBAC outcomes; stored requests/recordings survive a gate toggle; label removal does not interrupt tracked sessions)
- [X] T092 [P] Add e2e specs `[Feature:WorkloadAccessRequests] [FeatureGate:WorkloadAccessRequests] [Alpha]` in `test/e2e/auth/workloadaccess.go` covering the quickstart.md §4 walkthrough (request → self-approval refused → approve → exec → amend pending → replay → done → denied → delete refused)
- [X] T093 Run `make update`, then `make verify WHAT="gofmt boilerplate codegen openapi-spec api-group-versions featuregates golangci-lint"` and `hack/verify-imports.sh`; fix findings in the owning source files (never in generated files)
- [X] T094 Run the unit and integration commands from `specs/001-jit-workload-access/quickstart.md` §2–§3 and the manual walkthrough in §4; record any deviation from expected output as a follow-up task in this file

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T004 after T002+T003.
- **Foundational (Phase 2)**: after Setup. T007 → T008 → (T009, T010, T011, T012) → T013 → (T014, T015, T017, T019, T020) ; T015 → T016 → T018 → T021.
- **US1 (Phase 3)**: after Foundational.
- **US2 (Phase 4)**: after US1 (extends `gate.go`, `subresources.go`, uses the tracker).
- **US3 (Phase 5)**: after US1 (extends `approval.go`); independent of US2 except T056 touching `gate.go`/`tracker.go` (sequence after T044 if US2 is in flight).
- **US4 (Phase 6)**: after US3 (amendment Events go through the controller lifecycle code in T053).
- **US5 (Phase 7)**: after US1; independent of US2–US4.
- **US6 (Phase 8)**: after US1; independent of US2–US5 (T077 touches `gate.go`; sequence after T069 if US5 is in flight).
- **US7 (Phase 9)**: after US1 and US3 (controller), and after US5 for T084 (extends `policy.go`).
- **Polish (Phase 10)**: after all desired stories.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ───────────────┐
                            ├─► US3 ─► US4         │
                            ├─► US5 ──────┐        ├─► Polish
                            ├─► US6       │        │
                            └─► (US3+US5) ─► US7 ──┘
```

### Within Each User Story

- Tests first and failing, then implementation.
- Registry/types before handlers; handlers before wiring; server before kubectl (kubectl tasks use fake clients and can run in parallel).
- Bootstrap-policy edits (`policy.go` + golden `testdata/`) are serialized across stories: T035 → T046 → T078 → T086.
- `approval.go` edits are serialized: T029 → T052 → T062 → T082.
- `gate.go` edits are serialized: T032 → T044 → T069 → T077.

### Parallel Opportunities

- Setup: T002, T003, T005, T006.
- Foundational: T009–T012 after T008; T014, T017, T019, T020 after T013.
- US1: all tests T022–T026; T028 alongside T027; T036 alongside all server tasks.
- US2: tests T037–T040; T041 and T045 and T048 in parallel with the recorder work.
- US3: T049–T051; T054, T056, T057, T058 in parallel.
- After US1, US3, US5 and US6 can proceed in parallel by different people; US2 should start right after US1 because the MVP needs it.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Authorizer unit tests in plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go"
Task: "Approval handler unit tests in pkg/registry/access/workloadaccessrequest/storage/approval_test.go"
Task: "Admission unit tests in plugin/pkg/admission/workloadaccess/podmarker_test.go and labelguard_test.go"
Task: "Session gate and tracker unit tests in pkg/registry/access/session/{gate,tracker}_test.go"
Task: "Integration test TestLifecycle in test/integration/workloadaccess/lifecycle_test.go"

# Independent implementation files together:
Task: "JIT label guard in plugin/pkg/admission/workloadaccess/labelguard.go"
Task: "kubectl access root/request/approve in staging/src/k8s.io/kubectl/pkg/cmd/access/"
```

## Parallel Example: User Story 2

```bash
Task: "Recorder unit tests in pkg/registry/access/session/recorder_test.go"
Task: "Stream tee unit tests in pkg/registry/access/session/tee_test.go"
Task: "Recording registry in pkg/registry/access/workloadaccessrecording/"
Task: "Recording lock-down + deletion protection in plugin/pkg/admission/workloadaccess/{recordings,deletion}.go"
Task: "kubectl access replay in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go"
```

## Parallel Example: User Story 3

```bash
Task: "Notification hook client in pkg/controller/workloadaccess/notifier.go"
Task: "Session Events in pkg/registry/access/session/events.go"
Task: "Describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
Task: "kubectl access list/describe/deny/revoke/done/watch"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

US1 and US2 are both P1, and US1 without US2 violates invariant I-4 (unrecorded sessions). The MVP is therefore US1 + US2:

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1) → validate with `TestLifecycle` in a test cluster only.
3. Phase 4 (US2) → validate with `TestRecording`, `TestRecordingFailClosed`.
4. **STOP and VALIDATE** against quickstart.md §4 steps that do not need amendments.

### Incremental Delivery

Matches the plan's six reviewable slices, each behind the gate:

1. API + registry + RBAC (Phase 1–2, T035) → PR 1.
2. Authorizer + coverage (T014, T022, T030, T031) → PR 2.
3. Session gate + recorder (T025, T032–T034, US2) → PR 3.
4. Admission (podmarker, labelguard, recordings, deletion, policy) → PR 4.
5. Controller + node targets (US3 controller work, US4, US7) → PR 5.
6. kubectl (`staging/src/k8s.io/kubectl/pkg/cmd/access/*`) → PR 6.

US5 and US6 slot into PRs 3–4 (gate/admission) and 2 (authorizer/authenticator) respectively. Story checkpoints remain the acceptance gates.

### Parallel Team Strategy

After Foundational: one developer on US1 server side, one on kubectl (T036 then US3 CLI), one on admission files. After US1: split US2 / US3+US4 / US5+US6; US7 last.

---

## Notes

- [P] = different files, no dependency on an incomplete task.
- Every task's `data-model.md` citations point at the canonical field constraint; do not restate it in code comments.
- Commit per task or logical group; squash fixups into the commit they fix (AGENTS.md).
- Stop at any checkpoint to validate a story on its own.

---

## Implementation Notes (decisions and deviations recorded during `/speckit-implement`)

- **Version 1.38, not 1.39 (T001, T007)**: the tree's `DefaultKubeBinaryVersion` is 1.38, so both feature gates are Alpha in 1.38 and the types carry `+k8s:prerelease-lifecycle-gen:introduced=1.38`. Alpha types have no removal version.
- **Session code lives in `pkg/registry/access/session/`** (gate, tracker, recorder, tee, events, metrics) as tasks.md names it. The tee wraps the hijacked client connection, because the stream translator has no hook. Port-forward SPDY frames are parsed read-only with `github.com/moby/spdystream/spdy`. `hack/update-vendor.sh` moved that module from indirect to direct in `go.mod`.
- **No access.k8s.io informers until the group is served.** The session gate builds its informers inside `RESTStorageProvider.RequestStorageReady`. The admission plugin reads `WorkloadAccessPolicy` with a live GET instead of an informer. Either way, enabling the gate without `--runtime-config=access.k8s.io/v1alpha1=true` cannot stall informer-sync readiness. The `WorkloadAccess` authorizer mode does register informers, so it requires the group to be enabled.
- **Admission plugin** is always in the default-on list and does nothing while the gate is off. Policy violations come back as `field.Forbidden` errors inside a 422 Invalid response.
- **Recordings: content is immutable, metadata is not.** Spec changes are rejected. Metadata updates are allowed, because otherwise the garbage collector and namespace controller could never remove finalizers. Only cluster-admin has RBAC write on recordings, and admission still limits create and delete to the API server, controller, GC and namespace controller. Found by `test/integration/apiserver/apidefinitions`.
- **Request storage follows the generic API conventions**: `AllowUnconditionalUpdate=false` for requests and policies. Server-side apply can create a request, with the requester still stamped by the create strategy. The `/status` endpoint resets metadata, and its reset fields include `metadata`. Policies (singleton `default`) and recordings (derived names) are exempt from the `generateName` default-behavior test. Storage-path fixtures were added to `test/integration/etcd/data.go`.
- **Controller (T020)** is registered in `cmd/kube-controller-manager/app/controller_descriptor.go`; this tree has no `controllermanager.go` for that. The default node-debug image is `busybox`. `RequestCompleted` means the requester ended the request (`RequesterDone`). Expiry uses the 8h cap, since admission enforces the apiserver ceiling. The worker count is fixed at 5.
- **Node debug pods** require the apiserver to run with `--allow-privileged=true`.
- **kubectl access** is behind `KUBECTL_ACCESS=1` (or `true`), like other alpha kubectl commands.
- **Integration tests (T021)** have no fake-clock hook. Expiry cases use real 2–8 s durations. "Apiserver restart" in `TestGrantCredential` means starting a fresh apiserver on the same etcd. Every run saw "not yet synchronized" refusals before sync, and the credential was never allowed.
- **Follow-up (US3 #6)**: a request filed while the controller is down, or before its first list completes, gets no `RequestFiled` Event. Rebuilding that Event after a restart would need deduplication against existing Events. The integration harness waits for controller sync before filing requests.
- **Follow-up**: a session cut by apiserver shutdown is recorded as `ClientClosed`, not `ServerShutdown`. Port-forward close messages go in the WebSocket close frame (code 1008, 123 bytes at most), since port-forward has no error channel.
- **Verification (T093/T094)** passed: gofmt, imports, featuregates, api-groups and golangci-lint on all new and changed packages; `hack/update-codegen.sh` re-run with no diff; OpenAPI spec and discovery regenerated. Unit tests and the integration packages `workloadaccess`, `etcd`, `dryrun`, `apiserver`, `apiserver/apply`, `apiserver/apidefinitions`, `apiserver/discovery`, `controlplane/...` and `garbagecollector` pass. `verify-boilerplate` flags only the pre-existing `.specify/scripts`. `verify-vendor-licenses` and `verify-codegen` need a clean working tree, so they were not run as-is (codegen idempotence was checked directly). The manual walkthrough in quickstart §4 needs a real cluster and was not run.
