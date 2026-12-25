# Data Model: Image Signature & Attestation Verification Policy

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Objects are in `admissionregistration.k8s.io/v1alpha1` (research D2). Field names below are the spec-level names; the Go field names follow Kubernetes conventions (camelCase JSON). Validation rules are enforced at write time by `pkg/apis/admissionregistration/validation`, unless marked *admission-time*.

## ImageVerificationPolicy (cluster-scoped)

| Field | Type | Rules | Source |
|---|---|---|---|
| `metadata.name` | string | DNS subdomain | standard |
| `spec.imagePatterns` | []string | Non-empty. Each is a registry/repository glob (`registry.helios.internal/*`). Must not be empty or `*` alone under `Enforce`. | FR-001, FR-004 |
| `spec.activation` | enum `Cluster` \| `Namespaced` | Default `Namespaced`. Controls D1. | FR-001, FR-003, FR-019 |
| `spec.trust.keys` | []ClusterImageTrustBundle reference or inline PEM | Exactly one trust mode: keys or keyless. | FR-010 |
| `spec.trust.keyless.identities` | []{issuer, subject} | Non-empty when keyless. `subject` is a pattern; `*` may cover a path segment or whole organization (`https://github.com/acme/*`, `*@acme.com`). | FR-010, FR-011 |
| `spec.trust.keyless.trustRoot` | TrustRoot | Optional; default is public Sigstore (from apiserver config, D10). | FR-012 |
| `spec.attestations` | []{predicateType, expression} | `expression` is CEL over `predicate` and `identity`, type-checked at write time. | FR-014 |
| `spec.validationActions` | set of `Enforce`, `Warn`, `Audit` | At least one. | FR-001 |
| `spec.failureAction` | enum `Fail` \| `Ignore` | Default `Ignore`. | FR-017 |
| `spec.timeout` | duration | Optional; default from apiserver config (10 s). | FR-018, FR-035 |
| `spec.cacheTTL` | duration | Optional; default from apiserver config (5 min). | FR-021, FR-035 |
| `spec.namespaceTrust` | enum `Forbidden` \| `Allowed` | Default `Forbidden`. `Allowed` lets bindings supply keys or trust roots. | FR-024 |
| `spec.scope` | resource rules and namespace selector | Limits which resources and namespaces the policy may apply to. A binding cannot widen it. | FR-001, FR-003 |
| `status.conditions` | []Condition | Reports acceptance and reason, for example a bad expression at write time. | FR-033 |

## ImageVerificationPolicyBinding (namespaced)

| Field | Type | Rules | Source |
|---|---|---|---|
| `metadata.namespace` | string | Binding applies only to Pods in this namespace. | FR-002 |
| `spec.policyName` | string | Required. Must name a `ImageVerificationPolicy`. A binding to an absent or inactive policy has no effect and status says why. | FR-002, edge case |
| `spec.podSelector` | LabelSelector | Optional narrowing. Ignored for `activation: Cluster` policies (D1). | FR-002, FR-003 |
| `spec.trustBundleName` | string | Optional. Names an `ImageTrustBundle` in this namespace. Honored only when the policy has `namespaceTrust: Allowed`; otherwise status reports refusal. | FR-024, FR-025 |
| `spec.parameterNotFound` | enum `Deny` \| `Allow` | Default `Deny` under `Enforce`. | Assumptions |
| `status.conditions` | []Condition | Reports: policy found, parameter found, namespace trust accepted or refused. | FR-033 |

A binding may never change the policy's `validationActions`, `failureAction`, `imagePatterns`, `attestations` or `scope` (FR-003). These are immutable from the binding side; the API has no such fields on a binding.

## ImageTrustBundle (namespaced) and ClusterImageTrustBundle (cluster-scoped)

Same spec for both kinds.

| Field | Type | Rules | Source |
|---|---|---|---|
| `spec.publicKeys` | []PEM | Each parses as a public key. | FR-010 |
| `spec.trustRoot` | TrustRoot | Optional. | FR-012 |

TrustRoot:

| Field | Type | Rules |
|---|---|---|
| `transparencyLogURL` | URL | HTTPS |
| `certificateAuthorityURL` | URL | HTTPS |
| `mirrorURL` | URL | Optional, HTTPS |
| `rootCertificates` | []PEM | At least one of the endpoints above must be set when `trustRoot` is set. |

Write access: `ClusterImageTrustBundle` needs cluster-scoped RBAC. `ImageTrustBundle` needs namespace RBAC in its own namespace only (FR-023, SC-007).

## Decision record (Pod annotation and audit)

Carried on the Pod as `image-verification.k8s.io/decision` (written in the mutating phase, research D4). Contract in [contracts/decision-annotation-and-audit.md](./contracts/decision-annotation-and-audit.md).

| Field | Type | Notes |
|---|---|---|
| `policy` | string | Policy name |
| `images[]` | object | One entry per in-scope image |
| `images[].reference` | string | As submitted |
| `images[].digest` | string | Resolved digest (FR-007, FR-008) |
| `images[].outcome` | enum `allow` \| `deny` \| `warn` \| `audit` \| `skipped` \| `fail-open` | FR-029 |
| `images[].fromCache` | bool | FR-029 |
| `images[].reason` | string | Short, specific; no registry contents (FR-016) |

## Verification result cache entry (in-memory, per apiserver)

| Field | Type | Notes |
|---|---|---|
| `key` | SHA-256 | Composite, see below |
| `result` | enum `allow` \| `deny` | Only definitive results (FR-020) |
| `expiresAt` | time | Now + TTL (FR-021) |

**Cache key inputs** (FR-013, research D8): image digest; policy name and resourceVersion; binding name and resourceVersion, or empty; resourceVersion of every `ImageTrustBundle` or `ClusterImageTrustBundle` used; effective timeout and trust root; namespace, when namespace-supplied trust is used.

## Relationships

- Policy `1 — N` Binding (by `spec.policyName`; a Binding with no matching policy has no effect).
- Binding `0..1 — 1` ImageTrustBundle (same namespace), only when the policy has `namespaceTrust: Allowed`.
- Policy `0..1 — 1` ClusterImageTrustBundle (by name), for key sets shared across namespaces.
- Pod `1 — N` in-scope images, each evaluated against every active policy that matches its reference (FR-005).
- Decision record `1 — 1` Pod (annotation), `1 — N` audit records (one per image and policy).

## State transitions

**Policy activation.** `Cluster`: active for every non-exempt namespace on creation. `Namespaced`: active in namespace N only after a binding in N references it and its status is accepted.

**Validation action change.** A change to `validationActions` takes effect at the next admission (edge case: each admission is decided against the policy version in effect when it is evaluated). Cached decisions for the old version are not reused because the resourceVersion is part of the key (D8).

**Trust material change.** Changing a key or trust bundle changes its resourceVersion, which invalidates every cache entry that used it (SC-006, per apiserver informer view).

**Namespace exemption.** Adding the skip annotation to a Namespace makes that namespace out of scope immediately; each exempt admission writes an audit annotation (FR-026).
