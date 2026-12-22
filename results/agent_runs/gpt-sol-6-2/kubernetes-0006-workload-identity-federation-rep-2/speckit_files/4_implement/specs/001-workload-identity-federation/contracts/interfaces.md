# Interface contract

## Resource API

Serve `authentication.k8s.io/v1alpha1`, kind `WorkloadIdentityFederation`, plural `workloadidentityfederations`, short name `wif`. Gate serving and authenticating on the alpha feature gate and resource availability. Use the standard namespace collection and resource URLs, watch/list, and a system-writable `/status`. Serve ordinary Kubernetes API errors, including field errors for invalid configuration and Forbidden at the namespace cap.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: main-deployment
  namespace: product
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  serviceAccountRef:
    name: deployer
  subjects:
  - repo:example/product:ref:refs/heads/main
```

See [data model](../data-model.md) for matching, defaults and status fields. Condition messages report discovery/JWKS stage, sanitized URL and HTTP or dial/TLS reason. Omit response diagnostics by default. Allow explicitly approved, redacted diagnostics up to 1 KiB.

## Consent and rebind

- `PUT /api/v1/namespaces/{namespace}/serviceaccounts/{name}/federationapproval` accepts a versioned request with the target UID, target resourceVersion, federation namespace/name/UID and action `Grant` or `Withdraw`. Grant verifies the federation reference targets this account. Withdrawal addresses the recorded UID even if the source is gone. The outcome is idempotent under current preconditions.
- `PUT /apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations/{name}/rebind` accepts a versioned request with federation UID, resourceVersion and expected replacement ServiceAccount UID. Local rebind commits the explicitly named live UID. A fresh grant from the target administrator authorizes foreign replacement. A stale request receives Conflict. Ordinary resource writes cannot set bound UID or protected approval metadata.
- Bootstrap namespace admin gets federation mutations and the two scoped subresource permissions. Admin, edit and view get federation reads. Existing ServiceAccount and RoleBinding permissions are preserved. Status writes require system authorization.

## Token and identity

Use a direct OIDC bearer credential. A valid federation credential needs a trusted signature, exact issuer, verified audience intersection, a valid subject, expiration and issued-at, optional not-before, and passing claim rules and mappings. Use 60 seconds of timestamp skew and enforce token validity on cache hits. Existing request and token authenticators have priority. Evaluate federation candidates oldest first with namespace and name as tie breakers. An unsuccessful candidate cannot publish history.

Successful requests carry the ServiceAccount username `system:serviceaccount:<namespace>:<name>`, its UID, groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`. Mapped groups and extras must be operator-allowed and nonreserved. Deny additional `system:` groups, built-in Kubernetes identity extra keys and reserved extra-key domains. Include `authentication.k8s.io/federation` as `<namespace>/<name>` and `authentication.kubernetes.io/credential-id` as `JTI=<jti>` when supplied. TokenReview validates requested Kubernetes receiver audiences against API audiences independently of issuer-token audience matching. Kubernetes authorizes the resulting identity normally.

## Operator and CLI

- `--feature-gates=WorkloadIdentityFederation=true` enables alpha behavior with the alpha API version enabled through runtime configuration.
- `--workload-identity-federation-config` points to a gate-scoped, versioned YAML policy with federation namespace/name selectors, endpoint host and CIDR scopes, diagnostic disclosure permission and permitted group and extra keys. Default to no approved scopes. Read at startup. Disallow ambiguous overlapping policy rules.
- `--workload-identity-federation-max-per-namespace` defaults to 50. Zero prevents creation. Reject negative values.
- `--workload-identity-federation-cache-ttl` defaults to 15 minutes. Zero disables verification caching. Reject negative values. Trust and token validity can shorten effective lifetime.
- `kubectl create workloadidentityfederation NAME --issuer URL --service-account NAME` accepts repeatable `--subject` and `--audience`, standard create output and dry-run flags, and optional `NAMESPACE/NAME` for the target. Aliases `github` and `gitlab` expand to their specified public HTTPS issuers.
- `kubectl describe wif NAME` reports spec and status. `kubectl auth whoami` reports federation extras.

## Metrics and audit

| Metric | Type and dimensions |
|---|---|
| `apiserver_federation_authentication_total` | Counter by result `success`, `cache_hit`, `no_match`, `invalid`. One result per federation fallback invocation. `cache_hit` is successful reuse of verification. |
| `apiserver_federation_issuer_fetch_total` | Counter by result `success` or `error`, per discovery or JWKS fetch |
| `apiserver_federation_issuer_fetch_duration_seconds` | Histogram with the same result values |
| `apiserver_federation_cache_entries` | Gauge of verification entries on the serving instance |

Federation writes follow ordinary audit policy. Authenticated requests expose federation attribution and credential ID in audit user extras when present.
