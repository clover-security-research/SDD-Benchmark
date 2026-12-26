# Research: Namespaced Workload Identity Federation

Findings come from reading this repository at `d576041686e`. Each entry records a decision, why, and what was rejected.

## R1. Verifier: reuse parts of the oidc package, not the authenticator

**Decision**: Write a small verifier on `go-jose/v4`. Reuse `CompileAndValidateJWTAuthenticator` (through a variant that accepts a field path), the claims CEL compiler, and `oidc.AllValidSigningAlgorithms`. Move the unexported claim-to-CEL helpers in `oidc.go` to `k8s.io/apiserver/pkg/authentication/cel` so both callers share them.

**Rationale**: `oidc.New` was built for issuers chosen by cluster admins. For tenant-chosen issuers it has these problems:

| Behaviour of the existing code | Conflict |
|---|---|
| Discovery and key errors from `go-oidc` can include response bodies | FR-035 |
| `groups` claim support resolves distributed claims by calling URLs named in the token, with an access token from the token | FR-022, FR-029 |
| No body limit; discovery is retried every 10 s without end | FR-032 |
| Keys refresh only on an unknown key ID, on the request path, and have no maximum age | FR-026, FR-032, FR-033 |
| No tolerance on expiry, 5 minutes on not-before, no issue-time check | FR-014 |
| Default algorithm RS256 only; `accounts.google.com` alias | FR-014, exact issuer match |

**Alternatives considered**: One `oidc.New` per federation with an injected `KeySet` (still has the claim-resolver and clock problems, and hides which check failed). Changing `oidc.New` (risks regressions for operator authentication, SC-010).

## R2. Place in the authentication chain

**Decision**: `union( tokencache(existing authenticators), federation )`.

**Rationale**: `pkg/kubeapiserver/authenticator/config.go` wraps the whole token union in `tokencache`, with a 10 s default success TTL that ignores token expiry. Results inside it would outlive expiry and revocation. The union continues past an error, so "rejected by the operator's authenticator" does not stop the chain. FR-012 therefore needs an explicit check in the federation authenticator, using the live operator issuers and audiences. A webhook authenticator is opaque: its acceptance wins, but the tokens it "owns" cannot be known.

**Alternatives considered**: Inside the cache with a shorter TTL (TTL is global and not tied to expiry). A fail-on-error union (changes behaviour for other tokens).

## R3. Reuse of results

**Decision**: Do not cache results or signatures in alpha.

**Rationale**: FR-015 permits reuse but does not require it. Verification costs a fraction of the SC-003 budget (R12). Without a cache, expiry, narrowing, consent and policy take effect on the next request by construction.

**Alternatives considered**: Caching the final identity (needs invalidation for seven kinds of change). Caching only signature checks, keyed by a keyed hash of the token (safe; the preferred fallback if load tests need it).

## R4. ServiceAccount consent

**Decision**: Add `allowedFederations` to `core/v1` `ServiceAccount`: a list of `{namespace, name}`, where an omitted `name` means every federation in that namespace. It is dropped on write when the gate is off, unless already set.

**Rationale**: A typed field gets schema, validation and normal server-side apply ownership. Only someone who can modify the ServiceAccount can set it. An older API server that does not know the field drops it on write, which withdraws consent and so fails closed.

**Alternatives considered**: An annotation (API conventions discourage new behaviour in annotations, and typos would be silent). A separate grant object in the target namespace (another object to onboard; the spec requires the declaration on the ServiceAccount itself).

## R5. Operator configuration

**Decision**: New kind `WorkloadIdentityFederationConfiguration` in `apiserver.config.k8s.io/v1alpha1`, loaded by `--workload-identity-federation-config`. Reload uses `filesystem.WatchUntil` with a 10 s poll. An invalid file at startup is fatal. An invalid file on reload keeps the last good policy, logs an error and increments a metric.

**Rationale**: The approvals are structured data. Extending `AuthenticationConfiguration` was the obvious option, but its reload waits up to a minute for every operator issuer to be healthy and otherwise keeps the old config. A broken, unrelated issuer could then block withdrawal of a group approval, breaking FR-016. It also conflicts with the `--oidc-*` flags.

**Alternatives considered**: `AuthenticationConfiguration` (above). Individual flags (cannot carry approvals, need restarts). A cluster-scoped API object (more surface; policy could then be changed by anyone with broad API write access).

## R6. Default audience

**Decision**: `<clusterAudience>/namespaces/<namespace>/workloadidentityfederations/<name>`. `clusterAudience` has no trailing slash. Values equal to it or beginning with it plus `/` are reserved for derived audiences.

**Rationale**: Unique per cluster and federation, easy for the CI action to derive, and shaped like an API path. The recommended identifier is the external API server URL, which may equal the API server's own audience. The suffix keeps the two distinct.

