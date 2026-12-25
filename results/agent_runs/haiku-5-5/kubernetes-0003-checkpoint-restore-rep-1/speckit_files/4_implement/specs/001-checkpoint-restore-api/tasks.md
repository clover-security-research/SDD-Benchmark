# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-checkpoint-restore-api/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, node-cri.md, operations.md), quickstart.md

**Tests**: Included. plan.md makes integration tests, node e2e tests, and cluster e2e tests exit criteria for each delivery phase (see Notes). Each test task targets a spec FR or SC, not coverage.

**Organization**: Tasks are grouped by user story (spec.md priority order: P1 stories first, then P2, then P3) so each story can be implemented and tested independently. Phases map to plan.md delivery phases P0 to P7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Include exact file paths in descriptions
- `data-model.md` field citations use the form `data-model.md` `Entity.field`

## Path Conventions

Kubernetes in-tree layout (see plan.md "Source Code"):

- API types: `staging/src/k8s.io/api/`, `staging/src/k8s.io/kubectl/`
- Server and controllers: `pkg/apis/`, `pkg/registry/`, `pkg/controller/`, `pkg/kubelet/`, `plugin/pkg/`, `cmd/kube-controller-manager/`
- Tests: co-located `*_test.go`, `test/integration/checkpoint/`, `test/e2e_node/`, `test/e2e/checkpoint/`
- Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto` regeneration, clients, openapi) are produced by `make update` and never hand-edited (AGENTS.md)
- `go.mod`, `go.sum`, and `vendor/` change only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`

---

## Phase 1: Setup (Spikes and Decisions)

**Purpose**: Resolve the spikes that plan.md says must finish before implementation. Results are written into research.md, so later tasks cite them. No production code is written in this phase.

- [X] T001 Spike S1: verify containerd 2.x `CheckpointPod` and `RestorePod` with single-container selection, that the captured container keeps running, and how sidecars that are not in the checkpoint behave on restore; record the result and any change to D4 and D9 in specs/001-checkpoint-restore-api/research.md
- [X] T002 [P] Spike S2: compare candidate OCI registry clients (candidate `github.com/google/go-containerregistry`) for license, vendor size, redirect handling, token flow, and range reads; record the chosen module and version, and the final `mediaType` for archives, in specs/001-checkpoint-restore-api/research.md under D5, D6, and D11
- [X] T003 [P] Spike S3: read the graph builder and rules in plugin/pkg/auth/authorizer/node/ and record how a Secret read can be scoped to checkpoints and Pods bound to one node; record the result in specs/001-checkpoint-restore-api/research.md under D5
- [X] T004 Decide and record the kubelet default-store credentials source (a kubelet flag pointing to a dockerconfigjson file, read only for checkpoints assigned to the node) and the default-store configuration for the API server and controller manager, in specs/001-checkpoint-restore-api/research.md under D5 (depends on T001 to T003)

