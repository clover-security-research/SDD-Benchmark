---

description: "Task list for the Container Checkpoint & Restore API feature"
---

# Tasks: Container Checkpoint & Restore API

**Input**: Design documents from `/specs/001-container-checkpoint-api/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives every story an Independent Test, research.md R17 defines the test strategy, and `AGENTS.md` requires relevant tests with every change. Tests target validation matrices, state machines and security rules, not getters. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Repository rules that apply to every task** (`AGENTS.md`):
- Never hand-edit generated files (`zz_generated.*`, `generated.pb.go`, OpenAPI, applyconfigurations, clientsets, listers, informers). Run `make update`.
- Never run `go mod tidy`. No new dependencies are planned (research R6, R7).
- Never import `k8s.io/kubernetes` from `staging/`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Every behaviour is gated on `ContainerCheckpointAPI`.
- Error messages follow the templates in `contracts/`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Field constraints are not repeated here. Tasks cite them as `data-model.md Entity.field`, and that file is the canonical source.

## Path Conventions

Kubernetes monorepo. Paths are relative to the repository root and follow plan.md "Project Structure". External API types live in `staging/src/k8s.io/api/`. Shared registry, egress and archive libraries live in `pkg/checkpoint/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and test labels that everything else depends on

- [ ] T001 Add the `ContainerCheckpointAPI` feature gate (Alpha 1.39, default off) in `pkg/features/kube_features.go`, add `ContainerCheckpointAPI: {ContainerCheckpoint}` to `defaultKubernetesFeatureGateDependencies` (research R16), then run `hack/update-featuregates.sh` to regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [ ] T002 [P] Add the `ContainerCheckpointAPI` feature label in `test/e2e/feature/feature.go`
- [ ] T003 [P] Create the empty test packages `test/integration/containercheckpoint/main_test.go` (with `framework.EtcdMain`) and `pkg/checkpoint/archive/testdata/README` describing how the golden CRI-O/containerd checkpoint archives are produced (research R17)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The `checkpoint.k8s.io/v1alpha1` group served with storage, generated code, component configuration, the egress-policy HTTP client, the OCI registry client and the admission plugin skeleton. Every story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API group, types and generated code

- [ ] T004 Create the external types in `staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}` with the shapes in `contracts/checkpoint.k8s.io-v1alpha1.md`, using `+enum`, `+union`, `+listType`, `+k8s:prerelease-lifecycle-gen:introduced=1.39` and protobuf tags. Encode the type-level constraints of `data-model.md` ContainerCheckpoint.spec.source, ContainerCheckpoint.spec.storeRef, ContainerCheckpoint.spec.purpose, ContainerCheckpoint.spec.ttlSecondsAfterCompletion, ContainerCheckpoint.spec.forensic.retainFor, ContainerCheckpoint.spec.forensic.retainUntil, ContainerCheckpoint.status.phase, ContainerCheckpoint.status.failureReason, ContainerCheckpoint.status.conditions, CheckpointStore.status.conditions, ClusterCheckpointStore.spec.nodeCredentials, ClusterCheckpointStore.spec.allowedNamespaces, CheckpointRestoreGrant.spec.targetNamespaces and CheckpointRestoreGrant.spec.checkpointNames as enum constants, union and list markers
- [ ] T005 Create the internal types in `pkg/apis/checkpoint/{doc.go,register.go,types.go}` mirroring T004, plus `pkg/apis/checkpoint/install/install.go`
- [ ] T006 Create `pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go}` with defaulting for `data-model.md` ContainerCheckpoint.spec.purpose and ClusterCheckpointStore.spec.nodeCredentials. Leave `ContainerCheckpoint.spec.ttlSecondsAfterCompletion` and `ContainerCheckpoint.spec.forensic.retainUntil` unset, because the controller applies those defaults (research R3, R15)
- [ ] T007 Register the group in `hack/lib/init.sh`, `pkg/controlplane/import_known_versions.go`, `pkg/api/testing/install.go`, `pkg/kubectl/cmd/convert/import_known_versions.go` and `staging/src/k8s.io/api/roundtrip_test.go`, following commit `fc558fb4e9f` (`lifecycle.k8s.io`) file for file
- [ ] T008 Run `make update` to generate deepcopy, conversion, defaulters, protobuf, OpenAPI, applyconfigurations, clientset, listers and informers for `checkpoint.k8s.io/v1alpha1`, and commit only generated output

### Registry and serving

- [ ] T009 Implement `pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go}`: namespaced strategy, `/status` subresource (spec ignored on status updates and status ignored on main updates), field selectors `status.nodeName`, `spec.purpose` and `status.phase` (`contracts/checkpoint.k8s.io-v1alpha1.md`), and calls to the validation functions (stubs until US1)
- [ ] T010 [P] Implement `pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}` with a `/status` subresource and generation bump on spec change
- [ ] T011 [P] Implement `pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}` (cluster-scoped) with a `/status` subresource and generation bump on spec change
- [ ] T012 [P] Implement `pkg/registry/checkpoint/checkpointrestoregrant/{strategy.go,storage/storage.go}` (namespaced, no status)
- [ ] T013 Implement `pkg/registry/checkpoint/rest/storage_checkpoint.go` and wire it into `pkg/controlplane/instance.go`, `pkg/kubeapiserver/default_storage_factory_builder.go` and `cmd/kube-apiserver/app/aggregator.go` (APIService priority). Serve the group only when `ContainerCheckpointAPI` is on and `--runtime-config=checkpoint.k8s.io/v1alpha1=true` is set (depends on T009–T012)
- [ ] T014 [P] Add printers for all four kinds with the columns in `contracts/checkpoint.k8s.io-v1alpha1.md` to `pkg/printers/internalversion/printers.go`, with cases in `pkg/printers/internalversion/printers_test.go`
- [ ] T015 [P] Add storage entries for all four resources to `test/integration/etcd/data.go`

### Component configuration

- [ ] T016 [P] Add `ContainerCheckpointControllerConfiguration` to `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and the internal copy in `pkg/controller/containercheckpoint/config/{types.go,v1alpha1/defaults.go,v1alpha1/conversion.go,v1alpha1/register.go}`, with every field and default in `data-model.md` §7 Configuration entities (kube-controller-manager row). Add flags in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go` and register them in `cmd/kube-controller-manager/app/options/options.go`
- [ ] T017 [P] Add the gated `containerCheckpoint` field (`restoreEnabled`, `maxArchiveSizeBytes`, `restoreCacheSizeBytes`, `egressAllowCIDRs`) to `staging/src/k8s.io/kubelet/config/v1beta1/types.go` and `pkg/kubelet/apis/config/types.go`, with defaults in `pkg/kubelet/apis/config/v1beta1/defaults.go` and validation in `pkg/kubelet/apis/config/validation/validation.go`, per `data-model.md` §7 Configuration entities (kubelet row)
- [ ] T018 [P] Add the `CheckpointEgressConfiguration` kind (`apiserver.config.k8s.io/v1alpha1`) under `staging/src/k8s.io/apiserver/pkg/apis/apiserver/` (internal, v1alpha1, validation) and the `--container-checkpoint-egress-config` flag under `cmd/kube-apiserver/app/options/`, per `data-model.md` §7 Configuration entities (kube-apiserver row)
- [ ] T019 Run `make update` again to regenerate deepcopy, conversion and defaulters for the configuration types from T016–T018 (outputs under `pkg/controller/containercheckpoint/config/v1alpha1/`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/`, `staging/src/k8s.io/kubelet/config/v1beta1/` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/`)

