# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

API group: `imageverification.k8s.io/v1alpha1` (see [research.md](research.md), Decision 1). Field names below are proposals for the KEP and the Go types. Requirement IDs refer to [spec.md](spec.md).

## Entity: ImageVerificationPolicy (cluster-scoped)

| Field | Type | Notes | Source |
|---|---|---|---|
| `metadata` | ObjectMeta | `generation` is the policy version used in cache keys | FR-028 |
| `spec.matchImages` | []string | Glob patterns. `*` stays in one path segment, `**` crosses segments. Compared against the image as written in the Pod. | FR-008 |
| `spec.trust` | TrustSource | Exactly one of `keys` or `keyless`. | FR-012, FR-013 |
| `spec.trust.keys` | KeyTrust | `pem` (inline PEM public keys) and/or `paramRef`, not both empty | FR-012 |
| `spec.trust.keys.allowBindingKeys` | bool | Default `false`. Must be `true` before a binding may supply keys. | FR-016 |
| `spec.trust.keyless` | KeylessTrust | `identities[]` of `{issuer, subject}` and optional `trustRoot` reference | FR-013, FR-014 |
| `spec.trust.keyless.identities[].issuer` | string | Exact match, must be an https URL | FR-014 |
| `spec.trust.keyless.identities[].subject` | string | `*` is a run-of-characters wildcard, including `/` and `@`. The bare value `*` is rejected. | FR-015 |
| `spec.attestations[]` | AttestationRequirement | `predicateType` (required), optional `expressions[]` (CEL) | FR-020, FR-022 |
| `spec.validationActions` | []string | Non-empty subset of `Enforce`, `Warn`, `Audit` | FR-002 |
| `spec.failurePolicy` | string | `Fail` or `Ignore`. Default `Ignore`. | FR-024 |
| `spec.matchConstraints` | MatchResources | Which resources the policy may apply to (default: Pods) | PRD / spec Key Entities |

Validation rules (rejected at create/update):

- `validationActions` empty or outside the allowed set: reject (FR-002).
- Keyless `subject` equal to `*`: reject (FR-015).
- CEL expression fails to compile or refers to a missing field: reject with the field path and the reason (FR-009).
- Identity pattern fails to validate: reject with the field path and the reason (FR-009).
- `trust.keys.paramRef` and `trust.keyless` set together, or neither set: reject.
- Trust-root override in a policy: not a field. Trust roots come only from cluster configuration or a cluster-scoped TrustBundle (FR-017).

## Entity: ImageVerificationPolicyBinding (namespaced)

| Field | Type | Notes | Source |
|---|---|---|---|
| `metadata.namespace` | string | Only Pods in this namespace are checked | FR-003, FR-005 |
| `spec.policyName` | string | Name of a cluster-scoped policy | FR-003 |
| `spec.matchResources` | LabelSelector | Narrows which Pods are checked | FR-003 |
| `spec.paramRef` | ParamReference | Optional. `name` plus optional `namespace`. Empty namespace means cluster scope; a non-empty namespace must equal the binding's own namespace. | FR-018 |
| `spec.parameterNotFoundAction` | string | `Deny` (default) or `Allow` | FR-019 |

Binding has no fields for validation actions, failure policy, or exemption (FR-004, FR-027). Setting any of them is a create/update error.

Validation rules:

- `paramRef.namespace` naming a namespace other than the binding's own: reject (FR-018).
- A binding that references a missing or inactive policy has no effect. The response carries a warning naming the policy (spec edge case).

## Entity: TrustBundle (cluster- or namespace-scoped)

| Field | Type | Notes | Source |
|---|---|---|---|
| `metadata.namespace` | string | Empty for cluster-scoped; set for namespace-scoped | FR-017 |
| `spec.keys` | []PEM string | Public keys | FR-012 |
| `spec.trustRoot` | TrustRootSpec | Endpoints (Rekor, Fulcio, TUF) and root certificates. Allowed only when cluster-scoped. | FR-017 |

Validation rules:

- Namespace-scoped TrustBundle with `spec.trustRoot` set: reject (FR-017, SC-007).
- Keys must parse as PEM public keys: reject otherwise, with the offending index.

Version for cache keys: `metadata.resourceVersion` of each referenced TrustBundle.

## Entity: Trust root (cluster configuration, not an API object)

- Configured by flags at start: `--image-verification-default-trust-root` (default `sigstore-public`), `--image-verification-timeout` (default 10s), `--image-verification-cache-ttl` (default 5m) (FR-042).
- Not editable through the API. Changing it needs an apiserver restart.

## Entity: VerificationDecision (runtime, audit + warning)

Not stored. Produced per (policy, image) pair during one admission.

| Field | Type | Notes |
|---|---|---|
| `policy` | string | Policy name |
| `policyGeneration` | int64 | Policy version used |
| `image` | string | Reference as written in the Pod |
| `digest` | string | Resolved digest; empty only when resolution failed |
| `result` | string | `allow`, `deny`, or `indeterminate` (verification could not complete) |
| `action` | string | `Enforce`, `Warn`, or `Audit`: the action in effect for this decision |
| `reason` | string | Short, with no credential content (FR-033) |
| `failOpen` | bool | True when `indeterminate` + `failurePolicy: Ignore` admitted the Pod |
| `skipped` | string | Set to `namespace-skip-annotation` when the namespace exemption applied (FR-038) |
| `cacheHit` | bool | Whether the decision came from the cache |

Serialized as a JSON array into the audit annotation `image-verification.k8s.io/decision` (see [contracts/audit-and-warnings.md](contracts/audit-and-warnings.md)).

## Entity: Decision cache entry (runtime)

- **Key**: `digest` + `policyUID` + `policyGeneration` + sorted `(trustBundleUID, resourceVersion)` list + `trustRootVersion` (the default trust root setting).
- **Value**: `allow` or `deny` with reason and timestamp.
- **TTL**: `--image-verification-cache-ttl`.
- **Not cached**: `indeterminate` outcomes (FR-030).
- **Size**: bounded LRU. Default size is a decision for the implementation PR and is exposed as a metric (FR-037).
- **Tag references**: The cache key uses the digest resolved on this admission, so tag resolution still hits the registry every time (FR-031).

## Relationships

- Binding `spec.policyName` → ImageVerificationPolicy (by name, cluster-scoped; many bindings per policy).
- Binding `spec.paramRef` → a param object (cluster-scoped or in the binding's namespace).
- Policy `spec.trust.keys.paramRef` → param object that holds keys. A binding may supply that param only when the policy sets `allowBindingKeys: true`; otherwise the binding is rejected (FR-016, spec User Story 4).
- Policy `spec.trust.keyless` → TrustBundle (cluster-scoped) for a non-default trust root, when configured.
- A Pod matches a policy when: the namespace has an active binding for the policy, the binding's `matchResources` selects the Pod, and at least one image of the Pod matches `matchImages`.

## State transitions

- **Policy**: `Warn`/`Audit` → `Enforce` by editing `validationActions`. New cache entries follow the new policy generation, so decisions made before the edit are not reused (spec edge case).
- **Namespace**: skip annotation added or removed. Takes effect on the next admission (namespace lookup is per request from the lister).
- **Image decision**: `indeterminate` → retried on the next admission (not cached).
