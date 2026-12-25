# Data Model: Image Signature & Attestation Verification Policy

Field-level schema, defaults and limits are in [contracts/api-v1alpha1.md](contracts/api-v1alpha1.md). This document covers relationships, rules that span fields, and in-memory types.

## Relationships

```text
ImageVerificationPolicy (cluster) <--policyName-- ClusterImageVerificationPolicyBinding (cluster)
        |      ^
        |      +-------------policyName--------- ImageVerificationPolicyBinding (namespaced)
        |                                                 |
        | trust.keys / trust.keyless                      | paramRef (same namespace)
        v                                                 v
ClusterImageTrustBundle (cluster)                TrustBundle or ConfigMap (namespaced)
```

A cluster-level binding's `paramRef` resolves in its named namespace or, if none is given, in the Pod's namespace.

## Persisted entities

### ImageVerificationPolicy

| Field | Purpose | Requirements |
|---|---|---|
| `spec.images` | Patterns in scope | FR-011 |
| `spec.trust` | Exactly one of `keys`, `delegatedKeys`, `keyless` | FR-015, FR-016 |
| `spec.attestations` | Required predicate types with optional expression | FR-023 |
| `spec.validations` | Extra expressions over verified data | FR-024 |
| `spec.paramKind` | `ConfigMap` or `TrustBundle` | FR-026 |
| `spec.matchConstraints.namespaceSelector` | Narrows by namespace | FR-007 |
| `spec.validationActions` | `Enforce`, `Warn`, `Audit` | FR-005 |
| `spec.failurePolicy` | `Fail` or `Ignore`, default `Ignore` | FR-040 |

Rules across fields:
- `delegatedKeys` requires `paramKind`. `delegatedKeys.configMapKey` is required for `ConfigMap` and forbidden for `TrustBundle`.
- `Enforce` and `Warn` cannot be combined.
- `Enforce` with `Ignore`, set or defaulted, returns a warning on write (FR-044).
- Every expression must compile. `params` is declared only when `paramKind` is set.

### ImageVerificationPolicyBinding and ClusterImageVerificationPolicyBinding

| Field | Namespaced | Cluster | Notes |
|---|---|---|---|
| `spec.policyName` | yes | yes | Immutable |
| `spec.paramRef.name` or `.selector` | yes | yes | Exactly one |
| `spec.paramRef.namespace` | absent | optional | FR-027 |
| `spec.paramRef.parameterNotFoundAction` | yes | yes | Default `Deny` (FR-029) |
| `spec.objectSelector` | yes | absent | Pod labels are chosen by workload authors |
| `spec.namespaceSelector` | absent | yes | Empty selects all non-system namespaces |
| `spec.systemNamespaces` | absent | yes | Explicit opt-in (FR-047) |

Neither has actions or a failure policy (FR-005). A cluster-level binding with `parameterNotFoundAction: Allow` and no parameter namespace returns a warning, because a namespace owner could then switch the policy off by deleting the parameter.

### TrustBundle and ClusterImageTrustBundle

- `TrustBundle.spec.keys`: named PEM public keys. No other trust fields exist.
- `ClusterImageTrustBundle.spec`: at least one of `keys` and `sigstoreTrustedRoot`; optional `rekorURL`, which requires `sigstoreTrustedRoot`.

### Namespace exemption

The annotation `image-verification.k8s.io/skip`. Only the value `"true"` exempts. Changing any value requires the dedicated permission.

## When a binding applies to a Pod

1. The namespace is not exempt.
2. Namespaced binding: same namespace as the Pod, and `objectSelector` matches. Cluster-level binding: the namespace is listed in `systemNamespaces`, or it is not a system namespace and `namespaceSelector` matches.
3. The policy's `matchConstraints.namespaceSelector` matches.
4. The image matches a pattern in `spec.images`, or cannot be parsed.

Each (image, policy, binding, parameter object) combination that applies is one independent evaluation.

## In-memory entities

### Image reference

`field path`, `original string`, `host` (normalized), `repository`, `tag`, `digest`, `parse error`.

### Verification result

| Field | Values |
|---|---|
| `outcome` | `Failed` (zero value), `Passed`, `Unavailable` |
| `reason` | Fixed list in [contracts/admission.md](contracts/admission.md#reasons) |
| `digest` | Digest evaluated |
| `evidence` | Matching key name or identity, attestation types |
| `access` | `Anonymous`, `Tenant`, `Server`. `Server` triggers message redaction (FR-034) |

Cache key: normalized repository, digest, policy UID and resourceVersion, binding kind, UID and resourceVersion, parameter kind, UID and resourceVersion, trust root identity (bundle UID and resourceVersion, or content hash of the default root), and Pod namespace unless access was anonymous. If the policy has expressions, the original reference is part of the key too, because they can see it.

Lookup tries the anonymous key, then the namespace key. `Unavailable`, refused credentials, not found, and tag resolutions are never stored.

### Evaluation states

```text
collected -> skipped                       exempt, out of scope, or unchanged on update
collected -> Failed                        unparseable, tag-only under Enforce, configuration error
collected -> cached Passed / Failed
collected -> waiting -> verifying -> Passed / Failed / Unavailable
                    \-> Unavailable        limit reached or deadline passed
```

### Request decision

| Outcome | `Enforce` | `Warn` | `Audit` |
|---|---|---|---|
| `Passed` | admit | admit | admit |
| `Failed` | deny | admit and warn | admit |
| `Unavailable`, `Fail` | deny ("could not verify") | admit and warn | admit |
| `Unavailable`, `Ignore` | admit, recorded as fail-open | admit and warn | admit |

Any single deny rejects the request. Every row is audited and counted.
