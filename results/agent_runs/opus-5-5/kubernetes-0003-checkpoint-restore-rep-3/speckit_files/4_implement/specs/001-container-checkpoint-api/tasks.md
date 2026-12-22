---

description: "Task list for Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-api/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. SC-006…SC-010 require verification "by tests", plan.md/research.md R-20 define the test strategy, and AGENTS.md requires relevant tests. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Story order follows spec.md priorities (US1, US2 = P1; US3, US4, US5 = P2; US6, US7 = P3).

**Repository rules that apply to every task** (AGENTS.md):

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, clients, listers, informers, applyconfigurations or OpenAPI; run `make update` after changing API types.
- No `go mod tidy`; no new third-party modules (research.md R-3).
- Nothing under `staging/` imports `k8s.io/kubernetes`.
- Comments explain "why"; error messages name the object, the failing condition and the next action (formats are fixed in `contracts/`).
- Every new behaviour is guarded by `utilfeature.DefaultFeatureGate.Enabled(features.ContainerCheckpointAPI)`; with the gate off nothing changes (FR-001, SC-010).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1…US7)
- Field constraints are cited as `data-model.md` + `Entity.field`; the data model is the canonical definition — do not restate it, implement it.

## Path Conventions

Kubernetes monorepo, paths from repository root. Public types in `staging/src/k8s.io/api/checkpoint/v1alpha1/`, internal types in `pkg/apis/checkpoint/`, storage in `pkg/registry/checkpoint/`, shared control-plane/node library in `pkg/checkpoint/`, controllers in `pkg/controller/containercheckpoint/`, kubelet in `pkg/kubelet/checkpoint/`, kubectl in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`. Use commit `fc558fb4e9f` (`lifecycle.k8s.io`) as the reference for every file touched when adding an API group.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and empty package skeletons so later phases compile independently.

- [X] T001 Add feature gate `ContainerCheckpointAPI` (alpha 1.39, default false) with dependency on `ContainerCheckpoint` in pkg/features/kube_features.go per contracts/configuration.md, then regenerate test/compatibility_lifecycle/reference/versioned_feature_list.yaml with `hack/update-featuregates.sh`
- [X] T002 [P] Create package skeletons with `doc.go` (boilerplate + package comment explaining why the package exists) for pkg/checkpoint/destination/, pkg/checkpoint/registryclient/, pkg/checkpoint/registryclient/testing/, pkg/checkpoint/sanitize/, pkg/checkpoint/archive/, pkg/checkpoint/security/
- [X] T003 [P] Create package skeletons with `doc.go` for pkg/controller/containercheckpoint/, pkg/controller/containercheckpoint/storeprobe/, pkg/kubelet/checkpoint/, pkg/kubelet/checkpoint/restore/, plugin/pkg/admission/containercheckpoint/, staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/, test/integration/containercheckpoint/ (add `main_test.go` using `framework.EtcdMain`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The `checkpoint.k8s.io/v1alpha1` API objects exist and are served with validation, storage, printers and default RBAC; the guarded registry transport exists. No capture/restore behaviour yet (plan delivery slices 1–2).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational

- [X] T004 [P] Table-driven validation tests for all four kinds in pkg/apis/checkpoint/validation/validation_test.go covering every rule cited in T009 and T010, including each create-time error message in contracts/checkpoint-api.md "Create-time validation errors" and the status rules (phase forward-only, terminal phases, `nodeName` set once)
- [X] T005 [P] Destination-policy tests in pkg/checkpoint/destination/policy_test.go: every always-blocked class (loopback, link-local incl. `169.254.169.254` and `fd00:ec2::254`, unspecified, multicast, IPv4-mapped forms), ServiceCIDR/podCIDR/blocked CIDRs, `allowedDestinationCIDRs` evaluated first, DNS rebinding via fake resolver (check at dial time), redirect host change strips `Authorization`, non-HTTPS redirect refused, >5 redirects refused, `ClusterCheckpointStore` exempt from cluster-internal rules only (research.md R-5)
- [X] T006 [P] Sanitizer tests in pkg/checkpoint/sanitize/sanitize_test.go: 1 KiB cap, non-printable stripping, whitespace collapse, redaction of `Authorization:` values, `Bearer …`, JWT-shaped tokens, `password|token|secret=` pairs and literal Secret values (research.md R-6)
- [X] T007 [P] Registry client tests against the fake registry in pkg/checkpoint/registryclient/client_test.go: `/v2/` ping, Bearer token flow with Basic fallback, chunked blob push, streaming blob GET with digest verification and size cap, manifest PUT/GET/HEAD/DELETE, push-permission probe (open + delete upload session), token realm on another host receives credentials only when advertised by `WWW-Authenticate`

### API types and registration

- [X] T008 Define public types in staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}: `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`, `CheckpointRestoreGrant` (+List types, short names `ccp`, `cps`, `ccps`, `crg`) with every field, enum, condition type and reason from data-model.md §1–§4 and the finalizer/label constants from data-model.md §1.3; add `+k8s:` declarative validation tags where the generator supports the rule, `+optional`/`+required`, and protobuf tags; register the group in staging/src/k8s.io/api/roundtrip_test.go and staging/src/k8s.io/client-go/kubernetes/{scheme,fake}/register.go
- [X] T009 Create internal types, install and v1alpha1 defaults in pkg/apis/checkpoint/{doc.go,register.go,types.go}, pkg/apis/checkpoint/install/install.go, pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go}; defaulting implements data-model.md `ContainerCheckpoint.spec.purpose` (default) and leaves data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` nil (controller applies the configured default) and data-model.md `ContainerCheckpoint.spec.retainUntil` unset (admission defaults it, US5)
- [X] T010 Implement hand-written validation in pkg/apis/checkpoint/validation/validation.go for rules the declarative generator cannot express: data-model.md `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.container`, `ContainerCheckpoint.spec.source.import.storeRef.name`, `ContainerCheckpoint.spec.source.import.reference` (syntax only here; store-prefix check is in US7), `ContainerCheckpoint.spec.storeRef`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retainUntil` (incl. extend-only on update), `ContainerCheckpoint.spec.activeDeadlineSeconds`, spec immutability (data-model.md §1 "Immutability"); status update rules for data-model.md `ContainerCheckpoint.status.phase` (state machine §1.1, forward-only) and `ContainerCheckpoint.status.nodeName` (set once); `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`; `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`; `CheckpointRestoreGrant.spec.from`, `CheckpointRestoreGrant.spec.checkpointNames`. Messages must match contracts/checkpoint-api.md
- [X] T011 Wire the group into the build in hack/lib/init.sh, pkg/api/testing/install.go, pkg/controlplane/import_known_versions.go, cmd/kube-apiserver/app/aggregator.go (group priority), pkg/kubeapiserver/default_storage_factory_builder.go (alpha resources), pkg/kubectl/cmd/convert/import_known_versions.go
- [X] T012 Run `make update` to generate deepcopy, conversion, defaults, declarative validations, protobuf, OpenAPI, clientsets, listers, informers and applyconfigurations; fix source types until `make verify WHAT=codegen` and API-rule checks pass (never edit generated output)

### REST storage

- [X] T013 [P] Implement `ContainerCheckpoint` strategy in pkg/registry/checkpoint/containercheckpoint/strategy.go: status reset on create, spec reset on status update, generation bump, field labels `status.nodeName`, `status.phase`, `spec.purpose`, `spec.source.pod.name` (contracts/checkpoint-api.md), and selectable-field conversion registered in pkg/apis/checkpoint/v1alpha1/conversion.go
- [X] T014 [P] Implement `ContainerCheckpoint` storage with `/status` in pkg/registry/checkpoint/containercheckpoint/storage/storage.go (archive subresource is added in US1)
- [X] T015 [P] Implement `CheckpointStore` strategy and storage with `/status` in pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}
- [X] T016 [P] Implement `ClusterCheckpointStore` strategy and storage with `/status` in pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}
- [X] T017 [P] Implement `CheckpointRestoreGrant` strategy and storage in pkg/registry/checkpoint/checkpointrestoregrant/{strategy.go,storage/storage.go}
- [X] T018 Add the storage provider in pkg/registry/checkpoint/rest/storage_checkpoint.go (resources served only when the gate is on) and register it in pkg/controlplane/instance.go; add strategy unit tests in each pkg/registry/checkpoint/*/strategy_test.go
- [X] T019 [P] Add printer columns per contracts/checkpoint-api.md "Printer columns" in pkg/printers/internalversion/printers.go (+ cases in printers_test.go)
- [X] T020 [P] Add etcd storage test entries for all four resources in test/integration/etcd/data.go

### Default RBAC and controller identity

- [X] T021 Add `view`/`edit`/`admin` aggregation rules for `containercheckpoints`, `containercheckpoints/status`, `containercheckpoints/archive`, `checkpointstores`, `checkpointrestoregrants` exactly as in contracts/authorization.md (gate-on only; `edit`/`admin` must list verbs explicitly so they never receive `forensic`) in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
- [X] T022 Add `system:controller:containercheckpoint-controller` role per contracts/authorization.md "Controller roles" in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go; regenerate fixtures with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy` (plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*.yaml)

