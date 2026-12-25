# Phase 1 Data Model: Container Checkpoint & Restore API

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Group `checkpoint.k8s.io`, version `v1alpha1`, plus additions to `core/v1` and `batch/v1`. Field names are the JSON names. Wire-level detail is in [contracts/api.md](./contracts/api.md).

## ContainerCheckpoint (namespaced)

### spec

| Field | Type | Rules |
|---|---|---|
| `source.podContainer.podName` | string | Exactly one of `podContainer` / `import`. Pod is in the checkpoint's namespace (no namespace field). |
| `source.podContainer.containerName` | string | Regular, init or ephemeral container of that Pod. |
| `source.import.reference` | string | `host[:port]/repo@sha256:…`; digest required; requires `storeRef`; must lie inside the store's endpoint + repository (default store: `<repo>/<namespace>/…`). Purpose must be `Diagnostic`. |
| `storeRef.kind` | `CheckpointStore` \| `ClusterCheckpointStore` | Optional. Unset → the default `ClusterCheckpointStore`. |
| `storeRef.name` | string | `CheckpointStore`: same namespace. `ClusterCheckpointStore`: must be the default one. |
| `purpose` | `Diagnostic` \| `Migration` \| `Forensic` | Default `Diagnostic`. Creation needs `request` on `checkpointpurposes/<purpose>`. |
| `expiration.policy` | `AfterTTL` \| `Never` | Default `AfterTTL`. Forbidden when `purpose: Forensic`. Mutable. |
| `expiration.ttlSeconds` | int64 > 0 | Only with `AfterTTL`. Unset → controller default (7 d). Mutable. |
| `retainUntil` | time | Required for and only for `Forensic`; defaulted at admission to now + 90 d. Later: needs `extend`. Earlier or removed: needs `override`. |

Everything in `spec` other than `expiration` and `retainUntil` is immutable (FR-035). `Forensic`: store must be the default store (FR-031), no `import`, no `ownerReferences`.

### status

| Field | Written by | Notes |
|---|---|---|
| `phase` | controller, node | `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed` |
| `nodeName` | controller | Selectable field. Node-immutable. |
| `podUID` | controller | Pins the capture to one Pod incarnation. Node-immutable. |
| `archive.repository` | controller | Computed target repository. Node-immutable. |
| `archive.reference` | node / controller (import) | `<repository>@<manifest digest>` |
| `archive.digest` | node / controller (import) | Digest of the archive tar (layer). |
| `archive.sizeBytes` | node / controller (import) | ≤ maximum archive size. |
| `captureTime`, `completionTime` | node / controller | `completionTime` starts the TTL. |
| `summary.image`, `.runtime`, `.processCount` | node / controller (import) | Display only; ≤ 256 chars each; untrusted. |
| `conditions[]` | controller, node | Types `Captured`, `Uploaded`, `Ready`; failure reason and message live here. |

### State transitions

```text
                      (controller)                  (node)              (node)
 create ─► Pending ─────────────────► Pending+nodeName ─► Capturing ─► Uploading ─► Completed
              │   pod/container/store checks;                │             │
              │   waits while another capture                │             │
              │   of the same container is live              ▼             ▼
              └──────────────────────────────────────────► Failed ◄────────┘
 create (import) ─► Pending ─(controller inspects manifest)─► Completed | Failed
```

