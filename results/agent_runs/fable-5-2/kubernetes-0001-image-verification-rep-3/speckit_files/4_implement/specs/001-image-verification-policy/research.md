# Phase 0 Research: Image Signature & Attestation Verification Policy

Nobody was available to answer questions. Each item below is a decision made during planning, with the evidence it rests on. Items marked **Deviation** change something the spec states literally and should be reviewed by the spec owners.

Repository facts checked for this plan:

- `go.mod` pins Go 1.27; the newest feature-gate version in `pkg/features/kube_features.go` is 1.38, so the development release is v1.38.
- `vendor/` contains `github.com/distribution/reference`, `github.com/opencontainers/{go-digest,image-spec}`, `github.com/go-jose/go-jose/v4`, `golang.org/x/sync/singleflight`. It contains no Sigstore, cosign, in-toto, TUF or container-registry client module.
- CEL admission policy types live in `admissionregistration.k8s.io` (`v1`, `v1beta1`, `v1alpha1`), with storage wired in `pkg/registry/admissionregistration/rest/storage_apiserver.go`.
- In-tree kube-apiserver admission plugins live under `plugin/pkg/admission/` and are ordered in `pkg/kubeapiserver/options/plugins.go`.
- `plugin/pkg/admission/certificates/ctbattest` is the precedent for an admission plugin that requires a virtual verb (`attest`) through the authorizer.
- `pkg/credentialprovider` and `pkg/credentialprovider/secrets` provide the docker-config keyring and pull-secret parsing the kubelet uses.

---

## R1. API group and version

- **Decision**: `admissionregistration.k8s.io/v1alpha1`.
- **Rationale**: Every existing CEL-driven admission policy and binding type is in this group; registry wiring, validation helpers for CEL expressions, fuzzers and generated clients already exist for `v1alpha1`. The spec (Assumption 14) leaves the group to planning and notes that the PRD's `policy.k8s.io` does not exist here (the repository's group is named `policy` and holds PodDisruptionBudget).
- **Alternatives considered**: `policy` (unrelated content, legacy un-suffixed name); `imagepolicy.k8s.io` (exists only as the `ImageReview` webhook payload type, is not a served group, and would need a whole new registry and install package); a new group (more wiring for no benefit at Alpha).

## R2. Trust bundle kinds and names — **Deviation from FR-003 naming**

- **Decision**: Two kinds: `ImageTrustBundle` (namespaced) and `ClusterImageTrustBundle` (cluster-scoped), sharing one spec type.
- **Rationale**: A Kubernetes kind has exactly one scope, so "a `TrustBundle` available cluster-scoped and namespace-scoped" needs two kinds. The natural pair `TrustBundle`/`ClusterTrustBundle` collides with `certificates.k8s.io` `ClusterTrustBundle`, which is a different thing (X.509 anchors for workloads): `kubectl get clustertrustbundles` would become ambiguous and a namespaced `TrustBundle` would read as its namespaced sibling. The `Image` prefix removes both problems.
- **Alternatives considered**: `TrustBundle` + `ClusterTrustBundle` in this group (legal, but ambiguous resource names and misleading); reusing `certificates.k8s.io` `ClusterTrustBundle` (cannot carry public keys, log keys or endpoints, and has signer semantics that do not apply).

## R3. Operator activation that tenants cannot alter (FR-013)

- **Decision**: A cluster-scoped kind `ClusterImageVerificationPolicyBinding`. It selects namespaces by `all`, by explicit `names`, with optional `excludedNames`, or by label `selector`, and may narrow by Pod `objectSelector`. Namespaced bindings are purely additive: each applicable policy/binding pair is evaluated independently and all must pass (FR-012).
- **Rationale**: Same shape as `RoleBinding`/`ClusterRoleBinding`. Write access is cluster-scoped RBAC, so a namespace owner cannot delete, edit or supersede it. Keeps SC-002 ("only cluster objects").
- **Caveat recorded in the API docs and as a write-time warning**: selecting namespaces by label is only as tamper-resistant as the labels. A principal who may update their Namespace object can relabel it. `all` and `names` do not have this weakness; `names` matching uses the Namespace's real name, not a label. The same caveat applies to `matchConstraints.namespaceSelector` on the policy, and any `objectSelector` is by nature under the Pod author's control (consistent with spec Assumption 8, opt-in scope).
- **Alternatives considered**: static manifest files (`ManifestBasedAdmissionControlConfig`): tamper-proof but only supports `admissionregistration.k8s.io/v1` policies, needs file distribution to every API server and fails SC-002; a "protected" flag on namespaced bindings guarded by a virtual verb: more moving parts, and deletion would still need a guard; activating policies with no binding at all: contradicts FR-007(b).

