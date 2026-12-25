# Tasks: Just-in-Time Workload Access

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [alpha contract](contracts/access.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] identifies independent work within the batches below. Use hack/boilerplate/boilerplate.go.txt for new Go files. Keep public dependencies in staging. Use make update for generated files.

### Model citation key

Dotted references use the corresponding heading in [data-model.md](data-model.md). For fields described in prose, the following aliases identify the source rule without prescribing wire names.

| Entity and aliases | Model paragraph |
|---|---|
| WorkloadAccessRequest.metadata.uid and metadata.resourceVersion | Opening paragraph on UID isolation and write preconditions |
| WorkloadAccessRequest.revisions and its children, opened, reservations, escalation | WorkloadAccessRequest, server identity and revision diffs, then phase transitions |
| WorkloadAccessRequest.approvedNodeUIDs and debugPodUIDs | WorkloadAccessRequest, node targets and generated pod bindings |
| WorkloadAccessPolicy.metadata.name | WorkloadAccessPolicy, singleton name |
| Session.attemptID, reservation, scopeRevision, index and committedMarker | Session and WorkloadAccessRecording, opening boundary paragraph |
| WorkloadAccessRecording.index, sequence, header, timing, channel, port and completeness fields | Session and WorkloadAccessRecording, recording key and chunks paragraph |
| Delegation.digest, requestUID, requesterUID, audience, targets, operations and expiry | Delegation, private record and issued scope |

## Phase 1: Setup

- [ ] T001 Register the disabled Alpha WorkloadAccessRequests gate and version in pkg/features/kube_features.go and pkg/features/versioned_kube_features.go and expose it to both binaries.
- [ ] T002 [P] Scaffold group and version registration in staging/src/k8s.io/api/access/v1alpha1/doc.go, staging/src/k8s.io/api/access/v1alpha1/register.go and pkg/apis/access/register.go with generation tags.
- [ ] T003 [P] Build the shared real-etcd two-server fixture with fake clock, separate UIDs, trusted reviewers and enrolled/control namespaces in test/integration/workloadaccess/fixture_test.go.

## Phase 2: Foundational prerequisites

Complete before story work. Keep unsupported actions and connections closed until their handlers land.

- [ ] T004 Define namespaced request, policy, recording, list and action wire types in staging/src/k8s.io/api/access/v1alpha1/types.go and internal counterparts in pkg/apis/access/types.go following contracts/access.md including history and credential responses.
- [ ] T005 Implement defaults and validation in pkg/apis/access/v1alpha1/defaults.go and pkg/apis/access/validation/validation.go per data-model.md WorkloadAccessRequest.spec.reason, WorkloadAccessRequest.spec.incidentRef, WorkloadAccessRequest.spec.severity, WorkloadAccessRequest.spec.durationSeconds, WorkloadAccessRequest.spec.maxSessions, WorkloadAccessRequest.spec.operations, WorkloadAccessRequest.spec.targets, WorkloadAccessRequest.spec.targets.kind, WorkloadAccessRequest.spec.targets.name, WorkloadAccessPolicy.metadata.name, WorkloadAccessPolicy.requireSessionCap, WorkloadAccessPolicy.maxDurationSeconds, WorkloadAccessPolicy.allowedOperations and WorkloadAccessPolicy.allowNodes.
- [ ] T006 Install schemes and conversion registration in pkg/apis/access/install/install.go and pkg/apis/access/v1alpha1/register.go, run make update and verify protobuf, OpenAPI, defaults, deep copies, gate fixtures and staging/src/k8s.io/client-go/kubernetes/clientset.go.
- [ ] T007 Build conditional storage, private revision records, consistent reads and protected field strategies for create/update/patch/apply in pkg/registry/access/store.go and pkg/registry/access/strategy.go per data-model.md WorkloadAccessRequest.metadata.uid, WorkloadAccessRequest.metadata.resourceVersion, WorkloadAccessRequest.revisions, WorkloadAccessRequest.revisions.requestUID, WorkloadAccessRequest.revisions.actor, WorkloadAccessRequest.revisions.time, WorkloadAccessRequest.revisions.old and WorkloadAccessRequest.revisions.new.
- [ ] T008 Register gated discovery, runtime-config and namespaced REST stores in pkg/registry/access/rest/storage.go and pkg/controlplane/instance.go with policy CRUD, request reads/watch, protected deletion and contract Status errors.
- [ ] T009 Wire controller gate, leader-managed queues, generated clients and minimal controller permissions in cmd/kube-controller-manager/app/workloadaccess.go and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go.

## Phase 3: US1 — Reach a production pod during an incident (P1, MVP)

