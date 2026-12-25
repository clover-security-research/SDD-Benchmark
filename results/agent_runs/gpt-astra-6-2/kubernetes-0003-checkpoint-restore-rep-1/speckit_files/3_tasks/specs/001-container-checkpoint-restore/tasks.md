---
description: "Implementation tasks for Container Checkpoint and Restore"
---

# Tasks: Container Checkpoint and Restore

**Input** — [Specification](spec.md), [plan](plan.md), [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md). Paths below are relative to the repository root. New source paths identify files to create. Write each story's acceptance tests first and confirm the missing behavior before implementing it.

## Phase 1 — Setup

- [ ] T001 Establish the gated build baseline in `pkg/features/kube_features.go` and its versioned specifications. Register ContainerCheckpointAPI as disabled alpha in 1.39 with the ContainerCheckpoint dependency. Verify existing kubelet checkpoint tests pass with the new gate off.

## Phase 2 — Foundation

- [ ] T002 Define versioned types and registration in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and internal equivalents in `pkg/apis/checkpoint/types.go`. Implement defaulting, conversion and field validation from [data-model.md](data-model.md) for ContainerCheckpoint.spec.source, ContainerCheckpoint.spec.source.pod.name, ContainerCheckpoint.spec.source.pod.containerName, ContainerCheckpoint.spec.source.import.reference, ContainerCheckpoint.spec.storeRef, ContainerCheckpoint.purpose, ContainerCheckpoint.ttlSecondsAfterCompletion and ContainerCheckpoint.forensic retention duration. Distinguish absent values from explicit zero.
- [ ] T003 Define store configuration, scopes, reserved default identity and status in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and `pkg/apis/checkpoint/validation/validation.go` per [data-model.md](data-model.md) for both CheckpointStore and ClusterCheckpointStore fields spec.endpoint, spec.repository, spec.credential reference, spec.caBundle and status.{Ready,reason,message,lastProbeTime}. Validate the default designation atomically through the reserved object name.
- [ ] T004 Wire configurable size limit, directory, checkpointRestore.enabled, probe interval, TTL, hold and operator registry identities/trust into the responsible components, starting at `pkg/kubelet/apis/config/types.go`, `pkg/controller/apis/config/types.go` and `cmd/kube-apiserver/app/options/options.go`. Include external versions, conversion, validation, flags and contract defaults.
- [ ] T005 Register group installation, generation inputs, CRUD/list/watch storage and distinct status strategies in `pkg/registry/checkpoint/rest/storage_checkpoint.go` and `pkg/controlplane/instance.go`. Enforce scopes, immutability, finalizer ownership and responsible status writers across create, update, patch and apply. Allow label and ordinary TTL edits. Gate discovery, storage and workers. Run `make update` for staged protobuf, schemas, conversions, clients, apply configurations, listers and informers.
- [ ] T006 Implement shared bounded OCI manifest/layer streaming and inspection in `pkg/checkpoint/registry/transfer.go`. Apply [data-model.md](data-model.md) to Archive.reference, Archive.digest, Archive.sizeBytes, Archive.summary and Archive.inspected effective settings. Verify actual bytes, descriptors, media type, count, safe paths and bounded metadata before publication. Keep manifest and layer identities distinct.
- [ ] T007 Implement repository resolution and credential scoping in `pkg/checkpoint/registry/transport.go` using existing credential providers. Resolve namespace Secret type/locality, default node provider, API pull and controller identities independently. Enforce HTTPS, configured roots, authorized DNS destinations, redirect and bearer realm policy on every hop. Pin the resolved store configuration for cleanup.
- [ ] T008 Implement durable claims, transfer intents and retry-safe cleanup in `pkg/controller/checkpoint/ownership.go` per [data-model.md](data-model.md), Archive ownership record.key, claiming checkpoint UIDs, retention and deleting state. Use resource-version CAS to fence concurrent acquisition and last-owner deletion, protect required stores/credentials, reconcile abandoned intents and treat absent manifests as deleted.
- [ ] T009 Wire controller queues, informers and scoped service accounts in `cmd/kube-controller-manager/app/checkpoint.go`; implement node graph edges, assignment-filtered reads/watches and revocation in `plugin/pkg/auth/authorizer/node/graph.go`, with node-bound field/transition checks in `plugin/pkg/admission/noderestriction/admission.go`. Broker repository access only for assigned captures and bound restore references.

