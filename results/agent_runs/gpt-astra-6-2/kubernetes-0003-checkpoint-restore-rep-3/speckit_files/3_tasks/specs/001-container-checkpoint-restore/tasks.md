---
description: "Implementation tasks for the Container Checkpoint and Restore Alpha"
---

# Tasks: Container Checkpoint and Restore

Use [spec.md](spec.md) for acceptance, [plan.md](plan.md) and [research.md](research.md) for design decisions, [data-model.md](data-model.md) for field constraints, and [contracts/interfaces.md](contracts/interfaces.md) for observable behavior. Paths below are relative to the repository root. Each [P] identifies work that can run alongside the indicated peer once its prerequisites are complete.

## Phase 1 — Setup

- [ ] T001 Establish the internal and staged API package scaffolding and generator annotations in `pkg/apis/checkpoint/doc.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go`. Use Kubernetes boilerplate for every new Go file and the existing staging dependency direction.

## Phase 2 — Foundation

- [ ] T002 [P] Register the disabled Alpha ContainerCheckpointAPI gate and its ContainerCheckpoint dependency in `pkg/features/kube_features.go`. Wire component defaults, flags, validation and conversions from `pkg/controller/apis/config/types.go` and `pkg/kubelet/apis/config/types.go` through their versioned config and command options. Cover probe interval, TTL, hold, consistent transfer limit, restore switch, trust and scoped operator credentials per the contract.
- [ ] T003 [P] Define and register internal and external resources, lists and status in `pkg/apis/checkpoint/types.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Implement the field definitions in data-model.md for ContainerCheckpoint.metadata, ContainerCheckpoint.spec.source, ContainerCheckpoint.spec.source.pod.name, ContainerCheckpoint.spec.source.pod.containerName, ContainerCheckpoint.spec.source.import.storeRef, ContainerCheckpoint.spec.source.import.artifactRef, ContainerCheckpoint.spec.storeRef, ContainerCheckpoint.purpose, ContainerCheckpoint.ttlAfterCompletion and ContainerCheckpoint.forensic retention duration. Include the binding, store and status types used below.
- [ ] T004 Implement defaulting and union, scope, lifetime and immutability validation in `pkg/apis/checkpoint/v1alpha1/defaults.go` and `pkg/apis/checkpoint/validation/validation.go`. Apply data-model.md definitions for CheckpointStore.endpoint, CheckpointStore.repository, CheckpointStore.Secret reference, CheckpointStore.PEM CA, CheckpointStore.redirect/token destinations, ClusterCheckpointStore.metadata.name and ClusterCheckpointStore.endpoint. Reserve the default by object name.
- [ ] T005 Implement main/status strategies, scope, server-owned fields, allowed transitions, protected finalizers and separate cleanup finalization in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and store strategies under `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`. Preserve label and applicable lifetime edits. Wire storage, discovery priorities, encoding and gated runtime-config in `pkg/controlplane/instance.go`, `pkg/controlplane/apiserver/aggregator.go` and `pkg/kubeapiserver/default_storage_factory_builder.go`.
- [ ] T006 Register schemes, conversions and generator inputs for `staging/src/k8s.io/api/checkpoint/v1alpha1/register.go`. Run make update for deep copies, protobuf, OpenAPI, clients, informers, listers and apply configurations. Build the staged clients and API server with the resulting output.
- [ ] T007 Implement bootstrap roles, responder, controller permissions and store/operator boundaries in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. In `plugin/pkg/auth/authorizer/node/node_authorizer.go` and `plugin/pkg/admission/noderestriction/admission.go` enforce assignment-filtered list/watch, bound-Pod reference GET and exact-node UID/status boundaries, including informer graph maintenance. Preserve existing node endpoint authorization.
- [ ] T008 Implement bounded cancellable OCI manifest/layer streaming and an operation-scoped team credential broker in `pkg/checkpoint/registry/transport.go` and `pkg/checkpoint/registry/credentials.go`. Enforce authorized TLS origins, realms, scopes and redirects at each hop. Use node credentials for default node transfers, operator pull credentials for downloads and maintenance credentials for probes/deletion. Resolve store UID and canonical repository before transfer.
- [ ] T009 Implement durable membership acquisition, transfer reservations and fenced last-reference deletion in `pkg/registry/checkpoint/artifactownership/storage.go` and `pkg/controller/checkpoint/cleanup.go` per data-model.md fields Artifact ownership.normalized registry/repository, Artifact ownership.manifest digest, Artifact ownership.checkpoint UID membership and Artifact ownership.deletion state. Protect holds and shared references, coordinate store deletion, retry/report cleanup failures, adopt only UID-attributed output after restart and emit ArchiveDeleted on confirmation.
- [ ] T010 Register the gated checkpoint reconcilers, clients, workqueues and event recorders in `cmd/kube-controller-manager/app/checkpoint.go`. Implement shared creation/periodic registry readiness reconciliation in `pkg/controller/checkpoint/probe.go` for both scopes, including credential/CA rotation, discovery, bearer negotiation and disposable push/cancel under one timeout. Implement data-model.md fields Store status.Ready, Store status.reason, Store status.failed sanitized URL, Store status.HTTP status, Store status.bounded diagnostic and Store status.lastProbeTime per the contract. The default store must be usable for US1.
- [ ] T011 Verify gated discovery, storage round trips, immutable fields, actual aggregated role grants, node restrictions and denied status/finalizer writes using etcd and real authorization in `test/integration/checkpoint/api_test.go`. Exercise registry cancellation, limits, authorized redirects and secret redaction in `pkg/checkpoint/registry/transport_test.go`.

## Phase 3 — US1 · Capture and retrieve a running container (P1, MVP)

**Independent test.** A namespace editor captures a running process with a known memory value and changed file, downloads matching bytes and observes the original process still running. A damaged transfer fails.

- [ ] T012 [P] [US1] Write capture/queue and Never regressions in `test/e2e_node/checkpoint_capture_test.go` for all purposes, human/controller requests and the legacy endpoint. Check zero archive writes, instance replacement, failed upload and scratch cleanup.
- [ ] T013 [P] [US1] Write archive GET and kubectl transfer cases in `test/integration/checkpoint/archive_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go` for authorized bytes, forbidden reads, missing/pending checkpoints, cancellation, upstream errors and corrupt output.
- [ ] T014 [US1] Resolve the live Pod and all container status lists on create in `pkg/registry/checkpoint/containercheckpoint/storage.go`. Enforce data-model.md fields Source binding.spec.nodeName, Source binding.Pod UID and Source binding.runtime container ID. Resolve the ready default or selected namespace store, pin its identity/location and report unavailable storage or credentials.
- [ ] T015 [US1] Wire assigned work into `pkg/kubelet/kubelet.go` and implement restart-safe per-instance serialization through upload in `pkg/kubelet/checkpoint/capture.go`. Share the last-moment identity and Never check with `pkg/kubelet/server/server.go` before any write or CRI capture. Leave later requests Pending and use UID-specific scratch under the configured directory with startup orphan cleanup.
- [ ] T016 [US1] Upload the unchanged CRI tar as one specified layer and reconcile durable completion in `pkg/kubelet/checkpoint/upload.go` and `pkg/controller/checkpoint/completion.go`. Implement data-model.md fields Status.phase, Status.conditions.reason, Status.conditions.message, Status.conditions.transition time, Status.capture time, Status.completion time, Status.archive.reference, Status.archive.digest, Status.archive.sizeBytes, Status.base image digest, Status.runtime/handler, Status.process count, Status.store UID and Status.canonical repository. Separate manifest identity from tar digest, retain historical metadata and publish terminal success only after membership. Emit Captured, Uploaded or CaptureFailed.
- [ ] T017 [US1] Implement request-scoped archive GET in `pkg/registry/checkpoint/containercheckpoint/archive.go`, register it with checkpoint storage and propagate cancellation, content type/length and contract error statuses.
- [ ] T018 [US1] Register capture/download in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and implement both in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. Honor namespace, container and store, watch through terminal status, print name/digest/size or reason, and atomically publish a verified sibling temporary file on download. Remove partial output on failure.
- [ ] T019 [US1] Reconcile ordinary TTL from completion and invoke fenced cleanup in `pkg/controller/checkpoint/lifetime.go`. Verify option edits, restart, shared references and retry after registry failure in `pkg/controller/checkpoint/cleanup_test.go`.

## Phase 4 — US2 · Promote a warmed service (P1)

**Independent test.** Supply a completed staging checkpoint to a production Deployment. All 40 replicas must recover memory and file state with distinct destination mounts and credentials. Exercise pending and incompatible inputs separately.

- [ ] T020 [P] [US2] Write admission, skew, prebinding, template and disabled-gate preservation cases in `test/integration/checkpoint/restore_test.go`. Include explicit cross-namespace promotion by a destination Pod creator.
- [ ] T021 [P] [US2] Write node runtime contract cases in `test/e2e_node/checkpoint_restore_test.go` covering waiting and retry, digest mismatch, incompatible settings, unsupported runtime, successful resume and zero cold entrypoint invocations.
- [ ] T022 [US2] Add versioned/internal restore fields in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`, with shared Pod/template admission, gate handling and validation in `pkg/api/pod/util.go` and `pkg/apis/core/validation/validation.go`. Implement data-model.md fields Pod reference.spec.containers[].restoreFrom.checkpoint.name, Pod reference.spec.containers[].restoreFrom.checkpoint.namespace and Pod reference.spec.containers[].image. Cover Deployment, StatefulSet and Job templates and previously stored intent.
- [ ] T023 [US2] Define explicit per-container prepare RPC and handler capability in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. Wire runtime interfaces, client and fakes from `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`, regenerate with make update and verify explicit unsupported responses. Specify the adapter inputs and created-container-ID result per the runtime contract.
- [ ] T024 [US2] Advertise trusted handler-specific restore participation from `pkg/kubelet/kubelet_node_status.go`; infer required node features for normal scheduling and enforce the same predicate at explicit node assignment and binding in `pkg/registry/core/pod/storage/storage.go`. Include local disable, gate downgrade and legacy nodes.
- [ ] T025 [US2] Implement protected bounded node cache in `pkg/kubelet/checkpoint/cache.go` under the configured checkpoint directory. Coalesce by digest, verify before publication, safely inspect bounded tar metadata, reject unsafe links/paths and evict only unused entries.
- [ ] T026 [US2] Integrate reference watches and retry with normal Pod sync in `pkg/kubelet/kubelet.go` and prepare/start in `pkg/kubelet/kuberuntime/kuberuntime_container.go`. Check effective destination restrictions, handler, host and pinned base image, pass destination environment/mounts/projections and reject unenforceable settings. Preserve compatible captured settings. Surface ContainerCreating/CheckpointNotReady, RestoreSettingsDiffer, RestoreFailed and Restored per contract. Keep ordinary siblings working and prohibit entrypoint fallback.
- [ ] T027 [US2] Exercise real per-container adapters on both planned runtime families using `test/e2e/node/checkpoint_promotion.go`. Record all 40 creation-to-Ready intervals, median against 14 seconds, cache state, cold baseline and per-replica identity/state checks with the representative workload in quickstart.md. Track unavailable adapter or fixture as an unverified runtime result.

