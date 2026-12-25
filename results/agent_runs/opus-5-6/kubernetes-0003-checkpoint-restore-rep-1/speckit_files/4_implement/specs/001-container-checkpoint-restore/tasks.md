---

description: "Task list for the Container Checkpoint & Restore API"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-restore/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R20), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires relevant tests, and the plan's "Test focus" names the areas that need negative tests. No task exists only for coverage.

**Organization**: Tasks are grouped by user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Touches different files from its neighbours and depends on no unfinished task in its group
- **[Story]**: The user story the task serves (US1 to US7)
- Paths are relative to the repository root. **(new)** marks a file or directory that does not exist yet

## Conventions for every task

- **Field rules**: `data-model.md` is the only source for field constraints. A citation such as `data-model.md` `CheckpointStore.spec.endpoint` means "implement the rule in that row"; tasks do not repeat the rule.
- **Generated files**: never edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `api/openapi-spec/` or `api/discovery/` by hand. Tasks that change types name the `make update` step.
- **New Go files** start with the header from `hack/boilerplate/boilerplate.go.txt`. Staging code never imports `k8s.io/kubernetes`.
- **Gate**: everything is behind `ContainerCheckpointAPI`, except the refusal in T067.
- **Commits**: story tests are listed first and should fail first, but commit each test together with the code that makes it pass, so that no commit is known to be broken.

## Decisions made while generating tasks

Nobody was available to answer questions. These choices fill gaps between the documents.

1. **MVP is Story 1 plus Story 2.** The plan forbids merging capture without the opt-out checks.
2. **Unfinished paths fail closed.** `Forensic` creation is refused until Story 4 adds holds, and imports are refused until Story 7 (T027). T089 and T116 lift these. Sharing across namespaces is likewise refused until T065.
3. **`Migration` stop is in Story 1.** FR-004 covers it, and `kubectl checkpoint --migrate` works without a Job. Story 6 only adds the Job integration.
4. **A basic store probe is foundational**, because Story 1 needs a *ready* default store. Story 5 adds the push check, fairness and full diagnosis.
5. **The preemption capture runs before the container's `preStop` hook.** Research R15 only says `StopContainer` is delayed; a hook that shuts the application down first would make the capture useless. The hook still runs within the same grace period.
6. **User documentation**: the website is another repository. Here the FR-058 statements go into API field documentation and `kubectl` help (T122).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, dependencies and test scaffolding

- [X] T001 Add the `ContainerCheckpointAPI` gate (alpha, off, introduced in 1.39, depends on `ContainerCheckpoint` and `NodeDeclaredFeatures`) in `pkg/features/kube_features.go`, then run `make update` to refresh `test/compatibility_lifecycle/reference/`
- [X] T002 [P] Make `github.com/opencontainers/go-digest` and `github.com/opencontainers/image-spec` direct dependencies with `hack/pin-dependency.sh` and `hack/update-vendor.sh`, at the versions already vendored; confirm `vendor/modules.txt` gains no new module
- [X] T003 [P] Add the `ContainerCheckpointAPI` e2e feature label in `test/e2e/feature/feature.go`
- [X] T004 [P] Create an in-process TLS registry for tests in `pkg/checkpoint/registry/testing/registry.go` (new): token flow, blob upload sessions, manifests, delete, request log, and switches for wrong credentials, redirects, HTML bodies, slow responses, oversized bodies and digest corruption

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API group, storage, and the shared store, destination and credential code

**⚠️ CRITICAL**: No user story can start until this phase is complete

### API group

- [X] T005 Define the external types for all four kinds, with declarative validation tags, reason constants from `contracts/api.md`, the finalizer name and the annotation keys, in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`, `register.go` and `doc.go` (new). Every field in the `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and `CheckpointDestinationReview` tables of `data-model.md` must be present, including `ContainerCheckpoint.status.reason`, `ContainerCheckpoint.status.conditions`, `CheckpointStore.status.conditions`, `CheckpointStore.status.observedGeneration` and `ClusterCheckpointStore.status.conditions`
- [X] T006 Define the internal types, registration and install package in `pkg/apis/checkpoint/types.go`, `register.go`, `doc.go`, `install/install.go`, `v1alpha1/register.go` and `v1alpha1/doc.go` (new), using `pkg/apis/lifecycle` as the template
- [X] T007 Add the default for `data-model.md` `ContainerCheckpoint.spec.purpose` (Pod sources only) in `pkg/apis/checkpoint/v1alpha1/defaults.go` (new), and the field-label conversion that makes `data-model.md` `ContainerCheckpoint.status.nodeName` selectable in `pkg/apis/checkpoint/v1alpha1/conversion.go` (new)
- [X] T008 Register the group in `hack/lib/init.sh`, `pkg/api/testing/install.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `cmd/kube-apiserver/app/aggregator.go` and `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T009 Run `make update` to generate deepcopy, conversion, defaults, validations, protobuf, OpenAPI, clientset, listers, informers and apply configurations for `staging/src/k8s.io/api/checkpoint/v1alpha1/` and `pkg/apis/checkpoint/`; list any API-rule exceptions that need a reviewer's agreement (depends on T005 to T008)

### Validation and storage

