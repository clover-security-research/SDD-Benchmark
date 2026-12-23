# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce trusted images (Priority: P1)

A cluster operator defines an image verification policy for selected image references, requiring a trusted signature and any required attestations, then activates it for selected workloads. In enforcement mode, a workload is admitted only when every in-scope image satisfies the policy.

**Why this priority**: This is the core outcome: operators can prevent unverified images from entering the cluster without operating a separate verification service.

**Independent Test**: Create an enforcing policy and binding, submit workloads with valid and invalid signatures or attestations, and confirm that valid workloads are admitted while invalid ones are rejected.

**Acceptance Scenarios**:

1. **Given** an enforcing policy and active binding that cover a Pod, **When** each in-scope image resolves to a digest whose signature and required attestations satisfy the policy, **Then** the Pod is admitted and the decision is recorded.
2. **Given** the same policy and binding, **When** an in-scope image lacks an accepted signature or required attestation, **Then** the Pod is rejected with the policy and image identified.
3. **Given** a Pod whose images match no active policy, **When** the Pod is submitted, **Then** it is admitted without image verification.
4. **Given** a policy with a tag-based image reference, **When** the Pod is submitted, **Then** verification uses the registry digest resolved for that tag at admission time.

---

### User Story 2 - Preview policy outcomes (Priority: P2)

A platform security engineer activates a policy in warning or audit mode, reviews the observed decisions, and promotes it to enforcement after validating its scope and trust rules.

**Why this priority**: Previewing outcomes lets operators identify policy mistakes and unsigned workloads before enforcement affects deployments.

**Independent Test**: Submit matching workloads that pass and fail the policy in warning and audit modes; confirm admission behavior, client warnings where applicable, and audit records.

**Acceptance Scenarios**:

1. **Given** a matching Pod and a policy in warning mode whose verification fails, **When** the Pod is submitted, **Then** it is admitted and the client receives a warning describing the decision.
2. **Given** a matching Pod and a policy in audit mode whose verification fails, **When** the Pod is submitted, **Then** it is admitted and the decision is recorded for review.
3. **Given** an operator changes a preview policy to enforcement, **When** a matching workload fails verification, **Then** it is rejected.

---

### User Story 3 - Supply namespace trust parameters (Priority: P2)

A namespace owner activates a cluster-authored policy in their namespace and supplies namespace-scoped trust parameters when the policy permits them. The owner can rotate the namespace's keys without changing the cluster policy.

**Why this priority**: It gives teams self-service control over their trust material while keeping policy scope and enforcement under cluster control.

**Independent Test**: In a namespace where the policy permits namespace parameters, create a binding and trust parameter, then verify that workloads signed by that trust material pass and workloads signed by other keys fail.

**Acceptance Scenarios**:

1. **Given** a cluster policy that permits namespace-scoped trust parameters, **When** a namespace owner creates a binding referencing a trust parameter in that namespace, **Then** matching workloads are checked against that parameter.
2. **Given** a policy that does not permit namespace-scoped parameters, **When** a namespace owner attempts to use a namespace parameter to change its trust requirements, **Then** the reference is rejected or ignored and the policy's cluster-controlled trust requirements remain in force.
3. **Given** a valid namespace trust parameter, **When** its authorized owner rotates the trusted key, **Then** subsequent evaluations use the updated trust data.

---

### User Story 4 - Verify keyless identities and handle unavailable services (Priority: P3)

A cluster operator requires signatures from a specified OIDC issuer and identity, optionally using a private trust service. If a registry or trust service is unavailable, the policy's configured failure behavior determines whether workloads proceed.

**Why this priority**: Keyless identity checks support teams using short-lived signing certificates, and explicit outage behavior lets operators balance security and availability.

**Independent Test**: Evaluate signatures with matching and non-matching issuer or subject identities, then simulate unavailable verification services under both failure behaviors.

**Acceptance Scenarios**:

1. **Given** a keyless policy with configured issuer and subject patterns, **When** a signature's certificate identity matches an allowed pair and chains to the selected trust root, **Then** it satisfies the signature requirement.
2. **Given** that policy, **When** the issuer, subject, or trust chain does not match, **Then** the signature is not accepted.
3. **Given** a verification service is unavailable or times out, **When** the policy failure behavior is `Fail`, **Then** the Pod is rejected.
4. **Given** the same outage and failure behavior `Ignore`, **When** the Pod is submitted, **Then** it is admitted and the fail-open outcome is recorded.

### Edge Cases

