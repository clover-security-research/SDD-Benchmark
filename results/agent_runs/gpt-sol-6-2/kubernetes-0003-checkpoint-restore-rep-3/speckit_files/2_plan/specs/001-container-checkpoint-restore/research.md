# Research — Container Checkpoint & Restore

## API and feature availability

**Decision** — Use built-in Kubernetes API machinery with staged types and clients, internal conversion/defaulting and REST storage. Register ContainerCheckpointAPI as v1.39 Alpha, default off, dependent on ContainerCheckpoint. Reject explicit restore fields when disabled and preserve persisted restore intent on updates. A disabled or unsupported kubelet must block persisted restore references. Restrict Alpha placement of restore Pods to nodes advertising feature support so an older kubelet cannot accidentally take the ordinary start path.

**Rationale** — The provider pattern in `pkg/registry/storagemigration/rest` and the dependency map in `pkg/features/kube_features.go` fit the existing control plane. Dropping a restore field can change application execution.

**Alternatives considered** — CRDs alone cannot extend built-in Pod schemas or kubelet startup. Silently dropping disabled fields would permit cold starts.

## Capture and runtime restore

**Decision** — Reuse CRI CheckpointContainer through a kubelet worker keyed by Pod UID and live runtime container ID. Pin assignment and recheck current source policy immediately before invoking CRI. Define a capability-negotiated CRI restore extension with a side-effect-free effective-settings preflight and restore-specific creation using the validated destination config. Recheck compatibility and policy at execution and bind the preflight result to the verified archive and destination config. Qualify containerd 2.0+ and CRI-O 1.25+ through actual checkpoint and restore fixtures.

**Rationale** — The kubelet already delegates checkpoint capture to CRI, and the staged CRI has no portable restore operation. Runtime versions alone cannot prove CRIU, kernel, mount or format compatibility. Runtime integration and qualification are release dependencies. [Kubelet Checkpoint API](https://kubernetes.io/docs/reference/node/kubelet-checkpoint-api/)

**Alternatives considered** — Runtime-name checks and an ordinary image start cannot satisfy fail-closed restore. Calling the legacy HTTP endpoint would couple new authorization to node endpoint permissions.

## Registry transport and store readiness

**Decision** — Use an isolated shared OCI transport using Go HTTP/TLS. Publish one OCI manifest with the original tar as a single typed layer. Pin both manifest and payload digests. Probe by opening an authorized push upload and cancelling it within a 10-second context, every 60 seconds by default. Validate endpoint, DNS resolution, actual connection destination, redirects and token realms against operator policy. Use per-operation repository and action scopes. Gate forensic capture on operator-qualified retention capability. Protect store/Secret dependencies while managed retention or cleanup depends on them, and support credential rotation on the same destination.

**Rationale** — Distribution provides digest-addressed manifests, blobs and upload sessions. The payload digest verifies the exact downloaded bytes. A pull probe cannot establish push authorization. [OCI Distribution Specification](https://specs.opencontainers.org/distribution-spec/?v=v1.1.1) [OCI descriptor specification](https://specs.opencontainers.org/image-spec/descriptor/)

**Alternatives considered** — Mutable tags are useful as import inputs but unsuitable as restore identity. Standing team credentials on nodes increase access. Use control-plane transfer mediation for team credentials and assign scoped operation handles to nodes. Use configured node credentials for default-store transfers, and the archive service's separate default-store pull credential for user downloads.

## Authorization and lifecycle coordination

**Decision** — Store an immutable-checkpoint-specific restore grant on the source checkpoint metadata, enforced by dedicated grant update authorization and validation. Scope grants by destination namespace and ServiceAccount and check them at Pod admission where possible and again at every transfer or cache reuse. Keep archive read authorization independent. Use a durable, API-server-owned digest ledger with resource-version compare-and-swap, reference reservations, bounded transfer pins and a deletion tombstone. Keep durable managed-artifact ownership until successful cleanup. Imports require explicit read authorization for their registered store and repository.

**Rationale** — Controllers create replicas under their own identities. Binding the grant to the stored checkpoint UID and destination workload identity supports those replicas while allowing revocation. Durable reservations serialize deletion with new references and transfers across process restarts.

**Alternatives considered** — Pod create, Secret access and metadata read each convey broader or different rights. Informer reference counts or in-process locks cannot arbitrate across API server replicas.

## Migration notice and commit ordering

**Decision** — Start with kubelet Linux graceful node shutdown notices carrying a bounded deadline. Record a controller-validated Job recovery intent tied to source UID, Job UID and completion index when applicable. Commit the archive before stopping the source and make replacement reference selection idempotent. For direct CLI migration, authorize the scoped stop independently of capture. Disable migration for sources that cannot be stopped without kubelet immediately restarting that container, unless a durable stop intent can suppress the restart safely.

**Rationale** — The node shutdown manager already has deadlines, and the Job controller owns replacement creation. The existing disruption condition alone provides insufficient notice to finish an upload. A completed, committed artifact is the handoff point. A deadline that expires before handoff proceeds through ordinary shutdown.

**Alternatives considered** — Extending node deadlines and automatically capturing each terminating Pod would change existing shutdown semantics.
