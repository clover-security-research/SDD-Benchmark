# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-checkpoint-restore-api/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names test exit checks for each phase (integration, e2e_node, unit) and quickstart.md lists the suites. AGENTS.md requires relevant tests. Tests cover the spec's acceptance scenarios, not line coverage.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Phase order follows spec priority, with one exception: US3 (stores) is placed first among the P1 stories because capture (US1) cannot upload without a `Ready` store (FR-022). See "Decisions Made Without Clarification".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8). Setup, Foundational and Polish tasks have no story label.
- Every implementing task cites the `data-model.md` field it enforces, as `Entity.field`.
- Generated files (`zz_generated.*`, `generated.pb.go`, openapi, protobuf output) are never edited by hand. Regenerate with `make update`.
- `go.mod` and `go.work` change only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`. Never run `go mod tidy`.

## Path Conventions

Kubernetes monorepo layout, per plan.md "Source Code":

- API types: `staging/src/k8s.io/api/`, `staging/src/k8s.io/cri-api/`
- Internal API, validation, registry: `pkg/apis/`, `pkg/registry/checkpoint/`
- Controller: `pkg/controller/checkpoint/`, wired in `cmd/kube-controller-manager/app/checkpoint.go`
- Kubelet: `pkg/kubelet/checkpoint/` (new), `pkg/kubelet/kuberuntime/`, `pkg/kubelet/kubelet_pods.go`
- RBAC and node authorizer: `plugin/pkg/auth/authorizer/`
- Tests: `test/integration/checkpoint/`, `test/e2e_node/checkpoint_restore.go`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the open repository facts and external dependencies the plan lists as blockers, before code depends on them.

- [ ] T001 Find the next free field number in `ContainerConfig` in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` and record it in `specs/001-checkpoint-restore-api/research.md` under D5 (used by T085)
- [ ] T002 [P] Check `vendor/` for an existing OCI registry client (for example go-containerregistry or oras). Record the choice in `specs/001-checkpoint-restore-api/research.md` under D9. If none is vendored, add the chosen one with `hack/pin-dependency.sh` and `hack/update-vendor.sh`
- [ ] T003 [P] Confirm that containerd 2.x and CRI-O 1.25+ implement a CRI restore source, and record the result in `specs/001-checkpoint-restore-api/research.md` under D5. This blocks the US2 phase (Phase 5), not the other phases
- [ ] T004 [P] Read `pkg/controller/evictionrequest/` and `pkg/controller/imperativeevictionresponder/` to confirm that an eviction responder can hold an Eviction while its own work runs. Record the result in `specs/001-checkpoint-restore-api/research.md` under D8. This blocks the US5 phase (Phase 7)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The gate, API types, registry, RBAC and controller skeleton that every user story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Add the `ContainerCheckpointAPI` feature gate (alpha, v1.39, default false, depends on `ContainerCheckpoint`) in `pkg/features/kube_features.go`, following the `EvictionRequestAPI` entry (FR-049)
- [ ] T006 Update `pkg/features/versioned_kube_features.go` for `ContainerCheckpointAPI`, then run `make update` (depends on T005)
- [ ] T007 [P] Create `staging/src/k8s.io/api/checkpoint/v1alpha1/` with `doc.go`, `register.go` and `types.go`. Define `ContainerCheckpoint` (spec `source`, `purpose`, `storeRef`, `timeToLive`, `retentionEndTime`; status `phase`, `reason`, `message`, `node`, `captureTime`, `archive`, `summary`, `conditions`), `CheckpointStore`, `ClusterCheckpointStore` (with `spec.default`), and their list types. Shape per `data-model.md` and `contracts/checkpoint-api.md`
- [ ] T008 Add the annotation key constants `checkpoint.k8s.io/policy` and `checkpoint.k8s.io/migrate-on-preemption` to `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` (used by US5 and US6)
- [ ] T009 Run `make update` to generate deepcopy, defaults and openapi for `staging/src/k8s.io/api/checkpoint/v1alpha1/` (depends on T007, T008). Never hand-edit `zz_generated.*`
- [ ] T010 [P] Create internal types in `pkg/apis/checkpoint/types.go`, `pkg/apis/checkpoint/register.go` and `pkg/apis/checkpoint/install/install.go`, mirroring `pkg/apis/lifecycle/`
- [ ] T011 [P] Create `pkg/apis/checkpoint/v1alpha1/` with `register.go` and conversion functions to and from the internal types (depends on T007, T010)
- [ ] T012 Add create and update validation for `ContainerCheckpoint` in `pkg/apis/checkpoint/validation/validation.go`. Exactly one of `spec.source.pod` or `spec.source.import` is set (`data-model.md` `ContainerCheckpoint.spec.source`). `spec.purpose` is required and one of `Diagnostic`, `Migration`, `Forensic` (`ContainerCheckpoint.spec.purpose`). Returns 422 naming the field (depends on T010)
- [ ] T013 Register the `checkpoint.k8s.io` group and its three resources in `pkg/kubeapiserver/default_storage_factory_builder.go` and the group install under `pkg/kubeapiserver/`, both gated by `ContainerCheckpointAPI`. With the gate off the group is not served (FR-050)
- [ ] T014 [P] Create the `ContainerCheckpoint` registry in `pkg/registry/checkpoint/containercheckpoint/` (`strategy.go`, `storage/storage.go`) with get, list, watch, create, update and delete, plus the `status` subresource that only the controller writes (depends on T010, T012)
- [ ] T015 [P] Create the `CheckpointStore` registry in `pkg/registry/checkpoint/checkpointstore/` (`strategy.go`, `storage/storage.go`), with `status` written only by the controller (depends on T010)
- [ ] T016 [P] Create the `ClusterCheckpointStore` registry in `pkg/registry/checkpoint/clustercheckpointstore/` (`strategy.go`, `storage/storage.go`) (depends on T010)
- [ ] T017 Enforce spec immutability in `ContainerCheckpoint` `ValidateUpdate` in `pkg/registry/checkpoint/containercheckpoint/strategy.go`. Reject a change to `spec.source`, `spec.purpose` or `spec.storeRef` with 422 naming the field. `spec.timeToLive` and `spec.retentionEndTime` stay mutable here (FR-040; `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef`) (depends on T014)
- [ ] T018 Add aggregation labels so `view`, `edit` and `admin` gain read and write access to `containercheckpoints`, `containercheckpoints/archive` and `checkpointstores` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Install these bootstrap roles only when the gate is on (FR-043, FR-050; research D12). `clustercheckpointstores` is not granted to any namespace role (FR-044)
- [ ] T019 [P] Add `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` unit tests for the aggregated roles and for the gate-off case, where the roles are absent (depends on T018)
- [ ] T020 [P] Add registry unit tests for `pkg/apis/checkpoint/validation/validation_test.go` and `pkg/registry/checkpoint/containercheckpoint/strategy_test.go`, covering source exclusivity, purpose enum and spec immutability (depends on T012, T017)
- [ ] T021 Create the controller wiring in `cmd/kube-controller-manager/app/checkpoint.go`, gated by `ContainerCheckpointAPI` and mirroring `cmd/kube-controller-manager/app/lifecycle.go`
- [ ] T022 [P] Create `pkg/controller/checkpoint/controller.go` with informers for `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and `Pod`, and register it in `cmd/kube-controller-manager/app/checkpoint.go` (depends on T021)
- [ ] T023 [P] Create `pkg/controller/checkpoint/config/config.go` with the operator-configurable defaults from spec Assumptions: probe interval 60s, probe timeout 10s, default TTL 7d, forensic retention 90d, max archive 64 GiB, migration deadline 90s
- [ ] T024 [P] Create `pkg/controller/checkpoint/metrics/metrics.go` with the metric definitions for capture count and outcome by purpose, capture duration, archive size, store probe count and outcome (FR-046). Restore metrics go in `pkg/kubelet/metrics` (T088)

**Checkpoint**: Foundation ready. The group is served behind the gate, objects can be stored, RBAC aggregates, and the controller starts.

---

## Phase 3: User Story 3 - Keep checkpoints in the team's own registry and see why it is not working (Priority: P1)

**Goal**: Namespace and cluster stores exist, the control plane probes them, and `Ready` reports the cause of any failure.

**Independent Test**: Create a namespace store with wrong credentials. Its `Ready` condition becomes `False` with reason `AuthFailed`, and the message names the URL, the HTTP status and the start of the response. Fix the credentials and `Ready` becomes `True` within 60 seconds.

### Tests for User Story 3

- [ ] T025 [P] [US3] Integration test in `test/integration/checkpoint/store_probe_test.go`: a store with wrong credentials gets `Ready=False`, reason `AuthFailed`, within 60s. The message contains the URL, HTTP status and at most 1 KiB of body (US3 scenario 1, SC-004)
- [ ] T026 [P] [US3] Integration test in `test/integration/checkpoint/store_probe_test.go`: after the credentials are corrected, `Ready=True` appears within 60s with no operator action (US3 scenario 3, SC-005)
- [ ] T027 [P] [US3] Unit test in `pkg/controller/checkpoint/store_probe_test.go`: each failure maps to its reason (`EndpointUnreachable`, `AuthFailed`, `CertificateNotTrusted`, `RepositoryNotWritable`, `Other`) (FR-020; `CheckpointStore.status.conditions[type=Ready]`)

### Implementation for User Story 3

- [ ] T028 [P] [US3] Add `CheckpointStore` validation in `pkg/apis/checkpoint/validation/validation.go`. `spec.endpoint` must be HTTPS unless the cluster config marks the store insecure. `spec.repository` is required. `spec.credentialsSecretRef.name` is required and names a Secret in the store's namespace (`CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef`; FR-018)
- [ ] T029 [P] [US3] Enforce the single default in `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`. Reject a second `spec.default: true` on create or update with 409 Conflict (`ClusterCheckpointStore.spec.default`; FR-016)
- [ ] T030 [P] [US3] Validate `ContainerCheckpoint.spec.storeRef` in `pkg/registry/checkpoint/containercheckpoint/strategy.go`. A `namespace` that differs from the checkpoint's namespace is rejected with 422. A `name` resolves only to a store in the checkpoint's namespace. Omitting `storeRef` selects the default store (`ContainerCheckpoint.spec.storeRef`; FR-017)
- [ ] T031 [P] [US3] Implement the store probe in `pkg/controller/checkpoint/store_probe.go`. It runs on create and every 60s. It checks that the endpoint answers, the credentials are accepted and the repository is writable. It follows redirects and times out after 10s. It trusts the `spec.caBundle` PEM when set (`CheckpointStore.spec.caBundle`; FR-019, FR-021)
- [ ] T032 [P] [US3] Classify probe failures in `pkg/controller/checkpoint/store_probe.go`. Each failure gets a reason from the closed set and a message with the URL, the HTTP status when one exists, and up to the first 1 KiB of the response (`CheckpointStore.status.conditions[type=Ready]`; FR-020)
- [ ] T033 [US3] Write the `Ready` condition and `status.lastProbeTime` through the status subresource in `pkg/controller/checkpoint/store_controller.go`. Apply the same probe to `ClusterCheckpointStore` (`CheckpointStore.status.lastProbeTime`; depends on T031, T032)
- [ ] T034 [P] [US3] Load store credentials in `pkg/controller/checkpoint/store_credentials.go`. A namespace store reads its own namespace's Secret. The default store reads the Secret that the operator names in the controller config, so tenants never see it (`CheckpointStore.spec.credentialsSecretRef`; FR-018)
- [ ] T035 [P] [US3] Wire store probe count and outcome metrics in `pkg/controller/checkpoint/metrics/metrics.go` (FR-046; depends on T024)
- [ ] T036 [US3] Create the shared OCI store client in `pkg/checkpoint/store/`. The probe, the kubelet upload and fetch, the archive download and the deletion all use it (depends on T002; research D9)
- [ ] T037 [US3] Ensure `CheckpointStore` reads never return the credentials Secret. Only the controller reads it, through T034 (FR-018)

**Checkpoint**: Stores report readiness. A `Ready=False` store shows a specific reason, and it recovers within 60s when fixed.

---

## Phase 4: User Story 1 - Capture a running container without node access (Priority: P1)

**Goal**: A namespace user with `edit` and no node access captures a running container. The archive is stored, and the object reaches `Completed`.

**Independent Test**: As a user with `edit` in a namespace and no node permissions, create a checkpoint for a Running container. It reaches `Completed` with node, capture time, archive reference, digest and size. The container is still running afterwards.

### Tests for User Story 1

- [ ] T038 [P] [US1] Integration test in `test/integration/checkpoint/capture_test.go`: an `edit` user with no node permissions captures a Running container and gets `Completed` with node, capture time, archive ref, digest and size (US1 scenario 1, SC-011)
- [ ] T039 [P] [US1] Integration test in `test/integration/checkpoint/capture_test.go`: a Pod that is not Running gets `Failed` naming the phase. A missing container gets `Failed` naming it. Init and ephemeral containers are accepted (US1 scenario 3, FR-002)
- [ ] T040 [P] [US1] Integration test in `test/integration/checkpoint/capture_test.go`: a second checkpoint for a container that is `Capturing` stays `Pending` until the first finishes (US1 scenario 4, FR-006)
- [ ] T041 [P] [US1] Unit test in `pkg/controller/checkpoint/capture_queue_test.go`: at most one in-flight capture per `(podUID, containerName)` (FR-006; research D6)
- [ ] T042 [P] [US1] e2e_node test in `test/e2e_node/checkpoint_restore.go`: a `Diagnostic` capture leaves the container running with the same PID and process state (US1 scenario 2, FR-004)

### Implementation for User Story 1

- [ ] T043 [US1] Capture scheduler in `pkg/controller/checkpoint/capture_scheduler.go`. It keeps one in-flight capture per `(podUID, containerName)`. Other requests stay `Pending` (`ContainerCheckpoint.status.phase`; FR-006; research D6)
- [ ] T044 [US1] Check the source in `pkg/controller/checkpoint/capture_scheduler.go`. The Pod must be Running, and the named container must exist in `containers`, `initContainers` or `ephemeralContainers`. Set `Failed` with `PodNotRunning`, `PodLost` or `ContainerNotFound`, and a message that names the value (`ContainerCheckpoint.spec.source.pod.container`, `ContainerCheckpoint.status.reason`; FR-002)
- [ ] T045 [US1] Block capture when the target store is not `Ready=True`. Leave the object `Pending`, and set `StoreNotReady` with a message that names the store and its reason (`ContainerCheckpoint.status.reason`; FR-022)
- [ ] T046 [US1] Set `status.node` to the Pod's node and `status.captureTime` when capture starts. Record the node the capture runs on (`ContainerCheckpoint.status.node`; FR-003)
- [ ] T047 [US1] Watch for checkpoints bound to this node in `pkg/kubelet/checkpoint/capture_controller.go`. Skip objects that are not bound to this node (FR-003)
- [ ] T048 [US1] Run the capture in `pkg/kubelet/checkpoint/capture.go` through the existing internal `CheckpointContainer` path (`pkg/kubelet/kubelet.go`), with the staging location under `getCheckpointsDir()`. Do not route through the HTTP endpoint in `pkg/kubelet/server/` (FR-050)
- [ ] T049 [US1] Refuse a second concurrent capture for the same container in `pkg/kubelet/checkpoint/capture.go` (research D6; FR-006)
- [ ] T050 [US1] Set `status.phase` to `Capturing`, then `Uploading`, and to `Failed` with `CaptureFailed` on a capture error. Delete the partial staging file on failure (`ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.reason`; FR-004)
- [ ] T051 [US1] Upload the staged archive to the store as an OCI artifact in `pkg/kubelet/checkpoint/upload.go`, using the shared client from T036 and the node-scoped credentials from T060. Compute the digest (`ContainerCheckpoint.status.archive`)
- [ ] T052 [US1] Set `status.archive` (ref, digest, size, format) and `status.summary` (image, runtime version, process count) only after the upload succeeds. On an upload error, set `Failed` with no archive reference, and delete the partial artifact (`ContainerCheckpoint.status.archive`; edge case: partial upload)
- [ ] T053 [US1] Enforce the maximum archive size (default 64 GiB, from T023) in `pkg/kubelet/checkpoint/upload.go`. Over the limit, set `Failed` with `SizeLimitExceeded`, and a message that gives the limit (`ContainerCheckpoint.status.reason`; edge case)
- [ ] T054 [US1] Delete the staged archive after a successful upload in `pkg/kubelet/checkpoint/upload.go` (data-model.md "Node-local cache")
- [ ] T055 [US1] Set `phase: Completed` and emit the `Captured` and `Uploaded` events on the `ContainerCheckpoint` (FR-047)
- [ ] T056 [US1] Leave the container running after capture for `Diagnostic` and `Forensic` purposes in `pkg/kubelet/checkpoint/capture.go` (FR-004)
- [ ] T057 [US1] Emit `CaptureFailed` on the `ContainerCheckpoint` for capture errors (FR-047)
- [ ] T058 [US1] Record capture count, outcome by purpose, duration and archive size in `pkg/kubelet/metrics/` and `pkg/controller/checkpoint/metrics/` (FR-046)
- [ ] T059 [P] [US1] Unit test in `pkg/kubelet/checkpoint/capture_test.go` for the in-flight guard and the staged-file cleanup on failure
- [ ] T060 [US1] Add the node authorizer edge in `plugin/pkg/auth/authorizer/node/`. A kubelet may `get` the credentials Secret of a `CheckpointStore`, or of the default store, only when a `ContainerCheckpoint` bound to that node references the store. Nodes gain no other Secret access (research D4; FR-018)
- [ ] T061 [P] [US1] Unit test in `plugin/pkg/auth/authorizer/node/` for the new edge. Unrelated Secrets are denied, and a checkpoint bound to another node is denied (research D4)

**Checkpoint**: Capture works end to end for namespace users without node access. The container keeps running for Diagnostic and Forensic.

---

## Phase 5: User Story 2 - Restore a checkpoint into a new Pod, including from another namespace (Priority: P1)

**Goal**: A Pod in one namespace starts a container from a checkpoint held in another. Its environment, volumes and service account come from its own spec.

**Independent Test**: Create a checkpoint in namespace A. Create a Pod in namespace B whose container references it by name and namespace. The container resumes from the captured state, and its env, volumes and service account token come from the new Pod's spec.

**Dependency**: The runtime confirmation in T003 must be complete before T079 (the CRI change) and the runtime-facing tasks below.

### Tests for User Story 2

- [ ] T062 [P] [US2] Integration test in `test/integration/checkpoint/restore_validation_test.go`: a user with only Pod `create` in namespace B can create a Pod that references a checkpoint in namespace A (US2 scenario 6, FR-026)
- [ ] T063 [P] [US2] Integration test in `test/integration/checkpoint/restore_validation_test.go`: `restoreFrom` is rejected on `initContainers` and `ephemeralContainers`, and an image is still required (`Container.restoreFrom`; FR-024)
- [ ] T064 [P] [US2] Integration test in `test/integration/checkpoint/restore_validation_test.go`: a Deployment template with `restoreFrom` is accepted, so each replica restores from the same checkpoint (US2 scenario 2, FR-023)
- [ ] T065 [P] [US2] e2e_node test in `test/e2e_node/checkpoint_restore.go`: a container in namespace B restores from a checkpoint in namespace A and resumes its captured state. Env and volumes come from the new Pod (US2 scenario 1, SC-003, FR-029)
- [ ] T066 [P] [US2] e2e_node test in `test/e2e_node/checkpoint_restore.go`: a checkpoint not yet `Completed` keeps the Pod in `ContainerCreating` with `CheckpointNotReady` until it completes (US2 scenario 3, FR-025)
- [ ] T067 [P] [US2] e2e_node test in `test/e2e_node/checkpoint_restore.go`: when the Pod's security settings differ from the archive, the archive's settings apply and `RestoreSettingsDiffer` is recorded (US2 scenario 4, FR-027, FR-028)
- [ ] T068 [P] [US2] e2e_node test in `test/e2e_node/checkpoint_restore.go`: a runtime that cannot restore the archive gives `RestoreFailed`, and no cold container starts (US2 scenario 5, FR-030)
- [ ] T069 [P] [US2] Unit test in `pkg/kubelet/kuberuntime/kuberuntime_container_test.go`: the restore source reaches `CreateContainer`, and the image entrypoint is never used as a fallback (FR-024, FR-030)
- [ ] T070 [P] [US2] Unit test in `pkg/kubelet/checkpoint/restore_cache_test.go`: an archive is fetched once per digest, and concurrent restores reuse the cached copy (FR-031)

### Implementation for User Story 2

- [ ] T071 [US2] Add `Container.RestoreFrom *ContainerRestoreSource` and the `ContainerRestoreSource` type (`name`, `namespace`) in `staging/src/k8s.io/api/core/v1/types.go`, behind `ContainerCheckpointAPI`. Container only, not `EphemeralContainerCommon` (`Container.restoreFrom`; research D2)
- [ ] T072 [US2] Run `make update` for the core v1 API changes from T071 (depends on T071). Never hand-edit `generated.pb.go`
- [ ] T073 [US2] Add the internal `Container.RestoreFrom` field in `pkg/apis/core/types.go`, and its conversions in `pkg/apis/core/v1/` (depends on T072)
- [ ] T074 [US2] Validate `Container.restoreFrom` in `pkg/apis/core/validation/validation.go`. `name` is required and must be a valid object name. `namespace`, when set, must be a valid namespace name, and it defaults to the Pod's namespace (`Container.restoreFrom.name`, `Container.restoreFrom.namespace`). The check runs in the `PodSpec` validator, so templates are covered (FR-023)
- [ ] T075 [US2] Reject `restoreFrom` on `initContainers` and `ephemeralContainers`, and keep `image` required, in `pkg/apis/core/validation/validation.go` (`Container.restoreFrom`; FR-024)
- [ ] T076 [US2] Add the gate option for `restoreFrom` in `pkg/apis/core/validation/pod_validation_options.go` (FR-049)
- [ ] T077 [US2] Drop `restoreFrom` on create and update when the gate is off, in `pkg/api/pod/util.go`. Pods that already use the field keep it (FR-050)
- [ ] T078 [US2] Run `make update` for the validations and conversions in `pkg/apis/core/v1/zz_generated.validations.go` (depends on T074, T075)
- [ ] T079 [US2] Add `CheckpointRestoreSource restore_from = <number from T001>` to `ContainerConfig`, and the message `CheckpointRestoreSource { archive_path, digest }`, in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. The field carries the local archive path and digest only (research D5; depends on T001, T003)
- [ ] T080 [US2] Run `make update` to regenerate the CRI protobuf output (`api.pb.go`) from T079 (depends on T079)
- [ ] T081 [US2] Pass `Container.restoreFrom` into the `CreateContainer` config in `pkg/kubelet/kuberuntime/kuberuntime_container.go`. The image is still set for identity (depends on T080)
- [ ] T082 [US2] Resolve the restore source through one seam in `pkg/kubelet/checkpoint/resolve.go`. It maps `restoreFrom` (name, namespace defaulting to the Pod's) to a `ContainerCheckpoint`, so a `get` check can be added later without rewriting callers (`Container.restoreFrom.namespace`; research D13; FR-026)
- [ ] T083 [US2] Fetch and cache the archive per digest in `pkg/kubelet/checkpoint/restore_cache.go`, under the checkpoints directory. Concurrent restores share one fetch (FR-031; `ContainerCheckpoint.status.archive.digest`)
- [ ] T084 [US2] Fetch archives through the shared store client (T036) with the node-scoped credentials from T060 (research D4; depends on T060)
- [ ] T085 [US2] Set the restore source (archive path and digest) on the CRI `ContainerConfig` in `pkg/kubelet/kuberuntime/kuberuntime_container.go` (depends on T079, T083)
- [ ] T086 [US2] Show `CheckpointNotReady` as the waiting reason, with `ContainerCreating` as the state, in `pkg/kubelet/kubelet_pods.go` while the checkpoint is not `Completed` (FR-025; existing reason at `kubelet_pods.go:89`)
- [ ] T087 [US2] Map any restore failure to `RestoreFailed` in `pkg/kubelet/kuberuntime/kuberuntime_container.go` and `pkg/kubelet/kubelet_pods.go`. Never start a cold container (FR-030)
- [ ] T088 [US2] Report `RestoreFailed` with a message that names the archive when the archive is missing in the store, using `ContainerCheckpoint.status.reason` value `ArchiveMissing` (edge case)
- [ ] T089 [US2] Emit `Restored` and `RestoreFailed` on the restoring Pod, and `RestoreSettingsDiffer` when the Pod's security settings differ from the archive, in `pkg/kubelet/kubelet.go` (FR-028, FR-032, FR-047)
- [ ] T090 [US2] Apply the archive's process identity, capabilities, security profiles and mounts, and the Pod spec's env, volumes and service account token, in `pkg/kubelet/kuberuntime/kuberuntime_container.go` (FR-027, FR-029)
- [ ] T091 [US2] Record restore count, outcome and duration in `pkg/kubelet/metrics/` (FR-046)

**Checkpoint**: A Pod restores from a checkpoint in another namespace. Failures show `RestoreFailed` and never start a cold container.

---

## Phase 6: User Story 4 - Freeze a compromised container for a security investigation (Priority: P2)

**Goal**: A responder captures a `Forensic` checkpoint in any namespace with no node access. Retention holds the archive until its end date.

**Independent Test**: As a user bound to `checkpoint-responder` with no node access, create a `Forensic` checkpoint in a namespace they cannot otherwise access. It has a retention end date, cannot be deleted early, and the responder can download it.

**Dependency**: The independent test needs the archive download from US7 (T130–T135). The spec states this dependency. Implement US7's download before running this story's test.

### Tests for User Story 4

- [ ] T092 [P] [US4] Integration test in `test/integration/checkpoint/forensic_test.go`: a `checkpoint-responder` with no namespace access creates a `Forensic` checkpoint in any namespace (US4 scenario 1, FR-033)
- [ ] T093 [P] [US4] Integration test in `test/integration/checkpoint/forensic_test.go`: a `Forensic` checkpoint with no retention set gets a retention end 90 days after capture (US4 scenario 2, FR-034)
- [ ] T094 [P] [US4] Integration test in `test/integration/checkpoint/forensic_test.go`: retention can be extended, and a shorter value is rejected (US4 scenarios 3 and 4, FR-036, SC-008)
- [ ] T095 [P] [US4] Integration test in `test/integration/checkpoint/forensic_test.go`: delete before the retention end returns 409 and names the time. After the time, delete succeeds and removes the archive (US4 scenario 5, FR-035, FR-037, SC-008)
- [ ] T096 [P] [US4] Unit test in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go` for retention update rules and the delete guard (depends on T017)

