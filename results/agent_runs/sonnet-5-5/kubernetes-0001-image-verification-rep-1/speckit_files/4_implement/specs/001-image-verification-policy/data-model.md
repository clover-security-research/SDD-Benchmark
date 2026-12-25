# Data Model: Image Verification Policy

Group/version: `admissionregistration.k8s.io/v1alpha1`. Full field listing: [contracts/api-types.md](contracts/api-types.md).

## ImageVerificationPolicy (cluster)

| Field | Type | Rules |
|-------|------|-------|
| `spec.matchImages[]` | string globs | 1..64; no userinfo; no bare `*`/`**`; `*` in-segment, `**` cross-segment |
| `spec.trust` | union | exactly one of `keys` or `keyless` (FR-012) |
| `spec.trust.keys.inline[]` | PEM strings | parseable public keys; max 32 |
| `spec.trust.keys.parameterKeys` | `Allow`/`Deny` | default `Deny`; only valid with `keys` |
| `spec.trust.keyless.identities[]` | `{issuer, subject}` | issuer exact, absolute https URL; subject glob anchored, never bare `*` |
| `spec.trust.keyless.trustBundleName` | string | optional; names an `ImageVerificationTrustBundle`; empty = cluster default |
| `spec.attestations[]` | `{name, predicateType, expression}` | unique name; CEL compiled and cost-checked; must return bool |
| `spec.validationActions[]` | `Enforce`/`Warn`/`Audit` | non-empty, no duplicates; `Warn` and `Audit` may combine with each other and with `Enforce`, as in ValidatingAdmissionPolicy |
| `spec.failurePolicy` | `Fail`/`Ignore` | default `Fail` |
| `spec.activation` | `Cluster`/`BindingRequired` | default `Cluster` (research R3) |
| `spec.matchConstraints` | resource rules (pods only), `namespaceSelector`, `objectSelector` | resources restricted to pods |

## ImageVerificationPolicyBinding (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.policyName` | string | required; missing policy: binding inactive and reported in status condition (policy still enforced if `Cluster`) |
| `spec.matchResources.objectSelector` | label selector | narrows only, own namespace implicit |
| `spec.paramRef.name` | string | `ImageVerificationKeyBundle` in the binding's namespace; no namespace field |
| `spec.paramRef.parameterNotFoundAction` | `Deny`/`Allow` | default `Deny` |

No action, failure policy or trust-endpoint fields exist on the binding (FR-005).

## ImageVerificationTrustBundle (cluster)

`spec.publicKeys[]` (PEM), `spec.sigstore`: `{fulcioURL, rekorURL, tufMirrorURL, rootCertificates[] (PEM), ctLogKeys[]}`.
Cluster-scoped, so writes need cluster permission (FR-030). URLs must also pass the operator allowlist at use time.

## ImageVerificationKeyBundle (namespaced)

`spec.publicKeys[]` (PEM, max 32). No other fields (FR-015, US3 AC5).

## Verification decision (in memory)

| Field | Notes |
|-------|-------|
| key | SHA-256 of digest + policy UID/resourceVersion + trust fingerprint |
| result | `Pass` or `Fail` (definitive only); evidence summary (reason code, matched identity or key id) |
| attestations | parsed predicates by type, size-capped, kept for CEL re-evaluation |
| expiresAt | now + cache TTL |

Attestation CEL is evaluated per request against cached attestation data, so a policy expression edit
(new resourceVersion) is a new key anyway.

## State and transitions

- Policy/binding/bundle edit: new resourceVersion, old cache entries unreachable, expire by TTL/LRU.
- Per image: `Resolved` → (`Unpinned` | `Verifying`) → `Pass` | `Fail` | `InfraError`.
  `InfraError` + `Fail` policy → deny; + `Ignore` → admit and record fail-open; never cached.
- Per Pod: all in-scope policies must pass; action per policy decides deny, warn or audit-only.
