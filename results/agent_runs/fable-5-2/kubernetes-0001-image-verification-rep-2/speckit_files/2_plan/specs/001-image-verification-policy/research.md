# Phase 0 Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every item below is a decision taken for planning; the ones marked **CONFIRM** change or narrow something the spec states and should be confirmed by the feature owners at plan review. No `NEEDS CLARIFICATION` items remain.

Repository facts used throughout (checked in this checkout): module `k8s.io/kubernetes`, `go 1.27.0`, binary version `1.38`; `vendor/` contains `github.com/distribution/reference`, `github.com/opencontainers/{go-digest,image-spec}`, `github.com/google/cel-go`, `golang.org/x/sync/singleflight`, and **no** sigstore, in-toto, TUF or registry-client library.

---

## R1. Where the admission logic lives

- **Decision**: A new in-tree admission plugin `ImageVerificationPolicy` in `plugin/pkg/admission/imageverification/`, implementing `admission.ValidationInterface` only. It is registered in `pkg/kubeapiserver/options/plugins.go`, appended to the general block of `AllOrderedPlugins` (after `PodResizeValidator`, before the policy/webhook block), and added to the default-on set. It is inert unless the `ImageVerificationPolicy` feature gate is on (`InspectFeatureGates`, same pattern as `plugin/pkg/admission/podtopologylabels`).
- **Rationale**: The validating phase runs after every mutating plugin and mutating webhook, which is what FR-008 ("the Pod exactly as it will be stored") needs; not implementing `MutationInterface` makes "never modifies the Pod" (SC-010) structural. The plugin needs kube-apiserver-only packages (`pkg/apis/core`, `pkg/api/pod`, `pkg/credentialprovider`), so it cannot live in `staging/src/k8s.io/apiserver`. Placing it before `ResourceQuota` keeps quota's side effects last.
- **Alternatives considered**:
  - *Build on `staging/.../admission/plugin/policy/generic`* (the VAP/MAP framework). Rejected: its model has one binding kind, lets the binding carry `validationActions`, and resolves `paramRef` with selector/namespace semantics. The spec forbids binding-level actions (FR-006), cross-namespace parameters (FR-029) and needs two binding kinds (FR-003). Bending the framework costs more than a purpose-built lookup over five informers. The CEL compiler and environment (`k8s.io/apiserver/pkg/cel/environment`, `.../admission/plugin/cel`) are reused.
  - *Extend `ImagePolicyWebhook`*. Rejected: it is the webhook model the feature exists to replace.
  - *Kubelet-side verification*. Out of scope for Alpha per spec assumptions.

## R2. API group, kinds and scope

- **Decision**: Group/version `policy.k8s.io/v1alpha1` (new version in the existing `policy` group), five kinds:

  | Kind | Scope | Purpose |
  |---|---|---|
  | `ImageVerificationPolicy` | Cluster | what must be true of covered images |
  | `ClusterImageVerificationPolicyBinding` | Cluster | operator-mandated activation across namespaces (FR-003) |
  | `ImageVerificationPolicyBinding` | Namespaced | self-service activation in one namespace (FR-002) |
  | `ClusterImageTrustBundle` | Cluster | keys and keyless trust roots |
  | `TrustBundle` | Namespaced | keys only |

- **Rationale**: A Kubernetes kind has exactly one scope, so "a cluster-wide form" of the binding and "available at cluster scope and namespace scope" for the trust object each need a second kind. Separate kinds also give RBAC a clean line (FR-053) and let the namespaced trust type *omit* keyless fields from its schema, so "endpoints from a namespace" is unrepresentable rather than merely validated (FR-022, US5-8). The namespaced binding's `paramRef` has no `namespace` field for the same reason (FR-029, US5-6).
- **Naming** (**CONFIRM**): the cluster-scoped trust kind is `ClusterImageTrustBundle`, not `ClusterTrustBundle`, because `certificates.k8s.io` already serves a `ClusterTrustBundle` and a second one makes `kubectl get clustertrustbundles` ambiguous. `TrustBundle` is kept from the PRD.
- **Alternatives considered**: `admissionregistration.k8s.io` (rejected: PRD names `policy.k8s.io`; that group is also served by the generic control plane, which has no Pods); a new group `imageverification.k8s.io` (viable, rejected only to keep the PRD name).

