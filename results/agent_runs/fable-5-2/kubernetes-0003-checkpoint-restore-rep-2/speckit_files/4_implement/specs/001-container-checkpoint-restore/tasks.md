---

description: "Task list for the Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md (Testing, research R16) and quickstart.md §1 name the test suites that prove the security rules, and `AGENTS.md` asks for relevant tests with each change. Test tasks cover behaviour that carries weight (access rules, egress, holds, restore outcomes); no coverage-only tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- All paths are relative to the repository root (the Kubernetes monorepo); layout is the one in plan.md "Source Code".
- Versioned API types live under `staging/src/k8s.io/api/`; nothing under `staging/` may import `k8s.io/kubernetes`.
- `zz_generated.*`, `generated.pb.go`, `api.pb.go`, OpenAPI specs, generated clients, `go.mod` and RBAC/API fixture files are produced by `make update` (or the fixture's own update flow), never edited by hand. Tasks that say "regenerate" mean exactly that.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Field rules are defined once, in [data-model.md](./data-model.md). Tasks cite them as data-model.md `Entity.field` and do not repeat them.
- Abbreviations: KCM = kube-controller-manager; R*n* = decision *n* in [research.md](./research.md).

## Decisions taken while generating tasks

Nobody was available to ask. These are the choices that are not dictated by the design documents.

1. **Access rules are foundational.** plan.md requires slice 2 (roles, admission plugin, node authorizer, NodeRestriction) to land before anything moves archive bytes, so it sits in Phase 2 instead of being spread over US2/US5. Only the *additive* restore edges and grant handling of the node authorizer wait for US2; until then a node simply cannot read a restore source.
2. **Store probing is split.** US1 needs a `Ready` default store, so the prober and its `ClusterCheckpointStore` path land in US1; US4 adds `CheckpointStore`, the egress-checked transport and the tenant-store paths in kubelet and kube-apiserver. Until US4, kubelet and kube-apiserver refuse `CheckpointStore`-backed transfers outright (fail closed) rather than dial a tenant endpoint unchecked.
3. **Component configuration types move earlier than plan slice 9.** KCM and kubelet config sections are created in Phase 2 because controller wiring and the generators need them; Phase 10 keeps metrics, flag validation and documentation strings.
4. **TTL expiry and the archive-cleanup finalizer stay in the US5 phase**, as in plan slice 6. Consequence: an MVP that stops after US1 leaves archives in the registry when a checkpoint is deleted. Pull T078 – T079 forward if the MVP is deployed anywhere that matters.
5. **Imported checkpoints and the `archive` handler.** R10 recomputes the repository from store + namespace + name, which cannot locate an imported artifact. T083 resolves it by using the repository the controller wrote to `status.archive.repository` (node-immutable, written only after the confinement check). Flagged for owner review.
6. **US3 is ordered after US1** although both must ship together (spec US3 "Why this priority"): the opt-out is a check inside the capture path US1 creates. Do not release US1 without Phase 5.

## Decisions taken while implementing

Nobody was available to ask. These deviate from, or add to, the design documents and need owner review.

1. **Gate and API lifecycle say 1.38, not 1.39.** The binary in this tree is 1.38; a gate introduced in a later version is pre-alpha there and cannot be switched on, so nothing could be tested. Bump both when the tree moves.
2. **`status.storeRef` added to ContainerCheckpoint** (not in data-model.md). The controller records the store it resolved; nodes cannot change it. Kubelet, node authorizer, `archive` handler and cleanup read it instead of re-resolving `spec.storeRef` / the default store, which could have changed since assignment.
3. **`Ready=False` reason `Assigned`** added: set at assignment, its `lastTransitionTime` starts the capture deadline.
4. **Validation for `checkpoint.k8s.io` is hand-written** (`+k8s:validation-gen=false`), as for other alpha groups with cross-field rules.
5. **`credentialsSecretRef` is optional** on both store kinds, for registries that accept anonymous pushes.
6. **Kubelet `containerCheckpoint` configuration** is defaulted only with the gate on and rejected when set with the gate off; empty sizes are valid with the gate on (the kubelet applies the same defaults).
7. **Pod validation accepts the eviction responder name `checkpoint.k8s.io/migrator`** regardless of the gate, so that Pods stay valid when the gate is turned off again. Its priority is 1000.
8. **A node may `get` a checkpoint assigned to it only while the capture is not terminal** (R7 read strictly). Afterwards it needs a restore edge. Without this, a Pod pinned to the capturing node could restore another namespace's checkpoint without a grant. The node graph takes store and Secret access from `status.storeRef` only.
9. **An import may not point into the repository of a captured checkpoint.** The default store keeps captures and imports of a namespace under the same prefix; without the rule an import could re-publish a Forensic archive past the `download` and "never a restore source" checks. Enforced by the controller (`ImportReferenceInvalid`) and again by the `archive` handler. It over-refuses when an unrelated capture of the same name lives in another store.
10. **Migration lineage annotation `checkpoint.k8s.io/restored-from`** added. The migrator stamps it on a checkpoint taken from a restored Pod; the Job controller never restores from a checkpoint another one names there, so a failed restore cannot fall back to older state. If the successor object is gone (TTL, delete) its predecessor becomes eligible again.
11. **Gate on, API group not served.** KCM checks discovery and leaves the controller, responder and Job-controller informer off; kube-apiserver keys the node-authorizer informers on the resource config and the admission plugin starts its informer on first use. `--feature-gates=AllAlpha=true` without `--runtime-config=checkpoint.k8s.io/v1alpha1=true` therefore starts cleanly and the feature stays off.
12. **Restore failures use the container back-off** in the kubelet while keeping their own waiting reason (`RestoreFailed`, `CheckpointNotReady`, `CheckpointNotPermitted`); restore downloads are limited to two at a time and need free space for the archive first.
13. **Archive cleanup also deletes the placeholder config blob**; the repository belongs to one checkpoint.
14. **Observed differences from the documents, left as they are:** a held forensic checkpoint shows on a terminating namespace as `NamespaceDeletionContentFailure` (R8 says `NamespaceContentRemaining`); clearing `retainUntil` on a Forensic checkpoint is refused by validation (422) before admission (contracts/api.md says 403).
15. **Not changed after review, by choice:** two default ClusterCheckpointStores created concurrently can both be admitted; download slots are first come, first served; deadlines and TTL trust node-written timestamps; a transient registry error fails a restore for Pods that do not restart.
16. **Not executed here:** the e2e and e2e_node tests (T-numbers in Phases 3, 4 and 9) compile but need a cluster and a CRIU-capable runtime.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and empty API group scaffolding that every later task builds on

- [X] T001 Add feature gate `ContainerCheckpointAPI` (alpha, v1.39, default off) with a dependency on `ContainerCheckpoint` in `pkg/features/kube_features.go`, and its entry in `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (contracts/operations.md "Enablement")
- [X] T002 Scaffold the versioned group `checkpoint.k8s.io/v1alpha1` in `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go}`, following `staging/src/k8s.io/api/lifecycle/v1alpha1/`
- [X] T003 Scaffold the internal group in `pkg/apis/checkpoint/{doc.go,register.go}`, `pkg/apis/checkpoint/install/install.go` and `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go}`, following `pkg/apis/lifecycle/`
- [X] T004 Register the new group with the build and generator plumbing: group list in `hack/lib/init.sh`, import alias in `hack/.import-aliases`, round-trip registration in `staging/src/k8s.io/api/roundtrip_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, shared registry/egress libraries, access rules and component wiring (plan slices 0 – 2)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and validation (plan slice 0)

