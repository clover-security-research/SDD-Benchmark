# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Persisted entities are Kubernetes API objects in `policy.k8s.io/v1alpha1` (field-level wire contract in
[contracts/api-policy-v1alpha1.md](./contracts/api-policy-v1alpha1.md)). In-memory entities live inside
the `ImageVerification` admission plugin. Requirement IDs refer to [spec.md](./spec.md).

## Entity overview

```text
                     (cluster)                               (namespace N)
ImageVerificationPolicy ──trust.keyless.trustRootRef──▶ ClusterImageTrustBundle
   │  mandatoryNamespaceSelector ──▶ Namespace labels
   │  paramKind ─────────────────────────────────────────▶ ImageTrustBundle | ConfigMap (in N)
   ▲                                                          ▲
   │ policyName                                                │ paramRef (same namespace only)
ImageVerificationPolicyBinding (in N) ───────────────────────┘

Admission: Pod ─▶ ImageRef[] ─▶ (Policy, TrustSource)[] ─▶ VerificationResult (cache) ─▶ Decision
```

## 1. ImageVerificationPolicy (cluster-scoped, persisted)

| Field | Type | Required / default | Notes |
|-------|------|--------------------|-------|
| `spec.matchImages` | `[]string` | required, 1..32 | Anchored globs (contracts/image-pattern-grammar.md). Cluster-only (FR-007). |
| `spec.trust` | `ImageTrust` | required | Exactly one of `keys` or `keyless`. |
| `spec.trust.keys` | `[]PublicKey{ name, pem }` | 0..16 | Inline PEM (ECDSA P-256/P-384, Ed25519, RSA ≥2048). |
| `spec.trust.keyless.identities` | `[]{issuer, subject}` | required when keyless, 1..32 | `issuer` exact URL. `subject` is an anchored glob, and all-wildcard values are rejected (FR-015). |
| `spec.trust.keyless.trustRootRef` | `*{name}` | optional | Name of a `ClusterImageTrustBundle`. When nil, the apiserver `defaultTrustRoot` applies (FR-019). |
| `spec.attestations` | `[]Attestation{ name, predicateType, conditions[] }` | 0..16 | `conditions[].expression` CEL → bool, `message` optional. |
| `spec.validationActions` | `[]Enum{Enforce,Warn,Audit}` | required, unique | `Enforce`+`Warn` is invalid, matching VAP. |
| `spec.failurePolicy` | `Enum{Fail,Ignore}` | default `Fail` | FR-026. |
| `spec.matchConstraints` | `MatchResources` (VAP shape) | defaulted to Pods CREATE/UPDATE + `pods/ephemeralcontainers` | Resource rules are restricted to `pods` and `pods/ephemeralcontainers`. Validation rejects other resources. |
| `spec.paramKind` | `*{apiVersion, kind}` | optional | Allowed: `policy.k8s.io/v1alpha1 ImageTrustBundle`, `v1 ConfigMap`. |
| `spec.allowNamespacedParams` | `bool` | default `false` | FR-005. |
| `spec.mandatoryNamespaceSelector` | `*metav1.LabelSelector` | optional (nil = no mandatory application) | FR-006. `{}` = all namespaces, except per FR-032. |
| `status.observedGeneration` | `int64` | — | |
| `status.conditions` | `[]metav1.Condition` | — | `Ready`, `CELCompiled`, `TrustResolved` (research R13). |

**Validation rules** (`pkg/apis/policy/validation`):

- Patterns parse under the grammar; a pattern made only of wildcards is rejected for both `matchImages`
  and `subject`.
- `keys[].pem` parses as a supported public key. The PEM is not echoed in errors.
- Every CEL expression compiles to `bool` at the stored compatibility version. Compile errors on create
  are rejected; on version skew they are reported via status.
- `failurePolicy: Ignore` requires an explicit value. Defaulting never yields it.
- Attestation `name` is unique within the policy, and `predicateType` is a URI.
- Sizes are bounded (total spec ≤ 256 KiB by existing request limits; per-list maxima as above).

**State transitions**: `status.conditions[Ready]` goes `Unknown` (created) → `True` | `False` (status
controller) on every generation change or referenced-bundle change.

## 2. ImageVerificationPolicyBinding (namespace-scoped, persisted)

| Field | Type | Required / default | Notes |
|-------|------|--------------------|-------|
| `spec.policyName` | `string` | required, immutable | |
| `spec.matchResources` | `MatchResources` (VAP shape) | optional | `namespaceSelector` is ANDed with `metadata.namespace`, so it can only narrow (FR-002). |
| `spec.paramRef` | `*{name, namespace, selector, parameterNotFoundAction}` | optional | `namespace` is kept for parity with the VAP shape but MUST be empty or equal to `metadata.namespace`; empty resolves in the binding's namespace (FR-004). `parameterNotFoundAction` defaults to `Deny`. |
| `status.observedGeneration`, `status.conditions` | — | — | `Ready`, `ParamResolved`. |

There are deliberately no fields for `validationActions`, `failurePolicy`, `matchImages` or trust (FR-007).

**Write-time checks** (`pkg/registry/policy/imageverificationpolicybinding/authz.go`, strategy):

1. With `paramRef` set, the user needs `get` (named) or `list` (selector) on the resolved `paramKind`
   resource in the binding's namespace (same as the VAP binding authz).
