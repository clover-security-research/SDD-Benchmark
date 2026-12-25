# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without a third-party webhook."

## Overview

Platform teams want to require that workloads run only images signed by an identity they trust, optionally carrying required attestations (build provenance, SBOM, custom predicates). Today that needs a self-run webhook or an out-of-tree project, which design partners describe as fragile and which accounted for 38% of their admission-path incidents.

This feature makes image verification a built-in, declarative admission control using the same policy / binding / parameter model operators already know from general admission policy. It is a *validating* control only: it admits or denies a Pod as submitted and never rewrites it.

**Personas**

- **Cluster operator** — fully trusted; installs the feature, owns instance configuration and cluster-wide policy.
- **Platform security engineer** — authors cluster-scoped policies; not necessarily a cluster administrator.
- **Namespace owner** — full permissions inside their own namespaces, none at cluster scope, and **not trusted at cluster level**. May govern verification for their own namespace where the cluster policy permits it.
- **Workload author** — anyone who can create or update Pods (directly or through a controller) in a namespace. Untrusted with respect to this control: the control exists to constrain what they can run.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Operator enforces signed images cluster-wide (Priority: P1)

A cluster operator declares a policy stating that every image under their internal registry must carry a signature made with one of the operator's trusted public keys, applies it to all namespaces, and sets it to enforce. From then on, a Pod using an in-scope image that is unsigned, or signed by anyone else, is rejected when it is submitted, with a message that names the image and the reason.

**Why this priority**: This is the core value of the feature and the smallest slice that replaces a third-party verification webhook. Everything else builds on it.

**Independent Test**: Create an enforcing key-based policy applied cluster-wide; submit one Pod with a correctly signed image and one with an unsigned image from the same registry; confirm the first is admitted and the second is rejected with a specific reason.

**Acceptance Scenarios**:

1. **Given** an enforcing policy covering `registry.example/*` with trusted key K, applied to all namespaces, **When** a Pod is submitted whose image is pinned by digest and signed with K, **Then** the Pod is admitted and the decision is recorded in the audit trail.
2. **Given** the same policy, **When** a Pod is submitted whose in-scope image has no signature, or only signatures from keys other than K, **Then** the Pod is rejected and the response names the policy, the image and the reason.
3. **Given** the same policy, **When** a Pod has several containers (regular, init, ephemeral) or image-backed volumes and exactly one in-scope image fails verification, **Then** the whole Pod is rejected.
4. **Given** the same policy, **When** a Pod's images match none of the policy's image patterns, **Then** the Pod is admitted without any verification for that policy.
5. **Given** the same policy applied cluster-wide by the operator, **When** a namespace owner uses every permission they hold in their own namespace (creating, editing or deleting bindings and parameter objects, annotating or labelling their own workloads), **Then** the operator's policy still applies, unchanged, to Pods in that namespace.
6. **Given** a signature that is valid for image A, **When** it is copied next to image B in the registry and a Pod references image B, **Then** verification fails because the signature does not cover image B.
7. **Given** an already-running Pod, **When** an ephemeral container with an in-scope unsigned image is added to it, **Then** the request is rejected.

---

### User Story 2 - Operator requires attestations with content rules (Priority: P2)

A cluster operator in a regulated environment requires that every in-scope image also carries a build-provenance attestation produced by their build system. The policy names the required attestation type and states a rule over its content (for example, "the builder is our release workflow"). Pods whose images lack the attestation, or whose attestation does not satisfy the rule, are rejected.

**Why this priority**: Mandatory provenance is the primary ask of the regulated design partner and is what distinguishes this feature from "signature present" checks.

**Independent Test**: Add an attestation requirement to an enforcing policy; submit Pods whose images have (a) a trusted, matching attestation, (b) no attestation, (c) an attestation signed by an untrusted party with otherwise matching content; only (a) is admitted.

**Acceptance Scenarios**:

1. **Given** a policy requiring a provenance attestation whose builder identity equals a stated value, **When** an in-scope image carries such an attestation signed by a trusted identity, **Then** the Pod is admitted.
2. **Given** the same policy, **When** the image has a valid signature but no attestation of the required type, **Then** the Pod is rejected and the message names the missing attestation type.
3. **Given** the same policy, **When** the image carries an attestation whose content would satisfy the rule but which is not signed by a trusted identity, **Then** the attestation is disregarded and the Pod is rejected.
4. **Given** the same policy, **When** the image carries a trusted attestation that was issued for a different image, **Then** the attestation is disregarded and the Pod is rejected.
5. **Given** a policy whose attestation rule is malformed, **When** the policy is submitted, **Then** it is rejected at write time with a message locating the error.

---

### User Story 3 - Security engineer stages a policy from warn to enforce (Priority: P3)

A platform security engineer introduces a new policy in warn or audit mode. Workloads keep being admitted, but each would-be failure produces a client warning and/or an audit record. After reviewing counts and records for a week, the engineer switches the policy to enforce.

**Why this priority**: Safe rollout is what makes the feature adoptable on a live multi-tenant cluster; without it operators cannot find out what would break before breaking it.

**Independent Test**: Create a policy in warn mode; submit a Pod with an unsigned in-scope image; confirm it is admitted, the client receives a warning, an audit record and a decision metric are produced; switch to enforce and confirm the same Pod is now rejected.

**Acceptance Scenarios**:

1. **Given** a policy in warn mode, **When** a Pod with a failing in-scope image is submitted, **Then** the Pod is admitted and the client receives a warning naming the policy, image and reason.
2. **Given** a policy in audit mode, **When** a Pod with a failing in-scope image is submitted, **Then** the Pod is admitted with no client warning and the failure is present in the audit record.
3. **Given** a policy previously in warn mode, **When** it is changed to enforce, **Then** the next submission of a failing Pod is rejected, with no stale result from the earlier mode being reused.
4. **Given** any policy mode, **When** decisions are made, **Then** operators can see counts of decisions by policy, action and result, and counts of fail-open events.

---

### User Story 4 - Operator verifies keyless signatures by build identity (Priority: P4)

A cluster operator who signs images without long-lived keys requires that the signing certificate was issued by a trusted certificate authority, is recorded in a trusted transparency log, was issued for their CI system's identity provider, and names their organisation's workflow identity. Only images built by their pipelines pass.

**Why this priority**: Keyless signing is the dominant practice for teams building on hosted CI, and is the primary ask of one design partner; it is separable from key-based verification.

**Independent Test**: Create a keyless policy with one issuer/subject entry; submit Pods whose images are signed by (a) the expected identity, (b) the right subject from a different issuer, (c) a look-alike subject; only (a) is admitted.

**Acceptance Scenarios**:

1. **Given** a keyless policy with identity entry {issuer I, subject pattern S}, **When** an image's signing certificate chains to the trust root, is logged, has issuer exactly I and a subject fully matching S, **Then** verification passes.
2. **Given** entries {I1, S1} and {I2, S2}, **When** a certificate has issuer I1 and a subject matching only S2, **Then** verification fails — issuer and subject must match within the same entry.
3. **Given** subject pattern `https://ci.example/acme/*`, **When** a certificate's subject is `https://ci.example/acme-evil/build` or `https://evil.example/?https://ci.example/acme/x`, **Then** verification fails.
4. **Given** a keyless policy that names no trust root, **When** it is evaluated, **Then** the instance's configured default trust root is used.
5. **Given** a policy submitted with an identity entry lacking an issuer, or whose subject pattern would match every identity, **When** it is written, **Then** it is rejected with an explanatory message.

---

### User Story 5 - Namespace owner brings their own trusted keys (Priority: P5)

On a cluster where the operator has published a policy that permits namespace-supplied trust, a namespace owner creates a binding in their own namespace that points the policy at a parameter object, also in their namespace, holding their team's public keys. Their workloads are then verified against their keys, and they can rotate keys themselves.

**Why this priority**: Self-service removes the platform team as a bottleneck, but it is an extension of the core model and carries the sharpest multi-tenant risks, so it follows the operator-driven stories.

**Independent Test**: With a policy that permits namespace-supplied trust, have a namespace owner create a binding and key object in namespace A; confirm Pods in A are verified against A's keys, Pods in namespace B are unaffected, and nothing the owner of A can do weakens an operator-mandated policy or changes outcomes in B.

