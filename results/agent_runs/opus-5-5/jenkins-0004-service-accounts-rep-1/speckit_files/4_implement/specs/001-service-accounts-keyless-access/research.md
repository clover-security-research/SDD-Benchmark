# Research: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available for clarification. Each item below records a decision taken from the spec, the
PRD-derived assumptions in the spec, and the code in this repository (Jenkins core 2.591, Java 21).
Codebase facts were checked against the sources cited.

---

## R-1 Where the feature lives

- **Decision**: Implement in Jenkins core, package `jenkins.security.serviceaccounts` (+ `auth`, `token`,
  `oidc`, `rules`, `exchange`), gated by the system property
  `jenkins.security.serviceaccounts.ServiceAccounts.enabled`.
- **Rationale**: The feature must change the Basic-header chain (`jenkins.security.BasicHeaderProcessor`),
  add a Bearer filter to `hudson.security.SecurityRealm#createFilterImpl`, bypass the authorization
  strategy for one kind of authentication, refuse legacy tokens on specific `User` records
  (`jenkins.security.BasicApiTokenHelper`), and change `User.impersonate2()`. None of that can be done
  safely from a plugin.
- **Alternatives considered**: A plugin wrapping the `AuthorizationStrategy` (breaks `instanceof` checks in
  plugins and the security UI; cannot reach the Basic chain); depending on cloudbees-folder from core
  (core must not depend on plugins).

## R-2 What a "folder" is, without depending on the Folders plugin

- **Decision**: Service accounts can be **owned** by any item that is both an `hudson.model.AbstractItem`
  and a `jenkins.model.DirectlyModifiableTopLevelItemGroup` (cloudbees-folder `Folder`, test harness
  `MockFolder`). **Grants** may target any item that is an `hudson.model.ItemGroup` (folders,
  multibranch projects, organization folders).
- **Rationale**: Matches user-created folders and excludes computed containers as owners, with no compile
  dependency on cloudbees-folder. The `test` module already has `cloudbees-folder` (`test/pom.xml`) for
  real-folder integration tests.
- **Alternatives considered**: `AbstractFolder` (plugin type, not visible to core); any `ItemGroup`
  (would allow accounts inside multibranch projects whose children are recomputed).

## R-3 Persistence and the hot path

- **Decision**: Each account is stored in its owning folder's directory:
  `<folder.getRootDir()>/service-accounts/<name>/config.xml` (definition, static token hashes, audit
  metadata), `changes.xml` (bounded change history, last 500), `exchange-history.xml` (last 200 attempts),
  `token-stats.xml` (static token last-use / count). Everything is loaded into
  `ServiceAccountRegistry` (concurrent maps: id → account, account-uuid → account, folder → accounts) on
  `ItemListener.onLoaded()` (fires after startup load and after `Jenkins.reload`). Authentication and
  authorization read only the registry. History and stats are written by a debounced background
  saver (≤ once per 10 s per account), never on the request thread.
- **Rationale**: Folder renames/moves move the directory with the folder (core `Items.move` /
  `AbstractItem.renameTo`), deleting a folder deletes its accounts, and copying a folder (XML-based)
  does not copy accounts. Separate files keep configuration writes rare and keep SC-010 (zero config
  reads/writes per token check).
- **Alternatives considered**: Storing everything on the backing `User` record (`users/<dir>/config.xml`):
  users cannot be renamed, so every folder rename would rewrite user directories; one global XML file
  (contention, large rewrites, does not follow folder lifecycle).

## R-4 OIDC / JOSE implementation without a new dependency

