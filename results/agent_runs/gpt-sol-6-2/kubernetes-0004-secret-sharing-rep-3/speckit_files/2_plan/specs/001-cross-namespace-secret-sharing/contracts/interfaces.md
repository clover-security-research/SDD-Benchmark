# Sharing Interfaces

## Kubernetes API

Use `sharing.k8s.io/v1alpha1` with namespaced `secretexports` and `secretimports` and their `/status` subresources. Enable the feature gate on kube-apiserver and kube-controller-manager and serve the alpha version with `--runtime-config=sharing.k8s.io/v1alpha1=true`.

| Kind | User-supplied spec fields |
|---|---|
| SecretExport | `sourceSecretName`, optional `keys`, `consumerNamespaces`, `consumerNamespaceSelector`, `allowBootstrap`, `deliveryMode` (Pull or Push), optional `pushTarget` with `name`, `kind` and `keyRenames`, and `remoteConsumers` entries with `clusterID` and `namespace`. |
| SecretImport | `exportRef` with `namespace`, `name` and optional `peerID`, `targetName`, optional `targetKind` (Secret or ConfigMap), and `keyRenames` mapping published keys to output keys. |

Missing local exports reject creation with NotFound and current-policy denial returns Forbidden. Invalid fields return field-level validation errors. Remote imports require a configured peer and may start Pending before authorization. Target conflicts are asynchronous. Status exposes `conditions[type=Synced]`, `lastSuccessfulSyncTime`, and `sourceVersion`. Export status reports `clusterID`, `namespace`, `lastSuccessfulSyncTime` and `listed` for served consumers. Status and events use fixed reason categories such as Synced, ExportMissing, ConsumerDenied, SourceMissing, InvalidProjection, TargetConflict, WriteFailed, PeerUnavailable and Adopted.

The protected Namespace annotations are `sharing.k8s.io/push-consent` (boolean string) and `sharing.k8s.io/bootstrap-from` (exporting namespace). Grant writes require an explicit scoped permission verified through authorization and admission, including namespace creation. A similarly protected destination annotation `sharing.k8s.io/adopt-from` carries the adoption grant described in the [data model](../data-model.md). Bind explicit grant authorization to the affected namespace or object and restrict controller-owned copy markers to the sharing controller. Namespace edit/admin can manage sharing resources, and view can get, list and watch them. Peer data access, sharing status writes and grant writes use dedicated permissions.

## Peer data operation

Use gated JSON POST operations at `/apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}/secretexports/{name}/fetch` and the sibling `/acknowledge` endpoint. Both require a purpose-specific peer controller credential with recipient-bound audience and validated issuer, subject and expiry. Derive requesting cluster ID from verified identity. The trusted controller attests consumer namespace and import UID from its live binding, and supplies expected export UID once pinned. The receiver uses current export policy before accessing source data.

A successful fetch returns export UID, opaque source version, filtered key-to-byte entries and an expiring acknowledgment receipt scoped to the delivery. Encode bytes as base64 in JSON. Set cache-control to no-store. Acknowledgment carries the receipt after successful destination persistence and is idempotent. Refresh remote served-consumer leases on successful reconciliations and expire stale leases. An unreachable peer, unknown publication or denied fetch leaves the copy intact. An authenticated pinned reference with an absent or replaced export receives ExportMissing. Authorization failures return fixed codes and no source metadata or values.

Require HTTPS with system roots by default or explicitly configured trust roots. Disable redirects by default. If enabled, accept at most three and revalidate each exact approved HTTPS origin and path before sending credentials. Use credential refresh before expiry, transport timeouts and response size limits. Record HTTP status or allowlisted connection/TLS failure class. Exclude values, tokens and arbitrary response bodies from error output, events, logs, status and peer audit payloads.

## CLI and observability

Support `kubectl create secretexport NAME --source-secret NAME` and `kubectl create secretimport NAME --export-namespace NS --export-name NAME --target-name NAME`, with declarative manifests for additional fields. Support standard namespace and dry-run flags and `kubectl describe secretexport|secretimport NAME`. Describe renders the safe reference and status fields.

Publish sync outcomes and latency, peer fetch outcomes keyed by configured peer ID, and served consumer counts by exporting namespace. Emit events on meaningful transitions, including success, missing export, denied consumer, peer outage and adoption. Destination actions use the controller identity so audit can attribute writes.

## Operator configuration

Configure a stable local cluster ID on both components. API server inbound peer entries map a cluster ID to trusted issuer, dedicated controller subject, verification keys and expected audience. Controller outbound entries map a cluster ID to an HTTPS base URL, approved redirect endpoints, optional CA roots and a renewable credential source. The sharing controller configuration includes a positive remote refresh duration (default 60s) and excluded namespace names (defaults to kube-system, kube-public and kube-node-lease). Exclusions apply to selector grants and push, with explicit name grants still available for local pull. Reject ambiguous cluster mappings and malformed endpoints at startup.