### Implementation for User Story 4

- [ ] T097 [US4] Add the non-aggregated `checkpoint-responder` ClusterRole in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. It grants create on `containercheckpoints` and get on `containercheckpoints/archive`, and nothing on nodes or workloads. Install it only when the gate is on (FR-033, FR-045, FR-050; research D12)
- [ ] T098 [US4] Require `purpose: Forensic` for a create that only the responder role authorizes, in `pkg/registry/checkpoint/containercheckpoint/strategy.go`. RBAC cannot filter on a field, so the registry enforces it (`ContainerCheckpoint.spec.purpose`; FR-033). Record the decision in research D12
- [ ] T099 [US4] Accept `spec.retentionEndTime` at create only for `Forensic` checkpoints, in `pkg/registry/checkpoint/containercheckpoint/strategy.go` (`ContainerCheckpoint.spec.retentionEndTime`; FR-034)
- [ ] T100 [US4] Set `spec.retentionEndTime` to capture time plus 90 days in `pkg/controller/checkpoint/controller.go` when a `Forensic` capture is recorded and no value is set. Use `config` from T023 (`ContainerCheckpoint.spec.retentionEndTime`; FR-034)
- [ ] T101 [US4] Allow `spec.retentionEndTime` to move only later, in `pkg/registry/checkpoint/containercheckpoint/strategy.go` `ValidateUpdate` (`ContainerCheckpoint.spec.retentionEndTime`; FR-036)
- [ ] T102 [US4] Refuse delete of a `Forensic` checkpoint before `spec.retentionEndTime` with 409 Conflict, in `pkg/registry/checkpoint/containercheckpoint/strategy.go` `BeforeDelete`. The message names the retention end time (`ContainerCheckpoint.spec.retentionEndTime`; FR-035)
- [ ] T103 [US4] Add the `checkpoint.k8s.io/archive` finalizer while an archive exists, in `pkg/controller/checkpoint/archive_finalizer.go` (`ContainerCheckpoint.metadata`; FR-039)
- [ ] T104 [US4] On delete, delete the archive from the store in `pkg/controller/checkpoint/archive_finalizer.go`, and remove the finalizer only after the store delete succeeds. If the delete fails, keep the object, set `ArchiveDeleteFailed`, and emit the `ArchiveDeleted` event on success (FR-039, FR-047; edge case: store deleted)
- [ ] T105 [US4] Once a `Forensic` retention end has passed, allow the object to be deleted in the same way as any other checkpoint, in `pkg/registry/checkpoint/containercheckpoint/strategy.go` (FR-037)

