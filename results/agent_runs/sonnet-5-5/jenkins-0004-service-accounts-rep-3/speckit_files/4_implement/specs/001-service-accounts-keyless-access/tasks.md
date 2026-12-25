---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`exchange-endpoint.md`, `service-account-http-api.md`, `token-formats.md`), quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md prescribe JUnit 5 + `JenkinsRule` integration tests and core unit tests, and the feature is security-sensitive. Write each story's tests first and confirm they fail before implementing.

**Organization**: Grouped by user story (US1–US9, as ordered in spec.md) so each story can be implemented and tested on its own.

## Format: `- [ ] [ID] [P?] [Story] Description with file path`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1…US9 (user story phases only)
- Field constraints are cited as `data-model.md` `Entity.field`. The canonical rule is in data-model.md and is not restated here.

## Path Conventions

Abbreviations used below:

- `MAIN` = `core/src/main/java/jenkins/security/serviceaccount`
- `RES` = `core/src/main/resources/jenkins/security/serviceaccount`
- `UT` = `core/src/test/java/jenkins/security/serviceaccount`
- `IT` = `test/src/test/java/jenkins/security/serviceaccount`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and build hygiene

- [X] T001 Create the package directories `MAIN/`, `MAIN/oidc/`, `MAIN/ui/`, `RES/`, `UT/`, `IT/` with `package-info.java` in `MAIN/` marking internal APIs `@Restricted(NoExternalUse.class)` as in `jenkins.security.apitoken`
- [X] T002 [P] Create `RES/Messages.properties` (English only) with the initial keys for the account, rule, token and permission labels. Add `Messages` generation per the repo's existing localizer convention
- [X] T003 [P] Confirm `cloudbees-folder` is a test dependency in `test/pom.xml` (plan.md says it already is). Add nothing else: the plan adds no runtime dependency

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Entities, persistence, authentication and the scoped ACL. All user stories depend on them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `ServiceAccountPermissions` in `MAIN/ServiceAccountPermissions.java`: the allow-list of offerable permissions (FR-004), including Credentials/View only when the credentials capability is present, a "powerful" flag (Configure, Create, Delete, Credentials/View), and the implied-permission check. No global permission may ever be offered
- [X] T005 [P] Implement `ServiceAccountGrant` in `MAIN/ServiceAccountGrant.java`. Cite `data-model.md` `Grant.folderFullName` (stored as folder identity so it follows rename/move) and `data-model.md` `Grant.permissions`
- [X] T006 [P] Implement `ChangeRecord` and `ChangeLog` (bounded, with controller-log emission) in `MAIN/ChangeRecord.java` and `MAIN/ChangeLog.java`. Cite `data-model.md` `ChangeRecord.time`, `ChangeRecord.actor`, `ChangeRecord.action`, `ChangeRecord.details`, and the bound on `data-model.md` `ServiceAccount.changes`
- [X] T007 Implement `ServiceAccount` in `MAIN/ServiceAccount.java` (depends on T005, T006). Cite `data-model.md` `ServiceAccount.name`, `ServiceAccount.id` (derived, never stored), `ServiceAccount.enabled`, `ServiceAccount.grants` (first grant is the owning folder and cannot be removed), `ServiceAccount.rules`, `ServiceAccount.staticTokens`
- [X] T008 Implement `ServiceAccountStore` in `MAIN/ServiceAccountStore.java`: per-folder `XmlFile` `service-accounts.xml` under the folder root dir, with an in-memory index. Include an `ItemListener` that follows folder rename/move and, on folder delete, purges its accounts and drops grants to that folder from other accounts (spec Edge Cases)
- [X] T009 Implement `ServiceAccountRegistry` in `MAIN/ServiceAccountRegistry.java`: global id → account index, in-memory restart-surviving revocation/state snapshot, last-use aggregation (no per-request file I/O, FR-026). Cite `data-model.md` `ExchangedTokenRecord.tokenId` and `ExchangedTokenRecord.revoked`
- [X] T010 [P] Implement `ServiceAccountAuthentication` in `MAIN/ServiceAccountAuthentication.java`: carries only account id and token id, never the scope. It is never produced for a human user id that equals an account id (FR-002)
- [X] T011 Implement `ServiceAccountACL` in `MAIN/ServiceAccountACL.java` (depends on T004, T007, T009, T010): evaluates the account's *current* grants, intersected with the rule's *Limit to* when present. It allows an item at or below a granted folder with the granted or implied permission, Overall/Read at the root, and never a global permission (FR-025)
- [X] T012 Wire the ACL selection point so a `ServiceAccountAuthentication` principal gets `ServiceAccountACL` and never the configured authorization strategy: edit `core/src/main/java/jenkins/model/Jenkins.java` and/or `core/src/main/java/hudson/security/AuthorizationStrategy.java` (depends on T011)
- [X] T013 [P] Add bearer-header support to the `BasicHeaderProcessor` chain in `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` without changing existing behavior for user API tokens
- [X] T014 Implement `ServiceAccountTokenAuthenticator` skeleton in `MAIN/ServiceAccountTokenAuthenticator.java` as a `BasicHeaderAuthenticator`. It builds a `ServiceAccountAuthentication`, fires `SecurityListener` events (FR-029) and logs no secrets. The static-token and exchanged-token resolution paths are filled in by US1 and US2 (depends on T009, T010, T013)
- [X] T015 [P] Implement `FolderServiceAccountsAction` skeleton in `MAIN/ui/FolderServiceAccountsAction.java` as a `TransientActionFactory<ItemGroup>` with URL `service-accounts`, an Item/Read gate on the tab (FR-035), and the folder-owner (Item/Configure) check helper (depends on T008)
- [X] T016 [P] Implement `ServiceAccountMetrics` in `MAIN/ServiceAccountMetrics.java`: counters for exchanges by provider and result, active accounts, and token authentications by type (FR-039)
- [X] T017 [P] Create the test support in `IT/ServiceAccountTestSupport.java` (folder fixture using `cloudbees-folder`, matrix-auth/realm setup, helpers to call the remote API with Basic/Bearer) and `IT/FakeOidcIssuer.java` (local issuer serving discovery + JWKS from the test Jetty, signs RS256/ES256 tokens with arbitrary claims, so no external network is needed)

