---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's test strategy and gates require automated tests with each change. Write each story's tests first and see them fail.

**Organization**: Grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- "R5", "R11" and so on are decisions in `research.md`. "Fields per `data-model.md`" means the rules for each listed `Entity.field` are defined there and are not repeated here

## Path Conventions

- Production Java: `core/src/main/java/jenkins/security/serviceaccounts/`
- Views and messages: `core/src/main/resources/jenkins/security/serviceaccounts/`
- Unit tests, no controller: `core/src/test/java/jenkins/security/serviceaccounts/`
- Controller tests (Jenkins Test Harness): `test/src/test/java/jenkins/security/serviceaccounts/`
- Front end: `src/main/js/pages/service-accounts/`, with tests in `src/test/js/`

## Decisions made while generating tasks

Nobody was available to confirm these. They refine the plan without changing the specification.

| # | Decision | Reason |
|---|---|---|
| D1 | The exchanged-token format, its live-state check and the whole rule matcher are built in Story 2, before the exchange endpoint in Story 3 | Story 2's independent test needs exchanged tokens. Its tests mint them directly with the codec |
| D2 | The matcher refuses pull-request runs from its first version. Until Story 4 is done, the manager refuses rules with a *Limit to* | Story 3 must never be able to give a pull request a full-scope token |
| D3 | For service-account requests, files are served directly even when a resource domain is configured (T044) | Found in the code, not covered by the plan: `ResourceDomainRootAction` impersonates by user *name*. A service account's name has no rights (R8), so its workspace and artifact downloads would fail |
| D4 | Exchange history is recorded from Story 3 and displayed in Story 6 | The plan has "basic history" in its keyless phase, and Story 4 needs the recorded reasons |
| D5 | The rename warning is in the final phase | The plan places it in its adoption phase, and no user story owns it |
| D6 | No feature flag was made, so T001 creates `ServiceAccounts.java` without one and T126 has nothing to remove | The flag would exist only between commits of one change. Without a provider or account the feature changes nothing (FR-060). T126 is ticked for that reason only; T121, T124 and T125 still have to be done before a release |
| D7 | `StrictJson` is written by hand instead of on `JsonSlurper` (T071) | Duplicate keys must be refused, which `JsonSlurper` cannot do |
| D8 | `LocalIssuer` replaces the default `SSLContext` during a test instead of supplying an HTTP client (T064) | Production code then needs no hook for tests at all |
| D9 | `version` may be left out for disable, delete, revoke-token and remove-grant | They only reduce access and must work from an outdated page |
| D10 | A run whose event is missing never matches a rule | Otherwise a missing claim could hide a pull request |
| D11 | A `folders` endpoint supplies the folder picker, and `folders` is a reserved account name | The list can be long and depends on the viewer |
| D12 | `ManageJenkinsAction` resolves `service-accounts` itself | Its fallback to `Jenkins` found the exchange endpoint of the same name |
| D13 | Field help is part of the page templates, and the general help is `help.jelly` instead of `help.html` (T051, T122) | Both can be translated, and the help needs the address of the controller |
| D14 | `ServiceAccountsConfiguration` has an empty `config.jelly` | The system configuration page includes one for every `GlobalConfiguration` |
| D15 | The load test is run with `-Djenkins.security.serviceaccounts.loadTest=true` | Response times mean nothing on a busy build agent |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, feature flag and front-end entry

- [X] T001 Create `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java` with the flag `jenkins.security.serviceaccounts.enabled` (default `false`), read through `SystemProperties` and checked at call time so tests can switch it. While it is off, no page, endpoint or credential handling may exist. Mark every new type in the package `@Restricted(NoExternalUse.class)` unless a task says otherwise
- [X] T002 [P] Create the message bundle `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` with display names for the feature, the folder page and the administration page
- [X] T003 [P] Create `src/main/js/pages/service-accounts/index.js` and register it as entry `pages/service-accounts` in `webpack.config.js`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, storage, registry and permission enforcement below every authorization strategy

**⚠️ CRITICAL**: No user story can start until this phase is complete. It changes shared security code, so the Jenkins security team must review it before Phase 3 builds on it (plan, Delivery Order).

### Tests for the foundation

