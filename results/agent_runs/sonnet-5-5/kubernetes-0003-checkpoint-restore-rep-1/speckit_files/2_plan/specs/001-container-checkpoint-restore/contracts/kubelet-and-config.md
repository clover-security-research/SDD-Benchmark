# Contract: component configuration, metrics, events

**Controller manager (flags/config)**: `--checkpoint-store-probe-interval` (60s), `--checkpoint-default-ttl` (168h), `--checkpoint-default-forensic-retention` (2160h), `--checkpoint-max-archive-size` (64Gi), `--checkpoint-probe-allowed-cidrs` (empty), `--checkpoint-cluster-store-namespace`.

**Kubelet config**: `checkpointRestoreEnabled` (default true when gate on), archive cache dir/size limits. `--feature-gates=ContainerCheckpointAPI=true` requires `ContainerCheckpoint=true`.

**API server**: group enabled by `--runtime-config=checkpoint.k8s.io/v1alpha1=true` plus the gate.

**Metrics** (ALPHA, no namespace/name labels): `checkpoint_capture_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_size_bytes`, `checkpoint_restore_total{result}`, `checkpoint_restore_duration_seconds`, `checkpoint_store_probe_total{result,reason}`.

**Events**: Checkpoint: `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`. Pod: `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`.
