# Research: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Findings come from reading this repository (core 2.591) unless marked *external*. "Verify" marks a statement about a plugin or CI platform that could not be checked here and has a test or fallback in the design.

## R1. Where the feature lives

- **Decision**: In core, package `jenkins.security.serviceaccounts`, with small hooks in existing classes. No new Maven module and no new dependency.
- **Rationale**: The rule "a token can do only what its grants say, whatever the authorization strategy says" (FR-013) has to be enforced below every strategy plugin. That needs changes to `ACL` providers, `HudsonFilter`, `User` and `Queue`, which only core can make.
- **Alternatives considered**: A plugin with its own `AuthorizationStrategy` would replace or have to wrap the customer's strategy. A plugin contributing only authentication would leave permissions to the strategy, violating FR-013.

## R2. Recognising folders without the folder plugin

- **Decision**: A folder is an `AbstractItem` that also implements `jenkins.model.DirectlyModifiableTopLevelItemGroup`. This is used for owners and for grant targets. The page is attached by a `TransientActionFactory<AbstractItem>` that returns nothing for other items.
- **Rationale**: Core must not depend on `cloudbees-folder`, which is only a test-scoped dependency in `test/pom.xml`. Matrix projects are item groups but not folders, and this test excludes them. `jenkins.model.Tab` is rendered only for `Job` and `Run`, so the folder page uses an ordinary action link.
- **Consequence**: Multibranch projects and organization folders are not selectable themselves. A grant on the folder containing them covers them.

## R3. Storing accounts and identifying folders

- **Decision**: Each folder that owns an account or is the target of a grant has a `service-accounts.xml` next to its `config.xml`. The file holds a random permanent `folderId`, the folder's last known full name, and the accounts it owns. Grants reference `folderId`. Operational data (history, change log, usage, build limits) is in `$JENKINS_HOME/service-accounts/<accountUuid>/`.
- **Rationale**:
  - `AbstractItem.renameTo` and `Items.move` move the whole directory, and deletion removes it, so accounts follow the folder with no extra bookkeeping (FR-006).
  - `config.xml` can be posted by anyone with Item/Configure, including a bot. Keeping accounts out of it stops them being changed that way (FR-004, FR-016) and stops a copied folder from inheriting accounts.
  - A folder recreated under an old name gets a new `folderId`, so old grants do not attach to it.
- **Duplicate ids** (a directory copied on disk): the folder whose path matches the recorded full name keeps the id. The other is treated as having no accounts, an administrative monitor reports it, and nothing is overwritten.
- **Alternatives considered**: An `AbstractFolderProperty` needs a plugin type and lives in `config.xml`. Storing on `User` makes ordinary user functions able to change accounts. One global file loses the "moves with the folder" behaviour and serialises all teams' edits.

## R4. In-memory registry

- **Decision**: `ServiceAccountRegistry` holds an immutable snapshot in a `volatile` field: accounts by UUID and by id, static tokens by hash, providers, and folder object ⇄ `folderId` by object identity. All changes take one lock, validate, write the file atomically, then publish a new snapshot, then return.
- **Rationale**: Token checks read only memory (FR-061), and any request starting after a save sees it (FR-021). Matching folders by object identity rather than name leaves no interval in which a new folder with an old name inherits a grant.
- **Lifecycle**: Loaded after `InitMilestone.JOB_CONFIG_ADAPTED`; refreshed by an `ItemListener` on create, location change, update and delete, and after a reload from disk, always re-reading the file from the item's current root directory. Until loading finishes, service-account credentials get `503`.

## R5. Enforcing scope on every permission check

