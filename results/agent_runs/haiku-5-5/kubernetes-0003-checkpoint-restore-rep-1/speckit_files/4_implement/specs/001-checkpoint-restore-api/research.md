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
- **Spike result (S1, T001)**: Not verified at runtime (no containerd, runc, or crictl here). The CRI contract supports single-container capture and the resume guarantee. See "Spike results" below.

### D5. Archive transfer happens on the node, with a registry client in the kubelet
- **Decision**: The kubelet pushes captured archives to the selected store, and pulls archives by digest for restore, using a Go OCI registry client pinned through `hack/pin-dependency.sh` (candidate: `github.com/google/go-containerregistry`; final choice is spike S2). The kubelet reads the store's referenced Secret through a new, narrow NodeAuthorizer rule that only covers Secrets referenced by checkpoints or restoring Pods assigned to that node.
- **Rationale**: The archive is on the node, and the runtime cannot push to a registry. Moving bytes through the control plane would be a large new data path. The spec already says nodes need credentials for the default store (Assumptions: "Default store").
- **Alternatives considered**: The control plane pulls archives from the node (rejected: it needs node-to-control-plane data transfer and a new node proxy path). A sidecar agent (rejected for alpha: a new deployable component that the spec does not describe).
- **Risk**: Giving nodes read access to tenant store Secrets widens node secret access. This needs sig-auth and sig-node review before beta. Recorded in the plan's Complexity Tracking.
- **Spike result (S2, T002; S3, T003; T004)**: Client is `github.com/google/go-containerregistry` v0.22.1 (Apache-2.0). Scoping extends the NodeAuthorizer graph with no RBAC change. Default-store credentials come from a kubelet file flag. See "Spike results" below.

### D6. Store probes run in kube-controller-manager
- **Decision**: A new controller in kube-controller-manager probes each `CheckpointStore` and `ClusterCheckpointStore` on create and then every 60 seconds (configurable, FR-043). It follows redirects, uses a 10-second timeout, runs the registry token flow, and checks writability of the repository. It writes `Ready` with reason and message (FR-015 to FR-018).
- **Rationale**: The spec requires control-plane reachability for probes (Assumptions: "Store trust"). A central probe also gives one place to rate-limit registry calls.
- **Alternatives considered**: Probing on each node (rejected: N× registry load, and nodes may not reach the registry until a capture). Probing in the API server (rejected: request path must stay fast and the API server should not run background I/O).
- **Spike result (S2, T002)**: The client's HTTP fetcher hard-codes an SSRF redirect check (`checkRedirectSSRF`). A registry that redirects blob reads from a public host to a private or link-local address fails. The probe must report this case clearly. Verify in T024 before relying on it.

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
- **Spike result (S1, T001)**: Sidecar policy tightened for alpha. A Pod with `restoreFrom` must be a single-container Pod with no init containers. This is a departure from the spec's sidecar wording and needs owner sign-off. See "Spike results" below.

### D10. Restore authorization follows the PRD
- **Decision**: No admission check on the checkpoint's namespace for restore (FR-030). Record the cross-namespace read risk in the spec's Assumptions and in the plan's Complexity Tracking as a sig-auth review item before beta.
- **Rationale**: Spec and PRD decision. Changing it is a product decision, not an implementation one.
- **Alternatives considered**: Requiring `get` on the referenced checkpoint at Pod create (rejected for alpha, listed as a deferred hardening option in the spec).

### D11. Download streams through the API server
- **Decision**: The `containercheckpoints/archive` subresource is served by the API server, which holds the default-store and namespace-store credentials it needs to read. It streams bytes from the registry and sets the digest header. The `kubectl` plugin verifies the digest on the client (FR-036).
- **Rationale**: FR-035 requires streaming through the API with no node access. The API server already reads Secrets in the same way for other features.
- **Alternatives considered**: Redirect to the registry (rejected: exposes the registry URL and bypasses RBAC on the archive). Node proxy (rejected: needs node access).
- **Spike result (S2, T002)**: Media type placeholder kept. The client has no range-read API, which alpha does not need (whole-blob streaming). See "Spike results" below.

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

## Spike results

