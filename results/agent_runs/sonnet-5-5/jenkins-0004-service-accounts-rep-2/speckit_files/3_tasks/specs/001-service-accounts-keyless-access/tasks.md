---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Testing, Constitution Check) requires `JenkinsRule` tests for security-sensitive code and unit tests for claim normalization, glob matching, rule evaluation and JWT verification. Write each story's tests first and see them fail.

**Organization**: Grouped by user story (US1–US9) so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1…US9); none for Setup, Foundational, Polish

## Path Conventions

Jenkins core multi-module Maven repo. `SA` = `core/src/main/java/jenkins/security/serviceaccount`; `SAR` = `core/src/main/resources/jenkins/security/serviceaccount`; `SAU` = `core/src/test/java/jenkins/security/serviceaccount` (unit); `SAT` = `test/src/test/java/jenkins/security/serviceaccount` (JenkinsRule integration). All new types are `@Restricted(NoExternalUse.class)` with `@since TODO` and license headers. Field constraints are cited as `data-model.md` + `Entity.field`; do not copy them.

---

## Phase 1: Setup

- [ ] T001 Create package `SA` with `package-info.java` and empty `SAR/Messages.properties`, plus test package directories `SAU` and `SAT`
- [ ] T002 [P] Add shared test helpers in `SAT/TestJwtIssuer.java` (local RSA/EC key generation, JWT signing, stub HTTP server serving `/.well-known/openid-configuration` and JWKS; http allowed via test-only system property per research.md R7) and `SAT/ServiceAccountTestSupport.java` (create folder, account, grant helpers)

---

## Phase 2: Foundational (blocks all stories)

**CRITICAL**: No story starts before this phase completes.

