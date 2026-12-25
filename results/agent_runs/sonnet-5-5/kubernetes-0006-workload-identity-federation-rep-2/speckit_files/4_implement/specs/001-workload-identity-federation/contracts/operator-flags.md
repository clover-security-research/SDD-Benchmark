# Contract: kube-apiserver flags (FR-029)

All flags are inert unless `--feature-gates=WorkloadIdentityFederation=true`.

| Flag | Default | Meaning |
|------|---------|---------|
| `--workload-identity-federation-max-per-namespace` | `50` | Max federations per namespace; `0` is rejected at startup |
| `--workload-identity-federation-cache-ttl` | `15m` | Upper bound for derived-result reuse; effective TTL is `min(this, token exp − now)`; `0` disables the cache |
| `--workload-identity-federation-allowed-group-prefixes` | empty | Comma-separated prefixes; mapped groups must start with one. Empty rejects all group mappings. A `system:` entry is rejected at startup |
| `--workload-identity-federation-denied-issuer-cidrs` | empty | Extra CIDRs to refuse, added to the built-in deny set (loopback, link-local, unspecified, cloud metadata) |
| `--workload-identity-federation-allowed-issuer-cidrs` | empty | CIDRs exempted from the built-in deny set (for private-network issuers); cloud metadata addresses can never be exempted |
| `--workload-identity-federation-allow-cluster-services` | `false` | Allow in-cluster Service-name issuer hosts |

Startup validation errors name the flag and the offending value. Flags live in `pkg/kubeapiserver/options/authentication.go` and are validated in its `Validate`.
