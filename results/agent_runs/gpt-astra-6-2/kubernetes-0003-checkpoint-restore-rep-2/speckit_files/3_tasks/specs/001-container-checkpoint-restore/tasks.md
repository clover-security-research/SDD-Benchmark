---
description: "Implementation tasks for the Container checkpoint and restore alpha"
---

# Tasks: Container checkpoint and restore

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [contracts](contracts/interfaces.md), [research](research.md) and [quickstart](quickstart.md).

Paths are repository-relative. References to data-model.md identify the row and field in this feature's data model. Each story starts with its acceptance tests. Run those tests against the baseline, then rerun them at the story checkpoint. Parallel tasks are marked [P] within the execution groups below.

## Phase 1 — Setup

- [ ] T001 Register the v1.39 alpha ContainerCheckpointAPI gate and its ContainerCheckpoint dependency in `pkg/features/kube_features.go`. Wire gated entry points as their components land.
- [ ] T002 Add controller and kubelet settings at `pkg/controller/apis/config/types.go` and `pkg/kubelet/apis/config/types.go`, including their staged versioned counterparts, conversion, defaults, validation and option wiring. Cover probe interval, TTL, forensic duration, archive size, probe trust configuration and local restore enablement using contracts/interfaces.md.

## Phase 2 — Foundational prerequisites

- [ ] T003 Define the external resources, lists, status and group registration in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and internal counterparts in `pkg/apis/checkpoint/types.go`. Model data-model.md `ContainerCheckpoint.spec` (source.pod.name, source.pod.containerName, source.import.reference, storeRef.name, purpose), `ContainerCheckpoint.status` (phase, conditions including type/status/reason/message/observedGeneration/lastTransitionTime, sourcePodUID, containerID, nodeName, capturedAt, completedAt, resolvedStore and archive.reference/manifestDigest/digest/sizeBytes/image/runtime/processCount). Implement data-model.md `Lifetime.spec.ttlSecondsAfterCompletion`, `Lifetime.retainUntil` and requested duration. For both store kinds model data-model.md `CheckpointStore.endpoint`, `CheckpointStore.repository`, `CheckpointStore.credentialsSecretRef`, `CheckpointStore.caBundle`, `CheckpointStore.Ready`, `CheckpointStore.lastProbeTime` and the corresponding `ClusterCheckpointStore.endpoint`, `ClusterCheckpointStore.repository`, `ClusterCheckpointStore.credentialsSecretRef`, `ClusterCheckpointStore.caBundle`, `ClusterCheckpointStore.Ready`, `ClusterCheckpointStore.lastProbeTime` and `ClusterCheckpointStore.default` from data-model.md.
- [ ] T004 Implement defaults, conversions and validation in `pkg/apis/checkpoint/v1alpha1/defaults.go` and `pkg/apis/checkpoint/validation/validation.go` against the T003 field definitions, including source exclusivity, purpose-specific lifetime, Secret scope and immutable source/store/purpose. Configure code generation, run `make update` and verify staged API, OpenAPI, protobuf and client-go outputs.
- [ ] T005 Serve gated discovery, CRUD, watch and status for all three kinds via `pkg/registry/checkpoint/rest/storage_checkpoint.go` and `pkg/controlplane/apiserver/apis.go`. Separate metadata and status strategies, install cleanup and applicable forensic finalizers on create, and protect them on update and patch. Serialize default-store changes with a transactional singleton claim across create, update and delete.
- [ ] T006 [P] Implement scoped view/edit/admin aggregation, controller permissions and operator-bindable checkpoint-responder in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per the permissions table in contracts/interfaces.md.
- [ ] T007 [P] Restrict node reads to assignments and writes to the assigned node, pinned instance, permitted fields and transitions in `plugin/pkg/auth/authorizer/node/node_authorizer.go` and `plugin/pkg/admission/noderestriction/admission.go`. Limit credential access to the bound transfer and invalidate stale relationships.
- [ ] T008 Implement shared bounded OCI transfer in `pkg/checkpoint/registry/client.go` using the research-selected libraries. Resolve team, default-node and default-pull credentials separately, apply TLS roots and trusted-origin credential scoping on bearer challenges and redirects, enforce size/cancellation, verify descriptors, and create idempotent UID-owned wrapper manifests over unchanged tar blobs.
- [ ] T009 Wire gated reconciliation into `cmd/kube-controller-manager/app/checkpoint.go` and implement store resolution in `pkg/controller/checkpoint/store.go`. Snapshot UID and location, preserve bound access through cleanup, construct the default repository path and report unavailable stores without transferring bytes.
- [ ] T010 Verify gate dependency, gate-off discovery, concurrent default selection, immediate deletion, RBAC verbs, field ownership, Secret isolation and unrelated/reassigned nodes against a real API server in `test/integration/checkpoint/api_test.go`.

