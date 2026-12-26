---

description: "Task list for Just-in-Time Workload Access (WorkloadAccessRequest)"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing, gate G6), research R-33 and the
"Adversarial cases" list in quickstart.md define a required unit and integration suite, and `AGENTS.md`
requires relevant tests. Test tasks therefore sit at the end of each story phase (the integration tests
cannot compile before the types and handlers they exercise exist) and are limited to non-trivial behaviour.

**Organization**: Tasks are grouped by user story. Stories are in spec priority order (US1, US2 = P1;
US3–US5 = P2; US6–US8 = P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US8)
- Every task names the file(s) it touches

## Path Conventions

- Kubernetes monorepo; all paths are relative to the repository root.
- Public API types: `staging/src/k8s.io/api/access/v1alpha1/`. Internal API: `pkg/apis/access/`.
  Storage: `pkg/registry/access/`. Shared decision logic: `pkg/workloadaccess/`. Plugins:
  `plugin/pkg/{auth,admission}/…/workloadaccess/`. Controller: `pkg/controller/workloadaccess/`.
  CLI: `staging/src/k8s.io/kubectl/pkg/cmd/access/`. Integration tests: `test/integration/workloadaccess/`.
- Design references used in task text: `R-nn` = research.md decision, `FR-nnn`/`SC-nnn`/`USn sc. m` =
  spec.md, `data-model.md` → `Entity.field` = canonical field definition (constraints are not restated here).

## Rules that apply to every task (from `AGENTS.md` and plan.md gates G1–G9)

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, OpenAPI, clients, applyconfigurations or
  `versioned_feature_list.yaml`; run `make update` (T009 and whenever types change).
- Do not touch `go.mod`/`go.work`; no new dependencies. Nothing under `staging/` imports `k8s.io/kubernetes`.
- Every new hook returns early when the `WorkloadAccessRequests` gate is off, and (where it applies) when
  the namespace is not labelled `access.k8s.io/mode=jit`.
- Error messages listed as "stable wording" in contracts/api.md are used verbatim.
- Comments say why, not what.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The gate and the empty API group, so everything after it has somewhere to live.