- [X] T010 Implement `ContainerCheckpoint` validation in `pkg/apis/checkpoint/validation/validation.go` (new). Spec rules, from `data-model.md`: `ContainerCheckpoint.spec.source`, `ContainerCheckpoint.spec.source.pod.name`, `ContainerCheckpoint.spec.source.pod.uid`, `ContainerCheckpoint.spec.source.pod.containerName`, `ContainerCheckpoint.spec.source.import.reference`, `ContainerCheckpoint.spec.purpose`, `ContainerCheckpoint.spec.storeName`, `ContainerCheckpoint.spec.allowedNamespaces`, `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`, `ContainerCheckpoint.spec.retentionSeconds`, `ContainerCheckpoint.spec.retainUntil`. The error for a `Forensic` request with a store name explains that forensic captures use the default store
- [X] T011 Add `ContainerCheckpoint` status validation in `pkg/apis/checkpoint/validation/validation.go`. Rules, from `data-model.md`: `ContainerCheckpoint.status.phase` (including the transition diagram), `ContainerCheckpoint.status.message`, `ContainerCheckpoint.status.origin`, `ContainerCheckpoint.status.podUID`, `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.store`, `ContainerCheckpoint.status.summary`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.size`, `ContainerCheckpoint.status.archive.manifestDigest`. In addition, fields set at acceptance or assignment cannot change once set
- [X] T012 Add store and review validation in `pkg/apis/checkpoint/validation/validation.go`. Rules, from `data-model.md`: `CheckpointStore.spec.endpoint`, `CheckpointStore.spec.repository`, `CheckpointStore.spec.credentialSecretName`, `CheckpointStore.spec.caBundle`, `ClusterCheckpointStore.spec.endpoint` and `ClusterCheckpointStore.spec.caBundle` (both as `CheckpointStore`), `ClusterCheckpointStore.spec.repository`, `ClusterCheckpointStore.spec.credentialSecretRef`, `CheckpointDestinationReview.spec.address`, `CheckpointDestinationReview.spec.port`, `CheckpointDestinationReview.spec.host`, `CheckpointDestinationReview.spec.clusterStoreName`
- [X] T013 Write table tests for T010 to T012 in `pkg/apis/checkpoint/validation/validation_test.go` (new) and declarative validation tests in `test/declarative_validation/checkpoint/` (new), covering each immutable field, endpoints with user info, tag references, wildcard namespaces, and every backward phase transition
- [X] T014 [P] Implement `ContainerCheckpoint` strategy and storage with a `/status` subresource in `pkg/registry/checkpoint/containercheckpoint/strategy.go` and `storage/storage.go` (new): reset status on create, add the finalizer described under "Finalizer" in `data-model.md` to captures only, and apply the configured default for `data-model.md` `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`. Add `strategy_test.go` and `storage/storage_test.go`
- [X] T015 [P] Implement `CheckpointStore` strategy and storage with `/status` in `pkg/registry/checkpoint/checkpointstore/strategy.go` and `storage/storage.go` (new), with tests
- [X] T016 [P] Implement `ClusterCheckpointStore` strategy and storage with `/status` in `pkg/registry/checkpoint/clustercheckpointstore/strategy.go` and `storage/storage.go` (new), refusing a second default per `data-model.md` `ClusterCheckpointStore.spec.default`, with tests

### Destination rules, credentials and registry client

- [X] T017 [P] Implement the pure address evaluator in `pkg/checkpoint/destination/evaluator.go` (new), with the order and built-in deny list from research R7, unwrapping IPv4-mapped, NAT64 and 6to4 addresses first. `evaluator_test.go` covers every listed address class, operator allow and deny precedence, and the cluster-store exemption not applying to another host, port or namespace store
- [X] T018 Implement the API server's address source in `pkg/checkpoint/destination/cluster_addresses.go` (new): informers for Nodes, Pods (indexed by IP), Services and ServiceCIDRs, plus `kubernetes` EndpointSlices and etcd addresses. Any unsynced informer means "refuse" (depends on T017)
- [X] T019 Implement the review REST handler in `pkg/registry/checkpoint/destinationreview/storage.go` (new), returning only what `data-model.md` `CheckpointDestinationReview.status.allowed` and `CheckpointDestinationReview.status.reason` permit, and count `checkpoint_destination_reviews_total`. Test that a denial does not reveal the matching rule (depends on T018)
- [X] T020 Implement the review client and the connect-time dialer in `pkg/checkpoint/destination/dialer.go` (new) with `net.Dialer.ControlContext`, one check per new connection, and refusal on error or timeout. `dialer_test.go` covers DNS rebinding and a review API that fails (depends on T017)
- [X] T021 [P] Implement store credential lookup in `pkg/checkpoint/credentials/credentials.go` (new): the namespace store's Secret with an *empty* base keyring, and `AuthFailed` when nothing matches (research R6). `credentials_test.go` must prove there is no fallback when node credentials exist for the same host
- [X] T022 [P] Implement message formatting and sanitising in `pkg/checkpoint/registry/message.go` (new) per "Messages" in `contracts/registry.md`. `message_test.go` covers control characters, secrets in URLs, login pages, truncation at a UTF-8 boundary, and hidden addresses
- [X] T023 Implement the registry client in `pkg/checkpoint/registry/client.go`, `auth.go` and `manifest.go` (new) following every row of "Client rules" and the artifact format in `contracts/registry.md`: ping, token, streaming push, manifest push and get, verified blob streaming, delete. Errors carry the failing step and a store reason from `contracts/api.md` (depends on T020, T022)
- [X] T024 Test the client in `pkg/checkpoint/registry/client_test.go` (new) against the T004 registry: redirect limit, no credentials to another host on redirect, token service or upload location, own token scope, HTTPS on every hop, ignored proxy variables, bounded bodies, digest mismatch, and constant memory for a large blob (depends on T004, T023)

### Wiring

- [X] T025 Add the API server flags from `contracts/cli-and-config.md` (allowed and denied CIDRs, default TTL and forensic retention, download limits) with validation in `pkg/controlplane/apiserver/options/options.go` and `validation.go`, and pass them through `cmd/kube-apiserver/app/config.go`
- [X] T026 Implement the REST storage provider in `pkg/registry/checkpoint/rest/storage_checkpoint.go` (new) and register the group, alpha version and evaluator in `pkg/controlplane/instance.go`; update `pkg/controlplane/instance_test.go` and `test/integration/etcd/data.go` (depends on T014 to T016, T019, T025)
- [X] T027 Implement the purpose-check storage wrapper in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` (new), modelled on `pkg/registry/rbac/clusterrole/policybased`: `Diagnostic` and `Migration` need the verb `capture`. Refuse `Forensic` and imports with a "not yet supported" error, and refuse any non-empty `data-model.md` `ContainerCheckpoint.spec.allowedNamespaces` until T065. Add `storage_test.go`, and use the wrapper in `rest/storage_checkpoint.go` (depends on T014, T026)
- [X] T028 Add gated rules for `view`, `edit`, `admin` and `system:nodes` from the authorization table in `contracts/api.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, granting no `/status` to users, and regenerate `testdata/cluster-roles-featuregates.yaml` as `policy_test.go` describes
- [X] T029 [P] Add table printers for the three stored kinds in `pkg/printers/internalversion/printers.go` with tests in `printers_test.go`: phase, reason, purpose, node, size and age for checkpoints; endpoint, ready, reason and default for stores
- [X] T030 Add controller configuration and flags from `contracts/cli-and-config.md` in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `pkg/controller/checkpoint/config/` (new), `pkg/controller/apis/config/types.go`, `pkg/controller/apis/config/v1alpha1/defaults.go`, `cmd/kube-controller-manager/app/options/checkpointcontroller.go` (new), `options.go` and `options_test.go`; run `make update`
- [X] T031 Implement the basic store controller in `pkg/controller/checkpoint/store/controller.go` (new): probe on create, change and interval using ping, token and a pull-scoped request, and write `Ready` with `data-model.md` `CheckpointStore.status.lastProbeTime`. Register it in `cmd/kube-controller-manager/app/checkpoint.go` (new), `controller_descriptor.go`, `controllermanager_test.go` and `cmd/kube-controller-manager/names/controller_names.go`, and add its role to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` (depends on T021, T023, T026, T030)
- [X] T032 Create the integration test package in `test/integration/checkpoint/main_test.go` and `util_test.go` (new) with an API server that has the gate and group on, the T004 registry, and a node-identity client that plays the kubelet; add `api_test.go` (new) covering discovery, CRUD, the `status.nodeName` selector and gate-off absence of the group (depends on T026, T031)

