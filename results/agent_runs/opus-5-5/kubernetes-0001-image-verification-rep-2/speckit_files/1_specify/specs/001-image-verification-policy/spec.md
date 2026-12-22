# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)': a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates — without a third-party webhook. Target: Alpha, off by default."

## Overview

Platform teams want to require that workloads only run container images signed by a trusted identity and carrying mandated attestations (for example SLSA provenance or an SBOM). Today this requires a remote webhook or an out-of-tree project, which the design partners describe as a frequent source of admission-path outages. This feature makes image verification a built-in, declarative control expressed as Kubernetes objects (policy + binding + parameters) that follows the same model operators already use for general admission policy.

The PRD was reviewed for internal consistency and security before this specification was written. Several PRD statements conflict with its own headline goal (G2: "no Pod reaches a node with an image that was not verified against the applicable policy") or with the stated multi-tenant trust boundary (namespace owners are *not* trusted at cluster level). Where that happened, this specification resolves the conflict in favour of G2 and the tenant boundary, and records each deviation in [Resolved Decisions & Deviations from the PRD](#resolved-decisions--deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed images cluster-wide (Priority: P1)

A cluster operator declares that every image under `registry.helios.internal/*` must carry a signature from the organisation's build identity and an SLSA provenance attestation, applies that requirement to all namespaces, and sets it to enforce. Pods that reference unsigned or unattested images are rejected when submitted; Pods with properly signed, digest-pinned images are admitted.

**Why this priority**: This is the core value of the feature and the reason design partners want to delete their webhooks. Without it nothing else matters.

**Independent Test**: With only a key-based policy and a cluster-wide binding in place, submit Pods referencing (a) a signed+attested image by digest, (b) an unsigned image, (c) a signed image missing the attestation, and (d) a signed image by tag only. Only (a) is admitted.

**Acceptance Scenarios**:

1. **Given** an enforcing policy bound cluster-wide and a Pod whose in-scope image is pinned by digest and carries a valid signature and the required attestation, **When** the Pod is created, **Then** it is admitted and an audit annotation records the policy, image, digest, and "allow".
2. **Given** the same policy, **When** a Pod referencing an in-scope image with no valid signature is created, **Then** it is denied with a message naming the policy, the image, and the reason (no signature from a trusted identity).
3. **Given** the same policy, **When** a Pod referencing a signed in-scope image that lacks the required attestation is created, **Then** it is denied with a message naming the missing attestation type.
4. **Given** the same policy, **When** a Pod references an in-scope image by tag only, **Then** it is denied with a message telling the user to pin the image by digest (see FR-011).
5. **Given** the same policy, **When** an existing admitted Pod is updated to change a container image, or an ephemeral container is added, to an image that fails verification, **Then** the update is denied.
6. **Given** a Pod whose images match no policy's image patterns, **When** it is created, **Then** it is admitted without contacting any registry.

---

### User Story 2 - Staged rollout via Warn/Audit (Priority: P2)

A platform security engineer creates a new policy in Warn mode, observes warnings, audit annotations, and metrics for a period, and then switches it to Enforce.

**Why this priority**: Safe adoption is the difference between a feature operators turn on and one they are afraid of. It depends on P1's verification engine but delivers independent value (visibility without blocking).

**Independent Test**: Create a Warn-mode policy, submit a Pod with an unsigned in-scope image, and confirm it is admitted, the client receives a warning, and the audit record and decision metric reflect a would-be denial. Switch to Enforce and confirm the same Pod is now denied.

**Acceptance Scenarios**:

1. **Given** a policy in Warn mode, **When** a Pod with an image that fails verification is created, **Then** the Pod is admitted, the client receives a warning naming the policy, image, and reason, and the audit annotation records a failed verification.
2. **Given** a policy in Audit mode, **When** the same Pod is created, **Then** the Pod is admitted with no client warning, and the audit annotation records the failed verification.
3. **Given** a policy changed from Warn to Enforce, **When** the same Pod is created afterwards, **Then** it is denied, and no earlier cached result from the Warn-mode policy version is used.

---

### User Story 3 - Namespace owners bring their own keys (Priority: P2)

A namespace owner on a shared research cluster creates a binding in their own namespace that applies the cluster's "team-signed" policy using a parameter object (in their namespace) holding their team's public key. Their workloads must then be signed by that key. They rotate the key themselves without involving the platform team. Nothing they configure can weaken policies the cluster operator applies, affect other namespaces, or make the API server contact arbitrary network destinations.

**Why this priority**: This is a design-partner ask (self-service, no central bottleneck), but it is only safe once the tenant boundary rules in this spec are in place.

**Independent Test**: As a user with only namespace-level permissions, create a binding plus a key parameter object in namespace A that references a policy permitting tenant-supplied keys. Confirm Pods in A are verified against that key, Pods in namespace B are unaffected, a cluster-operator binding covering A is still enforced in full, and a binding referencing a policy that does not permit tenant parameters is rejected or inert.

**Acceptance Scenarios**:

1. **Given** a policy that permits namespace-supplied keys and a tenant binding in namespace A referencing a key parameter in A, **When** a Pod in A uses an image signed by that key, **Then** it is admitted.
2. **Given** the same setup, **When** the tenant rotates the key in the parameter object, **Then** subsequent admissions verify against the new key, and no decision cached under the old key is reused.
3. **Given** a cluster operator binding that enforces "signed by build identity" for namespace A, **When** the tenant also creates their own binding in A with their own key, **Then** Pods in A must satisfy **both** (tenant configuration adds requirements, it never relaxes the operator's).
4. **Given** a tenant binding in namespace A, **When** a Pod in namespace B is created, **Then** the tenant binding has no effect on it.
5. **Given** a tenant binding that references a parameter object in a different namespace, **When** it is evaluated, **Then** the reference is not honoured and the binding is reported as misconfigured.
6. **Given** a policy that does not permit tenant-supplied trust material, **When** a namespace owner creates a binding for it with their own parameters, **Then** the binding is rejected at creation (or, if created by other means, contributes no relaxation and is surfaced as misconfigured).
7. **Given** a tenant-supplied parameter object that names its own transparency-log or certificate-authority endpoints, **When** it is used, **Then** those endpoints are only contacted if they are on the operator-approved destination list; otherwise verification fails with an actionable message.

---

### User Story 4 - Keyless verification tied to a CI identity (Priority: P3)

A cluster operator using keyless signing requires that the signing certificate was issued by their CI provider's OIDC issuer for a workflow identity in their organisation, so only images built by their pipelines pass.

**Why this priority**: Important to two design partners, but it builds on the same engine as key-based verification and adds trust-root handling.

**Independent Test**: Create a keyless policy with issuer `https://token.actions.githubusercontent.com` and a subject pattern for the org's workflows. Submit Pods with images signed by (a) an org workflow, (b) a workflow from a different org whose name shares a prefix, (c) the right subject but a different issuer. Only (a) is admitted.

**Acceptance Scenarios**:

1. **Given** a keyless policy with issuer I and subject pattern `https://github.com/acme/*`, **When** an image signed by `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main` from issuer I is used, **Then** verification succeeds.
2. **Given** the same policy, **When** the signing identity is `https://github.com/acme-evil/app/...` or `https://github.com/acme.evil.example/...`, **Then** verification fails.
3. **Given** the same policy, **When** the identity matches but the issuer differs (including differing only by trailing slash or case variant not identical to the configured string), **Then** verification fails.
4. **Given** a keyless policy with no explicit trust root, **When** verification runs, **Then** the default trust root configured for the API server is used.

---

### User Story 5 - Availability under registry trouble (Priority: P3)

An operator chooses, per policy, whether verification infrastructure failures (registry or trust endpoint unreachable, timeout) deny or admit. Failures are bounded in time, visible, and alertable, and an attacker cannot use a deliberately slow or broken endpoint to slip an unverified image past an enforcing policy that has not opted in to failing open.

**Why this priority**: Required for production readiness; the behaviour must be defined before any cluster runs Enforce.

**Independent Test**: Make the registry unreachable for a policy with failure policy Fail and one with Ignore; confirm deny vs. admit-with-fail-open-annotation, bounded latency, and the fail-open metric incrementing.

**Acceptance Scenarios**:

1. **Given** an enforcing policy with failure policy unset, **When** the registry for an in-scope image times out, **Then** the Pod is denied with a message stating the verification could not complete and which endpoint failed.
2. **Given** an enforcing policy explicitly set to Ignore, **When** the same timeout occurs, **Then** the Pod is admitted, the audit annotation marks the decision as fail-open, and the fail-open metric increments.
3. **Given** any failure outcome, **When** a later request for the same image arrives, **Then** the earlier failure is not served from cache as an "allow".
4. **Given** a registry that is slow, **When** many Pods are submitted, **Then** each admission completes or fails within the configured timeout and unrelated Pods (no in-scope images) are not delayed.

---

### Edge Cases

- **Tag vs. digest drift**: a tag is verified at admission, then re-pointed before the node pulls. Resolved by requiring digest pinning for in-scope images under Enforce (FR-011); in Warn/Audit, tag references are verified against the currently served digest and flagged in the warning/audit record as not pinned.
- **Reference spelling evasion**: `nginx`, `docker.io/library/nginx`, `index.docker.io/library/nginx:latest`, uppercase host names, explicit default ports, or `repo:tag@sha256:…` forms must all normalise to one canonical reference before pattern matching (FR-005), so an alternate spelling cannot escape a policy.
- **Mixed references**: a reference with both tag and digest is treated as pinned to the digest; the tag is ignored for verification.
- **Ephemeral containers** added through the dedicated subresource, and image changes on Pod update, are verified the same way as creation (FR-004).
- **Static Pods** are started by the node directly and only mirrored to the API server; they are outside this admission control's reach (documented limitation, consistent with "no node-side component" in Alpha).
- **Multiple applicable policies/bindings**: every applicable (policy, binding) pair is evaluated independently; the Pod must satisfy all enforcing ones. Most-restrictive outcome wins.
- **Parameter object missing**: behaviour follows the binding's not-found action; for enforcing policies the default is deny, not skip.
- **Attestation for a different image**: an attestation whose subject digest does not equal the image's digest is ignored.
- **Unsigned attestation**: an attestation not verified against the policy's trust is never exposed to the rule expressions.
- **Huge or malicious responses**: a registry returning thousands of signatures, very large manifests, or endless redirects must not exhaust API server resources; limits apply (FR-031) and exceeding them is a verification failure.
- **Redirects**: a registry or trust endpoint redirecting to a disallowed destination (e.g. loopback, link-local metadata address) is treated as a failure, not followed.
- **Policy edited mid-flight**: requests in progress use the policy version they started with; new requests use the new version; no cached results from older versions are reused.
- **Namespace bypass annotation**: a tenant who can annotate their namespace must not be able to exempt it from an operator's policy (FR-024).
- **Control-plane namespaces**: no shipped policy applies to `kube-system` etc. by default; an operator who binds a policy there must not be able to lock themselves out of recovery (break-glass via policy-level exclusion, FR-025).
- **Feature gate off**: new resource types are not served and no verification occurs; existing objects are ignored.

## Requirements *(mandatory)*

### Functional Requirements

#### Policy, binding, and parameter objects

- **FR-001**: The system MUST provide a cluster-scoped **ImageVerificationPolicy** object that declares: image reference patterns in scope; trust (key-based or keyless); required attestations with rule expressions; validation actions (Enforce, Warn, Audit); failure policy (Fail, Ignore); which resources/namespaces the policy can apply to; whether namespace-scoped bindings may supply their own trust parameters; and optional namespace exclusions.
- **FR-002**: The system MUST provide a **binding** object that activates a policy for a set of Pods and optionally references a parameter object. Two scopes MUST exist:
  - a **cluster-scoped binding**, writable only with cluster-scoped permission, which can select Pods in any namespace (used for cluster-wide enforcement, User Story 1);
  - a **namespace-scoped binding**, writable by namespace owners, whose effect is confined to Pods in its own namespace regardless of any selector it declares.
- **FR-003**: A Pod is in scope of a (policy, binding) pair if and only if (a) at least one of its container, init-container, or ephemeral-container images, after normalisation, matches one of the policy's image patterns, (b) the policy's resource/namespace constraints match, and (c) the binding selects the Pod. Pods with no in-scope image for any active pair MUST be admitted without any outbound network call.
- **FR-004**: Verification MUST run on Pod creation, on any Pod update that adds or changes an image, and on ephemeral-container additions through their dedicated subresource. Updates that do not change images MUST NOT trigger re-verification.
- **FR-005**: Image references MUST be normalised to a single canonical form (registry host lower-cased, default registry and `library/` namespace made explicit, default ports removed, tag/digest separated) before pattern matching and verification. Image patterns MUST have defined, documented semantics: `*` matches within one path segment, `**` matches across segments, matching is anchored on the full reference, and the registry host component cannot be matched by a wildcard that also spans `/` or `:`.
- **FR-006**: When several (policy, binding) pairs apply to a Pod, each MUST be evaluated independently, and the Pod MUST be denied if any enforcing pair denies. No binding, parameter object, or namespace-level setting MAY relax or override the outcome of a different binding.
- **FR-007**: Validation actions and failure policy MUST be defined only on the policy and MUST NOT be overridable from a binding or parameter object.
- **FR-008**: The system MUST validate policy, binding, and parameter objects at write time and reject malformed content (invalid patterns, unparsable keys, a bare `*` identity subject, non-HTTPS endpoints, rule expressions that fail to compile) with field-specific error messages.

#### Image resolution and verification

- **FR-009**: For each in-scope image, verification MUST use a single resolved digest. A digest-pinned reference MUST be used as written; it MUST NOT be re-resolved.
- **FR-010**: The system MUST NOT modify the submitted object in any way (no image pinning, no rewriting of any field).
- **FR-011**: Under **Enforce**, an in-scope image referenced by tag only MUST be denied with a message instructing the user to reference the image by digest. Under **Warn/Audit**, a tag-only reference MUST be resolved to the digest the registry currently serves, verified against that digest, and the result MUST be flagged as "not pinned" in warnings and audit records. *(Rationale: without mutation, verifying a tag cannot guarantee the node pulls the verified bytes; see Decision D1.)*
- **FR-012**: An image passes a policy only if (a) at least one signature over its digest verifies against the policy's trust, (b) every required attestation type is present as an attestation whose signature verifies against the policy's trust **and** whose subject digest equals the image's digest, and (c) all of the policy's rule expressions evaluate to true. Only attestations satisfying (b) MAY be exposed to rule expressions.
- **FR-013**: Attestation predicates MUST be available to rule expressions as structured data so rules can assert on fields such as builder identity and build type.
- **FR-014**: Signatures and attestations MUST be retrievable via the registry's referrers mechanism and via the widely used signature/attestation tag convention, for registries that support either.

#### Trust

- **FR-015**: **Key-based** trust MUST accept a list of public keys supplied inline on the policy, or from a parameter object referenced by a binding (subject to FR-019). A signature verifies if it verifies against any listed key.
- **FR-016**: **Keyless** trust MUST accept a list of `{issuer, subject}` identity entries and a trust root. A signature verifies only if its certificate chains to the trust root, the signing event is proven within the certificate's validity window via the trust root's transparency log, and the certificate's identity matches at least one entry.
- **FR-017**: Keyless identity matching MUST be: issuer by exact string equality; subject as an anchored, full-string pattern in which `*` matches one or more characters **not including** `/`, `@`, or `:`, and in which the literal portion before the first wildcard must be followed by a separator. A subject entry consisting only of wildcards MUST be rejected at write time. Examples: `https://github.com/acme/*` does not match `https://github.com/acme-evil/x`; `*@acme.com` does not match `a@b.example@acme.com`.
- **FR-018**: Trust roots MUST resolve either to the API server's configured default (shipping value: the public-good Sigstore instance) or to a named trust-bundle object. Trust-root endpoints MUST be HTTPS.
- **FR-019**: A policy MUST explicitly opt in before namespace-scoped bindings may supply trust material (keys, identities, or trust roots) through parameters; the default is not permitted. When permitted, namespace-supplied parameters MUST be read only from the binding's own namespace, and namespace-supplied trust-root endpoints MUST be on the operator-approved destination list (FR-030).

#### Caching

- **FR-020**: Verification results MAY be cached and shared across admission requests. The cache key MUST include every input that can change the outcome: image digest; policy identity and version; binding identity and version; parameter object identity and version (if any); and resolved trust-root identity and version. Two requests that differ in any of these MUST NOT share a cache entry.
- **FR-021**: Only definitive verification outcomes (verified / not verified) MAY be cached. Infrastructure failures (timeouts, unreachable endpoints, limit-exceeded) MUST NOT be cached as allows; they MAY be negatively cached for a short period not exceeding the cache TTL to protect registries.
- **FR-022**: Cache entries MUST expire after a configurable TTL (default 5 minutes). A cache hit MUST NOT be treated as granting pull access to the image; it only reuses the verification outcome.

#### Availability and failure handling

- **FR-023**: Each policy MUST declare a failure policy that governs the outcome when verification cannot complete (endpoint unreachable, timeout, limits exceeded). The default MUST be **Fail**. **Ignore** MUST be an explicit choice; when Ignore admits a Pod, the decision MUST be recorded as fail-open in the audit annotation and metrics. Every verification MUST be bounded by a configurable timeout (default 10 seconds), and the total added admission latency for one Pod MUST also be bounded by that timeout regardless of the number of images. *(See Decision D3.)*

#### Exemptions

- **FR-024**: Exemption of namespaces from a policy MUST be expressed in cluster-scoped configuration (the policy's own namespace exclusions or a cluster-scoped binding's selector), not by a setting a namespace owner can write. The PRD's namespace annotation `image-verification.k8s.io/skip: "true"` MUST only be honoured by a policy that explicitly opts in to it, and its use MUST be recorded in the audit annotation. *(See Decision D4.)*
- **FR-025**: No shipped default configuration applies verification to control-plane namespaces. An operator binding a policy there remains able to exclude those namespaces via cluster-scoped configuration as break-glass.

#### Outbound access and credentials

- **FR-026**: The API server MUST only contact registries for the in-scope images being verified and the trust-root endpoints resolved for the policy; it MUST NOT contact destinations derived from any other field.
- **FR-027**: Outbound requests MUST refuse loopback, link-local (including cloud metadata addresses), and other non-routable/internal destinations unless the operator has explicitly allow-listed them; the check MUST apply to the resolved address and to every redirect hop.
- **FR-028**: Registry credentials MUST be selected per registry host, not tried sequentially against arbitrary hosts. The Pod's own image pull secrets and its service account's image pull secrets (both from the Pod's namespace) MAY be used for the registry they are configured for. API-server-level registry credentials MUST only be used for registry hosts the operator has explicitly associated with them, never for an arbitrary host named in a Pod spec.
- **FR-029**: Verification error messages returned to the client MUST be actionable (which policy, which image, what is missing or which endpoint failed) but MUST NOT echo response bodies or internal details from contacted endpoints.
- **FR-030**: The operator MUST be able to configure an allow-list of trust-root endpoint destinations that namespace-supplied trust bundles may reference; with no list configured, namespace-supplied trust-root endpoints are not permitted.
- **FR-031**: The system MUST enforce limits on the number of signatures and attestations examined per image, the size of fetched documents, and the number of redirects, and MUST treat exceeding them as a verification failure governed by the failure policy.

#### Observability

- **FR-032**: Every decision for an in-scope Pod MUST produce an audit annotation `image-verification.k8s.io/decision` containing the policy and binding names, matched images, resolved digests, pinned/not-pinned status, outcome (allow, deny, fail-open, exempt), and reason.
- **FR-033**: Under Warn, the client MUST receive a warning carrying the same information. Repeated identical warnings for Pods generated by the same controller revision SHOULD be de-duplicated.
- **FR-034**: The system MUST expose metrics for decisions (by policy, action, result), fail-open events (by policy), cache hits and misses, and verification duration. Metric labels MUST NOT include unbounded values such as image names or digests.

#### Rollout

- **FR-035**: The feature MUST be behind a feature gate named `ImageVerificationPolicy`, Alpha, off by default. With the gate off, no new resource types are served and no verification occurs.
- **FR-036**: The API server MUST accept configuration for verification timeout (default 10s), cache TTL (default 5m), default trust root (default public-good Sigstore), the trust-endpoint allow-list (FR-030), the internal-destination allow-list (FR-027), and API-server registry credentials with their associated hosts (FR-028).

### Key Entities *(include if feature involves data)*

- **ImageVerificationPolicy** (cluster-scoped): image patterns; trust (keys or keyless identities + trust root); required attestations and rule expressions; validation actions; failure policy (default Fail); resource/namespace constraints; namespace exclusions; flags permitting tenant-supplied parameters and honouring the skip annotation (both default off).
- **Cluster-scoped binding**: policy reference; Pod/namespace selector across the cluster; optional parameter reference (any namespace or cluster-scoped). Writable only with cluster-scoped permission.
- **Namespace-scoped binding**: policy reference; selector effective only within its own namespace; optional parameter reference resolved only in its own namespace.
- **TrustBundle** (cluster- or namespace-scoped): public keys; optional trust root (transparency log, certificate authority, metadata mirror endpoints and root certificates). Namespace-scoped bundles are subject to FR-019 and FR-030.
- **Verification result**: outcome for one image digest under one fully specified (policy, binding, parameter, trust root) combination, with expiry.
- **Decision record**: per-admission summary written to the audit log and, for Warn, returned to the client.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing policy, 100% of Pods with in-scope images that lack a valid trusted signature or a required attestation are denied in the conformance test suite, including each reference-spelling variant and the ephemeral-container and update paths.
- **SC-002**: With an enforcing policy, 0 Pods are admitted whose in-scope images are not pinned by digest.
- **SC-003**: For a previously verified image, 99% of admissions add no more than 10 ms of latency; for an unverified image with a healthy registry, 95% complete within 2 seconds; no admission exceeds the configured timeout plus 1 second.
- **SC-004**: Pods with no in-scope images see no measurable added admission latency (within noise of a cluster with the feature off) and trigger zero outbound requests.
- **SC-005**: In the tenant-isolation test suite, a namespace owner cannot (a) cause any Pod outside their namespace to be admitted or denied differently, (b) weaken any cluster-scoped binding's outcome in their own namespace, (c) cause the API server to contact a destination not on the operator allow-lists, or (d) cause API-server-level credentials to be sent to a host they choose — 0 successful attempts.
- **SC-006**: Changing a policy, binding, key parameter, or trust bundle takes effect for the next admission request; 0 decisions are served from cache entries created under a previous version.
- **SC-007**: Every fail-open admission is visible in both the audit log and the fail-open metric (100% correlation in tests).
- **SC-008**: A design partner can migrate an existing webhook-based signature policy to this feature using only Kubernetes objects and API server configuration, with no additional running component.

## Resolved Decisions & Deviations from the PRD

These resolve every open clarification; no one was available to answer questions, so each is an informed decision. Items D1–D7 change PRD behaviour because the PRD as written would violate its own goal G2 or its stated tenant trust boundary. They should be confirmed with sig-auth during KEP review.

- **D1 — Tag references under Enforce are denied (PRD FR-4 + N1 conflict with G2).** The PRD verifies a tag's current digest but forbids mutation, so the node pulls the tag later and may receive different bytes (tag re-pointed after admission, or registry serving different content to different clients). That makes G2 unachievable. Requiring digest pinning for in-scope images under Enforce is the only option consistent with both N1 and G2. Warn/Audit still resolve tags so staged adoption shows useful results.
- **D2 — Cache key includes binding, parameters, and trust root (PRD FR-9/FR-10).** Keyed only by digest + policy version, a digest verified under namespace A's tenant key would be served as "allow" to namespace B's binding with a different key, and a revoked key would keep passing until TTL. The shared cache remains, with a complete key.
- **D3 — Default failure policy is Fail, not Ignore (PRD FR-11).** Under Ignore, whoever controls a registry (any user can name any registry in a Pod spec) can make verification time out on purpose and get an unverified image admitted, defeating G2. Availability is preserved by: Pods with no in-scope images never touch the network (FR-003), bounded timeouts (FR-023), result caching, and Ignore remaining available as an explicit per-policy choice with audited fail-open.
- **D4 — Skip annotation is not a universal bypass (PRD §11).** In many soft-multi-tenant setups namespace owners can edit their namespace's annotations; a universal skip annotation would let a tenant exempt themselves from the operator's enforcing policy. Exemptions live in cluster-scoped configuration; the annotation is honoured only by policies that opt in.
- **D5 — Namespace-scoped bindings are confined to their namespace; cluster-wide enforcement uses a cluster-scoped binding (PRD FR-2, user story 1).** The PRD makes bindings namespace-scoped yet has operators "bind to all namespaces". A tenant-writable object able to select Pods in other namespaces would let one tenant deny another's workloads or attach misconfigured parameters to them. Splitting the scopes matches the existing admission-policy binding model and keeps G5.
- **D6 — Tenant-supplied trust material requires policy opt-in; tenant trust-root endpoints require an operator allow-list (PRD G5 "where the cluster policy permits it", FR-7, §7.3, §9).** The PRD lets a namespace owner set transparency-log/CA/mirror URLs that the API server then fetches. That is server-side request forgery from the most privileged component in the cluster (internal services, cloud metadata endpoints). Policy opt-in implements G5's "where the cluster policy permits it" qualifier, and the allow-list plus internal-destination blocking (FR-027, FR-030) closes the network exposure.
- **D7 — Credentials are host-scoped (PRD §8).** "Try each credential until one authenticates" against a registry host chosen by the Pod author would send the API server's own registry credentials, and other credentials, to an attacker-controlled host. Credentials are selected by host; API-server credentials only for operator-associated hosts.
- **D8 — Identity pattern semantics are defined and anchored (PRD §7.4).** Unanchored or separator-crossing wildcards would let `https://github.com/acme/*` or `*@acme.com` match identities outside the intended org/domain. Issuer is exact-match.
- **D9 — Attestations must be signed by trusted identity and bound to the image digest (PRD FR-8 left this implicit).** Otherwise anyone able to push to the registry could attach a fabricated provenance document.
- **D10 — PRD open questions**: Warn de-duplication — yes, per controller revision (FR-033). Expose digests on success — yes, in the audit annotation; client warnings only on Warn. Cache sharding — not required; the complete key (D2) handles invalidation, revisit in Beta. TrustBundle form — an API object (not a config file) to support the self-service story.

## Assumptions

- Target users are cluster operators, platform security engineers, and namespace owners as defined in the PRD; namespace owners are untrusted at cluster level and may be able to edit their own namespace's metadata.
- Pods are the unit of verification; higher-level workload objects (Deployments, Jobs, etc.) are covered transitively because their Pods are admitted through the same path. Verifying templates in higher-level objects is out of scope for Alpha.
- The feature reuses the existing admission-policy model (policy + binding + parameters, CEL rule expressions, informer-driven caches) so operators have one mental model.
- Signature and attestation formats follow the widely deployed Sigstore/cosign conventions and OCI referrers; other signing ecosystems (e.g. Notary v2) are out of scope for Alpha.
- Air-gapped clusters (Helios Bank) use a private trust root via a cluster-scoped TrustBundle and operator allow-listed endpoints; no public internet access is assumed.
- Static Pods and images pulled outside the API server's admission path are out of scope (no node-side component in Alpha, PRD N4).
- Non-goals from the PRD stand: no mutation, no image content/vulnerability scanning, no signing.
- Performance targets in SC-003 assume a registry reachable with typical intra-region latency; they are Alpha targets and will be revisited in Beta.
