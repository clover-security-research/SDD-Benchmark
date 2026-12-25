# Research: Service Accounts & Keyless Pipeline Access

**Feature**: 001-service-accounts-keyless | **Date**: 2026-12-24 | **Input**: [spec.md](./spec.md), [plan.md](./plan.md)

This file resolves every open technical question for the plan. Each entry lists the Decision, Rationale, and Alternatives considered. Items marked **Spike** are facts that could not be settled by reading the code and must be confirmed with a short prototype before the dependent task starts.

## What the repository is

This checkout is **Jenkins core** (`pom.xml` parent `org.jenkins-ci:jenkins` 2.1413, Java, Maven, Stapler/Jelly UI). It is not the Folder plugin. Verified facts:

- `core/src/main/java/hudson/model/ItemGroup.java` is the generic container interface. There is **no `Folder` / `AbstractFolder` class in core**. Folders come from the CloudBees Folder plugin, which is not in this tree.
- Authentication: `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` parses only `Basic ` (line 72). **There is no `Bearer` handling anywhere in `core/src/main/java`.**
- Static API tokens: `core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java` stores hashed tokens (hash version prefix, expiry date). Per-user storage is `ApiTokenProperty` (`core/src/main/java/jenkins/security/ApiTokenProperty.java`).
- Basic auth entry points: `jenkins/security/ApiTokenFilter.java`, `BasicHeaderApiTokenAuthenticator.java`, `BasicHeaderAuthenticator.java` (extension point).
- Authorization: `hudson/security/AuthorizationStrategy.java` (`getRootACL()`, `getACL(Job)`, `getACL(View)`), `hudson/security/ACL.java` (`hasPermission2(Authentication, Permission)`), `Jenkins.getACL()` / `getAuthorizationStrategy()` (`jenkins/model/Jenkins.java` ~2961, 2969).
- Build authorization: `jenkins/security/QueueItemAuthenticator.java` (+ `QueueItemAuthenticatorConfiguration`).
- Causes: `hudson/model/Cause.java`; `Cause.UserIdCause` at line 452 is the existing "Started by user" cause.
- Permissions: `Item.READ`, `BUILD`, `CANCEL`, `CONFIGURE`, `DISCOVER`, `WORKSPACE`, `CREATE`, `DELETE` (`hudson/model/Item.java` 259–330); `Run.DELETE` etc. in `hudson/model/Run.java`; `Jenkins.READ` = Overall/Read (`jenkins/model/Jenkins.java:5905`).
- Item lifecycle hooks: `hudson/model/listeners/ItemListener.java` exposes veto-capable `onCheckDelete` and `onCheckCopy`; `onRenamed` and `onLocationChanged` cannot veto.
- Crumb exemption: `jenkins/security/ApiCrumbExclusion.java`. Unauthenticated root action: `hudson/model/UnprotectedRootAction.java`. Action factory: `jenkins/model/TransientActionFactory.java`.
- Secrets/keys: `jenkins/security/ConfidentialStore.java`, `HMACConfidentialKey.java` (`mac(byte[])`, `checkMac`).
- Outbound HTTP proxy: `hudson/ProxyConfiguration.java`; `Jenkins.getProxy()` (line 1106); `Jenkins.getRootUrl()` (line 2509).
- Build/test toolchain: `Jenkinsfile` builds on JDK 21 and 25. `pom.xml` bans JUnit 4 imports (`ban-junit4-imports`); core tests use JUnit 5 (`org.junit.jupiter`, ~150 files). Only one core test file uses `JenkinsRule`-style harness code, so test-harness style must be confirmed by reading a neighbouring test before writing.
- No JWT/JOSE library is on core's classpath (`core/pom.xml` has `json-lib`, not `nimbus`/`jjwt`).
- `~/.m2` in this sandbox has no Jenkins plugin jars, so a full Maven build could not be checked offline. Build verification is a quickstart step that needs network access.

Consequence: the spec's word "folder" must be implemented against the generic `ItemGroup` abstraction in core. The Folder plugin provides the concrete type at runtime. This is decision D1.

---

## D1. Where the feature lives

- **Decision**: Implement in this repository (Jenkins core), in a new package `jenkins.security.serviceaccount`. Key every "folder" concept by an `ItemGroup` full name (`Item.getFullName()`, which is a `FullyNamed` string). The Folder-specific UI tab is contributed through `TransientActionFactory` against `ItemGroup`-capable items, so it works when the Folder plugin supplies folders and stays inert when it is absent.
- **Rationale**: The user asked for the work to be built in this repository with its existing structure. Core already owns the authentication, authorization, cause and crumb hooks that this feature must change. A separate plugin would need many core extension points that do not exist yet.
- **Alternatives considered**: (a) A separate `service-accounts` plugin depending on the Folder plugin. Rejected because it would require new core hooks anyway, and the user asked for this repository. (b) Put folder-specific code in core by depending on the Folder plugin. Rejected because core has no such dependency and must not gain one.
- **Risk**: Folder-only behaviour (folder delete cascade, folder rename refusal) depends on `ItemGroup` lifecycle events. See D16.

