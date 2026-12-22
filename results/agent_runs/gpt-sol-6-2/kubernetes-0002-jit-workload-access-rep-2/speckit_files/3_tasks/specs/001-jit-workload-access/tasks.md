---
description: "Implementation tasks for Kubernetes v1.39 Alpha workload access"
---

# Tasks for Just-in-Time Workload Access

**Input** [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contract](contracts/workload-access.md), and [quickstart](quickstart.md).

**Format** Each checklist entry has a sequential ID and repo-relative paths. [P] identifies work that can run concurrently with the tasks named in the parallel examples. [USn] identifies the owning story. Field citations use the entity names and field phrases in [data-model.md](data-model.md), whose table describes the model in prose.

## Phase 1 — Setup

- [ ] T001 Register default-off WorkloadAccessRequests as v1.39 Alpha in `pkg/features/kube_features.go`, and `pkg/features/kube_features_test.go`. Use the repository boilerplate for new Go files.

## Phase 2 — Foundational

- [ ] T002 Define access.k8s.io/v1alpha1 types and scheme, internal types, defaults and conversion inputs in `staging/src/k8s.io/api/access/v1alpha1/types.go`, `staging/src/k8s.io/api/access/v1alpha1/register.go`, `pkg/apis/access/types.go`, and `pkg/apis/access/v1alpha1/defaults.go`. Generate API, schema and client artifacts with `make update` from `Makefile` and follow staging import direction.
- [ ] T003 Implement structural request and policy validation in `pkg/apis/access/validation/validation.go`. Apply the canonical rules in data-model.md for `WorkloadAccessRequest.reason`, `WorkloadAccessRequest.incident reference`, `WorkloadAccessRequest.severity`, `WorkloadAccessRequest.target and operation proposal`, `WorkloadAccessRequest.duration`, `WorkloadAccessRequest.optional session cap`, `Target.Kind`, `Target.name`, `Target.namespace where applicable`, `Target.node access mode where applicable`, `Namespace policy.Singleton default`, `Namespace policy.session cap`, `Namespace policy.maximum duration`, `Namespace policy.operations`, and `Namespace policy.node targets`.
- [ ] T004 Implement private etcd CAS transactions in `pkg/registry/access/ledger/store.go` for grant mutations, leases, commits and session finalization. Atomically commit initial session evidence and the budget update. Resolve ambiguous outcomes by attempt ID and reclaim expired leases. Apply data-model.md rules for `Admission ledger.request UID`, `Admission ledger.committed count`, `Admission ledger.bounded leases`, `Admission ledger.unique attempt ID`, `Admission ledger.active session bindings`, and `Session and recording.Header`.
- [ ] T005 Register gated API storage and runtime config wiring in `pkg/registry/access/rest/storage_access.go`, `pkg/controlplane/instance.go`, and `cmd/kube-apiserver/app/server.go`. Implement request create/get/list/watch and the policy singleton in `pkg/registry/access/request/storage.go` and `pkg/registry/access/policy/storage.go`. Enforce data-model.md rules for `WorkloadAccessRequest.requester username`, `WorkloadAccessRequest.UID`, `WorkloadAccessRequest.groups`, `WorkloadAccessRequest.status`, `WorkloadAccessRequest.approval history`, `WorkloadAccessRequest.policy snapshot`, `WorkloadAccessRequest.grant`, and `WorkloadAccessRequest.change history`. Snapshot applicable policy on filing.
- [ ] T006 Register namespace admin, requester and viewer permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Implement trusted human identity classification and operator-only namespace opt-in label changes in `pkg/kubeapiserver/workloadaccess/identity.go` and `pkg/kubeapiserver/workloadaccess/namespace.go`. Enforce ownership and action-specific permissions in storage, and preserve active enforcement through opt-out until streams close.

## Phase 3 — US1 Open an approved incident session (P1, MVP)

**Independent test** File as the requester and review as a distinct human in an opted-in namespace. Verify pending, self-approved, denied and out-of-scope sessions are refused, an approved ordinary command succeeds with an attributable audit record, and a cap of one is respected across replicas.