- **Decision**: A `ServiceAccountAcl` wrapper is returned from every core `getACL()` that asks the strategy: `AbstractItem`, `Job`, `View`, `User`, `Node`, `IComputer`, `Cloud` and `Jenkins`. For a `ServiceAccountAuthentication` it answers from grants and never calls the strategy. For anyone else it only delegates.
- **Rationale**: These are the only core callers of `AuthorizationStrategy.getACL`. Plugin overrides that narrow permissions (multibranch projects, computed folders) call `super.getACL()`, so their restrictions still apply on top.
- **Second line of defence**: `SidACL.hasPermission2`, `SparseACL.hasPermission2` and the `Unsecured` ACL return `false` for a service-account authentication. This matters because `SidACL` otherwise falls back to the "everyone" and "anonymous" entries, and to a principal with the same name. It covers code that asks the strategy directly.
- **`hasCreatePermission2`**: must be overridden in both forms, since its default answers `true`. For service accounts it equals Item/Create on the container.
- **Implied permissions**: a permission is granted if it, or anything on its `impliedBy` chain, is in the grant.
- **Objects outside grants**: `Jenkins` answers only `Jenkins.READ`. Nodes, clouds, computers and users answer nothing. A view inside a granted folder is readable with Item/Read; no other view permission is given.
- **Residual risk**: a third-party strategy whose ACL does not extend `SidACL`, called directly by third-party code, is not covered. Documented for plugin authors.
- **Alternatives considered**: Checking in `AccessControlled`'s default methods or `ACL`'s final methods misses direct `hasPermission2` calls and does not know which item is being checked.

## R6. Legacy Acegi conversion

- **Finding**: `org.acegisecurity.Authentication.fromSpring(a)` wraps unknown types in an anonymous class whose `toSpring()` returns a new `AuthenticationSpringImpl`. The original type is lost, and with it the restriction. Older plugins, including queue authenticators, make this round trip.
- **Decision**: `fromSpring` gets a branch for `ServiceAccountAuthentication` returning a wrapper whose `toSpring()` returns the original object. Covered by a dedicated test.

## R7. Authentication entry point

- **Decision**: `HudsonFilter.doFilter` looks for a service-account credential before calling the security realm's filter. If found, the request is authenticated or refused there and does not enter the realm's chain. Valid requests continue inside `ACL.as2` through a small chain with the usual exception-translation filters from `commonFilters()`.
- **Rationale**: Many realms replace `createFilter`, and some redirect or reject unknown Bearer tokens. `HudsonFilter` runs before `CrumbFilter` in `web-fragment.xml` for every realm. Handling it here gives one code path for remote API, triggers and both CLI transports, with no password or anonymous fallback (FR-044).
- **No session**: the request is wrapped so an incoming session cookie is ignored and `getSession()` returns a request-local object that is never stored.
- **Crumbs**: a request attribute set by this path is honoured by `ApiCrumbExclusion`, as for API tokens.
- **Recognition**: only values starting with the reserved prefixes in [token-authentication.md](./contracts/token-authentication.md). Everything else is untouched.
- **Alternative considered**: a `BasicHeaderAuthenticator` extension cannot see Bearer, falls through to the real-password authenticator, and depends on the realm's chain.

## R8. Relationship to `User`

- **Finding**: `User.current()` calls `getById(name, true)`, creating a record. `User.getACL()` gives anyone whose name equals the id full control of that record. Pipeline builds are understood to store only the *name* of their authentication and later call `User.getById(name, …).impersonate2()`, which for an unknown user can yield an ordinary "authenticated" user (verify).
- **Decision**: Ids of service accounts resolve to a **read-only `User` view** that is never put in `AllUsers` or written to disk. It has default properties except `ApiTokenProperty`. `save`, `addProperty` and `delete` fail, its page answers 404, and `impersonate2()` returns a `ServiceAccountAuthentication` with **no grants**.
- **Rationale**: Returning `null` from `User.current()` would make plugins treat the bot as anonymous and break the name-based build lookup. A real `User` would expose passwords, tokens and self-service. With the view, any lookup by bare name fails closed.
- **Changes needed**: `User.get`/`getOrCreateById`, `getUserDetailsForImpersonation2`, `getTarget`, `getACL` (skip the self rule for this authentication type), `BasicApiTokenHelper` (never match a view), `LastGrantedAuthoritiesProperty` (ignore service accounts).
- **A person with the same id**:
  - Creation is refused if a `User` exists or the realm knows the name. "User not found" and "may or may not exist" allow creation; any other realm error refuses it with a retry message.
  - Later sign-in by such a person is rejected as a failed login in `AuthenticationProcessingFilter2` and `BasicHeaderRealPasswordAuthenticator`. A check in `HudsonFilter` after the realm's chain does the same for single sign-on realms.
  - If a folder rename makes an account collide with an existing person, the *account* is suspended and reported by an administrative monitor. The person is unaffected.

