# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)': a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, reusing the ValidatingAdmissionPolicy policy/binding/param model, supporting key-based and keyless (Sigstore) trust, per-namespace bring-your-own-key, cached results, and audit/warn/enforce rollout."

## Overview

Cluster operators need to guarantee that every Pod admitted under an enforcing policy runs an image signed by a trusted identity and carrying any attestations they require (e.g. SLSA provenance), without operating a separate verification webhook. This feature adds a built-in, validating admission control whose policies, bindings and parameters are ordinary Kubernetes objects, using the same policy + binding + params mental model as `ValidatingAdmissionPolicy`.

The PRD is the source for this spec. Where the PRD's mechanics would break its own headline guarantee (G2: "no Pod reaches a node with an image that was not verified against the applicable policy") or the soft-multi-tenant boundary it defines in §3, this spec picks the option that preserves those guarantees and records the decision under **Assumptions → Decisions that deviate from or tighten the PRD**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed images cluster-wide with a key (Priority: P1)

A cluster operator creates a verification policy requiring every image under `registry.helios.internal/**` to carry a signature verifiable with the organization's build public key, binds it to all namespaces, and sets it to `Enforce`. Pods referencing matching images that are unsigned, signed with another key, or not pinned by digest are rejected when submitted. Pods referencing matching, correctly signed, digest-pinned images are admitted.

**Why this priority**: This is the minimum viable supply-chain control and the core of G1/G2. Every other story builds on it.

**Independent Test**: With only key-based trust, one policy and one cluster-wide binding, submit Pods with (a) a signed digest-pinned image, (b) an unsigned image, (c) an image signed by a different key, (d) a tag-only reference, (e) an image outside the policy's image patterns. Expect admit, deny, deny, deny, admit.

**Acceptance Scenarios**:

1. **Given** an enforcing policy with key K matching `registry.helios.internal/**` bound cluster-wide, **When** a user creates a Pod whose image is `registry.helios.internal/app@sha256:<d>` and `<d>` has a valid signature by K, **Then** the Pod is admitted and the audit record shows the policy name, image, digest and "allow".
2. **Given** the same policy, **When** a user creates a Pod whose image digest has no signature by K, **Then** creation is rejected with a message naming the policy, the image, and the reason ("no signature verifiable with the configured keys").
3. **Given** the same policy, **When** a user creates a Pod referencing `registry.helios.internal/app:v1` (tag, no digest), **Then** creation is rejected with a message stating that images in scope of an enforcing policy must be referenced by digest, and showing the digest the tag currently resolves to.
4. **Given** the same policy, **When** an init container, ephemeral container (added via the ephemeral-containers subresource), or a container image changed by a Pod update references an in-scope image that fails verification, **Then** the request is rejected exactly as for a regular container on create.
5. **Given** the same policy, **When** a user creates a Pod whose image is `docker.io/library/busybox@sha256:...` (not matched by any policy), **Then** the Pod is admitted and no registry is contacted.
6. **Given** the same policy, **When** a Pod references the in-scope registry using an equivalent but differently written form (e.g. differing hostname case, explicit default port), **Then** it is treated as in scope exactly as the canonical form.

---

### User Story 2 - Required attestations (SLSA provenance) (Priority: P1)

A cluster operator extends the policy so matching images must also carry a signed SLSA provenance attestation whose builder identity equals their CI workflow, expressed as a CEL condition over the parsed attestation predicate.

**Why this priority**: Explicit regulated-customer requirement (Helios Bank) and part of G1.

**Independent Test**: Policy requiring a provenance attestation with `predicate.builder.id == "<expected>"`; test images with (a) matching signed attestation, (b) no attestation, (c) attestation with a different builder, (d) attestation not signed by a trusted identity, (e) attestation whose subject digest is a different image.

**Acceptance Scenarios**:

1. **Given** an enforcing policy requiring a provenance attestation with a CEL condition on `predicate.builder.id`, **When** the image has a trusted-signed attestation of that type for the same digest that satisfies the condition, **Then** the Pod is admitted.
2. **Given** the same policy, **When** the attestation is missing, unsigned/untrusted, names a different subject digest, or fails the condition, **Then** the Pod is denied and the message identifies which requirement failed.

---

### User Story 3 - Warn/Audit-first rollout (Priority: P2)

A platform security engineer creates a policy in `Warn` (and/or `Audit`) mode, observes warnings, audit annotations and metrics for a period, then changes it to `Enforce`.

