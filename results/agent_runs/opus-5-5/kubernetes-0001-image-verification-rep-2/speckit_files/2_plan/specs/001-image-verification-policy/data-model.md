# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All API kinds are in `admissionregistration.k8s.io/v1alpha1` (R1). Field-level Go/YAML contracts are in [contracts/api-types.md](./contracts/api-types.md); this document covers entities, relationships, validation rules, and state.

## Entity relationship overview

```text
                     ┌─────────────────────────────┐
                     │ ImageVerificationPolicy (C)  │  validationActions, failurePolicy,
                     │                             │  imagePatterns, trust, attestations,
                     │                             │  rules, tenantTrust, exclusions
                     └──────────────▲──────────────┘
                     policyName     │      policyName
        ┌───────────────────────────┴───────────────────────────┐
┌───────┴────────────────────────┐            ┌─────────────────┴─────────────────────┐
│ ImageVerificationPolicyBinding │            │ LocalImageVerificationPolicyBinding (N)│
│ (C) ns+object selector, any ns │            │ objectSelector only; own ns only       │
└───────┬────────────────────────┘            └─────────────────┬─────────────────────┘
        │ trustBundleRef {kind, name, namespace?}               │ trustBundleRef {name}  (same ns, ImageTrustBundle only)
        ▼                                                       ▼
┌──────────────────────────────┐                     ┌───────────────────────────┐
│ ClusterImageTrustBundle (C)  │                     │ ImageTrustBundle (N)       │
│ or ImageTrustBundle (N)      │                     │ keys, identities,          │
└──────────────────────────────┘                     │ trustedRoot (inline|url)   │
                                                     └───────────────────────────┘
(C) = cluster-scoped, (N) = namespaced

Runtime-only (not API objects):
  VerificationResult  — cached per CacheKey
  DecisionRecord      — per admission request, written to audit / warnings
  EffectiveTrust      — policy trust ⊕ bundle trust, resolved trust root
```

---

## 1. ImageVerificationPolicy (cluster-scoped)

| Field | Type | Required | Default | Notes / Validation |
|---|---|---|---|---|
| `spec.imagePatterns` | `[]string` | yes, 1–64 | – | Each normalised at write time (R7). `*` = one segment, `**` = many segments, host wildcard only as leading `*.` label. Reject: empty, bare `*`/`**`, pattern containing `@` or `:tag`, invalid host. FR-005, FR-008 |
| `spec.trust` | `ImageTrust` | yes | – | Exactly one of `keys`, `keyless`. May be empty-list form when trust is supplied entirely by bundles (`trust.fromBundle: Required`). See §6 |
| `spec.attestations` | `[]RequiredAttestation` | no, ≤16 | `[]` | `predicateType` unique, URI syntax. FR-012(b) |
| `spec.rules` | `[]ImageRule` | no, ≤64 | `[]` | `expression` compiles and type-checks in CEL env (R13), cost-estimated under VAP limits; `message` ≤1024 chars. FR-008, FR-013 |
| `spec.validationActions` | `[]ValidationAction` | yes, 1–3 | – | Set of `Enforce`, `Warn`, `Audit`; unique; `Enforce`+`Warn` not both (same as VAP binding rule). FR-007 |
| `spec.failurePolicy` | `Fail \| Ignore` | no | `Fail` | Defaulted. FR-023, D3 |
| `spec.matchConstraints.namespaceSelector` | `LabelSelector` | no | match all | Valid label selector |
| `spec.matchConstraints.objectSelector` | `LabelSelector` | no | match all | Valid label selector |
| `spec.excludedNamespaces` | `[]string` | no, ≤256 | `[]` | DNS-1123 labels; break-glass (FR-024, FR-025) |
| `spec.tenantTrust` | `Forbid \| Allow` | no | `Forbid` | Whether `LocalImageVerificationPolicyBinding` may set `trustBundleRef` (FR-019, D6) |
| `spec.honorNamespaceSkipAnnotation` | `bool` | no | `false` | D4 |
| `status.observedGeneration` | `int64` | – | – | Reserved; no status controller in Alpha |

**Resource scope**: implicitly `pods` (CREATE, UPDATE) and `pods/ephemeralcontainers` (UPDATE). Not configurable in Alpha (R14).

## 2. ImageVerificationPolicyBinding (cluster-scoped)