- [X] T005 Define `ContainerCheckpoint` and `ContainerCheckpointList` in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` with the fields data-model.md defines: `ContainerCheckpoint.spec.source.podContainer.podName`, `ContainerCheckpoint.spec.source.podContainer.containerName`, `ContainerCheckpoint.spec.source.import.reference`, `ContainerCheckpoint.spec.storeRef.kind`, `ContainerCheckpoint.spec.storeRef.name`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.expiration.policy`, `ContainerCheckpoint.spec.expiration.ttlSeconds`, `ContainerCheckpoint.spec.retainUntil`, `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.archive.repository`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.completionTime`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, `ContainerCheckpoint.status.conditions[]`; also the phase, purpose, condition-type, failure-reason (data-model.md "State transitions") and finalizer (data-model.md "Lifecycle") constants
- [X] T006 Define `CheckpointStore`, `ClusterCheckpointStore`, `CheckpointRestoreGrant` and their lists in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` per data-model.md: `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore.spec.default`, `CheckpointStore.status.conditions[Ready]` (with its reason constants), `CheckpointStore.status.lastProbeTime`, `CheckpointRestoreGrant.spec.to[].namespace`, `CheckpointRestoreGrant.spec.checkpointNames[]`
- [X] T007 Mirror T005 – T006 as internal types in `pkg/apis/checkpoint/types.go` and add defaulting in `pkg/apis/checkpoint/v1alpha1/defaults.go` for the defaults data-model.md gives `ContainerCheckpoint.spec.purpose` and `ContainerCheckpoint.spec.expiration.policy` (`retainUntil` is defaulted by admission in T027, not here)
- [X] T008 [P] Add data-model.md `Container.restoreFrom` to `Container` in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`, keeping `EphemeralContainerCommon` field parity; add constants for the data-model.md "core/v1 additions" rows Pod annotation `checkpoint.k8s.io/policy`, Container waiting reasons and Pod status reasons
- [X] T009 [P] Add data-model.md `JobSpec.checkpointOnEviction` to `staging/src/k8s.io/api/batch/v1/types.go` and `pkg/apis/batch/types.go`
- [X] T010 Run `make update` to regenerate deepcopy, conversion, defaults, protobuf, OpenAPI, apply configurations and the client-go clientset/informers/listers for T005 – T009, and regenerate the API round-trip fixtures under `staging/src/k8s.io/api/testdata/HEAD/`
- [X] T011 Implement validation for all four kinds, create and update, in `pkg/apis/checkpoint/validation/validation.go` with table tests in `pkg/apis/checkpoint/validation/validation_test.go`: every data-model.md rule for the fields listed in T005 and T006 that is decidable from the object alone, the spec immutability rule and the `Forensic` rules stated under the data-model.md `ContainerCheckpoint` spec table, and the 422 rows of contracts/api.md "Create / update / delete rules". Rules needing another object (store lookup, single default store, permissions) belong to T027 and the controller
- [X] T012 [P] Validate data-model.md `Container.restoreFrom` and Pod annotation `checkpoint.k8s.io/policy` in `pkg/apis/core/validation/validation.go` (tests in `pkg/apis/core/validation/validation_test.go`), gate-aware, per the rule table in contracts/pod-restore.md "core/v1"
- [X] T013 [P] Validate data-model.md `JobSpec.checkpointOnEviction` in `pkg/apis/batch/validation/validation.go` with tests in `pkg/apis/batch/validation/validation_test.go`
- [X] T014 [P] Drop `restoreFrom` on create when the gate is off and preserve it on update when already set, in `pkg/api/pod/util.go` (tests in `pkg/api/pod/util_test.go`)
- [X] T015 [P] Same drop-disabled treatment for `checkpointOnEviction` in `pkg/api/job/util.go` (tests in `pkg/api/job/util_test.go`); it is in force only with both `ContainerCheckpointAPI` and `EvictionRequestAPI`

### kube-apiserver storage (plan slice 0)

- [X] T016 Implement strategy and REST storage for `containercheckpoints` with the `status` subresource, short name `cckpt` and the selectable fields of contracts/api.md, in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` (strategy tests beside them). The `archive` subresource is T044
- [X] T017 [P] Implement strategy and storage with `status` for `checkpointstores` in `pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}` and for `clustercheckpointstores` in `pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}`
- [X] T018 [P] Implement strategy and storage for `checkpointrestoregrants` in `pkg/registry/checkpoint/checkpointrestoregrant/{strategy.go,storage/storage.go}`
- [X] T019 Add the group's storage provider in `pkg/registry/checkpoint/rest/storage_checkpoint.go` (served only with the gate on) and register it in `pkg/controlplane/instance.go`, `pkg/kubeapiserver/default_storage_factory_builder.go` and `cmd/kube-apiserver/app/aggregator.go`; add etcd storage fixtures for the four kinds to `test/integration/etcd/data.go`
- [X] T020 [P] Add table printers for the four kinds in `pkg/printers/internalversion/printers.go` with the columns in contracts/api.md

