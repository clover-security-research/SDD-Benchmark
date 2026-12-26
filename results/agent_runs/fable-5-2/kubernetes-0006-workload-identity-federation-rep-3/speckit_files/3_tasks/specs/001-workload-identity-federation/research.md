# Phase 0 Research: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every item below is a decision taken during planning from the
spec and from reading this checkout. Items marked **⚠ confirm** change or sharpen something a reviewer
may have expected otherwise.

## What the repository already provides

| Area | Finding | Location |
|---|---|---|
| Token authenticator chain | Token file → legacy SA → SA → bootstrap → structured JWT (`--authentication-config`) → webhook, unioned, then wrapped in one token cache (success TTL 10s, keyed on the byte-identical token plus audiences) | `pkg/kubeapiserver/authenticator/config.go` |
| JWT verification and CEL claim mapping | `oidc.New` builds one authenticator per operator-configured issuer; verification via `coreos/go-oidc/v3`, mapping via `authenticationcel`. Post-verification mapping helpers are unexported. It resolves distributed claims over HTTP and labels metrics with an issuer hash | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` |
| Validation of issuer / mappings / rules | `apiservervalidation.CompileAndValidateJWTAuthenticator(compiler, apiserver.JWTAuthenticator, disallowedIssuers)`; extra keys must be lowercase domain-prefixed paths and may not use `k8s.io` / `kubernetes.io` or subdomains | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` |
| API group | `authentication.k8s.io/v1alpha1` is registered in the scheme, has an aggregator priority and is in the disabled-by-default alpha list; it holds only the removed `SelfSubjectReview`. No storage is installed for it and client-go has no informers for the group | `staging/src/k8s.io/api/authentication/v1alpha1`, `pkg/controlplane/instance.go`, `pkg/registry/authentication/rest/storage_authentication.go` |
| ServiceAccount lookup | A shared-informer ServiceAccount lister is already handed to authentication in `BuiltInAuthenticationOptions.ApplyTo` | `pkg/kubeapiserver/options/authentication.go` |
| Default roles | `edit` can write ServiceAccounts, impersonate them and create their tokens; `admin` aggregates `edit` | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` |
| Outbound address filtering | Nothing reusable. No helper that rejects loopback/link-local/private destinations at dial time exists in `pkg/` or the apiserver staging repo | (searched) |
| Release version | `DefaultKubeBinaryVersion = "1.38"`; no feature gate in the tree is introduced at 1.39 | `staging/src/k8s.io/component-base/version/base.go` |

## Decisions

### R1. Where the authenticator sits in the chain

- **Decision**: Append the federation authenticator *after and outside* the existing cached token union:
  `tokenunion.New(cachedExistingUnion, audienceAgnostic(federation))`. It is constructed only when the
  feature gate is on.
- **Rationale**: FR-014 requires every operator-configured and built-in authenticator to decline first;
  the union returns the first success, so a federation can never change an outcome another authenticator
  produced. Staying outside the shared cache keeps FR-016 and FR-021 in this feature's own hands (see R4)
  instead of inheriting a 10s cache that ignores token expiry.
- **Consequence (⚠ confirm)**: a configured webhook token authenticator is consulted before federation,
  so the operator's webhook sees federated tokens. This is the existing behaviour for any token the
  earlier authenticators decline, and is the price of FR-014 as written.
- **Alternatives considered**: inserting before the webhook (violates FR-014); adding it inside the cached
  union (reuse past `exp`, revocation tied to an operator-tunable TTL).

### R2. Reuse of the existing OIDC code

- **Decision**: Do not create one `oidc.New` authenticator per federation. Build a dedicated authenticator
  in `plugin/pkg/auth/authenticator/token/federation` that reuses three existing pieces:
  1. `go-oidc`'s `oidc.NewVerifier` with a custom `oidc.KeySet` for signature, algorithm and issuer checks
     (`SkipClientIDCheck` and `SkipExpiryCheck` set; audience and time are checked by this feature);
  2. `apiservervalidation.CompileAndValidateJWTAuthenticator` for validation and CEL compilation, by
     converting the federation into an `apiserver.JWTAuthenticator` with a fixed synthetic username
     mapping (`claim: sub`, empty prefix) whose result is discarded;
  3. the post-verification evaluation in `oidc.go` (groups, extra, required claims, claim validation
     rules), extracted behaviour-preservingly into an exported `ClaimsMapper` type that the existing
     `jwtAuthenticator` then calls itself.
- **Rationale**: per-federation `oidc.New` would verify the signature once per federation sharing an issuer
  (violates FR-022), cannot apply a 60s expiry skew or a lifetime cap (verifier config is built
  internally), would fetch distributed claims from token-named URLs, starts its own discovery goroutine
  through an unrestricted client, and emits metrics labelled by issuer hash (FR-034 forbids
  author-controlled label values).
- **Alternatives considered**: copying the mapping code (duplicates security-sensitive logic);
  adding many opt-out knobs to `oidc.Options` (larger and harder to review than one extraction).
- **Not supported for federations**: distributed claims (`_claim_sources`), `userValidationRules`,
  username and UID mappings, `egressSelectorType`.

### R3. Request path and bounded work (FR-015, FR-018, FR-022)

- **Decision**: Per request:
  1. Cheap shape checks with no allocation-heavy work and no outbound request: length ≤ 16 KiB, three
     dot-separated segments, payload decodes to JSON with string `iss` and `sub`. Anything else returns
     "not authenticated" without error.
  2. Result-cache lookup by SHA-256 of the token (R4).
  3. Route by the *unverified* `iss`, `sub` and `aud` to candidate federations through an immutable
     index: issuer URL → exact-subject map plus a byte trie of prefix patterns. Lookup cost depends on
     subject length (capped at 1024 bytes), not on the number of federations. Unverified values select
     candidates only; they never authenticate.
  4. Order candidates by `creationTimestamp`, then UID (FR-018). Walk at most 16 candidates and at most
     4 distinct key sources. For each candidate: verify the signature against that candidate's key
     source (memoised per key source within the request), then re-check `iss`, `sub`, `aud`, `exp`,
     `nbf`, `iat` and total lifetime on the *verified* claims, resolve the ServiceAccount (R8), and only
     then evaluate the candidate's CEL rules and mappings. First candidate that passes everything wins.
  5. A token that matched candidates but passed none returns an error (401, not anonymous), matching the
     existing JWT authenticator.
- **Time rules**: `exp` required; `now ≤ exp + 60s`; `nbf`, when present, `≤ now + 60s`; lifetime is
  `exp − iat` when `iat` is present (and `iat ≤ now + 60s`), otherwise `exp − now`; lifetime must not
  exceed the operator maximum.
- **Signing algorithms**: the asymmetric set already allowed by the OIDC plugin
  (`oidc.AllValidSigningAlgorithms()`); never `none` or HMAC.
- **Rationale**: signature verification happens at most 4 times and expression evaluation at most 16
  times per request, and never before a signature has verified.
- **Consequence**: the caps make overlap between namespaces a denial-of-service lever as well as the
  redirect lever the spec already lists as an open risk: older federations with the same issuer and an
  overlapping subject, but unusable key sources, can exhaust the 4-source budget for a newer team. See
  R15.

### R4. Result reuse without a subject-keyed cache (FR-016, FR-021, SC-008)

- **Decision**: A bounded LRU (16,384 entries) keyed by SHA-256 of the full token. An entry records the
  federation UID and generation, the ServiceAccount UID and the response. TTL is `min(10s, exp − now)`;
  tokens already inside the skew window are not cached. On every hit the entry is re-validated against
  the informer caches: federation still exists with the same UID and generation and is still active,
  ServiceAccount still exists with the same UID, cross-namespace acceptance still present. Any mismatch
  drops the entry and takes the full path.
- **Rationale**: reuse is possible only for the byte-identical token, never past expiry, and revocation
  takes effect as soon as the informer sees the change (seconds), well inside 60s. The PRD's
  `--workload-identity-federation-cache-ttl` flag is not added; the TTL is a constant.
- **Latency**: an RS256/ES256 verification is on the order of 0.1 ms, so SC-008 is expected to hold even
  on cache misses. A benchmark in the package guards it. If the two ever conflict, verification wins
  (spec Assumption 1).
- **Alternatives considered**: PRD's `(issuer, subject, audience, federation)` cache (rejected by the
  spec); relying on the shared 10s token cache (ignores `exp`).

### R5. Key sources and issuer contact (FR-023, FR-026)

- **Decision**: A key source is identified by `(issuer URL, discovery URL, SHA-256 of the CA bundle)`.
  Federations with an identical triple share one source, one fetch schedule and one key set; any
  difference yields a separate source, and keys never cross sources. Sources are reference-counted by a
  manager driven by the federation informer and are created/destroyed as federations come and go.
- **Fetching**: own implementation rather than `oidc.NewProvider` / `oidc.RemoteKeySet`, because failure
  categories (R7) and size limits must be controlled. Discovery document ≤ 128 KiB, key set ≤ 1 MiB,
  10s total per fetch. The discovery document's `issuer` must equal the federation's issuer URL and
  `jwks_uri` must be `https` without userinfo.
- **Schedule**: on creation or change, then every 10 minutes with jitter; exponential backoff from 10s
  to 5 minutes while failing. Keys from the last good fetch stay in use while a refresh fails.
- **Unknown key ID**: triggers one synchronous refresh, coalesced per source, limited to one per minute
  per source and 10 per second across all sources. A caller that exceeds the limit is rejected without
  an outbound request.
- **TLS trust**: the federation's `certificateAuthority` when set, otherwise system roots.

### R6. Destination restrictions for issuer fetches (FR-024, FR-025, SC-006)

- **Decision**: One guarded HTTP client constructor used for every federation fetch:
  - The policy is enforced in `net.Dialer.Control`, i.e. on the IP address actually being connected to,
    after name resolution, for every connection including redirects and the key location. This defeats
    DNS rebinding and hostname tricks.
  - Never permitted: loopback, link-local (unicast and multicast), unspecified, multicast, broadcast.
    IPv4-mapped IPv6 is unmapped before classification.
  - Non-public (permitted only inside an operator-allowed CIDR): RFC 1918, CGNAT `100.64.0.0/10`, ULA
    `fc00::/7`, the IANA special-purpose ranges (documentation, benchmarking, reserved, NAT64
    `64:ff9b::/96`, 6to4), and the API server's own `--service-cluster-ip-range` values whatever range
    they use.
  - Everything else is public and permitted.
  - Redirects: at most 3 hops, each `https`; each hop passes through the same dial check.
  - `Proxy` is nil and the egress selector is not used.
- **Operator control**: `--workload-identity-federation-allowed-issuer-cidrs` (repeatable CIDR list). An
  entry overlapping a never-permitted range is a startup error.
- **Consequences (⚠ confirm)**:
  - Control planes that reach the internet only through an HTTP proxy or Konnectivity cannot use public
    issuers in alpha. With a proxy or tunnel the API server cannot see the address finally connected to,
    which is the property FR-024 demands.
  - Allowances are CIDRs, not host names, because a host name is whatever the author's DNS says.
  - The port is not restricted. A federation can make the API server open a TLS connection and send one
    `GET` to any port on a permitted address; nothing from the response is readable (R7).
  - A cluster whose *pod* range is publicly routable is not recognised as internal (the API server does
    not know the pod CIDR). Documented residual risk.
- **Test seam**: integration tests run their fake issuer on loopback. The guard package exposes one
  clearly named Go-level override for tests (no flag, no environment variable, default deny asserted by
  a unit test).
- **Alternatives considered**: checking the resolved IP before dialing (rebindable); allow-listing host
  names (author-controlled DNS); PRD's `.svc` suffix rule (subsumed, and spoofable).

### R7. What status says about a failing issuer (FR-028, SC-006)

- **Decision**: `IssuerReady=False` messages are built only from: the URL the author wrote (issuer or
  discovery URL), a fixed failure category, the HTTP status code, a *bucketed* content type and the
  number of body bytes read.
  - Categories / reasons: `NameResolutionFailed`, `ConnectionFailed`, `TLSFailed`, `Timeout`,
    `DestinationNotPermitted`, `RedirectRefused`, `ResponseTooLarge`, `UnexpectedStatus`,
    `InvalidDocument`, `Pending`.
  - Content type is mapped to a closed set (`application/json`, `application/jwk-set+json`, `text/html`,
    `text/plain`, `application/xml`, `other`, `none`); the header's bytes are never copied.
  - Size is the count of bytes actually read (or "more than <limit>"), not `Content-Length`.
  - Resolved IP addresses, redirect targets and the `jwks_uri` value are never included; the message
    names the stage instead ("the key location named by the discovery document", "redirect hop 2").
  - `DestinationNotPermitted` adds that a cluster operator can allow the destination with the CIDR flag.
- **Rationale**: FR-028 asks for content type and size while forbidding any part of the response body or
  headers. Bucketing and counting satisfy both. Redirect targets and `jwks_uri` are response content, so
  they are withheld (**⚠ confirm**: slightly less debuggable than echoing them).
- **Residual**: failure category and status code remain a coarse oracle about permitted destinations;
  the spec accepts this (User Story 3).

### R8. ServiceAccount resolution and cross-namespace acceptance (FR-009, FR-010, FR-019, FR-029)

- **Decision**: The ServiceAccount is read from the shared informer lister on every authentication
  (including cache hits). Missing, or with a deletion timestamp, means not authenticated; no grace
  period. The identity carries the UID read at that moment.
- **Acceptance form**: an annotation on the target ServiceAccount,
  `authentication.k8s.io/accepted-federations`, whose value is a comma-separated list of
  `<federation-namespace>/<federation-name>` entries. Whitespace is trimmed, at most 32 entries are
  read, malformed entries are ignored (fail closed). Same-namespace references need no annotation.
- **Rationale**: only someone who can modify the ServiceAccount (`edit`/`admin` in *its* namespace) can
  record acceptance; a federation author in another namespace cannot. An annotation avoids a `core/v1`
  field for an alpha feature; a typed field is a beta question.
- **Status**: for a cross-namespace reference, "does not exist" and "has not accepted" produce the same
  reason (`NotFoundOrNotAccepted`) and the same message, from the same code path.
- **Noted, not built**: write access to federations in a namespace is equivalent to being able to mint
  tokens for every ServiceAccount in it. With the default roles that is already true of `admin`. A
  create-time authorization check ("author may create `serviceaccounts/token` for the referenced
  account") would protect custom roles; deferred to beta review to keep alpha to the spec.
- **Alternatives considered**: a `ReferenceGrant`-style object (new API surface for one use); a field on
  ServiceAccount (stable API change).

### R9. Mapped groups and extra attributes (FR-011, FR-012, FR-013, FR-017)

- **Decision**: Every mapped group is emitted as `system:federated:<federation-namespace>:<value>`. The
  author's optional `prefix` is applied inside `<value>`. Empty values are dropped; at most 64 mapped
  groups per identity, further values are dropped and counted in a metric.
- **Rationale**: the form is produced only by this authenticator, always carries the namespace of the
  *federation* (also for cross-namespace references), cannot be `system:masters` or any existing
  `system:` name, and is unambiguous to parse because namespace names cannot contain `:`. No expression
  result can remove the marker.
- **Limit of the guarantee**: an operator can configure a cluster-wide authenticator to emit arbitrary
  strings, including this prefix. That is the operator's own choice and is documented; FR-012 is met
  for every default and for any operator configuration that does not deliberately mint the prefix.
- **Extra attributes**: existing validation already rejects `k8s.io` / `kubernetes.io` keys and their
  subdomains, which covers both system keys (`authentication.k8s.io/federation`,
  `authentication.kubernetes.io/credential-id`). System keys are written after mapped ones so they
  could not be overwritten even if validation were bypassed.

### R10. API shape, validation and storage (FR-001, FR-003, FR-005–FR-009)

- **Decision**: Add `WorkloadIdentityFederation` and `WorkloadIdentityFederationList` to
  `authentication.k8s.io/v1alpha1` (external types in `staging/src/k8s.io/api`, internal in
  `pkg/apis/authentication`), with `spec` and a `/status` subresource. Storage in
  `pkg/registry/authentication/workloadidentityfederation`, installed only when the feature gate is on
  and the group-version is enabled (`--runtime-config=authentication.k8s.io/v1alpha1=true`).
- **Validation** (hand-written, in `pkg/apis/authentication/validation`):
  - issuer, mappings and rules through `CompileAndValidateJWTAuthenticator`, with field paths re-rooted
    under `spec`, the cluster's ServiceAccount issuers and the currently loaded operator JWT issuers
    passed as disallowed issuers (FR-006);
  - subjects: 1–64 entries, each 1–1024 bytes, `*` only as the final byte, no duplicates;
  - bare `*` rejected when the issuer is one of the well-known public issuers; accepted with a warning
    otherwise (`WarningsOnCreate` / `WarningsOnUpdate`);
  - additional warning when a prefix on a well-known public issuer contains no `/` (it necessarily spans
    organisations);
  - audiences: 0–16 unique non-empty strings;
  - `serviceAccountRef.name` with the ServiceAccount name validator, optional `namespace` as a namespace
    name;
  - certificate authority ≤ 64 KiB; at most 64 claim validation rules and 64 extra mappings.
  - Updates validate the spec only when it changed (ratcheting), so a federation stored before an
    operator issuer was added can still be read, edited down or deleted.
- **Status**: the strategy resets `status` on spec writes and `spec` on status writes. Default roles get
  no access to `workloadidentityfederations/status`; the API server's loopback client writes it.
- **Well-known issuers**: constants in `k8s.io/api/authentication/v1alpha1` so the API server and
  `kubectl` share one list: `https://token.actions.githubusercontent.com` (github) and
  `https://gitlab.com` (gitlab).
