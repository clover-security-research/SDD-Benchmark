# Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

All findings below come from this repository (commit `d576041686e`) unless marked otherwise. Nobody was available to answer questions, so each open point was resolved by a decision recorded here. Decisions marked **Confirm** need an owner's sign-off before implementation starts.

## R1: Existing checkpoint surface in the kubelet

**Finding**: The kubelet already exposes a node-level checkpoint endpoint, `/checkpoint/{podNamespace}/{podID}/{containerName}`, behind the `ContainerCheckpoint` gate (`pkg/kubelet/server/server.go:702-709`). Its authorization is a `nodes/checkpoint` subresource check (`pkg/kubelet/server/auth.go:76,127-128`). The kubelet forwards to CRI `CheckpointContainer` through `Kubelet.CheckpointContainer` (`pkg/kubelet/kubelet.go:3797-3830`), which writes a tar under the kubelet checkpoints directory.

**Decision**: Reuse the existing CRI `CheckpointContainer` call for capture. Leave the `/checkpoint` endpoint and its authorization untouched (FR-044, SC-010). The new capture path lives in a separate kubelet component that reads a `ContainerCheckpoint` object, calls the same CRI method, uploads the tar to a store, and records status.

**Rationale**: The runtime primitive already exists and is tested. Changing the node endpoint would break the stated regression requirement.

**Alternatives considered**: Extending the `/checkpoint` endpoint to upload to stores. Rejected because it would couple the old node-only path to the new API and change its authorization model.

## R2: CRI restore primitives

**Finding**: `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` already defines `CheckpointPod` and `RestorePod` (lines 166-183, 2453-2540). Both are pod-scoped. `RestorePod` takes `checkpoint_path`, a `PodSandboxConfig`, and `container_configs` for every container in the checkpoint, and returns containers in `CREATED` state. The client side exists (`staging/src/k8s.io/cri-client/pkg/remote_runtime.go:1171-1201`), and the kubelet metrics wrapper has both methods (`pkg/kubelet/metrics/cri/instrumented_services.go:386-399`). The kubelet does not call `CheckpointPod` or `RestorePod` yet. The proto also references `status.checkpointedPodTemplate` of a `PodCheckpoint`, but no `PodCheckpoint` API type exists in the tree.

**Finding**: There is no container-scoped restore RPC. The only container-scoped RPC is `CheckpointContainer`.

**Decision (Confirm, sig-node)**: Capture is container-scoped and uses `CheckpointContainer` (R1). Restore uses `RestorePod`. Each `restoreFrom` reference maps to a `RestorePod` call, whose `container_configs` must match the checkpoint's container set exactly. Alpha restriction: a Pod that uses `restoreFrom` must restore all of its regular containers from checkpoints taken as one matching set. Otherwise Pod admission rejects it. This is the narrowest rule that stays within the existing CRI contract. It is a restriction the spec does not state, and it is recorded here so that it can be reviewed.

**Rationale**: `RestorePod` is the only restore RPC in the tree. Adding a container-scoped restore RPC would mean a new CRI API revision, which is outside this feature's scope.

**Alternatives considered**:
- Add a container-scoped `RestoreContainer` CRI RPC. Rejected for Alpha, since it extends the CRI API and needs runtime implementations in containerd and CRI-O.
- Change capture to `CheckpointPod` so both sides are pod-scoped. Rejected because it changes the per-container semantics in the spec (Assumptions, "Scope") and the non-disruptive default in FR-003.

**Risk**: The pod-scoped restore rule constrains multi-container Pods. Runtime behavior for restoring one container of a multi-container checkpoint is unverified. The contract tests in tasks must cover it.

## R3: Feature gates

**Finding**: `ContainerCheckpoint` is defined in `pkg/features/kube_features.go:199` and is Beta, default `true` since 1.30 (lines 1455-1458). The name `ContainerCheckpointAPI` is not used anywhere in the tree.

