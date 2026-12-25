# Contract: Conditions, Reasons, Events, Metrics

Constants are defined once in `staging/src/k8s.io/api/sharing/v1alpha1`. Messages are assembled only from fixed text plus object names, namespaces, cluster IDs, HTTP status codes and error classes. They never contain Secret or ConfigMap data, response bodies, response headers or raw error strings (FR-045).

## `SecretImport` condition `Synced`

| Status | Reason | Meaning | Copy |
|---|---|---|---|
| True | `Synced` | Copy matches `sourceVersion` | current |
| False | `ExportMissing` | Export absent, or not the export this import is bound to | kept |
| False | `NotAConsumer` | Namespace not currently a consumer (also: peer answered 404) | kept |
| False | `SourceSecretMissing` | Export exists; its Secret does not | kept |
| False | `SourceNotExportable` | Source is a ServiceAccount token Secret | kept |
| False | `RepresentationNotPermitted` | ConfigMap requested; owner has not allowed it | kept |
| False | `InvalidKeyMapping` | Mapping names a key that is not shared, or collides | kept |
| False | `TargetConflict` | Target name held by an object this import does not manage and that carries no approval for it; or type mismatch on adoption | untouched |
| False | `TargetImmutable` | Target is marked immutable | untouched |
| False | `TargetWriteRejected` | Write refused by quota or admission in the consuming namespace | kept |
| False | `PeerNotConfigured` | No `SecretSharingPeer` for the cluster ID | kept |
| False | `RemoteUnavailable` | Peer unreachable or non-success status; message has the status code or error class | kept |
| False | `PeerRefusedCredentials` | Peer answered 401 or 403 | kept |
| False | `RedirectNotAllowed` | Peer redirected outside its registered endpoints or more than 3 times | kept |
| False | `InvalidPeerResponse` | Response not decodable or too large | kept |

Error classes for `RemoteUnavailable`: `dns`, `connection-refused`, `connection-reset`, `timeout`, `tls-verification`, `tls-handshake`, `other`.

Example message: `peer "cluster-a" returned HTTP 503; keeping last synced data`.

## `SecretExport` conditions

| Type | Reasons |
|---|---|
| `Ready` | `SourceAvailable`, `SourceSecretMissing`, `SourceNotExportable` |
| `ConsumersTruncated` | `TooManyConsumers` |

Per-consumer `status.consumers[].reason` (push): empty, `NotAccepting`, `TargetConflict`, `TargetImmutable`, `TargetWriteRejected`.

## Events

Emitted by `secret-sharing-controller`. Repeats are aggregated by the event recorder.

| Object | Type | Reason | When |
|---|---|---|---|
| SecretImport | Normal | `Synced` | Transition to synced, and each time new data is delivered |
| SecretImport | Normal | `Adopted` | Approved pre-existing object taken over |
| SecretImport | Warning | `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `TargetConflict` | On transition into the state |
| SecretImport | Warning | any other `False` reason above | On transition |
| SecretExport | Normal | `Adopted` | Push took over an approved object (message names the namespace) |
| SecretExport | Warning | `TargetConflict` | Push found an unmanaged object (message names the namespace) |
| SecretExport | Warning | `SourceSecretMissing`, `SourceNotExportable` | On transition |

## Metrics

Registered in kube-controller-manager with `k8s.io/component-base/metrics`, stability ALPHA.

| Name | Type | Labels |
|---|---|---|
| `secret_sharing_controller_sync_total` | counter | `mode` (`import`, `push`, `remote`), `result` (a reason from the tables above) |
| `secret_sharing_controller_sync_duration_seconds` | histogram | `mode` |
| `secret_sharing_controller_propagation_duration_seconds` | histogram | `mode`; time from observing a source change to the copy being written (SC-001) |
| `secret_sharing_controller_remote_fetch_total` | counter | `peer` (registered cluster ID), `code` (HTTP status or error class) |
| `secret_sharing_controller_consumers` | gauge | `export_namespace`, `listed` |

Label values come only from registered peer names, namespace names and the fixed sets above.

## Logs

Structured, contextual logging (`klog.FromContext`). Allowed values: object references, UIDs, resource versions, reasons, peer IDs, status codes, error classes, key *counts*. Never logged at any verbosity: data values, key contents, tokens, response bodies.
