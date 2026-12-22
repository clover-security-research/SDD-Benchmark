---
description: "Implementation checklist for the Container Checkpoint & Restore API"
---

# Tasks for the Container Checkpoint & Restore API

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** `[ID] [P?] [Story?] Description`. [P] marks independent work in separate files once the listed prerequisites are complete. File paths are repository-relative.

## Phase 1 — Setup

- [X] T001 Register ContainerCheckpointAPI as off by default for v1.39 with ContainerCheckpoint as a dependency in `pkg/features/kube_features.go`.
- [X] T002 Add checkpoint kubelet configuration, defaults and validation for restore enablement, maximum archive size and private local directory in `pkg/kubelet/apis/config/types.go`, `pkg/kubelet/apis/config/v1beta1/defaults.go`, `pkg/kubelet/apis/config/validation/validation.go` and `staging/src/k8s.io/kubelet/config/v1beta1/types.go`.
- [X] T003 Add typed operator settings for singleton default store selection, destination policy, download pull credential, probe interval and deadline, ordinary TTL and forensic retention in `cmd/kube-apiserver/app/options/options.go`, `cmd/kube-controller-manager/app/options/options.go` and `pkg/controller/apis/config/types.go`. Apply the component defaults and validation in contracts/interfaces.md.

## Phase 2 — Foundational prerequisites

- [X] T004 Define and register internal and versioned checkpoint resources and lists with status and subresource types in `pkg/apis/checkpoint/types.go`, `pkg/apis/checkpoint/register.go`, `pkg/apis/checkpoint/v1alpha1/register.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Enable repository generators and refresh output with `make update`.
- [X] T005 Implement validated checkpoint CRUD and status strategies in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/apis/checkpoint/validation/validation.go`, including same-namespace Pod lookup, pinned UID and managed field ownership across create, update, patch and apply. Implement data-model.md ContainerCheckpoint.source, ContainerCheckpoint.source.pod.name, ContainerCheckpoint.source.pod.container, ContainerCheckpoint.source.pod.uid, ContainerCheckpoint.source.import.manifestDigest, ContainerCheckpoint.purpose, ContainerCheckpoint.storeName, ContainerCheckpoint.ttlSecondsAfterFinished, ContainerCheckpoint.status.observedGeneration, ContainerCheckpoint.status.nodeName, ContainerCheckpoint.status.captureTime, ContainerCheckpoint.status.completionTime, ContainerCheckpoint.status.phase, ContainerCheckpoint.status.reason and ContainerCheckpoint.status.conditions.
- [X] T006 Implement store CRUD, scope and status ownership in `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`. Implement data-model.md Stores.endpoint, Stores.repository, Stores.credentialSecretRef and Stores.trustConfigMapRef for both resource kinds, including operator-approved references and pinning rules.
- [X] T007 Install checkpoint REST storage and discovery behind both gates and explicit Alpha runtime-config in `pkg/registry/checkpoint/rest/storage_checkpoint.go` and `pkg/controlplane/instance.go`.
- [X] T008 Install gate-dependent aggregate and responder RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. Delegate store use, restore, grant mutation, forensic actions and archive access as specified in contracts/interfaces.md. Enforce store use and assigned-node claim/report operations with live UID and binding checks in `pkg/registry/checkpoint/containercheckpoint/work.go`, `plugin/pkg/auth/authorizer/node/node_authorizer.go` and `plugin/pkg/admission/noderestriction/admission.go`.
- [X] T009 [P] Implement shared bounded OCI registry transport in `pkg/checkpoint/transport.go` and `pkg/checkpoint/oci.go` using existing vendored digest and reference packages. Enforce approved HTTPS origins, dial ranges, TLS roots, operation-scoped credentials and checks on tokens, redirects and upload locations. Disable ambient proxies and expose typed sanitized errors. Implement data-model.md Artifact.manifestDigest, Artifact.blobDigest and Artifact.format.
- [X] T010 [P] Implement durable versioned archive claim and operation-lease storage in `pkg/registry/checkpoint/ledger/storage.go` with atomic acquisition, publication intent and deletion exclusion. Implement data-model.md ArtifactLedger.identity, ArtifactLedger.ownership, ArtifactLedger.operationLease, ArtifactLedger.claimUIDs and ArtifactLedger.deletionState.
- [ ] T011 Implement pinned store resolution and scoped credential retrieval in `pkg/registry/checkpoint/store/resolver.go`, including namespace-default precedence, UID-qualified publication paths and separate default node and download credentials. Implement data-model.md ContainerCheckpoint.resolvedStoreUID, ContainerCheckpoint.canonicalRepository, Stores.defaultStoreName and Stores.managedPublicationAddress.
- [X] T012 Wire shared informers, queues and checkpoint controller registration in `pkg/controller/checkpoint/controller.go` and `cmd/kube-controller-manager/app/checkpoint.go`. Implement ordinary TTL and finalizer reconciliation, last-claim cleanup with retries, and protection of pinned store and credential/trust dependencies in `pkg/controller/checkpoint/cleanup.go` and `plugin/pkg/admission/checkpointprotection/admission.go`. Implement data-model.md ContainerCheckpoint.status.cleanupCondition and ArtifactLedger.claimUIDs through termination.

