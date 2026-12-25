# Contract: Peer Data Endpoint and Peer Setup

The only cross-cluster interface. Served by kube-apiserver of the cluster that owns the export; called only by the `secret-sharing-controller` of a registered peer.

## Request

```text
GET /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/peerdata?consumerNamespace={ns}
Authorization: Bearer <ServiceAccount token of the peer's secret-sharing-controller>
Accept: application/json
```

- `consumerNamespace` is required and must be a DNS label. The requesting controller always sets it to the namespace of the `SecretImport` being synced (FR-037).
- No request body. No other verbs. No watch.

## Checks, in order

| # | Check | Failure |
|---|---|---|
| 1 | Token verifies against the issuer, audience and claim rules in this cluster's `AuthenticationConfiguration` (below) | `401` |
| 2 | RBAC: `get` on `secretexports/peerdata` in `{exportNamespace}` | `403` |
| 3 | User extra `sharing.k8s.io/cluster-id` has exactly one value `P`, and `SecretSharingPeer/P` exists here | `404` |
| 4 | Export exists, and `spec.remoteConsumers` has an entry with `clusterID == P` whose `namespaces` contains `consumerNamespace` | `404` |
| 5 | Source Secret exists and is exportable | `404` |

Every `404` is the standard NotFound status for `secretexports "{exportName}"`, byte-for-byte the same whichever check failed (FR-036). Local `consumers` and the excluded set play no part in remote entitlement.

## Response `200`

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportPeerData
exportUID: 5d0c…            # identity the import binds to
sourceVersion: "184467"     # resourceVersion of the source Secret
secretType: kubernetes.io/tls
allowConfigMap: false       # owner's permission, conveyed for FR-039
data:                       # exactly the keys a local import would get (export's `keys` filter applied)
  tls.crt: <base64>
  tls.key: <base64>
```

The response is never cached by the serving side beyond the apiserver's normal Secret handling. Audit policies must treat `secretexports/peerdata` like `secrets` (metadata level only).

## Requesting side obligations

| Obligation | Requirement |
|---|---|
| Destination | Only `SecretSharingPeer/<clusterID>.spec.endpoints` | 
| Server verification | Only `spec.caBundle`; TLS 1.2+ |
| Credential | TokenRequest for `kube-system/secret-sharing-controller`, single audience `spec.audience` (default `sharing.k8s.io/peer/<clusterID>`), lifetime 30 min, refreshed at 80% |
| Redirects | At most 3; target scheme+host+port must equal a registered endpoint of the same peer; token re-attached only after that check |
| Limits | 10 s timeout; 2 MiB body cap; period `--secret-sharing-remote-sync-period` (default 60s) |
| Error reporting | HTTP status code or error class only; no body, headers or raw error text |

| Outcome | Import reason |
|---|---|
| `200`, `exportUID` equals binding (or unbound) | `Synced` |
| `200`, `exportUID` differs from binding | `ExportMissing`; data discarded |
| `200`, body not decodable or over the cap | `InvalidPeerResponse` |
| `401`, `403` | `PeerRefusedCredentials` |
| `404` | `NotAConsumer` |
| other status, connection or TLS failure | `RemoteUnavailable` |
| redirect outside registered endpoints or more than 3 | `RedirectNotAllowed` |
| no `SecretSharingPeer` for the cluster ID | `PeerNotConfigured` (no request made) |

## Operator setup (once per direction)

Cluster **A** serves, cluster **B** imports. IDs are fleet-wide names chosen by the operators.

### On A (serving)

1. Register B so its requests are accepted:

   ```yaml
   apiVersion: sharing.k8s.io/v1alpha1
   kind: SecretSharingPeer
   metadata: {name: cluster-b}
   spec:
     endpoints: ["https://api.cluster-b.example:6443"]
     caBundle: <PEM of B's API serving CA>
   ```

2. Trust B's sharing component, and only it, in kube-apiserver's `--authentication-config`:

   ```yaml
   apiVersion: apiserver.config.k8s.io/v1
   kind: AuthenticationConfiguration
   jwt:
   - issuer:
       url: https://issuer.cluster-b.example        # B's --service-account-issuer
       audiences: ["sharing.k8s.io/peer/cluster-a"] # what B is told to use for A
       certificateAuthority: <PEM for the issuer's discovery endpoint>
     claimValidationRules:
     - expression: claims.sub == 'system:serviceaccount:kube-system:secret-sharing-controller'
       message: only the peer's secret-sharing-controller may use this issuer
     claimMappings:
       username: {expression: "'sharing.k8s.io:peer:cluster-b'"}
       groups:   {expression: "['sharing.k8s.io:peers']"}
       extra:
       - key: sharing.k8s.io/cluster-id
         valueExpression: "'cluster-b'"
   ```

   The `claimValidationRules` entry is what satisfies FR-035: a token minted for any other ServiceAccount in B, with any audience, is rejected. It is mandatory in all shipped examples and documentation. Nothing else is needed for authorization; the bootstrap binding of `system:secret-sharing:peer` to `sharing.k8s.io:peers` exists when the feature is enabled.

### On B (importing)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretSharingPeer
metadata: {name: cluster-a}
spec:
  endpoints: ["https://api.cluster-a.example:6443"]
  caBundle: <PEM of A's API serving CA>
  audience: sharing.k8s.io/peer/cluster-a
```

kube-controller-manager on B must run with `--use-service-account-credentials`.

### Why a stolen or misdirected token is of little use

- Wrong peer: the audience names one peer; every other peer's authenticator rejects it.
- Wrong host: the token is only ever written to a connection that verified against that peer's registered CA and whose address is registered for that peer.
- Wrong holder inside B: only principals who can create tokens for `kube-system/secret-sharing-controller` can mint one, and that ServiceAccount's own cluster permissions are already a superset.
