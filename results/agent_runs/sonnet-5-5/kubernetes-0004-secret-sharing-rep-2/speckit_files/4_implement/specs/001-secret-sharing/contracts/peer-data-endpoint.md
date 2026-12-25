# Contract: peer data endpoint

```text
GET /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/data?consumerNamespace={ns}
Authorization: Bearer <audience-bound service account token from the peer>
```

## Authorization

1. Authentication: standard chain. The operator's structured authentication config maps the peer's issuer to username `system:sharing-peer:<clusterID>`, group `system:sharing-peers`.
2. RBAC: only `system:sharing-peers` (granted by the operator) holds `get` on `secretexports/data`.
3. Handler: caller cluster ID is read from the authenticated username. The export must list `{clusterID, consumerNamespace}` in `spec.remote`. Cluster ID is never read from the request.

## Responses

| Status | When | Body |
|--------|------|------|
| 200 | Authorized | `{"resourceVersion": "...", "data": {key: base64}}`, restricted to `spec.keys`, same keys a local import would get |
| 401 | Invalid/expired token, wrong audience | standard Status |
| 403 | Caller not a peer, or export does not list caller + namespace | standard Status; no data |
| 404 | Export missing | standard Status |
| 400 | Missing `consumerNamespace` | standard Status |

Error bodies are short, plain and never contain secret data, since the importing controller may relay up to 512 sanitized bytes to a `view`-readable status (FR-027).

Responses carry `Cache-Control: no-store`. Handler audit level for `/data` is `Metadata`, so values never reach audit logs.