**Checkpoint**: Spike results and decisions recorded. Implementation may start.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared API surface, gate, generated code, registry storage, RBAC aggregation, kubelet CRI wiring, and the registry client dependency. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add the `ContainerCheckpointAPI` alpha feature gate (version 1.38, default false) in pkg/features/kube_features.go (FR-042, `contracts/operations.md` configuration table)
- [X] T006 Define the external `checkpoint.k8s.io/v1alpha1` types for `ContainerCheckpoint`, `CheckpointStore`, and `ClusterCheckpointStore` in staging/src/k8s.io/api/checkpoint/v1alpha1/types.go, covering `data-model.md` `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.retention`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.reason`, `ContainerCheckpoint.status.archive`, `ContainerCheckpoint.status.summary`, `ContainerCheckpoint.status.automaticDeletionAt`, `ContainerCheckpoint.status.conditions`, `CheckpointStore.spec.registry`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef`, `CheckpointStore.spec.caBundle`, `CheckpointStore.status.conditions[type=Ready]`, and `ClusterCheckpointStore.spec.default`; use the wire names in `contracts/api.md`
- [X] T007 [P] Add group registration in staging/src/k8s.io/api/checkpoint/v1alpha1/register.go and doc.go (the `storagemigration` group is the layout precedent)
- [X] T008 Add the `ContainerRestoreFrom` type (`name` required, `namespace` optional) and the `Container.RestoreFrom` field with `+featureGate=ContainerCheckpointAPI` in staging/src/k8s.io/api/core/v1/types.go, citing `data-model.md` `Restore reference.name` and `Restore reference.namespace`; the field doc comment states that sockets and volume contents are not restored (spec Assumptions)
- [X] T009 [P] Add internal types in pkg/apis/checkpoint/types.go, register.go, and doc.go, mirroring the external types from T006
- [X] T010 [P] Add the install hook in pkg/apis/checkpoint/install/install.go and the v1alpha1 register and defaults stubs in pkg/apis/checkpoint/v1alpha1/register.go and pkg/apis/checkpoint/v1alpha1/defaults.go
- [X] T011 Add the new group to the codegen group list in hack/lib/init.sh (precedent: line ~115 for `storagemigration`), then run `make update` to generate deepcopy, conversion, protobuf, openapi, clientsets, applyconfigurations, informers, and listers under staging/src/k8s.io/ and pkg/apis/checkpoint/ (depends on T006 to T010)
- [X] T012 Implement declarative and handwritten validation in pkg/apis/checkpoint/validation/validation.go: `source` names exactly one of `podContainer` or `importRef` (`data-model.md` `ContainerCheckpoint.spec.source`); `purpose` is required for `podContainer` and forbidden for `importRef` (`data-model.md` `ContainerCheckpoint.spec.purpose`); `storeRef.kind` is `CheckpointStore` or `ClusterCheckpointStore` (`data-model.md` `ContainerCheckpoint.spec.storeRef`); `registry` and `repository` are required and `repository` is a valid OCI path (`data-model.md` `CheckpointStore.spec.registry`, `CheckpointStore.spec.repository`); `credentialsSecretRef` names a Secret in the same namespace (`data-model.md` `CheckpointStore.spec.credentialsSecretRef`); each message names the field and the rule (contracts/api.md error contract)
- [X] T013 [P] Add restore reference validation in pkg/apis/core/validation/validation.go: `restoreFrom.name` is required; a restoring container must set `image` (FR-028); cross-namespace references are not checked (FR-030, D10); citing `data-model.md` `Restore reference.name` and `Restore reference.namespace`
- [X] T014 [P] Drop `restoreFrom` from Pods and Pod templates when the gate is off in pkg/api/pod/util.go (FR-042, D13), with unit tests in pkg/api/pod/util_test.go
- [X] T015 Add the `ContainerCheckpoint` REST storage with `status` and `archive` subresource wiring in pkg/registry/checkpoint/containercheckpoint/storage.go and pkg/registry/checkpoint/rest/storage_checkpoint.go, and install the group in the kube-apiserver through pkg/controlplane/
- [X] T016 Implement the `ContainerCheckpoint` registry strategy in pkg/registry/checkpoint/containercheckpoint/strategy.go: `spec` is immutable after create except `automaticDeletionAt` and `retention` (FR-025); `status.archive` cannot change once set, so the digest is fixed for life (FR-026, `data-model.md` `ContainerCheckpoint.status.archive`)
- [X] T017 [P] Implement the `CheckpointStore` registry in pkg/registry/checkpoint/checkpointstore/strategy.go and storage.go (namespace-scoped, status subresource)
- [X] T018 [P] Implement the `ClusterCheckpointStore` registry in pkg/registry/checkpoint/clustercheckpointstore/strategy.go and storage.go, with default uniqueness across objects by ResourceVersion compare on the current default (FR-013, `data-model.md` `ClusterCheckpointStore.spec.default`)
- [X] T019 Add aggregated RBAC for `view`, `edit`, and `admin` in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go using the `aggregate-to-*` labels (FR-037, FR-038, FR-039, `contracts/operations.md` RBAC table); `edit` gets no store writes
- [X] T020 Add a role review test in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go asserting that no role added by this feature grants `nodes`, `nodes/proxy`, `nodes/checkpoint`, `pods/exec`, or DaemonSet access (FR-041, SC-009)
- [X] T021 Add audit policy rules for the new resources and an audit level for `containercheckpoints/archive` reads in cluster/gce/gci/configure-helper.sh, with coverage in cluster/gce/gci/audit_policy_test.go (FR-046)
- [X] T022 Add `CheckpointPod` and `RestorePod` to the kubelet runtime interface in pkg/kubelet/container/runtime.go, and implement them in pkg/kubelet/kuberuntime/ on top of the existing cri-client methods (cri-api already defines both)
- [X] T023 [P] Add the kubelet checkpoint package and path helpers in pkg/kubelet/checkpoint/paths.go: `<kubelet-root>/checkpoints/staging/<uid>` and `<kubelet-root>/checkpoints/cache/<digest>`, both created with mode 0700 and owned by the kubelet (`contracts/node-cri.md` capture flow step 3, cache rules)
- [X] T024 Pin the chosen OCI registry client from T002 with `hack/pin-dependency.sh`, then run `hack/update-vendor.sh`; this changes go.mod, go.sum, and vendor/ only through those scripts (plan.md Technical Context; AGENTS.md)

**Checkpoint**: The group, gate, types, validation, registry strategies, RBAC aggregation, kubelet runtime wiring, and client dependency are in place. User stories can begin.

---

## Phase 3: User Story 1 - Capture a running container without node access (Priority: P1) 🎯 MVP

**Goal**: A namespace user with `edit` creates a `ContainerCheckpoint` for a running container, the kubelet captures it non-disruptively and pushes it to the default store or a named store, and the object reaches `Completed` with node, capture time, archive reference, digest, size, and summary recorded.

**Independent Test**: As a user with `edit` in a namespace and no node access, create a checkpoint of a running container. Verify it reaches `Completed`, the container's process keeps running with the same process identifiers, and the archive digest matches `status.archive.digest`.

### Tests for User Story 1

> **NOTE: Write these tests first and confirm they fail before implementation**