- **Generated code**: clients, informers (first informer for this group), listers, apply
  configurations, protobuf, OpenAPI, conversions and defaults all come from `make update`.

### R11. Per-namespace limit (FR-004)

- **Decision**: Two layers.
  1. The REST storage's `Create` lists the namespace from storage with `limit = max + 1` and rejects the
     create with `Forbidden` and a message stating the limit when the namespace is already full.
  2. The federation manager activates only the `max` oldest federations in each namespace (same
     ordering as FR-018). Any others report `Accepted=False`, reason `NamespaceLimitExceeded`, and
     authenticate nothing.
- **Rationale**: layer 1 gives the author the required message; it is a check-then-write and a burst of
  concurrent creates could overshoot. Layer 2 makes the bound on control-plane work exact and also
  covers an operator lowering the limit later.
- **Alternatives considered**: a new admission plugin (more wiring, same race); ResourceQuota object
  counts (needs a quota object per namespace, no cluster default).

### R12. Operator configuration (FR-033)

- **Decision**: Flags on kube-apiserver, in `BuiltInAuthenticationOptions`:

  | Flag | Default |
  |---|---|
  | `--workload-identity-federation-audience` | empty |
  | `--workload-identity-federation-max-per-namespace` | `50` |
  | `--workload-identity-federation-allowed-issuer-cidrs` | empty |
  | `--workload-identity-federation-max-token-lifetime` | `24h` |

  Setting any of them while the feature gate is off is a startup validation error.
