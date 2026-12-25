# Phase 0 Research: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout (2.591-SNAPSHOT), the current sources of the Folders and Configuration-as-Code plugins, GitHub's OIDC reference, and GitLab's ID-token documentation and token-generation source. Nothing was compiled: this environment has no JDK or Maven.

Decisions marked **⚑** go beyond, or interpret, the specification and should be confirmed at design review.

## R1. Where the feature lives

- **Decision**: In Jenkins core, in a new package `jenkins.security.serviceaccounts`, with small hooks in existing core classes. The Folders plugin stays optional. A *folder* is recognised structurally as a `TopLevelItem` that is an `ItemGroup` and not a `Job`. The folder that *owns* accounts must also be a `ModifiableTopLevelItemGroup`, which the plugin's `Folder` is and a multibranch project is not.
- **Rationale**: Enforcement must sit in `getACL()`, `User`, `BasicHeaderProcessor` and `acegisecurity.Authentication`, which a plugin cannot change. `cloudbees-folder` is already a dependency of the `test` module.
- **Alternatives considered**: A plugin (cannot enforce FR-040 against arbitrary authorization strategies). A folder property (core cannot compile against the plugin).

## R2. Enforcing scope (FR-040, FR-042, FR-046)

- **Decision**: Three layers.
  1. **Every core `getACL()` that asks the authorization strategy** (`AbstractItem`, `Job`, `View`, `Node`, `Cloud`, `IComputer`, `User`, `Jenkins`) returns the strategy's ACL wrapped in `ServiceAccountACL`, which knows the object being protected. For a service account it decides alone and never consults the strategy; for anyone else it delegates. `Run` already delegates to its job, and `AbstractFolder` inherits `AbstractItem.getACL()`.
  2. **Strategy ACLs refuse service accounts**: `SidACL.hasPermission2`, `SparseACL.hasPermission2` and the `UNSECURED` ACL return false for them. This covers code that calls the strategy directly.
  3. **Recognition does not depend on the Java type alone**: `ServiceAccountAccess.of(Authentication)` accepts a `ServiceAccountAuthentication`, or any authentication whose *name* is a service account id, which is then given the account's current scope.
- **Rationale**: The strategy can grant a great deal by default. `FullControlOnceLoggedInAuthorizationStrategy` gives `EVERYONE` Administer, so one missed path means full control. Layer 3 matters because `org.acegisecurity.Authentication.fromSpring()` wraps unknown types in an anonymous class whose `toSpring()` does **not** return the original: a plugin doing `ACL.impersonate(Jenkins.getAuthentication())` would otherwise shed the restriction. `fromSpring` also gets a branch that preserves the original object, so an exchanged token's narrower access survives the round trip.
- Wrapping is unconditional. Skipping it when no accounts exist would let a request in progress fall through to the strategy after its account is deleted.
- **Alternatives considered**: Wrapping `Jenkins.getAuthorizationStrategy()` (breaks `instanceof` in plugins). Checking in `ACL.checkPermission` (an `ACL` does not know its object). Registering the bot with the strategy (contradicts FR-040).

## R3. Evaluating a permission

- **Decision**: `covers(grants, item, p)` is true when some grant's folder is the item or an ancestor of it, and `p` or a permission on its `impliedBy` chain is in the grant. An exchanged token is allowed only if `covers` holds for **all** of: the access it was issued with, the account's current scope, and the rule's current *Limit to*. Evaluation happens on each check against an immutable in-memory snapshot. A disabled or deleted account covers nothing.
- **Rationale**: Three independent checks are an exact intersection and need no set arithmetic over nested folders. Live evaluation also stops long-running CLI commands after a revocation.
- Other objects: `Jenkins` gives Overall/Read only. Nodes, clouds, computers and users give nothing; for users this overrides the rule that a user fully controls their own record (FR-015). A view gives View/Read only if its owner is a covered folder.
- Token expiry is checked when a request authenticates, not on each permission check, so a request cannot fail half-way through.

## R4. Addressing items through parent folders (FR-041)