- [X] T025 [P] [US1] Integration test in test/integration/checkpoint/capture_validation_test.go: a create on a Pod that is not `Running` fails with a message naming the phase; a create naming an unknown container fails with a message listing the containers in the Pod (FR-002, `contracts/api.md` validation table)
- [X] T026 [P] [US1] Unit test in pkg/kubelet/checkpoint/capture_test.go for the capture sequence in `contracts/node-cri.md` (re-read Pod, staging dir, `CheckpointPod` with `container_ids` set to the target, size check, push, status, staging cleanup) using a fake runtime and fake registry
- [X] T027 [P] [US1] Node e2e test in test/e2e_node/checkpoint_restore.go for capture to `Completed` with digest match and unchanged process identity (FR-003, SC-001)

### Implementation for User Story 1

- [X] T028 [P] [US1] Create-time admission for `Running` Pod and container existence in plugin/pkg/admission/checkpoint/policy/admission.go (FR-001, FR-002), with unit tests in plugin/pkg/admission/checkpoint/policy/admission_test.go
- [X] T029 [US1] Implement the capture flow in pkg/kubelet/checkpoint/capture.go steps 1, 3, 4, 5, and 8 of `contracts/node-cri.md`: Pod and container re-read (`PodGone`, `ContainerRestarted`), staging directory, `CheckpointPod` with the single target container, archive size check against the limit (`ArchiveTooLarge`), and staging cleanup (depends on T022, T023)
- [ ] T030 [P] [US1] Factor the shared capture helper out of the node endpoint in pkg/kubelet/server/server.go so the node endpoint and the new path share the runtime call, with no change to the endpoint's behavior (FR-042, SC-010, `plan.md` Structure Decision)
- [X] T031 [US1] Implement the registry push in pkg/kubelet/checkpoint/transfer.go using the pinned OCI client (depends on T024); for a namespace store, read the credentials Secret through the scoped rule from US4; for the default store, use the kubelet credentials source from T004
- [X] T032 [P] [US1] Implement status updates in pkg/kubelet/checkpoint/status.go that set `Capturing`, `Uploading`, and `Completed`, and record `nodeName`, `captureTime`, `archive` (reference, digest, sizeBytes, mediaType), and `summary` (image, runtimeVersion, processCount) per `data-model.md` `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.archive`, and `ContainerCheckpoint.status.summary` (FR-008)
- [X] T033 [US1] Record failure reasons on the checkpoint in pkg/kubelet/checkpoint/status.go: `RuntimeUnsupported` on `Unimplemented`, `CaptureFailed`, `UploadFailed`, and `ArchiveTooLarge` with size and limit in the message, citing `data-model.md` `ContainerCheckpoint.status.reason` and `ContainerCheckpoint.status.message` (contracts/node-cri.md step 4 and 5)
- [X] T034 [US1] Implement the per-container queue in pkg/controller/checkpoint/controller.go: one `Capturing` checkpoint per container, later ones wait in `Pending` (FR-006, `data-model.md` indexes by `(namespace, source.podName, source.containerName)`), assign `nodeName`, and dispatch to the node
- [X] T035 [US1] Register the lifecycle controller in cmd/kube-controller-manager/names/controller_names.go and cmd/kube-controller-manager/app/controllermanager.go
- [ ] T036 [US1] Add the default-store and archive-size flags in cmd/kubelet/app/options/ and pkg/kubelet/apis/config/ (`--checkpoint-max-archive-size`, default 64 GiB, FR-043), and the capture timeout flag `--checkpoint-capture-timeout` from `contracts/operations.md`
- [X] T037 [P] [US1] Emit events `CaptureStarted`, `CaptureCompleted`, `UploadStarted`, `UploadCompleted`, and `CaptureFailed` on the checkpoint in pkg/kubelet/checkpoint/events.go (FR-044, `contracts/operations.md` events table)
- [X] T038 [P] [US1] Add capture counters and histograms `kubelet_checkpoint_capture_total` and `kubelet_checkpoint_capture_duration_seconds` with `purpose` and `result` labels in pkg/kubelet/metrics/metrics.go (FR-045)
- [X] T039 [US1] Cancel an in-flight capture on deletion: the controller sets the deletion timestamp, the kubelet cancels the `CheckpointPod` context, removes staging, and pushes nothing (spec edge case; `contracts/node-cri.md` deletion-while-capturing)

**Checkpoint**: User Story 1 works end to end without node access. This is the MVP.

---

## Phase 4: User Story 2 - Restore a checkpoint into a new Pod, including across namespaces (Priority: P1)

**Goal**: A Pod names a `Completed` checkpoint in `restoreFrom`, possibly in another namespace. The kubelet fetches the archive once per digest, restores through CRI `RestorePod`, and starts the container from the archive. It never starts cold on a failure.

**Independent Test**: Capture a warmed container in namespace A, create a Pod in namespace B that names it. Verify the container starts from the archive and the process state matches the capture. Verify a second Pod on the same node reuses the cache.

### Tests for User Story 2

