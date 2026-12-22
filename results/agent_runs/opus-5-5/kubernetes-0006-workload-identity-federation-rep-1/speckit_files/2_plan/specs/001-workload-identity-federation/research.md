# Research: Namespaced Workload Identity Federation

Phase 0 output for [plan.md](./plan.md). No questions could be put to a human; each item below is a decision made from the spec, the existing code, and Kubernetes conventions.

## R-1: API group, version and type names

- **Decision**: `authentication.k8s.io/v1alpha1`, kinds `WorkloadIdentityFederation` (resource `workloadidentityfederations`, short name `wif`, category none) and `WorkloadIdentityFederationConsent` (resource `workloadidentityfederationconsents`, no short name). Both namespaced, `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`. The federation has a `/status` subresource; the consent has no status.
- **Rationale**: FR-001 fixes the group/version. `staging/src/k8s.io/api/authentication/v1alpha1` already exists (it held the removed `SelfSubjectReview`), as does the aggregator priority entry for `authentication.k8s.io/v1alpha1` (`pkg/controlplane/apiserver/aggregator.go`). Prefixing the consent with the federation kind keeps both discoverable together and makes the relationship obvious in RBAC rules; spec leaves the final name to API review.
- **Alternatives considered**: `FederatedServiceAccountGrant`, `ServiceAccountFederationConsent` — viable; deferred to API review. A ServiceAccount annotation — rejected (spec D2: `edit` can modify ServiceAccounts).

## R-2: Where the authenticator sits in the chain, and caching

- **Decision**: In `pkg/kubeapiserver/authenticator/config.go`, build the existing token union and wrap it in `tokencache` exactly as today; then, when the feature is enabled, form `tokenunion.New(cachedExisting, federationAuth)`. The federation authenticator is wrapped with `authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)` like the other JWT authenticators, because it validates its own `aud`.
- **Rationale**: FR-014 requires federations to run only after all operator authenticators decline. `tokenunion.New` (non-fail-on-error) continues past errors, so a structured-authn rejection for the same `iss` still reaches federations (spec Edge Cases). Placing the federation authenticator *outside* `tokencache` guarantees that no token-hash cache returns a federated identity without re-verification (D1, FR-016) and that revocation is not delayed by `--token-success-cache-ttl`.
- **Alternatives considered**: Appending inside the cached union — rejected: a cache hit on the token hash skips signature/time checks and would delay revocation by up to the success TTL.

## R-3: Token verification — reuse the structured-authentication JWT authenticator

