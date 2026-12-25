---

description: "Task list for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `/specs/001-jit-workload-access/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1-R20), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included, because plan.md's test strategy requires them. Tests sit in the same PR as the code they cover.

**Organization**: Grouped by user story. [Mapping to the plan's PRs](#mapping-to-pull-requests) is at the end.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task in the same group)
- **[Story]**: User story from spec.md
- A reference like `data-model.md: Entity.field` means that document defines the field's rules. They are not repeated here.
- `Request`, `Recording`, `Chunk` and `Policy` in prose mean the `WorkloadAccess*` resources.

## Path Conventions and rules for every task

- Paths are relative to the repository root. The newest comparable feature, `lifecycle.k8s.io` (`pkg/apis/lifecycle`, `pkg/registry/lifecycle`, `pkg/controller/evictionrequest`), is the pattern to copy.
- Never hand-edit generated files (`zz_generated.*`, `generated.pb.go`, client-go clients, OpenAPI). Run `make update` and commit the output separately.
- Never run `go mod tidy`. No new third-party modules are needed.
- Code under `staging/src/k8s.io/` must not import `k8s.io/kubernetes`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- With the `WorkloadAccessRequests` gate off, every task must leave behavior unchanged.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Declare the feature and its API group

- [X] T001 Add the `WorkloadAccessRequests` feature gate (Alpha, default false, 1.39) to `pkg/features/kube_features.go`
- [X] T002 [P] Add `access.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Generic hooks, API types, shared identity and scope code, and recording storage. Recording storage is here, not in US2, because no session may open without a recording (FR-034).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Generic apiserver hooks (plan PR 1)

- [X] T003 [P] Add `WithImpersonator`/`ImpersonatorFrom` in `staging/src/k8s.io/apiserver/pkg/endpoints/request/context.go`; set it in `impersonation.go` and `constrained_impersonation.go` under `staging/src/k8s.io/apiserver/pkg/endpoints/filters/impersonation/`. Test in the matching `_test.go` files that it is set with auditing off and cannot come from a header (R10)
- [X] T004 [P] Add a "state temporarily unavailable" sentinel error in `staging/src/k8s.io/apiserver/pkg/endpoints/request/unavailable.go`; make `authentication.go` and `authorization.go` in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/` return 503 with `Retry-After: 1` when `errors.Is` matches it, including inside an `Aggregate`. Test that other errors still give 401 and 500 (R14)
- [X] T005 [P] Add a registration point for resources whose request and response bodies are never logged in `staging/src/k8s.io/apiserver/pkg/audit/request.go`, applied in `LogRequestObject`, `LogRequestPatch` and `LogResponseObject`. Test at `RequestResponse` level in `request_test.go` (R17)
- [X] T006 [P] Add an optional stream-wrapping hook to `StreamTranslatorHandler` in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`, no-op when unset. Test wrapped and unwrapped paths in `streamtranslator_test.go` (R6)

### API types and validation

- [X] T007 Create external types in `staging/src/k8s.io/api/access/v1alpha1/{doc,register,types}.go`: the four resources in data-model.md, plus `WorkloadAccessApproval`, `WorkloadAccessEnd` and `WorkloadAccessTokenRequest` from contracts/api.md. Declare the enums defined at `data-model.md: WorkloadAccessRequest.spec.targets[].kind`, `data-model.md: WorkloadAccessRequest.spec.verbs`, `data-model.md: WorkloadAccessRequest.spec.severity`, `data-model.md: WorkloadAccessRequest.status.phase`, `data-model.md: WorkloadAccessRequest.status.endReason`, `data-model.md: Session.closeReason` and `data-model.md: WorkloadAccessRecording.status.state`. Leave an omitted duration unset rather than defaulting it in the scheme, so T026 and T069 can apply the policy cap
- [X] T008 Create internal types and conversion in `pkg/apis/access/{doc,register,types}.go`, `pkg/apis/access/install/install.go` and `pkg/apis/access/v1alpha1/{doc,register,validation}.go`; import the group in `pkg/controlplane/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/api/testing/install.go` and `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T009 Implement Request `spec` validation in `pkg/apis/access/validation/validation.go` with table tests in `validation_test.go`, covering `data-model.md: WorkloadAccessRequest.spec.targets`, `data-model.md: WorkloadAccessRequest.spec.targets[].kind`, `data-model.md: WorkloadAccessRequest.spec.targets[].name` (syntax only; existence is T026), `data-model.md: WorkloadAccessRequest.spec.verbs`, `data-model.md: WorkloadAccessRequest.spec.duration`, `data-model.md: WorkloadAccessRequest.spec.maxSessions`, `data-model.md: WorkloadAccessRequest.spec.reason`, `data-model.md: WorkloadAccessRequest.spec.incidentRef` and `data-model.md: WorkloadAccessRequest.spec.severity`. Use declarative validation tags in `types.go` where they can express the rule
- [X] T010 Implement status, Recording, Chunk and action-body validation in `pkg/apis/access/validation/validation.go` with tests: `data-model.md: WorkloadAccessRequest.status.requester` immutable, `data-model.md: WorkloadAccessRequest.status.history` append-only, `data-model.md: WorkloadAccessRequest.status.sessions` and `data-model.md: WorkloadAccessRequest.status.grantTokens` size limits, `data-model.md: WorkloadAccessRecording.spec` immutable, `data-model.md: WorkloadAccessRecordingChunk.name` and `data-model.md: WorkloadAccessRecordingChunk.data` immutable; required `requestUID` and `reviewedGeneration` and bounded `message` per contracts/api.md
- [X] T011 Run `make update` to generate deepcopy, conversion, protobuf, clients, informers, listers, OpenAPI and `test/compatibility_lifecycle/reference/`; commit the output separately. Resolve API linter findings in `types.go`; add `hack/kube-api-linter/exceptions.yaml` entries only with a reason

### Shared packages

- [X] T012 [P] Implement human, same-person and owner checks in `pkg/workloadaccess/identity/identity.go` per R10. In `identity_test.go` cover the matrix: missing UID on either side, equal UIDs with different names, service account or `system:` user as effective or original identity
- [X] T013 [P] Implement effective phase from timestamps, the 24 h pending lapse, final-state checks and "scope allows verb" in `pkg/workloadaccess/scope/phase.go`, with an injected clock and boundary tests in `phase_test.go` (data-model.md "State transitions")

### Recording storage and writer

- [X] T014 Implement registries in `pkg/registry/access/workloadaccessrecording/{doc,strategy}.go` with `storage/storage.go`, and `pkg/registry/access/workloadaccessrecordingchunk/{doc,strategy}.go` with `storage/storage.go`. No API create or update; in-process create and status update only; no `watch` for chunks; reject `ownerReferences` and `finalizers`; label chunks as in data-model.md. Until T046, refuse every API delete unless the namespace is terminating. Add strategy and storage tests (R9)
- [X] T015 Create the storage provider in `pkg/registry/access/rest/storage_access.go`; register the group in `pkg/controlplane/instance.go` (alpha versions disabled by default) and `instance_test.go`, and in `cmd/kube-apiserver/app/aggregator.go`; give chunks watch-cache size 0 in `pkg/kubeapiserver/default_storage_factory_builder.go`; add fixtures for recordings and chunks to `test/integration/etcd/data.go`
- [X] T016 Implement the chunk writer in `pkg/workloadaccess/recording/writer.go`: gzip JSON Lines, flush at 256 KiB or 2 s, pause at 1 MiB unsaved, signal failure when the oldest unsaved data is 8 s old, `Complete` only when all sequence numbers are present (R7; `data-model.md: WorkloadAccessRecordingChunk.sequence`, `data-model.md: WorkloadAccessRecording.status.state`). In `writer_test.go` use a fake clock with slow, failing and recovering storage
- [X] T017 Add the four `--workload-access-recording-*` flags with the defaults in contracts/operator-config.md, their session ≤ namespace ≤ cluster check and tests in `cmd/kube-apiserver/app/options/{options,validation,validation_test}.go`; pass values through to `pkg/controlplane/instance.go`

### Controller and test harness

- [X] T018 Create the controller skeleton (informers, queue, workers, no behavior yet) in `pkg/controller/workloadaccess/{doc,workload_access_controller}.go` and `config/`; external config in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`; wire `pkg/controller/apis/config/`, `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/{controller_descriptor,workloadaccess,controllermanager_test}.go` and `cmd/kube-controller-manager/app/options/{workloadaccesscontroller,options,options_test}.go`, with `--concurrent-workload-access-syncs` (default 5). Require the feature gate. Run `make update`
- [X] T019 Create the integration harness in `test/integration/workloadaccess/{main_test,util_test}.go`: two kube-apiservers sharing one etcd, a fake kubelet serving exec, attach and port-forward, client-certificate users with distinct UIDs, and hooks to block a watch or fail chunk writes. Depends on T015

**Checkpoint**: `make update` is clean, the group serves recordings and chunks when enabled, nothing grants access

---

## Phase 3: User Story 1 - Request, approve, get a shell (Priority: P1) 🎯 MVP

**Goal**: An engineer files, another person approves, plain `kubectl exec|attach|port-forward` works and stops by itself.

**Independent Test**: quickstart.md scenario 1. File, approve, connect, wait for expiry, confirm refusal and that the open session closes within 30 s.

**Not yet available in this phase**: updates to the scope of an active request are rejected until US4, the `token` subresource is not registered until US6, and `Node` targets are rejected until US7. Each rejection says the capability is not available.

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing.

- [X] T020 [P] [US1] Write filing and approval tests in `test/integration/workloadaccess/request_test.go`: acceptance scenarios 1-5 and 7; forged `status` ignored; self-approval by username, by UID and through impersonation; service account filing or approving, directly and impersonating a human; namespace without the label; approve/deny race gives one 409; lapse after 24 h; recreated request inherits nothing
- [X] T021 [P] [US1] Write bypass tests in `test/integration/workloadaccess/bypass_test.go`: `status` write through a RoleBinding to `cluster-admin`; `ownerReferences` and `finalizers` on create, update and patch; label change through `namespaces` and `namespaces/status` by a namespace-scoped user; forged Pod and ReplicaSet owners; forged or altered stamps; recreated workload with the same name
- [X] T022 [P] [US1] Write session tests in `test/integration/workloadaccess/session_test.go`: every protocol row in R6 works through the JIT path, creates a recording and matches direct sessions for exit code, resize and half-close; 1,000 rounds of 50 simultaneous opens across two servers with limit 1 open exactly one; expiry closes sessions with the controller stopped and with the watch blocked; `can-i` uses no slot; a bad container name uses no slot; an impersonated caller is refused; unreadable state gives 503
- [X] T023 [P] [US1] Write authorizer configuration tests in `test/integration/workloadaccess/config_test.go`: start-up fails, naming the missing setting, when the gate, API version or admission plugin is off or the mode is not last; an earlier webhook Deny wins; configuration reload keeps the base chain correct

### Implementation: requests and approval

- [X] T024 [P] [US1] Implement target resolution and pod coverage in `pkg/workloadaccess/scope/coverage.go` with `coverage_test.go`: UID at every ownership link, matching selector, and child stamped or created before `mode-since` (R11). A Pod target matches by UID
- [X] T025 [US1] Implement the Request strategy in `pkg/registry/access/workloadaccessrequest/{doc,strategy}.go` with `strategy_test.go`: requester taken from authentication (`data-model.md: WorkloadAccessRequest.status.requester`), client `status` dropped, requester-only updates, reason/incident/severity fixed after approval, generation bumped on `spec` change, 50-change and 1 MiB limits that never block ending or denying, `ownerReferences` and `finalizers` rejected, `history` appended with every state change (`data-model.md: WorkloadAccessRequest.status.history`)
- [X] T026 [US1] Implement create and update in `pkg/registry/access/workloadaccessrequest/storage/storage.go` with tests: human check on effective and original identity, fresh-read JIT label check (403 naming the label), always refuse `kube-workload-access`, resolve and verify `data-model.md: WorkloadAccessRequest.spec.targets[].uid`, require existence per `data-model.md: WorkloadAccessRequest.spec.targets[].name`, apply the default in `data-model.md: WorkloadAccessRequest.spec.duration`, return the recording `Warning` header. Errors as in contracts/api.md
- [X] T027 [US1] Implement `/approval` in `pkg/registry/access/workloadaccessrequest/storage/approval.go` with `approval_test.go`: check `approve` permission, human, not the requester on both identities; match UID and generation; recheck target UIDs and namespace mode; set `data-model.md: WorkloadAccessRequest.status.approval`, `data-model.md: WorkloadAccessRequest.status.approvedScope` and `data-model.md: WorkloadAccessRequest.status.expiresAt` in one compare-and-swap. Put ending in a shared helper `storage/transition.go` that also sets `data-model.md: WorkloadAccessRequest.status.endReason` and `data-model.md: WorkloadAccessRequest.status.retainUntil`
- [X] T028 [US1] Implement `/status` in `pkg/registry/access/workloadaccessrequest/storage/status.go` with tests: writes need cluster-scope permission, may change only the fields listed under "Write rules by path" in data-model.md, and may set `data-model.md: WorkloadAccessRequest.status.phase` only to a time-based phase the server clock confirms. Approval fields and sessions can never change here, except closing a lost session
- [X] T029 [US1] Register requests, `/approval` and `/status` in `pkg/registry/access/rest/storage_access.go`; add table columns in `pkg/printers/internalversion/printers.go` with tests, fixtures in `test/integration/etcd/data.go`, and declarative validation tests in `test/declarative_validation/access/workloadaccessrequest/declarative_validation_test.go`
- [X] T030 [US1] Add lapse and expiry status sync to `pkg/controller/workloadaccess/workload_access_controller.go` with tests. It only records what the effective phase already says
- [X] T031 [US1] Add gated rules to `view`, `admin`, `workload-access-requester`, `workload-access-approver` and the controller role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy,controller_policy}.go` per contracts/api.md, leaving out recordings, policies and `/token` until their stories; update `testdata/*-featuregates.yaml` and `policy_test.go`. `edit` gets nothing beyond `view`

### Implementation: admission and authorization

- [X] T032 [P] [US1] Create the `WorkloadAccess` admission plugin in `plugin/pkg/admission/workloadaccess/{doc,admission}.go` with `admission_test.go`: guard the JIT label on namespace create, update, patch and `/status` using a cluster-scope check; reject the label on `kube-workload-access`; protect and set `mode-since`; stamp `controller-uid` on Pods and ReplicaSets created by the matching controller identity, and strip or freeze it for others. Accept `system:kube-controller-manager` too, for clusters without per-controller credentials
- [X] T033 [US1] Register the plugin in `pkg/kubeapiserver/options/plugins.go`, enabled by default and inactive with the gate off; update `plugins_test.go`
- [X] T034 [P] [US1] Create the authorizer in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` with `authorizer_test.go`: informer-only, no side effects, Allow or NoOpinion for normal users and never Deny, only `get`/`create` on the three pod subresources, no access for impersonated callers, the T004 sentinel when informers have not synced, and a reason naming verb and pod
- [X] T035 [US1] Add mode `WorkloadAccess` in `pkg/kubeapiserver/authorizer/modes/modes.go`; require it to be last through an option on `ValidateAuthorizationConfiguration` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`; build it in `pkg/kubeapiserver/authorizer/{config,reload}.go` and expose the same chain without it as the base chain, swapped together on reload; add start-up checks in `pkg/kubeapiserver/options/authorization.go`. Test each

### Implementation: sessions

- [X] T036 [US1] Implement the in-process session store in `pkg/registry/access/workloadaccessrequest/storage/session.go`: claim, release and close entries with `GuaranteedUpdate`, rechecking phase, expiry, scope, mode, capacity and the 1 MiB limit inside the callback. Fields per `data-model.md: Session.id` and `data-model.md: Session.closeReason`; slots used = open plus closed entries, limited by `data-model.md: WorkloadAccessRequest.spec.maxSessions` in the approved scope. No API path may reach it
- [X] T037 [US1] Implement the broker in `pkg/workloadaccess/session/broker.go` with `broker_test.go`, following R4 in order: fresh read, candidate choice (soonest expiry, then creation time, then name), claim or try the next, create Recording, dial, and on no stream remove both entry and recording. In JIT namespaces evaluate the base chain first; treat it as standing access only if it allows the request verb **and**, where `ensureAuthorizedForVerb` applies, `create`. Otherwise a WebSocket `get` could pass on JIT permission yet go unrecorded
- [X] T038 [US1] Implement live-session tracking in `pkg/workloadaccess/session/tracker.go` with fake-clock tests in `tracker_test.go`: close on informer event, 10 s fresh poll or local expiry timer, whichever is first; on poll failure continue to the last known expiry only; close and record `ServerShutdown` on graceful shutdown (R15)
- [X] T039 [US1] Implement terminated and recorded streaming in `pkg/registry/core/pod/rest/recorded.go` with `recorded_test.go` (R6): `ServeExec`/`ServeAttach`/`ServePortForward` with an executor that dials the kubelet over SPDY; the T006 hook for WebSocket v5 without the proxied-to-kubelet shortcut; `NewTunnelingHandler` for tunnelled port-forward; report "established" from a `spdy.Upgrader` wrapper; keep the bandwidth limit; send close reasons on the error stream; record no port-forward payload
- [X] T040 [US1] Call the broker from the exec, attach and port-forward `Connect()` methods in `pkg/registry/core/pod/rest/subresources.go`, after the `*Location` call so bad container names never claim a slot; keep today's handlers when the gate is off, the namespace is not JIT or the base chain allows. Extend `subresources_test.go`
- [X] T041 [US1] Build broker, session store, tracker and base chain in `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/config.go`; pass the broker through `pkg/registry/core/rest/storage_core.go` and `pkg/registry/core/pod/storage/storage.go`

### Implementation: command line

- [X] T042 [US1] Create `kubectl access` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{access,request,approve}.go` with tests, registered in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` only when `KUBECTL_ACCESS` is `1` or `true`. Implement `request` (with `--wait`) and `approve` per contracts/kubectl-access.md: recording notice, full scope shown, the displayed generation sent, no automatic retry, `--yes` required without a terminal, all text through `printers.WriteEscaped`

**Checkpoint**: Quickstart scenario 1 passes on a local cluster; T020-T023 pass

---

## Phase 4: User Story 2 - Every session is recorded and attributable (Priority: P1)

**Goal**: Recordings are readable by the right people, replayable, bounded and cannot be destroyed early.

**Independent Test**: quickstart.md scenario 2. One session of each type gives a complete, linked recording that `view` cannot read.

### Tests for User Story 2 ⚠️

- [X] T043 [P] [US2] Write recording tests in `test/integration/workloadaccess/recording_test.go`: scenarios 1-6; `view`, `edit`, requester and approver refused on get and list of recordings and chunks and on watch of recordings; failing chunk writes close the session within 10 s as `Incomplete`; data stored within 5 s; a killed server's session becomes `ServerLost`
- [X] T044 [P] [US2] Write retention and limit tests in `test/integration/workloadaccess/retention_test.go`: early delete and deletecollection of requests, recordings and chunks refused, even through a RoleBinding to `cluster-admin`; allowed at cluster scope, after retention and in a terminating namespace; each limit in FR-040 refuses or closes with the documented message and discards nothing

### Implementation for User Story 2

- [X] T045 [US2] Implement storage limits in `pkg/workloadaccess/recording/limits.go` with `limits_test.go` and connect them to the broker and writer: reservations from 1 MiB in 4 MiB steps, trimmed at close, usage summed from the Recording informer (R8; `data-model.md: WorkloadAccessRecording.status.reservedBytes`). A full shared limit gives new sessions 503 without `Retry-After` and closes sessions that need more with `StorageLimit`; the session limit closes with `RecordingLimit`
- [X] T046 [US2] Implement the retention guard for delete and deletecollection in `pkg/registry/access/workloadaccessrecording/storage/storage.go`, `pkg/registry/access/workloadaccessrecordingchunk/storage/storage.go` and `pkg/registry/access/workloadaccessrequest/storage/storage.go`: refuse before `data-model.md: WorkloadAccessRequest.status.retainUntil` unless authorized at cluster scope or the namespace is terminating by fresh read. Deleting a recording deletes its chunks; deleting undecodable objects always needs cluster scope (R9)
- [X] T047 [US2] Add lost-session handling to `pkg/controller/workloadaccess/sessions.go` with tests: mark `ServerLost` and `Incomplete` when the server's identity Lease is gone, or 1 minute after the request ended (R15)
- [X] T048 [US2] Add retention cleanup to `pkg/controller/workloadaccess/retention.go` with tests: after `data-model.md: WorkloadAccessRequest.status.retainUntil` delete recordings first, then the request; for recordings whose request is gone use their own end time plus retention
- [X] T049 [P] [US2] Add `workload-access-recording-reader` and the `admin` recording rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per contracts/api.md; update `testdata/cluster-roles-featuregates.yaml` and test that `view` and `edit` have no recording access
- [X] T050 [US2] Add the session audit annotations and `standing-access` marker from contracts/operator-config.md in `pkg/workloadaccess/session/audit.go`; register `workloadaccessrecordingchunks` with the T005 hook in `pkg/registry/access/rest/storage_access.go`. Test that content never appears in an audit event
- [X] T051 [US2] Add the session, recording and storage-limit metrics from contracts/operator-config.md in `pkg/workloadaccess/session/metrics.go` with tests; no user or request labels
- [X] T052 [P] [US2] Implement the format reader in `staging/src/k8s.io/kubectl/pkg/cmd/access/recording/reader.go` with tests for gaps, truncated gzip and concurrent sessions. It lives in staging because kubectl cannot import `pkg/workloadaccess/recording`; add a test in `pkg/workloadaccess/recording/reader_test.go` that it reads the T016 writer's output
- [X] T053 [P] [US2] Implement the allow-list terminal filter in `staging/src/k8s.io/kubectl/pkg/cmd/access/recording/filter.go` with unit and fuzz tests in `filter_test.go`, including sequences split across chunks and 8-bit C1 (R19)
- [X] T054 [US2] Implement `kubectl access replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` with tests: paged reads, `--session`, `--no-timing`, incomplete label before and after, stdin shown only without a TTY, port-forward table. Depends on T052, T053

**Checkpoint**: Quickstart scenarios 1 and 2 pass

---

## Phase 5: User Story 3 - Track and revoke access (Priority: P1)

**Goal**: Leads see, deny and revoke; engineers complete their own requests; open sessions close within 30 s everywhere.

**Independent Test**: quickstart.md scenario 3, with the session on a different server from the one handling the revocation.

### Tests for User Story 3 ⚠️

- [X] T055 [P] [US3] Write tests in `test/integration/workloadaccess/end_test.go`: scenarios 1-4 (token cases in T070); revoke through server A closes sessions on server B within 30 s with B's watch blocked; ending works on a request over 1 MiB; approve/withdraw race has one winner; removing the JIT label stops new sessions
- [X] T056 [P] [US3] Write event delivery tests in `pkg/controller/workloadaccess/events_test.go`: one Event per history entry, no duplicates after a restart, no loss when an Event write fails

### Implementation for User Story 3

- [X] T057 [US3] Implement `/end` in `pkg/registry/access/workloadaccessrequest/storage/end.go` with tests, register it in `pkg/registry/access/rest/storage_access.go`: requester (exact username and UID) or holder of `revoke`; reason derived from caller and phase per contracts/api.md; 409 if already ended; never blocked by size or change limits. Uses the T027 helper
- [X] T058 [US3] Set close reasons `Revoked` and `Completed` from the ended request in `pkg/workloadaccess/session/tracker.go`, extending `tracker_test.go`
- [X] T059 [US3] Implement Event delivery from `status.history` in `pkg/controller/workloadaccess/events.go`: deterministic names, progress in `data-model.md: WorkloadAccessRequest.status.delivery`, event types from contracts/operator-config.md (R16). Set the `RecordingStorageAvailable` condition and `RecordingStorageLimitReached` Warning here
- [X] T060 [US3] Add `workload_access_requests_total` and `workload_access_approval_duration_seconds` in `pkg/registry/access/workloadaccessrequest/metrics.go`, recorded where each transition commits, so that expiry and lapse count once across servers
- [X] T061 [US3] Implement `deny`, `revoke`, `complete`, `list`, `describe` and `watch` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{decide,end,list,describe,watch}.go` with tests, per contracts/kubectl-access.md. `describe` uses only `status`, never Events

**Checkpoint**: All P1 stories pass. This is the smallest version that can ship as Alpha

---

## Phase 6: User Story 4 - Amend a request mid-incident (Priority: P2)

**Goal**: Widening waits for approval, narrowing applies at once, open sessions are untouched.

**Independent Test**: quickstart.md scenario 4.

### Tests for User Story 4 ⚠️

- [X] T062 [P] [US4] Write a property test in `pkg/workloadaccess/scope/amend_test.go`: over random sequences of edits, approvals and denials, the approved scope never grows without an approval and `expiresAt` never passes the original approval plus 8 h
- [X] T063 [P] [US4] Write tests in `test/integration/workloadaccess/amend_test.go`: scenarios 1-6; a mixed change applies its narrowing at once; denied widening does not return with a later edit; stale review gives 409; self-approval of an amendment refused; the 51st change refused while ending still works

### Implementation for User Story 4

- [X] T064 [US4] Implement compare, narrow and widen in `pkg/workloadaccess/scope/amend.go` per the table under "Amending an active request" in data-model.md. Clearing a target UID re-resolves it and counts as widening
- [X] T065 [US4] Replace the US1 rejection in `pkg/registry/access/workloadaccessrequest/strategy.go` and `storage/{storage,approval}.go`: one write narrows `data-model.md: WorkloadAccessRequest.status.approvedScope` and sets or clears `data-model.md: WorkloadAccessRequest.status.pendingAmendment`; approval applies it without changing `approvedAt`; denial resets `spec`; reject narrowing to nothing; end as `Expired` if shortened into the past. Every path records history, which T059 turns into `RequestUpdated`, `AmendmentApproved` and `AmendmentDenied`
- [X] T066 [US4] Implement `kubectl access amend` in `staging/src/k8s.io/kubectl/pkg/cmd/access/amend.go`, and show the line-by-line comparison from `status` in `approve.go` and `describe.go`, with tests

**Checkpoint**: Quickstart scenario 4 passes; open sessions survive approve, deny and submit

---

## Phase 7: User Story 5 - One approval, one session (Priority: P2)

**Goal**: A namespace policy caps sessions, duration, verbs and node use.

**Independent Test**: quickstart.md scenario 5.

### Tests for User Story 5 ⚠️

- [X] T067 [P] [US5] Write tests in `test/integration/workloadaccess/policy_test.go`: scenarios 1-4; enforcement on filing, pending edit, amendment and approval, each immediately after a policy change on the other server; tightening leaves active approvals alone; requester and approver roles cannot write policy. The simultaneous-open guarantee is T022

### Implementation for User Story 5

- [X] T068 [US5] Implement Policy validation in `pkg/apis/access/validation/validation.go` and the registry in `pkg/registry/access/workloadaccesspolicy/{doc,strategy}.go` with `storage/storage.go`, covering `data-model.md: WorkloadAccessPolicy.name`, `data-model.md: WorkloadAccessPolicy.spec.maxSessions`, `data-model.md: WorkloadAccessPolicy.spec.maxDuration`, `data-model.md: WorkloadAccessPolicy.spec.allowedVerbs` and `data-model.md: WorkloadAccessPolicy.spec.allowNodeTargets`. Register it in `pkg/registry/access/rest/storage_access.go`; add printers in `pkg/printers/internalversion/printers.go`, fixtures in `test/integration/etcd/data.go`, and `test/declarative_validation/access/workloadaccesspolicy/declarative_validation_test.go`
- [X] T069 [US5] Enforce policy by fresh read in `pkg/registry/access/workloadaccessrequest/storage/policy.go`, called from every create, update and approval path including amendments; 422 with the allowed maximum. `data-model.md: WorkloadAccessPolicy.spec.maxDuration` also caps the default duration. Add policy rules for `view`, `admin`, requester and approver in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` with `testdata/`

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Web terminal acts for the engineer (Priority: P2)

**Goal**: A token that opens sessions for one request and does nothing else.

**Independent Test**: quickstart.md scenario 6.

### Tests for User Story 6 ⚠️

- [X] T070 [P] [US6] Write tests in `test/integration/workloadaccess/token_test.go`: scenarios 1-5; the token is refused on every resource and verb found through discovery, non-resource URLs and self-reviews; refused at once after revocation, expiry or narrowing; service account tokens with any audience refused as grant tokens and the reverse; `system:authenticated` with exec rights still gives a recorded session; value absent from audit, logs, Events and the stored object; another requester, an impersonated caller and a token holder cannot obtain one

### Implementation for User Story 6

- [X] T071 [P] [US6] Implement token format, generation, SHA-256 hashing and constant-time comparison in `pkg/workloadaccess/grant/token.go` with `token_test.go` (R13)
- [X] T072 [US6] Implement `/token` in `pkg/registry/access/workloadaccessrequest/storage/token.go` with tests: exact requester, not impersonated, active only; store entries per `data-model.md: WorkloadAccessRequest.status.grantTokens`; append `TokenIssued`. Register the endpoint and the T005 audit exclusion in `pkg/registry/access/rest/storage_access.go`; add the requester rule in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` with `testdata/`
- [X] T073 [US6] Implement the authenticator in `plugin/pkg/auth/authenticator/token/workloadaccess/authenticator.go` with tests: claims only its prefix, informer first then a rate-limited fresh read, the T004 sentinel when state is unknown, identity per R13. Wire it **outside** the token cache in `pkg/kubeapiserver/authenticator/config.go` and `pkg/kubeapiserver/options/authentication.go`
- [X] T074 [US6] Add the grant guard in front of the whole chain in `pkg/kubeapiserver/authorizer/grantguard.go`, wired in `reload.go`, with tests that it survives a configuration reload: deny these identities everything except what the WorkloadAccess authorizer allows on the three pod subresources
- [X] T075 [US6] Support grant identities in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` and `pkg/workloadaccess/session/broker.go`: only the token's own request, base chain skipped, token id and expiry rechecked on the fresh read, `tokenID` recorded on the session. Extend both test files

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Node-level debugging (Priority: P3)

**Goal**: A per-node-approved, recorded, privileged shell in a namespace no team controls.

**Independent Test**: quickstart.md scenario 7.

### Tests for User Story 7 ⚠️

- [X] T076 [P] [US7] Write tests in `test/integration/workloadaccess/node_test.go`: scenarios 1-5; per-node delegation through `resourceNames`; `portforward` with a node refused; policy `allowNodeTargets: false` (when T069 is present); a Pod target never matches a debug pod; other requesters refused; node recordings unreadable by the team's `admin`; pod removed after a request ends or drops the node while the controller is stopped; `NodeAccessReady=False` with `DebugImageNotConfigured`

### Implementation for User Story 7

- [X] T077 [US7] Accept `Node` targets in `pkg/registry/access/workloadaccessrequest/storage/{storage,approval}.go`, replacing the US1 rejection; require `approve` on `nodetargets.access.k8s.io` for each node in the approval or being added by the amendment, with a 403 naming the node (R12). Extend tests
- [X] T078 [P] [US7] Build the debug pod in `pkg/controller/workloadaccess/debugpod.go` per R12, with `activeDeadlineSeconds` bounded by the original approval plus 8 h and `automountServiceAccountToken: false`. In `debugpod_test.go` compare it with the output of kubectl's `generateNodeDebugPod` and sysadmin profile, listing the intended differences
- [X] T079 [US7] Reconcile node access in `pkg/controller/workloadaccess/nodes.go` with tests: create `kube-workload-access` with its Pod Security label, create pods, publish `data-model.md: WorkloadAccessRequest.status.nodeAccess[]` and the `NodeAccessReady` condition, and delete every debug pod whose request is ended, missing or no longer has the node. Add `--workload-access-node-debug-image` in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go` and permissions in `controller_policy.go`
- [X] T080 [US7] Resolve debug pod UID to its creating request in `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go` and `pkg/workloadaccess/session/broker.go`, apply the base-chain rule to the debug namespace, and store node recordings there. Extend both test files
- [X] T081 [US7] Show debug pod, namespace and connect command in `describe` and `request --wait` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{describe,request}.go`, with tests

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 10: User Story 8 - Follow and escalate during an incident (Priority: P3)

**Goal**: A cluster-wide hook and repeated sev1 escalation that never grants anything.

**Independent Test**: quickstart.md scenario 8.

### Tests for User Story 8 ⚠️

- [X] T082 [P] [US8] Write tests in `test/integration/workloadaccess/notify_test.go`: scenarios 1-3; escalation every 10 minutes with the request still `Pending`; an unreachable or hanging hook delays no filing, approval, session, revocation, expiry or node cleanup; no token, hash or recording reference in any payload

### Implementation for User Story 8

- [X] T083 [US8] Implement the hook in `pkg/controller/workloadaccess/notify.go` with tests: payload, timeout, backoff and `id` per contracts/operator-config.md, own queue and workers, progress in `data-model.md: WorkloadAccessRequest.status.delivery`. Add `--workload-access-notification-config` in `cmd/kube-controller-manager/app/options/workloadaccesscontroller.go`, requiring `https` and credentials, and the failure metric in `pkg/controller/workloadaccess/metrics/metrics.go`
- [X] T084 [US8] Implement escalation in `pkg/controller/workloadaccess/escalation.go` with fake-clock tests: `sev1` pending 10 minutes, repeated until decided or lapsed, state in `data-model.md: WorkloadAccessRequest.status.escalation` and not in history; emit `RequestEscalated` and send type `Escalated`

**Checkpoint**: All stories work independently

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T085 [P] Write a compatibility test in `test/integration/workloadaccess/disabled_test.go`: identical behavior in non-JIT namespaces with the gate on and off (SC-011); after disabling, stored requests grant nothing; with one server lacking the feature, that server refuses JIT sessions
- [X] T086 [P] Write e2e tests in `test/e2e/auth/workloadaccess.go`, labelled with the feature gate: request to shell, `kubectl cp`, revoke, replay, node debugging under Pod Security, and gate off
- [X] T087 [P] Add benchmarks in `test/integration/workloadaccess/benchmark_test.go` for added session start time (at most 1 s at p99, SC-010), keystroke delay and etcd write load; record the results in `specs/001-jit-workload-access/research.md` under R8
- [X] T088 [P] Draft the migration and operator guide in `specs/001-jit-workload-access/migration-guide.md`, covering all eight items in contracts/operator-config.md, encryption at rest, separate etcd, enabling only after all servers are upgraded, and clean-up of stored objects. A person carries it to `kubernetes/website`
- [X] T089 Check every row of "Defenses to keep during implementation" in `specs/001-jit-workload-access/plan.md` against a named negative test, and add missing tests under `test/integration/workloadaccess/`
- [X] T090 Run `make update`, `make verify` and the automated checks in `specs/001-jit-workload-access/quickstart.md`; fix all failures
- [X] T091 Run all quickstart.md scenarios and "Disable again" on a local cluster; correct `specs/001-jit-workload-access/quickstart.md` where commands differ

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┐
                              ├─► US3 ─┴─► smallest shippable Alpha
                              ├─► US4
                              ├─► US5
                              ├─► US6
                              ├─► US7
                              └─► US8 (after US3)
All chosen stories ─► Polish
```

### User Story Dependencies

US1 provides the request, the approval and the session path, so every other story builds on it.

| Story | Needs | Works better with |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | |
| US3 (P1) | US1 | |
| US4 (P2) | US1 | US3, for `describe` (T061) and Events (T059) |
| US5 (P2) | US1 | US4: whichever lands second adds the policy-on-amendment tests |
| US6 (P2) | US1 | US3 for the revocation test; US4 for narrowing and extension tests |
| US7 (P3) | US1 | US2 for recording access, US3 for ending, US4 for removing a node, US5 for `allowNodeTargets` |
| US8 (P3) | US1, US3 (T059) | |

T066 edits `describe.go` and T081 edits it again, so if US4 or US7 starts before US3, move that part of the task to T061.

### Key task dependencies

- T007 → T008 → T009, T010 → T011 → T012, T013, T014 → T015, T016 → T019
- T025 → T026 → T027, T028 → T029 → T030; T013, T025 → T036
- T024 → T034 → T035; T012, T016, T035, T036 → T037 → T038 → T040; T006, T037 → T039 → T040 → T041
- T032 → T033; T035's start-up check needs T033
- T015 → T017 → T045 → T051; T057 → T060; T027 → T046 → T048
- T064 → T065 → T066; T068 → T069; T071 → T072, T073 → T074 → T075; T078 → T079 → T080

### Shared files

These are edited by several stories, so tasks touching them do not run in parallel: `bootstrappolicy/policy.go`, `storage_access.go`, `validation.go`, `broker.go`, the workloadaccess `authorizer.go`, and `workloadaccessrequest/storage/{storage,approval}.go`.

### Parallel Opportunities

- **Foundational**: T003-T006 together, before any API work; then T012 and T013 alongside T014
- **US1**: tests T020-T023 together; then T024, T032 and T034 alongside the T025-T029 chain
- **After US1**: US2 and US3 by different people, then US4-US7, apart from the shared files above
- **Polish**: T085-T088 together

---

## Parallel Example: User Story 1

```bash
# Tests first:
Task: "T020 filing and approval tests in test/integration/workloadaccess/request_test.go"
Task: "T021 bypass tests in test/integration/workloadaccess/bypass_test.go"
Task: "T022 session tests in test/integration/workloadaccess/session_test.go"
Task: "T023 authorizer configuration tests in test/integration/workloadaccess/config_test.go"

# Then independent components:
Task: "T024 pod coverage in pkg/workloadaccess/scope/coverage.go"
Task: "T025 request strategy in pkg/registry/access/workloadaccessrequest/strategy.go"
Task: "T032 admission plugin in plugin/pkg/admission/workloadaccess/admission.go"
```

## Parallel Examples: Other Stories

```bash
# US2
Task: "T043 recording tests"; Task: "T044 retention tests"
Task: "T049 reader role"; Task: "T052 format reader"; Task: "T053 terminal filter"

# US3
Task: "T055 end tests"; Task: "T056 event tests"

# US4
Task: "T062 scope property test"; Task: "T063 amendment integration tests"

# US5: T067 alone, then T068 → T069

# US6
Task: "T070 token tests"; Task: "T071 token format"

# US7
Task: "T076 node tests"; Task: "T078 debug pod builder"

# US8: T082 alone, then T083 → T084
```

---

## Implementation Strategy

### MVP First

1. Complete Phases 1 and 2, then US1 (T001-T042).
2. **Stop and validate** quickstart scenario 1. Sessions are already recorded and end on time.
3. This MVP is for demonstration only. **Do not ship it**: access cannot be revoked and storage limits are not enforced.

### Incremental Delivery

1. US1 + US2 + US3 (T001-T061): the smallest shippable Alpha.
2. Add US4, US5 and US6 in any order.
3. US7 and US8 can move to the next release if review time runs short.
4. Finish Phase 11 for whatever is included.

### Mapping to pull requests

| Plan PR | Tasks |
|---|---|
| 1 Generic apiserver hooks | T003-T006 |
| 2 Gate, API, registry, roles | T001, T002, T007-T011, T014, T015, T025-T029, T031, T046, T049, T057, T060, T067-T069 |
| 3 Admission, scope, identity | T012, T013, T021, T024, T032, T033 |
| 4 Recording, broker, authorizer | T016, T017, T019, T020, T022, T023, T034-T041, T043-T045, T050, T051, T055, T058 |
| 5 Controller | T018, T030, T047, T048, T056, T059 |
| 6 `kubectl access` | T042, T052-T054, T061 |
| 7 Amendments | T062-T066 |
| 8 Grant tokens | T070-T075 |
| 9 Node targets | T076-T081 |
| 10 Hook and escalation | T082-T084 |
| 11 e2e, load tests, docs | T085-T091 |

PR 2 uses T012 and T013, so take those two with it if PRs merge strictly in order. Integration tests that need the T019 harness move to the first PR that has it; until then the unit tests named in each task cover the same negative cases.

### Outside this repository

These need people and are not tasks here:

- KEP in `kubernetes/enhancements` (plan PR 0), approved before code freeze on 2027-02-12.
- PRD owners' confirmation of the spec's [departures](./spec.md#departures-from-the-prd) and the [open items](./research.md#open-items-for-the-owners-none-block-tasks), before PR 2.
- Publishing T088 in `kubernetes/website`.

---

## Notes

Decisions made while generating these tasks:

- **Cluster recording limit**: 512 MiB (R8 and the operator contract), not the spec's original 1 GiB, which the spec asked planning to validate.
- **Active-request edits before US4**: all scope changes are rejected, not only widening, because narrowing depends on the same code.
- **Replay reader location**: in kubectl rather than `pkg/workloadaccess/recording` as the plan's tree suggests, since staging cannot import `k8s.io/kubernetes`.
- **WebSocket `get` permission**: T037 requires the base chain to allow `create` as well. research.md R3 does not mention this case.

Commit messages follow `AGENTS.md`: no `@mentions`, no `fixes #`, no `Co-authored-by`. PRs disclose AI use, and the human author is responsible for all submitted changes (see `CONTRIBUTING.md`).
