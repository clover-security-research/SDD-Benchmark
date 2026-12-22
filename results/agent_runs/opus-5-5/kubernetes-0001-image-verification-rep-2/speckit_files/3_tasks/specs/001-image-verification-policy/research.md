# Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Each item below is an informed decision made from the spec, the PRD deviations D1–D10, and the existing code in this repository. Items marked **(confirm in KEP)** should be raised with sig-auth / sig-api-machinery during KEP review.

---

## R1. Where the API types live

- **Decision**: Add the new kinds to the existing `admissionregistration.k8s.io/v1alpha1` group/version (`staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, internal types in `pkg/apis/admissionregistration/types.go`, storage under `pkg/registry/admissionregistration/`). **(confirm in KEP)**
- **Rationale**: The spec requires the feature to "follow the same model operators already use for general admission policy" (policy + binding + params). `ValidatingAdmissionPolicy`/`MutatingAdmissionPolicy` and their bindings already live there, with established registry, validation, client-go generation and discovery wiring (`pkg/controlplane/apiserver/aggregator.go` priority entry for `admissionregistration.k8s.io/v1alpha1` already exists). Alpha APIs in this group are already gated by `--runtime-config`.
- **Alternatives considered**:
  - New group `imageverification.k8s.io` – clean naming, but needs new discovery priority, new RBAC aggregation, new client-go group; nothing gained for Alpha.
  - CRDs shipped out-of-tree – contradicts "built-in, no additional running component" (SC-008).

## R2. Kinds and names

- **Decision**:
  | Kind | Scope | Purpose |
  |---|---|---|
  | `ImageVerificationPolicy` | Cluster | FR-001 |
  | `ImageVerificationPolicyBinding` | Cluster | FR-002 cluster-scoped binding |
  | `LocalImageVerificationPolicyBinding` | Namespaced | FR-002 namespace-scoped binding (D5) |
  | `ClusterImageTrustBundle` | Cluster | Operator trust material |
  | `ImageTrustBundle` | Namespaced | Tenant trust material (FR-019) |
- **Rationale**: `ImageVerificationPolicyBinding` mirrors `ValidatingAdmissionPolicyBinding` (cluster-scoped). The `Local*` prefix follows `LocalSubjectAccessReview` for "same thing, namespace-confined". `Cluster*/plain` for trust bundles follows `ClusterRole/Role`. `TrustBundle` alone would collide conceptually with `certificates.k8s.io/ClusterTrustBundle` (X.509 roots for TLS), which carries different material, so the `Image` qualifier is kept.
- **Alternatives considered**: One binding kind with a `scope` field – rejected: authorization must be expressible with plain RBAC on resource scope (cluster-scoped kind ⇒ cluster permission), which is exactly what D5 needs. Reusing `ClusterTrustBundle` – rejected: it only holds PEM X.509 roots; it cannot express public keys, transparency-log keys or identity rules.

## R3. Parameters: typed trust bundles instead of arbitrary `paramKind`

- **Decision**: Bindings reference only `ImageTrustBundle`/`ClusterImageTrustBundle` (typed), not arbitrary `paramKind` objects. A `LocalImageVerificationPolicyBinding.spec.trustBundleRef` has **no namespace field**; it always resolves in the binding's namespace. A cluster binding may reference either kind in any namespace.
- **Rationale**: FR-008 requires write-time rejection of unparsable keys and non-HTTPS endpoints, which is only possible with typed objects. Removing the namespace field makes FR-019's "read only from the binding's own namespace" structurally impossible to violate rather than a runtime check (spec US3 scenario 5 is still covered: the field cannot be expressed, and a cluster-bundle kind in a local binding is rejected by validation).
- **Alternatives considered**: VAP-style `paramKind` + CEL over arbitrary params – flexible, but keys would be opaque strings validated only at admission time, and parameter-selector fan-out (`paramRef.selector`) multiplies outbound verification work per Pod.

## R4. Plugin location and reuse of the policy framework

- **Decision**: Implement a new built-in admission plugin `ImageVerificationPolicy` in `plugin/pkg/admission/imageverification/` (module `k8s.io/kubernetes`). Reuse from staging: `k8s.io/apiserver/pkg/admission/plugin/policy/matching` (namespace/object selector matching), `k8s.io/apiserver/pkg/admission/plugin/cel` + `k8s.io/apiserver/pkg/cel/environment` (CEL compile/eval with cost limits), `k8s.io/apiserver/pkg/admission/initializer` (informers, clients, feature gates). Register in `pkg/kubeapiserver/options/plugins.go`, ordered immediately after `ValidatingAdmissionPolicy` and before `ValidatingAdmissionWebhook`; included in the default-on set but inert unless the feature gate is enabled (same pattern as `MutatingAdmissionPolicy` was during Alpha).
- **Rationale**: The plugin needs `k8s.io/kubernetes/pkg/credentialprovider` (docker-config keyring with host matching) and Pod-specific logic; AGENTS.md forbids importing `k8s.io/kubernetes` from staging, so the plugin must live in-tree. Other kube-apiserver-only plugins (`imagepolicy`, `podsecurity`) follow the same layout. It is a validating plugin (FR-010: never mutates), so it runs in the validating phase after all mutations are final.
- **Alternatives considered**:
  - Instantiate `generic.Plugin[H]` from `policy/generic` – its `Dispatcher`/`Source` are built around `paramKind`, dynamic informers and per-resource rule matching. Our dispatch is Pod-only, typed params, and needs outbound I/O with a single per-Pod deadline. Reuse at the "matching + CEL" layer is cheaper than bending the generic dispatcher. Revisit in Beta if the generic layer grows a hook for async evaluators.
  - Extend `ValidatingAdmissionPolicy` with a CEL `verifyImage()` function – puts network I/O inside CEL evaluation, breaks CEL cost estimation, and VAP bindings can override `validationActions` (violates FR-007).

## R5. Signature/attestation library dependency

- **Decision**: **No new third-party dependencies.** Implement a narrow, in-tree verifier under `plugin/pkg/admission/imageverification/internal/` using: Go stdlib (`crypto/ecdsa`, `crypto/ed25519`, `crypto/rsa`, `crypto/x509`, `encoding/asn1`, `net/http`), already-vendored `github.com/distribution/reference` (parsing/normalisation), `github.com/opencontainers/go-digest` and `github.com/opencontainers/image-spec` (manifests, referrers index; promote from indirect to direct via `hack/pin-dependency.sh` + `hack/update-vendor.sh`), `golang.org/x/mod/sumdb/tlog` + `golang.org/x/mod/sumdb/note` (RFC 6962 inclusion proofs and signed checkpoints), `golang.org/x/sync/singleflight`. **(confirm in KEP)**
- **Scope of the in-tree verifier** (only what FR-012/FR-015/FR-016 need):
  - cosign "simple signing" payloads (`application/vnd.dev.cosign.simplesigning.v1+json`) with `critical.image.docker-manifest-digest` binding.
  - DSSE envelopes containing in-toto Statements (v0.1 and v1) for attestations; subject digest check (D9).
  - Legacy cosign Rekor bundle annotation (`dev.sigstore.cosign/bundle`: SET over canonical JSON) and Sigstore bundle v0.1–v0.3 JSON (`application/vnd.dev.sigstore.bundle*+json`) with inclusion proof + checkpoint.
  - Fulcio certificate chain validation at the tlog `integratedTime`; issuer from OID `1.3.6.1.4.1.57264.1.8` (fallback `…1.1`), subject from SAN URI/email.
- **Rationale**: `sigstore-go` + `go-containerregistry` would add on the order of 40+ modules (TUF client, protobuf-specs, in-toto, securesystemslib, timestamp-authority, …) to kube-apiserver's dependency graph, every one of which becomes a Kubernetes-maintained supply-chain and CVE-response surface. The verification paths actually required are small and well specified. Verification is fully **offline** against embedded tlog evidence, so the API server never contacts Rekor/Fulcio at admission time — this removes an entire SSRF and availability surface (D6).
- **Out of scope for Alpha** (recorded, not silently dropped): SCT verification of Fulcio certificates (not required by FR-016), RFC 3161 timestamp-authority evidence, online Rekor lookup for signatures without embedded tlog evidence (such signatures fail verification with an actionable message), Notary v2 (spec Assumptions), TUF-based trust-root refresh.
- **Alternatives considered**: `sigstore-go` (most complete, heaviest; candidate for Beta if sig-arch accepts the dependency set; the verifier sits behind an internal interface so it can be swapped). `go-containerregistry` for registry I/O (convenient, but its default transport and auth keychains try credentials in ways that conflict with D7/FR-028 and would need wrapping anyway).

## R6. Trust roots and the default trust root

- **Decision**: A trust root is the Sigstore `TrustedRoot` JSON document (`application/vnd.dev.sigstore.trustedroot+json;version=0.1`): CA certificate chains with validity windows, transparency-log public keys with log IDs. Sources:
  1. API server default: plugin config `defaultTrustRoot.file` (path, reloaded on change via `k8s.io/apiserver/pkg/server/dynamiccertificates`-style file watching). If unset, an embedded snapshot of the public-good Sigstore trusted root, refreshed each Kubernetes release, is used (FR-018 shipping value).
  2. `ClusterImageTrustBundle`/`ImageTrustBundle` `spec.trustedRoot` — either inline JSON, or `url` (HTTPS GET, egress-guarded, allow-listed for namespaced bundles, size-limited, cached for the cache TTL, identity = SHA-256 of fetched bytes).
- **Rationale**: Offline verification (R5) means the only "trust-root endpoint" ever contacted is the optional `url` of a trust bundle, so FR-018/FR-019/FR-030 reduce to one well-defined outbound call. Air-gapped clusters (Helios Bank) use inline or file-based roots; no public internet needed.
- **Alternatives considered**: Online TUF client against `tuf-repo-cdn.sigstore.dev` (correct long-term answer, needs `go-tuf`; deferred to Beta with R5). Stale-snapshot risk of embedded root is mitigated because operators can override via file and the snapshot is release-refreshed.

## R7. Reference normalisation and pattern grammar (FR-005, FR-017)

- **Decision**:
  - Normalise with `reference.ParseNormalizedNamed` (from `github.com/distribution/reference`), then additionally lower-case the host, strip `:443`, and map `index.docker.io`/`registry-1.docker.io` → `docker.io`. Canonical string: `host/path[:tag][@sha256:hex]`. When both tag and digest are present the tag is dropped for verification (spec edge case "Mixed references").
  - Image patterns: segment-based matcher over `host` and `/`-separated path. `*` = one path segment (no `/`, `:`, `@`); `**` = zero or more full path segments; host component is literal or a single leading `*.` label wildcard (never spans `/` or `:`); anchored; patterns are themselves normalised at write time (so `nginx` in a pattern means `docker.io/library/nginx`).
  - Keyless subject: anchored matcher; `*` = one or more chars excluding `/`, `@`, `:` (FR-017). Additionally `**` = one or more chars of any kind, allowed **only as the final token** and only directly after a literal ending in `/` (e.g. `https://github.com/acme/**`). The literal before any wildcard must end with a separator (`/`, `@`, `.`, `:`), or the wildcard must be immediately followed by one (so `*@acme.com` is valid). Wildcard-only subjects (`*`, `**`, `*@*`) are rejected at write time. Issuer: exact byte equality.
  - **Spec inconsistency resolved here**: US4 scenario 1 expects `https://github.com/acme/*` to match `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main`, but FR-017 says `*` does not cross `/` or `@`, so under FR-017 it cannot. FR-017 is the security requirement (D8) and wins; the `**` suffix form gives operators the "anything under this org" behaviour while still guaranteeing `acme/**` never matches `acme-evil/…` or `acme.evil.example/…`. Tests and quickstart use `https://github.com/acme/**` for scenario 1. The spec's US4 example should be updated accordingly (flag for `/speckit-analyze`).
- **Rationale**: Hand-rolled glob semantics avoid `path.Match`/`filepath.Match` surprises (`*` in `path.Match` crosses `.` and `-`, enabling `acme-evil`). Normalising patterns too means operators cannot accidentally write a pattern that misses the canonical spelling.
- **Alternatives considered**: Regex patterns (too easy to write unanchored); `path.Match` (wrong separator semantics, D8).

## R8. Registry access, referrers, and the tag convention (FR-014)

- **Decision**: Minimal OCI distribution client (`internal/registry`): `HEAD/GET /v2/<name>/manifests/<ref>` (tag→digest for Warn/Audit only, FR-011), `GET /v2/<name>/referrers/<digest>?artifactType=…` (OCI 1.1), fallback to referrers tag schema (`sha256-<hex>`), and cosign tag convention (`sha256-<hex>.sig`, `.att`). Blob GETs for signature/attestation layers verify the content digest before parsing. Docker/OCI token auth: `WWW-Authenticate: Bearer realm=…`; the realm is an outbound destination derived from a registry response, so it is subject to the egress guard **and** registry credentials are only sent to a realm whose host equals the registry host or is listed in the same credential entry's `hosts` (prevents D7 leakage via a malicious realm).
- **Rationale**: Covers both mechanisms in FR-014 with a few hundred lines; keeps credential flow fully under our control for FR-028.
- **Alternatives considered**: `go-containerregistry` (R5). Contacting only referrers API – excludes Docker Hub and other registries that rely on the tag convention.

## R9. Outbound network guard (FR-026, FR-027, FR-031)

- **Decision**: A dedicated `http.Transport` per plugin with:
  - `DialContext` using a `net.Dialer.Control` hook that rejects the **resolved** IP if it is loopback, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), unspecified, multicast, RFC 1918/ULA, CGNAT (`100.64/10`), or the cluster service CIDR — unless contained in `egress.allowedInternalCIDRs`. Applies on every dial, hence every redirect hop and DNS answer (defeats DNS rebinding).
  - HTTPS only (TLS 1.2+); system roots plus optional `registryCABundleFile`.
  - `CheckRedirect`: max `limits.maxRedirects` (default 5), HTTPS only; `Authorization` stripped on cross-host hop (stdlib default, asserted in tests).
  - `io.LimitReader` on every body (`limits.maxDocumentBytes`, default 4 MiB; `limits.maxAttestationBytes`, default 16 MiB for SBOM-size predicates); counts of referrers/signatures/attestations capped (defaults 128/32/64) — exceeding any is a *verification failure* (infra class, governed by failure policy).
  - Proxy: honours `HTTPS_PROXY` only if `egress.useEnvironmentProxy: true` (default false); when a proxy is used, the guard checks the target host's resolved addresses before issuing the request. **(confirm in KEP)**
