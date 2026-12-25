# Tasks: Container Checkpoint and Restore

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

**Format** Sequential IDs, [P] for independent work within a batch, [USn] for story ownership. Paths start at repository root. Use licensed Go sources, keep staging independent of internal packages and regenerate derived files only with make update.

## Phase 1: Setup (Shared Infrastructure)

**Goal** Establish reproducible runtime and registry fixtures.

- [ ] T001 [P] Define Linux partner fixture requirements and observable resume, environment and entrypoint markers for both runtime families in test/e2e_node/checkpoint_fixture_test.go.
- [ ] T002 [P] Build a disposable TLS registry fixture with mutable tags, upload cancellation, fault injection and request counters in pkg/checkpoint/testing/registry.go.

## Phase 2: Foundational (Blocking Prerequisites)

**Goal** Establish gated types, storage and trust boundaries before any workers run.

- [ ] T003 [P] Register the disabled v1.39 Alpha gate and ContainerCheckpoint dependency in pkg/features/kube_features.go.
- [ ] T004 [P] Define staged checkpoint, list and status types in staging/src/k8s.io/api/checkpoint/v1alpha1/types.go and internal equivalents in pkg/apis/checkpoint/types.go per data-model.md ContainerCheckpoint.spec.source.pod, ContainerCheckpoint.spec.source.import, ContainerCheckpoint.spec.storeName, ContainerCheckpoint.spec.purpose, ContainerCheckpoint.spec.ttlSecondsAfterCompletion, ContainerCheckpoint.spec.retentionSeconds and ContainerCheckpoint.status, ContainerCheckpoint.status.phase, ContainerCheckpoint.status.conditions, ContainerCheckpoint.status.nodeName, ContainerCheckpoint.status.capturedAt, ContainerCheckpoint.status.completedAt, ContainerCheckpoint.status.retainUntil, ContainerCheckpoint.status.archive and ContainerCheckpoint.status.summary.
- [ ] T005 Add both store types and archive descriptors to the same staging/src/k8s.io/api/checkpoint/v1alpha1/types.go and pkg/apis/checkpoint/types.go per data-model.md CheckpointStore.endpoint, CheckpointStore.caBundle, CheckpointStore.secretName, CheckpointStore.status, ClusterCheckpointStore.endpoint, ClusterCheckpointStore.caBundle, ClusterCheckpointStore.pullSecretRef, ClusterCheckpointStore.status, Archive.digest, Archive.sizeBytes and Archive.mediaType.
- [ ] T006 Add destination types in staging/src/k8s.io/api/core/v1/types.go and pkg/apis/core/types.go per data-model.md Container.restoreFrom.checkpoint, Container.restoreFrom.checkpoint.name, Container.restoreFrom.checkpoint.namespace and Container.image.
- [ ] T007 Register group versions, conversions and defaults in staging/src/k8s.io/api/checkpoint/v1alpha1/register.go and pkg/apis/checkpoint/install/install.go, wire generation in hack/update-codegen.sh and run make update for clients, informers, apply, protobuf and OpenAPI.
- [ ] T008 [P] Cover round trips, simultaneous default creation in both orders, invalid unions, stale versions, patch/apply tampering and disabled discovery in test/integration/checkpoint/api_test.go.
- [ ] T009 [P] Exercise the full interfaces.md role matrix, status ownership, revoked node relationships, gate skew and legacy nodes/checkpoint isolation in test/integration/checkpoint/access_test.go.
- [ ] T010 Implement model validation, lifetime defaults, immutable bindings, allowed labels and protected finalizers across write modes in pkg/apis/checkpoint/validation/validation.go and pkg/registry/checkpoint/strategy.go.
- [ ] T011 Wire gated CRUD, watch, status, discovery and singleton default storage in pkg/registry/checkpoint/rest/storage_checkpoint.go and pkg/controlplane/instance.go with Invalid, Conflict and Forbidden responses.
- [ ] T012 Implement versioned store bindings and durable resource-version guarded instance claims, transfer intents, canonical archive owners and deletion fences in pkg/registry/checkpoint/index.go. Retain referenced configurations and credentials by reference through cleanup.
- [ ] T013 Install scoped aggregate roles, responder role with Pod get and dedicated controller grants in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Reserve cluster stores for operators and separate status and cleanup authority.
- [ ] T014 Add live assignment and local or foreign Pod reference edges and revocation in plugin/pkg/auth/authorizer/node/graph.go and plugin/pkg/auth/authorizer/node/node_authorizer.go. Limit node progress writes to bound instances in plugin/pkg/admission/noderestriction/admission.go without broad Secret or list rights.
- [ ] T015 Reject new disabled restore intent before pruning while preserving stored fields on updates for Pods and templates in pkg/api/pod/util.go and pkg/apis/core/validation/validation.go. Fail closed on disabled nodes in pkg/kubelet/kuberuntime/kuberuntime_container.go.
- [ ] T016 Wire positive probe interval, TTL and hold defaults, consistent maximum bytes and local restore switch in cmd/kube-controller-manager/app/options/checkpoint.go, cmd/kube-apiserver/app/options/options.go and staging/src/k8s.io/kubelet/config/v1beta1/types.go with internal config, validation and generation. Preserve checkpoint directory defaults.

