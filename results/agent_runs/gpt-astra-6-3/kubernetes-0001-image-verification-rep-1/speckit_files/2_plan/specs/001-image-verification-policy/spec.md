# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: Detached checkout at `d576041686e`
**Created**: 2026-12-24
**Status**: Draft
**Input**: Approved ImageVerificationPolicy PRD for Kubernetes v1.34 Alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed images and build provenance (Priority: P1)

A cluster operator requires a trusted build signature and an SLSA statement identifying the approved builder for every selected internal image, without operating a verification webhook.

**Why this priority**: One unverified container can defeat a workload-wide requirement.

**Independent Test**: Bind an enforcing policy in a test namespace and submit Pods with known signed, unsigned and incorrectly attested images.

**Acceptance Scenarios**:

1. **Given** a trusted signature and matching provenance for each selected digest, **When** a Pod is created, **Then** verification allows it unchanged and records the digests.
2. **Given** a compliant main container, **When** an unsigned init container is included or an ephemeral container with the wrong builder is added, **Then** the entire request is denied and identifies the failing image and rule.
3. **Given** a Pod outside all bindings or containing only unmatched images, **When** it is submitted, **Then** verification allows it without contacting external services.
4. **Given** an accepted tag, **When** it points to an unsigned digest on a later Pod update, **Then** the new request is denied even while the previous result remains cached.

### User Story 2 - Roll out enforcement safely (Priority: P1)

A security engineer observes violations for a week before enabling enforcement and distinguishes outages from evidence failures.

**Why this priority**: Operators need to predict disruption and account for exceptions.

**Independent Test**: Submit the same unsigned image under each action, then simulate an unavailable registry with no reusable result.

**Acceptance Scenarios**:

1. **Given** a violation, **When** the engineer moves from Audit to Warn to Enforce, **Then** the client sees silent admission, admission with a warning, then denial. All three decisions appear in audit records.
2. **Given** an enforcing policy and a timeout, **When** failure handling changes from Ignore to Fail, **Then** the first request is allowed with a recorded exception and the second is denied.
3. **Given** an explicitly skipped namespace, **When** a controller creates a Pod there, **Then** the exemption is audited and no verification occurs.

### User Story 3 - Delegate team trust (Priority: P2)

A namespace owner binds a platform-approved policy to local keys and rotates them independently.

**Why this priority**: Delegation removes routine platform tickets while preserving other teams' trust choices.

**Independent Test**: Use two namespaces with the same policy and different keys, submitting the same pinned image in both.

**Acceptance Scenarios**:

1. **Given** only team A trusts the signer, **When** A succeeds and B submits immediately afterward, **Then** B is denied.
2. **Given** A replaces its key, **When** the change takes effect, **Then** the old signature alone fails immediately, the new one passes and B is unaffected.
3. **Given** a tenant binding, **When** its author selects another namespace's parameters or attempts to override enforcement, **Then** the write is rejected.

### User Story 4 - Trust a verified workflow identity (Priority: P2)

An operator accepts signatures from approved organizational workflows using public or private signing infrastructure.

**Why this priority**: Teams can rely on build identities without distributing individual signer keys.

**Independent Test**: Compare signed images from approved and unrelated workflows using a private trust root.

**Acceptance Scenarios**:

1. **Given** a trusted certificate chain and valid log evidence, **When** issuer and workflow match the same identity entry, **Then** the signature qualifies.
2. **Given** a mismatched issuer, unrelated workflow, untrusted chain or invalid proof, **When** no other signature qualifies, **Then** enforcement denies admission even with Ignore.

### Edge Cases