**Consequence**: Custom audiences may be shared, so a tenant that trusts the same issuer and subject with the same custom audience can make tokens ambiguous. The spec accepts this. Documentation must recommend the default.

## R7. Issuer key store

**Decision**: One entry per issuer trust, keyed by a hash of issuer URL, discovery URL and the parsed CA certificates. The entry's owners are the federations that use it; when the last leaves, it is deleted.

- Refresh every 10 minutes with jitter; after a failure, exponential backoff from 10 s to 5 minutes.
- Unknown key ID: at most one refresh per trust per 10 s, always in the background. Because a refresh serves every waiter, forged key IDs cannot starve a real rotation.
- 10 s per document and 25 s per refresh. Discovery limited to 256 KiB, keys to 512 KiB, response headers to 64 KiB, compression disabled.
- 32 fetches at once per API server and 2 per namespace. A trust shared by several namespaces may use any of their slots.
- Last good keys stop working one hour after the last success. A "destination not permitted" result removes keys at once.
- Usable keys: asymmetric signature keys only, at most 100 per issuer, RSA 2048 to 4096 bits (implementation note: planned as 8192, but `go-jose` caps parsing at 4096 through a process-wide variable that operator authenticators share), and `alg` consistent with the token when set. A token without a key ID is accepted only if exactly one key fits its algorithm.

**Rationale**: Authentication happens before API Priority and Fairness. Waiting there for a tenant's server would let anonymous callers pile up requests.

**Trade-off**: The first request signed with a brand-new key can get `401` until the background refresh ends. Large issuers publish keys before using them; clients should retry.

**Alternatives considered**: `go-oidc` `RemoteKeySet` (blocks requests, no age limit). A short bounded wait (still holds unauthenticated requests open).

## R8. Destination control

**Decision**: A dedicated HTTP client per refresh, with keep-alives and automatic redirects disabled. Each hop is checked in application code. For direct connections, `net.Dialer.ControlContext` checks the actual address after DNS resolution and before `connect`.

- **Always refused**: loopback, link-local, unspecified, multicast, and known cloud metadata addresses that are not link-local: `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`. IPv4-mapped, NAT64, and 6to4 forms are unwrapped and checked as IPv4.
- **Refused unless permitted**: private, unique-local, shared (`100.64.0.0/10`) and other IANA special-purpose ranges; Service CIDRs; addresses of this host; the advertised address; addresses in the `default/kubernetes` EndpointSlices; configured etcd endpoints; single-label host names and names of the form `<service>.<namespace>.svc[.<suffix>]`.
- **Proxy or egress**: the real address is unknown, so the host itself must be permitted, and IP-literal hosts are still checked.
- **Path**: Service-shaped names use the `Cluster` egress dialer if configured; all others are dialled directly.

**Rationale**: Checking after a separate DNS lookup is open to rebinding. Checking in the dialer covers what is really connected to. Control-plane addresses can be public, so a private-range check alone would miss them.

**Residual exposure**: FR-034 requires distinguishing DNS failure from other failures, so a namespace admin can learn whether a name resolves for the API server. Service-shaped names are refused before DNS to limit this.

