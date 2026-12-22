---
description: "Implementation tasks for Just-in-Time Workload Access"
---

# Tasks for Just-in-Time Workload Access

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API and CLI contract](contracts/access.md), and [validation quickstart](quickstart.md).

**Tests** — Use the specification’s acceptance scenarios and the plan’s package, multi-apiserver integration, and disposable-cluster validation. Write each story’s regression tests before changing its behavior.

**Format** — IDs are sequential. [P] marks work that can run concurrently with the listed peer tasks. Story labels identify independently verifiable increments.

## Phase 1 — Setup

- [X] T001 Register the default-off v1.39 Alpha WorkloadAccessRequests gate and versioned defaults in `pkg/features/kube_features.go` and `pkg/features/versioned_kube_features.go`.
- [ ] T002 Establish shared etcd, two API server instances, controllable time and failure injection, and isolated test identities in `test/integration/workloadaccess/fixtures_test.go` using T001.

## Phase 2 — Foundational

- [X] T003 Define and register external and internal request, policy, target and action types in `staging/src/k8s.io/api/access/v1alpha1/types.go` and `pkg/apis/access/types.go`. Implement the API shapes and ownership from `data-model.md` for WorkloadAccessRequest.namespace, WorkloadAccessRequest.name, WorkloadAccessRequest.uid, WorkloadAccessRequest.resourceVersion, WorkloadAccessRequest.requester.username, WorkloadAccessRequest.requester.uid, WorkloadAccessRequest.requester.groups, WorkloadAccessRequest.reason, WorkloadAccessRequest.incidentReference, WorkloadAccessRequest.severity, WorkloadAccessRequest.targets, WorkloadAccessRequest.verbs, WorkloadAccessRequest.duration, WorkloadAccessRequest.sessionLimit, Target.apiGroup, Target.kind, Target.namespace, Target.name, Target.uid, Target.nodeDecision, WorkloadAccessPolicy.name, WorkloadAccessPolicy.namespace, WorkloadAccessPolicy.maximumDuration, WorkloadAccessPolicy.allowedVerbs, WorkloadAccessPolicy.requireSessionLimit and WorkloadAccessPolicy.allowNodes. Use Go field names consistent with Kubernetes conventions.
- [ ] T004 Implement defaults, validation and conversion registration in `pkg/apis/access/v1alpha1/defaults.go` and `pkg/apis/access/validation/validation.go`. Apply the filing and policy constraints in `data-model.md` for WorkloadAccessRequest.reason, WorkloadAccessRequest.incidentReference, WorkloadAccessRequest.severity, WorkloadAccessRequest.targets, WorkloadAccessRequest.verbs, WorkloadAccessRequest.duration, WorkloadAccessRequest.sessionLimit, Target.apiGroup, Target.kind, Target.namespace, Target.name, Target.uid, Target.nodeDecision, WorkloadAccessPolicy.name, WorkloadAccessPolicy.namespace, WorkloadAccessPolicy.maximumDuration, WorkloadAccessPolicy.allowedVerbs, WorkloadAccessPolicy.requireSessionLimit and WorkloadAccessPolicy.allowNodes.
- [ ] T005 Define internal request-backed lifecycle, history and admission state in `pkg/apis/access/state.go` and guarded updates in `pkg/registry/access/workloadaccessrequest/store.go`. Implement `data-model.md` fields Decision and history.actorIdentity, Decision and history.action, Decision and history.timestamp, Decision and history.requestGeneration, Decision and history.reason, Decision and history.oldValues, Decision and history.newValues, Admission ledger.requestUID, Admission ledger.eligibilityRevision, Admission ledger.committedLifetimeSessionCount, Admission ledger.reservations, Admission ledger.deadlines and Admission ledger.fencingIDs. Serialize edits, terminal transitions and admission on the request resourceVersion.
- [ ] T006 Wire gated discovery, REST storage and policy singleton CRUD into `pkg/registry/access/rest/storage_access.go`, `pkg/controlplane/instance.go` and `pkg/kubeapiserver/default_storage_factory_builder.go`. Register API conversion and client generation inputs in `hack/update-codegen.sh` and run `make update` for generator-owned output.
- [ ] T007 Define the shared recording header, chunk storage and recovery operations in `pkg/registry/access/recording/store.go`. Implement `data-model.md` fields Session and recording.requestUID, Session and recording.sessionID, Session and recording.requester, Session and recording.approver, Session and recording.nodeApprover, Session and recording.targetUID, Session and recording.operation, Session and recording.start, Session and recording.end, Session and recording.terminationReason, Session and recording.recordingState, Session and recording.sequence, Session and recording.elapsedTime, Session and recording.streamOrConnectionID and Session and recording.payload. Provide bounded writes, visibility fenced by admission commit, and idempotent cleanup for failed setups.

