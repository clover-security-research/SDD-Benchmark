---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan's gates G-5/G-6 require tests with every change (unit tests in `core/src/test/java`, `JenkinsRule` tests in `test/src/test/java`), and quickstart.md maps one integration test class to each user story. Write each story's tests first and make sure they fail before you implement the story.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task gives exact file paths

## Path Conventions

Jenkins core, multi-module Maven (see plan.md "Project Structure"). Abbreviations used below:

- `SA/` = `core/src/main/java/jenkins/security/serviceaccounts/`
- `SAR/` = `core/src/main/resources/jenkins/security/serviceaccounts/`
- `SAUT/` = `core/src/test/java/jenkins/security/serviceaccounts/` (unit tests, no Jenkins instance)
- `SAIT/` = `test/src/test/java/jenkins/security/serviceaccounts/` (`@WithJenkins` integration/security tests)
- `JS/` = `src/main/js/pages/service-accounts/`

Mark every new class except `ServiceAccountCause` and `ServiceAccountAuthentication#getAccountId()` as `@Restricted(NoExternalUse.class)`. Put user-visible strings in `SAR/Messages.properties` or Jelly `${%…}` (gates G-3 and G-7).

## Decisions made during task generation (no stakeholder available)

- **Where FR-022 (PRs only match explicit `pull_request` rules) is built**: in US2's `RuleEvaluator`, not in US4. Without it, the US2 increment would let pull-request code obtain deploy tokens. US4 adds *Limit to*, PR isolation tests and the rule-editor guidance.
- **Where provider runtime vs. administration is built**: US2 builds the minimum provider model it needs to verify ID tokens (provider classes, JWKS cache/fetcher, verifier, controller maximum lifetime field). US6 builds the administrator UI, presets, *Test connection*, hourly refresh, the stale-keys monitor, the controller-wide account list, and configuration-as-code.
- **Where token reuse (FR-029) is built**: in US7 (matrix fan-out). Until then, US2 mints a new token on every exchange, which is correct but less efficient.
- **Where exchange history (FR-035) is built**: in US5. US2 leaves a single recording hook in `TokenExchangeService` that does nothing until US5 provides `ExchangeHistory`.
- **Where configuration-as-code (FR-039) goes**: in US6 (administrator setup) for both providers and accounts.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, feature flag wiring, build entries and test dependencies

- [X] T001 Create the package skeleton `SA/` with sub-packages `auth/`, `token/`, `oidc/`, `rules/`, `exchange/` (one `package-info.java` each, marked `@Restricted(NoExternalUse.class)` where the plan requires it). Create the matching test directories `SAUT/` and `SAIT/`
- [X] T002 Create `SA/ServiceAccounts.java` holding the feature flag (`SystemProperties.getBoolean("jenkins.security.serviceaccounts.ServiceAccounts.enabled", false)`), `isEnabled()`, and constants: static-token max 90 days, history size 200, change-history size 500, clock skew 60 s, reuse threshold 10 min, max ID-token size 16 KiB, max exchange body 32 KiB
- [X] T003 [P] Create `SAR/Messages.properties` with the initial keys (cause text "Started by service account {0}", tab/page titles, validation errors, exchange error messages from contracts/token-exchange-api.md)
- [X] T004 [P] Add the webpack entry `"pages/service-accounts"` in `webpack.config.js` and create `JS/index.js` and `JS/index.scss` as empty module stubs
- [X] T005 [P] Add the `configuration-as-code` test dependency (test scope) next to `cloudbees-folder` in `test/pom.xml`, for `ServiceAccountsCasCTest`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Account model, in-memory registry, backing user record, authentication plumbing and the fail-closed decorated ACL that every story relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T006 [P] Unit tests for scope math (intersection by folder and permission set, empty grants dropped, `Permission#impliedBy` chain, granted folder vs. descendant vs. sibling prefix such as `team-pay` vs. `team-payments`) in `SAUT/ScopeTest.java`
- [X] T007 [P] Unit tests for `ServiceAccountACL` decisions (root grants only Overall/Read; items in or below a grant; Item/Read on strict ancestors only; View/Read on views of granted folders; nodes, clouds, computers and users refused; non-service-account authentication delegates to the base ACL unchanged) in `SAUT/ServiceAccountACLTest.java`
- [X] T008 [P] Integration test proving that a `ServiceAccountAuthentication` bypasses `MockAuthorizationStrategy` on `MockFolder` and on a real cloudbees-folder `Folder` (research R-10 verification task), and that the decorated ACL is a no-op for normal users, in `SAIT/ServiceAccountAclDecorationTest.java`

### Implementation for Foundational

