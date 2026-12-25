# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`): a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without a third-party webhook. Source: product requirements document (PRD), status Approved for implementation, target Alpha in v1.34."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Require trusted signatures on cluster images (Priority: P1)

A cluster operator wants every image under a given registry prefix to be signed by a trusted signer before any Pod using it can start. The operator creates a cluster-wide verification policy that names the image patterns it covers and the trust source for signatures (either a set of public keys, or a keyless signing identity expressed as issuer and subject). The operator binds the policy to the namespaces it governs and sets it to enforce. From then on, Pods whose in-scope images lack a valid signature from a trusted source are rejected at admission.

**Why this priority**: Signature enforcement is the core value of the feature and the most common platform ask. Without it no other story delivers protection.

**Independent Test**: Create one cluster policy covering a single registry prefix with a trusted key, bind it to one namespace, and submit one Pod signed by that key and one Pod with an unsigned image. The signed Pod is admitted; the unsigned Pod is rejected with a message naming the image and the reason.

**Acceptance Scenarios**:

1. **Given** an enforcing policy covering `registry.helios.internal/*` with a trusted public key and a binding in namespace `payments`, **When** a Pod with a correctly signed image under that prefix is created in `payments`, **Then** the Pod is admitted.
2. **Given** the same policy, **When** a Pod with an image under that prefix that has no signature is created in `payments`, **Then** the Pod is rejected and the rejection message names the image and states that no trusted signature was found.
3. **Given** a keyless policy that accepts signing identities with issuer `https://token.actions.githubusercontent.com` and a subject pattern `https://github.com/acme/*`, **When** a Pod whose image was signed by a workflow in the `acme` organization is created, **Then** the Pod is admitted.
4. **Given** the same keyless policy, **When** a Pod whose image was signed by an identity outside the configured issuer/subject entries is created, **Then** the Pod is rejected.
5. **Given** a Pod whose images match no policy's image patterns, **When** it is created, **Then** it is admitted without any verification taking place.

---

### User Story 2 - Require provenance attestations on cluster images (Priority: P1)

A regulated-cluster operator must be able to prove that every running image was produced by the organization's build system. The operator adds attestation requirements to a policy: the image must carry an attestation of a named predicate type (for example, an SLSA provenance statement), and the operator writes expressions over the attestation's contents, such as requiring a specific builder identity or build type. A Pod is admitted only if every required attestation is present, trusted, and satisfies the expressions.

**Why this priority**: Helios Bank and similar regulated buyers cannot accept signatures alone; provenance is a hard requirement for them, and it must ship in the same Alpha as signatures.

**Independent Test**: Create a policy requiring an SLSA provenance attestation whose builder identity equals one specific workflow. Submit one Pod whose image has a matching provenance attestation and one whose image is signed but has no provenance attestation, or whose builder identity differs. Only the first is admitted.

**Acceptance Scenarios**:

1. **Given** a policy requiring a provenance attestation with the expression that the builder identity equals a specific workflow reference, **When** a Pod whose image has a trusted provenance attestation with that builder identity is created, **Then** the Pod is admitted.
2. **Given** the same policy, **When** a Pod whose image is signed but has no provenance attestation is created, **Then** the Pod is rejected and the message names the missing predicate type.
3. **Given** the same policy, **When** a Pod whose image has a provenance attestation with a different builder identity is created, **Then** the Pod is rejected and the message names the failed expression.
4. **Given** a policy requiring two attestation types, **When** an image has only one of them, **Then** the Pod is rejected.

---

### User Story 3 - Roll out a policy safely in stages (Priority: P2)

A platform security engineer introduces a new policy in warning mode first, observes what would have been rejected, and only then turns on enforcement. During warning mode, every affected Pod is still admitted, but the client receives a warning and an audit record describes the decision. Namespaces that are not yet ready can be marked as temporarily out of scope so teams can land their workloads before their signing pipeline is in place.

**Why this priority**: Staged adoption is what makes enforcement practical in multi-team clusters, but the feature still delivers value at P1 without it.

**Independent Test**: Create a policy with validation actions set to warn and audit only, bind it to a namespace, and submit an unsigned Pod. The Pod is admitted, the client receives a warning containing the policy name and image, and the audit record shows a deny-would-have-applied decision. Then change the action to enforce and submit the same Pod: it is rejected.

**Acceptance Scenarios**:

1. **Given** a policy with validation actions `Warn` and `Audit` only, **When** an unsigned Pod is created, **Then** the Pod is admitted, the client receives a warning naming the policy and the image, and an audit record is written.
2. **Given** the same policy changed to `Enforce`, **When** the same Pod is created, **Then** the Pod is rejected.
3. **Given** a namespace annotated with `image-verification.k8s.io/skip: "true"`, **When** an unsigned Pod in that namespace is created, **Then** the Pod is admitted, no policy is evaluated, and the audit record shows that the namespace was skipped.
4. **Given** a namespace annotation of `image-verification.k8s.io/skip` set on a Pod instead of the namespace, **When** an unsigned Pod carrying that annotation is created, **Then** the annotation has no effect and the policy is enforced.

---

### User Story 4 - Namespace owner brings their own signing key (Priority: P2)

A team that owns a namespace wants its workloads verified against the team's own signing key, without filing a request with the platform team for every key rotation. The cluster policy explicitly permits namespaces to supply trust material. The team creates a binding in its own namespace that references a parameter object holding its public key. Pods in that namespace are then verified against the team's key. The team cannot change which images the policy covers, what attestations it requires, or whether it enforces.

**Why this priority**: This is the self-service story for many-namespace clusters. It depends on the core policy and binding model from User Stories 1 and 2.

**Independent Test**: As a namespace owner with write access only to namespace `team-a`, create a binding in `team-a` referencing a key stored in `team-a`. Submit a Pod signed with that key: it is admitted. Attempt to create or modify a cluster-scoped policy from the same identity: the request is denied.

**Acceptance Scenarios**:

1. **Given** a cluster policy that permits namespace-supplied trust material, **When** a namespace owner creates a binding in their namespace referencing a key parameter in the same namespace, **Then** Pods in that namespace are verified against that key.
2. **Given** the same namespace owner, **When** they attempt to create or change a cluster-scoped policy, **Then** the request is denied.
3. **Given** a binding in a namespace that references a key parameter, **When** the cluster policy does not permit namespace-supplied trust material, **Then** the binding's key is not used, the policy's own trust applies, and the audit record states that the namespace-supplied key was ignored.
4. **Given** a namespace owner whose binding points to a key that does not match the image's signature, **When** a Pod is created, **Then** it is rejected.

---

### Edge Cases

