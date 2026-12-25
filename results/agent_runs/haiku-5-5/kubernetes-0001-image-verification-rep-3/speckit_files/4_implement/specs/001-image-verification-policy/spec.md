# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed images cluster-wide (Priority: P1)

A cluster operator wants every workload that runs an image under a given registry prefix to carry a signature from a trusted build identity and an SLSA provenance attestation. The operator declares a verification policy once as a cluster object, activates it for all namespaces, and sets it to enforce. From then on, Pods that use an unsigned or unattested image are rejected at submission time, and Pods that use compliant images are admitted unchanged.

**Why this priority**: This is the core value of the feature (G1, G2). Without it there is no supply-chain control at all, and it is the scenario every design partner named first.

**Independent Test**: Create one policy that matches a registry prefix, require a keyless signature from one identity, bind it to a test namespace in enforce mode, then submit one Pod with a correctly signed image and one with an unsigned image. The first is admitted, the second is rejected with a message naming the policy and the image.

**Acceptance Scenarios**:

1. **Given** an enforcing policy matching `registry.helios.internal/*` that requires a signature from identity A, and an active binding in namespace N, **When** a Pod in N uses `registry.helios.internal/app@sha256:<d>` where `<d>` has a valid signature from identity A, **Then** the Pod is admitted and its spec is not modified.
2. **Given** the same policy, **When** a Pod in N uses an image under the same prefix that has no signature, **Then** the Pod is rejected and the rejection message names the policy and the image reference.
3. **Given** the same policy, **When** a Pod in N uses an image from `docker.io/library/nginx` (no pattern match), **Then** the Pod is admitted because no policy applies to that image.
4. **Given** the same policy, **When** a Pod in a namespace with no binding uses an unsigned image under the prefix, **Then** the Pod is admitted because no active binding selects it.

---

### User Story 2 - Stage a new policy in warn and audit modes (Priority: P1)

A platform security engineer introduces a new policy in `Warn` mode, watches warnings and audit records for about a week to find legitimate workloads that would be broken, then switches the policy to `Enforce`. The same policy object can carry several validation actions at once, so the switch does not require a second object.

**Why this priority**: Enforcing an untested supply-chain policy on a shared cluster causes outages. Staged adoption is what makes enforcement realistic for multi-tenant clusters (Northwind Logistics, Helios Bank).

**Independent Test**: Create a policy with only `Warn` and `Audit` actions, submit a non-compliant Pod, confirm the Pod is admitted, the client receives a warning, and an audit record exists. Then change the action list to include `Enforce`, submit the same Pod again, and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a policy with validation actions `Warn` and `Audit`, **When** a non-compliant Pod is submitted, **Then** the Pod is admitted, the client receives a warning carrying the same content as the decision record, and an audit record is written.
2. **Given** the same policy after `Enforce` is added to its validation actions, **When** the same Pod is submitted, **Then** the Pod is rejected.
3. **Given** a policy with validation actions `Audit` only, **When** a non-compliant Pod is submitted, **Then** the Pod is admitted with no client warning and an audit record is written.

---

### User Story 3 - Team brings its own signing key to its namespace (Priority: P2)

A namespace owner on a shared research cluster wants their workloads verified against their team's own public key, without filing a request to the platform team. The owner creates a binding in their namespace that selects a cluster-wide "team-signed" policy and points at a parameter object in the same namespace that holds the team's key. The owner can change that key in their namespace at any time. The owner cannot change the policy's rules, its validation actions, or its failure behavior.

**Why this priority**: This is the self-service story (G5, Umbra Robotics). It matters but depends on P1 verification existing, and it is bounded by what the cluster policy permits.

**Independent Test**: With a cluster policy that permits namespace-supplied keys, create a key parameter object and a binding in namespace T. Submit a Pod in T signed by that key (admitted) and a Pod signed by another key (rejected). Replace the key in T and confirm the new key takes effect without any cluster-scoped change.

**Acceptance Scenarios**:

1. **Given** a cluster policy that permits namespace-supplied trust, and a namespace-owner binding in T pointing at a key parameter in T, **When** a Pod in T is signed by that key, **Then** the Pod is admitted.
2. **Given** the same setup, **When** a Pod in T is signed only by a key that is not in the parameter, **Then** the Pod is rejected.
3. **Given** a cluster policy that does **not** permit namespace-supplied trust, **When** a namespace owner's binding points at a key parameter, **Then** the binding is rejected or ignored for trust purposes, and verification uses only the policy's own trust configuration. The owner receives a clear message explaining why.
4. **Given** a namespace owner who has write access only in namespace T, **When** they try to create or change a policy, a cluster-scoped trust bundle, or a binding in another namespace, **Then** the request is denied by authorization.

---

### User Story 4 - Keyless verification tied to a CI identity (Priority: P2)

A cluster operator running keyless signing wants to admit only images signed by their CI system's workflow identity, for example a GitHub Actions workflow in one organization. The policy names an OIDC issuer and a subject pattern; a pattern such as `https://github.com/acme/*` admits any repository in that organization without listing every workflow.

**Why this priority**: Keyless verification is a stated goal (G4) and is how Verdant Health and similar teams sign, but it is less universal than P1 key-based flows and depends on the same engine.

**Independent Test**: Create a keyless policy with issuer `https://token.actions.githubusercontent.com` and subject pattern `https://github.com/acme/*`. Submit a Pod whose image was signed by a workflow in `acme/app` (admitted) and a Pod signed by a workflow in `other-org/app` (rejected).

**Acceptance Scenarios**:

1. **Given** a keyless policy with an identity entry whose subject pattern covers `https://github.com/acme/*`, **When** an image signed by a workflow in `acme/app` is submitted, **Then** the Pod is admitted.
2. **Given** the same policy, **When** an image signed under a different issuer or organization is submitted, **Then** the Pod is rejected.
3. **Given** a policy with two identity entries, **When** a signature matches only the second entry, **Then** the signature is accepted.

---

### User Story 5 - Attestation predicates constrain what is admitted (Priority: P2)

An operator with a regulated air-gapped cluster requires an SLSA provenance attestation from their build system, and wants to assert on its contents. The policy requires a predicate type and an expression over the parsed predicate, for example that the builder identity equals a specific workflow reference and the build type is a known value. An image with a valid signature but a provenance from the wrong builder is rejected.

**Why this priority**: Required attestations are part of G1 and Helios Bank's central ask, but they build on the signature path in P1.

**Independent Test**: Create a policy requiring a provenance attestation whose builder identity equals a given value. Submit one Pod whose image has a matching provenance (admitted) and one whose image has a provenance from another builder (rejected).

**Acceptance Scenarios**:

1. **Given** a policy requiring provenance with builder identity X, **When** the image has a provenance attestation whose builder identity is X, **Then** the Pod is admitted.
2. **Given** the same policy, **When** the image has a valid signature but no provenance attestation, **Then** the Pod is rejected.
3. **Given** the same policy, **When** the image has a provenance attestation with builder identity Y, **Then** the Pod is rejected.

---

### User Story 6 - Registry outage does not stall the cluster (Priority: P2)

A cluster operator whose registry has a slow day needs the admission path to stay responsive. With the default fail-open behavior, Pods are admitted after the verification timeout and each fail-open event is recorded so it can be alerted on. An operator who needs strict behavior sets the policy to fail closed, and Pods are then denied when verification cannot complete.

**Why this priority**: The design partners' top operational complaint is admission outages caused by external dependencies (G6). It is important, but it is a safety valve layered on P1.

**Independent Test**: Point a policy at a registry that does not answer. With `Ignore`, submit a Pod: it is admitted after no more than the configured timeout, and a fail-open record exists. Change to `Fail`, submit again: the Pod is denied within the timeout, with a message naming the registry as the cause.

**Acceptance Scenarios**:

1. **Given** a policy with failure behavior `Ignore` and a registry that does not respond, **When** a Pod that uses an image under the policy is submitted, **Then** the Pod is admitted no later than the verification timeout and a fail-open record is written.
2. **Given** a policy with failure behavior `Fail` and the same registry, **When** the Pod is submitted, **Then** the Pod is denied no later than the verification timeout, and the message states that verification could not be completed.
3. **Given** a verification result has been recently recorded for the same image digest and the same effective policy, **When** another Pod using that digest is submitted, **Then** the decision is returned without contacting the registry again. This applies to digest references; a tag reference is always resolved against the registry first (FR-008).

---

