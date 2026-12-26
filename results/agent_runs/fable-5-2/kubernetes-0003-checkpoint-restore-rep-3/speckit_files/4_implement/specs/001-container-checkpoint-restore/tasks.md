---

description: "Task list for the Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, authorization.md, cri.md, registry-artifact.md, kubectl.md), quickstart.md

**Tests**: Included. plan.md ("Testing strategy") and `AGENTS.md` ("Add or update relevant tests") ask for them. Unit tests live next to the code and are part of the implementing task unless a separate test task is listed. Tests are not written first; no TDD was requested. No trivial coverage-only tests.

**Organization**: Tasks are grouped by user story. Stories 1 and 2 are both P1 and together form the MVP.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US7, as in spec.md
- Paths are relative to the repository root
- "data-model.md `X.y`" is a citation: the field's rules are those in [data-model.md](data-model.md) and are not repeated here

## Path Conventions

Existing multi-binary repository; layout is in plan.md → "Source Code". `lifecycle.k8s.io` (`pkg/apis/lifecycle`, `pkg/registry/lifecycle`, `staging/src/k8s.io/api/lifecycle/v1alpha1`) is the template for adding a group; `PodCertificateRequest` is the template for node-scoped access.

Rules that apply to every task (`AGENTS.md`): never hand-edit `zz_generated.*`, `generated.pb.go`, `api.pb.go`; run `make update`. Never `go mod tidy`; use `hack/update-vendor.sh`. Every new `.go` file starts with `hack/boilerplate/boilerplate.go.txt`. Staging code never imports `k8s.io/kubernetes`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate and group scaffolding that everything else hangs on

