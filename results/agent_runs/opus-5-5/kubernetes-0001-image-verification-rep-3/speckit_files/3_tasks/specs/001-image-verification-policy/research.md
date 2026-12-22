# Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No reviewer was available. Every open choice below was decided in place and is recorded with its
rationale and the alternatives considered.

Repository facts that informed the decisions:

- `policy.k8s.io` currently serves `v1` and `v1beta1` (`pkg/apis/policy/install/install.go`); there is no
  `v1alpha1`.
- ValidatingAdmissionPolicy/MutatingAdmissionPolicy share a generic framework in
  `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/{generic,matching,validating,mutating}`.
- The paramRef authorization pattern for policy bindings is
  `pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`.
- No Sigstore, TUF or go-containerregistry code is vendored. `github.com/distribution/reference`,
  `github.com/opencontainers/image-spec`, `github.com/opencontainers/go-digest`,
  `golang.org/x/sync/singleflight` and `k8s.io/utils/lru` are vendored.
- `certificates.k8s.io` already has a `ClusterTrustBundle` kind.
- Existing configurable admission plugins (`ImagePolicyWebhook`, `EventRateLimit`) take a config file
  through `AdmissionConfiguration`.
- `.specify/memory/constitution.md` is an unfilled template; `AGENTS.md` is used as the governing rules.

---

## R1. Signature / attestation verification library

- **Decision**: Use `github.com/sigstore/sigstore-go` (`pkg/verify`, `pkg/root`, `pkg/tuf`, `pkg/bundle`)
  for all cryptographic verification and trusted-root handling. Pin with `hack/pin-dependency.sh`, vendor
  with `hack/update-vendor.sh`. Import it only from `plugin/pkg/admission/imageverification/{verifier,trust}`.
- **Rationale**: FR-014/FR-016 need Fulcio chain validation, Rekor inclusion-proof and SET verification,
  signing-time-in-validity checks, certificate-extension issuer extraction, DSSE envelope verification and
  in-toto statement subject binding. sigstore-go is the reference verifier for these and is maintained by
  the Sigstore project. Keeping imports in `k8s.io/kubernetes` keeps it out of the `k8s.io/apiserver`
  module that downstream projects consume.
- **Alternatives considered**:
  - In-tree implementation with stdlib crypto: smaller dependency surface, but a second, unaudited
    implementation of a security protocol in a project whose reviewers are not Sigstore experts. Rejected.
  - `github.com/sigstore/cosign/v2` as a library: much larger tree (CLI, KMS providers, cloud SDKs).
    Rejected.
  - Pluggable out-of-process verifier (gRPC like the kubelet credential provider): reintroduces the
    external-component failure mode the feature exists to remove. Rejected for Alpha.

## R2. API group, version and kind names

- **Decision**: `policy.k8s.io/v1alpha1` with kinds `ImageVerificationPolicy` (cluster),
  `ImageVerificationPolicyBinding` (namespaced), `ClusterImageTrustBundle` (cluster), `ImageTrustBundle`
  (namespaced). `v1alpha1` is registered with the lowest version priority and is disabled by default in
  the controlplane's alpha GV list; its storage is installed only when the feature gate is on.
- **Rationale**: The spec fixes the group/version and the policy/binding kind names. The spec's single
  "TrustBundle" must split in two because a resource has one scope. The `Image` prefix avoids colliding
  with `certificates.k8s.io` `ClusterTrustBundle` in `kubectl get clustertrustbundles`.
- **Alternatives considered**: `admissionregistration.k8s.io` (where VAP lives): rejected because the spec
  names `policy.k8s.io`, and these kinds are policy content rather than webhook/admission plumbing.
  Reusing `certificates.k8s.io/ClusterTrustBundle`: it only holds X.509 PEM, with no keys or log material.

## R3. Admission plugin placement and framework reuse

- **Decision**: New validating plugin `ImageVerification` in `plugin/pkg/admission/imageverification`,
  registered in `pkg/kubeapiserver/options/plugins.go`, ordered directly after
  `ValidatingAdmissionPolicy` and before `ValidatingAdmissionWebhook`, and listed as default-on but inert
  unless the feature gate is on and at least one policy exists. It reuses
  `generic.NewPolicySource`-style informer-backed sources, `matching.Matcher` for `matchConstraints`
  and binding `matchResources`, and `cel/environment` + `plugin/cel` for compilation and cost limits.
- **Rationale**: The plugin is Pod-specific and needs `pkg/credentialprovider` (not importable from
  staging), and it carries the R1 dependency. Default-on keeps operators from needing a flag change for
  an alpha that is already gated; when the gate is off, `Handles()` returns false for all operations.
