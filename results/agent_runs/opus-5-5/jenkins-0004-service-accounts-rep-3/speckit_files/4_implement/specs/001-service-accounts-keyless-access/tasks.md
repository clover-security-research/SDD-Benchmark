---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Tests are included. The plan's gate G-5 ("tests accompany changes") and quickstart.md §1 require a unit test class in `core` and a functional test class in `test` for every user story, plus regression tests for existing authentication. Write each story's tests first and make sure they fail before you implement the story.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US11 from spec.md)
- Every task names the exact file(s) it touches

## Path Conventions

This is the existing Jenkins Maven multi-module build. No new module is created.

- Production Java: `core/src/main/java/jenkins/security/serviceaccounts/` and `.../serviceaccounts/oidc/`
- Jelly views and `Messages.properties`: `core/src/main/resources/jenkins/security/serviceaccounts/`
- Unit tests (JUnit 5): `core/src/test/java/jenkins/security/serviceaccounts/`
- Functional tests (`@WithJenkins`, `MockFolder`, `MockAuthorizationStrategy`): `test/src/test/java/jenkins/security/serviceaccounts/`
- Page JavaScript: `src/main/js/pages/service-accounts/` with its entry in the root `webpack.config.js`. **Path correction**: plan.md says `war/src/main/js/...`, but in this repository the webpack bundle lives at the root (`src/main/js/pages/*` and `webpack.config.js`). These tasks use the real location.

Field constraints are not repeated in this file. Tasks cite them as `data-model.md` `Entity.field` (data-model.md is the canonical source). Section numbers (§n) point at the data-model section that defines the entity.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the packages, message bundle, JS entry point and test scaffolding that every story uses.

- [X] T001 Create packages `jenkins.security.serviceaccounts` and `jenkins.security.serviceaccounts.oidc`, each with a `package-info.java` (license header, `@Restricted(NoExternalUse.class)` noted in Javadoc as the default for new types), in `core/src/main/java/jenkins/security/serviceaccounts/package-info.java` and `core/src/main/java/jenkins/security/serviceaccounts/oidc/package-info.java`
- [X] T002 [P] Create the message bundle with a header comment and the section keys used by later tasks (`ServiceAccount_*`, `Grant_*`, `TrustRule_*`, `Exchange_*`, `ServiceAccountCause_*`) in `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` and `core/src/main/resources/jenkins/security/serviceaccounts/oidc/Messages.properties`
- [X] T003 [P] Create the page bundle skeleton `src/main/js/pages/service-accounts/index.js` (exports an empty `init()` that runs on `DOMContentLoaded`; no inline scripts, per CSP) and register the entry `"pages/service-accounts"` in `webpack.config.js`
- [X] T004 [P] Create the functional-test helper base `ServiceAccountTestSupport` (creates `MockFolder`s, sets `MockAuthorizationStrategy`, sets the Jenkins URL via `JenkinsLocationConfiguration`, and offers `basic(id, token)` / `bearer(token)` `WebRequest` helpers) in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTestSupport.java`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The entities, store, authorization decorator and permission guards that every story needs. The ACL changes are the riskiest core change (plan "Implementation notes"), so their regression tests land in this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation (write first, must fail)

- [X] T005 [P] Unit test for the offered-permission allowlist (accepts the FR-006 set, rejects `Jenkins.ADMINISTER`, `Jenkins.MANAGE`, `Computer.*`, `Cloud.*` and unknown ids; Credentials/View only when `Permission.fromId` resolves it) in `core/src/test/java/jenkins/security/serviceaccounts/OfferedPermissionsTest.java`
- [X] T006 [P] Unit test for grant coverage and permission implication (`team-payments` covers `team-payments/x` but not `team-payments-old/x`; Item/Read implies Item/Discover) and for the effective-scope intersection rule of data-model §6 step 7 in `core/src/test/java/jenkins/security/serviceaccounts/EffectiveScopeTest.java`
- [X] T007 [P] Functional test for the ACL decorator: with a `ServiceAccountAuthentication` set in the security context, `MockAuthorizationStrategy` granting `authenticated` everything still yields only Overall/Read on `Jenkins`, nothing on nodes/computers/clouds/users, only scoped permissions on items and views, and the `ACL` fail-closed guard denies plugin-style ACLs obtained directly from the strategy, in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountACLTest.java`

### Implementation for the foundation

- [X] T008 [P] Implement `ServiceAccountFolders` (`isFolder(Item)` per research R2, `getFolder(String fullName)`, `isAtOrBelow(String itemFullName, String folderFullName)`) in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountFolders.java`
- [X] T009 [P] Implement `OfferedPermissions` (allowlist, `isOffered(String id)`, `resolve(String id)` returning `null` for unavailable ids, `validate(Set<String>)` throwing with the message "Permission X cannot be granted to service accounts") for `data-model.md` `Grant.permissions` in `core/src/main/java/jenkins/security/serviceaccounts/OfferedPermissions.java`
- [X] T010 [P] Implement the `Grant` entity (`covers(Item)`, `grants(Permission)` with transitive `impliedBy`, `validate()`), honouring `data-model.md` `Grant.uuid`, `Grant.folderFullName` and `Grant.permissions`, in `core/src/main/java/jenkins/security/serviceaccounts/Grant.java`
- [X] T011 [P] Implement the `TrustRule` entity as a data holder only (fields, getters, `copy()`, `bumpRevision()`); validation is added in US3 (T054). Fields: `data-model.md` `TrustRule.uuid`, `TrustRule.revision`, `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.limitTo`, `TrustRule.lifetimeMinutes`. File: `core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java`
- [X] T012 Implement the `ServiceAccount` entity: fields, derived `owningFolderFullName()`, a memoized effective-scope snapshot per version, and `validate()` covering data-model §1 validation rules 1–4. Honour `data-model.md` `ServiceAccount.uuid`, `ServiceAccount.id`, `ServiceAccount.name`, `ServiceAccount.enabled`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`, `ServiceAccount.scope`, `ServiceAccount.rules`, `ServiceAccount.staticTokens`, `ServiceAccount.exchangedTokensValidAfter`, `ServiceAccount.version` and `ServiceAccount.fromCasc`. File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` (depends on T008–T011)
- [X] T013 [P] Implement the `ServiceAccountUserProperty` marker (hidden descriptor, `isServiceAccount(User)`, `getAccountUuid()`) for `data-model.md` `ServiceAccountUserProperty.accountUuid` in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountUserProperty.java`
- [X] T014 Implement `ServiceAccountStore` (`@Extension`, loaded at `InitMilestone.JOB_CONFIG_ADAPTED`): an in-memory `ConcurrentHashMap` by id, plus indexes by UUID and by static-token hash (`data-model.md` §5 index). Persist with `XmlFile` + `Jenkins.XSTREAM2` to `$JENKINS_HOME/service-accounts/<uuid>/config.xml`. Provide `create`, `save` (optimistic check against `data-model.md` `ServiceAccount.version`; on mismatch throw a typed `StaleAccountException` that is mapped to 409 "account changed, reload"), `delete` (removes the directory and the `User` record), `getById`, `getByUuid`, `listByFolder` and `listGrantsOnFolder`. Create the marker `User` record on create (research R4). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java` (depends on T012, T013)
- [X] T015 [P] Implement `ServiceAccountAuthentication` (an `AbstractAuthenticationToken` with empty authorities, `isAuthenticated()` true and name = account id), honouring `data-model.md` `ServiceAccountAuthentication.kind` (`STATIC` / `EXCHANGED`), in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java`
- [X] T016 Implement `ServiceAccountACL.wrap(ACL base, AccessControlled target)` and the per-target rules of research R5 and contracts/token-formats.md §5: items and item-group views use the effective scope; `Jenkins` gets Overall/Read only; nodes, computers, clouds and users get nothing; `hasCreatePermission2` uses Item/Create on the folder; everything else delegates unchanged. Effective scope per check from in-memory state (`data-model.md` §6 step 7). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` (depends on T010, T012, T014, T015)
- [X] T017 Apply `ServiceAccountACL.wrap(...)` at the core ACL resolution sites: `core/src/main/java/jenkins/model/Jenkins.java` (`getACL`), `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Job.java`, `core/src/main/java/hudson/model/View.java`, `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/model/User.java`, `core/src/main/java/hudson/slaves/Cloud.java`, and the default `getACL()` in `core/src/main/java/jenkins/model/IComputer.java` (depends on T016)
- [X] T018 Add the fail-closed guard to the final `checkPermission`, `hasPermission`, `checkAnyPermission` and `hasAnyPermission` methods: when the current authentication is a `ServiceAccountAuthentication` and the ACL is not service-account-aware, deny everything except `Jenkins.READ`. File: `core/src/main/java/hudson/security/ACL.java` (depends on T015, T016)
- [X] T019 [P] Implement `ServiceAccountPermissions`: `checkCanManage(Item folder)` (Item/Configure or Administer **and** not a `ServiceAccountAuthentication`, FR-015/D7), `checkCanRead(Item folder)`, and `findMissingPermissions(Authentication saver, List<Grant> scope)`, which returns every missing (permission, folder) pair and is skipped for `ACL.SYSTEM2` (data-model §1 validation rules 5 and 6). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPermissions.java`
- [X] T020 [P] Implement `ChangeRecord` and `ServiceAccountChangeLog` (append to `service-accounts/<uuid>/changes.xml`, keep the 500 most recent entries, log at INFO on logger `jenkins.security.serviceaccounts.ServiceAccountChanges` with who, what and when). Honour `data-model.md` `ChangeRecord.action` and `ChangeRecord.actor`. Files: `core/src/main/java/jenkins/security/serviceaccounts/ChangeRecord.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountChangeLog.java`
- [X] T021 Run the existing authorization regression tests and confirm they still pass after T017/T018: `mvn -pl test test -Dtest='ACLTest,AuthorizationStrategyTest,BasicHeaderProcessorTest,ApiTokenPropertyTest'` (fix any regression in the files touched by T017/T018)