- [X] T004 [P] Unit-test `allows`, `overlap` and `subset`, including implied permissions, nested folders, disjoint folders and empty sets, in `core/src/test/java/jenkins/security/serviceaccounts/model/GrantSetTest.java`
- [X] T005 [P] Test the folder life cycle in `test/src/test/java/jenkins/security/serviceaccounts/FolderLifecycleTest.java`: rename, move, delete, recreate under the old name, copy, directory duplicated on disk, reload, restart. Accounts and grants follow the folder and never attach to a new one (FR-006)
- [X] T006 [P] Test the permission matrix in `test/src/test/java/jenkins/security/serviceaccounts/PermissionMatrixTest.java`: every offered permission on items inside and outside grants, under `Unsecured`, logged-in full control, matrix and project matrix with generous anonymous and authenticated rights, plus create permission, `Jenkins`, views, nodes, clouds and users (FR-013, FR-014)
- [X] T007 [P] Test in `test/src/test/java/jenkins/security/serviceaccounts/AclTransparencyTest.java` that for people, anonymous and SYSTEM, every wrapped `getACL()` gives the same answers as the strategy, for both permission methods and both create-permission methods (FR-060)
- [X] T008 [P] Test in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountUserViewTest.java` that an account id resolves to a view that is absent from `User.getAll()`, is never written to disk, cannot be saved, given a property or deleted, answers 404, and impersonates with no grants. An Acegi round trip must return the original authentication object (R6, R8)
- [X] T009 [P] Test access to folders below an unreadable parent in `test/src/test/java/jenkins/security/serviceaccounts/TraversalTest.java`, by URL, remote API and full name, including `..` segments and `parent` paths. Opening an ancestor must give 404 and reveal nothing (FR-015)

### Model and storage

- [X] T010 [P] Create `core/src/main/java/jenkins/security/serviceaccounts/model/OfferedPermissions.java` with the fixed, append-only bit table and run-time lookup by id. Absent or disabled permissions are not offered (FR-008)
- [X] T011 Create `Grant.java` and an immutable `GrantSet.java` with `allows`, `overlap`, `subset` and bit-mask conversion in `core/src/main/java/jenkins/security/serviceaccounts/model/` (depends on T010). Fields per `data-model.md`: `Grant.folderId`, `Grant.permissions`
- [X] T012 [P] Create `core/src/main/java/jenkins/security/serviceaccounts/model/StaticToken.java`. Fields per `data-model.md`: `StaticToken.uuid`, `StaticToken.name`, `StaticToken.hash`, `StaticToken.createdBy`, `StaticToken.createdAt`, `StaticToken.expiresAt`
- [X] T013 Create `core/src/main/java/jenkins/security/serviceaccounts/model/TrustRule.java` with validation and the derived effective scope (depends on T011). Fields per `data-model.md`: `TrustRule.uuid`, `TrustRule.name`, `TrustRule.providers`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.repositoryPins`, `TrustRule.limitTo`, `TrustRule.lifetime`. "No limit" and "limited to nothing" must stay distinct when saved and loaded
- [X] T014 Create `core/src/main/java/jenkins/security/serviceaccounts/model/ServiceAccount.java` with validation (depends on T011, T012, T013). Fields per `data-model.md`: `ServiceAccount.uuid`, `ServiceAccount.version`, `ServiceAccount.name`, `ServiceAccount.description`, `ServiceAccount.enabled`, `ServiceAccount.exchangeEpoch`, `ServiceAccount.scope`, `ServiceAccount.trustRules`, `ServiceAccount.staticTokens`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`, `ServiceAccount.managedByConfiguration` (FR-005, FR-007)
- [X] T015 Create `FolderRecord.java` in `core/src/main/java/jenkins/security/serviceaccounts/model/` and `core/src/main/java/jenkins/security/serviceaccounts/FolderRecordStore.java`, which reads and atomically writes `service-accounts.xml` in the folder's root directory with `XmlFile` (depends on T014). Fields per `data-model.md`: `FolderRecord.folderId`, `FolderRecord.lastKnownFullName`, `FolderRecord.accounts`. Include the folder test of R2. An unreadable file must leave the folder without accounts and must not be overwritten
- [X] T016 Create `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java` (depends on T015): immutable `volatile` snapshot; one lock for lock, validate, write, publish; lookup by UUID, by id under the `IdStrategy` and by token hash; folder object ⇄ `folderId` by identity; loading after `InitMilestone.JOB_CONFIG_ADAPTED` with a `ready` state; duplicate-id handling of R3; derived suspended state (R4)
- [X] T017 Create `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountItemListener.java` (depends on T016), refreshing the registry on create, location change, update and delete. Deleting a folder removes its accounts, their data directories and every grant on that folder or below it. Refresh after reload from disk too

### Enforcement

- [X] T018 Create `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java` (depends on T016) with the four variants in the `data-model.md` table: no authorities, holds the account UUID, evaluates live state on each check, and refuses Java and XStream serialization
- [X] T019 Create `core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAcl.java` (depends on T018), implementing R5: for service accounts, answer from grants without calling the strategy; for all others, delegate `hasPermission2` and `hasCreatePermission2` in both forms
- [X] T020 Return the wrapper from `getACL()` in `core/src/main/java/hudson/model/AbstractItem.java`, `Job.java`, `View.java`, `User.java` and `Node.java` in the same directory, `core/src/main/java/jenkins/model/IComputer.java`, `core/src/main/java/hudson/slaves/Cloud.java` and `core/src/main/java/jenkins/model/Jenkins.java` (depends on T019). In `User`, the "full control of oneself" rule must not apply to service accounts (FR-016)
- [X] T021 [P] Deny service-account authentications in `hasPermission2` of `core/src/main/java/hudson/security/SidACL.java` and `SparseACL.java`, and in the `Unsecured` ACL of `core/src/main/java/hudson/security/AuthorizationStrategy.java` (depends on T018)
- [X] T022 [P] Add a branch to `fromSpring` in `core/src/main/java/org/acegisecurity/Authentication.java` whose wrapper returns the original `ServiceAccountAuthentication` from `toSpring()` (depends on T018)
- [X] T023 Create `core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountUsers.java` and use it in `core/src/main/java/hudson/model/User.java` (depends on T020): account ids and `<id>#<limitKey>` resolve to the read-only view of R8 in `getOrCreateById` and `getUserDetailsForImpersonation2`. `getTarget` answers 404 for a view and for any request made by a service account
- [X] T024 Ignore service-account views in `core/src/main/java/jenkins/security/BasicApiTokenHelper.java` and `LastGrantedAuthoritiesProperty.java` in the same directory (depends on T023)
- [X] T025 Create `core/src/main/java/jenkins/security/serviceaccounts/access/TraversalWindow.java` and use it in `ServiceAccountAcl` (depends on T019): request-bound Item/Read on exactly the ancestors of a granted folder, closed by the first permission check inside that folder and never opened for a URL that ends at an ancestor (R12)
- [X] T026 Let `getItemByFullName` in `core/src/main/java/jenkins/model/Jenkins.java` pass through unreadable ancestors for service accounts, then check the final item as the caller, keeping the Item/Discover behaviour (depends on T020)
- [X] T027 Create the shared test fixture `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountFixtures.java` (depends on T016): switches the flag on, builds the folders, jobs and users of `quickstart.md`, creates accounts directly in the registry, and sends requests with Bearer or Basic credentials

