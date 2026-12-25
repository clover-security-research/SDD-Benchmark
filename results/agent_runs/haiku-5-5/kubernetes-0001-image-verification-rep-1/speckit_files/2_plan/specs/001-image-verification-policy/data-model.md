# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-24
**API group**: `imageverification.k8s.io/v1alpha1` (see [research.md R-2](./research.md))

Field names are the proposed JSON names. Final names are settled in the API review for the types in `staging/src/k8s.io/api/imageverification/v1alpha1/`.

## ImageVerificationPolicy (cluster-scoped)

Covers spec entity "Image Verification Policy" and FR-001, FR-010 through FR-020, FR-028.

| Field | Type | Required | Notes |
|---|---|---|---|
| `metadata.name` | string | yes | Referenced by bindings. |
| `spec.matchImages` | []string | yes, at least one | Image reference patterns, for example `registry.helios.internal/*`. Validated (FR-007). |
| `spec.trust.keys` | []PublicKeyRef | no | Inline PEM public keys, or references to a `ImageTrustBundle` / `ClusterImageTrustBundle` (FR-010). |
| `spec.trust.keyless` | KeylessTrust | no | Identity entries plus optional trust-root reference (FR-011, FR-013). |
| `spec.trust.allowNamespaceKeys` | bool | no, default `false` | Opt-in for namespace-supplied keys (FR-015). |
| `spec.attestations` | []AttestationRequirement | no | Each has `predicateType`, optional `expressions` (CEL, FR-016 to FR-018). |
| `spec.validationActions` | []string | yes, at least one | Any combination of `Enforce`, `Warn`, `Audit` (FR-028). |
| `spec.failurePolicy` | string | no, default `Ignore` | `Fail` or `Ignore` (FR-020). |
| `spec.matchConstraints` | MatchResources | no | Resource rules, object and namespace selectors, the same shape as VAP (FR-001). |

Constraints:

- Either `trust.keys` or `trust.keyless` (or both) must be set. A policy with neither is rejected at create (FR-007).
- `keyless.identities[]` requires `issuer` and `subject`. `subject` supports wildcards (FR-012).
- `keyless.trustRootRef` is accepted only if the referenced object is a `ClusterImageTrustBundle` (FR-014). A namespaced reference is rejected with a message naming the field.
- Every `expressions[].expression` must compile with the VAP CEL environment (FR-007, FR-018).

## ImageVerificationBinding (namespaced)

Covers "Image Verification Binding" and FR-002 to FR-004.

| Field | Type | Required | Notes |
|---|---|---|---|
| `metadata.namespace` | string | yes | Scope of the binding. |
| `spec.policyName` | string | yes | Must name an existing active `ImageVerificationPolicy`. A missing policy makes the binding a no-op (spec Edge Cases). |
| `spec.matchResources` | MatchResources | no | Narrows the Pods covered in this namespace. Can only narrow, never widen (FR-004). |
| `spec.paramRef` | ParamRef | no | `name` of an `ImageTrustBundle` in the same namespace. |
| `spec.paramNotFoundAction` | string | no, default `Deny` | `Deny` or `Allow`. Decides what happens when `paramRef` names a missing object. |

Constraints:

- A binding cannot set image patterns, attestations, validation actions, or failure policy. Those fields do not exist on the type, so the schema rejects them (FR-004).
- A `paramRef` is used only if the referenced policy sets `trust.allowNamespaceKeys: true` (FR-015). Otherwise the namespace key is ignored and the audit annotation records `namespaceKeyIgnored: true`.

## ImageTrustBundle (namespaced) and ClusterImageTrustBundle (cluster-scoped)

Covers "Trust Bundle" and FR-041, FR-014.

| Field | Type | Scope | Notes |
|---|---|---|---|
| `spec.publicKeys` | []PEM | both | Trusted public keys. |
| `spec.trustRoot` | TrustRootSpec | cluster only | Optional `tufURL`, `tufRootJSON`, and Rekor and Fulcio endpoints and roots. |

Constraints:

- A namespaced `ImageTrustBundle` with a non-empty `spec.trustRoot` is rejected at create and update (FR-014). Namespace owners can supply keys only.
- Changing a bundle increments its `resourceVersion`, and that version is part of the cache key (R-9).

## Verification Decision (audit annotation, not stored)

Covers "Verification Decision" and FR-033, FR-034.

Written as the audit annotation `image-verification.k8s.io/decision` on the request. Fields:

| Field | Type | Notes |
|---|---|---|
| `policy` | string | Policy name. |
| `images` | []ImageResult | One per in-scope image. |
| `images[].ref` | string | Reference as written in the Pod. |
| `images[].digest` | string | Digest resolved at admission (FR-008). |
| `images[].outcome` | string | `allow`, `deny`, or `failOpen`. |
| `images[].reason` | string | Short reason. Never contains credentials (FR-037). |
| `namespaceSkipped` | bool | True when the namespace skip annotation applied (FR-030). |
| `namespaceKeyIgnored` | bool | True when a namespace key was ignored (FR-015). |

Client warning (FR-029, `Warn` action): one line naming the policy, image, and reason. Example: `image-verification: policy "helios-signed" warn for registry.helios.internal/app:1.4: no trusted signature found`.

## Verification Cache Entry (in-memory)

Covers "Verification Cache Entry" and FR-024 to FR-027.

| Key part | Source |
|---|---|
| `digest` | Resolved digest (or the digest the reference names). |
| `policyVersion` | Policy `metadata.uid` + `metadata.generation`. |
| `bindingVersion` | Binding `metadata.uid` + `metadata.resourceVersion` for each binding that selected the Pod. |
| `trustVersion` | `resourceVersion` of each trust bundle and trust root used. |

Value: `allow` or `deny` with the reason. Expiry: `cacheTTL` after insertion. Not stored: timeouts, fail-open results, expression errors (FR-027, FR-019 says expression errors are never governed by failure policy but are also not cached).

## Relationships

- One `ImageVerificationPolicy` is referenced by zero or more `ImageVerificationBinding` objects, one per namespace (many-to-many across namespaces).
- A binding references at most one `ImageTrustBundle` in its own namespace (`paramRef`).
- A policy references zero or more `ClusterImageTrustBundle` objects through `trust.keys` and `trust.keyless.trustRootRef`.
- A Pod has zero or more in-scope images. Each in-scope image has one decision per applicable policy.

## State transitions

No stateful lifecycle beyond the policy's `validationActions`. A policy moves between actions by update, for example `[Warn, Audit]` to `[Enforce, Warn, Audit]` (US3). Existing Pods are not re-evaluated on such a change (spec Assumptions).
