# Phase 0 Research: Namespaced Workload Identity Federation

All Technical Context unknowns are resolved below. Codebase facts were checked against this
checkout (`main` at d576041686e). Decisions that the spec left to planning are marked **[spec→plan]**.

## R1. Where the API type lives

- **Decision**: Add `WorkloadIdentityFederation` / `WorkloadIdentityFederationList` to
  `staging/src/k8s.io/api/authentication/v1alpha1` (group `authentication.k8s.io`, version `v1alpha1`),
  with an internal type in `pkg/apis/authentication`, defaulting/conversion in
  `pkg/apis/authentication/v1alpha1`, validation in `pkg/apis/authentication/validation`, and storage in
  `pkg/registry/authentication/workloadidentityfederation`. Wire it into
  `pkg/registry/authentication/rest/storage_authentication.go` (which today serves only v1/v1beta1 and
  has no v1alpha1 storage map) and `pkg/controlplane/instance.go` (v1alpha1 is already listed at line ~512).
- **Rationale**: Same group as TokenReview/SelfSubjectReview; FR-001 fixes the group/version. Staging is the
  source of truth for `k8s.io/*`.
- **Alternatives**: A CRD (rejected: authentication must work without the CRD machinery and the apiserver
  needs in-process informers and a gate that removes serving); a separate group (rejected by FR-001).

## R2. Reusing the claim-mapping language **[spec→plan]**

- **Decision**: Reuse the apiserver's CEL compiler/mapper (`k8s.io/apiserver/pkg/authentication/cel`) and the
  mapping and validation logic currently private to `plugin/pkg/authenticator/token/oidc`
  (`getGroups`, `getExtra`, claim validation rules, `claimResolver` excluded). Federation API types for
  `claimMappings` and `claimValidationRules` are *new* v1alpha1 types with the same fields as
  `apiserver.k8s.io` `ClaimMappings` minus `username`/`uid`, and minus `userValidationRules`. Write-time
  validation calls the existing `validation.CompileAndValidateJWTAuthenticator` machinery through a thin
  adapter that fills in a fixed username expression, so error text matches the authentication config.
- **Rationale**: FR-006 demands identical fields, language, environment and validation. Adapting avoids a
  second CEL environment that could drift.
- **Alternatives**: Embed `apiserver.k8s.io` internal types in the public API (rejected: couples a
  public API to an internal config type with fields we must forbid).
- **Refactor needed**: split `oidc.go` so (a) issuer discovery/key-set/verifier and (b) claim→user mapping
  are exported separately from `jwtAuthenticator`; existing behaviour must stay byte-identical (FR-028,
  covered by the existing `oidc_test.go`).

## R3. Authenticator placement and ordering

- **Decision**: New package `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation`
  holds the engine (index by issuer, key sharing, claim evaluation, cache, metrics). In
  `pkg/kubeapiserver/authenticator/config.go` it is unioned **after** the existing token chain
  (including webhook), so it runs only once every operator authenticator declined (FR-008). Wiring happens
  only when the gate is on.
- **Must sit outside the `tokencache` wrapper**: `config.go` wraps the whole token union in
  `tokencache.New(...)` whenever `TokenSuccessCacheTTL` > 0 (default 10 s, `options/authentication.go:164`),
  which caches success/failure by token hash. Inside it, federated tokens would be served from a cached
  outcome without re-verification (FR-010) and could outlive token expiry. The federation authenticator is
  therefore added as a second token authenticator in an outer `tokenunion` around the cached chain; the
  existing chain and its caching are unchanged (FR-028).
- **Trade-off recorded**: a configured authentication *webhook* sees federated tokens first (it must decline
  them). Unavoidable under FR-008; documented in the KEP/docs.
- **Staging constraint**: the engine takes a `ServiceAccountLister`, a `FederationLister`/event source, an
  `authorizer.Authorizer`, and an `egressselector.Lookup` by interface; none import `k8s.io/kubernetes`.

## R4. Federated tokens must not be accepted by the ServiceAccount authenticator (FR-015)