**Checkpoint** Verify T008–T009 and absence of new operations with gates off.

## Phase 3: User Story 1 - Capture and download running state (P1, MVP)

**Independent test** An editor captures one of two containers. Both keep running and a read-only viewer verifies the selected logs and digest.

### Tests

- [ ] T017 [P] [US1] Cover dispatch authentication, queued instance races, interrupted publication, oversize cleanup, restart recovery, mutable seven-day TTL and last-owner deletion with fake clocks in pkg/controller/checkpoint/capture_test.go.
- [ ] T018 [P] [US1] Exercise archive HTTP status, headers, truncation, credential isolation and audit records in test/integration/checkpoint/archive_test.go.
- [ ] T019 [P] [US1] Test CLI creation, digest and length mismatches, interrupted writes and preservation of existing output in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go.

### Implementation

- [ ] T020 [US1] Bind running regular, init or ephemeral sources and resolved store revision at submission without source ownership in pkg/registry/checkpoint/strategy.go per data-model.md ContainerCheckpoint.metadata.uid and ContainerCheckpoint.spec.source.pod, ContainerCheckpoint.spec.source.pod.name and ContainerCheckpoint.spec.source.pod.containerName. Derive default namespace/name repository paths.
- [ ] T021 [US1] Stream bounded unchanged single-layer OCI archives with SHA-256, distinct manifest and tar digests, verified publication and digest deletion in pkg/checkpoint/registry.go using approved HTTPS destinations and vendored descriptors.
- [ ] T022 [US1] Implement server-derived, assignment-checked internal PUT and Completed archive GET per interfaces.md in pkg/registry/checkpoint/archive.go. Use operator pull credentials for downloads, sanitize upstream errors and abort partial streams.
- [ ] T023 [US1] Extend staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto with local inspection and settings summary, update staging/src/k8s.io/cri-api/pkg/apis/services.go, client and fakes, then run make update.
- [ ] T024 [US1] Register gated workers in cmd/kube-controller-manager/app/checkpoint.go and reconcile Pending claims, live identity/store checks, authenticated UID dispatch, progress, terminal conditions and interrupted intents in pkg/controller/checkpoint/capture.go.
- [ ] T025 [US1] Authorize a separate controller-only POST in pkg/kubelet/server/server.go and pkg/kubelet/server/auth.go. Fetch authoritative bindings and reject stale or mismatched assignments.
- [ ] T026 [US1] Implement leave-running CRI capture, final live identity and Never check, private bounded staging, inspection, durable upload intent, node-authenticated default publication and progress reporting in pkg/kubelet/kuberuntime/checkpoint.go. Sweep abandoned files on startup and clean every exit.
- [ ] T027 [US1] Commit verified claims before completion and reconcile current TTL, explicit deletion, shared owners, fenced retries and confirmed absence before finalizer release in pkg/controller/checkpoint/cleanup.go using separate operator deletion rights.
- [ ] T028 [US1] Register generated-name capture and status-first download in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go. Verify full private sibling output before close and atomic rename, discard failures and restart at byte zero.

## Phase 4: User Story 2 - Protect excluded workloads (P1)

**Independent test** Exercise each requester and purpose with immediate and queued Never. Expect PolicyNever, a running source and zero CRI calls or registry writes.

### Tests

- [ ] T029 [P] [US2] Cover editor, responder and Job requests including policy changes while queued in pkg/controller/checkpoint/policy_test.go.
- [ ] T030 [P] [US2] Inject policy changes after dispatch and count capture calls and staged bytes in pkg/kubelet/kuberuntime/checkpoint_test.go.

### Implementation

- [ ] T031 [US2] Centralize live policy and distinct missing, stopped and replaced identity failures in pkg/checkpoint/policy.go. Invoke on every dequeue in pkg/controller/checkpoint/capture.go.
- [ ] T032 [US2] Apply the shared check immediately before every new CRI capture in pkg/kubelet/kuberuntime/checkpoint.go and propagate PolicyNever without retry or migration stop.

## Phase 5: User Story 3 - Preserve forensic evidence (P1)