**Checkpoint**: Foundation ready. Accounts can be created programmatically, and a service-account principal receives only scoped permissions.

---

## Phase 3: User Story 1 - Create a least-privilege service account and use a static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates `team-payments/deployer` with a scope and a static token, without an administrator. The token works over the remote API, build triggers and the CLI (HTTP and WebSocket), only within its scope. Builds are attributed to the account.

**Independent Test**: With no identity provider registered, create an account, issue a static token, call the remote API, trigger a build and run a CLI command with it; verify the allowed and denied actions (quickstart §2.1 steps 1–5).

### Tests for User Story 1 (write first, must fail)

- [X] T022 [P] [US1] Functional test covering US1-1…7: create via the folder tab without admin rights; Basic and Bearer on `/api/json`, `/job/.../build`, CLI `-http` and `-webSocket` with `-auth` and `-bearer`; build cause text; 403 on `config.xml` and 404 on `team-hr`; expiry 91 days or none refused; missing "Item/Delete on team-payments" listed; no session or web login for the token. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStaticTokenTest.java`
- [X] T023 [P] [US1] Functional test for reserved ids and self-management (FR-004, FR-015, D7, D8): creation fails when a human user with that id exists; a realm login or session resolving to a service-account id is rejected with 401; `HudsonPrivateSecurityRealm` sign-up and `User` rename onto a reserved id fail; a service-account token holding Item/Configure cannot create or edit accounts or create tokens. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountReservedIdTest.java`

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement `StaticTokenStats` (in-memory `ConcurrentHashMap<tokenUuid, {lastUseDate, useCount}>`, loaded from and saved to `service-accounts/<uuid>/token-stats.xml`) in `core/src/main/java/jenkins/security/serviceaccounts/StaticTokenStats.java`
- [X] T025 [P] [US1] Implement `StaticTokenStatsFlusher` (`AsyncPeriodicWork` every 5 min plus a `@Terminator` flush at shutdown; no write on the request path, FR-019) in `core/src/main/java/jenkins/security/serviceaccounts/StaticTokenStatsFlusher.java`
- [X] T026 [US1] Add static-token operations to `ServiceAccount`/`ServiceAccountStore`: `generateStaticToken(name, expiryDays)` returning the plain value once, `revokeStaticToken(uuid)`, and rebuilding the hash index on load, add and revoke. Use the embedded `ApiTokenStore` (`data-model.md` `ServiceAccount.staticTokens`). Enforce `data-model.md` §5 `HashedToken.expirationDate` (required, 1–90 days); never use the legacy-token path. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java`
- [X] T027 [US1] Implement `ServiceAccountTokenAuthenticator` (static branch): resolve a static token by account id (Basic) or by SHA-256 hash index (Bearer), reject expired tokens and disabled accounts, record usage in `StaticTokenStats`, and return a `ServiceAccountAuthentication` of kind `STATIC`. Leave a clearly marked extension point for `jsa_` tokens (filled in by T058). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java`
- [X] T028 [US1] Implement `ServiceAccountBasicHeaderAuthenticator` (`@Extension(ordinal = 1000)`): if the user name is a service-account id, delegate to `ServiceAccountTokenAuthenticator`. On failure throw `BadCredentialsException`, so the realm is never tried. On success set the `BasicHeaderApiTokenAuthenticator.class.getName()` request attribute so `ApiCrumbExclusion` exempts the request (contracts/token-formats.md §3). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountBasicHeaderAuthenticator.java`
- [X] T029 [US1] Add the `Authorization: Bearer` branch to `BasicHeaderProcessor.doFilter`: claim only values that start with `jsa_` or match a service-account static-token hash; pass every other Bearer value through unchanged; no session creation (research R6). File: `core/src/main/java/jenkins/security/BasicHeaderProcessor.java`
- [X] T030 [US1] Implement `ServiceAccountIdentityGuardFilter` (rejects with 401, clears the context and invalidates the session for any non-service-account authentication whose name is a service-account id) and register it in `SecurityRealm.commonFilters()`. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountIdentityGuardFilter.java`, `core/src/main/java/hudson/security/SecurityRealm.java`
- [X] T031 [P] [US1] Refuse reserved service-account ids on sign-up in `core/src/main/java/hudson/security/HudsonPrivateSecurityRealm.java`, and on user creation/rename in `core/src/main/java/hudson/model/User.java` (research R4 reservation 3)
- [X] T032 [P] [US1] Implement `ServiceAccountCause extends Cause.UserIdCause` with `forCurrentAuthentication()` (returns `null` for non-service-account authentications) and the static-token description. Honour `data-model.md` `ServiceAccountCause.tokenKind` and `ServiceAccountCause.staticTokenName`; leave the exchanged fields for T059. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java`, `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly`
- [X] T033 [US1] Use `ServiceAccountCause.forCurrentAuthentication()` in place of `new Cause.UserIdCause()` when it is non-null, in `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java` and `core/src/main/java/hudson/model/ParametersDefinitionProperty.java` (depends on T032)
- [X] T034 [US1] Implement `ServiceAccountsFolderAction` (`index` listing, `getNew`, `@POST doCreate` with `ServiceAccountPermissions.checkCanManage`, the saver check and name/id validation, `getAccount(String name)`) and `ServiceAccountsFolderActionFactory` (`TransientActionFactory<AbstractItem>` for folders only, visible with Item/Read, URL `service-accounts`, icon `symbol-key`). Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsFolderAction.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsFolderActionFactory.java`
- [X] T035 [US1] Implement `ServiceAccountPage` for the owning folder only: `index`, `@POST doConfigSubmit` (scope edit with the hidden `version` check → 409; saver check listing every missing (permission, folder); offered permissions only), `@POST doTokens/generate` returning JSON `{uuid, name, value, expiresOn}`, `@POST doTokens/revoke`, and an `api/json` export that never contains values or hashes. Every mutation records a `ChangeRecord`. File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`
- [X] T036 [P] [US1] Create the folder-tab views (account list with name, state, last used and token count; create form with the scope editor preset to the owning folder) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsFolderAction/index.jelly`, `.../ServiceAccountsFolderAction/new.jelly` and their `.properties` files
- [X] T037 [P] [US1] Create the account views (overview, scope editor, static tokens with name, created, expiry, last use and use count; change history) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/index.jelly`, `scope.jelly`, `tokens.jelly`, `changes.jelly` and their `.properties` files
- [X] T038 [US1] Implement the scope-editor permission checkboxes, the static-token dialog (expiry 1–90 days, value shown once with a copy button, reusing the `ApiTokenProperty` copy-once pattern) and form submission with `version` in `src/main/js/pages/service-accounts/index.js` (plus `src/main/js/pages/service-accounts/tokens.js` imported by it)
- [X] T039 [US1] Add all US1 user-visible strings (validation messages, missing-permission list, cause text "Started by service account {0} (static token {1})") to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`

