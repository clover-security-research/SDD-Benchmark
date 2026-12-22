# Contract: Peer cluster authentication and outbound fetch

Covers FR-031–FR-036. Operator setup is per ordered pair (A fetches from B). Research: R8, R10.

## Identities

| Item | Value |
|---|---|
| Controller ServiceAccount (each cluster) | `kube-system/secret-sharing-controller` |
| Token audience presented to peer `<P>` | `sharing.k8s.io/<P>` (P = the **target** cluster's ID) |
| Token lifetime | `expirationSeconds: 3600`, refreshed at 80% |
| Username the target assigns to caller `<C>` | `sharing.k8s.io:peer:<C>` |
| Group the target assigns | `sharing.k8s.io:peers` |

## Target-cluster (`eu-central`) setup for caller `us-east`

1. `SharingPeer/us-east` (endpoints + CA of `us-east`; used when `eu-central` imports from `us-east`, and as the registration check for incoming fetches).
2. Structured authentication JWT authenticator (existing kube-apiserver feature, no code change):

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt:
- issuer:
    url: https://us-east.issuer.example.internal     # us-east SA issuer
    audiences: ["sharing.k8s.io/eu-central"]
    certificateAuthority: <PEM>
  claimValidationRules:
  - expression: 'claims.sub == "system:serviceaccount:kube-system:secret-sharing-controller"'
    message: only the us-east secret-sharing controller may authenticate with this issuer
  claimMappings:
    username: {expression: '"sharing.k8s.io:peer:us-east"'}
    groups: {expression: '["sharing.k8s.io:peers"]'}
```

3. Bootstrap ClusterRoleBinding `system:sharing:peer` → group `sharing.k8s.io:peers` already exists (bootstrap policy); grants only `create secretexports/fetch`.

Any other token from the `us-east` issuer (any workload SA) fails `claimValidationRules` → 401 (US7-5). A token minted for audience `sharing.k8s.io/ap-south` fails the audience check at `eu-central` → 401 (FR-033).

## Caller-side (`us-east`) outbound HTTP rules

| Rule | Behaviour on violation | Import reason |
|---|---|---|
| Base URL is `SharingPeer/eu-central.spec.endpoints[i]`; tried in order | next endpoint, then fail | per last error |
| TLS verified against `spec.caBundle` only (no system roots) | abort | `RemoteTLSVerificationFailed` |
| No environment proxy | — | — |
| Redirect target scheme+host+port must be in `spec.endpoints` | do not follow, no credential sent | `RemoteRedirectRefused` |
| ≤ 3 redirects | stop | `RemoteRedirectRefused` |
| `Authorization` header added only for registered hosts (round-tripper) | header omitted | — |
| 15 s timeout | abort | `RemoteTimeout` |
| Body ≤ 4 MiB; parsed as `SecretExportFetch` or `metav1.Status` only | abort | `RemoteUnavailable` |
| DNS error | | `RemoteDNSFailure` |
| ECONNREFUSED | | `RemoteConnectionRefused` |
| 401 | | `RemoteUnauthenticated` |
| 403 | | `RemoteForbidden` |
| 404 | | `RemoteExportNotFound` |
| other 5xx / unclassified | | `RemoteUnavailable` |

`status.remote.lastHTTPStatusCode` records the code (0 if none). Messages are built from the reason, peer ID, endpoint host and status code only; response bodies and `metav1.Status.message` from the peer are never copied (FR-036).

## Sync cadence

Remote imports are polled every `RemoteSyncPeriod` (default 60 s) with ±10% jitter; on failure exponential backoff capped at `RemoteSyncPeriod`. Worst-case propagation ≈ 60 s + fetch + write, inside the 2-minute target (FR-018, SC-002).