**Decision**: Add `ContainerCheckpointAPI` as a new Alpha gate, default `false`, in `pkg/features/kube_features.go`. Declare it with a dependency on `ContainerCheckpoint` through the existing dependency map (`kube_features.go:2580`). Use the standard `featuregate` version entry for v1.39 (Alpha). The new gate gates the API group registration, Pod field validation, the controller, and the kubelet capture/restore path.

**Rationale**: Follows FR-044 and the existing gate conventions.

## R4: API group placement

**Finding**: Alpha API groups in this tree are placed under `staging/src/k8s.io/api/<group>/v1alpha1`, `pkg/apis/<group>/` (types, validation, install), `pkg/registry/<group>/`, and per-version storage in `pkg/kubeapiserver/default_storage_factory_builder.go`. The `lifecycle` group (`evictionrequests`, `evictions`) is a recent example of all of these (`default_storage_factory_builder.go:92-93`).

**Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`, following the `lifecycle` layout. The policy annotation `checkpoint.k8s.io/policy` (spec Key Entities) uses the same group name, so it is consistent.

**Rationale**: Matches the repo's conventions and the annotation name in the spec.

**Alternatives considered**: Put `ContainerCheckpoint` under `core/v1`. Rejected because it would need a core API review and cannot be gated as cleanly at Alpha.

## R5: OCI registry client

**Finding**: No registry client library is vendored (`vendor/github.com/google/` has no go-containerregistry or oras; `go.mod` has neither).

**Decision**: Implement a small OCI Distribution client in-tree using `net/http`. It covers: the `/v2/` probe with the bearer-token challenge flow, follow-redirects, a custom CA bundle, a 10-second timeout, `HEAD` for repository writability, and blob upload and download by digest. Digests use `github.com/opencontainers/go-digest`, which is already vendored.

**Rationale**: Keeps the dependency footprint at zero. The probe and transfer surface is small. Adding a registry library would require `hack/pin-dependency.sh` and `hack/update-vendor.sh`, and would pull in a large dependency tree for a feature still in Alpha.

**Alternatives considered**: Add `github.com/google/go-containerregistry` through `hack/pin-dependency.sh`. Rejected for Alpha because of the footprint. Revisit before Beta if the in-tree client grows beyond the surface listed above.

**Risk**: Hand-written registry code has more failure modes. The probe's error classification (FR-020, FR-021) must be tested against a fake registry (see tasks).

## R6: Authorization model

**Finding**: Pod-scoped RBAC for `edit`, `view`, and `admin` lives in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`. Node checkpoint access is authorized through `nodes/checkpoint` (R1).

**Decision**: Add aggregated rules to the existing `edit`, `view`, and `admin` bootstrap roles for the new resources (FR-042). Add a new cluster role `checkpoint-responder` (FR-043). Keep Pod-level restore authorization as "whoever can create the Pod" (FR-025). Do not add a new check.

**Rationale**: Matches FR-025 and the PRD. The cross-namespace restore risk is recorded in the spec and is not changed here.

## R7: Job preemption hook

**Finding**: `pkg/controller/job` exists, but there is no existing preemption hook that calls a checkpoint. The eviction path is in `pkg/kubelet/eviction`.

**Decision**: The Job controller requests `Migration` checkpoints through the new API, using the controller's own identity. It does this only for Jobs opted in at the Job level (spec Assumptions, PRD Q2) and skips Pods annotated `checkpoint.k8s.io/policy: Never` (FR-046).

**Rationale**: Requests go through the same admission and authorization as user requests, so there is no second write path.

## R8: Items that need external verification

These are not resolved by the repo. They are listed so the implementation phase starts with them.

- containerd 2.0 and CRI-O 1.25 restore behavior through `RestorePod` for a single container of a checkpoint, including the checkpoint/restore plugin requirement (spec Dependencies).
- Whether a runtime accepts a `CheckpointPod` request for a subset of a Pod's containers (the proto says it must, but no runtime is in this tree to test it).
- Registry behavior for redirects to regional hosts and for the 401/403 split between the registry and the token endpoint (spec US4).

