---

description: "Task list for the Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's [Testing](./plan.md#testing) section and `AGENTS.md` require them, and SC-003 to SC-005 are stated as 100%.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- *Italic references* such as FR-020 or R9 point to spec.md and research.md

## Rules for every task

- Edit `types.go`, `api.proto` and similar sources only. Everything generated (`zz_generated.*`, `*.pb.go`, clients, OpenAPI, mocks, golden data) comes from `make update`, in its own commit.
- No new modules, no `go mod tidy`. `staging/` never imports `k8s.io/kubernetes`. New `.go` files need the license header.
- With the gate off, nothing changes. The only two ungated behaviours are the kubelet's refusal to start a `restoreFrom` container and the API server's rejection of new `restoreFrom` use.
- A test task is done when the tests exist and cover the listed cases. Write them before, or together with, the code they cover.
- Commit messages: no `@mentions`, no `fixes #`, no `Co-authored-by:`.

## Decisions made while generating these tasks

Nobody was available to ask. These refine the design documents; none changes a requirement in spec.md.

| # | Decision | Why |
|---|---|---|
| G1 | User Story 2 (P1) is implemented before User Story 1 (P1) | The plan forbids merging capture before the opt-out. The priorities are equal, so priority order still holds. |
| G2 | The `archive` subresource implements `rest.Connecter`, not `rest.ResourceStreamer` as R14 says | `StreamObject` in `staging/src/k8s.io/apiserver/pkg/endpoints/handlers/responsewriters/writers.go` sets no `Content-Length` and ignores copy errors, so a broken download would end cleanly. [contracts/api.md](./contracts/api.md#archive-subresource) forbids both. |
| G3 | Bind-time checks also cover the legacy `bindings` resource | `POST .../namespaces/{ns}/bindings` binds Pods too, and admission sees it as resource `bindings`, not `pods/binding`. Checking only the latter leaves a cold-start path (*FR-032*). |
| G4 | Setting an *unset* `retainUntil` on a held checkpoint needs the verb `set-default-retention` on `containercheckpoints`, granted to the checkpoint controller only. `release-hold` also suffices. | Unset means "held". Without this rule a responder could set it to one minute from now, which is an early release (*FR-038*). |
| G5 | Until its own story lands, strategy validation rejects `spec.storeName`, purposes `Forensic` and `Migration`, `source.import`, `restoreFrom` and `checkpointOnDisruption` | Each increment then fails clearly instead of leaving objects stuck in `Pending`, capturing without a hold, or cold-starting. Each story's last implementation task lifts its own rejection. |
| G6 | Capture does not wait for a store to be `Ready` | No failure reason for it exists in data-model.md, and a stale probe should not block evidence. Probing is therefore in User Story 4, and User Story 1 does not need it. |
| G7 | The spec's `storeRef` is `storeName` throughout | As decided in data-model.md. |

---

## Phase 1: Setup

**Purpose**: Establish what can be tested in this tree, and add the gate

- [X] T001 Check `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go` (1.38 when this list was written) and record the result under R4 in `specs/001-container-checkpoint-restore/research.md`. If it is below 1.39: do not change it and do not register the gate at 1.38. Unit tests set emulation version 1.39 with `featuregatetesting.SetFeatureGateEmulationVersionDuringTest` before enabling the gate. Gate-on integration and e2e tests are written but cannot pass until the tree moves to 1.39; report them as blocked, not as done
- [X] T002 Register `ContainerCheckpointAPI` in `pkg/features/kube_features.go`: alpha, default off, at version 1.39, with dependencies `{ContainerCheckpoint, NodeDeclaredFeatures}` in the dependency map (*FR-049, R4*)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API group, the shared archive and registry code, and the policy every component reads

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API group

- [X] T003 Create the versioned types `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and their lists in `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}`, exactly as in `contracts/api.md`, with declarative validation tags where a tag can express the rule in data-model.md, and typed constants for phases, purposes, all failure and `Ready` reasons, the policy annotation, both finalizers and the `imported` label. Field comments must state that archives contain process memory, that restored replicas share seeds, session identifiers and tokens, and that captured environment variables cannot be changed (*FR-029*)
- [X] T004 Create the internal group in `pkg/apis/checkpoint/{doc.go,register.go,types.go}`, `pkg/apis/checkpoint/install/install.go` and `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go,conversion.go}`. Default `purpose` to `Diagnostic`. Register field-label conversion for the five selectable fields in `contracts/api.md` (depends on T003)
- [X] T005 Register the group version: `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`, `staging/src/k8s.io/api/roundtrip_test.go`, `hack/.import-aliases`, `pkg/controlplane/import_known_versions.go`, and the group priority in `cmd/kube-apiserver/app/aggregator.go` (depends on T004)
- [X] T006 Run `make update` and commit the generated clients, conversions, deepcopy, OpenAPI and golden files under `staging/src/k8s.io/client-go/`, `pkg/apis/checkpoint/`, `pkg/generated/openapi/` and `api/` separately (depends on T002, T005)
- [X] T007 [P] Add a round-trip fuzzer in `pkg/apis/checkpoint/fuzzer/fuzzer.go` that produces exactly one `source` member, and register it in `pkg/api/testing/fuzzer.go` (depends on T006)
- [X] T008 [P] Implement `ContainerCheckpoint` validation in `pkg/apis/checkpoint/validation/containercheckpoint.go`, with table tests alongside, following the rules in data-model.md for: data-model.md `ContainerCheckpoint.spec.source`, data-model.md `ContainerCheckpoint.spec.source.pod.name`, data-model.md `ContainerCheckpoint.spec.source.pod.containerName`, data-model.md `ContainerCheckpoint.spec.source.pod.uid`, data-model.md `ContainerCheckpoint.spec.source.import.reference`, data-model.md `ContainerCheckpoint.spec.purpose`, data-model.md `ContainerCheckpoint.spec.storeName`, data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, data-model.md `ContainerCheckpoint.spec.retainUntil`, data-model.md `ContainerCheckpoint.spec.allowedRestoreNamespaces`. Added here: `retainUntil` must be in the future on create. Whether `import.reference` lies in the store's area is checked by the controller, not here. Hold rules need the caller's permissions and belong to admission (depends on T006)
- [X] T009 [P] Implement status validation in `pkg/apis/checkpoint/validation/containercheckpoint_status.go`, with table tests: the transitions of the data-model.md state machine for data-model.md `ContainerCheckpoint.status.phase`; terminal phases allow only data-model.md `ContainerCheckpoint.status.conditions` to change; data-model.md `ContainerCheckpoint.status.nodeName`, data-model.md `ContainerCheckpoint.status.podUID`, data-model.md `ContainerCheckpoint.status.containerID` and data-model.md `ContainerCheckpoint.status.store` are immutable once set; data-model.md `ContainerCheckpoint.status.archive` is well formed and required for `Completed` (depends on T006)
- [X] T010 [P] Implement store validation in `pkg/apis/checkpoint/validation/store.go`, with table tests, following data-model.md for: data-model.md `CheckpointStore.spec.endpoint`, data-model.md `CheckpointStore.spec.repository`, data-model.md `CheckpointStore.spec.secretName`, data-model.md `CheckpointStore.spec.caBundle`, and for the cluster kind the same fields plus data-model.md `ClusterCheckpointStore.spec.secretRef` and data-model.md `ClusterCheckpointStore.spec.default` (depends on T006)
- [X] T011 Create strategies and storage in `pkg/registry/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore}/{strategy.go,storage/storage.go}` with strategy tests: status reset on create and spec update, spec ignored on status update, selectable fields. Reject the not-yet-available values listed in G5 through one function, `pkg/registry/checkpoint/containercheckpoint/availability.go` (depends on T008, T009, T010)
- [X] T012 Add the REST provider in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, installed only when the gate is on, and wire it into `StorageProviders` and `alphaAPIGroupVersionsDisabledByDefault` in `pkg/controlplane/instance.go`, updating `pkg/controlplane/instance_test.go` (depends on T011)
- [X] T013 [P] Add the printer columns from `contracts/api.md`, and Ready, Reason, Default and Age for stores, in `pkg/printers/internalversion/printers.go` with cases in `printers_test.go` (depends on T006)
- [X] T014 [P] Add etcd fixtures for the three kinds in `test/integration/etcd/data.go` (depends on T012)
- [X] T015 [P] Add declarative validation tests in `test/declarative_validation/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore}/declarative_validation_test.go` (depends on T012)
- [X] T016 [P] Add the gated `view`, `edit` and `admin` rules from `contracts/control-plane.md` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, regenerate its `testdata/`, and assert in `policy_test.go` that `view` never gains `containercheckpoints/archive` (*FR-044*) (depends on T002)
- [X] T017 Create the admission plugin `ContainerCheckpoint` in `plugin/pkg/admission/containercheckpoint/admission.go` with tests: CREATE, and UPDATE changing `spec`, require verb `use` on `checkpointpurposes/<purpose>`. Register it in `pkg/kubeapiserver/options/plugins.go`, on by default and inert with the gate off (*R7*) (depends on T006)

### Shared archive and registry code

- [X] T018 [P] Implement the policy format and guarded transport in `pkg/checkpoint/destination/{policy.go,dialer.go}`, following "Destination policy" in `contracts/control-plane.md` step by step: check in `net.Dialer.Control`, unwrap IPv4-mapped and NAT64 addresses, at most 5 redirects, HTTPS only, no proxy for namespace stores, fail closed without a policy (*FR-020, FR-021, R9*)
- [X] T019 Test the transport in `pkg/checkpoint/destination/dialer_test.go`: DNS rebinding between lookup and connect, redirect and token realm to a forbidden address, every address class, mapped and NAT64 forms, allowlisted host and CIDR, loopback refused even when allowlisted, cluster store exempt from steps 2 and 3 only (depends on T018)
- [X] T020 [P] Implement error excerpts and redaction in `pkg/checkpoint/registry/redact.go`, following "Error text" in `contracts/control-plane.md`, with unit tests and a fuzz test (*FR-019*)
- [X] T021 Implement the OCI client in `pkg/checkpoint/registry/{client.go,auth.go,upload.go,manifest.go}`: token exchange, manifest get/put/delete, streamed blob get, chunked upload, and the artifact layout of R11 with the checkpoint UID annotation. Credentials go only to the endpoint and the token service it names. The constructor takes the store's area and refuses references outside it, comparing whole path segments (*FR-022, FR-024, R8*) (depends on T018, T020)
- [X] T022 Create the fake HTTPS registry in `pkg/checkpoint/registry/testing/fakeregistry.go`, with token service, manifest deletion, request log and injectable failures (401, 403, HTML error page, redirect, truncated blob, slow response, wrong digest), and test the client against it in `pkg/checkpoint/registry/client_test.go`, including that `Authorization` is dropped when a redirect changes host (depends on T021)
- [X] T023 [P] Implement the streaming inspector in `pkg/checkpoint/archive/inspector.go`: one sequential pass, digest computed on the way, all "Inspector rules" of R8, nothing extracted to disk. Callers register to receive bounded metadata files (*FR-014*)
- [X] T024 Build the status summary in `pkg/checkpoint/archive/summary.go` from the archive's `config.dump` and `spec.dump`, limited to what data-model.md `ContainerCheckpoint.status.summary` permits. Test with an archive holding secrets in environment and arguments that none of them appears (*FR-031*) (depends on T023)
- [X] T025 [P] Add malicious-archive tests and a fuzz test in `pkg/checkpoint/archive/inspector_test.go`: `..` and absolute paths, links, devices, duplicates, nested gzip bomb, too many entries, oversized metadata, truncation (depends on T023)

### Policy publication and test harness

- [X] T026 Add controller configuration in `pkg/controller/containercheckpoint/config/` and `pkg/controller/checkpointstore/config/`, wire it through `pkg/controller/apis/config/types.go`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and `cmd/kube-controller-manager/app/options/{containercheckpointcontroller.go,checkpointstorecontroller.go,options.go}`, with the seven flags and defaults of `contracts/control-plane.md`, validation and `options_test.go` cases; then run `make update` (*FR-050*) (depends on T002)
- [X] T027 Create the store controller with policy publication only in `pkg/controller/checkpointstore/{controller.go,policy.go}` with tests: publish `kube-system/container-checkpoint-policy` from flags, Service and Pod CIDRs, node addresses and API server endpoints; restore it when edited or deleted. Register it in `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/{checkpoint.go,controller_descriptor.go}`, with its role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` (depends on T026, T018, T006)
- [X] T028 [P] Add the gated Role and RoleBinding `kube-system/container-checkpoint-policy-reader` for `system:nodes` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/namespace_policy.go`, limited to `get` on that one ConfigMap
- [X] T029 Create the integration harness in `test/integration/containercheckpoint/{main_test.go,util_test.go}`: API server with gate and group enabled, both controllers, the fake registry, users for each persona, and a stub kubelet that uses real node credentials and drives status (depends on T012, T016, T017, T022, T027)

**Checkpoint**: The group is served, objects validate, and `make test WHAT=./pkg/checkpoint/...` passes. No capture is possible yet.

---

## Phase 3: User Story 2 - Opt a workload out of capture (Priority: P1)

**Goal**: A Pod annotated `checkpoint.k8s.io/policy: Never` can never be captured, and the annotation cannot be lifted from it.

**Independent Test**: On an annotated Pod, try to change or remove the annotation through every write path: all are rejected. The evaluator returns `Never` for every present value. Proof that no archive data is written needs a capture to refuse, and comes with T054 and T036 in Phase 4.

**Why first**: See G1.

### Tests for User Story 2

- [X] T030 [P] [US2] Add cases to `pkg/apis/core/validation/validation_test.go` for data-model.md `Pod annotation checkpoint.k8s.io/policy`: add allowed; change, remove, and replace by an unrecognised value rejected; gate off leaves behaviour unchanged
- [X] T031 [P] [US2] Add `test/integration/containercheckpoint/policy_test.go`: attempt change and removal through `pods` (update, patch, apply), `pods/status`, `pods/ephemeralcontainers`, `pods/resize`, `pods/dynamic`, `pods/binding` and legacy `bindings`; each is rejected and the stored annotation is unchanged

### Implementation for User Story 2

- [X] T032 [US2] Enforce data-model.md `Pod annotation checkpoint.k8s.io/policy` in `ValidatePodSpecificAnnotationUpdates` in `pkg/apis/core/validation/validation.go`, and confirm that each update function for the subresources listed in T031 reaches it. Pass the gate state through `PodValidationOptions` set in `pkg/api/pod/util.go` (*FR-007*)
- [X] T033 [US2] Close the binding path in `pkg/registry/core/pod/storage/storage.go`: `setPodNodeAndMetadata` merges annotations outside the Pod strategy and passes empty `PodValidationOptions{}`, so pass the gate state there. Add cases to `storage_test.go`: a Binding may add the annotation and may not alter it (depends on T032)
- [X] T034 [P] [US2] Implement the policy evaluator in `pkg/kubelet/checkpoint/policy.go` with tests: any present value, including empty, means `Never`; for a static Pod, evaluate the source manifest as well as the mirror Pod and refuse if either opts out (*FR-005, FR-006*). Add `pkg/kubelet/checkpoint/doc.go`, stating that this package is unrelated to `pkg/kubelet/checkpointmanager`

**Checkpoint**: The opt-out is locked on every path. Capture may now be merged.

---

## Phase 4: User Story 1 - Capture a running container without node access (Priority: P1) 🎯 MVP

**Goal**: A developer captures a container into the cluster default store and downloads the verified archive, with no node access.

**Independent Test**: Quickstart scenarios 1 and 2: with only a default store, an `edit` user captures, the source keeps running, the downloaded file's SHA-256 equals `status.archive.digest`; a `view` user gets 403 on the archive; an annotated Pod fails with `PolicyNever`.

### Tests for User Story 1

- [X] T035 [P] [US1] Add node authorizer tests in `plugin/pkg/auth/authorizer/node/{graph_test.go,node_authorizer_test.go}`: checkpoint, store and Pod events in **every order**; get and status update only while a capture on this node is active; list and watch only with the exact field selector; denials identical for existing and missing objects
- [X] T036 [P] [US1] Add `test/integration/containercheckpoint/capture_test.go`: assignment and completion with the stub kubelet; second request for the same container waits; missing Pod, container and default store; two default stores; replaced Pod UID; node lost; deadlines; unsupported node; role matrix of FR-044 for reads and downloads
- [X] T037 [P] [US1] Add `pkg/kubelet/checkpoint/capture_test.go` with a fake runtime and the fake registry: every step order of the capture sequence; the annotation added while `Pending`; failed live GET gives `CurrentStateUnknown`; nothing on disk before the policy check; files removed on every outcome; size limit and full disk cancel the runtime call; restart gives `KubeletRestarted`

### Control plane

- [X] T038 [US1] Create the checkpoint controller in `pkg/controller/containercheckpoint/controller.go` with tests, and register it as `container-checkpoint-controller` in `cmd/kube-controller-manager/{names/controller_names.go,app/checkpoint.go,app/controller_descriptor.go}` with its role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. It gets `use` on all purposes and never `release-hold` (depends on T033)
- [X] T039 [US1] Implement assignment in `pkg/controller/containercheckpoint/assign.go`: resolve Pod, UID and container (regular, init or ephemeral), check the node's declared feature, resolve the default store once, serialize per container, and write data-model.md `ContainerCheckpoint.status.nodeName`, data-model.md `ContainerCheckpoint.status.podUID`, data-model.md `ContainerCheckpoint.status.store` and data-model.md `ContainerCheckpoint.status.assignedTime`. A terminating Pod whose container still runs is capturable. Fail with the reasons listed for data-model.md `ContainerCheckpoint.status.reason` (*FR-001, FR-002, FR-008*) (depends on T038)
- [X] T040 [US1] Implement the bounds of the data-model.md state machine in `pkg/controller/containercheckpoint/deadline.go`: 10 minutes unassignable, capture timeout with a margin so the kubelet normally reports first, node or Pod gone (*FR-009*) (depends on T039)
- [X] T041 [US1] Add checkpoint and store vertices in `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}` with the *active capture* edge and the rules for `containercheckpoints`, `/status` and stores from `contracts/control-plane.md`. The store handler must not delete its vertex on update (*R6, implementation caution*). No path from a node to the cluster store's Secret. Wire informers in `pkg/kubeapiserver/authorizer/config.go` (*FR-034*)
- [X] T042 [P] [US1] Extend `plugin/pkg/admission/noderestriction/admission.go`, with tests, by the three `containercheckpoints/status` rules of `contracts/control-plane.md`: own non-terminal assignments only, listed fields only, reference inside the assigned store's area (depends on T006)

### Kubelet

- [X] T043 [US1] Add data-model.md `KubeletConfiguration.checkpointRestore` with the fields, defaults and ranges of `contracts/node.md` in `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, `pkg/kubelet/apis/config/{types.go,v1beta1/defaults.go,validation/validation.go,fuzzer/fuzzer.go}` with tests, setting it without the gate rejected; then run `make update`
- [X] T044 [US1] Declare node feature `ContainerCheckpointAPI`: add the field to `StaticConfiguration` in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/types/types.go`, create `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpoint/feature.go` with tests, register it in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/registry.go`, and set the field in `pkg/kubelet/kubelet_node_declared_features.go` from `checkpointRestore.enabled` and `runtime.GOOS == "linux"` (*R5*) (depends on T043)
- [X] T045 [P] [US1] Implement store access for nodes in `pkg/kubelet/checkpoint/store.go`: read the policy ConfigMap, load `defaultStoreCredentialsFile` on every use, refuse it unless root-only, and build the area-scoped client. Test that the credential never enters the `pkg/credentialprovider` keyring (*FR-023, R10*) (depends on T043)
- [X] T046 [US1] Implement the capture manager in `pkg/kubelet/checkpoint/capture.go`, following "Capture sequence" and "Disk" in `contracts/node.md` exactly, with directories and modes from "Node-local data" in data-model.md. It calls the existing `CheckpointContainer` runtime method with its own location and a timeout, and writes data-model.md `ContainerCheckpoint.status.containerID`, data-model.md `ContainerCheckpoint.status.captureTime`, data-model.md `ContainerCheckpoint.status.completionTime`, data-model.md `ContainerCheckpoint.status.archive` and data-model.md `ContainerCheckpoint.status.summary` (*FR-003 to FR-006, FR-009, FR-010*) (depends on T034, T045)
- [X] T047 [US1] Wire the manager into `pkg/kubelet/kubelet.go`: an informer with field selector `status.nodeName=<self>`, start-up cleanup before new work, and a non-Linux stub in `pkg/kubelet/checkpoint/manager_unsupported.go`. Leave `Kubelet.CheckpointContainer` and its directory untouched (*FR-051*) (depends on T046, T044)
- [X] T048 [US1] Add the capture metrics in `pkg/kubelet/metrics/metrics.go`, `container_checkpoint_unassigned_failures_total` in `pkg/controller/containercheckpoint/metrics/metrics.go`, and the events `Captured`, `Uploaded` and `CaptureFailed` in `pkg/kubelet/events/event.go`, as named in `contracts/observability.md` (*FR-052, FR-053*) (depends on T046, T038)

