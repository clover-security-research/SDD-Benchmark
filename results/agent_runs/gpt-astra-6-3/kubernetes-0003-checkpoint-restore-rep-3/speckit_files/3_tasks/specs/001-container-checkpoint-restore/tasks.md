# Tasks: Container Checkpoint and Restore

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths start at repository root. Each unchecked ID is one work item. [P] indicates disjoint work within the waves below. Story labels follow spec.md. Use the mandatory acceptance scenarios as test targets. Keep incomplete paths unavailable throughout development.

## Phase 1: Setup

- [ ] T001 Check Go 1.27, generator and etcd prerequisites against go.work and specs/001-container-checkpoint-restore/quickstart.md. Record availability of the two Linux nodes, extended runtime, trusted TLS registry with retention and disposable fixtures for later trials.
- [ ] T002 Establish checkpoint API package annotations and group identity in staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go and pkg/apis/checkpoint/v1alpha1/doc.go following coordination conventions. Use hack/boilerplate/boilerplate.go.txt for every new Go file.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Register the default-off 1.39 Alpha dependency on ContainerCheckpoint in pkg/features/kube_features.go and validate gate combinations in pkg/features/kube_features_test.go.
- [ ] T004 [P] Define resources, lists and status in staging/src/k8s.io/api/checkpoint/v1alpha1/types.go and pkg/apis/checkpoint/types.go following data-model.md for ContainerCheckpoint.spec.source.pod.name, ContainerCheckpoint.spec.source.pod.containerName, ContainerCheckpoint.spec.source.import.storeRef, ContainerCheckpoint.spec.source.import.artifact, ContainerCheckpoint.spec.storeRef, ContainerCheckpoint.spec.purpose, ContainerCheckpoint.spec.ttlSecondsAfterCompletion, ContainerCheckpoint.spec.retainUntil and ContainerCheckpoint.spec.retainSeconds.
- [ ] T005 Complete the same files staging/src/k8s.io/api/checkpoint/v1alpha1/types.go and pkg/apis/checkpoint/types.go per data-model.md for ContainerCheckpoint.status.phase, ContainerCheckpoint.status.conditions, ContainerCheckpoint.status.observedGeneration, ContainerCheckpoint.status.source, ContainerCheckpoint.status.nodeName, ContainerCheckpoint.status.containerID, ContainerCheckpoint.status.store, ContainerCheckpoint.status.attemptID, ContainerCheckpoint.status.captureTime, ContainerCheckpoint.status.completionTime, ContainerCheckpoint.status.retainUntil, ContainerCheckpoint.status.archive.reference, ContainerCheckpoint.status.archive.manifestDigest, ContainerCheckpoint.status.archive.digest, ContainerCheckpoint.status.archive.sizeBytes, ContainerCheckpoint.status.summary.image, ContainerCheckpoint.status.summary.runtime and ContainerCheckpoint.status.summary.processCount. Separate staged cleanup state from published data.
- [ ] T006 Implement store types and validation in staging/src/k8s.io/api/checkpoint/v1alpha1/types.go, pkg/apis/checkpoint/types.go and pkg/apis/checkpoint/validation/validation.go per data-model.md for CheckpointStore.spec.endpoint, CheckpointStore.spec.repository, CheckpointStore.spec.caBundle, CheckpointStore.spec.secretRef, CheckpointStore.status.lastProbeTime, CheckpointStore.status.conditions, CheckpointStore.status.observedGeneration, ClusterCheckpointStore.spec.endpoint, ClusterCheckpointStore.spec.repository, ClusterCheckpointStore.spec.caBundle, ClusterCheckpointStore.spec.secretRef, ClusterCheckpointStore.spec.default, ClusterCheckpointStore.spec.pullSecretRef, ClusterCheckpointStore.status.lastProbeTime, ClusterCheckpointStore.status.conditions and ClusterCheckpointStore.status.observedGeneration.
- [ ] T007 Register schemes and conversions in staging/src/k8s.io/api/checkpoint/v1alpha1/register.go, pkg/apis/checkpoint/register.go, pkg/apis/checkpoint/v1alpha1/register.go and pkg/apis/checkpoint/install/install.go. Run make update from Makefile and check client-go clients, informers, apply configurations, OpenAPI and protobuf generation.
- [ ] T008 Wire validated lifetime defaults, shared byte limit, probe interval, directory and restore switch per contracts/interfaces.md through cmd/kube-apiserver/app/options/options.go, cmd/kube-controller-manager/app/options/options.go, pkg/controller/apis/config/types.go, staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go, pkg/kubelet/apis/config/types.go, staging/src/k8s.io/kubelet/config/v1beta1/types.go and pkg/kubelet/apis/config/validation/validation.go. Wire defaults and conversions and verify replica consistency in deployment fixtures.
- [ ] T009 Exercise discovery, codecs, scope, CRUD/watch, apply, patch, status isolation, stale writes, disabled behavior and unchanged nodes/checkpoint access in test/integration/checkpoint/api_test.go.
- [ ] T010 Implement source, purpose and lifetime validation, defaulting and update immutability with mutable labels in pkg/apis/checkpoint/validation/validation.go and pkg/registry/checkpoint/containercheckpoint/strategy.go using data-model.md ContainerCheckpoint.spec.source, ContainerCheckpoint.spec.purpose, ContainerCheckpoint.spec.ttlSecondsAfterCompletion, ContainerCheckpoint.spec.retainUntil and ContainerCheckpoint.spec.retainSeconds.
- [ ] T011 Implement scoped main/status strategies and storage for all resources in pkg/registry/checkpoint/containercheckpoint/storage.go, pkg/registry/checkpoint/checkpointstore/storage.go and pkg/registry/checkpoint/clustercheckpointstore/storage.go. Strip submitted status, guard owner transitions and lifecycle metadata independently of RBAC, enforce UID/version checks and contract error codes.
- [ ] T012 Serialize default admission and stale reservation recovery with an operator Lease in pkg/registry/checkpoint/clustercheckpointstore/default.go and pkg/controller/checkpoint/default.go. Test concurrent writes and uncertain outcomes in test/integration/checkpoint/default_test.go.
- [ ] T013 Register gated REST provider and version defaults in pkg/registry/checkpoint/rest/storage_checkpoint.go, pkg/controlplane/instance.go and pkg/controlplane/apiserver/apis.go. Run T009 with gates on and off.
- [ ] T014 [P] Implement bounded HTTPS OCI streams, approved origins, CA trust, safe redirects, scoped Bearer retry and credential stripping in pkg/checkpoint/registry/client.go per contracts/interfaces.md.
- [ ] T015 [P] Implement bounded tar inspection without extraction for both runtime formats in pkg/checkpoint/registry/archive.go and validate unchanged layer bytes and metadata against fixtures in pkg/checkpoint/registry/archive_test.go.
- [ ] T016 Implement canonical manifest Lease claims, recovery, live pending/deleting reference checks and last-owner election in pkg/controller/checkpoint/claims.go. Protect pinned store location and removal while allowing credential rotation in pkg/registry/checkpoint/checkpointstore/strategy.go and pkg/registry/checkpoint/clustercheckpointstore/strategy.go.

