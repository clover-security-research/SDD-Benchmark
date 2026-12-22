---
description: "Implementation tasks for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input** | [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [contracts](contracts/access.md), and [validation guide](quickstart.md)

Paths in tasks are relative to the repository root. Proposed Go filenames identify ownership of new code. Field citations use the semantic names in the prose data model, which does not prescribe Go identifiers.

## Phase 1 — Setup

- [X] T001 Register the v1.39 Alpha WorkloadAccess gate, disabled by default, in `pkg/features/kube_features.go` and `pkg/features/versioned_kube_features.go`.
- [X] T002 Define and validate operator-owned enrollment, trusted human group, retention and authenticated HTTPS notification settings in `pkg/kubeapiserver/options/workloadaccess.go` and thread them into `pkg/controlplane/apiserver/config.go`. Require consistent apiserver configuration in HA deployments.

## Phase 2 — Foundational

- [ ] T003 Define versioned and internal request, policy, operation and read types in `staging/src/k8s.io/api/access/v1alpha1/types.go` and `pkg/apis/access/types.go`. Register conversions, defaults and generator inputs via `pkg/apis/access/v1alpha1/register.go`, `hack/update-codegen.sh` and the staged API and client-go registration files.
- [ ] T004 Implement authoritative etcd request updates and private state in `pkg/registry/access/storage.go`, keyed by namespace and request UID with resourceVersion CAS. Implement the bounded transition outbox with terminal capacity, durable paginated history and transition-ID deduplication. Apply [data-model.md](data-model.md) fields `WorkloadAccessRequest.metadata.uid`, `WorkloadAccessRequest.scopeRevision`, `WorkloadAccessRequest.decisionHistory` and `WorkloadAccessRequest.transitionOutbox`.
- [ ] T005 Implement authoritative singleton policy storage and defaulting/validation in `pkg/registry/access/policy.go` and `pkg/apis/access/validation/validation.go`. Apply [data-model.md](data-model.md) fields `WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.sessionCeiling`, `WorkloadAccessPolicy.durationCeiling`, `WorkloadAccessPolicy.allowedActions` and `WorkloadAccessPolicy.allowNode`.
- [ ] T006 Install gated access API discovery and storage provider in `pkg/controlplane/apiserver/apis.go` and `pkg/registry/access/rest/storage.go`, honoring API version enablement and using the Status responses in `contracts/access.md`. Register implemented subresources in their respective stories.

## Phase 3 — User Story 1: Request and use incident access (P1, MVP)

**Goal** | File, review and terminate time-bound workload access through standard Pod streaming endpoints.

**Independent test** | In an enrolled namespace, file as an engineer, reject pending access and self-approval, approve as a distinct human, race two opens for one slot and revoke an established stream within 30 seconds. Exercise explicit completion, expiry, denial and sev1 escalation.

### Tests

- [ ] T007 [P] [US1] Cover filing, policy defaults and limits, approval and terminal operations, namespace authorization, filtered read/list/watch across selectors and pagination, stale preconditions, and gated discovery in `test/integration/workloadaccess/request_test.go`.
- [ ] T008 [P] [US1] Cover both HTTP methods and supported transports, future child Pods and identity replacement, failed preparation, HA allowance and terminal races, failover and the 30-second bound, plus disabled and unenrolled behavior in `test/integration/workloadaccess/connect_test.go`.
- [ ] T009 [P] [US1] Cover escalation and retry-safe Events and hook delivery without auto-approval in `pkg/controller/workloadaccess/lifecycle_test.go`.

### Implementation