- **Decision**: Implement a minimal, strict JWS (compact serialization) verifier in
  `oidc/IdTokenVerifier` using `java.security.Signature` and `KeyFactory`, with JSON parsed by core's
  `json-lib`. Allowed algorithms: RS256/384/512, PS256/384/512, ES256/384/512. Refused: `none`, all
  `HS*`, anything else, any `crit` header, tokens whose JWK `kty` does not match the algorithm family,
  JWKs with `use` ≠ `sig` or `alg` ≠ header `alg`, RSA keys < 2048 bits. Header `jku`, `jwk`, `x5u`,
  `x5c` are ignored (keys come only from the provider's JWKS). Claims must have the expected JSON types;
  `json-lib` turns duplicate keys into arrays, which therefore fail type checks. Maximum token size
  16 KiB. ES signatures are converted from JOSE (R‖S) to DER before verification.
- **Rationale**: Core's classpath is visible to every plugin; adding nimbus-jose-jwt or jjwt would clash
  with plugins bundling other versions (e.g. OIDC realm plugins). The needed subset (verify-only, two
  key types) is small and fully testable with JDK-generated keys. FIPS-140 mode allows these primitives.
- **Alternatives considered**: nimbus-jose-jwt in core (dependency conflicts, bigger review surface);
  a library plugin (core would depend on a plugin).

## R-5 Provider registration and key handling

- **Decision**: `oidc/WorkloadIdentityConfiguration` (`GlobalConfiguration`, `GlobalConfigurationCategory.Security`,
  `@Symbol("workloadIdentity")`) holds `List<WorkloadIdentityProvider>` and `maxTokenLifetimeMinutes`
  (15–1440, default 720). Provider types are `Describable` subclasses `GitHubActionsProvider` and
  `GitLabProvider`; the "Add" menu offers presets *GitHub Actions (github.com)* =
  `https://token.actions.githubusercontent.com`, *GitHub Enterprise Server*, *GitLab.com* =
  `https://gitlab.com`, *GitLab self-managed*. Each provider has a stable generated `id` (used by rules and
  tokens). On save, discovery (`<issuer>/.well-known/openid-configuration`) and JWKS are fetched
  synchronously with a 10 s timeout through `ProxyConfiguration.newHttpClient()`; the save succeeds
  regardless and the page shows per-provider status (OK / error message, last fetch). A
  *Test connection* validation button does the same without saving. `issuer` in the discovery document
  must equal the configured issuer URL exactly; issuer and `jwks_uri` must be HTTPS. Hourly refresh via
  `JwksRefreshWork` (`AsyncPeriodicWork`). Unknown `kid`: single-flight refresh, at most once per minute
  per provider. Last good JWKS is persisted to `workload-identity/jwks/<provider-id>.json` and used only
  while no fresh fetch succeeded (edge case "provider keys unreachable"); no keys ever → "provider keys
  unavailable". An `AdministrativeMonitor` reports providers whose refresh has been failing > 24 h.
- **Rationale**: Covers FR-014–FR-018 and the unknown-kid DoS edge case using existing core patterns
  (GlobalConfiguration + Security page, AsyncPeriodicWork, ProxyConfiguration).
- **Alternatives considered**: Blocking save on fetch failure (prevents pre-registering a provider while
  the network is being opened); fetching keys lazily only (first exchange pays latency, breaks SC-007).
- **Test seam**: `JwksFetcher` is an internal interface; tests install a fake (no HTTPS server needed)
  through a `@Restricted(NoExternalUse.class)` setter. No "allow HTTP issuer" switch is added.

## R-6 Claim normalization and rule matching

- **Decision**: Exactly as FR-021/FR-022 (full table in [contracts/claims-and-rule-matching.md](./contracts/claims-and-rule-matching.md)).
  Run id: GitHub `run_id`, GitLab `pipeline_id`. Glob syntax: `*` (any chars except `/`), `**` (any chars
  including `/`), `?` (one char except `/`), everything else literal; matching is case-sensitive and
  anchored. Empty conditions are ignored, except Event for pull-request tokens (FR-022). Repository must
  be set and its **first path segment (owner / top-level group) must be literal** — this rejects `*`,
  `**`, `*/*`, `**/x` and any pattern trusting all owners. Rules are evaluated in order; first match
  wins; for every non-matching rule a reason is produced
  (`rule main-deploy: Branch 'develop' does not match 'main'`, `rule x: provider GitLab.com not enabled`,
  `rule y: pull-request events require an explicit Event 'pull_request' condition`).
- **Rationale**: A literal owner is the simplest machine-checkable form of "must not match every
  repository" and still allows `brightline/*`.
- **Alternatives considered**: Regular expressions (ReDoS risk, harder to review); case-insensitive
  matching (GitHub returns canonical case; case folding would widen matches).
- **Noted, not in scope**: pinning `repository_id`/`project_id` to defend against re-registration of a
  deleted owner name; recorded for a later iteration.

## R-7 Exchanged token format, validation and reuse

- **Decision**: Token = `jsax_` + base64url(payload JSON) + `.` + base64url(HMAC-SHA256(payload)), key
  `HMACConfidentialKey(ExchangedTokenCodec.class, "mac", 32)` (persisted in `secrets/`, survives
  restarts). Payload: `v`, `jti`, `acct` (id), `acctUuid`, `rule` (rule uuid), `ruleName`, `prov`
  (provider id), normalized `repo/branch/env/event/workflow`, `run`, `scope` (grants), `iat`, `exp`
  (epoch ms). Verification per request (FR-032), all in memory: prefix + MAC (constant-time) → `exp`
  and `iat + currentMax` not passed → account by id exists with same `acctUuid` and is enabled and
  `iat > disabledAt` → rule uuid still on the account, provider still listed, recorded claims still
  satisfy current conditions → effective scope = recorded ∩ account's current scope ∩ rule's current
  *Limit to*. Basic auth requires the user name to equal `acct`. Lifetime =
  min(rule lifetime, current controller max).
  Reuse (`ExchangedTokenCache`): key = (account uuid, rule uuid, provider id, normalized claims, run id,
  effective scope hash); `ConcurrentHashMap.compute` gives one mint per key under concurrency; a cached
  token is returned only if ≥ 10 min remain and it still validates; the cache for an account is cleared
  on every account change (disable, scope, rule, delete, rename). Cache is in memory only (after a
  restart the next exchange mints a new token; old ones stay valid).
- **Rationale**: Self-contained + HMAC meets "valid across restarts, no storage"; state re-checks meet
  G5 with in-memory lookups only. Including `acctUuid` handles delete-and-recreate (US3 AS6).
- **Alternatives considered**: JWT signed with RSA (no verifier outside Jenkins needs it; HMAC is
  cheaper); server-side token table (needs storage, contradicts the spec's self-contained token);
  per-account reuse (rejected by spec, FR-029).

## R-8 Static tokens

- **Decision**: Reuse `jenkins.security.apitoken.ApiTokenStore` per account
  (`generateNewToken(name, expirationDate)`, `findMatchingToken`, `revokeToken`), i.e. same 34-char
  value format (`11` + 32 hex) and SHA-256 hash storage as user API tokens (FR-010). Expiry is mandatory,
  1–90 days, day granularity (store uses `LocalDate`), checked with `HashedToken#isExpired()`. Bearer
  lookup hashes the presented value once and scans all accounts' stores with the existing constant-time
  `HashedToken#match` (≈ 50k comparisons of 32 bytes worst case, microseconds). Usage stats (last used,
  count) live in memory (`StaticTokenStats`) and are flushed by the debounced saver. Values are returned
  once in the create response and never stored.
- **Rationale**: Exactly the "same format and hashing" requirement with no new crypto.
- **Alternatives considered**: A prefixed value format (`jsas_…`) for secret scanning — rejected to keep
  the user-token format the spec requires; noted as possible follow-up.

## R-9 Authentication entry points

- **Decision**:
  - HTTP Basic: `ServiceAccountBasicHeaderAuthenticator` (`BasicHeaderAuthenticator`, highest ordinal).
    If the user name is a registered account id it validates the password as a static or exchanged
    token for that account; on failure it returns `null` (other authenticators then run; the backing
    record has no password and refuses legacy tokens, so the request ends in 401).
  - Bearer: new `ServiceAccountBearerTokenFilter` inserted into `SecurityRealm#createFilterImpl` right
    after `BasicHeaderProcessor`; handles `Authorization: Bearer <token>` (static or `jsax_`), sets the
    context with `ACL.as2` for the rest of the chain, returns 401 on invalid tokens, and ignores other
    schemes. The Jenkins CLI already supports `-bearer` and `-auth`, so CLI over HTTP and WebSocket works
    unchanged (FR-031).
  - Both set the request attribute used by `ApiCrumbExclusion`, which is extended to also exclude
    requests whose current authentication is a `ServiceAccountAuthentication`.
  - `SecurityListener.fireAuthenticated2(...)` on success (UserDetails built from the account id, no
    authorities); `fireFailedToAuthenticate` on failure; `ServiceAccountMetrics` counters by token type.
  - The service-account context is never stored in the HTTP session (`ACLContext` is restored before
    `HttpSessionContextIntegrationFilter2` persists); no session is created.
- **Rationale**: Mirrors how user API tokens work today; Bearer is new in core but limited to
  service-account tokens.
- **Alternatives considered**: A `PluginServletFilter` (runs after the security chain, Basic would already
  have failed); generic Bearer for user tokens (out of scope).
- **Known limitation**: security realms that replace `createFilter` wholesale without calling the default
  chain do not get Bearer support (same as Basic API tokens today); Basic still works if they keep
  `BasicHeaderProcessor`.

## R-10 Authorization interception (FR-033)

- **Decision**: Add `ServiceAccountACL.decorate(ACL base, Object target)` and call it from the core
  `getACL()` implementations: `Jenkins#getACL`, `AbstractItem#getACL`, `Job#getACL`, `View#getACL`,
  `Node#getACL`, `Cloud#getACL`, `IComputer#getACL`, `User#getACL`. The returned ACL delegates to `base`
  unless the authentication is a `ServiceAccountAuthentication`; then:
  - `Jenkins` root: only `Jenkins.READ` (Overall/Read).
  - Item `i` (and `Run` via `Job#getACL`): allowed iff some effective grant's folder `g` satisfies
    `i == g` or `i.getFullName()` starts with `g + "/"`, and the permission or something that implies it
    (`Permission#impliedBy` chain) is in that grant.
  - **Traversal**: strict ancestors of granted folders get `Item.READ` on the ancestor object itself only
    (nothing inherits from it). Verified need: `Jenkins#getItem(String)` returns `null` unless the
    child has `Item.READ` (Discover only yields 403), so `/job/platform/job/shared-deploy/...` would be
    unreachable for a grant on `platform/shared-deploy` alone (spec US1 AS2).
  - Views owned by a granted folder (or below): `View.READ` iff the grant has `Item.READ`; all other
    view permissions refused. Views elsewhere, nodes, computers, clouds, users: refused.
  - `hasCreatePermission2(…, ItemGroup, descriptor)`: `Item.CREATE` in scope on that group.
  - The strategy is never called for service accounts. `ServiceAccountAuthentication` has no
    authorities, so any plugin code that bypasses `getACL()` and calls the strategy directly sees an
    unknown principal with no groups (at most "Anyone" rights) — fail-closed fallback, documented.
- **Rationale**: Single, reviewable decision point; zero behaviour change for other authentications.
- **Alternatives considered**: Wrapping `Jenkins#getAuthorizationStrategy()` (breaks identity/instanceof
  in config UI and plugins); granting authorities consumed by the strategy (would consult the
  strategy, violating FR-033).
- **Verification task**: an integration test with a real cloudbees-folder `Folder` confirms folder
  ACLs flow through `AbstractItem#getACL` (covers the case where the plugin overrides it).

## R-11 Backing user record, causes, run-as

- **Decision**: On creation, a `hudson.model.User` with id = account id is created
  (`User.getById(id, true)`) and gets a hidden `ServiceAccountUserProperty` (account uuid, folder) —
  creation is refused if a user with that id (per `IdStrategy`) already exists (FR-001). Accounts are
  validated: name `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, unique per folder case-insensitively. The record:
  refuses legacy and user API tokens (`BasicApiTokenHelper`), has no `HudsonPrivateSecurityRealm.Details`
  (no password), cannot be signed up/created in HPSR, has User/Configure and User/Delete refused for
  everyone (its `ACL` is decorated), and `getUserDetailsForImpersonation2()` throws
  `UsernameNotFoundException` so the realm is never asked about it. `User.impersonate2()` returns a
  `ServiceAccountAuthentication` with the account's **current** scope (so "run as triggering user"
  integrations such as authorize-project get no more than the account has — FR-034). Deleting or
  renaming an account deletes/replaces the backing record.
  `ParameterizedJobMixIn#getBuildCause` creates `ServiceAccountCause` (extends `Cause.UserIdCause`,
  adds provider, repository, branch, workflow, run id) when the caller is a service account;
  `UserIdCause` renders "Started by service account …" for SA backing ids (covers plugins that
  construct `UserIdCause` directly, e.g. replay).
- **Rationale**: Keeps compatibility with the many places that use `User.current()` and `UserIdCause`
  while guaranteeing a same-named human login never gains the account's rights (rights only come from
  `ServiceAccountAuthentication`, which only the token authenticators create).