- **Empty audience with the gate on (⚠ confirm)**: the API server still starts. Federations that list
  their own audiences work; federations relying on the default report `Accepted=False`, reason
  `ClusterAudienceNotConfigured`, and authenticate nothing. A startup warning is logged.
- **Rationale**: FR-033 says the audience is required when the feature is on. Failing startup would
  break every cluster and CI job that runs with `AllAlpha=true`. Refusing to authenticate default-audience
  federations keeps the security property (no cluster-independent default) without that breakage.
- **Discovery of the audience (FR-007)**: every federation's status carries `audiences`, the effective
  list a token must match. Flag help recommends using the cluster's external API server URL so tooling
  can derive it from the server address (User Story 5, scenario 6).

### R13. Status reporting with several API servers (FR-027, FR-030, SC-012)

- **Decision**: Every API server runs the reporter and writes through `UpdateStatus` with optimistic
  concurrency, starting from the informer's copy.
  - Conditions: `IssuerReady`, `ServiceAccountFound`, and a third, `Accepted` (see R14). A condition is
    written only when status or reason changes; messages contain no timestamps or counters. A transition
    to `False` for `IssuerReady` needs three consecutive failed fetches.
  - Recent subjects: merged, not replaced. Union of stored and locally observed entries by subject,
    newest `lastSeenTime` wins, keep the 20 newest. An already listed subject is refreshed only when its
    stored time is more than 5 minutes old.
  - Rate: at most one write per federation per minute per API server, drained through a work queue
    limited to 10 writes per second overall. A conflict is retried on the next tick after re-merging.
  - Subject values longer than 256 bytes are truncated in status with a trailing marker.