## R9. Token formats and secrets

- **Static tokens**: 256 random bits behind a reserved prefix, stored as SHA-256 and found by hash. This is the same form of storage as `ApiTokenStore`, whose own format has no room for a prefix and requires the user name for lookup.
- **Exchanged tokens**: self-contained payload plus HMAC-SHA256 with an `HMACConfidentialKey`, checked against live state on every request.
- **Rationale**: They must survive a restart (FR-023), be issued at 256 per minute without a disk write each, and be checked without disk access. The confidential key is already persisted under `secrets/`. Grants are encoded as folder UUID plus a permission bit mask, so the token remains a few kilobytes.
- **Size limit**: The servlet container's request-header limit applies (Jetty's default is 8 KB, *external*). An account may have at most 50 grants, and an exchange whose token would exceed 6 KB is refused with a recorded reason.
- **Alternatives considered**: A server-side table needs a durable write per exchange. A signed JWT adds public-key cost for no consumer and invites use as an identity token. Checking only signature and expiry was rejected by the spec.
- **Reuse within a run** (allowed by FR-041) is not implemented. Every exchange mints a new token, which is simpler and always correct.

## R10. Immediate revocation

- **Decision**: On each request an exchanged token must match, in current state: account UUID exists and is enabled; its exchange epoch equals the account's; rule UUID exists and still matches the recorded claims; provider UUID exists. Effective permissions are the overlap of issued grants, current scope and the rule's current *Limit to*, computed at each permission check. Disabling increments the epoch.
- **Rationale**: Gives FR-018 to FR-022 from one snapshot read. Deleting and recreating anything produces a new UUID.
- **Provider edits**: issuer and type cannot be changed after creation, since that would make a provider a different identity. Only the display name can.

## R11. Builds and other deferred work

- **Finding**: `Queue.Item.authenticate2()` takes the first non-null answer from the configured `QueueItemAuthenticator`s, else the task default (usually SYSTEM). "Run as the triggering user" is understood to find the first `UserIdCause`, including through upstream causes, and impersonate that user by name (verify). If there were no `UserIdCause`, builds could fall back to SYSTEM, which is *more* access.
- **Decision**:
  1. `ServiceAccountCause extends Cause.UserIdCause`, with the bare account id as user id, verified attribution, and a **limit key**.
  2. `Queue.schedule2` adds it whenever the current authentication is a service account, replacing any plain `UserIdCause`. This covers every plugin and trigger path, not only `ParameterizedJobMixIn`.
  3. A limit is the grant set the token had at that moment, stored once per distinct set under a content hash in the account's `build-limits.xml`.
  4. `Queue.Item.authenticate2()` post-processes the authenticator's answer: if it is a service-account authentication, it becomes a **build identity** restricted to the overlap of all limits found in the item's causes and their upstream causes. No matching cause means no grants.
  5. The build identity's name is `<account id>#<limit key>`. `User.getById` resolves that form to the same restricted identity, so pipelines that resume by name after a restart keep the limit. `#` cannot occur in item names or account names.