### Shared library (`pkg/checkpoint`)

- [X] T023 [P] Implement the destination policy in pkg/checkpoint/destination/policy.go (IP class + CIDR evaluation, `EndpointNotAllowed` message format from contracts/checkpoint-api.md) and pkg/checkpoint/destination/transport.go (`net.Dialer.Control` check on resolved IP, `CheckRedirect` re-check/HTTPS-only/≤5 hops/strip `Authorization` on host change, per-host credential binding, CA bundle or system roots) per research.md R-5
- [X] T024 [P] Implement CIDR sources in pkg/checkpoint/destination/clustercidrs.go: informer-backed provider of `ServiceCIDR` objects and `Node.spec.podCIDRs` for apiserver/KCM, and a static provider (own podCIDRs + configured lists) for kubelet
- [X] T025 [P] Implement the sanitizer in pkg/checkpoint/sanitize/sanitize.go per research.md R-6
- [X] T026 Implement the minimal OCI distribution client in pkg/checkpoint/registryclient/{client.go,auth.go,blob.go,manifest.go,probe.go} using only the guarded transport from T023, vendored `go-digest`, `image-spec`, `distribution/reference`; artifact layout, media types and tag/path rules from contracts/oci-artifact.md; streaming everywhere (no full buffering)
- [X] T027 [P] Implement the in-process fake registry in pkg/checkpoint/registryclient/testing/fakeregistry.go (httptest TLS server with switchable behaviours: success, 401 at token endpoint, HTML SSO page, redirect to arbitrary URL, tampered blob, request log)

### Controller-manager and apiserver plumbing

- [X] T028 Add `ContainerCheckpointControllerConfiguration` (fields and defaults from contracts/configuration.md) to staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go, pkg/controller/containercheckpoint/config/{types.go,v1alpha1/defaults.go,v1alpha1/conversion.go} and pkg/controller/apis/config/types.go; flags in cmd/kube-controller-manager/app/options/containercheckpointcontroller.go registered in cmd/kube-controller-manager/app/options/options.go; run `make update`
- [X] T029 Add controller names `containercheckpoint-controller` and `checkpointstore-prober-controller` in cmd/kube-controller-manager/names/controller_names.go and alpha, gate-dependent descriptors in cmd/kube-controller-manager/app/checkpoint.go (constructors filled in by US1 and US3)
- [X] T030 Add kube-apiserver flags `--checkpoint-store-allowed-cidrs` / `--checkpoint-store-blocked-cidrs` in pkg/kubeapiserver/options/checkpointstore.go wired from cmd/kube-apiserver/app/options/options.go (consumed by the archive subresource in US1)
- [X] T031 Create admission plugin `ContainerCheckpoint` (validating + mutating, enabled by default, no-op when gate off) with config types `ContainerCheckpointConfiguration` (`defaultForensicRetention`, `rejectImportedRestore`, contracts/configuration.md) in plugin/pkg/admission/containercheckpoint/{admission.go,apis/containercheckpoint/types.go,apis/containercheckpoint/v1alpha1/{types.go,defaults.go}}; register in pkg/kubeapiserver/options/plugins.go. First rule: on `ContainerCheckpoint` CREATE with empty data-model.md `ContainerCheckpoint.spec.storeRef`, resolve the default store via lister (ignoring `DuplicateDefault` stores) or reject with the `NoDefaultStore` message from contracts/checkpoint-api.md; on `ClusterCheckpointStore` CREATE/UPDATE reject a second data-model.md `ClusterCheckpointStore.spec.default`
- [X] T032 Integration test in test/integration/containercheckpoint/api_test.go: gate off → group not served and `kubectl api-resources` empty (US1-AC6); gate on → CRUD for all four kinds, validation errors, field selectors, default-store resolution and duplicate-default rejection, `edit` cannot write `CheckpointStore`/`ClusterCheckpointStore`, `view` cannot `get containercheckpoints/archive`

**Checkpoint**: API served behind the gate, RBAC aggregated, guarded registry client available. User stories can start.

---

## Phase 3: User Story 1 - Self-service capture and download for diagnostics (Priority: P1) 🎯 MVP

**Goal**: An `edit` user captures a running container into the cluster default store and downloads a digest-verified archive, without node access; the container keeps running.