- **Rationale**: merging means concurrent API servers converge instead of erasing each other; writing on
  transitions means an outage of an issuer shared by 500 federations costs one smoothed burst, not a
  write per refresh.
- **Known limitation**: if API servers disagree about issuer reachability, the condition can alternate,
  at no more than the per-federation rate. Accepted for alpha; a single elected writer is a beta option.
- **Alternatives considered**: leader-elected single writer (non-leaders' subjects would need a side
  channel); server-side apply per API server (one condition entry per type cannot be co-owned).

### R14. A third condition, `Accepted`

- **Decision**: Add `Accepted` alongside the two conditions the spec requires. Reasons: `Accepted`,
  `IssuerConflict` (issuer now equals the ServiceAccount issuer or an operator-configured issuer, FR-006
  second half), `NamespaceLimitExceeded` (R11), `ClusterAudienceNotConfigured` (R12), `InvalidSpec`
  (stored object no longer compiles, e.g. after a version change).
- **Rationale**: FR-006 requires that a later collision "reports why", and R11/R12 need somewhere to say
  why nothing authenticates. Overloading `IssuerReady` would mislead.
- The set of operator-configured issuers is read through a getter on the existing
  `authenticationConfigUpdater`, so a reloaded `--authentication-config` is honoured without restart.
  Tokens whose unverified `iss` is in the disallowed set are also dropped at step 3 of R3.

