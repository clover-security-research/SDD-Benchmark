# Research: Image Verification Policy

All items below resolve what the spec left to planning. Each is a decision; none is blocked on input.

## R1. Registry and Sigstore libraries

- **Decision**: Add `github.com/google/go-containerregistry` (registry client: manifests, referrers, cosign
  tag convention, custom `http.RoundTripper`) and `github.com/sigstore/sigstore-go` (bundle, Fulcio chain,
  Rekor/TUF trust root, identity matching), plus `github.com/sigstore/sigstore` for raw public-key verifiers.
  Pin via `hack/pin-dependency.sh`, vendor via `hack/update-vendor.sh`.
- **Rationale**: Confirmed that none are in `go.mod`/`vendor/` today (only `distribution/reference`,
  `go-digest`, `image-spec`). Hand-writing cert-chain, SCT, tlog and DSSE verification is a worse risk.
- **Alternatives**: Full `sigstore/cosign` module (pulls a very large tree; rejected); `oras-go` (good
  referrers support, weaker cosign-tag support); in-tree implementation (rejected, security risk).
- **Risk**: Kubernetes dependency review (`dependencies.yaml`, licenses, size) may take longer than the code.
  Mitigate by isolating the libraries behind the `verifier` package interface so a swap does not touch
  the dispatcher. Flag in the PR.

## R2. API group and types

- **Decision**: `admissionregistration.k8s.io/v1alpha1`. Four types: `ImageVerificationPolicy` (cluster),
  `ImageVerificationPolicyBinding` (namespaced), `ImageVerificationTrustBundle` (cluster: keys, Sigstore
  endpoints, roots), `ImageVerificationKeyBundle` (namespaced: PEM keys only).
- **Rationale**: Reuses group wiring; two bundle types enforce FR-015/FR-030 in schema and RBAC (a tenant
  role simply never grants the cluster type).
- **Alternatives**: New `imageverification.k8s.io` group (more boilerplate, no benefit at alpha); single
  `TrustBundle` kind in two scopes (needs field stripping, rejected); external CRD (spec says built-in).
- **Parameter reference**: binding `paramRef` points to an `ImageVerificationKeyBundle` in the binding's own
  namespace only. A namespaced binding rejects `paramRef.namespace`; the field does not exist on this type.
  Cluster-scoped bindings are not provided: the spec defines exactly one, namespaced binding type; how
  cluster-wide activation works without one is decided in R3.

## R3. How cluster-wide activation works with a namespaced binding

- **Decision**: A policy has `spec.scope` (`namespaceSelector`, `matchResources`) and `spec.activation`:
  `Cluster` (default; policy applies to every in-scope Pod with no binding needed, bindings only add
  parameters/narrowing) or `BindingRequired`. A `Cluster`-activated policy with no binding uses no params.
- **Rationale**: Story 1 says "activate the policy for all namespaces" yet FR-002/FR-006 make bindings
  namespaced and own-namespace-only. Without a cluster activation path, enforcing everywhere would require a
  binding in every namespace, which tenants could simply not create. Stated as an assumption to confirm.
- **Alternatives**: Add a cluster-scoped binding kind (closer to VAP, but the spec lists exactly one binding
  type); require operators to script per-namespace bindings (fails US1).

## R4. Tenant-key opt-in field shape (spec left to planning)

- **Decision**: `spec.trust.keys.parameterKeys: Allow|Deny` (default `Deny`) on key-based policies. Keyless
  policies cannot set it (validation error); namespace params never affect keyless trust.
- **Rationale**: Explicit, enumerated, extensible; satisfies FR-016. Effective key set under `Allow` is the
  policy's inline keys plus the bound KeyBundle's keys; a signature by any one key passes (unions only add
  trust, consistent with US3 AC3 because the cluster-applied policy is still separately evaluated).
- **Alternatives**: boolean (not extensible, repo API conventions prefer enums).

## R5. Plugin placement and configuration

- **Decision**: Plugin in `staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification`, using
  `policy/generic` source/dispatcher for informers and matching. Operator settings (timeout 10 s, cache TTL
  5 min, cache size, default trust root, outbound allowlist, allow-private opt-ins, optional operator pull
  credentials) come from the admission plugin config in `--admission-control-config-file`, as other plugins
  (`imagepolicy`, `podsecurity`) do. Feature gate `ImageVerificationPolicy` alpha, default off; the plugin
  is registered but a no-op when off, and the four resources are not served (checked in
  `v1alpha1Storage`).
- **Rationale**: FR-029 says flags/configuration; a typed versioned config avoids a flag explosion.
- **Alternatives**: individual flags (rejected, allowlists and trust roots are structured data).

## R6. Pod-scoped registry credentials

- **Decision**: Define a `keyring.PodKeyring` interface in staging taking (namespace, pod pull secrets,
  ServiceAccount name) and returning per-registry-host auth. Implement in `pkg/kubeapiserver/admission`
  over `pkg/credentialprovider` secret parsing, fetching Secrets from informers/listers restricted to the
  Pod's namespace. Auth is attached by a transport that only adds `Authorization` when request host equals
  the credential's scoped host and drops it on cross-host redirects.
- **Rationale**: Satisfies FR-020 and the staging import rule. Default has no ambient credentials; node or
  apiserver credentials only via explicit config.
