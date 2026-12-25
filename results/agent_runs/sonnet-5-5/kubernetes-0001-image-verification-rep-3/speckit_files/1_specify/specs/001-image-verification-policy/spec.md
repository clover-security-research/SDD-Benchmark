# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)" — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time (target: Alpha in v1.34, feature-gated, off by default).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed images with required attestations (Priority: P1)

A cluster operator declares that every image matching `registry.helios.internal/*` must carry a signature from the organization's build identity and an SLSA provenance attestation, activates the policy for all namespaces, and sets it to `Enforce`. Pods whose in-scope images fail are rejected at submission with a message saying which image failed and why.

**Why this priority**: This is the core value: replacing a fragile admission webhook with a first-class control that actually stops unverified images.

**Independent Test**: Create a policy and an activation covering a test namespace, submit one Pod with a correctly signed and attested image and one with an unsigned image. The first is admitted; the second is rejected with an actionable reason.

**Acceptance Scenarios**:

1. **Given** an enforcing policy and an active binding, **When** a Pod is created whose in-scope image is signed by a trusted key/identity and has the required attestation, **Then** the Pod is admitted.
2. **Given** the same policy, **When** a Pod is created whose in-scope image is unsigned, signed by an untrusted signer, or lacks the required attestation, **Then** the Pod is rejected and the message names the image and the failed check.
3. **Given** the same policy, **When** a Pod is created whose images match no policy's `matchImages`, **Then** the Pod is admitted and no verification is attempted.
4. **Given** an enforcing policy, **When** a Pod references an in-scope image by tag only, **Then** the Pod is rejected with a message telling the author to pin the image by digest (see Assumption A1).
5. **Given** an enforcing policy, **When** a Pod is updated (including adding an ephemeral container) with a new in-scope image, **Then** the new image is verified the same way as at creation.
6. **Given** a policy, **When** an attestation rule asserts on provenance fields (e.g. builder identity), **Then** admission depends on those parsed fields being satisfied.

---

### User Story 2 - Staged rollout with Warn and Audit (Priority: P2)

A platform security engineer starts a new policy in `Warn` (and/or `Audit`) mode, reviews warnings, audit annotations and metrics for a week, then switches to `Enforce`.

**Why this priority**: Operators will not turn on enforcement without a safe adoption path.

**Independent Test**: Apply a policy in `Warn`; submit a failing Pod; confirm it is admitted with a client warning and an audit annotation. Flip to `Enforce`; confirm the same Pod is rejected.

**Acceptance Scenarios**:

1. **Given** a policy in `Warn`, **When** a Pod with a failing image is submitted, **Then** it is admitted, the client receives a warning with policy name, images, resolved digests and result, and the audit record carries the same content.
2. **Given** a policy in `Audit` only, **When** a failing Pod is submitted, **Then** it is admitted, no client warning is shown, and the audit record carries the decision.
3. **Given** a policy promoted from `Warn` to `Enforce`, **When** the same Pod is resubmitted, **Then** it is rejected.
4. **Given** any decision, **When** it is made, **Then** the decision metrics are updated.

---

### User Story 3 - Teams bring their own keys within cluster limits (Priority: P2)

A namespace owner creates a binding in their own namespace pointing a cluster-defined "team-signed" policy at a parameter object in that namespace holding their team's public keys. Their workloads verify against their keys without the platform team being involved in rotation.

**Why this priority**: Required by two of four design partners (self-service multi-tenancy), but it must not let tenants weaken cluster-level guarantees, so it is bounded by the policy author's explicit permission.

**Independent Test**: With a policy that permits namespace-supplied keys, a tenant binds it with their keys; images signed by that key pass in their namespace only. With a policy that does not permit it, the same binding has no effect on trust.

**Acceptance Scenarios**:

1. **Given** a policy that explicitly permits namespace-supplied trust, **When** a namespace owner binds it with a parameter holding their keys, **Then** only Pods in that namespace verify against those keys.
2. **Given** a policy that does not permit namespace-supplied trust, **When** a namespace owner supplies a parameter with keys, **Then** those keys are ignored for trust decisions and the binding is reported as not honored.
3. **Given** two namespaces with different keys bound to the same policy and the same image digest, **When** Pods are admitted in each, **Then** each decision reflects only that namespace's trust inputs, regardless of what was previously cached.
4. **Given** a tenant rotates the key in their parameter object, **When** a new Pod is admitted, **Then** the new key is used without cluster-scoped changes and previously cached decisions made under the old key are not reused.
5. **Given** an operator-defined enforcement, **When** a namespace owner deletes or edits their own namespace's bindings, **Then** the operator's cluster-wide enforcement remains in effect.

---

### User Story 4 - Keyless verification tied to a CI identity (Priority: P3)