### Shared libraries (plan slice 1)

- [X] T021 [P] Implement `pkg/checkpoint/artifact/artifact.go`: media types and manifest shape, repository layout per store kind, UID tag, summary annotation keys, and the segment-wise import reference confinement check, all per contracts/store-and-artifact.md "Artifact" and "Import acceptance" and data-model.md `ContainerCheckpoint.spec.source.import.reference`; unit tests in `pkg/checkpoint/artifact/artifact_test.go`
- [X] T022 [P] Implement the destination policy and checked transport in `pkg/checkpoint/egress/{policy.go,transport.go}` per research R5 and contracts/store-and-artifact.md "Rules for all tenant-store requests": connect-time IP check via `net.Dialer.Control`, typed refusal error, redirect rules, credential scoping, operator denied/allowed CIDRs, pluggable source of cluster ranges
- [X] T023 [P] Implement failure-message formatting and redaction in `pkg/checkpoint/egress/redact.go` per the "Failure message format" of contracts/store-and-artifact.md (URL stripping, 1 KiB cap, credential/token redaction, escaping), with unit tests in `pkg/checkpoint/egress/redact_test.go`
- [X] T024 Implement the minimal OCI distribution client in `pkg/checkpoint/registry/client.go` (operations listed in research R4; Bearer token exchange; docker-config credential lookup for an endpoint; streaming chunked upload and blob GET with no whole-archive buffering), taking its `http.RoundTripper` from the caller so tenant stores use T022's transport
- [X] T025 Unit-test T022 and T024 against `httptest` TLS servers in `pkg/checkpoint/egress/transport_test.go` and `pkg/checkpoint/registry/client_test.go`: loopback / link-local / cluster-range targets reached directly, by redirect, by token realm and by a rebinding resolver are refused with zero requests received by the target; `Authorization` never crosses hosts; `http` downgrade refused; hop cap

### Access (plan slice 2)

- [X] T026 Add the default-role rules, the `checkpoint-responder` ClusterRole, `system:controller:container-checkpoint-controller` and the `system:controller:job-controller` addition, all gate-conditional, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` exactly as tabulated in contracts/access.md "Default roles"; regenerate the fixtures under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`
- [X] T027 Implement the `ContainerCheckpoint` admission plugin in `plugin/pkg/admission/containercheckpoint/admission.go` (tests in `admission_test.go`; plugin config `defaultForensicRetention` in `plugin/pkg/admission/containercheckpoint/config.go`) and register it default-on in `pkg/kubeapiserver/options/plugins.go`; inert with the gate off. It performs the virtual permission checks of contracts/access.md, defaults data-model.md `ContainerCheckpoint.spec.retainUntil`, refuses `DELETE`/`deletecollection` of a held forensic checkpoint, and rejects a second data-model.md `ClusterCheckpointStore.spec.default`
- [X] T028 Extend the node authorizer for captures in `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}` (tests in `graph_test.go`, `node_authorizer_test.go`): rows of contracts/access.md "Node authorizer" that depend on data-model.md `ContainerCheckpoint.status.nodeName` — selector-scoped list/watch, `get`, status `update`/`patch`, and the store + credentials-Secret edges for a non-terminal assigned capture, removed at a terminal phase. Restore edges are T056
- [X] T029 Extend NodeRestriction in `plugin/pkg/admission/noderestriction/admission.go` (tests in `admission_test.go`) with the node status-update rules of contracts/access.md "NodeRestriction admission": the node-immutable fields marked in data-model.md `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.archive.repository`, and the phase moves allowed for data-model.md `ContainerCheckpoint.status.phase`

### Component wiring

- [X] T030 Add `ContainerCheckpointControllerConfiguration` (settings in the kube-controller-manager column of contracts/operations.md "Configuration") in `pkg/controller/containercheckpoint/config/types.go` with `v1alpha1` defaults/conversion beside it, the versioned type in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, the embedding in `pkg/controller/apis/config/types.go`, and flags in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go` wired into `cmd/kube-controller-manager/app/options/options.go`; follow `pkg/controller/evictionrequest/config`; regenerate with `make update`
- [X] T031 Create the `container-checkpoint-controller` skeleton (informers for the four kinds, Pods, Nodes, Secrets; work queues; event recorder; no behaviour yet) in `pkg/controller/containercheckpoint/controller.go`, name it in `cmd/kube-controller-manager/names/controller_names.go`, and start it only with the gate on from `cmd/kube-controller-manager/app/checkpoint.go` registered in `cmd/kube-controller-manager/app/controllermanager.go`
- [X] T032 [P] Add `KubeletConfiguration.containerCheckpoint` (`enabled`, `maxArchiveSize`, `cacheSize`, `tenantStoreEgress.{clusterCIDRs,deniedCIDRs,allowedCIDRs}`; defaults in contracts/operations.md) to `pkg/kubelet/apis/config/types.go` and `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, with defaults in `pkg/kubelet/apis/config/v1beta1/defaults.go` and validation in `pkg/kubelet/apis/config/validation/validation.go`; regenerate with `make update`
- [X] T033 Build the integration harness in `test/integration/checkpoint/{main_test.go,framework_test.go}`: real kube-apiserver with the gate, runtime-config, Node authorizer and NodeRestriction on; the controller; an in-process TLS OCI registry that records every request; helpers for a `system:node:<N>` client and for per-role users
- [X] T034 Integration test for gate-off behaviour (SC-013) in `test/integration/checkpoint/gate_test.go`: group absent from discovery, `restoreFrom` and `checkpointOnEviction` dropped on create, bootstrap roles carry no checkpoint rules

**Checkpoint**: Types are served, access rules are in force, libraries are tested, the controller starts and does nothing. User stories can begin.

---

## Phase 3: User Story 1 - Capture a running container and download it without node access (Priority: P1) 🎯 MVP

**Goal**: A namespace `edit` user creates a `ContainerCheckpoint`, it reaches `Completed` in the cluster default store, and they download a digest-verified archive — no node access.