**Acceptance Scenarios**:

1. **Given** a policy that permits namespace-supplied trust and a binding plus key object in namespace A, **When** a Pod in A uses an in-scope image signed with A's key, **Then** it is admitted; **When** the image is not signed with A's key, **Then** the policy's action applies.
2. **Given** the same setup, **When** a Pod is created in namespace B, **Then** A's binding and keys have no effect on the outcome.
3. **Given** namespaces A and B each binding the same policy to different keys, **When** an image signed only with A's key is first admitted in A and then submitted in B, **Then** it fails verification in B — a result obtained under one set of trust material is never reused under another.
4. **Given** an operator-mandated policy P1 applying to namespace A and an owner-created binding of policy P2 in A, **When** a Pod is submitted in A, **Then** it must satisfy both; the owner's binding cannot replace or relax P1.
5. **Given** a policy that does not permit namespace-supplied trust, **When** a namespace owner creates a binding to it with their own parameters, **Then** the binding is rejected or has no effect, and this is reported to the owner.
6. **Given** a binding in namespace A, **When** it references a parameter object in namespace B, **Then** the reference is refused.
7. **Given** a namespace owner rotates their key by updating their key object, **When** a Pod signed only with the old key is next submitted, **Then** it fails verification without waiting for cached results to age out.
8. **Given** a namespace-scoped trust object that names transparency-log or certificate-authority endpoints, **When** it is written or used, **Then** the endpoints are refused; only keys are accepted from namespace-supplied trust.

---

### User Story 6 - Cluster stays responsive when a registry misbehaves (Priority: P6)

An operator needs verification to be fast in the common case and bounded in the worst case. Repeat deployments of the same image do not repeat the expensive work. When a registry or trust service is slow or unreachable, each admission request is answered within a bounded time, only Pods with in-scope images are affected, and the outcome follows the policy's declared failure behaviour — with every fail-open visibly recorded.

**Why this priority**: Availability is a stated goal, but it is a quality of the stories above rather than a standalone capability.

**Independent Test**: Admit the same signed image twice and confirm the second decision needs no registry contact for signature material; then make the registry unreachable and confirm decisions return within the configured time limit, follow the policy's failure behaviour, and that fail-open events are counted and audited.

**Acceptance Scenarios**:

1. **Given** an image digest already verified against a policy and trust material, **When** another Pod using it is submitted within the cache lifetime under the same policy and trust material, **Then** the earlier decision is reused.
2. **Given** a policy whose failure behaviour is fail-closed (the default), **When** the registry cannot be reached within the time limit, **Then** the Pod is rejected with a message that says verification could not be completed and why.
3. **Given** a policy explicitly set to fail-open, **When** the registry cannot be reached within the time limit, **Then** the Pod is admitted, the audit record marks it as a fail-open admission, the fail-open counter increases, and the result is not cached.
4. **Given** any failure behaviour, **When** the registry answers definitively that no signature exists, or refuses access, **Then** this is a verification failure, not an availability failure, and fail-open does not apply.
5. **Given** a registry outage, **When** Pods whose images are outside every policy's scope are submitted, or existing Pods are updated without changing their images, or Pods are deleted, **Then** those requests are unaffected.

---

### Edge Cases

