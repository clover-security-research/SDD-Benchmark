# Tasks: Just-in-Time Workload Access

**Input**: Design documents from `specs/001-jit-workload-access/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1-R16), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan and quickstart name security properties that must be tested. Integration tests come first in each story and should fail before the implementation. Unit tests are part of the task that adds the code.

**Organization**: One phase per user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks beside it (different files, no unfinished dependency)
- **[Story]**: User story from spec.md
- "(needs Txxx)" marks a dependency that is not obvious from the order

## Path Conventions

Paths are relative to the repository root. `apiserver/`, `api/` and `kubectl/` modules live under `staging/src/k8s.io/`.

## Rules for every task

- Every new `.go` file gets the header from `hack/boilerplate/boilerplate.go.txt`. Staging code never imports `k8s.io/kubernetes`.
- Never edit generated files. Run `make update` after changing types, tags, feature gates, flags or served resources, and include the output in the same change.
- `data-model.md` is the only definition of field rules. Tasks cite fields as `Entity.field`; look the rule up there.
- Any task that starts serving a resource also updates `test/integration/etcd/data.go`. The API is served only with the gate on.
- When current state cannot be read, refuse with a retryable 503. Never fall back to a cache or to allowing.

## Decisions made while writing these tasks

| Decision | Reason |
|---|---|
| Recording primitives are foundational, and User Story 1 already records what it admits. User Story 3 adds limits, failure handling and evidence protection | FR-031 forbids a gate that admits unrecorded sessions, even briefly |
| `WorkloadAccess` plugin registration (T027) is not merged to the main branch before all P1 stories pass (T061) | kube-apiserver refuses to start with the gate on and the plugin missing (T021), so no merged state offers partial protection, without throwaway code |
| Until their story lands, unsupported operations are refused: `spec` scope changes while Active (US4), Node targets (US9). `/token` is not served before US6 | Later stories can slip without weakening earlier ones, as the plan requires for rows 7 and 8 |
| Gate-on tests use one helper that skips while the tree is below 1.39 (T002) | The gate cannot be set at 1.38 (R1). Skipped tests prove nothing, so T108 requires a run with none skipped |
| Two packages are added to the plan's layout: `pkg/workloadaccess/metrics` and `pkg/workloadaccess/testing` | Metrics are shared by registry, gate and recorder; the helper is shared by all test packages |
| `/approval`, `/revocation` and `/token` go on the *included* admission list; chunks go on the *excluded* list | `pkg/kubeapiserver/admission/exclusion/resources.go` requires every transient resource to be on one. Included lets operators restrict approvals by policy; the token exists only in the response, which admission does not see |

---

## Phase 1: Setup

**Purpose**: Feature gate, test helper and group registration

- [X] T001 Add feature gate `WorkloadAccessRequest` (Alpha, default false, version 1.39) to `pkg/features/kube_features.go`, with a dependency on `genericfeatures.ExcludeAdmissionWebhookVirtualResources`. Do not change `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`
- [X] T002 Create `pkg/workloadaccess/testing/gate.go` with `EnableForTest(tb)`: enables the gate for the test, or skips with "needs DefaultKubeBinaryVersion >= 1.39" when the tree is older. Keep global gate lookups at wiring points so that most unit tests do not need it
- [X] T003 [P] Register the group: add `access.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh` and a unique priority next to `lifecycle.k8s.io` in `cmd/kube-apiserver/app/aggregator.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, shared-code hooks, common logic, storage, and an empty controller (plan delivery rows 1 and 2)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types

- [X] T004 Create `staging/src/k8s.io/api/access/v1alpha1/{doc,register,types}.go` with the five persisted kinds from `data-model.md` and the `WorkloadAccessDecision`, `WorkloadAccessRevocation` and `WorkloadAccessToken` bodies from `contracts/api.md`. Follow `staging/src/k8s.io/api/lifecycle/v1alpha1/`. Use declarative validation tags where a rule can be expressed as one. Define exported constants for the label, annotation and enum values. Every enum follows its `data-model.md` definition: `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.amendment`, `WorkloadAccessSession.status.phase`, `WorkloadAccessSession.status.recording`
- [X] T005 Create internal types and conversion in `pkg/apis/access/{doc,register,types}.go`, `pkg/apis/access/install/install.go` and `pkg/apis/access/v1alpha1/{doc,register,defaults,conversion}.go`. Default `data-model.md` `WorkloadAccessRequest.spec.durationSeconds` and `WorkloadAccessPolicy.spec.allowNodeTargets`. Register the field selectors listed in `contracts/api.md`
- [X] T006 Add the group to `pkg/controlplane/import_known_versions.go`, `pkg/api/testing/install.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go` and `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T007 Run `make update` to generate deepcopy, conversion, protobuf, OpenAPI, and `staging/src/k8s.io/client-go/` clients, informers and listers. Confirm `make test WHAT="./pkg/api/testing k8s.io/api"` passes. If the API linter needs exceptions, add them to `hack/kube-api-linter/exceptions.yaml` with a reason each
- [X] T008 Implement hand-written validation in `pkg/apis/access/validation/validation.go`, with tests in `validation_test.go`, for rules the tags do not cover. `data-model.md` fields: `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.durationSeconds`, `WorkloadAccessRequest.spec.maxSessions`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.status.countedSessions`, `WorkloadAccessRequest.status.grantTokens`, `WorkloadAccessSession.spec.command`, `WorkloadAccessSession.status.connections`, `WorkloadAccessRecordingChunk.spec.sequence`, `WorkloadAccessRecordingChunk.spec.data`, `WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.spec.maxSessions`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedVerbs`, `NodeAccessDelegation.spec.namespace`, `NodeAccessDelegation.spec.nodeNames`. Also validate the subresource bodies in `contracts/api.md`

### Shared-code hooks (each needs review by its owners)

- [X] T009 [P] Store the pre-impersonation user in request context: add `WithOriginalUser`/`OriginalUserFrom` in `staging/src/k8s.io/apiserver/pkg/endpoints/request/context.go`, and set it in `impersonation.go` and `constrained_impersonation.go` under `staging/src/k8s.io/apiserver/pkg/endpoints/filters/impersonation/`. Test both filters (R12)
- [X] T010 [P] In `staging/src/k8s.io/apiserver/pkg/endpoints/filters/authorization.go`, make both authorization filters render an `APIStatus` found in the authorizer error with its own code and `Retry-After`. Walk aggregated errors through `Errors()`. Test that all other errors still give 500 (R3)
- [X] T011 [P] Add an exported WebSocket v5 stream server in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamserver.go`, reusing `webSocketServerStreams`. It gives a callback decoded stdin, stdout, stderr and resize, and sends back exit status. Test exit codes, resize and half-close in `streamserver_test.go` (R7)
- [X] T012 [P] Add an adapter in `staging/src/k8s.io/apiserver/pkg/util/proxy/tunnelserver.go` that serves WebSocket-tunnelled port-forward from a local SPDY handler, including `WriteHeader(101)`. Test in `tunnelserver_test.go` (R7)
- [X] T013 [P] Keep chunks out of shared machinery: disable their watch cache in `pkg/kubeapiserver/default_storage_factory_builder.go`, ignore them in `pkg/controller/garbagecollector/graph_builder.go`, and exclude them from admission in `pkg/kubeapiserver/admission/exclusion/resources.go`. In the same file, list `workloadaccessrequests/{approval,revocation,token}` as included. Extend the existing tests (R9)

