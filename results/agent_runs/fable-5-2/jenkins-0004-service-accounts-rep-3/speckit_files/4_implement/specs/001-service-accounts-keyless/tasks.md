---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md gate G4 requires automated tests with negative tests for security behaviour, research R-21 asks for test-first on the security matrix, and plan.md / quickstart.md name the test classes. Within each story the test tasks come first and must fail before the implementation tasks start.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8, as numbered in spec.md)
- Every task names the exact file(s) it creates or changes

## Path Conventions

Multi-module Maven project (plan.md "Project Structure"). Abbreviations used below:

| Abbreviation | Path |
|---|---|
| `SA/` | `core/src/main/java/jenkins/security/serviceaccounts/` |
| `SA-RES/` | `core/src/main/resources/jenkins/security/serviceaccounts/` |
| `SA-UT/` | `core/src/test/java/jenkins/security/serviceaccounts/` (unit tests, no Jenkins instance) |
| `SA-IT/` | `test/src/test/java/jenkins/security/serviceaccounts/` (integration tests, `JenkinsRule`) |

Document references: `data-model.md`, `research.md` (R-nn), `contracts/<name>.md`, all in `specs/001-service-accounts-keyless/`. A field written as `Entity.field` is defined in `data-model.md`; that definition is canonical and is not restated here.

Conventions that apply to every task (plan.md gates G2, G3, G5, G6; `contracts/java-api.md`):

- New types are `@Restricted(NoExternalUse.class)` except those listed under "New public API" in `contracts/java-api.md`; new API carries `@since TODO`.
- No new third-party dependency in any `pom.xml`.
- Every change to an existing core class is a branch taken only when the acting `Authentication` is a `ServiceAccountAuthentication`; no existing signature changes.
- Jelly views start with `<?jelly escape-by-default='true'?>`; user-visible strings go through `Messages.properties` or the view's `.properties` file; state-changing endpoints are `@POST` with a permission check.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package, resource and frontend scaffolding that everything else is placed into