- **Rationale**: Spec requires the check on the resolved address and every hop; a dial-level hook is the only place that sees both. RFC 1918 is blocked by default because in-cluster services are typically there; air-gapped registries on private IPs are enabled by listing CIDRs (spec Assumptions).
- **Alternatives considered**: Pre-resolution hostname check only (TOCTOU / rebinding). Reusing kube-apiserver egress selector (designed for control-plane→cluster traffic, not internet egress policy).

## R10. Credentials (FR-028, D7)

- **Decision**: Per registry host, build an ordered candidate list:
  1. Pod `spec.imagePullSecrets` and the Pod's ServiceAccount `imagePullSecrets` (both read from the Pod's namespace via the loopback client with an in-request GET and a short TTL cache; no cluster-wide Secret informer), parsed with `k8s.io/kubernetes/pkg/credentialprovider` `BasicDockerKeyring`, using only entries whose key matches the image host per its existing matching rules.
  2. API-server credentials from plugin config `registryCredentials[]` (`hosts` + `dockerConfigFile`), used **only** if the image host is in that entry's `hosts`.
  3. Anonymous.
  The first candidate that does not get `401/403` is used; candidates never cross hosts. Exec credential-provider plugins (kubelet style) are deferred to Beta.
- **Rationale**: Satisfies FR-028 exactly. Avoids a cluster-wide Secret informer in kube-apiserver (memory + blast radius). Note: a Pod author can only reference pull secrets in their own namespace, which they can already read for pulling.
- **Alternatives considered**: Secret informer (cost); sequential try of all known creds (D7 explicitly forbids).

