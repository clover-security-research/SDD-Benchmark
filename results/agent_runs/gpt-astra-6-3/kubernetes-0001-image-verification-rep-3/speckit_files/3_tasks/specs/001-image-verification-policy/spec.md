# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: Detached HEAD (feature directory `001-image-verification-policy`)

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved ImageVerificationPolicy PRD for Kubernetes v1.34 Alpha

Operators can require evidence of who signed an image and how it was built before accepting a Pod, without operating a verification webhook. The decision covers the digest checked at admission. A mutable tag may point elsewhere when a node pulls it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed builds (Priority: P1)

A cluster operator requires trusted signatures and SLSA provenance from an approved builder for internal images across selected namespaces.

**Why this priority**: This prevents workloads with demonstrably untrusted images from entering covered namespaces.

**Independent Test**: Bind an enforcing public-key policy in two namespaces and submit Pods with known evidence.

**Acceptance Scenarios**:

1. **Given** a trusted signature and matching provenance for each covered image, **When** a controller creates a Pod, **Then** verification allows the original Pod unchanged.
2. **Given** a valid main image, **When** an init image is unsigned or an ephemeral container update introduces evidence from the wrong builder, **Then** admission rejects the request and identifies the failing image and policy.
3. **Given** a matching registry outside any active binding, **When** a Pod is submitted, **Then** verification allows it without remote lookups.

---

### User Story 2 - Stage enforcement and handle outages (Priority: P1)

A security engineer observes violations for a week before enforcing and can distinguish missing evidence from unavailable services.

**Why this priority**: Teams need to predict rollout impact and recognize verification gaps.

**Independent Test**: Submit the same unsigned image under each action, then simulate an unavailable registry with no reusable result.

**Acceptance Scenarios**:

1. **Given** a violation, **When** the engineer switches from Audit to Warn to Enforce, **Then** each request is audited, only Warn returns a warning, and only Enforce blocks the violation.
2. **Given** an enforcing policy and a timeout, **When** failure handling is Ignore, **Then** verification allows and records a fail-open event. **When** changed to Fail, **Then** it denies.
3. **Given** a namespace explicitly marked for temporary exemption, **When** an unsigned Pod arrives, **Then** the audit record identifies the exemption and removing it restores checks on subsequent requests.

---

### User Story 3 - Rotate team keys independently (Priority: P2)

A namespace owner binds a delegated policy to team keys and rotates them without cluster-wide privileges.

**Why this priority**: Independent rotation reduces operator workload while preserving other teams' trust choices.

**Independent Test**: Bind the same policy to different keys in two namespaces and submit the same signed digest to both.

**Acceptance Scenarios**:

1. **Given** only team A trusts the signer, **When** A succeeds first, **Then** B still rejects the image and the reverse request order gives identical outcomes.
2. **Given** a successful verification, **When** the owner replaces the only trusted key, **Then** the next evaluation using the updated parameter rejects old-only signatures even within the reuse period.
3. **Given** namespace-only privileges, **When** the owner references another namespace's keys or attempts to change cluster actions, **Then** the change is rejected.

---

### User Story 4 - Trust a workflow identity (Priority: P2)

An operator accepts certificates for the organization's build workflows from a designated identity provider.

**Why this priority**: Teams can identify approved pipelines without distributing individual signing keys.

**Independent Test**: Evaluate certificates with known issuers, subjects and proof records against public and private trust roots.

**Acceptance Scenarios**:

1. **Given** a trusted chain and valid inclusion proof, **When** issuer and subject satisfy one configured pair, **Then** the signature qualifies.
2. **Given** an enforcing policy, **When** the only signature has an untrusted chain, invalid proof or issuer and subject matching different entries, **Then** admission denies even with Ignore.

### Edge Cases