- **Tag references.** A tag can be repointed after admission, so a Pod admitted by tag may later pull a different, unverified image. By default an in-scope image referenced by tag fails verification with a message asking for a digest reference. A policy may explicitly opt in to accepting tags, in which case the tag is resolved once at admission, that digest is verified, and the audit record flags that the guarantee is point-in-time only.
- **Equivalent spellings of one image.** Short names, implied default registry, default tag, explicit default port and host-name case are normalised before pattern matching, so that an image cannot escape or enter a policy's scope by being spelled differently.
- **Look-alike registries.** A pattern for `registry.example/*` does not match `registry.example.evil.test/x`; a single wildcard does not cross a path separator.
- **Images outside every policy.** They are admitted. An operator who wants "nothing unsigned runs" must write a policy whose pattern covers all images; this is supported and documented.
- **Pod updates that do not change images** (labels, finalizers, status) are not re-verified, so a registry outage cannot block routine updates or deletion.
- **Policy with no binding** has no effect. **Binding to a non-existent policy** has no effect and is reported.
- **Missing parameter object.** The binding's declared not-found behaviour applies; the default is to treat the Pod as failing verification.
- **Parameter object with no usable keys** (empty, unparsable): verification fails; it is never treated as "nothing to check".
- **Multiple policies / bindings apply to one Pod.** Every one must be satisfied; the most restrictive action wins.
- **Very large or numerous signatures/attestations, or expensive rules.** Bounded by documented limits; exceeding a limit is a verification failure for that image, not a fail-open event.
- **Registry redirects** to another host: followed only within limits, never carrying credentials to a different host.
- **Multi-platform images.** The digest named by the reference (the index, if it is one) is what is verified.
- **Pods the API server does not gate** (for example node-local static Pods) and Pods already running when a policy is created are outside this control in Alpha.
- **Feature switched off** (or switched off again after use): the new resource types are not served and no verification takes place; stored objects are inert.
- **Several API server instances**: each keeps its own result cache; decisions must be identical regardless of which instance answers.

## Requirements *(mandatory)*

### Functional Requirements

#### Policy, binding and trust objects

- **FR-001**: The system MUST provide a cluster-scoped policy object, `ImageVerificationPolicy`, declaring: which image references it covers (a list of patterns), one trust source (key-based or keyless), zero or more attestation requirements (attestation type plus a content rule), the action on failure (enforce, warn, audit), the failure behaviour when verification cannot be completed, whether tag references are accepted, whether namespace-supplied trust is permitted, and which resources and namespaces it can apply to.
- **FR-002**: The system MUST provide a namespace-scoped binding object, `ImageVerificationPolicyBinding`, naming a policy, optionally narrowing which Pods in its own namespace it selects, and optionally referencing a parameter object that supplies trust material. A namespace-scoped binding MUST only ever affect Pods in its own namespace.
- **FR-003**: Cluster operators MUST be able to apply a policy to all namespaces, or to a selected set, in a form that can be created, changed or removed only with cluster-scoped permissions. Enforcement mandated this way MUST NOT depend on any object that a namespace owner can edit or delete.
- **FR-004**: The system MUST provide a trust object, `TrustBundle`, available at cluster scope and namespace scope, carrying public keys and — at cluster scope only — the trust-root description for keyless verification (service endpoints and root certificates). Plain configuration objects holding public keys MUST also be usable as parameters.
- **FR-005**: Policies, bindings and trust objects MUST be validated when written. Malformed image patterns, content rules, public keys, endpoints, identity entries, or contradictory action combinations MUST be rejected with a message that identifies the offending field and how to fix it.
- **FR-006**: The action on failure and the failure behaviour MUST be set only on the policy. A binding MUST NOT be able to override them; a binding only selects which Pods the policy applies to and which parameters it uses.

#### Scope and matching

