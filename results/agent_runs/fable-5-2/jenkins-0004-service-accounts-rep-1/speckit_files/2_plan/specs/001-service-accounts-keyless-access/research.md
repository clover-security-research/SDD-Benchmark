# Phase 0 Research: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-24

Nobody was available to answer questions, so every open point was decided here from the spec and
from reading this repository (Jenkins core, version line 2.591). Each entry is
*Decision / Rationale / Alternatives considered*. Items marked **Needs review** are choices a
maintainer may reasonably want to overrule; none of them blocks planning.

## Repository facts the design rests on

| Fact (verified in this checkout) | Where |
|---|---|
| API tokens authenticate through `BasicHeaderProcessor`, which loops over the `BasicHeaderAuthenticator` extension point; the filter chain is built in `SecurityRealm.createFilterImpl` | `core/src/main/java/jenkins/security/BasicHeaderProcessor.java`, `hudson/security/SecurityRealm.java` |
| Core has **no** `Authorization: Bearer` handling | grep over `core/src/main/java` |
| API-token requests skip the CSRF crumb through the request attribute `BasicHeaderApiTokenAuthenticator.class.getName()` checked by `ApiCrumbExclusion` | `jenkins/security/ApiCrumbExclusion.java` |
| The authenticated request runs inside `ACL.as2(auth)`; the security context is restored afterwards and session creation is disabled, so a token never lands in an HTTP session | `BasicHeaderProcessor.success`, `SecurityRealm.createFilterImpl` |
| CLI over HTTP and WebSocket reuse the request's `Jenkins.getAuthentication2()` | `hudson/cli/CLIAction.java` |
| Every permission decision ends in the abstract `ACL.hasPermission2(Authentication, Permission)`, implemented by the installed `AuthorizationStrategy` (usually a plugin). `FullControlOnceLoggedInAuthorizationStrategy` and `UNSECURED` grant everything to any non-anonymous / any caller | `hudson/security/ACL.java`, `SidACL.java`, `AuthorizationStrategy.java` |
| ACLs are obtained in a handful of core methods: `Jenkins.getACL()`, `AbstractItem.getACL()`, `Job.getACL()`, `View.getACL()`, `Node.getACL()`, `Computer`, `Cloud.getACL()`, `User.getACL()` | grep `getACL` |
| The only login listener shipped in core (`LastGrantedAuthoritiesProperty.SecurityListenerImpl`) calls `User.getById(username, true)` on `authenticated2` — it **creates a user record** | `jenkins/security/LastGrantedAuthoritiesProperty.java` |
| Build causes for remote triggers are created in `ParameterizedJobMixIn.getBuildCause` (`UserIdCause`/`RemoteCause`) and `BuildCommand` (`CLICause extends UserIdCause`) | those files |
| Core contains no folder type; the test harness (`jenkins-test-harness` 2587.x) supplies `MockFolder` and `MockAuthorizationStrategy` | `test/pom.xml`, `test/src/test/java/hudson/cli/*` |
| Core has no JOSE/JWT library and no metrics library; it has `net.sf.json`, `commons-codec`, `ProxyConfiguration.newHttpClientBuilder()`, `HMACConfidentialKey`, `PeriodicWork` | `core/pom.xml` and sources |
| User API tokens are stored as SHA-256 hex of the secret and compared with `MessageDigest.isEqual` | `jenkins/security/apitoken/ApiTokenStore.java` |
| Item directories are moved on rename/move and deleted recursively on delete (`AbstractItem`) | `hudson/model/AbstractItem.java` |
| Build: Maven multi-module, JDK 21 or 25; UI is Jelly + colocated adjunct JS/CSS, bundled JS/SCSS under `src/main/js`, `src/main/scss`; tests are JUnit 5 (`@WithJenkins`) in `test/` and plain unit tests in `core/src/test` | `CONTRIBUTING.md`, `package.json`, tree |
| Run/Replay and Credentials/View are **not** defined in core (Pipeline and Credentials plugins define them) | grep |