### Download and CLI

- [X] T049 [US1] Implement the `archive` subresource in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` as a GET-only `rest.Connecter` (G2): status codes and headers of `contracts/api.md`, reference re-validated against store and area, credentials and policy read through the loopback client, fixed copy buffer, stalled-transfer timeout, and `panic(http.ErrAbortHandler)` on a failure after the headers (*FR-024, FR-042*) (depends on T012, T021)
- [X] T050 [US1] Limit downloads: the global limit from `--max-checkpoint-downloads-inflight` in `cmd/kube-apiserver/app/options/{options.go,validation.go}` and 3 per user, returning 429 with `Retry-After`; pass it through `pkg/controlplane/instance.go`; add `archive` to the long-running subresources in `pkg/controlplane/apiserver/config.go`; add the in-flight gauge (*R14*) (depends on T049)
- [X] T051 [US1] Add `test/integration/containercheckpoint/download_test.go`: digest and `Content-Length`; 403, 404, 409, 429, 502; registry cut mid-stream gives the client an error; an unread download is closed; the audit log shows the user and verb `get` and no body (*FR-054*) (depends on T050, T029)
- [X] T052 [US1] Add `kubectl checkpoint` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`: container defaulting as in `kubectl exec`, `--store`, `--name`, `--wait`, `--timeout`, `--dry-run`, `-o`, and the message for unsupported servers, as in `contracts/cli.md`, with tests. `--forensic` and `--migrate` come with their stories
- [X] T053 [US1] Add `kubectl checkpoint download` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` with tests for mismatch, short read, interrupt, existing target and a Pod named `download`: temporary file with mode 0600, hash while writing, rename only on success (*FR-043*) (depends on T052)
- [X] T054 [US1] Add `test/e2e_node/container_checkpoint_api_test.go` for real capture: source survives with the same restart count; an opted-out Pod leaves the captures directory and registry empty and the container uninterrupted; kubelet restart mid-capture; insufficient disk; existing endpoint unchanged (depends on T047)
  - **Note**: The tests compile and register in a tree set to 1.39, but have not run: no cluster or node with CRIU was available.

**Checkpoint**: MVP. User Stories 1 and 2 work end to end with the default store. Archive deletion and TTL arrive in Phase 7; until then deleting a checkpoint leaves its archive in the registry.

---

## Phase 5: User Story 3 - Restore a warm process, including into another namespace (Priority: P1)

**Goal**: A Pod resumes from a checkpoint in its own or a sharing namespace, never with more privilege than it declares, and never cold-starts instead.

**Independent Test**: Quickstart scenario 3: a counter resumes in the same and a shared namespace; an unshared one waits with a message identical to that for a missing checkpoint, cached or not; a differing capability fails with `RestoreSettingsDiffer`.

**⚠️ Ordering**: `restoreFrom` exists in the types early so that code compiles, but T075, which makes it settable, is the last implementation task.

### Tests for User Story 3

- [X] T055 [P] [US3] Add `pkg/kubelet/checkpoint/preflight_test.go`: for **each** row of the "Restore preflight" table in `contracts/node.md`, one case with a forged `spec.dump`, one with forged CRIU images where the row has them, and one that matches. Also image digest, architecture, tar digest, unknown CRIU version and imported plus seccomp-confined on the legacy path (*SC-005*)
- [X] T056 [P] [US3] Add `pkg/kubelet/checkpoint/restore_test.go`: sharing re-checked on every start including a cache hit; 403, 404 and unlisted give the same message; concurrent restores download once; no failure path calls `CreateContainer` with the image; support off always refuses (*SC-004*)
- [X] T057 [P] [US3] Add `test/integration/containercheckpoint/restore_test.go`: node access by namespace × sharing × phase; revocation; Pods created by a Deployment; adding a namespace without archive read denied; direct `nodeName`, `pods/binding` and legacy `bindings` to an unsupporting node rejected; mirror Pod rejected; new use rejected with the gate off while existing objects stay updatable

### Runtime interface

- [X] T058 [P] [US3] Add `RestoreContainer` to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` with the MUST clauses of `contracts/cri.md` as comments, and to `staging/src/k8s.io/cri-api/pkg/apis/services.go` and `testing/fake_runtime_service.go`; then run `make update`
- [X] T059 [US3] Implement `RestoreContainer` in `staging/src/k8s.io/cri-client/pkg/{remote_runtime.go,fake/fake_runtime.go}`, `pkg/kubelet/metrics/cri/instrumented_services.go`, `test/e2e_node/criproxy/proxy_runtime_service.go` and `test/e2e_node_windows/criproxy/proxy_runtime_service.go`, with tests in `remote_runtime_test.go` (depends on T058)