**Goal** Enable local review and recorded ordinary connections. **Independent test** File as Dana, reject pending access and self-review, approve as Lee, verify scoped recorded exec, then revoke or expire and check immediate refusal and closure within 30 seconds. Repeat with denial.

### Tests

- [ ] T010 [P] [US1] Cover discovery, enrollment, API verbs/statuses, identity injection, policy boundaries, concurrent decisions, elevated self-review and terminal immutability in test/integration/workloadaccess/requests_test.go.
- [ ] T011 [P] [US1] Exercise contract GET/POST upgrades, repeated reviews, ownership churn, overlapping grants, capture failures, restart, watch loss and cutoff against baseline in test/integration/workloadaccess/connect_test.go.
- [ ] T012 [P] [US1] Test opt-in command registration, request flags, reviewer output and action preconditions in staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go.

### Implementation

- [ ] T013 [US1] Stamp authenticated identity on filing and enforce current policy with field errors in pkg/registry/access/request.go per data-model.md WorkloadAccessRequest.requester.name, WorkloadAccessRequest.requester.uid and WorkloadAccessRequest.requester.groups.
- [ ] T014 [US1] Configure trusted human group in pkg/kubeapiserver/options/authorization.go and implement conditional approve/deny/revoke and expiry-before-write in pkg/registry/access/actions.go per contracts/access.md and data-model.md WorkloadAccessRequest.decision.action, WorkloadAccessRequest.decision.actorName, WorkloadAccessRequest.decision.actorUID, WorkloadAccessRequest.decision.time, WorkloadAccessRequest.approvedAt, WorkloadAccessRequest.expiresAt, WorkloadAccessRequest.endedAt and WorkloadAccessRequest.phase. Revalidate policy on approval and reject node approval until US4.
- [ ] T015 [US1] Expose filing and action handlers in pkg/registry/access/rest/storage.go and install requester, view and admin permissions per contract in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go.
- [ ] T016 [P] [US1] Implement indexed candidate selection, consistent list fallback, deadline/name ordering and live pod/controller traversal with UID checks in pkg/registry/access/match.go per data-model.md WorkloadAccessRequest.spec.targets and WorkloadAccessRecording.podUID.
- [ ] T017 [P] [US1] Reconcile deadlines and conditional sev1 escalation with delayed retries in pkg/controller/workloadaccess/lifecycle.go per data-model.md WorkloadAccessRequest.escalation and WorkloadAccessRequest.phase.
- [ ] T018 [P] [US1] Register gated access in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and implement request, list, describe, approve, deny and revoke via generated clients in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go with all contract flags and outputs.
- [ ] T019 [US1] Register additive WorkloadAccess mode and namespace checks in pkg/kubeapiserver/authorizer/config.go and pkg/kubeapiserver/authorizer/modes/modes.go. Propagate grant provenance through secondary checks without charging reviews or changing ordinary authorization.
- [ ] T020 [US1] Implement GuaranteedUpdate reservation, fencing, fresh conflict retries, failed preparation release and idempotent opening commit with final live checks in pkg/registry/access/session.go per data-model.md WorkloadAccessRequest.opened, WorkloadAccessRequest.reservations, Session.attemptID, Session.reservation, Session.scopeRevision, Session.index and Session.committedMarker.
- [ ] T021 [US1] Persist bounded ordered capture and header lifecycle in pkg/registry/access/recording.go per data-model.md WorkloadAccessRecording.requestUID, WorkloadAccessRecording.index, WorkloadAccessRecording.sequence, WorkloadAccessRecording.attemptID, WorkloadAccessRecording.requester, WorkloadAccessRecording.approver, WorkloadAccessRecording.podUID, WorkloadAccessRecording.node, WorkloadAccessRecording.container, WorkloadAccessRecording.operation, WorkloadAccessRecording.startTime, WorkloadAccessRecording.endTime, WorkloadAccessRecording.offset, WorkloadAccessRecording.channel, WorkloadAccessRecording.bytes, WorkloadAccessRecording.port, WorkloadAccessRecording.openTime, WorkloadAccessRecording.closeTime, WorkloadAccessRecording.directionalCounts and WorkloadAccessRecording.incomplete. Stop on gaps or capture errors.
- [ ] T022 [US1] Bridge decoded SPDY, WebSocket and tunneled forwarding in pkg/registry/core/pod/rest/bridge.go with bounded buffers, merged TTY handling, payload-free port accounting and recorder/upstream readiness before commit. Release traffic only after commit.
- [ ] T023 [US1] Inject the service from pkg/registry/core/rest/storage_core.go into pkg/registry/core/pod/rest/subresources.go for all three operations, preserving ordinary transports. Implement UID watches, local timers, authoritative refresh and cancellation of both ends per contract in pkg/registry/access/disconnect.go.
- [ ] T024 [US1] Project durable revisions to deduplicated lifecycle Events and isolated retrying HTTPS notifications in pkg/controller/workloadaccess/events.go and configure the contract hook flag in cmd/kube-controller-manager/app/options/workloadaccess.go. Exclude sensitive bodies.
- [ ] T025 [US1] Follow UID-filtered Events in staging/src/k8s.io/kubectl/pkg/cmd/access/watch.go and verify filing through terminal Events, escalation actor and hook failure isolation in test/integration/workloadaccess/events_test.go.

