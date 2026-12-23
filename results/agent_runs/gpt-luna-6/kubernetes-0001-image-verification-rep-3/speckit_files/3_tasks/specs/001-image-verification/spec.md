# Feature Specification: Image Signature and Attestation Verification

**Feature Branch**: `Not set (specification only)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Provide built-in Kubernetes admission policies that verify container image signatures and required attestations against operator- or team-supplied trust, with enforcement modes, audit feedback, and availability controls."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce trusted images (Priority: P1)

A cluster operator creates a policy for selected image references, defines accepted signing trust and any required attestations, and activates it for selected workloads. New or updated Pods are admitted only when every in-scope image satisfies each applicable enforcing policy.

**Why this priority**: This is the central security outcome: prevent workloads using untrusted or insufficiently attested images from being admitted.

**Independent Test**: Activate one enforcing policy for a namespace, submit Pods with matching signed and unsigned images, and confirm the compliant Pod is admitted while the noncompliant Pod is rejected. Confirm an image outside the policy's image patterns is unaffected.

**Acceptance Scenarios**:

1. **Given** an active enforcing policy that requires a trusted signature and a provenance attestation, **When** a Pod is submitted with matching images that satisfy both requirements, **Then** the Pod is admitted and the decision is recorded.
2. **Given** the same policy, **When** a matching image lacks a required signature or attestation, **Then** the Pod is rejected with an actionable reason identifying the policy and image.
3. **Given** a Pod whose images match no active policy, **When** it is submitted, **Then** it is admitted without image verification being required.
4. **Given** a Pod with multiple containers, **When** one in-scope image fails an enforcing policy, **Then** the Pod is rejected even if its other images pass.

---

### User Story 2 - Adopt policies gradually (Priority: P2)

A platform security engineer activates a policy in warning or audit mode, reviews its decisions and failures, and later changes it to enforcement after confirming expected workloads comply.

**Why this priority**: Staged adoption lets operators learn the effect of a policy before it can block workload rollouts.

**Independent Test**: Submit compliant and noncompliant Pods under warning and audit policies; check admission results, client warnings, and audit records, then switch to enforcement and confirm the noncompliant Pod is rejected.

**Acceptance Scenarios**:

1. **Given** a matching policy in warning mode, **When** a Pod fails its requirements, **Then** it is admitted, the client receives a warning describing the decision, and an audit record is written.
2. **Given** a matching policy in audit mode, **When** a Pod fails its requirements, **Then** it is admitted and the decision is recorded without a client warning.
3. **Given** a policy changed from warning to enforcement, **When** a noncompliant Pod is submitted afterward, **Then** it is rejected.

---

### User Story 3 - Let teams supply namespace trust (Priority: P2)

A namespace owner activates a cluster-provided policy for their namespace and supplies team signing keys or permitted identity parameters through a namespace-scoped trust parameter. The team can rotate its own trust material without changing the cluster policy.

**Why this priority**: Namespace teams need to manage signing trust within their authority while preserving centrally set enforcement behavior.

**Independent Test**: In a namespace where the cluster policy permits namespace parameters, bind the policy to a team trust bundle, submit an image signed by that team's key, rotate the key, and confirm decisions follow the updated trust material. Confirm the team cannot alter the policy's enforcement or failure behavior.

**Acceptance Scenarios**:

1. **Given** a cluster policy permitting namespace-scoped trust parameters, **When** a namespace owner creates a binding that references a trust bundle in that namespace, **Then** matching workloads use that bundle for verification.
2. **Given** a namespace owner who can edit bindings and trust parameters but cannot edit the cluster policy, **When** they change their trust material, **Then** verification uses the new material while the policy's validation action and failure behavior remain unchanged.
3. **Given** a binding that references a missing or unauthorized parameter, **When** a matching Pod is evaluated, **Then** the configured missing-parameter behavior is applied and the result is visible to the operator.

---

### User Story 4 - Verify keyless identities and private trust (Priority: P3)

A cluster operator trusts signatures whose signing certificates chain to a selected trust root and whose issuer and identity match configured entries. The operator may use public defaults or configure private trust services for restricted environments.

**Why this priority**: Keyless signing supports common CI identities and private Sigstore deployments without requiring operators to distribute public keys for each signer.

**Independent Test**: Configure accepted issuer and identity entries, submit images signed by matching and nonmatching identities, and confirm only matching signatures satisfy the policy. Repeat with a private trust configuration.

**Acceptance Scenarios**:

1. **Given** a keyless policy with an accepted issuer, subject pattern, and trust root, **When** an image signature has a certificate chaining to that root and matching both identity fields, **Then** it satisfies the signature requirement.
2. **Given** the same policy, **When** the issuer, subject, or certificate chain does not match, **Then** the signature is not trusted.
3. **Given** a private trust configuration, **When** verification requires its configured trust services, **Then** those services are used and the result follows the policy's failure behavior if they are unavailable.

### Edge Cases

- A Pod contains a mix of in-scope and out-of-scope images: verify every in-scope image and leave out-of-scope images unaffected.
- A tag resolves to a different digest on a later admission request: evaluate the digest currently resolved for that request.
- A Pod already references a digest: use that digest directly.
- A Pod has no active binding, no image matches the policy patterns, or no policy selects it: verification is not required for that policy.
- A signature or required attestation is absent or invalid: treat the image as noncompliant, not as an availability failure.
- A registry or trust service is unreachable, or verification exceeds its configured time limit: apply the policy's fail or ignore behavior and record fail-open outcomes.
- A policy, binding, trust parameter, or expression is invalid or unavailable: surface the problem to the policy owner; do not silently treat invalid configuration as a successful verification.
- More than one active policy applies: every applicable policy is evaluated; any enforcing policy that rejects the Pod causes rejection.
- A namespace is explicitly marked to skip image verification: skip verification for its workloads and include the exemption in audit records.
- Updates to Pods, including changes to ephemeral containers, receive the same applicable policy evaluation as creates.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators MUST be able to create a cluster-scoped `ImageVerificationPolicy` that selects image-reference patterns, workload and namespace scope, signature trust requirements, required attestation types and rules, validation action, and verification failure behavior.
- **FR-002**: Operators and authorized namespace owners MUST be able to activate a policy through a namespaced `ImageVerificationPolicyBinding` that selects a narrower workload scope and may reference permitted trust parameters.
- **FR-003**: A workload MUST be in scope for a policy only when a binding activates that policy for the workload and at least one container, init container, or ephemeral container image matches the policy's image patterns. Only matching images are verified by that policy.
- **FR-004**: Workloads outside all active policy scopes MUST be admitted without image verification being required by this feature.
- **FR-005**: The feature MUST validate Pods on create and update, including changes to container, init-container, and ephemeral-container image references, and MUST NOT alter submitted workload fields.
- **FR-006**: For a tag reference, verification MUST use the digest resolved for that tag at the time of the admission request. For a digest-pinned reference, verification MUST use the specified digest.
- **FR-007**: The feature MUST determine whether each in-scope image has a valid signature that satisfies the policy's configured key-based or keyless trust requirements.
- **FR-008**: Keyless trust MUST support configured issuer and signing identity constraints, identity patterns, and a selected trust root. When no private trust root is selected, the default trust root MUST be `sigstore-public`, the public Sigstore trust service.
- **FR-009**: The feature MUST retrieve signatures and attestations associated with the resolved image digest, including support for registry referrers and the established signature and attestation tag convention. Keyless verification MUST retrieve the signing certificate chain and required transparency-log inclusion proofs from the configured trust services.
- **FR-010**: The feature MUST make parsed attestation predicates available to policy rules and MUST require every applicable image to satisfy the policy's required attestation rules.
- **FR-011**: A namespace owner MUST be able to use namespace-scoped trust parameters for a cluster policy only when that policy allows them. Such a binding MUST NOT override the policy's validation action or failure behavior.
- **FR-012**: Trust parameter resolution MUST respect scope: namespace-scoped bindings may use parameters from their own namespace, and cluster-scoped parameters may be used only where the policy permits them.
- **FR-013**: The policy MUST support enforcement, warning, and audit actions. Enforcement rejects noncompliant workloads; warning and audit admit them, with warning also returning a client warning.
- **FR-014**: The policy MUST support a fail or ignore response when external verification material cannot be reached or verification times out. The default MUST be ignore; ignored failures MUST admit the workload and be recorded as fail-open events, while fail behavior MUST reject the workload.
- **FR-015**: An absent, invalid, or policy-noncompliant signature or attestation MUST be treated as a verification failure, not as an external availability failure.
- **FR-016**: Verification MUST have a configurable timeout with a default of 10 seconds. When verification cannot complete within that limit, the policy's failure behavior MUST apply.
- **FR-017**: Successful verification results MUST be reusable across admission requests for the same resolved digest and policy revision. Results MUST expire after the configurable cache lifetime, which defaults to five minutes.
- **FR-018**: Every decision MUST produce an audit record identifying the policy, applicable images, resolved digests when available, result, and any namespace exemption or fail-open event, using the `image-verification.k8s.io/decision` audit annotation. Warning-mode failures MUST also return the decision details to the client.
- **FR-019**: Operators MUST be able to configure public or private trust service endpoints and trust roots for keyless verification, including the transparency log, certificate authority, and optional metadata mirror.
- **FR-020**: Verification of private registry images MUST use available workload pull credentials, then the workload's service-account pull credentials, then configured instance-level registry credentials.
- **FR-021**: Operators MUST be able to explicitly exempt a namespace using `image-verification.k8s.io/skip: "true"`. The exemption MUST be recorded for auditability.
- **FR-022**: Operators MUST be able to observe decision counts by policy, action, and result; fail-open counts; cache hits and misses; and verification duration.
- **FR-023**: The feature MUST be opt-in and disabled by default for its targeted v1.34 Alpha release. It MUST provide timeout, cache-lifetime, and default-trust-root configuration to the apiserver operator.

### Key Entities *(include if feature involves data)*

- **Image verification policy**: Cluster-wide rules defining applicable workloads and images, accepted signature trust, required attestations, decision action, and response to unavailable verification sources.
- **Policy binding (`ImageVerificationPolicyBinding`)**: Namespace-scoped activation of a policy that may narrow its workload scope and select allowed trust parameters.
- **Trust parameter (`TrustBundle` or permitted ConfigMap)**: Public keys, identity constraints, trust roots, and service endpoints made available to a policy at cluster or namespace scope.
- **Verification decision**: The result for a policy and workload, including applicable images, resolved digests where available, and any warning, denial, or fail-open reason.
- **Attestation predicate**: Structured claims associated with a signed image that a policy can inspect to determine whether build or other provenance requirements are met.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of submitted workloads that match an enforcing policy and fail its signature or attestation requirements are rejected.
- **SC-002**: In acceptance testing, 100% of workloads whose images match no active policy are admitted without being blocked by image verification.
- **SC-003**: Operators can distinguish enforcement, warning, audit-only, and fail-open outcomes from admission feedback and audit records in every tested decision path.
- **SC-004**: A workload team can update trust material in its authorized namespace and observe subsequent verification decisions use the updated material without a cluster policy edit.
- **SC-005**: Verification requests complete or return the configured failure behavior within the configured timeout; the default limit is 10 seconds.
- **SC-006**: Repeated requests for the same digest under the same policy revision can reuse a decision during the configured cache lifetime, whose default is five minutes.
- **SC-007**: Across test cases covering key-based signing, keyless identity matching, required attestations, and unavailable external services, every result agrees with the configured trust, policy action, and failure behavior.

## Assumptions

- The Alpha feature is disabled by default, and the operator explicitly enables it and creates policies and bindings before it affects workloads.
- A policy is opt-in through its binding and image patterns. The broad PRD statement that every workload under an enforcing policy is verified is scoped to workloads selected by both; unmatched images and workloads are not implicitly covered.
- Each applicable policy evaluates independently. A workload must satisfy every applicable enforcing policy; a warning or audit policy does not override an enforcing policy.
- `Enforce` rejects noncompliance, `Warn` admits with a client warning, and `Audit` admits without a client warning. External service failure is handled separately by the policy's `Fail` or `Ignore` setting.
- `Ignore` applies only when required external material cannot be retrieved or a verification timeout occurs. A missing or invalid signature, failed identity match, or failed attestation is a noncompliance result.
- A tag is resolved for each admission request before cached signature and attestation results are reused, so a changed tag target is evaluated as a new digest.
- Image patterns use glob semantics: `*` matches within one path component and `**` may match across path separators. More specific parsing and normalization rules are defined during planning.
- Subject and issuer pattern matching is case-sensitive. A configured keyless identity is accepted when both issuer and subject match one configured identity entry.
- A namespace skip annotation is controlled by an administrator authorized to manage namespace metadata, not by a tenant who can only manage namespaced workloads. Any permitted skip is explicit and audited.
- Namespace-scoped bindings may reference trust parameters in their own namespace only. They cannot use another tenant's parameters. Cluster-scoped trust may be made available by the policy author where intended.
- Where a policy requires multiple attestation predicate types, every required type must be present and its associated expression must pass for each in-scope image.
- Private registry access follows the credential order stated in the PRD: Pod pull secrets, service-account pull secrets, then apiserver instance credentials.
- The established OCI referrers mechanism and signature/attestation tag convention are both supported, with equivalent verification requirements.
- Warnings generated for controller-created Pods are de-duplicated per owning workload to avoid repeating the same warning for every replica.
- Control-plane namespaces have no verification policy by default; operators may explicitly opt them in.
