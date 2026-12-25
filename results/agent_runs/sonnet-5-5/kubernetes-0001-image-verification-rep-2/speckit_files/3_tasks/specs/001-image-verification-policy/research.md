# Phase 0 Research: Image Verification Policy

No `NEEDS CLARIFICATION` markers remain. Each decision below was made autonomously, since nobody was available to answer questions.

## D1. Verification library: in-tree, no new dependency
- **Decision**: Implement a minimal OCI distribution client and Cosign-compatible verifier in-tree.
  - It covers key signatures (ECDSA, RSA, Ed25519 via stdlib) and keyless verification (Fulcio chain via `crypto/x509`, Rekor signed-entry-timestamp and inclusion evidence).
  - It reads attestations as DSSE in-toto envelopes.
- **Rationale**:
  - `go-containerregistry`, `sigstore`, `sigstore-go` and `cosign` are not vendored.
  - Adding them means a large transitive tree, `hack/pin-dependency.sh` plus `hack/update-vendor.sh` churn, and dependency-review friction.
  - The needed protocol surface is small and security-critical, and in-tree code lets us enforce size, redirect and host limits at the transport level.
- **Alternatives**:
  - Vendor `sigstore-go` and `go-containerregistry`: less code but heavy dependency review. Revisit for Beta if upstream agrees.
  - Shell out to `cosign`: unacceptable inside the API server.

## D2. API group and type placement
- **Decision**: Put the types in `admissionregistration.k8s.io/v1alpha1`, served only when the gate is on.
- **Rationale**: This reuses `MatchResources`, `ParamKind`, `ParamRef`, `ValidationAction` and the CEL compile helpers, and it is where `MutatingAdmissionPolicy` went Alpha.
- **Alternatives**: A new group such as `imageverification.k8s.io` means new group plumbing for little gain. The audit annotation key still uses `image-verification.k8s.io/decision`, as in FR-027.

## D3. Cluster-wide activation (FR-003)
- **Decision**: A cluster-scoped `ClusterImageVerificationPolicyBinding` with `policyName`, `matchResources.namespaceSelector` and optional `paramRef`.
- **Rationale**: It mirrors `ValidatingAdmissionPolicyBinding`, so operators already know the shape, and it is RBAC-protected as a cluster-scoped resource.
- **Alternatives**: A field on the policy ("applyToAllNamespaces") couples activation to definition and cannot select namespaces. A namespaced binding stamped in every namespace is not expressible.

## D4. Trust bundle types (FR-010, FR-016)
- **Decision**: `ImageTrustBundle` (namespaced) has only `keys[]` and `identities[]`. `ClusterImageTrustBundle` (cluster-scoped) adds `trustRoot` (certificates, `registryEndpoints`, `transparencyLogs`, `certificateAuthorities`, `metadataMirror`).
  - Param kinds permitted for namespaced bindings: `ConfigMap` (keys under a documented data key) and `ImageTrustBundle`.
  - Cluster bindings may additionally use `ClusterImageTrustBundle`.
  - Policies may reference a `ClusterImageTrustBundle` by name in `trust`.
- **Rationale**: The tenant-writable schema cannot express endpoints, so the boundary is structural rather than dependent on a runtime filter. A built-in type avoids depending on a CRD (see Assumptions).
- **Alternatives**: One type with runtime stripping is more error-prone. CRDs cannot be depended on by a built-in plugin.

## D5. Tenant binding semantics (FR-002, FR-005, FR-008, US3)
- **Decision**:
  - Namespaced bindings get `paramRef.namespace` forced to their own namespace, and a differing value is rejected on create/update.
  - They may only reference namespaced param kinds (D4).
  - They are honored only when the policy sets `spec.trust.allowNamespaceSuppliedTrust: true`. Otherwise creation is rejected when the paramRef targets a trust-bearing kind, and any stragglers (policy changed later) are ignored with a `BindingIgnored` audit annotation and a status condition.
  - Binding evaluation is a conjunction: each applicable binding is evaluated with its own params, and the Pod must pass every one.
  - Actions and failure policy exist only on the policy (no field on bindings or params).
- **Rationale**: A tenant can add requirements and never remove any, because there is no OR or override path.
- **Alternatives**: Merging tenant keys into the operator's key set was rejected because it lets a tenant add trusted keys to an operator-enforced policy.

## D6. Plugin placement and dispatcher
- **Decision**: Put the plugin in `plugin/pkg/admission/imageverification`, a validating plugin registered in `AllOrderedPlugins`. Reuse `policy/matching` for resource/namespace matching and `apiserver/pkg/cel` for CEL compilation. Use a bespoke dispatcher (see Complexity Tracking).
- **Rationale**: It needs `pkg/credentialprovider` and Secret/ServiceAccount listers, which staging cannot import.
- **Ordering**: Run after mutating plugins, in the validating phase next to `ValidatingAdmissionPolicy`, so it sees final images. Place it before `ValidatingAdmissionWebhook`, so cheap local denials happen first.

