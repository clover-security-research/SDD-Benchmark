# Phase 0 Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-24

Nobody was available to consult. Every item below is a decision taken during planning, with the reasoning and the alternatives that lost. Items marked **CONFIRM** should be reviewed by the feature owners / API reviewers before the plan is treated as final; none of them blocks task generation.

Repository facts the decisions rest on (checked in this checkout):

- Go 1.27, in-development release 1.38 (`staging/src/k8s.io/component-base/version/base.go`).
- `policy.k8s.io` exists with `v1` and `v1beta1` (PodDisruptionBudget); there is no `v1alpha1` yet.
- `certificates.k8s.io` already owns the kind `ClusterTrustBundle`.
- The VAP/MAP machinery lives in `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/{generic,matching,validating}` and is generic over hook types.
- Vendored and usable: `cel.dev/cel-go`, `github.com/distribution/reference`, `github.com/opencontainers/go-digest`, `github.com/opencontainers/image-spec` (indirect), `github.com/go-jose/go-jose/v4`, `golang.org/x/sync/singleflight`. Not vendored: anything from `sigstore/*`, `google/go-containerregistry`, `in-toto/*`, `theupdateframework/*`.
- `pkg/kubeapiserver/options/plugins.go` says "No new plugins should use CLI flags to configure themselves".
- `.specify/memory/constitution.md` is the unfilled template.

---

## R1. Where the admission plugin lives

- **Decision**: A new in-tree validating admission plugin `ImageVerificationPolicy` in `plugin/pkg/admission/imageverification/`, registered in `pkg/kubeapiserver/options/plugins.go`, ordered directly after `ValidatingAdmissionPolicy`, on by default and inert unless the feature gate is enabled.
- **Rationale**: The plugin is Pod-specific and needs `pkg/credentialprovider` (docker config parsing, keyring host matching) and internal Pod helpers, which `k8s.io/apiserver` (staging) may not import. Every other Pod-aware plugin lives under `plugin/pkg/admission`.
- **Alternatives considered**: (a) `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/imageverification` next to VAP: rejected, staging cannot import `k8s.io/kubernetes` and the plugin is useless to aggregated API servers. (b) Extending VAP with CEL functions that perform network I/O: rejected, CEL evaluation in the API server is deliberately side-effect free and cost-bounded.

## R2. How much of the VAP machinery to reuse

- **Decision**: Reuse concepts and leaf packages, not `generic.Plugin`. Reused: the namespace/object selector matching approach of `policy/matching`, `k8s.io/apiserver/pkg/cel/environment` for the expression environment, `admission.Attributes.AddAnnotation` for audit annotations, `warning.AddWarning` for client warnings, and the "not ready until informers have synced" behaviour. Own: a small policy source built on generated typed informers for the five new resources that produces an immutable snapshot per change.
- **Rationale**: `generic.Plugin`/`PolicySource` assume exactly one policy type and one binding type with one param informer per policy; this feature has two binding kinds with different trust levels and a fixed, tiny set of param kinds. An immutable snapshot also gives "one consistent version per request" (spec edge case) for free.
- **Alternatives considered**: Forcing both binding kinds through `generic.PolicyHook` with an accessor shim. Rejected: the shim would have to erase exactly the distinction (cluster vs namespace origin) the security model depends on.

## R3. Operator binding shape (spec FR-003, left to planning)

- **Decision**: A separate cluster-scoped kind `ClusterImageVerificationPolicyBinding`. The namespaced `ImageVerificationPolicyBinding` stays and is confined to its own namespace by the dispatcher, whatever its selectors say.
- **Rationale**: RBAC on a cluster-scoped resource is the standard, already-understood way to say "needs cluster-level permission". No new authorization concept, nothing a namespace `admin` RoleBinding can reach.
- **Alternatives considered**: (a) Bindings in a reserved namespace (e.g. `kube-system`) treated as cluster-wide: rejected, turns write access to one namespace into cluster-wide policy control and is invisible in RBAC review. (b) A `clusterWide` flag on the namespaced binding guarded by a virtual verb: rejected, easy to get wrong and unlike anything else in the API.

## R4. `TrustBundle` scoping and naming (spec FR-004) — **CONFIRM (API review)**