### Common logic

- [X] T014 [P] Implement `pkg/workloadaccess/evaluate/` as pure functions over data and a clock, with table tests: effective phase from `data-model.md` `WorkloadAccessRequest.status.phase` and `WorkloadAccessRequest.status.expiresAt` (including the 24-hour lapse), JIT epoch match, verb and target match, candidate order, and pod ownership by UID and selector for each kind including Pod-ReplicaSet-Deployment (R4, R8). A request with no session limit gets the 1000-session safety ceiling
- [X] T015 [P] Implement `pkg/workloadaccess/identity/` with tests: `IsHuman`, `SamePerson` (same username, or same non-empty UID), both also applied to the original user, and `RequireClusterWide` (authorizer call with an empty namespace) (R5, R12; needs T009)
- [X] T016 [P] Implement `pkg/workloadaccess/recording/{frame,buffer,writer}.go` with tests: frame encoding, a bounded buffer that reports fill level and age of the oldest unsaved byte, and an idempotent chunk writer with the flush rules and names in R9. Follow `data-model.md` `WorkloadAccessRecordingChunk.spec.sequence` and `WorkloadAccessRecordingChunk.spec.data`
- [X] T017 [P] Define the kube-apiserver metrics from `contracts/operations.md` in `pkg/workloadaccess/metrics/metrics.go`. Later tasks increment them where the event happens (FR-046)

### Storage, configuration and controller shell

- [X] T018 [P] Implement `pkg/registry/access/workloadaccesssession/{doc,strategy}.go` and `storage/storage.go` with tests. Every write needs `RequireClusterWide`; `spec` is immutable. Enforce the transitions of `data-model.md` `WorkloadAccessSession.status.phase`, and immutability of `WorkloadAccessSession.spec.requestRef`, `WorkloadAccessSession.spec.user`, `WorkloadAccessSession.spec.approver`, `WorkloadAccessSession.spec.verb`, `WorkloadAccessSession.spec.target`, `WorkloadAccessSession.spec.command` and `WorkloadAccessSession.spec.grantTokenID`
- [X] T019 [P] Implement `pkg/registry/access/workloadaccessrecordingchunk/{doc,strategy}.go` and `storage/storage.go` with tests: cluster-scoped, server-only writes, no update at all, and clean-up labels that must match `data-model.md` `WorkloadAccessRecordingChunk.spec.sessionRef` and `WorkloadAccessRecordingChunk.spec.requestRef`
- [X] T020 Create `pkg/registry/access/rest/storage_access.go` serving sessions and chunks when the gate is on. Wire it in `pkg/controlplane/instance.go` (provider list and alpha versions disabled by default) and `instance_test.go`, and update `test/integration/etcd/data.go` (needs T018, T019)
- [X] T021 Add the three `--workload-access-recording-*-limit` flags in `pkg/controlplane/apiserver/options/options.go`. In `validation.go` there, refuse to start with the gate on if `access.k8s.io/v1alpha1` is not enabled or the `WorkloadAccess` admission plugin is unregistered or disabled. Name the flag to fix in each error; test each case
- [X] T022 Create an empty controller with a request queue in `pkg/controller/workloadaccess/{doc,controller}.go` and its configuration in `pkg/controller/workloadaccess/config/`. Wire it following `EvictionRequestController`: `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `pkg/controller/apis/config/`, `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/{access.go,controller_descriptor.go}` and `cmd/kube-controller-manager/app/options/`. Flags: `--concurrent-workload-access-syncs` and `--workload-access-retention`. Give it a role limited to what it uses in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`; later controller tasks extend that role
- [X] T023 Create the harness in `test/integration/workloadaccess/{main_test,util_test}.go`: one or two API servers sharing etcd, users `erin`, `lee`, `sam` and `olga` from `quickstart.md`, a fake kubelet that serves exec, attach and port-forward on UID routes (see the pattern in `test/integration/podlogs/podlogs_test.go`), and an etcd proxy that can delay or fail selected writes

