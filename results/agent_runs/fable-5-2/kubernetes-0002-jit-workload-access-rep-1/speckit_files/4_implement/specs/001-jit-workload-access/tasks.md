---

description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan (R-19), data-model.md ("Invariants — each has a test in tasks"), quickstart.md
(tests named for SC-003, SC-005, SC-006, SC-008, SC-009) and the repository rules all call for them. They are
not test-first: each story's tests follow its implementation tasks and must pass at the story checkpoint.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Kubernetes monorepo; all paths are relative to the repository root, as laid out in plan.md "Source Code".
- `k8s.io/*` code lives under `staging/src/k8s.io/` and never imports `k8s.io/kubernetes`.
- Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, OpenAPI, clients, informers,
  listers, apply configurations, `api/`) are produced only by `make update`; no task edits them by hand.
- Every new `.go` file starts with `hack/boilerplate/boilerplate.go.txt`.
- "R-n" refers to research.md, "FR-n"/"SC-n"/"USn.m" to spec.md, field citations to data-model.md.

## Decisions made while generating tasks

Nobody was available to ask; these were decided here and should be confirmed.

1. **Tests are included, not test-first** — see **Tests** above.
2. **Retention value for the delete rule.** contracts/rest-api.md has the API server evaluate
   `endTime + retention` on delete, but contracts/rbac-and-configuration.md defines the retention flag only on
   kube-controller-manager. T017 adds the same flag (`--workload-access-recording-retention`, default `720h`)
   to kube-apiserver. The contract needs a matching line; if the owners prefer a different source for the
   value, only T017 and T020 change.
3. **Session limit is enforced from the first session path (US1), not deferred to US5.** The registration
   compare-and-swap of R-4 is one function; shipping it without step 5 would make the MVP unsafe. US5 keeps
   the policy-facing behaviour and the proof (SC-005).
4. **Event emission lands in US4**, the first story with an acceptance scenario that needs it (US4.8). US9
   adds the live feed, the receiver and escalation on top.
5. **Namespace opt-out closes sessions in US2** (same code path as revocation, FR-028); US8 only verifies it.
6. **Metrics (FR-062) are in the Polish phase** because they span the API server and the controller.
7. **Not resolved here**: D-1 to D-9 are still unconfirmed by the PRD owners (plan.md Risks), the
   constitution is still the unfilled template, and the gate is versioned 1.39 while the tree is 1.38 (R-18)
   — T001 cannot pass `hack/verify-featuregates.sh` until the 1.39 cycle opens.

## Decisions made while implementing

Nobody was available to ask; these were decided during implementation and should be confirmed.

1. **Gate and API are versioned 1.38, not 1.39** (T001, T006). The tree is 1.38 and
   `hack/verify-featuregates.sh` rejects a future version; `introduced=1.38` on the API kinds for the same
   reason. Resolves the open point in decision 7 above.
2. **The `WorkloadAccess` mode also requires `access.k8s.io/v1alpha1` in `--runtime-config`** (T028); the API
   server refuses to start otherwise, with a message naming the flag.
3. **API server options live in a new file**, pkg/kubeapiserver/options/workloadaccess.go, rather than
   options.go (T017, T052). Besides the retention flag there are three recording bounds
   (`--workload-access-recording-max-{session,namespace,total}-bytes`).
4. **The controller is registered in cmd/kube-controller-manager/app/controller_descriptor.go** with its
   constructor in app/access.go, which is where descriptors live in this tree.
5. **Metadata-only updates of a request are left to RBAC**, with one exception added late:
   `metadata.ownerReferences` is refused on create and update. An owned request would be deleted by the
   garbage collector, whose wildcard role passes the retention check of T013 (FR-047).
6. **Refusals of main-resource updates are 422** (field errors from the strategy); the subresources use the
   403/409 codes of contracts/rest-api.md.
7. **A request that has run out but is not yet recorded as such rejects spec changes** — both an `Active`
   request past its expiration and a `Pending` one past the 24 h timeout — with the same message the approval
   subresource gives (US2.3, FR-015).
8. **`kube-workload-access` is created whenever the gate is on and the API is served**, also when the
   authorization mode is absent (data-model.md). Its opt-in label is not rejected; requests there are.
9. **Sessions on a target later removed from the grant keep running until the request ends** (spec, "Other
   assumptions"); only new sessions on that target are refused.
10. **The authorizer never denies.** When it has no opinion, its reason carries the refusal of the caller's
    most relevant request, so the RBAC 403 says why. A namespace admin without `nodeapproval` therefore gets
    the plain RBAC message, not the "delegated approvers" text (US7.2); changing that is a design question.
11. **Just-in-time sessions are WebSocket-only.** SPDY clients get the 400 of the contract; no session is
    registered for them. The stream proxy changes (T030, T031) have their tests in new files.
12. **A recording slot is reserved in full when a session opens**, so the default bounds (4Mi per session,
    64Mi per namespace) allow about 15 simultaneous sessions per namespace. Operators raise the bounds for
    more.
13. **Deleting a request with an open session also removes the chunks that session writes while closing**
    (found by T062; fix in pkg/kubeapiserver/workloadaccess/session).
14. **`grantcredential` does not check whether the authorization mode is configured.** With the gate on and
    the mode absent a credential can be issued that nothing accepts (FR-064 holds). Left as is; a 409 would be
    friendlier.
15. **API conventions.** The versioned types keep the value types of data-model.md, so
    hack/kube-api-linter/exceptions.yaml has entries for `optionalfields`, `nonpointerstructs` and
    `noreferences` on this group, the KCM configuration names are in api/api-rules/violation_exceptions.list,
    and `WorkloadAccessRequest` is exempt from `TestMemoryIdenticalConversion` (internal
    `durationSeconds` is a value, versioned is a pointer). Moving to pointer fields before beta needs a
    data-model change.
16. **T103 was run script by script**, not as `make update && make verify`: all code generators,
    feature-gate lists, OpenAPI spec and discovery, API compatibility fixtures, lint configuration; then
    gofmt, boilerplate (only the pre-existing `.specify/` scripts fail), import-boss, import aliases, feature
    gates, API groups, prerelease-lifecycle tags, field docs, and golangci-lint in strict mode on the
    feature's packages. Verify scripts that compare against a clean checkout (`verify-mocks`,
    `verify-codegen`, …) cannot run on uncommitted work; `verify-openapi-docs-urls` needs network.
17. **T091 needed no script change**: `FEATURE_GATES`, `RUNTIME_CONFIG` and `AUTHORIZATION_MODE` already pass
    through hack/local-up-cluster.sh. The node walk-through additionally needs
    `--workload-access-node-debug-image` on the controller manager.
18. **Integration harness** (T021) runs no kube-controller-manager, so it binds the
    `system:aggregate-to-{view,edit,admin}` roles directly. Consequences: the stalled-watch case of T051 is
    skipped there and covered by session/lifetime_test.go; timed `sev1` escalation (T097) is driven through
    `/status` and its timer is covered by pkg/controller/workloadaccess/escalation_test.go; removal of the
    node debugging pod (T089) is asserted as "deletion started", there being no kubelet.
19. **Storage fixtures** (T020): `SessionRecordingChunk` needs neither an entry nor an exemption, because it
    is not discoverable. The shared tests that create one of every resource now label their namespace as
    opted in, and `workloadaccesspolicies` is exempt from the generate-name test (it must be named `default`).
20. **e2e** (T100) declares the feature label `WorkloadAccess` in test/e2e/feature/feature.go: the gate alone
    does not give a cluster the runtime config, authorization mode and debug image the suite needs.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, package skeletons and switches that everything else hangs on

