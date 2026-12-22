# Research: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-13 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

Nobody was available for clarification. Each decision below was made from the specification, the PRD decisions already recorded in the spec (D1–D9), and the existing Jenkins core code base (version `2.591-SNAPSHOT`, Java 21, Stapler/Jelly, Spring Security 6, XStream persistence). Every *NEEDS CLARIFICATION* from the Technical Context has been resolved here.

---

## R1. Where the feature lives: Jenkins core vs. a plugin

- **Decision**: Implement in **Jenkins core** (`core` module), in new packages `jenkins.security.serviceaccounts` and `jenkins.security.serviceaccounts.oidc`, plus small, targeted hooks in existing core classes (ACL resolution, `BasicHeaderProcessor`, `SecurityRealm.commonFilters()`, `ParameterizedJobMixIn`/`ParametersDefinitionProperty` build causes). All new types are `@Restricted(NoExternalUse.class)` unless an extension point is intentionally offered.
- **Rationale**: The user input says to build it in this repository with its existing structure. Several requirements can only be met in core: Bearer authentication in the shared filter chain (FR-018, FR-035), the "authorization strategy MUST NOT grant service accounts additional permissions" rule (FR-012), reserved ids against any security realm (FR-004), and "ship enabled" (FR-051).
- **Alternatives considered**: A separate plugin (rejected: can't override ACL resolution for core objects or reserve ids against every realm; the user asked for an in-repo build). Depending on the CloudBees Folders plugin (rejected: core cannot depend on plugins; see R2).

## R2. What a "folder" is when core has no Folder class

- **Decision**: A *folder* is any `hudson.model.AbstractItem` that is a `TopLevelItem` **and** an `ItemGroup`, is not a `hudson.model.Job`, and is not the `Jenkins` root. The CloudBees Folders plugin's `AbstractFolder` (folders, organization folders, multibranch projects) qualifies, and so does `org.jvnet.hudson.test.MockFolder` from `jenkins-test-harness`, so core functional tests can exercise the feature without the plugin. The helper is `ServiceAccountFolders.isFolder(Item)`.
- **Rationale**: Core already knows how to treat such items generically (`ItemGroup`, `DirectlyModifiableTopLevelItemGroup`, `ItemListener.onLocationChanged`). Excluding `Job` keeps matrix projects (which are `ItemGroup`s too) out.
- **Alternatives considered**: `instanceof DirectlyModifiableTopLevelItemGroup` only (rejected: not every computed folder implements it, so it's too narrow). Adding a core `Folder` type (rejected: out of scope and duplicates the plugin).

## R3. Persistence layout and hot-path state

- **Decision**: A new singleton `ServiceAccountStore` (`@Extension`, loaded at `InitMilestone.JOB_CONFIG_ADAPTED`) keeps **all accounts in memory** (`ConcurrentHashMap<String id, ServiceAccount>` plus an index by account UUID and by static-token hash). Each account is persisted under `$JENKINS_HOME/service-accounts/<account-uuid>/`:
  - `config.xml`: account definition (scope, rules, enabled, revocation instant, static-token hashes via an embedded `ApiTokenStore`, version)
  - `token-stats.xml`: static-token usage, written periodically
  - `exchange-history.xml`: last 200 exchange attempts, written asynchronously
  - `changes.xml`: change history (bounded to 500 entries)

  All files use `XmlFile` + `Jenkins.XSTREAM2` with `AtomicFileWriter`, like other core configuration.
- **Rationale**: FR-036/SC-008 require token checks to read memory only. A central directory keyed by an immutable UUID keeps ids stable across folder rename/move (Edge Cases). It also doesn't depend on how the folder implementation stores its own config, and the UUID gives deleted-then-recreated accounts a distinct identity (US5-6).
- **Alternatives considered**:
  - Storing accounts as a folder property inside the folder's `config.xml`. Rejected: core can't add properties to plugin folders, and folder saves would rewrite token data.
  - Storing everything on the `User` record (`users/<hash>/config.xml`). Rejected: `User` objects load lazily and can be evicted. The user record also lives in realm-managed space.

## R4. Representation as a "distinct kind of user record" (FR-002, FR-003, FR-004)

- **Decision**: On creation, the store also creates a `hudson.model.User` record with id `<folder>/<name>` and a non-configurable marker `ServiceAccountUserProperty`, which holds only the account UUID. Its descriptor is hidden (`isEnabled()` false on the user config page). The user record has no `HudsonPrivateSecurityRealm.Details`, so it has no password and is never listed or loaded by the built-in realm. It is deleted with the account. Builds, the People directory and `User.getById` can identify it with `ServiceAccountUserProperty.isServiceAccount(User)`.
- **Reservation** (D8):
  1. Creation fails if `User.getById(id, false)` exists without the marker.
  2. A new filter, `ServiceAccountIdentityGuardFilter`, is added to `SecurityRealm.commonFilters()`. That method is `protected final` and is used by the default chain and by most realm-specific chains. The filter rejects with 401 and clears the context for any request whose authentication is **not** a `ServiceAccountAuthentication` but whose name is the id of an existing service account, including session-restored authentications.
  3. `HudsonPrivateSecurityRealm` sign-up and `User` rename refuse reserved ids.
- **Rationale**: This reuses existing user infrastructure (build cause user links, `User.current()`, the People page) without giving the identity a password or realm presence.
- **Alternatives considered**: A completely separate identity with no `User` record (rejected: `User.get2(auth)` would auto-create an unmarked record on first use, and that's exactly the collision D8 forbids). Subclassing `User` (rejected: its constructors are private and XStream-persisted).

## R5. Authorization: making the scope the *only* source of permissions (FR-012, FR-013, FR-015)

- **Decision**: Use a layered approach:
  1. **Decorate ACL resolution in core.** Add a single static `ServiceAccountACL.wrap(ACL base, AccessControlled target)`, applied where core resolves ACLs from the authorization strategy: `Jenkins.getACL()`, `AbstractItem.getACL()`, `Job.getACL()`, `View.getACL()`, `Node.getACL()`, `IComputer`/`Computer`, `Cloud.getACL()` and `User.getACL()`. For a `ServiceAccountAuthentication`, the wrapper ignores `base` entirely:
     - **Items, and views owned by an item group**: grants if the item's full name equals, or is below, a grant folder in the **effective scope**, and the permission is in the grant or implied by one of its permissions (walk `Permission.impliedBy`).
     - **Jenkins root**: only `Jenkins.READ` (Overall/Read).
     - **Nodes, computers, clouds and users**: deny.
     - **Item creation**: `hasCreatePermission2` follows the same rule with `Item.CREATE` on the folder.

     For every other authentication, the wrapper delegates unchanged (FR-051).
  2. **Fail closed in the `ACL` base class.** `ACL.checkPermission`, `hasPermission`, `checkAnyPermission` and `hasAnyPermission` are `final` and use the current authentication. When that authentication is a `ServiceAccountAuthentication` and the ACL instance is not a service-account-aware wrapper, they deny everything except `Jenkins.READ`. This covers plugin `AccessControlled` objects whose `getACL()` goes straight to the strategy.
  3. **No authorities.** `ServiceAccountAuthentication.getAuthorities()` returns an empty list (not even `authenticated`). Any strategy reached through an unforeseen path (`acl.hasPermission2(auth, p)` called directly on an undecorated ACL) then sees a principal with no groups.
  4. **Management guard.** `ServiceAccountPermissions.checkCanManage(folder)` refuses when the current authentication is a service account, whatever its scope. It is used by every mutating endpoint for accounts, tokens, rules and revocation, and by provider configuration (FR-015/D7).
- **Effective scope**: For static tokens, the account's current scope. For exchanged tokens: token scope ∩ current account scope ∩ current rule *Limit to* (if any). It is computed per check from in-memory state, with a cheap memoized snapshot per account version. The exact rule is in data-model.md §6, step 7. *Limit to* grants may name a folder at or below a scope grant's folder (needed for US4's `team-payments/pr-checks`).
- **Rationale**: The 8 core resolution sites cover every core-defined `AccessControlled`, and `ACL.checkPermission` is the path almost all plugin code uses. Wrapping `Jenkins.getAuthorizationStrategy()` itself was rejected because plugins use `instanceof` on it.
- **Alternatives considered**:
  - A custom `AuthorizationStrategy`. Rejected: replaces the admin's strategy and breaks FR-051.
  - Relying on strategies to grant nothing to unknown SIDs. Rejected: matrix-auth grants the implicit `authenticated` group.
- **Residual risk (documented)**: Plugin code that calls `strategy.getACL(x).hasPermission2(saAuth, p)` directly with a service-account authentication would see "no authorities". Tests assert that core's `MockAuthorizationStrategy` grants such a principal nothing.

## R6. HTTP authentication: Basic and Bearer (FR-018, FR-035)

- **Decision**:
  - **Basic**: Add `ServiceAccountBasicHeaderAuthenticator extends BasicHeaderAuthenticator` with `@Extension(ordinal = 1000)` so it runs before `BasicHeaderApiTokenAuthenticator` and the real-password authenticator. If the user name is a service-account id, it validates the password as a static token or `jsa_` exchanged token. On failure it returns a **definitive failure** (it throws `BadCredentialsException`) so other authenticators never try the realm with that id.
  - **Bearer**: Extend `BasicHeaderProcessor.doFilter` to also handle `Authorization: Bearer <token>`. Bearer tokens are resolved only by the service-account authenticator: `jsa_` exchanged tokens, or static tokens looked up by SHA-256 hash in the store's in-memory index. Anything else gets the existing `fail()` path, a 401. Today, Bearer headers on Jenkins are ignored by core. Plugins that read Bearer themselves run as `PluginServletFilter`s *after* `HudsonFilter`. Core only claims Bearer values that start with `jsa_` or match a service-account static-token hash, and passes others through untouched. Unknown Bearer values therefore keep today's behavior.
  - CLI over HTTP (`/cli`) and WebSocket (`/cli/ws`) pass through the same filter chain, and the CLI client already supports `-auth id:token` and `-bearer TOKEN`, so no CLI changes are needed.
- **Rationale**: This reuses the single place every realm's chain already processes the `Authorization` header (R4 explains coverage of custom chains). It also gives no session: `BasicHeaderProcessor.success` doesn't create sessions, and `HttpSessionSecurityContextRepository.setAllowSessionCreation(false)` is already set.
- **Alternatives considered**: A new standalone filter added via `PluginServletFilter`. Rejected: it runs after `HudsonFilter`, after anonymous authentication has been decided.

## R7. Static tokens (FR-016, FR-017, FR-019)

- **Decision**:
  - Each account embeds its own `jenkins.security.apitoken.ApiTokenStore`, which already supports names, `LocalDate` expiration, SHA-256 hashing, constant-time `MessageDigest.isEqual`, and the `11`+hex format of user API tokens.
  - Expiry is enforced at 1–90 days at creation, and `null` expiry is rejected.
  - The legacy token path is never used.
  - Usage statistics (last use, count) are kept in an in-memory `ConcurrentHashMap` and flushed by an `AsyncPeriodicWork` every 5 minutes and on shutdown (`@Terminator`) to `token-stats.xml`.
  - A static token presented via Bearer is found through a `Map<hashHex, accountUuid>` index rebuilt on load and on every token add or revoke.
- **Rationale**: FR-016 requires the same format and hashing as user API tokens.
- **Alternatives considered**: `ApiTokenStats` as is (rejected: it saves on every use, which violates FR-019).

## R8. Exchanged token format (FR-034, FR-036)

- **Decision**:
  - The format is `jsa_<base64url(payload-json)>.<base64url(HMAC-SHA256(key, "jsa_" + payload))>`.
  - The key comes from a new `HMACConfidentialKey(ServiceAccountTokenCodec.class, "signing", 32)`. `ConfidentialStore` persists it under `secrets/`, so it survives restarts and isn't in `config.xml`.
  - The payload (compact field names, see the data model) carries: version, account id and **account UUID**, rule UUID and revision, effective scope as grant UUIDs plus permission ids, provider UUID, repository, branch, event, workflow, run id, issued-at and expiry (epoch ms), and a random `jti`.
  - Verification: parse → recompute the MAC → constant-time comparison → expiry → per-request state checks (R5, data model §Validation).
  - Bodies over 8 KB are rejected before the MAC is computed.
- **Rationale**: This gives self-contained, restart-safe tokens with a scanner-friendly `jsa_` prefix. HMAC is symmetric because the controller is both issuer and verifier. Grant UUIDs instead of folder names keep tokens valid across folder renames.
- **Alternatives considered**: A JWT signed with `RSADigitalSignatureConfidentialKey` (rejected: slower, and the payload would be readable as a "JWT" by other systems, inviting misuse). Opaque random tokens stored server-side (rejected: they don't survive restart without disk I/O on the hot path, which violates SC-008/SC-009).

## R9. Verifying provider ID tokens without a new dependency (FR-032)

- **Decision**: Write a small, strict in-house verifier, `oidc.IdTokenVerifier`, using JDK 21 `java.security`. Core has no JOSE library.
  - Compact JWS only, 3 parts, total length ≤ 16 KB.
  - Header `alg` must be in the allowlist `RS256 RS384 RS512 PS256 PS384 PS512 ES256 ES384 ES512` **and** compatible with the selected JWK's `kty`/`crv`, and with its `alg` if the JWK declares one. `none`, `HS*` and anything else are rejected.
  - The headers `jku`, `x5u`, `jwk` and `x5c` are ignored, never fetched. A `crit` header is rejected.
  - Keys come only from the provider's cached JWKS, selected by `kid`. If there's no `kid`, every key of a compatible type is tried.
  - ECDSA signatures are converted from JOSE raw `R||S` to DER. PS* uses `RSASSA-PSS` with `PSSParameterSpec`.
  - RSA keys must be at least 2048 bits.
  - Header and payload are parsed with `net.sf.json` (json-lib, already in core). Every claim the feature reads is **type-checked**: `iss`, `repository`, … must be strings; `aud` a string or an array of strings; `exp`, `nbf` and `iat` integral numbers. Anything else fails verification, which neutralizes json-lib's lenient coercions and duplicate-key accumulation.
  - Time checks use an injectable `java.time.Clock` with 60 s skew.
  - `aud` must equal, or (if an array) contain, the configured root URL from `JenkinsLocationConfiguration.get().getUrl()`, **never** `getRootUrlFromRequest()`. A single trailing `/` is ignored on both sides.
  - Under `FIPS140.useCompliantAlgorithms()`, only algorithms available in the FIPS provider are allowed. RS*, PS* and ES* are all FIPS-approved.
- **Rationale**: This avoids adding a large third-party dependency to `core/pom.xml` and the `bom`, with its license and maintenance review. It also keeps the trust surface to what GitHub (RS256) and GitLab (RS256) actually use.
- **Alternatives considered**: `com.nimbusds:nimbus-jose-jwt` (rejected for core: new transitive dependencies, and it supports far more than needed). Jackson for parsing (rejected: not a core dependency).

## R10. Provider discovery, key caching and refresh (FR-020–FR-023, D9)

- **Decision**:
  - **Configuration**: `WorkloadIdentityConfiguration` is a `GlobalConfiguration` in `GlobalConfigurationCategory.Security`, `@Symbol("workloadIdentity")`. It is shown on *Manage Jenkins » Security* as "Workload identity providers" and requires `Jenkins.ADMINISTER`. It holds a list of `WorkloadIdentityProvider` (UUID, display name, issuer URL, type) and `maxTokenLifetimeMinutes` (15–1440, default 720). Presets are offered as buttons that add a pre-filled entry.
  - **Fetching**: Uses `ProxyConfiguration.newHttpClient()` and `newHttpRequestBuilder(uri)`, so the controller proxy and `User-Agent` decorators apply. Connect and read timeouts are 10 s; responses are capped at 1 MB. The client fetches `<issuer>/.well-known/openid-configuration`, requires its `issuer` to equal the configured issuer exactly, and requires `jwks_uri` to be `https`. It then fetches the JWKS.
  - **On save**: Fetches synchronously in `configure()`. Errors are raised as `FormException` with the issuer, so they're shown on save. A *Test connection* `doTestConnection` validation button is also offered.
  - **Hourly**: `WorkloadIdentityKeyRefresher extends AsyncPeriodicWork` (recurrence 1 h). On failure it keeps the last good `JwkSet` and sets `lastRefreshError`. `WorkloadIdentityKeyRefreshMonitor` (`AdministrativeMonitor`) shows a warning to administrators.
  - **Unknown `kid`**: A per-provider `AtomicLong lastOnDemandRefresh`, with a compare-and-set, allows at most one on-demand refresh per 60 s. Concurrent requests during a refresh wait on the same `CompletableFuture`, with a 10 s timeout. Otherwise the exchange fails with "unknown signing key".
  - **Issuer URLs**: `https` only, unique after normalization (no trailing slash, lower-case host). A package-private, non-final static `ALLOW_INSECURE_ISSUER_FOR_TESTS` (not a system property) lets functional tests serve an issuer from the `JenkinsRule` over `http`.
- **Rationale**: Follows core patterns (`UpdateSite` fetching, `AdministrativeMonitor`, `AsyncPeriodicWork`) and meets D9 abuse resistance.
- **Alternatives considered**: Refreshing on every unknown `kid` (rejected: it's a DoS vector per D9). Storing JWKS in `config.xml` (rejected: unnecessary; refetch at startup, in the background, before exchanges are accepted. Until then, the exchange returns 503 "provider keys not yet available").

## R11. Claim normalization and rule matching (FR-025–FR-030, D4, D5)

- **Decision**: Per provider type, the claims normalize as follows (`ProviderType` enum with `normalize(JSONObject claims)`).
  - **GitHub Actions**:
    - Repository = `repository`.
    - Event = `event_name`, with `pull_request` and `pull_request_target` mapped to `pull_request`.
    - Branch = `base_ref` for PR events, otherwise `ref` minus `refs/heads/`. It's empty for other refs.
    - Environment = `environment`.
    - Workflow = the `workflow_ref` path part: strip the leading `<repository>/`, then strip from the last `@`.
    - Run = `run_id` + `:` + `run_attempt`.
  - **GitLab CI**:
    - Repository = `project_path`.
    - Branch = `ref` if `ref_type == "branch"`, otherwise empty.
    - Event = `pipeline_source`, with `merge_request_event` and `external_pull_request_event` mapped to `pull_request`.
    - Environment = `environment`.
    - Workflow = `ci_config_ref_uri`: the part after the first `//`, cut at the last `@`.
    - Run = `pipeline_id`.

  **Matching**:
  - Rules are evaluated in order, and the first full match wins.
  - The provider must be in the rule's provider list. If it isn't, the reason is "provider not trusted by this rule".
  - A PR event requires the rule's Event condition to be exactly the literal `pull_request`. Otherwise the reason is "pull-request event requires a rule that selects pull requests".
  - Every non-empty condition must match. A missing claim never matches.
  - Reasons record the first failing condition with expected vs. actual.

  **Globs** (`TrustGlob`) compile once to a `java.util.regex.Pattern`. Literal segments are `Pattern.quote`d, `**` becomes `.*` and `*` becomes `[^/]*`. Matching is case-sensitive and full-match. Patterns are capped at 256 chars.

  **Repository** conditions made up only of wildcards and `/` (`*`, `**`, `*/*`, `**/**`) are refused at save. This extends the spec's bare `*`/`**` rule to equivalent "trust everything" forms.
- **Rationale**:
  - Including `run_attempt` in Run means a GitHub re-run attempt gets its own token, while matrix jobs (same attempt) still share one (S6).
  - Requiring the literal `pull_request` is the simplest reading of FR-028 "a literal value".
- **Alternatives considered**: Using `java.nio.file` glob syntax (rejected: different semantics for `**`, `{}`, `[]`). Allowing `pull_*` (rejected: it isn't a literal).

## R12. Token reuse, active tokens, revocation (FR-033, FR-037, FR-038, D1, D6)

- **Decision**:
  - **Reuse**: Per account, keep an in-memory `ConcurrentHashMap<ReuseKey, IssuedToken>`. `ReuseKey` = (rule UUID, rule revision, provider UUID, repository, branch, event, workflow, run). Use `compute()` so 256 concurrent exchanges from one run produce exactly one mint. If the entry has less than 10 min left, a new token is minted.
  - **Active tokens**: The same map, with expired entries pruned on access and by the periodic job, is the "Active tokens" panel source. It shows metadata only.
  - **Revoke active tokens**: Sets `exchangedTokensValidAfter = now`, persisted in `config.xml`, and clears the map. A token is valid only if `iat > exchangedTokensValidAfter`, using millisecond resolution. Disabling the account also sets it (US5-5).
  - Deleting a rule, changing a rule's *Limit to*, or removing a provider affects live tokens through the per-request checks. A rule **edit** increments its revision, so later exchanges don't reuse a token minted under the old conditions. Tokens already issued under the rule stay valid while the rule exists; the current *Limit to* still applies.
- **Rationale**: Meets D1 and D6 with no disk access per request.
- **Alternatives considered**: Revoking on every rule edit (rejected: the spec only demands deletion; owners can use *Revoke active tokens*).

## R13. Exchange endpoint (FR-031, FR-045, Edge cases)

- **Decision**:
  - **Endpoint**: `ServiceAccountsRootAction implements UnprotectedRootAction`, URL name `service-accounts`. It exposes only `doExchange` (`@POST`) at `/service-accounts/exchange`; every other path returns 404.
  - **CSRF**: `ServiceAccountExchangeCrumbExclusion extends CrumbExclusion` exempts exactly that path from crumbs. No session is created (`request.getSession(false)` is never upgraded).
  - **Request**: The body is read with a 64 KB cap and `Content-Type: application/json`. Malformed input returns 400 with nothing recorded.
  - **Responses**: Errors return a generic JSON body `{"error": "<category>"}`, using the categories in [contracts/exchange-api.md](contracts/exchange-api.md). Unknown and disabled accounts share `account_not_found_or_not_exchangeable` (404). Per-rule detail goes only to history.
  - **Order of checks**: body → root URL configured → JWT structure → `iss` registered → keys → signature → time → audience → account exists and is enabled → rules. Pre-account failures are logged at `FINE` only (FR-041).
  - **Timing**: To reduce enumeration by timing, rule evaluation happens only after full token verification, so unknown and disabled accounts look identical to the caller.
- **Alternatives considered**: Exposing the endpoint as a `@WebMethod` on `Jenkins` (rejected: needs root-level CSRF special-casing; a root action is the standard pattern, as with `CLIAction`).

## R14. Exchange history, re-test and rule tester (FR-040–FR-043, D3)

- **Decision**:
  - **Entries**: Each `ExchangeHistoryEntry` stores the time, provider UUID and name, result, matched rule, per-rule reasons, normalized claims, raw claims as a `Map<String,String>` (JSON-serialized values, each capped at 2 KB) and the decoded header JSON. It does **not** store the signature segment or the compact token.
  - **Bounding and coalescing**: Entries live in a bounded `ArrayDeque` of 200. Failures with the same (provider, repository, run, reason) within the last 200 entries increment `count` and `lastSeen` instead of appending.
  - **Persistence**: Debounced. Dirty accounts are saved by a single scheduled task on `jenkins.util.Timer` at most every 10 s, and on shutdown.
  - **Re-test**: Runs the stored normalized claims through the same `RuleEvaluator` (no signature or time checks), as D3 allows.
  - **Rule tester** (`doTestRule`, `@POST`, `Item.READ`): Runs the full `IdTokenVerifier` and `RuleEvaluator`, returns the result, and never mints a token, records an active token, or writes history or logs above `FINE`.
- **Rationale**: Meets FR-041's no-disk-write-on-the-request-path rule and SC-011.
- **Alternatives considered**: Storing the header and payload base64 segments (rejected: the payload segment plus header recombined with a guessed signature is still not replayable, but storing decoded JSON removes any doubt and is easier to display).

## R15. Build attribution (FR-039)

- **Decision**: Add `ServiceAccountCause extends Cause.UserIdCause`. It stores the account id (as the user id), the token kind, the static token name, or the provider name, repository, branch, workflow and run id. It's created by a factory `ServiceAccountCause.forCurrentAuthentication()` that returns `null` for non-service-account authentications. It's wired into the two core sites that create `new Cause.UserIdCause()`: `ParameterizedJobMixIn` (around line 292) and `ParametersDefinitionProperty` (line 184). The description uses `Messages.ServiceAccountCause_ShortDescription_static` and `_exchanged`, with localized templates.
- **Rationale**: Subclassing keeps compatibility with plugins and `QueueItemAuthenticator`s that look for `UserIdCause`. Builds keep running under the existing build-authorization config.
- **Alternatives considered**: A new `Cause` unrelated to `UserIdCause` (rejected: it breaks existing "started by user" filters and the authorize-project plugin).

## R16. Folder lifecycle (FR-009, Edge cases)

- **Decision**: `ServiceAccountItemListener extends ItemListener`:
  - **`onLocationChanged(item, old, new)`**: For every account, rewrite the prefix of every scope grant and every rule *Limit to* grant whose folder full name equals `old` or starts with `old + "/"`. The owning folder (`scope[0]`) follows automatically. This is idempotent for repeated child notifications. It saves the affected accounts.
  - **`onDeleted(item)`**: Delete accounts whose owning folder is the item or below it. Remove grants on that subtree from other accounts, and record a change-history entry.
  - **Pending CasC definitions**: If a CasC definition references a folder that doesn't exist yet, it stays pending and materializes in `onCreated`/`onLoaded`.
- **Rationale**: Grants are by name. Removing them on delete stops a recreated folder from inheriting them.

## R17. Configuration as code (FR-048)

- **Decision**: JCasC is a plugin, so core only makes the model **JCasC-compatible**, through `@DataBoundConstructor`/`@DataBoundSetter`, `@Symbol` and getters. Two configurations are involved:
  - **`WorkloadIdentityConfiguration`** (`security:` → `workloadIdentity`) holds the providers and the maximum lifetime.
  - **`ServiceAccountsConfiguration`** is a `GlobalConfiguration` with **no config page**, in category `Unclassified`, `@Symbol("serviceAccounts")`, with an `accounts` list of `ServiceAccountDefinition`. It never has token values.

  **Apply semantics**: Declared accounts (keyed by `folder` + `name`) are created or updated, and their rules are matched by name so rule UUIDs are kept. Accounts that aren't declared are left untouched. Static tokens and history are kept.

  **Validation**: The same validation runs (offered permissions only, names, globs, *Limit to* subset, lifetime). Invalid permissions make the setter throw `IllegalArgumentException`, which JCasC reports as an error. The saver check applies only when the current authentication is not `ACL.SYSTEM2`.
- **Rationale**: This is the standard way core features are exposed to JCasC (for example `ResourceDomainConfiguration` and `ApiTokenPropertyConfiguration`).
- **Alternatives considered**: Shipping a JCasC configurator in core (rejected: no dependency on that plugin).

## R18. Observability (FR-049, FR-050)

- **Decision**:
  - **Authentication event**: Each successful service-account authentication fires `SecurityListener.fireAuthenticated2(UserDetails)` with a synthetic `UserDetails` (no password, no authorities). It is rate-limited per token to one event per minute to avoid listener storms at 4,000 calls/min, while still counting every authentication. Failures fire `fireFailedToAuthenticate`.
  - **Counters**: `ServiceAccountMetrics` is a singleton of `LongAdder` counters: exchanges by (provider, result), active accounts, and token authentications by type. They are `@ExportedBean`, readable at `/manage/serviceAccounts/api/json` by administrators, so the Metrics/Prometheus plugins can consume them.
  - **Change log**: Changes are logged at `INFO` on logger `jenkins.security.serviceaccounts.ServiceAccountChanges`, with who, what and when, and appended to `changes.xml`.
- **Rationale**: Core has no metrics library; exported counters are the core-native way.

## R19. UI (Jelly, existing design library)

- **Decision**: Use Jelly views under `core/src/main/resources/jenkins/security/serviceaccounts/...` with core `l:`, `f:` and `t:` tags, the existing "app bar" and "table" design patterns, and the token "copy once" pattern from `ApiTokenProperty`. Small behavior goes in `war/src/main/js/pages/service-accounts/*.js`, bundled by webpack, with no inline scripts because of CSP.
  - The folder tab is a `TransientActionFactory<AbstractItem>` that returns `ServiceAccountsFolderAction` (URL `service-accounts`, icon `symbol-key`) for folders, visible with `Item.READ`.
  - Admin views: `ServiceAccountsManagementLink` (`ManagementLink`, category `SECURITY`, URL `serviceAccounts`) holds the global list and *Import from user*.
  - The Repository-format hint (FR-027) is static text driven by the selected providers' types (`ProviderType.getRepositoryFormatHint()`).
  - Concurrency (Edge case) is handled by a hidden `version` field. A mismatch returns 409 and the message "account changed, reload".
- **Rationale**: Matches current core UI conventions and the CSP work (no inline JS).