**Checkpoint**: `make verify` passes and nothing changes with the gate off

---

## Phase 3: User Story 1 - Get approved access to a workload during an incident (Priority: P1) 🎯 MVP

**Goal**: An engineer files a request, another person approves it, and the ordinary commands work until it expires

**Independent Test**: In a JIT namespace, file as `erin`, approve as `lee`, and exec. Repeat without approval and with self-approval; both are refused

### Tests for User Story 1

- [X] T024 [P] [US1] Write `test/integration/workloadaccess/approval_test.go`: filing in a non-JIT namespace; client-supplied status ignored; service account requester; missing and unreadable targets give the same message; self-approval directly, by impersonation and through a service account; blank UIDs; stale generation and UID; approver from another namespace (scenarios 2, 4, 5, 7)
- [X] T025 [P] [US1] Write `test/integration/workloadaccess/session_test.go`: no request; wrong pod or verb; Deployment rollout; forged owner reference; standing exec through `admin`; non-upgrade request uses no session; request reused under the same name; state unreadable gives 503; cluster operator allowed and audited as outside a request (scenarios 1, 3, 6, 8)

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement `plugin/pkg/admission/workloadaccess/admission.go` with tests. For Namespaces, including `/status` and every other update subresource, allow changes to the JIT label or epoch only with cluster-wide `update namespaces`; assign a new epoch at each opt-in and never accept one from a client. For Pods and ReplicaSets in JIT namespaces, enforce the controller-reference rule in R8 (FR-004, FR-047)
- [X] T027 [US1] Register the plugin, on by default and before the webhook plugins, in `pkg/kubeapiserver/options/plugins.go` and `plugins_test.go`. It does nothing with the gate off. **Do not merge to the main branch before T061** (needs T026)
- [X] T028 [US1] Implement filing in `pkg/registry/access/workloadaccessrequest/{doc,strategy}.go` with tests: checks from "Create request" in `contracts/api.md`; server-set `data-model.md` `WorkloadAccessRequest.status.requester`, `WorkloadAccessRequest.status.jitEpoch`, `WorkloadAccessRequest.status.severitySince` and `WorkloadAccessRequest.status.resolvedTargets`; first entry in `WorkloadAccessRequest.status.history`. Refuse Node targets for now. Updates to `spec` follow data-model.md "Spec update rules" 1, 2, 3 and 7; refuse scope changes while Active for now (FR-001 to FR-007, FR-014)
- [X] T029 [US1] Implement approve and deny in `pkg/registry/access/workloadaccessrequest/approval.go` with tests, covering data-model.md "Approval rules" 1 to 4 in one compare-and-swap and honouring dry run. Set `data-model.md` `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.approved`, `WorkloadAccessRequest.status.approvals`, `WorkloadAccessRequest.status.firstApprovedAt` and `WorkloadAccessRequest.status.expiresAt`; on denial also `WorkloadAccessRequest.status.endedAt`, `WorkloadAccessRequest.status.endReason` and `WorkloadAccessRequest.status.endedBy`. Add the `decision` and `generation` audit annotations and record the approval metrics (FR-008 to FR-012)
- [X] T030 [US1] Add request storage in `pkg/registry/access/workloadaccessrequest/storage/storage.go` with `/status` (server only) and `/approval`, field selectors, and short name `war`. Count every phase change in `workload_access_requests_total` here, so expiry stored by the controller is included. Serve it from `pkg/registry/access/rest/storage_access.go`, add table columns in `pkg/printers/internalversion/printers.go`, and update `test/integration/etcd/data.go` (needs T028, T029)
- [X] T031 [US1] Add declarative validation tests in `test/declarative_validation/access/workloadaccessrequest/declarative_validation_test.go`, then run `make update` (needs T030)
- [X] T032 [P] [US1] Implement the grant authorizer in `pkg/workloadaccess/authorizer/grant.go` with tests: only `pods/{exec,attach,portforward}`, live reads, a reason that explains how to request access, and an `APIStatus` 503 when state is unreadable. Implement the conditions-aware methods too (R3, R4)
- [X] T033 [US1] Append the grant authorizer last in `newForConfig` in `pkg/kubeapiserver/authorizer/reload.go`, passing the loopback client through `pkg/kubeapiserver/authorizer/config.go` and `pkg/controlplane/apiserver/config.go`. Test that it survives a configuration reload (needs T032)
- [X] T034 [P] [US1] Implement counting in `pkg/workloadaccess/gate/count.go` with tests: add a session name to `data-model.md` `WorkloadAccessRequest.status.countedSessions` by compare-and-swap, re-evaluating the request each try; un-count only under the conditions in R6; 403 as soon as the limit is seen, 503 after 10 conflicts (FR-023)
- [X] T035 [US1] Define `SessionGate` and `Session` in `pkg/registry/core/pod/rest/sessiongate.go` and implement `Admit` in `pkg/workloadaccess/gate/gate.go`, following "Decision order" and "Responses" in `contracts/session-gate.md`. A JIT label with no epoch refuses everything not exempt. Create the Session before counting, with `data-model.md` `WorkloadAccessSession.spec.approver` taken from the scope in force and `WorkloadAccessSession.spec.command` truncated. Leave steps for capacity (US3), tokens (US6) and node pods (US9) to those stories (FR-019 to FR-022; needs T034)
- [X] T036 [US1] Implement the exec and attach handler in `pkg/workloadaccess/gate/stream.go`, with a basic recorder over T016 in `pkg/workloadaccess/recording/recorder.go`, with tests: serve SPDY and WebSocket v1-v4 through `cri-streaming`, v5 through T011; open a separate stream to kubelet on the UID-pinned route; record input before forwarding and output before showing it; mark the Session Active, then final. A failed dial marks it Failed and un-counts it (R6, R7; needs T035)
- [X] T037 [US1] Implement the port-forward handler in `pkg/workloadaccess/gate/portforward.go` with tests, using `cri-streaming` `ServePortForward` and T012. Record connections, not traffic, in `data-model.md` `WorkloadAccessSession.status.connections` (needs T035)
- [X] T038 [US1] Call the gate from `ExecREST`, `AttachREST` and `PortForwardREST` `Connect` in `pkg/registry/core/pod/rest/subresources.go`, after the existing `create` check and only for upgrade requests. A nil gate or nil Session keeps today's handlers. Pass the gate through `pkg/registry/core/pod/storage/storage.go`, `pkg/registry/core/rest/storage_core.go` and `pkg/controlplane/instance.go`. Extend `subresources_test.go` (needs T036, T037)
- [X] T039 [US1] With the gate on, add the request, `/approval`, `/revocation` and session columns of "Built-in roles" in `contracts/api.md`, and the requester and approver roles, to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Update `cluster-roles-featuregates.yaml` in `testdata/` there; `cluster-roles.yaml` must not change (FR-008, FR-039)
- [X] T040 [P] [US1] Create `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`, registered from `cmd.go` only when `KUBECTL_ACCESS` is `1` or `true`, and `safetext.go`, which escapes user-supplied text including C1 controls. Test both
- [X] T041 [US1] Add `request` (without Node hints), `list` and `describe` in `staging/src/k8s.io/kubectl/pkg/cmd/access/{request,list,describe}.go` with tests, per `contracts/kubectl.md` (needs T040)
- [X] T042 [US1] Add `approve` and `deny` in `staging/src/k8s.io/kubectl/pkg/cmd/access/decide.go` with tests: submit the UID and generation displayed, never retry a 409, and require `--yes` or `--generation` without a terminal (needs T040)
- [X] T043 [US1] Add `test/cmd/access.sh` for request, list, describe, approve and deny, and call it from `test/cmd/legacy-script.sh`. Skip when the resource is not served

