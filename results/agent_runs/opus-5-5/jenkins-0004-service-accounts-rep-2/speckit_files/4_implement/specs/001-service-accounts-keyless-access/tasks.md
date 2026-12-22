---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but plan.md gate G5 ("Tests accompany changes") and
quickstart.md (§1, test class map) make unit tests in `core` and `JenkinsRule` tests in `test` part of every story.
Write each story's tests alongside (preferably before) its implementation; they must pass at the story checkpoint.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US11, numbered as in spec.md)
- Field constraints are cited as `data-model.md Entity.field`; data-model.md is the canonical definition

## Path Conventions

Existing Maven multi-module project (plan.md → Project Structure):

- Production Java: `core/src/main/java/jenkins/security/serviceaccounts/` (sub-packages `exchange/`, `oidc/`, `ui/`)
- Views and messages: `core/src/main/resources/jenkins/security/serviceaccounts/**` (mirroring the Java classes)
- Unit tests: `core/src/test/java/jenkins/security/serviceaccounts/**`
- Functional tests: `test/src/test/java/jenkins/security/serviceaccounts/**`
- Front end: `src/main/js/pages/service-accounts/*.js`, tests in `src/test/js/`, entries in `webpack.config.js`

Every new type is `@Restricted(NoExternalUse.class)` unless contracts/java-api.md lists it as public (then it is
public with `@since TODO`).

## Decisions taken while generating tasks (no one available to ask)

- **Story order**: User Story 10 (P1, providers) is scheduled before User Story 3 (P1) because keyless exchange cannot
  work until a provider can be registered. The other P1 stories keep their spec order; P2 stories follow, then P3.
- **Persisted model in Foundational**: `ServiceAccount` holds rules and static tokens, so all persisted model
  classes (fields only) are created in Phase 2. Behaviour on those fields (token generation, rule validation and
  matching) belongs to the story that needs it.
- **Revocation split**: US1 delivers static tokens with their basic validity checks (generation, enabled, expiry,
  `issuedForId`). US3 delivers exchanged tokens with HMAC/account/rule-revision/expiry checks. US5 adds
  disable/enable/delete/revoke and the remaining FR-030 checks (`enabledSince`, `movedAt`, `invalidatedBefore`,
  current maximum lifetime, per-request scope intersection).
- **CasC facade for accounts** (FR-040) is in the final phase because it touches every story's model; the provider
  part of CasC (`@Symbol("workloadIdentity")`) is delivered with US10.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, feature flag, message bundle, front-end entries and test fixtures

- [X] T001 Create packages `jenkins.security.serviceaccounts`, `.exchange`, `.oidc`, `.ui` with a `package-info.java` each (package Javadoc describing the feature, linking research R1) in core/src/main/java/jenkins/security/serviceaccounts/package-info.java, core/src/main/java/jenkins/security/serviceaccounts/exchange/package-info.java, core/src/main/java/jenkins/security/serviceaccounts/oidc/package-info.java and core/src/main/java/jenkins/security/serviceaccounts/ui/package-info.java
- [X] T002 Create `ServiceAccounts` (public `final` class, `@since TODO`) with the feature flag `SystemProperties.getBoolean("jenkins.security.serviceaccounts.ServiceAccounts.enabled", false)` exposed as `isEnabled()` (research R21; default `false` on the development branch, flipped in T139) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java
- [X] T003 [P] Create the message bundle with the user-facing strings named in the contracts (concurrent-edit refusal, privilege refusal "In {0} you lack: {1}", exchange error messages, "Started by service account {0}") in core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties
- [X] T004 [P] Add webpack entries `pages/service-accounts/scope-editor`, `rule-editor`, `token-dialog`, `rule-tester` in webpack.config.js and create empty ES modules src/main/js/pages/service-accounts/scope-editor.js, src/main/js/pages/service-accounts/rule-editor.js, src/main/js/pages/service-accounts/token-dialog.js, src/main/js/pages/service-accounts/rule-tester.js
- [X] T005 [P] Create functional-test support (enables the feature flag for the test JVM, creates folders via `MockFolder`/cloudbees-folder, configures `MockAuthorizationStrategy` users such as `dana`/`priya`/`admin`, helpers to send requests with `Authorization: Bearer …` and Basic via `JenkinsRule.WebClient`, helper to create an account + static token directly through `ServiceAccountStore`) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTestSupport.java

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persisted model, storage, in-memory registry, scoped authorization and the "not a user" guarantees
that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Model and storage

