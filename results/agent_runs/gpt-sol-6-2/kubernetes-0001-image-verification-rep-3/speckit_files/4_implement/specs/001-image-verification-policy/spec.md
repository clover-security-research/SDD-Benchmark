# Feature Specification: Image Signature & Attestation Verification Policy

**Feature Branch**: None. The checkout is at a detached HEAD.

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved ImageVerificationPolicy PRD, targeting an opt-in Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce signed images and provenance (Priority: P1)

As a cluster operator, I require images from our internal registry to be signed by our build system and carry approved provenance before a Pod can run them.

**Why this priority**: Operators need an admission control they can rely on without operating a separate webhook.

**Independent Test**: Bind a policy with a public key and a provenance rule, then submit qualifying and nonqualifying Pod requests.

**Acceptance Scenarios**:

1. **Given** an enforcing policy with Fail, **when** all matching images use digest references and satisfy the signature and provenance rules, **then** verification permits the request and audits the verified digests.
2. **Given** the same policy, **when** a matching init or ephemeral container has an invalid signature, missing required provenance, or a failing predicate, **then** verification denies the request and identifies the offending image.
3. **Given** an enforcing policy, **when** a matching image is supplied by tag alone, **then** verification denies the request and asks for a digest reference, even if the tag currently resolves to a trusted image.

### User Story 2 - Roll out policy in stages (Priority: P2)

As a platform security engineer, I review warnings and audit records before enabling enforcement.

**Why this priority**: Operators can measure impact on existing workloads before blocking launches.

**Independent Test**: Submit the same noncompliant Pod with Audit, Warn, and Enforce selected in turn.

**Acceptance Scenarios**:

1. **Given** Audit, **when** verification finds a violation, **then** this control permits admission and records the violation. Under Warn the client also receives a warning. Under Enforce the request is denied.
2. **Given** an unavailable dependency, **when** a request reaches the verification deadline, **then** Fail denies it and Ignore permits it with a fail-open audit event.

### User Story 3 - Manage team trust within a namespace (Priority: P2)

As a namespace owner, I bind a cluster-approved policy to my own namespace and rotate my team's signing keys independently.

**Why this priority**: Tenant teams can manage their signing identities without cluster-wide privileges.

**Independent Test**: Bind one cluster policy in two namespaces with different keys and verify the same signed digest in each namespace.

**Acceptance Scenarios**:

1. **Given** two bindings with different team keys, **when** a digest passes verification in one namespace, **then** a request in the other namespace still requires its own applicable key and rules.
2. **Given** a team rotates its parameter keys, **when** the updated configuration takes effect, **then** subsequent requests use those keys. Tenant edits cannot weaken platform-owned enforcement or exempt the namespace.

### User Story 4 - Trust a keyless build identity (Priority: P2)

As a cluster operator, I accept images signed by our approved workflows using public or private Sigstore trust.

**Why this priority**: Teams can use short-lived signing identities and support private deployments.

**Independent Test**: Submit images with trusted, untrusted, and wrong-identity signing certificates under the same policy.

**Acceptance Scenarios**:

1. **Given** an approved trust root and issuer/subject pair, **when** an image is signed by that identity with a valid certificate chain and required log evidence, **then** verification accepts the signature.
2. **Given** a trusted chain, **when** the issuer and subject fail to match any single configured pair, **then** verification rejects the signature.

### Edge Cases

