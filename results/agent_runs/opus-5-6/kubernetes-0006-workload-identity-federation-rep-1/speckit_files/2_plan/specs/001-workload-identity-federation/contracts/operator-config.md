# Contract: Operator settings

## Flags on kube-apiserver

| Flag | Default | Meaning |
|---|---|---|
| `--feature-gates=WorkloadIdentityFederation=true` | off, alpha | Turns the feature on |
| `--runtime-config=authentication.k8s.io/v1alpha1=true` | off | Serves the API; also required |
| `--workload-identity-federation-config` | none | Path to the file below; reloaded without a restart |
| `--workload-identity-federation-max-per-namespace` | 50 | Must be at least 1 |
| `--workload-identity-federation-cache-ttl` | 15m | 0 turns the cache off; must not be negative |

Setting any `--workload-identity-federation-*` flag with the gate off is a startup error.

## File

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: WorkloadIdentityFederationConfiguration
# The cluster's external server URL. Unset: federations must list audiences.
clusterAudience: https://k8s.vantor.example
# Issuer hosts that may resolve to non-public addresses. Port 443 unless given.
allowedIssuerHosts:
- build.internal
- oidc.ci.svc:8443
# What each namespace's federations may assert. Nothing is permitted by default.
claimPermissions:
- namespace: web
  groups: ["oidc:web-*"]
  extraKeys: ["example.com/team"]
# Added to the built-in GitHub Actions and gitlab.com entries.
sharedIssuers:
- url: https://ci.saas.example
  subjectPrefixes: ["org:"]
  delimiter: "/"
```

| Field | Rules |
|---|---|
| `clusterAudience` | `https` URL without user info, query or fragment |
| `allowedIssuerHosts` | Host or `host:port`; no wildcards. Loopback, link-local and metadata addresses are refused at connection time even if listed. |
| `claimPermissions` | One entry per namespace. Groups are exact or a prefix ending in `*`, and must not start with `system:`. |
| `sharedIssuers` | Unique URLs, not a built-in one. At least one prefix; `delimiter` is one character. |

Unknown fields are errors. An invalid file stops startup. On reload it is ignored, logged and counted, and the previous settings remain.

Changing `clusterAudience` changes every default audience, so pipelines using the old value stop working.