- [X] T040 [P] [US2] Integration test in test/integration/checkpoint/restore_api_test.go: a Pod naming a missing checkpoint is accepted; a Pod naming a checkpoint in another namespace is accepted with no admission check (FR-030, D10); `restoreFrom` is dropped when the gate is off (FR-042)
- [X] T041 [P] [US2] Unit test in pkg/kubelet/checkpoint/cache_test.go: a single fetch for concurrent Pods with the same digest (singleflight), digest verified on write, partial file deleted on mismatch, and entries unused for 24 hours removed (`contracts/node-cri.md` cache rules; FR-034)
- [X] T042 [P] [US2] Unit test in pkg/kubelet/checkpoint/restore_test.go for the restore sequence: `CheckpointNotReady` wait, `container_configs` built from the restoring Pod spec, `RestorePod`, `StartContainer` on returned IDs, and no cold start on error (FR-029, FR-033)
- [X] T043 [P] [US2] Node e2e test in test/e2e_node/checkpoint_restore.go for restore from a checkpoint in another namespace, cache hit on the second Pod, and `RestoreSettingsDiffer` on a differing security context (SC-002, SC-003, FR-031, FR-034)

### Implementation for User Story 2

- [X] T044 [US2] Implement the digest-keyed cache in pkg/kubelet/checkpoint/cache.go: singleflight fetch, digest verification at write time, and garbage collection after 24 hours unused and not referenced by a Pod on the node (FR-034, `contracts/node-cri.md` cache rules)
- [X] T045 [US2] Implement pull-by-digest in pkg/kubelet/checkpoint/transfer.go using the pinned OCI client, verifying the digest after fetch and reporting expected and actual digests on mismatch (`contracts/node-cri.md` restore flow step 2; depends on T031)
- [X] T046 [US2] Implement the restore sequence in pkg/kubelet/checkpoint/restore.go: resolve the referenced `ContainerCheckpoint` (namespace defaults to the Pod's), wait with `CheckpointNotReady` while it is not `Completed`, call `RestorePod`, then `StartContainer` (FR-028, FR-029; citing `data-model.md` `Restore reference.namespace`)
- [X] T047 [US2] Build `container_configs` from the restoring Pod spec for environment, volumes, and service account token, so none of them come from the archive, in pkg/kubelet/checkpoint/restore.go (FR-032)
- [X] T048 [US2] Add the restore branch to `SyncPod` in pkg/kubelet/kuberuntime/kuberuntime_manager.go, and start remaining containers in the restored sandbox through the normal path (depends on T046; S1 decides the sidecar handling)
- [X] T049 [US2] Implement the S1-decided sidecar policy: if the runtime cannot add containers to a restored sandbox, refuse restoring Pods that have containers outside the checkpoint at admission in plugin/pkg/admission/checkpoint/policy/admission.go with a message naming the containers (`contracts/node-cri.md` sidecars paragraph)
- [ ] T050 [US2] Surface `CheckpointNotReady` in the container status reason in pkg/kubelet/kubelet_pods.go (or the status file that builds container reasons), with a message naming the checkpoint and its phase (`contracts/node-cri.md` errors table)
- [X] T051 [US2] Re-sync restoring Pods when the referenced `ContainerCheckpoint` changes by adding an informer event handler in pkg/kubelet/kubelet.go
- [ ] T052 [US2] Emit `RestoreSettingsDiffer` when the restoring security context differs from the archive, without rejecting the Pod, in pkg/kubelet/checkpoint/restore.go (FR-031)
- [X] T053 [US2] Set `RestoreFailed` for runtime mismatch, missing plugin, and corrupt archive, naming both runtime versions on mismatch, and never fall back to a cold start, in pkg/kubelet/checkpoint/restore.go (FR-033, `contracts/node-cri.md` errors table)
- [X] T054 [P] [US2] Emit `Restored`, `RestoreFailed`, and `RestoreSettingsDiffer` events on the restoring Pod in pkg/kubelet/checkpoint/events.go (FR-044)
- [X] T055 [P] [US2] Add `kubelet_checkpoint_restore_total`, `kubelet_checkpoint_restore_duration_seconds`, and `kubelet_checkpoint_cache_fetch_total` in pkg/kubelet/metrics/metrics.go (FR-045)
- [X] T056 [P] [US2] Add the restore timeout flag `--checkpoint-restore-timeout` (default 5 minutes) in cmd/kubelet/app/options/ and pkg/kubelet/apis/config/ (`contracts/operations.md`)
- [X] T057 [P] [US2] Add field documentation on `Container.RestoreFrom` in staging/src/k8s.io/api/core/v1/types.go stating that live TCP connections are not restored and volumes are reattached or recreated (spec Assumptions); this is the restore documentation the spec requires

**Checkpoint**: User Stories 1 and 2 work together: capture then restore, across namespaces.

---

## Phase 5: User Story 3 - Opt-out workloads are never captured (Priority: P1)

**Goal**: A Pod with `checkpoint.k8s.io/policy: Never` cannot be captured by anyone, including controllers and responders. The refusal is enforced at create time, before dispatch, and again in the kubelet before any byte is written.

**Independent Test**: Mark a Pod with the opt-out annotation. Attempt a diagnostic capture as a developer, a forensic capture as a responder, and a migration capture as a controller. Verify each fails with `PolicyNever` and nothing is written to a store or the node.

### Tests for User Story 3

- [X] T058 [P] [US3] Integration test in test/integration/checkpoint/policy_test.go for a create on an opt-out Pod with purpose `Diagnostic`, `Forensic`, and `Migration`, each refused with 403 and reason `PolicyNever` (FR-005, SC-004)
- [X] T059 [P] [US3] Unit test in pkg/kubelet/checkpoint/capture_test.go for the annotation added mid-capture: the kubelet refuses before the push, writes nothing, and sets `PolicyNever` (FR-005, D8, spec Assumptions "Opt-out re-check during capture")

### Implementation for User Story 3

- [X] T060 [US3] Add the `PolicyNever` create-time refusal (403, message naming the Pod and annotation) in plugin/pkg/admission/checkpoint/policy/admission.go for every purpose and requester (`data-model.md` `ContainerCheckpoint.status.reason`, `contracts/api.md` validation table)
- [X] T061 [US3] Add the controller's pre-dispatch opt-out check in pkg/controller/checkpoint/controller.go, setting `Failed` with `PolicyNever` before the node sees the checkpoint (D8)
- [X] T062 [US3] Add the kubelet's re-check at the start of capture and again just before the push in pkg/kubelet/checkpoint/capture.go, setting `Failed` with `PolicyNever` (`contracts/node-cri.md` steps 2 and 6, D8)
- [X] T063 [P] [US3] Record `policy_never` as the `result` label on capture metrics in pkg/kubelet/metrics/metrics.go (contracts/operations.md metrics table)

**Checkpoint**: Opt-out is absolute. US1 and US3 can be demonstrated together.

---

## Phase 6: User Story 4 - Bring-your-own registry with self-diagnosing status (Priority: P2)

**Goal**: A namespace administrator creates a `CheckpointStore`. A control-plane probe reports `Ready` with the failing URL, HTTP status, and response excerpt when it fails, and recovers within one probe interval after a Secret is fixed. Namespace stores hold their credentials in the namespace, and nodes read them only for assigned checkpoints.

**Independent Test**: Create a store with wrong credentials. Verify `Ready=False` with reason `AuthFailed` and the URL, status, and excerpt within 60 seconds. Replace the Secret and verify `Ready=True` within one probe interval with no store change.

### Tests for User Story 4

- [X] T064 [P] [US4] Integration test in test/integration/checkpoint/store_probe_test.go for wrong credentials giving `AuthFailed` with URL and status within 60 seconds, a fixed Secret recovering within one interval, a redirect being followed, and an unreachable host failing within 10 seconds with `Unreachable` (FR-015 to FR-018, SC-005; plan P2 exit criteria)
- [X] T065 [P] [US4] Unit test in pkg/controller/checkpointstore/probe_test.go for failure classification (`AuthFailed`, `Unreachable`, `TLSError`, `NotWritable`), the 1 KiB body excerpt limit, and a token endpoint that also rejects credentials producing both URLs and both statuses (FR-017, spec edge case)
- [X] T066 [P] [US4] Integration test in test/integration/checkpoint/store_scope_test.go for a checkpoint naming a store in another namespace being refused with `StoreNotAllowed` (FR-019, FR-007)
- [X] T067 [P] [US4] Unit test in plugin/pkg/auth/authorizer/node/checkpoint_secret_test.go that a node reads a store Secret only when a checkpoint with `status.nodeName` equal to it, or a Pod bound to it that names the checkpoint, references that store (`contracts/node-cri.md` node secret access; FR-041, SC-009)

### Implementation for User Story 4

- [X] T068 [US4] Implement the probe in pkg/controller/checkpointstore/probe.go: registry base endpoint, token flow on challenge, redirect following, 10-second timeout, writability check on the repository, caBundle when set (FR-015, FR-016, FR-020)
- [X] T069 [US4] Implement the probe controller in pkg/controller/checkpointstore/controller.go: probe on create and every interval, write `status.conditions[type=Ready]` and `status.lastProbeTime` per `data-model.md` `CheckpointStore.status.conditions[type=Ready]` and `CheckpointStore.status.lastProbeTime`, and emit `ProbeSucceeded` and `ProbeFailed` only on transition (FR-017, FR-018, contracts/operations.md events)
- [X] T070 [US4] Add the probe interval flag `--checkpoint-store-probe-interval` (default 60s, minimum 10s) to cmd/kube-controller-manager/app/options/ (FR-015, FR-043)
- [X] T071 [US4] Register the probe controller in cmd/kube-controller-manager/names/controller_names.go and cmd/kube-controller-manager/app/controllermanager.go
- [X] T072 [US4] Grant the probe controller's identity read access to Secrets in store namespaces in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go
- [X] T073 [US4] Add the store scope rule in plugin/pkg/admission/checkpoint/policy/admission.go: `storeRef` must resolve to the checkpoint's namespace or the default cluster store, otherwise `StoreNotAllowed` (FR-019, `data-model.md` `ContainerCheckpoint.spec.storeRef`)
- [X] T074 [US4] Refuse new captures into a store that no longer exists, with `StoreNotAllowed` set by the lifecycle controller in pkg/controller/checkpoint/controller.go; existing checkpoints keep their archive reference (spec edge case)
- [X] T075 [US4] Implement the NodeAuthorizer rule in plugin/pkg/auth/authorizer/node/ scoped to store credential Secrets for checkpoints and restoring Pods bound to the node, following S3 (D5; depends on T003); sig-node and sig-auth review before P5 merges
- [X] T076 [P] [US4] Add the operator-only `system:checkpoint-store-admin` ClusterRole for `clustercheckpointstores` writes in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go, not included in `admin` (FR-012, contracts/operations.md)
- [X] T077 [P] [US4] Add probe counters and histograms `kube_controller_manager_checkpoint_store_probe_total` and `kube_controller_manager_checkpoint_store_probe_duration_seconds` with `kind` and `result` labels in pkg/controller/checkpointstore/metrics.go (FR-045)
- [X] T078 [P] [US4] Add the `caBundle` trust path for the kubelet's transfers in pkg/kubelet/checkpoint/transfer.go (FR-020; depends on T031)

**Checkpoint**: Stores are self-diagnosing and recover without operator action.

---

## Phase 7: User Story 5 - Migrate a preemptible workload on spot reclaim (Priority: P2)

**Goal**: A `Migration` capture stops the container only after the archive is stored, and non-forensic checkpoints are removed after a configured time. The Job opt-in and eviction fallback follow once the core is stable.

**Independent Test**: Take a migration capture of a running container. Verify the container stops only after the status is `Completed`. Verify the checkpoint is removed by the default TTL and not before.

### Tests for User Story 5

- [ ] T079 [P] [US5] Node e2e test in test/e2e_node/checkpoint_restore.go that a `Migration` capture stops the container only after `Completed` and the archive digest matches (FR-004, `contracts/node-cri.md` step 7)
- [X] T080 [P] [US5] Integration test in test/integration/checkpoint/ttl_test.go that a non-forensic checkpoint is deleted when `status.automaticDeletionAt` passes, with the default of 7 days after capture (FR-021, `data-model.md` `ContainerCheckpoint.status.automaticDeletionAt`)

### Implementation for User Story 5

- [X] T081 [US5] Stop the container after the status update to `Completed` for `Migration` purpose in pkg/kubelet/checkpoint/capture.go, never before the archive is stored (FR-004, `contracts/node-cri.md` step 7)
- [X] T082 [US5] Set `status.automaticDeletionAt` as `captureTime` plus the removal TTL, and remove expired non-forensic checkpoints in pkg/controller/checkpoint/ttl.go (FR-021, `data-model.md` Retention rule)
- [X] T083 [US5] Add the removal TTL flag `--checkpoint-removal-ttl` (default 7 days) in cmd/kube-controller-manager/app/options/ (FR-043)
- [ ] T084 [US5] Implement the Job opt-in for migration on reclaim in pkg/controller/job/ (opt-in per Job, spec Assumptions); this follows the P7 plan and starts only after US2 is stable
- [ ] T085 [US5] Implement the Job path's fallback: when the migration capture returns `PolicyNever`, the Pod follows normal eviction (spec User Story 5 scenario 2 and US3 scenario 3) in pkg/controller/job/

**Checkpoint**: Migration captures are safe to stop on, and removal follows the documented TTL.

---

## Phase 8: User Story 6 - Preserve forensic captures for the retention period (Priority: P2)

**Goal**: A responder captures any namespace's Pod without node access. The capture carries a retention date that cannot be shortened, cannot be deleted before it passes, and keeps the archive digest unchanged.

**Independent Test**: As a responder, create a forensic checkpoint with a 400-day retention. Verify it is captured, deletion is refused until the retention date, and the archive digest does not change.

### Tests for User Story 6

- [ ] T086 [P] [US6] Integration test in test/integration/checkpoint/forensic_retention_test.go for: retention defaults to 90 days after capture (FR-022); deletion during retention returns 409 with the retention date (contracts/api.md); extension accepted; shortening rejected with 422 (FR-025, SC-007)
- [X] T087 [P] [US6] Integration test in test/integration/checkpoint/responder_test.go that a responder creates a forensic checkpoint in a namespace it does not own, and the checkpoint lands in the Pod's namespace (spec User Story 6 scenario 1)

### Implementation for User Story 6

- [X] T088 [US6] Add the `checkpoint-security-responder` ClusterRole in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go, not bound by default: create, get, list, watch, update checkpoints and get archives in all namespaces, and get, list, watch Pods in all namespaces; no node or `pods/exec` access (FR-040, D12)
- [X] T089 [US6] Default `spec.retention` to 90 days after capture for `Forensic` purpose in pkg/apis/checkpoint/v1alpha1/defaults.go, with a configurable default `--checkpoint-forensic-retention` (FR-022, FR-043; `data-model.md` `ContainerCheckpoint.spec.retention`)
- [X] T090 [US6] Add the retention hold in pkg/registry/checkpoint/containercheckpoint/strategy.go: delete is refused with 409 until the retention passes (FR-022, FR-023; `data-model.md` Retention rule)
- [X] T091 [US6] Add monotonic retention extension in pkg/registry/checkpoint/containercheckpoint/strategy.go: shortening below the recorded value is refused with 422 (FR-025, `data-model.md` `ContainerCheckpoint.spec.retention`)
- [X] T092 [US6] Implement the deletion finalizer in pkg/controller/checkpoint/deletion.go: delete the archive from the store, keep the object with a failure message while deletion fails, and emit `ArchiveDeleted` or `ArchiveDeleteFailed` (FR-024, `contracts/operations.md`); the checkpoint enters `Deleting` with the reason shown (`data-model.md` state transitions)
- [X] T093 [US6] Record `RetentionHeld` in `status.conditions` while the retention is in force, citing `data-model.md` `ContainerCheckpoint.status.conditions` (FR-024)
- [X] T094 [P] [US6] Ensure the Forensic purpose never stops the container, in pkg/kubelet/checkpoint/capture.go (FR-003)

**Checkpoint**: Forensic captures are preserved for their retention and can be reviewed by responders.

---

## Phase 9: User Story 7 - Import an archive created elsewhere (Priority: P3)

**Goal**: A team registers an archive produced by another tool by reference. The lifecycle controller reads its manifest from the store and marks the checkpoint `Completed` without capturing.

**Independent Test**: Push an archive from outside the cluster to a namespace store. Create an import checkpoint referencing it. Verify `Completed` with digest, size, and summary, then restore a Pod from it.

### Tests for User Story 7

- [X] T095 [P] [US7] Integration test in test/integration/checkpoint/import_test.go for an import reaching `Completed` with summary, a missing reference giving `ImportNotFound`, an unreadable one giving `ImportUnreadable`, and a non-checkpoint artifact giving `NotCheckpointArchive` with the reference named in each message (FR-009, FR-011)

### Implementation for User Story 7

- [X] T096 [US7] Implement the import reader in pkg/controller/checkpoint/import.go: read the manifest by reference from the store with the pinned OCI client, fill `archive` and `summary`, and never capture (FR-009, FR-010; `data-model.md` ContainerCheckpoint import state)
- [X] T097 [US7] Recognize checkpoint archives by media type and manifest in pkg/controller/checkpoint/archive_format.go, returning `NotCheckpointArchive` for anything else (FR-010, FR-011; media type finalized in T002)
- [X] T098 [US7] Emit `ImportCompleted` and `ImportFailed` events in pkg/controller/checkpoint/import.go (FR-044)

**Checkpoint**: Imports work across clusters and tools.

---

## Phase 10: User Story 8 - Download an archive through the API (Priority: P3)

**Goal**: A user with `get` on the archive downloads it through the API, and `kubectl checkpoint` verifies the digest.

**Independent Test**: Download a completed checkpoint's archive with `kubectl checkpoint download --verify`, then change one byte and verify `kubectl checkpoint verify` fails.

### Tests for User Story 8

- [ ] T099 [P] [US8] Integration test in test/integration/checkpoint/archive_test.go for: `get` on the archive streams and sets `X-Checkpoint-Digest`; a caller without `get` is refused with 403; a non-`Completed` checkpoint returns 409 (FR-035, FR-038, contracts/api.md)
- [X] T100 [P] [US8] Unit test in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/verify_test.go for a digest match (exit 0) and a mismatch (exit 1) with both digests in the message (FR-036, SC-008)

### Implementation for User Story 8

- [X] T101 [US8] Implement the archive subresource handler in pkg/registry/checkpoint/containercheckpoint/archive/rest.go: stream from the registry with the store's credentials, set `X-Checkpoint-Digest` from `status.archive.digest`, return 409 when not `Completed` (FR-035, D11)
- [X] T102 [US8] Wire the archive subresource into pkg/registry/checkpoint/rest/storage_checkpoint.go (depends on T101)
- [X] T103 [P] [US8] Implement `kubectl checkpoint download` in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go with `-o` and `--verify` (FR-036)
- [X] T104 [P] [US8] Implement `kubectl checkpoint verify` in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/verify.go with `--digest` and exit codes 0 and 1 (contracts/api.md CLI)
- [X] T105 [US8] Register the `checkpoint` command group in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go

**Checkpoint**: All eight user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Regression, generated-code hygiene, and the review gates that block beta.

- [ ] T106 [P] Confirm gate-off regression: run the existing node endpoint suite in test/e2e_node/checkpoint_container.go and the existing unit suite with `ContainerCheckpointAPI` off (FR-042, SC-010)
- [ ] T107 [P] Run `make update` and confirm the tree is clean, with no hand-edited `zz_generated.*` or `generated.pb.go` changes (AGENTS.md)
- [X] T108 [P] Confirm no `k8s.io/kubernetes` import from staging and that the license header from hack/boilerplate/boilerplate.go.txt is on every new `.go` file (AGENTS.md; `hack/verify-boilerplate.sh`)
- [X] T109 [P] Confirm RBAC review (SC-009): no role added by the feature grants node-level access, rerunning T020 and the T088 responder check
- [ ] T110 Run every scenario in specs/001-checkpoint-restore-api/quickstart.md against the build and record results in the quickstart file
- [ ] T111 Run cluster e2e under `[Feature:ContainerCheckpointAPI]` in test/e2e/checkpoint/ for capture, restore, opt-out, and download
- [X] T112 Record the open review items in specs/001-checkpoint-restore-api/research.md: sig-auth cross-namespace read risk (D10), sig-node Secret read (D5, T075), migration versus opt-out (plan Open Items), scale assumption (sig-scalability)
- [ ] T113 Run `make verify` and resolve all findings in the changed files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T003 may run in parallel; T004 depends on them.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 10)**: Depend on Foundational. Their order follows spec priority.
- **Polish (Phase 11)**: Depends on the stories being built.

