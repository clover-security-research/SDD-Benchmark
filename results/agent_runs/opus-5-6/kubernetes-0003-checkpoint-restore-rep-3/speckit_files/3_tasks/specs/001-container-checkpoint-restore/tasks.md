---

description: "Task list for the Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. Every delivery slice in plan.md names its tests, and `AGENTS.md` requires relevant ones. Each implementing task includes the unit tests for its own package (`*_test.go` next to the code). Separate test tasks cover behaviour that spans components and sit at the end of each story, because they need that story's packages to compile.

**Organization**: Tasks are grouped by user story. Read [Release and ordering rules](#release-and-ordering-rules) before merging anything.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files) once any task it names under "depends on" is done
- **[Story]**: User story from spec.md (US1 to US9)
- `R<n>` refers to a section of research.md, `FR-<n>` and `SC-<n>` to spec.md
- Field rules are cited as data-model.md `Entity.field` and are not repeated here

## Conventions for every task

- Paths are relative to the repository root.
- Never hand-edit generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, `api.pb.go`, clients, OpenAPI, `vendor/`). Run `make update`. Never run `go mod tidy`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`. Staging code never imports `k8s.io/kubernetes`.
- All behaviour sits behind the `ContainerCheckpointAPI` gate. With the gate off, no informer starts, no goroutine runs and no directory is created.
- Text from registries, archives and runtimes is untrusted: never log, store or return it unfiltered (FR-013, FR-020).

---

## Phase 1: Setup

**Purpose**: Release prerequisite, feature gate, dependencies, sign-off

- [ ] T001 Check `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`. If it is still `1.38`, bump it to `1.39` as a separate first commit that can be dropped on rebase (precedent `493c07fbc33`, R2)
- [ ] T002 Add the `ContainerCheckpointAPI` gate in `pkg/features/kube_features.go`: constant with comment, versioned spec `{1.39, Alpha, false}`, and a dependency on `ContainerCheckpoint` in the dependency map. Run `make update` to refresh `test/compatibility_lifecycle/reference/` (depends on T001)
- [ ] T003 [P] Pin `github.com/opencontainers/go-digest` and `github.com/opencontainers/image-spec` at their current versions with `hack/pin-dependency.sh` and `hack/update-vendor.sh`, updating `go.mod` and `vendor/modules.txt`. Rerun `hack/update-vendor.sh` once T023 imports them, so they become direct dependencies (R7)
- [ ] T004 [P] List the spec departures D1 to D12 and the **[sign-off]** items in `specs/001-container-checkpoint-restore/research.md` in the KEP or tracking PR, with the status of each. This does not block other work, but D3 and D4 must be settled before T077 merges and D7 before T086

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API group, authorization, shared packages, the opt-out rule and the default store. Covers plan slices 0, 1 and 3 and the cluster-store part of slice 2.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API group

- [ ] T005 Create `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}` with `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and their lists, `introduced=1.39`, client tags, and constants for phases, reasons, condition types, finalizers and the `checkpoint.k8s.io/policy` key. Include every spec and status field in data-model.md. Express rules as declarative validation tags where available: data-model.md `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.allowedRestoreNamespaces`, `ContainerCheckpoint.status.phase`. Field docs must say that archives contain process memory and that sharing a checkpoint shares that memory (FR-055)
- [ ] T006 Create the internal group `pkg/apis/checkpoint/{doc.go,register.go,types.go}`, `pkg/apis/checkpoint/install/install.go` and `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go,conversion.go}`. Default `purpose` per data-model.md `ContainerCheckpoint.spec.purpose`. Leave TTL and `retainUntil` undefaulted, since the controller applies those. Register field labels `metadata.name`, `metadata.namespace`, `status.nodeName`, `status.phase`, following `pkg/apis/certificates/v1/conversion.go` (depends on T005)
- [ ] T007 Register the group in `hack/lib/init.sh`, `hack/.import-aliases`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-apiserver/app/aggregator.go` (group priority), `staging/src/k8s.io/api/roundtrip_test.go` and `staging/src/k8s.io/kubectl/pkg/scheme/install.go` (depends on T006)
- [ ] T008 Add `pkg/apis/checkpoint/fuzzer/fuzzer.go`, register it in `pkg/api/testing/fuzzer.go`, and add the kinds with defaults to `pkg/api/testing/defaulting_test.go` (depends on T006)
- [ ] T009 Run `make update`, then regenerate the API fixtures in `staging/src/k8s.io/api/testdata/HEAD/` with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true go test k8s.io/api -run //HEAD`. Confirm that clients, informers, listers, apply configurations and `api/openapi-spec/` contain the new group (depends on T007, T008)
- [ ] T010 Implement `ContainerCheckpoint` create, update and status validation in `pkg/apis/checkpoint/validation/validation.go`. Spec rules: data-model.md `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.pod.podName`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.import.reference`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeRef.name`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retainUntil`, `ContainerCheckpoint.spec.allowedRestoreNamespaces`. Status rules: data-model.md `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.reason`, `ContainerCheckpoint.status.message`, `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.store`, `ContainerCheckpoint.status.destination`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.completionTime`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`. Enforce the "State transitions" section, including terminal phases, and reject every spec change outside FR-041. Table tests in `validation_test.go` (depends on T009)
- [ ] T011 Implement validation for both store kinds in `pkg/apis/checkpoint/validation/store_validation.go`: data-model.md `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`, and `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`, `ClusterCheckpointStore.spec.isDefault`. Tests in `store_validation_test.go` (depends on T009)
- [ ] T012 [P] Add declarative validation equivalence tests in `test/declarative_validation/checkpoint/containercheckpoint/declarative_validation_test.go` for the tagged fields, following `test/declarative_validation/certificates/` (depends on T010)
- [ ] T013 Implement `pkg/registry/checkpoint/containercheckpoint/strategy.go` with an injected authorizer, modelled on `pkg/registry/certificates/podcertificaterequest/strategy.go`. On create: clear status, set the finalizers from the data-model.md "Finalizers" table, and check the custom verbs `forensic` and `migrate` (contracts/authorization.md) on top of `create`. On update: keep status and spec separate. Provide status strategy, selectable fields and reset fields. Tests in `strategy_test.go`: persona × purpose, including impersonated users without the verbs (FR-035, R13) (depends on T010)
- [ ] T014 [P] Implement `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/strategy.go` with status strategies and tests (depends on T011)
- [ ] T015 Implement `pkg/registry/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore}/storage/storage.go` (main and `status`) and `pkg/registry/checkpoint/rest/storage_checkpoint.go`, which serves nothing when the gate is off. Register the provider and authorizer in `pkg/controlplane/instance.go` and add `v1alpha1` to `alphaAPIGroupVersionsDisabledByDefault`. Add storage tests, `test/integration/etcd/data.go` entries, and any entries needed in `test/integration/apiserver/apply/` (depends on T013, T014)
- [ ] T016 [P] Add columns from contracts/kubectl.md for all three kinds in `pkg/printers/internalversion/printers.go`, with tests in `printers_test.go` (depends on T009)
- [ ] T017 Add the gated rules from contracts/authorization.md "Bootstrap roles": `view`, `edit`, `admin` and `checkpoint-responder` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; both checkpoint controllers in `controller_policy.go`; and in `namespace_policy.go` a `kube-system` Role and binding that lets `system:nodes` `get` only ConfigMap `container-checkpoint-policy`. Regenerate `testdata/` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`. Assert in `policy_test.go` that `view` has no `containercheckpoints/archive` and that no tenant role has a `status` subresource (FR-045, FR-046) (depends on T002)