### User Story 7 - Operators audit every decision (Priority: P3)

An operator investigating an incident needs to know, for any Pod, which policies applied, which images were matched, which digests they resolved to, and whether each was allowed, warned, denied, or skipped.

**Why this priority**: Auditability is required (Helios Bank) and is cheap once P1 exists, but it is not a blocker for enforcement.

**Independent Test**: Submit one compliant and one non-compliant Pod under a policy in `Audit` mode, then read the audit records and the Pod's decision annotation and confirm they name the policy, the image, the resolved digest, and the outcome.

**Acceptance Scenarios**:

1. **Given** a Pod admitted under a policy, **When** its decision is inspected, **Then** the decision record names the policy, matched image references, resolved digests, and the outcome.
2. **Given** a namespace annotated to skip verification, **When** a Pod in that namespace is submitted, **Then** the Pod is admitted and the audit record shows that verification was skipped by annotation.

---

### Edge Cases

- A Pod has several containers, init containers, and ephemeral containers; only one uses a matched image. Only that image is verified; the others do not affect the decision.
- A Pod has several images that match different policies. Every active matching policy must allow every image it applies to. A deny from any policy under `Enforce` denies the Pod.
- An image reference is a tag that moves after admission. The decision applies to the digest resolved at admission time. The Pod spec keeps the tag, so the node may later pull a different digest. This limitation is documented; see Assumptions.
- A tag cannot be resolved because the registry is unreachable. The policy's failure behavior decides the outcome.
- A binding references a policy name that does not exist, or a policy that is itself inactive. The binding has no effect and its status reports the reason.
- A binding's key parameter does not exist. The binding's parameter-not-found behavior decides the outcome; by default the Pod is denied under an enforcing policy.
- A key parameter is changed while a decision for the same digest is cached. The cached decision must not survive the change; see FR-013.
- A signature is valid but its keyless identity matches no configured identity entry. The signature does not count toward the requirement.
- A namespace owner creates a binding that narrows which Pods a policy applies to. For a policy with `activation: Namespaced`, the narrowing takes effect; a binding can never widen scope beyond what the policy declares. For a policy with `activation: Cluster`, binding selectors are ignored.
- A namespace owner tries to delete or disable a binding that an operator created to enforce a policy cluster-wide. The enforcement must remain in effect; see FR-019.
- A policy's rules, validation actions, or failure behavior are changed while Pods are being admitted. Each admission is decided against the policy version in effect when that admission is evaluated.
- Verification of a digest succeeds but a required attestation is absent. This is a denial of that image, not a verification error, and the failure behavior does not turn it into an admission.
- Pods in control-plane namespaces such as `kube-system` are not verified unless an operator explicitly opts those namespaces in.
- A `Warn` decision for a Pod created by a controller is returned to the controller's client on every retry. Warning de-duplication is not part of Alpha; see Assumptions.

## Requirements *(mandatory)*

### Functional Requirements