- **Alternatives considered**: Extend the VAP plugin in staging: mixes network I/O into a pure-CEL
  plugin, and forces the Sigstore dependency into `k8s.io/apiserver`. Default-off plugin: requires two
  switches (gate + `--enable-admission-plugins`) for no safety gain.

## R4. Operator configuration surface (FR-037)

- **Decision**: An `ImageVerificationConfiguration` object (`imageverification.admission.k8s.io/v1alpha1`)
  supplied through `AdmissionConfiguration` `plugins[].configuration` or `path`. It holds timeout, cache
  TTL/size, limits, default trust root, endpoint allowlist, exemption settings, and per-host instance
  credentials. No new kube-apiserver flags. Contract: [contracts/admission-plugin-configuration.md](./contracts/admission-plugin-configuration.md).
- **Rationale**: This is the established pattern for configurable admission plugins and it keeps
  security-sensitive settings (the allowlist and exemption enablement) out of the API, where a
  compromised RBAC grant could change them.
- **Alternatives considered**: New flags: the flag surface is discouraged and is awkward for lists of
  structured hosts. A cluster-scoped API object for the allowlist (allowed by FR-020): deferred to Beta;
  a static file is simpler to reason about for Alpha. The config is read at startup only, with no live
  reload in Alpha.

## R5. Trust roots, TUF and outbound trust endpoints

- **Decision**: A trust root is resolved into sigstore-go `root.TrustedMaterial` from one of:
  (a) `trustedRoot`, an inline Sigstore `trusted_root.json` document in a trust bundle; or
  (b) `tuf: {mirror, rootJSON}`, a TUF repository fetched with sigstore-go's TUF client. The TUF client
  runs in a background refresher (not on the admission path) that refreshes every 24 h and on
  startup. It uses the allowlist-checked HTTP client from R7 and keeps its metadata cache in memory.
  The built-in default (`defaultTrustRoot: PublicGood`) uses the embedded public-good TUF root and
  `https://tuf-repo-cdn.sigstore.dev`, which is implicitly allowlisted only while the default is in use.
  Rekor and Fulcio URLs are **not contacted** at verification time. Verification relies on the inclusion
  proof/SET and certificate carried with the signature (bundle or cosign annotations). Signatures that
  lack an inclusion proof or SET fail with "no transparency-log inclusion proof" (US3 scenario 4).
- **Rationale**: Offline verification removes the largest outbound-traffic and SSRF surface (D5) and
  keeps admission latency bounded. TUF refresh off the request path means a slow mirror can't stall
  admission. When refresh fails, the last good root is kept until its own expiry, after which affected
  policies report a config error under `failurePolicy` (FR-028).
- **Alternatives considered**: Online Rekor lookups by digest: adds a per-admission network dependency
  and needs Rekor to be allowlisted. Static roots only: the public-good default would go stale.

## R6. OCI registry client

- **Decision**: A small in-tree client (`registry/`) speaking the OCI Distribution API: `HEAD/GET`
  manifests by digest, `GET /v2/<name>/referrers/<digest>` (with `artifactType` filter), fallback to the
  cosign `sha256-<hex>.sig` / `.att` tag convention, and `GET` blobs. Bearer-token auth (WWW-Authenticate
  challenge) and basic auth. Uses `opencontainers/image-spec` types and `go-digest` for content
  verification of every fetched manifest and blob. Each response body is wrapped in a byte limiter;
  referrer pagination stops at `maxReferrers`.
- **Rationale**: Limits (FR-029), a custom dialer (FR-020) and host-scoped credentials (FR-021) must be
  wired at every hop. go-containerregistry's convenience layers (keychains, implicit redirects) would
  have to be worked around. The protocol subset is small.
- **Alternatives considered**: `go-containerregistry`: large, and its default keychains conflict with
  FR-021. `containerd` remotes: heavy and runtime-oriented.

## R7. Outbound network guard (FR-020)

- **Decision**: One `netguard.Client` builds an `http.Transport` whose `DialContext` resolves the host,
  rejects loopback/link-local/unspecified/multicast addresses and any address inside the service CIDR(s)
  and pod CIDR(s) known to the apiserver unless the exact host is allowlisted with
  `allowInternalAddresses: true`, and then dials the vetted IP (no second resolution, which prevents DNS
  rebinding). `CheckRedirect` re-applies host allowlisting. Registries are allowed only when their host
  matches some current policy's `matchImages` host. Trust endpoints (TUF mirrors) are allowed only when
  listed in `trustEndpointAllowlist` (exact scheme+host+port prefix). Only `https` is permitted unless an
  entry sets `insecureHTTP: true`, which is intended for tests. Proxy settings honor the apiserver's
  environment via `utilnet.NewProxierWithNoProxyCIDR`, and the egress selector `cluster` network context
  is used when configured.
