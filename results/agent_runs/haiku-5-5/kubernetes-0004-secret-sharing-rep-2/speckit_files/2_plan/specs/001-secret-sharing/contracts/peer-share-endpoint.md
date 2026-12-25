# Contract: Peer share endpoint

**Feature**: Cross-Namespace Secret Sharing | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) §9

Cluster-to-cluster fetch used by remote imports (User Story 6). Served by the peer's kube-apiserver. Called only by the importing cluster's `secretsharing` controller. Users do not call it.

## Request

```text
GET /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/peerdata?consumerNamespace={importingNamespace}
Authorization: Bearer <projected service account token, audience = peer audience>
Accept: application/json
```

- `exportNamespace`, `exportName`: the export on the peer.
- `consumerNamespace`: the importing namespace in the requesting cluster. Only namespaces listed for that cluster are served.

The requesting cluster is identified from the token, not from any request parameter. The peer's structured authentication configuration maps the token's issuer to a cluster ID claim (research §9, Verify 9.1).

## Authorization (in handler order)

1. The request must authenticate (401 otherwise).
2. The authenticated identity must map to a cluster ID (403 with `identity is not a configured peer`).
3. The export must have a `remoteConsumers` entry for that cluster ID that lists `consumerNamespace` (403 with `namespace "<consumerNamespace>" is not a listed consumer for cluster "<clusterID>"`).
4. The namespace must not be operator-excluded (403).
5. Export missing: 404.

A request that fails any step is refused. The handler never falls back to another identity or namespace (FR-025).

No RBAC binding grants this subresource. The default `view`, `edit` and `admin` roles must not match `secretexports/peerdata` (FR-027, research §9 Verify 9.2).

## Response

`200 OK`, `application/json`: the rendered key set a local import would receive (FR-026), using the same render function as the pull path.

```json
{
  "kind": "SecretSharePayload",
  "apiVersion": "sharing.k8s.io/v1alpha1",
  "sourceResourceVersion": "481123",
  "type": "Opaque",
  "data": {
    "tls.crt": "<base64>"
  }
}
```

- `type` is the source Secret type. The importer drops it when its representation is a ConfigMap.
- `data` is always the Secret-shaped, base64-encoded key set. The importer converts it for a ConfigMap representation and applies its own `keyMapping`; the peer returns source key names only.

## Errors

| Status | Cause | Importer behavior |
|---|---|---|
| 401 | Token missing or invalid | `Synced=False`, `RemoteUnavailable`, message includes status and up to 512 bytes of body. Local copy kept. |
| 403 | Not a peer, not listed, or excluded | Same as 401. The importer's message identifies the consumer as not listed for that cluster. |
| 404 | Export missing on the peer | `Synced=False`, `RemoteUnavailable`. Local copy kept. |
| 429 / 5xx | Peer overloaded or failing | Retry with backoff on the next refresh. Local copy kept. |
| 3xx | Redirect | Followed, up to 3 hops. A fourth hop fails with `redirect limit reached` (Edge Cases). |

Error bodies are the standard Kubernetes `Status` object. The importer reads at most the first 512 bytes into the condition message and never logs or emits data from a 2xx body (FR-034).

## Refresh

- Default period 60 s per remote import (FR-017), operator-configurable.
- Token re-issued before expiry; a failed refresh is reported as a `RemoteUnavailable` failure on affected imports (Edge Cases).

## Metrics (no names or values in labels, FR-036)

- `secretsharing_remote_fetch_total{peer_cluster_id, http_status}`
- `secretsharing_remote_fetch_duration_seconds{peer_cluster_id}`