### Shared libraries (kube binaries only, never imported from staging)

- [ ] T020 [P] Write table tests in `pkg/checkpoint/egress/policy_test.go` and `pkg/checkpoint/egress/redact_test.go`: default denies (loopback, unspecified, link-local incl. `169.254.169.254` and `fd00:ec2::254`, multicast, service/pod CIDRs, node addresses), `allowCIDRs` override that never re-allows loopback or link-local, DNS names that resolve to denied IPs, HTTP-only URLs, redirect hop cap of 5, `Authorization` dropped on a cross-host redirect, and redaction of Bearer/Basic values, `token`/`access_token`/`refresh_token`/`password` fields and in-use credential substrings
- [ ] T021 Implement `pkg/checkpoint/egress/{policy.go,client.go,redact.go,errors.go,metrics.go}`: a policy built from CIDRs, an `*http.Client` with a `net.Dialer.Control` IP check, `CheckRedirect`, CA bundle/system roots, timeouts, `*DeniedError{Address}`, `FormatHTTPError(url,status,body)` with the 1 KiB cap and redaction, and the `container_checkpoint_egress_denied_total` counter (research R8, `contracts/observability-and-config.md`)
- [ ] T022 [P] Write `httptest` TLS-server tests in `pkg/checkpoint/registry/client_test.go` for `/v2/` ping, the Bearer realm exchange (realm is policy-checked), Basic auth, chunked push, manifest PUT/HEAD/GET/DELETE, ranged blob GET, the push-permission probe that leaves no artifact, and the probe reason mapping table in `contracts/archive-download-and-registry.md`
- [ ] T023 Implement the OCI Distribution client in `pkg/checkpoint/registry/{client.go,auth.go,push.go,pull.go,probe.go,delete.go,artifact.go}` using only the T021 egress client. Build the artifact per `data-model.md` §6 Checkpoint archive (Manifest, Config, Layers, Annotations, Repository, Tag) and resolve repository paths per `data-model.md` §6 Checkpoint archive Repository (depends on T021)
- [ ] T024 [P] Add `dockerconfigjson` credential lookup by endpoint host in `pkg/checkpoint/registry/credentials.go` with tests in `pkg/checkpoint/registry/credentials_test.go`. A missing Secret, the wrong type, or no host entry returns a typed error that maps to `InvalidCredentialsSecret`

### Admission plugin skeleton

- [ ] T025 Create the `ContainerCheckpoint` admission plugin skeleton in `plugin/pkg/admission/containercheckpoint/admission.go`: registration, informers for checkpoints, both store kinds and grants, an authorizer handle, a no-op when the gate is off, and dispatch on resource and operation to per-concern files. Enable it by default in `pkg/kubeapiserver/options/plugins.go` and add it to the ordered plugin list

**Checkpoint**: The group is served with storage and generated clients. The egress and registry libraries pass their tests. User story work can begin.

---

## Phase 3: User Story 1 - Self-service checkpoint to the default store and download (Priority: P1) 🎯 MVP

**Goal**: An `edit` user checkpoints a running container in their namespace to the default `ClusterCheckpointStore`, watches it reach `Completed` with location, digest, size and summary, and downloads the archive with digest verification. Nobody needs node access.

**Independent Test**: With only a default cluster store configured, an `edit` user runs `kubectl checkpoint POD -c app`, waits for `Completed`, runs `kubectl checkpoint download NAME`, and the digest matches. The source container is still running. A `view` user can list but cannot download. A user without access is denied (quickstart S1).

### Tests for User Story 1 ⚠️

