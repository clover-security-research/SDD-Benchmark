# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persisted entities are Kubernetes API objects in `policy.k8s.io/v1alpha1` (external types in
`staging/src/k8s.io/api/policy/v1alpha1/types.go`, internal in `pkg/apis/policy/types.go`). In-memory entities live in
`plugin/pkg/admission/imageverification`. Field-level wire format, defaults and full validation messages are in
[contracts/policy.k8s.io-v1alpha1.md](./contracts/policy.k8s.io-v1alpha1.md); this file describes structure,
relationships, validation rules and lifecycle.

## Relationships

```text
                         ┌──────────────────────────────┐
                         │ ImageVerificationPolicy (C)  │── trust.keyless.trustRootRef ──► ClusterImageVerificationTrust (C)
                         │  paramKind ─────────────────────┐                               or reserved "sigstore-public"
                         └──────────▲───────────▲─────────┘ │
                     policyName     │           │ policyName│ (kind ∈ {ClusterImageVerificationTrust, ImageVerificationKeySet})
 ┌──────────────────────────────────┴───┐   ┌───┴──────────────────────────────┐
 │ ClusterImageVerificationPolicyBinding│   │ ImageVerificationPolicyBinding   │
 │ (C) any namespace via selectors      │   │ (N) only Pods in own namespace   │
 └──────────────┬───────────────────────┘   └──────────────┬───────────────────┘
                │ paramRef                                 │ paramRef (namespace == own or empty)
                ▼                                          ▼
   ClusterImageVerificationTrust (C)            ImageVerificationKeySet (N, same namespace)
   or ImageVerificationKeySet (N)               or ClusterImageVerificationTrust (C)
```
(C) cluster-scoped, (N) namespaced. Policy ⟵ 0..n bindings of each kind. Binding → 0..1 param object (or many via
selector, as VAP). Every (policy, binding, param) triple that matches a Pod is evaluated (FR-005).

---

## 1. ImageVerificationPolicy (cluster-scoped, persisted)

| Field | Type | Req | Default | Notes / validation |
|-------|------|-----|---------|--------------------|
| `spec.matchImages` | []string | yes | — | 1..32 patterns. Host part literal (lowercase, optional port ≠ 443) unless `allowRegistryWideScope`. `*` within a segment, `**` ≥1 segments; bare `**` rejected without ack. (FR-009) |
| `spec.allowRegistryWideScope` | bool | no | false | Explicit ack required for wildcard host or bare `**`. |
| `spec.trust` | ImageTrust | yes | — | Exactly one of `keys`, `keyless` (FR-006). |
| `spec.trust.keys.publicKeys` | []PublicKey | cond | [] | May be empty only if `paramKind` is set. |
| `spec.trust.keys.transparencyLog` | enum `Required`/`Skip` | no | `Skip` | `Required` needs `trustRootRef` (log keys come from a trust root). |
| `spec.trust.keys.trustRootRef` | string | no | "" | Only used for `transparencyLog: Required`. |
| `spec.trust.keyless.trustRootRef` | string | no | admission-config `defaultTrustRoot` (`sigstore-public`) | Name of `ClusterImageVerificationTrust` or reserved `sigstore-public`. (FR-016) |
| `spec.trust.keyless.identities` | []KeylessIdentity | yes (keyless) | — | 1..16 entries; `issuer` exact URL (https, non-empty); `subjectPattern` non-empty, anchored, `*` excludes `/ @ :` (FR-015). |
| `spec.attestations` | []AttestationRequirement | no | [] | ≤ 8. `name` DNS-label unique; `predicateType` non-empty URI; `condition` CEL bool, compiles, static cost ≤ limit (FR-006, FR-019). |
| `spec.validationActions` | []enum `Enforce`/`Warn`/`Audit` | yes | — | Non-empty, unique; `Enforce`+`Warn` together rejected (mirrors VAP Deny+Warn). |
| `spec.failurePolicy` | enum `Fail`/`Ignore` | no | `Fail` | Governs only unavailability (FR-026, FR-027). |
| `spec.matchConstraints` | admissionregistration/v1 `MatchResources` | no | resourceRules defaulted to pods CREATE/UPDATE + pods/ephemeralcontainers UPDATE | Only those resources/operations allowed; `namespaceSelector`, `objectSelector`, `excludeResourceRules` permitted (exemptions per FR-010). |
| `spec.paramKind` | `{apiVersion, kind}` | no | nil | Only `policy.k8s.io/v1alpha1` `ClusterImageVerificationTrust` or `ImageVerificationKeySet`. `ImageVerificationKeySet` requires `allowNamespaceKeys: true`. |
| `spec.allowNamespaceKeys` | bool | no | false | Whether keys from namespaced `ImageVerificationKeySet` params are accepted (FR-014). Requires `trust.keys`. |
| `status.conditions` | []metav1.Condition | — | — | Reserved; not written in Alpha. |

