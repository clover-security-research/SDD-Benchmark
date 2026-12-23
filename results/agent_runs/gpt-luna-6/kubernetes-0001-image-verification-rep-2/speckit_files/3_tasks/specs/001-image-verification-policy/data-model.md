# Data Model: Image Signature and Attestation Verification Policy

## API Resources

### ImageVerificationPolicy

Cluster-scoped cluster-authored policy. It is the authority for verification requirements, validation action, service-failure behavior, and whether namespace trust parameters may contribute.

| Field | Meaning and validation |
|---|---|
| `metadata.name`, `metadata.uid`, `metadata.resourceVersion`, `metadata.generation` | Standard Kubernetes identity and revision fields. Policy revision changes invalidate cache entries. |
| `spec.imagePatterns[]` | Required non-empty list of image reference globs. Registry and repository scope must be explicit. `*` matches within one path component and `**` spans zero or more path components, as defined by the feature spec. Invalid patterns are rejected at write time. |
| `spec.namespaceSelector` | Optional label selector limiting namespaces to which a policy binding may apply. Must be a valid Kubernetes label selector. |
| `spec.workloadSelector` | Optional Pod label selector limiting matched workloads. Must be a valid Kubernetes label selector. |
| `spec.signatureRequirements[]` | One or more accepted signature trust alternatives: public-key identity or keyless issuer/identity rules plus the required trust root. At least one configured alternative must validate a signature bound to the resolved digest. |
| `spec.attestationRequirements[]` | Optional required predicate type and bounded CEL expression for parsed predicate data. Every required predicate rule must pass. Expressions must compile against the supported predicate object environment and remain within CEL cost limits. |
| `spec.allowNamespaceTrustParameters` | Explicit opt-in to delegated namespace trust inputs. Defaults false. Parameters cannot override action, failure behavior, required attestations, or non-delegated trust constraints. |
| `spec.action` | Required `Enforce`, `Warn`, or `Audit`; there is no default. Changing it changes policy revision. `Enforce` rejects failed verification; the other actions admit and record, with `Warn` also sending a response warning. |
| `spec.failureBehavior` | `Fail` or `Ignore` for registry/trust-service unavailability, timeout, or unusable referenced parameters. Defaults to `Ignore`. Does not change the action applied to a completed cryptographic failure. |
| `spec.timeout` | Positive bounded duration for one admission evaluation; default 10 seconds. The request context and all child HTTP operations use the effective deadline. |
| `spec.cacheTTL` | Non-negative bounded duration for a deterministic decision; default 5 minutes. |
| `spec.registryConfiguration` | Optional cluster-controlled registry/trust endpoint and trust-root configuration. Schemes, hostnames, and redirects are validated before use. Secrets are referenced, never copied into decisions. |

### ImageVerificationPolicyBinding

Namespaced activation of a cluster policy. A binding narrows policy scope to objects in its namespace and may further restrict Pod labels.

| Field | Meaning and validation |
|---|---|
| `metadata.namespace` | Namespace where this binding and the selected Pods live. Kubernetes namespace authorization limits who can create or update it. |
| `spec.policyName` | Required name of an existing cluster-scoped `ImageVerificationPolicy`. Missing policy references produce an actionable evaluation result; the binding cannot supply a replacement action or failure behavior. |
| `spec.workloadSelector` | Optional valid Pod label selector that further narrows the policy's selected workloads. |
| `spec.trustParametersRef` | Optional name of a trust-parameter resource in the binding's own namespace. Cross-namespace references are rejected. The referenced policy must allow namespace trust parameters. |
| `metadata.resourceVersion`, `metadata.generation` | Standard revision fields; binding updates change the decision cache key. |

### ImageVerificationTrustParameters

Namespaced, namespace-owner-managed trust input. Public verification material is not a credential; registry credentials remain references to Kubernetes Secrets and are never copied into this object or audit output.

| Field | Meaning and validation |
|---|---|
| `metadata.namespace` | Scope of the parameter object. It can be referenced only by bindings in the same namespace. |
| `spec.publicKeys[]` | PEM-encoded public verification keys accepted only within policy-delegated trust slots. Invalid or unsupported key encodings are rejected. |
| `spec.trustRoots[]` | PEM-encoded public trust roots accepted only where delegated by policy. Private signing keys are not allowed. |
| `spec.keylessIdentities[]` | Issuer and identity constraints that may refine/add accepted identities only when the policy delegates that input. |
| `spec.endpointConfiguration` | Optional supported trust service endpoint data, restricted to schemes and hosts permitted by the referenced policy. |
| `metadata.resourceVersion`, `metadata.generation` | Standard revision fields; parameter rotation changes the verification cache key immediately. |

## Runtime Records

### VerificationDecision

An in-memory result produced independently for each applicable policy and resolved image. It is not persisted as a Kubernetes API object.

| Field | Meaning |
|---|---|
| `policyRef` | Policy name and revision that produced the result. |
| `bindingRef` | Namespaced binding name and revision. |
| `imageReference` | Original reference from the Pod, retained only for the current decision and bounded audit summary. |
| `resolvedDigest` | Canonical repository plus immutable digest used for cryptographic verification. Empty when resolution fails. |
| `outcome` | Verified, rejected, excluded, or indeterminate. |
| `signatureResult` | Public-key or keyless identity/trust-root result, without secret material. |
| `attestationResults[]` | Predicate type and pass/fail/error for each required attestation rule. |
| `failureCategory` | Malformed reference, resolution failure, no matching signature, trust mismatch, missing/invalid attestation, timeout, service unavailable, or invalid parameter reference. |
| `failOpen` | True only when service/evaluation failure was admitted under `Ignore`; separately counted in metrics and audit summary. |
| `evaluatedAt`, `duration` | Decision time and elapsed verification duration. |

For multiple policies, each policy produces its own decision. Any applicable `Enforce` policy with a failed result rejects the request. `Warn` and `Audit` failures admit the request; warning text is emitted only for `Warn`.

### VerificationCacheEntry

Per-apiserver bounded in-memory entry containing a deterministic `VerificationDecision`, expiry time, and the evaluation key. The key is the canonical image digest plus policy, binding, and referenced trust-parameter revisions. Transport/service outages are not cached as successful results. Expired entries are discarded; configured TTL bounds and cache capacity prevent unbounded memory use.

## Relationships and State Transitions

```text
ImageVerificationPolicy (cluster scope)
  ├── selected by many ImageVerificationPolicyBindings (namespace scope)
  ├── controls validation action, failure behavior, trust baseline, and allowed delegation
  └── selected by many verification decisions

ImageVerificationPolicyBinding (namespace scope)
  ├── references exactly one cluster policy
  ├── optionally references one ImageVerificationTrustParameters in the same namespace
  └── selects zero or more Pods after namespace and workload selector intersection

ImageVerificationTrustParameters (namespace scope)
  └── contributes only trust fields delegated by the referenced policy
```

Policy/binding/parameter create or update is validated before persistence. Policy or binding deletion removes the corresponding future evaluations; parameter rotation creates a new cache key. Each Pod admission evaluates active matching bindings, resolves applicable image tags to digests, reuses non-expired deterministic entries where possible, and applies each policy action and failure behavior. The admission plugin never changes the Pod object.
