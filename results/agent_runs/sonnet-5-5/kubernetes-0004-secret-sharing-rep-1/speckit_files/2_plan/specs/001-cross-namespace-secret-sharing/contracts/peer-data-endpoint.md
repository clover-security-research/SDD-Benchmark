# Contract: peer data endpoint

`GET /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{name}/data?namespace={requestingNamespace}`

## Authentication and authorization

1. Authenticated by the exporting cluster's normal authenticators. For peers this is a `JWTAuthenticator` trusting the importing cluster's service-account issuer. The claim mapping must set user extra `sharing.k8s.io/cluster-id` and group `system:sharing-peers`.
2. Authorized by RBAC: `get` on `secretexports/data`, granted by the operator to group `system:sharing-peers`. No bootstrap or aggregated role grants it.
3. Handler check (after RBAC): extra `cluster-id` present, and `spec.peers[]` of the export contains that cluster ID with `namespace` in its `namespaces`. The namespace must not be in the operator exclusion list. Any failure is 403 with a fixed message.

## Responses

| Code | Meaning |
|---|---|
| 200 | `SecretExportData` with `exportUID`, `resourceVersion` and `data` (key subset applied) |
| 400 | missing `namespace` option |
| 401 | token not trusted or expired |
| 403 | not authorized by RBAC or not listed by the owner |
| 404 | export or source Secret not found |

Bodies of error responses are generic `Status` objects with fixed messages. The importing controller never surfaces them (FR-026).

## Importing side behaviour

- Endpoints come only from the operator peers file (research.md R5).
- Token from TokenRequest (audience from the peer entry), cached, refreshed at 80% of lifetime.
- Redirects: at most 3, only to the same peer's registered endpoints; the Authorization header is stripped otherwise.
- Response size limit: 1 MiB decoded.
- Audit: forced to `Metadata` level for this subresource so values are never logged.
