# Phase 0 Research: Service Accounts & Keyless Pipeline Access

Nobody was available to answer questions; every item below is a decision taken for the plan. Items that a reviewer
should look at first are marked **[review]**. Findings about the code base were checked against this checkout
(Jenkins 2.591-SNAPSHOT); statements about plugins outside this repository are marked as assumptions.

There are no remaining NEEDS CLARIFICATION items.

---

## R-01 Where the feature lives: core, not a plugin

- **Decision**: Implement in Jenkins core, package `jenkins.security.serviceaccounts`.
- **Rationale**: The user asked for the feature in this repository. Independently, FR-011 (deny by default under any
  authorization strategy), FR-013 (address items under unreadable ancestors) and FR-016 (clamp build identity) need
  changes in `hudson.security.AccessControlled`, `hudson.security.ACL`, `Jenkins#getTarget` and
  `Queue.Item#authenticate2`. None of those is an extension point.
- **Alternatives considered**: (a) plugin with a decorating `AuthorizationStrategy` — rejected: plugins test
  `Jenkins.getAuthorizationStrategy() instanceof …`, and the decorated strategy would be what gets persisted in
  `config.xml`; (b) plugin with only a `BasicHeaderAuthenticator` — rejected: the token would then be judged by the
  installed strategy, so "logged-in users can do anything" would make every bot an administrator.

## R-02 How deny-by-default is enforced (FR-010 – FR-013) **[review]**

Findings in this checkout:

- Every core `AccessControlled` obtains its ACL through
  `Jenkins.get().getAuthorizationStrategy().getACL(this)` (`AbstractItem`, `Job`, `View`, `Node`, `User`, `Cloud`,
  `IComputer`) or `getRootACL()` (`Jenkins#getACL`). `Run#getACL` delegates to its job.
- `AccessControlled` has default methods (`checkPermission`, `hasPermission`, `hasAnyPermission`,
  `checkAnyPermission`, `hasPermission2`) that only `Jenkins.MasterComputer` and `HudsonPrivateSecurityRealm`
  override in core.
- `ACL#checkPermission`, `hasPermission`, `hasAnyPermission`, `checkAnyPermission` are `final` and read the current
  `Authentication`; `ACL#hasPermission2(Authentication, Permission)` is the overridable primitive.
- `SidACL` (used by matrix-like strategies) grants by principal name, then by granted authority, then `everyone` /
  `anonymous`. `FullControlOnceLoggedInAuthorizationStrategy` grants `ADMINISTER` to `everyone` except `anonymous`.

- **Decision**: three layers that all call one function,
  `ServiceAccountAccess.decide(Object subject, ServiceAccountAuthentication a, Permission p)`:
  1. **`AccessControlled` default methods**: if the authentication in play is a `ServiceAccountAuthentication`, return
     `decide(this, a, p)` and never call the strategy. This covers items from plugins whose `getACL()` goes to the
     strategy directly (assumption: the folders plugin does this), because the default methods are inherited.
  2. **Core `getACL()` implementations** return `ServiceAccountAcl.wrap(this, strategyAcl)`, a thin `ACL` whose
     `hasPermission2` calls `decide` for a service account and otherwise delegates untouched. This covers callers of
     `x.getACL().hasPermission2(auth, p)`.
  3. **`ACL` final methods**: if the current authentication is a service account and `this` is not a
     `ServiceAccountAcl`, the answer is *no* (fail closed). This covers `pluginObject.getACL().hasPermission(p)` on an
     unwrapped ACL.
  4. **Residual path** — `rawPluginAcl.hasPermission2(serviceAccountAuth, p)` cannot be intercepted (the method is
     implemented by the strategy). It is bounded by making `ServiceAccountAuthentication` an
     `AnonymousAuthenticationToken` subclass whose only authority is `anonymous`: on that path a bot gets at most what
     an unauthenticated caller gets, never what "authenticated users" get. The principal name is the account id; an
     administrator who adds a matrix row with that exact id could affect *this residual path only*. The account page
     and the provider documentation state that such rows have no intended effect (FR-011), and a test asserts that on
     every core path they have none.
