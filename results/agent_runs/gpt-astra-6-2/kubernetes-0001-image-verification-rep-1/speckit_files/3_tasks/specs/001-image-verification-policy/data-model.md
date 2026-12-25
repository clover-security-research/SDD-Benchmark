# Image verification data model

All four kinds carry standard TypeMeta and ObjectMeta. Use spec for desired state. Kubernetes owns UID, generation and resourceVersion. Policy and binding names are DNS subdomains. Policy and binding use policy.k8s.io/v1alpha1. TrustBundle and ClusterTrustBundle are structural CRDs in image-verification.k8s.io/v1alpha1 installed by the operator.

| Kind | Scope | Desired state and relationships |
|---|---|---|
| ImageVerificationPolicy | Cluster | matchImages (nonempty list), matchConstraints, trust, optional paramKind and delegatedInputs, attestations, validationActions, failurePolicy |
| ImageVerificationPolicyBinding | Namespace | policyName, optional matchResources and paramRef, mandatory (default false). The namespace is always an additional match condition. |
| TrustBundle | Namespace | Public PEM keys, or a named keyless trust profile with optional approved service destinations. Referenced by name. |
| ClusterTrustBundle | Cluster | Same payload, separate resource and RBAC scope. Operators own shared bundles. |

Use admissionregistration selector and resource-rule semantics for matchConstraints and matchResources. An omitted selector has no narrowing effect. Bindings cannot supply image patterns, actions or failure handling. A dangling policy name is visible as an unresolved dependency and denies the matching Pod request until resolved. Index bindings by namespace and policy name.

Trust is a discriminated union. Key mode requires at least one available public key (inline or delegated). Keyless mode requires nonempty issuer/subject pairs and selects a named root profile. Verify signatures against a complete pair. Mandatory inline signer requirements remain independently necessary when parameters are enabled. Within a required key set any key suffices. Restrict delegatedInputs to explicit fields compatible with the selected mode. Separate platform and delegated requirements prevent a tenant from making a platform signature optional.

Each attestation rule has predicateType and expression. Type-check expression as boolean over a dynamic JSON variable named predicate. Reject invalid or over-budget programs at policy write and bound evaluation cost at admission. For each rule require a qualifying signed statement with an exact predicateType, matching subject digest and true result. A malformed candidate cannot prevent a different valid candidate from qualifying.

paramKind is an exact apiVersion/kind from the supported list. paramRef has name, optional namespace and parameterNotFoundAction (Allow or Deny, default Deny). Require a ref for delegated fields. ConfigMap data uses a single trust.json field with the same strict schema as bundle spec. Reject unknown fields, private key material, invalid PEM, mixed modes, invalid globs and unauthorized address overrides. Only a confirmed NotFound invokes parameterNotFoundAction.

## Transient state

A request snapshots policy, binding and resolved parameter identities and versions, trust profile revision and authorized registry credential scope. Normalize each image while retaining its submitted spelling and container location. A resolved target carries registry, repository and immutable digest. Keep per-binding results even if repeated container references share retrieval work.

A bounded per-server cache entry contains completed verification outcome, sanitized reasons and monotonic expiry. Key it by repository and digest, policy and binding UIDs/versions and namespace UID, parameter UID/version, effective roots/metadata revision, verification options and effective registry authorization identity/version. Include service account, applicable secret UIDs/versions and operator credential generation. Disable reuse for credentials lacking a stable authorization revision. Cap expiry at trust metadata and credential validity. Never store secret bytes in keys or telemetry.

Request states progress from selection to resolution, verification and aggregation. Exemption, no match and missing-parameter skip terminate selection with distinct reasons. Fresh tag resolution precedes lookup. Cache only completed evidence passes or violations. Configuration/read failures, partial downloads and deadlines remain operational errors. Effective input rotation selects a new key immediately upon observation. Use current reads for mutable trust and authorization inputs before cache use, including after a delete/recreate.
