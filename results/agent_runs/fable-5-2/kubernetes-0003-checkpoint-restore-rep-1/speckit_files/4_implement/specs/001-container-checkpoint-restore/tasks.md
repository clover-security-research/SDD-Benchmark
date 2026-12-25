---

description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Constitution Check, research R19) and the repository's `AGENTS.md` require tests for rules and failure paths, and `contracts/authorization.md` lists outcomes that "tests assert". Unit tests are written in the same task as the code they cover (`*_test.go` beside it); integration and e2e tests are separate tasks. No trivial coverage-only tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Kubernetes monorepo; all paths are relative to the repository root and follow plan.md "Source Code".
- Short document names (`data-model.md`, `research.md`, `contracts/…`, `quickstart.md`) refer to files in `specs/001-container-checkpoint-restore/`.
- Field constraints are **not** restated here. A task that implements a field cites it as data-model.md `Entity.field`; the rule in data-model.md is the one to implement.

## Rules that apply to every task (from `AGENTS.md`)

- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `api.pb.go`, OpenAPI, clients, informers, listers or apply configurations. Edit the hand-written source and run `make update`.
- Never run `go mod tidy`. Dependency changes go through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- Nothing under `staging/src/k8s.io/` may import `k8s.io/kubernetes`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Error messages name the rule and the field or permission (shapes in `contracts/rest-api.md` "Error message shape").
- Comments explain why, not what.

## Decisions taken while generating tasks

Nobody was available to consult; these were decided here and should be reviewed with the open points in research.md.

1. **All API and config types land in Phase 2**, including `restoreFrom` (US3) and `migrationPolicy` (US7), as plan.md "Delivery order" step 1 says. The generators then run once and the API surface is reviewable as one commit. Behaviour for those fields stays in the story phases.
2. **Create-time authorizer checks (purpose, Pod delete) are in Phase 2**, not in US5/US7. Without them, the US1 increment would let any `edit` user create `Forensic` or `Migration` checkpoints unchecked. Hold enforcement stays in US5.
3. **Aggregated `view`/`edit`/`admin` rules are in Phase 2**; the controller, responder and Job-controller roles are in the story that first needs them.
4. **Metrics, table printers and `kubectl describe` are in the final phase** (plan.md step 8). Events are emitted by the story task that produces them.
5. **`storecredentials` has no entity in data-model.md.** T005 defines its response with the same `registryAuth`/`caBundle` shape as data-model.md `CheckpointAccess.status.registryAuth` and `CheckpointAccess.status.caBundle`. Flagged for `/speckit-analyze`.
6. **The egress guard always refuses loopback, and the registry fake listens on loopback.** T016 gives the guard an injectable resolver and dialer that only test code can set (no flag, no config field). Tests must still prove refusal using the real guard.
7. **Gate version**: use the version the tree builds as when T001 is implemented (research R16).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and empty API group so later work compiles and registers