## Phase 3 — US1 · Preserve a running container (P1)

**Independent test** — An editor captures a known in-memory value, downloads a digest-matching archive and queries the original process again without node privileges.

- [ ] T010 [P] [US1] Add real API/RBAC and audit contract tests in `test/integration/checkpoint/capture_test.go` for CRUD/status separation, view/edit/admin scope, archive streaming, denied reads and unrelated nodes.
- [ ] T011 [P] [US1] Add diagnostic capture, competing requests, container restart and transfer-failure cases in `test/e2e_node/checkpoint_capture_test.go`; assert byte integrity, source continuity and temporary-file cleanup.
- [ ] T012 [P] [US1] Specify CLI output, disconnect, size/digest mismatch, retry from zero and existing-file preservation in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`.
- [ ] T013 [US1] Reconcile Pending requests in `pkg/controller/checkpoint/assignment.go` per [data-model.md](data-model.md), Assignment and progress.status.{source Pod UID,runtime container ID,nodeName,resolved store UID/repository,phase,conditions,capturedAt,completionTime}. Resolve running ordinary/init/ephemeral instances once; order competitors by creation time then UID, retain ownership through upload and recheck waiting requests on release.
- [ ] T014 [US1] Implement the assigned kubelet worker in `pkg/kubelet/checkpoint_worker.go` and runtime adapter in `pkg/kubelet/kuberuntime/kuberuntime_container.go`. Pin and lock the live instance, fail closed on Never before CRI or file creation, capture into a private UID directory, persist transfer intent, upload unchanged bytes and commit the manifest before Completed. Publish phase/condition, summary and timestamps, release ownership on failure and clean up on restart. Preserve the legacy endpoint.
- [ ] T015 [US1] Implement ordinary completion-based TTL and manual deletion in `pkg/controller/checkpoint/lifecycle.go`. Install cleanup protection before transfer, reconcile claims through registry outages and clear the finalizer only after successful cleanup.
- [ ] T016 [US1] Add authorized, disconnect-cancellable archive GET for Completed checkpoints in `pkg/registry/checkpoint/containercheckpoint/archive.go` and view/edit/admin aggregation in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Stream the immutable reference with contracted media type and metadata-only audit for CRUD and archive reads.
- [ ] T017 [US1] Register checkpoint and download commands in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. Use namespaced API calls, standard printers and a private sibling temp file. Verify size and digest, close and atomically replace output only on success.

## Phase 4 — US2 · Keep sensitive workloads out of captures (P1)

**Independent test** — All purposes and requester identities receive PolicyNever. The proxy keeps running and both archive inventories stay unchanged.

- [ ] T018 [P] [US2] Exercise the purpose/requester matrix and zero local/remote writes in `test/e2e_node/checkpoint_policy_test.go` with a protected running Pod.
- [ ] T019 [P] [US2] Test annotation changes after assignment and while queued in `pkg/controller/checkpoint/assignment_test.go` with a failed predecessor and multiple waiters.
- [ ] T020 [US2] Enforce live policy at assignment, dequeue and immediately before capture in `pkg/controller/checkpoint/assignment.go` and `pkg/kubelet/checkpoint_worker.go`. Share the decision across all purposes and identities; publish Failed/PolicyNever and release ownership without staging data.

## Phase 5 — US3 · Preserve forensic evidence (P1)

**Independent test** — A bound responder captures evidence for 400 days. Bytes remain retrievable through attempted shortening and pending deletion, then disappear after expiry.

- [ ] T021 [P] [US3] Add fake-clock hold, extension, no-evidence failure and registry outage/recovery tests in `pkg/controller/checkpoint/retention_test.go`.
- [ ] T022 [P] [US3] Cover responder binding, ordinary update versus extension authorization, patch/apply/finalizer bypass attempts and held downloads in `test/integration/checkpoint/forensic_test.go`.
- [ ] T023 [US3] Install cleanup and forensic finalizers at admission and implement extend-only authorization in `pkg/registry/checkpoint/containercheckpoint/strategy.go`. Add the contracted checkpoint-responder ClusterRole and distinct extension permission in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T024 [US3] Reconcile [data-model.md](data-model.md) Forensic hold.retainUntil and Forensic hold.finalizers in `pkg/controller/checkpoint/retention.go`. Protect evidence before capture time is known, compute expiry from capture, keep held bytes readable through pending deletion, release on expiry and safely resolve proven empty failed captures.
- [ ] T025 [US3] Implement --forensic and --retain in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, including 24-hour days, invalid combinations and default duration.

## Phase 6 — US4 · Promote a warmed service (P2)

**Independent test** — Restore a staging process into 40 production replicas, compare cache values and destination resources, count fetches per node and measure median readiness against the quickstart target. Repeat with a StatefulSet.

- [ ] T026 [P] [US4] Test cross-namespace Pod-create authority, effective destination policy/webhooks, denial and late readiness in `test/integration/checkpoint/restore_test.go` for direct and controller-created Pods.
- [ ] T027 [P] [US4] Test runtime acknowledgment, incompatible image/runtime/mount, denied settings, cache pinning and absence of cold starts in `test/e2e_node/checkpoint_restore_test.go`.
- [ ] T028 [P] [US4] Implement the warm Deployment/StatefulSet acceptance exercise in `test/e2e/apps/checkpoint_restore.go` with memory, destination environment/volume/token and timing assertions or measurements per quickstart.
- [ ] T029 [US4] Add and validate the Pod field in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go` per [data-model.md](data-model.md), Container.restoreFrom.checkpoint.name, Container.restoreFrom.checkpoint.namespace and Container.image. Default namespace at resolution, support workload templates, drop gated fields on new submissions and preserve stored values on updates.
- [ ] T030 [US4] Extend `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` and `staging/src/k8s.io/cri-client/pkg/remote_runtime.go` with explicit restore negotiation, typed verified input, destination overrides and distinct acknowledgment. Update runtime interfaces and fakes, then run `make update` for Pod and CRI changes.
- [ ] T031 [US4] Publish positive node/runtime capability from `pkg/kubelet/kubelet_node_status.go` and filter restore workloads in `pkg/scheduler/framework/plugins/noderesources/fit.go`. Enforce capability on direct binding in kubelet.
- [ ] T032 [US4] Implement effective-Pod admission and late-ready reevaluation in `plugin/pkg/admission/checkpoint/admission.go` and `pkg/controller/checkpoint/restore.go`. Use normal destination policy and admission identity, bind authorization to Pod UID, spec, container, checkpoint UID and digest, and deny unverifiable settings.
- [ ] T033 [US4] Implement verified single-flight fetch, atomic publication, active pins and bounded eviction in `pkg/kubelet/checkpoint_cache.go`. Integrate with `pkg/kubelet/kuberuntime/kuberuntime_container.go` to wait/requeue with CheckpointNotReady, compare inspected settings with authorization, resume with fresh destination resources and surface differences or failure. Require positive acknowledgment and prevent fallback to ordinary creation.