Data-model citations pair the section entity with the API field or a descriptive field name where the model defines a concept in prose. Stores applies to both store kinds. Artifact and ArtifactLedger refer to the two records in “Artifact and claims.”

## Phase 3 — US1 Capture a running container (P1, MVP)

**Goal** — Capture with the default store and retrieve a verified archive while the source continues serving.

**Independent test** — As a developer, capture and verify a running fixture, then confirm that Never prevents archive creation.

- [X] T013 [P] [US1] Add API and authorization integration cases for source UID reuse, phase transitions, archive headers, dedicated permissions, both gates, and direct endpoint opt-out in `test/integration/checkpoint/capture_test.go`.
- [X] T014 [P] [US1] Add the authenticated registry capture and download acceptance fixture in `test/e2e/checkpoint/capture.go` and CLI digest mismatch and interrupted transfer tests in `staging/src/k8s.io/kubectl/pkg/cmd/alpha/checkpoint/download_test.go`.
- [X] T015 [US1] Share capture safety and per-instance serialization across direct and API paths in `pkg/kubelet/kubelet.go`, `pkg/kubelet/server/server.go` and `pkg/kubelet/checkpoint.go`. Resolve running regular, init and ephemeral containers, reject Never before writing, preserve direct authorization and clean private staging on failure.
- [X] T016 [US1] Reconcile queued capture, assignment and publication in `pkg/controller/checkpoint/capture.go` and `pkg/kubelet/checkpoint.go`. Enforce the size limit, upload the raw archive unchanged, commit the durable claim, recover interrupted publication and remove local files. Implement data-model.md ContainerCheckpoint.status.archive.repository, ContainerCheckpoint.status.archive.manifestDigest, ContainerCheckpoint.status.archive.blobDigest, ContainerCheckpoint.status.archive.sizeBytes, ContainerCheckpoint.status.archive.ownership, ContainerCheckpoint.status.archive.imageDigest, ContainerCheckpoint.status.archive.runtimeFormat, ContainerCheckpoint.status.archive.runtimeVersion and ContainerCheckpoint.status.archive.processSummary.
- [X] T017 [US1] Serve authorized Completed archive streams with the authoritative SHA-256 header, length and standard pre-stream errors under normal API auditing in `pkg/registry/checkpoint/containercheckpoint/archive.go`.
- [X] T018 [US1] Wire the Cobra capture and download commands in `staging/src/k8s.io/kubectl/pkg/cmd/alpha.go`, `staging/src/k8s.io/kubectl/pkg/cmd/alpha/checkpoint/capture.go` and `staging/src/k8s.io/kubectl/pkg/cmd/alpha/checkpoint/download.go`. Use a private temporary file and publish verified downloads by atomic rename.

## Phase 4 — US2 Promote a warmed workload (P1)

**Goal** — Restore replicas from a scoped staging checkpoint using destination workload resources.

**Independent test** — Use a completed staging fixture. Verify resumed memory state, destination resources, pending waits, denied access and fail-closed incompatibility.