- [X] T006 [P] Create `Grant` (immutable, `@DataBoundConstructor(folder, permissions)`, `equals`/`hashCode`, `intersect(Grant)` helper) with fields data-model.md `Grant.folder` and `Grant.permissions` in core/src/main/java/jenkins/security/serviceaccounts/Grant.java
- [X] T007 [P] Create `PermissionCatalog` per data-model.md `PermissionCatalog` (offered permissions resolved at runtime by id, optional `Run/Replay` and `Credentials/View`, `isOffered(Permission)`, `isDangerous(Permission)` for Item/Configure, Item/Create, Item/Workspace, short-form parsing `Item/Build` → `hudson.model.Item.Build` for CasC) implementing FR-005 in core/src/main/java/jenkins/security/serviceaccounts/PermissionCatalog.java
- [X] T008 [P] Create `StaticToken` (persisted record, no plain value) with data-model.md `StaticToken.uuid`, `StaticToken.name`, `StaticToken.value`, `StaticToken.creationDate`, `StaticToken.expirationDate`, `StaticToken.issuedForId`, `StaticToken.createdBy`, plus derived `getStatus()` (`ACTIVE`/`EXPIRED`/`INVALIDATED_BY_MOVE` per data-model.md StaticToken lifecycle) in core/src/main/java/jenkins/security/serviceaccounts/StaticToken.java
- [X] T009 [P] Create `TrustRule` as a persisted Describable with `@DataBoundConstructor`/`@DataBoundSetter` for data-model.md `TrustRule.name`, `TrustRule.providers`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.limitTo`, `TrustRule.lifetimeMinutes` (default 60) and `TrustRule.revision` (fields and accessors only; validation in T074, matching in T077) in core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java
- [X] T010 [P] Create `ChangeLogEntry` (`time`, `userId`, `action` enum `CREATED/SCOPE_CHANGED/RULE_ADDED/RULE_CHANGED/RULE_DELETED/RULES_REORDERED/TOKEN_CREATED/TOKEN_REVOKED/DISABLED/ENABLED/DELETED/IMPORTED`, plain-text `summary`) as the element type of data-model.md `ServiceAccount.changeLog` in core/src/main/java/jenkins/security/serviceaccounts/ChangeLogEntry.java
- [X] T011 Create `ServiceAccount` with data-model.md `ServiceAccount.name`, `ServiceAccount.id` (derived), `ServiceAccount.generation`, `ServiceAccount.enabled`, `ServiceAccount.enabledSince`, `ServiceAccount.scope`, `ServiceAccount.rules`, `ServiceAccount.staticTokens`, `ServiceAccount.createdBy` / `ServiceAccount.createdAt`, `ServiceAccount.version`, `ServiceAccount.changeLog` (capped as defined there), transient `owningFolder`/`movedAt`, and a `validate()` implementing the data-model.md ServiceAccount "Validation (on every save path)" list (no global permission, grant folders exist and are folders, root not grantable, rule `limitTo` flagged when exceeding scope) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java (depends on T006–T010)
- [X] T012 Create `ServiceAccountStore`: folder detection `isFolder(Item)` = `AbstractItem` && `DirectlyModifiableTopLevelItemGroup` (research R2); XStream aliases; `load(folder)`, `loadAll()`, `save(account)` (atomic `XmlFile`), `delete(account)` (removes `service-accounts/<name>/` recursively) using the layout `<folder rootDir>/service-accounts/<name>/{config,usage,history}.xml` (research R3) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java
- [X] T013 Create `ServiceAccountRegistry` (`@Extension`): immutable `AccountState` snapshot per data-model.md "ServiceAccountRegistry snapshot", indexes `byId` (keys via `User.idStrategy().keyFor`) and `byGeneration`, static-token hash index, copy-on-write `update(...)`/`remove(...)` swapped atomically, lock-free reads, `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` loading all folders when `ServiceAccounts.isEnabled()` (research R4) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java
- [X] T014 Create `ServiceAccountItemListener` implementing FR-009: `onLocationChanged` rewrites data-model.md `Grant.folder` in every account (scope and rule `limitTo`) that names the old path (including descendants), saves them, sets transient `movedAt` on accounts owned by the moved folder and refreshes the registry; `onDeleted` drops owned accounts from the registry and removes grants naming the deleted folder in other accounts, in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountItemListener.java
- [X] T015 Add public static API `isServiceAccount(Authentication)` and `isServiceAccountId(String)` (per `User.idStrategy()`, via the registry) to core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java
- [X] T016 [P] Create public `ServiceAccountMetrics` (`@Extension`) per data-model.md `ServiceAccountMetrics` (`LongAdder` counters, read-only getters `getExchangeCount(providerId, result)`, `getAuthenticationCount(TokenType)`, `getActiveAccountCount()` per contracts/java-api.md) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountMetrics.java

### Scoped authorization

- [X] T017 Create public `ServiceAccountAuthentication` (`final`, extends `AbstractAuthenticationToken`) per data-model.md `ServiceAccountAuthentication` (no authorities, `getCredentials()` = `null`, `TokenType` enum `STATIC`/`EXCHANGED`, effective scope, nullable `ExchangeAttribution`, static token name, `isAllowed(Item, Permission)`) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java
- [X] T018 [P] Create public extension point `ScopeInheritanceBlocker` (`boolean blocksInheritance(AbstractItem)`, Javadoc per contracts/java-api.md) in core/src/main/java/jenkins/security/serviceaccounts/ScopeInheritanceBlocker.java
- [X] T019 Create `ScopedACL.decorate(ACL base, AccessControlled target)` implementing the "Authorization semantics" table of contracts/token-formats.md and research R5 (root: Overall/Read only, no implication; granted folder and descendants via `Permission.impliedBy`, stopping below items reported by `ScopeInheritanceBlocker`; strict ancestors: Item/Read only; views in granted folders: View/Read; everything else denied; never consults the authorization strategy; delegates unchanged for other authentications) in core/src/main/java/jenkins/security/serviceaccounts/ScopedACL.java
- [X] T020 Wrap the ACL returned by `getACL()` with `ScopedACL.decorate(…, this)` in core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Job.java, core/src/main/java/hudson/model/View.java, core/src/main/java/hudson/model/Node.java, core/src/main/java/hudson/model/User.java, core/src/main/java/hudson/slaves/Cloud.java, core/src/main/java/jenkins/model/IComputer.java and core/src/main/java/jenkins/model/Jenkins.java (no signature changes)

### Keeping service accounts out of the user model (FR-002, FR-003)

- [X] T021 Change `User.get2(Authentication)`/`User.current()` to return `null` for a `ServiceAccountAuthentication`, make `User.getById(id, true)` return `null` and `User.getOrCreateByIdOrFullName` throw `IllegalArgumentException` (documented in Javadoc) for service-account ids, per contracts/java-api.md "Behavioural changes", in core/src/main/java/hudson/model/User.java
- [X] T022 Create `ServiceAccountLoginGuard` (rejects realm authentication whose user name is a service-account id, research R13) and call it from core/src/main/java/hudson/security/AuthenticationProcessingFilter2.java, core/src/main/java/jenkins/security/BasicHeaderRealPasswordAuthenticator.java and the `AuthenticationManager` built in core/src/main/java/hudson/security/SecurityRealm.java; guard class in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountLoginGuard.java

### Foundational tests

- [X] T023 [P] Unit test `ScopedACL` decisions (root, granted folder, descendants, implied permissions, ancestors Item/Read only, views, nodes/clouds/users denied, blocker stops inheritance, non-SA delegation unchanged) in core/src/test/java/jenkins/security/serviceaccounts/ScopedACLTest.java
- [X] T024 [P] Unit test model validation and XML round trip of `ServiceAccount`, `Grant`, `TrustRule`, `StaticToken` (global permission refused, `scope[0]` must be the owning folder, bounds from data-model.md `ServiceAccount.scope`/`ServiceAccount.rules`/`ServiceAccount.staticTokens`) in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountModelTest.java
- [X] T025 [P] Functional test FR-002/FR-003 edge cases: form login and Basic with a service-account id and any password refused, `User.getById(id, true)` returns `null`, collisions under case-insensitive `IdStrategy` detected, in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLoginGuardTest.java
- [X] T026 [P] Functional test that a `MockAuthorizationStrategy` granting `authenticated`/`anonymous` everything leaks nothing to a `ServiceAccountAuthentication` through core ACL paths (risk table in plan.md) in test/src/test/java/jenkins/security/serviceaccounts/ScopedAclNoLeakTest.java
- [X] T027 [P] Functional test folder rename, move and delete: owned accounts follow (id changes), grants in other accounts follow or are removed, registry consistent after reload (FR-009) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountFolderLifecycleTest.java

**Checkpoint**: Foundation ready — accounts can be persisted and loaded, scoped ACLs answer for service-account
authentications, and service-account ids cannot be users

---

## Phase 3: User Story 1 - Create a narrowly scoped deploy bot without an admin ticket (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates `team-payments/deployer` with item permissions on its own folder, generates a
static token (shown once, ≤ 90 days), and uses it via Basic/Bearer over the remote API, build triggers and CLI,
strictly within scope.

**Independent Test**: As a non-admin with Item/Configure on `team-payments`, create the account and a token; the
token starts `team-payments/deploy-prod` (201), reads it (200), cannot configure it (403), cannot see other folders
(404) or `/manage/` (403); CLI over HTTP/WebSocket works; build cause names the account (quickstart.md steps 3–5).

### Tests for User Story 1

- [X] T028 [P] [US1] Unit test static token generation/parsing/hashing (format and regex from contracts/token-formats.md, SHA-256 hash version `11`, constant-time compare, expiry bounds) in core/src/test/java/jenkins/security/serviceaccounts/StaticTokensTest.java
- [X] T029 [P] [US1] Functional test acceptance scenarios 1, 2, 3 and 5 of Story 1 (listed on tab, not a user / not in matrix, Basic and Bearer start a build, configure → 403, out-of-scope item → 404 and not listed in `/api/json`, `/manage/` → 403, token value never shown again) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountScopeTest.java
- [X] T030 [P] [US1] Functional test scenarios 4 and 6 of Story 1 plus FR-001 (anonymous with Item/Configure refused) and FR-008 (a service-account token with Item/Configure on its folder gets 403 on every mutating `…/service-accounts/…` endpoint) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountManagementPermissionsTest.java
- [X] T031 [P] [US1] Functional test CLI over HTTP and WebSocket with `-auth <account id>:<static token>` (FR-028) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCliTest.java
- [X] T032 [P] [US1] Functional test `ServiceAccountCause` for static tokens (description text, escaping, `ServiceAccounts.authenticationFor(Run)` = snapshot ∩ current scope, empty when disabled/deleted; FR-032) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCauseTest.java
- [X] T033 [P] [US1] Front-end unit test of the show-once token dialog (renders value, copy button, value removed from DOM on close) in src/test/js/service-accounts-token-dialog.test.js

### Implementation for User Story 1

- [X] T034 [US1] Extract the API-token SHA-256 hashing helper used by `ApiTokenStore` into a `public static` `@Restricted(NoExternalUse.class)` method (no behaviour change for user API tokens) in core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java
- [X] T035 [US1] Create `StaticTokens` (generate `jenkins_sat_<generation>_<secret>` per contracts/token-formats.md using data-model.md `ServiceAccount.generation`; hash into data-model.md `StaticToken.value`; enforce data-model.md `StaticToken.expirationDate` and `StaticToken.name` and the `ServiceAccount.staticTokens` bound; verify a presented value via the registry index: account exists with that generation, enabled, not expired, data-model.md `StaticToken.issuedForId` equals current id) in core/src/main/java/jenkins/security/serviceaccounts/StaticTokens.java
- [X] T036 [P] [US1] Create `ServiceAccountUserDetails` (user name = account id, no authorities) for `SecurityListener` events (FR-033) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountUserDetails.java
- [X] T037 [US1] Create `ServiceAccountTokenFilter` handling `Authorization: Bearer jenkins_sat_…` (request-scoped `SecurityContext`, no session; `401` + `WWW-Authenticate: Bearer realm="Jenkins", error="invalid_token"` and empty body on failure; other bearer values passed through; `SecurityListener.fireAuthenticated2`/`fireFailedToAuthenticate`; metrics; FINE-only failure reason) per contracts/token-formats.md, and insert it after `BasicHeaderProcessor` in `SecurityRealm.createFilterImpl`; files core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenFilter.java and core/src/main/java/hudson/security/SecurityRealm.java
- [X] T038 [US1] Create `ServiceAccountBasicHeaderAuthenticator` (`@Extension(ordinal = 200)`): when the Basic user name is a service-account id, accept only a valid token of that account, otherwise fail the request so the realm password is never tried (research R12) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountBasicHeaderAuthenticator.java
- [X] T039 [US1] Exempt requests authenticated by a service-account token from the CSRF crumb, with the same semantics as user API tokens, in core/src/main/java/jenkins/security/ApiCrumbExclusion.java
- [X] T040 [P] [US1] Create `ServiceAccountUsage` (in-memory `ConcurrentHashMap` authoritative between flushes) and `ServiceAccountUsageFlusher` (`AsyncPeriodicWork`, ≤ 1 flush/min, dirty accounts only, writes `usage.xml`) per data-model.md `ServiceAccountUsage` (FR-012) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountUsage.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountUsageFlusher.java
- [X] T041 [US1] Create public `ServiceAccountCause` per data-model.md `ServiceAccountCause` (getters per contracts/java-api.md, `getShortDescription()`, `getAuthentication()`), add `ServiceAccounts.authenticationFor(Run)`, and the escaped view core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly; class in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java
- [X] T042 [US1] Make `ParameterizedJobMixIn.getBuildCause` return a `ServiceAccountCause` instead of `UserIdCause` when the current authentication is a `ServiceAccountAuthentication` in core/src/main/java/jenkins/model/ParameterizedJobMixIn.java
- [X] T043 [US1] Create `ScopeCheck` and `ScopeCheckResult` per data-model.md `ScopeCheckResult` (`checkAddedPermissions(editor, oldScope, newScope)` for account saves; `checkEffectiveScope(editor, scope)` for rules and static tokens; uses `folder.hasPermission2`; rendered message per folder) implementing FR-006 in core/src/main/java/jenkins/security/serviceaccounts/ScopeCheck.java and core/src/main/java/jenkins/security/serviceaccounts/ScopeCheckResult.java
- [X] T044 [US1] Create `ServiceAccountsActionFactory` (`TransientActionFactory<AbstractItem>`, folders only, hidden when the flag is off) and `ServiceAccountsAction` (URL `service-accounts`; list for readers; `new`/`create` for owners; `checkName`; manage guard = Item/Configure on the folder, not anonymous, not a `ServiceAccountAuthentication`; creation validates data-model.md `ServiceAccount.name`, collision check against users and accounts per FR-003, sets data-model.md `ServiceAccount.generation`, `ServiceAccount.enabledSince`, `ServiceAccount.createdBy`/`ServiceAccount.createdAt`, runs `ScopeCheck`) in core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsActionFactory.java and core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsAction.java
- [X] T045 [US1] Create `AccountPage` (`account/<name>/`: index for readers; `configure`/`configSubmit` for owners editing the owning-folder grant; optimistic concurrency on data-model.md `ServiceAccount.version` with the "changed since you opened it" message; appends data-model.md `ServiceAccount.changeLog` entries and logs INFO who/what/when per FR-042; refreshes registry) in core/src/main/java/jenkins/security/serviceaccounts/ui/AccountPage.java
- [X] T046 [US1] Create `TokensPage` (`tokens/generate` `@POST` with `name` and `expiresInDays` → data-model.md `StaticToken.name`, `StaticToken.expirationDate`; `ScopeCheck.checkEffectiveScope` on the account's scope per FR-006; JSON `{"name","value","expiresAt"}` returned only in this response; change-log entry) in core/src/main/java/jenkins/security/serviceaccounts/ui/TokensPage.java
- [X] T047 [P] [US1] Create Jelly views and `.properties` for the folder tab list (name, id, status, scope summary, rule count, token status, last used per FR-043), create form, account page (scope, static-token metadata: name, created, expiry, last use — never the value), scope configure form (with "allows running code / reading files" notes) and token dialog container in core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsAction/index.jelly, core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsAction/new.jelly, core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/index.jelly, core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/configure.jelly and core/src/main/resources/jenkins/security/serviceaccounts/ui/TokensPage/index.jelly
- [X] T048 [P] [US1] Implement the permission grid for the owning-folder grant (checkboxes from `PermissionCatalog`, warning badges for dangerous permissions, no inline JS) in src/main/js/pages/service-accounts/scope-editor.js
- [X] T049 [P] [US1] Implement the generate-token dialog (crumbed POST to `tokens/generate`, show value once with copy button, clear on close) in src/main/js/pages/service-accounts/token-dialog.js

**Checkpoint**: User Story 1 is fully functional — the MVP (self-service scoped bot with static token)

---

## Phase 4: User Story 2 - Reach a shared folder owned by another team (Priority: P1)

**Goal**: Add grants on other folders through a folder picker, allowed only for permissions the editor holds there.

**Independent Test**: Dana with Item/Configure on `team-payments` and Item/Read + Item/Build on
`platform/shared-deploy` adds that folder; the token starts `platform/shared-deploy/k8s-rollout` but cannot configure
it; granting Item/Configure there is refused naming the folder (quickstart.md step 6).

### Tests for User Story 2

- [X] T050 [US2] Add Story 2 scenarios 1–3 to the functional test (multi-folder grant works, refusal names folder + missing permissions, picker lists only visible folders, ancestor `platform/` reachable with Item/Read only and siblings hidden) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountScopeTest.java
- [X] T051 [P] [US2] Front-end unit test for adding/removing grant rows and the folder picker query in src/test/js/service-accounts-scope-editor.test.js

### Implementation for User Story 2

- [X] T052 [P] [US2] Create `FolderPicker` (`folder-picker?q=`: JSON list of folders (research R2) the current user has Item/Read on, max 50, excludes the root) in core/src/main/java/jenkins/security/serviceaccounts/ui/FolderPicker.java
- [X] T053 [US2] Extend `configSubmit` to accept additional grants: data-model.md `ServiceAccount.scope` (bound, unique folders, `scope[0]` fixed to the owning folder), data-model.md `Grant.folder` (must resolve to a folder, not the root) and `Grant.permissions` (catalog only); per-folder diff of added permissions passed to `ScopeCheck` in core/src/main/java/jenkins/security/serviceaccounts/ui/AccountPage.java
- [X] T054 [P] [US2] Add "Add folder" rows and the picker mount point to core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/configure.jelly
- [X] T055 [US2] Implement add/remove grant rows and the folder picker (fetch `folder-picker?q=`) in src/main/js/pages/service-accounts/scope-editor.js

**Checkpoint**: User Stories 1 and 2 work independently; bots can be migrated with multi-folder scopes

---

## Phase 5: User Story 10 - Administrator registers identity providers and oversees accounts (Priority: P1)

**Goal**: Administrators register GitHub Actions / GitLab providers (presets and custom), keys are fetched and
refreshed, the controller maximum lifetime is set, all exchanged tokens can be invalidated, and all accounts are
listed under *Manage Jenkins » Service Accounts*.

**Independent Test**: Add each preset and a custom issuer against the fake issuer; keys are fetched on save and
refreshed; an unreachable or issuer-mismatched discovery document blocks save with a clear error; a refresh failure
shows the administrative monitor; all accounts are listed (Story 10 scenario 2; scenarios 1, 3 and 4 are exercised
in T068 and T098 once exchange exists).

### Tests for User Story 10

- [X] T056 [P] [US10] Create the in-process fake OIDC issuer (test `UnprotectedRootAction` serving `/.well-known/openid-configuration` and JWKS with generated RSA and EC P-256 keys, key rotation, ability to mint GitHub- and GitLab-shaped ID tokens with arbitrary claims/alg/kid, failure injection) in test/src/test/java/jenkins/security/serviceaccounts/FakeOidcIssuer.java
- [X] T057 [P] [US10] Unit test JWKS parsing and strict JSON (RSA/EC P-256/P-384 keys, unsupported `kty`/curves ignored, duplicate keys rejected) in core/src/test/java/jenkins/security/serviceaccounts/oidc/JwksTest.java
- [X] T058 [P] [US10] Functional test providers: presets, custom issuer, save fetches discovery + JWKS, issuer mismatch / unreachable / non-https refused, hourly refresh keeps last good keys on failure and raises `ProviderKeyRefreshMonitor`, unknown-`kid` refresh ≤ 1/min, max lifetime range, admin list shows all accounts, non-admins refused, in test/src/test/java/jenkins/security/serviceaccounts/WorkloadIdentityConfigurationTest.java

### Implementation for User Story 10

- [X] T059 [P] [US10] Create `ProviderType` enum `GITHUB_ACTIONS`, `GITLAB_CI` (display names; normalization added in T072) as the type of data-model.md `WorkloadIdentityProvider.type` in core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java
- [X] T060 [P] [US10] Create `StrictJson` (wrapper over `net.sf.json` rejecting duplicate keys, non-object roots and wrong claim types; size cap) per research R8 in core/src/main/java/jenkins/security/serviceaccounts/oidc/StrictJson.java
- [X] T061 [US10] Create `Jwks` (parse JWKS into `kid → (PublicKey, alg)` via `KeyFactory` with `RSAPublicKeySpec`/`ECPublicKeySpec` for P-256/P-384; allowed algs per research R8) in core/src/main/java/jenkins/security/serviceaccounts/oidc/Jwks.java
- [X] T062 [US10] Create `WorkloadIdentityProvider` (Describable, `@DataBoundConstructor`) with data-model.md `WorkloadIdentityProvider.id`, `WorkloadIdentityProvider.displayName`, `WorkloadIdentityProvider.issuer`, `WorkloadIdentityProvider.type`, and preset factory methods for GitHub Actions and GitLab.com in core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java
- [X] T063 [US10] Create `ProviderKeyCache` (per-provider states `NEVER_FETCHED → OK ⇄ STALE`, `FAILED_NO_KEYS` per data-model.md ProviderKeyCache; discovery fetch with exact issuer check, https `jwks_uri`; `ProxyConfiguration.newHttpClient()`, 10 s timeouts, 512 KiB cap; unknown-`kid` refresh at most once per minute per provider with a single in-flight `CompletableFuture`, waiters ≤ 10 s; restricted `allowInsecureIssuersForTesting` property) per research R9 in core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderKeyCache.java
- [X] T064 [P] [US10] Create `ProviderKeyRefresher` (`AsyncPeriodicWork`, hourly, plus background fetch at startup) in core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderKeyRefresher.java
- [X] T065 [P] [US10] Create `ProviderKeyRefreshMonitor` (`AdministrativeMonitor`, active while any provider's last refresh failed, links to the providers section) and its view core/src/main/resources/jenkins/security/serviceaccounts/oidc/ProviderKeyRefreshMonitor/message.jelly; class in core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderKeyRefreshMonitor.java
- [X] T066 [US10] Create `WorkloadIdentityConfiguration` (`GlobalConfiguration`, `GlobalConfigurationCategory.Security`, `@Symbol("workloadIdentity")`) with data-model.md `WorkloadIdentityConfiguration.providers` (unique `WorkloadIdentityProvider.id` and `WorkloadIdentityProvider.issuer`), `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`, `WorkloadIdentityConfiguration.invalidatedBefore`; `configure` fetches keys synchronously and throws `FormException` on failure (FR-014); CasC load failures non-fatal (contracts/casc-schema.md); `@POST doInvalidateAll` (Administer) sets `invalidatedBefore = now`; Administer required everywhere, in core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration.java
- [X] T067 [P] [US10] Create the providers section view (list, "Add GitHub Actions" / "Add GitLab.com" presets, custom issuer form, max lifetime field, "Invalidate all exchanged tokens" button with confirmation dialog) in core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration/config.jelly and core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider/config.jelly
- [X] T068 [US10] Create `ServiceAccountsManagementLink` (`ManagementLink`, category `SECURITY`, Administer; lists every account with folder, id, status, scope, rules, last use and `ServiceAccountMetrics` counters; links to each `AccountPage`, where administrators act as owners per FR-039) and its view core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink/index.jelly; class in core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java

**Checkpoint**: Providers can be registered and keys are available; administrators can see all accounts

---

## Phase 6: User Story 3 - Keyless access from GitHub Actions (Priority: P1)

**Goal**: A pipeline posts its OIDC ID token to `POST /service-accounts/exchange`, receives a short-lived
`jenkins_xt_…` token bound to the matched rule and run, and starts jobs within the rule's effective scope; builds
show the provider attribution.

**Independent Test**: With the fake issuer registered as a GitHub Actions provider and a rule for
`brightline/payments-api`/`main`/`push`, exchange a valid ID token → 200 `{token, expires_at, account, rule}`; use
it as Bearer and as Basic password to start a job; build cause shows account, provider, repository, branch, workflow,
run; every verification failure in contracts/exchange-endpoint.md returns the specified status/category; the same ID
token can be exchanged twice.

### Tests for User Story 3

- [X] T069 [P] [US3] Unit test JWS verification negative corpus and known answers (`alg: none`, `HS256`, alg/kty mismatch, wrong curve, missing `kid`, `crit` header, bad signature, PS256/RS256/ES256/ES384 valid) in core/src/test/java/jenkins/security/serviceaccounts/oidc/JwsVerifierTest.java
- [X] T070 [P] [US3] Unit tests for glob matching, claim normalization (GitHub and GitLab fixtures incl. tags, PR events, `workflow_ref`/`ci_config_ref_uri` paths, run ids), rule matching order and per-rule reasons, and exchanged-token codec (HMAC tamper, prefix, regex from contracts/token-formats.md, ≤ 4 KiB) in core/src/test/java/jenkins/security/serviceaccounts/exchange/GlobPatternTest.java, core/src/test/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizationTest.java, core/src/test/java/jenkins/security/serviceaccounts/exchange/RuleMatcherTest.java and core/src/test/java/jenkins/security/serviceaccounts/ExchangedTokenCodecTest.java
- [X] T071 [P] [US3] Functional test Story 3 scenarios 1–5 and Story 10 scenarios 1 and 3 (no providers → `issuer_not_registered`; no root URL → `root_url_not_configured`), every error row of contracts/exchange-endpoint.md, ambient session/`Authorization` ignored, no crumb needed, `405` for GET, response headers, unknown account → same `403` body as no match, in test/src/test/java/jenkins/security/serviceaccounts/TokenExchangeTest.java

### Implementation for User Story 3

- [X] T072 [P] [US3] Create `NormalizedClaims` per data-model.md `NormalizedClaims` and add per-type normalization (FR-020, research R10, GitHub and GitLab, PR-event mapping to `pull_request`) to `ProviderType` in core/src/main/java/jenkins/security/serviceaccounts/oidc/NormalizedClaims.java and core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java
- [X] T073 [P] [US3] Create `GlobPattern` per data-model.md `GlobPattern` (compiled once; `*`/`**`; optional case-insensitive; max length) in core/src/main/java/jenkins/security/serviceaccounts/exchange/GlobPattern.java
- [X] T074 [US3] Add rule validation to `TrustRule` used by UI and CasC: data-model.md `TrustRule.name` (required, length, unique within account), `TrustRule.providers` (≥ 1; unknown ids kept but flagged), `TrustRule.repository` (required, owner/namespace literal), `TrustRule.branch`/`TrustRule.environment`/`TrustRule.event`/`TrustRule.workflow` (valid globs), `TrustRule.lifetimeMinutes` (range against `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`), regeneration of `TrustRule.revision` when any field changes but not on reorder; enforce data-model.md `ServiceAccount.rules` bound in core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java
- [X] T075 [US3] Create `JwsVerifier` (compact JWS only, allow-listed asymmetric algs bound to the JWK key type, `Signature` with ECDSA P1363, refuses `none`/`HS*`/`crit`/missing `kid`) per research R8 in core/src/main/java/jenkins/security/serviceaccounts/oidc/JwsVerifier.java
- [X] T076 [US3] Create `IdTokenVerifier` (steps 2–7 of the normative processing order in contracts/exchange-endpoint.md: root URL configured, untrusted `iss` → registered provider by exact issuer without contacting unregistered issuers, `kid` lookup with rate-limited refresh via `ProviderKeyCache`, signature, `exp`/`nbf`/`iat` with 60 s skew, `aud` string/array containing root URL with trailing `/` normalized, normalization; returns typed failure categories) in core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java
- [X] T077 [US3] Create `RuleMatcher` and `RuleEvaluation` (first rule in order whose `providers` contains the registered provider id and whose non-empty conditions all match; repository case-insensitive; per-rule reasons such as `Branch: expected "main", got "feature/x"`; PR guard hook left for T087) per data-model.md TrustRule "Matching" in core/src/main/java/jenkins/security/serviceaccounts/exchange/RuleMatcher.java and core/src/main/java/jenkins/security/serviceaccounts/exchange/RuleEvaluation.java
- [X] T078 [US3] Create `ExchangedTokenCodec` (key `HMACConfidentialKey(ServiceAccounts.class, "exchangedTokenKey", 32)`, HmacSHA256; encode payload claims of data-model.md `ExchangedToken` with `exp = iat + min(TrustRule.lifetimeMinutes, WorkloadIdentityConfiguration.maxTokenLifetimeMinutes)`; decode with constant-time MAC check; acceptance: account `acc` exists with `gen`, enabled, rule `rule` exists with `rrev`, `now < exp`; remaining FR-030 checks added in T095) in core/src/main/java/jenkins/security/serviceaccounts/ExchangedTokenCodec.java
- [X] T079 [US3] Create `TokenExchangeService` implementing the 10-step processing order of contracts/exchange-endpoint.md (unknown/disabled account → identical `403 no_matching_rule`; issue a fresh token per request bound to rule revision and run; no persistent writes on the request thread; record `lastExchange` in `ServiceAccountUsage`; exchange metrics by provider × result; FINE log of failures; history recording through a no-op `ExchangeRecorder` hook filled in T110) in core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchangeService.java
- [X] T080 [US3] Create `ServiceAccountsRootAction` (`UnprotectedRootAction`, URL `service-accounts`, `@POST doExchange` running as `ACL.as2(Jenkins.ANONYMOUS2)`, 16 KiB JSON body, `400 invalid_request`, response headers and JSON shapes per contracts/exchange-endpoint.md, `404` when the flag is off) and `ExchangeCrumbExclusion` (exactly `/service-accounts/exchange`) in core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountsRootAction.java and core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeCrumbExclusion.java
- [X] T081 [US3] Skip header authentication for the exact exchange path in core/src/main/java/jenkins/security/BasicHeaderProcessor.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenFilter.java (research R11)
- [X] T082 [US3] Accept `jenkins_xt_…` exchanged tokens as Bearer and as Basic password (user name = account id), producing a `ServiceAccountAuthentication` of type `EXCHANGED` with `ExchangeAttribution`, in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenFilter.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountBasicHeaderAuthenticator.java
- [X] T083 [US3] Record provider, repository, branch, workflow, run id and rule in `ServiceAccountCause` for exchanged tokens and render them escaped in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java and core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly
- [X] T084 [US3] Create `RulesPage` (`rules/new`, `rules/<rule>/configure`, `rules/submit`, `rules/reorder` with `version`, `rules/<rule>/doDelete`, `checkRepository`, `checkGlob`; owner guard as in T044; `ScopeCheck.checkEffectiveScope` on the rule's effective scope per FR-006; change-log + INFO log; registry refresh) in core/src/main/java/jenkins/security/serviceaccounts/ui/RulesPage.java
- [X] T085 [P] [US3] Create rule list and rule editor views (providers multi-select, Repository, Branch, Environment, Event, Workflow, lifetime; reorder controls) in core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/index.jelly and core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/configure.jelly, and show rules on core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/index.jelly

**Checkpoint**: Keyless exchange works end to end for push pipelines

---

## Phase 7: User Story 4 - Pull requests can never use a rule written for branches (Priority: P1)

**Goal**: Pull-request runs match only rules whose Event explicitly names `pull_request`; PR rules can narrow scope
with *Limit to* and a shorter lifetime.

**Independent Test**: With a `main`/push rule and a PR rule limited to `team-payments/pr-checks` (30 min), a PR run
targeting `main` gets a token only through the PR rule with the narrowed scope; triggering `deploy-prod` with it
fails; deleting the PR rule yields `403 no_matching_rule` (quickstart.md step 10).

### Tests for User Story 4

- [X] T086 [P] [US4] Functional test Story 4 scenarios 1–4 (rule without Event never matches PRs, `*`/`pull*` patterns never match PRs, GitLab `merge_request_event`/`external_pull_request_event` and GitHub `pull_request_target` treated as PRs, concurrent push + PR exchanges each carry their own scope and attribution, *Limit to* enforced) in test/src/test/java/jenkins/security/serviceaccounts/PullRequestGuardTest.java

### Implementation for User Story 4

- [X] T087 [US4] Implement the PR guard (FR-021: when normalized Event is `pull_request`, data-model.md `TrustRule.event` must be non-empty, match, and literally contain `pull_request`; reason "Event: pull-request runs require an explicit pull_request condition") and add its unit cases in core/src/main/java/jenkins/security/serviceaccounts/exchange/RuleMatcher.java and core/src/test/java/jenkins/security/serviceaccounts/exchange/RuleMatcherTest.java
- [X] T088 [US4] Apply data-model.md `TrustRule.limitTo` (FR-018: must be a subset of `ServiceAccount.scope`; effective scope at issue = `limitTo ∩ scope`, or the full scope when unset) when issuing in core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchangeService.java
- [X] T089 [US4] Accept and validate *Limit to* grants (each a data-model.md `Grant.folder`/`Grant.permissions` within the account scope) in rule submission and include them in the FR-006 effective-scope check in core/src/main/java/jenkins/security/serviceaccounts/ui/RulesPage.java
- [X] T090 [P] [US4] Add the *Limit to* editor (grant subset rows) to core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/configure.jelly
- [X] T091 [P] [US4] Warn in the rule editor when an Event pattern would match `pull_request` only through wildcards, and when a rule without Event will never serve PRs, in src/main/js/pages/service-accounts/rule-editor.js

**Checkpoint**: PR runs can never obtain a token through a branch rule (SC-003)

---

## Phase 8: User Story 5 - Turn a bot off or narrow it, effective immediately (Priority: P1)

**Goal**: Disable/enable/delete accounts and revoke static tokens; every scope narrowing, rule edit/deletion,
folder move, re-creation and administrator invalidation takes effect on the very next request.

**Independent Test**: Issue static and exchanged tokens, then disable, re-enable, narrow scope, edit/delete the rule,
delete and recreate the account, move the folder, invalidate all; verify each token is refused or narrowed on the
next request (quickstart.md step 11).

### Tests for User Story 5

- [X] T092 [P] [US5] Functional test Story 5 scenarios 1–6, Story 10 scenario 4 (invalidate all), folder move invalidation (FR-009), and that new exchanges for a disabled account are refused, in test/src/test/java/jenkins/security/serviceaccounts/RevocationTest.java

### Implementation for User Story 5

- [X] T093 [US5] Add `@POST` `disable`, `enable` (sets data-model.md `ServiceAccount.enabledSince` = now) and `doDelete` (removes directory, registry entry) with owner guard, change-log entries and INFO logs to core/src/main/java/jenkins/security/serviceaccounts/ui/AccountPage.java
- [X] T094 [US5] Add `@POST tokens/<uuid>/revoke` (removes the data-model.md `StaticToken.uuid` entry and its hash from the registry index) to core/src/main/java/jenkins/security/serviceaccounts/ui/TokensPage.java
- [X] T095 [US5] Complete the exchanged-token acceptance check of data-model.md `ExchangedToken` ("Acceptance check": `iat ≥ ServiceAccount.enabledSince`, `iat ≥ movedAt`, `iat ≥ WorkloadIdentityConfiguration.invalidatedBefore`, `now − iat ≤ WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`) in core/src/main/java/jenkins/security/serviceaccounts/ExchangedTokenCodec.java
- [X] T096 [US5] Compute the effective scope per request from the registry snapshot (FR-030: static = current `ServiceAccount.scope`; exchanged = token scope ∩ current scope ∩ current rule `TrustRule.limitTo`) when building `ServiceAccountAuthentication` in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenFilter.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountBasicHeaderAuthenticator.java
- [X] T097 [P] [US5] Add disable/enable buttons, delete confirmation dialog, revoke buttons, and the `INVALIDATED_BY_MOVE`/`EXPIRED` token status display to core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/index.jelly
- [X] T098 [US5] Verify the "Invalidate all exchanged tokens" action from T066 and disable/enable reload the registry/configuration in memory without file reads on the request path (adjust `WorkloadIdentityConfiguration` caching if needed) in core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration.java

**Checkpoint**: All P1 stories complete — candidate for enabling the feature flag by default (T139)

---

## Phase 9: User Story 6 - One rule for repositories mirrored on GitHub and GitLab (Priority: P2)

**Goal**: One rule lists several providers; the editor shows how the repository is written on each; unlisted or
unregistered providers never match.

**Independent Test**: Register GitHub Actions (fake), a self-hosted GitLab (fake) and GitLab.com (fake); one rule
listing the first two matches from both; GitLab.com with the same path is refused; unregistering a provider makes
the rule stop matching and the editor flags it.

### Tests for User Story 6

- [X] T099 [P] [US6] Functional test Story 6 scenarios 1–3 (two fake issuers of different types plus a third registered but unlisted) in test/src/test/java/jenkins/security/serviceaccounts/MultiProviderRuleTest.java
- [X] T100 [P] [US6] Front-end unit test of per-provider repository hints in src/test/js/service-accounts-rule-editor.test.js

### Implementation for User Story 6

- [X] T101 [P] [US6] Add `repositoryHint()` (GitHub `owner/repo`, GitLab `group/subgroup/project`) to core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java
- [X] T102 [US6] Expose registered providers with type and hint to the rule editor, and flag rules listing unknown data-model.md `TrustRule.providers` ids (never match, per Story 6 #3) on the rule list and account page in core/src/main/java/jenkins/security/serviceaccounts/ui/RulesPage.java
- [X] T103 [P] [US6] Show the provider-missing flag and repository hint placeholders in core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/configure.jelly and core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/index.jelly
- [X] T104 [US6] Render "how Repository is written" next to the field for each selected provider (FR-017) in src/main/js/pages/service-accounts/rule-editor.js

**Checkpoint**: Mirrored repositories need one rule; foreign platforms cannot reuse the path

---

## Phase 10: User Story 7 - Self-service debugging of a failed exchange (Priority: P2)

**Goal**: Folder readers see an exchange history (relevant 200 / other 50 / unverified counters) with per-rule
reasons and masked claims, and can re-test entries or full ID tokens in a rule tester that never issues tokens.

**Independent Test**: As a reader, cause failures (wrong branch, wrong audience, expired); each appears with a
precise reason; re-test from history and from a pasted ID token; nothing visible contains a signature or Jenkins
token; flooding from unrelated repositories does not push out relevant entries (quickstart.md step 12).

### Tests for User Story 7

- [X] T105 [P] [US7] Functional test Story 7 scenarios 1, 4 and 5 (entries with reasons, normalized and raw claims, no signature/compact JWT/issued token stored anywhere, e-mail masked, `<script>` claims escaped, flood from other repositories lands in `other`) in test/src/test/java/jenkins/security/serviceaccounts/ExchangeHistoryTest.java
- [X] T106 [P] [US7] Functional test Story 7 scenarios 2 and 3 (history entry and full ID token re-evaluation, no token issued, no history write, Item/Read suffices, 10/min/user rate limit) in test/src/test/java/jenkins/security/serviceaccounts/RuleTesterTest.java
- [X] T107 [P] [US7] Unit test claim masking (`user_email`, `actor_email`, keys ending in `email` with e-mail-shaped values) in core/src/test/java/jenkins/security/serviceaccounts/exchange/ClaimMaskingTest.java

### Implementation for User Story 7

- [X] T108 [P] [US7] Create `ClaimMasking` (masking at storage time per research R16) in core/src/main/java/jenkins/security/serviceaccounts/exchange/ClaimMasking.java
- [X] T109 [P] [US7] Create `ExchangeHistoryEntry` and `ExchangeHistory` per data-model.md `ExchangeHistory` (`ExchangeHistory.relevant`, `ExchangeHistory.other`, `ExchangeHistory.unverifiedCounts`) and `ExchangeHistoryEntry` fields (never the signature, compact JWT or issued token; lock-free append with trim) in core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryEntry.java and core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistory.java
- [X] T110 [US7] Create `ExchangeHistoryWriter` (debounced `history.xml` writes ≤ every 5 s per account via `Timer.get()`, load on startup, never blocks or fails an exchange per FR-038) and plug it into the `ExchangeRecorder` hook of `TokenExchangeService` (relevant vs other classification by rule `TrustRule.repository` globs; unknown accounts not stored) in core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryWriter.java and core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchangeService.java
- [X] T111 [US7] Create `HistoryPage` (`history/`, readers; relevant/other tabs, unverified counters, entry detail with per-rule reasons, normalized claims, raw header/payload) and views core/src/main/resources/jenkins/security/serviceaccounts/ui/HistoryPage/index.jelly and core/src/main/resources/jenkins/security/serviceaccounts/ui/HistoryPage/entry.jelly (claims via text nodes in `<pre>`); class in core/src/main/java/jenkins/security/serviceaccounts/ui/HistoryPage.java
- [X] T112 [US7] Create `RuleTesterPage` (`rule-tester/`, `@POST test` taking `{"id_token"}` → `IdTokenVerifier` + `RuleMatcher` without issuance or history write, or `{"history_entry"}` → re-evaluate recorded normalized claims against current rules; JSON shape per contracts/http-ui-routes.md; 10/min/user limit) and view core/src/main/resources/jenkins/security/serviceaccounts/ui/RuleTesterPage/index.jelly; class in core/src/main/java/jenkins/security/serviceaccounts/ui/RuleTesterPage.java
- [X] T113 [P] [US7] Implement the rule tester client (paste token or load entry, render per-rule results as text) in src/main/js/pages/service-accounts/rule-tester.js with a unit test in src/test/js/service-accounts-rule-tester.test.js
- [X] T114 [US7] Show "active exchanged tokens" metadata (from recent `ISSUED` history entries: rule, run, expiry; never values) and history/rule-tester links on core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/index.jelly

**Checkpoint**: Readers can diagnose failed exchanges without administrators

---

## Phase 11: User Story 8 - Long release pipelines and controller restarts (Priority: P2)

**Goal**: Exchanged tokens with multi-hour lifetimes survive restarts; lowering the controller maximum takes effect
immediately; over-long rule lifetimes are flagged.

**Independent Test**: Exchange with a 12-hour rule, restart, reuse the token; lower the maximum to 4 h and use a
5-hour-old token → refused; the editor flags the rule (quickstart.md step 13).

### Tests for User Story 8

- [X] T115 [P] [US8] Functional test Story 8 scenarios 1–3 using `JenkinsSessionExtension` (token accepted after restart; HMAC key persisted in `secrets/`; lowered maximum refuses older tokens; rule lifetime clamped and flagged) in test/src/test/java/jenkins/security/serviceaccounts/ExchangedTokenRestartTest.java

### Implementation for User Story 8

- [X] T116 [US8] Clamp the issued lifetime to the current data-model.md `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes` when a rule's `TrustRule.lifetimeMinutes` exceeds it (tokens issued for the current maximum) in core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchangeService.java
- [X] T117 [US8] Flag rules whose `TrustRule.lifetimeMinutes` exceeds the current maximum in the rule editor and on the account page (warning, not a monitor) in core/src/main/java/jenkins/security/serviceaccounts/ui/RulesPage.java and core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/index.jelly
- [X] T118 [US8] Ensure the registry, providers' key cache and `WorkloadIdentityConfiguration` are loaded before the first exchanged-token check after startup (initializer ordering; tokens presented before keys are fetched still validate since only the HMAC key is needed) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java

**Checkpoint**: Long-running pipelines survive restarts

---

## Phase 12: User Story 9 - Matrix fan-out (Priority: P2)

**Goal**: 256 concurrent exchanges for one account within a minute all succeed, each attributed to its own run,
without waiting on storage writes.

**Independent Test**: 256 parallel exchanges from distinct fake runs; all `200`; distinct attribution on builds;
history still usable; p95 within SC-006.

### Tests for User Story 9

- [X] T119 [P] [US9] Functional load test: 256 concurrent exchanges for one account from distinct run ids, all succeed, each token starts a build with its own run attribution, no `XmlFile` write on request threads, history contains entries, p95 < 150 ms with cached keys, in test/src/test/java/jenkins/security/serviceaccounts/MatrixFanOutTest.java

### Implementation for User Story 9

- [X] T120 [US9] Remove contention on the exchange path found by T119 (no `synchronized` around issue; single shared `ProviderKeyCache` lookup; history append lock-free; usage update via `ConcurrentHashMap`) in core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchangeService.java and core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderKeyCache.java
- [X] T121 [P] [US9] Add a unit micro-benchmark-style test asserting verify + issue stays within a small CPU budget (target < 5 ms) in core/src/test/java/jenkins/security/serviceaccounts/exchange/TokenExchangeServiceTest.java

**Checkpoint**: Fan-out workflows are supported

---

## Phase 13: User Story 11 - Migrate an existing bot user (Priority: P3)

**Goal**: Administrators create a service account from an existing user, with a proposed scope limited to offered
item permissions the user holds in the chosen folder.

**Independent Test**: Import a bot user with Item/Read, Item/Build and Overall/Administer into a folder; the
proposal contains only Item/Read and Item/Build; Overall/Administer is listed "not carried over"; the old user still
works.

### Tests for User Story 11

- [X] T122 [P] [US11] Functional test Story 11 scenario 1 plus non-admin refusal and old user unchanged in test/src/test/java/jenkins/security/serviceaccounts/ImportFromUserTest.java

### Implementation for User Story 11

- [X] T123 [US11] Create `ImportFromUser` (proposal: for each `PermissionCatalog` permission, include if the user (`User.impersonate2`) holds it on the folder; list global permissions as "not carried over"; create the account with `createdBy` = `SYSTEM`-equivalent importer id, change-log action `IMPORTED`, structural validation via `ServiceAccount.validate()`) in core/src/main/java/jenkins/security/serviceaccounts/ImportFromUser.java
- [X] T124 [US11] Add `import` routes (pick user + folder → proposal → review → create; Administer only; `@POST`) to core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java
- [X] T125 [P] [US11] Create import views (pick, review, result page reminding to disable the old user) in core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink/import.jelly and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink/importResult.jelly

**Checkpoint**: All user stories are independently functional

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Configuration as code, hot-path and security hardening, documentation, quality gates, rollout

- [X] T126 Create `ServiceAccountsConfiguration` (`GlobalConfiguration` hidden from UI, `@Symbol("serviceAccounts")`) and `ServiceAccountSpec` (`folder`, `name`, `enabled`, `scope`, `rules`) reconciling per contracts/casc-schema.md "Semantics" (create/update, never delete; rule `TrustRule.revision` unchanged for identical rules; validation of `ServiceAccount.name`, `ServiceAccount.scope`, `Grant.folder`, `Grant.permissions`, `TrustRule.*` as in data-model.md; static tokens never imported/exported; export omits `version`, `generation`, revision, change log, history) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountSpec.java
- [X] T127 [P] Functional test CasC-equivalent round trip through the `@DataBoundSetter`s (YAML example of contracts/casc-schema.md as objects, re-apply idempotent, every rejection case listed there) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsConfigurationTest.java
- [X] T128 [P] Functional test SC-009/FR-031: 4,000 authenticated calls (static and exchanged) cause no `XmlFile` read or write (instrumented `XmlFile` listener/spy) in test/src/test/java/jenkins/security/serviceaccounts/HotPathNoIoTest.java
- [X] T129 [P] Functional security test of quickstart.md §3 negative checks (exchange negatives, login refusal, SA cannot manage SAs, claim escaping in history/tester/causes, no `jenkins_sat_`/`jenkins_xt_` strings anywhere under `JENKINS_HOME` after use) in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountSecurityNegativeTest.java
- [X] T130 [P] Add the inline help files for scope permissions (dangerous permissions, ancestor Item/Read), rule conditions (glob syntax, PR guard, GitLab MR has no Branch), token prefixes and regexes for secret scanners, in core/src/main/resources/jenkins/security/serviceaccounts/ui/AccountPage/help-scope.html, core/src/main/resources/jenkins/security/serviceaccounts/ui/RulesPage/help-conditions.html and core/src/main/resources/jenkins/security/serviceaccounts/ui/TokensPage/help-tokens.html
- [X] T131 [P] Add a warning on `ServiceAccountsManagementLink` when `ServiceAccountTokenFilter` was not installed by the security realm (detected at first request; plan.md risk table) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenFilter.java and core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink/index.jelly
- [X] T132 [P] Add SCSS for service-account pages (design-library variables only) in src/main/scss/pages/_service-accounts.scss and import it from src/main/scss/pages/_index.scss
- [X] T133 Review all new public types for `@since TODO` and all others for `@Restricted(NoExternalUse.class)`; verify no existing public signature changed (contracts/java-api.md) across core/src/main/java/jenkins/security/serviceaccounts/
- [X] T134 [P] Move any hard-coded user-facing strings into Messages.properties / view `.properties` (plan gate G7) under core/src/main/resources/jenkins/security/serviceaccounts/
- [X] T135 Run `mvn spotless:apply -pl core,test`, `mvn -pl core spotbugs:check`, `yarn lint` and fix findings in the files touched by this feature
- [X] T136 Run the automated validation of quickstart.md §1 (`mvn -pl core -am test …`, `mvn -pl test -am verify …`, `yarn test`) and fix failures
- [X] T137 Run the manual walkthrough of quickstart.md §2 on `hpi:run` and record any deviations in specs/001-service-accounts-keyless-access/quickstart.md
- [X] T138 Independent security review of `JwsVerifier`, `IdTokenVerifier`, `ExchangedTokenCodec` and `ScopedACL` against plan.md risk table before enabling by default (review notes in the PR; fixes in core/src/main/java/jenkins/security/serviceaccounts/)
- [X] T139 Flip the feature-flag default to `true` once all P1 stories pass (research R21) in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (extends the scope editor and `AccountPage.configSubmit`)
- **US10 (Phase 5)**: Depends on Foundational only (the management list links to `AccountPage` from US1 if present)
- **US3 (Phase 6)**: Depends on US10 (providers, key cache) and US1 (token filter, Basic authenticator, cause, owner guard)
- **US4 (Phase 7)**: Depends on US3
- **US5 (Phase 8)**: Depends on US1 (static-token revocation) and US3 (exchanged-token checks)
- **US6 (Phase 9)**: Depends on US3
- **US7 (Phase 10)**: Depends on US3
- **US8 (Phase 11)**: Depends on US3; T115 scenario 3 relies on T095 (US5)
- **US9 (Phase 12)**: Depends on US3; history assertions in T119 need US7
- **US11 (Phase 13)**: Depends on US1 and the management link from US10
- **Polish (Phase 14)**: Depends on all desired stories; T139 requires all P1 stories (US1, US2, US3, US4, US5, US10)

### User Story Dependency Graph

```text
Setup → Foundational ─┬─▶ US1 ─┬─▶ US2
                      │        ├─────────────┐
                      └─▶ US10 ┴─▶ US3 ─┬─▶ US4
                                        ├─▶ US5 (also needs US1)
                                        ├─▶ US6
                                        ├─▶ US7 ─▶ (US9 history checks)
                                        ├─▶ US8
                                        └─▶ US9
                       US1 + US10 ─▶ US11