**Checkpoint**: The group is served, stores become `Ready`, and nothing captures yet

---

## Phase 3: User Story 1 - Capture a running container without node access (Priority: P1) 🎯 MVP (with Story 2)

**Goal**: A user with `edit` captures a running container into the default store, follows progress, and downloads a verified archive.

**Independent Test**: With a default store configured, a user with only `edit` in one namespace captures a running container, sees `Completed`, and downloads an archive whose digest matches the reported one.

### Tests for User Story 1

- [X] T033 [P] [US1] Write controller tests in `pkg/controller/checkpoint/checkpoint/controller_test.go` (new): UID pinning, Pod replaced under the same name, static Pod, wrong Pod or container state, missing or conflicting default store, per-container queue order, deadline plus two minutes, expiry, shared digests, and release one hour after failed deletion
- [X] T034 [P] [US1] Write capture agent tests in `pkg/kubelet/containercheckpoint/agent_test.go` (new) with the fake runtime: success, low disk, oversized archive, runtime that stops the container, upload failure, deadline, object deleted mid-capture, and kubelet restart in each phase. Every case asserts an empty captures directory and an untouched `/var/lib/kubelet/checkpoints`
- [X] T035 [P] [US1] Write integration tests in `test/integration/checkpoint/capture_test.go` (new): full lifecycle with the fake node, the first scenario set of Story 1, `view` refused on `/archive`, download digest and headers, abort on corrupted content, `409` before completion, `429` with `Retry-After`, and other API requests served while the download limit is reached

### Implementation for User Story 1