- [X] T001 Add feature gate `ContainerCheckpointAPI` (alpha, default off, depends on `ContainerCheckpoint`, versioned per research R16) in `pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [X] T002 [P] Create external group skeleton `checkpoint.k8s.io/v1alpha1` in `staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go` and `staging/src/k8s.io/api/checkpoint/v1alpha1/register.go`, using `staging/src/k8s.io/api/lifecycle/v1alpha1/` as the template
- [X] T003 [P] Create internal group skeleton in `pkg/apis/checkpoint/doc.go`, `pkg/apis/checkpoint/register.go`, `pkg/apis/checkpoint/install/install.go`, `pkg/apis/checkpoint/v1alpha1/doc.go` and `pkg/apis/checkpoint/v1alpha1/register.go`, using `pkg/apis/lifecycle/` as the template
- [X] T004 Register the group everywhere `lifecycle.k8s.io/v1alpha1` is listed by hand: `hack/lib/init.sh`, `staging/src/k8s.io/api/roundtrip_test.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go` (depends on T002, T003)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, validation, storage, base RBAC and the shared registry/egress code that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API and configuration types

- [X] T005 Define external types in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`: `ContainerCheckpoint` with data-model.md `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.archive.reference`, `ContainerCheckpoint.spec.storeRef.name`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retainUntil`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.origin`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.completionTime`, `ContainerCheckpoint.status.archive.repository`, `ContainerCheckpoint.status.archive.tag`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, `ContainerCheckpoint.status.summary.security`, `ContainerCheckpoint.status.conditions`; `CheckpointStore` and `ClusterCheckpointStore` with data-model.md `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore.spec.default`, `CheckpointStore.status.conditions[Ready]`, `CheckpointStore.status.lastCheckTime`; `CheckpointGrant` with data-model.md `CheckpointGrant.spec.from[].namespace` and `CheckpointGrant.spec.checkpoints[].name`; `CheckpointAccess` with data-model.md `CheckpointAccess.spec.containerName`, `CheckpointAccess.status.reference`, `CheckpointAccess.status.digest`, `CheckpointAccess.status.sizeBytes`, `CheckpointAccess.status.summary`, `CheckpointAccess.status.registryAuth`, `CheckpointAccess.status.caBundle`; a `storecredentials` response type (decision 5); typed constants for the phase, origin, purpose, condition types (data-model.md "Conditions"), failure reasons (data-model.md "Phases"), store reasons (research R8) and finalizers (data-model.md "Lifecycle rules")
- [X] T006 Mirror T005 as internal types in `pkg/apis/checkpoint/types.go` and add a fuzzer in `pkg/apis/checkpoint/fuzzer/fuzzer.go`, registered in `pkg/api/testing/fuzzer.go`
- [X] T007 [P] Add data-model.md `v1.Container.restoreFrom.name` and `v1.Container.restoreFrom.namespace`, the opt-out annotation key for data-model.md `v1.Pod annotation checkpoint.k8s.io/policy`, and constants for data-model.md `Container waiting reasons` (`CheckpointNotReady`, `CheckpointNotFound`, `RestoreFailed`) in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`
- [X] T008 [P] Add data-model.md `batch/v1.JobSpec.migrationPolicy.containerName` in `staging/src/k8s.io/api/batch/v1/types.go` and `pkg/apis/batch/types.go`
- [X] T009 [P] Add `KubeletConfiguration.containerCheckpoint` (`enabled`, `maxArchiveSize`, `cacheSize`, `deniedCIDRs`, `allowedCIDRs`, per `contracts/cri.md` "Kubelet configuration") in `staging/src/k8s.io/kubelet/config/v1beta1/types.go` and `pkg/kubelet/apis/config/types.go`, defaults in `pkg/kubelet/apis/config/v1beta1/defaults.go`, validation with tests in `pkg/kubelet/apis/config/validation/validation.go`
- [X] T010 [P] Add controller component config (`storeCheckInterval`, `maxArchiveSize`, `concurrentSyncs`, denied/allowed CIDRs, defaults per `contracts/observability.md` "Operator configuration") in `pkg/controller/checkpoint/config/types.go`, `pkg/controller/checkpoint/config/v1alpha1/` (defaults, conversion, register), `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, with flags in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go` wired into `cmd/kube-controller-manager/app/options/options.go`, using `pkg/controller/evictionrequest/config/` as the template
- [X] T011 Add defaulting for data-model.md `ContainerCheckpoint.spec.purpose` in `pkg/apis/checkpoint/v1alpha1/defaults.go` (TTL and retention defaults are stamped by the strategy, not here; research R17)
- [X] T012 Implement validation with table-driven tests in `pkg/apis/checkpoint/validation/validation.go` and `pkg/apis/checkpoint/validation/validation_test.go` for every rule on data-model.md `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.archive.reference` (syntax and digest only; store containment is T074), `ContainerCheckpoint.spec.storeRef.name`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retainUntil`, the immutability rule under data-model.md "ContainerCheckpoint spec", `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name` (including the cluster-store `.namespace` rule), `CheckpointStore.spec.caBundle`, `CheckpointGrant.spec.from[].namespace`, `CheckpointGrant.spec.checkpoints[].name`, and status-update validation for data-model.md `ContainerCheckpoint.status.phase` transitions (data-model.md "Phases") and the set-once fields `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.archive.repository`, `ContainerCheckpoint.status.archive.tag`; messages per `contracts/rest-api.md` "Error message shape"
- [X] T013 [P] Validate data-model.md `v1.Container.restoreFrom.name` and `v1.Container.restoreFrom.namespace` (allowed container kinds, immutability) with tests in `pkg/apis/core/validation/validation.go`, and drop the field on create when the gate is off (kept on update if already set, research R16) with tests in `pkg/api/pod/util.go`
- [X] T014 [P] Validate data-model.md `batch/v1.JobSpec.migrationPolicy.containerName` with tests in `pkg/apis/batch/validation/validation.go`, and drop the field when the gate is off with tests in `pkg/api/job/util.go`
- [X] T015 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, clients, informers, listers and apply configurations for T005–T014; regenerate API fixtures under `staging/src/k8s.io/api/testdata/`; add `hack/kube-api-linter/exceptions.yaml` entries only where a rule cannot be met, each with its reason; confirm `make test WHAT=./pkg/apis/checkpoint/...` and `make test WHAT=./pkg/api/testing` pass

### Shared registry and egress code

- [X] T016 [P] Implement the destination guard and guarded `http.Transport` per research R7 and `contracts/observability.md` "Store connections" in `pkg/checkpoint/egress/guard.go` and `pkg/checkpoint/egress/transport.go`, with tests in `pkg/checkpoint/egress/guard_test.go` covering each refused address class, IPv4-mapped forms, redirect to a refused address, rebinding (second lookup never happens), `http` scheme, redirect limit, credential stripping across hosts, and denied/allowed CIDR lists; resolver and dialer injectable from test code only (decision 6)
- [X] T017 Implement the minimal OCI distribution client per research R6 (ping, Basic and Bearer auth, chunked blob upload, upload cancel, manifest put/head/get/delete, blob get, streaming digest and size verification) and the failure classification and message builder per research R8 and `contracts/observability.md` "Store `Ready` condition" in `pkg/checkpoint/registry/client.go`, `pkg/checkpoint/registry/auth.go`, `pkg/checkpoint/registry/errors.go`, with tests in `pkg/checkpoint/registry/` asserting the exact message for every reason and that non-registry bodies are described, never copied (depends on T016)
- [X] T018 Implement the in-process TLS registry fake (modes: healthy, wrong password, push denied, unknown repository, HTML body, redirect to a refused address, token realm on a refused address, digest corruption, oversize blob; records every connection it receives) in `pkg/checkpoint/registry/registrytest/fake.go` (depends on T017)
- [X] T019 Promote `github.com/opencontainers/image-spec` to a direct dependency with `hack/pin-dependency.sh` and `hack/update-vendor.sh` once T017 imports it (no new modules; never `go mod tidy`)

### API server storage and base authorization

- [X] T020 Add kube-apiserver flags `--container-checkpoint-default-ttl`, `--container-checkpoint-default-forensic-retention`, `--container-checkpoint-max-archive-size`, `--container-checkpoint-max-concurrent-downloads`, `--container-checkpoint-store-denied-cidrs`, `--container-checkpoint-store-allowed-cidrs` (defaults per `contracts/observability.md` "Operator configuration") in `pkg/kubeapiserver/options/containercheckpoint.go`, wired through `cmd/kube-apiserver/app/options/options.go` into a config struct consumed by T026
- [X] T021 [P] Implement `CheckpointStore` strategy and storage with `/status` in `pkg/registry/checkpoint/checkpointstore/strategy.go` and `pkg/registry/checkpoint/checkpointstore/storage/storage.go`, with strategy tests
- [X] T022 [P] Implement `ClusterCheckpointStore` strategy and storage with `/status`, rejecting a second default per data-model.md `ClusterCheckpointStore.spec.default`, in `pkg/registry/checkpoint/clustercheckpointstore/strategy.go` and `pkg/registry/checkpoint/clustercheckpointstore/storage/storage.go`, with tests for create and update
- [X] T023 [P] Implement `CheckpointGrant` strategy and storage in `pkg/registry/checkpoint/checkpointgrant/strategy.go` and `pkg/registry/checkpoint/checkpointgrant/storage/storage.go`
- [X] T024 Implement `ContainerCheckpoint` strategy and storage in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/registry/checkpoint/containercheckpoint/storage/storage.go`: stamp the default for data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` from the T020 flag, add finalizer `checkpoint.k8s.io/archive` to captured (not imported) checkpoints per data-model.md "Lifecycle rules", reset status on spec writes and spec on status writes, `/status` subresource, and selectable field data-model.md `ContainerCheckpoint.status.nodeName`; with strategy tests
- [X] T025 Implement the authorizer wrapper for create in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` (template: `pkg/registry/rbac/role/policybased/storage.go`): `use checkpointpurposes/<purpose>` for data-model.md `ContainerCheckpoint.spec.purpose`, `delete` on the source Pod for `Migration`, and `update containercheckpoints/finalizers` to remove the archive finalizer, exactly as in `contracts/authorization.md` "Checks made in storage"; `403` messages name the missing permission; tests in `pkg/registry/checkpoint/containercheckpoint/policybased/storage_test.go`
- [X] T026 Implement `RESTStorageProvider` (authorizer, T020 config, listers) in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, served only when the gate is on, and install it: provider and group version in `pkg/controlplane/instance.go`, alpha resources in `pkg/kubeapiserver/default_storage_factory_builder.go`, group priority in `cmd/kube-apiserver/app/aggregator.go` (depends on T021–T025)
- [X] T027 [P] Add storage fixtures for the four stored kinds in `test/integration/etcd/data.go`
- [X] T028 [P] Add the aggregated `view`, `edit` and `admin` rules from `contracts/authorization.md` "Default roles", gated on `ContainerCheckpointAPI`, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml`
- [X] T029 Create the integration harness in `test/integration/checkpoint/main_test.go` and `test/integration/checkpoint/util_test.go` (API server with gate and `--runtime-config`, RBAC enabled, T018 registry fake, helpers for users, node identities and a default store) plus `test/integration/checkpoint/api_test.go` covering CRUD, validation rejections with their messages, spec immutability, and users being unable to write `/status` (depends on T026, T028)

**Checkpoint**: Foundation ready — the four kinds are served, validated and authorized; user story work can begin

---

## Phase 3: User Story 1 - Capture and download a checkpoint without node access (Priority: P1) 🎯 MVP

**Goal**: A namespace `edit` user checkpoints a running container into the default store and downloads the verified archive through the API, with no node access.

**Independent Test**: With the gate on and a default `ClusterCheckpointStore`, a user holding only `edit` runs `kubectl checkpoint POD -c C` and `kubectl checkpoint download NAME -o file.tar`; the container keeps running, no file stays on the node, and `view` is refused the archive (quickstart.md scenarios 1–4).

### Tests for User Story 1

- [X] T030 [P] [US1] Integration test in `test/integration/checkpoint/capture_test.go`: `edit` user creates a checkpoint, controller assigns it, a client acting as the assigned node reports progress, controller verifies and completes; `PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `NoDefaultStore`, `StoreNotReady` each end `Failed` with no artifact in the fake; node-reported digest that does not match the registry never reaches `Completed`; TTL deletion removes object and artifact
- [X] T031 [P] [US1] Integration test in `test/integration/checkpoint/node_test.go` for `contracts/authorization.md` "Nodes": list/watch only with the exact field selector, no get/update/`storecredentials` for another node's checkpoint, `storecredentials` refused in terminal phases, NodeRestriction rejects `phase: Completed` and changes to node, Pod UID, repository or tag, no access to stores, grants or store Secrets
- [X] T032 [P] [US1] Integration test in `test/integration/checkpoint/download_test.go` for every row of `contracts/rest-api.md` "GET …/archive": `200` with headers, `view` gets `403`, `409` when not `Completed`, `413`, `429` with `Retry-After` at the concurrency cap, `502` with classification and no body, aborted stream on digest or size mismatch