- [X] T009 [P] Create `SA/Grant.java` implementing data-model.md `Grant.folder` and `Grant.permissions` (permissions limited to `ServiceAccounts.ALLOWED_PERMISSIONS`; Credentials/View only when `CredentialsProvider.View` is resolvable)
- [X] T010 Create `SA/Scope.java` implementing data-model.md `Scope.grants`, with `intersect(Scope...)`, `allows(String folderFullName, Permission)` and structural validation (first grant = own folder per FR-003; no global permissions per FR-004). Depends on T009
- [X] T011 Add `ALLOWED_PERMISSIONS` (FR-004 list, resolved lazily from permission ids) and `isAllowedPermission(Permission)` to `SA/ServiceAccounts.java`
- [X] T012 Create `SA/ServiceAccount.java` (`Saveable`, Stapler model object) with the fields data-model.md `ServiceAccount.name`, `ServiceAccount.uuid`, `ServiceAccount.folderFullName` (transient, derived from the directory at load and never read from XML), `ServiceAccount.id` (derived), `ServiceAccount.description`, `ServiceAccount.enabled`, `ServiceAccount.disabledAt`, `ServiceAccount.scope`, `ServiceAccount.rules`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`, `ServiceAccount.managedByCasC`, stored with `XmlFile` at `<folder rootDir>/service-accounts/<name>/config.xml` (research R-3). Add a static helper `isOwnerCapable(Item)` (`AbstractItem` && `DirectlyModifiableTopLevelItemGroup`, research R-2)
- [X] T013 Create `SA/ServiceAccountRegistry.java` (singleton `@Extension`) with concurrent in-memory indexes id → account, uuid → account and folder → accounts. Add `load(folder)`, `create(...)`, `save(account)` and `remove(...)`. Add a debounced background saver (at most once per 10 s per account) for non-configuration files, so the request path never reads or writes files (SC-010). Depends on T012
- [X] T014 Create `SA/ServiceAccountItemListener.java` (`ItemListener`) that loads accounts of owner-capable folders in `onLoaded()` and `onCreated()` into `ServiceAccountRegistry`. Rename and delete handling is added in US3 (T074)
- [X] T015 [P] Create `SA/ServiceAccountUserProperty.java` implementing data-model.md `ServiceAccountUserProperty.accountUuid` and `ServiceAccountUserProperty.folderFullName`, with a hidden, non-configurable descriptor
- [X] T016 In `SA/ServiceAccountRegistry.java`, create the backing `User` on account creation (`User.getById(id, true)` plus `ServiceAccountUserProperty`) and refuse creation if any user with that id already exists per `IdStrategy` (FR-001). Delete the backing user on account removal. Depends on T013, T015
- [X] T017 [P] Create `SA/ServiceAccountAuthentication.java` (Spring `AbstractAuthenticationToken`, no authorities, always authenticated) with the field data-model.md `ServiceAccountAuthentication.tokenType` (`STATIC`/`EXCHANGED`/`IMPERSONATED`), plus `accountUuid` and the optional exchanged payload. `getAccountId()` is public with `@since TODO`. `getEffectiveScope()` is recomputed from the registry on every call
- [X] T018 Create `SA/ServiceAccountACL.java` with `decorate(ACL base, Object target)` implementing research R-10 (fail closed; the strategy is never consulted for service accounts; `hasCreatePermission2` for Item/Create on an `ItemGroup`). Depends on T010, T017
- [X] T019 Wrap `getACL()` with `ServiceAccountACL.decorate(...)` in `core/src/main/java/jenkins/model/Jenkins.java`, `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Job.java`, `core/src/main/java/hudson/model/View.java`, `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/slaves/Cloud.java`, `core/src/main/java/jenkins/model/IComputer.java` and `core/src/main/java/hudson/model/User.java`. Depends on T018
- [X] T020 [P] Create `SA/auth/ServiceAccountTokenAuthenticator.java`: shared entry point `authenticate(String token, @CheckForNull String claimedAccountId)` that dispatches to pluggable validators (static: US1 T034; exchanged: US2 T061) and returns a `ServiceAccountAuthentication` or null. Returns null when `ServiceAccounts.isEnabled()` is false
- [X] T021 Create `SA/auth/ServiceAccountBasicHeaderAuthenticator.java` (`BasicHeaderAuthenticator`, highest ordinal): applies only when the user name is a registered account id, delegates to `ServiceAccountTokenAuthenticator`, and never touches the HTTP session (research R-9). Depends on T020
- [X] T022 Create `SA/auth/ServiceAccountBearerTokenFilter.java` and insert it right after `BasicHeaderProcessor` in `SecurityRealm#createFilterImpl` in `core/src/main/java/hudson/security/SecurityRealm.java`. It handles `Authorization: Bearer` only, answers 401 with `WWW-Authenticate: Bearer error="invalid_token"` on failure, runs the chain under `ACL.as2`, and creates no session. Depends on T020
- [X] T023 Extend `core/src/main/java/jenkins/security/ApiCrumbExclusion.java` so requests authenticated as `ServiceAccountAuthentication` need no crumb
- [X] T024 Refuse service-account backing records in `core/src/main/java/jenkins/security/BasicApiTokenHelper.java` (legacy and user API tokens), in `core/src/main/java/hudson/security/HudsonPrivateSecurityRealm.java` (sign-up and user creation with an account id; no password `Details`), and in `core/src/main/java/hudson/model/User.java` (`getUserDetailsForImpersonation2()` throws `UsernameNotFoundException`; User/Configure and User/Delete are refused through the decorated ACL) (FR-002, research R-11)
- [X] T025 [P] Create `SA/ServiceAccountAudit.java` that appends data-model.md `ChangeEntry` records (`ChangeEntry.action` enum values; `ChangeEntry.details` never contains token values) to `<account dir>/changes.xml` (bounded to 500) and logs at INFO on logger `jenkins.security.serviceaccounts.audit` (FR-041)
- [X] T026 [P] Create `SA/ServiceAccountMetrics.java` with `LongAdder` counters: exchanges by provider × result, active accounts, authentications by token type (FR-042). Call `SecurityListener.fireAuthenticated2`/`fireFailedToAuthenticate` from `SA/auth/ServiceAccountTokenAuthenticator.java` (FR-041)

**Checkpoint**: Foundation ready. An account created through the Java API exists in memory, has a backing user record and is enforced fail-closed by the decorated ACL.

---

## Phase 3: User Story 1 - Folder owner creates a scoped service account with a static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates `team-payments/deployer` with a least-privilege scope (including a cross-folder grant they hold rights for), creates a 30-day static token shown once, and the token can do exactly what the scope allows.

**Independent Test**: As `dana`, create the account and a static token. With that token, build in `team-payments` and in `platform/shared-deploy/k8s-rollout` (succeeds; the cause shows the account). Reading `config.xml`, accessing `team-other` and opening `/manage/` are all refused. Saving Item/Build on a folder where `dana` has only Item/Read fails and lists the missing pair.

### Tests for User Story 1 ⚠️

- [X] T027 [P] [US1] Unit tests for `ScopeValidator` (missing pairs listed per grant folder; only added or widened permissions are checked; administrators pass; first-grant/FR-004 rules enforced even for administrators) in `SAUT/ScopeValidatorTest.java`
- [X] T028 [P] [US1] Unit tests for static-token rules (expiry mandatory, 1–90 days, name uniqueness, value never retrievable after creation) in `SAUT/token/StaticTokensTest.java`
- [X] T029 [P] [US1] Integration test covering US1 AS1–AS6, FR-001–FR-013, SC-001 and SC-003 (create through the folder tab as `dana`, cross-folder grant, refused grant listing "Item/Build on platform/shared-deploy", Basic and Bearer static token use, cause text, refusals) in `SAIT/FolderOwnerServiceAccountTest.java`
- [X] T030 [P] [US1] Scope-enforcement test across the remote API and build triggers (other folders, non-granted permissions, global actions, views, nodes; SC-002) in `SAIT/ServiceAccountScopeEnforcementTest.java`
- [X] T031 [P] [US1] CLI test with a static token over `-http` and `-webSocket`, using `-auth` and `-bearer` (FR-031) in `SAIT/ServiceAccountCliTest.java`

### Implementation for User Story 1

