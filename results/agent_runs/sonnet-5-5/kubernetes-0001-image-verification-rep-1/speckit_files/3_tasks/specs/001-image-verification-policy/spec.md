# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without a third-party webhook."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed images cluster-wide (Priority: P1)

A cluster operator declares that every image under a given registry prefix must carry a signature from a trusted key (or keyless identity) and, optionally, required attestations such as SLSA provenance. They activate the policy for all namespaces in `Enforce` mode. Pods using unsigned, wrongly signed, or attestation-lacking images are rejected at create/update time; Pods whose images match no policy are admitted unchanged.

**Why this priority**: This is the core value. Without it nothing else matters, and it is a viable MVP on its own with inline keys.

**Independent Test**: Create a policy with one trusted key matching `registry.example/*`, bind it to all namespaces in `Enforce`, then submit Pods with a correctly signed image, an unsigned image, and an image outside the prefix.

**Acceptance Scenarios**:

1. **Given** an enforcing policy and binding, **When** a Pod references an image signed by a trusted key, **Then** the Pod is admitted and the decision is recorded in the audit annotation.
2. **Given** the same policy, **When** a Pod references an unsigned image, **Then** the Pod is rejected with a message naming the policy and image.
3. **Given** the same policy, **When** a Pod references only images matching no policy, **Then** the Pod is admitted.
4. **Given** a Pod with several matching images (containers, init containers, ephemeral containers), **When** any one fails verification, **Then** the whole Pod is rejected.
5. **Given** a policy requiring an SLSA provenance attestation whose builder identity is checked by a CEL expression, **When** the image's attestation has a different builder, **Then** the Pod is rejected.
6. **Given** an enforcing policy and a Pod referencing an image by tag only, **When** the Pod is submitted, **Then** it is rejected with a message asking for a digest-pinned reference, because the spec is never rewritten and the tag could point elsewhere by the time the node pulls it.

---

### User Story 2 - Staged rollout with Warn and Audit (Priority: P2)

A platform security engineer starts a new policy in `Warn` or `Audit`, observes warnings, audit annotations and metrics for a week, then promotes it to `Enforce`.

**Why this priority**: Operators will not enable enforcement on a live cluster without a dry-run path.

**Independent Test**: Apply a policy with `Warn`; submit a failing Pod; confirm it is admitted, the client sees a warning, and the audit record carries the decision. Switch to `Enforce`; confirm the same Pod is rejected.

**Acceptance Scenarios**:

1. **Given** a `Warn` policy, **When** a Pod fails verification, **Then** it is admitted, the client receives a warning, and the audit annotation records deny-would-have-occurred.
2. **Given** an `Audit` policy, **When** a Pod fails verification, **Then** it is admitted with no client warning and an audit annotation.
3. **Given** a policy edited from `Warn` to `Enforce`, **When** the same Pod is resubmitted, **Then** it is rejected and no stale cached decision is reused.

---

### User Story 3 - Namespace owners bring their own keys (Priority: P2)

A namespace owner creates a binding in their namespace that applies a cluster policy that opted in to namespace-supplied trust, pointing at a parameter object in their namespace that holds their team's public keys. Their workloads verify against their keys without involving the platform team, and they cannot weaken what the cluster requires of anyone else.

**Why this priority**: Required by two design partners (Umbra, Northwind), but depends on the core flow.

**Independent Test**: As a tenant admin with no cluster-scoped rights, create a binding and key bundle in one namespace; verify Pods signed with the team key pass in that namespace only, and that no other namespace is affected.

**Acceptance Scenarios**:

1. **Given** a policy that allows namespace-supplied keys, **When** a tenant creates a binding and key parameter in their own namespace, **Then** Pods in that namespace signed by those keys are admitted and unsigned ones rejected.
2. **Given** a tenant binding, **When** it attempts to select Pods in another namespace or reference a parameter in another namespace, **Then** the request is rejected or has no effect.
3. **Given** a cluster binding that already applies a policy to a namespace, **When** the tenant adds a binding to the same or another policy, **Then** every applicable policy must still pass (a tenant binding can add requirements, never remove or relax cluster ones).
4. **Given** a policy that has not opted in to namespace-supplied trust, **When** a tenant binds it with their own keys, **Then** the tenant's keys are not trusted.
5. **Given** a tenant-supplied parameter object, **When** it contains transparency-log, certificate-authority or metadata-mirror URLs or root certificates, **Then** those fields are rejected or ignored; namespace-scoped parameters supply keys only.
6. **Given** two namespaces trusting different keys, **When** an image signed by team A's key is verified successfully in A's namespace, **Then** the same image is still rejected in B's namespace.

