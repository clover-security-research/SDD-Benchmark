# Feature Specification: Image Signature and Attestation Verification Policy

**Feature Branch**: Detached checkout at `d576041686e`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved ImageVerificationPolicy PRD, targeting Kubernetes v1.34 Alpha.

Operators can require evidence of who signed an image and how it was built before Kubernetes accepts a Pod, without running a separate verification webhook. The decision covers the digest observed at admission. Mutable tags and explicitly permitted verification outages limit that assurance.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Require trusted builds (Priority: P1)

A cluster operator requires a trusted cosign signature and signed SLSA provenance identifying the approved builder for internal images.

**Why this priority**: One unverified container can defeat the workload's build requirements.

**Independent Test**: Bind an enforcing policy in a test namespace and submit Pods with known signed, unsigned and incorrectly attested images.

**Acceptance Scenarios**:

1. **Given** valid evidence for every matched image, **When** a Pod is created, **Then** verification allows it unchanged and records each matched digest.
2. **Given** a valid main image, **When** an unsigned init container is included or an ephemeral container with the wrong builder is added, **Then** admission denies the request and identifies the image and failed rule.
3. **Given** an image update, **When** the new digest has provenance for another digest only, **Then** the update is denied and the existing Pod remains unchanged.
4. **Given** no binding selects the Pod or no image matches, **When** the Pod is submitted, **Then** verification allows it without contacting any registry.

### User Story 2 - Roll out enforcement safely (Priority: P2)

A security engineer measures violations for a week before enabling enforcement.

**Why this priority**: Teams need to identify affected workloads and distinguish unsigned builds from service outages.

**Independent Test**: Submit the same unsigned Pod under each action, then repeat with a trusted image and an unavailable registry after prior results expire.

**Acceptance Scenarios**:

1. **Given** a confirmed violation, **When** the action progresses from Audit through Warn to Enforce, **Then** the outcomes are silent allowance, allowance with a warning, and denial. All three appear in audit records.
2. **Given** Enforce and an unreachable registry, **When** verification times out, **Then** Ignore allows with a recorded fail-open event and Fail denies.
3. **Given** an authorized namespace exemption, **When** a Pod is submitted, **Then** verification records the exemption and skips all checks. Removing the exemption restores checks on the next admission.

### User Story 3 - Rotate team keys independently (Priority: P2)

A namespace owner binds a parameterized policy to the team's own public keys.

**Why this priority**: Local rotation must preserve other teams' trust decisions.

**Independent Test**: Bind the same policy in two namespaces with different keys and submit the same digest in both.

**Acceptance Scenarios**:

1. **Given** only team A trusts the signer, **When** A succeeds first, **Then** B still receives a denial.
2. **Given** A replaces its key, **When** the change is observed, **Then** an image signed only by the old key fails immediately and a newly trusted image passes without cluster intervention.
3. **Given** a tenant binding, **When** its owner references another team's parameters or overrides enforcement, **Then** the change is rejected.

### User Story 4 - Trust a workflow identity (Priority: P2)

An operator accepts builds from a designated workflow using public or private signing infrastructure.

**Why this priority**: Teams can identify approved pipelines without distributing individual signing keys.

**Independent Test**: Compare certificates with the same workflow identity from trusted and unrelated issuers using a private trust root.

**Acceptance Scenarios**:

1. **Given** a trusted chain and valid log proof, **When** the issuer and workflow identity match one configured pair, **Then** the signature qualifies.
2. **Given** a matching subject, **When** the issuer differs, the chain is untrusted or the proof is invalid, **Then** that signature cannot satisfy enforcement.

### Edge Cases

