# Data Model: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Research**: [research.md](./research.md)

Group `checkpoint.k8s.io/v1alpha1`. Field names are the proposed JSON names. Types are finalized in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` during implementation.

## ContainerCheckpoint (namespaced)

Belongs to the namespace of the Pod it captured, or of the Pod that holds the import target (User Story 7).

| Field | Type | Rules |
|---|---|---|
| `spec.source` | object | Exactly one of `pod` (`podName`, `containerName`) or `archive` (`reference`). Immutable after create (FR-038). |
| `spec.purpose` | enum | `Diagnostic` (default), `Migration`, `Forensic`. Immutable after create. |
| `spec.storeRef` | object | Optional `{kind: CheckpointStore\|ClusterCheckpointStore, name}`. A namespaced store must be in the checkpoint's namespace (FR-014). Omitted means the default cluster store (FR-007). Immutable. |
| `spec.timeToLiveSeconds` | int64 | Non-forensic only. Default 7 days. Mutable (FR-036). |
| `spec.retainUntil` | timestamp | `Forensic` only. Defaults to capture time plus 90 days (FR-033). May be extended by update, never shortened (FR-034). |
| `status.phase` | enum | `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`. |
| `status.reason` | string | Set on `Failed`. Values: `PodGone`, `ContainerExited`, `NodeUnavailable`, `ArchiveTooLarge`, `PolicyNever`, `StoreNotReady`, `ArchiveNotFound`, `InvalidArchive`, `RetentionHeld`. |
| `status.message` | string | Names the Pod, the container, the phase, or the store. Never contains credential values (FR-017). |
| `status.nodeName` | string | Node that performed the capture. Set when capture starts. |
| `status.captureTime` | timestamp | Set when capture starts. |
| `status.archive` | object | `reference` (store path plus digest), `digest` (`sha256:…`), `sizeBytes`. Set at `Completed` only (FR-008). |
| `status.runtimeSummary` | object | `image`, `runtime`, `runtimeVersion`, `processCount`. Filled on import and capture. |
| `status.conditions` | list | Standard condition type, including `Hold` for `Forensic` retention. |

**State transitions**

```text
Pending -> Capturing -> Uploading -> Completed
   |           |            |
   +-----------+------------+--> Failed (reason set)
Import: Pending -> Completed (no Capturing, no Uploading)
```

- Only one `Capturing` checkpoint per container at a time. Others stay `Pending` (FR-006).
- `Completed` is entered only after the archive digest is recorded (FR-008).
- `Failed` leaves no recorded archive. The node-local copy is removed when the upload attempt ends (FR-009).
- Any `Pending` or `Capturing` checkpoint whose node makes no progress for 10 minutes moves to `Failed` with `NodeUnavailable` (Edge Cases).

**Validation**

- `purpose: Forensic` requires `retainUntil`, or it defaults on create (FR-033).
- `purpose: Migration` on a Pod annotated `checkpoint.k8s.io/policy: Never` is rejected with `PolicyNever` (FR-005). The same check runs for every purpose.
- A checkpoint with `spec.source.pod` must name a Pod in its own namespace (FR-001).

**Deletion**

- Deleting a `Completed` checkpoint deletes its archive from the store. If the archive delete fails, the checkpoint stays with a reason (FR-037).
- A `Forensic` checkpoint under hold cannot finish deletion before `retainUntil` (FR-033, SC-008). The object carries a finalizer until then.

## CheckpointStore (namespaced)

| Field | Type | Rules |
|---|---|---|
| `spec.registry` | string | Base URL of the OCI registry, `https://` by default. |
| `spec.repository` | string | Repository path that holds archives. |
| `spec.credentialsSecretRef` | object | Name of a Secret in the store's namespace. Read only by the controller (FR-016). |
| `spec.caBundleSecretRef` | object | Optional. Secret key `ca.crt`. |
| `status.conditions[Ready]` | condition | `True` on a successful probe. `False` with reason `AuthFailed`, `Unreachable`, `TLSFailure`, or `NotWritable` (FR-020). |
| `status.lastProbeTime` | timestamp | Updated at least every 60 seconds (FR-018). |
| `status.message` | string | Names the URL that failed, the HTTP status when one was received, and up to the first 1 KiB of the response body (FR-021). Must not contain credentials. |

**Validation**: `credentialsSecretRef` must resolve in the store's namespace. Store changes that alter `spec.registry` or `spec.repository` trigger an immediate re-probe.

## ClusterCheckpointStore (cluster-scoped)

Same spec and status as `CheckpointStore`, with `spec.credentialsSecretRef` replaced by `spec.nodeCredentialProvider` (operator-supplied, FR-016).

| Field | Rules |
|---|---|
| `spec.default` | `bool`. At most one object may have `default: true`. Creating or marking a second one is rejected with a message naming the current default (FR-015, Edge Cases). |

**Visibility**: Tenants cannot read the default store's credential configuration. Only the kubelet credential provider reads it, and that path is not exposed through the API (FR-016).

## Pod restore reference (extension to core/v1 Pod)

Added to each `Container` in `PodSpec`, and therefore valid in Pod templates (FR-022):

| Field | Type | Rules |
|---|---|---|
| `restoreFrom.checkpointName` | string | Required when `restoreFrom` is set. |
| `restoreFrom.namespace` | string | Optional. Defaults to the Pod's namespace. Cross-namespace is allowed (FR-025). |

**Validation at Pod admission**

- `restoreFrom` is rejected while the feature gate is off (Edge Cases).
- Pod-scoped restore rule (research R2, **Confirm**): every regular container must have a `restoreFrom` entry that refers to a checkpoint from the same matching set. A mismatch fails validation.
- The image is still required (FR-023).
- The restoring container's environment, volumes, and ServiceAccount token come from the Pod spec (FR-028).

**Runtime status**

- Referenced checkpoint not `Completed`: container waits in `ContainerCreating` with reason `CheckpointNotReady` (FR-024).
- Referenced checkpoint not found: `ContainerCreating` with reason `CheckpointNotFound` (FR-024).
- Restore failure: container reason `RestoreFailed`. No cold start (FR-029).
- Settings differing from the archive: `RestoreSettingsDiffer` event on the Pod, and the archive's settings are applied (FR-027).

## Archive (stored object, not an API type)

| Field | Rules |
|---|---|
| `digest` | `sha256`. Recorded at `Completed`. Immutable (FR-035 for `Forensic`). |
| `sizeBytes` | Must not exceed the configured maximum (default 64 GiB). Exceeding it fails with `ArchiveTooLarge` (FR-010). |
| contents | Process state, root filesystem changes, runtime configuration, and container log. |

## Node-local cache (kubelet, not an API type)

- Key: archive digest. Value: local path and last-use time.
- The archive is fetched at most once per node per digest (FR-030).
- Eviction: removed when no restoring container on the node references the digest. Capture copies are removed when the upload attempt ends (FR-009).
- Access: a node reads only checkpoints assigned to it for capture, and checkpoints referenced by Pods scheduled to it for restore (FR-031).
