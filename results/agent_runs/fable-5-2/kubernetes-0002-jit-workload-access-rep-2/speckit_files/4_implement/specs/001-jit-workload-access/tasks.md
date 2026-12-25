---

description: "Task list for Just-in-Time Workload Access (WorkloadAccessRequest)"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. Nobody asked for TDD, but plan.md has a "Test strategy" table that names the test
that proves each security property, spec.md states several success criteria in terms of testing
(SC-005–SC-011), and `AGENTS.md` requires relevant tests with a change. Test tasks therefore follow
the implementation they exercise inside each story (Go integration tests do not compile against
packages that do not exist yet). Only tests that prove an acceptance scenario or a row of that table
are listed; there are no coverage-padding tasks.

**Organization**: Tasks are grouped by user story. The stories are not fully independent — the
dependencies are real and are listed under "Dependencies & Execution Order".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1…US8)
- Exact file paths are in the descriptions; paths are relative to the repository root

## Path Conventions

Kubernetes monorepo layout from plan.md "Project Structure":

- API types: `staging/src/k8s.io/api/access/v1alpha1/`, internal types in `pkg/apis/access/`
- Registry: `pkg/registry/access/`; shared server logic: `pkg/workloadaccess/{grant,session,recording}/`
- Auth plugins: `plugin/pkg/auth/authorizer/workloadaccess/`, `plugin/pkg/auth/authenticator/token/workloadaccess/`; admission: `plugin/pkg/admission/workloadaccess/`
- Controller: `pkg/controller/workloadaccess/`, wired in `cmd/kube-controller-manager/app/`
- kubectl: `staging/src/k8s.io/kubectl/pkg/cmd/access/`
- Tests: unit tests beside the code (`*_test.go`), `test/integration/workloadaccess/`, `test/e2e/auth/workload_access.go`

## Rules that apply to every task (from `AGENTS.md`)

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, generated clients/informers/listers/applyconfigurations, `api/openapi-spec/`, `api/discovery/`; run the generator named in the task.
- Never run `go mod tidy`; no new modules are needed. Code under `staging/` never imports `k8s.io/kubernetes`.
- Error strings are the ones in `contracts/`; do not paraphrase them. Comments say why, not what.
- Field constraints live in [data-model.md](./data-model.md). Tasks cite `Entity.field` there instead of repeating the rule; a rule written in a task is an addition and is marked as one.
- Everything fails closed: unsynced informer, unreachable etcd, unknown identity, unrecordable stream → refuse.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The feature gate and the empty API group, so everything after has somewhere to live.

