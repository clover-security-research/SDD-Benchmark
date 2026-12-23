# Data Model: Image Signature and Attestation Verification

This design uses a built-in `imageverification.k8s.io/v1alpha1` API. Field names below are a planning contract and may be refined while defining the versioned API, provided the authority boundaries and decision semantics remain intact.

## ImageVerificationPolicy

Cluster-scoped, administrator-owned policy defining which workloads and images are subject to verification and what constitutes compliance.

| Field | Shape | Validation and behavior |
|---|---|---|
| `metadata.name` | DNS subdomain | Stable policy identifier used in decisions and metrics. |
| `spec.workloadSelector` | Label selector and optional namespace selector | Selects candidate workloads/namespaces. Invalid selectors are rejected. A binding must activate the policy. |
| `spec.imagePatterns` | List of normalized image-reference globs | Must be non-empty. `*` matches within a path component; `**` can span components. Reject malformed registry/repository patterns and duplicate normalized entries. |
| `spec.validationAction` | `Enforce`, `Warn`, or `Audit` | Defaults according to API design (recommend `Enforce` when a policy is explicitly bound); binding cannot override. |
| `spec.failurePolicy` | `Fail` or `Ignore` | Defaults to `Ignore`. Applies only to external availability and timeout errors, never noncompliance. Binding cannot override. |
| `spec.signature` | Key-based and/or keyless trust rules | Requires at least one accepted trust method. Keyless entries require issuer and subject identity; matching is case-sensitive and both fields must match. Trust root is selected explicitly or from operator-configured default `sigstore-public`. |
| `spec.attestations` | Required predicate type and CEL rule list | Every required predicate type must have verified data for each in-scope image; all associated rules must evaluate true. Expressions are type-checked and bounded before storage. |
| `spec.parameterPolicy` | Allowed parameter kind/scope, optional name/namespace constraints, and missing-parameter behavior | Explicitly enables namespace trust parameters. A namespace binding may only resolve ConfigMaps in its own namespace. Cluster-scope parameters are available only where policy permits. Missing references use the policy's explicit `Fail` or `Ignore` behavior (default `Fail`); malformed parameter data fails closed and is surfaced as a configuration error. |
| `metadata.generation` | Server-managed revision | Cache key includes policy UID/generation and referenced parameter UID/resourceVersion; updates invalidate prior decisions. |

## ImageVerificationPolicyBinding

Namespaced resource activating one cluster policy and narrowing its scope. It cannot change policy enforcement or failure behavior.

| Field | Shape | Validation and behavior |
|---|---|---|
| `metadata.namespace` | Namespace | Trust references are constrained to this namespace. |
| `spec.policyName` | Policy name | Must reference an existing policy. Missing/invalid reference is surfaced as configuration error. |
| `spec.workloadSelector` | Optional label selector | Intersected with the policy selector; never broadens policy scope. |
| `spec.parameterRef` | Optional ConfigMap reference | Allowed only by the policy; same-namespace only. Missing references follow configured missing-parameter behavior and are visible in audit. Unauthorized references and malformed parameter data fail closed with an actionable configuration error. |

## Trust parameter ConfigMap

Namespace-scoped and team-maintainable public verification input. Its shape is versioned as part of the feature contract and validated before use.

| Key | Content | Rules |
|---|---|---|
| `keys` | Public key identities/material | Public verification keys only; no private signing material. |
| `identities` | Keyless issuer and subject constraints | Case-sensitive identity patterns. Both issuer and subject must match the same configured entry. |
| `trust-root` | Serialized trusted-root material or approved root reference | Validated against configured trust service/root formats. Only used when policy permits this parameter source. |

ConfigMap `resourceVersion` participates in cache identity. Invalid content is a configuration/verifier error and cannot be treated as successful verification.

## VerificationDecision (internal, not persisted)

One decision per applicable policy and workload admission request.

| Field | Shape | Meaning |
|---|---|---|
| `policyName` / `bindingName` | Names | Policy and activation responsible for the decision. |
| `imageReference` | Original reference | Matched workload image; included in user-facing failure detail and audit annotation subject to annotation size bounds. |
| `resolvedDigest` | Optional canonical digest | Present after tag resolution; digest-pinned input is used directly. |
| `result` | `Compliant`, `NonCompliant`, `AvailabilityFailure`, `FailOpen`, `Exempt`, or `ConfigurationError` | Distinguishes policy failure from external availability and explicit exemption. A missing parameter configured as `Ignore` is recorded as `FailOpen`. |
| `reason` | Bounded diagnostic string/code | Actionable reason without credentials, raw attestation, or private data. |
| `attestationPredicates` | Verified structured predicates, transient | Available to CEL rules only after signature and bundle verification; not returned as an API object. |
| `cacheStatus` | Hit/miss/none, internal | Recorded as metrics; not required in audit payload. |

State flow:

```text
Unmatched / no binding -> no decision required
Matched -> resolve digest -> cache lookup -> retrieve and verify -> policy evaluation
  -> Compliant -> admit
  -> NonCompliant -> Enforce rejects; Warn admits with warning; Audit admits silently
  -> AvailabilityFailure/timeout -> Fail rejects; Ignore admits and records FailOpen
  -> ConfigurationError -> reject with actionable detail; surface to owner
Namespace skip annotation -> Exempt, admit, and audit
```

Each Pod container, init container, and ephemeral container image is considered independently. Only images matching an active policy's patterns are verified. Every applicable policy evaluates; any enforcing rejection rejects the Pod.

## Operator configuration

The apiserver plugin configuration carries the global timeout (default 10 seconds), cache lifetime (default 5 minutes), default keyless trust root (`sigstore-public`), and public/private service endpoint configuration for transparency log and certificate authority, plus optional metadata mirror. Request timeout is also bounded by the admission request context. The Alpha feature gate and admission plugin must both be enabled for evaluation.