## Phase 3 — US1 Capture and inspect a running container (P1, MVP)

**Independent test** — An edit identity captures one running container in a multi-container Pod. A viewer downloads its memory marker and open file with matching digest while the source continues serving.

- [ ] T011 [P] [US1] Exercise the independent test, queued instance replacement, missing containers, independent container queues, failed or oversized upload and restart after registry commit in `test/integration/checkpoint/capture_test.go` with a fault-injected runtime and registry.
- [ ] T012 [P] [US1] Test archive authorization, Conflict before completion, cancellation, truncation and corrupt bytes in `test/integration/checkpoint/archive_test.go`, and CLI output-file integrity in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`.
- [ ] T013 [US1] Bind the running same-namespace regular, init or ephemeral instance during submission in `pkg/registry/checkpoint/containercheckpoint/storage.go`. Persist server-owned identity before queueing and reconcile assignment and Pending order by creation time and UID in `pkg/controller/checkpoint/capture.go`.
- [ ] T014 [US1] Route API and authorized legacy captures through an instance worker in `pkg/kubelet/checkpoint/capture.go`, `pkg/kubelet/kubelet.go` and `pkg/kubelet/server/server.go`. Recheck source and Never policy before any bytes, serialize through upload, recover in-flight work before the next request, and preserve legacy output, directory, authorization and gate-off behavior.
- [ ] T015 [US1] Wire CRI capture, private temporary archive cleanup on every exit/restart and verified transfer in `pkg/kubelet/kuberuntime/kuberuntime_manager.go`. Publish data-model.md `ContainerCheckpoint.status.phase` and `ContainerCheckpoint.status.archive` with version preconditions per lifecycle. Record Captured, Uploaded, CaptureFailed and capture count, duration and archive byte metrics at durable transitions.
- [ ] T016 [US1] Implement the GET archive subresource in `pkg/registry/checkpoint/containercheckpoint/archive.go` and register it with T005. Stream the verified tar through normal Kubernetes authorization and audit boundaries using the immutable binding, including for held Completed objects pending deletion.
- [ ] T017 [US1] Register checkpoint creation and download in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. Honor namespace, container and store selection, print the created name and publish the sibling temporary download by rename only after length and digest verification. Clean up interrupted downloads.
- [ ] T018 [US1] Implement non-forensic expiry and registry reconciliation in `pkg/controller/checkpoint/lifecycle.go` per data-model.md `Lifetime.spec.ttlSecondsAfterCompletion`. Re-read TTL/hold before deletion, clean partial and committed UID-owned references, retry outages, accept missing manifests, preserve siblings and release the finalizer after acknowledgement. Emit ArchiveDeleted.

## Phase 4 — US2 Protect workloads and preserve evidence (P1)

**Independent test** — A responder retains a downloadable original digest through a simulated 400-day hold and early deletion. A protected Pod produces zero bytes for every purpose and remains running.

- [ ] T019 [P] [US2] Exercise responder permissions, ordinary updates, extension versus expiry, early finalizer removal, held reads and sibling-safe retry with a fake clock in `test/integration/checkpoint/retention_test.go`.
- [ ] T020 [P] [US2] Exercise Never across three purposes, controller requests and the legacy endpoint in `test/e2e_node/checkpoint_policy_test.go`. Check PolicyNever, live source and zero local and registry output.
- [ ] T021 [US2] Enforce data-model.md `Lifetime.retainUntil` and `Lifetime.checkpoint.k8s.io/forensic-hold` in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/controller/checkpoint/lifecycle.go`. Compute the hold from capture time, authorize active extensions, guard concurrent deletion and release the hold at expiry.
- [ ] T022 [US2] Implement forensic purpose and day-aware retention flags in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, validating purpose combinations and preserving API defaults when duration is omitted.

## Phase 5 — US3 Promote a warmed service (P1)