- [ ] T003 [P] Implement `SA/OfferedPermissions.java` (FR-004 allow-list incl. `Credentials/View` only when the Credentials capability is installed; global permissions never offered) per data-model.md `Grant.permissions`
- [ ] T004 [P] Implement `SA/Grant.java` and `SA/Scope.java` with subset and `implies` logic (in-or-implied via `Permission.impliedBy`, folder ancestor-or-self test) per data-model.md `Grant.permissions` and `ServiceAccount.scope`; unit tests in `SAU/ScopeTest.java`
- [ ] T005 [P] Implement `SA/ChangeLog.java` (who/what/when entries, bounded per data-model.md `ServiceAccount.changeLog`, also writes to controller log per FR-009; never logs token text)
- [ ] T006 [P] Implement `SA/Counters.java` (exchanges by provider/result, active accounts, token authentications by type; FR-038)
- [ ] T007 Implement `SA/ServiceAccount.java` (XStream `XmlFile` persistence to `<folderRoot>/service-accounts/<uuid>/account.xml`, derived id) honouring data-model.md `ServiceAccount.uuid`, `ServiceAccount.name`, `ServiceAccount.enabled`, `ServiceAccount.scope`, `ServiceAccount.rules`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt` (depends on T004, T005)
- [ ] T008 Implement `SA/ServiceAccountStore.java` (lookup by id via `Jenkins.getItemByFullName`, by folder, by uuid; in-memory cache invalidated on save; delete removes directory) (depends on T007)
- [ ] T009 [P] Implement `SA/ServiceAccountAuthentication.java` (no `User`, empty authorities, carries account uuid, token kind and origin attribution) per contracts/authentication.md
- [ ] T010 Implement `SA/ServiceAccountACL.java` (R5: delegate unchanged for non-service-account authentications; root grants only Overall/Read; items grant permission iff in/below a grant and permission in or implied) and hook it into `Jenkins.getACL()` in `core/src/main/java/jenkins/model/Jenkins.java` and `AbstractItem.getACL()` in `core/src/main/java/hudson/model/AbstractItem.java` (depends on T004, T009)
- [ ] T011 Audit other `getACL()` overrides (`Job`, `Node`/`Computer`, `View`, `User`, `Run`) under `core/src/main/java/hudson/model/` and `core/src/main/java/jenkins/model/`; adjust where they bypass the two hooks; record findings as a comment in `SAT/ServiceAccountAclTest.java` (depends on T010)
- [ ] T012 [P] Implement `SA/ServiceAccountGlobalConfiguration.java` (`GlobalConfiguration`, file `jenkins.security.serviceaccount.ServiceAccountGlobalConfiguration.xml`) with data-model.md `ControllerSettings.maxTokenLifetime` and an empty provider list (provider type is added in US2; FR-037: none registered by default)
- [ ] T013 [P] Unit tests for `ServiceAccountACL` in `SAT/ServiceAccountAclTest.java`: human users unchanged, service account sees only in-scope items, Overall/Read only globally, no other global permission, out-of-scope items invisible (SC-002)

**Checkpoint**: model, storage and enforcement exist.

---

## Phase 3: User Story 1 - Scoped service account and static token (P1) MVP

**Goal**: Folder owner creates an account with a multi-folder scope and a static token that works only inside the scope.

**Independent Test**: Create account with two-folder scope plus static token; use it in-scope, out-of-scope and for configuration; only permitted actions succeed (quickstart steps 1–2).

### Tests for US1

- [ ] T014 [P] [US1] Integration test `SAT/ServiceAccountScopeTest.java`: account id `team-payments/deployer`, no password/sign-in, not in security realm, name collisions, scope across two folders, refusals outside scope (spec US1 scenarios 1–3)
- [ ] T015 [P] [US1] Integration test `SAT/StaticTokenAuthTest.java`: Basic and Bearer on remote API, build trigger, CLI over HTTP and WebSocket; revoked and expired rejected; value shown once; `SecurityListener` fired; no config writes on authentication (FR-011, FR-029, FR-031, SC-009)
- [ ] T016 [P] [US1] Integration test `SAT/ServiceAccountPermissionCheckTest.java`: saver lacking Configure or a granted permission in any scope folder fails and lists missing permissions (FR-008); read-only member can view but not mutate (FR-006)
- [ ] T017 [P] [US1] Integration test `SAT/ServiceAccountCauseTest.java`: builds started by a static token carry `ServiceAccountCause`; covers every `Cause.UserIdCause` creation site found in T022 (FR-030)

### Implementation for US1

- [ ] T018 [P] [US1] Implement `SA/StaticToken.java` and token storage in `tokens.xml`/`usage.xml` (hashed, value shown once, debounced usage flush off the request path) honouring data-model.md `StaticToken.expiresAt`, `StaticToken.sha256Hash`, `StaticToken.revoked`, `StaticToken.usage`, token format `jsat_` per research.md R3
- [ ] T019 [US1] Implement `SA/ServiceAccountAuthenticator.java` (`BasicHeaderAuthenticator` extension recognising a `/` in the user name plus `jsat_`/`jsax_` password; rejects disabled/deleted accounts and uuid mismatch; fires `SecurityListener.fireAuthenticated2`; increments `Counters`) and register it in `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` ordering (depends on T008, T009, T018)
- [ ] T020 [US1] Add `Authorization: Bearer jsat_…|jsax_…` handling in `core/src/main/java/jenkins/security/ApiTokenFilter.java` / `BasicHeaderProcessor.java` delegating to the authenticator; verify CLI HTTP/WebSocket paths in `core/src/main/java/hudson/cli/CLIAction.java` and `core/src/main/java/jenkins/websocket/` and edit only if needed (depends on T019)
- [ ] T021 [P] [US1] Implement `SA/ServiceAccountCause.java` (account id; origin fields filled later by US2) and Jelly summary in `SAR/ServiceAccountCause/description.jelly`
- [ ] T022 [US1] Emit `ServiceAccountCause` wherever `Cause.UserIdCause` is created from the current authentication (`ParameterizedJobMixIn`, `core/src/main/java/hudson/cli/BuildCommand.java`, `AbstractProject`/`Job` build endpoints) when authentication is a `ServiceAccountAuthentication` (depends on T021)
- [ ] T023 [US1] Implement save-time permission check in `ServiceAccount`/`ServiceAccountStore` for FR-008 (saver must hold every granted permission in every scope folder; errors list missing permissions) plus FR-009 change-log entries; collision rule per data-model.md `ServiceAccount.name` (depends on T007)
- [ ] T024 [US1] Implement `SA/ServiceAccountsFolderAction.java` (`TransientActionFactory<Item>` for `ItemGroup` + `AccessControlled` non-root items; list, `/new`, `/{name}/configure`, `delete`, `disable`, `enable`, `tokens`, `newToken`, `revokeToken`, `changes`; `@RequirePOST` on mutations; Read to view, Configure to mutate per contracts/ui-and-stapler-endpoints.md and FR-006)
- [ ] T025 [P] [US1] Create Jelly views under `SAR/ServiceAccountsFolderAction/` (`index.jelly` list with last used, `new.jelly`, `configure.jelly` with scope editor offering only `OfferedPermissions`, flags missing scope folders, `tokens.jelly`, `changes.jelly`) and strings in `SAR/Messages.properties`
- [ ] T026 [US1] Register the tab icon/sidebar entry and verify that the Service accounts tab renders for read-only members without mutation controls (depends on T024, T025)

**Checkpoint**: US1 independently functional (MVP).

---

## Phase 4: User Story 2 - Keyless access from GitHub Actions (P2)

**Goal**: A valid GitHub ID token is exchanged for a short-lived scoped Jenkins token.

**Independent Test**: Register provider, add one rule, exchange a valid token; token works in scope and stops at expiry (quickstart step 4).

### Tests for US2

- [ ] T027 [P] [US2] Unit tests `SAU/JwtVerifierTest.java`: RS256/ES256 accepted; `none`, HMAC, unknown alg, missing `kid`, bad signature, expired, not-yet-valid (±60 s skew), wrong/multi-valued audience, unregistered issuer, duplicate claims rejected (research.md R7)
- [ ] T028 [P] [US2] Unit tests `SAU/ClaimMappingTest.java` for the GitHub column of FR-019 (Branch from `base_ref` else `ref`; empty for tags) and `SAU/GlobTest.java` (`*`, `?`, anchored, no backtracking blow-up)
- [ ] T029 [P] [US2] Integration test `SAT/ExchangeEndpointTest.java`: contracts/token-exchange.md statuses 200/400/401/403/429, same ID token exchanged twice, disabled account refused, identical response for unknown vs disabled account, 64 KiB body cap, token and ID token never in logs (FR-024–026, FR-038)
- [ ] T030 [P] [US2] Integration test `SAT/ExchangedTokenAuthTest.java`: issued token works as Basic and Bearer within scope, expires, attribution in `ServiceAccountCause` shows provider, repository, branch, workflow and run id (FR-028, FR-030, SC-011)

### Implementation for US2

- [ ] T031 [P] [US2] Implement `SA/WorkloadIdentityProvider.java` honouring data-model.md `WorkloadIdentityProvider.displayName`, `WorkloadIdentityProvider.issuerUrl`, `WorkloadIdentityProvider.type`, and add the provider list and `ProviderRegistry` to `SA/ServiceAccountGlobalConfiguration.java` (depends on T012)
- [ ] T032 [P] [US2] Implement `SA/jwt/JwksCache.java` (discovery + JWKS via `ProxyConfiguration.newHttpClient()`, 5 s timeouts, 1 MiB cap, https required, cache per data-model.md `WorkloadIdentityProvider` cached JWKS; on unknown `kid` one refetch per provider per 60 s) and `SA/jwt/JwtVerifier.java` (JDK `java.security` only) (depends on T031)
- [ ] T033 [P] [US2] Implement `SA/NormalizedClaims.java` and `SA/ClaimMapping.java` with `GitHubActionsClaimMapping` (FR-019) per data-model.md `NormalizedClaims`
- [ ] T034 [P] [US2] Implement `SA/Glob.java` and `SA/ClaimConditions.java` (exact or glob, empty ignored, Repository case-insensitive, other claims exact; research.md R8)
- [ ] T035 [US2] Implement `SA/TrustRule.java` honouring data-model.md `TrustRule.conditions.repository` (mandatory), `TrustRule.lifetime`, `TrustRule.limitTo`, `TrustRule.providers`, ordered first-full-match evaluation with per-rule non-match reasons; save validation per spec Edge Cases (rule without Repository, lifetime out of range, Limit to not a subset) (depends on T004, T033, T034)
- [ ] T036 [P] [US2] Implement `SA/TokenCodec.java` and `SA/ExchangedToken.java` (`jsax_` + base64url JSON + HMAC from `HMACConfidentialKey`, strict versioned parser) per data-model.md `ExchangedToken` and research.md R3
- [ ] T037 [US2] Implement `SA/ExchangeService.java` (verify → find provider → normalize → check account enabled → evaluate rules on an atomic snapshot of the rule list → mint token) shared by endpoint and tester via an `issue` flag (research.md R10) (depends on T032, T035, T036)
- [ ] T038 [US2] Implement `SA/ExchangeEndpoint.java` (`UnprotectedRootAction` at `/service-account-exchange`, POST JSON only, 64 KiB cap, crumb exclusion, no session, per-source rate limit, generic failure bodies, counters) per contracts/token-exchange.md (depends on T037)
- [ ] T039 [US2] Extend `ServiceAccountAuthenticator` to accept `jsax_` tokens: MAC check, `min(expiresAt, issuedAt+max)` expiry, account live/enabled/uuid, rule exists and still matches stored claims, effective scope = token ∩ account ∩ rule.limitTo, attribution passed to `ServiceAccountAuthentication` and `ServiceAccountCause` (depends on T019, T036)
- [ ] T040 [US2] Add rules endpoints `/{name}/rules` and `saveRules` to `SA/ServiceAccountsFolderAction.java`, and Jelly `SAR/ServiceAccountsFolderAction/rules.jelly` (ordered editor with the five conditions, Limit to, lifetime) (depends on T035)
- [ ] T041 [US2] Add the GitHub preset (`https://token.actions.githubusercontent.com`) as a provider that can be saved from code and from tests; full admin UI is US8 (depends on T031)

