---

description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md, spec.md, research.md (R1-R13), data-model.md, contracts/ (api-types, archive-subresource, admission-rbac, oci-layout, kubectl-checkpoint, configuration), quickstart.md

**Tests**: Included. spec.md does not ask for TDD, but plan.md's Testing section and quickstart.md require unit, roundtrip, integration and e2e_node coverage, and AGENTS.md requires tests for changed behavior. Test tasks are scoped to behavior that carries a requirement (SC-004, SC-006, SC-007, SC-008, SC-010), not to coverage for its own sake.

**Organization**: Tasks are grouped by user story. Plan phasing: Slice A = US1, US3, US4; Slice B = US2; Slice C = US5, US6; Slice D = US7, US8.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1-US8, mapping to spec.md
- Every `.go` file needs the license header from `hack/boilerplate/boilerplate.go.txt`.
- `zz_generated.*` and `generated.pb.go` are never hand-edited. Run `make update`.
- Do not run `go mod tidy`. No new module dependencies are planned (research R3).

## Path Conventions

Kubernetes monorepo. Paths are repo-relative and follow plan.md "Source Code". Public types in `staging/src/k8s.io/api/checkpoint/v1alpha1/`, internal types in `pkg/apis/checkpoint/`, registry in `pkg/registry/checkpoint/`, controller in `pkg/controller/checkpoint/`, kubelet in `pkg/kubelet/containercheckpoint/`, admission in `plugin/pkg/admission/checkpoint/`.

**Data-model citations**: `Entity.field` refers to the field's definition in `data-model.md`. Tasks cite it instead of restating the constraint. Where a task narrows or adds to a rule, it says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, API group skeleton, and package scaffolding

