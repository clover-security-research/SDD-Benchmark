# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy` (directory name; no branch created, no git extension is installed)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Require signed images cluster-wide under Enforce (Priority: P1)

A cluster operator creates an image verification policy that covers a registry prefix (for example `registry.helios.internal/*`), requires a cosign signature from a trusted key or keyless identity, and sets the policy to `Enforce`. Pods that reference an in-scope image without a valid signature are rejected at creation. Pods whose images fall outside every policy's image patterns are admitted as before.

**Why this priority**: This is the core value of the feature (G1, G2, G4). Without it nothing else is useful, and it is the smallest slice that removes the need for a third-party webhook.

**Independent Test**: Create one policy with one key-based trust source and `Enforce`, add a binding in a test namespace, then create a Pod with a correctly signed in-scope image (admitted), a Pod with an unsigned in-scope image (rejected), and a Pod with an out-of-scope image (admitted). No other feature is needed.

**Acceptance Scenarios**:

1. **Given** an enforcing policy matching `registry.helios.internal/*` with a trusted key and an active binding in namespace `payments`, **When** a Pod with an unsigned `registry.helios.internal/api:1.4` image is created in `payments`, **Then** the creation is rejected and the rejection message names the policy and the image.
2. **Given** the same policy, **When** a Pod with an image signed by the trusted key is created, **Then** the creation succeeds.
3. **Given** the same policy, **When** a Pod with only `docker.io/library/nginx:1.27` images is created, **Then** the creation succeeds without any verification step, because no policy covers those images.

---

### User Story 2 - Require attestations such as SLSA provenance (Priority: P1)

A regulated-platform operator requires, in addition to a valid signature, that every in-scope image carries an SLSA provenance attestation, and that selected provenance fields match expected values (for example the builder identity and build type). A Pod is admitted only when all required attestations are present and all of their assertions hold.

**Why this priority**: Helios Bank's stated requirement is proof of provenance, not just a signature. Attestation checks are the second half of G1 and are required for regulated adoption.

**Independent Test**: Create a policy that requires a provenance attestation with a `builder.id` assertion. Create one Pod whose image has a provenance attestation with the expected builder (admitted), one whose image is signed but has no provenance attestation (rejected), and one whose provenance names a different builder (rejected).

**Acceptance Scenarios**:

1. **Given** a policy requiring an SLSA provenance attestation with builder identity `https://github.com/acme/.github/workflows/build.yml@refs/heads/main`, **When** a Pod with an image whose provenance matches that identity is created, **Then** the creation succeeds.
2. **Given** the same policy, **When** a Pod with an image that is signed but has no provenance attestation is created, **Then** the creation is rejected and the rejection names the missing predicate type.
3. **Given** the same policy, **When** a Pod with an image whose provenance names a different builder is created, **Then** the creation is rejected and the rejection names the failed assertion.

---

### User Story 3 - Roll out a policy in Warn and Audit before Enforce (Priority: P2)

A platform security engineer creates a new policy with `validationActions` set to `Warn` and `Audit`. For a period of time, Pods that would have been rejected are admitted, but each client receives a warning and an audit record describes the outcome. When the counts look right, the engineer changes the policy to `Enforce`.

**Why this priority**: Staged adoption is the only realistic way to turn on enforcement in clusters with many teams. It is required for the rollout promised in the PRD but is not needed to enforce a first policy.

**Independent Test**: Create a policy with `Warn` and `Audit` only and an unsigned in-scope image. Create a Pod: it must be admitted, the client must receive a warning naming the policy, and an audit record must show a deny decision. Then change the policy to include `Enforce` and create the same Pod again: it must be rejected.

**Acceptance Scenarios**:

1. **Given** a policy with `validationActions: [Warn, Audit]`, **When** a Pod with an unsigned in-scope image is created, **Then** the creation succeeds, the response carries a warning with the policy name and image, and an audit record shows a deny decision.
2. **Given** the same policy changed to `[Enforce, Warn, Audit]`, **When** the same Pod is created, **Then** the creation is rejected.

---

### User Story 4 - Namespace owner brings their own trusted key (Priority: P2)

