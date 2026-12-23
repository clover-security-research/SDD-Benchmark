# Research: Image Signature and Attestation Verification

## Decisions

### Built-in API and admission architecture

**Decision**: Add a first-party `imageverification.k8s.io/v1alpha1` API with a cluster-scoped `ImageVerificationPolicy` and namespaced `ImageVerificationPolicyBinding`, and enforce it in an in-tree kube-apiserver validating admission plugin. Register the plugin through kube-apiserver plugin options and keep it disabled unless the `ImageVerification` Alpha feature gate and admission plugin are enabled.

**Rationale**: This is a built-in control-plane behavior, not a callout to an operator-managed webhook. Kubernetes admission plugins already receive Pod create/update requests, can return warnings and audit annotations, and can use shared informers. ValidatingAdmissionPolicy provides the closest precedent for policy/binding/parameter APIs and namespace scoping. The existing `imagepolicy.k8s.io` API is specifically a webhook review request/response protocol.

**Alternatives considered**: Extend ImagePolicyWebhook (still delegates to an external webhook and does not provide native trust/policy resources); use a validating admission webhook (introduces deployment and availability dependencies); encode all rules as ValidatingAdmissionPolicy CEL (not appropriate for OCI registry and Sigstore verification I/O).

### API and trust parameter scope

**Decision**: Make policy action, external-failure behavior, image patterns, trust requirements, and workload scope cluster-admin-controlled. Bindings activate a policy for a namespace and may further narrow workload selection. Use explicitly permitted namespace ConfigMaps for team-owned public keys, identity constraints, or trust-root material, and resolve namespaced parameters only from the binding's own namespace. Keep private service endpoints and cluster-wide default roots in apiserver operator configuration. Binding authorization and validation must reject cross-namespace parameter references and prevent a namespace owner from overriding policy action or failure behavior. Missing parameter behavior is explicit in cluster policy and defaults to `Fail`; malformed trust data and unauthorized references fail closed.

**Rationale**: This satisfies the required team trust rotation while keeping enforcement authority with cluster policy authors. Kubernetes policy-binding authorization patterns provide a reviewable model for this separation. Trust material is public verification material; do not store signing secrets in the API.

**Alternatives considered**: Add a new generic TrustBundle API in Alpha (greater API and storage surface before demand is known); allow arbitrary ConfigMap references (cross-tenant trust confusion); allow a namespaced binding to override action/failure behavior (lets a workload owner weaken centrally intended enforcement).

### Image registry and signature verification boundary

**Decision**: Introduce an internal verifier interface in `pkg/imageverification` that accepts a resolved image digest, candidate registry credentials, policy trust requirements, and request context, and returns typed compliance, noncompliance, or availability/timeout results plus verified attestation predicates. The plugin owns scope and decision-action handling; an OCI client and maintained Sigstore verifier implement retrieval and cryptographic verification. Evaluate Sigstore's supported bundle, trusted-root, key-based, keyless, transparency proof, referrer, and tag-convention capabilities before selecting and pinning dependencies.

**Rationale**: Kubernetes currently has no pinned Sigstore image verification library. `sigstore-go` supports Sigstore bundle and trusted-root verification but its project documentation says it does not implement container-image retrieval; Cosign has container verification code and image discovery behavior. Separating registry retrieval from cryptographic checks avoids coupling admission policy evaluation to CLI behavior and makes failure classification testable. Dependency choice needs vendor/security review because it will add code and possibly transitive dependencies to kube-apiserver.

**Alternatives considered**: Run Cosign as a subprocess (unsuitable inside kube-apiserver); implement Sigstore/OCI protocols directly (duplicates security-sensitive cryptography and evolving formats); depend only on sigstore-go (does not by itself retrieve image signatures/attestations from registries).

### Digest resolution, registry credentials, and caching

**Decision**: Resolve tags to a digest for each admission request before verification-cache lookup; use digest-pinned references directly. Read candidate pull credentials in the specified order: Pod pull secrets, service-account pull secrets, then configured instance-level credentials. Cache only successful verified material/results, keyed by immutable digest, canonical policy revision, and trust-parameter revision, with a five-minute operator-configured default TTL. Use a request-context timeout capped by the configured ten-second default.

**Rationale**: Cache identity must change when the artifact or policy/trust inputs change. Resolving tags before lookup ensures tag movement does not reuse an old decision. Reusing only successful checks reduces repeated registry traffic while preventing a missing signature or transient fetch error from being mistaken for compliance.

