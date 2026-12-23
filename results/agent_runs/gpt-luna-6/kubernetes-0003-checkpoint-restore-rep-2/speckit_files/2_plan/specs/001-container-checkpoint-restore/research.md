# Research: Container Checkpoint and Restore

## Repository Findings

- `pkg/kubelet/server/server.go` exposes `/checkpoint/{podNamespace}/{podID}/{containerName}` only under `features.ContainerCheckpoint`. `pkg/kubelet/server/auth.go` maps it to the privileged `nodes/checkpoint` authorization. `pkg/kubelet/kubelet.go:CheckpointContainer` resolves a running container and asks CRI to write an archive under the kubelet checkpoint directory. This endpoint is node-local and remains an internal execution path; it is not a user API.
- CRI already defines `CheckpointPod`, `RestorePod`, and their request/response types in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. Client and metrics wrappers exist in `staging/src/k8s.io/cri-client/pkg/remote_runtime.go` and `pkg/kubelet/metrics/cri/instrumented_services.go`, but kubelet production code does not yet call `CheckpointPod` or `RestorePod`.
- CRI restore returns containers in `CREATED` state without executing their process. Kubelet must run pre-start hooks and then call `StartContainer`; restore integration belongs in the kubelet runtime sync path and must preserve this ordering.
- First-party resource APIs use staged public types, internal API types/conversion, REST storage providers and `pkg/controlplane` registration. Controller lifecycle patterns are available in `pkg/controller/ttlafterfinished`; controller setup is descriptor/wiring based in `cmd/kube-controller-manager/app`.
- The existing `ContainerCheckpoint` feature gate is Alpha false in v1.25 and Beta true by default in v1.30 (`pkg/features/kube_features.go`). The specification requires a separately disabled alpha gate for the higher-level API.

## Decisions

### 1. Add a first-party API group and a separate feature gate

**Decision**: Define `checkpoint.k8s.io/v1alpha1` resources `ContainerCheckpoint`, `CheckpointStore`, and cluster-scoped `ClusterCheckpointStore` in `staging/src/k8s.io/api`. Register matching internal API types, REST storage, client-go artifacts, and API-server group wiring. Use a new `CheckpointRestore` Alpha feature gate defaulting to false. Gate the API resources, controller, Pod reference handling, kubelet integration, and CLI behavior on it, and require the existing `ContainerCheckpoint` capability gate for node execution.

**Rationale**: Kubernetes core APIs do not use CRDs as the implementation path for first-party resources in this repository. A new gate avoids relying on `ContainerCheckpoint`, which is already Beta/default-on in this checkout and cannot satisfy the feature's disabled-by-default API contract.

**Alternatives considered**: A CRD-only implementation was rejected because the feature requires in-tree authorization, Pod admission, kubelet/runtime integration, and control-plane lifecycle behavior. Reusing only `ContainerCheckpoint` was rejected because its gate is no longer disabled by default.

### 2. Use the existing CRI pod checkpoint/restore boundary, extended by kubelet

**Decision**: Implement capture and restore through CRI `CheckpointPod` and `RestorePod`, selecting the requested source container for capture. Extend kubelet runtime sync so it downloads and verifies an archive before calling `RestorePod`, validates returned container identities, runs normal pre-start hooks, starts returned containers, and reports status/events. Keep the legacy `/checkpoint` handler for its current privileged node operation; add a separately authorized internal kubelet archive-transfer/operation interface for controller coordination.

**Rationale**: The existing CRI pod methods give kubelet a directory-based archive boundary and an explicit restore operation that creates runtime containers in `CREATED` state. The current container endpoint only produces a node-local file and cannot restore or transfer an archive. Routing node operations through kubelet preserves runtime ownership and the existing hook/start lifecycle.

