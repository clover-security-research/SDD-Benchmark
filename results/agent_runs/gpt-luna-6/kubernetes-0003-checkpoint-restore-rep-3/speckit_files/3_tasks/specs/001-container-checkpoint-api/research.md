# Research: Container Checkpoint API

## API resource type and registration

**Decision**: Add an in-tree alpha API group `checkpoint.k8s.io/v1alpha1` with built-in `ContainerCheckpoint` and `CheckpointStore` namespaced resources and a cluster-scoped `ClusterCheckpointStore`. Add a `restoreFrom` reference to the public core/v1 container type. Reuse the existing alpha `ContainerCheckpoint` feature gate, default-off, for apiserver exposure and component behavior.

**Rationale**: The feature must validate/store first-class resources, alter Pod behavior, integrate kubelet and workload-controller behavior, and install bootstrap RBAC. Kubernetes' staged APIs and internal API packages are the appropriate source-of-truth path. The repository already has `pkg/apis/storagemigration/install/install.go` as an API registration example. `pkg/features/kube_features.go` already defines `ContainerCheckpoint`, and `pkg/kubelet/server/server.go` gates the existing checkpoint endpoint with it.

**Alternatives considered**: CRDs would avoid in-tree API machinery but cannot add native Pod validation or directly provide the required kubelet and Job integration. Reusing only the existing kubelet checkpoint HTTP endpoint would preserve the local-only implementation and would not create API resources, registry lifecycle, or cross-namespace restore behavior.

## Capture and restore runtime boundary

**Decision**: Kubelet owns node-local staging and invokes CRI `CheckpointPod` with the selected container ID, then invokes `RestorePod` with the destination Pod sandbox and the checkpointed container's restore configuration. Other destination containers continue through the normal kubelet start path. Preserve the runtime-produced checkpoint directory as opaque bytes. Perform bounded streaming between node-local staging and the selected registry; the control plane coordinates requests and passes short-lived store access material over its authenticated internal node request. Do not put credentials in API status, logs, or persisted checkpoints.

**Rationale**: Existing CRI v1 has `CheckpointPod` and `RestorePod` methods in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`; the request supports selecting container IDs and the restore request supports the container configurations represented in the checkpoint. The bridge is in `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`, with kubelet paths in `pkg/kubelet/kubelet.go` and `pkg/kubelet/kuberuntime/`. The existing `Kubelet.CheckpointContainer` writes a local file and does not implement registry transfer, lifecycle status, or import. Runtime compatibility remains runtime-specific, so incompatibilities must become explicit restore status rather than a cold start.

**Alternatives considered**: The existing `CheckpointContainer` RPC is container-scoped but has no matching container restore RPC in CRI v1. A pod-wide capture would include unrelated containers and violate the feature's container archive model. Extending CRI with a new restore method would require a new runtime contract and broad runtime adoption; using the existing selected-container Pod checkpoint is the in-tree-compatible alpha path. A runtime-specific archive format or runtime vendor client would fragment support.

## Archive format and registry client

**Decision**: Store each checkpoint as an OCI artifact with a Kubernetes checkpoint media type, a manifest carrying source image/runtime summary, and an opaque archive payload. Use a digest-pinned registry reference in status and verify SHA-256 while uploading, downloading, and serving `kubectl checkpoint download`. Use ORAS Go v3 behind an internal registry interface, with exact dependency pinning and security review at implementation time.

**Rationale**: The spec requires use of configured registries, archive identity/digest/size, import, and deletion. ORAS Go is designed to push/pull arbitrary OCI artifacts; current upstream documentation lists v3 as stable. The repository is on Go 1.27, meeting the v3 minimum version of Go 1.26. Keep the file transfer streamed and cap response detail and archive size.

**Alternatives considered**: Reusing `github.com/distribution/reference` is insufficient because it parses names but does not transfer artifacts. A custom Distribution API client would add protocol, auth, redirect, and retry code. ORAS Go v2 is in maintenance according to current project documentation, so it is not the default for a new integration.

**Sources**: [ORAS Go client library documentation](https://oras.land/docs/client_libraries/go/) describes ORAS Go v3 as stable; [ORAS Go v3 release announcement](https://oras.land/blog/oras-go-v3.0.0/) states Go 1.26 or later is required. Repository evidence: `go.mod` (`go 1.27.0`), `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`, `staging/src/k8s.io/cri-client/pkg/remote_runtime.go`, `pkg/kubelet/kubelet.go`, `pkg/kubelet/kuberuntime/`, and `pkg/features/kube_features.go`.

## Reconciliation and lifecycle ownership

**Decision**: Add a kube-controller-manager controller using Kubernetes informer/workqueue patterns to process captures, imports, TTL expiry, archive deletion, and migration. Add a store-health reconciler that probes configured endpoints at least once per minute and writes bounded actionable conditions. The kubelet reports node operation results through the internal node request response; the controller owns durable API status transitions. Use `finalizers` for archive cleanup on object deletion and reject deletion of a forensic checkpoint before its retention date.

**Rationale**: API operations are asynchronous, durable, and retryable; existing Kubernetes control loops and status subresources provide the appropriate model. Node operations need to remain local to the node because CRI consumes local checkpoint paths. The controller owns authorization-sensitive Secret reads and registry probes; it sends only the necessary short-lived access data to kubelet over the authenticated internal channel. The spec's retry and diagnostic requirements are reflected as status conditions and controller retries.

**Alternatives considered**: A synchronous apiserver request cannot safely represent long-running capture/import or node unavailability. Kubelet-only reconciliation would duplicate cluster-wide TTL, store-health, and Job migration policy in every node and require unrestricted Secret reads by nodes. Running registry transfer through a control-plane process would proxy archives up to 64 GiB and add a large control-plane data path.

## Authorization and cross-namespace restore

**Decision**: Install separate built-in roles for checkpoint viewers, editors, namespace store admins, cluster store operators, and security responders. A Pod creator may set a valid `restoreFrom` reference to a checkpoint in another namespace as specified; kubelet resolves readiness and restore result without requiring the Pod creator to also read or download the checkpoint. Forensic creation and retention mutation remain responder-only. Enforce `checkpoint.k8s.io/policy: Never` before creating any archive, including migration.

**Rationale**: The spec explicitly defines these actor capabilities and says the restore reference needs no separate checkpoint permission. Kubernetes RBAC is resource/verb based and bootstrap roles belong in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. A hard opt-out is an early policy guard that must precede runtime and registry work.

**Alternatives considered**: Requiring `get` on every referenced checkpoint would conflict with the stated Pod-creation workflow. Allowing the node to directly fetch arbitrary Secrets would violate the store namespace credential boundary and widen node authorization.

## Constitution and clarifications

The project constitution is still an unfilled Spec Kit template, so it provides no project-specific gates. No clarification remains unresolved: the selected API group, scope, archive representation, dependency candidate, runtime handoff, and RBAC interpretation are fixed above for the alpha design. The spec assumes CRI-compatible runtimes and does not require support on Windows.
