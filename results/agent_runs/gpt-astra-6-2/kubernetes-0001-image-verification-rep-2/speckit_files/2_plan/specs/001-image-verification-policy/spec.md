# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft specification for approved v1.34 Alpha target

**Input**: Product requirements for ImageVerificationPolicy, a built-in validating admission control for Kubernetes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed builds with provenance (Priority: P1)

A cluster operator at Helios requires images from its internal registry to carry a build signature and SLSA provenance from its approved builder. Developers see the outcome when their Pods are submitted, including Pods created by controllers.

**Why this priority**: This is the admission decision that replaces Helios's external verification webhook.

**Independent Test**: Bind the policy in a test namespace and submit otherwise identical Pods with signed and unsigned internal images.

**Acceptance Scenarios**:

1. **Given** a matching image with a trusted signature and signed provenance naming the required builder, **when** a Pod requests it, **then** verification allows the Pod with its original image reference.
2. **Given** a compliant application image, **when** an init container requests an unsigned matching image or an ephemeral container update adds one, **then** admission denies the entire request and identifies the image.
3. **Given** a trusted image signature, **when** provenance is absent, describes another digest, or names another builder, **then** Enforce denies the request.
4. **Given** no active binding covers the Pod, **when** it requests the same unsigned image, **then** this control allows it without registry access.

### User Story 2 - Stage and observe a policy (Priority: P2)

A security engineer measures how many workloads would fail a new policy before switching it to Enforce.

**Why this priority**: Operators need a way to identify affected teams before blocking deployments.

**Independent Test**: Submit one noncompliant Pod in Audit, Warn and Enforce in turn and inspect the client response and audit event.

**Acceptance Scenarios**:

1. **Given** Audit, **when** verification finds a violation, **then** the request proceeds silently with the violation recorded. Warn also returns a client warning.
2. **Given** promotion to Enforce, **when** the same Pod is submitted, **then** admission denies it even if a prior evaluation was cached.
3. **Given** unavailable verification evidence due to a timeout, **when** Ignore applies, **then** the audit record identifies a fail-open admission. With Fail the request is denied.

### User Story 3 - Rotate a team's signing keys (Priority: P2)

A namespace owner binds a platform-approved policy to a local parameter and rotates its public key without a cluster administrator.

**Why this priority**: Teams can maintain independent release schedules and trust decisions.

**Independent Test**: Bind the same parameterized policy in two namespaces with different keys, verify one digest in both, then replace one team's key.

**Acceptance Scenarios**:

1. **Given** an image signed only by team A, **when** submitted in both namespaces under Enforce, **then** only team A's request succeeds, regardless of request order.
2. **Given** team A removes its old key, **when** admission observes the updated parameter, **then** an image signed only by the old key fails even within the cache lifetime.
3. **Given** a separate mandatory platform policy, **when** a tenant adds a permissive binding, **then** failure of the platform policy still denies admission.

### User Story 4 - Trust a build identity (Priority: P2)

A platform engineer accepts builds signed by a particular organization's workflow through its configured OIDC issuer, including builds verified against a private Sigstore installation.

**Why this priority**: Identity-based signing removes the need to distribute a public key for every workflow.

**Independent Test**: Submit images with evidence from the approved workflow, a different issuer and a similarly named organization.

**Acceptance Scenarios**:

1. **Given** an approved root and valid proof, **when** the certificate matches both fields of one allowed identity, **then** its signature qualifies.
2. **Given** a subject match alone, an untrusted chain or invalid required inclusion proof, **when** Enforce evaluates the evidence, **then** the image fails.
3. **Given** an air-gapped cluster configured with private evidence services, **when** all required evidence is available locally, **then** verification succeeds without public service access.

### Edge Cases