- A Pod has several in-scope images, and only one fails: the whole Pod is rejected, and the message names the failing image only.
- A Pod has init containers or ephemeral containers with in-scope images: those images are verified in the same way as main containers.
- An image is referenced by tag and the tag is moved to a different digest between admission and the node pulling the image: the verified digest is the one resolved at admission. This is a known limitation (see Assumptions).
- An image is referenced by digest: the digest is verified directly, without tag resolution.
- The image registry is unreachable or slow: the policy's failure policy decides. Under `Ignore`, the Pod is admitted with a fail-open annotation. Under `Fail`, the Pod is rejected with a message that states the verification could not complete.
- The trust endpoint for keyless verification is unreachable: treated the same as an unreachable registry.
- A verification exceeds the configured timeout: treated as a verification failure and handled by the failure policy.
- The registry requires credentials and none of the Pod's pull secrets, the service account's pull secrets, or the apiserver's registry credentials authenticate: treated as a verification failure.
- A binding references a policy that does not exist or is not active: the binding has no effect and no Pods are verified through it.
- A binding references a parameter object that does not exist: the binding's `parameterNotFoundAction` decides whether Pods are denied or the policy runs without the parameter.
- A signature exists but its signing certificate is expired or revoked at the time of admission: treated as not trusted.
- A policy expression returns a non-boolean value or fails at evaluation: the Pod is rejected and the message identifies the policy and expression.
- A policy or binding is changed while a cached decision exists: the cached decision is not reused for the new version.
- Trust material (keys or identities) is rotated: cached decisions made under the old material are not reused after the rotation takes effect.
- Existing running Pods that predate a policy are not re-verified or evicted when the policy is created.
- Credentials used to read signatures never appear in audit records, client warnings, or error messages.
- A Deployment or other controller object is created with an unsigned image: the controller object is accepted, and the Pods the controller creates are rejected (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Policies and bindings**

- **FR-001**: Operators MUST be able to create a cluster-scoped image verification policy that declares: the image reference patterns it covers, its trust source, its required attestations, its validation actions, its failure policy, and the resources and namespaces it may apply to.
- **FR-002**: Operators MUST be able to create a namespace-scoped binding that activates a named policy for the Pods it selects in that namespace, optionally narrowed by a resource selector and optionally referencing a parameter object.
- **FR-003**: Namespace owners MUST be able to create and manage bindings and parameter objects in namespaces where they hold write permission, and MUST NOT be able to create, modify, or delete cluster-scoped policies or cluster-scoped trust bundles.
- **FR-004**: A binding MUST NOT change a policy's image patterns, attestation requirements, validation actions, or failure policy. A binding can only select which Pods the policy applies to and which parameter objects supply trust material.
- **FR-005**: A Pod is in scope of a policy only if at least one of its container, init container, or ephemeral container image matches one of the policy's image patterns and an active binding selects the Pod. Pods with no in-scope images MUST be admitted without verification.
- **FR-006**: For a Pod with in-scope images, admission under `Enforce` MUST succeed only if every in-scope image passes every applicable policy.
- **FR-007**: Policy and binding objects MUST be validated when created or changed. A policy whose expressions do not compile, or whose image patterns are malformed, MUST be rejected with a message naming the offending field.

**Image reference resolution**

- **FR-008**: For an image referenced by tag, the verifier MUST resolve the tag to the digest currently served by the registry and verify that digest. For an image referenced by digest, the verifier MUST verify that digest directly.
- **FR-009**: Verification MUST NOT modify any field of the Pod, including image references, commands, and annotations. The feature is validation-only.

**Trust sources**

- **FR-010**: Key-based trust: a policy MUST accept a set of trusted public keys, provided inline or through a parameter object. A signature passes if it verifies against any trusted key.
- **FR-011**: Keyless trust: a policy MUST accept a list of identity entries, each consisting of an OIDC issuer and a subject. A signature passes if its signing certificate chains to the trust root and its issuer and subject match at least one entry.
- **FR-012**: Subject entries MUST support wildcard patterns so that a whole team or a whole organization can be admitted, for example `*@acme.com` or `https://github.com/acme/*`.
- **FR-013**: When a keyless policy does not name a trust root, it MUST use the cluster default trust root. The cluster default MUST be the public-good Sigstore instance unless the operator configures another.
- **FR-014**: Trust root endpoints (transparency log, certificate authority, TUF mirror) and roots MUST be settable only through cluster-scoped trust bundles. Namespace-scoped trust bundles MUST be able to supply keys only.
- **FR-015**: A policy MUST be able to opt in to letting namespace-supplied parameter objects provide its trust keys. Without that opt-in, namespace-supplied keys MUST NOT be used.

**Attestations**

- **FR-016**: A policy MUST be able to require attestations of named predicate types. Each required attestation MUST be present for the image, MUST pass the same trust rules as signatures, and MUST satisfy the policy's expressions for that predicate type.
- **FR-017**: Attestation contents MUST be available to policy expressions as structured fields so that expressions can assert on provenance fields such as builder identity and build type.
- **FR-018**: Policy expressions MUST use the same expression language as `ValidatingAdmissionPolicy`.
- **FR-019**: An expression that evaluates to a non-boolean value or fails at evaluation MUST cause the image to fail verification. This outcome MUST NOT be governed by the failure policy.

**Availability and failure handling**

- **FR-020**: Each policy MUST have a failure policy of `Fail` or `Ignore`. The default MUST be `Ignore`.
- **FR-021**: If a verification cannot complete because the registry or a trust endpoint is unreachable, returns an error, or exceeds the verification timeout, the failure policy decides the outcome. Under `Fail`, the Pod is rejected with a message stating that verification could not complete and why. Under `Ignore`, the Pod is admitted and a fail-open audit annotation is written.
- **FR-022**: The verification timeout MUST default to 10 seconds and MUST be configurable per apiserver.
- **FR-023**: Under `Fail`, a verification timeout MUST NOT delay admission beyond the configured timeout plus one second.

**Caching**

- **FR-024**: Definitive allow and deny decisions MUST be cached. The cache key MUST include the resolved digest, the policy version, and the versions of the bindings and trust material that were used.
- **FR-025**: A cache hit MUST return the earlier decision without contacting the registry or trust endpoints. Cached entries MUST expire after a configurable time-to-live, defaulting to 5 minutes.
- **FR-026**: The cache MUST be shared across all admission requests handled by the apiserver, so that one verification of a digest serves later admissions of the same digest.
- **FR-027**: Fail-open results and timeouts MUST NOT be cached.

**Validation actions and client feedback**

- **FR-028**: A policy's validation actions MUST be any combination of `Enforce`, `Warn`, and `Audit`. `Enforce` rejects a non-compliant Pod; `Warn` returns a warning to the client; `Audit` records the decision only.
- **FR-029**: On a `Warn` outcome, the client MUST receive a warning naming the policy, the image, and the reason for the failure. Warnings MUST NOT contain credentials.

**Staged adoption**

- **FR-030**: A namespace carrying the annotation `image-verification.k8s.io/skip: "true"` MUST be treated as out of scope for all policies. The skip MUST be recorded in the audit record of each Pod it covers.
- **FR-031**: The skip annotation MUST be honored only when it is set on the namespace. The same annotation on a Pod MUST have no effect.
- **FR-032**: The feature MUST ship with no active policies or bindings in any namespace, including control-plane namespaces such as `kube-system`. Operators MUST opt namespaces in explicitly.

**Observability**

- **FR-033**: Every decision MUST write an audit annotation with the key `image-verification.k8s.io/decision`. The annotation MUST carry the policy name, the matched images, the resolved digests, the outcome (allow or deny), and whether the namespace was skipped.
- **FR-034**: Every fail-open event MUST be recorded in the audit log with the same annotation and MUST be countable separately, so that operators can alert on it.
- **FR-035**: The feature MUST expose metrics for: decisions by policy, validation action, and result; fail-open events by policy; cache hits and misses; and verification duration.

**Credentials**

- **FR-036**: To read signatures and attestations for a private image, the verifier MUST try credentials in this order: the Pod's image pull secrets from the Pod's namespace, then the service account's image pull secrets, then the apiserver's configured registry credentials. The first credential that authenticates MUST be used. If none authenticates, the verification fails and the failure policy applies.
- **FR-037**: Registry and trust endpoint credentials MUST NOT appear in audit annotations, client warnings, or error messages.
- **FR-038**: Pulling images for the node is unchanged by this feature; the verifier's credentials are used for reads during admission only.

**Feature gating and configuration**

- **FR-039**: The feature MUST be controlled by a feature gate that is off by default in Alpha. With the gate off, the new resource types MUST NOT be served and no verification MUST take place.
- **FR-040**: The apiserver MUST accept configuration for the verification timeout (default 10 seconds), the cache time-to-live (default 5 minutes), and the default trust root (default `sigstore-public`).

**Trust bundles**

- **FR-041**: Trust material for keys and trust root endpoints MUST be expressible as a trust bundle object. Trust bundles MUST be available at cluster scope and at namespace scope, subject to FR-014.

### Key Entities

- **Image Verification Policy**: A cluster-wide rule. Holds the image patterns it covers, its trust source (keys or keyless identities and trust root), its required attestations and expressions, its validation actions, its failure policy, and the scope it may apply to.
- **Image Verification Binding**: A namespace-scoped activation of one policy. Holds the policy name, a resource selector that narrows the Pods it covers, an optional reference to a parameter object, and the behavior when that object is missing.
- **Trust Bundle**: A set of trusted public keys and, when cluster-scoped, trust root endpoints and roots. Namespace-scoped bundles can supply keys only.
- **Verification Decision**: The recorded outcome for one image under one policy. Holds the image reference, the resolved digest, the policy name, the outcome (allow, deny, or fail-open), and the reason.
- **Verification Cache Entry**: A stored decision keyed by digest and the versions of the policy, bindings, and trust material used, with an expiry time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test suite covering signed, unsigned, wrongly-signed, and differently-attested images, 100% of Pods with an in-scope image that fails an enforcing policy are rejected, and 0 such Pods are admitted.
- **SC-002**: A cluster operator can take a new policy from creation to enforcement, and observe its effect on a new Pod, within 10 minutes using only the documented steps.
- **SC-003**: With the image registry unreachable and the policy set to `Ignore`, Pod admission completes within the configured verification timeout plus 1 second for 100% of tested Pods, and every such Pod carries a fail-open audit annotation.
- **SC-004**: After a digest has been verified once, 100% of later admissions of that digest within the cache time-to-live complete without any call to the registry or trust endpoints.
- **SC-005**: Every admission decision for an in-scope Pod produces an audit record with the policy name, image, resolved digest, and outcome; coverage is 100% across the test suite.
- **SC-006**: A namespace owner without cluster-scoped permissions can enable verification against their own key for their namespace, and 100% of their attempts to change cluster-scoped policies are denied.
- **SC-007**: For 100% of admitted Pods, no field of the submitted Pod, including image references, differs from what was submitted.
- **SC-008**: Admission of Pods with no in-scope images shows no measurable added latency compared with the feature being off.

## Assumptions

Decisions below were made without a live clarification round, per the instruction that nobody was available to answer questions. Each is a reasonable default taken from the PRD or from security judgment. Owners should confirm them during planning or clarification.

- **Target and gating.** The feature ships as Alpha behind a feature gate that is off by default, per the approved PRD. The PRD names v1.34 as the target release. Plan and KEP work should confirm the release, since the repository's current development line may differ.
- **Failure policy default is `Ignore` (PRD-approved, flagged).** This default follows the approved PRD and the design partners' availability concern. It is in tension with PRD goal G2 ("no Pod reaches a node with an image that was not verified"): under `Ignore`, a registry outage admits unverified images. Operators who need G2 strictly must set `Fail` on each policy. Owners should decide whether the default should flip before Beta.
- **Tag-to-digest gap (known limitation).** Tags are resolved to digests at admission. If the tag moves before the node pulls the image, the running image can differ from the verified one. Alpha does not close this gap, because the PRD forbids rewriting image references (N1). Operators who need a strict guarantee should reference images by digest. Audit records show the resolved digest so the gap is visible.
- **Namespace-supplied keys require policy opt-in.** A namespace owner who chooses the key used to verify their own workloads could make any self-signed image pass a policy meant for a team-wide signer. So a policy must explicitly permit namespace-supplied trust material (FR-015). This still satisfies User Story 4 for policies that opt in.
- **Trust root endpoints are cluster-scoped only.** Letting a namespace owner point Rekor, Fulcio, or TUF endpoints or roots at their own infrastructure would let them forge verification. So namespace-scoped trust bundles supply keys only (FR-014). Private Sigstore deployments are configured by operators.
- **Trust bundle shape.** Trust bundles are a Kubernetes object (CRD-style), not an apiserver config file, following the PRD's lean for self-service. Cluster-scoped and namespace-scoped variants are both supported.
- **Cache key extended.** The PRD keys the cache on digest and policy version. This spec adds the binding and trust-material versions so that a key rotation takes effect immediately instead of after the TTL.
- **Only definitive decisions are cached.** Timeouts and fail-open outcomes are not cached (FR-027), so a transient registry problem does not poison the cache for 5 minutes.
- **Expression errors deny regardless of failure policy.** A policy authoring error should not be silently ignored by `Ignore`. Such errors should also be caught at policy creation where possible (FR-007).
- **Pods are the enforcement point.** Controller objects such as Deployments are accepted. Their Pods are rejected when the controller creates them. This means the User Story 1 wording "rejected at `kubectl apply`" applies to bare Pods. For controllers, the rejection surfaces on the Pod or ReplicaSet events. Warnings on controller objects are not in Alpha (see below).
- **Existing Pods are not re-evaluated.** Creating or changing a policy does not evict or re-verify Pods that already run. Enforcement applies to Pod creation and to Pod updates that touch images.
- **Namespace skip is namespace-only.** The `image-verification.k8s.io/skip` annotation is honored only on the Namespace object (FR-031). If Pod authors could set it, they could exempt themselves. Changing a Namespace's annotations is a cluster-scoped permission in practice, so namespace owners cannot use it to bypass policy.
- **Warning de-duplication is deferred.** Each admission that triggers a warning returns it. De-duplicating warnings for controller-generated Pods is deferred to Beta (PRD open question).
- **Digest visibility.** Resolved digests are always written to the audit annotation. They are returned to the client only as part of a warning or a rejection message, not on silent success (PRD open question, resolved in this direction).
- **Cache sharding.** The cache is one apiserver-wide cache, not sharded per policy (PRD open question; revisit in Beta).
- **Keyless default trust root.** `sigstore-public` is the default for keyless verification unless the operator changes the cluster default.
- **Dependencies.** The feature reuses the existing `ValidatingAdmissionPolicy` / binding / parameter machinery and its expression language. It depends on OCI registries for signatures and attestations and on Sigstore endpoints for keyless verification. It requires no node-side component (N4).
- **Out of scope.** Pod mutation (N1), image content scanning (N2), signing (N3), node-side enforcement (N4), backfilling verification for existing Pods, and verifying controller objects other than through the Pods they create.