**Independent Test**: With a default `ClusterCheckpointStore` configured, a user holding only `edit` creates a checkpoint of a running container, sees `Completed` with reference, digest and size, and `kubectl checkpoint download` produces a file whose digest matches (quickstart.md "US1").

### Tests for User Story 1

- [X] T035 [P] [US1] Integration test of the RBAC matrix for `view` / `edit` / `admin` / outsider on checkpoints, stores and `containercheckpoints/archive` (spec US1.5, US1.6) in `test/integration/checkpoint/rbac_test.go`
- [X] T036 [P] [US1] Integration test of the capture lifecycle with the fake node client in `test/integration/checkpoint/capture_test.go`: assignment, second capture of the same container waits in `Pending` (US1.4), failure reasons for Pod/container/store problems (US1.3, edge cases "No default store / store not Ready"), node cannot update a checkpoint not assigned to it
- [X] T037 [P] [US1] Integration test of the `archive` subresource in `test/integration/checkpoint/archive_test.go`: 200 with headers, 409 before `Completed`, a node-written bogus `archive.reference` does not change what is served (FR-036), download N+1 gets 429 while unrelated requests stay fast (FR-038)

### Implementation for User Story 1

- [X] T038 [US1] Implement store probing in `pkg/controller/containercheckpoint/probe.go` (tests in `probe_test.go`) for `ClusterCheckpointStore`: the three-step probe, triggers, 10 s budget and result table of contracts/store-and-artifact.md "Store probe", writing data-model.md `CheckpointStore.status.conditions[Ready]` and `CheckpointStore.status.lastProbeTime`, with messages built by T023. `CheckpointStore` objects are left unprobed until T071
- [X] T039 [US1] Implement capture scheduling in `pkg/controller/containercheckpoint/capture.go` (tests in `capture_test.go`): resolve data-model.md `ContainerCheckpoint.spec.storeRef.kind` / `ContainerCheckpoint.spec.storeRef.name` (unset → default store), check Pod, container and store, hold further captures of the same container in `Pending` (FR-006), then assign by writing data-model.md `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID` and `ContainerCheckpoint.status.archive.repository` (computed with T021); failures set the matching reason from data-model.md "State transitions" on `ContainerCheckpoint.status.conditions[]`
- [X] T040 [US1] Implement capture supervision in `pkg/controller/containercheckpoint/supervise.go` (tests in `supervise_test.go`) per research R13: fail assigned captures on `PodGone`, `NodeLost` and `DeadlineExceeded`, and remove a UID-tagged partial upload from the registry
- [X] T041 [US1] Implement the kubelet capture manager in `pkg/kubelet/containercheckpoint/{manager.go,capture.go}` (tests in `capture_test.go` with the fake runtime): field-selector-scoped informer, steps 1 and 4 – 8 of contracts/pod-restore.md "Kubelet: capture", one capture per container, the data-model.md "Non-API state" rules for the Capture scratch file including the start-up sweep, status writes for data-model.md `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.completionTime`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, and events `Captured`, `Uploaded`, `CaptureFailed`. A checkpoint whose store is a `CheckpointStore` fails `TenantStoreEgressNotConfigured` unconditionally until T073
- [X] T042 [US1] Implement the uploader in `pkg/kubelet/containercheckpoint/upload.go` (tests in `upload_test.go`): stream the scratch file as the single-layer artifact of contracts/store-and-artifact.md into `status.archive.repository`, tag with the checkpoint UID, verify, and report data-model.md `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`; default-store credentials come from the Secret the node authorizer exposes for the assigned capture
- [X] T043 [US1] Wire the capture manager into `pkg/kubelet/kubelet.go` (started only when the gate is on and `containerCheckpoint.enabled` is true), reusing `Kubelet.CheckpointContainer` for the CRI call and leaving the legacy `/checkpoint` endpoint and its authorisation untouched (FR-041)
- [X] T044 [US1] Implement the `archive` streaming subresource in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` and register it in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` per contracts/api.md "`archive` subresource" and research R10: response table, repository recomputed from store + namespace + name, blob fetched by `status.archive.digest`, `download` check on `checkpointpurposes/forensic` for forensic checkpoints, per-server semaphore, idle timeout, fixed copy buffer. Namespace-store checkpoints return 503 until T074
- [X] T045 [US1] Add `--checkpoint-archive-max-concurrent-downloads` and `--checkpoint-archive-max-size` to `cmd/kube-apiserver/app/options/options.go`, pass them to the storage provider in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, and classify `containercheckpoints/archive` as long-running in `pkg/controlplane/apiserver/config.go`
- [X] T046 [P] [US1] Add the `GetArchive` expansion in `staging/src/k8s.io/client-go/kubernetes/typed/checkpoint/v1alpha1/containercheckpoint_expansion.go`, mirroring `Pods(ns).GetLogs`
- [X] T047 [US1] Implement `kubectl checkpoint POD -c CONTAINER` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` (tests in `checkpoint_test.go`) and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`: flags `--name`, `--ttl`, `--no-expire`, `--wait`, `--timeout`, `-o`, exit codes and output per contracts/kubectl.md "Create"; `--ttl` / `--no-expire` set data-model.md `ContainerCheckpoint.spec.expiration.policy` and `ContainerCheckpoint.spec.expiration.ttlSeconds`. `--store`, `--forensic`, `--retain`, `--migrate` are T075, T080, T089
- [X] T048 [US1] Implement `kubectl checkpoint download NAME -o FILE` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` (tests in `download_test.go`) per contracts/kubectl.md "Download": `.partial` file, digest and size verification, no unverified `FILE`, `--force`, 429 retry
- [X] T049 [P] [US1] Add a `ContainerCheckpoint` describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` per contracts/kubectl.md "Display"
- [X] T050 [US1] Extend `test/e2e_node/checkpoint_container.go` with an API-driven capture: phases in order, container still running afterwards, no file left under the kubelet's `checkpoints/api` directory

**Checkpoint**: US1 works against the default store. Do not ship it without Phase 5 (opt-out).

---

## Phase 4: User Story 2 - Restore a checkpoint into new Pods (warm start) (Priority: P2)

