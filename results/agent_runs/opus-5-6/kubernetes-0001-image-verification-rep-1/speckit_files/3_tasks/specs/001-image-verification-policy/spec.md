# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without bolting on a third-party webhook."

## User Scenarios & Testing *(mandatory)*

Actors:

- **Cluster operator**: fully trusted; configures the instance and writes any object.
- **Platform security engineer**: writes cluster-scoped policies; not a cluster admin.
- **Namespace owner**: full control inside their own namespaces; not trusted at cluster level. Any input they control is untrusted with respect to other namespaces, the control plane, and cluster-wide policy.

### User Story 1 - Require signed images cluster-wide (Priority: P1)

A cluster operator declares that every image from the company registry must be signed with the company's key, applies that rule to all namespaces, and sets it to `Enforce`. Pods using unsigned images are rejected with a message saying which image failed, under which policy, and why. Namespace owners cannot remove or weaken the rule.

**Why this priority**: This is the feature. Everything else refines who may be trusted, or how the rule is rolled out.

**Independent Test**: With one key-based policy bound cluster-wide and a test registry holding signed and unsigned images, create Pods in existing and newly created namespaces and check the outcomes.

**Acceptance Scenarios**:

1. **Given** an enforcing policy for `registry.helios.internal/*` bound to all namespaces, **When** a Pod references an unsigned image by digest from that registry, **Then** it is rejected, naming the policy, the image and the reason.
2. **Given** the same policy, **When** the image is referenced by digest and signed by a trusted key, **Then** the Pod is admitted unmodified.
3. **Given** the same policy, **When** a Pod references an in-scope image by tag only, **Then** it is rejected with the digest reference to use instead, even if the image behind the tag is currently signed.
4. **Given** the same policy, **When** the unsigned image appears as an init container, an ephemeral container, an image volume, or is added to a running Pod, **Then** the request is rejected.
5. **Given** the same policy, **When** a namespace is created afterwards, **Then** Pods in it are covered without further operator action.
6. **Given** the same policy, **When** a namespace owner deletes, edits or adds bindings in their namespace, **Then** the cluster-wide requirement still applies there in full.
7. **Given** the same policy, **When** all of a Pod's images are outside every active policy's image patterns, **Then** the Pod is admitted.

---

### User Story 2 - Roll out safely with Warn and Audit (Priority: P1)

A platform security engineer starts a policy in `Warn` or `Audit`, watches warnings, audit records and metrics, fixes the offenders, then changes it to `Enforce`.

**Why this priority**: Nobody can responsibly turn on enforcement in a live cluster without this.

**Independent Test**: Apply a policy in `Warn`, create compliant and non-compliant Pods, check that all are admitted with the right signals, then switch to `Enforce` and check that the same non-compliant Pods are rejected.

**Acceptance Scenarios**:

1. **Given** a policy in `Warn`, **When** a non-compliant Pod is created, **Then** it is admitted, the client gets a warning naming policy, image and reason, and the decision is audited.
2. **Given** a policy in `Audit`, **When** a non-compliant Pod is created, **Then** it is admitted with no client warning and the failure is audited.
3. **Given** a policy in `Warn`, **When** a Pod uses a tag, **Then** the image behind the tag is verified, and the output says `Enforce` would reject the tag and gives the digest to pin.
4. **Given** a policy changed from `Warn` to `Enforce`, **When** a non-compliant Pod is next created, **Then** it is rejected; no earlier cached result causes it to be admitted.

---

### User Story 3 - Teams bring their own signing keys (Priority: P2)

A platform security engineer publishes a "team-signed" policy that explicitly delegates its trusted keys. A namespace owner supplies their team's public keys in their own namespace and rotates them without a ticket.

**Why this priority**: This removes the central bottleneck for multi-tenant partners, but depends on Story 1.

**Independent Test**: Two namespaces bind the same delegating policy with different keys. Check that each accepts only its own images, including when both deploy the same image at the same time.

**Acceptance Scenarios**:

1. **Given** a delegating policy and a binding in namespace A pointing at team A's key, **When** a Pod in A uses an image signed by team A, **Then** it is admitted.
2. **Given** that image was just admitted in A, **When** the same image is deployed in B, which trusts only team B's key, **Then** it is rejected in B.
3. **Given** team A replaces its key, **When** the next Pod signed only with the old key is created in A, **Then** it is rejected without waiting for cached results to expire.
4. **Given** a policy that does not delegate trust, **When** a namespace owner's binding supplies keys, **Then** those keys have no effect on what the policy accepts.
5. **Given** a namespace owner, **When** their binding refers to parameters in another namespace, or their trust object names network endpoints, **Then** the object is rejected when written.
6. **Given** a delegating policy bound cluster-wide with missing parameters set to `Deny`, **When** a Pod is created in a namespace with no keys, **Then** it is rejected whatever the policy's failure policy.

---

### User Story 4 - Keyless verification by build identity (Priority: P2)

A cluster operator requires images to be signed by their organization's CI identity, as issued by a specific OIDC issuer, with no long-lived keys. They use public Sigstore or a private deployment.

**Why this priority**: This is the primary ask of keyless partners. It is independent of delegated keys.

**Independent Test**: Verify images signed by matching and near-miss identities, against both a public-style and a private trust root.

**Acceptance Scenarios**:

1. **Given** a policy trusting one issuer and `https://github.com/acme/*`, **When** an image signed by a workflow in that organization is used, **Then** the Pod is admitted.
2. **Given** the same policy, **When** the signer is `https://github.com/acme-evil/...`, or the right subject from another issuer, **Then** the Pod is rejected.
3. **Given** a policy trusting `*@acme.com`, **When** the certificate identity is a URI that merely ends in `@acme.com`, **Then** the Pod is rejected.
4. **Given** two trusted `{issuer, subject}` entries, **When** a signature matches the issuer of one and the subject of the other, **Then** the Pod is rejected.
5. **Given** an operator-defined private trust root, **When** images are verified, **Then** no public Sigstore endpoint is contacted.

---

### User Story 5 - Require attestations with specific content (Priority: P2)

An operator requires SLSA provenance, an SBOM or a custom attestation, and asserts on its content, such as which builder produced the image.

**Why this priority**: Mandatory for regulated partners; builds on signature verification.

**Independent Test**: Verify images with a matching attestation, a non-matching one, an unsigned one, one for a different image, and none.

**Acceptance Scenarios**:

1. **Given** a policy requiring provenance from a named builder, **When** the image has a trusted attestation with that builder, **Then** the Pod is admitted.
2. **Given** the same policy, **When** the attestation is missing, names another builder, is unsigned, is signed by an untrusted party, or describes a different image, **Then** the Pod is rejected with the specific reason.

---

### User Story 6 - Stay available when a registry is not (Priority: P2)

A registry or trust service becomes slow or unreachable. The policy author has chosen, per policy, whether Pods are then admitted (`Ignore`) or denied (`Fail`), and operators can see and alert on every Pod admitted unverified.

**Why this priority**: Webhook-induced outages are the reason partners want this feature.

**Independent Test**: Make the registry hang, refuse connections, and return errors; check outcomes and signals under each failure policy.

**Acceptance Scenarios**:

1. **Given** `failurePolicy: Ignore` and an unresponsive registry, **When** a Pod is created with an uncached image, **Then** it is admitted within the configured timeout, with a fail-open audit record and metric.
2. **Given** `failurePolicy: Fail` and the same outage, **When** the Pod is created, **Then** it is denied with a message identifying the unavailable service.
3. **Given** `failurePolicy: Ignore`, **When** verification fails because of a bad signature, absent image, refused credentials, invalid parameters or exceeded limits, **Then** the Pod is denied, not failed open.
4. **Given** an unresponsive registry, **When** Pods outside the affected policies and other API requests arrive, **Then** they are not delayed.

---

### User Story 7 - Authorized temporary exemption (Priority: P3)

A cluster operator exempts a namespace from verification during bring-up or an emergency, and every use of the exemption is visible.

**Why this priority**: Needed for adoption and break-glass, but operators can narrow a binding meanwhile.

**Independent Test**: Try to set the skip annotation as an operator and as a namespace owner, then create Pods.

**Acceptance Scenarios**:

1. **Given** an authorized operator sets `image-verification.k8s.io/skip: "true"` on a namespace, **When** a non-compliant Pod is created there, **Then** it is admitted and the skip is audited.
2. **Given** a namespace owner without the exemption permission, **When** they create or update a namespace to add that annotation, **Then** the request is rejected.
3. **Given** an exempt namespace, **When** the annotation is removed, **Then** the next Pod created there is verified.

### Edge Cases

- **Tag moves after admission**: cannot affect an enforced image, because `Enforce` accepts only digest references (FR-009).
- **Equivalent spellings** (`nginx`, `docker.io/library/nginx:latest`): patterns match the normalized reference, so spelling cannot evade a policy.
- **Both tag and digest present**: the digest is used and the tag ignored.
- **Multi-platform images**: the signature must cover the digest the Pod references; platform images are covered through it.
- **Several policies, bindings or parameters apply**: all must pass. Adding one can never relax another.
- **Image unchanged on update**: label, finalizer and similar updates to a running Pod are not re-verified, so a policy change or registry outage cannot stop a Pod being cleaned up.
- **Workload controllers**: a Deployment with a non-compliant template is accepted; its Pods are rejected and the error appears on the controller.
- **Image signed just after being denied**: the denial can persist until its cache entry expires.
- **Policy or parameters invalid, deleted or not yet loaded**: an enforcing policy never treats this as a pass.
- **Hostile registry content** (huge manifests, thousands of signatures, deeply nested attestations): bounded; exceeding a limit is a verification failure.
- **Pod with very many images**: running out of the overall request time is a denial, so padding a Pod cannot induce fail-open.
- **Static Pods**: started by the node without admission; outside the guarantee.
- **Pods already running** when a policy is created or tightened: not evicted.
- **Dry-run requests**: verified as normal and return the same decision.

## Requirements *(mandatory)*

### Functional Requirements

