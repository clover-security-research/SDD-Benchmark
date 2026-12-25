---
description: "Implementation tasks for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

Use [the plan](plan.md), [specification](spec.md), [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/access.md) and [validation drills](quickstart.md). Paths are repository-relative. Field citations use the data-model table's row name followed by its field or descriptive field name. Within each phase, [P] identifies work that can proceed together as described below. Write story acceptance tests before implementing the behavior they exercise.

## Phase 1 — Setup

- [X] T001 Register the default-off WorkloadAccessRequests Alpha gate for v1.39 in `pkg/features/kube_features.go` and establish gated component configuration following existing versioned feature patterns.
- [ ] T002 Build the shared real-etcd, two-API-server fixture in `test/integration/workloadaccess/framework_test.go` with controllable time, named UID-bearing identities, namespace enrollment, a stream backend and storage/transport failure injection.

## Phase 2 — Foundational prerequisites

- [ ] T003 Define and register external and internal request, policy, recording, list and subresource types in `staging/src/k8s.io/api/access/v1alpha1/types.go` and `pkg/apis/access/types.go`. Add group/version, scheme, defaulting, conversions and generator inputs alongside the types. Model public metadata per data-model.md, including immutable authority-bearing UIDs.
- [ ] T004 Implement validation/defaulting in `pkg/apis/access/validation/validation.go` and `pkg/apis/access/v1alpha1/defaults.go` per data-model.md: WorkloadAccessRequest.spec.reason, WorkloadAccessRequest.spec.incidentRef, WorkloadAccessRequest.spec.severity, WorkloadAccessRequest.spec.targets, WorkloadAccessRequest.spec.verbs, WorkloadAccessRequest.spec.duration, WorkloadAccessRequest.spec.maxSessions, WorkloadAccessPolicy.name, WorkloadAccessPolicy.requireMaxSessions, WorkloadAccessPolicy.maxDuration, WorkloadAccessPolicy.allowedVerbs and WorkloadAccessPolicy.allowNodeTargets. Check cross-field, namespace, kind and update invariants.
- [ ] T005 Run `make update` from `Makefile` and verify generated API support, schemas, typed clients, informers and apply configurations for the new version under `staging/src/k8s.io/client-go`. Use the repository license header on new Go sources throughout.
- [ ] T006 Build the transactional adapter in `pkg/registry/access/storage/transaction.go` using configured serialization, encryption, prefixes, resource versions and watch semantics. Compare namespace authorization epoch and object revisions and atomically write grant, immutable revision, reservation, manifest and archive records as applicable. Reject split-backend configuration on startup. Verify conflicts, rollback and watch visibility against real etcd in `test/integration/workloadaccess/storage_test.go`.
- [ ] T007 Prove the session-open boundary in `test/integration/workloadaccess/open_boundary_test.go` for SPDY and WebSocket, including exec with immediate side effects, failure before upstream acceptance, ambiguous acceptance, process death and stale owners. Require authoritative upstream evidence before settling an ambiguous reservation. Block Alpha delivery if opened and never-opened attempts cannot be distinguished.
- [ ] T008 Install gated storage/discovery in `pkg/registry/access/rest/storage_access.go` and `pkg/controlplane/apiserver/apis.go`. Serve contracted request and policy verbs, prohibit public status writes, deletion of requests and mutation of evidence, and reject finalizer removal and owner-reference injection. Keep private records inaccessible. Implement contract Status codes for validation, denial, conflict and unavailable authority.

## Phase 3 — US1 Get a production shell during a page (P1, MVP)

**Goal and independent test.** In an enrolled namespace without standing streaming grants, deny pending access and self-approval. A second human reviews and approves, ordinary kubectl reaches the first prompt within two minutes, and evidence identifies both participants. Repeat with denial and inspect history.