**Goal**: A container with `restoreFrom` starts from the archive with exactly the settings its own Pod spec declares; cross-namespace only with a grant; never a silent cold start.

**Independent Test**: Capture a container, create a Deployment whose template restores from it, and confirm each replica resumes captured state — same namespace, and from a second namespace only after a `CheckpointRestoreGrant` (quickstart.md "US2" including its negative checks).

### Tests for User Story 2

- [X] T051 [P] [US2] Integration test in `test/integration/checkpoint/grant_test.go` (spec US2.3, US2.4, SC-009): the node identity gets 403 on checkpoint, store and credentials Secret without a grant, 200 with one, 403 again after the grant is removed; same-namespace needs no grant; a forensic checkpoint is never readable as a restore source; the Pod creator's identity changes nothing
- [X] T052 [P] [US2] Kubelet unit tests in `pkg/kubelet/containercheckpoint/restore_test.go` and `pkg/kubelet/kuberuntime/kuberuntime_container_test.go` with the fake runtime, one case per failure row of contracts/pod-restore.md "Kubelet: restore", each asserting that `StartContainer` is never called without a restore config (FR-026) and that the check runs again with a cached archive

### Implementation for User Story 2

- [X] T053 [US2] Add `ContainerRestoreConfig`, `ContainerConfig.restore` and `RuntimeFeatures.container_restore` to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` with the runtime obligations of contracts/pod-restore.md "CRI additions" as comments, and regenerate with `make update`
- [X] T054 [US2] Carry the new CRI field through `staging/src/k8s.io/cri-client/`, the fake runtime in `staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go` (able to return `FAILED_PRECONDITION` and to report altered mounts/user) and `test/e2e_node/criproxy/`
- [X] T055 [P] [US2] Add node declared feature `ContainerCheckpointAPI` in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpointapi/feature.go` (tests beside it) and register it in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/registry.go`: required by any Pod with `restoreFrom`, declared per research R9
- [X] T056 [US2] Add restore edges to the node authorizer in `plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}` (tests in `graph_test.go`, `graph_populator_test.go`): the "Cross-namespace restore" rule of contracts/access.md evaluated from Pods bound to the node, data-model.md `Container.restoreFrom`, `CheckpointRestoreGrant.spec.to[].namespace` and `CheckpointRestoreGrant.spec.checkpointNames[]`; edges extend to the store and its Secret and are re-evaluated on grant, Pod and checkpoint changes
- [X] T057 [US2] Reject mirror Pods that set `restoreFrom` in `plugin/pkg/admission/noderestriction/admission.go` (test in `admission_test.go`)
- [X] T058 [P] [US2] Implement the restore cache in `pkg/kubelet/containercheckpoint/cache.go` (tests in `cache_test.go`) per the data-model.md "Non-API state" row Restore cache: single-flight fetch per digest so 40 replicas cause one download per node (SC-004)
- [X] T059 [US2] Implement the restore resolver in `pkg/kubelet/containercheckpoint/restore.go`: steps 1 – 4 of contracts/pod-restore.md "Kubelet: restore" — live `GET` on every attempt, the 403 / 404 / phase / forensic mapping, fetch through T058 with digest and size verification against data-model.md `ContainerCheckpoint.status.archive.digest` and `ContainerCheckpoint.status.archive.sizeBytes`
- [X] T060 [US2] Add the restore path to `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go`: steps 5 – 8 of contracts/pod-restore.md "Kubelet: restore" — unchanged `generateContainerConfig`, `restore` set, `FAILED_PRECONDITION` → `RestoreSettingsDiffer`, post-create mounts/user check, events `Restored` / `RestoreFailed` / `CheckpointNotReady` / `CheckpointNotPermitted`, and the data-model.md Container waiting reasons; a kubelet with the gate off that sees `restoreFrom` fails the container instead of starting it
- [X] T061 [US2] Fail the Pod with the data-model.md Pod status reason `RestoreFailed` when restore fails and `restartPolicy` is not `Always`, in `pkg/kubelet/kubelet_pods.go` (test in `kubelet_pods_test.go`), per research R9
- [X] T062 [P] [US2] Show `Restore From` per container in `kubectl describe pod` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`
- [X] T063 [US2] Node e2e for restore in `test/e2e_node/checkpoint_container.go` using `criproxy`: restored container, settings-differ failure, runtime without `container_restore`; real-runtime cases skip unless the feature is advertised

**Checkpoint**: Same-namespace and granted cross-namespace restore work; every failure path ends in `Waiting` or `RestoreFailed`, never the image entrypoint.

---

## Phase 5: User Story 3 - Opt a workload out of checkpointing (Priority: P2)

**Goal**: A Pod annotated `checkpoint.k8s.io/policy: Never` is never captured, for any purpose or requester, and nothing is written anywhere.

**Independent Test**: Annotate a Pod, request `Diagnostic`, `Migration` and `Forensic` checkpoints as each persona; each ends `Failed/PolicyNever`, the container keeps running, no scratch file and no repository exist (quickstart.md "US3").

### Tests for User Story 3

- [X] T064 [P] [US3] Integration test in `test/integration/checkpoint/optout_test.go` (SC-006): every purpose as `edit`, responder and the controller identity ends `PolicyNever`; the registry recorded zero requests for those checkpoints; an annotation added after completion leaves the existing checkpoint in place

### Implementation for User Story 3

- [X] T065 [US3] Enforce the opt-out on the node in `pkg/kubelet/kubelet.go` (`CheckpointContainer`) and step 2 of `pkg/kubelet/containercheckpoint/capture.go` per research R12: read data-model.md Pod annotation `checkpoint.k8s.io/policy` from the kubelet's own Pod immediately before the runtime call, for every purpose, creating nothing on disk; unit test in `pkg/kubelet/containercheckpoint/capture_test.go`
- [X] T066 [US3] With the gate on, return 403 from the legacy endpoint for opted-out Pods in `pkg/kubelet/server/server.go` (test in `pkg/kubelet/server/server_test.go`); with the gate off the endpoint is byte-for-byte as before
- [X] T067 [US3] Add the controller fast path in `pkg/controller/containercheckpoint/capture.go`: an opted-out Pod fails `PolicyNever` before assignment (test in `capture_test.go`); T065 stays the authoritative check