## R3. Signature verification implementation and dependencies (**CONFIRM**)

- **Decision**: Implement verification in-tree on the Go standard library (`crypto/ecdsa`, `crypto/ed25519`, `crypto/rsa`, `crypto/x509`, `encoding/asn1`) in `plugin/pkg/admission/imageverification/verify/`. No new module is vendored. Supported in Alpha:
  - **Signature formats**: Sigstore bundle (`application/vnd.dev.sigstore.bundle.v0.3+json`) discovered through OCI referrers, and the legacy cosign "simple signing" layout under the `sha256-<hex>.sig` tag.
  - **Attestation formats**: DSSE envelopes carrying in-toto Statement v1 (`application/vnd.in-toto+json`), from a Sigstore bundle via referrers or the `sha256-<hex>.att` tag.
  - **Key algorithms**: ECDSA P-256/P-384/P-521, Ed25519, RSA ≥ 2048 (PKCS#1 v1.5 and PSS), all with SHA-2.
  - **Keyless**: X.509 chain to a configured CA valid at signing time; Fulcio issuer extension (`1.3.6.1.4.1.57264.1.8`, falling back to `.1.1`); subject from the SAN (URI or e-mail); Rekor v1 transparency evidence as either a signed entry timestamp (inclusion promise) or an inclusion proof against a signed checkpoint, verified offline against the configured log public key; the log entry body must be bound to this signature, this certificate and this payload hash; integrated time must fall inside the certificate validity. Embedded SCTs are verified when the trust root lists CT log keys.
- **Rationale**: `hack/unwanted-dependencies.json` and SIG Architecture dependency review make a new dependency tree in `kube-apiserver` the most expensive part of any feature. `sigstore-go` pulls in TUF, protobuf-specs, Rekor and timestamp-authority clients, a PKCS#7 library and a second OpenAPI runtime; all of it would run inside the API server on attacker-supplied bytes. The formats above are small, stable, and verifiable with primitives already in the standard library. Offline verification of transparency evidence also means the API server never contacts Rekor or Fulcio on the request path, which removes a whole class of outbound destinations (FR-030c) and outage modes (US6).
- **Cost accepted**: in-tree security-sensitive parsing code. Mitigated by a narrow format set, strict size bounds before parsing (R9), golden test vectors produced with the upstream `cosign` CLI and checked into `testdata/`, negative vectors for every binding check, and fuzz targets for each parser.
- **Deferred to Beta** (documented as Alpha limitations): Rekor v2 / RFC 3161 timestamp-only evidence (needs a CMS parser), in-toto Statement v0.1, online log lookups.
- **Alternatives considered**: vendoring `sigstore-go` (rejected for Alpha as above; the verifier sits behind an interface so it can be swapped if dependency review prefers it); shelling out to `cosign` (rejected: no exec from the API server); an external verifier over gRPC (rejected: that is a webhook again).

## R4. Keyless trust root and "public-good Sigstore by default" (**CONFIRM**)

- **Decision**: A trust root is static material: CA certificates, transparency-log public keys and CT-log public keys, each with a validity window (the content of a Sigstore `trusted_root.json`). It comes from (a) a `ClusterImageTrustBundle` named by the policy, or (b) the instance default, a `trusted_root.json` file named in the plugin configuration and reloaded when it changes. **Nothing is embedded in the binary and nothing is fetched over the network.** A keyless policy that resolves to no trust root fails verification with reason `TrustUnavailable`; this is a definitive failure, never fail-open.
- **Departure from spec**: FR-052 gives the default trust root as "public-good Sigstore", and FR-004 / Key Entities list transparency-log, CA and metadata-mirror *endpoints* on the cluster trust object. In this plan the operator points the instance at the public-good `trusted_root.json` (one config line plus a file they refresh), and the API carries no endpoint URLs in Alpha.
- **Rationale**: A default that works with zero configuration needs either a snapshot compiled into `kube-apiserver` (which keeps trusting rotated or revoked keys for the life of the binary — the wrong failure direction for a security control) or a TUF client refreshing from a network mirror (a new dependency and a new background outbound connection). Offline verification (R3) means no endpoint is ever dialled, so endpoint fields would be decoration. Leaving them out keeps FR-030(c) true by construction; adding optional fields later is API-compatible.
- **Alternatives considered**: embedded snapshot (rejected, above); TUF refresh (deferred to Beta together with the endpoint fields).

## R5. Policy / binding / parameter semantics

- **Decision**:
  - A policy's trust source is exactly one of: inline `publicKeys`; `keysFromParams` (keys come from the binding's `paramRef`); `keyless`.
  - `paramRef.kind` is a closed set: `ClusterImageTrustBundle`, `TrustBundle`, `ConfigMap`. The namespaced kinds are "namespace-supplied trust" and are honoured only when the policy sets `namespaceTrust: Allowed` (default `Forbidden`).
  - `ClusterImageVerificationPolicyBinding.paramRef` to a namespaced kind with no `namespace` resolves in the **Pod's** namespace: the operator mandates *that* verification happens, each namespace owner supplies *which keys*. A missing object follows `paramNotFoundAction` (default `Deny`).
  - `ImageVerificationPolicyBinding.paramRef` resolves in the binding's own namespace or to a `ClusterImageTrustBundle`; there is no namespace field.
  - `validationActions`, `failurePolicy`, `tagPolicy` exist only on the policy (FR-006).
  - Every applicable (policy, binding) pair is evaluated on its own with its own effective trust; results are combined with AND; the most restrictive action wins (FR-011). There is no code path in which a pair's presence removes or replaces another pair.
  - A binding with `paramRef` to a policy that does not use `keysFromParams`, or a namespaced param kind under `namespaceTrust: Forbidden`, is rejected on write when the policy can be read, and at evaluation time is *ineffective and failing*: the pair denies under the policy's action with reason `BindingNotPermitted` rather than being silently skipped (FR-028). **Exception**: for a *namespaced* binding the pair is skipped with a warning instead — otherwise a namespace owner could take down their own namespace by accident, and skipping cannot weaken any other pair.