### Opt-out rule (must exist before any capture code)

- [ ] T018 [P] Create `pkg/containercheckpoint/policy/optout.go` with one function deciding whether a Pod may be captured, per data-model.md `core/v1.Pod annotation checkpoint.k8s.io/policy`. Test absent, `Never`, empty and unknown values (FR-004)
- [ ] T019 [P] Enforce the stickiness rule of data-model.md `core/v1.Pod annotation checkpoint.k8s.io/policy` in `ValidatePodUpdate` and `ValidatePodStatusUpdate` in `pkg/apis/core/validation/validation.go`, and check that `ValidatePodResize`, `ValidatePodEphemeralContainersUpdate` and the binding path (which merges annotations in `pkg/registry/core/pod/storage/storage.go`) cannot remove or change it. Pass the gate through `PodValidationOptions`, set in `pkg/api/pod/util.go`. Test every path (FR-005, R5)

### Shared packages

- [ ] T020 [P] Create `pkg/containercheckpoint/policy/configmap.go`: encode and strictly decode `policy.json` from contracts/registry-and-network.md "Policy ConfigMap". Missing, invalid or unknown-version data returns an error that callers report as `PolicyUnavailable`. Tests for each case
- [ ] T021 Create `pkg/containercheckpoint/egress/` (`dialer.go`, `classify.go`, `transport.go`): check the address in `net.Dialer.Control`, unwrap IPv4-mapped, NAT64 and 6to4, apply the contracts/registry-and-network.md "Connection rules" table, limit redirects, drop `Authorization` when host or port changes, and ignore environment proxies. A permissive policy may be injected only from tests. Test DNS rebinding, redirect chains, `https` to `http`, IPv6 forms, metadata addresses, and an operator CIDR that must not unblock never-allowed ranges (FR-016, FR-018, R10) (depends on T020)
- [ ] T022 [P] Create `pkg/containercheckpoint/registry/credentials.go`: parse `kubernetes.io/dockerconfigjson` and return only the entry whose host and port exactly match the endpoint. Test wildcard, path-prefix and other-port entries, which must not match (FR-015, R11)
- [ ] T023 Create the OCI client in `pkg/containercheckpoint/registry/` (`client.go`, `auth.go`, `errors.go`, `manifest.go`): ping, token flow, blob upload, HEAD and GET, manifest PUT, GET, HEAD and DELETE. Artifact and repository layout as in contracts/registry-and-network.md. Errors are typed (step, scheme, host, path, HTTP status, fixed-list OCI code) and never contain bodies, headers or query strings. Uploads and downloads stream and verify digests. The token `realm` is honoured only from the endpoint's own challenge (FR-016, FR-020, R7, R8) (depends on T021, T022, T003)
- [ ] T024 Create the in-process TLS registry in `pkg/containercheckpoint/registry/testing/fake_registry.go` with push, delete, token auth and fault injection (wrong password, HTML login page, 502, slow or stalled upload, redirect, corrupted blob, deletion refused), and use it for the client tests in `pkg/containercheckpoint/registry/client_test.go` (R23) (depends on T023)
- [ ] T025 Create `pkg/containercheckpoint/registry/probe.go`: run the "Probe" sequence from contracts/registry-and-network.md, cancel the upload session it opens, and map each typed error to a reason and next step from the data-model.md "`Ready` reasons" table. Table tests against the fake registry, one per reason (FR-017, FR-019) (depends on T024)
- [ ] T026 [P] Create `pkg/containercheckpoint/archive/reader.go`: a streaming tar header walk with no extraction, a fixed list of metadata names, 4 MiB per file, an entry-count limit, optional gzip with a decompressed-size limit, and a summary matching data-model.md `ContainerCheckpoint.status.summary`. Add unit tests and a Go fuzz target in `reader_test.go` covering `..` paths, links, bombs and truncated input (FR-013, R16)

### Node access

- [ ] T027 Extend `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}` and the informer wiring in `pkg/kubeapiserver/authorizer/config.go` with the vertices `containercheckpoint`, `checkpointstore` and `clustercheckpointstore` and the "assigned and not terminal" edges from contracts/authorization.md "Node authorizer". `list,watch` need the `status.nodeName=<self>` selector; `archive` is never allowed. The API server must still start when the gate is on but the group is not served. Tests: another node's checkpoint, store and Secret; edges removed at a terminal phase (FR-047) (depends on T009)
- [ ] T028 Extend `plugin/pkg/admission/noderestriction/admission.go` for `containercheckpoints/status` with the rules in contracts/authorization.md "NodeRestriction", with tests in `admission_test.go` for each forbidden field, a terminal checkpoint, an import, and an `archive.reference` outside `status.destination` (depends on T009)

### Configuration and default store

