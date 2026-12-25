# Contract: Gates, configuration, events, metrics

Covers FR-045 – FR-047.

## Enablement

| Switch | Value |
|---|---|
| Feature gate `ContainerCheckpointAPI` | Alpha, v1.39, default off; depends on `ContainerCheckpoint`. Set on kube-apiserver, kube-controller-manager, kube-scheduler, kubelet. |
| `--runtime-config` | `checkpoint.k8s.io/v1alpha1=true` |
| Admission plugin `ContainerCheckpoint` | Enabled by default; inert when the gate is off. |
| Authorisation | Requires the `Node` authorizer and `NodeRestriction` admission. |
| Migration on eviction | Additionally requires `EvictionRequestAPI`. |

Gate off: group not served, `restoreFrom` and `checkpointOnEviction` dropped on create, controller not started, kubelet does not watch checkpoints, legacy `/checkpoint` behaves as before. Disabling after use: stored objects remain in etcd and become reachable again on re-enable; Pods already carrying `restoreFrom` are failed (`RestoreFailed`) by gate-off kubelets of this version rather than cold-started.

## Configuration

| Setting | Default | kube-apiserver | kube-controller-manager | kubelet (`KubeletConfiguration.containerCheckpoint`) |
|---|---|---|---|---|
| Store probe interval | 60 s | | `--container-checkpoint-store-probe-interval` | |
| Default TTL | 7 d | | `--container-checkpoint-default-ttl` | |
| Default forensic retention | 90 d | admission plugin config `defaultForensicRetention` | | |
| Maximum archive size | 64 GiB | `--checkpoint-archive-max-size` | `--container-checkpoint-max-archive-size` | `maxArchiveSize` |
| Tenant-store egress: extra denied / allowed CIDRs | none | `--checkpoint-tenant-store-denied-cidrs`, `…-allowed-cidrs` | `--container-checkpoint-tenant-store-denied-cidrs`, `…-allowed-cidrs` | `tenantStoreEgress.deniedCIDRs`, `.allowedCIDRs` |
| Cluster ranges for the egress policy | discovered | discovered | discovered | `tenantStoreEgress.clusterCIDRs` (empty → tenant stores refused on this node) |
| Node participation | true | | | `enabled` |
| Restore cache size | 20 GiB | | | `cacheSize` |
| Concurrent archive downloads | 10 | `--checkpoint-archive-max-concurrent-downloads` | | |
| Capture deadline | 30 m | | `--container-checkpoint-capture-deadline` | |
| Controller workers | 5 | | `--concurrent-container-checkpoint-syncs` | |

KCM settings live in a `ContainerCheckpointControllerConfiguration` section of the controller-manager component config, following `pkg/controller/evictionrequest/config`.

## Events

| Object | Reason | Type |
|---|---|---|
| ContainerCheckpoint | `Captured`, `Uploaded`, `Imported`, `ArchiveDeleted` | Normal |
| ContainerCheckpoint | `CaptureFailed`, `ArchiveOrphaned`, `ExpiredWhileReferenced` | Warning |
| Pod | `Restored` | Normal |
| Pod | `RestoreFailed`, `RestoreSettingsDiffer`, `CheckpointNotReady`, `CheckpointNotPermitted` | Warning |

Event messages never contain credentials; text originating from archives or registries is escaped and capped at 1 KiB.

## Metrics (all ALPHA)

| Metric | Type | Labels | Component |
|---|---|---|---|
| `kubelet_container_checkpoint_captures_total` | counter | `purpose`, `result` | kubelet |
| `kubelet_container_checkpoint_capture_duration_seconds` | histogram | `purpose`, `stage` (`capture`, `upload`) | kubelet |
| `kubelet_container_checkpoint_archive_size_bytes` | histogram | | kubelet |
| `kubelet_container_checkpoint_restores_total` | counter | `result` | kubelet |
| `kubelet_container_checkpoint_restore_duration_seconds` | histogram | `stage` (`fetch`, `restore`), `cached` | kubelet |
| `container_checkpoint_controller_store_probes_total` | counter | `scope` (`namespace`, `cluster`), `result` | KCM |
| `container_checkpoint_controller_store_probe_duration_seconds` | histogram | `scope` | KCM |
| `container_checkpoint_controller_imports_total` | counter | `result` | KCM |
| `container_checkpoint_controller_archive_deletions_total` | counter | `result` (`deleted`, `orphaned`, `error`) | KCM |
| `apiserver_checkpoint_archive_downloads_total` | counter | `result` | kube-apiserver |
| `apiserver_checkpoint_archive_download_bytes_total` | counter | | kube-apiserver |
| `apiserver_checkpoint_archive_downloads_in_flight` | gauge | | kube-apiserver |
| `checkpoint_tenant_store_egress_denied_total` | counter | `hop` (`endpoint`, `redirect`, `realm`) | all three |

`result` values are a fixed set of reasons from [data-model.md](../data-model.md); no label carries a namespace, name or URL.

## Audit

No special handling: create/update/patch/delete of the four kinds and `get` on `containercheckpoints/archive` are ordinary audited requests. Recommended policy: `Metadata` level for `containercheckpoints/archive`.
