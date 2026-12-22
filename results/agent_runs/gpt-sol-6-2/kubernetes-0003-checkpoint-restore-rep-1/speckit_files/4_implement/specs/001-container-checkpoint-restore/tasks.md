---
description: "Implementation tasks for the Container Checkpoint & Restore API"
---

# Tasks — Container Checkpoint & Restore API

**Inputs** · [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contracts](contracts/interfaces.md), and [validation quickstart](quickstart.md).

`[P]` identifies work that can run alongside the tasks named in the parallel examples, once their prerequisites are met.

## Phase 1 — Setup

- [X] T001 Register the default-off Kubernetes v1.39 Alpha ContainerCheckpointAPI gate and its ContainerCheckpoint dependency in `pkg/features/kube_features.go`.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Add internal and versioned kubelet settings for the local checkpoint directory, size cap and restore enablement, with defaulting and validation in `pkg/kubelet/apis/config/types.go`, `pkg/kubelet/apis/config/v1beta1/defaults.go`, `pkg/kubelet/apis/config/validation/validation.go` and `staging/src/k8s.io/kubelet/config/v1beta1/types.go`.
- [X] T003 [P] Add probe interval, ordinary TTL, forensic retention and separate operator credential configuration to `pkg/controller/apis/config/types.go`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and `cmd/kube-controller-manager/app/options/options.go`, using the defaults in `specs/001-container-checkpoint-restore/contracts/interfaces.md`.
- [X] T004 [P] Define and register internal and versioned checkpoint resources, status and conversion/defaulting hooks in `pkg/apis/checkpoint/types.go`, `pkg/apis/checkpoint/install/install.go`, `pkg/apis/checkpoint/v1alpha1/defaults.go`, and `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Implement the canonical fields from `data-model.md`: `ContainerCheckpoint.source`, `ContainerCheckpoint.source.pod`, `ContainerCheckpoint.source.pod.name`, `ContainerCheckpoint.source.pod.container`, `ContainerCheckpoint.source.import`, `ContainerCheckpoint.storeRef`, `ContainerCheckpoint.storeRef.scope`, `ContainerCheckpoint.storeRef.name`, `ContainerCheckpoint.purpose`, `ContainerCheckpoint.ttlSecondsAfterCompletion`, `ContainerCheckpoint.retainUntil` and `ContainerCheckpoint.allowedRestoreNamespaces`.
- [X] T005 Implement immutable selections, the source union, import purpose restrictions, field ownership and transition validation in `pkg/apis/checkpoint/validation/validation.go` and `pkg/registry/checkpoint/containercheckpoint/strategy.go`. Enforce the `data-model.md` definitions for `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.conditions`, `ContainerCheckpoint.status.timestamps`, `ContainerCheckpoint.status.storeUID`, `ContainerCheckpoint.status.repository`, `ContainerCheckpoint.status.sourcePodUID`, `ContainerCheckpoint.status.node`, `ContainerCheckpoint.status.containerID`, `ContainerCheckpoint.status.attemptID`, and `ContainerCheckpoint.status.completionTime`.
- [X] T006 Implement namespace and cluster store strategies in `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`, applying the canonical fields from `data-model.md`: `CheckpointStore.registryURL`, `CheckpointStore.repository`, `CheckpointStore.secretRef`, `CheckpointStore.caBundle`, `ClusterCheckpointStore.registryURL`, `ClusterCheckpointStore.repository`, `ClusterCheckpointStore.secretRef`, `ClusterCheckpointStore.caBundle`, `ClusterCheckpointStore.default`, `CheckpointStore.status.observedGeneration`, `CheckpointStore.status.Ready`, `CheckpointStore.status.lastProbeTime`, `ClusterCheckpointStore.status.observedGeneration`, `ClusterCheckpointStore.status.Ready` and `ClusterCheckpointStore.status.lastProbeTime`. Protect repository identity while referenced and use storage name uniqueness for the default.
- [X] T007 Register native storage and status routes with gate-controlled serving and discovery in `pkg/registry/checkpoint/rest/storage_checkpoint.go` and `pkg/controlplane/instance.go`. Preserve stored objects across gate toggles and keep normal audit handling.
- [X] T008 Configure generation for the staged API, typed clients and informers in `hack/update-codegen.sh` and `hack/_update-generated-protobuf-dockerized.sh` and run `make update` after registration. Repeat generation whenever API, CRI or component configuration inputs change.
- [X] T009 [P] Implement shared OCI HTTPS transport and credential audience policy in `pkg/checkpoint/registry/transport.go`. Enforce endpoint restrictions on DNS resolution, redirects, token exchanges and upload locations and sanitize registry diagnostics.
- [X] T010 Implement immutable store resolution and scoped credentials in `pkg/controller/checkpoint/store_resolver.go`, including default repository expansion, operation-specific node and control-plane access, missing Secret errors and rotation without rebinding the resolved store UID or repository.
- [X] T011 Implement readiness probing and controller registration in `pkg/controller/checkpoint/store_probe.go` and `cmd/kube-controller-manager/app/checkpoint.go`. Probe at creation and periodically using the configured interval and ten-second deadline, exercise repository push permission and discard stale generation or credential results.
- [X] T012 Implement streaming OCI publication and verification primitives in `pkg/checkpoint/registry/artifact.go`. Preserve the original tar, enforce the configured byte cap, validate immutable manifest and tar metadata, and reconcile ambiguous publications by attempt ID.
- [X] T013 Implement the durable claim ledger and cleanup reservations in `pkg/registry/checkpoint/artifact/ledger.go`. Apply `data-model.md` to `Artifact.registry`, `Artifact.repository`, `Artifact.manifestDigest`, `Artifact.ownership`, `Artifact.tarDigest`, `Artifact.size`, `Artifact.checkpointUIDClaims`, `Artifact.publicationReservation` and `Artifact.deletionReservation`. Use optimistic concurrency to serialize reference acquisition and managed-manifest deletion, preserve uncertain or external ownership and reconcile reservations after restart.
- [X] T014 Implement publication completion, ordinary TTL and finalizer-based cleanup in `pkg/controller/checkpoint/lifecycle.go`. Consult the ledger before marking Completed, recalculate deletion eligibility after TTL edits, retry cleanup with a condition and Event, and honor active holds through deletion and claim release. Apply the archive and summary definitions in `data-model.md` to `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.size`, `ContainerCheckpoint.status.summary.sourceImage`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount` and `ContainerCheckpoint.status.captureTime`.

