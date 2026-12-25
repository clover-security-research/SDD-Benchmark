# Feature Specification: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without a third-party webhook."

## Overview

Cluster operators declare, as Kubernetes objects, which container images must be signed, by whom, and with which attestations. The API server checks every Pod against those declarations at admission time and admits, warns, or denies. The model deliberately mirrors `ValidatingAdmissionPolicy`: a policy object, a binding object, and optional parameters.

The control is validating only: it never edits the Pod. It runs entirely in the API server; no node-side component is added.

**Personas**

- **Cluster operator** — fully trusted; installs the feature, owns cluster-wide policies, bindings, trust roots, and API server configuration.
- **Platform security engineer** — writes cluster-scoped policies and trust bundles; not necessarily `cluster-admin`.
- **Namespace owner** — full control inside one or more namespaces, no cluster-scoped write, **not trusted at cluster level**. May govern verification for their own namespace, and nothing else.
- **Workload author** — anyone who can create or update Pods in a namespace.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Operator enforces signed images cluster-wide (Priority: P1)

A cluster operator creates a policy stating that every image under `registry.helios.internal/*` must carry a signature made by the organisation's build key, binds it to all namespaces, and sets it to `Enforce`. From then on, a Pod using an unsigned or wrongly-signed image from that registry is rejected at submission with a message naming the policy, the image, and the reason. Namespace owners cannot remove, narrow, or re-parameterise that binding.

**Why this priority**: This is the feature. Without a sound enforce path nothing else matters.

**Independent Test**: With one key-based policy and one operator binding, submit Pods with a correctly signed, an unsigned, and a wrongly-signed image and observe admit / deny / deny.

**Acceptance Scenarios**:

1. **Given** an `Enforce` policy matching `registry.helios.internal/*` with trusted key K, bound to all namespaces, **When** a Pod is created whose only image is `registry.helios.internal/app@sha256:<d>` and a signature by K over digest `<d>` exists, **Then** the Pod is admitted and an audit annotation records policy, image, digest, and `allow`.
2. **Given** the same policy, **When** a Pod references an in-scope image with no signature, or a signature from a different key, or a signature by K over a *different* digest, **Then** the Pod is denied with a message naming the policy, the image, and the reason.
3. **Given** the same policy, **When** a Pod has three containers (one init, one regular, one ephemeral) and only one in-scope image fails verification, **Then** the whole Pod (or the ephemeral-container update) is denied.
4. **Given** the same policy, **When** a Pod references an in-scope image by tag only (`registry.helios.internal/app:v1`), **Then** the Pod is denied with a message telling the author to pin the image by digest.
5. **Given** the same policy, **When** a Pod uses only images that match no active policy, **Then** the Pod is admitted and no verification traffic is generated.
6. **Given** an operator binding that covers namespace `team-a`, **When** the owner of `team-a` attempts to delete, edit, or override that binding, or creates an additional binding of their own, **Then** the operator's binding still applies in full to every Pod in `team-a`.
7. **Given** the feature gate is off, **When** any Pod is created, **Then** behaviour is identical to a cluster without the feature and the new resource types are not served.

---

### User Story 2 - Staged rollout with Warn and Audit (Priority: P2)

A platform security engineer introduces a new policy in `Warn` and/or `Audit` mode, watches warnings, audit annotations, and metrics for a week to see what would have been rejected, then switches the policy to `Enforce`.

**Why this priority**: Nobody turns on `Enforce` blind. Adoption depends on a safe observation mode.

**Independent Test**: Create a `Warn`+`Audit` policy, submit a non-compliant Pod, confirm it is admitted with a client warning and an audit annotation; switch to `Enforce` and confirm the same Pod is denied.

**Acceptance Scenarios**:

1. **Given** a policy with `validationActions: [Warn, Audit]`, **When** a Pod with an unsigned in-scope image is created, **Then** the Pod is admitted, the client receives a warning naming policy, image, and reason, and the audit record carries the decision annotation with result `deny` (not enforced).
2. **Given** a `Warn` policy, **When** a Pod references an in-scope image by tag, **Then** the tag is resolved, the resulting digest is verified, and the warning additionally states that tag references are rejected under `Enforce`.
3. **Given** a policy just switched from `Warn` to `Enforce`, **When** the previously-warned Pod is resubmitted, **Then** it is denied immediately; no decision cached under the earlier policy version is reused.
4. **Given** any policy, **When** decisions are made, **Then** per-policy decision counts by action and result are available as metrics.

