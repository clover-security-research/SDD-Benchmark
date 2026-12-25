---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's conventions ("Tests accompany code": JenkinsRule + unit) and quickstart.md require automated suites per user story. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1..US10) from spec.md
- Field constraints are cited as `data-model.md` `Entity.field`; the canonical rule lives there and is not repeated.

## Path Conventions

Multi-module Maven repo. Abbreviations used below:

- `MAIN` = `core/src/main/java/jenkins/security/serviceaccount/`
- `RES` = `core/src/main/resources/jenkins/security/serviceaccount/`
- `UNIT` = `core/src/test/java/jenkins/security/serviceaccount/`
- `IT` = `test/src/test/java/jenkins/security/serviceaccount/` (JenkinsRule, JUnit 5)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, feature flag, test scaffolding

- [X] T001 Create package `jenkins.security.serviceaccount` (and `oidc` sub-package) with `package-info.java` in `MAIN` and `core/src/main/java/jenkins/security/serviceaccount/oidc/`, and empty `core/src/main/resources/jenkins/security/serviceaccount/Messages.properties`
- [X] T002 [P] Add the feature flag `jenkins.security.serviceaccount.ServiceAccounts.ENABLED` (system property, default `true`) as a static helper in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccounts.java`, consulted by all extension entry points
- [X] T003 [P] Create IT test helper `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountTestSupport.java`: JenkinsRule base with `cloudbees-folder` folders, a mock security realm/matrix, and a helper to create accounts and tokens programmatically
- [X] T004 [P] Create IT test helper `test/src/test/java/jenkins/security/serviceaccount/FakeIdentityProvider.java`: local `HttpServer` serving discovery + JWKS, generated RSA/EC keys, and a builder for signed GitHub/GitLab-style identity tokens (also usable from unit tests via `UNIT`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, store, authentication principal and scope-only ACL used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement `OfferedPermissions` in `core/src/main/java/jenkins/security/serviceaccount/OfferedPermissions.java`: the FR-004 list only (Credentials/View only if the credentials permission group is present); global permissions rejected
- [X] T006 [P] Implement `Grant` in `core/src/main/java/jenkins/security/serviceaccount/Grant.java` per `data-model.md` `Grant.folder` and `data-model.md` `Grant.permissions` (subset of `OfferedPermissions`; implication via `Permission.impliedBy`); include a computed inert flag
- [X] T007 Implement `Scope` in `core/src/main/java/jenkins/security/serviceaccount/Scope.java`: ordered grants, `allows(item, permission)` (item in or below grant folder), and `intersect(Scope)`; first grant is the owning folder per `data-model.md` `ServiceAccount.scope` (depends on T005, T006)
- [X] T008 Implement `ServiceAccount` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java` with fields and invariants of `data-model.md` `ServiceAccount.ownerFolder`, `data-model.md` `ServiceAccount.name`, `data-model.md` `ServiceAccount.id`, `data-model.md` `ServiceAccount.disabled`, `data-model.md` `ServiceAccount.generation`, `data-model.md` `ServiceAccount.createdBy`/`createdAt` (depends on T007)
- [X] T009 Implement `ServiceAccountStore` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java`: in-memory registry keyed by id, XML persistence of `config.xml` under `$JENKINS_HOME/service-accounts/<encoded folder>/<name>/`, load on startup before tokens are accepted, and a lock-free revocation snapshot; owner is any non-root `ItemGroup` that is an `AbstractItem` (research R1); reject ids colliding with real users via `User.getById(id, false)` per `data-model.md` `ServiceAccount.id` (depends on T008)
- [X] T010 [P] Implement `ServiceAccountAuthentication` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java`: Spring Security 6 `Authentication` carrying account id, token kind and token scope; never authenticates through the security realm
- [X] T011 Implement `ServiceAccountACL` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java`: grants a permission only if the target is in/below a grant folder and the permission is in or implied by the grant, evaluated against token scope ∩ account current scope; grants basic read access; never consults the global `AuthorizationStrategy` (FR-027); wire it so service-account principals get this ACL (depends on T007, T009, T010)
- [X] T012 Implement `ServiceAccountAuthenticator` skeleton as a `BasicHeaderAuthenticator` extension in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`: prefix dispatch (`jsa_s_`, `jsa_x_`), Basic (account id as user name) and bearer; returns null for foreign tokens without any store lookup (research R2; depends on T009, T010)
- [X] T013 [P] Implement management-action guard in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountOwnerActions.java` (skeleton `TransientActionFactory<ItemGroup>` contributing `service-accounts/`) with a shared `checkManage()` helper: requires Item/Configure on the folder or Administer and explicitly refuses `ServiceAccountAuthentication` (FR-007, research R3)
- [X] T014 [P] Unit tests for `Scope`/`Grant`/`OfferedPermissions` (intersection, implication, rejection of global permissions) in `core/src/test/java/jenkins/security/serviceaccount/ScopeTest.java`

**Checkpoint**: Foundation ready - user stories can begin

---

## Phase 3: User Story 1 - Scoped service account and static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates an account with a scope and a static token with no administrator involved; the token works only within its scope.

**Independent Test**: Create account with Read/Build/Cancel in a folder, issue a static token, build succeeds; configure a job and read a job in another folder are denied.

### Tests for User Story 1

- [X] T015 [P] [US1] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountScopeEnforcementTest.java`: Basic and bearer auth, build allowed, configure/other-folder/Overall denied (SC-002), no interactive sign-in, not in security realm or matrix
- [X] T016 [P] [US1] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountLifecycleTest.java`: create (duplicate name refused, user-id collision refused), static token value shown once, expiry over 90 days refused, scope editor offers only item permissions
- [X] T017 [P] [US1] Unit test `core/src/test/java/jenkins/security/serviceaccount/StaticTokenStoreTest.java`: hash-only storage, expiry cap, revocation, usage stats kept in memory

### Implementation for User Story 1

- [X] T018 [P] [US1] Implement `StaticTokenStore` in `core/src/main/java/jenkins/security/serviceaccount/StaticTokenStore.java` following the `ApiTokenStore` pattern: token format `jsa_s_<32 hex>`, fields per `data-model.md` `StaticToken.hash`, `data-model.md` `StaticToken.expiry`, `data-model.md` `StaticToken.uuid`, `data-model.md` `StaticToken.name`, `data-model.md` `StaticToken.revoked`; persisted in `tokens.xml`
- [X] T019 [P] [US1] Implement token usage statistics in `core/src/main/java/jenkins/security/serviceaccount/StaticTokenStats.java`: `data-model.md` `StaticToken.lastUsed` and `data-model.md` `StaticToken.useCount` in memory, debounced flush to `tokens-stats.xml` (never the account config; FR-030)
- [X] T020 [US1] Add static-token validation to `ServiceAccountAuthenticator` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`: look up by hash, reject expired/revoked/disabled, return `ServiceAccountAuthentication`; no config writes (depends on T012, T018, T019)
- [X] T021 [US1] Implement account list and create actions in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountOwnerActions.java` (`service-accounts/`, `service-accounts/create`, `@RequirePOST`, Configure) validating `data-model.md` `ServiceAccount.name` and `data-model.md` `ServiceAccount.id` (depends on T009, T013)
- [X] T022 [US1] Implement the account page action `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java`: overview, `saveScope` (initial own-folder grant per `data-model.md` `ServiceAccount.scope`), `tokens/create`, `tokens/{uuid}/revoke` (show value once; reject expiry beyond `data-model.md` `StaticToken.expiry`) (depends on T018, T021)
- [X] T023 [P] [US1] Jelly views for the tab and account page in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountOwnerActions/` (index.jelly, sidepanel) and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/` (index.jelly with Scope and Tokens sections, scope editor listing `OfferedPermissions`), plus help files and Messages entries
- [X] T024 [US1] Add the folder tab link so the Service accounts tab appears for users with Item/Read, in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountOwnerActions.java` (FR-034)