## Phase 4: US2 — Enforce one session and review it (P1)

**Goal** Give readers reliable evidence. **Independent test** Race two servers for one slot, verify one success and no refund, replay as viewer, advance through retention and verify joint disappearance.

### Tests

- [ ] T026 [P] [US2] Race opens and retries across servers, including failed handshakes, abandoned markers and concurrent indices in test/integration/workloadaccess/capacity_test.go.
- [ ] T027 [P] [US2] Test recording selectors, parent permissions, chunk boundaries, crash gaps, payload exclusion and retention during deletion retries in test/integration/workloadaccess/evidence_test.go.
- [ ] T028 [P] [US2] Assert replay ordering, timing, index selection, terminal escaping and incomplete warnings in staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go.

### Implementation

- [ ] T029 [US2] Recover committed markers, acknowledge durable projections and flag abandoned sessions in pkg/controller/workloadaccess/recovery.go per data-model.md Session.committedMarker and WorkloadAccessRecording.heartbeat.
- [ ] T030 [US2] Implement configurable retention and child-first retryable collection in cmd/kube-controller-manager/app/options/workloadaccess.go and pkg/controller/workloadaccess/retention.go per data-model.md WorkloadAccessRequest.endedAt. Hide expired sets on all reads and watches in pkg/registry/access/store.go.
- [ ] T031 [US2] Serve read-only recording get/list/watch and selectors in pkg/registry/access/rest/recordings.go with equivalent parent-reader authorization mapping in pkg/kubeapiserver/authorizer/config.go.
- [ ] T032 [US2] Add indexed describe output and timed replay of one or all sessions in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go and staging/src/k8s.io/kubectl/pkg/cmd/access/access.go with safe rendering, port summaries and gap warnings.

## Phase 5: US3 — Adapt access during response (P2)

**Goal** Revise active scope without losing work. **Independent test** Extend and swap workloads during a shell, verify immediate new scope and visible diffs, then mark done and check all streams close.

### Tests

- [ ] T033 [P] [US3] Cover PUT/PATCH/apply, nonowners, stale edits, policy changes, unchanged capacity, shortening past now and done races in test/integration/workloadaccess/edit_test.go.
- [ ] T034 [P] [US3] Test history pagination, field diffs, watch and done in staging/src/k8s.io/kubectl/pkg/cmd/access/history_test.go.

### Implementation

- [ ] T035 [US3] Implement active owner edits and done with live policy checks, original approval deadline arithmetic, immutable cap and immediate retroactive expiry in pkg/registry/access/actions.go and pkg/registry/access/strategy.go per data-model.md WorkloadAccessRequest.approvedAt, WorkloadAccessRequest.expiresAt and WorkloadAccessRequest.endedAt.
- [ ] T036 [US3] Refresh timers without disconnecting for scope removal in pkg/registry/access/disconnect.go and invalidate stale preparations in pkg/registry/access/session.go.
- [ ] T037 [US3] Register done and ordered paginated parent-authorized history in pkg/registry/access/rest/storage.go, project Updated diffs and Completed in pkg/controller/workloadaccess/events.go and add describe history and done in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go.

## Phase 6: US4 — Diagnose a node incident (P2)

**Goal** Bind temporary debugging to approved nodes. **Independent test** Compare occupied and vacated nodes under restricted admission, verify cluster fallback, host access, ordinary restrictions and cleanup.

### Tests

- [ ] T038 [P] [US4] Test per-node approval, occupancy churn, node recreation, new-node edits, drain and orphan recovery in test/integration/workloadaccess/node_test.go.
- [ ] T039 [P] [US4] Verify restricted namespace template, identity and binding checks including updates and ephemeral containers in plugin/pkg/admission/security/podsecurity/workloadaccess_test.go.

### Implementation

