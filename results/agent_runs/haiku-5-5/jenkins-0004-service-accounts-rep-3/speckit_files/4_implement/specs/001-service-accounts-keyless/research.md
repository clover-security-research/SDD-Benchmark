# Research: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each decision below resolves a design unknown. Format: Decision, Rationale, Alternatives considered. Facts about the repository were checked against the source tree in this checkout (Jenkins core, `core/src/main/java`), not assumed.

## Repository facts that constrain the design

- **No folder model in core.** `ItemGroup` (`hudson/model/ItemGroup.java`) is the core abstraction. Folders come from the cloudbees-folder plugin, which implements it. No `Folder`/`AbstractFolder` class exists under `core/src/main`.
- **No credentials model in core.** `Credentials/View` comes from the credentials plugin. `OptionalPermissions` (`jenkins/telemetry/impl/OptionalPermissions.java`) already looks plugin permissions up by id.
- **No JWT or JOSE library in core.** Neither `core/pom.xml` nor `core/src/main` references nimbus, jjwt, auth0 or jose4j.
- **No Jackson in core main.** JSON is `net.sf.json` (`JSONObject`), already used by `ApiTokenStore`.
- **Bearer tokens are not handled.** `BasicHeaderProcessor` and `ApiTokenFilter` handle only HTTP Basic. Bearer support is new code.
- **Existing token machinery.** `jenkins/security/apitoken/ApiTokenStore` stores SHA-256 hashes in a versioned format (`HASH_VERSION`), with `Secret`, `SecureRandom`, and a `TOKEN_LENGTH_V2` value. `BasicHeaderApiTokenAuthenticator` authenticates Basic credentials for human users.
- **Authorization hook.** `AbstractItem.getACL()` (line 641) and `AuthorizationStrategy.getACL(AbstractItem)` (line 127) are the per-item entry points. `ACL.hasPermission2(Authentication, Permission)` is the decision method.
- **Proxy and timers.** `hudson.ProxyConfiguration.open(URL)` (line 311) gives proxied connections. `hudson.model.AsyncPeriodicWork` and `AperiodicWork` exist for background refresh.
- **CSRF exclusions.** `jenkins/security/ApiCrumbExclusion` is the established way to exempt API paths.
- **Build causes.** `hudson/model/Cause.java` has `UserIdCause`, which is the pattern for the new cause.
- **Run permissions.** `Run.ARTIFACTS`, `Run.REPLAY`, `Run.UPDATE`, `Run.DELETE` exist in `hudson/model/Run.java`. `Item.READ`, `DISCOVER`, `BUILD`, `CANCEL`, `WORKSPACE`, `CONFIGURE`, `CREATE`, `DELETE` exist in `hudson/model/Item.java`.
- **Java baseline.** CONTRIBUTING.md: JDK 21 or 25.

---

## R-1: Where scope enforcement hooks in (main unknown, spike before tasks)

**Decision**: Enforce scope in one decorator, `ServiceAccountAuthorizationDecorator`, which sits in front of the controller's configured `AuthorizationStrategy`. For a request whose `Authentication` is a `ServiceAccountAuthentication`, the decorator answers `hasPermission2` from the effective scope only: the scope's folder grants for the item's full name (or any ancestor folder), plus the Overall/Read grant on the root (A13). For any other `Authentication`, it delegates unchanged. The decorator is registered as the authorization strategy's wrapper, or through the controller's authorization-strategy setter (the exact hook is spike task T0).

**Rationale**: Every permission check in core goes through `ACL`. A decorator at the strategy level covers the UI, REST, CLI, and build triggers together (FR-031, FR-032). It leaves human users untouched (A17). It is the only design that makes "never any permission beyond scope" structural, not a matter of each endpoint remembering to check.