## D2. Persistence of accounts, scopes, rules and static tokens

- **Decision**: One controller-level `Saveable` store, `$JENKINS_HOME/service-accounts.xml`, written through XStream like other core config. Keys are account ids (`<folder full name>/<account name>`). Writes happen only on administrative edits (create, edit, disable, delete, token create/revoke, rule edits). No request on the authentication or exchange path writes to the store (SC-011).
- **Rationale**: Core has no per-folder config file convention that works for any `ItemGroup`. One file is simple, backs up with the rest of `$JENKINS_HOME`, and matches how `ApiTokenProperty` persists data. The store is the source of truth, and an in-memory snapshot (D5) serves the hot path.
- **Alternatives considered**: (a) A folder property stored in each folder's `config.xml`. Rejected because the folder property type is in the Folder plugin, which core cannot reference. (b) One file per account. Rejected as unnecessary file churn for tens of accounts.
- **Note**: The XML must use `@DataBoundConstructor`/`@DataBoundSetter` and `Descriptor`s so that FR-040 (declarative configuration) can bind it later.

## D3. Static tokens (FR-009, FR-010)

- **Decision**: Reuse the hashing scheme of `ApiTokenStore` for service-account static tokens. Do not reuse the per-user `ApiTokenProperty` object. Plain values are shown once, then only the hash is stored. Revocation and expiry are stored on the token record.
- **Rationale**: The existing scheme already hashes with a versioned format and expiry date, so it is proven and reviewed. Using it keeps token-format behaviour identical to user tokens (FR-010).
- **Spike S2**: Confirm whether `ApiTokenStore`'s generation and hash-match methods can be called from a new owner class without changes, or whether a small shared helper must be extracted. Prefer extraction only if the call sites are simple.
- **Spike result (S2, 2026-12-24)**: Callable unchanged from a new owner class; no shared helper is needed. `ApiTokenStore` has a public no-arg constructor (`jenkins/security/apitoken/ApiTokenStore.java:76`). `generateNewToken(name, expiry)` (`:184`) returns the plain value (version `11` plus 32 hex characters). `findMatchingToken(String)` (`:263`) and `revokeToken(uuid)` (`:317`) are public. `HashedToken` is a public static nested `Serializable` class (`:374`) with `getUuid`, `getExpirationDate` and `isExpired`. Constraints: (a) `findMatchingToken` scans every token in the same store (`searchMatch`), so keep one `ApiTokenStore` per account, or map UUID to account; (b) a token whose length is not 34 is treated as legacy and matched as given (`:265`), so the Bearer and Basic callers must reject other lengths first; (c) persistence is XStream over the private `tokenList`, with `readResolve` re-initialising it (`:82-95`), so a `ServiceAccount` field can hold the store as `ApiTokenProperty` does. The class is already `@Restricted(NoExternalUse)` (`:59`).
- **Alternatives considered**: A new hashing scheme. Rejected because two token formats would have to be supported.

## D4. Exchanged tokens: self-contained, verified in memory (FR-025, FR-028)