**Checkpoint**: US1 + US2 work.

---

## Phase 5: User Story 3 - Pull requests cannot reach deploy permissions (P2)

**Goal**: PR/MR runs match only rules that explicitly name a pull-request event.

**Independent Test**: With only a `main` rule, a PR token targeting `main` is refused; add a PR rule and verify narrowed scope and lifetime.

### Tests for US3

- [ ] T042 [P] [US3] Unit tests `SAU/PullRequestMatchingTest.java`: no Event condition → no match; wildcard Event → no match; explicit `pull_request` matches; `pull_request_target` and `merge_request_event` treated as PR; tag run never matches any Branch condition including `*` (FR-020, SC-004)
- [ ] T043 [P] [US3] Integration test `SAT/PullRequestExchangeTest.java`: scenarios 1–5 of spec US3 end-to-end including narrowed scope (Read and Build only on `pr-checks`) and 30-minute expiry

### Implementation for US3

- [ ] T044 [US3] Implement the PR gate and tag-run rule in `SA/TrustRule.java`/`SA/ClaimConditions.java` and `isPullRequest` in `SA/NormalizedClaims.java` (research.md R8) (depends on T035)
- [ ] T045 [US3] Enforce Limit to narrowing at mint time and at use time in `SA/ExchangeService.java` and `SA/ServiceAccountAuthenticator.java`, and lifetime from the matched rule (FR-022, FR-023) (depends on T037, T039)