**Checkpoint**: T004 to T009 pass. No behaviour changes for people, with the flag on or off.

---

## Phase 3: User Story 1 - Create a narrowly scoped bot without an admin ticket (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates an account and a static token that works for the remote API, triggers and CLI, only within its scope.

**Independent Test**: As an owner without administrator rights, create an account and a token. Permitted actions succeed by remote API, trigger and CLI; all others are refused. No identity provider is needed.

### Tests for User Story 1

- [X] T028 [P] [US1] Unit-test credential parsing in `core/src/test/java/jenkins/security/serviceaccounts/token/ServiceAccountCredentialTest.java`: Bearer, Basic, reserved prefixes, malformed and over-long values, and credentials that must be left untouched
- [X] T029 [P] [US1] Test `token-authentication.md` in `test/src/test/java/jenkins/security/serviceaccounts/StaticTokenAuthenticationTest.java`: Bearer and Basic, wrong account id, expired and unknown tokens give 401 without fallback, 503 while loading, no `Set-Cookie`, incoming session ignored, no crumb needed, and a realm that replaces `createFilter` (FR-043, FR-044)
- [X] T030 [P] [US1] Test the CLI over HTTP and WebSocket with `-bearer` and `-auth` in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCliTest.java`
- [X] T031 [P] [US1] Table-test delegation in `test/src/test/java/jenkins/security/serviceaccounts/DelegationTest.java`: actors × create, widen, narrow and create token, through the page and by direct POST. Refusals change nothing and list the missing permissions by folder (SC-004, FR-009 to FR-011)
- [X] T032 [P] [US1] Test identity conflicts in `test/src/test/java/jenkins/security/serviceaccounts/IdentityConflictTest.java`: existing user, user known only to the realm, realm error, case-only difference, and later sign-in by a person with an account's id through form, Basic and a single sign-on style filter (FR-002, FR-003)
- [X] T033 [P] [US1] Test in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountSelfManagementTest.java` that a service account with every offered permission cannot see or change service accounts, tokens, history, user records or API tokens (FR-016)
- [X] T034 [P] [US1] Test builds in `test/src/test/java/jenkins/security/serviceaccounts/BuildLimitTest.java` with stand-in authenticators for triggering user, fixed user, anonymous and none. Cover upstream chains, merged queue items, restart, resume by name, an unknown limit key, restricted agents and a job's own trigger token (FR-017, FR-045)

### Requests with a token

- [X] T035 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountCredential.java` (parses only `Authorization` headers with the reserved prefix) and `StaticTokenSecret.java` beside it (generates and hashes values), per `contracts/token-authentication.md`
- [X] T036 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/monitor/UsageTracker.java`: in-memory last use and count per token and account, written to `usage.xml` every 5 minutes and on shutdown, never per request (FR-025, FR-061)
- [X] T037 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountRequestAuthenticator.java` (depends on T035, T036): authenticate static tokens from the snapshot, hide the session, open the `TraversalWindow` when the URL needs it, set the crumb attribute, and run the request in `ACL.as2` with the exception-translation filters. Call `SecurityListener.fireAuthenticated2` and `fireFailedToAuthenticate` (R7, R20)
- [X] T038 [US1] Call the authenticator in `core/src/main/java/hudson/security/HudsonFilter.java` before the realm's filter and, after that filter, reject a person whose name is an account id. Accept the new attribute in `core/src/main/java/jenkins/security/ApiCrumbExclusion.java` (depends on T037)
- [X] T039 [P] [US1] Fail login for a name that is an account id in `core/src/main/java/hudson/security/AuthenticationProcessingFilter2.java` and `core/src/main/java/jenkins/security/BasicHeaderRealPasswordAuthenticator.java`

### Builds and other work done for the account

- [X] T040 [P] [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/access/BuildLimits.java`, storing each distinct limit once in `build-limits.xml`. Fields per `data-model.md`: `BuildLimit.limitKey`
- [X] T041 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java` as `@Restricted(Beta.class)` and `@since TODO`, with `description.jelly` in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/`. Fields per `data-model.md`: `ServiceAccountCause.userId`, `ServiceAccountCause.accountUuid`, `ServiceAccountCause.limitKey`, `ServiceAccountCause.tokenName`, `ServiceAccountCause.providerName`, `ServiceAccountCause.ruleName`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow`, `ServiceAccountCause.runId`. It must display correctly after the account is deleted, with all values escaped
- [X] T042 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/access/QueueSupport.java` and use it in `core/src/main/java/hudson/model/Queue.java` (depends on T040, T041). `schedule2` adds the cause before decision handlers run and replaces the account's plain `UserIdCause` or `CLICause`. When a build identity schedules work, the new cause keeps its limit. `Item.authenticate2` narrows a service-account answer to a build identity (R11)
- [X] T043 [US1] Judge build identities as a generic authenticated user for Agent/Build in `core/src/main/java/hudson/model/Node.java` and `core/src/main/java/hudson/model/queue/MappingWorksheet.java`. Ignore a job's trigger token and require Item/Build from service accounts in `core/src/main/java/hudson/model/BuildAuthorizationToken.java` (depends on T042)
- [X] T044 [P] [US1] Skip the resource-domain redirect for service-account requests in `core/src/main/java/hudson/model/DirectoryBrowserSupport.java`, still sending its restrictive Content-Security-Policy header. Cover workspace and artifact downloads with a resource root URL set in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountDownloadTest.java` (D3)
- [X] T045 [P] [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/monitor/ConfigurationChangeLogger.java`, a `SaveableListener` that logs configuration changes made by service accounts with their attribution (FR-046)

### Management