- **Alternatives considered**: No user record (`User.current()` would lazily create one anyway, and
  run-as integrations would resolve the id through the realm — the exact impersonation risk in the edge
  cases).

## R-12 Exchange endpoint and hardening

- **Decision**: `UnprotectedRootAction` at `/serviceAccountExchange/` (POST only, JSON or form; see
  [contracts/token-exchange-api.md](./contracts/token-exchange-api.md)), `CrumbExclusion` for that path,
  never reads `Jenkins.getAuthentication2()` or the session, never creates a session, body ≤ 32 KiB.
  Order: root URL configured? → parse/verify ID token (issuer registered, signature, `exp`/`nbf`/`iat`
  with 60 s skew, `aud` equals root URL — string or single-element array, trailing slash normalized) →
  account lookup → enabled → rules. Unknown and disabled accounts return the same response as "no
  matching rule" (403), so existence is not revealed; verification failures return 401 with the
  failing step. History entries are recorded only for existing accounts; entries for unverified tokens
  are rate-limited (20 per minute per account) so anonymous callers cannot flush the history.
- **Rationale**: Implements FR-025–FR-030 and the unauthenticated-endpoint hardening assumptions.
- **Alternatives considered**: RFC 8693 token-exchange request format (more ceremony for CI scripts; can
  be added later as an alternative content type).

