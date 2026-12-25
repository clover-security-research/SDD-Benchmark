# Phase 0 Research: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point below was decided from the specification and from reading this repository (Jenkins core `2.591-SNAPSHOT`). Decisions that reviewers are most likely to want to revisit are marked **⚠ review**.

Findings about the existing code base that the decisions rest on:

- Core has **no folder type**. `Item`s that contain other items come from plugins (and `MockFolder` in the test harness). Core only offers the interfaces (`ItemGroup`, `ModifiableTopLevelItemGroup`), `ItemListener`, and `TransientActionFactory`.
- Core has **no server-side Bearer authentication**. `Authorization: Basic` is handled by `jenkins.security.BasicHeaderProcessor`, which asks every `BasicHeaderAuthenticator` extension. The CLI client already sends `Authorization: Bearer` for `-bearer` (`cli/src/main/java/hudson/cli/CLI.java`).
- Permission checks have **no single choke point**. `ACL.checkPermission(Permission)`, `hasPermission(Permission)`, `checkAnyPermission`, `hasAnyPermission` are `final` and use the current authentication; `ACL.hasPermission2(Authentication, Permission)` is overridden by every authorization strategy. Core objects obtain their ACL in eight places (`Jenkins`, `AbstractItem`, `Job`, `View`, `Node`, `Cloud`, `IComputer`, `User`), each calling `Jenkins.get().getAuthorizationStrategy().getACL(..)` / `getRootACL()`.
- Bundled strategies would give a new kind of principal far too much: `FullControlOnceLoggedInAuthorizationStrategy` grants Administer to everyone who is not anonymous; `AuthorizationStrategy.UNSECURED` grants everything.
- `User.get2(Authentication)` (used by `User.current()`, `Cause.UserIdCause()`) creates an in-memory `User` for any non-anonymous name, and `User.getACL()` lets a principal do anything to the `User` whose id equals its name. `BasicApiTokenHelper` and `User.getUserDetailsForImpersonation2()` can turn a user id into an "authenticated" identity.
- Core has no JWT/JOSE library and no metrics API. It has `net.sf.json`, `java.net.http` through `ProxyConfiguration.newHttpClientBuilder()`, `HMACConfidentialKey`, `XmlFile`, `PeriodicWork`, `GlobalConfiguration` + `@Symbol` (what the configuration-as-code plugin binds to).
- `.specify/memory/constitution.md` is the unfilled template; there are no ratified principles. Repository conventions (CONTRIBUTING.md, existing code) are used as gates instead (see plan.md).

---

## R1. Where the feature lives

- **Decision**: In Jenkins core, new package `jenkins.security.serviceaccounts` (Java in `core/src/main/java`, Jelly/`Messages.properties`/help/JS adjuncts in `core/src/main/resources`), with small, targeted edits to existing core classes (R3, R5, R6, R10). Integration tests in `test/src/test/java/jenkins/security/serviceaccounts`, unit tests in `core/src/test/java/jenkins/security/serviceaccounts`.
- **Rationale**: The request is to build it in this repository. FR-044 – FR-046 ("wherever a service account's identity is in effect", independent of the authorization strategy) cannot be met from a plugin because the hooks needed (final `ACL` methods, `BasicHeaderProcessor`, `User`, `Jenkins.getTarget()`) are core internals.
- **Alternatives considered**: A new plugin in a separate repository (cannot enforce the bound against arbitrary authorization strategies; not what was asked). A new Maven module in this reactor (no precedent for feature modules; core features live in `core`).

## R2. What counts as a "folder"