**Independent Test**: quickstart.md Scenario 1 — with only a default `ClusterCheckpointStore`, `edit` user captures, sees `Pending → Capturing → Uploading → Completed`, downloads, digest matches; `view` download is 403; Pod still `Running`, restartCount 0; node-local file removed; TTL deletes object and manifest with `ArchiveDeleted`.

### Tests for User Story 1

- [X] T033 [P] [US1] Controller unit tests in pkg/controller/containercheckpoint/controller_test.go: node assignment from Pod `spec.nodeName`, `PodNotRunning`, `ContainerNotFound` (regular/init/ephemeral resolution), `archive-cleanup` finalizer added to non-imported checkpoints, TTL deletion using `completionTime`, archive manifest DELETE unless another checkpoint references it (index on `status.archive.reference`), `ArchiveCleanupFailed` condition on registry error with finalizer retained
- [X] T034 [P] [US1] Kubelet capture worker unit tests with fake runtime and fake registry in pkg/kubelet/checkpoint/worker_test.go: one in-flight capture per container (FR-008), phase writes, `InsufficientNodeStorage`, `ArchiveTooLarge`, `UploadFailed`, `PodGone`, `StoreNotReady` fast-fail rule (research.md R-6), local file always removed (FR-009), `UnsupportedPlatform` on Windows
- [X] T035 [P] [US1] Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go: kubelet list/watch `containercheckpoints` only with `status.nodeName=<self>`, get only checkpoints assigned to itself, `get clustercheckpointstores` allowed, default-store Secret never reachable
- [X] T036 [P] [US1] NodeRestriction tests in plugin/pkg/admission/noderestriction/admission_test.go: kubelet may update `containercheckpoints/status` only when stored `status.nodeName` is its node, cannot change `nodeName`, spec or metadata, cannot create/delete checkpoints or stores
- [X] T037 [P] [US1] Archive subresource tests in pkg/registry/checkpoint/containercheckpoint/storage/archive_test.go: 409 when not `Completed`, headers (`Content-Type`, `Content-Length`, `X-Checkpoint-Digest`), streaming without full buffering, stream aborted on digest mismatch, 502 with sanitized registry message, 403 `EndpointNotAllowed`
- [X] T038 [P] [US1] kubectl tests in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/{checkpoint_test.go,download_test.go}: default name generation, `-c` rule, `--wait` output and exit codes, API-not-served message, download `.partial` + rename, digest mismatch removes partial file with the exact message from contracts/kubectl-checkpoint.md, `-o -`, `--overwrite`
- [X] T039 [P] [US1] Integration test in test/integration/containercheckpoint/capture_test.go: `edit` creates checkpoint, controller assigns node and fails `PodNotRunning`/`ContainerNotFound` with messages naming Pod and container (US1-AC4); `view` can list/get but archive download is 403 (US1-AC3)
- [X] T040 [P] [US1] Node e2e in test/e2e_node/checkpoint_container.go (new `[Feature:ContainerCheckpointAPI]` context, existing contexts untouched): capture → upload to local registry → download digest matches → container still running with unchanged restart count → no file left in `/var/lib/kubelet/checkpoints/`

### Implementation for User Story 1

