# Contract: `policy.k8s.io/v1alpha1` API

Served by kube-apiserver only when the `ImageVerificationPolicy` feature gate is on **and**
`--runtime-config=policy.k8s.io/v1alpha1=true`. Field semantics and validation are in
[../data-model.md](../data-model.md).

## Resources

| Resource | Kind | Scope | Subresources | Verbs |
|----------|------|-------|--------------|-------|
| `imageverificationpolicies` | `ImageVerificationPolicy` | Cluster | `status` | standard CRUD + watch; `parameterize` (authorization-only verb, never served) |
| `imageverificationpolicybindings` | `ImageVerificationPolicyBinding` | Namespaced | `status` | standard |
| `clusterimagetrustbundles` | `ClusterImageTrustBundle` | Cluster | — | standard |
| `imagetrustbundles` | `ImageTrustBundle` | Namespaced | — | standard |

Short names: none (avoids clashes). Categories: `api-extensions` for the policy and binding.

## Authorization contract

| Action | Required permission |
|--------|---------------------|
| Create/update a binding with `paramRef` | `get`/`list` on the paramKind resource in the binding's namespace (VAP rule) |
| ...and policy has `allowNamespacedParams: false` | additionally `parameterize` on `policy.k8s.io/imageverificationpolicies/<policyName>` (cluster) |
| Exempt a namespace (FR-031) | `update`/`patch` on `namespaces/<name>` (no new permission; documented) |

Bootstrap RBAC: `admin`/`edit` aggregate get/list/watch/create/update/delete on
`imageverificationpolicybindings` and `imagetrustbundles` in their namespace. `view` gets read access.
No default role grants `parameterize` or write access to cluster-scoped kinds.

## Example objects (YAML)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: helios-internal
spec:
  matchImages: ["registry.helios.internal/**"]
  trust:
    keys:
    - name: build-2026
      pem: |
        -----BEGIN PUBLIC KEY-----
        ...
        -----END PUBLIC KEY-----
  attestations:
  - name: provenance
    predicateType: https://slsa.dev/provenance/v1
    conditions:
    - expression: predicate.runDetails.builder.id.startsWith("https://ci.helios.internal/")
      message: "provenance must come from the internal CI builder"
  validationActions: [Enforce]
  failurePolicy: Fail            # default
  mandatoryNamespaceSelector: {} # all namespaces except control-plane (FR-032)
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: github-keyless
spec:
  matchImages: ["ghcr.io/acme/**"]
  trust:
    keyless:
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/acme/**
      trustRootRef: {name: public-good}   # optional; default per plugin config
  validationActions: [Warn, Audit]
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: team-signed
spec:
  matchImages: ["registry.research.internal/teams/**"]
  trust:
    keys: []                      # key material comes from params
  paramKind: {apiVersion: policy.k8s.io/v1alpha1, kind: ImageTrustBundle}
  allowNamespacedParams: true
  validationActions: [Enforce]
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  name: team-a-keys
  namespace: team-a
spec:
  policyName: team-signed
  paramRef:
    name: team-a-signing
    parameterNotFoundAction: Deny   # default
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageTrustBundle
metadata:
  name: team-a-signing
  namespace: team-a
spec:
  keys:
  - name: team-a-2026
    pem: |
      -----BEGIN PUBLIC KEY-----
      ...
---
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageTrustBundle
metadata:
  name: helios-private-sigstore
spec:
  tuf:
    mirror: https://tuf.sigstore.helios.internal
    rootJSON: |
      {"signed": {...}, "signatures": [...]}
```

When `trust.keys` is empty and no `paramKind` is set, validation rejects the policy with
`spec.trust: Required value: one of keys, keyless, or paramKind must supply trust material`.

## Status contract

```yaml
status:
  observedGeneration: 3
  conditions:
  - type: Ready            # True only if every other condition is True
  - type: CELCompiled      # False → message lists expression paths and compiler errors
  - type: TrustResolved    # False → e.g. 'trustRootRef "x" not found' or 'TUF mirror https://… not in trustEndpointAllowlist'
```

Bindings: `Ready`, `ParamResolved` (`False` with `reason: ParamNotFound | PolicyNotFound | ParamInvalid`).

## Compatibility

- Alpha: no compatibility guarantees. Storage version is `v1alpha1`.
- Disabling the gate stops serving and verification. Stored objects persist (spec, Edge Cases).