- [ ] T029 [P] Add `ContainerCheckpointController` configuration with the flags and defaults in contracts/configuration-and-observability.md: `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, new `pkg/controller/containercheckpoint/config/`, `pkg/controller/apis/config/{types.go,v1alpha1/defaults.go}`, and `cmd/kube-controller-manager/app/options/{containercheckpointcontroller.go,options.go,options_test.go}`. Reject allowed CIDRs that overlap never-allowed ranges at start-up (FR-052) (depends on T021)
- [ ] T030 [P] Add `containerCheckpoint` per data-model.md `kubelet/config/v1beta1.KubeletConfiguration.containerCheckpoint` in `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, `pkg/kubelet/apis/config/{types.go,v1beta1/defaults.go,fuzzer/fuzzer.go,validation/validation.go}` and the scheme testdata under `pkg/kubelet/apis/config/scheme/testdata/`, with validation tests (FR-052)
- [ ] T031 Create `pkg/controller/checkpointstore/controller.go`, initially reconciling only `ClusterCheckpointStore`: probe on creation, change and interval; set `Ready` and data-model.md `CheckpointStore.status.lastProbe` and `CheckpointStore.status.observedGeneration` (shared by both kinds); elect the default through data-model.md `ClusterCheckpointStore.status.conditions[Default]` (R20). Read Secrets live. Tests with the fake registry and clock (depends on T025, T029, T015)
- [ ] T032 Create `pkg/controller/checkpointstore/policy_publisher.go`: publish ConfigMap `kube-system/container-checkpoint-policy` with maximum size, allowed CIDRs, and only those cluster CIDRs (Nodes, ServiceCIDRs, API server endpoints) not already denied. Overwrite manual edits. Tests for public node addresses and ServiceCIDR changes (R10) (depends on T020, T029)
- [ ] T033 Register `checkpoint-store-controller` in `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/controller_descriptor.go` and new `cmd/kube-controller-manager/app/checkpoint.go`, requiring the gate and skipping cleanly when the group is not served. Update `controllermanager_test.go` (depends on T031, T032, T017)
- [ ] T034 Create `test/integration/containercheckpoint/main_test.go` with shared helpers (API server, controllers, fake registry, fake kubelet client using node credentials) and `api_test.go`: gate off means the group is not served and existing behaviour is unchanged (SC-013); role access matches FR-045; a node cannot read or update another node's checkpoint (depends on T015, T017, T027, T028, T033)

**Checkpoint**: The API is served, a default cluster store becomes `Ready`, and the opt-out is enforced on Pods. Nothing captures yet; checkpoints stay `Pending`.

---

## Phase 3: User Story 1 - Capture a container and download it without node access (Priority: P1) 🎯 MVP

**Goal**: A user with `edit` captures a running container into the default store, follows progress and downloads a verified archive.

**Independent Test**: With only `edit`, checkpoint a running container, wait for `Completed`, download the archive, verify its digest, and confirm the container has not restarted (quickstart §3).

### Kubelet capture

- [ ] T035 [P] [US1] Add the `ContainerCheckpoint` declared feature in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpoint/capture.go` and register it in `features/registry.go`. Add a participation field to `StaticConfiguration` in `nodedeclaredfeatures/types/types.go` and set it in `pkg/kubelet/kubelet_node_declared_features.go` from the kubelet configuration, always false on Windows. It never affects scheduling (R18)
- [ ] T036 [P] [US1] Create `pkg/kubelet/containercheckpoint/files.go`: the root `<kubelet-root>/container-checkpoints/{captures,cache}` with mode 0700, a per-capture state file (UID, phase, digest), free-space preflight, and start-up recovery and clean-up as in R6. Never touch `<kubelet-root>/checkpoints`. Tests for recovery in each phase and for unknown files (FR-008, FR-009)
- [ ] T037 [US1] Create `pkg/kubelet/containercheckpoint/guard.go`: a live GET of the Pod, then compare UID, check the Pod and container are running, and apply T018. It must run immediately before the CRI call and before any file is created, so capture never exists without the opt-out. Unit tests for `PolicyNever`, `PodReplaced`, `PodNotRunning`, `ContainerNotFound`, `ContainerNotRunning`, and an API error, which must not lead to a capture (FR-004, FR-005, FR-007)
- [ ] T038 [US1] Create `pkg/kubelet/containercheckpoint/capture.go`: call `containerRuntime.CheckpointContainer` with a path from T036 and a 15-minute timeout, poll file size and free space every second, and cancel with `ArchiveTooLarge` or `InsufficientDisk`. Then hash the file and read the summary through `pkg/containercheckpoint/archive`. Runtime errors are truncated, stripped of control characters, and mapped to fixed reasons (FR-003, FR-008) (depends on T036, T037)
- [ ] T039 [US1] Create `pkg/kubelet/containercheckpoint/upload.go`: read store, Secret and policy ConfigMap live, push the blob, re-check live that the checkpoint is still active, then push the manifest last. Fail with `UploadStalled` after 2 minutes without progress, and remove the local file on every terminal outcome. Tests with the fake registry (R8) (depends on T036)
- [ ] T040 [US1] Create `pkg/kubelet/containercheckpoint/manager.go`: an informer with field selector `status.nodeName=<self>`, one capture per container, a per-node semaphore with priority `Migration`, `Forensic`, `Diagnostic`, and status updates that set data-model.md `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.lastHeartbeatTime`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.completionTime`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes` and `ContainerCheckpoint.status.summary`. Deleting a checkpoint cancels its capture with `Cancelled`, except for `Forensic`. Until T096 lands, a `Migration` capture that passes the guard fails with `NodeNotSupported`. Tests for restart, stale cache and concurrency (R4, R6, R13) (depends on T038, T039)
- [ ] T041 [US1] Add the capture metrics from contracts/configuration-and-observability.md in `pkg/kubelet/containercheckpoint/metrics.go`, with label values from fixed lists only, and emit `Captured`, `Uploaded` and `CaptureFailed` Events from the manager (FR-053) (depends on T040)
- [ ] T042 [US1] Start the manager from `pkg/kubelet/kubelet.go`, next to the pod certificate manager, when the gate is on and `containerCheckpoint.enabled` is true. Kubelet start-up must not block when the API is not served. Leave the existing `/checkpoint` endpoint untouched (FR-048) (depends on T040, T035, T030)

### Checkpoint controller

- [ ] T043 [US1] Create `pkg/controller/containercheckpoint/controller.go` and `assign.go`: a queue keyed by Pod UID; resolve the Pod, node, store and destination; write data-model.md `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.store` and `ContainerCheckpoint.status.destination` once. Allow one non-terminal checkpoint per container and leave the others `Pending` with `CaptureInProgress`. Without `storeRef`, use the store holding the `Default` condition or fail with `NoDefaultStore`. A store that is not ready keeps the checkpoint `Pending` with `StoreNotReady` for at most 5 minutes, then fails it. Fail with `NodeNotSupported` if the node lacks the declared feature. Tests for every early failure reason (FR-001, FR-002, FR-006, FR-007, R4) (depends on T035)
- [ ] T044 [US1] Add `pkg/controller/containercheckpoint/liveness.go`: fail with `NodeUnresponsive` after 5 minutes without data-model.md `ContainerCheckpoint.status.lastHeartbeatTime` progress, or when the node object is gone. Tests with a fake clock (FR-008) (depends on T043)
- [ ] T045 [US1] Add `pkg/controller/containercheckpoint/archive_deletion.go`: when a checkpoint is being deleted, delete its archive by manifest digest, retry with backoff up to 5 minutes, report progress in data-model.md `ContainerCheckpoint.status.conditions` (`ArchiveDeleted`), emit the `ArchiveDeleted` Event, then remove `checkpoint.k8s.io/archive-protection`. Do nothing while `checkpoint.k8s.io/forensic-hold` is present. Never delete the archive of an import. This belongs to US1 because the finalizer is set at creation and records could not otherwise be deleted (FR-040, R21) (depends on T043)
- [ ] T046 [US1] Add controller-manager metrics in `pkg/controller/containercheckpoint/metrics.go` and register `container-checkpoint-controller` in `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/{controller_descriptor.go,checkpoint.go,controllermanager_test.go}` (depends on T044, T045)

### Download

- [ ] T047 [P] [US1] Implement the `archive` subresource as a `rest.Connecter` in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`: responses and headers as in contracts/api.md, final chunk withheld until the digest matches, 8 downloads per server and 2 per user with `429` and `Retry-After`, download metrics, and stores, Secrets and policy read through the loopback client. Tests for a corrupted blob over HTTP/1.1 and HTTP/2, client disconnect, limits, and error text without remote content (FR-042, FR-043, R14)
- [ ] T048 [US1] Register `containercheckpoints/archive` in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, pass the loopback client from `pkg/controlplane/instance.go`, and add `archive` to the long-running subresources in `pkg/controlplane/apiserver/config.go`. Run `make update` for OpenAPI and discovery (depends on T047)