## R11. Cache design (FR-020–FR-022, D2)

- **Decision**: `k8s.io/apimachinery/pkg/util/cache.LRUExpireCache` (bounded, default 10 000 entries) keyed by a struct hashed to a string: `{digest, policyUID, policyGeneration, bindingKind, bindingUID, bindingGeneration, bundleKind, bundleUID, bundleGeneration, trustRootID}` where `trustRootID` = SHA-256 of the effective trusted-root bytes. Values: `Verified`/`NotVerified{reason}` with TTL `cacheTTL` (default 5m); infra failures stored as `Unavailable{reason}` with TTL `min(10s, cacheTTL)` and **never** read as allow. `singleflight` on the key de-duplicates concurrent verifications. Trust-bundle strategies set `metadata.generation` and bump it on spec change so generation is a reliable version for every keyed object.
- **Rationale**: Generation (not resourceVersion) avoids invalidation on status/metadata-only writes while still changing on every spec change (SC-006). UIDs prevent delete/recreate collisions.
- **Alternatives considered**: Key by digest+policy only (PRD; rejected by D2). Per-namespace shards (D10: not needed).

## R12. Timeouts and concurrency (FR-023, SC-003, SC-004)

- **Decision**: One `context.WithTimeout(ctx, verificationTimeout)` (default 10s) per admission request covering all (policy, binding, image) work; images verified in parallel with a per-request worker limit (default 8) and a global semaphore (default 64 concurrent outbound verifications) so a slow registry cannot starve the API server. Requests without in-scope images return before any of this is allocated (matching runs first, pure in-memory). If the request context deadline is shorter than `verificationTimeout`, the shorter wins.
- **Rationale**: FR-023 bounds total per-Pod latency independent of image count; SC-003 "timeout + 1s" leaves slack for the rest of admission.