## Phase 5 — US3 · Preserve forensic evidence (P1)

**Independent test.** Bind the responder role, request a 400-day hold and verify identical downloadable evidence during pending deletion until clock-controlled expiry.

- [ ] T028 [P] [US3] Add fake-clock integration cases in `test/integration/checkpoint/forensic_test.go` for shortening, extension, finalizer removal, deletion during transfer, expiry races and shared manifests.
- [ ] T029 [P] [US3] Add responder command cases in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/forensic_test.go` for day units, conflicting flags and watching forensic completion.
- [ ] T030 [US3] Install checkpoint.k8s.io/forensic-hold at creation and enforce monotonic authorized changes on all update/patch paths in `pkg/registry/checkpoint/containercheckpoint/strategy.go`. Persist data-model.md field Status.effective retainUntil before transfer from capture time or forensic import registration time. In `pkg/controller/checkpoint/lifetime.go` release at expiry using resourceVersion and coordinate pending deletion with archive cleanup.
- [ ] T031 [US3] Implement --forensic and --retain in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. Parse days explicitly, use server defaults when omitted and verify responder access without node grants.

## Phase 6 — US4 · Move an interrupted training Job (P2)

**Independent test.** Under two minutes’ notice a replacement on another compatible node resumes the source counter. Interrupted upload causes no migration stop.

- [ ] T032 [P] [US4] Write indexed Job handoff, retry and ordinary Job regression cases in `pkg/controller/job/checkpoint_test.go`. Include duplicate notices, replacement races, restart and opt-out with podFailurePolicy.
- [ ] T033 [P] [US4] Write two-node counter and interrupted-transfer trials in `test/e2e/apps/checkpoint_migration.go`, including an observable source stop strictly after durable upload.
- [ ] T034 [US4] Implement --migrate in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`; in `pkg/kubelet/checkpoint/migration.go` and `pkg/kubelet/kuberuntime/kuberuntime_manager.go` recheck exact instance, stop only on durable completion, persist handoff condition and suppress ordinary restart. Expose the reference for manual replacement.
- [ ] T035 [US4] Reconcile early running-Pod disruption and replacement in `pkg/controller/job/job_controller.go` and `pkg/controller/job/checkpoint.go`. Implement data-model.md fields Job handoff.source Pod UID/container ID, Job handoff.Job UID/completion index, Job handoff.checkpoint UID, Job handoff.destination container, Job handoff.claim, Job handoff.replacement identity and Job handoff.checkpoint.k8s.io/migrate-on-preemption. Persist intent and issue exactly one replacement with the completed reference.