- **Decision**: No change to the SA authenticator's acceptance logic is needed because it only accepts
  its configured issuers. Instead, **reject at write time** any federation whose issuer URL equals one of
  `--service-account-issuer` values or an operator JWT issuer (same `disallowedIssuers` idea as
  `ValidateAuthenticationConfiguration`). A regression test asserts the SA authenticator rejects a token
  from a federated issuer.
- **Rationale**: Prevents a federation from shadowing the local SA issuer (a namespace admin could
  otherwise create a "federation" whose key set would never be consulted but whose existence confuses
  operators/metrics).
- **Alternative**: Allow it and rely on ordering (rejected: SC-006 ambiguity; cluster-to-cluster should
  use the *other* cluster's issuer).

## R5. Per-request verification, cache scope (FR-010, FR-023, A2)

- **Decision**: On every request: parse `iss` (untrusted) → look up candidate federations in an in-memory
  index keyed by issuer URL → verify the signature and `exp`/`nbf`/`iat` (60 s skew) with the shared
  issuer key set → then evaluate audience, subject, validation rules, mappings. The cache stores only the
  **output of CEL claim evaluation** (groups, extra), keyed by
  `(federation UID, federation resourceVersion, SA UID, sha256(canonical verified claims minus exp/nbf/iat/jti))`
  and is consulted **after** signature verification. Entry lifetime = `min(operator TTL, token exp − now)`.
  The key is derived from claims of a *verified* token only.
- **Rationale**: Satisfies A2 (no unverified cache hit) and FR-023 ("other claims unchanged": any change to
  any claim other than the volatile four changes the hash). SA existence is read from the informer lister
  on every request, so FR-012 holds irrespective of the cache.
- **Budget check (FR-025)**: RS256 verify ≈ 30–60 µs, ES256 ≈ 100–200 µs on current hardware; CEL
  evaluation (cache-miss path) is the expensive part and is what the cache saves. A benchmark
  (`BenchmarkFederatedAuthenticate`) with 90% repeated subjects gates the 2 ms p99 claim; failure
  reopens the budget, not verification (A2).
- **Alternatives**: PRD §7.3 cache-by-unverified-claims (rejected, A2); caching verification result by
  token hash (rejected: FR-010 forbids substituting for verification).

## R6. Revocation within 60 s (FR-024, US2)

- **Decision**: The engine subscribes to a shared informer (generated client-go informer from
  `k8s.io/client-go/informers/authentication/v1alpha1`) for federations and to the existing core
  ServiceAccount informer. Event handlers rebuild the issuer index and purge cache entries by federation
  UID / SA UID. Informer lag (sub-second typical) plus the 60 s bound is the SLO. Because cache keys embed
  the federation resourceVersion and SA UID, a missed purge cannot serve stale data.
- **Consent revalidation**: see R7; consent results are cached **≤ 30 s** so a revoke lands inside 60 s.
- **SA recreation (US2.2)**: key embeds SA UID, and the SA is looked up per request; a recreated SA has a
  new UID, so no stale result is reused.
- **Informer start**: the federation informer is only registered when the gate is on, and the engine
  reports "not ready" (declines tokens) until its caches sync.

## R7. Cross-namespace consent (FR-014, A1, A11) **[spec→plan]**

- **Decision**: New RBAC verb **`federate`** on core `serviceaccounts` (resourceName = target SA), checked
  in the target namespace via the apiserver's `authorizer.Authorizer`:
  1. **Write time**: `Create`/`Update` of a federation whose `serviceAccountRef.namespace` differs from
     the federation's namespace requires the requesting user (from request context) to be allowed
     `federate` on `serviceaccounts/<name>` in the target namespace; otherwise 403/Invalid with the missing
     permission and a hint to create a RoleBinding in the target namespace.
  2. **Record**: the system stores the requester in `status.federationCreator`
     (username, uid, groups, extra) at create **and** on any update that changes spec (re-consent). Create
     and update strategies reset/preserve it so users cannot set it; the status subresource strategy
     preserves it, and the spec strategy overwrites any client-supplied value.
  3. **Use time**: when authenticating, for cross-namespace refs the engine runs an authorization check as
     the recorded creator for `federate` on the target SA; the allow/deny result is cached ≤ 30 s keyed by
     `(federation UID, resourceVersion, SA UID)`.
- **Bootstrap policy**: add `federate` on `serviceaccounts` to the `admin` ClusterRole (gated by the
  feature, like other gated rules in `cluster-roles-featuregates.yaml`). RBAC escalation prevention
  requires a granter to hold a verb to grant it; this lets a namespace admin grant consent via an ordinary
  RoleBinding they already know how to write, and lets nobody else do it. Not added to `edit`/`view`.
- **Rationale**: Consent goes to the *creator* (A1), not to the CI platform broadly; it needs no new
  object; it composes with existing RBAC tooling and audit.
- **Alternatives**: Annotation on the target SA (rejected: SA editors, not only admins, could set it, and
  the namespace's own `edit` users can edit SA); a new ConsentGrant object (rejected: more surface for
  alpha); `impersonate` (rejected: wrong semantics, cluster-wide verb); storing creator in an annotation
  (rejected: user-settable, A11).
- **Open for SIG Auth** (spec A1): verb name and whether `admin` should carry it by default.

## R8. Issuer fetching and SSRF defence (FR-016..018, A7) **[spec→plan]**

- **Decision**: One shared `issuerRegistry` keyed by `(url, discoveryURL, sha256(ca))`. Each entry runs a
  single fetch loop: on first reference, on spec change that alters the key, every 10 minutes, and on an
  unknown `kid` (rate-limited, reusing the existing `rateLimitedRoundTripper` approach; the limiter refuses
  rather than blocks, per d576041686e). Entries are reference-counted and stopped at zero references.
  HTTP client rules:
  - CA: federation CA if given, else system roots.
  - Dial control: a `net.Dialer.Control` hook validates the **resolved IP at connect time** (defeats DNS
    rebinding) and refuses loopback, link-local (incl. 169.254.169.254 and fe80::/10, fd00:ec2::254),
    unspecified, and multicast. Also refused unless allowed: private ranges are **permitted** by default
    (cluster-to-cluster issuers are commonly internal) but subject to operator allow/deny CIDRs.
  - `CheckRedirect` re-validates the scheme (`https` only) and host for every hop, max 5 hops; since the
    dial hook runs on each new connection, redirect targets get the same IP checks.
  - `Proxy: nil` (never `ProxyFromEnvironment`), otherwise a proxy would sidestep the dial check.
  - `.svc` / `.svc.cluster.local` hosts: refused by default; permitted only with
    `--workload-identity-federation-allow-in-cluster-issuers`; when permitted they use the Cluster egress
    selector, all others use ControlPlane egress, matching `egressLookupForType` in `oidc.go`.
  - Response bodies limited with `io.LimitReader` (discovery 1 MiB, JWKS 1 MiB).
- **Operator settings**: `--workload-identity-federation-fetch-allow-cidrs` and
  `--workload-identity-federation-fetch-deny-cidrs` (deny wins), plus the in-cluster toggle.
- **Rationale**: FR-017 requires restriction of every hop; connect-time IP checks are the only reliable
  control against rebinding.
- **Alternatives**: Hostname allow-lists only (rejected: bypassable by DNS); denying all private ranges
  (rejected: breaks US6 for internal issuers).
- **Egress-selector note**: the existing authn config gates egress selection behind
  `StructuredAuthenticationConfigurationEgressSelector`; the federation path uses the egress lookup only
  when it is non-nil, without requiring that gate.

## R9. Condition messages (FR-018, FR-019, US3)

- **Decision**: Each fetch loop emits a result `{ok | failure message}` where failure message is exactly
  one of: `GET <url>: status <code>: <first 1024 bytes of body>` (body sanitized to valid UTF-8, control
  characters replaced) or `GET <url>: <dial/TLS error>`. The message is the *only* response-derived
  content ever surfaced. URL userinfo and query are stripped before display. A status controller fans the
  result out to `IssuerReady` on every federation referencing that key; it also maintains
  `ServiceAccountFound`.
- **Writer**: a post-start hook in the kube-apiserver using the loopback client, patching the `status`
  subresource with server-side apply under a fixed field manager. Writes only on condition change.
  Each API server writes; messages are deterministic so concurrent writers converge.
- **Rationale**: Keeps FR-018's "no more than 1 KiB of any response" property structural.

## R10. recentSubjects and write limiting (FR-020, FR-021, A8)

- **Decision**: Each API server tracks per-federation recent subjects in memory (LRU of 20) and flushes to
  `status.recentSubjects` at most once per 60 s per federation (operator-tunable constant, not a flag in
  alpha), only if the set changed. The flush merges with the stored list (newest `lastSeen` wins, cap 20) so
  multiple API servers do not erase each other. Only subjects from **fully authenticated** tokens are
  recorded, to prevent unauthenticated callers filling status.
- **Subject length**: truncate stored subjects to 256 chars (display only).

## R11. Per-namespace cap (FR-007) **[spec→plan]**

- **Decision**: Enforced in the registry `Create` path (a wrapper around the generic store that lists
  federations in the namespace with a consistent read and rejects with `Forbidden`/`Invalid` naming the
  cap). Flag: `--workload-identity-federation-max-per-namespace` (default 50; 0 is rejected).
- **Known limitation**: concurrent creates can exceed the cap by the concurrency level; acceptable for an
  operational limit and documented.
- **Alternative**: validating admission plugin (rejected for alpha: extra plugin registration, ordering
  and enablement surface for the same effect).

## R12. Feature gate, flags, metrics (FR-027)

- **Decision**: Gate `WorkloadIdentityFederation` (alpha, default false) in
  `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` (needed by the staging engine) and
  registered via `pkg/features/kube_features.go` like the existing `genericfeatures` entries, with
  `versioned_feature_list.yaml` and docs refreshed by `make update`. Flags live in
  `pkg/kubeapiserver/options/authentication.go` (`BuiltInAuthenticationOptions`).
  Metrics (namespace `apiserver`, subsystem `authentication`, ALPHA stability):
  `workload_identity_federation_authentication_total{result=success|cache_hit|no_match|invalid}`,
  `workload_identity_federation_issuer_fetch_total{result}`,
  `workload_identity_federation_issuer_fetch_duration_seconds`,
  `workload_identity_federation_cache_entries`. Labels carry **no** issuer URL, subject or namespace
  (unbounded cardinality, attacker-controlled).
- **Stability**: new metrics need entries in `test/instrumentation/testdata/` per repo convention.

## R13. Gate off / downgrade (SC-009, edge cases)

- **Decision**: With the gate off the API group version does not register the resource
  (`ResourceEnabled` + gate check in the storage provider), the engine is not constructed, informer not
  started, the `admin` rule not added. Stored objects remain in etcd untouched.
- **Rationale**: Identical behaviour to a cluster without the feature, verified by a test that compares
  the built authenticator chain with the gate off.

## R14. kubectl (FR-022, US8)

- **Decision**: `kubectl create workloadidentityfederation` (alias `wif`) in
  `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`;
  `describe` via a new describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
  `--issuer=github` → `https://token.actions.githubusercontent.com`; `--issuer=gitlab` →
  `https://gitlab.com`; other values are used as URLs. `--subject` is required for `github|gitlab`
  (A3). `kubectl auth whoami` already prints `extra`, so no change besides a test.
- **API warning (A3)**: Empty `subjects` returns an API warning via `rest.WarningsOnCreate/Update`.

## R15. Testing strategy

- Unit: validation, strategy (creator stamping, cap), engine (index order, verification, cache bounds,
  claim hash), SSRF dial/redirect, condition message formatting, bootstrap policy fixtures.
- Integration (`test/integration/apiserver/oidc` style + `test/integration/auth`): US1–US8 happy/denial
  paths with an in-process OIDC test issuer, revocation within 60 s, consent matrix, gate off.
- Benchmark: `BenchmarkFederatedAuthenticate` (R5).
- Fuzz-ish: table tests for subject-pattern validation.
- Conformance/e2e: out of scope for alpha.

## Resolved clarifications summary

| Item | Resolution |
|---|---|
| Consent mechanism (A1) | `federate` verb on target ServiceAccount, creator recorded in status (R7) |
| Fetch destination controls (A7) | Connect-time IP checks, allow/deny CIDRs, in-cluster opt-in (R8) |
| Cache design (A2) | Post-verification claim-evaluation cache only (R5) |
| Status write limiting | 60 s per federation, merged flush (R10) |
| Cap enforcement | Registry create wrapper, soft under races (R11) |