- A matching and an unmatched image share a Pod. Only the matching image requires evidence.
- Two bindings disagree. A passing binding or ignored outage cannot cancel an enforcing denial.
- A signed statement names another digest, lacks a required field or fails its expression. It cannot satisfy that requirement.
- An external service recovers after an ignored timeout. The next request retries verification.
- A private registry redirects to another host. Registry credentials must remain confined to their authorized destination.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Kubernetes MUST offer built-in validating admission under the Alpha `ImageVerificationPolicy` gate, disabled by default. Disabled clusters retain existing admission behavior. Enabling alone activates no policy, including in `kube-system` and other control-plane namespaces.
- **FR-002**: Authorized cluster writers MUST be able to manage cluster-scoped `policy.k8s.io/v1alpha1` ImageVerificationPolicy objects with image globs, resource and namespace constraints, one trust mode, optional attestation rules, validation actions and failure handling. Reject invalid patterns, invalid CEL expressions, unsupported actions and conflicting trust modes at write time.
- **FR-003**: Authorized namespace writers MUST be able to manage ImageVerificationPolicyBinding objects naming a policy, narrower resource selectors and an optional parameter reference. Each binding applies only within its namespace and within policy constraints. Only policy authors set actions, failure handling and permitted trust inputs.
- **FR-004**: On every Pod create and update, including controller requests and ephemeral container updates, verification MUST evaluate every regular, init and ephemeral image against every applicable policy and binding. At least one image glob must match for that image. Unmatched images impose no requirements. Verification MUST never change submitted fields.
- **FR-005**: A namespace annotated `image-verification.k8s.io/skip: "true"` MUST bypass all verification with an audited reason. Pod annotations cannot grant exemptions. Removing the namespace exemption restores normal selection on subsequent requests.
- **FR-006**: Resolve each distinct tag, including an implicit latest tag, to its current registry digest per request before reusing decisions. Use an explicit digest directly, including when a tag is also present. Obtain signatures and attestations for that digest through OCI referrers or cosign .sig/.att conventions.
- **FR-007**: Each selected image MUST have at least one valid signature for its digest under the effective trust configuration. Key-based policies accept listed PEM public keys inline or through authorized parameters. Keyless policies require a chain to a trusted root, valid transparency evidence and an exact OIDC issuer plus whole certificate SAN pattern match from the same configured pair.
- **FR-008**: Support the configured default root (`sigstore-public` initially) and private TrustBundle roots selected by policy or delegated binding. Obtain required Rekor inclusion proofs, Fulcio certificate material and optional TUF mirror metadata over HTTPS. Require valid inclusion evidence for all log-backed policies. Private configurations MUST work without public connectivity.
- **FR-009**: Evaluate CEL rules over verified evidence for the digest. For each required predicate type, at least one trusted signed statement for that digest MUST satisfy its expression over parsed predicate fields. Support SLSA, software bills of materials and custom predicates. Missing, invalid or false evidence cannot count as success.
- **FR-010**: Resolve named parameters according to the policy's declared kind and scope. Namespaced ConfigMaps and TrustBundles resolve only in the binding namespace, even when omitted. Cluster parameters require a cluster-scoped kind and no namespace. Respect parameterNotFoundAction, with Deny treating absence as a failed check and Allow skipping that binding with an audit reason. Malformed inputs cannot silently substitute default trust.
- **FR-011**: Restrict cluster trust changes to cluster-authorized writers and local changes to authorized namespace writers. Tenant-supplied keys, identities, requirements and endpoints MUST affect only explicitly delegated bindings. Restrict outbound requests to operator-permitted destinations, including redirects. Keep registry credentials out of trust service requests, diagnostics and audit records.
- **FR-012**: For private registry access try applicable Pod image pull secrets, then ServiceAccount pull secrets in the Pod namespace, then configured instance registry credentials. Use the first authenticating credential only for its authorized registry and repository scope.
- **FR-013**: Enforce MUST deny any definitive failed check. Warn MUST report failures to the client without independently blocking. Audit MUST record results without independently blocking. Aggregate all applicable decisions and preserve every enforcing denial.
- **FR-014**: Bound external verification by `--image-verification-timeout` (default 10 seconds). For unreachable services or timeouts, Fail produces a failed check and Ignore (default) permits that check with an explicit fail-open record. Missing signatures, invalid proofs, denied access and failed expressions are definitive failures. Never reuse an outage as a verified result.
- **FR-015**: Share completed allow and deny results across requests on one API server for `--image-verification-cache-ttl` (default five minutes). Require matching digest and policy resource version plus equivalent repository, access scope, binding, effective trust, parameters and evaluation inputs. Changes or expiry require fresh evaluation. Equivalent pinned requests within the lifetime MUST avoid repeat registry reads.
- **FR-016**: Record every decision under `image-verification.k8s.io/decision`, preserving all policy names, matched references, available digests, check outcomes, admission disposition and reasons for skips or ignored failures. Identify unresolved digests explicitly. Warn failures MUST return corresponding details. Denials MUST identify the affected image and unmet requirement.
- **FR-017**: Operators MUST be able to observe `imageverification_decisions_total` by policy, action and result, `imageverification_failopen_total` by policy, `imageverification_cache_hits_total`, `imageverification_cache_misses_total` and `imageverification_verify_duration_seconds`. Expose the default root choice through `--image-verification-default-trust-root`.

