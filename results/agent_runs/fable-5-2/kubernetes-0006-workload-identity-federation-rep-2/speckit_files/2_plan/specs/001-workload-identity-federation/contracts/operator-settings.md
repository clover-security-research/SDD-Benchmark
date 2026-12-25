# Contract: Operator settings and issuer destination policy

## Enablement

| Step | Setting |
|---|---|
| Feature gate | `--feature-gates=WorkloadIdentityFederation=true` (alpha, default off) |
| Serve the resource | `--runtime-config=authentication.k8s.io/v1alpha1=true` |
| Activate authentication | `--workload-identity-federation-audience=<value>` |

## Flags (kube-apiserver)

| Flag | Type | Default | Validation |
|---|---|---|---|
| `--workload-identity-federation-audience` | string | "" | non-empty to activate; no trailing `/`; ≤ 253 bytes; recommended: the cluster's external API URL |
| `--workload-identity-federation-max-per-namespace` | int | 50 | 1–1000 |
| `--workload-identity-federation-max-token-lifetime` | duration | 1h | 1m–24h |
| `--workload-identity-federation-allowed-issuer-hosts` | string slice | empty | `host` or `host:port`; DNS names only; matched exactly, case-insensitively |
| `--workload-identity-federation-allowed-issuer-cidrs` | string slice | empty | valid CIDRs; must not intersect the "always refused" ranges below |

Setting any of these while the feature gate is off fails startup with a message naming the gate.

There is no cache-TTL flag and no ServiceAccount grace-period flag (see spec, "Decisions that depart from the PRD").

## Destination policy for issuer requests

Applies to the issuer URL, `discoveryURL`, the `jwks_uri` from the discovery document, and every redirect hop. Evaluated on the IP address the connection is made to.

| Destination | Default | With allowance |
|---|---|---|
| Public global unicast address | allowed | — |
| Loopback, link-local (incl. `169.254.169.254`, `fe80::/10`), unspecified, multicast, broadcast | refused | refused (cannot be allowed) |
| The API server's own endpoints (advertise/bind/interface addresses, `kubernetes` Service and its endpoints) | refused | refused (cannot be allowed) |
| Private and other non-public ranges (RFC 1918, `100.64.0.0/10`, `fc00::/7`, service cluster IP ranges, reserved ranges) | refused | allowed when the IP is in an allowed CIDR, or the URL host is an allowed host |
| IPv4-in-IPv6 forms (mapped, NAT64, 6to4, Teredo) | judged by the embedded IPv4 address | same |

Request properties: `https` only, TLS ≥ 1.2, no HTTP proxy, no egress selector, no credentials or cookies, ≤ 3 redirect hops, 5 s connect, 10 s total, 1 MiB response limit.

Fetch pacing per distinct issuer (`url`, `discoveryURL`, `certificateAuthority`): on create/update, every 10 min, and at most once per 10 s for unknown key IDs; failures back off from 10 s to 10 min.

## Behaviour that does not change

- Operator-configured authenticators, their order, caching and metrics.
- `--api-audiences`, ServiceAccount token issuance and validation.
- Built-in RBAC when the gate is off.