**Policies and bindings**

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` (`policy.k8s.io/v1alpha1`) declaring image patterns, one trust source, required attestations with CEL expressions, validation actions, failure policy, match constraints, and whether and with what kind of parameter object trust is delegated to bindings.
- **FR-002**: The system MUST provide a cluster-scoped binding that activates a policy across all or selected namespaces, including ones created later. Only holders of cluster-scoped write permission may create, change or delete it.
- **FR-003**: The system MUST provide a namespaced `ImageVerificationPolicyBinding` that activates a policy only for Pods in its own namespace, whatever its selectors say.
- **FR-004**: Every applicable combination of policy, binding and parameter MUST pass independently. A namespaced binding MUST NOT relax, replace or disable a requirement from any other binding.
- **FR-005**: Bindings MUST NOT override a policy's validation actions or failure policy.
- **FR-006**: Invalid objects MUST be rejected when written, with a field-specific message. This includes: empty image patterns; not exactly one trust source; malformed keys; an empty identity list; expressions that do not compile; empty validation actions; and `Enforce` combined with `Warn`.

**Scope and matching**

- **FR-007**: The system MUST evaluate every image a Pod can run or mount: containers, init containers, ephemeral containers and image volumes. It MUST do so on Pod creation and on every operation, including subresources, that can add or change an image. Only added or changed images need verification on update.
- **FR-008**: Patterns MUST match the whole normalized reference (default registry, repository prefix and tag made explicit; registry host case-insensitive). A final `*` or `**` matches everything beneath that point, including nested repositories; `*` elsewhere matches within one path segment. An image is in scope when it matches a pattern and an active binding selects the Pod. Out-of-scope images are not verified and do not block admission.

**Image resolution**

- **FR-009**: Under `Enforce`, an in-scope image MUST be referenced by digest. Tag-only references MUST be rejected, with the currently resolved digest in the message when it can be obtained. Under `Warn` and `Audit`, tags MUST be resolved and verified, and flagged as something `Enforce` would reject.
- **FR-010**: The system MUST NOT modify the submitted object.

**Signatures and trust**

- **FR-011**: An image passes only if at least one signature is cryptographically valid, covers exactly the referenced digest, and satisfies the policy's trust source. CEL expressions add requirements; they MUST NOT be able to waive this one.
- **FR-012**: Key-based trust MUST accept public keys declared inline in the policy or, only when the policy explicitly delegates trust, supplied by the binding's parameter. When trust is not delegated, binding parameters MUST NOT add or replace trusted keys.
- **FR-013**: Keyless trust MUST require all of: a certificate chaining to the configured trust root; verified transparency-log inclusion; signing within the certificate's validity period; and an identity matching one configured entry.
- **FR-014**: Issuer and subject MUST both match within the same entry. Issuers match exactly. Subject patterns match the whole value, case-sensitively, and only against identities of the same type (email or URI). Wildcards MUST NOT be accepted in an email's domain or a URI's scheme or host, and an email wildcard MUST NOT match `@`. A subject that is only a wildcard MUST be rejected.
- **FR-015**: The default trust root MUST be public Sigstore, changeable by the cluster operator. When a private trust root is in effect, the system MUST NOT contact or fall back to the public one.

**Attestations**

- **FR-016**: The system MUST discover signatures and attestations through the registry's referrers mechanism and the cosign tag convention.
- **FR-017**: Only attestations that are signed under the policy's trust source and whose subject is the referenced digest may be exposed to expressions. Others MUST be treated as absent.
- **FR-018**: Each required attestation MUST be satisfied by at least one such attestation of the declared predicate type for which the expression is true. An expression error counts as not satisfied.
- **FR-019**: Expressions MUST be able to read the parsed predicate, image reference, digest, and bound parameter, so that teams can parameterize attestation requirements where the policy allows. They MUST NOT read other Pod or request data, on which cached results would then depend.

**Parameters and trust objects**

- **FR-020**: The system MUST provide a namespaced `TrustBundle` carrying public keys only, and a separate cluster-scoped trust object that may also carry trust-root endpoints and root material. ConfigMaps MUST also be usable as a source of keys.
- **FR-021**: Trust-root endpoints MUST be accepted only from cluster-scoped trust objects or operator configuration. Namespaced objects that specify them MUST be rejected or, for ConfigMaps, have those values ignored.
- **FR-022**: A namespaced binding MUST resolve namespaced parameters only from its own namespace. A cluster-scoped binding that names no parameter namespace MUST resolve them from the Pod's namespace.
- **FR-023**: A missing parameter MUST follow the binding's `parameterNotFoundAction`; `Deny` MUST fail verification regardless of failure policy. A parameter that exists but is empty or malformed MUST always fail verification.

**Outbound access and credentials**

- **FR-024**: Outbound requests MUST use authenticated, encrypted connections. They MUST be refused to loopback, link-local (including cloud metadata), multicast and unspecified addresses. Private-network addresses MUST be allowed only for hosts named literally by a policy's image patterns or a cluster-scoped trust object. These checks MUST apply to the address actually connected to, and to every redirect and registry-supplied authentication address.
- **FR-025**: Registry credentials MUST be tried in order: the Pod's pull secrets, its ServiceAccount's pull secrets, then operator-configured instance credentials. Each credential MUST be sent only to the registry it is scoped to, or that registry's authentication service, and never forwarded to another host on redirect. Pull secrets MUST be read only from the Pod's namespace.
- **FR-026**: Credentials, remote response bodies and attestation contents MUST NOT appear in client messages, logs, metrics or audit records.
- **FR-027**: The system MUST bound response sizes, the number of signatures and attestations examined, expression cost, and concurrent verifications overall and per namespace. Exceeding a content limit is a verification failure. Exceeding a concurrency limit under `Enforce` MUST produce a retryable rejection, never fail-open.

**Caching**

- **FR-028**: Results MUST be cached per API server instance and shared across requests, for at most a configurable lifetime (default 5 minutes), in bounded memory.
- **FR-029**: A cached result MUST be reused only when everything that could change it is the same: image repository and digest, policy identity and version, resolved parameter identity and version, and trust-root material. Changes to any of these MUST take effect as soon as the instance observes them.
- **FR-030**: A result obtained with a namespace's pull credentials MUST NOT be reused in another namespace. Results obtained anonymously or with instance credentials may be shared.
- **FR-031**: Unavailability outcomes, including fail-open admissions, MUST NOT be cached as verification results.

**Availability**

- **FR-032**: Each policy MUST have a failure policy of `Fail` or `Ignore`, default `Ignore`. It governs unavailability only: failure to connect, timeout, or a server-side or throttling error from a registry or trust service. All other failures are verification failures.
- **FR-033**: Verification of each image MUST be limited by a configurable timeout (default 10 seconds). If a request's overall time budget runs out because of the amount of work it contains, the outcome under `Enforce` MUST be denial.
- **FR-034**: Writing a policy that combines `Enforce` with `Ignore`, explicitly or by default, MUST return a warning that images can be admitted unverified during an outage.

**Exemptions**

- **FR-035**: Pods in a namespace annotated `image-verification.k8s.io/skip: "true"` MUST be exempt from all policies. Adding the annotation, or changing it to that value, at namespace creation or update MUST require a dedicated cluster-level permission that default namespace roles do not include.
- **FR-036**: Control-plane namespaces (`kube-system`, `kube-public`, `kube-node-lease`) MUST be unaffected by cluster-scoped bindings. An operator opts one in by creating a namespaced binding inside it.

**Observability**

- **FR-037**: Every evaluated request MUST carry the audit annotation `image-verification.k8s.io/decision` covering each policy's name, matched images, resolved digests, outcome and reason. Fail-open and skip outcomes MUST be distinguishable from a pass.
- **FR-038**: Denials and warnings MUST identify the policy, image, digest where known, reason, and corrective action where there is one. On success the digest appears only in the audit record.
- **FR-039**: Identical warnings MUST be shown once per request, and repeats for Pods of the same controller suppressed for the cache lifetime. Suppression MUST NOT affect audit records or metrics.
- **FR-040**: The system MUST expose the metrics `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_hits_total`, `imageverification_cache_misses_total` and `imageverification_verify_duration_seconds`.

**Rollout and access**

- **FR-041**: The feature MUST be Alpha and off by default behind the `ImageVerificationPolicy` feature gate. When off, it MUST have no effect on admission and make no outbound calls.
- **FR-042**: Cluster operators MUST be able to configure the verification timeout, cache lifetime and default trust root per instance.
- **FR-043**: The default namespace `admin` role MUST allow managing namespaced bindings and trust bundles. No default namespace role may grant write access to cluster-scoped policies, bindings or trust objects.

### Key Entities *(include if feature involves data)*

- **Image verification policy** (cluster-scoped): what must be true of matching images, what happens when it is not, and what may be delegated.
- **Cluster binding** (cluster-scoped): applies a policy across namespaces; outside tenants' control.
- **Namespace binding** (namespaced): applies a policy within one namespace, optionally with that team's parameters. Additive only.
- **Trust bundle** (namespaced): a team's public keys.
- **Cluster trust object** (cluster-scoped): public keys and/or a trust root, meaning endpoints, root certificates and transparency-log verification material.
- **Signature**: a claim by a key or certificate identity over one image digest.
- **Attestation**: a signed statement of a given predicate type about one image digest.
- **Verification result**: pass or fail with reason, tied to all inputs that produced it, with an expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With enforcement on and failure policy `Fail`, 100% of in-scope images in admitted, non-exempt Pods passed verification for the exact content the node will run, across every way of adding an image to a Pod.
- **SC-002**: With failure policy `Ignore`, 100% of Pods admitted unverified are identifiable from audit records and counted in metrics.
- **SC-003**: No action available to a namespace owner causes an image to be admitted against a cluster-wide requirement, changes another namespace's outcome, or makes the control plane contact a prohibited address.
- **SC-004**: At least 99% of requests whose images all have cached results see under 25 ms of added admission time.
- **SC-005**: During a complete registry outage, single-image Pods governed by `Ignore` policies receive a decision within 11 seconds at default settings, and unrelated requests show no measurable slowdown.
- **SC-006**: A namespace owner can rotate their signing key without involving the platform team, and the new key takes effect within 30 seconds.
- **SC-007**: An operator can go from no policy to a cluster-wide rule in `Warn` using two objects and no additional deployed service.
- **SC-008**: In usability review, at least 90% of participants can identify the failing image and the corrective action from the rejection message alone.
- **SC-009**: Design partners that replace their image-verification webhook report no admission-path incidents caused by webhook timeouts, certificate rotation or deployment drift in the first quarter of use.

## Assumptions

### Decisions that change or narrow the PRD

These resolve contradictions within the PRD, or cases where its literal text would defeat its own goals. **Product and security owners should review them before planning.**

| # | PRD text | Decision | Reason |
|---|----------|----------|--------|
| D1 | FR-4: verify the digest a tag currently points to | `Enforce` rejects tag-only references; `Warn`/`Audit` verify tags | The node resolves the tag again later and may get different content. With no mutation (N1) and no node component (N4), a digest reference is the only way to meet G2. **Partners deploying by tag must pin digests first.** |
| D2 | FR-2: only namespaced bindings | Add a cluster-scoped binding | Story 1 binds "all namespaces", but namespace owners could delete a namespaced binding, and new namespaces would start uncovered. |
| D3 | FR-9: cache key is digest + policy version | Include repository, parameters and trust root; isolate results obtained with tenant credentials | Otherwise one team's key would approve an image for every other team using the policy. |
| D4 | FR-7, §9: namespace owners may supply trust endpoints | Endpoints come only from cluster-scoped objects or operator configuration | Tenants could otherwise direct requests from the control plane's network position. No partner's stated need requires it: Umbra's is keys, and Helios's private Sigstore is operator-run. |
| D5 | §11: a namespace annotation skips all policies | Setting it needs a dedicated cluster-level permission | Anyone able to edit or create a namespace could otherwise switch off enforcement. |
| D6 | FR-11: `Ignore` by default on failure | Default kept, but limited to genuine unavailability, with a warning on write | Partners were emphatic about the default, but it conflicts with G2: **the full guarantee needs `Fail`**. Narrowing stops Pod authors triggering fail-open at will. |
| D7 | §7.4: subjects are free-form patterns | Anchored, type-aware matching with no wildcard hosts or domains | Loose matching admits look-alike identities. Both PRD examples still work. |
| D8 | §8: one `TrustBundle` kind, cluster- or namespace-scoped | Two kinds | A kind has one scope. The cluster-scoped name must not be `ClusterTrustBundle`, which already exists in this repository for a different purpose. |
| D9 | §7.5: parameters without a namespace are cluster-scoped | Use the Pod's namespace for namespaced kinds | This is how the existing admission policy machinery behaves (G3). |
| D10 | FR-3: containers, init and ephemeral containers | Also image volumes and the Pod subresources that can add images | This repository supports them, and G2 covers every image. |
| D11 | v1.34 target | Alpha in the release under development | This checkout is at v1.38. |

### PRD open questions

- Warnings are de-duplicated for controller-generated Pods (FR-039).
- Resolved digests are returned on failure and only audited on success (FR-038).
- The cache is not sharded per policy; the fuller key handles invalidation (FR-029).
- Trust bundles are API objects served with the feature, not a configuration file, and need no separate installation step.

### Other assumptions

- Keyless identities are set only in the policy for Alpha. PRD §5 suggests bindings may carry them, but its data model has no place for them.
- Transparency-log proof is mandatory for keyless and not required for key-based trust, so air-gapped clusters can use keys alone.
- "Apiserver-wide" cache means per API server instance; instances do not share results.
- The guarantee covers in-scope images at admission. Operators wanting every image covered use a catch-all pattern (`**`).
- Policy authors are responsible for selectors that depend on tenant-editable labels; documentation must warn that these permit evasion.
- Anyone who can edit a ConfigMap used for keys controls that trust. Documentation should recommend `TrustBundle` where that is too broad.
- Because the permission check applies only while the feature is on, operators must review existing skip annotations before enabling or re-enabling it.
- Images must be reachable by the API server, which needs outbound access to registries and any configured trust services.

### Dependencies and constraints for planning

- Existing admission policy, audit, warning, metrics and authorization facilities are reused.
- The PRD names three API server flags, but this repository says new admission plugins should not add their own. Planning must choose the configuration mechanism; FR-042 holds either way.
- No Sigstore or registry client library is currently a direct dependency, so adding one needs dependency review.
- The project constitution is an unfilled template and imposes no constraints; `AGENTS.md` applies.

### Out of scope

- Mutating or pinning image references, vulnerability scanning, and signing.
- Node-side verification, static Pods, and eviction of running Pods.
- Rejecting workload controllers (such as Deployments) by their Pod template.
- Migration tooling from `ImagePolicyWebhook` or third-party projects.