- [X] T032 [US1] Create `SA/ScopeValidator.java` implementing FR-008 and research R-13 against data-model.md `Scope.grants`, `Grant.folder` (must exist at save time, `ItemGroup`, no duplicates, ≤ 50 grants) and `Grant.permissions`. It also performs the issuance check used when creating static tokens and saving rules
- [X] T033 [US1] Create `SA/token/StaticTokens.java` (wrapper around `jenkins.security.apitoken.ApiTokenStore`) and `SA/token/StaticTokenStats.java`, implementing data-model.md "Static token" fields `name`, `expirationDate`, `createdBy`, `lastUsed` and `useCount`. Stats are kept in memory and flushed to `token-stats.xml` through the registry's debounced saver. Add the `staticTokens` field (data-model.md `ServiceAccount.staticTokens`) to `SA/ServiceAccount.java`
- [X] T034 [US1] Register the static-token validator in `SA/auth/ServiceAccountTokenAuthenticator.java`. Basic auth: the account matching the user name must be enabled, its hash must match and it must not be expired. Bearer: hash the value once and scan all stores with constant-time `HashedToken#match` (research R-8). Record usage stats without file I/O. Depends on T033
- [X] T035 [P] [US1] Create the public `SA/ServiceAccountCause.java` (extends `Cause.UserIdCause`, `@since TODO`) with data-model.md `ServiceAccountCause.accountId`, `ServiceAccountCause.providerDisplayName`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow` and `ServiceAccountCause.runId`, exported to the remote API, plus `SAR/ServiceAccountCause/description.jelly`
- [X] T036 [US1] Create `ServiceAccountCause` in `getBuildCause` when the current authentication is a service account in `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`. Render "Started by service account …" for backing ids in `Cause.UserIdCause` in `core/src/main/java/hudson/model/Cause.java`. Depends on T035
- [X] T037 [US1] Create `SA/ServiceAccountsAction.java` (folder `Action` plus `TransientActionFactory<AbstractItem>` for owner-capable folders, visible with Item/Read) with `doCreate` (POST, Item/Configure, runs `ScopeValidator`, records a `CREATED` audit entry), `doCheckName` (data-model.md `ServiceAccount.name` syntax, case-insensitive uniqueness, user-id collision), `doAutoCompleteFolder` (folders visible with Item/Read or Discover, FR-005) and `getDynamic` to `{name}/`, per contracts/web-endpoints.md
- [X] T038 [US1] Add owner endpoints to `SA/ServiceAccount.java`: `doConfigSubmit` (description and scope; `ScopeValidator`; `UPDATED_SCOPE` audit), `tokens/create` (issuance check; returns the value once in JSON with `Cache-Control: no-store`; `TOKEN_CREATED` audit) and read-only `api/json` metadata (never values or hashes)
- [X] T039 [P] [US1] Create the views `SAR/ServiceAccountsAction/index.jelly` (account list: name, status, last use, rule count), `SAR/ServiceAccountsAction/new.jelly`, `SAR/ServiceAccount/index.jelly` (overview: id, status, scope, static-token metadata) and `SAR/ServiceAccount/configure.jelly`. Owner controls render only with Item/Configure
- [X] T040 [P] [US1] Create `SAR/ServiceAccount/tokens.jelly` (static-token list: name, expiry, last use, use count; create button)
- [X] T041 [P] [US1] Implement the scope editor (FR-004 permission checkboxes, *Add folder* picker that calls `autoCompleteFolder`, first grant locked to the own folder) in `JS/scope-editor.js`, and wire it from `JS/index.js`
- [X] T042 [P] [US1] Implement the copy-once token dialog (uses `src/main/js/components/dialogs`; the value is discarded on close) in `JS/token-dialog.js`
- [X] T043 [P] [US1] Vitest tests for the scope editor and token dialog in `src/test/js/service-accounts-scope-editor.test.js` and `src/test/js/service-accounts-token-dialog.test.js`

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

**Goal**: A pipeline exchanges its platform ID token at `/serviceAccountExchange/` for a short-lived `jsax_` token, using an ordered trust rule bound to providers, and uses it like a static token.

**Independent Test**: Register a provider through the Java API with a fake `JwksFetcher`. Add rule `main-deploy`. Mint test ID tokens with the test signer. A matching token yields `{token, expiresAt, account, rule}` and the returned token starts a build whose cause names provider, repository, branch, workflow and run id. Non-matching repository or branch, wrong audience, expired token, bad signature or an unregistered issuer are each refused with the documented error. Re-exchanging the same ID token succeeds.

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Create the test support classes `SAIT/support/FakeJwksFetcher.java` and `SAIT/support/TestIdTokenSigner.java` (generated RSA and EC keys; GitHub and GitLab claim sets; configurable `aud`/`exp`/`nbf`/`kid`/`alg`). Put shared claim fixtures in `SAUT/oidc/ClaimFixtures.java`
- [X] T045 [P] [US2] Unit tests for `Glob` (`*`, `**`, `?`, anchoring, case sensitivity, Repository first segment must be literal) in `SAUT/rules/GlobTest.java`
- [X] T046 [P] [US2] Unit tests for `ClaimNormalizer` (every row of contracts/claims-and-rule-matching.md, including tags, all PR-class events on both providers, missing Repository/run id, non-string claims) in `SAUT/oidc/ClaimNormalizerTest.java`
- [X] T047 [P] [US2] Unit tests for `RuleEvaluator` (all worked examples in contracts/claims-and-rule-matching.md, per-rule reasons, provider binding, FR-022) in `SAUT/rules/RuleEvaluatorTest.java`
- [X] T048 [P] [US2] Unit tests for `IdTokenVerifier` and `JsonWebKeys` (RS/PS/ES 256/384/512 pass; `none`, `HS256`, `crit`, mismatched `kty`/`alg`/`use`, RSA < 2048, oversized token, duplicate claims, expired, `nbf` with 60 s skew, wrong or array `aud`, trailing slash, unknown `kid`) in `SAUT/oidc/IdTokenVerifierTest.java`
- [X] T049 [P] [US2] Unit tests for `ExchangedTokenCodec` (round trip, tampered payload or MAC, truncation, wrong prefix, constant-time compare) in `SAUT/token/ExchangedTokenCodecTest.java`
- [X] T050 [P] [US2] Integration test covering US2 AS1–AS6 and FR-025–FR-030 (JSON and form bodies, 405/413/503 responses, no session or `Set-Cookie`, no crumb needed, cookies ignored, unknown account gives the same body as no matching rule, mirrored-repository rule across GitHub and GitLab) in `SAIT/KeylessExchangeTest.java`

### Implementation for User Story 2

- [X] T051 [P] [US2] Create `SA/oidc/ProviderType.java`, `SA/oidc/WorkloadIdentityProvider.java` (abstract `Describable`), `SA/oidc/GitHubActionsProvider.java` and `SA/oidc/GitLabProvider.java`, implementing data-model.md `WorkloadIdentityProvider.id` (generated, stable), `WorkloadIdentityProvider.displayName`, `WorkloadIdentityProvider.issuerUrl` and `WorkloadIdentityProvider.type`
- [X] T052 [US2] Create `SA/oidc/WorkloadIdentityConfiguration.java` (`GlobalConfiguration`, category Security, `@Symbol("workloadIdentity")`) holding the provider list and data-model.md `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`, with lookup by issuer (exact match) and by id. Removing a provider strips it from every rule's `TrustRule.providerIds`. Depends on T051
- [X] T053 [P] [US2] Create `SA/oidc/JsonWebKeys.java` (JWK to RSA/EC `PublicKey`; rejects keys whose `use` is not `sig`, RSA < 2048 bits and unsupported curves)
- [X] T054 [US2] Create `SA/oidc/JwksFetcher.java` (internal interface plus a default implementation that fetches discovery and JWKS via `ProxyConfiguration.newHttpClient()` with a 10 s timeout, HTTPS only, and requires the discovery `issuer` to equal the configured issuer) and `SA/oidc/JwksCache.java` (in-memory `kid` → key map with `lastFetchOk`, `lastFetchError`, `lastAttempt`, `lastUnknownKidRefresh`; single-flight unknown-`kid` refresh at most once per minute per provider (FR-016); last good JWKS persisted to `workload-identity/jwks/<provider-id>.json` and used only when no fetch has succeeded since). Add the `@Restricted` test setter for the fetcher. Depends on T052, T053
- [X] T055 [US2] Create `SA/oidc/IdTokenVerifier.java` implementing FR-026 and research R-4 (compact JWS, `json-lib`, `java.security.Signature`, JOSE→DER conversion for ES, 60 s skew, audience = root URL, structured failure codes matching contracts/token-exchange-api.md). Depends on T054
- [X] T056 [P] [US2] Create `SA/oidc/NormalizedClaims.java` (data-model.md `NormalizedClaims` fields) and `SA/oidc/ClaimNormalizer.java` implementing FR-021 per provider type
- [X] T057 [P] [US2] Create `SA/rules/Glob.java` (anchored, case-sensitive, no regex) and `SA/rules/RuleCondition.java`
- [X] T058 [US2] Create `SA/rules/TrustRule.java` implementing data-model.md `TrustRule.uuid`, `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow` and `TrustRule.lifetimeMinutes` (validated against the current `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`), with `validate()`. `limitTo` is added in US4. Depends on T052, T057
- [X] T059 [US2] Create `SA/rules/RuleEvaluator.java`: ordered first match, provider binding (FR-020), the FR-022 pull-request guard (Event must be exactly the literal `pull_request`) and per-rule reason strings exactly as in contracts/claims-and-rule-matching.md. Add `matches(rule, recordedClaims)` for re-validation. Depends on T056, T058
- [X] T060 [P] [US2] Create `SA/token/ExchangedToken.java` (payload fields per data-model.md `ExchangedToken`: `v`, `jti`, `acct`, `acctUuid`, `rule`, `ruleName`, `prov`, `repo`, `branch`, `env`, `event`, `workflow`, `run`, `scope`, `iat`, `exp`) and `SA/token/ExchangedTokenCodec.java` (`jsax_` + base64url JSON + `.` + base64url HMAC-SHA256 using `HMACConfidentialKey(ExchangedTokenCodec.class, "mac", 32)`)
- [X] T061 [US2] Register the exchanged-token validator in `SA/auth/ServiceAccountTokenAuthenticator.java`, implementing FR-032 with in-memory checks only: MAC; `exp`; `iat + current max`; account exists with the same `uuid`, is enabled and `iat > disabledAt`; rule `uuid` present, provider still listed and `RuleEvaluator.matches` on the recorded claims; for Basic, the user name equals `acct`. Effective scope = recorded ∩ account's current scope (the rule *Limit to* is added in US4). Depends on T059, T060
- [X] T062 [US2] Create `SA/exchange/TokenExchangeService.java` (root URL check → verify → account lookup (unknown or disabled gives the same `no_matching_rule`) → normalize → evaluate → mint with lifetime = min(rule, controller max) → counters → history hook as a no-op until US5). Depends on T055, T059, T061
- [X] T063 [US2] Create `SA/exchange/TokenExchangeAction.java` (`UnprotectedRootAction` at `serviceAccountExchange`; POST only; JSON or form; body ≤ 32 KiB; ignores session, cookies and the authentication context; never creates a session; `Cache-Control: no-store`; error codes per contracts/token-exchange-api.md; 404 when the feature flag is off) and `SA/exchange/TokenExchangeCrumbExclusion.java`. Depends on T062
- [X] T064 [US2] Fill the exchanged-token fields of `ServiceAccountCause` from the `ServiceAccountAuthentication` payload in `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java` (FR-034)
- [X] T065 [US2] Add the rule CRUD endpoints `rules/add`, `rules/{r}/update`, `rules/{r}/delete`, `rules/reorder` (POST, owner, issuance check via `ScopeValidator`, `RULE_*` audit entries) to `SA/ServiceAccount.java`
- [X] T066 [P] [US2] Create `SAR/ServiceAccount/rules.jelly` and `SAR/rules/TrustRule/config.jelly`: provider multi-select with no preselection unless exactly one provider is registered, and a per-provider hint next to Repository showing the claim name (`repository` or `project_path`) (FR-020)
- [X] T067 [P] [US2] Add a minimal provider-list section `SAR/oidc/WorkloadIdentityConfiguration/config.jelly` and `SAR/oidc/GitHubActionsProvider/config.jelly` / `SAR/oidc/GitLabProvider/config.jelly` (display name, issuer URL), so providers can be registered from the security page. Presets and status are added in US6

**Checkpoint**: US1 and US2 work independently. Pipelines can call Jenkins without stored secrets (SC-006).

---

## Phase 5: User Story 3 - Disable, revoke and narrow take effect immediately (Priority: P1)

**Goal**: Disable, re-enable, delete, static-token revocation, scope narrowing, and rule deletion or change take effect on the very next request, for both token types.

**Independent Test**: With a static and an exchanged token: disable → both get 401 and the exchange is refused. Re-enable → the static token works, the old exchanged token stays refused and a new exchange works. Remove Item/Build → the next build with the exchanged token gets 403. Delete the rule → 401. Revoke one static token → refused while the others keep working. Delete and recreate the account with the same name → the old tokens are refused.

### Tests for User Story 3 ⚠️

- [X] T068 [P] [US3] Integration test covering US3 AS1–AS6, FR-006, FR-007, FR-011, FR-032 and SC-005 in `SAIT/RevocationTest.java`
- [X] T069 [P] [US3] Integration test for folder lifecycle: rename or move (id and grants follow; old exchanged tokens refused; static tokens keep working) and grant-folder delete (a grant is not inherited by a recreated folder) in `SAIT/ServiceAccountFolderLifecycleTest.java`

### Implementation for User Story 3

- [X] T070 [US3] Add the `disable` and `enable` endpoints (POST, owner) to `SA/ServiceAccount.java`, setting data-model.md `ServiceAccount.enabled` and `ServiceAccount.disabledAt` per the state-transition table, with `DISABLED`/`ENABLED` audit entries
- [X] T071 [US3] Add `doDelete` (POST, owner) to `SA/ServiceAccount.java`: remove the directory and the backing user through `ServiceAccountRegistry.remove`, so the old `uuid` never matches again
- [X] T072 [US3] Add `tokens/revoke` (POST, owner, `uuid`) to `SA/ServiceAccount.java`. It removes the hash from `StaticTokens`, records a `TOKEN_REVOKED` audit entry, and takes effect on the next request (FR-011)
- [X] T073 [US3] Add an `onAccountChanged(account)` notification to `SA/ServiceAccountRegistry.java`. It runs on every disable, scope, rule, delete and rename change and is what the reuse cache (US7) subscribes to. Make all mutations replace the in-memory account atomically so the next request sees the change
- [X] T074 [US3] Extend `SA/ServiceAccountItemListener.java` with `onLocationChanged` (re-key accounts owned by the moved subtree to new ids, replace the backing users, rewrite grant folder names on every account, `RENAMED` audit) and `onDeleted` (drop owned accounts and their backing users, remove grants on the deleted subtree from all accounts and save) per research R-17
- [X] T075 [P] [US3] Create `SAR/ServiceAccount/disable.jelly` and `SAR/ServiceAccount/delete.jelly` confirmation views, and add revoke buttons to `SAR/ServiceAccount/tokens.jelly`

**Checkpoint**: Turn-off controls are effective on the next request (SC-005).

---

## Phase 6: User Story 4 - Pull requests can't deploy (Priority: P1)

**Goal**: Pull-request and merge-request pipelines match only rules with an explicit `pull_request` Event, and tokens issued through a rule's *Limit to* carry only that narrower scope.

**Independent Test**: With `main-deploy` (no Event) and `pr-checks` (Event `pull_request`, Limit to Item/Read+Build on `team-payments/pr-checks`), a PR into `main` matches only `pr-checks`, and its token is refused on `team-payments/deploy`. With only `main-deploy`, PR and MR exchanges get `no_matching_rule`.

### Tests for User Story 4 ⚠️

- [X] T076 [P] [US4] Integration test covering US4 AS1–AS5, FR-022, FR-023 and SC-004 (GitHub `pull_request`/`pull_request_target` into `main`, GitLab `merge_request_event`, Limit-to enforcement, narrowing Limit to after issue) in `SAIT/PullRequestIsolationTest.java`
- [X] T077 [P] [US4] Unit tests for Limit-to validation (must be a subset of the account scope; FR-008 per grant) and the three-way intersection in `SAUT/rules/TrustRuleLimitToTest.java`

### Implementation for User Story 4

- [X] T078 [US4] Add data-model.md `TrustRule.limitTo` to `SA/rules/TrustRule.java` (nullable `Scope`; must be a subset of the account scope; checked by `ScopeValidator` on save)
- [X] T079 [US4] In `SA/exchange/TokenExchangeService.java`, use the rule's *Limit to* (or the account scope) as the token's recorded scope. In `SA/auth/ServiceAccountTokenAuthenticator.java`, intersect with the rule's current *Limit to* on every request (FR-032)
- [X] T080 [P] [US4] Add the *Limit to* scope editor and Event help ("pull-request runs only match rules whose Event is exactly `pull_request`") to `SAR/rules/TrustRule/config.jelly`, reusing `JS/scope-editor.js`

**Checkpoint**: All P1 stories are complete. This is the minimum secure release of keyless access.

---

## Phase 7: User Story 5 - Self-service debugging of failed exchanges (Priority: P2)

**Goal**: Folder members can see the last 200 exchange attempts with per-rule reasons and decoded claims (never signatures), and can re-test an attempt or a pasted ID token in the Rule tester without issuing a token.

**Independent Test**: Cause a failed exchange. As `priya` (Item/Read only), the history shows the attempt with reasons and claims, and no signature appears anywhere. The tester run on that entry shows the matching rule, labelled "signature verified at the time of the original attempt", and adds no history entry. Owner controls are absent, and POSTing to them returns 403.

### Tests for User Story 5 ⚠️

- [X] T081 [P] [US5] Unit tests for the `ExchangeHistory` ring buffer (200 entries, oldest dropped, the signature segment never present, raw claims ≤ 16 KiB, 20-per-minute limit for unverified entries) in `SAUT/exchange/ExchangeHistoryTest.java`
- [X] T082 [P] [US5] Integration test covering US5 AS1–AS5 and FR-035–FR-037 (member read-only access; tester by pasted token and by history reference; candidate rule; no token issued; no history written) in `SAIT/ExchangeHistoryAndTesterTest.java`

### Implementation for User Story 5

- [X] T083 [P] [US5] Create `SA/exchange/ExchangeHistoryEntry.java` implementing data-model.md `ExchangeHistoryEntry.id`, `ExchangeHistoryEntry.time`, `ExchangeHistoryEntry.providerId`, `ExchangeHistoryEntry.result`, `ExchangeHistoryEntry.failureStep`, `ExchangeHistoryEntry.matchedRule`, `ExchangeHistoryEntry.ruleReasons`, `ExchangeHistoryEntry.normalizedClaims`, `ExchangeHistoryEntry.rawHeader`, `ExchangeHistoryEntry.rawClaims` and `ExchangeHistoryEntry.signatureVerified`
- [X] T084 [US5] Create `SA/exchange/ExchangeHistory.java` (in-memory ring buffer persisted to `<account dir>/exchange-history.xml` through the debounced saver; rate limit for unverified entries per research R-12). Wire it into the history hook of `SA/exchange/TokenExchangeService.java`, and log failed exchanges at FINE on `jenkins.security.serviceaccounts.exchange` (FR-041). Depends on T083
- [X] T085 [US5] Create `SA/exchange/RuleTester.java` implementing FR-036 (pasted token goes through `IdTokenVerifier`; a history reference re-evaluates the stored claims with the verification note; optional unsaved candidate rule; never mints, records history or counts metrics). Expose `history/`, `history/{entryId}/`, `tester/` and `tester/test` (POST, Member) from `SA/ServiceAccount.java`
- [X] T086 [P] [US5] Create `SAR/ServiceAccount/history.jelly`, `SAR/exchange/ExchangeHistoryEntry/index.jelly` and `SAR/ServiceAccount/tester.jelly`
- [X] T087 [P] [US5] Implement the rule tester form (paste token or pick a history entry, edit a candidate rule, render the result) in `JS/rule-tester.js`, with vitest tests in `src/test/js/service-accounts-rule-tester.test.js`
- [X] T088 [US5] Audit the account views `SAR/ServiceAccountsAction/index.jelly`, `SAR/ServiceAccount/*.jelly` and the endpoints in `SA/ServiceAccount.java` so that every create/edit/disable/delete/rule/token control is hidden without Item/Configure and every such endpoint checks it server-side (FR-037)

**Checkpoint**: Members can debug failed exchanges themselves (SC-011).

---

## Phase 8: User Story 6 - Administrator registers identity providers (Priority: P2)

**Goal**: Administrators add GitHub Actions and GitLab presets with one click, see key-fetch status, set the controller maximum lifetime, see every account on the controller, and can configure all of it through configuration-as-code.

**Independent Test**: With no providers, an exchange gets `issuer_not_registered`. Add the GitHub Actions preset, save, and the status shows keys fetched (via the fake fetcher) or a clear error. Lowering the maximum to 2 h caps new tokens and rejects older tokens after 2 h. `/manage/serviceAccounts/` lists accounts from several folders with folder, status and last use.

### Tests for User Story 6 ⚠️

- [X] T089 [P] [US6] Integration test covering US6 AS1–AS4 and FR-014–FR-018 (HTTPS-only issuer, discovery issuer mismatch, proxy use, lowered max lifetime against existing tokens, admin-only list and counters in `api/json`) in `SAIT/WorkloadIdentityProvidersTest.java`
- [X] T090 [P] [US6] Configuration-as-code test (import and export of `security.workloadIdentity` and `security.serviceAccounts`; non-destructive upsert; deferred reconciliation when the folder is created later; global permission or wrong first grant is an error; static tokens never exported) in `SAIT/ServiceAccountsCasCTest.java`

### Implementation for User Story 6

- [X] T091 [US6] Add presets (GitHub Actions `https://token.actions.githubusercontent.com`, GitHub Enterprise Server, GitLab.com `https://gitlab.com`, GitLab self-managed), validation (data-model.md `WorkloadIdentityProvider.issuerUrl` and `WorkloadIdentityProvider.displayName` uniqueness), synchronous fetch on save with per-provider status, and `doCheckIssuer` (*Test connection*) to `SA/oidc/WorkloadIdentityConfiguration.java` and the provider descriptors in `SA/oidc/GitHubActionsProvider.java` / `SA/oidc/GitLabProvider.java`
- [X] T092 [US6] Validate data-model.md `WorkloadIdentityConfiguration.maxTokenLifetimeMinutes` in `SA/oidc/WorkloadIdentityConfiguration.java`, and expose it with presets and status in `SAR/oidc/WorkloadIdentityConfiguration/config.jelly`
- [X] T093 [P] [US6] Create `SA/oidc/JwksRefreshWork.java` (`AsyncPeriodicWork`, hourly refresh of every provider, FR-015)
- [X] T094 [P] [US6] Create `SA/oidc/StaleProviderKeysMonitor.java` (`AdministrativeMonitor` for providers whose refresh has been failing for more than 24 h) with `SAR/oidc/StaleProviderKeysMonitor/message.jelly`
- [X] T095 [US6] Create `SA/ServiceAccountsManagementLink.java` (`ManagementLink`, category SECURITY, `Jenkins.ADMINISTER`) listing every account (id, folder, status, last use) and exposing `ServiceAccountMetrics` counters as `@Exported` (FR-038, FR-042), with `SAR/ServiceAccountsManagementLink/index.jelly`
- [X] T096 [US6] Create `SA/ServiceAccountsConfiguration.java` (`@Symbol("serviceAccounts")`, UI-less, `ServiceAccountDeclaration` list) with the bindings per contracts/configuration-as-code.md. Accept permissions as `Group/Name` or full ids and providers by display name or issuer URL. Enforce FR-003/FR-004 and rule validation but not FR-008. Persist the declarations, reconcile them in `SA/ServiceAccountItemListener.java` on `onLoaded`/`onCreated`, and set data-model.md `ServiceAccount.managedByCasC` with a `CASC_APPLIED` audit entry. Add `@DataBoundSetter`/`@Symbol` (`gitHubActions`, `gitLab`, `maxTokenLifetime`) to the classes in `SA/oidc/`

**Checkpoint**: Provider administration and configuration-as-code are complete.

---

## Phase 9: User Story 7 - Matrix fan-out and long releases (Priority: P2)

**Goal**: 256 concurrent exchanges from one run all succeed and share a few tokens, a token with less than 10 minutes left is replaced, and a 12-hour token survives a controller restart.

**Independent Test**: Fire 256 parallel exchanges with identical context in under a minute: all return 200 with few distinct tokens. A different rule, scope, branch or run never gets the same token. Restart with a 12 h token: it still works.

### Tests for User Story 7 ⚠️

- [X] T097 [P] [US7] Unit tests for `ExchangedTokenCache` (context key per FR-029; the 10-minute threshold; single mint under concurrency; per-account invalidation) in `SAUT/token/ExchangedTokenCacheTest.java`
- [X] T098 [P] [US7] Integration test with 256 parallel exchanges (SC-008) and token separation across rules, runs and branches in `SAIT/ExchangeConcurrencyTest.java`
- [X] T099 [P] [US7] Restart test using `RealJenkinsExtension` (a 12 h token still works after restart; refused if the account was disabled, narrowed or deleted in the meantime; SC-009) in `SAIT/ExchangedTokenRestartTest.java`
- [X] T100 [P] [US7] Hot-path I/O test (4,000 authenticated calls; 0 `XmlFile` reads or writes; 0 `SaveableListener` events; SC-010) in `SAIT/HotPathIoTest.java`
- [X] T101 [P] [US7] Latency test tagged `@Tag("performance")` (p95 exchange < 150 ms with cached keys; SC-007) in `SAIT/ExchangeLatencyTest.java`

### Implementation for User Story 7

- [X] T102 [US7] Create `SA/token/ExchangedTokenCache.java` (`ConcurrentHashMap.compute` keyed on account uuid, rule uuid, provider id, normalized claims, run id and effective-scope hash; returns a cached token only if at least 10 min remain and it still validates; memory only). Subscribe it to `ServiceAccountRegistry.onAccountChanged` to clear per account
- [X] T103 [US7] Use `ExchangedTokenCache` in `SA/exchange/TokenExchangeService.java` (result `REUSED` versus `ISSUED` in counters and history)
- [X] T104 [US7] Show active exchanged-token contexts (context and expiry, never values) on `SAR/ServiceAccount/index.jelly` from `ExchangedTokenCache` (FR-037)

**Checkpoint**: The operational scale requirements are met.

---

## Phase 10: User Story 8 - Import an existing bot user (Priority: P3)

**Goal**: An administrator converts a legacy bot user into a service account in a chosen folder, using a proposed scope limited to the FR-004 permissions the user holds there, and the user is left unchanged.

**Independent Test**: Import `deploy-bot` (Item/Read, Item/Build, Overall/Administer) into `team-payments`. The proposal is exactly Item/Read and Item/Build on `team-payments`. After saving, `deploy-bot`, its API tokens and its permissions are unchanged.

### Tests for User Story 8 ⚠️

- [X] T105 [P] [US8] Integration test covering US8 AS1–AS2 and FR-040 in `SAIT/ServiceAccountImportTest.java`

### Implementation for User Story 8

- [X] T106 [US8] Create `SA/ServiceAccountImporter.java` (proposes a scope by evaluating each `ServiceAccounts.ALLOWED_PERMISSIONS` entry for the user via `ACL.hasPermission2(user.impersonate2(), …)` on the target folder; never modifies the user; creates through the registry with FR-003/FR-004 validation and an `IMPORTED` audit entry)
- [X] T107 [US8] Add `import`, `importPropose` and `importSubmit` (admin, POST for state changes) to `SA/ServiceAccountsManagementLink.java` with `SAR/ServiceAccountsManagementLink/import.jelly`, reusing `JS/scope-editor.js`

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, run-as behaviour, documentation and validation that span stories

- [X] T108 [P] Security test suite: no session for token or exchange requests, crumb behaviour, security-realm login named like an account gains nothing, legacy and user API tokens refused on backing records, `User.impersonate2()` returns current scope, authorize-as-triggering-user build gets no more than the current scope, `alg` tricks, unknown-`kid` refresh rate limit, unknown account indistinguishable from no rule. In `SAIT/ServiceAccountSecurityTest.java`
- [X] T109 Make `User.impersonate2()` return an `IMPERSONATED` `ServiceAccountAuthentication` with the account's current scope for backing records in `core/src/main/java/hudson/model/User.java` (FR-034, research R-11)
- [X] T110 [P] Add i18n review: move all remaining literal strings in `SA/**/*.java` and `SAR/**/*.jelly` to `SAR/Messages.properties` / `${%…}` and add `help-*.html` files for the scope editor, rule fields and maximum lifetime under `SAR/`
- [X] T111 [P] Add `@since TODO` Javadoc to the public API `SA/ServiceAccountCause.java` and `SA/ServiceAccountAuthentication.java`, and add `package-info.java` Javadoc that summarizes the security model in `SA/package-info.java`
- [X] T112 Run `mvn spotless:apply`, `yarn lint` and `mvn spotless:check` from the repository root and fix the findings in the touched files
- [X] T113 Run `mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**'`, `mvn -pl test test -Dtest='jenkins.security.serviceaccounts.**'` and `yarn test`, then walk through manual scenarios 1–7 of `specs/001-service-accounts-keyless-access/quickstart.md` with `-Djenkins.security.serviceaccounts.ServiceAccounts.enabled=true`
- [X] T114 Prepare the security-team review package for research R-9–R-13 (threat summary, test mapping) as the description of the pull request. No repository file is added

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup and BLOCKS all user stories
- **US1 (Phase 3)**: depends on Foundational. This is the MVP
- **US2 (Phase 4)**: depends on Foundational. It reuses `ScopeValidator` (T032) for the rule issuance check and `ServiceAccountCause` (T035) for attribution, so start it after T032 and T035 or implement those first
- **US3 (Phase 5)**: depends on US1 (static tokens) and US2 (exchanged tokens) for its full test. Disable/enable/delete alone only needs Foundational
- **US4 (Phase 6)**: depends on US2 (rules, exchange)
- **US5 (Phase 7)**: depends on US2 (exchange service, verifier, evaluator)
- **US6 (Phase 8)**: depends on US2 (provider model). The CasC part (T096) also depends on US1/US2 validation
- **US7 (Phase 9)**: depends on US2 and on US3's `onAccountChanged` (T073)
- **US8 (Phase 10)**: depends on US1 (`ScopeValidator`, scope editor) and US6 (management link T095)
- **Polish (Phase 11)**: depends on all included stories

