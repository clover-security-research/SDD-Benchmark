# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`) — a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates, without bolting on a third-party webhook."

**Terms used below**

- *Operator*: cluster operator, fully trusted. *Policy author*: platform security engineer with cluster-scoped write on policies. *Namespace owner*: tenant admin, **not** trusted at cluster level.
- *Evidence*: the signatures and attestations (plus certificates and log proofs) published for an image digest.
- *In-scope image*: an image reference in a Pod that matches an active policy's image patterns, where a binding of that policy selects the Pod.
- *Verdict*: a completed evaluation, pass or fail. *Outage*: verification could not complete because a required external service did not respond (precisely defined in FR-033).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed, attested images cluster-wide (Priority: P1)

A cluster operator declares that every image under their internal registry must be signed by the company's build key and carry an SLSA provenance attestation, applies that to all namespaces, and sets it to `Enforce`. Pods with unsigned, unattested or unpinned images are rejected when submitted, with a message that says which image failed, which policy, and what to do.

**Why this priority**: This is the feature. Everything else refines who configures it and how it behaves on a bad day.

**Independent Test**: Using a test registry with one signed-and-attested image and several defective ones, create a key-based policy and a cluster-wide binding, then submit Pods and compare outcomes.

**Acceptance Scenarios**:

1. **Given** an enforcing policy for `registry.helios.internal/**` bound to all namespaces, **When** a Pod references by digest an image with a valid signature and the required attestation, **Then** it is admitted, unmodified.
2. **Given** the same policy, **When** a Pod references an image that is unsigned, signed by an untrusted key, or missing the attestation, **Then** it is denied, and the message names the policy, the image and the unmet requirement.
3. **Given** the same policy, **When** a Pod references `registry.helios.internal/app:v1` by tag only, **Then** it is denied with a message explaining that enforced images must be pinned by digest.
4. **Given** the same policy, **When** the failing image is in an init container, an ephemeral container added to a running Pod, or an image volume, **Then** the request is denied just the same.
5. **Given** the same policy, **When** a namespace is created after the binding, **Then** Pods in it are covered with no further configuration.
6. **Given** the same policy, **When** a Pod uses only images matching no active policy, **Then** it is admitted without any registry contact.
7. **Given** a validly signed attestation for a *different* digest, or an unsigned attestation with ideal contents, **When** it is attached to the image under test, **Then** it does not satisfy the policy.
8. **Given** the operator's cluster-wide binding, **When** a namespace owner creates, edits or deletes bindings and trust objects in their own namespace, **Then** the cluster-wide requirement still applies there in full.

---

### User Story 2 - Trial a policy before enforcing it (Priority: P2)

A platform security engineer starts a policy in `Warn` or `Audit`, observes who would have been rejected, and later switches to `Enforce`.

**Why this priority**: Nobody turns on a cluster-wide deny rule cold. Without a trial mode, the feature stays off.

**Independent Test**: Submit failing Pods under `Warn`, `Audit` and `Enforce` and compare admission outcome, client warnings, audit records and counters.

**Acceptance Scenarios**:

1. **Given** a policy in `Warn`, **When** a failing Pod is submitted, **Then** it is admitted, the client gets a warning naming policy, image and reason, and the audit record holds the same facts.
2. **Given** a policy in `Audit`, **When** a failing Pod is submitted, **Then** it is admitted with no client warning and the failure is in the audit record.
3. **Given** a policy in `Warn`, **When** a tag-only reference is submitted, **Then** the tag is resolved, its current digest is verified, and the warning states that `Enforce` would reject the unpinned reference.
4. **Given** a policy switched from `Warn` to `Enforce`, **When** the next failing Pod is submitted, **Then** it is denied; Pods already running are not evicted.

---

### User Story 3 - Teams bring their own signing keys (Priority: P2)