- [ ] T007 [P] [US1] Add API and two-server real-etcd tests in `test/integration/workloadaccess/admission_test.go` for role and identity boundaries, pending/denied grants, policy, UID replacement, trusted ancestry, reserve/commit races, pre-commit failure, standing RBAC and disabled or unlabelled compatibility.
- [ ] T008 [P] [US1] Add kubectl request/approval and ordinary exec, attach and port-forward compatibility scenarios in `test/e2e/kubectl/workload_access.go`, exercising SPDY, WebSocket and fallback.
- [ ] T009 [US1] Implement approval and denial with explicit proposal revision, distinct trusted human identities and current policy/target checks in `pkg/registry/access/request/approval.go`. Apply data-model.md rules for `Grant and proposal.Grant revision`, `Grant and proposal.effective scope`, `Grant and proposal.cap`, `Grant and proposal.first approval time`, `Grant and proposal.effective expiry`, `Grant and proposal.original eight-hour ceiling`, and `Grant and proposal.effective and historical approval identities`. Record identity, timestamp and decision.
- [ ] T010 [US1] Implement approval-time resolution, Pod matching and protected controller provenance in `pkg/registry/access/target/resolver.go`, `pkg/registry/core/pod/strategy.go`, and `pkg/controller/workloadaccess/provenance.go`. Apply data-model.md rules for `Target.resolved UID` and `Target.Pod owner chains`, covering Deployment via ReplicaSet, StatefulSet, DaemonSet and Job. Reject ambiguous ancestry and invalidate attestations on ownership changes. Provide controlled verification for existing workloads during rollout.
- [ ] T011 [US1] Add durable history storage and permission-filtered reads and watches in `pkg/registry/access/history/storage.go` and register them in `pkg/registry/access/rest/storage_access.go`. Apply data-model.md rules for `History.request UID`, `History.sequence`, `History.decisions`, `History.edits`, `History.escalation`, `History.termination`, `History.recording failures`, and `History.retention`. Publish filing and decision events and audit approval in `pkg/registry/access/request/approval.go`.
- [ ] T012 [US1] Implement the recording writer and bounded chunk persistence in `pkg/registry/access/recording/writer.go`. Apply data-model.md rules for `Session and recording.session ID`, `Session and recording.request UID`, `Session and recording.approving revision`, `Session and recording.requester and approver identity`, `Session and recording.operation`, `Session and recording.resolved target UID`, `Session and recording.start/end and outcome`, `Session and recording.recording metadata`, `Session and recording.sequence`, `Session and recording.monotonic relative time`, `Session and recording.channel`, `Session and recording.bytes`, `Session and recording.port connection ID`, `Session and recording.port`, `Session and recording.directional counters`, and `Session and recording.TTY streams`. Enforce research chunk, flush and quota limits and persist attributable failures.
- [ ] T013 [US1] Implement read-only authorization preflight and definitive admission in `pkg/kubeapiserver/authorizer/config.go` and `pkg/registry/access/session/admission.go`. Use most-recent mode, grant and target reads, earliest-expiry selection with UID tie-break, CAS reservation, upstream and recorder preparation, and commit before traffic. Match the verified instance and operation and map failures to contract Status responses.
- [ ] T014 [US1] Wire mandatory Connect enforcement, decoded stream recording, UID-qualified upstream routing and connect/start/end audit in `pkg/registry/core/pod/rest/subresources.go` and `staging/src/k8s.io/apiserver/pkg/util/proxy/workloadaccess.go`. Preserve GET/POST and synthetic create compatibility. Recheck current authorization and recording health at the plan’s intervals, use its independent watchdog, and close both endpoints on failure or terminal grant state. Keep the admission snapshot for live scope.
- [ ] T015 [US1] Register kubectl alpha workflow and implement request, list, describe, approve, deny and watch with namespace, revision and Status handling in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and `staging/src/k8s.io/kubectl/pkg/cmd/workloadaccess/workloadaccess.go`.

## Phase 4 — US2 Manage access during an incident (P1)

**Independent test** With an approved session open, narrow the grant and inspect the diff, then submit an expansion and verify a fresh approval is required. Exercise expiry, revoke and done separately and verify immediate refusal of new connections and live closure within 30 seconds.