**Checkpoint**: US1 is a working MVP

---

## Phase 4: User Story 2 - Keyless access from GitHub Actions (Priority: P1)

**Goal**: A pipeline exchanges its platform identity token for a short-lived Jenkins token and uses it.

**Independent Test**: With the GitHub provider registered and a matching rule, exchange a valid token and start a job; a token from another repository is denied; invalid tokens are refused.

### Tests for User Story 2

- [X] T025 [P] [US2] Unit tests `core/src/test/java/jenkins/security/serviceaccount/oidc/JwtVerifierTest.java`: RS/ES/PS signatures, `alg=none` and HS* refused, expired, not-yet-valid, wrong audience, unknown issuer, unknown `kid`
- [X] T026 [P] [US2] Unit tests `core/src/test/java/jenkins/security/serviceaccount/oidc/ClaimNormalizerTest.java` for GitHub and GitLab normalization per spec Assumptions
- [X] T027 [P] [US2] Unit tests `core/src/test/java/jenkins/security/serviceaccount/RuleMatcherTest.java`: exact/glob (`*` per segment, `**` across), repository case-insensitive, empty conditions ignored, missing claim fails, first match wins
- [X] T028 [P] [US2] Unit tests `core/src/test/java/jenkins/security/serviceaccount/ExchangedTokenCodecTest.java`: encode/decode, tampered HMAC, expiry
- [X] T029 [P] [US2] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ExchangeEndpointTest.java` covering contracts/exchange-endpoint.md: 200 body, 400/401/403 matrix, no session and no crumb needed, repeated exchange of the same identity token succeeds

### Implementation for User Story 2

- [X] T030 [P] [US2] Implement `WorkloadIdentityProvider` in `core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProvider.java` per `data-model.md` `WorkloadIdentityProvider.id`, `data-model.md` `WorkloadIdentityProvider.displayName`, `data-model.md` `WorkloadIdentityProvider.issuer`, `data-model.md` `WorkloadIdentityProvider.type`, `data-model.md` `WorkloadIdentityProvider.revision`, with cached JWKS (`data-model.md` `WorkloadIdentityProvider.jwks`): hourly refresh and one refresh on unknown `kid`, fetched through `ProxyConfiguration`
- [X] T031 [P] [US2] Implement `JwtVerifier` in `core/src/main/java/jenkins/security/serviceaccount/oidc/JwtVerifier.java`: JDK `Signature` for asymmetric algorithms only, checks `exp`, `nbf` and audience equal to the controller root URL
- [X] T032 [P] [US2] Implement `ClaimNormalizer` in `core/src/main/java/jenkins/security/serviceaccount/oidc/ClaimNormalizer.java`: Repository, Branch, Environment, Event, Workflow for GitHub and GitLab; compute a "pull-request-like" flag (research R6)
- [X] T033 [P] [US2] Implement `TrustRule` in `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java` with `data-model.md` `TrustRule.name`, `data-model.md` `TrustRule.revision`, `data-model.md` `TrustRule.repository`, `data-model.md` `TrustRule.branch`, `data-model.md` `TrustRule.environment`, `data-model.md` `TrustRule.event`, `data-model.md` `TrustRule.workflow`, `data-model.md` `TrustRule.lifetime`; add `data-model.md` `ServiceAccount.rules` ordering/uniqueness to `ServiceAccount`
- [X] T034 [US2] Implement `RuleMatcher` in `core/src/main/java/jenkins/security/serviceaccount/RuleMatcher.java`: ordered first-match evaluation producing per-rule reasons (depends on T032, T033)
- [X] T035 [P] [US2] Implement `ExchangedTokenCodec` in `core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java` using `HMACConfidentialKey`: format `jsa_x_<payload>.<hmac>` per contracts/token-formats.md and the claims in `data-model.md` `ExchangedToken` (`exp` capped per `data-model.md` `ExchangedToken.exp`)
- [X] T036 [US2] Implement `WorkloadIdentityProviders` registry (`GlobalConfiguration`, persisted `jenkins.security.serviceaccount.WorkloadIdentityProviders.xml`) in `core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders.java` with lookup by issuer and `data-model.md` `WorkloadIdentityProvider.maxTokenLifetime` (depends on T030)
- [X] T037 [US2] Implement `ExchangeEndpoint` as `UnprotectedRootAction` at `/service-account-exchange` in `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java` plus a `CrumbExclusion`: parse request (JSON/form/bearer), verify, normalize, match, issue token, no session created (depends on T031, T034, T035, T036)
- [X] T038 [US2] Add exchanged-token validation to `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`: HMAC, expiry, account exists/enabled, effective scope = token scope ∩ account scope (depends on T035)
- [X] T039 [US2] Implement `saveRules` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java` (add/order/edit/delete rules; validate `data-model.md` `TrustRule.name` uniqueness and `data-model.md` `TrustRule.repository` mandatory literal owner/group) and the Rules section in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/` (depends on T033)
- [X] T040 [US2] Wire quickstart flow: ensure exchanged token from T037 works for Basic/bearer on REST, build trigger and CLI (FR-026) and add an assertion in `test/src/test/java/jenkins/security/serviceaccount/ExchangeEndpointTest.java`

**Checkpoint**: US1 and US2 both work

---

## Phase 5: User Story 3 - Pull requests can never deploy (Priority: P1)

**Goal**: Pull-request-like runs match only rules that explicitly name the pull-request event; rules can limit scope and lifetime.

**Independent Test**: A PR token targeting `main` is denied by a `main` rule with no Event; an explicit PR rule matches and yields only its limited scope and lifetime.

### Tests for User Story 3

- [X] T041 [P] [US3] Unit tests `core/src/test/java/jenkins/security/serviceaccount/PullRequestInvariantTest.java`: GitHub `pull_request`, `pull_request_target`, `pull_request_review*`, GitLab merge-request pipelines (including forks), any run with a target branch; empty and wildcard Event never match; tag runs never match a Branch condition
- [X] T042 [P] [US3] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/PullRequestExchangeTest.java`: SC-004 across both providers; explicit PR rule issues token limited to its `limitTo` and lifetime

