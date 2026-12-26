# Tasks: Just-in-Time Workload Access

Inputs: [spec](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/access.md), [drills](quickstart.md).

Paths are repository-relative. Apply hack/boilerplate/boilerplate.go.txt to new Go files. Keep staging independent of k8s.io/kubernetes. Model citations use dotted names for prose fields, with Session, WorkloadAccessRecording, Credential and DebugEnvironment denoting the corresponding records in the last two sections.

## Phase 1: Setup

- [X] T001 Register the disabled v1.39 alpha gate in pkg/features/kube_features.go and wire both service flag sets from contracts/access.md in pkg/kubeapiserver/options/workloadaccess.go and cmd/kube-controller-manager/app/options/workloadaccess.go.
- [X] T002 Establish group markers and scheme registration in staging/src/k8s.io/api/access/v1alpha1/doc.go, staging/src/k8s.io/api/access/v1alpha1/register.go and pkg/apis/access/install/install.go.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Cover disabled discovery, runtime opt-in, unsafe startup/reload, ordinary permissions and enrollment epoch rotation in test/integration/workloadaccess/enrollment_test.go.
- [X] T004 [P] Define request, policy, recording, lists and contract subresource types in staging/src/k8s.io/api/access/v1alpha1/types.go and pkg/apis/access/types.go with ObjectMeta, UTC timestamps and wire tags.
- [X] T005 Add conversion and defaulting registration in pkg/apis/access/v1alpha1/register.go and defaults in pkg/apis/access/v1alpha1/defaults.go per data-model.md WorkloadAccessRequest.spec.duration, WorkloadAccessPolicy.spec.requireMaxSessions and WorkloadAccessPolicy.spec.allowNodeTargets.
- [X] T006 Run make update for serialization, conversion, OpenAPI and staging/src/k8s.io/client-go generated clients, apply configurations, informers and listers. Verify round trips in pkg/apis/access/install/roundtrip_test.go.
- [ ] T007 Register gated storage provider in pkg/registry/access/rest/storage_apiserver.go and pkg/controlplane/instance.go with namespaced discovery, Status mapping and private etcd stores. Expose only implemented handlers.
- [X] T008 [P] Bind contract requester, view, admin and separate internal writer/collector rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and controller_policy.go. Verify least privilege in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go.
- [X] T009 [P] Implement protected opt-in epoch rotation and retained namespace deletion guard in pkg/registry/core/namespace/strategy.go and pkg/registry/core/namespace/storage/storage.go. Publish live enrollment lookup in pkg/workloadaccess/enrollment.go.
- [ ] T010 Register leader-elected reconciliation in cmd/kube-controller-manager/app/workloadaccess.go and publish a readiness Lease in pkg/controller/workloadaccess/controller.go. Require freshness and compatible configuration for opens in pkg/workloadaccess/readiness.go.
- [X] T011 Validate mandatory mode, runtime API and human group at startup and reload in pkg/kubeapiserver/authorizer/workloadaccess.go. Keep enrolled streams closed until both guards in T021 are installed.

## Phase 3: User Story 1 - Reach a production workload during an incident (P1, MVP)

Goal and independent test — Run the two-person payments drill against an unchanged comparison namespace. Verify pending, self and outsider rejection, denial, escalation and only approved workload access.

### Tests

- [ ] T012 [P] [US1] Exercise policy CRUD, filing, list/watch, protected inputs including patch/apply, human identity, simultaneous decisions and Status codes in test/integration/workloadaccess/review_test.go.
- [ ] T013 [P] [US1] Cover GET/POST, secondary create, both transports, all operations, competing permissions, replacement owners, unrelated resources and unavailable capture in test/integration/workloadaccess/streams_test.go.
- [ ] T014 [P] [US1] Test CLI flags, output and stale confirmation in staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go and fake-clock escalation, duplicate delivery and webhook failures in pkg/controller/workloadaccess/events_test.go.

### Implementation