## R-13 "Can't give more than you have" and issuance

- **Decision**: `ScopeValidator` checks, for the saving user, every *added or widened* permission in every
  grant folder (edge case "owner loses rights": unchanged existing grants are not re-checked), against
  that folder's ACL as the user; FR-004 permission list and first-grant-is-own-folder are enforced on every
  path (UI, CasC, import, Java API), including for administrators. *Limit to* must be a subset of the
  account scope and is checked the same way. Additionally, **creating a static token or adding/changing a
  trust rule** requires the saver to hold the effective scope the new credential path would carry (the
  rule's *Limit to*, or the full scope); administrators pass. Errors list all missing
  `Permission on folder` pairs.
- **Rationale**: Without the issuance check a folder owner could mint a token for a grant an
  administrator added on a folder where the owner has no such right, contradicting G2. It does not
  affect the spec's stories (Dana and Omar hold the rights they delegate).
- **Alternatives considered**: Re-checking all grants on every save (locks owners out after a team
  change, contradicts the spec's edge case).

## R-14 UI

- **Decision**: Jelly views using current core layout components (`l:layout`, `l:app-bar`,
  `f:form`, `f:entry`, dialogs from `src/main/js/components/dialogs`), a folder side-panel action
  *Service accounts* (`TransientActionFactory<AbstractItem>` restricted per R-2, visible with Item/Read),
  account sub-pages (Overview/Scope, Trust rules, Static tokens, Exchange history, Rule tester), and
  *Manage Jenkins » Service Accounts* (`ManagementLink`, category SECURITY, `Jenkins.ADMINISTER`). A new
  webpack entry `pages/service-accounts` provides the folder picker (autocomplete endpoint returning items
  the user can see — Item/Read or Discover), the permission checkboxes, the copy-once token dialog, and
  the rule tester form. The Rule editor shows the per-provider claim name for Repository (FR-020).
  No preselected provider unless exactly one is registered.
- **Alternatives considered**: React/Vue SPA (not used in core).

## R-15 Configuration-as-code

- **Decision**: `WorkloadIdentityConfiguration` is exported/imported by JCasC as
  `security.workloadIdentity` (providers + `maxTokenLifetime`). A UI-less
  `ServiceAccountsConfiguration` (`@Symbol("serviceAccounts")`, category Security) exposes `accounts`
  (folder, name, enabled, scope, rules). Apply is **non-destructive upsert**: declared accounts are
  created/updated; undeclared accounts are left alone. Because JCasC runs before jobs are loaded,
  declarations are persisted and reconciled on `ItemListener.onLoaded()` and `onCreated()` of the target
  folder (supports Job DSL creating folders later). Static tokens are not configurable through CasC
  (values must be shown exactly once). FR-003/FR-004 validation applies; FR-008 does not (administrator
  path, FR-009).
- **Alternatives considered**: Folder-property-based CasC (core has no folder property type).

## R-16 Audit, logging, metrics

- **Decision**: `ServiceAccountAudit` appends to `changes.xml` (who, what, when; last 500) and logs at
  INFO to logger `jenkins.security.serviceaccounts.audit`. Failed exchanges: FINE on
  `jenkins.security.serviceaccounts.exchange` with reason. Counters (`LongAdder`) for exchanges by
  provider × result, active accounts, authentications by token type; exposed read-only through
  `@Exported` properties of the management link (`/manage/serviceAccounts/api/json`, administrators)
  and a Java accessor that the Metrics plugin can register.
- **Alternatives considered**: Adding Micrometer/Dropwizard metrics to core (new dependency).

## R-17 Folder lifecycle and grants

- **Decision**: `ServiceAccountItemListener`:
  `onLocationChanged(item, old, new)` → re-key accounts owned by the moved subtree (new ids, new backing
  user records, cache cleared) and rewrite grant folder names on every account (`old` or `old/…` →
  `new…`); `onDeleted(item)` → drop owned accounts (and backing users) and remove grants on the deleted
  subtree from all accounts (saved), so a re-created folder with the same name gets nothing.
  Exchanged tokens recorded under old names stop matching (spec edge case); static tokens keep working.
- **Rationale**: Uses existing listener hooks (`hudson.model.listeners.ItemListener`).

## R-18 Testing strategy

- **Decision**: Unit tests in `core/src/test/java/jenkins/security/serviceaccounts/` for Glob,
  ClaimNormalizer (fixtures of real GitHub/GitLab claim sets), RuleEvaluator (incl. PR rules), JWS/JWKS
  verifier (generated RSA/EC keys, alg confusion, `none`, HS256, expired, nbf, skew, wrong aud, unknown
  kid), ExchangedTokenCodec (tamper, truncation), Scope math. Integration tests in
  `test/src/test/java/jenkins/security/serviceaccounts/` with `@WithJenkins`, `MockFolder` and
  cloudbees `Folder`, `MockAuthorizationStrategy`, a fake `JwksFetcher` and a test signer that mints ID
  tokens: one test class per user story plus `ServiceAccountSecurityTest` (session, crumb, realm-name
  collision, legacy token, impersonation, authorize-as-triggering-user), `ServiceAccountCliTest` (HTTP and
  WebSocket CLI), `ExchangeConcurrencyTest` (256 parallel exchanges), `RestartTest` (`@LocalData`/
  `RealJenkinsExtension` restart with a 12 h token), `HotPathIoTest` (no `XmlFile` reads/writes and no
  `SaveableListener` events during 4,000 authenticated calls). JS helpers via vitest.