**Checkpoint**: US1 + US3 are releasable together.

---

## Phase 6: User Story 4 - Bring your own registry and see why it does not work (Priority: P3)

**Goal**: A namespace admin defines a `CheckpointStore`; it reports `Ready` or a diagnosable reason within 70 s; captures, restores and downloads use it with its own credentials; no request reaches a disallowed destination.

**Independent Test**: Create a store with bad credentials → `Ready=False/AuthFailed` with URL, status and registry text; fix the registry → `Ready=True` with no object change; capture into it; a store pointing at `169.254.169.254` → `EndpointNotAllowed` with no body (quickstart.md "US4").

### Tests for User Story 4

- [X] T068 [P] [US4] Integration test in `test/integration/checkpoint/store_test.go`: `Ready=True` for a good store (US4.1); `AuthFailed` message has URL, status and ≤ 1 KiB excerpt with the credential redacted (US4.2); recovery without touching the object (US4.3); `edit` cannot write a `CheckpointStore`, nobody but cluster-admin can write a `ClusterCheckpointStore` (US4.6, FR-043)
- [X] T069 [P] [US4] Integration test in `test/integration/checkpoint/egress_test.go` (US4.5, SC-010): a store pointing at loopback, link-local and the service range — directly, by redirect, by token realm, by rebinding resolver — yields `EndpointNotAllowed`, the target records zero requests and none of its bytes appear in status or events; the same holds for the `archive` download path

### Implementation for User Story 4

- [X] T070 [US4] Implement cluster-range discovery for the egress policy in `pkg/checkpoint/egress/discovery.go` (tests in `discovery_test.go`): the sources research R5 lists for KCM and kube-apiserver, kept current from informers
- [X] T071 [US4] Extend `pkg/controller/containercheckpoint/probe.go` to `CheckpointStore`: all traffic through T022's transport with T070's ranges, the `EndpointNotAllowed` and `CredentialsInvalid` rows of contracts/store-and-artifact.md "Store probe", re-probe on Secret change, credentials from data-model.md `CheckpointStore.spec.credentialsSecretRef.name`, trust from `CheckpointStore.spec.caBundle`; add `--container-checkpoint-tenant-store-denied-cidrs` / `-allowed-cidrs` to `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go`
- [X] T072 [US4] Route the controller's other tenant-store requests (partial-upload removal in `pkg/controller/containercheckpoint/supervise.go`) through the egress-checked client, mapping refusals to `EndpointNotAllowed`
- [X] T073 [US4] Enable tenant stores in the kubelet in `pkg/kubelet/containercheckpoint/{capture.go,upload.go,restore.go}`: build the egress policy from `KubeletConfiguration.containerCheckpoint.tenantStoreEgress` plus the node's own addresses and Pod CIDRs, replace T041's unconditional refusal with step 3 of contracts/pod-restore.md "Kubelet: capture" (refuse only when `clusterCIDRs` is empty), use the store's Secret for push and pull (FR-014); tests in `capture_test.go`, `restore_test.go`
- [X] T074 [US4] Enable namespace-store downloads in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` through the egress-checked client with T070's ranges, replacing T044's 503; add `--checkpoint-tenant-store-denied-cidrs` / `-allowed-cidrs` to `cmd/kube-apiserver/app/options/options.go`; refusals return 502/503 with the reason and no upstream body
- [X] T075 [P] [US4] Add `--store` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` per contracts/kubectl.md

**Checkpoint**: Team-owned stores work end to end for capture, restore and download.

---

## Phase 7: User Story 5 - Forensic capture with a retention hold (Priority: P3)

**Goal**: A `checkpoint-responder` captures any container into the default store with a hold nobody in the namespace can weaken; non-forensic checkpoints expire and their archives are removed (plan slice 6).

**Independent Test**: As a user bound only to `checkpoint-responder`, capture a container in a namespace the user has no other access to; delete, shorten and clear attempts by `edit`, `admin` and the responder are refused before `retainUntil`; deletion works afterwards and removes the archive (quickstart.md "US5").

### Tests for User Story 5

- [X] T076 [P] [US5] Integration test in `test/integration/checkpoint/forensic_test.go` (US5.1 – US5.7, SC-007): only a responder or cluster-admin can create `Forensic`; delete / shorten / clear by `edit`, `admin` and responder refused before `retainUntil`, including `deletecollection` and namespace deletion (namespace stays `Terminating`, research R8); extend by responder accepted; delete accepted afterwards; archive download refused to `edit`, allowed to responder with matching digest; responder cannot create `Migration`
- [X] T077 [P] [US5] Integration test in `test/integration/checkpoint/retention_test.go` (SC-011, FR-033, FR-034): a TTL-expired or deleted captured checkpoint leaves no manifest or blob in the registry; `expiration.policy: Never` and forensic checkpoints are not auto-deleted; store deleted first → finalizer released with `ArchiveOrphaned`

### Implementation for User Story 5

- [X] T078 [US5] Implement archive cleanup in `pkg/controller/containercheckpoint/cleanup.go` (tests in `cleanup_test.go`) per contracts/store-and-artifact.md "Deletion" and the data-model.md `ContainerCheckpoint` "Lifecycle" finalizer rule; add the finalizer at assignment in `pkg/controller/containercheckpoint/capture.go`; events `ArchiveDeleted`, `ArchiveOrphaned`
- [X] T079 [US5] Implement TTL expiry in `pkg/controller/containercheckpoint/expiry.go` (tests in `expiry_test.go`) per research R14, driven by data-model.md `ContainerCheckpoint.spec.expiration.policy`, `ContainerCheckpoint.spec.expiration.ttlSeconds` and `ContainerCheckpoint.status.completionTime`, with the `ExpiredWhileReferenced` warning before deleting a checkpoint that non-terminated Pods still reference
- [X] T080 [US5] Add `--forensic` and `--retain` (Go durations plus a `d` suffix) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with the mutual-exclusion rules of contracts/kubectl.md, setting data-model.md `ContainerCheckpoint.spec.purpose` and `ContainerCheckpoint.spec.retainUntil`; tests in `checkpoint_test.go`

**Checkpoint**: Forensic flow and retention are complete; SC-007 and SC-011 hold.

