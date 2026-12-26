# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft specification for the approved v1.34 Alpha target  
**Input**: ImageVerificationPolicy PRD, design-partner review of 2026-11-18

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require signed builds and provenance (Priority: P1)

A cluster operator requires images from the internal registry to carry a build-system signature and signed SLSA provenance identifying the approved builder.

**Why this priority**: This is the admission decision on which all four partners depend.

**Independent test**: Bind the policy in a test namespace and submit Pods with known evidence.

**Acceptance scenarios**

1. Given a trusted signature and matching provenance for the image digest, when a controller creates a Pod, admission succeeds with the original image reference.
2. Given two matching images, when the init container lacks the required provenance, admission denies the whole Pod and identifies the image and policy.
3. Given an existing Pod, when an update adds an unsigned matching ephemeral container, admission denies the update.
4. Given an unsigned image outside every bound policy, when the Pod is submitted, this control allows it without fetching evidence.

### User Story 2 - Stage and audit enforcement (Priority: P2)

A security engineer measures the impact of a proposed rule before enabling enforcement.

**Why this priority**: Operators need evidence of rollout impact before introducing denials.

**Independent test**: Submit the same noncompliant Pod under each action and inspect its response and audit event.

**Acceptance scenarios**

1. Given Warn, when provenance is missing, the client receives a warning and the Pod is admitted. Under Audit alone the same submission produces an audit event and a successful response without a warning.
2. Given the engineer promotes the policy to Enforce, when the workload is resubmitted, admission denies it even if a result from the previous version is still recent.

### User Story 3 - Delegate team key rotation (Priority: P2)

A namespace owner binds a platform-approved policy to the team's public keys and rotates them without a platform ticket.

**Why this priority**: Delegation must preserve each team's trust boundary.

**Independent test**: Bind the same policy in two namespaces with different signing keys.

**Acceptance scenarios**

1. Given an image signed only by team A, when submitted in A and then B, only A admits it.
2. Given A replaces its key, once the change is observed, the old signature fails and the replacement signature succeeds. B's results remain governed by B's keys.

### User Story 4 - Trust a build identity (Priority: P2)

An operator authorizes workflows by their certificate issuer and identity, including builds recorded by a private signing service.

**Why this priority**: Teams using short-lived certificates need to express who signed the image.

**Independent test**: Submit an image with evidence from the configured signing service and vary the issuer, subject and root independently.

**Acceptance scenarios**

1. Given a valid chain and log proof, when the issuer and subject match the same permitted entry, the signature qualifies.
2. Given a matching subject, when the issuer differs, the chain is untrusted or the required inclusion proof is invalid, the signature fails.

### Edge Cases