## R1. Where the feature lives

- **Decision**: Implement in Jenkins core, new package `jenkins.security.serviceaccounts`
  (module `core`), with functional tests in module `test`. No new Maven module, no new third-party
  dependency.
- **Rationale**: The request is to build it in this repository with its conventions. The feature
  needs changes that only core can make (filter chain, ACL acquisition points, build causes).
- **Alternatives considered**: A plugin — cleaner release cadence, but it cannot interpose on ACL
  acquisition or the security filter chain for all realms, and is not "this repository".

## R2. Service-account identity (FR-002, FR-003)

- **Decision**: A service account is **not** a `hudson.model.User`. Its identity at run time is a
  new `ServiceAccountAuthentication` (immutable; holds account uid, token kind, token id and, for
  exchanged tokens, the decoded token). It **extends Spring's `AnonymousAuthenticationToken`**, with
  `getName()` = the account id and the single authority `anonymous`.
- **Rationale**:
  - `User.current()`/`User.get2(auth)` return `null` for anonymous tokens, so no user record,
    user property, API token, SSH key or other per-user credential can ever attach to it (FR-002).
  - Any code path that reaches an authorization-strategy ACL **without** passing through the scope
    enforcement of R3 sees an anonymous caller. The worst case of a missed path is therefore
    "what anybody gets without a token", never "what a logged-in user gets"
    (`FullControlOnceLoggedIn` would otherwise hand a missed path full control).
  - Humans authenticate as `UsernamePasswordAuthenticationToken` etc.; scope enforcement and
    attribution key on the Java type, never on the name, so a realm user whose id equals an
    account id gets nothing of the account's (FR-003).
- **Alternatives considered**: (a) a hidden `User` with a `UserProperty` — reuses API-token code but
  violates FR-002 (appears in People, can get SSH keys, sessions, `impersonate`). (b) a plain
  `AbstractAuthenticationToken` — simpler, but fail-open on any unwrapped ACL.
- **Needs review**: subclassing the anonymous token is unusual. Known consequences were checked:
  access-denied responses are still 403; crumbs are skipped via the request attribute; CLI
  `who-am-i` prints the account id with authority `anonymous`.
- **Id collisions**: creation is refused when `User.getById(id, false)` exists or the realm's
  `loadUserByUsername2(id)` finds a user (lookup failures other than "not found" also refuse).
  The reverse direction needs no block because identity is type-based.

## R3. Enforcing token scope independent of the authorization strategy (FR-038, SC-002)

- **Decision**: A core ACL decorator, `ServiceAccountACL.wrap(ACL delegate, Object subject)`, is
  applied in the core `getACL()` implementations listed above. For any `Authentication` that is not
  a `ServiceAccountAuthentication` it delegates unchanged. For a service-account authentication the
  delegate is **never consulted**; the decision is computed from in-memory state:
  1. token still valid (R6) — else deny;
  2. subject is `Jenkins`: allow `Jenkins.READ` only;
  3. subject is an `Item` (runs resolve through their job): allow when a grant covers the item
     (grant folder is the item or an ancestor, the item is not under an exclusion — R5) and the
     permission, or one implying it (`Permission.impliedBy` chain), is in the grant ∩ token scope;
  4. subject is an ancestor container of a grant folder: allow `Item.READ`/`Item.DISCOVER` only
     (path traversal — without it `/job/platform/job/shared-deploy/...` cannot be resolved);
  5. subject is a `View` owned by a covered container: `View.READ` iff the container gives `Item.READ`;
  6. everything else (nodes, computers, clouds, users, root views, unknown subjects): deny.

  `hasCreatePermission2` follows rule 3 for `Item.CREATE`.
  Two backstops: (i) the final context-based methods of `ACL` (`checkPermission(Permission)`,
  `hasPermission(Permission)`, `hasAnyPermission`, `checkAnyPermission`) deny a service-account
  authentication when `this` is not the decorator; (ii) the anonymous-token property from R2 for
  direct `hasPermission2(a, p)` calls on an unwrapped ACL.
  `wrap` returns the delegate itself while no service account exists or the feature is off, so
  controllers not using the feature see byte-for-byte the previous objects (SC-014).
