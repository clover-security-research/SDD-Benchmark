# Research: Service Accounts & Keyless Pipeline Access

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

Findings come from reading this checkout, the current sources of the Folders, Matrix Authorization, Role Strategy, Pipeline: Groovy and Authorize Project plugins, and GitHub's and GitLab's ID-token documentation. Nothing was compiled: no JDK or Maven is installed in the planning environment. Items to prove early are listed under [Early proofs](#early-proofs).

The PRD itself is not in the repository; only what the spec quotes from it was available.

## R1. Where the code lives

- **Decision**: Everything goes in `jenkins-core`, in a new package `jenkins.security.serviceaccounts`, plus small hooks in existing core classes. No plugin change is needed to ship. A "folder" is any `AbstractItem & TopLevelItem & ItemGroup` that is not a `Job`, so core gains no dependency on the Folders plugin.
- **Rationale**: The hard requirements (authentication filter, permission decisions, path resolution, `User` behaviour) can only be met in core. `AbstractFolder` no longer overrides `getACL()`, and `ProjectMatrixAuthorizationStrategy` resolves folder permissions itself, so guarding core's `getACL()` covers real folders. `TransientActionFactory<AbstractItem>` adds the tab without a plugin.
- **Alternatives**: A separate plugin cannot intercept `getACL()` or resolve paths below hidden parents. `AbstractFolderProperty` storage needs the plugin, is copied with the folder, and can be written by anyone who can post the folder's `config.xml`, which breaks FR-006, FR-007 and FR-011.

## R2. Storage and folder identity

- **Decision**: Store data in `<folder root dir>/service-accounts/`, separate from the folder's `config.xml`. Every folder that owns an account or is granted to one gets a random, permanent `folderId` in `service-accounts/folder.xml`. Grants reference the `folderId`, never the path. Accounts, rules, providers and static tokens also have permanent UUIDs.
- **Rationale**: Renaming and moving a folder moves its directory; deleting it removes the directory; `ItemGroupMixIn.copy` copies only `config.xml`. FR-007 therefore holds from the layout itself rather than from a listener having run. A new folder with an old name has a new id, so it inherits nothing.
- **Duplicate ids** (someone copied a directory by hand): neither folder resolves, and an administrative monitor reports it.
- **Alternatives**: Path-based grants updated by listeners fail open when an event is missed. `users/` storage would make accounts human-like records (FR-003, FR-061).

## R3. Making permission decisions

- **Decision**: Introduce `ServiceAccountAuthentication` with no granted authorities. Core's `getACL()` methods (`AbstractItem`, `Job`, `Node`, `User`, `View`, `Cloud`, `IComputer`, `Jenkins`) return `ServiceAccountAcl.guard(this, strategyAcl)`. For a service account the guard answers from the scope alone; for anyone else it delegates every method, including both `hasCreatePermission2` overloads.
- **No wrapper unless needed**: `guard` returns the original ACL object while no service account exists and the caller is not one. Controllers not using the feature see no change (FR-062).
- **Fail closed**: `SidACL.hasPermission2` and the `Unsecured` ACL return `false` for a service account. Matrix and role strategies are built on `SidACL`, so code calling a strategy directly gets a refusal, not `anonymous` or `authenticated` rights.
- **Live**: The authentication holds a ticket, not a permission list. Each decision reads the current in-memory registry snapshot, so FR-020 also holds for open CLI connections.
- **Residual risk**: A third-party `AuthorizationStrategy` with its own non-`SidACL` ACL, called directly by a plugin instead of through `getACL()`, is outside the guard. Documented for plugin authors.
- **Alternatives**: Wrapping `Jenkins.getAuthorizationStrategy()` breaks `instanceof` checks in plugins. A dedicated strategy would replace the administrator's own.

## R4. Reaching items below hidden parents (FR-015)

- **Finding**: `Jenkins.getItem`, `AbstractFolder.getItem` and `Jenkins.getItemByFullName` all need Item/Read on every parent. Granting that on parents would expose their description, properties and listing.
- **Decision**: Never report Item/Read on a parent outside the scope. Instead:
  - `Jenkins.getItemByFullName`, for a service account, walks the path as SYSTEM and applies the normal Read/Discover check to the final item only. This serves the CLI and in-process callers.
  - `Jenkins.getTarget()`, for a service account requesting `/job/…` whose first segment is not readable, returns a `ServiceAccountPathResolver`. It exposes only `getJob(String)`, which returns the real item once in scope, another resolver while still on the way to a grant, and otherwise `null` (404).
- **Rationale**: The parent object is never handed out, so nothing about it can leak. Hidden and missing paths look the same.
- **Alternatives**: Thread-local "resolving" flags on Item/Read also affect listings. Filtering views on parents is an allow-list that must be kept complete for ever.
- **Note**: `/view/<name>/job/…` is not a normal path and stays unavailable. An item's own full display name still contains its parents' display names.

## R5. The `User` record of a service account

- **Finding**: `User.current()` creates a `User` for any authenticated name, `User.getACL()` gives every user full control of themselves, and `ApiTokenProperty` allows token creation when ids match.
- **Decision**: For a registered account id, `User` returns a transient record that is never loaded from or saved to disk, whose full name is shown as "`<id>` (service account)". `User.save()` skips it. `User.getACL()` does not apply the self rule to a service-account caller. `ApiTokenProperty` refuses to create tokens when either the caller or the target is a service account, in the endpoints and in the Java methods, and `BasicApiTokenHelper` ignores such ids.
- **Impersonation by name**: `User.impersonate2()` for an account returns an *unbound* authentication with Overall/Read and no item access, because a name does not say which token is meant. See R9.
- **Realm collisions (FR-003)**: `HudsonFilter` wraps the chain that runs after all realm filters, whatever realm is used. If the resulting authentication is not a `ServiceAccountAuthentication` but its name equals an account id, the session is dropped and the request gets 401. Sign-up in the built-in realm rejects such ids.

## R6. Token formats

- **Static**: `12` + 32 hex characters. This is the existing user-token format (2-character version + 128-bit hex secret, SHA-256 hash, one-time display) with a new version number; user tokens use `11`. The version makes an expired, revoked or orphaned token recognisable, so FR-047 can refuse it outright without keeping records of every revoked token.
- **Exchanged**: `jsa_` + base64url(payload) + `.` + base64url(HMAC-SHA256), keyed by a dedicated `HMACConfidentialKey`. It is self-contained: issuing one needs no synchronous write, and it survives restarts.
- **Issued access in the payload**: the exact intersection of the scope and *Limit to* at issue time, as folder ids with permission bits. Without it, widening an account later would widen old tokens (FR-017).
- **Size**: at most 32 grants per scope and 1,200 bytes of normalized claims keep the worst case near 4 KB, about 5.5 KB as HTTP Basic, below the default 8 KB header limit.
- **Alternatives**: `11` for static tokens makes a revoked one indistinguishable from a human's. JWT-formatted Jenkins tokens invite confusion with ID tokens. A server-side token store needs a write per exchange.

## R7. Checking a token

- **Decision**: A new `ServiceAccountTokenFilter` runs in `HudsonFilter`, in front of the filter of the security realm, so it covers every realm, including those that replace the whole chain (the legacy realm and "None"). Accepted requests go through `SecurityRealm.commonFilters()` instead of the realm's filter. It looks only at `Bearer jsa_…`, `Bearer 12<32 hex>`, and Basic where the user name is an account id or the password is proven to be a service-account token (hash on record, or valid signature). Anything else passes through untouched, so a person whose password merely looks like a token can still sign in.
- A recognised credential either authenticates or gets 401; it never continues. Success uses `ACL.as2` (no session), sets the attribute that `ApiCrumbExclusion` already checks, and calls `SecurityListener.fireAuthenticated2`. `LastGrantedAuthoritiesProperty` saves only on `loggedIn`, which is not fired.
- **Revocation**: account UUID, enabled flag, `epoch` (raised on every disable), rule UUID, provider UUID and the rule's current conditions are checked in memory. Changes are written to disk first, then published by swapping an immutable snapshot.
- Core has no Bearer support today; the PRD assumed it did.

## R8. Verifying ID tokens

- **Decision**: Use the JDK (`java.security.Signature`) with a small fixed set: RS256/384/512 with RSA keys of at least 2048 bits, and ES256/384/512. The algorithm must match the key type, so `none` and `HS*` are impossible. Parse JSON with `groovy.json.JsonSlurperClassic` from the bundled `groovy-all`, after a size and nesting check.
- **Rationale**: GitHub and GitLab publish RSA keys. Core ships no JWT library; adding one risks class conflicts with plugins that bundle their own. `net.sf.json` is unsuitable because it reinterprets string values such as `"null"` or `"[a]"`, and claims are externally controlled strings.
- **Order**: size, structure, algorithm, registered issuer, key id, time and audience, then signature. No claim is *used* before the signature passes.
- **Audience**: `JenkinsLocationConfiguration.getUrl()`. `Jenkins.getRootUrl()` must not be used because it falls back to request headers.
- **Fetching**: `ProxyConfiguration.newHttpClientBuilder()`, HTTPS only, redirects off, 10 s timeout, 1 MB limit. Refresh hourly; an unknown key id triggers at most one refresh per provider per minute, shared by all callers. Keys are usable for 24 hours after the last successful fetch and are kept on disk for restarts.

## R9. Builds started by service accounts (FR-022, FR-048)

- **Finding**: Authorize Project finds the root `UserIdCause`, calls `User.get(id)` and then `impersonate2()`. Pipeline stores only the user *name* and calls `impersonate2()` on it. Both drop the token's limits, so a pull-request token's build would get the full scope if `impersonate2()` returned it.
- **Decision**:
  - A `QueueDecisionHandler` replaces the causes naming the account with a `ServiceAccountCause` (a `UserIdCause` subclass) carrying the ticket. This covers the remote API, CLI, Replay and triggers without touching each one.
  - `Queue.Item.authenticate2()` post-processes the configured authenticator's answer. If the root user cause is a `ServiceAccountCause` and the answer is that account or anonymous, it substitutes a build authentication limited by the ticket. Folded queue items use the intersection of all tickets. Default SYSTEM builds are unchanged.
  - Build authentications do not expire with the token but stay subject to every other live check.
- **Known limit**: Inside a *Pipeline* run as the triggering user, steps that act on Jenkins get no item access, because Pipeline restores the user by name. This is safe and satisfies "no more access than the token", but is stricter than necessary. A later change in Pipeline: Groovy can restore the ticket.
- **Agents**: `Node.canTake` and `MappingWorksheet` check Agent/Build for the build's identity. Service accounts cannot hold it, so such builds would wait for ever. For these two scheduler checks only, the strategy is asked about a plain `authenticated` principal with the account's name. Tokens never gain Agent/Build.

## R10. Resource domain

- **Finding**: With a resource root URL configured, artifact downloads redirect to a URL that stores the user name and later impersonates it, which would refuse service accounts (R5).
- **Decision**: `DirectoryBrowserSupport` serves service-account requests directly from the main domain with the existing restrictive CSP header, as when no resource domain is configured.

## R11. Pull-request detection

- **GitHub**: a pull-request run if `event_name` starts with `pull_request`, `base_ref` or `head_ref` is non-empty, or `ref` starts with `refs/pull/`. `workflow_run` and `issue_comment` run default-branch code with a plain branch ref and are not.
- **GitLab finding**: In a merge-request pipeline, `ref`, `ref_type` and `ref_path` describe the **source branch** as an ordinary branch. Only `pipeline_source` reveals the merge request. A child pipeline reports `parent_pipeline` instead, so a child of a merge request from a branch named `main` looks exactly like a child of a push to `main`.
- **Decision**: On GitLab a run is a pull-request run if `pipeline_source` is `merge_request_event` or `external_pull_request_event`; or it is `parent_pipeline` or `pipeline`; or a ref starts with `refs/merge-requests/`; or `job_project_path` or `source_project_path` is present and differs from `project_path`; or `ref_type`/`ref_path` are missing or inconsistent.
- **Consequence**: GitLab child and multi-project downstream pipelines cannot exchange, since `parent_pipeline` is not a pull-request event name a rule can select. FR-034 requires this: their claims do not establish a plain ref. The history says so and advises exchanging in the parent pipeline.
- **Workflow claim**: the text after the last `@refs/` is removed. If the path belongs to another repository, the claim counts as missing.

## R12. Patterns

- **Decision**: A small linear matcher over `*` and `**`, not `java.util.regex`. Claim values are attacker-influenced, and generated regular expressions with several wildcards can backtrack badly.

## R13. Delegation check (FR-011 to FR-013)

- **Decision**: All changes go through `ServiceAccountManager`, called by the UI, Configuration as Code and import. It rejects service-account callers first, then checks folder ownership, then checks each permission of the *whole resulting scope* on each grant's folder and on every item below it (`Items.allItems2` as SYSTEM, evaluated against the caller).
- Rule changes and reordering always need the check, as the spec says, even when they look narrowing. Items the caller cannot see are reported only as "an item in this folder that you cannot see".
- **Deleting a folder**: A bot holding Item/Delete could delete accounts by deleting their folder. `ItemListener.onCheckDelete` refuses deletion by a service account when the subtree contains any service account (FR-006). Renaming and moving such a folder, which would change account ids, are refused in the same way.

## R14. History, usage and flood control

- **Decision**: Three separate bounded lists per account: verified attempts from repositories some rule names (200), other verified attempts (50), and unverified attempts (50, time and reason only). Entries with the same run and result are merged. Writes are batched for up to 5 seconds and flushed on shutdown; a crash can lose that window.
- Static-token usage uses in-memory counters saved every minute if changed. `ApiTokenStats` is not reused because it writes on each use.
- Live exchanged tokens are listed from per-run issue records, not from the history, so a 12-hour token does not drop off.
- **Rate limit**: Failed verifications are counted per remote address (120 a minute). Beyond that, requests from the address share two verification slots without waiting and otherwise get 429. Valid jobs behind the same proxy still nearly always succeed, because a verification takes well under a millisecond of CPU.
- **Measured** with `ServiceAccountLoadTest` (32 parallel clients and the controller in one JVM on a shared 192-core Linux machine, Java 21, so indicative only): 256 exchanges in 0.2 s, median 15 to 20 ms, 95th percentile 46 to 55 ms, slowest 77 ms; 4,000 API calls in 1.5 s, median 5 ms, 95th percentile 37 ms, with no file written and no file read in `$JENKINS_HOME`. No change to locking, writing or parsing was needed.

## R15. Configuration as Code

- **Finding**: Configuration as Code runs before jobs are loaded, and folders are often created later by Job DSL.
- **Decision**: `ServiceAccountsConfiguration` (`GlobalConfiguration`, symbol `serviceAccounts`) holds providers, the maximum lifetime and declared accounts. Declared accounts are applied once items are loaded, or when their folder is created. Undeclared accounts are left alone. Each declaration replaces what is still waiting from the previous one, and an account with its rules is saved in one step, so an invalid declaration changes nothing (except that `enabled: false` takes effect at once). Providers that are out of reach are retried hourly, never because of a folder event. Failures appear in an administrative monitor and the log. Static tokens have no property, so they can be neither set nor exported.

## R16. Metrics and audit log

- **Finding**: Core has no metrics library.
- **Decision**: In-memory counters exposed through a `@Restricted(Beta)` Java API and the administration page's remote API, for a metrics plugin to adapt.
- For FR-049, the token filter logs every request with a method other than GET/HEAD/OPTIONS, and a `CLIListener` logs every CLI command name, with the account and run. This covers all changes without instrumenting each one. CLI arguments and query strings are not logged because they may hold secrets.

## R17. Feature flag

- **Decision**: System property `jenkins.security.serviceaccounts.ServiceAccounts.enabled`, default `false` until complete. While off, the UI and endpoint are absent and **recognised tokens are still refused** rather than treated as anonymous. `UserExperimentalFlag` is per user and unsuitable.

## Early proofs

Prove these with tests before building on them:

1. Stapler dispatch through `ServiceAccountPathResolver`: URLs, `@AncestorInPath` and redirects work although `Jenkins` is absent from the ancestor list.
2. `getACL()` guarding with the real `cloudbees-folder` and `matrix-auth` plugins (both already test dependencies).
3. Queue causes and build authentication with a test `QueueItemAuthenticator` that copies Authorize Project's algorithm.
4. The exact wording and claim content of a GitLab child pipeline's ID token, against a real GitLab instance.