Status: S1 is documentation-only and not verified at runtime. S2 and S3 were checked against module metadata and source. T004 is decided. Items marked **Departure** need owner sign-off before implementation.

### S1 (T001): containerd 2.x `CheckpointPod` and `RestorePod`

- **Environment**: `containerd`, `runc`, and `crictl` are not installed, and `/run/containerd` does not exist. **Not verified here; needs containerd 2.x run.** Nothing in this subsection is a runtime observation.
- **CRI contract** (`staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`, `CheckpointPod` ~166-175 and message ~2453-2483; `RestorePod` ~177-183 and message ~2485-2533):
  - `CheckpointPod`: `container_ids` must be non-empty, unique, running, and belong to the sandbox, and must be exactly the containers selected. The runtime pauses the selected containers before capturing any, and resumes all of them before returning on success, error, or deadline. It writes only into the caller's empty `output_path` and removes partial artifacts on error. The format is opaque.
  - `RestorePod`: `container_configs` must be non-empty, and its names must be exactly the set of container names in the checkpoint. On success it returns one `CREATED` container per config, not yet executed. On error the runtime removes the sandbox and containers it created. The caller must set a deadline.
  - Not stated by the contract: whether containers outside the checkpoint can be added to a restored sandbox, and whether `CreateContainer` into a restored sandbox is supported.
- **Kubelet today**: the `checkpoint` handler (`pkg/kubelet/server/server.go:1298`) calls `CheckpointContainer` only and returns the archive location. No kubelet code calls `CheckpointPod` or `RestorePod`. The endpoint stays unchanged (FR-042).
- **Capture (D4)**: `CheckpointPod` with `container_ids=[target]` is valid under the contract. "Container keeps running" rests on the resume guarantee, which is unverified at runtime. The contract addresses only the selected containers, so other Pod containers are not paused by this call.
- **Restore and sidecars (D9)**:
  - One capture produces one container, but `RestorePod` needs configs for exactly the checkpoint's container set, and each call creates one sandbox. A sidecar would need a step the contract does not define (adding containers to a restored sandbox). Two restoring containers from two checkpoints would need two sandboxes.
  - **Decision (conservative)**: at admission, reject a Pod with a `restoreFrom` unless it has exactly one regular container, that container is the one with `restoreFrom`, and it has no init containers. Reject a Pod with more than one `restoreFrom`. The message names the rule. Init containers are rejected too, because the checkpoint is taken after they have run and the contract does not say how a restore treats them.
  - **Departure**: this is stricter than the spec's sidecar wording. `contracts/node-cri.md` step 6 (start other containers through the normal path) is unused in alpha. Update the contract and the spec's Assumptions in a follow-up. This file is not edited for that.
- **Unverified, needs containerd 2.x run**: (1) that containerd 2.x implements `CheckpointPod` and `RestorePod` (not checked here); (2) that selected containers are running after a successful capture; (3) the pause window length; (4) that the runtime rejects a restore whose config set differs from the checkpoint; (5) behavior when the deadline expires mid-capture. Run `test/e2e_node/checkpoint_container.go` against a real runtime before P3 merges.

### S2 (T002): OCI registry client

