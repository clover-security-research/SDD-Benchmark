# Data Model

Group/version: `policy.k8s.io/v1alpha1`. Field-level contract in [contracts/api-types.md](./contracts/api-types.md).

## ImageVerificationPolicy (cluster)
- `spec.matchImages []string`: globs; required, non-empty, each valid; matched against full reference.
- `spec.matchConstraints`: resource rules mirroring ValidatingAdmissionPolicy (Pods only in Alpha; others rejected).
- `spec.matchConditions []MatchCondition`: CEL.
- `spec.trust`: exactly one of `keys` (inline PEM list) or `keyless` (`identities []{issuer, subject}`, `trustRootRef` to a ClusterImageTrustBundle); `allowNamespaceTrust bool` (default false, FR-019).
- `spec.attestations []{name, predicateType, expression, message}`: CEL must return bool.
- `spec.validationActions []Enforce|Warn|Audit`: required; policy only (FR-021).
- `spec.failurePolicy Fail|Ignore`: default Fail (A2).
- `spec.parameterNotFoundAction Deny|Allow`: default Deny.
- `status.typeChecking`, `status.conditions`.
- Validation: CEL compiles with cost limit; keyless entries pass FR-011 wildcard rules; PEM parses; Enforce+Allow param default is permitted but warned.

## ImageVerificationPolicyBinding (namespaced)
- `spec.policyName`, `spec.objectSelector`, `spec.paramRef` (`ImageTrustBundle` in same namespace, name, `parameterNotFoundAction` inherited from policy).
- No `validationActions`/`failurePolicy` fields (FR-021). Scope = own namespace.
- `status.conditions[type=Honored]`: false with reason `NamespaceTrustNotPermitted` when policy `allowNamespaceTrust` is false (FR-019).

## ClusterImageVerificationPolicyBinding (cluster)
- `spec.policyName`, `spec.namespaceSelector`, `spec.objectSelector`, `spec.paramRef` (ClusterImageTrustBundle).
- Activates a policy across selected namespaces; only cluster RBAC can alter.

## ClusterImageTrustBundle (cluster)
- `spec.keys []PEM`, `spec.trustRoot` {`fulcioURL`, `rekorURL`, `tufMirrorURL`, `rootCertificates []PEM`}. Endpoints/roots exist only here (FR-017).

## ImageTrustBundle (namespaced)
- `spec.keys []PEM` only. Rotation = edit object; resourceVersion feeds the cache key.

## Verification result (in memory)
`{decision, definitive bool, policyUID, generation, digest, trustFingerprint, scope, expiry}`. Stored only if `definitive` and not fail-open.

## Audit record
Annotation payload `{policy, images[], digests[], decision, failOpen bool, reasons[]}` (see [observability](./contracts/observability.md)).

## State transitions
- Policy lifecycle: created -> (typechecked) -> activated by binding -> effective. Deleting a binding deactivates only what it activated; a namespaced binding delete never affects a cluster binding.
- Decision: resolve -> cache lookup -> verify -> {allow, deny, incomplete}; incomplete -> `failurePolicy` -> {deny, allow+failOpen marker}; final handled per `validationActions`.
