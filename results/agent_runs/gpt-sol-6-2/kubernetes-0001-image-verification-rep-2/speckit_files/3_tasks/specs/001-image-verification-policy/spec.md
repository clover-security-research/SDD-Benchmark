# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved ImageVerificationPolicy PRD, targeting Kubernetes v1.34 Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed and attested images (Priority: P1)

As a cluster operator, I require trusted signatures and approved provenance for images from my internal registry.

**Why this priority**: It prevents workloads from running unverified releases.

**Independent Test**: Bind an enforcing policy and submit Pods with valid, missing, and invalid verification evidence.

**Acceptance Scenarios**:

1. Given a matching digest-pinned image with a trusted signature and compliant provenance, when a Pod is submitted, then it is admitted unchanged and the digest is audited.
2. Given a Pod with any matching unsigned image, invalid attestation, or mutable tag, when it is evaluated under enforcement, then admission is denied with the policy, image, and reason.
3. Given no applicable policy, when a Pod is submitted, then image verification neither contacts external services nor blocks admission.

### User Story 2 - Stage enforcement (Priority: P2)

As a platform security engineer, I measure policy violations before enforcing a new policy.

**Why this priority**: It gives teams time to fix releases before enforcement affects deployment.

**Independent Test**: Submit the same noncompliant image under Warn, Audit, and Enforce.

**Acceptance Scenarios**:

1. Given Warn, when verification finds a violation, then the request is admitted with a warning and audit record. Audit alone admits and records the violation without a client warning.
2. Given a registry outage, when a request is evaluated, then Fail denies and Ignore admits for that policy evaluation, with the outage and outcome recorded.

### User Story 3 - Manage namespace trust (Priority: P2)

As a namespace owner, I bind a cluster-approved policy to my team's public key and rotate it independently.

**Why this priority**: Teams can manage their own signing lifecycle within the platform's trust boundaries.

**Independent Test**: Bind the same policy in two namespaces using different keys and submit the same digest to each.

**Acceptance Scenarios**:

1. Given different namespace keys, when the same image signed by only one key is submitted to both namespaces, then only the namespace trusting that key passes, regardless of request order.
2. Given a rotated key or deleted binding, when the next admission observes the change, then a prior decision cannot substitute for the current configuration.
3. Given a mandatory operator-controlled binding, when a namespace owner adds a permissive binding or changes namespace metadata, then the mandatory policy still applies.

### User Story 4 - Enforce keyless build identities (Priority: P2)

As a cluster operator, I restrict images to builds signed by an approved workflow identity and issuer.

**Why this priority**: It supports short-lived signing identities and private Sigstore deployments.

**Independent Test**: Verify signatures with matching and mismatching certificate identities and log evidence.

**Acceptance Scenarios**:

1. Given a trusted chain, valid required log evidence, and a matching issuer and subject pair, when the Pod is evaluated, then the signature satisfies the keyless trust rule.
2. Given the correct subject under a different issuer, an untrusted chain, or invalid required log evidence, when the Pod is evaluated, then that signature cannot satisfy the rule.

### Edge Cases

