# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without bolting on a third-party webhook."

PRD references below use the PRD's own numbering (`G2`, `N1`, `PRD FR-4`, `PRD §11`). Requirements in this document use three digits (`FR-004`). Where the PRD contradicts itself, or cannot work as written, the resolution is listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### Personas

- **Cluster operator**: `cluster-admin`; fully trusted.
- **Platform security engineer**: writes cluster-scoped policies and trust configuration; not `cluster-admin`.
- **Namespace owner**: full control inside their own namespaces; **not** trusted at cluster level or in other namespaces.
- **Workload author**: anyone who can create Pods, directly or through a controller; not trusted to choose which verification applies to them.

### User Story 1 - Require signed images across the cluster (Priority: P1)

A cluster operator requires every image under `registry.helios.internal/*` to be signed by the organization's build key. They write one policy, activate it for all namespaces with one cluster-level binding, and set it to `Enforce`. Pods with unsigned images are rejected on submission, and namespace owners cannot switch the control off.

**Why this priority**: This is the core promise (G1, G2). Everything else refines it.

**Independent Test**: Apply a key-based policy and cluster-level binding, then submit Pods with signed, unsigned and wrongly signed images as an ordinary namespace owner.

**Acceptance Scenarios**:

1. **Given** an enforcing policy bound cluster-wide, **When** a Pod references a correctly signed image by digest, **Then** it is admitted, its spec is unchanged by verification, and the decision is audited.
2. **Given** the same policy, **When** a Pod references an in-scope image that is unsigned or signed only by an untrusted key, **Then** it is rejected with a message naming the policy, the image and the reason.
3. **Given** the same policy, **When** a Pod references an in-scope image by tag only, **Then** it is rejected with a message saying to reference the image by digest, even if the tag currently points to a signed image.
4. **Given** the same policy, **When** the unsigned image is in an init container, an ephemeral container added to a running Pod, or an image volume, **Then** the request is rejected.
5. **Given** a Pod whose images match no active policy, **When** it is submitted, **Then** it is admitted without contacting any registry.
6. **Given** a cluster-wide binding, **When** a namespace owner creates, edits or deletes any object they control in their namespace, **Then** the policy still applies in full to that namespace.
7. **Given** a cluster-wide binding, **When** a new namespace is created, **Then** the policy applies to its first Pod with no further action.

---

### User Story 2 - Roll out a policy safely (Priority: P1)

A platform security engineer starts a policy in `Warn` or `Audit`, observes which workloads would fail, fixes them, then switches to `Enforce`.

**Why this priority**: Without an observation phase, operators cannot adopt enforcement on a live cluster.

**Independent Test**: Submit a failing Pod under each action and compare the client response, audit record and metrics.

**Acceptance Scenarios**:

1. **Given** a `Warn` policy, **When** a Pod with an unsigned in-scope image is submitted, **Then** it is admitted, the client receives a warning, and the audit record shows the failure.
2. **Given** an `Audit` policy, **When** the same Pod is submitted, **Then** it is admitted without a client warning and the audit record shows the failure.
3. **Given** a `Warn` or `Audit` policy, **When** a Pod references an in-scope image by tag, **Then** the tag is resolved and verified, and the result also reports that the reference would be rejected under `Enforce`.
4. **Given** a policy changed from `Warn` to `Enforce`, **When** the next failing Pod is submitted after the change is observed, **Then** it is rejected; no earlier result causes it to be admitted.
5. **Given** a running Pod with an image that fails a newly enforced policy, **When** its labels, status or finalizers are updated or it is deleted, **Then** the operation is not blocked by verification.

---

### User Story 3 - Teams bring their own keys (Priority: P2)

A platform team publishes a "team-signed" policy that explicitly delegates its trusted keys to parameters. A namespace owner puts their public key in a parameter object in their own namespace, binds the policy to it, and rotates the key without a ticket.

**Why this priority**: This is the self-service story (G5) and depends on Story 1.

**Independent Test**: Give two namespaces different keys under the same policy. Confirm each accepts only images signed with its own key.

**Acceptance Scenarios**:

1. **Given** a policy that delegates its keys, **When** team A binds it to a parameter object in its own namespace, **Then** Pods in team A's namespace are verified against team A's keys.
2. **Given** teams A and B use the same policy with different keys, **When** an image signed only by A has just been admitted in A's namespace, **Then** the same digest is rejected in B's namespace.
3. **Given** a policy that does **not** delegate its trust, **When** a namespace owner binds it with a parameter object containing their own key, **Then** that key is not trusted.
4. **Given** a team replaces its key, **When** the change is observed, **Then** images signed only by the old key are rejected without waiting for cached results to expire.
5. **Given** a namespace owner's binding, **When** it names a parameter object in another namespace or uses a selector matching other namespaces, **Then** it is rejected or has no effect outside its own namespace.
6. **Given** a cluster-level binding for a delegating policy, **When** a Pod is created in a namespace that has not supplied the expected parameter object, **Then** the Pod is denied by default, regardless of the policy's failure policy.

---

### User Story 4 - Keyless verification of pipeline identity (Priority: P2)

A cluster operator requires images to be signed by a certificate issued to their organization's CI workflows by a specific OIDC issuer.

**Why this priority**: Needed by partners using GitHub Actions identities (G4), but separable from key-based verification.

**Independent Test**: With a test Sigstore deployment, verify images signed by matching and near-miss identities.

**Acceptance Scenarios**:

1. **Given** a policy listing issuer `https://token.actions.githubusercontent.com` and subject `https://github.com/acme/*`, **When** an image is signed by any workflow in the `acme` organization, **Then** it passes.
2. **Given** the same policy, **When** the signer is `https://github.com/acme-evil/...`, or the allowed subject appears only as part of a longer identity, **Then** it fails.
3. **Given** two configured identities, **When** a certificate has the issuer of one and the subject of the other, **Then** it fails.
4. **Given** a cluster-scoped trust bundle describing a private Sigstore deployment, **When** a policy references it, **Then** only that deployment's roots are trusted and the public instance is not contacted.
5. **Given** a signature with a valid certificate but no valid proof that it was made during the certificate's validity period, **When** it is evaluated, **Then** it fails.

---

### User Story 5 - Require attestations (Priority: P2)

A regulated operator requires SLSA provenance from their build system and asserts on its contents.

**Why this priority**: Mandatory for Helios Bank; builds on signature verification.

**Independent Test**: Verify images with valid, missing, wrongly signed, wrong-subject and non-matching provenance.

**Acceptance Scenarios**:

1. **Given** a policy requiring SLSA provenance with a specific builder, **When** the image has trusted provenance naming that builder, **Then** it passes.
2. **Given** the same policy, **When** provenance is missing, names another builder, describes another digest, or is not signed by a trusted identity, **Then** it fails with the distinguishing reason.
3. **Given** an image with valid provenance, **When** someone also attaches an untrusted attestation, **Then** the untrusted one is ignored and the image still passes.

---

### User Story 6 - Stay available when a registry is not (Priority: P2)

An operator chooses, per policy, whether an unreachable registry blocks or admits in-scope Pods, and is alerted whenever verification fails open.

**Why this priority**: Removing webhook-style outages is the motivating metric (G6).

**Independent Test**: Make the registry slow, then unreachable, under each failure policy while submitting in-scope and unrelated requests.

**Acceptance Scenarios**:

1. **Given** failure policy `Ignore`, **When** the registry is unreachable, **Then** the Pod is admitted, and a fail-open audit annotation and metric are recorded.
2. **Given** failure policy `Fail`, **When** the registry is unreachable, **Then** the Pod is rejected with a message distinguishing "could not verify" from "failed verification".
3. **Given** failure policy `Ignore`, **When** the registry answers but the signature is missing, invalid or malformed, or the credentials are refused, **Then** the Pod is rejected under `Enforce`; this is not treated as unavailability.
4. **Given** a registry that never responds, **When** many Pods using it are submitted in one namespace, **Then** unrelated requests, and verification for other namespaces, continue normally.

---

### User Story 7 - Exempt a namespace during adoption (Priority: P3)

A cluster operator temporarily exempts a namespace for bring-up or break-glass, and the exemption is visible to auditors.

**Why this priority**: Eases adoption, but the feature is usable without it.

**Independent Test**: Set the exemption as an operator and as a namespace owner and compare outcomes.

**Acceptance Scenarios**:

1. **Given** an authorized operator sets `image-verification.k8s.io/skip: "true"` on a Namespace, **When** Pods are created there, **Then** all image verification policies are skipped and each admission is audited as exempt.
2. **Given** a namespace owner with full control inside their namespace but no exemption permission, **When** they try to add the annotation to the Namespace, **Then** the request is rejected.
3. **Given** the annotation is placed on a Pod or workload instead of the Namespace, **When** the Pod is submitted, **Then** it has no effect.

### Edge Cases