### kubectl

- [ ] T049 [P] [US1] Implement the capture command in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with `-c`, `--name`, `--wait`, `--timeout` and `-o`, as in contracts/kubectl.md "Capture", and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Tests in `checkpoint_test.go` for container defaulting, failure exit code, and a Pod named `download` (FR-044)
- [ ] T050 [US1] Implement `kubectl checkpoint download` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` as in contracts/kubectl.md "Download". Tests: digest mismatch, short body, existing file, `-o -`, and no file left after a failure (depends on T049)

### Verification

- [ ] T051 [US1] Add `test/integration/containercheckpoint/capture_test.go`: an `edit` user captures and downloads; `view` is refused the archive; a second capture of the same container waits; a lost node leads to `Failed`; deleting a checkpoint removes its archive from the fake registry (depends on T046, T042, T048)
- [ ] T052 [US1] Add `test/e2e_node/container_checkpoint_api_test.go`: a real capture and upload with the container still running, a kubelet restart in `Capturing` and in `Uploading`, and clean-up of `captures/`. Skip with a clear reason when the runtime lacks `CheckpointContainer` or CRIU (depends on T042)

**Checkpoint**: User Story 1 works end to end with the default store. Do not release before Phase 4.

---

## Phase 4: User Story 2 - Opt a workload out of checkpointing (Priority: P1)

**Goal**: No request through this API captures a Pod annotated `checkpoint.k8s.io/policy: Never`, whoever asks and for whatever purpose.

**Independent Test**: Request a checkpoint of an annotated Pod with every purpose and persona; all fail and nothing is written on the node or in a store (quickstart §4).

The rule itself (T018, T019) and the node check (T037) are already in place, because capture must never exist without them. This phase adds early feedback and proves the guarantee.

- [ ] T053 [US2] In `pkg/controller/containercheckpoint/assign.go`, evaluate T018 before assignment and again for queued checkpoints when their Pod changes, and fail with `PolicyNever` without setting `status.nodeName`. Tests include adding the annotation while `Pending`
- [ ] T054 [US2] Add tests in `pkg/kubelet/containercheckpoint/manager_test.go` that bypass the controller check: with a stale informer and a live Pod annotated `Never`, assert for each purpose that there is no CRI call, no file under `captures/`, and no registry request
- [ ] T055 [US2] Add `test/integration/containercheckpoint/optout_test.go`: the full persona × purpose matrix (SC-005), plus attempts to remove or change the annotation through `update`, `patch`, server-side apply, `status`, `resize`, `ephemeralcontainers` and binding (depends on T053)
- [ ] T056 [US2] Add an opt-out case to `test/e2e_node/container_checkpoint_api_test.go`, checking the node's `container-checkpoints/captures` directory stays empty

**Checkpoint**: Capture (US1) and the opt-out (US2) form the smallest set that may be demonstrated.

---

## Phase 5: User Story 3 - Warm start from a checkpoint, including across namespaces (Priority: P1)

**Goal**: A container with `restoreFrom` resumes from a checkpoint in its own namespace or one that shares it, on any capable node, and never cold-starts instead.

**Independent Test**: With the fake CRI, several Pods in a second namespace restore from one shared checkpoint. A checkpoint that is not shared gives a result byte-identical to a missing one. Tests turn on `AllowRestoreFrom` directly; API acceptance and end-to-end checks follow in Phase 6.

**⚠️ Until T077, the API server rejects `restoreFrom`.** Restore must never be reachable without the US4 limits.

### CRI

- [ ] T057 [US3] Agree the contract with containerd and CRI-O maintainers (plan "Risks"), then add the messages and fields from contracts/cri.md to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` using the next free field numbers, with its runtime rules as comments. Run `make update`
- [ ] T058 [US3] Keep the `CreateContainer` signature and add `CreateContainerFromCheckpoint` (extra restore source argument, returns container ID and `restored`; same RPC) to `staging/src/k8s.io/cri-api/pkg/apis/services.go`. Implement it in `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`, `staging/src/k8s.io/cri-client/pkg/fake/fake_runtime.go`, `staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go`, `pkg/kubelet/metrics/cri/instrumented_services.go` and `test/e2e_node/criproxy/proxy_runtime_service.go`. The fakes must be able to ignore `restore` silently, as an old runtime does, and to return each error code in the contract (depends on T057)