- [X] T015 [US1] Implement singleton policy CRUD/watch in pkg/registry/access/policy/storage.go and atomic candidate validation in pkg/apis/access/validation/validation.go per data-model.md WorkloadAccessPolicy.metadata.name, WorkloadAccessPolicy.spec.requireMaxSessions, WorkloadAccessPolicy.spec.maxDuration, WorkloadAccessPolicy.spec.allowedVerbs, WorkloadAccessPolicy.spec.allowNodeTargets, WorkloadAccessRequest.spec.reason, WorkloadAccessRequest.spec.incidentRef, WorkloadAccessRequest.spec.severity, WorkloadAccessRequest.spec.targets, WorkloadAccessRequest.spec.targets.kind, WorkloadAccessRequest.spec.targets.name, WorkloadAccessRequest.spec.verbs, WorkloadAccessRequest.spec.duration and WorkloadAccessRequest.spec.maxSessions.
- [X] T016 [US1] Resolve live workload chains and pin proposal identities in pkg/workloadaccess/targets.go per data-model.md WorkloadAccessRequest.spec.targets.uid and WorkloadAccessRequest.status.proposed. Keep Node access closed until US5.
- [ ] T017 [US1] Implement generated-name filing and reads/list/watch in pkg/registry/access/request/storage.go with pre-default presence checks and immutable context binding per data-model.md WorkloadAccessRequest.requester.name, WorkloadAccessRequest.requester.uid, WorkloadAccessRequest.requester.groups, WorkloadAccessRequest.namespaceUID, WorkloadAccessRequest.enrollmentEpoch and WorkloadAccessRequest.status.
- [ ] T018 [US1] Implement decision POST in pkg/registry/access/request/decision.go with independent trusted human checks excluding impersonation and automation, per-target approve checks and positive policy/UID revalidation. Serialize transitions in pkg/workloadaccess/transition.go per data-model.md WorkloadAccessRequest.metadata.resourceVersion, WorkloadAccessRequest.status.phase, WorkloadAccessRequest.status.revision, WorkloadAccessRequest.status.effective, WorkloadAccessRequest.status.approvedAt, WorkloadAccessRequest.status.expiresAt, WorkloadAccessRequest.status.endedAt, WorkloadAccessRequest.status.reason, Decision.action, Decision.actor.name, Decision.actor.uid, Decision.time, Decision.revision and Decision.scope.
- [ ] T019 [US1] Implement strong candidate selection, conditional reservation, reclamation, failed negotiation release and uncertain commit recovery in pkg/workloadaccess/session.go per data-model.md WorkloadAccessRequest.status.used, WorkloadAccessRequest.status.nextIndex, WorkloadAccessRequest.status.reservations, Session.index, Session.nonce and Session.state.
- [ ] T020 [US1] Implement durable headers, ordered write-before-delivery, forwarding summaries, unopened cleanup and failure finalization in pkg/registry/access/recording/store.go per data-model.md WorkloadAccessRecording.requestUID, WorkloadAccessRecording.index, WorkloadAccessRecording.requester, WorkloadAccessRecording.approvingActor, WorkloadAccessRecording.effectiveRevision, WorkloadAccessRecording.delegationID, WorkloadAccessRecording.podUID, WorkloadAccessRecording.nodeUID, WorkloadAccessRecording.operation, WorkloadAccessRecording.start, WorkloadAccessRecording.chunks, Chunk.sequence, Chunk.offsetNanos, Chunk.channel, Chunk.data, Forwarding.id, Forwarding.port, Forwarding.open, Forwarding.close, Forwarding.directionalByteTotals, WorkloadAccessRecording.end, WorkloadAccessRecording.outcome and WorkloadAccessRecording.completeness.
- [ ] T021 [US1] Install the outer authorizer in pkg/kubeapiserver/authorizer/workloadaccess.go and final Connect checks in pkg/registry/core/pod/rest/subresources.go together with bounded WebSocket/SPDY relay in pkg/workloadaccess/relay.go. Preserve options, translation and tunneling, use UID kubelet routes, commit before traffic, close both sockets on capture failure, expiry or lost enrollment and pass unrelated calls through.
- [ ] T022 [US1] Persist transition differences and implement contract Events, escalation and sanitized HTTPS retries with failure counter in pkg/controller/workloadaccess/events.go per data-model.md WorkloadAccessRequest.status.transitionIDs, WorkloadAccessRequest.status.fieldDifferences, WorkloadAccessRequest.status.escalationMarker and WorkloadAccessRequest.status.conditions.
- [X] T023 [US1] Register opt-in commands in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and implement request, list, describe, watch, approve and deny in staging/src/k8s.io/kubectl/pkg/cmd/access/access.go with inherited flags, generated name, version-bound confirmation and nonzero errors.