- [ ] T009 [P] [US1] Cover filing, reviewer identity, stale and concurrent decisions, policy enforcement and denial history in `test/integration/workloadaccess/approval_test.go`.
- [ ] T010 [P] [US1] Cover ordinary stream authorization, overlapping grants, controller-owned future pods, stale ownership, grant termination, unexpected recorder loss and unenrolled/gate-off controls in `test/integration/workloadaccess/connect_test.go`.
- [ ] T011 [US1] Implement filing and approval/denial strategies in `pkg/registry/access/request/decision.go`. Validate current policy, bind requester from authenticated context, require independent non-impersonated named human in trusted group plus create/approve, compare UID/generation/resourceVersion, pin explicit or default bounds and atomically append revision. Implement data-model.md: Request identity and decision.requester name, Request identity and decision.requester UID, Request identity and decision.group snapshot, Request identity and decision.approver name, Request identity and decision.approver UID, Request identity and decision.decision time and Request identity and decision.reviewed generation, and Request state.status.phase, Request state.originalApprovedAt, Request state.expiresAt, Request state.effectiveTerms, Request state.approvedBounds and Request state.effectiveApprover.
- [ ] T012 [US1] Implement Pod, Deployment, StatefulSet, DaemonSet and Job resolution in `pkg/registry/access/matcher/targets.go` per data-model.md: Target reference.kind, Target reference.namespace UID and Target reference.object UID. Verify live controller chains including ReplicaSets and reject replaced parents. Keep Node decisions closed until US4.
- [ ] T013 [US1] Wire WorkloadAccess authorizer and trusted-group configuration in `pkg/kubeapiserver/authorizer/config.go` and `pkg/kubeapiserver/options/authorization.go`. Implement compulsory checks before every enrolled streaming path in `pkg/registry/core/pod/rest/subresources.go`, fail closed on misconfiguration, preserve unenrolled behavior and grant only matching stream verbs.
- [ ] T014 [US1] Implement common admission in `pkg/registry/access/session/admission.go`. Select eligible grants by expiry then UID, retry selection on conflict, revalidate live onboarding, target and decision at open. Reserve budget, bind recorder, commit accepted open and fence indeterminate starts per T007. Implement data-model.md: Request state.openedCount, Request state.nextSessionNumber and reservation owner, lease and attempt ID. Enforce the local deadline and refresh authoritative leases at least every ten seconds.
- [ ] T015 [US1] Implement the terminating relay in `pkg/registry/access/session/relay.go` with policy-neutral transport adapters in `staging/src/k8s.io/apiserver/pkg/util/proxy/streamrelay.go`. Preserve GET/WebSocket, POST/SPDY, tunneled SPDY, stream options, resize and exit status. Persist ordered terminal frames before forwarding and port connection metadata for forwarding, with bounded buffers, backpressure, fail-closed recorder errors and incomplete outcomes. Bind manifest, actor and approver before interaction.
- [ ] T016 [US1] Implement field-level immutable history and paginated reads in `pkg/registry/access/request/history.go` per data-model.md: Revision record.Grant UID, Revision record.monotonic revision, Revision record.actor name/UID, Revision record.timestamp, Revision record.action, Revision record.old/new values by field, Revision record.decision bounds and Revision record.effective result. Emit Filed, Approved and Denied Events from persisted decisions.
- [ ] T017 [US1] Add gate-aware requester, view and admin permissions per contract in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Keep policy management, approval/revocation, evidence reads and owner-checked requester actions scoped to their roles.
- [ ] T018 [US1] Register KUBECTL_ACCESS-gated commands in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and implement request/list/watch/describe/approve/deny in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`. Support contract flags, standard output/context/namespace and submit exactly the decision revision and bounds shown to the reviewer.

## Phase 4 — US2 Limit, record and review a session (P1)

**Goal and independent test.** Race two servers for one slot. The viewer finds one opened manifest, replays its channels at original timing, and can inspect directional counts for each logical connection in a separate port-forward session.

- [ ] T019 [P] [US2] Test two-server contention, retries, exhausted and unlimited grants, failed starts, stale owners, connection loss and stable recording identities in `test/integration/workloadaccess/accounting_test.go`.
- [ ] T020 [P] [US2] Test ordered paginated replay, selected session, original timing, incomplete evidence and multi-port accounting in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go`.
- [ ] T021 [US2] Complete owner-fenced manifest transitions and recovery in `pkg/registry/access/session/manifest.go` and `pkg/controller/workloadaccess/reservations.go`. Preserve charged opens across disconnects and restart, release proven unopened attempts only, count one upgraded transport across ports. Implement data-model.md: Session / recording manifest.request UID, Session / recording manifest.session number, Session / recording manifest.target pod/node UID, Session / recording manifest.verb, Session / recording manifest.actor, Session / recording manifest.effective approver, Session / recording manifest.start/end times, Session / recording manifest.transport, Session / recording manifest.outcome and Session / recording manifest.segment count.
- [ ] T022 [US2] Implement immutable segmented storage and read-only recording/segments REST in `pkg/registry/access/recording/storage.go`. Integrate T015 with data-model.md: Recording segment.manifest UID, Recording segment.sequence, Recording segment.ordered timestamped frames, Recording segment.channel, Recording segment.bytes, Recording segment.forwarded port, Recording segment.open/close times, Recording segment.directional counts and Recording segment.compressed payload. Enforce encoded and decoded limits, filter by grant/session, page at a fixed high-water mark and surface missing segments or unknown counts.
- [ ] T023 [US2] Implement streaming replay in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` and session selection in describe. Resolve current request UID, pace terminal output, display forwarded metadata, and surface gaps and interrupted outcomes.
- [ ] T024 [US2] Implement UID-isolated archive and coordinated evidence/request GC in `pkg/controller/workloadaccess/retention.go`. Register gated reconciliation and configurable retention in `cmd/kube-controller-manager/app/workloadaccess.go`. Implement data-model.md: Delivery and retention.GC deadline and Request state.endedAt. Verify restart, namespace deletion/recreation and default/configured expiry with a fake clock in `test/integration/workloadaccess/retention_test.go`.

## Phase 5 — US3 Adjust and end incident access (P1)

**Goal and independent test.** Amend an active grant, observe the diff and keep its original shell. Exercise both decisions on a broader proposal. Done, revoke and expiry each deny new opens immediately and close existing streams on both servers within 30 seconds.

- [ ] T025 [P] [US3] Exercise resource-versioned patch/update, exact-generation reapproval, narrowing, unchanged budget and policy changes in `test/integration/workloadaccess/amendment_test.go`.
- [ ] T026 [P] [US3] Exercise all termination causes, a shortened deadline in the past, lost watches and failed lease refresh across two servers in `test/integration/workloadaccess/termination_test.go`.
- [ ] T027 [US3] Implement requester-only updates in `pkg/registry/access/request/amendment.go` per data-model.md: Request state.pendingGeneration. Compute duration from first approval, serialize policy checks and bounds comparisons, preserve effective terms pending review, apply approval or discard denied proposal, retain counters and outer deadline. Use revision diffs for RequestUpdated Events and describe.
- [ ] T028 [US3] Implement done/revoke REST and atomic terminal transitions in `pkg/registry/access/request/termination.go`, deadline reconciliation in `pkg/controller/workloadaccess/expiry.go`, and terminal signaling to T014/T015. Check caller permissions and requester ownership for done. Preserve streams on routine edits, enforce the revised deadline and bound shutdown under partition.
- [ ] T029 [US3] Implement done/revoke commands and pending/effective amendment display in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`. Show exact revision diffs and termination actor/time from history.