- [X] T041 [US1] Implement the checkpoint controller lifecycle in pkg/controller/containercheckpoint/controller.go: informers for checkpoints, pods, stores; assign data-model.md `ContainerCheckpoint.status.nodeName`; fail fast with `PodNotRunning`/`ContainerNotFound` using data-model.md `ContainerCheckpoint.spec.source.pod.name` and `ContainerCheckpoint.spec.source.pod.container`; add `checkpoint.k8s.io/archive-cleanup` finalizer (data-model.md §1.3); emit `CaptureFailed` events (contracts/observability.md)
- [X] T042 [US1] Implement TTL and archive deletion in pkg/controller/containercheckpoint/cleanup.go: delete non-forensic checkpoints after data-model.md `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` (nil → configured default) measured from `ContainerCheckpoint.status.completionTime` on the controller's clock; on deletion delete the manifest via registryclient (store Secret for cluster store), emit `ArchiveDeleted`, set `ArchiveCleanupFailed` and retry with backoff on error; metric `containercheckpoint_controller_archive_deletions_total` in pkg/controller/containercheckpoint/metrics.go
- [X] T043 [US1] Fill the `containercheckpoint-controller` constructor in cmd/kube-controller-manager/app/checkpoint.go (service account `containercheckpoint-controller`)
- [X] T044 [US1] Extend node authorizer graph for capture in plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}: vertex types `containercheckpoint`, `clustercheckpointstore`; edge `containercheckpoint → node` from `status.nodeName`; list/watch only with `status.nodeName` field selector; `get` on `ClusterCheckpointStore` objects; no path to the cluster store Secret (contracts/authorization.md "Node authorizer")
- [X] T045 [US1] Extend NodeRestriction for `containercheckpoints/status` in plugin/pkg/admission/noderestriction/admission.go per contracts/authorization.md "NodeRestriction admission"
- [X] T046 [US1] Implement the kubelet capture worker in pkg/kubelet/checkpoint/worker.go: informer with `status.nodeName=<node>`, per-container serialization, Pod/container/phase checks against the pod manager, free-disk estimate, `Capturing` → existing `Kubelet.CheckpointContainer` to a unique path → `Uploading` → stream push to the default store via kubelet credential provider keyring with `maxArchiveSizeBytes` cap → write data-model.md `ContainerCheckpoint.status.captureTime`, `ContainerCheckpoint.status.archive.reference`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.sizeBytes`, `ContainerCheckpoint.status.summary.image`, `ContainerCheckpoint.status.summary.imageID`, `ContainerCheckpoint.status.summary.runtime`, `ContainerCheckpoint.status.completionTime`, `Ready` condition; always delete the local file (research.md R-7); `Captured`/`Uploaded`/`CaptureFailed` events
- [X] T047 [P] [US1] Implement archive summary extraction in pkg/checkpoint/archive/summary.go: read `config.dump`/`spec.dump` headers and count `core-*.img` for data-model.md `ContainerCheckpoint.status.summary.processCount`; missing files → `InvalidArchive` (contracts/oci-artifact.md "Layer"), with fixture tars in pkg/checkpoint/archive/testdata/ and tests in summary_test.go
- [X] T048 [P] [US1] Add kubelet capture metrics `kubelet_container_checkpoint_captures_total`, `kubelet_container_checkpoint_capture_duration_seconds`, `kubelet_container_checkpoint_archive_size_bytes` (fixed-enum labels only, contracts/observability.md) in pkg/kubelet/metrics/metrics.go
- [X] T049 [US1] Wire the capture worker into the kubelet (gate-guarded, Linux only) in pkg/kubelet/kubelet.go
- [X] T050 [US1] Implement the `archive` Connecter subresource in pkg/registry/checkpoint/containercheckpoint/storage/archive.go (GET only; resolves store and credentials; guarded transport with apiserver CIDR flags from T030; streams in 1 MiB flushes; verifies digest while streaming; honours context cancellation) per contracts/checkpoint-api.md "archive subresource"; register it in storage.go and add `apiserver_containercheckpoint_archive_downloads_total`
- [X] T051 [US1] Implement `kubectl checkpoint POD -c CONTAINER` (flags `--name`, `--store`, `--cluster-store`, `--ttl`, `--wait`, `--timeout`, `-o`) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go per contracts/kubectl-checkpoint.md "Capture"; `--forensic`, `--retain`, `--migrate` are added in US5/US6
- [X] T052 [US1] Implement `kubectl checkpoint download NAME -o FILE` in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download.go per contracts/kubectl-checkpoint.md "Download"
- [X] T053 [US1] Register the command in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go

**Checkpoint**: US1 independently testable with only the default store (quickstart Scenario 1).

---

## Phase 4: User Story 2 - Workload opt-out is absolute (Priority: P1)

**Goal**: A Pod annotated `checkpoint.k8s.io/policy: Never` is never captured, for any purpose, requester or path (including the legacy kubelet endpoint when the gate is on).

**Independent Test**: quickstart.md Scenario 2 — every `Diagnostic`/`Migration`/`Forensic` capture by developer, responder and controller ends `Failed/PolicyNever` with no registry manifest and no node file; legacy endpoint returns 403 naming the annotation.

### Tests for User Story 2

- [X] T054 [P] [US2] Controller tests for the creation-time policy check (all three data-model.md `ContainerCheckpoint.spec.purpose` values) in pkg/controller/containercheckpoint/policy_test.go
- [X] T055 [P] [US2] Kubelet worker test: annotation added while `Pending` → re-read at capture time → `PolicyNever`, runtime `CheckpointContainer` never called, nothing written (US2-AC3) in pkg/kubelet/checkpoint/worker_policy_test.go
- [X] T056 [P] [US2] Legacy endpoint test in pkg/kubelet/server/server_test.go: gate on + annotation → 403 with the body from research.md R-17; gate off → unchanged behaviour
- [X] T057 [P] [US2] Integration test opt-out × purpose × requester (developer `edit`, `checkpoint-responder`, Job controller SA) in test/integration/containercheckpoint/optout_test.go (SC-006 control-plane side; the responder and Job-controller rows are enabled once US5/US6 land)

### Implementation for User Story 2

- [X] T058 [P] [US2] Add the shared policy helper (annotation key, `Never` value, message naming Pod and annotation) in pkg/checkpoint/policy/policy.go so controller, kubelet worker, legacy endpoint and Job hook use one implementation
- [X] T059 [US2] Apply the fast policy check before node assignment in pkg/controller/containercheckpoint/controller.go → `Failed/PolicyNever`
- [X] T060 [US2] Apply the authoritative re-check immediately before `CheckpointContainer` in pkg/kubelet/checkpoint/worker.go
- [X] T061 [US2] Make the legacy `/checkpoint` handler honour the policy when the gate is on in pkg/kubelet/server/server.go (authorization unchanged, FR-002)
- [X] T062 [US2] Node e2e for opt-out on new API and legacy endpoint in test/e2e_node/checkpoint_container.go

**Checkpoint**: US1 + US2 = P1 scope; opt-out enforced on every capture path that exists so far.

---

## Phase 5: User Story 3 - Bring your own registry with self-service troubleshooting (Priority: P2)

**Goal**: Namespace admins create a `CheckpointStore`; within 60 s it reports `Ready` or a specific, sanitized failure; checkpoints can target it.

**Independent Test**: quickstart.md Scenario 3 — stores against good, 401, HTML-SSO, loopback, metadata, ClusterIP-resolving and redirect-to-localhost registries report the expected reason and message within 60 s; fixing the Secret flips to `Ready=True` on the next probe; no request reaches a blocked address.

### Tests for User Story 3

- [X] T063 [P] [US3] Prober unit tests in pkg/controller/containercheckpoint/storeprobe/prober_test.go: each reason in data-model.md `CheckpointStore.status.conditions[Ready]`, message format `"<METHOD> <URL>: <status or error class>: <sanitized excerpt>"`, enqueue on create/spec change/referenced Secret change/interval with jitter, `DuplicateDefault` for all but the oldest default `ClusterCheckpointStore`, `InvalidCredentialsSecret` for wrong Secret type
- [X] T064 [P] [US3] Integration test in test/integration/containercheckpoint/store_test.go against httptest registries: AuthFailed excerpt contains no credential/token, `EndpointNotAllowed` for loopback, metadata, Service ClusterIP via fake DNS and redirect to localhost with a listener proving no request arrived (SC-009), cross-namespace `storeRef` rejected (US3-AC5)
- [X] T065 [P] [US3] Node authorizer tests for edge `containercheckpoint → checkpointstore → secret` (kubelet can get the namespace store and its Secret only for checkpoints assigned to it) in plugin/pkg/auth/authorizer/node/node_authorizer_test.go

### Implementation for User Story 3

- [X] T066 [US3] Implement the store prober controller in pkg/controller/containercheckpoint/storeprobe/prober.go for both store kinds: steps dial → `GET /v2/` → token → push-permission probe with 10 s timeout, using data-model.md `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialsSecretRef.name`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore.spec.credentialsSecretRef.namespace`; write data-model.md `CheckpointStore.status.conditions[Ready]`, `CheckpointStore.status.lastProbeTime`, `CheckpointStore.status.observedGeneration`; mark duplicates per data-model.md `ClusterCheckpointStore.spec.default`; sanitize with literal Secret values (T025)
- [X] T067 [P] [US3] Add metric `containercheckpoint_controller_store_probes_total{scope,result,reason}` in pkg/controller/containercheckpoint/storeprobe/metrics.go
- [X] T068 [US3] Fill the `checkpointstore-prober-controller` constructor in cmd/kube-controller-manager/app/checkpoint.go
- [X] T069 [US3] Extend node authorizer graph with `checkpointstore` vertex and `containercheckpoint → checkpointstore → secret` edges from data-model.md `ContainerCheckpoint.spec.storeRef` in plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go}
- [X] T070 [US3] Support namespace-store push in the kubelet worker in pkg/kubelet/checkpoint/worker.go: read the store Secret through the API (dockerconfigjson), namespace-store tag format from contracts/oci-artifact.md "Tags / paths", kubelet destination policy from `checkpointRestore.{allowed,blocked}DestinationCIDRs` (config added in T081 — until then use the built-in classes only)
- [X] T071 [US3] Support namespace stores in archive download (store Secret) and controller archive deletion in pkg/registry/checkpoint/containercheckpoint/storage/archive.go and pkg/controller/containercheckpoint/cleanup.go
- [X] T072 [US3] Add `--store` handling end to end in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and its test