- If any in-scope image is malformed, cannot be resolved, or has no usable digest, enforcement treats verification as unsuccessful; warning and audit modes report the failure while following their configured admission behavior.
- If a Pod has both in-scope and out-of-scope images, only the in-scope images are verified; every in-scope image must satisfy the active policy.
- Policies or bindings that reference missing or invalid parameters produce an actionable policy evaluation result and follow the policy's configured failure behavior where verification cannot proceed.
- A namespace marked with `image-verification.k8s.io/skip: "true"` is excluded from policy evaluation, and the exclusion is visible in the audit record.
- Verification covers regular containers, init containers, and ephemeral containers on Pod create or update.
- Multiple active policies may cover one Pod. Each applicable policy is evaluated independently, and any applicable enforcing policy that rejects the Pod causes the admission request to be rejected.
- Repeated controller-generated Pod warnings may be de-duplicated to avoid flooding clients; the underlying decision remains auditable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Cluster operators MUST be able to define cluster-scoped image verification policies with image reference patterns, signature trust requirements, optional required attestation predicates, workload scope, and validation action.
- **FR-002**: Operators MUST be able to activate a policy for selected workloads with a binding that further narrows the policy's resource and namespace scope.
- **FR-003**: A Pod MUST be in scope only when an active binding selects it and at least one of its regular container, init container, or ephemeral container image references matches the policy's image patterns. Images that match no active policy MUST remain outside verification scope.
- **FR-004**: Policy actions MUST include enforcement, warning, and audit behavior. Enforcement rejects failed verification; warning and audit admit the Pod and record the failure, with warning also returning a client warning.
- **FR-005**: The policy MUST support public-key signature verification and keyless verification using an allowed issuer and signing identity, with the signing certificate chaining to the selected trust root.
- **FR-006**: A policy MUST be able to require one or more attestations and evaluate their parsed predicate data against its configured rules.
- **FR-007**: Tag references MUST be resolved to a registry digest at admission time, and references already pinned by digest MUST use that digest for verification. Verification MUST be performed against the resolved digest.
- **FR-008**: Verification MUST retrieve the signatures and attestations associated with the resolved digest and validate them against the policy's trust requirements.
- **FR-009**: Registry and trust service access MUST support configured private trust roots and authenticated reads for private images. Registry credentials MUST be considered in this order: Pod image pull secrets, its ServiceAccount image pull secrets, and operator-configured cluster credentials.
- **FR-010**: A namespace owner MUST be able to create bindings and namespace-scoped parameter objects only within namespaces where they have permission. Namespace-scoped trust parameters MUST be usable only when allowed by the cluster-authored policy. Bindings MUST NOT override the policy's validation action or failure behavior.
- **FR-011**: Verification results MUST be reusable across admission requests for the same resolved digest and policy revision, and MUST expire after a configurable cache lifetime whose default is five minutes.
- **FR-012**: Verification MUST have a configurable timeout whose default is ten seconds. On timeout or unavailable registry or trust services, the policy's failure behavior MUST determine whether the Pod is rejected or admitted with a recorded fail-open result; the default behavior is to admit and record.
- **FR-013**: Each policy decision MUST produce an audit record identifying the policy, matched images, resolved digests, outcome, and any failure or namespace exclusion. Fail-open outcomes MUST be separately observable.
- **FR-014**: The system MUST provide decision, fail-open, cache-use, and verification-duration measurements that operators can use to assess policy behavior and service health.
- **FR-015**: A namespace carrying `image-verification.k8s.io/skip: "true"` MUST be excluded from all image verification policies, with the exclusion recorded for audit.
- **FR-016**: Policies MUST be opt-in by binding; namespaces and workloads without an applicable active binding MUST not be rejected by image verification.
- **FR-017**: Policy evaluation MUST NOT modify the submitted Pod, its image references, or other workload fields. The feature MUST NOT scan image contents, create signatures, or require a node-side verification component.

### Key Entities *(include if feature involves data)*

- **Image verification policy**: Cluster-scoped rules defining image scope, trusted signing identities or keys, required attestations, validation action, and failure behavior.
- **Policy binding**: Namespace-scoped selection that activates a policy for a narrower set of workloads and may reference permitted parameter data.
- **Trust parameters**: Authorized public keys, trust roots, and endpoint configuration used to evaluate signatures and attestations; may be cluster-scoped or namespace-scoped according to policy permissions.
- **Verification decision**: The outcome for an applicable policy and image, including resolved digest, validation result, and any service or policy evaluation failure.
- **Verification cache entry**: A time-limited reusable decision associated with an image digest and a policy revision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In enforcement mode, 100% of tested Pods with an in-scope image that fails signature or required-attestation checks are rejected, and 100% of tested Pods whose in-scope images pass are admitted, subject to the configured service-failure behavior.
- **SC-002**: In warning and audit modes, 100% of tested verification failures allow the Pod to proceed and produce the required decision record; warning mode also returns a warning to the submitting client.
- **SC-003**: Operators can verify a signed image and reject an unsigned image using only policy and binding configuration, without deploying a separate image-verification webhook.
- **SC-004**: For a reachable registry and trust service, an admission verification request completes within the configured timeout; the default timeout is ten seconds.
- **SC-005**: For a repeated request using the same image digest and policy revision within the configured cache lifetime, verification reuses the prior decision without another registry or trust-service lookup.
- **SC-006**: Namespace owners can supply and rotate trust parameters in their own namespaces when the cluster policy permits it, without gaining the ability to change cluster-controlled validation actions or failure behavior.

## Assumptions

- For Alpha, verification establishes whether the digest resolved at admission time satisfies the policy. Because the Pod is not mutated and no node-side verifier is included, the feature does not guarantee that a mutable tag still resolves to that same digest when a node later pulls it. Deployments requiring that stronger guarantee must use digest-pinned references until a separate mechanism addresses tag changes.
- Image pattern syntax uses glob matching: `*` matches within one image path component and `**` may span path components. A pattern must identify the registry and repository scope intended by the policy author.
- Namespace-scoped parameters are a delegated input only when explicitly enabled by the cluster policy; they cannot weaken or replace requirements the policy keeps fixed.
- `Fail` and `Ignore` are the supported service-failure outcomes. `Ignore` is the default so an unavailable registry or trust service does not prevent workloads from being admitted, and each such admission is auditable.
- Keyless policies use the public Sigstore trust root by default; operators may configure a private trust root and its service endpoints.
- Warning messages for repeated controller-generated Pod failures may be de-duplicated; audit records retain each decision.
- Resolved digests are included in decision records and failure warnings. Workload specifications are never rewritten.
- The feature is Alpha, disabled by default, and intended for operator opt-in. Control-plane namespaces have no verification policy by default.
- Image content scanning, vulnerability assessment, signing, and node-side enforcement are outside this feature's scope.
