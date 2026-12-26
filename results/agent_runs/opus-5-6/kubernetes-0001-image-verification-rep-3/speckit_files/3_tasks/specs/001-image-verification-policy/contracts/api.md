# Contract: `policy.k8s.io/v1alpha1`

Served only with the `ImageVerificationPolicy` gate and `--runtime-config=policy.k8s.io/v1alpha1=true`. Field rules: [data-model.md](../data-model.md).

| Kind | Resource | Scope |
|---|---|---|
| ImageVerificationPolicy | `imageverificationpolicies` | Cluster |
| ImageVerificationPolicyBinding | `imageverificationpolicybindings` | Namespaced |
| ClusterImageVerificationPolicyBinding | `clusterimageverificationpolicybindings` | Cluster |
| ImageTrustBundle | `imagetrustbundles` | Namespaced |
| ClusterImageTrustBundle | `clusterimagetrustbundles` | Cluster |

Verbs: create, get, list, watch, update, patch, delete, deletecollection. No subresources.

## Key-based policy, all namespaces

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: helios-signed}
spec:
  images: ["registry.helios.internal/**"]
  trust:
    keys:
      publicKeys:
      - |
        -----BEGIN PUBLIC KEY-----
        ...
        -----END PUBLIC KEY-----
  attestations:
  - predicateType: https://slsa.dev/provenance/v1
    expression: predicate.runDetails.builder.id == "https://builds.helios.internal"
  validationActions: [Enforce]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata: {name: helios-signed}
spec:
  policyName: helios-signed
  namespaceSelector: {}
```

## Delegated keys

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: team-signed}
spec:
  images: ["registry.umbra.example/**"]
  trust: {keys: {delegation: Namespace}}
  validationActions: [Enforce]
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageTrustBundle
metadata: {name: team-keys, namespace: team-a}
spec: {publicKeys: ["-----BEGIN PUBLIC KEY-----..."]}
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata: {name: team-signed, namespace: team-a}
spec:
  policyName: team-signed
  paramRef: {kind: ImageTrustBundle, name: team-keys}
```

## Keyless

```yaml
spec:
  images: ["ghcr.io/acme/**"]
  trust:
    keyless:
      trustRootName: sigstore-private   # omit for the operator default
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/acme/*
```

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageTrustBundle
metadata: {name: sigstore-private}
spec:
  trustRoot:
    certificateAuthorities:
    - {certificates: "<PEM chain>", validFrom: "2026-01-01T00:00:00Z", url: https://fulcio.example.internal}
    transparencyLogs:
    - {publicKey: "<PEM>", validFrom: "2026-01-01T00:00:00Z", url: https://rekor.example.internal}
```

## Image patterns

- Form `host[:port]/segment[/segment...]`, or exactly `**`. No tag, digest, scheme or empty segment.
- `*` matches zero or more characters within one segment. `**` must be a whole segment and matches one or more segments.
- The first segment must look like a host: contains `.`, `:` or a wildcard, or is `localhost`. `nginx` is rejected with the hint `docker.io/library/nginx`.
- Host is case-insensitive, `:443` is implied, the match covers the whole normalized `host/repository`.
- A host is **literal** if its segment has no wildcard. `registry.example.com/**` is literal; `*.example.com/**` and `**` are not. Literalness of the pattern(s) that matched this image decides private addresses, API-server credentials and `Ignore`.

| Pattern | `r.io/a` | `r.io/a/b` | `evil-r.io/a` |
|---|---|---|---|
| `r.io/*` | yes | no | no |
| `r.io/**` | yes | yes | no |

## Subject patterns (FR-021)

| Accepted | Rejected at creation |
|---|---|
| `*@acme.com` (email identities only) | `*`, empty, `build*@acme.com`, `*@*.com` |
| `https://github.com/acme/*` (URI identities only) | `https://github.com/*`, `https://github.com/acme*`, `https://*/acme/*` |
| Exact email or URI | Anything else containing `*` |

## Expression environment

`predicate` (dynamic, the accepted in-toto predicate) and `params` (dynamic, the parameter object or null), plus the Kubernetes CEL libraries. Must return `bool`. For each required predicate type at least one accepted attestation must evaluate to `true`; an error on one attestation does not prevent another from satisfying it.

## Creation-time warnings

Pattern ending in `/*`; `Enforce` with `Ignore`; cluster binding using `namespaceSelector`; binding to a missing policy; `paramRef` on a non-delegating policy; namespaced binding in a system namespace; delegating policy bound without `paramRef`.
Warnings needing only the object come from the registry strategy, the rest from the admission plugin.

## Permissions

| Role | Change |
|---|---|
| `admin` (via aggregation) | Write on `imageverificationpolicybindings`, `imagetrustbundles` |
| `edit` | None |
| `view` | Read on the same two |
| Cluster-scoped kinds and `imageverificationexemptions` | Not in any default role except `cluster-admin` |

Setting `paramRef` additionally requires `get` on the named object: in the binding's namespace, or in all namespaces for a cluster binding.