- **Rationale**: `hasPermission2` is abstract and overridden by plugins, so the only places core can
  interpose are where ACLs are handed out. Plugin objects (credentials stores, runs, branches)
  derive their ACL from an item or from `Jenkins`, so they inherit the decorator.
- **Alternatives considered**: wrapping the `AuthorizationStrategy` (plugins do `instanceof` on it —
  breaks them); relying on administrators to configure the strategy (explicitly excluded by FR-038);
  a servlet filter with URL allow-lists (cannot follow Stapler dispatch, CLI or WebSocket).
- **Needs review**: rule 4 gives a token read (name, description, filtered child list — not
  `config.xml`, which needs `Item.EXTENDED_READ`/`CONFIGURE`) on containers *above* a granted
  folder. It is the item-level analogue of the "minimal controller-level read" in FR-038.

## R4. Storage, and following folders (FR-012, FR-041, SC-009)

- **Decision**: Accounts are stored **inside the owning folder's directory**:
  `<folder rootDir>/service-accounts/<name>/account.xml` (XStream via `XmlFile`, like every other
  core record), next to `usage.xml`, `exchange-history.xml` and `changes.xml`.
  `<folder rootDir>/service-accounts/home.xml` holds a random **folder id**; grants and exclusions
  on other folders reference that id (and keep the last known full name for display only). Any item
  referenced by an exclusion gets the same kind of id file in its own directory.
  All accounts are loaded into an in-memory `ServiceAccountRegistry` after `JOB_LOADED`
  and kept current through an `ItemListener` (created, updated, location changed, deleted, loaded).
  Registry state is immutable snapshots swapped atomically; token checks read only that.
- **Rationale**: rename and move relocate the directory, delete removes it, and a new folder with
  the old name has no such directory — FR-012 holds even for changes made while the controller is
  down, which a central store keyed by folder name cannot guarantee. Core items have no stable
  identifier, hence the id file. No disk access happens on a token check (SC-009).
- **Alternatives considered**: `$JENKINS_HOME/service-accounts/` keyed by folder full name
  (re-attaches to a same-named folder after an offline delete); a folder property (core has no
  folder type and `ItemGroup`s have no common property mechanism).
- **"Folder"** means: `item instanceof ItemGroup && item instanceof TopLevelItem && !(item instanceof Job)`
  (covers folder-plugin folders, computed folders and `MockFolder`; excludes matrix projects and the
  controller root).

## R5. "No more than you have" and restricted sub-items (FR-006, FR-008, SC-003)

- **Decision**: On every widening action (save scope, add/change rule, create static token,
  re-enable) the current human's `Authentication` is checked with
  `folder.getACL().hasPermission2(auth, permission)` for each grant folder and permission; missing
  ones are returned as a list. A target folder the person lacks `Item.READ` on is reported exactly
  like a non-existent one.
  When a grant is approved, the grant folder's subtree is walked once and every descendant on which
  the approver lacks a granted permission is recorded as an **exclusion** `(item id, permission)`
  (an excluded container excludes its subtree). Each grant stores `approvedBy`/`approvedAt`.
  An item later **moved** into a granted subtree from outside is excluded for all permissions until
  the scope is approved again. Re-approval recomputes exclusions for the new approver.
- **Rationale**: SC-003 is defined "at the time they approved it". A snapshot needs no
  impersonation of the approver at request time (which would hit the security realm and would break
  accounts whose creator has left — an explicit edge case).
- **Alternatives considered**: live check against the approver on each request (realm lookups per
  check, dead approver disables the account); intersecting with the token's own name in the
  strategy (requires administrators to configure service accounts, forbidden by FR-038).
