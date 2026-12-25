# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec's success criteria need multi-server and negative-security evidence, plan.md has a Test Strategy, and `AGENTS.md` asks for relevant tests. Unit tests belong to the task that adds the code and go in `*_test.go` beside it. Integration tests are separate tasks.

**Organization**: Grouped by user story. The order differs from the plan's Delivery Sequence in places; see [Notes](#notes).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files, and no dependency on another unfinished task in the same phase
- **[Story]**: User story from spec.md
- Paths are relative to the repository root. `data-model.md`, `research.md` (R1–R23), `plan.md` and `contracts/` are in `specs/001-jit-workload-access/`
- Field rules live in `data-model.md` and are cited as `Entity.field`, not repeated. `Session` is its `status.sessions[]` section

## Rules for every task

- Follow the eight "Rules implementers must not relax" in plan.md.
- New `.go` files carry the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit generated files. Run `make update` after changing types, tags, defaults or metrics, and commit its output separately.
- Staging code never imports `k8s.io/kubernetes`. No new dependencies.
- Refusals name the cause and the next step (`contracts/api.md`, Errors).

---

## Phase 1: Setup (API group and gate)

**Purpose**: The gated API group exists, generates and round-trips. Nothing is served yet. Template: `pkg/apis/lifecycle` and its registrations (R1).

- [X] T001 Register Alpha gate `WorkloadAccessRequests` (default off, introduced at 1.38, dependent on `APIServerIdentity`) in `pkg/features/kube_features.go`
- [X] T002 [P] Add external types for `WorkloadAccessRequest`, `WorkloadAccessRecording`, `WorkloadAccessPolicy`, `WorkloadAccessNodeDelegation` and the bodies `WorkloadAccessReview`, `WorkloadAccessRevocation`, `WorkloadAccessGrant` in `staging/src/k8s.io/api/workloadaccess/v1alpha1/{doc,register,types}.go`. Fields and enums come from `data-model.md`, including the server-owned `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.approved`, `WorkloadAccessRequest.status.approvals`, `WorkloadAccessRequest.status.history`, `WorkloadAccessRequest.status.nodeEnvironments`, `WorkloadAccessRequest.status.conditions`, `Session.state`, `Session.endReason` and `Session.recording`; bodies come from `contracts/api.md`. Make `durationSeconds` a pointer so an omitted value differs from an explicit 0. Do not add the command line to `Session`
- [X] T003 Add matching internal types in `pkg/apis/workloadaccess/{doc,register,types}.go` (depends on T002)
- [X] T004 Add `pkg/apis/workloadaccess/v1alpha1/{doc,register}.go` and `pkg/apis/workloadaccess/install/install.go`. Do not default `durationSeconds` here: its default depends on the namespace policy and is applied in T027 (depends on T003)
- [X] T005 Register the group in `hack/lib/init.sh`, `cmd/kube-apiserver/app/aggregator.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `pkg/api/testing/install.go`, and the alpha versions list in `pkg/controlplane/instance.go` (depends on T004)
- [X] T006 Run `make update`, then `make test WHAT="./pkg/api/testing k8s.io/api"`. Expected output includes clients, informers and listers in `staging/src/k8s.io/client-go/` and fixtures in `staging/src/k8s.io/api/testdata/HEAD/`. Fix API lint findings at the type; add to `hack/kube-api-linter/exceptions.yaml` only with a reason (depends on T001, T005)

**Checkpoint**: The tree builds, API round-trip tests pass, and no endpoint is served.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared policy logic, evidence stores and the recorded-session pipeline. The pipeline comes before any authorizer so that no commit can grant an unrecorded session.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Shared logic and validation

- [X] T007 [P] Implement scope containment and effective phase, with an injected clock, in `pkg/workloadaccess/scope/scope.go`. Follow the effective-phase rules for `data-model.md` `WorkloadAccessRequest.status.phase` and `WorkloadAccessRequest.status.expiresAt`. Table-test the expiry and 24 h boundaries
- [X] T008 [P] Implement same-person, ownership and human checks in `pkg/workloadaccess/identity/identity.go` per R12. Test missing UIDs on either or both sides, service accounts, `system:` names and node groups
- [X] T009 [P] Implement pod coverage and live workload membership in `pkg/workloadaccess/coverage/coverage.go` per R16. Test forged owner references, UID mismatch, selector mismatch, a replaced pod, and a different namespace
- [X] T010 [P] Implement validation for all four stored kinds and the subresource bodies in `pkg/apis/workloadaccess/validation/validation.go`, using declarative tags where `pkg/apis/lifecycle` does. Implement these `data-model.md` rules: `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.durationSeconds`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.spec.maxSessions`, the `WorkloadAccessRequest` Metadata rules, `WorkloadAccessRecording.data`, `WorkloadAccessRecording.sequence`, `WorkloadAccessPolicy.maxSessions`, `WorkloadAccessPolicy.maxDurationSeconds`, `WorkloadAccessPolicy.allowedVerbs`, the `WorkloadAccessPolicy` singleton name, `WorkloadAccessNodeDelegation.spec.namespace` and `WorkloadAccessNodeDelegation.spec.nodeNames`
- [X] T011 [P] Define and register the API server metrics from `contracts/sessions.md` in `pkg/workloadaccess/metrics/metrics.go`, and the controller's in `pkg/controller/workloadaccess/metrics/metrics.go`. Each later task increments the metrics for the behaviour it adds

