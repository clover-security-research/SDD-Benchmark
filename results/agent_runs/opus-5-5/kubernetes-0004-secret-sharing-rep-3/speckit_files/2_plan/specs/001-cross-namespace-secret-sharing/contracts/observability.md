# Contract: Events and metrics (FR-040, FR-041)

## Events

Emitted by `secret-sharing-controller` (reporting component `secret-sharing-controller`).

| Object | Type | Reason | When |
|---|---|---|---|
| SecretImport | Normal | `Synced` | Copy created or changed (not on no-op resync) |
| SecretImport | Warning | `ExportMissing` | Transition into ExportMissing |
| SecretImport | Warning | `SourceMissing` | Transition into SourceMissing / SourceKeyMissing |
| SecretImport | Warning | `NotAConsumer` | Transition into NotAConsumer |
| SecretImport | Warning | `RemoteUnavailable` | Transition into any `Remote*` reason |
| SecretImport | Normal | `Adopted` | Existing object taken over in place |
| SecretImport | Warning | `Conflict` | Transition into TargetNameConflict |
| SecretImport | Normal | `Restored` | Hand-edited or deleted copy rewritten |
| SecretExport | Normal | `Adopted` | Push adoption, message names namespace/object |
| SecretExport | Warning | `Conflict` | Push conflict, message names namespace/object (aggregated by event correlator) |

Events are emitted on condition transitions only, so a long-failing import does not spam.

## Metrics (`kube-controller-manager` `/metrics`, stability ALPHA)

| Name | Type | Labels | Cardinality bound |
|---|---|---|---|
| `secret_sharing_sync_total` | Counter | `kind` (import, push), `result` (Synced + reason enum) | fixed |
| `secret_sharing_sync_latency_seconds` | Histogram (0.1 … 120 s) | `kind` (import, push, remote) | fixed |
| `secret_sharing_remote_fetch_total` | Counter | `peer` (SharingPeer name or `unregistered`), `result` (reason enum) | # SharingPeers |
| `secret_sharing_export_consumers` | Gauge | `namespace` (exporting namespace) | # namespaces |
| `secret_sharing_peer_token_refresh_failures_total` | Counter | `peer` | # SharingPeers |

kube-apiserver adds `secret_sharing_fetch_requests_total{peer, code}` for the fetch subresource (peer label only from registered SharingPeers, otherwise `unregistered`).