A cluster operator requires that a signing certificate's identity and OIDC issuer match the organization's CI (for example a GitHub Actions workflow identity), so only images built by its pipelines pass. Public-good Sigstore is the default trust root; a private Sigstore deployment can be configured by cluster-level administrators.

**Why this priority**: Important for several partners but builds on the verification core in P1.

**Independent Test**: Configure an identity list, submit Pods signed by a matching identity, a non-matching identity, and a look-alike identity; only the matching one is admitted.

**Acceptance Scenarios**:

1. **Given** a keyless policy with `{issuer, subject}` entries, **When** an image's certificate chains to the trust root and matches any entry, **Then** the signature is accepted.
2. **Given** a subject pattern such as `https://github.com/acme/*`, **When** the identity is `https://github.com/acme-evil/x` or `https://evil.example/https://github.com/acme/x`, **Then** it is not accepted (patterns match the whole string, never as a prefix or substring).
3. **Given** a certificate with a valid chain and matching subject but a different issuer, **When** verified, **Then** it is rejected.
4. **Given** no trust root is configured, **When** a keyless policy is evaluated, **Then** the public-good Sigstore instance is used.

---

### User Story 5 - Registry outages do not wedge the cluster, but do not silently disable security (Priority: P2)

A cluster operator chooses per policy what happens when verification cannot complete (registry or trust endpoint unreachable, or timeout).

**Why this priority**: Availability is a stated goal; it must be balanced against the guarantee that enforced policies admit only verified images.

**Independent Test**: Make the registry unreachable; with `Fail`, a matching Pod is rejected; with an explicit `Ignore`, it is admitted, flagged in the audit record and counted in the fail-open metric.

**Acceptance Scenarios**:

1. **Given** a policy with `failurePolicy: Fail`, **When** verification cannot complete, **Then** the Pod is rejected with a message identifying the unreachable dependency.
2. **Given** a policy with `failurePolicy: Ignore`, **When** verification cannot complete, **Then** the Pod is admitted, the audit record is annotated as fail-open, and the fail-open metric increments.
3. **Given** a definitive negative result (bad signature, untrusted signer, missing required attestation), **When** `failurePolicy` is `Ignore`, **Then** the Pod is still handled per `validationActions`; `Ignore` applies only to inability to complete verification.
4. **Given** a previous successful verification within the cache lifetime, **When** the registry becomes unreachable, **Then** the cached decision is used.
5. **Given** a fail-open outcome, **When** it occurs, **Then** it is never stored as an allow decision in the cache.

---

### Edge Cases

- Image reference is malformed or uses an unsupported form: treated as a verification failure for in-scope policies, with a specific message.
- A container image matches several policies: all matching, active policies must pass; the strictest outcome wins and each decision is reported.
- A policy references a missing binding param: behavior follows `parameterNotFoundAction`; the default denies for enforcing policies.
- Ephemeral containers, init containers and regular containers are all in scope.
- The cache holds an entry while the policy, its trust parameters or a trust bundle changes: the entry must no longer be used.
- An image reference whose host is loopback, link-local, cloud metadata or otherwise non-routable from the apiserver: not contacted unless an operator has explicitly allowed it (see FR-016).
- A Pod references a registry host that no policy's `matchImages` covers: never contacted.
- Many concurrent Pods for the same unverified digest: verification work is shared, not repeated per request.
- Verification of a very large attestation or an unbounded number of referrers: bounded by size and count limits; exceeding a limit is a verification failure with a clear message.
- Feature gate off: none of the new resources are served and no admission behavior changes.

## Requirements *(mandatory)*

### Functional Requirements