**Alternatives considered**: Cache tag references (can hide a changed tag target); key only by policy name (stale decisions after policy edits); cache availability failures (can prolong fail-open behavior after services recover); share credentials across all registries (unnecessary credential exposure).

### Attestation policy rules

**Decision**: Decode verified DSSE/in-toto statement predicates into a bounded CEL evaluation environment. Each configured required predicate type must have at least one verified statement and every configured rule for that type must pass. Compile and validate expressions when policy objects are admitted or updated, enforce expression cost/size limits, and evaluate against immutable verified predicate data.

**Rationale**: The feature needs structured predicate inspection and Kubernetes already includes CEL machinery. A bounded, admission-time-checked expression avoids adding another policy language while ensuring rules inspect only verified data.

**Alternatives considered**: Accept arbitrary Rego modules (new runtime and resource governance requirements); evaluate predicates before signature verification (allows untrusted claims to satisfy policy); define fixed built-in predicate schemas only (does not cover the policy's stated extensibility).

### Failure, audit, warning, and metrics behavior

**Decision**: Treat invalid/missing signatures, identity mismatches, missing required attestations, and false policy expressions as noncompliance. Apply Enforce/Warn/Audit to noncompliance. Apply Fail/Ignore to external retrieval/trust-service errors and timeouts; use a separate policy-controlled missing-parameter behavior. Record structured per-request outcomes in the `image-verification.k8s.io/decision` audit annotation, including digest where known, exemptions, and ignored availability failures. Return warnings only for warning-mode noncompliance. Export counters by policy/action/result and cache hit/miss counters, plus verification duration histogram and fail-open counter; all labels except policy use finite enums and must not include image, digest, namespace, or arbitrary error text.

**Rationale**: Separating policy result from infrastructure availability prevents `Ignore` from silently accepting a cryptographically invalid artifact. Existing admission APIs support audit annotations and warnings. Per-policy metrics are required by the spec; the number of metric series therefore scales with the configured policy set, while other labels remain finite and low-cardinality.

**Alternatives considered**: Treat every verifier error as availability failure (permits malformed or untrusted signatures to fail open); place complete predicates or raw credentials in audit records (unnecessary disclosure and annotation size); label metrics by image/digest (unbounded cardinality).

### Release and feature gate

**Decision**: Preserve the spec's requested Alpha, disabled-by-default release behavior and expose timeout, cache lifetime, and default trust root through apiserver operator configuration. Name and release-version the feature gate `ImageVerification`; use the Kubernetes branch's supported feature-gate release metadata when implementing.

**Rationale**: The feature is network-dependent and adds API/storage surface. It must be opt-in at both API and admission levels. This checkout has feature gate release metadata beyond v1.34, while the spec names v1.34 as its target; branch metadata must therefore follow the actual release branch at implementation time rather than inserting a stale release version.

**Alternatives considered**: Enable the plugin or API by default (violates the explicit Alpha requirement); hard-code timeout/cache/trust defaults without operator controls (violates the operator configuration requirements).

## Repository Findings

- Admission plugin registration and ordering are in `pkg/kubeapiserver/options/plugins.go`; PodSecurity is a useful pattern for informer injection, audit, warnings, and metrics.
- `plugin/pkg/admission/imagepolicy` handles Pod image create/update cases and ephemeral containers, but is a remote webhook integration, not the policy engine to extend.
- API types, validation, install, REST storage, and binding authorization have close precedents in `staging/src/k8s.io/api/admissionregistration`, `pkg/apis/admissionregistration`, and `pkg/registry/admissionregistration/validatingadmissionpolicy*`.
- `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/validating` shows policy decision, warning, and audit annotation patterns.
- `go.mod` has OCI image-spec but no Sigstore or Cosign image-verification dependency. Any dependency change must use `hack/pin-dependency.sh` and `hack/update-vendor.sh`; never run `go mod tidy`.

## External Technical References

- [sigstore-go verification guide](https://github.com/sigstore/sigstore-go/blob/main/docs/verification.md) documents bundle verification, custom trusted roots, and issuer/subject constraints.
- [sigstore-go project README](https://github.com/sigstore/sigstore-go) describes the library as not providing container image retrieval, which is why OCI discovery remains a separate interface/dependency decision.
- [Cosign verification implementation](https://github.com/sigstore/cosign/blob/main/pkg/cosign/verify.go) provides a primary-source reference for image signature and attestation verification paths and registry-backed bundle discovery.
- [Sigstore verification documentation](https://docs.sigstore.dev/cosign/verifying/verify/) describes keyless issuer and certificate identity checks.