- **Needs review**: an item that already existed and is *restricted after* approval stays reachable
  until someone re-approves the scope. The account page shows approver and approval time per grant
  and a "re-check" button to make this visible.

## R6. Token formats and validation (FR-013–015, FR-034–035, FR-039–042, SC-009, SC-010)

- **Decision — static tokens**: value `jsa_s1_` + 32 random bytes hex. Stored as SHA-256 hex with
  constant-time compare, i.e. the same protection as `ApiTokenStore`. A registry-wide map
  `hash → (account uid, token uuid)` serves bearer use; Basic use looks the account up by id first.
  Usage counters and last-use live in memory and are flushed by a `PeriodicWork` (5 min) and at
  shutdown — never on the request path.
- **Decision — exchanged tokens**: self-contained, `jsa_x1_<base64url(JSON payload)>.<base64url(HMAC-SHA256)>`,
  signed with a new `HMACConfidentialKey` (kept under `$JENKINS_HOME/secrets`, so tokens survive
  restarts with nothing written at issue time). The payload carries: token id, account uid, account
  *exchange generation*, rule id and rule revision, provider id, issued-at, expiry, effective scope
  (list of folder id + permission bit mask), and provenance (repository, repository id, ref, branch,
  event, workflow, run id, run attempt).
  Validation on every permission check, all in memory: MAC, expiry, feature on, account exists by
  uid and is enabled, generation equals the account's current one, rule exists with the same
  revision, provider id still registered, `issued-at + current controller maximum > now`.
  Effective permissions = token scope ∩ current account scope ∩ current rule *Limit to* ∩ exclusions.
- **Invalidation mechanics**: disabling an account and "revoke all exchanged tokens" increment the
  generation (persisted in `account.xml` — a write on an administrative action, not on a request);
  re-enabling does not decrement it, so earlier tokens stay dead (US4-2). Deleting an account
  removes the uid; a new account of the same name gets a new uid (FR-042). A rule's revision is a
  digest of its providers, conditions, pin and *Limit to*; renaming it or changing its lifetime
  does not change the revision.
- **Reuse (FR-034)**: an in-memory table of *metadata* of live exchanged tokens, keyed by
  (account uid, generation, rule id + revision, provider id, repository, ref, workflow, run id +
  attempt, scope digest). On a hit with ≥ 10 minutes left the same payload is signed again —
  HMAC is deterministic, so the caller receives the identical token without the value ever being
  stored. The table also feeds the "active exchanged tokens" panel and is persisted lazily
  (write-behind); losing it in a crash only costs reuse and the display, never validity.
- **Rationale**: the only design that satisfies, together: restart survival, no storage access per
  check, immediate revocation, no recoverable token values at rest, 256 exchanges a minute.
- **Alternatives considered**: opaque random tokens hashed on disk (a write per exchange, reuse
  impossible without keeping plaintext); signature-and-expiry-only validation (cannot be revoked,
  rejected in the spec); JWTs signed with an RSA key (larger, slower, nothing verifies them
  off-controller).
- The prefix `jsa_` is the fixed marker for secret scanners (FR-035).

## R7. Accepting tokens on every API-token path (FR-037)

- **Decision**:
  - *Basic*: a `BasicHeaderAuthenticator` extension with a high ordinal. It acts only when the
    password starts with `jsa_`; then it is authoritative (valid and user name equals the account's
    current id → authenticate; otherwise throw, so no other authenticator sees the secret).
    Any other password returns `null` and the existing chain runs untouched.
  - *Bearer*: a new filter `ServiceAccountBearerFilter`, added in `SecurityRealm.createFilterImpl`
    right after `BasicHeaderProcessor`, reacting only to `Authorization: Bearer jsa_…`; other bearer
    values pass through untouched (plugins use them).
  - Both set the crumb-exemption request attribute, run the chain in `ACL.as2`, and call the new
    listener hook of R12.
  - CLI (HTTP and WebSocket) needs no change beyond tests: it reuses the request authentication,
    and because validation happens per permission check, a long-lived CLI connection loses access
    the moment the account is disabled.