2. With `paramRef` set and the referenced policy's `allowNamespacedParams == false`, the request is
   rejected unless the user is authorized for verb `parameterize` on `imageverificationpolicies` /
   name `<policyName>` (cluster-scoped) (FR-005). Bindings without `paramRef` are always accepted
   because they can only add enforcement.
3. The checks re-run on update when `paramRef` or `policyName` changes.

Validation rejects `paramRef.namespace` values other than empty or the binding's own namespace with
`spec.paramRef.namespace: Invalid value: "team-b": must be empty or equal to the binding's namespace "team-a"`
(US4 scenario 3).

## 3. ClusterImageTrustBundle (cluster-scoped) / ImageTrustBundle (namespace-scoped), persisted

| Field | Type | Notes |
|-------|------|-------|
| `spec.keys` | `[]PublicKey{name, pem}` | 0..64 |
| `spec.trustedRoot` | `string` (JSON, ≤ 1 MiB) | Sigstore `trusted_root.json` (CAs, tlogs, ctlogs, TSAs). |
| `spec.tuf` | `*{mirror: URL, rootJSON: string}` | Alternative to `trustedRoot`, fetched by the background refresher (research R5). |

- At least one of `keys`, `trustedRoot` or `tuf` must be set. `trustedRoot` and `tuf` are mutually exclusive.
- `tuf.mirror` must be `https` (or allowlisted `insecureHTTP`). The mirror is contacted only if it is on
  the operator's `trustEndpointAllowlist` (FR-020). That check happens at use time, not at write time,
  so tenants can't learn the allowlist by probing.
- A `ConfigMap` used as a param is key-only: data keys ending in `.pub` are parsed as PEM public keys.

## 4. ImageRef (in-memory, per admission)

| Field | Source |
|-------|--------|
| `raw` | container `image` string |
| `containerPath` | e.g. `spec.initContainers[1]`, for messages |
| `registry` | normalized host[:port] (lowercase, default port elided) |
| `repository` | normalized path (`library/` added for single-segment Docker Hub) |
| `tag` | optional |
| `digest` | optional, `sha256:<64 hex>`, authoritative when present (FR-011) |
| `pinned` | `digest != ""` |

## 5. EffectiveTrust (in-memory)

Resolution result of `(policy, trustSource)`, where `trustSource ∈ {mandatory, binding <ns>/<name>}`:

- `verifierMaterial`: sigstore-go `root.TrustedMaterial` and/or a public-key verifier set.
- `identities`: keyless policy identities (always from the policy, never from params).
- `endpoints`: TUF mirror(s) in use. Each is checked against the allowlist, and a non-allowlisted
  mirror is a config error (US5 scenario 2).
- `fingerprint`: see §6.
- `notAfter`: earliest expiry among roots in use.

## 6. VerificationResult (in-memory, shared cache)

| Field | Notes |
|-------|-------|
| key | `sha256(digest ‖ policy.UID ‖ policy.Generation ‖ fingerprint)` (FR-022) |
| fingerprint | hash of ordered `(kind, ns, name, UID, resourceVersion)` of every resolved param/bundle, hash of inline trust, TUF root version |
| `outcome` | `Pass` or `Fail(reason)`; only definitive outcomes are stored |
| `signer` | issuer/subject or key name, for audit |
| `expiresAt` | `min(now+TTL, certificate NotAfter, trust root validity end)` (FR-023) |

Never stored: fail-open outcomes, infrastructure errors, results for unpinned references (FR-022).
Eviction: LRU at `cache.maxEntries` (FR-024).

## 7. Decision (in-memory → audit annotation, warnings, metrics)

One entry per `(policy, trustSource)` that applied to the request:

| Field | Values |
|-------|--------|
| `policy` | policy name |
| `binding` | `<namespace>/<name>` or `mandatory` |
| `images` | `[{container, image, digest}]` evaluated (digest present when known) |
| `outcome` | `allow` · `deny` · `warn` · `fail-open` · `skipped-by-exemption` · `unpinned` |
| `reason` | short, secret-free text (contracts/decision-and-observability.md) |
| `actions` | the policy's `validationActions` |

Request outcome: rejected if any entry is `deny` under a policy containing `Enforce`. Otherwise admitted,
with warnings for `Warn` entries.

## 8. ImageVerificationConfiguration (plugin config file, not an API object)

See [contracts/admission-plugin-configuration.md](./contracts/admission-plugin-configuration.md).
Fields: `verificationTimeout`, `cache{ttl,maxEntries}`, `limits{maxReferrers,maxAttestationBytes,maxTotalBytesPerImage}`,
`defaultTrustRoot`, `trustEndpointAllowlist[]`, `registryAllowInternal[]`, `namespaceExemptions{enabled,nonExemptibleNamespaces[]}`,
`instanceCredentials[]`.

## Relationships and invariants

- Binding → Policy: by name, cluster-scoped. If the policy is missing, the binding is inert and status
  reports `Ready=False`.
- Binding → Param: same namespace only, and only if the policy permits it (or the creator holds `parameterize`).
- Policy → ClusterImageTrustBundle: by name. A policy never references a namespaced bundle directly.
- Mandatory application never reads any namespaced object (FR-006).
- Exactly one Decision is produced per applicable pair per request. All pairs must pass for admission
  under `Enforce`.