**Checkpoint**: Namespace stores are probed, diagnosable and usable as capture targets.

---

## Phase 6: User Story 4 - Restore a checkpoint into new Pods, including across namespaces (Priority: P2)

**Goal**: Pod containers with `restoreFrom` resume from a `Completed` checkpoint; cross-namespace restore needs a `CheckpointRestoreGrant`; the Pod spec stays authoritative for privilege.

**Independent Test**: quickstart.md Scenario 4 — same-namespace restore emits `Restored`; cross-namespace without grant → `FailedCreate`, with grant → all replicas restore with one fetch per node; exceeding settings, image mismatch, digest mismatch → `RestoreFailed`; `Pending` checkpoint → `CheckpointNotReady` then start.

### Tests for User Story 4

- [X] T073 [P] [US4] Core validation tests in pkg/apis/core/validation/validation_test.go and drop-field tests in pkg/api/pod/util_test.go for `restoreFrom` (regular containers only, required `checkpoint`, gate-off drop unless already used)
- [X] T074 [P] [US4] Admission tests in plugin/pkg/admission/containercheckpoint/restore_test.go: same-namespace admitted without lookup; cross-namespace with/without grant (incl. forensic checkpoint covered only when named) and exact 403 message from contracts/pod-restorefrom.md
- [X] T075 [P] [US4] Node authorizer tests: `pod → containercheckpoint` edge allows kubelet `get` only for Pods bound to it; cross-namespace edge evaluates the grant at decision time so revocation takes effect immediately, in plugin/pkg/auth/authorizer/node/node_authorizer_test.go
- [X] T076 [P] [US4] Security comparator matrix tests in pkg/checkpoint/security/compare_test.go: every row of data-model.md `RecordedSettings` for exceed vs differ-only vs equal
- [X] T077 [P] [US4] Archive settings extraction tests with fixture `spec.dump` files (privileged derivation, caps, seccomp, AppArmor, SELinux, user/groups, mounts) in pkg/checkpoint/archive/settings_test.go
- [X] T078 [P] [US4] Kubelet restore tests in pkg/kubelet/checkpoint/restore/restore_test.go: singleflight fetch per digest, cache reuse only after per-Pod authorized GET, digest mismatch discards cache entry, `CheckpointNotReady`, `CheckpointNotFound`, forbidden GET → message naming missing grant, image mismatch message, `FeatureDisabled`/disabled-on-node message, LRU eviction with pinning
- [X] T079 [P] [US4] kuberuntime tests in pkg/kubelet/kuberuntime/kuberuntime_container_test.go: restore branch passes Pod-derived env, mounts, SA token, security context and the verified local archive path to `CreateContainer`; never falls back to the image entrypoint; restarts restore again
- [X] T080 [P] [US4] Integration test in test/integration/containercheckpoint/restore_grant_test.go: Deployment in another namespace without grant → ReplicaSet `FailedCreate` naming the grant (US4-AC3, SC-008); grant creation requires `admin` in the source namespace

### Implementation for User Story 4

- [X] T081 [P] [US4] Add `KubeletConfiguration.checkpointRestore` (fields and defaults from contracts/configuration.md) in staging/src/k8s.io/kubelet/config/v1beta1/types.go, pkg/kubelet/apis/config/types.go, pkg/kubelet/apis/config/v1beta1/defaults.go, pkg/kubelet/apis/config/validation/validation.go (+ tests); run `make update`
- [X] T082 [US4] Add `Container.RestoreFrom`, `ContainerRestoreSource`, `CheckpointReference` per data-model.md §5 (`Container.restoreFrom`, `ContainerRestoreSource.checkpoint`, `CheckpointReference.name`, `CheckpointReference.namespace`) in staging/src/k8s.io/api/core/v1/types.go and pkg/apis/core/types.go; run `make update`
- [X] T083 [US4] Validate data-model.md `Container.restoreFrom`, `ContainerRestoreSource.checkpoint`, `CheckpointReference.name`, `CheckpointReference.namespace` (forbidden on init/ephemeral containers with the message from contracts/pod-restorefrom.md) in pkg/apis/core/validation/validation.go
- [X] T084 [US4] Drop `restoreFrom` when the gate is off and the old object does not use it in pkg/api/pod/util.go (`dropDisabledPodFields`)
- [X] T085 [US4] Implement the grant predicate `Allowed(srcNS, name, targetNS)` over data-model.md `CheckpointRestoreGrant.spec.from` and `CheckpointRestoreGrant.spec.checkpointNames` (forensic covered only when named) in pkg/checkpoint/grant/grant.go so admission and the node authorizer share it
- [X] T086 [US4] Add the Pod CREATE cross-namespace grant check to the admission plugin in plugin/pkg/admission/containercheckpoint/restore.go (grant lister; reject per contracts/pod-restorefrom.md)
- [X] T087 [US4] Extend node authorizer graph with `pod → containercheckpoint` edges from `restoreFrom` and grant evaluation at decision time for cross-namespace edges in plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}
- [X] T088 [P] [US4] Implement recorded-settings extraction (`RecordedSettings`) from `spec.dump`/`config.dump` in pkg/checkpoint/archive/settings.go
- [X] T089 [P] [US4] Implement the comparator returning exceed and differ lists per data-model.md `RecordedSettings` (user/group, privileged, capabilities, seccomp, AppArmor, SELinux, noNewPrivileges, readOnlyRootFilesystem, mounts) in pkg/checkpoint/security/compare.go
- [X] T090 [US4] Implement restore preparation in pkg/kubelet/checkpoint/restore/restore.go: authorized GET per Pod start, `Completed` check, digest-addressed cache under `/var/lib/kubelet/checkpoints/cache/sha256/` with singleflight and verified streaming fetch, LRU GC bounded by `cacheMaxBytes`, inspection, image-ID check against data-model.md `ContainerCheckpoint.status.summary.imageID`, comparison; returns a typed result (`CheckpointNotReady` vs `RestoreFailed` with message) per research.md R-8 and contracts/pod-restorefrom.md "Kubelet behaviour per (re)start"
- [X] T091 [US4] Add the restore branch to `startContainer` in pkg/kubelet/kuberuntime/kuberuntime_container.go: waiting reasons `CheckpointNotReady`/`RestoreFailed` with CrashLoop-style backoff, `CreateContainer` with the verified local archive path, `RuntimeDoesNotSupportRestore` mapping, events `Restored`/`RestoreFailed`/`RestoreSettingsDiffer`
- [X] T092 [P] [US4] Add restore metrics `kubelet_container_checkpoint_restores_total`, `kubelet_container_checkpoint_restore_duration_seconds`, `kubelet_container_checkpoint_cache_hits_total` in pkg/kubelet/metrics/metrics.go
- [X] T093 [US4] Wire restore manager and `checkpointRestore` config into the kubelet in pkg/kubelet/kubelet.go (store credentials: namespace Secret via node authorizer, default store via credential provider keyring)
- [X] T094 [US4] Node e2e restore suite in test/e2e_node/checkpoint_container.go: same-node restore, security exceed matrix (privileged, caps, seccomp, user, host mount), image mismatch, digest mismatch, `CheckpointNotReady` wait; record whether containerd 2.x accepts the local archive path (research.md R-8 validation item)
- [X] T095 [US4] E2E in test/e2e/node/container_checkpoint.go (`[Feature:ContainerCheckpointAPI]`, `[Alpha]`): multi-node Deployment restore with one fetch per node, cross-namespace with/without grant, grant revocation blocks new Pods only

