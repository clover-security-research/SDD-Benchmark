# Contract: `secretexports/fetch` (peer-facing)

The only interface a peer cluster uses. Create-only subresource; nothing is stored.

```text
POST /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/fetch
Authorization: Bearer <token for audience SecretSharingPeer.spec.audience, at most 1h>
```

## Request

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec:
  consumerNamespace: edge        # required: namespace of the import in the calling cluster
  representation: Secret         # Secret | ConfigMap
```

The caller's cluster ID is never taken from the request. It is the name of the one `SecretSharingPeer` whose `spec.identity.username` equals the authenticated username.

## Response (201)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
status:
  exportUID: 7d0c0f0e-...
  sourceVersion: "184467"
  secretType: kubernetes.io/dockerconfigjson
  data:                          # export.spec.keys applied; no consumer-side mapping
    .dockerconfigjson: <base64>
```

Same rendered key set a local import gets before its own `keyMapping`.

## Decision order

| # | Check | Failure |
|---|-------|---------|
| 1 | Authentication (existing API server chain; operator-configured JWT issuer for the peer) | 401 |
| 2 | RBAC `create` on `secretexports/fetch` | 403 |
| 3 | Username equals exactly one peer's `identity.username` | 403 `caller is not a registered peer` |
| 4 | Export exists | 404 |
| 5 | `remoteConsumers` lists that cluster ID and `consumerNamespace` | 403 `not an authorized consumer` |
| 6 | Representation allowed | 403 |
| 7 | Source present, exportable, has the shared keys | 409 with reason `SourceMissing` / `SourceNotExportable` / `KeyMissing` |

No step before 5 returns data-dependent content. Errors are `metav1.Status` and never include values.

## Side effects

- Updates `SecretExport.status.consumers` for `{cluster, namespace}`: on first fetch, on a `listed` change (step 5 failing for an existing entry sets `listed: false`), otherwise at most once per 5 minutes.
- Standard audit event. Operators must log this subresource at `Metadata` level, as for `secrets`; the reference policy in `cluster/gce` is updated.

## Caller obligations (the importing cluster's controller)

- Connect only to `SecretSharingPeer.spec.endpoints`, verify with `spec.caBundle` only.
- Follow at most 3 redirects, each to a registered endpoint of the same peer.
- Request timeout 10 s; read at most 2 MiB.
- Compare `status.exportUID` with the import's `status.boundExportUID` (record it on first success); mismatch → `ExportMissing`, data discarded.
- Map failures to classes: `Unreachable`, `TrustFailure`, `NotAuthorized`, `ExportNotFound`, `PeerError`. Surface class, status code, and the `metav1.Status` message (≤ 256 chars) only when the body is a well-formed API error.