---

## Phase 8: User Story 6 - Register an archive produced elsewhere (Priority: P4)

**Goal**: An artifact already in the team's store becomes a `Completed` `ContainerCheckpoint` by digest, restorable under US2's rules, without any capture.

**Independent Test**: Push an archive to the store's repository by hand, create a checkpoint with `source.import.reference`, see `Completed` with archive details, restore a Pod from it, delete it and find the artifact still in the registry (quickstart.md "US6").

### Tests for User Story 6

- [X] T081 [P] [US6] Integration test in `test/integration/checkpoint/import_test.go` (US6.1, US6.2, US6.4): valid import completes with no node involved; reference outside the store, in another namespace's area of the default store, by tag, wrong artifact type, oversize manifest, oversize layer each get the response in contracts/store-and-artifact.md "Import acceptance"; the registry sees credentials only at the named store; deletion sends nothing to the registry

### Implementation for User Story 6

- [X] T082 [US6] Implement import registration in `pkg/controller/containercheckpoint/import.go` (tests in `import_test.go`): confinement of data-model.md `ContainerCheckpoint.spec.source.import.reference` with T021, the checks of contracts/store-and-artifact.md "Import acceptance" fetching the manifest only, then `Completed` with data-model.md `ContainerCheckpoint.status.archive.repository`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes` and the `ContainerCheckpoint.status.summary.image` / `.runtime` / `.processCount` values read from manifest annotations as untrusted input (FR-012); event `Imported`; no finalizer
- [X] T083 [US6] Serve imported checkpoints from `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`: for an import source use the controller-written `status.archive.repository` after re-running T021's confinement check against the store, instead of the name-derived repository (decision 5 above); test in `test/integration/checkpoint/archive_test.go`
- [X] T084 [US6] Extend `test/integration/checkpoint/grant_test.go` and `pkg/kubelet/containercheckpoint/restore_test.go` for US6.3: an imported checkpoint is fetched from its recorded location and goes through the same permission and settings checks as a captured one

**Checkpoint**: Import works with every US2 guarantee intact.

---

## Phase 9: User Story 7 - Move a preempted Job to another node (Priority: P4)

**Goal**: For an opted-in Job, an eviction triggers a `Migration` checkpoint; the Pod stops only after upload; the replacement resumes from the checkpoint.

**Independent Test**: Run a Job with `checkpointOnEviction`, create an `EvictionRequest` for its Pod, and confirm a `Migration` checkpoint completes, the Pod ends `Failed/Migrated`, and the replacement carries `restoreFrom`; without the field, behaviour is as today (quickstart.md "US7").

### Tests for User Story 7

- [X] T085 [P] [US7] Integration test in `test/integration/checkpoint/migration_test.go` with `EvictionRequestAPI` on (US7.1, US7.2, US7.4, US3.2): opted-in Job gets the responder and a labelled `Migration` checkpoint; a failed capture yields to the next responder and the replacement has no `restoreFrom`; a checkpoint is consumed once; a non-opted-in Job and an opted-out Pod are untouched

### Implementation for User Story 7

- [X] T086 [US7] Implement step 9 of contracts/pod-restore.md "Kubelet: capture" in `pkg/kubelet/containercheckpoint/capture.go` (test in `capture_test.go`): for `Migration`, after a verified upload terminate the Pod, target container first, with the data-model.md Pod status reason `Migrated` and a `DisruptionTarget` condition; any earlier failure leaves the Pod running (research R11)
- [X] T087 [US7] Implement the `checkpoint.k8s.io/migrator` eviction responder in `pkg/controller/containercheckpoint/responder.go` (tests in `responder_test.go`) per research R11: create the `Migration` checkpoint with the labels in data-model.md `ContainerCheckpoint` "Lifecycle", heartbeat, complete on Pod termination, yield on `Failed`, skip opted-out Pods
- [X] T088 [US7] Extend the Job controller in `pkg/controller/job/job_controller.go` (tests in `job_controller_test.go`) for data-model.md `JobSpec.checkpointOnEviction`: add the responder ahead of the imperative evictor on created Pods, and set `restoreFrom` on the named container of a replacement when an unconsumed `Completed` `Migration` checkpoint exists for the Job and completion index (contracts/pod-restore.md "batch/v1")
- [X] T089 [P] [US7] Add `--migrate` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` (US7.3), exclusive with `--forensic`

**Checkpoint**: All seven stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability, remaining configuration checks, cluster e2e and repository verification (plan slice 9)

- [X] T090 [P] Add the kubelet metrics of contracts/operations.md "Metrics" in `pkg/kubelet/containercheckpoint/metrics.go` and record them in `capture.go`, `upload.go` and `restore.go`
- [X] T091 [P] Add the KCM metrics of contracts/operations.md in `pkg/controller/containercheckpoint/metrics/metrics.go` and record them in `probe.go`, `import.go` and `cleanup.go`
- [X] T092 [P] Add the kube-apiserver download metrics of contracts/operations.md in `pkg/registry/checkpoint/containercheckpoint/storage/metrics.go`
- [X] T093 [P] Add `checkpoint_tenant_store_egress_denied_total` in `pkg/checkpoint/egress/metrics.go`, registered by all three binaries; label values only from the fixed sets in contracts/operations.md
- [X] T094 Validate the KCM, kube-apiserver and kubelet settings of contracts/operations.md "Configuration" (positive durations and sizes, parsable CIDRs) with actionable error text, in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go`, `cmd/kube-apiserver/app/options/validation.go` and `pkg/kubelet/apis/config/validation/validation.go`
- [X] T095 Review the field and flag documentation strings in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`, `staging/src/k8s.io/api/core/v1/types.go` and `staging/src/k8s.io/api/batch/v1/types.go` so they state the owner-review items of plan.md "Decisions needing owner review" that users will hit (Node authorizer + NodeRestriction required, grant withdrawal and restarts, namespace deletion under a hold, replay after migration); regenerate with `make update`
- [X] T096 Audit every event, condition message and log line added by this feature for credentials and unescaped registry/archive text against contracts/operations.md "Events", fixing offenders in `pkg/controller/containercheckpoint/`, `pkg/kubelet/containercheckpoint/` and `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`
- [X] T097 Add the cluster e2e suite `test/e2e/node/container_checkpoint.go` labelled `[Feature:ContainerCheckpointAPI]` covering quickstart.md §2 US1 – US7, skipping restore cases when the runtime does not advertise `container_restore`
- [X] T098 Run `make update` then `make verify` and fix what they report without hand-editing generated files
- [X] T099 Run the commands in quickstart.md §1 and confirm every scenario row in its table is covered by a passing test in `test/integration/checkpoint/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story graph below
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Foundational ─► US1 (P1) ─┬─► US3 (P2)   opt-out lives in US1's capture path; ships with US1
                          ├─► US2 (P2) ─┬─► US6 (P4)   also needs US4
                          │             └─► US7 (P4)
                          ├─► US4 (P3) ───► US6 (P4)
                          └─► US5 (P3)
```

