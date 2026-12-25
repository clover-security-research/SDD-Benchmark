# Contract: kube-apiserver Configuration and Metrics

## Flags

With the feature gate off, these flags are ignored with a startup warning, so the gate can be turned off in an emergency without editing other flags.

| Flag | Default | Rules |
|---|---|---|
| `--workload-identity-federation-audience` | empty | `https` URL unique to this cluster, by convention its external address. No trailing slash, query, fragment or user info. In-cluster names such as `kubernetes.default.svc` are refused. If empty, every federation needs a custom audience |
| `--workload-identity-federation-allowed-issuer-hosts` | empty | Comma-separated or repeated. Exact host, or `*.suffix`. No scheme, port or path. `*` and `*.svc` are refused |
| `--workload-identity-federation-max-per-namespace` | `50` | At least 1 |

All API servers of a cluster must use the same values. Changing them needs a restart; changing federations does not.

A host must be listed if any of these is true:

- it resolves to a private or otherwise non-public address
- it is an in-cluster Service (`<svc>.<ns>.svc`)
- the API server reaches it through an HTTP proxy, even if it is public

## Metrics

All ALPHA. No label holds a tenant- or token-supplied value.

| Metric | Type | Labels |
|---|---|---|
| `apiserver_federation_authentication_total` | counter | `result` |
| `apiserver_federation_issuer_fetch_total` | counter | `result` |
| `apiserver_federation_issuer_fetch_duration_seconds` | histogram | `result` |

- Authentication `result`: `success`; `no_match` (no federation was a candidate); `invalid` (there was a candidate, but the token was refused).
- Fetch `result`: `success` or `failure`.
- Repeats served by the token cache are not counted.
- The existing `apiserver_authentication_jwt_authenticator_*` metrics do not include federations.
