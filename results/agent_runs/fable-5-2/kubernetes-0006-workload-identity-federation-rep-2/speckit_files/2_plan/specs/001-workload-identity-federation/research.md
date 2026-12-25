# Phase 0 Research: Namespaced Workload Identity Federation

Nobody was available to answer questions, so every item below is a decision made during planning. Items marked **[review]** change something a reader of the spec might assume and should be looked at by SIG Auth.

Findings about the repository were taken from the tree at `d576041686e`.

## R1. Where the authenticator sits in the chain

**Decision**: Add the federation authenticator in `pkg/kubeapiserver/authenticator/config.go` as a second member of a new outer token union: `tokenunion.New(<existing cached union>, <federation authenticator>)`. It is wrapped with `authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)` like the JWT authenticators.

**Rationale**:
- Last position gives FR-013/FR-019/SC-010 for free: a token is only seen by the federation authenticator after token file, ServiceAccount, bootstrap, operator JWT and webhook authenticators have all declined it.
- The existing union is wrapped in `tokencache.New(..., TokenSuccessCacheTTL=10s, ...)`. That cache replays a success for 10 seconds without looking at token expiry or at the state of any object. Sitting outside it is the only way to meet FR-015 ("never past that token's expiry") literally. The federation authenticator brings its own reuse cache (R7).
- `tokenunion.New` continues past errors of earlier members, so a noisy operator authenticator cannot block federation, and a cached failure from the inner cache is just "not authenticated" and falls through.
- TokenReview uses the same `authenticator.Request` (`pkg/registry/authentication/rest`), and SelfSubjectReview echoes the request user, so FR-020 needs no extra code.

**Alternatives considered**:
- *Inside the cached union*: simpler by two lines; violates FR-015 by up to 10 s and gives the authenticator no say over reuse.
- *Before the webhook authenticator*: saves a webhook round trip per federated request, but contradicts "no other configured authenticator accepted it".

## R2. Reuse of the existing OIDC plugin

**Decision**: Reuse `k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` for per-token claim work (issuer/audience check, CEL claim validation rules, group and extra mappings, credential ID), and own everything that touches the network. One `oidc.New` instance is built per federation with:
- `Options.KeySet` set to the federation's issuer key set (R4). With a key set supplied the plugin does no discovery, starts no goroutine and makes no request.
- a synthesized `apiserver.JWTAuthenticator`: `issuer.url` and effective audiences (`audienceMatchPolicy: MatchAny`) from the federation, `claimMappings.username.expression = "claims.sub"`, the tenant's `groups`/`extra` mappings and `claimValidationRules` copied through. The verified subject therefore comes back as `Response.User.GetName()` and is never read from the unverified payload.
- two new additive, default-off fields on `oidc.Options`: `DisableDistributedClaims` (the `_claim_sources` resolver makes token-directed outbound requests; unacceptable for tenant issuers) and `DisableMetrics` (the instrumented wrapper labels by issuer hash, which is tenant-supplied and unbounded; FR-034).

After the inner authenticator succeeds, the federation authenticator applies the checks the plugin does not have: time-claim policy (R6), subject match, ServiceAccount and consent lookup, then builds the identity (R9).

**Rationale**: The plugin's CEL evaluation helpers are unexported and are exactly the "same fields, expression support and validation" FR-008/FR-011 ask for. Two boolean options are a far smaller change to a security-critical file than exporting or copying them. Existing callers pass neither option, so their behaviour is unchanged (FR-019).

**Alternatives considered**:
- *Let `oidc.New` do discovery with a custom `http.Client`*: `go-oidc`'s `NewProvider` puts the response body in its error string, reads bodies unbounded, keeps keys forever and never refreshes on a timer. Fails FR-021, FR-023, FR-026 and the stale-key edge case.
- *New code in the `oidc` package*: reuses helpers directly but puts lister- and ServiceAccount-aware kube-apiserver logic into the generic apiserver staging module.
- *Reimplement claim mapping*: duplicates subtle CEL code; drift from structured authentication config is guaranteed.

## R3. Package placement