**Checkpoint**: Forensic captures are retained, cannot be shortened or deleted early, and are removed with their archive after the end date.

---

## Phase 7: User Story 5 - Move a preemptible workload to another node (Priority: P2)

**Goal**: An opted-in Job's Pod is checkpointed before eviction on node reclaim, and its replacement restores from that checkpoint on another node.

**Independent Test**: Run a Job whose Pod opts in on a node that is drained with a termination notice. A `Migration` checkpoint completes before eviction, and the replacement on another node restores from it.

**Dependency**: Requires T004 (EvictionResponder holds the eviction) and US6 (T117–T123, for the `Never` skip).

### Tests for User Story 5

- [ ] T106 [P] [US5] Integration test in `test/integration/checkpoint/migration_test.go`: a Pod is opted in only when its controller owner is a Job and the Pod template sets `checkpoint.k8s.io/migrate-on-preemption: "true"` (FR-009; research D8)
- [ ] T107 [P] [US5] Integration test in `test/integration/checkpoint/migration_test.go`: an EvictionRequest on an opted-in Pod creates a `Migration` checkpoint, and the eviction proceeds after it completes (US5 scenario 1, SC-009, FR-010)
- [ ] T108 [P] [US5] Integration test in `test/integration/checkpoint/migration_test.go`: a Pod that did not opt in gets no checkpoint and is evicted as before (US5 scenario 2)
- [ ] T109 [P] [US5] Integration test in `test/integration/checkpoint/migration_test.go`: a Pod marked `Never` gets no checkpoint and is evicted at once, even when its Job opted in (US5 scenario 3, FR-007)
- [ ] T110 [P] [US5] Integration test in `test/integration/checkpoint/migration_test.go`: a failed checkpoint, or one that reaches the deadline (set low in the test), records a `CheckpointFailed` event on the Pod and the eviction still proceeds (US5 scenario 4, FR-011, SC-009)