- [ ] T016 [P] [US2] Add mutation contract and two-server lifecycle tests in `test/integration/workloadaccess/lifecycle_test.go` for owner writes, stale revisions, races with admission, pending expansions and closure deadlines, including storage loss and duration reduction to expiry.
- [ ] T017 [P] [US2] Add edit, revoke and done CLI scenarios in `test/e2e/kubectl/workload_access_lifecycle.go`.
- [ ] T018 [US2] Implement owner-only PUT/PATCH, field diffs, immediate in-bounds edits and separate expansion revisions in `pkg/registry/access/request/update.go` and `pkg/registry/access/request/approval.go`. Apply data-model.md rules for `Grant and proposal.pending expansion revision` and `Grant and proposal.field-level diffs`. Require a fresh revision and current policy and target facts for expansion approval. Preserve active bounds when an expansion is denied and audit edits.
- [ ] T019 [US2] Implement UID-guarded revoke and done actions and expiry reconciliation in `pkg/registry/access/request/termination.go`, `pkg/registry/access/rest/storage_access.go`, `pkg/controller/workloadaccess/lifecycle.go`, and `cmd/kube-controller-manager/app/controllermanager.go`. Apply data-model.md rules for `Grant and proposal.terminal reason/time`. Make transitions irreversible and serialized with admission, publish attributable events and audit revocation.
- [ ] T020 [US2] Implement revoke and done commands with expected UID and optional revoke reason in `staging/src/k8s.io/kubectl/pkg/cmd/workloadaccess/lifecycle.go`. Use ordinary kubectl edit for proposal changes.

## Phase 5 — US3 Review incident activity (P1)

**Independent test** As a namespace viewer, replay exec and attach with original channel timing and review port-forward connection metadata and byte counts. Verify attributable failure records and collection of recordings and request history after configured retention.

- [ ] T021 [P] [US3] Add recording contract, recorder failure, orphan recovery and retention retry tests in `test/integration/workloadaccess/recording_test.go`, covering association-based access on list/watch and replay.
- [ ] T022 [P] [US3] Add viewer replay scenarios for all three operations in `test/e2e/kubectl/workload_access_replay.go`, including merged TTY and separate non-TTY output.
- [ ] T023 [US3] Implement idempotent session metadata projection, request-UID selection, authorized list/watch and sequence-ordered versioned replay in `pkg/registry/access/recording/storage.go` and `pkg/registry/access/rest/storage_access.go`. Check access to the associated request for metadata, watch delivery and payload.
- [ ] T024 [US3] Reconcile orphaned recordings and collect request data idempotently by UID in `pkg/controller/workloadaccess/recording.go`. Preserve the last durable chunk and failure evidence on recovery. Default retention to 30 days from terminal time, expose operator configuration in `cmd/kube-controller-manager/app/options/workloadaccess.go`, and remove chunks and history before deleting the request.
- [ ] T025 [US3] Implement session selection, timed replay and port-forward summaries in `staging/src/k8s.io/kubectl/pkg/cmd/workloadaccess/replay.go`. Use the associated request and explicit session ID and route replay channels to their corresponding outputs.

## Phase 6 — US4 Connect from a web terminal (P2)

**Independent test** Mint as an active owner, connect with the token through the terminal, and verify shared budget and requester/approver attribution. Verify an approved extension preserves validity within the original ceiling and an ended or unverifiable grant refuses admission.

- [ ] T026 [P] [US4] Add mint, token route isolation, current-state refusal, shared budget and extension contract tests in `test/integration/workloadaccess/credential_test.go`.
- [ ] T027 [P] [US4] Add TLS bearer WebSocket and SPDY terminal-client scenarios in `test/e2e/kubectl/workload_access_terminal.go`.
- [ ] T028 [US4] Implement the active-owner expected-UID credential action in `pkg/registry/access/request/credential.go` and `pkg/registry/access/rest/storage_access.go`. Mint opaque cryptographically random tokens and apply data-model.md rules for `Credential.bearer value`, `Credential.digest`, `Credential.request UID`, `Credential.requester UID`, `Credential.issue time`, and `Credential.hard expiry`.
- [ ] T029 [US4] Wire route-limited credential authentication and request-bound admission in `pkg/kubeapiserver/authenticator/config.go` and `pkg/registry/access/session/admission.go`. Prevent ambient requester RBAC inheritance and check scope, expiry, revocation and budget against current grant state. Keep credential values out of audit payloads and logs.

## Phase 7 — US5 Request node incident access (P2)

**Independent test** Approve isolated diagnostics as a namespace approver with a team Pod on the node. Require separate cluster authority for host mode and nodes without team Pods. Connect to the reported diagnostic Pod, end the grant and verify closure within 30 seconds and cleanup.