**Checkpoint**: Foundation ready. User stories can begin.

---

## Phase 3: User Story 1 - Folder owner creates a least-privilege bot with a static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates a scoped account and an expiring static token, and the token can do only what the scope lists. Works with no provider configured.

**Independent Test**: Create `team-payments/deployer` with read/build/cancel on its folder and read/build on a shared folder. Its static token starts a job in each folder (succeeds). Reconfiguring a job, starting a job in an ungranted folder and opening an admin page are all denied.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [X] T018 [P] [US1] Integration test for scope enforcement in `IT/ServiceAccountScopeTest.java`: acceptance scenarios 1–3, no global permission, no authorization-matrix entry, and a security-realm user whose id equals the account id cannot authenticate as it (SC-002, FR-002)
- [X] T019 [P] [US1] Integration test for static tokens in `IT/StaticTokenTest.java`: shown once, hashed at rest, expired/revoked rejected, Basic and bearer both work, last-use updated (scenarios 5–6, FR-007, FR-008)
- [X] T020 [P] [US1] Integration test for save-time checks in `IT/AccountCreationTest.java`: duplicate name refused, a saver missing a permission in *any* scope folder fails with the missing permissions per folder (scenarios 4, 7; FR-006)
- [X] T021 [P] [US1] Unit test for the allow-list and implied permissions in `UT/ServiceAccountPermissionsTest.java`

### Implementation for User Story 1