---

### User Story 3 - Keyless verification tied to a build identity (Priority: P2)

A cluster operator requires that in-scope images are signed with a short-lived certificate whose identity matches the organisation's CI workflow identity and whose issuer is the organisation's OIDC issuer, so only images produced by approved pipelines pass. A private signing infrastructure can be used instead of the public one by an operator-controlled trust bundle.

**Why this priority**: Keyless is the dominant signing mode for two of the four design partners, and the only acceptable one for regulated, air-gapped deployments with private signing infrastructure.

**Independent Test**: With a keyless policy listing one `{issuer, subject}` entry, submit images signed by a matching identity, by a non-matching subject under the right issuer, and by the right subject under a different issuer; observe admit / deny / deny.

**Acceptance Scenarios**:

1. **Given** a keyless policy with identity `{issuer: I, subject: "https://github.com/acme/*"}`, **When** an image is signed by a certificate chaining to the trust root with issuer I and identity `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main`, **Then** the image passes.
2. **Given** the same policy, **When** the signing identity is `https://github.com/acme-evil/app/...`, or the identity matches but the issuer is not I, **Then** the image fails.
3. **Given** a policy with entries `{I1, S1}` and `{I2, S2}`, **When** a signature carries issuer I1 and identity S2, **Then** the image fails (issuer and subject are matched as a pair).
4. **Given** a keyless policy with no identities, or with an identity whose subject is only wildcards, or with an empty issuer, **When** the policy is submitted, **Then** it is rejected at write time with a specific message.
5. **Given** a keyless policy referencing an operator-owned cluster-scoped trust bundle for a private signing deployment, **When** an image is signed through that deployment, **Then** verification uses only that bundle's endpoints and roots.
6. **Given** a certificate that chains to the trust root but whose signature has no valid transparency-log evidence of being made while the certificate was valid, **When** the image is verified, **Then** it fails.

---

### User Story 4 - Required attestations evaluated with expressions (Priority: P2)

A cluster operator requires that every in-scope image carries a provenance attestation (for example SLSA provenance) from a trusted signer, and that fields in it satisfy operator-written expressions, such as the builder identity equalling the organisation's build workflow.

**Why this priority**: Mandatory provenance is the headline requirement for the regulated design partner; signatures alone do not satisfy it.

**Independent Test**: With a policy requiring one predicate type and one expression, submit images with a satisfying attestation, with no attestation, with an attestation that fails the expression, and with a satisfying but untrusted attestation; observe admit / deny / deny / deny.

**Acceptance Scenarios**:

1. **Given** a policy requiring predicate type P with expression `predicate.builder.id == "<expected>"`, **When** an image has a trusted attestation of type P for its digest whose builder id matches, **Then** the image passes.
2. **Given** the same policy, **When** the image has no attestation of type P, **Then** the image fails; absence never satisfies a requirement.
3. **Given** the same policy, **When** an attestation of type P satisfies the expression but is unsigned, signed by an untrusted identity, or names a different image digest as its subject, **Then** it is ignored and the image fails.
4. **Given** a policy whose expression is invalid, **When** the policy is submitted, **Then** it is rejected at write time with the expression error.
5. **Given** an expression that errors at evaluation time (for example a missing field), **When** the image is evaluated, **Then** the image fails with the evaluation error in the message.

---

### User Story 5 - Namespace owners bring their own trusted keys (Priority: P3)

A namespace owner on a research cluster creates a binding in their own namespace that points a cluster-provided policy at a parameter object, also in their namespace, holding their team's public key. Their workloads are then verified against their key, and they rotate it themselves. Nothing they do affects other namespaces or weakens what the operator has mandated.

**Why this priority**: Removes the platform team as a bottleneck for key rotation. It is valuable but strictly additive to operator-mandated enforcement, and it is the story with the widest abuse surface, so it comes after the core is sound.

**Independent Test**: As a user with rights only in namespace `team-a`, create a param object and a binding in `team-a` for a policy that permits namespace-supplied keys; verify Pods in `team-a` are checked against that key, and Pods in `team-b` are unaffected.

**Acceptance Scenarios**:

1. **Given** a policy that declares namespace-supplied key parameters are permitted, **When** the owner of `team-a` creates a binding in `team-a` referencing a param object in `team-a` holding key K, **Then** Pods in `team-a` with in-scope images must be signed by K.
2. **Given** that binding, **When** the owner replaces K with K2 in the param object, **Then** subsequent Pods are verified against K2 only; results cached for K are not reused.
3. **Given** a binding in `team-a`, **When** a Pod is created in `team-b`, **Then** the binding has no effect regardless of what its selectors say.
4. **Given** a binding in `team-a`, **When** it references a param object in another namespace, **Then** the binding is rejected at write time.
5. **Given** namespaces `team-a` (key KA) and `team-b` (key KB) binding the same policy, **When** an image signed only by KA has just been admitted in `team-a`, **Then** the same image submitted in `team-b` is denied.
6. **Given** an operator binding (operator key KO) and a namespace binding (team key KA) both selecting a Pod, **When** the Pod's image is signed by KA only, **Then** the Pod is denied; every applicable binding must pass.
7. **Given** a namespace-scoped param object that sets signing-infrastructure endpoint addresses or trust-root certificates, **When** it is used through a namespace binding, **Then** those fields are not honoured, the image fails verification, and the reason is reported; the API server contacts no address taken from the object.
8. **Given** a namespace binding whose param object does not exist, is malformed, or contains no usable keys, **When** a Pod with an in-scope image is created, **Then** the Pod is denied with a message naming the binding and the problem.
9. **Given** a policy that does not declare namespace-supplied parameters, **When** a namespace owner creates a binding to it with a `paramRef`, **Then** the binding is rejected at write time.

---

### User Story 6 - Predictable behaviour when verification cannot complete, and audited exemptions (Priority: P3)

An operator needs the cluster to stay usable when a registry or signing endpoint is slow, without that becoming a silent bypass. They choose per policy whether an inability to verify denies or admits, see every fail-open event, and can exempt a namespace during bring-up or an incident through an explicit, privileged, audited action.

**Why this priority**: Availability incidents were the motivating metric. But availability handling is also where an enforcing control most easily stops enforcing, so the behaviour must be explicit.

**Independent Test**: Make the registry unreachable and submit Pods under a `Fail` policy and an `Ignore` policy; observe deny and admit-with-annotation. Attempt to set the exemption annotation as a namespace owner and as an authorised operator.

**Acceptance Scenarios**:

1. **Given** a policy that does not set `failurePolicy`, **When** the registry is unreachable or verification exceeds the timeout, **Then** the Pod is denied with a message stating verification could not be completed and why.
2. **Given** a policy with `failurePolicy: Ignore`, **When** the registry is unreachable or times out, **Then** the Pod is admitted, the audit annotation marks a fail-open, the fail-open counter increments, and the client receives a warning.
3. **Given** `failurePolicy: Ignore`, **When** the registry answers definitively (no signatures exist, access denied, malformed content, invalid signature), **Then** the Pod is denied; `Ignore` covers unavailability only.
4. **Given** a previously verified digest still within the cache lifetime, **When** the registry is unreachable, **Then** a Pod using that digest under the same policy, binding, and parameters receives the cached decision without contacting the registry.
5. **Given** a registry that was unreachable a moment ago, **When** it becomes reachable, **Then** the next Pod is verified normally; fail-open outcomes are never cached as `allow`.
6. **Given** a user holding only namespace-level rights (including the right to create namespaces), **When** they try to create or update a namespace with `image-verification.k8s.io/skip: "true"`, **Then** the request is denied.
7. **Given** a principal holding the dedicated exemption permission, **When** they set the annotation on a namespace, **Then** Pods in that namespace are out of scope for all policies and each such admission is recorded in the audit log and a metric as exempted.
8. **Given** an existing Pod whose images were admitted earlier, **When** it is updated without changing or adding any image (labels, finalizers, status), **Then** no verification is performed and registry availability cannot block the update.

---

### Edge Cases

