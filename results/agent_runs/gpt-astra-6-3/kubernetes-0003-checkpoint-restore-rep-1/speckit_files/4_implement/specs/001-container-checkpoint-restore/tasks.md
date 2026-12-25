# Tasks: Container Checkpoint and Restore

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md). Paths are repository-relative except design references. [P] marks independent work within a ready group. Use Go boilerplate and staging sources without reverse imports. Regenerate only via `make update`.

## Phase 1: Setup

- [X] T001 Check Go 1.27, etcd and Linux trial prerequisites against go.work and specs/001-container-checkpoint-restore/quickstart.md. Separate local fixtures from external runtime trials.
- [X] T002 Prepare reusable gated API server and etcd fixtures with namespace identities and a controllable clock in test/integration/checkpoint/framework_test.go.

## Phase 2: Foundational prerequisites

Block story work until the shared contracts pass.

- [ ] T003 [P] Exercise discovery, CRUD, watch, deletecollection, status isolation, invalid requests, stale writes, round trips and disabled-field skew across Pods and templates in test/integration/checkpoint/api_test.go.
- [ ] T004 [P] Cover contract role grants and denials, node selector restrictions, assignment revocation, forged status and unchanged nodes/checkpoint access in test/integration/checkpoint/access_test.go.
- [ ] T005 [P] Register v1.39 alpha ContainerCheckpointAPI in pkg/features/kube_features.go and wire component gate checks per contracts/interfaces.md, including the node ContainerCheckpoint prerequisite in pkg/kubelet/kubelet.go.
- [ ] T006 Define internal and staged types and schemes in pkg/apis/checkpoint/types.go, pkg/apis/checkpoint/install/install.go and staging/src/k8s.io/api/checkpoint/v1alpha1/{types,register}.go per data-model.md § ContainerCheckpoint (ContainerCheckpoint.metadata, ContainerCheckpoint.spec.source, ContainerCheckpoint.spec.source.pod.name, ContainerCheckpoint.spec.source.pod.containerName, ContainerCheckpoint.spec.source.import.storeRef, ContainerCheckpoint.spec.source.import.artifact, ContainerCheckpoint.spec.storeRef, StoreRef.kind, StoreRef.name, ContainerCheckpoint.spec.purpose, ContainerCheckpoint.spec.ttlSecondsAfterCompletion, ContainerCheckpoint.spec.retainUntil, ContainerCheckpoint.spec.retentionSeconds, ContainerCheckpoint.status including all identity, summary, timestamp, phase, observedGeneration and condition fields).
- [ ] T007 Add both store types in the T006 types.go files under pkg/apis/checkpoint/ and staging/src/k8s.io/api/checkpoint/v1alpha1/ per data-model.md § Stores and archive ownership (CheckpointStore.spec.endpoint, CheckpointStore.spec.repository, CheckpointStore.spec.secretRef.name, CheckpointStore.spec.caBundle, ClusterCheckpointStore.spec.endpoint, ClusterCheckpointStore.spec.repository, ClusterCheckpointStore.spec.credentials, ClusterCheckpointStore.spec.pullSecretRef.namespace, ClusterCheckpointStore.spec.pullSecretRef.name, CheckpointStore.status and ClusterCheckpointStore.status including Ready, lastProbeTime, observedGeneration and diagnostics).
- [ ] T008 Implement conversions, static defaults and create/update validation in pkg/apis/checkpoint/v1alpha1/{conversion,defaults}.go and pkg/apis/checkpoint/validation/validation.go using all T006–T007 data-model.md definitions. Check source unions, OCI references, routing, lifetime combinations and immutability. Leave configurable defaults to reconciliation.
- [ ] T009 Add core fields and conversions in staging/src/k8s.io/api/core/v1/types.go and pkg/apis/core/{types,v1/conversion}.go per data-model.md § Restore reference (Container.image, Container.restoreFrom.checkpoint.name, Container.restoreFrom.checkpoint.namespace). Validate in pkg/apis/core/validation/validation.go before pruning, preserving unchanged intent on updates.
- [ ] T010 Wire validated controller flags and defaults from contracts/interfaces.md in cmd/kube-controller-manager/app/options/checkpoint.go and options.go, including approved destinations, identities and transfer TLS. Add checkpointRestore.enabled and transfer settings in staging/src/k8s.io/kubelet/config/v1beta1/types.go and pkg/kubelet/apis/config/{types,v1beta1/defaults,validation/validation}.go.
- [ ] T011 Run `make update` from Makefile and verify protobuf, conversions, defaults, deep copies, OpenAPI, clients, apply configurations, listers and informers under staging/src/k8s.io/ and pkg/apis/.
- [ ] T012 Register gated native REST storage, scope, encoding, discovery, selectable node field and protected status/finalizer strategies in pkg/registry/checkpoint/rest/storage_checkpoint.go, pkg/registry/checkpoint/strategy.go and pkg/controlplane/instance.go. Enforce contracts/interfaces.md error codes and reserve default by object name.
- [ ] T013 [P] Implement aggregated roles, responder and least-privilege controller grants per contracts/interfaces.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy,controller_policy}.go.
- [ ] T014 [P] Track live assignment and bound reference edges, enforce exact node list/watch selectors and named reads in plugin/pkg/auth/authorizer/node/{graph,node_authorizer}.go. Limit assigned status changes to worker fields in plugin/pkg/admission/noderestriction/admission.go.
- [ ] T015 Implement private persistent compare-and-swap operations and controller-only access in pkg/registry/checkpoint/ownership.go per data-model.md § ContainerCheckpoint and § Stores and archive ownership (claim.podUID, claim.containerName, claim.ownerUID, claim.resourceVersion, ownership.endpoint, ownership.repository, ownership.manifestDigest, ownership.checkpointUIDs, ownership.deletionState). Expose atomic operations to reconcilers through pkg/controller/checkpoint/ownership.go and run T003–T004.