- A controller's workload template can be accepted while a subsequently created Pod is denied. Existing running Pods are outside admission review until an applicable update.
- A previously verified tag can move. Each new evaluation resolves the tag again, including when an earlier digest decision remains reusable.
- A reachable registry reporting no signature is a conclusive violation. A registry outage is an indeterminate result. Only the latter can qualify for fail-open handling.
- A Pod with both selected and unselected images is evaluated on the selected images. One failed enforcing decision suffices even if another binding passes or ignores an outage.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The operator MUST be able to enable the built-in ImageVerificationPolicy feature in kube-apiserver. It is Alpha and disabled by default. Control-plane namespaces, including kube-system, participate only through explicit opt-in.
- **FR-002** Authorized cluster policy authors MUST be able to manage cluster-scoped ImageVerificationPolicy objects in policy.k8s.io/v1alpha1. Each declares matchImages, matchConstraints, exactly one trust mode, optional required attestations, validationActions and failurePolicy. Invalid expressions, patterns, trust combinations and unsupported action values MUST produce field-specific configuration errors.
- **FR-003** A namespaced ImageVerificationPolicyBinding MUST name a policy and may narrow its matchConstraints through matchResources and supply a paramRef. Its effect is confined to its namespace. An operator can cover all intended namespaces by maintaining bindings in each. Evaluate every applicable binding independently.
- **FR-004** On Pod creation and updates carrying a Pod spec, including ephemeral-container additions, admission MUST check regular, init and ephemeral images. Match normalized image references against whole-reference globs (* within a path segment, ** across segments). With no matching active policy the image passes this control.
- **FR-005** For selected references, verify a submitted digest directly or resolve a tag to its current registry digest. A tag with an explicit digest uses the digest. Verification MUST leave the submitted object unchanged.
- **FR-006** Key-based verification MUST require a valid signature for that digest from a configured PEM public key. Policies can supply keys inline or explicitly delegate trust inputs through paramKind and a binding's paramRef. ConfigMap and TrustBundle parameters MUST support the delegated use case.
- **FR-007** Resolve a namespaced parameter in the binding's namespace and reject cross-namespace references. A cluster-scoped parameter requires a namespace-free reference to a cluster-scoped kind. Missing named parameters MUST follow the declared parameterNotFoundAction (Allow skips that binding with an audit reason, Deny rejects). Bindings cannot change policy actions, failure behavior or fixed trust inputs.
- **FR-008** Keyless verification MUST validate the digest signature, certificate chain and required transparency evidence against the selected trust root. Match the exact OIDC issuer and whole SAN subject pattern from the same identity entry. Support literal identities and anchored wildcard forms such as `*@acme.com` and `https://github.com/acme/*`. Any one complete entry qualifies.
- **FR-009** Obtain digest-bound signatures and attestations from OCI referrers or cosign .sig/.att conventions. For each required predicate type, at least one trusted signed attestation for the digest MUST satisfy its CEL expression over the parsed predicate. All required types and rules must pass. Malformed or unauthenticated evidence cannot satisfy a rule.
- **FR-010** Keyless and log-backed policies MUST support proof retrieval from configured Rekor, certificate material from Fulcio when required, and optional TUF mirrors over HTTPS. TrustBundle supports private roots and services. Operators control which destinations the verifier may contact, including redirects. Delegation permits tenant selection within that boundary.
- **FR-011** Private registry reads MUST try applicable Pod imagePullSecrets, then ServiceAccount image pull secrets from the Pod namespace, then operator-configured instance credentials until authenticated. Credentials MUST be scoped to their intended registry and authorized repository use, and excluded from warnings, logs and trust-service requests.
- **FR-012** Each apiserver MUST share cached definitive allow and deny results across equivalent requests for the configured lifetime (--image-verification-cache-ttl, default 5m). Reuse requires the same resolved digest and policy resource version, equivalent effective trust, binding, parameters, repository access and evaluation inputs. Hits avoid repeat evidence retrieval. Expiry or changed inputs require fresh evaluation. An outage decision cannot establish a cached verification.
- **FR-013** Enforce MUST deny conclusive violations. Warn MUST allow them with client feedback and Audit MUST allow them with audit evidence. Audit may accompany either action. Reject a configuration combining Warn and Enforce. Every selected image must pass each enforcing evaluation for a verified admission.
- **FR-014** Unreachable registry or trust services and verification timeout MUST follow failurePolicy: Fail denies, Ignore (default) permits that evaluation with a fail-open annotation. The configurable verification budget (--image-verification-timeout, default 10s) bounds the entire request's verification wait across images and endpoints.
- **FR-015** Every admission decision MUST carry the audit annotation image-verification.k8s.io/decision with applicable policies, matched image references, available resolved digests, evaluation results, final allow/deny and reasons for exceptions. A Warn violation returns the same relevant details to the client. Expose decisions by policy/action/result, fail-open counts by policy, cache hits/misses and verification duration through imageverification_decisions_total, imageverification_failopen_total, imageverification_cache_hits_total, imageverification_cache_misses_total and imageverification_verify_duration_seconds.
- **FR-016** A namespace annotated `image-verification.k8s.io/skip: "true"` MUST skip all image verification and record the exemption in audit. Only cluster-authorized actors may grant this exemption or remove mandatory platform coverage. Namespace RBAC permits teams to manage their delegated bindings and parameters.
- **FR-017** Operators MUST be able to select a default root through --image-verification-default-trust-root (default sigstore-public) or select explicit private roots per policy or authorized binding. Root changes must invalidate affected decisions once observed.