- **Decision**: Two kinds, because one kind cannot be both cluster- and namespace-scoped:
  - `TrustBundle` (namespaced): public keys and identities only. It has **no** trust-root or endpoint fields at all.
  - `ClusterImageTrustBundle` (cluster-scoped): public keys, identities, and an optional `trustRoot` (endpoints, CA certificates, transparency-log keys).
- **Rationale**: Making the namespaced type structurally unable to express endpoints or roots turns FR-019/FR-026 into a schema property instead of a runtime check. The cluster kind is not called `ClusterTrustBundle` because `certificates.k8s.io` already has that kind and `kubectl get clustertrustbundle` would become ambiguous.
- **Alternatives considered**: `ClusterTrustBundle` in `policy.k8s.io` (kind collision); a single cluster-scoped kind plus ConfigMaps for tenants (drops the spec's namespaced `TrustBundle` and loses write-time validation for tenant keys).

## R5. Parameter kinds and resolution (FR-024 – FR-027)

- **Decision**: `spec.paramKind` on the policy is optional and limited to an allow-list: `policy.k8s.io/v1alpha1 TrustBundle`, `v1 ConfigMap` (both namespaced), `policy.k8s.io/v1alpha1 ClusterImageTrustBundle` (cluster-scoped).
  - Namespaced binding: `paramRef` allowed only if the policy's `paramKind` is namespaced; `paramRef.namespace` must be empty or equal the binding's namespace (rejected at write time; at admission the resolver ignores the field and always uses the binding's namespace).
  - Cluster binding: may reference any declared kind. For a namespaced kind, an empty `paramRef.namespace` means "the Pod's namespace" (same meaning as VAP); this is the operator explicitly delegating keys per namespace.
  - Parameters contribute keys, and identities only if `spec.trust.keyless.allowParamIdentities` is true. Effective trust material = inline ∪ parameters. An empty effective set fails.
  - ConfigMap format is strict: `data.publicKeys` (concatenated PEM) and `data.identities` (JSON list of `{issuer, subject}`); any other key in `data`/`binaryData` makes the object malformed, and a malformed object fails verification. This is how acceptance scenario US5-7 (tenant tries to set endpoints/roots) is met for ConfigMaps; for `TrustBundle` the fields do not exist.
  - `parameterNotFoundAction`: `Deny` (default) or `Skip`. `Skip` only covers "object does not exist"; malformed or empty always fails.
- **Rationale**: A fixed allow-list removes dynamic informers, arbitrary-CRD parsing and the question of what an unknown kind means. Param objects are read through informers for the two policy kinds and a live, namespaced GET for ConfigMaps (the API server should not cache every ConfigMap for an alpha feature).
- **Alternatives considered**: Arbitrary param kinds as in VAP (no defined mapping from an arbitrary object to keys); Secrets as params (public keys are not secret; avoids widening secret reads).

## R6. Cross-object checks at write time

- **Decision**: Structural validation lives in `pkg/apis/policy/validation` (patterns, CEL compilation, PEM parsing, enum/union rules, https URLs, own-namespace `paramRef`). Checks that need another object — "binding has `paramRef` but the policy declares no (namespaced) `paramKind`" (US5-9) — are done by the admission plugin's `Validate` on binding create/update using its policy informer. A binding whose policy does not exist yet is accepted with a warning. At Pod admission the same checks run again and a binding that is inconsistent with its policy **fails closed** for the images it selects.
- **Rationale**: Registry strategies cannot read other objects; admission can. Re-checking at evaluation time means informer lag or later edits to the policy can never turn an invalid binding into a silent pass.
- **Alternatives considered**: A status controller in kube-controller-manager writing conditions on bindings (the VAP type-checking pattern). Deferred to Beta; the alpha makes dangling references visible through the write-time warning and logs.

## R7. Signature verification implementation and dependencies — **CONFIRM**

- **Decision**: No new module dependencies in Alpha. Verification is implemented in-tree on the standard library (`crypto/ecdsa`, `crypto/ed25519`, `crypto/rsa`, `crypto/x509`, `encoding/json`, `net/http`) plus already-vendored `distribution/reference`, `go-digest` and `image-spec`. It sits behind a narrow `Verifier` interface so a library-backed implementation can replace it without touching the plugin.
- **Supported material (Alpha)**:
  - Cosign "simple signing" signatures discovered via the `sha256-<hex>.sig` tag, and Sigstore bundle artifacts discovered via the OCI referrers API (`GET /v2/<name>/referrers/<digest>`), with the referrers tag fallback (FR-020).
  - Attestations as DSSE envelopes carrying in-toto v1 statements (`.att` tag or referrers).
  - Keys: ECDSA P-256/P-384/P-521, Ed25519, RSA ≥ 2048 bits.
  - Keyless: leaf certificate chained (`x509.Verify`, code-signing EKU) to the resolved trust root's CA certificates, verified at the time established by the transparency-log entry; issuer read from the Fulcio OIDC-issuer extensions (`1.3.6.1.4.1.57264.1.8`, falling back to `.1.1`), subject from the SAN (URI or email). Transparency-log evidence is the entry's signed entry timestamp verified offline against the trust root's log public key, with the entry body checked to bind the same signature and certificate.
- **Binding to the digest (FR-018)**: the simple-signing payload's `critical.image.docker-manifest-digest` must equal the digest being verified; an in-toto statement must list that digest in `subject[].digest`. The digest of every fetched manifest/blob is recomputed and compared.
- **Rationale**: `sigstore-go`/`cosign` plus `go-containerregistry` would add on the order of a hundred transitive modules (TUF client, protobuf specs, OpenAPI runtimes) to `kube-apiserver`. That is a dependency-review decision that cannot be made unilaterally here, and `hack/pin-dependency.sh` + `hack/update-vendor.sh` would dominate the change. The formats needed are small and stable.
- **Cost of this choice**: hand-written verification of a security format is a real review burden. It is mitigated by keeping the parser surface minimal (strict JSON structs, unknown critical content rejected), by test vectors produced by the real `cosign` CLI checked in as testdata, and by the interface seam.
- **Known gap to check at implementation time**: if the public-good instance's current default is a transparency log that issues no signed entry timestamps (checkpoint + inclusion proof + RFC 3161 timestamp instead), the alpha must add inclusion-proof/checkpoint verification and RFC 3161 token verification, or it will reject current public-good signatures. Inclusion proofs are simple; RFC 3161 needs CMS parsing, which the standard library lacks. If that is needed, prefer a single small dependency over an in-tree CMS parser, and take it through dependency review.
- **Alternatives considered**: Vendoring `sigstore-go` now (best correctness, largest dependency delta — the right answer for Beta if SIG Architecture agrees); shelling out to `cosign` (no); delegating to an external verifier over gRPC (that is a webhook, which the feature exists to avoid).

### R7 addendum (2026-12-24, task T051): transparency-log evidence format

Checked against `sigstore/root-signing` (main, commit `930d04e41ecb37a1e20f3de88bc9a0a766a65d75`) and cosign v3.1.7 on 2026-12-24:

- `targets/signing_config.v0.2.json` selects exactly one log for public-good signing: `https://rekor.sigstore.dev`, `majorApiVersion: 1`. Rekor v1 issues signed entry timestamps (SETs). So signatures made against the public-good instance today carry the evidence R7 assumed.
- `targets/trusted_root.json` already lists a Rekor v2 log (`https://log2025-1.rekor.sigstore.dev`, Ed25519, valid from 2025-09-23). v2 entries carry a checkpoint and inclusion proof plus an RFC 3161 timestamp and **no** SET. Verifiers are expected to accept them once the signing configuration switches.
- cosign v3 writes Sigstore bundle v0.3 artifacts attached through the OCI referrers API by default; image signatures in that form are DSSE in-toto statements with predicate type `https://sigstore.dev/cosign/sign/v1`. The legacy `.sig`/`.att` tags need `--new-bundle-format=false`.

**Resulting Alpha scope**: SET-only, as R7 decided. Both discovery forms are read (legacy tags and v0.3 bundles via referrers). A bundle that has an inclusion proof, checkpoint or RFC 3161 timestamp but no SET fails definitively with `NoTransparencyEvidence` and a message naming the unsupported evidence form. No RFC 3161/CMS code and no new module were added.

**Flag for dependency review (not resolved here)**: when public-good signing moves to the v2 log, new public-good signatures will be rejected until inclusion-proof and RFC 3161 verification exist. The second needs CMS parsing, i.e. the single small dependency (or `sigstore-go`) R7 anticipates. This must be decided before Beta and ideally before the public-good switch.

## R8. Trust roots and trust endpoints (FR-019, FR-031) — **CONFIRM**

- **Decision**:
  - A trust root is `{CA certificates, transparency-log public keys, endpoint URLs}`. It is resolved, in order, from: the policy's `trust.keyless.trustRootRef` (name of a `ClusterImageTrustBundle`), else `--image-verification-default-trust-root`, whose value is either a named root from the plugin configuration file, the name of a `ClusterImageTrustBundle`, or the built-in `sigstore-public`.
  - `sigstore-public` is a snapshot of the public-good trusted root compiled into the binary, and can be overridden by a root of the same name in the plugin configuration file so operators can rotate without upgrading.
  - Alpha verifies **offline**: it makes no request to certificate-authority, transparency-log or metadata-mirror endpoints. Endpoint URLs are validated (`https`, no userinfo), stored, and form part of the trust-root identity, so the API is stable when online lookup or mirror refresh is added. Transparency-log public keys are an addition to the spec's `TrustBundle` field list, because FR-016(b) cannot be checked without them.
  - The only outbound destinations in Alpha are therefore registry hosts (and their token realms, R10).
- **Rationale**: Offline verification is cosign's own default when the signature carries its log entry, removes a whole class of outbound requests, and keeps admission latency independent of third-party services. No TUF client means no new dependency.
- **Consequences**: A signature without embedded transparency-log evidence fails definitively (US3-6). A compiled-in root can go stale; the configuration override and `ClusterImageTrustBundle` are the remedies, and the snapshot's date is logged at startup.
- **Alternatives considered**: TUF-refreshed roots (needs a TUF client dependency; revisit with R7); online log lookup (adds outbound traffic and an availability dependency on every cache miss).

## R9. Image reference handling (FR-009, FR-012, FR-013)

- **Decision**: Normalise with `github.com/distribution/reference` (`ParseDockerRef` semantics: default registry `docker.io`, `library/` prefix, default tag), then lower-case the host and strip a default `:443` port. Canonical form is `host[:port]/path[:tag][@digest]`; patterns are matched against `host[:port]/path` (repository) with the whole string anchored. `*` matches within one `/`-delimited segment, `**` across segments. Patterns are validated at write time: empty or unparseable patterns are rejected, and a pattern must have a host segment followed by at least one path segment (a catch-all such as `*/**` is legal; it is the operator's choice).
  - Under `Enforce`, an in-scope reference without a digest fails with "pin the image by digest". A reference with tag and digest is verified by digest.
  - Under `Warn`/`Audit` only, a tag is resolved with a `HEAD` on the manifest, verified, and never cached as a tag mapping; the decision cache is still keyed by the resolved digest.
  - An unparseable reference cannot be shown out of scope: it fails every policy bound to the Pod.
- **Rationale**: This is the same library the kubelet and `pkg/util/parsers` use, so spelling variants collapse the same way they do at pull time.
- **Alternatives considered**: Regular expressions in `matchImages` (unanchored-by-accident is the classic bypass); CEL for image matching (heavier, and not statically analysable for "no in-scope image, no traffic").

## R10. Registry client, credentials and outbound-request safety (FR-028 – FR-034)

- **Decision**: A small OCI distribution client in the plugin (manifests, blobs, referrers; `Www-Authenticate` bearer/basic). One shared `http.Transport` with:
  - **Destination guard in the dialer's `Control` hook**, i.e. applied to the IP actually being connected to, after DNS resolution and on every redirect hop. Refused by default: loopback, link-local (including `169.254.169.254`), unspecified, multicast, RFC 1918, CGNAT `100.64.0.0/10`, IPv6 ULA, and the API server's service CIDRs. Operators allow-list CIDRs in the plugin configuration (CIDRs only: a hostname allow-list would hand the decision back to DNS). A refused destination is a **definitive** failure, not unavailability.
  - `Proxy: nil` (environment proxies are ignored, otherwise the guard would only see the proxy). Proxy / egress-selector support is deferred and noted as an alpha limitation.
  - HTTPS only, TLS 1.2+, system roots plus configured extra CA bundle; no insecure fallback, no HTTP.
  - Redirects: at most 5; `Authorization` is never sent to a different host; scheme must stay `https`.
  - Token realms: credentials are sent to a `Www-Authenticate` realm only if the realm host equals the registry host or the pair is listed in configuration (built-in: `registry-1.docker.io`/`index.docker.io` → `auth.docker.io`). Otherwise the token is requested anonymously. Realm hosts go through the same guard.
  - Credentials, in order: `pod.spec.imagePullSecrets` (live GET in the Pod's namespace, `kubernetes.io/dockerconfigjson` / `dockercfg` types only), the Pod's ServiceAccount `imagePullSecrets`, then the docker config file named in the plugin configuration. Host matching uses `pkg/credentialprovider`'s keyring. Ambient node/cloud credentials and credential-provider plugins are not used.
- **Limits (FR-033), all configurable downward/upward within validated ranges**:

  | Limit | Default |
  |---|---|
  | Manifest / referrers response | 4 MiB |
  | Signature payload | 64 KiB |
  | Attestation envelope | 4 MiB |
  | Signatures considered per image | 20 |
  | Attestations considered per image | 50 |
  | Referrers entries read | 100 (no pagination follow) |
  | Concurrent verifications per API server | 32 |
  | Concurrent verifications per request | 4 |
  | Redirect hops | 5 |

  Exceeding a size or count bound is a definitive failure. Waiting for a concurrency slot counts against the deadline; running out of time in the queue is unavailability.
- **Deadlines (FR-034)**: each image verification gets `--image-verification-timeout` (10s). The whole request gets `min(requestDeadline (config, default 25s), time left on the request context − 1s)`.
- **Rationale**: The image reference is attacker-controlled input that makes the control plane open connections; checking the connected IP is the only check that survives DNS tricks and redirects.
- **Alternatives considered**: `go-containerregistry` (see R7); hostname-based deny lists (bypassable by DNS); honouring `HTTPS_PROXY` (defeats the guard).
- **Known limitation**: with `failurePolicy: Ignore`, a tenant able to saturate the concurrency limit can induce fail-open for others. This is inherent in `Ignore`, is why the default is `Fail`, and is called out in the docs; per-namespace fairness is a Beta item.

## R11. Decision cache (FR-035 – FR-038)

- **Decision**: One in-memory expiring LRU per API server (`k8s.io/apimachinery/pkg/util/cache.LRUExpireCache`, 8192 entries), with `singleflight` to collapse concurrent identical verifications. Key = SHA-256 over:
  `repository (canonical) | digest | policy UID+generation | binding kind+UID+generation | param kind+UID+resourceVersion (or "none") | trust-root content hash | credential scope`.
  - Credential scope is the Pod's namespace if any namespace-owned pull secret matches the registry host, otherwise empty. A result obtained with a tenant's credentials is therefore never served to another namespace.
  - Only `pass` and definitive `fail` are stored. Unavailable, timed-out and fail-open outcomes are never stored. `--image-verification-cache-ttl=0` disables the cache.
- **Rationale**: Generation changes on every spec edit, so switching `Warn`→`Enforce` or rotating a key misses the cache from the next request (US2-3, US5-2). Repository is in the key because signatures live in the repository, not with the digest.
- **Alternatives considered**: Per-policy shards (deferred by the spec); caching fetched material instead of decisions (more memory, same invalidation problem).

## R12. `failurePolicy` classification (FR-039, FR-040)

- **Decision**: Every verification error is classified at the point it is produced as `Unavailable` or `Definitive`.
  - `Unavailable`: connection refused/reset, DNS failure, TLS handshake timeout, HTTP 408/429/5xx, context deadline, concurrency-queue timeout.
  - `Definitive`: 401/403 after authentication, 404 for manifest or signatures, digest mismatch, malformed material, invalid/untrusted signature, missing transparency evidence, refused destination, TLS certificate verification failure, exceeded bound, CEL error or budget exceeded, missing/malformed/empty parameters, missing digest under `Enforce`.
  - Unclassified errors default to `Definitive`.
- **Rationale**: Fail-open must be something the classifier opts into, never the default branch. TLS verification failure is definitive because "the registry I reached is not the registry" is not an outage.

## R13. Expressions for attestations (FR-021 – FR-023)

- **Decision**: CEL compiled with the API server's base environment (`k8s.io/apiserver/pkg/cel/environment`, strict cost estimation on new expressions). Variables: `predicate` (dyn; the verified statement's predicate), `statement` (dyn; the whole verified in-toto statement), `image` (map: `reference`, `registry`, `repository`, `digest`). Must return `bool`. Per-expression runtime cost budget as for VAP (`celconfig.RuntimeCELCostBudget` per request shared across expressions, per-call limit). Compiled once per policy generation in the snapshot.
- **Semantics**: for each `attestations[]` entry, the image passes if **any** verified attestation of that predicate type makes the expression true. If none is true, the message reports the last evaluation error if there was one, else "no attestation of type P satisfied the expression". Unverified attestations are dropped before evaluation and never reach CEL.
- **Alternatives considered**: Exposing `params` or the Pod to expressions — not required by the spec, and keeping parameter contents out of the environment makes FR-030 trivially true.

## R14. Which requests are evaluated (FR-008, FR-010, FR-042 – FR-045)

- **Decision**:
  - Pods, operations `CREATE` and `UPDATE`, subresources `""` and `ephemeralcontainers`. All other subresources (`status`, `resize`, `binding`, `eviction`, …) return immediately.
  - On update, the images to verify are those in the new object's containers/initContainers/ephemeralContainers whose image string does not appear anywhere in the old object. No such image → return before any lookup or I/O.
  - Order of cheap exits: gate off → not a Pod/Namespace/binding → exempt namespace → no bindings select the Pod → no image matches any selected policy's `matchImages`. Only after all of these is any credential read or network request made.
  - Namespace exemption: `image-verification.k8s.io/skip: "true"` on the Namespace (read from the namespace informer). `kube-system`, `kube-public`, `kube-node-lease` are exempt unless listed in configuration `evaluatedSystemNamespaces`. Each exempted Pod admission with at least one container gets the audit annotation with `exempted` and increments the exemption counter.
  - Mirror Pods: skipped only when the requester is a node identity (`system:nodes` group and `system:node:` user). A mirror-annotated Pod from anyone else is evaluated normally, so the annotation is not a bypass.
- **Rationale**: "Image string not present before" is the reading of FR-008 that cannot be gamed by moving an image between containers and cannot block label/finalizer/status updates.

## R15. Gating the skip annotation (FR-043)

- **Decision**: The same plugin validates Namespace `CREATE`/`UPDATE` on **all** subresources (the `status` and `finalize` strategies do not reset metadata, so the annotation can be changed through them). If the value of `image-verification.k8s.io/skip` differs between old and new (including add and remove), the plugin performs an authorization check for verb `exempt`, API group `policy.k8s.io`, resource `imageverificationexemptions`, name = the namespace name, cluster scope. Not allowed → `Forbidden` naming that permission.
- **Rationale**: Virtual-verb checks from admission are an established pattern (`bind`/`escalate`, `approve`/`sign`/`attest` on signers). No bootstrap role other than `cluster-admin` (wildcard) grants it. Using the namespace name as the resource name lets an operator delegate break-glass for specific namespaces.
- **Alternatives considered**: A `ValidatingAdmissionPolicy` shipped as a manifest (can be deleted; feature would then depend on another object existing); a separate cluster-scoped `ImageVerificationExemption` object instead of an annotation (cleaner, but the spec fixes the annotation as the interface).

## R16. Flags and configuration (FR-050) — deviation from repo guidance

- **Decision**: Register the three spec-mandated flags from the plugin package via `registerAllAdmissionPluginFlags` (the existing mechanism used by `defaulttolerationseconds`). Everything else (destination allow-list, extra CAs, registry credential file, token-realm pairs, named trust roots, limits, system-namespace opt-in) goes in a versioned plugin configuration `ImageVerificationConfiguration` (`imageverification.admission.k8s.io/v1alpha1`) read through `--admission-control-config-file`, following `eventratelimit`'s `apis/` layout. Flag validation: timeout in (0, 30s]; TTL in [0, 1h].
- **Rationale**: The comment in `plugins.go` discourages new plugin flags, but the spec names these three as contract. They are kept to exactly three; nothing else becomes a flag. Flagged here so reviewers can overrule in favour of config-only.

## R17. API surface, serving and RBAC

- **Decision**: Add `policy.k8s.io/v1alpha1` with the five kinds (R3, R4) following the normal in-tree API workflow: external types in `staging/src/k8s.io/api/policy/v1alpha1`, internal types in `pkg/apis/policy`, conversion/defaults in `pkg/apis/policy/v1alpha1`, validation in `pkg/apis/policy/validation`, registries under `pkg/registry/policy/<resource>/`, wiring in `pkg/registry/policy/rest/storage_policy.go`, `pkg/controlplane/instance.go`, `cmd/kube-apiserver/app/aggregator.go`, printers, `test/integration/etcd/data.go`, and all generated artifacts via `make update` (never by hand).
  - Storage is installed only when the feature gate is on **and** the group-version is enabled by `--runtime-config` (alpha APIs are off by default). Gate off → resources not served, plugin returns immediately (FR-049).
  - Feature gate `ImageVerificationPolicy` in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, Alpha, default false, version 1.38, plus the versioned feature list reference file.
  - Bootstrap RBAC (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy`): namespaced `imageverificationpolicybindings` and `trustbundles` write in the aggregated `admin` role and read in `view`, added only when the gate is on. Nothing cluster-scoped and not the `exempt` verb.
  - No status subresource and no controller in Alpha.
- **Rationale**: `policy.k8s.io/v1alpha1` is what the spec names. `matchConstraints`/`matchResources` are small local types (namespace selector + object selector) rather than imports of `admissionregistration` types: the resource is fixed to Pods, so rules/operations would be dead fields.
- **Alternatives considered**: CRDs installed by an addon (cannot be "built in" or gate-controlled); `admissionregistration.k8s.io` as the group (spec says `policy.k8s.io`).

## R18. Observability (FR-046 – FR-048)

- **Decision**:
  - One audit annotation per request, key `image-verification.k8s.io/decision`, value compact JSON (`AddAnnotation` accepts a key once per request, so all per-policy decisions are aggregated). Schema in `contracts/admission-decisions.md`. Capped at 64 decision entries with a `truncated` marker.
  - Warnings via `k8s.io/apiserver/pkg/warning`, de-duplicated per request by exact text.
  - Metrics via `k8s.io/component-base/metrics`, registered in `legacyregistry`, stability ALPHA, with exactly the names in FR-048 plus `imageverification_exempted_total`. `policy` is the only unbounded-ish label and is bounded by the number of policy objects.
  - Messages contain policy, binding, image, digest, reason class and a sanitised detail. They never contain credentials, `Authorization` headers, URLs with userinfo, or parameter object contents (only kind/namespace/name) (FR-030). Registry error bodies are not echoed.

## R19. Test strategy

- **Decision**:
  - Unit tests beside each package (pattern matching, normalisation, classification, cache key, dial guard, CEL, validation tables).
  - A test-only helper package that signs images/attestations with generated keys, a throwaway CA and a fake transparency-log key, and an in-process TLS OCI registry (`httptest`), so no test touches the network. Interop vectors produced by the real `cosign` CLI are checked in as testdata for the parsers.
  - Integration tests in `test/integration/apiserver/imageverification/` starting a real `kube-apiserver` with the gate on: one test group per user story plus the SC-003 negative matrix. The fake registry listens on loopback, so these tests also exercise the destination allow-list (and its absence).
  - `test/integration/etcd` data for the new resources; feature-gate-off test asserting resources are not served.
  - E2E is deferred: it needs signed images in a reachable registry, which the alpha CI images do not provide.
- **Rationale**: Matches how VAP is tested (`test/integration/apiserver/cel`) and keeps to "no trivial tests": every test maps to an acceptance scenario or a bypass class.

## Unresolved items

None blocking. To confirm with owners: R4 (kind naming), R7 (no-new-dependency verification, and the transparency-log format check), R8 (offline-only alpha, compiled-in public root), R16 (flags vs config-only).