**Checkpoint** Confirm gated API round trips, exclusive defaults and recoverable claims before enabling transfers.

## Phase 3: User Story 1 - Capture and download a running workload (P1, MVP)

**Goal and independent test** Capture a running counter as editor. As viewer verify the downloaded SHA-256 and continued source progress across all supported container categories.

### Tests

- [ ] T017 [P] [US1] Cover source replacement, stopped or missing sources, concurrent captures, restart, oversized and interrupted transfers, missing credentials/default and scratch cleanup in pkg/kubelet/checkpoint/capture_test.go.
- [ ] T018 [P] [US1] Verify the contract role matrix, node selector filtering, stale assignments, archive headers, 403/404/409/502 and truncation in test/integration/checkpoint/access_test.go.
- [ ] T019 [P] [US1] Exercise watch recovery, terminal errors, interrupted and corrupt downloads and existing output preservation in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go.

### Implementation

- [ ] T020 [US1] Pin Pod UID or persist missing-source failure at submission in pkg/registry/checkpoint/containercheckpoint/storage.go per data-model.md ContainerCheckpoint.status.source. Expose exact status.nodeName selection in pkg/registry/checkpoint/containercheckpoint/strategy.go.
- [ ] T021 [US1] Implement view/edit/admin aggregation, operator-only cluster management, unbound checkpoint-responder and least-privilege controller rights in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go.
- [ ] T022 [US1] Restrict node reads, filtered dispatch and status writes to live assignments in plugin/pkg/auth/authorizer/node/graph.go, plugin/pkg/auth/authorizer/node/node_authorizer.go and plugin/pkg/admission/noderestriction/admission.go. Remove obsolete edges.
- [ ] T023 [US1] Register informer queues in cmd/kube-controller-manager/app/checkpoint.go and pkg/controller/checkpoint/controller.go. Index Pod UID, node, store UID and manifest, restore work after leadership changes and bind default repository and running instance in pkg/controller/checkpoint/capture.go.
- [ ] T024 [US1] Implement attempt uploads, unchanged single-layer OCI manifest, separate blob and manifest verification and cancellation in pkg/checkpoint/registry/upload.go using local operator credentials for default node transfers.
- [ ] T025 [US1] Wire assigned watches and startup scavenging in pkg/kubelet/kubelet.go and pkg/kubelet/checkpoint/capture.go. Lock by Pod UID/container through upload, keep contenders Pending, live-check Running identity and Never before CheckpointContainer, use private scratch and clean all exits.
- [ ] T026 [US1] Reconcile attempt IDs and verified commits in pkg/kubelet/checkpoint/capture.go and pkg/controller/checkpoint/capture.go. Persist capture time, staged coordinates and claims before atomic completion, fail ambiguous attempts, emit Captured, Uploaded and CaptureFailed and keep diagnostic sources running.
- [ ] T027 [US1] Install cleanup finalizers in pkg/registry/checkpoint/containercheckpoint/strategy.go and implement completion-based TTL rescheduling, last-manifest deletion, absence success, ArchiveDeleted and durable CleanupPending retries in pkg/controller/checkpoint/cleanup.go. Keep cleanup independent of transfers.
- [ ] T028 [US1] Register authorized archive GET in pkg/registry/checkpoint/rest/storage_checkpoint.go and stream via designated default pull Secret in pkg/registry/checkpoint/containercheckpoint/archive.go per contracts/interfaces.md. Abort truncated streams without exposing redirects or credentials.
- [ ] T029 [US1] Register checkpoint in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and implement namespace-aware create/watch, terminal output and verified private sibling file download with atomic rename and failure cleanup in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go.
- [ ] T030 [US1] Run the independent counter trial with regular, init and ephemeral sources and verify TTL updates, deletion retries and absent manifests in test/e2e/checkpoint/capture.go and test/integration/checkpoint/cleanup_test.go.