- **US1 (P1)**: Foundational only.
- **US2 (P2)**: Needs a `Completed` checkpoint to restore from, so US1. Its node-authorizer and kubelet work touches no US1 file except `test/e2e_node/checkpoint_container.go`.
- **US3 (P2)**: Edits US1's `capture.go` files; cannot start before T039 and T041.
- **US4 (P3)**: Extends US1's prober, kubelet uploader and `archive` handler. Tenant-store restore (part of T073) needs US2's `restore.go`; if US2 is not done, T073 covers capture only and the restore half moves with US2.
- **US5 (P3)**: Admission holds already exist (T027); needs US1 for something to hold and delete.
- **US6 (P4)**: Needs US4 (a `Ready` namespace store) and US2 (restore); T083 edits US1's `archive.go`.
- **US7 (P4)**: Needs US1 (capture) and US2 (restore); T087 honours US3's opt-out.

### Within Each User Story

- Test tasks are written first and must fail before the implementation they cover.
- Controller and kubelet behaviour before the CLI that drives it.
- Any task that changes types, proto, RBAC policy or component config ends with regeneration; do not start a dependent task before it has run.
- Tasks naming the same file are sequential even across stories (`capture.go`, `archive.go`, `checkpoint.go`, `node_authorizer.go`, `describe.go`).

### Parallel Opportunities

- Phase 2: T008 ‖ T009 after T007; T012 ‖ T013 ‖ T014 ‖ T015 after T010; T017 ‖ T018 ‖ T020 after T016; T021 ‖ T022 ‖ T023 at any time after Phase 1; T032 alongside T030 – T031. The access tasks T026 – T029 touch four different packages and can be split across people once T010 is done.
- After Phase 2 the libraries, controller, kubelet, apiserver and kubectl work of a story are in different directories; within US1, T039 – T040 (controller), T041 – T043 (kubelet), T044 – T045 (apiserver) and T046 – T049 (client and CLI) can proceed as four parallel tracks.
- US4 and US5 can run in parallel with US2 once US1 is done, subject to the shared-file rule above.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, three different files:
Task: "Integration test of the RBAC matrix in test/integration/checkpoint/rbac_test.go"
Task: "Integration test of the capture lifecycle in test/integration/checkpoint/capture_test.go"
Task: "Integration test of the archive subresource in test/integration/checkpoint/archive_test.go"

# Four implementation tracks, different directories:
Task: "Capture scheduling in pkg/controller/containercheckpoint/capture.go"
Task: "Kubelet capture manager in pkg/kubelet/containercheckpoint/{manager.go,capture.go}"
Task: "archive subresource in pkg/registry/checkpoint/containercheckpoint/storage/archive.go"
Task: "kubectl checkpoint in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go"
```

## Parallel Example: User Story 2

```bash
Task: "Node declared feature in staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpointapi/feature.go"
Task: "Restore cache in pkg/kubelet/containercheckpoint/cache.go"
Task: "Restore edges in plugin/pkg/auth/authorizer/node/graph.go"
Task: "CRI field in staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto"
```

## Parallel Example: User Story 4

```bash
Task: "Integration test in test/integration/checkpoint/store_test.go"
Task: "Integration test in test/integration/checkpoint/egress_test.go"
Task: "--store flag in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go"
```

---

## Implementation Strategy

### MVP First (User Story 1, released with User Story 3)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories; it is the largest phase because the access rules must precede anything that moves archive bytes)
3. Complete Phase 3: User Story 1
4. Complete Phase 5: User Story 3 — three tasks, and the spec requires the opt-out to ship with capture
5. **STOP and VALIDATE**: quickstart.md "US1" and "US3"; T035 – T037 and T064 pass
6. Known MVP gap: deleting a checkpoint does not yet delete its archive (decision 4)

### Incremental Delivery

1. Setup + Foundational → API served, nothing moves bytes
2. US1 + US3 → capture and download through the API (MVP)
3. US2 → restore, same-namespace and granted cross-namespace
4. US4 → team-owned stores with diagnosis
5. US5 → forensic flow, TTL expiry, archive cleanup
6. US6 → import
7. US7 → Job migration on eviction
8. Polish → metrics, config validation, cluster e2e, `make verify`

Each step leaves the gate-off behaviour unchanged (T034 guards it throughout).

### Parallel Team Strategy

1. Whole team on Setup + Foundational; the types (T005 – T010) are the bottleneck, then storage, libraries and access split four ways.
2. After US1: one track on US2 (kubelet, CRI, node authorizer), one on US4 (controller, egress), one on US5 (controller, kubectl). US3 goes to whoever owns the kubelet capture manager.
3. US6 and US7 start when US2 and US4 are in.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Repository rules from `AGENTS.md` apply to every task: generated files only via `make update`, no `go mod tidy` (no new dependency is expected, research R4), no `k8s.io/kubernetes` imports from `staging/`, license header on every `.go` file, comments explain why, error messages actionable and specific
- Restore against a real runtime cannot be proven in this repository until runtimes implement the CRI field (plan.md decision 1); the fake runtime and `criproxy` stand in
- plan.md "Decisions needing owner review" and the six decisions at the top of this file should be read by the PRD owners before the corresponding tasks are treated as final
- Commit per task or logical group following `AGENTS.md` (no `@mentions`, no `fixes #` keywords); squash fixes into the commit they fix
