---
description: "Implementation tasks for Container Checkpoint & Restore"
---

# Tasks — Container Checkpoint & Restore

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/checkpoint.md), and [validation guide](quickstart.md).

Paths in task descriptions are repository-relative unless they identify a design document. [P] identifies work that can run alongside the indicated peer tasks once their prerequisites are satisfied. Story tests encode the specification’s acceptance scenarios. Author them before the corresponding implementation and confirm they fail once the interfaces build. Use the repository Go license header, staged public APIs, and `make update` for generated files.

## Phase 1 — Setup

- [X] T001 Register the v1.39 default-off ContainerCheckpointAPI gate and its ContainerCheckpoint dependency in `pkg/features/kube_features.go` (FR-001).
- [X] T002 [P] Prepare the reusable progress-marker, entrypoint-sentinel, destination-mount and external OCI fixture definitions in `test/e2e/testing-manifests/checkpoint/workload.yaml` and `test/e2e/testing-manifests/checkpoint/import.yaml` per quickstart.md.

## Phase 2 — Foundational prerequisites

- [X] T003 Define and register checkpoint and store API types, including status and archive descriptors, in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`, `staging/src/k8s.io/api/checkpoint/v1alpha1/register.go`, `pkg/apis/checkpoint/types.go` and `pkg/apis/checkpoint/v1alpha1/register.go`.
- [X] T004 Implement defaults, validation and update rules in `pkg/apis/checkpoint/v1alpha1/defaults.go` and `pkg/apis/checkpoint/validation/validation.go`. Apply data-model.md definitions for `ContainerCheckpoint.source`, `ContainerCheckpoint.source.pod.name`, `ContainerCheckpoint.source.pod.container`, `ContainerCheckpoint.source.import.reference`, `ContainerCheckpoint.purpose`, `ContainerCheckpoint.storeName`, `ContainerCheckpoint.ttlSecondsAfterFinished`, `ContainerCheckpoint.retainUntil`, `CheckpointStore.endpoint`, `CheckpointStore.repository`, `CheckpointStore.caBundle`, `CheckpointStore.credentialSecretRef`, `ClusterCheckpointStore.endpoint`, `ClusterCheckpointStore.repository`, `ClusterCheckpointStore.caBundle`, `ClusterCheckpointStore.default` and `ClusterCheckpointStore.credentialBindings`.
- [X] T005 Wire gated group discovery, scoped CRUD and system status storage in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, `pkg/registry/checkpoint/containercheckpoint/strategy.go`, `pkg/registry/checkpoint/store/strategy.go`, `pkg/controlplane/instance.go` and `pkg/kubeapiserver/default_storage_factory_builder.go`. Register generator inputs in `hack/update-codegen.sh` and run `make update`.
- [X] T006 Implement transactionally unique default ownership, store selection, destination pinning and credential bindings in `pkg/registry/checkpoint/store/selection.go`. Apply data-model.md definitions for `ClusterCheckpointStore.default`, `ClusterCheckpointStore.credentialBindings`, `CheckpointStore.canonicalDestination` and `ClusterCheckpointStore.canonicalDestination`. Include namespace and checkpoint name in default repository paths.
- [X] T007 [P] Implement streaming OCI push, pull and delete with backpressure, cancellation, operator-approved HTTPS destinations, DNS and connection checks, redirect and token-realm enforcement and action-scoped credentials in `pkg/checkpoint/oci/transport.go`. Apply data-model.md definitions for `Archive.canonicalRepository`, `Archive.manifestDigest`, `Archive.tarSHA256Digest`, `Archive.byteCount` and `Archive.mediaType` to descriptor and stream verification.
- [ ] T008 [P] Implement the API-server-owned durable CAS ledger in `pkg/registry/checkpoint/ledger/storage.go`. Apply data-model.md definitions for `Digest coordination.canonicalRepository`, `Digest coordination.manifestDigest`, `Digest coordination.managedOwnership`, `Digest coordination.referenceReservations`, `Digest coordination.activeOperationPins` and `Digest coordination.deletionState`, including fencing, orphan recovery and delete serialization.
- [X] T009 [P] Add metadata, editor, administrator, operator and responder RBAC and independent archive, grant and status permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Preserve the legacy endpoint authorization and cover resource mutations and archive reads through existing API audit policy.
- [ ] T010 Wire controller registration, storage, archive-size and probe interval configuration, and bounded metrics registration in `cmd/kube-controller-manager/app/checkpoint.go`, `cmd/kube-controller-manager/app/controllermanager.go` and `pkg/checkpoint/metrics/metrics.go`. Expose kubelet checkpoint directory and restore enablement plumbing through the internal and staged `pkg/kubelet/apis/config/types.go` and `staging/src/k8s.io/kubelet/config/v1beta1/types.go`.

## Phase 3 — US1 Capture a running container (P1, MVP)

**Goal** — Capture and retrieve a running container through the API as a namespace developer.

**Independent test** — Use an operator-provisioned ready default store. Capture and download a known running container, verify the tar digest and source liveness, and verify a concurrent capture waits until the upload releases the instance slot.

- [ ] T011 [P] [US1] Test capture CRUD and status, disabled discovery, legacy authorization, independent archive authorization and download HTTP and audit semantics in `test/integration/apiserver/checkpoint_test.go` and `test/integration/auth/checkpoint_test.go`.
- [ ] T012 [P] [US1] Test regular, init and ephemeral capture, same-name replacement, contention through upload, stale fencing, cancellation, restart, size limits and digest-verified CLI publication in `pkg/controller/checkpoint/capture_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`.
- [X] T013 [US1] Reconcile source identity, assignment, phases, fenced claims and terminal reasons in `pkg/controller/checkpoint/capture.go`. Implement data-model.md definitions for `ContainerCheckpoint.sourcePodUID`, `ContainerCheckpoint.runtimeContainerIdentity`, `ContainerCheckpoint.assignedNode`, `ContainerCheckpoint.phase`, `ContainerCheckpoint.observedGeneration`, `ContainerCheckpoint.timestamps` and `ContainerCheckpoint.conditions`.
- [X] T014 [US1] Broker capture operations and active-attempt status by authenticated node, assigned checkpoint UID and source identity in `pkg/registry/checkpoint/operation/capture.go` and `plugin/pkg/auth/authorizer/node/node_authorizer.go`. Keep team credentials server-side and scope default node credentials to the authorized operation.
- [X] T015 [US1] Implement the kubelet worker in `pkg/kubelet/checkpoint/capture.go` and wire it in `pkg/kubelet/kubelet.go`. Recheck live identity and Never immediately before CRI, leave a Diagnostic source running, enforce bounded upload, and clean protected staging after terminal outcomes and on restart.
- [X] T016 [US1] Finalize capture and publish verified archive metadata after reserving the ledger reference and installing cleanup protection in `pkg/registry/checkpoint/operation/commit.go`. Apply data-model.md definitions for `ContainerCheckpoint.archive`, `ContainerCheckpoint.summary`, `Archive.storeUID`, `Archive.canonicalRepository`, `Archive.manifestDigest`, `Archive.tarSHA256Digest`, `Archive.byteCount`, `Archive.mediaType`, `Archive.ownership` and `Archive.summary`. Emit Captured, Uploaded and CaptureFailed and record capture purpose, result, duration and size.
- [X] T017 [US1] Expose the authorized archive stream in `pkg/registry/checkpoint/containercheckpoint/archive.go` and register it in `pkg/registry/checkpoint/rest/storage_checkpoint.go`. Resolve immutable identity, pin transfer, use separate default pull credentials and handle upstream failures and corruption according to the contract.
- [X] T018 [US1] Wire capture and atomic verified download in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Submit the request, print its name, and publish a temporary download only after hash verification.
- [ ] T019 [US1] Validate developer capture, contention and verified retrieval without node access against the Linux runtime and default-store fixture in `test/e2e_node/checkpoint_test.go` (SC-001).

## Phase 4 — US2 Promote a warmed workload (P1)

**Goal** — Restore controller-created replicas with destination policy and identity enforced.

**Independent test** — Use a completed checkpoint fixture. Restore 40 replicas across namespaces and verify the progress marker, destination mounts and identity, and the warm-cache readiness target. Check pending, incompatible, corrupt and revoked-grant cases with the entrypoint sentinel.

- [ ] T020 [P] [US2] Test Pod and workload API handling, UID binding, grant subresource authorization, revocation and node assignment in `test/integration/apiserver/checkpoint_restore_test.go` and `test/integration/auth/checkpoint_restore_test.go`.
- [ ] T021 [P] [US2] Test unsupported runtimes, pending references, corrupt or incompatible archives, policy rejection and cache reauthorization with zero fallback starts in `pkg/kubelet/kuberuntime/checkpoint_restore_test.go`.
- [X] T022 [US2] Add core container restore fields, conversion and validation in `staging/src/k8s.io/api/core/v1/types.go`, `pkg/apis/core/types.go` and `pkg/apis/core/validation/validation.go`. Apply data-model.md definitions for `Restore reference and grant.restoreFrom.checkpoint.name` and `Restore reference and grant.restoreFrom.checkpoint.namespace` and its required image relationship. Preserve persisted restore intent and reject explicit disabled usage through Pod and workload strategies. Run `make update`.
- [X] T023 [US2] Implement source-owner grant writes, admission-time resolution and compatible node placement in `pkg/registry/checkpoint/containercheckpoint/restoregrants.go`, `plugin/pkg/admission/checkpoint/admission.go` and `pkg/kubelet/nodestatus/setters.go`. Apply data-model.md definitions for `Restore reference and grant.checkpointUID`, `Restore reference and grant.destinationNamespace` and `Restore reference and grant.serviceAccount`. Bind controller-created Pods to destination workload identity and exclude older or disabled nodes.
- [X] T024 [US2] Authorize scoped restore operations and cache reuse from bound Pod UID and container using current grant, checkpoint state and policy in `pkg/registry/checkpoint/operation/restore.go`. Verify immutable bytes before protected cache admission in `pkg/kubelet/checkpoint/cache.go`; reauthorize every reuse.
- [X] T025 [US2] Define capability-negotiated restore, side-effect-free effective settings preflight and restore-specific start bound to the verified archive and destination config in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. Wire the staged runtime interface, client and fake in `staging/src/k8s.io/cri-api/pkg/apis/services.go`, `staging/src/k8s.io/cri-client/pkg/remote_runtime.go` and `staging/src/k8s.io/cri-client/pkg/fake/fake_runtime.go`. Regenerate through `make update`.
- [X] T026 [US2] Branch in shared startup in `pkg/kubelet/kuberuntime/kuberuntime_container.go` and enforce effective settings and compatibility in `pkg/kubelet/kuberuntime/checkpoint_restore.go`. Recheck preflight binding and policy at execution, map destination environment, mounts and ServiceAccount credentials, report waiting and actionable failures, emit restore events and metrics, and fail closed on disabled, unsupported or unsuccessful restore.
- [ ] T027 [US2] Qualify the restore extension with actual containerd and CRI-O fixtures in `test/e2e_node/checkpoint_restore_test.go` and measure the 40-replica rollout in `test/e2e/apps/checkpoint_restore.go` (SC-002). Record runtime qualification as a release dependency in `specs/001-container-checkpoint-restore/quickstart.md`.

## Phase 5 — US3 Preserve evidence and honor capture exclusions (P1)

**Goal** — Protect original evidence throughout an authorized hold and enforce Pod exclusion across capture entry points.

**Independent test** — Exercise responder, editor and controller identities against ordinary and opted-out Pods, including policy added while queued. Advance a fake clock through 400 days and verify early deletion and shortening fail and retrieval remains byte-identical until expiry.

- [ ] T028 [P] [US3] Test forensic capture and extension authorization, TTL and hold boundaries, namespace deletion, transfer/reference races and retryable registry deletion in `test/integration/apiserver/checkpoint_retention_test.go`.
- [ ] T029 [P] [US3] Test Never across purpose and requester, including policy changes before a queued worker reaches CRI, in `pkg/kubelet/checkpoint/policy_test.go`.
- [X] T030 [US3] Protect forensic create, extension and deletion in `pkg/registry/checkpoint/containercheckpoint/retention.go`, `pkg/registry/checkpoint/store/protection.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/forensic.go`. Apply data-model.md definitions for `Forensic hold.deadline`, `Forensic hold.ownership`, `Forensic hold.retentionCapability` and `ContainerCheckpoint.retainUntil`; resolve CLI duration from capture time and protect store/Secret dependencies.
- [X] T031 [US3] Implement fake-clock-testable terminal TTL, authoritative expiry and finalizer cleanup with fresh UID/resource-version checks in `pkg/controller/checkpoint/retention.go`. Apply data-model.md definitions for `ContainerCheckpoint.ttlSecondsAfterFinished`, `Forensic hold.deadline` and `Digest coordination.deletionState`; retry visible cleanup failures and emit ArchiveDeleted after successful managed removal.
- [X] T032 [US3] Enforce PolicyNever on every new capture path in `pkg/kubelet/checkpoint/capture.go` and `pkg/controller/checkpoint/capture.go`, sharing the final node check with migration and preserving forensic source liveness (SC-004).

## Phase 6 — US4 Diagnose a team registry (P2)

**Goal** — Surface actionable store readiness and recover on configuration or credential changes.

**Independent test** — Probe invalid, pull-only and valid push credentials and an unreachable endpoint. Verify distinct sanitized reasons and recovery within 70 seconds under defaults.

- [ ] T033 [P] [US4] Test readiness contract, bounded probe timing, credential rotation, sanitized excerpts and destination checks with a controllable TLS registry in `test/integration/apiserver/checkpoint_store_test.go`.
- [X] T034 [P] [US4] Implement the scoped push-and-cancel probe and safe failure diagnostics in `pkg/checkpoint/oci/probe.go` per contracts/checkpoint.md.
- [X] T035 [US4] Reconcile new and changed stores and Secrets, schedule periodic bounded probes, and report results in `pkg/controller/checkpoint/store.go`. Apply data-model.md definitions for `CheckpointStore.ready`, `CheckpointStore.observedGeneration`, `CheckpointStore.probeTime`, `CheckpointStore.diagnostics` and the corresponding `ClusterCheckpointStore.ready`, `ClusterCheckpointStore.observedGeneration`, `ClusterCheckpointStore.probeTime` and `ClusterCheckpointStore.diagnostics` definitions.
- [ ] T036 [US4] Record timing and representative administrator diagnosis exercise results against SC-005 in `specs/001-container-checkpoint-restore/quickstart.md`.

## Phase 7 — US5 Import a checkpoint (P2)

**Goal** — Register authorized external artifacts as immutable restore sources.

**Independent test** — Import a compatible artifact with no source Pod and restore the marker. Verify inaccessible, invalid and oversized artifacts fail with specific reasons.

- [ ] T037 [P] [US5] Test immutable digest resolution, absent summaries, unauthorized repositories, malformed and oversized artifacts, and preservation of externally owned manifests in `test/integration/apiserver/checkpoint_import_test.go`.
- [X] T038 [P] [US5] Implement bounded format detection and available summary extraction for supported checkpoint runtime fixtures in `pkg/checkpoint/oci/format.go`.
- [X] T039 [US5] Reconcile authorized import through verification, ledger reservation and immutable publication in `pkg/controller/checkpoint/import.go`. Apply data-model.md definitions for `ContainerCheckpoint.source.import.reference`, `ContainerCheckpoint.purpose`, `Archive.manifestDigest`, `Archive.tarSHA256Digest`, `Archive.byteCount`, `Archive.mediaType`, `Archive.ownership` and `Archive.summary`; emit Imported and leave unsupported or failed artifacts unavailable.
- [ ] T040 [US5] Exercise approved external artifacts on compatible restore nodes and rejection fixtures in `test/e2e/apps/checkpoint_import.go` (SC-006).

## Phase 8 — US6 Resume an opted-in Job after preemption (P2)

**Goal** — Hand off saved Job progress within an existing shutdown deadline.

**Independent test** — Trigger supported notice with adequate time and confirm commit precedes stop and the replacement resumes the marker. Repeat with failed upload and insufficient notice and verify ordinary termination proceeds without a usable migration checkpoint.

- [ ] T041 [P] [US6] Test Job opt-in, indexed and ordinary replacement, attempt replay, CLI stop authorization and commit/deadline ordering in `test/integration/job/checkpoint_test.go`.
- [X] T042 [P] [US6] Test bounded notice delivery and failure without premature stop in `pkg/kubelet/nodeshutdown/checkpoint_test.go`.
- [X] T043 [US6] Wire trusted Linux graceful shutdown notice into durable migration intent in `pkg/kubelet/nodeshutdown/nodeshutdown_manager_linux.go` and `pkg/registry/checkpoint/operation/migration.go`. Apply data-model.md definitions for `Migration intent.sourcePodUID`, `Migration intent.containerID`, `Migration intent.jobUID`, `Migration intent.completionIndex`, `Migration intent.deadline` and `Migration intent.checkpointUID`.
- [X] T044 [US6] Implement authorized commit-before-stop and restart-safe stop acknowledgement for Job and CLI migration in `pkg/kubelet/checkpoint/migration.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/migration.go`. Apply data-model.md definitions for `Migration intent.commitAcknowledgment` and `Migration intent.stopAcknowledgment`. Reject unsafe restart configurations and keep ordinary termination in control on failure or expiry before commit.
- [X] T045 [US6] Add Job opt-in and idempotent replacement selection with validated source, Job and index identity in `pkg/controller/job/checkpoint.go` and `pkg/controller/job/job_controller.go`. Inject only committed authorized restore references.
- [ ] T046 [US6] Validate the graceful shutdown handoff and failure cases on a qualified runtime in `test/e2e_node/checkpoint_migration_test.go` (SC-003).

## Phase 9 — Polish and cross-cutting validation

- [ ] T047 Regenerate API, client, CRI, kubelet config and metrics artifacts with `make update` from `./Makefile`, run targeted Go tests and repository verification, and check generated changes and staged module boundaries.
- [ ] T048 Run the end-to-end acceptance matrix in `specs/001-container-checkpoint-restore/quickstart.md` and record outcomes for SC-001 through SC-006, including upgrade/skew, credential boundaries, observability and race recovery.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US3 ────────┐
                   → US2 ──┬─→ US5 ───┼→ Polish
                   → US4 ──┘          │
                  US1 + US2 + US3 → US6 → Polish
```