- [ ] T026 [P] [US1] Validation tests in `pkg/apis/checkpoint/validation/validation_test.go`: create-time rules for ContainerCheckpoint (name, source union, pod source, storeRef, purpose), ClusterCheckpointStore spec rules, status-update state machine, set-once fields, and whole-spec immutability on update
- [ ] T027 [P] [US1] Admission tests in `plugin/pkg/admission/containercheckpoint/capture_test.go` and `plugin/pkg/admission/containercheckpoint/store_test.go`: `capture` verb required for Diagnostic/Migration; no default store; missing store; non-default cluster store not allowing the namespace; a second default `ClusterCheckpointStore`; CONNECT `archive` on a non-`Completed` checkpoint. Use the exact messages in `contracts/authorization.md`
- [ ] T028 [P] [US1] Node authorizer tests in `plugin/pkg/auth/authorizer/node/node_authorizer_test.go` and `plugin/pkg/auth/authorizer/node/graph_test.go`: list/watch only with `status.nodeName=<self>`, get for assigned checkpoints only, status update only for own checkpoints, cluster-store and Secret edges only when `nodeCredentials=Secret`
- [ ] T029 [P] [US1] NodeRestriction tests in `plugin/pkg/admission/noderestriction/admission_test.go` for the `containercheckpoints/status` rules in `contracts/authorization.md`
- [ ] T030 [P] [US1] Archive summary tests in `pkg/checkpoint/archive/summary_test.go` that stream golden CRI-O and containerd archives from `pkg/checkpoint/archive/testdata/` and check image, runtime name/version, CRIU version and process count
- [ ] T031 [P] [US1] Controller tests in `pkg/controller/containercheckpoint/controller_test.go`: assignment of `nodeName`/`podUID`; `PodNotFound`, `PodNotRunning`, `ContainerNotFound` (covering regular, init and ephemeral containers) and `StoreNotReady` failures; `captureStartTimeout` leading to `NodeFeatureDisabled`/`Timeout`; `SourceGone` and `NodeLost`
- [ ] T032 [P] [US1] Store probe controller tests in `pkg/controller/containercheckpoint/store/controller_test.go` for `ClusterCheckpointStore`: `Ready` within one probe, the reason mapping, the redacted 1 KiB `lastProbe`, and the probe interval requeue
- [ ] T033 [P] [US1] Kubelet manager tests in `pkg/kubelet/containercheckpoint/manager_test.go` with the fake runtime and an `httptest` registry: phase progression with Events, per-container serialization in creation order (FR-007), `InsufficientNodeStorage`, `ArchiveTooLarge`, temp file removed on every path (FR-010), abandoned upload session `DELETE`d on failure, `CaptureFailed` on Windows
- [ ] T034 [P] [US1] Download subresource tests in `pkg/registry/checkpoint/containercheckpoint/storage/archive_test.go`: headers, streaming without buffering, stream aborted on digest mismatch, and the 502/504 error table in `contracts/archive-download-and-registry.md`
- [ ] T035 [P] [US1] kubectl tests in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/download_test.go`: default container and name, `--wait` exit codes, `.partial` file rename, digest mismatch error text and file removal, `--no-verify` warning, API-not-served error
- [ ] T036 [P] [US1] Integration test in `test/integration/containercheckpoint/capture_test.go`: create, assign and status-update flow with a fake kubelet; `view` can list but CONNECT `archive` is denied; `edit` can download; a user without namespace access is denied
- [ ] T037 [P] [US1] Node e2e test in `test/e2e_node/checkpoint_container.go` (tagged `feature.ContainerCheckpointAPI`): capture a running container through the API, push to a local TLS registry, download through the API, verify the digest, and check the container is still running

### Implementation for User Story 1

- [ ] T038 [US1] Implement ContainerCheckpoint create validation in `pkg/apis/checkpoint/validation/validation.go` for `data-model.md` ContainerCheckpoint.metadata.name (the "Validation rules" name rule), ContainerCheckpoint.spec.source, ContainerCheckpoint.spec.source.pod.name, ContainerCheckpoint.spec.source.pod.container, ContainerCheckpoint.spec.storeRef and ContainerCheckpoint.spec.purpose. Make the whole spec immutable on update for now; US4 and US8 relax this for `forensic.retainUntil` and `ttlSecondsAfterCompletion`
- [ ] T039 [US1] Implement ContainerCheckpoint status-update validation in `pkg/apis/checkpoint/validation/validation.go` for `data-model.md` ContainerCheckpoint.status.phase (state machine; `Completed` and `Failed` are terminal), ContainerCheckpoint.status.nodeName, ContainerCheckpoint.status.podUID, ContainerCheckpoint.status.archive.digest, ContainerCheckpoint.status.archive.location, ContainerCheckpoint.status.conditions, ContainerCheckpoint.status.failureReason and ContainerCheckpoint.status.failureMessage
- [ ] T040 [US1] Implement ClusterCheckpointStore validation in `pkg/apis/checkpoint/validation/validation.go` for `data-model.md` ClusterCheckpointStore.spec.credentialsSecretRef, ClusterCheckpointStore.spec.nodeCredentials, ClusterCheckpointStore.spec.default, ClusterCheckpointStore.spec.allowedNamespaces, and the shared CheckpointStore.spec.endpoint, CheckpointStore.spec.repository and CheckpointStore.spec.caBundle rules that ClusterCheckpointStore inherits. Wire T038–T040 into the strategies from T009 and T011
- [ ] T041 [US1] Implement CREATE checks in `plugin/pkg/admission/containercheckpoint/capture.go`: the authorizer `capture` verb for Diagnostic/Migration, and resolution of `data-model.md` ContainerCheckpoint.spec.storeRef (empty means the default store; missing store; non-default cluster store gated by ClusterCheckpointStore.spec.allowedNamespaces). Also reject CONNECT `archive` on non-`Completed` checkpoints with the 409 message in `contracts/authorization.md`
- [ ] T042 [US1] Implement the single-default rule for `data-model.md` ClusterCheckpointStore.spec.default (CREATE/UPDATE) in `plugin/pkg/admission/containercheckpoint/store.go`
- [ ] T043 [US1] Add gated bootstrap RBAC for `view`/`edit`/`admin` on `containercheckpoints`, `containercheckpoints/archive` (not in `view`) and read on `checkpointstores`, plus `system:controller:container-checkpoint-controller` and its binding, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` per `contracts/authorization.md`. Regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*-featuregates.yaml`
- [ ] T044 [US1] Add the `containerCheckpoint` and `clusterCheckpointStore` vertices and the checkpoint→node, clusterCheckpointStore→checkpoint and secret→clusterCheckpointStore (only when `data-model.md` ClusterCheckpointStore.spec.nodeCredentials is `Secret`) edges to `plugin/pkg/auth/authorizer/node/graph.go` and `plugin/pkg/auth/authorizer/node/graph_populator.go`. Add the field-selector list/watch rule and the `containercheckpoints/status` update rule to `plugin/pkg/auth/authorizer/node/node_authorizer.go` (research R4)
- [ ] T045 [US1] Add kubelet `containercheckpoints/status` update limits to `plugin/pkg/admission/noderestriction/admission.go` for `data-model.md` ContainerCheckpoint.status.nodeName, ContainerCheckpoint.status.podUID, ContainerCheckpoint.status.archive and ContainerCheckpoint.status.phase, per `contracts/authorization.md` "NodeRestriction additions"
- [ ] T046 [P] [US1] Implement the streaming tar inspector and summary parser (`config.dump`, `pstree.img` process count) in `pkg/checkpoint/archive/{inspect.go,summary.go}`, producing `data-model.md` ContainerCheckpoint.status.summary (research R7)
- [ ] T047 [US1] Implement the assignment controller in `pkg/controller/containercheckpoint/controller.go`: validate Pod and container, require the store to be `Ready`, set `data-model.md` ContainerCheckpoint.status.nodeName and ContainerCheckpoint.status.podUID once, fail with the reasons in `data-model.md` ContainerCheckpoint.status.failureReason, enforce `captureStartTimeout`, detect `SourceGone`/`NodeLost`, and emit `CaptureFailed` Events
- [ ] T048 [P] [US1] Implement the store probe controller for `ClusterCheckpointStore` in `pkg/controller/containercheckpoint/store/controller.go`: probe on create, on generation change and every `StoreProbeInterval` with `ProbeTimeout`, and write `data-model.md` CheckpointStore.status.conditions, CheckpointStore.status.lastProbe, CheckpointStore.status.lastProbeTime and CheckpointStore.status.observedGeneration (shared by ClusterCheckpointStore). `lastProbe` must be empty for `DestinationNotAllowed`
- [ ] T049 [P] [US1] Add KCM metrics `container_checkpoint_store_probes_total` in `pkg/controller/containercheckpoint/metrics/metrics.go` (`contracts/observability-and-config.md`)
- [ ] T050 [US1] Register `container-checkpoint-controller` and `checkpoint-store-controller` (gate-required) in `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/containercheckpoint.go` and `cmd/kube-controller-manager/app/controllermanager.go`, building the egress policy from T016 plus `--cluster-cidr` and `--service-cluster-ip-range`
- [ ] T051 [US1] Implement the kubelet capture manager in `pkg/kubelet/containercheckpoint/manager.go` (research R5 steps 1 and 3–6, 8): informer on `status.nodeName=<self>`, keyed per-container mutex in creation order, live Pod GET with UID check (`SourceGone`), the disk-space check, `Capturing` via `Kubelet.CheckpointContainer` into the 0700 checkpoints dir, the `MaxArchiveSizeBytes` check, sha256, summary (T046), `Uploading`, push and manifest HEAD verify via `pkg/checkpoint/registry`, `Completed`, deferred temp cleanup, `DELETE` of abandoned uploads, Events `Captured`/`Uploaded`/`CaptureFailed`, and failure messages redacted with `egress.Redact` per `data-model.md` ContainerCheckpoint.status.failureMessage. On Windows, fail with `CaptureFailed: checkpointing is not supported on windows` in `pkg/kubelet/containercheckpoint/manager_windows.go`
- [ ] T052 [P] [US1] Add kubelet capture metrics (`kubelet_container_checkpoint_captures_total`, `..._capture_duration_seconds`, `..._archive_size_bytes`) in `pkg/kubelet/containercheckpoint/metrics.go`
- [ ] T053 [US1] Start the manager from `pkg/kubelet/kubelet.go` when `ContainerCheckpointAPI` is on, using the kubelet credential provider for the default store. Leave `pkg/kubelet/server/server.go` `/checkpoint` untouched (FR-002)
- [ ] T054 [US1] Implement the `archive` connect subresource in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go` and register it in `pkg/registry/checkpoint/containercheckpoint/storage/storage.go` and `pkg/registry/checkpoint/rest/storage_checkpoint.go`: stream the layer through the egress client (T018 config) with the cluster store's `credentialsSecretRef`, set the headers in `contracts/archive-download-and-registry.md`, hash while streaming and abort on mismatch, and apply `downloadIdleTimeout`
- [ ] T055 [US1] Implement `kubectl checkpoint` capture (`-c`, `--name`, `--wait`, `--timeout`, `-o`) and `kubectl checkpoint download` (`-o`, `--no-verify`) in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/{checkpoint.go,download.go}` per `contracts/kubectl-checkpoint.md`, using only client-go and API types. Register the command, hidden unless discovery serves the group, in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart S1).

---

## Phase 4: User Story 2 - Opt-out is absolute (Priority: P1)

**Goal**: Pods annotated `checkpoint.k8s.io/policy: Never` are never captured, whatever the purpose or requester, and nothing is written to disk.

**Independent Test**: Annotate a Pod `Never`. Diagnostic and Migration captures by a namespace admin, a Forensic capture by a responder, and a Migration capture by the Job controller all end `Failed`/`PolicyNever`, with no artifact in any store and no file in the kubelet checkpoints dir (quickstart S2). The Forensic and Job parts of the matrix become runnable after US4 and US6.

### Tests for User Story 2 ⚠️

- [ ] T056 [P] [US2] Add PolicyNever cases to `pkg/kubelet/containercheckpoint/manager_test.go`: annotation present on the live GET while the cached Pod lacks it (US2-3), every purpose, no CRI call, no file created, no registry request
- [ ] T057 [P] [US2] Add the PolicyNever node e2e matrix (every purpose × requester identity, SC-004) to `test/e2e_node/checkpoint_container.go`, asserting the registry receives zero uploads

### Implementation for User Story 2

- [ ] T058 [P] [US2] Add the well-known annotation constant for `data-model.md` §5 Pod annotation `checkpoint.k8s.io/policy` in `staging/src/k8s.io/api/core/v1/annotation_key_constants.go`
- [ ] T059 [US2] In `pkg/kubelet/containercheckpoint/manager.go`, evaluate the annotation from T058 on the live Pod GET before any disk write or CRI call (research R5 step 2). If it is `Never`, set `Failed`/`PolicyNever` with a message naming the Pod and annotation and emit `CaptureFailed`, for every purpose (FR-008; no Migration exemption)

**Checkpoint**: User Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 3 - Restore a checkpoint into a new Pod, including promotion across namespaces (Priority: P1)

**Goal**: Containers with `restoreFrom` resume from a `Completed` checkpoint, including through workload templates and across namespaces when the source namespace grants access. Restore can never be more privileged than the admitted spec, and it never silently cold-starts.

**Independent Test**: A Deployment whose template references a `Completed` checkpoint resumes a counter from the captured value on nodes other than the source. Cross-namespace restore is rejected without a `CheckpointRestoreGrant` and succeeds with one. Archives more privileged than the spec fail with `RestoreSecurityMismatch` (quickstart S3).

### Tests for User Story 3 ⚠️

- [ ] T060 [P] [US3] Core validation and field-gating tests for `restoreFrom` in `pkg/apis/core/validation/validation_test.go` and `pkg/api/pod/util_test.go`: forbidden on ephemeral containers; name and namespace formats; drop when the gate is off unless already in use
- [ ] T061 [P] [US3] Grant validation tests in `pkg/apis/checkpoint/validation/validation_test.go` (target namespace set rules, own namespace forbidden, name set limit)
- [ ] T062 [P] [US3] Admission tests in `plugin/pkg/admission/containercheckpoint/restore_test.go`: Pod CREATE with a cross-namespace `restoreFrom` with no grant, a grant for another namespace, a grant naming other checkpoints, an all-checkpoints grant, and same-namespace (no grant needed). Use the exact Forbidden message in `contracts/core-batch-api-additions.md`
- [ ] T063 [P] [US3] Node authorizer graph tests in `plugin/pkg/auth/authorizer/node/graph_test.go`: the checkpoint→pod edge exists for same-namespace references and for cross-namespace references only while a matching grant exists; it is removed on grant revocation; the node never gets access to grants
- [ ] T064 [P] [US3] NodeRestriction test in `plugin/pkg/admission/noderestriction/admission_test.go`: mirror Pods with `restoreFrom` are forbidden
- [ ] T065 [P] [US3] Archive privilege tests in `pkg/checkpoint/archive/privilege_test.go` with golden and crafted archives: a benign `spec.dump` next to uid-0/full-capability CRIU `core-*.img` must be judged by the most privileged value; cover root, added capabilities, privileged, unconfined seccomp/AppArmor, SELinux, host namespaces, host-path mounts not in the spec, and non-privilege differences
- [ ] T066 [P] [US3] Kubelet resolver/cache/security tests in `pkg/kubelet/containercheckpoint/resolver_test.go`, `cache_test.go` and `security_test.go`: `ErrCheckpointNotReady` for missing or non-`Completed` checkpoints (the message names the checkpoint), single-flight fetch per digest, digest verification before caching and on every use, LRU cap, `RestoreSecurityMismatch` listing every difference, `RestoreSettingsDiffer` diff, and restore disabled or gate off giving `RestoreFailed`
- [ ] T067 [P] [US3] kuberuntime tests in `pkg/kubelet/kuberuntime/kuberuntime_container_test.go`: the restore path passes the cached archive path as `ContainerConfig.Image.Image`, env/mounts/SA token come from the spec, a runtime error gives `RestoreFailed` with no cold-start fallback, `CheckpointNotReady` gives Waiting with back-off, and a post-start `/proc` privilege check failure kills the container
- [ ] T068 [P] [US3] Integration test in `test/integration/containercheckpoint/grant_test.go` for SC-006: 100% of cross-namespace Pod creations without a grant are rejected, including Pods created by the ReplicaSet controller from a Deployment template
- [ ] T069 [P] [US3] Node e2e tests in `test/e2e_node/checkpoint_restore_test.go`: capture → restore with a counter that continues; `CheckpointNotReady` then start once `Completed`; the SC-005 security-mismatch matrix asserting 0% run with elevated settings; a corrupt archive giving `RestoreFailed`
- [ ] T070 [P] [US3] e2e test in `test/e2e/node/checkpoint_restore.go`: a Deployment warm-restores every replica from one checkpoint on non-source nodes, plus the cross-namespace promotion with a grant (US3-3)

### Implementation for User Story 3

- [ ] T071 [US3] Add `ContainerRestoreSource` and `Container.RestoreFrom` (`+featureGate=ContainerCheckpointAPI`) to `staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go` per `contracts/core-batch-api-additions.md`, then run `make update`
- [ ] T072 [US3] Add `restoreFromInUse` handling to `dropDisabledFields` in `pkg/api/pod/util.go` (research R12)
- [ ] T073 [US3] Validate `data-model.md` §5 Container.restoreFrom.name and Container.restoreFrom.namespace, and forbid the field on ephemeral containers, in `pkg/apis/core/validation/validation.go`
- [ ] T074 [US3] Forbid `restoreFrom` in mirror (static) Pods in `plugin/pkg/admission/noderestriction/admission.go`
- [ ] T075 [US3] Implement CheckpointRestoreGrant validation for `data-model.md` CheckpointRestoreGrant.spec.targetNamespaces and CheckpointRestoreGrant.spec.checkpointNames in `pkg/apis/checkpoint/validation/validation.go`, and wire it into `pkg/registry/checkpoint/checkpointrestoregrant/strategy.go`
- [ ] T076 [US3] Add `admin`-only write verbs on `checkpointrestoregrants` (read for `view`/`edit`) to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate the featuregate testdata
- [ ] T077 [US3] Implement the Pod CREATE grant check in `plugin/pkg/admission/containercheckpoint/restore.go` using a grant informer index keyed by `(sourceNamespace, targetNamespace)`, covering `containers` and `initContainers` (research R11)
- [ ] T078 [US3] Add checkpoint→pod edges for `restoreFrom` (cross-namespace only while a matching grant exists), store→checkpoint edges for restore, and grant-informer-driven edge updates to `plugin/pkg/auth/authorizer/node/graph.go` and `plugin/pkg/auth/authorizer/node/graph_populator.go`
- [ ] T079 [P] [US3] Implement `spec.dump` decoding with the vendored `opencontainers/runtime-spec`, CRIU `creds`/`pstree` decoding with `protowire`, and a most-privileged comparison in `pkg/checkpoint/archive/{specdump.go,criu.go,privilege.go}` (research R7)
- [ ] T080 [US3] Implement `pkg/kubelet/containercheckpoint/resolver.go`: GET the checkpoint via the node graph and return `ErrCheckpointNotReady` naming the checkpoint and its phase or absence (data-model.md ContainerCheckpoint.status.phase)
- [ ] T081 [US3] Implement the per-node archive cache in `pkg/kubelet/containercheckpoint/cache.go` under `<kubelet-root>/checkpoint-cache/sha256/` (0700, single-flight per digest, digest verified before move-in and on every use, LRU capped by `restoreCacheSizeBytes`), fetching through `pkg/checkpoint/registry` with the store's credentials and `data-model.md` ContainerCheckpoint.status.archive.digest
- [ ] T082 [US3] Implement the comparison against the kubelet-generated Linux container config in `pkg/kubelet/containercheckpoint/security.go`, producing `RestoreSecurityMismatch` and `RestoreSettingsDiffer` messages in the format in `contracts/core-batch-api-additions.md` (FR-030, FR-031)
- [ ] T083 [US3] Add `ErrCheckpointNotReady` and the reasons `CheckpointNotReady`, `RestoreFailed` and `RestoreSecurityMismatch` to `pkg/kubelet/images/types.go` and `pkg/kubelet/container/sync_result.go`, and the Events `Restored`, `RestoreFailed`, `RestoreSecurityMismatch` and `RestoreSettingsDiffer` to `pkg/kubelet/events/event.go`
- [ ] T084 [US3] Implement the restore path in `startContainer` in `pkg/kubelet/kuberuntime/kuberuntime_container.go`: resolve, fetch/cache, check security before calling the runtime, `CreateContainer` with the archive path, no fallback on error, and the post-start `/proc/<pid>/status` defence-in-depth check (research R10). Honour `restoreEnabled` and the gate with `RestoreFailed: restore disabled on node <n>`
- [ ] T085 [P] [US3] Add restore metrics (`kubelet_container_restores_total`, `kubelet_container_restore_duration_seconds` with a `cache` label) to `pkg/kubelet/containercheckpoint/metrics.go`
- [ ] T086 [US3] Wire the resolver and cache into the kubelet runtime manager in `pkg/kubelet/kubelet.go`

**Checkpoint**: User Stories 1–3 work on their own. The P1 business value (warm start and promotion) is delivered.

---

## Phase 6: User Story 4 - Forensic capture with tamper-resistant retention (Priority: P2)

**Goal**: Responders without node access or `cluster-admin` freeze a container into a cluster store under a hold that namespace roles cannot delete, shorten, unhold or download.

**Independent Test**: A user bound to `checkpoint-responder` runs `kubectl checkpoint POD -c api -n payments --forensic --retain 400d`. The namespace `admin` is denied delete, spec change, shortening, hold removal and download. Retention can be extended only by the responder. After expiry the hold is released (quickstart S4).

### Tests for User Story 4 ⚠️

- [ ] T087 [P] [US4] Forensic validation tests in `pkg/apis/checkpoint/validation/validation_test.go`: Forensic with a namespace store, `forensic` set on non-Forensic, `ttlSecondsAfterCompletion` on Forensic, `retainFor` below the minimum, `retainUntil` lowered or cleared
- [ ] T088 [P] [US4] Admission tests in `plugin/pkg/admission/containercheckpoint/forensic_test.go`: `forensic` verb required on create; `capture` alone insufficient for Forensic; `forensic` alone insufficient for Diagnostic/Migration; `retainUntil` change without `forensic`; the controller one-time set exempted; finalizer removal by non-controller denied; DELETE during the hold denied with the message naming the expiry; CONNECT download of a Forensic checkpoint without `forensic` denied
- [ ] T089 [P] [US4] Controller tests in `pkg/controller/containercheckpoint/forensic_test.go`: `retainUntil` set once at `Completed`/`Failed` from capture time (or `creationTimestamp`) plus `retainFor` or the default; `Held` condition messages; hold released and `HoldReleased` emitted after expiry
- [ ] T090 [P] [US4] Integration test in `test/integration/containercheckpoint/forensic_test.go` implementing the SC-007 matrix with real RBAC (namespace `admin`/`edit` vs `checkpoint-responder` vs controller ServiceAccount), including namespace deletion staying `Terminating` while a hold is active

### Implementation for User Story 4

- [ ] T091 [US4] Add the Forensic rules for `data-model.md` ContainerCheckpoint.spec.purpose, ContainerCheckpoint.spec.storeRef, ContainerCheckpoint.spec.forensic.retainFor, ContainerCheckpoint.spec.forensic.retainUntil and ContainerCheckpoint.spec.ttlSecondsAfterCompletion to `pkg/apis/checkpoint/validation/validation.go`, and relax the T038 immutability to let `forensic.retainUntil` go from unset to set or increase
- [ ] T092 [US4] Add the `checkpoint.k8s.io/forensic-hold` finalizer on Forensic create in `pkg/registry/checkpoint/containercheckpoint/strategy.go` (`data-model.md` "Finalizers & conditions")
- [ ] T093 [US4] Implement the Forensic admission rules from `contracts/authorization.md` in `plugin/pkg/admission/containercheckpoint/forensic.go` (create verb, `retainUntil` change verb with the controller SA exemption, finalizer-removal guard, DELETE deny while `retainUntil` is unset or in the future, CONNECT `forensic` verb) and dispatch to them from `admission.go`
- [ ] T094 [US4] Add the `checkpoint-responder` ClusterRole (no binding by default) per `contracts/authorization.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml`
- [ ] T095 [US4] Implement hold handling in `pkg/controller/containercheckpoint/forensic.go`: set `data-model.md` ContainerCheckpoint.spec.forensic.retainUntil once using `DefaultForensicRetention`, maintain the `Held` condition, remove the finalizer and emit `HoldReleased` after expiry, and requeue at the expiry time
- [ ] T096 [US4] Add `--forensic` and `--retain` (accepts `d` units, sets `forensic.retainFor`) and `--store cluster/NAME`, mutually exclusive with `--migrate` and `--ttl`, to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with cases in `checkpoint_test.go`

**Checkpoint**: Forensic capture works on its own on top of US1.

---

## Phase 7: User Story 5 - Bring your own registry with self-service diagnostics (Priority: P2)

**Goal**: Namespace admins configure their own `CheckpointStore`, which reports a specific, redacted `Ready` reason within 60 s and can never be used to reach internal addresses.

**Independent Test**: Create a namespace store with wrong credentials and observe `Ready=False, reason=AuthFailed` with URL, status and body excerpt within 60 s. Fix the Secret and observe `Ready=True` on the next probe. An endpoint resolving to `169.254.169.254` reports `DestinationNotAllowed` and sends zero requests there (quickstart S5).

### Tests for User Story 5 ⚠️

- [ ] T097 [P] [US5] CheckpointStore validation tests in `pkg/apis/checkpoint/validation/validation_test.go` (endpoint with path, userinfo, query or `http://`; repository components; Secret name)
- [ ] T098 [P] [US5] Store controller tests for namespace stores in `pkg/controller/containercheckpoint/store/controller_test.go`: Secret change triggers a re-probe, `InvalidCredentialsSecret` cases, cross-host redirect without credentials, and `DestinationNotAllowed` with an empty excerpt
- [ ] T099 [P] [US5] Node authorizer tests in `plugin/pkg/auth/authorizer/node/graph_test.go` for the checkpointStore→checkpoint and secret→checkpointStore edges (only for checkpoints assigned to or restored on this node)
- [ ] T100 [P] [US5] Integration test in `test/integration/containercheckpoint/store_test.go`: a fake TLS registry gives each probe reason; SC-009 egress denial counts zero connections to loopback, link-local and service-range listeners; `edit` cannot write stores and `admin` can