## Phase 4: User Story 2 - Exclude sensitive workloads (P1)

**Goal and independent test** Apply Never before submission and during queueing. Every caller and purpose must receive PolicyNever with zero bytes and continued source progress.

- [ ] T031 [P] [US2] Test developer, responder and controller requests across all purposes in test/integration/checkpoint/policy_test.go including migration and privileged callers.
- [ ] T032 [P] [US2] Test queued annotation changes and restart with zero CRI, registry and stop calls in pkg/kubelet/checkpoint/policy_test.go.
- [ ] T033 [US2] Centralize unconditional policy refusal in pkg/checkpoint/policy.go and apply it at dispatch in pkg/controller/checkpoint/capture.go and at every locked pre-CRI check in pkg/kubelet/checkpoint/capture.go. Persist PolicyNever and CaptureFailed without publishing an archive.

## Phase 5: User Story 3 - Promote a warm server (P1)

**Goal and independent test** Restore a staging record across nodes and namespaces. Verify waiting then independent progress for 40 replicas with destination configuration and no cold marker.

- [ ] T034 [P] [US3] Test direct Pods and Deployment, StatefulSet and Job templates through create/update/patch/apply, disabled gates, preserved references, ordinary admission and node unbinding in test/integration/checkpoint/restore_test.go.
- [ ] T035 [P] [US3] Test idempotent RPC retries, unsupported runtime, disabled restore, incompatible layout/image, cache corruption, drift and no create/start fallback in pkg/kubelet/kuberuntime/checkpoint_test.go.
- [ ] T036 [US3] Add and validate restore references in staging/src/k8s.io/api/core/v1/types.go, pkg/apis/core/types.go and pkg/apis/core/validation/validation.go per data-model.md Container.restoreFrom.checkpoint.name, Container.restoreFrom.checkpoint.namespace and Container.image. Reject disabled additions before pruning via pkg/api/pod/util.go and all T034 strategies.
- [ ] T037 [US3] Define RestoreContainer request and running-ID response per contracts/interfaces.md in staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto. Extend staging/src/k8s.io/cri-api/pkg/apis/services.go, staging/src/k8s.io/cri-client/pkg/remote_runtime.go and staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go. Run make update.
- [ ] T038 [US3] Resolve namespace at Pod use and maintain bound-reference named GET edges in plugin/pkg/auth/authorizer/node/graph.go and plugin/pkg/auth/authorizer/node/node_authorizer.go without source permission checks on Pod creators.
- [ ] T039 [US3] Implement UID/digest binding, coalesced downloads, bounded cache, per-use verification, eviction and private writable copies in pkg/kubelet/checkpoint/restore.go.
- [ ] T040 [US3] Requeue unavailable references with ContainerCreating and CheckpointNotReady in pkg/kubelet/kubelet.go. Route exclusively to restore in pkg/kubelet/kuberuntime/kuberuntime_container.go with saved security and layout, destination configs, drift warning and Restored or RestoreFailed events.
- [ ] T041 [US3] Validate actual runtime process, memory, open files, root changes, saved privileges and destination env, volumes and token in test/e2e_node/checkpoint_restore_test.go. Measure all 40 independent replicas and median readiness ≤15 s against 460 s cold in test/e2e/checkpoint/restore.go.

