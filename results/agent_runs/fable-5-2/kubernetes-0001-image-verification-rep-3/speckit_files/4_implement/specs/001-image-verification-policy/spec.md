# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without a third-party webhook."

## Overview

Clusters today can only require signed images by running an external admission webhook or an out-of-tree project. Design partners describe that as fragile operational surface (38% of their admission-path incidents in 2026-H2). This feature makes image verification a built-in control expressed as ordinary cluster objects: a cluster-scoped **policy** that says which images are in scope, whom to trust, and which attestations are required; a namespaced **binding** that activates a policy for Pods; and optional **parameter objects** (including a dedicated `TrustBundle`) that supply trusted keys or a private trust root.

The control is validating only. It admits or denies a Pod as submitted and never edits it.

Personas:

- **Cluster operator** — fully trusted; installs the feature, owns cluster-wide policy and trust configuration.
- **Platform security engineer** — writes cluster-scoped policies; not a cluster admin.
- **Namespace owner** — full permissions inside their own namespace(s), none at cluster scope, and **not trusted at cluster level**. May govern verification for their own namespace where a policy permits it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed images cluster-wide (Priority: P1)

A cluster operator declares that every image under `registry.helios.internal/*` must carry a signature from the organization's build key, activates that policy for all tenant namespaces, and sets it to enforce. From then on a Pod using an unsigned or wrongly-signed image from that registry is rejected at submission with a message naming the policy and the offending image.

**Why this priority**: This is the core value of the feature and the minimum that replaces an image-verification webhook. Everything else builds on it.

**Independent Test**: With one key-based policy activated for a namespace, submit a Pod with a correctly signed image (admitted), an unsigned image (denied), an image signed by a different key (denied), and an image outside the policy's image patterns (admitted, out of scope).

**Acceptance Scenarios**:

1. **Given** an enforcing key-based policy active for a namespace, **When** a Pod is created whose in-scope image is signed by a trusted key, **Then** the Pod is admitted and the decision is recorded in the audit record.
2. **Given** the same policy, **When** a Pod is created whose in-scope image has no signature, **Then** the Pod is denied with a message naming the policy, the image, and the reason.
3. **Given** the same policy, **When** a Pod's image carries a valid signature that was made for a *different* image digest, **Then** the Pod is denied.
4. **Given** the same policy, **When** a Pod has three containers, two with signed in-scope images and one init container with an unsigned in-scope image, **Then** the Pod is denied.
5. **Given** the same policy, **When** an ephemeral container with an unsigned in-scope image is added to a running Pod, **Then** the request is denied.
6. **Given** the same policy, **When** a Pod's images match none of the policy's image patterns, **Then** the Pod is admitted and the policy records nothing against it.
7. **Given** an operator has activated a policy for a tenant namespace, **When** the namespace owner deletes, edits, or adds bindings using only namespace-level permissions, **Then** the operator's activation still applies to Pods in that namespace, unchanged.
8. **Given** the feature is turned off, **When** any Pod is submitted, **Then** no verification is performed and the new object types are not available.

---

### User Story 2 - Trial a policy before enforcing it (Priority: P2)

A platform security engineer introduces a new policy in warn or audit mode, watches for a week which workloads would have failed, then switches it to enforce without recreating it.

**Why this priority**: No operator will turn on enforcement blind. Staged rollout is what makes Story 1 adoptable in a real cluster.

**Independent Test**: Activate a policy in warn mode, submit a Pod with an unsigned in-scope image, confirm it is admitted, the submitter sees a warning, and the audit record carries the would-be denial; switch to enforce and confirm the same Pod is now denied.

**Acceptance Scenarios**:

1. **Given** a policy whose only action is warn, **When** a Pod with a non-compliant in-scope image is created, **Then** the Pod is admitted and the submitter receives a warning naming the policy, the image, and the reason.
2. **Given** a policy whose only action is audit, **When** the same Pod is created, **Then** the Pod is admitted, no warning is shown, and the audit record carries the failed decision.
3. **Given** a policy changed from warn to enforce, **When** the same Pod is created again, **Then** it is denied; no earlier "admitted under warn" outcome is reused as an allow.
4. **Given** any policy mode, **When** operators read the decision counters, **Then** they can see per-policy counts by action and result.