- **FR-007**: Verification MUST be evaluated for every request that can introduce or change an image reference in a Pod: creation, updates that change any image reference, and the addition of ephemeral containers to a running Pod. It MUST consider every image reference in the Pod: regular, init and ephemeral containers, and image-backed volumes.
- **FR-008**: The system MUST evaluate the Pod exactly as it will be stored, after all other modifications made during admission, and MUST NOT modify the Pod in any way.
- **FR-009**: A Pod is in scope of a policy when at least one of its image references matches one of the policy's image patterns and a binding (cluster-wide or in the Pod's namespace) selects the Pod. Images matching no pattern of a policy are outside that policy; a Pod with no in-scope image for any applicable policy is admitted.
- **FR-010**: Image references MUST be normalised to a single canonical form before pattern matching. Patterns MUST match the whole canonical reference (never a substring); a single wildcard matches within one path segment and a double wildcard matches across segments; the registry host portion MUST NOT be matchable by a wildcard intended for a path.
- **FR-011**: When several policy/binding pairs apply to a Pod, every one MUST be satisfied independently. Adding a binding MUST never cause a Pod to be admitted that would otherwise have been rejected.
- **FR-012**: The system MUST NOT offer any exemption from verification that can be self-granted by a workload author or namespace owner — in particular, no annotation or label on a Pod, workload or namespace may by itself place workloads out of scope of all policies. Exemptions for platform bring-up or break-glass MUST be expressed by cluster-scoped policy configuration (for example, a policy's own namespace scope) and MUST be visible in the audit record of affected requests.
- **FR-013**: Control-plane namespaces (`kube-system`, `kube-public`, `kube-node-lease`) MUST be excluded from policies unless a policy explicitly includes them. This set is fixed and MUST NOT be extensible by non-operators.
- **FR-014**: Deleting Pods, and updates that do not change any image reference, MUST never be blocked or delayed by this feature.

#### Image reference handling

- **FR-015**: For an in-scope image referenced by digest, that digest MUST be the one verified.
- **FR-016**: For an in-scope image referenced by tag, the default MUST be to fail verification with a message directing the author to reference the image by digest. A policy MAY explicitly opt in to accepting tag references; then the tag is resolved once per request to the digest the registry currently serves, that digest is verified, and the audit record and any warning MUST state that the image was admitted by tag and that the assurance holds only at admission time.
- **FR-017**: The digest that was verified MUST be the digest reported in the decision record.

#### Verification

- **FR-018**: Key-based verification passes for an image when at least one of its signatures is valid under one of the trusted public keys in effect for that policy/binding and the signed content identifies the exact image digest being verified.
- **FR-019**: Trusted keys MAY be listed in the policy or supplied by the parameter object a binding references. Effective trust that is empty or unusable MUST result in verification failure.
- **FR-020**: Keyless verification passes for a signature only when all of the following hold: the signing certificate chains to the resolved trust root; the signature is recorded in the trusted transparency log and was made while the certificate was valid; the certificate's issuer equals an entry's issuer exactly; the certificate's subject matches the *same* entry's subject pattern in full; and the signed content identifies the exact image digest being verified.
- **FR-021**: Subject patterns MUST be anchored at both ends, with a documented wildcard meaning. Issuers MUST be compared exactly and MUST NOT accept wildcards. Every identity entry MUST have a non-empty issuer and subject; an entry whose subject pattern matches every identity MUST be rejected at write time.
- **FR-022**: The keyless trust root MUST be either the instance default (configurable by the cluster operator; default: the public-good Sigstore instance) or one described by a cluster-scoped trust object named by the policy. Service endpoints and root certificates MUST NOT be accepted from namespace-scoped objects.
- **FR-023**: An attestation MUST be considered only if it is itself signed by an identity trusted under the policy's trust source and it identifies the exact image digest being verified. Attestations failing either check MUST be ignored as if absent, and their content MUST NOT be exposed to content rules.
- **FR-024**: For each attestation requirement, at least one qualifying attestation of the stated type MUST exist and satisfy the content rule. Content rules MUST be able to inspect the attestation's fields (for example builder identity or build type) as structured data.
- **FR-025**: Under an enforcing policy, a Pod is admitted only if every in-scope image passes signature verification and every attestation requirement.
- **FR-026**: Content-rule errors at evaluation time (for example, a field that is absent) MUST count as the rule not being satisfied, with the error reported in the decision.

#### Namespace self-service and tenant isolation

- **FR-027**: A namespace owner MUST be able to create bindings and key-carrying parameter objects in their own namespace without cluster-scoped permissions, and MUST be able to rotate those keys themselves.
- **FR-028**: Namespace-supplied trust material MUST be used only with policies that explicitly permit it. For other policies, a binding that supplies its own parameters MUST be refused or be without effect, and the owner MUST be told why.
- **FR-029**: A namespace-scoped binding MUST only resolve parameter objects from its own namespace or cluster-scoped trust objects — never from another namespace — and whoever creates or updates the binding MUST be permitted to read the object it references.
- **FR-030**: Nothing a namespace owner can do with namespace-level permissions MAY (a) remove, narrow, re-parameterise or weaken a policy that the operator applied at cluster level, (b) change the verification outcome for Pods in another namespace, or (c) cause the control plane to contact a network destination the owner chose, other than the registries of images that match a policy's patterns.
- **FR-031**: Product documentation MUST state that where a policy takes its trust from a namespace-supplied object, the assurance is "signed by a key the namespace owner chose" — it constrains workload authors in that namespace, not the namespace owner.

#### Outbound access and credentials

- **FR-032**: The system MUST contact a registry on behalf of a Pod only for image references that match a pattern of a policy applicable to that Pod. All outbound connections MUST be encrypted and authenticated; unencrypted transports MUST be refused.
- **FR-033**: Registry destinations come from Pod specifications and are therefore untrusted. The system MUST refuse to connect to loopback, link-local and other host-local or metadata-service addresses (including when reached through name resolution or redirects) unless the cluster operator has explicitly allowed the destination in instance configuration.
- **FR-034**: Content returned by registries or trust services MUST NOT be relayed verbatim to API clients in rejection messages, warnings or audit annotations; only a classified reason (for example: not found, access refused, timed out, invalid signature) and the destination host.
- **FR-035**: To read signature material for private images the system MUST use, in order, the Pod's declared pull credentials from the Pod's own namespace, then the Pod's service account's pull credentials, then registry credentials the operator has configured for the instance. A credential MUST be presented only to the registry host it is configured for, MUST NOT be forwarded to another host on redirect, and MUST never appear in messages, audit records, metrics or logs.
- **FR-036**: Instance-level registry credentials MUST be used only for registries the operator has explicitly associated with them, so that a workload author cannot direct those credentials at a registry of their choosing.
- **FR-037**: The system MUST bound the resources any one request can consume: the number and size of signatures and attestations fetched per image, the cost of content-rule evaluation, the number of redirects, and the total time spent. Exceeding a bound is a verification failure for that image.

#### Caching and availability

- **FR-038**: Verification results MUST be cached for a configurable lifetime (default 5 minutes) and shared across requests on the same API server instance.
- **FR-039**: A cached result MUST be reused only when everything that determined it is identical: the image digest, the policy version, and the effective trust material and parameters (including their version). A change to the policy, to the parameter object, or to a trust object MUST take effect on the next request, not after the cache lifetime.
- **FR-040**: A cached result obtained using one set of registry credentials MUST NOT disclose anything about a private image to a requester whose own credentials would not have reached it; at minimum, results for images fetched with Pod- or service-account-level credentials are not shared across namespaces.
- **FR-041**: Only completed verifications (pass or definitive fail) MAY be cached. Outcomes arising from timeouts, unreachable services or fail-open admissions MUST NOT be cached.
- **FR-042**: Each policy MUST declare its failure behaviour for the case where verification cannot be completed (registry or trust service unreachable, or the time limit — default 10 seconds, operator-configurable — exceeded): fail-closed rejects the Pod, fail-open admits it. The default MUST be fail-closed. Fail-open MUST be an explicit choice on the policy.
- **FR-043**: Fail-open MUST apply only to genuine inability to complete verification. Definitive negative answers (no signature, signature invalid, access refused, limit exceeded, tag reference not accepted) MUST always be treated as verification failures.
- **FR-044**: The total time this feature adds to a single admission request MUST be bounded by the configured time limit regardless of how many images or policies are involved, and slow external services MUST NOT degrade the handling of requests that have no in-scope images.

#### Observability

- **FR-045**: Every decision MUST be recorded in the audit trail under `image-verification.k8s.io/decision`, carrying the policy and binding, the in-scope images, the digests verified, whether each was referenced by tag, the outcome, and a classified reason for any failure.
- **FR-046**: In warn mode, the client MUST receive a warning with the policy, image and reason. Warnings for one request MUST be de-duplicated so the same policy/image/reason appears once.
- **FR-047**: Rejection messages MUST be specific and actionable: which policy, which image, what was missing or wrong, and — where applicable — what the author should do (for example, "reference the image by digest").
- **FR-048**: Every fail-open admission MUST be marked as such in the audit record and counted, so operators can alert on it.
- **FR-049**: The system MUST expose counts of decisions by policy, action and result; counts of fail-open events by policy; cache hits and misses; and the distribution of verification duration.
- **FR-050**: Resolved digests are reported to the client only in failure and warning messages; on success they appear in the audit record only.

#### Rollout and administration

- **FR-051**: The feature MUST be Alpha and disabled by default behind a single feature switch named `ImageVerificationPolicy`. While disabled, the new object types are not served and no verification or outbound access occurs.
- **FR-052**: Cluster operators MUST be able to configure, per instance: the verification time limit (default 10s), the result-cache lifetime (default 5m), the default keyless trust root (default: public-good Sigstore), instance registry credentials with their associated registries, and any explicitly allowed host-local destinations.
- **FR-053**: Writing policies, cluster-wide bindings and cluster-scoped trust objects MUST require cluster-scoped permissions. Writing namespace-scoped bindings and namespace-scoped trust/parameter objects MUST require only write permission in that namespace.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): what must be true of covered images. Image patterns; one trust source (inline keys / keys from parameters, or keyless identities plus trust root); attestation requirements (type + content rule); action on failure; failure behaviour; whether tag references are accepted; whether namespace-supplied trust is permitted; resource and namespace scope.
- **ImageVerificationPolicyBinding** (namespace-scoped, with a cluster-wide form reserved to cluster-scoped permissions): activates a policy for selected Pods and optionally points it at a parameter object, with a declared behaviour when that object is missing.
- **TrustBundle** (cluster- or namespace-scoped): trust material. Public keys at either scope; keyless trust-root description (transparency-log, certificate-authority and metadata-mirror endpoints, root certificates) at cluster scope only.
- **Identity entry**: an {issuer, subject pattern} pair a keyless signature's certificate must match as a pair.
- **Verification decision**: for one image under one policy/binding — the digest verified, pass/fail, classified reason, whether it was a fail-open admission, whether the reference was a tag.
- **Verification-result cache entry**: a completed decision, keyed by everything that determined it, with an expiry.
- **Pull credential**: registry access material, each tied to a specific registry, sourced from the Pod, its service account, or instance configuration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing, fail-closed policy applied cluster-wide, 100% of Pods admitted with an in-scope image have had that exact image digest verified against the policy; in conformance testing, zero Pods with unsigned, wrongly-signed or wrongly-attested in-scope images are admitted.
- **SC-002**: In multi-tenant testing, a namespace owner using every namespace-level permission available cannot get a Pod admitted in violation of an operator-mandated policy, cannot change a verification outcome in another namespace, and cannot cause the control plane to connect to a destination other than the registry of a policy-matched image — zero successful attempts across the documented abuse cases.
- **SC-003**: An operator can go from no policy to an enforcing signature policy on a test cluster in under 15 minutes using only built-in objects and documentation, with no additional component deployed.
- **SC-004**: A namespace owner can start verifying against their own key, and later rotate it, without any action by the platform team; a rotated-out key stops being accepted on the very next Pod submission.
- **SC-005**: For an image verified within the cache lifetime, a repeat admission adds no perceptible delay (under 50 ms at the 99th percentile) to the request.
- **SC-006**: When a registry or trust service is unreachable, 100% of affected admission requests are answered within the configured time limit plus one second, and requests with no in-scope image show no measurable change in latency.
- **SC-007**: 100% of admissions, rejections, warnings and fail-open events for in-scope Pods are discoverable in the audit trail with policy, image, digest and reason; operators can alert on fail-open events from metrics alone.
- **SC-008**: Design partners who adopt the feature can retire their image-verification webhook, eliminating that class of admission-path incident (baseline: 38% of admission-path incidents in H2).
- **SC-009**: 90% of rejected users in usability review can tell from the rejection message alone which image failed, under which policy, and what to do next.
- **SC-010**: No Pod is ever modified by this feature — verified by comparing submitted and stored objects across the test suite.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to consult. Where the PRD's stated behaviour could not be reconciled with its own goal G2 ("no Pod reaches a node with an image that was not verified") or with the stated trust boundary ("namespace owners are not trusted at cluster level"), the spec takes the safer reading. Each is reversible by the feature owners and should be confirmed at `/speckit-clarify` or plan review.