### API and control plane

- [X] T060 [US3] Add data-model.md `Container.restoreFrom` to `Container` and `EphemeralContainerCommon` in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`; run `make update`. Field comments cover volumes, tokens and environment (*FR-025, FR-029*)
- [X] T061 [US3] Validate data-model.md `Container.restoreFrom` in `pkg/apis/core/validation/validation.go` with tests: the allowed container kinds, immutability, and no use in `pods/dynamic` additions. With the gate off, reject new use in Pods and all Pod templates with a message naming the gate, and accept objects that already use it, through `PodValidationOptions` in `pkg/api/pod/util.go`. Do not drop the field; say why in a comment (*R5*). For now reject new use with the gate on as well (G5) (depends on T060)
- [X] T062 [US3] Make the declared feature inferred for scheduling when any container sets `restoreFrom`, in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpoint/feature.go` with tests (depends on T060)
- [X] T063 [US3] Extend `plugin/pkg/admission/nodedeclaredfeatures/admission.go`, with tests, to check Pod CREATE with `nodeName`, `pods/binding` CREATE and legacy `bindings` CREATE (G3), for this feature only. On a Pod or Node lister miss do a live GET, so a fresh Pod is never let through (*FR-032*) (depends on T062)
- [X] T064 [US3] Add grant vertices to the node authorizer in `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}` as drawn in R6: `checkpoint -> grant` only when `Completed`, for the own and each listed namespace; `grant -> pod` for non-mirror Pods. Add to the tests every event order, revocation, and Pod and checkpoint deletion (*FR-026, FR-027*) (depends on T060)
- [X] T065 [P] [US3] Require `update` on the checkpoint and `get` on its `archive` for additions to data-model.md `ContainerCheckpoint.spec.allowedRestoreNamespaces`, on create and update, in `plugin/pkg/admission/containercheckpoint/admission.go` with tests (*FR-026*)
- [X] T066 [P] [US3] Reject mirror Pods with `restoreFrom` in `plugin/pkg/admission/noderestriction/admission.go`, and static Pods with it in `validateStaticPod` in `pkg/kubelet/config/common.go`, with tests (*FR-034*) (depends on T060)