**Independent test** — Start from a completed fixture. On qualified nodes 40 production replicas resume the warmed cache with median creation-to-ready time ≤15 seconds. Confirm destination inputs, effective settings approval, and terminal failure without entrypoint execution on incompatible nodes.

- [ ] T023 [P] [US3] Add admission and node-read contract cases for directly created Pods and workload templates in `test/integration/checkpoint/restore_test.go`. Cover authorized and denied source grants, effective settings, unrelated nodes and gate rollback with stored fields.
- [ ] T024 [P] [US3] Build the explicit runtime qualification fixture in `test/e2e_node/checkpoint_restore_test.go` and the 40-replica readiness trial in `test/e2e/apps/checkpoint_restore.go`. Check memory, process tree, open files, filesystem diff, destination environment, volumes and fresh token. Exercise unsupported RPC, digest failure, missing plugins and local disablement.
- [ ] T025 [US3] Resolve the FR-014/FR-016 design gate with the feature owner before enabling workload restore. Record the approved source-owner grant and effective destination admission contract in `specs/001-container-checkpoint-restore/contracts/interfaces.md` and reconcile `specs/001-container-checkpoint-restore/spec.md`. Pending resolution, keep workload restore and migration handoff disabled.
- [ ] T026 [US3] Add data-model.md `Container.restoreFrom.checkpoint.name` and `Container.restoreFrom.checkpoint.namespace` to `staging/src/k8s.io/api/core/v1/types.go` and internal core types. Implement base-image, regular-container, namespace and template rules in `pkg/apis/core/validation/validation.go`, gated field preservation in `pkg/api/pod/util.go`, and run `make update`.
- [ ] T027 [US3] Enforce the approved source grant and admission of effective archived settings in `pkg/kubeapiserver/admission/checkpoint/admission.go` for every destination Pod. Extend the bound-Pod graph in `plugin/pkg/auth/authorizer/node/graph.go` to authorize only referenced checkpoint reads.
- [ ] T028 [US3] Add negotiated capability and explicit restore RPC to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`, update the CRI interface, remote client in `staging/src/k8s.io/cri-client/pkg/remote_runtime.go` and fakes, and regenerate with `make update`. Pass sandbox, destination config and verified archive to the runtime.
- [ ] T029 [US3] Implement digest-keyed, bounded, coalesced and pinned downloads in `pkg/kubelet/checkpoint/cache.go`. Integrate the distinct restore path in `pkg/kubelet/kuberuntime/kuberuntime_container.go`, including ContainerCreating/CheckpointNotReady, approved RestoreSettingsDiffer, Restored, RestoreFailed and restore count/duration. Prevent ordinary startup on any restore failure.
- [ ] T030 [US3] Run T024 on checkpoint-capable containerd 2.0+ and CRI-O 1.25+ builds, verify runtime profiles and record versions, sizes, cache hits and readiness measurements against `specs/001-container-checkpoint-restore/quickstart.md`. Require passing qualification and T025 before enabling the workload path.

## Phase 6 — US4 Move a preemptible training run (P2)

**Independent test** — With a two-minute notice and sufficient upload time, a replacement on another node resumes the saved training step exactly once. On upload failure the source continues and the replacement receives no partial archive.

- [ ] T031 [P] [US4] Test duplicate/late notices, indexed Jobs, competing replacements and podFailurePolicy in `pkg/controller/job/checkpoint_test.go`. Verify the two-minute success and failed-transfer scenarios in `test/e2e/apps/job_checkpoint.go`.
- [ ] T032 [P] [US4] Test upload-before-stop, instance replacement, interrupted acknowledgement and restart suppression in `pkg/kubelet/checkpoint/migration_test.go`.
- [ ] T033 [US4] Add mutually exclusive --migrate to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and implement durable digest commit, pinned-instance stop, idempotent acknowledgement and restart suppression in `pkg/kubelet/checkpoint/migration.go`.
- [ ] T034 [US4] Consume a trusted dated infrastructure termination notice and implement data-model.md `Job migration binding.checkpoint.k8s.io/migrate-container`, Job UID, source Pod UID, instance, completion index, deterministic notice/source name and replacement Pod UID in `pkg/controller/job/checkpoint.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Regenerate affected surfaces. Gate exactly one replacement on completed upload and stop acknowledgement, target another compatible node and leave unrelated workers and template untouched.