- **Chosen**: `github.com/google/go-containerregistry` **v0.22.1** (latest on the module proxy). Pin with `hack/pin-dependency.sh github.com/google/go-containerregistry v0.22.1`, then run `hack/update-vendor.sh`. Do not run `go mod tidy`.
- **License**: Apache-2.0 (`LICENSE` in the module zip). The module's `go` directive is 1.25.0, below this repo's `go 1.27.0`.
- **Size**: about 7.6 MB of non-test Go source across the transitive set of `pkg/v1/remote`, measured in the module cache before vendor pruning. Largest: `docker/cli` (~1.6 MB), `klauspost/compress` (~1.3 MB), and go-containerregistry itself (~0.8 MB). Net-new vendored modules are go-containerregistry, `klauspost/compress`, `docker/cli`, and `docker/docker-credential-helpers`. Already vendored: logrus, go-digest, image-spec, `x/sync`, and `x/sys`. Confirm the final set with `hack/update-vendor.sh`.
- **Token flow**: supported. `pkg/v1/remote/transport/ping.go` (`Ping`) finds the auth challenge, and `bearer.go` runs the token exchange. The store probe (D6) can use both.
- **Redirects**: the fetcher's HTTP client sets `CheckRedirect: checkRedirectSSRF` (`pkg/v1/remote/fetcher.go` ~74-103). It rejects a redirect from a public host to a private or link-local IP. Same-host redirects pass. The check is hard-coded in the constructor. I did not verify whether a caller option can override it. **Risk**: on-prem registries that redirect blob reads to private object storage will fail. The probe must say so. Verify in T024.
- **Range reads**: not provided. The only `bytes=` parsing in the module is in `pkg/registry/blobs.go`, which is the test registry server. Alpha does not need ranges (D9 fetches whole blobs by digest; D11 streams whole archives). If needed later, use a custom `http.RoundTripper` through `remote.WithTransport`.
- **Digest verification**: `internal/verify` is used by `layer.go` and `fetcher.go`, so a blob read checks its digest at EOF. The kubelet must still compare against the digest stored on the checkpoint status.
- **Media type (D5, D6, D11)**: keep the placeholder `application/vnd.k8s.checkpoint.archive.v1` as the archive layer media type. I found no reason to change it. The manifest keeps `application/vnd.oci.image.manifest.v1+json`. **Unverified**: whether target registries accept this custom layer media type. No registry is available here.
- **Alternatives**: `oras-go` and `containers/image` were not evaluated. The choice rests on the license, the pure-Go client, and the verified token and redirect code paths.

### S3 (T003): NodeAuthorizer scoping for checkpoint store Secrets

- **Existing path**: `Authorize` (`plugin/pkg/auth/authorizer/node/node_authorizer.go:119`) routes `secrets` to `authorizeReadNamespacedObject` (:135-136, :210), then `authorize` (:230), then `hasPathFrom` (:511). `hasPathFrom` checks the destination-edge index, then runs a DFS from the secret vertex that counts only destination edges whose destination is the requesting node.
- **Node RBAC**: `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:243-246` already grants nodes `get, list, watch` on `secrets`. The graph narrows the grant, so `NodeRules()` needs no change.
- **Graph precedents**: `AddPod` (`graph.go:361`) adds `secret -> pod` and `pod -> node` (destination). `AddPV` (`graph.go:525`) adds `secret -> pv` with a nil destination and lets the chain reach the node. `AddPodCertificateRequest` (`graph.go:495`) is the model for a node-bound object: its own vertex type `pcrVertexType`, with an authoritative destination edge to the node.
- **Proposed scoping (for T075; not implemented here)**:
  1. Add `containerCheckpointVertexType` to the enum (`graph.go` ~117-131), the name map (~133), and the authoritative map (~151). Add a destination edge `containerCheckpoint -> node` when `status.nodeName` is set. This mirrors `pcrVertexType`.
  2. For each ContainerCheckpoint that uses a store, add `secret(store credentials) -> containerCheckpoint` with a nil destination, as `AddPV` does.
  3. For a Pod with a `restoreFrom` whose checkpoint uses a store, add `secret -> pod` with the node as destination. Put this in a new graph method, not in `AddPod`. The store lookup needs listers, and `AddPod` runs under the graph lock with no informer access.
  4. In `graph_populator.go`, extend `AddGraphEventHandlers` (:75) with informers for ContainerCheckpoint, CheckpointStore, and ClusterCheckpointStore. Add workers beside `processAddOrUpdatePod` (:447). Pass the informers from `pkg/kubeapiserver/authorizer/config.go:127-138`.
  5. On delete, remove the store Secret edges when the last referencing object goes away. Use `deleteEdgesLocked` (`graph.go:242`) or delete the vertex.
- **Files to extend**: `plugin/pkg/auth/authorizer/node/graph.go`, `graph_populator.go`, `pkg/kubeapiserver/authorizer/config.go`, and the rules comment in `node_authorizer.go:47-56` (documentation only). Add test cases to `graph_test.go` and `node_authorizer_test.go`: the owning node reads the store Secret, another node is denied, and an unreferenced Secret is denied. sig-auth and sig-node review before P5 (T075).