- Mixed matching and unmatched images, repeated references, injected sidecars, and ephemeral-container additions.
- Missing or malformed parameters, invalid CEL, malformed evidence, conflicting binding decisions, and audit records for partial evaluation.
- Tags changing between admissions, policy or trust rotation within the cache lifetime, and access to the same digest through distinct private repositories.
- A registry or trust endpoint timing out, and unavailable dependencies in an air-gapped cluster.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Cluster-authorized users MUST be able to declare a cluster-scoped Alpha `ImageVerificationPolicy` with image globs, resource matching constraints, one trust mode, optional required predicate types and CEL conditions, validation actions, and failure policy. Invalid configuration MUST produce actionable errors.
- **FR-002**: Authorized users MUST be able to activate policies through namespaced `ImageVerificationPolicyBinding` objects that name a policy, optionally narrow matching within their namespace, and optionally reference parameters. Namespaced references MUST stay in the binding namespace. Cluster parameters MUST be explicitly authorized by the policy and protected by cluster RBAC. Bindings MUST respect the configured missing-parameter action and MUST NOT override policy actions or failure behavior.
- **FR-003**: Verification MUST evaluate final Pod creates and updates, including ephemeral-container updates, across regular, init, and ephemeral containers. An image is in scope only when its reference matches a policy glob and the Pod matches both policy constraints and an active binding. Every applicable enforcing evaluation MUST pass unless explicitly skipped or failed open. Unmatched images MUST be outside verification scope.
- **FR-004**: Verification MUST leave the submitted workload unchanged. For Warn and Audit evaluations, tags MUST be resolved to their current digest before checking evidence. Enforce MUST require an immutable digest reference for every matched image and verify evidence for that digest. A combined tag-and-digest reference is evaluated by its digest.
- **FR-005**: Verification MUST obtain digest-associated signatures and attestations from supported OCI referrers or cosign conventions. It MUST require a trusted signature and expose only authenticated, digest-bound evidence to CEL. Every required predicate type MUST have at least one authenticated attestation satisfying its expression. Parsed predicates MUST support field-level checks, including provenance, SBOM, and custom predicates.
- **FR-006**: Key-based trust MUST support inline PEM public keys and authorized parameter keys from ConfigMaps or TrustBundles. Keyless trust MUST validate the certificate chain, required transparency evidence, and any configured pair of exact issuer and glob-matched SAN subject. Policies requiring transparency evidence MUST check it before accepting a signature.
- **FR-007**: Operators MUST be able to select public Sigstore trust by default or configure private Fulcio, Rekor, and optional TUF endpoints and roots through TrustBundles. Namespace parameters MAY supply private trust within cluster-approved destinations and policy-defined delegation. Outbound requests MUST use HTTPS, validate destinations including redirects, and prevent access to unapproved control-plane or internal services.
- **FR-008**: For private registries, authorized credential sources MUST be tried in order from Pod image pull secrets, ServiceAccount image pull secrets, then operator-configured registry credentials. Namespace credentials MUST stay within their authorized namespace and repository scope. Operator credentials MUST require explicit registry and namespace authorization. Registry credentials MUST only be sent for their authorized registry purpose and MUST be excluded from audit, warnings, and metrics.
- **FR-009**: Decisions MUST be reusable across requests on the same apiserver for an equivalent repository, digest, policy version, effective binding and parameter configuration, trust state, and credential authorization context. Eligible hits MUST return the prior decision without refetching evidence. Entries MUST expire after the configured TTL, default five minutes. Changes to effective trust or authorization MUST prevent reuse. Transient verifier errors MUST remain eligible for retry.
- **FR-010**: Each policy MUST support Fail and Ignore, defaulting to Ignore, for operational verification errors, including timeouts and unreachable dependencies. Fail MUST deny a request when the applicable evaluation encounters such an error. Ignore MUST record the fail-open result and permit that evaluation. Definitive violations such as missing required evidence, invalid evidence, and mutable references under Enforce MUST follow validation actions independently of failure policy. The configurable verification budget defaults to ten seconds per admission request.
- **FR-011**: Enforce MUST deny violations, Warn MUST return client warnings for violations, and Audit MUST record violations while permitting admission for that evaluation. Every decision MUST be represented in `image-verification.k8s.io/decision` with policy, matched images, available digests, outcome, and applicable error or skip reason. Warnings MUST report the same fields for relevant violations. Multiple decisions MUST remain distinguishable. Operators MUST have decision counts by policy, action, and result, fail-open counts by policy, cache hit and miss counts, and verification latency measurements.
- **FR-012**: Alpha MUST be opt-in via the `ImageVerificationPolicy` feature gate and ship with no policies active in control-plane namespaces. Operators MUST be able to configure timeout, cache TTL, and default trust root using `--image-verification-timeout`, `--image-verification-cache-ttl`, and `--image-verification-default-trust-root`. The namespace skip annotation `image-verification.k8s.io/skip: "true"` MUST take effect only through operator-controlled authorization and MUST be audited when honored.
- **FR-013**: Operators MUST be able to enforce mandatory policy across selected namespaces through bindings managed under cluster-operator control, including in namespaces where tenants can write their own bindings. Tenants MUST be unable to modify, remove, or narrow operator-controlled enforcement or bypass it through tenant-controlled namespace labels or skip annotations.