- **`decide` algorithm** (authoritative version in `contracts/authorization-semantics.md`):
  resolve the token's live effective scope from memory (none ⇒ deny everything, including root read) → map the
  subject to an item (`Item` ⇒ itself, `Run` ⇒ its job, `Queue.Item`/task ⇒ the task's item, `Jenkins` ⇒ root rule,
  anything else ⇒ deny) → find grants whose folder is the item or an ancestor and whose permission set contains the
  permission or one that implies it (`Permission#impliedBy` chain) → for exchanged tokens additionally require a
  matching entry in the issued scope (FR-014) → require that the grant's grantor currently holds the permission on
  *that item* under the raw strategy ACL (FR-012).
- **Root object**: `Jenkins.READ` on the `Jenkins` singleton is granted to a live service-account token (needed by
  `Jenkins#getTarget`, `CLICommand#main`, the crumb issuer). Because Overall/Read alone would expose root pages
  (`/computer/api/json`, `/api/json`, views, people), `Jenkins#getTarget()` returns a facade,
  `ServiceAccountRoot`, for service-account requests. It dispatches only `job/<name>`, `queue`, `cli`,
  `crumbIssuer`, `whoAmI`, the always-readable paths and `UnprotectedRootAction`s. No other root URL exists for a
  bot. Every other permission on the root (including `Item.CREATE`, `View.*`, `Computer.*`, `Jenkins.ADMINISTER`,
  `Jenkins.SYSTEM_READ`) is denied.
- **Ancestors (FR-013)**: `ServiceAccountRoot#getJob(name)` (and the equivalent step inside nested folders) looks the
  child up as `SYSTEM`, then: item at/below a granted folder ⇒ return the real item (its own checks apply); item is a
  strict ancestor of a granted folder ⇒ return an opaque `PathSegment` object that exposes nothing but the next
  `job/<name>` step; otherwise ⇒ `null` (404, same as non-existent). `Jenkins#getItemByFullName` gets the same
  treatment (lookup as `SYSTEM`, then `decide(item, Item.READ)`), which makes the CLI and `build` steps addressing
  work. `ItemGroup#getItems()` listings are unchanged: an ancestor outside the scope lists nothing.
