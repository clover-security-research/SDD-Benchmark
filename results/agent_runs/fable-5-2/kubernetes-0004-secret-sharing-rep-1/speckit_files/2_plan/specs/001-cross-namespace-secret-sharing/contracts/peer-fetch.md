# Contract: peer fetch

The only cross-cluster interface. Served by the exporting cluster's kube-apiserver, called by the
importing cluster's `secret-sharing-controller`.

## Request

```text
POST /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/peerfetch
Authorization: Bearer <ServiceAccount token of the calling cluster's controller,
                       audience = ClusterPeer.spec.audience configured in the calling cluster,
                       lifetime 10 minutes>
```

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportPeerFetch
spec:
  consumerNamespace: edge
  representation: Secret
```

The request carries no cluster ID, address, or trust material.

## Server-side evaluation order

1. API server authentication (operator's JWT issuer entry for the peer). Failure: `401`.
2. RBAC: `create` on `secretexports/peerfetch`. Granted only through ClusterRole
   `system:secret-sharing:peer`, which is bound by the operator and aggregated into nothing.
   Failure: `403`.
3. Peer resolution: exactly one `ClusterPeer` whose `spec.identity.username` equals the
   authenticated username and whose `Accepted` condition is true. Otherwise `403`:
   `caller is not a registered peer cluster`. The peer's cluster ID is that object's name.
4. Export lookup, then `consumers.clusters` must contain the cluster ID with
   `spec.consumerNamespace` in its `namespaces`. Any miss, including a missing export: `404` with
   the standard NotFound body for the export name.
5. Representation must be in `allowedRepresentations`. Failure: `403`:
   `export does not allow the ConfigMap representation`. Reached only by entitled callers.
6. Source Secret read from storage and rendered with the export's key filter, using the same
   function as local sync. Source missing or not exportable, or a listed key absent: `409` with
   reason `SourceMissing`, `SourceNotExportable` or `KeyMissing` in `status.details.causes`.

## Response (`201`)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportPeerFetch
status:
  exportUID: 5b0c...
  sourceVersion: "81234"
  type: kubernetes.io/tls
  data:
    tls.crt: <base64>
    tls.key: <base64>
```

## Audit

Every request is recorded by API server audit with the authenticated user and the export's
namespace and name (request URI), plus annotations:

- `sharing.k8s.io/peer-cluster-id`: resolved cluster ID, or absent when the caller is not a peer
- `sharing.k8s.io/consumer-namespace`: `spec.consumerNamespace`

Operators should audit this subresource at `Metadata` level, as for `secrets`, since the response
body contains Secret data.

## Client obligations (importing controller)

| Rule | Behavior |
|------|----------|
| Destination | Only URLs built from `ClusterPeer.spec.endpoints` of the peer named by `exportRef.clusterID`; endpoints tried in order |
| Trust | TLS verified against that peer's `caBundle` only; no system roots, no skip-verify |
| Credential | Token minted for that peer's `audience`; attached only when scheme, host and port match a registered endpoint of that peer |
| Redirects | At most 3; followed only to a registered endpoint origin of the same peer; otherwise the fetch fails as `RemoteInvalidResponse` |
| Limits | 10 s timeout; body read capped at 3 MiB |
| Refresh | Every `--secret-sharing-peer-refresh-period` (default 60 s) per remote import, with jitter |
| Result mapping | `201` → apply; `404` → `NotAConsumer`; `401`/`403` → `RemoteUnauthorized` (or `RepresentationNotAllowed` for step 5); `409` → the carried reason; `5xx`, dial or timeout → `RemoteUnavailable`; certificate failure → `RemoteTLSFailure`; anything else → `RemoteInvalidResponse` |
| Reporting | Status, events and logs carry the reason, the HTTP status code if any, and a locally generated description. No part of the response body, headers, or token |
| On any failure | The existing copy is not written |
| UID binding | First success stores `status.remoteExportUID`; a later different `exportUID` → `ExportMissing`, no write |