**Checkpoint**: SC-004 passes.

---

## Phase 6: User Story 5 - Debug a failing exchange (P2)

**Goal**: Folder members see history and per-rule reasons and re-test without an administrator.

**Independent Test**: Produce a failed exchange; a read-only member sees claims and reasons, cannot see the unexpired raw token, can re-test.

### Tests for US5

- [ ] T046 [P] [US5] Unit test `SAU/ExchangeHistoryTest.java`: ring of 200, unverified-signature attempts not recorded but counted/logged (FR-025, FR-032)
- [ ] T047 [P] [US5] Integration test `SAT/HistoryAndTesterTest.java`: scenarios 1–6 of spec US5, raw token hidden for read-only until `idTokenExp` passes, visible to Configure holders; tester issues nothing and does not change issued-token history (FR-033, FR-034)

### Implementation for US5

- [ ] T048 [P] [US5] Implement `SA/ExchangeHistory.java` (`history.xml`, async batched writes, one lock per account) with entries honouring data-model.md `ExchangeHistoryEntry` fields `result`, `perRuleReasons`, `rawIdToken`, `idTokenExp`
- [ ] T049 [US5] Record verified attempts from `SA/ExchangeService.java` into history (depends on T037, T048)
- [ ] T050 [P] [US5] Implement `SA/RuleTester.java` reusing `ExchangeService` with `issue=false`, plus re-test of a stored entry server-side so the token is never echoed (depends on T037)
- [ ] T051 [US5] Add `/{name}/history`, `/{name}/history/{n}`, `/{name}/tester`, `/{name}/retest?entry=n` to `SA/ServiceAccountsFolderAction.java` with the FR-034 visibility rule; Jelly `history.jelly`, `entry.jelly`, `tester.jelly` in `SAR/ServiceAccountsFolderAction/` (depends on T049, T050)

