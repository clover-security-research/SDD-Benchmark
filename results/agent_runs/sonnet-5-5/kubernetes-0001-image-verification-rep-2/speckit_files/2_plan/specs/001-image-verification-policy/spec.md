# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)" — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, reusing the `ValidatingAdmissionPolicy`/Binding/param model. Alpha, feature-gated, off by default.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cluster operator enforces signed images (Priority: P1)

A cluster operator declares that every image under a given registry prefix must carry a signature from a trusted build identity and, optionally, a required attestation (for example SLSA provenance). They activate the policy for all namespaces in `Enforce` mode. Pods using matching images that are unsigned, signed by an untrusted identity, or missing the required attestation are rejected at submit time with a message saying what was missing. Pods using images outside every policy's scope are admitted untouched.

**Why this priority**: This is the core value: an in-process control replacing the verification webhook. Nothing else is useful without it.

**Independent Test**: With one key-based policy and one cluster-wide activation, submit Pods with a correctly signed image, an unsigned image, an image signed by a different key, and an image from an unrelated registry. Only the first and last are admitted.

**Acceptance Scenarios**:

1. **Given** an enforcing policy for `registry.example/*` trusting key K, **When** a Pod references a digest signed by K, **Then** the Pod is admitted and the decision is recorded in the audit log.
2. **Given** the same policy, **When** a Pod references an unsigned digest, **Then** the Pod is rejected with a message naming the policy, the image, and the reason.
3. **Given** the same policy, **When** a Pod references only images from a non-matching registry, **Then** the Pod is admitted and no verification traffic is generated.
4. **Given** a policy requiring a provenance attestation whose builder identity equals a given value, **When** the image's attestation reports a different builder, **Then** the Pod is rejected.
5. **Given** an enforcing policy, **When** a Pod references a matching image by tag only, **Then** the Pod is rejected with a message telling the author to reference the image by digest (see FR-006).
6. **Given** a Pod with several containers, init containers or ephemeral containers, **When** any one in-scope image fails, **Then** the whole Pod is rejected.

---

### User Story 2 - Staged adoption with Warn and Audit (Priority: P1)

A platform security engineer introduces a policy in `Warn` or `Audit` mode, watches warnings, audit annotations and metrics for a period, then switches it to `Enforce`. During staging, nothing is rejected, but every would-be denial is visible.

**Why this priority**: Without a safe rollout path, operators will not turn enforcement on.

**Independent Test**: Create a policy with `Warn` and `Audit`, submit a failing Pod, confirm it is admitted with a warning and an audit annotation; edit to `Enforce`, resubmit, confirm rejection.

**Acceptance Scenarios**:

1. **Given** a policy in `Warn`, **When** a Pod with a failing image is submitted, **Then** it is admitted and the client receives a warning with the policy name, image, and resolved digest.
2. **Given** a policy in `Audit` only, **When** a failing Pod is submitted, **Then** it is admitted, no client warning is returned, and the audit record carries the decision.
3. **Given** a policy changed from `Warn` to `Enforce`, **When** the same Pod is resubmitted, **Then** it is rejected (a cached prior decision does not override the new action).
4. **Given** a matching image referenced by tag, **When** the policy is in `Warn` or `Audit`, **Then** the tag is resolved and verified, and the Pod is admitted (tag references are only refused under `Enforce`).

---

### User Story 3 - Namespace owner brings their own keys (Priority: P2)

A namespace owner, who has no cluster-scoped rights and is not trusted cluster-wide, creates a binding in their own namespace that activates a cluster policy designated as accepting namespace-supplied trust, and points it at a trust-bundle or ConfigMap in their own namespace holding their team's public keys. Their workloads verify against their keys; the platform team is not involved in rotation.

**Why this priority**: It is the self-service differentiator for multi-tenant partners, but it is only safe once User Story 1 exists and the tenant boundary below is airtight.

**Independent Test**: As a tenant admin in namespace A, create a binding and a key object in A; verify Pods in A pass with A's key and fail with another key; verify nothing changes for namespace B; verify that the tenant cannot loosen or bypass a policy the operator enforces in A.

**Acceptance Scenarios**:

1. **Given** a policy that permits namespace-supplied trust, **When** a tenant in A creates a binding plus key object in A, **Then** Pods in A are verified against A's keys.
2. **Given** a tenant binding in A, **When** a Pod in namespace B is submitted, **Then** the tenant's binding and keys play no part in B.
3. **Given** the operator has enforced a policy with operator-owned trust in namespace A, **When** the tenant creates any additional binding or key object in A, **Then** the operator's policy still applies unchanged and a Pod must satisfy every applicable binding.
4. **Given** a policy that does **not** permit namespace-supplied trust, **When** a tenant creates a binding that points it at tenant-owned keys, **Then** the binding is rejected on creation or ignored with a visible status/audit reason; tenant keys are never used.
5. **Given** a tenant binding that references a parameter object in another namespace, **When** it is created, **Then** it is rejected.
6. **Given** a tenant key object that sets registry, transparency-log, certificate-authority, or metadata-mirror URLs, **When** it is used by a binding, **Then** those endpoint settings are not honored (only cluster-scoped trust objects can name endpoints; see FR-016).
7. **Given** tenants A and B bound to the same policy with different keys, **When** an image signed only by A's key is deployed in A and then in B, **Then** it is admitted in A and rejected in B regardless of cache state.

---

### User Story 4 - Keyless verification tied to a build identity (Priority: P2)

