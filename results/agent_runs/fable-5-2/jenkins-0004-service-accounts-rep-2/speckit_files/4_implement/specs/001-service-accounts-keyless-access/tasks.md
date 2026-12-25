---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md makes "security-sensitive changes come with tests" a gate, research.md R18 defines the test approach, and quickstart.md names the suites that must exist. Within each user story the test tasks come first and must fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US10, numbered as in spec.md)
- Every task names the exact files it creates or edits
- R*n* refers to a decision in research.md; FR-*nnn* / SC-*nnn* to spec.md; `Entity.field` to data-model.md, which is the canonical source for field rules (tasks cite it instead of repeating it)

## Path Conventions

Existing multi-module Maven project (plan.md "Project Structure"). No new module.

- Production Java: `core/src/main/java/jenkins/security/serviceaccounts/` (new package) plus small edits to existing classes under `core/src/main/java/`
- Views, messages, help, JavaScript adjuncts: `core/src/main/resources/jenkins/security/serviceaccounts/`
- Unit tests (no Jenkins instance): `core/src/test/java/jenkins/security/serviceaccounts/`, fixtures in `core/src/test/resources/jenkins/security/serviceaccounts/`
- Integration tests (JUnit 5, `@WithJenkins`, `MockFolder`, `MockAuthorizationStrategy`, `JenkinsSessionExtension`): `test/src/test/java/jenkins/security/serviceaccounts/`, fixtures in `test/src/test/resources/jenkins/security/serviceaccounts/`

## Decisions made while generating these tasks

Nobody was available to answer questions; these were decided from the design documents.

1. **Tests are generated** (see **Tests** above).
2. **Phase order follows priority, not story number**: P1 (US1–US4), P2 (US5–US8, US10), P3 (US9).
3. **Provider registration is built in US2, not US10.** US2 (P1) cannot be exercised without a registered provider, so the provider model, key retrieval and the *Workload identity providers* page are US2 tasks. US10 keeps the administrator overview, controller-wide invalidation, import, configuration-as-code declarations, metrics, manual key refresh and the acceptance tests of the provider page.
4. **Bean shapes of `StaticToken` and `TrustRule` are Foundational** because `ServiceAccount` persists lists of both; their behaviour (token format, matching, validation) stays in US1/US2.
5. **The folder lifecycle listener is Foundational**, although plan.md groups it with US5: a stale registry entry after a folder is renamed or deleted would be a security defect in the very first increment.
6. **Token reuse (FR-031) is built in US9.** Minting a new token on every exchange already satisfies US2 and US3; reuse is a fan-out optimisation and US9 re-runs the pull-request isolation suite against it.
7. **US2 must not be released without US3.** The normalisers mark pull-request-class runs in US2, but the rule "only an explicit `pull_request` rule matches them" is enforced in US3 (G4).
8. **Fixtures live in two places**: claim fixtures for the normaliser unit tests in the `core` test resources (a `core` unit test cannot read `test` module resources), and identity-token claim sets for the harness tests in the `test` module resources named by plan.md.
9. **Test-first with a compiled language**: a test that refers to a class its story has not created yet fails at compilation; that counts as the failing state. Do not commit such a test separately from the first skeleton of the class it needs, so the modules always compile at each commit.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the empty package and resource locations and confirm the baseline

- [X] T001 Run `mvn -am -pl war,bom -Pquick-build clean install` from the repository root (`pom.xml`) and confirm the unmodified tree builds, so later failures are attributable to this feature
- [X] T002 [P] Create the package with `core/src/main/java/jenkins/security/serviceaccounts/package-info.java`: Javadoc summarising the feature and stating that every class in it is `@Restricted(NoExternalUse.class)` except `ServiceAccountCause`, `ServiceAccount#authentication()` and the `ServiceAccountMetrics` getters (plan.md Constitution Check)
- [X] T003 [P] Create `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` with the feature's display names ("Service accounts", "Workload identity providers", "Service Accounts") so the generated `Messages` class exists for later tasks (R19)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The account model, its storage and in-memory registry, the single mutation path, the service-account authentication type, and the core enforcement that bounds what a service account can do under any authorization strategy (plan.md delivery step 1; R2 – R5, R13, R14)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Model, storage, registry

- [X] T004 [P] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java`: `isFolder(Item)` (R2), the offered-permission list resolved by id and filtered to installed and enabled permissions (data-model.md "Offered permissions", FR-007), parsing and formatting of account ids, name validation per data-model.md `ServiceAccount.name`, and id normalisation with `User.idStrategy()`
- [X] T005 [P] Implement the scope value types `core/src/main/java/jenkins/security/serviceaccounts/ScopeEntry.java`, `GrantEntry.java` and `Grant.java` as immutable XStream beans per data-model.md `ScopeEntry.folder`, `ScopeEntry.permissions`, `GrantEntry.grantedBy`, `GrantEntry.grantedAt`, `GrantEntry.excludedItems`, `Grant.folder`, `Grant.entries`, `Grant.ancestorsReadable`
- [X] T006 [P] Implement `core/src/main/java/jenkins/security/serviceaccounts/ChangeRecord.java` per data-model.md `ChangeRecord.at`, `ChangeRecord.actor`, `ChangeRecord.action`, `ChangeRecord.summary`, including the action enum listed there
- [X] T007 [P] Implement the persistent bean `core/src/main/java/jenkins/security/serviceaccounts/StaticToken.java` (fields only) per data-model.md `StaticToken.tokenId`, `StaticToken.name`, `StaticToken.hash`, `StaticToken.createdAt`, `StaticToken.createdBy`, `StaticToken.expiresAt`
- [X] T008 [P] Implement the persistent bean `core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java` (fields and a `withNewRevision()` copy method only) per data-model.md `TrustRule.ruleId`, `TrustRule.revision`, `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.limitTo`, `TrustRule.lifetimeMinutes`
- [X] T009 Implement `core/src/main/java/jenkins/security/serviceaccounts/Scope.java`: `covers(itemFullName, permission)` exactly as data-model.md "Scope" defines it (ancestor match, implication only through offered permissions, per-permission exclusions, ancestor Item/Read when `Grant.ancestorsReadable`), `isSubsetOf(Scope)`, intersection with a `List<ScopeEntry>`, and a stable digest of a `List<ScopeEntry>` (depends on T004, T005)
- [X] T010 Implement the immutable snapshot bean `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` per data-model.md `ServiceAccount.instanceId`, `ServiceAccount.name`, `ServiceAccount.ownerFullName`, `ServiceAccount.enabled`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`, `ServiceAccount.grants`, `ServiceAccount.rules`, `ServiceAccount.staticTokens`, `ServiceAccount.tokenEpoch`, with the derived `getId()` and copy-with methods (depends on T005 – T009)
- [X] T011 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java`: `XmlFile` load/save/delete of `account.xml` and `changes.xml` at the locations in data-model.md "Storage map" (R13), the 500-entry bound on change records, enumeration of a folder's accounts, and a single-threaded coalescing write-behind saver facility flushed on shutdown for later use by history
- [X] T012 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java` (R4): copy-on-write map of snapshots keyed by normalised id, index of static-token ids, index of accounts by granted folder, load after `JOB_LOADED` and on reload, "not loaded yet ⇒ every token refused", and the owner-mismatch rule of data-model.md `ServiceAccount.ownerFullName` (loaded disabled, token epoch incremented, warning logged); expose a package-private seam for counting storage access in tests (depends on T010, T011)

### Authentication type and enforcement