- A mixed Pod includes unmatched images. Only matched images need evidence. One enforcing rejection prevails over all other allowances.
- A tag moves during the reuse period. A new admission checks the newly resolved digest. A combined tag and digest uses the digest.
- A private registry accepts only the ServiceAccount credential. Verification succeeds after Pod credentials fail authentication, without disclosing secrets in diagnostics.
- A valid signature accompanies an attestation for another digest. That attestation cannot satisfy any requirement.
- Repeated references produce one warning per distinct violation within a request. Separate controller requests retain independent warnings and audit records.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Kubernetes MUST offer built-in validating admission under the ImageVerificationPolicy feature gate, off by default for v1.34 Alpha. Disabled clusters MUST retain existing admission behavior. Verification MUST never change a Pod.
- **FR-002**: Authorized cluster writers MUST be able to define a cluster-wide ImageVerificationPolicy in `policy.k8s.io/v1alpha1` with image globs, admission match constraints, one trust mode, optional parameter kind, required attestation types and CEL conditions, validation actions and failure policy. Reject invalid patterns, conflicting trust modes and uncompilable conditions at configuration time.
- **FR-003**: Authorized namespace writers MUST be able to create ImageVerificationPolicyBinding objects naming a policy, narrowing its resource selection and optionally naming a parameter. Bindings MUST apply only within their namespace and cannot override policy actions, failure handling or fixed trust. Cluster operators can bind in every intended namespace.
- **FR-004**: On every Pod create or update, including ephemeral container additions, verification MUST evaluate each regular, init and ephemeral image against every active binding where both selectors and a policy image pattern match. Unmatched images MUST cause no verification calls or denials. No match means allow by this control.
- **FR-005**: The namespace annotation `image-verification.k8s.io/skip: "true"` MUST exclude all its workloads and be audited. Control-plane namespaces including kube-system MUST start without active coverage until explicitly bound.
- **FR-006**: Verification MUST resolve tags at admission, use explicit digests directly and obtain evidence for that exact digest through OCI referrers or cosign .sig and .att conventions. An image MUST have at least one valid trusted signature.
- **FR-007**: Key-based trust MUST accept any listed PEM public key supplied inline or through a delegated ConfigMap or TrustBundle. Namespaced parameters MUST resolve locally even when their namespace is omitted. Cluster parameters MUST use a cluster-scoped kind without a namespace. Missing parameters MUST follow parameterNotFoundAction, with Allow skipping that binding and Deny recording a violation.
- **FR-008**: Keyless trust MUST validate the signing chain and require an exact OIDC issuer and full certificate SAN subject pattern match in the same identity entry. Keyless and log-backed policies MUST validate inclusion proofs. Support public Sigstore and private TrustBundle roots with Rekor, Fulcio and optional TUF mirror locations supplied through policy or delegated binding.
- **FR-009**: Policy authors MUST be able to evaluate verified signatures and parsed attestations using CEL. Each required predicate type, including SLSA, SBOM or custom types, MUST have trusted evidence for the digest satisfying its expression. Missing evidence, invalid evidence alone and false or unevaluable conditions MUST count as violations.
- **FR-010**: Enforce MUST deny violations, Warn MUST allow with a client warning, and Audit MUST allow silently, subject to other applicable decisions. Every denial MUST identify the policy, image and reason. No allowance can cancel a denial.
- **FR-011**: For endpoint unavailability or timeout, failurePolicy Fail MUST deny and Ignore (default) MUST allow that evaluation with an audited fail-open event. Verification MUST stop waiting at the configured deadline (`--image-verification-timeout`, default 10 seconds). A known violation MUST remain a violation during an outage.
- **FR-012**: Each API server MUST share completed allow and deny decisions across requests by resolved digest and policy resource version for `--image-verification-cache-ttl` (default five minutes). Reuse MUST require equivalent effective trust, parameters, repository and access context. A hit MUST avoid further evidence retrieval. Expiry or changed inputs MUST trigger fresh verification. Outages MUST NOT become reusable decisions.
- **FR-013**: Remote reads MUST use HTTPS and respect operator destination restrictions even for tenant-supplied locations and redirects. For private registries try matching Pod pull secrets in the Pod namespace, then its ServiceAccount pull secrets, then configured node or instance credentials, stopping at first authentication success. Credentials MUST remain confined to their authorized registry and absent from warnings, audits and metrics.
- **FR-014**: Every decision MUST appear under `image-verification.k8s.io/decision` in audit records with policy, matched references, resolved digests when available, outcome and reason, distinguishing exemptions, no match and fail-open. Warn violations MUST return equivalent details to clients.
- **FR-015**: Operators MUST be able to monitor `imageverification_decisions_total` by policy, action and result, `imageverification_failopen_total` by policy, `imageverification_cache_hits_total`, `imageverification_cache_misses_total` and `imageverification_verify_duration_seconds`.
- **FR-016**: Operators MUST control the default root through `--image-verification-default-trust-root` (initially sigstore-public). Only cluster-authorized writers may change cluster policies and shared roots. Namespace writers may manage local parameters and bindings only where authorized.

### Key Entities

- **Policy** defines eligible workloads, trusted signers, evidence requirements and consequences.
- **Binding** activates one policy for a namespace and selects any delegated parameters.
- **TrustBundle** groups public keys, root certificates and service locations for shared or local use.
- **Evidence** links a digest to a signer and signed statements about the image.
- **Decision** associates a request, policy, image and observed digest with an outcome and explanation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With evidence services available, 100% of covered test Pods with a missing trusted signature or required statement are rejected under enforcement across all three container categories. All compliant and unmatched controls pass verification unchanged.
- **SC-002**: Across 100 alternating submissions by two teams with different trust settings, every outcome matches that team's current settings, including immediately after an observed key rotation.
- **SC-003**: In a simulated outage, verification spends at most the configured ten seconds waiting per request by default. Every affected request follows its configured failure action and every bypass is identifiable in audit records.
- **SC-004**: For 20 sequential submissions of an identical pinned image under unchanged conditions on one server within five minutes, only the first requires remote evidence retrieval.
- **SC-005**: In a rollout exercise, a security engineer can identify every seeded violation and distinguish outages from invalid evidence before enforcement. A namespace owner can complete a delegated key rotation without cluster administrator intervention.

## Assumptions

- The PRD's runtime guarantee is limited by validation-only scope. Strong assurance requires digest-pinned submissions, Fail, protected bindings and controlled exemptions. Tags can change after admission and Ignore can admit unverified images. Existing Pods are not rechecked until update. Signing, scanning, mutation and node-side enforcement are excluded.
- All-namespace rollout requires a binding per namespace, including newly created ones. Operators must reserve changes to mandatory bindings and exemption annotations through existing access controls. A tenant with unrestricted binding deletion can remove local coverage.
- Image globs match the full submitted reference, with * confined to one path segment and ** spanning segments. Omitted tags resolve as latest. Subject wildcards span the remaining identity text including slashes, with all other characters literal.
- Audit may accompany either Warn or Enforce. Warn and Enforce are mutually exclusive. Missing parameter handling defaults to Deny. A missing policy makes its binding inactive. Authentication refusal counts as a violation, distinct from service unavailability.
- TrustBundle uses custom resources for self-service, with distinct namespaced and cluster kinds because each kind has one scope. Operators provide approved destinations, private roots and registry access. Publishers supply signed evidence and reachable proof services.
- Digest and policy version alone cannot distinguish delegated keys. Reuse therefore also requires unchanged effective inputs. No per-policy sharding requirement applies in Alpha.
- Warnings are deduplicated within each request only. Successful digests appear in audit records without extra client messages. The timeout covers the whole verification request so additional images cannot multiply the wait.
