# Contract: Operator surface (kube-apiserver)

| Surface | Name | Default | Notes |
|---|---|---|---|
| Feature gate | `WorkloadIdentityFederation` | `false` (Alpha) | in `k8s.io/apiserver/pkg/features`, registered in `pkg/features` |
| Flag | `--workload-identity-federation-max-per-namespace` | `50` | must be ≥ 1 |
| Flag | `--workload-identity-federation-cache-ttl` | `15m` | claim-evaluation cache upper bound; still capped by token expiry |
| Flag | `--workload-identity-federation-allow-in-cluster-issuers` | `false` | permits `.svc`/`.svc.cluster.local` issuer hosts |
| Flag | `--workload-identity-federation-fetch-allow-cidrs` | empty (= all non-blocked) | when set, only these ranges are reachable |
| Flag | `--workload-identity-federation-fetch-deny-cidrs` | empty | wins over allow |
| Always denied | loopback, link-local, unspecified, multicast | — | not overridable by allow list |

Flags are registered only in `BuiltInAuthenticationOptions` and validated with the other authentication
options; passing them with the gate off is an error ("requires feature gate").

## Metrics (stability ALPHA, no issuer/subject/namespace labels)

| Metric | Type | Labels |
|---|---|---|
| `apiserver_authentication_workload_identity_federation_authentications_total` | counter | `result` ∈ success, cache_hit, no_match, invalid |
| `apiserver_authentication_workload_identity_federation_issuer_fetches_total` | counter | `result` ∈ success, failure |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_duration_seconds` | histogram | `result` |
| `apiserver_authentication_workload_identity_federation_cache_entries` | gauge | — |

## Events / logs

`klog` V(2) on issuer state changes (no token material, no response bodies). Kubernetes Events are not
emitted from the authentication path (avoid write amplification, FR-021); conditions are the signal.
