# Data Model: Image Signature & Attestation Verification Policy

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md) | **YAML examples**: [contracts/api.md](./contracts/api.md)

All API objects are `policy.k8s.io/v1alpha1` with standard `metadata`. None has a status in Alpha. `metadata.generation` increments on every spec change.

## ImageVerificationPolicy (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.images` | []string | Required, 1-64. Valid pattern (research R5). |
| `spec.trust` | Trust | Required. Exactly one member set. |
| `spec.trust.publicKeys.keys` | []PublicKey | 1-16. Unique `name`; `pem` is exactly one supported public key. |
| `spec.trust.keyless.identities` | []Identity | 1-32. |
| `spec.trust.keyless.trustRoot.name` | string | Optional. Names a `ClusterImageTrustBundle`. |
| `spec.trust.fromParams` | empty struct | Delegates keys to the binding's parameter. Requires `paramKind`. |
| `spec.paramKind` | {apiVersion, kind} | Optional. Only `v1` `ConfigMap`, or `policy.k8s.io/v1alpha1` `TrustBundle` or `ClusterImageTrustBundle`. |
| `spec.attestations` | []AttestationRequirement | 0-16. Unique `name`. |
| `spec.attestations[].predicateType` | string | Required. Absolute URI. Not the cosign signature predicate type. |
| `spec.attestations[].expression` | string | Optional; absent means presence is enough. Must compile to `bool`. |
| `spec.attestations[].message` | string | Optional, at most 1024 characters. Shown on failure. |
| `spec.validationActions` | set | Required, non-empty: `Enforce`, `Warn`, `Audit`. `Enforce` with `Warn` is invalid. |
| `spec.failurePolicy` | enum | `Fail` or `Ignore`. Default `Ignore`. |
| `spec.matchConstraints` | {namespaceSelector, objectSelector} | Optional. Default selects everything. |

`paramKind` is limited to three kinds so that a policy cannot expose Secrets to expressions.

**Identity**: `issuer` is an exact `https` URL without wildcards. `subject` is one of:

- **Email**: contains `@` and no `://`. `*` only in the local part, where it never matches `@`.
- **URI**: contains `://`. No wildcard in scheme or host. A final `*` matches everything beneath; elsewhere it matches within one path segment.

A subject that consists only of wildcards is invalid. Certificate values that do not fit either type never match.

**Write warnings**: `Enforce` with `Ignore` (FR-034); additionally, `Ignore` with a wildcard registry host (research R18).

## ClusterImageVerificationPolicyBinding (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.policyName` | string | Required. Immutable. |
| `spec.paramRef.name` / `.selector` | string / LabelSelector | Exactly one, when `paramRef` is set. |
| `spec.paramRef.namespace` | string | Optional. Empty means the Pod's namespace for namespaced kinds. Invalid for cluster-scoped kinds. |
| `spec.paramRef.parameterNotFoundAction` | enum | Required with `paramRef`: `Allow` or `Deny`. |
| `spec.matchResources` | {namespaceSelector, objectSelector} | Optional. Default selects everything. |

Never applies to Pods in `kube-system`, `kube-public` or `kube-node-lease`. The writer must have read access to the referenced parameter, as for `ValidatingAdmissionPolicyBinding`.

## ImageVerificationPolicyBinding (namespaced)

Same fields, with these differences:

- Applies only to Pods in its own namespace, before any selector is considered.
- `paramRef.namespace` must be empty or equal to its own namespace. The field exists so that another value gives an error and is not silently dropped.
- For namespaced kinds, the parameter is always read from the binding's namespace.

Neither binding kind has fields for actions, failure policy or trust. They cannot express an override (FR-005).

## TrustBundle (namespaced)

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys` | []PublicKey | Required, 1-16. |
| `spec.trustRoot` | TrustRoot | Always rejected with "only allowed in ClusterImageTrustBundle". Present so that a tenant gets a clear error (FR-021). |

## ClusterImageTrustBundle (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys` | []PublicKey | 0-16. |
| `spec.trustRoot.inline` | string | Sigstore `trusted_root.json`, at most 512 KiB. Must parse. |
| `spec.trustRoot.tuf` | {url, root} | `https` URL and initial `root.json`. |

At least one of `publicKeys` and `trustRoot`; exactly one of `inline` and `tuf`.

## ConfigMap as a key source

Only `data["publicKeys"]` is read as trust material: 1-16 concatenated PEM public keys. All other entries are visible to expressions as `params.data` but never affect trust. An absent or empty key, or any unparseable block, fails verification.

## Relationships

```text
ImageVerificationPolicy 1 <--- * ClusterImageVerificationPolicyBinding --- * parameter
                        1 <--- * ImageVerificationPolicyBinding        --- * parameter (own namespace)
                        * ---> 0..1 ClusterImageTrustBundle   (keyless trust root)
```

An **invocation** is one (policy, binding, parameter) combination that applies to a Pod. Every invocation must pass for every in-scope image (FR-004).

## Internal types

**Outcome** of one image under one invocation:

| Outcome | Meaning | Cached |
|---|---|---|
| `Pass` | Trust and all attestation requirements met | Yes, TTL |
| `Fail` | Verification failure, with a reason | Yes, at most 30s, except where research R11 says never |
| `Unavailable` | A registry or trust service could not be used | Never |
| `Limited` | A concurrency limit was reached | Never |

`Skipped` applies to a whole request in an exempt namespace. How outcomes become decisions is defined in [contracts/decisions.md](./contracts/decisions.md).

**Cache key**: see research R11.

## Lifecycle

- **Policy change**: new generation, new cache keys, recompiled within about 1s of being observed.
- **Parameter change**: new resourceVersion, new cache keys, effective as soon as the informer sees it.
- **Trust root change**: new content hash, new cache keys.
- **Work already in progress** finishes under the versions it started with, and its result is stored under those versions.