**Checkpoint**: T024 and T025 pass. Suitable for a demo, but not for merging T027

---

## Phase 4: User Story 2 - End access on time or on demand (Priority: P1)

**Goal**: Expiry, revocation, completion and deletion stop new sessions and close open ones within 30 seconds

**Independent Test**: Open sessions, then expire, revoke, complete and delete the request in turn. New sessions are refused and open ones close within 30 seconds, with the controller stopped

### Tests for User Story 2

- [X] T044 [P] [US2] Write `test/integration/workloadaccess/ending_test.go`: session on server A with revocation on B; expiry with no controller; complete; delete; namespace leaving JIT mode; server A cut off from etcd; approving a final request; deleting a request that has sessions (SC-005)

### Implementation for User Story 2

- [X] T045 [US2] Implement `/revocation` in `pkg/registry/access/workloadaccessrequest/revocation.go` with tests and serve it from `storage/storage.go` there. Set `data-model.md` `WorkloadAccessRequest.status.endedAt`, `WorkloadAccessRequest.status.endReason` and `WorkloadAccessRequest.status.endedBy` once; `Completed` is for the requester only (FR-029)
- [X] T046 [US2] Implement the deletion rules of data-model.md "Deletion" in `pkg/registry/access/workloadaccessrequest/storage/storage.go` with tests, including delete-collection and the resource-version precondition (FR-038; needs T045)
- [X] T047 [P] [US2] Implement the per-server monitor in `pkg/workloadaccess/gate/monitor.go` with fake-clock tests: 5-second checks, a local expiry timer, and closure after 20 seconds without a successful check (R13)
- [X] T048 [US2] Register sessions with the monitor from `pkg/workloadaccess/gate/stream.go` and `portforward.go`. On closure, send the one-line explanation and set the `endReason` from "Closing" in `contracts/session-gate.md`. Close all sessions on API server shutdown (needs T047)
- [X] T049 [P] [US2] Store expiry and the 24-hour lapse from `pkg/controller/workloadaccess/expiry.go`, with tests. Set `data-model.md` `WorkloadAccessRequest.status.phase` and append history; the gate never relies on this (FR-013)
- [X] T050 [P] [US2] Add `revoke` and `complete` in `staging/src/k8s.io/kubectl/pkg/cmd/access/revoke.go` with tests, and extend `test/cmd/access.sh`

**Checkpoint**: T044 passes with and without the controller

---

## Phase 5: User Story 3 - Every session is recorded and attributable (Priority: P1)

**Goal**: Each session has its own complete, protected recording, and never continues without one

**Independent Test**: Run simultaneous sessions under one request and confirm separate, complete recordings with requester and approver. Block recording writes and confirm that sessions do not start or continue

### Tests for User Story 3

- [X] T051 [P] [US3] Write `test/integration/workloadaccess/protocols_test.go`: SPDY, WebSocket v4, v5 and tunnelled port-forward; exit codes, resize, half-close; simultaneous sessions with separate recordings
- [X] T052 [P] [US3] Write `test/integration/workloadaccess/recording_faults_test.go`: failed and delayed session and chunk writes, at start and mid-session; session, namespace and cluster limits; API server crash. No session outlives its recording by more than 30 seconds (SC-004)
- [X] T053 [P] [US3] Write `test/integration/workloadaccess/evidence_test.go`: requester, `admin` and a wildcard namespace Role cannot change sessions, chunks or request status; audit events carry the annotations in `contracts/operations.md`; chunk contents never appear in audit