- [X] T022 [P] [US1] Implement `StaticToken` in `MAIN/StaticToken.java`. Cite `data-model.md` `StaticToken.uuid`, `StaticToken.name`, `StaticToken.hash` (SHA-256, as in `ApiTokenStore`), `StaticToken.createdAt`, `StaticToken.expiresAt` (required, no non-expiring token), `StaticToken.revoked`, and the in-memory `StaticToken.lastUsedAt`, `StaticToken.lastUsedFrom`, `StaticToken.useCount`
- [X] T023 [US1] Implement `StaticTokenStore` in `MAIN/StaticTokenStore.java`: generate the secret, constant-time hash lookup, expiry and revocation checks, and lazy last-use flush off the request path (depends on T022)
- [X] T024 [US1] Fill in the static-token path of `MAIN/ServiceAccountTokenAuthenticator.java`: Basic with the account id as user name, or bearer with the account implied by the hash lookup (depends on T023)
- [X] T025 [US1] Implement account creation and configuration (`@POST` `create`, `account/<n>/configure`) in `MAIN/ui/FolderServiceAccountsAction.java`, with a `ServiceAccount` validator. Cite `data-model.md` `ServiceAccount.name` (unique per folder), `ServiceAccount.grants` (≥1 grant) and `Grant.permissions` (⊆ allow-list), plus the FR-006 holder check on every scope folder. Failures return 400/403 listing the missing permissions per folder. Record a change entry (depends on T007, T008, T015)
- [X] T026 [US1] Implement static-token `@POST` handlers `tokens/create` and `tokens/revoke` in `MAIN/ui/FolderServiceAccountsAction.java` (or a nested `ServiceAccountAction`), requiring Item/Configure, returning the value once, and enforcing `data-model.md` `StaticToken.expiresAt` (depends on T023, T025)
- [X] T027 [P] [US1] Create the Jelly views under `RES/ui/FolderServiceAccountsAction/` (`index.jelly`, account page with scope editor, folder picker listing every folder the editor can see, token list with last use, powerful-permission warning flags) plus `RES/Messages.properties` strings
- [X] T028 [US1] Add `@POST` + permission checks to every handler and verify no secret is logged. Add `@since TODO` tags (T025, T026)

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Keyless access from GitHub Actions (Priority: P1)

**Goal**: Exchange a verified GitHub Actions ID token for a short-lived Jenkins token via a matching trust rule.

**Independent Test**: With a valid ID token from the registered fake issuer for `brightline/payments-api` on `main`, the exchange returns token, expiry, account and rule name, and the token starts the deploy job. Another repository gets `403 no matching rule`.

### Tests for User Story 2 ⚠️

- [X] T029 [P] [US2] Unit test for JWT verification (RS256/ES256, iss/aud/exp/nbf, unknown `kid` → one refresh) in `UT/JwtVerifierTest.java`
- [X] T030 [P] [US2] Unit test for the token codec (`sa1.<payload>.<mac>`, tamper/expiry rejection) in `UT/ExchangedTokenCodecTest.java`
- [X] T031 [P] [US2] Unit test for GitHub claim normalization in `UT/ClaimNormalizerTest.java` (mapping from the spec Assumptions)
- [X] T032 [P] [US2] Integration test for the exchange contract in `IT/ExchangeEndpointTest.java`: success body, wrong aud / expired / not-yet-valid / bad signature / unknown issuer give an identical `403 forbidden`, no matching rule gives `403 no matching rule`, 400 on malformed body, 503 without root URL or providers, repeated exchange of the same ID token, lifetime capped (US2 scenarios 1–5, SC-003)

### Implementation for User Story 2