- [X] T036 [US1] Add `CheckpointContainerRequest.max_archive_size_bytes`, `RuntimeHandlerFeatures.container_checkpoint` and the "container keeps running" wording to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` per `contracts/cri.md`; run `make update`. The existing node endpoint keeps sending zero
- [X] T037 [US1] Support the new fields in `staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go` and `staging/src/k8s.io/cri-client/pkg/fake/fake_runtime.go` (write a real file at the requested path, honour the limit), and expose the handler feature through `pkg/kubelet/container/runtime.go` and `pkg/kubelet/kuberuntime/helpers.go` (depends on T036)
- [X] T038 [P] [US1] Add the `containerCheckpoint` section from `contracts/cli-and-config.md` to `staging/src/k8s.io/kubelet/config/v1beta1/types.go`, `pkg/kubelet/apis/config/types.go`, `pkg/kubelet/apis/config/v1beta1/defaults.go`, `pkg/kubelet/apis/config/validation/validation.go` and `pkg/kubelet/apis/config/fuzzer/fuzzer.go`, with tests; run `make update`
- [X] T039 [US1] Add the declared feature `ContainerCapture` in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercapture/feature.go` and `feature_test.go` (new), register it in `features/registry.go`, and feed it the runtime flag and the `capture` setting in `pkg/kubelet/kubelet_node_declared_features.go` (depends on T037, T038)
- [X] T040 [US1] Implement acceptance, queueing and assignment in `pkg/controller/checkpoint/checkpoint/controller.go` and `queue.go` (new): live Pod read, state and store checks, node support check, one capture in flight per container, default store path per namespace. Write `data-model.md` `ContainerCheckpoint.status.podUID` before queueing, then `ContainerCheckpoint.status.nodeName`, `ContainerCheckpoint.status.store`, `ContainerCheckpoint.status.captureDeadline`, `ContainerCheckpoint.status.maxArchiveBytes` and `ContainerCheckpoint.status.origin` (all in `data-model.md`)
- [X] T041 [US1] Implement deadline enforcement and expiry in `pkg/controller/checkpoint/checkpoint/lifecycle.go` (new), using `data-model.md` `ContainerCheckpoint.status.completionTime` and `ContainerCheckpoint.spec.ttlSecondsAfterCompletion`; failed captures expire too (depends on T040)
- [X] T042 [US1] Implement archive deletion in `pkg/controller/checkpoint/checkpoint/deletion.go` (new) per research R11: one lock per normalised endpoint and repository, a search for other references, retry with the `ArchiveDeleted` condition from `data-model.md` `ContainerCheckpoint.status.conditions`, late uploads after failure, and release after one hour with an `ArchiveOrphaned` event and log entry. A deleted store or Secret counts as a failing store (depends on T040)
- [X] T043 [US1] Register the checkpoint controller in `cmd/kube-controller-manager/app/checkpoint.go`, `controller_descriptor.go` and `cmd/kube-controller-manager/names/controller_names.go`, with its role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` (depends on T041, T042)
- [X] T044 [US1] Add the `capture` vertex to `plugin/pkg/auth/authorizer/node/graph.go`, `graph_populator.go` and `node_authorizer.go` per research R8, plus list and watch by `status.nodeName`, and pass the informers in `pkg/kubeapiserver/authorizer/config.go`. Tests in `graph_test.go` and `node_authorizer_test.go`: access ends at a terminal phase, no access for other nodes, and a cluster store's Secret is never readable
- [X] T045 [US1] Limit node status writes in `plugin/pkg/admission/noderestriction/admission.go` to the fields whose writer is "node" or "both" in the status table of `data-model.md` and to forward transitions, with tests in `admission_test.go`
- [X] T046 [US1] Implement the node-local state directory in `pkg/kubelet/containercheckpoint/state.go` (new) with the paths, modes and cleanup in "Node-local state" of `data-model.md`, using `pkg/kubelet/checkpointmanager` for the `state` file; test in `state_test.go`
- [X] T047 [US1] Implement the capture agent in `pkg/kubelet/containercheckpoint/agent.go` (new): filtered watch, concurrency limit, free-disk check, live Pod read with UID check, runtime call with size limit and deadline, and the check that container ID, state and start time are unchanged. Write `data-model.md` `ContainerCheckpoint.status.captureTime` and `ContainerCheckpoint.status.summary`, taking the image identity from the runtime status (depends on T037, T038, T046)
- [X] T048 [US1] Implement hashing and upload in `pkg/kubelet/containercheckpoint/upload.go` (new). Write `data-model.md` `ContainerCheckpoint.status.archive.manifestDigest` before the manifest push. Use the credential provider without ServiceAccount coordinates for the default store and T021 for namespace stores; remove local files on every outcome (depends on T047)
- [X] T049 [US1] Implement the `Migration` stop in `pkg/kubelet/containercheckpoint/migrate.go` (new): persist the entry, call `StopContainer` after a successful upload, and only then report `Completed`. Consult the entry in `ShouldContainerBeRestarted` (`pkg/kubelet/container/helpers.go`) and `computePodActions` (`pkg/kubelet/kuberuntime/kuberuntime_manager.go`), and report `Terminated` with reason `Migrated` in `pkg/kubelet/kubelet_pods.go`. Tests cover a failed upload (keeps running) and a kubelet restart (no revival) (depends on T048)
- [X] T050 [US1] Start the agent from `pkg/kubelet/kubelet.go` when the gate is on, a client exists and capture is not disabled; clean `captures/` at start (depends on T047, T048)
- [X] T051 [US1] Implement `GET .../archive` as a `rest.Connecter` in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` (new) per research R16 and item 6 of "Behaviour that must hold" in `contracts/api.md`: headers, limits per server and per user, stall timeout, hash while streaming, abort on mismatch. Register it in `pkg/registry/checkpoint/rest/storage_checkpoint.go` and add `archive` to the long-running subresources in `pkg/controlplane/apiserver/config.go`
- [X] T052 [US1] Implement `kubectl checkpoint` and `kubectl checkpoint download` in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` and `download.go` (new) per `contracts/cli-and-config.md`, without `--forensic`, `--retain` and `--allow-namespace`, and register the command in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Tests in `checkpoint_test.go` and `download_test.go` cover mismatch, truncation, interrupt, an existing target and file mode
- [X] T053 [US1] Add the capture, deletion and download metrics and the checkpoint events from `contracts/cli-and-config.md` in `pkg/controller/checkpoint/metrics/metrics.go` (new) and `pkg/registry/checkpoint/containercheckpoint/storage/metrics.go` (new), and the `checkpoint.k8s.io/purpose` audit annotation in `policybased/storage.go`

**Checkpoint**: Capture and download work. **Do not merge T047 to T050 before Phase 4 is complete**

---

## Phase 4: User Story 2 - Opted-out workloads are never captured (Priority: P1) 🎯 MVP

**Goal**: The Pod annotation `checkpoint.k8s.io/policy` blocks every capture, for every requester and purpose, and cannot be undone on a Pod.

**Independent Test**: Annotate a Pod and request captures of each supported purpose as developer, controller and cluster operator. All fail with `PolicyNever`, and nothing appears on the node or in any store. (Responder and Job cases are added by T089 and T109.)

### Tests for User Story 2

- [X] T054 [P] [US2] Write integration tests in `test/integration/checkpoint/optout_test.go` (new): adding the annotation is allowed; changing or removing it is refused through `pods`, `pods/status`, `pods/ephemeralcontainers`, `pods/dynamic` and `pods/binding`, one case each; values `Never`, `never` and empty all fail capture with `PolicyNever`; the registry log stays empty

### Implementation for User Story 2

- [X] T055 [US2] Enforce `data-model.md` `Pod.metadata.annotations[checkpoint.k8s.io/policy]` in `ValidatePodSpecificAnnotationUpdates` in `pkg/apis/core/validation/validation.go`, through a `PodValidationOptions` field set from the gate in `pkg/api/pod/util.go`. Test each caller in `validation_test.go`
- [X] T056 [US2] Pass the same option on the binding path in `pkg/registry/core/pod/storage/storage.go`, which today uses empty options, with a test in `storage_test.go` (depends on T055)
- [X] T057 [US2] Add the shared opt-out check (key present means opted out) in `pkg/checkpoint/policy/policy.go` (new) with tests. Use it on the live Pod in `pkg/controller/checkpoint/checkpoint/controller.go`, at acceptance and again at assignment; a failed Pod read gives `PolicyUnknown` and no assignment
- [X] T058 [US2] Use the check in `pkg/kubelet/containercheckpoint/agent.go` on a live `GET` that is the last step before the runtime call. Add cases to `agent_test.go`: annotation added between assignment and capture, for each purpose; Pod read failing; no runtime call and no file in either case (depends on T047, T057)

**Checkpoint**: MVP. Stories 1 and 2 can merge together

---

## Phase 5: User Story 3 - Restore a warmed workload, including across namespaces (Priority: P1)

**Goal**: A container with `restoreFrom` resumes from a checkpoint, across namespaces only with consent, never beyond its Pod's admitted settings and never with a cold start.

**Independent Test**: Restore a checkpoint in its own namespace; then restore it from a second namespace before and after the source namespace allows it. Until a runtime implements `RestoreContainer`, this uses the fake runtime.

### Tests for User Story 3

- [X] T059 [P] [US3] Write settings comparison tests in `pkg/kubelet/containercheckpoint/settings_test.go` (new): one refusal and one pass per row of the "Refuse when" table in `contracts/cri.md`, every entry in `undetermined`, nil settings, narrowing differences, and event text that names settings but not values
- [X] T060 [P] [US3] Write restore tests in `pkg/kubelet/containercheckpoint/restore_test.go` (new): live read before every restore including cached archives, consent withdrawn with a cached copy, the same message for 403 and 404, digest mismatch, wrong image, one download for many waiting containers, `CheckpointNotReady` then success, and `Unimplemented` from the runtime
- [X] T061 [P] [US3] Write integration tests in `test/integration/checkpoint/restore_authorization_test.go` (new) with a node identity: consent given and withdrawn, identical responses for missing and forbidden, mirror Pod gives no access, restoring node cannot write status, a Deployment's Pods need no extra rights, and binding or creating on a node without `ContainerRestore` is refused

### API and authorization

- [X] T062 [US3] Add `data-model.md` `Container.restoreFrom` to `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`, also in `EphemeralContainerCommon`, which must stay identical to `Container`; run `make update`
- [X] T063 [US3] Validate `data-model.md` `Container.restoreFrom` in `pkg/apis/core/validation/validation.go` for Pods and Pod templates, and drop it when the gate is off and the old object does not use it in `pkg/api/pod/util.go`. Tests in both packages cover init, ephemeral, `pods/dynamic`, mirror and Windows Pods, and updates that keep an existing value with the gate off (depends on T062)
- [X] T064 [US3] Reject static Pods with `restoreFrom` in `pkg/kubelet/config/common.go`, whatever the gate, with a test in `common_test.go` (depends on T062)
- [X] T065 [US3] Replace the temporary refusal of `data-model.md` `ContainerCheckpoint.spec.allowedNamespaces` in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` with the sharing check from research R9, on create and update, and add the audit annotation listing the namespaces. Test that `update` without archive access cannot share
- [X] T066 [US3] Add `grant` vertices and restore edges to `plugin/pkg/auth/authorizer/node/graph.go`, `graph_populator.go` and `node_authorizer.go` per research R8, placed after the mirror-Pod short-circuit in `AddPod`. Tests cover both event orders, consent changes, Pod deletion, store or Secret changes, and that restore paths never authorize `/status` (depends on T044, T062)