## D7. Image scope and update filtering
- **Decision**:
  - Collect images from `containers`, `initContainers` and `ephemeralContainers`.
  - On UPDATE, diff old and new and evaluate only images that were added or changed. Skip status subresource writes and deletions.
  - Handle the `ephemeralcontainers` subresource explicitly.
  - Match with anchored globs through `path.Match`-like logic on the normalized reference. Normalize via `distribution/reference` so `ubuntu` becomes `docker.io/library/ubuntu`.
- **Rationale**: Without the diff, kubelet writes would be re-verified, which violates the edge case.

## D8. Tag handling (FR-006)
- **Decision**: Under `Enforce`, a tag-only in-scope reference is rejected before any network call. Under `Warn`/`Audit`, resolve the tag with a manifest HEAD and verify the resolved digest. When both are set, the stricter `Enforce` rule applies.
- **Rationale**: This follows the spec's recorded deviation. Rejecting early also avoids traffic.

## D9. Keyless matching (FR-011, FR-014)
- **Decision**:
  - Issuer matching is exact string equality.
  - Subject patterns are anchored globs over the whole string. `*` never matches across the scheme/host boundary of a URL subject, and a wildcard in the host portion is rejected by validation. A pattern made only of wildcards is rejected.
  - The certificate chain is verified to the trust root, along with transparency-log evidence and certificate validity at the log integration time.
- **Rationale**: This closes the `acme/*` versus `acme-evil` class of bugs.

## D10. Default trust root
- **Decision**: Embed a pinned public-Sigstore `trusted_root.json` snapshot. An operator flag overrides it with a file path (FR-012), and a `ClusterImageTrustBundle` overrides it per policy. There is no TUF client in the API server.
- **Rationale**: This avoids a startup dependency on the network and TUF, and a refresh needs a flag or release rather than runtime network access.
- **Alternatives**: A TUF client at runtime adds outbound dependencies and a bootstrap trust problem.

## D11. Outbound safety (FR-017, FR-019)
- **Decision**:
  - Register-host allow decision: a registry host is contacted only if an in-scope operator-authored policy's pattern covers it.
  - A custom `net.Dialer.Control` rejects loopback, link-local, metadata, and cluster-internal ranges after DNS resolution. Operator flags can allow-list CIDRs or hosts, and the check also runs on every redirect hop.
  - A `CheckRedirect` that never leaves the original host. Redirects to blob storage hosts are denied in Alpha unless the operator allow-lists them.
  - Per-request `context.WithTimeout` shared across all images, `io.LimitReader` caps, a bounded worker semaphore, and HTTPS only. Plain HTTP is allowed only for hosts the operator lists.
- **Rationale**: Any Pod author can write any host, so the host check and the dial check must both exist.

## D12. Credentials (FR-018)
- **Decision**:
  - Read the Pod's `imagePullSecrets`, plus the ServiceAccount's, from the Pod's namespace via listers, and build a `credentialprovider` keyring.
  - Credentials are attached only to the registry they are scoped to.
  - API-server-level credentials are used only for hosts listed in an operator flag/config file.
  - Never log them. Error text is built from fixed templates plus the image and policy names.
- **Alternatives**: Node-style credential provider plugins were rejected as out of scope for Alpha.

## D13. Cache and coalescing (FR-020..FR-023)
- **Decision**:
  - The key is a SHA-256 over a canonical encoding of: digest; policy UID, generation and spec hash; binding UID and generation; the content hash of every consulted param/trust object (keys, identities, trust-root bytes); the effective attestation rules; and the namespace when params are namespaced.
  - TTL cache with an LRU cap.
  - Only definitive allow and deny results are stored. Infrastructure errors, timeouts and fail-open results are not.
  - Since content hashes are in the key, an edit makes old entries unreachable immediately (SC-008). Informer delete/update events also purge entries eagerly.
  - `singleflight` is keyed on the same key.
  - `Enforce` versus `Warn` is applied after the cache lookup, so changing actions never reuses a decision (acceptance US2.3).
- **Rationale**: Making inputs part of the key removes any need for a perfect invalidation path.

## D14. Testing without a public registry
- **Decision**: Unit and integration tests use an `httptest` OCI registry plus locally generated keys and a fake Fulcio/Rekor. E2E is optional and Alpha-only, since hermetic registry images and signing in CI need a decision from SIG Testing.
- **Rationale**: This keeps tests deterministic and offline.

## D15. Failure policy defaults (FR-024..FR-026)
- **Decision**: Defaulting happens in the v1alpha1 defaulter. `Fail` is the default when `Enforce` is in `validationActions`, and `Ignore` otherwise. Only infrastructure errors (network, timeout, internal) are eligible for `Ignore`. A fail-open writes the audit annotation and increments `apiserver_image_verification_fail_open_total`.

## D16. Release targeting
- **Decision**: The feature is introduced as Alpha at the repository's current development version, with a versioned feature-gate entry, rather than the PRD's v1.34.
- **Rationale**: The repo is past v1.34, so Alpha must be dated to the in-development release.

## D17. Rejected-policy misuse (FR-015)
- **Decision**: Validation covers the following:
  - Compile CEL with the cost-limited environment.
  - Parse PEM.
  - Allow exactly one of key or keyless trust.
  - Reject unknown actions.
  - Validate glob syntax.
  - Reject over-broad keyless patterns.