| Field | Type | Required | Notes / Validation |
|---|---|---|---|
| `spec.policyName` | `string` | yes | DNS subdomain. Dangling reference is allowed at write time; at runtime ⇒ binding ignored (no policy, nothing to enforce) and logged |
| `spec.matchResources.namespaceSelector` | `LabelSelector` | no | Match all if unset |
| `spec.matchResources.objectSelector` | `LabelSelector` | no | |
| `spec.trustBundleRef` | `TrustBundleReference` | no | `kind ∈ {ClusterImageTrustBundle, ImageTrustBundle}`; `namespace` required iff kind is `ImageTrustBundle` |
| `spec.trustBundleRef.notFoundAction` | `Deny \| Allow` | no | Default `Deny` (spec edge case "Parameter object missing"). `Allow` means "pair contributes nothing", never overrides other pairs |

No `validationActions`, no `failurePolicy` (FR-007).

## 3. LocalImageVerificationPolicyBinding (namespaced)

| Field | Type | Required | Notes / Validation |
|---|---|---|---|
| `spec.policyName` | `string` | yes | |
| `spec.matchResources.objectSelector` | `LabelSelector` | no | `namespaceSelector` **forbidden** (field does not exist on this type) |
| `spec.trustBundleRef.name` | `string` | no | Always kind `ImageTrustBundle` in `metadata.namespace`; there is no `kind`/`namespace` field (R3) |
| `spec.trustBundleRef.notFoundAction` | `Deny \| Allow` | no | Default `Deny` |

**Write-time best-effort check**: if the referenced policy exists and `tenantTrust: Forbid` and `trustBundleRef` is set ⇒ reject with `spec.trustBundleRef: Forbidden: policy "<p>" does not permit namespace-supplied trust (spec.tenantTrust=Forbid)`. Runtime is authoritative (§9).

## 4. ClusterImageTrustBundle (cluster) / ImageTrustBundle (namespaced)

Same spec schema.

| Field | Type | Notes / Validation |
|---|---|---|
| `spec.keys[]` | `{name, publicKeyPEM}` | ≤32; PEM `PUBLIC KEY` parses as ECDSA P-256/P-384, Ed25519, or RSA ≥2048. `name` unique |
| `spec.identities[]` | `{issuer, subject}` | ≤32; issuer HTTPS URL, exact match; subject grammar R7; bare-wildcard rejected (FR-017) |
| `spec.trustedRoot.inline` | `string` | Sigstore TrustedRoot JSON, ≤1 MiB total object; parses; at least one CA and one tlog key |
| `spec.trustedRoot.url` | `string` | `https://` only, no userinfo, no fragment. Namespaced bundles additionally checked against operator allow-list at runtime (FR-030) |
| `metadata.generation` | `int64` | Set to 1 on create, incremented when `spec` changes (strategy `PrepareForUpdate`) — used in cache key (R11) |

`trustedRoot.inline` and `trustedRoot.url` are mutually exclusive.

## 5. Shared value types

- **RequiredAttestation**: `{predicateType string}` — e.g. `https://slsa.dev/provenance/v1`, `https://spdx.dev/Document`.
- **ImageRule**: `{name string, expression string, message string, messageExpression string}` (same semantics as VAP `Validation`).
- **ImageValidationAction**: `Enforce | Warn | Audit`. A new enum rather than reusing VAP's `ValidationAction` (`Deny | Warn | Audit`), because the spec and PRD name the blocking action `Enforce`. Semantics are otherwise identical.

## 6. ImageTrust and EffectiveTrust

`ImageTrust`:

| Field | Notes |
|---|---|
| `keys[]` | Inline public keys (same schema as bundle keys) |
| `keyless.identities[]` | `{issuer, subject}` |
| `keyless.trustedRootRef` | Optional `{name}` of a `ClusterImageTrustBundle`; unset ⇒ API server default trust root (FR-018) |
| `fromBundle` | `None \| Additional \| Required`. `None` (default): bundle trust ignored. `Additional`: bundle keys/identities are added as acceptable signers (bundles may only *widen* acceptable signers within this pair; they cannot relax another pair, FR-006). `Required`: policy declares no inline signers; all signers come from the bundle; a binding without a resolvable bundle is misconfigured |

`keys` and `keyless` are mutually exclusive on the policy (a pair is either key-based or keyless). Bundle contents of the other mode are ignored with a warning annotation.