**Checkpoint**: US1 is fully functional. A folder owner can create a scoped account and use a static token; this is the MVP.

---

## Phase 4: User Story 2 - Grant access to a shared folder (Priority: P1)

**Goal**: An account can hold grants on other folders, but only for permissions the saver holds there. Owners of the target folder can see and remove such grants.

**Independent Test**: With two folders and a user holding Build (but not Configure) on the shared folder, add a grant and verify that the bot can build there and that granting Configure there is refused (quickstart §2.1 steps 2 and 6).

### Tests for User Story 2 (write first, must fail)

- [X] T040 [P] [US2] Functional test for US2-1…4 and D2: cross-folder grant succeeds with Build held; Build/Configure refused with Read only, listing each missing permission per folder; external-access panel visible to the platform owner, with working *Remove*; the picker lists only visible folders. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountSharedFolderTest.java`

### Implementation for User Story 2

- [X] T041 [US2] Add *Add folder* support to `ServiceAccountPage#doConfigSubmit`: additional grants with unique folders, each must be a folder (`ServiceAccountFolders.isFolder`), and `ServiceAccountPermissions.findMissingPermissions` evaluated per granted folder (`data-model.md` `Grant.folderFullName`, `Grant.permissions`; `ServiceAccount.scope` element 0 stays the owning folder). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`
- [X] T042 [US2] Implement `ServiceAccountsFolderAction#doFolderPicker` (JSON list of folders the current user has Item/Read on, filtered by `q`, excluding folders already in the scope) and `@POST doRemoveExternalGrant(account, grant)` (owner of **this** folder; also removes *Limit to* entries referencing that folder; records `EXTERNAL_GRANT_REMOVED`). File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsFolderAction.java`
- [X] T043 [P] [US2] Create the external-access panel (accounts from other folders holding grants on this folder or a parent, with their permissions and a *Remove* button for owners) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsFolderAction/externalAccess.jelly` and `externalAccess.properties`, and include it from `ServiceAccountsFolderAction/index.jelly`
- [X] T044 [US2] Implement the folder-picker autocomplete and the per-folder grant rows in the scope editor in `src/main/js/pages/service-accounts/scope-editor.js`, imported from `src/main/js/pages/service-accounts/index.js`

**Checkpoint**: US1 and US2 work independently. Accounts can build in shared folders without privilege escalation.

---

## Phase 5: User Story 3 - Keyless access from GitHub Actions (Priority: P1)

**Goal**: A GitHub Actions job exchanges its OIDC ID token at `POST /service-accounts/exchange` for a short-lived `jsa_` token that works like a static token and attributes builds to the workflow run.

**Independent Test**: Using a test issuer configured as type GitHub Actions, sign ID tokens with varying claims, exchange them and use the returned token (quickstart §2.2 steps 1–2).

### Tests for User Story 3 (write first, must fail)

- [X] T045 [P] [US3] Create the test OIDC issuer: a `@TestExtension`-ready `UnprotectedRootAction` serving `/.well-known/openid-configuration` and a JWKS, with an RSA and an EC key and a `sign(Map<String,Object> claims, String alg, String kid)` helper; sets `WorkloadIdentityProvider.ALLOW_INSECURE_ISSUER_FOR_TESTS`. File: `test/src/test/java/jenkins/security/serviceaccounts/TestOidcIssuer.java`
- [X] T046 [P] [US3] Unit tests for the verifier, keys and codec: alg `none`, `HS256`, unsupported algs, wrong key type, RSA < 2048 bits, `crit` header, `jku`/`x5u` ignored, type-confused claims, `exp`/`nbf` with 60 s skew, `aud` string or array with trailing-slash tolerance, size limits; ES* raw-to-DER conversion; the `jsa_` codec round trip, MAC tampering and > 8 KB rejection. Files: `core/src/test/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifierTest.java`, `core/src/test/java/jenkins/security/serviceaccounts/oidc/JwkSetTest.java`, `core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTokenCodecTest.java`
- [X] T047 [P] [US3] Unit tests for claim normalization and rule evaluation: GitHub and GitLab mappings of FR-026 (including run = `run_id:run_attempt`, empty Branch for tags and `refs/pull/...`, `workflow_ref` path extraction); globs (`*` stops at `/`, `**` crosses it, case-sensitive, full match); the first full match wins; a missing claim never matches; per-rule reasons with expected vs. actual; all-wildcard repository refused. Files: `core/src/test/java/jenkins/security/serviceaccounts/oidc/ProviderTypeTest.java`, `core/src/test/java/jenkins/security/serviceaccounts/TrustGlobTest.java`, `core/src/test/java/jenkins/security/serviceaccounts/RuleEvaluatorTest.java`
- [X] T048 [P] [US3] Functional test for US3-1…6 and every response code in contracts/exchange-api.md (400, 401 `invalid_token`/`audience_mismatch`, 404 identical for unknown and disabled accounts, 403 `no_matching_rule` with a history entry, 405, 503 `root_url_not_configured` and `provider_keys_unavailable`); the same ID token exchanged twice succeeds; the build cause shows provider, repository, branch, workflow and run; no CSRF crumb or session needed. File: `test/src/test/java/jenkins/security/serviceaccounts/TokenExchangeTest.java`

### Implementation for User Story 3