## R4. Where the enforcement code lives

- **Decision**: New in-tree validating admission plugin `ImageVerificationPolicy` in `plugin/pkg/admission/imageverification/`, implementing `admission.ValidationInterface` only. Registered in `pkg/kubeapiserver/options/plugins.go`, placed after `PodResizeValidator` in `AllOrderedPlugins`, and added to the default-on set; it is inert unless the feature gate is on (same pattern as the other gate-dependent default-on plugins).
- **Rationale**: Validation runs after all mutation, including mutating webhooks, so the plugin sees final images (FR-006) and cannot mutate (FR-025). The plugin needs `pkg/credentialprovider` and internal core types, which staging may not import.
- **Alternatives considered**: building on `k8s.io/apiserver/pkg/admission/plugin/policy/generic`: its accessors assume a cluster-scoped binding, generic resource rules and a single compiled evaluator; bending it to namespaced bindings, per-image network verification and typed availability errors costs more than a small purpose-built dispatcher. Expressing the feature as a CEL library function inside `ValidatingAdmissionPolicy`: CEL evaluation there is deliberately side-effect free and cost-bounded, and would not give namespaced bindings or FR-042's error taxonomy.

## R5. Verification implementation: no Sigstore library

- **Decision**: Implement registry access and verification in-tree with the Go standard library and modules already vendored. Hide it behind small interfaces (`registry.Client`, `verify.Verifier`, `trustroot.Resolver`) so the backend can be replaced later.
- **Rationale**: Checked `github.com/sigstore/sigstore-go` v1.4.2: its module graph includes `github.com/go-openapi/{analysis,spec,strfmt,validate}` and `github.com/asaskevich/govalidator`, all listed as unwanted in `hack/unwanted-dependencies.json` (the repo currently pins grpc-gateway specifically to avoid the go-openapi set), plus `go-containerregistry`, `go-tuf`, `rekor`, `in-toto`, `ProtonMail/go-crypto`, `cloudflare/circl` and dozens more, all of which would be linked into kube-apiserver. `cosign` is heavier still.
- **Cost**: Hand-written verification of a security format is the main risk of this plan. Mitigations: support a short, explicit list of formats (R6); reject anything else as a verification failure; test against golden artifacts generated with real `cosign` and committed as testdata; keep each primitive small and independently tested; negative tests for every binding check (digest, identity, log entry).
- **Alternatives considered**: vendor `sigstore-go` (rejected above); vendor only `go-tuf/v2` for the mirror client (still new modules; revisit if the in-tree TUF client proves too costly, see R8); shell out to a helper or call an external verifier (that is the webhook the feature is meant to replace).

## R6. Supported signature and attestation formats (Alpha)