## Phase 3: User Story 1 - Capture a running container (P1, MVP)

**Goal and independent test** — A namespace editor captures each running target kind, verifies a download and sees the counter continue. Concurrent captures serialize and Never produces zero writes.

### Tests

- [ ] T016 [P] [US1] Test target changes, missing default, queue races, worker restart, policy by purpose and actor, migration stop ordering, shared deletion and TTL retries in test/integration/checkpoint/capture_test.go.
- [ ] T017 [P] [US1] Test OCI media, byte identity, size limits, digest errors, interrupted streams and credential isolation with a TLS registry in pkg/checkpoint/registry_test.go.
- [ ] T018 [P] [US1] Test command defaults, generated names, private downloads, corrupt/truncated responses and retries in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go.
- [ ] T019 [P] [US1] Add editor-only counter, init, ephemeral and policy scenarios under ContainerCheckpointAPI in test/e2e/node/checkpoint.go.

### Implementation

- [ ] T020 [US1] Build bounded OCI push, pinned pull, verification and digest deletion in pkg/checkpoint/registry.go per contracts/interfaces.md. Check approved TLS destinations on every hop and challenge. Use operator node credentials and separate pull and cleanup identities.
- [ ] T021 [US1] Resolve live targets and pin original identity at creation in pkg/registry/checkpoint/containercheckpoint/strategy.go. Install cleanup protection, resolve and pin store routing and guard referenced stores against removal or rerouting in pkg/registry/checkpoint/store/strategy.go per data-model.md § ContainerCheckpoint and § Stores and archive ownership.
- [ ] T022 [US1] Register gated informers, indexes and delayed queues in cmd/kube-controller-manager/app/checkpoint.go and pkg/controller/checkpoint/controller.go. Implement ordered claims, restart recovery, conflict retries, dispatch checks, explicit failure causes and assignment with effective byte limit per data-model.md ContainerCheckpoint.status.
- [ ] T023 [US1] Watch scoped assignments in pkg/kubelet/checkpoint.go, revalidate live identity and Never immediately before CheckpointContainer, report progress and stream unchanged scratch output via T020. Remove abandoned and terminal files under getCheckpointsDir and acknowledge worker shutdown before claim release.
- [ ] T024 [US1] Reserve ownership, confirm registry commit, publish atomic summary and completion, recover interrupted reservations and release claims in pkg/controller/checkpoint/capture.go per data-model.md ContainerCheckpoint.status. Stop only the original manual Migration ID after confirmation in pkg/kubelet/checkpoint.go.
- [ ] T025 [US1] Implement completion-based TTL, explicit failed deletion, hold-aware UID release, last-reference deletion fencing, absent-manifest success and retry conditions in pkg/controller/checkpoint/cleanup.go per data-model.md § Stores and archive ownership. Keep unimplemented hold paths closed to deletion.
- [ ] T026 [US1] Serve authorized archive GET in pkg/registry/checkpoint/containercheckpoint/archive.go with contract headers, pre-completion Conflict and stream abort on errors. Verify Metadata audit coverage of reads and mutations in test/integration/checkpoint/audit_test.go.
- [X] T027 [US1] Implement capture, --migrate and verified download with atomic rename and full restart in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and register in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go.
- [ ] T028 [US1] Emit Captured, Uploaded, CaptureFailed and ArchiveDeleted at transitions in pkg/controller/checkpoint/{capture,cleanup}.go and register contract capture counters, duration and archive bytes in pkg/controller/checkpoint/metrics.go. Run T016–T019.

## Phase 4: User Story 2 - Promote a warm server (P1)