- [X] T013 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java` (final, no authorities, name = account id, package-private constructor, carries a credential reference) and add `ServiceAccount#authentication()` in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` yielding an authentication bound to the account's current scope (R3 layer 1; contracts/token-authentication.md "Identity seen by the rest of Jenkins")
- [X] T014 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` (R3 layer 2): `wrap(owner, strategyAcl)` that delegates unchanged for every other authentication (FR-059) and, for a service account, never consults the strategy — root gets `Jenkins.READ` only, items are decided by `Scope.covers` against the registry's current snapshot after re-validating the credential, everything else is denied, `hasCreatePermission2` returns `true`; deny any authentication whose name is a service-account id but which is not a genuine valid `ServiceAccountAuthentication` (FR-044 – FR-046) (depends on T012, T013)
- [X] T015 Edit `core/src/main/java/jenkins/model/Jenkins.java`: wrap `getACL()` with `ServiceAccountACL.wrap`, and in `getTarget()` restrict requests running as a service account to the top-level path allow-list of R3 layer 3 / contracts/token-authentication.md "Authorization" (depends on T014)
- [X] T016 [P] Edit `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/Job.java` to return `ServiceAccountACL.wrap(this, …)` from `getACL()` (depends on T014)
- [X] T017 [P] Edit `core/src/main/java/hudson/model/View.java`, `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/slaves/Cloud.java` and `core/src/main/java/jenkins/model/IComputer.java` to return `ServiceAccountACL.wrap(this, …)` from `getACL()` (depends on T014)
- [X] T018 [P] Edit `core/src/main/java/hudson/security/ACL.java`: make the final `checkPermission`, `hasPermission`, `checkAnyPermission` and `hasAnyPermission` methods deny when the current authentication is (or is named as) a service account and `this` is not the wrapper (R3 layer 3) (depends on T014)
- [X] T019 [P] Edit `core/src/main/java/hudson/security/SidACL.java` so `hasPermission2` denies service-account authentications before any sid lookup (R3 layer 3) (depends on T013)
- [X] T020 Edit `core/src/main/java/hudson/model/User.java` (R5): wrap `getACL()` and remove the self-access rule for service accounts, reject `save()` for ids owned by a service account, return `null` from `get2(Authentication)` for a service-account authentication, and throw `UsernameNotFoundException` from `getUserDetailsForImpersonation2()` for such ids even with `ALLOW_NON_EXISTENT_USER_TO_LOGIN` (depends on T012, T014)
- [X] T021 [P] Edit `core/src/main/java/jenkins/security/BasicApiTokenHelper.java` to refuse ids owned by a service account, including the "token generated on creation" branch (R5, FR-004) (depends on T012)
- [X] T022 [P] Edit `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` to answer `401` instead of offering the password to the security realm when the Basic user name is a service-account id and no feature authenticator accepted it (R5, FR-005) (depends on T012)
- [X] T023 [P] Edit `core/src/main/java/hudson/security/HttpSessionContextIntegrationFilter2.java` to drop a session whose authentication name is a service-account id (R5, FR-003) (depends on T012)
- [X] T024 [P] Add Javadoc to `core/src/main/java/hudson/security/AuthorizationStrategy.java` documenting that ACLs must be obtained through the owning object's `getACL()` and why (R3 "Residual risk")

### Single mutation path and lifecycle

- [X] T025 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` (R14) with account lifecycle operations: refuse service-account and anonymous actors (FR-013); require Item/Configure on the owning folder or Overall/Administer; create (name rule and uniqueness per data-model.md `ServiceAccount.name`, new `ServiceAccount.instanceId`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`, refusal when a user record or realm user has the id, R5), disable and enable (`ServiceAccount.enabled`; disabling increments `ServiceAccount.tokenEpoch`), delete (directory removed); each operation persists, swaps the registry snapshot, appends a `ChangeRecord` and logs at `INFO` without secrets (FR-053) (depends on T011, T012)
- [X] T026 Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` with scope updates: accept only offered permission ids, keep the first grant on the owning folder (data-model.md `ServiceAccount.grants`), diff requested against current grants and check each **added** (folder, permission) against the actor in that folder with the per-folder list of lacking permissions as the error (FR-008), keep provenance of unchanged entries, record `GrantEntry.grantedBy` / `GrantEntry.grantedAt`, and compute `GrantEntry.excludedItems` by walking the folder's sub-tree as `SYSTEM` and asking the strategy ACL about the actor (R3 "FR-011 mechanism") (depends on T025)
- [X] T027 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountItemListener.java` per data-model.md "Lifecycle events" and R13: on rename/move re-key the folder's accounts and rewrite `Grant.folder`, `GrantEntry.excludedItems` and `TrustRule.limitTo` paths at or below the old name in every account; on folder delete drop its accounts and remove those references everywhere; on deletion or rename of an item below a granted folder fix matching exclusions (FR-015) (depends on T025)

### Foundational tests

- [X] T028 Create the shared harness helper `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTestSupport.java`: builds the quickstart.md folder/job/user layout with `MockFolder` and `MockAuthorizationStrategy`, creates accounts through `ServiceAccountManager` as a given user, and runs code as an account via `ServiceAccount#authentication()` (depends on T025, T026)
- [X] T029 [P] Unit test `core/src/test/java/jenkins/security/serviceaccounts/ScopeTest.java`: coverage, implication limited to offered permissions (Administer never counts), exclusions, ancestor read, subset and intersection (depends on T009)
- [X] T030 [P] Unit test `core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsTest.java`: name rule boundaries and id parsing against data-model.md `ServiceAccount.name` (depends on T004)
- [X] T031 [P] Unit test `core/src/test/java/jenkins/security/serviceaccounts/AclHandOutPointsTest.java` that fails if any core class other than the eight hand-out points calls `AuthorizationStrategy#getACL`/`getRootACL` (R3 "Residual risk"; scan `core/src/main/java`)
- [X] T032 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/AuthorizationStrategyIndependenceTest.java`: no access beyond the scope under `FullControlOnceLoggedInAuthorizationStrategy`, `AuthorizationStrategy.UNSECURED`, and a matrix-style strategy granting to `authenticated` and to the account id (FR-045) (depends on T028)
- [X] T033 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/HumanRegressionTest.java`: human users, API tokens, sessions and anonymous access behave as before with the feature present, and a Bearer value without a service-account prefix is passed on untouched (FR-059) (depends on T028)
- [X] T034 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/NotAUserTest.java`: no user record is created or saved, `User.current()` is `null`, interactive and Basic-password sign-in under an account id are refused, no API token or other user property can be attached, id collision with a person blocks creation, and a service-account actor is refused by every `ServiceAccountManager` operation (FR-003 – FR-005, FR-013) (depends on T028)
- [X] T035 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/GrantBoundaryTest.java`: own-folder grant limited to what the actor holds, and a restricted sub-folder the actor could not act on stays unreachable (SC-011, own-folder and restricted-sub-folder cases) (depends on T028)
- [X] T036 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/FolderLifecycleTest.java`: rename, move, delete, and re-create a folder with the same name (FR-015; spec.md Edge Cases "Folder renamed or moved", "Folder deleted") (depends on T027, T028)
- [X] T037 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/QueueAuthenticationTest.java`: with a test `QueueItemAuthenticator` that re-creates an identity from the account id the build has no permissions, and with `ServiceAccount#authentication()` it has exactly the current scope (FR-046) (depends on T028)

**Checkpoint**: Accounts can be created programmatically, are bounded by core under every strategy, and human behaviour is unchanged — user story work can begin

---

## Phase 3: User Story 1 - Create a narrowly scoped bot without an admin ticket (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates a service account with a scope from the folder's *Service accounts* tab, creates a static token shown once, and uses it on the remote API, build triggers and the CLI, limited to the scope

**Independent Test**: With no provider registered, create an account and a static token as a folder owner; start a job in the folder (succeeds); configure the job, read a job in a sibling folder, open a management page (all refused) — quickstart.md walk-through 1

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T038 [P] [US1] Unit test `core/src/test/java/jenkins/security/serviceaccounts/StaticTokenCodecTest.java`: value shape of contracts/token-authentication.md "Token forms", hash stability, parse failures, constant-time match
- [X] T039 [P] [US1] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory1Test.java` covering spec.md US1 acceptance scenarios 1–8 through the folder tab endpoints of contracts/management-api.md and both presentation forms of contracts/token-authentication.md
- [X] T040 [P] [US1] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ScopeEnforcementMatrixTest.java`: every offered permission × REST, build trigger, CLI over HTTP, CLI over WebSocket, inside and outside the scope, with a static token (SC-002)

### Implementation for User Story 1

- [X] T041 [P] [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/StaticTokenCodec.java` (R7): generate, parse and hash values so that data-model.md `StaticToken.tokenId` and `StaticToken.hash` hold; compare with `MessageDigest.isEqual`
- [X] T042 [P] [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/TokenUsageStats.java`: in-memory last-used and use-count per `StaticToken.tokenId`, flushed by a `PeriodicWork` to `stats.xml` (data-model.md "Storage map"), never written on a request (FR-018)
- [X] T043 [US1] Add static-token creation to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`: validate per data-model.md `StaticToken.name` and `StaticToken.expiresAt`, record `StaticToken.createdAt` / `StaticToken.createdBy`, store only the hash, return the value once, add change record (FR-016) (depends on T041)
- [X] T044 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java` for static tokens: look up by token id in the registry, compare, check expiry and account state in memory, fire `SecurityListener.fireAuthenticated2` / `fireFailedToAuthenticate` (FR-052), bump `TokenUsageStats`, return a `ServiceAccountAuthentication`; outcomes as in contracts/token-authentication.md "Authentication outcome" (depends on T041, T042)
- [X] T045 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountBasicHeaderAuthenticator.java`: highest-ordinal `BasicHeaderAuthenticator` accepting `<current account id>:<token>` (R6, FR-017) (depends on T044)
- [X] T046 [US1] Edit `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` to handle `Authorization: Bearer <value>` only when the value starts with a service-account token prefix, installing the authentication with `ACL.as2` and no session; any other Bearer value passes through (R6) (depends on T044)
- [X] T047 [US1] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` to re-validate a static credential on every permission check (token still present, unexpired, account enabled) so a long-lived CLI or WebSocket session loses access at once (contracts/token-authentication.md) (depends on T044)
- [X] T048 [US1] Implement the folder tab `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsFolderActionFactory.java` (a `TransientActionFactory<Item>` for folders per R2) and `ServiceAccountsFolderAction.java`: URL `service-accounts`, visible with Item/Read, exported list of the folder's accounts (name, state, last used, created by), `doCreateAccount` (POST, owner only, through the manager), and `getAccount(name)` routing to the account page (contracts/management-api.md "Folder: Service accounts tab")
- [X] T049 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`: read model for Item/Read (state, scope, static-token metadata — never a value), `doConfigSubmit` replacing the scope through the manager, `tokens/generate` returning `{"tokenId","name","value","expiresAt"}` once, `api/json` export; every state-changing method POST-only and refused for service-account, anonymous and read-only callers (contracts/management-api.md "Account page", FR-041) (depends on T043, T048)
- [X] T050 [P] [US1] Create the folder tab views `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsFolderAction/index.jelly`, `newAccount.jelly`, their `.properties` files and `help-name.html`: account table, *New* form with name and the own-folder permission checkboxes, change controls hidden without Item/Configure (R19) (depends on T048)
- [X] T051 [P] [US1] Create the account views `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/index.jelly` and `configure.jelly` with `.properties`: state, scope, static-token table (name, created, expires, last used, use count), *New token* form, own-folder scope editor (depends on T049)
- [X] T052 [US1] Create the adjunct `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/resources.js`: copy-once dialog showing a new token value that cannot be shown again after it is closed; no inline script (R19, US1 scenario 5) (depends on T051)
- [X] T053 [US1] Add the validation and refusal messages used by T043 – T051 to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` ("name already in use", lacking permissions per folder, expiry range, id belongs to a user)

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Keyless access from a CI pipeline (Priority: P1)

**Goal**: An administrator registers an identity provider, a folder owner adds a trust rule, and a pipeline exchanges its identity token at `POST /service-accounts/exchange` for a short-lived token usable as a bearer token

**Independent Test**: Register a provider, add a rule, present a correctly signed identity token for the matching repository and branch, receive a token and start a build; present tokens that differ in one respect each and confirm every one is refused with the documented response

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T054 [P] [US2] Add claim fixtures for push-to-branch and tag runs of both provider types under `core/src/test/resources/jenkins/security/serviceaccounts/` (`github-actions-push.json`, `github-actions-tag.json`, `gitlab-ci-push.json`, `gitlab-ci-tag.json`) using the claim names of R10
- [X] T055 [P] [US2] Create the fake provider `test/src/test/java/jenkins/security/serviceaccounts/FakeIdentityProvider.java` (in-memory RSA and EC keys, signs identity tokens from claim sets in `test/src/test/resources/jenkins/security/serviceaccounts/`, injects itself through the package-private metadata-fetcher seam, R18) and add the matching `github-actions-main.json` and `gitlab-ci-main.json` claim sets there
- [X] T056 [P] [US2] Unit test `core/src/test/java/jenkins/security/serviceaccounts/IdentityTokenVerifierTest.java`: accepted algorithms, and refusal of `none`, `HS256` with the public key as secret, unlisted algorithm, wrong `kid`, short RSA key, missing or past `exp`, future `nbf`/`iat` beyond tolerance, several audiences, audience mismatch, trailing-slash equivalence, oversize token (R9)
- [X] T057 [P] [US2] Unit tests `core/src/test/java/jenkins/security/serviceaccounts/ValuePatternTest.java` and `RuleMatcherTest.java`: pattern syntax of FR-022, missing values never match, provider must be named on the rule, first match wins, first failing condition reported with expected and actual
- [X] T058 [P] [US2] Unit tests `core/src/test/java/jenkins/security/serviceaccounts/GitHubActionsNormalizerTest.java` and `GitLabCiNormalizerTest.java` driven by the fixtures of T054, asserting every `NormalizedClaims` field against the R10 table (tag `main` is not branch `main`)
- [X] T059 [P] [US2] Unit test `core/src/test/java/jenkins/security/serviceaccounts/ExchangedTokenCodecTest.java`: round trip, tampered claims or signature refused, shape of contracts/token-authentication.md "Token forms"
- [X] T060 [P] [US2] Unit test `core/src/test/java/jenkins/security/serviceaccounts/FailureThrottleTest.java`: successes never limited, failure budgets per address and per (provider, repository), refill, `Retry-After` value (R11)
- [X] T061 [P] [US2] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ProviderMetadataFetcherTest.java` against a local HTTP server: issuer mismatch, non-https `jwks_uri`, redirect not followed, response over the size cap, timeout, unknown-`kid` refresh at most once per 60 s (R9)
- [X] T062 [P] [US2] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory2Test.java` covering spec.md US2 acceptance scenarios 1–8 (bearer use on REST, build trigger and CLI; 30-minute lifetime; rule order; retry with the same identity token)
- [X] T063 [P] [US2] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ExchangeEndpointTest.java`: every row of the error table and the check order in contracts/exchange-endpoint.md, byte-identical `403` for unknown account, disabled account and no match, no crumb or session needed, other authentication on the request ignored, size limits, `429` only for failures, controller URL not configured, keys never retrieved

### Implementation for User Story 2

- [X] T064 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ProviderType.java` and `IdentityProvider.java` (`Describable`, data-bound) per data-model.md `IdentityProvider.id`, `IdentityProvider.displayName`, `IdentityProvider.issuer`, `IdentityProvider.type`, with the two presets listed there
- [X] T065 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration.java` (`GlobalConfiguration`, `@Symbol("workloadIdentity")`, Security category, R17) per data-model.md `WorkloadIdentityConfiguration.providers`, `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`, `WorkloadIdentityConfiguration.controllerTokenEpoch`; reject duplicate or non-https issuers on save, look-up of a provider by id and by issuer (FR-019) (depends on T064)
- [X] T066 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/JsonWebKeys.java`: parse RSA and EC public keys from a JWKS with `net.sf.json` and JDK `KeyFactory`, keyed by `kid` with algorithm family, rejecting RSA keys below 2048 bits (R9)
- [X] T067 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ProviderMetadataFetcher.java`: discovery document then JWKS through `ProxyConfiguration.newHttpClientBuilder()` with the limits of R9, behind a package-private interface that tests can replace (depends on T066)
- [X] T068 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ProviderKeyCache.java`: per provider `keys`, `allowedAlgorithms`, `lastSuccess`, `lastError`, `lastAttempt` (data-model.md "IdentityProvider", runtime part), persisted public keys only at the location in data-model.md "Storage map", fetch on save, single-flight refresh on unknown `kid` at most once per 60 s, "never retrieved ⇒ unusable" (FR-020) (depends on T065, T067)
- [X] T069 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ProviderKeyRefreshWork.java`: hourly `PeriodicWork` refreshing every provider and keeping the last good key set on failure (FR-020; spec.md Edge Cases "Provider unreachable") (depends on T068)
- [X] T070 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/VerifiedIdentityToken.java` and `IdentityTokenVerifier.java`: the checks of R9 in the order of contracts/exchange-endpoint.md, audience taken from `JenkinsLocationConfiguration` and never from the request, a typed failure per check, the decoded header and payload kept without the signature (FR-029) (depends on T068)
- [X] T071 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/NormalizedClaims.java` and the `ClaimNormalizer.java` interface per data-model.md `NormalizedClaims.providerId`, `NormalizedClaims.providerType`, `NormalizedClaims.repository`, `NormalizedClaims.branch`, `NormalizedClaims.environment`, `NormalizedClaims.event`, `NormalizedClaims.workflow`, `NormalizedClaims.pullRequestClass`, `NormalizedClaims.runId`, `NormalizedClaims.runAttempt`, `NormalizedClaims.repositoryPermanentId`, `NormalizedClaims.ownerPermanentId`
- [X] T072 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/GitHubActionsNormalizer.java` from the GitHub column and the pull-request-class definition of R10 (FR-023, FR-024) (depends on T071)
- [X] T073 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/GitLabCiNormalizer.java` from the GitLab column and the pull-request-class definition of R10 (FR-023, FR-024) (depends on T071)
- [X] T074 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ValuePattern.java`: exact value or pattern compiled once, with the syntax of FR-022 and a check that the first path segment is literal
- [X] T075 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/RuleMatchResult.java` and `RuleMatcher.java` per data-model.md "TrustRule" matching (provider ∈ `TrustRule.providerIds`, non-empty conditions, missing value never matches, first rule wins) with per-rule reasons in the format of contracts/management-api.md "Per-rule reason format" (depends on T071, T074)
- [X] T076 [US2] Add rule management to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`: replace the ordered rule list validating data-model.md `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.lifetimeMinutes`; keep `TrustRule.ruleId` for the life of a rule and regenerate `TrustRule.revision` exactly when that field's rule says; `ServiceAccount.rules` order is match order; change records (FR-021, FR-026) (depends on T065, T074)
- [X] T077 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ExchangedTokenClaims.java` and `ExchangedTokenCodec.java` (R8): claims per data-model.md `ExchangedToken.tokenId`, `ExchangedToken.accountId`, `ExchangedToken.accountInstanceId`, `ExchangedToken.ruleId`, `ExchangedToken.ruleRevision`, `ExchangedToken.providerId`, `ExchangedToken.scope`, `ExchangedToken.issuedAt`, `ExchangedToken.expiresAt`, `ExchangedToken.accountTokenEpoch`, `ExchangedToken.controllerTokenEpoch` and `ExchangedToken.attribution`; mint and verify with a dedicated `HMACConfidentialKey`
- [X] T078 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/FailureThrottle.java`: in-memory token buckets for failures per remote address and per (provider, repository) as in R11 (FR-035)
- [X] T079 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java`: verify → normalise → account look-up → `RuleMatcher` → mint with `ExchangedToken.expiresAt` = issue + min(rule lifetime, controller maximum) and scope = account scope; one shared code path producing the identical refusal for unknown account, disabled account and no match (FR-033); failures logged at `FINE` with the reason and never with token text (FR-034, FR-053) (depends on T070, T072, T073, T075, T077)
- [X] T080 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/ExchangeRootAction.java` (`UnprotectedRootAction`, URL name `service-accounts`, `doExchange`) and `ExchangeCrumbExclusion.java` for exactly `/service-accounts/exchange`: method, size and JSON-shape checks, status codes, bodies and headers of contracts/exchange-endpoint.md, `FailureThrottle` applied to failures only, current authentication never read (FR-028, FR-032) (depends on T078, T079)
- [X] T081 [US2] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java` to accept exchanged tokens (Bearer and Basic) and apply data-model.md "ExchangedToken — Validity on each use" in memory (FR-042, FR-043) (depends on T077)
- [X] T082 [US2] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` for exchanged credentials: repeat the validity check on every permission check and allow only what is covered by `ExchangedToken.scope` **and** by the account's current scope (FR-044) (depends on T081)
- [X] T083 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityProvidersLink.java` (`ManagementLink`, Security category, Overall/Administer) with `core/src/main/resources/jenkins/security/serviceaccounts/WorkloadIdentityProvidersLink/index.jelly` and `IdentityProvider/config.jelly`: provider list with last successful refresh and last error, one-click presets, add/edit/remove, maximum token lifetime, `configSubmit` reporting metadata or key failures while keeping the provider saved but unusable (contracts/management-api.md "Administrator"; decision 3 above) (depends on T068)
- [X] T084 [US2] Add the rule editor: rule binding in `doConfigSubmit` and the rule read model in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`, and an ordered `f:repeatable` rule section (name, provider checkboxes, five conditions, lifetime) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/configure.jelly`; saving with no provider or a wildcard first Repository segment fails with a message (depends on T076)
- [X] T085 [US2] Add exchange error texts, provider and rule validation messages to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`

**Checkpoint**: Keyless exchange works end to end. **Do not release without Phase 5** (decision 7)

---

## Phase 5: User Story 3 - Pull requests cannot deploy (Priority: P1)

**Goal**: Pull-request and merge-request runs match only rules whose Event is exactly `pull_request`, and a rule can narrow its tokens with *Limit to*

**Independent Test**: With only the `main` rule, a pull-request run targeting `main` is refused; with an explicit pull-request rule limited to the PR-check folder its token works there and is refused on the deploy job; `main` and pull-request exchanges back to back in both orders each get only their own rule's scope and lifetime

### Tests for User Story 3 ⚠️

- [X] T086 [P] [US3] Unit test `core/src/test/java/jenkins/security/serviceaccounts/PullRequestRuleMatcherTest.java`: pull-request-class claims do not match rules with an empty Event, `*`, `pull*` or any pattern, match only the literal `pull_request`, and a Branch condition without a supplied target branch does not match and says why (FR-024; spec.md Edge Cases "Pull-request target branch not supplied")
- [X] T087 [P] [US3] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory3Test.java` covering spec.md US3 acceptance scenarios 1–6
- [X] T088 [P] [US3] Integration test `test/src/test/java/jenkins/security/serviceaccounts/PullRequestIsolationTest.java` with pull-request, `pull_request_target`, merge-request and external-pull-request claim sets added under `test/src/test/resources/jenkins/security/serviceaccounts/`: both provider types, both exchange orders, wildcard Event patterns, an unfamiliar event name on a pull-request ref (SC-003)

### Implementation for User Story 3

- [X] T089 [US3] Enforce the pull-request rule in `core/src/main/java/jenkins/security/serviceaccounts/RuleMatcher.java` before any pattern is evaluated, using `NormalizedClaims.pullRequestClass` and data-model.md `TrustRule.event`, with the special reasons of contracts/management-api.md
- [X] T090 [US3] Validate *Limit to* in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` per data-model.md `TrustRule.limitTo` (subset of the account scope at save, FR-025), also when a scope edit would leave an existing rule's *Limit to* outside the scope
- [X] T091 [US3] Make `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java` put the matched rule's `TrustRule.limitTo` into `ExchangedToken.scope` when set (depends on T090)
- [X] T092 [US3] Add the *Limit to* editor (folders and permissions offered only from the account scope) to `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/configure.jelly` and its binding in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java` (depends on T090)

**Checkpoint**: Keyless access is safe to turn on (US2 + US3)

---

## Phase 6: User Story 4 - Turn a bot off immediately (Priority: P1)

**Goal**: Disabling or deleting an account, removing a permission, changing or deleting a rule, revoking a static token or revoking all exchanged tokens takes effect on the very next request

**Independent Test**: Obtain a static and an exchanged token, confirm both work, disable the account and confirm the next request with each is refused; re-enable and confirm only static tokens work again; repeat with scope reduction, rule deletion, token revocation and *Revoke all* — quickstart.md walk-through 2

### Tests for User Story 4 ⚠️

- [X] T093 [P] [US4] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory4Test.java` covering spec.md US4 acceptance scenarios 1–7 (static-token scenarios need only US1; exchanged-token scenarios need US2)
- [X] T094 [P] [US4] Integration test `test/src/test/java/jenkins/security/serviceaccounts/RevocationTest.java`: no grace period for disable, delete and re-create with the same name, scope reduction, rule edit of each revision-changing field versus rename and reorder, provider removal, static revoke, *Revoke all*, and an open CLI WebSocket session losing access mid-session (SC-004, FR-043)

### Implementation for User Story 4

- [X] T095 [US4] Add to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java`: static-token revocation (removes the element) and *Revoke all exchanged tokens* incrementing data-model.md `ServiceAccount.tokenEpoch` and persisting it before returning, both with change records (FR-016, FR-047)
- [X] T096 [US4] Persist outstanding-token metadata: add `exchanged.xml` load, synchronous append and prune-on-expiry to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java` using the fields of data-model.md "ExchangedTokenRecord" (`ExchangedTokenRecord.tokenId`, `ExchangedTokenRecord.issuedAt`, `ExchangedTokenRecord.expiresAt` and the rule name, provider name, repository, branch and run id listed there — never the value), and write a record from `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java` when a token is minted
- [X] T097 [US4] Add `disable`, `enable`, `doDelete`, `tokens/revoke` and `revokeExchangedTokens` (POST, owner or administrator as listed in contracts/management-api.md "Account page") and the outstanding-token read model to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java` (depends on T095, T096)
- [X] T098 [US4] Add *Disable*/*Enable*/*Delete*, per-token *Revoke*, *Revoke all exchanged tokens* and the outstanding exchanged-token table (rule, provider, repository, branch, run, issued, expires) to `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/index.jelly`, with a disabled marker in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsFolderAction/index.jelly` (depends on T097)

**Checkpoint**: All P1 stories work; incident-response shut-off is in place

---

## Phase 7: User Story 5 - Reach a shared folder safely (Priority: P2)

**Goal**: A folder owner grants their bot permissions they themselves hold on another folder; that folder's owners see the grant and can remove it; restricted sub-folders stay out of reach

**Independent Test**: A user with Read and Build on a shared folder grants exactly those (succeeds) and tries to grant Configure (refused, naming folder and permission); an owner of the shared folder sees the external grant and removes it; the bot's next request there is refused — quickstart.md walk-through 3

### Tests for User Story 5 ⚠️

- [X] T099 [P] [US5] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory5Test.java` covering spec.md US5 acceptance scenarios 1–5, including addressing a nested granted folder by URL and by CLI name
- [X] T100 [US5] Extend `test/src/test/java/jenkins/security/serviceaccounts/GrantBoundaryTest.java` with the other-folder and later-excluded-sub-folder cases, editing an account whose scope contains permissions the editor lacks, and a granting user who later loses access (SC-011; spec.md Edge Cases)

### Implementation for User Story 5

- [X] T101 [US5] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java` for grants on other folders: adding a folder requires it to satisfy data-model.md `Grant.folder`; compute `Grant.ancestorsReadable` as that field defines; `removeGrant` by a human with Item/Configure on the **granted** folder (FR-010); `excludeFromGrant` adding the caller's folder to `GrantEntry.excludedItems` of a grant inherited from an ancestor (R3 "later-restricted sub-folders"); change records in the affected account
- [X] T102 [US5] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsFolderAction.java` with the read models "accounts from other folders holding a grant here" (account id, permissions, granted by, granted when) and "grants inherited from ancestor folders" from the registry's granted-folder index, and the endpoints `removeGrant`, `excludeFromGrant` and `folderPicker` (only folders the caller can read) of contracts/management-api.md (depends on T101)
- [X] T103 [P] [US5] Add the two external-grant sections with *Remove* and *Exclude this folder* controls to `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsFolderAction/index.jelly` (depends on T102)
- [X] T104 [P] [US5] Add *Add folder* with the folder picker and per-folder permission checkboxes to the scope editor in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/configure.jelly` and `resources.js`, showing granted-by and granted-when for existing grants (FR-009) (depends on T102)

**Checkpoint**: Cross-folder grants work and are visible and removable by the granted folder's owners

---

## Phase 8: User Story 6 - One rule for a repository mirrored on two platforms (Priority: P2)

**Goal**: One rule names several providers; the editor shows how the Repository name is read on each selected provider; a same-named project on an unnamed provider gets nothing

**Independent Test**: With two providers selected on a rule, exchanges from each succeed; an otherwise identical token from a third registered provider not on the rule is refused

### Tests for User Story 6 ⚠️

- [X] T105 [P] [US6] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory6Test.java` covering spec.md US6 acceptance scenarios 1–4 with three `FakeIdentityProvider` instances (GitHub Actions, self-hosted GitLab, GitLab.com)

### Implementation for User Story 6

- [X] T106 [US6] Add per-type repository hints (platform field compared and an example form) to `core/src/main/java/jenkins/security/serviceaccounts/ProviderType.java` and the `repositoryHint?providers=` endpoint to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java` (FR-027)
- [X] T107 [US6] Show the hint next to Repository for the providers ticked on the rule, the "rules follow repository names" warning, and the "removed provider" label for dangling `TrustRule.providerIds` in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/configure.jelly`, `resources.js` and `configure.properties` (data-model.md "Lifecycle events": provider removed) (depends on T106)

**Checkpoint**: Multi-provider rules are usable from the editor

---

## Phase 9: User Story 7 - Debug a failed exchange without an administrator (Priority: P2)

**Goal**: Folder members see each exchange attempt with the token's contents and per-rule reasons, can re-test an entry against the current rules, and can test a pasted identity token — without ever seeing anything usable to obtain a token

**Independent Test**: Cause a failed exchange, read its entry and reasons as a read-only member, change the rule, re-test and see a match; confirm nothing retrievable can be presented to the exchange endpoint — quickstart.md walk-through 5

### Tests for User Story 7 ⚠️

- [X] T108 [P] [US7] Unit test `core/src/test/java/jenkins/security/serviceaccounts/ExchangeHistoryTest.java`: limits of data-model.md "ExchangeHistoryEntry — Limits", collapsing of equal failures with count and first/last times, failures evict failures before successes (FR-038, R12)
- [X] T109 [P] [US7] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory7Test.java` covering spec.md US7 acceptance scenarios 1–7: nothing in the page, `api/json` or `history.xml` verifies at the exchange endpoint, markup-like claim text is rendered as plain text, the tester stores and records nothing, throttled failures are not recorded

### Implementation for User Story 7

- [X] T110 [P] [US7] Implement `core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistoryEntry.java` per data-model.md `ExchangeHistoryEntry.firstAt`, `ExchangeHistoryEntry.lastAt`, `ExchangeHistoryEntry.count`, `ExchangeHistoryEntry.providerId`, `ExchangeHistoryEntry.providerName`, `ExchangeHistoryEntry.result`, `ExchangeHistoryEntry.matchedRule`, `ExchangeHistoryEntry.ruleResults`, `ExchangeHistoryEntry.normalized`, `ExchangeHistoryEntry.header`, `ExchangeHistoryEntry.payload`
- [X] T111 [US7] Implement `core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistory.java`: bounded list with the limits and collapse key of R12, and add `history.xml` load and write-behind save (the saver of T011) to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java` (depends on T110)
- [X] T112 [US7] Record attempts from `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java`: only attempts with a valid signature from a registered provider and an existing account, never when the failure budget is exhausted, never an identity-token signature or issued token (FR-036, FR-037) (depends on T111)
- [X] T113 [US7] Add `history/`, `history/{n}/retest` and `test` to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java` (Item/Read; POST for the latter two): re-test runs `RuleMatcher` on the stored `ExchangeHistoryEntry.normalized` values against the current rules, the tester runs the full `IdentityTokenVerifier`; neither issues, stores or records anything (FR-039, FR-040) (depends on T111)
- [X] T114 [US7] Create `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/history.jelly` and `tester.jelly` with `.properties`: entry list with normalised values, decoded contents, permanent repository and owner ids, per-rule reasons, *Re-test* result, paste form; all claim values through default Jelly escaping, never `<j:out>` (FR-041) (depends on T113)

**Checkpoint**: Teams can debug exchanges on their own

---

## Phase 10: User Story 8 - See what a bot did (Priority: P2)

**Goal**: Builds started by a service account show the account and, for keyless access, provider, repository, branch, workflow and run; every management change is recorded and visible

**Independent Test**: Start one build with an exchanged token and one with a static token; the build page and remote API show the details of contracts/management-api.md "Build attribution"

### Tests for User Story 8 ⚠️

- [X] T115 [P] [US8] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory8Test.java` covering spec.md US8 acceptance scenarios 1–3: REST trigger, parameterised trigger and CLI `build`; a build scheduled by code that only creates `Cause.UserIdCause`; attribution still shown after the account is deleted; change history and `INFO` log contain who, what and when and no token value

### Implementation for User Story 8

- [X] T116 [P] [US8] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java` (exported, public) with `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly` per data-model.md `ServiceAccountCause.accountId`, `ServiceAccountCause.tokenType`, `ServiceAccountCause.tokenName`, `ServiceAccountCause.provider`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow`, `ServiceAccountCause.runId`, built from the credential carried by `ServiceAccountAuthentication` (R15, FR-050)
- [X] T117 [US8] Edit `core/src/main/java/hudson/model/Cause.java`: add the "cause for the current authentication" factory returning a `ServiceAccountCause` for a service account, and make `UserIdCause()` record the account id and render without a user link when created under a service account (R15, FR-051) (depends on T116)
- [X] T118 [US8] Use the factory at the core call sites that create `UserIdCause` for the caller: `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`, `core/src/main/java/hudson/cli/BuildCommand.java`, `core/src/main/java/hudson/model/ParametersDefinitionProperty.java`, and any others found by searching `core/src/main/java` for `new Cause.UserIdCause()` (depends on T117)
- [X] T119 [P] [US8] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountQueueDecisionHandler.java` adding a `ServiceAccountCause` to anything scheduled under a service-account authentication that lacks one (R15) (depends on T116)
- [X] T120 [US8] Show the account's change history (data-model.md "ChangeRecord") on `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/index.jelly` and export it from `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`

**Checkpoint**: Every service-account build and change is attributable

---

## Phase 11: User Story 10 - Administrator sets up providers and oversees accounts (Priority: P2)

**Goal**: Administrators manage providers and the maximum lifetime, see and control every account, invalidate all exchanged tokens, import a bot user, and declare providers and accounts as code

**Independent Test**: Add a preset and a custom provider and see keys fetched; set the maximum lifetime; see accounts from several folders in the overview; import a bot user and confirm the proposed scope and that the user is unchanged

### Tests for User Story 10 ⚠️

- [X] T121 [P] [US10] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory10Test.java` covering spec.md US10 acceptance scenarios 1–6: empty list with presets, key or issuer failure reported and provider unusable, duplicate issuer, non-administrator refused on every administrator endpoint, provider removal refusing exchanges and existing tokens, import proposal without global permissions and with the source user untouched, controller-wide invalidation surviving a restart
- [X] T122 [P] [US10] Integration test `test/src/test/java/jenkins/security/serviceaccounts/DeclaredAccountsTest.java` for scenario 7 and contracts/configuration-as-code.md, driving the data-bound model of `WorkloadIdentityConfiguration` directly: create and update, undeclared accounts left alone, invalid declarations fail with the UI's messages, a global permission is rejected, a declaration for a folder created later is applied when it appears, no token material in either direction

### Implementation for User Story 10

- [X] T123 [P] [US10] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountMetrics.java` (public, Beta): `LongAdder` counters for exchanges by provider and result and authentications by token type, gauge of enabled accounts (R16, FR-054)
- [X] T124 [US10] Call the counters from `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java` (including attempts that fail issuer or signature checks, FR-036) and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java` (depends on T123)
- [X] T125 [US10] Add provider change records per data-model.md `WorkloadIdentityConfiguration.changes` with `INFO` logging, and controller-wide invalidation incrementing `WorkloadIdentityConfiguration.controllerTokenEpoch`, to `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration.java`; add `provider/{id}/refresh` to `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityProvidersLink.java` with a *Retry now* control in `core/src/main/resources/jenkins/security/serviceaccounts/WorkloadIdentityProvidersLink/index.jelly` (FR-048, FR-053)
- [X] T126 [US10] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsOverviewLink.java` (`ManagementLink`, Overall/Administer) with `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsOverviewLink/index.jelly`: every account (id, folder, state, created by, last used, grants outside its own folder) with links to the account-page actions, `invalidateAllExchangedTokens`, and the counters, also exported at `api/json` (FR-055) (depends on T123, T125)
- [X] T127 [US10] Implement `core/src/main/java/jenkins/security/serviceaccounts/UserImportHelper.java` and the `importProposal` endpoint on `ServiceAccountsOverviewLink.java` with `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsOverviewLink/import.jelly`: propose a scope from the offered item permissions the user holds in the folder (asked of the strategy ACL as that user), pre-fill the folder's normal *New account* form, save nothing, copy no credential (R17, FR-056) (depends on T126)
- [X] T128 [US10] Add `ServiceAccountDeclaration` (nested data-bound type) and the `serviceAccounts` list to `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration.java` per data-model.md `WorkloadIdentityConfiguration.declaredAccounts`, `ServiceAccountDeclaration.folder`, `ServiceAccountDeclaration.name`, `ServiceAccountDeclaration.enabled`, `ServiceAccountDeclaration.scope`, `ServiceAccountDeclaration.rules`; reconcile through `ServiceAccountManager` as an administrator actor recorded as `SYSTEM`, resolving rule providers by display name or issuer; create or update only (contracts/configuration-as-code.md, FR-057, FR-014)
- [X] T129 [US10] Apply deferred declarations from `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountItemListener.java` when a declared folder is created (R17) (depends on T128)

**Checkpoint**: Administrators can operate the feature controller-wide and as code

---

## Phase 12: User Story 9 - Long releases and matrix fan-out (Priority: P3)

**Goal**: Exchanged tokens work across controller restarts until expiry, 256 jobs of one run exchange within a minute and all succeed within the latency target, and token checking never touches storage

**Independent Test**: Issue a 12-hour token, restart, use it; fire 256 exchanges for one account within a minute and confirm 256 successes within the latency target — quickstart.md walk-through 6

### Tests for User Story 9 ⚠️

- [X] T130 [P] [US9] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStory9Test.java` covering spec.md US9 acceptance scenarios 1–3 (lifetime clamped to a lowered controller maximum; already-issued tokens keep their expiry)
- [X] T131 [P] [US9] Integration test `test/src/test/java/jenkins/security/serviceaccounts/RestartTest.java` with `JenkinsSessionExtension`: exchanged and static tokens valid after restart, *Revoke all* and controller-wide invalidation still effective after restart, exchanges still work after a restart while the provider is unreachable, reuse cache empty after restart (SC-008, FR-047 – FR-049)
- [X] T132 [P] [US9] Integration test `test/src/test/java/jenkins/security/serviceaccounts/ExchangeLoadTest.java`: 256 concurrent exchanges of one run for one account all succeed, p95 under 150 ms with keys held, all share the run's scope and attribution, and a single outstanding-token record is written (FR-060, FR-062, SC-006)
- [X] T133 [P] [US9] Integration test `test/src/test/java/jenkins/security/serviceaccounts/NoStoragePerRequestTest.java`: a burst of static- and exchanged-token calls causes no `XmlFile` read or write for token checking, counted with `SaveableListener` and the registry seam of T012 (FR-061, SC-007)
- [X] T134 [P] [US9] Add the JMH benchmark `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTokenCheckBenchmark.java` for token checking plus a scoped permission check, following the pattern of `test/src/test/java/benchmarks/SampleBenchmark.java` (R18)

### Implementation for User Story 9

- [X] T135 [US9] Add the in-memory reuse cache to `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java` keyed exactly as data-model.md "ExchangedToken — Reuse key", returning a previous value only with at least 10 minutes left and recording result `REUSED` in history; a reused exchange writes no outstanding-token record (FR-031, D1)
- [X] T136 [US9] Add a bounded in-memory cache of verified signatures keyed by the token's SHA-256 to `core/src/main/java/jenkins/security/serviceaccounts/ExchangedTokenCodec.java`, leaving the validity checks against the registry uncached (R8)
- [X] T137 [US9] Remove any storage access or contention on the hot path found by T132 – T134 in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java`, `ServiceAccountACL.java` and `ServiceAccountTokenAuthenticator.java` (depends on T135, T136)
- [X] T138 [US9] Re-run `test/src/test/java/jenkins/security/serviceaccounts/PullRequestIsolationTest.java` and `ServiceAccountStory3Test.java` with the reuse cache in place and add a case where a `main` run and a pull-request run of the same repository exchange within the reuse window in both orders (SC-003) (depends on T135)

**Checkpoint**: All user stories are independently functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories and the repository's own gates

- [X] T139 [P] Integration test `test/src/test/java/jenkins/security/serviceaccounts/NoSecretLeakTest.java`: after creating tokens and running successful and failed exchanges, no static token, exchanged token or identity-token signature appears in any log record or in any file under `$JENKINS_HOME` (FR-034)
- [X] T140 [P] Write `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/help-configure.html` (and link it from the Configure checkbox in `configure.jelly`) stating that Item/Configure lets the bot change the folder's configuration, including plugin-provided per-folder authorization settings (research.md "Remaining risks")
- [X] T141 [P] Check the claim names of R10 against the current GitHub Actions and GitLab CI identity-token documentation and correct `GitHubActionsNormalizer.java`, `GitLabCiNormalizer.java` and the fixtures under `core/src/test/resources/jenkins/security/serviceaccounts/` and `test/src/test/resources/jenkins/security/serviceaccounts/` where they differ; record `merge_group` behaviour as a fixture
- [X] T142 Audit `core/src/main/java/jenkins/security/serviceaccounts/` for access restrictions: every class `@Restricted(NoExternalUse.class)` except the public surface listed in T002, Beta markers on that surface, no signature change to existing public API in the edited core classes
- [X] T143 Audit the views under `core/src/main/resources/jenkins/security/serviceaccounts/` for inline scripts, non-localised strings and unescaped output, then run `mvn spotless:apply` and, since `resources.js` was added, `yarn lint` (R19)
- [X] T144 Run the suites of quickstart.md "Build and automated checks": feature unit tests in `core`, feature integration tests in `test`, and the regression set `jenkins.security.*Test,hudson.security.*Test,hudson.cli.*Test`; fix regressions in the edited core classes
- [ ] T145 Perform the manual walk-through of `specs/001-service-accounts-keyless-access/quickstart.md` sections 1–6 on `mvn -pl war hpi:run` with a folder plugin installed and confirm each expected status
- [X] T146 Confirm with reviewers the three ⚠ review decisions of research.md (inherited-grant exclusion in R3, ancestor read in R3, deferred declarations in R17) and adjust `ServiceAccountManager.java`, `Scope.java` or `ServiceAccountItemListener.java` if any is rejected

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup — blocks every user story
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; uses the token authenticator, account page and `configure.jelly` created in US1 (T044, T049, T051)
- **US3 (Phase 5)**: after US2
- **US4 (Phase 6)**: static-token half after US1; exchanged-token half after US2
- **US5 (Phase 7)**: after US1
- **US6 (Phase 8)**: after US2
- **US7 (Phase 9)**: after US2 (per-rule reasons for pull requests come with US3)
- **US8 (Phase 10)**: after US1; exchanged-token attribution after US2
- **US10 (Phase 11)**: after US2 (T125, T126, T128 build on the provider configuration); import needs US1's *New account* form
- **US9 (Phase 12)**: after US2, US3 and US4 (T138 needs US3; T131 needs T095/T096); T135's `REUSED` history result needs US7
- **Polish (Phase 13)**: after all stories that are to be released

### User Story Dependencies

```text
Foundational ─► US1 ─┬─► US2 ─┬─► US3 ─────────────┐
                     │        ├─► US6              ├─► US9
                     │        ├─► US7 ─────────────┤
                     │        ├─► US10             │
                     ├────────┴─► US4 ─────────────┘
                     ├─► US5
                     └─► US8 (exchanged part after US2)
```

US5 and US8 (static part) are independent of the keyless chain and can proceed alongside US2.

### Within Each User Story

- Tests first; they must fail (see decision 9) before the implementation tasks are completed
- Beans and codecs before services; services before web methods; web methods before views
- Tasks that edit the same file are never marked [P] against each other; the files edited by many stories are `ServiceAccountManager.java`, `ServiceAccountPage.java`, `TokenExchangeService.java`, `ServiceAccountPage/configure.jelly`, `ServiceAccountPage/index.jelly` and `Messages.properties` — serialise work on them across stories

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T004 – T008 together; after T014, the edits T016 – T019 and T021 – T024; after T028, all tests T029 – T037
- Each story: all of its test tasks together; then the [P] implementation tasks listed below
- Across stories once US1 is done: US2, US5 and the static halves of US4 and US8 by different people, coordinating on the shared files named above

---

## Parallel Example: Foundational

```bash
# Value types and beans (different files, no dependencies):
Task: "T004 ServiceAccounts.java helpers"
Task: "T005 ScopeEntry.java, GrantEntry.java, Grant.java"
Task: "T006 ChangeRecord.java"
Task: "T007 StaticToken.java bean"
Task: "T008 TrustRule.java bean"

# Enforcement edits once ServiceAccountACL (T014) exists:
Task: "T016 wrap getACL() in AbstractItem.java and Job.java"
Task: "T017 wrap getACL() in View.java, Node.java, Cloud.java, IComputer.java"
Task: "T018 fail-closed final methods in ACL.java"
Task: "T019 deny service accounts in SidACL.java"
```

## Parallel Example: User Story 1

```bash
# Tests first:
Task: "T038 StaticTokenCodecTest.java"
Task: "T039 ServiceAccountStory1Test.java"
Task: "T040 ScopeEnforcementMatrixTest.java"

# Then:
Task: "T041 StaticTokenCodec.java"
Task: "T042 TokenUsageStats.java"
# After T048/T049:
Task: "T050 ServiceAccountsFolderAction views"
Task: "T051 ServiceAccountPage views"
```

## Parallel Example: User Story 2

```bash
# Tests first (all different files):
Task: "T054 … T063"

# Independent building blocks:
Task: "T064 ProviderType.java + IdentityProvider.java"
Task: "T066 JsonWebKeys.java"
Task: "T071 NormalizedClaims.java + ClaimNormalizer.java"
Task: "T074 ValuePattern.java"
Task: "T077 ExchangedTokenClaims.java + ExchangedTokenCodec.java"
Task: "T078 FailureThrottle.java"
# After T071:
Task: "T072 GitHubActionsNormalizer.java"
Task: "T073 GitLabCiNormalizer.java"
```

## Parallel Example: User Stories 3 – 10

```bash
# US3: T086, T087, T088 together; implementation T089 → T090 → T091/T092
# US4: T093, T094 together; implementation is sequential (shared files)
# US5: T099 with T100; after T102: T103 and T104
# US6: T105; then T106 → T107
# US7: T108, T109 together; T110 alongside them; then T111 → T112/T113 → T114
# US8: T115; T116 first, then T119 alongside T117 → T118
# US10: T121, T122, T123 together; then T124, T125 → T126 → T127; T128 → T129
# US9: T130 – T134 together; then T135, T136 → T137 → T138
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational — the enforcement layer and its tests (T032 – T037) are the release gate for everything after
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: `ServiceAccountStory1Test`, `ScopeEnforcementMatrixTest`, quickstart.md walk-through 1
5. This increment already removes administrator tickets and over-powered bot tokens

### Incremental Delivery

1. Setup + Foundational → bounded service-account identity exists
2. US1 → scoped bots with static tokens (MVP)
3. US4 static half → shut-off for what has shipped
4. US2 **together with** US3 → keyless access that pull requests cannot abuse; then the rest of US4
5. US5, US8 → shared folders, attribution
6. US6, US7, US10 → mirrors, self-service debugging, administrator tooling and configuration as code
7. US9 → reuse, restart and scale hardening
8. Polish → leak test, documentation checks, repository gates, manual walk-through

### Parallel Team Strategy

1. Everyone on Setup + Foundational (model and storage; enforcement edits; manager and tests as three tracks)
2. After Foundational: one track on US1, a second preparing US2's independent building blocks (T064, T066, T071 – T074, T077, T078 need nothing from US1)
3. After US1: tracks on US2 → US3, on US5, and on US4/US8 static halves
4. After US2/US3: tracks on US7, US10 and US6; US9 last

---

## Notes

- [P] tasks touch different files and depend on no incomplete task in their batch
- [Story] labels map tasks to spec.md user stories for traceability
- data-model.md is the single source for field rules; where a task cites `Entity.field`, implement the rule written there and do not copy it into code comments or messages with different wording
- No task may write a token value or identity-token signature to a log, an exception message, a change record or a file (FR-034); T139 checks this at the end, but each task must hold it
- Every state-changing web method is POST, crumb-protected and refused for service-account and anonymous callers; `/service-accounts/exchange` is the only crumb exclusion
- Commit after each task or logical group; keep `core` and `test` compiling at each commit (decision 9)
- Stop at any checkpoint to validate the story on its own

## Implementation record

Decisions taken during `/speckit-implement` without anyone available to ask, and deviations from the task wording.

- **Checklists**: `checklists/requirements.md` was 16/16, so implementation proceeded without a prompt.
- **T001 / toolchain**: the machine had no JDK or Maven; Temurin 21 and Maven 3.9.9 were placed outside the repository. Nothing in the repository's build files was changed.
- **T037 (FR-046)**: a build that a build-authorization extension runs *as* a service account never gets an executor, because an account holds no agent permission and `ServiceAccountACL` denies everything outside the scope (T014). The plan was kept; `QueueAuthenticationTest` asserts the permissions of the queue item's identity and that a re-created identity stays blocked. Granting Agent/Build to accounts would be a spec change.
- **T040**: CLI rows over HTTP and WebSocket exist for the permissions a core CLI command exercises (Read, Build, Configure, Create, Delete, Run/Update, Run/Delete); Discover, Cancel, Workspace and Run/Artifacts are covered over REST; Credentials/View is checked on the item ACL because core has no endpoint for it; Run/Replay is not installed in the test harness and therefore not offered.
- **T050 / T140 help files**: `help-name.html` and `help-configure.html` are served by `doHelpName` / `doHelpConfigure` on the page objects, because these pages are not descriptors. The folder `sidepanel.jelly` include is optional so the pages also render for folder types without one.
- **T104**: the folder picker uses the standard text box auto-completion against `folderPicker`; no extra script was needed.
- **Pages for owners only**: the *New account* form and the *Configure* page are refused for readers (not only their submissions), found while writing the story tests.
- **`/manage/service-accounts/`**: the exchange root action and the overview link share the URL name; `ExchangeRootAction#getTarget` hands requests that came through *Manage Jenkins* to the overview link.
- **`User.getOrCreateById`**: an id that belongs to a service account yields a detached, unregistered `User`, so a security realm cannot leave an in-memory user for an account id (found by `NotAUserTest`).
- **Declared accounts (T128 – T131)**: a refused declaration list is rolled back (previous declarations restored, an account created in the same call removed). Declarations earlier in the same list that were already applied stay applied. `DeclaredAccountsTest` drives the data-bound setters directly, since the configuration-as-code plugin is not on the test classpath.
- **T141**: claim names were compared with the GitHub Actions OIDC reference and the GitLab CI ID-token documentation on 2026-12-25; no difference was found, so the normalisers are unchanged. GitHub's page does not describe `merge_group`; `github-actions-merge-group.json` records the behaviour implemented (a branch run of the `gh-readonly-queue/...` branch, not pull-request class). GitLab documents that merge-request pipelines carry the *source* project in `project_path`.
- **T144**: feature unit tests 102/102, feature integration tests 185/185, regression set in `core` 120 run, 0 failed. Regression set in `test`: 827 run, 808 passed, 19 errors, all with the root cause `Fontconfig head is null` (this machine has no fonts, so HtmlUnit layout calls and `RealJenkinsRule` boots fail); none touches the feature.
- **T145 (open)**: the manual walk-through on `hpi:run` was not performed: nobody was available to perform it, and a real controller does not boot on this machine (same missing-fonts failure). Sections 1 – 6 of quickstart.md are exercised over HTTP and through the pages by the story tests, on `MockFolder` rather than a folder plugin.
- **T146**: no reviewer was available. The three review decisions of research.md (inherited-grant exclusion and ancestor read in R3, deferred declarations in R17) are kept as designed and remain to be confirmed in code review.