**Alternatives considered**:
- *Check scope in each REST/CLI endpoint.* Rejected: misses paths, and the spec requires every path (FR-031).
- *Create a real user per service account and grant it permissions in the admin's strategy.* Rejected: requires the admin's strategy to be editable by folder owners, and breaks FR-002 (no user in the security realm).
- *Rewrite `Jenkins.getACL()`.* Rejected: too broad; it changes every principal's path.

**Risk**: The spike must confirm that `getACL(AbstractItem)` is reached for every item check, including folder items from plugins. If some paths call `Item.hasPermission` through a cached ACL, the decorator must invalidate that cache on store change. T0 is blocking for US1 and US5.

---

## R-2: Scope is the only source of a service account's permissions

**Decision**: A service-account principal's permissions come from its scope and nothing else. Its authorities are a dedicated `ROLE_SERVICE_ACCOUNT` marker and never include the `authenticated` group. This keeps any grant the administrator made to "all authenticated users" from reaching service accounts. The admin's strategy is consulted only for the human-user and anonymous paths.

**Rationale**: FR-032 says a service-account request must never get a permission outside its scope, including global ones. In common strategies, `authenticated` is granted Overall/Read and sometimes more. Letting that apply would give every bot Overall/Read on its own terms.

**Alternatives considered**: Intersect the scope with the admin strategy's grants for the account id. Rejected: the account is unknown to the admin's strategy, so the intersection is always empty for matrix and project-based strategies.

---

## R-3: Exchange endpoint is unauthenticated and CSRF-exempt

**Decision**: `POST /service-accounts/exchange` is a `RootAction` method marked `@RequirePOST`. It reads a JSON body (`account`, `id_token`) and never consults `Authentication`. A `CrumbExclusion` (`ServiceAccountExchangeCrumbExclusion`, modeled on `ApiCrumbExclusion`) exempts exactly that path from the crumb check. The method returns JSON on success and on failure.

**Rationale**: A18 says the ID token is the credential and no session or security token is needed. A CI runner has no Jenkins cookie or crumb. Limiting the exemption to one path keeps the rest of the CSRF protection intact.

**Alternatives considered**:
- *Form POST with `application/x-www-form-urlencoded`.* Accepted as a fallback because Stapler parses it, but JSON is the documented form.
- *Reuse the `/api` path.* Rejected: `/api` already has its own exemption rules and no unauthenticated write.

**Security note**: The endpoint must answer cheaply on every failure (unknown account, bad issuer, bad signature). See R-9.

---

## R-4: ID token verification with JDK crypto only

**Decision**: `IdTokenVerifier` parses the compact JWS (three base64url parts). It requires `alg` = `RS256` and rejects everything else, including `none` and HS256 with a public key as secret. It finds the JWK by `kid`, rebuilds the RSA public key from `n` and `e` with `java.security.KeyFactory`, and verifies with `Signature.getInstance("SHA256withRSA")`. It then checks `iss` against a registered provider, `exp`, `nbf` (with 60 s leeway), and `aud` = the controller root URL (FR-024). JSON is parsed with `net.sf.json`, which core already uses. Base64 uses `java.util.Base64.getUrlDecoder()`.

**Rationale**: GitHub Actions and GitLab CI both sign with RS256 (the presets in FR-013). The verification is about 200 lines with JDK primitives. Adding nimbus-jose-jwt would add a dependency, which needs a license entry, a BOM entry, and a security-update path, for one algorithm.

**Alternatives considered**:
- *nimbus-jose-jwt.* Rejected for this release (dependency cost). Revisit if ES256 or other issuers are needed. The verifier is isolated, so the swap is local.
- *jjwt or auth0.* Same rejection reason, and both pull more transitive code.

**Risk**: Hand-written JWT code is a known pitfall. `IdTokenVerifierTest` must use known vectors: valid, bad signature, `alg=none`, `alg` changed to a different RS algorithm, expired, `nbf` in future, wrong `aud`, unknown `kid`, and a token signed by a key that is in the JWKS under a different `kid`.

---