**Goal and independent test** — Restore a staging fixture on another node with only destination Pod create. Verify saved offset and destination resources across 40 replicas, median readiness ≤15 s against 460 s cold.

### Tests

- [ ] T029 [P] [US2] Exercise waiting, disabled nodes, missing plugins, incompatible mounts, settings differences and zero ordinary starts with fake CRI in pkg/kubelet/kuberuntime/checkpoint_test.go.
- [X] T030 [P] [US2] Cover cache coalescing, reuse corruption, partial removal and limits in pkg/kubelet/checkpoint_cache_test.go.
- [ ] T031 [P] [US2] Exercise partner runtime state and privilege preservation in test/e2e_node/checkpoint_restore.go and cross-namespace Deployment, StatefulSet and Job reuse and timing in test/e2e/node/checkpoint_restore.go.

### Implementation

- [ ] T032 [US2] Add atomic RestoreContainer request, running ID and settings differences per contracts/interfaces.md in staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto. Run `make update` and extend staging/src/k8s.io/cri-api/pkg/apis/{services,testing/fake_runtime_service}.go and staging/src/k8s.io/cri-client/pkg/remote_runtime.go.
- [ ] T033 [US2] Resolve and pin attempts per data-model.md Container.restoreFrom.checkpoint.namespace and Container.restoreFrom.checkpoint.name in pkg/kubelet/checkpoint_restore.go. Requeue on changes and timers, surface ContainerCreating with CheckpointNotReady and cause for missing or incomplete sources.
- [X] T034 [US2] Coalesce pulls by digest, rehash on reuse, enforce distributed limits and promote verified private files atomically in pkg/kubelet/checkpoint_cache.go.
- [ ] T035 [US2] Branch before ordinary creation in pkg/kubelet/kuberuntime/kuberuntime_container.go after resource preparation. Supply destination sandbox, environment, mounts and token to T032, retain recorded security and layout, emit contract Pod events and retry restore only on every failure. Instrument restore result and duration once per attempt in pkg/kubelet/metrics/metrics.go and run T029–T031.

## Phase 5: User Story 3 - Preserve forensic evidence (P1)

**Goal and independent test** — A responder downloads identical evidence through day 400 despite deletion and shortening attempts. A 401-day extension delays pending cleanup to its revised expiry.

### Tests

- [ ] T036 [P] [US3] Simulate default and extended holds, deletion races, finalizer patches, shared archives, registry errors and continued reads with fake time in test/integration/checkpoint/forensic_test.go.
- [ ] T037 [P] [US3] Test flag conflicts, day parsing and overflow in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/forensic_test.go.

### Implementation

- [ ] T038 [US3] Install and protect forensic-hold on creation and enforce extension-only updates even during deletion in pkg/registry/checkpoint/containercheckpoint/strategy.go per data-model.md ContainerCheckpoint.metadata.finalizers, ContainerCheckpoint.spec.retainUntil and ContainerCheckpoint.spec.retentionSeconds.
- [ ] T039 [US3] Calculate capture-relative protection at publication in pkg/controller/checkpoint/capture.go per data-model.md ContainerCheckpoint.status.retainUntil. Schedule expiry, reread under resourceVersion protection and immediately reconcile pending deletes in pkg/controller/checkpoint/cleanup.go.
- [ ] T040 [US3] Add --forensic and --retain to staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go per contracts/interfaces.md and run T036–T037.

## Phase 6: User Story 4 - Configure team storage (P2)

**Goal and independent test** — Observe sanitized AuthFailed within 60 s, rotate credentials in place and see Ready within 70 s and capture in the configured repository.

### Tests

- [ ] T041 [P] [US4] Exercise probe timing, roots, bearer flow, hostile redirects, cancellation, redaction and all failure reasons in pkg/checkpoint/probe_test.go.
- [ ] T042 [P] [US4] Verify Secret isolation, assignment revocation, leader changes, explicit selection and rotation through capture, download and restore in test/integration/checkpoint/store_test.go.

### Implementation

- [ ] T043 [US4] Implement team Secret resolution, PEM trust and safe repository discovery, upload initiation and cancellation in pkg/checkpoint/probe.go per data-model.md CheckpointStore.spec.secretRef.name and CheckpointStore.spec.caBundle and contracts/interfaces.md.
- [ ] T044 [US4] Schedule immediate and periodic checks for both scopes in pkg/controller/checkpoint/store.go. Publish bounded sanitized diagnostics per data-model.md CheckpointStore.status and ClusterCheckpointStore.status and record checkpoint_store_probe_total by result.
- [ ] T045 [US4] Wire leader routing and mutually authenticated transfer listener in cmd/kube-controller-manager/app/checkpoint.go and pkg/controller/checkpoint/transfer.go. Recheck node assignment or bound reference before streaming with source namespace credentials.
- [ ] T046 [US4] Connect mediated team pushes and pulls in pkg/kubelet/{checkpoint,checkpoint_cache}.go, team downloads in pkg/registry/checkpoint/containercheckpoint/archive.go and cleanup in pkg/controller/checkpoint/cleanup.go. Add --store in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and run T041–T042.