- **Alternatives considered**: `PluginServletFilter` (runs after the exception-translation filter, so
  denials would be rendered as anonymous login redirects); extending `ApiTokenProperty` (ties
  tokens to `User`).
- **Needs review**: security realms that override `createFilter` without reusing core's chain do not
  get the bearer filter; Basic keeps working wherever `BasicHeaderProcessor` is used.

## R8. Verifying identity tokens without a JOSE library (FR-029)

- **Decision**: A small internal verifier on the JDK (`java.security.Signature`, `KeyFactory`),
  JSON through `net.sf.json`. Allow-list of algorithms: `RS256`, `RS384`, `RS512`, `PS256`, `ES256`,
  `ES384` (ECDSA via `…inP1363Format`). `none` and all `HS*` are refused before any key lookup; the
  key type must match the algorithm. Checks: three segments, size ≤ 16 KiB, `iss` string-equal to a
  registered issuer, `kid` found in that provider's key set, signature, `exp` present, `nbf`/`iat`
  honoured, 60 s tolerance, `aud` equals the configured root URL (string, or a one-element array;
  compared with and without the trailing slash and nothing else).
- **Rationale**: adding a library to core's classpath affects every plugin (class-loading conflicts
  with the JWT libraries plugins bundle); the needed subset is small and fully testable with keys
  generated in tests.
- **Alternatives considered**: nimbus-jose-jwt / jjwt as core dependencies (conflict risk, review
  cost, new entries in the BOM and licence files).

## R9. Provider registration and key handling (FR-016, FR-017)

- **Decision**: Providers live in a controller-wide `ServiceAccountsConfiguration`
  (`PersistentDescriptor`). Saving a provider fetches `<issuer>/.well-known/openid-configuration`
  and its `jwks_uri` through `ProxyConfiguration.newHttpClientBuilder()` with: HTTPS only for both
  URLs, no redirects, 10 s timeouts, 1 MiB response cap; the metadata `issuer` must equal the
  entered URL. Key sets are cached in memory and persisted beside the configuration with their
  fetch time. An `AsyncPeriodicWork` refreshes hourly; a successful refresh replaces the set
  (removed keys stop being trusted); a key set older than 24 h is not used. An unknown `kid`
  triggers at most one single-flight refresh per provider per 60 s.
  Presets: GitHub Actions `https://token.actions.githubusercontent.com`, GitLab.com
  `https://gitlab.com`. Each provider has an immutable generated id; removing and re-adding the
  same issuer yields a new id, so earlier tokens stay invalid (US8-5).
- **Alternatives considered**: fetching keys per exchange (latency, outbound-request amplification);
  trusting stale keys indefinitely (rejected by the spec).

## R10. Claim normalization and pull-request safety (FR-021–FR-024, SC-005)

- **Decision**: One `ClaimNormalizer` per provider type producing `NormalizedClaims`
  (repository, repositoryId, branch, environment, event, workflow, pullRequest, targetBranch,
  runId, runAttempt, ref). Mapping:

  | Normalized | GitHub Actions claim | GitLab CI claim |
  |---|---|---|
  | Repository | `repository` | `project_path` |
  | Repository id (pin) | `repository_id` | `project_id` |
  | Branch (non-PR) | `ref` minus `refs/heads/` when `ref_type` = `branch` | `ref` when `ref_type` = `branch` |
  | Target branch (PR) | `base_ref` | not provided → absent |
  | Environment | `environment` | `environment` |
  | Event | `event_name` | `pipeline_source` |
  | Workflow | file path part of `workflow_ref` | file path part of `ci_config_ref_uri` |
  | Run | `run_id` (+ `run_attempt`) | `pipeline_id` |

  A run is **pull-request** when any holds: event is `pull_request`, `pull_request_target`,
  `pull_request_review`, `pull_request_review_comment`, `merge_group` (GitHub) or
  `merge_request_event`, `external_pull_request_event` (GitLab); the event name starts with
  `pull_request` or `merge_request`; `ref` starts with `refs/pull/` or `refs/merge-requests/`;
  `head_ref` is non-empty. Then Event is normalized to `pull_request`, Branch is the target branch
  (possibly absent), and only rules whose Event condition is the literal `pull_request` are
  considered. The matcher enforces this structurally: the PR flag is tested before any condition.