### User Story Dependency Graph

```text
Setup → Foundational ─┬─► US1 (MVP) ─────────────┬─► US3 ─► US7
                      │                          │
                      └─► US2 ─┬─► US4           │
                               ├─► US5           │
                               ├─► US6 ─► US8 ◄──┘
                               └─► US3
```

Release gate: US1–US4 (all P1) must ship together for keyless access. US1 alone can ship as a static-token-only increment.

### Within Each User Story

- Tests are written first and fail
- Models → validators/services → endpoints → views/JS
- A story is complete before the next priority starts (in single-developer order)

---

## Parallel Opportunities

- Setup: T003, T004 and T005 in parallel after T001/T002
- Foundational: tests T006–T008 in parallel. Then T009, T015, T017, T020, T025 and T026 in parallel. T019 touches 8 core files and should be one change
- US1: T027–T031 in parallel. Then T035, T039–T043 in parallel once T032–T034 are in place
- US2: T044–T050 in parallel. T051, T053, T056, T057 and T060 in parallel. Then T052 → T054 → T055, and T058 → T059 → T061 → T062 → T063
- US3–US8: all test tasks marked [P] in parallel. US4, US5 and US6 can proceed in parallel after US2 (different files, except `TokenExchangeService.java`, so sequence T079, T084 and T103)

