# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: `001-checkpoint-restore-api` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

## Repository facts that drive the decisions

| Fact | Location | Consequence |
|------|----------|-------------|
| `ContainerCheckpoint` feature gate exists, Beta since 1.30, default on | `pkg/features/kube_features.go` (~line 1455) | Spec's "existing runtime capability" is this gate. The new API gate is separate. |
| Node-level checkpoint endpoint `/checkpoint/{podNamespace}/{podID}/{containerName}` | `pkg/kubelet/server/server.go` (~line 118, 703, 1298) | Must stay unchanged (FR-042, SC-010). Its capture code can be factored into a shared helper. |
| CRI `CheckpointContainer(container_id, location, timeout)` | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` (~line 164, 2440) | Existing container-level capture primitive. |
| CRI `CheckpointPod` and `RestorePod` already defined, with a client implementation and kubelet metrics wrapper | `api.proto` (~line 166-183, 2453-2530), `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`, `pkg/kubelet/metrics/cri/instrumented_services.go` | Restore has no container-level RPC. `RestorePod` is pod-sandbox-level and expects the output format of `CheckpointPod`. |
| No kubelet caller of `CheckpointPod` or `RestorePod` | `grep` over `pkg/kubelet` | Kubelet integration is new work. |
| No `PodCheckpoint` API type and no `checkpoint.k8s.io` group in tree | `pkg/apis`, `staging/src/k8s.io/api` | The CRI comment refers to a `PodCheckpoint` with `status.checkpointedPodTemplate` that the API does not yet define. This plan defines the public objects. |
| In-tree alpha API group precedent | `staging/src/k8s.io/api/storagemigration/`, `pkg/apis/storagemigration/`, `pkg/registry/storagemigration/`, `hack/lib/init.sh` line ~115 | Pattern for a new group: API types, internal types, validation, registry, install, codegen group list. |
| Gated Pod-spec field precedent | `staging/src/k8s.io/api/core/v1/types.go` (`RestartPolicyRules`, `+featureGate=ContainerRestartRules`) | Pattern for `Container.RestoreFrom`. |
| Feature gate version table | `pkg/features/kube_features.go` (max version present is 1.38) | New gate starts at alpha in 1.38 (confirm against release calendar). |
| No OCI registry client vendored | `vendor/github.com/google/` (only btree, cadvisor, gnostic-models, go-cmp, nftables, pprof, uuid), `go.mod` | A registry client is a new dependency. It must be added with `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Existing node checkpoint e2e test | `test/e2e_node/checkpoint_container.go` (`feature.CheckpointContainer`) | Extend this suite for capture and restore on real containerd. |
| Constitution file is an unfilled template | `.specify/memory/constitution.md` (placeholders `[PRINCIPLE_1_NAME]` etc.) | No ratified principles exist. Gates come from `AGENTS.md`. See D1. |

## Decisions

### D1. Constitution gates
- **Decision**: Use the `AGENTS.md` constraints (generated files, go.mod via pin scripts, staging as source of truth, license boilerplate, focused changes, tests that matter) as the Constitution Check gates.
- **Rationale**: `.specify/memory/constitution.md` still contains only template placeholders, so it contributes no ratified principles to check against. `AGENTS.md` is the checked-in, binding project guidance.
- **Alternatives considered**: Fill in a constitution first (out of scope for this step, and the `speckit-constitution` skill is a separate step). Skip the gate check (rejected, since it hides real constraints).

### D2. API home: new in-tree group `checkpoint.k8s.io/v1alpha1`
- **Decision**: Add an in-tree alpha group `checkpoint.k8s.io/v1alpha1` with three kinds: `ContainerCheckpoint` (namespaced), `CheckpointStore` (namespaced), and `ClusterCheckpointStore` (cluster-scoped, one may be default). Use the `checkpoint.k8s.io` domain because the spec's annotation `checkpoint.k8s.io/policy` already uses it.
- **Rationale**: The restore field has to be a typed field on core `Container`, which only in-tree APIs can add. Kubelet behavior, admission, and controller-manager work are all in-tree. The `storagemigration` group shows that a new group can ship alpha in this tree.
- **Alternatives considered**: A CRD outside the tree (rejected: cannot add the `Container` field, cannot make the kubelet honor it, and cannot gate it with `ContainerCheckpointAPI`). A single kind with a `scope` field (rejected: RBAC and the default-store rule are clearer with separate kinds).