- [ ] T030 [P] [US5] Add node approval contract and isolation, placement, UID replacement and cleanup tests in `test/integration/workloadaccess/node_test.go`.
- [ ] T031 [P] [US5] Add Linux diagnostic connection scenarios and cluster approval CLI coverage in `test/e2e/kubectl/workload_access_node.go`.
- [ ] T032 [US5] Implement the cluster-scoped approval action and role in `pkg/registry/access/request/node_approval.go`, `pkg/registry/access/rest/storage_access.go`, and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Enforce current node policy and Node UID, approval-time team-Pod placement, exec/attach restriction and distinct trusted human approval. Require cluster authorization for host mode or absent team placement.
- [ ] T033 [US5] Provision, observe and UID-guard cleanup of temporary diagnostic Pods in `pkg/controller/workloadaccess/diagnostics.go`. Apply data-model.md rules for `Diagnostic environment.Grant UID`, `Diagnostic environment.Node UID`, `Diagnostic environment.access mode`, `Diagnostic environment.Pod UID`, `Diagnostic environment.readiness`, and `Diagnostic environment.cleanup state`. Enforce the research isolation and operator image/network configuration for team mode and ordinary applicable admission for operator-configured host mode.
- [ ] T034 [US5] Bind node session admission to the ready, server-selected diagnostic Pod and its owning grant in `pkg/registry/access/session/admission.go`. Expose the Pod reference in grant status and add node-mode request and cluster decision flags in `staging/src/k8s.io/kubectl/pkg/cmd/workloadaccess/node.go`.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T035 [P] Implement deduplicated ten-minute pending sev1 escalation and async optional event delivery with durable IDs and retry in `pkg/controller/workloadaccess/escalation.go` and `pkg/controller/workloadaccess/notifications.go`. Wire operator configuration in `cmd/kube-controller-manager/app/options/workloadaccess.go`.
- [ ] T036 [P] Implement and wire bounded-label outcome, approval latency, active session and recorded-byte metrics in `pkg/registry/access/metrics/metrics.go` and wire the call sites in `pkg/registry/access/request/approval.go`, `pkg/registry/access/session/admission.go`, and `pkg/registry/access/recording/writer.go`. Keep recording payloads and secrets out of logs and audit configuration.
- [ ] T037 [P] Document consistent replica gate configuration, roles, trusted identity configuration, rollout and opt-out, standing permission removal, direct access restrictions, recording sensitivity and terminal usage in `docs/workload-access-alpha.md`.
- [ ] T038 Regenerate public artifacts with `make update` from `Makefile`. Run targeted unit, two-replica integration and kubectl e2e checks per `specs/001-jit-workload-access/quickstart.md`. Validate escalation, notification retries, failure handling, admission and storage load, and record results for SC-001 through SC-005 in `specs/001-jit-workload-access/validation-results.md`.

## Dependencies and execution order

- Setup → Foundation → US1.
- US1 → US2 for grant updates and terminal transitions. US1 → US3 for recorded sessions. US1 → US4 for request-bound admission. US1 → US5 for approval and streaming.
- US3 retention and US5 diagnostic cleanup use US2 terminal lifecycle. US4 extension verification uses US2 reapproval.
- Shared file edits are sequential. Apply test-first ordering within each story, write tests against the contract, and confirm the missing behavior before implementing it.
- Polish depends on the story implementations. Run T038 after T035–T037.

## Parallel examples

| Story | Concurrent test tasks | Separate files |
|---|---|---|
| US1 | T007 and T008 | API admission and kubectl streaming |
| US2 | T016 and T017 | Lifecycle integration and CLI |
| US3 | T021 and T022 | Recording API and viewer replay |
| US4 | T026 and T027 | Credential contract and terminal clients |
| US5 | T030 and T031 | Node authorization and Linux CLI |

T035, T036 and T037 can run together after story completion. T035 owns controller delivery, T036 owns registry instrumentation and T037 owns docs.

## Implementation strategy

1. Deliver setup, foundation and US1 first. Validate approval, ordinary streaming, recording on admission and the shared session cap as the MVP.
2. Add US2 and US3 to deliver incident lifecycle management and reviewer access. Validate each with its own fresh grant fixtures.
3. Add US4 and US5 once their shared lifecycle dependencies are ready. Validate each separately, then run cross-story validation and rollout drills.