## Phase 4: User Story 2 - Control a changing incident (P1)

Goal and independent test — Edit a running grant. Verify immediate narrowing, reviewed expansion, uninterrupted routine edits, zero late opens and closure within 30 seconds on every terminal path.

- [ ] T024 [P] [US2] Cover owner PUT/PATCH, superseding changes, stale decisions, policy rejection, denied expansion and past deadlines with fake time in pkg/workloadaccess/transition_test.go.
- [ ] T025 [P] [US2] Exercise done, revoke, expiry, rapid relabeling, controller outage and disconnected watches across replicas in test/integration/workloadaccess/termination_test.go.
- [ ] T026 [US2] Implement versioned owner edits and renewed review in pkg/registry/access/request/storage.go and pkg/workloadaccess/transition.go per data-model.md WorkloadAccessRequest.status.proposed, WorkloadAccessRequest.status.effective and WorkloadAccessRequest.status.revision. Preserve retained provenance, original approval and usage. Publish diffs and restore remaining scope on denial.
- [ ] T027 [US2] Implement owner done and reviewer revoke in pkg/registry/access/request/decision.go and reconcile deadlines and epoch loss in pkg/controller/workloadaccess/termination.go. Invalidate proposals and reservations atomically, reject terminal mutations and emit contract transitions.
- [ ] T028 [US2] Track both sockets per grant across local opens in pkg/workloadaccess/relay.go with watch, refreshed timers and model freshness lease. Recheck deadlines at commit and preserve live streams across scope edits.
- [ ] T029 [US2] Add previous/effective/proposed comparison, revoke and done to staging/src/k8s.io/kubectl/pkg/cmd/access/access.go and verify submitted versions and diffs in staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go.

## Phase 5: User Story 3 - Account for every session (P1)

Goal and independent test — Race two replicas for one slot, match the winner to one recording, replay as a reader, reject outsiders and verify timed collection.

- [ ] T030 [P] [US3] Run 100 real-etcd races including overlap selection, reconnect, zero-byte disconnect, fenced retries and failed handshakes in test/integration/workloadaccess/capacity_test.go.
- [ ] T031 [P] [US3] Test manifest/list/watch, history pagination, content authorization, concurrent channels, faults, restart, audit, metrics and fake-time retention in test/integration/workloadaccess/evidence_test.go.
- [X] T032 [P] [US3] Check selected/latest index, playback timing, forwarding totals and incomplete warnings in staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go.
- [ ] T033 [US3] Archive immutable pages and expose history, manifests and ordered NDJSON content with parent authorization in pkg/registry/access/request/history.go and pkg/registry/access/recording/storage.go per data-model.md WorkloadAccessRequest.status.history and WorkloadAccessRecording.index.
- [ ] T034 [US3] Reconcile abandoned opens and retry incomplete markers in pkg/controller/workloadaccess/recording.go using relay heartbeats from pkg/workloadaccess/relay.go. Enforce collector-only finalizers, UID-safe evidence-first deletion and namespace release in pkg/controller/workloadaccess/retention.go per data-model.md WorkloadAccessRequest.status.endedAt.
- [ ] T035 [US3] Wire contract Metadata annotations and audited internal start/end writes in pkg/workloadaccess/audit.go and pkg/registry/access/request/session.go. Register and instrument all four contract metrics in pkg/workloadaccess/metrics.go without sensitive labels.
- [X] T036 [US3] Register and implement original-speed replay with participants, outcome and forwarding display in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go and access.go.

## Phase 6: User Story 4 - Use a web terminal (P2)

Goal and independent test — Race console and direct opens, then reuse the credential through extension, narrowing, restart and termination. Check attribution, shared usage and refusal outside issued rights.

- [ ] T037 [P] [US4] Test issuance ownership, no-store, audit redaction, audience, cutoff and forbidden paths, impersonation and chaining in test/integration/workloadaccess/credential_test.go.
- [ ] T038 [P] [US4] Exercise direct versus console contention, extension, new targets, removal, restart, name reuse, replay attribution and revocation in test/integration/workloadaccess/console_test.go.
- [ ] T039 [US4] Implement owner-only credential POST, one-time response, mandatory Metadata-only issuance audit configuration and private digest storage with terminal purge in pkg/registry/access/request/credential.go and pkg/kubeapiserver/options/workloadaccess.go per data-model.md Credential.digest, Credential.audience, Credential.delegationID, Credential.requesterUID, Credential.requesterName, Credential.requestUID, Credential.epoch, Credential.targetUIDs, Credential.verbs, Credential.issuedAt and Credential.cutoff.
- [ ] T040 [US4] Route reserved tokens exclusively through isolated streaming authentication in pkg/kubeapiserver/authenticator/workloadaccess.go. Enforce live scope intersection at authorization and commit in pkg/workloadaccess/session.go and pass delegation identity to capture.