### Key Entities

- **Policy** defines eligible workloads, trusted signers, required evidence and consequences.
- **Binding** activates one policy for a namespace subset and selects permitted parameters.
- **Parameter** supplies delegated trust or requirements. A TrustBundle groups keys, trust anchors and service locations. A ConfigMap can supply team keys.
- **Verification decision** relates a submitted image and resolved digest to the applicable rules, evidence outcome and resulting action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a controlled admission suite, 100% of requests with a definitive enforcing violation are rejected across all three container categories. All compliant and out-of-scope controls pass verification unchanged.
- **SC-002**: In 100 alternating submissions across two teams with different keys, zero decisions reflect another team's authority, including after rotation.
- **SC-003**: During simulated outages, verification stops waiting within the default ten-second budget. All ignored outages are identifiable in audit records and no unrelated workload waits on the unavailable service.
- **SC-004**: After one successful pinned submission, 50 equivalent submissions within five minutes require zero additional registry reads under unchanged conditions on the same server.
- **SC-005**: A namespace owner completes binding and key rotation without platform intervention. A security reviewer can reconstruct every tested warning, denial and exemption from audit records alone.

## Assumptions

- **Assurance boundary**: The PRD's runtime guarantee cannot hold for mutable tags or ignored outages. Alpha verifies the digest observed at admission. Strict deployments must independently require digest-pinned submissions, use Enforce with Fail, protect binding and exemption writes and ensure coverage. Existing Pods, later pulls, signing, scanning, mutation and node enforcement are outside scope.
- **Coverage**: All-namespace rollout means maintaining a binding in each intended namespace, including new ones. Namespace administrators who may remove bindings control participation there. Mandatory coverage depends on separately protected administration. Only trusted operators should control namespace exemptions.
- **Matching**: Apply image globs to normalized full references with conventional registry and repository defaults. A single star spans one path segment and a double star crosses segments. Identity stars may span workflow paths. Other pattern characters are literal. Require at least one action and reject simultaneous Warn and Enforce. Audit can accompany either.
- **Parameters**: Use custom resources for TrustBundles in Alpha, with distinct resource kinds for cluster and namespace scope because each kind has one scope. Missing required parameters default to Deny. Delegation never replaces fixed cluster requirements.
- **Reuse**: Digest and policy version alone cannot distinguish team keys. Effective context therefore limits sharing. No policy-specific sharding requirement applies in Alpha. Evidence changes alone may take up to the configured lifetime to appear.
- **Feedback**: Deduplicate identical warnings within one admission request, preserving separate controller requests. Successful digests appear in audit records only. The timeout covers the request's total external verification wait.
- **Dependencies**: Operators provide reachable registries, approved trust destinations, authorized credentials, audit collection and metrics access. Workload publishers supply signed evidence. The volume targets above are acceptance samples.
