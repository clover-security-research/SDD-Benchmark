# Phase 0 Research: Service Accounts & Keyless Pipeline Access

No NEEDS CLARIFICATION remain. Decisions below were made autonomously (no one was available) after reading the repository.

## R1. Where does the feature live, given Folder is not in core?
- **Decision**: Implement in `core` under `jenkins.security.serviceaccount`. The folder tab is a `TransientActionFactory<Item>` that applies to any `Item` that is also an `ItemGroup` and `AccessControlled` (and is not the Jenkins root). This covers the Folder plugin's folders and similar containers.
- **Rationale**: Core has no Folder class (it is in the cloudbees-folder plugin); depending on it from core is impossible. `TransientActionFactory` is the existing idiom for attaching UI to items.
- **Alternatives**: Separate plugin (rejected: the feature must hook authentication/ACL in core and ship "in the first weekly release"); core-only support for the root (rejected: spec is folder-owned).

## R2. Persistence and folder lifecycle
- **Decision**: Store each account in `<item.getRootDir()>/service-accounts/<uuid>/` using `XmlFile`/`XStream2`. The account id (`<folder full name>/<name>`) is computed from the live folder name, never stored. Lookup by id: resolve parent via `Jenkins.getItemByFullName`, then find by name.
- **Rationale**: Rename/move/delete of a folder carries or removes the directory automatically, satisfying the Edge Cases (folder deleted/renamed/moved) with no listener. A stable per-account UUID is embedded in tokens, so delete-then-recreate with the same id invalidates old tokens (US6.4).
- **Alternatives**: Central store keyed by id (needs `ItemListener` rename/delete handling, error-prone); a folder `Property` (not available from core).

## R3. Token formats
- **Decision**: Static token: `jsat_` + 32 random bytes (base64url), only a SHA-256 hash and metadata stored (same approach as `ApiTokenStore`). Exchanged token: `jsax_` + base64url(JSON payload) + `.` + HMAC-SHA256 tag, key from an `HMACConfidentialKey` (persisted → survives restart). Payload: account uuid, rule id, issue/expiry time, effective scope, provider, repository, branch, workflow, run id, normalized claims digest. A strict 1-byte-versioned parser rejects anything malformed.
- **Rationale**: Signed self-contained tokens satisfy restart survival with no server store. Prefix lets the authenticator cheaply ignore non-service-account passwords/bearers.
- **Alternatives**: Random opaque tokens in a persisted store (write load on every mint; 256-matrix reuse still needs a cache); JWT for Jenkins tokens (adds a second attack surface; not needed since only Jenkins reads them).

## R4. Immediate revocation with self-contained tokens (FR-013/014/028)
- **Decision**: On every use, after verifying MAC and expiry, load the account (in-memory cached, invalidated on save) and: reject if missing, disabled, or uuid differs; reject if the issuing rule id no longer exists or no longer matches the token's stored normalized claims; compute effective scope = token scope ∩ account scope (∩ rule `Limit to` at use time); cap expiry at `issue + controller maximum`. No writes happen on use.
- **Rationale**: Gives exactly the observable behaviour in the spec; cheap because it is memory-only.
- **Alternatives**: Revocation list (grows, misses scope changes).

## R5. Scope enforcement (FR-012)
- **Decision**: `ServiceAccountACL` wraps the base ACL in `Jenkins.getACL()` and `AbstractItem.getACL()`. If the current `Authentication` is not a `ServiceAccountAuthentication`, it delegates unchanged. Otherwise it ignores the authorization strategy and: for the root, grants only `Jenkins.READ` (Overall/Read); for an item, grants a permission iff the item's full name is at or below some grant's folder and the permission is in or implied by (`Permission.impliedBy` chain) that grant. Items outside any grant: nothing granted (not visible). Discover is honoured via the grant list.
- **Rationale**: `ACL` has no item reference, so item-aware logic must sit where the ACL is obtained; `Run`, `View`, `Computer` all delegate to these two. Runtime build authorization is unchanged (Assumptions).
- **Alternatives**: New `AuthorizationStrategy` (replaces human behaviour); intercepting `ACL.checkPermission` (no item context). Risk to mitigate in tasks: audit other `getACL()` overrides (`Job`, `Node`, `View`, `User`) and add tests for each.

## R6. Authentication entry points (FR-011, FR-029, FR-031)
- **Decision**: Add `ServiceAccountAuthenticator extends BasicHeaderAuthenticator` (ordered before real-password) recognizing a user name containing `/` whose password starts with `jsat_`/`jsax_`; extend `BasicHeaderProcessor`/a small filter to accept `Authorization: Bearer jsat_…|jsax_…`. Success impersonates a `ServiceAccountAuthentication` (no UserDetails, no `User` object, no realm lookup), calls `SecurityListener.fireAuthenticated2` with a synthetic `UserDetails`, and increments counters. CLI over HTTP and WebSocket authenticate through the same filter chain (`CLIAction` reads `Jenkins.getAuthentication2()`); verified by tests.
- **Rationale**: Same path as API tokens; no new protocol. A `/` in the name can never collide with a realm user id (user ids are sanitized of `/`), preventing shadowing.
- **Alternatives**: A separate servlet filter (duplicates crumb/session semantics).

