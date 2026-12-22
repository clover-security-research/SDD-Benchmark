# Contract: Events, metrics, audit

## Events

| Reason | Type | Regarding | Emitter | When |
|---|---|---|---|---|
| `Captured` | Normal | ContainerCheckpoint | kubelet | runtime checkpoint done |
| `Uploaded` | Normal | ContainerCheckpoint | kubelet | archive pushed, digest recorded |
| `Imported` | Normal | ContainerCheckpoint | controller | import validated |
| `CaptureFailed` | Warning | ContainerCheckpoint | kubelet/controller | any `Failed` |
| `ArchiveDeleted` | Normal | ContainerCheckpoint | controller | archive removed (TTL, retention expiry, delete) |
| `CheckpointSkipped` | Normal | Job / workload | Job controller | opt-out or gate prevents Migration capture |
| `Restored` | Normal | Pod | kubelet | container restored |
| `RestoreFailed` | Warning | Pod | kubelet | any restore failure |
| `RestoreSettingsDiffer` | Normal | Pod | kubelet | archive settings stricter but different |
| `MigrationEvicted` | Normal | Pod | controller | source Pod evicted after Migration upload |

Messages include object names and the actionable cause; never credentials, tokens, or archive contents.

## Metrics (all `ALPHA`)

| Component | Metric | Type | Labels |
|---|---|---|---|
| kubelet | `kubelet_container_checkpoint_captures_total` | counter | `purpose`, `result`, `reason` |
| kubelet | `kubelet_container_checkpoint_capture_duration_seconds` | histogram | `purpose` |
| kubelet | `kubelet_container_checkpoint_archive_size_bytes` | histogram | — |
| kubelet | `kubelet_container_checkpoint_restores_total` | counter | `result`, `reason` |
| kubelet | `kubelet_container_checkpoint_restore_duration_seconds` | histogram | — |
| kubelet | `kubelet_container_checkpoint_cache_hits_total` | counter | — |
| KCM | `containercheckpoint_controller_store_probes_total` | counter | `scope` (namespace/cluster), `result`, `reason` |
| KCM | `containercheckpoint_controller_imports_total` | counter | `result`, `reason` |
| KCM | `containercheckpoint_controller_archive_deletions_total` | counter | `result` |
| apiserver | `apiserver_containercheckpoint_archive_downloads_total` | counter | `result` |

Label values are fixed enums (purpose, result ∈ {success, failure}, reason ∈ data-model enums). No namespace, names, hosts or URLs.

## Audit

Standard API audit covers create/update/delete of all four kinds, grant changes, and every `archive` CONNECT with user identity (FR-051). No separate audit stream.