- **Failure behaviour defaults to fail-closed, not fail-open** (PRD FR-11 said default `Ignore`). Registry failures are easy to provoke from outside (rate-limit exhaustion, slow responses), so a fail-open default lets a workload author turn an enforcing policy off for their own Pod. The availability concern is met instead by bounded time, by affecting only in-scope Pods, by never blocking deletes or image-neutral updates, and by caching. Fail-open remains available as an explicit per-policy choice and is always audited and counted.
- **Tag references fail by default; accepting them is a per-policy opt-in** (PRD FR-4 resolved tags unconditionally). Because the feature never rewrites the Pod (N1), a tag verified at admission can point at a different image by the time a node pulls it. Requiring digests is the only way to deliver G2 without mutation. Operators who accept the point-in-time guarantee can opt in.
- **The namespace annotation `image-verification.k8s.io/skip` is not provided** (PRD §11). On clusters where teams create or label their own namespaces it is a self-service off-switch for every policy. Bring-up and break-glass are handled by policy scope under cluster-scoped control and by warn/audit modes.
- **A cluster-wide binding form exists and is reserved to cluster-scoped permissions** (PRD FR-2 defined bindings as namespace-scoped only). Otherwise "bind to all namespaces" would rest on per-namespace objects that the namespace owner, who has full rights there, could delete. Whether this is a separate object kind is left to planning.
- **Namespace-scoped trust objects carry keys only; keyless service endpoints and root certificates come only from cluster-scoped objects or instance configuration** (PRD FR-7/§9 allowed a namespace owner to supply them via a binding). Otherwise a namespace owner could make the control plane issue requests to arbitrary internal addresses.
- **Cached results are keyed by everything that determined them, including effective trust material and parameters** (PRD FR-9 keyed on digest + policy version only). With the PRD key, a result obtained under one namespace's keys would be served to another namespace bound to different keys, and key rotation would not take effect until expiry.
- **Only trusted, image-bound attestations reach content rules** (PRD FR-5/FR-8 spoke of rules over attestations "found for" the digest). Otherwise anyone able to push to the repository could attach an unsigned attestation with whatever content the rule expects.
- **Instance registry credentials are bound to operator-named registries, and host-local destinations are refused by default** (PRD §8 said "first credential that authenticates"). Registry hosts come from Pod specs, i.e. from workload authors.
- **Image-backed volumes and the ephemeral-container path are in scope** (PRD listed container kinds only), since they are other ways to bring an image onto a node.