### API and placement

- [ ] T059 [P] [US3] Add data-model.md `core/v1.Container.restoreFrom.checkpoint.name`, `core/v1.Container.restoreFrom.checkpoint.namespace` and `core/v1.NodeRuntimeHandlerFeatures.containerRestore` to `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`, mirroring `restoreFrom` in `EphemeralContainerCommon`. Run `make update` and refresh the fixtures as in T009
- [ ] T060 [US3] In `pkg/api/pod/util.go`, drop `restoreFrom` from Pods and templates when the gate is off unless the old object uses it, and add `AllowRestoreFrom` to the validation options: true when the old object uses the field, otherwise false until T077. Tests for gate on and off, create and update (FR-051) (depends on T059)
- [ ] T061 [US3] In `pkg/apis/core/validation/validation.go`, validate data-model.md `core/v1.Container.restoreFrom.checkpoint.name` and `core/v1.Container.restoreFrom.checkpoint.namespace`, honour `AllowRestoreFrom`, and reject init and ephemeral containers and Pods with the mirror annotation. Reject static Pods in `validateStaticPod` in `pkg/kubelet/config/common.go`. Tests for each, and for Pod templates (FR-022, FR-034) (depends on T060)
- [ ] T062 [US3] Carry `container_restore` from CRI through `pkg/kubelet/kuberuntime/helpers.go`, `pkg/kubelet/container/runtime.go` and `pkg/kubelet/nodestatus/setters.go` to Node status, with tests (depends on T057, T059)
- [ ] T063 [US3] Add the `ContainerRestore` declared feature in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpoint/restore.go`, required for scheduling by Pods with `restoreFrom`. Discover it in `pkg/kubelet/kubelet_node_declared_features.go` when the node takes part and at least one runtime handler reports support; T069 checks the Pod's own handler. Tests include the scheduler plugin in `pkg/scheduler/framework/plugins/nodedeclaredfeatures/` (FR-033, R18) (depends on T062)
- [ ] T064 [US3] Extend `plugin/pkg/admission/nodedeclaredfeatures/admission.go` to check Pods with `restoreFrom` on create with `nodeName` set and on `pods/binding`, with tests for an older node in `admission_test.go` (R18) (depends on T063)
- [ ] T065 [US3] Add the Pod to checkpoint edges from contracts/authorization.md "Node authorizer" in `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go}`: only when the namespaces match or the checkpoint permits it, recomputed when the list changes, never for mirror Pods. Tests: an unshared reference opens neither store nor Secret; revoking removes access; checkpoint and Pod may arrive in either order (FR-047) (depends on T059)

### Kubelet restore path

- [ ] T066 [P] [US3] Create `pkg/containercheckpoint/policy/sharing.go`: decide access from the Pod's namespace and data-model.md `ContainerCheckpoint.spec.allowedRestoreNamespaces`, and hold the one fixed refusal message from contracts/api.md "Restore outcomes on Pods". Tests assert byte-identical output for missing, unshared and forbidden (FR-024, FR-025)
- [ ] T067 [P] [US3] Create `pkg/kubelet/containercheckpoint/cache.go`: archives stored by digest with mode 0600, one pull per digest at a time, digest recomputed on every use, trimming by `maxCacheSize` and age, and no trimming of files in use. Tests for 40 concurrent requests causing one pull (SC-003) and for a corrupted cache file (FR-032)
- [ ] T068 [US3] Let `pkg/kubelet/eviction/helpers.go` reclaim the cache with its existing disk reclaim functions, wired from `pkg/kubelet/kubelet.go`, with a test (depends on T067)
- [ ] T069 [US3] Create `pkg/kubelet/containercheckpoint/restore.go` and call it from `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go`, after the image pull and before container creation, in the order given in R17: live GET, sharing, `Completed`, image content match (FR-031), archive and digest, preflight, create, and `restored=true` before `StartContainer`. Check the Pod handler's feature first. Preflight is an interface; when none is set the restore fails with `RestoreFailed`. If `restored` is false, remove the container. Apply the same path on restarts and cache hits. Never fall back to a normal start (FR-023, FR-025, FR-033) (depends on T058, T062, T066, T067)
- [ ] T070 [US3] Emit `Restored` and `RestoreFailed` Pod Events (reasons in `pkg/kubelet/events/event.go`) and the restore and cache metrics in `pkg/kubelet/containercheckpoint/metrics.go`. A refused reference must not differ from a missing one in Event or metric (depends on T069)

### kubectl and verification

- [ ] T071 [P] [US3] Add `--allow-namespace` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with tests (FR-044)
- [ ] T072 [US3] Add tests in `pkg/kubelet/kuberuntime/kuberuntime_container_restore_test.go` with the fake CRI and a permissive test preflight: waits for `CheckpointNotReady`, starts after completion, sharing revoked before a restart, checkpoint expired, image mismatch, a runtime that ignores `restore`, and a handler without support. `StartContainer` must never be called on a refused restore (depends on T070)

**Checkpoint**: The restore path is complete against fakes and still rejected by the API server.

---

## Phase 6: User Story 4 - Restores cannot exceed what the Pod was admitted with (Priority: P1)

**Goal**: A restored container has exactly the limits its Pod was admitted with, whatever the archive says. This phase also switches `restoreFrom` on, completing US3.

**Independent Test**: In a `restricted` namespace, restore archives recording privileged mode, root, added capabilities, unconfined profiles and host mounts; each fails before any restored process runs (quickstart §8, step 3).

- [ ] T073 [P] [US4] Extend `pkg/containercheckpoint/archive/` with `described.go`: extract the described user and groups, capabilities, `no_new_privs`, seccomp, AppArmor and SELinux, namespaces, devices, masked paths, mounts and environment names from the bounded metadata. Values that cannot be parsed are errors, not "nothing requested". Fuzz it
- [ ] T074 [US4] Create `pkg/kubelet/containercheckpoint/preflight.go` comparing T073 with the generated `ContainerConfig`, i.e. the settings resolved as for a normal start. A different identity, anything more permissive, or a mount point the Pod does not provide fails and names the setting or path (FR-026, FR-028). A stricter or harmless difference, and differing environment variables by name only, are returned as a list (FR-029, FR-030). Table tests with one case per setting in each direction (depends on T073)
- [ ] T075 [P] [US4] Create `pkg/kubelet/containercheckpoint/runtime_errors.go`, mapping gRPC codes to the messages in contracts/cri.md "Errors", truncated to 1 KiB and without control characters, with tests
- [ ] T076 [US4] Wire T074 and T075 into `pkg/kubelet/containercheckpoint/restore.go` and emit `RestoreSettingsDiffer`. Never pass archive paths or settings into the `ContainerConfig`. Tests assert that no CRI create call is made when preflight fails, and that a forged but compliant description still sends the full config, so that the runtime's own check applies (FR-027)
- [ ] T077 [US4] Set `AllowRestoreFrom` from the gate in `pkg/api/pod/util.go`, so that the API accepts `restoreFrom`. Update tests (depends on T076, T064, T065, T061, T068, T072)
- [ ] T078 [US4] Add `test/integration/containercheckpoint/restore_test.go`: gate off drops new use and preserves existing use; Pods with `restoreFrom` are not scheduled, created on or bound to an incapable node; a node gains and loses access as sharing changes; an unshared reference gives the node the same `403` as a missing one (SC-008) (depends on T077)
- [ ] T079 [US4] Add restore cases to `test/e2e_node/container_checkpoint_api_test.go` using `test/e2e_node/criproxy`: successful restore, restart, adversarial archives (SC-007), `PERMISSION_DENIED` from the runtime, and `restored=false` (depends on T077)
- [ ] T080 [P] [US4] Add `test/e2e/node/container_checkpoint.go`, skipped unless a node reports `containerRestore`: in-memory state survives a restore, a Deployment in another namespace restores several replicas, and a forged archive in a `restricted` namespace runs no process (depends on T077)

**Checkpoint**: US3 and US4 are complete on the Kubernetes side. On real clusters, restoring Pods stay unscheduled until a runtime reports `container_restore` (R15).

---

## Phase 7: User Story 5 - Bring your own registry with self-service troubleshooting (Priority: P2)

**Goal**: A team lead creates a `CheckpointStore`; its status shows which step failed and how to fix it.

**Independent Test**: Seed the registry faults from the spec, confirm each gives a distinct, correct reason, fix one, and see it become ready (quickstart §5).

- [ ] T081 [US5] Extend `pkg/controller/checkpointstore/controller.go` to reconcile namespaced `CheckpointStore` objects with the tenant rules of the egress table, probe workers bounded so slow tenant registries cannot delay others, and immediate re-probing when the spec changes. Secret changes are found at the next interval, since Secrets are never watched cluster-wide (R11). Set data-model.md `CheckpointStore.status.conditions` with step, host, path, HTTP status, time and next step (FR-014, FR-017, FR-019)
- [ ] T082 [US5] Add `pkg/controller/checkpointstore/protection.go` for both store kinds: `checkpoint.k8s.io/store-protection`, the Secret finalizer rules in R12, and the `InUse` condition as described in data-model.md for `CheckpointStore` and `ClusterCheckpointStore` (count only for the latter). Tests: Secret rotated by delete and recreate, a terminating namespace, a store with dependants (FR-021) (depends on T081)
- [ ] T083 [US5] Add `checkpoint_store_probes_total` and `checkpoint_store_ready` in `pkg/controller/checkpointstore/metrics.go`, labelled by scope and reason only (depends on T081)
- [ ] T084 [P] [US5] Add `--store` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with tests (FR-044)
- [ ] T085 [US5] Add `test/integration/containercheckpoint/store_test.go`: the fault matrix (SC-009), a reason visible within one minute (SC-010), recovery within one interval plus timeout, no request received at a blocked address through endpoint, redirect or `realm`, no page content or credentials in status, Events or logs, and a capture with `storeRef` pushed with the team's credentials (depends on T082, T083)

**Checkpoint**: Teams can use and fix their own registries.

---

## Phase 8: User Story 6 - Preserve forensic evidence (Priority: P2)

**Goal**: A responder takes a capture that nobody in the namespace can remove or shorten before `retainUntil`.

**Independent Test**: As responder, take a forensic capture; as namespace admin, try to delete it, shorten the hold and strip the finalizer; the archive is still downloadable and unchanged (quickstart §6).

- [ ] T086 [US6] Extend `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/apis/checkpoint/validation/validation.go`: setting or extending data-model.md `ContainerCheckpoint.spec.retainUntil` needs the `forensic` verb; removing either finalizer from a held checkpoint needs `release-hold` **and** the time or failure rule in the data-model.md "Finalizers" table, which applies to every caller. Cover `update`, `patch`, server-side apply, the `status` subresource, and removal combined with deletion. Tests in `strategy_test.go` (FR-037, R13)
- [ ] T087 [US6] Add `pkg/controller/containercheckpoint/hold.go`: persist the default `retainUntil` (capture time + configured retention), maintain `HoldActive` and data-model.md `ContainerCheckpoint.status.expirationTime`, release the hold at expiry or when a capture failed without leaving an archive, and never start archive deletion before that. After expiry the record stays unless deletion was already requested (R13). Tests with a fake clock (FR-037, FR-038) (depends on T086)
- [ ] T088 [P] [US6] Add `--forensic` and `--retain` (including days) with the conflicts in contracts/kubectl.md to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with tests (FR-044)
- [ ] T089 [US6] Add `test/integration/containercheckpoint/forensic_test.go`: tampering as namespace `admin` (SC-006), deletion during capture, namespace deletion with the archive still downloadable, extension by a responder, release after expiry, `edit` refused for `Forensic`, and a namespace store refused (FR-036) (depends on T087, T082)

**Checkpoint**: Evidence survives attempts by namespace admins to remove it.

---

## Phase 9: User Story 7 - Import a checkpoint produced elsewhere (Priority: P2)

**Goal**: A checkpoint built outside the cluster is registered by digest and can be restored.

**Independent Test**: Push an archive made with `crictl checkpoint`, import it, see `Completed` with a summary, then delete the import and confirm the artifact remains (quickstart §7). Restoring from it needs Phase 6.

- [ ] T090 [P] [US7] Add `pkg/containercheckpoint/registry/reference.go`: check data-model.md `ContainerCheckpoint.spec.source.import.reference` against the store as in contracts/registry-and-network.md "Accepted imports", including the namespace name and UID for the default store. Tests for sibling prefixes such as `research/ckpt-other`, ports, case and `..` (FR-011)
- [ ] T091 [US7] Add `pkg/controller/containercheckpoint/import.go` with two dedicated workers: check bounds before any credential is read, verify the manifest digest and type, stream the layer once while hashing, counting and reading metadata, then set `Completed` with archive details and summary and emit `Imported`. Nothing is written to disk. Transient registry errors are retried within a bounded time. Add import metrics. Tests: `InvalidReference` with no registry request, `ArchiveNotFound`, `NotACheckpointArchive`, `ArchiveTooLarge` (stored and decompressed), `DigestMismatch` (FR-010, FR-012, R9) (depends on T090)
- [ ] T092 [US7] Add `test/integration/containercheckpoint/import_test.go`: a successful import, another namespace's area refused, a recreated namespace refused its predecessor's archive (SC-008), and the archive kept after deletion (depends on T091)

**Checkpoint**: Checkpoints can come from CI or another cluster.

---

## Phase 10: User Story 8 - Move a preemptible Job to another node (Priority: P3)

**Goal**: An opted-in Job is checkpointed when its node is reclaimed, and its replacement Pod resumes elsewhere.

**Independent Test**: Run an opted-in Job, signal node termination, and confirm the replacement restores from the captured checkpoint; with a failing capture, the Job behaves as today (quickstart §9).

- [ ] T093 [US8] Add data-model.md `batch/v1.JobSpec.disruptionCheckpoint.containerName` and `batch/v1.JobSpec.disruptionCheckpoint.storeName` to `staging/src/k8s.io/api/batch/v1/types.go` and `pkg/apis/batch/types.go`, validate them in `pkg/apis/batch/validation/validation.go`, and drop them in `pkg/registry/batch/job/strategy.go` when the gate is off unless in use. CronJob templates follow the same rules. Run `make update` and refresh fixtures. Tests for each (FR-049)
- [ ] T094 [P] [US8] Add the gated job-controller rules from contracts/authorization.md in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and regenerate `testdata/`
- [ ] T095 [US8] Add `pkg/controller/job/disruption_checkpoint.go` and hook it into `pkg/controller/job/job_controller.go`: annotate Pods of opted-in Jobs, and create one Job-owned `Migration` checkpoint per Pod for the disruption reasons in R19. The checkpoint informer is added in `cmd/kube-controller-manager/app/batch.go` only when the gate is on and the group is served. Tests for each reason, scheduler preemption excluded, and Jobs that have not opted in (depends on T093, T094)
- [ ] T096 [US8] Enable `Migration` in `pkg/kubelet/containercheckpoint/manager.go`, replacing the interim failure from T040, and add `migration.go`: after the `Completed` status is stored, stop the container with timeout 0. Write a marker in the Pod directory, and make `pkg/kubelet/kuberuntime/kuberuntime_manager.go` never restart a marked container, whatever its restart policy and also after a kubelet restart. If capture or upload fails, the container keeps running (FR-003, R19)
- [ ] T097 [US8] In `killContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go`, wait for an expected migration capture before `preStop`, using the grace-period budget, reserve and 10-second give-up in R19. Total time must never exceed the allowed grace period. Tests with a fake clock: success, slow upload, no assignment, `Never` (no wait after refusal), zero grace (FR-050) (depends on T096)
- [ ] T098 [US8] In `pkg/controller/job/disruption_checkpoint.go`, hold back the replacement while the attempt is unresolved, let each checkpoint be claimed by one replacement, set `restoreFrom` on it, and fall back to today's behaviour when there is none. Use the annotations listed in data-model.md "Relationships". Tests for indexed and non-indexed Jobs, `podReplacementPolicy`, stale caches, and a replacement deleted after a failed restore (FR-050) (depends on T095, T077)
- [ ] T099 [P] [US8] Add `--migrate`, exclusive with `--forensic`, to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with tests (FR-044)
- [ ] T100 [US8] Add `test/integration/containercheckpoint/job_migration_test.go`: drain an opted-in Job and see the replacement reference the checkpoint; a failed capture, a missed deadline and a `Never` Pod give a normal replacement; the failed attempt stays visible (depends on T098, T097)
- [ ] T101 [US8] Add migration cases to `test/e2e_node/container_checkpoint_api_test.go`: the container stops only after upload, is not restarted in place, and termination stays within the grace period (depends on T097)

**Checkpoint**: Opted-in Jobs resume on another node when time and runtime allow.

---

## Phase 11: User Story 9 - Automatic clean-up (Priority: P3)

**Goal**: Non-forensic checkpoints expire, and no captured archive is left behind silently.

**Independent Test**: Create a checkpoint with a short lifetime and confirm that record and archive both disappear (quickstart §10).

- [ ] T102 [US9] Add `pkg/controller/containercheckpoint/ttl.go`: delete non-forensic checkpoints once data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` (or the configured default) has elapsed after `Completed` or `Failed`, recompute data-model.md `ContainerCheckpoint.status.expirationTime` when the lifetime is changed, and use a live read and a UID and resourceVersion precondition before deleting. Tests with a fake clock, including an extension just before expiry (FR-039)
- [ ] T103 [US9] Extend `pkg/controller/containercheckpoint/archive_deletion.go`: wait with `ArchiveInUse` while an import references the same digest, report `DeletionNotSupported`, `StoreNotReady` and missing credentials in the condition, and for failed captures resolve the UID tag and remove any archive found. An operator removing the finalizer ends the retries. Tests per case (FR-040, R21)
- [ ] T104 [P] [US9] Add `--ttl` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with tests (FR-044)
- [ ] T105 [US9] Add `test/integration/containercheckpoint/cleanup_test.go`: expiry removes record and archive; an unreachable registry delays deletion with a visible reason and succeeds after recovery; namespace deletion with a namespaced store leaves no archive (SC-012); held evidence is not touched (depends on T102, T103, T082)