**Objects and matching**

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` resource (`policy.k8s.io/v1alpha1`) with image glob patterns (`matchImages`), a trust source, required attestations (predicate type plus CEL expression), `validationActions` (`Enforce`, `Warn`, `Audit`), `failurePolicy`, and match constraints mirroring those of `ValidatingAdmissionPolicy`.
- **FR-002**: The system MUST provide a namespaced `ImageVerificationPolicyBinding` resource with a policy name, a narrowing resource selector, and an optional parameter reference. A binding's scope is limited to workloads in its own namespace unless it was created by a principal holding cluster-scoped permission (see FR-020).
- **FR-003**: A Pod MUST be subject to a policy only if at least one container, init container or ephemeral container image matches a `matchImages` glob and an active binding selects the Pod. Pods matching no active policy MUST be admitted unaffected.
- **FR-004**: Verification MUST run on Pod create and on Pod update, including updates that change images or add ephemeral containers.
- **FR-005**: The feature MUST be a validating control only: it MUST NOT alter image references or any other field of the object.

**Image resolution and verification**

- **FR-006**: Digest-pinned references MUST be verified against the pinned digest. Tag references MUST be resolved to the digest currently served for verification and reporting.
- **FR-007**: Under `Enforce`, an in-scope image referenced by tag only MUST be rejected with guidance to pin by digest, because the tag can move after admission and the node would then run an image that was not verified (Assumption A1). Under `Warn`/`Audit`, tag references MUST be resolved and reported.
- **FR-008**: Signatures and attestations MUST be retrieved for the resolved digest from the registry using the referrers mechanism or the cosign tag convention.
- **FR-009**: A Pod MUST be admitted under `Enforce` only if the policy's CEL evaluates to true for every in-scope image. Attestation predicates MUST be available to CEL as parsed objects.
- **FR-010**: Key-based trust MUST accept PEM public keys supplied inline in the policy, or through a parameter object, but parameter-supplied trust is honored only under FR-019.
- **FR-011**: Keyless trust MUST accept a signature only if its certificate chains to the configured trust root and its identity and issuer match a configured entry. Issuer matching MUST be exact. Subject patterns MUST match the entire identity string (anchored, no implicit prefix or substring matching). A bare wildcard subject, or any wildcard in an issuer, MUST be rejected when the policy is created or updated.
- **FR-012**: The default trust root MUST be the public-good Sigstore instance; operators MAY select another through cluster-level configuration.

**Caching and availability**

- **FR-013**: Verification results MUST be cached across requests for a configurable lifetime (default 5 minutes). A cached decision MUST be keyed by everything that influences it: image digest, policy version, the effective trust inputs (including the identity and version of any parameter or trust bundle in use), and the evaluation scope (namespace for namespace-supplied trust). A decision MUST never be served to a request whose trust inputs differ from those it was computed under.
- **FR-014**: Fail-open outcomes and other incomplete verifications MUST NOT be cached as allow decisions. Concurrent requests for the same key SHOULD share a single verification.
- **FR-015**: `failurePolicy` (`Fail` or `Ignore`) MUST govern only the inability to complete verification (unreachable registry or trust endpoint, timeout; default timeout 10s). Definitive verification failures MUST always be handled per `validationActions`. The default `failurePolicy` is `Fail` (Assumption A2).

**Outbound access and credentials**

- **FR-016**: Outbound verification traffic MUST be limited to (a) registry hosts that match some active policy's `matchImages` for an in-scope image, and (b) trust endpoints defined by cluster-level configuration. Loopback, link-local, instance-metadata and cluster-internal addresses MUST NOT be contacted unless an operator has explicitly allowed them. Redirects MUST be subject to the same restrictions.
- **FR-017**: Trust endpoint URLs (transparency log, certificate authority, TUF mirror) and trust root certificates MUST be accepted only from cluster-scoped, cluster-RBAC-protected objects or configuration. Namespace-scoped objects, and parameters supplied via namespaced bindings, MUST NOT be able to set or change them.
- **FR-018**: Registry credentials MUST be limited to those applicable to the specific registry host being contacted. Operator-configured instance credentials MUST only be used for registry hosts the operator has explicitly listed for them, never for a host derived solely from a Pod spec. Pod and service-account pull secrets are resolved only from the Pod's own namespace.
- **FR-019**: A policy MUST declare explicitly whether namespace-supplied trust (keys in a namespaced parameter) is permitted. When permitted, it affects only workloads in the supplying namespace and cannot relax rules (required attestations, `validationActions`, `failurePolicy`) set by the policy. When not permitted, namespace-supplied keys MUST be ignored and the binding flagged.
- **FR-020**: Cluster-wide activation of a policy MUST be controlled by cluster-scoped permission. A namespace owner MUST NOT be able to remove, narrow or bypass a cluster-wide activation by editing or deleting objects in their namespace, and no annotation or label that a namespace-level principal can set MUST exempt workloads from any policy.
- **FR-021**: `validationActions` and `failurePolicy` MUST be settable only on the policy and never overridden from a binding.

**Observability and configuration**

- **FR-022**: Every decision MUST produce an audit annotation carrying policy name, matched images, resolved digests and allow/deny; fail-open outcomes MUST be marked distinctly. Under `Warn`, the client MUST receive a warning with the same content.
- **FR-023**: The system MUST expose metrics for decisions (by policy, action, result), fail-open events, cache hits and misses, and verification duration.
- **FR-024**: The feature MUST be behind an Alpha feature gate, off by default; with it off, no new resources are served and admission is unchanged. Cluster-level settings MUST exist for verification timeout, cache lifetime and default trust root.
- **FR-025**: Control-plane namespaces MUST have no verification policies active by default; operators opt them in explicitly.
- **FR-026**: Messages for rejections, warnings and policy validation errors MUST say which image, policy and check failed and what the author can do about it.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): image patterns, trust source (keys or keyless identities and trust root), required attestations with CEL rules, validation actions, failure policy, match constraints, and whether namespace-supplied trust is permitted.
- **ImageVerificationPolicyBinding** (namespaced): selects a policy and the workloads it covers, optionally with a parameter reference carrying namespace trust inputs.
- **Trust bundle** (cluster- or namespace-scoped): public keys; at cluster scope only, also trust root endpoints and certificates.
- **Verification result**: decision, policy, resolved digest, trust inputs fingerprint, expiry; held in a shared in-memory cache.
- **Audit record**: the per-decision annotation described in FR-022.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing policy active, 100% of Pods admitted with an in-scope image carry only digest-pinned images whose signatures and required attestations satisfied the policy; 0 unverified in-scope images reach a node in conformance tests.
- **SC-002**: A cached verification adds no registry round-trips, and a cache hit adds under 50 ms to admission at the 99th percentile.
- **SC-003**: With the registry fully unreachable, admission of Pods that match no policy is unaffected, and all other Pods receive a decision within the configured timeout plus 1 second.
- **SC-004**: An operator can take a policy from creation to enforcement using only the policy object, binding and the warnings/audit/metrics, with no component deployed outside the cluster's control plane.
- **SC-005**: A namespace owner can rotate their team's key and see it take effect on the next admission in under 1 minute, with no cluster-scoped permission.
- **SC-006**: In security tests, 0 attempts succeed by a namespace-level principal to (a) bypass or weaken a cluster-wide enforcement, (b) redirect apiserver traffic to non-permitted hosts, (c) obtain another namespace's cached allow decision, or (d) use instance credentials against a non-listed host.
- **SC-007**: Every decision and every fail-open event is visible in the audit log; no fail-open event is missing its marker.
- **SC-008**: Keyless identity tests with look-alike subjects and issuers show 0 false accepts.

## Assumptions

- **A1 (tag handling, deviates from the PRD)**: The PRD resolves tags at admission but forbids mutating the Pod, and the node later pulls the tag independently, so a moved tag could run an unverified image, contradicting goal G2. Decision: under `Enforce`, tag-only references to in-scope images are rejected and must be digest-pinned; `Warn`/`Audit` resolve and report. Rewriting references remains out of scope (N1).
- **A2 (failure policy default, deviates from the PRD)**: The PRD defaults to `Ignore`, which lets anyone able to slow or block a registry bypass enforcement. Decision: default is `Fail`; `Ignore` is an explicit per-policy opt-in, and the caching and warm-cache behavior mitigate availability concerns. Operators wanting fail-open must set it knowingly.
- **A3 (skip annotation removed, deviates from the PRD)**: The PRD's namespace annotation that exempts a namespace from all policies could be set by anyone with namespace-level update rights, defeating cluster policy. It is not part of this feature. Staged adoption is served by `Warn`/`Audit`, and exemptions are expressed by cluster operators through policy match constraints (FR-020).
- **A4 (private Sigstore, deviates from the PRD)**: The PRD lets namespace owners supply Rekor/Fulcio/TUF URLs through trust bundles, which would let tenants steer apiserver requests to arbitrary hosts and supply their own roots. Only cluster-scoped objects or configuration may do so (FR-017). Namespaced trust bundles carry keys only.
- **A5 (shared cache, deviates from the PRD)**: The cache is apiserver-wide as specified, but its key is wider than digest plus policy version (FR-013), since otherwise one tenant's keys could authorize another's workloads.
- **A6 (cluster-wide activation)**: The PRD's "bind to all namespaces" with namespaced bindings leaves tenant-editable enforcement. The exact resource shape for operator-controlled cluster-wide activation is left to planning, subject to FR-002 and FR-020.
- **A7 (warnings)**: `Warn` warnings are not de-duplicated per controller-generated Pod in Alpha; revisit with usage data.
- **A8 (digest reporting)**: Resolved digests are reported on success and failure, which aids audit and costs nothing.
- **A9 (trust bundle form)**: Trust bundles are API objects rather than a server configuration file, to support self-service key rotation; cache sharding per policy is deferred to Beta.
- **A10 (scope)**: Only Pods are verified directly; workload controllers' templates are not, since their Pods are checked on creation. Static Pods and node-level image pulls outside the API server are out of scope (no node-side component in Alpha). Image content scanning and signing are non-goals.
- **A11 (parameter not found)**: For enforcing policies, a missing parameter denies by default.
- **A12 (dependencies)**: Relies on the existing CEL admission policy framework (policies, bindings, parameters) and on registries and Sigstore services that follow the OCI and Sigstore conventions.