**Why this priority**: Required for safe adoption (PRD §11) but only meaningful once P1 verification exists.

**Independent Test**: Create a `Warn` policy; submit a failing Pod; confirm it is admitted, the client sees a warning, the audit log carries the decision annotation, and the decision counter increments. Switch to `Enforce`; resubmit; confirm denial.

**Acceptance Scenarios**:

1. **Given** a `Warn` policy, **When** a non-compliant Pod is created, **Then** it is admitted, the client receives a warning naming policy, image and reason, and the decision is recorded in audit and metrics.
2. **Given** an `Audit`-only policy, **When** a non-compliant Pod is created, **Then** it is admitted without a client warning, and the decision is recorded in audit and metrics.
3. **Given** a policy that was `Warn`, **When** it is changed to `Enforce`, **Then** subsequent requests are evaluated under `Enforce`; no previously cached result produced under the old policy version is reused.

---

### User Story 4 - Keyless verification tied to a CI identity (Priority: P2)

A cluster operator configures keyless trust: signatures must come from certificates issued by the trust root (default: public Sigstore) whose OIDC issuer equals `https://token.actions.githubusercontent.com` and whose subject identity matches their organization's workflow identity pattern.

**Why this priority**: G4; design partner Verdant Health. Independent from key-based trust.

**Independent Test**: Keyless policy with one `{issuer, subject-pattern}`; test signatures whose certificates (a) match, (b) have the right subject but a different issuer, (c) have a subject outside the pattern, (d) chain to an untrusted root, (e) lack valid transparency-log inclusion.

**Acceptance Scenarios**:

1. **Given** a keyless policy with issuer I and subject pattern `https://github.com/acme/*`, **When** a signature's certificate chains to the trust root, has issuer exactly I, a subject matching the pattern, and valid transparency-log evidence, **Then** the image passes signature verification.
2. **Given** the same policy, **When** any of those conditions fails (including a subject such as `https://github.com/acme-evil/x` or `https://github.com/acme/../other`), **Then** that signature is not accepted.

---

### User Story 5 - Team brings its own signing key (Priority: P3)

A namespace owner whose cluster operator has published a "team-signed" policy that explicitly allows namespace-supplied keys creates, in their own namespace, a binding to that policy whose parameter object (in the same namespace) holds the team's public key. Their workloads then verify against their key; they rotate it without involving the platform team.

**Why this priority**: G5 (Umbra Robotics). Depends on P1 and on the binding/param model; must not weaken the multi-tenant boundary.

**Independent Test**: Two namespaces A and B, each with its own binding and key, same policy; verify A's image (signed by A's key) is admitted in A and denied in B; verify a cluster-mandated binding still applies in A regardless of A's own binding.

**Acceptance Scenarios**:

1. **Given** a policy that permits namespace-supplied keys and a binding in namespace A referencing a param object in A with key KA, **When** a Pod in A uses an image signed by KA, **Then** it is admitted.
2. **Given** the same setup and namespace B with key KB, **When** a Pod in B uses the same image (signed only by KA), **Then** it is denied — even if A's Pod was verified moments earlier (no cross-namespace cache reuse).
3. **Given** a namespace owner of A, **When** they create a binding whose param reference points to an object in another namespace, or whose selectors try to match Pods outside A, **Then** the binding is rejected at creation (or has no effect outside A) with an actionable message.
4. **Given** a cluster-scoped binding of a stricter policy covering namespace A, **When** A's owner creates, changes or deletes their own namespace binding, **Then** the cluster-scoped binding continues to be enforced; namespace bindings can add requirements but never remove or replace cluster-mandated ones.
5. **Given** a policy that does not permit namespace-supplied trust, **When** a namespace owner binds it with a param carrying their own key, **Then** the namespace key is not accepted as trust for that policy and the binding reports why.
6. **Given** any namespace-scoped param or trust object, **When** it specifies transparency-log, CA or TUF endpoints or root certificates, **Then** those values are rejected/ignored: trust roots and endpoints are only taken from cluster-scoped configuration.

---

### User Story 6 - Availability under registry trouble (Priority: P3)

An operator relies on cached results and a bounded verification time so that a slow or unreachable registry does not stall the API server, and chooses per policy whether unreachable verification material fails closed or open.

**Why this priority**: G6; operational hardening once verification works.