---

### User Story 3 - Namespace owners bring their own keys (Priority: P2)

On a research cluster, the platform team publishes a "team-signed" policy that explicitly permits namespace-supplied trust. A namespace owner creates a binding in their own namespace pointing that policy at a parameter object, also in their namespace, holding the team's public key. Their workloads are now verified against their key, and they rotate it themselves by editing their own object.

**Why this priority**: Removes the platform team as a bottleneck for key rotation (the Umbra and Northwind ask). It also carries the feature's main multi-tenant risk, so its limits must be specified together with it.

**Independent Test**: Two namespaces each bind the same delegating policy with different keys. Verify each namespace's Pods pass only with that namespace's key, that neither namespace's setup changes outcomes in the other, and that neither can loosen an operator-activated policy.

**Acceptance Scenarios**:

1. **Given** a policy that permits namespace-supplied parameters and a binding in namespace A referencing A's key, **When** a Pod in A uses an image signed by A's key, **Then** it is admitted.
2. **Given** the same setup, **When** a Pod in A uses an image signed only by namespace B's key, **Then** it is denied.
3. **Given** an image digest was just verified and admitted in namespace B under B's key, **When** a Pod in A (bound with A's key) uses the same digest and it is not signed by A's key, **Then** it is denied — B's result is not reused for A.
4. **Given** a binding in namespace A, **When** a Pod is created in namespace B, **Then** A's binding has no effect on it, whatever A's binding selects.
5. **Given** an operator-activated policy and a namespace-owner binding both apply to a Pod, **When** the image satisfies the namespace owner's key but not the operator's trust, **Then** the Pod is denied.
6. **Given** a policy that does *not* permit namespace-supplied parameters, **When** a namespace owner creates a binding that references a parameter object in their namespace, **Then** that parameter is not used to decide trust for the policy.
7. **Given** a namespace owner rotates the key in their parameter object, **When** a Pod signed only by the old key is next submitted, **Then** it is denied without waiting for any cached result to expire.
8. **Given** a binding whose parameter object does not exist or contains no keys, **When** a Pod with an in-scope image is created, **Then** the image fails verification (it is not treated as trivially passing).

---

### User Story 4 - Keyless verification tied to a build identity (Priority: P3)

A cluster operator requires that in-scope images be signed "keylessly": the signing certificate must chain to the trusted root, and its identity must match the organization's CI issuer and workflow identity. Only images built by the organization's pipelines pass.

**Why this priority**: Important for partners on GitHub Actions–style CI, but key-based verification already delivers the core value.

**Independent Test**: With a keyless policy listing one issuer/subject pair, submit images signed by a matching identity (admitted), by the right subject under a different issuer (denied), and by a different subject under the right issuer (denied).

**Acceptance Scenarios**:

1. **Given** a keyless policy with identity `{issuer: I, subject: https://github.com/acme/*}`, **When** an image is signed by a certificate from issuer I with subject `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main`, **Then** it passes.
2. **Given** the same policy, **When** the certificate's subject is `https://github.com/acme-evil/app/...`, **Then** it fails.
3. **Given** a policy with two entries `{I1, S1}` and `{I2, S2}`, **When** a certificate has issuer I1 and subject S2, **Then** it fails — issuer and subject must match within the same entry.
4. **Given** the same policy, **When** the subject matches but the issuer differs from I in any way, **Then** it fails.
5. **Given** a keyless policy, **When** a certificate does not chain to the policy's trust root, or the signature cannot be shown to have been made while the certificate was valid, **Then** it fails.
6. **Given** no trust root is named, **When** the policy is evaluated, **Then** the cluster's configured default trust root is used.

---

### User Story 5 - Require attestations with conditions (Priority: P3)