## Phase 7 — US5 · Diagnose a team registry (P2)

**Independent test.** A namespace admin sees the failed operation for bad credentials and denied push, corrects the robot account and pushes a capture to the selected repository.

- [ ] T036 [P] [US5] Add controllable TLS registry cases in `pkg/controller/checkpoint/probe_test.go` for connectivity, certificate, authentication, push denial, trusted regional redirects, rotation, redaction and the whole-probe timeout.
- [ ] T037 [P] [US5] Exercise namespace admin store management and capture using --store in `test/e2e/node/checkpoint_store.go`. Measure first diagnosis within one minute and recovery within interval plus timeout. Check selected repository, tenant isolation and absence of exposed credentials.
- [ ] T038 [US5] Complete team-store diagnosis in `pkg/controller/checkpoint/probe.go` and `pkg/checkpoint/registry/credentials.go`: classify each failure, identify the failed operation and safe URL/status, sanitize before truncation, and enqueue affected stores on same-namespace Secret or CA change. Verify subsequent team transfers use rotated credentials.

## Phase 8 — US6 · Use a checkpoint produced outside the cluster (P2)

**Independent test.** Register a CI archive by store and digest, check its summary and restore a Pod. Invalid or missing manifests produce a specific Failed reason.

- [ ] T039 [P] [US6] Add manifest, layer, metadata, corruption, duplicate ownership and forensic registration-time cases in `pkg/controller/checkpoint/import_test.go` with externally produced runtime fixtures.
- [ ] T040 [P] [US6] Add import-to-restore acceptance in `test/e2e/node/checkpoint_import.go` for both supported runtime families using a CI artifact with no source Pod or cluster provenance.
- [ ] T041 [US6] Reconcile imports in `pkg/controller/checkpoint/import.go`. Resolve the explicit store and pinned manifest, validate repository, descriptor, media type, stream size/digest and compatible runtime metadata. Acquire membership before Completed, publish available summary and Imported or an actionable failure, and reuse the same hold and cleanup paths.

