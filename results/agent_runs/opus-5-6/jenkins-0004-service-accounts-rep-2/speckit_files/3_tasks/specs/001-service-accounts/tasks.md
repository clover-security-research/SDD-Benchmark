# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's gates require automated tests for all changed behaviour, and the quickstart names a test per success criterion.

**Organization**: Tasks are grouped by user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US9)

## Conventions for Every Task

Path abbreviations, relative to the repository root:

| Abbreviation | Path |
|---|---|
| `MAIN/` | `core/src/main/java/jenkins/security/serviceaccounts/` |
| `RES/` | `core/src/main/resources/jenkins/security/serviceaccounts/` |
| `UNIT/` | `core/src/test/java/jenkins/security/serviceaccounts/` |
| `FUNC/` | `test/src/test/java/jenkins/security/serviceaccounts/` |

- New types are `@Restricted(NoExternalUse.class)`, except `ServiceAccountCause`, which is `@since TODO`.
- Java messages go in the `Messages.properties` of the matching subpackage under `RES/`; view text goes in properties files beside the view.
- No inline JavaScript. No token or identity-token text in any log, exception or page, except the single display in FR-017 and the response in FR-036.
- Constraints on a field are defined only in `data-model.md`. Tasks cite them as `Entity.field`.
- Everything stays behind the feature flag, which is off until T122.
- "R*n*" is a section of research.md; "FR", "SC" and "US" refer to spec.md.

## Decisions Made While Generating Tasks

| # | Decision | Reason |
|---|---|---|
| T-A | US2 covers static tokens, scope and account state. Its scenarios about exchanged tokens are implemented and tested in US3 | Exchanged tokens do not exist before US3 |
| T-B | From US3, pull-request runs are detected and always refused. US4 then adds the exact Event match and *Limit to* | Every increment is safe, even between US3 and US4 |
| T-C | US4's "history says" and US8's counters are asserted on the evaluator and the counter object; the pages that show them come with US7 and US9 | Keeps the stories separately testable |
| T-D | Configuration as code is tested through data binding, and with the real plugin in the quickstart | The plugin is not a dependency of the `test` module, and the plan adds no dependency |
| T-E | Tests trust the local identity provider through the test JVM's default `SSLContext` | Production code must have no switch that relaxes HTTPS |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A working build and the feature flag

- [ ] T001 Confirm that JDK 21 or 25 and Maven 3.9.6+ are available and that the build command in `specs/001-service-accounts/quickstart.md` succeeds on the unchanged checkout
- [ ] T002 Create `MAIN/ServiceAccounts.java` with the flag `jenkins.security.serviceaccounts.ServiceAccounts.enabled` (read through `SystemProperties`, default false, R20) and structural folder recognition: `isFolder` and `canOwnAccounts` (R1)
- [ ] T003 [P] Test folder recognition for `Folder`, a `Job`, a non-modifiable item group and the controller root in `FUNC/FolderRecognitionTest.java`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, in-memory registry, service-account authentication and enforcement. After this phase a service-account identity is confined to its scope on every core object, although nobody can create one yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Model and storage