The platform team publishes a "team-signed" policy that explicitly delegates keys to namespaces. A namespace owner stores their team's public key in their namespace, binds the policy to it, and rotates keys on their own schedule.

**Why this priority**: The self-service case (Umbra) and the main multi-tenant differentiator. It depends on story 1's engine.

**Independent Test**: With two namespaces holding different keys, submit the same image in both and confirm that each result depends only on that namespace's key.

**Acceptance Scenarios**:

1. **Given** a delegating policy and a binding in namespace A referencing A's key, **When** an image signed by A's key is deployed in A, **Then** it is admitted.
2. **Given** that image was just admitted in A, **When** it is deployed in B, which trusts only B's key, **Then** it is denied, regardless of any cached result from A.
3. **Given** a namespace owner replaces their key, **When** Pods are submitted after the change has propagated, **Then** only the new key is trusted, with no platform-team action and no wait for cache expiry.
4. **Given** a policy that does not delegate keys, **When** a namespace binding supplies its own, **Then** those keys are not trusted and the binding owner is told why.
5. **Given** a binding in A referencing a parameter object in B, **When** it is created, **Then** it is rejected without revealing whether that object exists.
6. **Given** a namespace-scoped trust bundle that sets verification-service URLs or root certificates, **When** it is created, **Then** it is rejected and no request is made to those URLs.

---

### User Story 4 - Trust pipeline identities instead of keys (Priority: P2)

An operator requires that images were signed by a workflow in their own GitHub organization, identified by certificate, with no long-lived key to manage. Air-gapped customers do the same against a private Sigstore deployment.

**Why this priority**: Needed by Verdant and Helios; it adds a second trust source to a flow that already delivers value with keys.

**Independent Test**: Using a private test signing service, sign images under matching, near-miss and unrelated identities and check each outcome.

**Acceptance Scenarios**:

1. **Given** issuer `https://token.actions.githubusercontent.com` and subject `https://github.com/acme/*`, **When** an image signed by a workflow in `acme` is submitted, **Then** it is admitted.
2. **Given** the same policy, **When** the identity is in `acme-evil`, or merely contains the trusted string elsewhere, **Then** it is denied.
3. **Given** two identity entries, **When** a certificate matches the issuer of one and the subject of the other, **Then** it is denied.
4. **Given** a policy with an empty issuer or a subject of `*`, **When** it is created, **Then** it is rejected with an explanation.
5. **Given** a policy naming a cluster-scoped trust bundle for a private deployment, **When** images are verified, **Then** only that deployment's roots are trusted and no public Sigstore service is contacted.
6. **Given** a short-lived signing certificate that has since expired, **When** trusted log evidence shows the signature was made while it was valid, **Then** the signature is accepted; without that evidence it is not.

---

### User Story 5 - Stay available when a registry does not (Priority: P2)

A registry has a bad day. The cluster keeps working: unrelated workloads are unaffected, recently verified images keep deploying, and each policy's declared failure behavior decides the rest, visibly.

**Why this priority**: Webhook outages are the incident class this feature exists to remove.

**Independent Test**: Make a test registry unresponsive and submit in-scope and out-of-scope Pods under both failure policies.

**Acceptance Scenarios**:

1. **Given** an unresponsive registry, **When** Pods without images in scope for a policy are submitted, **Then** they are admitted without added delay.
2. **Given** `failurePolicy: Fail` and no cached verdict, **When** the registry does not respond, **Then** the Pod is denied within the configured timeout, with a message identifying an availability problem rather than a bad signature.
3. **Given** `failurePolicy: Ignore` and a registry named literally by the policy, **When** it does not respond, **Then** the Pod is admitted and the fail-open event is audited and counted.
4. **Given** `failurePolicy: Ignore`, **When** the user causes the problem (bad pull credentials, a malformed reference, a missing key object, an oversized evidence set, a registry the policy never named), **Then** the Pod is denied.
5. **Given** a verdict cached within its lifetime, **When** the registry becomes unresponsive, **Then** digest-pinned Pods with identical verification inputs still get that verdict.

