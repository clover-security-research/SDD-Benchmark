# Data Model

All types live in `admissionregistration.k8s.io/v1alpha1` (internal copies in `pkg/apis/admissionregistration`). They are served only when the `ImageVerificationPolicy` gate is on. Field-level wire shapes are in [contracts/api-types.md](contracts/api-types.md).

## ImageVerificationPolicy (cluster-scoped)

| Field | Notes |
|-------|-------|
| `spec.matchConstraints` | `MatchResources`, reused. Restricts to `pods` and `pods/ephemeralcontainers`. Anything else is rejected. |
| `spec.imagePatterns[]` | Anchored globs over the normalized reference. At least one is required. |
| `spec.trust` | Exactly one of `key` or `keyless`, plus `allowNamespaceSuppliedTrust` (default false). |
| `spec.trust.key` | `inline[]` PEM public keys, and/or `fromParams: true`. |
| `spec.trust.keyless` | `identities[]` of `{issuer, subjectPattern}`, and an optional `trustBundleRef` to a `ClusterImageTrustBundle`. The default is the built-in or flag-supplied root. |
| `spec.attestations[]` | `{name, predicateType, expression}`. The expression is CEL over `attestation` and `image`. |
| `spec.paramKind` | `ParamKind`, reused. Allowed kinds: `ConfigMap`, `ImageTrustBundle`, `ClusterImageTrustBundle`. |
| `spec.validationActions[]` | `Enforce`, `Warn`, `Audit`. This is the only place actions are defined (FR-008). |
| `spec.failurePolicy` | `Fail` or `Ignore`. Defaulted from the actions (FR-024). |
| `status.conditions[]` | Policy acceptance and `Ready`. |

Validation (FR-014, FR-015):
- Reject unknown actions.
- Require exactly one of key or keyless.
- Parse PEM.
- Compile CEL with the cost budget.
- Validate glob syntax.
- Reject all-wildcard subject patterns and wildcards in a URL host.
- Reject an exact-subject list entry with an empty issuer.

## ImageVerificationPolicyBinding (namespaced)

| Field | Notes |
|-------|-------|
| `spec.policyName` | Required. |
| `spec.matchResources` | Narrowing `object` selector only. It cannot widen scope, and a `namespaceSelector` is rejected because the binding is already namespace-bound. |
| `spec.paramRef` | `{name, parameterNotFoundAction}`, or `{selector}`. The namespace is not settable and is forced to the binding's own. |

It has no action or failure fields, by design.

## ClusterImageVerificationPolicyBinding (cluster-scoped)

Same as above, plus `matchResources.namespaceSelector`, an optional `paramRef.namespace`, and the right to reference `ClusterImageTrustBundle`. This is the operator-owned all-namespaces activation (FR-003).

## ImageTrustBundle (namespaced)

`spec.keys[]` (PEM public keys) and `spec.identities[]` (`{issuer, subjectPattern}`). No endpoint, certificate or mirror fields exist in the schema (FR-016).

## ClusterImageTrustBundle (cluster-scoped)

`ImageTrustBundle` fields plus `spec.trustRoot`:
- `certificateAuthorities[]` (PEM)
- `transparencyLogs[]` (`url`, public key)
- `registryEndpoints[]` (`host`, optional mirror)
- `metadataMirror`

## Runtime (not persisted)

| Entity | Fields | Rules |
|--------|--------|-------|
| `ImageRef` | raw, normalized, host, digest?, tag? | Tag-only plus `Enforce` is rejected before any I/O. |
| `ResolvedBinding` | binding, params (content hashes), tenantScoped | Tenant-scoped only if the policy allows it. |
| `VerificationInput` | digest, policy, binding, trust material, attestation rules | Hashed into the cache key. |
| `VerificationDecision` | result (`Allowed`, `Denied`, `Indeterminate`), reason, digest, expiry | Only `Allowed` and `Denied` are cached. `Indeterminate` flows to `failurePolicy`. |

State transitions: `Pending` → `Resolved` → `Verified` or `Denied`, or `Indeterminate` → `Fail` (deny) or `Ignore` (admit, fail-open annotation). `Indeterminate` is never cached.

## Relationships

- A policy has 0..n bindings (namespaced or cluster).
- A binding has 0..1 param object.
- A policy can reference one `ClusterImageTrustBundle`.
- Conjunction: Pod admitted iff every (policy, binding) pair that applies passes, or fails only in non-enforcing actions.
