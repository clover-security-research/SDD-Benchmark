# Research: Namespaced Workload Identity Federation

Phase 0 output for [plan.md](plan.md). Each entry was checked against this tree (HEAD `d576041686e`). FR and SC numbers refer to [spec.md](spec.md).

## Findings in the existing code that shape the design

| Finding | Where | Consequence |
|---|---|---|
| `oidc.New` accepts a caller-supplied `KeySet` and then does no discovery | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` | Verification and claim code can be reused with our own fetcher (R1, R2) |
| A `groups.claim` mapping enables the distributed-claims resolver, which fetches a URL taken **from the token** | same, `claimResolver` | It would bypass every fetch restriction. Must be off for federation (R1) |
| `oidc.New` wraps the result in a latency metric labelled with a hash of the issuer URL | same package, `metrics.go` | Tenant-controlled, unbounded label. Must be off for federation (R1) |
| go-oidc allows **5 minutes** of `nbf` skew and ignores `iat` | `vendor/github.com/coreos/go-oidc/v3/oidc/verify.go` | FR-015 allows 60 seconds, so we check again (R1) |
| go-oidc's discovery errors can carry the response body | go-oidc `NewProvider` | Violates FR-037. We need our own fetcher (R2) |
| The union token authenticator is already wrapped in a cache keyed by an HMAC of the whole token: 10 s success, 0 s failure | `pkg/kubeapiserver/authenticator/config.go`, `options/authentication.go` | Exactly what FR-016 permits. No new cache (R5) |
| TokenReview copies the authenticator's error text into `status.error` | `pkg/registry/authentication/tokenreview/storage.go` | Refusals must return `ok=false` with a nil error (R5) |
| The base CEL environment sets a per-call cost limit | `staging/src/k8s.io/apiserver/pkg/cel/environment/base.go` | Bounds each expression. We add only a cap on their number (R8) |
| `proxy.ResolveCluster` follows `ExternalName` Services | `staging/src/k8s.io/apiserver/pkg/util/proxy/proxy.go` | Cannot be used for in-cluster issuers (R3) |
| The generic control plane builds ServiceAccount storage with an always-deny authorizer | `pkg/registry/core/rest/storage_core_generic.go` | Consent writes fail closed there (R6) |
| `DefaultKubeBinaryVersion` is still `1.38` | `staging/src/k8s.io/component-base/version/base.go` | A 1.39 gate cannot be enabled in this tree yet (R10) |

## R1. Token verification

**Decision**: For each federation, build one authenticator with the existing `oidc.New`, passing:

- a `KeySet` backed by the shared issuer keys (R2)
- `SupportedSigningAlgs: oidc.AllValidSigningAlgorithms()` (asymmetric only)
- the federation's accepted audiences
- the username mapped from `sub`, which is how the verified subject is returned
- the federation's validation rules and its groups and extra mappings

Add two fields to `oidc.Options`: `DisableDistributedClaims` and `DisableMetrics`. Their zero values keep today's behaviour. Pass an `http.Client` whose transport always fails, so a future code path in `oidc` cannot reach the network unnoticed.

After `oidc` succeeds, the federation authenticator parses the now-verified payload and additionally checks:

- `exp` is present
- `nbf` and `iat`, when present, are no more than 60 s in the future
- the subject matches the federation's list

It then **discards** the username returned by `oidc` and builds the identity from the ServiceAccount.

**Rationale**: Operators and tenants get one implementation of signature, claim and CEL semantics, already reviewed and tested.

**Alternatives considered**:
- *A separate JWT verifier*: two security-critical implementations that would drift.
- *`oidc.New` with its own discovery*: no shared fetches, no destination checks, no usable failure reasons.

A token that carries groups only as distributed claims authenticates without those groups. That gives less privilege, never more.

## R2. Issuer fetching and key sharing

**Decision**: A new `issuer` package holds one entry per distinct `(issuer URL, discovery URL, CA bundle)`, reference-counted by the federations that use it. Each entry has its own goroutine and an atomically swapped key set.

- **Fetch**: discovery document, issuer equality check, then JWKS. One 30 s deadline covers the whole fetch. Each response is limited to 1 MiB. Compression and connection reuse are off, so every connection is checked.
- **Schedule**: on creation, then every 10 minutes with jitter. After a failure, retry from 10 s doubling to 10 minutes. The last good keys stay in use.
- **Unknown key ID**: triggers a refresh, limited to one per 10 s with a burst of 3 (the existing JWKS limit). Concurrent requests share it.
- **Waiting**: a token may wait for a refresh or first fetch already in flight, up to **5 s in total per token**, with at most 100 waiters per entry. Beyond either limit it is refused.
- **Usable keys**: asymmetric, not marked `use: enc`. If none remain, the reason is `NoUsableKeys`.

There is no global fetch semaphore, because slow issuers could then starve the others.

**Rationale**: Sharing on the full tuple is what stops one tenant's discovery override from supplying keys for another's issuer (FR-030). Waiting briefly avoids failing a CI job on the first token after a key rotation or API server restart.

**Alternatives considered**: `oidc.RemoteKeySet` has no destination checks, exposes bodies in errors and refreshes only on demand. Fetching in a controller-manager and distributing keys through the API would add a stored, writable trust root.

## R3. Destination policy (SSRF)

**Decision**: Classify every hop (discovery URL, each redirect, JWKS URL) before connecting, and use a separate transport per class:

| Class | When | Address check |
|---|---|---|
| Service | Host is `<svc>.<ns>.svc` or `<svc>.<ns>.svc.cluster.local` | Must be permitted. Resolve to ClusterIP through the Service lister. Dial via the `cluster` egress dialer, or directly if none is configured. Never use a proxy. Refuse headless and `ExternalName` |
| Proxied | `http.ProxyFromEnvironment` selects a proxy | Host must be permitted, because the proxy resolves the name. The proxy address itself is operator-configured and trusted |
| Direct | Everything else | Resolve, check **every** returned address, then dial a checked IP. The dialer's control hook checks it again |

Address rules:

- **Never allowed, even for permitted hosts**: loopback, link-local, multicast, unspecified, and the IPv6 metadata address `fd00:ec2::254`.
- **Allowed only for permitted hosts**: every other IANA special-purpose range (RFC 1918, 100.64.0.0/10, ULA and so on), plus `--service-cluster-ip-range`.
- IPv4-mapped, NAT64 (`64:ff9b::/96`) and 6to4 addresses are judged by the IPv4 address embedded in them.
- IP literals follow the same rules as names.

Redirects: at most 5, HTTPS only. No cluster credential or client certificate is attached. TLS verification cannot be disabled.

**Flag**: `--workload-identity-federation-allowed-issuer-hosts`, taking exact hosts or `*.suffix`. A bare `*` and `*.svc` are rejected at startup: the first removes the protection, the second lets any tenant's Service qualify.

**Rationale**: Checking a name and then dialling it separately is open to DNS rebinding, so the checked address must be the one dialled. Resolving Services through the lister also works where the control plane has no cluster DNS.

**Alternatives considered**: Checking only at write time (defeated by redirects and DNS changes); relying on network policy (not available for host-network control planes).

**Residual exposure**:
- `NameResolution` and `DestinationNotPermitted` are distinct, so a tenant can learn whether an internal *name* resolves. FR-037 requires the distinction. Nothing about listeners is revealed.
- Whoever controls the endpoints of a permitted Service controls where that fetch goes. The flag's help text must say so.
- Pod ranges that use public addresses are unknown to the API server and count as public.

**Test hook**: Integration issuers listen on 127.0.0.1, which is always refused. The package exposes a `...ForTests` override, as `SetServiceResolverForTests` does today. It must never become a flag.

## R4. Selecting a federation

**Decision**: Read `iss`, `sub` and `aud` from the unverified token only to choose candidates. They never grant anything.

1. If issuer and audience both match a current operator JWT authenticator, stop (FR-014). The operator's config is read from the same atomic pointer that hot reload swaps. Issuers are compared with the same `accounts.google.com` normalisation `oidc` uses.
2. If the issuer is one of the cluster's own ServiceAccount issuers, stop. This is repeated here because flags can change after a federation is written.
3. If any audience starts with `<cluster audience>/federations/`, it must name exactly one existing federation. Evaluate only that one. Zero or several means refuse; never fall through to custom audiences.
4. Otherwise evaluate federations with a matching issuer, custom audience and subject, ordered by creation time, namespace, name. The first that passes wins.

In step 4, if an older candidate cannot be decided because its keys have never been fetched or its refresh is still pending when the 5 s budget ends, the token is **refused** instead of moving on.

**Rationale for that rule**: FR-018 says the first federation whose checks pass is used, while the edge cases say a newcomer cannot take over existing traffic. Moving on would let a newer look-alike capture tokens during an outage, restart or key rotation. An older federation could already claim that traffic, so refusing gives nobody new power. The cost is that a permanently broken older federation blocks a newer one with the same issuer, custom audience and subject; the default audience avoids this.

**Alternatives considered**: Trying all candidates in parallel makes the winner depend on timing.

## R5. Place in the authenticator chain, refusals and caching

**Decision**: Append the federation authenticator last in `Config.New`, after operator JWT and webhook token authentication, inside the existing cache and wrapped by `WrapAudienceAgnosticToken` like operator JWT. All refusals return `nil, false, nil`. The reason is logged at `V(4)` with federation namespace and name only, never the token or its claims.

**Consequences**:
- TokenReview works without changes (FR-041).
- A configured webhook authenticator sees federated tokens first, as it does any unrecognised token, and its latency adds to theirs.
- Watches and exec sessions already open when access is revoked continue, as for all other credentials. The 60 s bound applies to new requests.

## R6. Cross-namespace consent

**Decision**: A new gated field on core/v1 `ServiceAccount`: `acceptedFederations`, a set of `<namespace>/<name>` strings, at most 256.

- With the gate off, the field is cleared on create and reset to the stored value on update.
- With the gate on, any change to it, including on create, requires `create` on `serviceaccounts/token` for that ServiceAccount. The check wraps the update info in ServiceAccount storage, like `pkg/registry/rbac/rolebinding/policybased`, so PUT, PATCH and server-side apply are all covered and mutating webhooks have already run.
- A create using `generateName` is authorized with an empty name, which needs an unrestricted grant.
- `NewREST` already takes an authorizer. The generic control plane passes always-deny, so consent cannot be written there until a real one is supplied.

**Rationale**: An annotation would be simpler, but an older or gate-off API server would store it without the permission check, and it would take effect later. Such servers drop an unknown or disabled field, so the failure is loss of consent, not bypass.

**Alternatives considered**:
- *Annotation*: the bypass above.
- *A separate consent object*: another object to onboard, which the spec rejects.
- *An admission plugin*: can be switched off with `--disable-admission-plugins`, removing a security check unnoticed.

Removing consent also needs the permission, because FR-025 says "adding or changing". Built-in `edit` and `admin` have it.

## R7. Write-time authorization and the per-namespace limit

**Decision**: Wrap federation storage in the same way:

- **Groups**: `impersonate` on core `groups` with the group as resource name, for every entry in the new `allowedGroups`.
- **Extra keys**: `impersonate` on `authentication.k8s.io` `userextras/<key>` with an **empty** resource name. Values are computed at runtime, so a grant limited to particular values must not suffice.
- **When**: on create, and on any update that changes the spec. Metadata-only updates skip it, so finalizers and garbage collection keep working.
- **Denials**: `403` naming the missing permission.
- **Limit**: on create, a consistent list of the namespace under a per-namespace lock.

The lock is per process, so N API servers creating at once can exceed the limit by up to N-1. Operators who need an exact bound can add a `count/workloadidentityfederations.authentication.k8s.io` ResourceQuota.

Withdrawing an operator's `impersonate` grant does not affect federations already written, as with RBAC bindings.

## R8. API shape and validation

**Decision**: `issuer`, `claimValidationRules` and `claimMappings` use the same names and nesting as `AuthenticationConfiguration`. Validation converts the federation to an internal `JWTAuthenticator` and calls the existing compile-and-validate function, through a new exported variant that takes a field path. Errors then point at the tenant's own fields.

Limits not in the PRD, needed because tenants write these objects: 64 subjects, 16 audiences, 16 validation rules, 16 extra mappings, 64 allowed groups, and length limits in [data-model.md](data-model.md).

Checks that depend on server flags or on the known-shared-issuer list are skipped when an update leaves the spec unchanged. Otherwise a flag change could block finalizer removal.

New validation uses declarative validation tags where a tag exists, with handwritten validation for the rest, following `pkg/registry/lifecycle/evictionrequest`.

**Known shared issuers**: `https://token.actions.githubusercontent.com` (`repo:<org>/`) and `https://gitlab.com` (`project_path:<group>/`), matched exactly. Tokens must carry the identical `iss`, so a variant spelling cannot be used to evade the rule.