## Phase 7: User Story 5 - Investigate a node incident (P2)

Goal and independent test — Compare delegated, shared and empty nodes. Verify review authority, host visibility, isolation, recording, retirement and terminal removal on isolated Linux nodes.

- [ ] T041 [P] [US5] Test mixed-target decisions, policy, delegation mutation, Running Pod loss, helper protection and forbidden forwarding in test/integration/workloadaccess/node_test.go.
- [ ] T042 [P] [US5] Exercise local and cluster review, direct and delegated capture, restricted environments, orphan recovery and cleanup in test/e2e/auth/workloadaccess.go.
- [ ] T043 [US5] Protect operator annotation writes in pkg/registry/core/node/strategy.go and implement per-node review provenance and live eligibility checks in pkg/workloadaccess/targets.go and pkg/registry/access/request/decision.go.
- [ ] T044 [US5] Guard helper creation, mutation, ephemeral containers, deletion and generic connections in pkg/kubeapiserver/authorizer/workloadaccess.go and plugin/pkg/admission/workloadaccess/admission.go. Register admission in pkg/kubeapiserver/options/plugins.go before provisioning.
- [ ] T045 [US5] Reconcile protected helpers, readiness and endpoint status, orphan recovery, draining and retryable deletion in pkg/controller/workloadaccess/debug.go per data-model.md DebugEnvironment.requestUID, DebugEnvironment.nodeUID, DebugEnvironment.podUID, DebugEnvironment.state, DebugEnvironment.nodeName, DebugEnvironment.hostPID, DebugEnvironment.hostNetwork, DebugEnvironment.hostRootMount, DebugEnvironment.image, DebugEnvironment.securityProfile and DebugEnvironment.automountServiceAccountToken.
- [ ] T046 [US5] Route bound helper exec/attach through original enrollment, identity, capacity and recording checks in pkg/registry/core/pod/rest/subresources.go and pkg/workloadaccess/session.go. Fail closed on stale binding or unavailable helper.

## Phase 8: Polish and cross-cutting concerns

- [X] T047 [P] Document synchronized enablement, reviewer trust, evidence readers, audit settings, alternate access removal, trial verification and retention-safe rollback in docs/workload-access.md following specs/001-jit-workload-access/quickstart.md.
- [ ] T048 [P] Benchmark parallel capture, bounded memory, etcd latency, space and compaction in test/integration/workloadaccess/benchmark_test.go and record rollout limits in specs/001-jit-workload-access/quickstart.md.
- [ ] T049 Run make update and verify generated drift, build all three binaries, run adjacent Go tests with race detection and execute test/integration/workloadaccess using specs/001-jit-workload-access/quickstart.md.
- [ ] T050 Execute the isolated HA migration, node and rollback drills in specs/001-jit-workload-access/quickstart.md. Record SC-001–005 results including 19/20 prompt timing, 100/100 single winners, closure timing, authorization comparisons and five independent reconstructions.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → (US4 and US5) → polish. US2 extends US1 transitions. US3 verifies terminal retention after US2. US4 and US5 share session.go, so serialize T040 and T046 and run T042's delegated case after T040. Register each REST handler in the T007 provider as it lands. Wire each implementation into its callers in the same task.

### Parallel examples

After T002 run T003 alongside T004. After T007 run T008 alongside T009. Within each story write the following tests concurrently, verify the missing behavior, then implement in order and rerun the story suite before advancing.

| Story | Independent test files by task |
|---|---|
| US1 | T012, T013, T014 |
| US2 | T024, T025 |
| US3 | T030, T031, T032 |
| US4 | T037, T038 |
| US5 | T041, T042 |

## Implementation strategy

Use US1 as an isolated MVP drill with capture and capacity enforced from the first open. Complete all P1 stories before adding console and node support. Keep the gate off outside disposable trials until the final acceptance and rollback checks pass.