### Implementation for User Story 5

- [ ] T111 [US5] Implement the opt-in check in `pkg/controller/checkpoint/migration/optin.go`. Honour the annotation only when the Pod's controller owner is a Job (FR-009; research D8)
- [ ] T112 [US5] Implement the EvictionResponder in `pkg/controller/checkpoint/migration/responder.go`. It registers on opted-in Pods' `spec.evictionResponders` and creates one `Migration` `ContainerCheckpoint` per container (FR-010; research D8)
- [ ] T113 [US5] Wait for the `Migration` checkpoint to reach `Completed` or `Failed`, or for the deadline (default 90s, from T023), before the responder completes. Then the eviction proceeds (`ContainerCheckpoint.status.phase`; FR-010, FR-011)
- [ ] T114 [US5] On failure or deadline, emit a `CheckpointFailed` event on the Pod and let the eviction proceed. A failed checkpoint never blocks reclaim (FR-011; SC-009)
- [ ] T115 [US5] For a `Migration` checkpoint, stop the container only after the archive is stored, in `pkg/kubelet/checkpoint/capture.go` (FR-005)
- [ ] T116 [US5] Skip the migration checkpoint for Pods annotated `checkpoint.k8s.io/policy: Never` in `pkg/controller/checkpoint/migration/responder.go`. The responder must not wait on a checkpoint that the policy check (T121) will refuse (depends on T121; FR-007)