- [X] T001 Create the package tree with a `package-info.java` (Javadoc only) in `SA/`, `SA/token/`, `SA/auth/`, `SA/access/`, `SA/oidc/`, `SA/history/`, `SA/ui/`
- [X] T002 [P] Create `SA-RES/Messages.properties` (initially with the feature's display names: "Service accounts", "Workload identity providers") so the localizer generates `jenkins.security.serviceaccounts.Messages`
- [X] T003 [P] Add the frontend entry `pages/service-accounts` to `webpack.config.js`, create the empty module `src/main/js/pages/service-accounts/index.js`, create `src/main/scss/pages/_service-accounts.scss` and import it from `src/main/scss/pages/_index.scss`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The entity model, persistence, in-memory registry, the service-account identity type and the deny-by-default authorization gate. Every story stores into this model and is judged by this gate.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Unit tests for the foundation (write first, must fail)

- [X] T004 [P] Unit test `SA-UT/ScopeTest.java`: `covers` (item itself, descendant, sibling, ancestor, implied permission through `Permission#impliedBy`), `isSubsetOf`, and per-`(item, permission)` intersection, as defined under "Scope (value object)" in data-model.md
- [X] T005 [P] Unit test `SA-UT/oidc/GlobPatternTest.java`: `*` within one segment, `**` across segments, case sensitivity, regex metacharacters treated literally, full match, 256-character limit (R-15)
- [X] T006 [P] Unit test `SA-UT/token/TokenFormatTest.java`: the two token shapes in `contracts/token-authentication.md` "Token values", rejection of malformed values, constant-time comparison helper
- [X] T007 [P] Unit test `SA-UT/oidc/TrustRuleTest.java`: save-time validation of data-model.md `TrustRule.repository`, `TrustRule.providerUids`, `TrustRule.lifetimeMinutes`, and that data-model.md `TrustRule.fingerprint` changes with providers, any condition or *Limit to* but not with name or lifetime (R-08)

### Entities and value objects

- [X] T008 [P] Implement `SA/GrantablePermissions.java`: the fixed table "GrantablePermissions" of data-model.md (FR-005), UI name ↔ permission id, resolved with `Permission.fromId`, unresolved entries omitted; reject any other name
- [X] T009 [P] Implement `SA/Scope.java` as the immutable value object "Scope" of data-model.md with `covers`, `isSubsetOf` and a stable hash of its content (used later for the reuse key in R-16)
- [X] T010 [P] Implement `SA/Grant.java` with the fields data-model.md `Grant.folderFullName`, `Grant.permissions`, `Grant.grantorKind`, `Grant.grantorId`, `Grant.grantedAt`, enforcing the rules given for each in data-model.md
- [X] T011 [P] Implement `SA/token/TokenFormat.java`: prefixes, generation and parsing of static and exchanged token values (R-07), `jsa_` prefix detection, constant-time comparison
- [X] T012 [P] Implement `SA/token/StaticToken.java` with data-model.md `StaticToken.uid`, `StaticToken.name`, `StaticToken.hash`, `StaticToken.createdBy`, `StaticToken.createdAt`, `StaticToken.expiresAt`; the record never holds the token value
- [X] T013 [P] Implement `SA/oidc/ProviderType.java` and `SA/oidc/IdentityProvider.java` with data-model.md `IdentityProvider.uid`, `IdentityProvider.displayName`, `IdentityProvider.issuer`, `IdentityProvider.type`, including the issuer syntax and uniqueness-normalization rules of that definition (data-bound constructor/setters for later configuration-as-code use)
- [X] T014 [P] Implement `SA/oidc/GlobPattern.java` per R-15
- [X] T015 [P] Implement `SA/oidc/NormalizedClaims.java` as the value object "NormalizedClaims" of data-model.md (`NormalizedClaims.repository`, `.branch`, `.environment`, `.event`, `.workflow`, `.pullRequest`, `.runId`, `.runAttempt`), with equality over all fields
- [X] T016 Implement `SA/oidc/RuleCondition.java` and `SA/oidc/TrustRule.java` with data-model.md `TrustRule.uid`, `TrustRule.name`, `TrustRule.providerUids`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.limitTo`, `TrustRule.lifetimeMinutes` and the derived `TrustRule.fingerprint`; validation returns field-level errors (depends on T009, T014)
- [X] T017 [P] Implement `SA/token/ExchangedToken.java` as the record of data-model.md: `ExchangedToken.tokenId`, `.accountUid`, `.accountIdAtIssue`, `.ruleUid`, `.ruleName`, `.ruleFingerprint`, `.providerUid`, `.providerName`, `.claims`, `.issuedScope`, `.issuedAt`, `.expiresAt`; no secret material in the record (depends on T009, T015)
- [X] T018 [P] Implement `SA/history/ChangeHistoryEntry.java` and `SA/history/ChangeHistory.java`: fields and the `action` enum of data-model.md "ChangeHistoryEntry" (`ChangeHistoryEntry.at`, `.actor`, `.action`, `.detail`), ring size as stated there; `detail` never contains token values
- [X] T019 [P] Implement `SA/ServiceAccountMetrics.java` (`@Restricted(Beta.class)`): counters of R-19 / FR-054 with read-only accessors
- [X] T020 Implement `SA/ServiceAccount.java` as an immutable snapshot with data-model.md `ServiceAccount.uid`, `ServiceAccount.folderFullName`, `ServiceAccount.name`, `ServiceAccount.disabled`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`, `ServiceAccount.declared`, `ServiceAccount.grants`, `ServiceAccount.rules`, `ServiceAccount.staticTokens`, the derived id, and copy-with methods for each mutation (depends on T010, T012, T016)

### Persistence and registry

- [X] T021 Implement `SA/ServiceAccountStorage.java`: the "Storage layout" of data-model.md under `$JENKINS_HOME/service-accounts/` using `XmlFile`, one load/save/delete method per file kind, directory keyed by `ServiceAccount.uid` (depends on T017, T018, T020)
- [X] T022 Implement `SA/ServiceAccountRegistry.java`: load everything at startup, the indexes listed under "In-memory indexes (ServiceAccountRegistry)" in data-model.md, per-account lock → new snapshot → persist → swap, lock-free reads, and the two liveness predicates of `contracts/authorization-semantics.md` "Liveness" evaluated from memory only (depends on T021)

### Identity and authorization gate

- [X] T023 [P] Implement `SA/auth/ServiceAccountAuthentication.java` (`@Restricted(Beta.class)`, extends `AnonymousAuthenticationToken`, only authority `anonymous`, no accessible constructor) with data-model.md `ServiceAccountAuthentication.accountUid`, `.accountIdAtAuthentication`, `.tokenKind`, `.tokenRef`, and `getAccountId()` (plan.md design decision 1, R-02)
- [X] T024 Implement `SA/access/GrantorAccess.java`: resolution and short-lived caching of a `USER` grantor's `Authentication`, any lookup failure ⇒ not conferred, check against the raw authorization-strategy ACL of the item (R-11)
- [X] T025 Implement `SA/access/ServiceAccountAccess.java`: `decide(subject, authentication, permission)` exactly as "Decision procedure" and `grantorHolds` in `contracts/authorization-semantics.md` (FR-010 – FR-014), reading only registry snapshots (depends on T022, T023, T024)
- [X] T026 Implement `SA/access/ServiceAccountAcl.java`: `wrap(subject, delegate)` whose `hasPermission2` calls `decide` for a service account and delegates untouched for every other identity (depends on T025)
- [X] T027 Change the default methods `checkPermission`, `checkAnyPermission`, `hasPermission`, `hasAnyPermission`, `hasPermission2` in `core/src/main/java/hudson/security/AccessControlled.java` to answer from `ServiceAccountAccess.decide(this, …)` for a service account (`contracts/java-api.md`)
- [X] T028 Change the final methods `checkPermission`, `checkAnyPermission`, `hasPermission`, `hasAnyPermission` in `core/src/main/java/hudson/security/ACL.java` to deny a service account when `this` is not a `ServiceAccountAcl` (fail closed, R-02 layer 3)
- [X] T029 [P] Wrap the returned ACL with `ServiceAccountAcl.wrap(this, …)` in `getACL()` of `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Job.java`, `core/src/main/java/hudson/model/View.java`, `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/model/User.java`, `core/src/main/java/hudson/slaves/Cloud.java` and `core/src/main/java/jenkins/model/IComputer.java` (depends on T026)
- [X] T030 Implement `SA/access/ServiceAccountRoot.java`: the Stapler facade with exactly the "Reachable URL surface" of `contracts/authorization-semantics.md`, including opaque path segments for strict ancestors of a granted folder and 404 for everything else (FR-011, FR-013, R-02 "Root object" and "Ancestors")
- [X] T031 Change `core/src/main/java/jenkins/model/Jenkins.java`: `getACL()` wrapped, `getTarget()` returns `ServiceAccountRoot` for a service account, `getItemByFullName(String, Class)` resolves without per-ancestor read checks and then requires `Item.READ` through `decide` for a service account (`contracts/java-api.md`; depends on T026, T030)

### Management core and test support

- [X] T032 Implement the core of `SA/ServiceAccountManager.java`: refuse service-account callers first (FR-008), "owner" check (`Item.CONFIGURE` on the owning folder or `Jenkins.ADMINISTER`), `holds(scope)` against the raw strategy ACL of each grant's folder returning the list of lacking `(permission, folder)` pairs, grantor assignment per the table in R-10, and a single `record(account, action, detail)` that appends to `ChangeHistory` and logs at `INFO` on logger `jenkins.security.serviceaccounts` without token values (FR-052, R-19)
- [X] T033 Create `SA-IT/ServiceAccountsTestFixture.java`: helpers to build nested `MockFolder`s with jobs, install each built-in authorization strategy (`Unsecured`, `FullControlOnceLoggedIn`, legacy, `MockAuthorizationStrategy`), create accounts/grants through `ServiceAccountManager` as a given user, and issue requests over REST, build trigger, CLI over HTTP and CLI over WebSocket with a bearer or Basic credential (R-21)
- [X] T034 Run `mvn -am -pl core install -DskipTests` then `mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**'` and `mvn -pl test test -Dtest='hudson.security.**,jenkins.security.**'`; fix anything red so that T004 – T007 pass and no existing security test changes result (FR-058); files touched: only those of T008 – T033

**Checkpoint**: Model, registry and gate exist; no behaviour change for human users. User story work can begin.

---

## Phase 3: User Story 1 - Create a least-privilege service account for a team's automation (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates a scoped account from the folder's **Service accounts** tab, issues an expiring static token shown once, and that token can do what the scope allows and nothing else on the controller.

**Independent Test**: With no identity provider registered, create an account as a folder owner, issue a static token, and verify that permitted actions succeed and every other action is refused on every access path under every built-in authorization strategy (quickstart.md "1. Static token, least privilege").

### Tests for User Story 1 (write first, must fail)

- [X] T035 [P] [US1] Integration test `SA-IT/StaticTokenTest.java`: create/list/revoke, value returned only by the create response, bounds of data-model.md `StaticToken.expiresAt` and `StaticToken.name`, refusal from expiry onwards, Bearer and Basic presentation, every row of "Outcomes" in `contracts/token-authentication.md`, last-used and use count shown (FR-017, FR-018)
- [X] T036 [P] [US1] Integration test `SA-IT/ScopeEnforcementTest.java`: parameterized over access path {REST, build trigger, CLI HTTP, CLI WebSocket} × strategy {Unsecured, FullControlOnceLoggedIn, legacy, mock matrix} × target {inside scope, outside scope, ancestor of a granted folder, root, management URL}; one negative test for each of the six "Invariants" in `contracts/authorization-semantics.md` (SC-003)
- [X] T037 [P] [US1] Integration test `SA-IT/GrantEscalationTest.java`: acceptance scenarios 1.2, 1.3 and 1.6 of spec.md, the refusal message listing each lacking `(permission, folder)`, every row of the table in R-10, grantor loses a permission / no longer exists, item stricter than its folder, second owner with less access, a service account with `Item/Configure` on its own folder attempting each management endpoint (SC-004; FR-006, FR-007, FR-008, FR-012)
- [X] T038 [P] [US1] Integration test `SA-IT/NoSessionNoUserRecordTest.java`: no session, cookie or `User` record after token requests; name-collision rules both ways; a realm login with the account's id is an ordinary user; 4,000 authenticated calls cause no write of account or user records (a `SaveableListener` plus file timestamps, R-21); `whoAmI` output and `SecurityListener` notification as in "Guarantees" of `contracts/token-authentication.md` (FR-003, FR-053, FR-059, SC-013)

### Implementation for User Story 1

- [X] T039 [P] [US1] Implement `SA/token/StaticTokenStore.java`: mint a value with `TokenFormat`, store only data-model.md `StaticToken.hash`, default and maximum expiry per data-model.md `StaticToken.expiresAt`, name rules per data-model.md `StaticToken.name`, revoke, digest lookup through the registry index (R-07)
- [X] T040 [P] [US1] Implement `SA/token/TokenUsageStats.java`: in-memory counters and the flush behaviour described under "TokenUsageStats" in data-model.md, with an `AsyncPeriodicWork` and a shutdown flush; never writes `account.xml` (R-09)
- [X] T041 [US1] Implement `SA/auth/ServiceAccountTokenAuthenticator.java`: memory-only validation of a static token to a `ServiceAccountAuthentication`, usage counter update, `SecurityListener#authenticated2` notification without `loggedIn`, per-kind metric (R-12; depends on T039, T040)
- [X] T042 [US1] Implement `SA/auth/ServiceAccountBearerFilter.java` and insert it first in `commonFilters` of `core/src/main/java/hudson/security/SecurityRealm.java`: handles only `Bearer jsa_…`, runs the chain inside `ACL.as2`, answers `401` with `WWW-Authenticate: Bearer` on any invalid `jsa_` value without falling through to the session identity (`contracts/token-authentication.md`)
- [X] T043 [P] [US1] Implement `SA/auth/ServiceAccountBasicAuthenticator.java` (`BasicHeaderAuthenticator` `@Extension` ordered before the API-token authenticator): user name must be the account's current id, static tokens only, `BadCredentialsException` for any non-validating `jsa_` password (R-12)
- [X] T044 [P] [US1] Implement `SA/auth/ServiceAccountCrumbExclusion.java` for requests flagged by the two authenticators (R-12)
- [X] T045 [P] [US1] Implement `SA/ServiceAccountCause.java` (public, `extends Cause`, `@Exported` getters listed in `contracts/java-api.md`) with the fields under "ServiceAccountCause" in data-model.md (`ServiceAccountCause.accountId`, `.tokenKind`, `.providerName`, `.repository`, `.branch`, `.workflow`, `.runId`), equality over all fields, plain-text `getShortDescription`, a factory that builds it from the current `ServiceAccountAuthentication`, and the view `SA-RES/ServiceAccountCause/description.jelly` with `description.properties`
- [X] T046 [US1] Return a `ServiceAccountCause` from `getBuildCause` in `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java` for a service account, and in the internal scheduling path of `schedule2` in `core/src/main/java/hudson/model/Queue.java` ensure the `CauseAction` carries one and drop a user-less `UserIdCause` (R-13)
- [X] T047 [US1] Implement `SA/access/ServiceAccountBuildAuthorization.java` and call it from `Queue.Item#authenticate2` in `core/src/main/java/hudson/model/Queue.java`: the substitution described under "Builds started by a service account (FR-016)" in `contracts/authorization-semantics.md` (depends on T046)
- [X] T048 [US1] Refuse creation of a user record whose id equals a current service-account id in the record-creation path of `core/src/main/java/hudson/model/User.java` (`contracts/java-api.md`, edge case "Name collisions")
- [X] T049 [US1] Add to `SA/ServiceAccountManager.java`: `createAccount` (name rules of data-model.md `ServiceAccount.name`, id collision with users per the realm's `IdStrategy` and with accounts, first grant is the own folder per data-model.md `ServiceAccount.grants`, permissions per data-model.md `Grant.permissions`), `configureScope` (R-10 table), `deleteAccount`, `createStaticToken` (requires holds(whole scope)), `revokeStaticToken`; each records a change-history entry (FR-001, FR-002, FR-004 – FR-007, FR-009, FR-017)
- [X] T050 [P] [US1] Implement `SA/ui/FolderServiceAccountsActionFactory.java` (`TransientActionFactory<AbstractItem>` for items that are `ItemGroup`s) and `SA/ui/FolderServiceAccountsAction.java` (URL name `service-accounts`, extends `Tab`): `GET ./`, `POST ./create`, `GET ./folders`, `account/<name>` routing, reader/owner rules and the folder's own not-found response for non-readers, as in the "Folder tab" table of `contracts/management-endpoints.md`; accounts of other folders holding a grant here listed read-only (FR-045, FR-046); hidden folders shown as "a hidden folder" (FR-047)
- [X] T051 [US1] Implement `SA/ui/ServiceAccountPage.java` with the endpoints `configure`, `delete`, `tokens/create`, `tokens/<uid>/revoke` and the form-validation helpers `checkName` etc. of `contracts/management-endpoints.md`; `tokens/create` answers the one-time JSON with `Cache-Control: no-store`; every state-changing endpoint is `@POST` and answers `403` to a service-account caller; per-grant status "in effect / not in effect" computed with `GrantorAccess` (FR-012)
- [X] T052 [P] [US1] Create the folder-tab views `SA-RES/ui/FolderServiceAccountsAction/index.jelly` and `index.properties`: account list (state, scope, rules, last use), read-only section for other folders' accounts, create form shown only to owners (acceptance scenario 1.6)
- [X] T053 [P] [US1] Create the account-page views `SA-RES/ui/ServiceAccountPage/index.jelly`, `scope.jelly`, `tokens.jelly` and `index.properties`: scope with grant status and re-save hint, static tokens with name, creator, creation, expiry, last use, use count and never the value, owner-only controls (FR-012, FR-018)
- [X] T054 [US1] Implement in `src/main/js/pages/service-accounts/index.js` and `src/main/scss/pages/_service-accounts.scss` the scope editor (folder picker fed by `./folders`, permission checkboxes limited to what the controller offers) and the one-time token dialog (value shown once with copy, not kept in the DOM after close); load the bundle from the views of T052 and T053
- [X] T055 [US1] Run `mvn -pl test test -Dtest='StaticTokenTest,ScopeEnforcementTest,GrantEscalationTest,NoSessionNoUserRecordTest'` and `yarn lint`; fix until green; files touched: only those of T039 – T054

**Checkpoint**: User Story 1 is fully functional and testable on its own — this is the MVP.

---

## Phase 4: User Story 2 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

**Goal**: An administrator registers identity providers; a folder owner adds trust rules; a pipeline exchanges its ID token at `POST /service-accounts/exchange` for a short-lived token that is judged by the same gate as a static token.

**Independent Test**: Register a test provider, add a rule, present a correctly signed ID token and get a working token; vary one attribute at a time (issuer, audience, signature, expiry, repository, branch, provider) and verify each is refused (quickstart.md "2. Keyless exchange", steps 1 – 3 and 6).

### Tests for User Story 2 (write first, must fail)

- [X] T056 [P] [US2] Unit test `SA-UT/oidc/StrictJsonTest.java`: every rejection listed in R-04 (duplicate names, depth, size, invalid UTF-8/escapes, trailing data) and a characterization case feeding the same hostile inputs to json-lib to document the difference
- [X] T057 [P] [US2] Unit test `SA-UT/oidc/IdTokenVerifierTest.java` with generated RSA and EC keys: algorithm allow-list and key/JWK consistency rules of R-03, type rules of R-04, 60 s tolerance, audience rules of R-05, the fixed verification order and failure categories of `contracts/exchange-endpoint.md`
- [X] T058 [P] [US2] Unit test `SA-UT/oidc/ClaimNormalizerTest.java`: every cell of the table in R-14 for both provider types, pull-request head branch never used as Branch, non-string claims treated as absent, truncation and control-character replacement of R-20
- [X] T059 [P] [US2] Unit test `SA-UT/oidc/RuleEvaluatorTest.java`: order, provider selection, absent claim never satisfies a set condition (also `**`), per-rule reason strings as in data-model.md `ExchangeHistoryEntry.ruleOutcomes`, a pull-request run is skipped by a rule with empty or wildcard Event (FR-024, FR-026, FR-033)
- [X] T060 [P] [US2] Unit test `SA-UT/oidc/ExchangeRateLimiterTest.java`: budgets of R-16, successes never limited, bounded key map
- [X] T061 [US2] Extend `SA-IT/ServiceAccountsTestFixture.java` with a local issuer: generated keys, signing of tokens with arbitrary claims for both provider types, key rotation and unreachable-JWKS fault injection through the package-private `KeySource` seam of `ProviderKeyStore` (R-21)
- [X] T062 [P] [US2] Integration test `SA-IT/ExchangeEndpointTest.java`: the request, success and every error row of `contracts/exchange-endpoint.md`; byte-identical `403` for unknown account, disabled account and no match; repeated exchange of one ID token succeeds; no provider registered; no root URL configured; session and `Authorization` header confer nothing; unknown `kid` triggers a bounded refresh; stale keys stop verifying after the limit in data-model.md "IdentityProvider"; exchanged token over Basic is `401`; issued token passes and fails the same scope checks as a static token (acceptance scenarios 2.1, 2.4 – 2.6)
- [X] T063 [P] [US2] Integration test `SA-IT/ProviderSelectionTest.java`: one rule selecting two providers serves both; a third registered provider with an identically named repository is refused; removing a provider removes it from all rules and a rule left without providers matches nothing (acceptance scenarios 2.2, 2.3; SC-006)

### Implementation for User Story 2

- [X] T064 [P] [US2] Implement `SA/oidc/StrictJson.java` per R-04
- [X] T065 [US2] Implement `SA/oidc/ProviderKeyStore.java`: discovery and JWKS retrieval through `ProxyConfiguration` with the limits of R-06, the persisted key state listed under "IdentityProvider" in data-model.md (`providers/<uid>/keys.xml`), hourly `AsyncPeriodicWork` refresh, single-flight bounded forced refresh on unknown `kid`, stale-key limit, and a package-private `KeySource` seam for tests (depends on T064)
- [X] T066 [US2] Implement `SA/ServiceAccountsConfiguration.java` (`GlobalConfiguration`, `@Symbol("serviceAccounts")`, security category): the provider list with the uniqueness rules of data-model.md `IdentityProvider.displayName` and `IdentityProvider.issuer`, and the controller setting `maxExchangedTokenLifetimeMinutes` with the range and default given under "IdentityProvider" in data-model.md; adding a provider requires a successful metadata and key fetch (FR-020); removing one removes its uid from every rule, deletes its key state and records `PROVIDER_REMOVED` in each affected account (FR-023)
- [X] T067 [US2] Implement `SA/oidc/IdTokenVerifier.java`: FR-032 verification returning a verified token or a failure category, in the fixed order of `contracts/exchange-endpoint.md`, audience taken only from `JenkinsLocationConfiguration` (R-03, R-04, R-05; depends on T064, T065)
- [X] T068 [P] [US2] Implement `SA/oidc/ClaimNormalizer.java` producing `NormalizedClaims` per the table in R-14 and the sanitization of R-20
- [X] T069 [P] [US2] Implement `SA/oidc/RuleEvaluator.java`: "Rule evaluation (per verified token)" of `contracts/exchange-endpoint.md`, returning the matched rule plus a per-rule outcome list; includes the pull-request guard of FR-026 from the start so a rule without an explicit literal pull-request Event never matches a pull-request run
- [X] T070 [US2] Implement `SA/token/ExchangedTokenStore.java`: mint a record with data-model.md `ExchangedToken.tokenId` and `ExchangedToken.expiresAt`, derive the value with `HMACConfidentialKey` as stated under "ExchangedToken (record)" in data-model.md, persist `exchanged-tokens.xml` atomically before returning, validate by record lookup and MAC recomputation (R-07)
- [X] T071 [P] [US2] Implement `SA/oidc/ExchangeRateLimiter.java` per R-16 (FR-037)
- [X] T072 [US2] Implement `SA/oidc/ExchangeService.java`: the "Order of work" of R-16 up to minting (a new token on every success in this story), issued scope = account scope, lifetime = lesser of data-model.md `TrustRule.lifetimeMinutes` and the controller maximum, uniform refusal running the same path over an empty rule list for unknown and disabled accounts, metrics, `FINE` log line with category and source address and never the ID token (depends on T066 – T071)
- [X] T073 [US2] Implement `SA/oidc/ExchangeAction.java` (`UnprotectedRootAction`, URL name `service-accounts`, `@POST doExchange`) with a `CrumbExclusion` for exactly `/service-accounts/exchange`: request limits, status codes, bodies and headers of `contracts/exchange-endpoint.md`; ensure `ServiceAccountRoot` (T030) still dispatches it
- [X] T074 [US2] Extend `SA/auth/ServiceAccountTokenAuthenticator.java` to validate exchanged tokens (bearer only) through `ExchangedTokenStore`, with usage counters and the exchanged-kind metric
- [X] T075 [US2] Add to `SA/ServiceAccountManager.java`: `createRule`, `configureRule`, `deleteRule`, `reorderRules` with the validation of data-model.md `TrustRule.name`, `TrustRule.providerUids`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.lifetimeMinutes`, and the "holds" requirements of R-10 for rule creation, edit and reorder (FR-022 – FR-025, FR-028)
- [X] T076 [US2] Add to `SA/ui/ServiceAccountPage.java` the endpoints `rules/create`, `rules/<uid>/configure`, `rules/<uid>/delete`, `rules/reorder` and the helpers `checkRepository`, `checkLifetime` of `contracts/management-endpoints.md` (`400` with field errors)
- [X] T077 [P] [US2] Implement `SA/ui/IdentityProvidersManagementLink.java` (Manage Jenkins » Security, `Jenkins.ADMINISTER`) with `GET ./`, `POST ./addPreset`, `POST ./add`, `POST ./provider/<uid>/delete` of `contracts/management-endpoints.md`, and the views `SA-RES/ui/IdentityProvidersManagementLink/index.jelly` and `index.properties` listing name, issuer, type, last refresh time and result, and presets not yet added (FR-019, FR-020)
- [X] T078 [P] [US2] Create `SA-RES/ui/ServiceAccountPage/rules.jelly` and include it from `SA-RES/ui/ServiceAccountPage/index.jelly`: ordered rule list, provider multi-select, Repository/Branch/Environment/Workflow conditions and lifetime, the per-provider hint beside Repository (FR-025), the controller URL to use as audience, owner-only controls
- [X] T079 [US2] Add the rule editor (add/edit dialog, drag-to-reorder posting ordered uids) to `src/main/js/pages/service-accounts/index.js`
- [X] T080 [US2] Run the unit tests of T056 – T060 and `mvn -pl test test -Dtest='ExchangeEndpointTest,ProviderSelectionTest'`; fix until green; files touched: only those of T064 – T079

**Checkpoint**: Stories 1 and 2 work; a pull-request run can obtain no token yet (the guard is in place, the explicit pull-request rule arrives with Story 3).

---

## Phase 5: User Story 3 - Pull requests cannot deploy (Priority: P1)

**Goal**: A rule for `main` never serves a pull-request run; an explicit pull-request rule with *Limit to* and a short lifetime yields a token confined to the PR-check folder.

**Independent Test**: With only the `main` rule, a pull-request ID token targeting `main` gets `403 no matching rule`; after adding the pull-request rule, the issued token starts the PR-check job and is refused on the deploy job (quickstart.md "2. Keyless exchange", steps 4 – 5).

### Tests for User Story 3 (write first, must fail)

- [X] T081 [P] [US3] Integration test `SA-IT/PullRequestRuleTest.java`: acceptance scenarios 3.1 – 3.5 of spec.md for GitHub `pull_request` and `pull_request_target` and GitLab `merge_request_event`; *Limit to* not a subset is refused on save; a token issued through a limited rule is refused outside it and loses a permission later removed from the account scope; a push run's full-scope token is never handed to a pull-request run; saving a rule requires holds(*Limit to*) (SC-005; FR-014, FR-026, FR-027, FR-030)

### Implementation for User Story 3

- [X] T082 [US3] Extend rule saving in `SA/ServiceAccountManager.java`: accept `limitTo`, refuse it unless it satisfies data-model.md `TrustRule.limitTo`, and require holds(`limitTo`) instead of holds(whole scope) when it is set (FR-007, FR-027, R-10)
- [X] T083 [US3] Set data-model.md `ExchangedToken.issuedScope` from the matched rule's `limitTo` in `SA/oidc/ExchangeService.java`, and verify with T081 that `ServiceAccountAccess.decide` applies the intersection rule stated under "Scope (value object)" in data-model.md
- [X] T084 [US3] Extend `SA/ui/ServiceAccountPage.java` (`rules/create`, `rules/<uid>/configure`, helper `checkEvent`) and `SA-RES/ui/ServiceAccountPage/rules.jelly` with the Event condition and the *Limit to* editor; show per rule when its lifetime is currently capped by the controller maximum and when its *Limit to* is no longer a subset of the scope (data-model.md "TrustRule" note); add `SA-RES/ui/ServiceAccountPage/help-event.html` explaining the explicit pull-request rule and the residual noted in R-14
- [X] T085 [US3] Add the *Limit to* sub-editor (reusing the scope editor restricted to the account's scope) to `src/main/js/pages/service-accounts/index.js`
- [X] T086 [US3] Run `mvn -pl test test -Dtest='PullRequestRuleTest'` and `yarn lint`; fix until green; files touched: only those of T082 – T085

**Checkpoint**: All P1 stories work together; keyless access is safe to expose.

---

## Phase 6: User Story 4 - Turn a bot off immediately (Priority: P2)

**Goal**: Disable, delete, scope reduction, rule change and single-token revocation take effect on the next request, including for tokens already issued and across restarts; folder rename, move and deletion leave nothing behind.

**Independent Test**: Obtain a static and an exchanged token, confirm both work, disable the account and confirm both are refused on the next request; repeat for scope reduction, rule deletion and a controller restart (quickstart.md "3. Containment").

### Tests for User Story 4 (write first, must fail)

- [X] T087 [P] [US4] Integration test `SA-IT/RevocationTest.java`: acceptance scenarios 4.1 – 4.4 and 4.6 of spec.md; rule providers / conditions / *Limit to* changed versus name or lifetime changed; revoke one and revoke all exchanged tokens; an open CLI WebSocket connection loses access on its next check; refusal observed within 1 second; a second owner with less access can disable, delete, revoke and narrow but not re-enable (SC-007; FR-038 – FR-040, FR-042)
- [X] T088 [P] [US4] Integration test `SA-IT/RevocationRestartTest.java` using the restartable-Jenkins extension: disabled account, revoked static token, revoked exchanged token and changed rule stay refused after restart; an unrevoked unexpired exchanged token and static token keep working; expired records are purged at load (acceptance scenario 4.5; FR-041, SC-009)
- [X] T089 [P] [US4] Integration test `SA-IT/FolderLifecycleTest.java`: rename and move (accounts follow, new id, static tokens valid under the new id, exchanged tokens dead, grants in other accounts follow), delete (accounts and tokens gone, grants stripped from other accounts, a new folder with the old name inherits nothing), nested descendants (FR-043, FR-044)

### Implementation for User Story 4

- [X] T090 [US4] Add to `SA/ServiceAccountManager.java`: `disable` and `enable` following the state transitions under "ServiceAccount" in data-model.md (`ServiceAccount.disabled`; enable requires holds(whole scope)), `revokeExchangedToken`, `revokeAllExchangedTokens`, and removal of affected exchanged-token records when a rule is deleted or its data-model.md `TrustRule.fingerprint` changes (R-08)
- [X] T091 [US4] Add to `SA/token/ExchangedTokenStore.java`: listing of live records per account, single and bulk removal with atomic persistence, hourly and at-load purge of expired records (R-07 "Persistence timing")
- [X] T092 [US4] Implement `SA/ServiceAccountItemListener.java` (`ItemListener` `@Extension`): `onLocationChanged` and `onDeleted` as described under "Lifecycle" in R-17, updating data-model.md `ServiceAccount.folderFullName` and `Grant.folderFullName`, relying on data-model.md `ExchangedToken.accountIdAtIssue` for liveness, writing `FOLDER_MOVED` / `DELETED` change-history entries
- [X] T093 [US4] Add to `SA/ui/ServiceAccountPage.java` the endpoints `disable`, `enable`, `exchanged/<tokenId>/revoke`, `exchanged/revokeAll` of `contracts/management-endpoints.md`
- [X] T094 [P] [US4] Create `SA-RES/ui/ServiceAccountPage/exchanged.jelly` (issue time, expiry, rule, provider, repository, branch, run — never the value; revoke controls for owners) and add Disable / Enable / Delete controls and the disabled state banner to `SA-RES/ui/ServiceAccountPage/index.jelly` (FR-040)
- [X] T095 [US4] Run `mvn -pl test test -Dtest='RevocationTest,RevocationRestartTest,FolderLifecycleTest'`; fix until green; files touched: only those of T090 – T094

**Checkpoint**: Containment works for every token kind and survives restarts.

---

## Phase 7: User Story 5 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: A read-only folder member sees, per exchange attempt, the claims received and why each rule did or did not match, and can re-test an entry or a pasted ID token without anything being issued or stored.

**Independent Test**: Cause a failed exchange, then as a read-only member find the entry, read the per-rule reasons and re-test it before and after a rule change (quickstart.md "4. Debugging").

### Tests for User Story 5 (write first, must fail)

- [X] T096 [P] [US5] Integration test `SA-IT/ExchangeHistoryAndTesterTest.java`: acceptance scenarios 5.1 – 5.5 of spec.md; only attempts verified against a registered provider are recorded; consecutive identical failures collapse with a count; ring limit; `ACCOUNT_DISABLED` visible in history but not to the caller; tester with a history entry and with a pasted token issues nothing, stores nothing and writes no history; neither `exchange-history.xml` nor any page contains an ID token, signature or Jenkins token; hostile claim text (markup, control characters, 10 kB values) is rendered inert and truncated (SC-010, SC-011; FR-048, FR-049, FR-055)

### Implementation for User Story 5

- [X] T097 [P] [US5] Implement `SA/history/ExchangeHistoryEntry.java` and `SA/history/ExchangeHistory.java` with data-model.md `ExchangeHistoryEntry.uid`, `.firstAt`, `.lastAt`, `.count`, `.providerUid`, `.providerName`, `.result`, `.matchedRuleName`, `.ruleOutcomes`, `.normalizedClaims`, `.rawClaims`, `.idTokenFingerprint`, the ring size and collapse rule stated there, persisted through `ServiceAccountStorage`
- [X] T098 [US5] Record history from `SA/oidc/ExchangeService.java` per "History (FR-048)" in R-16 and "Side effects" in `contracts/exchange-endpoint.md`; rate-limited (`429`) failures are not recorded
- [X] T099 [US5] Implement `SA/ui/RuleTester.java`: evaluate a history entry (recorded claims and recorded verification result) or a pasted ID token (full `IdTokenVerifier` path) against the current rules and return the per-rule outcome; no minting, no storage, no history write (FR-049)
- [X] T100 [US5] Add to `SA/ui/ServiceAccountPage.java` the reader-level endpoints `history/<uid>/` and `POST test` of `contracts/management-endpoints.md`
- [X] T101 [P] [US5] Create `SA-RES/ui/ServiceAccountPage/history.jelly`, `SA-RES/ui/ServiceAccountPage/tester.jelly` and `SA-RES/history/ExchangeHistoryEntry/index.jelly` (time, provider, result, count, normalized claims, received claims, per-rule reasons, fingerprint; "Re-test" action); claim text only through escaped `${…}` as required by R-20
- [X] T102 [US5] Run `mvn -pl test test -Dtest='ExchangeHistoryAndTesterTest'`; fix until green; files touched: only those of T097 – T101

**Checkpoint**: Failed exchanges can be diagnosed from the account's own pages.

---

## Phase 8: User Story 6 - See who and what started a build (Priority: P2)

**Goal**: Each build names the service account and, for keyless access, the provider, repository, branch, workflow and run that started it; every management change is visible with who, what and when.

**Independent Test**: Start one build with a static token and one with an exchanged token and compare causes in the UI and the remote API; change a rule and check the change history and the controller log (quickstart.md "5. Attribution").

### Tests for User Story 6 (write first, must fail)

- [X] T103 [P] [US6] Integration test `SA-IT/AttributionTest.java`: acceptance scenarios 6.1 – 6.3 of spec.md; cause fields in `api/json?tree=actions[causes[*]]`; cause survives account deletion; builds triggered through `build`, `buildWithParameters` and the CLI all carry the cause; two queued triggers from different pipeline runs are not folded together; each `ChangeHistoryEntry.action` value of data-model.md is produced by its operation with actor and time and without token values; `INFO` log lines for changes and `FINE` lines for failed exchanges contain no token and no ID token; FR-016 substitution with a test `QueueItemAuthenticator` returning anonymous, a named user and `SYSTEM` (FR-016, FR-051, FR-052)

### Implementation for User Story 6

- [X] T104 [US6] Populate the exchanged-token fields of `SA/ServiceAccountCause.java` (data-model.md `ServiceAccountCause.providerName`, `.repository`, `.branch`, `.workflow`, `.runId`) from the triggering `ExchangedToken.claims` record at trigger time, and render them in `SA-RES/ServiceAccountCause/description.jelly` as inert text (R-13, R-20)
- [X] T105 [P] [US6] Create `SA-RES/ui/ServiceAccountPage/changes.jelly` (who, what, when) and include it from `SA-RES/ui/ServiceAccountPage/index.jelly`
- [X] T106 [US6] Audit every mutating method of `SA/ServiceAccountManager.java`, `SA/ServiceAccountsConfiguration.java` and `SA/ServiceAccountItemListener.java` against the `action` enum of data-model.md "ChangeHistoryEntry" and add any missing `record(…)` call or `detail` diff of non-secret fields (FR-052)
- [X] T107 [US6] Run `mvn -pl test test -Dtest='AttributionTest'`; fix until green; files touched: only those of T104 – T106

**Checkpoint**: Builds and changes are attributable.

---

## Phase 9: User Story 7 - Large fan-outs and long releases (Priority: P3)

**Goal**: 256 jobs of one pipeline run exchange within a minute and all succeed, sharing a token where FR-036 allows; a 12-hour token keeps working across a restart.

**Independent Test**: Run 256 exchanges for one account within a minute, then issue a 12-hour token, restart, and check it still works while an account disabled before the restart stays refused.

### Tests for User Story 7 (write first, must fail)

- [X] T108 [P] [US7] Integration test `SA-IT/FanOutTest.java`: 256 concurrent exchanges for one account all succeed and each build cause names its own run (acceptance scenarios 7.1, 6.4); reuse only when every element of the reuse key in R-16 matches and at least 10 minutes remain, including after a restart; never across runs, rules, providers, scopes or after a rule change (acceptance scenarios 7.2, 3.4); 12-hour token across a restart (7.3); coarse p95 measurement of exchange latency with cached keys reported and not gated on an absolute value (FR-035, FR-036, FR-060, SC-008, SC-009, SC-012)

### Implementation for User Story 7

- [X] T109 [US7] Add the reuse index to `SA/token/ExchangedTokenStore.java` and `SA/ServiceAccountRegistry.java`: key as listed under "Reuse (FR-036)" in R-16, rebuilt from the records at startup, entries dropped with their record
- [X] T110 [US7] Use the reuse index in `SA/oidc/ExchangeService.java`: return the derived value of an existing record on a hit with enough lifetime left, otherwise mint; record `REUSED` versus `ISSUED` in history and metrics; make concurrent first exchanges of one run mint at most one record and keep record persistence off the path of reused responses
- [X] T111 [US7] Run `mvn -pl test test -Dtest='FanOutTest'`; fix until green; files touched: only those of T109 – T110

**Checkpoint**: Scale and endurance properties hold.

---

## Phase 10: User Story 8 - Administrator setup, oversight and migration (Priority: P3)

**Goal**: Administrators edit and refresh providers, set the controller-wide maximum lifetime, see every service account, import a legacy bot user, and declare everything in configuration as code.

**Independent Test**: As an administrator, register a preset and a self-hosted provider, lower the maximum lifetime and observe newly issued tokens respect it, list all accounts, import a legacy bot user, and round-trip the configuration.

### Tests for User Story 8 (write first, must fail)

- [X] T112 [P] [US8] Integration test `SA-IT/IdentityProviderAdminTest.java`: acceptance scenarios 8.1 – 8.3 of spec.md; non-`https`, duplicate (trailing-slash variant), unreachable and issuer-mismatch saves refused with the reason; edit and refresh-now; maximum lifetime bounds; lowering the maximum caps newly issued tokens while rules keep their configured value; warning when no root URL is configured; non-administrators and service accounts refused (FR-019 – FR-021)
- [X] T113 [P] [US8] Integration test `SA-IT/ImportFromUserTest.java`: proposed scope equals the FR-005 permissions the user holds on the folder, editable before saving, grant recorded with grantor kind `ADMINISTRATOR`, no token copied, user record byte-identical afterwards, reminder shown; the all-accounts list shows folder, state, scope summary and last use; counters at `manage/service-accounts/api/json` (acceptance scenario 8.4; FR-050, FR-054, FR-057)
- [X] T114 [P] [US8] Integration test `SA-IT/ConfigurationRoundTripTest.java`: bind the YAML shape of `contracts/configuration-as-code.md` through the data-bound model and export it again; every item under "Rules" in that contract (unknown or global permission name fails the whole apply, UI-created accounts untouched, removed declaration deletes, pending declaration attached when the folder appears, changed declared rule invalidates tokens, export never contains token values or hashes) (acceptance scenario 8.5; FR-056)

### Implementation for User Story 8

- [X] T115 [US8] Add to `SA/ui/IdentityProvidersManagementLink.java` and `SA-RES/ui/IdentityProvidersManagementLink/index.jelly` the endpoints `provider/<uid>/configure`, `provider/<uid>/refresh` and `configure` (controller maximum lifetime) of `contracts/management-endpoints.md`, with the missing-root-URL warning
- [X] T116 [P] [US8] Implement `SA/ui/ServiceAccountsManagementLink.java` (Manage Jenkins » Service Accounts, `Jenkins.ADMINISTER`) with `GET ./`, `GET/POST ./import` and `GET ./api/json` of `contracts/management-endpoints.md`; the import proposal follows "Import from user" in R-18 and saves through `ServiceAccountManager.createAccount`
- [X] T117 [P] [US8] Create `SA-RES/ui/ServiceAccountsManagementLink/index.jelly`, `import.jelly` and `index.properties` (all accounts with links to the folder pages; import wizard with the "old user is still active" reminder)
- [X] T118 [US8] Extend `SA/ServiceAccountsConfiguration.java` with the data-bound `accounts` list of `contracts/configuration-as-code.md` (folder, name, disabled, grants, rules with providers by display name and `limitTo`): apply semantics and pending declarations per R-18, data-model.md `ServiceAccount.declared` set on declared accounts, data-model.md `Grant.grantorKind` = `CONFIGURATION`, permission names restricted to `GrantablePermissions`, all validation shared with `ServiceAccountManager`; attach pending declarations from `SA/ServiceAccountItemListener.java` when the folder is created
- [X] T119 [US8] Run `mvn -pl test test -Dtest='IdentityProviderAdminTest,ImportFromUserTest,ConfigurationRoundTripTest'`; fix until green; files touched: only those of T115 – T118

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Qualities that span several stories

- [X] T120 [P] Add inline help files `help-*.html` beside the views in `SA-RES/ui/ServiceAccountPage/`, `SA-RES/ui/FolderServiceAccountsAction/` and `SA-RES/ui/IdentityProvidersManagementLink/`: grant "not in effect" and re-save, authorization-strategy rows naming an account have no effect (FR-011), usage statistics may lag by up to five minutes (R-09), audience must be the configured Jenkins URL, repository naming per provider
- [X] T121 [P] Add class-level Javadoc with the "Compatibility notes for plugin authors" of `contracts/java-api.md` to `SA/auth/ServiceAccountAuthentication.java` and `SA/access/ServiceAccountAcl.java`, and confirm with `git diff --stat main -- core/src/main/java/hudson core/src/main/java/jenkins/model` that no file outside the "Changes to existing classes" table of that contract was changed
- [X] T122 Review every view under `SA-RES/` for G6: `escape-by-default`, no `<j:out>` or inline script carrying claim text, no literal user-visible string outside `.properties`, owner-only controls absent for readers
- [X] T123 Add a credential-leak sweep to `SA-IT/NoSessionNoUserRecordTest.java`: after exercising every story, no file under `$JENKINS_HOME/service-accounts`, no log record and no exported configuration contains a `jsa_` value or an ID token, and `account.xml` holds only hex digests for static tokens (SC-011, quickstart.md "Done when")
- [X] T124 Run the full validation of quickstart.md "Automated validation": unit tests, integration tests, `yarn lint`, `mvn -pl core verify -DskipTests` (Checkstyle, SpotBugs, access-modifier checks); fix findings in the files they are reported in
- [X] T125 Run the existing security and model regression suites `mvn -pl test test -Dtest='hudson.security.**,jenkins.security.**,hudson.model.QueueTest,hudson.cli.**'` and fix any difference in behaviour for human users in the core classes listed in `contracts/java-api.md` (FR-058)
- [X] T126 Walk through quickstart.md "Manual validation" scenarios 1 – 5 on `mvn -pl war hpi:run` under two authorization strategies and correct any deviation in the files of the story concerned

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on US1 (token authenticator T041, bearer filter T042, account page T051/T053, manager operations T049)
- **US3 (Phase 5)**: depends on US2
- **US4 (Phase 6)**: depends on US1; its exchanged-token parts (T087 – T091 exchanged cases, T094) depend on US2
- **US5 (Phase 7)**: depends on US2
- **US6 (Phase 8)**: depends on US1; exchanged-token attribution (T104) depends on US2
- **US7 (Phase 9)**: depends on US2 and US3 (reuse must respect *Limit to* scopes); T108 uses history results from US5 only if US5 is present
- **US8 (Phase 10)**: depends on US2; T118 depends on US3 (`limitTo`) and on T092 of US4
- **Polish (Phase 11)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US3 ─┬─▶ US7
                            │        ├─▶ US5  └─▶ US8 (also needs US4/T092)
                            │        └─▶ (exchanged parts of US4, US6)
                            ├─▶ US4
                            └─▶ US6
```

US1 is the only story with no dependency on another story. The remaining stories build on its token authentication and account page; this follows spec.md ("everything else depends on scoped accounts existing") and is why they cannot be made fully independent of US1.

### Within Each User Story

- Test tasks first; they must fail before implementation starts
- Entities/stores → services → manager operations → endpoints → views → JavaScript
- The last task of each phase runs that story's tests and must be green before the next phase

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T004 – T007 together; T008 – T015 and T017 – T019 together (T016 after T009/T014, T017 after T009/T015); T023 alongside the registry work; T029 once T026 exists
- US1: T035 – T038 together; then T039, T040, T043, T044, T045, T050 in parallel; T052 and T053 in parallel
- US2: T056 – T060 together; T062, T063 together after T061; T064, T068, T069, T071 in parallel; T077 and T078 in parallel
- US4: T087 – T089 together; T094 alongside T090 – T093
- US8: T112 – T114 together; T116 and T117 alongside T115
- After US2 is complete, US3, US4, US5 and US6 can be staffed in parallel, with care for the shared files `SA/ServiceAccountManager.java`, `SA/ui/ServiceAccountPage.java`, `SA/oidc/ExchangeService.java` and `SA-RES/ui/ServiceAccountPage/index.jelly`

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Integration test SA-IT/StaticTokenTest.java"
Task: "Integration test SA-IT/ScopeEnforcementTest.java"
Task: "Integration test SA-IT/GrantEscalationTest.java"
Task: "Integration test SA-IT/NoSessionNoUserRecordTest.java"

# Launch the independent implementation files together:
Task: "Implement SA/token/StaticTokenStore.java"
Task: "Implement SA/token/TokenUsageStats.java"
Task: "Implement SA/auth/ServiceAccountBasicAuthenticator.java"
Task: "Implement SA/auth/ServiceAccountCrumbExclusion.java"
Task: "Implement SA/ServiceAccountCause.java"
Task: "Implement SA/ui/FolderServiceAccountsActionFactory.java and SA/ui/FolderServiceAccountsAction.java"
```

## Parallel Example: User Story 2

```bash
# Unit tests:
Task: "Unit test SA-UT/oidc/StrictJsonTest.java"
Task: "Unit test SA-UT/oidc/IdTokenVerifierTest.java"
Task: "Unit test SA-UT/oidc/ClaimNormalizerTest.java"
Task: "Unit test SA-UT/oidc/RuleEvaluatorTest.java"
Task: "Unit test SA-UT/oidc/ExchangeRateLimiterTest.java"

# Independent implementation files:
Task: "Implement SA/oidc/StrictJson.java"
Task: "Implement SA/oidc/ClaimNormalizer.java"
Task: "Implement SA/oidc/RuleEvaluator.java"
Task: "Implement SA/oidc/ExchangeRateLimiter.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (the authorization gate — review T025 – T031 carefully; they are the security core)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: T055 green, quickstart.md scenario 1 by hand
5. Demo: folder-owned bots with scoped static tokens, no keyless access yet

### Incremental Delivery

1. Setup + Foundational → gate in place, no visible change
2. US1 → MVP
3. US2 + US3 together → keyless access (US2 is safe alone because the pull-request guard is part of T069, but pull-request pipelines get no token until US3)
4. US4 → containment UI and lifecycle; US5 → self-service debugging; US6 → attribution
5. US7 → fan-out reuse; US8 → administration, import, configuration as code
6. Polish

### Parallel Team Strategy

1. Whole team on Setup + Foundational
2. One developer on US1's server side (T039 – T049), one on its UI (T050 – T054)
3. After US2: US3, US4, US5 and US6 by different developers, coordinating on the shared files listed under "Parallel Opportunities"

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- A task that says "Add to" or "Extend" changes a file created by an earlier task; such tasks are never marked [P] against each other
- `data-model.md` is the source for every field constraint; when a task cites `Entity.field`, implement the rule written there and do not invent a different bound
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

### Decisions taken while generating these tasks (nobody was available to confirm)

- **Tests are included and come first in each story**, because plan.md (G4), research R-21 and quickstart.md require them and name the classes.
- **The authorization gate is foundational**, not part of US1, because static and exchanged tokens are both judged by it and plan.md calls it the single decision function.
- **All entity records are created in the Foundational phase** (including `TrustRule`, `ExchangedToken`, `IdentityProvider`), so the registry's indexes and liveness rules are complete from the start; the stories add stores, services, endpoints and views.
- **The pull-request guard (FR-026) is implemented in US2's `RuleEvaluator` (T069)** rather than in US3, so that stopping after US2 never leaves a build in which a pull request can match a `main` rule. US3 adds the explicit pull-request rule's *Limit to*, the editor and the acceptance tests.
- **Token reuse (FR-036) is deferred to US7**; until then every successful exchange mints a new token, which satisfies FR-035 and cannot hand a token to a different run.
- **`ServiceAccountCause` and the FR-016 build-identity substitution are in US1**, since builds started with static tokens need them; US6 adds the exchanged-token attribution fields and the change-history view.
- **Folder rename, move and deletion (FR-043, FR-044) are placed in US4**: no story owns them in spec.md, and they are token- and grant-invalidation behaviour like the rest of that story.
- **Minimum provider administration (list, add preset, add by URL, delete) is in US2**; edit, refresh-now, the lifetime ceiling UI, oversight, import and configuration as code are in US8, as spec.md divides them.
- **Disable / enable (FR-009) are in US4**; account deletion is in US1.
- **Unit test classes not named in plan.md** (`ScopeTest`, `GlobPatternTest`, `TokenFormatTest`, `TrustRuleTest`, `StrictJsonTest`, `IdTokenVerifierTest`, `ClaimNormalizerTest`, `RuleEvaluatorTest`, `ExchangeRateLimiterTest`) were given names following plan.md's list of pure-logic areas.
- **View file names** under `SA-RES/` are chosen here following the core convention of mirroring the owning class; plan.md gives only the count.
- **SC-001, SC-002, SC-010 and SC-014** are usability and post-release outcome measures; no task automates them (T126 exercises the flows by hand).
- `.specify/memory/constitution.md` is still the unfilled template; the gates in plan.md "Constitution Check" were used instead.

### Decisions taken while implementing these tasks (nobody was available to confirm)

- **Checklist gate**: `checklists/requirements.md` was complete (16/16), so implementation proceeded without a question. `.specify/extensions.yml` does not exist, so no hooks ran before or after.
- **Node selection for builds bound to a service account (T047/T048)**: `hudson.model.queue.MappingWorksheet` was changed in addition to the classes in the "Changes to existing classes" table of `contracts/java-api.md`, together with `Node.canTake`. Without it a build whose identity was substituted by FR-016 was never accepted by any agent, because the Agent/Build check is not a folder permission a service account can hold. Node selection for such builds is judged as for an anonymous build (`ServiceAccountBuildAuthorization.nodeIdentity`); nothing changes for other identities.
- **Rejected bearer and Basic credentials (T043)**: the filter marks the request and answers 401 itself rather than throwing `BadCredentialsException`, so the rejection cannot fall through to another authenticator. Wrong credentials of a *human* sent to the exchange URL still get the standard 401 of the existing filters.
- **No session, no user record (T045/T056)**: requests authenticated as a service account are wrapped so that no HTTP session can be created, and `User` returns a detached object that refuses to save for an id that belongs to an account.
- **JSON (T064 and the UI endpoints)**: `StrictJson` is used for reading and writing all JSON of the feature, including the UI endpoints, instead of json-lib; it rejects duplicate keys and numbers of absurd magnitude. `GlobPattern` matches in linear time instead of translating to a regular expression, after a unit test showed catastrophic backtracking.
- **Issuer identity (T061)**: the issuer is stored exactly as the provider publishes it; comparison is by exact string.
- **Exchange history (T091)**: entries are written behind by a periodic flush so that a flood of refusals does not turn into a flood of disk writes; a restart may lose the last seconds of history but never a token or a revocation.
- **Configuration as code (T118)**: a declared rule may name a provider that is declared in the same apply, whatever the order of the two properties; the accounts are applied once the providers are. If no provider declaration follows within 30 seconds the refusal is logged at SEVERE. Declaring an account whose id belongs to an account created in the UI is refused instead of taking it over, because removing the declaration later would delete it.
- **Unknown token or rule in a URL (T051/T084)** answers 404 rather than a refusal document.
- **Inline help (T120)**: the service account pages are not descriptors, so a small `help/<topic>` route (`ui/HelpPages`) serves the `help-*.html` files beside the views, and the views link them with the standard help button.
- **Page script (T050 – T054 and the later UI tasks)**: `src/main/js/pages/service-accounts/index.js` uses promise chains and no spread syntax, because the JavaScript engine of the test harness (HtmlUnit) cannot compile `async` functions or spread arguments; this keeps the pages testable with `JenkinsRule` (`BrowserFlowTest`).
- **G6 review (T122)**: every view uses `escape-by-default`, has no `<j:out>` and no inline script, and takes its text from `.properties`. Refusal messages and a few summaries (scope summary, rule tester outcome) are composed in Java in English, as `Failure`/`FormValidation` messages commonly are in core; they are not localized.
- **Static analysis (T124)**: SpotBugs findings were fixed in the code (null handling, stricter parsing of submitted JSON); four are suppressed with a justification where the pattern is intended (uid-checked storage paths, the registry singleton, the copy-on-write provider list, class-path help files).
- **Security page (T113/T118)**: `ServiceAccountsConfiguration` is a security-category global configuration whose settings are edited on the pages of the feature, so it has a `config.jelly` that only points to those pages and submits nothing. The regression run of T125 found that without it the *Security* page failed to render; `SecurityPageTest` now covers it.
- **Regression suites (T125)**: run on a machine without fonts, where a real Jenkins process cannot start and HtmlUnit cannot compute tooltip geometry ("Fontconfig head is null"). Of 1043 tests, the failures left after the fix above are in 10 classes and all carry that cause (`RealJenkins`-based tests and tooltip tests in `QueueTest`, `ComputerStateTest`, `ExtendedReadPermissionTest`, `HudsonPrivateSecurityRealmFIPSTest`, `Security2776/2779/2780/3430/3501/4229Test`, `WinstoneResponseHeaderLengthTest`); `ConnectNodeCommandTest` failed once under load and passes when run alone. They should be re-run on a machine with fonts.
- **Manual walkthrough (T126)**: no browser or person was available, and a real Jenkins process cannot start on the build machine (see T125). The flows of quickstart.md scenarios 1 – 5 are exercised over HTTP by the integration tests, and `BrowserFlowTest` drives the folder and account pages with the page script running (create account, create token, refusal shown in the form, inline help). A walkthrough by a person on a running controller, under two real authorization strategy plugins, is still worth doing before release.