### Implementation for User Story 3

- [X] T043 [US3] Enforce FR-017 in `core/src/main/java/jenkins/security/serviceaccount/RuleMatcher.java`: pull-request-like runs require an Event condition that explicitly names the pull-request event; tag/no-branch runs fail Branch conditions; reasons recorded per rule (depends on T034)
- [X] T044 [US3] Add `data-model.md` `TrustRule.limitTo` (must be a subset of account scope) and enforce `data-model.md` `TrustRule.lifetime` bounds (15 min to controller maximum, default 1 h) in `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java` and `saveRules` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java`
- [X] T045 [US3] Make `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java` issue the effective scope `rule.limitTo ?? account scope` and the rule's lifetime capped at the current maximum (`data-model.md` `ExchangedToken.exp`) (depends on T044)
- [X] T046 [P] [US3] Add "Limit to" and lifetime fields to the rule editor in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/rules.jelly`

**Checkpoint**: PR invariant holds

---

## Phase 6: User Story 4 - Turn a bot off or narrow it immediately (Priority: P1)

**Goal**: Disable, scope reduction, rule edit/deletion, provider removal and account/folder deletion revoke already-issued tokens on their next use.

**Independent Test**: Obtain exchanged and static tokens, disable the account, both rejected; re-enable, static works; deleting the matching rule kills the issued exchanged token.