**Checkpoint**: Opted-in Jobs migrate on reclaim. Failures and deadlines evict as before.

---

## Phase 8: User Story 6 - Opt a workload out of checkpointing permanently (Priority: P2)

**Goal**: A Pod annotated `checkpoint.k8s.io/policy: Never` cannot be checkpointed by any user, responder or controller, for any purpose.

**Independent Test**: Annotate a Pod with `checkpoint.k8s.io/policy: Never`. A `Diagnostic`, a `Forensic` and a `Migration` checkpoint request each fail with `PolicyNever`, and no archive is written.

### Tests for User Story 6

- [ ] T117 [P] [US6] Integration test in `test/integration/checkpoint/policy_test.go`: `Diagnostic`, `Forensic` and `Migration` requests for a `Never` Pod each end `Failed` with `PolicyNever`, and no archive is written (US6 scenario 1, SC-006)
- [ ] T118 [P] [US6] Integration test in `test/integration/checkpoint/policy_test.go`: a responder's request for a `Never` Pod is refused with `PolicyNever` (spec edge case)
- [ ] T119 [P] [US6] Integration test in `test/integration/checkpoint/policy_test.go`: any other annotation value, or no annotation, does not block capture (US6 scenario 2)
- [ ] T120 [P] [US6] Unit test in `pkg/kubelet/checkpoint/policy_test.go`: the kubelet guard refuses capture for a `Never` Pod and writes no archive (research D7)

