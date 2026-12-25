# Data Model: Container Checkpoint & Restore API

**Feature**: `001-checkpoint-restore-api` | **Research**: [research.md](./research.md) | **Contract**: [contracts/api.md](./contracts/api.md)

Group and version: `checkpoint.k8s.io/v1alpha1` (D2). The `restoreFrom` field lives on core/v1 `Container` (D3).

## Entities

### ContainerCheckpoint (namespaced)

Belongs to the namespace of the Pod it captured, or to the Pod's namespace for an import (FR-001, FR-009).

**Spec** (immutable after create, except `retention`; see Validation rules):

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `source` | object, one of `podContainer` or `importRef` | yes | `podContainer`: `podName`, `containerName`. `importRef`: `reference` (OCI reference). |
| `purpose` | enum `Diagnostic` / `Migration` / `Forensic` | yes for capture | Import has no purpose. `Migration` stops the container after the archive is stored (FR-004). |
| `storeRef` | object `name`, `kind` (`CheckpointStore` / `ClusterCheckpointStore`) | no | Omitted means the cluster default store (FR-019). |
| `retention` | duration or timestamp | only for `Forensic` | Default 90 days after capture (FR-022). |

**Status**:

| Field | Type | Notes |
|-------|------|-------|
| `phase` | enum `Pending` / `Capturing` / `Uploading` / `Completed` / `Failed` / `Deleting` | State machine below. |
| `reason` | string | Set on `Failed`: `PolicyNever`, `PodGone`, `ContainerRestarted`, `NodeLost`, `PodNotRunning`, `ContainerNotFound`, `StoreNotAllowed`, `ArchiveTooLarge`, `ImportNotFound`, `ImportUnreadable`, `NotCheckpointArchive`, `RuntimeUnsupported`, `CaptureFailed`, `UploadFailed`. |
| `message` | string | Actionable, names the field, size, limit, or reference (AGENTS.md error rule). |
| `nodeName` | string | Node that captured. Empty for import. |
| `captureTime` | timestamp | |
| `archive` | object `reference` (`registry/repo@sha256:...`), `digest`, `sizeBytes`, `mediaType` | Set once the archive is stored; immutable afterwards (FR-026). |
| `summary` | object `image`, `runtimeVersion`, `processCount` | FR-008. |
| `automaticDeletionAt` | timestamp | Non-forensic TTL (FR-021). Only mutable field besides `retention` (FR-025). |
| `conditions` | list | `Ready`, `ArchiveDeleted`, and `RetentionHeld` (FR-024). |

**Validation rules**:
- `source` must name exactly one of `podContainer` or `importRef`.
- `purpose` is required for `podContainer`, and forbidden for `importRef`.
- `storeRef` must resolve to a store in the same namespace or to the default cluster store (FR-019). Otherwise `StoreNotAllowed`.
- `retention` is required to be `Forensic` only. Shortening is rejected once a value is recorded (FR-025).
- Spec is immutable except `automaticDeletionAt` and `retention` (FR-025).

**Admission-time rules** (not part of schema validation):
- `podContainer` must name a Pod in the same namespace (FR-001). The Pod must be `Running` and contain the container in its containers, init containers, or ephemeral containers (FR-002). Failure is immediate.
- Pod with `checkpoint.k8s.io/policy: Never` is refused with `PolicyNever` for every purpose and requester (FR-005).
- A second checkpoint for the same container is accepted and waits in `Pending` (FR-006). It is not refused.

### CheckpointStore (namespaced)

A namespace-scoped destination (FR-012).

| Field | Type | Notes |
|-------|------|-------|
| `spec.registry` | string | Host, optionally with port. Example: `registry.example.com:5000`. |
| `spec.repository` | string | Repository path within the registry. |
| `spec.credentialsSecretRef` | object `name` | Secret in the same namespace with `.dockerconfigjson` or basic-auth keys. |
| `spec.caBundle` | bytes, optional | Used for probes and transfers when set (FR-020). |
| `status.conditions[type=Ready]` | condition | `False` with reason `AuthFailed`, `Unreachable`, `TLSError`, `NotWritable`, or `Ready=True`. Message includes URL, HTTP status, and up to 1 KiB of response body (FR-017). |
| `status.lastProbeTime` | timestamp | |

**Validation**: `registry` and `repository` are required, and `repository` must be a valid OCI path. `credentialsSecretRef` must name a Secret in the same namespace.

**State**: `Ready` is probe-driven. A fixed Secret returns the store to `Ready=True` within one probe interval with no spec change (FR-018).