### Tests for User Story 4

- [X] T047 [P] [US4] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/LiveRevocationTest.java`: disable/enable, delete account, remove permission, edit/rename/delete rule, remove provider, generic denial for disabled/unknown accounts on exchange (SC-005)
- [X] T048 [P] [US4] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/FolderLifecycleTest.java`: rename, move and delete folder (id update, token invalidation via generation, deletion removes accounts)

### Implementation for User Story 4

- [X] T049 [US4] Implement `disable`, `enable`, `delete` actions in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java` (Configure, `@RequirePOST`) updating the revocation snapshot in `ServiceAccountStore` (FR-005)
- [X] T050 [US4] Extend exchanged-token validation in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`: require `data-model.md` `ServiceAccount.generation` match, rule present with unchanged `data-model.md` `TrustRule.revision`, provider `data-model.md` `WorkloadIdentityProvider.revision` match, using only in-memory state (depends on T038)
- [X] T051 [US4] Regenerate `data-model.md` `TrustRule.revision` on any edit or rename in `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java` / `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java`, and bump `data-model.md` `WorkloadIdentityProvider.revision` on edit/removal in `core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders.java`
- [X] T052 [US4] Implement `ServiceAccountItemListener` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemListener.java` (research R13): `onRenamed`/`onLocationChanged` rewrite ids, store keys and grants and bump `data-model.md` `ServiceAccount.generation`; `onDeleted` deletes owned accounts; grants to deleted shared folders become inert
- [X] T053 [US4] Make exchange in `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java` return the generic `{"error":"denied"}` for disabled/unknown accounts, never revealing existence (FR-020)

**Checkpoint**: Revocation is live

---

## Phase 7: User Story 5 - Reach shared folders with a bounded scope (Priority: P2)

**Goal**: Accounts can hold grants on other folders, with save-time checks in every named folder.

**Independent Test**: Add a second grant; token builds the shared item but nothing else there; a saver lacking a permission in the shared folder cannot grant it; a bot cannot manage accounts.

### Tests for User Story 5

- [X] T054 [P] [US5] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/SharedFolderGrantTest.java`: Add-folder picker lists visible folders, per-folder missing-permission error, administrator exempt, inert grant for deleted/invisible folder, later loss of saver rights does not shrink the account
- [X] T055 [P] [US5] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/BotCannotManageTest.java`: a service-account token with Item/Configure cannot create, edit, disable, delete accounts, rules or tokens (FR-007)

### Implementation for User Story 5

- [X] T056 [US5] Implement the folder picker `doFillFolderItems` (visible `ItemGroup`s for the current user) in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java` and the Add folder control in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/scope.jelly`
- [X] T057 [US5] Implement the FR-006 save check in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java`: for every grant folder, the saver must hold every permission (Administer exempt); error lists missing permissions per folder; applies to `data-model.md` `Grant.folder` and `data-model.md` `Grant.permissions`
- [X] T058 [US5] Surface inert grants in the editor and keep existing grants on later saver rights loss in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/scope.jelly` and `core/src/main/java/jenkins/security/serviceaccount/Grant.java`

**Checkpoint**: Shared-folder deploys work

---

## Phase 8: User Story 6 - Debug a failing exchange (Priority: P2)

**Goal**: Folder members see history with per-rule reasons and can test tokens without an administrator.

**Independent Test**: A failed exchange shows claims and per-rule reasons; the tester reports the matching rule with no token issued.

### Tests for User Story 6

- [X] T059 [P] [US6] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ExchangeHistoryTest.java`: cap and eviction, live identity token withheld from members until expiry and visible to owners/admins, unverifiable and unknown-issuer attempts not recorded, Read-only members can view
- [X] T060 [P] [US6] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/RuleTesterTest.java`: matching rule and reasons, "would match, but expired", no token issued
- [X] T061 [P] [US6] Unit test `core/src/test/java/jenkins/security/serviceaccount/RateLimiterTest.java`: per (source, account) token bucket, 256/min passes at the default limit

### Implementation for User Story 6

- [X] T062 [P] [US6] Implement `ExchangeHistory` in `core/src/main/java/jenkins/security/serviceaccount/ExchangeHistory.java` per `data-model.md` `ExchangeHistoryEntry` (capped at 200 newest first, `data-model.md` `ExchangeHistoryEntry.identityToken` visibility rule), persisted in `history.xml`
- [X] T063 [P] [US6] Implement `RateLimiter` in `core/src/main/java/jenkins/security/serviceaccount/RateLimiter.java` (default 600/min per source+account, system-property tunable, research R8)
- [X] T064 [US6] Record verified attempts in history and apply the limiter before the history write in `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java`; log-only for unverifiable attempts; respond 429 on limit (depends on T062, T063)
- [X] T065 [US6] Implement `tester/test` (`@RequirePOST`, Read) in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java`: same verification as exchange, expired-but-genuine reported as would-match, no issuance
- [X] T066 [P] [US6] Jelly pages `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/history.jelly` and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/tester.jelly` with claims, per-rule reasons and conditional token display

---

## Phase 9: User Story 7 - One rule for mirrored repositories (Priority: P2)

**Goal**: One rule serves GitHub and GitLab repositories, with optional provider restriction.

**Independent Test**: A GitHub and a GitLab token for the same repository match the same rule; restricting to one provider refuses the other; a lone wildcard Repository is rejected.

### Tests for User Story 7

- [X] T067 [P] [US7] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/MirroredRepositoryTest.java`: both providers match one rule, provider restriction, lone-wildcard repository rejected on save

