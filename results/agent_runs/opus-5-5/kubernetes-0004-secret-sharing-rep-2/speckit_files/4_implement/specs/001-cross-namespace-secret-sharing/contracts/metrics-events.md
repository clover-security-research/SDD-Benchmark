# Contract: Metrics and Events

## Metrics (kube-controller-manager, subsystem `secret_sharing_controller`, stability ALPHA)

| Name | Type | Labels (bounded values) |
|---|---|---|
| `sync_total` | counter | `kind` ∈ {import, push}; `result` ∈ {Synced, ExportMissing, SourceMissing, NotAConsumer, AwaitingConsumerGrant, KeyMissing, TargetConflict, InvalidRepresentation, TooLarge, RemoteUnavailable, RemoteRejected} |
| `sync_duration_seconds` | histogram | `kind` |
| `propagation_latency_seconds` | histogram (buckets to 300 s) | `kind` ∈ {import, push, remote} |
| `remote_fetch_total` | counter | `peer` ∈ configured cluster IDs; `code` ∈ {2xx, 3xx, 401, 403, 404, 4xx, 5xx, dial, tls, timeout, redirect_refused} |
| `export_consumers` | gauge | `exporting_namespace` (namespaces holding ≥1 export) ; `mode` ∈ {pull, push, remote} |
| `queue depth / latency` | workqueue standard | queue name ∈ {secretsharing_exports, secretsharing_pushes, secretsharing_imports} |

kube-apiserver: `secret_sharing_fetch_total{peer, code}` (peer ∈ configured IDs or `unregistered`), and `secret_sharing_config_info{hash}` on both components.

## Events (on SecretImport unless stated; `reportingController: secret-sharing-controller`)

| Reason | Type | When |
|---|---|---|
| `Synced` | Normal | target written with a new source RV |
| `DriftCorrected` | Warning | shared keys in target differed from source and were restored (FR-023) |
| `Adopted` | Normal | existing object adopted via `sharing.k8s.io/adopt-for` (also on SecretExport for Push) |
| `TargetConflict` | Warning | foreign object at target (also on SecretExport for Push, message names the namespace) |
| `ExportMissing` | Warning | export gone or UID mismatch |
| `NotAConsumer` | Warning | consumer access revoked/excluded |
| `RemoteUnavailable` | Warning | remote fetch failed (category, never body) |

Event and status messages are built from fixed templates with object names, key names, resource versions, HTTP codes and categories only — never Secret values or remote response text (FR-018).