- [X] T001 Add feature gate `ContainerCheckpointAPI` (alpha, default off, registered at the tree's `DefaultKubeBinaryVersion`, 1.38, per research R2) in `pkg/features/kube_features.go`; regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh`. Do not touch the existing `ContainerCheckpoint` gate
- [X] T002 [P] Scaffold the external group `checkpoint.k8s.io/v1alpha1`: `staging/src/k8s.io/api/checkpoint/v1alpha1/doc.go` and `register.go`, copying the tags and structure of `staging/src/k8s.io/api/lifecycle/v1alpha1/`
- [X] T003 [P] Scaffold the internal group: `pkg/apis/checkpoint/doc.go`, `pkg/apis/checkpoint/register.go`, `pkg/apis/checkpoint/install/install.go`, `pkg/apis/checkpoint/v1alpha1/doc.go`, `pkg/apis/checkpoint/v1alpha1/register.go`, copying `pkg/apis/lifecycle/`
- [X] T004 [P] Add the e2e feature label `ContainerCheckpointAPI` in `test/e2e/feature/feature.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The served API (all three kinds, all fields), the shared registry client, the admission plugin's base checks and the base roles. Every story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types, validation, storage

- [X] T005 Define external `ContainerCheckpoint` and `ContainerCheckpointList` in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. Spec fields per data-model.md `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.uid`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.archive.reference`, `ContainerCheckpoint.spec.storeName`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterFinished`, `ContainerCheckpoint.spec.retentionSeconds`, `ContainerCheckpoint.spec.sharedWith`. Status fields per data-model.md `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, `ContainerCheckpoint.status.imported`, `ContainerCheckpoint.status.sourceStopped`, `ContainerCheckpoint.status.retainUntil`, `ContainerCheckpoint.status.conditions`. Add typed constants for the phases, purposes, condition types, the failure reasons listed under data-model.md "Failure reasons", and the finalizer name under data-model.md "Deletion and hold"
- [X] T006 Define external `CheckpointStore`, `ClusterCheckpointStore` and their lists in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` (after T005, same file). Spec per data-model.md `CheckpointStore.spec.registry`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`, and for the cluster kind additionally `ClusterCheckpointStore.spec.credentialsSecretRef.namespace` and `ClusterCheckpointStore.spec.default`. Status per data-model.md `CheckpointStore.status.conditions[Ready]`, `CheckpointStore.status.lastProbeTime`, `CheckpointStore.status.failedURL`, `CheckpointStore.status.httpStatus`, `CheckpointStore.status.observedGeneration` (same status type for both kinds). Add constants for the `Ready` reasons listed there
- [X] T007 Mirror T005 and T006 as internal types in `pkg/apis/checkpoint/types.go`; add defaulting in `pkg/apis/checkpoint/v1alpha1/defaults.go` for the default named in data-model.md `ContainerCheckpoint.spec.purpose` only (the TTL and retention defaults in data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterFinished` and `ContainerCheckpoint.spec.retentionSeconds` are controller defaults, not API defaults); register conversion and defaulting in `pkg/apis/checkpoint/v1alpha1/register.go`
- [X] T008 Implement `ContainerCheckpoint` validation in `pkg/apis/checkpoint/validation/validation.go` with table-driven tests in `pkg/apis/checkpoint/validation/validation_test.go`: create rules for every spec field cited in T005 (each per its data-model.md `ContainerCheckpoint.spec.*` row, including the cross-field `Forensic` and `source.archive` rules in the `storeName`, `purpose`, `ttlSecondsAfterFinished`, `retentionSeconds` and `sharedWith` rows); main-resource update rule per the sentence under the data-model.md spec table (only `ContainerCheckpoint.spec.ttlSecondsAfterFinished` and `ContainerCheckpoint.spec.sharedWith` change); status update rules per data-model.md "Phase transitions" (terminal phases are final), set-once for `ContainerCheckpoint.status.nodeName` and `ContainerCheckpoint.status.podUID`, length limits per `ContainerCheckpoint.status.summary.image` and `ContainerCheckpoint.status.summary.runtime`. Error messages name the field and what to change
- [X] T009 [P] Implement store validation in `pkg/apis/checkpoint/validation/store.go` with tests in `pkg/apis/checkpoint/validation/store_test.go`, per data-model.md `CheckpointStore.spec.registry`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`, `ClusterCheckpointStore.spec.default`; status validation per data-model.md `CheckpointStore.status.failedURL` and `CheckpointStore.status.httpStatus`
- [X] T010 Implement `ContainerCheckpoint` storage: `pkg/registry/checkpoint/containercheckpoint/strategy.go` (main and `status` strategies; status strategy cannot change spec, main cannot change status) and `pkg/registry/checkpoint/containercheckpoint/storage/storage.go`, with field selectors `metadata.name`, `metadata.namespace`, `status.nodeName`, `status.phase` (contracts/rest-api.md "Resources"). Strategy tests in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go`. The `retention` and `archive` subresources are added in T071 and T036
- [X] T011 [P] Implement store storage with `status` subresources: `pkg/registry/checkpoint/checkpointstore/strategy.go`, `pkg/registry/checkpoint/checkpointstore/storage/storage.go`, `pkg/registry/checkpoint/clustercheckpointstore/strategy.go`, `pkg/registry/checkpoint/clustercheckpointstore/storage/storage.go`
- [X] T012 Add the storage provider `pkg/registry/checkpoint/rest/storage_checkpoint.go` (resources served only when the gate from T001 is on) and install the group everywhere `lifecycle.k8s.io/v1alpha1` is installed: `pkg/controlplane/instance.go` (provider and alpha version list), `cmd/kube-apiserver/app/aggregator.go` (group priority), `hack/lib/init.sh` (group-version list), `test/integration/etcd/data.go` (storage fixtures for the three resources)
- [X] T013 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, swagger docs, clientset, listers, informers and apply configurations under `staging/src/k8s.io/api/checkpoint/`, `staging/src/k8s.io/client-go/`, `pkg/apis/checkpoint/`, `pkg/generated/openapi/` and `api/`; fix whatever the API-rule, import-restriction and roundtrip verifiers report (`hack/verify-all.sh` subset used by `make verify`). No hand edits to generated files
- [X] T014 [P] Add table printers for the three kinds in `pkg/printers/internalversion/printers.go` with the columns in contracts/kubectl.md "Other verbs"; cover them in `pkg/printers/internalversion/printers_test.go`

### Shared registry and artifact code

- [X] T015 [P] Implement the OCI client in `pkg/checkpoint/registry/client.go` and `pkg/checkpoint/registry/auth.go`: the operations in contracts/registry-artifact.md "Protocol subset used", Bearer and Basic token flow, streamed chunked upload and streamed blob read (constant memory), HTTPS only, `caBundle` or system roots, no way to disable TLS verification. Use the already-vendored `opencontainers/image-spec`, `opencontainers/go-digest`, `distribution/reference`; if a module needs promoting from indirect, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`
- [X] T016 Implement the guarded transport in `pkg/checkpoint/registry/transport.go` (research R10, contracts/registry-artifact.md "Transport rules"): `net.Dialer.Control` check on the resolved IP of every connection, `Proxy: nil`, manual redirects (max 5, HTTPS only, `Authorization` dropped on host change), a policy type with the non-overridable refusals, the default-refused private ranges, operator allowed and denied CIDRs (denied wins), and a node policy that keeps only the non-overridable refusals. A refusal returns a typed `EndpointNotAllowed` error before any request bytes are sent
- [X] T017 Implement error classification and sanitizing in `pkg/checkpoint/registry/errors.go` (research R11): map outcomes to the `Ready` reasons from T006; registry error documents yield code and message with control characters stripped, cut to 1 KiB; any other body yields content type, length, "not a registry response" and redirect host, never content; URLs printed without userinfo, query or fragment; no `String()`/`Error()` path that can include credentials or tokens
- [X] T018 Unit-test T015–T017 in `pkg/checkpoint/registry/client_test.go`, `pkg/checkpoint/registry/transport_test.go`, `pkg/checkpoint/registry/errors_test.go` against `httptest` TLS servers: redirect and token-realm hops to blocked addresses, a resolver whose answer changes between lookups, HTML login page and proxy error bodies, 401/403/404 registry errors, and a check that no error string, for any failure, contains the password, token or URL userinfo
- [X] T019 [P] Implement `pkg/checkpoint/artifact/artifact.go` with tests in `pkg/checkpoint/artifact/artifact_test.go` (contracts/registry-artifact.md, research R5): build the capture manifest and annotations; parse OCI and Docker v2 schema 2 manifests, rejecting indexes and anything but exactly one tar or tar+gzip layer; compute repository and tag for a namespace store and for the default store; parse digest-pinned references per data-model.md `ContainerCheckpoint.spec.source.archive.reference`; `ReferenceWithinStore(ref, store, namespace)` for import confinement; summary sanitizing and truncation per data-model.md `ContainerCheckpoint.status.summary.image` and `ContainerCheckpoint.status.summary.runtime`. Tests include hostile manifests (huge sizes, path tricks such as `..` and prefix look-alikes like `team/ckpt-evil` vs `team/ckpt`)

### Admission and roles

- [X] T020 Create the admission plugin `ContainerCheckpoint` in `plugin/pkg/admission/containercheckpoint/admission.go` (validating plus one mutation; inert when the gate is off) and register it, on by default, in `pkg/kubeapiserver/options/plugins.go`. Base behaviour (contracts/authorization.md "Admission plugin"): on CREATE require `create` on `containercheckpoints/<purpose>` for the requesting user via the API server's authorizer, 403 naming the missing permission; fill data-model.md `ContainerCheckpoint.spec.source.pod.uid` from the live Pod when empty; on CREATE/UPDATE of `clustercheckpointstores` enforce the single-default rule in data-model.md `ClusterCheckpointStore.spec.default`. Tests with a fake authorizer in `plugin/pkg/admission/containercheckpoint/admission_test.go`. Story-specific checks are added in T072, T077, T081
- [X] T021 Add gate-conditional base roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` (contracts/authorization.md "Default roles"): `view` read on `containercheckpoints` and `checkpointstores`; `edit` write on `containercheckpoints` and `create` on `containercheckpoints/diagnostic`; `system:controller:containercheckpoint-controller`; `system:controller:checkpointstore-controller`. Regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` through the package's test update mechanism. Rules for `archive`, `checkpointstores` writes, `checkpoint-responder`, `migration` and the Job controller are added in T038, T063, T074, T082
- [X] T022 Create the integration test harness in `test/integration/containercheckpoint/main_test.go` and `test/integration/containercheckpoint/util_test.go`: API server with the gate and group on, both controllers, an in-process TLS OCI registry with fault injection (reject auth, deny push, fail mid-upload, HTML body, redirect), a request log for asserting "no blob request", and a simulated kubelet that authenticates as `system:node:<name>` and can play the capture and restore sides. Both control-plane components take their store CIDR policy from one option set (plan.md "Risks")

**Checkpoint**: The three kinds are served, validated and printed behind the gate; the registry client and harness exist. Stories can start.

---

## Phase 3: User Story 1 - Capture a running container and download it, without node access (Priority: P1) 🎯 MVP

**Goal**: A namespace developer with `edit` checkpoints a running container into the cluster default store and downloads a digest-verified archive, with no node access.

**Independent Test**: quickstart.md scenario 1 — with only `edit`, request a checkpoint, watch it reach `Completed`, download, digest matches, container keeps serving; `view` gets 403 on download.

### Store readiness (needed for the default store)

- [X] T023 [P] [US1] Add controller configuration for both controllers: `pkg/controller/containercheckpoint/config/types.go`, `pkg/controller/checkpointstore/config/types.go` (plus `v1alpha1/` conversion and defaults in each), fields in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and `pkg/controller/apis/config/types.go`, and flags in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go` and `cmd/kube-controller-manager/app/options/checkpointstorecontroller.go` wired from `cmd/kube-controller-manager/app/options/options.go`. Settings and defaults per data-model.md "Configuration" rows for kube-controller-manager (`--container-checkpoint-store-probe-interval`, `--container-checkpoint-default-ttl`, `--container-checkpoint-default-forensic-retention`, `--container-checkpoint-max-archive-bytes`, `--container-checkpoint-store-allowed-cidrs`, `--container-checkpoint-store-denied-cidrs`). Run `make update`
- [X] T024 [US1] Implement `checkpointstore-controller` in `pkg/controller/checkpointstore/controller.go` with tests in `pkg/controller/checkpointstore/controller_test.go` (research R11): for `ClusterCheckpointStore` and `CheckpointStore`, probe on create/update and every probe interval with a 10 s budget (ping, token flow, start and cancel an upload) through the guarded transport from T016, reading the credentials Secret named by data-model.md `CheckpointStore.spec.credentialsSecretRef.name` / `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`; write data-model.md `CheckpointStore.status.conditions[Ready]` with the classified reason, `CheckpointStore.status.lastProbeTime` and `CheckpointStore.status.observedGeneration`. The per-fault detail fields and message text are completed in T064
- [X] T025 [US1] Register both controllers: descriptors in `cmd/kube-controller-manager/app/checkpoint.go` (gate-conditional), names in `cmd/kube-controller-manager/names/controller_names.go`, list in `cmd/kube-controller-manager/app/controller_descriptor.go`; update the controller-name fixtures the `cmd/kube-controller-manager/app` tests check

### Request handling in the controller

- [X] T026 [US1] Implement acceptance and assignment in `pkg/controller/containercheckpoint/controller.go` (research R7): for `source.pod` checkpoints in `Pending`, fail without assigning with the matching data-model.md "Failure reasons" value (`PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `NoDefaultStore`, `DefaultStoreAmbiguous`, `StoreNotReady` carrying the store's own reason); require the live Pod UID to equal data-model.md `ContainerCheckpoint.spec.source.pod.uid`; accept regular, init and ephemeral containers; assign the oldest non-terminal checkpoint per (Pod UID, container) by writing data-model.md `ContainerCheckpoint.status.nodeName` and `ContainerCheckpoint.status.podUID`, leaving later ones `Pending`. Resolve the default store as the single `ClusterCheckpointStore` with data-model.md `ClusterCheckpointStore.spec.default` true. Namespace-store resolution is added in T065
- [X] T027 [US1] Add liveness handling in `pkg/controller/containercheckpoint/timeouts.go`: fail an assigned, non-terminal checkpoint with `PodDeleted`, `NodeLost` (node gone or `NotReady` beyond a timeout) or `DeadlineExceeded` (no progress in 30 min), using an injectable clock
- [X] T028 [US1] Add lifetime and cleanup in `pkg/controller/containercheckpoint/lifecycle.go` (research R17): delete non-forensic `Completed`/`Failed` checkpoints after data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterFinished` or the controller default; add the finalizer from data-model.md "Deletion and hold" to captured checkpoints at `Uploading` or later; on deletion delete manifest and blob through the guarded client using the default store's Secret, treat registry "not found" as deleted, emit `ArchiveDeleted`, otherwise set condition `ArchiveCleanupFailed` with the store's reason and retry with back-off
- [X] T029 [US1] Controller state-machine tests with fake clients and a fake clock in `pkg/controller/containercheckpoint/controller_test.go`: each failure reason, namesake Pod with a different UID, second request stays `Pending` and is assigned when the first is terminal, timeouts, TTL on `Failed` as well as `Completed`, cleanup retry and success

### Node access

- [X] T030 [US1] Extend the node authorizer for captures in `plugin/pkg/auth/authorizer/node/graph.go`, `plugin/pkg/auth/authorizer/node/graph_populator.go` and `plugin/pkg/auth/authorizer/node/node_authorizer.go` (research R8, contracts/authorization.md "Nodes"): `containerCheckpoint` vertex; checkpoint → node edge only while data-model.md `ContainerCheckpoint.status.nodeName` is that node and data-model.md `ContainerCheckpoint.status.phase` is not terminal; `get` on a reachable checkpoint; `list`/`watch` only with field selector `status.nodeName=<self>`; `update`/`patch` on `containercheckpoints/status` only when assigned; `get`/`list`/`watch` on `clustercheckpointstores` objects (they hold no credentials; their Secret stays unreachable — see Notes D3); everything else on the group denied, including `/archive`. Tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go` and `plugin/pkg/auth/authorizer/node/graph_test.go`: edge appears on assignment and disappears at a terminal phase
- [X] T031 [P] [US1] Limit node status writes in `plugin/pkg/admission/noderestriction/admission.go` with tests in `plugin/pkg/admission/noderestriction/admission_test.go`, per the sentence under the data-model.md status table: a node may change only `ContainerCheckpoint.status.phase`, `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, `ContainerCheckpoint.status.sourceStopped` and node-owned entries of `ContainerCheckpoint.status.conditions`; may not change `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.imported`, `ContainerCheckpoint.status.retainUntil`; may not leave a terminal phase

### Kubelet capture

- [X] T032 [P] [US1] Add `KubeletConfiguration.containerCheckpoint` with `maxArchiveBytes`, `maxConcurrentCaptures`, `cacheMaxBytes` (defaults per data-model.md "Configuration" kubelet rows) in `pkg/kubelet/apis/config/types.go`, `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, `pkg/kubelet/apis/config/v1beta1/defaults.go`, `pkg/kubelet/apis/config/validation/validation.go` (all three > 0) and its test; run `make update` and refresh the kubelet config fixtures under `pkg/kubelet/apis/config/scheme/testdata/` and `pkg/kubelet/apis/config/helpers_test.go`
- [X] T033 [US1] Implement the capture manager in `pkg/kubelet/containercheckpoint/manager.go` (research R3, R7): informer on `ContainerCheckpoints` with `status.nodeName=<node>`; per-container lock and a `maxConcurrentCaptures` limit; re-read the Pod from the kubelet's pod manager immediately before the CRI call and require the UID in data-model.md `ContainerCheckpoint.status.podUID` and a running container; create the capture directory per data-model.md "Node-local state" row `checkpoints/api/<checkpoint-uid>/`; call the existing CRI `CheckpointContainer` (container left running); write `Capturing`, data-model.md `ContainerCheckpoint.status.captureTime`, event `Captured`; hash the archive while reading; enforce `maxArchiveBytes` before any upload (`ArchiveTooLarge`); push with the client from T015 and the artifact layout from T019 to the default store using the kubelet's image credential keyring (`pkg/credentialprovider`, research R6); write `Uploading` then `Completed` with data-model.md `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.summary.processCount`, event `Uploaded`; on any error write `Failed` with `CaptureFailed` or `UploadFailed`, event `CaptureFailed`, and cancel the upload session so no partial artifact remains. The directory is removed on success and on every failure path. Event reasons go in `pkg/kubelet/events/event.go`
- [X] T034 [US1] Wire the manager in `pkg/kubelet/kubelet.go`: start it only with the gate on, create the directories from data-model.md "Node-local state", and on kubelet start remove anything left under `checkpoints/api/` without touching the node endpoint's existing files under `checkpoints/`
- [X] T035 [US1] Unit-test the manager in `pkg/kubelet/containercheckpoint/manager_test.go` with a fake runtime and an `httptest` registry: happy path, UID mismatch, container not running, oversize archive (nothing pushed), upload failure (directory gone, upload cancelled), concurrency limit, leftover cleanup on start, directory mode 0700

### Download and CLI

- [X] T036 [US1] Implement the `archive` subresource in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` and register it in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` and `pkg/registry/checkpoint/rest/storage_checkpoint.go` (research R18, contracts/rest-api.md "GET …/archive"): connect-style GET that verifies the manifest's layer digest equals data-model.md `ContainerCheckpoint.status.archive.digest`, then streams the blob without buffering with `Content-Length` and `X-Checkpoint-Digest`; 409 unless `Completed`; 429 with `Retry-After` over the concurrency limit; 502/503 with the store reason under the T017 disclosure rules; default-store credentials read with the loopback client from the Secret named by the `ClusterCheckpointStore`; guarded transport and egress selector. Tests in `pkg/registry/checkpoint/containercheckpoint/storage/archive_test.go`
- [X] T037 [US1] Add kube-apiserver flags `--container-checkpoint-max-concurrent-downloads`, `--container-checkpoint-store-allowed-cidrs`, `--container-checkpoint-store-denied-cidrs` (defaults per data-model.md "Configuration") in `pkg/controlplane/apiserver/options/options.go` with validation in `pkg/controlplane/apiserver/options/validation.go`, pass them to the storage provider through `pkg/controlplane/instance.go`, and mark `archive` long-running in `pkg/controlplane/apiserver/config.go`
- [X] T038 [P] [US1] Grant `get` on `containercheckpoints/archive` to `edit` (and so `admin`), not `view`, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate its testdata
- [X] T039 [P] [US1] Implement `kubectl checkpoint create` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go` and the group command in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`, per contracts/kubectl.md "kubectl checkpoint create": all listed flags, client-side refusal of `--retention` without `Forensic` and of `--store`/`--ttl` with `Forensic`, day suffix in durations, `--wait` exit codes with reason and message on stderr. Uses only the generated clientset. Tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create_test.go`
- [X] T040 [P] [US1] Implement `kubectl checkpoint download` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go` per contracts/kubectl.md "kubectl checkpoint download": `FILE.partial` mode 0600, hash while writing, rename on match, remove on mismatch or interruption, `--force`. Tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go` with matching and mismatching digests and a truncated stream
- [X] T041 [P] [US1] Add `describe` for `ContainerCheckpoint` (conditions and events) in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with a test in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`

### Story tests

- [X] T042 [US1] Integration test `test/integration/containercheckpoint/capture_test.go` (spec US1 scenarios 1, 4, 5, 6; quickstart 1): `edit` user without node permissions reaches `Completed` with all status fields; missing Pod, stopped Pod and unknown container end `Failed` with nothing in the registry; second request waits; upload failure leaves no artifact; no default store and a not-ready default store fail with the store's reason; `ResourceQuota` `count/containercheckpoints.checkpoint.k8s.io` rejects the create over the limit
- [X] T043 [P] [US1] Integration test `test/integration/containercheckpoint/download_test.go` (spec US1 scenarios 2, 3): `edit` downloads and the digest matches; `view` reads the object but gets 403 on `archive`; non-`Completed` gives 409; the concurrency limit gives 429; an artifact changed in the registry after capture is reported as a mismatch
- [X] T044 [P] [US1] Integration test `test/integration/containercheckpoint/node_scope_test.go`: a node lists only its own assignments, cannot get an unassigned checkpoint, cannot update status of another node's checkpoint, cannot change `nodeName`/`podUID`/`imported`/`retainUntil`, cannot leave a terminal phase, cannot GET `archive`
- [X] T045 [US1] Node e2e `test/e2e_node/container_checkpoint_api_test.go` (feature label from T004): capture a running container through the API, restart count unchanged, `checkpoints/api/` empty afterwards, archive not readable by a workload on the node

**Checkpoint**: Story 1 works end to end against the default store.

---

## Phase 4: User Story 2 - Opt a workload out of checkpointing (Priority: P1)

**Goal**: A Pod marked `checkpoint.k8s.io/policy: Never` is never captured through this API, for any purpose or requester, and the marking cannot be removed.

**Independent Test**: quickstart.md scenario 2 — all purposes fail `PolicyNever`, nothing on the node or in the registry, container still running; removing or changing the annotation is rejected.

- [X] T046 [P] [US2] Add the annotation key and its values as constants in `staging/src/k8s.io/api/core/v1/annotation_key_constants.go` and `pkg/apis/core/annotation_key_constants.go`; with the gate on, enforce data-model.md `Pod.annotation checkpoint.k8s.io/policy` (allowed values on create and update; once `Never`, no change or removal; adding `Never` to a running Pod is allowed) in `pkg/apis/core/validation/validation.go`, with cases in `pkg/apis/core/validation/validation_test.go`. With the gate off the annotation is not validated
- [X] T047 [P] [US2] Implement the fail-closed evaluator in `pkg/checkpoint/policy/optout.go` with tests in `pkg/checkpoint/policy/optout_test.go` (research R19): absent or `Allowed` permits; any other value, including malformed ones, is treated as `Never`
- [X] T048 [US2] Call the evaluator in `pkg/controller/containercheckpoint/controller.go` before assignment, for every purpose: fail with `PolicyNever`, do not assign, do not create a finalizer; add cases to `pkg/controller/containercheckpoint/controller_test.go`
- [X] T049 [US2] Call the evaluator in `pkg/kubelet/containercheckpoint/manager.go` against the kubelet's own copy of the Pod immediately before the CRI call (FR-013): fail with `PolicyNever` before the capture directory is created; add cases to `pkg/kubelet/containercheckpoint/manager_test.go`, including the annotation appearing between assignment and capture
- [X] T050 [US2] Integration test `test/integration/containercheckpoint/optout_test.go` (spec US2 scenarios 1–4): `Diagnostic`, `Forensic` and `Migration` requests by users holding the respective purpose permission all end `PolicyNever` with no registry request and no Pod deletion; the simulated kubelet path refuses when the controller check is bypassed; annotation removal and change to `Allowed` return 422. Extend `test/e2e_node/container_checkpoint_api_test.go` with an opted-out Pod: no file under `checkpoints/api/`

**Checkpoint**: MVP — capture, download and the opt-out.

---

## Phase 5: User Story 3 - Restore a warm checkpoint into new Pods, including in another namespace (Priority: P2)

**Goal**: A container with `restoreFrom` starts from the archive under the admitted Pod's security settings, in the same namespace or in one the checkpoint is shared with; it never cold-starts instead.

**Independent Test**: quickstart.md scenario 3.

### API surface

- [X] T051 [P] [US3] Add `ContainerRestore`, `ContainerConfig.restore = 19` and `RuntimeFeatures.container_restore` (next free number) to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` with the comments and runtime obligations in contracts/cri.md; regenerate with `make update`
- [X] T052 [US3] Add `Container.restoreFrom` per data-model.md `Container.restoreFrom.name` and `Container.restoreFrom.namespace`, and the waiting-reason constants in data-model.md `ContainerStateWaiting.reason`, to `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`; validate in `pkg/apis/core/validation/validation.go` (names valid, immutable on update, rejected on ephemeral containers, `image` still required) with tests; drop the field on create when the gate is off unless already in use, in `pkg/api/pod/util.go` with tests in `pkg/api/pod/util_test.go`; run `make update`
- [X] T053 [P] [US3] Implement entitlement in `pkg/checkpoint/policy/entitlement.go` with tests in `pkg/checkpoint/policy/entitlement_test.go`: entitled when Pod and checkpoint share a namespace, or the Pod's namespace is in data-model.md `ContainerCheckpoint.spec.sharedWith` and the purpose is not `Forensic` (contracts/authorization.md "Entitled"). One implementation for the node authorizer and the kubelet

### Node access

- [X] T054 [US3] Add the restore edge to `plugin/pkg/auth/authorizer/node/graph.go` and `plugin/pkg/auth/authorizer/node/graph_populator.go` (research R8): checkpoint → pod while the Pod is bound, has a container whose `restoreFrom` names the checkpoint, and T053 says entitled; recompute on Pod bind/delete and on changes to `sharedWith`. Tests in `plugin/pkg/auth/authorizer/node/graph_test.go` and `plugin/pkg/auth/authorizer/node/node_authorizer_test.go`: unshared cross-namespace checkpoint unreadable, readable after sharing, unreadable again after withdrawal, Forensic never readable cross-namespace

### Kubelet restore

- [X] T055 [P] [US3] Implement the archive cache in `pkg/kubelet/containercheckpoint/cache.go` with tests in `pkg/kubelet/containercheckpoint/cache_test.go`: layout and modes per data-model.md "Node-local state" row `checkpoints/cache/sha256/<hex>`, bounded by `cacheMaxBytes`, LRU, never evicts an entry in use, entries verified by digest when written and discarded on mismatch
- [X] T056 [P] [US3] Implement the settings and mount comparison in `pkg/kubelet/containercheckpoint/settings.go` with tests in `pkg/kubelet/containercheckpoint/settings_test.go` (research R13): read the archive's recorded OCI runtime spec with the vendored `runtime-spec` types without extracting the archive to disk; compare with the kubelet-generated `ContainerConfig` every setting listed in R13 item 1; every recorded bind-mount destination must be one the kubelet generates for this Pod; missing or unreadable recorded spec is a mismatch; return the names of differing settings, bounded in length. Tests cover archives recording root, privileged, extra capabilities, host pid/net/ipc, different seccomp/AppArmor/SELinux, and an undeclared host-path mount
- [X] T057 [US3] Implement the restore flow in `pkg/kubelet/containercheckpoint/restore.go` (research R14): resolve the checkpoint through the API; map not found / not `Completed` / forbidden-or-not-entitled to `CheckpointNotFound` / `CheckpointNotReady` / `CheckpointNotShared`; re-check entitlement with T053 for this Pod before looking at the cache; fetch through T055 from the default store with the node keyring; verify against data-model.md `ContainerCheckpoint.status.archive.digest`; run T056; return the node-local archive path. Tests in `pkg/kubelet/containercheckpoint/restore_test.go`, including "archive cached but Pod not entitled → refused"
- [X] T058 [US3] Hook restore into `pkg/kubelet/kuberuntime/kuberuntime_container.go` (`startContainer` and config generation): for a `restoreFrom` container call T057 after generating the config, set `ContainerConfig.restore`, and treat every restore error as the container's waiting reason plus an event (`RestoreFailed`, `RestoreSettingsMismatch` listing the differing settings), retried with the existing back-off and never falling through to a normal start; fail with `RestoreFailed` when the runtime does not report `container_restore`, and with `RestoreFailed` ("feature disabled") when the gate is off but the field is set; emit `Restored` on success; a restart restores again. Reasons in `pkg/kubelet/container/sync_result.go` and `pkg/kubelet/events/event.go`. Tests in `pkg/kubelet/kuberuntime/kuberuntime_container_test.go` asserting `CreateContainer` is never called without `restore` for such a container
- [X] T059 [P] [US3] Declare the node feature: new package `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpointapi/` registered in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/registry.go`, inferred for Pods using `restoreFrom`, declared by the kubelet in `pkg/kubelet/kubelet_node_declared_features.go` when the gate is on

### Story tests

- [X] T060 [US3] Integration test `test/integration/containercheckpoint/restore_test.go` with the simulated kubelet (spec US3 scenarios 2, 3, 5; edge cases "sharing withdrawn", "archive already cached"): node credentials cannot read an unshared checkpoint and the registry log shows no blob request; sharing by an `edit` user in the owning namespace makes it readable; withdrawal makes it unreadable; a `view` user cannot change `sharedWith`; `restoreFrom` is dropped with the gate off
- [X] T061 [US3] Node e2e `test/e2e_node/container_restore_test.go` (needs a runtime reporting `container_restore`; skip otherwise): same-namespace restore with event `Restored`; privileged/root archive into an unprivileged Pod gives `RestoreSettingsMismatch` and no archive process; pending checkpoint gives `CheckpointNotReady` then starts; corrupted archive gives `RestoreFailed` and the image entrypoint never runs
- [X] T062 [P] [US3] Cluster e2e `test/e2e/node/container_checkpoint.go`: Deployment in namespace B restoring from a checkpoint in namespace A before and after sharing (spec US3 scenario 2 and 3)

**Checkpoint**: Capture → share → restore works with the default store.

---

## Phase 6: User Story 4 - Bring your own registry and see why it does not work (Priority: P2)

**Goal**: A namespace admin registers a `CheckpointStore`; within 60 s its status says ready or names the failing step; checkpoints can use it.

**Independent Test**: quickstart.md scenario 4 fault table, then fix-in-place, then a checkpoint with `--store`.

- [X] T063 [P] [US4] Grant `create, update, patch, delete, deletecollection` on `checkpointstores` to `admin` only in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate its testdata
- [X] T064 [US4] Complete diagnostics in `pkg/controller/checkpointstore/controller.go` (FR-024, FR-025, FR-027): write data-model.md `CheckpointStore.status.failedURL` and `CheckpointStore.status.httpStatus`; condition message built only from T017 output; `CredentialsNotFound` and `InvalidCredentials` for a missing or malformed Secret; re-probe immediately when the referenced Secret or the spec changes so a fix shows within the probe interval; `EndpointNotAllowed` set without any request being sent. Extend `pkg/controller/checkpointstore/controller_test.go` with one case per reason in data-model.md `CheckpointStore.status.conditions[Ready]`
- [X] T065 [US4] Resolve namespace stores in `pkg/controller/containercheckpoint/controller.go` and `pkg/controller/containercheckpoint/lifecycle.go`: data-model.md `ContainerCheckpoint.spec.storeName` names a `CheckpointStore` in the checkpoint's own namespace only; fail with `StoreNotFound` or `StoreNotReady`; archive deletion uses that store's Secret and CA bundle and reports the store's reason when the store or Secret is gone. Add cases to `pkg/controller/containercheckpoint/controller_test.go`
- [X] T066 [US4] Add store and Secret edges to `plugin/pkg/auth/authorizer/node/graph.go` and `plugin/pkg/auth/authorizer/node/graph_populator.go`: store → checkpoint (`spec.storeName`), secret → store (`credentialsSecretRef`); a node may `get` a `CheckpointStore` and its Secret only through a checkpoint it may get (T030 or T054). Tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go`: Secret unreadable before assignment and after the terminal phase
- [X] T067 [US4] Use namespace stores in the kubelet: in `pkg/kubelet/containercheckpoint/manager.go` push to the store's repository and tag (T019) with the store's Secret and data-model.md `CheckpointStore.spec.caBundle`; in `pkg/kubelet/containercheckpoint/restore.go` pull with the same. Credentials are held only for the operation. Tests in the two `_test.go` files
- [X] T068 [US4] Serve downloads from namespace stores in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`: read the store and its Secret in the checkpoint's namespace with the loopback client; add cases to `archive_test.go`
- [X] T069 [P] [US4] Add `describe` for `CheckpointStore` and `ClusterCheckpointStore` (conditions, last probe, failed URL, HTTP status) in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`
- [X] T070 [US4] Integration test `test/integration/containercheckpoint/store_test.go` (spec US4 scenarios 1–5, quickstart 4): one store per fault row with the expected reason and detail; HTML body never appears in status; registry name resolving to loopback, link-local/metadata and a Service IP, and redirects to them, give `EndpointNotAllowed` and the target records no connection; fixing the Secret flips to `Ready=True` without recreating; `admin` can write stores, `edit` and `view` only read; a checkpoint naming the store lands in its repository; a `storeName` of a store in another namespace cannot be expressed or used; no status, event or log line contains the password

**Checkpoint**: Namespace stores work for capture, restore, download and deletion.

---

## Phase 7: User Story 5 - Forensic capture with a retention hold (Priority: P3)

**Goal**: A responder captures any non-opted-out container into the default store with a hold that namespace users cannot shorten, remove or delete through.

**Independent Test**: quickstart.md scenario 5.

- [X] T071 [US5] Add the `retention` subresource: strategy in `pkg/registry/checkpoint/containercheckpoint/strategy.go` that accepts changes to data-model.md `ContainerCheckpoint.spec.retentionSeconds` only and only on `Forensic` checkpoints, REST in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go`, registration in `pkg/registry/checkpoint/rest/storage_checkpoint.go`; tests in `strategy_test.go`
- [X] T072 [US5] Add hold checks to `plugin/pkg/admission/containercheckpoint/admission.go` (research R9, data-model.md "Deletion and hold"): refuse DELETE (single and collection) of a checkpoint under hold for every requester with 403 `ForensicHold` naming data-model.md `ContainerCheckpoint.status.retainUntil`; on UPDATE of `retention` to a lower value or unset, require `delete` on `containercheckpoints/retention`. Tests in `admission_test.go`: namespace admin refused, cluster-admin can lower, expired hold deletable, `Failed` forensic deletable
- [X] T073 [US5] Forensic lifetime in `pkg/controller/containercheckpoint/lifecycle.go` (research R17): default `retentionSeconds` from `--container-checkpoint-default-forensic-retention` when unset; set data-model.md `ContainerCheckpoint.status.retainUntil` from `captureTime` and recompute when retention changes; no automatic deletion of `Completed` forensic checkpoints; TTL applies to `Failed` forensic ones. Cases in `controller_test.go`
- [X] T074 [P] [US5] Add ClusterRole `checkpoint-responder` (not bound) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` with exactly the rules in contracts/authorization.md "Default roles"; regenerate its testdata
- [X] T075 [P] [US5] Accept `retention` in the `--subresource` values of `kubectl patch` and `kubectl get`: `staging/src/k8s.io/kubectl/pkg/cmd/patch/patch.go`, `staging/src/k8s.io/kubectl/pkg/cmd/get/get.go`; show RETAIN-UNTIL in `describe` output in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`
- [X] T076 [US5] Integration test `test/integration/containercheckpoint/forensic_test.go` (spec US5 scenarios 1–6; edge case "namespace deletion"): responder with no other rights creates a Forensic checkpoint in any namespace, 400-day and default 90-day `retainUntil`; `edit` without forensic permission gets 403; responder cannot create `Diagnostic` or `Migration`, share, or delete; namespace admin's delete, lower `retention`, `sharedWith` change and finalizer-strip-then-delete all leave the object without `deletionTimestamp`; responder raises retention; `storeName` on Forensic is 422; namespace deletion stays `Terminating` under hold; cluster-admin lowers retention and delete then removes the artifact; responder download is digest-identical

**Checkpoint**: Forensic capture and hold work independently of restore.

---

## Phase 8: User Story 6 - Import a checkpoint produced elsewhere (Priority: P3)

**Goal**: An archive already in a store the namespace may use is registered by digest, becomes `Completed` without any capture, restores like any other, and is left in the registry on deletion.

**Independent Test**: quickstart.md scenario 6.

- [X] T077 [US6] Add import confinement to `plugin/pkg/admission/containercheckpoint/admission.go` using `ReferenceWithinStore` from T019: data-model.md `ContainerCheckpoint.spec.source.archive.reference` must lie inside the named `CheckpointStore`'s registry and repository, or for an empty `storeName` under the default store's `<repository>/<namespace>/`; otherwise 403 `ImportReferenceNotAllowed`. Tests in `admission_test.go` including another namespace's path in the default store and prefix look-alikes
- [X] T078 [US6] Implement the import path in `pkg/controller/containercheckpoint/import.go` (research R16), called from `controller.go`: re-check confinement; fetch only the manifest with the store's credentials through the guarded client; reject per T019 parsing (`ImportManifestInvalid`), oversize layer (`ArchiveTooLarge`, limit `--container-checkpoint-max-archive-bytes`), blocked destination (`EndpointNotAllowed`); set `Completed`, data-model.md `ContainerCheckpoint.status.imported`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes` and the summary fields from sanitized annotations; event `Imported`; never assign a node, never add the cleanup finalizer. Tests in `pkg/controller/containercheckpoint/import_test.go`
- [X] T079 [US6] Integration test `test/integration/containercheckpoint/import_test.go` (spec US6 scenarios 1, 2, 4): digest-pinned import completes and is marked imported with no node assignment; tag-only reference is 422; reference outside the store is 403; oversize and multi-layer manifests fail; deleting the import leaves the artifact in the registry; download of the import verifies the digest; hostile annotation values are truncated and stripped in status
- [X] T080 [P] [US6] Extend `test/e2e_node/container_restore_test.go`: restore from an imported archive, and an imported archive recording more privilege than the Pod declares gives `RestoreSettingsMismatch` (spec US6 scenario 3)

**Checkpoint**: The cross-cluster / CI workflow works.

---

## Phase 9: User Story 7 - Move a preempted job to another node (Priority: P4)

**Goal**: An opted-in Job takes a Migration checkpoint when its Pod is being evicted; the container stops only after the archive is stored; the replacement Pod restores from it.

**Independent Test**: quickstart.md scenario 7 (needs `EvictionRequestAPI` too).

### Migration checkpoints

- [X] T081 [US7] Add the Migration check to `plugin/pkg/admission/containercheckpoint/admission.go`: CREATE with purpose `Migration` also requires `delete` on the source Pod for the requesting user; tests in `admission_test.go`
- [X] T082 [P] [US7] Roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `controller_policy.go`: `create` on `containercheckpoints/migration` for `edit`; the `system:controller:job-controller` additions in contracts/authorization.md; regenerate testdata
- [X] T083 [US7] Stop after upload in `pkg/kubelet/containercheckpoint/manager.go` and `pkg/kubelet/kuberuntime/kuberuntime_manager.go` (research R15): for `Migration`, after the push is confirmed kill the container immediately, suppress its restart for that Pod UID, and report `Completed` with data-model.md `ContainerCheckpoint.status.sourceStopped`; on any failure do not touch the container. Tests in `manager_test.go`: upload failure leaves the container running; opted-out Pod is not stopped
- [X] T084 [US7] Delete the Pod with a UID precondition in `pkg/controller/containercheckpoint/controller.go` once a `Migration` checkpoint is `Completed` with `sourceStopped`; never on `Failed`. Cases in `controller_test.go`

### Job hook

- [X] T085 [US7] Add `JobSpec.checkpointPolicy.onPreemption` per data-model.md `JobSpec.checkpointPolicy.onPreemption.containerName` and `JobSpec.checkpointPolicy.onPreemption.storeName` to `staging/src/k8s.io/api/batch/v1/types.go` and `pkg/apis/batch/types.go`; validate in `pkg/apis/batch/validation/validation.go` with tests; drop when the gate is off unless in use in `pkg/api/job/util.go` with tests; run `make update`
- [X] T086 [US7] Implement the hook in `pkg/controller/job/checkpoint_hook.go`, called from `pkg/controller/job/job_controller.go` (research R15): only when the policy is set and both `ContainerCheckpointAPI` and `EvictionRequestAPI` are on, add eviction responder `batch.kubernetes.io/job-checkpoint` to created Pods; on an `Eviction` for such a Pod create a `Migration` checkpoint owned by the Job, report progress, and finish the responder turn when the checkpoint is terminal; give the replacement Pod `restoreFrom` the newest `Completed` Migration checkpoint of this Job not yet used (by completion index for Indexed Jobs); on `Failed` or refused, replacement starts cold. Tests in `pkg/controller/job/checkpoint_hook_test.go`, including a Job without the policy (no behaviour change) and `PolicyNever`
- [X] T087 [US7] Integration test `test/integration/containercheckpoint/migration_test.go` (spec US7 scenarios 1–4): user without Pod delete permission gets 403; successful Migration sets `sourceStopped` and the Pod is deleted; failed upload leaves Pod and container; opted-in Job under an `EvictionRequest` produces an owned checkpoint and a replacement with `restoreFrom`; Job without the policy creates nothing; opted-out Pod in an opted-in Job is evicted as today
- [X] T088 [P] [US7] Cluster e2e `test/e2e/apps/job_checkpoint.go`: opted-in Job, eviction of its Pod, replacement on another node continues from captured progress (skip without a restore-capable runtime)

**Checkpoint**: All stories functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability, disable behaviour, and repository-wide verification

- [X] T089 [P] Controller-manager metrics (research R20, ALPHA, no namespace/name/URL labels): `pkg/controller/containercheckpoint/metrics/metrics.go` (`container_checkpoint_captures_total{purpose,result}`, `container_checkpoint_archive_size_bytes`) and `pkg/controller/checkpointstore/metrics/metrics.go` (`checkpoint_store_probe_total{scope,result}`), recorded from the controllers
- [X] T090 [P] Kubelet metrics in `pkg/kubelet/containercheckpoint/metrics.go`: `kubelet_container_checkpoint_capture_duration_seconds{purpose,result}`, `kubelet_container_restore_total{result}`, `kubelet_container_restore_duration_seconds{result}`, recorded from `manager.go` and `restore.go`
- [X] T091 [P] API server metric `apiserver_container_checkpoint_downloads_total{code}` in `pkg/registry/checkpoint/containercheckpoint/storage/metrics.go`, recorded from `archive.go`
- [X] T092 Integration test `test/integration/containercheckpoint/disabled_test.go` (FR-001, FR-002, SC-012, quickstart 8): with the gate off the group is absent from discovery and returns 404, bootstrap roles have no checkpoint rules, controllers and plugin are inert, `restoreFrom` and `checkpointPolicy` are dropped on create, stored objects cause no registry requests and nothing is deleted from the registry; the kubelet `/checkpoint/` endpoint and `nodes/checkpoint` authorization are unchanged (assert `pkg/kubelet/server/server.go` has no diff in behaviour through the existing tests in `pkg/kubelet/server/`)
- [X] T093 [P] Integration test `test/integration/containercheckpoint/audit_test.go` (FR-061): audit entries with the requesting user for create, patch, `retention` update, delete and `archive` GET
- [X] T094 [P] Integration test `test/integration/containercheckpoint/housekeeping_test.go` (quickstart 9, SC-010): TTL expiry removes object and artifact; with the registry down a deleted checkpoint keeps `deletionTimestamp` and `ArchiveCleanupFailed`, then disappears when it returns; events listed in contracts/rest-api.md "Events" are emitted with exactly those reasons
- [X] T095 Credential-leak sweep test in `test/integration/containercheckpoint/leak_test.go` (FR-027): run capture, probe-failure, download-failure and cleanup-failure paths with a marker password and token, then assert the marker is absent from every object status, event, metric output and captured component log
- [X] T096 Run `make update` then `make verify`; fix boilerplate, feature-gate list, API-rule exceptions (`api/api-rules/`), import restrictions (`staging/publishing/import-restrictions.yaml` for the new staging imports), and generated-file drift. No hand edits to generated files, no `go mod tidy`
- [X] T097 Run the commands in `specs/001-container-checkpoint-restore/quickstart.md` "Automated checks" and, where a capable runtime is available, the node e2e command; record which quickstart scenarios were exercised by automation and which (SC-002, SC-003, SC-011, restore against an unpatched runtime) were not

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every story. T015–T019 (registry, artifact) do not depend on T005–T014 and can start with Phase 1
- **US1 (Phase 3)**: needs Foundational
- **US2 (Phase 4)**: T046 and T047 need only Foundational; T048–T050 edit the US1 controller and kubelet manager, so need T026 and T033
- **US3 (Phase 5)**: needs Foundational; T051–T053, T055, T056 are independent of US1; the story's end-to-end tests need a `Completed` checkpoint, so US1
- **US4 (Phase 6)**: needs US1 (T024, T026, T030, T033, T036); T067's restore half needs T057 (US3) — if US3 is not done, do the capture half only
- **US5 (Phase 7)**: needs US1; independent of US3, US4, US6, US7
- **US6 (Phase 8)**: needs US1 and US4 (namespace stores); T080 needs US3
- **US7 (Phase 9)**: needs US1, US2 (opt-out is honoured before any stop) and US3 (replacement restores)
- **Polish (Phase 10)**: after the stories it covers; T089–T091 can follow the code they instrument

### Story completion order

```text
Setup → Foundational → US1 ─┬─► US2 ──────────────┐
                            ├─► US3 ──────────────┼─► US7
                            ├─► US4 ─► US6        │
                            └─► US5               │
                                         US3 ─────┘
```

### Within Each Story

- API and generated code (`make update`) before code that uses the generated clients
- Shared `pkg/checkpoint/*` helpers before their callers
- Controller and authorizer before kubelet behaviour that depends on assignment
- Unit tests land with their code; integration and e2e tasks close the story

### Shared files (do not run these in parallel)

- `plugin/pkg/admission/containercheckpoint/admission.go`: T020 → T072 → T077 → T081
- `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and testdata: T021 → T038 → T063 → T074 → T082
- `plugin/pkg/auth/authorizer/node/graph*.go`: T030 → T054 → T066
- `pkg/controller/containercheckpoint/controller.go`, `lifecycle.go`: T026 → T027 → T028 → T048 → T065 → T073 → T078 → T084
- `pkg/kubelet/containercheckpoint/manager.go`: T033 → T049 → T067 → T083
- `pkg/apis/core/validation/validation.go`: T046 → T052
- `staging/src/k8s.io/kubectl/pkg/describe/describe.go`: T041 → T069 → T075
- Any two tasks that run `make update` (T013, T023, T032, T051, T052, T085, T096)

### Parallel Opportunities

- Phase 1: T002, T003, T004 alongside T001
- Phase 2: T015–T019 (registry/artifact) in parallel with T005–T014 (API); T009, T011, T014 within the API track
- US1: T023, T031, T032, T038–T041 in parallel with the controller track (T024–T029); T043, T044 in parallel once the story code is in
- US3: T051, T053, T055, T056, T059 in parallel
- After US1, US2, US3, US4 and US5 can be staffed in parallel subject to the shared-file order above

---

## Parallel Example: User Story 1

```bash
# After Foundational, start these together (different files):
Task: "T023 controller configuration and flags in cmd/kube-controller-manager/app/options/"
Task: "T031 NodeRestriction limits in plugin/pkg/admission/noderestriction/admission.go"
Task: "T032 KubeletConfiguration.containerCheckpoint in pkg/kubelet/apis/config/"
Task: "T039 kubectl checkpoint create in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/create.go"
Task: "T040 kubectl checkpoint download in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go"

# Once capture and download are implemented:
Task: "T043 download integration test in test/integration/containercheckpoint/download_test.go"
Task: "T044 node scope integration test in test/integration/containercheckpoint/node_scope_test.go"
```

## Parallel Example: User Story 3

```bash
Task: "T051 CRI ContainerConfig.restore in staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto"
Task: "T053 entitlement in pkg/checkpoint/policy/entitlement.go"
Task: "T055 archive cache in pkg/kubelet/containercheckpoint/cache.go"
Task: "T056 settings comparison in pkg/kubelet/containercheckpoint/settings.go"
Task: "T059 node declared feature in staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpointapi/"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1 and Phase 2
2. Phase 3 (US1): capture and download against the default store
3. Phase 4 (US2): opt-out. The spec makes this a precondition for shipping capture, so the MVP is US1 **and** US2, not US1 alone
4. **Stop and validate**: quickstart scenarios 1 and 2, T092 for the gate-off behaviour of what exists so far

### Incremental Delivery

1. US3 (restore) — the main partner value; carries the CRI change that needs sig-node agreement (research R12), so raise it early
2. US4 (namespace stores) — can go before US3 if the CRI discussion stalls
3. US5 (forensic), then US6 (import)
4. US7 (migration and Job hook) last
5. Polish tasks T089–T095 as their subjects land; T096 and T097 before each change set is proposed

Each change set should match one of the delivery slices in plan.md and pass `make verify` on its own.

### Parallel Team Strategy

After Foundational: one person on the US1 controller track, one on the kubelet capture track, one on download and kubectl. After US1: US2, US3, US4 and US5 in parallel, respecting the shared-file order.

---

## Notes

- [P] = different files and no dependency on an unfinished task
- Field rules are not copied here; follow the data-model.md citation in each task
- Commit per task or per logical group. Commit and PR rules from `AGENTS.md`: disclose AI use in the PR, no `@mentions` or `fixes #` keywords and no `Co-authored-by:` in commit messages, squash review fixes into the commit they fix. The human author is responsible for what is submitted; see `CONTRIBUTING.md`
- The constitution file is the unfilled template; `AGENTS.md` was used as the binding guidance, as in plan.md

### Decisions taken while generating tasks (nobody was available to ask)

- **D1. Tests are included**, alongside implementation rather than test-first. plan.md has a testing strategy and `AGENTS.md` requires relevant tests; neither asks for TDD.
- **D2. The MVP is US1 plus US2.** Both are P1 and spec.md says capture must not ship without the opt-out.
- **D3. Nodes may read `ClusterCheckpointStore` objects (T030).** contracts/authorization.md denies nodes "clustercheckpointstores credentials" but does not say how a kubelet learns the default store's registry and repository for a push. The object carries no credentials, and its Secret stays unreadable by nodes, so read access to the object is the smallest grant that makes capture possible. Confirm with the sig-auth liaison; the alternative is for the controller to write the push target into the checkpoint's status, which needs a data-model change.
- **D4. The store controller is split across US1 and US4.** US1 cannot complete without a `Ready` default store, so the probe loop and `Ready` condition are in T024; the per-fault detail, namespace stores and their credentials are US4.
- **D5. All fields of the three kinds, and their validation, are in Foundational**, including the Forensic, import and sharing rules. Splitting one schema and one validation file across seven stories would make every story rewrite generated code. Behaviour stays in the stories.
- **D6. Purpose permissions are checked generically in the base admission plugin (T020)**, so a purpose nobody has been granted yet is refused from the first change set rather than being open until its story lands.
- **D7. TTL and archive cleanup are in US1**, because a captured checkpoint that can never be cleaned up is not a shippable increment (FR-049, FR-050, SC-010).
- **D8. Not turned into tasks**: SC-002, SC-003 and SC-011 (partner measurements, plan.md "Not automated"); user-facing documentation, which lives outside this repository; the **[confirm]** items in research.md (R2, R9, R10, R12, R14, R15), which are decisions for owners rather than work items.

### Implementation record (written by the implement step; nobody was available to ask)

**Verification run (T096, T097)**

- Generators: `hack/update-codegen.sh`, `hack/update-featuregates.sh`, `hack/update-openapi-spec.sh`, `hack/update-metrics-documentation-list.sh`, API fixtures under `staging/src/k8s.io/api/testdata/HEAD`, bootstrap-policy and kubelet-config fixtures. The whole of `make update` / `make verify` was not run in one go; the verifiers run individually and passing are: boilerplate (excluding Spec Kit's own `.specify/` scripts, which are not part of the change), gofmt, featuregates, test-featuregates, import-boss, import-aliases, api-groups, pkg-names, prerelease-lifecycle-tags, fieldname-docs, description, spelling, non-mutating-validation, metrics-naming, generated-stable-metrics, metrics-documentation-list. Not run: golangci-lint, typecheck for non-Linux platforms, vendor/licenses (no module was added), kube-api-linter.
- Unit tests: the packages listed in quickstart.md "Automated checks" pass, as do `pkg/api/testing`, `pkg/kubelet`, `pkg/controlplane/...`, `cmd/kube-apiserver/...`, `cmd/kube-controller-manager/...`, `test/declarative_validation/checkpoint/...`, kubectl `pkg/cmd/checkpoint` and `pkg/describe`, and `test/integration/etcd` `TestEtcdStoragePath`.
- Integration: `test/integration/containercheckpoint` passes (20 test functions) against a real API server, both controllers, an in-process TLS registry and the real kubelet capture manager and restorer driven by a fake runtime.
- Quickstart scenarios exercised by automation: 1, 2, 3 (entitlement, sharing, withdrawal, pending/missing checkpoint, settings mismatch through the fake runtime), 4, 5 (namespace deletion asserted through `deletecollection`, the namespace controller is not in the harness), 6, 7 (through the Job and evictionrequest controllers; the Pod's final removal is played by the test), 8, 9.
- Not exercised: every node and cluster e2e test (T045, T061, T062, T080, T088 compile and vet only; no cluster, CRIU, registry or restore-capable runtime was available), restore against a real runtime, SC-002, SC-003, SC-011.

**Decisions and deviations**

- The admission plugin reads Pods and stores with a client rather than informers, so an unserved alpha group cannot hold up API server readiness. For the same reason the node authorizer wires its checkpoint informers only when the group version is served (`BuildAuthorizer` gained a parameter).
- `checkpointstore-controller` has only `get` on Secrets, so a corrected Secret is noticed at the next periodic probe (60s by default), not immediately (T064).
- Nodes may `get/list/watch` `ClusterCheckpointStore` objects (Notes D3). Their Secret is never reachable by nodes.
- The cleanup finalizer is added when a capture is assigned, not at `Uploading`, so a checkpoint deleted mid-capture cannot orphan its archive. It is dropped without registry calls for never-assigned failures and imports.
- NodeRestriction lets a status write with an outdated resourceVersion through to storage, which answers 409; otherwise a kubelet racing the controller got 403 and gave up the capture.
- The containercheckpoint controller reads the Pod from the API server when it decides on a pending request, to avoid failing or assigning on a stale cache.
- The restore settings check cannot distinguish runtime-default from localhost seccomp profiles, compares the group ID only when the Pod sets `runAsGroup`, and compares mount destinations, not sources. The CRI contract is the second layer for these.
- Migration restart suppression covers regular containers; a restartable init container stopped for migration would be restarted until the controller deletes the Pod.
- A checkpoint handed to a replacement Job Pod counts as used only while that Pod exists.
- `kubectl checkpoint create --wait` polls once a second and `--timeout` defaults to 30m.
- Events outside the contract's list: the controller emits `ArchiveNotDeleted` when a node-reported archive reference lies outside the checkpoint's store, and the store controller emits an event on `Ready` transitions.
- The Pod validation allow-list for eviction responder names accepts `batch.kubernetes.io/job-checkpoint` when the gate is on.
- Open observation: `TestNodeScope` failed once in roughly 70 runs with a queued checkpoint staying `Pending`; it was not reproduced and the test now dumps state on failure.