**Alternatives considered**: URL validation on write only (does not cover DNS or redirects). Routing all fetches through the control-plane egress (the spec requires the API server's own network).

## R9. Diagnostics without leaks

**Decision**: The fetcher returns a typed failure: stage, reason, HTTP status code, sanitized media type, redirect host. User messages come from fixed templates. Raw Go errors never reach status, `TokenReview` or events. Detailed errors may be logged at `V(4)`, without bodies or tokens.

**Rationale**: Raw errors leak. `x509` errors list certificate names, dial errors contain resolved addresses, and JSON errors can quote the body. The `issuer` and `jwks_uri` values from the discovery document are body content, so messages name the problem and the configured URL, not the received value.

## R10. Status writes in an HA control plane

**Decision**: Conditions and effective audiences are written by one leader, using a lease in `kube-system`. `RunWithLeaderElection` hard-codes its lease name, so it gains a name parameter. Every API server merges its own recent subjects with conflict retry. All writes to a federation from one server pass one limiter of one write per minute; the first write is immediate. An existing subject's time is rewritten only when it is at least 5 minutes newer.

**Rationale**: API servers may see different network conditions. If each wrote its own view, conditions would flap. Differences between servers remain visible through per-server metrics. The 5-minute step avoids a write per minute for every busy federation.

**Alternatives considered**: Every server writes conditions (flapping). A per-server status list (grows with the control plane and confuses `view` users). Memory only (lost on restart, inconsistent between servers).

## R11. Namespace limit

**Decision**: Enforce it in the registry's `Create`: take a per-namespace lock, do a consistent list from etcd, then create.

**Rationale**: `ResourceQuota` gives neither the default nor the required message. The lock removes races within one API server.

**Known limit**: Concurrent creates on N API servers can exceed the limit by at most N-1. The limit protects resources and is not a security boundary, so this is acceptable.

## R12. Performance

**Decision**: Proceed without a cache. Keep a benchmark of the full path, and gate the authenticator change on a load test.

**Measurement**: The existing `oidc` authenticator with a static key, 256 distinct tokens of about 25 claims, two CEL validation rules and one CEL extra mapping. Xeon Platinum 8488C, `-benchtime 2s -count 2`:

| Algorithm | Time per token | Allocations |
|---|---|---|
| RS256 (2048 bit) | 0.18 to 0.20 ms | 262 |
| ES256 | 0.26 ms | 273 |

At 1,000 requests/s this is about a quarter of one core. These are sequential means of a similar code path, not a p99 of the final one. The PRD's 1.1 ms figure was not reproduced; its conditions are unknown.

**Measurement of the implementation**: `BenchmarkAuthenticateToken` and `TestPacedLoad` in `plugin/pkg/auth/authenticator/token/federation/benchmark_test.go`, on the same CPU type (192 threads). 10,000 federations, tokens of about 25 claims, one claim rule, one CEL rule and one CEL extra mapping. The load test sends 1,000 distinct tokens per second for 10 s; its times include scheduling.

| Algorithm | Benchmark, per token | Load, p50 | Load, p90 | Load, p99 |
|---|---|---|---|---|
| RS256 (2048 bit) | 0.08 ms, 322 allocations | 0.60 ms | 1.08 ms | 1.36 ms |
| ES256 | 0.12 ms, 332 allocations | 0.67 ms | 1.15 ms | 1.47 ms |

A token of any other issuer costs 5 µs. The p99 is below the 2 ms gate, so the fallback in R3 is not used. Run the load test with `FEDERATION_LOAD_TEST=1 go test ./plugin/pkg/auth/authenticator/token/federation -run TestPacedLoad -v`.

**CEL cost**: Expressions are tenant code running before authorization, although only after a valid signature from that tenant's issuer. The shared CEL environment allows about 0.1 s per expression. Federation programs use a separate compiler with a limit of 50,000 cost units, about 5 ms, and at most 16 rules plus 16 extra mappings. The language is unchanged; the lower budget and list limits are the only differences from `AuthenticationConfiguration`.

## R13. Audit and identity

**Decision**: Build the identity with `serviceaccount.ServiceAccountInfo`, then add the federation extra key. After a single match, add the audit annotations `authentication.k8s.io/federation`, `.../federation-issuer` and `.../federation-subject`.

**Rationale**: Audit annotations set during authentication are already used for stale ServiceAccount tokens. `TokenReview` authenticates with a fresh context, so a reviewed token's annotations cannot be mistaken for those of the caller making the review.

## R14. Version and enablement

**Decision**: Gate `WorkloadIdentityFederation` in `pkg/features`, alpha in 1.39, default off. API types carry `introduced=1.39`. An encoding override stores the resource as `v1alpha1`, because the group's preferred version is `v1`, which lacks the kind.

**Finding**: `DefaultKubeBinaryVersion` is `1.38`. A gate whose first version is 1.39 is pre-alpha there and cannot be enabled, and resources introduced later than the server version are removed from serving. The bump is a prerequisite. Declaring 1.38 instead would misstate the release.

**Consequence of the bump**: `TestEtcdStoragePath` fails for `clustertrustbundles`, `podcertificaterequests`, `storageversionmigrations` and `devicetaintrules`. A copy of the base commit with nothing but the bump fails in the same way, because the storage versions pinned for these APIs and their test data are tied to releases. Changing what is persisted for them is up to their owners, so it is left to the upstream bump. The entry for `workloadidentityfederations` passes.

**Regenerating `api/`**: Without git tags, a 1.39 build does not count as an alpha and drops beta APIs that expire in 1.39. The files were generated with `KUBE_APISERVER_SERVE_REMOVED_APIS_FOR_ONE_RELEASE=true`, which gives the result of an alpha build.

**Finding**: Enabling the gate does not enable an alpha API version. `AllAlpha=true` sets the gate alone, so that combination must start cleanly.

## R15. Recognised public multi-tenant issuers

**Decision**: A table in validation code. Issuer hosts are compared after normalising case, default port and trailing slash.

| Issuer | Accepted prefix entries |
|---|---|
| `https://token.actions.githubusercontent.com` | `repo:<owner>/…*` |
| `https://gitlab.com` | `project_path:<group>/…*` |

`<owner>` and `<group>` must be non-empty and contain no `*`. Other subject layouts, such as customised GitHub templates, must be exact values. Enterprise-specific GitHub issuer URLs are single-tenant and are not in the table.

## R16. kubectl

**Decision**: `kubectl create workloadidentityfederation NAME --issuer --serviceaccount --subject... [--audience...]`, with a typed describer. `--serviceaccount` takes `[<namespace>:]<name>`, following `kubectl create rolebinding`. `whoami` already prints extra values and only needs a test.