- **Tag moves after admission**: nodes resolve tags independently and later than admission, so verifying what a tag pointed to proves nothing about what runs. Tag-only references are therefore denied under `Enforce` (FR-013).
- **Reference has both tag and digest**: the digest is used and the tag ignored, matching node behaviour.
- **Shorthand references** (`nginx`, `docker.io/nginx`): normalized the way nodes normalize them before matching, so shorthand cannot evade a pattern.
- **Unparseable reference**: treated as a verification failure for every policy whose binding selects the Pod, not as "unmatched".
- **Several policies or bindings match**: every one must be satisfied; none can cancel another.
- **Same digest in two repositories**: evaluated separately, because signatures are stored per repository.
- **Multi-architecture images**: the digest in the Pod is what must be signed. A signature on only one platform's manifest does not cover an index.
- **CEL runtime error, or expression over an empty set**: failure. At least one trusted signature is always required, so vacuous "for all" expressions cannot pass.
- **Oversized or excessive signature material**: exceeding limits is a verification failure, not unavailability; otherwise an attacker could force fail-open by attaching junk.
- **Pod exceeds the time budget**: images not finished are "unavailable" and subject to the failure policy; a definite failure on any image still denies.
- **Registry hosted inside the cluster it protects**: with `Fail`, the registry's own Pods must be outside the policy's scope or the cluster may not recover from a restart. Must be documented.
- **Static Pods**: started by nodes without admission, so they are not covered (N4). Must be documented as a limit of G2.
- **Policy references a missing or invalid trust bundle**: configuration error; denied under `Enforce` regardless of failure policy.
- **Feature disabled after use**: stored objects are retained but not enforced; re-enabling resumes enforcement.

## Requirements *(mandatory)*

### Functional Requirements

