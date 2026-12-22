# Contract: Peer fetch (`secretexports/fetch`)

Cross-cluster data path (FR-024 – FR-029). The consuming cluster's `secret-sharing-controller` calls the serving cluster's API server.

## Request

```
POST /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/fetch
Authorization: Bearer <TokenRequest token, aud=sharing.k8s.io/peer/<serving-cluster-id>, exp ≤ 600s>
Content-Type: application/json
```

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec:
  consumerNamespace: checkout   # namespace in the calling cluster that holds the SecretImport
```

## Response (201)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec:
  consumerNamespace: checkout
status:
  exportUID: 3f0c…                         # bound by the import on first success
  sourceResourceVersion: "918273"
  sourceType: kubernetes.io/tls
  allowConfigMapRepresentation: false
  data:                                    # export key subset only; key mapping is applied by the caller
    tls.crt: <base64>
    tls.key: <base64>
```

The response is never persisted on the serving side and is not audited at `RequestResponse` level by the default audit policy guidance (same treatment as `serviceaccounts/token`; documented for operators).

## Caller identity (serving side)

1. Authentication: an operator-configured JWT authenticator (structured `AuthenticationConfiguration`) per peer:

   ```yaml
   - issuer:
       url: https://<peer service-account issuer>
       audiences: ["sharing.k8s.io/peer/<this-cluster-id-as-the-peer-names-it>"]
       certificateAuthority: <peer issuer CA, if needed>
     claimValidationRules:
     - expression: 'claims.sub == "system:serviceaccount:kube-system:secret-sharing-controller"'
       message: only the peer's secret-sharing-controller may fetch shared Secrets
     claimMappings:
       username: {expression: '"sharing.k8s.io:peer:<peer-cluster-id>"'}
       groups:   {expression: '["sharing.k8s.io:peers"]'}
   ```

2. Authorization: RBAC `create` on `secretexports/fetch`. Bootstrap ClusterRole `system:sharing:peer` holds this rule only; no default binding and no aggregation into `view`/`edit`/`admin` (FR-026). Operator binds it to group `sharing.k8s.io:peers`.
3. Handler: caller cluster ID = suffix of a username matching `^sharing\.k8s\.io:peer:([a-z0-9-]{1,63})$`. Any other user → 403 reason `NotAPeer`, even if RBAC allowed the call.

## Decision table (serving side)

| Condition (in order) | HTTP | `Status.reason` | `details.causes[0].type` | Message |
|---|---|---|---|---|
| Feature gate off / API disabled | 404 | `NotFound` | — | standard |
| Username not a peer identity | 403 | `Forbidden` | `NotAPeer` | `caller is not a registered sharing peer identity` |
| Export not found | 404 | `NotFound` | — | `secretexports "<name>" not found` |
| Cluster/namespace not in `remoteConsumers` | 403 | `Forbidden` | `NotAConsumer` | `cluster "<id>" namespace "<ns>" is not a remote consumer of SecretExport "<ns>/<name>"` |
| Source Secret missing | 404 | `NotFound` | `SourceMissing` | `source Secret "<ns>/<name>" not found` |
| Source not shareable | 422 | `Invalid` | `SourceTypeNotShareable` | — |
| OK | 201 | — | — | — |

Error bodies are `metav1.Status` only and never contain values.

## Client behaviour (consuming side)

- Endpoint and CA come only from the `PeerCluster` named by `SecretImport.spec.export.cluster`; TLS verification is always on.
- Token: `TokenRequest` for `kube-system/secret-sharing-controller`, audience `sharing.k8s.io/peer/<PeerCluster.name>`, cached until 80% of its lifetime; one token per peer — never reused across peers (FR-025).
- Redirects: every redirect is refused; failure reason `RemoteUnavailable`, message `peer "<id>" redirected to host "<host>"; register the correct endpoint in PeerCluster "<id>"` (FR-027).
- Status mapping and message format: `"<peer> <code|dial/TLS error>: <Status.reason>: <Status.message>"`, truncated to 512 bytes; non-`Status` bodies are omitted (FR-028).

  | Response | Import reason |
  |---|---|
  | 201 | `Synced` / `KeysMissing` |
  | 404 export | `ExportMissing` |
  | 404 cause `SourceMissing` | `SourceMissing` |
  | 403 cause `NotAConsumer` | `NotAConsumer` |
  | 401 | `RemoteUnauthorized` |
  | 422 cause `SourceTypeNotShareable` | `SourceTypeNotShareable` |
  | other / dial / TLS / redirect / timeout (30s) | `RemoteUnavailable` |

- On any failure the local copy is left unchanged; retry after `remoteSyncPeriod` (default 60s) (FR-029).
- `exportUID` from the first successful fetch is written to `status.boundExport.uid`; a later response with a different UID → `ExportMissing`.
