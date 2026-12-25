# Research: Namespaced Workload Identity Federation

Decisions made while planning [spec.md](./spec.md). Paths are relative to the repository root.

## R1. Verification code: new authenticator, not `oidc.New`

**Decision**: Write a new token authenticator in `plugin/pkg/auth/authenticator/token/workloadidentity`. Verify signatures directly with the vendored `go-jose/v4` against keys held by our own issuer store. Reuse from the OIDC plugin only claim mapping, claim validation and CEL evaluation, moved behind an exported `ClaimsEvaluator` that `jwtAuthenticator` also uses.

**Rationale**: `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` was written for operator-trusted configuration. Several of its behaviours are wrong when a namespace user writes the configuration:

- `groups.claim` turns on distributed claims: the server fetches a URL named *inside the token*, sending an access token. That bypasses FR-028 and FR-030.
- `untrustedIssuer` treats `accounts.google.com` as `https://accounts.google.com`. FR-014 requires an exact match.
- go-oidc allows five minutes of `nbf` skew; the spec allows 60 seconds.
- Each instance has its own key set and goroutine, so 50 federations for GitHub would mean 50 fetchers. FR-027 requires sharing.
- Fetch errors include response content, which FR-033 forbids in status.

**Alternatives considered**: One `oidc.New` per federation with a custom `Client` and `KeySet` (fixes sharing, not the first three). Adding options to `oidc.New` for each difference (puts tenant-facing security switches in the operator's path, risking SC-009).

**Consequence**: Distributed claims are not supported. A `groups.claim` that is absent from the token yields no groups.

## R2. Position in the authentication chain

**Decision**: In `pkg/kubeapiserver/authenticator/config.go`, build the operator's token chain exactly as today, including its `tokencache` wrapper, then add federation after it: `tokenunion.New(cachedOperatorChain, federation)`. Wrap federation in `authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)`.

**Rationale**:

- Last place in the union satisfies FR-013.
- Staying outside the outer cache matters: that cache keeps successes for 10 seconds with no view of token expiry or revocation, contradicting FR-016.
- The audience wrapper gives FR-022: a `TokenReview` for foreign audiences is declined.
- With the gate off nothing is appended, so the chain is identical (SC-009).

**An error counts as declining.** The union continues past errors today, and many webhooks return an error for tokens they do not recognise. So while a token webhook is down, a token it would have accepted can match a federation instead. It then becomes only the ServiceAccount that federation is allowed to be. Webhook retries also delay federated requests, as they already do for other tokens reaching the end of the chain.

## R3. Verification order

**Decision**: For each token:

1. Reject anything that is not compact JWS, is over 32 KiB, or uses an algorithm outside `oidc.AllValidSigningAlgorithms()`.
2. Read `iss` and `aud` unverified, only to find candidates. No candidates: decline.
3. Drop candidates whose subjects do not match. This can only refuse, never accept.
4. For each distinct issuer settings among the remaining candidates, verify the signature once.
5. Check `iss`, `exp` (required), `nbf`, `iat`, `aud` and `sub` again, from the verified payload.
6. In FR-017 order: claim validation rules, ServiceAccount and opt-in, mappings, permission filter. First success wins.

Keys are chosen by `kid`. A token without `kid` is accepted only if exactly one key fits its algorithm, so one token never costs more than one verification per issuer settings. Decode payloads into `map[string]json.RawMessage`: struct decoding in `encoding/json` ignores case, so a `SUB` claim could stand in for `sub`.

**Rationale**: FR-014, FR-015 and FR-018. Refusing unmatched tokens before the signature check makes floods cheap.

**Alternatives considered**: Trying every key for tokens without `kid`, as go-oidc does (conflicts with FR-018).

## R4. Cache

**Decision**: Cache only complete successful results, keyed by HMAC-SHA-256 of the exact token with a per-process key. Bounded LRU, 10,000 entries. Each hit is used only if all of these still hold: token unexpired (with skew); entry younger than the cache TTL; same issuer *bucket version*; signing key still in the issuer's current key set; ServiceAccount UID and opt-in unchanged; freshness confirmed (R5).

The bucket version changes when any federation for that issuer URL changes spec, when operator settings change, or when the operator's JWT configuration changes. It ignores status writes, so recording subjects does not flush the cache. A result is not cached if an earlier candidate was skipped because of ServiceAccount state, since that candidate could start winning.

**Rationale**: Keying on the exact token removes the PRD's forgery problem (FR-015). Re-checking on use means the TTL can be 15 minutes while revocation takes effect at once.

**Alternatives considered**: `tokencache` (cannot re-check a hit). Caching verified claims by `(iss, sub, aud)` (what the spec prohibits). Caching failures (delays newly created federations for little gain).

## R5. The 60-second revocation limit

**Decision**: Read federations and ServiceAccounts from shared informers on every authentication, cached or not. Because a stalled watch can leave an informer stale indefinitely, also keep a *freshness table*: when each federation and ServiceAccount UID was last confirmed by a consistent read.

- A background loop confirms recently used entries every 20 seconds: one federation LIST, plus one GET per active ServiceAccount.
- An entry older than 45 seconds, or never confirmed, needs a synchronous confirmation (single-flight, 5-second timeout). If that fails, the token is refused.
- Ages count from the *start* of the confirming read.

A ServiceAccount with a `deletionTimestamp` is treated as deleted.

**Rationale**: Informers alone normally react in milliseconds but give no upper bound, and FR-020 and SC-003 say 100%. The background loop keeps the cost off the request path.

**Consequence**: If etcd is unreachable for over 45 seconds, federated authentication fails closed. Most of the API is unavailable by then anyway.

**Limits to document**: Connections already open (watch, exec) are not cut, as with every other credential. Components that cache `TokenReview` results, such as kubelets, add their own TTL. FR-020 covers API servers.

## R6. Operator settings

**Decision**: Two flags named by the spec, plus a file given by `--workload-identity-federation-config` holding a `WorkloadIdentityFederationConfiguration` in `apiserver.config.k8s.io/v1alpha1`. The file is reloaded with `filesystem.WatchUntil` at a 10-second poll. An invalid file stops startup; on reload it is rejected, logged and counted, and the previous settings stay. See [contracts/operator-config.md](./contracts/operator-config.md).

**Rationale**: Follows `--authentication-config`, and withdrawing a permission must work within 60 seconds without a restart (FR-020). A separate file is needed because `--authentication-config` cannot be combined with `--oidc-*` flags, and `AuthenticationConfiguration` is already v1.

**Alternatives considered**: Flags only (no reload, awkward for per-namespace rules). A cluster-scoped API object (a second API to review, and a cluster-admin-writable path into API server egress). Fields in `AuthenticationConfiguration` (above).

**Consequence**: The 60 seconds starts when the file changes on each API server's disk. Distributing the file is the operator's job.

## R7. Fetching and SSRF protection

**Decision**: One fetcher with its own `http.Transport`:

- `Proxy` is nil. A proxy would make the connected address the proxy's, defeating the check, so `net.SetTransportDefaults` must not be used.
- `net.Dialer.Control` checks the resolved IP immediately before connecting. This covers discovery, keys, redirects and DNS changes in one place.
- Up to 5 redirects, `https` only, each host checked. 10-second total timeout, 1 MiB per response, no cookies, client certificates or credentials.

Address rules:

| Class | Rule |
|---|---|
| Loopback, link-local, multicast, unspecified | Always refused |
| Cloud metadata outside link-local: `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192` | Always refused |
| Private, CGNAT, unique-local, other IANA special-purpose, the cluster's Service CIDRs | Only for allowed hosts |
| IPv4-mapped, NAT64, 6to4 and Teredo addresses | Classified by the embedded IPv4 address |
| Everything else | Allowed |

An allowed host without a port permits 443 only; other ports are listed as `host:port`.

Hosts ending in `.svc` or `.svc.cluster.local` always need approval. They are resolved from the Service lister, not DNS, to the ClusterIP (or an endpoint with `--enable-aggregator-routing`), and dialled through the `Cluster` egress selector when configured. The resolved IP goes through the same check. `ExternalName` and headless Services are refused, since `ExternalName` would let a namespace user redirect an approved name. TLS still verifies the original host name.

Each issuer state records which allowlist entries its keys relied on. If one is withdrawn, those keys stop being used, which makes this a revocation under FR-020 rather than just a failed refetch.

**Alternatives considered**: Checking the URL's host before fetching (bypassed by DNS rebinding). The existing service resolver unchanged (follows `ExternalName` and maps `kubernetes.default` to loopback).

**Consequence**: API servers that reach the internet only through an HTTP proxy cannot use federation in alpha. Needs documenting.

## R8. Key refresh

**Decision**: Issuer states are keyed by a hash of URL, discovery URL and CA bundle, and shared by federations with identical settings. Refresh on create or update, every 10 minutes with jitter, and on an unknown `kid`. A limiter per issuer state (6 per minute, burst 3, as in the OIDC plugin) covers every trigger. An unknown `kid` waits for the shared fetch for up to 2 seconds. Twenty workers, with exponential backoff from 10 seconds to 10 minutes.

A failed fetch keeps the old keys. A successful one replaces them completely, even with an empty set, so an issuer can revoke a key. The document's `issuer` must equal `spec.issuer.url` exactly. At most 100 keys; RSA must be 2048 to 8192 bits, since a hostile issuer could otherwise publish keys that are expensive to verify against.

## R9. Diagnostics without leaking content

**Decision**: The fetcher returns a typed error, never a wrapped upstream one. Status messages are built from a fixed set of reasons plus these values: the URL requested (scheme, host, path), HTTP status code, media type (`type/subtype` only, 64 characters at most, parsed by `mime.ParseMediaType`), and an error category.

- The key URL comes from a response body. It is shown only after the discovery document was served with status 200, parsed, and matched the configured issuer. FR-032 needs it, and by then the response is a real discovery document for that issuer.
- An issuer mismatch says so without quoting the value found.
- A refused redirect says that a redirect led to a host needing approval, without naming it.

**Known residue**: "host not allowed" versus "host not found" reveals whether an internal DNS name resolves. SC-006 requires telling them apart.

## R10. Who writes status

**Decision**:

- `IssuerReady` and `ServiceAccountFound` are written by one API server at a time, elected with a Lease in `kube-system`. All servers fetch keys; only the leader reports.
- `recentSubjects` and `ClaimMappingsPermitted` can only be observed where the request landed, so every API server merges its own, using optimistic concurrency.
- Recording is a non-blocking update to a bounded in-memory map, flushed at most once a minute per federation. A flush writes only if there is a new subject, a last-seen time that moved by 5 minutes or more, or a change in dropped claims.

**Rationale**: Without a leader, servers with different network views would flap the condition. The 5-minute granularity avoids a constant one write per minute per federation per server; FR-035 sets a ceiling, not a target.

**Consequence**: If only a non-leader cannot reach an issuer, status says ready. The per-server fetch metric shows it.

## R11. Bounded expressions

**Decision**: A dedicated CEL compiler for federations with `cel.CostLimit(10000)`, and a budget of 10,000 across all of one federation's expressions, summed from actual cost. At most 16 validation rules, 8 extra mappings, and 4,096 characters per expression.

**Rationale**: The claims environment already has a limit (`celconfig.PerCallLimit`, 1,000,000), but that is far too high before authentication. Measured on a Xeon 8488C with hostile expressions:

| Limit | Nested comprehension | Regex over claims |
|---|---|---|
| 10,000 | 1.1 ms (stopped) | 2.8 ms (stopped) |
| 100,000 | 7.8 ms (stopped) | 3.7 ms |
| 1,000,000 | 120 ms (stopped) | 3.7 ms |

An ordinary expression takes about 2 µs.

**Residual risk**: An admin of one namespace, with their own issuer, can make one token run up to 50 budgets. That is roughly 150 to 300 ms of CPU per request. The per-namespace limit bounds it, and the metrics show it.

## R12. Latency target (SC-004)

**Decision**: Keep the 2 ms target at the 99th percentile.

**Evidence**: Prototype of parse, signature check, time checks, two validation rules, one groups expression and one extra expression. Every token was unique, 1,000 requests per second for 30 seconds, `GOMAXPROCS=4`, Xeon 8488C, Go 1.27.4:

| Algorithm | p50 | p99 | p99.9 |
|---|---|---|---|
| RS256 (2048-bit) | 0.24 ms | 0.88 ms | 7.0 ms |
| ES256 | 0.31 ms | 0.85 ms | 2.3 ms |

**Limits of this evidence**: It leaves out candidate lookup, informer reads and contention from a real API server, and times each request from when its goroutine started running. The implementation needs a Go benchmark on the real authenticator before SC-004 is claimed.

**Result with the real authenticator**: `BenchmarkAuthenticateToken` in `plugin/pkg/auth/authenticator/token/workloadidentity`, with every story in place. 5,000 fresh tokens per algorithm at 1,000 requests per second, each request timed from when its goroutine started running, as above, default `GOMAXPROCS` (192) on a Xeon 8488C, Go 1.27.4:

| Algorithm | p50 | p99 | p99.9 |
|---|---|---|---|
| RS256 (2048-bit) | 0.21 ms | 0.92 ms | 3.66 ms |
| ES256 | 0.31 ms | 1.16 ms | 3.94 ms |

SC-004 is met. The benchmark still leaves out informer updates and the rest of the API server's request handling.

## R13. API placement and serving

**Decision**: Add the type to the existing `authentication.k8s.io/v1alpha1` package, `introduced=1.38`. Serving needs both the feature gate and `--runtime-config=authentication.k8s.io/v1alpha1=true`, as alpha APIs are off by default. If the gate is on but the API is not served, log a warning naming the flag and do not start the authenticator or its informer, which would never sync.

This group has never stored anything, so it needs storage wiring: a registry store, an entry in `test/integration/etcd/data.go`, and generated clients, informers and listers.

## R14. Validation that depends on operator settings

**Decision**: Static rules go in `pkg/apis/authentication/validation`. Rules that depend on settings (own issuers, operator audiences, cluster audience, shared issuers) run in the registry strategy with the current settings injected. On update they run only if the fields they cover changed, so an object that predates a settings change can still have its metadata edited.

All of them are also enforced when a token is authenticated. FR-003 requires this for issuer conflicts; we extend it to shared-issuer subjects, so that adding a shared issuer disables existing `*` subjects.

**Per-namespace limit**: The store's `BeginCreate` hook counts the namespace's federations while holding a per-namespace lock. Concurrent creates on different API servers can overshoot by at most one per additional server. Exact enforcement would need a counter object, which is not worth it for a safety limit.

## R15. Shared-issuer subjects

**Decision**: Each shared issuer has a list of prefixes and a delimiter. A subject must be `<prefix><organisation><delimiter>...`, where the organisation is non-empty and has no `*` or `:`. Built in: GitHub Actions (`repo:`, `/`) and gitlab.com (`project_path:`, `/`). Operators can add issuers but not weaken the built-in ones.

**Rationale**: GitHub lets each organisation choose which claims form the subject, so other shapes, such as `environment:prod`, can be produced by anyone. Refusing them is the safe default. GitHub's ID-bearing form (`repo:org@123/repo@456:...`) passes unchanged.

## R16. Permission filter for groups and extra

**Decision**: Filter after mapping. Drop groups starting with `system:`, then those not permitted for the federation's namespace. For `extra`, drop unpermitted keys that an operator authenticator also sets. JWT authenticator keys are known from configuration. A token webhook's are not, so with a webhook configured every `extra` key needs permission.

**Known gap**: An authenticating front proxy can also set any key, but `--requestheader-*` is set on nearly every cluster for API aggregation. Counting it would make every key need permission. Operators running such a proxy should choose keys no tenant would use. Needs documenting.

## R17. Audit

**Decision**: Add audit annotations `authentication.k8s.io/federation`, `federation-issuer` and `federation-subject`. When a federation overrides `discoveryURL` or `certificateAuthority`, also add `federation-issuer-override: "true"`.

**Rationale**: A namespace admin who points `discoveryURL` at their own server can sign a token claiming any issuer and subject. They only become their own ServiceAccount, but the audit log would otherwise appear to name someone else (SC-007).

## R18. Metric names

**Decision**: Use the names in [contracts/metrics-and-audit.md](./contracts/metrics-and-audit.md).

**Open item**: FR-039 says to use the names in the PRD, but the PRD is not in this repository. These follow the existing `apiserver_authentication_*` convention. Compare them with the PRD before merging; a rename is trivial until then.