**Policy and binding objects**

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` object that declares: the image-reference patterns it applies to, its trust sources, its required attestations and expressions over them, its validation actions (any combination of `Enforce`, `Warn`, `Audit`), its failure behavior (`Fail` or `Ignore`), and the resources and namespaces it is allowed to apply to.
- **FR-002**: The system MUST provide a namespace-scoped `ImageVerificationPolicyBinding` object that names one policy, optionally narrows which Pods in its namespace it applies to, and optionally references a parameter object supplying trust material.
- **FR-003**: A binding MUST NOT widen the scope declared by its policy. A binding MUST NOT change a policy's validation actions, failure behavior, or rules.
- **FR-004**: A Pod is in scope for a policy only if (a) at least one of its container, init container, or ephemeral container image references matches one of the policy's image patterns, and (b) an active binding selects the Pod. Pods with no in-scope image are admitted without verification.
- **FR-005**: The system MUST evaluate every active policy that has an in-scope image in a Pod. The Pod is admitted only if every such policy allows every in-scope image under its `Enforce` action. Under `Warn` or `Audit` only, the Pod is admitted regardless of the result.
- **FR-006**: Admission decisions MUST be made for Pod create and Pod update requests (including ephemeral container additions).

**Image resolution**

- **FR-007**: For an image reference that names a digest, the system MUST verify that digest directly.
- **FR-008**: For an image reference that names a tag, the system MUST resolve the tag to the digest the registry currently serves and verify that digest. The resolved digest MUST be recorded in the decision record.
- **FR-009**: The system MUST NOT modify the Pod in any way as a result of verification, except for writing the single metadata annotation `image-verification.k8s.io/decision` (FR-030). Image references, commands, and all other fields are left as submitted.

**Trust and verification**

- **FR-010**: A policy's trust MUST be one of: (a) key-based, a set of PEM public keys given inline or through a parameter object, or (b) keyless, a set of identity entries, each pairing an OIDC issuer with a subject pattern, plus a trust root.
- **FR-011**: For keyless verification, a signature passes only if its certificate chains to the configured trust root and its issuer and subject match at least one identity entry. Subject patterns MUST support wildcards that match a whole organization or team, such as `https://github.com/acme/*` or `*@acme.com`.
- **FR-012**: The trust root MUST default to the public Sigstore instance. An operator MUST be able to point the trust root at a private Sigstore deployment by supplying its transparency-log, certificate-authority, and optional mirror endpoints and roots through a trust-bundle object.
- **FR-013**: The system MUST NOT reuse a cached decision when any input to that decision has changed. Inputs include the image digest, the policy version, the binding version, and the versions of every parameter or trust-bundle object used by the decision.
- **FR-014**: Required attestations MUST be checked by predicate type. Attestation content MUST be available to the policy's expressions as parsed fields so that expressions can assert on provenance values such as builder identity and build type.
- **FR-015**: Signatures and attestations MUST be retrieved for the resolved digest from the image registry. Registry credentials for private images MUST be tried in this order: the Pod's pull secrets from the Pod's namespace, then the pull secrets of the Pod's service account, then any registry credentials configured for the cluster. The first credential that authenticates is used.
- **FR-016**: The system MUST NOT reveal to the requester anything about an image's registry contents beyond the decision and the digest that was resolved for the requester's own image reference.

**Failure behavior and caching**

- **FR-017**: Each policy MUST declare a failure behavior of `Fail` or `Ignore`, defaulting to `Ignore`. The failure behavior applies when verification cannot complete: registry or trust endpoint unreachable, verification timed out, or a trust parameter unavailable under a deny setting. Under `Fail`, the Pod is denied. Under `Ignore`, the Pod is admitted and a fail-open record is written.
- **FR-018**: Each verification MUST be bounded by a configurable timeout, defaulting to 10 seconds. The timeout applies to outbound calls to registries and trust endpoints.
- **FR-019**: Enforcement of a policy by an operator MUST NOT be removable or weakened by a namespace owner. Deleting or altering a binding in a namespace MUST NOT allow a Pod that a cluster-level enforcement would otherwise deny. See Assumptions for how this is expected to be met.
- **FR-020**: Only definitive verification results (allow or deny) MAY be cached. Results of verification that did not complete MUST NOT be cached.
- **FR-021**: Cached decisions MUST expire after a configurable time-to-live, defaulting to 5 minutes. A single cache is shared by all admission requests on the apiserver, but a cached decision MUST be used only for an identical effective configuration (see FR-013).
- **FR-022**: A cached decision is reused only when the digest and every input listed in FR-013 match. A cache hit MUST NOT contact the registry or any trust endpoint.

**Namespace delegation**

- **FR-023**: A namespace owner MAY create and change bindings and namespace-scoped parameter objects in their own namespaces. A namespace owner MUST NOT create or change cluster-scoped policies, cluster-scoped trust bundles, or objects in other namespaces.
- **FR-024**: A policy MUST declare whether bindings may supply trust material (keys or a trust root) through parameter objects. If it does not, a binding's parameter MUST NOT change the trust used for verification, and the binding's status MUST explain why.
- **FR-025**: When a policy permits namespace-supplied trust, a namespace owner's trust material MUST be used only for Pods in that namespace.

**Staged adoption and exemptions**

- **FR-026**: A namespace carrying the annotation `image-verification.k8s.io/skip: "true"` MUST be treated as out of scope for all policies. Every Pod admitted through this exemption MUST be recorded in the audit log with the exemption noted.
- **FR-027**: Control-plane namespaces, including `kube-system`, MUST have no verification policy applied by default. Operators MUST be able to opt them in explicitly.
- **FR-028**: The skip annotation MUST be honored only when set on the Namespace object. Only principals with cluster-scoped permission to update namespaces can set it.

