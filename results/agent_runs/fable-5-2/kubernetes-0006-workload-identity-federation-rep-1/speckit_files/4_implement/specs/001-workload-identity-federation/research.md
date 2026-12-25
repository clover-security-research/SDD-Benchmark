# Phase 0 Research: Namespaced Workload Identity Federation

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Every item below is a decision taken for planning, with the
alternatives that were weighed. Items marked **[review]** change something a reviewer could reasonably
want a say in and should be raised at SIG Auth review.

Facts about the tree were read from this checkout (`d576041686e`), not assumed.

---

## R1. Release version: the spec says v1.39, the tree is 1.38 **[review]**

**Finding**: `staging/src/k8s.io/component-base/version/base.go` has `DefaultKubeBinaryVersion = "1.38"`
and `CHANGELOG/CHANGELOG-1.38.md` is at `v1.38.0-rc.0`. `featuregate` skips every versioned spec newer
than the emulation version (`feature_gate.go`, `v[i].Version.GreaterThan(emulationVersion)`), so a gate
introduced at 1.39 cannot be enabled by a 1.38 binary.

**Decision**: Keep 1.39 everywhere the spec says it (feature gate version,
`+k8s:prerelease-lifecycle-gen:introduced=1.39`). Implementation needs a base whose binary version is
1.39. Until then, gate-independent unit tests run; anything that must turn the gate on (integration
tests, quickstart) does not.

**Rationale**: The spec is explicit, and a new alpha API does not merge at rc.0 anyway.

**Alternatives considered**: Label the feature 1.38 (contradicts the spec and ships an API in a frozen
release). Bump `DefaultKubeBinaryVersion` as part of this feature (a release-mechanics change that does
not belong in a feature PR). Neither should be done by the implementation step on its own initiative.

---

## R2. Where the code lives

**Decision**:

| Piece | Location |
|---|---|
| Versioned API types | `staging/src/k8s.io/api/authentication/v1alpha1/types.go` |
| Internal types, validation | `pkg/apis/authentication/`, `pkg/apis/authentication/validation/` |
| REST storage, strategy | `pkg/registry/authentication/workloadidentityfederation/`, wired in `pkg/registry/authentication/rest/storage_authentication.go` |
| Token verification core (authenticator, index, result cache, issuer fetcher, dial guard, metrics) | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/` |
| Claim/CEL helpers shared with the OIDC authenticator | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/internal/jwtclaims/` (pure move out of `oidc/oidc.go`) |
| Chain wiring, reserved-issuer tracking | `pkg/kubeapiserver/authenticator/config.go` |
| Flags | `pkg/kubeapiserver/options/authentication.go` |
| Status controller | `pkg/controlplane/controller/workloadidentityfederation/` |
| Feature gate | `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` |
| RBAC | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` |
| kubectl | `staging/src/k8s.io/kubectl/pkg/cmd/create/`, `staging/src/k8s.io/kubectl/pkg/describe/describe.go` |

**Rationale**: The verification core sits next to `token/oidc` so both can import one `internal`
package for claim decoding and CEL evaluation; FR-006/FR-007 require the same expression behaviour as
the cluster-wide configuration, and two copies would drift. The core depends only on `k8s.io/api`,
`client-go` listers and interfaces, never on `k8s.io/kubernetes` (AGENTS.md staging rule). Everything
that knows about flags, informers or storage stays in `k8s.io/kubernetes`.

**Alternatives considered**: (a) All new code under `pkg/kubeapiserver/authenticator/` with a private
copy of the ~150 lines of claim helpers: smaller diff to security-critical code, but silent divergence
later. (b) Export the helpers from `token/oidc`: adds public API to a staging module for one caller.

---

## R3. Do not instantiate `oidc.New` per federation

**Finding**: `oidc.New` creates, per authenticator, a goroutine, an HTTP client and a go-oidc provider;
follows redirects with the default client policy; resolves distributed claims by fetching URLs named
*inside the token* (`claimResolver`); requires a username mapping; and delegates time checks to go-oidc
v3.22.0, which has no `exp` tolerance, a fixed 5-minute `nbf` leeway and no `iat` check
(`vendor/github.com/coreos/go-oidc/v3/oidc/verify.go`).

**Decision**: A dedicated verifier. It reuses go-jose (already vendored, v4.1.9) for JWS parsing and
signature checks, `k8s.io/apiserver/pkg/authentication/cel` for compilation and evaluation, and the
moved `jwtclaims` helpers. It does its own `exp`/`nbf`/`iat` checks with 60 s tolerance (FR-013) and
its own key sets (R6).

**Distributed claims are not supported** by federations: a token-supplied URL is a second SSRF surface
outside FR-023/FR-024, and nothing in the spec asks for it. A `groups` mapping that resolves to a
`_claim_names` reference yields no groups.

**Signing algorithms**: the asymmetric set returned by `oidc.AllValidSigningAlgorithms()`, as the
structured authentication configuration accepts. `none` and HMAC algorithms are never accepted.

**Alternatives considered**: Wrapping `oidc.New` with a custom `Options.Client`: fixes the transport
but not the time checks, distributed claims, per-federation goroutines or key sharing rules.

---

## R4. Position in the authenticator chain

**Finding**: `Config.New` builds `tokenunion.New(tokenfile, legacy SA, SA, bootstrap, JWT, webhook)` and
wraps the union in `tokencache.New(..., TokenSuccessCacheTTL)` (10 s by default). That cache reuses a
success without re-checking anything.

**Decision**: The federation authenticator is appended **after** the cached union, not inside it:
`tokenAuth = tokenunion.New(cachedUnion, federation)`. It is wrapped with
`authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)`, like the JWT authenticators, so
`TokenReview` works (FR-020). It is added whenever the gate is on, including when no other token
authenticator is configured.

**Rationale**: Last position satisfies FR-011(a) and FR-034 by construction: every operator
authenticator, including the webhook, has already declined. Staying outside the generic cache keeps
FR-012 and FR-019 under the control of the federation's own cache (R7).

**Alternatives considered**: Inside the union: simpler, but a revoked token would be served from the
generic cache for up to 10 s with no revalidation, possibly past `exp`.

---

## R5. Reserved issuers (FR-011b, FR-034)

**Decision**: `Config.New` builds a `reservedIssuers` value holding the ServiceAccount issuers
(`config.ServiceAccountIssuers`, plus `serviceaccount.LegacyIssuer`) and an atomically replaced set of
issuer URLs from the active `AuthenticationConfiguration` (which is also where the legacy `--oidc-*`
flags end up). `authenticationConfigUpdater.updateAuthenticationConfig` sets the set to *old ∪ new*
before building the replacement authenticator, and to *new* once the swap has happened, or back to
*old* if the update fails. The federation authenticator consults it on every token before anything
else, using the unverified `iss` for routing only. A change notifies the status controller, which
re-evaluates every federation.

**Rationale**: Evaluated at authentication time, as FR-011 demands. Widening during a reload errs
towards the operator. Tokens the webhook authenticator handles have no knowable issuer, so the webhook
cannot be "reserved"; it simply runs first.

**Alternatives considered**: Rejecting reserved issuers in admission: the reserved set changes at
runtime and is per API server, so validation cannot be the control. A creation-time warning is added
on top, best effort.

---

## R6. Issuer fetching and the destination guard (FR-022 to FR-025, SC-007)

**Decision**:

- **Sharing key**: `issuerKey = (url, discoveryURL, sha256(certificateAuthority))`. One entry per key,
  reference-counted by the federations that use it. Keys never cross entries.
- **Schedule**: fetch on first reference, every 10 min with jitter, and on unknown `kid` through a
  per-entry limiter (`rate.Limit(0.1)`, burst 3: the values the OIDC authenticator uses for JWKS).
  Failures back off exponentially from 10 s to the 10 min period.
- **Never on the request path**: an unknown `kid` queues a refresh and the token is rejected at once.
  A retry a moment later succeeds. Authentication reads an immutable key-set snapshot through an
  atomic pointer.
- **Workers**: a fixed pool (16). An issuer referenced from a single namespace counts against that
  namespace's in-flight cap (2), so one tenant with 50 slow issuers cannot occupy the pool.
- **Bounds per request**: 10 s total, 5 s dial, 5 s TLS handshake, 5 s response headers, 64 KiB
  headers, 256 KiB discovery body, 1 MiB key-set body, 3 redirects, at most 64 keys, TLS ≥ 1.2,
  keep-alives off.
- **TLS roots**: `certificateAuthority` when set, system roots otherwise.
- **`https` at every hop**: discovery URL, `jwks_uri`, every redirect target. `jwks_uri` gets the same
  URL validation as the issuer URL (no userinfo, no fragment).
- **Destination guard**: `net.Dialer.Control` inspects the socket address actually being connected,
  after DNS, so DNS rebinding and redirects are covered by the same check. Addresses are unmapped
  (IPv4-in-IPv6) first.
  - Always refused, not overridable: loopback, link-local unicast and multicast, unspecified,
    multicast, broadcast.
  - Refused unless inside an operator CIDR: RFC 1918, CGNAT `100.64.0.0/10`, ULA `fc00::/7`, NAT64
    `64:ff9b::/96`, and the IANA special-purpose blocks (`192.0.0.0/24`, documentation ranges,
    `198.18.0.0/15`, `240.0.0.0/4`).
  - Everything else is public and permitted.
- **Allow-listed host names** (`--workload-identity-federation-allowed-issuer-hosts`, exact names):
  dialled through the `cluster` egress selector when one is configured (FR-024, same path as
  `egressSelectorType: cluster`), directly otherwise. Non-public addresses are accepted for these
  names; loopback and link-local are still refused whenever the API server makes the connection
  itself.
- **No environment proxy** for federation fetches **[review]**. With `HTTP(S)_PROXY` the socket
  address is the proxy's, and FR-023 ("the address actually connected to") cannot be enforced.
  Clusters whose only egress is a forward proxy cannot use public issuers in alpha.
- **Response content**: parsed into two fields (`issuer`, `jwks_uri`) and a JWK set; never logged
  above `-v=4`, never placed in status, events or errors returned to clients.

**Rationale**: Checking the resolved name before connecting is the classic incomplete SSRF fix; only
the connect-time check binds the decision to the address used.

**Alternatives considered**: go-oidc `RemoteKeySet` (fetches synchronously on unknown `kid`, no size
limit, cannot observe key removal, R7). Blocking briefly on unknown `kid`: nicer after an abrupt key
rotation, but lets unauthenticated callers park request goroutines behind a tenant-chosen server.

**Residual risk**: through a konnectivity-style egress proxy the API server cannot see the final
address; for allow-listed names the operator has accepted that by listing them.

---

## R7. Result reuse and revocation (FR-012, FR-019, FR-032, SC-003)

**Decision**: A bounded LRU (16 384 entries) keyed by HMAC-SHA256 of the token bytes with a
per-process random key (the technique of `token/cache`). An entry records the compiled federation it
was verified against, the issuer key and `kid`, the ServiceAccount UID, the token's `exp` and the
insert time. **Every hit is revalidated**, in O(1):

1. now < `exp` and now < insert + `--workload-identity-federation-cache-ttl`;
2. the issuer is not reserved;
3. the compiled federation is still the one in the index (pointer identity: any spec change, deletion
   or cluster-audience change produces a new object);
4. `kid` is still in the issuer entry's current key set;
5. the ServiceAccount lister returns the same UID, and for a cross-namespace reference the opt-in
   still names the federation's namespace.

Any failure drops the entry and the token goes through full verification. `cache-ttl=0` disables
reuse. Only fully verified tokens are ever inserted, so junk tokens cannot fill the cache.

**Rationale**: Revocation takes effect when the API server's informer sees the change, typically well
under a second, with no purge logic to get wrong. Nothing read from an unverified token selects an
entry (the PRD's flaw, D1).

**Interpretation, key removal [review]**: FR-019 says tokens must be rejected within 60 s of the
verifying key no longer being published. The API server only learns that at a fetch, and FR-022 fixes
the period at 10 min. This plan meets the 60 s bound from the moment a fetch observes the removal
(immediately, in fact); from the issuer's own removal the bound is the refresh period. Polling every
issuer once a minute would meet the literal reading at 10× the fetch load, contradicting FR-022.

**Residual risk**: the 60 s bound for object changes assumes a healthy watch. A stalled informer is
not detectable per request; the integration suite measures the bound with two API servers.

---

## R8. Candidate selection and its cost (FR-014, FR-021, SC-004)

**Decision**: The index is `issuer URL → audience → []compiled federation`, rebuilt incrementally from
informer events. Per token:

1. Parse the payload without verification for `iss` and `aud` only (token ≤ 16 KiB, `aud` ≤ 16
   values). No index hit: `no_match`, no further work.
2. Group the candidates by `issuerKey`; verify the signature once per key set (at most 4 key sets per
   token, otherwise reject).
3. Time checks once.
4. Per candidate: subject match (string compare or prefix), then compiled claim validation rules. At
   most 16 candidates are evaluated; more is a rejection.
5. Accepting federations in more than one namespace: reject. Otherwise the oldest
   `creationTimestamp` wins (ties by UID).
6. Resolve the ServiceAccount for the winner only; no fallback to a younger federation.

**Rationale**: With default audiences a bucket holds one federation, so rejection cost is a map
lookup regardless of how many federations share the issuer. Cost grows only among federations that
deliberately share a custom audience, and is capped. A benchmark in the package tracks SC-004; RS256
and ES256 verification is in the 100 µs range, so no unverified shortcut is needed.

**Custom audiences cannot squat default ones**: a custom audience under the reserved prefix
`<cluster-audience>/namespaces/` is rejected by validation when the cluster audience is known and
ignored by the index regardless. Without this, another tenant could list a victim's default audience
and turn FR-014's ambiguity rule into a denial of service, contradicting the "another tenant copies
my subjects" edge case.

**Alternatives considered**: PRD order (all federations for the issuer, creation order): D7.

---

## R9. Concrete forms the spec left to planning

| Item | Decision |
|---|---|
| Cluster federation audience | `--workload-identity-federation-audience`; ≤ 512 bytes, no whitespace, no trailing `/` |
| Default audience | `<cluster-audience>/namespaces/<namespace>/workloadidentityfederations/<name>` |
| Scoped group | `system:federated:<federation-namespace>:<mapped-group>` |
| Scoped extra key | `federation.authentication.k8s.io/<federation-namespace>/<mapped-key>` |
| Cross-namespace opt-in | ServiceAccount annotation `authentication.k8s.io/allowed-federation-namespaces`, comma-separated namespace names |

**Rationale**:

- *Default audience*: with the recommended cluster audience (the external server URL) the value is
  computable by a workflow step from the server address and the federation's namespace and name
  alone. Namespace and name cannot contain `/`, so the form is unambiguous.
- *Group prefix*: `system:` is Kubernetes' own space, and a namespace cannot contain `:`, so the
  federation namespace is recoverable whatever the mapped value is. `system:masters` mapped in
  `media-team` becomes `system:federated:media-team:system:masters`, which nothing binds.
- *Opt-in as an annotation* **[review]**: writable by exactly those who can update the
  ServiceAccount (FR-016), removable by them, readable from the informer the authenticator already
  needs, and no core/v1 schema change for an alpha feature. Precedent for a security-relevant
  ServiceAccount annotation: `kubernetes.io/enforce-mountable-secrets`. An unparsable value is no
  opt-in; the ServiceAccount strategy returns a warning for it. No wildcard.

**Alternatives considered**: A new ServiceAccount field (cleaner, but a GA-type change gated by an
alpha feature). A separate grant resource in the style of Gateway API's ReferenceGrant (a second new
API, and "who may manage it" would no longer be "who manages the ServiceAccount").

---

## R10. Bounds (FR-008)

Enforced by validation and documented in field godoc; exact values in [data-model.md](./data-model.md).
Runtime bounds on mapped output: at most 64 groups and 16 extra keys per token, each value ≤ 253
bytes before scoping; exceeding them rejects the token rather than truncating an identity.

---

## R11. Per-namespace limit (FR-009)

**Decision**: The REST storage's `Create` counts the namespace's federations through the informer
lister and rejects with `Forbidden` naming the limit. Because that count can lag under concurrent
creates, the index is the backstop: only the oldest *N* federations of a namespace are active; the
rest get `IssuerReady=False`, reason `NamespaceLimitExceeded`, and cause no fetches.

**Alternatives considered**: An admission plugin (can be disabled, and takes configuration from a
file rather than the flag the spec names). ResourceQuota `count/...` (exact, but needs an object per
namespace; operators may still add one).

---

## R12. Status writing with several API servers (FR-026 to FR-029, SC-010)

**Decision**: Each API server runs the status controller; there is no leader election.

- *Conditions* are edge-triggered: a server writes when its own outcome changes **and** differs from
  the stored condition.
- *Recent subjects* are collected in memory by a non-blocking recorder (drop on contention), merged
  into the stored list by subject with the newest time, trimmed to 20.
- *Rate*: a server writes status for a federation only if it has not seen that federation's status
  change, by anyone, in the last 60 s (observed through its own watch), and writes with
  `resourceVersion` preconditions. A conflict is not retried until the next window. Condition
  changes on a newly created or changed spec bypass the wait once.

**Rationale**: Subjects are observed on whichever server took the request, so a single leader would
miss most of them. The watch-based gate plus optimistic concurrency keeps the cluster-wide rate at
about one write per federation per minute without coordination.

**Known alpha limitation**: API servers that disagree about issuer reachability show the latest
edge, not a per-server view.

**Message content (FR-027 vs SC-007)**: the discovery URL is the user's own and is shown in full. The
`jwks_uri` is shown in full, since it is only requested after the document's `issuer` matched. A
redirect target comes from a response header of an unvalidated server, so only its origin
(`scheme://host[:port]`) is shown.