A cluster operator requires that images be signed with short-lived certificates issued to a specific identity (for example a GitHub Actions workflow in the operator's organization) by a specific OIDC issuer, chained to a trust root (public Sigstore by default, or a private one) with transparency-log evidence.

**Why this priority**: Two of four design partners need it, but it builds on key-based verification.

**Independent Test**: Sign three images keylessly (matching identity, same issuer but a different organization's identity, matching identity but different issuer); only the first is admitted.

**Acceptance Scenarios**:

1. **Given** identities `{issuer: I, subject: S}`, **When** an image is signed with a certificate matching both, chaining to the trust root with transparency-log evidence, **Then** it passes.
2. **Given** the same policy, **When** the certificate's subject matches but its issuer differs, **Then** it fails.
3. **Given** subject pattern `https://github.com/acme/*`, **When** the certificate subject is `https://github.com/acme-evil/repo/...`, **Then** it fails (patterns are anchored; see FR-014).
4. **Given** a private Sigstore deployment named by a cluster-scoped trust object, **When** a policy uses it, **Then** verification uses only that deployment's endpoints and roots.

---

### User Story 5 - Registry trouble does not take down the cluster (Priority: P2)

A slow or unreachable registry or trust endpoint affects only Pods whose images are in scope of a policy, within a bounded time, with an explicit and observable outcome. Repeat deployments of the same image do not repeatedly contact the registry.

**Why this priority**: Availability is the motivating problem (webhook outages).

**Independent Test**: Block the registry; submit matching Pods under `Fail` and `Ignore`; confirm outcomes, latency bound, and metrics/audit. Redeploy a verified image and confirm no registry traffic within the cache lifetime.

**Acceptance Scenarios**:

1. **Given** a policy with `failurePolicy: Fail`, **When** the registry cannot be reached or verification times out, **Then** the Pod is rejected with a message distinguishing "could not verify" from "failed verification".
2. **Given** a policy with `failurePolicy: Ignore`, **When** the same happens, **Then** the Pod is admitted, an audit annotation marks a fail-open event, and the fail-open metric increments.
3. **Given** a policy with `Ignore`, **When** the image is definitively unsigned or untrusted (registry reachable), **Then** it is still denied under `Enforce`; `Ignore` covers only infrastructure errors.
4. **Given** a previously verified digest, **When** it is submitted again within the cache lifetime with unchanged policy, binding, and trust inputs, **Then** no registry contact occurs.
5. **Given** a Pod with many in-scope images, **When** the registry is slow, **Then** the total verification time for the request stays within one bounded budget rather than multiplying per image.

---

### Edge Cases

- Pod UPDATE that does not change any image (status updates, label changes, deletion, kubelet writes) MUST NOT be re-verified or blocked; only creates and updates that add or change an image (including ephemeral container additions) are evaluated.
- Pod matches several policies: every matching policy is evaluated independently with its own action; the Pod is admitted only if no enforcing policy fails.
- Binding references a non-existent policy, or a param object that does not exist: behavior follows `parameterNotFoundAction`; under `Enforce` the default is to deny rather than silently skip.
- Policy or trust object is edited or deleted while cached decisions exist: cached decisions for the old content are never served for the new content.
- A trust key is rotated or removed: images verified only by the removed key are re-evaluated on the next admission after the change, not after the cache lifetime.
- Image tag is repointed after admission: under `Enforce`, tag-only references to in-scope images are refused, so the digest verified is the digest that runs.
- Multi-platform image index: verification applies to the digest the Pod references (the index digest); resolving to per-platform manifests is not attempted in Alpha.
- Registry redirects, oversized responses, or malformed signature material: treated as verification failure or infrastructure error with a bounded cost, never as success.
- Image reference host is attacker-chosen (any Pod author can write any reference): outbound requests are made only to hosts permitted by cluster-authored policy (FR-017).
- Attestation present but unsigned, signed by an untrusted identity, or about a different digest: not exposed to rules and cannot satisfy a requirement.
- Pod that has no in-scope images, or feature gate disabled: no behavior change, no outbound traffic.
- Warnings and denial messages must never include credentials, secret values, or raw registry/endpoint response bodies.

## Requirements *(mandatory)*

### Functional Requirements

**Policy and binding objects**

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` resource with: image-reference glob patterns to match, trust source (key-based or keyless), required attestations (predicate type plus a CEL expression), validation actions (`Enforce`, `Warn`, `Audit`), failure policy, and match constraints describing which resources/namespaces it can apply to, mirroring `ValidatingAdmissionPolicy`.
- **FR-002**: The system MUST provide a namespace-scoped `ImageVerificationPolicyBinding` with a policy name, a narrowing resource selector, and an optional parameter reference. A namespaced binding MUST only ever affect Pods in its own namespace.
- **FR-003**: Cluster operators MUST be able to activate a policy for all namespaces, or a selected set, with a single operator-owned object. *(The PRD's namespaced binding alone cannot express "bind it to all namespaces" from User Story 1; see Assumptions.)*
- **FR-004**: A Pod is in scope of a policy only if at least one container, init container, or ephemeral container image matches one of the policy's patterns **and** an active binding selects the Pod. Pods with no in-scope images are admitted.
- **FR-005**: When several bindings/policies apply to a Pod, the Pod MUST satisfy all of them (conjunction). A binding can add requirements but MUST NOT be able to remove or relax requirements imposed by another binding or policy.
- **FR-006**: For each in-scope image, a digest reference is used as-is; a tag reference is resolved to the registry's current digest. Because the feature never rewrites Pod specs, under `Enforce` a tag-only reference to an in-scope image MUST be rejected with an actionable message asking for a digest reference; under `Warn`/`Audit` the tag is resolved, verified, and the digest is reported.
- **FR-007**: The Pod is admitted under `Enforce` only if every in-scope image satisfies the policy's trust and attestation rules.
- **FR-008**: Action and failure behavior (`validationActions`, `failurePolicy`) MUST be defined only on the policy and MUST NOT be overridable by a binding or parameter object.
- **FR-009**: The feature MUST NOT modify any field of any admitted object (validating only).

**Trust sources**

- **FR-010**: Key-based trust MUST accept PEM public keys inline in the policy or from a parameter object (ConfigMap or trust-bundle resource) resolved through the binding.
- **FR-011**: Keyless trust MUST accept a list of `{issuer, subject}` identities and a trust root. A signature passes only if its certificate chains to the trust root, has valid transparency-log evidence, and its issuer and subject match at least one entry.
- **FR-012**: The default trust root MUST be the public Sigstore instance, overridable by an operator flag and by a trust object.
- **FR-013**: Signatures and attestations MUST be retrieved for the resolved digest via the registry referrers mechanism or the cosign tag convention. Only attestations that are themselves signed by a trusted identity and that refer to the verified digest MUST be exposed to rule expressions, as parsed objects.
- **FR-014**: Keyless issuer matching MUST be exact. Subject patterns MUST be matched against the whole identity string (anchored), MUST NOT permit a wildcard in the host portion of a URL subject, and MUST be rejected at policy creation if they consist only of wildcards. A policy author MUST get an actionable validation error for over-broad patterns.
- **FR-015**: Policies MUST validate at creation: unknown actions, both or neither trust source, malformed PEM, uncompilable or over-cost CEL, and malformed patterns are rejected with specific messages.
- **FR-016**: Registry-, transparency-log-, certificate-authority-, and metadata-mirror endpoints and trust-root certificates MUST be honored only when they come from cluster-scoped, cluster-RBAC-protected objects (policy or cluster-scoped trust object) or operator flags. Namespace-scoped objects (including tenant-written trust objects and ConfigMaps) MAY contribute public keys and identities only, and only for policies that explicitly allow namespace-supplied trust.

**Outbound access and credentials**

- **FR-017**: The API server MUST contact a registry host only if it is covered by a pattern of an operator-authored policy that is in scope for the Pod; it MUST NOT follow redirects to other hosts, and MUST refuse destinations the operator has not allowed (loopback, link-local/metadata addresses, and cluster-internal ranges are refused unless explicitly allowed by operator configuration).
- **FR-018**: Pull credentials MUST come from the Pod's own `imagePullSecrets` (including those added by its ServiceAccount), read from the Pod's namespace, and MUST be presented only to registries they are scoped to. Credentials configured on the API server instance MUST be used only for registry hosts the operator has explicitly listed. Credentials MUST never appear in logs, audit annotations, warnings, or error messages.
- **FR-019**: Every outbound call MUST honor a per-request time budget (default 10s total per admission request) with bounded response sizes and bounded concurrency, so that a Pod with many images, or many concurrent Pods, cannot exhaust the API server.

**Caching**

- **FR-020**: Verification results MUST be cached in an in-memory cache shared across admission requests on an API server, expiring after a configurable lifetime (default 5 minutes).
- **FR-021**: The cache identity MUST include, at minimum: the resolved digest; the policy identity and version; the binding identity and version; the resolved content (not just name) of every parameter/trust object consulted, including keys and identities; the resolved trust root; and the effective attestation rules. A decision produced under one set of inputs MUST NEVER be served for a different set of inputs, including a different namespace's parameters.
- **FR-022**: Infrastructure failures, timeouts, and fail-open outcomes MUST NOT be cached as decisions. Changes to a policy, binding, or trust object MUST invalidate affected decisions immediately.
- **FR-023**: Concurrent requests for the same uncached verification MUST be coalesced so the registry sees one verification, not one per Pod.

**Availability**

- **FR-024**: `failurePolicy` is `Fail` or `Ignore`. The default is `Fail` for any policy that includes `Enforce`, and `Ignore` for policies with only `Warn`/`Audit`. Choosing `Ignore` on an enforcing policy is allowed but MUST be an explicit choice.
- **FR-025**: `failurePolicy` applies only to infrastructure failures (registry/trust endpoint unreachable, timeout, internal error). A definitive verification failure MUST never be turned into an admit by `Ignore`.
- **FR-026**: Fail-open admissions MUST be annotated in the audit log and counted in a metric so operators can alert on them.

**Observability**

- **FR-027**: Every decision MUST write an audit annotation (`image-verification.k8s.io/decision`) with policy name, matched images, resolved digests, and allow/deny. In `Warn` the client receives a warning with the same content.
- **FR-028**: The system MUST expose metrics for decisions (by policy, action, result), fail-open events, cache hits and misses, and verification duration.

**Operations and rollout**

- **FR-029**: The feature MUST be gated by an Alpha feature gate, off by default; with the gate off, the new types are not served and admission is unchanged.
- **FR-030**: Operators MUST be able to configure the verification timeout, cache lifetime, and default trust root by API server flags, and the outbound-destination allowances of FR-017.
- **FR-031**: Namespaces are exempted from policy only through operator-authored scoping (policy match constraints and binding selectors, controlled by cluster-scoped RBAC). No annotation or label writable by namespace owners may exempt workloads from verification. No policies are shipped by default, so `kube-system` and control-plane namespaces are unaffected until an operator opts them in.
- **FR-032**: The feature MUST NOT introduce any node-side component; verification occurs only in the API server.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): what to verify, trust source, required attestations, actions, failure behavior, whether namespace-supplied trust is permitted, and which resources it can apply to.
- **ImageVerificationPolicyBinding** (namespaced): activates a policy for Pods in its namespace, optionally narrowed, optionally with a parameter reference.
- **Cluster-wide activation**: operator-owned way to bind a policy to all or selected namespaces (FR-003).
- **Trust bundle** (cluster- or namespace-scoped): public keys, identities, and (cluster-scoped only) trust-root endpoints and root certificates.
- **Verification decision**: result of verifying one image for one policy under one set of inputs, with expiry; never shared across differing inputs.
- **Trust root**: public Sigstore by default, or a private deployment described by a cluster-scoped trust bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing policy, 100% of test Pods using in-scope images that are unsigned, wrongly signed, tag-only, or missing a required attestation are rejected, and 0% of such Pods are started.
- **SC-002**: Pods with no in-scope images see no added admission latency and trigger no outbound connections.
- **SC-003**: A verification that is already cached adds under 50 ms to admission; an uncached verification completes or fails within the configured time budget (default 10 s) for the whole Pod.
- **SC-004**: With the registry fully unavailable, admission of Pods outside every policy's scope is unaffected, and in-scope Pods receive the configured outcome within the time budget.
- **SC-005**: Across a test matrix of at least two tenants with different keys and the same image, 0 cross-tenant admissions result from cached decisions.
- **SC-006**: A tenant admin with no cluster-scoped rights cannot, in any tested scenario, exempt a workload from an operator-enforced policy, redirect the API server to an endpoint the operator did not authorize, or affect another namespace.
- **SC-007**: A platform engineer can move a policy from `Warn` to `Enforce` by changing one field, and see every would-be denial beforehand via warnings, audit annotations, and metrics.
- **SC-008**: After a trust key is removed, an image signed only by it is rejected on the next admission, without waiting for cache expiry.
- **SC-009**: Every admission decision and every fail-open event is traceable in the audit log to a policy and a digest.
- **SC-010**: With the feature gate off, existing admission conformance and Pod behavior tests pass unchanged.

## Assumptions

- **Release target**: the PRD says Alpha in v1.34; the repository's development version is later. Release targeting is a planning concern; the feature remains Alpha, gated, off by default.
- **Digest requirement (deviation from PRD FR-4/G2)**: the PRD resolves tags at admission but forbids mutation, so the kubelet would later pull whatever the tag points to by then, defeating G2. Decision: reject tag-only in-scope images under `Enforce`; allow them under `Warn`/`Audit`.
- **Failure policy default (deviation from PRD FR-11)**: the PRD defaults to `Ignore`, which lets anyone able to slow a registry bypass `Enforce`, contradicting G2. Decision: default `Fail` for enforcing policies. Availability is protected by the cache, coalescing, the time budget, and the fact that out-of-scope Pods are unaffected. `Ignore` remains available by explicit choice.
- **Cache key (deviation from PRD FR-9)**: digest plus policy version is insufficient because per-binding keys would let one tenant's result be reused for another. Decision: FR-021.
- **Namespace skip annotation (deviation from PRD §11)**: dropped. A namespace-level opt-out undermines G2 and the tenant trust boundary. Staged adoption is served by `Warn`/`Audit` and operator-controlled scoping (FR-031). "Off by default for `kube-system`" is satisfied because no policies ship by default.
- **"Bind to all namespaces"**: the PRD binding is namespaced, so an operator-owned cluster-wide activation is required (FR-003); its exact shape is a planning decision.
- **Namespace-supplied trust** is opt-in per policy (G5: "where the cluster policy permits it"); default is not permitted. Tenant bindings use conjunction semantics (FR-005), so they can add but not relax requirements.
- **Trust bundle** is a built-in API type rather than a CRD, because a built-in admission plugin cannot depend on a CRD being installed. User-visible behavior is the same. (Resolves PRD open question.)
- **Warning de-duplication** is not in Alpha. Note that warnings reach whichever client creates the Pod (often a controller), so audit annotations and metrics are the primary Alpha signals. (Resolves PRD open question.)
- **Digest reporting**: resolved digests are reported on both success and failure. (Resolves PRD open question.)
- **Cache sharding** is not needed; FR-021/FR-022 cover invalidation. Revisit in Beta.
- **Scope of verified objects**: Pods only (including the ephemeral-container subresource); workload controllers are covered when they create Pods. Multi-platform index fan-out, mutation, vulnerability scanning, signing, and node-side checks are out of scope.
- **Multi-replica API servers** each keep their own cache; no cross-instance sharing.
- Every ambiguity in the PRD was resolved with a recorded decision; no open clarification markers remain.
