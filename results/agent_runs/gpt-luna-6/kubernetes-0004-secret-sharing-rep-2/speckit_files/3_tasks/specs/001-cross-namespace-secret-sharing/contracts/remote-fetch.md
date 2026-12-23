# Remote Export Fetch Contract

## Endpoint

Remote imports use an authenticated HTTPS subresource on the source cluster's API server:

```text
GET /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/data?consumerNamespace={namespace}
```

The subresource is not returned by ordinary `SecretExport` reads. It returns only keys selected by the export, encoded according to Kubernetes API conventions, plus an opaque source revision. The importing controller applies its local key renames and representation choice after receipt.

## Request authentication and authorization

- The consumer controller connects using HTTPS and operator-configured peer credentials. The source API server authenticates the peer and maps its identity to the configured `clusterID`.
- The controller supplies the namespace from the actual local `SecretImport`; it does not accept a user-supplied namespace override. The source export must explicitly authorize the authenticated cluster ID and that consumer namespace.
- The source server verifies the peer/namespace pair on every fetch. A failed check returns `403 Forbidden`; a missing export returns `404 Not Found`; unavailable or invalid source material returns an actionable non-success status.
- Peer identity is trusted at cluster-controller granularity. Operators must connect only peer clusters they trust to assert the namespace of an import they actually reconcile.
- The source controller/API path never forwards local controller credentials to a peer or includes payload in ordinary errors.

## Response

Successful response fields:

| Field | Meaning |
|---|---|
| `apiVersion`, `kind` | Versioned response identity, `sharing.k8s.io/v1alpha1`, `SecretExportData`. |
| `revision` | Opaque source revision token. |
| `data` | Map of only the export-selected key names to raw byte values. The API serializer uses its normal byte encoding. |

The successful response is the only remote protocol message containing Secret bytes. Do not log or persist its body outside the destination Secret/ConfigMap.

Example response shape (illustrative values only):

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportData
revision: "opaque-resource-version"
data:
  username: dXNlcg==
```

## TLS, redirects, and response bounds

- HTTPS is mandatory. Validate the server chain with the peer-specific configured roots and validate the authenticated cluster identity.
- Follow zero to three redirects. Every final endpoint must validate as the same configured peer. Reject HTTPS-to-HTTP downgrade.
- Do not forward client credentials to a different redirect origin. Do not accept a redirect destination whose verified identity does not match the configured peer.
- For non-success responses, read no more than 512 bytes of response detail and store only known-safe structured reason codes/messages or a generic HTTP-status message. Drop arbitrary peer text rather than risk persisting a value copied into an error. Never include successful payload bytes in status or logs.
- Connection and TLS failures produce actionable status reasons without storing credential material.

## Refresh and failure behavior

- The remote controller refreshes at its configured interval, default 60 seconds and never above 60 seconds, and applies retries with backoff that do not exceed the refresh deadline.
- A successful refresh updates the destination target in place and records `revision` and synchronization time.
- A failed refresh leaves the last known good target available and marks the import unsynchronized.
- Export deletion is reported as missing; the last synchronized target remains available.