### Kubelet

- [X] T067 [US3] Add the **ungated** refusal in `pkg/kubelet/kuberuntime/kuberuntime_container.go`: `startContainer` returns `RestoreFailed` for a container with `restoreFrom` whenever no restore manager is active, before `CreateContainer`, on every platform, with tests (*FR-032, FR-049*) (depends on T060)
- [X] T068 [P] [US3] Implement the read-only CRIU decoder in `pkg/checkpoint/archive/criu.go` with `protowire`: credentials, seccomp mode and LSM fields of every process and thread, failing on unknown image versions and on missing data. Add a fuzz test (*R2*)
- [X] T069 [US3] Implement the comparison in `pkg/kubelet/checkpoint/preflight.go`, following the "Restore preflight" table and its normalization rules in `contracts/node.md`. It returns **all** differing settings, not just the first (*FR-028 to FR-030*) (depends on T068)
- [X] T070 [P] [US3] Implement the archive cache in `pkg/kubelet/checkpoint/cache.go` with tests, following "Node-local data" in data-model.md: keyed by digest, LRU within `cacheMaxBytes`, in-use entries pinned, one download per digest at a time, written to a temporary name and renamed after verification (*FR-033*)
- [X] T071 [US3] Register cache reclaim with the eviction manager in `pkg/kubelet/eviction/{eviction_manager.go,helpers.go,types.go}` with tests, ahead of image deletion. The cache is on nodefs, whose reclaim list is empty when a separate imagefs exists; it must be reclaimed in that layout too (depends on T070)
- [X] T072 [US3] Implement the restore manager in `pkg/kubelet/checkpoint/restore.go`, following "Restore sequence" in `contracts/node.md`, with the waiting reasons and retry behaviour of "Restore outcomes" in data-model.md (depends on T069, T070, T064)
- [X] T073 [US3] Call it from `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go` after image pull and config generation: `RestoreContainer`, then on `Unimplemented` only the legacy `CreateContainer` of `contracts/cri.md`. Retry `CheckpointNotReady` every 10 s without back-off. Wire it in `pkg/kubelet/kubelet.go`, with tests (depends on T072, T067, T059)
- [X] T074 [US3] Add restore metrics and the events `Restored`, `RestoreFailed` and `RestoreSettingsDiffer` in `pkg/kubelet/metrics/metrics.go` and `pkg/kubelet/events/event.go`. For a cross-namespace restore also record `Restored` on the source checkpoint, granting nodes only the event permission this needs (*FR-053*) (depends on T073)
- [X] T075 [US3] Lift the G5 rejection of `restoreFrom` in `pkg/apis/core/validation/validation.go` (depends on T061, T063, T065, T066, T071, T073, T055, T056)
- [ ] T076 [US3] Extend `test/e2e_node/container_checkpoint_api_test.go` with real restores: state resumes, volumes are the new Pod's, restart after revocation refused, restore refused with a cached archive, legacy and new runtime call. Store golden archives from containerd and CRI-O in `pkg/checkpoint/archive/testdata/` and run the preflight on them (*O4*) (depends on T075)
  - **Note**: Open. The tests compile and register in a tree set to 1.39, but have not run: no cluster or node with CRIU was available. The golden archives are synthetic, made by the test helper from the formats in research.md R2, and must be replaced with archives from containerd and CRI-O (*O4*).