### Implementation for User Story 3

- [X] T054 [US3] Extend the recorder from T036 in `pkg/workloadaccess/recording/recorder.go` with failure handling and limits, with tests: slow the stream from 50% full; close when the buffer is full or its oldest byte is 30 seconds old; share the 256 MiB process budget; warn at 80% and close at the session limit. Maintain `data-model.md` `WorkloadAccessSession.status.recording` and close at the limit of `WorkloadAccessSession.status.connections` (FR-032, FR-033)
- [X] T055 [P] [US3] Track namespace and cluster usage from session status in `pkg/workloadaccess/recording/usage.go` with tests, counting each chunk as at least 1 KiB. Set the byte gauges
- [X] T056 [US3] Add decision step 5 (capacity) to `pkg/workloadaccess/gate/gate.go`, and close open sessions when a namespace or cluster limit is reached. Pass in the limits from T021 (needs T054, T055)
- [X] T057 [US3] Write `data-model.md` `WorkloadAccessSession.status.lastHeartbeatTime` from `pkg/workloadaccess/gate/monitor.go`. In `pkg/controller/workloadaccess/sessions.go`, mark sessions silent for 3 minutes as `Interrupted` with an incomplete recording. Test both
- [X] T058 [US3] Set the session audit annotations in `pkg/workloadaccess/gate/audit.go`: identity annotations before the connection is hijacked, `end-reason` at the end. Test event order (FR-045)
- [X] T059 [P] [US3] Wrap the audit policy evaluator in `pkg/workloadaccess/audit/evaluator.go` to cap `/token` and chunks at `Metadata`, and install it in `pkg/controlplane/apiserver/config.go` when the gate is on. Test with a `RequestResponse` policy (FR-028, R10)
- [X] T060 [P] [US3] Implement retention and orphan clean-up in `pkg/controller/workloadaccess/cleanup.go` with tests: delete chunks, then the request, once the retention period after `data-model.md` `WorkloadAccessRequest.status.endedAt` has passed; delete chunks whose request is gone. Use paged, metadata-only lists. Emit the Warning Event on a Namespace at 80% of its limit (FR-040)
- [X] T061 [US3] Verify the P1 set: run `make test-integration WHAT=./test/integration/workloadaccess` with none skipped (see T108 for trees below 1.39), then the existing exec, attach and port-forward tests in `pkg/registry/core/pod/rest/` and `staging/src/k8s.io/apiserver/pkg/util/proxy/`. T027 may be merged after this

**Checkpoint**: All P1 stories work. This is the smallest set that may be enabled on a cluster

---

## Phase 6: User Story 4 - Adjust a request as the incident changes (Priority: P2)

**Goal**: Narrowing is immediate. Widening waits for approval of the difference while existing access continues

**Independent Test**: Widen an active request. The old scope keeps working, the addition is refused, then works immediately after approval

### Tests for User Story 4

- [X] T062 [P] [US4] Write `test/integration/workloadaccess/amendment_test.go`: every field widened, narrowed and mixed; denial leaves scope unchanged; open sessions survive; shortening into the past ends the request; over 8 hours in total refused; pending amendment lapses at the end; a changed amendment cannot be approved on an old review (SC-007)

### Implementation for User Story 4

- [X] T063 [P] [US4] Implement scope comparison and field-level diffs in `pkg/registry/access/workloadaccessrequest/scope.go`, table-tested over every row of rule 4 in data-model.md "Spec update rules", including removing a session limit and a target recreated with a new UID
- [X] T064 [US4] In `pkg/registry/access/workloadaccessrequest/strategy.go`, replace the refusal of scope changes while Active with rules 4 to 6. Maintain `data-model.md` `WorkloadAccessRequest.status.amendment`, `WorkloadAccessRequest.status.approved`, `WorkloadAccessRequest.status.expiresAt` and `WorkloadAccessRequest.status.history` with diffs, all in the same write (FR-015 to FR-018; needs T063)
- [X] T065 [US4] Extend `pkg/registry/access/workloadaccessrequest/approval.go` to approve or deny a pending amendment for its exact generation, and mark amendments `Lapsed` in every path that ends a request, including `revocation.go` there and `pkg/controller/workloadaccess/expiry.go` (needs T064)
- [X] T066 [US4] Show the pending difference in `describe.go` and only the difference in `decide.go`, both under `staging/src/k8s.io/kubectl/pkg/cmd/access/`, with tests

**Checkpoint**: T062 passes and User Story 1 tests still pass

---

## Phase 7: User Story 5 - One approval, one session (Priority: P2)

**Goal**: A namespace policy caps requests, and a single-session approval opens exactly one session

**Independent Test**: Set a policy of one session. Requests without a limit or with a higher one are refused; 50 simultaneous attempts across two API servers open one session

### Tests for User Story 5

- [X] T067 [P] [US5] Write `test/integration/workloadaccess/policy_test.go`: each policy field at filing and approval, and at amendment if US4 is present; refusals name the policy; tightening does not affect approved scope; policy unreadable gives 503
- [X] T068 [P] [US5] Write `test/integration/workloadaccess/single_session_test.go`: 50 simultaneous attempts through two API servers, with a short default run and the full 1,000 trials behind an environment variable; a second session after the first ends is refused (SC-006)

### Implementation for User Story 5