### Staging hooks

- [X] T012 [P] Add an optional `WrapExecutor` hook to `StreamTranslatorHandler` in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`, called on the SPDY executor before streaming. Test that an unset hook changes nothing (R7)
- [X] T013 [P] Add the "state unavailable" sentinel error in `staging/src/k8s.io/apiserver/pkg/authorization/authorizer/`, and map it with `errors.Is` to 503 plus `Retry-After` in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/authorization.go`. Test it alone, inside an aggregate from the union authorizer, and that other errors still return 500 (R15)

### Stores

- [X] T014 Implement the request registry in `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go` and `storage/storage.go` (depends on T007, T008, T010):
  - discard client `status`; make `data-model.md` `WorkloadAccessRequest.status.requester` immutable; reject spec changes once Active until T052
  - `/status` accepts only the controller identities `system:serviceaccount:kube-system:workload-access-controller` and `system:kube-controller-manager`, validates each transition, and restores every field not listed as controller-writable
  - refuse delete and deletecollection unless the namespace is terminating, or the caller is a controller identity and `WorkloadAccessRequest.status.endedAt` is set, no session is open and no debug pod remains (R20)
- [X] T015 Implement the recording registry in `pkg/registry/workloadaccess/workloadaccessrecording/strategy.go` and `storage/storage.go`: immutable objects named per `data-model.md` `WorkloadAccessRecording`; HTTP get, list, delete and deletecollection only; list always strips `WorkloadAccessRecording.data`, including in Table and protobuf output; the same delete rule as T014. Expose the raw store for in-process use only (depends on T010)
- [X] T016 Add `pkg/registry/workloadaccess/rest/storage_workloadaccess.go` serving both resources only with the gate on, and wire it into `pkg/controlplane/instance.go` and `pkg/controlplane/instance_test.go`. Set the storage version, and disable the watch cache for recordings, in `pkg/kubeapiserver/default_storage_factory_builder.go`. Add etcd fixtures in `test/integration/etcd/data.go` and columns in `pkg/printers/internalversion/printers.go` (depends on T014, T015)

### Recorded-session pipeline

- [X] T017 Implement frame encoding, buffering, chunking and flushing in `pkg/workloadaccess/recording/{format,writer}.go` per the Recording format in `contracts/sessions.md` and the limits in R8. Set `data-model.md` `WorkloadAccessRecording.requestUID`, `WorkloadAccessRecording.sessionID`, `WorkloadAccessRecording.sequence`, `WorkloadAccessRecording.final` and `WorkloadAccessRecording.restricted`. Report the first save failure so the session can close after 25 s. Test frames never spanning chunks, back-pressure at the unsaved cap, flush timing and the failure deadline with a fake clock (depends on T010)
- [X] T018 Implement reservation and state transitions in `pkg/workloadaccess/session/reserve.go` as one `GuaranteedUpdate` on the request (R5, R6). It checks effective phase, coverage, JIT label and a non-terminating namespace, the entry bound of `data-model.md` `WorkloadAccessRequest.status.sessions`, and the counting rule under Session **Limit**. It writes `Session.id`, `Session.server`, `Session.state`, `Session.podUID`, `Session.target` and `Session.viaGrantToken`. End records are retried until stored. Test concurrent reservations at the limit and every legal and illegal transition (depends on T007, T008, T009)
- [X] T019 Implement the recording decorator around `remotecommand.Executor` in `pkg/workloadaccess/session/executor.go` and the recording `PortForwarder` in `pkg/workloadaccess/session/portforward.go`. No client byte is copied before the header chunk and `Active` are stored. Port-forward records only port, times and byte counts (depends on T012, T017, T018)
- [X] T020 Implement the session manager in `pkg/workloadaccess/session/manager.go`: the seven-step sequence in `contracts/sessions.md`, server-side termination of every protocol in the R7 table with SPDY to the kubelet, never raw passthrough. Create it once in `pkg/controlplane/instance.go` from the REST options getter, with the lease holder identity from `pkg/controlplane/apiserver/server.go`, and pass it to the core and `workloadaccess` storage providers (depends on T016, T019)

### Admission and controller shells