## R9. Status

**Decision**: Each API server runs a status writer using the loopback client.

- **Conditions**: written when this server's own result changes and differs from what is stored, after a short random delay and a re-read. With several servers, the first writes and the rest find nothing to do.
- **Disagreement**: a server whose result has not changed leaves another's value alone, unless that value has been stable for 30 minutes. Two servers that permanently disagree therefore cause at most one change per 30 minutes, and a value left by a removed server is corrected.
- **Recent subjects**: collected in memory, merged on flush every 60 s, 20 most recent kept. An existing subject's time is rewritten only when at least 5 minutes newer, so a busy federation does not cause a write every minute. Subjects are truncated to 1024 bytes.

**Alternatives considered**: Leader election would report one server's view and hide failures on the others. A controller-manager controller cannot see what the API servers can reach.

## R10. Versioning

**Decision**: Register the gate and API as introduced in **1.39**, as the spec says. In this tree `DefaultKubeBinaryVersion` is `1.38`, so a 1.39 gate is treated as pre-alpha and enabling it, even in tests, is an error. Make the routine one-line bump to `1.39` (precedent `493c07fbc33`) the first, separate commit, and drop it if upstream lands it first.

**Alternatives considered**: Registering at 1.38 avoids the bump but would claim the feature shipped in a release that lacks it.

