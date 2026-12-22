# Contract: `AuthenticationConfiguration.workloadIdentityFederation`

The operator-owned policy (FR-012, FR-026, FR-037, FR-010 grants). It's added to the existing structured authentication config file (`--authentication-config`) in `apiserver.config.k8s.io` internal, `v1alpha1`, `v1beta1` and `v1` (`staging/src/k8s.io/apiserver/pkg/apis/apiserver/{,v1alpha1,v1beta1,v1}/types.go`). Validation lives in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`. Rationale: [../research.md#r5](../research.md).

- Gate off → the field must be absent (`Forbidden: requires the WorkloadIdentityFederation feature gate`).
- Gate on, field absent → defaults apply.
- Reloadable: picked up by the existing file-watch reload. Invalid reloads are rejected and the last good config stays (existing behaviour and metrics).

## Schema

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt: []                       # unchanged
workloadIdentityFederation:
  # Max WorkloadIdentityFederation objects per namespace. Default 50. Range 1–1000.
  maxFederationsPerNamespace: 50
  # Max lifetime of a cached successful federated authentication for one exact token.
  # Entries also end at the token's exp and on any dependency change. Default 10s. Range 0–5m (0 disables caching).
  cacheTTL: 10s
  issuerNetworkPolicy:
    # Additional destination ranges federation fetches may reach, on top of public
    # addresses. Applied to the resolved IP of every connection, including redirect hops.
    allowedCIDRs:
    - 10.20.0.0/16              # e.g. build cluster's issuer
    # Hosts or DNS suffixes allowed when the destination IP can't be checked locally
    # (hosts ending in .svc / .svc.cluster.local, which go through the egress selector "cluster" dialer).
    allowedHostSuffixes:
    - .dex.svc.cluster.local
  groupPrefixGrants:
  - prefix: "oidc:"             # non-empty, ends with ":", never "system:*" or "wif:*"
    namespaces:                 # explicit names only (no selectors)
    - brightline-video
```

Go (internal) shape:

```go
type WorkloadIdentityFederationConfig struct {
	MaxFederationsPerNamespace *int32
	CacheTTL                   *metav1.Duration
	IssuerNetworkPolicy        WorkloadIdentityFederationNetworkPolicy
	GroupPrefixGrants          []WorkloadIdentityFederationGroupPrefixGrant
}
type WorkloadIdentityFederationNetworkPolicy struct {
	AllowedCIDRs        []string
	AllowedHostSuffixes []string
}
type WorkloadIdentityFederationGroupPrefixGrant struct {
	Prefix     string
	Namespaces []string
}
// AuthenticationConfiguration gains:
//   WorkloadIdentityFederation *WorkloadIdentityFederationConfig
```

## Semantics

| Knob | Effect on change |
|------|------------------|
| `maxFederationsPerNamespace` | New creates only. Existing objects over the limit stay and keep working. |
| `cacheTTL` | New cache entries. Existing entries still expire at their own deadline (≤ old TTL). |
| `issuerNetworkPolicy` | Applies to the next connection. Narrowing triggers an immediate re-fetch of all issuer configurations, so newly blocked ones go `IssuerReady=False` / `DestinationNotPermitted` and their keys are dropped, and authentication through them stops. |
| `groupPrefixGrants` | Runtime: every authentication checks mapped groups against the current grants, so a revocation takes effect immediately on that API server. Static prefixes in existing objects aren't re-validated on reload. They fail at runtime and show `ClaimMappingValid=False`. |