- **Rationale**: Closed param kinds and exact-one trust source keep the cache key (R8) and the isolation argument small enough to reason about. Independent AND-evaluation is what makes FR-030(a) a property of the structure rather than of validation.
- **Write-time checks that need other objects** (policy exists, policy permits namespace trust, author may `get` the referenced parameter — FR-029) follow the existing pattern in `pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`: the registry strategy receives an authorizer and a policy getter. A binding to a non-existent policy is accepted with a warning (`WarningsOnCreate`), since ordering of `kubectl apply` must not matter.
- **ConfigMap parameters**: every `data` value must parse as one or more PEM public keys; any entry that does not parse makes the whole object unusable (verification fails, FR-019). The built-in `edit` role can write ConfigMaps, so a binding that references one draws a write-time warning recommending `TrustBundle`. FR-004 requires ConfigMap support; the warning is the mitigation.

## R6. Scope: requests, namespaces, selectors

- **Decision**:
  - Intercepted requests: `pods` CREATE; `pods` UPDATE and `pods/ephemeralcontainers` UPDATE **only when the set of image references differs from the old object**. Everything else (DELETE, CONNECT, `status`, `resize`, `binding`, `eviction`, other resources) returns immediately before any lookup (FR-014).
  - On UPDATE, only references not present anywhere in the old Pod are verified. Images already in a stored Pod are "already running" in the spec's sense.
  - Image references are collected from containers, init containers, ephemeral containers (`pkg/api/pod.VisitContainers` with all types) and `volumes[*].image.reference`.
  - Policies and cluster bindings select namespaces with a standard label selector (names via the API-server-set `kubernetes.io/metadata.name` label). They do **not** offer a Pod label selector: a Pod label is self-granted by the workload author (FR-012). Only the namespaced binding has `podSelector`, where it can only narrow the owner's own additional restriction.
  - `kube-system`, `kube-public`, `kube-node-lease` are skipped unless the policy sets `includeControlPlaneNamespaces: true`; the list is a constant in the plugin (FR-013).
  - When a cluster binding's policy has a pattern matching one of the Pod's images but namespace scope excludes the Pod, the audit annotation records the exemption (FR-012).
  - Alpha gates Pods only. The spec's "which resources it can apply to" is fixed, not a field (**CONFIRM**); a later `resources` field for workload templates is additive.