### User Story Dependencies

- **US1 (P1, capture)**: Starts after Foundational. Needed by US2, US3, US5, US6, US7, US8 for real checkpoints.
- **US2 (P1, restore)**: Depends on US1 for a `Completed` checkpoint to restore from. Its unit tests need no capture.
- **US3 (P1, opt-out)**: Depends on US1 for the capture path it refuses. Can be developed in parallel with US2.
- **US4 (P2, stores)**: Stores are needed by US1 for namespace-store pushes. US1's default-store path works without US4.
- **US5 (P2, migration)**: Depends on US1 and US2. The Job opt-in (T084 to T085) waits until US2 is stable.
- **US6 (P2, forensic)**: Depends on US1. Responder role independent.
- **US7 (P3, import)**: Depends on US4 for namespace stores and on the pinned OCI client.
- **US8 (P3, download)**: Depends on US1 for `Completed` checkpoints.

### Within Each User Story

- Tests first, confirmed to fail
- Models and types before services and controllers
- Kubelet and controller before the registration and flags
- Story complete before the next priority starts

### Shared-File Sequencing

Tasks that touch the same file must run in order, even when the story labels differ:

- `plugin/pkg/admission/checkpoint/policy/admission.go`: T028 → T049 → T060 → T073
- `pkg/kubelet/checkpoint/capture.go`: T029 → T062 → T081 → T094
- `pkg/kubelet/checkpoint/transfer.go`: T031 → T045 → T078
- `pkg/controller/checkpoint/controller.go`: T034 → T061 → T074
- `pkg/registry/checkpoint/containercheckpoint/strategy.go`: T016 → T090 → T091
- `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: T019 → T076 → T088

### Parallel Opportunities

- Setup: T002 and T003 in parallel with T001
- Foundational: T007, T009, T010, T013, T014, T017, T018, T023 in parallel once their predecessors are done
- Each story's test tasks run in parallel
- US2 and US3 can be implemented in parallel after US1 lands, with the shared-file order above respected

---

## Parallel Example: User Story 1

```bash
# Tests together (write first, confirm they fail):
Task: "T025 Integration test capture_validation_test.go"
Task: "T026 Unit test capture_test.go"
Task: "T027 Node e2e capture case"