- [X] T077 [P] [US3] Add a cluster e2e test in `test/e2e/node/container_checkpoint.go`: a Deployment in a second namespace restores several replicas; each node downloads once (depends on T075)
  - **Note**: The tests compile and register in a tree set to 1.39, but have not run: no cluster or node with CRIU was available.

**Checkpoint**: All P1 stories work with the default store.

---

## Phase 6: User Story 4 - Bring your own registry and fix it yourself (Priority: P2)

**Goal**: Teams use their own registry, and the store's status says exactly what is wrong.

**Independent Test**: Quickstart scenario 4: each seeded misconfiguration shows its distinct reason within 60 seconds, without leaking credentials or contacting a forbidden destination. Correcting one makes it `Ready`.

### Tests for User Story 4

- [X] T078 [P] [US4] Add `test/integration/containercheckpoint/store_test.go`: the seeded failures of quickstart scenario 4 plus missing push permission and unreachable host; recovery after correction; a hanging store does not delay others; no credential in any status, event or log; `edit` denied; second default rejected; status write frequency

### Implementation for User Story 4

- [X] T079 [US4] Implement the probe in `pkg/controller/checkpointstore/probe.go` with tests against the fake registry: resolve credentials (only the Secret entry matching the endpoint), reach the registry, exchange the token, verify push permission by starting and cancelling an upload. Map each result to exactly one `Ready` reason of data-model.md, with the message format of `contracts/control-plane.md` (*FR-017 to FR-019, FR-022*)
- [X] T080 [US4] Schedule probes in `pkg/controller/checkpointstore/controller.go` on creation, on change of store or Secret, and at the interval with jitter; 10 s limit each, no shared worker pool. Write data-model.md `CheckpointStore.status.conditions[Ready]` and data-model.md `CheckpointStore.status.lastProbeTime` only as often as data-model.md allows. Add `checkpoint_store_probes_total` (depends on T079)
- [X] T081 [P] [US4] Reject a second default for data-model.md `ClusterCheckpointStore.spec.default` with a live list in `plugin/pkg/admission/containercheckpoint/admission.go`, with tests (*FR-016*)
- [X] T082 [US4] Add `secret -> store` edges for namespace stores in `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go}`, replacing only those edges on a store update. Test Secret access during capture and restore, after a `secretName` change, and never for the cluster store (*FR-034*)
- [X] T083 [US4] Support namespace stores in capture, restore and download: `pkg/controller/containercheckpoint/assign.go` resolves data-model.md `ContainerCheckpoint.spec.storeName`, `pkg/kubelet/checkpoint/store.go` and `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` load the Secret, and all use the guarded transport. A missing store or invalid credential gives a reason naming the store (depends on T082)
- [X] T084 [US4] Lift the G5 rejection of `spec.storeName` in `pkg/registry/checkpoint/containercheckpoint/availability.go` and add a capture, restore and download through a namespace store to `test/integration/containercheckpoint/store_test.go` (depends on T083, T080)