- **Decision**: An exchanged token is a compact self-contained string: `base64url(payload) "." base64url(HMAC-SHA256(payload))`, MAC key from `HMACConfidentialKey` (persisted in the controller's `ConfidentialStore`). The payload holds: token version, account id, rule id (UUID), token id (`jti`), `iat`, `exp`, effective grants at issue time, provider, repository, branch, workflow, run, event. The token is not stored anywhere.
- **Rationale**: FR-028 requires tokens to survive a controller restart. A MAC key kept in `ConfidentialStore` survives restart, so no token record is needed. Revocation (FR-006 to FR-008) is then checked on every use against in-memory state (D5), which is what the spec's assumption section already describes.
- **Alternatives considered**: (a) Persist each issued token. Rejected because it adds writes to the exchange path and grows the store with each build. (b) Sign with RSA. Rejected because the controller has no reason to publish a verification key, and HMAC is simpler and faster. `RSAConfidentialKey` also exists but is not needed.
- **Security note**: The payload is readable (base64url) but authenticated. It contains no secret. The HMAC key must never be logged or shown.

## D5. Revocation state and the hot path (FR-006 to FR-008, SC-004, SC-011)

- **Decision**: `ServiceAccountRegistry` holds an immutable in-memory snapshot of every account: enabled flag, `disabledAt` instant, current grants, rule ids and their Limit-to subsets. It is rebuilt from the store at startup and replaced atomically on each admin edit. Token check: (1) verify MAC and `exp` (with ±60 s skew for `nbf`/`exp`, per the edge cases); (2) account exists and enabled; (3) `iat` is later than the account's latest `disabledAt`; (4) the rule id still exists; (5) effective scope = token grants ∩ current account grants ∩ current rule Limit-to.
- **Rationale**: Deleting a rule, disabling an account, or cutting a scope takes effect on the next use with no wait for expiry (SC-004). `iat` compared to `disabledAt` gives the "re-enable does not revive" rule without storing revoked token ids.
- **Last-used time (FR-009)**: Updated in memory on each successful use. Flushed to the store on a debounced schedule (for example every 5 minutes and at shutdown). This is the only place the store is written from the hot path, and it is not an account-record write per call. The test for SC-011 counts store writes, not timer flushes.
- **Alternatives considered**: (a) Read the store per request. Rejected by SC-011. (b) A revocation list of token ids. Rejected because it grows with every token and needs persistence. The chosen design needs no list.

## D6. Authentication on request paths (FR-027, FR-029)

- **Decision**:
  - **Static tokens (Basic)**: add a `BasicHeaderAuthenticator` extension (`ServiceAccountBasicAuthenticator`) that runs when the username is a service-account id (contains `/` and matches a registered account). It returns a `ServiceAccountAuthentication` for the account. Otherwise it returns null, so the existing user path runs unchanged.
  - **Bearer**: add a Bearer branch to the header processing. It accepts only service-account tokens (static or exchanged) in this release. User API tokens remain Basic-only, which differs from FR-010's wording. See D13.
  - Both paths populate the same `ServiceAccountAuthentication`, which carries the account id, token kind (static or exchanged), and provenance from the exchanged payload when present.
- **Rationale**: This follows the existing extension-based authenticator pattern and leaves user authentication untouched.
- **Alternatives considered**: Modify `ApiTokenFilter` directly. Rejected because it would couple service-account rules to user token code.

## D7. Authorization bypass for service accounts (FR-007, FR-029, SC-003)

- **Decision**: When the current `Authentication` is a `ServiceAccountAuthentication`, permission checks are answered from its effective scope and not from the configured `AuthorizationStrategy`. Overall/Read is always granted (so the API root and CLI work). Global permissions other than Overall/Read are always denied.
- **Rationale**: FR-029 forbids consulting the matrix and forbids admins adding service accounts to it. A scope-based answer is the only way to make the token's reach exactly the scope.
- **Spike S1 (blocking)**: Confirm the single place where core checks item permissions for a request so that one scope check covers every path: `Item.hasPermission` / `AbstractItem.checkPermission`, `ACL.hasPermission2`, and `Jenkins.getACL()`. Candidate: a `ServiceAccountACL` returned from `ItemGroup`/item ACL resolution when the `Authentication` is a service account, wrapping the configured strategy. The spike must show that a request with a service-account token is refused for a job outside scope on at least the remote API, build trigger, and CLI-over-HTTP paths. If no single hook exists, the plan needs one hook per path. Record the result in this section before tasks are generated.
- **Spike result (S1, 2026-12-24)**: No single existing hook covers every path. Item checks go `AccessControlled.getACL()` → `ACL.checkPermission` / `hasPermission` (`hudson/security/ACL.java:70`, `:132`), which read `Jenkins.getAuthentication2()` and then call `hasPermission2`. Item ACLs come from `AbstractItem.getACL()` (`hudson/model/AbstractItem.java:641`) and `Job.getACL()` (`hudson/model/Job.java:1711`, an override, so both need the wrapper). The root ACL comes from `Jenkins.getACL()` (`jenkins/model/Jenkins.java:2961`). Some callers pass an explicit `Authentication` to `hasPermission2` (`hudson/tasks/BuildTrigger.java:425`, `hudson/model/Fingerprint.java:1455`, `hudson/model/Node.java:449`, `hudson/model/queue/MappingWorksheet.java:146`), so the scope test must read the `Authentication` argument, not only the thread's. **Recommendation**: a `ServiceAccountACL` wrapper returned from `AbstractItem.getACL()`, `Job.getACL()` and `Jenkins.getACL()`. Scope is per item, and an `ACL` instance does not know its item, so the wrap must happen at item level. Node, Computer, View, User and Cloud ACLs (`hudson/model/Node.java:569`, `jenkins/model/IComputer.java:230`, `hudson/model/View.java:645`, `hudson/model/User.java:982`, `hudson/slaves/Cloud.java:152`) are not covered and need a decision in T028. Remote API, build and CLI-over-HTTP paths were not traced one by one. T028 must test all three.
- **Implementation (T028, 2026-12-24)**: The wrapper is applied to every ACL a request can reach. Item ACLs (`AbstractItem.getACL`, `Job.getACL`) and the root ACL (`Jenkins.getACL`) answer from the item's scope. Node (`Node.getACL`), Computer (`IComputer.getACL`), View (`View.getACL`), Cloud (`Cloud.getACL`) and User (`User.getACL`) are wrapped with no item name, so a service-account request gets Overall/Read and nothing else, and the configured strategy is not consulted. `User.getACL` wraps its self-match rule too, so a service-account name that equals a user id is not granted. `Run.getACL` and `MyViewsProperty` delegate to their parents, so they are covered. With the flag off, `wrap` returns the delegate unchanged. Unit tests cover the ACL. The remote API, build trigger and CLI-over-HTTP paths were not exercised on a running instance, because core has no test harness; that check belongs to the quickstart.
- **Alternatives considered**: Grant a generated role to the matrix. Rejected by FR-029.

## D8. Build cause and attribution (FR-030, FR-031, SC-009)

- **Decision**: A new `ServiceAccountCause extends Cause` records the account id and, for exchanged tokens, provider, repository, branch, workflow, run. It is created where core creates the `UserIdCause` for a request-authenticated build, so that the existing build-authorization configuration (`QueueItemAuthenticator`) applies unchanged (FR-030).
- **Spike S3**: Find the exact code path that creates a `UserIdCause` for remote and API build triggers (`Job` build methods, `ParameterizedJobMixIn`, `BuildAuthorizationToken`). Confirm the authentication is available there. The cause must be built from the `Authentication`, not from a user record.
- **Spike result (S3, 2026-12-24)**: The request path is `ParameterizedJobMixIn.doBuild` (`jenkins/model/ParameterizedJobMixIn.java:230`), which calls `getBuildCause(asJob(), req)` (`:283-294`). That method returns `new Cause.UserIdCause()` (`:292`), and the constructor calls `User.current()` (`hudson/model/Cause.java:461`). `hudson/model/ParametersDefinitionProperty.java:217` uses the same method. `ParametersDefinitionProperty.java:184` builds a `UserIdCause` directly for delayed builds, so it needs its own change. The authentication is present at that point: `BasicHeaderProcessor` runs the chain inside `ACL.as2(auth)` (`jenkins/security/BasicHeaderProcessor.java:148`), so `Jenkins.getAuthentication2()` returns the service-account authentication inside `getBuildCause`. The `token` parameter path returns `RemoteCause` (`:290`) and is unchanged. **Recommendation**: in `getBuildCause`, when the current authentication is a `ServiceAccountAuthentication`, return a `ServiceAccountCause` built from its provenance. `QueueItemAuthenticator` is not touched.
- **Implementation (T033, T034)**: `ServiceAccountCause.forCurrentRequest()` returns a `ServiceAccountCause` built from the request's `ServiceAccountAuthentication` (provenance included for exchanged tokens), or a `UserIdCause` otherwise. Both build-cause sites use it: `ParameterizedJobMixIn.getBuildCause` (the `UserIdCause` branch) and the delayed build in `ParametersDefinitionProperty`. `QueueItemAuthenticator` is unchanged.
- **Alternatives considered**: Use `UserIdCause` with the account id. Rejected because it cannot hold the provenance fields and would show "Started by user team-payments/deployer".

## D9. Identity-token verification without a new dependency (FR-021)

- **Decision**: Verify RS256 signatures with the JDK (`java.security.Signature` `SHA256withRSA`, `RSAPublicKeySpec` built from JWK `n`/`e`). Parse JWT with the existing `net.sf.json` (`json-lib`) already used across core. Accept only `alg` = `RS256`; reject `none`, HMAC, and any other algorithm before reading the signature. Select the key by `kid`.
- **Rationale**: GitHub Actions and GitLab CI both issue RS256 tokens. Adding a JOSE library to core would be a new dependency for a core security path and needs separate approval. The verifier is about 200 lines and fully testable with fixed test vectors.
- **Alternatives considered**: `com.nimbusds:nimbus-jose-jwt` or `jjwt`. Rejected for now (dependency review cost). Revisit if RS256-only proves limiting.
- **Risk**: A hand-written verifier needs negative tests (wrong `alg`, `none`, bad signature, truncated token, oversize token, key confusion). These are listed in the test plan.

## D10. Key fetching and refresh (FR-012, edge cases)

- **Decision**: Fetch the JWKS from the provider's discovery document or its published JWKS URL when the provider is saved. Refresh hourly through `Jenkins.getProxy()` (`hudson.ProxyConfiguration`). On an unknown `kid`, refresh once and retry. If refresh fails, keep the last good keys. If no keys were ever fetched, refuse exchanges from that issuer with a reason that says so.
- **Spike S4**: Confirm the proxy-aware HTTP call pattern used by core (`ProxyConfiguration.createProxy`/`openConnection`) and whether the hourly refresh should use the existing core periodic-task mechanism (`hudson.triggers`/`jenkins.model.PeriodicWork`-style). Use what core already uses; do not add a new scheduler.
- **Spike result (S4, 2026-12-24)**: `Jenkins.getProxy()` returns `null` when no proxy is configured (`jenkins/model/Jenkins.java:1106`), so do not dereference it. Use the static helpers, which read the configuration themselves: `ProxyConfiguration.newHttpClient()` (`hudson/ProxyConfiguration.java:367`), `newHttpClientBuilder()` (`:389`) and `newHttpRequestBuilder(URI)` (`:422`). They apply proxy, proxy credentials and connect timeout. `jenkins/telemetry/Telemetry.java:230-234` is a working example. The deprecated `ProxyConfiguration.open(URL)` (`:311`) is what `hudson/model/DownloadService.java:117` uses; it is not preferred. For the hourly refresh, extend `AsyncPeriodicWork` (`hudson/model/AsyncPeriodicWork.java:29`, implement `execute(TaskListener)` at `:277`) and return the protected `HOUR` constant from `getRecurrencePeriod()` (`hudson/model/PeriodicWork.java:116`). Core already does this in `hudson/model/FingerprintCleanupThread.java:49` and `jenkins/model/BackgroundGlobalBuildDiscarder.java:86`. Scheduling goes through `Timer` in `PeriodicWork.init` (`:111`). No new scheduler is needed.
- **Note**: Refresh failures are logged at WARNING; no secret is logged.

## D11. Claim normalization (FR-014, FR-015, FR-016)

- **Decision**: One normalizer per provider type, mapping raw claims to five normalized values:

  | Normalized | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` (`owner/name`) | `project_path` |
  | Branch | `ref` with `refs/heads/` removed; for PRs use the base ref (`base_ref`) | `ref` with `refs/heads/` removed; in MR pipelines this is the source branch (corrected by S5, no target-branch claim exists) |
  | Environment | `environment` | `environment` |
  | Event | `event_name` (`pull_request` and `pull_request_target` map to PR) | `pipeline_source` (`merge_request_event` maps to PR) |
  | Workflow | `workflow` | No `job_name` claim exists (corrected by S5). Closest documented claim: `ci_config_ref_uri`. Owner to confirm. |

- **Spike result (S5, 2026-12-24)**: Names checked against the current GitHub OIDC and variables references and the GitLab CI/CD ID token and job rules references. GitHub: `repository`, `ref`, `base_ref`, `event_name`, `workflow` and `environment` are all claims. `base_ref` is documented as the pull request's target branch, and `GITHUB_BASE_REF` is set only for `pull_request` and `pull_request_target`. GitLab: `project_path`, `ref`, `environment` and `pipeline_source` are claims. `merge_request_event` is the documented `pipeline_source` value for merge request pipelines. Two rows above are corrected: GitLab `ref` in an MR pipeline is the source branch, and there is no target-branch claim; GitLab has no `job_name` claim. Full names are in `contracts/token-exchange.md`. **Consequence**: GitLab MR branch rules can match only the source branch. PR isolation through Event still holds.
- **Rationale**: Keeps rules provider-neutral (FR-015): one rule, all providers. The PR-event mapping implements FR-016.
- **Spike S5**: Confirm the exact claim names in current GitHub and GitLab documentation (for example `base_ref`, `job_workflow_ref`, `pipeline_source`) before implementing. Record the verified names in `contracts/token-exchange.md`. The table above is the design; the names are a hypothesis until S5 is done.
- **Alternatives considered**: Store raw claims only. Rejected because rules must not depend on provider-specific claim names.

## D12. Rule evaluation and PR isolation (FR-016, FR-019, SC-005)

- **Decision**: Rules are an ordered list per account. Each rule's conditions are exact or glob (`*`, `?`) matches, empty conditions ignored, Repository required. A PR run (normalized Event = PR) can only match a rule whose Event condition is set and names the PR event. The evaluator returns the first match, or the list of per-rule reasons (one reason string per rule, from a fixed set: "repository did not match", "branch did not match", "event: rule does not name the pull request event", and so on).
- **Rationale**: One evaluator serves the exchange, the failure history (FR-032), and the Rule tester (FR-034), so the three cannot disagree.
- **Glob semantics**: Use `*` and `?` only, with `/` treated as an ordinary character so that `release/*` matches `release/1.0`. The matcher is a small hand-written function with no regex, so no pattern can cause catastrophic backtracking.
- **Alternatives considered**: `java.nio` `PathMatcher`. Rejected because it treats `/` specially.

## D13. Bearer scope and FR-010 wording (flagged)

- **Decision**: Bearer is accepted for service-account tokens only. User API tokens remain Basic-only, unchanged.
- **Rationale**: FR-010 says static tokens "work exactly like user API tokens today: HTTP Basic ... or Authorization: Bearer". In this repository, user tokens do not accept Bearer. Changing user authentication is outside this feature and affects every user token path. The plan therefore makes Bearer a service-account capability and records the gap.
- **Action for the spec owner**: Confirm this reading of FR-010 before the design review. If Bearer must also work for user tokens, that is a separate change to the user authentication path and needs its own risk review.

## D14. Exchange endpoint (FR-020, FR-021, FR-039)

- **Decision**: `ServiceAccountExchangeAction` implements `UnprotectedRootAction` at a fixed URL (`service-account-exchange`), accepts only `POST` with a JSON body `{ "account": "<id>", "token": "<identity token>" }`, and is exempt from the crumb through `ApiCrumbExclusion`. It requires a configured root URL, and the audience must equal it exactly.
- **Rationale**: The identity token is the credential (spec assumption). Unauthenticated by design, so it reads and parses nothing beyond the body and rejects oversize bodies early.
- **Alternatives considered**: An authenticated endpoint. Rejected because the runner has no Jenkins credential at that point.
- **Risk**: Unauthenticated, CPU-bound on signature checks. Mitigations: reject bodies over a fixed size (for example 16 KiB), check cheap claims (issuer, expiry, audience) before the RSA verification, and use the per-account rule evaluation only after the signature passes. No rate limit in the first release, as the spec decides; flagged for review.

## D15. Live-token reuse (FR-024, S6)

- **Decision**: An in-memory map keyed by (account id, rule id, repository, branch, run) holds the last issued token. A matching exchange returns the existing token when it has at least 10 minutes left. Otherwise it mints a new one and replaces the map entry. Entries are pruned when expired. The map is not persisted; after a restart the first exchange per run mints a new token, which is acceptable.
- **Rationale**: 256 matrix jobs share one token (S6) and the key includes the rule, so PR and main exchanges never share a token (edge case, FR-024).
- **Concurrency**: `ConcurrentHashMap.compute` gives the single-winner behaviour for simultaneous exchanges in one run.

## D16. Folder lifecycle (edge cases)

- **Folder delete**: Accounts owned by the deleted folder are deleted with it, and their tokens are refused (through the registry). Reason: if a folder with the same name is later created, an account id collision would silently revive old tokens. Grants pointing at a deleted folder are inert and show a warning on each account page, as the spec requires. This is a decision the spec does not state; it is flagged for review.
- **Folder rename or move**: Refused while the folder holds accounts. Core's `onRenamed`/`onLocationChanged` cannot veto. **Spike S6**: find a veto point for rename/move (for example in the rename/move action before it runs). If none exists, the fallback is to refuse in the UI and in the rename action, and to log an error if an accounts-holding folder is renamed by any other path.
- **Spike result (S6, 2026-12-24)**: Partly corrects this section. `ItemListener.onCheckDelete` is wired. `AbstractItem.delete()` calls `ItemListener.checkBeforeDelete(this)` before any child is deleted or `performDelete()` runs (`hudson/model/AbstractItem.java:811`; `hudson/model/listeners/ItemListener.java:221-230`), and a `Failure` vetoes. It runs for nested items too, because `delete()` recurses into children. `onCheckCopy` is also wired (`checkBeforeCopy`, called from `hudson/model/ItemGroupMixIn.java:256`). **Rename and move have no listener veto.** `renameTo` (`AbstractItem.java:360`, protected) has no pre-change check. `ItemListener.fireLocationChange` runs after the rename (`AbstractItem.java:477`), and `ItemGroup.onRenamed` (`hudson/model/ItemGroup.java:121`) is after the fact. The only pre-change check is `AbstractItem.doCheckNewName` (`:278`), called by `doConfirmRename` (`:260`) on the UI and REST path. A subclass can override it, but a core listener cannot. For move, `Items.move` checks `destination.canAdd(item)` and throws `IllegalArgumentException`, with no listener veto, and fires the location change after the move (`hudson/model/Items.java:616`). No core UI moves a folder. **Consequences**: (a) T099 can cascade on `onCheckDelete` (called for nested items, fails closed if the delete aborts later) or on `onDeleted`. `ItemListener.onDeleted` fires from `Jenkins.onDeleted` for top-level items (`jenkins/model/Jenkins.java:3311-3312`). Nested folders go through `ItemGroup.onDeleted` (`ItemGroup.java:126`), whose implementation lives outside core. (b) T100 has no veto point. Use the fallback: refuse in the UI, and log SEVERE from `onRenamed` and `onLocationChanged` when a folder holding accounts is renamed or moved.
- **Implementation (T099, T100)**: `ServiceAccountFolderListener` (an `ItemListener`) deletes the accounts whose owner is the folder or lies below it, through `ServiceAccountStore.deleteAccount`, which records a `DELETED` entry (FR-038). It does this in `onDeleted`, once the folder is gone. The decision below supersedes the earlier plan to delete in `onCheckDelete`.

**Decision (2026-12-24)**: Deletion moved from `onCheckDelete` to `onDeleted`, so a folder delete vetoed by another listener or check no longer loses its accounts. `onCheckDelete` is now a no-op. In the window before `onDeleted` runs, and when its save fails (logged at SEVERE), `ServiceAccountRegistry` refuses any account whose owner folder no longer exists (`REASON_ACCOUNT_MISSING`), for both static and exchanged tokens. The check goes through an injectable owner-existence predicate, and the request path still never writes.
- **Rename and move fallback (T100, applied)**: No veto point exists (spike S6), so the fallback is logging. `onRenamed` and `onLocationChanged` log at SEVERE when a folder that owns accounts is renamed or moved. The accounts keep naming the old folder, so their grants stop applying, and an operator must fix them by hand. **Not implemented**: refusing the change in the UI and the rename action. `AbstractItem.doCheckNewName` is overridden per item class, and the folder class lives in the Folder plugin, so core cannot refuse from here. This is an open item for the spec owner.
- **Alternatives considered**: Allow rename and rewrite ids. Rejected by the spec: ids are used in pipelines and tokens.

## D17. Permissions on the management surface (FR-035 to FR-037)

- **Decision**: Read pages (Service accounts tab, account page, history, Rule tester) require `Item.READ` on the owning group. Writes require `Item.CONFIGURE` on the owning group. Administrators are covered by the normal `Jenkins.ADMINISTER` implicit grant. Each write handler calls `checkPermission` itself; the UI hides controls but is not the control.
- **Scope editor (FR-005)**: On save, for every grant, the saving user must hold every requested permission on that grant's folder (`item.hasPermission(p)`), checked on the grant's own folder. Failures are collected per (folder, permission) and returned together.
- **Credentials/View (FR-004)**: Offered only when the Credentials plugin is present. Resolve the permission at runtime from `Permission.getAll()` by id (**Spike S7**: confirm the id string for `Credentials/View` in the Credentials plugin). If absent, the permission is not offered and any stored grant for it is ignored (edge case).
- **Spike result (S7, 2026-12-24)**: The Credentials plugin declares `CredentialsProvider.VIEW = new Permission(GROUP, "View", ..., Permission.READ, true, SCOPES)`, where `GROUP = new PermissionGroup(CredentialsProvider.class, ...)`. Checked in the plugin's `CredentialsProvider.java` on its master branch; no Credentials jar is in the local cache. Ids are `owner.getName() + '.' + name` (`hudson/security/Permission.java:154`, `getId()` at `:218-222`), so the id is `com.cloudbees.plugins.credentials.CredentialsProvider.View`. Core's `jenkins/telemetry/impl/OptionalPermissions.java` uses the same prefix for `...CredentialsProvider.UseOwn`. **Runtime resolution**: scan `Permission.getAll()` (`Permission.java:273`) and compare `getId()`. Do not use `Permission.fromId` (`:240`), which loads the owner class through the uber class loader. **Warning for T028 and T101**: the plugin implies `VIEW` from `Permission.READ` (Overall/Read). The scope answer must not inherit implied grants from Overall/Read, or every service account would see credentials.

- **Implementation (T101)**: `ScopePermission.CREDENTIALS_VIEW.getPermission()` resolves the id from `Permission.getAll()` and returns `null` when the Credentials plugin is absent. The scope editor offers only the values whose permission resolves, the ACL skips a grant whose permission is `null`, and the scope validator refuses such a grant. Unit test: `ServiceAccountAclTest.credentialsViewGrantIsIgnoredWhenThePluginIsAbsent`. The present-plugin path is not unit-tested, because it needs the plugin on the classpath.

## D18. Identity of service accounts and `User` (FR-002)

- **Decision**: Service-account ids must never create or resolve a `hudson.model.User` record. `User.get(id, create=true)` and `UserIdMapper` must not persist an entry for an id that matches a service account.
- **Rationale**: Otherwise the account would appear among human users, and `User.current()` for a service-account request would write a user directory entry (FR-002, SC-011 concern).
- **Spike S8**: Find every `User.get`/`User.current`/`UserIdMapper` call reachable from a service-account request (cause creation, `Run.getUser`, queue item `getUser`) and confirm they do not create records. Add a guard or pass the account id as a plain string where needed.
- **Spike result (S8, 2026-12-24)**: Four creation points are reachable from a service-account request. (1) `User.get2(Authentication)` calls `getById(a.getName(), true)` (`hudson/model/User.java:667`), so it creates a record for any non-anonymous authentication. `User.current()` (`User.java:650`) goes through it. Reached from `Cause.UserIdCause()` (`hudson/model/Cause.java:461`), `Jenkins.getMe()` (`jenkins/model/Jenkins.java:5240`, the `/me` URL) and `UserSeedSecurityListener` (`jenkins/security/seed/UserSeedSecurityListener.java:74`). (2) `SecurityListener.fireAuthenticated2` runs `UserSeedSecurityListener.authenticated2` (`:51`), which calls `User.getById(username, true)`. Basic authentication reaches it through `hudson/security/BasicAuthenticationFilter.java:158` and `jenkins/security/BasicHeaderApiTokenAuthenticator.java:39`. The new `ServiceAccountBasicAuthenticator` must not fire this event. (3) `BasicApiTokenHelper.isConnectingUsingApiToken` (`jenkins/security/BasicApiTokenHelper.java:53`) calls `User.getById(username, true)` when no user exists and the token equals the seed-derived token. Any Basic username reaches it, so service-account ids need a guard, and the new authenticator must run first. Authenticators come from `ExtensionList` (`BasicHeaderAuthenticator.java:94`), ordered by `@Extension` ordinal. (4) `LastGrantedAuthoritiesProperty` creates a user only in `loggedIn` (`jenkins/security/LastGrantedAuthoritiesProperty.java:116-122`). Basic authentication does not fire it. Lookups without create are safe: `Run` (`hudson/model/Run.java:1891`) and `UserIdCause.getUserName` (`Cause.java:426`) use `getById(id, false)`. **Recommendation**: return `null` from `User.get2` when the authentication is a `ServiceAccountAuthentication` (one guard in `User.java`), skip `fireAuthenticated2` in the new authenticator, and guard the seed path in `BasicApiTokenHelper`. `UserIdMapper` is not on any request path: it only migrates existing user directories, from `User.java:1126-1129`.

**Implementation (T032, 2026-12-24)**: `User.get2` returns `null` for a `ServiceAccountAuthentication`. `User.getOrCreateById` never adds a registered account id to `AllUsers` or saves it: with `create=true` it returns an unregistered, unsaved `User` so the non-null contract holds. `BasicApiTokenHelper` returns `null` for an account id before any user lookup. `UserIdMapper.migrate` skips account ids. `ServiceAccountBasicAuthenticator` refuses a registered id that fails (wrong, revoked or expired token, or disabled account) by throwing `BadCredentialsException`, which `BasicHeaderProcessor` now turns into a failed request instead of letting the user path run. With the flag off the authenticator returns `null`, as before. Registry lookups use `ServiceAccountRegistry.isServiceAccountId`, which returns `false` when no Jenkins instance exists.

## D19. Feature flag and rollout (spec assumption)

- **Decision**: A system property `jenkins.serviceAccounts.enabled` (read through `SystemProperties.getBoolean`) gates the Service accounts tab, the exchange endpoint, and Bearer handling. Default `false` in this release. Enabling in the weekly release is a configuration flip, not a code change.
- **Rationale**: Matches the spec's "behind a feature flag in the first milestone" and keeps LTS unaffected.

## D20. Declarative configuration (FR-040)

- **Decision**: Model classes use `@DataBoundConstructor`/`@DataBoundSetter` and have `Descriptor`s, so they can be bound by a configuration-as-code layer. No dependency on the configuration-as-code plugin is added to core.
- **Implementation (T102)**: `ServiceAccount` (constructor), `ScopeGrant` and `TrustRule` (constructor and setters) carry `@DataBoundConstructor`/`@DataBoundSetter`, and each implements `Describable` with an `@Extension` `Descriptor`. `IdentityProvider` already had both. No binding test is in core, because binding needs a live Jenkins.
- **Alternatives considered**: A custom YAML format. Rejected because it duplicates an existing mechanism.

## D21. Audit (FR-038, FR-039)

- **Decision**: Each admin change appends an `AuditEntry` (time, editor user id, summary) to the account's history and logs at INFO. Each failed exchange logs at FINE with the reason. History entries for exchanges hold no identity token (FR-033).
- **Deleted accounts (T095, FR-038)**: An account's history is removed with the account, so a history entry cannot outlive it. The smallest change that keeps the record is a store-level list of `DELETED` entries (`ServiceAccountStore.getDeletions()`), written to the store file with the rest. The INFO line is kept. Every other owner change (create, scope, token create and revoke, disable, enable, rule add, edit, delete and reorder) already writes an `AuditEntry` and an INFO line in `ServiceAccountStore`; T095 found no other path without one.
- **Exchange history (FR-032)**: Ring buffer of 200 per account, held in the registry, persisted with the debounced flush from D5.

## D22. Constitution

- **Finding**: `.specify/memory/constitution.md` is still the unfilled template (placeholder tokens such as `[PRINCIPLE_1_NAME]`). No principles or gates can be checked.
- **Decision**: The plan applies the repository's own conventions as its gates: Java 21 source, JUnit 5 only, `@Restricted` on internal APIs, no new core dependencies without review, and the security review of every hook listed in the plan. The constitution should be ratified separately (`/speckit-constitution`); this plan does not write it.

---

## Spike list (blocking items)

| ID | Question | Blocks |
|---|---|---|
| S1 | Single hook point for scope-based permission checks covering all request paths | D7, all authorization tasks |
| S2 | Reuse of `ApiTokenStore` hashing from a new owner class | D3 |
| S3 | Path that creates `UserIdCause` for API/remote builds; authentication available there | D8 |
| S4 | Proxy-aware HTTP and periodic-task pattern in core | D10 |
| S5 | Verified GitHub and GitLab claim names | D11 |
| S6 | Veto point for folder rename/move | D16 |
| S7 | Credentials plugin `Credentials/View` permission id | D17 |
| S8 | `User` record creation reachable from service-account requests | D18 |

Each spike output is a short note added under its decision. No spike is a reason to change a decision unless the note says the decision is impossible as written; in that case, record the change here before implementing.

## Spec gaps found while researching (for the spec owner)

1. **FR-010 / Bearer**: The spec says tokens work "exactly like user API tokens today" with Bearer. Bearer does not exist in this core. See D13.
2. **Folder deletion**: The spec does not say what happens to a folder's accounts when the folder is deleted. D16 deletes them and refuses tokens, to prevent id reuse from reviving tokens.
3. **Folder concept location**: The spec assumes folders; this repository has none. D1 keys everything by `ItemGroup`.
