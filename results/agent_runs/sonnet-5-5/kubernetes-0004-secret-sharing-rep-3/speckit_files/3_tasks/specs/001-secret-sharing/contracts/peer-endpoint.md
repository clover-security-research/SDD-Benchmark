# Contract: peer data endpoint

Read-only subresource on the export, served by the exporting cluster's kube-apiserver.

```text
GET /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNS}/secretexports/{name}/data
    ?clusterID={callerClusterID}&namespace={consumerNS}
Authorization: Bearer <cluster-issued identity token>
```

## Server rules (FR-024)

1. Authenticate via the normal chain (structured authentication configuration, A8).
2. Authorize `get` on `secretexports/data`; no standard role grants it.
3. Map the authenticated identity to a registered peer (`peers[].serviceIdentity`); it must equal `clusterID`.
4. `namespace` must appear under `spec.consumers.clusters[clusterID].namespaces`; excluded namespaces never qualify.
5. Respond with only keys permitted by `spec.keys`.

## Responses

| Status | Body |
|--------|------|
| 200 | `{"apiVersion":"sharing.k8s.io/v1alpha1","kind":"SecretExportData","sourceResourceVersion":"...","type":"...","data":{"key":"<base64>"}}` |
| 401/403 | Status object, uniform text for "unknown cluster", "not listed", "export missing" |
| 404 | Only for malformed paths; export-missing is 403 to avoid probing |
| 5xx | Status object |

## Client rules

- Only registered endpoints are contacted; token never sent elsewhere.
- Up to 3 redirects, each target host must equal a registered peer endpoint host; otherwise stop, do not forward the token.
- Failure message: `HTTP <code>: <≤512 bytes of body>` or the dial/TLS error; bodies from 2xx are never echoed.
- Refresh period default 60 s (`remoteSyncPeriod`).