---

### User Story 4 - Keyless verification tied to a CI identity (Priority: P3)

A cluster operator requires that signatures come from a certificate whose OIDC issuer and subject identity match their CI system (for example a GitHub Actions workflow in their org), verified against the public Sigstore instance by default or a private Sigstore deployment configured by a cluster-level administrator.

**Why this priority**: Important for Verdant and Helios, but additive to key-based verification.

**Independent Test**: Policy with one `{issuer, subject}` identity; verify a signature from a matching identity passes and one from the right issuer but a different subject fails.

**Acceptance Scenarios**:

1. **Given** a keyless policy, **When** the signing certificate chains to the trust root and its issuer and subject match any configured identity, **Then** verification passes.
2. **Given** a subject pattern such as `https://github.com/acme/*`, **When** an identity is `https://github.com/acme-evil/x` or `https://github.com/acme/../evil`, **Then** it does not match.
3. **Given** an issuer, **When** compared with the certificate, **Then** it must match exactly (no wildcard).
4. **Given** no trust root specified, **When** a keyless policy is evaluated, **Then** the cluster default trust root is used.
5. **Given** a private Sigstore deployment, **When** a cluster-scoped trust bundle supplies its endpoints and roots, **Then** verification uses only those.

---

### User Story 5 - Stay available when registries misbehave (Priority: P3)

Verification results are cached, bounded in time, and failure behavior is explicit, so a slow registry does not wedge the cluster, and a fail-open event is never silent.

**Why this priority**: Core adoption concern, but needs the verification flow first.

**Independent Test**: Make the registry unreachable; confirm the outcome follows each policy's failure setting within the configured timeout and that a fail-open event is observable.

**Acceptance Scenarios**:

1. **Given** a recently verified digest, **When** another Pod with that digest is admitted within the cache lifetime under the same effective policy, trust inputs and parameters, **Then** no registry contact occurs.
2. **Given** an unreachable registry and a policy set to fail closed, **When** a Pod is admitted, **Then** it is rejected within the timeout with an actionable message.
3. **Given** an unreachable registry and a policy set to fail open, **When** a Pod is admitted, **Then** it is admitted, an audit annotation and a metric record the fail-open event, and the failure is not cached as a successful verification.
4. **Given** several images in one Pod, **When** verification runs, **Then** the total time added to the request stays within the configured timeout rather than multiplying per image.

### Edge Cases

- Image reference forms that point to the same image (implicit `docker.io/library/`, default `latest` tag, mixed case, tag plus digest, explicit port) must be normalized before glob matching; look-alike hosts (`registry.example.evil.com`, `registry.example@evil.com/...`) must not match `registry.example/*`.
- `*` versus `**` semantics: `*` matches within one path segment, `**` crosses segments. This is documented and tested.
- Tag plus digest references (`repo:tag@sha256:...`): the digest wins.
- Pods created by controllers (Deployments, Jobs) are verified when the Pod is created; the workload object itself is not verified. Static and mirror Pods created by kubelets are not covered by this control (declared limitation).
- Pod updates that change no image field are not re-verified; image updates and ephemeral-container additions are.
- Binding refers to a missing policy, or a parameter object is missing: the binding uses a configurable parameter-not-found action whose default denies (fail closed) rather than silently skipping.
- Policy or parameter object edited while decisions are cached: the new inputs must take effect for all subsequent admissions.
- A registry error message or pull secret must never appear in a warning, audit annotation or log returned to the client.
- Dry-run requests are evaluated like real ones.
- Digest-pinned image whose signature was later revoked or replaced: remains accepted only until its cached decision expires.
- A policy containing both key-based and keyless trust, or neither, is rejected at creation.
- An overly broad identity pattern (a bare `*`) is rejected at creation.

## Requirements *(mandatory)*

### Functional Requirements