## Parallel Example: User Story 1

```bash
# Tests first (all fail):
Task: "Unit tests for ScopeValidator in core/src/test/java/jenkins/security/serviceaccounts/ScopeValidatorTest.java"
Task: "Unit tests for static tokens in core/src/test/java/jenkins/security/serviceaccounts/token/StaticTokensTest.java"
Task: "Integration test US1 in test/src/test/java/jenkins/security/serviceaccounts/FolderOwnerServiceAccountTest.java"
Task: "Scope enforcement test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountScopeEnforcementTest.java"
Task: "CLI test in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCliTest.java"

# After ScopeValidator/StaticTokens are in place, the UI in parallel:
Task: "Views in core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsAction/*.jelly"
Task: "Scope editor in src/main/js/pages/service-accounts/scope-editor.js"
Task: "Token dialog in src/main/js/pages/service-accounts/token-dialog.js"
```

## Parallel Example: User Story 2

```bash
Task: "GlobTest in core/src/test/java/jenkins/security/serviceaccounts/rules/GlobTest.java"
Task: "ClaimNormalizerTest in core/src/test/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizerTest.java"
Task: "IdTokenVerifierTest in core/src/test/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifierTest.java"
Task: "ExchangedTokenCodecTest in core/src/test/java/jenkins/security/serviceaccounts/token/ExchangedTokenCodecTest.java"
Task: "JsonWebKeys in core/src/main/java/jenkins/security/serviceaccounts/oidc/JsonWebKeys.java"
Task: "Glob + RuleCondition in core/src/main/java/jenkins/security/serviceaccounts/rules/"
Task: "ExchangedToken + codec in core/src/main/java/jenkins/security/serviceaccounts/token/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1): folder-owned accounts, scopes and static tokens
3. **STOP and VALIDATE**: run `FolderOwnerServiceAccountTest`, `ServiceAccountScopeEnforcementTest` and `ServiceAccountCliTest`, plus quickstart scenario 1
4. Can be demoed behind the feature flag

### Incremental Delivery

1. Setup + Foundational → foundation
2. US1 → static-token MVP
3. US2 + US4 → keyless access with the pull-request guarantee (never ship US2 to users without US4's tests passing)
4. US3 → immediate turn-off (completes the P1 security set)
5. US5, US6, US7 → adoption, administration, scale (P2)
6. US8 → migration helper (P3)
7. Polish → security review, lint, quickstart validation, then flip the feature flag default for the release

### Parallel Team Strategy

After Foundational: developer A takes US1 then US3, developer B takes US2 then US4, developer C takes US6 (after US2's T051/T052) then US5 and US7. US8 follows US1 and US6.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- The [Story] label maps each task to a spec.md user story for traceability
- Constrained fields are cited as `data-model.md` `Entity.field`. The constraints themselves live in data-model.md
- Make sure tests fail before implementing. Commit after each task or logical group
- Never log, store or render token values, hashes or ID-token signatures

## Decisions made during implementation

Nobody was available to answer questions during `/speckit-implement`, so these choices were made and recorded here:

- **Service accounts never manage service accounts.** `ServiceAccount.checkOwner()` refuses any request authenticated as a service account, even if its scope includes Item/Configure on the owner folder. This keeps a leaked token from minting more tokens or widening rules.
- **Backing user records are protected.** `ServiceAccountACL` denies `Jenkins.ADMINISTER` on a backing `User` for everyone except `SYSTEM`, the security realm refuses to load or create users with a service-account id, and `BasicApiTokenHelper` never accepts legacy or user API tokens for them.
- **Rule editing uses plain forms.** The rule list (`rules.jelly`) posts ordinary forms (add, update, delete, move up/down) to the JSON-capable endpoints in `ServiceAccount.Rules`. The same endpoints accept `application/json`, which the tests and scripts use. `Forms.read` accepts JSON bodies, structured forms (`json` parameter) and plain parameters.
- **Help files live with `ServiceAccountsConfiguration`.** The scope and rule pages are not `Describable`, so their `help-*.html` files sit under `SAR/ServiceAccountsConfiguration/` and are served at `/descriptor/jenkins.security.serviceaccounts.ServiceAccountsConfiguration/help/<topic>`.
- **Provider presets are buttons.** On the security page, presets call `WorkloadIdentityConfiguration/addPreset` through `JS/admin.js`; the hetero-list remains available for full control. The import page in *Manage Jenkins » Service Accounts* uses the same bundle to call `importPropose`.
- **Exchange history entries resolve their account from the request.** `ExchangeHistoryEntry.getAccount()` uses the Stapler ancestor so the entry page can show the account side panel without storing a back-reference.
- **Test-only hooks are static, non-final fields** (`ServiceAccounts.ENABLED`, `ScopeValidator.environment`, `JwksCache.setFetcher`, `ServiceAccountRegistry.SAVE_DELAY_MS`, the codec MAC injection in `ExchangedTokenCodec`) and are `@Restricted(NoExternalUse.class)`.
- **Ancestor folders allow Item/Discover as well as Item/Read.** Without Discover on the folders above a granted folder, Jenkins answers 404 for every item below them, both through the remote API and the CLI.
- **Workload identity is configured before service accounts.** `WorkloadIdentityConfiguration` has `@Extension(ordinal = 100)` so that a single configuration-as-code file can declare providers and the rules that reference them.
- **Test dependencies.** `test/pom.xml` adds `configuration-as-code` (test scope) and raises `bouncycastle-api` to the version it requires.
- **Static analysis.** `PATH_TRAVERSAL_IN` is suppressed with a justification where account names (validated against `ServiceAccount.NAME`) or provider ids (restricted to `[A-Za-z0-9._-]`) build file paths. `EQ_OVERRIDING_EQUALS_NOT_SYMMETRIC` is suppressed on `ServiceAccountCause`, because keyless runs with different claims must stay separate causes.
- **T114** (security-review package) is pull-request text only. Its content is in the completion report of this implementation run; no repository file was added.
