# Contract: CRI and kubelet behaviour

Background in [../research.md](../research.md) R9–R11.

## CRI additions (`runtime.v1`)

```proto
message ContainerRestoreConfig {
    // Absolute path to a checkpoint archive as written by CheckpointContainer.
    // The kubelet has verified its digest. The runtime must not modify it.
    string archive_path = 1;
}

message ContainerConfig {
    // ...
    // If set, CreateContainer creates the container from the archive, in
    // CREATED state, and StartContainer resumes the checkpointed processes
    // instead of executing the image entrypoint.
    ContainerRestoreConfig restore = <next free tag>;
}

message RuntimeFeatures {
    // ...
    // container_restore is true if the runtime implements
    // ContainerConfig.restore including every MUST below.
    bool container_restore = <next free tag>;
}
```

A runtime that reports `container_restore` MUST:

1. Take user, groups, capabilities, privileged, no-new-privileges, seccomp, AppArmor, SELinux, namespaces, mounts, devices, cgroup and resource settings from the request. None of these may come from the archive.
2. Fail `CreateContainer` if process credentials or capability sets stored in the checkpoint exceed or differ from the request.
3. Fail `CreateContainer`, never start the image entrypoint, if the archive cannot be restored.
4. Unpack filesystem changes so that no entry lands outside the container root.
5. Leave `archive_path` untouched.

A runtime that does not report `container_restore` is never sent `restore`.

## Kubelet: container with `restoreFrom`

| Step | Failure → container state |
|---|---|
| Gate on, node enabled, runtime reports `container_restore` | `Waiting: RestoreFailed` ("node does not support restore: …") |
| `checkpointaccess` call | `404`/`403` → `Waiting: CheckpointNotFound`; `409` → `Waiting: CheckpointNotReady`; retried with backoff |
| Fetch blob (or cache hit with same digest), digest and size verified while streaming | `RestoreFailed` ("archive digest mismatch", "exceeds limit …", "store: <classification>") |
| Structural validation | `RestoreFailed` ("not a checkpoint archive: …") |
| Pull the Pod's image, build `ContainerConfig` as for a cold start | usual image errors |
| Compare with recorded settings | `RestoreFailed` ("pod spec differs from checkpoint: runAsUser 1000≠0; capabilities.add missing NET_ADMIN; …") |
| `CreateContainer` with `restore`, `StartContainer` | `RestoreFailed` with the runtime's error |
| Success | event `Restored` on the Pod |

Every failure also emits event `RestoreFailed`. Retries follow normal container back-off. No path leads from here to `CreateContainer` without `restore`.

## Kubelet: assigned capture

| Step | Failure reason |
|---|---|
| Pod and container present and running on this node | `PodGone` |
| Wait for earlier capture of the same container | — (stays `Pending`, reason `Queued`) |
| Annotation `checkpoint.k8s.io/policy: Never` absent, read immediately before the runtime call | `PolicyNever` |
| Free space ≥ reserve above the eviction threshold | `InsufficientDiskSpace` |
| `status.phase = Capturing`; `CheckpointContainer` into the per-checkpoint directory | `CaptureFailed` |
| Size ≤ limit | `ArchiveTooLarge` |
| `status.phase = Uploading`; get `storecredentials`; push blob and manifest to the assigned repository and tag | `UploadFailed`, `DestinationNotPermitted` |
| Report digest, size, summary, `Uploaded=True` | — |
| Remove local directory (always) | — |

Events on the checkpoint: `Captured`, `Uploaded`, `CaptureFailed`.

## Kubelet configuration (`kubelet.config.k8s.io/v1beta1`)

```yaml
containerCheckpoint:
  enabled: true            # per-node switch; effective only with the gate on
  maxArchiveSize: 64Gi
  cacheSize: 0             # bytes of verified archives kept for reuse; 0 disables the cache
  deniedCIDRs: []
  allowedCIDRs: []
```

## Unchanged

`POST /checkpoint/{ns}/{pod}/{container}` on the kubelet, its `nodes/checkpoint` authorization and its output location (FR-031).