#### Policies and bindings

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` (`policy.k8s.io/v1alpha1`) declaring image patterns, trust source, required attestations, validation actions, failure policy and match constraints.
- **FR-002**: The system MUST provide a namespaced `ImageVerificationPolicyBinding` that activates a policy **only** for Pods in the binding's own namespace, whatever its selectors say.
- **FR-003**: The system MUST provide a cluster-scoped counterpart binding that activates a policy across selected namespaces, including ones created later. Only holders of cluster-scoped write permission may manage it.
- **FR-004**: When several policies or bindings apply to a Pod, each MUST be evaluated independently and all enforcing ones satisfied. Nothing a namespace owner can write may weaken or remove a cluster-level binding's effect.
- **FR-005**: Validation actions and failure policy MUST be settable only on the policy. Valid actions are `Enforce`, `Warn` and `Audit`; combining `Enforce` with `Warn` MUST be rejected, matching existing admission policy behaviour.
- **FR-006**: Invalid objects (uncompilable expressions, malformed keys or patterns, no trust source, more than one trust source) MUST be rejected on write with a message identifying the field.
- **FR-007**: Match constraints and binding selectors MUST be able to narrow scope by namespace and object, but policy authors MUST NOT be able to accidentally exclude a path by which a Pod acquires an image. Any configuration that would do so MUST be rejected on write.

#### Scope and matching

- **FR-008**: The system MUST evaluate all image references in a Pod: containers, init containers, ephemeral containers and image volumes.
- **FR-009**: Evaluation MUST occur on every request that can introduce an image: Pod creation, Pod update and ephemeral container addition. On updates, only added or changed references are evaluated; updates that change no image, and deletions, MUST NOT be blocked or trigger outbound calls.
- **FR-010**: Evaluation MUST apply to the Pod as it will be stored, after all mutation, and MUST NOT modify the Pod.
- **FR-011**: Patterns MUST match the whole normalized `registry/repository` name. `*` matches within one path segment or registry host label; a trailing `/*` or `/**` matches every repository beneath the prefix at any depth. Example: `registry.helios.internal/*` matches `registry.helios.internal/team/app` but not `registry.helios.internal.example.com/app`.
- **FR-012**: A Pod with no in-scope image under any active binding MUST be admitted by this feature without outbound calls.

#### Digest resolution

- **FR-013**: Under `Enforce`, an in-scope reference without a digest MUST be denied with an actionable message. Under `Warn` and `Audit`, the tag MUST be resolved and that digest verified, and the result MUST state that the reference is not digest-pinned.
- **FR-014**: Verification MUST confirm that signatures and attestations refer to the exact digest being evaluated, not merely that they were found alongside it.

#### Trust

- **FR-015**: Each policy MUST use exactly one trust source: inline keys, keys delegated to parameters, or keyless identities.
- **FR-016**: Parameter objects MUST supply trusted keys only when the policy explicitly delegates them. Otherwise parameters may be read by policy expressions but MUST NOT add to or replace the policy's trust.
- **FR-017**: At least one valid signature from a trusted key or identity MUST always be required, independent of expressions. Untrusted signatures and attestations MUST be ignored and MUST NOT be presented to expressions as verified.
- **FR-018**: Keyless verification MUST require that the certificate chains to the configured trust root, that a single configured entry matches both issuer and subject, and that trusted evidence shows the signature was made while the certificate was valid.
- **FR-019**: Issuers MUST match exactly. Subject patterns MUST match the entire identity, treat all characters except `*` literally, and never let `*` match `@` in an email identity. For URL subjects `*` may span path segments but MUST NOT appear in the scheme or host. Entries with an empty issuer or subject, or a subject consisting only of wildcards, MUST be rejected on write.
- **FR-020**: The default trust root MUST be the public Sigstore instance, overridable for the whole cluster by the operator. A configured private trust root replaces the default; it is not added to it.
- **FR-021**: Trust root certificates and keys MUST come only from operator- or policy-designated configuration, never from the registry or an endpoint being verified.

#### Attestations

- **FR-022**: Signatures and attestations MUST be discoverable through both OCI referrers and the cosign tag convention.
- **FR-023**: For each required predicate type, at least one attestation MUST be signed by the policy's trust source, name the evaluated digest as its subject, and satisfy that requirement's expression. Predicates MUST be available to expressions as structured data.
- **FR-024**: Expressions MUST have access only to verified signature and attestation data, the image reference and the bound parameters. Expression cost and input size MUST be bounded.

#### Parameters and trust bundles

- **FR-025**: The system MUST provide a namespaced `TrustBundle` for keys, and a distinctly named cluster-scoped counterpart for keys, trust roots and Sigstore endpoints. The latter MUST NOT reuse the name `ClusterTrustBundle`, which already exists for another purpose.
- **FR-026**: Parameters MUST be limited to ConfigMaps and trust bundles. Secrets and arbitrary kinds MUST be rejected.
- **FR-027**: A namespaced binding MUST resolve namespaced parameters only from its own namespace. A cluster-level binding that names no parameter namespace resolves them from the Pod's namespace.
- **FR-028**: Endpoint URLs and trust roots MUST be accepted only from cluster-scoped trust bundles or operator configuration. They MUST be rejected in namespaced trust bundles and ignored in ConfigMaps.
- **FR-029**: A missing parameter object MUST result in denial by default under `Enforce`. The failure policy MUST NOT change this; only the binding's explicit `parameterNotFoundAction` may.

#### Outbound access and credentials

- **FR-030**: Outbound calls MUST use authenticated TLS, and MUST go only to the registry of an in-scope image, that registry's token service, or an endpoint authorized under FR-028.
- **FR-031**: Outbound calls MUST NOT reach loopback, link-local or cloud metadata addresses. Operators MUST be able to define further allowed and denied destinations. Restrictions MUST be checked against the address actually connected to, including after redirects and name resolution. Private-network registries remain reachable unless the operator denies them.
- **FR-032**: Registry credentials MUST be tried in this order: the Pod's image pull secrets, the ServiceAccount's image pull secrets, then credentials configured for the API server. A credential MUST be sent only to the registry it is configured for, and never forwarded on redirect to another host.
- **FR-033**: Secret values MUST never appear in responses, warnings, logs, audit records or metrics. Client-facing messages MUST NOT include raw remote responses.
- **FR-034**: When the API server's own credentials were used, client-facing messages MUST NOT disclose registry details (such as resolved digests or attestation contents) that the requester did not supply. Full details go to the audit record.
- **FR-035**: Response size, redirects, and the number of signatures and attestations processed per image MUST be bounded.

#### Caching

- **FR-036**: Verification results MUST be cached per API server instance, for 5 minutes by default (configurable), in a cache of bounded size.
- **FR-037**: A cached result MUST be reused only when every input that could change it is identical: repository and digest, policy identity and version, binding, parameter object identity and version, and resolved trust root version. A result under one namespace's keys MUST never satisfy another's.
- **FR-038**: Results obtained with credentials MUST NOT be reused for requests from another namespace. Results obtained anonymously with identical inputs MAY be shared across namespaces.
- **FR-039**: Unavailability, timeouts and fail-open admissions MUST NOT be cached as verification results. Tag resolutions MUST NOT be reused to make an enforcing decision.

#### Availability

- **FR-040**: The failure policy (`Fail` or `Ignore`, default `Ignore`) MUST apply only when verification could not be completed: network failure, server-side error or rate limiting by a registry or trust endpoint, timeout, or local capacity limits.
- **FR-041**: All other failures MUST count as verification failures under any failure policy, including missing, invalid or untrusted material, refused credentials, image not found, malformed or oversized data, blocked destinations, expression errors and configuration errors.
- **FR-042**: The verification timeout (default 10 seconds, configurable) MUST bound the total time verification adds to one admission request, regardless of the number of images, policies or endpoints.
- **FR-043**: Concurrent verification work MUST be bounded, with fair sharing, so one namespace or slow registry cannot exhaust API server capacity or force other namespaces to fail open.
- **FR-044**: Creating or updating a policy that combines `Enforce` with failure policy `Ignore`, whether explicit or defaulted, MUST return a warning that unverified images will be admitted during outages.

#### Exemptions and control-plane namespaces

- **FR-045**: Only the annotation `image-verification.k8s.io/skip: "true"` on the Namespace object MUST exempt Pods in that namespace from all policies. Any other value or location has no effect.
- **FR-046**: Creating a Namespace with this annotation, or adding, changing or removing it, MUST require a dedicated cluster-level permission. Permission to update the Namespace, including through a role granted inside it, MUST NOT suffice. By default only cluster administrators hold it.
- **FR-047**: No policies MUST ship active by default. Cluster-level bindings MUST NOT apply to `kube-system`, `kube-public` or `kube-node-lease` unless they explicitly name those namespaces.

#### Observability

- **FR-048**: Each evaluated request MUST carry one audit annotation, `image-verification.k8s.io/decision`, covering all applicable policies in a structured, size-bounded form: policy, binding, images, resolved digests, result, reason, whether cached, and any fail-open or exemption. If details are truncated, denials and fail-open events MUST be kept.
- **FR-049**: Failures under `Warn` MUST return a client warning with the policy, image and reason, subject to FR-033 and FR-034. Repeated identical warnings for Pods created by the same controller MUST be de-duplicated; audit records and metrics MUST NOT be.
- **FR-050**: The system MUST expose the metrics named in PRD §12, plus a count of exempted admissions. Labels MUST NOT include tenant-controlled values such as image names or namespaces.

#### Rollout

- **FR-051**: The feature MUST be Alpha, off by default behind the `ImageVerificationPolicy` feature gate. With the gate off, admission behaviour MUST be unchanged.
- **FR-052**: Operators MUST be able to configure timeout, cache lifetime and default trust root through the flags named in PRD §11. Invalid values MUST prevent startup with a specific error.
- **FR-053**: Documentation MUST state the limits of the guarantee: fail-open under `Ignore`, static Pods, Pods already running, exempt namespaces, results up to one cache lifetime old, and delegated keys being only as trustworthy as the namespace owner.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): what must be verified, whom to trust, and what happens on failure or unavailability.
- **ImageVerificationPolicyBinding** (namespaced): activates a policy in its own namespace, optionally with parameters.
- **Cluster-level binding** (cluster-scoped): activates a policy across namespaces; outside namespace owners' control.
- **TrustBundle** (namespaced): a team's public keys.
- **Cluster-level trust bundle** (cluster-scoped): keys, trust roots and private Sigstore endpoints.
- **Verification result** (transient): the outcome for one image under one exact set of inputs, with an expiry.
- **Decision record** (audit): the combined outcome for one admission request.
- **Namespace exemption**: an authorized, audited annotation on a Namespace.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an enforcing, fail-closed policy, 100% of in-scope Pods admitted through the API in non-exempt namespaces reference a digest that satisfied the policy, across all image-bearing Pod fields and request types.
- **SC-002**: In adversarial testing, a namespace owner with full control of their namespace has zero successful ways to weaken a cluster-level policy, affect another namespace's decisions, or direct verification traffic to a prohibited destination.
- **SC-003**: Repeat admissions with a cached result add less than 10 ms at the 99th percentile.
- **SC-004**: Verification never adds more than the configured limit (10 seconds by default) to a request, including Pods with 20 or more images.
- **SC-005**: During a complete registry outage, requests involving no in-scope image show no measurable change in success rate or latency.
- **SC-006**: 100% of denials, fail-open admissions and exempt admissions are identifiable from the audit log alone.
- **SC-007**: A namespace owner can rotate a delegated signing key without platform team involvement, effective within 1 minute under normal conditions.
- **SC-008**: An operator familiar with existing admission policies can put a key-based policy into warning mode in under 15 minutes using only the documentation.
- **SC-009**: Design partners who replace their webhook see at least a 90% drop in admission incidents caused by image verification (38% of admission-path incidents in 2026-H2) over a comparable period.

## Assumptions

### Deviations from the PRD

These need sign-off from the PRD owners. Nobody was available to consult, so each was decided here. The guiding rule: at least one configuration must actually deliver G2, and explicit PRD defaults are kept where that remains possible.

| # | PRD | Problem | Decision |
|---|-----|---------|----------|
| D1 | FR-4 admits tags after verifying the current digest | The node resolves the tag again later. Without mutation (N1) or a node component (N4), G2 cannot hold | Deny tag-only references under `Enforce`; resolve and verify them under `Warn`/`Audit` (FR-013). Teams can pin in CI or with their own mutating pipeline, which runs first |
| D2 | FR-2 provides only a namespaced binding | Namespace owners could delete the operator's binding, and new namespaces would be uncovered. Story 1's "bind to all namespaces" is impossible | Add a cluster-scoped binding (FR-003) |
| D3 | FR-9 keys the cache on digest and policy version | One tenant's keys could approve an image for another tenant | Key on all decision inputs (FR-037, FR-038). Reuse across namespaces is narrower than FR-10 describes |
| D4 | FR-7 and §9 let namespace owners supply endpoint URLs | Tenants could direct the API server at internal services | Cluster-scoped configuration only (FR-028), plus destination limits (FR-031) |
| D5 | §11 lets a namespace annotation skip all policies | An owner with full rights in a namespace can update its Namespace object and exempt themselves | Require a dedicated cluster-level permission (FR-046) |
| D6 | FR-11 defaults to `Ignore` | Conflicts with G2: an outage admits unverified images | **Default kept**, as design partners were emphatic. Its triggers are narrowed (FR-040, FR-041) and a warning added (FR-044). G2 holds only with `Fail` |
| D7 | FR-3 lists three container types | Image volumes also bring images to nodes | Include image volumes (FR-008) |
| D8 | §8 has one `TrustBundle` in both scopes | A Kubernetes resource has exactly one scope, and `ClusterTrustBundle` is taken | Two kinds (FR-025); the plan chooses the cluster-scoped name |
| D9 | Targets v1.34 | This repository is at v1.38 | Alpha in the release under development when the feature merges |

### Resolved open questions (PRD §13)

- **Warning de-duplication**: yes, per controller; never for audit or metrics (FR-049).
- **Showing digests to users**: on failure or warning, subject to FR-034; on success, audit only.
- **Cache sharding**: not in Alpha. Complete cache keys make it unnecessary for correctness.
- **`TrustBundle` form**: an API object rather than a configuration file, to support self-service. It is assumed to be served whenever the feature is enabled, with no separate installation; the plan decides the mechanism.

### Other assumptions

- `registry.helios.internal/*` covers nested repositories, because PRD Story 1 says "every image under" it. A narrower reading would silently leave images unverified.
- A policy may set a wildcard registry host. Workload authors then influence which registries are contacted, which FR-031 and FR-043 contain.
- Attestations must be signed by the same trust source as the image signature. Separate signers per attestation are out of scope for Alpha.
- Keyless identities are set only on the policy. Teams express their own attestation requirements through parameter values that a policy's expressions read.
- Pod creators can already use pull secrets in their namespace, so using those secrets for verification grants no new access.
- Enforcement is at Pod level. A Deployment with a non-compliant image is accepted; its Pods are rejected.
- Before first enabling the feature, operators check for Namespaces already carrying the skip annotation, since writes were unguarded until then. Documentation will include this step.
- The project constitution is an unfilled template, so `AGENTS.md` and existing Kubernetes conventions govern.

### Dependencies

- Existing admission policy machinery, audit logging, authorization and metrics.
- Registries that support OCI referrers or the cosign tag convention.
- API server network access to the relevant registries and, for keyless, the Sigstore deployment.

### Out of Scope

- Changing Pod specs (N1), vulnerability scanning (N2), signing or key management (N3), and node-side enforcement, including static Pods (N4).
- Re-verifying running Pods when policies, keys or signatures change.
- Replacing or removing the existing `ImagePolicyWebhook` plugin.
