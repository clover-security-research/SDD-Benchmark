# Contract: Command line, configuration, metrics and events

## `kubectl checkpoint`

```text
kubectl checkpoint (POD | pod/POD) -c CONTAINER [-n NS] [--name NAME] [--store STORE]
                   [--migrate | --forensic [--retain DURATION]]
                   [--allow-namespace NS]... [--wait=true] [--timeout DURATION]
kubectl checkpoint download NAME [-n NS] [-o FILE]
```

- `-c` is required. Finding a default would need `get pods`, which responders do not have.
- `--retain` accepts Go durations and whole days (`400d`), requires `--forensic`, and sets `retentionSeconds`.
- `--migrate` and `--forensic` exclude each other.
- With `--wait`, the command prints phase changes and exits non-zero on `Failed`, with reason and message.
- For a Pod named `download`, use `pod/download`.

**Download**: writes to a new file with mode 0600 in the target directory (exclusive create), hashes while writing, and renames it only when size and digest match. On mismatch, error or interrupt the temporary file is removed and the exit code is non-zero. An existing target is not overwritten. A warning states that the file contains the container's memory, including secrets.

## Configuration

| Component | Setting | Default |
|---|---|---|
| kube-apiserver | `--checkpoint-store-allowed-cidrs` | none |
| | `--checkpoint-store-denied-cidrs` | none |
| | `--checkpoint-default-ttl` | `168h` |
| | `--checkpoint-default-forensic-retention` | `2160h` |
| | `--checkpoint-max-downloads`, `--checkpoint-max-downloads-per-user` | `10`, `2` |
| kube-controller-manager | `--checkpoint-max-archive-size` | `64Gi` |
| | `--checkpoint-capture-deadline` | `30m` |
| | `--checkpoint-store-probe-interval` | `60s` |
| | `--concurrent-checkpoint-syncs`, `--concurrent-checkpoint-store-probes` | `5`, `50` |
| kubelet config, `containerCheckpoint` | `capture`: `Auto`, `Enabled`, `Disabled` | `Auto` (as reported by the runtime) |
| | `restore`: `Auto`, `Disabled` | `Auto` |
| | `maxConcurrentCaptures` | `2` |
| | `cacheMaxSize` | `20Gi`; `0` disables caching between restores |

Flags on kube-controller-manager also exist in its component configuration.

**Feature gate**: `ContainerCheckpointAPI`, alpha, off by default, introduced in 1.39. Depends on `ContainerCheckpoint` and `NodeDeclaredFeatures`.

## Metrics

Alpha stability. No label carries a tenant-supplied value.

| Metric | Type | Labels |
|---|---|---|
| `container_checkpoint_total` | counter | `purpose`, `result`, `reason` |
| `container_checkpoint_phase_duration_seconds` | histogram | `phase` |
| `container_checkpoint_archive_size_bytes` | histogram | |
| `container_checkpoint_archive_deletions_total` | counter | `result` (`deleted`, `retained`, `orphaned`) |
| `container_checkpoint_downloads_total`, `_downloads_in_flight` | counter, gauge | `code` / none |
| `checkpoint_store_probe_total`, `_probe_duration_seconds` | counter, histogram | `kind`, `reason` / `kind` |
| `checkpoint_destination_reviews_total` | counter | `allowed` |
| `kubelet_container_restore_total` | counter | `result`, `reason` |
| `kubelet_container_restore_duration_seconds` | histogram | `cache` (`hit`, `miss`) |
| `kubelet_checkpoint_cache_bytes` | gauge | |

## Events

| Object | Reasons |
|---|---|
| ContainerCheckpoint | `Capturing`, `Completed`, `Failed`, `ArchiveOrphaned`, `HoldReleased` |
| Pod | `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`, `RestoredEnvironmentDiffers` (variable names only), `CheckpointNotReady`, `CheckpointUnavailable`, `Migrated` |
| Job | `PreemptionCheckpointCreated`, `PreemptionCheckpointFailed` |
| Stores | `StoreReady`, `StoreNotReady` (on change only) |