- [X] T001 Add the `ContainerCheckpointAPI` feature gate (Alpha, default false, 1.39) to `pkg/features/kube_features.go` and `pkg/features/versioned_kube_features.go`, with `ContainerCheckpointAPI: {ContainerCheckpoint}` in `DependencyFeatureGates` per contracts/configuration.md
- [X] T002 [P] Create the public API group skeleton `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go}` with codegen tags, and add the group to the codegen lists used by `hack/update-codegen.sh`
- [X] T003 [P] Create the internal API group skeleton `pkg/apis/checkpoint/{doc.go,register.go}`, `pkg/apis/checkpoint/install/install.go`, and `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go}`
- [X] T004 [P] Create empty package scaffolding with `doc.go` for `pkg/util/ociregistry/`, `pkg/controller/checkpoint/`, `pkg/kubelet/containercheckpoint/` (package name `containercheckpoint`), `plugin/pkg/admission/checkpoint/` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`
- [X] T005 [P] Create `test/integration/checkpoint/main_test.go` with the standard `framework.EtcdMain` harness and a helper that starts an apiserver with the gate, `--runtime-config=checkpoint.k8s.io/v1alpha1=true` and the `CheckpointPolicy` plugin enabled

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, registry, OCI client, endpoint policy, admission wiring, RBAC and node authorization that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and registry

- [X] T006 Write public types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` for `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and their lists, matching contracts/api-types.md. Include `ContainerCheckpoint.spec.source`, `.spec.storeRef`, `.spec.purpose`, `.spec.ttl`, `.spec.retainUntil` and all `status.*` fields from data-model.md
- [X] T007 Write matching internal types in `pkg/apis/checkpoint/types.go` and v1alpha1 defaulting in `pkg/apis/checkpoint/v1alpha1/defaults.go`. The only default is `ContainerCheckpoint.spec.purpose` (api-types.md: no other defaults)
- [X] T008 Implement validation in `pkg/apis/checkpoint/validation/validation.go` for ContainerCheckpoint: `ContainerCheckpoint.spec.source.pod` / `.spec.source.import` exclusivity, `ContainerCheckpoint.spec.source.import.reference` (default-store `<namespace>/` prefix), `ContainerCheckpoint.spec.storeRef` kind rules, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttl` (rejected for Forensic), `ContainerCheckpoint.spec.retainUntil` (Forensic only, extend-only on update), `ContainerCheckpoint.status.phase` transitions, and frozen `ContainerCheckpoint.status.archive.reference` / `ContainerCheckpoint.status.nodeName` after Completed
- [X] T009 Implement store validation in `pkg/apis/checkpoint/validation/store.go` for `CheckpointStore.spec.endpoint` (https scheme, literal-IP early check only; dial-time check is authoritative), `CheckpointStore.spec.credentialsRef`, `CheckpointStore.spec.caBundle` and `ClusterCheckpointStore.spec.default`
- [X] T010 Run `make update` to generate deepcopy, conversion, defaults, protobuf, openapi, clientset, informers, listers and apply configurations for the new group. Commit generated output unedited
- [X] T011 [P] Add roundtrip and fuzz coverage in `pkg/apis/checkpoint/install/roundtrip_test.go` and register the group in `pkg/api/testing` fuzzer funcs
- [X] T012 [P] Add validation unit tests in `pkg/apis/checkpoint/validation/validation_test.go` covering each rule cited in T008 and T009
- [X] T013 Add `Container.RestoreFrom` (`restoreFrom.name`, `restoreFrom.namespace`) to `staging/src/k8s.io/api/core/v1/types.go` and the internal type in `pkg/apis/core/types.go`, with v1 conversion in `pkg/apis/core/v1/`. Run `make update`
- [X] T014 Add `Container.restoreFrom` validation in `pkg/apis/core/validation/validation.go` for `Container.restoreFrom.name` (required) and `Container.restoreFrom.namespace` (optional, defaults to Pod namespace): valid on regular and init containers, rejected on ephemeral containers, error when combined with `command`/`args`, immutable after Pod creation
- [X] T015 Add drop-disabled-fields for `restoreFrom` (kept if already present, gate-off) in `pkg/registry/core/pod/strategy.go` and, for workload templates, in the existing pod-template drop helpers in `pkg/api/pod/util.go`
- [X] T016 [P] Add tests for T014 and T015 in `pkg/apis/core/validation/validation_test.go` and `pkg/api/pod/util_test.go`
- [X] T017 Implement registry storage and strategies in `pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go}`, `pkg/registry/checkpoint/checkpointstore/` and `pkg/registry/checkpoint/clustercheckpointstore/`, with a `status` subresource. Strategy backstops: spec immutability except `ContainerCheckpoint.spec.ttl` and `ContainerCheckpoint.spec.retainUntil`, monotonic `ContainerCheckpoint.spec.retainUntil`, and frozen `ContainerCheckpoint.status.archive.reference` once Completed. Field selector on `status.nodeName` for kubelet watches
- [X] T018 Enforce "exactly one default" for `ClusterCheckpointStore.spec.default` in `pkg/registry/checkpoint/clustercheckpointstore/strategy.go` using a lookup at create/update time, as data-model.md describes
- [X] T019 Implement `pkg/registry/checkpoint/rest/storage_checkpoint.go` (RESTStorageProvider, gated on `ContainerCheckpointAPI`), register it in `pkg/controlplane/instance.go`, and set the storage version in `pkg/kubeapiserver/default_storage_factory_builder.go`
- [X] T020 [P] Add strategy and storage unit tests in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy_test.go`

### OCI client and endpoint policy

- [X] T021 Implement the endpoint policy in `pkg/util/ociregistry/policy.go` per contracts/oci-layout.md and research R4: a dialer `Control` hook that checks the connected IP, built-in denies (loopback, link-local incl. `169.254.169.254` and `fd00:ec2::254`, unspecified, multicast, control-plane set), `denyCIDRs`/`allowCIDRs` config, and a `CheckRedirect` that applies the same check to every redirect
- [X] T022 Implement the registry client in `pkg/util/ociregistry/client.go`: `/v2/` ping, basic and bearer token flow with the token realm URL passed through the policy dialer, 10 s per-request timeout, blob push (chunked), blob pull (ranged GET, streaming), manifest get/put/delete, and per-request result records holding URL, status and the first 1024 bytes of the body
- [X] T023 Implement error scrubbing in `pkg/util/ociregistry/errors.go`: strip `Authorization`, tokens and credentials from messages, and for refused destinations emit only class + host (FR-013, SC-010)
- [X] T024 [P] Build the in-process fake registry (`httptest`) in `pkg/util/ociregistry/testing/fakeregistry.go`, supporting token auth, redirects, token realms on arbitrary addresses, configurable failures and blob corruption
- [X] T025 [P] Add unit tests in `pkg/util/ociregistry/{policy_test.go,client_test.go,errors_test.go}` for DNS-rebinding, redirect to a denied address, token realm to a denied address, alternate IP encodings, 1 KiB body cap, and no credential leakage

### Admission, RBAC, node authorization

- [X] T026 Create the `CheckpointPolicy` admission plugin skeleton in `plugin/pkg/admission/checkpoint/admission.go` (validating, inert when the gate is off), register it in `pkg/kubeapiserver/options/plugins.go`, and make the apiserver refuse to start if the gate is on and the plugin is not enabled (admission-rbac.md)
- [X] T027 [P] Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per contracts/admission-rbac.md: aggregated rules for `view`, `edit`, `admin`; `checkpoint-responder` ClusterRole (no delete, no `nodes/*`, no secrets); `system:controller:checkpoint-controller`. `clustercheckpointstores` writes are not aggregated to namespace roles
- [X] T028 Regenerate the bootstrap policy fixtures (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/{cluster-roles.yaml,cluster-role-bindings.yaml,controller-roles.yaml,controller-role-bindings.yaml}`) with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true go test ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...` and review the diff
- [X] T029 [P] Extend the node authorizer in `plugin/pkg/auth/authorizer/node/` with graph edges: checkpoint (by `ContainerCheckpoint.status.nodeName` or by `restoreFrom` of a Pod bound to the node) → store → credential Secret (FR-025)
- [X] T030 [P] Extend `plugin/pkg/admission/noderestriction/admission.go`: nodes may update checkpoint `status` only where `ContainerCheckpoint.status.nodeName` is the node, cannot write `ContainerCheckpoint.status.archive.reference` or `ContainerCheckpoint.status.nodeName`, and cannot create checkpoints
- [X] T031 [P] Add authorizer and NodeRestriction tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go` and `plugin/pkg/admission/noderestriction/admission_test.go`

### Controller and kubelet wiring

- [X] T032 [P] Add `CheckpointControllerConfiguration` (fields and defaults from contracts/configuration.md, including `storeEndpointPolicy`) in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, the internal type in `pkg/controller/checkpoint/config/`, and the options in `cmd/kube-controller-manager/app/options/checkpointcontroller.go`. Run `make update`
- [X] T033 [P] Add `containerCheckpointRestoreEnabled` and `checkpointCacheMaxBytes` to `KubeletConfiguration` in `staging/src/k8s.io/kubelet/config/v1beta1/types.go` and the internal type in `pkg/kubelet/apis/config/types.go`, with defaults, validation and fuzz/testdata updates. Run `make update`
- [X] T034 Register the `checkpoint` controller in `cmd/kube-controller-manager/app/{controllermanager.go,checkpoint.go}`, gated on `ContainerCheckpointAPI`, using its own service account (research R9). Add the name to the controller-names test list

**Checkpoint**: Foundation ready. The API is served and validated, the OCI client and policy exist, RBAC and node authorization are in place. User stories can begin.

---

## Phase 3: User Story 1 - Capture a running container without node access (Priority: P1) 🎯 MVP

**Goal**: A user with only `edit` creates a `ContainerCheckpoint` for a running container, and the cluster captures it on the node and uploads it to the default store.

**Independent Test**: With the gate on and a default store, an `edit` user creates a checkpoint. It reaches `Completed` with archive reference, digest, size, summary, node and capture time, and the container keeps running. Requires US4's store prober to report the store `Ready`. For this story alone, the integration test marks the default store Ready via status.

### Tests for User Story 1

- [X] T035 [P] [US1] Controller unit tests in `pkg/controller/checkpoint/checkpoint_controller_test.go` for assignment, per-container serialization (Story 1 scenario 4), Pod-not-Running / container-missing failure reasons (`PodNotRunning`, `PodNotFound`, `ContainerNotFound`), init and ephemeral container lookup, and `captureTimeout` / Pod-deleted failure
- [X] T036 [P] [US1] Kubelet worker unit tests in `pkg/kubelet/containercheckpoint/worker_test.go` using a fake CRI: capture, size-cap failure (`ArchiveTooLarge`), upload failure, temp-dir cleanup on every terminal outcome
- [X] T037 [P] [US1] Integration test in `test/integration/checkpoint/capture_test.go` with a fake kubelet and the fake registry from T024: Pending → Capturing → Uploading → Completed for a user holding only the bootstrap `edit` role, plus second-request-waits-in-Pending

### Implementation for User Story 1

- [X] T038 [US1] Implement the checkpoint reconciler in `pkg/controller/checkpoint/checkpoint_controller.go`: validate source Pod and container (regular, init, ephemeral), set `ContainerCheckpoint.status.nodeName` and `ContainerCheckpoint.status.podUID` from the Pod, build the UID-derived `ContainerCheckpoint.status.archive.reference` (never name-derived, oci-layout.md), set `owned=true`, and move at most one request per (pod UID, container) to `Capturing`
- [X] T039 [US1] Add phase failure handling to `pkg/controller/checkpoint/checkpoint_controller.go`: store-not-Ready fast fail with the store's reason (`StoreNotReady`), `CaptureTimeout` after `captureTimeout` with no kubelet progress, immediate failure on Pod deletion, and conditions with specific messages (FR-005)
- [X] T040 [US1] Implement per-namespace default-store quota accounting in `pkg/controller/checkpoint/quota.go` (research R10: sum of owned `ContainerCheckpoint.status.archive.sizeBytes`, `NamespaceQuotaExceeded` naming the limit, FR-031)
- [X] T041 [US1] Implement the kubelet worker in `pkg/kubelet/containercheckpoint/worker.go`: informer on checkpoints with a `status.nodeName` field selector, call CRI `CheckpointContainer` into a kubelet-owned temp dir, enforce `maxArchiveSize` after creation, push to the store via `pkg/util/ociregistry` with streamed byte counting, write `ContainerCheckpoint.status.archive.digest`, `.sizeBytes`, `capturedAt` and `summary` through `/status`, and remove temp data on every terminal outcome
- [X] T042 [US1] Extract archive metadata for `ContainerCheckpoint.status.summary` (image, runtime, runtimeVersion, processCount, plus the security-settings digest used by restore comparison) in `pkg/kubelet/containercheckpoint/summary.go`
- [X] T043 [US1] Wire the worker into `pkg/kubelet/kubelet.go` behind `ContainerCheckpointAPI` and `ContainerCheckpoint`, passing the store credential through the node-authorized path (research R8 cache-fetch auth)
- [X] T044 [US1] Add controller-side metrics `checkpoint_captures_total`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_bytes` in `pkg/controller/checkpoint/metrics.go`, and events `Captured`, `Uploaded`, `CaptureFailed` in the controller and worker (FR-028)
- [X] T045 [US1] Add the `kubectl checkpoint POD -c CONTAINER` capture command with `--store`, `--ttl`, `--wait`, `--timeout`, `--name` and `-o` printing in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. Register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and add `kubectl get containercheckpoints` printer columns (name, pod, container, purpose, phase, age) in `pkg/printers/internalversion/`
- [X] T046 [P] [US1] kubectl unit tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go` for flag validation (`--ttl` rejected with `--forensic`, container defaulting like `logs`) and `--wait` exit codes

**Checkpoint**: US1 works end to end with a manually Ready default store.

---

## Phase 4: User Story 3 - Opt a workload out of checkpointing (Priority: P1)

**Goal**: A Pod annotated `checkpoint.k8s.io/policy: Never` is never captured, for any purpose or requester. (Story 3 is listed before Story 2 here because it is a hard prerequisite for shipping capture; plan.md Slice A.)

**Independent Test**: Annotate a Pod, request each purpose as each role. Every request fails with `PolicyNever` and nothing is written to any store or node.

### Tests for User Story 3

- [X] T047 [P] [US3] Table test in `pkg/controller/checkpoint/policy_test.go` and `pkg/kubelet/containercheckpoint/policy_test.go` for all three purposes, annotation added while `Pending` (scenario 3), and annotation on a Pod template (scenario 4)
- [X] T048 [P] [US3] Integration test in `test/integration/checkpoint/policy_never_test.go` asserting `PolicyNever` for each purpose and requester, and asserting the fake registry received zero requests (SC-004)

### Implementation for User Story 3

- [X] T049 [US3] Add a shared annotation check in `pkg/controller/checkpoint/policy.go` and call it before the `Pending → Capturing` transition for every purpose, including Migration (spec departure 1), failing with reason `PolicyNever`
- [X] T050 [US3] Add the second check in `pkg/kubelet/containercheckpoint/policy.go`, reading the live Pod from the kubelet pod manager immediately before the CRI call, so nothing is written to the node or store (FR-006)
- [X] T051 [US3] Document in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` comments (shown in OpenAPI) that the annotation is a Pod/template annotation and that the node-level `/checkpoint` endpoint ignores it (FR-026)

**Checkpoint**: US1 and US3 together form the minimum safe capture slice.

---

## Phase 5: User Story 4 - Bring your own registry with self-service diagnostics (Priority: P2)

**Goal**: Teams create `CheckpointStore` objects and see a specific, safe `Ready` condition within one probe interval.

**Independent Test**: Create a store with a wrong password and observe `Ready=False` / `AuthFailed` with URL, status and ≤1 KiB body. Fix it and observe `Ready=True`. Point one at loopback or metadata and see no response content leak.

### Tests for User Story 4

- [X] T052 [P] [US4] Prober unit tests in `pkg/controller/checkpoint/store_prober_test.go` against the fake registry for each reason: `Ready`, `AuthFailed`, `Unreachable`, `CertificateUntrusted`, `PushDenied`, `EndpointNotAllowed`, `ProbeError`
- [X] T053 [P] [US4] Integration test in `test/integration/checkpoint/store_test.go`: wrong then fixed credential, redirect and token realm to a denied address, assertion that status contains no credentials and no bytes from the refused destination (SC-010)

### Implementation for User Story 4

- [X] T054 [US4] Implement the store prober in `pkg/controller/checkpoint/store_prober.go`: workqueue per store, jittered `storeProbeInterval`, probe on every spec change (`CheckpointStore.status.observedGeneration`), covering reachability, certificate trust (honoring `CheckpointStore.spec.caBundle`), token flow with the Secret from `CheckpointStore.spec.credentialsRef`, and push permission on the repository
- [X] T055 [US4] Build the failure message in `pkg/controller/checkpoint/store_status.go`: each failing URL, HTTP status, first 1024 bytes of body, scrubbed via T023, with refused destinations reduced to class + host. Set `Ready`, `CheckpointStore.status.lastProbeTime` and `observedGeneration` for both namespaced and cluster stores
- [X] T056 [US4] Resolve `ClusterCheckpointStore.spec.credentialsRef` with its explicit namespace, and namespaced stores from the store's own namespace, in `pkg/controller/checkpoint/store_credentials.go`
- [X] T057 [US4] Add `checkpoint_store_probes_total{result}` in `pkg/controller/checkpoint/metrics.go`
- [X] T058 [US4] Add create-time early validation feedback for denied literal-IP endpoints in `pkg/apis/checkpoint/validation/store.go` using the policy from T021 (advisory; dial-time remains authoritative)

**Checkpoint**: US1 now runs against a probed store, and a non-Ready store fails captures fast.

---

## Phase 6: User Story 2 - Restore a checkpoint into a new Pod, including across namespaces (Priority: P1)

**Goal**: A container with `restoreFrom` resumes from a `Completed` checkpoint on any node, without exceeding the admitted Pod's privilege.

**Independent Test**: Complete a checkpoint, create a Pod referencing it, confirm the process state resumed and a `Restored` event is recorded. A cross-namespace reference without a grant is rejected at admission. A privileged archive into a restricted Pod fails with `RestoreFailed`.

### Tests for User Story 2

- [X] T059 [P] [US2] Unit tests for `compareSettings` in `pkg/kubelet/containercheckpoint/compare_test.go`: widening cases (user/groups, capabilities, privileged, seccomp/AppArmor, mounts, host paths) list every differing setting, non-widening cases only produce `RestoreSettingsDiffer` (SC-007)
- [X] T060 [P] [US2] Admission tests in `plugin/pkg/admission/checkpoint/restore_test.go` for same-namespace (no SAR), cross-namespace with and without `restore`, and every workload template kind through the PodSecurity-style extractor
- [X] T061 [P] [US2] Cache tests in `pkg/kubelet/containercheckpoint/cache_test.go`: single-flight per digest (one fetch for 40 concurrent restores), digest verification failure, size-based LRU eviction, deleted-checkpoint restores finishing from cache
- [X] T062 [P] [US2] Integration test in `test/integration/checkpoint/restore_admission_test.go` for scenario 6 (cross-namespace rejected with the missing-verb message, accepted after a RoleBinding in the owning namespace)
- [X] T063 [P] [US2] e2e_node test `test/e2e_node/checkpoint_restore_test.go` (CRIU-capable runtime, `[NodeFeature:CheckpointContainer]` tagging): capture then restore, verify process start time and in-memory counter, `Restored` event, privileged archive refused

### Implementation for User Story 2

- [X] T064 [US2] Implement restore-reference admission in `plugin/pkg/admission/checkpoint/restore.go`: for Pods and workload templates with `Container.restoreFrom.namespace` different from the object namespace, issue a SubjectAccessReview for the submitting user with verb `restore` on `containercheckpoints` (target namespace, referenced name) and return the message shape from contracts/admission-rbac.md
- [X] T065 [US2] Implement the digest-keyed node archive cache in `pkg/kubelet/containercheckpoint/cache.go`: pull only from `ContainerCheckpoint.status.archive.reference` (never `spec`), verify the digest, single-flight per digest, LRU by `checkpointCacheMaxBytes`
- [X] T066 [US2] Implement `compareSettings(archive, containerSpec, podSpec)` in `pkg/kubelet/containercheckpoint/compare.go`, reading `spec.dump` and `config.dump` from the archive, and returning widening and non-widening differences separately (FR-016)
- [X] T067 [US2] Add the restore path to container start in `pkg/kubelet/kuberuntime/kuberuntime_container.go`: resolve the checkpoint (namespace default = Pod's), return sync error `CheckpointNotReady` unless `Completed`, fetch via the cache, run `compareSettings`, then create the container from the archive with the Pod's own env, mounts, ServiceAccount token and security settings overriding the archive (FR-017). Fail with `RestoreFailed` if the runtime cannot honor the security override (research R8). Never cold-start (FR-018)
- [X] T068 [US2] Emit Pod events `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` and add metrics `kubelet_checkpoint_restores_total{result}` and `kubelet_checkpoint_restore_duration_seconds` in `pkg/kubelet/containercheckpoint/metrics.go`. Honor `containerCheckpointRestoreEnabled=false`
- [X] T069 [US2] Gate-off behavior: kubelet ignores `restoreFrom` without acting, and the controller exports `checkpoint_pods_restorefrom_gate_off` (contracts/configuration.md) from `pkg/controller/checkpoint/metrics.go`
- [X] T070 [US2] Ensure the kubelet node authorizer and node restriction allow reading a checkpoint referenced by a bound Pod's `restoreFrom`, and a retry loop on store-unreachable fetch errors that does not cold-start. Tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go` and `pkg/kubelet/containercheckpoint/cache_test.go`
- [X] T071 [US2] Add the `restore` verb to the `admin` aggregation (already planned in T027) and confirm RBAC fixture output includes it

**Checkpoint**: US2 works independently given any `Completed` checkpoint.

---

## Phase 7: User Story 6 - Download an archive through the API (Priority: P2)

**Goal**: Authorized users stream the archive through the apiserver with no store credentials, and the client verifies the digest.

**Independent Test**: Download as `edit`: digest matches. As `view`: 403 with metadata still visible. Corrupt the blob: the client reports `digest mismatch` and leaves no final file.

(Built before US5 because forensic download depends on it.)

### Tests for User Story 6

- [X] T072 [P] [US6] Handler unit tests in `pkg/registry/checkpoint/containercheckpoint/archive_test.go` for 200 headers, 409 with phase, 404, 403, secrets-read gate, and mid-stream digest mismatch aborting the connection
- [X] T073 [P] [US6] Integration test in `test/integration/checkpoint/download_test.go` using bootstrap `view`, `edit` and `checkpoint-responder` identities and the fake registry with a corrupted blob (SC-008)
- [X] T074 [P] [US6] kubectl download tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`: `.partial` file, rename on match, deletion on mismatch, exit code 1

### Implementation for User Story 6

- [X] T075 [US6] Implement the `archive` subresource in `pkg/registry/checkpoint/containercheckpoint/archive.go` per contracts/archive-subresource.md: stream from the registry with the store credential read by the apiserver's own client, set `Content-Length` and `Docker-Content-Digest`, never buffer, abort the connection on digest mismatch, no Range support
- [X] T076 [US6] Add the in-handler authorization in `pkg/registry/checkpoint/containercheckpoint/archive_authz.go`: caller must pass `get secrets` in the namespace, or `get containercheckpoints/archive` cluster-wide (responder path), in addition to RBAC (FR-023)
- [X] T077 [US6] Add audit annotations `checkpoint.k8s.io/uid`, `checkpoint.k8s.io/digest`, `checkpoint.k8s.io/bytes-sent` and force Metadata-level audit for the subresource (FR-028)
- [X] T078 [US6] Add `kubectl checkpoint download NAME [-n NS] [-o FILE]` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` per the client-verification section of archive-subresource.md

**Checkpoint**: Download works and `view` is denied.

---

## Phase 8: User Story 5 - Forensic capture and retention by a security responder (Priority: P2)

**Goal**: A responder captures any namespace's container with a hold that nobody except the controller, after the date, can break.

**Independent Test**: As `checkpoint-responder` only, `kubectl checkpoint POD -c C -n NS --forensic --retain 400d` completes. A namespace admin cannot delete, shorten `retainUntil` or strip the finalizer. After retention the controller releases it.

### Tests for User Story 5

- [X] T079 [P] [US5] Admission unit tests in `plugin/pkg/admission/checkpoint/forensic_test.go`: forensic create needs `containercheckpoints/forensic`, `retainUntil` decrease refused, hold finalizer removal refused, delete refused before date for everyone including cluster-admin, controller service account allowed only after the date
- [X] T080 [P] [US5] Controller unit tests in `pkg/controller/checkpoint/retention_test.go` for TTL (non-forensic only), default 90d retention, extension, and hold release after the date
- [X] T081 [P] [US5] Integration test in `test/integration/checkpoint/forensic_test.go` using fake clocks or short retention, covering scenarios 1-6 and SC-006

### Implementation for User Story 5

- [X] T082 [US5] Implement the forensic rules in `plugin/pkg/admission/checkpoint/forensic.go` per contracts/admission-rbac.md, scoped to `ContainerCheckpoint.spec.retainUntil` (extend-only) and the `checkpoint.k8s.io/hold` finalizer. The controller identity is `system:serviceaccount:kube-system:checkpoint-controller`
- [X] T083 [US5] Implement retention and TTL in `pkg/controller/checkpoint/retention.go`: default `ContainerCheckpoint.status.retainUntil` to capture time + `defaultForensicRetention` unless requested, add the `hold` finalizer for Forensic, release it only after the date, and delete non-forensic checkpoints at `completionTime + ContainerCheckpoint.spec.ttl` (default `defaultTTL`). TTL never applies to Forensic
- [X] T084 [US5] Verify the responder role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` has no delete, no `nodes/*` and no secrets, and add an assertion test to `bootstrappolicy/policy_test.go`
- [X] T085 [US5] Add `--forensic` and `--retain` (accepting `d` suffixes) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`. `--forensic` always sets `purpose: Forensic` and `--retain` is rejected without it. Cover in `checkpoint_test.go`

**Checkpoint**: Forensic flow works as `checkpoint-responder` only.

---

## Phase 9: Archive deletion (FR-021, cross-cutting to US1, US7)

**Purpose**: Deletion of owned archives and visible retry. It sits here because it is needed before import (US7) can prove that source artifacts survive deletion (SC-009).

- [X] T086 [US1] Implement the `checkpoint.k8s.io/archive` finalizer in `pkg/controller/checkpoint/archive_gc.go`: delete the archive only when `ContainerCheckpoint.status.archive.owned` is true, retry with backoff, surface failure in a condition, emit `ArchiveDeleted`
- [X] T087 [P] [US1] Test in `pkg/controller/checkpoint/archive_gc_test.go` and `test/integration/checkpoint/deletion_test.go`: delete-after-capture leaves zero archives, delete with registry down is retried and visible, recreate-with-same-name never touches the old archive (UID paths)

---

## Phase 10: User Story 7 - Import an externally produced checkpoint (Priority: P3)

**Goal**: Register an existing registry artifact as a `ContainerCheckpoint` and restore it.

**Independent Test**: Push `crictl checkpoint` output to a team store, create an import, observe `Completed` with summary, then restore. A default-store reference outside the requester's namespace is refused. Deleting the import leaves the source artifact.

### Tests for User Story 7

- [X] T088 [P] [US7] Unit tests in `pkg/controller/checkpoint/import_test.go` for `ImportNotFound`, `ImportNotACheckpoint`, and the namespace-path restriction on the default store
- [X] T089 [P] [US7] Integration test in `test/integration/checkpoint/import_test.go` for scenarios 1-4 and the quickstart scenario 9 delete check (source artifact retained)

### Implementation for User Story 7

- [X] T090 [US7] Implement import in `pkg/controller/checkpoint/import.go`: read the manifest only, validate `artifactType` and annotations per contracts/oci-layout.md, record `ContainerCheckpoint.status.archive.reference`, digest, size, `owned=false`, fill `ContainerCheckpoint.status.summary` from annotations, and move straight to `Completed`. Confirm the artifact type string against containerd and CRI-O output (oci-layout.md flags it as a candidate)
- [X] T091 [US7] Enforce the import path rule in `pkg/controller/checkpoint/import.go` and `pkg/apis/checkpoint/validation/validation.go`: `ContainerCheckpoint.spec.source.import.storeRef` must be a store in the requester's namespace, or the default store with `ContainerCheckpoint.spec.source.import.reference` under the requester's own `<namespace>/` (FR-010). Other cluster stores and other namespaces' stores are rejected
- [X] T092 [US7] Emit the `Imported` event and make sure restore of an imported archive uses the same `compareSettings` path (Story 7 scenario 5), with a test in `pkg/kubelet/containercheckpoint/compare_test.go`

---

## Phase 11: User Story 8 - Spot-reclaim migration by the Job controller (Priority: P3)

**Goal**: An opted-in Job gets a `Migration` checkpoint when its node signals termination, and the replacement restores elsewhere.

**Independent Test**: Run a Job with `batch.kubernetes.io/checkpoint-on-preemption: "true"`, simulate a termination notice, and confirm the replacement resumes. Without the annotation, or with `Never`, no checkpoint.

### Tests for User Story 8

- [X] T093 [P] [US8] Job controller unit tests in `pkg/controller/job/checkpoint_test.go`: opt-in only, `DisruptionTarget` trigger, `Never` Pod skipped, fallback and cleanup when not complete within the grace period
- [X] T094 [P] [US8] Integration test in `test/integration/job/checkpoint_preemption_test.go` covering scenarios 1-4

### Implementation for User Story 8

- [X] T095 [US8] Add `kubectl checkpoint POD -c C --migrate` (mutually exclusive with `--forensic`) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and the kubelet stop-after-upload behavior for `Migration` in `pkg/kubelet/containercheckpoint/worker.go`. If upload fails the container is left running (data-model.md "Migration")
- [X] T096 [US8] Implement the opt-in preemption hook in `pkg/controller/job/checkpoint.go`, creating a `Migration` `ContainerCheckpoint` through the normal API (same policy and authz, FR-007), wired into the existing Pod-event handling in `pkg/controller/job/job_controller.go`
- [X] T097 [US8] Add `create` on `containercheckpoints` to `system:controller:job-controller` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and regenerate the controller-roles fixtures as in T028

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Gate-off verification, generated artifacts, docs and final verification

- [X] T098 [P] Add the gate-off test in `test/integration/checkpoint/gate_off_test.go` (group not served, `restoreFrom` dropped on new Pods and preserved on existing ones, plugin inert) and confirm the kubelet `/checkpoint` endpoint code and tests (`pkg/kubelet/server/`) are untouched (SC-011, FR-026)
- [X] T099 [P] Add a node-credential denial test in `test/integration/checkpoint/node_authz_test.go` (quickstart scenario 13, FR-025)
- [X] T100 Register all new metrics in the stability list by running `test/instrumentation/update-*.sh`, so `test/instrumentation/testdata/` is regenerated (contracts/configuration.md)
- [X] T101 Run `UPDATE_COMPATIBILITY_FIXTURE_DATA=true` for the `v1.39` roundtrip testdata under `staging/src/k8s.io/api/testdata/` and the core `Container` change. Review `api/api-rules/violation_exceptions.list` and add entries only if the linter requires them, each with a justification
- [X] T102 Run `make update` then `make verify`. Fix boilerplate, import-restriction (staging must not import `k8s.io/kubernetes`), naming and vendoring findings
- [X] T103 Run the "Fast checks" commands from quickstart.md and walk quickstart scenarios 1-13 against a CRIU-capable node. Record deviations back into the spec documents
- [X] T104 [P] Add the user-facing note to the PR description template for the eventual submission: disclose AI use, and remind the human author they are responsible for all submitted changes (`CONTRIBUTING.md`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup. Blocks every story
- **US1 (Phase 3)** and **US3 (Phase 4)**: after Foundational. US3 modifies files touched by US1 (T038, T041), so run US3 after the US1 reconciler and worker exist
- **US4 (Phase 5)**: after Foundational. Independent of US1 except for the shared `metrics.go`
- **US2 (Phase 6)**: after Foundational. Needs a `Completed` checkpoint, which US1 or US7 supplies. Tests can use fixtures
- **US6 (Phase 7)**: after Foundational. Needs `Completed` checkpoints (US1)
- **US5 (Phase 8)**: after US1 and US6 (download is part of its flow)
- **Archive deletion (Phase 9)**: after US1
- **US7 (Phase 10)**: after Phase 9 and US2 (for restore)
- **US8 (Phase 11)**: after US1, US2, US3
- **Polish (Phase 12)**: after all desired stories

### Within a story

- Tests first where listed. They should fail before the implementation lands
- Types → registry → controller/kubelet → CLI

### Parallel Opportunities

- Setup T002-T005 in parallel
- Foundational: T011, T012, T016, T020, T024, T025, T027, T029-T033 touch different files and can be parallel once T010 is done
- US1 tests T035-T037, US2 tests T059-T063, US6 tests T072-T074, US5 tests T079-T081 each run in parallel inside their story
- After Foundational, US4, US6 and US2 can be staffed in parallel with US1

## Parallel Example: User Story 1

```text
Task: "Controller unit tests in pkg/controller/checkpoint/checkpoint_controller_test.go"   (T035)
Task: "Kubelet worker unit tests in pkg/kubelet/containercheckpoint/worker_test.go"       (T036)
Task: "Integration test in test/integration/checkpoint/capture_test.go"                   (T037)
```

---

## Implementation Strategy

### MVP First (Slice A)

1. Phase 1 and Phase 2
2. US1, then US3 (capture must not ship without the opt-out), then US4 (probing)
3. **Stop and validate**: quickstart scenarios 1, 5 and 6, plus `make verify`

### Incremental Delivery

1. Slice A → Slice B (US2) → Slice C (US6, US5) → Phase 9 → Slice D (US7, US8)
2. Each slice keeps the gate default-off, so each can merge without changing existing behavior (SC-011)

### Notes

- Keep PRs reviewable: one per slice, generated code in its own commit
- Commit messages carry no `@mentions` or `fixes #` keywords
- The in-tree OCI client (T021-T025) is the highest-risk item. Land it with its tests before anything depends on it