- **Finding**: `Jenkins.getItem`, `AbstractFolder.getItem` and `getItemByFullName` require Item/Read on **every** parent. Simply granting Read on parents would expose their description, health and views through `/api/json`. In addition, `ModelObject` is `@StaplerAccessibleType`, so `/job/platform/job/shared-deploy/parent/api/json` and `/view/x/owner/…` can route *back up* to a parent.
- **Decision**: Item/Read on an uncovered parent is true only while addressing something covered:
  - inside `Jenkins.getItemByFullName`/`getItem(path, context)`, which open a thread-local addressing scope naming the target and check the final item without it; or
  - when the request path is at or below the URL of a covered folder under that parent **and** no covered item has been reached yet in `StaplerRequest2.getAncestors()`.

  As a second barrier, `Api` and `StaplerDispatchValidator` refuse a service-account request when the last item in the ancestor chain is not covered. `ResourceDomainRootAction` passes its real target path into the addressing scope, because the visible request path there is `/static-files/…`.
- **Consequence**: Service accounts can use an item's canonical `/job/a/job/b` address. Addresses through a parent's view (`/view/all/job/a`) return 404 when `a` is not covered.
- **Alternatives considered**: Item/Discover on parents (throws rather than traverses). Read on parents (leaks).

## R5. Storage and identity

- **Decision**: One directory per account, `$JENKINS_HOME/serviceAccounts/<uuid>/`, plus one shared `folders.xml` that maps short random folder references to current full names. Scopes, rules, owners and tokens refer to folders only by reference. The account id is computed as `<folder full name>/<name>`. The user record holds only an invisible `ServiceAccountUserProperty` with the account UUID.
- **Rationale**: Folder items have no permanent id. With the table, a rename or move is one atomic write, live tokens follow it, and deleting a folder drops its reference, so a new folder of the same name inherits nothing (FR-008, FR-009). `ItemListener.onLocationChanged` and `onDeleted` fire for nested items.
- A folder missing after startup (removed while Jenkins was down) has its reference permanently retired; its accounts are quarantined, listed to administrators, and never reattached by name.
- A rename replaces the user record, since `User.id` is final. If the new id collides with a person, the account is disabled and flagged.
- Revocation-type changes take effect in memory first and are then persisted before the response; if persisting fails, the caller sees an error and the reduction stays active. Changes that widen access are persisted first.
- If a user record says it is a service account but its account file is missing or unreadable, impersonation and authentication are refused.

## R6. Static tokens (FR-016 to FR-018, FR-061)

- **Decision**: Reuse `ApiTokenStore` inside the account's configuration for generation and SHA-256 hashing. The displayed value is `jsas_<account uuid, 32 hex>_<34-character ApiTokenStore token>`. A wrapper stores the exact expiry instant and the creator. Usage is kept in memory and flushed every 5 minutes and at shutdown.
- **Rationale**: The embedded UUID gives a direct lookup when Bearer is used without a user name. `HashedToken` expiry is a date that stays valid through its last day, which alone would allow slightly more than 90 days. `ApiTokenStats` saves on **every** use, which FR-061 forbids; the flush interval means a crash can lose up to 5 minutes of usage data. The `jsa` prefixes also help secret scanners.
- **Alternatives considered**: `ApiTokenProperty` on the user record (its owner and administrators can mint tokens there, unlimited by scope or expiry; it is disabled for these records instead).

## R7. Exchanged tokens (FR-036, FR-037, FR-042 to FR-045)

- **Decision**: Self-contained and signed: `jsax_<base64url payload>.<base64url HMAC-SHA256>`, using a dedicated `HMACConfidentialKey`. The payload carries account UUID, the account's *revocation epoch*, rule UUID, provider UUID, issued access, normalized claims, run id, issue time and expiry. Nothing is stored per token.
- Checks on each request, all in memory: MAC, expiry, account exists and is enabled, epoch equal, rule exists, provider exists and is still selected, and the rule's conditions still match the recorded claims.
- The epoch is a random value regenerated on every disable, not a counter. A counter could repeat after restoring a backup.
- **⚑ Tokens are never reused.** FR-037 permits reuse; issuing costs one HMAC and no I/O, so 256 jobs simply get 256 tokens and the sharing risk in D1 disappears.
- **Size**: Jetty's default header limit is 8 KiB. Permissions are encoded as a bit mask over stable codes, folder references are 11 characters, a scope is limited to 50 grants, and each normalized claim to 512 bytes. Exchange refuses to issue a token above 5,500 characters.
- **Alternatives considered**: Opaque random tokens stored on disk (a write per exchange). A JWT format (invites generic JWT handlers to claim it, and brings algorithm negotiation).