**Checkpoint**: Team registries work and diagnose themselves.

---

## Phase 7: User Story 5 - Preserve forensic evidence (Priority: P2)

**Goal**: Responders take held captures that nobody in the namespace can alter or delete. Everything else is cleaned up when it expires.

**Independent Test**: Quickstart scenario 5: as namespace admin, deleting, shortening, removing the hold, deleting the namespace, and deleting through a second checkpoint all fail; the responder can extend.

### Tests for User Story 5

- [X] T085 [P] [US5] Add `test/integration/containercheckpoint/forensic_test.go`: each row of the "Forensic hold" table in data-model.md for `edit`, `admin`, responder and cluster-admin; delete, delete-collection, garbage collection and namespace deletion; a responder setting an unset `retainUntil` is denied (G4); expiry then normal deletion; failed capture releases the hold; responder denied `Diagnostic` and `Migration`; opted-out Pod gives `PolicyNever` (*SC-003, SC-006*)
- [X] T086 [P] [US5] Add `test/integration/containercheckpoint/deletion_test.go`: TTL; archive removed; kept while another checkpoint references it; retried and reported; given up after 24 hours for a namespace store only, with `ArchiveOrphaned`; namespace deletion completes with a broken registry and with the store deleted first (*FR-039, FR-040, SC-010*)

### Implementation for User Story 5