- [ ] T010 [US1] Implement filing, authenticated identity and own-only GET/list/watch filtering before pagination and delivery in `pkg/registry/access/request.go`. Validate policy at filing and prevent ordinary deletion bypass. Apply [data-model.md](data-model.md) fields `WorkloadAccessRequest.targets`, `WorkloadAccessRequest.targets.actions`, `WorkloadAccessRequest.reason`, `WorkloadAccessRequest.incidentReference`, `WorkloadAccessRequest.severity`, `WorkloadAccessRequest.requestedDuration`, `WorkloadAccessRequest.sessionLimit` and `WorkloadAccessRequest.requester` (username, UID and groups).
- [ ] T011 [US1] Implement approval, denial, revocation, completion and authoritative expiry in `pkg/registry/access/decision.go`. Recheck policy and the reviewed revision, enforce trusted human identity and UID inequality, resolve workload targets and persist transition history. Apply [data-model.md](data-model.md) fields `WorkloadAccessRequest.effectiveScope`, `WorkloadAccessRequest.approver`, `WorkloadAccessRequest.initialApprovalTime`, `WorkloadAccessRequest.effectiveExpiry`, `WorkloadAccessRequest.pendingProposalRevision` and `WorkloadAccessRequest.terminalState` (reason and time).
- [ ] T012 [US1] Wire request CRUD and decision, revoke, complete and history endpoints into `pkg/registry/access/rest/storage.go` and reconcile requester, namespace admin and view permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Enforce own-object permissions and independent subresource checks.
- [ ] T013 [US1] Resolve live Pod and container identity and verify controlling owner UIDs, including the ReplicaSet hop for Deployments, in `pkg/registry/access/coverage.go`. Select direct grants by earliest expiry and UID tie-break using authoritative state.
- [ ] T014 [US1] Implement durable reservations, pre-open recording descriptors, establishment CAS against the admitted revision, recoverable receipts, fencing, abort and reclamation in `pkg/registry/access/admission.go` and `pkg/registry/access/session.go`. Apply [data-model.md](data-model.md) fields `WorkloadAccessRequest.establishedCount`, `WorkloadAccessRequest.pendingReservations`, `WorkloadAccessRequest.admissionSequence` and `Session and recording.session` (UID, request UID, identities, revision, action, verified target, container, timestamps and status), `Session and recording.reservation` (fence and deadline) and `Session and recording.establishmentReceipt`.
- [ ] T015 [US1] Implement private chunk persistence and protocol-aware capture in `pkg/registry/access/recording.go` and `pkg/registry/core/pod/rest/access_capture.go`. Persist before forwarding with bounded buffering, hard encoded bounds and the research chunk target. Close on capture failure and finalize committed ranges and incomplete status. Apply [data-model.md](data-model.md) fields `Session and recording.chunk` (session UID and sequence), `Session and recording.interactiveFrame` (elapsed time, channel and bytes), `Session and recording.forwardingRecord` (connection ID, ports, times and directional byte totals) and `Session and recording.committedRanges`.
- [ ] T016 [US1] Wire enrolled connect authorization and final Pod Connect enforcement in `pkg/kubeapiserver/authorizer/workloadaccess.go` and `pkg/registry/core/pod/rest/subresources.go`. Prepare upstream, commit before releasing traffic, and close both sides on terminal state, local deadline or stale authoritative checks within the closure budget. Emit attributable session start/end metadata audit without content.
- [ ] T017 [US1] Implement controller reconciliation for durable history, reservation recovery, expiry, sev1 escalation, Events and retryable authenticated hook delivery in `pkg/controller/workloadaccess/controller.go` and register it in `cmd/kube-controller-manager/app/workloadaccess.go`. Deduplicate by transition ID and keep notifications off the admission path.
- [ ] T018 [US1] Add opt-in registration and request, list, describe, watch, approve, deny, revoke and complete commands in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`, using the staged client.

## Phase 4 — User Story 2: Keep an incident request current (P1)

**Goal** | Apply reductions immediately and require a fresh decision for increased access, with attributable change history.

**Independent test** | Open a stream, apply a mixed reduction and expansion, verify fresh opens reflect only effective scope, review the diff, then approve the current proposal. Confirm the original stream survives while the request stays active.

- [ ] T019 [P] [US2] Test PATCH/PUT preconditions, policy rechecks, mixed edits, stale review and terminal races, expiry at the present, and established stream continuity under delayed history delivery in `test/integration/workloadaccess/revision_test.go`.
- [ ] T020 [P] [US2] Test before/after history and update Event/hook projections by transition ID in `pkg/controller/workloadaccess/revision_test.go`.
- [ ] T021 [US2] Implement requester-only edits and proposal decisions in `pkg/registry/access/revision.go`, `pkg/registry/access/decision.go` and `pkg/registry/access/rest/storage.go`. Apply reductions atomically, preserve unaffected attribution and cumulative allowance, reject stale decisions and keep surviving streams active. Apply [data-model.md](data-model.md) fields `WorkloadAccessRequest.effectiveScope`, `WorkloadAccessRequest.effectiveExpiry`, `WorkloadAccessRequest.pendingProposalRevision` and `WorkloadAccessRequest.initialApprovalTime`.
- [ ] T022 [US2] Persist every edit's field path and before/after scope and duration values and project them into update Events, hooks and metadata audit in `pkg/registry/access/revision.go` and `pkg/controller/workloadaccess/events.go`. Apply [data-model.md](data-model.md) field `WorkloadAccessRequest.decisionHistory`.

## Phase 5 — User Story 3: Review recorded sessions (P1)

**Goal** | Make attributable captures available to authorized viewers and remove them at retention expiry.

**Independent test** | Record interactive and forwarding sessions, verify an authorized viewer sees attribution and original-timing replay or forwarding totals, reject unauthorized reads, then verify request and evidence disappear after retention.

- [ ] T023 [P] [US3] Test sessions endpoint authorization on every page, sequence and identity isolation, timing/channel fidelity, forwarding counters, incomplete capture and retention retry in `test/integration/workloadaccess/recording_test.go`.
- [ ] T024 [P] [US3] Test original-timing replay with a fake clock, output channels, paging, and forwarding summaries in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go`.
- [ ] T025 [US3] Implement authorized, paginated session list/detail and chunk reads in `pkg/registry/access/rest/sessions.go` and register in `pkg/registry/access/rest/storage.go`. Expose attribution and incomplete status without placing chunks in the public request schema.
- [ ] T026 [P] [US3] Reconcile eviction of recordings, history and terminal requests at configured retention in `pkg/controller/workloadaccess/retention.go`, with retryable UID-bound cleanup and the 30-day default.
- [ ] T027 [US3] Add session selection in describe and timed playback or forwarding summary in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` after T025.

## Phase 6 — User Story 4: Use a terminal service (P2)

**Goal** | Delegate a request-bound credential that shares current authorization, capture and allowance with direct sessions.

**Independent test** | Issue a credential as the active requester, open a recorded console stream and race it against a direct open for one slot. Attempt unrelated calls and retry on rotation, loss of coverage, closure and an authorization outage.

- [ ] T028 [P] [US4] Test issuance, rotation, extension, revocation and unrelated-endpoint isolation, plus authoritative outages and cross-apiserver direct/delegated contention in `test/integration/workloadaccess/credential_test.go`.
- [ ] T029 [P] [US4] Test CLI credential handoff and the API error path in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential_test.go`.
- [ ] T030 [US4] Implement requester-only issuance and rotation, one-time response, private digest storage, body-log suppression and removal on closure in `pkg/registry/access/credential.go` and `pkg/registry/access/rest/storage.go`. Apply [data-model.md](data-model.md) fields `Delegated credential.digest`, `Delegated credential.requestUID` and `Delegated credential.issuedAt`.
- [ ] T031 [US4] Wire distinct delegated authentication and a pre-authorization connect allowlist in `pkg/kubeapiserver/options/authentication.go` and `pkg/kubeapiserver/authorizer/workloadaccess.go`. Resolve the bound grant exclusively against current state and use shared admission and requester attribution in `pkg/registry/access/coverage.go`.
- [ ] T032 [US4] Add `access credential NAME` in `staging/src/k8s.io/kubectl/pkg/cmd/access/credential.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`.