### Implementation for User Story 6

- [ ] T121 [US6] Check the source Pod's `checkpoint.k8s.io/policy` annotation in `pkg/controller/checkpoint/policy.go`. A `Never` value sets `Failed` with `PolicyNever` before any node work, for every purpose and requester (`ContainerCheckpoint.status.reason`; FR-007; research D7)
- [ ] T122 [US6] Add the kubelet-side guard in `pkg/kubelet/checkpoint/policy.go`. It refuses a `Never` capture before the runtime call (research D7; FR-007)
- [ ] T123 [US6] Confirm that a restore into a `Never` Pod behaves like any other Pod, in `pkg/kubelet/checkpoint/resolve.go`. The annotation controls capture only (US6 scenario 3)

**Checkpoint**: Policy `Never` is enforced at the controller and the kubelet.

---

## Phase 9: User Story 7 - Download and import checkpoint archives (Priority: P3)

**Goal**: Users with `view` download an archive that matches its digest. Users can register an archive made elsewhere so that it can be restored.

**Independent Test**: Download a completed archive through the API and confirm its digest matches the recorded one. Import an external archive and confirm it becomes `Completed` and can be restored.

### Tests for User Story 7

- [ ] T124 [P] [US7] Integration test in `test/integration/checkpoint/archive_test.go`: a `view` user downloads the archive, and the `Digest` header and bytes match `status.archive.digest` (US7 scenario 1, SC-007, FR-042)
- [ ] T125 [P] [US7] Integration test in `test/integration/checkpoint/archive_test.go`: a user with no access to the namespace gets 403 (US7 scenario 2, FR-041)
- [ ] T126 [P] [US7] Integration test in `test/integration/checkpoint/archive_test.go`: a download is recorded in the audit log (FR-048)
- [ ] T127 [P] [US7] Integration test in `test/integration/checkpoint/import_test.go`: an import checkpoint pointing at an existing external archive becomes `Completed` with archive metadata, and no capture runs (US7 scenario 3, FR-012, FR-013)
- [ ] T128 [P] [US7] Integration test in `test/integration/checkpoint/import_test.go`: a missing artifact gives `Failed` naming it, and a non-checkpoint archive gives `Failed` naming the unexpected format (US7 scenario 4, FR-014)
- [ ] T129 [P] [US7] Unit test in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`: a digest mismatch is reported as an error (FR-042)

### Implementation for User Story 7

- [ ] T130 [US7] Add the archive subresource handler in `pkg/registry/checkpoint/containercheckpoint/archive/rest.go`. It checks `get` on `containercheckpoints/archive` in the object's namespace (FR-041)
- [ ] T131 [US7] Stream the blob from the store with server-side credentials in `pkg/registry/checkpoint/containercheckpoint/archive/rest.go`. Set `Digest: sha256=<hex>` and `Content-Length`. Return 404 with `ArchiveMissing` when the object is not `Completed` or the archive is missing, and 502 with the store reason when the store is unreachable (research D10; `ContainerCheckpoint.status.archive`)
- [ ] T132 [US7] Register the `containercheckpoints/archive` subresource in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` (depends on T130)
- [ ] T133 [US7] Record each download in the audit log from `pkg/registry/checkpoint/containercheckpoint/archive/rest.go`, and record create, update and delete of all new objects through the existing audit policy (FR-048)
- [ ] T134 [US7] Implement the kubectl download command in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`. It verifies the digest after download and reports a mismatch as an error (FR-042)
- [ ] T135 [US7] Register the `checkpoint download` command in the kubectl command tree in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` (depends on T134)
- [ ] T136 [US7] Read the archive metadata for an import in `pkg/controller/checkpoint/import.go`. It fills `status.archive` and `status.summary` from the archive, with no capture (`ContainerCheckpoint.spec.source.import`, `ContainerCheckpoint.status.archive`; FR-012, FR-013)
- [ ] T137 [US7] Set `Failed` with `ImportArtifactMissing` or `ImportFormatUnexpected` in `pkg/controller/checkpoint/import.go`. Each message names the artifact or the format (`ContainerCheckpoint.status.reason`; FR-014)
- [ ] T138 [US7] Skip import checkpoints in the node capture path. Import has no node binding, so `pkg/kubelet/checkpoint/capture_controller.go` must not act on them (FR-012)
- [ ] T139 [US7] Emit the `Imported` event on the checkpoint in `pkg/controller/checkpoint/import.go` (FR-047)
- [ ] T140 [US7] Validate `spec.source.import` (`store`, `archivePath`) in `pkg/apis/checkpoint/validation/validation.go` (`ContainerCheckpoint.spec.source`; depends on T012)
- [ ] T141 [P] [US7] Unit test in `pkg/controller/checkpoint/import_test.go` for metadata fill-in and the two failure reasons (FR-013, FR-014)
- [ ] T142 [US7] Confirm that a `view` role grants `get` on `containercheckpoints/archive` and nothing else in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (FR-043)