### Implementation for User Story 1

- [X] T033 [P] [US1] Add `system:controller:checkpoint-controller` per `contracts/authorization.md` "Default roles" in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/controller-roles-featuregates.yaml` and `controller-role-bindings` fixtures
- [X] T034 [US1] Implement the checkpoint controller core in `pkg/controller/checkpoint/controller.go` with tests in `pkg/controller/checkpoint/controller_test.go`: validate the request (`Pending → Failed` reasons in data-model.md "Phases" except `PolicyNever`, which is T048), resolve the default store, assign data-model.md `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.archive.repository` and `ContainerCheckpoint.status.archive.tag` (default-store layout in research R9) with condition `Assigned`, fail checkpoints whose Pod disappears, and move `Uploading → Completed` only after verifying the manifest as data-model.md "Phases" requires, setting `ContainerCheckpoint.status.archive.reference`, confirming `ContainerCheckpoint.status.archive.digest` and `ContainerCheckpoint.status.archive.sizeBytes`, and setting `ContainerCheckpoint.status.origin` and `ContainerCheckpoint.status.completionTime`
- [X] T035 [US1] Implement store probing for `ClusterCheckpointStore` (on create/update and every `storeCheckInterval`; ping, authenticate, start and cancel an upload; research R8) writing data-model.md `CheckpointStore.status.conditions[Ready]` and `CheckpointStore.status.lastCheckTime`, with credentials read per data-model.md `CheckpointStore.spec.credentialsSecretRef.name`, in `pkg/controller/checkpoint/store.go` with tests in `pkg/controller/checkpoint/store_test.go`
- [X] T036 [US1] Implement expiry and archive cleanup in `pkg/controller/checkpoint/cleanup.go` with tests in `pkg/controller/checkpoint/cleanup_test.go`: delete non-forensic checkpoints per the TTL rule in data-model.md "Lifecycle rules" using `ContainerCheckpoint.status.completionTime` and `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`; on deletion remove the manifest (and blob where allowed), then the finalizer; on failure retry with backoff and set condition `ArchiveDeleted=False` with the reason; emit event `ArchiveDeleted` (research R14, SC-008)
- [X] T037 [US1] Register the controller: descriptor in `cmd/kube-controller-manager/app/checkpoint.go`, registration in `cmd/kube-controller-manager/app/controllermanager.go`, name in `cmd/kube-controller-manager/names/controller_names.go`; started only when the gate is on; builds its registry client through `pkg/checkpoint/egress` with the T010 CIDR settings and the control-plane addresses of research R7
- [X] T038 [P] [US1] Extend the node authorizer per `contracts/authorization.md` "Nodes" (checkpoint vertex with an edge to the assigned node, field-selector-scoped list/watch on data-model.md `ContainerCheckpoint.status.nodeName`, `get`, `/status` update and patch, `storecredentials` get) in `plugin/pkg/auth/authorizer/node/graph.go`, `plugin/pkg/auth/authorizer/node/graph_populator.go` and `plugin/pkg/auth/authorizer/node/node_authorizer.go`, with tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go`
- [X] T039 [P] [US1] Limit node writes to checkpoint status per research R4 (allowed: data-model.md `ContainerCheckpoint.status.phase` values the node may set, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, `ContainerCheckpoint.status.summary.security`, `ContainerCheckpoint.status.conditions`) in `plugin/pkg/admission/noderestriction/admission.go` with tests in `plugin/pkg/admission/noderestriction/admission_test.go`
- [X] T040 [US1] Implement the store credential resolver (default store: operator Secret, host-scoped output only) in `pkg/registry/checkpoint/containercheckpoint/storage/credentials.go` and the node-only `storecredentials` GET subresource in `pkg/registry/checkpoint/containercheckpoint/storage/storecredentials.go`, registered in `pkg/registry/checkpoint/rest/storage_checkpoint.go`; refuse terminal phases per `contracts/authorization.md` "Nodes"
- [X] T041 [US1] Implement the `archive` connect subresource per `contracts/rest-api.md` "GET …/archive" and research R13 (stream the layer blob through `pkg/checkpoint/registry`, never buffer, enforce data-model.md `ContainerCheckpoint.status.archive.sizeBytes` and `ContainerCheckpoint.status.archive.digest` while streaming, `Checkpoint-Digest` header, per-server concurrency limiter) in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`, registered in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, and mark it long-running in `pkg/controlplane/apiserver/config.go`
- [X] T042 [US1] Implement the kubelet capture manager per `contracts/cri.md` "Kubelet: assigned capture" and research R11 in `pkg/kubelet/containercheckpoint/manager.go` and `pkg/kubelet/containercheckpoint/capture.go` with tests in `pkg/kubelet/containercheckpoint/capture_test.go`: watch checkpoints assigned to this node, one capture per container in creation order with later ones left `Pending` (reason `Queued`), `PodGone`, free-space reserve (`InsufficientDiskSpace`), `CheckpointContainer` into `<checkpoints-dir>/capture/<checkpoint-uid>/` (data-model.md "Node-local state"), `ArchiveTooLarge`, fetch `storecredentials`, push blob and manifest (research R9 format) to the assigned repository and tag through `pkg/checkpoint/egress`, report data-model.md `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount` and conditions `Captured`/`Uploaded`, emit events `Captured`, `Uploaded`, `CaptureFailed`, and remove the local directory on every exit path (tests assert it is gone after success, each failure, and a cancelled upload)
- [X] T043 [US1] Start the manager in `pkg/kubelet/kubelet.go` only when the gate is on and `containerCheckpoint.enabled` is true, clearing `<checkpoints-dir>/capture/` at start; leave the existing `/checkpoint` endpoint in `pkg/kubelet/server/server.go` untouched (FR-031)
- [X] T044 [P] [US1] Implement `kubectl checkpoint POD -c CONTAINER` (flags `--name`, `--store`, `--ttl`, `--wait`, `--timeout`, `-o`; output and exit codes per `contracts/kubectl-checkpoint.md` "Create") in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`
- [X] T045 [US1] Implement `kubectl checkpoint download NAME -o FILE` per `contracts/kubectl-checkpoint.md` "Download" (`FILE.partial` at 0600, hash while writing, rename only on size and digest match, `-o -` rejected) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go` covering mismatch, short read and the server errors passed through unchanged

**Checkpoint**: User Story 1 works end to end and can be demonstrated on its own

---

## Phase 4: User Story 2 - Opted-out workloads are never captured (Priority: P1)

**Goal**: A Pod carrying `checkpoint.k8s.io/policy: Never` is never captured by anyone for any purpose; nothing is paused or written.

**Independent Test**: Annotate a Pod and request `Diagnostic`, `Forensic` and `Migration` captures as different identities; every one ends `Failed`/`PolicyNever`, the runtime is never called and the registry fake receives nothing (quickstart.md scenario 5). The Job-migration leg of the story is asserted in T089 once US7 exists.

### Tests for User Story 2

- [X] T046 [P] [US2] Integration test in `test/integration/checkpoint/optout_test.go`: for each purpose and for namespace admin and cluster-admin identities the checkpoint ends `Failed` with `PolicyNever` and the fake records zero uploads; annotation added while the checkpoint is `Pending` behind another capture gives `PolicyNever`; annotation values other than `Never` do not block (data-model.md `v1.Pod annotation checkpoint.k8s.io/policy`)

### Implementation for User Story 2

- [X] T047 [US2] Add the authoritative opt-out check to `pkg/kubelet/containercheckpoint/capture.go`: re-read the Pod from the pod manager immediately before the runtime call and fail with `PolicyNever` per data-model.md `v1.Pod annotation checkpoint.k8s.io/policy`, before the capture directory is created or `status.phase` moves to `Capturing`; tests in `pkg/kubelet/containercheckpoint/capture_test.go` assert zero `CheckpointContainer` calls on the fake runtime, no directory, and no `storecredentials` request, including when the annotation appears while queued
- [X] T048 [US2] Add the fail-fast opt-out check to validation in `pkg/controller/checkpoint/controller.go` (`Pending → Failed`, reason `PolicyNever`, before assignment, all purposes including `Migration`) with tests in `pkg/controller/checkpoint/controller_test.go`

**Checkpoint**: User Stories 1 and 2 together are the shippable capture feature

---

## Phase 5: User Story 3 - Restore a warm checkpoint into new Pods, including across namespaces (Priority: P2)

**Goal**: A container with `restoreFrom` resumes from a verified archive under the security settings its own Pod spec declares, across namespaces only with a grant, and never cold-starts instead.

**Independent Test**: Checkpoint a container, create a Deployment whose template restores from it and confirm replicas resume captured state; repeat from a second namespace without and with a `CheckpointGrant`; mismatched settings, an unsupported node and a crafted privileged archive all end in `RestoreFailed` (quickstart.md scenarios 6–10).

### Tests for User Story 3

- [X] T049 [P] [US3] Integration test in `test/integration/checkpoint/access_test.go` for `contracts/authorization.md` "`checkpointaccess` evaluation": same-namespace success; cross-namespace without a grant returns a `404` byte-for-byte the same as a missing checkpoint; grant for all checkpoints and for named ones; withdrawn grant refuses the next call; `409` `CheckpointNotReady`; `400` for a container without `restoreFrom`; a node cannot call it for a Pod bound to another node; `restoreFrom` is read from the stored Pod, not the request; returned credentials are for the store host only; a `ValidatingAdmissionPolicy` can forbid `restoreFrom` (FR-023)
- [X] T050 [P] [US3] Node e2e in `test/e2e_node/checkpoint_restore_test.go` (extends the setup in `test/e2e_node/checkpoint_container.go`; skipped when the runtime lacks `container_restore`): capture then restore resumes in-memory state and records `Restored`; differing `runAsUser` or capabilities gives `RestoreFailed` listing the fields; `containerCheckpoint.enabled: false` gives `RestoreFailed` and the entrypoint never runs; crafted archive (root credentials and full capabilities recorded as unprivileged) restored into a Pod meeting `restricted` fails and leaves no privileged process (SC-006, research R10)

### Implementation for User Story 3

- [X] T051 [US3] Add data-model.md `ContainerConfig.restore` (`ContainerRestoreConfig.archive_path`) and `RuntimeFeatures.container_restore` with the contract comments from `contracts/cri.md` "CRI additions" (including the five MUSTs) to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`, then run `make update` to regenerate `api.pb.go`
- [X] T052 [US3] Add restore support (records `restore` on `CreateContainer`, configurable `container_restore` and failure injection) to `staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go`
- [X] T053 [P] [US3] Add `RuntimeFeatures.ContainerRestore` in `pkg/kubelet/container/runtime.go` and populate it from data-model.md `RuntimeFeatures.container_restore` where the kubelet converts the CRI status in `pkg/kubelet/kuberuntime/kuberuntime_manager.go`
- [X] T054 [P] [US3] Add the `ContainerRestore` node declared feature, inferred from any container with data-model.md `v1.Container.restoreFrom.name`, in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containerrestore/container_restore.go` with tests, registered in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/registry.go`, and declared by the kubelet in `pkg/kubelet/kubelet_node_declared_features.go` only when gate, per-node switch and runtime capability all hold
- [X] T055 [P] [US3] Implement grant evaluation per data-model.md "CheckpointGrant" evaluation rule over `CheckpointGrant.spec.from[].namespace` and `CheckpointGrant.spec.checkpoints[].name` in `pkg/checkpoint/grant/grant.go` with tests in `pkg/checkpoint/grant/grant_test.go`
- [X] T056 [P] [US3] Implement streaming structural validation and recorded-settings extraction per research R9 "Validation" (size cap, entry types and names, `spec.dump`/`config.dump` parsing, `rootfs-diff.tar` header scan, `os.Root` for unpacked metadata) in `pkg/checkpoint/archive/validate.go` and `pkg/checkpoint/archive/settings.go`, with tests in `pkg/checkpoint/archive/` using crafted tars (links, devices, `..`, absolute paths, oversize, truncated)
- [X] T057 [US3] Implement the `pods/{name}/checkpointaccess` create subresource per research R5 and `contracts/authorization.md` "`checkpointaccess` evaluation", taking data-model.md `CheckpointAccess.spec.containerName` and returning `CheckpointAccess.status.reference`, `CheckpointAccess.status.digest`, `CheckpointAccess.status.sizeBytes`, `CheckpointAccess.status.summary`, `CheckpointAccess.status.registryAuth` and `CheckpointAccess.status.caBundle`, in `pkg/registry/core/pod/storage/checkpointaccess.go` with tests, wired in `pkg/registry/core/pod/storage/storage.go` and `pkg/registry/core/rest/storage_core.go`; uses T055 and the T040 resolver; served only when the gate is on (depends on T055)
- [X] T058 [US3] Allow `create pods/checkpointaccess` for the node the Pod is bound to, and nothing else, in `plugin/pkg/auth/authorizer/node/node_authorizer.go` with tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go`
- [X] T059 [US3] Implement archive fetch and cache in `pkg/kubelet/containercheckpoint/restore.go` and `pkg/kubelet/containercheckpoint/cache.go` with tests: call `checkpointaccess` for this Pod and container every time, map `404`/`403` to `CheckpointNotFound` and `409` to `CheckpointNotReady`, fetch through `pkg/checkpoint/egress` verifying digest and size while streaming, validate with T056, keep verified blobs under `<checkpoints-dir>/cache/sha256/<digest>` within `cacheSize` (LRU), and use a cached blob only after a successful `checkpointaccess` call for the restoring Pod returning the same digest (data-model.md "Node-local state", FR-019); tests assert a second Pod without entitlement cannot use the cached file (depends on T056, T057)
- [X] T060 [US3] Implement comparison of the cold-start `ContainerConfig` with the archive's recorded settings (field list in research R10) producing the message shape in `contracts/cri.md` ("pod spec differs from checkpoint: …") in `pkg/kubelet/containercheckpoint/compare.go` with table-driven tests in `pkg/kubelet/containercheckpoint/compare_test.go` (depends on T056)
- [X] T061 [US3] Add the restore branch to `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go` following `contracts/cri.md` "Kubelet: container with `restoreFrom`" step by step: support check, access, fetch, validate, image pull and equality with the recorded image, compare, then `CreateContainer` with data-model.md `ContainerConfig.restore` set; surface data-model.md `Container waiting reasons`; add `Restored` and `RestoreFailed` to `pkg/kubelet/events/event.go` and emit them; tests in `pkg/kubelet/kuberuntime/kuberuntime_container_test.go` assert that for every failure row, for gate off, node disabled and runtime without `container_restore`, and on container restart, the fake runtime never receives a `CreateContainer` without `restore` for a `restoreFrom` container (depends on T052, T053, T059, T060)
- [X] T062 [US3] Report data-model.md `ContainerCheckpoint.status.summary.security` at capture, extracted with T056 from the archive just written, in `pkg/kubelet/containercheckpoint/capture.go` with a test in `pkg/kubelet/containercheckpoint/capture_test.go`

**Checkpoint**: Capture and restore both work; cross-namespace restore is closed without a grant

---

## Phase 6: User Story 4 - Bring your own registry and see why it does not work (Priority: P2)

**Goal**: Namespace admins define a `CheckpointStore`; within a minute it reports an accurate, safe `Ready` status, and checkpoints naming it are stored there with the store's own credentials.

**Independent Test**: Create stores with a wrong password, unknown host, untrusted CA, an HTML endpoint and an endpoint resolving to a metadata address; each shows its distinct reason within 60 s, nothing reaches the refused address, and fixing the password turns the store `Ready` (quickstart.md scenario 11).

### Tests for User Story 4

- [X] T063 [P] [US4] Integration test in `test/integration/checkpoint/store_test.go`: each fake mode yields the reason and message from `contracts/observability.md` "Store `Ready` condition" within the check interval; HTML and other non-registry bodies never appear in status; endpoint, redirect and token realm resolving to refused addresses produce `DestinationNotPermitted` and zero recorded connections there (SC-010); wrong Secret type gives `CredentialsInvalid`; fixing the store flips `Ready=True` on the next check; a checkpoint naming a not-ready store never reaches assignment; a capture into a namespace store lands at `<repository>:<checkpoint-uid>` and is downloadable; a store with captured checkpoints cannot be removed

### Implementation for User Story 4

- [X] T064 [US4] Extend probing to `CheckpointStore` in `pkg/controller/checkpoint/store.go` with tests in `pkg/controller/checkpoint/store_test.go`: resolve the Secret per data-model.md `CheckpointStore.spec.credentialsSecretRef.name` (wrong type or missing → `CredentialsInvalid`), trust data-model.md `CheckpointStore.spec.caBundle`, probe data-model.md `CheckpointStore.spec.endpoint` and `CheckpointStore.spec.repository`, write `CheckpointStore.status.conditions[Ready]` with a reason from the closed set in research R8 and `CheckpointStore.status.lastCheckTime` on every probe
- [X] T065 [US4] Resolve data-model.md `ContainerCheckpoint.spec.storeRef.name` in `pkg/controller/checkpoint/controller.go` with tests in `pkg/controller/checkpoint/controller_test.go`: fail or hold with `StoreNotReady` before assignment (US4 scenario 6), use the namespace-store layout of research R9 for `ContainerCheckpoint.status.archive.repository` and `ContainerCheckpoint.status.archive.tag`, and use the store's credentials for verification
- [X] T066 [US4] Extend the credential resolver in `pkg/registry/checkpoint/containercheckpoint/storage/credentials.go` to namespace stores (Secret in the store's namespace, CA bundle, host-scoped output) so `storecredentials`, `archive` and `checkpointaccess` serve checkpoints held in a `CheckpointStore`; tests in `pkg/registry/checkpoint/containercheckpoint/storage/credentials_test.go`
- [X] T067 [US4] Implement the `checkpoint.k8s.io/store-in-use` finalizer per data-model.md "CheckpointStore" (added while captured checkpoints reference the store, removed when none do) and use each checkpoint's own store and credentials for archive deletion, keeping `ArchiveDeleted=False` with the reason while the store or its Secret is missing, in `pkg/controller/checkpoint/cleanup.go` with tests in `pkg/controller/checkpoint/cleanup_test.go`

**Checkpoint**: Team-owned stores work for capture, download, restore and cleanup

---

## Phase 7: User Story 5 - Forensic capture with a retention hold (Priority: P3)

**Goal**: A `checkpoint-responder` takes a `Forensic` capture in any namespace; it and its archive cannot be removed or shortened by namespace users until `retainUntil`.

**Independent Test**: As a responder run `kubectl checkpoint POD -c C -n NS --forensic --retain 400d`; as namespace admin try to delete it, move `retainUntil` earlier, strip the finalizer and delete the namespace; all fail until the hold passes (quickstart.md scenarios 12–13).

### Tests for User Story 5

- [X] T068 [P] [US5] Integration test in `test/integration/checkpoint/hold_test.go` asserting `contracts/authorization.md` "Outcomes that must hold": responder creates `Forensic` in any namespace and downloads it; `edit` cannot create `Forensic`, change `retainUntil` or delete a held checkpoint; `admin` cannot delete, shorten, clear, or remove the archive finalizer; `deletecollection` skips or fails on held objects; responder can extend but not shorten; responder cannot create `Diagnostic` or `Migration` and cannot delete; cluster-admin can release; namespace deletion stays `Terminating` with a held checkpoint and the garbage collector cannot remove it; after `retainUntil` an authorized delete removes object and archive; the TTL controller never deletes a forensic checkpoint; default `retainUntil` is creation plus the configured retention; forensic archives are in the default store

### Implementation for User Story 5

- [X] T069 [US5] Stamp the default for data-model.md `ContainerCheckpoint.spec.retainUntil` at create from `--container-checkpoint-default-forensic-retention` (research R14) and leave data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` unset for `Forensic` in `pkg/registry/checkpoint/containercheckpoint/strategy.go` with tests in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go`
- [X] T070 [US5] Add hold enforcement to `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` per `contracts/authorization.md` "Checks made in storage" and the hold definition in data-model.md "Lifecycle rules": any change to data-model.md `ContainerCheckpoint.spec.retainUntil` needs `use checkpointpurposes/forensic`; moving it earlier or into the past, and delete or deletecollection of a held checkpoint, need `releasehold`; message shape per `contracts/rest-api.md`; tests in `pkg/registry/checkpoint/containercheckpoint/policybased/storage_test.go` including the controller identities that must be refused
- [X] T071 [P] [US5] Add ClusterRole `checkpoint-responder` (not aggregated, unbound) per `contracts/authorization.md` "Default roles" in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml`
- [X] T072 [P] [US5] Add `--forensic` and `--retain` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` per `contracts/kubectl-checkpoint.md` (incompatible flags rejected, `d`/`h` durations sent as an absolute data-model.md `ContainerCheckpoint.spec.retainUntil`) with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: Forensic captures are protected by the hold

---

## Phase 8: User Story 6 - Import a checkpoint produced elsewhere (Priority: P3)

**Goal**: A team registers an archive already in its own `CheckpointStore` as a `ContainerCheckpoint` by digest and restores from it; deleting the import leaves the artifact alone.

**Independent Test**: Push an archive made outside the cluster to the team registry, import it by digest, restore a Pod from it, delete the checkpoint and confirm the artifact is still there (quickstart.md scenarios 14–15). Depends on US4 (namespace stores); the restore leg depends on US3.

### Tests for User Story 6

- [X] T073 [P] [US6] Integration test in `test/integration/checkpoint/import_test.go`: import by digest becomes `Completed` with `origin: Imported`, archive fields and summary set, and no node assignment or capture; by-tag, other-repository, other-host, missing `storeRef` and non-`Diagnostic` imports are each rejected at create with the rule named; `ArchiveNotFound`, `NotACheckpointArchive`, `ArchiveTooLarge` and `StoreNotReady` end `Failed`; deleting an import leaves the artifact in the fake and the object has no archive finalizer; `checkpointaccess` works for an imported checkpoint

### Implementation for User Story 6

- [X] T074 [US6] Reject at create an import whose data-model.md `ContainerCheckpoint.spec.source.archive.reference` is not under the endpoint and repository of the store named by data-model.md `ContainerCheckpoint.spec.storeRef.name` (store looked up through the provider's lister; FR-010) in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` with tests in `pkg/registry/checkpoint/containercheckpoint/policybased/storage_test.go`
- [X] T075 [US6] Implement the importer in `pkg/controller/checkpoint/importer.go` with tests in `pkg/controller/checkpoint/importer_test.go`: wait for the store to be `Ready`, fetch the manifest by digest with the store's credentials, require exactly one tar or tar+gzip layer (research R9), stream the blob through `pkg/checkpoint/archive` validation under the size limit, then set data-model.md `ContainerCheckpoint.status.origin`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, `ContainerCheckpoint.status.summary.security`, `ContainerCheckpoint.status.completionTime`, condition `Imported`, and emit event `Imported`; import failure reasons per data-model.md "Phases"; never assign a node
- [X] T076 [US6] Make deletion and TTL expiry of imported checkpoints skip registry deletion (decided on data-model.md `ContainerCheckpoint.status.origin` and the absent finalizer) in `pkg/controller/checkpoint/cleanup.go` with tests in `pkg/controller/checkpoint/cleanup_test.go`, and exclude imports from the store-in-use count

