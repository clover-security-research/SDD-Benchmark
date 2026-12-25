# Contract: Metrics, Events, Audit

## Metrics

FR-052 requires the names from PRD §10, which is not in this repository. **The names below are proposals** and must be
reconciled before merge ([research.md O1](../research.md#open-items)). All are ALPHA stability. No label contains a
namespace, Pod or store name.

| Name | Type | Labels | Component |
|---|---|---|---|
| `kubelet_container_checkpoint_captures_total` | counter | `purpose`, `result` | kubelet |
| `kubelet_container_checkpoint_capture_duration_seconds` | histogram | `purpose` | kubelet |
| `kubelet_container_checkpoint_archive_size_bytes` | histogram | `purpose` | kubelet |
| `kubelet_container_checkpoint_restores_total` | counter | `result` | kubelet |
| `kubelet_container_checkpoint_restore_duration_seconds` | histogram | `cached` | kubelet |
| `checkpoint_store_probes_total` | counter | `result` | controller-manager |
| `container_checkpoint_archive_deletions_total` | counter | `result` | controller-manager |
| `apiserver_checkpoint_downloads_inflight` | gauge | none | apiserver |

Captures that fail before reaching a node are counted by the controller as
`container_checkpoint_unassigned_failures_total{purpose, reason}`.

## Events

| Object | Reason | Type |
|---|---|---|
| ContainerCheckpoint | `Captured`, `Uploaded`, `Imported`, `ArchiveDeleted` | Normal |
| ContainerCheckpoint | `CaptureFailed`, `ArchiveOrphaned` | Warning |
| ContainerCheckpoint | `Restored`, message names the restoring namespace and Pod (cross-namespace only) | Normal |
| Pod | `Restored` | Normal |
| Pod | `RestoreFailed`, `RestoreSettingsDiffer` | Warning |

If an archive is orphaned while its namespace is terminating, the event is recorded on the Namespace object, because
new events cannot be created inside it.

`Restored` events on the source checkpoint are the record required by FR-053. They expire with the cluster's event TTL.

## Audit

Object writes and archive downloads are ordinary API requests and appear with the caller's identity. A download is
logged as `get` on `containercheckpoints/archive`, as a long-running request. The body is a stream and is never recorded.
Specs reference Secrets by name only. Logs never include request headers, tokens or archive content.