- [X] T033 [P] [US2] Implement `WorkloadIdentityProvider` in `MAIN/oidc/WorkloadIdentityProvider.java` with GitHub/GitLab types and presets. Cite `data-model.md` `WorkloadIdentityProvider.id`, `WorkloadIdentityProvider.displayName`, `WorkloadIdentityProvider.issuerUrl` (HTTPS, unique), `WorkloadIdentityProvider.type`
- [X] T034 [P] [US2] Implement `ServiceAccountConfiguration` (`GlobalConfiguration`, `@Symbol`) in `MAIN/ServiceAccountConfiguration.java` holding `data-model.md` `ServiceAccountConfiguration.providers` and `ServiceAccountConfiguration.maxTokenLifetimeMinutes`
- [X] T035 [US2] Implement `JwksCache` in `MAIN/oidc/JwksCache.java`: discovery + JWKS fetch via `ProxyConfiguration` on save and hourly, refresh once on an unknown `kid`, and a key-fetch failure never blocks exchanges that don't need it. Cite `data-model.md` `WorkloadIdentityProvider.lastFetched` and `WorkloadIdentityProvider.lastError` (depends on T033)
- [X] T036 [P] [US2] Implement `JwtVerifier` in `MAIN/oidc/JwtVerifier.java`: the JDK crypto API for RS256/ES256, `json-lib` for parsing, and an audience check equal to the controller root URL
- [X] T037 [P] [US2] Implement `ClaimNormalizer` in `MAIN/oidc/ClaimNormalizer.java` with the GitHub Actions mapping (the GitLab mapping is added in US4). Cite `data-model.md` `NormalizedClaims`
- [X] T038 [P] [US2] Implement `TrustRule` in `MAIN/TrustRule.java`. Cite `data-model.md` `TrustRule.id` (stable UUID), `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.events`, `TrustRule.workflow`, `TrustRule.limitTo`, `TrustRule.lifetimeMinutes`
- [X] T039 [US2] Implement `RuleMatcher` in `MAIN/oidc/RuleMatcher.java`: ordered first-match, provider selection, exact/glob conditions (case-sensitive, empty conditions ignored), and a per-rule non-match reason (depends on T037, T038)
- [X] T040 [US2] Implement `ExchangedTokenCodec` in `MAIN/ExchangedTokenCodec.java` using `HMACConfidentialKey`. Payload and validity as in contracts/token-formats.md. Cite `data-model.md` `ExchangedTokenRecord.tokenId`, `ExchangedTokenRecord.issuedAt`, `ExchangedTokenRecord.expiresAt`
- [X] T041 [US2] Implement `ExchangeEndpoint` in `MAIN/oidc/ExchangeEndpoint.java` as an `UnprotectedRootAction` at `/service-accounts/exchange`, per contracts/exchange-endpoint.md. It needs no crumb (reuse the `ApiCrumbExclusion` pattern), enforces a 16 KB body limit, applies a rate limit on unverified failures (429), returns the identical generic 403 for unverified callers and for an unknown or disabled account, and updates `ServiceAccountMetrics` (depends on T035, T036, T039, T040, T009)
- [X] T042 [US2] Fill in the exchanged-token path of `MAIN/ServiceAccountTokenAuthenticator.java` with live checks (valid MAC, `exp` capped by current max lifetime, account enabled, rule exists, token not revoked), and make `ServiceAccountACL` apply the rule's *Limit to* (depends on T040, T011)
- [X] T043 [US2] Implement trust-rule `@POST` handlers `rules/save` and `rules/delete` plus the rule editor Jelly in `MAIN/ui/FolderServiceAccountsAction.java` and `RES/ui/…`. Require Item/Configure and apply the FR-006 check to *Limit to* per `data-model.md` `TrustRule.limitTo` (depends on T038)
- [X] T044 [US2] Implement the admin provider page (provider CRUD with GitHub Actions and GitLab.com presets, a save-time fetch error report) in `MAIN/ServiceAccountConfiguration.java` with `RES/ServiceAccountConfiguration/config.jelly`. Require Overall/Administer (depends on T034, T035)

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Pull requests cannot reach deploy rules (Priority: P1)

**Goal**: Pull-request pipelines match only rules that explicitly name the pull-request event.

**Independent Test**: Rule A (repo, `main`) and Rule B (event `pull_request`, limited scope, 30 min). A push to `main` matches A. A PR into `main` matches only B. With B deleted, the PR gets `no matching rule`.

### Tests for User Story 3 ⚠️