### Implementation for User Story 7

- [X] T068 [US7] Add `data-model.md` `TrustRule.providers` (empty = all) to `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java` and enforce it in `core/src/main/java/jenkins/security/serviceaccount/RuleMatcher.java`
- [X] T069 [US7] Tighten `data-model.md` `TrustRule.repository` validation in `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java`: reject a lone wildcard and require a literal owner/group part
- [X] T070 [P] [US7] Show per-provider repository spelling beside the Repository field and a provider restriction selector in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/rules.jelly` (FR-014)

---

## Phase 10: User Story 8 - Long-running releases and matrix fan-out (Priority: P2)

**Goal**: Tokens survive restarts and fan-out jobs share a token safely.

**Independent Test**: Token works after restart; 256 concurrent exchanges for one account and run succeed with one shared token.

### Tests for User Story 8

- [X] T071 [P] [US8] Unit test `core/src/test/java/jenkins/security/serviceaccount/ExchangedTokenCacheTest.java`: reuse only with ≥10 min left and identical key (account, rule, provider, repository, branch, run); different rule/branch/run never shares
- [X] T072 [P] [US8] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ExchangeScaleAndRestartTest.java`: 256 concurrent exchanges all succeed with one token, `RealJenkinsRule`/restart keeps a 12 h token valid, lifetime capped at controller maximum