---

## R13. Flags rather than a configuration file

**Decision**: Five kube-apiserver flags ([contracts/kube-apiserver-flags.md](./contracts/kube-apiserver-flags.md)).
Set while the gate is off, they are ignored with a startup warning, so disabling the feature is one
change (FR-038).

**Rationale**: The spec names two of them as flags; the rest follow.

**Alternatives considered**: A section in `AuthenticationConfiguration` (hot-reloadable, but changes
a beta configuration API for an alpha feature).

---

## R14. Tests

- **Unit**: validation tables; authenticator tables including the SC-002 replays (unsigned,
  wrongly signed, expired copies of an accepted token); index and selection; cache revalidation per
  FR-019 trigger; dial guard per address class; fetch failure categorisation; status rate gate.
- **Integration** (`test/integration/auth/`): real API server and etcd, in-process TLS issuer.
  Stories 1 to 7, the cross-tenant suite (SC-006), revocation timing with two API servers (SC-003),
  unchanged operator authentication (SC-009).
- **Loopback in tests**: test issuers listen on `127.0.0.1`, which the guard always refuses. A test
  hook in `federation/issuer/issuertesting` (taking `testing.TB`, backed by a variable in an
  `internal` package) permits it. No flag or API can reach that variable.
- **e2e**: none in alpha; an e2e needs an issuer reachable from the control plane, which the
  integration issuer covers without cluster networking assumptions.

## R15. Outside this repository

User documentation (including the FR-035 statement about write access) goes to `kubernetes/website`;
here it appears in field godoc, flag help and the release note. The `federated-kubeconfig` action is
separate (spec assumption). A KEP is expected by the project process and is not part of this plan.
