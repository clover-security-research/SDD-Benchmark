# Data Model: Image Signature & Attestation Verification Policy

Persisted entities are API objects in `admissionregistration.k8s.io/v1alpha1`. Runtime entities exist only in kube-apiserver memory. Field-level contracts (types, defaults, validation messages) are in [contracts/api-types.md](./contracts/api-types.md); this document covers structure, relationships and rules. Research references (R*n*) point to [research.md](./research.md).

## Persisted entities

### ImageVerificationPolicy (cluster-scoped)

| Field | Type | Notes |
|---|---|---|
| `spec.matchImages` | list of string, 1..64 | Image patterns (R7). Required. |
| `spec.matchConstraints` | object, optional | `namespaceSelector`, `objectSelector` (label selectors). Absent = all Pods in all non-exempt namespaces. |
| `spec.trust` | union, required | Exactly one of `keys`, `keyless`. |
| `spec.trust.keys.publicKeys` | list of `{name?, pem}` 0..16 | Inline trusted keys. Must be non-empty when `paramKind` is absent. |
| `spec.trust.keyless.identities` | list of `{issuer, subject}` 1..64 | `issuer` exact; `subject` pattern, `*` = any run of characters, whole-string match. |
| `spec.trust.keyless.trustRootRef` | `{name}` optional | Names a `ClusterImageTrustBundle`. |
| `spec.attestations` | list 0..16 | Each: `predicateType` (required, unique), `conditions[]` of `{expression, message?}` (0..16). |
| `spec.validationActions` | set of `Enforce`/`Warn`/`Audit` | Required, non-empty; `Enforce`+`Warn` not allowed together. |
| `spec.failurePolicy` | `Fail`/`Ignore` | Default `Ignore`. Applies to availability failures only. |
| `spec.paramKind` | `{apiVersion, kind}` optional | One of `ClusterImageTrustBundle`, `ImageTrustBundle`, `v1 ConfigMap`. Absent = no parameters accepted. |
| `spec.namespacedBindingParams` | `Forbidden`/`Allowed` | Default `Forbidden`. Requires `paramKind` when `Allowed`. |

`metadata.generation` increments on spec change and is the "policy version" in cache identity.

### ImageVerificationPolicyBinding (namespaced)

| Field | Type | Notes |
|---|---|---|
| `spec.policyName` | string, required | Name of an `ImageVerificationPolicy`. |
| `spec.matchResources.objectSelector` | label selector, optional | Narrows to Pods in the binding's own namespace. No namespace selection exists on this kind (FR-011). |
| `spec.paramRef` | `{name, namespace?, parameterNotFoundAction}` optional | `namespace`, if set, must equal `metadata.namespace`. `parameterNotFoundAction` default `Deny`. |

Carries no actions, failure policy, patterns, attestations or trust mode (FR-005).

### ClusterImageVerificationPolicyBinding (cluster-scoped) — the operator activation (FR-013)

| Field | Type | Notes |
|---|---|---|
| `spec.policyName` | string, required | |
| `spec.namespaces` | union, required | Exactly one of `all: true`, `names: [...]` (1..256), `selector: <labelSelector>`; optional `excludedNames: [...]` with `all` or `selector`. |
| `spec.matchResources.objectSelector` | label selector, optional | |
| `spec.paramRef` | `{name, namespace?, parameterNotFoundAction}` optional | `namespace` is required at evaluation when the policy's `paramKind` is namespaced (R10). |

### ImageTrustBundle (namespaced) / ClusterImageTrustBundle (cluster-scoped)

Same spec type. The namespaced form is tenant-authored and treated as untrusted input.

| Field | Type | Notes |
|---|---|---|
| `spec.publicKeys` | list of `{name?, pem}` 0..16 | PEM `PUBLIC KEY` blocks. |
| `spec.trustRoot` | object, optional | |
| `spec.trustRoot.transparencyLogURL` | https URL, optional | |
| `spec.trustRoot.certificateAuthorityURL` | https URL, optional | |
| `spec.trustRoot.metadataMirror` | `{url, root}` optional | TUF repository URL and its initial root metadata. |
| `spec.trustRoot.rootCertificates` | PEM string, optional | One or more certificates; roots and intermediates. |
| `spec.trustRoot.transparencyLogPublicKeys` | list of PEM, 0..8 | Added in planning (R8). |

At least one of `publicKeys`, `trustRoot` must be set. Object size bounded (bundle ≤ 256 KiB of PEM in total).

### ConfigMap as parameter object (existing kind)

`data.publicKeys`: concatenated PEM public keys. Supplies keys only, never a trust root.

### Namespace (existing kind, one new reserved annotation)

`image-verification.k8s.io/skip: "true"` — exemption marker (FR-043). Writes to this key are authorized separately (R9).

## Relationships