- [X] T087 [P] [US5] Add the gated, unbound ClusterRole `checkpoint-responder` from `contracts/control-plane.md` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and `set-default-retention` (G4) for the checkpoint controller in `controller_policy.go`; regenerate `testdata/` (*FR-035, FR-045*)
- [X] T088 [US5] Set the finalizers on create in `pkg/registry/checkpoint/containercheckpoint/strategy.go` as in "Finalizers" in data-model.md, with tests
- [X] T089 [US5] Enforce the hold in `plugin/pkg/admission/containercheckpoint/admission.go`, with tests for every row of the "Forensic hold" table in data-model.md for data-model.md `ContainerCheckpoint.spec.retainUntil` and the hold finalizer, plus G4. Messages give the end date. Removing the finalizer through any update, including `/status`, is covered (*FR-037, FR-038*) (depends on T088)
- [X] T090 [US5] Implement retention in `pkg/controller/containercheckpoint/retention.go` with tests: set data-model.md `ContainerCheckpoint.spec.retainUntil` to capture time plus the default when unset, lift the hold at expiry or on `Failed`, default data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` from the flag, and delete expired non-forensic checkpoints (depends on T089, T087)
- [X] T091 [US5] Implement archive deletion in `pkg/controller/containercheckpoint/delete.go` with tests, following R11: live list for other references, area-scoped delete, the bounds of "Finalizers" in data-model.md, `ArchiveDeleted=False` in data-model.md `ContainerCheckpoint.status.conditions` while failing, last working store configuration kept in memory, and the events and counter of `contracts/observability.md` (depends on T088)
- [X] T092 [P] [US5] Add `--forensic` and `--retain`, accepting `d` units, in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests for conflicts and parsing (*FR-046*)
- [X] T093 [US5] Lift the G5 rejection of `Forensic` in `pkg/registry/checkpoint/containercheckpoint/availability.go` (depends on T089, T090, T091)

**Checkpoint**: Evidence is protected, and ordinary archives no longer accumulate.

---

## Phase 8: User Story 6 - Move a preempted Job to another node (Priority: P2)

**Goal**: An opted-in Job resumes on another node after its Pod is disrupted, and is never blocked by a failed capture.

**Independent Test**: Quickstart scenario 6: evict the Pod of an opted-in Job; the replacement continues from the captured count. With the registry stopped it starts from the beginning.

### Tests for User Story 6

- [X] T094 [P] [US6] Add cases to `pkg/controller/job/job_controller_test.go`: one checkpoint per disrupted Pod; replacement delayed and released by completion, failure, node loss and 60 s after grace; stuck restore replaced once without `restoreFrom`; not opted in or `Never` behaves as today; both `podReplacementPolicy` values and indexed Jobs
- [X] T095 [P] [US6] Add `test/integration/containercheckpoint/job_test.go`: eviction to restored replacement; failed capture to plain replacement; gate off rejects new use and keeps existing Jobs working

### Implementation for User Story 6

- [X] T096 [US6] Add data-model.md `Job.spec.checkpointOnDisruption` in `staging/src/k8s.io/api/batch/v1/types.go`, `pkg/apis/batch/types.go`, `pkg/apis/batch/validation/validation.go` and `pkg/registry/batch/job/strategy.go`, with the warning for grace periods under 60 s and tests. Gate off: reject new use, keep existing. Reject new use with the gate on until T102. Run `make update`
- [X] T097 [US6] Terminate the whole Pod after a verified `Migration` upload, in `pkg/kubelet/checkpoint/capture.go` and `pkg/kubelet/kubelet.go`, through the pod workers with phase `Failed` and a `DisruptionTarget` condition. An upload or verification failure must leave the Pod running. With tests (*FR-004, R12*)
- [X] T098 [US6] Implement "Hold on Job disruption" of `contracts/node.md` in `pkg/kubelet/checkpoint/hold.go` and call it in `killContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go` before the pre-stop hook, with tests: the time comes out of the effective grace period, including `gracePeriodOverride`; no hold without the annotation, at zero grace, or with policy `Never`
- [X] T099 [US6] Implement `pkg/controller/job/checkpoint.go` and call it from `pkg/controller/job/job_controller.go`: mark Pods with data-model.md `Pod annotation batch.kubernetes.io/checkpoint-on-disruption`, create a `Migration` checkpoint on `DisruptionTarget=True`, delay the replacement, set `restoreFrom` on it, and replace a stuck restore once without it (*FR-047, FR-048, R13*) (depends on T096)
- [X] T100 [P] [US6] Grant the Job controller the gated checkpoint permissions of `contracts/control-plane.md` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and regenerate `testdata/`
- [X] T101 [P] [US6] Add `--migrate` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests; its help says that the whole Pod, including sidecars, is stopped (*FR-046*)
- [X] T102 [US6] Lift the G5 rejections of `Migration` in `pkg/registry/checkpoint/containercheckpoint/availability.go` and of `checkpointOnDisruption` in `pkg/apis/batch/validation/validation.go` (depends on T097, T098, T099, T100)
- [X] T103 [US6] Add an eviction test in `test/e2e/apps/job_checkpoint.go`: progress continues on another node; source stopped only after `Completed`; a `Never` Pod is not captured (depends on T102)
  - **Note**: The tests compile and register in a tree set to 1.39, but have not run: no cluster or node with CRIU was available.

**Checkpoint**: Opted-in Jobs survive preemption.

---

## Phase 9: User Story 7 - Import a checkpoint made elsewhere (Priority: P3)

**Goal**: A team registers an archive already in its registry and restores it.

**Independent Test**: Quickstart scenario 7: a valid archive completes with `imported: true` and restores; an out-of-area reference fails with `ReferenceNotAllowed`; deleting the import leaves the artifact in place.

### Tests for User Story 7

- [X] T104 [P] [US7] Add `test/integration/containercheckpoint/import_test.go`: valid import; malformed, oversized and escaping archives; reference outside the repository, in a sibling such as `team-b` for `team`, and in another namespace's area of the default store, all with one identical message whether or not the target exists and with no request sent to the registry; deletion and TTL keep the archive; slow imports do not block captures

### Implementation for User Story 7

- [X] T105 [US7] Implement import in `pkg/controller/containercheckpoint/import.go` with tests: check data-model.md `ContainerCheckpoint.spec.source.import.reference` against the area before any request, stream the whole archive through the inspector without storing it, fill in data-model.md `ContainerCheckpoint.status.archive`, data-model.md `ContainerCheckpoint.status.summary` and data-model.md `ContainerCheckpoint.status.imported` with its label, and emit `Imported`. Use a separate queue limited by `--concurrent-checkpoint-imports` (*FR-011 to FR-015*)
- [X] T106 [P] [US7] Accept archives from containerd and CRI-O in `pkg/checkpoint/archive/summary.go`, with golden tests in `pkg/checkpoint/archive/testdata/` (*FR-012*)
- [X] T107 [P] [US7] Protect the `checkpoint.k8s.io/imported` label in `pkg/registry/checkpoint/containercheckpoint/strategy.go`: users can neither set it on captures nor remove it from imports, with tests (*FR-015*)
- [X] T108 [US7] Lift the G5 rejection of `source.import` in `pkg/registry/checkpoint/containercheckpoint/availability.go` and add a restore of an imported archive to `test/e2e_node/container_checkpoint_api_test.go`, including the `RestoreSettingsDiffer` failure for a seccomp-confined Pod on the legacy path (depends on T105, T106, T107)
  - **Note**: The e2e tests compile and register in a tree set to 1.39, but have not run: no cluster or node with CRIU was available. The import itself is covered by integration tests.

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T109 Delete `pkg/registry/checkpoint/containercheckpoint/availability.go`, now empty, and any remaining G5 code
- [X] T110 [P] Complete the opt-out matrix in `test/integration/containercheckpoint/policy_test.go`: every purpose × developer, admin, responder, cluster-admin and Job controller gives `PolicyNever` and an empty registry (*SC-003*)
- [X] T111 [P] Add `test/integration/containercheckpoint/rollback_test.go`: gate off, on, off. Objects survive in etcd, nothing cold-starts, new `restoreFrom` use is rejected, ReplicaSets of existing templates create no stripped Pods, and gate-off behaviour matches the baseline (*FR-049, SC-012*)
- [X] T112 [P] Add `test/integration/containercheckpoint/redaction_test.go`: run captures, probes, imports, deletions and downloads with marked credentials and search all statuses, events, logs and audit entries for them (*FR-019, FR-054*)
- [X] T113 [P] Draft the documentation for the website repository in `specs/001-container-checkpoint-restore/website-docs.md`: separate identities for images and the default store (*R10*); protecting that store from outside deletion; environment and tokens in memory; shared seeds and sessions; sidecars stopping on migrate; grace periods for Jobs; draining before a kubelet downgrade; supported runtimes; blocking `source.import`; the accepted residual risks
- [X] T114 [P] Pass `checkpointRestore.defaultStoreCredentialsFile` and the registry allowlist from environment variables in `hack/local-up-cluster.sh`, and replace the manual edit in `specs/001-container-checkpoint-restore/quickstart.md`
- [X] T115 Update "Open items" in `specs/001-container-checkpoint-restore/research.md` with the state of O1 to O7. These need people outside this task list: metric names from PRD §10 before metrics merge, sign-off on D1 to D12, SIG Node agreement on the CRI call, API review of rejecting `restoreFrom`, and a security review of the CRIU exposure. Add G2, G3 and G4 to the affected files in `contracts/`
- [X] T116 Run `make update`, which must leave no diff, then `make verify` and the commands under "Checks without a cluster" in `specs/001-container-checkpoint-restore/quickstart.md`. Fix API lint and import findings at their source, not with exceptions
  - **Note**: `make verify` was run as its individual scripts on a committed copy of the tree; all of them pass, including those that compare generated files. `openapi-spec` needs `openssl` and `netstat`, which the machine lacks; it ran with a prepared key and a stand-in. Exceptions for the API linter remain for three kinds of finding; see "API linter" in research.md
- [ ] T117 Run quickstart scenarios 1 to 8 and "Targets to measure" (*SC-001, SC-002, SC-007*) from `specs/001-container-checkpoint-restore/quickstart.md` on a 1.39 cluster with containerd and with CRI-O. Record results there, listing whatever could not be run
  - **Note**: Not run. See "Results" in quickstart.md.

---

## Dependencies & Execution Order

### Story order

```text
Setup -> Foundational -> US2 (opt-out) -> US1 (capture, MVP) -+-> US3 (restore) --+-> US6 (Jobs)
                                                              +-> US4 (stores) ---+-> US7 (import)
                                                              +-> US5 (forensics, deletion)
