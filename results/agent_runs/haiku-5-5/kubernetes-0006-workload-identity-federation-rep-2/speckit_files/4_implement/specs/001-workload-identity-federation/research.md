# Phase 0 Research: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-24

Every `NEEDS CLARIFICATION` in the plan was resolved here. The spec has no open clarification markers; the design choices below turn its requirements into code paths in this tree. Items marked **Open** need a reviewer decision and are repeated in `plan.md`.

## Repository facts the design depends on

| Fact | Where |
|------|-------|
| Authenticator union is built here; the JWT (`AuthenticationConfiguration`) and webhook authenticators are appended to `tokenAuthenticators`, then wrapped by `tokencache.New` | `pkg/kubeapiserver/authenticator/config.go` (~L160-215) |
| Successful token results are cached per token (HMAC key), default 10 s success TTL | `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go`; `pkg/kubeapiserver/options/authentication.go:164` |
| OIDC authenticator: go-oidc verifier, claim mapping via CEL, `rateLimitedRoundTripper` (JWKS limiter, `rate.NewLimiter(0.1, 3)`), 85a87b21f80 fixed refusal of delayed reservations | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` (L288-490, L636-655) |
| Bound SA identity helpers: `MakeUsername`, `MakeGroupNames`, `UserInfo`; audit annotation keys under `authentication.kubernetes.io/` | `staging/src/k8s.io/apiserver/pkg/authentication/serviceaccount/util.go` |
| SA JWT authenticator rejects tokens whose issuer is not in its own issuer list | `pkg/serviceaccount/jwt.go:292-298, 460-461` |
| SA token getter and listers come from the kube-apiserver's versioned informer | `pkg/kubeapiserver/options/authentication.go:709-711` |
| `AuthenticationConfiguration` validation with CEL compile and disallowed (SA) issuers | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:49-129` |
| Alpha feature-gate versioning, e.g. `{Version: "1.27", Default: false, PreRelease: Alpha}` | `pkg/features/kube_features.go` (ClusterTrustBundle L1438) |
| Alpha resource storage gated by feature gate inside the REST provider | `pkg/registry/certificates/rest/storage_certificates.go:83-95` |
| `authentication.k8s.io/v1alpha1` is already in the aggregator priority table; v1 and v1beta1 storage exist in `storage_authentication.go` | `pkg/controlplane/apiserver/aggregator.go:325`; `pkg/registry/authentication/rest/storage_authentication.go` |
| Built-in roles: `admin`, `edit`, `view` via `system:aggregate-to-*` labels; RBAC bootstrap testdata incl. feature-gated roles | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (L113-436); `testdata/cluster-roles-featuregates.yaml` |
| TokenReview uses the same authenticator passed to the storage | `pkg/registry/authentication/tokenreview/storage.go` |
| `kubectl auth whoami` already prints user extras | `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami.go:251` |
| Leader election for control-plane components exists | `k8s.io/client-go/tools/leaderelection`; `pkg/controlplane/controller/leaderelection/` |
| Repository's Go version | `go.mod` (go 1.27.0) |

## R-01 Federation authenticator placement and ordering

- **Decision**: Add the federation authenticator to `tokenAuthenticators` in `pkg/kubeapiserver/authenticator/config.go` *after* the webhook authenticator, so it is the last member of the token union. It is added only when the feature gate is on. For a token whose unverified `iss` matches no federation, it returns `(nil, false, nil)`, so it adds no errors. The existing `tokencache` wrapper covers it.
- **Rationale**: FR-012 and FR-014 require operator-configured authenticators to run first and keep precedence. A union in this position satisfies that without touching the existing chain. The 10 s union cache bounds revocation latency well inside the 60 s target (FR-033), and it is keyed by token, so FR-016 still holds: a cached result only ever belongs to the same token.
- **Alternatives considered**:
  - Put the federation authenticator before JWT: violates FR-014.
  - Wrap it outside the union with its own cache: bypasses the existing token cache and duplicates the bearer and websocket plumbing. Rejected.

## R-02 Code placement and reuse of claim semantics