- [X] T021 [P] Add the `WorkloadAccess` admission plugin in `plugin/pkg/admission/workloadaccess/admission.go`, on by default and inert with the gate off, and register it in `pkg/kubeapiserver/options/plugins.go`. First rule: adding, changing or removing `workloadaccess.k8s.io/mode` on a Namespace, including at creation, needs `update namespaces` with an empty namespace (R19). Test a RoleBinding-only user being refused
- [X] T022 Add the gated controller shell with queue and request informer in `pkg/controller/workloadaccess/controller.go`. Wire `cmd/kube-controller-manager/app/workloadaccess.go`, `app/controller_descriptor.go`, `app/controllermanager_test.go`, `names/controller_names.go` and `app/options/workloadaccesscontroller.go`, plus `pkg/controller/workloadaccess/config/`, `pkg/controller/apis/config/` and `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, with `--concurrent-workload-access-syncs`. Add its gated controller role, limited to requests and status for now, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. Run `make update` (depends on T011)
- [X] T023 Build the integration harness in `test/integration/workloadaccess/{main_test,util_test}.go`: two API servers on one etcd, a fake kubelet speaking exec, attach and port-forward as in `test/integration/apiserver/portforward`, ordinary human test users, and hooks to fail recording writes (depends on T020, T021)
- [X] T024 Test the pipeline in `test/integration/workloadaccess/protocol_test.go` with the protocol matrix from plan.md's Test Strategy: output, exit code, half-close, resize and stored frames for each protocol. Drive the session manager directly, since no authorizer exists yet (depends on T023)

**Checkpoint**: Requests and recordings can be stored, and the session manager records every protocol. No user can gain access.

---

## Phase 3: User Story 1 - Get approved access to a workload (Priority: P1) 🎯 MVP

**Goal**: File, approve and use time-bound access with unmodified kubectl.

**Independent Test**: As a user with only `view` and `workload-access-requester`, file a request in a JIT namespace; approve it as a second user with namespace-only `admin`; open a session. Access is refused before approval and after expiry.

### Tests for User Story 1

> Write first; they must fail before the implementation lands.

- [X] T025 [P] [US1] Test acceptance scenarios 1, 2, 6, 7 and 8 in `test/integration/workloadaccess/access_test.go`, including approval on one server and immediate use on the other, use through a replacement pod, and refusal after expiry with no controller running
- [X] T026 [P] [US1] Test approval security in `test/integration/workloadaccess/approval_test.go`: self-approval by username, by UID, without UIDs and as `cluster-admin`; service account requester and approver; stale UID and generation; approve racing an edit; forged `status` and `/status` writes as cluster admin

### Implementation for User Story 1

- [X] T027 [US1] Implement filing and pending edits in `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go` and `storage/storage.go`. Refuse non-JIT namespaces, non-human callers, and Node targets (until T077). Set `data-model.md` `WorkloadAccessRequest.status.requester`; apply the `WorkloadAccessRequest.spec.durationSeconds` default; allow only the owner to change content; enforce the requester-change bound in Metadata rules; append `WorkloadAccessRequest.status.history` entries
- [X] T028 [US1] Implement the approval subresource in `pkg/registry/workloadaccess/workloadaccessrequest/storage/approval.go`: checks 1–4 of `contracts/api.md` Approval, evaluated with the state change in one `GuaranteedUpdate`. On approval set `data-model.md` `WorkloadAccessRequest.status.approved`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.expiresAt` and `WorkloadAccessRequest.status.approvals`; on denial set `WorkloadAccessRequest.status.endedAt`. Serve it from the storage provider (depends on T027)
- [X] T029 [P] [US1] Add gated rules to `view`, `edit` and `admin`, and the gated roles `workload-access-requester`, `workload-access-approver` and `workload-access-recording-reader`, exactly as the Roles table in `contracts/authorization.md`, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Existing fixtures in `testdata/` must not change with the gate off; add gate-on fixtures
- [X] T030 [P] [US1] Implement the authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` per the decision table in `contracts/authorization.md` and R4: lister first, consistent read on a miss, only `status.approved` consulted, never Deny, `incomplete` rules in JIT namespaces. Return NoOpinion when the context carries the handler's bypass marker (R3)
- [X] T031 [US1] Implement the handler decision in `pkg/workloadaccess/session/standing.go` and call it from exec, attach and port-forward in `pkg/registry/core/pod/rest/subresources.go`, passing the manager through `pkg/registry/core/pod/storage/storage.go` and `pkg/registry/core/rest/storage_core.go`. With no covering request, re-authorize the original verb and `create` with the bypass marker. A failed reservation never falls back. With the gate off, keep the current code path. Unit-test each row of the Handler decision table except debug environments, in `subresources_test.go` (depends on T030)
- [X] T032 [US1] Add mode `WorkloadAccess` in `pkg/kubeapiserver/authorizer/modes/modes.go`, `pkg/kubeapiserver/authorizer/{config,reload}.go` and `pkg/kubeapiserver/options/authorization.go`, and reject it at startup and reload when misordered or the gate is off. Check API enablement and the admission plugin at startup in `cmd/kube-apiserver/app/options/validation.go`. Test each error, by flag and by config file. This is the first task that grants access, so T028 and T031 must be complete
- [X] T033 [P] [US1] Write `Expired` and `Lapsed` with `endedAt` from the controller in `pkg/controller/workloadaccess/lifecycle.go`, using delayed requeues and a fake clock in tests. Enforcement must not depend on it
- [X] T034 [P] [US1] Add the `KUBECTL_ACCESS` gate in `staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go`, the command group in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` with registration in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`, and the metadata escaper in `access/escape.go`. Test C1 controls, newlines and bidirectional overrides (R22)
- [X] T035 [US1] Implement `request` (with `--wait` and the notice that typed input is recorded), `list` and `describe` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{request,list,describe}.go` per `contracts/kubectl-and-configuration.md` (depends on T034)
- [X] T036 [US1] Implement `approve` and `deny` in `staging/src/k8s.io/kubectl/pkg/cmd/access/review.go`: submit the displayed UID and generation, require `--yes` without a terminal, and `--generation` with `--yes` (depends on T034)