- [X] T045 [P] [US3] Unit test for PR-event handling in `UT/RuleMatcherPullRequestTest.java`: `pull_request`, `pull_request_target` and a GitLab merge request all count as PR events, and a rule without an explicit PR event never matches them (SC-004)
- [X] T046 [P] [US3] Integration test in `IT/PullRequestRuleTest.java` for scenarios 1–4 of US3, including the token carrying only Rule B's *Limit to* scope and lifetime

### Implementation for User Story 3

- [X] T047 [US3] Add the pull-request event set and the FR-013 guard to `MAIN/oidc/RuleMatcher.java`. A rule matches a PR run only if `data-model.md` `TrustRule.events` explicitly includes the pull-request event (depends on T039)
- [X] T048 [US3] Make `MAIN/oidc/ClaimNormalizer.java` set Branch to the target branch for PR runs and map all PR-style events to `pull_request` (depends on T037)
- [X] T049 [US3] Ensure the issued token carries the matched rule's *Limit to* and `data-model.md` `TrustRule.lifetimeMinutes` in `MAIN/oidc/ExchangeEndpoint.java` (depends on T041)

**Checkpoint**: PR runs can never be served by deploy rules.

---

## Phase 6: User Story 4 - One rule for mirrored repositories on GitHub and GitLab (Priority: P2)

**Goal**: One rule written against normalized claims serves both providers the owner selects.

**Independent Test**: Both presets registered and one rule selecting both. GitHub and GitLab tokens for `kestrel/ledger` on `main` match. A provider the rule doesn't select doesn't.

### Tests for User Story 4 ⚠️

- [X] T050 [P] [US4] Unit tests for the GitLab mapping and glob semantics in `UT/ClaimNormalizerGitLabTest.java` and `UT/RuleMatcherGlobTest.java` (`release/*`, case sensitivity, tag has empty Branch and never matches a branch condition)
- [X] T051 [P] [US4] Integration test in `IT/MirroredRepoRuleTest.java` (scenarios 1–4: both providers match, a rule with no repository or no provider is refused on save)

### Implementation for User Story 4

- [X] T052 [US4] Add the GitLab CI mapping (including `merge_request_event` → `pull_request`, and `ref_type` branch only) to `MAIN/oidc/ClaimNormalizer.java` (depends on T037)
- [X] T053 [US4] Enforce the glob and non-branch rules in `MAIN/oidc/RuleMatcher.java` (depends on T039)
- [X] T054 [US4] Add save validation for `data-model.md` `TrustRule.repository` (non-empty) and `TrustRule.providerIds` (≥1) in `MAIN/ui/FolderServiceAccountsAction.java` (depends on T043)
- [X] T055 [US4] Show next to Repository how the name is written on each registered provider (FR-014) in the rule editor Jelly under `RES/ui/…`

**Checkpoint**: Mirrored repositories work with a single rule.

---

## Phase 7: User Story 5 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: Members see why an exchange failed and can test a token without issuing one.

**Independent Test**: Cause a failed exchange. A read-only member sees per-rule reasons and claims in the history, and pastes a token into the tester (no token issued). The member cannot edit.

### Tests for User Story 5 ⚠️

- [X] T056 [P] [US5] Integration test in `IT/ExchangeHistoryTest.java`: only verified attempts recorded, junk/unverified never recorded, 200 cap, raw token visible only to owners/admins and only while unexpired, a user without Item/Read is denied
- [X] T057 [P] [US5] Integration test in `IT/RuleTesterTest.java`: no token issued, nothing added to the live token set, re-test of an expired recorded entry against current rules

### Implementation for User Story 5