- [X] T001 Add feature gate `WorkloadAccessRequests` (Alpha, default off) to `pkg/features/kube_features.go` with the version rule from R-29 (1.39, or the tree's current development version if not yet bumped — note which in the PR)
- [X] T002 [P] Create the external API package skeleton `staging/src/k8s.io/api/access/v1alpha1/doc.go` and `register.go` (group `access.k8s.io`, version `v1alpha1`, codegen tags as in `staging/src/k8s.io/api/certificates/v1alpha1/doc.go`)
- [X] T003 [P] Register the group for tooling: add `access.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh` and the `accessv1alpha1` / `accessapi` aliases to `hack/.import-aliases`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan slice 1 plus the pieces every story shares: types, validation, storage for the three
kinds, roles, the shared identity/clock logic, namespace opt-in, and empty shells for the admission plugin,
the controller and the integration harness.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The feature is inert at the end
of this phase: requests can be filed and read, nothing confers access.

- [X] T004 Define all external types in `staging/src/k8s.io/api/access/v1alpha1/types.go` per `data-model.md`: `WorkloadAccessRequest` (`spec.requester.username`, `spec.requester.uid`, `spec.requester.groups`, `spec.targets`, `spec.accessTypes`, `spec.durationSeconds`, `spec.maxSessions`, `spec.reason`, `spec.incidentRef`, `spec.severity`; `Target.kind`, `Target.name`; every `WorkloadAccessRequest.status` field including `ApprovedTerms`, `ApprovalRecord`, `AmendmentRecord`, `SessionRecord`, `CredentialRecord`, `NodeEnvironment`), `WorkloadAccessPolicy`, `ClusterWorkloadAccessPolicy`, the storage-only `RecordingChunk`, and the action kinds `WorkloadAccessApproval`, `WorkloadAccessRevocation`, `WorkloadAccessCredentialRequest` from contracts/api.md; add the label/annotation/namespace constants from the data-model.md table "Objects owned by other groups" in `staging/src/k8s.io/api/access/v1alpha1/well_known.go`; register all kinds in `register.go`
- [X] T005 Create the internal API group: `pkg/apis/access/{doc.go,register.go,types.go}`, `pkg/apis/access/install/install.go`, `pkg/apis/access/v1alpha1/{doc.go,register.go,conversion.go,defaults.go}` (default for `data-model.md` → `WorkloadAccessRequest.spec.durationSeconds`; `ClusterWorkloadAccessPolicy.spec.nodeTargets.allowed`), and `pkg/apis/access/fuzzer/fuzzer.go`
- [X] T006 Implement validation in `pkg/apis/access/validation/validation.go` for every constrained field, taking the rules from `data-model.md`: `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.accessTypes`, `WorkloadAccessRequest.spec.durationSeconds`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `Target.kind`, `Target.name`, the Node + `port-forward` cross-field rule, `requester` immutability on update; status bounds `WorkloadAccessRequest.status.phase`, `status.approvals`, `status.amendments`, `status.sessions`, `status.credentials`, `status.endReason`, `status.conditions`, `ApprovalRecord.decision`, `ApprovalRecord.kind`, `AmendmentRecord.class`, `AmendmentRecord.outcome`, `SessionRecord.accessType`, `SessionRecord.recording.state`, `NodeEnvironment.phase`; `WorkloadAccessPolicy` name `default`, `WorkloadAccessPolicy.spec.maxSessionLimit`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedAccessTypes`; `ClusterWorkloadAccessPolicy.spec.namespaceSelector`, `ClusterWorkloadAccessPolicy.spec.nodeTargets.dedicatedNodeSelector`, `ClusterWorkloadAccessPolicy.spec.serviceAccountApprovers`; and `WorkloadAccessApproval` (`decision`, required `observedGeneration`, `message`) per contracts/api.md. One shared helper rejects control and bidi-override characters (FR-047) and is used for reason, incidentRef and messages
- [X] T007 [P] Table-driven validation tests in `pkg/apis/access/validation/validation_test.go` covering each bound's edge (0/1/max/max+1), duplicate targets and access types, Node + port-forward, control/bidi characters, policy name other than `default`, selector keys outside `node-restriction.kubernetes.io/`
- [X] T008 Wire the group into scheme-wide lists: `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/api/testing/install.go`, `pkg/api/testing/fuzzer.go`, `staging/src/k8s.io/api/roundtrip_test.go`, and the expected-kinds tables in `pkg/api/testing/defaulting_test.go`
- [X] T009 Run `make update` to produce deepcopy, conversion, defaults, protobuf, OpenAPI (`pkg/generated/openapi/`, `api/openapi-spec/`), `staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/…/access/v1alpha1/` and `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`; commit generated output unedited
- [X] T010 [P] Implement `pkg/workloadaccess/identity/identity.go`: `SamePerson(a, b)` and `IsRequester` exactly as R-07 (username equal, or both UIDs non-empty and equal; empty username never passes), with unit tests in `pkg/workloadaccess/identity/identity_test.go` for missing-UID and same-UID-different-name cases
- [X] T011 [P] Implement `pkg/workloadaccess/terms/state.go`: effective state of a request from `data-model.md` → `WorkloadAccessRequest.status.phase`, `status.expirationTime`, `metadata.creationTimestamp` and a clock (R-09: stale `Pending` past 24 h is lapsed, stale `Active` past expiry is expired), plus `ExpirationTime(activationTime, durationSeconds)` (R-10); unit tests in `pkg/workloadaccess/terms/state_test.go`
- [X] T012 Implement the request strategy in `pkg/registry/access/workloadaccessrequest/strategy.go`: `PrepareForCreate` overwrites `data-model.md` → `WorkloadAccessRequest.spec.requester.username`/`uid`/`groups` from `genericapirequest.UserFrom(ctx)` (R-06), drops client `status`, sets phase `Pending`; `ValidateUpdate` refuses callers who are not the requester with 403 `only the requester can change a workload access request` (FR-020, T010) and refuses ended requests by phase or clock (FR-017, T011); generation bumps on spec change only; separate status strategy; warning header on create in a namespace that is not opted in (contracts/api.md); tests in `pkg/registry/access/workloadaccessrequest/strategy_test.go`
- [X] T013 Implement `pkg/registry/access/workloadaccessrequest/storage/storage.go` (REST + `/status`, short name `war`, no category) on the generic registry
- [X] T014 [P] Implement `pkg/registry/access/workloadaccesspolicy/{strategy.go,storage/storage.go}` (with `/status`, short name `wap`) and `pkg/registry/access/clusterworkloadaccesspolicy/{strategy.go,storage/storage.go}` (short name `cwap`)
- [X] T015 Implement the group storage provider `pkg/registry/access/rest/storage_access.go` (returns no storage when the gate is off) and install it in `pkg/controlplane/instance.go` (alpha version list, disabled by default); add storage paths to `test/integration/etcd/data.go`
- [X] T016 [P] Add bootstrap ClusterRoles exactly as contracts/authorization.md "Bootstrap ClusterRoles" (gated) to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and the controller role to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`; regenerate `testdata/cluster-roles-featuregates.yaml` and `testdata/controller-roles-featuregates.yaml` with the existing update mechanism; assert in `policy_test.go` that no namespace-usable role holds `delete`, `deletecollection`, `…/status`, `set-access-mode` or `nodeaccess` (FR-055)
- [X] T017 Create the admission plugin `plugin/pkg/admission/workloadaccess/admission.go` (name `WorkloadAccess`, mutating + validating, needs authorizer and informers) with namespace opt-in protection in `plugin/pkg/admission/workloadaccess/namespace.go`: changes to label `access.k8s.io/mode` or annotation `access.k8s.io/opted-in-at` require the cluster-scoped `set-access-mode` check (R-23); the plugin itself writes `opted-in-at` when the label is added; register and order it in `pkg/kubeapiserver/options/plugins.go` (on by default, inert without the gate); unit tests in `plugin/pkg/admission/workloadaccess/namespace_test.go`
- [X] T018 [P] Create the controller shell: `pkg/controller/workloadaccess/controller.go` (informers for requests, namespaces, policies; work queue; empty sync), options type `pkg/controller/workloadaccess/config/{doc.go,types.go}` + `v1alpha1/`, field in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, flags in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`, descriptor in `cmd/kube-controller-manager/app/workloadaccess.go`, name `workload-access-controller` in `cmd/kube-controller-manager/names/controller_names.go`; disabled unless the gate is on (R-27); then re-run `make update`
- [X] T019 Create the integration harness `test/integration/workloadaccess/main_test.go` and `test/integration/workloadaccess/util_test.go`: start one or two API servers on one etcd with the gate, `--runtime-config`, configurable authorization mode and recording limits; per-user clients with real separate credentials (not impersonation); a fake kubelet streaming endpoint for exec/attach/port-forward; helpers to opt a namespace in, bind roles and wait for a session to close
- [X] T020 Integration test `test/integration/workloadaccess/api_test.go`: group absent with the gate off; create stamps the requester and ignores client-supplied identity and status; a second requester cannot update someone else's request; namespace `admin` cannot add or remove `access.k8s.io/mode` (US8 sc. 2)

**Checkpoint**: `make test` on the packages above, `make test-integration WHAT=./test/integration/workloadaccess` and `make verify` pass. User stories can start.

---

## Phase 3: User Story 1 - Request, get approved, get a shell (Priority: P1) 🎯 MVP

**Goal**: A requester's approved request lets that one identity `exec`/`attach` to the covered pods with
ordinary commands, every such session is registered and recorded, and access ends at expiry.

**Independent Test**: In an opted-in namespace where alice has only `view` + `workload-access-requester`,
alice files a request, bob approves it, alice's `kubectl exec` works with no flags, bob's does not, and at
`expirationTime` new sessions are refused and the open one closes within 30 s (quickstart Scenario 1).

**Scope note**: Per plan.md, a request session may never run unrecorded, so the *capture* half of recording
(stream termination, chunk store, limits) lands here. Reading and replaying recordings is US3. Until T046
lands, registered `port-forward` sessions are refused rather than tunnelled.

### Implementation for User Story 1

- [X] T021 [US1] Implement the initial decision in `pkg/registry/access/workloadaccessrequest/storage/approval.go` and expose `workloadaccessrequests/approval` from `storage.go`: all "approve (initial)" rules of data-model.md "Rules attached to transitions" except node targets and policy (US6, US5) — `SamePerson` refusal (T010), `observedGeneration` 409 (R-05), not ended by clock (T011), every pod/workload target resolved and its UID stored in `data-model.md` → `ApprovedTerms.targets`; sets `WorkloadAccessRequest.status.phase`, `status.approved`, `status.activationTime`, `status.expirationTime`, appends `ApprovalRecord` with approver username/UID from the request context (FR-016); `Deny` on `Pending` sets `Denied`, `status.endedTime`, `status.endReason`, `status.endedBy`; resourceVersion-preconditioned update; approval on an `Active` request returns 409 `nothing to decide` until T058
- [X] T022 [P] [US1] Implement the controller-owner stamp in `plugin/pkg/admission/workloadaccess/ownerstamp.go` (R-14): on Pod and ReplicaSet create in opted-in namespaces by the listed workload-controller identities, write `access.k8s.io/controller-owner-uid`; reject any other attempt to set or change it; unit tests in `ownerstamp_test.go`
- [X] T023 [P] [US1] Implement `pkg/workloadaccess/coverage/coverage.go`: does request R cover (user, pod, access type) now — pod target by UID, workload target by verified stamp chain, current controller ownerReference and creation at/after `access.k8s.io/opted-in-at` (R-14), exact requester via `SamePerson` (FR-028), effective state (T011), namespace still opted in; returns a specific refusal reason matching contracts/api.md "Session admission"; unit tests in `coverage_test.go` for reused pod name, forged label/ownerRef/stamp, stamp older than opt-in, recreated Deployment
- [X] T024 [US1] Implement the authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` for ordinary users per contracts/authorization.md "`WorkloadAccess` authorizer decisions" (Allow from informer cache via T023, otherwise NoOpinion, never Deny, NoOpinion when the cache is not synced), honouring a context marker that suppresses it; unit tests in `authorizer_test.go`
- [X] T025 [US1] Wire the authorizer mode: add `WorkloadAccess` to `pkg/kubeapiserver/authorizer/modes/modes.go`, construct it in `pkg/kubeapiserver/authorizer/config.go` (with the suppression marker helper), accept `type: WorkloadAccess` (not repeatable, rejected when the gate is off) in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, and extend `pkg/kubeapiserver/options/authorization.go` validation; update the corresponding `_test.go` files
- [X] T026 [P] [US1] Implement the non-served chunk store `pkg/registry/access/recordingchunk/storage.go` over the storage factory (resource `workloadaccessrecordingchunks.access.k8s.io`, key and fields per `data-model.md` → `RecordingChunk.requestUID`, `RecordingChunk.sessionID`, `RecordingChunk.sequence`, `RecordingChunk.final`, `RecordingChunk.encoding`, `RecordingChunk.data`); create, list-by-prefix and delete-by-prefix only, no REST endpoint (R-20); obtain it in `pkg/registry/access/rest/storage_access.go`
- [X] T027 [P] [US1] Implement frame encoding in `pkg/workloadaccess/recording/frame.go` (header, frame kinds and trailer exactly as contracts/recording-format.md) with round-trip tests in `frame_test.go`
- [X] T028 [US1] Implement the chunk writer and budget in `pkg/workloadaccess/recording/writer.go`: gzip chunks flushed every 2 s or 256 KiB, at most one unflushed chunk while forwarding, cancel after 20 s without a successful flush (`Incomplete`, `StorageUnavailable`), cancel at the per-session limit (`Truncated`, `SizeLimit`), cluster-wide stored-bytes accounting (R-20, R-21); add `--workload-access-recording-max-bytes` (8Mi) and `--workload-access-recording-total-max-bytes` (512Mi) in new file `pkg/kubeapiserver/options/workloadaccess.go` and plumb them through `cmd/kube-apiserver/app/options/`; unit tests in `writer_test.go` with a failing store
- [X] T029 [US1] Implement session registration in `pkg/workloadaccess/session/gate.go` (`SessionGate`, R-12): quorum read of the request, full re-validation via T023 and the wall clock, `len(status.sessions)` against `data-model.md` → `ApprovedTerms.maxSessions` and the `WorkloadAccessRequest.status.sessions` cap, recording budget (T028), then a resourceVersion-preconditioned status update appending a `SessionRecord` (`SessionRecord.id` server-generated and unique, `SessionRecord.carrier` = this API server's identity), retried on conflict with re-validation every time; any read/write failure refuses with `request state could not be confirmed` (FR-032); on no covering request or refusal, re-run the authorizer chain with `WorkloadAccess` suppressed and proceed as a standing session; set the audit annotations of contracts/authorization.md (`session-source` = `request`|`standing`, `request`, `request-uid`, `approver`, `requester`, `session-id`, `via-credential`)
- [X] T030 [US1] Implement the live-session table and closer in `pkg/workloadaccess/session/table.go` (R-13): per-session cancel on a timer at `status.expirationTime`, on request/namespace informer events that remove coverage, and on a 10 s quorum re-check (close with `StateUnconfirmed` after 20 s unconfirmed); on close, complete the session entry in status (`endTime`, `SessionRecord.endReason`, `SessionRecord.recording.state`, `SessionRecord.recording.reason`, stored bytes and chunk count); unit tests in `table_test.go` with a fake clock and a stalled informer
- [X] T031 [US1] Add a stream-wrapping hook to `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go` (no behaviour change when the hook is nil; no import of `k8s.io/kubernetes`) with a test in `streamtranslator_test.go`
- [X] T032 [US1] Implement the exec/attach recording handler in `pkg/workloadaccess/recording/handler.go` (R-19): terminate the client WebSocket (`v5.channel.k8s.io`), dial the kubelet over SPDY regardless of `ExtendWebSocketsToKubelet`, tee stdin/stdout/stderr/resize frames to the writer (T028) through the hook (T031), register in the live table (T030); a legacy SPDY upgrade for a registered session is refused with the 400 message in contracts/api.md
- [X] T033 [US1] Call `SessionGate` from `ExecREST`, `AttachREST` and `PortForwardREST.Connect` in `pkg/registry/core/pod/rest/subresources.go` before building the proxy handler (opted-in namespaces only, gate on); registered exec/attach sessions use T032, registered port-forward sessions are refused with `port-forward recording is not available` until T046, standing sessions take today's path unchanged; plumb the gate through `pkg/registry/core/pod/storage/storage.go`, `pkg/registry/core/rest/storage_core.go` and `pkg/controlplane/instance.go`
- [X] T034 [P] [US1] Controller expiry bookkeeping in `pkg/controller/workloadaccess/expiry.go`: requeue at `status.expirationTime`, set phase `Expired`, `status.endedTime`, `status.endReason` (enforcement never waits for this, FR-031); unit test in `expiry_test.go`
- [X] T035 [P] [US1] Create the kubectl command group `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` and `kubectl access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` (flags per contracts/kubectl.md); register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` only when `KUBECTL_ACCESS` is `1` or `true` (R-30); tests in `request_test.go`

### Tests for User Story 1

- [X] T036 [US1] Integration test `test/integration/workloadaccess/session_test.go` for US1 sc. 1–7: pending request grants nothing; after approval the requester execs with a WebSocket client and `status.sessions` gains one entry before the first byte flows; attach, another pod, Secrets and a second user are refused as before; expiry refuses new sessions and closes the open one within 30 s with the controller stopped; a not-opted-in namespace behaves identically with and without requests; a pod created by the Deployment after approval is covered
- [X] T037 [P] [US1] Integration test `test/integration/workloadaccess/coverage_test.go` for the adversarial coverage cases in quickstart.md: reused pod name, forged labels/ownerReferences/stamp annotation, stamp forged before opt-in, Deployment recreated under the same name, legacy SPDY upgrade refused, etcd write failing at session open (refused) and mid-session (ended, `Incomplete`), runaway output ends `Truncated`

**Checkpoint**: US1 works end to end through the API (approval via `kubectl create --raw` or client-go until T043).

---

## Phase 4: User Story 2 - Team lead reviews, approves, denies and revokes (Priority: P1)

**Goal**: Leads list, approve, deny and revoke in their own namespace; nobody approves their own request by
any route; approval state and history cannot be written or deleted by namespace-level users.

**Independent Test**: As bob (`workload-access-approver` in `payments`), list pending requests with all
fields, approve, deny and revoke; confirm self-approval, approval from another namespace's lead, approval
via a self-bound ServiceAccount, direct status patches and deletion are all refused (quickstart Scenario 2).

### Implementation for User Story 2

- [X] T038 [US2] Refuse approver identity classes in `pkg/workloadaccess/identity/classes.go` and call it from `pkg/registry/access/workloadaccessrequest/storage/approval.go` (R-08): `system:serviceaccount:*` unless listed in `data-model.md` → `ClusterWorkloadAccessPolicy.spec.serviceAccountApprovers` of a cluster policy whose `ClusterWorkloadAccessPolicy.spec.namespaceSelector` matches the namespace, the controller identity, `system:kube-controller-manager`, and `system:workload-access-credential:*`; applies to `Deny` too; stable 403 wording from contracts/api.md; unit tests in `classes_test.go`
- [X] T039 [US2] Implement `pkg/registry/access/workloadaccessrequest/storage/revocation.go` and expose `workloadaccessrequests/revocation` per contracts/api.md: requester → `MarkedDone`; caller authorized for `create …/approval` in the namespace → `RevokedByApprover`; holding only `…/revocation` on someone else's request → 403; `Pending`/`Active` only, idempotent on `Revoked`, 409 on other final phases; sets `data-model.md` → `WorkloadAccessRequest.status.phase`, `status.endedTime`, `status.endReason`, `status.endedBy`
- [X] T040 [P] [US2] Tamper-resistance in `plugin/pkg/admission/workloadaccess/protect.go` (R-24): writes to `workloadaccessrequests/status` and delete/deletecollection of a request that was ever approved and is inside retention require the same verb authorized with an empty namespace; unit tests in `protect_test.go` including a namespaced Role that names those verbs
- [X] T041 [P] [US2] Controller lapse bookkeeping in `pkg/controller/workloadaccess/lapse.go`: at `creationTimestamp + 24h` set a `Pending` request to `Lapsed` with `status.endedTime` and `status.endReason` (FR-018; the approval handler already refuses by clock); unit test in `lapse_test.go`
- [X] T042 [P] [US2] Add server-side table columns for `WorkloadAccessRequest` (and minimal ones for the two policy kinds) to `pkg/printers/internalversion/printers.go` per the last bullet of contracts/kubectl.md, with rows in `printers_test.go`
- [X] T043 [P] [US2] Implement `kubectl access approve` and `deny` in `staging/src/k8s.io/kubectl/pkg/cmd/access/decide.go`: print the request, send `observedGeneration` of the object printed, on 409 report the change and exit 1 without retrying; and `kubectl access revoke` in `staging/src/k8s.io/kubectl/pkg/cmd/access/revoke.go`; tests in `decide_test.go`
- [X] T044 [P] [US2] Implement `kubectl access list` in `staging/src/k8s.io/kubectl/pkg/cmd/access/list.go` and `kubectl access describe` in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go` (columns and sections per contracts/kubectl.md; all user-supplied text through `printers.EscapeTerminal`), and register a `WorkloadAccessRequest` describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`

### Tests for User Story 2

- [X] T045 [US2] Integration test `test/integration/workloadaccess/approval_test.go` for US2 sc. 2–7 and the quickstart self-approval list: same user (also when holding `admin`); same UID with a different username; missing UIDs; a ServiceAccount the requester bound `admin` to; lead of namespace B approving in A; denied request can never be approved; stale `observedGeneration` → 409; approval after 24 h refused with the controller stopped; revoke refuses new sessions at once and closes an open session within 30 s — including one carried by the second API server with its request informer blocked; a second requester revoking someone else's request → 403; status patch and delete by namespace `admin` → 403

**Checkpoint**: US1 + US2 together are the smallest thing worth enabling on a test cluster.

---

## Phase 5: User Story 3 - Every session is recorded and reviewable (Priority: P2)

**Goal**: Port-forward sessions are recorded too, authorised reviewers can read and replay any session
safely, read-only users cannot, and requests and recordings disappear together after retention.

**Independent Test**: Open exec and port-forward sessions under a request; `kubectl access describe` as a
`view` user lists them; `kubectl access replay` works for a reviewer with original timing, is Forbidden for
`view`, and a hostile escape sequence in the recording does not reach the terminal (quickstart Scenario 3).

### Implementation for User Story 3

- [X] T046 [US3] Implement the port-forward stream proxy in new file `staging/src/k8s.io/apiserver/pkg/util/proxy/portforwardproxy.go` (accept the tunnelled SPDY streams, pair by `requestID`, open matching kubelet streams, report per-connection open/close/port/byte counts through a callback), the recording side in `pkg/workloadaccess/recording/portforward.go` (`c`/`x` frames only, FR-040), and replace the port-forward refusal in `pkg/registry/core/pod/rest/subresources.go` (T033) with it; unit tests in `portforwardproxy_test.go`
- [X] T047 [US3] Implement `pkg/registry/access/workloadaccessrequest/storage/recording.go` and expose `workloadaccessrequests/recording` (streaming `get`, `?session=<id>`): read chunks in sequence from T026, emit `application/x-ndjson` per contracts/recording-format.md, 404 for an unknown session, an in-progress session streams what is flushed then ends without a trailer; set audit annotations `access.k8s.io/request` and `request-uid`
- [X] T048 [US3] Extend `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` to Allow `get workloadaccessrequests/recording` for the request's own requester (FR-043, R-22), with a test that `view` alone gets NoOpinion
- [X] T049 [P] [US3] Delete chunks with their request: a delete hook in `pkg/registry/access/workloadaccessrequest/storage/storage.go` (delete-by-prefix on the request UID) and a periodic orphan sweeper in `pkg/registry/access/recordingchunk/sweeper.go` started from a post-start hook in `pkg/controlplane/instance.go` (R-27); the sweeper also reconciles the cluster-wide byte budget of T028
- [X] T050 [P] [US3] Controller retention in `pkg/controller/workloadaccess/retention.go`: delete requests `--workload-access-retention` (default 720h, flag in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`) after `data-model.md` → `WorkloadAccessRequest.status.endedTime` (FR-045); unit test in `retention_test.go`
- [X] T051 [P] [US3] Controller `CarrierLost` clean-up in `pkg/controller/workloadaccess/carrier.go`: when the API server identity lease named in `data-model.md` → `SessionRecord.carrier` is gone, complete that server's open sessions as `Incomplete` / `CarrierLost` (R-21); unit test in `carrier_test.go`
- [X] T052 [P] [US3] Implement the replay sanitiser in `staging/src/k8s.io/kubectl/pkg/cmd/access/sanitize.go` (pass printable text, CR, LF, TAB, BS and SGR; drop OSC, DCS, device queries, mode changes, cursor addressing — R-22) with tests in `sanitize_test.go` using title-set, clipboard (OSC 52) and split-across-frames sequences
- [X] T053 [US3] Implement `kubectl access replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go`: list sessions when several and none chosen, replay with original timing (`--speed`), sanitise through T052, refuse `--raw` when stdout is a terminal; show the session list in `describe.go` (T044)

### Tests for User Story 3

- [X] T054 [US3] Integration test `test/integration/workloadaccess/recording_test.go` for US3 sc. 1–7: exec session yields a recording with header, timed frames and `Complete` trailer; two simultaneous sessions get distinct ids and complete, separate recordings; port-forward recording lists each connection with port and byte counts; `view` reads the request and session list but gets 403 on `/recording`; reviewer and the requester can read; no create/update path for chunks exists through the API; deleting the request (cluster admin) removes its chunks; with retention shortened the controller removes request and chunks; cluster-wide budget exhausted → new session refused with `recording storage budget exhausted`

**Checkpoint**: Recording is complete for pod sessions.

---

## Phase 6: User Story 4 - Adjust a request as the incident changes shape (Priority: P2)

**Goal**: The requester amends their own request; narrowing applies in the same write, widening waits for a
second person, covered sessions are never interrupted, and `done` ends the request.

**Independent Test**: With an active request and an open shell, add a Deployment and extend the duration:
the shell survives, the addition is unusable until bob approves, removing the target closes its sessions
within 30 s and re-adding it needs approval again (quickstart Scenario 4).

### Implementation for User Story 4

- [X] T055 [P] [US4] Implement `pkg/workloadaccess/terms/amend.go`: `Classify(approved, spec)` per the classification table in data-model.md (→ `data-model.md` `AmendmentRecord.class`), `Diff(approved, spec)` as `[]{field, from, to}` (→ `AmendmentRecord.changes`), and `Narrow(approved, spec)` (target and access-type intersection, `min` of duration and session limit, R-03); unit tests in `amend_test.go` including remove-then-re-add and unset `maxSessions`
- [X] T056 [US4] Apply amendments in `PrepareForUpdate` of `pkg/registry/access/workloadaccessrequest/strategy.go`: on an `Active` request set `status.approved = Narrow(...)` and recompute `data-model.md` → `WorkloadAccessRequest.status.expirationTime` in the same write (expire in that write if it is no longer in the future); append an `AmendmentRecord` with `AmendmentRecord.outcome` `Applied` or `Pending` (older pending entries become `Superseded`; respect the `WorkloadAccessRequest.status.amendments` cap by dropping the oldest); set or clear condition `AmendmentPending`; extend `strategy_test.go`
- [X] T057 [US4] Verify and, where needed, extend `pkg/workloadaccess/session/table.go` so a narrowing delivered by informer or the 10 s re-check closes only sessions whose pod or access type is no longer in `status.approved` (`NoLongerCovered`) and moves the expiry timer in both directions without touching covered sessions (FR-024, SC-011)
- [X] T058 [US4] Implement amendment decisions in `pkg/registry/access/workloadaccessrequest/storage/approval.go` per data-model.md "approve (amendment)" and "deny (amendment)": same checks as initial plus `now < expirationTime`; `Approve` sets `status.approved` from spec (new targets resolved, existing targets keep their UIDs) and `expirationTime = activationTime + spec.durationSeconds`; `Deny` leaves approved terms untouched; record `ApprovalRecord.kind` `Amendment` and the `AmendmentRecord.outcome`; clear `AmendmentPending`
- [X] T059 [P] [US4] Implement `kubectl access amend` in `staging/src/k8s.io/kubectl/pkg/cmd/access/amend.go` (prints which changes are immediate and which await approval, using a kubectl-local copy of the classification — staging cannot import `pkg/`) and `kubectl access done` in `staging/src/k8s.io/kubectl/pkg/cmd/access/done.go`; tests in `amend_test.go`
- [X] T060 [US4] Show pending differences (`field: approved -> requested`) and amendment history in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go`, and make `approve` (`decide.go`) print the pending difference before approving an amendment

### Tests for User Story 4

- [X] T061 [US4] Integration test `test/integration/workloadaccess/amend_test.go` for US4 sc. 1–8 and the quickstart "widening without approval" list: update, patch, remove-then-re-add, raising `durationSeconds`, unsetting `maxSessions` never change `status.approved` before a second person approves; self-approval of an amendment refused; approved amendment is usable without reconnecting and the first session was never interrupted; denied amendment keeps prior terms; removing a target closes its session within 30 s (also when carried by the other API server); shortening below elapsed time expires in the same write; duration above 28800 rejected; amending a denied/expired/revoked request refused; requester `done` → `Revoked` / `MarkedDone`

**Checkpoint**: Amendments work without weakening US1/US2 guarantees.

---

## Phase 7: User Story 5 - One approval, one session, by policy (Priority: P2)

**Goal**: Operator-set bounds that namespace admins cannot relax, enforced on create, amend and approval;
session limits hold exactly under concurrency.

**Independent Test**: Apply a cluster policy requiring a limit of one session and one hour on `payments`;
requests without a limit or over an hour are rejected naming the rule; a looser namespace policy is
shadowed; 50 simultaneous opens under a one-session request yield exactly one (quickstart Scenario 5).

### Implementation for User Story 5

- [X] T062 [P] [US5] Implement `pkg/workloadaccess/policy/policy.go`: `Effective(namespace, clusterPolicies, namespacePolicy)` as the field-wise most restrictive combination (R-26) over `data-model.md` → `WorkloadAccessPolicy.spec.requireSessionLimit`, `WorkloadAccessPolicy.spec.maxSessionLimit`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedAccessTypes`, `WorkloadAccessPolicy.spec.allowNodeTargets` and the `ClusterWorkloadAccessPolicy.spec` bounds including `ClusterWorkloadAccessPolicy.spec.nodeTargets.allowed`; `Check(spec, effective)` returning the violated `<policy kind>/<name>: <field>`; unit tests in `policy_test.go`
- [X] T063 [US5] Enforce policy at admission in `plugin/pkg/admission/workloadaccess/policy.go`: on request create and spec update run `Check` against the effective policy and reject with 422 naming the rule (FR-011, FR-058); approved terms are not re-evaluated when policy changes; unit tests in `policy_test.go`
- [X] T064 [US5] Re-check the effective policy at approval (initial and amendment) in `pkg/registry/access/workloadaccessrequest/storage/approval.go` (422 naming the policy), and switch T038's `serviceAccountApprovers` lookup to the `policy` package
- [X] T065 [P] [US5] Controller policy status in `pkg/controller/workloadaccess/policystatus.go`: write `data-model.md` → `WorkloadAccessPolicy.status.effective` and condition `Shadowed` (`WorkloadAccessPolicy.status.conditions`) when a namespace value is looser than an operator bound; unit test in `policystatus_test.go`

### Tests for User Story 5

- [X] T066 [US5] Integration test `test/integration/workloadaccess/policy_test.go` for US5 sc. 1–5 and SC-007: missing `maxSessions` rejected naming `ClusterWorkloadAccessPolicy/<name>: requireSessionLimit`; `maxSessions` above `maxSessionLimit` and duration above the bound rejected on create and on amend; a looser `WorkloadAccessPolicy/default` is accepted, has no effect and reports `Shadowed`; tightening policy leaves approved terms alone but blocks the next amendment; with limit N, N+50 concurrent opens split across two API servers register exactly N sessions (run for N=1 and N=3, repeated)

**Checkpoint**: The Helios rule is enforceable.

---

## Phase 8: User Story 6 - Node-level debugging (Priority: P3)

**Goal**: Node targets, where the operator allows them, give the requester a recorded node shell in a
system namespace no namespace-level permission can reach, removed when the request ends.

**Independent Test**: With node targets allowed and one node dedicated to `payments`, alice requests the
node, bob approves, `kubectl access shell` gives a host shell; bob cannot approve a shared node nor touch
the debugging pod; ending the request removes the pod (quickstart Scenario 6).

**Depends on**: US5 (`policy` package) and US3 (`/recording`).

### Implementation for User Story 6

- [X] T067 [US6] Enforce node-target policy: extend `pkg/workloadaccess/policy/policy.go` `Check` so a `Node` target is rejected unless the effective policy allows node targets (default not allowed, FR-033/FR-057), expose `DedicatedTo(namespace, node)` from `data-model.md` → `ClusterWorkloadAccessPolicy.spec.nodeTargets.dedicatedNodeSelector`; extend `policy_test.go`
- [X] T068 [US6] Add node checks to approval in `pkg/registry/access/workloadaccessrequest/storage/approval.go` (R-25): per node target (initial or amendment) require `approve` on `nodeaccess.access.k8s.io/<node>` at cluster scope or `DedicatedTo`; stable 403 wording from contracts/api.md; record a `data-model.md` → `NodeEnvironment` entry (`NodeEnvironment.nodeName`, `NodeEnvironment.dedicated` decided here, `NodeEnvironment.phase` `Provisioning`) in `WorkloadAccessRequest.status.nodeEnvironments`
- [X] T069 [P] [US6] Create system namespace `kube-workload-access` (label `pod-security.kubernetes.io/enforce=privileged`) alongside the other system namespaces when the gate is on, in `pkg/controlplane/instance.go` (list passed to `pkg/controlplane/controller/systemnamespaces`)
- [X] T070 [P] [US6] Restrict `kube-workload-access` in `plugin/pkg/admission/workloadaccess/nodeenv.go`: pod create/update/delete and `ephemeralcontainers` only by the controller identity (R-25, FR-036, FR-038); unit tests in `nodeenv_test.go`
- [X] T071 [US6] Controller node environment lifecycle in `pkg/controller/workloadaccess/nodeenv.go`: one pod per approved node target reproducing the `sysadmin` profile of `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go` (privileged, host PID/network/IPC, host root at `/host`), `nodeName` pinned, tolerate all taints, `restartPolicy: Never`, `activeDeadlineSeconds` to `activationTime + 8h`, request annotations per data-model.md; image from new flag `--workload-access-node-debug-image` in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` (unset → `NodeEnvironmentFailed`); maintain `data-model.md` → `NodeEnvironment.podName`, `NodeEnvironment.podUID`, `NodeEnvironment.phase`, `NodeEnvironment.message` and condition `NodeEnvironmentsReady`; delete the pod when the request ends or the target is removed; no fallback when the node is gone; unit tests in `nodeenv_test.go`
- [X] T072 [US6] Cover node sessions: extend `pkg/workloadaccess/coverage/coverage.go` (pod UID in `status.nodeEnvironments`, requester only, `exec`/`attach` only), and make `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` and the `SessionGate` call in `pkg/registry/core/pod/rest/subresources.go` apply in `kube-workload-access`; session `target` records the node; extend `coverage_test.go`
- [X] T073 [US6] Node-session recording reads in `pkg/registry/access/workloadaccessrequest/storage/recording.go` (R-22, FR-039): require `review` on `nodeaccess.access.k8s.io/<node>` or, for a dedicated node, the namespace permission; the requester exception does not apply
- [X] T074 [P] [US6] Implement `kubectl access shell NAME --node NODE [-- CMD]` in `staging/src/k8s.io/kubectl/pkg/cmd/access/shell.go` (looks up the pod in `status.nodeEnvironments`, then ordinary exec), `--node` on `request`/`amend`, and node environments in `describe.go`

### Tests for User Story 6

- [X] T075 [US6] Integration test `test/integration/workloadaccess/node_test.go` for US6 sc. 1–7: node request rejected where not allowed and with `port-forward`; lead approves a dedicated node, is refused for a shared one even with pods there, cluster admin approves it; adding a node target by amendment needs approval with the node checks; another user, the lead, and a different request of the same requester cannot exec into the pod; lead cannot get/delete/patch pods or add ephemeral containers in `kube-workload-access`; pod removed on done/revoke/expiry/target removal and session closed within 30 s; node recording unreadable by namespace reviewer for a shared node and by the requester

**Checkpoint**: Node debugging works for dedicated and shared nodes with the right approver.

---

## Phase 9: User Story 7 - Web terminal opens a session for the engineer (Priority: P3)

**Goal**: The requester of an active request obtains an opaque credential that can only open that request's
sessions and is checked against live request state on every use.

**Independent Test**: `kubectl access credential` as alice, use the token from a clean kubeconfig: exec to a
covered pod works and is recorded with `viaCredential: true`; everything else is Unauthorized/Forbidden; the
same token survives an approved extension and dies on revoke (quickstart Scenario 7).

### Implementation for User Story 7

- [X] T076 [P] [US7] Implement `pkg/workloadaccess/token/token.go`: generate, parse and hash the format of R-16 (`k8s-wa-v1.<ns>.<name>.<id>.<secret>`), constant-time hash comparison against `data-model.md` → `CredentialRecord.secretHash`; unit tests in `token_test.go` (malformed tokens, names containing dots handled per the chosen encoding)
- [X] T077 [US7] Implement `pkg/registry/access/workloadaccessrequest/storage/credential.go` and expose `workloadaccessrequests/credential` (R-18, contracts/api.md): caller must be `SamePerson` as requester, request active by phase and clock, `data-model.md` → `WorkloadAccessRequest.status.credentials` cap → 409; store only a `CredentialRecord` (`CredentialRecord.id`, `CredentialRecord.issuedTime`, `CredentialRecord.secretHash`); return the token once; audit annotation `access.k8s.io/credential-id`; keep the token out of logs and out of audit `RequestResponse` the way `serviceaccounts/token` does
- [X] T078 [US7] Implement the authenticator `plugin/pkg/auth/authenticator/workloadaccess/authenticator.go` (R-17): terminal for the `k8s-wa-v1.` prefix from the header or WebSocket bearer subprotocol; reject unless `RequestInfo` is `pods/exec|attach|portforward` in the credential's namespace or `kube-workload-access` and no `Impersonate-*` header is present; quorum-read the request and reject on any error, on a request not active by clock, or on hash mismatch; return the synthetic identity, group and extras of R-17; unit tests in `authenticator_test.go`
- [X] T079 [US7] Put the authenticator first in the union and outside the token success cache in `pkg/kubeapiserver/authenticator/config.go` (gate on only); test that a `k8s-wa-v1.` token never reaches other token authenticators and that other tokens never reach this one
- [X] T080 [US7] Credential identities in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go`: Allow only a covered session of the bound request, Deny everything else, Deny when the cache is not synced (contracts/authorization.md); extend `authorizer_test.go`
- [X] T081 [US7] Credential path in `pkg/workloadaccess/session/gate.go`: a credential identity must register under its bound request (same checks, same session limit) and never falls back to standing permission; set `data-model.md` → `SessionRecord.viaCredential` / `SessionRecord.credentialID`, attribute `SessionRecord.user` to the requester, set audit `via-credential` and `credential-id`; the live table (T030) re-checks credential sessions like any other
- [X] T082 [P] [US7] Implement `kubectl access credential NAME` in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go` (prints the token once to stdout, nothing else)

### Tests for User Story 7

- [X] T083 [US7] Integration test `test/integration/workloadaccess/credential_test.go` for US7 sc. 1–7 and the quickstart credential list: issue refused for another user, for an inactive request and when authenticated by a credential; token works for a covered exec and the session is attributed to request, requester and approver; refused for an uncovered pod, every non-session verb (get/list/create, `selfsubjectreviews`, `/approval`, `/credential`), with impersonation headers, in another namespace; refused after expiry with no extension, after revocation, after the target is removed, and against an API server that cannot reach etcd; open credential sessions close within 30 s of revocation; same token works after an approved extension; with a one-session limit the token cannot open a second session after a kubectl one; the token does not appear in the request object, events, audit log or recording

**Checkpoint**: Terminal services can use the feature without holding user credentials.

---

## Phase 10: User Story 8 - Operator onboarding and visibility (Priority: P3)

**Goal**: Events for every lifecycle step, sev1 escalation that only notifies, an optional non-blocking
outbound destination, metrics, and proof that nothing changes when the feature is off.

**Independent Test**: With the gate off nothing differs; with it on and a namespace opted in, lifecycle
Events appear on the request, a sev1 request left alone produces `Escalated` at 10 minutes and stays
`Pending`, an unreachable notification endpoint delays nothing, and metrics are exported (quickstart
Scenario 8).

### Implementation for User Story 8

- [X] T084 [US8] Controller events in `pkg/controller/workloadaccess/events.go`: emit the `events.k8s.io/v1` Events listed in contracts/authorization.md (lifecycle, amendment events with the field-by-field diff as `note`, `SessionStarted`/`SessionEnded`, `NodeEnvironmentFailed`) from status transitions, de-duplicated with `data-model.md` → `WorkloadAccessRequest.status.observedEventSequence`; never include tokens or recording content; unit tests in `events_test.go`
- [X] T085 [US8] Escalation in `pkg/controller/workloadaccess/escalation.go`: at `creationTimestamp + 10m` emit `Escalated` for a still-pending request whose `data-model.md` → `WorkloadAccessRequest.spec.severity` is `sev1`; no other effect (FR-061, FR-014); unit test in `escalation_test.go` asserting the controller's client is never used on `/approval`
- [X] T086 [P] [US8] Outbound notifications in `pkg/controller/workloadaccess/notify.go`: kubeconfig-style webhook from new flag `--workload-access-notification-config` (`cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`), `WorkloadAccessNotification` payload per contracts/authorization.md, bounded in-memory queue, drop on overflow or failure, at-most-once (FR-060); unit tests in `notify_test.go` with a hanging endpoint
- [X] T087 [P] [US8] Controller metrics `workload_access_requests_total{outcome}` and `workload_access_approval_duration_seconds` in `pkg/controller/workloadaccess/metrics/metrics.go` (ALPHA), recorded from the transitions handled in T034, T041 and T084
- [X] T088 [P] [US8] API server metrics `apiserver_workload_access_active_sessions{access_type}`, `apiserver_workload_access_recorded_bytes_total`, `apiserver_workload_access_session_registrations_total{result}` in `pkg/workloadaccess/session/metrics.go`, updated from `gate.go`, `table.go` and `pkg/workloadaccess/recording/writer.go`
- [X] T089 [P] [US8] Implement `kubectl access watch NAME` in `staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go` (follow the request's Events until it reaches a final phase; notes through `printers.EscapeTerminal`)

### Tests for User Story 8

- [X] T090 [US8] Integration test `test/integration/workloadaccess/operator_test.go` for US8 sc. 1–5: gate off → group not served, `WorkloadAccess` authorization mode rejected, pod exec path unchanged, an existing request object confers nothing; namespace opt-out while a session is open closes it within 30 s; sev1 request produces `Escalated` at 10 minutes (fake clock) and stays `Pending` with no access; with an unreachable notification endpoint, file/approve/exec complete within the normal bound; a standing-permission exec in an opted-in namespace has audit annotation `access.k8s.io/session-source=standing` and a request session has `request`, `approver` and `session-id`; each lifecycle step produces its Event

**Checkpoint**: All eight stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story proof, the real-kubelet path and repository hygiene.

- [X] T091 [P] Integration test `test/integration/workloadaccess/isolation_test.go` for SC-008/SC-009 across stories: lead of namespace A cannot approve, revoke, read recordings, obtain credentials or reach node pods for namespace B by any sequence of feature actions; a `view`-only user cannot read any recording; cross-check that every item in quickstart.md "Adversarial cases the integration suite must contain" maps to a test, adding any that are missing here
- [X] T092 [P] E2E test `test/e2e/auth/workload_access.go` tagged `[Feature:WorkloadAccessRequests]` (R-33): real-kubelet exec under a request with recording replay, expiry closing a live shell, and a node debugging shell on a dedicated node
- [X] T093 Run `make update` and `make verify`; fix what they report without hand-editing generated files; confirm no `go.mod`/`go.work` change, boilerplate on every new file, and no `k8s.io/kubernetes` import under `staging/`
- [X] T094 Run `make test` for the package list in quickstart.md "Automated checks", `make test-integration WHAT=./test/integration/workloadaccess`, and `make test-integration WHAT=./test/integration/auth` unmodified (SC-010)
- [X] T095 Measure session-admission overhead in `test/integration/workloadaccess/session_test.go` (benchmark or timed loop): one quorum GET and one status write per open, p99 under 250 ms on local etcd; confirm zero added calls on the exec path with the gate off or the namespace not opted in (plan.md Performance Goals)
- [ ] T096 Walk through quickstart.md Scenarios 1–8 on `hack/local-up-cluster.sh` with real separate credentials and record any deviation against the spec in the PR description
- [ ] T097 Prepare the mergeable slices listed in plan.md "Structure Decision" as separate commits/PRs (no fixup commits; no `@mentions` or `fixes #` in messages), each PR description disclosing AI use, listing the plan.md Complexity Tracking deviations and research.md "Residual risks" for sign-off by the spec owners

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: after Setup. Blocks every story. Inside it: T004 → T005 → T006 → T008 → T009; T012–T015 after T009; T017, T018 after T009; T019 after T015; T020 last.
- **US1 (Phase 3)**: after Foundational.
- **US2 (Phase 4)**: after Foundational; T038 edits the approval handler created by T021, and T045 opens sessions, so in practice after US1.
- **US3 (Phase 5)**: after US1 (capture path).
- **US4 (Phase 6)**: after US1 and T039 (revocation, for `done`).
- **US5 (Phase 7)**: after US1; T064 touches T038's code (US2).
- **US6 (Phase 8)**: after US5 (policy) and US3 (recording read); uses amendment approval from US4 for the "add a node target" case in T075.
- **US7 (Phase 9)**: after US1 and US2; the extension case in T083 needs US4, the node-namespace path needs US6 (skip that sub-case if US6 is not in the build).
- **US8 (Phase 10)**: after US1 and US2; amendment and node events need US4 and US6 to have something to report.
- **Polish (Phase 11)**: after the stories being shipped.

### User Story Dependencies

```text
Foundational ─▶ US1 ─▶ US2 ─┬─▶ US3 ─┐
                            ├─▶ US4  ├─▶ US6
                            ├─▶ US5 ─┘
                            ├─▶ US7   (extension case needs US4)
                            └─▶ US8   (full event set needs US4, US6)
```

US3, US4, US5, US7 and US8 do not depend on each other beyond the noted sub-cases and can proceed in
parallel once US1 and US2 are in. The stories share one request object and one approval handler by design
(spec Key Entities: "one object that is both the ask and the grant"), so they are less independent than
the template assumes; the shared files are called out below.

### Files touched by several stories (serialize these edits)

- `pkg/registry/access/workloadaccessrequest/storage/approval.go`: T021, T038, T058, T064, T068
- `pkg/registry/access/workloadaccessrequest/strategy.go`: T012, T056
- `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go`: T024, T048, T072, T080
- `pkg/workloadaccess/session/gate.go` / `table.go`: T029, T030, T057, T081, T088
- `pkg/registry/core/pod/rest/subresources.go`: T033, T046, T072
- `pkg/controlplane/instance.go`: T015, T033, T049, T069
- `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go`: T044, T053, T060, T074
- `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`: T018, T050, T071, T086

### Within Each User Story

- Shared logic in `pkg/workloadaccess/*` before the handler, plugin or controller that calls it.
- Server before kubectl; kubectl tasks need only the generated client (T009) and can start early.
- The story's integration test last; it must pass before the checkpoint.

### Parallel Opportunities

- Setup: T002, T003 alongside T001.
- Foundational: T007, T010, T011 while types settle; T014, T016, T018 after T009.
- US1: T022, T023, T026, T027 together; T034 and T035 any time after Foundational.
- US2: T040, T041, T042, T043, T044 together.
- US3: T049, T050, T051, T052 together.
- US5: T062 and T065 together; US6: T069, T070, T074; US7: T076, T082; US8: T086–T089.
- Across stories: all `kubectl access` tasks (T035, T043, T044, T053, T059, T060, T074, T082, T089) form
  plan slice 8 and can be done by one person in parallel with the server work.

---

## Parallel Example: User Story 1

```bash
# After Phase 2, start the independent building blocks together:
Task: "T022 controller-owner stamp in plugin/pkg/admission/workloadaccess/ownerstamp.go"
Task: "T023 coverage in pkg/workloadaccess/coverage/coverage.go"
Task: "T026 chunk store in pkg/registry/access/recordingchunk/storage.go"
Task: "T027 frame encoding in pkg/workloadaccess/recording/frame.go"
Task: "T035 kubectl access request in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go"

# Then the serial spine:
# T021 approval → T024/T025 authorizer → T028 writer → T029 gate → T030 table → T031/T032 handler → T033 Connect wiring → T036 test
```

## Parallel Example: User Story 2

```bash
Task: "T040 tamper-resistance in plugin/pkg/admission/workloadaccess/protect.go"
Task: "T041 lapse in pkg/controller/workloadaccess/lapse.go"
Task: "T042 table columns in pkg/printers/internalversion/printers.go"
Task: "T043 approve/deny/revoke in staging/src/k8s.io/kubectl/pkg/cmd/access/decide.go, revoke.go"
Task: "T044 list/describe in staging/src/k8s.io/kubectl/pkg/cmd/access/list.go, describe.go"
```

## Parallel Example: User Story 3

```bash
Task: "T049 chunk deletion hook and sweeper"
Task: "T050 retention in pkg/controller/workloadaccess/retention.go"
Task: "T051 CarrierLost in pkg/controller/workloadaccess/carrier.go"
Task: "T052 sanitiser in staging/src/k8s.io/kubectl/pkg/cmd/access/sanitize.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 (plan slice 1) — mergeable on their own; feature inert.
2. Phase 3 (US1) — **stop and validate** with T036/T037: this is the demonstrable core.
3. Phase 4 (US2) — both are P1, and US1 without US2 has no revocation, no service-account approver
   refusal and no status/delete protection. **The MVP to enable anywhere is US1 + US2.**

### Incremental Delivery

1. Foundational → inert API.
2. US1 + US2 → request, approve, recorded exec/attach, revoke (MVP).
3. US3 → port-forward, review, replay, retention. US4 → amendments. US5 → policy. Any order.
4. US6 → nodes (needs US3, US5). US7 → credentials. US8 → events, escalation, metrics.
5. Polish → e2e, verification, PR slicing.

### Parallel Team Strategy

After US1 + US2: one developer each on US3, US4, US5; kubectl tasks to a fourth from Phase 2 onward; US6,
US7, US8 as the P2 stories land. Coordinate on the shared files listed above.

---

## Notes

- [P] = different files and no dependency on an unfinished task.
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of repeating them. If a
  constraint changes, change data-model.md and T006/T007, not the task text.
- Decisions taken while generating this list (nobody was available to ask):
  1. **Tests are included** (see header) but not written first.
  2. **Recording capture is in US1, not US3**, so no build ever has an unrecorded request session (plan.md:
     "Slice 3 deliberately cannot grant a usable session before slice 4 lands"). US3 keeps port-forward
     recording, reading, replay and retention.
  3. **Initial approve *and* deny are in US1** (T021): US1 cannot be tested without approval and the two
     decisions are one handler. US2 adds the identity-class rule, revocation and tamper-resistance.
  4. **Namespace opt-in protection is Foundational** (T017) although its acceptance scenario is in US8:
     coverage in US1 depends on the `opted-in-at` annotation that the same code writes.
  5. **Own-request-only updates are Foundational** (T012) although the story is US4: the requester role
     grants `update`, so leaving it for later would let requesters edit each other's requests meanwhile.
  6. **Printer columns moved from plan slice 1 to US2** (T042): they exist for US2 sc. 1.
  7. `.specify/memory/constitution.md` is still the unfilled template (R-28); the binding rules used are
     `AGENTS.md` and plan.md gates G1–G9, summarised at the top of this file.
- The design departs from the PRD and, in places, from the literal spec (plan.md Complexity Tracking,
  research.md entries marked **[deviation]**). T097 carries those to the spec owners; nothing here resolves
  them.
- Implementation record (`/speckit-implement`; nobody was available to ask, so each choice below was made
  and recorded here):
  1. **T096 is not done.** `hack/local-up-cluster.sh` needs root and a container runtime the implementing
     environment did not have. Scenarios 1–8 are exercised by `test/integration/workloadaccess` (53 tests,
     separate static-token identities, one or two API servers, fake kubelet) and by the e2e file from T092,
     which compiles but has not been run against a cluster.
  2. **T097 is not done.** The run was told to leave everything uncommitted, so no commits or PRs exist. The
     working tree follows the plan.md slice boundaries by directory; the deviations below belong in the PR
     descriptions, together with the AI-use disclosure.
  3. **T093/T094 were run as their constituent scripts**, not as whole `make update` / `make verify` /
     `make test`: `hack/update-codegen.sh`, `update-openapi-spec.sh`, `update-featuregates.sh`,
     `update-metrics-documentation-list.sh`, the API compatibility fixtures, the `hack/verify-*.sh` scripts
     relevant to the change, unit tests of every new or touched package, and the `workloadaccess`, `auth`
     and `etcd` integration packages. `verify-golangci-lint`, `verify-typecheck` and `verify-vendor` were not
     run. `verify-import-boss` passed before the last edit (note 14) and timed out when rerun after it.
     `verify-boilerplate` reports only Spec Kit's own scripts under `.specify/`.
  4. Feature gate `WorkloadAccessRequests` is registered at **1.38** (the tree's version), per R-29.
  5. `AmendmentClass` has an extra value `Informational` for reason-only edits (data-model.md lists three).
  6. A revocation's `message` is accepted and audited but not stored: the status has no field for it.
  7. Session end reasons include `Completed` for a normally closed stream.
  8. The controller's pod permissions are a cluster-wide ClusterRole rather than a Role in
     `kube-workload-access`; that namespace is created by an API-server post-start hook because the
     system-namespaces controller cannot set labels.
  9. The `admin` aggregate also gets `bind` on the three workload-access roles so a namespace admin can hand
     them out.
  10. A client-supplied `opted-in-at` annotation is overwritten by admission instead of being refused, and
      a wrong controller-owner stamp from the controller identity is replaced by the verified owner.
  11. The admission plugin checks policy in every namespace, opted in or not, and its dedicated-node selector
      and safe-text checks are stricter than data-model.md requires.
  12. `CarrierLost` detection relies on API-server identity leases.
  13. The `/credential` response is kept out of the audit log through a new `audit.OmitResponseObject` in
      `k8s.io/apiserver/pkg/audit`; this is an addition to a staging package not listed in plan.md.
  14. Internal `WorkloadAccessRequestSpec.DurationSeconds` and `NodeTargetPolicy.Allowed` are pointers, like
      v1alpha1, so the group passes `TestMemoryIdenticalConversion` without an exemption.
  15. Not staged in integration, covered by unit tests only: a blocked request informer on the carrying
      server, etcd failing at session open or mid-session, and a credential presented to an API server that
      cannot reach etcd.
  16. Observed, unchanged: a session opened immediately after another ends can conflict with the completion
      write and retry (one more read and write); when several of a user's requests refuse at the same rank,
      the refusal names the first of them.
- The human author is responsible for everything submitted; see `CONTRIBUTING.md`.