### T004: kubelet and control-plane credentials for the default store

- **Kubelet default-store credentials (decided)**: add kubelet flag `--checkpoint-default-store-credentials-file` (proposed name; the only existing related flags are `--image-credential-provider-*`). Its value is a path to a `kubernetes.io/dockerconfigjson` file. The kubelet reads it only when handling a ContainerCheckpoint with `status.nodeName` set to this node, or a restoring Pod whose checkpoint uses the default store. It re-reads the file on each use, so rotation needs no restart. The flag is inert unless `ContainerCheckpointAPI` is on.
  - Why not NodeAuthorizer: it keeps default-store credentials out of Secret access on the node (FR-014, SC-009).
  - **Risk**: this is a second copy of the credentials. Nothing enforces that the file matches the default store's Secret. A probe failure reports the Secret, not the file. Document in `operations.md`.
- **Default-store configuration**:
  - One `ClusterCheckpointStore` with `default: true`. Validation rejects a second default. Its `credentialsSecretRef` names a Secret by namespace and name, and the namespace is operator-controlled.
  - **API server**: no store flags. It reads the default store from the ClusterCheckpointStore object and reads the referenced Secret for archive streaming (D11). Read it with a direct `get`, not an informer, so RBAC can use a Role with `resourceNames`. List and watch cannot be limited by `resourceNames`.
  - **Controller manager**: no store flags. Same direct `get` for probes (D6) and import processing (D7).
  - **RBAC**: one Role in the Secret's namespace, granting `get` on that one Secret. Bind it to the identities the API server and controller manager use for their clients. Which identities to bind is a later task.
  - **Departure**: D11 says the API server "already reads Secrets in the same way for other features". The only precedent is an informer-backed Secret lister in `pkg/kubeapiserver/options/authentication.go:713-725`. No REST handler reads Secrets this way today. The archive handler needs new client wiring.

## Open items (for review, not blocking the plan)

- sig-auth: cross-namespace restore read risk (D10).
- sig-node: node read access to store Secrets (D5).
- Payments design partner and sig-node: migration capture versus opt-out conflict is resolved as "opt-out wins" in the spec's Assumptions. The plan follows that.

## Implementation status

- **Sidecar decision**: Single-container Pods only, with no init containers, for alpha (see D9 and S1).
- **Pinned version**: `github.com/google/go-containerregistry` v0.22.1. Minimal version selection also moved `github.com/cpuguy83/go-md2man/v2` from v2.0.6 to v2.0.7.
- **Archive streaming**: The API server reads archives through `pkg/registry/checkpoint/containercheckpoint/archive/registry.go`, which reuses the kubelet's `OpenArchive` and `ParseDockerConfigJSON`. It reads the store's credentials Secret with its own loopback client, so a caller needs only `get` on `containercheckpoints/archive`. The digest is checked by the client, because the bytes are streamed before they are verified.
- **Default store uniqueness**: The check is list-then-write, followed by a post-write re-check. If a second default is found, the candidate is demoted with an update conditioned on its own ResourceVersion. A concurrent race can leave no default, but never two that persist. A transient window with two defaults is possible. Compare-and-swap on the existing default is not possible when none exists.
- **Spec deviations**:
  - Forensic retention is a timestamp pointer, set by the lifecycle controller rather than defaults.go.
  - Sidecars are restricted (see above).
  - Cluster store credentials are read from `kube-system`.
  - The probe controller's ClusterRole grants cluster-wide `get` on Secrets, because RBAC cannot name store namespaces.
- **Open items**:
  - A restored container that exits is cold-restarted under its restart policy, which conflicts with FR-033. The restart path in `kuberuntime_manager.go` starts any container in `ContainersToStart` that is not the one restored in the same sync. It needs a decision on the status and event to report before a guard is added.
  - The restore wait is reported as a sandbox sync error (`ErrCreatePodSandbox`), not as a container `CheckpointNotReady` waiting reason. The restore reason is dropped at `createSandboxResult.Fail`, and the status builder in `kubelet_pods.go` hard-codes `ContainerCreating`.
