# Contract: kubelet capture, upload, restore, and CRI usage

**Feature**: `001-checkpoint-restore-api` | **Research**: D4, D5, D8, D9 in [../research.md](../research.md)

## CRI calls used

| Call | Used for | Input | Required result |
|------|----------|-------|-----------------|
| `CheckpointPod` (existing, cri-api v1) | Capture (D4) | `pod_sandbox_id` of the source Pod, `output_path` (kubelet-owned empty dir), `container_ids` = `[target]` | Returns nil on success; dir contains checkpoint data. On error, runtime removed partial files (CRI contract). |
| `RestorePod` (existing, cri-api v1) | Restore (D9) | `checkpoint_path` (cache dir for digest), `config` (restoring Pod sandbox config with new UID and cgroup parent), `runtime_handler`, `container_configs` (one per container in the checkpoint, built from restoring Pod spec) | Returns sandbox and container IDs in `CREATED`. On error, runtime removed sandbox and containers. |
| `StartContainer` (existing) | After `RestorePod` | Each returned container ID | Process starts from the checkpoint. |
| `CheckpointContainer` (existing) | Not used for capture or restore (D4). Node endpoint keeps using it. | | Unchanged. |

Every CRI call sets a deadline. The default is the CRI default timeout for capture and 5 minutes for restore, both configurable by `--checkpoint-capture-timeout` and `--checkpoint-restore-timeout` (see [operations.md](./operations.md)).

## Capture flow (kubelet)

Preconditions: the `ContainerCheckpoint` is assigned to this node by the lifecycle controller (`status.nodeName` set and phase `Capturing`).

1. Re-read the Pod. If the Pod is gone or its container restarted since the checkpoint was accepted, set `Failed` with `PodGone` or `ContainerRestarted`. Do not block the Pod (edge case).
2. Re-check the opt-out annotation. If `checkpoint.k8s.io/policy: Never` is present, set `Failed` with reason `PolicyNever` and write nothing (FR-005, D8).
3. Create the staging dir `<kubelet-root>/checkpoints/staging/<checkpoint-uid>`, mode 0700 (AGENTS.md: owned by kubelet, restricted access, per CRI `output_path` contract).
4. Call `CheckpointPod`. On `Unimplemented`, set `Failed` with reason `RuntimeUnsupported` and a message naming the runtime version (not a silent fallback).
5. Measure the staged size. If it exceeds the configured maximum (default 64 GiB, FR-043), set `Failed` with `ArchiveTooLarge`, the size, and the limit, before upload (spec edge case).
6. Set phase `Uploading`. Re-check opt-out again. Push to the store (D5). If the store is a namespace store, read its credentials Secret through the NodeAuthorizer-scoped read (D5).
7. Record `archive.reference`, `digest`, `sizeBytes`, `mediaType`, and `summary` on status. Set phase `Completed`. For `Migration`, stop the container after the status update succeeds (FR-004). Never stop before the archive is stored.
8. Remove the staging dir. On any error, remove partial artifacts from the store if pushed, and set `Failed` with `UploadFailed` or `CaptureFailed`.

Deletion while capturing (edge case): the lifecycle controller sets `deletionTimestamp`. The kubelet cancels `CheckpointPod` (context), removes staging, and does not push. Nothing is referenced afterwards.

## Restore flow (kubelet)

Entry: `SyncPod` sees a Pod with at least one container whose `restoreFrom` is set and the gate on.

1. Resolve the referenced `ContainerCheckpoint` (namespace defaults to the Pod's). If not found or not `Completed`, keep the container in `ContainerCreating` with reason `CheckpointNotReady` and a message naming the checkpoint and its phase. Do not start cold (FR-029). Re-sync when the checkpoint changes (informer event).
2. If `status.archive.digest` is not in the node cache `<kubelet-root>/checkpoints/cache/<digest>`, fetch by digest. Verify the digest after the fetch. On mismatch, delete the partial file, set reason `RestoreFailed` with the expected and actual digests, and do not start cold (FR-033). Concurrent Pods on the node for the same digest share one fetch (singleflight) (edge case "Two identical restoring Pods").
3. Build `container_configs` from the restoring Pod spec for containers that name this checkpoint (FR-032: env, volumes, service account token come from the Pod spec).
4. Call `RestorePod`. On error, surface reason `RestoreFailed` with the runtime's message. The message must name both runtime versions when the cause is a version mismatch (edge case).
5. Emit `RestoreSettingsDiffer` on the Pod if the restoring container's security context differs from the archive (FR-031). Do not reject the Pod.
6. Call `StartContainer` for restored containers. Start other containers of the Pod through the normal path inside the restored sandbox (sidecars, see spike S1).
7. Emit `Restored` on the Pod on success.

Sidecars and multi-container Pods: the spec does not limit restore to single-container Pods. S1 decides how the runtime handles containers that are not in the checkpoint. If the runtime cannot add containers to a restored sandbox, alpha rejects such Pods at admission with a clear message. This is a documented restriction, not a silent behavior.

## Cache rules

- Key: digest. Directory mode 0700, owned by kubelet.
- Garbage collection in alpha: remove an entry unused for 24 hours and not referenced by any Pod on the node. There is no size-based eviction in alpha.
- A cache entry is trusted only after digest verification at write time (FR-034).

## Node secret access (D5, S3)

- A new NodeAuthorizer rule grants the node read access to a `CheckpointStore` credentials Secret only when a `ContainerCheckpoint` with `status.nodeName` equal to that node, or a Pod bound to that node that names the checkpoint, references that store.
- No other Secret access is added. The rule is reviewed under SC-009 (no node-level access added).

## Errors surfaced to users

| Situation | Pod or checkpoint reason | Message contract |
|-----------|--------------------------|------------------|
| Waiting for archive | `CheckpointNotReady` | `waiting for ContainerCheckpoint "ns/name" (phase: Capturing)` |
| Runtime lacks support | `RuntimeUnsupported` (checkpoint); `RestoreFailed` (Pod) | Names runtime and version |
| Version mismatch | `RestoreFailed` | `archive captured by containerd 2.0.4, node runs containerd 2.1.0` |
| Digest mismatch on fetch | `RestoreFailed` | `archive digest mismatch: expected sha256:..., got sha256:...` |
| Store unreachable on push | `UploadFailed` | `push to https://... failed: dial tcp: i/o timeout` |