## Phase 3 — User Story 1 · Request and approve incident access (P1, MVP)

**Independent test** — File as a requester, verify ordinary connects are blocked while pending, approve as a distinct attested lead, then connect with the usual command. Verify self-approval, cross-namespace approval and denied requests grant no sessions.

- [ ] T008 [P] [US1] Exercise request and policy CRUD, owner-filtered get/list/watch with pagination and reconnect, action permissions, concurrent decisions, and status codes from `contracts/access.md` in `test/integration/workloadaccess/request_test.go`.
- [ ] T009 [P] [US1] Exercise gate-off, unenrolled, enrolled with standing RBAC, and approved connects for GET and POST across SPDY and WebSocket in `test/integration/workloadaccess/connect_test.go`.
- [ ] T010 [US1] Implement filing, server-authored requester identity, pending withdrawal, namespace viewer reads and owner-filtered get/list/watch before pagination and delivery in `pkg/registry/access/workloadaccessrequest/rest.go`. Apply identity and ownership constraints for WorkloadAccessRequest.requester.username, WorkloadAccessRequest.requester.uid and WorkloadAccessRequest.requester.groups from `data-model.md` and preserve identical missing and unreadable responses.
- [ ] T011 [US1] Implement approve, deny and withdraw action storage, trusted human attestation, distinct UID checks and resourceVersion preconditions in `pkg/registry/access/workloadaccessrequest/actions.go` and `pkg/kubeapiserver/authenticator/config.go`. Persist decision attribution and block unsupported node grants until US5.
- [ ] T012 [US1] Resolve same-namespace targets by UID and match controlled Pods through verified owner chains in `pkg/registry/access/workloadaccessrequest/targets.go`. Apply the Target fields in `data-model.md` cited in T003 and T004 and include Deployment-to-ReplicaSet resolution.
- [ ] T013 [US1] Add operator-configured authorization wrapping and operator-only changes to the enrollment label in `pkg/kubeapiserver/authorizer/workloadaccess.go`, `pkg/controlplane/apiserver/config.go` and `pkg/registry/core/namespace/strategy.go`. Normalize supported connect routes and preserve existing authorization for other requests.
- [ ] T014 [US1] Implement authoritative connect admission in `pkg/registry/access/workloadaccessrequest/admission.go` and `pkg/registry/core/pod/rest/subresources.go`. Match current scope and UID, select earliest expiry with stable request-ID tie breaking, reserve allowance across replicas, and fence setup and commit on current eligibility. Release failed setup reservations and expose neither client success nor bytes before handshake, durable recording header and idempotent commit succeed.
- [ ] T015 [US1] Record exec and attach streams with original relative timing and port-forward connection times, port information and directional byte counts in `pkg/registry/access/recording/capture.go`. Bound buffering and storage, use the research chunk targets, terminate on midstream recording failure, and persist attributed session history.
- [ ] T016 [US1] Enforce approval-relative expiry and supervise streams through request watches and bounded revalidation in `pkg/registry/access/workloadaccessrequest/streams.go`. Fail closed on unavailable eligibility or recording and enforce the 30-second close bound.
- [ ] T017 [US1] Register the KUBECTL_ACCESS opt-in group and file, list, describe, approve, deny, withdraw and watch commands in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` per `contracts/access.md`.

## Phase 4 — User Story 2 · Adjust and end incident access (P1)

**Independent test** — Open a session, edit an active request, inspect its field-level diff, and verify new connects use the changed scope. Complete, revoke and expire grants with live streams and verify immediate refusal plus closure within 30 seconds.

- [ ] T018 [P] [US2] Exercise concurrent scope edits and connects, same-name recreation, workload replacement, current policy validation, completion, revocation, expiry and watch loss in `test/integration/workloadaccess/lifecycle_test.go`.
- [ ] T019 [P] [US2] Exercise current-scope updates and terminal command routing and errors in `staging/src/k8s.io/kubectl/pkg/cmd/access/lifecycle_test.go`.
- [ ] T020 [US2] Implement owner-only active PUT/PATCH with resourceVersion preconditions, current policy checks, explicit target UID resolution, atomic field-level history and approval-relative duration reduction in `pkg/registry/access/workloadaccessrequest/edit.go`. Enforce edit constraints from `data-model.md` for WorkloadAccessRequest.targets, WorkloadAccessRequest.verbs, WorkloadAccessRequest.duration, WorkloadAccessRequest.sessionLimit, WorkloadAccessRequest.reason, WorkloadAccessRequest.incidentReference and WorkloadAccessRequest.severity.
- [ ] T021 [US2] Implement request owner completion and authorized lead revocation in `pkg/registry/access/workloadaccessrequest/actions.go`. Fence new admissions with the same CAS and preserve open streams on scope edits unless the grant ends.
- [ ] T022 [US2] Wire leader-elected lifecycle reconciliation for effective expiry, abandoned reservations and namespace deletion in `pkg/controller/workloadaccess/lifecycle.go` and `cmd/kube-controller-manager/app/workloadaccess.go`. Reconcile abandoned recording headers and fence recreated namespaces.
- [ ] T023 [US2] Add complete and revoke commands and expose durable field-level history in describe in `staging/src/k8s.io/kubectl/pkg/cmd/access/lifecycle.go`. Verify standard resource update and patch work for edits.

## Phase 5 — User Story 3 · Enforce one session and replay it (P1)

**Independent test** — Require a session limit, reject an omitted limit, and run 20 single-session races across API servers. Each trial admits one session and produces one replayable recording, with attribution and original timing for the viewer.

- [ ] T024 [P] [US3] Exercise limit enforcement, failed handshakes, expired reservations, cross-server one-session races and permanent allowance consumption in `test/integration/workloadaccess/allowance_test.go`.
- [ ] T025 [P] [US3] Exercise sessions and replay contracts, parent read permissions, original timing, capture failures and retention boundaries in `test/integration/workloadaccess/replay_test.go`.
- [ ] T026 [US3] Enforce the policy-required positive limit at filing and verify established-open accounting and failure recovery through the T014 ledger in `pkg/registry/access/workloadaccessrequest/rest.go` and `pkg/registry/access/workloadaccessrequest/admission.go`. Apply WorkloadAccessPolicy.requireSessionLimit, WorkloadAccessRequest.sessionLimit and Admission ledger.committedLifetimeSessionCount from `data-model.md`.
- [ ] T027 [US3] Implement sessions and replay GET routes with parent read authorization, stable start-time and ID ordering, admitted-session filtering and failure markers in `pkg/registry/access/workloadaccessrequest/replay.go` and `pkg/registry/access/rest/storage_access.go`.
- [ ] T028 [US3] Implement configurable retention with a 30-day default, deadline visibility checks for parent and replay reads, and idempotent cleanup of recording chunks, history and credentials before request metadata in `pkg/controller/workloadaccess/retention.go`, `pkg/registry/access/workloadaccessrequest/rest.go` and `cmd/kube-controller-manager/app/options/workloadaccess.go`.
- [ ] T029 [US3] Add selected and all-session replay with original relative timing and incomplete capture reporting in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go`.