**Checkpoint**: Quickstart scenario 1 passes. Sessions are recorded, but US2 and US3 are still required before anyone relies on this in production.

---

## Phase 4: User Story 2 - Record and attribute every session (Priority: P1)

**Goal**: Reviewers can replay attributed sessions; nobody involved can read them without permission, or alter or erase them.

**Independent Test**: Open sessions of each type, replay them as a permitted reviewer, confirm a `view`-only user is refused, and confirm neither requester nor team lead can alter or delete the evidence.

### Tests for User Story 2

- [X] T037 [P] [US2] Test recording failure in `test/integration/workloadaccess/recording_test.go`: header write failure refuses before any data, failure mid-session closes and marks incomplete, reaching the session and namespace limits closes or refuses with a clear message, and two servers racing for the last budget never exceed it
- [X] T038 [P] [US2] Test evidence protection in `test/integration/workloadaccess/evidence_test.go`: `view` and `edit` get zero recorded bytes by get, list, Table, protobuf and watch; create, update, patch and early delete of recordings and requests fail for requester, namespace admin and cluster admin; owner references and finalizers are rejected; a recreated request inherits nothing

### Implementation for User Story 2

- [X] T039 [US2] Implement the per-session and per-namespace storage budget in `pkg/workloadaccess/session/budget.go` per R9, tracked in `data-model.md` `Session.recording`. Add `--workload-access-recording-session-limit` and `--workload-access-recording-namespace-limit` in `cmd/kube-apiserver/app/options/options.go` with validation in `validation.go`. Reservation in `reserve.go` takes the first block; the writer extends it and closes with `LimitReached` when refused
- [X] T040 [US2] Add the audit annotations of `contracts/sessions.md` for request-backed sessions, and the standing-access annotation and counter for others in JIT namespaces, in `pkg/workloadaccess/session/audit.go`, called from `manager.go` and `standing.go`. Test that `end-reason` is present on the completed event
- [X] T041 [P] [US2] Delete recordings and then the request after retention in `pkg/controller/workloadaccess/retention.go`, following `data-model.md` Retention. Add `--workload-access-retention` in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` and the config types, and extend the controller role. Test that a failed recording deletion keeps the request
- [X] T042 [P] [US2] Implement the allow-list terminal filter in `staging/src/k8s.io/kubectl/pkg/cmd/access/terminal.go` per R22. Test OSC, DCS, APC, device queries, window operations, and sequences split across frames; reset the terminal on every exit path
- [X] T043 [US2] Implement `replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go`: fetch chunks individually, keep original timing, mark incomplete recordings before and after using the completeness rule in `data-model.md` WorkloadAccessRecording, show port-forwards as a table, and list sessions when the choice is ambiguous (depends on T042)

**Checkpoint**: Quickstart scenario 2 passes.

---

## Phase 5: User Story 3 - End access promptly (Priority: P1)

**Goal**: Revocation, completion and expiry stop new sessions and close open ones within 30 seconds, everywhere.

**Independent Test**: Open sessions through both API servers, revoke the request, and measure when every session closes. (The grant-token variant is in US6.)

### Tests for User Story 3

- [X] T044 [P] [US3] Test ending access in `test/integration/workloadaccess/revocation_test.go`: revocation and `done` through the other server; expiry with no controller; JIT label removal; a stalled watch; lost storage; revocation between authorize and connect; and refusal to approve, edit or reactivate a final request. Assert closure within 30 s and the stated reason

### Implementation for User Story 3

- [X] T045 [P] [US3] Implement the revocation subresource in `pkg/registry/workloadaccess/workloadaccessrequest/storage/revocation.go` per `contracts/api.md` Revocation, idempotent and not subject to any entry bound, and serve it from `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`
- [X] T046 [P] [US3] Implement the session monitor in `pkg/workloadaccess/session/monitor.go` with the three triggers and the 25 s unconfirmed limit of R10, a missing or terminating namespace or request treated as ended, and graceful server shutdown. Start it from `manager.go`. Record the `data-model.md` `Session.endReason` and send the reason on the protocol's error stream. Test with a fake clock
- [X] T047 [P] [US3] In `pkg/controller/workloadaccess/recovery.go`, revoke requests whose namespace left JIT mode, and mark `Reserved` and `Active` sessions `Interrupted` with incomplete recordings once no live API server lease has their `data-model.md` `Session.server` (R11). Extend the controller role for namespaces and leases. Test a restarted server with the same `APIServerID`
- [X] T048 [US3] Test abrupt API server death and recovery in `test/integration/workloadaccess/crash_test.go`, asserting that interrupted sessions still count towards the limit (depends on T047)
- [X] T049 [P] [US3] Implement `revoke` and `done` in `staging/src/k8s.io/kubectl/pkg/cmd/access/revoke.go`

**Checkpoint**: Quickstart scenario 3 passes. All P1 stories are complete: this is the smallest releasable increment.

---

## Phase 6: User Story 4 - Adjust a request mid-incident (Priority: P2)

**Goal**: Reductions apply at once; increases wait for another person while current access continues.

**Independent Test**: With a session open, reduce scope and see it apply; propose more scope and see it grant nothing until another person approves, while the session stays up.

### Tests for User Story 4

- [X] T050 [P] [US4] Test acceptance scenarios 1–6 in `test/integration/workloadaccess/amendment_test.go`, plus a mixed change held as a whole, replacement of a pending amendment making its old approval stale, withdrawal, shortening below elapsed time, and extension beyond 8 hours refused

### Implementation for User Story 4

- [X] T051 [P] [US4] Implement change classification and field-level differences in `pkg/workloadaccess/scope/amendment.go`, with a table test covering every row of `data-model.md` "Classifying a spec change on an active request"
- [X] T052 [US4] Replace the Active-spec immutability from T014 in `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go`: apply reductions to `status.approved` in the same write, hold increases in `data-model.md` `WorkloadAccessRequest.status.pendingAmendment`, and append `RequestUpdated` history with differences (R13) (depends on T051)
- [X] T053 [US4] Extend `pkg/registry/workloadaccess/workloadaccessrequest/storage/approval.go` to decide amendments: approval updates `approved` and `expiresAt` from the original `approvedAt` and appends to `approvals`; denial resets `spec`; expiry or revocation drops the amendment (depends on T052)
- [X] T054 [P] [US4] Close sessions whose target or verb was removed, with `ScopeReduced`, and no others, in `pkg/workloadaccess/session/monitor.go`. Reset the local expiry timer when duration changes
- [X] T055 [P] [US4] Show amendments as a field-by-field diff against the approved scope in `staging/src/k8s.io/kubectl/pkg/cmd/access/review.go`, and the change history in `describe.go`

**Checkpoint**: Quickstart scenario 4 passes.

---

## Phase 7: User Story 5 - Limit the number of sessions (Priority: P2)

**Goal**: Namespace policy, and exact session limits across servers.

**Independent Test**: Set a namespace limit of one, get a request approved, fire many simultaneous connections through both API servers, and confirm exactly one succeeds.

### Tests for User Story 5

- [X] T056 [P] [US5] Test in `test/integration/workloadaccess/limits_test.go`: 100 simultaneous connections over two servers with a limit of one admit exactly one; SubjectAccessReview consumes nothing; a failed connection returns its slot; a used-up request is refused with the documented message even if the user has standing access; concurrent sessions have separate recordings
- [X] T057 [P] [US5] Test policy in `test/integration/workloadaccess/policy_test.go`: missing and excessive `maxSessions`, the lowered duration default, disallowed verbs and node targets, and a policy tightened before approval, before an amendment, and after approval

### Implementation for User Story 5

- [X] T058 [P] [US5] Implement the policy registry in `pkg/registry/workloadaccess/workloadaccesspolicy/strategy.go` and `storage/storage.go`, serve it from `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`, and add its fixture to `test/integration/etcd/data.go`
- [X] T059 [US5] Enforce the live policy on filing, on increases and on approval (not denial or reductions) in `pkg/registry/workloadaccess/workloadaccessrequest/policy.go`, called from `strategy.go` and `storage/approval.go`. Apply `data-model.md` `WorkloadAccessPolicy.maxSessions`, `WorkloadAccessPolicy.maxDurationSeconds`, `WorkloadAccessPolicy.allowedVerbs` and `WorkloadAccessPolicy.allowNodeTargets`; errors state the allowed value (depends on T058)
- [X] T060 [P] [US5] Return distinct, actionable refusals for an exhausted limit and for the 256-entry bound from `pkg/workloadaccess/session/reserve.go` and `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go`, and count them by cause

**Checkpoint**: Quickstart scenario 5 passes.

---

## Phase 8: User Story 6 - Use access through a terminal service (Priority: P2)

**Goal**: A credential that opens sessions under one request and does nothing else.

**Independent Test**: Mint a token, open a permitted session with it, then try it on everything else the engineer can do, and on a revoked request.

### Tests for User Story 6

- [X] T061 [P] [US6] Test grant tokens in `test/integration/workloadaccess/token_test.go`: a client-go `remotecommand` session over SPDY and WebSocket marked as opened by token; use across an approved extension; 401 on other endpoints, discovery and TokenReview; refusal when RBAC grants `system:authenticated` exec; minting refused to non-requesters and token holders; closure within 30 s of revocation; a recreated request; and a cold server that confirms state or returns 503

### Implementation for User Story 6

- [X] T062 [P] [US6] Implement claims, signing and validation in `pkg/workloadaccess/grant/{claims,signer}.go` per R14 and `data-model.md` "Grant token claims", reusing the service account issuer key and honouring an external signer's maximum lifetime
- [X] T063 [US6] Implement the path-limited authenticator in `pkg/workloadaccess/grant/authenticator.go` and install it outside the shared token union and success cache in `pkg/kubeapiserver/authenticator/config.go` and `pkg/kubeapiserver/options/authentication.go`. Identity is `system:workload-access-grant:<request UID>` with no requester groups (depends on T062)
- [X] T064 [US6] Implement the guard in `plugin/pkg/auth/authorizer/workloadaccess/guard.go` and place it ahead of every configured mode, including after reload, in `pkg/kubeapiserver/authorizer/reload.go`, per Grant token guard in `contracts/authorization.md` (depends on T063)
- [X] T065 [US6] Resolve grant identities to their own request in `pkg/workloadaccess/session/standing.go`, never re-authorizing them as standing access. Set `data-model.md` `Session.username` to the requester and `Session.viaGrantToken`, and add the `grant-token` audit annotation in `audit.go` (depends on T063)
- [X] T066 [US6] Implement the token subresource in `pkg/registry/workloadaccess/workloadaccessrequest/storage/token.go` per `contracts/api.md` Token and serve it from the storage provider. Land it after T064 and T065 so that no token exists before its restrictions
- [X] T067 [P] [US6] Keep tokens out of audit logs by adding `workloadaccessrequests/token` at `Metadata` level next to `serviceaccounts/token` in `cluster/gce/gci/configure-helper.sh`

**Checkpoint**: Quickstart scenario 6 passes.

---

## Phase 9: User Story 7 - Debug a node (Priority: P3)

**Goal**: Approved, recorded node shells, limited to delegated nodes unless a cluster operator approves.

**Independent Test**: Request a delegated and a non-delegated node, approve as a team lead and as an operator, and try to reach the debug environment as other namespace users.

### Tests for User Story 7

- [X] T068 [P] [US7] Test node approval in `test/integration/workloadaccess/node_approval_test.go`: undelegated node, delegated node without a namespace pod, a node whose only namespace pod is a debug pod, operator approval, mixed targets, an amendment adding a node, `portforward` with a node, and namespace users attempting to change delegations
- [X] T069 [P] [US7] Test debug environments in `test/integration/workloadaccess/node_environment_test.go`: exec, attach, port-forward, `pods/proxy`, update, ephemeral container and resize attempts as other users and `system:masters`; forged annotation; pre-existing pod of the same name; a debug pod as an ordinary Pod target; `restricted` namespaces; another user's privileged pod still refused; removal after the request ends; and restricted recordings before and after a delegation is removed

### Implementation for User Story 7

- [X] T070 [P] [US7] Implement the delegation registry in `pkg/registry/workloadaccess/workloadaccessnodedelegation/strategy.go` and `storage/storage.go`, serve it from `pkg/registry/workloadaccess/rest/storage_workloadaccess.go`, and add its fixture to `test/integration/etcd/data.go`. Enforce immutability of `data-model.md` `WorkloadAccessNodeDelegation.spec.namespace`
- [X] T071 [P] [US7] Implement building and exact-shape validation of the debug pod in `pkg/workloadaccess/debugpod/debugpod.go` per R17. Test that each single-field deviation is rejected, and that the shape survives the default admission mutations
- [X] T072 [US7] Extend `plugin/pkg/admission/workloadaccess/admission.go` with the Pods create and update rules of `contracts/authorization.md` (depends on T071)
- [X] T073 [US7] Refuse debug environments in exec, attach, port-forward and `pods/proxy` in `pkg/registry/core/pod/rest/subresources.go` for everyone, including `system:masters`, except request-backed exec and attach. Identify them by annotation plus the pod UID in request status, and match Node targets that way in `pkg/workloadaccess/coverage/coverage.go` (depends on T071)
- [X] T074 [US7] Add the exemption to `plugin/pkg/admission/security/podsecurity/admission.go` requiring the gate, the exact service account and the exact pod shape (R18). Test each condition missing on its own (depends on T071)
- [X] T075 [US7] Implement debug pod creation and removal in `pkg/controller/workloadaccess/environments.go`, maintaining `data-model.md` `WorkloadAccessRequest.status.nodeEnvironments` and `WorkloadAccessRequest.status.conditions`. Never adopt an existing pod; retry removal until it succeeds; report `ImageNotConfigured`, `ControllerCredentialsRequired`, unsupported Windows nodes, missing nodes and quota as reasons. Add `--workload-access-node-debug-image` and the role rules for pods and nodes. Land it only after T072, T073 and T074
- [X] T076 [US7] Set `data-model.md` `Session.restricted` (`recording.restricted`) at reservation in `pkg/workloadaccess/session/reserve.go`, and require cluster-wide permission for recordings that are restricted, or whose node is no longer delegated, in `pkg/registry/workloadaccess/workloadaccessrecording/storage/storage.go` (depends on T070)
- [X] T077 [US7] Accept Node targets on filing, reject debug pods as Pod targets, and apply approval check 6 of `contracts/api.md` to requests and amendments, in `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go` and `storage/approval.go`. Land it last, after T075 and T076: it makes node access reachable
- [X] T078 [P] [US7] Show node environments, the pod to exec into, and failure reasons in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go`