Each item becomes a spike task in `tasks.md`.

### Spike results (Phase 2, tasks T004 to T006)

- **S1, RestorePod for one container of a multi-container checkpoint (T004): unverified.** This environment has no containerd, CRI-O, runc, or CRIU binary and no CRI socket, so the question cannot be answered here. The e2e-node tests (T024, T048) stay in place as the check, per D7.
- **S2, CheckpointPod for a subset of a Pod's containers (T005): unverified.** Same reason. No runtime is available to accept or reject the request.
- **S3, registry redirects and the 401/403 split (T006): modeled, not verified against a live registry.** `pkg/checkpoint/registry/client_test.go` covers the behaviors the spec describes: a 401 from the registry followed by a 403 from the token endpoint, a redirect to a regional host that receives the token, untrusted TLS, and the 10-second timeout. The fixture is described in `pkg/checkpoint/registry/testdata/README.md`. Behavior against real registries (ECR, GCR, Harbor, and similar) is still unverified.

## Sign-offs (T103)

All sign-offs below are **pending** until a human approves them. Nothing here is approved by implementation work.

- sig-node: R2 pod-scoped restore rule (D5). Implemented as written in `pkg/apis/core/validation/validation.go` (`validateRestoreFrom`). Set-membership is checked on the node, which is not yet written.
- sig-node: `Never` over `Migration` (FR-005). Implemented in `ValidatePolicy`, which refuses for every purpose.
- sig-auth: FR-025 cross-namespace restore. `restoreFrom.namespace` is accepted without extra authorization, pending review.
- sig-auth: FR-039 viewer archive download. `view` can `get` `containercheckpoints/archive` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, pending review.
- sig-apps: D3 Job opt-in via `checkpoint.k8s.io/migration: Enabled`. Not implemented yet (US8).

## Implementation deviations

Each is a decision taken without a reviewer. A reviewer can overturn it.

- **Gate version.** `ContainerCheckpointAPI` is declared at 1.38, not 1.39. `DefaultKubeBinaryVersion` is 1.38, and a gate declared for a later version is not registered, which fails `TestKubeFeaturesRegistered`.
- **Validation types.** Validation runs on the external `checkpoint.k8s.io/v1alpha1` types in `pkg/apis/checkpoint/validation`. The lifecycle group validates internal types. Moving the rules onto internal types is pending the registry strategies (T029 and later).
- **Writability probe (T066).** The probe starts a blob upload session and cancels it, instead of a HEAD on the repository. A HEAD does not show that the repository accepts writes.
- **`InvalidConfiguration` reason.** A store whose CA bundle holds no certificates gets `InvalidConfiguration`. None of the D6 reasons fits, so the reason is added.
- **ClusterCheckpointStore CA reference.** `caBundleSecretRef` names a namespace and a name. The data model gave no namespace for a cluster-scoped store.
- **Ephemeral containers.** `restoreFrom` exists on `EphemeralContainerCommon` only to keep the type in sync with `Container`, as the core conversion check requires. Validation rejects it there.
- **View role.** `view` does not read `ClusterCheckpointStore`. Its credential configuration must stay hidden from tenants (FR-016).
- **Generation environment.** `make update` ran here. The OpenAPI step needed etcd from `hack/install-etcd.sh`, plus temporary `ss` and `openssl` shims on `PATH` that live outside the repository. Those shims are environment-only and are not part of the change.
- **Open: declarative-validation coverage.** `test/declarative_validation/checkpoint/...` was generated by `make update` and currently fails its coverage check. It reports uncovered metadata and status-condition rules for each kind. Closing it needs hand-written test cases per kind, as `test/declarative_validation/lifecycle/...` has, or reviewed allowlist entries in `test/declarative_validation/coverage-allowlist.yaml`. Neither was added here.