- [X] T069 [P] [US5] Implement `pkg/registry/access/workloadaccesspolicy/{doc,strategy}.go` and `storage/storage.go` with tests, applying `data-model.md` `WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.spec.maxSessions`, `WorkloadAccessPolicy.spec.maxDurationSeconds`, `WorkloadAccessPolicy.spec.allowedVerbs` and `WorkloadAccessPolicy.spec.allowNodeTargets`. Serve it from `pkg/registry/access/rest/storage_access.go`; add declarative validation tests in `test/declarative_validation/access/workloadaccesspolicy/` and update `test/integration/etcd/data.go`
- [X] T070 [US5] Enforce the live policy in `pkg/registry/access/workloadaccessrequest/policy.go`, called from filing, widening and approval (Approval rule 5), with tests (FR-041; needs T069)
- [X] T071 [US5] Add the Policy column of "Built-in roles" in `contracts/api.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and its golden files

**Checkpoint**: T067 and T068 pass, including one full 1,000-trial run

---

## Phase 8: User Story 6 - Use access through a terminal service (Priority: P2)

**Goal**: The requester can obtain a token that opens sessions under that request and does nothing else

**Independent Test**: Obtain a token, exec with it, then confirm that it cannot read, file, approve, obtain tokens, or use another request

### Tests for User Story 6

- [X] T072 [P] [US6] Write `test/integration/workloadaccess/token_test.go`: issue refused to anyone else, under impersonation, in dry run, and beyond the token limit; every other API operation refused, even with RBAC granted to `system:authenticated`; impersonated grant-token identity refused; works across an approved extension; stops on narrowing, revocation, expiry and deletion; never appears in audit, events or history

### Implementation for User Story 6

- [X] T073 [P] [US6] Implement issue and hash comparison in `pkg/workloadaccess/token/token.go`, and the `/token` endpoint in `pkg/registry/access/workloadaccessrequest/token.go`, with tests. Store only what `data-model.md` `WorkloadAccessRequest.status.grantTokens` allows. Serve it from `storage/storage.go` there (FR-024, FR-027)
- [X] T074 [US6] Implement the authenticator in `pkg/workloadaccess/token/authenticator.go` and wire it first and uncached in `pkg/kubeapiserver/authenticator/config.go`, for bearer header and WebSocket protocol tokens. It claims the prefix exclusively, so a rejected token never reaches another authenticator, and limits live lookups to 10 per second. Test all of these (R10; needs T073)
- [X] T075 [P] [US6] Implement `pkg/workloadaccess/authorizer/fence.go` with tests and put it first in `newForConfig` in `pkg/kubeapiserver/authorizer/reload.go`, ahead of the privileged-group authorizer. Test that it survives a reload (FR-025, R3)
- [X] T076 [US6] Handle token identities in `pkg/workloadaccess/authorizer/grant.go` and `pkg/workloadaccess/gate/gate.go`: only the token's own request, hash still listed, refused in non-JIT namespaces, user taken from the request. Set `data-model.md` `WorkloadAccessSession.spec.grantTokenID` and the `grant-token-id` annotation (FR-026; needs T074, T075)
- [X] T077 [US6] Add the `/token` column of "Built-in roles" in `contracts/api.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and its golden files

**Checkpoint**: T072 passes

---

## Phase 9: User Story 7 - Follow and review an incident (Priority: P2)

**Goal**: `view` holders follow requests and sessions. People given recording access replay sessions safely

**Independent Test**: As `sam`, read request history and fail to read a recording. Grant the recording-reader role and replay with original timing

### Tests for User Story 7

- [X] T078 [P] [US7] Write `test/integration/workloadaccess/review_test.go`: `view` sees history and sessions but gets 403 on recordings; a team lead can grant the reader role; reads are audited; a slow reader is not cut off; a missing chunk is reported, not hidden; each history entry becomes an Event, including after a controller restart

### Implementation for User Story 7

- [X] T079 [P] [US7] Implement `/recording` in `pkg/registry/access/workloadaccesssession/recording.go` with tests, per `contracts/api.md`. Read chunks one at a time by name. For a session whose `data-model.md` `WorkloadAccessSession.spec.target` is a non-delegated node, require the permission cluster-wide. Serve it from `pkg/registry/access/rest/storage_access.go` (FR-039)
- [X] T080 [US7] Add `recording` to the long-running subresources in `pkg/controlplane/apiserver/config.go` when the gate is on (needs T079)
- [X] T081 [US7] Add the `/recording` column and `system:workload-access-recording-reader` from `contracts/api.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and its golden files. Test that `admin` holds every rule of the three workload-access roles
- [X] T082 [P] [US7] Publish history as Events from `pkg/controller/workloadaccess/publish.go` with tests, using `data-model.md` `WorkloadAccessRequest.status.publishedSequence` as the cursor and the types in `contracts/operations.md` (FR-042)
- [X] T083 [P] [US7] Implement the replay filter in `staging/src/k8s.io/kubectl/pkg/cmd/access/terminalfilter.go` as an allow list per `contracts/kubectl.md`. Test OSC, DCS, APC, mode changes, status queries, C1 controls and sequences split across frames, and add a fuzz test (FR-034)
- [X] T084 [US7] Add `replay` in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` with tests: original timing, `--no-timing`, connection list for port-forward, a notice for incomplete recordings, and style reset on interrupt (needs T083)
- [X] T085 [P] [US7] Add `watch` in `staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go` with tests, following request history and resuming after a dropped watch
- [X] T086 [US7] Add approvals, sessions and history to `staging/src/k8s.io/kubectl/pkg/cmd/access/describe.go` with tests, and extend `test/cmd/access.sh`