All ─▶ Polish
```

### Within Each User Story

- Tests are written alongside or before implementation and must pass at the checkpoint
- Models/value types before services; services before Stapler endpoints; endpoints before Jelly/JS
- Story complete (checkpoint passes) before moving to the next priority when working sequentially

### Parallel Opportunities

- Setup: T003, T004, T005 in parallel after T001/T002
- Foundational: T006–T010 in parallel; T016 and T018 in parallel with the model work; tests T023–T027 in parallel once T011–T022 exist
- US1 and US10 can proceed in parallel after Foundational (different files)
- After US3: US4, US6, US7, US8, US9 can be staffed in parallel (watch shared files `RulesPage.java`, `TokenExchangeService.java`, `RuleMatcher.java`)
- US11 can run in parallel with US3+ once US1 and US10 are done

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit test static tokens in core/src/test/java/jenkins/security/serviceaccounts/StaticTokensTest.java"
Task: "Functional test Story 1 scenarios in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountScopeTest.java"
Task: "Management permission tests in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountManagementPermissionsTest.java"
Task: "CLI tests in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCliTest.java"

# Independent implementation pieces:
Task: "ServiceAccountUserDetails in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountUserDetails.java"
Task: "ServiceAccountUsage + Flusher in core/src/main/java/jenkins/security/serviceaccounts/"
Task: "Jelly views under core/src/main/resources/jenkins/security/serviceaccounts/ui/"
Task: "scope-editor.js and token-dialog.js in src/main/js/pages/service-accounts/"
```