**Checkpoint**: Archives can be downloaded with a digest check, and external archives can be imported.

---

## Phase 10: User Story 8 - Clean up checkpoints automatically (Priority: P3)

**Goal**: Non-forensic checkpoints expire after their time-to-live, and deleting a checkpoint also deletes its archive.

**Independent Test**: Create a `Diagnostic` checkpoint with a short time-to-live. After it completes and the time-to-live passes, the object and its archive are removed.

### Tests for User Story 8

- [ ] T143 [P] [US8] Integration test in `test/integration/checkpoint/ttl_test.go`: a non-forensic checkpoint is removed with its archive after the time-to-live from completion (US8 scenario 1, SC-010, FR-038)
- [ ] T144 [P] [US8] Integration test in `test/integration/checkpoint/ttl_test.go`: a changed time-to-live applies from the completion time (US8 scenario 2)
- [ ] T145 [P] [US8] Integration test in `test/integration/checkpoint/ttl_test.go`: a user delete removes the archive from the store (US8 scenario 3, FR-039)
- [ ] T146 [P] [US8] Unit test in `pkg/controller/checkpoint/ttl_test.go`: `Forensic` checkpoints are never removed by the TTL controller (FR-038)

### Implementation for User Story 8

- [ ] T147 [US8] Implement the TTL controller in `pkg/controller/checkpoint/ttl.go`. It removes non-`Forensic` checkpoints after completion time plus `spec.timeToLive`, with a default of 7 days from config T023 (`ContainerCheckpoint.spec.timeToLive`; FR-038)
- [ ] T148 [US8] Allow the owner to change `spec.timeToLive` and nothing else of the spec, in `pkg/registry/checkpoint/containercheckpoint/strategy.go` (`ContainerCheckpoint.spec.timeToLive`; FR-040)
- [ ] T149 [US8] Route TTL removal through the archive finalizer from T103, so the archive is deleted before the object is removed (FR-039; depends on T103)

**Checkpoint**: Completed checkpoints clean up on their own, and their archives go with them.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Gate-off regression, the remaining verification, and the review items the spec leaves open.