## R8. Accepting tokens (FR-018, FR-039)

- **Decision**: Extend `BasicHeaderProcessor`, ahead of the existing authenticators:

  | Request | Behaviour |
  |---|---|
  | `Bearer jsas_…` or `Bearer jsax_…` | Handled here. Invalid → 401 |
  | Any other Bearer | Passed on untouched |
  | Basic whose password starts with `jsas_`/`jsax_`, or whose user name is a service account id | Handled here only. Invalid or mismatched id → 401; never tried as a password |

- It runs even if a session exists, never writes to the session, and sets the `BasicHeaderApiTokenAuthenticator` request attribute, so `ApiCrumbExclusion` treats it like an API token.
- **Rationale**: This filter is in the default chain and is inherited by `ApiTokenFilter`. The CLI over HTTP and WebSocket already sends `-auth` as Basic and `-bearer` as Bearer, so no CLI change is needed.
- **Limits**: As with user API tokens, nothing is authenticated if security is disabled, or if a security realm replaces the filter chain and omits this filter.
- **Also required**: `BasicHeaderProcessor` logs the whole `Authorization` header at FINE when Base64 decoding fails. That would log tokens (FR-051), so the value is removed from the message.

## R9. Keeping people and bots apart (FR-002, FR-003, FR-015)

- **Decision**: Refuse human authentication as a service account's id at `AuthenticationProcessingFilter2`, `HttpSessionContextIntegrationFilter2` (checked on every request, so it also covers realms with their own login flow such as SSO), and the real-password authenticator. Creation is refused if a user record exists under the controller's `IdStrategy`, or if the realm can look the name up.
- `User.getUserDetailsForImpersonation2()`/`impersonate` return a `ServiceAccountAuthentication` with the current scope and never ask the realm. `User.get2()` does not create a record for a deleted service account.
- Every `ApiTokenProperty` web method, and user configuration in general, refuses service-account records, and refuses callers who are service accounts.
- `User.getUrl()` returns the account page for these records: an id containing `/` would need `%2F` in the path, which servlet containers reject by default.
- `User.rekey()` rebuilds the id index. If a changed `IdStrategy` makes two ids equal, neither is accepted by name until renamed.

## R10. Builds that run as the triggering identity (FR-046)

- **Decision**: `impersonate2()` gives such builds the account's current scope and disabled state. **⚑** Additionally, `Queue.Item.authenticate2()` narrows the result to the issued access recorded in the build's cause when the resolved identity is the same account.
- **Rationale**: Without the narrowing, a pull-request token limited to `pr-checks` could start a build there that then runs with the account's **full** scope, undermining G4. When queued builds are merged, access is the intersection.
- **Residual risk**: A plugin that bypasses `Queue.Item.authenticate2()` gets the full account scope, which FR-046 permits. Documentation should advise separate accounts for pull requests and deployment.
- **Found during implementation**: `Node.canTake` and `MappingWorksheet` require Agent/Build for the identity of a build. Service accounts have nothing on agents ([contract](./contracts/token-authentication.md); permissions on agents are a non-goal), so a build that runs as one stays in the queue with that explanation. **Decision**: leave it so and document it. An exception would let service accounts run on every agent, including restricted ones. The narrowing above still matters for everything that evaluates the identity of a queued item, and for plugins that authenticate builds.

## R11. Attribution (FR-047)

