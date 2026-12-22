# Contract: Operator Configuration and Flags

## kube-apiserver flag

| Flag | Type | Default | Notes |
|---|---|---|---|
| `--workload-identity-federation-config-file` | path | `""` (all defaults) | Valid only with `--feature-gates=WorkloadIdentityFederation=true`. With the gate off, setting it is an error: `--workload-identity-federation-config-file requires the WorkloadIdentityFederation feature gate`. Read once at startup. |

Registered in `pkg/kubeapiserver/options/authentication.go` (`WorkloadIdentityFederationOptions`), validated in `Validate()`, applied in `ToAuthenticationConfig()`.

## Configuration file

`apiserver.config.k8s.io/v1alpha1`, kind `WorkloadIdentityFederationConfiguration`. Types in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/{types.go,v1alpha1/types.go}`, validation in `.../validation`. Strict decoding: unknown fields are errors.

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: WorkloadIdentityFederationConfiguration
maxFederationsPerNamespace: 50        # [1, 10000]
maxTokenLifetime: 24h                 # (0, 168h]
maxIssuers: 200                       # [1, 10000]
maxResultReuseLifetime: 15m           # [0, 1h]; 0 disables evaluation reuse
allowedGroupPrefixes: []              # each non-empty, must not start with "system:"
reservedIssuers: []                   # https URLs; --service-account-issuer values always added
issuerDestinationPolicy:
  allowedNetworks: []                 # CIDRs, e.g. "10.20.0.0/16"
  allowedHosts:                       # exact host or "*.suffix"
  - host: "*.build.vantor.internal"
    allowAnyAddress: true             # skip IP checks for this host (internal DNS)
  allowInClusterServices: false       # *.svc hosts via egress selector "cluster"
```

### Validation messages (examples)

- `allowedGroupPrefixes[0]: Invalid value: "system:ci:": group prefixes must not start with "system:"`
- `issuerDestinationPolicy.allowedNetworks[0]: Invalid value: "10.0.0.0/33": must be a valid CIDR`
- `maxTokenLifetime: Invalid value: "720h": must be greater than 0 and at most 168h`

## Default destination policy

Denied unless allowed: unspecified, loopback, link-local, private (RFC 1918, RFC 4193), CGNAT, multicast, broadcast, NAT64, 6to4, service cluster IP ranges, the API server's advertise address, `*.svc` names. Allowed: everything else over `https`. Details in research R7.

## Operator documentation notes (for the KEP / website)

- Allowing a group prefix lets **every** namespace admin claim any group under that prefix. Choose prefixes that aren't used in cluster-wide RoleBindings.
- Use ResourceQuota `count/workloadidentityfederations.authentication.k8s.io` for a hard per-namespace limit. `maxFederationsPerNamespace` is best-effort under concurrent creates.
- HTTP proxies from the environment aren't used for federation fetches in alpha.