**Objects and matching**

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` resource with: image-reference glob patterns (`matchImages`), a trust source, required attestations (predicate type plus a CEL expression each), validation actions (`Enforce`, `Warn`, `Audit`), a failure policy, and constraints on which resources and namespaces it can apply to.
- **FR-002**: The system MUST provide a namespaced `ImageVerificationPolicyBinding` resource with: policy name, a narrowing resource/namespace selector, and an optional parameter reference with a parameter-not-found action.
- **FR-003**: A Pod MUST be in scope for a policy only if at least one container, init container or ephemeral container image matches a `matchImages` pattern and an active binding selects the Pod. Pods in scope for no policy MUST be admitted unchanged.
- **FR-004**: When several policies/bindings apply to a Pod, every one MUST pass; no binding may override another's result.
- **FR-005**: Validation actions and failure policy MUST be set on the policy only and MUST NOT be overridable from a binding.
- **FR-006**: A namespaced binding MUST only be able to select Pods in its own namespace and MUST only be able to reference parameter objects in its own namespace.
- **FR-007**: The feature MUST be controlled by a feature gate, alpha and off by default. With it off, the new resources are not served and no admission behavior changes.

**Image resolution**

- **FR-008**: Image references MUST be normalized to canonical form before pattern matching.
- **FR-009**: Digest-pinned references MUST be verified against that digest directly.
- **FR-010**: The system MUST NOT modify the submitted object in any way (no tag-to-digest rewriting, no field edits).
- **FR-011**: Because the object is not rewritten, a tag-only reference MUST NOT be reported as verified by an `Enforce` policy: the Pod MUST be rejected with a message requiring a digest-pinned reference. Under `Warn` and `Audit` the tag is resolved for evaluation and the finding (including the unpinned reference) is reported, but the Pod is admitted.

**Trust and verification**

- **FR-012**: A policy MUST declare exactly one trust source: key-based (PEM public keys inline or from a referenced parameter object) or keyless (list of issuer/subject identities plus a trust root).
- **FR-013**: Keyless verification MUST accept a signature only if its certificate chains to the trust root and its issuer matches an entry exactly and its subject matches that entry's pattern. Subject patterns MUST be anchored to the whole identity string and MUST NOT match across the boundaries described in the edge cases.
- **FR-014**: The trust root MUST default to the cluster default (public-good Sigstore unless the operator changes it) and MAY name a cluster-scoped trust bundle for a private deployment.
- **FR-015**: Trust-root endpoints (transparency log, certificate authority, metadata mirror) and root certificates MUST be settable only through cluster-scoped objects writable by cluster-level administrators. Namespace-scoped parameter objects MUST be able to supply public keys only.
- **FR-016**: A policy MUST opt in explicitly to accepting trust material from a binding's parameter object; otherwise parameters cannot add trusted keys.
- **FR-017**: Signatures and attestations MUST be discovered for the resolved digest by the standard registry referrer mechanism or the cosign tag convention.
- **FR-018**: Attestation predicates MUST be exposed to the policy's CEL expressions as parsed objects. Expressions are evaluated under the same cost and complexity limits as other CEL admission policy. The Pod is admitted under `Enforce` only if every required attestation expression is true for every in-scope image.

**Outbound access and credentials**

- **FR-019**: Outbound connections made during verification MUST be restricted to destinations allowed by an operator-controlled allowlist (registries, trust-root endpoints). Loopback, link-local, cluster-internal and metadata-service addresses MUST be refused unless the operator explicitly allows them. Redirects MUST be re-checked against the same rules.
- **FR-020**: Registry credentials MUST be limited to those the Pod itself would use to pull: its own pull secrets, then its ServiceAccount's, both from the Pod's namespace. Credentials MUST be sent only to the registry host they are scoped to. Credentials held by the API server or node on behalf of the platform MUST NOT be used for tenant requests unless the operator configures that explicitly.
- **FR-021**: Credentials and raw registry error bodies MUST NOT appear in rejections, warnings, audit annotations or logs.

**Caching and availability**

- **FR-022**: Verification results MUST be cached across all admission requests on a given API server for a configurable lifetime (default 5 minutes).
- **FR-023**: The cache key MUST include everything that can change the outcome: the resolved digest, the policy identity and version, and the effective trust inputs (the bound parameter object's identity and version, and any referenced trust bundle's identity and version). A decision made with one namespace's trust MUST NOT be reused in another namespace with different trust.
- **FR-024**: Only definitive pass/fail results MUST be cached. Infrastructure failures and fail-open admissions MUST NOT be cached as passes.
- **FR-025**: Each policy MUST have a failure policy (`Fail` or `Ignore`) for registry or trust-endpoint unreachability and timeouts. The default MUST be `Fail`. `Ignore` is an explicit opt-in that admits the Pod and records a fail-open audit annotation and metric.
- **FR-026**: Verification MUST be bounded by a configurable timeout (default 10 seconds) applied to the whole admission request, not per image, and images MUST be verified concurrently within it.

**Observability**

- **FR-027**: Every decision for an in-scope Pod MUST write the audit annotation `image-verification.k8s.io/decision` with policy name, matched images, resolved digests, and allow/deny. `Warn` returns the same content as a client warning.
- **FR-028**: The system MUST expose metrics for decisions (by policy, action, result), fail-open events, cache hits and misses, and verification duration.
- **FR-029**: Cluster operators MUST be able to configure timeout, cache lifetime, default trust root and outbound allowlist through API server flags/configuration.

**Authorization**

- **FR-030**: Writing policies and cluster-scoped trust bundles MUST require cluster-scoped permission; writing bindings and namespaced parameter objects MUST require only write permission in that namespace.
- **FR-031**: There is no per-namespace bypass annotation or other tenant-controllable exemption from a policy. Exemptions MUST be expressed in the policy's namespace constraints, which only policy authors can set.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): the rules — image patterns, trust, required attestations, actions, failure policy, namespace/resource constraints, and whether it accepts binding-supplied keys.
- **ImageVerificationPolicyBinding** (namespaced): activates a policy for selected Pods within its own namespace, optionally with a parameter reference.
- **TrustBundle** (cluster- or namespace-scoped): public keys; in cluster scope only, also private Sigstore endpoints and root certificates.
- **Verification decision**: outcome for (digest, policy, trust inputs), with expiry; held in memory, per API server.
- **Signature / attestation set**: what the registry holds for a digest, surfaced to CEL.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing policy, 100% of test Pods using unsigned, wrongly signed, tag-only or attestation-lacking in-scope images are rejected, and 100% of correctly signed digest-pinned ones are admitted.
- **SC-002**: A tenant admin with no cluster-scoped permissions can enable verification with their own keys for their namespace in under 10 minutes, and no test shows an effect on another namespace or a weaker result for any cluster-applied policy.
- **SC-003**: Zero tenant-supplied objects are able to cause the API server to contact an address outside the operator allowlist, or to send credentials to a host other than the one they are scoped to.
- **SC-004**: When a registry is unreachable, 100% of admission requests complete within the configured timeout plus 1 second, and every fail-open admission appears in both audit and metrics.
- **SC-005**: For a digest already verified within the cache lifetime under identical inputs, admission adds no registry contact and under 50 ms overhead in typical conditions.
- **SC-006**: A policy edit, parameter edit or trust bundle edit takes effect for all admissions after the change (no stale allow).
- **SC-007**: An operator can move a policy from `Warn` to `Enforce` using only information in audit records and metrics produced during the `Warn` period.
- **SC-008**: With the feature gate off, existing admission behavior and API discovery are unchanged.

## Assumptions

- **Scope**: Alpha only; validating admission of Pods, no mutation, no node-side component, no signing, no content scanning, as in the source requirements.
- **Deviation – failure default**: The source asked for a default failure policy of `Ignore`. That makes any registry outage silently admit unverified images and contradicts the goal that every admitted workload was verified. The default is `Fail`; `Ignore` remains available per policy, is always audited and metered, and availability is protected by caching and a bounded timeout. Flagged for product review.
- **Deviation – tag references**: The source verified the digest a tag points to at admission, yet the node later pulls the tag again and may get a different image. Since mutation is a non-goal, `Enforce` requires digest-pinned references (FR-011). Operators who want tags kept in manifests can run `Warn`/`Audit`. Flagged for product review.
- **Deviation – skip annotation**: The source's namespace annotation exempting all policies was dropped (FR-031). Anyone able to annotate a namespace could disable every policy; exemptions are expressed in policy namespace constraints instead. The control-plane namespaces remain unbound by default.
- **Deviation – cache key and trust sources**: The source's cache key (digest and policy version) would let a decision made under one tenant's keys be reused under another's, and namespace-scoped trust bundles were allowed to set service URLs. Both are tightened (FR-015, FR-023).
- **Deviation – credentials**: The source's fallback to API-server/node credentials is disabled for tenant requests by default (FR-020).
- **Open questions from source, decided for Alpha**: warnings are not de-duplicated (revisit in Beta); the resolved digests are included in the audit annotation on success and failure; the cache is not sharded and keyed as in FR-023; `TrustBundle` is a built-in API type rather than an external CRD or config file, so the feature gate controls it.
- **Image glob semantics**: matching is against the normalized reference without tag or digest; `*` matches within one path segment and `**` across segments.
- **Parameter-not-found default**: deny.
- **Policy opt-in for tenant keys** is a boolean-style declaration on the policy; its exact field shape is left to planning.
- **Multiple apiserver replicas** keep independent caches; no cross-replica sharing is required.
- **Version numbers and release targets** in the source (v1.34) are treated as informational; the actual release is set by the enhancements process.
- **Dependencies**: Pre-existing CEL admission policy framework, binding/parameter model, audit and metrics machinery.
