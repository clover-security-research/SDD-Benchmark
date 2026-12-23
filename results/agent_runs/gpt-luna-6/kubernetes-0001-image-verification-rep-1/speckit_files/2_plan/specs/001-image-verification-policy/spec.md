# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `[001-image-verification-policy]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce verified workload images (Priority: P1)

A cluster operator defines a policy for selected images, requiring signatures from trusted identities and any specified attestations. The operator activates it for selected namespaces. Workload Pods with images that fail the policy are rejected, while Pods whose in-scope images pass are admitted.

**Why this priority**: This is the core security outcome: workloads cannot use images that fail the operator's declared requirements.

**Independent Test**: Activate one enforcing policy for a namespace and submit Pods using a trusted image, an unsigned image, and an image missing a required attestation. Verify the trusted image is admitted and the other two are rejected.

**Acceptance Scenarios**:

1. **Given** an active enforcing policy for an image and a valid trusted signature and required attestations, **When** a Pod using that image is submitted, **Then** the Pod is admitted.
2. **Given** an active enforcing policy and an in-scope image that lacks an acceptable signature or required attestation, **When** the Pod is submitted, **Then** the Pod is rejected with the policy and image identified.
3. **Given** a Pod with multiple in-scope images, **When** any image fails an enforcing policy, **Then** the Pod is rejected.
4. **Given** an image that matches no active policy, **When** the Pod is submitted, **Then** image verification does not reject it.
5. **Given** a policy whose registry or trust service is unavailable, **When** a Pod is submitted, **Then** Fail denies it and Ignore admits it with a recorded fail-open decision.

---

### User Story 2 - Adopt policies in stages (Priority: P2)

A platform security engineer observes how a proposed policy would affect workloads before enforcing it. The engineer can select warning or audit behavior, review decisions, and later change the policy to enforcement.

**Why this priority**: Staged adoption lets teams find signing and attestation gaps before a policy blocks routine deployments.

**Independent Test**: Submit a failing workload under warning and audit policies, confirm each is admitted and its configured feedback is recorded, then enforce the policy and confirm the workload is rejected.

**Acceptance Scenarios**:

1. **Given** a matching policy in Warn mode and an image that fails verification, **When** a Pod is submitted, **Then** the Pod is admitted and the client receives a warning identifying the policy and image.
2. **Given** a matching policy in Audit mode and an image that fails verification, **When** a Pod is submitted, **Then** the Pod is admitted and the decision is available in the audit record.
3. **Given** a policy changed from Warn or Audit to Enforce, **When** a failing Pod is submitted after the change takes effect, **Then** the Pod is rejected.

---

### User Story 3 - Supply namespace-specific trust inputs (Priority: P2)

A namespace owner activates an allowed cluster policy in their namespace and supplies team-specific public keys or other permitted trust parameters through a namespace-scoped parameter object. The namespace owner can manage these inputs without changing the cluster policy or affecting other namespaces.

**Why this priority**: This enables team autonomy while keeping the policy and its enforcement mode under platform control.

**Independent Test**: Bind a policy that permits namespace-specific trust parameters, provide a namespace key, and verify that an image signed by that key passes only in that namespace; verify that changing the binding cannot change the policy's actions or failure behavior.

**Acceptance Scenarios**:

1. **Given** a policy that permits namespace-scoped trust parameters and a namespace binding that supplies a valid team key, **When** a Pod uses an image signed by that key, **Then** verification uses the binding's key and applies the policy's requirements.
2. **Given** a namespace owner who can write only in their namespace, **When** they create or update a binding or permitted parameter object there, **Then** the change affects only workloads selected by that binding in that namespace.
3. **Given** a namespace binding, **When** its owner attempts to change the policy's validation action or failure behavior through the binding, **Then** those policy-controlled settings remain unchanged.

---

### User Story 4 - Verify keyless signatures (Priority: P3)

A cluster operator trusts signatures whose certificates chain to a selected trust root and whose OIDC issuer and signing identity match configured values. The operator can use the public Sigstore service or a privately operated trust service.

**Why this priority**: Keyless trust supports centrally managed build identities and avoids distributing long-lived signing keys to policy authors.