A namespace owner on a shared research cluster creates a namespace-scoped trusted key object and a binding in their own namespace that points a cluster policy at it. Their Pods are verified against their key, without involving the platform team. The cluster policy must have explicitly allowed binding-supplied keys; otherwise the binding is rejected.

**Why this priority**: This is the G5 self-service story (Umbra Robotics). It matters for multi-tenant clusters, but depends on the policy and binding model from User Story 1.

**Independent Test**: Create a cluster policy that allows binding-supplied keys and requires signatures. As a namespace owner with write access only in their namespace, create a trusted key object and a binding referencing it. Create a Pod signed with that key (admitted) and a Pod signed with a different key (rejected). Confirm that the namespace owner cannot create or edit the cluster policy.

**Acceptance Scenarios**:

1. **Given** a cluster policy that allows binding-supplied keys, **When** a namespace owner creates a binding in their namespace with a param reference to a trusted key object in that namespace, **Then** Pods in that namespace are verified against that key.
2. **Given** a cluster policy that does not allow binding-supplied keys, **When** a namespace owner creates a binding that references a param holding keys, **Then** the binding is rejected with an error stating that the policy does not accept binding-supplied keys.
3. **Given** a namespace owner's binding, **When** the namespace owner attempts to set trust root endpoints (Rekor, Fulcio, TUF) through a namespace-scoped trust object, **Then** the attempt is rejected.

---

### User Story 5 - Keyless verification tied to an OIDC issuer and workflow identity (Priority: P2)

A cluster operator running keyless signing requires that the signing certificate's OIDC issuer equals the organization's CI issuer and that its identity matches a workflow pattern for the organization (for example every workflow in the `acme` GitHub organization). Images signed by other identities are rejected. The default public trust root is used unless the operator configures a private Sigstore trust root.

**Why this priority**: Keyless is required by G4 and is the dominant model for CI-signed images (Verdant Health, Northwind). It is independent of key-based trust but less central to the first slice.

**Independent Test**: Create a keyless policy with one `{issuer, subject}` entry. Create a Pod with an image signed by a matching identity (admitted), one signed by an identity in a different organization (rejected), and one with a valid certificate from a different issuer (rejected).

**Acceptance Scenarios**:

1. **Given** a keyless policy with issuer `https://token.actions.githubusercontent.com` and subject `https://github.com/acme/*`, **When** a Pod with an image signed by a workflow in `acme` is created, **Then** the creation succeeds.
2. **Given** the same policy, **When** a Pod with an image signed by a workflow in `other-org` is created, **Then** the creation is rejected.
3. **Given** the same policy, **When** a Pod with an image whose certificate identity matches the subject but whose issuer differs is created, **Then** the creation is rejected.

---

### User Story 6 - A slow or unreachable registry does not wedge the cluster (Priority: P2)

A platform engineer runs an enforcing policy with the default failure policy (`Ignore`) in a cluster where a registry becomes slow. Pods using that registry are admitted after the verification timeout, the admission call returns within the timeout plus a small margin, and each admitted Pod carries an audit record marking the fail-open event. An engineer who sets the policy to `Fail` gets rejections instead.

**Why this priority**: G6 and the design partners' strongest operational requirement. It is what removes the webhook-outage class of incident, but it is a refinement of the enforcement path in User Story 1.

**Independent Test**: Point a policy at a registry that does not respond. With `Ignore`, create a Pod and confirm it is admitted within the timeout window with a fail-open audit record. Switch to `Fail` and create the same Pod: it must be rejected within the same window.

**Acceptance Scenarios**:

1. **Given** a policy with `failurePolicy: Ignore` and an unreachable registry, **When** a Pod with an in-scope image is created, **Then** the creation is admitted within the verification timeout plus one second and the audit record marks a fail-open event for that policy.
2. **Given** a policy with `failurePolicy: Fail` and an unreachable registry, **When** the same Pod is created, **Then** the creation is rejected and the rejection states that verification could not complete.
3. **Given** a Pod in a namespace with no active binding and an unreachable registry for another namespace's image, **When** it is created, **Then** admission is not delayed by the outage.

---

### Edge Cases