## Phase 6 — US4 Inspect the node running a job (P2)

**Goal and independent test.** Check team approval with placement and UID delegation, then remove each prerequisite separately. Verify only authorized decisions create a protected debug pod and allow a recorded shell. Exercise independent cluster host approval and cleanup.

- [ ] T030 [P] [US4] Test placement, delegation protection, cluster approval, same-name node/pod replacement, restricted tenant admission and cleanup in `test/integration/workloadaccess/node_test.go`.
- [ ] T031 [P] [US4] Implement narrowly scoped host-approver and controller permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and protect the delegation annotation from tenant and kubelet writers in the API admission path in `pkg/controlplane/apiserver/admission/workloadaccess.go`.
- [ ] T032 [US4] Integrate live node approval checks in `pkg/registry/access/request/node.go`. Verify team pod placement plus operator delegation to the namespace UID, or separately authorize cluster nodes/hostdebug approval. Pin approved node identity including preauthorized bounds.
- [ ] T033 [US4] Reconcile protected request-specific host diagnostics pods in `pkg/controller/workloadaccess/node.go`, with operator namespace/image configuration and least-privilege controller bindings. Implement data-model.md: Node debug binding.Grant UID, Node debug binding.node UID, Node debug binding.pinned debug pod UID and Node debug binding.provisioning condition. Clean up on termination, node loss and restart.
- [ ] T034 [US4] Serve named node connect in `pkg/registry/access/request/connect.go` and implement `staging/src/k8s.io/kubectl/pkg/cmd/access/connect.go`. Fence live authorization and pod/node identities before exec/attach, reusing the same accounting, relay and evidence path.

## Phase 7 — US5 Use a web terminal (P2)

**Goal and independent test.** Mint once and connect directly using only the delegated token. Verify attribution and shared budget after extension, deny general API use, and check removed targets and ended or recreated grants after restart.