## Phase 7 — US5 Diagnose a team registry (P2)

**Independent test** — Rejected credentials identify the failing service within one minute. After Secret correction the next probe reports recovery and a capture appears in the selected team repository.

- [ ] T035 [P] [US5] Test trusted bearer and redirect hops, scoped credentials, CA failures, proxy errors, redaction, deadline and aborted uploads in `pkg/checkpoint/registry/probe_test.go`.
- [ ] T036 [P] [US5] Test creation, scheduled retries, default-node identity, dated failure, Secret correction, recovery and selected-store capture in `test/integration/checkpoint/probe_test.go`.
- [ ] T037 [US5] Implement reachability, authentication and repository push initiation/cancellation in `pkg/checkpoint/registry/probe.go`. Use the contract's shared deadline and sanitized bounded diagnostics for HTTP, certificate and connection failures.
- [ ] T038 [US5] Schedule probes on creation and at the configured interval in `pkg/controller/checkpoint/probe.go`; dispatch default probes through a designated node using transfer credentials. Persist data-model.md `CheckpointStore.Ready`, `CheckpointStore.lastProbeTime`, `ClusterCheckpointStore.Ready` and `ClusterCheckpointStore.lastProbeTime` including AuthFailed and repeated outcomes. Increment checkpoint_store_probe_total by result.

## Phase 8 — US6 Import a CI checkpoint (P2)

**Independent test** — Register an external runtime archive without a source Pod, compare summary and digest, and restore the completed fixture on a qualified runtime. Missing, unreadable and corrupt artifacts fail without a restorable reference.

- [ ] T039 [P] [US6] Test registry scope, missing manifest, unsupported format, oversized/corrupt input, duplicate reconciliation and independent deletion of shared content in `test/integration/checkpoint/import_test.go`.
- [ ] T040 [P] [US6] Exercise CI, crictl and kubelet-produced checkpoint fixtures in `test/e2e_node/checkpoint_import_test.go`, verifying source-independent import, byte-identical download and qualified restore into an inference Pod.
- [ ] T041 [US6] Implement import reconciliation in `pkg/controller/checkpoint/import.go` for data-model.md `ContainerCheckpoint.spec.source.import.reference` and `ContainerCheckpoint.status.archive`. Resolve the bound store, stream verified size and digest, inspect bounded runtime metadata safely, register a UID-owned wrapper, and atomically publish summary and Completed. Report actionable failures, clean partial registrations and emit Imported or CaptureFailed.

## Phase 9 — Polish and cross-cutting verification

- [ ] T042 Verify the exact metric families and bounded labels from contracts/interfaces.md, durable event semantics under replay and policy-driven audit of CRUD and archive reads without archive bodies in `test/integration/checkpoint/observability_test.go`.
- [ ] T043 Run the focused Go and real-apiserver suites and all acceptance scenarios in `specs/001-container-checkpoint-restore/quickstart.md`, including gate rollback, qualified runtime trials and registry cleanup. Run `make update` and verify reproducible generated outputs before submission.

## Dependencies and parallel execution

Setup → foundation → US1. US2 extends capture and cleanup. US3 can use a pre-completed fixture once the foundation is available. US4 handoff requires US1 and qualified US3. US5 probes and US6 registration need only the foundation; their full capture and restore trials use US1 and US3 respectively. All increments converge at Phase 9.

| Work group | Parallel example |
| --- | --- |
| Foundation | After T005, T006 and T007 change separate authorization layers. |
| US1 | T011 capture tests alongside T012 archive/CLI tests. |
| US2 | T019 retention integration alongside T020 node policy tests. |
| US3 | T023 admission coverage alongside T024 runtime/performance fixtures. T028 runtime qualification plumbing can proceed while T025 is pending. |
| US4 | T031 Job cases alongside T032 node stop/restart cases. |
| US5 | T035 registry transport tests alongside T036 controller integration. |
| US6 | T039 import failures alongside T040 external runtime fixtures. |

## Implementation strategy

Deliver setup, foundation and US1 as the diagnostic MVP. Validate capture and download with namespace identities before adding forensic retention. Progress probe and import work while restore approval and runtime qualification are pending. Enable migration handoff only after verified restore. Run each story's independent test at its checkpoint and the full quickstart after integration.