### Runtime interface and node support

- [X] T067 [US3] Refuse containers with `restoreFrom`: return `RestoreFailed` in `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go`. Until T076 this applies always; afterwards, whenever the gate is off or restore is unavailable. The check is deliberately outside the gate (FR-054). Test in `kuberuntime_container_test.go` that `CreateContainer` is never called (depends on T062)
- [X] T068 [US3] Add `RestoreContainer`, its messages, `RuntimeHandlerFeatures.container_restore` and the runtime obligations as comments to `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` per `contracts/cri.md`; run `make update` (depends on T036)
- [X] T069 [US3] Implement the call in `staging/src/k8s.io/cri-api/pkg/apis/services.go`, `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`, `pkg/kubelet/metrics/cri/instrumented_services.go` and `test/e2e_node/criproxy/proxy_runtime_service.go`, and in the fakes `staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go` and `staging/src/k8s.io/cri-client/pkg/fake/fake_runtime.go`, where the returned settings can be set by tests. The client requires a deadline and preserves gRPC codes (depends on T068)
- [X] T070 [US3] Add the declared feature `ContainerRestore`, inferred from `restoreFrom`, in `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containerrestore/feature.go` and `feature_test.go` (new); register it in `features/registry.go` and feed it from `pkg/kubelet/kubelet_node_declared_features.go`. The setting can disable restore but never assert it (depends on T062, T069)
- [X] T071 [US3] Refuse `pods/binding`, and Pod creation with `nodeName` set, for a Pod with `restoreFrom` on a node without `ContainerRestore`, in `plugin/pkg/admission/nodedeclaredfeatures/admission.go`, with tests including an unknown node (depends on T070)

### Kubelet restore path