## Phase 7: User Story 5 - Resume a preempted Job (P2)

**Goal and independent test** — With 120 s notice, verify durable progress before eviction and resumption elsewhere. Failed upload causes neither checkpoint-driven stop nor restore injection.

### Tests

- [ ] T047 [P] [US5] Test duplicate notices, indexed retries, restart, Never, ordinary Jobs and failure accounting in pkg/controller/job/checkpoint_test.go.
- [ ] T048 [P] [US5] Exercise early notice, scheduler-only grace, forced eviction and failed transfer in test/e2e/apps/job_checkpoint.go.

### Implementation

- [ ] T049 [US5] Handle opt-in, operator deadline and DisruptionTarget PreemptionByScheduler in pkg/controller/job/checkpoint.go per data-model.md § ContainerCheckpoint (Job.metadata.annotations, Pod.metadata.annotations). Deduplicate Migration requests by Job UID, victim UID and index.
- [ ] T050 [US5] Coordinate outstanding work with termination in pkg/kubelet/kubelet.go and pkg/kubelet/checkpoint.go within remaining grace. Distinguish Job-managed deletion from manual stop and preserve forced deadlines.
- [ ] T051 [US5] Integrate completed-only victim deletion and replacement template copying into manageJob in pkg/controller/job/job_controller.go. Persist association per data-model.md Pod.metadata.annotations, preserve accounting and run T047–T048.

## Phase 8: User Story 6 - Import a warmed workload (P3)

**Goal and independent test** — Register external artifacts without a source Pod, restore known warmed output and verify visible failures with zero cold starts.

### Tests

- [ ] T052 [P] [US6] Cover moved tags, missing manifests, malformed metadata, oversized or corrupt bytes and concurrent last release in pkg/controller/checkpoint/import_test.go.
- [ ] T053 [P] [US6] Exercise containerd 2.0+ and CRI-O 1.25+ fixtures and incompatible restores in test/e2e/node/checkpoint_import.go.

### Implementation

- [ ] T054 [US6] Implement format-specific metadata readers and bounded verification of manifest, summary and unchanged tar in pkg/checkpoint/import.go per contracts/interfaces.md.
- [ ] T055 [US6] Route imports without node assignment in pkg/controller/checkpoint/controller.go and pkg/controller/checkpoint/import.go per data-model.md ContainerCheckpoint.spec.source.import.artifact and ContainerCheckpoint.spec.source.import.storeRef. Pin digest, reserve and reverify ownership, publish Completed and Imported or Failed with cause, unwind failed reservations safely and run T052–T053.

## Phase 9: Polish and cross-cutting concerns

- [ ] T056 Verify bounded metric labels, single terminal accounting and event reasons across retries in test/integration/checkpoint/telemetry_test.go against contracts/interfaces.md.
- [ ] T057 Run `make update` from Makefile, review generated changes, run quickstart unit and integration commands plus race tests for pkg/controller/checkpoint/ and pkg/checkpoint/ and all changed packages.
- [ ] T058 Execute specs/001-container-checkpoint-restore/quickstart.md on compatible infrastructure. Record SC-01–06 outcomes separately from local runs, including unavailable partner trials. Review trust, registry preservation, node-first upgrades and draining restores and holds before disablement against specs/001-container-checkpoint-restore/plan.md.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → {US4, US5, US6} → polish. US3 branches from US1 and must also finish before polish. Deliver P1 before P2 before P3. US5 and US6 can use the default store independently of US4. Repeat team import coverage after US4. Serialize edits to shared files and generator runs. Within each story write the tests first, verify the missing behavior, implement in order and rerun the story suite.

## Parallel examples

| Story | Independent work after prerequisites |
|---|---|
| US1 | T016 integration and T017 registry alongside T018 CLI and T019 cluster |
| US2 | T029 fake CRI alongside T030 cache and T031 runtime trials preparation |
| US3 | T036 fake clock alongside T037 flag tests |
| US4 | T041 TLS registry alongside T042 transfer integration |
| US5 | T047 controller alongside T048 cluster scenarios |
| US6 | T052 registration alongside T053 runtime fixtures |

## Implementation Strategy

Validate the default-store diagnostic MVP through T028 in a disposable trusted cluster. Keep incomplete paths unavailable. Add warm restore and evidence protection, then team storage and Job automation, then external import. Use fixtures at story boundaries and require the final integrated trials before rollout.