```text
ClusterImageVerificationPolicyBinding ─┐
                                       ├─ policyName ──▶ ImageVerificationPolicy ── trustRootRef ──▶ ClusterImageTrustBundle
ImageVerificationPolicyBinding ────────┘                        │
        │                                                       └─ paramKind (declares which kind a paramRef may resolve to)
        └─ paramRef ──▶ ImageTrustBundle | ConfigMap (own namespace only) | ClusterImageTrustBundle

Pod ── namespace ──▶ Namespace (exemption annotation, labels for selectors)
Pod ── imagePullSecrets / serviceAccountName ──▶ Secret, ServiceAccount (same namespace only)
```

References are by name and are not enforced at write time (dangling references are legal and produce write-time warnings, R18).

## Rules derived from requirements

**Applicability of a (policy, binding) pair to a request** — all must hold:

1. Feature gate on; resource is `pods` (CREATE/UPDATE) or `pods/ephemeralcontainers` (UPDATE).
2. Pod namespace is not in the configured `exemptNamespaces` (FR-014) and does not carry the exact exemption annotation (FR-043).
3. Binding selects the Pod: namespaced binding ⇒ same namespace and `objectSelector` matches; cluster binding ⇒ `namespaces` selects the namespace and `objectSelector` matches.
4. `policyName` resolves; the Pod matches the policy's `matchConstraints`.
5. At least one image to verify (all images on create; added/changed images on update) matches a `matchImages` pattern after normalization.

**Trust resolution for a pair**

| Trust mode | Binding has usable `paramRef` | Trusted material |
|---|---|---|
| keys | no | policy inline `publicKeys` |
| keys | yes | param object's keys only; empty ⇒ fail |
| keyless | no | identities from policy; trust root from `trustRootRef`, else configured default |
| keyless | yes, param has `trustRoot` | identities from policy; trust root from param (namespaced: subject to approved endpoints) |
| keyless | yes, param has no `trustRoot` | as "no" row |

"Usable" = policy has `paramKind`; object is of that kind; for a namespaced binding, `namespacedBindingParams` is `Allowed`; namespace rules of R10 hold. An unusable `paramRef` is a verification failure, not a silent fallback.

**Image passes a pair** iff at least one accepted signature exists and every `attestations[]` requirement has at least one accepted attestation satisfying all its conditions (FR-023).

**Request outcome**: admitted iff, for every applicable pair whose policy lists `Enforce`, every in-scope image passed or was `Unavailable` under `failurePolicy: Ignore` (FR-012, FR-024, FR-041).

## Runtime entities (not persisted)

### NormalizedImage

`original` (as written in the Pod), `repository` (`host[:port]/path`), `tag` (may be empty), `digest` (may be empty until resolved), `containerKind` (`container`/`initContainer`/`ephemeralContainer`), `containerName`.

### VerificationOutcome

| Field | Values |
|---|---|
| `result` | `Pass`, `Fail`, `Unavailable` |
| `reason` | closed enum, see [contracts/observability.md](./contracts/observability.md) |
| `digest` | resolved digest, if resolution succeeded |
| `cached` | bool |

### DecisionCacheEntry

Key: SHA-256 of (`repository`, `digest`, policy `UID`, policy `generation`, trust mode, param identity+`UID`+`resourceVersion` or `inline`, trust-root material digest, credential-scope namespace or empty). Value: `Pass` or `Fail`+`reason`, expiry. Never holds `Unavailable`.

State transitions:

```text
(absent) ──verify: Pass/Fail──▶ cached ──TTL elapsed or LRU eviction──▶ (absent)
(absent) ──verify: Unavailable──▶ (absent)
```

### ResolvedTrustRoot

`certificates` (root pool, intermediate pool), `logKeys` (by key ID), `materialDigest`, `fetchedAt`. Keyed by bundle `UID`+`resourceVersion`, or configuration hash for the default. Refreshed hourly; fetch failure with no previous value ⇒ `Unavailable`.

### DecisionRecord (audit annotation payload)

Request-level `outcome` (`allow`, `deny`, `fail-open`, `exempt`) plus one entry per evaluated pair: policy, binding (and its scope), actions, and per image: reference, digest, result, reason. Bounded to 8 KiB.

Request-level outcome derivation: `exempt` if the namespace exemption applied; `deny` if the request is rejected; `fail-open` if admitted and at least one image was `Unavailable` under `Ignore`; otherwise `allow` (including admitted-with-warning; the per-image results carry the failure).

### PluginConfiguration

See [contracts/plugin-configuration.md](./contracts/plugin-configuration.md): `verificationTimeout`, `cacheTTL`, `cacheSize`, `defaultTrustRoot`, `allowedNamespacedTrustEndpoints`, `exemptNamespaces`, `registryCredentialsFile`, `caFile`.