## Phase 6: User Story 4 - Preserve evidence (P1)

**Goal and independent test** Capture as responder for 400 days. Verify identical bytes on day 399 and authorized removal at exact expiry.

- [ ] T042 [P] [US4] Exercise pending protection, admin delete/collection, replace, patch, apply, shortening, concurrent extensions, failed captures and exact expiry with a fake clock in test/integration/checkpoint/hold_test.go.
- [ ] T043 [P] [US4] Cover forensic flag conflicts, 400d parsing, invalid durations and overflow in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/forensic_test.go.
- [ ] T044 [US4] Install forensic-hold at creation and enforce protected writes and deletion across all T042 paths in pkg/registry/checkpoint/containercheckpoint/strategy.go and pkg/registry/checkpoint/containercheckpoint/storage.go per data-model.md ContainerCheckpoint.spec.retainUntil and ContainerCheckpoint.spec.retainSeconds.
- [ ] T045 [US4] Compute evidence deadlines from capture or registration, re-read extensions under optimistic concurrency and release only the hold at expiry or failure without evidence in pkg/controller/checkpoint/hold.go. Verify source continuity and digest through expiry in test/integration/checkpoint/hold_test.go.
- [ ] T046 [US4] Implement --forensic and --retain with 24-hour days and migration exclusion in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go.

## Phase 7: User Story 5 - Diagnose a team registry (P2)

**Goal and independent test** Observe AuthFailed within 60 s, rotate credentials and confirm Ready on the first successful recheck followed by a team upload.

- [ ] T047 [P] [US5] Exercise TLS roots, redirect and challenge trust, token retry, push denial, timeouts and echoed secret redaction with httptest in pkg/checkpoint/registry/probe_test.go.
- [ ] T048 [P] [US5] Verify Secret scope/type, token confinement, proxy fallback, stale assignments and rotation in test/integration/checkpoint/store_test.go.
- [ ] T049 [US5] Implement discovery and push initiation/cancellation with a ten-second total deadline and four sanitized failure classes including URL, HTTP status and redacted first KiB in pkg/checkpoint/registry/probe.go.
- [ ] T050 [US5] Schedule immediate, periodic and Secret/store-triggered checks for both scopes on independent queues in pkg/controller/checkpoint/store.go. Use operator service credentials for cluster probes and cleanup and update readiness and probe time.
- [ ] T051 [US5] Resolve namespace dockerconfigjson credentials for team operations in pkg/checkpoint/registry/credentials.go. Broker short-lived scoped tokens or proxy after live capture/restore checks in pkg/registry/checkpoint/containercheckpoint/transfer.go and wire node consumers in pkg/kubelet/checkpoint/transfer.go.
- [ ] T052 [US5] Connect team repository selection and unique attempt tags in pkg/controller/checkpoint/capture.go, team download in pkg/registry/checkpoint/containercheckpoint/archive.go and --store in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go. Run the correction trial in test/e2e/checkpoint/store.go.

## Phase 8: User Story 6 - Resume a preempted Job (P2)

**Goal and independent test** Simulate 120 seconds of notice. Verify upload before stop and one cross-node replacement with no repeated steps. Failed upload must leave the source running.