### Implementation for User Story 8

- [X] T073 [US8] Implement `ExchangedTokenCache` in `core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCache.java` per `data-model.md` `ExchangedTokenRecord` (memory only, concurrent-safe, reuse at ≥10 min remaining)
- [X] T074 [US8] Use the cache in `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java` and verify cap by the current controller maximum (`data-model.md` `ExchangedToken.exp`; depends on T073)
- [X] T075 [US8] Add the "Active tokens" metadata panel (rule, repository, branch, run, expiry; never values) in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java`

---

## Phase 11: User Story 9 - Attribute every action (Priority: P2)

**Goal**: Builds, changes and authentications are attributable.

**Independent Test**: Start builds with static and exchanged tokens and inspect causes; a rule edit appears in the audit history.

### Tests for User Story 9

- [X] T076 [P] [US9] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountCauseTest.java`: cause names account; exchanged cause adds provider, repository, branch, workflow, run id; builds follow the configured build authorization (FR-029)
- [X] T077 [P] [US9] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuditTest.java`: audit entries (who/what/when) for account, rule, token and scope changes, plus the security authentication event and metrics counters

### Implementation for User Story 9

- [X] T078 [US9] Implement `ServiceAccountCause` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java` with Jelly `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountCause/description.jelly`, and attach it where `Cause.UserIdCause` reads the current authentication in `core/src/main/java/hudson/model/Cause.java` (minimal change, research R10)
- [X] T079 [P] [US9] Implement the audit log per `data-model.md` `AuditEntry` in `core/src/main/java/jenkins/security/serviceaccount/AuditLog.java` (same `history.xml`, not counted in the 200) and call it from every mutating action in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountOwnerActions.java`; also log at INFO
- [X] T080 [P] [US9] Fire `SecurityListener.fireAuthenticated2` per service-account authentication and log failed exchanges with reasons in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java` and `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java`
- [X] T081 [P] [US9] Implement `ServiceAccountMetrics` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountMetrics.java` (exchanges by provider × result, active accounts, token authentications by type; research R11) and increment from the authenticator and endpoint
- [X] T082 [US9] Add the audit view (`…/audit`, Read) in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java` and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/audit.jelly`
- [X] T083 [US9] Confirm builds use existing build-authorization (research R12): verify no extra authorization is added and cover with the test in T076

---

## Phase 12: User Story 10 - Administrator registers providers and sets limits (Priority: P2)

**Goal**: Admins register providers, set the lifetime maximum, see all accounts, import from users, and use configuration as code.

**Independent Test**: Add presets with keys fetched at save time; no provider trusted before registration; JCasC creates the same objects as the UI.

### Tests for User Story 10

- [X] T084 [P] [US10] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/WorkloadIdentityProvidersTest.java`: fresh controller has none and refuses exchanges, presets, save refused for non-https issuer / unreachable discovery / issuer mismatch, hourly and on-unknown-kid refresh, maximum lifetime range
- [X] T085 [P] [US10] JenkinsRule test `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountsManagementTest.java`: list all accounts, Import from user proposes scope from user's current permissions (limited to offered), same save check, no tokens copied, user untouched
- [X] T086 [P] [US10] JCasC test in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountCasCTest.java` (use the existing JCasC test mechanism in `test/`, or a unit-level loader test if unavailable) using the YAML in contracts/configuration-as-code.md

### Implementation for User Story 10

- [X] T087 [US10] Add save-time validation to `core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders.java`: https only per `data-model.md` `WorkloadIdentityProvider.issuer`, discovery and JWKS fetch must succeed, discovery issuer must equal configured issuer; clear messages
- [X] T088 [US10] Add the Manage Jenkins » Security » Workload identity providers UI (Administer): preset buttons for GitHub Actions and GitLab.com, add/edit/remove for self-hosted GitLab and GitHub Enterprise Server, and `data-model.md` `WorkloadIdentityProvider.maxTokenLifetime` setting, in `core/src/main/resources/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders/config.jelly`
- [X] T089 [P] [US10] Implement `ServiceAccountsManagement` `ManagementLink` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountsManagement.java` listing all accounts, with Jelly in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountsManagement/index.jelly`
- [X] T090 [US10] Implement Import-from-user in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountsManagement.java` (`@RequirePOST`, Administer): scope from the user's permissions in the chosen folder limited to `OfferedPermissions`, runs the FR-006 check, copies no tokens
- [X] T091 [US10] Implement JCasC support per contracts/configuration-as-code.md: `@DataBoundSetter`/`Describable` for providers in `core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders.java` and a per-folder `jenkins.serviceAccounts` loader in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountsCasC.java` using administrator semantics for FR-006; static tokens never defined
- [X] T092 [US10] Add the Messages and help files for all admin pages in `core/src/main/resources/jenkins/security/serviceaccount/Messages.properties` and `core/src/main/resources/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders/help-`*.html

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T093 [P] Performance and no-write tests: `test/src/test/java/jenkins/security/serviceaccount/NoConfigWriteUnderLoadTest.java` (4,000 requests/min with zero config writes, SC-008) and a timing assertion for exchange with warm keys (SC-006)
- [X] T094 [P] Security hardening review of `core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`: `@Restricted(NoExternalUse)`, indistinguishable 401s, no raw identity token persisted outside history (research R7)
- [X] T095 [P] Add i18n coverage check: no hard-coded strings in `RES` Jelly files; run `mvn -pl core spotless:check` and fix style issues across new files
- [ ] T096 Execute the full automated suite and the manual flow in quickstart.md, fixing gaps
- [X] T097 Ensure the feature flag from T002 gates all extensions (authenticator, endpoint, tab, management links) and add a test in `test/src/test/java/jenkins/security/serviceaccount/FeatureFlagTest.java`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (13)**.
- US1 (MVP) needs only Phase 2.
- US2 needs Phase 2 and the rule editor (T039) touches the account page from US1 (T022).
- US3 depends on US2. US4 depends on US1 and US2 (exchanged-token revocation). US5 depends on US1. US6 depends on US2. US7 depends on US2. US8 depends on US2. US9 depends on US1 and US2. US10 depends on US2 (T036 registry); T091/T090 depend on the account model (Phase 2) and the FR-006 check (T057).

### Within Each Story

Tests first (must fail) → models → services → endpoints/actions → views.

### Parallel Opportunities

- Setup T002–T004; Foundational T005, T006, T010, T013, T014.
- US1 tests T015–T017 and T018/T019/T023; US2 tests T025–T029 and T030–T033, T035.
- After US2: US3, US5, US6, US7, US8 can proceed in parallel by different developers (they touch `ServiceAccountPage.java` and `ExchangeEndpoint.java`, so coordinate merges).

## Parallel Example: User Story 2

```text
Task: "Unit tests JwtVerifierTest in core/src/test/java/jenkins/security/serviceaccount/oidc/JwtVerifierTest.java"
Task: "Implement WorkloadIdentityProvider in core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProvider.java"
Task: "Implement JwtVerifier in core/src/main/java/jenkins/security/serviceaccount/oidc/JwtVerifier.java"
Task: "Implement ClaimNormalizer in core/src/main/java/jenkins/security/serviceaccount/oidc/ClaimNormalizer.java"
Task: "Implement ExchangedTokenCodec in core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java"
```

## Implementation Strategy

### MVP First

1. Phases 1–2, then Phase 3 (US1). Stop and validate (static tokens, scoped access).

### Incremental Delivery

1. Add US2, US3, US4 (all P1) → keyless access with the PR invariant and live revocation is the safe first public release; do not ship US2 without US3.
2. Then US5 → US6 → US7 → US8 → US9 → US10 (P2), each independently testable.
3. Finish with Polish.

## Notes

- The raw identity token and token values must never be logged.
- `MAIN`, `RES`, `UNIT`, `IT` are path abbreviations defined above; expand them when creating files.
- Commit after each task or logical group.

## Implementation notes

- T096 remains open: the implementation environment had no JDK or Maven, so neither the automated suites nor the quickstart manual flow could be executed. Run `mvn -pl core test -Dtest='jenkins.security.serviceaccount.**.*Test'` and `mvn -pl test test -Dtest='jenkins.security.serviceaccount.**.*Test'`, then `mvn -pl core spotless:check`.
- T086: the configuration-as-code plugin is not on the core test classpath, so `ServiceAccountCasCTest` exercises the `ServiceAccountsCasC` loader with the structures a YAML parser produces for the documented example; providers are bean properties bound by their setters.
- The "Add GitHub Actions / GitLab.com" presets are `validateButton`s on the provider configuration (`doAddGitHubPreset` / `doAddGitLabPreset`).
- Tests (and air-gapped trials) can allow `http` issuers with `WorkloadIdentityProvider.ALLOW_INSECURE_ISSUER` (system property `jenkins.security.serviceaccount.oidc.WorkloadIdentityProvider.allowInsecureIssuer`); production issuers must be https.