- `Completed` and `Failed` are terminal.
- `Migration`: after `Completed`, the node terminates the Pod (`Failed`, reason `Migrated`, `DisruptionTarget`).
- Failure reasons: `PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `StoreNotFound`, `StoreNotReady`, `NoDefaultStore`, `NodeNotSupported`, `PolicyNever`, `InsufficientDisk`, `ArchiveTooLarge`, `CaptureFailed`, `UploadFailed`, `EndpointNotAllowed`, `TenantStoreEgressNotConfigured`, `PodGone`, `NodeLost`, `DeadlineExceeded`, `ImportReferenceInvalid`, `ImportNotCheckpointArtifact`, `ImportNotFound`.

### Lifecycle

- Finalizer `checkpoint.k8s.io/archive-cleanup` on captured (not imported) checkpoints from assignment onward.
- Auto-deleted at `completionTime + ttl` unless `expiration.policy: Never` or `Forensic`. `Failed` checkpoints expire on the same clock from the time they failed.
- `DELETE` of a `Forensic` checkpoint before `retainUntil` is refused without `override`.
- Labels set by the migration responder: `batch.kubernetes.io/job-name`, `batch.kubernetes.io/job-completion-index`.

## CheckpointStore (namespaced) / ClusterCheckpointStore (cluster)

| Field | Type | Rules |
|---|---|---|
| `spec.endpoint` | string | `https://host[:port]`; no path, query, userinfo. A literal IP is allowed but still subject to egress policy. |
| `spec.repository` | string | OCI repository path prefix. |
| `spec.credentialsSecretRef.name` | string | `kubernetes.io/dockerconfigjson` Secret. `CheckpointStore`: same namespace. |
| `spec.credentialsSecretRef.namespace` | string | `ClusterCheckpointStore` only; required. |
| `spec.caBundle` | bytes (PEM) | Optional trust bundle. |
| `spec.default` | bool | `ClusterCheckpointStore` only. A second default is rejected at admission. |
| `status.conditions[Ready]` | condition | Reasons: `Ready`, `EndpointNotAllowed`, `Unreachable`, `TLSFailed`, `Timeout`, `AuthFailed`, `PushDenied`, `CredentialsInvalid`. Message per FR-016 / R5. |
| `status.lastProbeTime` | time | |

Tenant-store traffic (`CheckpointStore`) always goes through the egress policy; `ClusterCheckpointStore` traffic does not.

## CheckpointRestoreGrant (namespaced, in the source namespace)

| Field | Type | Rules |
|---|---|---|
| `spec.to[].namespace` | string | 1–16 entries; exact names; not the grant's own namespace. |
| `spec.checkpointNames[]` | string | 1–64 entries; exact names in the grant's namespace. They need not exist yet. |

No status. Deleting or editing a grant affects restores attempted afterwards.

## core/v1 additions

| Addition | Rules |
|---|---|
| `Container.restoreFrom{name, namespace}` | Optional. `namespace` defaults to the Pod's at use time (not persisted). Allowed on `containers` and `initContainers`; rejected on ephemeral containers and on mirror Pods. Immutable. Dropped on create when the gate is off. |
| Pod annotation `checkpoint.k8s.io/policy` | Only value: `Never`. |
| Container waiting reasons | `CheckpointNotReady`, `CheckpointNotPermitted`, `RestoreFailed` |
| Pod status reasons | `RestoreFailed` (restore failed, `restartPolicy` ≠ `Always`), `Migrated` |

## batch/v1 addition

| Addition | Rules |
|---|---|
| `JobSpec.checkpointOnEviction{containerName, storeRef}` | Optional, immutable. `containerName` must be a container in the template. Effective only with `ContainerCheckpointAPI` and `EvictionRequestAPI`. |

## Relationships

```text
ContainerCheckpoint ──podContainer──► Pod (same ns)                  [capture]
ContainerCheckpoint ──storeRef──────► CheckpointStore (same ns) | default ClusterCheckpointStore
CheckpointStore ─────credentials────► Secret (same ns)
ClusterCheckpointStore ─credentials─► Secret (operator ns)
Pod.container.restoreFrom ──────────► ContainerCheckpoint (same ns, or other ns + grant)
CheckpointRestoreGrant (ns A) ──────► {checkpoint names in A} × {namespaces}
Job.checkpointOnEviction ───────────► Migration ContainerCheckpoints (by label) ─► replacement Pod.restoreFrom
```

## Non-API state

| State | Location | Rules |
|---|---|---|
| Capture scratch file | `<kubelet root>/checkpoints/api/<UID>.tar` | `0600`; removed on every exit path and at kubelet start. |
| Restore cache | `<kubelet root>/checkpoints/cache/sha256/<digest>` | Digest verified on write; size-capped LRU; never a substitute for the permission check. |
| Registry artifact | see [contracts/store-and-artifact.md](./contracts/store-and-artifact.md) | One manifest + one layer per checkpoint. |