### Implementation for User Story 5

- [ ] T101 [US5] Implement CheckpointStore validation for `data-model.md` CheckpointStore.spec.endpoint, CheckpointStore.spec.repository, CheckpointStore.spec.credentialsSecretRef.name and CheckpointStore.spec.caBundle in `pkg/apis/checkpoint/validation/validation.go`, and wire it into `pkg/registry/checkpoint/checkpointstore/strategy.go`
- [ ] T102 [US5] Extend `pkg/controller/containercheckpoint/store/controller.go` to namespace `CheckpointStore`s, with a Secret informer index by referenced Secret for re-probes and the `scope` metric label, writing `data-model.md` CheckpointStore.status.conditions and CheckpointStore.status.lastProbe
- [ ] T103 [US5] Resolve `storeRef.kind=CheckpointStore` within the checkpoint's namespace in `plugin/pkg/admission/containercheckpoint/capture.go` (`data-model.md` ContainerCheckpoint.spec.storeRef; there is no namespace field, so other namespaces cannot be expressed)
- [ ] T104 [US5] Add `checkpointStore` vertices and the checkpointStore→checkpoint and secret→checkpointStore edges to `plugin/pkg/auth/authorizer/node/graph.go` and `plugin/pkg/auth/authorizer/node/graph_populator.go`
- [ ] T105 [US5] Add `admin` write verbs on `checkpointstores` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate the featuregate testdata
- [ ] T106 [P] [US5] Use the namespace store's Secret (via `pkg/checkpoint/registry/credentials.go`) for kubelet push and pull in `pkg/kubelet/containercheckpoint/credentials.go`, called from `manager.go` and `cache.go`
- [ ] T107 [P] [US5] Use the namespace store's Secret for downloads in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`
- [ ] T108 [US5] Support `--store NAME` for namespace stores in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`

**Checkpoint**: Teams use their own registries without support tickets. US1–US5 each work on their own.

---

## Phase 8: User Story 6 - Migrate a preempted Job to another node (Priority: P2)

**Goal**: For opted-in Jobs, a node termination notice triggers a Migration checkpoint. The source Pod stops only after a verified upload, and the replacement Pod restores from it. Any failure falls back to an ordinary retry.

**Independent Test**: Taint a node with `checkpoint.k8s.io/termination-notice` while it runs a Job Pod with `nodeTerminationPolicy: CheckpointAndRestore`. A Migration checkpoint completes, the source Pod terminates with `DisruptionTarget`/`CheckpointMigration`, and the replacement resumes from the captured state. With a `Never` Pod or a failed upload, the Job retries cold with a `MigrationSkipped` Event (quickstart S6).

### Tests for User Story 6 ⚠️

- [ ] T109 [P] [US6] Batch validation and strategy tests in `pkg/apis/batch/validation/validation_test.go` and `pkg/registry/batch/job/strategy_test.go`: enum values, mutable only while suspended, dropped when the gate is off unless in use
- [ ] T110 [P] [US6] Job controller tests in `pkg/controller/job/node_termination_test.go`: on taint, one Migration checkpoint per container with an owner reference and the name `<pod>-<container>-mig-<hash>`; replacement Pods get `restoreFrom`; `Failed`/`PolicyNever`/timeout gives a cold start plus `MigrationSkipped`; `CheckpointMigration` disruptions don't count against `backoffLimit`
- [ ] T111 [P] [US6] Migration cases in `pkg/kubelet/containercheckpoint/manager_test.go`: the Pod terminates only after the manifest HEAD verifies; on a store or upload failure the Pod is not stopped
- [ ] T112 [P] [US6] e2e test in `test/e2e/node/checkpoint_restore.go` for Job migration via the taint (US6-1, US6-2) and `kubectl checkpoint --migrate` (US6-3)

### Implementation for User Story 6

- [ ] T113 [US6] Add `NodeTerminationPolicy` and `JobSpec.NodeTerminationPolicy` (`+featureGate=ContainerCheckpointAPI`) to `staging/src/k8s.io/api/batch/v1/types.go` and `pkg/apis/batch/types.go` per `contracts/core-batch-api-additions.md` (`data-model.md` §5 JobSpec.nodeTerminationPolicy), then run `make update`
- [ ] T114 [US6] Drop the field when the gate is off and it is not in use in `pkg/registry/batch/job/strategy.go`, and validate `data-model.md` §5 JobSpec.nodeTerminationPolicy (enum, mutable only while suspended) in `pkg/apis/batch/validation/validation.go`
- [ ] T115 [US6] Add Pod termination after a verified upload for `Migration` (condition `DisruptionTarget`, reason `CheckpointMigration`, Pod phase `Failed`) to `pkg/kubelet/containercheckpoint/manager.go` (research R5 step 7)
- [ ] T116 [US6] Implement the migration flow in `pkg/controller/job/node_termination.go` and hook it into `pkg/controller/job/job_controller.go`: Node informer on `TerminationNoticeTaintKey`, Migration checkpoint creation, `restoreFrom` on replacement Pods, cold-start fallback, the `backoffLimit` exemption, and the Events `MigrationCheckpointCreated`/`MigrationRestored`/`MigrationSkipped` (the `MigrationSkipped` reason names `PolicyNever` per US2-2)
- [ ] T117 [US6] Grant `system:controller:job-controller` `create, get, list, watch, capture` on `containercheckpoints` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`, and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/controller-roles-featuregates.yaml`
- [ ] T118 [US6] Add `--migrate` (sets `purpose: Migration` and warns that the Pod will be terminated after upload) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with cases in `checkpoint_test.go`

**Checkpoint**: Preempted opted-in Jobs resume elsewhere. Everything else is unaffected.

---

## Phase 9: User Story 7 - Import an externally produced checkpoint (Priority: P3)

**Goal**: Register an archive already in the team's own store as a `Completed` checkpoint without capturing anything, and restore it under the same security rules.

**Independent Test**: Push a `crictl checkpoint` archive to a namespace store, create an imported checkpoint, see it become `Completed` with archive and summary filled and an `Imported` Event, and restore it into a Pod with matching security settings. A reference outside the store prefix is rejected (quickstart S7).

### Tests for User Story 7 ⚠️

- [ ] T119 [P] [US7] Import validation and admission tests in `pkg/apis/checkpoint/validation/validation_test.go` and `plugin/pkg/admission/containercheckpoint/importref_test.go`: reference length, purpose must be Diagnostic, prefix outside the namespace store, the default store outside `<repo>/<namespace>/`, and the message naming the allowed prefix
- [ ] T120 [P] [US7] Archive detection tests in `pkg/checkpoint/archive/detect_test.go` (k8s artifactType, CRI-O checkpoint image annotation, plain tar with `config.dump` + `checkpoint/`, and rejection of an ordinary image)
- [ ] T121 [P] [US7] Controller import tests in `pkg/controller/containercheckpoint/import_test.go`: `ImportNotFound`, `ImportNotCheckpoint`, `ArchiveTooLarge` from manifest sizes, `Completed` with `imported=true` and no archive-cleanup finalizer
- [ ] T122 [P] [US7] Node e2e case in `test/e2e_node/checkpoint_restore_test.go`: an imported privileged archive gives `RestoreSecurityMismatch` (US7-4)

### Implementation for User Story 7

- [ ] T123 [US7] Validate `data-model.md` ContainerCheckpoint.spec.source.import.reference and the Diagnostic-only rule for imports in ContainerCheckpoint.spec.purpose in `pkg/apis/checkpoint/validation/validation.go`
- [ ] T124 [US7] Implement the import prefix check for `data-model.md` ContainerCheckpoint.spec.source.import.reference against the referenced store's endpoint and repository (adding `<namespace>/` for cluster stores) in `plugin/pkg/admission/containercheckpoint/importref.go` (research R14)
- [ ] T125 [P] [US7] Implement archive recognition in `pkg/checkpoint/archive/detect.go`
- [ ] T126 [US7] Implement import reconciliation in `pkg/controller/containercheckpoint/import.go`: manifest HEAD/GET with store credentials, `MaxArchiveSizeBytes`, stream inspection for the summary, `Completed` with `data-model.md` ContainerCheckpoint.status.archive.imported set, `Imported` Event, and the `container_checkpoint_imports_total` metric in `pkg/controller/containercheckpoint/metrics/metrics.go`

**Checkpoint**: Externally built checkpoints restore like captured ones.

---

## Phase 10: User Story 8 - Lifecycle: TTL, immutability, no orphaned archives (Priority: P3)

**Goal**: Non-forensic checkpoints expire after a configurable TTL, only the TTL can change, and deleting a captured checkpoint removes its archive or keeps retrying.

**Independent Test**: A short-TTL checkpoint and its archive disappear after the TTL with an `ArchiveDeleted` Event. An extended TTL survives. Any other spec change is rejected. With the store unreachable, the object stays terminating with `ArchiveDeletionFailed` (quickstart S8).

### Tests for User Story 8 ⚠️

- [ ] T127 [P] [US8] Update-validation tests in `pkg/apis/checkpoint/validation/validation_test.go`: TTL changes allowed for non-Forensic only; any other spec field change rejected
- [ ] T128 [P] [US8] Controller lifecycle tests in `pkg/controller/containercheckpoint/lifecycle_test.go`: default TTL applied from `completionTime`, per-object override, finalizer added once the archive is set and not imported, store DELETE then finalizer removal, `ArchiveDeletionFailed` with back-off on store error, a 405 operator hint, imported artifacts never deleted
- [ ] T129 [P] [US8] Integration test in `test/integration/containercheckpoint/lifecycle_test.go`: delete with a fake registry leaves zero manifests (SC-010); a deleted checkpoint referenced by a new Pod gives `CheckpointNotReady` naming it (US8-3)

### Implementation for User Story 8

- [ ] T130 [US8] Relax the T038 immutability in `pkg/apis/checkpoint/validation/validation.go` so `data-model.md` ContainerCheckpoint.spec.ttlSecondsAfterCompletion is mutable for non-Forensic checkpoints
- [ ] T131 [US8] Implement TTL expiry and archive cleanup in `pkg/controller/containercheckpoint/lifecycle.go`: `DefaultTTLAfterCompletion`, the `checkpoint.k8s.io/archive-cleanup` finalizer (only when `data-model.md` ContainerCheckpoint.status.archive.imported is false), store DELETE by digest, the `ArchiveDeletionFailed` condition with exponential back-off, the `ArchiveDeleted` Event, and `container_checkpoint_archive_deletions_total`
- [ ] T132 [US8] Add `--ttl` (sets `ttlSecondsAfterCompletion`) to `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`, with cases in `checkpoint_test.go`

**Checkpoint**: All user stories work on their own.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Gate-off behaviour, verification and end-to-end validation

- [ ] T133 [P] Gate-off integration test in `test/integration/containercheckpoint/gate_test.go` (FR-001, FR-002): the group is not served, `restoreFrom` and `nodeTerminationPolicy` are dropped on new objects and kept on existing ones, and the kubelet `/checkpoint` endpoint behaviour is unchanged
- [ ] T134 [P] Node e2e for `NodeFeatureDisabled` (kubelet gate off, control-plane gate on) and for `restoreFrom` failing rather than cold-starting on such a node, in `test/e2e_node/checkpoint_restore_test.go`
- [ ] T135 Run `make update`, then `make verify` (codegen, API rules in `api/api-rules/violation_exceptions.list`, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`, boilerplate, golangci-lint), and fix every reported issue in hand-written sources only
- [ ] T136 Run the automated checks and walk through scenarios S1–S8 and the gate-off checks in `specs/001-container-checkpoint-api/quickstart.md`, and record the results in the PR description, including AI-use disclosure per `AGENTS.md`
- [ ] T137 Review all user-visible messages against the templates in `specs/001-container-checkpoint-api/contracts/` and confirm each new `.go` file explains "why" only where the code is not self-evident

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Internally: T004 → T005/T006 → T007 → T008 → T009–T015. T016–T018 → T019. T021 → T023. T025 after T008.
- **User stories (Phases 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on every story you intend to ship.

### User Story Dependencies

| Story | Depends on | Notes |
|---|---|---|
| US1 (P1) | Foundational | MVP. Introduces the controllers, kubelet manager, download and kubectl. |
| US2 (P1) | US1 (kubelet manager) | Small. Its Forensic and Job matrix rows are completed in US4 and US6. |
| US3 (P1) | US1 (a `Completed` checkpoint to restore) | Independent of US2. |
| US4 (P2) | US1 | Independent of US3 and US5. |
| US5 (P2) | US1 (store controller, admission store resolution) | Independent of US3 and US4. |
| US6 (P2) | US1, US3 (restore of the replacement Pod) | Its PolicyNever path also satisfies US2-2. |
| US7 (P3) | US3 (restore), US5 (namespace store credentials) | |
| US8 (P3) | US1 | Independent of the others. |

### Shared files (no [P] across these tasks; apply in task-ID order)

- `pkg/apis/checkpoint/validation/validation.go`: T038–T040, T075, T091, T101, T123, T130
- `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: T043, T076, T094, T105 (and `controller_policy.go`: T043, T117)
- `plugin/pkg/auth/authorizer/node/graph*.go`: T044, T078, T104
- `pkg/kubelet/containercheckpoint/manager.go`: T051, T059, T115
- `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go`: T055, T096, T108, T118, T132
- `plugin/pkg/admission/containercheckpoint/capture.go`: T041, T103

### Within Each User Story

- Tests first. They must fail before implementation.
- API types → `make update` → validation/strategy → admission/authorizer → controllers/kubelet → kubectl.
- A story is complete at its checkpoint before the next priority starts, unless the work is staffed in parallel.

### Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T010–T012 after T009; T014 and T015; T016–T018; the egress tests (T020) with the registry tests (T022) and credentials (T024).
- Every story's test tasks marked [P] can run together.
- Once US1 is done: US2, US3, US4, US5 and US8 can proceed in parallel apart from the shared files listed above. US6 and US7 follow US3 and US5 respectively.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "Validation tests in pkg/apis/checkpoint/validation/validation_test.go"
Task: "Admission tests in plugin/pkg/admission/containercheckpoint/capture_test.go and store_test.go"
Task: "Node authorizer tests in plugin/pkg/auth/authorizer/node/node_authorizer_test.go"
Task: "Kubelet manager tests in pkg/kubelet/containercheckpoint/manager_test.go"
Task: "kubectl tests in staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/"

# Independent implementation pieces, together:
Task: "Archive summary parser in pkg/checkpoint/archive/{inspect.go,summary.go}"
Task: "Store probe controller in pkg/controller/containercheckpoint/store/controller.go"
Task: "KCM metrics in pkg/controller/containercheckpoint/metrics/metrics.go"
Task: "Kubelet capture metrics in pkg/kubelet/containercheckpoint/metrics.go"
```

## Parallel Example: User Story 3

```bash
Task: "Archive privilege comparison in pkg/checkpoint/archive/{specdump.go,criu.go,privilege.go}"
Task: "Restore metrics in pkg/kubelet/containercheckpoint/metrics.go"
# after T071 (make update):
Task: "dropDisabledFields in pkg/api/pod/util.go"
Task: "Grant check in plugin/pkg/admission/containercheckpoint/restore.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **Stop and validate**: run quickstart S1 and the US1 tests
5. This maps to plan.md PR slices 1–5 and 7 (partial)

### Incremental Delivery

1. Setup + Foundational → the group is served and the libraries are tested
2. US1 → self-service capture and download (MVP)
3. US2 → the opt-out guarantee (ship together with US1 to regulated tenants)
4. US3 → warm restore and promotion (headline value)
5. US4, US5, US6 → forensics, BYO registry, Job migration
6. US7, US8 → import and lifecycle hygiene
7. Polish → gate-off checks, `make verify`, quickstart

### Parallel Team Strategy

1. Everyone: Setup + Foundational.
2. Then: Developer A takes US1 → US2. Developer B prepares US3 tests and the archive privilege library (T065, T079).
3. After US1: A → US4/US8, B → US3 → US6, C → US5 → US7.

---

## Notes

- [P] tasks touch different files and depend on no incomplete task.
- [Story] labels map tasks to spec.md user stories for traceability.
- `data-model.md` is the canonical source for every cited field constraint. Tasks don't restate those constraints.
- Squash review fixes into the commits they fix. No `@mentions`, `fixes #` or `Co-authored-by:` in commit messages (`AGENTS.md`).
- The human author is responsible for every submitted change; see `CONTRIBUTING.md`.