## Phase 7 — US5 · Resume a preempted Job (P2)

**Independent test** — During a two-minute notice the replacement on another node resumes the saved training step. A failed upload leaves the source running until ordinary preemption.

- [ ] T034 [P] [US5] Test bounded deadline, controller restart, parallel/indexed victims and single replacement adoption in `pkg/scheduler/framework/preemption/executor_test.go` and `pkg/controller/job/job_controller_test.go`.
- [ ] T035 [P] [US5] Implement the two-node success and upload-failure reclaim drill in `test/e2e/apps/checkpoint_migration.go`; also exercise explicit migration and verify commit-before-stop ordering.
- [ ] T036 [US5] Add --migrate and conflicting-flag validation in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. Implement durable upload-before-stop, conditional instance stop, restart suppression and crash recovery in `pkg/kubelet/checkpoint_worker.go`.
- [ ] T037 [US5] Publish a bounded notice for eligible victims in `pkg/scheduler/framework/preemption/executor.go` and enforce the deadline independently of retries. Persist [data-model.md](data-model.md) Migration handoff.Job UID, source Pod UID/container instance, target checkpoint UID, deadline, completion index and replacement claim.
- [ ] T038 [US5] Reconcile the Job migrate-container annotation and deterministic Migration request in `pkg/controller/job/job_controller.go`. Check owner/container, conditionally claim a verified completion, inject restoreFrom only into the matching replacement and recover interrupted creation without duplicates.