**Checkpoint**: T078 passes and quickstart scenarios 7 and 8 work

---

## Phase 10: User Story 8 - Escalate an unanswered sev1 (Priority: P2)

**Goal**: A sev1 request undecided for 10 minutes alerts more people and grants nothing

**Independent Test**: File a sev1 request and advance 10 minutes. One escalation is published, the request stays Pending, and a cluster operator can approve it

### Tests for User Story 8

- [X] T087 [P] [US8] Write `test/integration/workloadaccess/escalation_test.go` with a local HTTPS receiver: one escalation only; severity raised later starts the clock then; no access granted; operator approval works; receiver down does not delay approval or access; payload has no token, hash or session content

### Implementation for User Story 8

- [X] T088 [P] [US8] Implement `pkg/controller/workloadaccess/escalation.go` with fake-clock tests, measuring from `data-model.md` `WorkloadAccessRequest.status.severitySince` and setting `WorkloadAccessRequest.status.escalatedAt` and a history entry in one write (FR-044)
- [X] T089 [P] [US8] Implement `pkg/controller/workloadaccess/notify.go` with tests: payload from `contracts/operations.md`, separate queue, retries for up to 1 hour, no redirects, and the failure metric in `pkg/controller/workloadaccess/metrics.go` (FR-043)
- [X] T090 [US8] Send published history entries to the notifier from `pkg/controller/workloadaccess/publish.go` without blocking Events. Add `--workload-access-notification-config-file` in `cmd/kube-controller-manager/app/options/` and its configuration types, refusing to start without HTTPS and a client credential (needs T089, T082)

**Checkpoint**: T087 passes

---

## Phase 11: User Story 9 - Debug a node (Priority: P3)

**Goal**: Approved node access through a protected debugging pod that only the requester can enter

**Independent Test**: Request a delegated and a non-delegated node and check who can approve each. Only the requester can enter, and the pod is removed when the request ends

### Tests for User Story 9

- [X] T091 [P] [US9] Write `test/integration/workloadaccess/node_test.go`: approval with and without delegation, including when the team has pods on the node; `portforward` refused; `allowNodeTargets: false` refused; team lead, other requesters and cluster operators refused entry; filing in `kube-workload-access` refused; pod created with the right spec and removed within 60 seconds of each kind of ending; recordings of a non-delegated node session refused to `admin`

### Implementation for User Story 9

- [X] T092 [P] [US9] Implement `pkg/registry/access/nodeaccessdelegation/{doc,strategy}.go` and `storage/storage.go` with tests, applying `data-model.md` `NodeAccessDelegation.spec.namespace` and `NodeAccessDelegation.spec.nodeNames`. Serve it from `pkg/registry/access/rest/storage_access.go`, add declarative validation tests in `test/declarative_validation/access/nodeaccessdelegation/`, and update `test/integration/etcd/data.go`. Leave it out of every built-in namespace role
- [X] T093 [US9] Accept Node targets in `pkg/registry/access/workloadaccessrequest/strategy.go`, refusing requests filed in `kube-workload-access`. Apply Approval rule 6 in `approval.go` there, storing `nodeDelegated` in `data-model.md` `WorkloadAccessRequest.status.approved`, and telling the approver when a cluster operator is needed. Test both (FR-035; needs T092)
- [X] T094 [P] [US9] Implement `pkg/controller/workloadaccess/nodeenvironment.go` with tests: create the namespace and pod as in R11; record the pod in `data-model.md` `WorkloadAccessRequest.status.nodeEnvironments` before reporting it ready; report `NodeEnvironmentFailed` when the image is unset; remove the pod within 60 seconds of the request ending or the node being narrowed away; remove orphans. Add `--workload-access-node-debug-image` in `cmd/kube-controller-manager/app/options/` and extend the controller role (FR-036, FR-037)
- [X] T095 [US9] Add the `kube-workload-access` rules to `pkg/workloadaccess/authorizer/grant.go`, `pkg/workloadaccess/authorizer/fence.go` (if US6 is present) and `pkg/workloadaccess/gate/gate.go`: match by pod UID, no exemption for cluster operators, always required whatever the namespace label. Set node and `nodeDelegated` in `data-model.md` `WorkloadAccessSession.spec.target` (needs T093)
- [X] T096 [P] [US9] In `staging/src/k8s.io/kubectl/pkg/cmd/exec/exec.go`, continue without the pod when its GET is Forbidden and a pod was named directly. Cover both the `PodName` and resource-builder paths in `exec_test.go`; all other errors are unchanged
- [X] T097 [P] [US9] Accept `node/x` in `request.go` and print the entry command in `describe.go`, both under `staging/src/k8s.io/kubectl/pkg/cmd/access/`, with tests
- [X] T098 [US9] Add a Linux-only node debugging test with a real kubelet to `test/e2e/auth/workloadaccess.go`, labelled for the feature gate: approve, enter, and confirm removal

**Checkpoint**: T091 passes and quickstart scenarios 12 and 13 work

---

## Phase 12: User Story 10 - Roll out safely (Priority: P3)

**Goal**: Operators can enable the feature, onboard one namespace at a time, and back out

**Independent Test**: Compare access with the gate off, with it on in a non-JIT namespace, and in a JIT namespace before and after backing out

### Tests for User Story 10

- [X] T099 [P] [US10] Write `test/integration/workloadaccess/rollout_test.go`: gate off gives today's behaviour and no API group; non-JIT namespace unchanged; team lead with `update` on their Namespace cannot change the label or epoch, directly or through `/status`; opt-out ends active requests; opting in again does not revive them; restart with the gate off and stored requests present (SC-012)

