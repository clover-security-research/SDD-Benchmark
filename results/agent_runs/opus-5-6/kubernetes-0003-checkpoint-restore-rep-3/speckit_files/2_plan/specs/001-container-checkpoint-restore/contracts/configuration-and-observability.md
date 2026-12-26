# Contract: Configuration, metrics, Events

## Feature gate

`ContainerCheckpointAPI`: Alpha in 1.39, default off, depends on `ContainerCheckpoint`. Used by kube-apiserver, kube-controller-manager and kubelet.

| Skew | Result |
|---|---|
| API server on, kubelet off or older | Captures fail with `NodeNotSupported`; restoring Pods are not placed there |
| API server off after use | API not served; stored `restoreFrom` stays readable and updatable; new uses dropped. Holds stay in etcd but nothing enforces or expires them |

## kube-controller-manager

Component config `ContainerCheckpointController`, with matching flags:

| Flag | Default |
|---|---|
| `--checkpoint-store-probe-interval` | `60s` |
| `--checkpoint-store-probe-timeout` | `10s` |
| `--checkpoint-default-ttl` | `168h` |
| `--checkpoint-default-forensic-retention` | `2160h` |
| `--checkpoint-max-archive-size` | `64Gi` |
| `--checkpoint-allowed-destinations` | empty (CIDR list) |
| `--concurrent-container-checkpoint-syncs` | `5` |

Allowed CIDRs that overlap a never-allowed range are rejected at start-up.

## Kubelet

```yaml
containerCheckpoint:
  enabled: true              # node takes part in capture and restore
  maxConcurrentCaptures: 2
  maxCacheSize: 100Gi        # restore archive cache
```

Always treated as disabled on Windows.

## Metrics (ALPHA; compare with PRD §10, see research R22)

| Name | Type | Labels | Component |
|---|---|---|---|
| `container_checkpoint_operations_total` | counter | `purpose`, `result`, `reason` | kubelet |
| `container_checkpoint_duration_seconds` | histogram | `stage` (`capture`, `upload`) | kubelet |
| `container_checkpoint_archive_bytes` | histogram | | kubelet |
| `container_checkpoint_restores_total` | counter | `result`, `reason` | kubelet |
| `container_checkpoint_restore_duration_seconds` | histogram | `source` (`cache`, `pull`) | kubelet |
| `container_checkpoint_cache_bytes` | gauge | | kubelet |
| `container_checkpoints` | gauge | `phase`, `purpose` | controller-manager |
| `container_checkpoint_imports_total` | counter | `result`, `reason` | controller-manager |
| `container_checkpoint_archive_deletions_total` | counter | `result` | controller-manager |
| `checkpoint_store_probes_total` | counter | `scope`, `reason` | controller-manager |
| `checkpoint_store_ready` | gauge | `scope`, `ready` | controller-manager |
| `container_checkpoint_downloads_total` | counter | `result` | API server |
| `container_checkpoint_downloads_in_flight` | gauge | | API server |

Label values come only from fixed lists in code. Unknown runtime errors map to `Other`.

## Events

| Object | Reasons |
|---|---|
| ContainerCheckpoint | `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted` |
| Pod | `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` |

`RestoreSettingsDiffer` lists setting names, and environment variable names but never values.

## Audit

Creation, change, deletion and downloads are ordinary API requests, so they carry user, verb and object. An operator's audit policy must log `containercheckpoints/archive` at `Metadata` or higher; the documentation provides the rule.