- [ ] T004 [P] Create the enum `MAIN/model/ScopePermission.java` with the bit positions in the ScopePermission table of data-model.md, resolution through `Permission.fromId`, an "offered and enabled" query (FR-005), and mask encoding and decoding. Test it in `UNIT/model/ScopePermissionTest.java`, including fixed bit positions and permissions that are absent or disabled
- [ ] T005 [P] Implement the folder reference table in `MAIN/store/FolderRefs.java`, persisted in `serviceAccounts/folders.xml`, following `FolderRef.id` and `FolderRef.fullName` in data-model.md: create on first reference, look up both ways, rename with descendants, retire. Test it in `UNIT/store/FolderRefsTest.java`, including that a retired reference is never reused for a folder of the same name
- [ ] T006 Create `MAIN/model/Grant.java` following `Grant.folder` and `Grant.permissions` in data-model.md (depends on T004, T005)
- [ ] T007 Create `MAIN/model/ServiceAccount.java` following these fields in data-model.md: `ServiceAccount.uuid`, `ServiceAccount.folder`, `ServiceAccount.name`, `ServiceAccount.description`, `ServiceAccount.scope`, `ServiceAccount.disabled`, `ServiceAccount.revocationEpoch`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt`; include the derived id and structural validation. Rules and tokens are added in T068 and T032. Test it in `UNIT/model/ServiceAccountTest.java` (depends on T006)
- [ ] T008 [P] Create the invisible `MAIN/model/ServiceAccountUserProperty.java` holding the account UUID (R5)
- [ ] T009 Implement `MAIN/store/ServiceAccountRegistry.java`: load `serviceAccounts/<uuid>/config.xml`, publish immutable snapshots indexed by UUID and `IdStrategy.keyFor(id)`, serialize changes, never read disk on lookup. Offer two write paths: reductions apply in memory first, stay applied if saving fails, and report the error; broadening changes are saved first (R5). An unreadable account file must leave its id reserved and refused. Load before any request or build is handled (depends on T007, T008)
- [ ] T010 Test loading, snapshots, both write paths with a failing save, two ids that become equal under a changed `IdStrategy` (R9), and an unreadable file in `FUNC/ServiceAccountRegistryTest.java` (depends on T009)

### Identity and permission evaluation

- [ ] T011 [P] Create `MAIN/access/ServiceAccountAuthentication.java`: name is the account id; carries account UUID, authentication type, optional issued access and provenance; holds no credential in `toString`, serialization or `getCredentials`
- [ ] T012 Implement `MAIN/access/ServiceAccountAccess.java`: `covers`, the intersection over any number of grant lists, live evaluation against the current snapshot, nothing for a disabled, deleted or missing account, and `of(Authentication)`, which also recognises an account by name (R2 layer 3, R3) (depends on T009, T011)
- [ ] T013 Test ancestors, `impliedBy` chains, nested grants, intersections, name-only recognition, unavailable permissions and an account that disappears between two checks in `FUNC/ServiceAccountAccessTest.java` (depends on T012)
- [ ] T014 Implement `MAIN/access/ServiceAccountACL.java`, wrapping a strategy ACL together with its protected object, with the per-object results in the Permissions table of `contracts/token-authentication.md`; delegate unchanged for all other identities (depends on T012)

### Enforcement tests (write first; they must fail before the hooks below) ⚠️

- [ ] T015 Create the shared helper `FUNC/ServiceAccountFixture.java`: enables the flag, creates folders and jobs, creates accounts directly in the registry, and runs code as an account (depends on T009, T011)
- [ ] T016 [P] Write `FUNC/ScopeEnforcementTest.java`: every ScopePermission, inside and outside scope, on items, runs, views, nodes, clouds, computers, users and the controller, under Unsecured, legacy, full-control-once-logged-in, and global and project matrix strategies. Assert that rights of anonymous and authenticated users are not inherited, that calling the strategy's ACL directly is refused, that a `fromSpring`/`toSpring` round trip keeps the narrowing, and that human users get unchanged results (depends on T015, T014)
- [ ] T017 [P] Write `FUNC/ParentFolderTest.java` (FR-041): canonical address and full name reach a granted nested folder; nothing about the parent leaks through its page, `/api/json`, `tree=`, `config.xml`, `/parent/`, `/owner/`, views, search or resource-domain URLs; siblings are invisible (depends on T015, T014)

### Hooks in existing classes

- [ ] T018 [P] Return the wrapped ACL from `getACL()` in `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/Job.java` (depends on T014)
- [ ] T019 [P] Return the wrapped ACL from `getACL()` in `core/src/main/java/hudson/model/View.java`, `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/slaves/Cloud.java` and `core/src/main/java/jenkins/model/IComputer.java` (depends on T014)
- [ ] T020 [P] Return the wrapped ACL from `getACL()` in `core/src/main/java/hudson/model/User.java`, placed so that the rule giving users full control of their own record does not apply to service accounts (depends on T014)
- [ ] T021 [P] Refuse service accounts in `core/src/main/java/hudson/security/SidACL.java` and in the Unsecured strategy in `core/src/main/java/hudson/security/AuthorizationStrategy.java` (depends on T012)
- [ ] T022 [P] Preserve a `ServiceAccountAuthentication` in `fromSpring` and `toSpring` in `core/src/main/java/org/acegisecurity/Authentication.java` (depends on T011)
- [ ] T023 Implement `MAIN/access/ServiceAccountAddressing.java`: the thread-local addressing scope, the request-path and ancestor rule for Item/Read on uncovered parents, and the "last item is covered" barrier; use it from `ServiceAccountACL` (R4) (depends on T014)
- [ ] T024 In `core/src/main/java/jenkins/model/Jenkins.java`, return the wrapped ACL from `getACL()`, open the addressing scope in `getItemByFullName` and `getItem(path, context)`, check the final item outside it, and reload the registry in `reload()` (depends on T023)
- [ ] T025 [P] Add the parent-folder barrier to `core/src/main/java/hudson/model/Api.java` and `core/src/main/java/jenkins/security/stapler/StaplerDispatchValidator.java`, and pass the real target path into the addressing scope in `core/src/main/java/jenkins/security/ResourceDomainRootAction.java` (depends on T023)
- [ ] T026 Make `FUNC/ScopeEnforcementTest.java` and `FUNC/ParentFolderTest.java` pass, then run the "Existing behaviour" tests in `specs/001-service-accounts/quickstart.md` and fix regressions (depends on T018, T019, T020, T021, T022, T024, T025, T016, T017)

**Checkpoint**: Enforcement is proven. User story work can begin.

---

## Phase 3: User Story 1 - Create a narrowly scoped bot with a static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates a scoped account and an expiring static token without an administrator, and a script uses it.

**Independent Test**: As a non-administrator folder owner, create an account and token, then call Jenkins with it for permitted and non-permitted actions.

### Tests for User Story 1 ⚠️

> Write these first and confirm that they fail. Create the minimal type signatures that they need to compile.

- [ ] T027 [P] [US1] Write `FUNC/GrantAuthorizationTest.java` for FR-011, FR-012, FR-013, FR-015 and R16, calling the manager and raw POSTs: all missing folder/permission pairs listed and nothing saved, restricted visible and invisible subfolders, Item/Read users refused, service-account callers refused, unsupported permissions refused, administrators allowed
- [ ] T028 [P] [US1] Write `FUNC/StaticTokenAuthenticationTest.java` for `contracts/token-authentication.md`: Bearer, Basic, CLI over HTTP and WebSocket; wrong id, wrong value and expired → 401 even with anonymous read; foreign Bearer passed on; no session, no crumb, existing session identity ignored; one `fireAuthenticated2` per request; a malformed Authorization header is not logged
- [ ] T029 [P] [US1] Write `FUNC/IdentitySeparationTest.java` for FR-002, FR-003 and R9: id collisions including case, refused form, session and real-password sign-in, refused API-token creation for and by service accounts, refused user configuration, no record recreated for a deleted account, `User.getUrl()`
- [ ] T030 [P] [US1] Write `FUNC/AttributionTest.java` for static tokens: build cause through remote API, CLI and parameterized builds, replaced plain `UserIdCause`, item-change log lines, exported cause fields
- [ ] T031 [P] [US1] Write `FUNC/ServiceAccountPagesTest.java` for the US1 rows of `contracts/web-ui.md`: visibility with Item/Read and 404 without it, creation, field errors, value shown once with `no-store`, `/api/json` matching the page

### Implementation for User Story 1

- [ ] T032 [US1] Create `MAIN/model/StaticToken.java` following `StaticToken.uuid`, `StaticToken.name`, `StaticToken.createdBy`, `StaticToken.createdAt` and `StaticToken.expiresAt` in data-model.md, and add `ServiceAccount.tokens` (data-model.md) with its `ApiTokenStore` to `MAIN/model/ServiceAccount.java`; generate and parse the `jsas_` format (R6). Test in `UNIT/model/StaticTokenTest.java`
- [ ] T033 [P] [US1] Implement `MAIN/store/ServiceAccountUsage.java`: last use and use count per account and static token in memory, flushed to `usage.xml` every 5 minutes and at shutdown
- [ ] T034 [P] [US1] Implement `MAIN/model/ChangeRecord.java` following `ChangeRecord.time`, `ChangeRecord.user`, `ChangeRecord.action` and `ChangeRecord.summary` in data-model.md, with the bounded `changes.xml` history and an INFO log line per change (FR-048)
- [ ] T035 [US1] Implement `MAIN/manage/GrantChecker.java`: manage right, hold check on each grant's folder and the existing folders below it, subset detection, refusal of service-account callers, and a failure listing folder/permission pairs with invisible folders unnamed (R16)
- [ ] T036 [US1] Implement `MAIN/manage/ServiceAccountManager.java` with create, edit description and scope, create token and revoke token. It is the only place that checks rights, validates input, checks collisions with user records and the realm (R9), writes the registry and user record, and records changes (depends on T032, T034, T035)
- [ ] T037 [US1] Implement static-token verification in `MAIN/token/ServiceAccountTokenAuthenticator.java`: lookup by embedded UUID, exact expiry, account state, id comparison through `IdStrategy`, usage, no disk access (depends on T032, T033)
- [ ] T038 [US1] Call the authenticator from `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` ahead of existing authenticators, with the routing table in R8, the API-token request attribute for the crumb exclusion, and the header value removed from the decoding log message (depends on T037)
- [ ] T039 [P] [US1] Refuse human sign-in as a service account's id in `core/src/main/java/jenkins/security/BasicHeaderRealPasswordAuthenticator.java`, `core/src/main/java/hudson/security/AuthenticationProcessingFilter2.java` and `core/src/main/java/hudson/security/HttpSessionContextIntegrationFilter2.java` (every request, R9)
- [ ] T040 [US1] Change impersonation, `get2`, `getUrl`, `rekey` and configuration submission in `core/src/main/java/hudson/model/User.java` as described in R9
- [ ] T041 [P] [US1] Refuse service-account records and callers in every web method of `core/src/main/java/jenkins/security/ApiTokenProperty.java` (R9)
- [ ] T042 [US1] Create `MAIN/audit/ServiceAccountCause.java` following `ServiceAccountCause.accountUuid`, `ServiceAccountCause.accountId` and `ServiceAccountCause.authenticationType` in data-model.md, with its description view under `RES/audit/ServiceAccountCause/`, and attach it in `MAIN/audit/ServiceAccountCauseHandler.java` (R11)
- [ ] T043 [P] [US1] Log item changes made by service accounts at INFO in `MAIN/audit/ServiceAccountItemChangeLogger.java`, escaping control characters
- [ ] T044 [US1] Implement rename and move in `MAIN/store/ServiceAccountItemListener.java`: update folder references, replace the user record, and disable and flag the account if its new id belongs to a person (R5). Test in `FUNC/FolderRenameTest.java`, including nested folders and a static token that keeps working (depends on T036)
- [ ] T045 [US1] Implement `MAIN/manage/ServiceAccountsAction.java`, `MAIN/manage/ServiceAccountsActionFactory.java` and `MAIN/manage/ServiceAccountPage.java` with the list, account page, `create`, `configSubmit`, `createToken`, `revokeToken` and `/api/json` in `contracts/web-ui.md`; all changes go through the manager (depends on T036)
- [ ] T046 [US1] Create the views and help for the list, creation form, scope editor for the account's own folder, static tokens, change history and rename warning in `RES/manage/ServiceAccountsAction/` and `RES/manage/ServiceAccountPage/` (depends on T045)
- [ ] T047 [US1] Add the `pages/service-accounts` entry to `webpack.config.js`, with the scope editor and one-time token display in `src/main/js/pages/service-accounts/index.js`, styles in `src/main/scss/pages/_service-accounts.scss` included from `src/main/scss/pages/_index.scss`, and tests in `src/test/js/service-accounts.test.js` (depends on T046)
- [ ] T048 [US1] Extend `FUNC/ScopeEnforcementTest.java` to use static tokens over the remote API, CLI HTTP and CLI WebSocket (SC-002), then make all US1 tests pass and run manual check 1 in `specs/001-service-accounts/quickstart.md` (depends on T038, T039, T040, T041, T042, T043, T044, T047)

**Checkpoint**: A folder owner can create and use a scoped bot.

---

## Phase 4: User Story 2 - Turn a bot off or narrow it immediately (Priority: P1)

**Goal**: Disabling, deleting or narrowing an account takes effect on the next request and survives restarts.

**Independent Test**: Create a static token, disable the account and confirm that the next request is rejected. The exchanged-token half is T062 (decision T-A).

### Tests for User Story 2 ⚠️

- [ ] T049 [US2] Write `FUNC/RevocationTest.java` with `JenkinsSessionExtension`: each Static row of the Revocation table in `contracts/token-authentication.md`, before and after a restart; delete and recreate with the same id; delete and recreate the folder; folder removed while Jenkins is down; disabling still effective when saving fails; a build running as its triggering identity loses access (FR-046)
- [ ] T050 [US2] Extend `FUNC/GrantAuthorizationTest.java` with FR-014: an owner who does not hold the scope can disable, delete, revoke and narrow, but cannot re-enable or create a token

### Implementation for User Story 2

- [ ] T051 [US2] Add disable (new `ServiceAccount.revocationEpoch`, data-model.md), enable and delete to `MAIN/manage/ServiceAccountManager.java`, using the registry's reduction path for disable and delete
- [ ] T052 [US2] Handle folder deletion in `MAIN/store/ServiceAccountItemListener.java` (delete its accounts, remove grants to it, retire the references), and quarantine accounts whose folder is missing after items load in `MAIN/store/ServiceAccountRegistry.java` (R5) (depends on T051)
- [ ] T053 [US2] Add `enable`, `disable` and `doDelete` to `MAIN/manage/ServiceAccountPage.java`, with one-click *Disable* and visible status in `RES/manage/ServiceAccountPage/` and `RES/manage/ServiceAccountsAction/` (depends on T051)
- [ ] T054 [US2] Make the US2 tests pass and run the static-token part of manual check 2 in `specs/001-service-accounts/quickstart.md` (depends on T052, T053)

**Checkpoint**: MVP. Scoped bots can be created, used and contained.

---

## Phase 5: User Story 3 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

**Goal**: A pipeline exchanges its identity token for a short-lived Jenkins token that is revocable at once.

**Independent Test**: Register a test identity provider, add a rule, exchange a signed token and start a build with the result.

**⚠️** Do not enable US3 without US4. Until US4, every pull-request run is refused (decision T-B).

### Tests for User Story 3 ⚠️

- [ ] T055 [US3] Create `FUNC/TestIdentityProvider.java`: a local HTTPS server with discovery and key endpoints, generated RSA and EC keys, key rotation, outage simulation, request counting, and builders for GitHub and GitLab tokens. Generate the certificate for `localhost` with the JDK's `keytool` and trust it through the test JVM's default `SSLContext` (decision T-E)
- [ ] T056 [P] [US3] Write `UNIT/oidc/JwtVerifierTest.java` for R12: accepted algorithms; `none`, HMAC, key-type and `alg` mismatch, short RSA key, `crit`, missing or ambiguous `kid`; time tolerance; audience forms; oversized and deeply nested JSON; string claims that look like JSON or `null` stay strings
- [ ] T057 [P] [US3] Write `UNIT/oidc/ClaimNormalizerTest.java` for FR-029, FR-030 and R14: branches, tags named `main`, every pull-request signal for both types, GitLab child and fork pipelines, ambiguous `@refs/`, empty strings, length limits
- [ ] T058 [P] [US3] Write `UNIT/oidc/ClaimPatternTest.java` for R15: `*`, `**`, case, repository validation, and a time bound on adversarial patterns
- [ ] T059 [P] [US3] Write `UNIT/token/ExchangedTokenCodecTest.java`: round trip, any changed byte rejected, unknown version, malformed input, and size with 50 grants and maximum-length claims
- [ ] T060 [P] [US3] Write `FUNC/ExchangeTest.java` for `contracts/exchange-api.md`: every row of the error table, byte-identical 403 responses, `no-store`, no cookie, no crumb, 405, repeated exchange, root URL never taken from the Host header, both provider types, `/service-accounts/exchange` as the only crumb-exempt path (depends on T055)
- [ ] T061 [P] [US3] Write `FUNC/ProviderConfigurationTest.java` for FR-019 to FR-021 and R13: administrators only, issuer mismatch, HTTP and redirects refused, save fails if unreachable, one shared refresh per minute for unknown keys, keys usable for 24 hours and across a restart, proxy used, form absent from the System page (depends on T055)
- [ ] T062 [US3] Extend `FUNC/RevocationTest.java` with each Exchanged row of the Revocation table, before and after a restart: disable then enable, rule deleted and recreated by name, rule edited so that the run no longer matches, provider removed and added again, scope narrowed and widened, folder renamed (depends on T055)

### Implementation for User Story 3

- [ ] T063 [US3] Implement `MAIN/oidc/IdentityProvider.java` following `IdentityProvider.uuid`, `IdentityProvider.displayName`, `IdentityProvider.issuer` and `IdentityProvider.type` in data-model.md, and `MAIN/oidc/WorkloadIdentityProviderConfiguration.java` with `maximumTokenLifetimeMinutes` (data-model.md, IdentityProvider section), symbol `workloadIdentityProviders` and category Unclassified (R17)
- [ ] T064 [US3] Implement `MAIN/oidc/ProviderKeys.java` and `MAIN/oidc/ProviderKeysRefresh.java` as in R13, with `keys`, `fetchedAt` and `lastError` as described in data-model.md (IdentityProvider section), persisted in `workloadIdentityKeys/<uuid>.xml` (depends on T063)
- [ ] T065 [P] [US3] Implement `MAIN/oidc/JwtVerifier.java` with bounded JSON parsing as in R12, returning a fixed reason per failure in the exchange contract; report expiry separately so that the tester can continue
- [ ] T066 [P] [US3] Implement `MAIN/oidc/NormalizedClaims.java` and `MAIN/oidc/ClaimNormalizer.java` (GitHub and GitLab) following these fields in data-model.md: `NormalizedClaims.repository`, `NormalizedClaims.branch`, `NormalizedClaims.environment`, `NormalizedClaims.event`, `NormalizedClaims.workflow`, `NormalizedClaims.runId`, `NormalizedClaims.pullRequest`; include all signals in R14
- [ ] T067 [P] [US3] Implement the linear matcher in `MAIN/oidc/ClaimPattern.java` (R15)
- [ ] T068 [US3] Create `MAIN/model/TrustRule.java` following these fields in data-model.md: `TrustRule.uuid`, `TrustRule.name`, `TrustRule.providers`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.lifetimeMinutes`; add `ServiceAccount.rules` (data-model.md) to `MAIN/model/ServiceAccount.java` (depends on T063, T067)
- [ ] T069 [US3] Implement `MAIN/exchange/RuleEvaluator.java`: ordered evaluation, first match wins, a reason code per rule in the order given under Matching in data-model.md, and refusal of every pull-request run (decision T-B). Test in `UNIT/exchange/RuleEvaluatorTest.java` (depends on T068, T066)
- [ ] T070 [US3] Implement `MAIN/token/ExchangedTokenCodec.java` with a dedicated `HMACConfidentialKey` and constant-time comparison, following these fields in data-model.md: `ExchangedToken.v`, `ExchangedToken.i`, `ExchangedToken.a`, `ExchangedToken.e`, `ExchangedToken.r`, `ExchangedToken.p`, `ExchangedToken.g`, `ExchangedToken.c`, `ExchangedToken.t`, `ExchangedToken.x`; report tokens above the limit in R7 as too large (depends on T066)
- [ ] T071 [US3] Implement `MAIN/exchange/TokenExchanger.java`: the processing order in R18, a new token for every exchange (R7), lifetime capped at the controller maximum, and a FINE log with the reason on failure (depends on T064, T065, T069, T070)
- [ ] T072 [US3] Implement `MAIN/exchange/TokenExchangeAction.java` and `MAIN/exchange/TokenExchangeCrumbExclusion.java` as in `contracts/exchange-api.md`, reading at most 64 KiB (depends on T071)
- [ ] T073 [US3] Accept `jsax_` tokens in `MAIN/token/ServiceAccountTokenAuthenticator.java` with every check in R7, and intersect issued access with the current scope through `MAIN/access/ServiceAccountAccess.java` (depends on T070, T069)
- [ ] T074 [US3] Add the provenance and issued-access fields of ServiceAccountCause in data-model.md (`ServiceAccountCause.provider`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow`, `ServiceAccountCause.runId`, `ServiceAccountCause.issuedAccess`) to `MAIN/audit/ServiceAccountCause.java`, its handler, its escaped view and `MAIN/audit/ServiceAccountItemChangeLogger.java`; never export issued access. Extend `FUNC/AttributionTest.java` with simultaneous pipelines and merged queue items (SC-010) (depends on T073)
- [ ] T075 [US3] Add create, update, delete and reorder of rules to `MAIN/manage/ServiceAccountManager.java` with the hold checks in FR-013 and R16, and extend `FUNC/GrantAuthorizationTest.java` accordingly (depends on T068)
- [ ] T076 [US3] Implement `MAIN/manage/WorkloadIdentityProvidersLink.java` with views in `RES/manage/WorkloadIdentityProvidersLink/`: presets, custom issuer, maximum lifetime, last refresh and error, fetch on save, number of rules affected by a removal. Hide the configuration from the System page in `MAIN/manage/ServiceAccountsConfigurationVisibilityFilter.java` (R17) (depends on T064, T068)
- [ ] T077 [US3] Add `createRule`, `updateRule`, `deleteRule` and `reorderRules` to `MAIN/manage/ServiceAccountPage.java`, with a rule editor for one selected provider in `RES/manage/ServiceAccountPage/` and `src/main/js/pages/service-accounts/rule-editor.js`, tested in `src/test/js/service-accounts.test.js` (depends on T075)
- [ ] T078 [US3] Make all US3 tests in `UNIT/` and `FUNC/` pass (depends on T072, T074, T076, T077)

**Checkpoint**: Branch pipelines work without a stored secret. Pull-request runs get nothing.

---

## Phase 6: User Story 4 - Pull requests get only pull-request access (Priority: P1)

**Goal**: A pull-request run matches only a rule that names its event exactly, and gets only that rule's limited access.

**Independent Test**: With only a `main` rule, exchange from a pull request targeting `main` and confirm refusal. Add the pull-request rule and confirm the narrow access.

### Tests for User Story 4 ⚠️

- [ ] T079 [US4] Write `FUNC/PullRequestIsolationTest.java` (SC-004): every FR-030 event against rules with an empty, glob, different and exact Event; GitLab child and fork pipelines; `main` and pull-request tokens for one account stay separate; 30-minute lifetime; *Limit to* enforced on items below a scope folder; a build started with a limited token and run as its triggering identity keeps the limit, also when queue items merge and after a restart

### Implementation for User Story 4

- [ ] T080 [US4] Replace the blanket refusal in `MAIN/exchange/RuleEvaluator.java` with the exact Event match (FR-026, Matching step 2 in data-model.md), keep the reason "does not apply to pull requests", add a specific reason for GitLab child pipelines (R14), and extend `UNIT/exchange/RuleEvaluatorTest.java`
- [ ] T081 [US4] Add `TrustRule.limitTo` (data-model.md) to `MAIN/model/TrustRule.java` with subset validation; use it as issued access in `MAIN/exchange/TokenExchanger.java`, intersect the rule's current value on every check in `MAIN/access/ServiceAccountAccess.java`, and use it for the hold check in `MAIN/manage/ServiceAccountManager.java` (FR-013, FR-027, FR-042)
- [ ] T082 [US4] Narrow `Queue.Item.authenticate2()` in `core/src/main/java/hudson/model/Queue.java` to the issued access in the build's causes when the resolved identity is the same account, intersecting merged causes (R10)
- [ ] T083 [US4] Add *Limit to* and pull-request guidance to the rule editor in `RES/manage/ServiceAccountPage/` and `src/main/js/pages/service-accounts/rule-editor.js`, tested in `src/test/js/service-accounts.test.js` (depends on T081)
- [ ] T084 [US4] Add narrowed *Limit to* to `FUNC/RevocationTest.java` and limited rules to `FUNC/GrantAuthorizationTest.java`, make all US4 tests pass, and run `QueueTest` (depends on T080, T081, T082, T083)

**Checkpoint**: All P1 stories are complete. Keyless access is safe to enable for evaluation.

---

## Phase 7: User Story 5 - Reach a shared folder (Priority: P2)

**Goal**: An owner adds another folder to a scope, only with permissions they hold there.

**Independent Test**: As a user with Build on a shared folder, add the grant and start a job there with the bot. Repeat as a user without Build and confirm that the save is refused.

- [ ] T085 [US5] Write `FUNC/SharedFolderTest.java`: all four US5 scenarios; the picker lists only visible folders; hidden folders are unnamed in pages, `/api/json`, errors and change records; hidden grants can be kept or removed; an unknown reference and a hidden folder give the same error
- [ ] T086 [US5] Add `folderCandidates` to `MAIN/manage/ServiceAccountsAction.java`, and submission of hidden grants by reference to `MAIN/manage/ServiceAccountPage.java` (depends on T085)
- [ ] T087 [US5] Show folders the viewer cannot read as "Hidden folder" in all views under `RES/manage/`, in `/api/json`, and in change records, which must store folder references so that each viewer gets the right text (`MAIN/model/ChangeRecord.java`) (depends on T086)
- [ ] T088 [US5] Add the *Add folder* picker with multiple ordered grants to `src/main/js/pages/service-accounts/index.js` and `RES/manage/ServiceAccountPage/`, tested in `src/test/js/service-accounts.test.js` (depends on T086)
- [ ] T089 [US5] Make `FUNC/SharedFolderTest.java` pass and run manual check 3 in `specs/001-service-accounts/quickstart.md` (depends on T087, T088)

**Checkpoint**: Bots can use shared folders without seeing their parents.

---

## Phase 8: User Story 6 - One rule for a mirrored repository (Priority: P2)

**Goal**: One rule trusts several explicitly selected providers.

**Independent Test**: Select two providers on one rule and exchange from each, then exchange from a third registered provider with the same repository name and confirm refusal.

- [ ] T090 [P] [US6] Write `FUNC/MultiProviderRuleTest.java`: all three US6 scenarios, and tokens from a provider that is later deselected are refused
- [ ] T091 [US6] Allow several providers in the rule editor in `RES/manage/ServiceAccountPage/` and `src/main/js/pages/service-accounts/rule-editor.js`, showing the repository as written on each and the advice in FR-025, with none preselected; test in `src/test/js/service-accounts.test.js`
- [ ] T092 [US6] Accept several providers in the rule submission in `MAIN/manage/ServiceAccountPage.java`, naming each change of providers in the change record, and make `FUNC/MultiProviderRuleTest.java` pass (depends on T090, T091)

**Checkpoint**: Mirrored repositories need one rule.

---

## Phase 9: User Story 7 - Debug a failed exchange (Priority: P2)

**Goal**: A folder member sees why an exchange failed and re-tests it against current rules.

**Independent Test**: Cause a mismatch, view it as an Item/Read user, have the owner fix the rule, and re-test the same entry.

### Tests for User Story 7 ⚠️

- [ ] T093 [P] [US7] Write `FUNC/ExchangeHistoryTest.java` for FR-052 to FR-054, FR-056 and FR-058: separate limits, merged repeats, survival across a restart, disabled-account reason, unverified attempts only counted, no signature or original token, masked e-mail addresses (nested too), hostile claims escaped, nothing visible without Item/Read
- [ ] T094 [P] [US7] Write `FUNC/RuleTesterTest.java` for FR-055: pasted token and history entry, result per rule, expired but verified token marked and evaluated, unverified token shows no rule results, no Jenkins token issued, nothing retained, exactly one input accepted

### Implementation for User Story 7

- [ ] T095 [US7] Implement `MAIN/exchange/ExchangeHistory.java` with the `history.xml` rings and `UnverifiedCounter`, following these fields in data-model.md: `ExchangeHistoryEntry.id`, `ExchangeHistoryEntry.time`, `ExchangeHistoryEntry.lastTime`, `ExchangeHistoryEntry.count`, `ExchangeHistoryEntry.provider`, `ExchangeHistoryEntry.result`, `ExchangeHistoryEntry.rule`, `ExchangeHistoryEntry.ruleResults`, `ExchangeHistoryEntry.normalizedClaims`, `ExchangeHistoryEntry.rawHeader`, `ExchangeHistoryEntry.rawClaims`, `ExchangeHistoryEntry.fingerprint`
- [ ] T096 [US7] Record every attempt from `MAIN/exchange/TokenExchanger.java` without disk access in the request; do nothing for unknown accounts (depends on T095)
- [ ] T097 [US7] Implement `MAIN/manage/RuleTester.java` on the existing verifier, normalizer and evaluator (depends on T095)
- [ ] T098 [US7] Add `history`, `history/<id>`, `tester` and `test` to `MAIN/manage/ServiceAccountPage.java`, with views in `RES/manage/ServiceAccountPage/` and behaviour in `src/main/js/pages/service-accounts/rule-tester.js`; use `ExchangeHistoryEntry.id` for *Re-test* and show claims only as escaped text (depends on T096, T097)
- [ ] T099 [US7] Make all US7 tests pass and run manual checks 4 and 5 in `specs/001-service-accounts/quickstart.md`; if no real pipeline can reach the controller, report check 4 as not run (depends on T098)

**Checkpoint**: Teams can debug exchanges without an administrator.

---

## Phase 10: User Story 8 - Long releases and matrix fan-out (Priority: P2)

**Goal**: 12-hour tokens survive restarts, and 256 jobs can exchange within a minute.

**Independent Test**: Issue a 12-hour token, restart and reuse it; run 256 concurrent exchanges for one run.

- [ ] T100 [P] [US8] Write `FUNC/ExchangeLoadTest.java`: 256 concurrent exchanges for one run all succeed (SC-007), 95th percentile under 150 ms with keys loaded (SC-006), sustained calls at the rate in SC-008 with no account or user file read or written, and exchanges that still succeed during a flood of invalid tokens
- [ ] T101 [P] [US8] Write `FUNC/LongLivedTokenTest.java`: a 12-hour token works after a restart until its exact expiry (SC-009), a later run gets its rule's full lifetime, and a lowered maximum caps new tokens only
- [ ] T102 [P] [US8] Implement the grouped, bounded list in `MAIN/token/ActiveTokens.java` as described under ExchangedToken in data-model.md, with tests in `UNIT/token/ActiveTokensTest.java` for grouping, expiry and the limit
- [ ] T103 [P] [US8] Implement `MAIN/audit/ServiceAccountMetrics.java` with the counters in `contracts/web-ui.md`, counting unregistered issuers together, with tests in `UNIT/audit/ServiceAccountMetricsTest.java`
- [ ] T104 [US8] Record active tokens and counters from `MAIN/exchange/TokenExchanger.java` and `MAIN/token/ServiceAccountTokenAuthenticator.java` (depends on T102, T103)
- [ ] T105 [US8] Show *Active tokens* in `RES/manage/ServiceAccountPage/` and `/api/json`, noting that tokens issued before the last restart are not listed but still work; omit revoked ones (FR-057) (depends on T104)
- [ ] T106 [US8] Make all US8 tests pass, fixing any lock contention or disk access they reveal in `MAIN/exchange/` and `MAIN/token/` (depends on T100, T101, T105)

**Checkpoint**: Ready for large and long pipelines.

---

## Phase 11: User Story 9 - Administer and migrate across the controller (Priority: P3)

**Goal**: Administrators review all accounts, import bot users and configure everything as code.

**Independent Test**: Import a bot user, compare the proposed scope with its permissions, and apply a configuration-as-code file defining a provider and an account.

### Tests for User Story 9 ⚠️

- [ ] T107 [P] [US9] Write `FUNC/ServiceAccountsLinkTest.java`: administrators only, all columns, quarantined accounts can only be deleted, flagged accounts, counters in `/api/json`
- [ ] T108 [P] [US9] Write `FUNC/UserImportTest.java`: proposal limited to FR-005 without global permissions, review before saving, old user and its tokens unchanged, unresolvable user, name collision, administrators only
- [ ] T109 [P] [US9] Write `FUNC/ServiceAccountsConfigurationTest.java` for `contracts/configuration-as-code.md` through data binding (decision T-D): applying twice adds no change record and keeps UUIDs and live tokens, replacement rules, folder created later, unregistered issuer, both elements in either order, unreachable provider saved, no static-token attribute, export without secrets

### Implementation for User Story 9

- [ ] T110 [US9] Implement `MAIN/manage/ServiceAccountsLink.java` with views in `RES/manage/ServiceAccountsLink/`: list, quarantined and flagged accounts, counters and `/api/json`; allow administrators to delete quarantined accounts through `MAIN/manage/ServiceAccountManager.java`
- [ ] T111 [US9] Implement `MAIN/manage/UserImport.java` with its form and review step in `RES/manage/UserImport/`, linked from the global list (FR-060) (depends on T110)
- [ ] T112 [US9] Implement `MAIN/manage/ServiceAccountsConfiguration.java` with symbol `serviceAccounts`, data-bound types for folders, accounts, grants and rules, an idempotent apply through `ServiceAccountManager`, and pending entries applied when items load or are created; hide it in `MAIN/manage/ServiceAccountsConfigurationVisibilityFilter.java` (R17)
- [ ] T113 [US9] Make applying providers as code match by issuer and accept an unreachable provider in `MAIN/oidc/WorkloadIdentityProviderConfiguration.java`, while the form still refuses it (plan decision P6)
- [ ] T114 [US9] Make all US9 tests pass and run manual check 6 in `specs/001-service-accounts/quickstart.md` with the Configuration as Code plugin (depends on T107, T108, T109, T111, T112, T113)

**Checkpoint**: All user stories are complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Release checks, then turning the feature on

- [ ] T115 [P] Write `FUNC/SecretLeakTest.java` (SC-012): exercise every flow, including failures, with logging at FINEST, then scan the home directory, logs, exports, `/api` output and pages for every token used, and for each part that would make one usable
- [ ] T116 [P] Write `FUNC/FeatureFlagTest.java` for the flag-off behaviour in R20: no pages, exchange returns 404, tokens refused, accounts have no permissions, ids and records still protected, and everything works again when turned on
- [ ] T117 [P] Search published plugins for casts of `getACL()` results and for direct use of strategy ACLs, using a source such as `usage-in-plugins`, and record the affected plugins and outcome in `specs/001-service-accounts/plugin-compatibility.md`
- [ ] T118 [P] Draft the jenkins.io documentation in `specs/001-service-accounts/documentation.md`: setup for owners and administrators, GitHub and GitLab examples, and these warnings: re-registered repository names, `workflow_run` and `issue_comment`, GitLab child pipelines (R14), separate accounts for pull requests and deployment (R10), realms that replace the filter chain (R8), addresses through parent views (R4), and downgrade (R20)
- [ ] T119 [P] Check keyboard use, labels, dark theme and content security policy on all new pages, and correct `RES/manage/`, `src/main/js/pages/service-accounts/` and `src/main/scss/pages/_service-accounts.scss`
- [ ] T120 Run all automated checks in `specs/001-service-accounts/quickstart.md`, including lint, Spotless, Checkstyle and SpotBugs, and fix every failure (depends on T115, T116, T119)
- [ ] T121 Review the changes to existing classes listed in `specs/001-service-accounts/plan.md` and all of `MAIN/` for permission bypasses, information leaks and missing `@POST` or checks; fix findings and add a regression test for each in `FUNC/` (depends on T120)
- [ ] T122 Change the flag's default to true in `MAIN/ServiceAccounts.java` and rerun the full suite. **Requires human approval first**: security review, decisions P1 to P6 in plan.md and D1 to D10 in spec.md, and the plugin results. Without recorded approval, leave the flag off and this task open. Code freeze is 23 February 2027 (depends on T117, T118, T121)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─▶ US3 ─▶ US4 ─┬─▶ US6
                              │                      ├─▶ US7
                              └─▶ US5                ├─▶ US8
                                                     └─▶ US9 (counters need US8)
                                          all stories ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | Disables accounts and tokens created there |
| US3 | US1, US2 | Uses the manager, authenticator and revocation epoch |
| US4 | US3 | Extends rules and exchanged tokens |
| US5 | US1 | Scenario 4's "unlimited trust rule" part also needs US3 |
| US6 | US3 | Extends the rule editor |
| US7 | US3, US4 | Shows and re-tests evaluator results |
| US8 | US3 | Measures and lists exchanged tokens |
| US9 | US2, US4, US8 | Configures complete rules and shows counters |

### Within Each User Story

- Tests are written first and must fail before implementation.
- Model, then manager or service, then pages, then the closing check.
- These files are changed by several stories, so work on them one story at a time: `ServiceAccountManager.java`, `ServiceAccountPage.java` and its views, `TokenExchanger.java`, `rule-editor.js`, `service-accounts.test.js`, `RevocationTest.java`, `GrantAuthorizationTest.java`.

### Parallel Opportunities

- **Foundational**: T004, T005 and T008; then T016 and T017; then T018 to T022.
- **US1**: tests T027 to T031; then T033, T034, T039, T041 and T043.
- **US3**: tests T056 to T059 at once, T060 and T061 after T055; then T065, T066 and T067.
- **US7**: T093 and T094. **US8**: T100, T101, T102 and T103. **US9**: T107, T108 and T109.
- **Across stories**: US5 can run beside US2, and after US4, the server-side parts of US6, US7 and US8 can run side by side, if changes to the shared files above are coordinated.
- **Polish**: T115 to T119.

---

## Parallel Example: User Story 1

```text
Task: "T027 Write FUNC/GrantAuthorizationTest.java"
Task: "T028 Write FUNC/StaticTokenAuthenticationTest.java"
Task: "T029 Write FUNC/IdentitySeparationTest.java"
Task: "T030 Write FUNC/AttributionTest.java"
Task: "T031 Write FUNC/ServiceAccountPagesTest.java"
```

## Parallel Example: User Story 3

```text
Task: "T065 Implement MAIN/oidc/JwtVerifier.java"
Task: "T066 Implement MAIN/oidc/NormalizedClaims.java and ClaimNormalizer.java"
Task: "T067 Implement MAIN/oidc/ClaimPattern.java"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational. Do not continue until T026 passes; every later guarantee depends on it.
2. Complete US1 and US2. US1 is the smallest demonstrable increment, but a bot that cannot be turned off should not be released, so the MVP is both.
3. **Stop and validate** with manual checks 1 and 2.

### Incremental Delivery

1. **US3 and US4 together**: keyless access. Merge separately, but enable only together.
2. **US5 to US8**: any order after their dependencies.
3. **US9**: administration at scale.
4. **Polish**: T122 last, after human approval.

Each phase can be merged on its own with the flag off.

---

## Notes

- Commit after each task or logical group.
- SC-001 and SC-011 are timed with people and SC-013 is measured after release, so no task here proves them.
