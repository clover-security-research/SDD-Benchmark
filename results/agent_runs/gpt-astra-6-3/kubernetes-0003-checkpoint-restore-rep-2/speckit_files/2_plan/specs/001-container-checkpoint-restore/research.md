# Phase 0 research

Decisions for this checkout resolve the design choices in [the specification](spec.md). Proposed interfaces below require implementation.

## Runtime boundary

**Decision** Extend CRI v1 with an explicit restore operation. Require a compatible runtime adapter and test both archive families independently.

**Rationale** `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` has CheckpointContainer with an empty response. Capture needs a runtime inspection result for summary and settings. Kubernetes cannot reconstruct process state or reliably rewrite process memory. Destination environment means runtime-provided environment at resume. Programs may retain prior values in memory. Validate observable environment replacement with the runtime partner before rollout.

**Alternatives considered** An optional CreateContainer field can be ignored by old servers and run the entrypoint. An image reference alone cannot guarantee restore semantics. Producer version alone does not imply restore support.

## Work placement and preemption

**Decision** Dispatch captures to the bound kubelet by named request from the controller over authenticated kubelet transport. Use a trusted operator's early notice on the source Pod and also observe scheduler disruption conditions.

**Rationale** The existing kubelet checkpoint handler resolves names and serves an independent permission. New work needs pinned IDs and narrower authorization. Scheduler PreemptionByScheduler can coincide with deletion. Only advance notification can provide the drill window.

**Alternatives considered** Cluster-wide node watches exceed node scope. A termination hook competes with shutdown and cannot coordinate replacement.

## Registry and ownership

**Decision** Use Go net/http with the vendored OCI image-spec descriptors and distribution/reference parsing. Stream a single unchanged layer. Serialize artifact claims and cleanup through a controller-owned persistent index.

**Rationale** Manifest and layer digests identify different bytes. Imports can alias uploads across stores. A durable deletion fence closes the gap between checking the last reference and deleting the manifest.

**Alternatives considered** Tags can move. Counting informer entries alone races registration. Storing tar data in etcd makes control-plane storage proportional to process memory.

## Access and retention

**Decision** Use native REST strategies, status subresources and protected finalizers. Route team transfers through a credential-holding control-plane service. Require the cluster default to have the singleton name default.

**Rationale** A unique storage key handles concurrent default creates. The node authorizer graph supports relationship checks. Transitive Secret reads would broaden access. A terminating object can remain readable while held.

**Alternatives considered** RBAC alone cannot enforce changed fields or expiry. A Pod owner reference would couple evidence to source deletion. Registry retention alone cannot preserve the Kubernetes record.

## Rollout

**Decision** Add a versioned Alpha gate with the existing ContainerCheckpoint dependency in pkg/features/kube_features.go. Require upgraded nodes before accepting restore workloads.

**Rationale** The existing gate defaults on since 1.30 Beta. Old kubelets can ignore unknown Pod fields.

**Alternatives considered** Reusing the Beta switch would enable new sensitive operations by default. A scheduler plugin would change ordinary placement.