- [X] T072 [P] [US3] Implement the bounded metadata reader in `pkg/checkpoint/archive/reader.go` (new): read only named metadata entries from a tar stream, with limits on expanded size, entry count and metadata size, and sanitised strings. Declare only the JSON fields that are needed instead of adding a dependency. `reader_test.go` covers path traversal, links, very many entries, gzip bombs, truncation and control characters, plus a fuzz target
- [X] T073 [P] [US3] Implement the settings comparison in `pkg/kubelet/containercheckpoint/settings.go` (new) as one pure function over `ContainerConfig` and `RestoredSettings` (depends on T069)
- [X] T074 [US3] Implement the archive cache in `pkg/kubelet/containercheckpoint/cache.go` (new) with the rules for `cache/` in "Node-local state" of `data-model.md`; test eviction, entries in use, idle removal, size `0`, and restart in `cache_test.go` (depends on T046)
- [X] T075 [US3] Implement the restore manager in `pkg/kubelet/containercheckpoint/restore.go` (new): live read, own check of the namespace list, phase check, background download with one transfer per digest, verification, image identity (research R13), and environment comparison by variable name using T072. Return typed errors for the three `Waiting` reasons in `contracts/api.md` (depends on T069, T072, T074)
- [X] T076 [US3] Call the restore manager and `RestoreContainer` in place of `CreateContainer` in `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go`, then compare settings and call `RemoveContainer` on refusal. Every restart restores again. Extend `kuberuntime_container_test.go`: sidecars start while a download runs, and no path leads from a failed restore to `CreateContainer` (depends on T067, T073, T075)
- [X] T077 [US3] Wire the restore manager in `pkg/kubelet/kubelet.go`, and add the restore metrics in `pkg/kubelet/metrics/metrics.go` and the Pod events from `contracts/cli-and-config.md` in `pkg/kubelet/events/event.go` (depends on T076)
- [X] T078 [US3] Add repeated `--allow-namespace` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` with a warning that sharing a checkpoint shares its secrets; extend `checkpoint_test.go`
- [X] T079 [US3] Add node e2e tests in `test/e2e_node/container_checkpoint_restore_test.go` (new) using the CRI proxy: restore success, wider settings refused before `StartContainer`, `Unimplemented`, and restart after exit; skip with a clear message when the runtime lacks support (depends on T077)

**Checkpoint**: Restore works against the fake runtime in one namespace and across namespaces

---

## Phase 6: User Story 4 - Preserve forensic evidence (Priority: P2)

**Goal**: A responder captures evidence with a retention period, and nobody below cluster operator can remove or shorten it.

**Independent Test**: As a responder, take a forensic capture; as that namespace's admin, try to delete it, shorten the hold, remove the finalizer, and delete the archive through another checkpoint object. All fail and the archive's digest is unchanged.

### Tests for User Story 4

- [X] T080 [P] [US4] Write integration tests in `test/integration/checkpoint/hold_test.go` (new): delete, delete-collection, finalizer removal and spec change as each default role, `cluster-admin`, the garbage collector and the namespace controller; each case during capture and after completion; hold extended, shortened, expired and released; `403` message contains the end date
- [X] T081 [P] [US4] Write role tests in `test/integration/checkpoint/responder_test.go` (new): the responder can create `Forensic`, extend a hold and download; cannot create other purposes, share, release or update the main resource; `edit` and `admin` cannot create `Forensic` or use `/hold`

### Implementation for User Story 4

- [X] T082 [P] [US4] Implement `HoldActive(obj, now)` and `HoldEnd` in `pkg/apis/checkpoint/hold.go` (new) from the "Hold" section of `data-model.md`, with a table test in `hold_test.go`. Add a wrapper for the versioned type in `pkg/apis/checkpoint/v1alpha1/hold.go` (new) for the controller, sharing one calculation
- [X] T083 [US4] Apply the configured default for `data-model.md` `ContainerCheckpoint.spec.retentionSeconds` in `pkg/registry/checkpoint/containercheckpoint/strategy.go`, and refuse any change to `data-model.md` `ContainerCheckpoint.spec.retainUntil` on the main resource with a message pointing to `/hold`
- [X] T084 [US4] Enforce the hold in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` by wrapping `deleteValidation` for `Delete` and `DeleteCollection`, and refuse finalizer removal in `ValidateUpdate` in `strategy.go`, with no exemption for any user (research R10). Test in `storage_test.go`, including a hold that is extended while a delete is retried (depends on T082)
- [X] T085 [US4] Implement `/hold` in `pkg/registry/checkpoint/containercheckpoint/storage/hold.go` (new) under the rule for `data-model.md` `ContainerCheckpoint.spec.retainUntil`, and `/release` in `release.go` (new), which sets `data-model.md` `ContainerCheckpoint.status.holdRelease` with a UID precondition, a required reason and an audit annotation. No other path, including `/status`, may set it. Register both in `pkg/registry/checkpoint/rest/storage_checkpoint.go` (depends on T084)
- [X] T086 [US4] Refuse archive deletion in `pkg/controller/checkpoint/checkpoint/deletion.go` while any checkpoint with the same location and digest is held, skip the one-hour release for held objects, and put forensic requests first in `queue.go`; extend `controller_test.go` (depends on T042, T082)
- [X] T087 [US4] Add the `checkpoint-responder` ClusterRole from `contracts/api.md` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` without aggregation labels, and regenerate the test data. Test that no default role except `cluster-admin` has `/release`
- [X] T088 [US4] Add `--forensic` and `--retain` to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go` per `contracts/cli-and-config.md`; test `400d`, Go durations, negative values, and exclusion with `--migrate`
- [X] T089 [US4] Lift the temporary refusal of `Forensic` in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` and require the verb `capture-forensic` instead; add responder and forensic cases to `test/integration/checkpoint/optout_test.go` (depends on T083 to T087)
- [X] T090 [US4] Emit the `HoldReleased` event from `pkg/controller/checkpoint/checkpoint/lifecycle.go`, and test in `hold_test.go` that a namespace under deletion shows the hold in `NamespaceDeletionContentFailure` and finishes after release (depends on T089)

**Checkpoint**: Evidence under hold survives every path tested in T080

---

## Phase 7: User Story 5 - Bring your own registry with self-service diagnosis (Priority: P2)

**Goal**: A team's store reports within a minute whether it works and, if not, which step failed.

**Independent Test**: Create stores with a wrong password, an untrusted certificate, an unreachable host, an endpoint that answers with a login page, and correct settings. Each yields a distinct and sufficient explanation, and the last becomes ready.

### Tests for User Story 5

- [X] T091 [P] [US5] Write probe tests in `pkg/controller/checkpoint/store/probe_test.go` (new) against the T004 registry: one case per store reason in `contracts/api.md`, the 10-second limit, and no blob or manifest left behind
- [X] T092 [P] [US5] Write integration tests in `test/integration/checkpoint/store_test.go` (new): the seeded faults of quickstart scenario 5; internal endpoint, redirect and token URL receive no request; `edit` cannot write stores and `admin` can; a corrected Secret leads to `Ready=True` with no other change

### Implementation for User Story 5

- [X] T093 [US5] Implement the full probe sequence in `pkg/controller/checkpoint/store/probe.go` (new) per "Probe" in `contracts/registry.md`: upload session opened and cancelled for `CheckpointStore`, registry detection, and the total time limit
- [X] T094 [US5] Replace the basic scheduling in `pkg/controller/checkpoint/store/controller.go` with a dedicated worker pool, jitter and at most five probes in flight per namespace; probe again when the referenced Secret changes; follow `data-model.md` `CheckpointStore.status.lastProbeTime` for write frequency. Test that stalled stores in one namespace do not delay another (depends on T093)
- [X] T095 [US5] Maintain `PushVerified` and `DefaultConflict` from `data-model.md` `ClusterCheckpointStore.status.conditions` in `pkg/controller/checkpoint/store/cluster_store.go` (new), following the latest node push for the first (research R6), and test a race that yields two defaults (depends on T094)
- [X] T096 [US5] Maintain the `StoreAvailable` condition from `data-model.md` `ContainerCheckpoint.status.conditions` in `pkg/controller/checkpoint/checkpoint/lifecycle.go` when a store is deleted or stops being ready
- [X] T097 [US5] Add the probe metrics and `StoreReady` and `StoreNotReady` events (on change only) in `pkg/controller/checkpoint/metrics/metrics.go` and `pkg/controller/checkpoint/store/controller.go` (depends on T094)
- [X] T098 [US5] Capture to a namespace store end to end: add cases to `test/integration/checkpoint/capture_test.go` and `pkg/kubelet/containercheckpoint/agent_test.go` that a store matching the default store's host uses only its own Secret, and that a missing Secret gives an actionable failure

**Checkpoint**: Teams can use and diagnose their own registries

---

## Phase 8: User Story 6 - Move a preempted Job to another node (Priority: P3)

**Goal**: An opted-in Job's container is captured on preemption, and its replacement resumes from that checkpoint.

**Independent Test**: Run an opted-in Job, trigger a preemption, and verify that the replacement resumes from the captured progress.

### Tests for User Story 6

- [X] T099 [P] [US6] Write Job controller tests in `pkg/controller/job/preemption_checkpoint_test.go` (new): only `DisruptionTarget` triggers a capture, repeated syncs create one checkpoint, Indexed and non-Indexed matching, one consumer per checkpoint, controller crash between Pod creation and labelling, failed capture leads to a cold replacement with an event
- [X] T100 [P] [US6] Write kubelet termination tests in `pkg/kubelet/kuberuntime/preemption_checkpoint_test.go` (new): the wait ends at the terminal phase, after 10 seconds without assignment, and at grace period minus 2 seconds; no wait without the annotation or condition; a 1-second grace period is not extended

### Implementation for User Story 6

- [X] T101 [US6] Add `data-model.md` `JobSpec.preemptionCheckpoint` to `staging/src/k8s.io/api/batch/v1/types.go` and `pkg/apis/batch/types.go`; run `make update`
- [X] T102 [US6] Validate `data-model.md` `JobSpec.preemptionCheckpoint` in `pkg/apis/batch/validation/validation.go`, also for CronJob templates, and drop it when the gate is off and unused in `pkg/registry/batch/job/strategy.go` and `pkg/registry/batch/cronjob/strategy.go`, with tests (depends on T101)
- [X] T103 [US6] Implement checkpoint creation in `pkg/controller/job/preemption_checkpoint.go` (new): set `data-model.md` `Pod.metadata.annotations[checkpoint.k8s.io/on-preemption]` on created Pods, and create an owned `Migration` checkpoint named from the Pod UID when such a Pod is deleted with `DisruptionTarget=True` (depends on T101)
- [X] T104 [US6] Implement replacement assignment in `pkg/controller/job/preemption_checkpoint.go` and call it from the Pod creation path in `job_controller.go`: set `restoreFrom`, record the consumer label, and reconcile labels against live Pods. A replacement in `RestoreFailed` is not replaced by a cold Pod (depends on T062, T103)
- [X] T105 [US6] Wire the checkpoint informer in `cmd/kube-controller-manager/app/batch.go` only when the gate is on, and add the needed verbs, including `capture`, to the job controller role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` with regenerated test data (depends on T103)
- [X] T106 [US6] Delay termination in `killContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go` for the annotated container, before its `preStop` hook, within the limits in research R15; time spent waiting is deducted from the grace period
- [X] T107 [US6] Accept a terminating Pod for a `Migration` checkpoint in `pkg/controller/checkpoint/checkpoint/controller.go` and `pkg/kubelet/containercheckpoint/agent.go` while its container still runs, and avoid a double stop between T049 and T106; extend both test files (depends on T106)
- [X] T108 [US6] Emit the Job events from `contracts/cli-and-config.md` in `pkg/controller/job/preemption_checkpoint.go`, with the failure reason and, when the grace period was too short, advice to raise `terminationGracePeriodSeconds` (depends on T104)
- [X] T109 [US6] Write integration tests in `test/integration/job/preemption_checkpoint_test.go` (new): preemption to restored replacement, a Job without opt-in behaves as before, an opted-out Pod gives no capture and a cold replacement, and the gate turned off with the field stored (depends on T104, T105, T107)

