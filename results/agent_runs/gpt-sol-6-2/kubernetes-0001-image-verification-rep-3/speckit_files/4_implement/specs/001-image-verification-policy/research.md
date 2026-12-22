# Research

## API and admission

**Decision.** Add native policy APIs and a dedicated validating admission plugin. Reuse the policy REST provider, native registry strategies, shared informers, and the apiserver Kubernetes CEL environment and cost controls. Evaluate Pods on CREATE, UPDATE and UPDATE of pods/ephemeralcontainers after mutation. Evaluate the whole resulting Pod, since prior admission may have used different policy or trust.

**Rationale.** These paths provide final Pod attributes, normal API authorization, audit integration and ordinary client generation. The existing ImagePolicyWebhook delegates to a remote decision service. ValidatingAdmissionPolicy supplies CEL patterns but does not implement evidence retrieval.

**Alternatives considered.** External webhooks and extending generic CEL with network calls would change the operating or isolation model.

## Delegation and trust

**Decision.** Protect bindings through an immutable platform or tenant management class. Require an explicit authorizer check for a platform-only use permission when writing platform bindings. Allow tenant bindings only in namespaces expressly delegated by the referenced policy. Platform bindings may consume only platform-owned trust and parameters. Pin exemption eligibility and protected parameter authorization to operator-controlled namespace/object identities. Use namespaced ConfigMaps for delegated public keys and a cluster-scoped TrustBundle for Sigstore trust.

**Rationale.** Namespace ownership alone gives no authority over platform enforcement. Namespaced ownership and object revisions permit independent key rotation. TrustBundle can express pinned roots and optional TUF bootstrap material as well as approved service references.

**Alternatives considered.** Namespace labels or mutable binding labels as authorization, and using ClusterTrustBundle directly, which only models certificate trust.

## Evidence and network

**Decision.** Use the in-process Cosign Go verification stack and its go-containerregistry client behind an injected transport. Use Kubernetes image-reference normalization and Docker credential decoding. Use packaged signed fixtures for OCI bundles and legacy Cosign signatures and attestations. Pin reviewed module versions through the repository dependency workflow during implementation.

**Rationale.** Cosign covers OCI referrers, legacy image signatures and signed attestations. Verify the signed payload's image digest or the signed statement's subject digest separately from OCI attachment metadata. When required, verify actual log inclusion through bundled proof or an approved service. The signed entry timestamp alone is insufficient. [Cosign verifier source](https://github.com/sigstore/cosign/blob/main/pkg/cosign/verify.go)

**Alternatives considered.** Sigstore-go alone would require a legacy image-evidence adapter. A subprocess or custom signature verifier adds operational and verification complexity. [Sigstore Go bundle verifier](https://github.com/sigstore/sigstore-go/blob/main/docs/verification.md)

## Cache and work limits

**Decision.** Use a bounded per-apiserver LRU with a default five-minute TTL and a single request deadline for all external verification. Cache digest-pinned verdicts after current configuration and credential authorization are resolved. Include consulted object revisions, authorization inputs and transport generation in the key. Recompute audit and warnings for each request.

**Rationale.** This permits zero registry reads on equivalent hits while preserving rotation and tenant isolation. Cap evidence count and bytes, CEL cost and simultaneous remote work. Exhaustion that prevents a conclusive verdict is operational failure. A tag-only observation resolves afresh and bypasses verdict reuse.

**Alternatives considered.** Digest-only cache keys conflate tenants and repositories. Per-image deadlines multiply admission latency. A distributed cache would add an authorization and invalidation boundary.