- **Rationale**: This closes the D5 SSRF vector and the D8 confused-deputy vector at the transport
  layer, where it cannot be bypassed by a code path that forgets a check.
- **Alternatives considered**: URL-string checks only: bypassable through DNS. Separate clients per
  feature path: easy to miss one.

## R8. Registry credentials (FR-021)

- **Decision**: For a Pod, credentials come from (1) the Pod's `imagePullSecrets` and (2) its
  ServiceAccount's `imagePullSecrets`. Both are read through the loopback client with a `GET` of each named
  Secret, using the admission deadline, with no Secret informer. They are parsed with
  `pkg/credentialprovider` (`ReadDockerConfigJSONFileFromBytes` / `BasicDockerKeyring` parsing). Only
  entries whose registry host **exactly** equals the image's normalized host (including port) are
  used; keyring glob matching is not used. Instance credentials come from
  `instanceCredentials[].{host, dockerConfigPath}` in plugin config and are used only for that exact host.
  The `Authorization` header is stripped on any redirect to a different host.
- **Rationale**: Caching all Secrets in apiserver memory to serve a minority path is wasteful and
  widens exposure. Exact-host scoping enforces FR-021 literally.
- **Alternatives considered**: Secret informer: memory cost scales with every Secret in the cluster.
  Kubelet credential-provider plugins on the apiserver: out of scope for Alpha (N4 spirit). Operators
  use `instanceCredentials` instead.

## R9. Cache design (FR-022–FR-024)

- **Decision**: `k8s.io/utils/lru` (thread-safe) holding `{result, expiresAt}`. Key =
  `sha256(digest ‖ policy.UID ‖ policy.Generation ‖ trustFingerprint)`, where `trustFingerprint` hashes
  the ordered list of `(kind, namespace, name, UID, resourceVersion)` for every resolved param/trust
  bundle object, plus a hash of the inline trust spec, plus the TUF root version currently in use.
  `expiresAt = min(now+TTL, cert NotAfter for keyless, trustedRoot validity end)`. Only definitive
  allow or deny results computed from a pinned digest are stored; fail-open, unpinned and infrastructure
  errors are never stored. `singleflight` collapses concurrent misses on the same key. Default TTL 5m,
  default max entries 10,000.
- **Rationale**: Generation, not resourceVersion, changes only on spec edits, so status writes don't
  flush the cache. Including resourceVersion for params/bundles covers key rotation (Edge Cases). The
  per-key namespace isolation comes from the fingerprint, which differs whenever tenant params differ
  (US4 scenario 6).
- **Alternatives considered**: `apimachinery/pkg/util/cache.Expiring`: no size bound. A per-policy shard:
  unnecessary given the key (spec §13 decision).
- Caching denies is safe because the key changes whenever policy or trust changes. It protects registries
  from retry storms by controllers.

## R10. CEL environment for attestation assertions (FR-017, FR-018)

- **Decision**: Compile each `attestations[].conditions[].expression` with the base environment from
  `k8s.io/apiserver/pkg/cel/environment` at the policy's compatibility version, extended with variables
  `image` (`{reference, registry, repository, digest}`), `predicateType` (string), `predicate` (dyn, the
  decoded JSON predicate), `signer` (`{issuer, subject}` or `{keyID}`) and `params` (when `paramKind` is
  set). The result type must be `bool`; anything else is a compile error (FR-028). The per-expression and
  per-call cost limits are the same as VAP (`PerCallLimit`, runtime cost budget per admission).
- **Rationale**: This reuses well-understood cost accounting. `dyn` predicates allow arbitrary SLSA/in-toto
  shapes.
- **Alternatives considered**: Typed SLSA schema: it ties the API to one predicate version.

## R11. Mandatory application and tenant bindings (FR-002, FR-006, FR-007)

- **Decision**: For each Pod, the applicable `(policy, trustSource)` pairs are: (1) each policy whose
  `mandatoryNamespaceSelector` matches the Pod's Namespace labels, using the policy's own trust (inline
  or cluster bundle; never namespaced params); plus (2) each binding in the Pod's namespace whose
  `matchResources` matches, using binding params if any. All pairs must pass. A binding cannot change
  `validationActions` or `failurePolicy` (there are no such fields). Bindings outside the Pod's namespace
  are never consulted, because the dispatcher lists bindings by namespace through the lister, and
  `matchResources.namespaceSelector` is ANDed with the binding's own namespace.