### ClusterCheckpointStore (cluster-scoped)

Same spec as `CheckpointStore`, plus:

| Field | Notes |
|-------|-------|
| `spec.default` | Boolean. Exactly one object may be `true` at any time (FR-013). Enforced by the registry strategy with an optimistic-concurrency check across objects (`ResourceVersion` compare on the current default). |
| `spec.credentialsSecretRef` | Secret in the operator's configured namespace, not in tenant namespaces (Assumptions "Default store"). |

### Restore reference (core/v1 `Container.restoreFrom`)

| Field | Type | Notes |
|-------|------|-------|
| `name` | string, required | Name of the `ContainerCheckpoint`. |
| `namespace` | string, optional | Defaults to the Pod's namespace. Cross-namespace allowed (FR-027). |

**Validation**: A restoring container must set `image` (FR-028). Field is dropped when the gate is off (D13). Cross-namespace references are not checked by admission (FR-030, D10).

### Archive (value object, not stored as an API object)

Stored as an OCI artifact in the target store. Identified by `digest`. Never altered after storing (FR-026). Contents are the runtime's checkpoint output: process state, filesystem changes, runtime config, and log, as defined by the runtime (Key Entities).

## State transitions

### ContainerCheckpoint (capture)

```text
           create (valid)
  (none) ─────────────────► Pending ──(no other capture for container)──► Capturing
                               ▲                                            │
                               │ (other capture for container finishes)     │ CRI CheckpointPod ok
                               │                                            ▼
                               │                                        Uploading
                               │                                            │ archive pushed, digest recorded
                               │                                            ▼
                               │                                        Completed
                               │
  any non-terminal ──► Failed (reason: PolicyNever | PodGone | ContainerRestarted | NodeLost | RuntimeUnsupported | CaptureFailed | UploadFailed | ArchiveTooLarge)
  create refused at admission ──► (no object) (PodNotRunning | ContainerNotFound | StoreNotAllowed | PolicyNever)
  Completed/Failed ──(delete)──► Deleting ──(archive deleted)──► (gone)
                                  └──(store unreachable)──► stays Deleting, retried, reason shown (edge case)
```

Rules:
- `Failed` with `PodGone`, `ContainerRestarted`, or `NodeLost` does not block the Pod (edge case). A retry is a new object (FR-024 and edge case "NodeLost").
- `Migration` purpose: `Completed` triggers the kubelet to stop the container, and the Pod is then evicted (FR-004).
- A deletion request during `Capturing` cancels the capture, deletes any partial upload, and completes (edge case).

### ContainerCheckpoint (import)

```text
  create (importRef) ──► Pending ──(lifecycle controller reads manifest)──► Completed (summary, digest, size filled)
                                                                       └──► Failed (ImportNotFound | ImportUnreadable | NotCheckpointArchive)
```

No node is involved. No capture happens (FR-009).

### Retention rule

- Forensic: `retention` set (default 90 days after capture). Deletion is refused by the registry strategy while `now < retention` (FR-022). After that, deletion proceeds normally (FR-023).
- Non-forensic: `automaticDeletionAt` = `captureTime + removal TTL` (default 7 days, FR-021). The lifecycle controller deletes the object when it passes.

### CheckpointStore Ready

```text
  create ──► Ready=Unknown (probing) ──► Ready=True
                                    └──► Ready=False (reason + message)
  Ready=False ──(probe succeeds after Secret fix)──► Ready=True  (within one probe interval)
```

## Relationships

- `ContainerCheckpoint.spec.storeRef` → `CheckpointStore` (same namespace) or `ClusterCheckpointStore` (default when omitted).
- `ContainerCheckpoint.status.nodeName` → Node (informational; used for `NodeLost`).
- `Pod.spec.containers[].restoreFrom` → `ContainerCheckpoint` (by name, optional namespace).
- `CheckpointStore.spec.credentialsSecretRef` → Secret (same namespace). Read by the API server (download), by the lifecycle controller and probe controller (registry calls), and by the kubelet for transfers (D5).
- `ContainerCheckpoint.status.archive.digest` → node cache entry `<kubelet-root>/checkpoints/cache/<digest>`.

## Indexes and scale

- Index `ContainerCheckpoint` by `(namespace, source.podName, source.containerName)` for the per-container serialization check (FR-006).
- Index by `status.nodeName` for node-lost handling.
- Scale: the spec sets no numeric bound. Assumed for planning: up to 10,000 `ContainerCheckpoint` objects per cluster and 500 stores. Confirm with sig-scalability before beta.