## Parallel Example: User Story 10

```bash
Task: "FakeOidcIssuer in test/src/test/java/jenkins/security/serviceaccounts/FakeOidcIssuer.java"
Task: "ProviderType enum in core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java"
Task: "StrictJson in core/src/main/java/jenkins/security/serviceaccounts/oidc/StrictJson.java"
Task: "ProviderKeyRefresher and ProviderKeyRefreshMonitor in core/src/main/java/jenkins/security/serviceaccounts/oidc/"
```

## Parallel Example: User Story 3

```bash
Task: "JwsVerifierTest in core/src/test/java/jenkins/security/serviceaccounts/oidc/JwsVerifierTest.java"
Task: "GlobPattern/normalization/matcher/codec unit tests"
Task: "TokenExchangeTest in test/src/test/java/jenkins/security/serviceaccounts/TokenExchangeTest.java"
Task: "NormalizedClaims + ProviderType normalization in core/src/main/java/jenkins/security/serviceaccounts/oidc/"
Task: "GlobPattern in core/src/main/java/jenkins/security/serviceaccounts/exchange/GlobPattern.java"
```

## Parallel Example: User Story 7

```bash
Task: "ExchangeHistoryTest, RuleTesterTest, ClaimMaskingTest"
Task: "ClaimMasking in core/src/main/java/jenkins/security/serviceaccounts/exchange/ClaimMasking.java"
Task: "ExchangeHistory + ExchangeHistoryEntry in core/src/main/java/jenkins/security/serviceaccounts/exchange/"
Task: "rule-tester.js in src/main/js/pages/service-accounts/rule-tester.js"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run T028–T033 and quickstart.md steps 3–5 with the feature flag enabled
5. Demo self-service scoped bots with static tokens (flag still off by default)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP (static tokens, scoped access)
3. US2 → multi-folder scopes (most bots migratable)
4. US10 → providers registered, admin overview
5. US3 → keyless push pipelines
6. US4 → PR safety (required before anyone relies on keyless in public repos)
7. US5 → immediate revocation; all P1 done → T139 flips the flag
8. US6, US7, US8, US9 (P2) in any order; then US11 (P3)
9. Polish (CasC, hot-path and security tests, docs, gates)

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A — US1 → US2 → US5; Developer B — US10 → US3 → US4; Developer C — front-end tasks of US1/US2 then US11
3. After US3: split US6, US7, US8, US9 across developers

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a spec.md user story for traceability
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of restating them
- Never log, store or render token values, ID-token signatures or unmasked e-mail claims
- Commit after each task or logical group; stop at any checkpoint to validate a story independently

## Implementation Decisions

Decisions taken during `/speckit-implement` where the documents left a choice open (no clarification was possible):

- **Feature flag (T002/T139)**: all P1 stories were implemented in the same change, so the flag is introduced directly
  with its final default `true`; `-Djenkins.security.serviceaccounts.ServiceAccounts.enabled=false` turns the feature off.
- **Limit to (T089/T090)**: a *Limit to* grant may name any item (folder or job) at or below a folder of the account
  scope, so a rule can be restricted to a single job (quickstart step 8 uses `team-payments/pr-checks`).
- **Strict JSON (T060)**: ID tokens are parsed by an own strict parser (`oidc/StrictJson`) rather than wrapping
  `net.sf.json`, because json-lib silently merges duplicate keys; duplicate keys, excessive depth and oversized numbers
  are rejected.
- **Second-granularity invalidation (T093/T095)**: `iat` is in whole seconds, so `enabledSince`, folder `movedAt` and
  `invalidatedBefore` are compared rounded up to the next second, and exchanges issue
  `iat = max(now, invalidatedBefore, ceil(enabledSince), ceil(movedAt))` so a token issued in the same second as a
  re-enable is still accepted while every older token is refused.
- **HTTP Basic with a service-account id (T022/T038)**: a bad static token yields `401` through the existing
  `BasicHeaderProcessor` failure path; the security realm is never consulted for service-account ids
  (`ServiceAccountLoginGuard`), so no password login can be attempted for them.
- **Exchange history (T110)**: attempts refused because the root URL is not configured are counted as unverified
  (`ROOT_URL_NOT_CONFIGURED`), like other failures before signature verification.
- **Rule revisions (T009/T126)**: saving a rule list keeps the revision of every rule whose definition is unchanged,
  both from the UI and from configuration as code; reordering never changes revisions.
- **Provider presets (T067)**: offered as "Add GitHub Actions" / "Add GitLab.com" checkboxes in the providers section,
  applied on save (and fetched synchronously like any other provider).
- **Security review (T138)**: reviewed `JwsVerifier` (algorithm allow-list, key-type/curve/`alg` binding, `crit`,
  `jku`/`x5u`/`jwk`/`x5c` refused, missing `kid` refused, P1363 length check), `IdTokenVerifier` (unregistered issuers
  never contacted, `exp`/`nbf`/`iat` with skew, audience = root URL), `ExchangedTokenCodec` (constant-time MAC check,
  length cap, strict payload, generation/revision/enable/move/invalidate checks) and `ScopedACL` (only Overall/Read
  globally, nothing on nodes/computers/clouds/users, ancestor Item/Read only); no further changes were required.
- **Manual walkthrough (T137)**: not executable in the automated environment; deviations and the substitute
  page-rendering test are recorded in quickstart.md.
- **Admin overview URL (T068)**: the management link is served at `manage/serviceAccounts/` (and
  `manage/serviceAccounts/import`) instead of `manage/service-accounts/`, because `service-accounts` is already the URL
  of the root action hosting the exchange endpoint and `/manage/<name>` resolves root actions first.
- **Global read-only pages**: service accounts hold Overall/Read, so pages that core gates on Overall/Read only
  (for example computer pages or `view/all/api/json`) still render for them; every permission check beyond that is
  denied and items outside the scope are not listed (asserted by `ScopedAclNoLeakTest`).
- **Import from administrators (T123)**: a user holding Overall/Administer holds every offered permission, so the
  proposal for such a user lists all of them; the reviewer unchecks what the bot does not need.
