# Phase 0 research

## API and distribution

**Decision** — Follow the batch RESTStorageProvider pattern in pkg/controlplane/instance.go and staged typed clients. Explicitly reject disabled restore fields in shared core validation before any field pruning. Use a reserved cluster store name `default` as the sole default designation.

**Rationale** — Built-in storage supports status strategies and streaming. Object name uniqueness serializes racing default creates. Existing ContainerCheckpoint is beta since 1.30 in pkg/features/kube_features.go.

**Alternatives considered** — A CRD alone cannot add Container fields. A list-before-create default check races.

## Runtime and compatibility

**Decision** — Reuse CheckpointContainer from pkg/kubelet/kuberuntime/kuberuntime_manager.go and getCheckpointsDir from pkg/kubelet/kubelet_getters.go. Extend staging CRI v1 with atomic RestoreContainer. Require compatible external runtime implementations for live trials.

**Rationale** — The current proto only exposes capture. A runtime must reconcile process state with the new sandbox, file bindings and environment. Import format support alone proves no restore capability.

**Alternatives considered** — Passing an archive as an image risks ordinary startup. Repacking tar files changes evidence.

## Storage and trust

**Decision** — Use Go net/http, crypto/tls and streaming SHA-256 with OCI distribution manifests. Mediate team access through a controller transfer service authenticated with node identity and live assignment checks. Use operator-configured node credentials directly for cluster stores. Track repository references in private API storage.

**Rationale** — Node access to arbitrary source Secrets would exceed the required permissions. Registry tags can move and several records can share a manifest.

**Alternatives considered** — Buffering up to 64 GiB in the API server and deleting by mutable tag both violate operational requirements. Independent finalizers alone cannot serialize import against deletion.

## Job timing

**Decision** — Use an operator notice on the victim Pod before eviction and also recognize scheduler DisruptionTarget with PreemptionByScheduler during remaining grace. Coordinate with the Job controller's manageJob replacement path.

**Rationale** — pkg/scheduler/framework/preemption/executor.go marks victims immediately before deletion. The two-minute trial must provide early notice. Preserve ordinary forced termination deadlines.

**Alternatives considered** — Waiting for a terminal Pod loses the process. Treating podFailurePolicy as consent changes existing Jobs.