**Checkpoint**: All user stories are implemented.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T106 [P] Add `test/e2e/auth/container_checkpoint.go`: role access per FR-045 on a real cluster, and the audit log attributing creation, change, deletion and every download to a user (FR-054)
- [ ] T107 [P] Add `test/integration/containercheckpoint/leak_test.go`: seed distinctive credentials, tokens, URL query strings and response bodies, run capture, probe, import, download and deletion with faults, and assert that none appear in objects, Events, logs or metrics (FR-016, FR-020)
- [ ] T108 [P] Compare the metrics in `pkg/kubelet/containercheckpoint/metrics.go`, `pkg/controller/containercheckpoint/metrics.go`, `pkg/controller/checkpointstore/metrics.go` and `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` with PRD §10, which is not in this repository (R22), and check that no label is tenant-controlled (FR-053). If the PRD is unavailable, record that in the PR rather than assuming a match
- [ ] T109 [P] Add `test/integration/containercheckpoint/upgrade_test.go`: turn the gate off after use and on again; existing Pods, Deployments and Jobs with the new fields stay readable and updatable, new uses are dropped, and holds are intact afterwards (FR-051, SC-013)
- [ ] T110 Review the user-facing text in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`, and prepare the matching kubernetes/website change (separate repository). It covers FR-055, opting system Pods out, not granting `nodes/checkpoint`, state shared between replicas, the audit rule for `containercheckpoints/archive`, allowing private registries, unsupported proxies, and what turning the gate off does to holds
- [ ] T111 Run `specs/001-container-checkpoint-restore/quickstart.md` on a cluster and record results for SC-001 to SC-004 and SC-011. Mark the restore and migration measurements as not run if no capable runtime exists
- [ ] T112 Run `make update`, `make verify` and the test commands in `specs/001-container-checkpoint-restore/quickstart.md` §1, and fix failures in the commits that caused them (depends on all tasks above)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─► US2
                          │
                          ├──► US3 ─► US4 ─► US8 (replacement restores)
                          ├──► US5 ─► US6 and US9 (store and Secret protection)
                          └──► US7
All stories ─► Polish
```