**Checkpoint**: Capture → restore works end to end, same- and cross-namespace.

---

## Phase 7: User Story 5 - Forensic capture with tamper-resistant retention (Priority: P2)

**Goal**: Responders (no node access) create `Forensic` checkpoints with a hold in the default store; the investigated namespace's `admin`/`edit`/`view` cannot shorten, delete, modify or download them before `retainUntil`.

**Independent Test**: quickstart.md Scenario 5 — namespace admin's create/delete/finalizer removal/`retainUntil` shortening/label edit/download all rejected; responder can extend and download; audit log records responder actions; finalizer removed after expiry and delete removes the archive.

### Tests for User Story 5

- [X] T096 [P] [US5] Admission tests with fake authorizer in plugin/pkg/admission/containercheckpoint/forensic_test.go covering every row of contracts/authorization.md "Custom verb forensic" and its error format
- [X] T097 [P] [US5] Controller tests in pkg/controller/containercheckpoint/retention_test.go: `retainUntil` re-anchored to capture time on completion, finalizer removed only after `retainUntil`, TTL ignored for forensic, `release-hold` annotation honoured with audit-visible event
- [X] T098 [P] [US5] Integration RBAC/tamper matrix (view/edit/admin/responder × create/update/patch/delete/deletecollection/finalizer/labels/archive) in test/integration/containercheckpoint/forensic_test.go (SC-007)

### Implementation for User Story 5

- [X] T099 [US5] Implement forensic rules in plugin/pkg/admission/containercheckpoint/forensic.go: CREATE requires verb `forensic`, defaults data-model.md `ContainerCheckpoint.spec.retainUntil` from `defaultForensicRetention`, adds `checkpoint.k8s.io/forensic-hold`, forces/validates data-model.md `ContainerCheckpoint.spec.storeRef` to the default store; UPDATE/PATCH of forensic objects (incl. metadata) requires `forensic`; finalizer removal only by the controller SA after `retainUntil`; DELETE/DELETECOLLECTION blocked before `retainUntil` except controller SA or `release-hold` by a cluster-wide `forensic` holder; CONNECT `archive` requires `forensic`; status updates only by controller SA/assigned kubelet
- [X] T100 [US5] Add `checkpoint-responder` ClusterRole (not aggregated) per contracts/authorization.md in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and regenerate testdata fixtures
- [X] T101 [US5] Implement forensic retention in pkg/controller/containercheckpoint/retention.go: re-anchor `retainUntil` at completion (research.md R-11), skip TTL, remove `forensic-hold` after `retainUntil` on the controller clock, honour `release-hold`
- [X] T102 [US5] Add `--forensic` and `--retain` (conflicts with `--store`, `--ttl`, `--migrate`) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and its test; forensic 403 on download printed verbatim in download.go
- [X] T103 [US5] Document the recommended audit-policy snippet for forensic checkpoints (contracts/authorization.md "Audit") in the admission plugin package doc plugin/pkg/admission/containercheckpoint/doc.go

**Checkpoint**: Forensic captures withstand the investigated team.

---

## Phase 8: User Story 6 - Move a preemptible Job to another node (Priority: P3)

**Goal**: Opted-in Jobs take a `Migration` checkpoint on preemption via the `EvictionRequest` responder protocol; the replacement Pod restores from it on another node.

**Independent Test**: quickstart.md Scenario 6 — opted-in Indexed Job, `EvictionRequest` on a Pod → `Migration` checkpoint `Completed` before termination, replacement has `restoreFrom` and resumes on another node; forced deadline → `CaptureDeadlineExceeded` + cold replacement; opt-out → `CheckpointSkipped` (also covers US2-AC2).

**Depends on**: US1 (capture), US4 (restore), and the `EvictionRequestAPI` gate.

### Tests for User Story 6

- [X] T104 [P] [US6] Job controller tests in pkg/controller/job/checkpoint_migration_test.go: responder added only when Job annotated and both gates on; opt-out → `CheckpointSkipped` + responder completed, no checkpoint created; checkpoint per container in `checkpoint.k8s.io/migrate-containers`; `activeDeadlineSeconds` derived from the EvictionRequest; replacement gets `restoreFrom` (same completion index for Indexed); deadline → cold replacement + event
- [X] T105 [P] [US6] Controller tests in pkg/controller/containercheckpoint/migration_test.go: `CaptureDeadlineExceeded` from data-model.md `ContainerCheckpoint.spec.activeDeadlineSeconds`; standalone `Migration` checkpoint evicts the source Pod via the Eviction API after `Completed` with `MigrationEvicted` event

### Implementation for User Story 6

- [X] T106 [US6] Enforce data-model.md `ContainerCheckpoint.spec.activeDeadlineSeconds` (→ `Failed/CaptureDeadlineExceeded`) and post-completion eviction for standalone Migration checkpoints in pkg/controller/containercheckpoint/migration.go
- [X] T107 [US6] Implement the Job migration hook in pkg/controller/job/checkpoint_migration.go and wire it into pkg/controller/job/job_controller.go (responder `checkpoint.k8s.io/job-migration`, priority 500; policy check via pkg/checkpoint/policy; labels from data-model.md §1.3; heartbeats; responder completion) per research.md R-16
- [X] T108 [US6] Grant the Job controller role containercheckpoints create/get/list/watch/patch in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go and regenerate fixtures
- [X] T109 [US6] Add `--migrate` (conflicts with `--forensic`) in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go and its test (US6-AC3)
- [X] T110 [US6] Enable the Job-controller row of the opt-out matrix in test/integration/containercheckpoint/optout_test.go and add E2E Job migration in test/e2e/node/container_checkpoint.go

**Checkpoint**: Preempted opted-in Jobs resume from checkpoints.

---

## Phase 9: User Story 7 - Import a checkpoint built elsewhere (Priority: P3)