## R-5: JWKS discovery, caching, refresh, and failure

**Decision**: For each provider, `IdentityProviderKeys` fetches `<issuer>/.well-known/openid-configuration`, reads `jwks_uri`, and requires its host to equal the issuer host (an SSRF guard, since the issuer is admin-configured but the response is remote). Fetches use `ProxyConfiguration.open`, with connect and read timeouts of 5 s and 10 s. Fetches happen (a) asynchronously when a provider is saved (FR-014), (b) hourly through `AsyncPeriodicWork` (FR-014), and (c) once on an unknown `kid`, rate-limited to one refresh per provider per 5 minutes (edge case "signing key rotation"). On a failed refresh, the last good keys stay in use (A15). A provider that has never been fetched refuses exchanges with the reason "keys not yet available" (edge case).

**Rationale**: Exchanges never wait on the network (SC-003). An outage at the IdP does not break working pipelines (A15). The rate limit on unknown-`kid` refresh stops an attacker from making Jenkins fetch the IdP on every request.

**Alternatives considered**: Fetch JWKS on every exchange. Rejected: violates SC-003 and turns IdP outages into pipeline outages.

---

## R-6: Opaque tokens with hashed server-side records, not self-contained JWTs

**Decision**: Static tokens and exchanged tokens are opaque random strings (`SecureRandom`, 32 bytes, hex or base64url), stored only as SHA-256 hashes (same approach as `ApiTokenStore`). Each use looks up the hash in an in-memory index and checks, on every request: account enabled and present; for exchanged tokens, the rule still exists and its provider is still registered; and the effective scope is the intersection of the account's current scope with the rule's current *Limit to* (FR-033, FR-034, A6).

Exchanged tokens are different from the reuse index. The token record stores account id, rule id, provider id, identity key, run id, expiry, and token hash. These records are persisted (see R-10) on mint only.

**Rationale**: A6 requires that scope and rule changes apply to live tokens, and SC-005 requires refusal within 5 s. A self-contained JWT would keep its claims until expiry (up to 12 h). A hashed lookup is O(1) and needs no I/O.

**Alternatives considered**:
- *Signed self-contained exchanged token (HMAC with a ConfidentialKey).* Rejected: cannot honor FR-034 or FR-033 without a lookup anyway, so the signature adds key management for no check saved.
- *Opaque token with no persistence.* Rejected: SC-006 requires surviving a controller restart at hour 3.

---

## R-7: Exchange history is in memory, bounded, and not persisted

**Decision**: `ExchangeHistory` keeps the last 200 attempts per account in a synchronized bounded deque. Each entry holds time, provider, result, matched rule or per-rule failure reasons, normalized claims, and the raw ID token (owners only, FR-037/038, A7). The history is not persisted.

**Rationale**: An unauthenticated endpoint writing to disk on every failure would let anyone drive I/O. The spec's debugging need is for recent attempts (SC-007).

**Deviation**: Lost on restart. Recorded in the plan's Deviations table.

**Alternatives considered**: Persist all history. Rejected for the DoS reason above. Persist only successes. Rejected: failures are what debugging needs.

---

## R-8: Reuse keying and concurrency

**Decision**: The reuse key is `(accountId, ruleId, providerId, repository, branch, environment, event, workflow, runId)`. Repository is lowercased for matching (A10). Minting for a key goes through a per-key lock (`ConcurrentHashMap.compute` on the reuse index). If a token with ≥10 min of life exists for the key, return it. Otherwise mint one, store it in the index, and persist it. A token with <10 min left is replaced, and the new token becomes the reuse target from then on (US6 scenario 3).

**Deviation from A5**: A5 excludes run id from the key. This plan includes it. The reason is FR-035 and SC-009: a token reused across runs would show the wrong run id on every build. Matrix jobs of one run still share one token, so SC-004 holds. Flagged for Security & Identity review.