**Checkpoint**: Opted-in Jobs resume after preemption; other Jobs are unchanged

---

## Phase 9: User Story 7 - Import an existing archive (Priority: P3)

**Goal**: A team registers an archive already in its store and restores from it.

**Independent Test**: Import a runtime-produced archive from a namespace store and restore it; then try imports that point outside the store.

### Tests for User Story 7

- [X] T110 [P] [US7] Write importer tests in `pkg/controller/checkpoint/checkpoint/import_test.go` (new): each rule in "Artifacts accepted by import" in `contracts/registry.md`, wrong endpoint, repository or namespace path with no request sent, size and expansion limits, hostile metadata, digest mismatch, and the deadline
- [X] T111 [P] [US7] Write integration tests in `test/integration/checkpoint/import_test.go` (new): import to `Completed`, deletion and expiry leave the artifact, a captured checkpoint's archive stays while an import refers to it, and an import of a held digest does not weaken the hold (this last case needs Story 4)

### Implementation for User Story 7

- [X] T112 [US7] Implement reference normalisation and the location check for `data-model.md` `ContainerCheckpoint.spec.source.import.reference` in `pkg/checkpoint/registry/reference.go` (new), with tests for case, default port, and names that share a prefix with the repository; use the same normalisation in `deletion.go`
- [X] T113 [US7] Implement import in `pkg/controller/checkpoint/checkpoint/import.go` (new) per research R17: location check before any request, one streaming pass that hashes and reads metadata through T072, at most two at once, nothing written to disk. Fill `data-model.md` `ContainerCheckpoint.status.origin`, `ContainerCheckpoint.status.archive.digest`, `ContainerCheckpoint.status.archive.size`, `ContainerCheckpoint.status.archive.manifestDigest` and `ContainerCheckpoint.status.summary` (all in `data-model.md`) (depends on T072, T112)
- [X] T114 [US7] Take the lock from T042 for import acceptance and count pending imports as references in `pkg/controller/checkpoint/checkpoint/deletion.go`; deleting an import never contacts the registry (depends on T113)
- [X] T115 [US7] Accept plain and gzip layers in `pkg/kubelet/containercheckpoint/restore.go`, bounded by `max_expanded_bytes`, and use the archive's image identity for imports, where it can only cause a refusal. Add a case to `restore_test.go`: a privileged import is refused for an unprivileged Pod (depends on T075)
- [X] T116 [US7] Lift the temporary refusal of imports in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go`, requiring the verb `capture` (depends on T113, T114)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end evidence, observability, documentation and release checks

- [X] T117 [P] Add e2e tests in `test/e2e/checkpoint/checkpoint.go` and `framework.go` (new) for quickstart scenarios 1, 2, 4 and 5 with the `ContainerCheckpointAPI` label, and import the package in `test/e2e/e2e_test.go`
- [X] T118 [P] Add a gate-off test in `test/integration/checkpoint/gate_off_test.go` (new) for quickstart scenario 8 and SC-013: new `restoreFrom` and `preemptionCheckpoint` values dropped, stored values kept, and the `nodes/checkpoint` authorization unchanged
- [X] T119 [P] Add a scale test in `test/integration/checkpoint/scale_test.go` (new): 1,000 deletions leave no unreferenced archive and lose no referenced one (SC-012), and 40 Pods restoring one checkpoint each get access or a specific reason (SC-011)
- [X] T120 [P] Add node e2e capture tests in `test/e2e_node/container_checkpoint_capture_test.go` (new): the container keeps running, files are removed, and a kubelet restart mid-capture ends in `KubeletRestarted`; skip when the runtime lacks CRIU
- [X] T121 Check every metric, event and log statement in `pkg/controller/checkpoint/`, `pkg/kubelet/containercheckpoint/`, `pkg/registry/checkpoint/` and `pkg/checkpoint/` against `contracts/cli-and-config.md` and FR-056: no tenant values in labels; no credentials, environment values or resolved addresses anywhere
- [X] T122 Write the FR-058 statements, the shared-randomness warning and the grace-period advice into the field documentation in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`, `staging/src/k8s.io/api/core/v1/types.go` and `staging/src/k8s.io/api/batch/v1/types.go`, and the help text in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`; run `make update`. The website page is a separate pull request in its own repository
- [X] T123 Confirm in `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go` that no temporary refusal from T027 remains, and review the code against each row of "Test focus" in `specs/001-container-checkpoint-restore/plan.md`; add any missing negative test beside the code it covers
- [X] T124 Run `make update` and `make verify`, and the unit and integration commands in `specs/001-container-checkpoint-restore/quickstart.md`; fix every failure
- [ ] T125 Run the local-cluster scenarios in `specs/001-container-checkpoint-restore/quickstart.md` that the available runtime supports, and state in the pull request which ones (3, 6 and 7 need `RestoreContainer`) could not be run, along with the plan's open confirmations and the AI disclosure that `AGENTS.md` requires
  - **Not run.** No scenario has been run against a real container runtime. The development machine has no cluster, CRIU or CRI runtime, and a nested node would need a privileged container whose kubelet changes kernel settings of a shared host. Scenarios 1, 2, 4 and 5 need containerd or CRI-O with CRIU; 3, 6 and 7 need a runtime with `RestoreContainer`. `test/e2e/checkpoint` and `test/e2e_node/container_checkpoint_*_test.go` compile but have not been run either. For scenario 8, `TestGateOff` in `test/integration/checkpoint` covers the API server, and unit tests cover the kubelet.

---

## Dependencies & Execution Order

### Phase and story dependencies

```text
Setup ──> Foundational ──> US1 ──> US2 ══ MVP merge point
                 │                  │
                 │                  ├──> US3 ──┬──> US6
                 │                  │          └──> US7
                 │                  └──> US4
                 └──> US5 (T096 and T098 also need US1)