- [X] T058 [P] [US5] Implement `ExchangeHistoryEntry` and its store in `MAIN/ExchangeHistoryStore.java`: a separate bounded per-account file, written asynchronously (a history failure never blocks a valid exchange). Cite `data-model.md` `ExchangeHistoryEntry.time`, `ExchangeHistoryEntry.providerId`, `ExchangeHistoryEntry.result`, `ExchangeHistoryEntry.matchedRuleId`, `ExchangeHistoryEntry.perRuleReasons`, `ExchangeHistoryEntry.normalizedClaims`, `ExchangeHistoryEntry.rawClaims`, `ExchangeHistoryEntry.rawIdToken`, and the 200-entry bound
- [X] T059 [US5] Record verified attempts (issued, reused, no match, disabled…) from `MAIN/oidc/ExchangeEndpoint.java` into the history store, never unverified ones (depends on T058, T041)
- [X] T060 [P] [US5] Implement `RuleTester` in `MAIN/ui/RuleTester.java` (`@POST` `ruleTester/test`, Item/Read) reusing `JwtVerifier` and `RuleMatcher` and issuing nothing
- [X] T061 [US5] Add history endpoints and views (`GET history`, `POST history/<i>/retest`) in `MAIN/ui/FolderServiceAccountsAction.java` with Jelly under `RES/ui/…`, with raw-token visibility gated on Item/Configure and an unexpired `exp` (depends on T058)

**Checkpoint**: Members can self-diagnose exchange failures.

---

## Phase 8: User Story 6 - Turn a bot off immediately (Priority: P2)

**Goal**: Disable, scope changes, rule deletion and revocation apply on the next request to already-issued tokens, across restarts.

**Independent Test**: Issue an exchanged and a static token. Disable: both fail. Re-enable. Remove Build: the exchanged token can't build. Delete the rule: it stops working. Repeat across a restart.

### Tests for User Story 6 ⚠️

- [X] T062 [P] [US6] Integration test in `IT/ImmediateRevocationTest.java`: scenarios 1–4, folder delete purge, re-enable restores unexpired static tokens (SC-005)
- [X] T063 [P] [US6] Restart-survival test in `IT/RestartSurvivalTest.java` using `RealJenkinsRule`/`@LocalData`-style restart for revocations and exchanged tokens (SC-005, SC-007)
- [X] T064 [P] [US6] Integration test for listing and revoking active exchanged tokens in `IT/ExchangedTokenRevocationTest.java`

### Implementation for User Story 6

- [X] T065 [US6] Implement `@POST` `disable`, `enable` and `delete` (owner, plus admin everywhere) in `MAIN/ui/FolderServiceAccountsAction.java`. Delete purges tokens, and each action writes a change record (depends on T025)
- [X] T066 [US6] Persist the revocation set, token records and the HMAC key so they survive restart (`ConfidentialStore`/state file) in `MAIN/ServiceAccountRegistry.java`, honoring `data-model.md` `ExchangedTokenRecord.revoked` (depends on T009)
- [X] T067 [US6] Make the live check in `MAIN/ServiceAccountTokenAuthenticator.java` and `MAIN/ServiceAccountACL.java` use the current account, rule and scope on every request. A rule edit never widens an older token (depends on T042)
- [X] T068 [US6] Implement `GET exchangedTokens` and `POST …/revoke` (metadata only, never the value) in `MAIN/ui/FolderServiceAccountsAction.java` with a Jelly list (depends on T066)

**Checkpoint**: The kill switch is complete.

---

## Phase 9: User Story 7 - Long releases and large matrices (Priority: P2)

**Goal**: One exchange yields a long-lived token. 256 concurrent same-run exchanges share one token.

**Independent Test**: Fire 256 concurrent exchanges for one account, rule and run. All succeed and share a token. Restart mid-validity and the token is still accepted.

### Tests for User Story 7 ⚠️

- [X] T069 [P] [US7] Unit test for the reuse key and the 10-minute boundary in `UT/TokenReuseTest.java` (same account, rule, provider, repository, branch, run)
- [X] T070 [P] [US7] Integration test in `IT/ConcurrentExchangeTest.java`: 256 concurrent exchanges succeed within a minute and share one token. A different rule, repository, branch or run never receives another caller's token (SC-006)

### Implementation for User Story 7