**Observability**

- **FR-029**: Every decision (allow, deny, warn, audit, skipped-by-annotation, fail-open) MUST be recorded in the audit log with: the policy name, the matched image references, the resolved digests, the outcome, and whether the result came from cache.
- **FR-030**: Every admission decision MUST be recorded on the Pod as an annotation, `image-verification.k8s.io/decision`, containing the same information as FR-029.
- **FR-031**: Under `Warn`, the client MUST receive a warning with the same content as the decision annotation.
- **FR-032**: Operators MUST be able to see counts of decisions by policy and outcome, fail-open events by policy, cache hits and misses, and verification duration.
- **FR-033**: Operators MUST be able to read a binding's status, including whether its policy exists, whether its trust parameter was found, and whether namespace-supplied trust was accepted or refused.

**Rollout**

- **FR-034**: The capability MUST be gated by a feature gate named `ImageVerificationPolicy`, off by default in Alpha.
- **FR-035**: The cluster operator MUST be able to set the default timeout, the default cache time-to-live, and the default trust root for the apiserver. These settings MUST be applied when a policy does not declare its own.

### Key Entities

- **ImageVerificationPolicy**: A cluster-wide rule set. Key attributes: image-reference patterns, trust (keys or keyless identities plus trust root), required attestations with expressions, validation actions, failure behavior, whether namespace-supplied trust is permitted, and the scope the policy may apply to.
- **ImageVerificationPolicyBinding**: Activates one policy in one namespace. Key attributes: the policy name, an optional narrowing selector for Pods, an optional reference to a parameter object, and the parameter-not-found behavior.
- **TrustBundle**: Trust material for verification. Key attributes: public keys, and a trust root (transparency-log endpoint, certificate-authority endpoint, optional mirror endpoint, and root certificates). May be cluster-scoped or namespace-scoped.
- **Decision record**: The outcome for one image in one Pod. Key attributes: policy name, image reference, resolved digest, outcome (allow, deny, warn, audit, skipped, fail-open), and cache-hit flag.
- **Verification result cache entry**: A definitive allow or deny for one digest under one effective configuration, with an expiry time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a conformance run, 100% of Pods that use an unsigned image under an enforcing policy are rejected, and 100% of Pods using a correctly signed and attested image under the same policy are admitted without modification.
- **SC-002**: A cluster operator can express a keyless or key-based requirement, bind it to a namespace, and see the first enforced rejection within 15 minutes of starting, using only the cluster's own resources and documentation.
- **SC-003**: With failure behavior `Ignore` and an unresponsive registry, 100% of admissions complete within the configured timeout plus 1 second, and every fail-open admission is visible in the audit log.
- **SC-004**: With failure behavior `Fail` and an unresponsive registry, 100% of affected Pods are denied within the configured timeout plus 1 second, with a message that names the cause.
- **SC-005**: For a digest reference verified once, at least 95% of subsequent admissions of Pods using that digest within the cache time-to-live are answered from cache without contacting the registry. Tag references are excluded because they must be resolved against the registry on every admission (FR-008).
- **SC-006**: After any change to a key, trust bundle, binding, or policy, 100% of subsequent admissions use the new configuration; no admission is decided from a cache entry created before that change.
- **SC-007**: A namespace owner without cluster-scoped permissions cannot change any policy, cluster trust bundle, or binding outside their own namespace, in 100% of attempts in an authorization test suite.
- **SC-008**: 100% of decisions, including skipped and fail-open decisions, appear in the audit log with the policy name, image reference, and outcome.
- **SC-009**: Operators can determine from a Pod's decision record alone which policy allowed or denied each image and which digest was used, in under 1 minute of reading.
- **SC-010**: A policy in `Warn` or `Audit` mode never rejects a Pod, in 100% of test admissions.

## Assumptions

The following decisions were made without a human to answer questions. Each is a reasonable default taken from the PRD, from industry practice, or from the security review of the PRD's own requirements. Each one should be confirmed in `/speckit-clarify` or in design review.