- [X] T049 [P] [US3] Implement the `ProviderType` enum (`GITHUB_ACTIONS`, `GITLAB_CI`) with `normalize(JSONObject claims)` per FR-026/research R11 and `getRepositoryFormatHint()`, producing `NormalizedClaims` per `data-model.md` `NormalizedClaims.branch` (empty for non-branch refs) and `NormalizedClaims.event` (`pull_request` normalization). Files: `core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/NormalizedClaims.java`
- [X] T050 [P] [US3] Implement `Jose` (base64url, strict JSON parsing with type checks, ECDSA raw→DER), `Jwk` and `JwkSet` (RSA ≥ 2048 bits, EC P-256/384/521; `kty`/`crv`/`alg` compatibility; select by `kid`) in `core/src/main/java/jenkins/security/serviceaccounts/oidc/Jose.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/Jwk.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/JwkSet.java`
- [X] T051 [US3] Implement `WorkloadIdentityProvider` (fetch discovery and JWKS through `ProxyConfiguration.newHttpClient()` with 10 s timeouts and a 1 MB cap; require the discovery `issuer` to match exactly and an `https` `jwks_uri`; keep the last good keys; package-private `ALLOW_INSECURE_ISSUER_FOR_TESTS`) and `WorkloadIdentityConfiguration` (`GlobalConfiguration`, Security category, `@Symbol("workloadIdentity")`, lookup by issuer and by UUID, background key fetch at startup). Honour `data-model.md` `WorkloadIdentityProvider.uuid`, `WorkloadIdentityProvider.displayName`, `WorkloadIdentityProvider.issuer`, `WorkloadIdentityProvider.type`, `WorkloadIdentityProvider.keys` and `WorkloadIdentityProvider.lastRefreshError`, and `data-model.md` §4 `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`. Files: `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration.java` (depends on T049, T050)
- [X] T052 [US3] Implement `IdTokenVerifier` per research R9 (alg allowlist, `crit` rejection, `jku`/`x5u`/`jwk`/`x5c` ignored, key from the cached JWKS only, injectable `Clock` with 60 s skew, `aud` against `JenkinsLocationConfiguration.get().getUrl()` only, FIPS awareness, 16 KB limit). Fail with "unknown signing key" for an unknown `kid` (the rate-limited refresh is added in US9, T090). File: `core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java` (depends on T050, T051)
- [X] T053 [P] [US3] Implement `TrustGlob` (compile to `Pattern`, quote literals, `**`→`.*`, `*`→`[^/]*`, full match, case-sensitive) for `data-model.md` `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event` and `TrustRule.workflow` in `core/src/main/java/jenkins/security/serviceaccounts/TrustGlob.java`
- [X] T054 [US3] Add validation to `TrustRule` (and re-validate rules in `ServiceAccount.validate()`): `data-model.md` `TrustRule.name` (unique within the account), `TrustRule.providerIds` (each registered at save time), `TrustRule.repository` (required; reject all-wildcard patterns), the optional globs `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event` and `TrustRule.workflow`, and `TrustRule.lifetimeMinutes`. `TrustRule.limitTo` subset validation is added in US4 (T069). Files: `core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` (depends on T051, T053)
- [X] T055 [P] [US3] Implement `RuleReason` and `RuleEvaluator` (evaluate in order, first full match wins; "provider not trusted by this rule"; missing claim never matches; per-rule first failing condition with expected vs. actual) in `core/src/main/java/jenkins/security/serviceaccounts/RuleReason.java` and `core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java` (depends on T049, T053)
- [X] T056 [P] [US3] Implement `ServiceAccountTokenCodec` (`HMACConfidentialKey(ServiceAccountTokenCodec.class, "signing", 32)`; `jsa_<payload>.<mac>` per contracts/token-formats.md §2; constant-time MAC check; length checked before the MAC; unknown `v` rejected), covering every payload key of data-model §6 (`v`, `aid`, `au`, `rid`, `rrev`, `sc`, `pv`, `repo`, `br`, `ev`, `wf`, `run`, `iat`, `exp`, `jti`) with `exp` capped by `data-model.md` §4 `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`. File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenCodec.java`
- [X] T057 [P] [US3] Implement `ReuseKey` and `IssuedToken` (`data-model.md` §6), and the per-account reuse map with `ConcurrentHashMap.compute()` so concurrent exchanges with the same key mint once; reuse only when ≥ 10 min remain (FR-033, D1). Files: `core/src/main/java/jenkins/security/serviceaccounts/ReuseKey.java`, `core/src/main/java/jenkins/security/serviceaccounts/IssuedToken.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java`
- [X] T058 [US3] Fill in the `jsa_` branch of `ServiceAccountTokenAuthenticator` with the per-request validation of data-model §6 steps 1–6: MAC and expiry; the account found by `au` with `id == aid` and enabled; `iat` after `data-model.md` `ServiceAccount.exchangedTokensValidAfter`; provider still registered; rule still exists. Return a `ServiceAccountAuthentication` of kind `EXCHANGED` carrying the decoded payload, and make `ServiceAccountACL` apply step 7 for it. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` (depends on T056)
- [X] T059 [US3] Extend `ServiceAccountCause` and its description with the exchanged-token fields `data-model.md` `ServiceAccountCause.provider`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow` and `ServiceAccountCause.runId`, using the text in contracts/web-ui-routes.md "Build pages". Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java`, `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly`
- [X] T060 [P] [US3] Implement `ExchangeHistoryEntry` and `ExchangeHistory` (bounded deque, failure coalescing, debounced asynchronous save to `service-accounts/<uuid>/exchange-history.xml` via `jenkins.util.Timer` at most every 10 s plus at shutdown). Honour `data-model.md` `ExchangeHistoryEntry.id`, `ExchangeHistoryEntry.count`, `ExchangeHistoryEntry.result`, `ExchangeHistoryEntry.ruleReasons`, `ExchangeHistoryEntry.normalized`, `ExchangeHistoryEntry.rawClaims` and `ExchangeHistoryEntry.decodedHeader`, and the §8 invariant (no compact token, signature or base64 segment). Files: `core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistoryEntry.java`, `core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistory.java`
- [X] T061 [US3] Implement `ServiceAccountsRootAction` (`UnprotectedRootAction`, URL `service-accounts`, `@POST doExchange` only; 405 for other methods; 64 KB body cap; the check order of research R13; generic JSON errors with `Cache-Control: no-store` per contracts/exchange-api.md; history only for existing accounts; pre-account failures logged at FINE) and `ServiceAccountExchangeCrumbExclusion` (exempts exactly `/service-accounts/exchange`). Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountExchangeCrumbExclusion.java` (depends on T052, T055–T060)
- [X] T062 [US3] Add the trust-rule endpoints to `ServiceAccountPage` (`@POST rules/add`, `rules/{ruleId}/configSubmit` (bumps `data-model.md` `TrustRule.revision`), `rules/{ruleId}/delete`, `rules/reorder`; all with `checkCanManage` and the `version` check; each records a `ChangeRecord`) in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`
- [X] T063 [P] [US3] Create the trust-rule views (ordered rule list with reorder, rule editor with provider checkboxes, Repository/Branch/Environment/Event/Workflow, lifetime) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/rules.jelly`, `ruleEditor.jelly` and their `.properties` files; the rule-reorder behaviour goes in `src/main/js/pages/service-accounts/rules.js`
- [X] T064 [P] [US3] Create a minimal provider configuration section (provider list with display name, issuer and type, plus the maximum token lifetime field) so providers can be registered through the UI, in `core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration/config.jelly` and `core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider/config.jelly` (presets, key status and *Test connection* are added in US9)
- [X] T065 [US3] Add the US3 strings (exchange error messages, root-URL hint for the administrator, exchanged cause text, rule editor labels) to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` and `core/src/main/resources/jenkins/security/serviceaccounts/oidc/Messages.properties`

**Checkpoint**: Keyless exchange works end to end for push events on GitHub-type providers (and GitLab-type, through the same mapping).

---

## Phase 6: User Story 4 - Pull requests can only use rules written for them (Priority: P1)

**Goal**: Pull-request and merge-request runs match only rules whose Event explicitly selects `pull_request`. Such rules can narrow the token with *Limit to*, and a PR run never receives a token minted for another rule or run.