| Story | Needs | Can be verified alone after |
|---|---|---|
| US1 | Foundational | Phase 3 |
| US2 | US1 (there must be a capture to refuse) | Phase 4 |
| US3 | Foundational; US1 for captures on real nodes | Phase 5 against the fake CRI, end to end after Phase 6 |
| US4 | US3 | Phase 6 |
| US5 | Foundational; US1 for pushing with `storeRef` | Phase 7 |
| US6 | US1; T082 for namespace deletion | Phase 8 |
| US7 | US1 controller; US4 only to restore an import | Phase 9 |
| US8 | US1, and US4 for replacements that restore | Phase 10 |
| US9 | US1; T082 for namespace deletion | Phase 11 |

### Release and ordering rules

1. T018, T019 and T037 land no later than T038: capture never exists without the opt-out.
2. T077 is the only task that makes the API accept `restoreFrom`. It lands after preflight, admission, authorizer edges and cache reclaim.
3. Merging order may follow the phases, but an alpha **release** that serves capture must also contain US2, US5 T082, US6 and US9. Otherwise forensic holds are neither protected nor released, and archives pile up (plan "Ordering rules").
4. Each task or small group of tasks is one reviewable commit. Generated files go in the same PR as their source, preferably as a separate commit.

### Within a story

- API and shared packages, then kubelet or controller, then wiring, then kubectl, then cross-component tests.
- Several stories edit `kubectl/pkg/cmd/checkpoint/checkpoint.go`, `controller_policy.go` and `container_checkpoint_api_test.go`. [P] on such a task means parallel within its own phase; across phases, rebase.