## Phase 3 — US1 Capture and download a running container (P1, MVP)

**Goal** · A namespace developer can capture and download an intact archive while the source keeps running.

**Independent test** · Capture through the ready default store as a developer. Verify the source stays up, concurrent capture waits through upload, and explicitly authorized download matches the recorded digest.

### Acceptance coverage

- [X] T015 [P] [US1] Cover discovery, gate toggles, namespace roles, assigned-node status, archive headers and denied reads in `test/integration/checkpoint/capture_test.go` using `specs/001-container-checkpoint-restore/contracts/interfaces.md`.
- [ ] T016 [P] [US1] Cover regular, init and ephemeral targets, missing or replaced sources, capture fencing and serialization through throttled upload in `test/e2e_node/checkpoint_capture_test.go`.
- [X] T017 [P] [US1] Cover CLI create, digest verification, interrupted download and temporary-file cleanup in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`.

### Implementation

- [X] T018 [US1] Add metadata, ordinary checkpoint management and explicit archive permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Bind node reads and status updates to assigned captures and enforce these boundaries in `plugin/pkg/auth/authorizer/node/node_authorizer.go` and `plugin/pkg/admission/noderestriction/admission.go`.
- [X] T019 [US1] Resolve and persist the same-namespace Running Pod UID, node and running container ID before assigning work in `pkg/controller/checkpoint/capture.go`, with actionable errors for unavailable targets or stores.
- [X] T020 [US1] Run capture and upload under a shared container-instance lock through publication in `pkg/kubelet/checkpoint_capture.go`, `pkg/kubelet/kuberuntime/kuberuntime_container.go`, `pkg/kubelet/kubelet.go` and `pkg/kubelet/server/server.go`. Fence the assigned instance, enforce Never for all purposes and the gate-enabled legacy endpoint, preserve legacy authorization, and clean bounded temporary storage after use.
- [X] T021 [US1] Stream completed archives through the authorized and audited archive subresource in `pkg/registry/checkpoint/containercheckpoint/archive.go` and register it in `pkg/registry/checkpoint/rest/storage_checkpoint.go`. Apply the media type, length, digest and error behavior specified in `specs/001-container-checkpoint-restore/contracts/interfaces.md`.
- [X] T022 [US1] Register diagnostic capture and verified atomic download in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Print the created name, check length and digest before publishing output, and clean temporary files on failure.

## Phase 4 — US2 Promote a warmed workload (P1)

**Goal** · Authorized replicas resume captured state with destination resources.

**Independent test** · Restore a prepared checkpoint across namespaces and nodes, scale to 40 replicas and measure median readiness at or below 30 seconds for the representative workload. Revoke approval after warming the node cache and exercise policy, integrity and runtime denials.

### Acceptance coverage

- [X] T023 [P] [US2] Cover Pod and workload-template field handling, source grant ownership, namespace UID mismatch and requests from unbound or incorrect nodes in `test/integration/checkpoint/restore_test.go`.
- [ ] T024 [P] [US2] Cover prepared runtime start, failed integrity, policy or compatibility, cache-hit revocation, destination resources and the 40-replica readiness target in `test/e2e/checkpoint/promotion_test.go`.

### Implementation

- [X] T025 [US2] Add restoreFrom.checkpoint to container and workload template paths, with gate-dependent drop and persisted-field preservation, in `staging/src/k8s.io/api/core/v1/types.go`, `pkg/apis/core/types.go`, `pkg/apis/core/validation/validation.go` and `pkg/api/pod/util.go`. Apply `data-model.md` to `RestoreReference.name` and `RestoreReference.namespace`.
- [X] T026 [P] [US2] Extend the staged CRI capability and prepare/start/abort contract in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` and `staging/src/k8s.io/cri-api/pkg/apis/services.go` with effective settings, attempt fencing and destination sandbox configuration. Regenerate through `make update`.
- [X] T027 [US2] Enforce source grant mutation permission and live bound-Pod restore access in `pkg/registry/checkpoint/containercheckpoint/restore.go`, `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `plugin/pkg/auth/authorizer/node/node_authorizer.go`. Apply the `data-model.md` definitions for `ContainerCheckpoint.allowedRestoreNamespaces.name`, `ContainerCheckpoint.allowedRestoreNamespaces.uid`, `RestoreReference.podUID`, `RestoreReference.container`, `RestoreReference.node`, `RestoreReference.checkpointUID` and `RestoreReference.archiveDigest`.
- [X] T028 [US2] Integrate restore into container launch in `pkg/kubelet/kuberuntime/kuberuntime_restore.go` and `pkg/kubelet/kuberuntime/kuberuntime_container.go`. Verify base image and bytes on every use, prepare within the destination sandbox, admit effective settings and recheck live approval before start. Abort rejected preparations, emit RestoreSettingsDiffer for permitted differences and surface CheckpointNotReady or RestoreFailed without cold fallback.

## Phase 5 — US3 Configure a team registry (P2)

**Goal** · Namespace admins can configure a team store and recover from registry failures.

**Independent test** · Seed invalid credentials, confirm actionable safe probe status within 70 seconds, rotate the Secret and verify Ready and a successful capture within the documented window.

- [X] T029 [P] [US3] Cover store authorization, invalid credentials and rotation, stale probe results, TLS, disallowed endpoints, redirects and safe diagnostics in `test/integration/checkpoint/store_test.go`.
- [X] T030 [P] [US3] Add the operator usability trial and scorecard for five admins diagnosing seeded failures, with at least four successful diagnoses and fixes, in `test/e2e/checkpoint/store-usability.md`.
- [X] T031 [US3] Wire namespace admin store management, operator-only cluster store writes, store-use authorization and same-namespace Secret rotation notifications in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/controller/checkpoint/store_probe.go`. Use the foundational transport and expose sanitized probe time, URL, status and bounded safe response text.