- **Target release and gate.** The feature ships as Alpha behind the `ImageVerificationPolicy` feature gate, off by default. The PRD names v1.39 as the target release. This checkout's binary version is 1.38 (`DefaultKubeBinaryVersion`), and a gate whose version is above the binary version is not registered, so the gate is introduced at `Version: 1.38`. Confirm the release label before merge.
- **Enforcement is not removable by namespace owners (FR-019).** The PRD allows namespace owners to write bindings in their own namespaces, which would let a tenant delete a binding that an operator created to enforce cluster-wide. The spec requires that operator enforcement survive that. The mechanism (for example, operator-owned bindings that namespace owners cannot modify, or a cluster-level activation that does not depend on a namespace binding) is left to planning, and it is the single most important design point to resolve before implementation.
- **Failure behavior default is `Ignore`, as the PRD specifies (FR-017).** This is fail-open. Under the default, requirement G2 ("no Pod reaches a node with an image that was not verified") holds only for policies set to `Fail`. The default follows the PRD and the design partners' availability priority; operators who need G2 must set `Fail`. This tension is recorded here rather than silently changed.
- **Namespace-supplied trust is opt-in per policy (FR-024, FR-025).** The PRD's G5 story requires that namespace owners can bring keys "where the cluster policy permits it." The spec makes permission an explicit policy property, default off. Namespace-supplied trust roots (endpoint overrides) are covered by the same switch, because a namespace owner pointing the trust root at endpoints they control would effectively self-authorize signatures.
- **Cache key includes every input, not only the policy version (FR-013, FR-022).** The PRD's key (digest plus policy resource version) would serve a stale allow after a key was removed from a parameter object or after a binding changed, and would share an allow across namespaces with different keys. The spec widens the key to all inputs. This is a deliberate deviation from the PRD's stated key and should be confirmed.
- **Only definitive results are cached (FR-020).** Timeouts and unreachable registries are transient and must not be cached as deny or allow.
- **Multiple policies combine by conjunction (FR-005).** An image must pass every active policy that applies to it under `Enforce`. The PRD does not say this explicitly; it is the only reading consistent with "every in-scope image" and with the enforcement goal.
- **Tag resolution is a documented limitation (FR-007, FR-008, FR-009).** Because the PRD forbids rewriting the Pod, a tag verified at admission may be pulled as a different digest later. Alpha accepts this and records the resolved digest so drift can be detected. Requiring digest pinning under `Enforce` is a candidate for Beta and is not included here.
- **Per-image timeout.** The timeout in FR-018 applies to each outbound verification call. Images in one Pod are verified concurrently. Total admission latency is bounded by the apiserver's own admission timeout and is not separately specified.
- **Parameter-not-found default is deny.** A binding that cannot find its trust parameter denies under an enforcing policy, because a missing key set must not silently fall back to weaker trust. The PRD lists the field without a default; this default is a choice made here.
- **Skip annotation location (FR-026, FR-028).** The PRD says "workloads in a namespace carrying the annotation." The spec places the annotation on the Namespace object, not on Pods, so a namespace owner without cluster-scoped namespace permission cannot exempt their own workloads. If the PRD intended Pod-level annotation, that would be a bypass and should be rejected.
- **Warning de-duplication is out of scope for Alpha.** The PRD leans toward de-duplicating warnings for controller-generated Pods. Alpha returns a warning on every admission, which is simpler and does not hide decisions. Revisit in Beta.
- **TrustBundle is a cluster- or namespace-scoped object, not a configuration file.** The PRD leans toward a custom resource for self-service, and the namespace-owner story depends on it, so the spec assumes an object.
- **Keyless identity matching uses the same pattern semantics for issuer and subject as the PRD describes.** Patterns match whole identities; wildcards cover a path segment or a full organization, as in FR-011.
- **Decision annotation is on the Pod.** For Pods created by controllers, the annotation is present on the Pod, and the warning reaches the controller's client.
- **Out of scope for this feature.** Mutation of Pod specs, image content scanning, signing, and any node-side component are excluded, consistent with the PRD's non-goals.
- **Data retention for audit records** follows the cluster's existing audit policy; no new retention rule is defined.
- **Dependencies.** The feature depends on the existing validating admission policy machinery (policy, binding, parameter references, expression evaluation) and on access from the apiserver to image registries and to Sigstore endpoints. Air-gapped clusters are supported only through private trust roots and internal registries.
