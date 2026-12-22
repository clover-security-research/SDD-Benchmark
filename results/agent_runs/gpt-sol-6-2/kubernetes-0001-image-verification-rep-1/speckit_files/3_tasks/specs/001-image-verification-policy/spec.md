# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: No feature branch created (detached checkout)  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Approved ImageVerificationPolicy PRD, targeting Alpha in Kubernetes v1.34.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce trusted images and provenance (Priority: P1)

A cluster operator requires signatures from the build team and SLSA provenance for production images. Kubernetes checks the policy when Pods are submitted, including Pods created by workload controllers.

**Why this priority**: Operators need to reject unverified images without maintaining an external admission webhook.

**Independent Test**: Activate an enforcing policy in a test namespace and submit Pods with signed, unsigned, and incorrectly attested images.

**Acceptance Scenarios**:

1. **Given** an active policy requiring a build-team signature and approved provenance, **when** every matching image is digest-pinned and meets both requirements, **then** verification permits the Pod with its image references unchanged.
2. **Given** the same policy, **when** any matching container, init container, or ephemeral container lacks the required evidence, **then** verification denies the request and identifies the failing image and policy.
3. **Given** a matching mutable tag with valid evidence for its current digest, **when** an enforcing policy applies, **then** verification rejects the tag and tells the requester to submit a digest-pinned reference.

### User Story 2 - Preview enforcement (Priority: P2)

A platform security engineer observes policy violations through warnings and audit records before enabling enforcement.

**Why this priority**: Preview lets operators discover deployment impact before blocking workloads.

**Independent Test**: Submit an unsigned image under Warn, Audit, and Enforce in succession.

**Acceptance Scenarios**:

1. **Given** a failed check, **when** the policy uses Warn or Audit without Enforce, **then** verification permits the request, records the failure, and sends a client warning only when Warn is enabled.
2. **Given** an unavailable verification dependency, **when** the effective failure policy is Ignore, **then** verification permits the request and records a fail-open event. With Fail, verification denies the request.

### User Story 3 - Delegate namespace trust (Priority: P3)

A namespace owner binds a platform-approved policy to a parameter containing the team's signing key and rotates that key independently.

**Why this priority**: Teams can manage their own signing identities within the authority delegated to them.

**Independent Test**: Bind two namespaces to the same policy with different keys and rotate one team's key.

**Acceptance Scenarios**:

1. **Given** distinct namespace keys, **when** one namespace verifies an image successfully, **then** submitting that digest in the other namespace still requires evidence valid for the other namespace.
2. **Given** a team key rotation, **when** the new parameter revision is observed, **then** a previous result cannot authorize an image signed solely by the retired key.
3. **Given** an operator-required policy, **when** a namespace owner changes local bindings or parameters, **then** the operator-required policy still applies independently.

### User Story 4 - Verify keyless signing identities (Priority: P3)

A cluster operator accepts images signed by approved workflow identities under a public or private Sigstore trust root.

**Why this priority**: Operators can trust automated build identities without provisioning signing keys.

**Independent Test**: Submit digest-pinned images signed using certificates with approved and unapproved issuer and subject pairs.

**Acceptance Scenarios**:

1. **Given** a trusted certificate chain and valid transparency proof, **when** the issuer and subject match the same allowed identity entry, **then** the signature satisfies keyless trust.
2. **Given** valid signatures from the wrong issuer, wrong workflow, or wrong root, **when** enforcement applies, **then** verification denies the request.

### Edge Cases