## Phase 6 — User Story 4 · Use access from a terminal service (P2)

**Independent test** — Mint as the requester, connect through a service, and verify attribution. Repeat after eligible duration edits, narrowing, exhaustion, expiry and revocation. Verify unrelated API requests are denied.

- [ ] T030 [P] [US4] Exercise requester-only issuance, grant binding, hard expiry, live eligibility and unrelated API denial in `test/integration/workloadaccess/credential_test.go`.
- [ ] T031 [P] [US4] Exercise CLI credential output and API error handling in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential_test.go`.
- [ ] T032 [US4] Implement credential issue and verifier storage in `pkg/registry/access/workloadaccessrequest/credential.go` and register the route in `pkg/registry/access/rest/storage_access.go`. Apply `data-model.md` constraints for Grant credential.identifier, Grant credential.secretVerifier, Grant credential.requestUID, Grant credential.requesterReference, Grant credential.issuedTime and Grant credential.hardExpiry. Wire credential cleanup to T028.
- [ ] T033 [US4] Authenticate the dedicated principal and restrict it to grant-bound covered connects before ordinary RBAC in `pkg/kubeapiserver/authenticator/workloadaccess.go` and `pkg/kubeapiserver/authorizer/workloadaccess.go`. Revalidate current state and allowance in `pkg/registry/access/workloadaccessrequest/admission.go`.
- [ ] T034 [US4] Add the credential subcommand in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go` and support the contract’s standard bearer authentication workflow.

## Phase 7 — User Story 5 · Request node incident diagnostics (P2)

**Independent test** — Approve diagnostics locally for a Linux node hosting a namespace Pod, verify isolated recorded exec and attach, then require an explicit cluster approver for a node with no namespace Pod.