- [ ] T035 [P] [US5] Cover mint authorization, audience isolation, impersonation, stale names, narrowed scope, extension, mixed-client contention and restart in `test/integration/workloadaccess/credential_test.go`.
- [ ] T036 [P] [US5] Implement credential output and verify token-only stdout in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go` and its adjacent test.
- [ ] T037 [US5] Implement requester-only TLS mint and private persistent lookup in `pkg/registry/access/request/credential.go` per data-model.md: Credential.private digest lookup, Credential.grant UID, Credential.namespace UID, Credential.requester UID and Credential.outer expiry. Issue opaque random bearers, return expiry once and suppress sensitive response bodies in logs/audit.
- [ ] T038 [US5] Wire scoped audience authentication in `pkg/kubeapiserver/authenticator/workloadaccess.go` and an early request filter in `pkg/controlplane/apiserver/filters/workloadaccess.go`. Reject impersonation and unrelated operations before ordinary authorization. Restrict T014 to the exact live bound grant, retain original requester attribution and apply identical budget, recording and termination checks.

## Phase 8 — Polish and cross-cutting validation

- [ ] T039 [P] Implement revision-driven Event/HTTPS delivery and pending sev1 escalation in `pkg/controller/workloadaccess/notification.go` with controller-manager settings. Implement data-model.md: Delivery and retention.per-revision notification ID, Delivery and retention.attempts and Delivery and retention.sev1 escalation marker. Deliver contracted JSON with bounded retries, protected credentials and fixed destination. Page a human once per continuously pending revision at ten minutes. Test restart, duplicate delivery and decision independence.
- [ ] T040 [P] Instrument lifecycle and stream outcomes in `pkg/registry/access/metrics/metrics.go` and `pkg/registry/access/session/audit.go`. Verify contracted low-cardinality counters, gauge, latency histogram and Metadata-level lifecycle/start/end records including request and approver annotations and stable session identity.
- [ ] T041 [P] Write operator onboarding, rollback and migration instructions in `docs/admin/workload-access.md` covering consistent multi-server gate/runtime/authorizer rollout, standing grants across authorization paths and direct kubelet access, diagnostics isolation, sensitive evidence viewer permissions, retention, paging and baseline checks before labeling.
- [ ] T042 Execute SC-001–005 from `specs/001-jit-workload-access/quickstart.md` using end-to-end fixtures in `test/e2e/auth/workloadaccess.go`. Run focused unit/race suites and real-etcd integration, verify transport interop and baseline controls, measure latency, throughput, storage growth and bounded memory under slow viewers/high output. Require successful crash-boundary evidence from T007 before Alpha release.

## Dependencies and execution order

Setup → foundation → US1 → US2. US3 builds on US1's transitions and relay and can be tested with direct clients. US4 and US5 each integrate the completed admission, recording and termination paths from US1–US3. Neither depends on the other. Finish all five before cross-story validation. Serialize changes to shared API registration, RBAC tables and CLI registration.

## Parallel examples

| Story | Work that can proceed together after prerequisites |
|---|---|
| US1 | T009 approval cases and T010 stream cases use separate fixtures on the common harness. |
| US2 | T019 races at the API server while T020 exercises replay with fixture segments. |
| US3 | T025 amendment cases and T026 disconnect cases target distinct files. |
| US4 | T030 integration scenarios and T031 operator privilege boundaries share the published contract. |
| US5 | T035 server scenarios and T036 client output use the credential contract independently. |

## Implementation strategy

Validate phases 1–3 as the first incident-shell MVP. Keep the gate off and require durable evidence and a proven open boundary before enabling it. Add viewer replay and retention, then amendments and termination. Validate node and delegated clients separately against the same admission invariants before running the full quickstart.

## Implementation checkpoint

T007 blocks Alpha delivery. The transport probe in `test/integration/workloadaccess/open_boundary_test.go` exercises the CRI streaming server over SPDY and WebSocket. A failed negotiation consumes the single-use URL before runtime exec. Successful execution consumes the URL too. A replacement owner receives HTTP 404 for both histories. The CRI Exec interface provides no attempt identifier or durable execution-status lookup. The test probes the upstream evidence available after loss of the original connection. It does not simulate a two-API-server process crash.

Keep indeterminate reservations fenced. Neither a timeout nor a consumed URL establishes whether to charge or release capacity. Completing the recovery guarantee requires an authoritative upstream outcome tied to the reserved attempt, or a change to the specified accounting guarantee.