**Checkpoint**: Quickstart scenario 7 passes.

---

## Phase 10: User Story 8 - Follow requests and avoid stalled approvals (Priority: P3)

**Goal**: Every transition is visible, and unanswered sev1 requests reach more people without granting anything.

**Independent Test**: File a sev1 request, leave it unanswered, and confirm that escalation is delivered once and access is still refused.

### Tests for User Story 8

- [X] T079 [P] [US8] Test in `test/integration/workloadaccess/notification_test.go`: one event per transition, events emitted after a controller restart, one escalation for a sev1 request and for a sev1 amendment with access still refused, and a dead hook leaving filing, approval, revocation and sessions unaffected

### Implementation for User Story 8

- [X] T080 [P] [US8] Emit events from `status.history` past `data-model.md` `WorkloadAccessRequest.status.notifiedSequence` in `pkg/controller/workloadaccess/events.go`, with the reasons in `contracts/sessions.md`. Extend the controller role for events
- [X] T081 [P] [US8] Append one `RequestEscalated` history entry per sev1 request or amendment undecided for 10 minutes in `pkg/controller/workloadaccess/escalation.go`, tested with a fake clock. It must not touch `phase` or `approved`
- [X] T082 [US8] Deliver the HTTPS notification hook from its own bounded-retry queue in `pkg/controller/workloadaccess/notifier.go`, with `--workload-access-notification-config` in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`. Reject non-HTTPS URLs at startup. Payload per `contracts/sessions.md`, never recording content or tokens (depends on T080)
- [X] T083 [P] [US8] Implement `watch` in `staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go`

**Checkpoint**: Quickstart scenario 8 passes. All stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T084 [P] Write `specs/001-jit-workload-access/operator-guide.md` for kubernetes/website with the contents listed in plan.md (Delivery Sequence and Known Limits), including R23's enable and disable order, how to find and remove standing access, and that built-in `edit` and `admin` include it
- [X] T085 [P] Add kubectl coverage in `test/cmd/access.sh` and call it from `test/cmd/legacy-script.sh`, including the command being absent without `KUBECTL_ACCESS=1`
- [X] T086 [P] Add E2E tests for quickstart scenarios 1–7 behind the feature gate in `test/e2e/auth/workloadaccess.go`
- [X] T087 [P] Measure session setup against a standing-access baseline in `test/integration/workloadaccess/latency_test.go` and report p99 against SC-007's 1 s. Avoid a hard timing assertion that would flake
- [X] T088 [P] Test in `test/integration/workloadaccess/disabled_test.go` that with the gate off, and in non-JIT namespaces with it on, the API, roles, PodSecurity and session handlers behave as before (SC-012)
- [X] T089 [P] Test in `test/integration/workloadaccess/redaction_test.go` that token values, recorded data and command lines appear in no component log, event, notification or status, at high verbosity
- [X] T090 Run `make update`, `make verify` and every command under Automated checks in `specs/001-jit-workload-access/quickstart.md`; fix what fails (depends on all tasks above)
- [ ] T091 Run quickstart scenarios 1–8 from `specs/001-jit-workload-access/quickstart.md` on a `hack/local-up-cluster.sh` cluster and correct the document where it differs (depends on T090)
  - Not done as written: `hack/local-up-cluster.sh` needs root and a container runtime, which were not available. Scenarios 1–7 ran with real etcd, kube-apiserver, kube-controller-manager and kubectl binaries and a stand-in kubelet, and the document was corrected. Still to do with a real kubelet: the final removal of node debug pods, expiry while kube-controller-manager is stopped (so far only covered by integration tests), the E2E tests in `test/e2e/auth/workloadaccess.go` (so far only compiled), and the latency goal SC-007 on a quiet machine
- [ ] T092 **Blocked until `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go` reaches 1.39; do not bump it here.** Then move the gate in `pkg/features/kube_features.go` and `prerelease-lifecycle-gen:introduced` in `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go` to 1.39 and run `make update`. Do not merge the feature before this

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┐
                              ├─▶ US3 ─┼─▶ US4, US5, US6 ─▶ US7 ─▶ Polish
                              └────────┴─▶ US8 ──────────────────▶ Polish
```