**Rationale**: `compute` gives the at-most-one-per-key guarantee needed for SC-004 without a global lock.

**Alternatives considered**: Global lock per account. Rejected: serializes unrelated rules. Key without run id (A5 as written). Rejected for the audit reason above, but flagged so reviewers can overrule it.

---

## R-9: Rate and cost of the unauthenticated exchange

**Decision**: Failures are cheap: no history write to disk, no I/O on the request thread except an unknown-`kid` refresh (R-5, rate-limited), and the response size is fixed. Reject unauthenticated bodies over 16 KiB. Do not add a general rate limiter in this release; flag it as a follow-up with the Security team.

**Rationale**: The spec does not require rate limiting, and core has no established limiter to reuse. The above keeps the per-request cost bounded so an attack is limited to CPU for signature checks.

**Risk**: Signature checks are CPU-bound. Surface this in the Security review.

---

## R-10: Persistence

**Decision**: One XML file, `$JENKINS_HOME/service-accounts.xml`, written through `XmlFile` and saved through a `Saveable` root object (`ServiceAccountStore`), using the same pattern as other core config. It holds accounts (scope, rules, disabled flag, static-token hashes and metadata), issued exchanged-token records (hash, account, rule, provider, identity key, expiry), and per-account audit entries (capped, see R-11). Expired exchanged-token records are pruned on load and on each mint. Writes are triggered by config changes and by mint events only, not by reads, failures, or checks.

XStream: if the new types need class-filter entries, add them to the existing allow list (`ClassFilterImpl` / `CustomClassFilter`). Tests must load a saved file (`ServiceAccountStoreTest`).

**Rationale**: Root-level storage keyed by account id is simpler than a folder property, and survives folder rename: an old id is refused until the owner updates it (edge case). It also keeps the store in one place for FR-043 (admin list across folders).

**Alternatives considered**:
- *Store accounts in each folder's config (folder property).* Rejected: requires the folder plugin, and a folder rename moves the data.
- *Database.* Rejected: core has none.

---

## R-11: Audit of changes

**Decision**: Changes by owners to accounts, rules, and tokens (who, what, when) are appended to a per-account audit list (capped at 500 entries, persisted with the store) and logged at INFO through `java.util.logging` (FR-042).

**Rationale**: FR-042 requires both. The cap keeps the file bounded.

**Alternatives considered**: Reuse the exchange history for audit. Rejected: that history is in memory and tied to exchanges.

---

## R-12: Build attribution, folder tab, metrics, admin page, import

- **Build cause (FR-035)**: `ServiceAccountCause extends Cause` records account id and, for exchanged tokens, provider, repository, branch, workflow, and run id. It is attached where a build is scheduled with a service-account `Authentication`. The exact attachment point (`ParameterizedJobMixIn` or the queue) is part of spike T0.
- **Folder tab (FR-041)**: `TransientActionFactory<ItemGroup>` adds `ServiceAccountsFolderAction` to every item group, so folder plugins get the tab without changes.
- **Metrics (FR-045)**: `ServiceAccountMetrics` holds `LongAdder` counters for exchanges (provider × result), active accounts (gauge), and token authentications (static or exchanged). Exposed on the admin page and the root action JSON. No new metrics dependency.
- **Admin page (FR-043)**: `ServiceAccountsRootAction` lists all accounts from all folders, guarded by `Jenkins.ADMINISTER`.
- **Import (FR-044, A4)**: copies a user's permissions in a folder into a proposed scope. Never modifies the user.
- **Save-time permission check (FR-006, A8)**: each grant folder and each *Limit to* folder is checked with `folder.hasPermission(p)` for the saver. Permissions missing from the saver are listed. Credentials/View is offered only if `Permission.fromId(...)` finds the credentials permission (optional, R-12 with `OptionalPermissions`).

---

## Spike T0 results (recorded during implementation)

Checked against this checkout (`core/src/main/java`). These answers replace the open questions in R-1 and R-12.