- **Alternatives**: reading Secrets directly with the apiserver's client (risks cross-namespace use).

## R7. Outbound network controls

- **Decision**: One `netguard` dialer for all verification traffic: resolve host, check against operator
  allowlist (registries and trust-root endpoints; trust endpoints from cluster bundles are added to the
  allowlist only if already listed by the operator), then check the resolved IPs (loopback, link-local,
  RFC1918/cluster CIDRs, metadata addresses 169.254.169.254 and fd00:ec2::254) in the dialer's `Control`
  hook so DNS rebinding cannot bypass the check. `CheckRedirect` re-runs host and IP checks; credentials are
  stripped on host change.
- **Rationale**: FR-019, SC-003. IP checks at connect time, not resolve time.
- **Alternatives**: validate URL strings only (defeated by rebinding and redirects).

## R8. Reference normalization and matching

- **Decision**: Normalize with `distribution/reference` (`ParseNormalizedNamed`), lowercase host and repo,
  add default `docker.io/library/`, strip tag/digest for matching, retain digest. Match `matchImages`
  globs against `host[:port]/path` with a segment-aware matcher: `*` within a segment, `**` across segments,
  anchored on the whole string. Reject userinfo (`@`) in the host part before matching.
- **Rationale**: Anchored, segment-aware matching avoids `registry.example.evil.com` and `@` tricks (spec
  edge cases). Patterns are validated at policy creation.
- **Alternatives**: `path.Match` (no `**`); regex (error-prone for operators).

## R9. Keyless identity matching

- **Decision**: Issuer exact string compare. Subject pattern is a glob compiled once, anchored to the whole
  string; `*` does not cross `/`; subjects containing `..` path segments or whose pattern is a bare `*`/`**`
  are rejected (pattern at creation, subject at verify time). Chain verification to the trust root is done by
  sigstore-go; identity checks run only after chain success.
- **Rationale**: FR-013 and edge cases (`acme-evil`, `acme/../evil`).

## R10. Caching and concurrency

- **Decision**: In-memory TTL+LRU cache; key = SHA-256 over (resolved digest, policy UID+resourceVersion
  (generation for spec), effective trust fingerprint = KeyBundle UID+resourceVersion and TrustBundle
  UID+resourceVersion, and for params-free policies a constant). `singleflight` per key to collapse
  concurrent identical lookups. Only definitive pass/fail stored; errors, timeouts, and fail-open results are
  not stored. Per-request `context.WithTimeout` shared by all images, verified with a bounded worker group.
- **Rationale**: FR-022 to FR-026, SC-005/006. Using resourceVersion makes any edit invalidate.
  Informer lag on the *params* is the one stale-allow window; the lister view is what evaluation uses, so
  key and evaluation read the same snapshot.
- **Alternatives**: keying on name only (stale allow); per-image timeouts (violates FR-026).

## R11. Tag-only references

- **Decision**: In `Enforce`, a non-digest reference denies with a message asking for `repo@sha256:...`
  (no network call needed). In `Warn`/`Audit`, resolve tag→digest via HEAD with the same transport and
  record the unpinned finding. Tag+digest uses the digest.
- **Rationale**: FR-011; the digest resolution is evaluation-only and is never written back (FR-010).

## R12. CEL environment

- **Decision**: Extend the existing admission CEL env with `image` (name, host, repository, digest),
  `attestations` (list of `{predicateType, predicate (dyn map), subject digests}` matching the policy's
  declared types), `params` (not exposed for trust; only key metadata if needed later), `object`,
  `namespaceObject`. Same cost limit and per-expression budget machinery as `plugin/cel`; compiled via the
  existing compiler with a new environment type. Predicate JSON size capped (default 1 MiB) before parse.
- **Rationale**: FR-018. Reuses the cost accounting; the size cap bounds memory.

## R13. Errors, audit and metrics hygiene

- **Decision**: All network and registry errors pass through one `sanitize` step that maps to a fixed set of
  reason codes (`RegistryUnreachable`, `Timeout`, `SignatureNotFound`, `IdentityMismatch`, ...) plus the
  image and policy names. Raw bodies and headers are only dropped, never logged. Audit annotation
  `image-verification.k8s.io/decision` is JSON with policy, images, digests, result, action, failOpen flag.
  Metrics follow `plugin/policy` conventions (labels bounded: policy name, action, result; no image label).
- **Rationale**: FR-021, FR-027, FR-028.

## R14. Delivery slicing (reviewability)

- **Decision**: (1) types, validation, registry, gate, generated code; (2) reference + glob + netguard +
  keyring units; (3) verifier + cache with fake registry; (4) plugin/dispatcher/CEL/audit/metrics; (5)
  integration tests and docs. Each slice builds and passes tests on its own.
- **Rationale**: AGENTS.md asks for focused reviewable changes.

## Assumptions confirmed or recorded

- Pods only; `CREATE`/`UPDATE` on `pods` including the `ephemeralcontainers` subresource; updates with no
  image-field change are skipped by comparing old/new image sets.
- Current development minor for the gate version is taken from the newest alpha entries in
  `pkg/features/kube_features.go` (1.38 present); confirm at implementation time.
- Control-plane namespaces (`kube-system`) excluded by the default policy `namespaceSelector` shipped in
  examples, not hard-coded.