**Independent Test**: Simulate registry timeouts against a `Fail` policy and an `Ignore` policy; observe deny vs. admit-with-annotation, the fail-open metric, and latency bounded by the configured timeout. Repeat a verified digest and observe a cache hit with no registry contact.

**Acceptance Scenarios**:

1. **Given** a `failurePolicy: Fail` policy and an unreachable registry, **When** an in-scope Pod is created, **Then** it is denied within the configured timeout with a message naming the unreachable endpoint class (registry / transparency log / CA / TUF).
2. **Given** an `Ignore` policy and an unreachable registry, **When** an in-scope Pod is created, **Then** it is admitted, the audit record is annotated as fail-open, and the fail-open counter increments; the result is not cached as "allow".
3. **Given** a reachable registry and a signature that is present but invalid, malformed, oversized, or from an untrusted identity, **When** an in-scope Pod is created under an `Ignore` policy, **Then** it is **denied** under `Enforce` — `failurePolicy` only covers unavailability, never negative verification results.
4. **Given** a digest verified successfully within the TTL under identical policy, binding, params and trust-root versions, **When** another Pod uses it, **Then** no registry or trust endpoint is contacted.

---

### Edge Cases

- **Tag references**: a tag can be repointed between admission and kubelet pull, and this feature never mutates Pods (N1). Under `Enforce`, in-scope images referenced only by tag are denied; the denial message includes the currently resolved digest so the user can pin it. Under `Warn`/`Audit` the tag is resolved and verified for reporting only, with a warning/annotation that tag references would be denied under `Enforce`. A reference with both tag and digest is evaluated by digest.
- **Image reference normalization**: pattern matching runs on the fully normalized reference (implicit `docker.io` and `library/`, lowercase hostname, default port removed). Unparseable references in a namespace selected by any enforcing binding are denied rather than treated as "unmatched".
- **Pattern semantics**: in `matchImages`, `*` matches within one path segment and never crosses `/` or the host boundary; `**` matches one or more path segments; a bare `**` or a pattern whose host is a wildcard is rejected at policy validation unless an explicit field acknowledges registry-wide scope.
- **Multiple policies / bindings**: if several policy-binding pairs apply to one Pod, every one must pass; the result is the strictest action. Bindings are never "first match wins".
- **Pod updates**: images added or changed on update are verified; updates that leave images unchanged are not re-verified (an outage must not block label/annotation changes on running Pods).
- **Existing Pods**: Pods admitted before a policy existed are not retroactively evaluated or evicted.
- **Static/mirror Pods** created by the kubelet: static Pods are started node-side before any admission; mirror Pods are out of scope (N4). Documented limitation.
- **Missing params**: a binding whose param object is missing follows its `parameterNotFoundAction`; for `Deny` the Pod is denied; a missing param never silently means "no keys → allow".
- **Policy created but not yet propagated**: decisions use the policy set as currently observed by that API server; propagation delay is reported in observability and documented.
- **Feature gate disabled**: the new resources are not served and no verification occurs; existing objects are left in storage unchanged.
- **Resource limits**: oversized manifests, signature lists, attestation payloads, certificate chains or excessive numbers of in-scope containers per Pod are treated as verification failures (deny under `Enforce`), not as unavailability, so they cannot be used to force fail-open.
- **Redirects and private addresses**: outbound requests do not follow redirects to a different host, and do not connect to loopback, link-local (including cloud metadata) or other operator-denied address ranges unless the operator explicitly allows them.
- **Credential scope**: a registry credential is only ever presented to the registry host it was issued for; it is never sent to another host because the "first credential that works" search moved on.
- **Name collision**: Kubernetes already has `ClusterTrustBundle` (certificates API). The trust-material object in this feature must have a name and API group that cannot be confused with it (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Policy, binding and parameter objects**

- **FR-001**: The system MUST provide a cluster-scoped verification policy object with: image patterns (`matchImages`), trust configuration (key-based or keyless), required attestations (predicate type + CEL condition), validation actions (`Enforce`, `Warn`, `Audit`), failure policy (`Fail`, `Ignore`), match constraints (resources/namespaces the policy can apply to, mirroring `ValidatingAdmissionPolicy`), an optional parameter kind, and an explicit setting stating whether bindings may supply additional keys from namespace-scoped params.
- **FR-002**: The system MUST provide bindings at two scopes: (a) **cluster-scoped bindings**, writable only with cluster-scoped permission, which may select Pods in any namespace; (b) **namespace-scoped bindings**, writable by namespace owners, which only ever affect Pods in the binding's own namespace.
- **FR-003**: A binding MUST only narrow, never widen, its policy's match constraints, and MUST NOT override the policy's validation actions, failure policy, trust roots or transparency-log requirements.
- **FR-004**: A namespace-scoped binding's param reference MUST resolve only to objects in the binding's own namespace; a reference to any other namespace MUST be rejected at write time with a message explaining the restriction.
- **FR-005**: All policy-binding pairs that apply to a Pod MUST each pass; namespace-scoped bindings add requirements and MUST NOT disable, replace, or weaken cluster-scoped bindings.
- **FR-006**: Policy, binding and param objects MUST be validated on write (pattern syntax, CEL compilation and cost, mutually exclusive trust modes, non-empty keyless identities with exact issuer and non-empty subject pattern, PEM parse) and invalid objects rejected with field-specific messages.

**Scope and matching**

- **FR-007**: The system MUST evaluate Pod create, Pod update (for added/changed images), and the ephemeral-containers subresource, covering containers, init containers and ephemeral containers.
- **FR-008**: An image is in scope of a policy iff its normalized reference matches one of the policy's `matchImages` patterns and an active binding of that policy selects the Pod. Pods with no in-scope images MUST be admitted without contacting any external endpoint.
- **FR-009**: Image references MUST be normalized before matching (see Edge Cases), and pattern wildcards MUST have the segment semantics defined in Edge Cases.
- **FR-010**: The system MUST NOT provide any implicit exemption (namespace annotation, label, or hard-coded namespace) that removes Pods from policy scope. Exemptions (including for `kube-system` and break-glass) MUST be expressed in cluster-scoped objects (policy match constraints / cluster-scoped bindings) and are visible in the audit record.

**Image resolution**

- **FR-011**: Digest-pinned references MUST be verified against that digest.
- **FR-012**: Under `Enforce`, in-scope images referenced only by tag MUST be denied with a message containing the digest the tag currently resolves to (when resolvable). Under `Warn`/`Audit`, tags MUST be resolved and verified for reporting, flagged as "would be denied under Enforce: not digest-pinned".
- **FR-013**: The system MUST NOT modify the submitted object in any way (N1).

**Trust and verification**

- **FR-014**: Key-based trust MUST accept a signature only if it verifies with one of the policy's inline keys, the keys from a cluster-scoped param, or — only if the policy permits it — keys from the binding's same-namespace param.
- **FR-015**: Keyless trust MUST accept a signature only if its certificate chains to the resolved trust root, carries valid transparency-log evidence from that trust root's log, has an OIDC issuer exactly equal to a configured issuer, and a subject identity matching that entry's subject pattern. Subject patterns MUST be anchored full-string matches whose `*` does not cross `/`, `@` or `:` boundaries and MUST NOT allow path-traversal forms to match.
- **FR-016**: Trust roots (CA roots, transparency-log keys, and the CA/log/TUF endpoint URLs) MUST come only from the built-in `sigstore-public` default or from cluster-scoped trust objects referenced by the policy. Bindings and namespace-scoped objects MUST NOT supply or alter trust roots or endpoints.
- **FR-017**: Signatures and attestations MUST be retrieved from the image's registry using the OCI referrers mechanism or the cosign tag convention.
- **FR-018**: An attestation counts toward a requirement only if it is signed by trust accepted under FR-014/FR-015, its predicate type equals the required type, and its subject digest equals the image digest being verified. Its predicate MUST be available to the CEL condition as a parsed object.
- **FR-019**: CEL evaluation MUST be bounded by cost limits consistent with existing admission policy; exceeding them is a verification failure.

**Outbound access and credentials**

- **FR-020**: Outbound requests MUST be made only to (a) the registry host of an in-scope image and (b) the endpoints of a resolved, cluster-scoped trust root; MUST use TLS with certificate verification; MUST NOT follow cross-host redirects; MUST refuse loopback, link-local and operator-denied ranges unless explicitly allowed; and MUST bound response sizes.
- **FR-021**: Registry credentials MUST be tried in this order: the Pod's `imagePullSecrets` (same namespace), then the Pod's ServiceAccount's image pull secrets (same namespace), then API-server-level registry credentials. Each credential MUST only be presented to the registry host(s) it is configured for. API-server-level credentials MUST only be used for registry hosts the operator explicitly lists for that purpose.
- **FR-022**: Credential contents MUST never appear in audit annotations, warnings, events, logs or error messages.

**Caching**

- **FR-023**: Verification results MUST be cached in a shared, API-server-wide cache with a configurable TTL (default 5 minutes). The cache key MUST include every input that can change the result: image digest, policy identity and version, binding identity and version, param object identity and version, and trust-root identity and version. Credential-dependent fetch results MUST NOT be reusable by a request that could not itself have read them.
- **FR-024**: Fail-open results and unavailability errors MUST NOT be cached as "allow". Tag-to-digest resolutions MUST NOT be cached beyond the request (or MUST at most be cached for a short, separately configured interval used for reporting only).

**Availability**

- **FR-025**: Each verification MUST be bounded by a configurable timeout (default 10 seconds), and total added latency per admission request MUST be bounded by the same budget regardless of the number of in-scope images.
- **FR-026**: `failurePolicy` MUST govern only unavailability (endpoint unreachable, timeout, server error from the registry/trust endpoint). Missing, invalid, untrusted, malformed or oversized verification material, unparseable references, and CEL failures MUST be treated as verification failures.
- **FR-027**: `failurePolicy` MUST default to `Fail`. `Ignore` MUST be explicitly set by the policy author, and every fail-open admission MUST be audited and counted.

**Observability**

- **FR-028**: Every decision for an in-scope request MUST write an audit annotation (`image-verification.k8s.io/decision`) containing policy and binding names, images, resolved digests, action, result, and reason; fail-open admissions MUST be distinguishable.
- **FR-029**: Under `Warn`, failing verifications MUST return a client warning with the same content. Denials MUST return a message naming the policy, the image, and the specific failing requirement.
- **FR-030**: The system MUST expose counters for decisions (by policy, action, result), fail-open events (by policy), cache hits/misses, and a verification-duration histogram. Metric labels MUST NOT include image names, digests, or namespace names (bounded cardinality).

**Rollout and configuration**

- **FR-031**: The feature MUST be gated by an Alpha feature gate `ImageVerificationPolicy`, off by default.
- **FR-032**: The API server MUST expose settings for verification timeout (default 10s), cache TTL (default 5m), default trust root (default `sigstore-public`), allowed private address ranges, and API-server-level registry credentials with their host scope.

### Key Entities

- **Verification Policy** (cluster-scoped): image patterns, trust configuration (keys or keyless identities + trust-root reference), required attestations (predicate type + CEL condition), validation actions, failure policy, match constraints, param kind, and whether namespace-supplied keys are permitted.
- **Policy Binding** (cluster-scoped or namespace-scoped): referenced policy name, narrowing match selector, optional param reference (name, namespace — constrained to binding's namespace for namespace bindings, not-found action).
- **Trust Material Object** (cluster-scoped for trust roots; namespace-scoped variant carries keys only): public keys; and, cluster-scoped only, trust-root definition (CA roots, transparency-log keys, CA/log/TUF endpoint URLs).
- **Verification Result** (in-memory): decision, reason, resolved digest, the version tuple from FR-023, and expiry.
- **Decision Record** (audit annotation / warning): policy, binding, images, digests, action, result, reason, fail-open flag.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In conformance tests, 100% of Pods whose in-scope images lack valid trusted signatures or required attestations, or are not digest-pinned, are rejected under `Enforce` with `failurePolicy: Fail`, including via init containers, ephemeral containers, Pod updates and equivalent-reference spellings.
- **SC-002**: 0 test cases in which a namespace owner, using only namespace-scoped permissions, causes a Pod in another namespace to be admitted or denied, weakens a cluster-scoped binding, or changes the trust root or outbound endpoints used for verification.
- **SC-003**: 0 test cases in which a negative verification result (bad/missing/oversized/malformed material) is admitted via the `Ignore` failure path under `Enforce`.
- **SC-004**: Repeat verification of an already-verified digest under unchanged policy inputs adds under 10 ms at p99 to admission latency and makes no external requests.
- **SC-005**: With all external endpoints unreachable, admission requests for in-scope Pods complete (allow or deny per failure policy) within the configured timeout plus 1 second, and requests for out-of-scope Pods see no added latency.
- **SC-006**: An operator can take a policy from `Warn` to `Enforce` by editing one field, with the decision for the next request reflecting the change.
- **SC-007**: A design-partner operator can replace their existing image-verification webhook for the key-based and keyless use cases in the user stories without running any additional in-cluster component.
- **SC-008**: Every fail-open admission and every deny appears in the audit log with the decision annotation (100% in tests).

## Assumptions

### General

- Target release: the PRD names v1.34, but this checkout is developing 1.38; the feature targets Alpha in the next unreleased minor version.
- The existing CEL admission policy framework (policy/binding/param machinery, informers, cost limits) is reused; the new API group/version is `policy.k8s.io/v1alpha1` as the PRD states, subject to API review.
- Admission webhooks, image scanning, signing, and any node-side enforcement are out of scope (N2–N4).
- The API server has network egress to registries and trust endpoints that operators want to use; air-gapped clusters use a private Sigstore instance configured as a cluster-scoped trust root.
- The constitution file is an unfilled template, so no project-specific principles beyond `AGENTS.md` were applied.

### Decisions that deviate from or tighten the PRD

Each resolves a point that would otherwise have needed a clarification question; nobody was available to ask, so the choice favors the PRD's G2 guarantee and the §3 tenant boundary.

1. **Tag references denied under `Enforce` (FR-012)**. The PRD verifies the digest a tag resolves to at admission, but forbids mutation (N1), so the kubelet would later pull the tag and could get a different, unverified image — directly violating G2. Requiring digest pins is the only option consistent with both N1 and G2.
2. **`failurePolicy` defaults to `Fail` and covers only unavailability (FR-026, FR-027)**. The PRD default `Ignore` means anyone who can slow or break a registry or trust endpoint can bypass `Enforce`, contradicting G2. Availability-minded operators can still opt into `Ignore` explicitly; it is audited and counted.
3. **Trust roots and Sigstore endpoints only from cluster-scoped configuration (FR-016)**. PRD §6.4/§7.3/§9 let a binding or namespace object point `trustRoot` at arbitrary CA/log URLs. A tenant could then run their own CA, mint certificates for any identity the cluster policy trusts, and pass keyless verification; it also turns the API server into a request proxy to arbitrary URLs. Namespace owners can still bring their own *keys* (G5).
4. **Namespace-supplied keys only where the policy opts in, only for the same namespace, and additive (FR-001, FR-004, FR-005, FR-014)**. This is the PRD's "where the cluster policy permits it" in G5, made explicit, and keeps one tenant from affecting another.
5. **Cluster-scoped bindings added (FR-002)**. User story 1 binds a policy "to all namespaces", which a namespace-only binding resource cannot express without tenants being able to delete it. The resource name for the cluster-scoped binding is left to the plan.
6. **No namespace annotation skip (FR-010)**. PRD §11's `image-verification.k8s.io/skip: "true"` would let anyone who can create or annotate a namespace (common for self-service namespaces, e.g. Umbra) bypass every policy. Break-glass and staged adoption use policy match constraints / cluster-scoped bindings, which need cluster permission and are auditable. `kube-system` "off by default" means no policy ships pre-installed, not a hard-coded exemption.
7. **Full cache key (FR-023, FR-024)**. PRD keys the cache on digest + policy version only. Because params and bindings differ per namespace, that would let a result verified with namespace A's key admit the same digest in namespace B. Fail-open results are never cached as allow.
8. **Outbound request and credential restrictions (FR-020–FR-022)**. Image references in Pod specs are user-controlled; without restrictions, Pod creators could make the API server reach internal addresses or present the API server's own registry credentials to a host they choose. Credentials are host-scoped; API-server-level credentials apply only to operator-listed registries.
9. **Strict pattern semantics and reference normalization (FR-009, FR-015)**. Prevents bypass through alternate spellings of an image reference and over-broad identity matches like `https://github.com/acme/*` matching `acme-evil` or `../`.
10. **Attestations bound to the image digest and trusted signer (FR-018)**. Otherwise an attestation for another image, or an unsigned one, could satisfy a requirement.

### Resolved PRD open questions

- **Warning de-duplication**: not in Alpha. Warnings go to the client of each request; controller-generated Pods surface the warning to the controller, and aggregate volume is visible via metrics. Revisit for Beta.
- **Resolved digests on success**: always in the audit annotation; in client-facing output only on warning/denial.
- **Cache sharding**: not needed; the version tuple in the key makes edits self-invalidating. Revisit for Beta on memory grounds.
- **Trust material as CRD vs. config file**: a built-in API type (in-tree admission cannot depend on a CRD being installed). It needs a name that doesn't collide with the existing `ClusterTrustBundle`; final name decided in the plan.
