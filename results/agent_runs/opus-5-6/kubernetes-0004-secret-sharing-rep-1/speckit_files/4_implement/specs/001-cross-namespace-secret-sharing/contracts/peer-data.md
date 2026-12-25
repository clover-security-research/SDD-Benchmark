# Contract: peer data endpoint

## Request

```text
GET /apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}/secretexports/{name}/data
    ?consumerNamespace={ns}&as={Secret|ConfigMap}
Authorization: Bearer <token for audience sharing.k8s.io/peer/<serving cluster ID>>
Accept: application/json
```

`consumerNamespace` is required and must be a DNS label. `as` defaults to `Secret`.

## Processing order

1. RBAC allows `get` on `secretexports/data`.
2. The username is exactly `secret-sharing-peer:<cluster ID>:system:serviceaccount:kube-system:secret-sharing-controller`. Otherwise 403.
3. Read the export to find the Secret name, read the Secret, then read the export **again**.
4. Authorize against the second read. The first read is authorized in the same way, before the Secret is read. If the export is missing, or `remoteConsumers` lacks this cluster and namespace, return 404.
5. If the UID or `secretName` differs between the two reads, retry once, then return 503. This comes after authorization, so only a listed consumer can see it.
6. Apply `keys`, type and representation rules, and respond.

The 404 body is the same for missing and unshared exports, and is built only from names in the request.

## Response

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportData
metadata: {namespace: edge, name: ca-bundle}
exportUID: 5f0c...
result: Delivered
sourceResourceVersion: "81234"
type: Opaque
data: {ca.crt: LS0t...}
```

| `result` | `type`, `data` | Meaning |
|---|---|---|
| `Delivered` | Present | Only the shared keys |
| `SourceMissing` | Absent | The source Secret does not exist |
| `KeyMissing` | Absent | A named key is absent; `missingKey` names it |
| `NotShareable` | Absent | Prohibited type, or the source is a copy |
| `ConfigMapNotPermitted` | Absent | `as=ConfigMap` without the owner's permission |

Every response sets `Cache-Control: no-store`. Audit records are capped at `Metadata` level.

## Client behavior

| Outcome | Import reason | Category in message |
|---|---|---|
| Cluster ID not registered | `UnknownPeer` | None; no request is made |
| Dial failure or timeout | `RemoteUnavailable` | connection |
| Certificate or handshake failure | `RemoteUnavailable` | TLS |
| No local token for the peer | `RemoteUnavailable` | peer authentication, without an HTTP status; no request is made |
| 401, 403 | `RemoteUnauthorized` | peer authentication |
| 404 | `RemoteNotFoundOrNotShared` | not found or not shared |
| Unapproved redirect, or more than 3 | `RemoteRedirectRefused` | redirect refused |
| 429, 5xx, other status, invalid or oversized body, unknown `result` | `RemoteUnavailable` | peer error |

Messages contain the HTTP status and category only. `missingKey` is shown only if it is a valid Secret key.

The client applies the prohibited-type, key and size rules again to everything it receives. On the first `Delivered` response it binds `exportUID` before writing the copy. A later response with a different UID reports `ExportMissing` and writes nothing.