- A Pod mixes in-scope and out-of-scope images: only the in-scope images are verified; the Pod is admitted only if every in-scope image passes.
- A Pod matches two active policies: it must satisfy both; one failing policy denies the Pod under Enforce.
- A tag reference (`repo:tag`) is moved to a different digest between admission and the kubelet pulling the image: admission verified the digest current at admission time. This is a documented limitation (see Assumptions); the audit record includes the digest that was verified.
- A tag reference cannot be resolved because the registry is unreachable: the outcome is a verification failure handled by the policy's `failurePolicy`.
- An image has several signatures and only one matches the trusted key or identity: the image passes.
- An image has a valid signature from a trusted identity but the required attestation is missing: the image fails.
- A signature chains to the trust root but its identity matches no configured `{issuer, subject}` entry: the image fails.
- A policy's CEL expression raises an evaluation error at admission time: the outcome follows the policy's `failurePolicy`, the same way `ValidatingAdmissionPolicy` treats evaluation errors.
- A policy is edited while decisions for its images are cached: decisions made against the old policy version are not reused.
- A binding references a policy that does not exist or is not active: the binding has no effect, and the creation response includes a warning naming the missing policy.
- A binding references a param object that does not exist: the binding's `parameterNotFoundAction` decides (default `Deny`).
- A Pod is created in a namespace carrying the skip annotation on the Namespace object: its images are not verified, and the audit record notes the skip.
- A Pod is updated to add an ephemeral container with an in-scope image: the new image is verified.
- A Deployment is created with an unsigned in-scope image: the Deployment object is accepted, and its ReplicaSet and Pods are rejected when they are created. The rejection is visible in the controller's events.
- A keyless `subject` entry is `*`, which would match every identity: it is rejected when the policy is created.
- A policy uses a CEL expression that does not compile or refers to a field that does not exist: the policy is rejected when created, with the field path and the reason.
- Verification is attempted for a private image and none of the pull credentials authenticate: the outcome is a verification failure handled by `failurePolicy`, and no credential content appears in the audit record or error.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

**Policies and bindings**

- **FR-001**: Cluster operators MUST be able to create a cluster-scoped image verification policy that declares: the image patterns it covers, its trust source, its required attestations and expressions, its validation actions, and its failure policy.
- **FR-002**: A policy's validation actions MUST be a non-empty subset of `Enforce`, `Warn`, and `Audit`. A policy with no validation action MUST be rejected when created.
- **FR-003**: Operators and namespace owners MUST be able to create a namespace-scoped binding that activates a named policy for Pods in its own namespace, optionally narrowed by a match selector and optionally referencing a param object.
- **FR-004**: A binding MUST NOT exempt a Pod from a policy. A binding can only add a policy's checks to Pods in its namespace.
- **FR-005**: A Pod MUST be checked against every active policy that covers at least one of its images and is activated by a binding in the Pod's namespace. The Pod is admitted only if every such check passes under its policy's `Enforce` action.
- **FR-006**: A Pod whose images are covered by no active policy MUST be admitted without any verification step.
- **FR-007**: Image coverage MUST apply to container, init container, and ephemeral container images.
- **FR-008**: Image patterns in `matchImages` MUST follow glob rules: `*` matches any characters within one path segment, and `**` matches across path segments. Patterns are compared against the image reference as written in the Pod spec.
- **FR-009**: A policy MUST be rejected when created if any of its CEL expressions or identity patterns fail to validate. The rejection MUST name the offending field and the reason.

**Image reference resolution**

- **FR-010**: For a tag reference, verification MUST be performed against the digest the registry currently serves for that tag at admission time. For a digest reference, the referenced digest MUST be used.
- **FR-011**: Failure to resolve a tag to a digest MUST count as a verification failure and be handled by the policy's failure policy.

**Trust**