**Independent test** A responder retrieves identical evidence through 400 simulated days and an extension. Pending deletion completes only at the revised deadline.

### Tests

- [ ] T033 [P] [US3] Race deletion, hold stripping, shortening, extension and stale status against expiry and failed uploads in pkg/controller/checkpoint/retention_test.go.
- [ ] T034 [P] [US3] Test responder access, protected metadata and held downloads across namespaces in test/integration/checkpoint/forensic_test.go.

### Implementation

- [ ] T035 [US3] Install provisional forensic-hold before dispatch in pkg/registry/checkpoint/strategy.go and enforce extension-only updates per data-model.md ContainerCheckpoint.spec.retentionSeconds.
- [ ] T036 [US3] Reconcile capture-relative retainUntil from latest spec with an injectable clock in pkg/controller/checkpoint/retention.go. Preserve readable pending deletions, verify absent evidence before early failure release and resume cleanup at expiry.
- [ ] T037 [US3] Add --forensic and --retain parsing, positive days or whole-second durations, overflow and conflict handling in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go.

## Phase 6: User Story 4 - Promote a warm release (P1)

**Independent test** Resume 40 production replicas from staging with independent offsets, correct marker, destination mounts, environment and token. Require median Ready below 30 seconds versus 460 cold.

### Tests

- [ ] T038 [P] [US4] Exercise direct Pods and Deployment, StatefulSet and Job templates, ordinary admission, foreign references without read grants and invalid placements in test/integration/checkpoint/restore_test.go.
- [ ] T039 [P] [US4] Test waiting and retry, cache corruption, missing remote data, opt-out, incompatible plugins, layout and idempotent CRI retries with zero normal starts in pkg/kubelet/kuberuntime/restore_test.go.

### Implementation

- [ ] T040 [US4] Validate regular-container references and image requirements across templates in pkg/apis/core/validation/validation.go per data-model.md Container.restoreFrom.checkpoint. Preserve ordinary scheduling and Pod-create authorization.
- [ ] T041 [US4] Add RestoreContainer request, idempotent attempt identity, running ID and settings differences per interfaces.md in staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto and update interfaces, fakes and staging/src/k8s.io/cri-client/pkg/remote_runtime.go via source edits and make update.
- [ ] T042 [US4] Resolve namespace at Pod use, pin UID and digest per attempt and back off with ContainerCreating/CheckpointNotReady in pkg/kubelet/kuberuntime/restore.go. Check remote availability, coalesce downloads, hash every read and isolate writable copies.
- [ ] T043 [US4] Branch after sandbox, image and volume preparation in pkg/kubelet/kuberuntime/kuberuntime_container.go. Pass destination configuration, preserve recorded process and security settings, warn on differences and bypass CreateContainer and StartContainer even on RestoreFailed.
- [ ] T044 [US4] Prove runtime partner semantics including process tree, open files, recorded privileges and destination inputs in test/e2e_node/checkpoint_restore_test.go and measure the SC-02 Deployment drill in test/e2e/apps/checkpoint_restore.go.

## Phase 7: User Story 5 - Recover a preempted Job (P2)

**Independent test** Give a trainer 120 seconds of notice. Verify upload before stop and cross-node continuation at the saved step. Repeat with upload failure and no opt-in.

### Tests

- [ ] T045 [P] [US5] Test duplicate signals, expired notices, indexed and parallel replacements, controller restart and failed uploads in pkg/controller/job/checkpoint_test.go.
- [ ] T046 [P] [US5] Test trusted notice writers and manual migration flag conflicts in test/integration/checkpoint/migration_test.go using the matching CLI.

### Implementation

- [ ] T047 [US5] Validate migrate-container and trusted RFC3339 preemption-deadline writes in pkg/registry/batch/job/strategy.go and pkg/registry/core/pod/strategy.go. Add --migrate in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go.
- [ ] T048 [US5] Deduplicate advance notices and PreemptionByScheduler, persist one Migration per slot in pkg/controller/job/checkpoint.go per data-model.md Job.jobUID, Job.sourcePodUID, Job.container, Job.completionIndex and Job.checkpointUID.
- [ ] T049 [US5] Coordinate published-only stop, uncertain stop retries against the original ID and restart suppression through source deletion in pkg/kubelet/kuberuntime/checkpoint.go and pkg/controller/checkpoint/capture.go. Confirm termination before completion.
- [ ] T050 [US5] Inject only Completed references into replacement copies after termination in pkg/controller/job/job_controller.go. Consume associations after observed creation and retain ordinary eviction recovery on failure. Exercise SC-03 in test/e2e/apps/checkpoint_job.go.

## Phase 8: User Story 6 - Diagnose a team registry (P2)