---

## Phase 7: User Story 6 - Immediate disable and change (P2)

**Goal**: Disable, scope reduction, rule deletion and revocation take effect on the next request.

**Independent Test**: Issue static and exchanged tokens, change the account, confirm the next request reflects it.

### Tests for US6

- [ ] T052 [P] [US6] Integration test `SAT/ImmediateRevocationTest.java`: spec US6 scenarios 1–5 (disable/re-enable, scope reduction, rule deleted, delete then recreate same id, revoked static token); also verifies folder deleted/renamed/moved edge cases (SC-005)

### Implementation for US6

- [ ] T053 [US6] Ensure the account cache in `SA/ServiceAccountStore.java` is invalidated on every save/delete and that `ServiceAccountAuthenticator`/`ServiceAccountACL` re-read the live account on every request without writes (FR-013, FR-014, R4)
- [ ] T054 [US6] Handle folder rename/move/delete and grant to deleted/renamed folders (grants nothing, flagged in the scope editor) in `SA/ServiceAccountStore.java` and `SAR/ServiceAccountsFolderAction/configure.jelly`

---

## Phase 8: User Story 4 - Mirrored repositories on GitHub and GitLab (P3)

**Goal**: One rule works across GitHub and GitLab; authors see and can restrict provider scope.

**Independent Test**: Register both providers, add one rule, exchange both platforms' tokens for the same repository.

### Tests for US4

- [ ] T055 [P] [US4] Unit tests `SAU/GitLabClaimMappingTest.java` (project path with subgroups, `ref` only for branch ref type, `merge_request_event` → `pull_request`, CI config path)
- [ ] T056 [P] [US4] Integration test `SAT/MirroredRepositoryTest.java`: spec US4 scenarios 1–4 including provider restriction and the "applies to every registered provider" statement in the editor

### Implementation for US4

- [ ] T057 [US4] Add `GitLabCIClaimMapping` in `SA/ClaimMapping.java` (FR-019 GitLab column) and register type `GITLAB_CI` (depends on T033)
- [ ] T058 [US4] Implement provider restriction matching in `SA/TrustRule.java` (data-model.md `TrustRule.providers`; empty means all) and update `rules.jelly` to show the all-providers notice and per-provider repository form (FR-021) (depends on T040)