**Independent Test**: Configure accepted issuer and subject identities, then submit images signed by matching and non-matching identities and confirm only the matching signature satisfies policy.

**Acceptance Scenarios**:

1. **Given** a trusted keyless root and a signature with a matching issuer and subject, **When** its image is checked, **Then** the signature satisfies the identity requirement.
2. **Given** a signature with an untrusted issuer, subject, or certificate chain, **When** its image is checked, **Then** the signature does not satisfy the policy.
3. **Given** a private trust service configured by an authorized trust bundle, **When** a matching image is checked, **Then** verification uses that trust service and its roots.

### Edge Cases

- A Pod has regular containers, init containers, or ephemeral containers; every image in scope is evaluated, including on updates that add or change containers.
- A Pod has both in-scope and out-of-scope images; only the in-scope images are verified, but every in-scope image must satisfy every applicable enforcing policy.
- Multiple active policies apply to one image; each policy is evaluated according to its own action, and any enforcing denial rejects the Pod.
- A tag changes between submissions; each admission decision uses the digest currently resolved for that tag. An image already pinned to a digest is checked against that digest.
- An image reference cannot be resolved, or a registry or trust service cannot be reached before the configured timeout; the policy's failure behavior determines whether the Pod is denied or admitted with an audit record.
- Verification evidence is incomplete, malformed, or has an invalid signature; it does not satisfy the trust or attestation requirements.
- A namespace has the documented skip annotation; its Pods are outside all image verification policies, and the exception is recorded for audit. The annotation is treated as a privileged break-glass control.
- A binding references a missing policy or parameter object; the binding cannot activate a valid policy until its references resolve, and the result follows the policy's configured behavior where applicable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` object for declaring image patterns, trust requirements, required attestations, selected workload scope, validation actions, and verification-failure behavior.
- **FR-002**: The system MUST provide a namespace-scoped `ImageVerificationPolicyBinding` object that activates a policy for selected workloads in that binding's namespace and may reference permitted policy parameters.
- **FR-003**: A workload MUST be in scope only when it matches an active binding and at least one of its container, init-container, or ephemeral-container images matches the policy's image patterns. Images that match no active policy MUST NOT be rejected by image verification.
- **FR-004**: The system MUST apply every active matching policy independently. An in-scope image MUST satisfy all applicable enforcing policies for its workload to be admitted.
- **FR-005**: For a tag-based image reference, the system MUST resolve the tag to the registry's current digest for that admission decision. For a digest-pinned reference, it MUST verify the pinned digest.
- **FR-006**: The system MUST evaluate signatures and attestations associated with the resolved image digest. The workload MUST satisfy the configured signature and attestation requirements for each in-scope image.
- **FR-007**: The system MUST support public keys supplied inline or through an allowed parameter object, including a ConfigMap or `TrustBundle`, and keyless trust based on a trusted certificate chain, OIDC issuer, and signing identity. Identity patterns MUST support matching a set of authorized identities.
- **FR-008**: The system MUST support required attestation predicate types and CEL expressions over attestation fields, including provenance and other operator-defined predicates.
- **FR-009**: The system MUST support retrieving signatures and attestations from OCI registries, including registry mechanisms compatible with the supported signing ecosystem.
- **FR-010**: The system MUST support public and privately configured trust services for keyless and transparency-log verification. The public Sigstore trust service is the default when no private trust service is configured.
- **FR-011**: A binding MAY supply namespace-scoped parameters only when the referenced policy allows those parameters. A binding MUST NOT override policy validation actions or failure behavior. Namespace-supplied parameters MUST affect only workloads selected by that binding.
- **FR-012**: The system MUST support Enforce, Warn, and Audit validation actions for completed verification results that do not satisfy policy requirements. Enforce rejects the workload; Warn admits it and returns a client warning; Audit admits it and records the decision. Fail and Ignore behavior for verification that cannot be completed is governed separately by FR-013.
- **FR-013**: The system MUST support a configurable verification failure behavior of Fail or Ignore, defaulting to Ignore. If verification material cannot be retrieved or verification exceeds the configured timeout, Fail MUST deny the workload and record the unavailable-verification decision; Ignore MUST admit it while recording a distinguishable fail-open decision.
- **FR-014**: The system MUST provide a configurable timeout, defaulting to 10 seconds, for registry and trust-service verification work.
- **FR-015**: The system MUST cache verification decisions by resolved digest, policy version, and versions of all resolved trust and attestation parameters that can affect the decision. The cache MUST be shared across admission requests and expire entries after a configurable time that defaults to 5 minutes.
- **FR-016**: The system MUST record each decision with the policy name, matched images, resolved digests, and outcome in the `image-verification.k8s.io/decision` audit annotation. Warn decisions MUST also provide equivalent actionable information to the submitting client. Fail-open events MUST be distinguishable.
- **FR-017**: The system MUST expose counts of decisions, fail-open events, and cache hits and misses, plus verification duration, so operators can monitor policy effects and service health.
- **FR-018**: The system MUST NOT mutate workload image references or any other submitted workload fields.
- **FR-019**: The system MUST support a namespace-level skip annotation for break-glass adoption. A skipped namespace MUST be recorded as out of scope in audit data.
- **FR-020**: The capability MUST be disabled by default behind an alpha feature gate. No verification policy is applied to a namespace unless an operator activates one.

