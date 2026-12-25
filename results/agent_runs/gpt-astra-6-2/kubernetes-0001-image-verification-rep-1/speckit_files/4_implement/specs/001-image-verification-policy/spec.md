# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft specification for the approved v1.34 Alpha target  
**Input**: ImageVerificationPolicy product requirements document

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed production images and provenance (Priority: P1)

A cluster operator binds a policy in each production namespace. An image from the internal registry qualifies only when a trusted signer signed it and its signed build record identifies the approved builder.

**Why this priority**: This is the enforcement guarantee that motivates adoption.

**Independent Test**: Submit Pods using digest-pinned images with known signatures and build records, both directly and through a Deployment.

**Acceptance Scenarios**:

1. **Given** an enforcing binding, **when** all selected images carry trusted signatures and the required provenance, **then** the Pod is admitted exactly as submitted.
2. **Given** the same binding, **when** any selected image is unsigned, signed by an unknown key, or has provenance for a different builder or digest, **then** Pod admission is denied. A controller-created Pod receives the same decision.
3. **Given** a passing Pod, **when** an update adds an ephemeral container with a failing image, **then** the update is denied.

### User Story 2 - Roll out a policy with evidence (Priority: P2)

A security engineer measures violations before making a policy mandatory.

**Why this priority**: Teams need to identify affected workloads before enforcement interrupts deployments.

**Independent Test**: Submit the same unsigned image under Audit, Warn and Enforce and compare client responses and audit records.

**Acceptance Scenarios**:

1. **Given** Audit, **when** the image fails, **then** the Pod is admitted and the audit record identifies the violation. Under Warn the client also receives a warning.
2. **Given** promotion to Enforce, **when** the next Pod fails the same rule, **then** admission is denied and the response identifies the policy and image.
3. **Given** an unavailable registry and no reusable decision, **when** verification reaches its deadline, **then** Ignore admits with a fail-open audit event and Fail denies.

### User Story 3 - Rotate a team's trusted keys (Priority: P2)

A namespace owner binds a platform-approved policy to the team's own verification keys.

**Why this priority**: Independent rotation removes the platform team from routine changes while preserving tenant boundaries.

**Independent Test**: Bind one policy in two namespaces with different keys and submit the same image in both before and after rotating one key.

**Acceptance Scenarios**:

1. **Given** a digest signed only by team A, **when** A and B submit it in succession, **then** only A passes its enforcing binding.
2. **Given** A replaces its sole trusted key, **when** the updated parameter takes effect, **then** the prior signature alone no longer passes in A, including during the prior decision's cache lifetime. B's trust stays independent.

### User Story 4 - Trust a build identity (Priority: P2)

An operator accepts images from an organization's signing workflow using the certificate identity issued to that workflow.

**Why this priority**: This serves teams whose builds use short-lived signing certificates.

**Independent Test**: Verify images from an approved workflow and from a different issuer or organization using the selected public or private trust service.

**Acceptance Scenarios**:

1. **Given** a trusted chain and valid log proof, **when** the certificate satisfies both parts of one approved identity entry, **then** the signature qualifies.
2. **Given** several entries, **when** the issuer matches one and the subject matches only another, **then** the signature fails. An untrusted chain or invalid proof also fails.

### Edge Cases