- [X] T071 [US7] Implement reuse in `MAIN/ServiceAccountRegistry.java`: an atomic compute-if-absent keyed by (account, rule, provider, repository, branch, run) with ≥10 minutes left, so a burst never mints duplicates (FR-021). Cite `data-model.md` `ExchangedTokenRecord.accountId`, `ExchangedTokenRecord.ruleId`, `ExchangedTokenRecord.providerId`, `ExchangedTokenRecord.repository`, `ExchangedTokenRecord.branch`, `ExchangedTokenRecord.runId`
- [X] T072 [US7] Use the reuse path in `MAIN/oidc/ExchangeEndpoint.java` and record `REUSED` results. Lifetime = min of `data-model.md` `TrustRule.lifetimeMinutes` and `ServiceAccountConfiguration.maxTokenLifetimeMinutes` (depends on T071, T041)

**Checkpoint**: Large matrices and long releases work.

---

## Phase 10: User Story 8 - Attribution of builds and changes (Priority: P3)

**Goal**: Builds and configuration changes are attributable.

**Independent Test**: Start builds with each token type and inspect the causes. Edit a rule and see the change record.

### Tests for User Story 8 ⚠️

- [X] T073 [P] [US8] Integration test in `IT/AttributionTest.java`: the exchanged-token cause shows account, provider, repository, branch, workflow and run, the static-token cause shows the account only, and rule edits and token revocation produce change records in the account history and the log

### Implementation for User Story 8

- [X] T074 [P] [US8] Implement `ServiceAccountCause` in `MAIN/ServiceAccountCause.java` with a `summary.jelly` under `RES/`. Cite `data-model.md` `ServiceAccountCause.accountId` and the provider, repository, branch, workflow and run fields
- [X] T075 [US8] Attach the cause to builds started via a service-account token (a `Queue`/`Cause` hook such as a `ServiceAccountCauseAttacher`) in `MAIN/ServiceAccountCause.java`. Builds are authorized at run time as for user-started builds (depends on T074, T042)
- [X] T076 [US8] Make sure every handler in `MAIN/ui/FolderServiceAccountsAction.java` and the admin actions writes a `ChangeRecord` (accounts, scopes, rules, tokens, enablement) to the account and the controller log, and show a change list in the account page Jelly (depends on T006)

**Checkpoint**: Accountability is in place.

---

## Phase 11: User Story 9 - Administrator manages providers, limits and migration (Priority: P3)

**Goal**: Admin overview, max lifetime, Import from user, and configuration as code.

**Independent Test**: Add a preset provider and see its keys load. Lower the max lifetime and see exchanges capped. Import a bot user: the proposal is bounded and the user is untouched.

### Tests for User Story 9 ⚠️

- [X] T077 [P] [US9] Integration test in `IT/AdminManagementTest.java`: provider fetch error at save, no-provider behaviour (exchanges refused, static accounts still work), lowering the max lifetime caps new and already-issued tokens, and the range for `data-model.md` `ServiceAccountConfiguration.maxTokenLifetimeMinutes` is enforced
- [X] T078 [P] [US9] Integration test in `IT/ImportFromUserTest.java`: the proposal is bounded by the importer's permissions, is editable, and the old user is unchanged
- [X] T079 [P] [US9] CasC round-trip test for providers and per-folder accounts in `IT/ServiceAccountCasCTest.java`

### Implementation for User Story 9