All wanted stories ──> Polish
```

| Story | Needs | Reason |
|---|---|---|
| US1 | Foundational | Uses the default store, registry client and storage |
| US2 | US1 for T057 and T058 | T055 and T056 can start right after Foundational |
| US3 | US1 | Needs completed checkpoints, the `capture` vertex and the state directory |
| US4 | US1, US2 | Holds protect captures; T089 extends the opt-out tests |
| US5 | Foundational; US1 for T096 and T098 | The probe itself is independent of capture |
| US6 | US1, US3 | Uses the `Migration` stop and `restoreFrom` |
| US7 | US1, US3; US4 for one case in T111 | Uses the deletion lock, archive reader and restore path |

Stories 3, 6 and 7 build on capture and cannot be fully independent. Each can still be tested on its own through the fake runtime and prepared checkpoint objects.

### Order inside a phase

- Types, then `make update`, then validation, storage, controllers, kubelet and command line
- Tasks with "depends on" wait for the named tasks. Other tasks without **[P]** run in the listed order, because they share files
- Run only one task with `make update` at a time (T001, T009, T030, T036, T038, T062, T068, T101, T122): each regenerates shared files
- These files are changed by several stories, so coordinate when stories run in parallel: `policybased/storage.go`, `policy.go`, `controller_policy.go`, `kuberuntime_container.go`, `deletion.go`, `agent.go`

### Merge gates

1. T047 to T050 merge only together with T054 to T058.
2. T089 merges only after T083 to T087; T116 only after T113 and T114.
3. T068 needs early SIG Node review, and T044 and T066 need SIG Auth review. They have the longest lead time, so start those reviews during Phase 2.

---

## Parallel Examples

### Foundational

```text
T014, T015, T016   three storage packages (after T010 to T012)
T017, T021, T022   evaluator, credentials, messages
```

### User Story 1

```text
T033, T034, T035   controller, agent and integration tests
Then three tracks:
  API and control plane: T040 to T045, T051
  Node:                  T036 to T039, T046 to T050
  Command line:          T052
```

### User Story 2

```text
T054 (tests) alongside T055 and T056; T057 and T058 follow the Story 1 controller and agent
```

### User Story 3

```text
T059, T060, T061   settings, restore and authorization tests
T065 and T066      API and authorization, alongside T068 to T070 (CRI and node support)
T072 and T073      archive reader and settings comparison
```

### User Story 4

```text
T080, T081, T082   hold tests, role tests, hold calculation
T087 and T088      role and command line, alongside T084 and T085
```

### User Story 5

```text
T091 and T092      probe and integration tests
T095 and T096      store and checkpoint conditions
```

### User Story 6

```text
T099 and T100      Job controller and kubelet tests
T102 to T105       Job API and controller, alongside T106 (kubelet)
```

### User Story 7

```text
T110 and T111      importer and integration tests
T112 to T114       control plane, alongside T115 (kubelet)
```

---

## Implementation Strategy

### MVP first (User Stories 1 and 2)

1. Finish Phases 1 and 2.
2. Finish Phases 3 and 4, and merge them together.
3. **Stop and validate** with quickstart scenarios 1 and 2 on a cluster whose runtime supports checkpointing.

This already replaces node access for captures and does not depend on any new runtime work.

### Incremental delivery

1. **Story 3** next: P1, and it carries the CRI change with the longest lead time. It can merge with fakes, but cannot be shown end to end until a runtime implements `RestoreContainer`.
2. **Stories 4 and 5** in either order, or in parallel. Neither depends on a new runtime, so they need not wait for Story 3.
3. **Stories 6 and 7** after Story 3.
4. **Polish** last; T117 to T120 can grow with each story.

### Review size

Each phase is at least one reviewable series, following "Delivery order" in the plan, which places the Story 4 holds and the opt-out annotation rules earlier than the priority order here. Either order is safe, because unfinished paths fail closed.

---

## Notes

- Squash review fixes into the commits they correct. No `@mentions`, `fixes #` or `Co-authored-by:` in commit messages.
- The human author is responsible for all submitted changes; see `CONTRIBUTING.md`.
- SC-002, SC-003, SC-008 (the team-lead study) and SC-010 are measured on real clusters and have no automated task here.