**Alternatives considered**: Having the control-plane controller access CRI sockets or node files directly was rejected because it bypasses kubelet/runtime ownership and creates node-access assumptions. Sending raw registry credentials to end users was rejected by the credential requirements. Reusing the legacy per-container checkpoint format for restore was rejected because it does not define a matching restore call in this checkout.

### 3. Transfer archive streams through a privileged controller-to-kubelet path

**Decision**: The checkpoint controller authorizes the API request, resolves the assigned node, and calls a kubelet operation protected by node-scoped authorization. Kubelet writes capture output into a mode-0700 temporary directory and exposes a bounded stream to the controller; for restore, the controller streams verified registry content to kubelet, which stages it in the same restricted form and invokes CRI. The controller owns store credentials and registry access; end users never receive node permissions or registry credentials. Apply the configured archive-size limit in both directions and remove temporary content on success, error, or cancellation.

**Rationale**: The kubelet checkpoint path writes only to node-local storage, while the control-plane controller cannot safely read that filesystem. A stream avoids granting a control-plane component direct node filesystem access and keeps registry secret interpretation in one component. Migration stop/deletion is issued only after the registry push and digest are committed.

**Alternatives considered**: A cluster-wide privileged DaemonSet was rejected because it adds another node agent and still needs a secure way to obtain namespace-scoped Secrets. Direct node filesystem mounts and direct CRI access were rejected as unsafe ownership boundaries. Controller-side buffering of full archives was rejected; transfers must stream with a configured size cap.

### 4. Store archives as OCI artifacts using ORAS Go

**Decision**: Package the runtime-defined checkpoint directory as a tar payload layer in an OCI artifact, preserving POSIX file metadata required by the selected runtime. On restore, reject absolute or parent-traversal paths and unpack into a private temporary directory before CRI restore. Store the artifact by immutable manifest digest and record the payload tar's SHA-256 separately for download verification. Use ORAS Go v3 behind an internal `pkg/checkpoint/store` interface for registry push, pull, resolve, and deletion; add/pin/vendor the dependency with `hack/pin-dependency.sh` and `hack/update-vendor.sh`. Use HTTPS by default, optional configured trust roots, repository-scoped credentials, and bounded response capture. The metadata descriptor is not authoritative for runtime restore; CRI/runtime compatibility remains authoritative.