---

## Phase 9: User Story 7 - Long releases and large matrices (P3)

**Goal**: 12-hour tokens survive restart; 256 same-run exchanges produce one token.

**Independent Test**: 256 parallel exchanges give one distinct token; token works after controller restart.

### Tests for US7

- [ ] T059 [P] [US7] Integration test `SAT/TokenReuseTest.java`: 256 concurrent exchanges → one token; below 10 minutes left → new token becomes current; different rule/scope/branch/run → new token (FR-027, SC-007)
- [ ] T060 [P] [US7] `RealJenkinsRule`/restart test `SAT/ExchangedTokenRestartTest.java`: 12-hour token usable after restart (SC-008)

### Implementation for US7

- [ ] T061 [US7] Implement `SA/TokenReuseCache.java` (`ConcurrentHashMap.compute`, key: account uuid, rule id, scope hash, provider, repository, branch, run id; 10-minute threshold) and use it in `SA/ExchangeService.java` (research.md R9)
- [ ] T062 [US7] Verify the signing key persists through `HMACConfidentialKey` and cap token expiry by `ServiceAccountGlobalConfiguration` maximum in `SA/TokenCodec.java` (depends on T036)
- [ ] T063 [P] [US7] Performance check: add `SAT/ExchangePerformanceTest.java` asserting p95 < 150 ms with warm keys and 4,000 token authentications/min with zero config writes (SC-006, SC-009)

---

## Phase 10: User Story 8 - Administrator providers and limits (P3)

**Goal**: Administrator registers presets and self-hosted issuers and sets the maximum lifetime.

**Independent Test**: Add a preset and a self-hosted provider; keys fetched on save; lower max lifetime and verify effect.

### Tests for US8

- [ ] T064 [P] [US8] Integration test `SAT/ProviderAdministrationTest.java`: spec US8 scenarios 1–5 (none by default, keys retrieved on save through proxy and clear error otherwise, hourly refresh, rate-limited refetch, lowered maximum applies to new and existing tokens, duplicate issuer refused)
- [ ] T065 [P] [US8] Integration test `SAT/ServiceAccountsConfigurationAsCodeTest.java`: round trip of contracts/configuration-as-code.md; token values never exported (FR-035)

### Implementation for US8

- [ ] T066 [US8] Implement `SA/ServiceAccountsManagement.java` (`ManagementLink`, `Jenkins.ADMINISTER`): Workload identity providers page (presets for GitHub Actions and GitLab.com, custom issuers, refresh status, warnings when unreachable) with maximum lifetime per data-model.md `ControllerSettings.maxTokenLifetime`; Jelly in `SAR/ServiceAccountsManagement/`
- [ ] T067 [US8] Validate provider save in `SA/WorkloadIdentityProvider.java`: unique `issuerUrl`, https only, immediate discovery/JWKS fetch with error reporting (data-model.md `WorkloadIdentityProvider.issuerUrl`)
- [ ] T068 [P] [US8] Implement hourly refresh `PeriodicWork` in `SA/jwt/JwksCache.java` (or `SA/JwksRefreshWork.java`), keeping existing keys on failure and visible administrator warning
- [ ] T069 [US8] Add the all-accounts list for administrators (FR-007) to `SA/ServiceAccountsManagement.java` with `SAR/ServiceAccountsManagement/accounts.jelly`
- [ ] T070 [P] [US8] Implement configuration-as-code support: `@DataBoundConstructor`/setters on `SA/ServiceAccountGlobalConfiguration.java`, and `SA/ServiceAccountsConfigurer.java` (`apply(Item, List<ServiceAccount>)`, SYSTEM applier skips FR-008 check) per contracts/configuration-as-code.md

---

## Phase 11: User Story 9 - Import an existing bot user (P3)