### User Story Dependencies

- **US1**: Foundational only.
- **US2, US3**: Need US1 for approved requests. Independent of each other.
- **US4**: Needs US1, and US3's monitor (T046) for T054.
- **US5**: Needs US1. If US4 is not merged, T059 covers filing and approval, and the amendment case of T057 waits for US4.
- **US6**: Needs US1, US2's audit code (T040) and US3's monitor. The extension case of T061 needs US4.
- **US7**: Needs US1 to US3, plus US4 for node amendments and US5 for `allowNodeTargets`.
- **US8**: Needs US1. Revocation and amendment events need US3 and US4.

### Order that must not change

Each protects against a commit that grants more than it should:

1. T020 and T031 before T032: no unrecorded access.
2. T064 and T065 before T066: no unrestricted token.
3. T072, T073 and T074 before T075, and all of them before T077: no unprotected debug pod.

### Files shared between tasks

These serialize work even across stories: `workloadaccessrequest/strategy.go`, `storage/approval.go`, `session/reserve.go`, `rest/storage_workloadaccess.go`, `core/pod/rest/subresources.go`, `controller_policy.go`, and kubectl `describe.go` and `review.go`.

---

## Parallel Opportunities

- **Phase 2**: T007, T008, T009, T010, T011, T012, T013 and T021 together; then T014, T015 and T017.
- **After US1**: US2 and US3 by different people; then US4, US5 and US8, coordinating on the shared files above.
- **kubectl** tasks need only the API types and contracts, so one person can work ahead on them.