**Independent test** Observe redacted AuthFailed within one minute, rotate credentials in place and verify Ready and team upload on the next successful cycle.

### Tests

- [ ] T051 [P] [US6] Simulate untrusted roots, redirects, bearer retries, denied push, timeout and sensitive responses in pkg/checkpoint/probe_test.go.
- [ ] T052 [P] [US6] Verify credential isolation, Secret rotation and team PUT and GET authorization in test/integration/checkpoint/store_test.go.

### Implementation

- [ ] T053 [US6] Implement bounded HTTPS redirects with cross-origin credential stripping, approved bearer realms, custom or system roots and push initiation/cancellation in pkg/checkpoint/probe.go. Share transport safeguards with pkg/checkpoint/registry.go.
- [ ] T054 [US6] Resolve fresh local dockerconfigjson credentials for team broker reads and writes in pkg/registry/checkpoint/archive.go and route team transfers through it in pkg/kubelet/kuberuntime/checkpoint.go.
- [ ] T055 [US6] Probe both store kinds on creation and every configured cycle with a 10-second deadline in pkg/controller/checkpoint/store.go. Publish Ready, lastProbeTime and all five plan reasons with sanitized URL, status and safe first KiB, clearing failures on recovery.

## Phase 9: User Story 7 - Reuse externally prepared state (P2)

**Independent test** Register and resume containerd 2.0+ and CRI-O 1.25+ fixtures without source Pods. Invalid manifests never become usable and corrupted bytes never cold-start.

### Tests

- [ ] T056 [P] [US7] Exercise tag movement, malformed descriptors, absent layers, size mismatch and deleting-owner races in pkg/controller/checkpoint/import_test.go.
- [ ] T057 [P] [US7] Exercise both external samples, corrupted cache and unsupported plugins with entrypoint counters in test/e2e_node/checkpoint_import_test.go.

### Implementation

- [ ] T058 [US7] Resolve repository-relative tags once and validate OCI artifact type, manifest hash, single tar descriptor, layer existence and size in pkg/checkpoint/manifest.go. Extract optional annotations per data-model.md ContainerCheckpoint.spec.source.import.
- [ ] T059 [US7] Register without node dispatch in pkg/controller/checkpoint/import.go using scoped registry access. Revalidate after deletion fences, persist canonical claim before registration-time completion, surface safe failure reasons and include imports in shared cleanup.

## Phase 10: Polish & Cross-Cutting Concerns

**Goal** Verify operational safety and all seven outcomes before rollout.

- [ ] T060 [P] Register Alpha purpose/result counters, restore and probe results, duration and byte histograms without object labels in pkg/checkpoint/metrics.go and instrument controller and kubelet transitions.
- [ ] T061 [P] Assert all FR-29 checkpoint and Pod events, ordinary audit coverage and absence of credentials or bodies in test/integration/checkpoint/observability_test.go.
- [ ] T062 Emit Captured, Uploaded, CaptureFailed, Imported and ArchiveDeleted from pkg/controller/checkpoint/capture.go, pkg/controller/checkpoint/import.go and pkg/controller/checkpoint/cleanup.go and Restored, RestoreFailed and RestoreSettingsDiffer from pkg/kubelet/kuberuntime/restore.go at transitions.
- [ ] T063 Exercise shared imported and held ownership, transient registry deletion and zero orphan manifests in test/integration/checkpoint/cleanup_test.go.
- [ ] T064 Run make update and the package, integration, node and cluster drills in specs/001-container-checkpoint-restore/quickstart.md. Record SC-01 through SC-07 results, partner prerequisites, upgraded-node-first enablement, access risks and drain-before-rollback instructions there.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US3, US4, US6}. US2 + US4 → US5. US4 + US6 → US7. All stories → polish.

Use the listed priority order for delivery. Test each story with fixtures for later producers. Start with contract tests, implement in ID order and rerun the independent check. Serialize changes to shared strategy, runtime, CLI and generated files.

## Parallel Examples

| Story | Concurrent work after prerequisites |
|---|---|
| US1 | T017 controller, T018 HTTP and T019 CLI |
| US2 | T029 queue and T030 node |
| US3 | T033 clock and T034 access |
| US4 | T038 admission and T039 runtime |
| US5 | T045 replacement and T046 notice |
| US6 | T051 transport and T052 credentials |
| US7 | T056 registration and T057 runtime fixtures |

## Implementation Strategy

Use phases 1–3 as an isolated default-store diagnostic MVP. Keep the gate off outside fixtures until the exclusion, retention, transport and partner checks pass. Deliver each subsequent story against its independent test. Split test work by the table above and integrate shared files in phase order. Run the complete validation guide before enabling workloads.
