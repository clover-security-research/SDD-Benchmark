# Contract: kube-apiserver operator flags

Registered only when `WorkloadIdentityFederation` is enabled.

| Flag | Default | Meaning |
|------|---------|---------|
| `--workload-identity-max-per-namespace` | `50` | Maximum federations per namespace; enforced on create, best-effort under concurrency |
| `--workload-identity-cache-ttl` | `15m` | Upper bound for the mapped-claims cache. Entries tied to a federation, ServiceAccount or consent marker are additionally capped at 60 s |
| `--workload-identity-permitted-group-prefixes` | empty (none) | Comma-separated prefixes mapped groups must start with. `system:` is always refused, even if listed (startup error) |
| `--workload-identity-issuer-allow-hosts` | empty (any non-restricted host) | If set, only these hosts or `*.suffix` patterns can be issuers |
| `--workload-identity-issuer-deny-hosts` | empty | Hosts or `*.suffix` patterns refused as issuers |

Always refused regardless of flags: loopback, link-local, unspecified and multicast addresses, instance-metadata addresses, and issuers equal to an operator-configured issuer. Startup fails with a specific message on malformed values.

Metrics: see R12 in [research.md](../research.md).