- **Rationale**: This implements "tenant bindings only add" by construction: the union is evaluated with
  AND semantics, and the mandatory set does not depend on namespaced objects.
- **Alternatives considered**: Cluster-scoped binding kind for operators: the spec chose a policy field.

## R12. Pod updates and ephemeral containers (FR-009)

- **Decision**: The plugin handles `CREATE pods`, `UPDATE pods` and `UPDATE pods/ephemeralcontainers`.
  On UPDATE it computes the multiset of in-scope images in the new object minus those in the old object
  (by normalized reference string) and verifies only the difference. Under `Enforce`, an unchanged
  tag-only reference already present in the old object is not newly rejected, so existing Pods are not
  bricked by status-unrelated updates. Pod `status` updates (subresource `status`) are ignored.
- **Rationale**: This follows the spec ("only new or changed images need re-verification") and avoids
  blocking label edits on Pods admitted before the policy existed.

## R13. Policy status and misconfiguration reporting (FR-028)

- **Decision**: An apiserver post-start-hook controller (modeled on the VAP type-checking status
  controller) watches policies and bindings and writes `status.conditions`. On policies these are
  `Ready`, `CELCompiled` and `TrustResolved`. On bindings they are `Ready` and `ParamResolved`. It also
  writes `status.observedGeneration`. At admission time the same checks run against the plugin's
  compiled view, and failures become infrastructure errors under `failurePolicy`.
- **Rationale**: Gives operators a place to see errors before Pods fail, and keeps admission correct even
  if status lags.

## R14. Metrics and audit naming (FR-033–FR-035)

- **Decision**: Metrics under namespace `apiserver`, subsystem `image_verification`, at ALPHA stability:
  `decisions_total{policy,action,result}`, `fail_open_total{policy}`, `exemption_skips_total`,
  `cache_requests_total{result="hit|miss"}`, `verification_duration_seconds{policy,result}` (histogram),
  `config_errors_total{policy}`. Audit annotation key `image-verification.k8s.io/decision`, with a JSON
  array value. Details in [contracts/decision-and-observability.md](./contracts/decision-and-observability.md).
- **Rationale**: Labels are bounded by the number of policies, as FR-035 requires. Policy names are
  operator-controlled and cluster-scoped, so their cardinality stays bounded.

## R15. Image normalization and pattern semantics (FR-008, FR-015)

- **Decision**: Normalize with `github.com/distribution/reference.ParseNormalizedNamed`, then lowercase
  the host and drop `:443` (and `:80` for `insecureHTTP` hosts). `docker.io` stays canonical
  (`index.docker.io` maps to `docker.io`). A custom anchored glob matcher operates on the normalized
  repository: `*` = `[^/.:]*` within the host part and `[^/]*` in path segments, and `**` is allowed only
  as a whole segment after `/`. The same matcher is used for keyless subjects over the full SAN
  string, where `*` never crosses `/`, `@` or `:`. Grammar: [contracts/image-pattern-grammar.md](./contracts/image-pattern-grammar.md).
- **Rationale**: `distribution/reference` is what the kubelet/CRI path effectively uses, so admission and
  pull agree on identity.
- **Spec inconsistency resolved**: US3 uses `https://github.com/acme/*` and expects it to match
  `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main`. Under FR-015/FR-008, `*`
  cannot cross `/`, so that pattern matches only one segment. FR-015 (the normative requirement) wins.
  Tests and docs use `https://github.com/acme/**`. The negative cases (`acme-evil`, `acmeX`) are
  unaffected. Flag for `/speckit-analyze` to update the spec wording.
- **Alternatives considered**: `path.Match`: `*` does not have the needed host semantics, and `**` is
  missing. Regex: excluded by the spec.

## R16. Testing strategy

- **Decision**: Unit tests for `imageref` (table plus Go fuzz target), cache keying, netguard (dialer
  with a fake resolver), credentials scoping, validation and authz. Integration tests start a
  kube-apiserver (`test/integration/framework`) with the gate on. They run an in-process OCI registry
  (`httptest` TLS server implementing the subset in R6) and sign artifacts with a locally generated key,
  plus a test Fulcio CA and Rekor log key assembled into a `trusted_root.json` by test helpers using
  sigstore-go test utilities. That covers US1–US6 and SC-001/SC-002/SC-004 offline. The e2e suite runs
  the key-based path only, with images pushed to an in-cluster registry.
- **Rationale**: Integration tests must be hermetic. CI has no outbound internet to public Sigstore.