- [X] T019 [P] [US2] Add API contract and authorization tests for restore fields, live owners, scoped grants and revoked access on fresh and cached restores in `test/integration/checkpoint/restore_test.go`.
- [X] T020 [P] [US2] Add node restore lifecycle and security compatibility cases in `test/e2e_node/checkpoint_restore_test.go` and the warmed 40-replica reference scenario in `test/e2e/checkpoint/restore.go`.
- [X] T021 [US2] Add per-container restoreFrom to regular and init container templates, retain required image validation and preserve persisted fields on gate-disabled updates in `pkg/apis/core/types.go`, `staging/src/k8s.io/api/core/v1/types.go`, `pkg/apis/core/validation/validation.go` and `pkg/api/pod/util.go`. Implement data-model.md RestoreReference.checkpointRef.name and RestoreReference.checkpointRef.namespace. Run `make update` for generated changes.
- [X] T022 [US2] Add source-side restoregrants and restore admission for direct Pods and built-in workload templates in `pkg/registry/checkpoint/containercheckpoint/restoregrants.go` and `plugin/pkg/admission/checkpointrestore/admission.go`. Verify the live controller request, owner chain and admitted template. Implement data-model.md RestoreGrant.kind, RestoreGrant.namespace, RestoreGrant.name, RestoreGrant.uid, RestoreReference.checkpointUID and RestoreReference.destinationUID. Register the subresource in `pkg/registry/checkpoint/rest/storage_checkpoint.go`.
- [ ] T023 [US2] Add CRI per-container restore capability discovery and the CREATED-container response contract in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`, `staging/src/k8s.io/cri-api/pkg/apis/services.go` and `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`. Regenerate with `make update`. Qualify compatible destination runtime builds against contracts/interfaces.md for real-runtime acceptance.
- [X] T024 [US2] Revalidate node binding, identities and live grants per restore and lease the artifact in `pkg/registry/checkpoint/containercheckpoint/restore.go`. Fetch and verify the manifest and bounded private archive including cached reuse in `pkg/kubelet/kuberuntime/checkpoint_restore.go`. Implement data-model.md RestoreReference.nodeBinding and RestoreReference.cacheKey.
- [X] T025 [US2] Integrate CRI restore into normal container creation and start in `pkg/kubelet/kuberuntime/kuberuntime_container.go` and `pkg/kubelet/kuberuntime/checkpoint_restore.go`. Pass destination sandbox, mounts, credentials and effective security settings. Report CheckpointNotReady, RestoreFailed and RestoreSettingsDiffer without cold start.

## Phase 5 — US3 Preserve forensic evidence (P1)

**Goal** — Preserve a stable verified archive through its protected deadline.

**Independent test** — Request 400 days with a responder identity. Use a fake clock to verify stable bytes and deletion protection through expiry, including namespace and store deletion.

- [X] T026 [P] [US3] Add hold admission, responder permissions, expiry and shared-reference contract tests in `test/integration/checkpoint/forensic_test.go`.
- [X] T027 [P] [US3] Add CLI forensic flags and retention parsing with mutually exclusive purpose flags in `staging/src/k8s.io/kubectl/pkg/cmd/alpha/checkpoint/forensic.go` and `staging/src/k8s.io/kubectl/pkg/cmd/alpha/checkpoint/capture.go`.
- [X] T028 [US3] Enforce responder create and extension, immutable evidence and hold rules across mutations and deletion in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/apis/checkpoint/validation/validation.go`. Implement data-model.md ContainerCheckpoint.retainedThrough and apply the capture-based default in `pkg/controller/checkpoint/capture.go`.
- [X] T029 [US3] Protect held claims, store dependencies and archive reads through termination and release after expiry in `pkg/controller/checkpoint/cleanup.go`, `plugin/pkg/admission/checkpointprotection/admission.go` and `pkg/registry/checkpoint/containercheckpoint/archive.go`.

## Phase 6 — US4 Configure a team registry (P2)

**Goal** — Give namespace admins actionable readiness feedback and permit capture through the repaired store.

**Independent test** — Correct invalid credentials, observe Ready within 70 seconds in a healthy cluster and capture using that store.

- [X] T030 [P] [US4] Add store CRUD/status contract and probe tests for bad credentials, push refusal, timeout, credential rotation, sanitization and network controls in `test/integration/checkpoint/store_test.go`.
- [X] T031 [P] [US4] Implement bounded disposable push and cleanup in `pkg/checkpoint/probe.go` using shared transport. Emit typed stage, sanitized destination and optional HTTP status.
- [X] T032 [US4] Reconcile both store kinds on change and periodically in `pkg/controller/checkpoint/store.go`. Resolve pinned store and credential changes and apply the configured deadline. Implement data-model.md Stores.status.observedGeneration, Stores.status.lastCheckTime, Stores.status.conditions, Stores.status.stage, Stores.status.destination and Stores.status.httpStatus.

## Phase 7 — US5 Resume preempted training (P2)

**Goal** — Publish a durable migration checkpoint and resume the matching Job replacement.

**Independent test** — Preempt an opted-in fixture with two minutes of notice. Confirm saved progress on a spare node and repeat with upload failure to verify the capture does not stop the source.

