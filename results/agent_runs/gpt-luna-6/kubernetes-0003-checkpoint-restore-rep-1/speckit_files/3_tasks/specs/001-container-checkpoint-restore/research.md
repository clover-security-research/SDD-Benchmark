# Research: Container Checkpoint & Restore API

## Decisions

### Kubernetes API and feature-gate shape

**Decision**: Add native built-in resources in `checkpoint.k8s.io/v1alpha1`: namespaced `ContainerCheckpoint` and `CheckpointStore`, plus cluster-scoped `ClusterCheckpointStore`. Add a new alpha, off-by-default `ContainerCheckpointRestore` feature gate with an explicit dependency on the existing `ContainerCheckpoint` gate.

**Rationale**: This repository has no checkpoint API resources today. Built-in APIs fit the requested feature gate, admission, status, audit, RBAC, and generated client behavior. Existing Kubernetes API patterns separate versioned API types in `staging/src/k8s.io/api`, internal types in `pkg/apis`, and REST storage/strategies in `pkg/registry`. The existing `ContainerCheckpoint` gate controls the kubelet's node-local endpoint; this checkout defines it as beta and enabled by default, so reusing it would violate the new API's off-by-default requirement.

**Alternatives considered**: CRDs would require separate installation and would make core Pod restore validation and feature-gate integration harder. Reusing the existing gate would make the new API available whenever the node endpoint is enabled. The latter is rejected; the old endpoint remains unchanged.

**Repository evidence**: `pkg/features/kube_features.go`; API examples in `pkg/registry/resource/resourceclaim/storage/` and `pkg/registry/node/runtimeclass/storage/`; API type ownership in `staging/src/k8s.io/api/`.

### Runtime capture and restore

**Decision**: Integrate through CRI v1 `CheckpointPod` and `RestorePod`, selecting the named container for capture and restoring the archive through kubelet's sandbox/container lifecycle. The kubelet stages archives in a private directory, sets RPC deadlines, maps returned runtime IDs to Pod state, and reports runtime errors as visible container status/events. Do not add an alternate direct CRIU integration.

**Rationale**: `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` already defines the Pod-level RPCs and explicit failure cleanup/deadline contracts; the CRI client and test fakes have wrappers. The kubelet exposes only `CheckpointContainer` today and has no restore callsite, so controller/API work alone is insufficient. Runtime support varies, and CRI is the repository's boundary for it.

**Alternatives considered**: Use the older `CheckpointContainer` RPC for capture only. It produces a local archive but there is no matching container restore RPC in this checkout. Direct runtime-specific/CRIU calls would bypass CRI portability and lifecycle handling.

**Compatibility decision**: The current `RestorePod` contract treats image, command, args, working directory, environment, and process credentials as expected captured process state that must match. A running restored process necessarily retains its captured address space and environment. Therefore FR-014's request for the destination's environment to replace the captured process environment cannot be guaranteed by the current CRI contract. The design preserves captured process state and requires process-defining fields to be compatible; destination settings can supply only restore-time mounts, volumes, resources, service identity and security constraints supported by the runtime. There is no cold-start fallback. This is a stated spec limitation, not an implicit behavior.

**Repository evidence**: CRI message comments in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`; kubelet container creation in `pkg/kubelet/kuberuntime/kuberuntime_container.go`; existing node-local endpoint in `pkg/kubelet/server/server.go` and delegation in `pkg/kubelet/kubelet.go`.

### Registry archive and credentials

**Decision**: Store opaque CRI checkpoint payloads as digest-pinned OCI artifacts. Add an isolated archive transfer package and a streaming archive subresource. Privileged control-plane code resolves same-namespace store Secrets or operator-managed cluster-store credentials; kubelets and namespace users do not receive registry credentials. Stream to/from restricted node-local staging, enforce the configured size bound, verify digests before readiness and before completed downloads, and cap/sanitize probe response excerpts.

**Rationale**: The repository can parse image references and has OCI image-spec/digest types, but it has no OCI Distribution/ORAS push/pull client; normal image transfers are delegated to CRI. Existing credential-provider code provides a precedent for Docker config Secret parsing. The spec requires registry-managed artifacts and Kubernetes-interface downloads, while kubelet's current CRI archive interface is a local path. A streaming API subresource connects these boundaries without storing large bytes in etcd or putting Secret data in Pods/status.

**Alternatives considered**: Direct registry access from kubelets would require delivering store credentials to nodes and expanding node authorization. A controller that expects node-local files cannot read them without another node data channel. Storing bytes in etcd is incompatible with the archive size. A raw non-OCI object protocol would reduce dependencies but would not meet the registry interoperability intent.

**Repository evidence**: `pkg/kubelet/images/image_manager.go`; `pkg/credentialprovider/secrets/secrets.go`; existing `github.com/opencontainers/image-spec` and `github.com/opencontainers/go-digest` in `go.mod`/`vendor/modules.txt`; absence of OCI Distribution client dependencies in `go.mod` and `vendor/modules.txt`. Dependency changes must use `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