- [X] T080 [US9] Implement the max-lifetime setting and its form validation for `data-model.md` `ServiceAccountConfiguration.maxTokenLifetimeMinutes` in `MAIN/ServiceAccountConfiguration.java`, and apply the cap at token-check time in `MAIN/ServiceAccountTokenAuthenticator.java`
- [X] T081 [US9] Implement `ServiceAccountsManagement` in `MAIN/ui/ServiceAccountsManagement.java` (`/manage/serviceAccounts/`, Overall/Administer): list all accounts, and enable/disable/delete everywhere
- [X] T082 [US9] Implement `POST /import` (Import from user) in `MAIN/ui/ServiceAccountsManagement.java` and `MAIN/ui/FolderServiceAccountsAction.java`: propose a scope from the user's permissions in the folder, bounded by the importer's, user untouched
- [X] T083 [P] [US9] Add configuration-as-code support (`@Symbol`/`Describable` data-bound setters) for providers and per-folder accounts across `MAIN/ServiceAccountConfiguration.java`, `MAIN/oidc/WorkloadIdentityProvider.java` and `MAIN/ServiceAccount.java`
- [X] T084 [P] [US9] Add the `ServiceAccountsManagement` Jelly views under `RES/ui/ServiceAccountsManagement/`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T085 [P] Load test in `IT/TokenCallLoadTest.java`: ≥4,000 token-authenticated calls/min cause zero writes to account config files, and p95 exchange < 150 ms with warm keys (SC-006, SC-008)
- [X] T086 [P] Security review pass over `MAIN/` and `MAIN/oidc/`: no secrets in logs, constant-time comparisons, `@POST` and a permission check on every handler, no account-existence oracle on the exchange endpoint, a service account cannot manage accounts
- [X] T087 [P] Add fine-grained (FINE) logging of failed exchanges with the reason in `MAIN/oidc/ExchangeEndpoint.java` (FR-039)
- [X] T088 [P] Add help files under `RES/` and the operational caveat on renamed or transferred repositories
- [ ] T089 Run the spotless/checkstyle formatting build (`mvn -Pquick-build`/spotless) and tag new APIs with `@since TODO`
- [ ] T090 Run the quickstart.md scenarios 1–11 and the commands in it: `mvn -pl core test -Dtest='jenkins.security.serviceaccount.*Test'` and `mvn -pl test test -Dtest='jenkins.security.serviceaccount.*Test'`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (12)**
- Foundational blocks all stories.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No other story needed (MVP).
- **US2 (P1)**: after Phase 2. Uses the account from US1's create handler (T025) to set up tests and the rule editor.
- **US3 (P1)**: after US2 (extends `RuleMatcher`, `ClaimNormalizer`).
- **US4 (P2)**: after US2 (extends the normalizer, matcher, editor).
- **US5 (P2)**: after US2 (verifier, matcher, endpoint).
- **US6 (P2)**: after US1 and US2 (token paths).
- **US7 (P2)**: after US2 and the restart persistence in T066.
- **US8 (P3)**: after US1; exchanged-token attribution needs US2.
- **US9 (P3)**: after US2 (provider/config classes).

### Within Each Story

Tests first (they must fail), then models, services, endpoints/UI, and integration.

### Parallel Opportunities

- Setup T002–T003. Foundational T004, T005, T006, T010, T013, T015, T016, T017.
- All tests of a story marked [P] run together.
- After US2, US3, US4 and US5 touch different files (except `RuleMatcher`/`ClaimNormalizer`, which US3 and US4 both edit, so run those two tasks sequentially).

## Parallel Example: User Story 1

```text
Task: "Integration test for scope enforcement in IT/ServiceAccountScopeTest.java"
Task: "Integration test for static tokens in IT/StaticTokenTest.java"
Task: "Integration test for save-time checks in IT/AccountCreationTest.java"
Task: "Unit test for the allow-list in UT/ServiceAccountPermissionsTest.java"
Task: "Implement StaticToken in MAIN/StaticToken.java"
Task: "Create the Jelly views under RES/ui/FolderServiceAccountsAction/"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 → Phase 2 → Phase 3 (US1).
2. **Stop and validate**: quickstart scenario 1 and SC-002.
3. Demo: a scoped static-token bot with no provider configured.

### Incremental Delivery

1. Foundation + US1 → MVP.
2. US2 → keyless exchange. Add US3 immediately (security-critical, P1) before any release that has providers.
3. US4–US7 → usability and safety (P2).
4. US8–US9 → accountability and administration (P3). The spec says US8 must ship in the first release.

## Notes

- [P] = different files, no dependencies.
- Each story is independently testable at its checkpoint.
- Commit after each task or logical group.
- The constitution is an unfilled template, so no project-principle tasks are generated.