---

## Parallel Execution Examples

```text
Foundational  after T009: T010, T011, T016, T027, T028
              any time after Setup: T018, T019, T020, T022, T026, T030
US1           T035, T036, T047, T049; then kubelet (T037 to T042) alongside controller (T043 to T046)
US2           T053 alongside T054
US3           T057 alongside T059, T066, T067, T071
US4           T073 alongside T075; after T077: T078, T079, T080
US5           T081 alongside T084; then T082 alongside T083
US6           T086 alongside T088
US7           T090 first; the phase runs alongside US5, US6 or US3
US8           T093, T094, T096, T099
US9           T102, T103, T104
Polish        T106, T107, T108, T109
```

With three contributors after US1 and US2: one takes US3, US4 and US8 (kubelet and CRI), one takes US5 and US7, one takes US6 and US9 (joining after T082).

---

## Implementation Strategy

### MVP

1. Phases 1 and 2, then US1 **and** US2. US1 alone is demonstrable, but the spec forbids shipping capture without the opt-out.
2. Stop and validate with quickstart §3 and §4.
3. The MVP is for demonstration and review. Release rule 3 above says what an alpha release needs.

### Incremental delivery

1. **Capture release**: MVP + US5 + US6 + US9, then US7. It needs no runtime changes and delivers forensics, team registries and downloads.
2. **Restore**: US3 + US4 together. Start T057 early, since agreement with runtime maintainers is the largest external risk.
3. **Migration**: US8.
4. Polish, then the final `make verify`.

---

## Decisions made while generating tasks

Nobody was available to answer questions. These choices go beyond the design documents or interpret them, and can be changed in review.

| Decision | Reason |
|---|---|
| The opt-out rule and node check land before US2's own phase | Plan rule: slice 3 before slice 4 |
| The cluster-store controller and policy ConfigMap are foundational, namespaced stores are US5 | US1 cannot upload without a ready default store, and transfers fail closed without the ConfigMap |
| Archive deletion is in US1, expiry and orphan handling in US9 | The archive finalizer is set at creation, so nothing could be deleted otherwise |
| US3 is built with acceptance off, and US4 switches it on | Restore must never be reachable without its limits, yet the two stories stay reviewable separately |
| `Migration` captures fail with `NodeNotSupported` until US8 | Capturing without stopping the container would break FR-003 |
| A store that is not ready keeps a checkpoint `Pending` for up to 5 minutes | The documents list `StoreNotReady` without saying whether it waits or fails; this tolerates a short outage and stays bounded (FR-008) |
| A node declares `ContainerRestore` if any runtime handler supports it | Otherwise Pods using a capable non-default handler could never be scheduled. The kubelet still checks the Pod's own handler |
| `CreateContainerFromCheckpoint` is a new Go method over the same RPC | Avoids changing every caller of `CreateContainer` |
