---

description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec defines an independent test per story, `AGENTS.md` (the plan's constitution gate) requires
relevant tests with every change, and research R21 fixes the testing strategy as binding. Decision recorded here
because nobody was available to confirm it: test tasks are written first within each story and must fail before the
implementation tasks that follow them. No trivial coverage-only tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Field constraints**: `data-model.md` is canonical. Tasks cite fields as `data-model.md` `Entity.field` and do not
restate the rules; where a task narrows a rule, the narrowing is stated explicitly.

**Generated code**: Never hand-edit `zz_generated.*`, `generated.pb.go`, CRI `api.pb.go`, clientsets/listers/informers/
applyconfigurations, OpenAPI, `api/discovery/*`, or `staging/src/k8s.io/api/testdata/HEAD/*`. Regenerate with
`make update` (or the specific `hack/update-*.sh`). Every new `.go` file carries the header from
`hack/boilerplate/boilerplate.go.txt`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Kubernetes monorepo at repository root. Versioned/public types in `staging/src/k8s.io/...`; internal code in
`pkg/`, `plugin/`, `cmd/`; tests next to code (`*_test.go`), integration in `test/integration/containercheckpoint/`,
node e2e in `test/e2e_node/`, cluster e2e in `test/e2e/node/`. Layout mirrors the `lifecycle.k8s.io` group
(`pkg/apis/lifecycle`, `pkg/registry/lifecycle`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and group registration scaffolding

- [X] T001 Add `ContainerCheckpointAPI` (Alpha 1.39, default off, dependency `ContainerCheckpoint`, owner sig-node, KEP 2008) to `pkg/features/kube_features.go` per contracts/configuration.md, then regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh`
- [X] T002 [P] Add `checkpoint.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`, add its group priority in `cmd/kube-apiserver/app/aggregator.go`, and add lint entries for the new group (mirroring `lifecycle.k8s.io`) in `hack/golangci.yaml`, `hack/golangci-hints.yaml` and `hack/kube-api-linter/exceptions.yaml` only where the linter requires them
- [X] T003 [P] Create the integration test package with `TestMain` using `framework.EtcdMain` in `test/integration/containercheckpoint/main_test.go`, plus a helper that starts kube-apiserver with `ContainerCheckpoint=true,ContainerCheckpointAPI=true` and `checkpoint.k8s.io/v1alpha1` enabled in `test/integration/containercheckpoint/util_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, validation, shared OCI/egress client, component config, admission/RBAC scaffolding

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and registration

- [X] T004 Define internal types for `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` (+ List types, `CheckpointPurpose`/`CheckpointPhase` enums, `CheckpointSource`, `PodContainerSource`, `ImportSource`, `LocalStoreReference`, `RestoreGrant`, `ArchiveStatus`, `CheckpointSummary`, `SecuritySettings`) with every field of `data-model.md` §1–3 and condition/finalizer/annotation name constants from `data-model.md` §1.2, "Finalizers" and "Labels / annotations consumed" in `pkg/apis/checkpoint/{doc.go,register.go,types.go}`
- [X] T005 [P] Define versioned types per the sketch in contracts/checkpoint-api.md (`+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, `+union` on source, `+listType=set` on `RestoreGrant.Namespaces`, `+listType=map`/`+listMapKey=type` on conditions, protobuf tags, `+k8s:enum` on `data-model.md` `ContainerCheckpoint.spec.purpose` and `ContainerCheckpoint.status.phase`) in `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}`
- [X] T006 Add v1alpha1 package with defaulting of `data-model.md` `ContainerCheckpoint.spec.purpose` (empty ⇒ `Diagnostic`) in `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go}` and scheme install in `pkg/apis/checkpoint/install/install.go`; register the install package in `pkg/controlplane/import_known_versions.go`
- [X] T007 Run `make update` (codegen, protobuf, clients, listers, informers, applyconfigurations, OpenAPI, discovery, API testdata fixtures) and commit only generated output; confirm `hack/verify-codegen.sh` and `hack/verify-api-groups.sh` pass

### Validation

- [X] T008 Implement create validation for ContainerCheckpoint covering `data-model.md` `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.import.reference` (syntactic only — scoping is US7), `ContainerCheckpoint.spec.storeRef.name`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.restoreGrant.namespaces`, `ContainerCheckpoint.spec.retentionPeriod` and `ContainerCheckpoint.spec.retainUntil` (including the exactly-one-of source rule and the purpose cross-field rules in the same table), with error texts from research R4 in `pkg/apis/checkpoint/validation/validation.go`
- [X] T009 Implement update validation in `pkg/apis/checkpoint/validation/validation.go`: spec immutable except `data-model.md` `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` and `ContainerCheckpoint.spec.restoreGrant.namespaces` on non-forensic objects; `ContainerCheckpoint.spec.retainUntil` changes rejected on the main resource (task-specific narrowing: only the `/retention` subresource may change it, added in US3); terminal `ContainerCheckpoint.status.phase` values never change on status update
- [X] T010 Implement store validation for `data-model.md` `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore.spec.credentialsSecretRef.namespace` and `ClusterCheckpointStore.spec.default` (field shape only; uniqueness of default is US5) in `pkg/apis/checkpoint/validation/validation.go`
- [X] T011 Table-test T008–T010 (every row of the data-model spec/store tables, valid and invalid, including `http://` endpoint, endpoint with path/userinfo, own namespace in restore grant, `storeRef` with `Forensic`, imports with non-`Diagnostic` purpose) in `pkg/apis/checkpoint/validation/validation_test.go`

### Registry (apiserver storage)

- [X] T012 [P] Implement ContainerCheckpoint strategy (namespaced; `PrepareForCreate` clears status; `PrepareForUpdate` keeps status; status strategy keeps spec/metadata finalizers; `GetAttrs`/field selectors `metadata.name`, `metadata.namespace`, `status.nodeName`, `spec.purpose`; warnings none) and storage with `status` subresource, short name `ccp`, table convertor in `pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go}`
- [X] T013 [P] Implement CheckpointStore strategy and storage with `status` subresource, short name `cps` in `pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}`
- [X] T014 [P] Implement ClusterCheckpointStore strategy (cluster-scoped) and storage with `status` subresource, short name `ccps` in `pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}`
- [X] T015 Add `RESTStorageProvider` for `checkpoint.k8s.io/v1alpha1` (resources only served when `ContainerCheckpointAPI` is enabled; group version disabled by default) in `pkg/registry/checkpoint/rest/storage_checkpoint.go`, register it in `pkg/controlplane/instance.go`, and add the group to `pkg/kubeapiserver/default_storage_factory_builder.go` alpha resources
- [X] T016 [P] Add printer columns (ContainerCheckpoint: Purpose, Pod, Container, Phase, Node, Size, Age; stores: Endpoint, Repository, Ready, Age; cluster store adds Default) in `pkg/printers/internalversion/printers.go` with cases in `pkg/printers/internalversion/printers_test.go`
- [X] T017 [P] Strategy tests (status/spec separation, field selectors, terminal phase immutability) in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go`, `pkg/registry/checkpoint/checkpointstore/strategy_test.go`, `pkg/registry/checkpoint/clustercheckpointstore/strategy_test.go`
- [X] T018 Add storage-path entries for the three resources in `test/integration/etcd/data.go`

### Shared OCI registry client with SSRF guard (`pkg/checkpoint/registry`, research R14)

- [X] T019 [P] Implement the egress-guarded transport (resolved-IP check in `net.Dialer.Control` for loopback, link-local incl. `169.254.169.254`/`fd00:ec2::254`, unspecified, multicast, deny CIDRs, overridden by allow CIDRs; HTTPS-only `CheckRedirect` that re-applies the guard and drops `Authorization` on host change; env proxies ignored unless `ProxyURL` set; CA bundle from `data-model.md` `CheckpointStore.spec.caBundle` or system roots; `EndpointNotAllowed` error type naming the refused address) in `pkg/checkpoint/registry/egress.go`
- [X] T020 [P] Implement credential redaction (`Authorization`, `token`, `access_token`, `refresh_token`, `password`, and every credential string from the store Secret) and the 1 KiB body excerpt helper in `pkg/checkpoint/registry/redact.go`
- [X] T021 Implement Docker token-spec auth (ping challenge, bearer realm through the egress guard so realm URLs are checked too, basic fallback, dockerconfigjson parsing for `data-model.md` `CheckpointStore.spec.credentialsSecretRef.name`) in `pkg/checkpoint/registry/auth.go`
- [X] T022 Implement minimal OCI distribution v2 client (ping, manifest get/put/delete, chunked blob upload PATCH+PUT, streaming blob get, upload-session start/cancel) with typed errors carrying URL, HTTP status and redacted body excerpt in `pkg/checkpoint/registry/client.go`
- [X] T023 Implement archive helpers per contracts/archive-format.md: build/parse the OCI 1.1 manifest (artifact type, empty config, single layer; import media-type relaxations), repository/tag layout per research R8, a tar reader that rejects absolute/`..`/device/escaping-link entries and extracts `config.dump`/`spec.dump` (1 MiB cap each) and `pstree.img` process count into a summary matching `data-model.md` `ContainerCheckpoint.status.summary.securitySettings`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.imageDigest`, `ContainerCheckpoint.status.summary.runtime` and `ContainerCheckpoint.status.summary.processCount` in `pkg/checkpoint/registry/archive.go`
- [X] T024 [P] Tests for egress guard using `httptest` TLS servers and fake resolvers (DNS rebinding, redirect to metadata IP, realm URL to loopback, allowlist override, cross-host redirect drops credentials) in `pkg/checkpoint/registry/egress_test.go`
- [X] T025 [P] Tests for client/auth against an in-process registry fake (push, pull, delete, token flow, 401/403/HTML responses) in `pkg/checkpoint/registry/client_test.go` and `pkg/checkpoint/registry/auth_test.go`
- [X] T026 [P] Tests for redaction and archive parsing (malicious tar entries, oversize members, wrong artifact type) in `pkg/checkpoint/registry/redact_test.go` and `pkg/checkpoint/registry/archive_test.go`

### Archive streaming helper (shared by US3 and US8)

- [X] T027 Implement a `rest.Connecter`-style streaming handler factory (like `pods/log`) that resolves the store from `data-model.md` `ContainerCheckpoint.status.archive.store`, pulls the layer named by `ContainerCheckpoint.status.archive.digest` with the store credentials through `pkg/checkpoint/registry`, sets `Content-Length` and `X-Checkpoint-Digest`, returns `409` when `ContainerCheckpoint.status.phase` ≠ `Completed`, `502` with store/URL/status on store errors, and aborts on digest mismatch; parameterized by an "accepts forensic" predicate, not yet registered as a subresource, in `pkg/registry/checkpoint/containercheckpoint/archive.go` with tests in `pkg/registry/checkpoint/containercheckpoint/archive_test.go`

### Component configuration

- [X] T028 [P] Add `ContainerCheckpointControllerConfiguration` and `CheckpointStoreEgressConfiguration` per contracts/configuration.md in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, internal types in `pkg/controller/containercheckpoint/config/types.go`, defaults (5, 2, 60s min 10s, 10s, 168h, 2160h, 64Gi, 30m) in `pkg/controller/containercheckpoint/config/v1alpha1/defaults.go`, conversion in `pkg/controller/containercheckpoint/config/v1alpha1/conversion.go`, wired into `KubeControllerManagerConfiguration` (`pkg/controller/apis/config/types.go`, `pkg/controller/apis/config/v1alpha1/`), then `make update`
- [X] T029 [P] Add KCM flags (`--checkpoint-store-probe-interval`, `--checkpoint-default-ttl`, `--checkpoint-default-forensic-retention`, `--checkpoint-max-archive-size`, `--checkpoint-capture-deadline`, `--checkpoint-forensic-store`, `--checkpoint-store-egress-allow-cidrs`, `--checkpoint-store-egress-deny-cidrs`, `--checkpoint-store-proxy-url`) with validation in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go`, registered in `cmd/kube-controller-manager/app/options/options.go`, tests in `cmd/kube-controller-manager/app/options/options_test.go` (depends on T028)
- [X] T030 [P] Add kube-apiserver flags `--checkpoint-store-egress-allow-cidrs`, `--checkpoint-store-egress-deny-cidrs`, `--checkpoint-store-proxy-url` (default deny includes `--service-cluster-ip-range`) in `pkg/kubeapiserver/options/checkpoint.go`, wired into server options and passed to the registry storage of T015/T027
- [X] T031 [P] Add `KubeletConfiguration.checkpointRestore` (`enabled *bool` default true, `storeEgress`) in `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, internal `pkg/kubelet/apis/config/types.go`, defaults in `pkg/kubelet/apis/config/v1beta1/defaults.go`, validation (CIDR parsing, proxy must be https, field gated) in `pkg/kubelet/apis/config/validation/validation.go` with tests in `pkg/kubelet/apis/config/validation/validation_test.go`; `make update`

### Admission and RBAC scaffolding

- [X] T032 Create the `ContainerCheckpoint` admission plugin skeleton (validating; handles `containercheckpoints`, `clustercheckpointstores`, `pods` CREATE/UPDATE/DELETE; no-op when the gate is off; listers for checkpoints, stores, cluster stores, pods; authorizer injected) in `plugin/pkg/admission/containercheckpoint/admission.go`, registered and enabled by default in `pkg/kubeapiserver/options/plugins.go`
- [X] T033 Add default roles per the table in contracts/authorization.md (`view`/`edit`/`admin` aggregation incl. custom verbs `capture`, `migrate`, `archive` get; `checkpoint-responder` ClusterRole with `forensic`, `/forensicarchive`, `/retention`, pods get) gated on the feature in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; add `system:controller:containercheckpoint-controller`, `system:controller:checkpointstore-controller` and the `migrate`/checkpoint verbs on `system:controller:job` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`; regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*-featuregates.yaml` via the package's update test

**Checkpoint**: API served with the gate on, objects validate and persist, shared client tested — user stories can begin

---

## Phase 3: User Story 1 - Capture a running container through the API (Priority: P1) 🎯 MVP

**Goal**: A namespace `edit` user creates a `Diagnostic` checkpoint; the controller queues and assigns it; the kubelet captures, uploads to the default `ClusterCheckpointStore` and reports status; the container keeps running.

**Independent Test**: With only a default `ClusterCheckpointStore`, as an `edit` user with no node permissions, create a checkpoint of a running container; it reaches `Completed`, `status.archive`/`summary` are set, restart count unchanged, archive exists at `<repository>/<ns>/<name>:<uid8>`, and `/var/lib/kubelet/checkpoints/` is empty (quickstart 3.1–3.3).

### Tests for User Story 1 ⚠️

- [X] T034 [P] [US1] Admission tests: `Diagnostic` create requires `capture`, `Migration` requires `migrate`, `Forensic` requires `forensic` (error text from contracts/authorization.md) in `plugin/pkg/admission/containercheckpoint/admission_test.go`
- [X] T035 [P] [US1] Node authorizer tests: kubelet may get/update-status a checkpoint only while `status.nodeName` is itself and phase non-terminal, may get the resolved store and its Secret, may list/watch checkpoints only with `status.nodeName=<self>` in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go` and `plugin/pkg/auth/authorizer/node/graph_test.go`
- [X] T036 [P] [US1] NodeRestriction tests for every rule in contracts/authorization.md §NodeRestriction (foreign node, changed controller-owned fields, illegal phase transitions, main-resource writes) in `plugin/pkg/admission/noderestriction/admission_test.go`
- [X] T037 [P] [US1] Controller tests: oldest-first assignment per (podUID, container) with `Queued` condition, `PodNotRunning`, `ContainerNotFound` (regular/init/ephemeral lookup), `NoDefaultStore`, deadline → `PodGone`/`NodeLost`/`CaptureDeadlineExceeded` in `pkg/controller/containercheckpoint/controller_test.go` and `pkg/controller/containercheckpoint/queue_test.go`
- [X] T038 [P] [US1] Kubelet capture worker tests with fake CRI and in-process registry fake: Pod UID mismatch fails, `ArchiveTooLarge` removes file and uploads nothing, upload failure removes file, success sets archive/summary/Completed, orphan files removed on start in `pkg/kubelet/checkpointrestore/capture_test.go`
- [X] T039 [P] [US1] Integration test with fake kubelet: `edit` user captures without node permissions, queueing order, cross-namespace Pod impossible (strict decoding rejects `source.pod.namespace`), `view` cannot create in `test/integration/containercheckpoint/capture_test.go`
- [X] T040 [P] [US1] Node e2e: capture via the API to a local HTTPS registry, container keeps running, no file left on node, extending `test/e2e_node/checkpoint_container.go`

### Implementation for User Story 1

- [X] T041 [US1] Implement purpose → custom-verb authorization on ContainerCheckpoint CREATE (`capture`/`migrate`/`forensic` against `data-model.md` `ContainerCheckpoint.spec.purpose`; imports need `capture`) via the injected authorizer with actionable messages in `plugin/pkg/admission/containercheckpoint/admission.go`
- [X] T042 [P] [US1] Add vertex types `containerCheckpoint`, `checkpointStore`, `clusterCheckpointStore` and edges `containerCheckpoint → node` (from `data-model.md` `ContainerCheckpoint.status.nodeName`, non-terminal `ContainerCheckpoint.status.phase`), `store → containerCheckpoint` (from `ContainerCheckpoint.status.archive.store`), `secret → store` (from `CheckpointStore.spec.credentialsSecretRef.name` / `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`) in `plugin/pkg/auth/authorizer/node/graph.go`, informer handlers in `plugin/pkg/auth/authorizer/node/graph_populator.go`, and authorization of get/update-status/field-selector list-watch in `plugin/pkg/auth/authorizer/node/node_authorizer.go`
- [X] T043 [P] [US1] Add `containercheckpoints/status` rules for `system:node:<n>` in `plugin/pkg/admission/noderestriction/admission.go`: object must be assigned to the node via `data-model.md` `ContainerCheckpoint.status.nodeName`; unchanged `ContainerCheckpoint.status.sourcePodUID`, `ContainerCheckpoint.status.maxArchiveSizeBytes`, `ContainerCheckpoint.status.archive.store`, `ContainerCheckpoint.status.archive.origin` and all spec; `ContainerCheckpoint.status.phase` transitions limited to the kubelet writer set; no main-resource create/update/delete
- [X] T044 [US1] Implement the controller (informers for checkpoints, pods, nodes, stores; rate-limited workqueue; `ConcurrentSyncs`) in `pkg/controller/containercheckpoint/controller.go`
- [X] T045 [US1] Implement queueing/assignment in `pkg/controller/containercheckpoint/queue.go`: validate Pod `Running` and container exists (`PodNotRunning`/`ContainerNotFound` naming Pod and container), resolve store (empty `data-model.md` `ContainerCheckpoint.spec.storeRef.name` ⇒ default `ClusterCheckpointStore`, else `NoDefaultStore`), assign head-of-queue per (podUID, container) by setting `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.sourcePodUID`, `ContainerCheckpoint.status.maxArchiveSizeBytes` (from `MaxArchiveSize`), `ContainerCheckpoint.status.archive.store` and `ContainerCheckpoint.status.archive.origin=Captured`; others get `Queued=True` in `ContainerCheckpoint.status.conditions`
- [X] T046 [US1] Implement capture deadline handling (`PodGone`/`NodeLost`/`CaptureDeadlineExceeded` per research R13) and `CaptureFailed` Events in `pkg/controller/containercheckpoint/controller.go`
- [X] T047 [P] [US1] Register `checkpoint_captures_total{purpose,result}` (controller failures before assignment) in `pkg/controller/containercheckpoint/metrics.go` per contracts/observability.md
- [X] T048 [US1] Wire `containercheckpoint-controller` (gated) in `cmd/kube-controller-manager/app/checkpoint.go` and `cmd/kube-controller-manager/app/controller_descriptor.go`, add the name to `cmd/kube-controller-manager/names/controller_names.go`
- [X] T049 [P] [US1] Implement store resolution and credentials for the kubelet (get store named by `data-model.md` `ContainerCheckpoint.status.archive.store` and its Secret via node-authorized gets; build `pkg/checkpoint/registry` client with `checkpointRestore.storeEgress`) and push of the manifest/layer at the research R8 path in `pkg/kubelet/checkpointrestore/archive.go`
- [X] T050 [US1] Implement the capture worker in `pkg/kubelet/checkpointrestore/capture.go`: watch checkpoints with field selector `status.nodeName=<self>`; for `Pending` ones re-read the Pod from the apiserver and check UID against `data-model.md` `ContainerCheckpoint.status.sourcePodUID`; set `Capturing`; CRI `CheckpointContainer` into `<root-dir>/checkpoints/<ns>_<name>_<uid>.tar` (0600); enforce `ContainerCheckpoint.status.maxArchiveSizeBytes` (`ArchiveTooLarge`); compute digest/summary via T023; set `Uploading`; push via T049; set `Completed` with `ContainerCheckpoint.status.capturedAt`, `ContainerCheckpoint.status.completedAt`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes` and `ContainerCheckpoint.status.summary`; delete the local file in every outcome; remove orphan files on start; Events `Captured`, `Uploaded`, `CaptureFailed`
- [X] T051 [P] [US1] Register kubelet metrics `checkpoint_captures_total`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_bytes` in `pkg/kubelet/checkpointrestore/metrics.go` per contracts/observability.md
- [X] T052 [US1] Start the capture worker when `ContainerCheckpointAPI` is enabled in `pkg/kubelet/kubelet.go`
- [X] T053 [US1] Implement `kubectl alpha checkpoint POD [-c] [--name] [--wait] [--timeout] [-o]` (default-container resolution like `kubectl exec`, phase printing, non-zero exit with condition reason on `Failed`, API-not-enabled error from contracts/kubectl.md) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/alpha.go`, tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: User Story 1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Restore a checkpoint into a new Pod (Priority: P1)

**Goal**: `containers[].restoreFrom` restores a `Completed` checkpoint on any node, with cross-namespace restore only via an explicit grant and never with more privilege than the Pod declares.

**Independent Test**: Capture an in-memory counter, create a 3-replica Deployment restoring from it; each replica continues from the captured value. A `team-b` Pod referencing an ungranted `team-a` checkpoint is rejected at creation; a Pod declaring fewer privileges than the archive waits with `RestoreSettingsExceedPod` (quickstart 3.4–3.6).

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Core validation tests (`restoreFrom` forbidden in init/ephemeral containers, name required, namespace DNS label) in `pkg/apis/core/validation/validation_test.go`, and gate-off drop / in-use preservation tests in `pkg/api/pod/util_test.go`
- [X] T055 [P] [US2] Admission tests for Pod CREATE: same-ns missing checkpoint admitted; cross-ns requires existing, non-forensic, granted; missing and ungranted give the identical message; forensic rejected in both cases; namespace defaulting in `plugin/pkg/admission/containercheckpoint/admission_test.go`
- [X] T056 [P] [US2] Node authorizer tests for `containerCheckpoint → pod` edge: added only when permitted and non-forensic, removed on grant withdrawal in `plugin/pkg/auth/authorizer/node/graph_test.go`
- [X] T057 [P] [US2] Comparator table tests for every row of research R10 (exceed vs differ vs equal, runtime-default mount allowlist per runtime) in `pkg/kubelet/checkpointrestore/compare_test.go`
- [X] T058 [P] [US2] Cache tests (temp+verify+rename, digest mismatch discarded, singleflight de-dup, LRU GC skips archives used by running Pods) in `pkg/kubelet/checkpointrestore/cache_test.go`
- [X] T059 [P] [US2] Restore flow tests (`CheckpointNotReady`, `RestoreNotPermitted`, `RestoreDisabledOnNode`, `RuntimeUnsupported`, `RestoreSettingsExceedPod`, `RestoreFailed` with no cold start, `Restored`/`RestoreSettingsDiffer` Events) in `pkg/kubelet/checkpointrestore/restore_test.go` and `pkg/kubelet/kuberuntime/kuberuntime_container_test.go`
- [X] T060 [P] [US2] Integration test: grant add/remove, Pod created by a Deployment controller in an ungranted namespace is rejected, `restoreGrant` editable by `edit` in the source namespace only in `test/integration/containercheckpoint/restore_grant_test.go`
- [X] T061 [P] [US2] Node e2e: capture → restore on the same node, settings exceed/differ, `checkpointRestore.enabled: false`, cached second restore in `test/e2e_node/checkpoint_restore_test.go`

### Implementation for User Story 2

- [X] T062 [US2] Add `Container.RestoreFrom` (`ContainerRestoreSource`, `ContainerCheckpointReference`) per contracts/checkpoint-api.md and `data-model.md` `restoreFrom.checkpoint.name` / `restoreFrom.checkpoint.namespace` with `+featureGate=ContainerCheckpointAPI` in `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`; run `make update`
- [X] T063 [US2] Validate `data-model.md` `restoreFrom.checkpoint.name` and `restoreFrom.checkpoint.namespace` and the containers-only placement in `pkg/apis/core/validation/validation.go`
- [X] T064 [US2] Drop `restoreFrom` on create when the gate is off unless in use on the old object in `pkg/api/pod/util.go`
- [X] T065 [US2] Implement Pod CREATE restore checks in `plugin/pkg/admission/containercheckpoint/admission.go`: default empty `data-model.md` `restoreFrom.checkpoint.namespace` to the Pod's namespace; for cross-namespace references require the checkpoint to exist, be non-forensic and list the Pod namespace in `ContainerCheckpoint.spec.restoreGrant.namespaces`, using the single non-distinguishing message from research R5; reject any forensic reference
- [X] T066 [P] [US2] Add `containerCheckpoint → pod` edges for Pods bound to the node whose `restoreFrom` is permitted (same ns or `data-model.md` `ContainerCheckpoint.spec.restoreGrant.namespaces`) and non-forensic, recomputed on checkpoint updates in `plugin/pkg/auth/authorizer/node/graph.go` and `plugin/pkg/auth/authorizer/node/graph_populator.go`
- [X] T067 [P] [US2] Add `RuntimeFeatures.container_restore` and `ContainerConfig.restore` (`ContainerRestoreConfig.archive_path`) per contracts/cri.md in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`; regenerate `api.pb.go` with `make update`
- [X] T068 [US2] Implement both CRI fields in `staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go` and `pkg/kubelet/container/testing/fake_runtime.go` (depends on T067)
- [X] T069 [P] [US2] Implement the settings comparator (archive `spec.dump` vs generated CRI `ContainerConfig`, every dimension and rule of research R10, runtime-default mount allowlist, returns offending and differing settings with human-readable descriptions) in `pkg/kubelet/checkpointrestore/compare.go`
- [X] T070 [P] [US2] Implement the digest-addressed archive cache `<root-dir>/checkpoint-cache/sha256/<digest>.tar` (pull via T049 client, verify against `data-model.md` `ContainerCheckpoint.status.archive.digest`, singleflight, LRU eviction excluding archives used by running Pods) in `pkg/kubelet/checkpointrestore/cache.go`, and include it in disk GC in `pkg/kubelet/images/image_gc_manager.go`
- [X] T071 [US2] Implement restore preparation in `pkg/kubelet/checkpointrestore/restore.go`: get the referenced checkpoint (wait `CheckpointNotReady` unless `data-model.md` `ContainerCheckpoint.status.phase` is `Completed`), re-check the grant (`RestoreNotPermitted`), check `checkpointRestore.enabled` and `RuntimeFeatures.container_restore`, fetch via cache, compare via T069, emit `Restored`/`RestoreFailed`/`RestoreSettingsDiffer`/`RestoreSettingsExceedPod` Events with messages from contracts/observability.md
- [X] T072 [US2] Set `ContainerConfig.restore.archive_path` for containers with `restoreFrom`, map failures to waiting reasons `CheckpointNotReady`/`RestoreNotPermitted`/`RestoreSettingsExceedPod`/`RestoreFailed`, restore on every (re)start (research R17) and never fall back to the image entrypoint in `pkg/kubelet/kuberuntime/kuberuntime_container.go`
- [X] T073 [P] [US2] Register `checkpoint_restores_total{result}` and `checkpoint_restore_duration_seconds{cached}` in `pkg/kubelet/checkpointrestore/metrics.go`
- [X] T074 [US2] Wire the restore preparer and cache GC into the kubelet when the gate is on in `pkg/kubelet/kubelet.go`
- [X] T075 [US2] Add `--grant-restore NS[,NS…]` (sets `data-model.md` `ContainerCheckpoint.spec.restoreGrant.namespaces`) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: User Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - Forensic capture without node access (Priority: P1)

**Goal**: Responders capture `Forensic` checkpoints into the operator forensic store, held unchanged until `retainUntil`; namespace roles cannot delete, shorten, alter, download or restore them.

**Independent Test**: As `checkpoint-responder` with no node or namespace role, capture a container; as the namespace `admin`, delete / remove finalizer / shorten `retainUntil` / GET `/archive` and `/forensicarchive` — all fail; responder GET of `/forensicarchive` streams with matching digest; after `retainUntil` the hold is released (quickstart 3.7–3.10).

### Tests for User Story 3 ⚠️

- [X] T076 [P] [US3] Strategy tests: finalizer added on create, removal rejected before `retainUntil`, any spec change rejected on forensic objects in `pkg/registry/checkpoint/containercheckpoint/strategy_test.go`
- [X] T077 [P] [US3] Retention subresource tests (non-forensic → 400, earlier without `release` → 403, extension allowed, setting from empty counts as extension) in `pkg/registry/checkpoint/containercheckpoint/retention_test.go`
- [X] T078 [P] [US3] Admission tests: DELETE and deletecollection of held forensic checkpoints rejected with the hold message in `plugin/pkg/admission/containercheckpoint/admission_test.go`
- [X] T079 [P] [US3] Controller tests: forensic store selection (`forensicStoreName` → default → `NoForensicStore`), `retainUntil` computation and never-lowered rule, `ForensicHold` condition, finalizer removal after expiry, TTL never applied in `pkg/controller/containercheckpoint/hold_test.go`
- [X] T080 [P] [US3] Integration RBAC matrix for forensic objects (view/edit/admin/responder × create per purpose, `/archive`, `/forensicarchive`, `/retention`, delete, finalizer patch) and namespace deletion staying `Terminating` while held in `test/integration/containercheckpoint/forensic_test.go`

### Implementation for User Story 3

- [X] T081 [US3] In `pkg/registry/checkpoint/containercheckpoint/strategy.go`, add finalizer `checkpoint.k8s.io/forensic-hold` in `PrepareForCreate` for `data-model.md` `ContainerCheckpoint.spec.purpose=Forensic`, and in update validation reject its removal while `ContainerCheckpoint.spec.retainUntil` is unset or in the future (message from contracts/authorization.md)
- [X] T082 [US3] Implement the `retention` subresource (copies only `data-model.md` `ContainerCheckpoint.spec.retainUntil`; non-forensic → 400; shortening requires the `release` verb via authorizer → 403) in `pkg/registry/checkpoint/containercheckpoint/retention.go` and register it in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go`
- [X] T083 [US3] Register the `forensicarchive` subresource using T027 with a forensic-only predicate (wrong kind → 403 naming `archive`) in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go`
- [X] T084 [US3] Reject DELETE/deletecollection of forensic checkpoints until `data-model.md` `ContainerCheckpoint.spec.retainUntil` has passed in `plugin/pkg/admission/containercheckpoint/admission.go`
- [X] T085 [US3] Implement forensic store selection per research R4 in `pkg/controller/containercheckpoint/queue.go` (sets `data-model.md` `ContainerCheckpoint.status.archive.store`; fails `NoForensicStore`)
- [X] T086 [US3] Implement the hold reconciler in `pkg/controller/containercheckpoint/hold.go`: on completion set `data-model.md` `ContainerCheckpoint.spec.retainUntil` = max(existing, `ContainerCheckpoint.status.capturedAt` + (`ContainerCheckpoint.spec.retentionPeriod` or `DefaultForensicRetention`)) via `/retention`; maintain `ForensicHold` in `ContainerCheckpoint.status.conditions`; requeue at `retainUntil` and then remove the finalizer
- [X] T087 [US3] Add `--forensic` and `--retain DURATION` (Go duration or `Nd`; sets `data-model.md` `ContainerCheckpoint.spec.retentionPeriod`; mutually exclusive with `--migrate`, `--store`, `--ttl`, `--grant-restore`) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: Forensic capture, hold and responder download work; US2's admission rejects restoring forensic checkpoints (US3#5 requires US2)

---

## Phase 6: User Story 4 - Opt-out workloads are never captured (Priority: P1)

**Goal**: Pods annotated `checkpoint.k8s.io/policy: Never` are never captured, for any purpose or requester.

**Independent Test**: Annotate a Pod; attempt `Diagnostic`, `Migration`, `Forensic` as every persona and via the Job hook; all fail with `PolicyNever`; registry and node checkpoint dir unchanged (quickstart 3.11).

### Tests for User Story 4 ⚠️

- [X] T088 [P] [US4] Admission tests: create rejected for every purpose when the source Pod is annotated in `plugin/pkg/admission/containercheckpoint/admission_test.go`
- [X] T089 [P] [US4] Controller test: annotation added after create → `Failed`/`PolicyNever` before assignment in `pkg/controller/containercheckpoint/queue_test.go`
- [X] T090 [P] [US4] Kubelet test: annotation added after assignment → re-read Pod fails `PolicyNever`, CRI `CheckpointContainer` never called in `pkg/kubelet/checkpointrestore/capture_test.go`
- [X] T091 [P] [US4] Integration test across purposes and personas (edit, responder, job controller SA) in `test/integration/containercheckpoint/policy_never_test.go`

### Implementation for User Story 4

- [X] T092 [US4] Reject ContainerCheckpoint CREATE whose `data-model.md` `ContainerCheckpoint.spec.source.pod.name` Pod carries `checkpoint.k8s.io/policy: Never` (message from contracts/authorization.md) in `plugin/pkg/admission/containercheckpoint/admission.go`
- [X] T093 [US4] Fail with `PolicyNever` when the annotation is present at reconcile time, before assigning a node, in `pkg/controller/containercheckpoint/queue.go`
- [X] T094 [US4] Check the annotation on the freshly re-read Pod immediately before CRI `CheckpointContainer` and fail with `PolicyNever` without writing any file in `pkg/kubelet/checkpointrestore/capture.go`

**Checkpoint**: Opt-out enforced at admission, controller and node

---

## Phase 7: User Story 5 - Bring your own registry with self-service troubleshooting (Priority: P2)

**Goal**: Namespace `CheckpointStore`s with probed `Ready` status that names the failing URL, status and redacted body excerpt; checkpoints can target them.

**Independent Test**: Create stores with wrong password, SSO HTML endpoint, unreachable host, metadata IP and a correct config; each shows the expected `Ready` reason/message within 90 s; fixing the password flips to `Ready=True` (quickstart 3.12).

### Tests for User Story 5 ⚠️

- [X] T095 [P] [US5] Probe tests for every Ready reason (`Probed`, `AuthFailed`, `Unreachable`, `TLSError`, `PushDenied`, `EndpointNotAllowed`, `InvalidResponse`, `ProxyError`, `CredentialsNotFound`) with message content and redaction, 10 s timeout in `pkg/controller/checkpointstore/probe_test.go`
- [X] T096 [P] [US5] Store controller tests: probe on create and spec change, interval requeue, `MultipleDefaults` on racing default cluster stores in `pkg/controller/checkpointstore/controller_test.go`
- [X] T097 [P] [US5] Admission tests: `storeRef` to a missing namespace store rejected; second default `ClusterCheckpointStore` rejected in `plugin/pkg/admission/containercheckpoint/admission_test.go`
- [X] T098 [P] [US5] Integration test: `admin` can manage stores, `edit` cannot; capture into a namespace store uses its credentials and repository in `test/integration/containercheckpoint/store_test.go`

### Implementation for User Story 5

- [X] T099 [P] [US5] Implement the probe (ping → token → start upload session in repository → cancel; 10 s total; map errors to `data-model.md` `CheckpointStore.status.conditions` Ready reasons with URL, HTTP status and ≤ 1 KiB redacted body) in `pkg/controller/checkpointstore/probe.go`
- [X] T100 [US5] Implement the store controller for both kinds (probe on create/spec change and every `StoreProbeInterval`; write `data-model.md` `CheckpointStore.status.conditions` and `CheckpointStore.status.lastProbeTime`; `MultipleDefaults` when more than one `ClusterCheckpointStore.spec.default` is true) in `pkg/controller/checkpointstore/controller.go`
- [X] T101 [P] [US5] Register `checkpoint_store_probe_total{result}` in `pkg/controller/checkpointstore/metrics.go`
- [X] T102 [US5] Wire `checkpointstore-controller` (gated) in `cmd/kube-controller-manager/app/checkpoint.go`, `cmd/kube-controller-manager/app/controller_descriptor.go` and `cmd/kube-controller-manager/names/controller_names.go`
- [X] T103 [US5] In `plugin/pkg/admission/containercheckpoint/admission.go`, reject ContainerCheckpoint CREATE when `data-model.md` `ContainerCheckpoint.spec.storeRef.name` is not a `CheckpointStore` in the namespace, and ClusterCheckpointStore CREATE/UPDATE that would make a second `ClusterCheckpointStore.spec.default` true (messages from contracts/authorization.md)
- [X] T104 [US5] Resolve a non-empty `data-model.md` `ContainerCheckpoint.spec.storeRef.name` into `ContainerCheckpoint.status.archive.store` (or fail `StoreNotFound`) in `pkg/controller/containercheckpoint/queue.go`; capture proceeds even if the store is `Ready=False`
- [X] T105 [US5] Add `--store NAME` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: Stores self-diagnose; captures can target namespace stores

---

## Phase 8: User Story 6 - Migrate a preempted Job (Priority: P2)

**Goal**: Opted-in Jobs checkpoint on eviction, stop only after upload, and resume in the replacement Pod; `kubectl alpha checkpoint --migrate` does the same manually.

**Independent Test**: Run a Job annotated `checkpoint.k8s.io/migrate-on-eviction: trainer` with an in-memory counter, create an `EvictionRequest` for its Pod; the replacement Pod on another node continues the counter (quickstart 3.13). Requires US1 and US2.

### Tests for User Story 6 ⚠️

- [X] T106 [P] [US6] Kubelet tests: `Migration` stops the container (reason `CheckpointMigrated`) and adds `DisruptionTarget` only after `Completed`; upload failure leaves it running in `pkg/kubelet/checkpointrestore/capture_test.go`
- [X] T107 [P] [US6] Job controller tests: responder added to opted-in Pods only when both gates are on; eviction creates a `Migration` checkpoint; success → replacement Pod with `restoreFrom`; failure/deadline → cold replacement; `policy: Never` skipped; `CheckpointMigration` failures not counted against `backoffLimit` in `pkg/controller/job/checkpoint_migration_test.go`
- [X] T108 [P] [US6] NodeRestriction test: Pod status `DisruptionTarget` reason `CheckpointMigration` allowed in `plugin/pkg/admission/noderestriction/admission_test.go`

### Implementation for User Story 6

- [X] T109 [US6] After a `Migration` checkpoint reaches `Completed`, kill the container with reason `CheckpointMigrated` and add Pod condition `DisruptionTarget` reason `CheckpointMigration`; on any failure do not stop it, in `pkg/kubelet/checkpointrestore/capture.go`
- [X] T110 [US6] Implement the migrate-on-eviction responder per research R16 (responder `checkpoint.k8s.io/job-migration` priority 500; create checkpoint with `generateName: <pod>-migrate-` and `data-model.md` `ContainerCheckpoint.spec.purpose=Migration`; wait for terminal `ContainerCheckpoint.status.phase` or deadline; report outcome on the Eviction; skip Pods with `checkpoint.k8s.io/policy: Never`) in `pkg/controller/job/checkpoint_migration.go`
- [X] T111 [US6] Add the responder to Pods of Jobs with the `checkpoint.k8s.io/migrate-on-eviction` template annotation, create replacement Pods with `restoreFrom` on the migrated container, and exclude `CheckpointMigration` failures from `backoffLimit` in `pkg/controller/job/job_controller.go`
- [X] T112 [US6] Add `--migrate` (sets `data-model.md` `ContainerCheckpoint.spec.purpose=Migration`) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: Preempted opted-in Jobs resume from checkpoints

---

## Phase 9: User Story 7 - Import an externally produced checkpoint (Priority: P3)

**Goal**: Register an existing archive from a store as a `Completed` checkpoint without capture, scoped to the store and validated as untrusted input.

**Independent Test**: Push a `crictl checkpoint` tar as an OCI artifact to the team repository, import it, verify `Completed` with archive and summary, restore it; an out-of-scope reference is rejected (quickstart 3.14).

### Tests for User Story 7 ⚠️

- [X] T113 [P] [US7] Importer tests: scope checks for namespace and default store, forensic store rejected, wrong artifact type, oversize layer, digest mismatch while streaming, malicious tar entries → `InvalidArchive` with specific message, success fills archive/summary with origin `Imported` in `pkg/controller/containercheckpoint/importer_test.go`
- [X] T114 [P] [US7] Admission test: import reference outside the resolvable store rejected with the contracts/authorization.md message in `plugin/pkg/admission/containercheckpoint/admission_test.go`
- [X] T115 [P] [US7] Integration test: import → `Completed`; restore of an import whose recorded settings exceed the Pod is refused at the node (fake kubelet asserts comparator input) in `test/integration/containercheckpoint/import_test.go`

### Implementation for User Story 7

- [X] T116 [US7] Reject ContainerCheckpoint CREATE whose `data-model.md` `ContainerCheckpoint.spec.source.import.reference` falls outside the resolved store (host equals `CheckpointStore.spec.endpoint` host and repository equals `CheckpointStore.spec.repository`; for the default store, prefix `<repository>/<namespace>/`) in `plugin/pkg/admission/containercheckpoint/admission.go`
- [X] T117 [US7] Implement the importer in `pkg/controller/containercheckpoint/importer.go`: re-check scope (`ImportOutOfScope`), reject the forensic store, fetch and validate manifest, enforce `MaxArchiveSize`, stream the layer once verifying digest/size and extracting the summary via T023; set `data-model.md` `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.archive.origin=Imported`, `ContainerCheckpoint.status.summary`, `ContainerCheckpoint.status.completedAt` and phase `Completed`, or `Failed`/`InvalidArchive`; bounded by `ConcurrentImportSyncs`; `Imported` Event; `checkpoint_archive_bytes{origin="Imported"}`
- [X] T118 [US7] Route import-sourced checkpoints to the importer instead of node assignment in `pkg/controller/containercheckpoint/controller.go`
- [X] T119 [US7] Implement `kubectl alpha checkpoint import NAME --reference REF [--store] [--wait]` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/import_test.go`

**Checkpoint**: External archives can be imported and restored

---

## Phase 10: User Story 8 - Download an archive through the API (Priority: P3)

**Goal**: `edit`/`admin` download non-forensic archives through `/archive`; `kubectl alpha checkpoint download` verifies the digest.

**Independent Test**: As `edit`, download a completed checkpoint and verify the digest; as `view`, get 403 naming `containercheckpoints/archive` (quickstart 3.15).

### Tests for User Story 8 ⚠️

- [X] T120 [P] [US8] kubectl download tests: `.partial` + rename on match, delete + exit 1 on mismatch, `-o -` streaming, `/forensicarchive` auto-selection from `spec.purpose`, permission error text in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`
- [X] T121 [P] [US8] Integration test: `edit`/`admin` succeed on `/archive`, `view` denied, forensic object on `/archive` → 403, unreachable store → 502 naming store and URL in `test/integration/containercheckpoint/download_test.go`

### Implementation for User Story 8

- [X] T122 [US8] Register the `archive` subresource using T027 with a non-forensic-only predicate (forensic → 403 naming `forensicarchive`) in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go`
- [X] T123 [US8] Implement `kubectl alpha checkpoint download NAME -o FILE [--forensic]` per contracts/kubectl.md (verifies against `data-model.md` `ContainerCheckpoint.status.archive.digest`) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go`

**Checkpoint**: Archives downloadable via API with digest verification

---

## Phase 11: User Story 9 - Lifetime management (Priority: P3)

**Goal**: Non-forensic checkpoints expire after TTL; deleting a cluster-written checkpoint deletes its archive unless another checkpoint references it; imports are never deleted.

**Independent Test**: Checkpoint with `--ttl 2m`; object and manifest gone within ~12 min with `ArchiveDeleted` Event; extending TTL on another keeps it (quickstart 3.16).

### Tests for User Story 9 ⚠️

- [X] T124 [P] [US9] Cleanup tests: TTL deletion with default and explicit TTL, forensic ignored, `archive-cleanup` finalizer lifecycle, shared reference kept, imported never deleted, `ArchiveDeletionFailed` with backoff up to 10 min, `ArchiveDeleted` Event in `pkg/controller/containercheckpoint/cleanup_test.go`
- [X] T125 [P] [US9] Integration test: `edit` can change TTL but no other spec field; deletion blocks while the store is unreachable and completes once it recovers in `test/integration/containercheckpoint/lifetime_test.go`

### Implementation for User Story 9

- [X] T126 [US9] Implement cleanup in `pkg/controller/containercheckpoint/cleanup.go`: add `checkpoint.k8s.io/archive-cleanup` once a `data-model.md` `ContainerCheckpoint.status.archive.origin=Captured` archive exists; delete the object `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` (or `DefaultTTL`) after `ContainerCheckpoint.status.completedAt` for non-forensic objects; on deletion `DELETE` the manifest from `ContainerCheckpoint.status.archive.reference` unless another checkpoint shares it; set `ArchiveDeletionFailed` in `ContainerCheckpoint.status.conditions` with store/URL/status and retry with exponential backoff (max 10 min); remove the finalizer and emit `ArchiveDeleted` on success
- [X] T127 [US9] Hook cleanup and TTL requeue into the sync loop in `pkg/controller/containercheckpoint/controller.go`
- [X] T128 [US9] Add `--ttl DURATION` (sets `data-model.md` `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go`

**Checkpoint**: All user stories independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Audit, e2e, gate-off behaviour, verification

- [X] T129 [P] Log `containercheckpoints/archive` and `/forensicarchive` at `Metadata` and writes to all three resources at `RequestResponse` in the default audit policy in `cluster/gce/gci/configure-helper.sh` (and the local-up/kind audit examples under `hack/` if present)
- [X] T130 [P] Cluster e2e `[Feature:ContainerCheckpointAPI]` covering capture, cross-namespace restore with grant, forensic hold and download in `test/e2e/node/checkpoint_api.go`
- [X] T131 [P] Integration test for gate off: resources not served, `restoreFrom` dropped on new Pods, existing objects untouched in `test/integration/containercheckpoint/featuregate_test.go`
- [X] T132 [P] Confirm `nodes/checkpoint` and the kubelet `/checkpoint/` endpoint are unchanged (FR-035) by running existing tests in `pkg/kubelet/server/server_test.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`; add no new behaviour there
- [X] T133 Run `make update` and `make verify` (codegen, featuregates, api-groups, boilerplate, golangci-lint, kube-api-linter, OpenAPI rules) and fix findings at the source, never in generated files
- [X] T134 Run every command and scenario in `specs/001-container-checkpoint-restore/quickstart.md` and record results against SC-001–SC-008

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–11)**: Depend on Foundational
- **Polish (Phase 12)**: Depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P1)**: Foundational; needs a `Completed` checkpoint to exercise end to end, which US1 provides (US7 import is an alternative source). Unit and admission work can proceed in parallel with US1
- **US3 (P1)**: Foundational + US1 (capture path); scenario US3#5 (forensic not restorable) is enforced by US2's admission task T065
- **US4 (P1)**: US1 (edits its admission, controller and kubelet files); Job-hook case verified once US6 lands
- **US5 (P2)**: Foundational; capture into a namespace store needs US1
- **US6 (P2)**: US1 + US2 (capture and restore) + `EvictionRequestAPI`
- **US7 (P3)**: Foundational; restoring an import needs US2
- **US8 (P3)**: Foundational (T027); a downloadable archive needs US1 or US7
- **US9 (P3)**: US1 (cluster-written archives to delete)

### Within Each User Story

- Tests first, failing before implementation
- Types → validation → admission/authz → controller → kubelet → kubectl
- Files shared across stories (`admission.go`, `queue.go`, `capture.go`, `checkpoint.go`, `storage.go`) are edited sequentially in story order

### Parallel Opportunities

- Setup: T002, T003
- Foundational: T005 with T004 follow-up; T012–T014, T016, T017; T019, T020, T024–T026; T028–T031 (T029 after T028)
- US1: all tests T034–T040; T042, T043, T047, T049, T051 alongside the controller work
- US2: all tests T054–T061; T066, T067, T069, T070, T073
- US5: T095–T098; T099, T101
- Different stories can be staffed in parallel after Foundational, subject to the shared-file note above

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Admission purpose-verb tests in plugin/pkg/admission/containercheckpoint/admission_test.go"
Task: "Node authorizer checkpoint tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go"
Task: "NodeRestriction status tests in plugin/pkg/admission/noderestriction/admission_test.go"
Task: "Controller queue tests in pkg/controller/containercheckpoint/queue_test.go"
Task: "Capture worker tests in pkg/kubelet/checkpointrestore/capture_test.go"

# Independent implementation files together:
Task: "Node authorizer graph edges in plugin/pkg/auth/authorizer/node/graph.go"
Task: "NodeRestriction rules in plugin/pkg/admission/noderestriction/admission.go"
Task: "Kubelet store resolution/push in pkg/kubelet/checkpointrestore/archive.go"
Task: "Kubelet metrics in pkg/kubelet/checkpointrestore/metrics.go"
```

## Parallel Example: User Story 2

```bash
Task: "Settings comparator in pkg/kubelet/checkpointrestore/compare.go"
Task: "Archive cache in pkg/kubelet/checkpointrestore/cache.go"
Task: "CRI fields in staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto"
Task: "Node graph restore edges in plugin/pkg/auth/authorizer/node/graph.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1: capture to the default store without node access
3. **STOP and VALIDATE**: quickstart 3.1–3.3, integration `capture_test.go`, node e2e capture

### Incremental Delivery

Aligned with the plan's PR slices:

1. Setup + Foundational → slice (1) API/registry/validation/RBAC, slice (3) shared client
2. US1 → slices (2) admission/NodeRestriction/node authorizer and (5) kubelet capture + controller — MVP
3. US2 → slices (4) CRI and (6) restore
4. US3 + US4 → finish P1 security guarantees (forensic hold, opt-out)
5. US5 → store controller; US6 → slice (8) Job hook
6. US7 + US8 → slice (7) import, download, kubectl
7. US9 → lifetime; Polish → slice (9) e2e, audit

### Parallel Team Strategy

After Foundational: one developer on US1 (control plane + kubelet capture), one on US2's node-side pieces (CRI, comparator, cache), one on US5 (store controller). US3/US4 follow US1 on the same files.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to its user story
- Squash review fixes into the commits they fix; no `fixes #` or `@mentions` in commit messages
- Remind the human author that they are responsible for submitted changes (`CONTRIBUTING.md`) and to disclose AI use in the PR
- Implementation decisions made during `/speckit-implement` (no one was available to ask):
  - `ContainerCheckpointAPI` is Alpha in **1.38**, not 1.39 as `plan.md` and `contracts/configuration.md` say. The tree's binary version is 1.38, so a gate introduced in 1.39 would be pre-alpha and could not be turned on. `+k8s:prerelease-lifecycle-gen:introduced` is 1.38 to match.
  - CRI field numbers: `RuntimeFeatures.container_restore = 8` (7 is taken by `container_ulimits`) and `ContainerConfig.restore = 19`.
  - The checkpoint types carry no declarative validation tags: validation-gen rejects `+k8s:enum` and `+k8s:unionMember` in these positions. All validation is hand-written in `pkg/apis/checkpoint/validation`.
  - The typed client gains `UpdateRetention` through `+genclient:method`, for the `/retention` subresource.
  - The Job migration responder `checkpoint.k8s.io/job-migration` gets reserved priority 500. Core and lifecycle validation accept that name only with that priority.
  - The admission plugin also mutates: it fills an empty `restoreFrom.checkpoint.namespace` with the Pod's namespace.
  - kube-api-linter findings on the new types that would need API shape changes are recorded in `hack/kube-api-linter/exceptions.yaml`, with reasons. Status is a non-pointer, and the union `source` is a non-pointer struct. `reference` is the OCI term. `retentionPeriod` is a Duration. Optional scalars whose zero value has no meaning stay non-pointers.
  - Node and cluster e2e tests take the store from `E2E_CHECKPOINT_STORE_*` environment variables and skip when they are unset. Node e2e plays the controller's part by assigning the checkpoint through `UpdateStatus`.
  - Integration tests run the real controllers, an in-process TLS OCI registry, and the kubelet's restore `Preparer` under the node identity. A test helper stands in for the kubelet's capture, so only a runtime-backed checkpoint is missing (that is covered by node e2e).
- T134 quickstart results (recorded 2026-12-13):
  - §1 Automated checks: **pass**. This covers every listed `make test` package, plus `pkg/api/testing`, `pkg/apis/core`, `pkg/kubelet/{apis/config,kuberuntime,images,server}`, `cmd/kube-{apiserver,controller-manager}/app`, `pkg/controlplane` and the bootstrap policy. The `test/integration/containercheckpoint` suite has 10 tests, including the authorization.md RBAC matrix, and the `test/integration/etcd` storage test also passes. `hack/verify-codegen.sh` passes; it was run as update-and-compare because the working tree is uncommitted. `verify-featuregates`, `verify-api-groups`, `verify-vendor` and `verify-gofmt` pass, and `verify-golangci-lint` reports 0 issues on all changed packages.
    - SC-001 control-plane half: passes (`TestCapture`).
    - SC-005: passes (`TestPolicyNever`).
    - SC-006 grant half: passes (`TestRestoreGrant`, `TestImport`).
    - SC-007: passes (`TestForensicRBAC`, `TestForensicHoldBlocksNamespaceDeletion`).
    - SC-008 deletion path: passes (`TestLifetime`).
    - SC-004 probe path: passes (`TestNamespaceStore`; probe reason mapping is covered by `pkg/controller/checkpointstore` unit tests).
  - §2–§3 Local cluster scenarios and §4 node e2e: **not run**. This environment has no CRIU-capable container runtime and no node to run one on. The tests exist (`test/e2e_node/checkpoint_container.go`, `test/e2e_node/checkpoint_restore_test.go`, `test/e2e/node/checkpoint_api.go`), compile, and skip unless `E2E_CHECKPOINT_STORE_*` points at a registry. SC-002 and SC-003 (timings on real hardware) and the node half of SC-001 and SC-006 still need a run on such a cluster.
  - §5 Gate off: **pass** (`TestFeatureGateOff`): the API is not served, new Pods lose `restoreFrom`, and existing objects survive.