### D3. Restore reference lives on core `Container`
- **Decision**: Add `Container.RestoreFrom *ContainerRestoreFrom` (`name`, optional `namespace`) to core/v1 `Container`, behind `+featureGate=ContainerCheckpointAPI`. Pod templates inherit it because they use the same type. Drop the field when the gate is off (`pkg/api/pod/util.go`-style drop-disabled-fields).
- **Rationale**: The spec requires the field in Pod templates (FR-027) and validation at create time. A typed field gets OpenAPI, validation, and generated clients for free.
- **Alternatives considered**: An annotation (rejected: untyped, no validation, does not travel through the Pod template schema cleanly).

### D4. Capture primitive: CRI `CheckpointPod` with one container
- **Decision**: Capture calls CRI `CheckpointPod` with `container_ids` set to the one requested container, writing into a kubelet-owned empty staging directory. Use `CheckpointContainer` only as a diagnostic fallback, not as a restorable path.
- **Rationale**: `RestorePod` consumes the output of `CheckpointPod` ("checkpoint data … layout and format are runtime-defined"). Using the same producer and consumer avoids a format mismatch. `CheckpointPod` accepts a subset of running containers, so a single-container capture is valid.
- **Alternatives considered**: `CheckpointContainer` for capture (rejected for alpha: its archive format is not documented as consumable by `RestorePod`, and restore would then have no supported path). Pod-wide capture of all containers (rejected: the spec's unit is a container, and it would pause unrelated containers).
- **Risk**: `CheckpointPod` pauses every selected container for the duration of capture. The spec's "process identifiers unchanged" (FR-003) is still met because the runtime resumes them before returning. Spike S1 must confirm this against containerd 2.x.

### D5. Archive transfer happens on the node, with a registry client in the kubelet
- **Decision**: The kubelet pushes captured archives to the selected store, and pulls archives by digest for restore, using a Go OCI registry client pinned through `hack/pin-dependency.sh` (candidate: `github.com/google/go-containerregistry`; final choice is spike S2). The kubelet reads the store's referenced Secret through a new, narrow NodeAuthorizer rule that only covers Secrets referenced by checkpoints or restoring Pods assigned to that node.
- **Rationale**: The archive is on the node, and the runtime cannot push to a registry. Moving bytes through the control plane would be a large new data path. The spec already says nodes need credentials for the default store (Assumptions: "Default store").
- **Alternatives considered**: The control plane pulls archives from the node (rejected: it needs node-to-control-plane data transfer and a new node proxy path). A sidecar agent (rejected for alpha: a new deployable component that the spec does not describe).
- **Risk**: Giving nodes read access to tenant store Secrets widens node secret access. This needs sig-auth and sig-node review before beta. Recorded in the plan's Complexity Tracking.

### D6. Store probes run in kube-controller-manager
- **Decision**: A new controller in kube-controller-manager probes each `CheckpointStore` and `ClusterCheckpointStore` on create and then every 60 seconds (configurable, FR-043). It follows redirects, uses a 10-second timeout, runs the registry token flow, and checks writability of the repository. It writes `Ready` with reason and message (FR-015 to FR-018).
- **Rationale**: The spec requires control-plane reachability for probes (Assumptions: "Store trust"). A central probe also gives one place to rate-limit registry calls.
- **Alternatives considered**: Probing on each node (rejected: N× registry load, and nodes may not reach the registry until a capture). Probing in the API server (rejected: request path must stay fast and the API server should not run background I/O).

### D7. Checkpoint lifecycle controller in kube-controller-manager
- **Decision**: A second KCM controller owns checkpoint lifecycle: per-container serialization (FR-006), `Pending` queueing, dispatch to the node, import processing (reads the manifest from the store, no node involved, FR-009 to FR-011), `NodeLost` detection, non-forensic TTL removal (FR-021), and archive deletion with a finalizer that keeps the object while deletion fails (FR-024).
- **Rationale**: These are cluster-wide decisions that need a single writer. Node-side work only records the outcome.
- **Alternatives considered**: Driving the state machine from the kubelet (rejected: a node-lost checkpoint has no live kubelet to drive it). Putting all logic in the API registry (rejected: the registry cannot run long operations).

### D8. Opt-out is enforced at three points
- **Decision**: The annotation `checkpoint.k8s.io/policy: Never` is checked (a) at create time by the admission plugin (reads the Pod), (b) by the lifecycle controller before dispatch, and (c) by the kubelet immediately before any archive byte is written to a store or the node (FR-005, Assumptions "Opt-out re-check during capture"). Refusal reason is `PolicyNever`.
- **Rationale**: The kubelet check closes the window where the annotation is added during capture. Create-time admission gives the user an immediate error.
- **Alternatives considered**: A stronger control such as a separate RBAC gate (deferred by the spec, Assumptions "Opt-out annotation strength").

### D9. Restore: wait, cache, then `RestorePod`
- **Decision**: When kubelet syncs a Pod with a container that sets `restoreFrom`: (1) if the referenced checkpoint is not `Completed`, keep the container in `ContainerCreating` with reason `CheckpointNotReady` (FR-029); (2) fetch the archive by digest into a node-local cache at `<kubelet-root>/checkpoints/cache/<digest>` unless already present (FR-034); (3) call CRI `RestorePod` with `container_configs` built from the restoring Pod's spec for the containers that name that checkpoint; (4) call `StartContainer` on returned IDs; (5) start remaining Pod containers with the normal path in the restored sandbox. On any failure, surface `RestoreFailed` and never fall back to cold start (FR-033).
- **Rationale**: This follows the CRI contract as written (`RestorePod` returns `CREATED` containers and the caller starts them, after pre-start hooks).
- **Alternatives considered**: Restoring via `CreateContainer` with the archive as image (not in the CRI; rejected). Restoring only when the whole Pod is one container (rejected: spec allows sidecars; spike S1 decides how to handle sidecars).
- **Risk**: Sandbox creation in `SyncPod` gets a second branch. Spike S1 must confirm how the runtime handles sidecars that are not in the checkpoint.

### D10. Restore authorization follows the PRD
- **Decision**: No admission check on the checkpoint's namespace for restore (FR-030). Record the cross-namespace read risk in the spec's Assumptions and in the plan's Complexity Tracking as a sig-auth review item before beta.
- **Rationale**: Spec and PRD decision. Changing it is a product decision, not an implementation one.
- **Alternatives considered**: Requiring `get` on the referenced checkpoint at Pod create (rejected for alpha, listed as a deferred hardening option in the spec).

### D11. Download streams through the API server
- **Decision**: The `containercheckpoints/archive` subresource is served by the API server, which holds the default-store and namespace-store credentials it needs to read. It streams bytes from the registry and sets the digest header. The `kubectl` plugin verifies the digest on the client (FR-036).
- **Rationale**: FR-035 requires streaming through the API with no node access. The API server already reads Secrets in the same way for other features.
- **Alternatives considered**: Redirect to the registry (rejected: exposes the registry URL and bypasses RBAC on the archive). Node proxy (rejected: needs node access).

### D12. Roles and access
- **Decision**: Aggregate `view`, `edit`, and `admin` in the namespace through the existing `rbac.authorization.k8s.io/aggregate-to-*` labels. Add a `checkpoint-security-responder` ClusterRole that is not bound by default. No new role gets node, DaemonSet, or node-checkpoint permissions (FR-041, SC-009).
- **Rationale**: Matches the existing bootstrap RBAC pattern.
- **Alternatives considered**: Granting responders `cluster-admin` (rejected by the spec).

### D13. Feature gate and versions
- **Decision**: `ContainerCheckpointAPI`, alpha in 1.38, default off, with no dependency on `ContainerCheckpoint` at the API level. Kubelet features require both gates on.
- **Rationale**: Matches FR-042. The existing `ContainerCheckpoint` gate is Beta and on by default, so it stays as is.

### D14. Observability and audit
- **Decision**: Events use the existing recorder on `ContainerCheckpoint` and restoring Pods. Metrics are counters and histograms in the subsystem that owns each action (`kubelet` for capture and restore, `kube-controller-manager` for probes and lifecycle), with labels for purpose and result. Audit is covered by the default API audit policy for the new resources, plus an audit-level rule for `archive` reads.
- **Rationale**: FR-044 to FR-046 map to existing mechanisms with no new infrastructure.

## Spikes (must complete before the implementation phase)

| ID | Question | Method | Blocks |
|----|----------|--------|--------|
| S1 | Does containerd 2.x implement `CheckpointPod` and `RestorePod` with single-container selection? Does capture leave the container running? How are sidecars handled on restore? | Build containerd 2.x with the CRI; run the checkpoint and restore e2e_node cases manually | D4, D9 |
| S2 | Which OCI client library and version to pin? What is its license, vendor size, and support for redirects, token flow, and range reads? | Compare candidates; pin with `hack/pin-dependency.sh`; run `hack/update-vendor.sh` | D5, D6, D11 |
| S3 | How does the NodeAuthorizer express a Secret read scoped to checkpoints and Pods bound to a node? | Read `plugin/pkg/auth/authorizer/node/` and the graph builder | D5 |

## Open items (for review, not blocking the plan)

- sig-auth: cross-namespace restore read risk (D10).
- sig-node: node read access to store Secrets (D5).
- Payments design partner and sig-node: migration capture versus opt-out conflict is resolved as "opt-out wins" in the spec's Assumptions. The plan follows that.