### Asynchronous lifecycle, retention, and deletion

**Decision**: Reconcile checkpoint capture/import and store readiness asynchronously. Track lifecycle in the checkpoint status; serialize active captures by source Pod UID and container name; use a finalizer for archive deletion; default diagnostic/migration lifetime to seven days and forensic retention to 90 days. Keep forensic deletion blocked until retention expires. Recheck policy and source state at the node before runtime capture, and stop migration source only after verified upload.

**Rationale**: Runtime calls and archive transfers can outlast an API request. Reconciliation permits progress/failure reporting and retry without holding an API server request open. Kubernetes object finalizers are the established cleanup mechanism for external resources. The `Never` policy must be enforced close to the runtime boundary as well as admission/controller time to cover races and privileged requesters.

**Alternatives considered**: Synchronous API create handling would keep request latency coupled to archive size/runtime duration and cannot report progress. Relying only on a controller policy check leaves a race before node execution. Deleting an object without a finalizer risks orphaning registry artifacts.

**Repository/source evidence**: Kubernetes resource status/subresource and controller reconciliation patterns; [Kubernetes finalizers documentation](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/).

### Pod restore reference and authorization

**Decision**: Put an optional `restoreFrom` reference on the container spec so Pod templates carry it. The reference is immutable for a created Pod, resolves to a completed checkpoint before restore, and can name a namespace explicitly. Follow the feature spec's authorization decision: permission to create the destination Pod is the restore authorization; cross-namespace checkpoint reads are not independently checked at Pod creation. Add explicit RBAC bootstrap roles for checkpoint viewing/editing, namespace store administration, responder operations, and cluster store administration.

**Rationale**: A container-level field matches the independent named-container restore journey and workload-template use. Kubelet needs a stable immutable reference to stage content. The source spec explicitly assigns restore authorization to Pod creation and limits viewer/editor/responder access.

**Alternatives considered**: A Pod annotation is not schema-validated and gives weaker discovery/OpenAPI behavior. An init container or sidecar cannot safely recreate the captured sandbox/process state. Requiring a checkpoint `get` permission at Pod create would contradict the specified authorization rule.

**Repository evidence**: Core Pod API types in `staging/src/k8s.io/api/core/v1/types.go`; bootstrap policy in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`.

### CLI and user-visible diagnostics

**Decision**: Add `kubectl checkpoint` commands for capture, import, status, archive download, and deletion, backed by typed Kubernetes clients and the archive subresource. Preserve Kubernetes status conditions and Events as the source of lifecycle diagnostics; redact credentials and sanitize bounded registry response excerpts.

**Rationale**: The feature requires an explicit supported user workflow and audited downloads. No `kubectl checkpoint` command exists in `staging/src/k8s.io/kubectl/pkg/cmd`; this is a new CLI surface, not a wrapper around the node-local kubelet endpoint.

**Alternatives considered**: Requiring users to call node endpoints exposes node-level access and does not fit the new namespace authorization model. Generic `kubectl create` can create objects but does not implement archive download or a purpose-oriented capture flow.

## Source links

- [Kubelet Checkpoint API reference](https://kubernetes.io/docs/reference/node/kubelet-checkpoint-api/): current node-local API and its security implications.
- [Feature gates reference](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/): gates are configured per component; the existing `ContainerCheckpoint` gate enables the kubelet checkpoint endpoint.
- [Kubernetes finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/): cleanup of external resources before object deletion.

All repository-specific findings above were checked against the current checkout. Online references are used for stable Kubernetes behavior context; implementation decisions follow this checkout's source contracts.