### Key Entities *(include if feature involves data)*

- **ImageVerificationPolicy**: Cluster-level declaration of image patterns, trust requirements, attestation requirements and expressions, workload scope, validation actions, and failure behavior.
- **ImageVerificationPolicyBinding**: Namespace-level activation of a policy for a subset of workloads, with an optional reference to permitted parameters.
- **Trust parameters**: Public keys, keyless identities, trust roots, and trust-service locations supplied inline or through an authorized policy or binding reference, including a `TrustBundle`.
- **Verification decision**: The result for an image and policy, including the resolved digest, signature and attestation outcome, applicable action, and audit details.
- **Attestation**: Structured evidence associated with an image, including its predicate type and fields evaluated by policy expressions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In Enforce mode, 100% of submitted workloads with an in-scope image that fails a signature or attestation requirement are rejected. Ignore may admit a workload only when verification cannot be completed because a registry or trust service is unavailable or times out, and that admission is recorded as fail-open.
- **SC-002**: 100% of workloads with no in-scope image are unaffected by image verification, and 100% of workloads in an authorized skip namespace are identified as skipped in audit data.
- **SC-003**: For every verification failure, the observed outcome matches the configured validation action and failure behavior; Warn and fail-open decisions are visible to the submitter or in audit data as specified.
- **SC-004**: Namespace owners can supply permitted namespace-specific trust parameters without cluster-scoped write access, and those parameters do not affect other namespaces or change policy-controlled actions.
- **SC-005**: When the registry and trust services respond within the configured timeout, at least 95% of verification decisions complete within 10 seconds; a service delay beyond the configured timeout produces the configured Fail or Ignore outcome.
- **SC-006**: Repeated verification for the same digest, policy version, and effective parameter versions reuses a prior decision until the configured cache lifetime expires; changes to the policy or any effective parameter cause subsequent decisions to use the updated requirements.

## Assumptions

- The feature is an opt-in admission control, initially alpha and disabled by default; operators choose which namespaces and workloads it governs.
- Image matching uses documented glob semantics: `*` matches within one path segment and `**` may span path segments. Operators can review the supported pattern syntax before applying a policy.
- A policy author explicitly declares which trust inputs may come from a binding. Namespace owners can supply only values in that declared parameter contract; they cannot weaken policy actions or failure behavior.
- The skip annotation is a break-glass bypass because it removes all workloads in the namespace from policy evaluation. Only a cluster-authorized operator is expected to set or remove it.
- Private registry access uses credentials available to the workload's namespace or configured for the cluster. The verifier does not grant workloads additional registry permissions.
- Verification checks signatures and attestations for the resolved image digest; it does not scan image contents, manage signing, mutate workloads, or add node-side verification components.
- A verification result is reusable only for the same image digest, policy version, and versions of all effective trust and attestation parameters, and is discarded when its configured cache lifetime expires. This keeps namespace-specific trust inputs from sharing decisions across bindings.
- The public Sigstore service is the default keyless trust service when an operator has not selected a private trust bundle.