**Sub-types**
- `PublicKey`: `name` (DNS label, unique in list), `pem` (PEM `PUBLIC KEY`; ECDSA P-256/P-384, Ed25519, RSA ≥ 2048; ≤ 8 KiB).
- `KeylessIdentity`: `issuer` (string, exact), `subjectPattern` (string).
- `AttestationRequirement`: `name`, `predicateType`, `condition` (optional; absent = presence only).

**State**: no lifecycle states; a spec change bumps `resourceVersion`, which invalidates cache entries (FR-023) and
recompiles the evaluator (US3 scenario 3).

## 2. ClusterImageVerificationPolicyBinding (cluster-scoped, persisted)

| Field | Type | Req | Default | Notes / validation |
|-------|------|-----|---------|--------------------|
| `spec.policyName` | string | yes | — | DNS subdomain. Missing policy at runtime → binding ignored and reported in metrics (no policy = nothing to enforce, same as VAP). |
| `spec.paramRef` | ParamRef | no | nil | `name` xor `selector`; `namespace` allowed (for namespaced param kind; empty → Pod's namespace, as VAP); `parameterNotFoundAction` `Allow`/`Deny`, default `Deny` (spec Edge Case "Missing params"). |
| `spec.matchResources` | `MatchResources` | no | nil | `namespaceSelector`, `objectSelector` only; narrows policy (FR-003). Resource rules rejected (policy owns them). |

No fields for actions, failurePolicy, trust roots or log settings exist on bindings (FR-003 enforced structurally).

## 3. ImageVerificationPolicyBinding (namespaced, persisted)

Same as §2 except:
- Applies only to requests whose namespace equals `metadata.namespace` (FR-002b).
- `spec.paramRef.namespace` must be empty or equal to `metadata.namespace`; otherwise write rejected:
  `spec.paramRef.namespace: Invalid value: "other": namespaced bindings may only reference params in their own namespace "team-a"` (FR-004).
- `spec.matchResources.namespaceSelector` must be empty.
- If the policy exists at write time and has no `paramKind`, a `paramRef` is rejected (R-15).

## 4. ClusterImageVerificationTrust (cluster-scoped, persisted)

| Field | Type | Req | Notes / validation |
|-------|------|-----|--------------------|
| `spec.publicKeys` | []PublicKey | no | as §1. |
| `spec.sigstore` | SigstoreTrustRoot | no | Exactly one of `trustedRootJSON` / `tuf`. |
| `spec.sigstore.trustedRootJSON` | string | — | Sigstore `TrustedRoot` JSON; must parse; ≤ 256 KiB. CA/log/TSA URLs inside must be https. |
| `spec.sigstore.tuf.mirror` | string | — | https URL. |
| `spec.sigstore.tuf.rootJSON` | string | — | Initial TUF root; must parse. |

At least one of `publicKeys`, `sigstore` required. Name `sigstore-public` reserved (rejected). Usable as a policy's
`trustRootRef` (requires `sigstore`) and/or as a cluster-scoped param (keys).

## 5. ImageVerificationKeySet (namespaced, persisted)

| Field | Type | Req | Notes |
|-------|------|-----|-------|
| `spec.publicKeys` | []PublicKey | yes (≥1, ≤16) | Only keys. The type has no trust-root, URL or CA fields (FR-016). Keys are accepted only by policies with `allowNamespaceKeys: true`. |

## 6. Admission configuration — ImageVerificationConfiguration (file, not API-served)

See [contracts/admission-configuration.md](./contracts/admission-configuration.md). Fields: `verificationTimeout`,
`cacheTTL`, `cacheMaxEntries`, `defaultTrustRoot`, `maxInScopeImagesPerPod`, `maxConcurrentVerifications`, `limits`,
`egress.{allowedPrivateCIDRs, deniedCIDRs, allowedRedirectHosts}`, `registries[].{host, caBundleFile, tokenRealmHosts}`,
`registryCredentials[].{dockerConfigFile, hosts}`.

---

## 7. In-memory entities (plugin)

### 7.1 NormalizedImage
`{original string, registry string, repository string, tag string, digest digest.Digest, containerPath string}` —
`containerPath` like `spec.initContainers[0]` for messages. Invariants: `registry` lowercase, no `:443`; Docker Hub forms
collapsed. Parse failure → `VerificationFailed{reason: "unparseable image reference"}`.

### 7.2 PolicyInvocation
`{policy, binding, param (nil|object), bindingScope (Cluster|Namespaced), evaluator}` — one per matching triple.

### 7.3 CacheKey
`{digest, policyUID, policyRV, bindingUID, bindingRV, paramUID, paramRV, trustRootID, credentialScope}` serialized
as a string. `trustRootID` = `sigstore-public@<sha256(trusted_root.json)>` or `<UID>@<RV>[#<tufhash>]` or `-` for keys-only
without log. `credentialScope` ∈ `anonymous` | `apiserver` | `ns/<namespace>`.

### 7.4 VerificationResult
`{outcome: Allowed|Denied, reason string, failedRequirement string, digest, matchedSigner string, expiresAt}`.
Lifecycle: created on completed verification → cached until TTL/LRU eviction. Never created for `Unavailable` outcomes.

### 7.5 EvaluationOutcome (per pair, per image; not cached)
`Allowed` | `Denied(reason)` | `Unavailable(class)` | `FailOpen(class)` (= Unavailable under `Ignore`) |
`NotDigestPinned(resolvedDigest?)` (Enforce → Denied; Warn/Audit → reported).

State transitions for one pair:
```text
          ┌─ out of matchImages ─► skip (no I/O)
image ────┤
          └─ in scope ─► normalize ──fail──► Denied
                          │
                          ├─ tag only ─► resolve digest ──► Enforce: Denied(NotDigestPinned, digest)
                          │                                   Warn/Audit: verify for reporting
                          ▼
                     cache lookup ──hit──► cached Allowed/Denied
                          │ miss (singleflight)
                          ▼
                     fetch (creds in order) ──unavailable──► failurePolicy: Fail → Denied(Unavailable class)
                          │                                                 Ignore → FailOpen (audited, counted, not cached)
                          ▼
                     verify signatures → attestations → CEL ──► Allowed | Denied(reason)  ─► cache
```

### 7.6 DecisionRecord
`{policy, binding, bindingNamespace?, action[], images: [{reference, digest, result, reason}], result: allow|deny|warn|failOpen, failOpenClass?}`;
serialized into the audit annotation and warning text ([contracts/admission-decision.md](./contracts/admission-decision.md)).

Aggregation across pairs: if any pair has `Enforce` and outcome `Denied` → request denied; all `Denied` outcomes for
`Warn` pairs → warnings; all in-scope pairs → audit annotation (FR-005, FR-028, FR-029).