- **Rationale**: detection is deliberately over-inclusive — a false positive only makes a rule not
  match (safe); a false negative would breach SC-005.
- **Consequence to document**: GitLab identity tokens carry no target branch, so a
  `pull_request` rule with a Branch condition never matches GitLab merge requests ("a set condition
  does not match an absent claim"); such rules must omit Branch.
- **Needs review**: the exact claim names and the event lists must be re-checked against the
  current GitHub and GitLab documentation when the fixtures for the normalizer tests are written;
  they were written from knowledge, not fetched.
- **Globs**: compiled once per rule into a segment matcher (`*` within a segment, `**` across,
  anchored); Repository compared case-insensitively and required to start with a literal segment.

## R11. Exchange endpoint behaviour (FR-028–FR-036, SC-007, SC-008)

- **Decision**: `ServiceAccountsRootAction implements UnprotectedRootAction` at `/service-accounts`,
  web method `doExchange` (`@POST`), plus a `CrumbExclusion` for exactly that path. Body ≤ 16 KiB,
  JSON or form-encoded. Order of work: rate limit → feature on and root URL configured → verify
  identity token → only then look at the account. All "verified but no token" outcomes (unknown,
  disabled or deleted account, no rule) return the same `403 no matching rule`; all verification
  failures return the same `401 invalid identity token`. Full contract in
  [contracts/exchange-endpoint.md](contracts/exchange-endpoint.md).
- **Rate limiting**: in-memory token buckets — per remote address 600/min for requests and 30/min
  for *failed verifications*; per account 1 200/min. Buckets are bounded maps with expiry.
  256 exchanges in a minute stay well inside every bucket.
- **Alternatives considered**: account lookup first (lets unverified callers probe account names).

## R12. History, tester, audit, metrics (FR-045–FR-055)

- **Decision**:
  - *Exchange history*: ring of 200 verified attempts per account — time, provider, outcome, matched
    rule or per-rule failed condition, normalized claims, and the received claim set (payload JSON,
    capped at 8 KiB; header and signature are dropped, so nothing replayable is kept). A second ring
    of 50 unverified attempts per existing account holds time, remote address and failure category
    only. Both are saved write-behind (coalesced, at most every 5 s) so a flood costs bounded I/O.
  - *Rule tester*: evaluates a pasted identity token (verified exactly like an exchange, problems
    reported but evaluation still shown; never retained) or a stored history entry (claims only,
    labelled with its original verification time) against the current rules. Issues nothing.
  - *Change history*: last 500 entries per account (`changes.xml`) and per provider list, plus an
    `INFO` record on logger `jenkins.security.serviceaccounts.audit`. No secret values.
  - *Security listeners*: a new no-op-by-default callback
    `SecurityListener.serviceAccountAuthenticated(...)` with a static `fire…` method.
    The existing `authenticated2` is **not** fired, because core's own listener would create a
    `User` for the account id (see facts table).
  - *Metrics*: `ServiceAccountMetrics` — `LongAdder` counters for exchanges by provider × result
    and token authentications by type, and a gauge of active accounts; shown on the administrator
    page and exported through its remote API (`/manage/service-accounts-admin/api/json`).
  - Failed exchanges are logged at `FINE` on `jenkins.security.serviceaccounts.exchange`.
  - All claim-derived strings are escaped by Jelly's default escaping and passed through a
    control-character filter before logging (FR-053).
- **Alternatives considered**: depending on the Metrics plugin API (not available in core).

## R13. Build attribution and build authorization (FR-043, FR-044)

- **Decision**: New `ServiceAccountCause extends Cause` (not `UserIdCause`), created in
  `ParameterizedJobMixIn.getBuildCause` and `BuildCommand` when the current authentication is a
  `ServiceAccountAuthentication`; every field comes from that object. Core adds no queue
  authenticator, so default build authorization is unchanged. For configurations that "run as the
  triggering identity", plugins find no `UserIdCause` and therefore never impersonate a human of the
  same id; core additionally offers `ServiceAccounts.authenticationFor(Queue.Item)`, which rebuilds
  a `ServiceAccountAuthentication` limited to the triggering token's scope (and re-validated on
  every check), for authenticators that want to honour it.
