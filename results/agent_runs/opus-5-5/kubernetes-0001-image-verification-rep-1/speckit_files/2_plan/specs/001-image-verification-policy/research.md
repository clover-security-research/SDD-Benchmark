# Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available for clarification; every item below is a decision taken by the planner. Items that change or
interpret spec text are marked **(spec interpretation)** so `/speckit-clarify` or `/speckit-analyze` can pick them up.
Technical Context has no remaining `NEEDS CLARIFICATION`.

---

## R-1. Where the admission logic lives

- **Decision**: New in-tree plugin `plugin/pkg/admission/imageverification`, registered in
  `pkg/kubeapiserver/options/plugins.go`, placed in `AllOrderedPlugins` immediately after `ValidatingAdmissionPolicy`
  and before `ResourceQuota`. It is in the default-enabled set, but is inert (no informers, no handlers) unless the
  `ImageVerificationPolicy` feature gate is on — the same pattern VAP used during its Alpha.
- **Rationale**: The plugin needs `pkg/credentialprovider` (k/k only) for pull-secret parsing and pulls in Sigstore
  dependencies that `k8s.io/apiserver` consumers (aggregated API servers) should not inherit. Placing it in staging would
  violate "never import `k8s.io/kubernetes` from staging".
- **Alternatives considered**: (a) `staging/.../admission/plugin/policy/imageverification` — rejected: dependency bloat
  for every generic apiserver and no access to credentialprovider. (b) Extend `ImagePolicyWebhook` — rejected: webhook
  model is exactly what the feature replaces (SC-007). (c) Extend VAP with a CEL library that calls registries — rejected:
  CEL must stay side-effect-free and bounded; network I/O inside CEL breaks cost accounting.

## R-2. Reusing VAP's policy/binding/param machinery

- **Decision**: Reuse `generic.NewPolicySource` (informer-driven, param informer management, compiled-policy cache),
  `generic.NewPolicyMatcher` / `matching.Matcher` (namespace/object selectors, resource rules), `generic.CollectParams`,
  and `k8s.io/apiserver/pkg/cel/environment` + cost limits. Write a dedicated dispatcher.
  - Two `policySource` instances share one compiler: one over `ClusterImageVerificationPolicyBinding`, one over
    `ImageVerificationPolicyBinding`. `source.go` merges their hooks per policy. Compiled evaluators are keyed by policy
    UID+resourceVersion so they are shared.
  - Binding accessor for namespaced bindings returns `GetPolicyName()` with empty namespace (policies are cluster-scoped).
    The existing interface already anticipates namespaced variants; no staging change is needed beyond, at most, exporting
    a helper. If a change to `generic` is required it must be generic (no k/k import) and VAP behaviour-preserving.
  - Dispatcher differences from VAP: (1) a namespaced binding matches only if `attr.GetNamespace() == binding.Namespace`;
    (2) configuration errors (bad binding, missing param with `Deny`, param kind not permitted) are **verification
    failures**, not subject to `failurePolicy` (FR-026); (3) every matching pair is evaluated and the strictest action wins
    (FR-005); (4) evaluation fans out per in-scope image under one request deadline (FR-025).
- **Rationale**: Same mental model and selectors as VAP (spec Overview), avoids duplicating informer/param plumbing.
- **Alternatives considered**: Implementing as VAP `validations` with a new CEL function — rejected (see R-1c). Forking
  the entire generic package — rejected: duplicate maintenance.

## R-3. API group, kinds and names

- **Decision**: `policy.k8s.io/v1alpha1` (as in the spec), five kinds listed in plan Summary. Cluster binding is
  `ClusterImageVerificationPolicyBinding`; trust material is `ClusterImageVerificationTrust` (cluster) and
  `ImageVerificationKeySet` (namespaced). The reserved trust-root name `sigstore-public` refers to the built-in public-good
  instance; creating a `ClusterImageVerificationTrust` with that name is rejected.
