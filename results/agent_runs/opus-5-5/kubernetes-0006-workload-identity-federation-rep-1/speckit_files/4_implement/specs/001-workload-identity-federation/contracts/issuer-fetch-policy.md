# Contract: Outbound issuer fetches

Implemented by `pkg/kubeapiserver/authenticator/federation/issuer`. Applies to discovery documents, JWKS, every redirect hop, and distributed-claim endpoints reached through federations.

## Requests made

| Trigger | Request |
|---------|---------|
| first federation referencing an issuer triple | discovery, then `jwks_uri` |
| every 10 min (± 10 % jitter) while referenced | discovery, then `jwks_uri` |
| token with unknown `kid` | `jwks_uri`, only if the per-issuer limiter has a token (≤ 6/min, burst 2); otherwise refused locally |
| token whose `iss` matches no federation | none |

Discovery URL: `spec.issuer.discoveryURL` if set, else `spec.issuer.url` + `/.well-known/openid-configuration`. Discovery `issuer` must equal `spec.issuer.url` unless `discoveryURL` is set.

## Destination rules (evaluated in order, per request and per redirect hop)

1. Scheme must be `https`.
2. Host must match `--workload-identity-federation-allowed-issuers` when that list is non-empty (exact host, or URL prefix match on `scheme://host[:port]/path`).
3. Hosts ending in `.svc` or `.svc.cluster.local`: refused unless listed in `--workload-identity-federation-in-cluster-issuer-hosts`; when listed, dialed through the egress selector `cluster` network and rule 4 is skipped.
4. Resolve once; refuse if the IP to be dialed is loopback, link-local (incl. metadata addresses), unspecified, multicast, broadcast, RFC 1918, RFC 6598, or IPv6 ULA — unless inside `--workload-identity-federation-allowed-private-cidrs`. The connection is made to that exact IP.
5. Redirects: ≤ 5 hops; each target must pass 1–4.
6. Environment proxies are not used.

Limits: 10 s total timeout per request; 1 MiB maximum body (larger ⇒ `TooLarge`); `Content-Type` must be JSON-compatible for discovery/JWKS.

TLS roots: `spec.issuer.certificateAuthority` if set, otherwise system roots.

## Error categories → `IssuerReady=False` reason and hint

| Reason | Hint (message suffix) |
|--------|----------------------|
| `DNSError` | `check the host name in issuer.url / discoveryURL` |
| `ConnectError` | `check that the issuer is reachable from the control plane` |
| `TLSError` | `the issuer's certificate is not trusted; set issuer.certificateAuthority to its CA` |
| `Timeout` | `the issuer did not respond within 10s` |
| `RedirectRefused` | `redirect to a non-https or disallowed destination was not followed` |
| `PolicyRefused` | `this issuer is not allowed by cluster policy; ask the cluster operator to allow it` |
| `HTTPError` | `check issuer.url / discoveryURL` (includes status code) |
| `NotJSON` | `the response was not JSON; a proxy or login page may be intercepting the request` |
| `TooLarge` | `the response exceeded 1MiB` |
| `IssuerMismatch` | `discovery issuer does not match issuer.url; set discoveryURL if this is intended` |
| `NoKeys` | `the key set contained no usable signing keys` |

Message format: `GET <fetched-url>: <reason>[; HTTP <code>][; content-type <ct>; <n> bytes]: <hint>`. Never included: response body bytes, resolved IP addresses, the contents of any operator allowlist. For `PolicyRefused` the message does not distinguish which rule refused.

## Metrics

`apiserver_authentication_workload_identity_federation_issuer_fetches_total{result}` and `..._issuer_fetch_duration_seconds{result}`, `result ∈ {success} ∪ reasons above` (lower-snake-case). No URL/host labels.