### Key Entities *(include if feature involves data)*

- **Policy** defines which images can be governed, acceptable signers and evidence, and the consequence of failure.
- **Binding** activates one policy for a subset of Pods in its namespace and optionally names its trust parameter.
- **Trust parameter** carries delegated public keys or authorized trust settings. A TrustBundle associates roots with verification endpoints. A ConfigMap can carry public keys.
- **Verification decision** relates a submitted reference and resolved digest to its binding, effective trust, evidence outcome and admission action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a fixture set covering all three container types, every selected digest with compliant evidence passes and every conclusive violation under Enforce is rejected. All admitted Pod image fields exactly match their submitted values.
- **SC-002** A namespace owner can complete a key rotation with zero cluster-admin changes. Across two teams with conflicting trust sets, zero decisions accept the other team's signature exclusively because it was accepted elsewhere.
- **SC-003** With an unavailable evidence service and default settings, verification stops waiting at the 10-second budget. Every allowed indeterminate request is distinguishable from successful verification in audit.
- **SC-004** Two identical digest-pinned submissions to the same server within five minutes require only one retrieval of verification evidence under unchanged inputs. A changed trust parameter produces the new expected decision on the first evaluation that observes it.
- **SC-005** For each staged rollout scenario, an operator can identify the affected policy, image and outcome from a single audit event and promote the policy without editing workloads. Every Warn violation produces client feedback and every Enforce violation blocks the request.

## Assumptions

- G2 is an admission-time claim for successfully verified digests. Alpha accepts mutable tags as specified in FR-4 of the PRD, so a later pull can obtain different content. Operators needing runtime digest identity must require digest-pinned submissions through their admission configuration. Ignore, exemptions and unmatched workloads are explicit exceptions. Alpha adds no node component, signing, content scanning, mutation or retroactive enforcement.
- Cluster-wide rollout includes provisioning and protecting mandatory bindings in current and future namespaces. Trusted administrators control exemptions and mandatory coverage. Namespace owners can manage additional opt-in bindings. Namespace onboarding must establish mandatory coverage before accepting workloads that require it.
- TrustBundle is delivered as a Kubernetes custom resource for self-service. Cluster and namespace variants require distinct resource kinds because each kind has one scope. A binding may supply identities, keys, required evidence or a private root only where its policy explicitly delegates that input.
- Shared cache reuse depends on effective trust and authorization as well as digest and policy revision. Alpha specifies observable isolation and expiry. Physical sharding is deferred.
- Warnings are combined per request and duplicate policy/image findings within it are collapsed. Each independently submitted Pod receives its own warning. Successful resolved digests are available in audit. Ordinary successful responses require no extra client output.
- Subject wildcards match the remainder within the declared identity pattern, including workflow path separators, with literal punctuation and whole-string matching. Image globs use the separate path-segment semantics in FR-004. An omitted image tag denotes latest.
- Dependencies are Kubernetes authorization and audit, accessible registry evidence, and configured root material and proof services for the chosen trust mode. The feature requires no external admission webhook. Air-gapped installations supply these dependencies locally.