- **R-1 hook point.** `AuthorizationStrategy` is not wrapped. `Jenkins.authorizationStrategy` is assigned in several places (`setAuthorizationStrategy`, `disableSecurity`, `load`, and the XStream read path), and the security form reads `getAuthorizationStrategy()` for its descriptor, so a wrapping strategy would change the configuration UI. Instead, the ACL that each check reaches is wrapped at the three places that return it: `Jenkins.getACL()` (root, `null` item name), `AbstractItem.getACL()`, and `Job.getACL()` (both pass `getFullName()`). `ServiceAccountAuthorizationDecorator.wrap(...)` returns an `ACL` that decides service-account requests from the scope and delegates every other `Authentication` unchanged.
- **R-1 bypasses.** `ACL.hasCreatePermission2` defaults to `true`, so the wrapper overrides both `ItemGroup` and `ViewGroup` variants. A plugin that overrides `getACL()` on its own item class without calling `super` or the strategy is not covered by this change. The folder plugin (outside this repository) must be checked before the feature ships.
- **R-12 build cause.** `ParameterizedJobMixIn.getBuildCause(...)` is the single point for web and API builds. It returns a `ServiceAccountCause` when the current `Authentication` is a `ServiceAccountAuthentication`. Builds scheduled by plugins or by delayed parameter builds (`ParametersDefinitionProperty`) keep their existing `UserIdCause`.
- **Bearer.** `BasicHeaderAuthenticator.authenticateBearer` is a new hook that returns `null` by default. `BasicHeaderProcessor` dispatches a `Bearer` header to it. A Bearer token that no authenticator recognizes passes through unauthenticated, as before this change. The contract's 401 for unknown Bearer tokens is therefore not met: the request is anonymous, and the usual anonymous refusal applies.
- **Filter order.** `SecurityRealm` builds one `BasicHeaderProcessor`, and it tries the `BasicHeaderAuthenticator` extensions in ordinal order. `ApiTokenFilter` is not in that chain. `ServiceAccountTokenAuthenticator` has `@Extension(ordinal = 1000)`, so service-account tokens are tried first. `ServiceAccountTokenFilter` is a processor limited to that authenticator; it is not registered in the chain.
- **XStream (R-10).** Classes are allowed through a `CustomClassFilter` extension for the package (`ServiceAccountClassFilter`), so `ClassFilterImpl` and its whitelist are unchanged. Timestamps are stored as epoch milliseconds, so `java.time` types are not needed.
- **Human-user conflict (T086).** `User.getOrCreateById(...)` returns `null` when `create` is requested for an id that is a service account id. No other human-user behavior changes.
- **Anonymous exchange.** Stapler refuses anonymous requests to root URLs unless the root action is an `UnprotectedRootAction` (`Jenkins.getTarget()` and `isSubjectToMandatoryReadPermissionCheck`). `ServiceAccountsRootAction` implements it, and its administrative methods check `Jenkins.ADMINISTER` themselves.
- **Key refresh on unknown kid.** The refresh runs in the background (plan constraint: no network on a request thread). The first exchange after a key rotation therefore returns `KEYS_UNAVAILABLE`, and a later exchange succeeds once the refresh has finished. This differs from R-5's wording, which reads as a synchronous refresh.
- **Reuse index after restart.** Records loaded from disk have no token value (only the hash is stored), so the first exchange after a restart for a key mints a new token. Tokens minted before the restart keep working until they expire.

## Summary of open items carried into tasks

1. **T0 spike (blocking)**: confirm R-1 hook point and R-12 build-cause attachment point, and whether any path bypasses `getACL(AbstractItem)`.
2. **Security & Identity review**: A6, A7, and the R-8 deviation from A5.
3. **Follow-up outside this repo**: JCasC binding for FR-046 (see the Deviations table in plan.md).
4. **Follow-up**: general rate limiting for the exchange endpoint (R-9).