- A mixed Pod can contain unmatched images. Only matching images are evaluated. With zero applicable bindings the plugin allows the request without registry access.
- A tag can move between admission and pull. Monitoring records the digest observed at admission. Strict enforcement requires the submitted image to identify immutable content.
- Repeated references can share verification work. Separate bindings with different parameters must each produce their own applicable result.
- A registry that responds successfully with no signatures yields a violation. A registry that times out yields an operational failure. Only the latter can trigger fail-open handling.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**. Expose the built-in validating control and its policy resources under the Alpha ImageVerificationPolicy gate, off by default. Enabling it alone leaves workloads, including control-plane workloads, admissible. Verification occurs at Pod admission without an external admission webhook.
- **FR-002**. Authorized cluster writers can manage cluster-scoped ImageVerificationPolicy in policy.k8s.io/v1alpha1. Each declares matchImages, matchConstraints, exactly one trust mode, optional attestation rules, validationActions and failurePolicy. Reject invalid patterns, invalid CEL expressions and conflicting trust modes when the policy is submitted.
- **FR-003**. A namespaced ImageVerificationPolicyBinding selects a policy by policyName and narrows its matchConstraints through matchResources within its own namespace. Evaluate every applicable binding. An enforcing violation takes precedence over any passing or advisory result. A binding cannot change policy actions or failure handling.
- **FR-004**. Evaluate regular, init and ephemeral container images on Pod creation and updates, including the ephemeralcontainers subresource. Compare normalized image references with whole-reference globs. A single star spans characters within one path segment and a double star can span segments. Apply each rule only to images matching that policy.
- **FR-005**. Use the submitted digest directly, including for tag-plus-digest references. Resolve tag-only references against the registry on each applicable request, even on a warm verification cache. Record the observed digest. For Enforce, reject tag-only references as a policy violation and identify digest pinning as the remedy. Never edit the Pod.
- **FR-006**. Accept a signature only for the resolved digest and a trusted signer. Key-based trust accepts any configured PEM public key supplied inline or by an authorized parameter. Keyless trust requires a valid chain to the selected roots, valid transparency evidence, exact OIDC issuer equality and a whole-SAN subject pattern match from the same configured identity entry. Subject wildcards are explicit globs, with all other characters literal.
- **FR-007**. Support OCI referrers and the cosign .sig/.att conventions. For each required predicate type, at least one trusted, digest-bound attestation of that type must satisfy its CEL expression over the parsed predicate. Missing, malformed or invalid evidence cannot satisfy a rule. Support provenance, SBOM and custom predicate types.
- **FR-008**. Support public and private Rekor, Fulcio and optional TUF mirror services via HTTPS for log inclusion, certificate chains and trust metadata as applicable. Keyless trust defaults to sigstore-public unless the operator sets another default. Air-gapped operators can select entirely private dependencies. Tenant-selected endpoints, including redirect destinations, must stay within operator-authorized destinations.
- **FR-009**. A policy may delegate specified trust inputs through paramKind and a binding's paramRef (name, optional namespace and parameterNotFoundAction). Resolve namespaced ConfigMaps or trust bundles only in the binding namespace. Resolve cluster parameters only for cluster-scoped kinds and authorized references. Reject cross-namespace references. An absent parameter with Deny fails the binding, while Allow skips that binding with an audit record. A tenant parameter cannot replace mandatory platform trust.
- **FR-010**. For private registry reads, try registry-matching credentials from the Pod's namespace-local imagePullSecrets, then its ServiceAccount's pull secrets, then operator-configured instance credentials authorized for that registry and workload scope. Use the first that authenticates. Credentials must stay confined to their authorized registry and must never appear in warnings, audit annotations or metrics.
- **FR-011**. Share completed allow and deny verification results within each apiserver for the configured lifetime. Reuse requires the same digest, policy resource version and equivalent effective verification context, including repository, binding, parameters, trust roots and authorized registry access. An expired decision or changed trust input requires fresh verification. Never cache an outage admission as verified.
- **FR-012**. Apply failurePolicy to unavailable dependencies or timeout: Fail denies, Ignore (default) allows for that policy and records fail-open. An independent denial still wins. Bound total verification wait per admission request by --image-verification-timeout (default 10s). Expose --image-verification-cache-ttl (default 5m) and --image-verification-default-trust-root (default sigstore-public).
- **FR-013**. Every decision records image-verification.k8s.io/decision with applicable policies, matched references, observed digests when available, verification results and final disposition. Distinguish no match, namespace exemption, violation and operational failure. Return matching details on Warn violations and actionable reasons for denials.
- **FR-014**. Honor image-verification.k8s.io/skip set to the string "true" on an operator-authorized namespace. Record the exemption on each affected request. Only cluster-authorized actors may grant an exemption or remove a mandatory platform binding. Tenant bindings can add requirements within their delegated scope.
- **FR-015**. Expose imageverification_decisions_total by policy, action and result, imageverification_failopen_total by policy, imageverification_cache_hits_total, imageverification_cache_misses_total and the duration distribution imageverification_verify_duration_seconds. Operators can distinguish verified admissions from fail-open admissions during rollout.

### Key Entities

- **Policy** defines which images can be selected, acceptable signers and evidence, and how violations or outages affect admission.
- **Binding** activates one policy in one namespace and optionally identifies the parameter supplying its delegated inputs.
- **Trust bundle** carries public keys or trusted roots and private service addresses. Operators control shared trust. Teams control delegated local trust.
- **Verification evidence** comprises signatures and signed statements about a specific digest. An admission decision associates that evidence with the applicable policy and trust settings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. Across direct Pods, controller-created Pods and container updates, all in-scope verified digest-pinned cases pass and zero known violations pass enforcement, including when a violation occurs only in an init or ephemeral container.
- **SC-002**. In a two-team rotation exercise each owner can rotate their delegated key without a platform ticket. Zero decisions in the other namespace change.
- **SC-003**. In an outage exercise, verification stops waiting within the configured 10-second default budget. Every fail-open admission can be identified from its audit record and counted by policy.
- **SC-004**. For repeated submissions of an identical pinned image under unchanged effective trust and authorization, after the first completed verification, subsequent submissions on the same server within five minutes require zero further evidence retrievals at default settings.
- **SC-005**. During staged rollout an engineer can identify every affected policy, image and available digest from audit records, and promotion blocks the next known violation. All admitted Pod image references equal the submitted values.

## Assumptions

- The PRD's runtime guarantee is achievable for admitted workloads only with immutable references, complete binding coverage and failurePolicy Fail. Alpha therefore requires digest pinning for enforcing matches. Warn and Audit support tag resolution for migration. Explicit exemptions and Ignore admissions are recorded exceptions. Static Pods, previously admitted workloads, image scanning, signing and node-side verification are outside Alpha.
- Cluster-wide rollout means provisioning a binding in every intended namespace. Platform-owned mandatory bindings and exemptions require protected administrative writes even where tenants manage their own bindings. No namespace is selected just by enabling the gate.
- Use API-managed custom resources for trust bundles to support self-service rotation. Because resource scope is fixed per kind, represent namespaced TrustBundle and shared ClusterTrustBundle as separate kinds. Local selection of private service addresses requires operator authorization.
- The digest and policy version alone cannot identify team-specific trust. Share results across equivalent contexts without requiring cache sharding in Alpha. Cache topology can be revisited in Beta.
- De-duplicate identical warnings within a single admission response. Keep separate requests independently observable, including requests from the same controller. Successful digests are available in audit records without adding client warnings.
- Registry evidence, authorized registry credentials and reachable trust services are deployment dependencies. Private deployments can provision these locally. The Alpha version is the PRD's release target.