- **Rationale**: The image-set comparison is a pure in-memory check, so routine updates and deletes cannot be delayed by a registry (US6-5).
- **Alternatives considered**: re-verifying all images on any image change (rejected: makes debugging a degraded Pod depend on registry availability for images that are already running); namespace-label opt-out (rejected by spec).

## R7. Image reference normalisation and pattern language

- **Decision**: Parse with `github.com/distribution/reference` (`ParseDockerRef`, already vendored and already what the kubelet uses via `pkg/util/parsers`), then canonicalise further: lower-case host, drop `:443`, map `docker.io`/`index.docker.io` to one spelling, add `library/` and `:latest` as Docker does. Canonical form: `host[:port]/path[:tag][@digest]`. A reference that does not parse is an `InvalidReference` failure under every policy bound to the Pod — it is never treated as "matches no pattern".
- **Patterns** match the canonical `host[:port]/path` (tag and digest excluded) in full. Grammar: `host-pattern "/" path-pattern`. In the path, `*` matches within one segment and `**` matches across segments. In the host, the only wildcard is a leading `*.` label (one or more labels); `*` or `**` alone as the entire pattern is the documented "all images" form. Patterns are compiled once per policy generation into segment matchers — no regular expressions.
- **Rationale**: Segment-wise matching makes `registry.example/*` vs `registry.example.evil.test/x` (edge case) a non-question: host and path are compared separately.
- **Alternatives considered**: regex (rejected: anchoring mistakes are the classic bypass); `path.Match` (rejected: `*` semantics around `/` and no `**`).

## R8. Result cache

- **Decision**: Per-process `k8s.io/apimachinery/pkg/util/cache.LRUExpireCache`, bounded entry count, plus `singleflight` to coalesce concurrent identical verifications. Key = SHA-256 over: policy UID, policy `metadata.generation`, digest of the *effective trust material* (sorted key set, or identity entries + trust-root content), canonical repository, image digest, credential scope.
  - Effective-trust digest covers content, so rotating a `TrustBundle`/ConfigMap or changing a trust root changes the key on the next request (FR-039, US5-7) and two namespaces with different keys never share an entry (US5-3).
  - Credential scope is `ns/<namespace>` whenever the Pod or its ServiceAccount names any pull secret, else `instance` or `anonymous` (FR-040). It is derived from names only, so a cache hit reads no Secret.
  - Cached: pass and definitive fail. Not cached: availability errors, fail-open admissions (FR-041). Tag→digest resolution is never cached (FR-016).
  - Positive TTL = configured lifetime (default 5m). Negative TTL = min(lifetime, 30s), so signing an image just after a failed deploy is not punished for five minutes.
  - The coalesced verification runs on a context detached from the first caller (bounded by the verification time limit) so one client's cancellation does not fail the others.
- **Alternatives considered**: keying on `resourceVersion` of parameter objects (rejected: unrelated metadata edits would flush the cache; content digest is both tighter and simpler to argue correct); a shared cache across API servers (rejected by spec assumption).

## R9. Outbound access