- **Decision**: `ServiceAccountCause extends Cause.UserIdCause`, attached by a `QueueDecisionHandler`. If the current authentication is a service account, plain `UserIdCause`s for it are replaced; if no cause of ours is present, one is added.
- **Rationale**: Causes are created in many places (`ParameterizedJobMixIn`, `BuildCommand`, plugins such as Replay); the queue is the single point they share. Subclassing keeps plugins that look for `UserIdCause` working. Provenance takes part in `equals`/`hashCode`, because `CauseAction` counts equal causes and would otherwise merge two pipelines.
- Item changes are logged at INFO by an `ItemListener`. `User.current()` already returns the account, so audit plugins see it.

## R12. JWT verification (FR-032, FR-033)

- **Decision**: Implement a small verifier on JCA. Accept RS256/384/512 and ES256/384 only. The algorithm must fit the key type and the JWK's `alg` if present; RSA keys need at least 2048 bits; tokens with a `crit` header are refused. `iss` is read before verification only to select the provider by exact string; no other claim is used first. A key is selected by `kid`; with no `kid`, only if exactly one key is compatible.
- `aud` must be a string or one-element array equal to `JenkinsLocationConfiguration.getUrl()` ignoring one trailing slash. `Jenkins.getRootUrl()` must **not** be used: it falls back to the request's Host header.
- **JSON parsing**: `groovy.json.JsonSlurper` from the bundled `groovy-all`, behind size and nesting limits, and `JsonOutput` for responses. json-lib, used elsewhere in core, converts strings that look like arrays, objects or `null` into other types, which is unsafe for claims.
- **Rationale**: GitHub and GitLab both sign with RS256. The code is small and avoids a new core dependency that every plugin would inherit.
- **Alternatives considered**: `nimbus-jose-jwt` or Jackson in core (new exposed libraries; conflicts with existing API plugins).

## R13. Provider keys (FR-020, FR-021)

- **Decision**: Fetch `<issuer>/.well-known/openid-configuration` and its `jwks_uri` with `ProxyConfiguration.newHttpClientBuilder()`: HTTPS only, no redirects, 10-second timeout, 1 MiB limit, issuer must be identical. Refresh hourly with `AsyncPeriodicWork`. An unknown `kid` triggers one refresh shared by all waiting requests, at most once per minute per provider.
- The last good keys and fetch time are saved, so a restart during a provider outage does not break exchange; they are unusable after 24 hours.
- Type and issuer cannot be changed after creation. Changing them means a new provider with a new UUID.

## R14. Claim normalization (FR-029, FR-030)

- **Finding**: GitLab's token generator reports, for a child of a merge-request pipeline, `pipeline_source: parent_pipeline`, the merge request's *source branch* as `ref`, and `ref_path: refs/heads/<source branch>`. **No claim reveals the merge request**, so FR-030's listed signals cannot meet US4 scenario 5.
- **Decision ⚑**: Treat every GitLab `parent_pipeline` run as a pull-request run. Also treat a run as one if `job_project_path` or `source_project_path` is present and differs from `project_path`, which occurs only for merge requests from forks.
- **Cost**: Child pipelines of ordinary `main` pipelines need a rule with Event `pull_request`, or should exchange in the parent pipeline. This must be documented and appears in the history reason. The alternative is to let merge-request code match rules without an Event, which breaks G4.
- Pull-request refs are looked for in `ref`, `ref_path`, `workflow_ref` and `ci_config_ref_uri`.
- For merge requests from forks, `project_path` is the *fork*. A rule for the main repository therefore does not match them, which is the safe result.
- **Workflow path**: the text between the repository prefix (`owner/repo/` or `…//`) and `@refs/`. If `@refs/` occurs more than once the value is ambiguous and Workflow is unset. GitLab sends null when the configuration is in another project; Workflow is then unset.

## R15. Rule matching (FR-023 to FR-026)

- **Decision**: A purpose-written matcher with no regular expressions: `*` matches any run of characters except `/`, `**` any run including `/`. It is linear in pattern × value and cannot backtrack exponentially. A value containing `*` is a glob; there is no escape syntax. Repository needs at least two segments, the first without `*`.
- Pull-request runs are checked first: unless Event has no `*` and equals the event name, the rule fails with "does not apply to pull requests".

## R16. Who may grant (FR-011 to FR-015)