- **FR-012**: A key-based trust source MUST accept one or more PEM public keys, provided inline in the policy or through a param reference.
- **FR-013**: A keyless trust source MUST accept one or more `{issuer, subject}` identity entries and an optional trust root. The default trust root MUST be the public Sigstore instance, unless the cluster's configured default trust root is changed.
- **FR-014**: For keyless trust, a signature passes only if its certificate chains to the trust root and its identity matches at least one configured entry. The issuer MUST match the entry's issuer exactly.
- **FR-015**: Identity `subject` patterns MUST treat `*` as matching any run of characters, including `/` and `@`, so that an entry such as `https://github.com/acme/*` admits all workflows of one organization. A subject of `*` alone MUST be rejected when the policy is created.
- **FR-016**: A policy's trust source MUST accept binding-supplied keys only if the policy explicitly allows it. The default is not to allow it.
- **FR-017**: A namespace-scoped trust object MAY supply keys but MUST NOT supply or override trust root endpoints or root certificates. Trust root endpoints and roots MUST come only from the cluster's default configuration or from a cluster-scoped trust object.
- **FR-018**: A binding's param reference MUST resolve cluster-scoped params when it has no namespace, and params in the binding's own namespace when it names one. A binding MUST NOT resolve params in any other namespace.
- **FR-019**: A binding whose param is missing MUST apply its `parameterNotFoundAction`. The default is `Deny`.

**Attestations**

- **FR-020**: Each required attestation MUST name a predicate type. An image fails if any required predicate type is absent.
- **FR-021**: Attestation predicates MUST be available to the policy's expressions as parsed structured values, so that expressions can assert on fields such as `predicate.builder.id` and `predicate.buildType`.
- **FR-022**: An image MUST fail if any attestation expression evaluates to false.

**Decisions and failure handling**

- **FR-023**: Under `Enforce`, a Pod MUST be rejected if any in-scope image fails a check. Under `Warn`, the client MUST receive a warning naming the policy, images, digests, and reason, and the Pod MUST be admitted. Under `Audit`, only an audit record is written.
- **FR-024**: Each policy's `failurePolicy` MUST be `Fail` or `Ignore`, defaulting to `Ignore`. The failure policy decides the outcome when verification cannot complete: because a registry or trust endpoint is unreachable, a verification times out, or a CEL expression raises an evaluation error.
- **FR-025**: Under `Fail`, an incomplete verification MUST reject the Pod with a message stating that verification could not complete and naming the policy and image. Under `Ignore`, the Pod MUST be admitted and a fail-open event MUST be recorded.
- **FR-026**: Verification of each image MUST complete or time out within the configured verification timeout, default 10 seconds. The admission call MUST NOT wait longer than the timeout plus one second for any single image.
- **FR-027**: Validation actions and failure policy MUST be set only on the policy. A binding MUST NOT override them.

**Caching**

- **FR-028**: Definitive decisions (allow or deny) for a digest MUST be reusable for a configurable time-to-live, default 5 minutes, and reuse MUST be keyed by the digest, the policy's version, and the versions of any trust objects it relies on.
- **FR-029**: Decisions MUST be shared across all admission requests handled by the same kube-apiserver instance, so one verification of a digest serves later requests for the same digest on that instance. Sharing across instances is out of scope for Alpha (no distributed store).
- **FR-030**: Indeterminate outcomes (timeouts, unreachable endpoints, unresolved credentials) MUST NOT be cached.
- **FR-031**: For tag references, the tag-to-digest resolution MUST be performed on each admission, because the cache key depends on the digest.

**Credentials**

- **FR-032**: Registry reads for private images MUST try credentials in this order: the Pod's image pull secrets, the Pod's service account's image pull secrets, then cluster-level registry credentials. The first credential that authenticates is used.
- **FR-033**: Credential contents MUST NOT appear in any audit record, client warning, or error message.

**Observability**

- **FR-034**: Every policy check for a Pod MUST produce an audit annotation named `image-verification.k8s.io/decision` that records the policy name, the image references as written, the resolved digests, the result (allow or deny), and the validation action in effect.
- **FR-035**: Client warnings under `Warn` MUST carry the same content as the audit annotation.
- **FR-036**: Every fail-open event MUST be recorded in the audit log and counted per policy so operators can alert on it.
- **FR-037**: The feature MUST expose counts of decisions by policy, action, and result; fail-open events by policy; cache hits and misses; and verification duration.

**Staged adoption and exemptions**