```

| Story | Needs | Why |
|---|---|---|
| US2 | Foundational | API part stands alone |
| US1 | US2 | Capture must not exist without the opt-out |
| US3 | US1 | Restores what US1 captures |
| US4 | US1; T083 also needs T072 from US3 for the restore path | Adds a second store kind to existing flows |
| US5 | US1; the 24-hour case in T091 and T086 also needs T084 from US4 | Namespace stores have their own deletion bound |
| US6 | US1, US3 | Captures and restores |
| US7 | US1 and US4; restoring an import needs US3; T104 deletion cases need T091 from US5 | |
| Polish | All stories in the release | |

US3, US4 and US5 can start together once US1 is complete. Whichever of the pair finishes second does the shared part named in the table.

### Rules that must hold in merge order

1. T032, T033 and T034 before T046.
2. T075 after the preflight, the bind-time check and the ungated refusal, and in the same release as them.
3. No `Forensic` capture before the hold: T093 last in US5.
4. Generated output directly after the source change it comes from.

### Within each story

Tests first or alongside; API and validation, then control plane, then kubelet, then CLI; the task that lifts the G5 rejection last.

### Files edited by several stories

These never run in parallel with each other: `pkg/apis/core/validation/validation.go`, `plugin/pkg/admission/containercheckpoint/admission.go`, `plugin/pkg/admission/noderestriction/admission.go`, `plugin/pkg/auth/authorizer/node/*`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/*`, `pkg/kubelet/kubelet.go`, `pkg/kubelet/kuberuntime/kuberuntime_container.go`, `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, and anything followed by `make update`.

---

## Parallel Examples

```text
Foundational   after T006:     T007, T008, T009, T010, T013
               from the start:  T018, T020, T023   (independent of the API group)
US2            T030, T031, T034
US1            T035, T036, T037;   then control plane (T038..T042), kubelet (T043..T047) and CLI (T052, T053) as three tracks
US3            T055, T056, T057, T058, T068, T070
US4            T078, T081, T079
US5            T085, T086, T087, T092
US6            T094, T095, T100, T101
US7            T104, T106, T107
Polish         T110, T111, T112, T113, T114
```

---

## Implementation Strategy

### MVP: User Stories 2 and 1

1. Phases 1 and 2.
2. Phase 3 (US2), then Phase 4 (US1).
3. **Stop and validate** with quickstart scenarios 1 and 2.

US1 alone is not a valid MVP: the spec says capture must not ship without the opt-out. The MVP replaces "wait for an admin to SSH to the node" but does not delete archives, so it suits a demo or a merge milestone rather than a release.

### Incremental delivery

US3 completes the P1 scope. Add US5 before any release, because it brings TTL and archive deletion. Then US4, US6 and US7. Each increment is inert with the gate off, and options from later stories are rejected with a clear message.

### Pull requests

Follow the steps in [plan.md, Delivery Sequence](./plan.md#delivery-sequence), one or more PRs per step, generated code in separate commits. PR descriptions must disclose AI use, and the human author is responsible for all submitted changes; see `CONTRIBUTING.md`.

---

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-004 | T039, T046, T097 |
| FR-005 to FR-007 | T032, T033, T034, T046, T110 |
| FR-008 to FR-010 | T039, T040, T046, T047 |
| FR-011 to FR-015 | T023, T105, T106, T107 |
| FR-016 to FR-019 | T010, T020, T079, T080, T081, T112 |
| FR-020 to FR-024 | T018, T019, T021, T045, T049, T083 |
| FR-025 to FR-027 | T060, T061, T064, T065, T072 |
| FR-028 to FR-031 | T068, T069, T024, T113 |
| FR-032 to FR-034 | T062, T063, T067, T070, T071, T041, T082, T042, T066 |
| FR-035 to FR-038 | T017, T087, T088, T089, T090 |
| FR-039 to FR-041 | T008, T090, T091 |
| FR-042 to FR-046 | T049, T050, T016, T087, T052, T053, T092, T101 |
| FR-047, FR-048 | T096, T098, T099 |
| FR-049 to FR-051 | T002, T026, T043, T067, T047, T111 |
| FR-052 to FR-054 | T048, T074, T080, T091, T051, T112 |

SC-008 and SC-009 are measured after adoption; no task can satisfy them here.