- [X] T046 [P] [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/monitor/ChangeLog.java`, writing to `changes.xml` and the controller log together with each change. Fields per `data-model.md`: `ChangeEntry.at`, `ChangeEntry.actor`, `ChangeEntry.action`, `ChangeEntry.details` (FR-058)
- [X] T047 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` with create, save and create-token operations (depends on T046). Require a signed-in person who owns the folder; refuse stale versions; run the id checks of R8; compute what becomes usable and check it on every grant's folder (R16). When the scope narrows, trim each rule's *Limit to* without turning "nothing" into "no limit" (FR-001, FR-004)
- [X] T048 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/ui/FolderServiceAccountsAction.java` and `FolderServiceAccountsActionFactory.java` beside it, with `index.jelly` and `create.jelly` in `core/src/main/resources/jenkins/security/serviceaccounts/ui/FolderServiceAccountsAction/`, for the account list and `create` in `contracts/management.md` (depends on T047). Anonymous visitors and service accounts get 404; members read and owners change (FR-051)
- [X] T049 [US1] Create `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` with `index.jelly` in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/` for `<name>/`, `save` and `createToken` (depends on T048). Show scope, tokens with creation, expiry and use, last use and change history. `createToken` returns the value once as JSON with `no-store`. Errors use the JSON forms of the contract (FR-024)
- [X] T050 [US1] Build the scope editor in `src/main/js/pages/service-accounts/scope-editor.js` and the one-time token display in `token-display.js` beside it, loaded from `index.js`. Show missing permissions next to the folder concerned. Test both in `src/test/js/service-accounts-editor.test.js`
- [X] T051 [P] [US1] Write field help in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/`, warning that Item/Configure and Run/Replay may let a bot change what a build runs

**Checkpoint**: Scenario 1 of `quickstart.md` passes. This is a usable MVP behind the flag.

---

## Phase 4: User Story 2 - Turn a bot off at once (Priority: P1)

**Goal**: Disabling, narrowing, deleting or revoking affects every request that starts after the change, for static and exchanged tokens.

**Independent Test**: Issue static tokens and mint exchanged tokens with the codec. After each kind of change, check the next request with each token.

### Tests for User Story 2

- [X] T052 [P] [US2] Unit-test the exchanged-token format in `core/src/test/java/jenkins/security/serviceaccounts/token/ExchangedTokenCodecTest.java`: round trip, changed payload, MAC or prefix, unknown version, expiry, 50 grants and the 6 KB limit
- [X] T053 [P] [US2] Unit-test patterns in `core/src/test/java/jenkins/security/serviceaccounts/oidc/GlobPatternTest.java`: `*` against `/`, `**`, literal characters, whole-value matching, letter case and bounded time on hostile input (FR-031)
- [X] T054 [P] [US2] Unit-test every reason code and the evaluation order of `contracts/claims-and-matching.md` in `core/src/test/java/jenkins/security/serviceaccounts/oidc/RuleMatcherTest.java`, including missing claims, pins, and pull-request runs against empty, `*` and `pull_request*` Event conditions
- [X] T055 [P] [US2] Test revocation in `test/src/test/java/jenkins/security/serviceaccounts/RevocationTest.java`: for each cause (disable, re-enable, delete, recreate, narrow, widen, rule deleted or changed, *Limit to* narrowed, provider removed, token revoked), issue, change, then request with each token kind (FR-018 to FR-023, SC-006). Include a restart, a running build, and reducing actions by an owner who lacks the account's permissions

### Implementation for User Story 2

- [X] T056 [P] [US2] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/NormalizedClaims.java`. Fields per `data-model.md`: `NormalizedClaims.repository`, `NormalizedClaims.branch`, `NormalizedClaims.environment`, `NormalizedClaims.event`, `NormalizedClaims.workflow`, `NormalizedClaims.repositoryId`, `NormalizedClaims.runId`, `NormalizedClaims.runAttempt`, `NormalizedClaims.jobId`, `NormalizedClaims.pullRequest`
- [X] T057 [P] [US2] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/GlobPattern.java` without regular expressions built from user input
- [X] T058 [US2] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleMatcher.java`, returning the first failure and all failing conditions per rule, with the pull-request and "must be named" rules complete (depends on T056, T057; D2) (FR-032, FR-036)
- [X] T059 [US2] Create `core/src/main/java/jenkins/security/serviceaccounts/token/ExchangedTokenCodec.java` with an `HMACConfidentialKey` (depends on T056). Payload fields per `data-model.md`: `ExchangedToken.v`, `ExchangedToken.jti`, `ExchangedToken.accountUuid`, `ExchangedToken.epoch`, `ExchangedToken.ruleUuid`, `ExchangedToken.providerUuid`, `ExchangedToken.grants`, `ExchangedToken.claims`, `ExchangedToken.iat`, `ExchangedToken.exp`
- [X] T060 [US2] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/IdentityProvider.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java`, a `GlobalConfiguration` storing providers and the maximum lifetime (15 minutes to 24 hours, default 12), and publish providers in the registry snapshot. Fields per `data-model.md`: `IdentityProvider.uuid`, `IdentityProvider.displayName`, `IdentityProvider.issuer`, `IdentityProvider.type` (FR-028)
- [X] T061 [US2] Accept exchanged tokens in `core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountRequestAuthenticator.java`, making every live-state check of R10 (depends on T058, T059, T060). `ServiceAccountAuthentication` computes the overlap of issued grants, current scope and current *Limit to* on each permission check. `QueueSupport` fills the cause's attribution from the token's claims
- [X] T062 [US2] Add disable (epoch + 1), re-enable (holds the full scope), delete and revoke-token operations to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`. Those that only reduce access need Item/Configure alone. Deleting removes the data directory (FR-011, FR-022)
- [X] T063 [US2] Add `enable`, `disable`, `delete` and `revokeToken` to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` and its `index.jelly`, with confirmation for delete and a note that re-enabling does not restore exchanged tokens (depends on T062)

**Checkpoint**: Scenario 2 of `quickstart.md` passes. Stories 1 and 2 together are the first safe release candidate.

---

## Phase 5: User Story 3 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

**Goal**: A pipeline exchanges its ID token for a short-lived Jenkins token, with no secret stored in CI.

**Independent Test**: Register the local test issuer, add one rule, and exchange ID tokens of matching and non-matching runs. Only matching runs get a token, and it starts the deploy job with full attribution.

### Tests for User Story 3

- [X] T064 [P] [US3] Create the local HTTPS issuer fixture `test/src/test/java/jenkins/security/serviceaccounts/LocalIssuer.java`: discovery document, keys, rotation, outage, redirects and oversized answers, and signed ID tokens with GitHub and GitLab claim sets. Tests supply an HTTP client that trusts its certificate; production code must have no such option
- [X] T065 [P] [US3] Unit-test the verifier in `core/src/test/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifierTest.java` with known vectors for each algorithm and `none`, HMAC with a public key, wrong key type, 1024-bit RSA, `crit`, missing expiry, the 60-second tolerance and audience forms (FR-038)
- [X] T066 [P] [US3] Unit-test `core/src/test/java/jenkins/security/serviceaccounts/oidc/StrictJsonTest.java`: size, nesting depth, duplicate keys, trailing data, and strings such as `null` and `[x]` that must stay strings
- [X] T067 [P] [US3] Table-test normalization for both platforms in `core/src/test/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizerTest.java`, including tags, merge requests, workflow file names containing `@refs/`, non-text claims and empty values (FR-033)
- [X] T068 [P] [US3] Test key handling in `test/src/test/java/jenkins/security/serviceaccounts/ProviderKeysTest.java`: issuer mismatch, no redirects, proxy use, one refresh a minute under concurrent unknown keys, and the 24-hour limit across a restart (FR-027)
- [X] T069 [P] [US3] Test `contracts/exchange-api.md` in `test/src/test/java/jenkins/security/serviceaccounts/ExchangeApiTest.java`: every status and body, identical `403` for unknown, disabled and non-matching accounts, repeated ID token, `GET` refused, query string ignored, `no-store`, no crumb, restart, lifetime cap, 256 successes with failures from the same address, and `429` for failures only (FR-037 to FR-042)
- [X] T070 [P] [US3] Test the whole flow in `test/src/test/java/jenkins/security/serviceaccounts/KeylessFlowTest.java`: exchange, start the build, and check the build's account, provider, repository, branch, workflow and run id (FR-045)

### Verification and providers

- [X] T071 [P] [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/StrictJson.java` on `JsonSlurper` in `CHAR_BUFFER` mode with size and depth checks first (R13)
- [X] T072 [P] [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizer.java` with GitHub and GitLab variants. A run counts as a pull request if any available claim says so
- [X] T073 [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderKeys.java` and `KeyRefreshWork.java` beside it: discovery, hourly and on-demand refresh, and storage in `service-accounts/providers/<uuid>.json` (depends on T071; R14). Key rules per `data-model.md`: `IdentityProvider.keys`
- [X] T074 [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java` with distinct internal results for each failure (depends on T071, T073; R13)
- [X] T075 [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java` with `index.jelly` in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink/`: Overall/Administer only, list providers and add one from the GitHub Actions or GitLab.com preset or a self-hosted issuer. Discovery and keys are checked before saving, and failures are explained (FR-026)

### Exchange

- [X] T076 [P] [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeThrottle.java`: 60 failures a minute per source address, bounded memory, successes never refused (R17)
- [X] T077 [P] [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistory.java` with write-behind, combined repeats and the two retention buckets (R18). Fields per `data-model.md`: `ExchangeHistoryEntry.id`, `ExchangeHistoryEntry.firstSeen`, `ExchangeHistoryEntry.lastSeen`, `ExchangeHistoryEntry.count`, `ExchangeHistoryEntry.providerUuid`, `ExchangeHistoryEntry.providerName`, `ExchangeHistoryEntry.outcome`, `ExchangeHistoryEntry.matchedRule`, `ExchangeHistoryEntry.ruleResults`, `ExchangeHistoryEntry.receivedClaims`, `ExchangeHistoryEntry.normalizedClaims`, `ExchangeHistoryEntry.keyId`, `ExchangeHistoryEntry.fingerprint`, `ExchangeHistoryEntry.related`. Keep unverified attempts as separate counters
- [X] T078 [P] [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/exchange/ActiveTokens.java`: an in-memory, bounded list of unexpired exchanged tokens by `jti` with rule, repository, run and expiry, without values (FR-054)
- [X] T079 [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java` following the contract's processing order (depends on T072, T074, T076, T077, T078). Mint a new token for every exchange, refuse one over 6 KB, and log failures with their reason, with control characters escaped and no token content
- [X] T080 [US3] Create `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeAction.java`, an unprotected root action without a menu entry, exposing only `POST /service-accounts/exchange`, and `ExchangeCrumbExclusion.java` beside it for exactly that path (depends on T079)

### Trust rules

- [X] T081 [US3] Accept added, edited, reordered and deleted rules in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` with the permission checks of R16. Refuse unknown providers and, until T089, any *Limit to* (D2)
- [X] T082 [US3] Add rules to `save` and to the page in `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` and its `index.jelly`, and create `src/main/js/pages/service-accounts/rule-editor.js` with provider, Repository, Branch, Environment, Event, Workflow, lifetime and order (depends on T081). Show the active-token list, saying that it restarts empty. Test in `src/test/js/service-accounts-rules.test.js` (FR-029, FR-036)

**Checkpoint**: The push, repeat, tag, unknown-account and restart cases of scenario 3 in `quickstart.md` pass. Pull-request runs are always refused unless a rule names their event.

---

## Phase 6: User Story 4 - Pull requests cannot deploy (Priority: P1)

**Goal**: Pull-request runs match only rules that name them, and can be limited to part of the account's scope.

**Independent Test**: With a `main` rule and a limited pull-request rule on one account, run both kinds of pipeline at the same time and compare what each token can do.

### Tests for User Story 4

- [X] T083 [P] [US4] Table-test every GitHub and GitLab run type from raw claims to rule result in `core/src/test/java/jenkins/security/serviceaccounts/oidc/PullRequestRunTest.java`, against rules with no Event, `*`, `pull_request*` and the exact event, including `merge_group`, `issue_comment`, `workflow_run`, `parent_pipeline` and `pipeline` (SC-005)
- [X] T084 [P] [US4] Test *Limit to* in `test/src/test/java/jenkins/security/serviceaccounts/LimitToTest.java`: subset check, deeper folder, empty effective scope recorded as `EMPTY_SCOPE` without trying later rules, scope narrowed after saving, and "nothing" never becoming "no limit" (FR-035)
- [X] T085 [P] [US4] Test in `test/src/test/java/jenkins/security/serviceaccounts/PullRequestIsolationTest.java` that simultaneous `main` and pull-request exchanges give different tokens with their own scope, that a pull-request token starts only `pr-checks` jobs, and that with builds running as the triggering user its build is limited too (FR-017, FR-041)

### Implementation for User Story 4

- [X] T086 [US4] Correct any run type that T083 shows to be misclassified in `core/src/main/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizer.java` or `RuleMatcher.java` beside it
- [X] T087 [US4] Compute the effective scope with *Limit to* in `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java`, and refuse and record an empty one
- [X] T088 [US4] Extend the "becomes usable" calculation in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` to rules with *Limit to*: narrowing needs no permissions; widening or removing the limit needs the new effective scope (R16)
- [X] T089 [US4] Allow *Limit to* in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`, enforcing the subset rule, and remove the refusal added in T081 (depends on T087, T088)
- [X] T090 [US4] Add *Limit to* to `src/main/js/pages/service-accounts/rule-editor.js`, with a clear difference between "no limit" and "nothing". Beside Event, explain that pull-request runs need the exact event and that GitLab does not state the target branch. Extend `src/test/js/service-accounts-rules.test.js` (depends on T089)

**Checkpoint**: All of scenario 3 in `quickstart.md` passes. The P1 stories are complete.

---

## Phase 7: User Story 5 - Reach a shared folder safely (Priority: P2)

**Goal**: An account can receive grants on other folders, whose owners can see and remove them.

**Independent Test**: Add grants on a second folder as a person who holds the permissions there and as one who does not. Then remove a grant as the second folder's owner.

### Tests for User Story 5

- [X] T091 [P] [US5] Test in `test/src/test/java/jenkins/security/serviceaccounts/SharedFolderTest.java`: cross-folder grants with and without the permissions, access to `k8s-rollout` with none to the rest of `platform/`, removal by the target's owner with immediate effect and no other control, and a recreated folder of the same name (FR-009, FR-012)
- [X] T092 [P] [US5] Test in `test/src/test/java/jenkins/security/serviceaccounts/FolderVisibilityTest.java` that unseen folder names appear only as placeholders on pages, in errors and in change history, and that submitting an unseen folder's id gives the same answer as a missing one (FR-052)

### Implementation for User Story 5

- [X] T093 [US5] Add a remove-grant operation for the granted folder's owner to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`. It also trims affected rules and is recorded with its actor. Refuse removal of the account's own-folder grant
- [X] T094 [US5] Show accounts from other folders with grants here or below, and add `removeGrant`, in `core/src/main/java/jenkins/security/serviceaccounts/ui/FolderServiceAccountsAction.java` and its `index.jelly` (depends on T093)
- [X] T095 [US5] Create `core/src/main/java/jenkins/security/serviceaccounts/ui/FolderNames.java`, the single place that turns a folder id into a name or a placeholder for the viewer, and use it in `ServiceAccountPage.java`, `FolderServiceAccountsAction.java` and the manager's error results
- [X] T096 [US5] Add a folder picker listing only visible folders to `src/main/js/pages/service-accounts/scope-editor.js`, with its data from `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`. Keep a hidden grant unchanged when the editor saves something else (depends on T095)

**Checkpoint**: Scenario 4 of `quickstart.md` passes.

---

## Phase 8: User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: A folder member finds why an exchange failed and works out a rule that matches.

**Independent Test**: Cause each kind of failure. As a folder member only, identify the cause and a working rule from the history and tester.

### Tests for User Story 6

- [X] T097 [P] [US6] Test the history in `test/src/test/java/jenkins/security/serviceaccounts/ExchangeHistoryTest.java`: 200 entries, at most 50 unrelated, repeats combined, e-mail claims dropped, unverified attempts only as counters, hostile claim text escaped, visibility per role, and restart (FR-047 to FR-053)
- [X] T098 [P] [US6] Test the tester in `test/src/test/java/jenkins/security/serviceaccounts/RuleTesterTest.java`: saved and draft rules, history entry and pasted token, expired but validly signed token, no token issued, nothing stored or logged, and saving refused for a member (FR-050)

### Implementation for User Story 6

- [X] T099 [US6] Create the history page: `history` in `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` and `history.jelly` in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/`, showing each entry's claims, per-rule reasons in plain language, repository identifier, key id and fingerprint, with unverified attempts shown separately
- [X] T100 [US6] Create `core/src/main/java/jenkins/security/serviceaccounts/ui/RuleTester.java` and expose it as `testRules` on `ServiceAccountPage`, reading a pasted token only from the request body and reusing `IdTokenVerifier`, `ClaimNormalizer` and `RuleMatcher` (depends on T099)
- [X] T101 [US6] Build the tester in `src/main/js/pages/service-accounts/rule-tester.js`, opened from a history entry or with a pasted token, with editable draft rules that can be copied as text for an owner. Test in `src/test/js/service-accounts-tester.test.js` (depends on T099, T100)

**Checkpoint**: Scenario 5 of `quickstart.md` passes.

---

## Phase 9: User Story 7 - One rule for a mirrored repository (Priority: P2)

**Goal**: One rule serves the same repository on several selected platforms and no others.

**Independent Test**: Register three providers, select two in a rule, and exchange tokens for the same repository name from all three.

### Tests for User Story 7

- [X] T102 [P] [US7] Test in `test/src/test/java/jenkins/security/serviceaccounts/MirroredRepositoryTest.java` with three local issuers: both selected providers succeed with their own attribution, the third is refused, a provider registered later is not added, and a pin for each provider matches only its own identifier (FR-030, FR-034)

### Implementation for User Story 7

- [X] T103 [US7] Support several providers and a repository identifier pin for each in `src/main/js/pages/service-accounts/rule-editor.js`, showing beside Repository how the name is written on each selected provider. Extend `src/test/js/service-accounts-rules.test.js`
- [X] T104 [US7] Bind and validate pins in `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`: a pin only for a selected provider, dropped with that provider; adding a provider or changing or removing a pin counts as widening
- [X] T105 [US7] Offer "copy identifier" beside the repository identifier in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/history.jelly` (depends on T099)

**Checkpoint**: Mirrored pipelines work with one rule.

---

## Phase 10: User Story 8 - Administer providers, limits and all accounts (Priority: P2)

**Goal**: Administrators manage providers, the maximum lifetime and all accounts in one place, by page or as configuration.

**Independent Test**: Add each preset and a self-hosted issuer, change the maximum lifetime, remove a provider, and check exchanges and tokens. Apply and export the example configuration.

### Tests for User Story 8

- [X] T106 [P] [US8] Test administration in `test/src/test/java/jenkins/security/serviceaccounts/AdministrationTest.java`: no provider means every exchange is refused, unreachable issuer, rename, issuer and type fixed after creation, removal rejecting tokens, lifetime cap, the all-accounts view and refusal for non-administrators
- [X] T107 [P] [US8] Test `contracts/configuration.md` in `test/src/test/java/jenkins/security/serviceaccounts/ConfigurationAsCodeTest.java` through data binding: apply, re-apply, omitted and empty lists, folder created later, managed account removed, UUIDs, tokens and history kept, id conflict, invalid declaration failing as a whole, and an export without secrets
- [X] T108 [P] [US8] Test each administrative monitor and the metrics in `test/src/test/java/jenkins/security/serviceaccounts/MonitoringTest.java`

### Implementation for User Story 8

- [X] T109 [US8] Add provider rename and remove, and the maximum lifetime, to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` and `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java`. Removing a provider removes it from all rules and flags rules left with none
- [X] T110 [US8] Add the view of all accounts with folder, state, scope and last use to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java` and its `index.jelly` (FR-055; depends on T109)
- [X] T111 [US8] Create `core/src/main/java/jenkins/security/serviceaccounts/monitor/ServiceAccountMetrics.java` and export it at `/manage/service-accounts/api/json`: exchanges by provider and result, active accounts, authentications by type (FR-059; depends on T110)
- [X] T112 [P] [US8] Create the five administrative monitors listed in `contracts/management.md` in `core/src/main/java/jenkins/security/serviceaccounts/monitor/`, one class each: `RootUrlMissingMonitor.java`, `StaleProviderKeysMonitor.java`, `DuplicateFolderIdMonitor.java`, `SuspendedAccountMonitor.java`, `PendingDeclarationMonitor.java`, with `message.jelly` for each in `core/src/main/resources/jenkins/security/serviceaccounts/monitor/`
- [X] T113 [US8] Add declarations to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` under `@Symbol("serviceAccounts")`, with data-bound classes in `core/src/main/java/jenkins/security/serviceaccounts/config/`. Keep accounts pending until their folder exists and apply them through `ServiceAccountManager` from `ServiceAccountItemListener` (R19; depends on T109) (FR-057)

**Checkpoint**: The provider and configuration checks of scenario 7 in `quickstart.md` pass.

---

## Phase 11: User Story 9 - Move an existing bot user to a service account (Priority: P3)

**Goal**: An administrator creates an account from an existing user's rights in a folder, leaving the user untouched.

**Independent Test**: Import users with narrow, broad and administrator permissions, and compare the proposed scope and the unchanged original.

### Tests for User Story 9

- [X] T114 [P] [US9] Test in `test/src/test/java/jenkins/security/serviceaccounts/ImportTest.java`: narrow, broad and administrator users, a user unknown to the realm, only offered item permissions proposed, nothing created before confirmation, rights changed between proposal and confirmation, and the user's permissions, tokens and file unchanged (FR-056)

### Implementation for User Story 9

- [X] T115 [US9] Create `core/src/main/java/jenkins/security/serviceaccounts/ui/ImportWizard.java` as `import` on `ServiceAccountsManagementLink`: propose a scope from the user's rights on the chosen folder, recompute it on confirmation, and create the account through `ServiceAccountManager`
- [X] T116 [US9] Create `index.jelly` and `confirm.jelly` in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ImportWizard/`, with the administrator-access warning, permissions that can be deselected, and a reminder to retire the old user (depends on T115)

**Checkpoint**: All user stories work.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Adoption, security, capacity and release

- [X] T117 [P] Warn on `core/src/main/resources/hudson/model/AbstractItem/confirm-rename.jelly` and in `confirm-rename.properties` beside it, only when the folder or one inside it owns accounts, that ids will change. Put the same notice about moves on the folder's Service accounts page. Test in `test/src/test/java/jenkins/security/serviceaccounts/RenameWarningTest.java`
- [X] T118 [P] Test for leaked secrets in `test/src/test/java/jenkins/security/serviceaccounts/SecretLeakageTest.java`: after a full scenario, search the home directory, logs, pages, API output and exported configuration for every ID token and `jksa_` value used (SC-013)
- [X] T119 [P] Extend `test/src/test/java/jenkins/security/serviceaccounts/PermissionMatrixTest.java` to every way of calling Jenkins (remote API, trigger, both CLI transports) with static and exchanged tokens (SC-003)
- [X] T120 [P] Create the opt-in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLoadTest.java` for the targets in scenario 8 of `quickstart.md`, including the check that requests write no account or user file (FR-061 to FR-063)
- [ ] T121 [P] Check the pages for keyboard use, screen-reader labels, dark theme and narrow windows. Add `src/main/scss/pages/_service-accounts.scss` and its import in `_index.scss` only if existing components are not enough
- [X] T122 [P] Write the user-facing help in `core/src/main/resources/jenkins/security/serviceaccounts/ui/FolderServiceAccountsAction/help.html`: workflow examples for both platforms, protected branches and Environment conditions, pull-request rules, and what disabling does. Put the notes for plugin authors (third-party ACLs in R5, identity by name in R8) in the Javadoc of `core/src/main/java/jenkins/security/serviceaccounts/package-info.java`
- [X] T123 Run the regression tests listed in `specs/001-service-accounts-keyless/quickstart.md`, then `mvn spotless:check`, Checkstyle, SpotBugs and `yarn lint`, and correct what they report in the files this feature changed
- [ ] T124 Do the manual checks of scenario 6 in `quickstart.md` with the real Authorize Project and Pipeline plugins, and the exchange with real GitHub and GitLab jobs. Record the results for the statements marked "verify" or *external* in `specs/001-service-accounts-keyless/research.md`
- [ ] T125 Have the Jenkins security team review the complete change against `specs/001-service-accounts-keyless/contracts/core-hooks.md`, and resolve the findings
- [X] T126 Remove the feature flag from `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java` and its callers so the feature is available on upgrade with no provider or account (FR-060), then repeat T123 (depends on T117 to T125)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──> Foundational ──> US1 ──> US2 ──> US3 ──┬──> US4
                            │                     ├──> US6
                            │                     ├──> US7   (T105 needs US6)
                            │                     └──> US8 ──> US9
                            └──> US5
All stories ──> Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Uses its request authentication, manager and pages |
| US3 (P1) | US2 | Uses the token codec, matcher and live-state check |
| US4 (P1) | US3 | Adds limits to rules and exchanges |
| US5 (P2) | US1 | Trimming rules is only observable after US3 |
| US6 (P2) | US3 | Displays the history US3 records |
| US7 (P2) | US3 | T105 also needs the history page (T099) |
| US8 (P2) | US3 | Extends its provider page |
| US9 (P3) | US1, and the administration page (T075) | |

### Within each phase

- Tests first, then model, services, pages and front end.
- A task without [P] runs after the tasks before it in its group. "Depends on" names the dependencies that matter most.
- These files are changed by several tasks and must not be edited in parallel: `ServiceAccountManager.java`, `ServiceAccountPage.java`, `ServiceAccountsConfiguration.java`, `ServiceAccountsManagementLink.java`, `rule-editor.js`, `scope-editor.js`, `User.java`, `Jenkins.java`. New texts are added to `Messages.properties` by most tasks; merge those additions as they come.
- Test tasks use `ServiceAccountFixtures` (T027) once it exists. T005 to T009 can start with their own minimal setup and move to it.

### Release constraints

- US3 must not be released without US4: until then, teams cannot give pull requests a limited token.
- Nothing is enabled by default before T126.

---

## Parallel Examples

**Foundational**: T004 to T009 together; after T018, T021 and T022 beside T019.

**User Story 1**

```bash
# Tests
Task: "T028 credential parsing", "T029 static tokens", "T030 CLI", "T031 delegation", "T032 id conflicts", "T033 self-management", "T034 builds"
# Then three tracks in different files
Task: "T035 to T039 requests with a token"
Task: "T040 to T045 builds and other work"
Task: "T046 to T051 management and pages"
```

**User Story 2**: T052 to T055 together, then T056 and T057 together.

**User Story 3**: T064 to T070 together (T068 to T070 use T064's fixture), then T071, T072, T076, T077 and T078 together.

**User Story 4**: T083, T084 and T085 together.

**User Story 5**: T091 and T092 together. The implementation tasks share files and run in order.

**User Story 6**: T097 and T098 together, then T099 before T100, since both change `ServiceAccountPage.java`.

**User Story 7**: T102 beside T103.

**User Story 8**: T106, T107 and T108 together, then T112 beside T109.

**User Story 9**: T114 beside T115.

**Across stories**: US5 beside US2 or US3, and US6, US7 and US8 beside each other, if the shared files above are coordinated.

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 and 2, and have the security team review them.
2. Complete Phase 3 (US1) and validate it with scenario 1 of `quickstart.md`.
3. Add Phase 4 (US2) before any real use, because self-service credentials need a reliable off switch.

### Incremental delivery

| Increment | Stories | Value |
|---|---|---|
| 1 | US1, US2 | Scoped bots with static tokens that can be turned off at once |
| 2 | US3, US4 | Keyless pipelines, safe for pull requests |
| 3 | US5, US6, US7, US8 | Shared folders, self-service debugging, mirrored repositories, administration |
| 4 | US9, Polish | Import, capacity proof, security review, flag removed |

### Notes

- Commit after each task or small group. Each commit should build and pass its tests.
- Every failure path must deny access: an unknown folder, limit, name or claim gives no permission.
- New API is marked `@since TODO`; only `ServiceAccountCause` is exposed to plugins.
- SC-001, SC-002, SC-007, SC-012 and SC-015 are measured with users after release and have no task here.