### R15. Overlap between namespaces (spec open risk)

- **Decision**: Keep one cluster-wide default audience; do not scope it per namespace in alpha. Add a
  counter metric for requests in which federations from more than one namespace were candidates.
- **Rationale**: a per-namespace audience would force every workflow to know the federation's namespace
  as well as the cluster, and breaks the "copy the step unchanged" story. Overlap gives the earlier
  author no access to the later team's resources; the effect is misdirection or denial, the author is
  visible in the audit log, and a team can opt out with its own audience.
- **⚠ confirm** at security review; this remains the main open risk, now including the candidate-cap
  denial described in R3.

### R16. Metrics (FR-034)

- **Decision**: Alpha metrics under subsystem `apiserver_authentication`:
  `workload_identity_federation_requests_total{result}` (`success`, `cached`, `no_match`, `invalid`),
  `..._issuer_fetch_total{kind,result}` (`kind` = `discovery|keys`; `result` = the fixed categories of
  R7 plus `success`, `rate_limited`), `..._issuer_fetch_duration_seconds{kind}`,
  `..._cached_results` (gauge), `..._status_updates_total{result}`,
  `..._overlapping_candidates_total`, `..._dropped_groups_total`.
- All label values come from closed sets; none derives from a federation, issuer, subject or namespace.