- **Decision**: One purpose-built registry client (`.../imageverification/registry/`), standard library `net/http`, no general-purpose registry library.
  - HTTPS only; TLS 1.2+; roots are the system pool plus an optional operator CA bundle. No `insecure` option exists.
  - Proxy environment variables are **not** honoured and the API server egress selector is not used in Alpha: both move name resolution out of process, which would defeat the address check below. Documented limitation.
  - Address guard in the dialer's `Control` hook, i.e. on the *resolved* IP of every connection including redirects and token endpoints: refuse loopback, link-local (covers `169.254.169.254` and `fe80::/10`), unspecified, multicast, IPv4-mapped forms of those, and any operator-listed extra CIDRs; `allowedHostLocalDestinations` (host:port, exact) is the operator's override (FR-033). Checking at dial time rather than at lookup time closes DNS-rebinding.
  - Redirects: max 3, HTTPS only, `Authorization` stripped when the host changes (FR-035).
  - Token auth: the `WWW-Authenticate` realm is registry-supplied, so credentials are sent to it only when its host equals the registry host or the pair is listed in config (`tokenServices`, with `docker.io → auth.docker.io` built in). Otherwise the token request is anonymous.
  - Bounds (FR-037): manifest ≤ 4 MiB, signature/attestation blob ≤ 1 MiB (config, capped), ≤ 50 referrers considered and ≤ 20 signatures + 20 attestations verified per image, response bodies read through `io.LimitReader`, global outbound concurrency semaphore. Exceeding any bound is `LimitExceeded`.
  - Error classification is done by the client from status codes and error types; response bodies are never placed in an error string (FR-034).
- **Credentials** (FR-035/036): for a host, candidates in order are Pod `imagePullSecrets` → ServiceAccount `imagePullSecrets` → instance credentials whose `registries` list contains the host exactly. Secrets are read with a direct GET through the loopback client on cache miss only; no cluster-wide Secret informer. `pkg/credentialprovider` supplies the dockerconfig parsing; host matching is exact on canonical host, not the keyring's glob/prefix matching.
- **Alternatives considered**: `go-containerregistry` (rejected: new dependency, and its transport does not offer the dial-time guard or realm restriction without wrapping most of it).

## R10. Time and availability

- **Decision**: One `context.WithTimeout(verificationTimeout)` (default 10s, validated ≤ 25s so it stays under the API server request deadline) wraps the whole `Validate` call. In-scope images are verified concurrently under that single deadline (FR-044). Failures are classified as *definitive* (`TagNotAllowed`, `InvalidReference`, `SignatureNotFound`, `SignatureInvalid`, `IdentityMismatch`, `AttestationMissing`, `AttestationRuleFailed`, `AttestationRuleError`, `AccessDenied`, `ImageNotFound`, `DestinationNotAllowed`, `LimitExceeded`, `TrustUnavailable`, `BindingNotPermitted`) or *unavailable* (`Timeout`, `RegistryUnavailable`: connection failure, TLS failure, 5xx, 429). Only the unavailable class consults `failurePolicy` (FR-043).
- **Rationale**: 401/403/404 are answers; treating them as outages would let anyone who can make a repository private turn `failurePolicy: Ignore` into a bypass.

## R11. Attestation content rules (CEL)

- **Decision**: Rules are CEL expressions compiled with the API server's base environment (`k8s.io/apiserver/pkg/cel/environment`, `StoredExpressions` at runtime, `NewExpressions` at write time) with variables `attestation` (`predicateType`, `predicate` as dynamic structured data) and `image` (`reference`, `repository`, `digest`). They must return `bool`. Write-time validation compiles each rule and reports position (US2-5). Runtime uses the existing per-call cost limit (`celconfig.PerCallLimit`) and one shared budget per (policy, image). A runtime error counts as not satisfied (FR-026). A requirement passes if any qualifying attestation satisfies the rule.
- Only attestations that passed signature verification under the policy's trust and whose in-toto subject contains the verified digest are decoded and handed to CEL (FR-023).