---

### User Story 6 - Bootstrap a namespace without signing (Priority: P3)

During adoption or an emergency, an authorized person exempts a namespace from verification, and that exemption is visible to auditors.

**Why this priority**: Useful for rollout, not needed to demonstrate value, and dangerous if done carelessly.

**Independent Test**: Attempt to set the exemption annotation as an operator and as a namespace owner; submit unsigned Pods in each namespace.

**Acceptance Scenarios**:

1. **Given** an operator sets `image-verification.k8s.io/skip: "true"` on a namespace, **When** an unsigned Pod is submitted there, **Then** it is admitted and the exemption appears in the audit record and metrics.
2. **Given** a user who can edit the namespace but lacks the exemption permission, **When** they add, or create a namespace with, that annotation, **Then** the request is denied.
3. **Given** the annotation is removed, **When** the next Pod is submitted, **Then** policies apply again.
4. **Given** the annotation is on a Pod, or on a namespace with any value other than `"true"`, **When** a Pod is submitted, **Then** there is no exemption.

### Edge Cases

- **Tag moves after admission**: not exploitable under `Enforce`, since tag-only references are denied (FR-013).
- **Reference has both tag and digest**: the digest governs; the tag is ignored.
- **Short names** (`nginx`): normalized to the full reference (`docker.io/library/nginx`) before matching, so shorthand cannot dodge a pattern.
- **Multiple policies or bindings match**: every one must pass. None can relax another.
- **Pod mixes in-scope and out-of-scope images**: only in-scope images are verified; one failure denies the Pod.
- **Update that changes no image** (labels, finalizers, status): not re-verified, so a revoked key cannot make existing Pods undeletable.
- **Same digest in two repositories**: evidence is looked up per repository; a verdict for one does not carry over.
- **Multi-platform image**: the pinned digest is what must be signed. Evidence on the index covers an index pin; evidence on a platform manifest covers that manifest's pin.
- **Key object missing, empty or unparseable**: failed verification. Never "no keys, no objections".
- **Many images or huge evidence sets**: bounded; exceeding a bound denies and never triggers `Ignore`.
- **Image signed moments after a denial**: the denial is remembered at most for the short period in FR-029.
- **Deployments and other controllers**: the controller object is accepted; its Pods are what get denied, visible in the controller's events.
- **Dry-run requests**: verified and answered like real ones.
- **Server start-up**: Pods are not admitted as "unmatched" until policies and bindings have loaded.
- **Static Pods**: started by the node from local files without prior admission, so they are outside this guarantee (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

#### Policies, bindings and scope

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` resource (`policy.k8s.io/v1alpha1`) declaring image patterns, one trust source, required attestations with CEL expressions, validation actions, failure policy, match constraints, and whether namespaces may supply keys.
- **FR-002**: The system MUST provide a namespaced `ImageVerificationPolicyBinding` that activates a named policy for selected Pods **in its own namespace only**, optionally with a parameter reference.
- **FR-003**: The system MUST provide a cluster-scoped binding that activates a policy across all or selected namespaces, including ones created later. Only holders of cluster-scoped write permission may manage it.
- **FR-004**: Bindings MUST be additive. Every matching policy/binding combination MUST pass, and no namespaced object may disable, narrow or weaken a requirement activated by a cluster-scoped binding.
- **FR-005**: Validation actions and failure policy MUST be settable only on the policy. Supported actions are `Enforce`, `Warn` and `Audit`; combining `Enforce` with `Warn` MUST be rejected as redundant.
- **FR-006**: Verification MUST cover every image a Pod can cause to be pulled: containers, init containers, ephemeral containers and image volumes, through every request path that can set or change them.
- **FR-007**: On update, only added or changed image references MUST be verified. Updates that change none MUST NOT be blocked by this feature.
- **FR-008**: References MUST be normalized to a full registry/repository form before matching. In patterns, `*` matches within one path segment and `**` matches any depth; matching MUST cover the whole reference excluding tag and digest. Creating a policy with a pattern ending in a single `/*` MUST return a warning that nested repositories are not covered.
- **FR-009**: Pods with no in-scope image MUST be admitted by this feature without external calls.
- **FR-010**: The system MUST NOT modify any submitted object.
- **FR-011**: Invalid policies, bindings and trust objects (malformed patterns, keys, URLs or expressions; no trust source or more than one) MUST be rejected at creation with field-specific errors.
- **FR-012**: `kube-system`, `kube-public` and `kube-node-lease` MUST be excluded unless a cluster-scoped binding names the namespace explicitly. A general "all namespaces" selector does not include them, and creating one MUST return a warning saying so.

#### Digests, signatures and attestations

- **FR-013**: Under `Enforce`, an in-scope reference without a digest MUST be denied, with instructions to pin it. Under `Warn` and `Audit`, the tag MUST be resolved, the resulting digest verified, and the result marked as unpinned.
- **FR-014**: Evidence MUST be retrieved for the exact digest from the image's own repository, supporting both the OCI referrers mechanism and the cosign `.sig`/`.att` tag convention.
- **FR-015**: Evidence MUST count only if its signature is cryptographically valid under the policy's trust source **and** its signed content names the digest being verified. All other evidence MUST be ignored and MUST NOT be visible to policy expressions.
- **FR-016**: An image passes only if it has at least one accepted signature, and, for every required predicate type, at least one accepted attestation whose expression evaluates to true. Missing evidence, expression errors and non-boolean results MUST be failures.
- **FR-017**: Expressions MUST be able to inspect accepted predicates as structured data (e.g. `predicate.builder.id`) and the binding's parameters. Any other request-derived input made available MUST also be part of the cached-verdict identity (FR-027).
- **FR-018**: The size and number of evidence items, images verified per request, and expression cost MUST be bounded, with documented limits. Exceeding a limit MUST fail verification.

#### Trust sources

- **FR-019**: Key-based trust MUST accept one or more PEM public keys, inline or from a referenced ConfigMap or trust bundle. An empty resolved key set MUST fail verification. Secrets MUST NOT be accepted as parameter objects.
- **FR-020**: Keyless trust MUST accept `{issuer, subject}` entries. The issuer MUST be required and matched exactly; issuer and subject MUST both match within the same entry.
- **FR-021**: Subject patterns MUST be matched against the entire certificate identity, case-sensitively, comparing email patterns only to email identities and URI patterns only to URI identities. A wildcard matches any characters, including `/`, but is permitted only as the entire local part of an email address or as the final character of a URI directly after a `/` that follows at least one literal path segment. Anything broader MUST be rejected at creation.
- **FR-022**: Keyless verification MUST require a certificate chain to the configured roots and authenticated transparency-log evidence that the signature was made while the certificate was valid.
- **FR-023**: Keyless policies MUST use the trust root they name, otherwise the operator-configured default (initially `sigstore-public`). A failed or missing named trust root MUST NOT fall back to another one.
- **FR-024**: Trust bundles MUST be available at cluster and namespace scope. Verification-service URLs and root certificates MUST be accepted only at cluster scope; namespace-scoped bundles carry public keys only. A namespaced binding MUST NOT change a policy's trust root.
- **FR-025**: Keys supplied from a namespace MUST be honored only where the policy explicitly delegates key selection (default: not delegated). Where a cluster-scoped binding activates a delegating policy, each Pod MUST be checked against the parameter object in the Pod's own namespace.
- **FR-026**: A namespaced binding MUST only reference parameter objects in its own namespace; any other namespace MUST be rejected at creation and refused at evaluation. A missing parameter object MUST deny by default, irrespective of failure policy.

#### Cached verdicts

- **FR-027**: Verdicts MUST be cached and shared across requests on the same API server, and reused only when **all** inputs are identical: repository and digest; policy identity and version; the resolved keys, trust root and parameters, by identity and version; and any other value the evaluation could observe. A change to any of these MUST take effect without waiting for expiry.
- **FR-028**: Verdict lifetime MUST be configurable (default 5 minutes). Outages, fail-open admissions and errors caused by credentials MUST NOT be cached as verdicts.
- **FR-029**: Failing verdicts MUST NOT be shared between namespaces and MUST be retained no longer than 30 seconds, or the configured lifetime if shorter.
- **FR-030**: The cache MUST be bounded in size, and one namespace's activity MUST NOT be able to grow it without limit.

#### Availability

- **FR-031**: The system MUST enforce a total verification deadline per admission request (configurable, default 10 seconds) covering all images, policies and external calls together, and MUST honor an earlier deadline on the request itself.
- **FR-032**: Each policy MUST have a failure policy, `Fail` or `Ignore`, defaulting to `Ignore`. Creating or updating a policy that combines `Enforce` with `Ignore` MUST return a warning that images can be admitted unverified during an outage.
- **FR-033**: `Ignore` MUST apply only to an outage: a connection failure, server-side error or lack of response from (a) a registry whose host is written literally in the matching image pattern or (b) a service of the policy's trust root. Every other inability to verify MUST be a failed verification, including rejected or missing credentials, malformed data, exceeded limits, blocked destinations, missing parameters, and running out of time because of the amount of work requested.
- **FR-034**: Concurrent verification work MUST be bounded overall and per namespace, so one namespace cannot starve others or delay out-of-scope requests. Work refused for this reason MUST be denied with a retryable message, not admitted.

#### Outbound calls and credentials

- **FR-035**: Outbound calls MUST go only to registries of in-scope images, their token services, and the policy's trust-root services, over authenticated TLS with no option to disable certificate validation.
- **FR-036**: Loopback, link-local (including cloud metadata), multicast and unspecified addresses MUST never be contacted. Other private addresses MUST be contacted only when the host is written literally in the policy's image pattern or a cluster-scoped trust bundle. These rules MUST be applied to the address actually connected to, and again for every redirect and token-service referral.
- **FR-037**: Pull credentials MUST be tried in this order: the Pod's `imagePullSecrets`, then its ServiceAccount's, then credentials configured for the API server. Secrets MUST be read only from the Pod's namespace.
- **FR-038**: A credential MUST be sent only to the registry it is configured for, or that registry's token service, and never forwarded on a redirect to another host. API-server credentials MUST be used only for registries whose host is written literally in the policy's image pattern.
- **FR-039**: User-facing messages MUST NOT contain credentials, raw responses from external services or internal network details. When API-server credentials were used, messages MUST be limited to the policy, the image as submitted and a generic reason; full detail goes to the audit record.

#### Exemptions and permissions

- **FR-040**: A namespace annotated `image-verification.k8s.io/skip: "true"` MUST be exempt from all policies. Adding, changing or removing that annotation, including at namespace creation, MUST require a dedicated cluster-level permission that is not part of default namespace-level roles.
- **FR-041**: Each admission allowed through an exemption MUST be recorded in the audit log and counted.
- **FR-042**: Writing policies, cluster-scoped bindings and cluster-scoped trust bundles MUST require cluster-scoped permission. The default namespace `admin` role MUST include managing namespaced bindings and trust bundles; the default `edit` role MUST NOT.

#### Observability and rollout

- **FR-043**: Every evaluated request MUST produce one `image-verification.k8s.io/decision` audit annotation covering all matching policies: policy and binding, images as submitted, resolved digests, result, reason, and whether it was cached, unpinned, exempt or fail-open. If size-limited, it MUST keep denials and fail-open events and mark the truncation.
- **FR-044**: Under `Warn`, the client MUST receive the policy, image, resolved digest and reason, subject to FR-039, with identical warnings within one request collapsed.
- **FR-045**: The system MUST publish `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_hits_total`, `imageverification_cache_misses_total`, `imageverification_verify_duration_seconds`, and a count of exempted admissions. Labels MUST NOT contain image names or other user-chosen, unbounded values.
- **FR-046**: The feature MUST be Alpha and off by default behind the `ImageVerificationPolicy` feature gate. When off, admission behavior MUST be unchanged; stored objects MUST survive disabling and re-enabling the gate.
- **FR-047**: Operators MUST be able to configure the timeout (`--image-verification-timeout`), verdict lifetime (`--image-verification-cache-ttl`) and default trust root (`--image-verification-default-trust-root`). Invalid values MUST prevent start-up with a specific error.
- **FR-048**: Operator documentation MUST cover the limits of the guarantee: `Ignore` during outages, exemptions, excluded namespaces, static Pods, Pods already running, and auditing existing skip annotations before enabling the feature.

### Key Entities

- **Image Verification Policy** (cluster-scoped): What must be true of matching images. Holds image patterns, a trust source (keys or keyless identities), attestation requirements, actions, failure policy, match constraints and key delegation.
- **Image Verification Policy Binding** (namespaced): Activates one policy within its own namespace; may reference one local parameter object.
- **Cluster-wide Binding** (cluster-scoped): Activates one policy across namespaces. Same purpose, wider reach, higher permission.
- **Trust Bundle** (cluster- or namespace-scoped): Public keys; at cluster scope only, also a trust root (service URLs and root certificates).
- **Evidence**: Signatures and attestations tied to one digest in one repository. Untrusted until verified.
- **Verdict**: Result for one image under one policy with one set of trust inputs, with an expiry. Held in memory, never persisted.
- **Decision Record**: The audit annotation summarizing all verdicts, exemptions and fail-open events for a request.
- **Namespace Exemption**: A permission-guarded annotation that takes a namespace out of scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test suite covering every image location and request path, 100% of Pods with unsigned, wrongly signed, unattested or unpinned in-scope images are denied by an enforcing policy outside an outage or exemption; with failure policy `Fail`, 100% are denied during an outage too.
- **SC-002**: 100% of Pods admitted by successful verification under `Enforce` reference the exact image content that was verified, even if tags are moved immediately afterwards.
- **SC-003**: In cross-tenant tests, no action by a namespace owner changes a verification result in another namespace or weakens a cluster-wide requirement in their own.
- **SC-004**: With every in-scope registry unresponsive, 100% of Pods without in-scope images are still admitted, with no measurable added delay.
- **SC-005**: No Pod submission waits longer than the configured limit (10 seconds by default) on verification.
- **SC-006**: Repeat deployments of a recently verified image add less than 50 ms to submission in 99% of cases; first-time verification against a healthy registry completes within 3 seconds in 95% of cases.
- **SC-007**: A namespace owner can rotate a signing key with zero platform-team involvement, and the change takes effect within 30 seconds.
- **SC-008**: An auditor can determine from the audit log alone, for 100% of evaluated admissions, which policy applied, which image content was checked, the outcome, and whether it was exempted or admitted unverified.
- **SC-009**: An operator familiar with existing admission policies can move from no policy to a working trial policy in under 30 minutes using only the documentation.
- **SC-010**: Design partners who replace their image-verification webhook see no admission incidents caused by webhook timeouts, certificate rotation or deployment drift over a three-month evaluation (baseline: 38% of admission-path incidents).

## Assumptions

### Where the PRD conflicts with itself, and what was decided

These change or narrow PRD text and deserve an owner's review.

- **Tags under `Enforce` are denied** (narrows PRD FR-4). The node pulls after admission, so a tag can move between check and pull. With no mutation (N1) and no node component (N4), requiring a digest is the only way to keep G2. Mutating pipelines that pin digests run before validation and remain compatible.
- **A cluster-scoped binding is added.** The PRD has only namespaced bindings, which cannot cover "all namespaces" (story 1) or future ones, and which namespace owners could delete. Its name is left to planning.
- **`failurePolicy` still defaults to `Ignore`**, as the PRD insists, though G2 says "every workload". The absolute guarantee therefore holds only with `Fail`. `Ignore` is confined to genuine outages of services the author named, and combining it with `Enforce` triggers a warning. The existing admission policies default to `Fail`; reviewers should confirm they want the difference.
- **The cache key is wider than "digest + policy version"** (PRD FR-9). That key would let one tenant's key approve an image for another tenant, and would ignore key rotation. Sharing across the cluster (FR-10) is retained when inputs are identical.
- **Namespace-supplied service URLs are not allowed** (narrows PRD FR-7 and §9). They would let a tenant direct the API server's network requests and choose their own roots of trust. Private Sigstore is supported through cluster-scoped bundles.
- **The skip annotation is permission-guarded.** Unguarded, anyone able to edit a namespace could opt out of enforcement. Teams needing it ask an operator or use a provisioning system that holds the permission.
- **Wildcard subjects are restricted**, preserving both PRD examples (`*@acme.com`, `https://github.com/acme/*`) while excluding look-alike organizations. An organization-wide pattern still trusts every workflow, on every branch, in that organization.
- **Own keys require policy opt-in**, following G5's "where the cluster policy permits it". Teams' own attestation requirements are expressed through policy expressions that read their parameters. A policy activated only by namespaced bindings is self-governance, not enforcement against that namespace's owner.
- **API-server registry credentials are restricted** to registries the policy names, so tenants cannot use them to probe private repositories.

### PRD open questions

- Warnings are de-duplicated within a request. Suppressing across a controller's separate requests is deferred; audit records are never suppressed.
- Resolved digests are shown to users on failure and warning only (subject to FR-039); on success they are in the audit record.
- The cache is not sharded per policy in Alpha.
- Trust bundles are API objects, not a configuration file. Whether they are built in or installed as a CRD is left to planning.

### Facts found in the repository

- The PRD targets v1.34, but this checkout already contains the v1.38 changelog. "Alpha" is taken to mean the release under development here; the enhancement metadata needs correcting.
- The existing API group is named `policy`, not `policy.k8s.io`, and existing admission policies live in `admissionregistration.k8s.io`. The PRD's group name is kept as approved, subject to API review for the near-collision.
- `ClusterTrustBundle` already exists in `certificates.k8s.io` for a different purpose. The cluster-scoped trust bundle here needs a distinct name.
- The existing policy framework allows parameter references into other namespaces and treats all configuration errors under one failure policy. FR-026 and FR-033 are deliberately stricter, so planning cannot assume unmodified reuse.
- Image volumes are not mentioned in the PRD, but they pull registry content like containers do, so they are covered.

### Scope and dependencies

- Only Pods are evaluated. Checking workload templates early is out of scope, as are mutation, vulnerability scanning, signing, node-side verification and eviction of running Pods.
- Static Pods bypass admission before they run; protecting node manifest directories remains the operator's job.
- Anyone who can edit a ConfigMap used for keys controls those keys. Trust bundles are the recommended choice because the default `edit` role cannot modify them.
- Anyone who can change namespace labels can affect label-selected bindings, as with existing admission policies. Operators should select on labels tenants cannot edit.
- API servers in a high-availability cluster each keep their own cache; brief differences during propagation are accepted.
- Registries serve evidence by a supported mechanism, and API servers have network access to in-scope registries and trust services. Air-gapped clusters supply their own.
- The project constitution is an unfilled template, so it imposes no extra constraints; repository contribution rules apply.
- Limits and latency targets not given in the PRD (30-second failing-verdict retention, SC-006, SC-007) are initial values to validate during Alpha.