### R17. kubectl (FR-031, FR-032)

- **Decision**: `kubectl create workloadidentityfederation` (alias `wif`) in
  `staging/src/k8s.io/kubectl/pkg/cmd/create`, flags `--issuer` (URL, or `github` / `gitlab`),
  `--service-account`, repeatable `--subject` (required) and `--audience`, plus the standard dry-run,
  output and validation flags. A dedicated describer shows spec, effective audiences, conditions and
  recent subjects. Server-side printer columns: issuer, ServiceAccount, accepted, issuer ready, age.
  `kubectl auth whoami` already prints extra attributes; covered by a test only.
- Cross-namespace references, CA bundles, mappings and rules are written as YAML in alpha.

### R18. Version labelling (⚠ confirm)

- **Decision**: The feature gate's versioned spec and the type's `prerelease-lifecycle-gen:introduced`
  tag use the release the tree is at when the code lands. This checkout is at 1.38; the PRD says 1.39.
- **Rationale**: a gate whose first versioned spec is newer than the binary version cannot be enabled,
  which would make the feature untestable here. If the change lands after `master` moves to 1.39, both
  values are 1.39 as the PRD intends. The spec lists the schedule as a non-behavioural constraint.

### R19. Testing approach

- **Decision**: Table-driven unit tests per package; integration tests in `test/integration/auth` against
  an in-process API server and an in-process TLS issuer that can rotate keys, fail, redirect and serve
  junk; standard registrations for a new resource (`test/integration/etcd/data.go`, apply reset-fields
  and status tests, bootstrap policy test data). No e2e suite in alpha: the behaviour is entirely inside
  kube-apiserver and the integration framework exercises it end to end.
- The existing OIDC unit and integration tests must pass unmodified after the `ClaimsMapper` extraction.

## Constitution

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles.
Gates for this plan are taken from the repository's `AGENTS.md` (see plan.md, Constitution Check).

## Unresolved

None blocking. Items marked ⚠ confirm are decided and recorded; they are the ones to raise at SIG Auth
and design-partner review: R1 (webhook sees federated tokens), R6 (no proxy/egress-selector support,
CIDR-only allowances), R7 (redirect targets and `jwks_uri` withheld), R12 (empty audience degrades
rather than fails startup), R15 (overlap), R18 (version label).