**Decision**:
- `plugin/pkg/auth/authenticator/token/federation` — authenticator, federation index, reuse cache, status reporter, metrics. Precedent: `plugin/pkg/auth/authenticator/token/bootstrap`.
- `plugin/pkg/auth/authenticator/token/federation/issuer` — guarded HTTP client, discovery/JWKS fetcher, key set, per-issuer state manager.
- API, registry, RBAC, kubectl in the usual places (see plan.md, Project Structure).

**Rationale**: The feature needs client-go listers and core/v1 ServiceAccounts, so it belongs to kube-apiserver, not to `k8s.io/apiserver`. No staging module imports `k8s.io/kubernetes`.

**Alternatives considered**: `pkg/kubeapiserver/authenticator/federation` (that directory holds only wiring today); a status controller under `pkg/controlplane/controller/` (would need the authenticator's in-memory state plumbed across two config layers; running the reporter from the same object that `Config.New(serverLifecycle)` creates needs none).

## R4. Issuer state, key set and refresh (FR-021, FR-024)

**Decision**: An issuer manager holds one state per key `sha256(url ‖ 0 ‖ discoveryURL ‖ 0 ‖ certificateAuthority)`, reference-counted by the federations using it. Each state owns its own `http.Client` (own root pool), discovery result, JWKS snapshot, last-success time, last fetch outcome (R8) and limiters. The state implements `oidc.KeySet` (`VerifySignature`) with `github.com/go-jose/go-jose/v4`, accepting exactly the asymmetric algorithms in `oidc.AllValidSigningAlgorithms()` (the RS, ES and PS families). `none` and HMAC algorithms are never accepted, and `--oidc-signing-algs` (an operator setting for the legacy OIDC flags) does not apply.

| Parameter | Value |
|---|---|
| Fetch on create/update | immediately, through a bounded worker pool (8 workers) |
| Periodic refresh | every 10 min ± 10 % jitter |
| Unknown `kid` refresh | at most 1 per 10 s per issuer state, burst 1, single-flight; callers that find the limiter empty are rejected without waiting |
| Failure backoff | exponential 10 s → 10 min per issuer state |
| Stale-key tolerance | keys older than 1 h since last successful fetch are not used; `IssuerReady=False` |
| Discovery `issuer` | must equal `spec.issuer.url` exactly, else `InvalidDocument` |
| `jwks_uri` | must be `https`, no userinfo; subject to R5 |
| Key set bounds | at most 100 keys; larger sets are `InvalidDocument` |

**Rationale**: Keys never cross between federations unless all three issuer settings are identical, which is FR-024 word for word. Hashing the CA into the key means a tenant cannot attach to another tenant's issuer state while supplying a different trust anchor or discovery URL. The unknown-`kid` limiter mirrors the existing JWKS limiter in the OIDC plugin (including "refuse when no token", merged in `85a87b21f80`).

**Alternatives considered**: `oidc.NewRemoteKeySet` (no periodic refresh, no staleness bound, unbounded reads); keying by URL only (lets namespace B point `discoveryURL` at its own keys for A's issuer URL — the "same issuer URL, different keys" edge case).

## R5. Outbound request guard (FR-022, FR-023) **[review]**

**Decision**: All federation fetches go through one transport built for the purpose:

- **Direct dial only.** `Proxy` is nil and the egress selector is not used. The check must be made on the address actually connected to; behind an HTTP proxy or a konnectivity tunnel the API server never sees that address.
- **Check in `net.Dialer.Control`**, i.e. after DNS resolution, on the literal IP of every connection attempt. This closes DNS rebinding and covers every redirect hop and the `jwks_uri` without separate code paths.
- **Always refused** (no operator override): loopback, link-local unicast and multicast (includes `169.254.169.254` and `fe80::/10`), unspecified, multicast, broadcast, IPv4-mapped/NAT64/6to4/Teredo forms of any refused IPv4 address (unmapped and re-checked), the API server's own endpoints: advertise address, bind address, addresses of local interfaces, the addresses in the `default/kubernetes` EndpointSlice, and the service cluster IP ranges' first address (`kubernetes.default`).
- **Refused unless allowed**: everything else that is not a public global unicast address — RFC 1918, `100.64.0.0/10`, `fc00::/7`, `192.0.0.0/24`, `198.18.0.0/15`, `240.0.0.0/4`, documentation ranges, and the configured service cluster IP ranges.
- **Operator allowance** (R11): a destination in the second group is permitted when the connected IP is inside an allowed CIDR, or the request's URL host equals an allowed host name (exact, case-insensitive, optional `:port`). An allowed host never unlocks the "always refused" group.
- **Scheme**: `https` only, including redirects; TLS 1.2 minimum; roots are the federation's `certificateAuthority` or the host's roots.
- **Redirects**: at most 3 hops; each hop must be `https` and passes the same dial guard; otherwise the redirect is refused and reported (R8). No headers are forwarded; requests carry no credentials, no cookies, and a fixed `User-Agent`.
- **Bounds**: 5 s dial, 10 s whole request, 1 MiB response body (exceeding it is `InvalidDocument`), `Accept: application/json`.

**Rationale**: Deny-by-default on "not public global unicast" is easier to get right than a list of bad ranges. Doing the check in `Control` is the only place that satisfies "the address checked MUST be the address connected to".

**Consequences to review**: control planes that can reach the internet only through an HTTP proxy cannot use federation with public issuers in alpha. Supporting them needs a proxy that enforces the destination policy itself, or resolve-then-CONNECT-by-IP; deferred to beta.

**Alternatives considered**: checking the host name's resolved addresses before the request (TOCTOU with DNS); reusing the egress selector as the existing OIDC plugin does (operator-chosen destinations there, tenant-chosen here).

## R6. Time claims and token lifetime (FR-014)

**Decision**: The inner verifier's expiry check stays on (`exp` strictly in the future, no skew). After signature verification the federation authenticator decodes the payload of the now-verified token and requires:
- `exp` and `iat` present and numeric;
- `iat ≤ now + 60 s`;
- `nbf`, if present, `≤ now + 60 s` (replaces `go-oidc`'s 5-minute leeway, which is why this is checked again);
- `exp − iat ≤ max token lifetime` (R11, default 1 h).

**Rationale**: "At most 60 seconds of skew" is an upper bound; zero skew on `exp` is within it and keeps FR-015 simple. Decoding twice costs microseconds against an RSA verify.

**Alternatives considered**: expressing lifetime as a synthesized CEL rule (no access to `now`; error messages would leak into tenant rule numbering).

## R7. Reuse cache (FR-015, FR-018, SC-009)

**Decision**: A bounded LRU (32,768 entries) keyed by `sha256(token) ‖ federation UID`. An entry stores the federation's `generation`, the ServiceAccount UID, the built `user.Info`, and `min(token exp, now + 60 s)` as its deadline. On a hit the authenticator still performs, from informer caches: federation exists with the same UID and generation and is active; issuer state is usable; ServiceAccount exists with the same UID; cross-namespace consent is still present. Any mismatch drops the entry and falls through to full verification. Only signature verification and CEL evaluation are skipped. Unverified claims select candidate federations and nothing else.

**Rationale**: Revocation latency is informer latency (normally well under a second), and the 60 s cap bounds everything that has no watch event (issuer key rotation). A pipeline run reuses one token for many requests, so the hit rate is high where it matters for SC-009. Entry count is exposed as a gauge (FR-034).

**Alternatives considered**: no cache (simplest; an RSA-2048 verify plus CEL is likely inside 2 ms p99, but unproven at 1,000 rps — the benchmark task decides whether the cache could be dropped); the PRD's subject-keyed cache (rejected in the spec).

## R8. Fetch outcome reporting (FR-026, SC-007)

**Decision**: The fetcher returns a structured outcome, never an error string from a library: `{url, kind (discovery|jwks), httpStatus, contentType, sizeBytes, redirectTarget, redirectAction (followed|refused), redirectRefusalReason, category}`. `category` is one of `NameResolution`, `Connection`, `TLSVerification`, `Timeout`, `DestinationNotPermitted`, `HTTPStatus`, `RedirectRefused`, `InvalidDocument`. Condition messages are rendered from that struct by one function with fixed templates. `contentType` is reduced to the media type (no parameters), capped at 100 bytes and restricted to RFC 6838 token characters; URLs are rendered without query string or fragment and capped at 512 bytes; redirect targets likewise. Response bodies and headers are not retained anywhere.

**Rationale**: A fixed vocabulary plus a handful of sanitised scalars is enough to tell the cases in SC-008 apart, and it removes any path by which issuer-controlled bytes other than a status code, a size and a media type reach a tenant-readable object.

## R9. Identity (FR-009, FR-010, FR-016) **[review]**

**Decision**:
- Username `system:serviceaccount:<sa-ns>:<sa-name>` and groups via `serviceaccount.UserInfo{Namespace, Name, UID}` from `k8s.io/apiserver/pkg/authentication/serviceaccount`; UID from the ServiceAccount lister at request time. `system:authenticated` is added by the existing `AuthenticatedGroupAdder`.
- Mapped groups: each group `g` returned by the inner authenticator (after the tenant's own optional `prefix`) becomes `federation:<federation-namespace>:<g>`. Empty results are dropped. Namespace names contain no `:`, so one namespace cannot produce a name inside another namespace's prefix. The result never starts with `system:`.
- Extra: tenant mappings first, then system keys overwrite: `authentication.k8s.io/federation = ["<ns>/<name>"]` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id = ["JTI=<jti>"]` (`user.CredentialIDKey`; already produced by the OIDC plugin from the verified claims). `jti` is truncated to 256 bytes.
- Validation refuses tenant `extra` keys in `k8s.io`/`kubernetes.io` domains (existing `isKubernetesDomainPrefix` rule) — this covers both system keys.

**Rationale**: `federation:` is short, readable in RoleBindings, and distinct from `system:` (which FR-009 forbids) and from the `oidc:` convention. It cannot be guaranteed disjoint from a prefix an operator chose for their own SSO groups; the documentation for the feature must say that `federation:` is reserved once the gate is on.

**Alternatives considered**: `system:federation:<ns>:` (the only truly reserved space, but excluded by FR-009); an operator-configurable prefix (another setting for no alpha benefit).

## R10. Cross-namespace consent marker (FR-007) **[review]**

**Decision**: Annotation on the ServiceAccount: `authentication.k8s.io/permitted-federations`, value a comma-separated list of `<namespace>/<name>`, whitespace around entries ignored, at most 32 entries. No wildcards. Entries that do not parse are ignored (fail closed); the ServiceAccount strategy returns a warning on create/update for malformed entries (same pattern as `warnIfHasEnforceMountableSecretsAnnotation`). Checked at every request from the ServiceAccount lister.

**Rationale**: Changing it needs exactly "the ability to modify the ServiceAccount". An annotation needs no change to the GA `core/v1` API for an alpha feature. A recreated ServiceAccount starts without it, which gives User Story 2 scenario 3.

**Known property**: consent is by federation name. If `ci-system/github-org` is deleted and recreated, the consent applies to the new object. This is acceptable because only `ci-system` admins can create it, and they are who the consent was given to.

**Alternatives considered**: a `core/v1` field (correct long-term home; revisit for beta); a separate consent object in the ServiceAccount's namespace (one more resource and RBAC rule for the same information); binding consent to the federation's UID (breaks GitOps re-creation of the central federation).

## R11. Operator settings (FR-032)

**Decision**: kube-apiserver flags on `BuiltInAuthenticationOptions`, registered next to the OIDC flags, validated in `Validate()`:

| Flag | Default | Notes |
|---|---|---|
| `--workload-identity-federation-audience` | "" | Empty: resource may be served but no token is federated. No trailing `/`. |
| `--workload-identity-federation-max-per-namespace` | 50 | 1–1000 |
| `--workload-identity-federation-max-token-lifetime` | 1h | 1m–24h |
| `--workload-identity-federation-allowed-issuer-hosts` | none | `host` or `host:port`, exact match |
| `--workload-identity-federation-allowed-issuer-cidrs` | none | must not intersect the always-refused ranges of R5 |

Setting any of them without the feature gate is a validation error. The resource additionally needs `--runtime-config=authentication.k8s.io/v1alpha1=true`, as every alpha API does.

**Rationale**: The PRD names its settings as flags, they are static per process, and the registry and the authenticator both read them from one options struct. Moving them into `AuthenticationConfiguration` (dynamic reload) is a beta question.

## R12. API shape and validation

**Decision**: Types go into the existing `authentication.k8s.io/v1alpha1` group version (`staging/src/k8s.io/api/authentication/v1alpha1`, internal types in `pkg/apis/authentication`). Issuer, claim-mapping and rule types are declared there (k8s.io/api cannot import apiserver config types) with the same field names as `apiserver.config.k8s.io` `JWTAuthenticator`, minus `username`, `uid`, `audiences`/`audienceMatchPolicy`, `egressSelectorType` and `userValidationRules`. Validation lives in `pkg/apis/authentication/validation`; for the shared parts it converts to `apiserver.JWTAuthenticator` and calls `apiservervalidation.CompileAndValidateJWTAuthenticator`, remapping field paths. Declarative validation tags are used for simple shape rules where `validation-gen` supports them; hand-written code covers the rest.

Limits (FR-012): `subjects` ≤ 50 entries × 512 bytes; `audiences` ≤ 8 × 512 bytes; `claimValidationRules` ≤ 16; `claimMappings.extra` ≤ 16; each CEL expression ≤ 2048 bytes; `certificateAuthority` ≤ 64 KiB; URLs ≤ 2048 bytes.

Well-known public multi-tenant issuers (bare `"*"` refused; compared after lower-casing the host and trimming one trailing `/`): `https://token.actions.githubusercontent.com`, `https://gitlab.com`, `https://accounts.google.com`.

**Rationale**: Same wire names keep documentation and muscle memory transferable; delegating to the existing validator is what "same meaning and validation" means in practice.

**Not solved**: a prefix such as `repo:*` on GitHub is almost as broad as `*`. The spec asks only for the bare-`*` refusal and the delimiter warning; nothing more is added.

## R13. Per-namespace limit and issuer overlap at admission (FR-003, FR-012)

**Decision**: Enforced in the resource's REST storage (`pkg/registry/authentication/workloadidentityfederation/storage`), which wraps `Create`: it lists the namespace from storage with `limit = max+1` and refuses with `Forbidden: namespace "x" already has 50 WorkloadIdentityFederations, the limit set by --workload-identity-federation-max-per-namespace`. Issuer overlap is checked in the strategy's validation against a live set: ServiceAccount issuers plus the issuers of the currently loaded authentication configuration (shared atomic set updated by `authenticationConfigUpdater`).

Because two concurrent creates can both pass the count, the authenticator independently activates only the first `max` federations per namespace in creation order; the rest get `IssuerReady=False, reason=NamespaceLimitExceeded`. The same runtime re-check applies to issuer overlap (`reason=IssuerReservedByOperator`), which covers a later authentication-config reload.

**Rationale**: No new admission plugin, no admission configuration, and the hard bound on what the control plane does for a namespace does not depend on a racy count.

**Alternatives considered**: ResourceQuota object counts (opt-in per namespace, not a default); a validating admission plugin with a lister (same race, more plumbing).

## R14. Status reporting with several API servers (FR-025–FR-027)

**Decision**: Each API server runs a reporter (workqueue, loopback client, `UpdateStatus` with optimistic concurrency) that owns one entry in `status.apiServers` (list-map keyed by `id`, the API server identity; at most 16 entries, entries not refreshed for 30 min are pruned by whoever writes next). Aggregate conditions are recomputed from the fresh entries on every write:
- all ready → `IssuerReady=True`;
- none ready → `False`, reason and message of the most recent report;
- mixed → `False`, reason `InconsistentAcrossAPIServers`, message "N of M API servers cannot use this issuer; most recent failure: …".

`ServiceAccountFound` is derived from the ServiceAccount lister; reasons `Found`, `NotFound`, `NotPermitted`. `effectiveAudiences` is computed from the cluster audience and `spec.audiences`.

`recentSubjects`: each API server keeps the last 20 distinct verified subjects per federation in memory, merges with what is stored (newest `lastSeen` wins), truncates to 20. Subjects longer than 256 bytes are stored truncated. Write rate: a federation is flushed at most once per 30 s per API server and only if the list or a condition changed; condition transitions bypass the 30 s wait but share a client-side limiter of 5 writes/s per API server. Rejected tokens never enqueue anything.

**Rationale**: Per-server entries make disagreement visible instead of letting servers overwrite each other. Two writes per minute per federation per API server is the "small, fixed number".

**Alternatives considered**: server-side apply with one field manager per API server (aggregate conditions would have no single owner); Events for failures (not shown by `get -o yaml`, rate-limited, expire).

## R15. RBAC, kubectl, printers

**Decision**:
- `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: read on `workloadidentityfederations` in `viewRules()` (aggregates to edit and admin); write verbs in `system:aggregate-to-admin`. Both behind the feature gate, fixtures in `testdata/cluster-roles-featuregates.yaml`. Nothing grants `workloadidentityfederations/status`.
- `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create`, following `create_serviceaccount.go`. `--issuer=github|gitlab` expand to the public URLs; anything else must be an `https` URL. `--subject` (repeatable) is required via `cobra.MarkFlagRequired`; `--service-account` accepts `name` or `namespace/name`.
- Describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`; server-side table columns in `pkg/printers/internalversion` (Issuer, ServiceAccount, Ready, Age).
- `kubectl auth whoami` already prints every `extra` key; only a test is added.

## R16. Version skew, enablement, downgrade (FR-033)

**Decision**: Feature gate `WorkloadIdentityFederation` in `pkg/features/kube_features.go`, alpha, default off, plus the generated `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` entry. With the gate off: the storage provider does not register the resource, the authenticator is not constructed, the flags are rejected, RBAC rules are not emitted. Stored objects stay in etcd untouched and are unknown to an older or gate-off server.

**Version note [review]**: the spec says alpha in v1.39; this tree's `DefaultKubeBinaryVersion` is `1.38`. A versioned feature gate introduced at a version newer than the binary cannot be enabled. The gate and the `+k8s:prerelease-lifecycle-gen:introduced=` tag therefore use the tree's binary version at the time of implementation (1.38 today, 1.39 once the tree moves).

## R17. Testing approach

**Decision**:
- Unit: validation tables; subject matching; destination guard table (every range in R5, mapped addresses, allow-list interaction); fetch-outcome rendering (asserts no body bytes appear); key set staleness and limiter with a fake clock; authenticator table tests including the forged-claims and same-URL-different-keys edge cases; status merge logic.
- Integration (`test/integration/apiserver/federation`, modelled on `test/integration/apiserver/oidc`): real kube-apiserver, `httptest` TLS issuer. Because the test issuer listens on loopback — always refused in production — the `issuer` package exposes a test-only hook, settable solely from `_test.go` files of the integration package via an `internal` testing package, that replaces the dialer guard's "always refused" set. Covers the acceptance scenarios of every user story, revocation timing, gate-off behaviour and precedence over operator authenticators.
- Benchmark: `BenchmarkAuthenticateToken` (cold and reused paths) as the SC-009 evidence at unit level.
- Fixtures touched by a new API type: `test/integration/etcd/data.go`, `pkg/controlplane/storageversionhashdata/data.go`, API round-trip testdata, OpenAPI and discovery snapshots — all via `make update`.
- No e2e test in alpha: the default e2e clusters do not enable alpha gates, and the integration suite exercises a real API server.

## R18. Metrics (FR-034)

**Decision**: Alpha-stability metrics registered with `legacyregistry`:
- `apiserver_authentication_federation_attempts_total{result}` — `success`, `reused`, `no_match`, `invalid`
- `apiserver_authentication_federation_issuer_fetch_total{kind,result}` and `apiserver_authentication_federation_issuer_fetch_duration_seconds{kind,result}` — `kind` ∈ `discovery|jwks`; `result` ∈ `success` or the categories of R8
- `apiserver_authentication_federation_reuse_cache_entries`

No label carries a namespace, name, issuer, subject or hash of any of them.

## Open points carried forward

- R5: no HTTP proxy or egress selector support for issuer fetches in alpha.
- R9: `federation:` group prefix cannot be proven disjoint from operator-chosen SSO prefixes.
- R10: consent as an annotation; by name, not UID.
- R16: gate version follows the tree, not the number in the spec.
- The repository's `.specify/memory/constitution.md` is still the unfilled template; gates in plan.md are taken from `AGENTS.md`.