**Goal**: Administrator proposes a service account from an existing user's offered permissions.

**Independent Test**: Import a user with known permissions and compare the proposal.

### Tests for US9

- [ ] T071 [P] [US9] Integration test `SAT/ImportHelperTest.java`: spec US9 scenarios 1–3; importer must satisfy FR-008; old user untouched

### Implementation for US9

- [ ] T072 [US9] Add `POST /manage/service-accounts/import?user=&folder=` to `SA/ServiceAccountsManagement.java` (permissions via `ACL.hasPermission2(userAuth, p)` on the folder limited to `OfferedPermissions`, omissions reported; proposal handed to the normal editor) with Jelly `import.jelly` in `SAR/ServiceAccountsManagement/`

---

## Phase 12: Polish & Cross-Cutting

- [ ] T073 [P] Add help HTML files and complete `SAR/Messages.properties` (English only) for every UI string; no hard-coded text in Jelly
- [ ] T074 Run `python` `update-since-todo.py` check, `mvn spotless:apply`, license headers and `@Restricted` annotations on all new classes in `core/src/main/java/jenkins/security/serviceaccount/`
- [ ] T075 [P] Security review pass: grep logs/exception messages for token leaks in `SA/**`, confirm no account-existence oracle in `ExchangeEndpoint`, no non-Overall/Read global permission in `ServiceAccountACL`
- [ ] T076 [P] Expose `Counters` read-only on the admin page and via a JMX-style accessor (research.md R12) in `SA/ServiceAccountsManagement.java`
- [ ] T077 Run the full suite `mvn -pl core test -Dtest='jenkins.security.serviceaccount.**'` and `mvn -pl test test -Dtest='jenkins.security.serviceaccount.**'`, then walk through every step of `quickstart.md`

---

## Dependencies & Execution Order

- Setup → Foundational (blocks all) → user stories → Polish.
- **US1 (P1)**: after Foundational; no story dependency (MVP).
- **US2**: after Foundational; uses US1's authenticator and folder action (T019, T024).
- **US3**: after US2 (extends rule matching and exchange).
- **US5**: after US2 (needs `ExchangeService`).
- **US6**: after US1; exchanged-token cases need US2.
- **US4**: after US2 (extends mapping, rules editor).
- **US7**: after US2.
- **US8**: provider model exists from US2; UI/refresh independent of US3–US7.
- **US9**: after US1 and US8 (management link).
- Within a story: tests first (must fail), then models → services → endpoints → views.

## Parallel Opportunities

- Foundational: T003, T004, T005, T006, T009, T012 together.
- US1 tests T014–T017 together; T018 and T021 together; T025 alongside T024.
- US2: T027–T030 together; T031, T033, T034, T036 together.
- After US2: US3, US5, US4, US7, US8 can proceed in parallel by different developers.

### Parallel example: User Story 2

```text
Task: "Unit tests JwtVerifierTest in core/src/test/java/jenkins/security/serviceaccount/JwtVerifierTest.java"
Task: "Implement NormalizedClaims and ClaimMapping in core/src/main/java/jenkins/security/serviceaccount/"
Task: "Implement TokenCodec and ExchangedToken in core/src/main/java/jenkins/security/serviceaccount/"
```

## Implementation Strategy

1. **MVP**: Phase 1, Phase 2, Phase 3 (US1). Validate with quickstart steps 1–2, then demo.
2. **Keyless**: add US2, then US3 (security-critical) before any release containing keyless access.
3. Add US5 and US6 (P2), then US4, US7, US8, US9 (P3), each independently tested.
4. Finish with Phase 12 before merging.

## Notes

- [P] = different files and no incomplete dependencies.
- Edits to shared core files are limited to: `Jenkins.java`, `AbstractItem.java`, `BasicHeaderProcessor.java`, `ApiTokenFilter.java`, cause creation sites, and (only if needed) CLI/WebSocket paths.
- Commit after each task or logical group.