## R13. CEL rule environment (FR-012, FR-013)

- **Decision**: Rule expressions compiled with the apiserver CEL environment (`k8s.io/apiserver/pkg/cel/environment`, `NewExpressions` compatibility version, standard per-expression and per-call cost limits as VAP). Variables:
  - `image` — `{reference, registry, repository, tag, digest, pinned}`
  - `signatures` — list of `{keyID?, issuer?, subject?, integratedTime?}` for signatures that verified
  - `attestations` — `map(string, list(dyn))` from predicate type → list of predicates, **containing only attestations that passed FR-012(b)**
  - `object` / `namespaceObject` — the Pod and its Namespace (as VAP), for context-dependent rules.
  Rules are type-checked at write time (FR-008); runtime errors are treated as rule failure (deny under Enforce), never as allow.
- **Rationale**: Matches operators' existing VAP CEL experience; `dyn` predicates satisfy FR-013 without schema registration.

## R14. Validation actions, enforcement points, Pod coverage (FR-004, FR-007)

- **Decision**: `validationActions` and `failurePolicy` exist **only** on `ImageVerificationPolicy`. The plugin handles `pods` CREATE/UPDATE and `pods/ephemeralcontainers` UPDATE. On UPDATE, the set of images to verify is `images(new) \ images(old)` by canonical reference; if empty, the plugin returns immediately (FR-004). Static mirror Pods (annotation `kubernetes.io/config.mirror`) are skipped and the limitation documented (spec Edge Cases).
- **Rationale**: Only new/changed images need verification; unchanged images were admitted earlier.