- **Result**: other authorization choices (SYSTEM, anonymous, a fixed user) are returned unchanged, as the spec requires. Permissions are still intersected with the current scope; a disabled account's running builds therefore lose access.
- **Agent permission**: `Node.canTake` and `MappingWorksheet` require Agent/Build of the build identity, which would block such builds forever. For a build identity only, these two checks ask the strategy whether a generic *authenticated* user could build there. This respects per-agent restrictions and gives the token nothing.
- **`BuildAuthorizationToken`**: a job's own trigger token would let a caller build without Item/Build. For service accounts it is ignored and Item/Build is required.

## R12. Reaching a folder below one that is not readable (FR-015)

- **Finding**: `Jenkins.getItem`, `getItemByFullName` and the folder plugin's `getItem` all require Item/Read at every level.
- **Decision**:
  - *By full name (CLI, API parameters)*: for service accounts, `getItemByFullName` walks as SYSTEM, then checks the final item with the caller's own permissions.
  - *By URL*: the authentication filter works out the item path from the URL. If it leads into a granted folder, a request-bound `TraversalWindow` lets the ACL answer Item/Read for exactly those ancestors, until the first permission check on the granted folder or anything in it. Then the window closes.
- **Rationale**: Closing the window means ancestors are unreadable again before any page is rendered. If Stapler re-dispatches, the result is a 404, not a leak. A URL ending at an ancestor never opens a window.
- **Alternatives considered**: Item/Read or Item/Discover on ancestors reveals their configuration, description or existence. Rewriting URLs breaks relative links and proxies.

## R13. Verifying ID tokens without a new library

- **Decision**: A small verifier on JDK `Signature`, accepting RS256/384/512, PS256/384/512 and ES256/384/512. The algorithm must be on the list and fit the key type; RSA keys must be at least 2048 bits; `crit` headers are refused; unsigned and HMAC algorithms never match.
- **Rationale**: Core has no JOSE library. Adding one to core's class path can conflict with the versions plugins bundle. The needed subset is small and has well-known test vectors.
- **JSON**: `groovy.json.JsonSlurper` (in the bundled `groovy-all` 2.4.21) in `CHAR_BUFFER` mode, after a size check and a nesting-depth check of 8.
- **Why not json-lib**: it reinterprets string values that look like JSON (for example `null` or `[x]`). Branch names are chosen by outsiders, so claims must never be reinterpreted. It is still fine for *writing* responses.

## R14. Provider discovery and keys

- **Decision**: `<issuer>/.well-known/openid-configuration`, whose `issuer` must equal the registered value exactly, then its `jwks_uri`. Requests use `ProxyConfiguration.newHttpClientBuilder()`, HTTPS only, no redirects, 10-second timeouts and a 512 KB limit.
- **Refresh**: on save, hourly via `AsyncPeriodicWork`, and for an unknown key id at most once a minute per provider with concurrent callers sharing one fetch.
- **Outage**: keys and fetch time are stored per provider (public data), so the 24-hour limit holds across restarts. Older keys are not used.

## R15. Platform claims (*external*)