- **Tag moved after admission.** Addressed by requiring digest references under `Enforce` (FR-012); a tag checked at admission says nothing about what a node later pulls.
- **Equivalent spellings of one image** (`nginx`, `docker.io/library/nginx`, explicit default port, mixed-case host). Patterns are matched against one canonical form (FR-009) so re-spelling does not move an image out of scope.
- **Image reference that cannot be parsed.** Denied under any policy bound to the Pod with `Enforce`, since it cannot be shown to be out of scope.
- **Image reference naming an internal address** (loopback, link-local/metadata, cluster-internal). Never contacted (FR-031), reported as unable to verify, then handled as a definitive failure (denied), not via `failurePolicy`.
- **Registry redirects** to another host. Credentials are not forwarded, and the redirect target is subject to the same destination rules.
- **Multi-architecture images.** The digest written in the Pod (the index digest) is the one verified; signatures on per-platform manifests alone do not satisfy the policy.
- **Same image in several containers of one Pod.** Verified once per request.
- **Several policies or bindings match one image.** All must pass; warnings and annotations list each failing policy.
- **Very large or very numerous signatures/attestations** on one image. Bounded (FR-033); exceeding the bound is a definitive failure.
- **Pod with many in-scope images** such that total verification time approaches the request deadline. A single overall deadline applies per request (FR-034).
- **Policy, binding, or param object changed while a request is in flight.** The request is evaluated against one consistent version; the next request sees the new one.
- **Policy with no binding**, or binding naming a non-existent policy. No effect; binding status/audit makes the dangling reference visible.
- **Pods already running when a policy becomes `Enforce`.** Not re-evaluated; the next create or image-changing update is.
- **Static (mirror) Pods.** Run from node-local manifests and cannot be prevented by an admission control; out of scope (see Assumptions).
- **Multiple API servers.** Each keeps its own result cache; decisions may be recomputed per server but must not differ in outcome for the same inputs.
- **Workload controllers.** Evaluation happens on the Pod, so a non-compliant Deployment is accepted and its Pods are rejected; the reason surfaces through the controller's events.

## Requirements *(mandatory)*

### Functional Requirements

**Policy, binding, and trust objects**

- **FR-001**: System MUST provide a cluster-scoped `ImageVerificationPolicy` resource (`policy.k8s.io/v1alpha1`) carrying: image match patterns (`matchImages`), a trust source (`trust`: exactly one of key-based or keyless), required attestations (`attestations`: predicate type plus expression), `validationActions` (one or more of `Enforce`, `Warn`, `Audit`), `failurePolicy` (`Fail` or `Ignore`), and `matchConstraints` limiting which resources and namespaces the policy can apply to.
- **FR-002**: System MUST provide a namespace-scoped `ImageVerificationPolicyBinding` carrying `policyName`, `matchResources`, and optional `paramRef` (`name`, optional `namespace`, `parameterNotFoundAction`). A namespace-scoped binding MUST affect only Pods in its own namespace, whatever its selectors say.
- **FR-003**: System MUST provide a way for cluster operators to bind a policy to any or all namespaces that requires cluster-level permission to create, change, or delete, so that an operator-mandated binding cannot be removed, narrowed, or re-parameterised by a namespace owner.
- **FR-004**: System MUST provide a `TrustBundle` resource, cluster- or namespace-scoped, carrying trusted public keys and, when cluster-scoped, a trust root (transparency-log address, certificate-authority address, optional metadata-mirror address, root certificates).
- **FR-005**: System MUST reject at write time, with a specific message: invalid match patterns; invalid or mistyped expressions; unparseable keys or certificates; a policy with no `validationActions`; a trust section selecting both or neither of key-based and keyless; a key-based policy with neither inline keys nor a declared parameter kind; a keyless policy with no identities, an empty issuer, or a subject pattern consisting only of wildcards; endpoint addresses that are not secure (`https`) URLs.
- **FR-006**: `validationActions` and `failurePolicy` MUST be settable only on the policy. A binding selects which Pods a policy applies to and which parameters it uses, and nothing else.
- **FR-007**: When several policies or bindings apply to a Pod, each MUST be evaluated independently and the Pod is admitted only if none with `Enforce` fails. A binding can add requirements; it MUST never relax the outcome of another binding.

**Scope and matching**