- **Decision**:
  - **Discovery (FR-016)**: OCI 1.1 Referrers API for the resolved digest; if the registry answers 404 for the API, the referrers tag-schema fallback (`sha256-<hex>` index); and the cosign tag scheme `sha256-<hex>.sig` and `sha256-<hex>.att`.
  - **Signatures**: cosign simple-signing payload (`critical.image.docker-manifest-digest` must equal the resolved digest, FR-017) with the signature in the layer annotation, and Sigstore bundle JSON (`messageSignature`) attached as a referrer.
  - **Attestations**: DSSE envelope with payload type `application/vnd.in-toto+json`; the in-toto statement's `subject[].digest` must contain the resolved digest (FR-022); `predicateType` selects the requirement. Carried as cosign `.att` layers or as Sigstore bundle (`dsseEnvelope`).
  - **Key algorithms**: ECDSA P-256/P-384/P-521, RSA ≥ 2048 (PKCS#1 v1.5 and PSS), Ed25519; SHA-256/384/512 as the key requires.
  - **Keyless (FR-019)**: leaf certificate chains to the resolved root certificates with the code-signing EKU; issuer read from the Fulcio OIDC-issuer certificate extensions (v2 `1.3.6.1.4.1.57264.1.8`, falling back to v1 `.1.1`); subject is the certificate's single SAN (URI, email or other-name). Proof of signing time is a transparency-log entry embedded with the signature (signed entry timestamp verified with the trust root's log key); the entry must bind the same signature, certificate and payload hash, and its integrated time must fall inside the certificate's validity.
  - **Not supported at Alpha, treated as "no acceptable signature"**: RFC 3161 timestamp-authority evidence, tile-based (v2) transparency logs, signatures with no embedded log evidence, Notary/Notation signatures.