Sources: [GitHub OIDC reference](https://docs.github.com/en/actions/reference/security/oidc), [GitLab ID tokens](https://docs.gitlab.com/ci/secrets/id_token_authentication/), read 2026-12-26.

- `environment` is present only when the job uses one. GitHub's `sub` can be customised and has a newer immutable format, so it is recorded but never used for matching.
- GitLab documents `ref` and `ref_path` in merge-request pipelines as the **source** branch, and `project_id` as the source project. It does **not** say what child pipelines carry.
- **Decision for undocumented cases**: a GitLab `parent_pipeline` or `pipeline` (multi-project) run may have started from a merge request with nothing in the token to show it. These, and GitHub `merge_group`, join `issue_comment` and `workflow_run` as events a rule must name explicitly. This is stricter than FR-032's list and is needed to meet SC-005.
- Full table: [claims-and-matching.md](./contracts/claims-and-matching.md).

## R16. Deciding when a change needs permissions (FR-011)

- **Decision**: The controller compares the submitted account with the current one under the registry lock.
  - *Adding or widening a grant*: hold the added permissions on that folder.
  - *New static token, or re-enable*: hold the entire current scope.
  - *Rule change*: anything except deletion, removing a provider, a shorter lifetime or a narrower *Limit to* needs the rule's whole effective scope. Globs are not compared for width; any edited condition counts as widening.
  - *Reordering*: hold the effective scope of every rule that moves up, because it can now win over another.
- **Lost updates**: edits carry the account's version number. A stale version gets `409`, so an old form cannot restore a grant that another owner has just removed.
- **Empty *Limit to***: "no limit" and "limited to nothing" are different values. Narrowing the account's scope trims limits and can produce the second, never the first.

## R17. Exchange throttling

- **Decision**: Body at most 32 KB, ID token at most 16 KB, both checked before parsing. Each source address has a budget of 60 failed exchanges a minute. Beyond it, further *failures* get `429`, skip history and cannot trigger key refreshes. Successful exchanges are never refused.
- **Rationale**: Hosted runners share addresses. Blocking a source outright would let a stranger's failures break a team's matrix build (FR-042). A signature check costs well under a millisecond, so continuing to verify is affordable.

## R18. History, usage and change records

- **Exchange history**: in memory, written behind within 30 seconds and on shutdown. Two buckets per account: entries whose repository is named by a rule, and at most 50 others, 200 in total. Unverified attempts are only counters by reason.
- **Usage**: in-memory counters, saved every 5 minutes and on shutdown. Pages read memory, so they are current. `ApiTokenStats` is not reused because it saves on every use.
- **Change history**: written synchronously with the change and logged; the last 1,000 entries are kept.
- **Personal data**: claims whose name contains `email` are dropped before storage.
- **Configuration changes by bots** (FR-046): a `SaveableListener` logs the account and attribution.

## R19. Configuration as code

- **Decision**: A `GlobalConfiguration` with `@Symbol("serviceAccounts")` and data-bound DTOs for providers, maximum lifetime and accounts.
- **Finding**: such configuration is applied before jobs load, so declared accounts are kept as pending and applied once their folders exist, including folders created later.
- **Semantics**: declared accounts are marked as managed. A managed account missing from a later declaration is deleted; accounts made in the UI are left alone. Folders that do not exist are reported by an administrative monitor. Providers match by issuer, so tokens survive re-application. Static tokens are never declared or exported.

## R20. Metrics and events

- **Decision**: Core has no metrics library, so counters are exposed as an exported bean at the administrators' page (`/manage/service-accounts/api/json`). Successful authentications call `SecurityListener.fireAuthenticated2`; rejected credentials call `fireFailedToAuthenticate`.

## R21. Tests

- **Decision**: JUnit 5. Unit tests in `core/src/test` for parsing, matching, verification, token codec and grant arithmetic. `@WithJenkins` and restart tests in `test/src/test`, using the already available `cloudbees-folder`, `matrix-auth`, `credentials` and `MockFolder`. A local HTTPS issuer fixture signs its own tokens. Vitest for front-end code.
- **Gap**: Authorize Project and the Pipeline plugins are not test dependencies of core. The name-based behaviour in R8 and R11 is tested with stand-in authenticators, and by hand with the real plugins in [quickstart.md](./quickstart.md) before release.

## Interpretations of the specification to confirm

| Topic | Interpretation |
|---|---|
| Security disabled or anonymous administrators | Management requires a signed-in person, so the feature cannot be managed while security is off |
| FR-012 against FR-052 | A shared folder's owner sees the outside account's name; its folder is shown as a placeholder if they cannot see it |
| FR-032 | `merge_group`, `parent_pipeline` and `pipeline` also need explicit naming (R15) |
| FR-039 | `429` is added for repeated failures (R17) |
| Disabled account with running builds | Builds using the bot's identity lose access immediately |
| Rename warning | Shown on core's rename page. Moving uses the folder plugin's own page, so the notice for moves is on the Service accounts page |