- A tag moves between submissions. Resolve it again even during the result lifetime. A move after admission cannot trigger a new decision by itself.
- An unmatched sidecar stays outside scope. Two matching bindings both apply, even when one would allow an image the other rejects.
- An empty evidence set from a successful lookup is a violation. An unavailable evidence service is an operational error. An ignored error cannot cancel a known denial.
- Repeated images produce one warning per distinct violation per request. Every affected container location remains identifiable.
- A controller may be accepted before its Pods are evaluated. Each resulting Pod receives its own decision.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Provide built-in validating admission under the `ImageVerificationPolicy` Alpha gate, disabled by default. Disabled clusters retain existing admission behavior. Never rewrite any Pod field. Exclude signing, content scanning, retroactive enforcement and node-side checks.
- **FR-002**: Authorized cluster writers can manage cluster-scoped `policy.k8s.io/v1alpha1` ImageVerificationPolicy objects with `matchImages`, `matchConstraints`, `trust`, optional `paramKind`, `attestations`, `validationActions` and `failurePolicy`. Reject invalid patterns, invalid CEL expressions, conflicting trust modes and unsupported actions with field-specific errors.
- **FR-003**: Authorized namespace writers can manage ImageVerificationPolicyBinding objects naming a policy via `policyName`. Apply `matchResources` only within that namespace and within the policy's resource and namespace constraints, following ValidatingAdmissionPolicy matching conventions. Only the policy controls actions and failure handling.
- **FR-004**: On Pod creation and update, including ephemeral container updates, evaluate all regular, init and ephemeral images against every selected policy's image globs. Require every applicable enforcing check to pass except explicit error allowances. Allow unmatched images without checks.
- **FR-005**: Use an explicit digest directly, including when a tag is also present. Resolve tag-only references to the current registry digest on each admission. Associate every signature, attestation and decision with that digest.
- **FR-006**: Require at least one valid trusted signature. Support either inline or parameter-supplied PEM public keys, or keyless trust. For keyless trust require a valid certificate chain, verified log inclusion and an exact OIDC issuer and whole SAN subject pattern matching the same identity entry. Accept any qualifying entry.
- **FR-007**: Support OCI referrers and cosign `.sig` and `.att` evidence. Evaluate CEL over verified evidence for the image. Each required predicate type must have at least one trusted signed attestation whose parsed predicate satisfies its expression. Support SLSA, SBOM and custom types. Missing, malformed or unrelated evidence cannot satisfy a rule.
- **FR-008**: For keyless or log-backed trust, verify inclusion against the selected Rekor log and obtain applicable Fulcio chains and optional TUF metadata from the configured sources. Support private roots without reliance on public services. Use `--image-verification-default-trust-root` (default `sigstore-public`) when no root is specified.
- **FR-009**: Resolve optional `paramRef` by name and declared kind. Namespaced parameters belong to the binding namespace even when namespace is omitted. Cluster parameters omit namespace. Reject cross-namespace references. Allow ConfigMaps or TrustBundles for delegated keys and policy-authorized identity, root or attestation inputs. A missing parameter with `parameterNotFoundAction` Allow skips only that binding. Deny treats absence as a violation.
- **FR-010**: Keep cluster policy and cluster trust writes restricted to cluster-authorized users. Allow local trust choices only where delegated. A local binding cannot displace another binding's checks. Restrict outbound HTTPS destinations, including redirects, to operator-permitted registry and trust services. Tenant input alone cannot authorize access to internal services.
- **FR-011**: For private registry reads try applicable Pod pull secrets from its namespace, then its ServiceAccount's pull secrets, then configured instance registry credentials. Use the first that authenticates. Limit credentials to their intended registry and authorized repository scope. Never disclose credentials in audit, diagnostics or trust-service requests.
- **FR-012**: Share completed allow and deny results across requests on each API server for `--image-verification-cache-ttl` (default 5m). Require matching digest and policy resource version and equivalent effective trust, parameters, repository and access scope. A valid hit requires no further evidence retrieval. Recheck on expiry or relevant changes. Never reuse an outage allowance as verified success.
- **FR-013**: Bound external verification by `--image-verification-timeout` (default 10s). For unreachable services or timeouts apply `failurePolicy` Ignore (default, allow and flag fail-open) or Fail (deny). Definitive verification failures always follow validation actions. Keep unrelated admissions independent of stalled checks.
- **FR-014**: Enforce denies violations, Warn reports violations to the requesting client while allowing, and Audit records them silently. Always record outcomes. Reject combined Warn and Enforce. Audit may accompany either. Any denial wins across bindings.
- **FR-015**: Treat namespaces annotated `image-verification.k8s.io/skip: "true"` as exempt and audit the exemption. Leave control-plane namespaces including `kube-system` outside verification until explicitly opted in.
- **FR-016**: Record `image-verification.k8s.io/decision` on each decision with applicable policy and binding, matched images, resolved digests or unresolved status, outcome and reason including exemptions and ignored errors. Warnings carry the corresponding decision details. Denials identify the failed requirement.
- **FR-017**: Expose `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_hits_total`, `imageverification_cache_misses_total` and `imageverification_verify_duration_seconds` so operators can measure violations, outages, reuse and latency.

### Key Entities

- **Policy** defines eligible workloads, image patterns, trusted signers, evidence requirements and consequences.
- **Binding** activates one policy locally and selects optional parameters.
- **TrustBundle** holds public keys or named trust material including roots and Rekor, Fulcio and optional TUF mirror URLs.
- **Verification decision** links a submitted image and observed digest to the applicable rules, evidence outcome and resulting admission action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With enforcement and Fail enabled, all submissions in a test matrix covering every container category and missing, invalid or mismatched required evidence are rejected. All compliant and out-of-scope controls pass verification unchanged.
- **SC-002**: In 100 alternating submissions across two teams with opposing trust decisions, every outcome matches that team's current rules, including after key rotation.
- **SC-003**: During a simulated outage, verification stops waiting within the configured 10 seconds by default. All affected requests follow their failure setting and all unrelated control requests proceed without waiting for recovery.
- **SC-004**: For 20 consecutive submissions of the same pinned image under unchanged conditions on one server within five minutes, only the first requires external evidence retrieval.
- **SC-005**: In a staged rollout exercise, a security engineer can identify every violating image and distinguish every ignored outage from successful verification using the audit trail alone. A namespace owner can rotate delegated keys without a cluster administrator.

## Assumptions

- The PRD's runtime guarantee exceeds validating admission for mutable tags and Ignore. Strict deployments must independently require digest-pinned references, select Enforce with Fail, and protect required bindings and exemptions from tenant changes. Namespace write access alone does not make local policy mandatory against its owner.
- Operators cover all intended namespaces by maintaining a binding in each, including newly created namespaces. Explicit control-plane bindings count as opt-in. Namespace annotation changes require authority over the Namespace object.
- Match complete normalized references, expanding omitted registry and default tag using Kubernetes image conventions. Image `*` stays within one path segment and `**` spans segments. Subject `*` spans characters including slashes within a whole identity. Other subject characters are literal.
- Assume missing parameters default to Deny. Invalid evidence or a predicate evaluation error fails the affected rule. Fail denies operational errors even during Warn or Audit rollout, so use Ignore for observation without disruption.
- Use custom resources for self-service TrustBundles, with distinct cluster and namespace resource kinds because each Kubernetes kind has one scope. Registry evidence, authorized pull credentials and reachable selected trust services are external dependencies.
- Digest and policy version alone cannot distinguish delegated trust. Reuse requires equivalent decision inputs. Defer cache sharding. Deduplicate warnings within each request only, preserving feedback across controller retries. Successful digests appear in audit only.