**Rationale**: OCI Distribution registries already provide content-addressed blobs/manifests and are the requested store type. ORAS provides an OCI artifact client with push/pull support rather than requiring custom registry protocol and auth handling. Its project documents OCI artifact and registry operations at [oras-project/oras-go](https://github.com/oras-project/oras-go); v3 is the current stable module line. Kubernetes Go 1.27 is compatible with current Go module policy. The payload digest is distinct from the OCI manifest digest so the Kubernetes download endpoint can verify the exact bytes it returns.

**Alternatives considered**: A custom OCI Distribution client was rejected because it would duplicate registry authentication, transfer, and manifest handling. Using container image pull internals was rejected because they are not a general artifact-push API. Storing archive bytes in Kubernetes objects was rejected due to API object size limits and lifecycle coupling.

### 5. Treat the three API objects as immutable requests plus status

**Decision**: `ContainerCheckpoint.spec.source` is a tagged union: one live Pod/container source or one imported artifact reference. Purpose, source, and store selection are immutable after creation. Status carries phase, conditions, node/time, summary, artifact digest/reference, size, and sanitized failures. `CheckpointStore` is namespace-scoped and can reference only a Secret in its own namespace. `ClusterCheckpointStore` is a singleton named `default`; it references an operator-managed Secret in `kube-system`. A missing checkpoint store selection resolves to that singleton.

**Rationale**: The resource model represents both capture and import without overloading source fields. Namespace-bound Secret references preserve team credential ownership; the cluster default has one explicit operator-managed location. Kubernetes status and conditions are the inspectable progress surface.

**Alternatives considered**: A single global store object for both teams and operators was rejected because it would weaken namespace credential boundaries. Mutable source/store/purpose fields were rejected because they would make audit identity and archive ownership unstable.

### 6. Enforce source policy, cross-namespace restore, and retention in API/control plane

**Decision**: Check `checkpoint.k8s.io/policy: Never` at request admission and again immediately before node capture. A Pod container references a completed checkpoint by name and optional namespace; namespace omission means the Pod namespace. A built-in admission plugin resolves cross-namespace references and permits restore based on Pod creation authorization, without granting the creator a separate checkpoint `get` permission. Use a finalizer for registry artifact cleanup, reject ordinary delete before forensic retention expires, and use a TTL workqueue for non-forensic expiry. Forensic checkpoints default to capture time plus 90 days; other checkpoints default to completion time plus seven days. Only retention/lifetime fields can be updated.

**Rationale**: Rechecking opt-out closes the race between request creation and node work. Admission is needed to validate status and compatibility before kubelet restore while respecting FR-024. Finalizers make API deletion and external artifact deletion recoverable across controller restarts.

**Alternatives considered**: Client-side-only validation was rejected because it can be bypassed. An archive deletion best-effort without a finalizer was rejected because it can leave registry artifacts orphaned. Requiring checkpoint `get` permission during Pod creation was rejected because the specification says Pod creation is sufficient restore authority.

### 7. Make Job checkpointing explicit and keep migration ordering durable

**Decision**: Add an explicit Job-template opt-in annotation, `checkpoint.k8s.io/preemption: Enabled`, consumed by Job controller integration only. On an eligible preemption, create a migration checkpoint; inject its reference into the replacement Pod and allow source Pod termination only once the artifact upload is complete and verified. Never capture a Pod with policy `Never` even when the Job opted in. Non-Job migration uses the same explicit migration request and completion-before-stop ordering.

**Rationale**: Existing Job behavior must not change implicitly. The annotation avoids a broad Job API field addition for an alpha opt-in. Durability before stop avoids losing the only running process state.

**Alternatives considered**: Opting every Job in by default was rejected by FR-021. Stopping the source before the registry commit was rejected because upload failures would lose the workload state.

### 8. Use Kubernetes-native archive and status authorization

**Decision**: Expose `get` on `containercheckpoints/{name}/archive` as a streaming API-server subresource; the storage implementation resolves the artifact, streams it with its recorded digest metadata, and does not return credentials. `kubectl checkpoint download` writes a temporary file, verifies the recorded digest, then atomically renames it to the destination. Define viewer/editor/namespace-admin roles and a cluster-scoped responder role matching FR-023. Only controller service accounts receive node-operation and store-secret read rights.

**Rationale**: A Kubernetes subresource gives archive downloads normal API authentication, audit, and RBAC behavior. Streaming avoids loading large archives into API-server memory. Atomic rename avoids leaving an apparently complete corrupt file after a failed download.

**Alternatives considered**: Direct registry access from kubectl was rejected because it would require distributing store credentials. A long-lived signed registry URL in status was rejected because it leaks access outside Kubernetes RBAC and is hard to revoke.

## Assumptions Resolved

- The new user-facing gate is named `CheckpointRestore`; it requires both the new gate and the existing `ContainerCheckpoint` node capability.
- The API group is `checkpoint.k8s.io/v1alpha1`; a native in-tree group is chosen over CRDs.
- The default cluster store is the cluster-scoped object named `default` and is configured by the operator.
- Team stores may reference only same-namespace Secrets. The default store Secret is in `kube-system`.
- Restore references use a checkpoint name plus optional source namespace; absent namespace means the destination Pod namespace.
- The maximum archive size is optional operator configuration, enforced when configured; no workload-independent hard-coded value is selected because runtime memory and archive size vary substantially.
- Error response excerpts are capped at 1 KiB, and credentials, archive bytes, and registry auth headers are never emitted to status/events/logs.
- The PRD's absolute `Never` policy wins over the contradictory migration exception described in its source material, as recorded in the specification assumptions.