The API also needs `--runtime-config=authentication.k8s.io/v1alpha1=true`, like every alpha API. With the gate on and the API off, the server logs a warning and leaves the feature inactive, which suits `AllAlpha=true` clusters.

## R11. Cluster federation audience

**Decision**: `--workload-identity-federation-audience`, an `https` URL with no default. Startup fails if it has a trailing slash, query, fragment or user info, or if its host is `kubernetes`, `kubernetes.default` or `kubernetes.default.svc[.*]`, because those are identical in most clusters.

The server cannot prove uniqueness, so the flag's help text states the requirement. Changing the value changes every default audience. Stored custom audiences that now collide with it are ignored at authentication time.

## R12. Deletion semantics

**Decision**: A federation or ServiceAccount with a `deletionTimestamp` is treated as already gone. An update that changes a federation's spec removes its old compiled form at once; the new one becomes active when compiled.

**Rationale**: A finalizer could otherwise keep access alive long past the 60 s in FR-022. ServiceAccounts are read through the existing `ServiceAccountTokenGetter`, which falls back to a live read on a cache miss, so a recreated ServiceAccount works immediately (FR-022).

## R13. Performance

**Decision**: No verification shortcut. Add benchmarks for RS256 and ES256 with one, 50 and 1,000 federations sharing an issuer. Candidate lookup is by map (default audience, then issuer plus custom audience), so cost does not grow with the total number of federations.

The PRD's 1.1 ms per verification is unconfirmed. If SC-004 is missed, the spec says to keep full verification and revisit the target.

**Measured** (`BenchmarkAuthenticate`, 1,000 requests per second, distinct tokens, 5,000 unrelated federations, Xeon 8488C shared with other load):

| Setup | p50 | p99 |
|---|---|---|
| ES256, default audience, 1 / 50 / 1,000 sharing the issuer, `-cpu 8`, 5 runs each | 0.16 to 0.18 ms | 0.31 to 0.54 ms |
| All 12 combinations, 192 CPUs, 1 run each | 0.13 to 0.23 ms | 0.33 to 1.0 ms, with one outlier of 127 ms |
| ES256, default audience, 192 CPUs, 5 runs each | 0.17 to 0.19 ms | 0.40 to 1.9 ms in 12 of 15 runs; 9.8, 14 and 32 ms in the others |

SC-004 is met with `-cpu 8`, and neither value grows with the number of federations. The outliers only occurred with 192 scheduler threads while the host was overcommitted, and left the median unchanged, so they are attributed to scheduling, not to verification. This has not been confirmed on an idle host.