## Phase 8 — US6 · Diagnose a team registry (P2)

**Independent test** — A bad login yields AuthFailed with the failed step within one minute. Correcting the Secret restores Ready on the next successful probe.

- [ ] T039 [P] [US6] Cover TLS trust, discovery, token realm and redirect scoping, push denial, sanitization and combined timeout in `pkg/checkpoint/registry/probe_test.go` with TLS registry fixtures.
- [ ] T040 [P] [US6] Test creation, periodic status, corrected Secret and default probe repository in `pkg/controller/checkpoint/store_test.go` using a fake clock.
- [ ] T041 [US6] Implement discovery, bearer authentication and disposable push initiation/cancellation within one ten-second deadline in `pkg/checkpoint/registry/probe.go`. Map failures to all five contracted reasons; sanitize URL, HTTP status and allowlisted response details to the 1 KiB bound.
- [ ] T042 [US6] Schedule initial and periodic probes for both store scopes in `pkg/controller/checkpoint/store.go`, reload credentials, use the default store's dedicated probe repository and publish Ready, reason, message and lastProbeTime.

## Phase 9 — US7 · Import a CI checkpoint (P2)

**Independent test** — Register two references to an external archive, restore its saved value without a source Pod, delete either reference and verify only last-owner cleanup removes the manifest.

- [ ] T043 [P] [US7] Cover invalid structure, moving tags, digest mismatch, size limits, restart and claim/deletion races in `pkg/controller/checkpoint/import_test.go`; verify rejected external content survives.
- [ ] T044 [P] [US7] Exercise CI import, restore and two-owner cleanup in `test/e2e/apps/checkpoint_import.go` per quickstart, including byte-identical retrieval after the first deletion.
- [ ] T045 [US7] Implement import reconciliation in `pkg/controller/checkpoint/import.go`. Resolve to immutable manifest, acquire ownership, stream and inspect the actual layer against the contracted limits and compatibility rules irrespective of origin, publish Completed/archive/summary only after validation, or Failed with reason and safely release the uncommitted claim.

## Phase 10 — Polish and cross-cutting verification

- [ ] T046 Instrument the capture, restore and probe paths using component-base in `pkg/kubelet/metrics/metrics.go` and `pkg/controller/checkpoint/metrics.go`. Implement all six metric families and bounded labels from `specs/001-container-checkpoint-restore/contracts/interfaces.md`, counting terminal outcomes once. Emit the contracted checkpoint and Pod Events at their transitions, including import and archive deletion.
- [ ] T047 Verify disabled discovery/workers, skew, field preservation, direct-bound incapable nodes, legacy nodes/checkpoint, audit metadata and telemetry in `test/integration/checkpoint/skew_test.go` and the node suites. Exercise draining transfers and finishing retention/GC before disabling the API.
- [ ] T048 Run focused package, integration, Linux node and cluster suites plus `make verify` following `specs/001-container-checkpoint-restore/quickstart.md`. Use a compatible external runtime on two nodes. Record warm/cold median readiness, fetch counts and reclaim timing against SC-001 through SC-006.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3, US4 and US6 can each build on US1. US5 needs US2 policy enforcement and US4 restore. US7 needs US4 for its end-to-end acceptance exercise. US6 diagnostics are independently verifiable with the foundation's configured registry. Run polish after the seven story checkpoints. Serialize edits to shared CLI, worker and registry files.

| Story | Parallel work once prerequisites are ready |
| --- | --- |
| US1 | T010, T011 and T012 cover independent API, node and CLI surfaces. |
| US2 | T018 and T019 cover node behavior and queue races. |
| US3 | T021 and T022 cover controller time and API authorization. |
| US4 | T026, T027 and T028 cover admission, runtime and rollout. |
| US5 | T034 and T035 cover controller recovery and the live reclaim drill. |
| US6 | T039 and T040 cover wire behavior and scheduling. |
| US7 | T043 and T044 cover registration and consumer lifecycle. |

## Implementation strategy

Use US1 on a disposable gated cluster as the first diagnostic capture/download MVP. Validate US2 and US3 before enabling sensitive namespaces or offering forensic retention. Deliver US4 before the migration and import restore exercises. Validate each story against its independent test and finish with the gate-off and rollback matrix.