### Key Entities *(include if feature involves data)*

- **ImageVerificationPolicy** — Cluster-defined matching, trust, attestation checks, actions, and failure behavior. Alpha API group and version requested by the PRD is `policy.k8s.io/v1alpha1`.
- **ImageVerificationPolicyBinding** — Namespace activation of a policy with optional narrower selectors and parameter reference.
- **Parameter and TrustBundle** — Authorized key material or private trust configuration, with explicit ownership and scope.
- **Verification evidence** — Signed statements, certificates, and transparency material associated with a repository and immutable image identity.
- **Verification decision** — Outcome for an image under an effective binding, including audit data and a bounded period for reuse.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across the admission acceptance suite, every in-scope digest with compliant evidence is admitted unchanged, and every enforcing violation is rejected, including violations in init and ephemeral containers.
- **SC-002**: In a multi-namespace rollout, the same digest produces the correct independent result for each namespace before and after key rotation, with zero cross-namespace reuse of decisions under different trust or access.
- **SC-003**: With default settings and an unresponsive dependency, verification reaches the configured disposition within the ten-second verification budget, and every fail-open event is auditable.
- **SC-004**: Repeated equivalent digest-pinned submissions within five minutes reuse the first definitive result without another evidence fetch, including requests from different users with equivalent authorized access.
- **SC-005**: In a rollout exercise, an operator can identify every seeded violation from warnings or audit and promote the same policy from observation to enforcement without changing workload manifests during the promotion.
- **SC-006**: Two namespace owners can each activate and rotate their team's trust independently without cluster-wide write access, while every seeded attempt to weaken operator-controlled enforcement is rejected or ineffective.

## Assumptions

- The PRD's runtime guarantee applies to newly admitted Pods and image changes under a matching Enforce policy with Fail, current policy state, and no operator exemption. Ignore explicitly trades assurance for availability. Existing running workloads, workloads outside API admission, signing, image content scanning, Pod mutation, and node-side changes are outside Alpha scope.
- An unchanged mutable tag cannot guarantee which digest the node pulls. Alpha resolves tags for observation and requires digest-pinned inputs for enforcement, preserving the validation-only constraint and the runtime assurance goal.
- The cache retains apiserver-wide sharing for equivalent requests. Digest and policy version alone cannot distinguish namespace trust, repository, or authorization. Policy edits and effective configuration changes invalidate reuse without requiring policy-level sharding. Tag resolution in observation modes remains current even when a digest decision is reusable.
- Tenant-owned bindings are additive. Cluster operators retain control of mandatory binding lifecycle, mandatory namespace selection, and exemptions. This ownership requirement takes precedence over unrestricted namespace-owner write grants for operator-controlled objects.
- TrustBundle is a Kubernetes object backed by CRDs in Alpha. Namespaced and cluster-scoped variants require distinct resource kinds because a resource has one scope. Namespaced references default to the binding namespace for namespaced kinds. Missing parameters configured as Deny cannot yield a successful verification.
- Image globs match the submitted reference case-sensitively. A single wildcard stays within one slash-delimited component, and a double wildcard may span components. Keyless subject globs match the entire SAN, with issuer and subject evaluated as a pair.
- Warnings are scoped to each admission response and repeated matches may be consolidated within that response. Controller-wide deduplication is deferred. Successful digest details appear in audit, while client warnings are reserved for applicable violations.
- Verification depends on reachable authorized registries and configured trust services, including private equivalents for air-gapped deployments. Tenant-owned trust material cannot expand allowed outbound destinations or access to credentials.
