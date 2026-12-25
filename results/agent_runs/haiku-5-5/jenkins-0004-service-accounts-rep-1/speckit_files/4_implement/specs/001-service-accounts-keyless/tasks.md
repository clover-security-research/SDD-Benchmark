# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request tests explicitly, but plan.md (Testing, Project Structure, Constitution Check) plans named test classes and says contracts become acceptance tests. Each story's test tasks are written first and must fail before the matching implementation. See Notes, decision N-2.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Paths are repository-relative. Model and field citations use `data-model.md` with the exact `Entity.field` name.

## Path Conventions

- Main code: `core/src/main/java/jenkins/security/serviceaccount/`
- Resources: `core/src/main/resources/jenkins/security/serviceaccount/`
- Tests: `core/src/test/java/jenkins/security/serviceaccount/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build level and the open VERIFY items in research.md before code depends on them, and create the package skeleton.

- [ ] T001 Confirm the Java release level from the parent POM with `mvn help:evaluate -Dexpression=maven.compiler.release -pl core` and record the result in specs/001-service-accounts-keyless/research.md under R-00
- [X] T002 [P] Create the package skeleton with core/src/main/java/jenkins/security/serviceaccount/package-info.java and the test subpackages core/src/test/java/jenkins/security/serviceaccount/claims/ and core/src/test/java/jenkins/security/serviceaccount/verify/
- [X] T003 [P] Create core/src/main/resources/jenkins/security/serviceaccount/Messages.properties and core/src/main/java/jenkins/security/serviceaccount/Messages.java (Localizer-based, per core convention; all user-visible strings go here)
- [ ] T004 Verify that ApiTokenStore.findMatchingToken in core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java never calls save() or otherwise writes during a check, and that ApiTokenStats.updateUsageForId writes on each use (so it is not reused). Record the outcome in research.md under R-03 and R-04
- [ ] T005 [P] Verify the AuthorizationStrategy overrides in core/src/main/java/hudson/security/AuthorizationStrategy.java and whether root ACL results are cached per request in core/src/main/java/jenkins/model/Jenkins.java. Record the outcome in research.md under R-06
- [ ] T006 [P] Verify that hudson.model.Cause subclasses and the "Started by" rendering in core/src/main/java/hudson/model/Cause.java tolerate a non-User principal, and confirm the BasicHeaderAuthenticator and BasicHeaderProcessor extension points. Record that Bearer authentication does not exist in core (research.md R-20). Record the outcome in research.md under R-05, R-15 and R-20
- [ ] T007 [P] Verify the PeriodicWork recurrence API in core/src/main/java/hudson/model/PeriodicWork.java, the ApiCrumbExclusion signature in core/src/main/java/jenkins/security/ApiCrumbExclusion.java, and that UnprotectedRootAction is reachable under the decorated AuthorizationStrategy. Record the outcome in research.md under R-11 and R-18
- [ ] T008 Check RS256 signing and the jwks_uri publication for GitHub Actions and GitLab CI against their live discovery documents, and confirm the 60-second clock-skew allowance. Record the outcome in specs/001-service-accounts-keyless/research.md under R-10 and R-25. If either provider does not use RS256, stop and report before Phase 2

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain model, storage, scope arithmetic, the principal type, and the authorization decorator. Every user story depends on these. No user story work begins until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T009 Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java as a GlobalConfiguration with maxTokenLifetimeSeconds (data-model.md `ServiceAccountConfiguration.maxTokenLifetimeSeconds`: 900 to 86400, default 43200). Refuse values outside the range on save. Add @DataBoundSetter for CasC (R-23)
- [X] T010 [P] Create core/src/main/java/jenkins/security/serviceaccount/Grant.java with folderFullName (data-model.md `Grant.folderFullName`: an existing ItemGroup) and permissions (`Grant.permissions`: non-empty subset of the FR-004 list). Use @DataBoundConstructor and @DataBoundSetter (R-23)
- [X] T011 [P] Create core/src/main/java/jenkins/security/serviceaccount/TrustRule.java with uuid (`TrustRule.uuid`), name (`TrustRule.name`), repository (`TrustRule.repository`), branch, environment, event, workflow (`TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`), limitTo (`TrustRule.limitTo`) and lifetimeSeconds (`TrustRule.lifetimeSeconds`). Validation lives in the account save (T015)
- [X] T012 [P] Create core/src/main/java/jenkins/security/serviceaccount/ChangeEntry.java (data-model.md `ChangeEntry`: who, what, when) and core/src/main/java/jenkins/security/serviceaccount/ExchangeHistoryEntry.java with the fields from data-model.md `ExchangeHistoryEntry`: time, providerName, providerIssuer, result (`ExchangeHistoryEntry.result` enum), matchedRuleName, ruleReasons, normalizedClaims, rawClaims, and identityTokenEncrypted (`ExchangeHistoryEntry.identityTokenEncrypted`, a hudson.util.Secret)
- [X] T013 [P] Create core/src/main/java/jenkins/security/serviceaccount/claims/NormalizedClaims.java as a value object with repository, branch, environment, event and workflow (data-model.md `NormalizedClaims`)
- [X] T014 Create core/src/main/java/jenkins/security/serviceaccount/ExchangeHistory.java as a bounded list that keeps the newest 200 entries (data-model.md `ServiceAccount.history`; FR-041). Depends on T012
- [X] T015 Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java with uuid (`ServiceAccount.uuid`), ownerFullName (`ServiceAccount.ownerFullName`: must exist), name (`ServiceAccount.name`: no `/`, unique within the owner folder, case-sensitive lookup), disabled (`ServiceAccount.disabled`: default false), epoch (`ServiceAccount.epoch`: starts at 0), scope (`ServiceAccount.scope`: ordered, first grant is the owner folder, each folder appears once), rules (`ServiceAccount.rules`: ordered), staticTokens as an ApiTokenStore (`ServiceAccount.staticTokens`), history (`ServiceAccount.history`), changeLog (`ServiceAccount.changeLog`, of ChangeEntry), createdBy, createdAt, and migratedFromUser (`ServiceAccount.migratedFromUser`, nullable). Depends on T010, T011, T012 and T014
- [X] T016 Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountRegistry.java as a root Saveable store persisted to $JENKINS_HOME/service-accounts.xml with XmlFile. Provide lookup by identifier (exact, case-sensitive), save on change only (never on token check), and hasAccountsUnder(ItemGroup) for the folder-rename refusal (R-02, R-24). Depends on T015
- [X] T017 [P] Create core/src/main/java/jenkins/security/serviceaccount/ScopeAuthorization.java with the FR-004 permission list, the scope arithmetic (a grant (F, P) allows p on item I when p is in P and I's full name equals F or starts with F + "/"), Overall/Read always allowed, and no other global permission (research.md R-07; `Grant.permissions`)
- [X] T018 [P] Create core/src/main/java/jenkins/security/serviceaccount/IdentityProvider.java with uuid, displayName (`IdentityProvider.displayName`: required), issuer (`IdentityProvider.issuer`: unique URL), and type (`IdentityProvider.type`: enum GITHUB_ACTIONS or GITLAB_CI, which selects the claim normalizer). Create core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java as a GlobalConfiguration that lists providers. No provider is registered by default (FR-016)
- [X] T019 [P] Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java as a Spring Security Authentication whose getName() returns the account identifier. It carries the token kind (static or exchanged), the rule UUID, the effective scope snapshot taken at check time, and the attribution data. It must not be a hudson.model.User (research.md R-05; FR-002)
- [X] T020 Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthorizationStrategy.java as an AuthorizationStrategy decorator installed at startup. For a ServiceAccountAuthentication it returns a scope-based ACL built from the account's current scope, grants Overall/Read, never consults the delegate, and never applies the administrator bypass. For any other principal it delegates unchanged (research.md R-06; FR-033). Depends on T016, T017 and T019

**Checkpoint**: Foundation ready. Domain model, storage, scope arithmetic, principal type and authorization decorator are in place. User story work can now begin.

---

## Phase 3: User Story 1 - Create a deploy bot with a folder-scoped static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates a service account in their folder, sets its item permissions, and creates a static token. The token starts the folder's jobs and nothing else. No Jenkins administrator is involved.

**Independent Test**: As a folder owner with Item/Configure on `team-payments/`, create `deployer` with Item/Read, Item/Build and Item/Cancel, create a static token, and use it to start a job in `team-payments/`. The call succeeds. The same token is refused for a job in an unrelated folder and for a global settings page.

### Tests for User Story 1 (write first, ensure they fail before implementation)

- [X] T021 [P] [US1] Create core/src/test/java/jenkins/security/serviceaccount/ScopeAuthorizationTest.java: folder prefix matching, only FR-004 permissions accepted, global permissions refused, Overall/Read always allowed (`Grant.permissions`)
- [ ] T022 [P] [US1] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuthenticatorTest.java for static tokens: HTTP Basic with the account identifier as user name and the token as password; Bearer header; wrong-case identifier refused; a human user name refused; 100 out-of-scope attempts all refused (SC-002; contracts/token-use.md)
- [ ] T023 [P] [US1] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountPageTest.java for creation: a folder owner creates an account named `deployer` with identifier `team-payments/deployer`; a name containing `/` or a duplicate name is refused (`ServiceAccount.name`); the static token expiry above 90 days is refused and the plain value appears once (`ServiceAccount.staticTokens`; FR-008)

### Implementation for User Story 1

- [X] T024 [US1] Create core/src/main/java/jenkins/security/serviceaccount/StaticTokenUsage.java as an in-memory map of lastUsed and usageCount per token UUID, flushed to the registry on a timer and at shutdown (research.md R-04; FR-010, FR-037)
- [ ] T025 [US1] Add static token create, list and revoke to core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java and core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java using ApiTokenStore. Expiry must be at most 90 days after creation (`ServiceAccount.staticTokens`). Show the plain value once through TokenUuidAndPlainValue and never store it in plain text (FR-008, FR-009)
- [X] T026 [US1] Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java as a BasicHeaderAuthenticator that also accepts Bearer for static tokens. Apply the validation order in contracts/token-use.md, steps 1 to 4 and 7: the identifier is case-sensitive, a human user name is refused, a disabled account is refused, and usage is recorded in StaticTokenUsage with no stored-record write (`ServiceAccount.staticTokens`; FR-011, FR-037). Register it as an @Extension. Depends on T024 and T025
- [X] T027 [US1] Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemGroupAction.java as a TransientActionFactory<ItemGroup> that adds the "Service accounts" tab, and core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountItemGroupAction/index.jelly for its page (contracts/admin-ui-and-casc.md, folder tab)
- [ ] T028 [US1] Implement account creation in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java. The caller needs Item/Configure on the owner folder. The identifier is the folder full name, `/`, and the name (`ServiceAccount.ownerFullName`, `ServiceAccount.name`; FR-001). Set no password and keep the account out of the security realm (FR-002). Record the change in the change log (`ChangeEntry`; FR-039)
- [ ] T029 [US1] Implement the scope editor for the owner grant in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/config.jelly. Offer only the FR-004 permissions (`Grant.permissions`) and Credentials/View only when the credentials plugin is installed. Never offer global permissions. The first grant is always the owner folder (`ServiceAccount.scope`; FR-003, FR-004). Save runs the FR-007 check: the saving user must hold each permission, and the failure lists the missing pairs
- [ ] T030 [US1] Create core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/index.jelly with the account overview and a static token section showing name, creation time, expiry, last-used time, usage count, and a revoke action (FR-010; contracts/admin-ui-and-casc.md, account page)

**Checkpoint**: User Story 1 is complete. A folder owner can create an account, scope it, and use its static token. This is the MVP.

---

## Phase 4: User Story 2 - Keyless access from GitHub Actions or GitLab CI (Priority: P1)

**Goal**: A DevEx engineer adds a trust rule. A GitHub Actions or GitLab CI job presents its identity token with the account identifier and receives a short-lived Jenkins token. No Jenkins secret is stored in CI.

**Independent Test**: Register the GitHub Actions preset and add a rule for `brightline/payments-api` on `main`. Run a workflow on `main` that exchanges its identity token and gets a token. The same workflow on `feature/x` receives `403 no matching rule`.

### Tests for User Story 2 (write first, ensure they fail before implementation)

- [X] T031 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/claims/GlobMatcherTest.java: `*` matches any characters including `/` (so `release/*` matches `release/1.0` and `release/1.0/hotfix` but not `main`), `?` matches one character, exact values match exactly (research.md R-12; identity-claims.md)
- [X] T032 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/claims/ClaimNormalizerTest.java with fixtures for each row of identity-claims.md: GitHub `base_ref` set and unset, `refs/heads/` stripped, workflow path taken from `workflow_ref`; GitLab `ref_type` branch and tag, `merge_request_event` normalized to `pull_request`, workflow path from `ci_config_ref_uri`
- [X] T033 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/verify/IdentityTokenVerifierTest.java with fixed RSA test keys. Cover that `alg` `none` and HS256 are refused, bad signature, expired, `nbf` in the future with 60-second skew, audience mismatch, unknown issuer, and root URL unset (contracts/identity-claims.md, Token verification)
- [X] T034 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/verify/JwksCacheTest.java: an unknown `kid` triggers one rate-limited refresh and then a retryable refusal; a rotated key is accepted after one refresh; a failed refresh keeps the last good keys and logs the failure (research.md R-11; FR-015)
- [X] T035 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/ExchangedTokenCodecTest.java: round trip; a tampered payload or signature is refused; the payload carries no scope (research.md R-08)
- [ ] T036 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/TokenExchangerTest.java: the first matching rule in account order is used and recorded; a token is reused while at least 10 minutes remain; a new token replaces it when less remains; reuse never crosses rules; 256 concurrent exchanges for one account and rule all succeed (contracts/exchange-endpoint.md; FR-026, FR-028; SC-006)
- [ ] T037 [P] [US2] Create core/src/test/java/jenkins/security/serviceaccount/TokenExchangeActionTest.java with JenkinsRule: POST without a session or crumb succeeds; response codes and reasons match contracts/exchange-endpoint.md (`200`, `401`, `403` with `no matching rule`, `403 account disabled`, `503` with Retry-After, `403 root URL not configured`)

### Implementation for User Story 2

- [X] T038 [US2] Create core/src/main/java/jenkins/security/serviceaccount/claims/GlobMatcher.java supporting `*` and `?` (research.md R-12; `TrustRule.repository`, `TrustRule.branch`)
- [X] T039 [US2] Create core/src/main/java/jenkins/security/serviceaccount/claims/ClaimNormalizer.java implementing FR-020 exactly for GITHUB_ACTIONS and GITLAB_CI, per contracts/identity-claims.md. Depends on T013
- [X] T040 [US2] Create core/src/main/java/jenkins/security/serviceaccount/verify/IdentityTokenVerifier.java: a compact JWS parser that accepts only RS256, selects the JWK by `kid`, verifies with java.security.Signature SHA256withRSA, and checks iss, exp, nbf (60-second skew), and aud equal to Jenkins.get().getRootUrl(), refusing every request when the root URL is unset (research.md R-10; FR-025)
- [X] T041 [US2] Create core/src/main/java/jenkins/security/serviceaccount/verify/JwksCache.java as a PeriodicWork that refreshes each provider at least hourly. Fetch the discovery document and jwks_uri through ProxyConfiguration.open(URL). Refresh once for an unknown kid, rate-limited to once per minute per provider. Keep the last good keys on failure and log it (research.md R-11; FR-015). Depends on T018
- [X] T042 [US2] Hook the key fetch into the provider save in core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java. Refuse to keep a provider whose discovery or JWKS fetch fails (`IdentityProvider.issuer`; data-model.md IdentityProvider validation; FR-014, FR-016). Depends on T041
- [X] T043 [US2] Create core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java: payload with acct (account UUID), rule (rule UUID), epoch (`ServiceAccount.epoch`), iat, exp and jti (data-model.md ExchangedToken). Format is base64url(payload).base64url(HMAC-SHA256), with the key from HMACConfidentialKey in ConfidentialStore (`ServiceAccountConfiguration.hmacKey`; generated once and persisted, FR-031). Scope is not in the token (research.md R-08). Depends on T009
- [X] T044 [US2] Create core/src/main/java/jenkins/security/serviceaccount/TokenExchanger.java implementing FR-024 to FR-030. Verify the identity token, find the provider by issuer, normalize the claims, and evaluate rules in order (`TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`). Refuse disabled accounts (`ServiceAccount.disabled`; FR-030). Reuse or mint per (account UUID, rule UUID) with the 10-minute window (FR-028). Lifetime is `TrustRule.lifetimeSeconds`, capped by `ServiceAccountConfiguration.maxTokenLifetimeSeconds`. Return token, expiresAt (ISO 8601 UTC), accountId and rule name (FR-029). Depends on T039, T040, T041, T043
- [ ] T045 [US2] Record every exchange attempt in core/src/main/java/jenkins/security/serviceaccount/TokenExchanger.java: append an ExchangeHistoryEntry (`ExchangeHistoryEntry.result`, `.ruleReasons`, `.normalizedClaims`, `.rawClaims`) to the account's history. Store the identity token encrypted (`ExchangeHistoryEntry.identityTokenEncrypted`, hudson.util.Secret). Never log the identity token. Log one line per exchange with result, provider, account and rule or reason (FR-040). Depends on T044
- [X] T046 [US2] Create core/src/main/java/jenkins/security/serviceaccount/TokenExchangeAction.java as an UnprotectedRootAction at `/service-accounts/exchange`, POST only (@RequirePOST), accepting JSON or form fields accountId and identityToken. Add a jenkins.security.ApiCrumbExclusion for the path. Return the responses in contracts/exchange-endpoint.md. Depends on T044
- [ ] T047 [US2] Extend core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java for exchanged tokens: HMAC verify, exp in the future, epoch equals `ServiceAccount.epoch`, rule UUID still exists in the account (`TrustRule.uuid`), and the account is not disabled. Build the principal with the scope read at check time (contracts/token-use.md, steps 5 and 6; FR-034, FR-035, FR-036). Depends on T026 and T043
- [ ] T048 [US2] Implement the rule editor in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/config.jelly. Add, edit, reorder and delete rules (`ServiceAccount.rules`; FR-017). Repository is required (`TrustRule.repository`), rule name is required and unique within the account (`TrustRule.name`), conditions are exact or glob (`TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`). Lifetime defaults to 3600 seconds and must be between 900 seconds and the controller maximum (`TrustRule.lifetimeSeconds`; FR-023). Show the repository as each registered provider writes it, next to the repository field (FR-019; identity-claims.md, rule editor)

**Checkpoint**: User Story 2 is complete. Keyless exchange works for GitHub Actions and GitLab CI through one rule, and the exchanged token authenticates.

---

## Phase 5: User Story 3 - Turn a bot off immediately (Priority: P1)

**Goal**: A folder owner disables, deletes, or changes an account, or deletes a rule. The change takes effect at once for every token that account or rule issued.

**Independent Test**: Create an account with a static token and an exchanged token. Disable the account and confirm both are refused on next use. Re-enable it and confirm the static token works again and the old exchanged token stays refused. Remove a scope permission and confirm the action it allowed is refused.

### Tests for User Story 3 (write first, ensure they fail before implementation)

- [ ] T049 [P] [US3] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountLifecycleTest.java with JenkinsRule. Cover: disable refuses static and exchanged tokens; re-enable accepts the static token and refuses the earlier exchanged token; a new exchange is accepted after re-enable; rule delete refuses tokens issued through it; scope removal refuses a previously allowed action; account delete removes tokens, rules and history; folder delete removes its accounts and their tokens (US3 scenarios 1 to 5; FR-005, FR-034 to FR-036)

### Implementation for User Story 3

- [ ] T050 [US3] Implement disable and enable in core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java and ServiceAccountPage.java. Disable sets `ServiceAccount.disabled` to true and increments `ServiceAccount.epoch`. Enable clears the flag and does not reset the epoch. Restrict both to folder owners and log them in the change log (FR-005; data-model.md ServiceAccount state transitions)
- [ ] T051 [US3] Implement account delete in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and ServiceAccountRegistry.java. Remove the account's static tokens, rules and history (`ServiceAccount.history`), and cut off its tokens through the existing refusal in T047 (US3 scenario 5; FR-005)
- [ ] T052 [US3] Implement rule delete in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java. Remove the rule (`TrustRule.uuid`, never reused) and evict its entry from the in-memory reuse map in TokenExchanger.java, so tokens issued through it are refused (FR-034)
- [ ] T053 [US3] Confirm in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java that the scope is read from the account at each check and is never cached in the token or in the reuse map (FR-012, FR-035; research.md R-08)
- [X] T054 [US3] Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemListener.java as an ItemListener. On deletion of an ItemGroup it deletes the accounts it owns and their tokens (`ServiceAccount.ownerFullName`; spec edge case; research.md R-24)

**Checkpoint**: User Story 3 is complete. Disable, delete, rule delete and scope change take effect immediately.

---

## Phase 6: User Story 4 - Reach a shared folder with a least-privilege grant (Priority: P2)

**Goal**: A folder owner gives an account access to a folder owned by another team, with only the item permissions needed there.

**Independent Test**: Create `team-payments/deployer`, add a grant for `platform/shared-deploy` with Item/Read and Item/Build. The account starts `platform/shared-deploy/k8s-rollout` and is refused when it tries to configure that job or touch folders outside its scope.

### Tests for User Story 4 (write first, ensure they fail before implementation)

- [ ] T055 [US4] Extend core/src/test/java/jenkins/security/serviceaccount/ScopeAuthorizationTest.java with cross-folder grant cases: the shared folder allows Item/Build and refuses Item/Configure; an unrelated folder is refused; a folder with a name that only shares a prefix (for example `platform/shared-deploy-old`) is refused (`Grant.folderFullName`)
- [ ] T056 [P] [US4] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountScopeSaveTest.java: a save that adds a permission the saving user lacks in the target folder fails and lists the missing folder and permission pairs. An administrator may save (FR-007; `ServiceAccount.scope`)
- [ ] T057 [P] [US4] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuthorizationTest.java with JenkinsRule: the scoped account runs the shared job without a matrix row, a global administrator grant does not apply to it, and it is refused for Overall/Administer (FR-033, US4 scenario 4)

### Implementation for User Story 4

- [ ] T058 [US4] Implement multi-grant scope editing in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/config.jelly. Add and remove grants for other folders. The first grant stays fixed to the owner folder (`ServiceAccount.scope`, `Grant.folderFullName`; FR-003, FR-006)
- [ ] T059 [US4] Add the folder picker to core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java. It lists every ItemGroup the owner can see, including folders owned by other teams. Mark in the code that the folder plugin supplies the full listing (`Grant.folderFullName`; FR-006; research.md R-24)
- [ ] T060 [US4] Generalize the FR-007 save check in core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java and ServiceAccountPage.java to every grant, not only the owner folder. Reject the save and list every missing (folder, permission) pair. Never grant the account a permission the saving user lacks (`Grant.permissions`, `ServiceAccount.scope`; FR-007)

**Checkpoint**: User Story 4 is complete. Accounts can hold least-privilege grants across folders.

---

## Phase 7: User Story 5 - Pull-request pipelines use narrower, explicit rules (Priority: P2)

**Goal**: A second rule for pull requests limits the token to one check job and a 30-minute lifetime. A rule written for `main` never serves a pull-request pipeline.

**Independent Test**: With a `main` rule and a `pull_request` rule on the same account, present a PR token targeting `main`. It matches only the PR rule, receives only the limited scope, and expires after 30 minutes.

### Tests for User Story 5 (write first, ensure they fail before implementation)

- [ ] T061 [US5] Extend core/src/test/java/jenkins/security/serviceaccount/TokenExchangerTest.java with pull-request cases: a rule with no event condition never matches a pull_request or merge_request run (normalized to pull_request); a rule naming `pull_request` matches; a limitTo subset narrows the token; lifetime 1800 seconds gives a 30-minute expiry (`TrustRule.event`, `TrustRule.limitTo`, `TrustRule.lifetimeSeconds`; FR-021, FR-022, FR-023)
- [ ] T062 [P] [US5] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountLimitToTest.java: a limitTo that adds a permission or folder missing from the account scope is refused on save (`TrustRule.limitTo`; FR-022)

### Implementation for User Story 5

- [ ] T063 [US5] Implement the "Limit to" editor and validation in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/config.jelly. The limitTo must be a subset of the account scope, with no permission or folder the scope lacks (`TrustRule.limitTo`, `ServiceAccount.scope`; FR-022)
- [ ] T064 [US5] Compute the effective scope as limitTo intersected with the account scope, or the account scope when there is no limitTo, at check time in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java and ServiceAccountAuthentication.java (`TrustRule.limitTo`; contracts/token-use.md, step 6)
- [ ] T065 [US5] Keep the reuse map in core/src/main/java/jenkins/security/serviceaccount/TokenExchanger.java keyed per (account, rule), so a pull-request token with a narrow scope is never returned for a deploy rule on main (`TrustRule.uuid`; spec Assumptions, "Exchanged-token reuse is per account and rule")

**Checkpoint**: User Story 5 is complete. PR pipelines get narrow, short-lived access, and a branch rule never serves them.

---

## Phase 8: User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: A folder member who can read the folder finds out why a pipeline got "no matching rule", reads the history, pastes the token into the rule tester, and iterates until it matches.

**Independent Test**: Trigger a failing exchange. As a member with Item/Read only, open the history, find the entry, paste the token into the rule tester, edit the rule, and confirm the tester reports a match without issuing a token or adding a history entry.

### Tests for User Story 6 (write first, ensure they fail before implementation)

- [ ] T066 [P] [US6] Create core/src/test/java/jenkins/security/serviceaccount/RuleTesterTest.java: the tester shows the matching rule or each rule's reason; it issues no token and adds no successful history entry; after a rule edit it reflects the edit (FR-042; US6 scenarios 2 and 3)
- [ ] T067 [US6] Extend core/src/test/java/jenkins/security/serviceaccount/ServiceAccountPageTest.java with folder-member gating: an Item/Read-only user sees accounts, scopes, rules and history, and every create, edit, disable, delete and token action is absent or refused (FR-043; US6 scenario 4)

### Implementation for User Story 6

- [ ] T068 [US6] Create core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/history.jelly and wire it into ServiceAccount.java. Show time, provider, result, per-rule reasons, normalized claims, raw claims, and the identity token as received. Decrypt the stored Secret for display (`ExchangeHistoryEntry` fields; FR-041; US6 scenario 1)
- [ ] T069 [US6] Add the rule tester POST action to core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and create core/src/main/resources/jenkins/security/serviceaccount/ServiceAccount/tester.jelly. It verifies the token as FR-025 does, evaluates the rules, and shows the result. It never mints a token and never writes history (FR-042; research.md R-19; `ExchangeHistoryEntry.result`)
- [ ] T070 [US6] Enforce FR-043 gating in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java. Create, edit, disable, delete, rule, and static-token actions require Item/Configure on the owner folder. Read-only pages require Item/Read (`ServiceAccount.ownerFullName`)

**Checkpoint**: User Story 6 is complete. Folder members can diagnose a failed exchange on their own.

---

## Phase 9: User Story 7 - Long release pipelines survive a controller restart (Priority: P2)

**Goal**: A token exchanged once at the start of a 7-hour pipeline, with a 12-hour lifetime, keeps working after a controller restart.

**Independent Test**: Set the controller maximum to 12 hours, exchange a token through a 12-hour rule, restart the controller, and confirm the token is still accepted until its expiry.

### Tests for User Story 7 (write first, ensure they fail before implementation)

- [ ] T071 [P] [US7] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountRestartTest.java using a restartable Jenkins test rule. First confirm which restart harness the core test tree provides (research.md R-25 notes none of the core tests use @WithJenkins). Cover: a token exchanged before restart is accepted after restart until its expiry (FR-031; SC-007)
- [ ] T072 [P] [US7] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java: the controller maximum outside 15 minutes to 24 hours is refused; a rule lifetime outside 15 minutes to the controller maximum is refused; lowering the controller maximum below an existing rule's lifetime is refused with the affected rules listed (`ServiceAccountConfiguration.maxTokenLifetimeSeconds`, `TrustRule.lifetimeSeconds`; FR-023, FR-045)

### Implementation for User Story 7

- [ ] T073 [US7] Ensure in core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java that the HMAC key is generated once, persisted through ConfidentialStore, and reloaded on startup, so exchanged tokens stay valid after restart (`ServiceAccountConfiguration.hmacKey`; FR-031)
- [ ] T074 [US7] Implement in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java the refusal when the maximum is lowered below an existing rule lifetime. The refusal lists the affected rules (`ServiceAccountConfiguration.maxTokenLifetimeSeconds`; contracts/admin-ui-and-casc.md, Controller settings)

**Checkpoint**: User Story 7 is complete. Long pipelines survive restarts.

---

## Phase 10: User Story 8 - Attribute every action to its service account (Priority: P2)

**Goal**: A Jenkins user looking at a build sees which account started it and, for keyless access, the provider, repository, branch, workflow and run.

**Independent Test**: Start one build with an exchanged token from a GitHub workflow on `main` and one with a static token. The first shows account, provider, repository, branch, workflow and run. The second shows only the account.

### Tests for User Story 8 (write first, ensure they fail before implementation)

- [ ] T075 [P] [US8] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountCauseTest.java: an exchanged-token cause carries account, provider, repository, branch, workflow and run id; a static-token cause carries the account only; a reused token shows the run that minted it (FR-038; SC-010; research.md R-15)
- [ ] T076 [P] [US8] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuditTest.java: each owner change to an account, scope, rule, provider or static token records who, what and when in `ServiceAccount.changeLog` and logs to the `jenkins.security.serviceaccount.audit` logger (FR-039; `ChangeEntry`)

### Implementation for User Story 8

- [X] T077 [US8] Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java extending hudson.model.Cause. Build it from the ServiceAccountAuthentication principal: account identifier always, and provider, repository, branch, workflow and run id for exchanged tokens (research.md R-15; FR-038)
- [ ] T078 [US8] Attach ServiceAccountCause where builds are started by a token-authenticated request, in the core cause-creation path that currently records the user (locate it from hudson.model.Cause.UserIdCause usages). Add a "Started by" rendering in core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountCause/index.jelly (US8 scenarios 1 and 2)
- [ ] T079 [US8] Implement the audit trail in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java and ServiceAccountRegistry.java: write a ChangeEntry to the account's change log and an INFO log line to the audit logger for each owner change (`ChangeEntry.who`, `ChangeEntry.what`, `ChangeEntry.when`; FR-039; research.md R-16)

**Checkpoint**: User Story 8 is complete. Every build and every owner change can be traced to an account.

---

## Phase 11: User Story 9 - Administer identity providers and migrate existing bots (Priority: P3)

**Goal**: An administrator registers identity providers (GitHub Actions and GitLab.com presets, or self-hosted issuers) and sets the controller-wide maximum token lifetime. A folder owner turns an existing bot user into a service account, leaving the old user unchanged.

**Independent Test**: As an administrator, add the GitHub Actions preset and confirm its keys load. Set the maximum to 12 hours. As a folder owner, import an existing bot user and confirm a service account is created with a suggested scope and the old user is unchanged.

### Tests for User Story 9 (write first, ensure they fail before implementation)

- [ ] T080 [P] [US9] Create core/src/test/java/jenkins/security/serviceaccount/IdentityProviderRegistryTest.java: the GitHub Actions and GitLab.com presets register with the correct issuer and load keys; a self-hosted issuer is refused when its discovery or JWKS fetch fails; the issuer must be unique (`IdentityProvider.issuer`; FR-014; US9 scenarios 1 and 2)
- [ ] T081 [P] [US9] Create core/src/test/java/jenkins/security/serviceaccount/ServiceAccountMigrationTest.java: the proposed scope is taken from the user's permissions in the chosen folder; the account records `migratedFromUser`; the old user is not changed or disabled (`ServiceAccount.migratedFromUser`; FR-047; US9 scenario 3)

### Implementation for User Story 9

- [X] T082 [US9] Create core/src/main/resources/jenkins/security/serviceaccount/IdentityProviderRegistry/config.jelly with one-click GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`) presets, and self-hosted GitLab and GitHub Enterprise Server entries with display name and type. Add edit and remove. Show last successful key fetch and last failure per provider (`IdentityProvider.displayName`, `IdentityProvider.issuer`, `IdentityProvider.type`; FR-013 to FR-016)
- [X] T083 [US9] Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountMigration.java. Propose a scope from the user's effective permissions in the chosen folder, using hasPermission2 on the folder's ACL for each FR-004 permission. Create the account with `ServiceAccount.migratedFromUser` set and change nothing else (research.md R-21; FR-047)
- [ ] T084 [US9] Add the migration action to the Service accounts folder tab in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemGroupAction.java and its index.jelly. Visible to folder owners only (Item/Configure) (contracts/admin-ui-and-casc.md, Migration)
- [X] T085 [US9] Add the controller maximum lifetime page in core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountConfiguration/config.jelly. It shows the 15 minutes to 24 hours range and a root URL advisory when the root URL is unset (`ServiceAccountConfiguration.maxTokenLifetimeSeconds`; FR-025, FR-045; US9 scenario 4)
- [ ] T086 [US9] Confirm @DataBoundConstructor and @DataBoundSetter coverage for ServiceAccount, TrustRule, Grant and IdentityProvider so CasC can map the same fields as the UI. Add any missing setters in their files under core/src/main/java/jenkins/security/serviceaccount/ (FR-046; research.md R-23; contracts/admin-ui-and-casc.md, Configuration as code)

**Checkpoint**: User Story 9 is complete. Administrators can enable providers and migrate existing bots.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Counters, the remaining folder-tab columns, performance, security gates, and validation of the quickstart.

- [X] T087 Create core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStats.java with in-memory counters for exchanges by provider and result, active service accounts, and authentications by kind (static or exchanged). Show them on the administration page (FR-040; research.md R-17)
- [ ] T088 Add the remaining folder-tab columns in core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountItemGroupAction/index.jelly: rule count and names with lifetime, disabled flag, last-used time, and the count of active exchanged tokens (FR-044; contracts/admin-ui-and-casc.md, folder tab)
- [ ] T089 [P] Create core/src/test/java/jenkins/security/serviceaccount/ExchangeLatencyTest.java to measure the p95 exchange time with warm key cache against the 150 ms target (SC-009). Use a generous margin in CI and record the measured value in the test output
- [ ] T090 Check that every new internal class in core/src/main/java/jenkins/security/serviceaccount/ is annotated @Restricted(NoExternalUse.class), except TokenExchangeAction, ServiceAccount, Grant, TrustRule and IdentityProvider, which are the deliberate public surface (plan.md Constitution Check gate; R-00)
- [ ] T091 Check that every user-visible string added in this feature is in core/src/main/resources/jenkins/security/serviceaccount/Messages.properties and the Jelly views reference it through the Messages class
- [ ] T092 Run `mvn -pl core -Dtest='jenkins.security.serviceaccount.**' test` and fix failures. Then update the commands in specs/001-service-accounts-keyless/quickstart.md to the ones that were confirmed, and remove the "not been run" status line once they pass
- [ ] T093 Record in specs/001-service-accounts-keyless/research.md under R-14 that the identity-token visibility decision is awaiting the security review named in the spec Assumptions. Do not change the visibility behaviour in this task
- [ ] T094 Hand off the folder-plugin work listed in research.md R-24 as a release blocker: the rename veto that calls ServiceAccountRegistry.hasAccountsUnder, the folder picker listing, and CasC coverage for folder-owned accounts. Record the hand-off in specs/001-service-accounts-keyless/research.md under R-24

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T004 to T008 gate the matching code in Phase 2 and Phase 3.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: Depend on Foundational. Within each story, tests come before implementation.
- **Polish (Phase 12)**: Depends on the stories it touches.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Needed by every other story, since the authenticator and scope editor are built here.
- **US2 (P1)**: Starts after US1 (T026 is extended by T047). Needed by US3, US5, US6, US7, US8.
- **US3 (P1)**: Starts after US1 and US2 (it tests exchanged tokens).
- **US4 (P2)**: Starts after US1. Independent of US2.
- **US5 (P2)**: Starts after US2 (it extends TokenExchanger).
- **US6 (P2)**: Starts after US2 (it shows exchange history).
- **US7 (P2)**: Starts after US2 (it uses the HMAC codec and TokenExchanger).
- **US8 (P2)**: Starts after US2 (its Cause uses the exchanged principal).
- **US9 (P3)**: Provider UI starts after US2 (T041 and T042 are its fetch logic). Migration needs US1 only.

### Within Each User Story

- Tests first, and they must fail before implementation.
- Models before services, services before endpoints and views.
- Integration last.

### Parallel Opportunities

- Setup: T002, T003, T005, T006 and T007 can run in parallel. T004 and T008 touch research.md and must be done in order.
- Foundational: T010, T011, T012, T013, T017, T018 and T019 can run in parallel (different files). T014 needs T012. T015 needs T010, T011, T012 and T014. T016 and T020 wait for T015.
- US1 tests (T021, T022, T023) can run in parallel. US2 tests (T031 to T037) can run in parallel.
- Across stories, once US2 is done, US3, US5, US6, US7 and US8 can proceed in parallel by different people, as long as they do not edit the same file at the same time. ServiceAccountPage.java and TokenExchanger.java are shared and need coordination.

---

## Parallel Example: User Story 2

```bash
# Tests for US2 (different files):
Task: "T031 GlobMatcherTest in core/src/test/java/jenkins/security/serviceaccount/claims/GlobMatcherTest.java"
Task: "T032 ClaimNormalizerTest in core/src/test/java/jenkins/security/serviceaccount/claims/ClaimNormalizerTest.java"
Task: "T033 IdentityTokenVerifierTest in core/src/test/java/jenkins/security/serviceaccount/verify/IdentityTokenVerifierTest.java"
Task: "T034 JwksCacheTest in core/src/test/java/jenkins/security/serviceaccount/verify/JwksCacheTest.java"
Task: "T035 ExchangedTokenCodecTest in core/src/test/java/jenkins/security/serviceaccount/ExchangedTokenCodecTest.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup), including the VERIFY items T004 to T008.
2. Complete Phase 2 (Foundational). This is the blocking step.
3. Complete Phase 3 (US1).
4. **Stop and validate**: run the US1 independent test and quickstart Scenario 1. Use the static token against an in-scope job, an out-of-scope job, and a global page.

### Incremental Delivery

1. Setup and Foundational give the base.
2. US1 gives a usable least-privilege static token (MVP).
3. US2 adds keyless exchange, which removes the CI secret and is the main goal.
4. US3 adds immediate revocation. Ship it with US2, because the spec treats revocation as part of P1.
5. US4 to US9 add cross-folder grants, PR rules, self-service debugging, restart durability, attribution, and migration. Each is independently testable.
6. Polish closes the counters, the remaining folder-tab columns, the performance target and the release gates.

---

## Notes

- **N-1 Task count and scope**: 94 tasks. The total is shown in the completion report.
- **N-2 Tests included**: the spec does not request tests explicitly. Tests are included because plan.md names the test classes and states that contracts become acceptance tests. If the engineering lead prefers to drop them, remove the test tasks in each story. Implementation tasks do not depend on the test-task IDs.
- **N-3 Bearer is new**: research.md R-20 found that core has no Bearer authentication. Bearer is added only for service-account tokens (T026, T047), so user API tokens do not change.
- **N-4 Constitution**: `.specify/memory/constitution.md` is still the unfilled template. The gates in plan.md were evaluated against repository conventions (R-00). No constitution rule was applied.
- **N-5 Out-of-repository dependencies**: the folder rename veto, the folder picker listing, and CasC for folder-owned accounts are in the folder plugin, not this repository. They are recorded as a release blocker in T094 and research.md R-24.
- **N-6 Security review**: the identity-token visibility decision (spec Assumptions, research.md R-14) is open. T093 records it. It does not change behaviour.
- **N-7 Known limit**: static-token usage data can lose up to one flush interval on a crash (research.md R-04). This is accepted and recorded.