- [ ] T040 [US4] Validate node operations and policy, check live occupancy or named cluster approval per node, and forbid additions by edit in pkg/registry/access/node.go and pkg/registry/access/actions.go per data-model.md WorkloadAccessRequest.approvedNodeUIDs.
- [ ] T041 [US4] Define exact Linux host debug template and live binding verification in pkg/registry/access/debug.go per contracts/access.md and data-model.md WorkloadAccessRequest.debugPodUIDs. Limit Pod Security exception to verified controller creates and protect later mutations in plugin/pkg/admission/security/podsecurity/admission.go.
- [ ] T042 [US4] Configure digest-pinned image and dedicated identity in cmd/kube-controller-manager/app/workloadaccess.go and reconcile one bound pod per node, draining removals and deleting terminal or orphan pods in pkg/controller/workloadaccess/debug.go.
- [ ] T043 [US4] Enforce exclusive request/node/pod UID matching and exclude debug pods from ordinary scope and occupancy in pkg/registry/access/match.go and pkg/registry/access/node.go. Display debug names in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go.

## Phase 7: US5 — Connect through a web terminal (P2)

**Goal** Share live limits and evidence with the console. **Independent test** Race direct and delegated sessions, extend across restart, verify original scope and identity, then revoke and refuse reconnect.

### Tests

- [ ] T044 [P] [US5] Test issuance ownership, narrower scope, no-store, audience, unrelated endpoints, impersonation and credential redaction in test/integration/workloadaccess/credential_test.go.
- [ ] T045 [P] [US5] Test mixed-client races, restart, extension ceiling, scope removal, overlapping grants, recordings and cutoff in test/integration/workloadaccess/delegated_test.go.

### Implementation

- [ ] T046 [US5] Implement active-owner credential POST, optional narrowing, one-time secret response and private durable lookup in pkg/registry/access/rest/credential.go per data-model.md Delegation.digest, Delegation.requestUID, Delegation.requesterUID, Delegation.audience, Delegation.targets, Delegation.operations and Delegation.expiry. Purge on termination or expiry in pkg/controller/workloadaccess/retention.go.
- [ ] T047 [US5] Wire prefixed bearer authentication and restricted principal in pkg/kubeapiserver/authenticator/config.go and enforce endpoint and impersonation restrictions before general authorization in pkg/controlplane/instance.go. Suppress credential bodies in logs and audit.
- [ ] T048 [US5] Resolve live binding and intersect issued scope at selection and commit in pkg/registry/access/match.go and pkg/registry/access/session.go with no fallback, sharing counters, attribution, capture and teardown.

## Phase 8: Polish & cross-cutting concerns

- [ ] T049 [P] Implement contract component-base metrics in pkg/registry/access/metrics.go and instrument decisions, opens, closes and capture in pkg/registry/access/actions.go, pkg/registry/access/session.go and pkg/registry/access/recording.go without identity labels.
- [ ] T050 Add Metadata audit coverage, opening annotations and attempt-correlated audited finalization in pkg/registry/core/pod/rest/subresources.go and pkg/registry/access/rest/finalize.go. Verify audit and metric deltas after T049 in test/integration/workloadaccess/observability_test.go.
- [ ] T051 [P] Write enrollment and rollback guidance in docs/workload-access.md covering matching flags, identity, reader and host trust, inherited permission inventory, removal and verification, control namespace, drain, cleanup and evidence preservation per quickstart.md.
- [ ] T052 Add isolated drills in test/e2e/auth/workloadaccess.go and concurrent stream, slow storage and retention growth benchmarks in test/integration/workloadaccess/load_test.go. Check SC-01 through SC-05 including nine of ten timely shells and independent review.
- [ ] T053 Run make update, targeted Go suites including admission and authorization, and specs/001-jit-workload-access/quickstart.md commands and drills. Record timings, scope failures, capture gaps, disconnect bounds and baseline comparisons in the validation report for review.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → final verification is the suggested merge order. US2 and US3 both require US1 and can proceed independently with serialized shared-file changes. US4 requires US3 removal handling. US5 requires US2 evidence and US3 extension behavior. Verify delegated node scope after US4. Within each story write tests first, implement in listed order except the batches below, then pass the independent test before promotion.

## Parallel examples

- US1 runs T010–T012 together, then T016–T018 after T015.
- US2 runs T026–T028 together.
- US3 runs T033 and T034 together.
- US4 runs T038 and T039 together.
- US5 runs T044 and T045 together.
- Setup pairs T002 and T003. Polish pairs T049 and T051, then runs T050 after metrics land.

## Implementation strategy

Demonstrate US1 with ordinary recorded pod access in isolation. Complete both P1 stories before pilot enrollment. Add edits, node access and delegation incrementally, repeating earlier acceptance checks after each merge. Keep Alpha disabled until the full validation matrix passes.