- [ ] T150 [P] Confirm the gate-off regression. `pkg/kubelet/server/server.go` and `pkg/kubelet/server/auth.go` are unchanged, and the existing tests in `pkg/kubelet/server/` and `test/e2e_node/checkpoint_container.go` pass unchanged (FR-050, SC-012)
- [ ] T151 [P] Add `test/integration/checkpoint/gate_off_test.go`. With the gate off, `checkpoint.k8s.io` is not served, `restoreFrom` is dropped, and the new roles are absent (FR-050)
- [ ] T152 [P] Add the feature tag for the new flows in `test/e2e/feature/feature.go` (plan.md Source Code)
- [ ] T153 [P] Verify that every event reason in FR-047 is emitted, and that the `checkpoint` metrics in FR-046 are registered (`pkg/controller/checkpoint/metrics/`, `pkg/kubelet/metrics/`)
- [ ] T154 Record the sig-auth review item for cross-namespace restore (FR-026) and the node-credential edge review (research D4) in `specs/001-checkpoint-restore-api/research.md`. Add the policy-author note from spec Assumptions to the feature's docs
- [ ] T155 Run `make update`, then `make verify`. Expect no diff after `make update` and a clean `make verify` (quickstart §1)
- [ ] T156 Run the unit suites in quickstart §2: `make test WHAT=./pkg/controller/checkpoint`, `./pkg/kubelet/server`, `./pkg/kubelet/kuberuntime`, `./pkg/registry/checkpoint/...` and `./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`
- [ ] T157 Run `make test-integration WHAT=./test/integration/checkpoint` and `make test-e2e-node FOCUS="Checkpoint"` with the gates from quickstart §3–§4

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T003 block US2, and T004 blocks US5.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US3 (Phase 3)**: Depends on Foundational. Stores are a prerequisite for US1 capture (FR-022).
- **US1 (Phase 4)**: Depends on Foundational and US3 (stores and probe).
- **US2 (Phase 5)**: Depends on US1 (archive format and capture output) and T003.
- **US4 (Phase 6)**: Depends on US1 (capture). Its independent test needs US7's download (T130–T135).
- **US5 (Phase 7)**: Depends on US1, US2 and US6 (policy skip), and T004.
- **US6 (Phase 8)**: Depends on US1 (capture path).
- **US7 (Phase 9)**: Depends on US1 (capture output). Download (T130–T135) is needed by US4's test.
- **US8 (Phase 10)**: Depends on US1 and the archive finalizer (T103 in US4).
- **Polish (Phase 11)**: Depends on the stories that are in scope.

### User Story Dependencies

- **US3 (P1)**: Foundational. Independent of other stories, and a prerequisite for US1.
- **US1 (P1)**: Depends on US3. Independent of US2, US4 to US8.
- **US2 (P1)**: Depends on US1.
- **US4 (P2)**: Depends on US1. Its test uses US7's download.
- **US5 (P2)**: Depends on US1, US2 and US6.
- **US6 (P2)**: Depends on US1. Independent of US2, US4, US5.
- **US7 (P3)**: Depends on US1. Its download is used by US4.
- **US8 (P3)**: Depends on US1, and on the finalizer from US4.

### Within Each User Story

- Tests are written and should fail before implementation
- Validation and registry before controller and kubelet
- Generated code (`make update`) runs after the type changes that cause it
- Core implementation before integration

### Parallel Opportunities

- Setup tasks T002, T003 and T004 can run in parallel
- Foundational tasks marked [P] can run in parallel, after T005 and T006 for gated code
- Within a story, tests marked [P] run in parallel, as do the store-validation tasks T028–T030
- US1 and US6 share the capture path, so they should be done one at a time

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, run together
Task: "T038 integration capture in test/integration/checkpoint/capture_test.go"
Task: "T039 integration source checks in test/integration/checkpoint/capture_test.go"
Task: "T041 unit test in pkg/controller/checkpoint/capture_queue_test.go"
Task: "T042 e2e_node Diagnostic capture in test/e2e_node/checkpoint_restore.go"
```

---

## Implementation Strategy

### MVP First (Foundational, US3, then US1)

1. Complete Phase 1: Setup (T001–T004)
2. Complete Phase 2: Foundational (T005–T024). This blocks all stories
3. Complete Phase 3: US3 stores. This is a prerequisite for capture
4. Complete Phase 4: US1 capture
5. **STOP and VALIDATE**: run the US1 independent test. A namespace user with no node access reaches `Completed`

The MVP is therefore US3 and US1. US1 alone cannot upload without a `Ready` store.

### Incremental Delivery

1. Setup + Foundational: the gate, types and registry are in place, gate off by default
2. Add US3 + US1: capture works and is verified
3. Add US2: restore works across namespaces. It is the first Alpha milestone
4. Add US4 + US7 download + US8: forensics, download and retention
5. Add US5 + US6: migration and policy. Policy goes in before regulated namespaces enable capture
6. Add US7 import and Polish

### Parallel Team Strategy

After Foundational and US3 are complete, US1 runs first. Once US1 lands:

- Developer A: US2 (restore), gated on T003
- Developer B: US6 (policy), then US5 (migration), gated on T004
- Developer C: US7 (download and import), then US4 (forensics) and US8 (TTL)

---

## Decisions Made Without Clarification

Recorded here because no one was available to answer. Each decision is open to review.

1. **Test tasks are included.** The spec does not ask for TDD, but the plan names integration, e2e_node and unit exit checks per phase, and AGENTS.md requires tests. Test tasks are marked per story.
2. **US3 is placed before US1.** All three P1 stories share the same priority, and capture cannot upload to a store that is not `Ready` (FR-022). Priority ties are broken by dependency, so US3 moves first in the phase order.
3. **US4 and US7 have a cross-dependency.** The spec says US4 depends on the download in US7. The phase order keeps the spec's priority order, so US4's test runs after T130–T135.
4. **Policy (US6) is ordered after US5 in the phase list, with dependencies noted.** US5's `Never` skip (T116) depends on T121. The spec's order is kept.
5. **Shared OCI store client at `pkg/checkpoint/store/`** (T036). The plan does not name it. The probe, kubelet upload and fetch, archive download and deletion all need the same registry access, so one package avoids four copies. The client library comes from T002.
6. **Purpose restriction for `checkpoint-responder` is enforced in the registry** (T098). RBAC cannot filter by field, so the spec's "Forensic only" rule would otherwise be unenforced for responders.
7. **Store-reference resolution** (T030): `storeRef.name` resolves only inside the checkpoint's namespace. The cluster default is used by omitting `storeRef`. The data model's "name the default store" wording is read this way.
8. **Operator credentials for the default store** (T034) come from a Secret that the controller config names. The spec does not say how the operator supplies them.
9. **Open review items** (T154) are not blocking work. Cross-namespace restore authorization (FR-026) and the node credential edge (research D4) are recorded for sig-auth and security review, as the spec requires.
10. **Runtime support** (T003) is an external dependency. US2 is blocked until containerd and CRI-O confirm the CRI restore source. The other stories do not depend on it.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its spec user story
- Each story has an independent test, listed above its tasks
- Generated files are regenerated with `make update`, never edited by hand
- Commit after each phase, following the AGENTS.md commit rules