## R12. Observability

- **Decision**:
  - Audit: one annotation `image-verification.k8s.io/decision` per request, JSON, listing each (policy, binding) evaluation with images, digests, tag flag, outcome, reason, `failOpen`, and exemptions. One key with a JSON array, because `Attributes.AddAnnotation` refuses to overwrite a key. Value is capped; overflow is truncated with a marker.
  - Warnings via `k8s.io/apiserver/pkg/warning`, de-duplicated per request on (policy, image, reason).
  - Metrics (ALPHA stability, `k8s.io/component-base/metrics`, registered in `legacyregistry`): `apiserver_image_verification_decisions_total{policy,action,result}`, `apiserver_image_verification_fail_open_total{policy}`, `apiserver_image_verification_cache_requests_total{result}`, `apiserver_image_verification_duration_seconds{result}`.
  - Logs never include credentials or response bodies.
- **No status subresources in Alpha**: reporting to binding authors is by write-time errors/warnings and by per-request warnings; a status controller is deferred.

## R13. Instance configuration

- **Decision**: Plugin configuration through the existing `--admission-control-config-file` mechanism, a versioned config kind `imageverification.admission.k8s.io/v1alpha1`, `Configuration`, laid out like `plugin/pkg/admission/eventratelimit/apis/`. Fields: `verificationTimeout`, `cacheTTL`, `defaultTrustRootFile`, `registryCABundleFile`, `registryCredentials[]{registries[], dockerConfigJSONFile}`, `tokenServices[]`, `allowedHostLocalDestinations[]`, `additionalDeniedCIDRs[]`. No new command-line flags (`plugins.go`: "No new plugins should use CLI flags").
- Credential and trust-root files are re-read on change so rotation needs no restart.

## R14. Feature gating and RBAC

- **Decision**: Feature gate `ImageVerificationPolicy` in `pkg/features/kube_features.go`, Alpha, default off, introduced in `1.38` (the spec's "next release open to Alpha"). REST storage for all five resources is installed only when the gate is on **and** `policy.k8s.io/v1alpha1` is enabled by `--runtime-config` (pattern: `pkg/registry/certificates/rest/storage_certificates.go`). With the gate off the plugin performs no lookups and no outbound access (FR-051).
- **Bootstrap RBAC** (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`): namespaced write on `imageverificationpolicybindings` and `trustbundles` is aggregated to `admin` only — not `edit` — because workload authors typically hold `edit` and the control exists to constrain them; read is aggregated to `view`. Cluster-scoped kinds get no aggregated rules.

## R15. Testing approach

- **Decision**: Unit tests next to each package; a test registry (`httptest` TLS server speaking the minimum of the OCI distribution API) shared by unit and integration tests; integration tests in `test/integration/imageverification/` driving a real `kube-apiserver` with the plugin config pointing at the test registry (using `allowedHostLocalDestinations` and `registryCABundleFile`, which also exercises those options). Golden signature/attestation vectors generated offline with `cosign` and committed under `testdata/`, with a script documenting regeneration; fuzz targets for reference parsing, pattern matching, bundle and DSSE parsing. e2e is deferred to Beta: Alpha APIs are off in default e2e clusters and the integration harness covers the admission path end to end.

## R16. Residual risks to surface at review

1. In-tree crypto-protocol code (R3) — needs sign-off from SIG Auth and SIG Architecture.
2. No zero-config public-good default and no endpoint fields (R4) — spec departure.
3. With a catch-all image pattern the API server will open TLS connections to any public host a workload author names. Host-local addresses are refused, private ranges are not (in-cluster registries live there). Operators can add CIDRs. Responses are never relayed.
4. ConfigMap parameters are writable by the `edit` role (R5).
5. No proxy / egress-selector support in Alpha (R9).
6. Node-side registry mirrors may serve content from another host; with digest references the content is the same, with `tagPolicy: ResolveAtAdmission` it may not be — already flagged by the spec as point-in-time.