**Checkpoint**: Archives built elsewhere can be registered and restored

---

## Phase 9: User Story 7 - Move a preempted Job to another node (Priority: P3)

**Goal**: An opted-in Job answers an eviction of its Pod with a `Migration` checkpoint; the source Pod is removed only after the upload is verified and the replacement restores from the checkpoint.

**Independent Test**: Run a Job with `migrationPolicy`, create an `EvictionRequest` for its Pod, and confirm the replacement continues from captured progress on another node; a Job without the policy behaves as today (quickstart.md scenarios 16–17). Depends on US1 and US3; needs gate `EvictionRequestAPI` as well (research R15).

### Tests for User Story 7

- [X] T077 [P] [US7] Integration test in `test/integration/checkpoint/migration_test.go`: source Pod is deleted (with UID precondition) only after `Completed` and condition `SourceStopped` is set; a `Failed` migration never deletes the Pod; a recreated Pod with the same name is not deleted; a user with checkpoint create but no Pod delete gets the `403` from `contracts/rest-api.md`
- [X] T078 [P] [US7] Integration test in `test/integration/checkpoint/job_test.go`: opted-in Job's Pods carry the eviction responder; an `Eviction` produces a Job-owned `Migration` checkpoint and a replacement with `restoreFrom`; capture that fails or does not finish gives an ordinary replacement under the failure policy; replacement reporting `RestoreFailed` is replaced cold and the checkpoint deleted; a Job without `migrationPolicy`, or either gate off, behaves exactly as before; an opted-out Pod is never checkpointed