### Parallel examples

```text
US1: T025, T026 (tests); T029, T030, T033, T034, and T027
US2: T037, T038; T039, T041, T042
US3: T044; T045, T046, T047, T049
US4: T050; T051, T054, T055
US5: T056, T057; T058, T060
US6: T061; T062, T067
US7: T068, T069; T070, T071, T078; then T072, T073, T074
US8: T079; T080, T081, T083
```

---

## Implementation Strategy

### MVP First

1. Complete Phases 1 and 2.
2. Complete US1 and validate with quickstart scenario 1. This is the demonstrable MVP.
3. Complete US2 and US3 before any real use. US1 alone records sessions but neither closes open ones on expiry nor bounds recording storage.

### Incremental Delivery

US4, US5 and US6 each add value without changing the P1 behaviour. US7 carries the most privilege and comes after them. US8 can land any time after US1.

One PR per story is too large for review in places. Split at least Foundational, US1 and US7 along the sub-groups above, with generated output in its own commit.

---

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001–005 (filing) | T010, T027, T035 |
| FR-006–011 (approval) | T008, T028, T033, T026 |
| FR-012–016 (amendments) | T027, T051–T055, T050 |
| FR-017–019 (use) | T018–T020, T030–T032, T024, T056 |
| FR-020–022 (ending) | T013, T045–T047, T044 |
| FR-023–026 (tokens) | T061–T067, T089 |
| FR-027–032 (nodes) | T068–T077 |
| FR-033–041 (recording) | T015, T017, T019, T037–T043, T076 |
| FR-042 (standing access) | T040, T029, T084 |
| FR-043 (policy) | T058, T059, T057 |
| FR-044–046 (roles, kubectl) | T029, T034–T036, T042, T043, T049, T055, T083 |
| FR-047, FR-048 (notification) | T079–T082 |
| FR-049, FR-050 (audit, metrics) | T040, T011, T065 |
| FR-051, FR-052 (rollout, JIT mode) | T001, T032, T021, T047, T088 |

SC-001, SC-010 and SC-011 describe human outcomes in real use. They need preview data from design partners and have no implementation task.

---

## Notes

Decisions made while generating tasks, with nobody available to confirm them:

- **Order**: The plan delivers by layer; these tasks deliver by story, as Spec Kit requires. The recorded-session pipeline moved into Foundational, which keeps the plan's rule that recording precedes the authorizer. `kubectl access` commands ship with the story they serve instead of as step 10. Policy moved from step 2 to US5.
- **Duration default**: It depends on the live policy, so it is applied when filing, not by API defaulting functions.
- **Retention check**: The retention period is a kube-controller-manager flag that kube-apiserver cannot see. The API server therefore checks who is deleting and that the request has ended with nothing open; the controller checks the elapsed time. This is slightly weaker than `contracts/api.md` implies.
- **Terminating namespaces**: In-process writes skip the admission check that blocks creation in a terminating namespace. Reservation and the monitor check for it, so recordings are not orphaned.
- The "Decisions to confirm" in plan.md and the PRD deviations in spec.md are still open. These tasks assume them as written.