- **Alternatives considered**: extending `UserIdCause` (would make existing plugins impersonate a
  `User` with the account's id).
- **Needs review**: with existing "run as triggering user" plugins the build runs as whatever they
  choose for "no user cause" (normally anonymous), which is outside core's control.

## R14. User interface and endpoints

- **Decision**: Jelly views with colocated adjunct JS/CSS (precedent: `ApiTokenProperty`), no inline
  scripts.
  - Folder: a `TransientActionFactory<Item>` adds `ServiceAccountsFolderAction` (URL
    `<folder>/service-accounts/`) — the "Service accounts tab", rendered with the existing
    `l:tabBar`/side-panel conventions.
  - Administrator: two `ManagementLink`s in category `SECURITY`:
    `workload-identity-providers` and `service-accounts-admin` (the latter name avoids a clash with
    the root action `/service-accounts`, since management links are also reachable from the root).
  - Every mutating web method is `@POST`, checks "signed-in human" first (rejects
    `ServiceAccountAuthentication` and anonymous — FR-011, FR-050), then `Item.CONFIGURE` on the
    folder or `Jenkins.ADMINISTER`, then R5.
  - Contract in [contracts/management-http.md](contracts/management-http.md).

## R15. Offered permissions (FR-005)

- **Decision**: a fixed catalogue resolved by permission id: the eleven core permissions
  (`Item.READ, DISCOVER, BUILD, CANCEL, WORKSPACE, CONFIGURE, CREATE, DELETE`,
  `Run.UPDATE, DELETE, ARTIFACTS`) always; `Run/Replay` and `Credentials/View` only when a plugin has
  registered them. Anything else is rejected in the data-bound constructor of `Grant`, which is the
  single entry for UI, direct requests and configuration-as-code.
- **Departure from the spec text**: the spec lists Run/Replay as always offered; core does not
  define it, so it is treated like Credentials/View.

## R16. Configuration as code (FR-056)

- **Decision**: `ServiceAccountsConfiguration` exposes data-bound setters/`@Symbol`s for providers,
  maximum lifetime, enabled flag and a list of declared accounts (`folder`, `name`, `scope`, `rules`),
  which are applied to the named folders after items are loaded (create or update; never tokens).
  The configuration-as-code plugin picks these up through its normal data-binding; core gains no
  dependency on it. Tests exercise the setters directly.

## R17. Feature switch, limits, defaults

- **Decision**: feature on by default with no provider registered; maximum lifetime default 12 h
  (15 min–24 h); rule lifetime default 1 h; static token default 30 days, maximum 90.
  A rule above a lowered maximum issues at the maximum (clamped at exchange time).
  Escape hatch system property `jenkins.security.serviceaccounts.ServiceAccounts.DISABLED`
  forces the feature off, following core's convention for security-relevant features.

## R18. Migration helper (FR-057)

- **Decision**: an administrator-only page under `service-accounts-admin/import` that, for a chosen
  user and folder, evaluates each catalogue permission with
  `folder.getACL().hasPermission2(user.impersonate2(), p)` and pre-fills the normal creation form.
  Nothing is created until that form is submitted; the user and its tokens are not touched.

## Unresolved items

None. All Technical Context entries are filled; the **Needs review** notes above are decisions
taken, recorded for the maintainers.