**Trust-root pairing**: signers are always verified against the root they were declared with. Policy inline identities use the policy's root (`keyless.trustedRootRef` or the API server default). Bundle identities use the bundle's `trustedRoot` if set, otherwise the policy's root. A tenant bundle therefore can never change the root used to check the operator's identities.

**EffectiveTrust** (runtime): `{mode, keys[], identities[]{issuer, subject, trustRootID}, trustRoots{id=sha256 → doc}}` computed per (policy generation, binding generation, bundle generation, trust-root id). It is the unit fed to the verifier.

## 7. VerificationResult (runtime, cached)

| Field | Notes |
|---|---|
| `key` | `CacheKey{digest, policyUID, policyGen, bindingKind, bindingUID, bindingGen, bundleKind, bundleUID, bundleGen, trustRootID}` — every field required to be set (zero values explicit, e.g. `bundleUID=""` when no bundle) |
| `outcome` | `Verified \| NotVerified \| Unavailable` |
| `reason` | Enumerated reason code + short human text (no remote body echo, FR-029) |
| `signers` | Verified signer summaries (for CEL `signatures`) |
| `attestations` | Verified, digest-bound predicates (for CEL) |
| `expiresAt` | `Verified/NotVerified`: now + `cacheTTL`; `Unavailable`: now + min(10s, cacheTTL) |

Rule (CEL) evaluation is **not** cached: it depends on `object`/`namespaceObject`, and is cheap.

**State transitions per image per pair**:

```text
            ┌──────────┐ in-scope? no ──────────────────────────────▶ (no record)
 request ──▶│  Match   │
            └────┬─────┘ yes
                 ▼
          tag-only & Enforce? ── yes ─▶ Denied(NotPinned)
                 │ no
                 ▼
          cache lookup ── hit Verified/NotVerified ─▶ RuleEval
                 │      ── hit Unavailable ─▶ FailurePolicy
                 │ miss
                 ▼
          Resolve(tag→digest, Warn/Audit only) ─▶ Fetch ─▶ Verify
                 │ infra error / limit / timeout ─▶ Unavailable ─▶ FailurePolicy
                 ▼
          Verified | NotVerified ─▶ cache store ─▶ RuleEval
                                                     │
          RuleEval: NotVerified ─▶ Fail ; Verified ─▶ all rules true? Pass : Fail
          FailurePolicy: Fail ─▶ Fail(Unavailable) ; Ignore ─▶ FailOpen
```

Pair outcome = worst image outcome. Then per policy actions: `Fail` → Enforce: deny; Warn: warning; Audit: annotation only.

## 8. DecisionRecord (runtime, audit/warning)

One element per evaluated pair (see [contracts/audit-and-metrics.md](./contracts/audit-and-metrics.md)):

`{policy, binding{kind, namespace?, name}, actions[], images[{reference, digest, pinned, result, reason}], outcome: allow|deny|warn|audit-fail|fail-open|exempt, reason}`

## 9. Misconfiguration states (runtime)

| Condition | Pair outcome |
|---|---|
| Policy referenced by binding does not exist | Pair skipped (nothing to evaluate); logged at V(2) |
| Local binding sets `trustBundleRef` but policy `tenantTrust: Forbid` | `BindingMisconfigured` ⇒ treated as `Fail` (deny under Enforce) in that namespace only |
| `trustBundleRef` not found, `notFoundAction: Deny` | `TrustBundleNotFound` ⇒ `Fail` |
| `trustBundleRef` not found, `notFoundAction: Allow` and `fromBundle != Required` | Policy inline trust used alone |
| `fromBundle: Required` and no bundle | `BindingMisconfigured` ⇒ `Fail` |
| Namespaced bundle `trustedRoot.url` not on allow-list | `TrustRootURLNotAllowed` ⇒ `Fail` (not infra; failurePolicy does not apply, so Ignore cannot be used to bypass) |
| Trust-root URL fetch fails | `Unavailable` ⇒ failurePolicy |

## 10. API server configuration (not an API object)

`ImageVerificationConfiguration` (admission plugin config, `imageverification.admission.k8s.io/v1alpha1`) — see [contracts/admission-configuration.md](./contracts/admission-configuration.md). Fields: `verificationTimeout`, `cacheTTL`, `cacheSize`, `defaultTrustRoot`, `egress{allowedInternalCIDRs, allowedTrustRootURLPrefixes, useEnvironmentProxy, registryCABundleFile}`, `registryCredentials[]{hosts, dockerConfigFile}`, `limits{...}`, `concurrency{perRequest, global}`.