## R7. JWT / JWKS verification without a library
- **Decision**: Hand-written minimal verifier using `java.security.Signature`: accept only `RS256`, `ES256` (and `PS256` if providers emit it); reject `none`, HMAC and unknown `alg`; require `kid`; parse JSON with `json-lib`, rejecting duplicate/ non-object claims; check `iss` equals a registered issuer, `exp`, `nbf` (±60 s skew), `aud` equals or contains root URL. JWKS and `/.well-known/openid-configuration` fetched with `ProxyConfiguration.newHttpClient()`, 5 s timeouts, size cap (1 MiB), https required (http only with a system property for tests). Refresh hourly via `PeriodicWork`; on unknown `kid`, one refetch per provider per 60 s.
- **Rationale**: Core has no JWT library; bringing one adds a security-relevant dependency and bom work. The verified subset is small.
- **Alternatives**: nimbus-jose-jwt via an API plugin (not available to core).

## R8. Claim normalization and matching
- **Decision**: `ClaimMapping` per provider type implements the FR-019 table. GitHub Branch: `base_ref` if non-empty else `ref` stripped of `refs/heads/`, empty when `ref_type` is tag/other. GitLab: `ref` when `ref_type == branch`; `pipeline_source` `merge_request_event` → `pull_request`. PR-ness = event in {`pull_request`, `pull_request_target`, `merge_request_event`→`pull_request`}. Conditions: exact or glob (`*`, `?` only; compiled to anchored regex with quoting, no backtracking blow-up), empty ignored, Repository compared case-insensitively, others exact-case. PR runs match only if the rule's Event condition is non-wildcard and names a PR event; tag runs (empty Branch) never match a Branch condition including `*`.
- **Rationale**: Direct encoding of FR-019/020 and clarifications.

## R9. Reuse of live exchanged tokens (FR-027)
- **Decision**: In-memory `TokenReuseCache` keyed by (account uuid, rule id, scope hash, provider, repository, branch, run id), using `ConcurrentHashMap.compute` so concurrent callers for one key mint once. Reuse if ≥10 minutes left, else mint and replace. Lost on restart (harmless: a new token is minted; old ones still work).
- **Rationale**: Meets SC-007 without persistence or writes.

## R10. History, tester and secrecy (FR-032–034)
- **Decision**: `history.xml` ring buffer of 200, written only after signature verified against a registered provider; writes are asynchronous and batched, one lock per account. Entries store raw ID token; the view hides it while `exp` is in the future unless the viewer has Configure on the folder; the tester re-verifies an entry on the server (token never echoed to the client). Tester reuses the same code path with an `issue=false` flag.
- **Rationale**: Single code path guarantees tester equals real exchange.

## R11. Unauthenticated endpoint hardening (FR-024/025)
- **Decision**: `ExchangeEndpoint` is an `UnprotectedRootAction` at `/service-account-exchange`, POST JSON only, body limit 64 KiB, `@RequirePOST`, crumb-exempt via `CrumbExclusion`, no session creation. All failures return the same `403` body shape (`{"error":"…"}`) with generic text, except `no matching rule`, which is returned only after a verified token for an existing, enabled account (otherwise an identical generic 403 "no matching rule" is returned so existence is not revealed). Pre-signature failures only increment counters.
- **Rationale**: Matches the spec's non-oracle requirement.

## R12. Counters (FR-038)
- **Decision**: Core has no metrics dependency; add `Counters` (atomic) exposed read-only on the admin page and through a `jenkins.metrics`-style `ExtensionPoint`-free accessor so the Metrics plugin can poll via JMX MBean attributes. Failures logged at INFO/FINE with reason, never token text.

## R13. Configuration as code (FR-035)
- **Decision**: Providers and max lifetime are a `GlobalConfiguration` with `@DataBoundSetter`s (JCasC works via the standard describable mechanism). Per-folder accounts are exposed as a `Describable`-style model with `@DataBoundConstructor`s plus a `ServiceAccountsConfigurer` helper (`apply(Item, List<ServiceAccount>)`) that JCasC folder configuration from the plugin can call; no hard dependency.
- **Alternatives**: Wait for plugin integration (violates FR-035 at release).

## R14. Build attribution (FR-030)
- **Decision**: Add `ServiceAccountCause extends Cause` (account id; for exchanged tokens also provider, repository, branch, workflow, run id). Emit it wherever the code currently creates `Cause.UserIdCause` from the current authentication (`ParameterizedJobMixIn`, `BuildCommand`, `AbstractProject`/`Job` build endpoints) when the authentication is a `ServiceAccountAuthentication`. Builds run under existing build authorization.
- **Task check**: enumerate every `new Cause.UserIdCause()` call site and cover each with a test.

## R15. Limits and defaults
Maximum lifetime default 12 h (15 min–24 h) in global config; rule lifetime default 1 h, min 15 min; static token max 90 days; reuse threshold fixed 10 min; history 200; skew 60 s.

## R16. Open decisions recorded (autonomous)
- Import helper reads a user's offered permissions with `ACL.hasPermission2(userAuth, p)` on the folder (excludes global ones, shows omissions).
- Providers appear under *Manage Jenkins → Workload identity providers*; admin account list and import under *Manage Jenkins → Service accounts*, both `ManagementLink`s requiring `Jenkins.ADMINISTER`.
- Folder Service accounts tab requires `Item.READ` to view and `Item.CONFIGURE` on the folder to mutate (FR-006).
- Localization: English `Messages.properties`/Jelly only; translations come via the existing translation flow.