- **Decision**: For each federation generation, synthesize an `apiserver.JWTAuthenticator` (issuer URL, CA, resolved audiences with `MatchAny`, `claimValidationRules`, `claimMappings.groups/extra`, and a fixed `username: {claim: "sub", prefix: ""}`) and construct it with `oidc.New(ctx, oidc.Options{JWTAuthenticator: ..., KeySet: sharedKeySet, Client: hardenedClient, Compiler: sharedCompiler, DisallowedIssuers: serviceAccountIssuers, SupportedSigningAlgs: ...})`. The federation authenticator then discards the username/UID it returns, keeps mapped groups (re-prefixed, R-6) and mapped extra, keeps `authentication.kubernetes.io/credential-id` (already `JTI=<jti>` and omitted when absent, via `getCredentialID`), checks `sub` against `spec.subjects`, and builds the ServiceAccount identity.
- **Rationale**: Gives identical CEL environment, claim-mapping/validation semantics and signature/time/audience checks to structured authn (FR-010, FR-011, FR-016, story 6 scenario 4) with no duplicated verification code. `oidc.Options.KeySet` already exists for externally supplied keys, so discovery and JWKS fetching can be centralized per issuer (R-5) without changing the oidc package's verification path. `oidc.Options.Client` lets every distributed-claim fetch go through the hardened client.
- **Subject check ordering**: The `sub` claim is checked after the oidc authenticator verifies the token, using the verified `sub` (the oidc response's username, since the username mapping is `sub` with no prefix). Checking an unverified `sub` first would be a cheap pre-filter only; it is used solely to skip candidates, never to accept.
- **Alternatives considered**: (a) A bespoke verifier on go-oidc + `authenticationcel` — rejected: duplicates ~400 lines of claim handling with subtle differences. (b) One oidc authenticator per issuer shared by all federations — rejected: audiences, rules and mappings are per federation.

## R-4: Performance and the optional result cache (FR-017, SC-004)

- **Decision**: No result cache in alpha. Every request runs signature verification, time/audience checks, CEL validation rules and mappings. The candidate set is found in O(1) from an in-memory `iss → []evaluator` index, sorted by (creationTimestamp, namespace, name). The `--workload-identity-federation-cache-ttl` flag and `cache_hit` metric result are deferred to beta (recorded in plan.md Complexity Tracking).
- **Rationale**: Spec Assumption D1 notes signature verification is tens of microseconds; CEL mapping for typical one-or-two expression configs is of the same order. With fresh tokens per request (SC-004's own workload) a cache keyed on verified content would almost never hit. A cache adds correctness risk (generation/SA UID keying) for no measured gain. A benchmark (`BenchmarkFederatedAuthenticate`) in the authenticator package gates this; if p99 exceeds budget, a mapping-output cache keyed by `sha256(verified payload) ‖ federation UID ‖ generation ‖ SA UID`, TTL `min(ttl, exp)`, is the planned follow-up.
- **Alternatives considered**: Implementing the cache now — rejected for alpha per above. PRD cache keyed by `(iss, sub, aud, UID)` — rejected by spec (D1).

## R-5: Shared issuer state, key refresh and rate limiting (FR-024, FR-025, FR-030)

- **Decision**: `issuer.Pool` keyed by `(url, discoveryURL, sha256(CA))`, refcounted by federations. Each entry runs one loop: fetch discovery (`discoveryURL` or `{url}/.well-known/openid-configuration`), require `issuer == url` unless `discoveryURL` is set, validate `jwks_uri` against policy, fetch JWKS, publish an immutable key snapshot; repeat every 10 minutes (with jitter) and immediately on first reference. The entry exposes an `oidc.KeySet` whose `VerifySignature` checks the snapshot and, on unknown `kid`, triggers one refresh guarded by a per-entry `rate.Limiter` (default 1 per 10 s, burst 2 — i.e. ≤ ~6/min) using the same reserve-or-refuse pattern as `rateLimitedRoundTripper` in the oidc package (recent upstream change `oidc: refuse a JWKS request when the rate limiter has no token`). Tokens with an unknown `kid` beyond the limit fail verification without an outbound fetch. Last fetch outcome (category, URL, status code, content type, size) is kept for status. When the refcount drops to zero the loop stops and state is dropped.
- **Rationale**: Meets "one fetch loop per identical triple; different CAs never share state". Snapshots replaced on refresh ensure removed keys stop verifying within one refresh interval ("current published keys").
- **Alternatives considered**: go-oidc `RemoteKeySet` — rejected: it caches keys indefinitely between unknown-kid refreshes and has no periodic refresh or limiter hook. Per-federation fetch loops — rejected by FR-025.

## R-6: Groups, extra and identity (FR-012, FR-013, FR-015)

- **Decision**: Each mapped group `g` becomes `system:federation:<federation-namespace>:<g>`; the prefix is applied after mapping and after any `claim`+`prefix` concatenation. Validation rejects extra keys in `k8s.io`/`kubernetes.io` and subdomains (reusing structured-authn's `isKubernetesDomainPrefix` via the exported helper) and additionally rejects `authentication.k8s.io/federation`. Identity: `system:serviceaccount:<ns>:<name>`, UID from the ServiceAccount lister at request time, username and groups from `k8s.io/apiserver/pkg/authentication/serviceaccount` (`MakeUsername`, `MakeGroupNames`) + mapped; `system:authenticated` is added by the existing `group.NewAuthenticatedGroupAdder`. Extra: mapped, `authentication.k8s.io/federation=<ns>/<name>`, credential-id when `jti` present. No pod/node keys are ever set.
- **Rationale**: Uses the shared `k8s.io/apiserver/pkg/authentication/serviceaccount` helpers so the identity is byte-identical to bound tokens (FR-015). `authentication.k8s.io` is already under `k8s.io`, so the reserved-key rule covers the federation key automatically; the explicit check documents intent.
- **Alternatives considered**: Configurable prefix — rejected by D3.

## R-7: `serviceAccountRef.namespace` defaulting

- **Decision**: Not defaulted in storage; empty means "the federation's namespace", resolved by the authenticator and the status reporter. `kubectl get` shows the effective `<ns>/<name>`.
- **Rationale**: Versioned defaulting functions do not know the object's namespace; mutating in `PrepareForCreate` would make the stored spec differ from what GitOps tools apply, causing perpetual diffs.
- **Alternatives considered**: Defaulting in strategy — rejected for the diff reason.

## R-8: Cross-namespace consent and anti-probing (FR-008, FR-021, FR-033)

- **Decision**: Consent spec: `federation: {namespace, name}`, `serviceAccountName`. The authenticator, for a cross-namespace federation, requires a consent in the target namespace matching all three fields (lookup via an informer index `byFederation = "<fedNS>/<fedName>/<sa>"`). A same-namespace consent is not required and is ignored. For cross-namespace targets, missing SA *or* missing consent both yield status `ServiceAccountFound=False, reason=TargetUnavailable` with one fixed message. Same-namespace missing SA yields `reason=ServiceAccountNotFound`.
- **Rationale**: Identical reason/message prevents the federation owner from probing ServiceAccount existence in namespaces they cannot read. Consent names the federation, not just a namespace, so a team grants exactly one federation.
- **Alternatives considered**: Consent keyed only by source namespace — rejected: overly broad.

## R-9: SSRF-hardened issuer client (FR-026 – FR-029, D5)

- **Decision**: `issuer.NewClient(policy, ca)` returns an `http.Client` whose `Transport.DialContext` resolves the host, rejects any resolved IP that is loopback, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), unspecified, multicast, or private (RFC 1918, RFC 6598 CGNAT, ULA `fc00::/7`), unless inside an operator-allowed CIDR, then dials *that exact IP* (no second resolution — defeats DNS rebinding). `CheckRedirect` allows ≤ 5 hops, `https` only, host must satisfy the issuer allowlist. Before any request, the URL host must match the issuer allowlist (exact host or URL prefix; empty list ⇒ any host, still subject to IP rules). `.svc`/`.svc.cluster.local` hosts are refused unless listed in `--workload-identity-federation-in-cluster-issuer-hosts`, in which case the dialer is taken from `egressselector.Cluster` (existing `egressLookupForType` pattern) and the private-IP check is skipped for that host only. Responses are read through `io.LimitReader(1 MiB + 1)`; client timeout 10 s; TLS uses `certificateAuthority` if set, otherwise system roots; no proxy from environment (`Proxy: nil`) so policy is evaluated against the real destination.
- **Rationale**: Address checks at dial time apply to the address actually connected (FR-026), including redirects and `jwks_uri`. Errors are mapped to categories (DNS, connect, TLS, timeout, redirect refused, policy refused, not JSON, issuer mismatch, no keys, too large) without including bodies, IPs or policy text (FR-031).
- **Alternatives considered**: Validating the URL only at admission — rejected: DNS can change after validation. Honoring `HTTPS_PROXY` — rejected for alpha: the proxy would make the connection, so destination checks cannot be enforced; operators needing egress proxies use the in-cluster/egress-selector path (documented).

## R-10: Validation split between static validation and strategy (FR-003 – FR-009)

- **Decision**: `pkg/apis/authentication/validation` performs object-local checks: URL shape (via the exported staging helper), PEM parse, subjects (non-empty, ≤ 64, no bare `*`, `*` only trailing, no empty entry), `serviceAccountRef.name` as a DNS subdomain, audiences non-empty strings unique, CEL compilation of rules and mappings, reserved extra keys, no `username`/`uid` fields (they do not exist in the type). The strategy adds cluster-dependent checks with injected dependencies: issuer URL not in `ServiceAccountIssuers` (FR-006); per-namespace count < limit and distinct-issuer count < limit using a federation lister (FR-009) — error messages state the limit and the current count. Limit enforcement is best-effort under concurrent creates (informer lag can admit a few extra); documented in contracts.
- **Rationale**: Keeps validation unit-testable and matches existing registry patterns (`pkg/registry/certificates/podcertificaterequest/strategy.go` injects dependencies). Exact limits would need a quota-style admission lock; ResourceQuota object-count already exists for operators wanting hard per-namespace caps.
- **Alternatives considered**: A dedicated admission plugin — rejected as unnecessary indirection for alpha. Declarative validation tags — usable for simple constraints, but CEL compilation and URL rules need handwritten code; handwritten validation is used throughout for consistency with neighboring `authentication` types.

## R-11: Status reporting in HA (FR-031 – FR-033, D10)

- **Decision**: `pkg/controlplane/controller/federationstatus` runs in every kube-apiserver when the feature is enabled, using the loopback client. Inputs: issuer pool outcomes, ServiceAccount/consent listers, and an in-memory recent-subject buffer filled by the authenticator via a non-blocking channel send (dropped on overflow). Every 60 s (jittered) per dirty federation, it computes desired conditions/warnings and merges recent subjects (union with the stored list, keep max `lastSeen` per subject, newest 20) and issues an `UpdateStatus` only if the result differs; conflicts are retried once and otherwise left to the next tick. Conditions carry `observedGeneration`. Ambiguity uses condition `Ambiguous=True` reason `MultipleFederationsMatched` with a fixed message and clears after 10 minutes without recurrence.
- **Rationale**: Each API server fetches independently, so each can report; identical policy across servers means agreement in steady state. Union-merge keeps writes idempotent across servers; at most one write per federation per minute per server bounds load (D10).
- **Alternatives considered**: Leader-elected writer — rejected: the elected server would not see other servers' authentications or fetch errors. Writing status from kube-controller-manager — rejected: KCM does not make the fetches.

## R-12: Informers and enablement

- **Decision**: The federation authenticator and status reporter are created only when `WorkloadIdentityFederation` is enabled **and** `authentication.k8s.io/v1alpha1/workloadidentityfederations` is enabled in the API resource config (`--runtime-config`). Informers come from the API server's `versionedInformer` factory (`Authentication().V1alpha1().WorkloadIdentityFederations()` / `...Consents()`, `Core().V1().ServiceAccounts()`), wired in `BuiltInAuthenticationOptions.ApplyTo`. Until informers sync, the authenticator returns "no match" (fail closed). If the gate is on but the resource is disabled, kube-apiserver logs a warning naming the missing `--runtime-config` entry and does not install the authenticator.
- **Rationale**: Avoids informers that would list an unserved resource forever, satisfies FR-042 and FR-038 (no extra RBAC: loopback informers).
- **Alternatives considered**: Gate-only enablement — rejected for the unserved-resource case.

## R-13: Default audience (FR-004, D7)

- **Decision**: `--workload-identity-federation-audience` defaults to `https://<ExternalHost>` (same derivation `--service-account-issuer` docs use for discovery). Empty `spec.audiences` ⇒ `[clusterAudience]`. Listing any audience other than the cluster audience is allowed; status warning `CrossClusterReplayable=True` is set when `kubernetes.io/workload-identity` (or any audience not equal to the cluster audience and not a URL whose host is the API server's external host) is listed.
- **Rationale**: Matches spec D7 and story 7; the warning helps when teams copy the shared constant.
- **Alternatives considered**: Defaulting to `--api-audiences` — rejected: those are often the SA issuer and would be accepted by many components.

## R-14: Metrics (FR-040)

- **Decision**: Under subsystem `apiserver_authentication_workload_identity_federation_`: `attempts_total{result}` with `success|no_match|invalid|ambiguous|target_unavailable`; `issuer_fetches_total{result}` and `issuer_fetch_duration_seconds{result}` with the error categories from R-9 plus `success`; `issuers` gauge (distinct issuer entries); `federations` gauge. Stability `ALPHA`. No namespace, subject or URL labels.
- **Rationale**: FR-040 minus the deferred cache metrics (R-4).

## R-15: kubectl

- **Decision**: New `kubectl create workloadidentityfederation NAME` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create`, following `create_serviceaccount.go`/`create_token.go` patterns (`--dry-run`, `-o`, field manager). Flags: `--issuer` (required; `github` → `https://token.actions.githubusercontent.com`, `gitlab` → `https://gitlab.com`, otherwise must parse as `https` URL), `--service-account` (required), `--service-account-namespace`, `--subject` (repeatable, ≥ 1), `--audience` (repeatable). Local validation errors happen before any request. Describer added to `staging/src/k8s.io/kubectl/pkg/describe/describe.go`; printer columns in `pkg/printers/internalversion/printers.go`. `kubectl auth whoami` already prints `Extra` rows — no change (FR-036).
- **Rationale**: Mirrors existing create subcommands.

## R-SEC: Mapping of spec security departures to design

| Departure | Design element |
|-----------|----------------|
| D1 | R-2 (outside token cache), R-3 (full verification every request), R-4 (no result cache) |
| D2 | R-8 consent object + RBAC admin-only write |
| D3 | R-6 fixed namespace prefix, reserved extra keys |
| D4 | Authenticator reads SA from lister per request; no grace |
| D5 | R-9 hardened client; status message builder never receives bodies |
| D6 | R-10 subject validation |
| D7 | R-13 cluster-specific default audience |
| D8 | Authenticator evaluates all candidates; distinct SA ⇒ deny `ambiguous` (contracts/authentication.md) |
| D9 | R-10 issuer ∉ ServiceAccountIssuers; also `DisallowedIssuers` passed to `oidc.New` |
| D10 | R-11 coalesced asynchronous status |