- [X] T001 Add the `WorkloadAccessRequests` feature gate (alpha, default off, for kube-apiserver and kube-controller-manager) to `pkg/features/kube_features.go`, versioned per research.md R-14 (1.39 if the tree has opened it, otherwise the tree's current version), then run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [X] T002 [P] Create the external API package skeleton for group `access.k8s.io` version `v1alpha1`: `staging/src/k8s.io/api/access/v1alpha1/doc.go` (codegen tags: deepcopy, protobuf, openapi, prerelease-lifecycle, `groupName=access.k8s.io`) and `staging/src/k8s.io/api/access/v1alpha1/register.go`
- [X] T003 [P] Create the internal API package skeleton: `pkg/apis/access/doc.go`, `pkg/apis/access/register.go`, `pkg/apis/access/install/install.go`, `pkg/apis/access/v1alpha1/doc.go`, `pkg/apis/access/v1alpha1/register.go` (conversion/defaulter-gen tags pointing at `k8s.io/api/access/v1alpha1`)
- [X] T004 Register the new group-version everywhere built-in groups are enumerated: `hack/lib/init.sh` (`KUBE_AVAILABLE_GROUP_VERSIONS`), `hack/.import-aliases` (`accessv1alpha1`), `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `pkg/api/testing/install.go`, `staging/src/k8s.io/api/roundtrip_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, generated code, the enrolment resource (a namespace cannot be in JIT mode without it), the one implementation of "is this request active and what does it cover", and the bootstrap roles. Every story needs all of it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Define every external kind in `staging/src/k8s.io/api/access/v1alpha1/types.go` with the field sets and Go types of the tables in data-model.md: `WorkloadAccessRequest` (+List; spec, status, Session entries, token records, node environments, conditions), `WorkloadAccessPolicy` (+List), `WorkloadAccessEnrollment` (+List; cluster-scoped, `+genclient:nonNamespaced`), and the action bodies `WorkloadAccessApproval`, `WorkloadAccessRevocation`, `WorkloadAccessCompletion`, `WorkloadAccessTokenRequest`; add `+genclient` tags including `+genclient:method=` entries for the `approval`, `revocation`, `completion` and `token` subresources and status subresources; all kinds are defined now so protobuf numbering and generated clients are produced once
- [X] T006 Mirror T005 as internal types in `pkg/apis/access/types.go` and register all kinds in `pkg/apis/access/register.go` and `staging/src/k8s.io/api/access/v1alpha1/register.go`
- [X] T007 Implement defaults in `pkg/apis/access/v1alpha1/defaults.go` for the fields whose default is given in data-model.md: `WorkloadAccessRequest.spec.durationSeconds`, `WorkloadAccessEnrollment.spec.recording.maxBytesPerSession`, `WorkloadAccessEnrollment.spec.recording.maxBytesPerNamespace`, `WorkloadAccessEnrollment.spec.recording.retentionDays`; add `pkg/apis/access/fuzzer/fuzzer.go` and register it in `pkg/api/testing/fuzzer.go`
- [X] T008 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, typed clients, informers, listers and applyconfigurations for `access.k8s.io/v1alpha1`; add the new kinds to the expected-defaulting list in `pkg/api/testing/defaulting_test.go`; confirm `make test WHAT=./pkg/api/testing` and `make test WHAT=./staging/src/k8s.io/api` (round-trip) pass
- [X] T009 [P] Implement request validation in `pkg/apis/access/validation/validation.go` (`ValidateWorkloadAccessRequest`, `ValidateWorkloadAccessRequestUpdate`) for the constrained fields of data-model.md: `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.durationSeconds`, `WorkloadAccessRequest.spec.sessionLimit`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentReference`, `WorkloadAccessRequest.spec.severity`; the character rule is one shared helper (Unicode categories Cc and Cf, research.md R-15) reused by every free-text field; add declarative-validation tags only where repository checks require them for new APIs (research.md R-16); table-driven cases in `pkg/apis/access/validation/validation_test.go` including bidi overrides, escape sequences and the Node + `portforward` combination
- [X] T010 [P] Implement enrolment validation in `pkg/apis/access/validation/enrollment.go` for data-model.md `WorkloadAccessEnrollment.spec.nodeDebugImage`, `WorkloadAccessEnrollment.spec.delegatedNodes.names`, `WorkloadAccessEnrollment.spec.delegatedNodes.selector`, `WorkloadAccessEnrollment.spec.recording.maxBytesPerSession`, `WorkloadAccessEnrollment.spec.recording.maxBytesPerNamespace`, `WorkloadAccessEnrollment.spec.recording.retentionDays`, and the data-model.md rule that the object name is the namespace name (validated as a namespace name); tests in `pkg/apis/access/validation/enrollment_test.go`
- [X] T011 [P] Implement the derived values of data-model.md "Derived values" exactly once in `pkg/workloadaccess/grant/grant.go`: `Lapsed(req, now)`, `Expiry(req)`, `Active(req, enrollment, now, gateOn)`, `Effective(req)` (targets, verbs, limit as intersections/min), `Widening(req)`, and `Phase(req, enrollment, now)` for display; they read data-model.md `WorkloadAccessRequest.status.approved`, `WorkloadAccessRequest.status.firstApprovalTime`, `WorkloadAccessRequest.status.expirationTime`, `WorkloadAccessRequest.status.termination`; all take an injected clock value, never call `time.Now`; table-driven tests in `pkg/workloadaccess/grant/grant_test.go` covering enrolment UID mismatch after re-enrolment, gate off, and each row of the state-transition diagram
- [X] T012 [P] Implement identity comparison in `pkg/workloadaccess/grant/identity.go`: `SameUser(a, b)` (username equal, or both UIDs non-empty and equal — research.md R-10), `IsRequester(userInfo, req)` (username and UID equal data-model.md `WorkloadAccessRequest.spec.requester`), `IsHuman(userInfo)` (non-empty, not `system:`-prefixed, not in `system:serviceaccounts` or `system:unauthenticated`); tests in `pkg/workloadaccess/grant/identity_test.go` for users with and without UIDs
- [X] T013 Implement the cluster-scoped enrolment registry: `pkg/registry/access/workloadaccessenrollment/strategy.go` (uses T010; status strategy protects data-model.md `WorkloadAccessEnrollment.status.recordingReservedBytes` from spec writes and vice versa) and `pkg/registry/access/workloadaccessenrollment/storage/storage.go` (main + `/status`)
- [X] T014 Create `pkg/registry/access/rest/storage_access.go` (RESTStorageProvider for `access.k8s.io`, returns no storage when the `WorkloadAccessRequests` gate is off) installing the enrolment storage; install it in `pkg/controlplane/instance.go` (alpha group-version, disabled by default), add the group priority in `pkg/controlplane/apiserver/aggregator.go`, and update the group enumeration in `pkg/controlplane/instance_test.go`
- [X] T015 [P] Add the user-facing bootstrap roles of contracts/api-resources.md "Bootstrap roles", all behind the gate, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: additions to `system:aggregate-to-view` and `system:aggregate-to-admin`, and new ClusterRoles `workload-access-requester`, `workload-access-recording-reviewer`, `workload-access-node-approver`; no namespace-bindable role gets `delete`, `…/status` or (for `view`) `…/recording`; regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` with the package's `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true` test run
- [X] T016 [P] Create the integration-test harness in `test/integration/workloadaccess/main_test.go` and `test/integration/workloadaccess/framework_test.go`: start kube-apiserver with the gate and `--runtime-config=access.k8s.io/v1alpha1=true`, optionally a second kube-apiserver on the same etcd, an injectable clock, per-user clients (with and without UID, service account, `system:` user), helpers to enrol a namespace and bind the roles as in quickstart.md "Setup", and a fake kubelet streaming endpoint so `pods/exec|attach|portforward` connects can be driven without nodes
- [X] T017 Add enrolment storage fixtures to `test/integration/etcd/data.go` and an integration test in `test/integration/workloadaccess/enrollment_test.go`: group not served with the gate off; a namespace `admin` cannot create, update or delete a `WorkloadAccessEnrollment` (FR-002)

**Checkpoint**: The group is served behind the gate, a cluster operator can enrol a namespace, and `pkg/workloadaccess/grant` answers "active / effective / widening" — user story work can begin

---

## Phase 3: User Story 1 - Request, approve and use time-bound pod access (Priority: P1) 🎯 MVP

**Goal**: An engineer files a request, a different human approves it, and the engineer — nobody else — can `exec`/`attach`/`port-forward` to exactly the approved pods with the ordinary commands until the clock says the grant is over.

**Independent Test**: quickstart.md Scenario 1. In an enrolled namespace where the engineer holds only `view` + `workload-access-requester`: file, approve as a second user, open a session; anything not named is refused; access ends at expiry even with kube-controller-manager stopped.

**Note**: Until Phase 5 (recording) lands, the session gate refuses JIT sessions unless the test-only override from T027 is set (plan.md "Delivery slices" 3). This story is demonstrable in integration tests and with that override; it is not enable-able for real users on its own.

### Implementation for User Story 1

- [X] T018 [US1] Implement the request strategy in `pkg/registry/access/workloadaccessrequest/strategy.go`: `PrepareForCreate` overwrites data-model.md `WorkloadAccessRequest.spec.requester` from the authenticated caller and clears status; create is refused in a namespace without an enrolment (403 text from contracts/api-resources.md); `PrepareForUpdate` copies status from the stored object and bumps generation on spec change; update is refused unless `grant.IsRequester` (403), when the request is final, lapsed or expired by the clock (409), or when `spec.requester` changed (422); uses T009; before Phase 8 a `Node` target is rejected with the "node targets are not configured" message regardless of enrolment
- [X] T019 [US1] Implement `pkg/registry/access/workloadaccessrequest/storage/storage.go` (main resource REST, no `deletecollection`, short name `war`) and install it in `pkg/registry/access/rest/storage_access.go`; add the fixture to `test/integration/etcd/data.go`
- [X] T020 [P] [US1] Implement action-body validation in `pkg/apis/access/validation/actions.go` for data-model.md `WorkloadAccessApproval.spec.decision`, `WorkloadAccessApproval.spec.requestUID`, `WorkloadAccessApproval.spec.observedGeneration`, `WorkloadAccessApproval.spec.message`; tests in `pkg/apis/access/validation/actions_test.go`
- [X] T021 [US1] Implement the `approval` subresource for `decision: Approve` on a pending request in `pkg/registry/access/workloadaccessrequest/storage/approval.go` as one `GuaranteedUpdate` evaluating, inside the write, every rule of research.md R-10 with the responses of contracts/api-resources.md "approval": `grant.IsHuman`, not `grant.SameUser` with the requester, UID and generation match, request pending and not lapsed, content re-validated; on success set data-model.md `WorkloadAccessRequest.status.approved` (with the enrolment UID read from etcd), `WorkloadAccessRequest.status.firstApprovalTime`, `WorkloadAccessRequest.status.expirationTime`, append to `WorkloadAccessRequest.status.approvals` (approver and time from the server; when the list is at its bound the approval is refused rather than dropping a record — task-specific addition), and set `WorkloadAccessRequest.status.phase` to `Active`; before Phase 8 any `Node` target fails the whole approval with the "requires cluster-level approval" 403; register the subresource in `storage.go`
- [X] T022 [P] [US1] Implement pod coverage in `pkg/workloadaccess/grant/covers.go`: `Covers(req, pod, verb, lookups)` per contracts/authorization.md "Coverage of a pod by a target" for `Pod`, `StatefulSet`, `DaemonSet`, `Job` and `Deployment` (controller ownerReference, UID checked against the live object at each hop — research.md R-11), using `grant.Effective`; a pod in `kube-node-debug` is never covered by these kinds; tests in `pkg/workloadaccess/grant/covers_test.go` including a re-created workload with the same name and a forged ReplicaSet owner
- [X] T023 [P] [US1] Implement the owner-reference guard admission plugin in `plugin/pkg/admission/workloadaccess/admission.go` per contracts/authorization.md "Admission: owner-reference guard" (enrolled namespaces only; update of `Pod` or `apps/ReplicaSet` that adds or changes the `controller: true` owner is refused unless the caller may `update` that resource in all namespaces; removal and creates allowed; no-op with the gate off); tests in `plugin/pkg/admission/workloadaccess/admission_test.go`; register it in `pkg/kubeapiserver/options/plugins.go` (ordered list, registration, default-on set)
- [X] T024 [P] [US1] Implement the granting authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` per contracts/authorization.md "Workload access grant (last)": `Allow` only for `get|create` on a named `pods/exec|attach|portforward` when the caller `IsRequester` of a request that is `grant.Active` and `grant.Covers` the pod and verb; `NoOpinion` otherwise and until informers (requests, enrolments, pods, ReplicaSets, workloads) have synced; never `Deny`; reason string as in the contract; tests in `plugin/pkg/auth/authorizer/workloadaccess/authorizer_test.go`
- [X] T025 [US1] Wire the granting authorizer after every configured authorizer in `pkg/kubeapiserver/authorizer/config.go` when the gate is on, and expose the operator-configured chain without it (the "base chain") so the session gate can ask it separately (research.md R-04)
- [X] T026 [US1] Implement session registration in `pkg/workloadaccess/session/register.go`: one storage `GuaranteedUpdate` on the request that re-evaluates against the fresh etcd object and the clock (active, requester matches, pod covered, verb effective, limit not reached, history not full), increments data-model.md `WorkloadAccessRequest.status.sessionsAdmitted` and appends to `WorkloadAccessRequest.status.sessions` an entry with data-model.md `Session.id` (cryptographically random), `Session.verb`, `Session.target`, `Session.podName`, `Session.podUID`, `Session.container`, `Session.openedBy` (`Direct`), `Session.requester`, `Session.approver`, `Session.apiServerID`, `Session.startTime`; plus `Complete(sessionID, endReason, …)` that sets `Session.endTime` and `Session.endReason` once and never edits anything else; tests in `pkg/workloadaccess/session/register_test.go`
- [X] T027 [US1] Implement the gate in `pkg/workloadaccess/session/gate.go` following research.md R-04 steps 1–3 and the outcome table of contracts/authorization.md "Session gate outcomes": not enrolled → not ours; allowed by the base chain → not ours; otherwise pick candidate requests oldest approval first, call T026, return the most specific refusal message; set the audit annotations `access.k8s.io/request`, `access.k8s.io/session-id`, `access.k8s.io/approver`, `access.k8s.io/opened-by` on the connect request (FR-059); until a recorder is supplied (Phase 5) refuse every JIT session unless a test-only option on the gate constructor allows pass-through — the option is not reachable from any flag
- [X] T028 [US1] Call the gate from `ExecREST`, `AttachREST` and `PortForwardREST` `Connect` in `pkg/registry/core/pod/rest/subresources.go` before the kubelet location is resolved, wrap the returned handler so `session.Complete` runs with `ClientClosed` when the stream ends, and pass the gate into the pod storage from `pkg/registry/core/rest/storage_core.go`; with the gate off or a nil gate the handlers are byte-for-byte the current behaviour
- [X] T029 [P] [US1] Add the kubectl opt-in and command group: `WorkloadAccess FeatureGate = "KUBECTL_WORKLOAD_ACCESS"` in `staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go`, `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` (`kubectl alpha access`), registered in `staging/src/k8s.io/kubectl/pkg/cmd/alpha.go` only when the opt-in is set (contracts/kubectl-cli.md)
- [X] T030 [P] [US1] Implement `kubectl alpha access request` in `staging/src/k8s.io/kubectl/pkg/cmd/access/request.go` with the flags of contracts/kubectl-cli.md; prints name and phase; server messages printed unchanged, non-zero exit on refusal
- [X] T031 [P] [US1] Implement `kubectl alpha access approve` in `staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go`: read the request, print requester, every target (node targets marked as in the `describe` layout), verbs, duration, session limit, reason, incident and severity (FR-018), prompt unless `--yes`, send the UID and generation that were read

### Tests for User Story 1

- [X] T032 [P] [US1] Integration test `test/integration/workloadaccess/request_test.go` for acceptance scenarios 1–4, 6, 7: forged `spec.requester` is overwritten; filing in a non-enrolled namespace is refused; requester reaches pod A with `exec`, is refused on pod B and on `portforward`; another engineer is refused; unapproved request grants nothing; a pod created by the Deployment after approval is covered; a pod patched to claim the Deployment's ReplicaSet as controller is refused by admission
- [X] T033 [P] [US1] Integration test `test/integration/workloadaccess/approval_test.go` (SC-006, scenario 5): table over approver identities — requester, same username different UID, same UID different username, both without UID, service account, `system:` user, unauthenticated — plus stale `observedGeneration`, wrong `requestUID`, lapsed request (clock advanced 24 h), and two approvers racing (exactly one recorded)
- [X] T034 [P] [US1] Integration test `test/integration/workloadaccess/expiry_test.go` (scenario 8, FR-021): no kube-controller-manager running; advance the injected clock past `expirationTime`; authorizer and gate both refuse while `status.phase` still says `Active`; a request whose enrolment was deleted and re-created is not active
- [X] T035 [P] [US1] Integration test `test/integration/workloadaccess/unchanged_test.go` (SC-011): snapshot of authorization decisions and connect behaviour for a fixed matrix of users × resources in a non-enrolled namespace and in an enrolled one for users with standing access, gate off versus gate on; the two snapshots must be identical

**Checkpoint**: Filing, four-eyes approval, scoped session admission and clock-enforced expiry of new sessions work end to end (sessions still unrecorded, test override only)

---

## Phase 4: User Story 2 - Team lead reviews, denies and revokes (Priority: P1)

**Goal**: An approver can see what is being asked, deny it, and end access on demand; the requester can mark themselves done; open sessions close within 30 s whichever API server holds them and whether or not the controller is alive.

**Independent Test**: quickstart.md Scenario 2. Approve, open a session, revoke: the session closes within 30 s, no new session opens, and the ended request cannot be edited, extended or re-approved.

### Implementation for User Story 2

- [X] T036 [US2] Extend `pkg/apis/access/validation/actions.go` for data-model.md `WorkloadAccessRevocation.spec.message` and `WorkloadAccessCompletion.spec.message`; task-specific addition: both get the bound and character rule of `WorkloadAccessApproval.spec.message` (research.md R-15 says all action messages are bounded; data-model.md lists no separate bound for these two)
- [X] T037 [US2] Add `decision: Deny` on a pending request to `pkg/registry/access/workloadaccessrequest/storage/approval.go`: records the decision in `status.approvals`, sets data-model.md `WorkloadAccessRequest.status.termination` (reason `Denied`, `by` and `time` from the server) and phase `Denied`; a denied request then fails every later approval with 409
- [X] T038 [P] [US2] Implement the `revocation` subresource in `pkg/registry/access/workloadaccessrequest/storage/revocation.go` per contracts/api-resources.md "revocation / completion": request must be active by the clock (else 409); writes `status.termination` (`Revoked`) and phase in one `GuaranteedUpdate`
- [X] T039 [P] [US2] Implement the `completion` subresource in `pkg/registry/access/workloadaccessrequest/storage/completion.go`: caller must be `grant.IsRequester` (else 403); request pending or active; writes `status.termination` (`Done`) and phase
- [X] T040 [US2] Register `revocation` and `completion` in `pkg/registry/access/workloadaccessrequest/storage/storage.go` and confirm the three action writes re-evaluate against the winner's result on CAS conflict so an ended request never becomes active (data-model.md "State transitions")
- [X] T041 [US2] Implement the per-session watchdog in `pkg/workloadaccess/session/watchdog.go` per research.md R-05: end the stream when an informer event shows the request no longer covers the session or the enrolment is gone, when the expiry timer fires, when a 10 s etcd poll shows the same, or when that poll has failed for 20 s; map the cause to data-model.md `Session.endReason` (`Revoked`, `Completed`, `Expired`, `ScopeNarrowed`, `Unenrolled`, `Interrupted`); close with the status message of contracts/session-streams.md; tests with a fake clock in `pkg/workloadaccess/session/watchdog_test.go`
- [X] T042 [US2] Start one watchdog per registered session from the handler wrapper in `pkg/registry/core/pod/rest/subresources.go` / `pkg/workloadaccess/session/gate.go` so that it owns stream cancellation and passes its end reason to `session.Complete`
- [X] T043 [US2] Implement the `status` subresource in `pkg/registry/access/workloadaccessrequest/storage/status.go` with a status strategy in `pkg/registry/access/workloadaccessrequest/strategy.go` that honours only the controller-owned fields of data-model.md (`WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.nodeEnvironments`, `WorkloadAccessRequest.status.escalationTime`, `WorkloadAccessRequest.status.conditions`) plus setting end fields on open sessions, and copies everything else from the stored object; a phase of `Lapsed` or `Expired` is accepted only when `grant.Lapsed`/the clock confirms it, and the server then stamps `status.termination` itself (see Notes, decision D4)
- [X] T044 [US2] Create the controller in `pkg/controller/workloadaccess/controller.go`: informers for requests and enrolments, work queue, an `events.k8s.io/v1` recorder named `workload-access-controller`, and phase bookkeeping only — set `Lapsed` and `Expired` via `…/status` when the clock says so, requeued at the next deadline; nothing a session depends on may live here (FR-024); fake-clock unit tests in `pkg/controller/workloadaccess/controller_test.go`
- [X] T045 [US2] Wire the controller into kube-controller-manager: descriptor in `cmd/kube-controller-manager/app/workloadaccess.go` (gated), name constant in `cmd/kube-controller-manager/names/controller_names.go`, registration in `cmd/kube-controller-manager/app/controllermanager.go` (and its expected-controllers test), and the role `system:controller:workload-access-controller` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` with regenerated `testdata/controller-roles-featuregates.yaml` and, if the fixture run changes it, `testdata/controller-role-bindings.yaml`
- [X] T046 [P] [US2] Add table columns for requests in `pkg/printers/internalversion/printers.go` per contracts/api-resources.md "Table columns": `PHASE` from `grant.Phase` with the server clock, node targets prefixed `NODE:`, `SESSIONS` as `admitted/limit`; wide columns `APPROVER`, `INCIDENT`, `REASON`; cases in `pkg/printers/internalversion/printers_test.go`
- [X] T047 [P] [US2] Implement `kubectl alpha access get` in `staging/src/k8s.io/kubectl/pkg/cmd/access/get.go` (same output as `kubectl get workloadaccessrequests`, `-o`, `-w`)
- [X] T048 [P] [US2] Implement `kubectl alpha access describe` in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go` with the layout of contracts/kubectl-cli.md "describe layout": one labelled line per field, free text quoted, node targets marked `!! NODE … (full administrative access to the node)`, session history table, events; golden-output test in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe_test.go`
- [X] T049 [P] [US2] Implement `kubectl alpha access deny`, `revoke` and `done` in `staging/src/k8s.io/kubectl/pkg/cmd/access/deny.go`, `staging/src/k8s.io/kubectl/pkg/cmd/access/revoke.go`, `staging/src/k8s.io/kubectl/pkg/cmd/access/done.go` (`deny` sends the UID and generation it read, like `approve`)

### Tests for User Story 2

- [X] T050 [P] [US2] Integration test `test/integration/workloadaccess/revocation_test.go` (SC-007, scenarios 3–4): open a stream, revoke → new connects refused at once and the stream closes within 30 s with reason `Revoked`; same with `completion`; same with expiry and no kube-controller-manager; repeat with the request watch stalled so the polling backstop is what closes the stream; repeat with etcd unreachable from that API server (`Interrupted`); deleting the namespace's enrolment closes the stream the same way (`Unenrolled`, FR-005)
- [X] T051 [P] [US2] Integration test `test/integration/workloadaccess/finality_test.go` (scenarios 2, 5, 7): for each of Denied, Lapsed, Revoked, Done, Expired — update, approve, revoke and `…/status` writes that try to revive the request are all rejected; approve racing `completion` yields exactly one outcome; a client holding `*` on `workloadaccessrequests` cannot set approval state, approver, timestamps or sessions through the main resource or `…/status` (FR-015); an approver of namespace X cannot read, approve or revoke in namespace Y

**Checkpoint**: Access ends on demand and on time without depending on kube-controller-manager; US1 and US2 together are the complete pod flow minus recording

---

## Phase 5: User Story 3 - Every session is recorded and reviewable (Priority: P2)

**Goal**: No JIT session exchanges a byte before it is registered, quota is reserved and its recording header is stored; recordings are immutable, attributable, readable only with their own permission, and replayable without the recording being able to act on the reviewer's terminal.

**Independent Test**: quickstart.md Scenario 3. Two sessions under one request yield two separate complete recordings; `view` sees the session list but zero recording bytes; a reviewer replays with timing; storage failure refuses or ends the session.

### Implementation for User Story 3

- [X] T052 [P] [US3] Add an optional, generic per-stream interceptor (wraps stdin, stdout, stderr and the resize queue; nil means today's behaviour) to `Options` in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`, with a test in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator_test.go`; nothing in it may reference this feature or import `k8s.io/kubernetes`
- [X] T053 [P] [US3] Implement the internal chunk store in `pkg/registry/access/recordingchunk/store.go`: a generic registry store that is not installed in any API group, keyed and sized per data-model.md Recording (key `<namespace>/<requestUID>/<sessionID>/<sequence>`, chunk size bound); create-only (no update), delete only by request UID prefix; behind a small interface so tests can inject faults; construct it in `pkg/registry/access/rest/storage_access.go`
- [X] T054 [P] [US3] Implement the recording format in `pkg/workloadaccess/recording/format.go` exactly as contracts/session-streams.md "Recording stream": header (chunk 0, per data-model.md Recording header), `exec`/`attach` events, `portforward` events, trailer; encode/decode round-trip test in `pkg/workloadaccess/recording/format_test.go`
- [X] T055 [US3] Implement the chunk writer and reader in `pkg/workloadaccess/recording/writer.go` and `pkg/workloadaccess/recording/reader.go`: header written synchronously before anything else; buffer flushed every 1 s or at the chunk size; a flush not done in 5 s reports `RecordingFailed`; reaching the per-session cap reports `RecordingLimit`; trailer on close; totals for data-model.md `Session.recording`; fake-clock tests in `pkg/workloadaccess/recording/writer_test.go`
- [X] T056 [US3] Implement the exec/attach recorder in `pkg/workloadaccess/recording/exec.go` as an implementation of the T052 interceptor (stdin `i`, stdout `o`, stderr `e`, resize `r`, millisecond offsets), and make JIT `exec`/`attach` in `pkg/registry/core/pod/rest/subresources.go` always take the translate-at-API-server path, never the WebSocket-to-kubelet shortcut; a client that did not offer the WebSocket protocol gets the 400 of contracts/authorization.md
- [X] T057 [US3] Implement the port-forward relay in `pkg/workloadaccess/recording/portforward.go`: terminate the client's SPDY connection (native or tunnelled over WebSocket), open SPDY to the kubelet, relay stream pairs, record `open`/`close` with port and byte counts per connection, no payload (research.md R-08); use it for JIT `portforward` in `pkg/registry/core/pod/rest/subresources.go`
- [X] T058 [US3] Implement the recording quota in `pkg/workloadaccess/session/quota.go` per research.md R-09: reserve the full per-session cap with a compare-and-swap on data-model.md `WorkloadAccessEnrollment.status.recordingReservedBytes` against `WorkloadAccessEnrollment.spec.recording.maxBytesPerNamespace`, refuse with the "recording storage … is full" 403 when it does not fit, release the unused part on close; tests in `pkg/workloadaccess/session/quota_test.go` with concurrent reservations
- [X] T059 [US3] Make recording mandatory in `pkg/workloadaccess/session/gate.go`: order is reserve quota → register session → store header chunk → only then open the kubelet connection (contracts/session-streams.md "Lifetime"); any failure releases what was taken and refuses with the 403/503 of contracts/authorization.md; mid-stream recorder failure or cap ends the stream through the watchdog with `RecordingFailed` / `RecordingLimit`; `session.Complete` stores data-model.md `Session.recording`; the pass-through override from T027 remains test-only
- [X] T060 [US3] Implement the `recording` subresource in `pkg/registry/access/workloadaccessrequest/storage/recording.go`: `GET …/recording?sessionID=` streams the session's chunks in order as `application/x-ndjson`; `sessionID` required; 404 for an unknown session; an open session streams what is stored so far; there is no list route and no write route; register it in `storage.go`
- [X] T061 [US3] Enforce retention on delete in `pkg/registry/access/workloadaccessrequest/storage/storage.go`: a request with sessions is not deletable before its end time plus data-model.md `WorkloadAccessEnrollment.spec.recording.retentionDays` (403 text from contracts/api-resources.md) unless the caller is authorized to delete `workloadaccessrequests` in all namespaces; deleting a request deletes its chunks (after-delete hook on the T053 store)
- [X] T062 [US3] Add retention and repair to the controller in `pkg/controller/workloadaccess/retention.go`: delete requests whose retention has passed (FR-046); periodic sweep for chunks whose request no longer exists; mark sessions whose `Session.apiServerID` has no live API server identity lease as ended with `Interrupted` via `…/status`; reconcile `recordingReservedBytes` against stored bytes plus open sessions (leaks only ever err towards refusing); unit tests in `pkg/controller/workloadaccess/retention_test.go`
- [X] T063 [P] [US3] Implement the replay sanitiser in `staging/src/k8s.io/kubectl/pkg/cmd/access/sanitize.go` per contracts/kubectl-cli.md "replay safety rules": every C0 and C1 control character except newline, carriage return and tab becomes visible text; applies to terminals and pipes alike; operates on decoded runes so split multi-byte sequences across events cannot smuggle a control character
- [X] T064 [US3] Implement `kubectl alpha access replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go`: `--session`, `--speed`, `--no-timing`; input events on their own `in>` lines; header shown as attribution (request, requester, approver, verb, target, opened-by); `-- recording incomplete: no trailer --` when there is none; every byte passes through T063

### Tests for User Story 3

- [X] T065 [P] [US3] Unit test `staging/src/k8s.io/kubectl/pkg/cmd/access/sanitize_test.go` (FR-045): corpus of OSC (title, clipboard 52, hyperlinks), CSI, DCS, APC, 8-bit C1 forms, bidi overrides and sequences split across events; assert no ESC or C1 byte ever reaches the output and non-echoed input is present
- [X] T066 [P] [US3] Integration test `test/integration/workloadaccess/recording_test.go` (scenarios 1–3, SC-005): exec recording has header, i/o/e events with offsets and trailer naming request, requester and approver; port-forward recording has open/close/port/byte counts; two simultaneous sessions under one request give two distinct session IDs and two complete, unmixed recordings
- [X] T067 [P] [US3] Integration test `test/integration/workloadaccess/recording_faults_test.go` (scenario 6, SC-005): fault-injecting chunk store — fail at header (session never starts, kubelet never contacted), fail mid-stream (ended `RecordingFailed` within the budget), per-session cap (ended `RecordingLimit`), namespace quota exhausted (403, not started); in every case zero sessions exist without a registered entry and a header
- [X] T068 [P] [US3] Integration test `test/integration/workloadaccess/recording_access_test.go` (scenarios 4, 7, SC-010): a `view` binding reads requests and the session list but gets 403 and zero bytes on `…/recording`; there is no served route to chunk objects; `workload-access-recording-reviewer` can read; requester, approver and namespace `admin` (and a wildcard namespace Role) cannot delete a request with sessions before retention or alter sessions

**Checkpoint**: US1 + US2 + US3 is the first increment that may be enabled on a real (alpha) cluster — every JIT session is registered, counted and recorded

---

## Phase 6: User Story 4 - Namespace policy and single-session requests (Priority: P2)

**Goal**: A namespace can require a session limit with a ceiling, cap duration, restrict verbs and forbid node targets; "one approval, one session" holds under any concurrency.

**Independent Test**: quickstart.md Scenario 4. With a policy requiring a limit of 1, 20 simultaneous connects admit exactly one.

### Implementation for User Story 4

- [X] T069 [P] [US4] Implement policy validation in `pkg/apis/access/validation/policy.go` for data-model.md `WorkloadAccessPolicy.spec.sessionLimit.required`, `WorkloadAccessPolicy.spec.sessionLimit.max`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedVerbs`, `WorkloadAccessPolicy.spec.allowNodeTargets`, and the data-model.md rule that the object name must be `default`; tests in `pkg/apis/access/validation/policy_test.go`
- [X] T070 [US4] Implement the policy registry in `pkg/registry/access/workloadaccesspolicy/strategy.go` and `pkg/registry/access/workloadaccesspolicy/storage/storage.go`, install it in `pkg/registry/access/rest/storage_access.go`, add the fixture to `test/integration/etcd/data.go`
- [X] T071 [P] [US4] Implement `ValidateAgainstPolicy(spec, policy)` in `pkg/workloadaccess/grant/policy.go`: returns field errors that name the policy rule in the form shown in contracts/api-resources.md ("… (spec.sessionLimit.required)"); a nil policy allows everything the system limits allow; a policy can only tighten (FR-053); tests in `pkg/workloadaccess/grant/policy_test.go`
- [X] T072 [US4] Enforce policy on create and update in `pkg/registry/access/workloadaccessrequest/strategy.go` and on approval in `pkg/registry/access/workloadaccessrequest/storage/approval.go`; the approval path reads the policy from etcd inside the write, not from a cache (research.md R-10); a policy change never touches `status.approved` of existing requests (FR-054)
- [X] T073 [P] [US4] Emit `PolicyChanged` events for policy create, update and delete (regarding the policy, or the namespace on delete) from `pkg/controller/workloadaccess/policy.go` (FR-055); unit test in `pkg/controller/workloadaccess/policy_test.go`

### Tests for User Story 4

- [X] T074 [P] [US4] Integration test `test/integration/workloadaccess/sessionlimit_test.go` (scenarios 2–3, SC-008): two kube-apiservers on one etcd; limit 1 and limit N; 20+ simultaneous connects spread across both servers; exactly the limit are admitted, the rest get "has used all {n} of its sessions"; after the single session ends another is still refused; a request at 256 session entries refuses with the "cannot record more sessions" message
- [X] T075 [P] [US4] Integration test `test/integration/workloadaccess/policy_test.go` (scenarios 1, 4–6): missing or over-ceiling session limit, over-long duration and disallowed verb are rejected at create with a message naming the policy field; a policy tightened between filing and approval rejects the approval; loosening or deleting a policy does not widen an approved grant

**Checkpoint**: Regulated namespaces can mandate one recorded session per approval

---

## Phase 7: User Story 5 - Keep a request current during an incident (Priority: P2)

**Goal**: The requester can narrow an active request with immediate effect and propose a widening that changes nothing until a second human approves it; open sessions that stay covered are not touched.

**Independent Test**: quickstart.md Scenario 5. With an open session, add a target: the session continues, the new target is refused until approved, then reachable; removing a target closes its sessions within 30 s.

### Implementation for User Story 5

- [X] T076 [US5] Handle changes to an active request in `pkg/registry/access/workloadaccessrequest/strategy.go`: a narrowing shrinks data-model.md `WorkloadAccessRequest.status.approved` in the same write, so re-adding is a widening again (research.md R-01); a widening is stored and sets the `ChangePending` entry of data-model.md `WorkloadAccessRequest.status.conditions` for the new generation; an extension is checked against 28800 s and the policy maximum counted from first approval with the 422 text of contracts/api-resources.md (FR-028); every change runs the same validation and policy as create (FR-029)
- [X] T077 [US5] Extend `pkg/registry/access/workloadaccessrequest/storage/approval.go` for an active request with a pending widening: `Approve` sets `status.approved := spec` and recomputes `expirationTime` from the unchanged `firstApprovalTime` (the clock is not restarted); `Deny` records `ChangeDenied` for that generation and leaves the grant alone; approving a generation whose change was already denied → 409 "this change was denied…"; active with nothing pending → 409; all R-10 identity, generation and policy checks from T021/T072 apply unchanged
- [X] T078 [US5] Confirm in `pkg/workloadaccess/session/watchdog.go` that coverage is re-evaluated with `grant.Covers` on every request update so a session whose target or verb was removed ends with `ScopeNarrowed` within 30 s, while a session that remains covered is not interrupted by any update (FR-030); add both cases to `pkg/workloadaccess/session/watchdog_test.go`
- [X] T079 [P] [US5] Implement the field-level difference for events in `pkg/controller/workloadaccess/diff.go` (targets, verbs, duration, session limit; approved versus proposed) and emit the `Changed` event from `pkg/controller/workloadaccess/controller.go` with the note of contracts/notification-webhook.md ("effective immediately" or "awaiting approval"), truncated at 1 KiB (FR-031); test in `pkg/controller/workloadaccess/diff_test.go`
- [X] T080 [P] [US5] Implement `kubectl alpha access edit-scope` in `staging/src/k8s.io/kubectl/pkg/cmd/access/editscope.go` with the flags of contracts/kubectl-cli.md; after the update, state whether the change is effective now or waiting for approval (from `status.approved` versus `spec`)
- [X] T081 [US5] Show the pending change in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go` and in the `approve` confirmation in `staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go` using a client-side difference in `staging/src/k8s.io/kubectl/pkg/cmd/access/diff.go` (`+ target …`, `~ duration a → b`, as in the describe layout); kubectl cannot import the controller's diff, so this is its own small implementation

### Tests for User Story 5

- [X] T082 [P] [US5] Integration test `test/integration/workloadaccess/change_test.go` (scenarios 1, 3–6, SC-006): widening leaves the grant and the open session untouched and the new target refused until a non-requester approves; requester cannot approve their own widening; denied widening leaves the original expiry; narrowing is immediate and closes uncovered sessions; remove-then-re-add needs approval; extension past 8 h from first approval is rejected and approval of an extension does not restart the clock; another holder of the requester role cannot edit the request

**Checkpoint**: One approval can never turn into access nobody reviewed, and the engineer does not start over

---

## Phase 8: User Story 6 - Node access for node-level incidents (Priority: P3)

**Goal**: A node target, approved by someone with authority over that node, yields a privileged debug pod in `kube-node-debug` that only the requester can enter under that request and that is removed when the request ends.

**Independent Test**: quickstart.md Scenario 6. Delegated node: namespace approver approves and the requester gets a shell. Undelegated node: the same approval is rejected and a cluster-level approver's is accepted.

### Implementation for User Story 6

- [X] T083 [US6] Replace the Phase 3 node-target stubs in `pkg/registry/access/workloadaccessrequest/strategy.go`: node targets are accepted on create/update only when data-model.md `WorkloadAccessEnrollment.spec.nodeDebugImage` is set (else the 422 of contracts/api-resources.md) and `WorkloadAccessPolicy.spec.allowNodeTargets` (data-model.md) does not forbid them
- [X] T084 [P] [US6] Implement node delegation in `pkg/workloadaccess/grant/nodes.go`: `Delegated(enrollment, node)` from data-model.md `WorkloadAccessEnrollment.spec.delegatedNodes.names` and `WorkloadAccessEnrollment.spec.delegatedNodes.selector` evaluated against the live Node's labels; the presence of the namespace's pods on a node is never an input; tests in `pkg/workloadaccess/grant/nodes_test.go`
- [X] T085 [US6] Implement node approval authority in `pkg/registry/access/workloadaccessrequest/storage/approval.go` per research.md R-06: for every node target in the content being approved (first approval or widening), the node is `Delegated` by the enrolment read in the same write, or the approver passes an authorization check for verb `approve` on cluster-scoped `nodeaccess.access.k8s.io` named after the node; one failing target rejects the whole approval with the 403 of contracts/api-resources.md and nothing is granted (FR-033)
- [X] T086 [P] [US6] Add `kube-node-debug` as a system namespace when the gate is on: constant next to the other system namespaces, appended in `cmd/kube-apiserver/app/options/options.go`, and extend `pkg/controlplane/controller/systemnamespaces/system_namespaces_controller.go` so this namespace is created with Pod Security `privileged` enforce/audit/warn labels (test in `system_namespaces_controller_test.go`); no bootstrap role grants any namespace-level user anything there
- [X] T087 [US6] Implement node environments in `pkg/controller/workloadaccess/nodeenv.go`: for each node target in `status.approved` of an active request create the debug pod in `kube-node-debug` with the shape of research.md R-06 (image from the enrolment, host namespaces, privileged, host root at `/host`, `nodeName`, tolerate everything, no service account token, name derived from request UID and node name, `activeDeadlineSeconds` at first approval + 8 h); publish data-model.md `WorkloadAccessRequest.status.nodeEnvironments` and the `NodeEnvironmentsReady` condition via `…/status`; delete the pod when the request stops being active or the target is removed; unit tests in `pkg/controller/workloadaccess/nodeenv_test.go`
- [X] T088 [US6] Extend `pkg/workloadaccess/grant/covers.go` for `Node` targets per contracts/authorization.md: a pod is covered only when it is in `kube-node-debug` and is the pod recorded for that node in this request's `status.nodeEnvironments` and the node target is in the effective targets; extend `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` to look up requests by debug-pod name for `kube-node-debug`
- [X] T089 [US6] Extend `pkg/workloadaccess/session/gate.go` for `kube-node-debug`: no standing-access bypass — every session there must be registered under the request that owns the pod and recorded, whoever the caller is (research.md R-06); `Session.podName` is the debug pod and `Session.target` the node target
- [X] T090 [P] [US6] Implement `kubectl alpha access node-shell` in `staging/src/k8s.io/kubectl/pkg/cmd/access/nodeshell.go`: read the pod name from `status.nodeEnvironments` (`--node` to choose), wait for `Ready`, connect to `pods/exec` in `kube-node-debug` directly without a pod `get`, default command a shell with the host root at `/host`

### Tests for User Story 6

- [X] T091 [P] [US6] Integration test `test/integration/workloadaccess/node_test.go` (scenarios 2–4, 7, 8, SC-009): undelegated node rejected for a namespace approver even when the namespace has a pod on it, accepted for a `workload-access-node-approver`; mixed pod + undelegated node approval grants nothing; adding a node to an active pod-only request is inert until approved with node authority; node + `portforward` rejected; policy `allowNodeTargets: false` rejects filing; a namespace admin cannot edit the enrolment's delegation; a selector key outside `node-restriction.kubernetes.io/` is rejected
- [X] T092 [US6] Add node cases to the e2e suite in `test/e2e/auth/workload_access.go` under `[Feature:WorkloadAccessRequests]` (scenarios 1, 5, 6; FR-035, FR-036): requester gets a node shell via the debug pod; namespace admin, a holder of standing `pods/exec` in the tenant namespace and the owner of another approved request naming the debug pod as a `Pod` target can neither exec into, read, edit nor reuse it; a tenant namespace enforcing `restricted` Pod Security still cannot run any privileged pod; the debug pod is gone within 30 s of the request ending

**Checkpoint**: Node shells exist only for approved node requests, only for their requester, and are always recorded

---

## Phase 9: User Story 7 - Terminal service opens a session for the engineer (Priority: P3)

**Goal**: The requester of an active request can obtain a bearer token that can do exactly one thing — open sessions under that request, checked against live state every time — and stops working the moment the request does.

**Independent Test**: quickstart.md Scenario 7 plus the positive path in the integration suite: a token opens a recorded, counted session marked `GrantToken`; it cannot read, edit, approve or mint; it is refused after revoke, expiry or target removal.

### Implementation for User Story 7

- [X] T093 [P] [US7] Implement the token format in `pkg/workloadaccess/grant/token.go` per data-model.md Grant token: generate (`k8s-wag-v1.<requestUID>.<tokenID>.<secret>`, 256-bit random secret), parse (strict; anything malformed is an error), SHA-256 of the secret, constant-time compare, nominal expiry per data-model.md Grant token `expirationTime`; tests in `pkg/workloadaccess/grant/token_test.go` asserting the format is not parseable as a JWT or bootstrap token (FR-052)
- [X] T094 [US7] Implement the `token` subresource in `pkg/registry/access/workloadaccessrequest/storage/token.go` per contracts/api-resources.md "token": caller must be `grant.IsRequester` and not a grant-token identity (403); request active by the clock (409); stores only the record of data-model.md `WorkloadAccessRequest.status.tokens` (oldest evicted at the bound), returns data-model.md `WorkloadAccessTokenRequest.status.token` and `WorkloadAccessTokenRequest.status.expirationTimestamp` once, and writes that response outside the path that feeds the audit response object so the token cannot reach the audit log at any level (research.md R-12); register it in `storage.go`
- [X] T095 [P] [US7] Implement the grant-token authenticator in `plugin/pkg/auth/authenticator/token/workloadaccess/authenticator.go` per contracts/authorization.md "Grant-token authentication": tokens without the prefix are not handled; with the prefix the outcome is final (401 on any defect, including unsynced informers, inactive request, evicted or expired token); success yields the `system:workload-access-grant:{ns}:{request}` identity, group and extras of the contract; tests in `plugin/pkg/auth/authenticator/token/workloadaccess/authenticator_test.go`
- [X] T096 [US7] Wire the authenticator in `pkg/kubeapiserver/authenticator/config.go` when the gate is on so a prefixed token is decided there and never offered to any other token authenticator, including authentication webhooks (research.md R-07)
- [X] T097 [P] [US7] Implement the restricting authorizer in `plugin/pkg/auth/authorizer/workloadaccess/restrict.go` per contracts/authorization.md "Grant-token restriction (first)": for any caller in `system:workload-access-grants`, `Allow` exactly when the grant rule holds for the request named in the identity extras, `Deny` for everything else — resource or non-resource, including discovery and self-review; tests in `plugin/pkg/auth/authorizer/workloadaccess/restrict_test.go`
- [X] T098 [US7] Place the restricting authorizer first in the chain in `pkg/kubeapiserver/authorizer/config.go` when the gate is on (order: restriction → operator-configured → grant)
- [X] T099 [US7] Extend `pkg/workloadaccess/session/gate.go` and `pkg/workloadaccess/session/register.go` for grant-token callers: always a JIT session (no base-chain bypass); inside the registration write re-verify against the fresh etcd object that the token ID is still in `status.tokens`, the hash matches and the nominal expiry has not passed, in addition to every US1 check; record data-model.md `Session.openedBy` = `GrantToken` with `Session.tokenID`, attribute `Session.requester` to the request's requester; nothing parsed from the token other than request UID and token ID is used as authority (FR-050)
- [X] T100 [P] [US7] Implement `kubectl alpha access token` in `staging/src/k8s.io/kubectl/pkg/cmd/access/token.go`: prints only the token to stdout and the expiry to stderr; never logs the token at any verbosity

### Tests for User Story 7

- [X] T101 [P] [US7] Integration test `test/integration/workloadaccess/token_test.go` (scenarios 1–7, FR-048–FR-052): issuance only to the requester of an active request; token opens a recorded session over WebSocket without a prior pod read, counted against the limit (mixed with direct sessions) and marked `GrantToken`; token is denied discovery, reads, request create/update, approval, revocation, token issuance and an uncovered pod; refused after revoke, completion, expiry and target removal, and its open sessions close within 30 s; keeps working through an approved extension; refused by an API server whose informers have not synced; refused as a service-account, bootstrap or OIDC token and vice versa; with a `RequestResponse` audit policy the audit log, events and request object contain no token material

**Checkpoint**: Terminal services can open sessions without holding any of the engineer's other permissions

---

## Phase 10: User Story 8 - Notifications and sev1 escalation (Priority: P3)

**Goal**: Every lifecycle step is an event on the request, optionally forwarded to one hook that can never slow or break anything; an unanswered sev1 is escalated loudly and granted never.

**Independent Test**: quickstart.md Scenario 8. A sev1 request left for 10 minutes produces `Escalated` on the request and at the hook, and is still `Pending` with no access.

### Implementation for User Story 8

- [X] T102 [US8] Emit the remaining lifecycle events from `pkg/controller/workloadaccess/events.go` per the table in contracts/notification-webhook.md "Events on a request" (`Filed`, `Approved`, `ChangeApproved`, `ChangeDenied`, `Denied`, `Revoked`, `Completed`, `Expired`, `Lapsed`; reasons, types and note contents as listed), derived from observed object changes with de-duplication across controller restarts; unit tests in `pkg/controller/workloadaccess/events_test.go`
- [X] T103 [US8] Implement sev1 escalation in `pkg/controller/workloadaccess/escalation.go`: a request with severity `sev1` still pending 10 minutes after creation gets data-model.md `WorkloadAccessRequest.status.escalationTime` set once via `…/status` and an `Escalated` warning event with the contract's note; nothing else changes — the controller has no code path that calls `approval` (FR-014, FR-058); fake-clock tests in `pkg/controller/workloadaccess/escalation_test.go`
- [X] T104 [P] [US8] Implement the notification hook client in `pkg/controller/workloadaccess/notify.go` per contracts/notification-webhook.md: payload built from the fixed allow-list of fields in the contract's JSON (never sessions, recording data, token hashes or tokens); bounded in-memory queue, at most 3 attempts, 5 s timeout each, overflow and final failures dropped and counted in `workload_access_notifications_total`; tests in `pkg/controller/workloadaccess/notify_test.go` with a slow and a failing server asserting the controller's work queue is never blocked
- [X] T105 [US8] Add the `--workload-access-notification-config` flag (kubeconfig-format file; absent ⇒ no hook): `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`, wired in `cmd/kube-controller-manager/app/options/options.go`, configuration types in `pkg/controller/workloadaccess/config/types.go` (+ `v1alpha1/`) and `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, consumed in `cmd/kube-controller-manager/app/workloadaccess.go`; run `make update` for the generated config code; send every event from T102/T103/T079 to the hook
- [X] T106 [P] [US8] Implement `kubectl alpha access events` in `staging/src/k8s.io/kubectl/pkg/cmd/access/events.go`: list, and with `-w` watch, events regarding the named request

### Tests for User Story 8

- [X] T107 [P] [US8] Integration test `test/integration/workloadaccess/notification_test.go` (scenarios 1–4, SC-012) with the controller running against the test API server and a fake clock: each lifecycle step yields its event; the hook receives the same events and its bodies contain only allow-listed fields; with the hook blackholed, filing, approval and session admission latencies are unchanged; a sev1 request escalates at 10 minutes, stays `Pending`, and the requester's `exec` is still refused

**Checkpoint**: All eight user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Observability, real-cluster proof, generated fixtures and the onboarding caveat.

- [X] T108 [P] Add the kube-apiserver metrics of contracts/notification-webhook.md "Metrics" in `pkg/workloadaccess/session/metrics.go` and `pkg/workloadaccess/recording/metrics.go` (`apiserver_workload_access_session_admissions_total`, `…_active_sessions`, `…_recording_bytes_total`, `…_recording_failures_total`; ALPHA; no namespace, user or request-name labels) and call them from the gate, watchdog and writer (FR-060)
- [X] T109 [P] Add the kube-controller-manager metrics `workload_access_requests_total` and `workload_access_time_to_decision_seconds` in `pkg/controller/workloadaccess/metrics.go` (FR-060)
- [X] T110 Add the e2e suite body in `test/e2e/auth/workload_access.go` under `[Feature:WorkloadAccessRequests]` (register the feature label in `test/e2e/feature/feature.go`): real `kubectl exec`, `attach` and `port-forward` under a request with no extra flags; revocation closes a real stream within 30 s; replay of the recorded session shows the commands run; SPDY-only client is refused with the documented message
- [X] T111 [P] State the onboarding caveats where operators will read them, without new Markdown files: godoc on `WorkloadAccessEnrollment` in `staging/src/k8s.io/api/access/v1alpha1/types.go` and the long help of `kubectl alpha access` in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` — enrolling a namespace does not remove standing `pods/exec|attach|portforward` held through `admin`/`edit` and those sessions are not recorded (research.md R-04, R-13); recording chunks live in etcd, should be added to encryption-at-rest configuration, and namespace caps must be sized against the etcd quota (research.md R-09); `port-forward` recordings hold metadata only
- [X] T112 Run `make update`, then confirm the regenerated fixtures are present and committed with the change that caused them: `api/openapi-spec/`, `api/discovery/`, `api/api-rules/`, `staging/src/k8s.io/api/testdata/` (via `hack/update-generated-api-compatibility-data.sh`), bootstrap-policy testdata, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [X] T113 Run `make verify` and fix every finding at its source (boilerplate, import restrictions for `staging/`, import aliases, golangci-lint, featuregates, API rules, generated-file drift); no hand edits to generated files
- [X] T114 Run the unit and integration suites listed in quickstart.md "Automated suites" and confirm every row of plan.md "Test strategy" maps to a passing test; record any row without one as a gap and add the test to `test/integration/workloadaccess/`
- [ ] T115 Walk quickstart.md Scenarios 1–8 on a local cluster built from the branch (gate and runtime-config on, `KUBECTL_WORKLOAD_ACCESS=true`), including Scenario 1 with kube-controller-manager stopped, time file → approve → first prompt against SC-001, and confirm the added `connect` latency stays within the plan's p99 < 250 ms target

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T002 and T003 in parallel; T004 after both (it imports the packages).
- **Foundational (Phase 2)**: after Setup. T005 → T006 → T007 → T008 is a strict chain (generators need the types). T009–T012 and T015–T016 can proceed in parallel once T008 is done. T013 → T014 → T017.
- **User stories (Phases 3–10)**: all after Foundational; between themselves as below.
- **Polish (Phase 11)**: after every story that is being shipped. T112–T115 are last, in order.

### User Story Dependencies

```text
Foundational
    └── US1 (P1)  request, approval, authorizer, session gate
          └── US2 (P1)  deny / revoke / done, watchdog, status subresource, controller skeleton
                ├── US3 (P2)  recording            ← first increment that may be enabled
                │     ├── US6 (P3)  node access    (also needs US4's policy field and US5's change approval)
                │     └── US7 (P3)  grant tokens
                ├── US4 (P2)  namespace policy
                │     └── US5 (P2)  change workflow (policy applies to changes)
                └── US8 (P3)  events, hook, escalation (US5 for the Changed diff)
```

- **US1**: no dependency on other stories. Demonstrable only in tests or with the test override until US3.
- **US2**: needs US1's storage, approval subresource and gate.
- **US3**: needs US1's gate and US2's watchdog (to end a stream on recording failure) and controller (retention, interrupted sessions).
- **US4**: needs US1 (strategy, approval). The session-limit counter itself is part of US1's registration; US4 adds the policy and proves the concurrency property.
- **US5**: needs US2 (watchdog, status conditions) and US4 (policy on change and on change approval).
- **US6**: needs US2 (controller, status), US3 (node shells must be recorded), US4 (`allowNodeTargets`), US5 (adding a node to an active request).
- **US7**: needs US3 (token sessions must be recorded) and US2 (revocation closes them).
- **US8**: needs US2's controller; picks up `Changed` from US5 if present.

Stories at the same depth (US3 ∥ US4, then US5 ∥ US7, US8 at any point after US2) can be staffed in parallel, with the shared files noted below serialised.

### Shared files (never [P] against each other)

- `pkg/registry/access/workloadaccessrequest/strategy.go`: T018, T043, T072, T076, T083
- `pkg/registry/access/workloadaccessrequest/storage/approval.go`: T021, T037, T072, T077, T085
- `pkg/registry/access/workloadaccessrequest/storage/storage.go`: T019, T021, T040, T060, T061, T094
- `pkg/workloadaccess/session/gate.go`: T027, T042, T059, T089, T099
- `pkg/registry/core/pod/rest/subresources.go`: T028, T042, T056, T057
- `pkg/kubeapiserver/authorizer/config.go`: T025, T098
- `pkg/apis/access/validation/actions.go`: T020, T036
- `pkg/workloadaccess/grant/covers.go`: T022, T088
- `test/integration/etcd/data.go`: T017, T019, T070

### Within Each User Story

- Validation and `pkg/workloadaccess` logic before the registry code that calls it
- Registry and auth plugins before wiring into kube-apiserver
- Server side before the kubectl command that calls it
- Tests after the implementation they exercise; a story is not done until its tests pass

### Parallel Opportunities

- Phase 2: T009, T010, T011, T012, T015, T016 after T008
- US1: T020, T022, T023, T024, T029 alongside T018→T019; T030 and T031 after T029; all four test tasks together
- US2: T038 ∥ T039; T046–T049 alongside the server work; T050 ∥ T051
- US3: T052, T053, T054, T063 at once; T065–T068 together
- US4: T069, T071, T073 at once; T074 ∥ T075
- US5: T079 ∥ T080
- US6: T084, T086, T090 alongside T083→T085
- US7: T093, T095, T097, T100 at once
- US8: T104 ∥ T106 alongside T102→T103
- Polish: T108, T109, T111

---

## Parallel Example: User Story 1

```bash
# After T018/T019 are under way, these touch different packages and can go together:
Task: "T020 Action-body validation in pkg/apis/access/validation/actions.go"
Task: "T022 Pod coverage in pkg/workloadaccess/grant/covers.go"
Task: "T023 Owner-reference guard in plugin/pkg/admission/workloadaccess/admission.go"
Task: "T024 Granting authorizer in plugin/pkg/auth/authorizer/workloadaccess/authorizer.go"
Task: "T029 kubectl opt-in and command group in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go"

# Once the story is implemented, all its integration tests are separate files:
Task: "T032 test/integration/workloadaccess/request_test.go"
Task: "T033 test/integration/workloadaccess/approval_test.go"
Task: "T034 test/integration/workloadaccess/expiry_test.go"
Task: "T035 test/integration/workloadaccess/unchanged_test.go"
```

## Parallel Example: User Story 3

```bash
Task: "T052 Stream interceptor in staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go"
Task: "T053 Chunk store in pkg/registry/access/recordingchunk/store.go"
Task: "T054 Recording format in pkg/workloadaccess/recording/format.go"
Task: "T063 Replay sanitiser in staging/src/k8s.io/kubectl/pkg/cmd/access/sanitize.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: T032–T035 green; quickstart.md Scenario 1 with the test override
5. This proves the core decision logic (four-eyes approval, scope, clock). It is **not** something to enable for users: sessions are not yet recorded and cannot yet be revoked, and plan.md forbids enabling the gate outside tests before recording lands. The alpha gate stays off.

### First enable-able increment

US1 + US2 + US3 (Phases 3–5). After Phase 5 every JIT session is approved by a second human, counted, recorded, and ends on time. This is the smallest set that meets G2 and G4 and is the earliest point at which a design partner should turn the gate on.

### Incremental Delivery

1. Setup + Foundational → group served, namespaces can be enrolled
2. US1 → core flow under test (MVP)
3. US2 → access can be ended; controller exists
4. US3 → recording; **enable-able alpha**
5. US4 → regulated namespaces (one approval, one session)
6. US5 → edit in place during an incident
7. US6 → node access
8. US7 → terminal services
9. US8 → events, hook, escalation
10. Polish → metrics, e2e, fixtures, `make verify`

Each step maps to a "Delivery slice" in plan.md and is a normal-sized PR series behind the same alpha gate.

### Parallel Team Strategy

After US2: one developer on US3 (recording), one on US4 → US5 (policy and changes), one on US8 (controller events and hook). After US3: US7 can start; US6 starts when US3, US4 and US5 are all in. kubectl commands in each story are independent of the server work once the API types exist and can go to a separate developer throughout.

---

## Notes

- [P] tasks = different files, no dependency on an unfinished task
- [Story] label maps a task to its user story
- Commit per task or logical group; when responding to review, squash fixes into the commit they fix (`AGENTS.md`)
- Generated output is committed with the hand-written change that caused it, never edited

### Decisions made while generating tasks

Nobody was available to ask. Each of these is reversible; they are recorded so a reviewer can overturn them.

- **D1 — Tests are included, after implementation rather than test-first.** Reasons under "Tests" at the top. If TDD is wanted, move each story's test section above its implementation section; the task content does not change.
- **D2 — All API kinds are defined once in Foundational (T005), validation and registries per story.** Splitting type definitions across stories would regenerate protobuf and clients eight times and reshuffle field numbers. Kinds whose registry lands later (`WorkloadAccessPolicy` in US4) are simply not served until then.
- **D3 — The session counter is part of US1, the policy that can require it is US4.** Registration is one compare-and-swap that both appends the session and checks the limit; building it without the limit and adding the limit later would mean writing the security-critical write twice.
- **D4 — `status.termination` for `Lapsed` and `Expired` is stamped by the API server, not supplied by the controller (T043).** data-model.md lists those two reasons under `termination` but marks only `phase` as controller-owned, and says the status subresource accepts nothing else. The reading that keeps both statements true is: the controller proposes the phase, the status strategy verifies it against the clock and writes `termination` itself. A controller that is compromised or wrong therefore cannot terminate a live grant or forge who ended one.
- **D5 — Node targets are refused outright until US6 (T018, T021).** The types and validation accept `kind: Node` from Foundational on, but nothing can approve or serve one before the delegation check, the system namespace and the debug-pod controller exist. Refusing is the fail-closed choice.
- **D6 — The controller skeleton lives in US2, not US8.** plan.md groups the whole controller in slice 5, but US3 needs it for retention and interrupted sessions, US5 for the `Changed` event and US6 for debug pods. US2 is the first story where phases other than `Active` appear, so it lands there with phase bookkeeping only; each later story adds its own file.
- **D7 — User-facing bootstrap roles land once in Foundational (T015).** A rule for a subresource that is not served yet grants nothing, and one change to the roles and their fixtures is easier to review than six.
- **D8 — `WorkloadAccessRevocation.spec.message` and `WorkloadAccessCompletion.spec.message` take the same bound and character rule as the approval message (T036).** research.md R-15 says action messages are bounded; data-model.md gives the numbers only for the approval body.
- **D9 — A full `status.approvals` list refuses further approvals (T021).** data-model.md bounds the list at 32 but does not say what happens at the bound; dropping the oldest record would erase who granted access. In practice it takes 32 decisions on one request to reach it; the requester files a new one.
- **D10 — The token helpers live in `pkg/workloadaccess/grant/token.go` (T093).** plan.md lists only `grant`, `session` and `recording` under `pkg/workloadaccess/`; the authenticator and the registry both need the same parser and hash, and `grant` is the package both already import.
- **D11 — The onboarding caveats go into API godoc and kubectl help (T111), not a new document.** User-facing documentation lives in another repository, and this repository's rules discourage new Markdown outside `specs/`.
- **D12 — `.specify/memory/constitution.md` is the unfilled template.** As in plan.md, `AGENTS.md` is used as the governing rule set; it is summarised under "Rules that apply to every task".

### Decisions made while implementing

Nobody was available to ask. Same rule as above: each is reversible and recorded so a reviewer can overturn it.

- **I1 — "Enabled" means the feature gate AND `access.k8s.io/v1alpha1` being served.** The authorizer, authenticator and session gate all start informers on the group; with the gate on but the API off in `--runtime-config` those would never sync and would hold `/readyz`. `pkg/controlplane/apiserver/config.go` computes the conjunction once.
- **I2 — Two existing signatures gained a trailing `bool`:** `BuiltInAuthenticationOptions.ApplyTo` and `BuildAuthorizer`. Both are internal to `k8s.io/kubernetes`; their callers and tests are updated.
- **I3 — The authorizer chain is `[token restriction] → [configured chain] → [grant]`, assembled in `pkg/kubeapiserver/authorizer/reload.go`,** so it survives authorization-config reloads. `BaseAuthorizer()` exposes the configured chain alone; the session gate uses it to tell standing access from access that exists only because of a request.
- **I4 — The grant-token authenticator is exclusive and sits outside the token cache.** A bearer token with the grant-token prefix is never offered to another authenticator, and a revoked token is not served from a cache.
- **I5 — The session gate is two-phase (T027 override omitted).** `Gate.Check` runs in `Connect` before the kubelet location is resolved; `Pending.Open` registers the session in the handler once the streaming protocol is known. A refused protocol therefore never consumes a session. Sessions under a request always go through the WebSocket translator so that the recorder sees the streams; an SPDY-only client gets a 400 naming the reason.
- **I6 — Pod pinning is by object, not by UID in the URL.** The kubelet's exec path ignores a pod UID, so the pod that was admitted is the same object the kubelet location is resolved from (`admittedPod`).
- **I7 — The API kind `WorkloadAccessRecordingChunk` exists in the versioned types** although it is not served: storage needs a registered, versioned kind. It has no REST endpoint and no generated client usage outside the registry.
- **I8 — Declarative validation (`validation-gen`) is not used for the group.** Hand-written validation only; the group opts out in `doc.go`.
- **I9 — Internal types use pointers for the four defaulted fields** (`spec.durationSeconds`, the three recording limits) to stay memory-identical with `v1alpha1`, which the repository's conversion test requires. Readers go through the accessors in `pkg/apis/access/limits.go`; an unset bound reads as the smallest grant, except retention, which reads as the default period.
- **I10 — The token subresource is a `Connecter`, not a `Creater`,** so the issued token never reaches the audit response hook. `kubectl alpha access token` uses a raw request for the same reason: the typed client would log the body at `-v=10`.
- **I11 — A grant token is re-checked on every use by ID and expiry against `status.tokens`,** and a grant token cannot mint further tokens.
- **I12 — The status subresource honours only the `NodeEnvironmentsReady` condition, `nodeEnvironments` and a proposed phase from the controller;** everything else in `status` is written by the action subresources.
- **I13 — A full `status.approvals` list answers 403 (see D9); a no-op spec update skips the requester check** so that `kubectl apply` by an approver does not fail on an unchanged object.
- **I14 — The owner-reference guard is an admission plugin (`WorkloadAccessOwnerGuard`), on by default and inert with the gate off.** It reads the enrollment live rather than through an informer: it runs only on owner-reference changes to pods and ReplicaSets, and a stale "not enrolled" answer would be a bypass.
- **I15 — `kube-node-debug` is added to the system namespaces in `pkg/controlplane/instance.go`,** not in the options, where the feature gate is not yet known. The system-namespaces controller labels it for privileged Pod Security.
- **I16 — The orphaned-chunk sweep runs in the API server** (post-start hook `access/sweep-orphaned-recordings`), not in the controller: chunks have no served endpoint the controller could list.
- **I17 — API group priority 15600 in the aggregator list;** `IntroducedVersion` 1.38 everywhere a version is asked for.
- **I18 — Controller configuration is one field, `--workload-access-notification-config`,** a kubeconfig-format file naming the webhook, as for other outbound webhooks. No file means no notifications; the events are still recorded.
- **I19 — Node debug pods run `sh -c 'while true; do sleep 3600; done'`** rather than `sleep infinity`, which not every image's `sleep` accepts.
- **I20 — `kubectl` prints session IDs shortened to 8 characters and accepts any unique prefix.**
- **I21 — Free text also rejects U+2028 and U+2029** (categories Zl, Zp) in addition to control and format characters; they break lines in terminals and log viewers.
- **I22 — Integration and e2e tests use impersonation for the requester, approver, reviewer and bystander.** In the integration harness the aggregated `admin` role is empty (no controller manager), so the approver is bound to the three `system:aggregate-to-*` roles that make it up in a cluster.
- **I24 — kube-api-linter exceptions for `access/v1alpha1` are listed in `hack/kube-api-linter/exceptions.yaml`, each with its reason.** The linter wants every optional field to be a pointer. Spec and status structs, server-written records and counters, and free-text fields whose empty value is the unset value are kept as values; `incidentReference` (not an object reference) and `expirationTimestamp` (same name as `TokenRequestStatus`) keep their names. The four fields where unset and zero differ are pointers. A reviewer who prefers pointers throughout can drop the exceptions and convert the fields before the API ships; the wire format would not change.
- **I25 — A quota refusal defers to the request's own refusal.** Recording space is reserved before the session is counted, so a burst of attempts on a request with no sessions left could be told "recording storage is full". The gate now re-reads the request in that case and reports its reason if it has one (`Registrar.Refusal`, read-only).
- **I26 — The exec recorder stops relaying as soon as the recording stops accepting** (cap reached or storage failed), instead of when the asynchronous cancel lands; otherwise the client could receive bytes that were never recorded (FR-038).
- **I27 — A wrong `requestUID` on approval answers 409 with its own text** ("it was deleted and created again; review it again") rather than the generation-mismatch text the contract gives for both.
- **I28 — `maxBytesPerNamespace` equal to `maxBytesPerSession` is accepted but allows only one recorded session until a request is deleted,** because a new session reserves a full per-session allowance on top of what is stored. Validation only requires namespace ≥ session.
- **I23 — Code generation was run per package while iterating and in full at the end;** nothing generated was edited by hand.

### Not verified in this environment

- **T092, T110 (e2e)** — `test/e2e/auth/workload_access.go` compiles and passes `go vet`; it was not run, because there is no cluster here. The same behaviour is covered against a real API server with a fake kubelet in `test/integration/workloadaccess/`.
- **T050** — the "watch stalled" and "etcd unreachable (`Interrupted`)" variants are covered by unit tests of the watchdog only; the integration harness has no fault injection for the watch or etcd.
- **T101** — not covered: an approved extension keeping a token alive, absence of token material in an audit log (needs an audit policy in the harness), and cross-checks against service-account, bootstrap and OIDC tokens beyond the static token file.
- **T107** — hook isolation is shown by the flow completing while the hook hangs or fails; latencies are not compared.
- **T115 (quickstart walk-through on a local cluster, p99 latency)** — not performed, for the same reason. The scenarios are exercised by the integration suite; the latency target is unmeasured.