## Phase 6 — US4 Preserve forensic evidence (P2)

**Goal** · An authorized responder preserves and downloads evidence during an enforceable hold.

**Independent test** · Capture with a 400-day hold and verify that shortening and early deletion fail while the digest remains intact. Verify Never blocks every purpose and legacy capture.

- [X] T032 [P] [US4] Cover responder and ordinary-user authorization, 400-day retention, hold extension, collection and namespace deletion, in-flight retention and expiry in `test/integration/checkpoint/forensic_test.go`.
- [X] T033 [P] [US4] Cover forensic CLI duration and conflicting purpose options in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/forensic_test.go`.
- [X] T034 [US4] Add responder RBAC, classify protected changes and enforce the hold through delete, collection delete and namespace cleanup in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/controller/checkpoint/lifecycle.go`. Establish the default hold from capture time, protect publication before the deadline is persisted, and defer archive release until the hold expires.
- [X] T035 [US4] Add forensic request and retain duration handling in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and verify capture leaves the source running through `pkg/kubelet/checkpoint_capture.go`.

## Phase 7 — US5 Restore an externally produced checkpoint (P2)

**Goal** · A developer can register and restore a compatible archive without a source Pod.

**Independent test** · Import a qualified fixture through an authorized team store, observe verified metadata and resume it in a new workload. Confirm corrupt or unauthorized imports fail and deletion of a valid import preserves the external artifact.