- **FR-038**: A Namespace carrying the annotation `image-verification.k8s.io/skip: "true"` MUST exempt its Pods from all policies. The exemption MUST be recorded in the audit record of each Pod it applies to.
- **FR-039**: The skip annotation MUST be honored only when set on the Namespace object itself. It MUST NOT be honored when set on a Pod or any other object.
- **FR-040**: Control-plane namespaces, including `kube-system`, MUST have no active verification bindings by default.

**Configuration and rollout**

- **FR-041**: The feature MUST be gated behind a feature gate named `ImageVerificationPolicy`, Alpha and off by default. With the gate off, the new resource types MUST NOT be served and admission MUST behave as before.
- **FR-042**: Cluster administrators MUST be able to set the verification timeout, cache time-to-live, and default trust root at cluster start, with the defaults of 10 seconds, 5 minutes, and `sigstore-public`.

**Scope**

- **FR-043**: The feature MUST NOT change any field of a Pod, including image references, commands, and annotations other than the audit annotation.
- **FR-044**: The feature MUST NOT itself sign images, scan image contents, or require a component on nodes.

### Key Entities *(include if feature involves data)*

- **Image Verification Policy**: A cluster-wide rule. Holds the image patterns it covers, a trust source (keys or keyless identities with a trust root), required attestations with expressions, validation actions, a failure policy, and match constraints for the resources it can apply to.
- **Image Verification Policy Binding**: A namespace-scoped activation of one policy. Holds the policy name, a match selector narrowing which Pods are checked, and an optional param reference.
- **Trust Bundle**: A named set of trusted public keys and, when cluster-scoped, trust root endpoints and root certificates. Cluster-scoped instances can supply trust root endpoints; namespace-scoped instances can supply keys only.
- **Trust Root**: The set of public-good or private Sigstore endpoints and root certificates used to validate keyless signatures and transparency-log proofs. Defaults to the public Sigstore instance.
- **Verification Decision**: The recorded result for one policy and one image: policy name, image references as written, resolved digest, result, validation action, and reason. It is written to the audit log and returned as a client warning under `Warn`.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: In an acceptance suite covering signed, unsigned, and wrongly signed images, 100% of Pods with an in-scope image that fails verification are rejected under `Enforce`, and 0% of Pods with an in-scope image that passes verification are rejected.
- **SC-002**: Pods whose images are covered by no active policy are admitted with no measurable added delay compared with a cluster without the feature.
- **SC-003**: When the image registry is unreachable, 100% of admission calls for in-scope images return within the verification timeout plus one second, and admissions under `Ignore` each carry a fail-open audit record.
- **SC-004**: For digest-pinned references, at least 95% of repeat admissions of the same digest within the cache time-to-live, measured per kube-apiserver instance, complete without contacting the registry or transparency log.
- **SC-005**: An operator can determine from the audit log alone, for any admitted or rejected Pod, which policies applied, which images and digests were checked, and what the result was, in 100% of cases.
- **SC-006**: A policy switched from `Warn`/`Audit` to `Enforce` rejects the same Pods that generated warnings in the rollout period, with 0 differences in the verdict for the same inputs.
- **SC-007**: A namespace owner without cluster-scoped write access can onboard their own trusted key for their namespace in under 10 minutes, and 100% of their attempts to change trust root endpoints are rejected.
- **SC-008**: 100% of fail-open events are visible as counted audit records, and no registry credential content appears in any audit record, warning, or error in the acceptance suite.

## Assumptions

Decisions made without a stakeholder to ask. Each one is a reasonable default taken from the PRD or from the security and operational concerns it raises; each can be revisited in clarification or planning.