- [X] T001 Add feature gate `WorkloadAccessRequests` (alpha, default off, since 1.39 per R-18) in pkg/features/kube_features.go
- [X] T002 [P] Create versioned API package skeleton (doc.go with group name `access.k8s.io` and codegen tags, register.go) in staging/src/k8s.io/api/access/v1alpha1/, following staging/src/k8s.io/api/lifecycle/v1alpha1/
- [X] T003 [P] Create internal API package skeleton (doc.go, register.go, install/install.go, v1alpha1/doc.go, v1alpha1/register.go) in pkg/apis/access/, following pkg/apis/lifecycle/
- [X] T004 [P] Add `access.k8s.io/v1alpha1` to the group/version lists in hack/lib/init.sh
- [X] T005 [P] Add `cmdutil.FeatureGate` constant `KUBECTL_WORKLOAD_ACCESS` in staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go, create the empty `access` parent command in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go and register it behind the constant in staging/src/k8s.io/kubectl/pkg/cmd/alpha.go (contracts/kubectl-cli.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, validation, storage with every write rule, and gated roles. After this phase the
objects can be filed and changed but grant nothing.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Define versioned types in staging/src/k8s.io/api/access/v1alpha1/types.go for `WorkloadAccessRequest`, `WorkloadAccessPolicy`, `NodeAccessDelegation`, storage-only `SessionRecordingChunk`, and the subresource bodies `WorkloadAccessApproval`, `WorkloadAccessRevocation`, `WorkloadAccessCompletion`, `WorkloadAccessGrantCredential` (contracts/rest-api.md "Subresource bodies"). Field names, Go types and enum constants exactly as in data-model.md: WorkloadAccessRequest.spec.requester, WorkloadAccessRequest.spec.targets, WorkloadAccessRequest.spec.accessTypes, WorkloadAccessRequest.spec.durationSeconds, WorkloadAccessRequest.spec.sessionLimit, WorkloadAccessRequest.spec.reason, WorkloadAccessRequest.spec.incidentReference, WorkloadAccessRequest.spec.severity; every row of the WorkloadAccessRequest.status table (WorkloadAccessRequest.status.phase through WorkloadAccessRequest.status.conditions); Grant.targets, Grant.accessTypes, Grant.sessionLimit, Grant.expirationTime, Grant.generation; every row of the Session table (Session.id through Session.recording.bytes, including the Session.authMethod, Session.accessType, Session.endReason and Session.recording.state value sets); WorkloadAccessPolicy.spec.requireSessionLimit, WorkloadAccessPolicy.spec.maxSessionLimit, WorkloadAccessPolicy.spec.maxDurationSeconds, WorkloadAccessPolicy.spec.allowedAccessTypes, WorkloadAccessPolicy.spec.allowNodeTargets; NodeAccessDelegation.spec.namespaces, NodeAccessDelegation.spec.nodeSelector, NodeAccessDelegation.spec.approvers; SessionRecordingChunk.requestUID, SessionRecordingChunk.sessionID, SessionRecordingChunk.sequence, SessionRecordingChunk.final, SessionRecordingChunk.data. Short name `war`
- [X] T007 Mirror T006 as internal types in pkg/apis/access/types.go, register all kinds in pkg/apis/access/register.go and staging/src/k8s.io/api/access/v1alpha1/register.go, add defaulting in pkg/apis/access/v1alpha1/defaults.go (only the default stated in data-model.md WorkloadAccessRequest.spec.durationSeconds), add pkg/apis/access/fuzzer/fuzzer.go and list it in pkg/api/testing/fuzzer.go
- [X] T008 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, clientset, informers, listers and apply configurations for `access.k8s.io/v1alpha1`; confirm `make test WHAT=./pkg/api/testing` round-trips the new kinds (depends on T001–T007)
- [X] T009 Implement object validation in pkg/apis/access/validation/validation.go with table tests in pkg/apis/access/validation/validation_test.go, enforcing the "Rules" column of data-model.md for WorkloadAccessRequest.spec.targets, WorkloadAccessRequest.spec.accessTypes, WorkloadAccessRequest.spec.durationSeconds, WorkloadAccessRequest.spec.sessionLimit, WorkloadAccessRequest.spec.reason, WorkloadAccessRequest.spec.incidentReference, WorkloadAccessRequest.spec.severity; the list caps of WorkloadAccessRequest.status.approvals, WorkloadAccessRequest.status.sessions, WorkloadAccessRequest.status.grantCredentials, WorkloadAccessRequest.status.history; WorkloadAccessPolicy `metadata.name` (data-model.md "WorkloadAccessPolicy": must be `default`), WorkloadAccessPolicy.spec.maxSessionLimit, WorkloadAccessPolicy.spec.maxDurationSeconds, WorkloadAccessPolicy.spec.allowedAccessTypes, WorkloadAccessPolicy.spec.allowNodeTargets; NodeAccessDelegation.spec.namespaces, NodeAccessDelegation.spec.nodeSelector, NodeAccessDelegation.spec.approvers; SessionRecordingChunk.data; and the `message` bound of `WorkloadAccessApproval` from contracts/rest-api.md. Policy-dependent parts of WorkloadAccessRequest.spec.durationSeconds and WorkloadAccessRequest.spec.sessionLimit are left to T011. Every error names the field and the violated rule (FR-007)
- [X] T010 [P] Implement update classification in pkg/registry/access/workloadaccessrequest/classify.go with tests in classify_test.go in the same directory: classify a spec change per the table "Classification of an update against the current grants" in data-model.md, compute `grant := grant ∩ newSpec` for WorkloadAccessRequest.status.podGrant and WorkloadAccessRequest.status.nodeGrant (R-5; a removed-then-re-added target is an increase), and produce the field-level diff stored in WorkloadAccessRequest.status.history in the shape of contracts/recording-format.md "diff entries"
- [X] T011 [P] Implement write-time rule evaluation in pkg/registry/access/workloadaccessrequest/rules.go with tests in rules_test.go in the same directory, taking Namespace, WorkloadAccessPolicy and NodeAccessDelegation listers (R-12, R-13): the "Create-time rules" of data-model.md (opt-in label, reserved namespace `kube-workload-access`, policy satisfied — WorkloadAccessPolicy.spec.requireSessionLimit, WorkloadAccessPolicy.spec.maxSessionLimit, WorkloadAccessPolicy.spec.maxDurationSeconds, WorkloadAccessPolicy.spec.allowedAccessTypes, WorkloadAccessPolicy.spec.allowNodeTargets — and node targets enabled per the "Relationships" paragraph of NodeAccessDelegation). Each rejection names the rule and, for policy, the policy object (FR-007, US5.3, US8.2)
- [X] T012 Implement create/update/status/delete strategies in pkg/registry/access/workloadaccessrequest/strategy.go with tests in strategy_test.go in the same directory (depends on T009–T011). Create: set WorkloadAccessRequest.spec.requester from the authenticated caller, initialise WorkloadAccessRequest.status.phase, append a `Filed` entry to WorkloadAccessRequest.status.history, apply T011. Update: the "Update rules" of data-model.md (requester-only by username and recorded UID, never a `system:workload-access-grants` identity, not in a final phase, policy re-checked, the `activationTime + durationSeconds` rule), immutable WorkloadAccessRequest.spec.requester, status carried over except the grant shrink and `Changed` history entry from T010, history trimmed to its cap. Status: accept changes only to the controller-owned fields listed in R-16; everything else must be unchanged (FR-014). No `deletecollection`
- [X] T013 Implement REST storage for the request and its `status` subresource in pkg/registry/access/workloadaccessrequest/storage/storage.go with tests in storage_test.go in the same directory, including the delete rule of data-model.md "State transitions" (last bullet) and contracts/rest-api.md "`workloadaccessrequests` delete": when WorkloadAccessRequest.status.sessionCounter > 0 and retention has not passed, require cluster-wide `delete` on `workloadaccessrequests/recording` via an authorizer check with empty namespace, else the 403 text from the contract. Retention comes from the value wired in T017 (depends on T012)
- [X] T014 [P] Implement `WorkloadAccessPolicy` strategy and storage in pkg/registry/access/workloadaccesspolicy/strategy.go and pkg/registry/access/workloadaccesspolicy/storage/storage.go with strategy_test.go next to the strategy
- [X] T015 [P] Implement `NodeAccessDelegation` strategy and storage (cluster-scoped) in pkg/registry/access/nodeaccessdelegation/strategy.go and pkg/registry/access/nodeaccessdelegation/storage/storage.go with strategy_test.go next to the strategy
- [X] T016 Implement the gated `RESTStorageProvider` in pkg/registry/access/rest/storage_access.go: installs nothing unless the feature gate is on; hands the listers of T011 and the authorizer of T013 to the request storage (depends on T013–T015)
- [X] T017 Wire the group into kube-apiserver: storage provider and group version in pkg/controlplane/instance.go, group resources (`workloadaccessrequests`, `workloadaccesspolicies`, `nodeaccessdelegations`, `workloadaccessrecordingchunks`) in pkg/kubeapiserver/default_storage_factory_builder.go, group priority in cmd/kube-apiserver/app/aggregator.go, and the `--workload-access-recording-retention` option (decision 2) in pkg/kubeapiserver/options/options.go passed through to T016 (depends on T016)
- [X] T018 [P] Add gated bootstrap roles exactly as the "Roles" table of contracts/rbac-and-configuration.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (requester, recording-reviewer, node-approver, `admin` and `view` aggregation) and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go (workload-access controller, namespace-controller addition), plus the Role in `kube-workload-access` in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/namespace_policy.go; regenerate only the `*-featuregates.yaml` fixtures under plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/ and confirm the gate-off fixtures are byte-identical (FR-063)
- [X] T019 [P] Add table columns for the three kinds (request columns per contracts/kubectl-cli.md `access get`) in pkg/printers/internalversion/printers.go with cases in pkg/printers/internalversion/printers_test.go
- [X] T020 Add storage fixtures for the three served resources, and the exemption or seeding decision for the storage-only chunk resource (R-9 "Risk"), in test/integration/etcd/data.go; `make test-integration WHAT=./test/integration/etcd` passes with the gate off and on (depends on T017)
- [X] T021 Create the integration harness in test/integration/workloadaccess/main_test.go and test/integration/workloadaccess/framework_test.go: one or two API servers on one etcd with the gate, runtime config and a configurable authorization-mode list; a fake kubelet streaming endpoint for exec/attach/port-forward; helpers for per-user clients, opt-in label, policies and delegations (R-19; depends on T017)
- [X] T022 Add foundational integration tests in test/integration/workloadaccess/filing_test.go: requester identity cannot be set or changed by the client (FR-002); not-opted-in and reserved-namespace rejections; only the requester can update (US4.5); `/status` cannot write grants, approvals, sessions or credentials even with a wildcard role (FR-014); a filed request grants nothing (FR-008); gate off ⇒ group absent from discovery and roles absent (US8.1, SC-012) (depends on T018, T021)

**Checkpoint**: Foundation ready — objects exist with all write rules; no access is granted by anything yet

---

## Phase 3: User Story 1 - Request, approve and use time-bound access (Priority: P1) 🎯 MVP

**Goal**: A different human approves a request; the requester then uses plain `kubectl exec|attach|port-forward`
on covered pods until expiry; every such session is registered and recorded before data flows.

**Independent Test**: In an opted-in namespace where the engineer has no standing interactive access, file a
request, approve it as a second user, open a shell, wait for expiry, confirm the shell is closed and a new one
is refused (quickstart.md steps 1–6).

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement the approver identity check of R-11 (human, different person by username or non-empty UID, approver identity and time from context and server clock) in pkg/registry/access/workloadaccessrequest/storage/approver.go with approver_test.go next to it; refusal texts from contracts/rest-api.md "`approval` / `nodeapproval`"
- [X] T024 [P] [US1] Implement target identity and coverage in pkg/kubeapiserver/workloadaccess/coverage/coverage.go (lister-backed) and pkg/kubeapiserver/workloadaccess/coverage/live.go (quorum reads) with coverage_test.go next to them: resolve a target to the `uid` stored in data-model.md Grant.targets, and decide pod coverage for pod and workload targets per R-6 (UID at every owner hop and selector match; FR-027)
- [X] T025 [US1] Implement the `approval` subresource in pkg/registry/access/workloadaccessrequest/storage/approval.go with approval_test.go next to it, and register it in pkg/registry/access/workloadaccessrequest/storage/storage.go (depends on T023, T024): behaviour table of contracts/rest-api.md for a `Pending` request (generation precondition, final phase, missing target, namespace not opted in, deny, pod part only when node targets are present); on approve write WorkloadAccessRequest.status.podGrant (Grant.targets, Grant.accessTypes, Grant.sessionLimit, Grant.expirationTime, Grant.generation as defined in data-model.md), WorkloadAccessRequest.status.activationTime, WorkloadAccessRequest.status.phase, and append to WorkloadAccessRequest.status.approvals and WorkloadAccessRequest.status.history in the same write
- [X] T026 [P] [US1] Implement the decision holder and the handler-chain filter that installs it for pod connect requests in pkg/kubeapiserver/workloadaccess/decision/holder.go and pkg/kubeapiserver/workloadaccess/decision/filter.go with holder_test.go next to them (R-3)
- [X] T027 [US1] Implement the granting authorizer in plugin/pkg/auth/authorizer/workloadaccess/authorizer.go with authorizer_test.go next to it (depends on T024, T026): rules of R-2 — `Allow` only for the in-flight `create`/`get` on `pods/exec|attach|portforward` by the requester of an active, unexpired, covering request in an opted-in namespace, with the holder present and written; `NoOpinion` otherwise, including for SubjectAccessReviews; never `Deny`
- [X] T028 [US1] Add authorization mode `WorkloadAccess` in pkg/kubeapiserver/authorizer/modes/modes.go, build it in pkg/kubeapiserver/authorizer/config.go and pkg/kubeapiserver/authorizer/reload.go, and validate in pkg/kubeapiserver/options/authorization.go (with cases in authorization_test.go there) that it requires the feature gate and is the last entry, for both the flag and the `AuthorizationConfiguration` file (contracts/rbac-and-configuration.md "Enabling") (depends on T027)
- [X] T029 [US1] Wrap `BuildHandlerChainFunc` with the decision filter and add a readiness hook that waits for the feature's informers, only when the gate and the mode are on, in pkg/controlplane/apiserver/config.go (depends on T026, T028)
- [X] T030 [P] [US1] Export from staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go and staging/src/k8s.io/apiserver/pkg/util/proxy/streamtunnel.go what a recorder needs — per-stream taps for stdin/stdout/stderr/resize, a terminated port-forward tunnel with per-connection hooks, and a server-initiated close with a message on the error channel — without changing existing behaviour; extend streamtranslator_test.go and streamtunnel_test.go there
- [X] T031 [P] [US1] Implement the chunk store in pkg/kubeapiserver/workloadaccess/recorder/chunkstore.go with chunkstore_test.go next to it: create-only writes and ordered reads of `SessionRecordingChunk` through `storage.Interface` at the key layout of data-model.md "SessionRecordingChunk", honouring SessionRecordingChunk.sequence, SessionRecordingChunk.final and SessionRecordingChunk.data
- [X] T032 [US1] Implement the recorders in pkg/kubeapiserver/workloadaccess/recorder/asciicast.go, pkg/kubeapiserver/workloadaccess/recorder/portforward.go and pkg/kubeapiserver/workloadaccess/recorder/recorder.go with recorder_test.go next to them (depends on T030, T031): header and event encoding per contracts/recording-format.md (exec/attach stream events; port-forward metadata only, never payload), flush cadence and buffer of R-9, the exact per-session bound with the `RecordingLimitReached` end marker, and updates to Session.recording.state and Session.recording.bytes
- [X] T033 [US1] Implement session registration in pkg/kubeapiserver/workloadaccess/session/register.go with register_test.go next to it (depends on T024): the single `GuaranteedUpdate` of R-4 steps 1–7 with quorum reads — direct-caller identity only in this story — writing WorkloadAccessRequest.status.sessionCounter and a WorkloadAccessRequest.status.sessions entry (Session.id, Session.user, Session.authMethod, Session.target, Session.accessType, Session.apiServerID and the pod fields as defined in data-model.md), enforcing the cap of WorkloadAccessRequest.status.sessions and the effective limit defined at Grant.sessionLimit; candidate ordering of R-4; 503 + `Retry-After` on any read/write failure and the 403 texts of contracts/rest-api.md "Session endpoints" (FR-026, FR-029, FR-040, FR-041, FR-067)
- [X] T034 [US1] Implement session lifetime in pkg/kubeapiserver/workloadaccess/session/lifetime.go and end bookkeeping in pkg/kubeapiserver/workloadaccess/session/end.go with lifetime_test.go next to them (depends on T033): per-session cancel function, local timer on Grant.expirationTime, the 10 s quorum confirmation and 25 s `StateUnconfirmed` close of R-10, close message on the error channel, and retried write of Session.endTime and Session.endReason
- [X] T035 [US1] Implement the broker entry point in pkg/kubeapiserver/workloadaccess/session/broker.go with broker_test.go next to it (depends on T032–T034): register, then dial the kubelet, proxy through the recorder, and end the session; WebSocket-only with the 400 of contracts/rest-api.md for SPDY-only clients; no fallback to the plain proxy once the holder is set
- [X] T036 [US1] Branch `ExecREST`, `AttachREST` and `PortForwardREST.Connect` on the decision holder in pkg/registry/core/pod/rest/subresources.go (holder empty ⇒ existing path untouched; holder set ⇒ broker) and pass the broker in from pkg/registry/core/pod/storage/storage.go and pkg/controlplane/instance.go; add cases to pkg/registry/core/pod/rest/subresources_test.go (depends on T029, T035)
- [X] T037 [P] [US1] Create the controller in pkg/controller/workloadaccess/controller.go and pkg/controller/workloadaccess/expiry.go with controller_test.go next to them: record `Expired` with WorkloadAccessRequest.status.endTime and WorkloadAccessRequest.status.endReason when the grant has expired, and after 24 h pending (data-model.md "State transitions"); it has no code path that approves (R-14)
- [X] T038 [US1] Register the controller: name `workload-access-controller` in cmd/kube-controller-manager/names/controller_names.go, gated descriptor in cmd/kube-controller-manager/app/access.go listed in cmd/kube-controller-manager/app/controllermanager.go (and its expected-controllers test in controllermanager_test.go) (depends on T037)
- [X] T039 [P] [US1] Implement `kubectl alpha access request` (flags per contracts/kubectl-cli.md, including `--wait`) in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go with request_test.go next to it
- [X] T040 [P] [US1] Implement `kubectl alpha access get` in staging/src/k8s.io/kubectl/pkg/cmd/access/get.go and `access describe` in staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go backed by a `WorkloadAccessRequest` describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go (requester, reason, severity, targets, types, phase, approvals, expiry; cases in describe_test.go there)
- [X] T041 [P] [US1] Implement `kubectl alpha access approve` and `deny` (confirmation showing the reviewed content unless `-y`, sends the reviewed generation) in staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go with approve_test.go next to it
- [X] T042 [US1] Register the US1 subcommands in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go (depends on T039–T041)

### Tests for User Story 1

- [X] T043 [US1] Integration tests in test/integration/workloadaccess/lifecycle_test.go covering US1 scenarios 1–10 and data-model.md invariants 3 (session entry exists before the first byte is forwarded) and 4 (no approver equals the requester, with and without UIDs; FR-009, D-9); non-human approver rejected (FR-010); stale generation rejected (FR-013); pod target replaced by a same-named pod is not covered; a pod with a forged owner reference or matching labels only is not covered (FR-027); standing access is neither recorded nor limited when another authorizer allows (FR-024); a SubjectAccessReview does not see the grant (R-2)
- [X] T044 [P] [US1] Startup validation tests in test/integration/workloadaccess/startup_test.go: `WorkloadAccess` mode with the gate off fails; mode not last fails; mode absent with the gate on grants nothing (FR-064)

**Checkpoint**: MVP — request, approve, use, expire works end to end; every just-in-time session is registered and recorded

---

## Phase 4: User Story 2 - Revoke access and close the incident (Priority: P1)

**Goal**: Revocation by an approver, completion by the requester, deletion and opt-out each stop new sessions
at once and close open ones within 30 s; final states stay final.

**Independent Test**: With a session open under an active request, revoke it; the session closes within 30 s
and new sessions are refused (quickstart.md step 10).

### Implementation for User Story 2

- [X] T045 [P] [US2] Implement the `revocation` subresource in pkg/registry/access/workloadaccessrequest/storage/revocation.go with revocation_test.go next to it: contracts/rest-api.md "`revocation` / `completion`" (from `Pending` or `Active`, idempotent on final), setting WorkloadAccessRequest.status.phase, WorkloadAccessRequest.status.endTime, WorkloadAccessRequest.status.endReason and a WorkloadAccessRequest.status.history entry
- [X] T046 [P] [US2] Implement the `completion` subresource (caller must be the requester) in pkg/registry/access/workloadaccessrequest/storage/completion.go with completion_test.go next to it, same contract section and fields as T045
- [X] T047 [US2] Register both subresources in pkg/registry/access/workloadaccessrequest/storage/storage.go and pkg/registry/access/rest/storage_access.go (depends on T045, T046)
- [X] T048 [US2] Extend pkg/kubeapiserver/workloadaccess/session/lifetime.go (and lifetime_test.go) with the informer-driven cancellation of R-10: request revoked, in a final phase or deleted, and namespace opt-in label removed, each with the matching Session.endReason value from data-model.md
- [X] T049 [P] [US2] Implement `kubectl alpha access done` in staging/src/k8s.io/kubectl/pkg/cmd/access/done.go and `access revoke` in staging/src/k8s.io/kubectl/pkg/cmd/access/revoke.go, with done_test.go and revoke_test.go next to them
- [X] T050 [US2] Register `done` and `revoke` in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go (depends on T049)

### Tests for User Story 2

- [X] T051 [US2] Integration tests in test/integration/workloadaccess/revocation_test.go: the SC-006 test with two API servers (revoke through one, session open through the other: new sessions refused at once, open session closed within 30 s with the revocation message); completion by the requester has the same effect and by anyone else is refused; deleting an active request without sessions ends access; a stalled watch still closes the session through the quorum confirmation; US2.3 for update, approval and credential attempts on denied, revoked and expired requests (FR-015)

**Checkpoint**: US1 and US2 work together; access has an off switch

---

## Phase 5: User Story 3 - Every session is recorded and reviewable (Priority: P1)

**Goal**: Recordings are bounded, complete or explicitly marked, readable only with the reviewer permission,
replayable with timing, immutable, and removed with the request after retention.

**Independent Test**: Open two sessions under one request with distinguishable commands; a reviewer replays
each separately; a read-only user sees the session list but no contents (quickstart.md steps 11–14).

### Implementation for User Story 3

- [X] T052 [P] [US3] Add kube-apiserver flags `--workload-access-recording-max-session-bytes`, `--workload-access-recording-max-namespace-bytes`, `--workload-access-recording-max-total-bytes` with the defaults of contracts/rbac-and-configuration.md "Flags" in pkg/kubeapiserver/options/options.go and pass them to the broker in pkg/controlplane/instance.go
- [X] T053 [US3] Implement namespace and cluster recording capacity accounting in pkg/kubeapiserver/workloadaccess/recorder/bounds.go with bounds_test.go next to it (usage from session entries as described in R-9 "Bounds") and call it from step 6 of pkg/kubeapiserver/workloadaccess/session/register.go with the 403 text of contracts/rest-api.md (depends on T052)
- [X] T054 [US3] Implement back-pressure and storage-failure handling in pkg/kubeapiserver/workloadaccess/recorder/recorder.go (and recorder_test.go): the 5 s bound of R-9, session closed with the cause named, Session.recording.state and Session.endReason set to the matching values of data-model.md, and the `RecordingStorageAvailable` condition of WorkloadAccessRequest.status.conditions; a healthy stream is never delayed by flushing (FR-042)
- [X] T055 [P] [US3] Implement the `recording` subresource in pkg/registry/access/workloadaccessrequest/storage/recording.go with recording_test.go next to it and register it in pkg/registry/access/workloadaccessrequest/storage/storage.go: contracts/rest-api.md "`recording`" (`session` query, `application/x-ndjson` stream, 404, `X-Recording-State` header)
- [X] T056 [US3] Delete the request's recording chunks in the delete path of pkg/registry/access/workloadaccessrequest/storage/storage.go (after the retention rule of T013 has allowed the delete), with a case in storage_test.go there
- [X] T057 [P] [US3] Add broker audit annotations (`access.k8s.io/request`, `request-uid`, `session-id`, `approvers`, `auth-method`) to the session's pod request in pkg/kubeapiserver/workloadaccess/session/broker.go (and broker_test.go) per R-15 (FR-061)
- [X] T058 [P] [US3] Implement retention in pkg/controller/workloadaccess/retention.go with retention_test.go next to it: delete requests whose WorkloadAccessRequest.status.endTime plus retention has passed; add `--workload-access-recording-retention` in cmd/kube-controller-manager/app/options/workloadaccesscontroller.go and the controller configuration it fills (following cmd/kube-controller-manager/app/options/evictionrequestcontroller.go and pkg/controller/evictionrequest/config/)
- [X] T059 [P] [US3] Implement interrupted-session handling in pkg/controller/workloadaccess/interrupted.go with interrupted_test.go next to it: when the API server identity Lease named by Session.apiServerID is gone, close the entry through `/status` with the `Interrupted` and `Incomplete` values of Session.endReason and Session.recording.state
- [X] T060 [P] [US3] Implement `kubectl alpha access replay` (original timing, `--session`, `--no-timing`, handles exec/attach and port-forward formats of contracts/recording-format.md, warns on `X-Recording-State`) in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go with replay_test.go next to it, and register it in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go
- [X] T061 [P] [US3] Add the session list (id, user, target, type, auth method, start/end, end reason, recording state) to the describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go and to `access get NAME` output in staging/src/k8s.io/kubectl/pkg/cmd/access/get.go

### Tests for User Story 3

- [X] T062 [US3] Integration tests in test/integration/workloadaccess/recording_test.go: US3 scenarios 1–8; the SC-004 test (many sessions started at the same instant each have a distinct, complete recording); the SC-008 test (a `view`-only user reads the request and session list and 0 bytes of recording; reviewer role and `admin` can read); port-forward recording has no payload; per-session limit closes the session with `RecordingLimitReached`; namespace limit refuses registration; chunk-store failure closes the session and marks the gap; no REST verb can create, change or delete a chunk or a session entry; delete with sessions is refused for `admin` and the requester before retention and allowed for the holder of cluster-wide `delete` on `…/recording` (FR-047); retention cleanup removes request and chunks

**Checkpoint**: All P1 stories done — the regulated-partner baseline (G1, G2, G4)

---

## Phase 6: User Story 4 - Adjust a request as the incident changes shape (Priority: P2)

**Goal**: Reductions apply at once; increases wait for a second person while existing access and open sessions
continue; approvers see approved versus proposed; every change is visible as an event.

**Independent Test**: With an active request and an open session, add a target and extend the duration; the
session continues, the new target is refused until someone else approves, then allowed (quickstart.md steps 7–9).

### Implementation for User Story 4

- [X] T063 [US4] Extend pkg/registry/access/workloadaccessrequest/storage/approval.go (and approval_test.go) to change approvals on an `Active` request: grant := current spec at the reviewed generation with Grant.expirationTime recomputed from WorkloadAccessRequest.status.activationTime as defined in data-model.md, `ChangeApproved` history type, approver appended alongside earlier ones in WorkloadAccessRequest.status.approvals; a denial on `Active` is recorded and leaves grants untouched (contracts/rest-api.md)
- [X] T064 [US4] Re-arm the expiry timer when Grant.expirationTime moves, and confirm no change, pending or approved, cancels a session whose target is still covered, in pkg/kubeapiserver/workloadaccess/session/lifetime.go (and lifetime_test.go) (FR-019; spec.md "Other assumptions" for sessions on removed targets)
- [X] T065 [P] [US4] Add the approved-versus-proposed field-by-field diff and the history list to the describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go, the PENDING-CHANGE column to pkg/printers/internalversion/printers.go, and the diff to the `approve`/`deny` confirmation in staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go (FR-021)
- [X] T066 [P] [US4] Implement `kubectl alpha access update` (flags per contracts/kubectl-cli.md; prints which parts took effect and which await approval) in staging/src/k8s.io/kubectl/pkg/cmd/access/update.go with update_test.go next to it, and register it in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go
- [X] T067 [P] [US4] Implement the announcer in pkg/controller/workloadaccess/announce.go with announce_test.go next to it: one Event (`reason` = `WorkloadAccess<type>`, message and diff text per contracts/recording-format.md) for each WorkloadAccessRequest.status.history entry above WorkloadAccessRequest.status.announcedSequence, then advance the marker through `/status`; append the `Expired` history entry in pkg/controller/workloadaccess/expiry.go

### Tests for User Story 4

- [X] T068 [US4] Integration tests in test/integration/workloadaccess/change_test.go: US4 scenarios 1–8; data-model.md invariant 1 (grants ⊆ something a non-requester human approved and ⊆ current spec, across random sequences of add/remove/extend/approve) and invariant 5 (expiration never beyond activation + 8 h, nor the policy maximum, over repeated extensions; FR-020); remove-then-re-add needs approval; the requester cannot approve their own change; reason/incident/severity edits need no approval and change no access

**Checkpoint**: Requests can evolve without weakening the approval rule (D-1)

---

## Phase 7: User Story 5 - Limit a request to a fixed number of sessions (Priority: P2)

**Goal**: A session limit holds under any concurrency and any number of API servers, and a namespace policy
can require one.

**Independent Test**: With a limit of 1, launch many simultaneous attempts from several clients; exactly one opens.

### Implementation for User Story 5

- [X] T069 [P] [US5] Show the session limit and sessions used (`used/limit`, or `used` when unlimited) in the SESSIONS column of pkg/printers/internalversion/printers.go and in the describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go, including a pending raise or removal of data-model.md WorkloadAccessRequest.spec.sessionLimit against the approved Grant.sessionLimit
- [X] T070 [US5] Add a `WorkloadAccessPolicy` describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go (with a case in describe_test.go there) so approvers can see why a request without a limit was rejected

### Tests for User Story 5

- [X] T071 [US5] Integration tests in test/integration/workloadaccess/sessionlimit_test.go: the SC-005 test (limit 1, at least 100 simultaneous attempts split across two API servers on one etcd and across direct and repeated clients: exactly one session, the rest get `session limit 1 reached`); limit N opens exactly N; data-model.md invariant 2 (`len(sessions) == sessionCounter ≤ min(effective limit, 256)`) checked after every run; policy with WorkloadAccessPolicy.spec.requireSessionLimit rejects a request without a limit and names the policy (US5.3); WorkloadAccessPolicy.spec.maxSessionLimit enforced at create and update; lowering the limit applies at once, raising or removing it needs approval (US5.4); overlapping requests count per request and the unlimited one is tried first (R-4)

**Checkpoint**: "One approval = one session" is provable

---

## Phase 8: User Story 6 - Terminal service acts for an engineer (Priority: P2)

**Goal**: The requester mints a credential that a terminal service can use only to open sessions under that
request, checked against the live request every time.

**Independent Test**: Mint a credential for an active request, open a session with it from a separate client,
revoke the request, confirm the credential is refused (quickstart.md "Grant credential").

### Implementation for User Story 6

- [X] T072 [P] [US6] Implement the token format, minting and verification in pkg/kubeapiserver/workloadaccess/credential/token.go with token_test.go next to it, per data-model.md "Grant credential (wire form)": prefix, encoded reference, 32 random bytes, and the `secretHash` stored in WorkloadAccessRequest.status.grantCredentials; constant-time comparison
- [X] T073 [US6] Implement the `grantcredential` subresource in pkg/registry/access/workloadaccessrequest/storage/grantcredential.go with grantcredential_test.go next to it and register it in pkg/registry/access/workloadaccessrequest/storage/storage.go (depends on T072): contracts/rest-api.md "`grantcredential`" (requester only, never a grant-credential identity, `Active` and unexpired, the cap of WorkloadAccessRequest.status.grantCredentials), token returned once and never stored
- [X] T074 [US6] Implement the token authenticator in plugin/pkg/auth/authenticator/token/workloadaccess/authenticator.go with authenticator_test.go next to it (depends on T072): handles only the reserved prefix, yields the identity of data-model.md "Grant credential (wire form)" (user, group, extra keys), one rate-limited live read on cache miss (R-8 "Known limitation"), 401 for malformed, unknown or ended credentials
- [X] T075 [US6] Install the authenticator only when the gate is on and the `WorkloadAccess` mode is configured in pkg/kubeapiserver/authenticator/config.go and pkg/kubeapiserver/options/authentication.go (depends on T074)
- [X] T076 [P] [US6] Implement the restricting authorizer in plugin/pkg/auth/authorizer/workloadaccess/restrict.go with restrict_test.go next to it: `Deny` for every action by group `system:workload-access-grants` except `create`/`get` on `pods/exec|attach|portforward`, `NoOpinion` there (R-8); prepend it to the chain in pkg/kubeapiserver/authorizer/config.go and pkg/kubeapiserver/authorizer/reload.go whenever the `WorkloadAccess` mode is configured
- [X] T077 [US6] Extend plugin/pkg/auth/authorizer/workloadaccess/authorizer.go (and authorizer_test.go) to allow a grant-credential identity only for pods covered by the request named in its extra keys (depends on T076)
- [X] T078 [US6] Extend step 2 of pkg/kubeapiserver/workloadaccess/session/register.go (and register_test.go) to verify a presented credential against WorkloadAccessRequest.status.grantCredentials in the same transaction and set Session.authMethod and Session.credentialID as defined in data-model.md; extend pkg/registry/core/pod/rest/subresources.go to refuse a grant-credential caller when the holder is empty (R-3); add `auth-method` to the audit annotations
- [X] T079 [P] [US6] Implement `kubectl alpha access credential` (token on stdout only) in staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go with credential_test.go next to it, and register it in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go

### Tests for User Story 6

- [X] T080 [US6] Integration tests in test/integration/workloadaccess/credential_test.go: US6 scenarios 1–6; the SC-009 test (with the credential, try get/list/watch on core and `access.k8s.io` resources, create/update/approve/revoke/complete on requests, `grantcredential`, discovery, `selfsubjectreviews`, `selfsubjectaccessreviews`, impersonation headers and a session under a different request: all refused); credential refused from the moment of revocation, expiry, target removal and type removal; keeps working after an approved extension without reissue (FR-052); a service-account JWT is not accepted as a grant credential and the token is not accepted by any other authenticator (FR-053); the ninth credential is refused; credential sessions count against the session limit and are recorded; issuance appears in the audit log (FR-054)

**Checkpoint**: Web-console flow works without widening anyone's permissions (D-4)

---

## Phase 9: User Story 7 - Node-level access for node incidents (Priority: P3)

**Goal**: Node targets need a cluster-operator delegation and a separate node approval; the debugging pod
lives where no namespace user can reach it and is removed when the request ends.

**Independent Test**: File a node request, approve it as an authorised node approver, open a shell on the node,
end the request; the debugging pod is gone and no other namespace user could reach it (quickstart.md "Node target").

### Implementation for User Story 7

- [X] T081 [P] [US7] Create the `kube-workload-access` namespace with the label of data-model.md "Other persisted state" when the gate is on, in pkg/controlplane/controller/systemnamespaces/system_namespaces_controller.go (case in system_namespaces_controller_test.go there) and pkg/controlplane/instance.go
- [X] T082 [P] [US7] Implement delegation lookup in pkg/registry/access/workloadaccessrequest/storage/delegation.go with delegation_test.go next to it: for a (namespace, node), whether it is enabled and who the delegated approvers are, per the "Relationships" paragraph of data-model.md "NodeAccessDelegation" (NodeAccessDelegation.spec.namespaces, NodeAccessDelegation.spec.nodeSelector, NodeAccessDelegation.spec.approvers; users and groups)
- [X] T083 [US7] Implement the `nodeapproval` subresource in pkg/registry/access/workloadaccessrequest/storage/nodeapproval.go with nodeapproval_test.go next to it and register it in pkg/registry/access/workloadaccessrequest/storage/storage.go (depends on T082): R-7 acceptance rule (delegated approver, or `create` on `…/nodeapproval` cluster-wide via an authorizer check with empty namespace), the checks of T023, the 403 text of contracts/rest-api.md listing delegated approvers, writing WorkloadAccessRequest.status.nodeGrant with node UIDs in Grant.targets, and the node-only denial rule of data-model.md "State transitions"
- [X] T084 [US7] Implement node debugging pods in pkg/controller/workloadaccess/nodeenv.go with nodeenv_test.go next to it: for each granted node target create the fixed pod of R-7 in `kube-workload-access` with the labels of data-model.md "Other persisted state" and `activeDeadlineSeconds` from the grant; maintain WorkloadAccessRequest.status.nodeEnvironments and the `NodeEnvironmentReady` condition of WorkloadAccessRequest.status.conditions; delete the pod when the request ends or the node target leaves the grant (FR-038); add `--workload-access-node-debug-image` and `--workload-access-node-debug-profile` in cmd/kube-controller-manager/app/options/workloadaccesscontroller.go, with the unset-image condition of contracts/rbac-and-configuration.md
- [X] T085 [US7] Extend coverage for node targets in pkg/kubeapiserver/workloadaccess/coverage/coverage.go and pkg/kubeapiserver/workloadaccess/coverage/live.go (and coverage_test.go): a pod in `kube-workload-access` is covered only when it is the pod recorded in WorkloadAccessRequest.status.nodeEnvironments by name and UID for a node in WorkloadAccessRequest.status.nodeGrant (R-6)
- [X] T086 [US7] Extend plugin/pkg/auth/authorizer/workloadaccess/authorizer.go and pkg/kubeapiserver/workloadaccess/session/register.go (and their tests) for node sessions: `exec`/`attach` only, request found through the debugging pod's request labels, opt-in checked on the request's namespace, and a delegation must still cover (namespace, node) at session open (R-7) (depends on T085)
- [X] T087 [P] [US7] Add `--nodes` to `approve`/`deny` in staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go, implement `kubectl alpha access shell` in staging/src/k8s.io/kubectl/pkg/cmd/access/shell.go with shell_test.go next to it, register it in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go, and show node environments and "node part awaits node approval" in the describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go
- [X] T088 [US7] Add table columns and a describer for `NodeAccessDelegation` in pkg/printers/internalversion/printers.go and staging/src/k8s.io/kubectl/pkg/describe/describe.go

### Tests for User Story 7

- [X] T089 [US7] Integration tests in test/integration/workloadaccess/node_test.go: US7 scenarios 1–8; the SC-007 test (a namespace `admin` alone tries: `approval` and `nodeapproval` on node targets with and without pods on the node, binding `workload-access-node-approver`, creating or editing a `NodeAccessDelegation`, setting WorkloadAccessPolicy.spec.allowNodeTargets to `true`, exec/attach/get/patch/delete/ephemeral-container on the debugging pod, creating pods or requests in `kube-workload-access`, opting that namespace in, naming the debugging pod as a pod target, and using a request from another namespace: none yields host-level or cross-namespace access); `system:` names in NodeAccessDelegation.spec.approvers rejected; a delegation removed after approval refuses new node sessions; pod-security admission in the team namespace is unchanged (FR-037); pod removed within the FR-028 bound after revoke and expiry

**Checkpoint**: Node access works without handing host privilege to namespace admins (D-3)

---

## Phase 10: User Story 8 - Operators enable the feature and teams set policy (Priority: P3)

**Goal**: Off by default with no difference; four explicit switches to enable; namespace policy can only tighten.

**Independent Test**: With the feature off nothing changes. Turn it on, opt in one namespace, set a policy;
requests violating it are rejected at filing and at update.

### Implementation for User Story 8

- [X] T090 [P] [US8] Add `WorkloadAccessPolicy` table columns in pkg/printers/internalversion/printers.go, and print the effective limits (cluster-wide limit versus policy) in `kubectl alpha access request` rejections and in `access describe` in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go and staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go
- [X] T091 [P] [US8] Support the feature in hack/local-up-cluster.sh for the invocation shown in quickstart.md section 2 (`FEATURE_GATES`, `RUNTIME_CONFIG`, `AUTHORIZATION_MODE=Node,RBAC,WorkloadAccess`), changing the script only where that invocation does not already work

### Tests for User Story 8

- [X] T092 [US8] Integration tests in test/integration/workloadaccess/policy_test.go: US8 scenarios 2–4; each field of data-model.md "WorkloadAccessPolicy" (WorkloadAccessPolicy.spec.requireSessionLimit, WorkloadAccessPolicy.spec.maxSessionLimit, WorkloadAccessPolicy.spec.maxDurationSeconds, WorkloadAccessPolicy.spec.allowedAccessTypes, WorkloadAccessPolicy.spec.allowNodeTargets) enforced at create and at update with the limit named; no policy value loosens a cluster-wide limit or enables node targets; a policy change does not alter existing grants (FR-057); only a policy named `default` is accepted; a namespace `admin` cannot set the opt-in label (FR-025); opt-in removed ⇒ new sessions refused, open sessions closed within 30 s, requests kept
- [X] T093 [P] [US8] Integration tests in test/integration/workloadaccess/gateoff_test.go for the SC-012 parity (US8.1): with the gate off — and separately with the gate on but the mode absent — pod connect requests take the unchanged path, no grant credential authenticates, the system namespace and controller are absent, stored requests grant nothing and are neither deleted nor altered, and they are readable again once the gate is back on (spec.md edge case "Feature turned off after use")

**Checkpoint**: Rollout story is verifiable

---

## Phase 11: User Story 9 - Follow the incident and get notified (Priority: P3)

**Goal**: A live feed of request events, the same events to an optional receiver, and repeated escalation of
unanswered `sev1` requests that never grants access.

**Independent Test**: File, change, approve and revoke a request while watching the feed and a test receiver;
each step appears in both. Leave a `sev1` request unanswered for 10 minutes; an escalation appears and the
request is still pending.

### Implementation for User Story 9

- [X] T094 [P] [US9] Implement the notifier in pkg/controller/workloadaccess/notifier.go with notifier_test.go next to it and call it from pkg/controller/workloadaccess/announce.go: payload of contracts/recording-format.md "Notification payload" (never session contents, recording data, credentials or hashes), bounded queue, 5 s timeout, failures only counted (R-14); add `--workload-access-notification-kubeconfig` in cmd/kube-controller-manager/app/options/workloadaccesscontroller.go
- [X] T095 [P] [US9] Implement escalation in pkg/controller/workloadaccess/escalation.go with escalation_test.go next to it: for a `Pending` request whose WorkloadAccessRequest.spec.severity is `sev1`, append an `Escalated` entry to WorkloadAccessRequest.status.history 10 minutes after filing and every 10 minutes after WorkloadAccessRequest.status.lastEscalationTime; it changes no other field (FR-060, D-2)
- [X] T096 [P] [US9] Implement `kubectl alpha access watch` (events and request changes in the namespace, optionally one request) in staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go with watch_test.go next to it, and register it in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go

### Tests for User Story 9

- [X] T097 [US9] Integration tests in test/integration/workloadaccess/notification_test.go running the controller against the harness: US9 scenarios 1–4 with a test receiver (each of `Filed`, `Changed`, `Approved`, `ChangeApproved`, `Denied`, `Revoked`, `Completed`, `Expired`, `Escalated` appears as an Event and a notification with the same sequence); receiver down ⇒ request handling and sessions unaffected; controller restart re-announces from WorkloadAccessRequest.status.announcedSequence without loss; and the SC-003 test: across `approval`, `nodeapproval`, `/status`, main-resource update, controller sync and an unanswered `sev1` left past several escalations with a fake clock, no request becomes active and no grant grows without a human other than the requester

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Things that span stories, and the final gates

- [X] T098 [P] Add API server metrics `apiserver_workload_access_sessions_open`, `apiserver_workload_access_session_requests_total{access_type,auth_method,result}`, `apiserver_workload_access_recording_bytes_total` (ALPHA) in pkg/kubeapiserver/workloadaccess/session/metrics.go and call them from broker.go and register.go there (R-15, FR-062)
- [X] T099 [P] Add controller metrics `workload_access_requests_total{outcome}`, `workload_access_approval_duration_seconds` and a notification-failure counter (ALPHA) in pkg/controller/workloadaccess/metrics.go (R-15, FR-062)
- [X] T100 [P] Add the e2e suite in test/e2e/auth/workload_access.go, tagged with the feature gate (declare it in test/e2e/feature/feature.go if a feature label is needed): real-kubelet exec/attach/port-forward under a request, replay, revocation closing a live shell, and a node debugging pod's creation and removal (R-19)
- [X] T101 [P] Audit test in test/integration/workloadaccess/audit_test.go: the audit log contains filing, approval, denial, change, change-approval, revocation, credential issuance and each session's start and end, with the session entries carrying the request and approver annotations (FR-061)
- [X] T102 Review every refusal message produced by the feature against contracts/rest-api.md and FR-067 (specific reason plus next step) and fix divergences in pkg/registry/access/ and pkg/kubeapiserver/workloadaccess/
- [X] T103 Run `make update`, then `make verify`; fix what they report without hand-editing generated files (api/, test/compatibility_lifecycle/reference/, client-go, OpenAPI)
- [ ] T104 Run quickstart.md section 1 (all automated checks) and section 2 (manual walk-through on `hack/local-up-cluster.sh`), and record any step whose result differs from the "Expected" column as a defect against the owning task
  - Section 1 was run and passes (implementation decision 16 lists what `make verify` could not check in an uncommitted tree). Section 2 was **not** run: `hack/local-up-cluster.sh` needs root and a CRI runtime, neither available where this was implemented. The task stays open until someone walks through section 2; the same applies to executing the T100 e2e suite, which only compiles and lists its specs here.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 is subject to the 1.39 caveat in decision 7.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories. Internal order: T006 → T007 → T008 →
  T009; then T010, T011, T014, T015, T018, T019 in parallel; T012 → T013 → T016 → T017 → T020, T021 → T022.
- **US1 (Phase 3)**: Depends on Foundational. Everything after it depends on US1, because US1 builds the
  approval, authorizer and session broker that the other stories extend.
- **Polish (Phase 12)**: T098 needs US1; T099 needs US1 (and US9 for the failure counter); T100 needs US3 and
  US7; T101 needs US6; T102–T104 need every story being shipped.

### User Story Dependencies

```text
Foundational ─▶ US1 ─┬▶ US2 ─┬▶ US8 (opt-out test needs US2's cancellation)
                     │       └▶ US7 (pod removal on revoke)
                     ├▶ US3 ─▶ (US6 audit annotation; T100 e2e replay)
                     ├▶ US4 ─▶ US9 (announcer from T067)
                     ├▶ US5
                     └▶ US6
```

- **US1 (P1)**: Foundational only.
- **US2 (P1)**: US1. Independent of US3–US9.
- **US3 (P1)**: US1 (extends the recorder and broker). Independent of US2 except that T062's retention cases
  end requests through revocation when US2 is present, and through expiry otherwise.
- **US4 (P2)**: US1. T067 (announcer) is reused by US9.
- **US5 (P2)**: US1 only (enforcement already lives in T033; decision 3).
- **US6 (P2)**: US1; T080's revocation cases need US2; T078 touches the audit annotations of T057 (US3) if present.
- **US7 (P3)**: US1 and US2. T083 shares the approver checks of T023.
- **US8 (P3)**: US1 and US2. T092's node-target case needs US7; skip that case if US7 is not shipped.
- **US9 (P3)**: US4 (T067). The SC-003 test in T097 covers `nodeapproval` only when US7 is present.

### Within Each User Story

- Registry and shared packages before the handlers that call them; handlers before wiring; wiring before
  integration tests.
- Tasks that name the same file are sequential even across stories — notably
  pkg/registry/access/workloadaccessrequest/storage/storage.go, pkg/kubeapiserver/workloadaccess/session/register.go,
  pkg/kubeapiserver/workloadaccess/session/lifetime.go, plugin/pkg/auth/authorizer/workloadaccess/authorizer.go,
  staging/src/k8s.io/kubectl/pkg/describe/describe.go, pkg/printers/internalversion/printers.go and
  staging/src/k8s.io/kubectl/pkg/cmd/access/access.go. `[P]` is only valid inside a phase when stories run
  one at a time; stories run in parallel must coordinate on these files.
- Each story's integration test task is its exit gate.

### Parallel Opportunities

- Phase 1: T002–T005 together after (or alongside) T001.
- Phase 2: T010, T011, T014, T015, T018, T019 together once T009 is done.
- US1: T023, T024, T026, T030, T031, T037 together; then T039–T041 together at any point.
- After US1: US2, US3, US4, US5 and US6 can be staffed in parallel, subject to the shared files above.
- Polish: T098–T101 together.

---

## Parallel Example: User Story 1

```bash
# Independent building blocks, different packages:
Task: "T023 approver identity check in pkg/registry/access/workloadaccessrequest/storage/approver.go"
Task: "T024 coverage resolver in pkg/kubeapiserver/workloadaccess/coverage/"
Task: "T026 decision holder and filter in pkg/kubeapiserver/workloadaccess/decision/"
Task: "T030 export stream taps in staging/src/k8s.io/apiserver/pkg/util/proxy/"
Task: "T031 chunk store in pkg/kubeapiserver/workloadaccess/recorder/chunkstore.go"
Task: "T037 controller skeleton and expiry in pkg/controller/workloadaccess/"

# kubectl commands, one file each:
Task: "T039 access request in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go"
Task: "T040 access get/describe in staging/src/k8s.io/kubectl/pkg/cmd/access/get.go, describe.go"
Task: "T041 access approve/deny in staging/src/k8s.io/kubectl/pkg/cmd/access/approve.go"
```

## Parallel Example: User Story 3

```bash
Task: "T055 recording subresource in pkg/registry/access/workloadaccessrequest/storage/recording.go"
Task: "T058 retention in pkg/controller/workloadaccess/retention.go"
Task: "T059 interrupted sessions in pkg/controller/workloadaccess/interrupted.go"
Task: "T060 access replay in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go"
```

## Parallel Example: User Story 6

```bash
Task: "T072 token format in pkg/kubeapiserver/workloadaccess/credential/token.go"
Task: "T076 restricting authorizer in plugin/pkg/auth/authorizer/workloadaccess/restrict.go"
Task: "T079 access credential in staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: T043 and T044 pass; quickstart.md steps 1–6 by hand
5. This is a demo-able slice, not a shippable alpha: without US2 there is no off switch and without US3
   recordings exist but cannot be read, bounded per namespace or cleaned up. The smallest slice that meets
   G1, G2 and G4 is US1 + US2 + US3 (all P1).

### Incremental Delivery

1. Setup + Foundational → objects exist, grant nothing
2. US1 → request/approve/use/expire (MVP demo)
3. US2 → revocation; US3 → review, bounds, retention → **alpha baseline**
4. US4, US5, US6 (P2) in any order
5. US7, US8, US9 (P3); US7 last-but-not-least because it carries the most risk
6. Polish, `make verify`, quickstart

Each slice lands as its own reviewable pull request series; within a slice, squash fixes into the commit they fix.

### Parallel Team Strategy

1. Everyone on Setup + Foundational (API review happens here; T006 is the item to get reviewed first)
2. US1 by two or three people along the lines of the parallel example (registry / authorizer+filter /
   broker+recorder / kubectl)
3. After US1: one owner each for US2, US3, US4+US5, US6; the owners of register.go, lifetime.go and
   storage.go changes sequence their merges
4. US7 after US2; US8 and US9 alongside

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- data-model.md is the source for field rules; tasks cite `Entity.field` instead of repeating the rule
- Test names should make the mapping findable: include the SC or invariant number in the test name for
  SC-003, SC-004, SC-005, SC-006, SC-007, SC-008, SC-009, SC-012 and invariants 1–5
- SC-001 (system share under 5 s), SC-010, SC-011 and SC-013 are measured in use, not by a task here; T043
  and T071 exercise the session-start path SC-001 depends on
- No task writes documentation outside this repository; the operator guidance in
  contracts/rbac-and-configuration.md is a website follow-up
- Commit after each task or logical group; no `Co-authored-by`, `@mentions` or `fixes #` in commit messages
  (AGENTS.md)
- Stop at any checkpoint to validate the story independently