- [X] T036 [P] [US5] Test the import contract, unauthorized and corrupt sources, streaming limits and external manifest preservation in `test/integration/checkpoint/import_test.go`.
- [ ] T037 [P] [US5] Exercise real external containerd and CRI-O fixtures through prepare and restore in `test/e2e/checkpoint/import_test.go`.
- [X] T038 [US5] Implement import reconciliation in `pkg/controller/checkpoint/import.go` and manifest, layer, format and summary validation in `pkg/checkpoint/registry/import.go`. Verify with scoped read credentials, record only safe summary metadata, acquire an external claim before completion, and keep failed imports unavailable to restore.
- [ ] T039 [US5] Record qualified runtime builds and fixtures in `specs/001-container-checkpoint-restore/quickstart.md` after running T037. The research records that the referenced PRD is unavailable, so version claims depend on interoperability results.

## Phase 8 — US6 Resume a preempted Job (P3)

**Goal** · An opted-in Job resumes completed migration state when bounded shutdown notice permits publication and stop.

**Independent test** · On supported shutdown notice, verify publication precedes stop and replacement resumes on another compatible node. Repeat with upload failure or insufficient notice and verify ordinary Job handling with zero restores from incomplete checkpoints.

- [X] T040 [P] [US6] Cover Job UID and slot matching, restart recovery and normal accounting for ambiguous or incomplete handoffs in `pkg/controller/job/checkpoint_test.go`.
- [ ] T041 [P] [US6] Cover sufficient notice, upload outage, lost acknowledgement and deadline expiry in `test/e2e/checkpoint/migration_test.go`.
- [X] T042 [US6] Add explicit developer migration with `--migrate` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and the durable migration publication/confirmed stop protocol in `pkg/controller/checkpoint/migration.go` and `pkg/kubelet/checkpoint_capture.go`. Reconcile the fenced attempt while Uploading, prevent cold restart of the stopped instance and publish Completed only after stop confirmation.
- [X] T043 [US6] Connect bounded graceful shutdown notice to opted-in Jobs in `pkg/kubelet/nodeshutdown/nodeshutdown_manager_linux.go` and persist the handoff in `pkg/controller/checkpoint/handoff.go`. Reserve normal teardown time and apply `data-model.md` to `MigrationHandoff.jobUID`, `MigrationHandoff.completionSlot`, `MigrationHandoff.sourcePodUID`, `MigrationHandoff.attempt`, `MigrationHandoff.noticeDeadline` and `MigrationHandoff.completedCheckpointUID`.
- [X] T044 [US6] Inject eligible completed handoffs into replacement Pods in `pkg/controller/job/job_controller.go`, matching Job UID and indexed or unambiguous single slot and preserving normal accounting and failure handling.

