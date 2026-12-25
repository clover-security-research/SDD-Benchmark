# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

API group/version for all stored kinds: `policy.k8s.io/v1alpha1`. None has a `status` in Alpha. Field names are the serialized (JSON) names. Limits are validation maxima.

## Stored API objects

### ImageVerificationPolicy (cluster-scoped)

| Field | Type | Default | Rules |
|---|---|---|---|
| `spec.images` | []string | — | required, 1–64 image patterns (see *Image pattern*) |
| `spec.trust` | Trust | — | required; exactly one member set |
| `spec.trust.publicKeys` | []PublicKey | — | 1–16 |
| `spec.trust.keysFromParams` | {} | — | keys come from the binding's `paramRef` |
| `spec.trust.keyless` | Keyless | — | |
| `spec.trust.keyless.identities` | []Identity | — | 1–32 |
| `spec.trust.keyless.trustRootRef.name` | string | unset → instance default | names a `ClusterImageTrustBundle` that has `keylessTrustRoot` |
| `spec.attestations` | []AttestationRequirement | empty | 0–16; `name` unique |
| `spec.validationActions` | []string | — | required; one of `[Enforce]`, `[Warn]`, `[Audit]`, `[Enforce,Audit]`, `[Warn,Audit]`; `Enforce`+`Warn` rejected |
| `spec.failurePolicy` | string | `Fail` | `Fail` \| `Ignore`; applies only to *unavailable* outcomes |
| `spec.tagPolicy` | string | `Reject` | `Reject` \| `ResolveAtAdmission` |
| `spec.namespaceTrust` | string | `Forbidden` | `Forbidden` \| `Allowed`; `Allowed` requires `trust.keysFromParams` |
| `spec.namespaceSelector` | LabelSelector | all namespaces | upper bound on where any binding can apply the policy |
| `spec.includeControlPlaneNamespaces` | bool | `false` | when false, `kube-system`, `kube-public`, `kube-node-lease` are never in scope |

**PublicKey**: `name` (optional label, DNS-1123), `pem` (required; exactly one PEM `PUBLIC KEY` block; ECDSA P-256/384/521, Ed25519, or RSA ≥ 2048).

**Identity**: `issuer` (required, absolute `https` URL, compared byte-for-byte, no wildcards), `subject` (required pattern; anchored both ends; `*` matches any run of characters except `/`; rejected if it is empty or consists only of wildcards and separators, i.e. would match every identity).

**AttestationRequirement**: `name` (required), `predicateType` (required, URI), `rule` (required CEL, returns bool, ≤ 2 KiB, must compile; variables `attestation`, `image`), `message` (optional static text shown on failure).

Changes to `spec` bump `metadata.generation`, which is part of the cache key.

### ClusterImageVerificationPolicyBinding (cluster-scoped)

| Field | Type | Default | Rules |
|---|---|---|---|
| `spec.policyName` | string | — | required; immutable |
| `spec.namespaceSelector` | LabelSelector | all namespaces | intersected with the policy's scope |
| `spec.paramRef.kind` | string | — | `ClusterImageTrustBundle` \| `TrustBundle` \| `ConfigMap` |
| `spec.paramRef.name` | string | — | required with `paramRef` |
| `spec.paramRef.namespace` | string | Pod's namespace | only for namespaced kinds |
| `spec.paramNotFoundAction` | string | `Deny` | `Deny` \| `Skip`; only with `paramRef` |

No `validationActions`, `failurePolicy`, `tagPolicy` or Pod selector.

### ImageVerificationPolicyBinding (namespaced)

| Field | Type | Default | Rules |
|---|---|---|---|
| `spec.policyName` | string | — | required; immutable |
| `spec.podSelector` | LabelSelector | all Pods in the namespace | narrows this binding only |
| `spec.paramRef.kind` | string | — | same closed set |
| `spec.paramRef.name` | string | — | namespaced kinds resolve in the binding's namespace; there is no namespace field |
| `spec.paramNotFoundAction` | string | `Deny` | `Deny` \| `Skip` |

### ClusterImageTrustBundle (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys` | []PublicKey | 0–64 |
| `spec.keylessTrustRoot.certificateAuthorities[]` | {`certificateChain` (PEM, root last), `validFrom`, `validUntil`?} | 1–8 when the root is set |
| `spec.keylessTrustRoot.transparencyLogs[]` | {`publicKey` (PEM), `validFrom`, `validUntil`?} | 1–8; log ID derived from the key |
| `spec.keylessTrustRoot.ctLogs[]` | same shape | 0–8; when present, embedded SCTs are required and verified |

At least one of `publicKeys` / `keylessTrustRoot` must be set. No endpoint URLs (research R4).

### TrustBundle (namespaced)

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys` | []PublicKey | 1–64 |

The type has no other fields; keyless material cannot be expressed here.

### ConfigMap as parameter (existing core type)

Every `data` value must be one or more PEM `PUBLIC KEY` blocks. No entries, `binaryData`, or any value that fails to parse ⇒ the object yields no usable trust ⇒ verification fails.

## Relationships

```text
ClusterImageVerificationPolicyBinding ──policyName──▶ ImageVerificationPolicy ◀──policyName── ImageVerificationPolicyBinding (ns)
        │ paramRef                                        │ keyless.trustRootRef                      │ paramRef
        ▼                                                 ▼                                           ▼
ClusterImageTrustBundle | TrustBundle/ConfigMap    ClusterImageTrustBundle            ClusterImageTrustBundle | TrustBundle/ConfigMap
  (namespaced kinds: Pod's ns or named ns)           (or instance default file)          (namespaced kinds: binding's ns only)