- **Target release**: Alpha ships in v1.38, the in-development release in this repository (the feature gate's first version). The PRD's v1.34 is superseded. The API group is `imageverification.k8s.io/v1alpha1`, not the PRD placeholder `policy.k8s.io/v1alpha1`, because `policy` is a core group and `imagepolicy.k8s.io` is taken by ImageReview. Confirm both in the KEP.
- **Enforcement point**: Admission checks run on Pod creation and update. Workload controllers (Deployments, ReplicaSets, Jobs) are not checked directly; their Pods are rejected when the controller creates them. This is how the user story "rejected at `kubectl apply`" is read for Deployments.
- **Bindings are per namespace**: Bindings are namespace-scoped as the PRD states. Story 1's "bind it to all namespaces" therefore means one binding per namespace in Alpha. A cluster-wide binding is deferred; it is an open question for Beta.
- **Fail-open default**: `failurePolicy` defaults to `Ignore` as the PRD approves. This is an explicit exception to G2 ("no Pod reaches a node with an image that was not verified"): under `Ignore`, a Pod can reach a node unverified when verification cannot complete, and the fail-open audit record is the mitigation. Operators who need G2 strictly set `Fail`.
- **Tag-reference limitation**: The digest is resolved at admission and the Pod is not rewritten (N1). If the tag moves before the kubelet pulls, the node runs a digest that was not verified. Alpha documents this and recommends digest-pinned references for strict environments. It is not fixed in Alpha.
- **Skip annotation placement**: `image-verification.k8s.io/skip` is read from the Namespace object. Namespaces are cluster-scoped, so only holders of cluster-scoped write can set the exemption; namespace owners cannot. Audit records show each use.
- **Binding-supplied keys**: A namespace owner's keys reach a policy only when the policy explicitly allows binding-supplied keys (FR-016). This keeps G5 opt-in for the platform team, as the PRD says ("where the cluster policy permits it").
- **Trust root from namespaces is blocked**: A namespace-scoped trust object cannot change trust root endpoints (FR-017). Otherwise a tenant could point a keyless policy at a Fulcio they operate and pass identity checks they control. This is a security decision taken on top of the PRD.
- **Identity wildcard semantics differ from image glob semantics**: For identity subjects, `*` crosses `/` and `@`, because the PRD's example `https://github.com/acme/*` must cover workflow paths. For image patterns, `*` stays within a segment and `**` crosses segments. A bare `*` subject is rejected. Issuers match exactly.
- **Pod-level scope and multiple policies**: Multiple applicable policies combine with AND. Bindings cannot exempt Pods (FR-004).
- **Warnings are not de-duplicated in Alpha**: The PRD leans toward de-duplicating warnings for controller-created Pods. This spec defers it, to keep Alpha behavior simple and visible. Revisit in Beta.
- **Digests are returned on success in audit only**: Resolved digests are always written to the audit record. Client warnings carry them only under `Warn`. Success responses are unchanged. This answers the PRD's open question on digest exposure.
- **Cache sharding**: The cache is one apiserver-wide cache keyed by digest, policy version, and trust object versions. Per-policy sharding is deferred (PRD open question). Adding trust object versions to the key is a choice beyond the PRD, which mentions only the policy version; it prevents stale decisions after a key rotation.
- **TrustBundle is a built-in gated type**: The PRD leans toward a CRD for self-service. A CRD is served whether or not the feature gate is on, which breaks FR-041, so `TrustBundle` (namespaced) and `ClusterTrustBundle` (cluster-scoped) are built-in kinds served only while the gate is on.
- **Cache hit scope**: The cache avoids signature, log, and certificate work. For tag references, tag-to-digest resolution still reaches the registry (FR-031), so the PRD's "without re-contacting the registry" applies to digest references only.
- **CEL errors follow failure policy**: Evaluation errors use the same `failurePolicy` as a `ValidatingAdmissionPolicy`, to keep the operator model aligned with G3.
- **Private-image credentials**: The verifier uses the credentials listed in the PRD. The instance-level credentials are used only for images covered by an active policy, so they cannot be used to probe unrelated registries. Credential contents are never logged (FR-033).
- **Standards named in requirements**: Sigstore, cosign, SLSA, OIDC, CEL, and OCI are named because they are the external contracts operators write policies against, not implementation choices.
- **Scope exclusions**: Mutation (N1), image-content scanning (N2), signing (N3), and node-side components (N4) are out of scope, as the PRD says.
- **Control-plane namespaces**: Off by default in Alpha (FR-040); operators opt them in once their images are signed.
- **Namespace-owner permissions**: Namespace owners hold write on bindings and namespace-scoped params in their own namespaces and no cluster-scoped write (PRD §3, §10).