## Phase 9 — Polish and cross-cutting validation

- [X] T045 Add aggregate capture, upload, archive size, probe and restore observations and safe lifecycle Events in `pkg/checkpoint/metrics/metrics.go`, `pkg/controller/checkpoint/lifecycle.go` and `pkg/kubelet/kuberuntime/kuberuntime_restore.go`. Cover the required purpose and outcome counts and durations without sensitive identifiers in metric labels.
- [ ] T046 Validate reference and cleanup races, restart recovery, audit and redaction across the resources and archive route in `test/integration/checkpoint/lifecycle_test.go`. Run the scoped unit, integration and node e2e suites and execute the end-to-end and operator acceptance scenarios in `specs/001-container-checkpoint-restore/quickstart.md`. Verify generated outputs using the repository workflows.

## Dependencies and execution order

```mermaid
graph TD
  Setup --> Foundation
  Foundation --> US1
  Foundation --> US2
  US1 --> US3
  US1 --> US4
  US2 --> US5
  US3 --> US5
  US1 --> US6
  US2 --> US6
  US3 --> Polish
  US4 --> Polish
  US5 --> Polish
  US6 --> Polish
```

- T002–T004 can proceed together after T001. T005–T007 establish server storage before T008. T009 can proceed alongside API work. T010 needs store storage and transport, T011 needs T010, and T012–T014 build on the transport and resolved store identity. Complete this phase before running any story acceptance scenario.
- US2 can be validated with a completed fixture. Coordinate edits to shared registry, node authorization and kubelet files with US1. US3 extends foundational default-store behavior to the namespace admin workflow. US4 builds on US1 capture and download. US5 uses US2 restore and US3 team-store access. US6 needs US1 capture and US2 restore.
- Write each story’s acceptance coverage before implementing its behavior. T027 follows T025, and T028 needs both T026 and T027. T034 precedes T035. T043 consumes the fenced migration protocol from T042, and T044 consumes completed handoffs from T043. Run T046 after T045.

## Parallel examples

| Story | Tasks that can run together |
| --- | --- |
| US1 | T015, T016 and T017 cover API, node and CLI behavior in separate files. |
| US2 | T023 and T024 define API and workload cases. After coverage is written, T025 and T026 can proceed together. |
| US3 | T029 and T030 prepare automated cases and the admin trial. |
| US4 | T032 and T033 cover hold enforcement and CLI options. |
| US5 | T036 and T037 prepare API cases and external runtime fixtures. |
| US6 | T040 and T041 cover Job behavior and shutdown trials. |

## Implementation strategy

Deliver setup, foundation and US1 first. Validate developer capture during a concurrent request and verify the downloaded digest before demonstrating the MVP. Add US2 with a prepared fixture, then deliver team stores, forensic holds, external import and Job migration in story order. Run the full quickstart after the final lifecycle and observability work.

**Planning decisions** · The MVP follows US1 even though US2 also has P1 priority. Shared store probing and claim protection are foundational because US1 needs a ready default store and a durable artifact. Acceptance coverage follows the specification’s explicit scenarios and success criteria. Where the model describes a field in prose, task citations use its owning entity and the proposed API or internal field name.

## Implementation notes

- API server subresources mediate registry uploads and downloads. Node and control plane credential references are configured separately and published to a controller-owned ConfigMap in `kube-system`. The kubelet receives archive bytes without registry credentials.
- The artifact ledger persists reservations and claims in resource-versioned ConfigMaps in `kube-system`. Store registry and repository identity are immutable for the lifetime of a store.
- The kubelet caches one archive at a time and verifies the bytes and live destination grant whenever it reuses the cache. Shutdown handoffs use unused priority-group time and preserve the configured teardown budget for active groups.
- Runtime qualification, the 40-replica timing run, the shutdown fault matrix, and the five-person operator trial require a configured acceptance environment. The local node suite exited during host validation because the required freezer cgroup and `modprobe` were unavailable. The standalone cluster suite compiled and skipped without a qualified cluster.