### Implementation for User Story 10

- [X] T100 [US10] In `pkg/controller/workloadaccess/namespace.go`, revoke Pending and Active requests whose `data-model.md` `WorkloadAccessRequest.status.jitEpoch` no longer matches the Namespace, after confirming with a live read. Test it. The gate and monitor already refuse them (FR-030)
- [X] T101 [P] [US10] Write `docs/workload-access-migration.md` (FR-049, R16): enabling order and back-out order; onboarding steps; affected roles; the check for forged owner references before opt-in; other permissions that give similar access; encryption at rest; typed passwords in recordings; audit policies that lose evidence; recording limits and retention; processes that outlive a closed session; older kubectl versions; `system:admin` cannot approve
- [X] T102 [US10] Follow the guide from start to back-out on a local cluster and correct `docs/workload-access-migration.md` where it differs (needs T101)

**Checkpoint**: T099 passes

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T103 [P] Add pod exec, attach and port-forward under an approved request, with revocation, to `test/e2e/auth/workloadaccess.go`, against a real kubelet (coordinate with T098, same file)
- [X] T104 [P] Add a scale test in `test/integration/workloadaccess/scale_test.go`: 100 open sessions with admission overhead under 1 second at p99, bounded buffers, and recordings near the cluster limit during clean-up. Off by default, enabled by an environment variable (SC-008)
- [X] T105 [P] Add `test/integration/workloadaccess/isolation_test.go`: with two team namespaces, neither team's lead or engineer can reach the other's pods, requests, tokens, recordings or nodes by any endpoint in `contracts/api.md` (SC-011)
- [X] T106 Review every refusal in `pkg/registry/access/`, `pkg/workloadaccess/` and `plugin/pkg/admission/workloadaccess/` against the error tables in `contracts/`: each states the reason and next step, and none reveals an object the user may not see (FR-048)
- [X] T107 Run `make update && make verify` and the unit test commands in `specs/001-jit-workload-access/quickstart.md`. Confirm that `cluster-roles.yaml` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` is unchanged
- [X] T108 Run the integration suite in `test/integration/workloadaccess/` and all scenarios in `specs/001-jit-workload-access/quickstart.md` with no test skipped. If the tree is still below 1.39, do this in a scratch worktree with `DefaultKubeBinaryVersion` raised locally, never commit that change, and say so in the results

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup -> Foundational -> US1 -> US2 -> US3 -> P1 release gate (T061)
                                                |-> US4
                                                |-> US5
                                                |-> US6
                                                |-> US7 -> US9
                                                |      '-> US8
                                                '-> US10
All wanted stories -> Polish
```

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | - |
| US2 | US1 | There must be sessions to end |
| US3 | US1, and US2 for closing | Uses the monitor to close sessions |
| US4, US5, US10 | P1 stories | Independent of each other. T070 covers amendments only if US4 is present; whichever lands second adds that call and test |
| US6 | P1 stories | The extension case in T072 also needs US4 |
| US7 | P1 stories | - |
| US8 | US7 | T090 uses the publisher from T082 |
| US9 | P1 stories | The recording check in T091 needs US7, and its policy check needs US5. If US6 lands later, it must add the node namespace to the fence |

### Within Each User Story

Write the integration tests first, then common logic, registry, gate or controller, roles, and kubectl.

### Files changed by several stories

Do not edit these in parallel across stories: `gate.go`, `grant.go`, the request `strategy.go`, `approval.go` and `storage.go`, `storage_access.go`, `bootstrappolicy/policy.go` with its golden files, `describe.go`, `test/cmd/access.sh`, and anything produced by `make update`.

### Parallel Opportunities

- **Foundational**: T009 to T013 are independent of the API types except T013, which needs only the group name. T014 to T017 can follow T007 together, with T015 after T009. T018 and T019 run together after T015 and T008
- **After T061**: US4, US5, US6, US7 and US10 can be staffed separately, with the shared files above merged one at a time

---

## Parallel Examples

```text
US1:  T024 + T025; then T026 + T032 + T034 + T040
US2:  T047 + T049 + T050
US3:  T051 + T052 + T053; then T055 + T059 + T060
US4:  T062 + T063
US5:  T067 + T068 + T069
US6:  T072 + T073 + T075
US7:  T078 + T079 + T082 + T083 + T085
US8:  T087 + T088 + T089
US9:  T091 + T092 + T094 + T096 + T097
US10: T099 + T101
```

---

## Implementation Strategy

### MVP First

1. Complete Setup, Foundational and User Story 1, then validate on a development cluster. This is the demonstrable MVP.
2. Complete User Stories 2 and 3 and pass T061. **This is the smallest set that may be merged as usable**: access that does not end, or evidence that can be lost, is not a safe product.

### Incremental Delivery

After T061, add US4 and US5 (Helios Bank's condition), then US7 and US8, then US6, US10 and US9. If time runs short before code freeze (2027-02-12), US6 and US9 can leave Alpha; their operations then stay refused. T101 is required for Alpha in any case.

### Before starting

- The spec's decisions that differ from the PRD await product-owner approval. Confirm them before T028; reversing widening, node approval or token scope changes T064, T093 and T073.
- The enhancement proposal and API review should start with T004.

---

## Notes

- Split pull requests along the plan's delivery table. Send each shared-code hook (T009 to T013) to its owners separately.
- Commit messages must not contain `@mentions`, `fixes #...` or `Co-authored-by:`. Pull requests must disclose AI use; the human author is responsible for all changes (see `CONTRIBUTING.md`).
