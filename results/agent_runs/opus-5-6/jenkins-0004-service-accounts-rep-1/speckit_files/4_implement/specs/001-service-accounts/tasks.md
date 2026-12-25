---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's gates require an automated test for every behaviour, and negative tests for security rules.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US10)

## Conventions for every task

- Read the design section a task links to before starting. Field rules are defined in data-model.md and are cited, not repeated.
- New classes are `@Restricted(NoExternalUse.class)`, except the plugin API in [configuration.md](contracts/configuration.md#for-plugins-restrictedbetaclass), which is `@Restricted(Beta.class)`. No new library.
- Visible text is localizable: view `.properties` files, and one `Messages.properties` per subpackage. No inline scripts or styles; external values use escaped output.
- Test classes sit directly in the package `jenkins.security.serviceaccounts`, so that the quickstart commands find them. Only helpers needing package-private access go in a subpackage.
- Write a story's tests first and see them fail. Unknown or missing state always refuses.

---

## Phase 1: Setup

**Purpose**: Skeleton that later tasks fill in

- [X] T001 Create the feature flag (system property, default `false`) and the entry points `isServiceAccount(Authentication)` and `isServiceAccount(User)` in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java, as in [configuration.md](contracts/configuration.md) and [R17](research.md#r17-feature-flag)
- [X] T002 [P] Create the front-end skeleton: src/main/js/pages/service-accounts/index.js, a `pages/service-accounts` entry in webpack.config.js, and src/main/scss/pages/_service-accounts.scss loaded from src/main/scss/pages/_index.scss
- [X] T003 [P] Create the test helper test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTestSupport.java: turns the flag on; sets the root URL; builds real `cloudbees-folder` folders with matrix-auth users `dana` (owner) and `priya` (member) as in the quickstart's manual setup; sends requests with Bearer and Basic headers

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, storage, the single access decision, and the core hooks that enforce it (plan phase A)

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Tests

- [X] T004 [P] Unit-test `allows`, `intersect`, `impliedBy`, disabled permissions, dangling folder ids and the grant limit in core/src/test/java/jenkins/security/serviceaccounts/ScopeTest.java
- [X] T005 [P] Unit-test patterns, including many-wildcard inputs that would make a regular expression backtrack, and every refusal reason in core/src/test/java/jenkins/security/serviceaccounts/ClaimPatternTest.java and core/src/test/java/jenkins/security/serviceaccounts/RuleMatcherTest.java
- [X] T006 [P] Unit-test each step of the [decision order](contracts/access-control.md#decision-order) for `TOKEN`, `BUILD` and `UNBOUND`, each with a refusing case, in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAccessTest.java
- [X] T007 [P] Integration-test storage in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRegistryTest.java: restart and reload; folder rename, move, copy, delete and recreate under the same name; duplicate folder ids; id conflict after a move; a failed write publishes nothing; everything is refused before the registry is loaded
- [X] T008 [P] Early proof 2: integration-test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAclTest.java that guarded ACLs hold with real folders under unsecured, logged-in, matrix and project-matrix strategies, that a strategy's `SidACL` called directly refuses, and that without any account `getACL()` returns the strategy's own object
- [X] T009 [P] Early proof 1: integration-test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountPathTest.java that items below hidden parents work by URL, `@AncestorInPath`, redirects and `getItemByFullName`, and that hidden and missing parents both give an identical 404
- [X] T010 [P] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountUserTest.java that the account's `User` is labelled, is never written to or read from disk, has no self-administration rights, and that `impersonate2()` gives no item access

### Implementation

- [X] T011 [P] Implement the scope model in core/src/main/java/jenkins/security/serviceaccounts/model/OfferedPermission.java, core/src/main/java/jenkins/security/serviceaccounts/model/Grant.java and core/src/main/java/jenkins/security/serviceaccounts/model/Scope.java. Canonical rules in [data-model.md](data-model.md#scope-and-grant): `Scope.grants`, `Grant.folderId`, `Grant.permissions`; fixed bits in [data-model.md](data-model.md#offeredpermission)
- [X] T012 [P] Implement core/src/main/java/jenkins/security/serviceaccounts/model/TrustRule.java. Canonical rules in [data-model.md](data-model.md#trustrule): `TrustRule.uuid`, `TrustRule.name`, `TrustRule.providers`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.limitTo`, `TrustRule.lifetimeMinutes`
- [X] T013 [P] Implement core/src/main/java/jenkins/security/serviceaccounts/model/IdentityProvider.java with its type enum. Canonical rules in [data-model.md](data-model.md#identityprovider): `IdentityProvider.uuid`, `IdentityProvider.displayName`, `IdentityProvider.issuer`, `IdentityProvider.type`
- [X] T014 [P] Implement core/src/main/java/jenkins/security/serviceaccounts/model/StaticToken.java. Canonical rules in [data-model.md](data-model.md#statictoken): `StaticToken.uuid`, `StaticToken.name`, `StaticToken.hash`, `StaticToken.createdAt`, `StaticToken.createdBy`, `StaticToken.expiresOn`
- [X] T015 [P] Implement the value class core/src/main/java/jenkins/security/serviceaccounts/oidc/NormalizedClaims.java. Canonical rules, including size limits, in [data-model.md](data-model.md#normalizedclaims): `NormalizedClaims.repository`, `NormalizedClaims.branch`, `NormalizedClaims.environment`, `NormalizedClaims.event`, `NormalizedClaims.workflow`, `NormalizedClaims.pullRequest`, `NormalizedClaims.runId`
- [X] T016 Implement core/src/main/java/jenkins/security/serviceaccounts/model/ServiceAccount.java, with the derived id. Canonical rules in [data-model.md](data-model.md#serviceaccount): `ServiceAccount.uuid`, `ServiceAccount.name`, `ServiceAccount.description`, `ServiceAccount.enabled`, `ServiceAccount.epoch`, `ServiceAccount.scope`, `ServiceAccount.rules`, `ServiceAccount.staticTokens`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt` (depends on T011, T012, T014)
- [X] T017 Implement core/src/main/java/jenkins/security/serviceaccounts/oidc/ClaimPattern.java as a linear matcher ([R12](research.md#r12-patterns)) and core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleMatcher.java with all of [Matching a rule](contracts/claims.md#matching-a-rule), including the pull-request condition (depends on T012, T015)
- [X] T018 Implement core/src/main/java/jenkins/security/serviceaccounts/config/ServiceAccountsConfiguration.java as a `GlobalConfiguration` storing providers and the maximum lifetime (15 to 1440 minutes, default 720), with provider lookup by UUID and issuer; no page or remote key fetching yet (depends on T013)
- [X] T019 Implement permanent folder ids in core/src/main/java/jenkins/security/serviceaccounts/store/FolderIdentity.java ([R2](research.md#r2-storage-and-folder-identity)), created only when a folder first owns or is granted to an account
- [X] T020 Implement the snapshot and storage in core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountRegistry.java ([Files](data-model.md#files), [Registry](data-model.md#registry)): load after items are loaded, one lock for check, write and publish, indexes by UUID, id and token hash, conflict and duplicate detection (depends on T016, T018, T019)
- [X] T021 Implement core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountItemListener.java: update the registry on create, move and delete; remove grants and *Limit to* entries for deleted folders; refuse in `onCheckDelete` a service account deleting a folder whose subtree contains accounts (depends on T020)
- [X] T022 Implement core/src/main/java/jenkins/security/serviceaccounts/access/AccessTicket.java and core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAuthentication.java (kinds `TOKEN`, `BUILD`, `UNBOUND`; no authorities). Canonical ticket fields in [data-model.md](data-model.md#accessticket): `AccessTicket.accountUuid`, `AccessTicket.accountId`, `AccessTicket.staticTokenUuid`, `AccessTicket.epoch`, `AccessTicket.ruleUuid`, `AccessTicket.providerUuid`, `AccessTicket.issuedAccess`, `AccessTicket.claims`, `AccessTicket.runId`, `AccessTicket.expiresAt` (depends on T011, T015)
- [X] T023 Implement every step of the [decision order](contracts/access-control.md#decision-order) in core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAccess.java, reading the current registry snapshot each time; expose steps 1 to 4 separately for the request filter (depends on T020, T017, T022)
- [X] T024 Implement `guard` in core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAcl.java, delegating every ACL method for other callers, including both `hasCreatePermission2` overloads, and returning the original object when no account exists ([R3](research.md#r3-making-permission-decisions)) (depends on T023)
- [X] T025 [P] Guard `getACL()` in core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Job.java and core/src/main/java/hudson/model/View.java
- [X] T026 [P] Guard `getACL()` in core/src/main/java/hudson/model/Node.java, core/src/main/java/hudson/slaves/Cloud.java and core/src/main/java/jenkins/model/IComputer.java
- [X] T027 [P] Refuse service accounts in core/src/main/java/hudson/security/SidACL.java and in `Unsecured` in core/src/main/java/hudson/security/AuthorizationStrategy.java
- [X] T028 [P] Change core/src/main/java/hudson/model/User.java as in [R5](research.md#r5-the-user-record-of-a-service-account): guarded ACL without the self rule, transient labelled record, no load or save, unbound `impersonate2()`
- [X] T029 Implement core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountPathResolver.java and change core/src/main/java/jenkins/model/Jenkins.java: guarded `getACL()`, path resolution in `getTarget` and `getItemByFullName` ([R4](research.md#r4-reaching-items-below-hidden-parents-fr-015)), registry rebuild in `reload()`
- [X] T030 Check every other `getACL()` in core (`Run`, `MyViewsProperty`, `TaskAction`, `HudsonPrivateSecurityRealm`, `AbstractScmTagAction`) and every direct `getAuthorizationStrategy().getACL(...)` call; guard any that reaches a strategy unguarded, with a case for each in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAclTest.java (depends on T025, T026, T027, T028, T029)
- [X] T031 Run the existing FR-062 suites from the "Existing behaviour of human users" block of specs/001-service-accounts/quickstart.md, once with no account and once with an account present so that ACLs are wrapped; fix any regression (depends on T030)

**Checkpoint**: Early proofs 1 and 2 pass and human users are unaffected. If a proof fails, revise plan.md before continuing.

---

## Phase 3: User Story 1 - Create a narrowly scoped bot without an admin ticket (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates an account and a static token that can do only what they chose.

**Independent Test**: As `dana`, not an administrator, create `deployer` and a token, then run quickstart Scenario 1 over the remote API and the CLI.

### Tests for User Story 1

- [X] T032 [P] [US1] Integration-test creation, scope changes and static tokens in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountManagerTest.java: name and id rules, existing users with the id left unmodified, expiry limits, unoffered permissions rejected, refused saves change nothing
- [X] T033 [P] [US1] Integration-test SC-003 in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountDelegationTest.java for form and direct POST: permissions missing at the folder or on a nested item; tokens and widening for an over-privileged account; narrowing allowed; hidden items not named; bots refused for every action, including user API tokens for themselves
- [X] T034 [P] [US1] Integration-test SC-002 in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAccessMatrixTest.java: every offered permission × remote API, build trigger, CLI over HTTP and WebSocket × in and out of scope × the four strategies, with anonymous read on
- [X] T035 [P] [US1] Integration-test each row of [Using a token](contracts/http-api.md#using-a-token) for static tokens in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTokenFilterTest.java: no session, no crumb, 401 never falls back to anonymous or the realm, foreign Bearer values untouched, a person whose password looks like a token can sign in, a realm user with an account's id gets 401, `authenticated2` fires and `loggedIn` does not
- [X] T036 [P] [US1] Early proof 3: integration-test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountBuildTest.java causes for remote API, CLI, folded and upstream builds (SC-011), and build access under a test `QueueItemAuthenticator` that copies Authorize Project's algorithm; such builds get an agent and never exceed the token
- [X] T037 [P] [US1] Integration-test the pages in test/src/test/java/jenkins/security/serviceaccounts/FolderServiceAccountsActionTest.java: owner, member, anonymous and bot views; the token value appears only in the `no-store` create response; hidden folders are not named; a refused save keeps the input

### Implementation for User Story 1

- [X] T038 [P] [US1] Give generation and hashing in core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java a version argument, leaving version `11` behaviour unchanged ([R6](research.md#r6-token-formats))
- [X] T039 [P] [US1] Implement core/src/main/java/jenkins/security/serviceaccounts/store/DelegationCheck.java: every permission of the whole resulting scope, on each grant's folder and everything below it, with a result listing missing permissions by folder ([R13](research.md#r13-delegation-check-fr-011-to-fr-013))
- [X] T040 [P] [US1] Implement the per-account change history in core/src/main/java/jenkins/security/serviceaccounts/activity/ChangeLog.java and the logger in core/src/main/java/jenkins/security/serviceaccounts/activity/AuditLog.java, including the state-changing request line and a `CLIListener` for command names ([Log and events](contracts/configuration.md#log-and-events))
- [X] T041 [P] [US1] Implement core/src/main/java/jenkins/security/serviceaccounts/activity/TokenUsage.java: in-memory counters flushed at most once a minute and on shutdown. Canonical fields in [data-model.md](data-model.md#statictoken): `StaticToken.lastUsed`, `StaticToken.useCount`
- [X] T042 [US1] Implement core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java with create, describe, rename, change scope and create static token, enforcing [Who may change what](contracts/access-control.md#who-may-change-what) in the order: bot callers, ownership, delegation; records each change (depends on T038, T039, T040)
- [X] T043 [US1] Implement core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenFilter.java for static tokens and insert it before `BasicHeaderProcessor` in `createFilterImpl` in core/src/main/java/hudson/security/SecurityRealm.java ([R7](research.md#r7-checking-a-token)). Refuse Bearer `jsa_` tokens until T056. While the flag is off, still refuse recognised tokens. Reuse the attribute that `ApiCrumbExclusion` checks (depends on T041, T040)
- [X] T044 [P] [US1] Drop the session and answer 401 when a realm login uses an account's id in core/src/main/java/hudson/security/HudsonFilter.java, and reject such ids at sign-up in core/src/main/java/hudson/security/HudsonPrivateSecurityRealm.java
- [X] T045 [P] [US1] Refuse user API tokens created by or for service accounts, in endpoints and Java methods, in core/src/main/java/jenkins/security/ApiTokenProperty.java, and ignore account ids in core/src/main/java/jenkins/security/BasicApiTokenHelper.java
- [X] T046 [P] [US1] Stop logging undecodable `Authorization` headers in core/src/main/java/jenkins/security/BasicHeaderProcessor.java
- [X] T047 [P] [US1] Serve service-account requests without a resource-domain redirect, with the restrictive CSP header, in core/src/main/java/hudson/model/DirectoryBrowserSupport.java ([R10](research.md#r10-resource-domain)), with a case in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAccessMatrixTest.java
- [X] T048 [US1] Implement core/src/main/java/jenkins/security/serviceaccounts/build/ServiceAccountCause.java, its description view in core/src/main/resources/jenkins/security/serviceaccounts/build/ServiceAccountCause/description.jelly, and the `QueueDecisionHandler` core/src/main/java/jenkins/security/serviceaccounts/build/ServiceAccountCauseInjector.java. Canonical fields in [data-model.md](data-model.md#serviceaccountcause): `ServiceAccountCause.providerName`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow`, `ServiceAccountCause.runId`
- [X] T049 [US1] Implement core/src/main/java/jenkins/security/serviceaccounts/build/BuildAccess.java: narrow `Queue.Item.authenticate2()` in core/src/main/java/hudson/model/Queue.java, intersect the tickets of folded items, and answer only the scheduler's Agent/Build checks in core/src/main/java/hudson/model/Node.java and core/src/main/java/hudson/model/queue/MappingWorksheet.java ([R9](research.md#r9-builds-started-by-service-accounts-fr-022-fr-048)) (depends on T048)
- [X] T050 [US1] Implement the folder tab in core/src/main/java/jenkins/security/serviceaccounts/ui/FolderServiceAccountsAction.java and core/src/main/java/jenkins/security/serviceaccounts/ui/FolderServiceAccountsActionFactory.java, and the Stapler object for one account in core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java, with the `create`, `configure` and `tokens/create` endpoints ([Management endpoints](contracts/http-api.md#management-endpoints)) (depends on T042)
- [X] T051 [US1] Create the list, Overview, Tokens, Changes and create views with help files in core/src/main/resources/jenkins/security/serviceaccounts/ui/FolderServiceAccountsAction/ and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/ ([UI](contracts/ui.md#folder--service-accounts)) (depends on T050)
- [X] T052 [US1] Build the scope editor for the account's own folder and the one-time token display with a copy button in src/main/js/pages/service-accounts/scope-editor.js and src/main/js/pages/service-accounts/token.js, tested in src/test/js/service-accounts-scope.test.js (depends on T002, T051)

**Checkpoint**: Quickstart Scenario 1 passes. Do not release yet: revocation is User Story 2.

---

## Phase 4: User Story 2 - Turn a bot off immediately (Priority: P1)

**Goal**: Disabling, deleting, revoking or narrowing takes effect on the next request, for static and exchanged tokens.

**Independent Test**: Use a static token and an exchanged token minted directly through the codec, disable the account, and see the next request with each refused, also after a restart.

### Tests for User Story 2

- [X] T053 [P] [US2] Unit-test round trip, tampering, unknown versions, expiry and worst-case size under the 8 KB header limit in core/src/test/java/jenkins/security/serviceaccounts/ExchangedTokenCodecTest.java
- [X] T054 [P] [US2] Integration-test SC-004 in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRevocationTest.java for tokens in use, open CLI connections and after a restart: disable; re-enable (static works, exchanged does not); narrow the scope; widen it (old tokens gain nothing); revoke a token; delete a rule and recreate it under the same name; change a rule so the claims no longer match; remove a provider; delete and recreate the account; queued and running builds continue
- [X] T055 [P] [US2] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLifecycleTest.java who may disable, re-enable, delete and revoke, that only re-enabling needs the delegation check, and that each action is in the change history and audit log

### Implementation for User Story 2

- [X] T056 [US2] Implement core/src/main/java/jenkins/security/serviceaccounts/token/ExchangedTokenCodec.java with a dedicated `HMACConfidentialKey` and the payload of [Using a token](contracts/http-api.md#using-a-token), and accept these tokens in core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenFilter.java, as Bearer and Basic
- [X] T057 [US2] Add disable, enable, delete and revoke token to core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java, following the state table in [data-model.md](data-model.md#serviceaccount); `ServiceAccount.epoch` is written to disk before the change is published
- [X] T058 [US2] Add the `enable`, `disable`, `delete` and `tokens/revoke` endpoints to core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java, with confirmed actions, state and conflict warnings in core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/ (depends on T057)

**Checkpoint**: Quickstart Scenario 2 passes. Static-token accounts are complete (plan phase B).

---

## Phase 5: User Story 3 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

**Goal**: A CI job exchanges its ID token for a short-lived token of its own.

**Independent Test**: With a test issuer registered, exchange matching, non-matching, expired, wrongly signed and wrong-audience ID tokens and check each outcome.

### Tests for User Story 3

- [X] T059 [US3] Create the test issuer test/src/test/java/jenkins/security/serviceaccounts/oidc/TestIssuer.java, before the tests below that use it: generated RSA and EC keys, GitHub-shaped and GitLab-shaped claims, several issuers, failure and rotation modes, replacing the package-private document fetcher of `ProviderKeys`
- [X] T060 [P] [US3] Test verification in test/src/test/java/jenkins/security/serviceaccounts/IdTokenVerifierTest.java (in the `test` module, because `core` tests cannot use `TestIssuer`): each error category; `none`, `HS*`, algorithm and key type mismatch, short RSA keys; several audiences; trailing slash; the 60-second allowance; size and nesting limits; string claims such as `"null"` and `"[a]"`
- [X] T061 [P] [US3] Unit-test normalization, all [required test cases](contracts/claims.md#required-test-cases) and every pull-request signal, each alone, in core/src/test/java/jenkins/security/serviceaccounts/ClaimNormalizerTest.java
- [X] T062 [P] [US3] Integration-test provider handling in test/src/test/java/jenkins/security/serviceaccounts/ProviderKeysTest.java: no provider registered; both presets; unreachable, non-HTTPS, duplicate and mismatched issuers refused with a reason; rotation; one refresh a minute for unknown keys; 24-hour fallback, also after a restart; administrators only (User Story 9, scenarios 1 to 4)
- [X] T063 [P] [US3] Integration-test the exchange in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountExchangeTest.java: every row of the [status table](contracts/http-api.md#token-exchange); identical 403 bodies and no user record created; anonymous without Overall/Read; repeated exchange gives different tokens; rule order; no root URL; the failure limit still lets a valid job through; `/manage/service-accounts` is not shadowed
- [X] T064 [P] [US3] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/TrustRuleManagementTest.java adding, changing, ordering and deleting rules, their field rules, and the delegation check on each except deletion

### Implementation for User Story 3

- [ ] T065 [P] [US3] Early proof 4: record the ID-token claims of merge-request, child and downstream pipelines from a real GitLab instance under R11 in specs/001-service-accounts/research.md, with tokens and personal data removed. Needs a person with GitLab access; if unavailable, leave this unchecked and keep the fail-closed rule. It blocks T113, not the tasks below
- [X] T066 [P] [US3] Implement core/src/main/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizer.java with the complete [normalization](contracts/claims.md#normalization) and [pull-request signals](contracts/claims.md#pull-request-runs). Do not merge it without the pull-request part
- [X] T067 [P] [US3] Implement core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderKeys.java: discovery check, fetching through the proxy, hourly refresh, limited refresh for unknown keys, disk copy ([R8](research.md#r8-verifying-id-tokens))
- [X] T068 [US3] Implement core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java in the check order of R8, taking the audience only from `JenkinsLocationConfiguration.getUrl()` (depends on T067)
- [X] T069 [P] [US3] Implement recording in core/src/main/java/jenkins/security/serviceaccounts/activity/ExchangeHistory.java: three bounded lists, merging, email masking, size limit, batched writes flushed on shutdown ([R14](research.md#r14-history-usage-and-flood-control)). Canonical fields in [data-model.md](data-model.md#exchangehistoryentry): `ExchangeHistoryEntry.firstAt`, `ExchangeHistoryEntry.lastAt`, `ExchangeHistoryEntry.count`, `ExchangeHistoryEntry.providerUuid`, `ExchangeHistoryEntry.providerName`, `ExchangeHistoryEntry.result`, `ExchangeHistoryEntry.ruleName`, `ExchangeHistoryEntry.normalizedClaims`, `ExchangeHistoryEntry.rawClaims`
- [X] T070 [P] [US3] Implement the per-address limit and shared verification slots in core/src/main/java/jenkins/security/serviceaccounts/exchange/FailureLimiter.java, with unit tests in core/src/test/java/jenkins/security/serviceaccounts/FailureLimiterTest.java
- [X] T071 [US3] Add create, change, reorder and delete rule to core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java, validating against data-model.md: `TrustRule.providers`, `TrustRule.repository`, `TrustRule.limitTo` and `TrustRule.lifetimeMinutes`
- [X] T072 [US3] Implement the endpoint in core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountExchange.java and core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeCrumbExclusion.java. Issued access is the scope intersected with the rule's *Limit to*; expiry is capped by the controller maximum; every outcome is recorded and logged by reason category, never with submitted values (depends on T068, T066, T069, T070, T056)
- [X] T073 [US3] Implement the administrator page core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsLink.java with provider presets, add, edit and remove, key status and last error, in core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsLink/; saving fetches keys and fails with the reason (depends on T067)
- [X] T074 [US3] Add the rule list and editor (provider checkboxes, conditions, lifetime, order by drag-and-drop and keyboard, warning when Branch, Environment and Event are all empty) to core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java, core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/ and src/main/js/pages/service-accounts/rule-editor.js, tested in src/test/js/service-accounts-rules.test.js (depends on T071)
- [X] T075 [US3] Show provider, repository, branch, workflow and run id as plain text in core/src/main/resources/jenkins/security/serviceaccounts/build/ServiceAccountCause/description.jelly and in the audit lines of core/src/main/java/jenkins/security/serviceaccounts/activity/AuditLog.java, with keyless cases in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountBuildTest.java

**Checkpoint**: An exchanged token starts a job, and the build names the CI run.

---

## Phase 6: User Story 4 - Pull requests cannot deploy (Priority: P1)

**Goal**: Pull-request runs match only rules that name their event, and can be limited further.

**Independent Test**: Exchange pull-request ID tokens targeting `main` from both providers against rules with and without the event.

### Tests for User Story 4

- [X] T076 [P] [US4] Integration-test SC-005 in test/src/test/java/jenkins/security/serviceaccounts/PullRequestExchangeTest.java: every pull-request event on both providers against rules with an empty, wildcard, different and exact event; a merge request whose source branch is `main`; child pipelines; Omar's two rules with a live `main` token; the reason in the history
- [X] T077 [P] [US4] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/LimitToTest.java that *Limit to* must lie within the scope, never restores removed access, applies to live tokens when narrowed, and means no access when emptied, also by folder deletion
- [X] T078 [P] [US4] Integration-test quickstart Scenario 7 in test/src/test/java/jenkins/security/serviceaccounts/PullRequestBuildTest.java: a check job started by the pull-request token and run as the triggering user cannot start `deploy`, also when folded with a `main` run's queue item

### Implementation for User Story 4

- [X] T079 [US4] Add the *Limit to* editor, keeping "whole scope" distinct from "no access", and the note that pull requests need an exact event, to src/main/js/pages/service-accounts/rule-editor.js and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/
- [X] T080 [US4] Make T076, T077 and T078 pass, fixing gaps in core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleMatcher.java, core/src/main/java/jenkins/security/serviceaccounts/model/Scope.java and core/src/main/java/jenkins/security/serviceaccounts/build/BuildAccess.java; the child-pipeline refusal advises exchanging in the parent pipeline

**Checkpoint**: Quickstart Scenario 3 passes. All P1 stories work together.

---

## Phase 7: User Story 5 - Reach a shared folder owned by another team (Priority: P2)

**Goal**: An account can hold grants in several folders, each limited by what its owner holds there.

**Independent Test**: Add a second folder as someone who does, then someone who does not, hold the permissions there, and use the token.

### Tests for User Story 5

- [X] T081 [P] [US5] Integration-test quickstart Scenario 4 in test/src/test/java/jenkins/security/serviceaccounts/SharedFolderTest.java: grant accepted and refused per folder; `platform` hidden in HTML, remote API and CLI; folder renamed, moved, and deleted then recreated; an empty first grant; the picker offers only visible folders

### Implementation for User Story 5

- [X] T082 [US5] Add the *Add folder* data, limited to folders the person can see, and per-folder held permissions to core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java
- [X] T083 [US5] Extend src/main/js/pages/service-accounts/scope-editor.js and src/test/js/service-accounts-scope.test.js with several folder rows, disabled permissions with explanations, and missing permissions shown per folder after a refused save (depends on T082)

**Checkpoint**: Quickstart Scenario 4 passes.

---

## Phase 8: User Story 6 - Debug a failed exchange without an administrator (Priority: P2)

**Goal**: A folder member sees why an exchange failed and tests a changed rule.

**Independent Test**: Cause a failed exchange, then as `priya` diagnose it and find a rule that would match, without the ID token.

### Tests for User Story 6

- [X] T084 [P] [US6] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/ExchangeHistoryTest.java: members see claims and reasons, anonymous visitors and bots do not; thousands of foreign or unverified attempts do not displace the team's entries; emails masked; markup in claims shown as text; entries survive a restart
- [X] T085 [P] [US6] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/RuleTesterTest.java recorded and pasted attempts against saved and draft rules; nothing is issued, stored, logged or changed; `priya` cannot save a rule
- [X] T086 [P] [US6] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/IssuedRunsTest.java that live runs are listed without token values, removed on expiry, and shown as revoked when the rule, provider or epoch is no longer current

### Implementation for User Story 6

- [X] T087 [P] [US6] Implement core/src/main/java/jenkins/security/serviceaccounts/activity/IssuedRuns.java and record each issue in core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountExchange.java. Canonical fields in [data-model.md](data-model.md#issuedrun): `IssuedRun.ruleUuid`, `IssuedRun.providerUuid`, `IssuedRun.epoch`, `IssuedRun.claims`, `IssuedRun.runId`, `IssuedRun.firstIssuedAt`, `IssuedRun.lastExpiresAt`, `IssuedRun.count`
- [X] T088 [P] [US6] Implement core/src/main/java/jenkins/security/serviceaccounts/ui/RuleTester.java with `tester/evaluate` as a crumb-protected POST. Pasted tokens go through `IdTokenVerifier`; recorded attempts are labelled "previously verified"
- [X] T089 [US6] Add the history page with its separate sections, and live runs on the Tokens page, to core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/ (depends on T087)
- [X] T090 [US6] Add the tester page in core/src/main/resources/jenkins/security/serviceaccounts/ui/RuleTester/ and src/main/js/pages/service-accounts/rule-tester.js, reusing the rule editor for drafts, tested in src/test/js/service-accounts-tester.test.js (depends on T088, T089)

**Checkpoint**: Quickstart Scenario 5 passes.

---

## Phase 9: User Story 7 - One rule for a mirrored repository (Priority: P2)

**Goal**: One rule serves several explicitly chosen providers.

**Independent Test**: Register three providers, select two in a rule, and exchange from all three.

### Tests for User Story 7

- [X] T091 [P] [US7] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/MultiProviderRuleTest.java that both selected providers match, a third with the same repository name does not, a newly registered provider matches nothing, and a removed and re-added provider must be selected again

### Implementation for User Story 7

- [X] T092 [US7] Show the repository as written on each selected provider, and the warning about same-named repositories, in src/main/js/pages/service-accounts/rule-editor.js and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/, with cases in src/test/js/service-accounts-rules.test.js

**Checkpoint**: One rule serves both mirrors and no other provider.

---

## Phase 10: User Story 8 - Long releases and matrix fan-out (Priority: P2)

**Goal**: 12-hour tokens survive restarts, and 256 jobs can exchange within a minute.

**Independent Test**: Use a token before and after a restart; run 256 exchanges for one account in one minute.

### Tests for User Story 8

- [X] T093 [P] [US8] Integration-test SC-008 in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRestartTest.java with `RealJenkinsExtension` and a shifted clock: a 12-hour token keeps its limits after a restart and is refused after expiry; an earlier exchange does not shorten a later one; the lifetime cap applies to new tokens only
- [X] T094 [P] [US8] Create test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLoadTest.java for SC-006 and SC-007, run only when a system property is set: 256 exchanges and 4,000 calls in a minute, p95 under 150 ms, no file write per call, no user configuration read, and earlier history entries kept

### Implementation for User Story 8

- [X] T095 [US8] Run both tests and correct any excess locking, writing or parsing in core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenFilter.java, core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountExchange.java and core/src/main/java/jenkins/security/serviceaccounts/activity/ExchangeHistory.java; record the measured figures in specs/001-service-accounts/research.md under R14
- [X] T096 [US8] Show the effective lifetime when the controller maximum is lower than the rule's, in the rule editor and Overview, in core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/ and src/main/js/pages/service-accounts/rule-editor.js

**Checkpoint**: Quickstart Scenario 6 passes.

---

## Phase 11: User Story 9 - Administer providers and see every account (Priority: P2)

**Goal**: Administrators review all accounts, set the maximum lifetime, use Configuration as Code, and are told about problems. Provider registration already shipped with User Story 3.

**Independent Test**: Register a preset and a self-hosted issuer, reject an invalid one, and view accounts across folders.

### Tests for User Story 9

- [X] T097 [P] [US9] Integration-test test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsLinkTest.java: administrators only; every account with every folder it reaches; editing accounts from there; maximum-lifetime limits; `api/json` counters
- [X] T098 [P] [US9] Integration-test test/src/test/java/jenkins/security/serviceaccounts/DeclaredAccountsTest.java by binding the documented structure with the `structs` test dependency: UI validation applies, bots and unprivileged callers are refused, folders created later, unchanged reapply revokes nothing, omitted and empty `limitTo`, omitted accounts kept, no token or hash exported
- [X] T099 [P] [US9] Integration-test test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountMonitorsTest.java for each administrative monitor in [UI › Elsewhere](contracts/ui.md#elsewhere), appearing and clearing

### Implementation for User Story 9

- [X] T100 [P] [US9] Implement core/src/main/java/jenkins/security/serviceaccounts/activity/ServiceAccountMetrics.java and count in core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountExchange.java and core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenFilter.java ([R16](research.md#r16-metrics-and-audit-log))
- [X] T101 [P] [US9] Implement core/src/main/java/jenkins/security/serviceaccounts/config/DeclaredAccounts.java and its data-bound types, and add the `serviceAccounts` symbol, security category and `accounts` property to core/src/main/java/jenkins/security/serviceaccounts/config/ServiceAccountsConfiguration.java. Changes go through `ServiceAccountManager` once items are loaded or the folder is created ([R15](research.md#r15-configuration-as-code))
- [X] T102 [US9] Implement the administrative monitors in core/src/main/java/jenkins/security/serviceaccounts/config/ with views in core/src/main/resources/jenkins/security/serviceaccounts/config/ (depends on T101)
- [X] T103 [US9] Add the all-accounts overview, maximum lifetime, counters and `api/json` to core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsLink.java and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsLink/ (depends on T100)

**Checkpoint**: Every account can be reviewed and managed from one page.

---

## Phase 12: User Story 10 - Replace an existing bot user (Priority: P3)

**Goal**: An administrator creates an account from an existing user, who stays untouched.

**Independent Test**: Import a user holding both folder and global permissions and review the result.

### Tests for User Story 10

- [X] T104 [P] [US10] Integration-test in test/src/test/java/jenkins/security/serviceaccounts/UserImportTest.java: only offered item permissions proposed, omitted ones listed, nothing created before confirmation, id conflicts and non-administrators refused, and the old user's configuration file and tokens unchanged

### Implementation for User Story 10

- [X] T105 [US10] Implement core/src/main/java/jenkins/security/serviceaccounts/ui/UserImport.java: work out the user's permissions on the chosen folder, propose offered ones, list the rest, create through `ServiceAccountManager` on confirmation; explain when the realm cannot supply the user's authorities
- [X] T106 [US10] Add the import, review and result pages in core/src/main/resources/jenkins/security/serviceaccounts/ui/UserImport/, linked from core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsLink/, ending with the reminder to disable the old user (depends on T105)

**Checkpoint**: All user stories are complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Release checks (plan phase G)

- [X] T107 [P] Test SC-010 in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLeakTest.java: use marker ID, static and exchanged tokens in every flow, including errors, then search `$JENKINS_HOME`, logs at `ALL`, remote API and `config.xml` exports
- [X] T108 [P] Test the disabled flag in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountFeatureFlagTest.java: no tab, page or endpoint, and tokens still refused rather than anonymous
- [X] T109 [P] Check all pages for keyboard use, screen-reader labels, dark theme and the enforced CSP; fix in src/main/js/pages/service-accounts/, src/main/scss/pages/_service-accounts.scss and core/src/main/resources/jenkins/security/serviceaccounts/ui/
- [X] T110 Apply and export the example in specs/001-service-accounts/contracts/configuration.md with the real Configuration as Code plugin on a manual instance; fix differences in core/src/main/java/jenkins/security/serviceaccounts/config/ServiceAccountsConfiguration.java
- [X] T111 Review the whole change against specs/001-service-accounts/contracts/access-control.md and FR-001 to FR-062 in specs/001-service-accounts/spec.md, as someone other than the author; add a negative test for each finding
- [X] T112 Run Checkstyle, Spotless, SpotBugs, `yarn lint`, `yarn test` and all suites in specs/001-service-accounts/quickstart.md, then its manual scenarios; fix failures
- [ ] T113 Turn the flag on by default in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java and update test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountFeatureFlagTest.java. Only after User Stories 1 to 4 and T065, T095, T107, T111 and T112 are complete

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup → Foundational → stories → Polish.** Foundational blocks every story.
- Stories build on each other as follows. "Extends" means the same files, so do them one after the other.

| Story | Needs | Reason |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | Extends the manager, filter and account page |
| US3 | US2 | Needs the token codec and revocation |
| US4 | US3 | Needs exchanges and the rule editor |
| US5 | US1 | Extends the scope editor |
| US6 | US3 | Shows what the exchange records |
| US7 | US3, US4 | Extends the rule editor |
| US8 | US3, US7 | Measures the exchange; extends the rule editor |
| US9 | US3 | Extends the administrator page |
| US10 | US9 | Extends the administrator page |

### Release limits

- Do not release US1 without US2, or US3 without US4.
- If time runs short, US10 and then the overview part of US9 (T103) can move to a later weekly.

### Within a story

Tests, then model and services, then pages, then scripts. In a group of [P] tasks, tasks without [P] wait for the ones named in their "depends on" note.

### Parallel opportunities

- US5 can run alongside US2 to US4 if edits to `ServiceAccountPage.java` are coordinated.
- After US4, US6 and US9 can run in parallel with US7 followed by US8; US6 and US9 both add calls to `ServiceAccountExchange.java`.

---

## Parallel Examples

```text
Foundational  Model:       T011, T012, T013, T014, T015
              Core hooks:  T025, T026, T027, T028
US1           Tests:       T032, T033, T034, T035, T036, T037
              Services:    T038, T039, T040, T041
              Core hooks:  T044, T045, T046, T047
US2           Tests:       T053, T054, T055
US3           Tests:       T060, T061, T062, T063, T064 (after T059)
              Services:    T066, T067, T069, T070
US4           Tests:       T076, T077, T078
US5           T081 alongside T082
US6           Tests:       T084, T085, T086
              Services:    T087, T088
US7           T091 alongside T092
US8           T093, T094
US9           Tests:       T097, T098, T099
              Services:    T100, T101
US10          T104 alongside T105
```

---

## Implementation Strategy

1. **MVP**: Setup, Foundational and US1 give a demonstrable scoped bot. The smallest *releasable* step adds US2.
2. **Keyless**: US3 and US4 together.
3. **Then** US5, US6, US7, US8 and US9 in priority order, and US10 last.
4. **Release**: Polish, ending with the flag.

Each phase can be merged on its own behind the flag. Stop at each checkpoint and run the named quickstart scenario.

---

## Decisions made while generating these tasks

- **Path resolution and matching are foundational**, not part of US5 and US4. An account in a nested folder needs path resolution in US1, and the access decision re-checks rules on every request.
- **Build access is in US1**, because FR-022 covers static tokens too. US4 tests it with pull-request tokens.
- **Complete pull-request detection is in US3**, so no merged version treats a pull request as a push.
- **Provider registration is in US3**, as the spec says it ships with that story.
- **Configuration as Code is tested by structure binding.** The plugin is not a test dependency today and the plan adds none; T110 checks the real plugin by hand.
- **Not tasks here**: SC-001, SC-009 and SC-012, which are measured with design partners, and user documentation on jenkins.io, which is in another repository.