- **Decision**: A single `ServiceAccountManager` performs all changes and all checks. Web methods, import and configuration as code call it and do no checks of their own. A scope change that is a subset of the current scope, folder by folder, needs FR-011 rights only; otherwise every grant is checked in full. Any edit to a rule, including a rename, counts as granting. Reordering checks the access of every rule in the list.
- **⚑ Subfolders are checked too**: when granting, the person must hold the permissions on every folder *below* the granted folder that exists at that time. A grant covers descendants, and strategies such as matrix-auth can block inheritance on a restricted subfolder. Checking only the grant's own folder, as FR-012 words it, would let its owner reach that subfolder through a bot and violate SC-005. Subfolders the person cannot see are reported as "a folder below X" without a name. Subfolders restricted later fall under the spec's point-in-time assumption.
- Service-account callers are refused before anything else.

## R17. Configuration as code (FR-019, FR-059)

- **Finding**: The plugin only discovers descriptors with `getGlobalConfigPage() != null`, and it names the root element after the category. `unclassified.workloadIdentityProviders` therefore needs category *Unclassified*, which would put the form on *System*, not under *Security* as FR-019 requires.
- **Decision**: Two `GlobalConfiguration`s in *Unclassified*, with symbols `workloadIdentityProviders` and `serviceAccounts`. A `DescriptorVisibilityFilter` hides them from the System page; the plugin does not apply that filter. A `ManagementLink` in category `SECURITY` displays the providers form.
- **⚑** `serviceAccounts` is expressed as `unclassified.serviceAccounts.folders[]`, because folders have no configuration element in core.
- The plugin applies configuration before items are loaded, so entries for folders that do not exist yet are kept and applied on `ItemListener.onLoaded`/`onCreated`. Accounts, rules and providers are matched by name or issuer, which preserves their UUIDs; applying twice changes nothing and invalidates no token. Unlisted accounts are left alone.

## R18. Exchange endpoint, history and abuse (FR-031, FR-034, FR-038, FR-052 to FR-054)

- **Decision**: An `UnprotectedRootAction` at `service-accounts`, with a `CrumbExclusion` for exactly `/service-accounts/exchange`. `Jenkins.getDynamic` prefers root actions to management links, so below `/manage` this action leads on to the global list, which has the same URL name. Body limit 64 KiB. Work per request is bounded (one signature check, no disk I/O), so there is no request-count limit that could reject legitimate jobs.
- Order: parse → root URL → provider → signature and time and audience → account → rules. Specific errors come only from steps before the account is looked up. Unknown, disabled and non-matching accounts produce an identical 403.
- History is a pair of in-memory rings (200 successes, 200 failures) written at most every 10 seconds and at shutdown; a crash can lose up to 10 seconds. Repeats from the same run with the same result are merged. Unverified attempts only increment a counter for a fixed set of reasons.
- The fingerprint is SHA-256 of the received token. Values under keys containing `email`, and any value that is an e-mail address, are masked.

## R19. User interface

- **Decision**: A `TransientActionFactory` adds *Service accounts* to folders. Pages are Jelly with core taglibs, and behaviour in a new webpack entry `src/main/js/pages/service-accounts`, with no inline scripts (CSP). Claims are rendered as escaped text only. Two `ManagementLink`s in category Security cover providers and the global list.

## R20. Metrics, feature flag, compatibility

- **Metrics (FR-050)**: Core has no metrics library, so `ServiceAccountMetrics` keeps counters exposed to administrators through the remote API of the global list. A metrics plugin can read them.
- **Flag**: `SystemProperties` `jenkins.security.serviceaccounts.ServiceAccounts.enabled`, default false during development and changed to true in the last task. When off, there is no UI and no exchange, tokens are refused, and accounts have no permissions; protections on their ids and records remain. The per-user `experimentalflags` mechanism is unsuitable for a security feature.
- **Downgrade**: An older Jenkins ignores `serviceAccounts/` and rejects both token types. It would treat the leftover user records as ordinary users without credentials.

## R21. Constitution

`.specify/memory/constitution.md` is the unfilled template and defines no principles. The gates in [plan.md](./plan.md) come from `CONTRIBUTING.md` and the pull request template. The template was not edited.