- Evaluate every applicable binding and every matching regular, init, and ephemeral container image, including images introduced through the ephemeral-container update path. One enforcing denial blocks the request. Requests with no applicable policy pass this control.
- A missing parameter follows its configured missing-parameter action. Invalid policy or parameter data cannot count as a verification success.
- Missing or invalid evidence and false CEL results are policy violations. An inability to obtain evidence because a dependency failed is an operational error. Audit records distinguish both from verified success.
- An authorized namespace exemption appears in the audit record. Namespace owner edits cannot establish an exemption.
- A tag-only reference in Warn or Audit is resolved afresh for that request. If a tag and digest are both present, the digest identifies the image to verify.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**. Expose the cluster-scoped Alpha `ImageVerificationPolicy` in `policy.k8s.io/v1alpha1`. Authorized authors can specify image globs, resource and namespace constraints, trust, required attestation types and CEL checks, parameter kind, validation actions, and failure policy. A single asterisk stays within a path segment and a double asterisk may span segments.
- **FR-002**. Expose namespace-scoped `ImageVerificationPolicyBinding` objects that name a policy and can narrow its scope and select parameters. A binding applies only within its own namespace. Cluster operators can establish protected bindings in any namespace. Tenant bindings may activate policy only as delegated by the platform and cannot override policy actions, failure handling, or platform bindings.
- **FR-003**. Allow designated policies to use public keys from inline PEM data or an authorized parameter object. A namespaced parameter must be in the binding namespace. Cluster-scoped parameters require platform authorization. A reference to a missing parameter must explicitly select Deny or Allow. Allow skips only that binding and is auditable.
- **FR-004**. Verify digest-pinned images against the submitted digest. Permit tag-only evaluation in Warn and Audit using the digest currently served by the registry. Deny matching tag-only images under Enforce, independent of failure policy. Preserve the submitted workload fields.
- **FR-005**. Support OCI referrers and cosign signature and attestation conventions. Require trusted signatures on the image and on any attestations used to fulfill the policy. Verify transparency-log inclusion for any trust profile that requires it. For each required predicate type, at least one trusted attestation for that digest must pass its CEL checks over parsed predicate fields. A policy passes only if every matching image satisfies all requirements.
- **FR-006**. Support keyless verification with an approved trust root, certificate chain, applicable transparency-log evidence, and at least one configured issuer/subject pair. Issuer matching is exact and subject patterns match the complete identity. The default root is `sigstore-public`, with operator-configured alternatives for private Sigstore and approved Rekor, Fulcio, and optional TUF services.
- **FR-007**. Scope outbound verification access to platform-approved destinations, including when redirected. A tenant-supplied parameter may provide keys and other explicitly delegated values or select an authorized trust profile. Control of reachable destinations and trust roots for platform enforcement remains with authorized operators.
- **FR-008**. For private registry reads, use eligible credentials in this order: Pod image pull secrets, ServiceAccount image pull secrets, then explicitly enabled apiserver instance credentials. Use the first eligible credential that authenticates. Scope credential use to authorized workload access and the intended registry. Evidence access and decisions cannot be transferred to a request with a different authorization context.
- **FR-009**. Reuse completed allow or deny results across requests to an apiserver when the digest, source repository, effective policy and parameter revisions, trust configuration, and authorization context are equivalent. An eligible digest-pinned hit skips registry reads. Entries expire after `--image-verification-cache-ttl` (default 5 minutes). Configuration changes must invalidate affected decisions once effective. Transient errors and fail-open outcomes are excluded from reuse.
- **FR-010**. Bound external verification work per admission request with `--image-verification-timeout` (default 10 seconds). For operational errors, `failurePolicy: Fail` denies and `Ignore` permits with a fail-open audit event. The default is Ignore. Known policy violations follow the configured validation actions.
- **FR-011**. Enforce denies policy violations, Warn permits them and returns a request-level warning, and Audit permits them with audit visibility. If actions are combined, a denial takes precedence and requested warnings are retained.
- **FR-012**. Record all applicable decisions and exemptions using the audit annotation `image-verification.k8s.io/decision`. Include policy and binding, matched images, resolved digests when available, result and reason, and whether the decision failed open. Warnings include the corresponding failure details. Expose `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_hits_total`, `imageverification_cache_misses_total`, and `imageverification_verify_duration_seconds`. Exclude credentials from diagnostics.
- **FR-013**. Ship the Alpha gate `ImageVerificationPolicy` off by default for the PRD's v1.34 target. Enable control-plane namespace coverage explicitly through policy and binding. Support `--image-verification-default-trust-root` and operator-controlled recognition of `image-verification.k8s.io/skip: "true"`. An exemption requires platform authorization beyond write access to the namespace.
- **FR-014**. Scope Alpha to built-in apiserver validation of Pod admission. Signing, image content inspection, vulnerability scanning, workload mutation, retroactive enforcement, and node-side verification are outside scope.

### Key Entities *(include if feature involves data)*

- **ImageVerificationPolicy** records the scope, trusted signing identities, attestation checks, and admission behavior.
- **ImageVerificationPolicyBinding** activates a policy for selected Pods in one namespace and can supply parameters.
- **Trust bundle and parameters** represent approved root material or delegated values such as public keys.
- **Verification decision** records the image and digest, applicable policy and binding, and verification or exemption outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. In admission acceptance tests, all matching requests with Enforce and Fail are denied if any covered image lacks a digest reference, an acceptable signature, or required attestations. All otherwise valid requests with qualifying images pass this control.
- **SC-002**. In a two-namespace test, zero requests inherit decisions from a binding with different trust or access permissions. A namespace owner completes one key rotation without cluster-scoped writes.
- **SC-003**. In a stalled-dependency test with default settings, external verification work ends within 10 seconds. Every affected request yields the configured outcome and an audit reason.
- **SC-004**. Repeat 100 equivalent digest-pinned requests on the same server during the default five-minute reuse window. After the first verification, the remaining requests receive the same decision with zero additional registry reads.
- **SC-005**. An operator completes one Warn-to-Enforce rollout using the same policy and bindings and can identify all tested violations and fail-open events from the audit record.

## Assumptions

- The runtime guarantee applies to matched, digest-pinned workloads admitted under Enforce and Fail through the apiserver. Ignore explicitly permits unverified admissions during operational failures. Unmatched workloads, authorized exemptions, and requests outside apiserver admission are outside that guarantee.
- The PRD's no-mutation constraint takes precedence over admitting tag-only images under Enforce. Report-only actions still support observing tag resolution and evidence.
- To keep tenant self-service compatible with platform enforcement, operators explicitly delegate binding and parameter use. Tenant-writable trust values, binding changes, and namespace annotations cannot weaken platform-required verification. Private root configuration and outbound destinations require platform approval.
- Alpha uses an API-managed cluster-scoped TrustBundle for operator trust profiles and ConfigMaps for namespaced team keys. A Kubernetes resource kind has a fixed scope. Each binding targets one namespace, so cluster-wide rollout requires a binding in each selected namespace.
- Warn reports once per admission request with all relevant findings. Controller-wide warning deduplication is deferred. Successful resolved digests are available in audit records. Cache sharding is deferred and eligibility depends on effective verification context.
- Verification depends on access to registry evidence and approved trust services where required. Air-gapped installations use approved private services and trust material. The release number is the PRD's target.