- [ ] T053 [P] [US6] Test opt-in, forged and duplicate notices, indexed slots, parallelism, both Job policies, deadlines and restart during replacement in pkg/controller/job/checkpoint_test.go.
- [ ] T054 [P] [US6] Test durable stop intent, restart suppression, Never, timeout and upload failure with fake CRI in pkg/kubelet/checkpoint/migration_test.go.
- [ ] T055 [US6] Extend staging/src/k8s.io/api/batch/v1/types.go, pkg/apis/batch/types.go and pkg/apis/batch/validation/validation.go per data-model.md Job.spec.checkpointOnPreemption and Job.status (source UID, completion index, checkpoint UID/name, deadline and replacement claim). Protect controller ownership in pkg/registry/batch/job/strategy.go and run make update.
- [ ] T056 [US6] Validate the trusted adapter's deadline annotation and restrict mutations including patches in pkg/registry/core/pod/strategy.go per data-model.md Pod.metadata.annotations[checkpoint.k8s.io/preemption-deadline].
- [ ] T057 [US6] Persist stop intent after verified upload, suppress restart of the pinned instance in pkg/kubelet/kuberuntime/kuberuntime_manager.go and recover and confirm stop before completion in pkg/kubelet/checkpoint/migration.go. Reject expired attempts before stop.
- [ ] T058 [US6] Reserve slots and deduplicate migration requests in pkg/controller/job/job_controller.go. Reconcile owner and persisted claim, retire successful source, inject one replacement reference and release failures with reason while respecting Job policies.
- [ ] T059 [US6] Add --migrate to staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and exercise manual migration and the timed Job success and failure trials in test/e2e/checkpoint/migration.go.

## Phase 9: User Story 7 - Import externally prepared state (P2)

**Goal and independent test** Register external state without a Pod, inspect summary and resume known state. Unreadable manifests must fail visibly without a usable reference.

- [ ] T060 [P] [US7] Test traversal, foreign repositories, mutable tags, malformed manifests, size and digest errors and Migration rejection in pkg/controller/checkpoint/import_test.go.
- [ ] T061 [P] [US7] Race pending registrations and simultaneous last deletions across shared imports, holds, outages and leadership changes in test/integration/checkpoint/claims_test.go.
- [ ] T062 [US7] Implement prefix-confined single resolution and independent manifest, layer and summary verification in pkg/checkpoint/registry/import.go per data-model.md ContainerCheckpoint.spec.source.import.storeRef and ContainerCheckpoint.spec.source.import.artifact.
- [ ] T063 [US7] Dispatch imports without node work in pkg/controller/checkpoint/controller.go and implement claim-before-publication, registration-time holds, atomic summary, Imported event and specific failures in pkg/controller/checkpoint/import.go. Reconcile deletion through pkg/controller/checkpoint/cleanup.go without deleting shared layers.
- [ ] T064 [US7] Restore real containerd 2.0+ and CRI-O 1.25+ fixtures, compare process and file state and confirm final unshared manifest removal after TTL in test/e2e/checkpoint/import.go.

## Phase 10: Polish and cross-cutting concerns

- [ ] T065 [P] Instrument bounded-label capture, restore and probe totals, duration and byte histograms per contracts/interfaces.md in pkg/kubelet/metrics/metrics.go and pkg/controller/checkpoint/metrics.go and connect owning paths.
- [ ] T066 [P] Exercise Metadata audit policy for all resource mutations and archive GET including identity, object and outcome in test/integration/checkpoint/audit_test.go. Exclude bodies and credentials and check event redaction.
- [ ] T067 Run make update and make verify via Makefile, inspect generated changes, check staging import boundaries and run affected unit suites, integration tests and component builds in specs/001-container-checkpoint-restore/quickstart.md.
- [ ] T068 Run node and cluster suites from test/e2e_node/checkpoint_restore_test.go and test/e2e/checkpoint/restore.go with the quickstart fixtures. Record SC-01–06 results, metric deltas, trust assumptions, fleet upgrade checks and drain-before-disable procedure in specs/001-container-checkpoint-restore/quickstart.md.

## Dependencies and execution order

Setup → foundation → US1 → US2. US2 unlocks US3, US4 and US5. US3 + US4 → US6. US3 + US4 + US5 → US7. All stories → polish. US6 can use the default store. US7 needs team storage and evidence lifecycle integration. Use numeric order for shared files and serialize generator runs.

### Parallel examples

After setup pair T003 with T004. After T013 pair T014 with T015. Within each story write the following independent tests together before implementation, then run them again at the story checkpoint.

| Story | Parallel work |
|---|---|
| US1 | T017 capture, T018 access, T019 CLI |
| US2 | T031 caller matrix, T032 queue races |
| US3 | T034 admission, T035 runtime |
| US4 | T042 holds, T043 flags |
| US5 | T047 transport, T048 credentials |
| US6 | T053 Job claims, T054 node stop |
| US7 | T060 import validation, T061 shared deletion |

T065 and T066 can proceed together after all stories.

## Implementation strategy

Demonstrate US1 on a disposable default store with the live Never guard in place. Require US2 acceptance before wider use. Add warm restore and forensic protection, then team storage, Job handoff and imports. Validate each phase independently with prepared fixtures. Keep Alpha disabled until compatible runtimes and registry retention are verified. External runtime adapters and registry configuration are deployment dependencies.