### Implementation for User Story 7

- [X] T079 [US7] Implement the migration stop in `pkg/controller/checkpoint/controller.go` with tests in `pkg/controller/checkpoint/controller_test.go`: for data-model.md `ContainerCheckpoint.spec.purpose` `Migration`, after `Completed` delete the source Pod with a precondition on data-model.md `ContainerCheckpoint.status.podUID` and set condition `SourceStopped` (research R11)
- [X] T080 [P] [US7] Add `--migrate` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` per `contracts/kubectl-checkpoint.md` (warning that the Pod will be deleted after upload; incompatible with `--forensic`) with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`
- [X] T081 [P] [US7] Add the `system:controller:job-controller` rules from `contracts/authorization.md` "Default roles", gated on both feature gates, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/controller-roles-featuregates.yaml`
- [X] T082 [US7] Implement the Job migration responder per research R15 in `pkg/controller/job/migration.go` with tests in `pkg/controller/job/migration_test.go`, called from `pkg/controller/job/job_controller.go`: when data-model.md `batch/v1.JobSpec.migrationPolicy.containerName` is set and both gates are on, add responder `job-migration.k8s.io/controller` to new Pods' `spec.evictionResponders`; when active responder for an `Eviction` of a Job Pod, skip opted-out Pods, otherwise create a Job-owned `Migration` checkpoint, heartbeat, and complete the responder on `Completed` or `Failed`
- [X] T083 [US7] Set data-model.md `v1.Container.restoreFrom.name` on the replacement Pod for the migrated index, and on `RestoreFailed` delete that Pod and the checkpoint and create a cold replacement under the normal failure policy, in `pkg/controller/job/migration.go` and `pkg/controller/job/job_controller.go` with tests in `pkg/controller/job/job_controller_test.go` (depends on T082)

**Checkpoint**: All user stories are functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability, display, gate-off behaviour and full validation (plan.md step 8)

- [X] T084 [P] Add the kubelet metrics from `contracts/observability.md` "Metrics" in `pkg/kubelet/metrics/metrics.go` and record them in `pkg/kubelet/containercheckpoint/capture.go` and `pkg/kubelet/containercheckpoint/restore.go` (closed `result` label set, no namespace or object names)
- [X] T085 [P] Add the controller metrics from `contracts/observability.md` "Metrics" in `pkg/controller/checkpoint/metrics/metrics.go` and record them in `pkg/controller/checkpoint/store.go`
- [X] T086 [P] Add `apiserver_container_checkpoint_downloads_total` per `contracts/observability.md` "Metrics" in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`
- [X] T087 [P] Add table columns and short name `ckpt` per `contracts/rest-api.md` "Resources" in `pkg/printers/internalversion/printers.go` with tests in `pkg/printers/internalversion/printers_test.go`
- [X] T088 [P] Add describers for the four kinds, showing data-model.md `ContainerCheckpoint.status.summary.security` so users can write a matching Pod, in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with tests in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`
- [X] T089 [P] Extend `test/integration/checkpoint/optout_test.go` with the identities and paths added after US2 (responder with `Forensic`, Job migration path) so SC-002 is asserted for every purpose and role
- [X] T090 [P] Integration test in `test/integration/checkpoint/quota_test.go`: `ResourceQuota` with `count/containercheckpoints.checkpoint.k8s.io` rejects the checkpoint over the limit (FR-007, research R18)
- [X] T091 [P] Integration test in `test/integration/checkpoint/gate_test.go` for FR-033 and SC-011: gate off means the group is not served, `restoreFrom` and `migrationPolicy` are dropped on create and preserved on update, bootstrap roles carry no checkpoint rules; turning the gate off after use leaves stored objects and registry artifacts untouched
- [X] T092 [P] Cluster e2e in `test/e2e/node/checkpoint.go`, tagged with the feature gate: capture and download as an `edit` user, opt-out, same-namespace restore, cross-namespace restore with and without a grant
- [X] T093 Run `make update` and `make verify`; fix boilerplate, import restrictions (no `k8s.io/kubernetes` in staging), vendor and generated-file drift
- [X] T094 Run every command under quickstart.md "Automated checks" and scenarios 1–20 and the timing checks on a CRIU-capable cluster; record results, and for any that cannot run (no runtime reporting `container_restore`) say so rather than marking them passed
  - Ran and passed (unit, via `go test`): `./pkg/apis/checkpoint/...`, `./pkg/registry/checkpoint/...`, `./pkg/checkpoint/...`, `./pkg/controller/checkpoint/...`, `./plugin/pkg/auth/authorizer/node`, `./plugin/pkg/admission/noderestriction`, `./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`, `./pkg/kubelet/containercheckpoint/...`, `./pkg/kubelet/kuberuntime`, `./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`
  - Ran and passed (integration, in-process API server + controller + registry fake): `./test/integration/checkpoint` (whole package), `./test/integration/etcd`
  - Ran: code generation rerun shows no drift; `hack/verify-{gofmt,import-boss,featuregates,api-groups,prerelease-lifecycle-tags,description,fieldname-docs,test-featuregates,publishing-bot,spelling,pkg-names,readonly-packages}.sh` and `hack/verify-golangci-lint.sh` pass; `hack/verify-boilerplate.sh` flags only Spec Kit's own `.specify/scripts/bash/*.sh`. The full `make verify` was not run end to end
  - NOT RUN (no CRIU-capable runtime reporting `container_restore`, no cluster): `make test-e2e-node FOCUS="ContainerCheckpointAPI"`, the cluster e2e in `test/e2e/node/checkpoint.go`, manual scenarios 1–20 and the timing checks. The e2e sources compile; none of these is claimed as passed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (it adds checks to the capture path US1 builds)
- **US3 (Phase 5)**: Depends on US1 (needs a `Completed` checkpoint, the credential resolver T040 and the kubelet manager T042)
- **US4 (Phase 6)**: Depends on US1 (extends store probing, controller and resolver)
- **US5 (Phase 7)**: Depends on US1
- **US6 (Phase 8)**: Depends on US4; uses `pkg/checkpoint/archive` from US3 (T056); its restore check needs US3
- **US7 (Phase 9)**: Depends on US1 and US3
- **Polish (Phase 10)**: Depends on the stories being delivered; T089 needs US5 and US7

```text
Setup → Foundational → US1 ─┬→ US2
                            ├→ US3 ─┬────────→ US7
                            ├→ US4 ─┴→ US6
                            └→ US5
```

### User Story Dependencies

- **US1 (P1)**: Independent after Foundational. MVP.
- **US2 (P1)**: Needs US1's capture path; testable on its own once that exists. Ship with US1.
- **US3 (P2)**: Needs US1 for a checkpoint to restore from. Independent of US2, US4, US5.
- **US4 (P2)**: Needs US1. Independent of US3 and US5; can run alongside them.
- **US5 (P3)**: Needs US1. Independent of US3 and US4.
- **US6 (P3)**: Needs US4 and T056 from US3.
- **US7 (P3)**: Needs US1 and US3.

### Within Each Phase

- Phase 2: T005 → T006 → T011, T012; T007 → T013; T008 → T014; all types → T015 → storage (T021–T026) → T029. T016 → T017 → T018, T019 can proceed alongside the types.
- Integration test tasks may be written first; they cannot pass until the phase's implementation is in.
- Tasks that name the same file run in ID order: `pkg/controller/checkpoint/controller.go` (T034, T048, T065, T079), `cleanup.go` (T036, T067, T076), `store.go` (T035, T064, T085), `policybased/storage.go` (T025, T070, T074), `capture.go` (T042, T047, T062, T084), `node_authorizer.go` (T038, T058), kubectl `checkpoint.go` (T044, T072, T080), bootstrap `policy.go` (T028, T071) and `controller_policy.go` (T033, T081).
- Squash fixes into the commit they fix; no fixup commits in a pushed series.

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T007, T008, T009, T010 alongside T005/T006; T013, T014; T016 alongside the type work; T021, T022, T023; T027, T028
- US1: T030–T032 (tests); T033, T038, T039, T044 alongside the controller chain T034 → T035 → T036 → T037 and the kubelet chain T042 → T043
- US3: T049, T050; T053, T054, T055, T056
- US5: T071, T072 alongside T069 → T070
- US7: T077, T078; T080, T081 alongside T079 and T082 → T083
- After US1: US3, US4 and US5 can be staffed in parallel, coordinating on the shared files listed above
- Polish: T084–T092

---

## Parallel Example: User Story 1

```bash
# Integration tests for User Story 1:
Task: "Integration test in test/integration/checkpoint/capture_test.go"
Task: "Integration test in test/integration/checkpoint/node_test.go"
Task: "Integration test in test/integration/checkpoint/download_test.go"

# Independent implementation tracks:
Task: "Add system:controller:checkpoint-controller in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go"
Task: "Extend the node authorizer in plugin/pkg/auth/authorizer/node/"
Task: "Limit node writes in plugin/pkg/admission/noderestriction/admission.go"
Task: "Implement kubectl checkpoint in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go"
```

## Parallel Example: User Story 3

```bash
Task: "Add RuntimeFeatures.ContainerRestore in pkg/kubelet/container/runtime.go"
Task: "Add the ContainerRestore declared feature in staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containerrestore/"
Task: "Implement grant evaluation in pkg/checkpoint/grant/grant.go"
Task: "Implement archive validation in pkg/checkpoint/archive/"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: US1
4. Phase 4: US2 — small, and the spec treats capture without the opt-out as unshippable in regulated clusters
5. **Stop and validate**: quickstart.md scenarios 1–5, `make test-integration WHAT=./test/integration/checkpoint`

US1 alone is the smallest demonstrable increment; US1 + US2 is the smallest one worth merging.

### Incremental Delivery

1. Setup + Foundational → API served, nothing acts on it
2. US1 + US2 → capture and download (MVP)
3. US3 → restore; US4 → team registries (either order, or in parallel)
4. US5 → forensics
5. US6 → import (after US4)
6. US7 → Job migration (after US3)
7. Polish → metrics, printers, e2e, full verification

Each step maps to one row of plan.md "Delivery order" and can land as its own commit series.

### Parallel Team Strategy

After Foundational, one developer takes US1 → US2. Once US1 is in: developer A on US3 (kubelet, CRI), developer B on US4 then US6 (controller, stores), developer C on US5 (authorization, kubectl). US7 follows US3.

---

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks
- Open points in research.md (R5, R10, R12, R14, R16) are unresolved by design; tasks implement the recorded decision and do not reopen them
- Until US5 lands, a `Forensic` checkpoint (creatable only by cluster-admin at that point) has no hold enforcement; do not enable the gate outside test clusters on a partial series
- Without a runtime reporting `container_restore`, US3 can be verified only through unit and integration tests plus the `RestoreFailed` paths; T050 and the restore rows of T094 will skip, and that must be reported as skipped
- PR descriptions must disclose AI use; commit messages carry no `@mentions`, `fixes #…` or `Co-authored-by:` lines (`AGENTS.md`)