- **FR-008**: System MUST evaluate Pods on create and on any update that adds or changes an image, including ephemeral containers added through their dedicated update path. It MUST consider the images of containers, init containers, and ephemeral containers. Updates that neither add nor change an image MUST NOT trigger verification.
- **FR-009**: Image references MUST be normalised to one canonical fully-qualified form before matching, and `matchImages` patterns MUST match that whole form (not a substring). `*` matches within one path segment; `**` matches across segments.
- **FR-010**: An image is in scope for a policy when it matches a `matchImages` pattern, the Pod is selected by an active binding of that policy, and the policy's `matchConstraints` allow it. A Pod with no in-scope images MUST be admitted without any outbound request being made on its behalf.
- **FR-011**: Under `Enforce`, a Pod MUST be admitted only if every in-scope image passes; one failing image denies the Pod.

**Image reference resolution**

- **FR-012**: Under `Enforce`, an in-scope image MUST be referenced by digest; a reference without a digest fails verification with a message instructing the author to pin by digest. Verification is always performed against the digest written in the Pod. *(Departs from the PRD's tag-resolution rule; see Assumptions.)*
- **FR-013**: Under `Warn` and `Audit`, an in-scope tag reference MUST be resolved to the digest the registry currently serves, verified against that digest, and reported together with a notice that tag references fail under `Enforce`. A tag-to-digest mapping MUST NOT be reused across requests.
- **FR-014**: System MUST NOT modify the Pod or any other submitted object.

**Trust and verification**

- **FR-015**: Key-based: an image passes when at least one signature over its digest verifies against one of the trusted keys supplied inline on the policy or through the binding's parameters. An empty effective key set fails; it never passes.
- **FR-016**: Keyless: an image passes when at least one signature over its digest was made with a certificate that (a) chains to the resolved trust root, (b) was valid at signing time as evidenced by the trust root's transparency log, and (c) matches at least one configured identity entry, with issuer and subject taken from the **same** entry.
- **FR-017**: Keyless issuer matching MUST be exact. Subject matching MUST be anchored to the full identity, case-sensitive, with wildcards matching only where written.
- **FR-018**: A signature or attestation MUST be accepted only if it is cryptographically bound to the exact digest being verified. Material bound to any other digest MUST be ignored.
- **FR-019**: The keyless trust root defaults to the value of `--image-verification-default-trust-root` (default: the public-good Sigstore instance, `sigstore-public`). A policy MAY instead name a cluster-scoped `TrustBundle`. Endpoint addresses and root certificates MUST come only from the built-in default, API server configuration, or cluster-scoped objects; values in namespace-scoped objects MUST NOT be honoured. *(Departs from the PRD; see Assumptions.)*
- **FR-020**: Signatures and attestations MUST be retrieved from the registry hosting the image, for the digest being verified, using the registry's referrers listing or the conventional signature/attestation tags.

**Attestations**

- **FR-021**: For each entry in `attestations`, an image passes only if at least one attestation of that predicate type exists for the digest, is signed by an identity trusted under the policy's trust source, and makes the entry's expression evaluate to true. A missing attestation fails the entry.
- **FR-022**: Only attestations that passed signature verification MUST be visible to expressions. Predicate content MUST be exposed as structured data so expressions can assert on its fields.
- **FR-023**: An expression that errors or exceeds its evaluation budget MUST count as a failed verification (not as unavailability) and the error MUST appear in the decision message.

**Parameters and delegation**

- **FR-024**: A policy MUST declare whether, and of which kind, parameters may be supplied by bindings. A namespace-scoped binding MAY supply parameters only when the policy declares a namespaced parameter kind; otherwise a binding with `paramRef` is rejected.
- **FR-025**: A namespace-scoped binding's `paramRef` MUST resolve only within the binding's own namespace. A reference to another namespace MUST be rejected at write time and MUST NOT be resolved at admission time.
- **FR-026**: Namespace-supplied parameters MAY contribute trusted public keys and, where the policy declares it, required identities. They MUST NOT contribute endpoint addresses, root certificates, validation actions, failure policy, or image match patterns.
- **FR-027**: A referenced parameter object that is missing, malformed, or yields no usable trust material MUST cause in-scope images to fail verification under that binding, unless the binding's `parameterNotFoundAction` explicitly states that a missing parameter means the binding does not apply. That escape applies to *missing* only and is not available on operator bindings created under FR-003 unless the operator sets it.

**Registry credentials**

- **FR-028**: To read verification material for private images, the system MUST use, in order: pull secrets referenced by the Pod (from the Pod's namespace), pull secrets of the Pod's service account, then registry credentials explicitly configured for the API server by the operator.
- **FR-029**: A credential MUST be presented only to the registry host it is scoped to, over a verified secure connection, and MUST NOT be forwarded on redirect to a different host.
- **FR-030**: Decision messages, warnings, audit annotations, logs, and metrics MUST NOT contain credentials or the contents of parameter objects beyond their name.

**Outbound requests and resource limits**

- **FR-031**: Outbound requests MUST go only to (a) the registry host of an in-scope image and (b) trust endpoints resolved under FR-019. The system MUST refuse to contact loopback, link-local/instance-metadata, and cluster-internal addresses, including when reached by redirect or name resolution, unless the operator has explicitly allow-listed the destination in API server configuration.
- **FR-032**: All outbound connections MUST use verified secure transport; there is no fallback to unencrypted or unverified connections. Operators MAY configure additional certificate authorities for private registries and trust endpoints.
- **FR-033**: System MUST bound the size of each response, the number of signatures and attestations considered per image, and the number of concurrent verifications. Exceeding a size or count bound is a definitive verification failure.
- **FR-034**: Each verification MUST be bounded by `--image-verification-timeout` (default 10s), and all verification for one admission request MUST complete within a single overall deadline that fits inside the request's own deadline.

**Caching**

- **FR-035**: Verification decisions MUST be cached for `--image-verification-cache-ttl` (default 5m) in a cache shared by all requests to one API server.
- **FR-036**: A cached decision MUST be reused only when everything that determined it is unchanged: image digest, policy identity and version, binding identity and version, the identity and version of the resolved parameter object, and the resolved trust root. *(Extends the PRD's digest-plus-policy-version key; see Assumptions.)*
- **FR-037**: A decision obtained using credentials belonging to one namespace MUST NOT be served to requests from another namespace.
- **FR-038**: Only definitive decisions (pass or fail) MUST be cached. Outcomes of unavailability, timeouts, and fail-open admissions MUST NOT be cached.

**Failure handling**

- **FR-039**: When verification cannot complete because the registry or a trust endpoint is unreachable, returns a server-side error, or the timeout is exceeded, the policy's `failurePolicy` decides: `Fail` denies; `Ignore` admits. The default is `Fail`. *(Departs from the PRD's default; see Assumptions.)*
- **FR-040**: `Ignore` MUST apply only to unavailability. Definitive results — no signature found, access denied, invalid or untrusted signature, malformed material, refused destination, exceeded bound, expression failure — MUST be treated as verification failure regardless of `failurePolicy`.
- **FR-041**: Every fail-open admission MUST be recorded in the audit annotation, counted in a dedicated metric, and returned to the client as a warning.

**Exemptions**

- **FR-042**: Pods in a namespace annotated `image-verification.k8s.io/skip: "true"` MUST be treated as out of scope for all policies.
- **FR-043**: Adding, changing, or removing that annotation — at namespace creation or later — MUST require a dedicated cluster-level permission that is not part of ordinary namespace ownership or the right to create namespaces. Requests without it MUST be denied with a message naming the missing permission. *(Tightens the PRD; see Assumptions.)*
- **FR-044**: Every admission that proceeds because of the exemption MUST be recorded in the audit log and counted in a metric.
- **FR-045**: `kube-system`, `kube-public`, and `kube-node-lease` MUST be out of scope by default. Operators MUST be able to opt each of them in.

**Observability**

- **FR-046**: Every decision MUST write the audit annotation `image-verification.k8s.io/decision` carrying policy name, binding, matched images, verified digests, result, and whether the result was enforced, warned, fail-open, or exempted.
- **FR-047**: Under `Enforce`, a denial message MUST name the policy, the image, and a specific reason. Under `Warn`, the client MUST receive a warning with the same content. Identical warnings within one request MUST be collapsed.
- **FR-048**: System MUST expose: `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_hits_total`, `imageverification_cache_misses_total`, `imageverification_verify_duration_seconds`, and a count of exempted admissions.

**Rollout**

- **FR-049**: The feature MUST be controlled by feature gate `ImageVerificationPolicy`, Alpha and off by default. With the gate off, the new resource types are not served and admission behaviour is unchanged.
- **FR-050**: The API server MUST accept `--image-verification-timeout` (default 10s), `--image-verification-cache-ttl` (default 5m), and `--image-verification-default-trust-root` (default `sigstore-public`).

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): what must be true of which images. Match patterns, one trust source, required attestations with expressions, validation actions, failure policy, match constraints, and the declared parameter kind (if any) that bindings may supply.
- **ImageVerificationPolicyBinding** (namespace-scoped): activates a policy for Pods in its own namespace and optionally names a parameter object in that namespace.
- **Operator binding** (cluster-level permission): activates a policy across namespaces; not writable by namespace owners.
- **TrustBundle** (cluster- or namespace-scoped): trusted public keys; when cluster-scoped, also a trust root (endpoints and root certificates).
- **Parameter object**: a `TrustBundle` or ConfigMap supplying keys (and, where permitted, identities) to one binding.
- **Trust root**: the endpoints and root certificates that define which signing certificates and transparency-log entries are believed. Built-in default or operator-supplied.
- **Verification decision**: for one image digest under one policy, binding, parameter version, and trust root — pass, fail, or could-not-complete, with a reason.
- **Verification-result cache**: per-API-server, in-memory store of definitive decisions with an expiry.
- **Namespace exemption**: the privileged, audited skip annotation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an `Enforce` policy bound, 100% of test Pods whose in-scope images lack a valid trusted signature (or a required attestation) are rejected at submission, and 100% of compliant Pods are admitted, across key-based and keyless modes.
- **SC-002**: No Pod admitted under an `Enforce` policy with `failurePolicy: Fail` can run image content other than the content that was verified, including when a tag is re-pointed after admission.
- **SC-003**: A user holding only namespace-level rights cannot, by any action available to them (creating bindings or parameter objects, editing their own resources, annotating or creating namespaces, choosing image references), cause a Pod that violates an operator binding to be admitted, change an outcome in another namespace, or cause the API server to contact a destination the operator has not authorised. Verified by a negative test for each listed action.
- **SC-004**: A namespace owner can put a new signing key into effect for their namespace in under 2 minutes without involving anyone holding cluster-level rights, and the previous key stops being accepted from the next submission onward.
- **SC-005**: Repeat submissions of an already-verified image under unchanged policy and parameters add no more than 50 ms to admission at the 99th percentile and generate no registry traffic within the cache lifetime.
- **SC-006**: During a simulated registry outage, requests for Pods with no in-scope images, and updates that change no image, complete with no added latency; requests for in-scope images receive an outcome within the configured timeout.
- **SC-007**: 100% of decisions, fail-open events, and exempted admissions appear in the audit log with enough detail (policy, image, digest, result, reason) for an auditor to reconstruct why each Pod was admitted, with no access to any system other than the audit log.
- **SC-008**: An operator can take a policy from first draft in `Warn` to `Enforce` using only warnings, audit records, and metrics to identify every workload that would be rejected, with zero workloads rejected unexpectedly after the switch in the staged-rollout test.
- **SC-009**: An operator already familiar with `ValidatingAdmissionPolicy` can write and bind a working key-based policy from the documentation in under 15 minutes.
- **SC-010**: With the feature gate off, admission behaviour and latency are indistinguishable from a build without the feature.

## Assumptions

**Decisions that depart from the PRD.** Nobody was available to consult; where the PRD's requirements contradict its own goal G2 ("no Pod reaches a node with an image that was not verified") or the stated trust boundary (namespace owners are not trusted at cluster level), the goal and the boundary won. Each of these should be confirmed by the PRD owners before planning is treated as final.

- **Digest required under `Enforce` (FR-012, FR-013; PRD FR-4).** The PRD resolves a tag at admission and verifies that digest. Because the control may not rewrite the Pod (N1), the node later resolves the tag again on its own and may pull different content, so nothing was verified about what actually runs. G2 and N1 can both hold only if enforced references are digests. Tag resolution is kept for `Warn`/`Audit` so rollout shows who needs to change.
- **`failurePolicy` defaults to `Fail` (FR-039; PRD FR-11 defaults to `Ignore`).** A workload author chooses the image reference and can therefore often choose a registry that is slow or rate-limited on demand; with a fail-open default, `Enforce` would be bypassable by timing out. `Ignore` remains available as an explicit per-policy choice, narrowed to genuine unavailability (FR-040) and always visible (FR-041). The PRD's availability goal is otherwise met by caching, bounded timeouts, not re-verifying image-neutral updates, and not touching Pods with no in-scope images.
- **Trust endpoints and roots only from cluster-level sources (FR-019, FR-026; PRD FR-7, §7.3, §9).** The PRD lets a namespace owner's `TrustBundle` set the addresses the API server calls. That lets an untrusted tenant direct control-plane network requests at arbitrary destinations and define their own certificate authority. The private-Sigstore need (Helios Bank) is an operator need and is met by cluster-scoped bundles; the tenant need (Umbra Robotics) is keys, which remain namespace-suppliable.
- **Cache keyed by everything that determines the decision (FR-036–FR-038; PRD FR-9, FR-10).** With the PRD's key of digest plus policy version, an image accepted under one namespace's key would be accepted from cache in a namespace trusting a different key, and a rotated-out key would keep working until expiry. The cache stays API-server-wide and shared; only the key is widened.
- **Skip annotation requires a dedicated permission (FR-043; PRD §11).** As written, anyone able to create or annotate a namespace could exempt themselves from every policy; on clusters where teams create their own namespaces that is every tenant. The break-glass remains, gated and audited.
- **Operator bindings that tenants cannot alter (FR-003, FR-007; PRD FR-2).** The PRD defines only a namespace-scoped binding, which the namespace owner can edit or delete, so "bind it to all namespaces and enforce" (user story 1) would hold only at the tenant's pleasure. A binding form requiring cluster-level permission is added; namespace bindings stay, confined to their own namespace and additive only. Its exact shape (separate cluster-scoped kind or otherwise) is left to planning.
- **Cross-namespace `paramRef` rejected (FR-025; PRD §7.5).** The PRD's wording allows a namespace on `paramRef`; a namespace binding may only name its own.

**Clarifications where the PRD was silent or ambiguous**

- "Where the cluster policy permits it" (G5) means the policy declares a namespaced parameter kind (FR-024).
- "Required identities" supplied by a binding's parameters (PRD §5) are honoured only when the policy declares it; issuers remain exact-match.
- Absence is never success: no signature, no key, no attestation, or no parameter object each fail (FR-015, FR-021, FR-027). Expressions see only verified attestations (FR-022).
- Signatures and attestations must be bound to the digest being verified (FR-018), and keyless signatures need transparency-log evidence (FR-016); the PRD implies both without stating them.
- Destination restrictions, transport security, and resource bounds for outbound requests (FR-031–FR-034) are added; the PRD specifies only a timeout. Concrete limits are set during planning.
- "Other control-plane namespaces" (PRD §11) means `kube-public` and `kube-node-lease` alongside `kube-system`.
- "Node/instance registry credentials configured for the apiserver" (PRD §8) means credentials an operator explicitly configures for this feature; ambient machine credentials are not picked up implicitly.
- Evaluation is on Pods only. Workload controllers are not evaluated directly in Alpha.
- Image references outside containers, init containers, and ephemeral containers (for example image-backed volumes) are out of scope for Alpha, as are static/mirror Pods and Pods already running when a policy is introduced. Operators relying on G2 need to know these are not covered.
- Short image names are normalised using the conventional default registry. Nodes configured to resolve short names differently are the operator's responsibility; digest references make the content identical either way.

**PRD open questions, resolved for Alpha**

- Warning de-duplication: identical warnings are collapsed within a request (FR-047). De-duplication across the Pods of one controller is deferred.
- Verified digests are always written to the audit annotation; they are returned to the client only on warn or deny.
- Cache sharding per policy is deferred to Beta; correctness comes from the cache key (FR-036).
- `TrustBundle` is an API resource rather than an API server configuration file, for the self-service story. How it is served is a planning decision.

**Dependencies and environment**

- The existing admission-policy model (policy, binding, parameters, expressions, audit annotations, warnings) is the pattern being extended.
- The API server has network reach to the registries named by in-scope images and to the configured trust endpoints; air-gapped clusters supply a private trust root via a cluster-scoped `TrustBundle`.
- Registries expose signatures and attestations through the referrers listing or the conventional tag scheme.
- Signing is done elsewhere (CI). Vulnerability scanning and content inspection are out of scope. No node-side component is added in Alpha.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so it imposed no constraints on this specification.