## Phase 9 — Polish and verification

- [ ] T042 [P] Register and instrument capture/restore/probe counts, durations and transferred archive bytes using component-base in `pkg/kubelet/metrics/metrics.go` and `pkg/controller/checkpoint/metrics.go`. Exercise successful and failed paths and check bounded labels.
- [ ] T043 [P] Verify identity and object reference on create/update/delete/archive GET, secret and archive-body exclusion, RBAC boundaries and transition events in `test/integration/checkpoint/audit_test.go`; wire any necessary audit handling in `pkg/registry/checkpoint/containercheckpoint/archive.go`.
- [ ] T044 Run make update, review generated output and execute the focused unit, API integration, Linux node and two-node e2e matrix in `specs/001-container-checkpoint-restore/quickstart.md`. Record runtime/plugin versions, measured SC-01 through SC-05 outcomes and any missing external adapter or benchmark evidence.

## Dependencies and parallel execution

Setup → foundation → US1 (capture/download MVP). US2 and US3 can then validate independently using seeded checkpoints and controlled clocks. US4 needs US1 durable upload and US2 restore. US5 uses foundation probes and US1 targeted capture. US6 uses foundation ownership and US2 for the restore acceptance run. Polish follows all six stories. Serialize changes to shared CLI, kubelet and controller files across stories.

| Phase | Parallel example |
| --- | --- |
| Foundation | T002 component configuration and T003 API types |
| US1 | T012 node behavior and T013 archive contract |
| US2 | T020 admission and T021 runtime contract |
| US3 | T028 retention and T029 CLI cases |
| US4 | T032 controller races and T033 multi-node trial |
| US5 | T036 probe fixtures and T037 namespace workflow |
| US6 | T039 validation fixtures and T040 CI restore scenario |

## Implementation strategy

Deliver the default-store capture and verified download first. Write each story’s acceptance cases before the corresponding behavior and run them at its checkpoint. Add promotion and evidence preservation as the remaining P1 increments. Validate Job migration, team-store diagnosis and import individually before the final runtime and timing trials. Runtime adapters are an external integration prerequisite for successful restore trials.
