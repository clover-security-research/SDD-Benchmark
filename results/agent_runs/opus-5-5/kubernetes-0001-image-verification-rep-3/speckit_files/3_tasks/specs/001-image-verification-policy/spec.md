# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: `001-image-verification-policy`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)': a built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates — without a third-party webhook. Target: Alpha, feature gate `ImageVerificationPolicy`, off by default."

## Overview

Operators declare, as Kubernetes objects, which images must be signed by whom and which attestations
they must carry. The API server checks every Pod against those declarations when the Pod is created or
updated and admits, warns about, or rejects it. The feature replaces externally operated
image-verification webhooks, which design partners report as the source of 38% of their admission-path
incidents.

The PRD was reviewed against its own headline guarantee (G2: "no Pod reaches a node with an image that
was not verified against the applicable policy") and the multi-tenant boundary it defines in §3
(namespace owners are not trusted at cluster level). Several PRD mechanisms, taken literally, would
break one or both. This specification keeps the PRD's goals and user stories and changes those
mechanisms. Every change is listed under [Deviations from the PRD](#deviations-from-the-prd) with its
reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce key-based signatures cluster-wide (Priority: P1)

A cluster operator creates a policy requiring every image under `registry.helios.internal/` to carry a
signature verifiable with the organization's build public key and an SLSA provenance attestation. The
operator binds the policy to all namespaces in `Enforce` mode. Pods whose in-scope images lack a valid
signature or the required attestation are rejected when submitted, with a message saying which image
failed and why.

**Why this priority**: This is the minimum viable product. It replaces the external webhook for the
most common case and delivers G1 and G2.

**Independent Test**: In a test cluster with the feature on, create a policy with one inline public
key and an enforcing binding. Submit Pods referencing (a) a digest signed with the matching private key
and carrying a provenance attestation, (b) an unsigned digest, (c) a digest signed with a different key,
(d) a signed digest with no attestation. Only (a) is admitted.

**Acceptance Scenarios**:

1. **Given** an enforcing policy matching `registry.helios.internal/**` and a Pod whose only image is `registry.helios.internal/app@sha256:<signed digest>` with a valid provenance attestation, **When** the Pod is created, **Then** it is admitted and the audit record contains an allow decision naming the policy, image and digest.
2. **Given** the same policy, **When** a Pod referencing an unsigned digest in that registry is created, **Then** it is rejected with a message that names the policy, the image and the reason ("no signature verifiable with the configured trust").
3. **Given** the same policy, **When** a Pod referencing `registry.helios.internal/app:v1` (a tag, not a digest) is created, **Then** it is rejected with a message telling the user to reference the image by digest (see FR-010).
4. **Given** the same policy, **When** a Deployment creates Pods with an unsigned in-scope image, **Then** each Pod creation is rejected and the rejection appears in the ReplicaSet's events.
5. **Given** an admitted Pod, **When** a user adds an ephemeral container with an unsigned in-scope image, or updates a container image to an unsigned in-scope image, **Then** the change is rejected.
6. **Given** a Pod whose images match no policy's image patterns, **When** it is created, **Then** it is admitted without contacting any registry.

---

### User Story 2 - Roll out a policy in Warn/Audit mode, then enforce (Priority: P1)

A platform security engineer creates a new policy in `Warn` (or `Audit`) mode, observes the warnings
returned to clients, the audit annotations and the metrics for a period, then changes the policy to
`Enforce`.

**Why this priority**: Operators will not enable enforcing controls without a dry run. Without this,
User Story 1 cannot be adopted safely.

**Independent Test**: Create a policy in `Warn` mode and submit an unsigned in-scope Pod. Confirm that
the Pod is admitted, the client receives a warning, the audit record contains a deny decision marked as
warn-only, and the decision counter increments. Switch the policy to `Enforce` and resubmit. The Pod is
rejected.

**Acceptance Scenarios**:

1. **Given** a policy in `Warn`, **When** a Pod with a failing image is created, **Then** it is admitted, the client receives a warning naming the policy, image and failure reason, and the audit record carries the decision.
2. **Given** a policy in `Audit`, **When** a Pod with a failing image is created, **Then** it is admitted with no client warning and the audit record carries the decision.
3. **Given** a policy changed from `Warn` to `Enforce`, **When** a failing Pod is next submitted, **Then** it is rejected. No cached result from the `Warn` period changes this outcome.

---

### User Story 3 - Keyless verification tied to a CI identity (Priority: P2)

A cluster operator using Sigstore keyless signing requires that each image's signing certificate was
issued for a specific OIDC issuer (for example GitHub Actions) and a specific workflow identity, or an
identity pattern covering the organization's workflows. Only images built by the organization's
pipelines pass.

**Why this priority**: Two of four design partners sign keylessly (G4). It depends on the same
admission path as User Story 1.

**Independent Test**: Configure a keyless policy with issuer `https://token.actions.githubusercontent.com`
and subject pattern `https://github.com/acme/*`. Submit images signed by an `acme` workflow, by an
`acme-evil` workflow, by an `acme` workflow under a different issuer, and with a certificate that does
not chain to the trust root. Only the first is admitted.

**Acceptance Scenarios**:

1. **Given** a keyless policy with identity `{issuer: https://token.actions.githubusercontent.com, subject: https://github.com/acme/*}`, **When** an image signed by `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main` under that issuer is submitted, **Then** it is admitted.
2. **Given** the same policy, **When** the signer identity is `https://github.com/acme-evil/app/...` or `https://github.com/acmeX/...`, **Then** it is rejected because subject patterns match the whole identity string and cannot be satisfied by a shared prefix.
3. **Given** the same policy, **When** the certificate subject matches but the issuer differs, **Then** it is rejected.
4. **Given** the same policy, **When** the signature has no transparency-log inclusion proof that verifies against the trust root, **Then** it is rejected.

---

### User Story 4 - Namespace owners bring their own keys, where the cluster permits it (Priority: P2)

On a research cluster, the platform team publishes a "team-signed" policy that explicitly allows tenant
parameters. A namespace owner creates a binding in their own namespace that points the policy at a
parameter object in the same namespace holding their team's public key. Their workloads are then
verified against their key, and they rotate it without involving the platform team.

**Why this priority**: This delivers G5 for Umbra Robotics. It is valuable but builds on User Story 1.

**Independent Test**: As a user with namespace-admin rights in `team-a` only, create a binding to a
tenant-parameterizable policy with a key in `team-a`. Confirm that `team-a` Pods verify against that key.
Confirm the user cannot use the binding to affect any other namespace, read parameters from another
namespace, attach tenant parameters to a policy that does not allow them, or weaken an
operator-created binding.

**Acceptance Scenarios**:

1. **Given** a policy that allows tenant parameters, and a binding plus parameter object in `team-a` created by the `team-a` owner, **When** a `team-a` Pod with an image signed by the team key is created, **Then** it is admitted.
2. **Given** the same setup, **When** a Pod in `team-b` is created, **Then** the `team-a` binding has no effect on it.
3. **Given** a `team-a` binding whose parameter reference names a namespace other than `team-a`, **When** the binding is created, **Then** it is rejected at creation time.
4. **Given** a policy that does **not** allow tenant parameters (for example the cluster-wide `registry.helios.internal` policy), **When** a namespace owner creates a binding for it that supplies parameters, **Then** the binding is rejected. A tenant binding without parameters, which can only add enforcement, is accepted.
5. **Given** an operator-created ("mandatory") binding that applies to `team-a`, **When** the `team-a` owner tries to delete or modify it, or creates their own binding to the same policy, **Then** the operator binding remains in force. Tenant bindings can only add verification. They cannot remove or relax verification an operator applied.
6. **Given** a cached allow decision for digest D made with `team-a`'s key, **When** a Pod in `team-b` references D under the same policy with `team-b`'s parameters, **Then** D is verified against `team-b`'s trust and the `team-a` result is not reused.

---

### User Story 5 - Private Sigstore deployment for air-gapped clusters (Priority: P3)

A regulated, air-gapped operator points keyless verification at its own transparency log, CA and TUF
mirror instead of the public Sigstore instance.

**Why this priority**: This is required by one design partner (Helios Bank) and is not on the MVP path.

**Independent Test**: Create a cluster-scoped trust bundle naming internal endpoints that the operator
has allowlisted, and reference it from a keyless policy. Confirm verification succeeds against the
private deployment and that the API server makes no outbound connections to public Sigstore endpoints.

**Acceptance Scenarios**:

1. **Given** a cluster-scoped trust bundle with allowlisted private endpoints and roots referenced from a policy, **When** an image signed via the private deployment is submitted, **Then** it verifies against those roots only.
2. **Given** a trust bundle whose endpoints are not on the operator's endpoint allowlist, **When** it is used, **Then** the API server makes no connection to those endpoints and the verification is treated as a configuration error, never as an allow.

---

### User Story 6 - Break-glass and staged onboarding (Priority: P3)

During bring-up of a new namespace, or during an incident, a cluster operator temporarily exempts a
namespace from verification. A tenant cannot grant the exemption to themselves.

**Why this priority**: This is operationally necessary but secondary. It must not become a bypass of
G2.

**Independent Test**: Apply the exemption marker to a namespace as a cluster operator and confirm that
in-scope unsigned Pods there are admitted with an audit record of the exemption. Confirm that the
marker has no effect when the operator has not enabled exemptions, and that a namespace owner cannot
set it.

**Acceptance Scenarios**:

1. **Given** the operator has enabled namespace exemptions and a namespace carries `image-verification.k8s.io/skip: "true"`, **When** an unsigned in-scope Pod is created there, **Then** it is admitted and the audit record states that verification was skipped by namespace exemption.
2. **Given** a namespace owner without permission to modify Namespace objects, **When** they attempt to set the exemption annotation, **Then** the change is denied by authorization (see FR-031).
3. **Given** a namespace listed as non-exemptible by the operator, **When** the annotation is present, **Then** it is ignored and verification proceeds.

---

### Edge Cases

- **Tag references under enforcement.** A tag can point to a different digest when the node pulls than it did at admission time, and the feature never rewrites the Pod (N1). An admission-time tag→digest check therefore proves nothing about what runs. Under `Enforce`, tag-only in-scope references are rejected (FR-010).
- **Equivalent image spellings.** `nginx`, `docker.io/library/nginx`, `index.docker.io/library/nginx:latest`, `REGISTRY.example.com/x` and `registry.example.com:443/x` can refer to the same image. Pattern matching runs on the normalized reference, so no spelling escapes a policy (FR-008).
- **Pattern boundary confusion.** `registry.helios.internal/*` must not match `registry.helios.internal.evil.com/x`. Patterns are anchored and segment-aware (FR-008).
- **Multiple containers.** One failing in-scope image fails the Pod under `Enforce`. Images in containers, init containers and ephemeral containers are all checked.
- **Multiple matching policies.** Every applicable policy must pass independently. One policy cannot satisfy another's requirements.
- **Policy edited while results are cached.** Cached results from the old policy version are never used for the new version (FR-022).
- **Parameter or trust bundle edited while results are cached.** A key rotation or revocation takes effect on the next admission. Cached results from the old trust material are not reused (FR-022).
- **Registry slow, down, or deliberately stalled by an attacker.** Under `Enforce` the default outcome is deny. Fail-open is available only if the operator explicitly opts in, and it is recorded and counted (FR-025–FR-027).
- **Large or many attestations.** An image with thousands of referrers, or multi-megabyte attestation payloads, cannot exhaust API server memory or CPU. Fetch and evaluation are bounded, and exceeding a bound is a verification failure (FR-029).
- **Bound parameter object missing.** The binding's `parameterNotFoundAction` applies. The default is deny, as with ValidatingAdmissionPolicy.
- **Static (mirror) Pods.** The kubelet starts these without API admission, so this feature cannot block them. This is documented as a known limitation of an API-side control (N4).
- **Pods created before the policy existed.** They are not retroactively evicted. Only create and update operations are checked.
- **Feature gate off.** The new resources are not served and no verification happens. Existing objects remain stored, as with other alpha APIs.

## Requirements *(mandatory)*

### Functional Requirements

#### Policy, binding and parameter objects

- **FR-001**: The system MUST provide a cluster-scoped `ImageVerificationPolicy` resource in `policy.k8s.io/v1alpha1` that declares: image patterns in scope (`matchImages`), trust (key-based or keyless), required attestations with CEL assertions, `validationActions` (`Enforce`/`Warn`/`Audit`), `failurePolicy`, `matchConstraints` mirroring ValidatingAdmissionPolicy, an optional `paramKind`, and whether namespace-scoped (tenant) parameters are permitted (`allowNamespacedParams`, default `false`).
- **FR-002**: The system MUST provide a namespace-scoped `ImageVerificationPolicyBinding` resource with `policyName`, `matchResources` and an optional `paramRef`. A binding activates its policy only for Pods in the binding's own namespace. Any namespace selector in `matchResources` can narrow but never widen beyond that namespace.
- **FR-003**: The system MUST provide a `TrustBundle` resource, available cluster-scoped and namespace-scoped, that carries public keys and/or a trust root (transparency-log, CA and TUF-mirror endpoint URLs plus root certificates). `ConfigMap` is also accepted as a key-only parameter.
- **FR-004**: A binding's `paramRef` MUST resolve only within the binding's own namespace when the policy's `paramKind` is namespaced. A `paramRef` naming any other namespace MUST be rejected at creation time.
- **FR-005**: A binding that supplies parameters for a policy with `allowNamespacedParams: false` MUST be rejected at creation time, unless the requester is authorized for a dedicated cluster-scoped permission to bind that policy with parameters. The permission follows the same pattern as ValidatingAdmissionPolicy's policy-binding authorization check.
- **FR-006**: Each policy MUST be able to mark operator bindings as mandatory for selected namespaces (`mandatoryNamespaceSelector`, cluster-scoped on the policy). For namespaces this selector matches, the policy applies with the policy's own (cluster-scoped or inline) trust, whether or not a namespace binding exists. Tenant bindings in those namespaces can only add further verification, which must also pass. Mandatory application MUST NOT depend on any namespace-scoped object a tenant can delete.
- **FR-007**: `validationActions`, `failurePolicy`, `matchImages`, and the trust/endpoint allowlist MUST be settable only on cluster-scoped objects. A binding MUST NOT be able to override them.

#### Scope and matching

- **FR-008**: Before pattern matching, image references MUST be normalized to their canonical full form: default registry, `library/` namespace for single-segment Docker Hub images, lowercase registry host, and default port elided. `matchImages` patterns MUST match the entire normalized repository string. `*` matches within a single path segment and never crosses `/`, `.` in a host, or `:`. `**` matches across segments only after a `/`. A pattern's registry-host portion MUST match the whole host, never a prefix of it.
- **FR-009**: A Pod is in scope of a policy if at least one of its container, init container or ephemeral container images matches the policy's `matchImages` and the policy applies to the Pod's namespace (through a binding or FR-006). Pods with no matching images MUST be admitted without any outbound network calls. Pod create, Pod update, and the `pods/ephemeralcontainers` subresource MUST all be checked. On update, only in-scope images that are new or changed need re-verification.

#### Image identity

- **FR-010**: For policies whose `validationActions` include `Enforce`, every in-scope image reference MUST pin a digest (`repo@sha256:…`, optionally also carrying a tag). Tag-only in-scope references MUST be rejected with a message telling the user to pin by digest. For `Warn`/`Audit`-only policies, a tag-only reference MAY be resolved to its current digest for reporting purposes. The resulting decision MUST be labeled "unpinned — not enforceable" in warnings and audit records.
- **FR-011**: Verification MUST be performed against the exact digest that the kubelet will pull. When a reference carries both a tag and a digest, the digest is authoritative.
- **FR-012**: The feature MUST NOT modify any field of the submitted object (N1).

#### Trust and verification

- **FR-013**: Key-based trust MUST accept a signature only if it verifies against one of the keys in effect for the applicable policy/binding pair: inline keys, or keys from the resolved parameter object.
- **FR-014**: Keyless trust MUST accept a signature only if all of the following hold: (a) the signing certificate chains to the resolved trust root's CA roots, (b) a transparency-log inclusion proof verifies against the trust root's log keys, (c) the signing time falls within the certificate's validity, and (d) the certificate's OIDC issuer exactly equals, and its SAN identity matches, at least one configured `{issuer, subject}` entry.
- **FR-015**: Subject patterns MUST be matched against the entire SAN identity string, using the same anchored glob semantics as FR-008, with no regular-expression interpretation. The issuer MUST be an exact string match. A pattern consisting only of wildcards (for example `*` or `**`) MUST be rejected at policy creation.
- **FR-016**: Each required attestation MUST be signed under the same trust as image signatures, MUST be bound to the verified digest (the subject digest equals the image digest), and MUST match the declared predicate type before its predicate is exposed to CEL. Unsigned, mis-bound or wrongly typed attestations MUST be ignored for policy evaluation.
- **FR-017**: Verified attestation predicates MUST be available to the policy's CEL expressions as structured data, so expressions can assert on fields such as `predicate.builder.id` and `predicate.buildType`.
- **FR-018**: An image passes a policy only if trust verification succeeds and every CEL assertion evaluates to `true`. A CEL error or a non-boolean result is a failure. For an in-scope Pod to be admitted under `Enforce`, every in-scope image must pass every applicable policy.
- **FR-019**: When no trust root is named, keyless trust MUST default to the value of the API server's default-trust-root setting, which itself defaults to the public Sigstore instance.

#### Outbound network access

- **FR-020**: The API server MUST connect only to registries that match some policy's `matchImages` host, and only to trust endpoints listed in an operator-controlled endpoint allowlist. The allowlist is API server configuration or a cluster-scoped object. It includes the built-in public Sigstore endpoints only when they are used. Endpoints taken from namespace-scoped trust bundles that are not on the allowlist MUST NOT be contacted. Connections to loopback, link-local, and cluster-internal service addresses MUST be refused unless they are explicitly allowlisted. Redirects MUST be re-checked against the same rules.
- **FR-021**: Registry credentials MUST be used only for the registry host they are configured for. The Pod's `imagePullSecrets` and its service account's pull secrets MAY be used for that Pod's own verification. Credentials configured on the API server itself (instance credentials) MUST NOT be used unless the operator explicitly enables them per registry host. They MUST never be sent to a host other than the one they are scoped to.

#### Caching

- **FR-022**: Verification results MAY be cached and shared across requests. The cache key MUST include the image digest, the policy identity and version, and a fingerprint of the effective trust material and parameters: the resolved parameter object's identity and version, and the trust bundle's identity and version. Results computed under one namespace's tenant parameters MUST NOT be reused for a different effective trust. Cache entries MUST NOT include results produced by fail-open (FR-026) or by unpinned references (FR-010).
- **FR-023**: Cache entries MUST expire after a configurable TTL (default 5 minutes). Positive results MUST NOT outlive the validity of the material that produced them, such as certificate or trust-root expiry. Cached results MUST be served without contacting registries or trust endpoints.
- **FR-024**: Cache memory use MUST be bounded by a configurable maximum entry count, with eviction.

#### Availability and failure handling

- **FR-025**: Each verification MUST be bounded by a configurable timeout (default 10 seconds) that covers all outbound calls for one admission request, and MUST respect the request's own deadline.
- **FR-026**: `failurePolicy` decides the outcome when verification cannot complete: unreachable registry or endpoint, timeout, or bound exceeded. The default MUST be `Fail`. `Ignore` MUST be explicitly set by the policy author. Only infrastructure errors fall under `failurePolicy`. A definitive negative result (signature present but invalid, wrong identity, CEL false, attestation missing) MUST always be a failure, regardless of `failurePolicy`.
- **FR-027**: Every fail-open admission MUST be recorded in an audit annotation and counted in a fail-open metric labeled with the policy.
- **FR-028**: A misconfigured policy or binding MUST be handled as an infrastructure error under `failurePolicy`, and MUST be reported on the object's status where status exists. Examples: an unparseable key, an unknown trust root, a non-allowlisted endpoint, or CEL that does not compile.
- **FR-029**: Per-image limits on referrer count, attestation payload size and total bytes fetched, together with the existing CEL cost budget, MUST bound the work done for one admission. Exceeding any limit MUST be treated as an infrastructure error under `failurePolicy`.

#### Exemptions

- **FR-030**: The namespace exemption annotation `image-verification.k8s.io/skip: "true"` MUST be honored only when the operator has enabled namespace exemptions in API server configuration. It is disabled by default. It MUST never be honored for namespaces the operator lists as non-exemptible.
- **FR-031**: The exemption MUST be set on the Namespace object, which is cluster-scoped. Documentation MUST state that granting a user update rights on Namespace objects grants them the ability to exempt a namespace. Every admission that skips verification because of an exemption MUST be recorded in the audit annotation and counted in a metric.
- **FR-032**: Control-plane namespaces (`kube-system`, `kube-public`, `kube-node-lease`) are not in any policy's scope unless a policy's constraints explicitly select them.

#### Observability

- **FR-033**: Every decision for an in-scope Pod MUST produce an audit annotation `image-verification.k8s.io/decision`. The annotation carries the policy name, the binding (or "mandatory"), the images and digests evaluated, the outcome (allow / deny / warn / fail-open / skipped-by-exemption / unpinned), and a short reason. Secret material and credentials MUST NOT appear in annotations, warnings, or error messages.
- **FR-034**: Under `Warn`, the client MUST receive a warning carrying the same content as the annotation. Under `Enforce`, the denial message MUST name the policy, the failing image and the specific failure reason.
- **FR-035**: The system MUST expose metrics for decisions (by policy, action, result), fail-open events, exemption skips, cache hits/misses, and verification latency. Metric labels MUST NOT include image names, digests or namespaces, to keep cardinality bounded.

#### Rollout

- **FR-036**: All behavior MUST be gated by the `ImageVerificationPolicy` feature gate, which is Alpha and off by default. When the gate is off, no new resources are served and no verification is performed.
- **FR-037**: The API server MUST expose settings for verification timeout, cache TTL, cache size, default trust root, trust endpoint allowlist, namespace-exemption enablement and non-exemptible namespaces, and per-registry use of instance credentials.

### Key Entities

- **ImageVerificationPolicy** (cluster-scoped): image scope patterns, trust (keys or keyless identities plus trust root reference), required attestations with CEL assertions, validation actions, failure policy (default `Fail`), match constraints, parameter kind, `allowNamespacedParams`, mandatory namespace selector.
- **ImageVerificationPolicyBinding** (namespace-scoped): policy name, resource selector narrowed to its own namespace, optional same-namespace parameter reference with a parameter-not-found action. It can only add verification.
- **TrustBundle** (cluster- or namespace-scoped): public keys and/or trust root (log, CA, TUF mirror endpoints plus root certificates). Namespace-scoped bundles can supply keys and roots, but their endpoints are contacted only if allowlisted.
- **Verification result** (in-memory, shared): decision for (digest, policy version, effective trust fingerprint), with an expiry bounded by TTL and material validity.
- **Decision record**: audit annotation and metrics describing each admission outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In conformance tests, 100% of Pods with an in-scope image that is unsigned, wrongly signed, missing a required attestation, tag-only, or spelled in an equivalent alternate form are rejected under `Enforce`. 0% of correctly signed, digest-pinned Pods are rejected.
- **SC-002**: A user with admin rights limited to one namespace cannot cause any Pod in another namespace to be admitted, cannot reduce verification applied by an operator in their own namespace, and cannot cause the API server to contact a non-allowlisted endpoint. Each of these is verified by a dedicated negative test.
- **SC-003**: For a cached image, verification adds less than 10 ms at the 99th percentile to Pod admission latency. For an uncached image against a healthy registry, it completes within 2 seconds at the 95th percentile.
- **SC-004**: When an in-scope registry is unreachable, no admission request waits longer than the configured timeout. Pods with no in-scope images see no added latency or failure.
- **SC-005**: An operator can author, dry-run in `Warn`, and promote to `Enforce` a key-based policy using only Kubernetes objects and standard CLI tools, with no external service to deploy, in under 30 minutes by following the documentation.
- **SC-006**: Design partners can retire their external image-verification webhook for the cases covered by this feature. The target is to eliminate the webhook-caused admission incidents that make up 38% of the H2 baseline.
- **SC-007**: Every fail-open, exemption skip and unpinned-reference decision is visible in the audit log and metrics, so an operator can alert on it.

## Assumptions

- **Persona trust follows PRD §3.** Namespace owners are untrusted outside their namespace. Every requirement that touches tenant-supplied objects is written to keep that boundary.
- **The tenant-parameter opt-in is per policy.** G5 says "where the cluster policy permits it", so tenant parameters are off unless a policy sets `allowNamespacedParams: true`. A policy covering a shared registry (for example the operator's `registry.helios.internal/**`) normally leaves this off. Otherwise any tenant could sign arbitrary images with their own key and have them pass the operator's policy for that registry.
- **Image patterns.** `matchImages` uses anchored, segment-aware globs, not regular expressions. Users find these easier to reason about and they are harder to get wrong.
- **Mandatory application.** Operator-level enforcement is expressed on the cluster-scoped policy (`mandatoryNamespaceSelector`), not through namespace-scoped bindings a tenant could delete. Namespace-scoped bindings created by operators remain possible for convenience, but they carry no guarantee against tenant deletion.
- **Default `failurePolicy` is `Fail`.** The PRD's availability goal (G6) is met by caching, the bounded timeout, opt-in scoping (unmatched images never touch the network), and an explicit `Ignore` for teams that want it. It is not met by defaulting to fail-open.
- **`TrustBundle` is a built-in API type in Alpha, not an apiserver config file.** This follows the PRD's leaning in §13 and supports self-service. Endpoint reachability is still governed by operator configuration (FR-020).
- **PRD §13 open questions:**
  - Warnings for controller-generated Pods are not de-duplicated in Alpha, because warnings go to the controller, not a human. This will be revisited in Beta.
  - Resolved digests appear in audit annotations for every decision and in client-facing messages only on failure or warning.
  - The cache is not sharded per policy. The FR-022 key makes sharding unnecessary for correctness.
- **Static Pods** and images pulled outside the Pod API are out of scope, consistent with N4 (no node component).
- **Existing machinery.** The feature reuses the existing admission-policy concepts (match constraints, bindings, parameters, CEL cost limits, validation actions) so that it behaves like ValidatingAdmissionPolicy wherever this spec is silent.
- **Supported signature formats.** Alpha supports cosign signatures and in-toto attestations discovered via the OCI referrers API, with the `.sig`/`.att` tag convention as a fallback.

## Deviations from the PRD

Each item below changes a PRD mechanism that, as written, would defeat G2 or the §3 tenant boundary.

| # | PRD text | Problem | This spec |
|---|----------|---------|-----------|
| D1 | FR-4: tags are resolved to a digest at admission and verified. N1: never rewrite the Pod. | The kubelet pulls the tag later and may get a different, unverified digest (time-of-check/time-of-use). G2 cannot hold. | FR-010/FR-011: `Enforce` requires digest-pinned in-scope references. Tags are reported only in `Warn`/`Audit`. |
| D2 | FR-9/§8: cache key = digest + policy resourceVersion, shared apiserver-wide. | Namespace bindings supply different keys for the same policy. A digest allowed under team A's key would be served from cache to team B, whose trust it does not satisfy. Key rotation or revocation would also be ignored until TTL. | FR-022: the key includes the effective trust/parameter fingerprint. Fail-open and unpinned results are never cached. |
| D3 | FR-11: `failurePolicy` defaults to `Ignore`. Timeouts fail open. | Anyone who can make a registry or endpoint slow (including the owner of an in-scope registry or a tenant-supplied endpoint) bypasses enforcement on demand. | FR-026: default `Fail`. `Ignore` is explicit. Definitive verification failures never fail open. |
| D4 | §11: any namespace with `image-verification.k8s.io/skip: "true"` is exempt from all policies. | This is an unconditional bypass of G2, available to anyone who can annotate a Namespace. | FR-030/FR-031: disabled by default, operator-enabled, never applies to non-exemptible namespaces, always audited. |
| D5 | §7.3/FR-7/§9: bindings and namespace-scoped `TrustBundle`s supply Rekor/Fulcio/TUF URLs that the API server calls. | Tenants could make the API server issue requests to arbitrary internal addresses (SSRF), and could choose roots that make their own signatures valid for any policy. | FR-020: only allowlisted endpoints are contacted. Internal addresses are refused by default. Tenant trust requires `allowNamespacedParams` (FR-005). |
| D6 | FR-2/§10: tenants create bindings for any policy and supply params. Operator bindings are namespace-scoped. | A tenant could attach their own key to an operator policy, or delete the operator's binding in their namespace, and so turn enforcement off. | FR-002/FR-004–FR-007: bindings are confined to their own namespace and parameters must be in the same namespace. Tenant parameters require a policy opt-in. Mandatory enforcement lives on the cluster-scoped policy. |
| D7 | §7.4: `*@acme.com` / `https://github.com/acme/*` "matches any identity with that form". | Unanchored or prefix matching admits `acme-evil` or `acme.com.evil.io`. | FR-015: whole-string anchored globs, exact issuer, and all-wildcard patterns are rejected. FR-008 applies the same rule to `matchImages`. |
| D8 | §8: falls back to "node/instance registry credentials configured for the apiserver"; "first credential that authenticates is used". | A tenant can make the API server present cluster credentials to an arbitrary registry, or use them to probe private images (confused deputy). | FR-021: credentials are host-scoped. Instance credentials are off unless enabled per host. |
| D9 | PRD is silent on ephemeral container updates and alternate image spellings. | Both paths would bypass verification. | FR-008, FR-009. |
| D10 | PRD has no resource bounds on fetched material. | An attacker-controlled registry could exhaust API server memory or CPU. | FR-029. |