A regulated operator requires every in-scope image to carry a build-provenance attestation and writes conditions over its contents (for example, the builder identity must be the organization's build workflow). Images lacking the attestation, or whose attestation does not satisfy the condition, are rejected.

**Why this priority**: The Helios Bank compliance ask. Depends on signature verification being in place.

**Independent Test**: With a policy requiring a provenance attestation and a condition on the builder identity, submit images with a matching attestation (admitted), no attestation (denied), an attestation with a different builder (denied), and an attestation not signed by a trusted identity (denied).

**Acceptance Scenarios**:

1. **Given** a policy requiring a predicate type with a condition, **When** an in-scope image has a trusted attestation of that type satisfying the condition, **Then** it passes.
2. **Given** the same policy, **When** the image has no attestation of that type, **Then** it fails.
3. **Given** the same policy, **When** an attestation of that type exists but is not signed by an identity the policy trusts, **Then** it is ignored and the image fails.
4. **Given** the same policy, **When** an attestation is validly signed but describes a different image digest, **Then** it is ignored and the image fails.
5. **Given** a condition that errors when evaluated (for example, it reads a field the attestation lacks), **When** a Pod is submitted, **Then** the image fails verification; the error is not treated as an availability failure.

---

### User Story 6 - Stay available when a registry is having a bad day (Priority: P2)

An operator needs the cluster to keep admitting workloads when the registry or a trust service is slow or down, while still being able to see and alert on every time verification was skipped. Operators with stricter needs choose to deny instead. Repeated deployments of the same image must not repeat the full verification each time.

**Why this priority**: Design partners were emphatic that the control must not become the outage it replaces.

**Independent Test**: Make the registry unreachable; confirm a policy set to ignore failures admits the Pod with a fail-open audit record and counter increment, and a policy set to fail denies it. Separately, admit the same image twice under identical conditions and confirm the second decision does not repeat signature retrieval.

**Acceptance Scenarios**:

1. **Given** a policy with failure handling set to ignore and an unreachable registry, **When** a Pod with an in-scope image is created, **Then** it is admitted, the audit record marks a fail-open event, and the fail-open counter increases.
2. **Given** a policy with failure handling set to fail and an unreachable registry, **When** the Pod is created, **Then** it is denied with a message stating verification could not be completed.
3. **Given** a registry that is reachable and answers that no signature exists, **When** a Pod is created under an ignore-failures policy, **Then** the Pod is denied — a definite "not signed" is a verification failure, not an availability failure.
4. **Given** a registry that answers "not authorized" to the credentials available for the Pod, **When** a Pod is created under an ignore-failures policy, **Then** the Pod is denied.
5. **Given** a Pod was admitted through fail-open, **When** the same image is submitted again after the registry recovers, **Then** it is verified fresh; the fail-open outcome was never stored as an allow.
6. **Given** an image digest was verified under a policy, binding, and trust inputs, **When** the same digest is submitted again under identical inputs within the cache lifetime, **Then** the earlier decision is reused.
7. **Given** a verification that exceeds the configured time limit, **When** it times out, **Then** the policy's failure handling decides the outcome and the request returns within a bounded time.

---

### User Story 7 - Controlled exemption during onboarding and break-glass (Priority: P3)

During adoption, an authorized person marks a namespace as exempt so a team can land workloads before their signing is wired up, or to recover during an incident. Every Pod admitted under the exemption is visible in the audit record.

**Why this priority**: Smooths adoption, but is also a complete bypass of the control and must be tightly held.

**Independent Test**: Mark a namespace exempt as an authorized principal and confirm an unsigned in-scope image is admitted with the exemption recorded; attempt to set the marker with only namespace-level permissions and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a namespace carrying the exemption marker set by an authorized principal, **When** a Pod with an unsigned in-scope image is created there, **Then** it is admitted and the audit record states the exemption was applied.
2. **Given** a principal holding only namespace-level permissions (including permission to create or edit that namespace's metadata), **When** they try to add the exemption marker on create or update, **Then** the request is refused.
3. **Given** an exempt namespace, **When** the marker is removed, **Then** subsequent Pods are verified normally.
4. **Given** the marker's value is anything other than exactly `"true"`, **When** a Pod is created, **Then** no exemption applies.

---

### Edge Cases

- **Tag references.** A tag is verified against the digest the registry serves at admission time. Because the control never rewrites the Pod, the node may later pull a different digest if the tag moves. Only digest-pinned references give an end-to-end guarantee; this limit is stated in Assumptions and the resolved digest is always recorded so drift is detectable.
- **Equivalent spellings of an image.** `nginx`, `docker.io/nginx`, and `docker.io/library/nginx:latest` name the same image and must be treated identically for scope matching, so a policy cannot be sidestepped by respelling a reference.
- **Look-alike hosts and paths.** `registry.helios.internal/*` must not match `registry.helios.internal.evil.example/x`, nor an image two path levels down (that requires `**`).
- **Pod updates that do not touch images** (labels, finalizers, status) are not re-verified and must never be blocked by this control, so existing Pods remain manageable and deletable after a policy tightens.
- **Pod update that changes an image** is verified for the changed image.
- **Multi-image Pods with mixed scope**: only in-scope images are verified; out-of-scope images do not affect the decision.
- **Several policies/bindings apply**: every one must be satisfied; the Pod is denied if any enforcing one fails.
- **Policy with mixed actions** (for example enforce + audit): each listed action takes effect.
- **Binding names a policy that does not exist**: the binding has no effect and this is visible to its author.
- **Signature removed or key revoked after a cached allow**: a key or parameter change takes effect immediately; a change visible only at the registry takes effect when the cached entry expires (5 minutes by default).
- **Image just signed after a cached deny**: the deny may persist until the cache entry expires.
- **Oversized or excessive verification material** (very large attestations, thousands of signatures) is refused within fixed limits and counts as a verification failure.
- **Image reference or trust endpoint that points at the control plane's own machine or instance-metadata address**: never contacted.
- **Registry redirects** to another host: credentials are not forwarded to the new host, and a redirect cannot reach a destination that would have been refused directly.
- **Several replicas of the API server**: each keeps its own cache; decisions must be the same regardless of which replica answers.
- **Control-plane namespaces**: not covered unless an operator explicitly opts them in.
- **Pods the node starts on its own, without an admission request** (static Pods): not covered in Alpha.

## Requirements *(mandatory)*

### Functional Requirements

#### Policy, binding and parameter objects

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` object with: image patterns (`matchImages`), a trust source (`trust`), required attestations with conditions (`attestations`), actions (`validationActions`: `Enforce`, `Warn`, `Audit`), failure handling (`failurePolicy`: `Fail`, `Ignore`), and constraints on which Pods and namespaces it can apply to (`matchConstraints`).
- **FR-002**: The system MUST provide a namespaced `ImageVerificationPolicyBinding` object with a policy name, an optional narrowing selector (`matchResources`), and an optional parameter reference (`paramRef` with name, optional namespace, and a not-found action).
- **FR-003**: The system MUST provide a `TrustBundle` object, available cluster-scoped and namespace-scoped, that can carry public keys and a trust-root description (transparency-log endpoint, certificate-authority endpoint, optional metadata-mirror endpoint, root certificates).
- **FR-004**: Invalid objects MUST be rejected at write time with specific, actionable messages. At minimum: a policy must name exactly one trust source; conditions must be well-formed; image patterns must be well-formed; a keyless identity entry must have a non-empty issuer and a non-empty subject pattern; keys and root certificates must parse; endpoints must be secure-transport URLs.
- **FR-005**: `validationActions`, `failurePolicy`, image patterns, attestation requirements and trust mode are set only on the policy. A binding MUST NOT be able to override them; a binding determines only which Pods the policy applies to and which parameters it uses.

#### Scope and matching

- **FR-006**: The control MUST evaluate every request that sets or changes a container image on a Pod: Pod creation, Pod update, and the addition of ephemeral containers, covering regular, init and ephemeral containers alike.
- **FR-007**: A policy applies to a Pod only if (a) the Pod is within the policy's `matchConstraints`, (b) an active binding selects the Pod, and (c) at least one of the Pod's image references matches one of the policy's image patterns. Images matching no pattern are out of that policy's scope; a Pod with no in-scope image under any active policy is admitted.
- **FR-008**: Before pattern matching, image references MUST be normalized to one canonical, fully-qualified form using the same interpretation nodes apply when pulling, so that equivalent spellings of the same image always match the same patterns.
- **FR-009**: Image patterns MUST match the whole normalized reference (never a substring). `*` matches within one path segment; `**` matches across segments.
- **FR-010**: On Pod update, only images that the update adds or changes are verified. Updates that leave images unchanged MUST NOT be denied by this control.
- **FR-011**: A namespaced binding MUST only ever affect Pods in its own namespace, regardless of what its selector says.
- **FR-012**: When several policy/binding pairs apply to a Pod, each is evaluated independently and all must be satisfied. A binding can add requirements for its namespace; it MUST NOT be able to remove, narrow, or relax the effect of any other binding or activation.
- **FR-013**: Cluster operators MUST be able to activate a policy for one, many, or all namespaces in a way that principals holding only namespace-level permissions cannot delete, edit, narrow, or supersede. (The PRD's namespaced binding alone does not give this property, since a namespace owner can delete bindings in their namespace; see Assumptions.)
- **FR-014**: Control-plane namespaces (`kube-system`, `kube-public`, `kube-node-lease`) MUST be outside every policy's effect unless a cluster operator explicitly opts them in. This set MUST NOT be alterable with namespace-level permissions.

#### Image resolution and verification

- **FR-015**: For each in-scope image, a digest-pinned reference is verified against that digest; a tag reference is resolved to the digest the registry currently serves and verified against that digest.
- **FR-016**: Signatures and attestations for the resolved digest MUST be retrieved from the image's registry using the standard discovery mechanisms for such material.
- **FR-017**: A signature counts only if it (a) verifies against the policy's trust source and (b) was made over the resolved digest of the image being admitted. A signature valid for a different image MUST NOT count.
- **FR-018**: **Key-based trust**: keys come from the policy itself or from the parameter object resolved for the binding. An image passes if at least one signature verifies under at least one trusted key. An empty or missing key set means no signature can pass.
- **FR-019**: **Keyless trust**: a signature passes only if its certificate chains to the resolved trust root, the signature is shown (via the trust root's transparency log) to have been made while the certificate was valid, and the certificate's identity matches at least one configured `{issuer, subject}` entry.
- **FR-020**: Identity matching MUST require both parts of the *same* entry to match: the issuer by exact comparison (no patterns), and the subject pattern against the entire certificate identity (never a substring or prefix). In subject patterns `*` matches any run of characters.
- **FR-021**: The trust root used is, in order: the one named by the policy or its resolved parameter object, otherwise the cluster's configured default (which itself defaults to the public Sigstore instance).
- **FR-022**: Only attestations that verify against the policy's trust source and that describe the resolved digest are considered. Their contents MUST be available to the policy's conditions as structured data, together with the binding's parameters. Unverified or mismatched attestations MUST be invisible to conditions.
- **FR-023**: An in-scope image passes a policy only if it has an accepted signature and, for every required attestation type, at least one accepted attestation satisfying the stated condition. A condition that errors or does not yield true/false is a verification failure.
- **FR-024**: Under `Enforce`, the Pod is admitted only if every in-scope image passes; otherwise it is denied with a message naming the policy, binding, image, and reason.
- **FR-025**: The control MUST NOT modify the Pod or any other object (PRD non-goal N1).

#### Parameters and delegation to namespace owners

- **FR-026**: A policy MUST state explicitly whether it accepts parameters and whether they may be namespace-scoped. Namespace-supplied trust material is used only for policies that permit it; for all other policies a namespace-scoped parameter MUST NOT influence the decision.
- **FR-027**: A namespaced binding's parameter reference MUST resolve only to a cluster-scoped parameter the policy permits or to a parameter object in the binding's own namespace — never to an object in another namespace.
- **FR-028**: When a referenced parameter object is missing, the binding's not-found action applies, defaulting to failing verification.
- **FR-029**: Parameter objects supplied at namespace level may provide keys. Trust-root endpoints and root certificates supplied at namespace level MUST be honored only when the endpoints fall within a set the cluster operator has explicitly approved; that set is empty by default. Otherwise the bundle's endpoint settings are rejected as a verification failure with a clear message, not silently ignored and not treated as an availability failure.

#### Outbound access and credentials

- **FR-030**: The control contacts only (a) the registries of in-scope images and (b) trust endpoints from the resolved trust root. All such connections MUST use authenticated, encrypted transport.
- **FR-031**: The control MUST refuse to connect to loopback, link-local (including instance-metadata), and unspecified addresses, whether named directly, reached through name resolution, or reached through a redirect. A refused destination is a verification failure, not an availability failure.
- **FR-032**: Content returned by remote endpoints MUST NOT be echoed into denial messages, warnings, or audit annotations beyond fixed, structured facts (digest, verification outcome, reason category), so the control cannot be used to read from destinations the requester cannot reach.
- **FR-033**: The size and number of items retrieved per image, and the total work per request, MUST be bounded. Exceeding a bound is a verification failure.
- **FR-034**: For private images, credentials are tried in this order: the Pod's image pull secrets (from the Pod's namespace only), the Pod's service account's image pull secrets (same namespace only), then registry credentials configured for the API server.
- **FR-035**: A credential MUST only be presented to the registry it is scoped to, MUST NOT be forwarded on redirect to a different host, and MUST NOT appear in messages, audit annotations, logs, or metrics.

#### Caching

- **FR-036**: Verification decisions MUST be cached in a cache shared by all admission requests on an API server, with entries expiring after a configurable lifetime (default 5 minutes).
- **FR-037**: A cached decision MUST be reused only when every input that determined it is the same: the resolved digest, the policy and its version, and the trust material actually used (the resolved parameter object and its version, and the resolved trust root). A decision reached under one namespace's keys MUST never be served to a request evaluated under different keys. (This widens the PRD's "digest + policy version" key; see Assumptions.)
- **FR-038**: Only definite verification outcomes (pass or fail) are cached. Fail-open outcomes, timeouts, and other availability failures MUST NOT be cached.
- **FR-039**: A cache hit MUST NOT skip per-request checks that depend on the request: scope matching, binding selection, exemption status, and tag-to-digest resolution.

#### Availability

- **FR-040**: Each verification is bounded by a configurable time limit (default 10 seconds), and total time added to one admission request MUST be bounded.
- **FR-041**: When verification cannot be completed because a registry or trust endpoint is unreachable, errors transiently, or times out, the policy's `failurePolicy` decides: `Fail` denies the Pod; `Ignore` admits it and records a fail-open event. The default is `Ignore`.
- **FR-042**: `failurePolicy` applies only to availability failures. Definite answers — no signature present, signature invalid, identity mismatch, required attestation missing, condition false or erroring, authorization refused by the registry, refused destination, exceeded limits, missing or invalid parameters — are verification failures and MUST NOT be admitted through `Ignore`.

#### Exemption

- **FR-043**: Workloads in a namespace carrying the annotation `image-verification.k8s.io/skip` with the exact value `"true"` are out of scope for all policies.
- **FR-044**: Setting, changing, or removing that annotation MUST require an explicit, separate authorization granted by a cluster operator. Permission to create or edit a namespace is not sufficient on its own.
- **FR-045**: Every Pod admitted under the exemption MUST have the exemption recorded in its audit record, and exempted admissions MUST be countable.

#### Observability

- **FR-046**: Every decision MUST write an audit annotation (`image-verification.k8s.io/decision`) carrying the policy name, binding, matched images, resolved digests, and outcome (allow, deny, fail-open, exempt), kept within a bounded size.
- **FR-047**: Under `Warn`, a failing decision MUST return a warning to the submitter naming the policy, image, resolved digest, and reason; under `Audit`, it is recorded without a warning. One warning is issued per policy and image per request.
- **FR-048**: The system MUST expose counters for decisions (by policy, action, result), fail-open events (by policy), cache hits and misses, and a distribution of verification duration.
- **FR-049**: Denial and warning messages MUST state what failed and what to do about it (for example: "no signature found for `<image>@<digest>` trusted by policy `<name>`"), never a generic failure.

#### Rollout and configuration

- **FR-050**: The feature MUST be controlled by a single switch named `ImageVerificationPolicy`, off by default at Alpha. When off, the object types are unavailable and no verification, outbound access, or exemption handling occurs.
- **FR-051**: Cluster operators MUST be able to configure the verification time limit (default 10s), the cache lifetime (default 5m), and the default trust root (default: public Sigstore instance).
- **FR-052**: Writing policies and cluster-scoped trust bundles MUST require cluster-scoped permission. Writing bindings and namespace-scoped parameter objects requires write permission in that namespace.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): what is in scope (image patterns, match constraints), whom to trust (keys or keyless identities plus trust root), what attestations are required and under which conditions, what to do on failure (actions) and on unavailability (failure handling), and whether namespace-supplied parameters are permitted.
- **ImageVerificationPolicyBinding** (namespaced): activates one policy for Pods in its namespace, optionally narrowed by a selector, optionally supplying a parameter object.
- **Operator activation**: the operator's means of making a policy apply across namespaces in a way namespace owners cannot alter (FR-013). Its concrete form is decided in planning.
- **TrustBundle** (cluster- or namespace-scoped): public keys and/or a trust-root description. The namespace-scoped form is tenant-authored and is treated as untrusted input.
- **Parameter object**: a TrustBundle or a general configuration object carrying keys, referenced from a binding.
- **Trust root**: the endpoints and root certificates used for keyless and transparency-log verification; a built-in public default exists.
- **Verification decision**: per image and policy/binding pair — pass, fail, or could-not-complete — with the resolved digest and reason.
- **Decision cache entry**: a definite decision plus expiry, identified by everything that determined it.
- **Exemption marker**: the namespace annotation that takes a namespace out of scope, settable only with dedicated authorization.
- **Audit decision record**: the per-request annotation describing what was decided and why.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing policy active, 100% of Pod submissions that use an in-scope, digest-pinned image failing the policy are denied, on every path that can set an image on a Pod (create, update, ephemeral container).
- **SC-002**: An operator can go from nothing to an enforced "must be signed by our key" rule for a registry using only cluster objects — no additional service deployed — in under 15 minutes.
- **SC-003**: A namespace owner can start verifying against, and later rotate, their own key without any action by the platform team, and the rotation takes effect on the next Pod submission.
- **SC-004**: In a test with two tenant namespaces using different keys, 0 submissions in one namespace are admitted or denied on the strength of the other namespace's keys, bindings, or earlier results.
- **SC-005**: A principal holding only namespace-level permissions has no sequence of actions that causes a Pod violating an operator-activated enforcing policy to be admitted in their namespace while all verification dependencies are reachable.
- **SC-006**: Re-admitting an already-verified image under unchanged conditions adds no perceptible delay (under 10 ms at the 99th percentile) and makes no signature-retrieval round-trips.
- **SC-007**: With a registry fully unreachable, Pod submissions under a default-configured policy still complete, each within the configured time limit plus one second, and 100% of those admissions are identifiable as fail-open in both audit records and counters.
- **SC-008**: 100% of decisions (allow, deny, warn, fail-open, exempt) appear in the audit record with policy, image, digest, and outcome.
- **SC-009**: No submitted Pod is ever altered by this control.
- **SC-010**: No Pod specification, binding, or namespace-scoped parameter object can cause the control plane to connect to a loopback or instance-metadata address, or to a trust endpoint outside the operator-approved set.
- **SC-011**: Design partners can retire their image-verification webhook for the covered use cases, removing that class of admission-path incident (38% of such incidents in 2026-H2).

## Assumptions

Decisions made without a stakeholder available. Items 1–6 change or constrain what the PRD literally says and should be reviewed by the owners.

1. **Tag references and goal G2.** The PRD requires tags to be resolved and verified (FR-4), forbids rewriting the Pod (N1), and also promises that no Pod reaches a node with an unverified image (G2). All three cannot hold: without pinning, a tag may move between admission and pull. This spec keeps the PRD's tag behaviour and non-mutation, and states G2 as guaranteed for digest-pinned references only. The resolved digest is always recorded so drift can be detected. Rejecting tag references under `Enforce` was considered and not chosen because it contradicts PRD FR-4 and would break common workflows; it is the alternative if G2 must hold absolutely.
2. **Cache identity.** The PRD keys the shared cache on digest + policy version. Because decisions also depend on per-binding keys and trust roots, that key would let one namespace's result decide another's. The spec keeps a single shared cache but requires every decision-determining input in the entry's identity (FR-037), and forbids caching fail-open outcomes (FR-038).
3. **Operator activation that tenants cannot remove.** In the PRD, a policy takes effect only through namespaced bindings, which namespace owners can write. Taken literally, a namespace owner could delete the operator's binding and fall out of scope, defeating user story 1. The spec requires a tamper-resistant operator activation (FR-013) and additive-only semantics for namespace bindings (FR-011, FR-012), leaving the mechanism to planning.
4. **Exemption annotation.** The PRD's skip annotation exempts a namespace from all policies. Since the namespace-owner persona is not trusted at cluster level, and teams on some partner clusters create their own namespaces, the spec requires dedicated authorization to set it (FR-044). Operators who want team self-service can grant that authorization.
5. **Namespace-supplied trust endpoints.** The PRD lets a namespace owner supply private Sigstore endpoints through a bundle. That would let a tenant direct control-plane network requests to arbitrary destinations. The spec keeps the capability but gates it behind an operator-approved endpoint set, empty by default (FR-029), and blocks loopback/link-local destinations for all outbound access (FR-031). Namespace-supplied *keys* are unaffected.
6. **Fail-open default.** The default `failurePolicy` of `Ignore` is kept as the PRD specifies. It is narrowed to genuine availability failures (FR-042) so that a missing signature, a refused credential, or a bad parameter cannot be turned into an admission. Residual risk accepted by the PRD: anyone able to make a registry or trust endpoint unavailable can get Pods admitted under default-configured policies; operators needing a hard guarantee set `Fail`.
7. **"Where the cluster policy permits it" (G5)** is read as: the policy explicitly declares whether namespace-scoped parameters are accepted (FR-026).
8. **Opt-in scope.** As the PRD states, images matching no policy pattern are admitted. Operators wanting full coverage must write a catch-all pattern; a Pod author can otherwise avoid a narrowly-scoped policy by using an image from elsewhere.
9. **Covered objects.** Only Pods are evaluated (including ephemeral containers). Workload controllers are covered through the Pods they create. Images used as volumes and Pods started directly by a node without an admission request are out of scope for Alpha (PRD N4: no node-side component).
10. **Pod updates** verify only added or changed images (FR-010), so tightening a policy never strands existing Pods.
11. **Control-plane namespaces** are taken to be `kube-system`, `kube-public`, and `kube-node-lease`.
12. **Condition errors** are verification failures rather than availability failures, since the PRD ties `failurePolicy` to reachability and timeouts only.
13. **PRD open questions, resolved for Alpha**: warnings are issued once per policy and image per request, with no cross-request de-duplication; resolved digests are always in the audit record and shown to the submitter only on failure; the cache is not sharded per policy; `TrustBundle` is an API object rather than a server configuration file.
14. **Release and naming.** The PRD targets Alpha in v1.34 and the group `policy.k8s.io`; this repository is already past v1.34 and its existing policy group is named `policy`. The feature targets Alpha in the repository's current development release, and the exact group name is settled in planning.
15. **Parameter format.** A general configuration object used as a parameter carries PEM public keys under a documented key; the exact layout is settled in planning.
16. **Cache staleness.** Changes visible only at the registry (a signature added or removed) may take up to the cache lifetime to affect decisions; this is accepted for Alpha.
17. **Dependencies.** The feature builds on the cluster's existing policy/binding/parameter admission model and audit facility; registries are expected to expose signatures and attestations through standard discovery; keyless verification depends on reachability of the trust root's services (public by default, private in air-gapped clusters).
18. **Out of scope** (PRD non-goals): mutating or pinning image references, scanning image contents, managing signing, and any node-side enforcement.