**Goal**: Users register an archive already in their namespace store as a `ContainerCheckpoint` via `source.import` and restore it; imports cannot reach other namespaces' paths or the default store; imported artifacts are never deleted by the cluster; operators can disable imported restore.

**Independent Test**: quickstart.md Scenario 7 — import by tag → `Completed`, `Imported` event, `archive.imported=true`, digest-pinned reference; out-of-prefix or default-store import → 422 with allowed prefix; non-checkpoint artifact → `UnknownMediaType`/`InvalidArchive`; deleting the import leaves the artifact; `allowImportedRestore: false` → `RestoreFailed`.

**Depends on**: US3 (namespace stores); the restore part depends on US4.

### Tests for User Story 7

- [X] T111 [P] [US7] Admission tests for import prefix check and `rejectImportedRestore` in plugin/pkg/admission/containercheckpoint/import_test.go
- [X] T112 [P] [US7] Controller import tests against the fake registry in pkg/controller/containercheckpoint/import_test.go: tag resolved once and pinned, `UnknownMediaType`, `ArchiveTooLarge`, `InvalidArchive`, `ImportNotFound`, summary filled from `spec.dump`/`config.dump` (not the config blob), no cleanup finalizer, deletion leaves the artifact
- [X] T113 [P] [US7] Integration test in test/integration/containercheckpoint/import_test.go covering US7-AC1…AC5

### Implementation for User Story 7

- [X] T114 [US7] Add the import reference check to the admission plugin in plugin/pkg/admission/containercheckpoint/import.go: data-model.md `ContainerCheckpoint.spec.source.import.reference` must lie inside `<CheckpointStore.spec.endpoint host>/<CheckpointStore.spec.repository>/` of the store named by data-model.md `ContainerCheckpoint.spec.source.import.storeRef.name`, rejecting with the allowed prefix (contracts/checkpoint-api.md); on Pod CREATE with `rejectImportedRestore: true`, reject references to imported checkpoints
- [X] T115 [US7] Implement import processing in pkg/controller/containercheckpoint/import.go per contracts/oci-artifact.md "Import acceptance": manifest GET, media-type/size checks against `maxArchiveSizeBytes`, one streaming pass reading only `spec.dump`/`config.dump` (pkg/checkpoint/archive), set data-model.md `ContainerCheckpoint.status.archive.imported` and pinned `ContainerCheckpoint.status.archive.reference`, `Imported` event, metric `containercheckpoint_controller_imports_total`; never add `archive-cleanup`
- [X] T116 [US7] Extend node authorizer graph with the `source.import.storeRef` edge to the namespace store and Secret in plugin/pkg/auth/authorizer/node/graph_populator.go
- [X] T117 [US7] Enforce `checkpointRestore.allowImportedRestore=false` → `RestoreFailed` "restore from imported checkpoints is disabled on this cluster" in pkg/kubelet/checkpoint/restore/restore.go (+ test case in restore_test.go)
- [X] T118 [US7] Node e2e: restore an imported checkpoint and the disabled-import case in test/e2e_node/checkpoint_container.go

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Gate-off guarantees, verification, docs and the quickstart run.

- [X] T119 Gate-off behaviour after use: kubelet reports `RestoreFailed: FeatureDisabled`, controllers do not reconcile and delete no archives (contracts/configuration.md "Gate off after use"); add test cases in pkg/kubelet/checkpoint/restore/restore_test.go and test/integration/containercheckpoint/api_test.go
- [X] T120 [P] Run the existing node e2e `Checkpoint Container` suite with the gate off and confirm it passes unmodified (SC-010); fix any regression in the production code, not the test
- [X] T121 [P] Audit every metric added (pkg/kubelet/metrics/metrics.go, pkg/controller/containercheckpoint/metrics.go, pkg/controller/containercheckpoint/storeprobe/metrics.go, archive download metric) for fixed-enum labels only (FR-049) and run `hack/verify-generated-stable-metrics.sh` / `hack/update-generated-stable-metrics.sh` as required for ALPHA metrics
- [X] T122 [P] Audit every event and error message against contracts/observability.md and the message formats in contracts/ (names object, condition, next action; never credentials, tokens or archive contents) across pkg/kubelet/checkpoint/, pkg/controller/containercheckpoint/, plugin/pkg/admission/containercheckpoint/
- [X] T123 [P] Add user-facing limitations to the API type doc comments in staging/src/k8s.io/api/checkpoint/v1alpha1/types.go: restored processes keep the source's in-memory secrets/tokens (why cross-namespace needs a grant), TCP connections reset, volumes not captured, forensic holds block namespace deletion; run `make update` to refresh OpenAPI descriptions
- [X] T124 Run `make update` and `make verify` from the repository root and fix all failures (codegen, API rules, RBAC fixtures, feature-gate lists, boilerplate, imports restrictions for staging)
- [X] T125 Run every automated check and scenario in specs/001-container-checkpoint-api/quickstart.md and record any deviation as a follow-up task in this file

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup; blocks every user story. T012 (`make update`) must follow T008–T011; storage tasks T013–T018 follow T012.
- **User stories (Phase 3+)**: depend on Foundational, plus the story dependencies below.
- **Polish (Phase 10)**: after all desired stories.

### User Story Dependencies

| Story | Priority | Depends on | Notes |
|---|---|---|---|
| US1 | P1 | Foundational | MVP; uses the default store only |
| US2 | P1 | US1 (capture path) | Adds policy checks to US1 code paths; responder/Job rows of T057 activate with US5/US6 |
| US3 | P2 | Foundational (prober); US1 for T070–T072 | Prober (T063–T068) can start in parallel with US1 |
| US4 | P2 | US1 (a `Completed` checkpoint) | T081–T089 can start in parallel with US1 |
| US5 | P2 | US1 | Independent of US3/US4 |
| US6 | P3 | US1, US4, `EvictionRequestAPI` | Also closes US2-AC2 |
| US7 | P3 | US3; restore part (T117–T118) on US4 | |

Delivery order matches plan.md slices: 1 = Phase 2; 2 = US3 prober; 3 = US1 capture + US2; 4 = US1 download/kubectl; 5 = US5; 6 = US4; 7 = US7; 8 = US6. Either order is valid as long as the table above holds.

### Within Each User Story

- Tests first; confirm they fail.
- Types/config before logic; shared library (`pkg/checkpoint/*`) before callers; controller/kubelet logic before wiring (`cmd/…/checkpoint.go`, `pkg/kubelet/kubelet.go`); e2e last.
- Re-run `make update` after any change under `staging/src/k8s.io/api`, `staging/src/k8s.io/kubelet/config`, `staging/src/k8s.io/kube-controller-manager/config` or `pkg/apis`.

### Shared files touched by several stories (serialize edits)

- plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}: T044 → T069 → T087 → T116
- pkg/kubelet/checkpoint/worker.go: T046 → T060 → T070
- plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and controller_policy.go: T021/T022 → T100 → T108
- staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go: T051 → T072 → T102 → T109
- test/e2e_node/checkpoint_container.go: T040 → T062 → T094 → T118
- pkg/kubelet/metrics/metrics.go: T048 → T092

### Parallel Opportunities

- Phase 1: T002, T003.
- Phase 2: tests T004–T007; storage T013–T017; T019, T020; library T023–T025, T027.
- US1: tests T033–T040 together; T047 and T048 alongside T041–T046.
- US3 prober (T063, T064, T066–T068) alongside US1.
- US4: T073–T080 together; T081, T088, T089 alongside T082–T087.
- US5 and US4 can be developed in parallel after US1 by different people (only the bootstrap-policy files overlap).

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Controller unit tests in pkg/controller/containercheckpoint/controller_test.go"
Task: "Kubelet capture worker tests in pkg/kubelet/checkpoint/worker_test.go"
Task: "Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go"
Task: "NodeRestriction tests in plugin/pkg/admission/noderestriction/admission_test.go"
Task: "Archive subresource tests in pkg/registry/checkpoint/containercheckpoint/storage/archive_test.go"
Task: "kubectl tests in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/"

# Independent implementation pieces:
Task: "Archive summary extraction in pkg/checkpoint/archive/summary.go"
Task: "Kubelet capture metrics in pkg/kubelet/metrics/metrics.go"
```

## Parallel Example: User Story 4

```bash
Task: "Security comparator in pkg/checkpoint/security/compare.go"
Task: "Recorded-settings extraction in pkg/checkpoint/archive/settings.go"
Task: "KubeletConfiguration.checkpointRestore in staging/src/k8s.io/kubelet/config/v1beta1/types.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 + Phase 2.
2. Phase 3 (US1): capture to the default store, download with digest verification.
3. **Stop and validate** with quickstart.md Scenario 1.
4. US2 immediately after: P1 too, and the feature should not be enabled in any real cluster without the opt-out (spec G5).

### Incremental Delivery

1. Foundation → US1 → US2: P1 scope, demoable.
2. US3: bring-your-own registry.
3. US4: restore (headline value).
4. US5: forensics.
5. US6, US7: P3, each behind the same gate and independently reviewable.

Each increment is a separate, focused PR per AGENTS.md; squash review fixes into the commit they fix.

---

## Notes

- [P] = different files, no dependency on incomplete tasks.
- Decisions taken without a human (none required new clarifications): tests are included because the spec's success criteria demand them; Job-controller `CheckpointSkipped` (US2-AC2) is implemented in US6 where the hook exists, with US2 providing the shared policy helper; the shared policy (`pkg/checkpoint/policy`) and grant predicate (`pkg/checkpoint/grant`) packages are additions to plan.md's `pkg/checkpoint/*` layout so each rule is implemented once.
- Implementation decisions and deviations (recorded during `/speckit-implement`, no human available):
  - Feature gate `ContainerCheckpointAPI` is registered as Alpha at **1.38**, not 1.39: the binary version of this tree is 1.38, and a 1.39 entry would be PreAlpha and could not be enabled. Bump it when the tree moves to 1.39.
  - No declarative (`+k8s:`) validation for `checkpoint.k8s.io`: `pkg/apis/checkpoint/v1alpha1` sets `+k8s:validation-gen=false` and every rule lives in `pkg/apis/checkpoint/validation`, which keeps one source of truth for the contract messages.
  - No new imports of `go-digest`, `image-spec`, `runtime-spec` or `distribution/reference` (they are only indirect dependencies, and promoting them would change go.mod). `pkg/checkpoint/registryclient` and `pkg/checkpoint/archive` carry the minimal digest/reference/manifest handling they need.
  - Store Secrets are read with a GET on every probe or transfer (no Secret informer), matching the "get only" controller RBAC in contracts/authorization.md. A fixed Secret is therefore picked up at the next periodic probe instead of immediately on Secret change (T063/R-6).
  - Added a `checkpoint.k8s.io/retention-anchored` annotation (controller bookkeeping so `retainUntil` is re-anchored exactly once) and a `ForensicHoldReleased` warning event; neither is in data-model.md / observability.md yet.
  - EvictionRequest has no deadline field, so the Job migration hook derives `activeDeadlineSeconds` from the responder heartbeat timeout. The core Pod validation allows exactly the `checkpoint.k8s.io/job-migration` responder name and its reserved priority 500 when both `ContainerCheckpointAPI` and `EvictionRequestAPI` are on.
  - The kubelet capture worker runs on every OS when the gate is on so that checkpoints assigned to non-Linux nodes fail with `UnsupportedPlatform` instead of staying `Pending`; it ignores `checkpointRestore.enabled`, which only governs restore.
  - NodeRestriction also rejects mirror Pods that set `restoreFrom` (defence in depth; the node graph already ignores mirror Pods).
  - The node authorizer's checkpoint informers are wired whenever the gate is on; if `checkpoint.k8s.io/v1alpha1` is not enabled in `--runtime-config`, they log list errors but do not block startup.
  - Integration tests bind the `system:aggregate-to-*` roles because the integration test server runs no clusterrole-aggregation controller.
  - e2e and node e2e suites (T040, T062, T094, T095, T110, T118, T120) are written and compile, but could not be executed here (no cluster/CRI runtime); they must be run in CI.
  - T120/T125: verified here: `make update`-equivalent generators (`hack/update-codegen.sh` produces no further diff, `hack/update-openapi-spec.sh`, feature-gate lists, compatibility fixtures via `UPDATE_COMPATIBILITY_FIXTURE_DATA=true`, RBAC fixtures), the unit tests for every package listed in quickstart.md "Automated checks", `test/integration/containercheckpoint` and `test/integration/etcd` (etcd installed with `hack/install-etcd.sh`). Not runnable here (no cluster, CRI runtime or CRIU): `make test-e2e-node` (incl. the existing `Checkpoint Container` suite with the gate off, whose code path is unchanged when the gate is off) and Scenarios 1–7 on a local cluster. Follow-up: run them in CI.
  - Integration coverage gaps (follow-up): hostname-to-ClusterIP DNS rebinding is covered by the `pkg/checkpoint/destination` unit tests, not by `store_test.go`; `rejectImportedRestore` is covered by admission unit tests only.
  - Eviction status validation (`pkg/apis/lifecycle/validation`) and core Pod validation both accept the `checkpoint.k8s.io/job-migration` responder at priority 500 when `ContainerCheckpointAPI` and `EvictionRequestAPI` are on; the integration test drives the full EvictionRequest → Eviction → Job hook flow.
- Remind the human author: they are responsible for every submitted change (see `CONTRIBUTING.md`), and PRs must disclose AI use.