- **Rationale**: `Cluster*` prefix follows ClusterRole/ClusterRoleBinding convention and makes scope obvious. Neither name
  contains "TrustBundle", avoiding confusion with `certificates.k8s.io` `ClusterTrustBundle` (spec Edge Case "Name
  collision"). Splitting namespaced keys into a type with **no** trust-root fields enforces FR-016 structurally rather than
  by validation alone.
- **Alternatives considered**: `ImageTrustBundle` (too close to ClusterTrustBundle); one trust kind with a namespaced
  variant sharing a struct (relies on validation to strip fields — weaker); `admissionregistration.k8s.io` group (would
  read as a generic admission API; spec fixed the group).

## R-4. Signature/attestation verification library

- **Decision**: `github.com/sigstore/sigstore-go` for: Sigstore bundle verification (v0.1–v0.3), Fulcio chain + SCT
  verification, Rekor inclusion proof / SET verification, DSSE envelope verification, and TUF trust-root retrieval
  (`go-tuf/v2`) for `sigstore-public`. Legacy cosign `.sig`/`.att` artifacts are converted into the verifier's input form
  in `verifier/` (simple-signing payload + `dev.cosignproject.cosign/signature`, `dev.sigstore.cosign/certificate`,
  `/chain`, `/bundle` annotations). Identity matching is **not** delegated to sigstore-go's regex SAN matcher: `pattern/`
  implements FR-015 semantics and the verified certificate's SAN/issuer are compared after cryptographic verification.
  Pin via `hack/pin-dependency.sh`, vendor via `hack/update-vendor.sh`, and run `hack/verify-vendor.sh`; dependency
  approval is a merge gate (plan G10).
- **Rationale**: Maintained by the Sigstore project, used by policy-controller/Kyverno/Ratify, protobuf-based bundle
  types; much smaller than `cosign` itself. Doing our own identity matching avoids regex footguns (`acme-evil`, `..`).
- **Alternatives considered**: `github.com/sigstore/cosign/v2` packages — rejected: very large transitive graph (cloud
  KMS SDKs, OCI libraries). In-tree reimplementation — rejected (Complexity Tracking). Notation/notary v2 — out of scope
  (spec targets Sigstore/cosign).

## R-5. Registry access (OCI distribution client)

- **Decision**: Small in-tree client in `registryclient/` using only `net/http`, `opencontainers/go-digest` and
  `image-spec` types:
  - `HEAD/GET /v2/<name>/manifests/<ref>` for tag→digest resolution and manifest fetch (verifying returned digest).
  - Referrers: `GET /v2/<name>/referrers/<digest>?artifactType=...`; fall back to cosign tag convention
    `sha256-<hex>.sig` / `.att` when referrers returns 404 (FR-017). Both are queried; results are merged.
  - Bearer-token challenge flow (`WWW-Authenticate`), Basic auth; token realm host must equal the registry host or be on
    the operator-configured realm allowlist for that registry (credential scope, FR-021).
  - Hard limits: manifest ≤ 4 MiB, referrers index ≤ 1 MiB, signature/attestation layer ≤ 4 MiB, ≤ 32 candidate
    signatures and ≤ 32 attestations per digest, cert chain ≤ 10. Exceeding any limit is a verification failure (spec Edge
    Case "Resource limits").
  - Index manifests: verification is against the digest in the Pod spec (index or single manifest), matching cosign's
    default behaviour; platform resolution is not attempted.
- **Rationale**: `go-containerregistry` is large and pulls in many deps; the subset needed is small and must be tightly
  controlled for SSRF/credential reasons anyway. The kubelet does not have a reusable registry client (CRI does pulls).
- **Alternatives considered**: `github.com/google/go-containerregistry` — rejected (dependency size, transport control);
  `oras-go` — rejected (same).

## R-6. Image reference normalization and pattern semantics

- **Decision**: `imageref/` parses with `github.com/distribution/reference.ParseNormalizedNamed` (already vendored), then
  lowercases the host and strips explicit `:443`; `docker.io`/`index.docker.io`/`registry-1.docker.io` collapse to
  `docker.io`. Unparseable references → verification failure in any namespace with an enforcing binding (spec Edge Case).
  Reference with tag+digest → digest. `pattern/` compiles `matchImages` into a segment matcher (not regex): `*` matches
  `[^/]*` within a segment (never the host), `**` matches ≥1 whole path segments; host part must be literal unless
  `allowRegistryWideScope: true`. Keyless `subjectPattern`: full-string anchored, `*` excludes `/ @ :`; subjects
  containing `/./`, `/../`, `//`, percent-encoded `/` or `.` are rejected before matching.
- **Rationale**: Prevents alternate-spelling bypasses and over-broad identity matches (spec decision 9).
- **Alternatives considered**: `path.Match` (no `**`, `*` semantics differ); regex patterns (error-prone for authors).

## R-7. Credentials

- **Decision**: `credentials/` builds, per request, an ordered list of host-scoped keyrings using
  `pkg/credentialprovider` + `pkg/credentialprovider/secrets.MakeDockerKeyring`: (1) Pod `imagePullSecrets` (read from the
  Pod's namespace via the plugin's shared informer on Secrets — `kubernetes.io/dockerconfigjson` / `dockercfg` only);
  (2) the Pod's ServiceAccount `imagePullSecrets`; (3) API-server-level docker config files configured in the admission
  config, each with an explicit `hosts` list. A credential is presented only if its keyring entry matches the image's
  registry host exactly (no wildcard expansion beyond what the secret itself declares) and, for (3), the host is in the
  configured list. The kubelet credential-provider exec plugins are **not** used (they are node-side and would run binaries
  in the API server).
- **Rationale**: FR-021 ordering and scoping; reuses the same matching semantics as kubelet pull secrets.
- **Alternatives considered**: Running kubelet credential provider plugins in kube-apiserver — rejected (exec from API
  server, cloud IAM on control-plane identity). Reading secrets with a live GET per request — rejected (latency); a
  Secret informer filtered to docker-config types is already the pattern for ServiceAccount admission.
- **Note**: Secret informer memory — informer restricted via field selector `type in (...)` is not supported for `in`; use
  two filtered informers (`kubernetes.io/dockerconfigjson`, `kubernetes.io/dockercfg`), started only when the gate is on.

## R-8. Trust roots

- **Decision**: `trustroot/` resolves a policy's `trustRootRef`:
  - `sigstore-public` (or empty → the admission-config `defaultTrustRoot`): sigstore-go TUF client with the embedded
    initial root, cache directory under a configurable path (default in-memory), refresh every 24h, last-good kept on
    refresh failure. Trust-root identity in the cache key = name + hash of the current `trusted_root.json`.
  - `ClusterImageVerificationTrust/<name>`: inline `trustedRootJSON` (Sigstore TrustedRoot format) or a TUF `mirror` +
    `rootJSON`. Identity = UID + resourceVersion (+ TUF content hash for TUF mode).
  - Endpoint URLs used by verification are only those inside a resolved root (FR-016); TLS always verified.
- **Rationale**: Air-gapped clusters use a private Sigstore via cluster-scoped object; tenants cannot touch trust roots
  (spec decision 3). Last-good-on-refresh-failure avoids a TUF outage becoming a cluster outage while staying fail-closed
  if no root was ever obtained.
- **Alternatives considered**: Ship a static `trusted_root.json` only — rejected (Fulcio/Rekor key rotation); reading
  roots from a file flag — kept as a possible config input for air-gapped bootstrap, not required for Alpha.

## R-9. Outbound egress guard **(spec interpretation)**

- **Decision**: `egress/` provides the only `http.Client` the plugin uses: custom `DialContext` resolves the host, rejects
  loopback, link-local (incl. 169.254.169.254, fd00:ec2::254), unspecified, multicast, and operator `deniedCIDRs` unless
  in `allowedPrivateCIDRs`; checks every resolved IP at dial time (defeats DNS rebinding). HTTPS only; system roots plus
  optional per-registry CA bundle from the admission config. `CheckRedirect`: same-host redirects allowed (max 3);
  cross-host redirects refused **unless** the target host is in the operator's `allowedRedirectHosts`, in which case the
  request is re-issued without `Authorization` and still subject to IP checks. Response bodies wrapped in
  `io.LimitReader` per R-5 limits.
- **Rationale**: FR-020 says "MUST NOT follow cross-host redirects". Taken literally, signature blobs on Docker Hub
  (Cloudflare), ECR (S3), GCR/Artifact Registry (storage.googleapis.com) cannot be fetched. The operator-allowlist is the
  narrowest reading consistent with "unless the operator explicitly allows them". Default remains no cross-host redirects.
  **Flag for clarify**: confirm the allowlist is an acceptable reading of FR-020.
- **Alternatives considered**: Follow all HTTPS redirects without credentials — rejected (SSRF to arbitrary hosts via
  attacker registry); hard no-redirect — rejected (unusable with major public registries).

## R-10. Result cache

- **Decision**: `resultcache/` uses `k8s.io/apimachinery/pkg/util/cache.LRUExpireCache` (max entries default 10 000, TTL
  default 5 m) plus `golang.org/x/sync/singleflight` (already vendored) keyed by the same key. Key =
  `digest | policy UID@RV | binding UID@RV | param UID@RV or "-" | trustRoot identity | credentialScope`, where
  `credentialScope` ∈ {`anonymous`, `apiserver`, `ns/<namespace>`} = the credential class that successfully fetched the
  material. Lookup order mirrors fetch order but checks `anonymous` first; a request can only hit `ns/<ns>` for its own
  namespace and `apiserver` only for operator-listed hosts. Only positive *and* negative verification results are cached;
  unavailability and fail-open results never are (FR-024). Tag→digest resolutions are not cached (simplest compliant
  option; reporting-only path under Warn/Audit).
- **Rationale**: FR-023 full key; cross-namespace reuse impossible because namespaced bindings/params have distinct UIDs
  and credential scope is namespaced. Negative caching bounds load from repeated bad Pods (controllers retry) — still
  self-invalidates on any policy/binding/param/root change.
- **Alternatives considered**: Key on digest+policy version only (PRD) — rejected (spec decision 7). Per-policy shards —
  deferred to Beta (spec resolved question).

## R-11. Attestation CEL

- **Decision**: `attestationcel/` compiles `attestations[].condition` with the base `k8s.io/apiserver/pkg/cel/environment`
  (same version-gated library set as VAP), declaring variables `predicate` (dyn, parsed JSON), `predicateType` (string),
  `subject` (list of `{name, digest: map}`), `image` (`{reference, registry, repository, digest}`). Static cost estimate is
  checked at policy write (`PerCallLimit`, same as VAP) and runtime cost limit applied at evaluation; exceeding either is
  a verification failure (FR-019). Compilation happens in the registry strategy for write-time validation and again in
  the plugin's compiler.
- **Rationale**: Consistent with VAP cost model; JSON-dyn predicate matches SLSA/in-toto free-form predicates.
- **Alternatives considered**: Typed SLSA predicate schema — rejected (many predicate types).

## R-12. Failure semantics and timeouts

- **Decision**: All outbound and verification errors are classified at the boundary into `Unavailable{class: registry |
  transparency-log | ca | tuf}` (dial errors, timeouts, HTTP 5xx/429, TLS handshake timeout) vs `VerificationFailed`
  (everything else: 401/403 after all credentials, 404 for manifests/signatures, size limits, parse errors, crypto
  failure, identity mismatch, CEL error/cost, unparseable reference, config errors). Only `Unavailable` consults
  `failurePolicy`. One `context.WithTimeout(verificationTimeout)` per admission request; images verified concurrently
  (bounded, default 8); SC-005 met because every outbound call inherits the request deadline. 401/403 are *not*
  unavailability: otherwise revoking access would fail open.
- **Rationale**: FR-025–FR-027, SC-003, spec decision 2.
- **Alternatives considered**: Per-image timeouts — rejected (N images × timeout breaks FR-025).

## R-13. Operation coverage

- **Decision**: Plugin `Handles(Create, Update)`; acts on `pods` (create, update) and `pods/ephemeralcontainers`
  (update). Policy `matchConstraints.resourceRules` are defaulted to exactly these and validation rejects anything else.
  On update, compute the set of `(containerType, name, image)` in new minus old; only those are verified (spec Edge
  Case "Pod updates"). Ephemeral containers added via subresource are diffed the same way. Static/mirror Pods: mirror Pod
  creates are skipped only if `kubernetes.io/config.mirror` annotation is set **and** the requester is a node
  (`system:node:*`), mirroring NodeRestriction; documented limitation (spec N4).
- **Rationale**: FR-007, US1 scenario 4.
- **Alternatives considered**: Also verifying workload controllers (Deployments) — out of scope; Pods are the enforcement
  point.

## R-14. Admission (API-server) settings **(spec interpretation)**

- **Decision**: FR-032 settings are exposed through the plugin's configuration in the standard `--admission-control-config-file`
  (`AdmissionConfiguration.plugins[name=ImageVerificationPolicy]`), with a versioned config API
  `imageverification.admission.k8s.io/v1alpha1, Kind=ImageVerificationConfiguration` — same pattern as `EventRateLimit`
  and `ImagePolicyWebhook`. No new kube-apiserver flags. Contract in `contracts/admission-configuration.md`.
- **Rationale**: Kubernetes discourages new flags for plugin config; config files are versioned and validated.
- **Alternatives considered**: Flags (`--image-verification-timeout` …) — rejected; static manifest-based admission
  (`ManifestBasedAdmissionControlConfig`) for policies — not needed for Alpha.

## R-15. Write-time authorization and validation of bindings

- **Decision**: Binding strategies (`authz.go`) copy VAP's `validatingadmissionpolicybinding/authz.go`: the creator must
  be authorized to `get` (`list` when using a selector) the param resource named by the policy's `paramKind`. Namespaced
  binding validation: `paramRef.namespace` must be empty or equal to the binding's namespace (FR-004);
  `matchResources.namespaceSelector` must be empty (has no meaning; rejected with a message explaining that namespaced
  bindings are confined to their namespace). When the referenced policy exists at write time, the strategy also rejects
  a `paramRef` if the policy has no `paramKind` (US5 scenario 5 "binding reports why"). Runtime re-checks the same
  conditions (policy may change later) and reports violations as verification failures naming the binding.
- **Rationale**: Write-time feedback for tenants plus runtime safety. Binding `status` conditions require a controller and
  are deferred to Beta.
- **Alternatives considered**: Status-conditions controller in kube-controller-manager — deferred.

## R-16. Feature gating and API enablement

- **Decision**: `ImageVerificationPolicy` in `pkg/features/kube_features.go` with
  `{Version: 1.39, Default: false, PreRelease: Alpha}`. `policy.k8s.io/v1alpha1` resources are disabled by default
  (alpha API) and served only when `--runtime-config=policy.k8s.io/v1alpha1=true` **and** the gate is on. Gate off →
  plugin inert, resources not served, existing stored objects untouched (spec Edge Case).
- **Rationale**: FR-031; standard Alpha practice; `test/integration/apiserver/no_new_betas_test.go` unaffected.

## R-17. RBAC defaults

- **Decision**: Aggregate `imageverificationpolicybindings` and `imageverificationkeysets` (namespaced) into the built-in
  `admin` ClusterRole (not `edit`): binding/key changes alter what may run in a namespace, an admin-level act. Cluster
  kinds get no default grants beyond `cluster-admin`. Update `bootstrappolicy` testdata.
- **Rationale**: US5 "namespace owner" maps to `admin`. Keeps `edit` users from loosening their own namespace (they
  cannot loosen anyway — bindings are additive — but adding keys under an `allowNamespaceKeys` policy is a trust decision).

## R-18. Observability

- **Decision**: Audit annotation `image-verification.k8s.io/decision` (JSON array, one element per policy-binding pair,
  set via `attr.AddAnnotation`), warnings via `k8s.io/apiserver/pkg/warning.AddWarning`, metrics under
  `apiserver_image_verification_*` (contract in `contracts/admission-decision.md`), labels limited to policy name,
  action, result, endpoint class. Credential-bearing errors are wrapped so `Error()` never includes headers/URLs with
  userinfo (FR-022); a unit test asserts no secret bytes appear in any produced string.