## R15. Tag references (FR-011, D1)

- **Decision**: Enforce + tag-only ⇒ deny without network access, message: `image "<ref>" must be referenced by digest (e.g. <ref>@sha256:...) to satisfy ImageVerificationPolicy "<name>"`. Warn/Audit ⇒ resolve via `HEAD manifests/<tag>` (`Docker-Content-Digest`, falling back to hashing the GET body), verify that digest, mark `pinned=false`.
- If a policy has multiple actions (e.g. `[Warn, Audit]`) the pinning rule applies only when `Enforce` is present.

## R16. Multi-tenant semantics (FR-006, FR-019, FR-024, D4–D6)

- **Decision**:
  - Every (policy, binding) pair is evaluated independently; overall outcome = most restrictive across pairs (deny > fail-open/warn > allow).
  - `LocalImageVerificationPolicyBinding` only applies to Pods whose namespace equals its own; its `matchResources.namespaceSelector` is rejected by validation (only `objectSelector` allowed).
  - A local binding referencing a policy with `tenantTrust: Forbid` and a `trustBundleRef`: rejected at write time by a best-effort strategy check using the policy lister; at admission time (authoritative, handles races) the pair is evaluated as **misconfigured ⇒ deny under Enforce in that namespace only**, with reason `BindingMisconfigured`; it never contributes an allow.
  - Namespaced `ImageTrustBundle.spec.trustedRoot.url` must match `egress.allowedTrustRootURLPrefixes` (FR-030; empty list ⇒ forbidden). Checked at admission time only: registry validation has no access to admission-plugin config, and HA API servers could disagree. Write-time validation still enforces HTTPS and URL syntax (FR-008). A disallowed URL fails verification with an actionable message (spec US3 scenario 7).
  - Skip annotation `image-verification.k8s.io/skip: "true"` honoured only when the policy sets `honorNamespaceSkipAnnotation: true`; outcome recorded as `exempt`.