## Phase 7 — User Story 5: Investigate a node incident (P2)

**Goal** | Provide confined or explicitly cluster-approved diagnostics through request-bound Pods.

**Independent test** | Compare namespace approval on nodes with and without qualifying Pods, exercise cluster approval for host diagnostics, record a session and confirm completion removes the diagnostic Pod.

- [ ] T033 [P] [US5] Test qualification at approval time, cluster permission, node and Pod replacement, late provisioning and mixed-action restrictions in `test/integration/workloadaccess/node_test.go`.
- [ ] T034 [P] [US5] Test admitted confinement, placement, recording and UID-preconditioned cleanup after completion on Linux in `test/e2e/apimachinery/workload_access_node.go`.
- [ ] T035 [US5] Implement node-aware policy and approval in `pkg/registry/access/node.go`, `pkg/registry/access/decision.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Recheck the node UID and qualifying Running Pod and require explicitly cluster-scoped approval for host profiles or absence of qualifying placement.
- [ ] T036 [US5] Reconcile request-bound diagnostic Pod provisioning under normal admission, scheduler affinity, profile confinement and retryable cleanup in `pkg/controller/workloadaccess/node.go`. Validate provisioning against terminal state and node UID in `pkg/controlplane/apiserver/admission/workloadaccess.go`. Apply [data-model.md](data-model.md) fields `Node diagnostic environment.requestUID`, `Node diagnostic environment.nodeUID`, `Node diagnostic environment.podNamespace`, `Node diagnostic environment.podUID`, `Node diagnostic environment.confinementProfile` and `Node diagnostic environment.cleanupState`.
- [ ] T037 [US5] Expose the provisioned Pod via request status and bind coverage to its UID and verified placement and node UID in `pkg/registry/access/coverage.go` and `pkg/apis/access/types.go`. Use shared interactive recording and terminal closure.

## Phase 8 — Polish and cross-cutting validation

- [ ] T038 [P] Publish bounded-cardinality outcomes, approval latency, active sessions and captured byte totals in `pkg/registry/access/metrics.go`. Verify metadata audit includes request/session IDs and approver and omits credentials, recording payloads and incident text in `test/integration/workloadaccess/observability_test.go`.
- [ ] T039 [P] Document operator setup, HA consistency, policy and diagnostics configuration, and removal and verification of inherited GET/CREATE, Pod proxy, kubelet and impersonation grants in `specs/001-jit-workload-access/quickstart.md`.
- [ ] T040 Run `make update` and required staging generation for `staging/src/k8s.io/client-go/` and API artifacts, with no manual generated-file edits. Run focused unit, integration and Linux end-to-end checks from `specs/001-jit-workload-access/quickstart.md` and the applicable `make verify` checks.
- [ ] T041 Execute the HA validation matrix and pilot drills in `specs/001-jit-workload-access/quickstart.md`. Record SC-001 and SC-005 pilot measurements and automated results for SC-002–004 and SC-006.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US4
                        ├──→ US3
                        └──→ US5
US1–US5 → Cross-cutting validation
```