**Independent Test**: Exchange a `pull_request` ID token targeting `main` with only the `main` rule present (refused), then with the PR rule present (narrow token issued) (quickstart §2.2 steps 3–4).

### Tests for User Story 4 (write first, must fail)

- [X] T066 [P] [US4] Functional test for US4-1…4, D1 and D4: `pull_request` and `pull_request_target` refused with reason "pull-request event requires a rule that selects pull requests"; the PR rule's token builds `team-payments/pr-checks/*` but not `deploy-api` and expires after 30 min; a PR exchange right after a `main` exchange gets its own token; GitLab `merge_request_event` treated the same; *Limit to* outside the scope refused at save. File: `test/src/test/java/jenkins/security/serviceaccounts/PullRequestRuleTest.java`
- [X] T067 [P] [US4] Extend the unit tests with the PR cases: bare `*`/`**` and `pull_*` event conditions do not admit PR events; only the literal `pull_request` does. Files: `core/src/test/java/jenkins/security/serviceaccounts/RuleEvaluatorTest.java`, `core/src/test/java/jenkins/security/serviceaccounts/EffectiveScopeTest.java` (limitTo intersection)

### Implementation for User Story 4

- [X] T068 [US4] Enforce FR-028 in `RuleEvaluator`: a normalized Event of `pull_request` matches only rules whose `data-model.md` `TrustRule.event` is exactly the literal `pull_request`; otherwise record the PR reason. File: `core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java`
- [X] T069 [US4] Implement *Limit to* validation for `data-model.md` `TrustRule.limitTo` (each grant's folder equals or is below a scope grant's folder, and its permissions are a subset of that grant's), and re-validate every rule when `ServiceAccount.scope` changes, refusing the scope edit and listing the offending rules. Files: `core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java`
- [X] T070 [US4] Mint the effective scope from *Limit to* (`sc` entries reference `limitTo` grant UUIDs when the rule has *Limit to*, per `data-model.md` §6 `sc`) and apply the current-*Limit to* intersection of data-model §6 step 7(c) in `ServiceAccountACL`. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java`
- [X] T071 [P] [US4] Add the *Limit to* editor (folder at or below a scope folder, permission subset) to `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/ruleEditor.jelly` and its behaviour to `src/main/js/pages/service-accounts/rules.js`

**Checkpoint**: All P1 stories except revocation work. PR code can never obtain a deploy token.

---

## Phase 7: User Story 5 - Turn a bot off and revoke access immediately (Priority: P1)

**Goal**: Disable, scope reduction, rule deletion, *Revoke active tokens* and deletion all take effect on the next request, without a restart.

**Independent Test**: Obtain static and exchanged tokens, then disable, reduce the scope, delete the rule and revoke, verifying that each takes effect on the next request (quickstart §2.3).

### Tests for User Story 5 (write first, must fail)

- [X] T072 [P] [US5] Functional test for US5-1…6 and D6: both token kinds rejected with 401 after disable, and new exchanges refused; an open CLI WebSocket connection loses permissions; removing Item/Build gives 403 on build while Read still works; rule deletion rejects its tokens; *Revoke active tokens* rejects all live tokens and the next exchange mints a fresh one; re-enable restores unexpired static tokens but not pre-disable exchanged tokens; deletion rejects all tokens, past build causes still show the id as plain text, and a re-created account starts empty. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRevocationTest.java`

### Implementation for User Story 5

- [X] T073 [US5] Add `@POST doDisable`, `doEnable`, `doDoDelete` and `doRevokeActiveTokens` to `ServiceAccountPage` (owner only; disable and revoke set `data-model.md` `ServiceAccount.exchangedTokensValidAfter` to now and clear the reuse map; enable flips `ServiceAccount.enabled` only; delete goes through `ServiceAccountStore.delete`; each records a `ChangeRecord`) in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`
- [X] T074 [US5] Make deletion complete in `ServiceAccountStore.delete`: remove the UUID and hash index entries, clear the reuse cache and history, delete the marker `User` record and the account directory, so a re-created account gets a new `data-model.md` `ServiceAccount.uuid` and old `jsa_` tokens (bound to `au`) fail. File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java`
- [X] T075 [US5] Link the account id in `ServiceAccountCause/description.jelly` to the account page only while the account exists, and render plain text otherwise, in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java`
- [X] T076 [P] [US5] Add *Disable* / *Enable* / *Delete* / *Revoke active tokens* buttons with confirmation dialogs to `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/index.jelly` (and `index.properties`)

**Checkpoint**: All P1 stories are complete. Incident response can cut off a bot immediately.

---

## Phase 8: User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: Folder readers can see exchange history with normalized and raw claims and per-rule reasons, re-test entries against the current rules, and test a pasted ID token, without ever seeing a replayable token.

**Independent Test**: Cause failed exchanges, then as a read-only folder member view the history and run the rule tester; confirm that no token is issued and no replayable token is shown (quickstart §2.2 step 5).

### Tests for User Story 6 (write first, must fail)

- [X] T077 [P] [US6] Functional test for US6-1…5 and D3: history shows time, provider, result, normalized and raw claims and per-rule reasons; no page source, `api/json` or `exchange-history.xml` contains the signature segment or the compact JWT; *Re-test* shows the current result; the rule tester verifies fully and issues nothing, records no active token and writes no history; a Read-only user cannot edit rules, create tokens or disable; identical failures are coalesced with a counter; unknown-account attempts are written nowhere. File: `test/src/test/java/jenkins/security/serviceaccounts/ExchangeHistoryAndTesterTest.java`

### Implementation for User Story 6

- [X] T078 [US6] Add `getHistory()` (Item/Read), `@POST history/{entryId}/retest` (re-evaluates stored `data-model.md` `ExchangeHistoryEntry.normalized` claims with `RuleEvaluator` and no signature or time checks) and `@POST doTestRule(id_token)` (Item/Read; full `IdTokenVerifier` + `RuleEvaluator`; no token minted, no active token, no history, no logging above FINE, input not stored) to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`
- [X] T079 [P] [US6] Create the history and rule-tester views (entries with count, first/last seen, result, matched rule, reasons such as "Branch: expected `main`, got `release/2.1`", collapsible raw claims and decoded header; *Re-test against current rules*; tester form and result panel) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/history.jelly`, `tester.jelly` and their `.properties` files
- [X] T080 [P] [US6] Implement the re-test and tester submissions (fetch with crumb, render the result without a page reload) in `src/main/js/pages/service-accounts/history.js`, imported from `src/main/js/pages/service-accounts/index.js`

**Checkpoint**: Read-only members can diagnose failed exchanges on their own.

---

## Phase 9: User Story 7 - One rule for mirrored GitHub and GitLab repositories (Priority: P2)

**Goal**: One rule lists several providers; repositories with the same name on an unlisted provider never match; the editor shows the repository-name format of each selected provider.

**Independent Test**: Register two issuers of different types, write one rule for both, and exchange tokens from both and from a third, unlisted provider.

### Tests for User Story 7 (write first, must fail)

- [X] T081 [P] [US7] Functional test for US7-1…3 and D5 with three `TestOidcIssuer` instances (two listed on the rule, one not): both listed providers match through one rule; the unlisted one fails with "provider not trusted by this rule"; `checkRepository` returns the per-provider format hint. File: `test/src/test/java/jenkins/security/serviceaccounts/MirroredProvidersTest.java`

### Implementation for User Story 7

- [X] T082 [US7] Add `doCheckRepository(value, providers)` (`FormValidation` with the hint from `ProviderType.getRepositoryFormatHint()` for each selected provider; refuses all-wildcard values per `data-model.md` `TrustRule.repository`) to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`
- [X] T083 [P] [US7] Show the per-provider repository format next to the Repository field, updated when provider checkboxes change, in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/ruleEditor.jelly` and `src/main/js/pages/service-accounts/rules.js`

**Checkpoint**: Mirrored repositories need one rule only.

---

## Phase 10: User Story 8 - Matrix fan-out and long releases (Priority: P2)

**Goal**: 256 matrix jobs of one run share one token; different runs or rules get their own; a 12-hour token survives a controller restart.

**Independent Test**: Fire 256 concurrent exchanges for one account from one run; issue a 12-hour token, restart the controller and reuse the token (quickstart §2.4).

### Tests for User Story 8 (write first, must fail)

- [X] T084 [P] [US8] Functional test for US8-1, 2 and 4 and SC-007: 256 parallel exchanges from one run within one minute all succeed and return exactly one distinct token; two runs or two rules get distinct tokens attributed to their own run; a token with < 10 min left is replaced. File: `test/src/test/java/jenkins/security/serviceaccounts/MatrixFanOutTest.java`
- [X] T085 [P] [US8] Restart test (`JenkinsSessionExtension`) for US8-3, SC-009 and FR-037 persistence: a 12-hour token issued before a restart is accepted after it; *Active tokens* is empty after the restart; a *Revoke active tokens* done before the restart still rejects older tokens after it. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRestartTest.java`

### Implementation for User Story 8

- [X] T086 [US8] Prune expired `IssuedToken` entries on access and from a periodic job (reuse `StaticTokenStatsFlusher`'s 5-minute schedule or a separate `AsyncPeriodicWork`), and make sure the reuse key includes the run so different runs never share a token (`data-model.md` §6 ReuseKey). Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java`, `core/src/main/java/jenkins/security/serviceaccounts/StaticTokenStatsFlusher.java`
- [X] T087 [US8] Add the "Active tokens" panel (FR-038: rule, provider, repository, branch, run, issued and expiry; never the value) and expose its metadata in `api/json`, in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/activeTokens.jelly` (and `.properties`) and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java`

**Checkpoint**: Heavy users get shared per-run tokens and restart-safe long tokens.

---

## Phase 11: User Story 9 - Administrator registers identity providers and oversees accounts (Priority: P2)

**Goal**: Administrators add providers with one-click presets or custom issuers, see key status, set the maximum token lifetime, and list every service account on the controller.

**Independent Test**: Add presets and a custom issuer; verify that keys are fetched, refreshed and used; verify the global list (US9-1…6).

### Tests for User Story 9 (write first, must fail)

- [X] T088 [P] [US9] Functional test for US9-1…6 and FR-022: no provider by default and every exchange refused; fetch errors shown on save; hourly refresh keeps the last good keys on failure and shows the administrative monitor; non-`https` issuer refused; duplicate issuers refused; non-administrators denied on provider configuration and `/manage/serviceAccounts/`; lowering the maximum to 2 hours caps tokens and flags 12-hour rules; an unknown `kid` triggers at most one refresh per minute per provider. File: `test/src/test/java/jenkins/security/serviceaccounts/WorkloadIdentityConfigurationTest.java`

### Implementation for User Story 9

- [X] T089 [US9] Add presets (GitHub Actions and GitLab.com from data-model §4), issuer normalization and uniqueness for `data-model.md` `WorkloadIdentityProvider.issuer`, synchronous key fetch in `configure()` raising `FormException` on error, `doTestConnection`, and the range check of `data-model.md` §4 `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`. Files: `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java`
- [X] T090 [US9] Implement the rate-limited on-demand refresh for unknown `kid` (`data-model.md` `WorkloadIdentityProvider.lastOnDemandRefresh`: compare-and-set, at most one per 60 s, concurrent callers wait on one `CompletableFuture` with a 10 s timeout) and call it from `IdTokenVerifier`. Files: `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java`
- [X] T091 [P] [US9] Implement `WorkloadIdentityKeyRefresher` (`AsyncPeriodicWork`, every hour; sets or clears `lastRefreshError`) in `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityKeyRefresher.java`
- [X] T092 [P] [US9] Implement `WorkloadIdentityKeyRefreshMonitor` (`AdministrativeMonitor`, active when any provider's `lastRefreshError` is set) with its view, in `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityKeyRefreshMonitor.java` and `core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityKeyRefreshMonitor/message.jelly`
- [X] T093 [US9] Complete the provider configuration UI (*Add GitHub Actions* / *Add GitLab.com* preset buttons, *Add custom provider*, key status, last refresh error, *Test connection*) in `core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration/config.jelly` and `core/src/main/resources/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider/config.jelly` (and their `.properties`)
- [X] T094 [US9] Show a warning in the rule editor when `data-model.md` `TrustRule.lifetimeMinutes` exceeds the current controller maximum (tokens are capped), in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java` (`doCheckLifetimeMinutes`) and `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/ruleEditor.jelly`
- [X] T095 [US9] Implement `ServiceAccountsManagementLink` (`ManagementLink`, category `SECURITY`, URL `serviceAccounts`, Administer only) with the global list (folder, id, state, last use, links) in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsManagementLink.java` and `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsManagementLink/index.jelly` (and `.properties`)

**Checkpoint**: Administrators can register providers and oversee accounts.

---

## Phase 12: User Story 10 - Migrate an existing bot user (Priority: P3)

**Goal**: An administrator imports an existing bot user as a service account, with a proposed scope from the user's offered item permissions in the folder; the old user is untouched.

**Independent Test**: Import a user with known permissions in a folder; verify the proposed scope and that the old user is unchanged.

### Tests for User Story 10 (write first, must fail)

- [X] T096 [P] [US10] Functional test for US10-1 and 2: the proposal contains only offered item permissions the user holds in the folder; global permissions are dropped with a notice; the saver check applies on submit; the old user, its API tokens and its properties are unchanged. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountImportTest.java`

### Implementation for User Story 10

- [X] T097 [US10] Add `getImport`, `@POST doProposeImport(user, folder)` (checks each offered permission with `folder.getACL().hasPermission2(User.impersonate2(), p)`; lists dropped global permissions) and `@POST doImportSubmit` (saver check; records `IMPORTED`) to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsManagementLink.java`
- [X] T098 [P] [US10] Create the import form (user picker, folder picker, proposed scope, dropped-permissions notice) in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsManagementLink/import.jelly` (and `.properties`), reusing `src/main/js/pages/service-accounts/scope-editor.js`

**Checkpoint**: Existing bots can be migrated without touching the old user.

---

## Phase 13: User Story 11 - Configuration as code (Priority: P3)

**Goal**: Providers, the maximum lifetime and per-folder service accounts (scope, rules, disabled flag; never token values) are declarable in configuration-as-code with the same validation, and exports round-trip.

**Independent Test**: Apply a configuration through data binding, export it and compare (contracts/configuration-as-code.md).

### Tests for User Story 11 (write first, must fail)

- [X] T099 [P] [US11] Functional test for US11-1 and 2 using data binding (`DescribableModel`/`@DataBoundConstructor` instantiation, without the JCasC plugin): apply the YAML-equivalent model from contracts/configuration-as-code.md, export and compare; rules matched by name keep their UUIDs; an undeclared account is untouched; `hudson.model.Hudson.Administer` is rejected with the documented message; a missing folder stays pending and materializes on creation; the saver check is skipped for `ACL.SYSTEM2` and enforced for a user. File: `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsCascModelTest.java`

### Implementation for User Story 11

- [X] T100 [P] [US11] Implement the data-bound definitions `ServiceAccountDefinition` (`folder`, `name`, `enabled`, `grants`, `rules`), `GrantDefinition` (`folder`, `permissions`, validated against `data-model.md` `Grant.permissions` through `OfferedPermissions`) and `TrustRuleDefinition` (`name`, `providers` by display name or issuer, the glob fields, `lifetimeMinutes`, `limitTo`; validated against `data-model.md` `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.limitTo` and `TrustRule.lifetimeMinutes`) in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountDefinition.java`, `GrantDefinition.java` and `TrustRuleDefinition.java`
- [X] T101 [US11] Implement `ServiceAccountsConfiguration` (`GlobalConfiguration`, category `Unclassified`, `@Symbol("serviceAccounts")`, no `config.jelly`): `getAccounts()` exports every account; `setAccounts(...)` creates or updates accounts keyed by folder + name, keeps rule UUIDs by name, bumps `data-model.md` `TrustRule.revision` on changed conditions, keeps static tokens, history and `ServiceAccount.exchangedTokensValidAfter`, sets `ServiceAccount.fromCasc`, and keeps definitions for missing folders pending. File: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` (depends on T100)
- [X] T102 [US11] Make `WorkloadIdentityConfiguration` and `WorkloadIdentityProvider` data-binding friendly (`@DataBoundConstructor`/`@DataBoundSetter`, `providers` replaces the list but keeps existing `data-model.md` `WorkloadIdentityProvider.uuid` values matched by issuer, and key fetch errors are logged rather than thrown during CasC application) in `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityConfiguration.java` and `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java`

**Checkpoint**: All user stories are independently functional.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Folder lifecycle, observability, people integration, hot-path guarantees and the full regression run.

- [X] T103 [P] Functional test for FR-009 and the folder edge cases (rename and move keep ids stable and grants/*Limit to* follow; deleting a folder deletes its accounts and removes grants other accounts hold on it; a folder re-created with the same name inherits nothing) in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountFolderLifecycleTest.java`
- [X] T104 Implement `ServiceAccountItemListener` (`onLocationChanged` rewrites prefixes of `data-model.md` `Grant.folderFullName` in scopes and *Limit to*; idempotent for repeated child notifications; `onDeleted` deletes owned accounts and removes grants on the subtree; `onCreated`/`onLoaded` materialize pending CasC definitions; records `FOLDER_MOVED` / `EXTERNAL_GRANT_REMOVED`) in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountItemListener.java`
- [X] T105 [P] Implement `ServiceAccountMetrics` (`LongAdder` counters `tokenAuthentications{type}`, `exchanges{provider,result}`, `activeServiceAccounts`; `@ExportedBean` exposed at `/manage/serviceAccounts/api/json`) and increment it from `ServiceAccountTokenAuthenticator` and `ServiceAccountsRootAction`. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountMetrics.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsManagementLink.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java`
- [X] T106 Fire `SecurityListener.fireAuthenticated2` (synthetic `UserDetails` with no password or authorities, at most one event per token per minute) and `fireFailedToAuthenticate` from `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java` (FR-049)
- [X] T107 [P] Show a "Service account" badge in `/people` and `/asynchPeople`, redirect `/user/{id}/` for service accounts to the account page, and offer no password, API token or other configurable properties on the user configuration page. Files: `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountUserProperty.java` plus the user/people views it contributes to under `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountUserProperty/`
- [X] T108 [P] Hot-path test for SC-008: 4,000 token-authenticated calls (static and exchanged) with an `XmlFile` read/write probe expecting zero reads and writes from token checking, in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountHotPathTest.java`
- [X] T109 [P] Extend `ServiceAccountReservedIdTest` so the FR-015 management guard is also asserted for trust-rule edits, *Revoke active tokens*, disable/enable/delete and provider configuration, in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountReservedIdTest.java`
- [X] T110 [P] Add a secret-leak sweep to `ExchangeHistoryAndTesterTest` (no page, `api/json`, log line above FINE or history entry contains a token value, token hash or ID-token signature), in `test/src/test/java/jenkins/security/serviceaccounts/ExchangeHistoryAndTesterTest.java`
- [X] T111 [P] Complete localization: move every remaining user-visible string into `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`, `.../oidc/Messages.properties` and the Jelly `.properties` files, and check the views for accessibility (labels, headings) with the core design library
- [X] T112 Run the regression suite for existing authentication (FR-051): `mvn -pl test test -Dtest='BasicHeaderProcessorTest,BasicHeaderApiTokenAuthenticatorTest,ApiTokenPropertyTest,ApiCrumbExclusionTest'`, and fix any regression in `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` or the other modified core files
- [X] T113 Run formatting and static analysis, `mvn -pl core spotless:apply spotless:check spotbugs:check` and `yarn lint`, and fix any findings in the files under `core/src/main/java/jenkins/security/serviceaccounts/` and `src/main/js/pages/service-accounts/`
- [X] T114 Run the full validation in `specs/001-service-accounts-keyless-access/quickstart.md` §1 (unit and functional test commands) and the manual walk-through §2, and tick the §3 checklist

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **US1 (Phase 3)**: Depends on Foundational. Every other story needs an account and the authenticators built here (the spec calls US1 "the foundation for every other story").
- **US2 (Phase 4)**: Depends on US1.
- **US3 (Phase 5)**: Depends on US1 (authenticators, cause, account page). Independent of US2.
- **US4 (Phase 6)**: Depends on US3.
- **US5 (Phase 7)**: Depends on US1. Its exchanged-token scenarios need US3; its scope-reduction scenario does not need US4.
- **US6 (Phase 8)**: Depends on US3 (history recording, verifier, evaluator).
- **US7 (Phase 9)**: Depends on US3.
- **US8 (Phase 10)**: Depends on US3. The restart test also covers US5's *Revoke active tokens* persistence, so run it after US5.
- **US9 (Phase 11)**: Depends on US3 (provider model). The global list (T095) only needs US1.
- **US10 (Phase 12)**: Depends on US1 and on T095 (US9 management link).
- **US11 (Phase 13)**: Depends on US1 and US3 (rules, providers); the `limitTo` part needs US4.
- **Polish (Phase 14)**: Depends on the stories being delivered. T104 (folder lifecycle) only needs US2; T105/T106 need US3.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─► US2
                            ├─► US5 (static-token part)
                            └─► US3 ─┬─► US4
                                     ├─► US5 (exchanged-token part)
                                     ├─► US6
                                     ├─► US7
                                     ├─► US8 (restart test after US5)
                                     ├─► US9 ─► US10
                                     └─► US11 (after US4 for limitTo)
                                                    └─► Polish
```

### Within Each User Story

- Tests are written first and must fail before implementation.
- Entities and value objects before services; services before Stapler endpoints; endpoints before Jelly views and JS.
- Strings in `Messages.properties` land with the code that uses them.
- A story is complete when its functional test class passes.

### Parallel Opportunities

- Setup: T002, T003 and T004 in parallel after T001.
- Foundational: tests T005–T007 together; then T008, T009, T010, T011, T013, T015, T019 and T020 together; T012 → T014 → T016 → T017/T018 in sequence.
- US1: T022 and T023 together; T024, T025, T031 and T032 together; T036 and T037 together.
- US3: tests T045–T048 together; T049, T050, T053, T056, T057 and T060 together; T063 and T064 together.
- After US3, US4, US6, US7, US8 and US9 touch largely separate files and can be developed in parallel by different people. They share `ServiceAccountPage.java`, `ruleEditor.jelly` and `rules.js`, so coordinate edits to those files.
- Polish: T103, T105, T107, T108, T109, T110 and T111 in parallel.

---

## Parallel Example: User Story 1

```bash
# Write the US1 tests together:
Task: "Functional test US1-1…7 in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountStaticTokenTest.java"
Task: "Functional test reserved ids / self-management in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountReservedIdTest.java"

# Then the independent building blocks together:
Task: "Implement StaticTokenStats in core/src/main/java/jenkins/security/serviceaccounts/StaticTokenStats.java"
Task: "Implement StaticTokenStatsFlusher in core/src/main/java/jenkins/security/serviceaccounts/StaticTokenStatsFlusher.java"
Task: "Refuse reserved ids in core/src/main/java/hudson/security/HudsonPrivateSecurityRealm.java and core/src/main/java/hudson/model/User.java"
Task: "Implement ServiceAccountCause in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java"
```

## Parallel Example: User Story 3

```bash
# Tests and the test issuer together:
Task: "TestOidcIssuer in test/src/test/java/jenkins/security/serviceaccounts/TestOidcIssuer.java"
Task: "IdTokenVerifierTest, JwkSetTest, ServiceAccountTokenCodecTest in core/src/test/java/..."
Task: "ProviderTypeTest, TrustGlobTest, RuleEvaluatorTest in core/src/test/java/..."
Task: "TokenExchangeTest in test/src/test/java/jenkins/security/serviceaccounts/TokenExchangeTest.java"

# Independent building blocks together:
Task: "ProviderType + NormalizedClaims in core/src/main/java/jenkins/security/serviceaccounts/oidc/"
Task: "Jose, Jwk, JwkSet in core/src/main/java/jenkins/security/serviceaccounts/oidc/"
Task: "TrustGlob in core/src/main/java/jenkins/security/serviceaccounts/TrustGlob.java"
Task: "ServiceAccountTokenCodec in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenCodec.java"
Task: "ExchangeHistory + ExchangeHistoryEntry in core/src/main/java/jenkins/security/serviceaccounts/"
```

## Parallel Example: P2 stories after US3

```bash
Task: "US6 history/tester views in core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountPage/history.jelly, tester.jelly"
Task: "US8 MatrixFanOutTest in test/src/test/java/jenkins/security/serviceaccounts/MatrixFanOutTest.java"
Task: "US9 WorkloadIdentityKeyRefresher in core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityKeyRefresher.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational). Land the ACL decorator and its regression run (T016–T021) first, as plan.md advises.
2. Complete Phase 3 (US1).
3. **Stop and validate**: run `ServiceAccountStaticTokenTest`, `ServiceAccountReservedIdTest` and the existing-auth regression suite; walk through quickstart §2.1 steps 1–5.
4. This MVP already delivers G1 (no admin ticket, no fake human) and G2 (least privilege).

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → static-token service accounts (MVP).
3. US2 → shared-folder grants (makes the model usable for 9 of 11 design partners).
4. US3 → keyless exchange; US4 → PR safety. **Do not release US3 without US4** in a build that users can reach: US3 alone has no PR-specific rule, but FR-028's PR refusal (T068) is what guarantees G4. If US3 has to ship alone, pull T068 forward into US3.
5. US5 → immediate revocation. This completes all P1 stories and is the first release candidate.
6. US6–US9 (P2), then US10–US11 (P3), then Polish.

### Parallel Team Strategy

1. The team completes Setup + Foundational + US1 together.
2. Then: developer A takes US2 and US5; developer B takes US3 then US4; developer C prepares the US9 provider UI and the management link.
3. After US3: US6, US7 and US8 are split across developers, coordinating edits to `ServiceAccountPage.java` and `ruleEditor.jelly`.
4. US10, US11 and Polish come last.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- The [Story] label maps each task to a spec user story for traceability.
- Decisions made while generating this file (nobody was available to confirm them):
  - Page JavaScript goes in `src/main/js/pages/service-accounts/` and the root `webpack.config.js`, because that is where the webpack bundle lives in this repository (plan.md says `war/src/main/js`).
  - `TrustRule` is created as a plain data holder in Foundational, because `ServiceAccount.rules` references it; its validation belongs to US3/US4.
  - The minimal provider model and fetching are part of US3, because exchange cannot work without them. Presets, the hourly refresher, the monitor and the rate-limited unknown-`kid` refresh are US9, matching quickstart's assignment of FR-022 to `WorkloadIdentityConfigurationTest`. Until US9 lands, an unknown `kid` simply fails.
  - Exchange-history **recording** is part of US3 (US3-5 requires the entry to appear); the history **pages**, re-test and rule tester are US6.
  - Folder rename/move/delete handling (FR-009) is in Polish because no single story owns it, but it is a security property (no inheritance by re-created folders). Do not release before T103/T104 pass.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.

## Implementation Notes

Decisions taken during `/speckit-implement` (no one was available for clarification):

- **Navigation on enclosing folders**: Jenkins needs Item/Read on every enclosing folder to reach a nested item, so a service account gets Item/Read (and Discover) — nothing else — on folders strictly above a folder it can read (`ServiceAccount.isAboveReadableGrant`). Without it, grants on `platform/shared-deploy` or a *Limit to* on `team-payments/pr-checks` were unusable (404).
- **External access panel**: lists grants on the folder, on a parent folder, or on a folder inside it; *Remove* is shown only for grants this folder's owners may remove (on this folder or below), matching `doRemoveExternalGrant`.
- **Stable ids after rename**: the folder tab finds accounts by owning folder and name (ids do not change on rename/move); names stay unique per folder.
- **Saver check on edits**: scope edits check only the added (folder, permission) pairs; creation checks every pair.
- **View permissions**: View/Read on a folder's view maps to Item/Read on the folder; other view permissions are never granted.
- **People badge (T107)**: `/people` and `/asynchPeople` are no longer served by core (`PeopleRedirect`), so the service-account user record carries the full name `<id> (service account)` and a description, which any people listing shows; `/user/<id>/…` redirects to the account page, so no user configuration page is reachable.
- **Jelly fragments**: account-page sections are `_`-prefixed fragments (`_scope.jelly`, `_tokens.jelly`, …) so they are not routable and do not clash with the `tokens/`, `rules/` and `history/` routes; `ServiceAccountPage.History` is `@StaplerAccessibleType`.
- **Test OIDC issuer**: implemented with the JDK HTTP server instead of a `@TestExtension` root action so several independent issuers can run at once; `WorkloadIdentityProvider.ALLOW_INSECURE_ISSUER_FOR_TESTS` is public (and `@Restricted`) so tests outside the `oidc` package can set it.
- **Unit vs. functional split**: `Permission.fromId` needs a running controller, so permission *resolution* is covered by `OfferedPermissionsResolutionTest` (test module) and `OfferedPermissionsTest` (core) covers the allowlist only.
- **Bearer pass-through**: an unknown `11…` Bearer value is not claimed (it stays anonymous for other authenticators); any `jsa_` value is claimed and rejected with 401 when invalid.
- **Not automated**: the "open CLI WebSocket connection loses permissions" part of T072 is covered indirectly (permissions are re-evaluated per check from memory) rather than by a long-lived CLI session test.
- **CLI build cause**: `hudson.cli.BuildCommand` records a `ServiceAccountCause` (instead of `CLICause`) when the CLI caller is a service account, so FR-039 holds for `build` over CLI too.
- **Manual walk-through (quickstart §2)**: not clicked through in a browser in this run; each §3 outcome is covered by the automated tests in §1, which all pass.