- **Decision**:
  - New package `pkg/kubeapiserver/authenticator/federation/` holds the authenticator, issuer registry, key snapshot, discovery fetcher, status writer and metrics.
  - API types go in the normal `authentication.k8s.io/v1alpha1` locations (see `plan.md` Structure).
  - The claim-mapping and claim-validation evaluation (groups, extra, CEL expressions, validation rules, `getCredentialID`, the `rateLimitedRoundTripper`) is extracted from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` into exported helpers in that same staging package. The behaviour does not change.
- **Rationale**: The federation code depends on `k8s.io/kubernetes` API types and informers, which staging may not import (AGENTS.md). Reusing the extracted evaluator keeps one CEL implementation, so federation claim semantics match the authentication configuration as FR-007 and FR-008 require. The existing `oidc_test.go` covers the refactor.
- **Alternatives considered**:
  - Reuse `oidc.New` wholesale: rejected. It requires a username claim, while a federation's identity is always the ServiceAccount. Its discovery goes through go-oidc, which drops HTTP status and body detail that FR-028 needs. It also has no last-good key retention (FR-026) and no per-issuer sharing (FR-025).
  - Copy the CEL logic into the federation package: rejected. Two implementations would drift.

## R-03 Token verification

- **Decision**: Signature checks use go-oidc's `oidc.KeySet` interface, implemented by a custom key set that serves the last successfully fetched JWKS snapshot (FR-026). Issuer, audience, subject, time claims and claim validation rules are checked by our code. The allowed signing algorithms are the same list the operator's OIDC authenticator uses (`oidcSigningAlgs` in `config.go`).
- **Rationale**: go-oidc's `Verifier` applies no clock skew, and go-oidc's `RemoteKeySet` refetches on unknown `kid` without any limit, which violates D10. A custom `KeySet` fixes both and still uses the same signature primitives.
- **Alternatives considered**: go-oidc `Verifier` plus `RemoteKeySet` end to end. Rejected for the two reasons above.

## R-04 Issuer discovery and key fetch

- **Decision**:
  - Fetch the discovery document (or the discovery URL when set), read `jwks_uri`, then fetch the JWKS. Keep the HTTP status and the first 1 KiB of the body, plus dial, DNS or TLS error text, for `IssuerReady` (FR-028).
  - Use the federation's CA bundle when set, otherwise the system roots (FR-023).
  - Route through the existing egress selector lookup, using the same `egressLookupForType` path as the OIDC authenticator, so in-cluster and internal issuers are reachable as they are for `AuthenticationConfiguration` (FR-024).
  - Follow redirects with the standard client limit (FR-022).
  - Scheduled refresh runs every 10 minutes on a client with no limiter. Refresh triggered by an unknown `kid` goes through `rateLimitedRoundTripper` with a new per-issuer limiter, `rate.Every(time.Minute)` with burst 1 (D10). That reuses the fixed limiter wrapper from 85a87b21f80 but not its numeric limit, which is for the operator's issuers.
- **Rationale**: go-oidc `NewProvider` hides the response detail that status messages need. Reusing the rate-limit wrapper keeps the recent fix in play.
- **Alternatives considered**: go-oidc `NewProvider`: rejected for status detail.

## R-05 Shared issuer state

- **Decision**: An issuer registry keyed by (issuer URL, discovery URL, SHA-256 of the CA PEM, egress selector type). Each key owns one key snapshot and one refresh loop, refcounted by the federations that use it. The loop stops when the last federation is removed. Lifetime is bound to the server lifecycle context, like the operator's OIDC authenticator.
- **Rationale**: FR-025.
- **Alternatives considered**: a loop per federation: rejected, since it multiplies issuer traffic.

## R-06 Cross-namespace opt-in (D6 form)

- **Decision**: The opt-in is an annotation on the referenced ServiceAccount, `authentication.kubernetes.io/federation-namespaces`. Its value is a comma-separated list of DNS-label namespace names; `*` is not allowed. The annotation is checked two ways:
  - At federation create and update, by a live GET of the ServiceAccount (authoritative, and such writes are rare).
  - During authentication, from the ServiceAccount informer. This covers opt-in removal within 60 s (FR-033).
- **Rationale**: This adds no field to the core/v1 API, which would need a full API review. The `authentication.kubernetes.io/` prefix matches existing SA annotation keys (`util.go:39-70`). Only principals with `update` on the ServiceAccount can change it, and those are the consenting team, which is the point of D6.
- **Alternatives considered**:
  - A new ServiceAccount spec field: rejected, as above.
  - Consent via RoleBinding: rejected, since RBAC cannot express "this namespace may reference me" cleanly.
- **Open (O-1)**: Multi-tenancy liaison must approve the annotation form (D6).

## R-07 Revocation and the missing-ServiceAccount grace window

- **Decision**:
  - Federations are watched with a new shared informer, alongside the existing SA listers from `versionedInformer` (`options/authentication.go:709`). Deletion and opt-in removal are watch-driven and take effect in well under 60 s.
  - The 24 h grace window (FR-035) uses an in-memory tombstone per `namespace/name` holding the last-seen UID and the time it was last observed. It is set on SA deletion or when the SA is observed missing. After 24 h it expires and the federation rejects tokens.
  - On restart the tombstones are lost, so tokens for a missing SA are rejected until the SA is recreated. This fails closed.
- **Rationale**: Watches meet the SC-003 target without polling. Persisting tombstones would add etcd writes for a rare case.
- **Alternatives considered**: persist tombstones in etcd: rejected for alpha.
- **Open (O-3)**: Reviewer confirms that losing the grace window on restart is acceptable.

## R-08 Identity cache (FR-036, D5) and SC-004

- **Decision**: No derived-identity cache in alpha. Each request verifies signature and time, then runs claim mapping. The only cache is the existing union token cache (per-token, 10 s).
- **Rationale**: FR-036 says "MAY". A cache keyed by (issuer, subject, audience, federation) cannot authenticate a token by itself, because the key is not bound to the signature or expiry, which is the D5 concern. It could only skip mapping work, and mapping is cheap compared with signature checks. Whether SC-004 (+2 ms p99 at 1,000 rps) is met is measured with a benchmark and load test. If it is missed, the fix goes at verification: cache parsed keys and compiled CEL programs. Verification is not skipped.
- **Consequence**: FR-036's 15-minute cache setting and FR-040's cache-entries metric are not implemented in alpha. This is recorded as a deviation.
- **Open (O-4)**: Reviewer accepts the deviation. Measured: `BenchmarkFederatedAuthenticate` (one federated token through signature check, claim checks, ServiceAccount lookup and identity mapping, keys already loaded) runs at about 84 µs and 213 allocations per op on a 192-core x86 host. That is well inside the 2 ms p99 budget of SC-004, so the cache is not needed for the alpha target. The benchmark is a single-core, single-token number; it does not include network or TLS costs, which are paid only when keys are fetched.

## R-09 Status ownership and recent subjects

- **Decision**:
  - Every kube-apiserver fetches and verifies locally, since it needs the keys to authenticate.
  - `IssuerReady` and `ServiceAccountFound` are written only by the instance holding a lease. The lease is `kube-system/workload-identity-federation-status`, using `k8s.io/client-go/tools/leaderelection`.
  - `recentSubjects` may be written by any instance that authenticates a subject, at most one update per subject per minute (D11). Writes use a status patch. The writer keeps the 20 most recent entries.
  - Status is written asynchronously after create or update, so the create call does not block on the fetch.
- **Rationale**: One writer for conditions avoids conflicting status from different servers. Subject writes are throttled, so per-request writes cannot happen (FR-029).
- **Alternatives considered**: every instance writes conditions: rejected, since they can disagree and conflict. Leader-only for subjects too: rejected, since the leader does not see every request.
- **Open (O-6)**: Reviewer confirms the leader-only conditions model.

## R-10 API shape and validation

- **Decision**:
  - Type fields follow the spec's user-facing names: `spec.issuer.{url, discoveryURL, certificateAuthority}`, `spec.audiences`, `spec.subjects`, `spec.serviceAccountRef.{name, namespace}`, `spec.claimMappings.{groups, extra}`, `spec.claimValidationRules`, plus `status.conditions` and `status.recentSubjects`.
  - `claimMappings` has no username or UID fields, so the only ways to change identity are groups and extra (FR-007).
  - Validation lives in `pkg/apis/authentication/validation`. It reuses the per-field validators extracted from the staging `validation.go` (issuer, CEL compile, claim rules). Also checked: `https` issuer URL, a `*` only as a trailing subject suffix, DNS-label names, an issuer that is not one of the cluster's SA issuers (FR-019), and the per-namespace limit (FR-010).
- **Open (O-2)**: The FR-007 and US5 AC2 wording says creation is *rejected* when username or UID is mapped. With no such field, an unknown field is dropped under the default `fieldValidation=Warn`, so no username or UID mapping can take effect, but the create succeeds with a warning. Reviewer decides whether a hard reject is required; the plan does not add one.

## R-11 Per-namespace limit (FR-010)

- **Decision**: Enforced in the registry's Create by a LIST of the namespace's federations from storage, with the limit read from a new kube-apiserver flag defaulting to 50.
- **Consequence**: Concurrent creates can overshoot by a few. This is accepted and recorded.
- **Open (O-5)**: Reviewer confirms the soft-limit semantics.

## R-12 Feature gate, serving, downgrade

- **Decision**:
  - Add `WorkloadIdentityFederation` to `pkg/features/kube_features.go` with `{Version: 1.38, Default: false, PreRelease: Alpha}`. The spec says 1.39; see Implementation deviations (D-1).
  - Register the v1alpha1 resource in `storage_authentication.go` only when the gate is on, following the `storage_certificates.go:83` pattern.
  - Construct the federation authenticator only when the gate is on.
- **Rationale**: SC-008 and FR-037 require that with the gate off nothing changes, and that a downgrade rejects federated tokens without touching ordinary ones.

## R-13 RBAC

- **Decision**: Add `get`, `list`, `watch` for `workloadidentityfederations` in `viewRules()` and `editRules()`. Add `create`, `update`, `patch`, `delete` in the `system:aggregate-to-admin` rule set, so `admin` gets them by aggregation. Update RBAC testdata via `make update`. Creating a federation does not grant rights over SAs or RoleBindings (FR-039).
- **Rationale**: Matches FR-038 exactly. Keeping write verbs on the admin aggregate avoids granting writes to `edit` beyond what the spec states.

## R-14 kubectl

- **Decision**: Add `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`, following the existing `create_serviceaccount.go` pattern, with flags for issuer (a URL, or the `github` or `gitlab` shortcut expanding to the public issuer URL), `--subject` (repeatable, full `sub` string), `--audience`, and `--service-account`. Printer and describe output show spec, conditions and recent subjects (`pkg/printers/internalversion`). `kubectl auth whoami` needs no change, as it already prints extras.
- **Alternatives considered**: repo and branch helpers (D2): deferred to beta.

## R-15 Observability

- **Decision**: Metrics in `pkg/kubeapiserver/authenticator/federation/metrics.go` using component-base metrics registered with the legacy registry, following `pkg/serviceaccount/metrics.go`. Exposed: outcome counter (`success`, `no_match`, `invalid`), issuer fetch outcome counter, fetch duration histogram.
- **Consequence**: The `cache_hit` outcome and the cache-entries gauge (FR-040) are not emitted in alpha, because there is no identity cache (R-08).
- **Audit**: The `authentication.k8s.io/federation` and credential-id extras are part of the identity, so the existing audit path records them with no extra code (FR-041).

## R-16 Testing approach

- **Decision**:
  - Unit tests for: signature and time checks with 60 s skew, subject matching, `aud` checks, last-good keys after a failed refresh, `kid`-triggered refresh rate, status message truncation at 1 KiB, opt-in checks, and the issuer-registry refcount.
  - A benchmark for SC-004.
  - Validation and registry tests.
  - RBAC policy tests.
  - kubectl create tests.
  - Integration tests in `test/integration/auth/` using an `httptest` issuer, covering the user stories, revocation timing, TokenReview parity and the gate-off behaviour.
- **Rationale**: AGENTS.md asks for relevant tests, not coverage padding, so each test maps to a spec requirement.

## Open items summary

| ID | Topic | Owner |
|----|-------|-------|
| O-1 | Opt-in annotation form (D6) | Multi-tenancy liaison |
| O-2 | Unknown username/UID field: warn-and-drop versus hard reject | Reviewer |
| O-3 | Grace tombstones are lost on restart (fail closed) | Reviewer |
| O-4 | No identity cache; FR-036 and FR-040 cache items deferred. SC-004 measured at about 84 µs per federated token (see R-08) | SIG Auth |
| O-5 | Soft per-namespace limit under concurrent creates | Reviewer |
| O-6 | Leader-only condition writes | Reviewer |

## Implementation deviations

Decisions taken while implementing tasks.md without a reviewer available. Each one is a reviewable choice.

- **D-1 Feature gate version is 1.38, not 1.39.** This tree emulates 1.38. A gate registered at 1.39 is PreAlpha at that emulated version and cannot be enabled, so the feature would be unreachable here. Every other alpha gate added in this tree uses the current version. Change this back to 1.39 when the tree's development version moves to 1.39.
- **D-2 Federated responses report audiences.** The apiserver wraps ordinary token authenticators in an audience-agnostic wrapper, which intersects the requested audiences with the API server audiences. A federated token is for `kubernetes.io/workload-identity` and would fail that intersection, so the federation authenticator is not wrapped. It checks the token's `aud` against the federation's audiences itself and then reports the requested audiences (or the matched one when none were requested). This is what lets TokenReview with an explicit audience and ordinary requests both succeed.
- **D-3 Status writes use a live read.** `recentSubjects` is built from the API server rather than the informer cache, and the patch carries `resourceVersion`, retried on conflict. Built from the cache, two distinct subjects authenticated within the informer lag overwrite each other. A test caught this.
- **D-4 No post-start hook.** The federation informers come from the shared factory, which starts them. The registry and status goroutines use the server lifecycle context, so no separate hook is registered.
- **D-5 Claim mappings are optional in the generated validation.** `claimMappings` carries `+k8s:optional`. Without it, validation-gen dereferences a nil pointer for every federation that has no mappings.
- **D-6 Keyset tests live in `registry_test.go`.** The last-good snapshot behaviour is tested through `refreshScheduled`, next to the registry, rather than in a separate `keyset_test.go`.
- **D-7 Not done.** Four tasks in tasks.md stay unchecked: T043 (the refused-connection case; the HTML-issuer case is covered), T051 (in-cluster issuer through the egress selector), T059 (audit-log assertion for a federated request), and T068 (walkthrough of the quickstart scenarios on a live cluster). The rate limit on unknown-`kid` refresh is exercised by the rotation test but not asserted directly.