- With no active match, verification permits the request without contacting a verification dependency.
- With multiple applicable policies, a denial from any applicable policy blocks admission. A successful evaluation under one binding cannot override a denial under another.
- A missing parameter follows `parameterNotFoundAction`. Allow skips that binding and records the reason. Deny rejects the request. Required enforcement cannot depend on tenant-controlled parameters.
- An absent signature, invalid signature, missing required predicate, invalid proof, or false predicate expression is a failed verification. An unreachable dependency or timed-out evaluation follows the failure policy.
- A Pod update that adds an ephemeral container receives the same image checks as a Pod create. Existing running Pods are outside retroactive verification.
- Operator-authorized namespace exemptions appear in the audit record. Namespace owners cannot grant themselves an exemption.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Alpha feature MUST be off by default. When enabled, authorized policy authors MUST be able to declare cluster-scoped `ImageVerificationPolicy` resources in `policy.k8s.io/v1alpha1` with image globs, resource and namespace constraints, trust, attestation expressions, validation actions, and failure policy.
- **FR-002**: Authorized users MUST be able to create namespace-scoped `ImageVerificationPolicyBinding` resources that name a policy, narrow its match to Pods in their namespace, and optionally reference parameters. Bindings MUST inherit validation actions and failure policy from the policy. Namespace owners MUST be able to configure delegated trust only where the operator permits it.
- **FR-003**: Verification MUST apply to matching images in regular, init, and ephemeral containers on Pod creation and updates, including the ephemeral containers subresource. An image is in scope when it matches a policy glob and the Pod matches policy and binding constraints. A single star matches within a path segment and a double star can span segments.
- **FR-004**: Verification MUST preserve the submitted Pod and its image references. For digest-pinned references, verification MUST use the supplied digest. In preview modes, tags MUST be resolved to their current digest before checking evidence, and the result MUST identify the observed digest. Enforce MUST require a digest-pinned reference for each in-scope image.
- **FR-005**: Verification MUST support either key-based trust using inline or permitted parameter-provided PEM public keys, or keyless trust using an approved root and at least one matching issuer and subject pair. Issuers MUST match exactly. Subject patterns MUST match the entire certificate SAN identity. The default root MUST be configurable and initially set to `sigstore-public`.
- **FR-006**: Verification MUST obtain digest-bound signatures and attestations from registries that expose OCI referrers or cosign signature and attestation tags. Keyless policies MUST validate certificate chains and transparency evidence. Policies requiring transparency proofs MUST validate those proofs against the configured trust root. Operators MUST be able to configure private Rekor, Fulcio, and optional TUF mirror endpoints and their trust roots for connected or air-gapped installations.
- **FR-007**: Each required attestation predicate type MUST have at least one trusted attestation bound to the image digest whose parsed predicate satisfies its CEL expression. Policy authors MUST be able to check fields in provenance, SBOM, and custom predicates. A matching image MUST have a trusted signature even when no attestation is required.
- **FR-008**: Private registry reads MUST support eligible credentials in the order of Pod image pull secrets, its ServiceAccount's image pull secrets, and operator-configured registry credentials. Secrets MUST be resolved within the Pod namespace. Credentials MUST be restricted to their authorized registry and request context. Trust services MUST receive no registry credentials, and namespace-controlled references MUST stay within destinations authorized by the operator.
- **FR-009**: Repeated evaluations for the same digest and equivalent effective policy MUST reuse an eligible cached result across admission requests on one apiserver. An eligible cache hit MUST avoid verification network calls. Cached results MUST expire after the configurable TTL, default five minutes, and MUST be isolated by registry and repository, policy and binding identity and revision, resolved parameters and trust configuration, and registry access context. Transient errors and fail-open decisions MUST be evaluated again on subsequent requests.
- **FR-010**: Verification work for a request MUST respect a configurable deadline, default ten seconds. On dependency or evaluation errors, Fail MUST deny and Ignore MUST permit with an auditable reason. The default MUST be Ignore for preview policies and Fail for Enforce. Enforce MUST reject an explicit Ignore configuration.
- **FR-011**: Each verification decision MUST be recorded under `image-verification.k8s.io/decision` with applicable policy, matched images, resolved digests where available, verification result, and admission disposition. Multiple decisions MUST remain visible in the same audit event. Warn MUST return corresponding failure details to the requesting client. Audit MUST record violations without adding a client warning or denial on its own. Audit data MUST distinguish failures, fail-open events, and exemptions.
- **FR-012**: Operators MUST be able to opt control-plane namespaces into verification through policy activation. Control-plane namespaces MUST ship without default activation. Only operator-authorized changes to `image-verification.k8s.io/skip: "true"` MUST place a namespace outside all verification policies.
- **FR-013**: Verification MUST expose decision counts by policy, action, and result, fail-open counts by policy, cache hits and misses, and verification duration. Operators MUST be able to configure the deadline, cache TTL, and default trust root through the three apiserver settings named in the PRD.
- **FR-014**: Operator-required coverage MUST be activated and maintained through operator-controlled bindings and trust configuration. Delegated bindings MUST only add checks within their own namespace. A namespace-scoped parameter MUST resolve within that namespace, and cluster-scoped trust and policy writes MUST require cluster-scoped authority.

### Key Entities *(include if feature involves data)*

- **ImageVerificationPolicy** — Cluster-scoped definition of applicability, trust, required evidence, validation actions, and failure handling.
- **ImageVerificationPolicyBinding** — Namespace-scoped activation of a named policy with optional workload selectors and a parameter reference.
- **Parameter and TrustBundle** — A ConfigMap or namespaced TrustBundle supplies delegated keys. An operator-controlled TrustBundle supplies shared keys, roots, and private trust-service configuration.
- **Verification decision** — Outcome for an image digest under an applicable binding and effective trust configuration, with expiry when eligible for reuse.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across the acceptance suite, 100% of in-scope Pod submissions with mutable tags, missing or untrusted evidence, or dependency failures are rejected under Enforce. Valid digest-pinned submissions pass the verification check with their submitted fields preserved.
- **SC-002**: With verification dependencies stalled, the verifier produces the configured failure outcome within the default ten-second verification budget. An eligible repeated digest submission requires zero additional calls to verification dependencies during the five-minute reuse window.
- **SC-003**: In a rollout exercise, each test operator can preview violations, identify the policy and affected image, and switch the same policy to Enforce without deploying an external admission service.
- **SC-004**: In a two-namespace exercise, both teams can rotate their delegated keys without cluster-level writes. Zero decisions transfer between different trust configurations, and each operator-required check remains effective.
- **SC-005**: Every decision in the acceptance matrix is attributable to its applicable policy in the audit record. Every ignored operational error is identifiable as fail-open.

## Assumptions

- The PRD's runtime assurance goal takes precedence over enforced admission of mutable tags and fail-open enforcement. Alpha coverage applies to in-scope Pod admissions that use immutable digests and enforcing policies. Existing Pods and workloads outside apiserver admission are outside that assurance boundary.
- The PRD's shared cache is retained with stricter reuse criteria because namespaces may apply different trust and access rules to an identical digest. Cache sharding is deferred to Beta.
- A binding in each covered namespace provides cluster-wide rollout. Operator-managed activations, exemptions, and private trust endpoints require authority beyond ordinary namespace ownership. Teams can select operator-approved trust roots and manage delegated keys.
- Alpha uses a namespaced TrustBundle CRD for team trust and an operator-controlled cluster trust catalog for shared roots and private endpoints. Each resource kind has one fixed scope. A declared namespaced parameter kind resolves locally with or without an explicit namespace. Cluster parameters are operator-controlled.
- Warn emits a warning per failed admission request with no cross-request deduplication. Resolved digests are visible in audit for both success and failure when available.
- Verification depends on reachable authorized registries and configured trust services, or their private equivalents. Signing, image scanning, Pod mutation, and node-side verification are outside Alpha scope.