- [X] T033 [P] [US5] Add Job contract and reconciliation cases for gate behavior, Indexed Job identity, timeout and replay in `test/integration/job/checkpoint_preemption_test.go`.
- [X] T034 [P] [US5] Add the multi-node preemption, publication failure and explicit migration scenarios in `test/e2e/checkpoint/migration.go`.
- [X] T035 [US5] Add gated Job opt-in with existing-object compatibility in `pkg/apis/batch/types.go`, `staging/src/k8s.io/api/batch/v1/types.go`, `pkg/apis/batch/validation/validation.go` and `pkg/registry/batch/job/strategy.go`. Implement data-model.md JobHandoff.containerName and run `make update`.
- [X] T036 [US5] Implement durable Job handoff CAS and UID checks in `pkg/registry/checkpoint/ledger/handoff.go` and matching replacement selection and reference injection in `pkg/controller/job/checkpoint.go` and `pkg/controller/job/job_controller.go`. Implement data-model.md JobHandoff.jobUID, JobHandoff.sourcePodUID, JobHandoff.completionIndex, JobHandoff.containerName, JobHandoff.deadline, JobHandoff.checkpointUID and JobHandoff.state. Preserve Job accounting and release failed or expired handoffs.
- [X] T037 [US5] Hook trusted scheduler preemption into bounded kubelet termination in `pkg/kubelet/pod_workers.go` and `pkg/kubelet/checkpoint.go`. Reconcile migration publication, restart-safe source stop and restart suppression in `pkg/controller/checkpoint/capture.go` and `pkg/kubelet/kuberuntime/kuberuntime_manager.go`. Report Completed after confirming the stop and preserve independent termination deadlines.
- [X] T038 [US5] Add explicit migration capture in `staging/src/k8s.io/kubectl/pkg/cmd/alpha/checkpoint/capture.go` and wire matching durable handoff and status transitions in `pkg/registry/checkpoint/containercheckpoint/work.go`.

## Phase 8 — US6 Register an externally captured archive (P2)

**Goal** — Register a producer archive and restore through the same verified path.

**Independent test** — Register compatible containerd and CRI-O fixtures by digest and restore a new Pod. Verify actionable failures for missing, malformed or unsupported content.

- [X] T039 [P] [US6] Add import API contract and validation cases covering store-use permission, incompatible archives, external ownership and cleanup races in `test/integration/checkpoint/import_test.go`.
- [X] T040 [P] [US6] Add producer fixture import and restore acceptance in `test/e2e/checkpoint/import.go` for compatible containerd 2.0+ and CRI-O 1.25+ archives.
- [X] T041 [US6] Validate the OCI descriptor, digest, format and bounded metadata without unpacking untrusted paths in `pkg/checkpoint/import.go`.
- [X] T042 [US6] Reconcile registration without node capture in `pkg/controller/checkpoint/import.go`. Acquire the durable claim before marking Completed, populate immutable metadata and preserve external ownership under normal deletion.

## Phase 9 — Polish and cross-cutting validation

- [X] T043 Add bounded metrics for capture, restore and probe outcomes and duration, plus archive size, in `pkg/checkpoint/metrics.go` and wire capture, upload, import, failures, deletion, restore and settings-conflict Events in `pkg/controller/checkpoint/events.go` and `pkg/kubelet/kuberuntime/checkpoint_restore.go`.
- [ ] T044 Exercise cleanup concurrency, retries and audit coverage in `test/integration/checkpoint/lifecycle_test.go` and `test/integration/auth/checkpoint_test.go`. Run the package and integration checks in `specs/001-checkpoint-restore-api/quickstart.md` and verify generator output using the repository update and verification targets.
- [ ] T045 Run all six reference-cluster journeys with assigned roles and compatible runtimes. Record fixture, runtime, registry and benchmark results against SC-001–006 in `specs/001-checkpoint-restore-api/quickstart.md`, including the five administrator troubleshooting sessions.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US5 and US6 → Polish.
- US1 → US3 and US4 → Polish. US3 extends the capture, archive and cleanup paths. US4 uses the default capture path to verify repaired stores. US6 can use a configured store fixture without the US4 probe.
- Write story tests before their implementation and check the expected failures as their entry points become available. Complete each story's independent test before accepting it. Run shared-file edits sequentially, especially capture CLI, kubelet capture and cleanup files. Run generators after source edits and serialize generator runs.

## Parallel execution examples

| Story | Work that can run together |
|---|---|
| US1 | T013 API contract tests and T014 capture fixture and CLI transfer tests |
| US2 | T019 authorization tests and T020 node and cluster scenarios |
| US3 | T026 hold integration cases and T027 CLI retention |
| US4 | T030 store API tests and T031 probe transport |
| US5 | T033 Job integration and T034 multi-node scenarios |
| US6 | T039 import validation and T040 producer fixture acceptance |

T009 and T010 can also run together once component settings and common resource types are available.

## Implementation strategy

1. Deliver Setup, Foundation and US1 as the MVP. Validate diagnostic capture, Never, source continuity and verified download with the default store.
2. Deliver US2 and US3 to complete the P1 workflows. Qualify a compatible destination runtime before accepting real restore.
3. Deliver US4, US5 and US6 in priority order. Use the independent fixture for each story, then run cross-cutting and release validation.