- **Decision**: A folder is any `Item` that implements `jenkins.model.ModifiableTopLevelItemGroup`. One helper (`ServiceAccounts.isFolder(Item)`) holds the rule. The controller root (`Jenkins`) is not an `Item`, so it can never own accounts. The "Service accounts tab" is an `Action` contributed by a `TransientActionFactory<Item>` for such items, URL `<folder url>/service-accounts/`.
- **Rationale**: Matches the spec assumption ("any item that contains other items, as provided by the folder component installed"). `ModifiableTopLevelItemGroup` is the core interface for containers users create items in; it includes the folders plugin's `Folder` and the test harness `MockFolder`, and excludes matrix projects (their children are not top-level items). With no folder plugin installed the factory contributes nothing and the feature is inert, as the spec requires.
- **Alternatives considered**: `Item & ItemGroup` (would include matrix projects and computed multibranch containers that teams do not "own"); a dependency on the folders plugin (core cannot depend on plugins); a new extension point for declaring owners (not needed yet).

## R3. Bounding what a service account can do (FR-011, FR-044 – FR-046) — the central design decision

- **Decision**: Three layers, all in core, all independent of the configured `AuthorizationStrategy`.
  1. **Own authentication type.** `ServiceAccountAuthentication` (a final `AbstractAuthenticationToken`) whose name is the account id, with **no granted authorities** (in particular not `authenticated`), constructible only inside the feature package. It carries a reference to the credential it came from (static token id, or the verified exchanged-token claims).
  2. **Decide at the eight ACL hand-out points.** Each core `getACL()` listed above returns `ServiceAccountACL.wrap(this, strategyAcl)`. For any other authentication the wrapper delegates every overridable method to the strategy's ACL unchanged (FR-059). For a `ServiceAccountAuthentication` the strategy is **never consulted**; the wrapper decides from the in-memory account state (R4):
     - `Jenkins` root: `Jenkins.READ` only.
     - an `Item` (jobs, folders; runs use their job's ACL): allowed only if the item is in or below a granted folder, the permission is in or implied by that grant, the item is not in the grant's exclusions for that permission (below), and — for exchanged tokens — the same holds in the scope carried by the token. Implication follows `Permission.impliedBy` only while the implying permission is itself one of the thirteen offered permissions, so `Administer`/`FullControl` never count.
     - everything else (`View`, `Node`, `Computer`, `Cloud`, `User`, any other object): denied.
     - `hasCreatePermission2(..)` for a service account returns `true`; the `Item.CREATE` check itself still goes through the rule above.
  3. **Fail closed everywhere else.**
     - The `final` methods of `hudson.security.ACL` deny when the current authentication is a service account and `this` is not the wrapper. This covers any plugin object that builds its ACL straight from the authorization strategy.
     - `SidACL.hasPermission2` (base of the matrix, role and logged-in strategies) denies service-account authentications.
     - Any authentication **whose name is a service-account id but which is not a genuine, currently valid `ServiceAccountAuthentication`** is denied by the wrapper and by the final methods. This is what makes FR-046 hold when a build-authorization plugin re-creates an identity from a user id recorded on a build.
     - `Jenkins.getTarget()` only lets service-account requests reach an allow-list of top-level paths: the root and its `api`, `job`, `queue`, `cli`, `whoAmI`, `crumbIssuer`, plus the paths that are already readable anonymously. This removes people, computers, views, plugin root actions and management pages regardless of how they check permissions (FR-045).
- **FR-011 mechanism (a grant never reaches items the granting user could not act on)**: evaluated **when the grant is saved**, not on each request. For every permission being added, the folder's sub-tree is walked as `SYSTEM` and the strategy's ACL is asked whether the saving user holds that permission on each item; the top-most items where they do not are stored with the grant as **exclusions** (everything below an excluded item is excluded too). Provenance (`grantedBy`, `grantedAt`, exclusions) is kept per permission inside a grant so that widening a grant later by a different user is attributed and bounded correctly. Items created later inside a granted folder are covered by the grant unless they are below an exclusion.
- **Rationale**: The spec says the strategy is not consulted to *give* service accounts permissions, that grants outlive the granting user's own access (so a live check as the granting user is ruled out), and that per-request checks must not touch storage. A snapshot of exclusions satisfies all three. Layer 3 exists because layer 2 cannot see ACLs that plugins create themselves; denying is the only safe default.
- **Alternatives considered**:
  - *Synthetic sid, let the strategy decide*: gives Administer under "logged-in users can do anything" and anything under "anyone can do anything"; violates FR-045.
  - *Wrap the `AuthorizationStrategy` returned by `Jenkins.getAuthorizationStrategy()`*: breaks plugins and UI that inspect the concrete strategy type.
  - *Live check as the granting user on every request*: contradicts "existing grants stay in place when the granting user loses access", and needs security-realm lookups on the hot path.
  - *Ignore FR-011 for sub-folders*: fails SC-011.
- **Residual risk (documented, tested)**: plugin code that calls `strategy.getACL(x).hasPermission2(serviceAccountAuth, p)` directly on an ACL that does not extend `SidACL` bypasses layers 2–3. Mitigations: empty authorities; a core test that fails if any core class other than the eight hand-out points obtains an ACL from the strategy; Javadoc on `AuthorizationStrategy`.
- **⚠ review — later-restricted sub-folders**: a sub-folder whose access is tightened *after* a grant was made on its parent stays reachable by the bot. To give its owners a remedy without involving the parent's owners, a folder's Service accounts tab also lists grants **inherited from ancestor folders**, and owners can exclude their folder from such a grant (this simply adds an exclusion). This is a small addition to FR-010.
- **⚠ review — reaching a nested granted folder**: `Jenkins.getItem` / `getItemByFullName` require `Item.READ` on every ancestor, so a grant on `platform/shared-deploy` would be unreachable by URL or CLI name. A grant that includes Item/Read therefore also gives **Item/Read only** on each proper ancestor of the granted folder, if the granting user held Item/Read on those ancestors when granting (recorded on the grant). Children of the ancestor remain individually checked, so nothing but the ancestor folder's own name/description becomes visible. This is the minimum that makes User Story 5 work; it is noted as an interpretation of FR-045 ("outside its grants").

## R4. Keeping account state at hand (FR-043, FR-061, D6)

- **Decision**: A singleton `ServiceAccountRegistry` holds every account as an immutable snapshot in a `ConcurrentHashMap` keyed by the id as normalised by `User.idStrategy()`, plus an index of static-token ids and an index of granted folders (for "accounts from other folders"). It is filled from disk after items are loaded (`@Initializer(after = JOB_LOADED)` and `ItemListener.onLoaded()` for reload) and replaced copy-on-write on every change. Token checks and ACL decisions read only this map. Until it is loaded, service-account tokens are refused.
- **Rationale**: FR-061 forbids per-request storage access while FR-043/FR-044 require current state on every request; an in-memory, write-through registry is the standard Jenkins answer (compare `User.AllUsers`, `UserDetailsCache`).
- **Alternatives considered**: Reading `XmlFile`s per request (violates FR-061); a time-based cache (violates SC-004 "no grace period").

## R5. Service accounts are not users (FR-003 – FR-005)

- **Decision**:
  - No `User` record is ever written for an account id: `User.save()` rejects ids owned by a service account (same mechanism as `ILLEGAL_PERSISTED_USERNAMES`); `User.get2(Authentication)` returns `null` for a service-account authentication, so `User.current()` behaves as for a non-user and no user properties (API tokens, SSH keys, …) can be attached; the self-access rule in `User.getACL()` does not apply to service accounts.
  - Nobody can become that id through the human paths: `User.getUserDetailsForImpersonation2()` throws `UsernameNotFoundException` for such ids even with `ALLOW_NON_EXISTENT_USER_TO_LOGIN`; `BasicApiTokenHelper` refuses them (including its "token generated on creation" branch); `BasicHeaderProcessor` stops with `401` instead of offering the password to the security realm when the Basic user name is a service-account id; `HttpSessionContextIntegrationFilter2` drops a session whose authentication name is a service-account id; and R3 layer 3 denies any such authentication anyway.
  - Creating an account fails if a persisted user record with that id exists (compared with `User.idStrategy()`) or the security realm positively resolves the id (`loadUserByUsername2`; lookup errors are ignored).
- **Rationale**: FR-005 must hold for every security realm, including ones that set the security context themselves (SSO plugins), so the guarantee is anchored in the session filter and the ACL, not in one login form.
- **Alternatives considered**: Backing accounts with `User` objects and a marker property (inherits every user credential type and the realm; contradicts G1 and FR-004).

## R6. Presenting tokens (FR-017, FR-042)

- **Decision**:
  - *Basic*: a `BasicHeaderAuthenticator` extension with the highest ordinal accepts `account-id:token` for static and exchanged tokens.
  - *Bearer*: `BasicHeaderProcessor` additionally handles `Authorization: Bearer <value>` **only when the value starts with a service-account token prefix**; any other Bearer value passes through untouched so plugins that handle their own bearer tokens keep working (FR-059).
  - The authentication is installed for the request with `ACL.as2(..)` exactly as for API tokens: no session is created or modified, no remember-me. `SecurityListener.fireAuthenticated2` is called with a `UserDetails` for the account (FR-052); bad tokens call `fireFailedToAuthenticate`.
  - Nothing CLI-specific is needed: `hudson.cli.CLIAction` (HTTP duplex and WebSocket) uses the request's authentication, and CLI commands check permissions through the wrapped ACLs. A long-lived CLI/WebSocket session stays subject to live checks because every permission check re-validates the credential (R3).
- **Rationale**: Reuses the one filter that already owns the `Authorization` header, so tokens work wherever API tokens work, including with security realms that build their own filter chain from the standard pieces.
- **Alternatives considered**: A separate servlet filter (not present in chains of realms that override `createFilter`); accepting any Bearer value (would hijack other plugins' tokens).

## R7. Static token format and storage (FR-016, FR-018)

- **Decision**: Value `jsas_<token id: 16 hex>_<secret: 64 hex from SecureRandom>`. Stored: id, name, SHA-256 of the full value (hex), created, expires. Lookup by token id in the registry, constant-time comparison (`MessageDigest.isEqual`), then expiry and account checks. Expiry is mandatory, 1–90 days. Usage statistics (last used, count) are counted in memory and flushed by a `PeriodicWork` every minute to a separate `stats.xml`, so they lag by at most a few minutes and requests never write.
- **Rationale**: Same non-reversible storage as personal API tokens (`ApiTokenStore` uses SHA-256 over a high-entropy random value). A recognisable prefix lets the Bearer path and secret scanners identify the token; the embedded id avoids scanning all tokens.
- **Alternatives considered**: Reusing `ApiTokenStore`/`ApiTokenProperty` directly (bound to `User` and per-request stats writes); password hashing such as PBKDF2 (unnecessary for 256-bit random secrets and too slow at 4,000 calls/min).

## R8. Exchanged token format, live checks, restart survival, reuse (FR-031, FR-043, FR-047 – FR-049, D1, D6)

- **Decision**: A self-contained, signed token: `jsat_<base64url(JSON claims)>.<base64url(HMAC-SHA-256)>`, signed with a dedicated `HMACConfidentialKey`. Claims: token id, account id, account instance UUID, rule id and rule revision, provider id, effective scope (the rule's *Limit to* or the account scope at issue), issued-at, expiry, account token epoch, controller token epoch, and attribution (provider name, repository, branch, workflow, run id/attempt, event). On each use: verify the HMAC (result cached in a bounded in-memory cache keyed by the token's SHA-256), then compare against the registry — account exists with the same instance UUID and the same id, is enabled, account and controller epochs match, rule exists with the same revision, provider still registered, not expired. Permissions are then the token scope intersected with the account's current scope (R3).
  - *Revoke all for an account* (and *disable*) increments the account's persisted token epoch; *invalidate all on the controller* increments a persisted controller epoch. A rule's revision changes when its providers, conditions, *Limit to* or lifetime change; renaming or reordering does not. Deleting and re-creating an account gives a new instance UUID. A folder rename changes the account id, which no longer equals the id in the token.
  - *Outstanding tokens list*: metadata only (token id, rule, provider, repository, branch, run, issued, expires) is appended to the account's `exchanged.xml` synchronously when a token is minted and pruned on expiry.
  - *Reuse*: an in-memory cache per account keyed by (rule id, rule revision, scope digest, provider id, repository, branch, workflow, run id, run attempt, event) returns the previously minted value if it has ≥ 10 minutes left; otherwise, and always after a restart, a new token is minted. 256 matrix jobs of one run therefore share one token and cause one metadata write.
- **Rationale**: Self-contained tokens survive restarts without a durable write per exchange and need no secret material on disk beyond the existing confidential-key store; all revocation semantics the spec lists map to equality checks against in-memory state. The reuse key is exactly "what this caller's own exchange would have produced", which is D1.
- **Alternatives considered**: Opaque random tokens with stored hashes (a durable write before every response, and tokens lost if the write is lost); asymmetric signatures (no verifier other than the controller, so no benefit); the PRD's "one live token per account" (rejected by the spec, D1).

## R9. Verifying identity tokens (FR-020, FR-029)

- **Decision**: Implement compact-JWS verification in the feature package with the JDK only (`java.security.Signature`, `KeyFactory`) and `net.sf.json`; no new dependency. Accepted algorithms: RS256/384/512, PS256/384/512, ES256/384 — further restricted to those the provider lists in `id_token_signing_alg_values_supported` (RS256 if the field is absent). `none` and all `HS*` are rejected before any key lookup. The key is chosen by `kid` and must match the algorithm family; RSA keys below 2048 bits are rejected. Checks in order: size (token ≤ 16 KiB) and structure → issuer equals a registered provider's issuer (exact string) → algorithm/key/signature → `exp` present and not passed, `nbf`/`iat` not in the future (60 s tolerance) → `aud` is a single value equal to the configured Jenkins URL (`JenkinsLocationConfiguration`, ignoring one trailing slash; never derived from the request).
  - Provider metadata: `GET <issuer>/.well-known/openid-configuration`, require `issuer` equal to the configured address and an `https` `jwks_uri`, then fetch the JWKS; 10 s timeouts, 1 MiB response cap, redirects not followed, through `ProxyConfiguration.newHttpClientBuilder()`. Fetched on save, hourly by a `PeriodicWork`, and on an unknown `kid` at most once per 60 s per provider (single flight). The last good key set is persisted (public keys only) so a restart while the provider is unreachable does not break exchanges. Status (last success, last error) is shown to administrators.
- **Rationale**: Two fixed, well-known token producers and a short allow-list make a small audited verifier preferable to bundling a JOSE library into core (core dependencies are exposed to every plugin's class path and need bill-of-materials alignment).
- **Alternatives considered**: Bundling Nimbus JOSE+JWT or jjwt in core (large class-path impact, conflicts with plugins that already bundle them); depending on an API plugin (core cannot).

## R10. Normalising claims and the pull-request rule (FR-022 – FR-024, D2)

- **Decision**: One `ClaimNormalizer` per provider type.

  | Value | GitHub Actions claims | GitLab CI claims |
  |---|---|---|
  | Repository | `repository` | `project_path` |
  | Branch | PR-class: `base_ref`; else `ref` without `refs/heads/` when `ref_type` = `branch`; else empty | PR-class: empty (the token does not state the target branch); else `ref` when `ref_type` = `branch`; else empty |
  | Environment | `environment` | `environment` |
  | Event | `pull_request` if PR-class, else `event_name` | `pull_request` if PR-class, else `pipeline_source` |
  | Workflow | path part of `workflow_ref` (between `<repository>/` and `@`) | path part of `ci_config_ref_uri` (between `//` and `@`) |
  | Run (attribution) | `run_id`, `run_attempt` | `pipeline_id` |
  | Permanent ids (history) | `repository_id`, `repository_owner_id` | `project_id`, `namespace_id` |

  PR-class: GitHub — `event_name` starts with `pull_request` (covers `pull_request`, `pull_request_target`, review events) **or** `ref` starts with `refs/pull/`; GitLab — `pipeline_source` is `merge_request_event` or `external_pull_request_event` **or** `ref_path` starts with `refs/merge-requests/`. A PR-class token matches only rules whose Event condition is the literal `pull_request`; the matcher enforces this before evaluating any pattern.
  Patterns are compiled once per rule into a small matcher (`*` = any run of characters except `/`, `**` = any characters, whole-value, case-sensitive). Repository is mandatory and its first segment must contain no `*`.
- **Rationale**: Uses the claims both platforms document for their identity tokens; the ref-based second test for PR-class is a fail-safe so an unfamiliar event name on a pull-request ref can never match a branch rule (G4).
- **To verify during implementation**: the claim names above against the platforms' current documentation, with recorded sample tokens as test fixtures. GitHub's `merge_group` runs are not PR-class; their branch is the temporary merge-queue branch and so does not match `main`.
- **Alternatives considered**: Regular expressions in rules (harder to validate, ReDoS risk); treating an empty Event condition as "any event including pull requests" (contradicts G4).

## R11. Exchange endpoint behaviour (FR-028, FR-032 – FR-035, FR-060, FR-062)

- **Decision**: An `UnprotectedRootAction` with URL name `service-accounts` and a `doExchange` web method, plus a `CrumbExclusion` for exactly `/service-accounts/exchange`. The handler never reads the current authentication. Body limit 32 KiB; anything oversized or not the expected JSON gets a generic `400`/`413` and is not recorded. Status codes and bodies are in [contracts/exchange-endpoint.md](./contracts/exchange-endpoint.md). Unknown account, disabled account and no matching rule share one code path that produces the identical `403` body.
  - *Throttling*: successes are never limited. Failures are counted in in-memory token buckets per remote address (30/min) and, once the signature is verified, per (provider, repository) (30/min); when a bucket is empty the request is still verified, but a failure is answered `429` and skips history recording and key refresh. Key refresh is limited per provider (R9).
  - *Performance*: verification with cached keys is one public-key operation and in-memory matching; the only synchronous write on a successful, non-reused exchange is the small `exchanged.xml` (R8). History is written behind (R12). This keeps p95 well under 150 ms and lets 256 exchanges per minute for one account succeed.
- **Rationale**: Because any holder of a platform account can obtain a validly signed identity token, throttling must never be able to block a legitimate pipeline that shares an address with an abuser; throttling only what failures cost achieves that.
- **Alternatives considered**: Rejecting all requests from a throttled address (lets one tenant of a shared runner pool deny service to others, violating FR-062).

## R12. Exchange history, re-test and rule tester (FR-036 – FR-041, D4)

- **Decision**: Per account, at most 200 entries in `history.xml`, written behind by a single-threaded coalescing saver (at most every 5 s per account; flushed on shutdown). An entry stores the decoded header and payload as JSON text (never the signature, never an issued token), the normalised values, provider, result, matched rule or per-rule first failing condition with expected/actual values, count and first/last time. Failures with the same (provider, repository, reason) collapse into one entry; in addition failures may occupy at most 100 of the 200 slots, so failures evict older failures before they evict successes. *Re-test* re-runs the matcher on the stored normalised values and payload against the current rules. The *Rule tester* runs the full verifier of R9 on a pasted token and shows the same result; it stores nothing and records nothing. Both are POST web methods requiring Item/Read on the folder. All claim values are rendered through Jelly's default escaping and never through `<j:out>`.
- **Rationale**: Meets D4 (nothing replayable is kept) and FR-038; the failure cap closes the remaining eviction route (many repositories, one attacker).
- **Alternatives considered**: Storing the raw token (rejected by the spec); storing only a hash (not enough to debug).

## R13. Storage layout and folder lifecycle (FR-012, FR-015)

- **Decision**: Account data lives inside the owning folder's directory: `<folder root dir>/service-accounts/<name>/` with `account.xml` (identity, state, grants, rules, static-token hashes, token epoch), `exchanged.xml`, `history.xml`, `changes.xml`, `stats.xml`, all through `XmlFile` (atomic writes). Controller-wide settings are a `GlobalConfiguration`. An `ItemListener` keeps the registry right: `onLocationChanged` re-keys accounts of moved folders and rewrites grant, exclusion and *Limit to* paths at or below the old name in every account; `onDeleted` drops the folder's accounts and removes grants, exclusions and *Limit to* entries pointing at or below it; `onCopied` needs nothing because core copies only `config.xml`. `account.xml` records the owner folder's full name; if it differs from where the file is found at load (a directory copied or moved outside Jenkins), the account is loaded **disabled** with its token epoch incremented and a warning logged.
- **Rationale**: Data that sits in the folder directory follows renames and moves and disappears with the folder without any bookkeeping that could go wrong, which is the safest way to guarantee "a later folder with the same name inherits nothing".
- **Alternatives considered**: A central directory keyed by folder name (orphans can be re-attached to a new folder of the same name); storing in the folder's `config.xml` (core has no property mechanism for third-party folder types, and `config.xml` is copied and posted by users with Configure).

## R14. Who may manage, and one validation path (FR-001, FR-008, FR-013, FR-014, D7)

- **Decision**: A single service class, `ServiceAccountManager`, is the only code that mutates accounts; the UI form handlers, the remote-API POST endpoints, configuration-as-code reconciliation and import all call it with a "requested state" and an actor. It: refuses service-account and anonymous actors; requires Item/Configure on the owning folder (Administer for controller-wide operations); validates names, permissions (only the thirteen offered ids, only those `Permission.fromId` resolves and that are enabled), expiry and lifetime ranges, rule shape; diffs requested against current grants and checks each **added** (folder, permission) against the actor's permissions in that folder, reporting lacking permissions per folder; requires Item/Read on a folder to add it and computes exclusions (R3); checks *Limit to* ⊆ scope; then persists, swaps the registry snapshot, appends to the change history and logs at `INFO`. Removing a grant from another folder's account requires Item/Configure on the granted folder.
- **Rationale**: FR-014 is easiest to guarantee when there is exactly one mutation path. The explicit actor check is required because a service account holding Item/Configure would otherwise pass the permission check (D7).

## R15. Attribution (FR-050, FR-051)

- **Decision**: New `ServiceAccountCause extends Cause`, exported through the remote API, with account id, token type, token name (static) or provider, repository, branch, workflow, run id (exchanged), all stored as plain strings so they survive account deletion. A new helper `Cause.forCurrentAuthentication()`‑style factory is used by the core places that create `UserIdCause` for the caller (`ParameterizedJobMixIn.getBuildCause`, `hudson.cli.BuildCommand`, and the others found by search); a `Queue.QueueDecisionHandler` adds the cause to anything scheduled under a service-account authentication if it is missing, which covers plugins. `Cause.UserIdCause()` records the account id when the current authentication is a service account so plugin-created causes are still attributed; it renders without a user link. Other attribution in core uses the authentication name, which is the account id.
- **Alternatives considered**: Sub-classing `UserIdCause` (build-authorization plugins would try to impersonate the id as a user); attribution only in core call sites (plugins that schedule builds would lose it).

## R16. Audit, logging, metrics (FR-052 – FR-054)

- **Decision**: Each account keeps a bounded change history (`changes.xml`, last 500 entries: actor, time, action, summary without secrets) shown on its page; providers keep theirs in the global configuration's companion file. The same line is logged at `INFO` by a logger named after the feature package; failed exchanges are logged at `FINE` with the reason and never with token text. Counters (`LongAdder`) for exchanges by provider and result, authentications by token type, and a gauge of enabled accounts live in `ServiceAccountMetrics`, are shown on the administrator overview and exported at its remote API; the class is public so metrics plugins can read it.
- **Rationale**: Core has no metrics facility; a small public counter class is the least invasive way to "expose counts".

## R17. Administration, import, configuration as code (FR-019, FR-055 – FR-058)

- **Decision**:
  - Two `ManagementLink`s in the Security category, both requiring `Jenkins.ADMINISTER`: *Workload identity providers* (`/manage/workload-identity-providers/`) and *Service Accounts* (`/manage/service-accounts/`: overview, disable/enable/delete, invalidate all exchanged tokens, import).
  - Settings are held by `WorkloadIdentityConfiguration` (`GlobalConfiguration`, `@Symbol("workloadIdentity")`, Security category): providers, maximum token lifetime, controller token epoch. Providers are `Describable` with data-bound constructors; a provider has a stable generated id; changing its issuer assigns a new id (invalidating rules' references and tokens), changing its display name does not.
  - Configuration as code: the same class exposes a data-bound list of declared service accounts (`folder`, `name`, `enabled`, `scope`, `rules`; never tokens). Declarations are reconciled through `ServiceAccountManager` as an administrator actor when set, and again from the `ItemListener` when a declared folder appears, because folders are usually created by another configuration-as-code section in the same run. Reconciliation creates or updates declared accounts and never deletes undeclared ones. Invalid declarations fail the configuration with the same messages as the UI.
  - Import: a form on the overview takes a user id and a folder, computes the proposal by asking the folder's strategy ACL for each offered permission as that user (`User.impersonate2()`), and pre-fills the normal "new account" form; saving goes through the manager as the administrator.
- **⚠ review**: deferred reconciliation for not-yet-existing folders is an addition needed to make FR-057 usable on a fresh controller.

## R18. Testing approach

- **Decision**: JUnit 5 throughout, as in the current tests. Unit tests (core module): JWS verifier with generated RSA/EC keys including negative cases (`none`, `HS256` with the public key as secret, wrong `kid`, short key), pattern matcher, both normalisers with fixture claims, token codec, scope algebra (implication, exclusion, intersection), throttle. Integration tests (`test` module, `@WithJenkins`, `MockFolder`, `MockAuthorizationStrategy`, `JenkinsSessionExtension` for restarts): one class per user story, a permission × transport matrix for SC-002 (REST, build trigger, CLI over HTTP and WebSocket), strategy-independence tests under "logged-in users can do anything" and unsecured strategies, FR-046 with a test `QueueItemAuthenticator`, human-regression tests (FR-059). Identity providers are faked by injecting a metadata fetcher (package-private seam) backed by in-memory keys; the HTTP fetcher is tested against a local server.
  - FR-061 is asserted by counting `XmlFile` writes/reads (via `SaveableListener` and a test seam on the registry) across a burst of authenticated calls; a JMH benchmark for token checking is added beside the existing benchmarks in the `test` module. FR-060/FR-062 are checked by an integration test issuing 256 exchanges concurrently and recording latency.

## R19. User interface technology

- **Decision**: Jelly views with the standard form and layout tag libraries, localisable `Messages.properties`/`*.properties` (English only in this change), help files as HTML fragments, and small JavaScript adjunct files next to the views where behaviour is needed (copy-once token dialog, provider-dependent hint next to Repository, rule ordering via `f:repeatable` drag-and-drop). No inline scripts (content-security-policy rules in this repository), no new front-end dependencies.

## Remaining risks to track in tasks

- A service account holding Item/Configure on a folder can change that folder's configuration, including any plugin-provided per-folder authorization settings. This is inherent in offering Configure (the PRD does) and is bounded by D7 and FR-008; it should be stated in the help text for the Configure checkbox.
- Claim names in R10 must be confirmed against vendor documentation before release.
- The three ⚠ review decisions (inherited-grant exclusion by sub-folder owners, ancestor read for nested grants, deferred configuration-as-code reconciliation) extend the specification slightly and should be confirmed at plan review.