- **Rationale**: Directly implements D4–D6. Fail-closed for misconfigured tenant bindings only hurts the tenant's own namespace, which is the namespace owner's choice.

## R17. Observability (FR-032–FR-034)

- **Decision**:
  - Audit annotation key `image-verification.k8s.io/decision`, value: compact JSON array (one element per evaluated pair), capped at 8 KiB with an explicit `"truncated":true` marker.
  - Warnings via `warning.AddWarning`; de-duplicated by `(ownerUID, pod-template-hash|controller-revision-hash, policy, image digest, reason)` in an LRU for the cache TTL (FR-033).
  - Metrics (`component-base/metrics`, namespace `apiserver`, subsystem `image_verification_policy`, `StabilityLevel: ALPHA`):
    - `decisions_total{policy, enforcement_action, result}`
    - `fail_open_total{policy}`
    - `cache_requests_total{result="hit|miss|negative_hit"}`
    - `verification_duration_seconds{result}` (histogram)
    - `outbound_requests_total{kind="registry|trust_root", code}` (code bucketed: 2xx/3xx/4xx/5xx/error)
  - Policy name is used as a label, consistent with existing VAP metrics (cluster-scoped, operator-controlled cardinality). No image/digest/namespace/binding labels (FR-034).
- **Rationale**: Mirrors `apiserver_validating_admission_policy_*` naming.

## R18. Feature gate and serving

- **Decision**: `ImageVerificationPolicy` in `pkg/features/kube_features.go` (Alpha, default false, `version.MustParse("1.37")` — set to the actual next release at implementation time). Storage for the five kinds is registered only when the gate is on **and** `admissionregistration.k8s.io/v1alpha1` is enabled via `--runtime-config`. The plugin's `ValidateInitialization`/`Admit` are no-ops with the gate off. Also add to `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` via `hack/update-featuregates.sh`.

## R19. Testing strategy

- **Decision**:
  - Unit tests per internal package (reference normalisation table incl. evasion spellings; pattern/identity matchers incl. D8 negatives; verifier with fixtures generated at test time using ephemeral ECDSA keys and an in-memory fake CA + fake tlog; egress guard with fake resolver; cache key completeness test that mutates every key field).
  - Fake OCI registry (`httptest.NewTLSServer`) in `plugin/pkg/admission/imageverification/internal/testing/` supporting referrers, tag convention, token auth, redirects, slow/oversized responses.
  - Admission plugin tests (`admission_test.go`) for the decision matrix.
  - Integration: `test/integration/apiserver/cel/imageverificationpolicy_test.go` (alongside existing VAP/MAP integration tests) – real apiserver, fake registry on loopback (exercises `allowedInternalCIDRs`), tenant isolation suite (SC-005), cache invalidation (SC-006), fail-open correlation (SC-007).
  - e2e (`test/e2e/apimachinery/imageverificationpolicy.go`, `[Feature:ImageVerificationPolicy] [FeatureGate:ImageVerificationPolicy] [Alpha]`): keyless verification of a `registry.k8s.io` image, which the Kubernetes release process signs with cosign keyless.
  - Benchmark for the no-in-scope-image path (SC-004) next to `policy_benchmark_test.go` style.