```

- A policy with no binding does nothing. A binding whose policy is absent does nothing and is reported.
- A Pod is evaluated against the set of **pairs** (policy, binding) where: the policy's namespace scope admits the Pod's namespace; the binding selects the Pod (cluster binding: `namespaceSelector`; namespaced binding: same namespace and `podSelector`); and at least one new image reference in the Pod matches `spec.images`.
- Pairs are independent. Request outcome = AND over pairs; action = most restrictive failing pair.

## Cross-object validation

| Rule | Enforced at | Outcome |
|---|---|---|
| Namespaced `paramRef` kind requires policy `namespaceTrust: Allowed` | binding write (if policy readable) and every evaluation | write rejected; at evaluation: cluster binding ⇒ pair fails `BindingNotPermitted`; namespaced binding ⇒ pair skipped with warning |
| `paramRef` requires policy `trust.keysFromParams`; `keysFromParams` requires `paramRef` | same | same; a `keysFromParams` pair with no `paramRef` fails `TrustUnavailable` |
| Binding author can `get` the referenced parameter object | binding create/update (authorizer) | 403-style validation error |
| Policy absent | binding write | accepted with warning |
| `keyless.trustRootRef` target missing or lacks `keylessTrustRoot` | evaluation | `TrustUnavailable` |
| Parameter object missing | evaluation | `paramNotFoundAction` |
| ConfigMap parameter | binding write | warning: writable by `edit` |

## Runtime (in-memory) entities

### Image reference

| Field | Notes |
|---|---|
| `original` | string exactly as in the Pod; used in messages |
| `host`, `repository` | canonical: lower-case host, default port removed, Docker Hub aliases unified, `library/` added |
| `tag` | may be empty |
| `digest` | may be empty; if set it is what is verified |
| `source` | field path in the Pod (`spec.containers[1].image`, `spec.volumes[0].image.reference`, …) |

Unparseable ⇒ `InvalidReference` under every pair bound to the Pod.

### Image pattern (compiled)

`host-pattern "/" path-pattern`, matched against canonical `host[:port]` and repository path separately and in full. Path: `*` = one segment's characters, `**` = any number of segments. Host: literal, or leading `*.`. The single pattern `*` or `**` = all images. Tag/digest are not part of matching.

### Effective trust

For one pair: either a sorted set of parsed public keys, or (identity entries, resolved trust root). Carries a content digest used in the cache key. Empty ⇒ `TrustUnavailable`.

### Verification decision

| Field | Values |
|---|---|
| `policy`, `binding` | names (`binding` carries namespace when namespaced) |
| `image` | original reference |
| `digest` | the digest verified (empty if none was reached) |
| `byTag` | bool |
| `result` | `Verified` \| `Failed` \| `Unavailable` |
| `reason` | see *Reasons* |
| `failOpen` | true only when `Unavailable` + `failurePolicy: Ignore` |
| `cached` | bool (metrics/log only) |
| `detail` | classified, plugin-authored text (e.g. missing attestation name); never registry-supplied bytes |

### Reasons

| Class | Reasons |
|---|---|
| Definitive (always a failure; cacheable where a digest was reached) | `TagNotAllowed`, `InvalidReference`, `ImageNotFound`, `AccessDenied`, `SignatureNotFound`, `SignatureInvalid`, `IdentityMismatch`, `AttestationMissing`, `AttestationRuleFailed`, `AttestationRuleError`, `LimitExceeded`, `DestinationNotAllowed`, `TrustUnavailable`, `BindingNotPermitted` |
| Unavailable (subject to `failurePolicy`; never cached) | `Timeout`, `RegistryUnavailable` |

### Decision flow for one (pair, image)

```text
parse/normalise ─fail─▶ Failed(InvalidReference)
   │
pattern match ─no─▶ not in scope (no decision)
   │
digest present? ─no─▶ tagPolicy Reject ─▶ Failed(TagNotAllowed)
   │                  tagPolicy ResolveAtAdmission ─▶ resolve once per request ─▶ digest, byTag=true
   │
resolve effective trust ─empty/missing─▶ Failed(TrustUnavailable | per paramNotFoundAction | BindingNotPermitted)
   │
cache lookup ─hit─▶ cached decision
   │ miss
fetch signatures ─▶ verify (≥1 valid under trust, payload bound to digest)
   │
for each attestation requirement: fetch ─▶ keep trusted + digest-bound ─▶ CEL rule (any passes)
   │
Verified | Failed(reason)  ─▶ cache          Unavailable(reason) ─▶ not cached ─▶ failurePolicy
```

### Request outcome

| Any pair Failed, or Unavailable under `Fail` | Policy action | Effect |
|---|---|---|
| yes | `Enforce` | request denied (403) with one message per failing (policy, image) |
| yes | `Warn` | admitted; warning per unique (policy, image, reason) |
| yes | `Audit` only | admitted; audit annotation only |
| Unavailable under `Ignore` | any | admitted; `failOpen: true` in annotation; fail-open counter incremented |
| none | any | admitted |

The audit annotation is written in every row, and for exemptions.

### Cache entry

Key: SHA-256(policy UID ‖ policy generation ‖ effective-trust digest ‖ canonical `host/repository` ‖ image digest ‖ credential scope). Value: decision (`Verified` or definitive `Failed` with reason/detail), expiry. Positive TTL = `cacheTTL`; negative TTL = min(`cacheTTL`, 30s). Credential scope ∈ `anonymous` | `instance` | `ns/<namespace>`.

### Pull credential

`{registryHost (exact, canonical), username/password or identity token, source: Pod | ServiceAccount | Instance}`. Selected by exact host match; presented only to that host (and its permitted token service); never logged.

### Instance configuration

See [contracts/admission-configuration.md](./contracts/admission-configuration.md).