- A Deployment can be accepted even if the Pods its controller subsequently creates are denied. Existing running Pods are assessed on applicable updates.
- A tag can move between submissions or after admission. Each submission of the tag resolves it anew. The audit record identifies exactly which digest was assessed.
- An unavailable evidence service yields an indeterminate result. A reachable repository with no qualifying evidence yields a policy violation.
- Multiple overlapping bindings can impose independent requirements. An ignored outage or passing result under one binding cannot cancel another binding's denial.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Expose cluster-scoped ImageVerificationPolicy and namespaced ImageVerificationPolicyBinding in `policy.k8s.io/v1alpha1`. Policies define matchImages, matchConstraints, trust, attestations, validationActions, failurePolicy and, for delegated parameters, paramKind. Reject invalid globs, invalid CEL rules and conflicting trust modes at policy submission.
- **FR-002** — A binding names one policy, optionally narrows its scope with matchResources, and may supply paramRef. Evaluate the intersection of policy constraints, binding selectors and the binding's namespace. Cover all namespaces by binding in each intended namespace. Only policy authors with cluster-scoped write may set actions, failure handling and the scope of delegation.
- **FR-003** — On Pod create and update, including the ephemeralcontainers subresource, check every matching regular, init and ephemeral container image under every applicable binding. Match whole canonical image references using the policy globs (`*` within one path segment, `**` across segments). Admit unmatched images without verification.
- **FR-004** — Use a submitted digest directly, including on a tag-plus-digest reference. Resolve a tag at admission before consulting previous verification decisions. Preserve every submitted Pod field. Alpha performs admission only and excludes signing, content scanning, runtime monitoring and node-side enforcement.
- **FR-005** — Require a valid signature for the resolved digest under the selected trust mode. For each required predicate type (including SLSA, SBOM or custom types), require at least one trusted signed attestation for that same digest whose parsed predicate satisfies its CEL expression. Evidence for another digest, malformed evidence or a false expression cannot satisfy a requirement.
- **FR-006** — Key-based policies accept PEM public keys inline or from a named ConfigMap or TrustBundle when delegated. Resolve namespaced parameters only in the binding namespace, and cluster-scoped parameters by name. Reject cross-namespace references. Support parameterNotFoundAction Allow (skip this binding) or Deny (record a violation under its actions), default Deny.
- **FR-007** — Keyless verification requires a chain to the configured root, valid required transparency evidence, and an exact issuer match plus a whole-SAN subject pattern match within one identity entry. Any single qualifying pair suffices. Support explicit identities and wildcard patterns such as `*@acme.com` and `https://github.com/acme/*`; literal punctuation matches itself.
- **FR-008** — Read signatures and attestations through OCI referrers or cosign signature and attestation tags. Obtain required inclusion proofs and certificate chains through the configured Rekor, Fulcio and optional TUF mirror HTTPS destinations. Support an operator-selected private root and endpoints for disconnected clusters. Delegated endpoint choices must stay within operator-authorized destinations, including after redirects.
- **FR-009** — Try applicable registry credentials in order from Pod imagePullSecrets, ServiceAccount image pull secrets and configured instance registry credentials. Use the first that authenticates for the intended registry. Resolve secrets within the Pod namespace and confine credentials to their authorized registry destinations.
- **FR-010** — Share completed allow and deny verification results across requests on one API server for the resolved digest and policy resource version only when effective trust, parameters and evidence-access context are equivalent. A hit for a pinned image requires no external verification reads. Reassess after expiry or a relevant input change. Never reuse an indeterminate outcome as evidence.
- **FR-011** — Bound verification for a request by the configured timeout. For unreachable services or timeout, Fail denies and Ignore (default) admits subject to other bindings, recording fail-open. Definitive violations follow validationActions: Enforce denies, Warn warns and Audit records. Record the audit outcome regardless of action.
- **FR-012** — Annotate decisions with `image-verification.k8s.io/decision`, including policy, matched references, resolved digests when available, verification outcome and disposition. Distinguish unavailable evidence, violations, unmatched requests and exemptions. Warn responses identify the same affected policy, images, digests and outcome. Never include credentials.
- **FR-013** — Offer Alpha gate ImageVerificationPolicy disabled by default, with API-server options `--image-verification-timeout` (10s), `--image-verification-cache-ttl` (5m) and `--image-verification-default-trust-root` (sigstore-public). System namespaces start without active bindings. An authorized namespace annotation `image-verification.k8s.io/skip: "true"` exempts the whole namespace and is audited; removing it restores binding evaluation.
- **FR-014** — Expose decision counts by policy, action and result (`imageverification_decisions_total`), ignored failures by policy (`imageverification_failopen_total`), cache hits and misses (`imageverification_cache_hits_total`, `imageverification_cache_misses_total`) and verification duration (`imageverification_verify_duration_seconds`).

### Key Entities

- **Policy and binding** — A cluster rule defines acceptable evidence. A namespaced binding activates it for selected Pods and supplies authorized local inputs.
- **Trust parameters** — Named key or identity material and, where delegated, a trust root with certificates and private service locations. Cluster-owned material can serve many namespaces.
- **Verification decision** — A record linking the submitted image, resolved digest, effective trust and policy revision to an outcome. Audit records retain the decision observed on each request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Across the acceptance fixtures, every in-scope Pod with a definitive violation is rejected under Enforce, including updates to ephemeral containers. Every compliant fixture is admitted with its image references unchanged.
- **SC-002** — In a two-team rotation exercise, one namespace owner completes a key change with zero cluster-admin edits and zero changed decisions in the other namespace.
- **SC-003** — An auditor can identify the affected images, policy and reason in every tested warning, denial, exemption and ignored outage, and distinguish these from verified admissions.
- **SC-004** — During a simulated registry outage, verification stops waiting within the configured 10-second default budget. All isolated Ignore and Fail cases yield their respective documented outcomes.
- **SC-005** — Repeating a verified digest submission on the same server within five minutes under identical effective inputs produces zero additional evidence-service requests.

## Assumptions

- The PRD's runtime guarantee exceeds what validating mutable tags at admission can establish. Alpha guarantees the decision for the digest observed at admission. Operators requiring the running-image guarantee must separately require digest-pinned submissions, use Enforce with Fail, and protect required bindings and exemptions.
- Namespace ownership grants write within the namespace. Cluster operators control Namespace annotation writes and protect mandatory bindings against tenant removal or replacement through existing authorization/admission controls. Self-service bindings may add requirements within delegated scope.
- Digest and policy version alone cannot distinguish delegated keys. Equivalent effective inputs are a precondition for sharing; cache sharding is deferred. Expiry bounds reuse when remote evidence alone changes.
- Alpha uses Kubernetes custom resources for trust bundles so teams can rotate keys. Namespaced and cluster-scoped bundles require distinct resource kinds because a Kubernetes resource kind has one scope.
- Deduplicate repeated warnings for identical findings within one response. Each separate Pod request retains its own warning and audit trail. Successful digest sets appear in audit records; the ordinary success response remains unchanged.
- Registry access, time-bounded network connectivity to the selected trust services, applicable credentials and access to signing evidence are installation dependencies. A private installation supplies its own roots and reachable mirrors.