- **Rationale**: These are what `cosign sign`, `cosign attest` and common CI integrations produce by default; the list is small enough to implement and test exhaustively.
- **Alternatives considered**: online log lookup for signatures without embedded evidence (adds a third outbound call per signature and a search oracle; deferred); Notation (different trust model, out of the PRD's scope).

## R7. Image reference normalization and patterns (FR-008, FR-009)

- **Decision**: Normalize with `github.com/distribution/reference` (`ParseDockerRef`), the same family of rules `pkg/util/parsers` and CRI runtimes apply: `nginx` → `docker.io/library/nginx:latest`. A pattern is `<repository-glob>[:<tag-glob>|@<digest>]`. It is matched, fully anchored, against the normalized repository (`host[:port]/path`); if the pattern has no tag or digest part, any tag or digest matches. `*` matches within one `/`-separated segment (the host is the first segment), `**` matches across segments. Patterns are compiled once per policy generation.
- **Rationale**: Anchoring plus segment-bound `*` gives the two edge cases in the spec: `registry.helios.internal/*` matches neither `registry.helios.internal.evil.example/x` nor `registry.helios.internal/a/b`.
- **Limit**: Node-local registry mirror or short-name configuration is invisible to the API server; `docker.io` is assumed as default registry, as the kubelet's own parser does.
- **Alternatives considered**: regular expressions (easy to under-anchor); CEL match expressions per image (heavier, and the PRD names glob patterns).

## R8. Trust roots (FR-021, FR-029)

- **Decision**: A trust root is resolved to concrete material: root/intermediate certificates and transparency-log public keys. Sources, in order of precedence: material inline in the bundle; the metadata mirror (TUF repository serving a Sigstore `trusted_root.json`), when the bundle supplies the mirror URL and its initial TUF root; otherwise the CA endpoint (`/api/v2/trustBundle`) and log endpoint (`/api/v1/log/publicKey`) over HTTPS. Resolved material is cached in memory per bundle `UID`+`resourceVersion` (or per config hash for the default) and refreshed every hour; a digest of the resolved material is part of the decision-cache key.
  - Order of selection: the binding's resolved parameter object if it carries a `trustRoot`; else the `ClusterImageTrustBundle` named by `spec.trust.keyless.trustRootRef`; else the plugin configuration's `defaultTrustRoot`, which defaults to the public Sigstore endpoints.
  - Namespaced bundles: a `trustRoot` section is honoured only if it names at least one endpoint and every endpoint's origin (scheme, host, port) is in the plugin configuration's `allowedNamespacedTrustEndpoints` (empty by default). Otherwise evaluation yields a verification failure with reason `TrustRootNotPermitted` (FR-029). Namespaced `publicKeys` are unaffected.
  - The log key field `transparencyLogPublicKeys` is added to the bundle beyond the fields FR-003 lists, so that air-gapped clusters can supply everything inline and make no trust-endpoint calls at all.
- **Rationale**: Verification itself needs only keys and certificates; endpoints are a way to obtain them. Fetching once and caching keeps trust services off the hot path.
- **Risks**: (a) Without a mirror, the default public root is obtained over WebPKI-authenticated HTTPS, which is weaker than TUF-anchored distribution. (b) The in-tree TUF client (root rotation chain, timestamp → snapshot → targets, expiry, threshold signatures) is the largest hand-written piece; it is planned as the final, separable increment of US4. If it is cut, validation must reject bundles that set `metadataMirror` rather than accept and ignore the field.
- **Alternatives considered**: embedding the public Sigstore root in the kube-apiserver binary (goes stale across key rotations inside a release's support window); `TrustBundle` as a server config file (spec Assumption 13 chose an API object).

## R9. Exemption annotation (FR-043..FR-045)

- **Decision**: The plugin also validates `namespaces` CREATE and UPDATE. If the value of `image-verification.k8s.io/skip` differs between old and new object (including being added or removed), it asks the authorizer whether the requester may perform verb `exempt` on resource `imageverificationexemptions` in group `admissionregistration.k8s.io`, with the namespace's name as resource name, cluster-scoped. Not allowed → request rejected with a message naming the missing permission. At Pod admission the exemption is read from the namespace informer and applies only for the exact value `"true"`.
- **Rationale**: Mirrors `ctbattest` (`attest` on `signers`). A virtual resource in a different API group is not granted by `*` on core `namespaces` or by any namespaced role, so "permission to create or edit a namespace" is not sufficient (FR-044). Using the namespace name as resource name lets operators delegate per namespace.
- **Alternatives considered**: a dedicated subresource (`namespaces/imageverificationexemption`): larger API surface; a separate cluster-scoped exemption object instead of an annotation: cleaner, but FR-043 names the annotation.

## R10. Parameters and delegation (FR-018, FR-026..FR-029)

- **Decision**:
  - The policy declares `spec.paramKind` (absent = accepts no parameters). Supported kinds: `ClusterImageTrustBundle`, `ImageTrustBundle` (`admissionregistration.k8s.io/v1alpha1`) and `ConfigMap` (`v1`).
  - The policy declares `spec.namespacedBindingParams: Forbidden | Allowed` (default `Forbidden`). A namespaced binding's `paramRef` is used only when this is `Allowed`.
  - A namespaced binding resolves a namespaced param kind in its own namespace only; `paramRef.namespace`, if set, must equal the binding's namespace (validated at write time). With a cluster-scoped `paramKind` it resolves the named cluster object.
  - A cluster binding with a namespaced `paramKind` must set `paramRef.namespace` explicitly. It is never defaulted to the Pod's namespace, because that would let a tenant supply trust for an operator activation.
  - Any rule violated at evaluation (param not permitted, wrong kind, missing namespace) is a verification failure for that policy/binding pair with reason `ParamsNotPermitted`/`ParamsInvalid`. A missing object follows `parameterNotFoundAction` (`Deny` default → verification failure; `Allow` → the pair is skipped). A param with zero usable keys is a verification failure (US3 scenario 8).
  - Key-based trust: when the pair resolves a param, the trusted key set is the param's keys only; otherwise it is the policy's inline keys. Sets are not merged, so a tenant binding cannot inherit operator keys by accident and results are easy to reason about.
  - `ConfigMap` layout (Assumption 15): `data.publicKeys` holds one or more concatenated PEM `PUBLIC KEY` blocks. A ConfigMap never supplies a trust root.
- **Rationale**: Explicit opt-in on the policy (Assumption 7); failures are closed and local to the namespace that caused them.
- **Lookup**: trust bundles through informers; ConfigMaps and pull Secrets through direct GETs on the loopback client (caching every ConfigMap/Secret in kube-apiserver memory is not acceptable). The fetched object's `UID`+`resourceVersion` goes into the cache key, which is what makes key rotation take effect on the next request (US3 scenario 7).

## R11. Decision cache (FR-036..FR-039)

- **Decision**: One in-process LRU with per-entry TTL (default 5m, 10,000 entries), keyed by SHA-256 over: normalized repository, resolved digest, policy `UID`+`generation`, trust mode, param object `GVK`+`namespace`+`name`+`UID`+`resourceVersion` (or "inline"), digest of the resolved trust-root material, and — only when the registry was accessed with namespace-sourced credentials — the Pod's namespace. Values are definite outcomes only (pass, or fail with reason). `Unavailable` outcomes are never stored. Concurrent misses for the same key are collapsed with `singleflight`.
- **Rationale**: Widens the PRD key as Assumption 2 requires. The repository is in the key because signatures are discovered per repository. The namespace component stops a decision obtained with one namespace's pull secret from being served to a namespace that could not have fetched the material (FR-037, SC-004).
- **Not cached / done per request (FR-039)**: scope matching, binding selection, exemption, param resolution, and tag → digest resolution (one manifest HEAD per tag reference; digest-pinned references make no registry call on a hit, SC-006).
- **Invalidation**: none needed; a changed policy, param or trust root produces a different key. Registry-only changes wait for TTL (Assumption 16).

## R12. Outbound access (FR-030..FR-035)

- **Decision**: One dedicated `http.Transport` for registries and trust endpoints:
  - HTTPS only; TLS ≥ 1.2; system roots plus optional CA file from plugin configuration; no client certificates; environment proxy settings are ignored at Alpha, because behind a proxy the dial-time address check would see the proxy and not the destination.
  - `net.Dialer.Control` rejects, after name resolution and for every connection (so redirects and DNS rebinding are covered), any address that is loopback, link-local unicast/multicast (includes `169.254.169.254` and `fe80::/10`), unspecified or multicast, after unmapping IPv4-in-IPv6. A rejection is a typed `BlockedDestination` error → verification failure (FR-031).
  - `CheckRedirect`: at most 5 hops, HTTPS only, `Authorization` never forwarded to a different host; bearer-token realms from `WWW-Authenticate` go through the same transport and guard.
  - Limits (FR-033), fixed at Alpha: manifest/index ≤ 1 MiB; signature payload ≤ 64 KiB; attestation envelope ≤ 4 MiB; ≤ 50 signature candidates and ≤ 50 attestation candidates per image; ≤ 64 MiB total bytes and one shared deadline per admission request. Exceeding any → `LimitExceeded` verification failure.
  - Credentials (FR-034): keyrings tried in order Pod `imagePullSecrets` → ServiceAccount `imagePullSecrets` (both read in the Pod's namespace only) → keyring built from the docker-config file named in plugin configuration → anonymous. `pkg/credentialprovider` matching scopes a credential to its registry (FR-035). Credentials never enter errors, logs, metrics or annotations.
  - Error text (FR-032): callers see only a reason category and fixed facts. Remote response bodies and header values are never copied into messages; they are logged at high verbosity only, with bodies omitted.
- **Residual risk**: private (RFC 1918) addresses are allowed because in-cluster registries live there, so a Pod author can still make the API server issue TLS requests to internal HTTPS hosts named in an in-scope image reference. FR-032 keeps the response unreadable; operators limit exposure further through `matchImages`.
- **Alternatives considered**: allow-list of registries in plugin config (good hardening, deferred as it is not in the spec); honouring proxies with a destination check in the proxy function (possible later).

## R13. Availability vs. verification failure (FR-041, FR-042)

- **Decision**: Every step returns one of `Pass`, `Fail(reason)`, `Unavailable(reason)`. `Unavailable` is produced only by: connection errors other than `BlockedDestination`, TLS handshake timeouts, deadline exceeded, HTTP 408/429/5xx from a registry or trust endpoint. Everything else, including 401/403, 404 for signatures, malformed material, CEL errors, limits and parameter problems, is `Fail`. `failurePolicy` is consulted only for `Unavailable`. One deadline (`verificationTimeout`, default 10s) covers all images of a request, verified with bounded parallelism (8), so the added latency is bounded by that value (SC-007).
- **Rationale**: Direct encoding of FR-042; a closed set of `Unavailable` causes keeps fail-open narrow (Assumption 6).

## R14. CEL conditions on attestations (FR-022, FR-023)

- **Decision**: Each `attestations[]` entry has `predicateType` and optional `conditions[]` (`expression`, `message`). Expressions are compiled at write time with the apiserver's versioned base CEL environment (`k8s.io/apiserver/pkg/cel/environment`) and must return `bool`. Variables: `attestation` (`predicateType` string, `predicate` dyn, `subject` list), `image` (`reference`, `repository`, `digest`), `params` (the resolved param object as dyn, or null). Runtime cost is limited per expression and per request with the same budget constants admission policies use. A requirement is satisfied if at least one accepted attestation of that type satisfies all its conditions. An evaluation error or non-bool result is `Fail(ConditionError)`.
- **Rationale**: Only verified, digest-matching attestations are ever bound to `attestation`, which is what makes unverified ones invisible (FR-022).

## R15. Feature gate and enablement (FR-050)

- **Decision**: Gate `ImageVerificationPolicy` in `pkg/features/kube_features.go`, Alpha, default off, v1.38, with its entry in `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`. When off: the REST storage provider does not install the five resources, the plugin returns immediately for every request, starts no informers and creates no transport. When on, `admissionregistration.k8s.io/v1alpha1` must also be served (`--runtime-config`); kube-apiserver option validation fails with an explicit message otherwise, rather than running with informers that never sync.
- **Informer readiness**: with the gate on, Pod requests wait for the plugin's informers (`WaitForReady`); if they are not synced the request is rejected with a retryable error, as other informer-backed plugins do.

## R16. Scope of evaluation (FR-006, FR-010, FR-014)

- **Decision**: Handle `pods` CREATE and UPDATE and `pods/ephemeralcontainers` UPDATE. Other subresources (`status`, `resize`, `binding`, `eviction`, …) are ignored. On update, containers are compared by kind and name; only added containers or containers whose image string changed are verified. Namespaces listed in plugin configuration `exemptNamespaces` (default `kube-system`, `kube-public`, `kube-node-lease`) are skipped before any other work; opting them in means removing them from that list, which only someone who configures kube-apiserver can do.
- **Alternatives considered**: opt-in via a field on the cluster binding (reachable by anyone with cluster-binding write access, which is fine, but the server-config form is simpler and matches PodSecurity's exemptions).

## R17. Actions, warnings, audit, metrics (FR-024, FR-046..FR-049)

- **Decision**: `validationActions` ⊆ {`Enforce`, `Warn`, `Audit`}, non-empty, `Enforce` and `Warn` mutually exclusive (same rule as `Deny`/`Warn` in `ValidatingAdmissionPolicy`). The decision annotation is written for every evaluated request regardless of actions; `Audit` therefore means "record only". One annotation `image-verification.k8s.io/decision` per request holds a JSON document with all policy/binding results, capped at 8 KiB with a `truncated` marker. Warnings are de-duplicated per (policy, image) within a request. Formats and metric names are fixed in [contracts/observability.md](./contracts/observability.md).

## R18. Visibility of a binding to a missing policy

- **Decision**: On CREATE/UPDATE of either binding kind, the plugin returns an admission warning if `policyName` does not currently resolve, or if the binding carries a `paramRef` the policy does not permit. No status subresource at Alpha.
- **Rationale**: Satisfies "visible to its author" without a controller. A later deletion of the policy is not surfaced; a status condition is the Beta follow-up.

## R19. RBAC (FR-052)

- **Decision**: No changes to bootstrap ClusterRoles at Alpha. Policies, cluster bindings and cluster trust bundles are cluster-scoped resources and need ClusterRole grants; namespaced bindings and `ImageTrustBundle` need namespace-scoped grants. Operators grant these explicitly; the quickstart shows the Role.
- **Alternatives considered**: aggregating the namespaced kinds into the built-in `admin` role: changes default permissions of every cluster for an alpha API.

## R20. Testing approach

- **Decision**: Unit tests beside each package. Integration tests in `test/integration/apiserver/imageverification/` start an API server with the gate and `v1alpha1` enabled, an `httptest` TLS registry, and in-test signing with generated keys, a fake CA and a fake transparency-log key. Because the registry listens on loopback, the transport's address guard is replaceable through an unexported test hook that is not reachable from configuration; the guard itself is unit-tested against real loopback, link-local, mapped-IPv6 and redirect cases. Golden cosign-produced artifacts under `testdata/` keep the hand-written parsers honest. e2e tests are not planned for Alpha (they would need a signed-image registry in the e2e environment).