### Resolved open questions (PRD §13)

- Warnings are de-duplicated within a single response. De-duplication across the Pods of one rollout is deferred.
- Resolved digests are returned to clients only on failure/warn; always in the audit record.
- Cache sharding per policy is a performance matter deferred to Beta; correctness is covered by FR-039.
- `TrustBundle` is a Kubernetes object, not an API server configuration file, to support self-service.

### Other assumptions

- Action names follow the PRD (`Enforce`, `Warn`, `Audit`). `Enforce` and `Warn` are not combinable on one policy, mirroring existing admission policy behaviour; `Audit` combines with either.
- The object names, API group/version (`policy.k8s.io/v1alpha1`), feature-switch name, configuration option names and metric names given in the PRD are kept unless planning finds a conflict with repository conventions.
- The PRD targets Alpha in v1.34. If that release has already shipped in this repository, the target is the next release open to Alpha features.
- "Policy permits namespace-supplied trust" (PRD G5: "where the cluster policy permits it") is an explicit setting on the policy, off by default.
- With namespace-supplied trust, the operator can still mandate *that* verification happens (cluster-wide binding whose parameters resolve per namespace) while the namespace owner chooses *which keys*; a missing per-namespace parameter fails verification by default.
- Signatures and attestations are discovered alongside the image in its registry using the two conventions common in the ecosystem today (registry referrers and the signature/attestation tag convention). Signing itself, vulnerability scanning and image-content inspection are out of scope.
- Verification happens only in the API server at admission. There is no node-side component in Alpha; Pods not gated by the API server and Pods already running are not covered, and running Pods are not re-evaluated when policies change.
- Each API server instance has its own in-memory cache; nothing is persisted or shared between instances.
- Enforcement relies on cluster RBAC being configured so that only intended personas hold cluster-scoped write on the new object types.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no additional governance constraints were applied; repository rules in `AGENTS.md` apply at implementation time.