# Independent implementation pieces:
Task: "T028 Create-time admission in plugin/pkg/admission/checkpoint/policy/admission.go"
Task: "T032 Status updates in pkg/kubelet/checkpoint/status.go"
Task: "T037 Events in pkg/kubelet/checkpoint/events.go"
Task: "T038 Capture metrics in pkg/kubelet/metrics/metrics.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (spikes) and Phase 2 (foundational)
2. Complete Phase 3 (US1)
3. **STOP and VALIDATE**: a namespace user with `edit` captures a container to `Completed` with a verifiable digest, and the process keeps running

### Incremental Delivery

1. Setup + Foundational: API, gate, and registry in place
2. US1: capture works (MVP)
3. US2 and US3: restore and opt-out, both P1 (restore is the time-saving payoff)
4. US4: stores, which unlock bring-your-own registries
5. US5 and US6: migration and forensic
6. US7 and US8: import and download
7. Polish and review gates before any beta

Each story adds value without breaking earlier stories.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Tests are included because plan.md makes integration, node e2e, and cluster e2e tests exit criteria for each delivery phase; they are not coverage-only tests
- The spike results (T001 to T003) decide the sidecar handling (T049) and the registry client (T024), so do not start those tasks before the spikes finish
- Decisions made by the task generator, recorded here because no reviewer was available:
  - Stories are ordered by spec priority (P1, P2, P3), not by plan.md delivery phases P0 to P7; the mapping is noted on each phase
  - Shared API types for all three kinds land in Foundational, because one group, one gate, and one codegen run serve every story
  - The probe controller and lifecycle controller are separate, as in plan.md D6 and D7
  - The Job migration path (T084 to T085) sits in US5 but is sequenced last, as plan.md P7 requires
  - Store Secret access is limited to the NodeAuthorizer rule (T075), which needs sig-node and sig-auth review before P5 merges
- Commit after each task or logical group; no commit message may include `@mentions`, `fixes #` keywords, or `Co-authored-by:` (AGENTS.md)