- US1 uses an operator-provisioned ready store fixture for independent acceptance. Complete US4 for production readiness reconciliation.
- US2 starts from a completed fixture and can be tested independently of US1. US3 extends the US1 capture and download path. US5’s import controller can start after foundation; full import-to-restore acceptance needs US2 and a ready store, which US4 provides outside fixtures.
- US6 integrates the capture, restore and exclusion paths. Run its notice tests independently before wiring the handoff. Serialize shared-file changes such as API installation, node authorization and generation before running integration checks.
- Within a story, write the contract and behavior tests first, then implement API or controller logic, wire entry points and run the story checkpoint.

### Parallel examples

| Story | Parallel work |
|---|---|
| US1 | T011 API and authorization tests alongside T012 capture and CLI tests |
| US2 | T020 API tests alongside T021 runtime failure tests |
| US3 | T028 hold and cleanup tests alongside T029 node policy tests |
| US4 | T033 readiness tests alongside T034 OCI probe, after the tests describe the expected contract |
| US5 | T037 import tests alongside T038 artifact format work, after the tests describe the expected contract |
| US6 | T041 Job integration tests alongside T042 node shutdown tests |

## Implementation strategy

1. Complete setup, foundation and US1. Demonstrate capture and independently authorized digest-verified download against a ready default store fixture.
2. Validate US2 with a completed fixture and add US3 evidence and exclusion controls. Deliver US4 readiness early enough to exercise all store-backed workflows with reconciled stores.
3. Verify external imports through US2, then test the combined US6 capture-to-restore handoff against the node deadline. Finish with the full validation matrix.