- **Alternatives considered**: wrapping only at core `getACL()` call sites (rejected: plugin items bypass it);
  plain non-anonymous `Authentication` (rejected: on any bypass path "authenticated" grants apply — administrator
  under the logged-in-users-can-do-anything strategy); granting `Item.READ` on ancestors (rejected: leaks the
  ancestor's page, API and configuration summary).
- **Known limit**: `AccessControlled` objects defined by plugins that are neither `Item`, `Run` nor queue tasks
  (for example a per-folder credentials store) are denied by default. Credentials/View is therefore enforceable only
  where the plugin checks it on the item itself. A resolver extension point for plugin subjects is deliberately not
  added in this release (no in-repo consumer; can be added compatibly later).

## R-03 Verifying ID tokens without a JOSE library

- **Finding**: `core/pom.xml` has no JOSE/JWT library and excludes Jackson; core has Spring Security *web* only.
- **Decision**: verify JWS compact tokens with `java.security.Signature`. Accepted algorithms, by allow-list:
  `RS256`, `RS384`, `RS512` (`SHA*withRSA`, modulus ≥ 2048 bits), `ES256`, `ES384` (`SHA*withECDSAinP1363Format`,
  curve must match). Everything else — `none`, `HS*`, `PS*`, unknown — is refused before any key lookup (edge case
  "unsigned / not public-key based"). The key is selected by `kid` from the registered provider's key set; the JWK's
  `kty` must fit the header `alg`, `use` if present must be `sig`, `alg` if present must equal the header's. `jku`,
  `jwk`, `x5u`, `x5c` header parameters are ignored and never dereferenced. `crit` present ⇒ refuse.
- **Rationale**: GitHub Actions, GitHub Enterprise Server and GitLab sign ID tokens with RS256; the JCA code needed is
  small, and a bundled library in core becomes part of every plugin's classpath.
- **Alternatives considered**: nimbus-jose-jwt / jjwt in core (rejected, G2); delegating to an optional plugin
  (rejected: feature must work without an enabling step, FR-058).

## R-04 Parsing token JSON strictly **[review]**

- **Decision**: a small strict RFC 8259 reader, `StrictJson` (objects → `LinkedHashMap`, arrays → `List`, strings,
  numbers as `BigDecimal`/`Long`, booleans, null), which rejects duplicate member names, nesting deeper than 8,
  inputs over 16 KiB, invalid UTF-8/escapes and trailing data. Used for the JOSE header, the claims, the discovery
  document and the JWKS. The exchange request body is parsed with the same reader.
- **Rationale**: the only JSON library in core is json-lib, which is lenient (accumulates duplicate keys and coerces
  some string content). Claim values such as branch names are attacker-chosen and are later compared with rule
  conditions and displayed; they must reach the matcher exactly as signed. The plan includes a characterization test
  that feeds the same hostile inputs to both parsers to document the difference; the decision does not depend on its
  outcome because duplicate rejection and depth limits are needed anyway.
- **Type rules**: `iss`, `kid`, `alg` must be JSON strings. `aud` must be a string or an array with exactly one
  string. `exp` is required; `exp`, `nbf`, `iat` must be numbers. Normalized claims are taken only from string-typed
  claims; a claim of another type is treated as absent.

## R-05 Audience and controller URL

- **Decision**: the expected audience is `JenkinsLocationConfiguration.get().getUrl()` — the *configured* root URL
  only, never `Jenkins#getRootUrl()`'s request-derived fallback (which follows the `Host` header). Comparison is exact
  string equality after removing at most one trailing `/` from each side. No configured URL ⇒ every exchange fails
  with the audience category and the provider page shows a warning.
- **Alternatives**: URL-normalizing comparison (case-folding host, default ports) — rejected: "exactly this
  controller" is easier to reason about and pipelines copy the URL from the account page.

## R-06 Provider metadata and keys (FR-020, edge cases)

- **Decision**: on save, GET `<issuer>/.well-known/openid-configuration` through `ProxyConfiguration`
  (`newHttpClientBuilder`, redirects disabled, 10 s connect/15 s total, body ≤ 256 KiB); require `issuer` in the
  document to equal the entered URL exactly and `jwks_uri` to be `https`; fetch the JWKS (≤ 256 KiB, ≤ 32 keys); save
  is refused with the specific reason otherwise. Issuer URLs: `https` scheme, no user-info, no query, no fragment;
  compared for uniqueness after removing one trailing `/`.
  Refresh: `AsyncPeriodicWork` hourly. Unknown `kid` ⇒ at most one forced refresh per provider per 60 s, single-flight
  (concurrent exchanges wait up to 5 s for it, then fail as bad signature). If refresh keeps failing, the last known
  keys stay usable for 24 h after the last successful refresh, then the provider verifies nothing until a refresh
  succeeds. Keys and refresh status are persisted per provider so a restart does not require the issuer to be
  reachable.
- **Presets**: GitHub Actions `https://token.actions.githubusercontent.com` (type GitHub Actions) and GitLab.com
  `https://gitlab.com` (type GitLab CI). GitHub Enterprise Server and self-hosted GitLab are added by URL with the
  matching type.
- **Alternatives**: static key upload (rejected: providers rotate keys); following redirects (rejected: outbound
  request surface must stay at administrator-entered hosts plus the published `jwks_uri`).

## R-07 Token formats and storage

- **Static token** — `jsa_s_` + 64 hex chars from `SecureRandom` (256 bits). Stored: SHA-256 hex, like
  `ApiTokenStore` ("same protection as user API tokens"). Lookup: in-memory map keyed by digest, then constant-time
  compare.
- **Exchanged token** — `jsa_x_<tokenId>_<mac>` where `tokenId` is 128 random bits (hex) and
  `mac = base64url(HMAC-SHA-256(K, "exchange-v1:" + tokenId))`, `K` an `HMACConfidentialKey` under
  `$JENKINS_HOME/secrets`. Stored: the record only (no MAC, no plaintext). Validation: record lookup by `tokenId` in
  memory, recompute MAC, `MessageDigest.isEqual`.
- **Rationale**: FR-036 needs to hand the *same* token to another job of the same run. Deriving the value from the
  record lets the controller do that after any time (and after a restart) without holding plaintext in memory or on
  disk, so no stored file contains a usable credential (SC-011). Revocation = removing the record.
- **Alternatives**: random opaque token with hash at rest + in-memory plaintext reuse cache (rejected: plaintext on
  heap, reuse lost on restart); self-contained signed token (rejected: not revocable, see Complexity Tracking).
- **Persistence timing**: the record file `exchanged-tokens.xml` of the account is rewritten atomically *before* the
  HTTP response is written (FR-041). Expired records are purged hourly and at load.

## R-08 Revocation model (FR-038 – FR-042, SC-007)

- **Decision**: liveness is checked at use, from memory, on every `decide` call — not only when the request is
  authenticated — so long-lived CLI/WebSocket connections lose access on the next permission check.
  - Static token live ⇔ account exists ∧ enabled ∧ token present ∧ now < expiry.
  - Exchanged token live ⇔ account exists ∧ enabled ∧ record present ∧ now < expiry ∧ record.accountId = current
    account id ∧ rule with record.ruleUid exists ∧ rule.fingerprint = record.ruleFingerprint.
  - `fingerprint` = SHA-256 over the rule's provider uids (sorted), conditions and *Limit to*. Name and lifetime are
    not included (FR-039 lists providers, conditions, *Limit to*).
  - Disabling an account **deletes** all its exchanged-token records (so re-enabling cannot revive them, AC 4.4);
    deleting a rule, changing its fingerprint, renaming/moving the folder do the same for the affected records. The
    at-use checks above are the guarantee; the deletions are housekeeping that keeps the list in FR-040 truthful.
  - Accounts have a random immutable `uid`; all token records point at the uid. Deleting an account removes its
    directory and index entries, so a later account with the same id shares nothing (FR-042).
- **Alternatives**: generation counters only (rejected: FR-040 still needs the records); checking only at
  authentication time (rejected: SC-007 on persistent connections).

## R-09 Usage statistics without writes on the check path (FR-018, FR-059, SC-013) **[review]**

- **Decision**: last-used time and use count are `AtomicLong`s in memory, updated on authentication. A periodic task
  writes `usage.xml` for accounts whose counters changed, at most once every 5 minutes per account, and on
  shutdown (`ItemListener#onBeforeShutdown`/`Terminator`). `account.xml` is never written by token checks. After an
  unclean stop up to 5 minutes of statistics may be lost; this is stated on the account page help.
- **Rationale**: FR-059 forbids reading or writing persisted account/user records while validating; FR-018 requires
  statistics. Decoupled, bounded-rate flushing of a separate statistics file satisfies both; write volume is
  independent of request volume.
- **Alternative**: write-through like `ApiTokenStats` (rejected: one write per call at 4,000 calls/min).

## R-10 Privilege rules for management actions (FR-006 – FR-008)

- **Decision** — reconciling FR-006 ("refuse unless the saver holds every granted permission in the grant's folder")
  with the edge case "a second folder owner with less access can still narrow":
  | Change to a grant | Requirement on the acting user | Grantor afterwards |
  |---|---|---|
  | new grant, or permissions added | holds **every** permission of the resulting grant in that folder | acting user |
  | unchanged | none beyond folder-owner rights | acting user if they hold every permission, else unchanged |
  | permissions removed / grant removed | none beyond folder-owner rights | as "unchanged" |
  "Holds" = `rawAcl(folder).hasPermission2(actor, p)`. A folder the actor cannot read cannot be added (the picker only
  lists visible folders and the server re-checks). The refusal lists each `(permission, folder)` pair lacking.
  Create static token / re-enable / reorder rules ⇒ whole current scope. Create or edit a rule ⇒ its *Limit to*, or
  the whole scope when none. Disable, delete, revoke, delete rule, narrow ⇒ folder-owner rights only.
  Reordering is treated as widening because it can change which rule (and scope) a pipeline obtains.
- Administrators (`Jenkins.ADMINISTER`) pass all "holds" checks; their grants are stored with grantor kind
  `ADMINISTRATOR` and are not re-checked per request (FR-012: "bound by administrator access"). Grants from
  configuration as code get kind `CONFIGURATION`, same treatment. The acting user id is still recorded for audit.
- A caller whose authentication is a `ServiceAccountAuthentication` is refused by `ServiceAccountManager` and by the
  provider configuration before any other check (FR-008), in addition to having no route to those pages (R-02).

## R-11 Grantor's continuing access (FR-012)

- **Decision**: for a `USER` grantor, `GrantorAccess` resolves `User.getById(id, false)` → `impersonate2()` and caches
  the resulting `Authentication` for 30 s (bounded map). Lookup failure of any kind (`null` user,
  `UsernameNotFoundException`, realm error) ⇒ permission not conferred. The check is
  `rawAcl(item).hasPermission2(grantorAuth, permission)` on the item being accessed, which also yields the "item
  stricter than its folder" edge case. The account page evaluates the same check per grant on the grant's folder to
  flag grants "not currently in effect" with the instruction to re-save.
- **Consequence accepted**: with realms that cannot resolve users who are not logged in, `impersonate2` falls back to
  `LastGrantedAuthoritiesProperty`; a grantor's lost group membership is then noticed only after their next login.
  This is existing Jenkins impersonation behaviour and is documented.

## R-12 Authentication paths (FR-015) and "no session" (FR-003)

- **Findings**: `BasicHeaderProcessor` iterates `BasicHeaderAuthenticator` extensions and runs the chain inside
  `ACL.as2(auth)` without touching the session. Core has no Bearer handling. The CLI client already supports
  `-bearer` and `-auth` and travels through the normal filter chain for both HTTP and WebSocket (`/cli`,
  `/cli/ws`). `ApiCrumbExclusion` exempts requests flagged by `BasicHeaderApiTokenAuthenticator`.
  `HttpSessionContextIntegrationFilter2` does not persist anonymous-type authentications.
- **Decision**:
  - `ServiceAccountBearerFilter`, first in `SecurityRealm#commonFilters()`: handles `Authorization: Bearer jsa_…`
    only (other bearer values pass through untouched for plugins). Valid ⇒ run the rest of the chain inside
    `ACL.as2(serviceAccountAuth)`; invalid/expired/revoked ⇒ `401` with `WWW-Authenticate: Bearer`, no fall-through
    to the session identity.
  - `ServiceAccountBasicAuthenticator` (`BasicHeaderAuthenticator`, ordinal above the API-token one): user name must
    equal the account's *current* id and password must be a **static** token of that account; exchanged tokens are
    bearer-only (FR-015). If the password has the `jsa_` prefix and does not validate, the authenticator throws
    `BadCredentialsException` so nothing else is tried with it.
  - `ServiceAccountCrumbExclusion` exempts requests the two authenticators flagged, as for API tokens.
  - Each successful authentication fires `SecurityListener.fireAuthenticated2` with a `UserDetails` for the account
    id (FR-053) and increments the per-kind counter (FR-054). `fireLoggedIn` is **not** fired (it is the interactive
    login signal and makes core write user properties).
  - Service accounts cannot be reached through API tokens, SSH keys or remember-me because no `User` record exists
    for them: `ServiceAccountManager` refuses to create an account whose id matches an existing user (via
    `User.getById(id, false)` and the realm's `IdStrategy`), and `User` creation (`User.getOrCreateById`) is refused
    for an id that is a current service-account id (FR-002, edge "Name collisions").
- **Alternatives**: custom header or query parameter (rejected: must work "wherever API tokens work", which is the
  `Authorization` header); accepting exchanged tokens over Basic (rejected by FR-015 wording).

## R-13 Build attribution and build identity (FR-016, FR-051)

- **Decision (cause)**: `ServiceAccountCause extends Cause` — **not** a `UserIdCause`, so nothing resolves it to a
  `User`. Fields: account id, token kind, and for exchanged tokens provider display name, repository, branch,
  workflow, run id (copied from the token record at trigger time). `equals`/`hashCode` cover all fields so causes of
  different pipeline runs are never folded together in the queue (AC 6.4).
  `ParameterizedJobMixIn#getBuildCause` returns it when the caller is a service account, and `Queue#schedule2`
  guarantees it for every other trigger path: if the scheduling authentication is a service account and the
  `CauseAction` has no `ServiceAccountCause`, one is added and a user-less `UserIdCause` is dropped.
- **Decision (identity)** **[review]**: `Queue.Item#authenticate2()` stays as is when no `QueueItemAuthenticator`
  claims the item (default: `SYSTEM`, "build authorization is otherwise unchanged"). When an authenticator returns an
  **anonymous** authentication for an item whose root cause (following `UpstreamCause`) is a `ServiceAccountCause` —
  which is what "run as the user who triggered it" produces for a trigger it cannot map to a user — core substitutes
  a `ServiceAccountAuthentication` bound to the triggering token. The build then has exactly the token's live
  effective scope and loses it when the token is revoked or expires. An authenticator's explicit choice of a named
  user or of `SYSTEM` is not altered.
- **Assumption**: "run as triggering user" strategies live in plugins and look for `UserIdCause`; this could not be
  verified offline. The rule above is safe either way: the service account is never mapped to a user and never to
  more than its scope.

## R-14 Claim normalization details (FR-029, FR-030)

| Normalized | GitHub Actions (`ProviderType.GITHUB_ACTIONS`) | GitLab CI (`ProviderType.GITLAB_CI`) |
|---|---|---|
| pullRequest | `event_name` starts with `pull_request` | `pipeline_source` = `merge_request_event` |
| Repository | `repository` | `project_path` |
| Branch | pull request: `base_ref` if non-empty, else absent; otherwise `ref` minus `refs/heads/` when `ref_type` = `branch`; absent otherwise | `ref` when `ref_type` = `branch` and not a merge-request run; absent otherwise |
| Environment | `environment` | `environment` |
| Event | `event_name` | `pipeline_source`; `merge_request_event` → `pull_request` |
| Workflow | `workflow_ref` with the leading `<repository>/` and the trailing `@<ref>` removed (e.g. `.github/workflows/deploy.yml`) | `ci_config_ref_uri`: text between `//` and the last `@` (e.g. `.gitlab-ci.yml`) |
| Run id (attribution, reuse) | `run_id` (+ `run_attempt` in the reuse key) | `pipeline_id` |

- The pull-request head branch (`head_ref`, GitLab MR source `ref`) is never used as Branch.
- A rule matches a pull-request run only if its Event condition is a **literal** (no `*`) equal to the normalized
  Event **and** that event is a pull-request event; rules with empty or wildcard Event skip pull-request runs with the
  recorded reason "pull-request run requires an explicit pull-request Event".
- **Residual noted for reviewers**: FR-030 defines pull-request runs by event name. GitHub events such as
  `issue_comment` or `workflow_run` can be *caused* by pull-request activity while running the default branch's
  workflow file; they are not pull-request runs under FR-030 and match ordinary rules. Teams restrict these with the
  Event and Workflow conditions; the rule editor's help says so.

## R-15 Rule conditions and globbing (FR-024, FR-025)

- **Decision**: `GlobPattern` compiles to a `java.util.regex.Pattern` with every literal run quoted: `**` → `.*`,
  `*` → `[^/]*`; no other metacharacters; case-sensitive; full match. Maximum pattern length 256.
  Validation on save: Repository required; its first `/`-separated segment contains no `*`; Repository must contain
  at least one `/`; at least one provider selected; names unique per account; lifetime 15 min – 24 h; *Limit to* ⊆
  scope. A set condition with an absent claim does not match (also for `**`).

## R-16 Exchange endpoint behaviour (FR-031 – FR-037)

- **Decision**: `ExchangeAction` is an `UnprotectedRootAction` with URL name `service-accounts`; `doExchange` is
  `@POST`, excluded from crumb checking by a dedicated `CrumbExclusion` for exactly `/service-accounts/exchange`,
  ignores any session or `Authorization` header (the handler runs as anonymous and issues solely on the ID token).
  Body ≤ 32 KiB, `Content-Type: application/json`. Responses are `application/json`, `Cache-Control: no-store`.
- **Order of work**: size/shape → parse JWT → issuer registered → signature → validity window → audience →
  normalize → account lookup → rules in order → reuse or mint → persist → history → respond.
- **Uniform refusal**: unknown account, disabled account and no-match all return `403 {"error":"no matching rule"}`
  and run the same code path over an empty rule list for the first two.
- **Rate limiting**: valid exchanges are never limited. Failures are counted per source address (30/min) and, for
  failures *after* successful verification, per requested account (120/min); beyond the budget the failure response
  becomes `429` with `Retry-After`, is not written to history and is logged at most once per window. Limiter state is
  an LRU-bounded map (10,000 keys).
- **Reuse (FR-036)**: index keyed by (account uid, rule uid, rule fingerprint, provider uid, repository, branch,
  workflow, event, environment, run id, run attempt, issued-scope hash). A hit with ≥ 10 min remaining returns the
  derived value of that record; otherwise a new record is minted. The index is rebuilt from the records at startup.
- **History (FR-048)**: only attempts whose signature verified against a registered provider are recorded
  (verification failures *after* signature — expired, wrong audience — are recorded against the named account if it
  exists; failures before or at signature are logged at `FINE` only). Consecutive entries with the same
  (provider, result, reasons, normalized claims) collapse into one with a count and last-seen time. The fingerprint
  is SHA-256 of the ID token.

## R-17 Folder model, tab and lifecycle (FR-043 – FR-047)

- **Finding**: core has no concrete folder type; "folder" per the spec is any `Item` that is an `ItemGroup`.
  `jenkins.model.Tab` exists (since 2.532) but is rendered only by the experimental job/run pages.
- **Decision**: `FolderServiceAccountsActionFactory` (`TransientActionFactory<AbstractItem>`) adds
  `FolderServiceAccountsAction` (URL name `service-accounts`) to items that are `ItemGroup`s. It extends `Tab` so the
  new page layout shows it as a tab, and, being an `Action` with icon and display name, appears as a side-panel/app
  bar link in the classic layout. The action is returned only to viewers with `Item.READ` on the folder — which is
  already implied by reaching the folder URL, so non-readers get the folder's own 404.
- **Lifecycle**: `ServiceAccountItemListener#onLocationChanged` updates the folder full name of owned accounts and
  of every grant naming the item or a descendant, deletes the owned accounts' exchanged-token records, and saves.
  `onDeleted` removes owned accounts (for the item and all descendants) and strips grants that name them from every
  other account. Both run as `SYSTEM` and write change-history entries attributed to the acting user.
- **Storage keyed by uid**, with the folder full name as data, so a new folder that later takes an old name finds no
  directory, no account and no grant (FR-044).

## R-18 Configuration as code and import (FR-056, FR-057)

- **Decision**: `ServiceAccountsConfiguration extends GlobalConfiguration`, `@Symbol("serviceAccounts")`,
  `GlobalConfigurationCategory.Security`, with data-bound `providers`, `maxExchangedTokenLifetimeMinutes` and
  `accounts` (folder, name, disabled, grants, rules). Core does not depend on the configuration-as-code plugin; the
  plugin's generic data-bound configurator picks this up. Permissions are written as `Item/Read`-style names from the
  fixed FR-005 table; anything else fails binding. Declared accounts replace the declared (folder, name) pairs only;
  accounts created in the UI are untouched. A declared account whose folder does not exist yet is kept as a pending
  declaration and attached when an item with that full name is created. Token values, static-token hashes and
  exchanged-token records are not part of the data-bound model, so they cannot be exported.
- **Import from user**: for each FR-005 permission, propose it when `rawAcl(folder).hasPermission2(userAuth, p)`;
  the administrator edits and saves through the normal create path (grantor kind `ADMINISTRATOR`). Nothing is read
  from or written to the user record.

## R-19 Observability (FR-052 – FR-054)

- **Decision**: `java.util.logging` logger `jenkins.security.serviceaccounts` — management changes at `INFO`
  (actor, account id, action, changed fields; never token values or ID tokens), failed exchanges at `FINE`.
  Change history: last 500 entries per account in `changes.xml`.
  Metrics: `ServiceAccountMetrics` holds `LongAdder`s (exchanges by provider × result, authentications by kind) and
  computes active-account count; exposed read-only to administrators at `manage/service-accounts/api/json` and as a
  small `@Restricted(Beta.class)` Java accessor for metric-exporting plugins. Core has no metrics library, so nothing
  more is bundled.

## R-20 Rendering untrusted claim text (FR-055)

- **Decision**: all views use `<?jelly escape-by-default='true'?>`; claim text is output only through `${…}` in
  element content or attributes handled by Jelly escaping, never through `<j:out>`, never inside inline scripts,
  never as a URL. Values are truncated to 512 characters when stored in history and causes, and control characters
  are replaced with U+FFFD before logging (log-forging) and before storage. `ServiceAccountCause#getShortDescription`
  returns plain text (Jenkins escapes it at render).

## R-21 Testing approach

- **Decision**: test-first for the security matrix. A reusable `ServiceAccountsTestFixture` in the `test` module
  provides a local issuer (generated keys, signed tokens with arbitrary claims, fault injection for key rotation and
  unreachable JWKS) wired through a package-private `KeySource` seam in `ProviderKeyStore`, so no network is needed.
  `ScopeEnforcementTest` is parameterized over access path × authorization strategy × (inside / outside / ancestor /
  root / management URL). Restart scenarios use the harness's restartable-Jenkins extension. Performance criteria
  (SC-008, SC-013) are asserted by a coarse in-JVM test (256 concurrent exchanges; a `SaveableListener` and file
  timestamp check proving zero account/user record writes over 4,000 authenticated calls) and are not CI-gated on
  absolute latency.