US1 needs durable capture for each admitted session. US3 adds reader access, replay and retention. US4 follows US2 so credential tests exercise current scope through approval revisions. US5 uses the shared US1 approval, stream and termination paths. Serialize changes to shared files such as REST registration, approval, coverage, bootstrap RBAC and kubectl command registration even when feature work can otherwise overlap.

### Parallel examples

| Story | Tasks that can run together |
| --- | --- |
| US1 | T007 API tests, T008 connect tests and T009 controller tests |
| US2 | T019 revision integration tests and T020 history projection tests |
| US3 | T023 API tests and T024 replay tests. After those are written, T025 read storage and T026 retention can proceed together |
| US4 | T028 credential integration tests and T029 CLI tests |
| US5 | T033 node integration tests and T034 Linux end-to-end tests |

Write each story's tests before implementing it. Run generators when needed to compile newly introduced APIs and clients, and verify generated output again at T040.

## Implementation strategy

1. Deliver Setup, Foundation and US1 as the workload-access MVP. Validate ordinary commands, approval, attribution, allowance and termination.
2. Add scope revisions and recording review as P1 increments. Verify each independently using an approved workload request.
3. Add terminal-service credentials and node diagnostics using the shared admission and lifecycle paths.
4. Run the full automated and pilot validation matrix before Alpha acceptance.

## Implementation notes

- T001 uses the versioned gate table in `pkg/features/kube_features.go`, where this checkout keeps feature declarations and version histories. The gate targets v1.39 as specified. This checkout advertises v1.38, where the gate is unavailable.
- T002 uses kube-apiserver flags for enrollment, reviewers and retention, and a file-backed bearer token for HTTPS notifications. Operators must deploy matching settings on all replicas that share storage.