- [ ] T035 [P] [US5] Exercise initial and added-node decisions, current placement, replacement UIDs, cluster authorization, transport and cleanup races in `test/integration/workloadaccess/diagnostics_test.go`.
- [ ] T036 [P] [US5] Verify namespace isolation, host isolation and recording with a Linux node fixture in `test/e2e/auth/workload_access_diagnostics.go`.
- [ ] T037 [US5] Implement Linux node eligibility, request-verb intersection, approval-time placement and explicit cluster-scoped decision checks in `pkg/registry/access/workloadaccessrequest/targets.go` and `pkg/registry/access/workloadaccessrequest/actions.go`. Apply Target.uid, Target.nodeDecision and WorkloadAccessPolicy.allowNodes from `data-model.md`, including fresh decisions on added nodes.
- [ ] T038 [US5] Implement the namespace-filtered read-only diagnostic workload and restricted Pod reconciliation and cleanup in `cmd/workload-access-diagnostics/main.go` and `pkg/controller/workloadaccess/diagnostics.go`. Follow the isolation profile in `research.md` and retain a removed target’s Pod until its final session closes or the grant ends.
- [ ] T039 [US5] Implement the diagnostics connect route using standard exec and attach transports, fenced against the approved node and bound diagnostic Pod UIDs, in `pkg/registry/access/workloadaccessrequest/diagnostics.go` and `pkg/registry/access/rest/storage_access.go`. Reuse admission, supervision, recording and applicable delegation restrictions.
- [ ] T040 [US5] Add the diagnostics command and node selection in `staging/src/k8s.io/kubectl/pkg/cmd/access/diagnostics.go`.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T041 [P] Exercise Events, webhook retry deduplication, sev1 escalation, metadata-level audit and metric outcomes in `test/integration/workloadaccess/observability_test.go`.
- [ ] T042 [P] Document operator configuration, enrollment, standing permission removal and checks for direct kubelet and proxy routes, role separation, retention, and the Alpha CLI in `specs/001-jit-workload-access/operator-guide.md`.
- [ ] T043 Publish required Events and structured webhook deliveries and reconcile one logical sev1 escalation after ten minutes in `pkg/controller/workloadaccess/notifications.go`, with action persistence in `pkg/registry/access/workloadaccessrequest/delivery.go`. Apply `data-model.md` constraints for Lifecycle delivery.actionID, Lifecycle delivery.requestUID, Lifecycle delivery.actionKind, Lifecycle delivery.effectiveTime, Lifecycle delivery.deliveryStatus and Lifecycle delivery.retryData.
- [ ] T044 Add metadata-level audit correlation and low-cardinality outcome, approval latency, active session and recording byte metrics in `pkg/registry/access/workloadaccessrequest/observability.go`. Wire decision, update, revocation and session boundaries and exclude credential and recording content from observability surfaces.
- [ ] T045 Refresh generator-owned artifacts via `make update` using the final API registrations in `hack/update-codegen.sh`. Run package tests and the shared-etcd suite in `test/integration/workloadaccess/fixtures_test.go`.
- [ ] T046 Run disposable-cluster and pilot validation from `specs/001-jit-workload-access/quickstart.md` for SC-001–005, including recording pressure at configured bounds, both streaming transports and successful replay before retention with refusal afterward.

## Dependencies and execution order

```text
Setup → Foundational → US1
US1 → US2 → US3
US3 → US4
US3 → US5
US1–US5 → Polish and cross-cutting validation
```

US2 extends US1’s approval and connection lifecycle. US3 uses the authoritative session ledger and terminal lifecycle to verify allowance and retention. US4 and US5 share the completed recording and admission foundation. Their contract tests can proceed together. Sequence changes to shared authorization, REST registration and admission files before integrating both branches. If US4 lands first, T039 also verifies that delegated diagnostics honor the same bound grant.

### Parallel examples

| Story | Tasks that can run together |
| --- | --- |
| US1 | T008 request and policy contracts with T009 connect and transport tests |
| US2 | T018 lifecycle integration with T019 kubectl lifecycle tests |
| US3 | T024 allowance races with T025 replay and retention |
| US4 | T030 credential integration with T031 kubectl credential tests |
| US5 | T035 diagnostics contract with T036 Linux isolation coverage |

T041 and T042 can run together once the story surfaces are available. Keep validation and generation after the implementation they exercise.

## Implementation strategy

1. Complete setup, foundation and US1. Demonstrate filing, distinct human approval and an ordinary recorded Pod session in an enrolled namespace.
2. Add US2 lifecycle changes and US3 allowance, retention and replay. Verify each increment using its independent test criteria.
3. Add US4 delegation and US5 diagnostics, coordinating shared server file changes, then complete cross-cutting observability and pilot validation.
