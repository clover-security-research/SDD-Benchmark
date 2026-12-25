# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing, Project Structure) names the unit and integration test classes, and quickstart.md defines the automated checks. Test tasks are placed before the implementation they cover in each phase.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7, from spec.md)
- Constrained fields are cited as `data-model.md` `Entity.field` in the task that implements them

## Path Conventions

- Main code: `core/src/main/java/jenkins/security/serviceaccount/` (abbreviated `SA/` below)
- Tests: `core/src/test/java/jenkins/security/serviceaccount/` (abbreviated `SA-test/`)
- Views: `core/src/main/resources/jenkins/security/serviceaccount/`
- Feature docs: `specs/001-service-accounts-keyless/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build works and create the package skeleton

- [X] T001 Confirm JDK 21 or 25 and the Maven wrapper are available, and that `mvn -pl core -am -DskipTests compile` succeeds, per the Setup section of `specs/001-service-accounts-keyless/quickstart.md`
- [X] T002 [P] Create `core/src/main/java/jenkins/security/serviceaccount/package-info.java` with a package Javadoc describing the feature (plan.md Project Structure)
- [X] T003 [P] Create `core/src/test/java/jenkins/security/serviceaccount/package-info.java` for the feature's test package

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, persistence, token and authentication framework, and scope enforcement. MUST be complete before any user story work begins.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Run spike T0 from research.md R-1 and R-12. Read `AbstractItem.getACL()` in `core/src/main/java/hudson/model/AbstractItem.java` and `AuthorizationStrategy.getACL(AbstractItem)` in `core/src/main/java/hudson/security/AuthorizationStrategy.java`. Confirm that every item permission check reaches them, including plugin folder items, and find the setter that the controller's authorization strategy is wrapped through. Find the build-scheduling point that accepts an `Authentication` (`core/src/main/java/hudson/model/ParameterizedJobMixIn.java` or `core/src/main/java/hudson/model/Queue.java`). Record the answers under R-1 and R-12 in `specs/001-service-accounts-keyless/research.md`, including any path that bypasses `getACL(AbstractItem)`
- [ ] T005 [P] Create `SA/Messages.java` and `SA/Messages.properties` using the standard Jenkins `Localizable` pattern for all user-facing strings in this feature
- [X] T006 [P] Create `SA/ServiceAccountPermissions.java` with the allowed permission set from FR-005: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts. Add Credentials/View only when `jenkins/telemetry/impl/OptionalPermissions.java` finds it. Global permissions are excluded. The allowed set applies to `data-model.md` `ScopeGrant.permissions`
- [X] T007 [P] Create `SA/ScopeGrant.java` with `folder` (`data-model.md` `ScopeGrant.folder`: full name of an item group) and `permissions` (`data-model.md` `ScopeGrant.permissions`: non-empty set, each id from `ServiceAccountPermissions`). Use a `@DataBoundConstructor`, getters, and `equals`/`hashCode`
- [X] T008 [P] Create `SA/TrustRule.java` fields only, with no matching logic yet. Fields: `id` (`data-model.md` `TrustRule.id`, UUID, stable across reorder and rename), `name` (`data-model.md` `TrustRule.name`, required, unique within the account), `repository` (`data-model.md` `TrustRule.repository`, required), `branch`, `environment`, `event`, `workflow` (`data-model.md` `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, all optional), `limitTo` (`data-model.md` `TrustRule.limitTo`, list of `ScopeGrant`), `lifetimeSeconds` (`data-model.md` `TrustRule.lifetimeSeconds`, default 3600, floor 900; the ceiling is applied in T078)
- [X] T009 [P] Create `SA/StaticToken.java` with `name` (`data-model.md` `StaticToken.name`, unique within the account), `hash` (`data-model.md` `StaticToken.hash`, SHA-256 hex; the raw value is never a field), `expiresAt` (`data-model.md` `StaticToken.expiresAt`, 1 to 90 days from creation, default 30 days per A12), `createdAt` and `createdBy`, and `lastUsedAt` (`data-model.md` `StaticToken.lastUsedAt`, nullable). Add a factory that rejects an expiry outside 1 to 90 days
- [X] T010 [P] Create `SA/ServiceAccount.java` with `name` (`data-model.md` `ServiceAccount.name`: 1 to 50 characters, `[A-Za-z0-9._-]`, not `.` or `..`), `folder` (`data-model.md` `ServiceAccount.folder`), `disabled` (`data-model.md` `ServiceAccount.disabled`, default false), `scope` (`data-model.md` `ServiceAccount.scope`: ordered, first grant is always the owning folder, each folder at most once, non-empty), `rules` (`data-model.md` `ServiceAccount.rules`, ordered), `staticTokens` (`data-model.md` `ServiceAccount.staticTokens`), `createdBy` and `createdAt`. The derived `id` (`data-model.md` `ServiceAccount.id`) is `<folder>/<name>`. Enforce the invariant `scope[0].folder == folder`
- [X] T011 Create `SA/ServiceAccountStore.java` as the `Saveable` root object. It loads and saves `$JENKINS_HOME/service-accounts.xml` through `XmlFile`, keeps an in-memory index by account id, and provides add and remove operations. It saves on configuration changes and mint events only, never on reads or failures (research.md R-10). Depends on T007 to T010
- [ ] T012 Edit `core/src/main/java/jenkins/security/ClassFilterImpl.java` to allow the new XStream types used by the store, as required by R-10. Depends on T011
- [X] T013 Create `SA/ServiceAccountStoreTokens.java` with SHA-256 hashing of token values (`data-model.md` `StaticToken.hash`), 32-byte `SecureRandom` opaque token generation, an in-memory lookup by hash, and pruning of expired records. Depends on T011
- [X] T014 Create `SA/ServiceAccountAuthentication.java` extending `Authentication`. The principal is the account id. Authorities are `ROLE_SERVICE_ACCOUNT` only, never `authenticated` (research.md R-2). It holds the token kind (static or exchanged), the rule id (exchanged only), and an effective scope computed per request (contracts/token-auth.md, "Scope evaluation"). Depends on T010
- [X] T015 Create `SA/ServiceAccountAuthorizationDecorator.java` (research.md R-1 and R-2). For a `ServiceAccountAuthentication`, answer `hasPermission2` from the effective scope only: a grant matches when the item's full name equals the grant folder or starts with `folder + "/"`, and Overall/Read on the root is granted per A13. For any other `Authentication`, delegate unchanged (A17). Depends on T004, T014
- [X] T016 Register `ServiceAccountAuthorizationDecorator` at the hook point confirmed by T004, so it wraps the controller's configured authorization strategy (research.md R-1). Depends on T015
- [X] T017 Create `SA/ServiceAccountTokenAuthenticator.java` as a `BasicHeaderAuthenticator` that handles HTTP Basic and Bearer (contracts/token-auth.md). A user name containing `/` that matches an account is authenticated against that account's static tokens. Unknown, expired, or wrong tokens return 401. A user name with no `/`, or one matching no account, falls through to the human API-token path unchanged (A17). Depends on T013, T014
- [X] T018 [P] Edit `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` to accept the `Bearer` scheme alongside `Basic` (FR-011, research.md R-12 "Bearer support")
- [ ] T019 Create `SA/ServiceAccountTokenFilter.java` and register it ahead of `ApiTokenFilter`. Edit `core/src/main/java/jenkins/security/ApiTokenFilter.java` for ordering only (plan.md Structure Decision). Depends on T017, T018
- [X] T020 [P] Create `SA/ServiceAccountMetrics.java` with `LongAdder` counters for exchanges by provider and result, an active-accounts gauge, and token authentications by kind, static or exchanged (FR-045, research.md R-12)
- [X] T021 Create `SA-test/ServiceAccountStoreTest.java` with a round-trip test: accounts, scope grants, rules, and static-token hashes save to and load from `service-accounts.xml` with no field loss. Depends on T011, T013

**Checkpoint**: The model, store, token framework, and scope decorator are in place. User stories can start.

---

## Phase 3: User Story 1 - Folder owner creates a scoped bot account (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates `<folder>/<name>` with a scope of item permissions in their own folder, creates a static token, and the token can start builds in that folder only.

**Independent Test**: As a folder owner with no administrator rights, create an account with Item/Read, Item/Build, and Item/Cancel in a folder. Create a static token. Confirm the token can start a build in that folder, but cannot configure a job, create a job, or see any other folder.

### Tests for User Story 1

- [ ] T022 [P] [US1] Create `SA-test/ScopeEnforcementTest.java` with cases for: a save fails and lists every permission the saver lacks (US1-5, FR-006); a user with only Item/Read cannot create or edit an account (US1-4, FR-040); a static token is refused for Item/Configure and for any job outside scope (US1-3, SC-002)
- [X] T023 [P] [US1] Create `SA-test/ServiceAccountTokenAuthenticatorTest.java` with cases for: Basic with account id and static token authenticates; Bearer with the same token authenticates; a Basic user name with no `/` falls through to the human path; an expired static token returns 401

### Implementation for User Story 1

- [X] T024 [US1] Create `SA/ServiceAccountsFolderAction.java` as a `TransientActionFactory<ItemGroup>` that adds the "Service accounts" tab to every item group. The tab is visible to Item/Read (FR-040, FR-041)
- [ ] T025 [US1] Create `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountsFolderAction/index.jelly`. It lists the folder's accounts with scope summary, rule count, and last-used time (FR-041). Depends on T024
- [X] T026 [US1] Add `doCreate` to `SA/ServiceAccountsFolderAction.java`. It requires Item/Configure on the folder (FR-001, FR-040). It validates the name per `data-model.md` `ServiceAccount.name`, records `data-model.md` `ServiceAccount.createdBy`, and sets the first grant to the owning folder with the chosen permissions from `ServiceAccountPermissions` (FR-003, FR-005). Depends on T024, T011
- [X] T027 [US1] Add the save-time permission check to `SA/ServiceAccountStore.java`. The saver must hold each permission in every folder named in the scope (FR-006, A8). It returns the list of (folder, permission) pairs the saver lacks, which the save path shows as the refusal message. Depends on T011
- [X] T028 [US1] Create `SA/ServiceAccountPageAction.java` as the per-account page, with a scope editor limited to the owning folder for now (`data-model.md` `ServiceAccount.scope`, FR-005). It uses the check from T027 on save. Depends on T026, T027
- [X] T029 [US1] Create `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPageAction/index.jelly` with the account summary (id, creator, created) and the owning-folder scope editor. Depends on T028
- [X] T030 [US1] Add `doCreateToken` to `SA/ServiceAccountPageAction.java`. Owners only. The token name must be unique within the account (`data-model.md` `StaticToken.name`). The expiry is 1 to 90 days, default 30 (`data-model.md` `StaticToken.expiresAt`). Generate the value through `ServiceAccountStoreTokens`, store only `data-model.md` `StaticToken.hash`, and display the raw value once (FR-009). Depends on T013, T028
- [X] T031 [US1] Add static-token list and revoke to `SA/ServiceAccountPageAction.java` and its view. The list shows name, created, expires, and last used. Revoke removes the token immediately (FR-010). Depends on T030
- [X] T032 [US1] Update `data-model.md` `StaticToken.lastUsedAt` in `SA/ServiceAccountTokenAuthenticator.java` on successful authentication, written at most once per minute (FR-010). Depends on T017
- [X] T033 [US1] Add audit entries to `SA/ServiceAccountStore.java`. Record time, who, action, target, and detail for account create, scope change, token create, and token revoke, as `data-model.md` `AuditEntry` describes. Cap at 500 entries per account and persist them (research.md R-11). Log each entry at INFO through `java.util.logging` (FR-042). Depends on T011
- [X] T034 [US1] Create `SA/ServiceAccountCause.java` extending `hudson.model.Cause`, recording the account id (FR-035, SC-009). Attach it at the build-scheduling point confirmed by T004, for any request authenticated by `ServiceAccountAuthentication`. Depends on T004, T014

**Checkpoint**: User Story 1 is complete. A folder owner can create a scoped account and a static token, and the token works within scope only.

---

## Phase 4: User Story 2 - Pipeline obtains a short-lived token with its own identity (Priority: P1)

**Goal**: A GitHub Actions or GitLab CI pipeline exchanges its platform ID token at the unauthenticated exchange endpoint, matches the account's first matching rule, and receives a short-lived opaque token.

**Independent Test**: Register a GitHub Actions provider and add a rule for `brightline/payments-api` on `main`. Exchange an ID token from a `main` run and receive a token with the account id and rule name. Exchange an ID token from `feature/x` and receive `NO_MATCHING_RULE`.

### Tests for User Story 2

- [X] T035 [P] [US2] Create `SA-test/IdTokenVerifierTest.java` with RS256 test vectors: valid token; bad signature; `alg=none`; `alg` changed to another RSA algorithm; expired; `nbf` in the future; wrong audience; unknown `kid`; a token signed by a key published under a different `kid` (research.md R-4)
- [X] T036 [P] [US2] Create `SA-test/IdentityProviderKeysTest.java` with cases for: discovery reads `jwks_uri`; a `jwks_uri` whose host differs from the issuer host is refused; a failed refresh keeps the last good keys; a never-fetched provider returns `KEYS_UNAVAILABLE`; an unknown `kid` triggers one refresh, at most once per provider per 5 minutes (research.md R-5)
- [X] T037 [P] [US2] Create `SA-test/TokenExchangeServiceTest.java` with rule-matching cases: first matching rule wins (FR-025); `release/*` matches `release/1.2` and not `main`; repository matches case-insensitively and branch case-sensitively (A10); a `merge_request_event` is matched only by `pull_request` rules or rules with no event (A9, FR-018); a missing claim does not match; the same valid ID token can be exchanged again (FR-027)
- [X] T038 [P] [US2] Create `SA-test/ServiceAccountsRootActionTest.java` with exchange HTTP cases from `contracts/exchange-http.md`: GET returns 405; non-JSON or missing fields return 400 `MALFORMED`; an unknown account returns 404 and is not recorded; a disabled account returns 403; a body over 16 KiB is rejected; the endpoint needs no session and no crumb

### Implementation for User Story 2

- [X] T039 [P] [US2] Create `SA/IdentityProvider.java` as a `Descriptor`-based provider with `id` (`data-model.md` `WorkloadIdentityProvider.id`, UUID), `displayName` (`data-model.md` `WorkloadIdentityProvider.displayName`, required), `issuer` (`data-model.md` `WorkloadIdentityProvider.issuer`, https, required, must match the discovery document's `issuer`), and `type` (`data-model.md` `WorkloadIdentityProvider.type`, `GITHUB_ACTIONS` or `GITLAB_CI`). Add the two presets from FR-013: `https://token.actions.githubusercontent.com` and `https://gitlab.com`
- [X] T040 [P] [US2] Create `SA/IdTokenClaims.java` for the normalized claims in `data-model.md` "IdTokenClaims": repository, branch, environment, event, workflow, runId, subject, issuer, audience, iat, exp, nbf. Map GitHub and GitLab sources exactly as FR-026 and the table in `data-model.md` specify, including `merge_request_event` to `pull_request`, and `base_ref` for GitHub branch on pull requests
- [X] T041 [US2] Create `SA/IdentityProviderKeys.java`. Fetch `<issuer>/.well-known/openid-configuration` and read `jwks_uri`, requiring its host to equal the issuer host (research.md R-5). Use `ProxyConfiguration.open` with 5 s connect and 10 s read timeouts. Fetch asynchronously on provider save (FR-014) and hourly through `AsyncPeriodicWork`. Keep the last good keys on failure (A15). Keys live in memory only (`data-model.md` `WorkloadIdentityProvider.keys`). Depends on T039
- [X] T042 [US2] Create `SA/IdTokenVerifier.java`. Parse the compact JWS (three base64url parts). Require `alg` = `RS256` and reject everything else. Find the JWK by `kid`, build the RSA key with `KeyFactory`, and verify with `SHA256withRSA`. Check that `iss` matches a registered provider, `exp` and `nbf` are valid with 60 s leeway, and `aud` equals the controller root URL (FR-024, research.md R-4). Return `IdTokenClaims` or a failure reason. Depends on T040, T041
- [X] T043 [P] [US2] Create `SA/ExchangeRequest.java` and `SA/ExchangeResult.java`. The result has a stable reason enum with exactly the FR-030 values (`UNKNOWN_ISSUER`, `BAD_SIGNATURE`, `EXPIRED`, `NOT_YET_VALID`, `WRONG_AUDIENCE`, `DISABLED_ACCOUNT`, `UNKNOWN_ACCOUNT`, `NO_MATCHING_RULE`, `KEYS_UNAVAILABLE`, `MALFORMED`) and the HTTP status mapping in `contracts/exchange-http.md`
- [X] T044 [US2] Add rule matching to `SA/TrustRule.java`. All non-empty conditions must match (AND). A condition on a claim the token lacks does not match. An empty condition is ignored. Globs support only `*` (FR-017). Repository is case-insensitive; branch and workflow are case-sensitive (`data-model.md` `TrustRule.repository`, `TrustRule.branch`, `TrustRule.workflow`). A pull-request event matches only a rule whose `data-model.md` `TrustRule.event` is `pull_request` or empty (A9, FR-018). Matching returns the first condition that failed, for use in US4. Depends on T008, T040
- [X] T045 [US2] Create `SA/ExchangeHistory.java` as a bounded, synchronized, in-memory list of 200 entries per account (FR-036, research.md R-7). Each entry holds the fields of `data-model.md` `ExchangeHistoryEntry`: time, provider id and type (nullable), result, reason (`data-model.md` `ExchangeHistoryEntry.reason`), matched rule, per-rule failures, normalized claims, and raw ID token. It is never written to disk
- [X] T046 [US2] Create `SA/ServiceAccountsRootAction.java` as a `RootAction` for provider administration, guarded by `Jenkins.ADMINISTER` (FR-012, contracts/admin-config.md). Add, edit, and remove providers with the GitHub Actions and GitLab.com presets (FR-013). Saving a provider triggers an async key fetch and never waits on the network (FR-014). Depends on T039, T041
- [X] T047 [US2] Create `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountsRootAction/index.jelly` with the provider list, the add and edit forms, the fetch result, and `lastError`. Warn that removing a provider invalidates its tokens (A14). Depends on T046
- [X] T048 [P] [US2] Create `SA/ServiceAccountExchangeCrumbExclusion.java`, modeled on `jenkins/security/ApiCrumbExclusion`, exempting exactly the path `/service-accounts/exchange` from the crumb check (research.md R-3)
- [X] T049 [US2] Create `SA/TokenExchangeService.java`. Look up the account: unknown returns `UNKNOWN_ACCOUNT` with no history entry (contracts/exchange-http.md). Disabled returns `DISABLED_ACCOUNT`. Verify the token with `IdTokenVerifier`, then take the first matching rule (FR-025). Mint an opaque token through `ServiceAccountStoreTokens`. Its expiry is the earlier of now plus the rule lifetime clamped to the controller maximum (A11), and the ID token `exp` (`data-model.md` `ExchangedToken.expiresAt`). Persist the record with `data-model.md` `ExchangedToken.hash`, `ExchangedToken.ruleId`, and `ExchangedToken.providerId`. Write no record on failure (research.md R-7). Record every attempt for a known account in `ExchangeHistory` (FR-029). Depends on T042, T044, T045, T013
- [X] T050 [US2] Add `@RequirePOST doExchange` to `SA/ServiceAccountsRootAction.java`. It reads the JSON body `account` and `id_token`, rejects bodies over 16 KiB (R-9), never reads `Authorization`, and returns the success shape or the failure shape in `contracts/exchange-http.md`. Responses never echo the token or the claims (FR-023). Depends on T043, T048, T049
- [X] T051 [US2] Add rule CRUD to `SA/ServiceAccountPageAction.java`: add, edit, reorder, and delete rules, owners only (FR-016, FR-040). `data-model.md` `TrustRule.name` must be unique within the account. Set `data-model.md` `TrustRule.lifetimeSeconds` with a default of 3600 and a floor of 900 (FR-021). Show the repository form for each registered provider beside the field (FR-019). Depends on T044, T028
- [X] T052 [US2] Create the rule editor views in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPageAction/`, including the per-provider repository help text (FR-019). Depends on T051
- [X] T053 [US2] Edit `SA/ServiceAccountTokenAuthenticator.java` and `ServiceAccountAuthentication` so an exchanged Bearer token is accepted only when its `data-model.md` `ExchangedToken.ruleId` still exists, its `data-model.md` `ExchangedToken.providerId` is still registered, and the account is enabled (FR-034). Effective scope is still the account scope; intersection with *Limit to* comes in US3. Depends on T017, T049
- [X] T054 [US2] Extend `SA/ServiceAccountCause.java` to record provider, repository, branch, workflow, and run id for exchanged tokens (FR-035, SC-009). Depends on T034, T053
- [X] T055 [US2] Increment exchange counters by provider and result in `SA/TokenExchangeService.java` through `ServiceAccountMetrics` (FR-045). Depends on T020, T049

**Checkpoint**: User Story 2 is complete. A pipeline with a matching rule receives a token, and a non-matching pipeline is refused with a reason. US1 and US2 together form the MVP.

---

## Phase 5: User Story 3 - Narrow rule for pull requests and shared-folder access (Priority: P2)

**Goal**: An account can hold grants on a second folder. A rule's *Limit to* narrows the tokens it issues, and each request is checked against the intersection of the rule's *Limit to* and the account's current scope.

**Independent Test**: Give an account Item/Read and Item/Build on its own folder and on a second folder. Create a `main` rule and a `pull_request` rule whose *Limit to* covers one folder. Exchange a PR ID token and confirm it can start jobs only in the limited folder and expires in 30 minutes. Exchange a `main` ID token and confirm it has full scope.

### Tests for User Story 3

- [ ] T056 [P] [US3] Add cases to `SA-test/ScopeEnforcementTest.java`: a PR token with *Limit to* `team-payments/pr-checks` cannot act on any other folder, even though the account can (US3-2); the intersection is evaluated per request (FR-033)
- [X] T057 [P] [US3] Add cases to `SA-test/TokenExchangeServiceTest.java`: a PR exchange made within 10 minutes of a `main` exchange returns the narrow token and not the `main` token (US3-3, SC-008)

### Implementation for User Story 3

- [ ] T058 [US3] Add multi-folder grants to `SA/ServiceAccountPageAction.java`. Owners add grants for folders they can see through a folder picker (FR-004) and choose permissions from `ServiceAccountPermissions` (FR-005). A folder may appear only once in `data-model.md` `ServiceAccount.scope`. The save check from T027 covers every granted folder (A8). Depends on T028, T027
- [ ] T059 [US3] Add *Limit to* to the rule editor in `SA/ServiceAccountPageAction.java` (`data-model.md` `TrustRule.limitTo`). It must be a subset of the account scope, by folder and permission, and is refused on save if it includes a permission the account lacks (FR-020, US3-4) or the saver lacks (FR-006). Depends on T051, T027
- [X] T060 [US3] Compute the effective scope in `SA/ServiceAccountAuthentication.java` on each request: the account's current scope intersected with the rule's current *Limit to*, or the full account scope when there is no *Limit to* (`data-model.md` "Authorization state per request", FR-033, A6). Depends on T053, T059
- [X] T061 [US3] Make `SA/ServiceAccountAuthorizationDecorator.java` decide from the effective scope from T060 (research.md R-1, `contracts/token-auth.md` "Scope evaluation" step 4). Depends on T015, T060

**Checkpoint**: User Story 3 is complete. Shared-folder grants and narrow PR rules both behave as specified.

---

## Phase 6: User Story 4 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: Folder members see the exchange history of an account, with the failure reason for each rule and the normalized claims. Owners also see the raw ID token. The rule tester reports the match for any member without issuing a token.

**Independent Test**: Make an exchange fail with a rule mismatch. As a member, confirm the history shows the failure and each rule's reason. As an owner, paste the raw ID token into the rule tester, change the rule, and confirm the tester reports the new match.

### Tests for User Story 4

- [ ] T062 [P] [US4] Add cases to `SA-test/ServiceAccountsRootActionTest.java`: a member sees claims and per-rule reasons but not the raw ID token (FR-037, A7); an owner sees the raw token (FR-038); the rule tester returns the match or per-rule reasons and changes no history entry and issues no token (FR-039)

### Implementation for User Story 4

- [X] T063 [US4] Record the per-rule first failing condition in `SA/TokenExchangeService.java` and `SA/ExchangeHistory.java` for `NO_MATCHING_RULE` (FR-036, `data-model.md` `ExchangeHistoryEntry` ruleFailures). Depends on T044, T049
- [X] T064 [US4] Add the exchange-history section to `SA/ServiceAccountPageAction.java` and its view, visible to anyone with Item/Read. It shows time, provider, result, normalized claims, and the reason for each failure. The raw token field is left out of the member view entirely (FR-037, A7). Depends on T063
- [X] T065 [US4] Add the owner-only raw ID token view and copy control on each history entry in `SA/ServiceAccountPageAction.java` (FR-038, A7). The server returns the raw value only to owners. Depends on T064
- [X] T066 [US4] Create `SA/RuleTester.java`. Verify the token as FR-024 requires, reusing `IdTokenVerifier`. Report the matching rule or the per-rule reasons, using the matcher from T044. It must not mint a token, and must not change any history entry (FR-039). Depends on T042, T044
- [X] T067 [US4] Add the rule tester to the account page in `SA/ServiceAccountPageAction.java`, available to members and owners (FR-039, US4-5). Depends on T066, T064

**Checkpoint**: User Story 4 is complete. Members can debug failing exchanges without an administrator.

---

## Phase 7: User Story 5 - Turn a bot off immediately (Priority: P2)

**Goal**: Disabling an account, deleting it, deleting a rule, removing a provider, or removing a permission from scope takes effect on the next use, with no caching.

**Independent Test**: With a live static token and a live exchanged token, disable the account and confirm both are refused within seconds. Re-enable it and confirm both are accepted again if still valid.

### Tests for User Story 5

- [X] T068 [P] [US5] Add cases to `SA-test/ServiceAccountTokenAuthenticatorTest.java`: a disabled account refuses static and exchanged tokens; re-enabling accepts them again if not expired (US5-5); a deleted account refuses its tokens; a deleted rule refuses its exchanged tokens (US5-3); a removed provider refuses tokens issued through it (A14)
- [ ] T069 [P] [US5] Add cases to `SA-test/ScopeEnforcementTest.java`: a permission removed from scope makes an earlier token receive 403 for that permission on its next use (US5-4), with no cache across requests (SC-005)

### Implementation for User Story 5

- [X] T070 [US5] Add the disable and enable toggle to `SA/ServiceAccountPageAction.java`, owners only, writing an audit entry (FR-007, FR-042). It sets `data-model.md` `ServiceAccount.disabled`. Depends on T028, T033
- [X] T071 [US5] Add account delete to `SA/ServiceAccountPageAction.java`. It removes the account from `SA/ServiceAccountStore.java` and cascades to every static token and exchanged-token record (FR-008). It writes an audit entry. Depends on T011, T033
- [X] T072 [US5] Refuse exchanges for a disabled account with `DISABLED_ACCOUNT` in `SA/TokenExchangeService.java` (FR-007, `contracts/exchange-http.md`). Depends on T049
- [X] T073 [US5] Check on each use in `SA/ServiceAccountTokenAuthenticator.java` that the account exists and is enabled, that the rule still exists, and that the provider is still registered (FR-034, A14). Refuse with 401 otherwise. No result is cached across requests (SC-005). Depends on T053

**Checkpoint**: User Story 5 is complete. Disable, delete, and scope changes take effect on the next request.

---

## Phase 8: User Story 6 - Long-running and high-fan-out pipelines (Priority: P3)

**Goal**: A 12-hour token survives a controller restart. 256 concurrent exchanges for one account and rule all succeed and reuse one live token. A token that is close to expiry is replaced.

**Independent Test**: Exchange once, restart the controller, and keep using the token. Separately, run 256 concurrent exchanges for one account and rule within one minute, and confirm they all succeed with at most one live token for that key.

### Tests for User Story 6

- [X] T074 [P] [US6] Add `survivesReload` to `SA-test/ServiceAccountStoreTest.java`: an exchanged-token record persists and is still accepted after the store reloads (SC-006, `data-model.md` `ExchangedToken`)
- [X] T075 [P] [US6] Add `burstReuse` to `SA-test/TokenExchangeServiceTest.java`: 256 concurrent exchanges for one account and rule all succeed and return one token (SC-004, FR-028)

### Implementation for User Story 6

- [X] T076 [US6] Add the reuse index to `SA/TokenExchangeService.java`: a `ConcurrentHashMap` keyed by `data-model.md` `ExchangedToken.reuseKey`, built from account, rule, provider, lowercased repository, branch, environment, event, workflow, and run id (research.md R-8, A5). Use `compute` for minting. Return a live token with at least 10 minutes left (FR-028). Replace a token with less than 10 minutes left, and make the new one the reuse target (US6-3). Depends on T049
- [X] T077 [US6] Persist `data-model.md` `ExchangedToken` records on mint in `SA/ServiceAccountStore.java`. Prune expired records on load and on each mint. Rebuild the reuse index from records on load (research.md R-10). Depends on T076, T011
- [X] T078 [US6] Add the controller-wide maximum lifetime to `SA/ServiceAccountStore.java` and the administration page: 15 minutes to 24 hours, default 12 hours (FR-022, `contracts/admin-config.md`). Clamp issued lifetimes to it (A11). Refuse on next use any token whose expiry exceeds a lowered maximum (edge case). Add the ceiling to `data-model.md` `TrustRule.lifetimeSeconds` validation (900 to the maximum). Depends on T046, T076
- [X] T079 [US6] Extend the account delete in `SA/ServiceAccountPageAction.java` and `SA/ServiceAccountStore.java` to remove the account's reuse-index entries and `data-model.md` `ExchangedToken` records (FR-008). Depends on T071, T076

**Checkpoint**: User Story 6 is complete. Long-lived tokens survive restarts, and high-fan-out exchanges mint at most one token per key.

---

## Phase 9: User Story 7 - Import an existing bot user (Priority: P3)

**Goal**: A folder owner imports an existing bot user into a folder. The proposed scope equals that user's permissions in the folder. The user is left unchanged.

**Independent Test**: Import a user that holds Item/Read and Item/Build in a folder. Confirm the proposed scope matches those permissions, the account is created, and the original user is unchanged and still works.

### Tests for User Story 7

- [X] T080 [P] [US7] Create `SA-test/ServiceAccountImportTest.java` with cases for: the proposed scope equals the user's permissions in the target folder (US7-1, FR-044); after save the source user's permissions, token, and password are unchanged (US7-2, A4)

### Implementation for User Story 7

- [X] T081 [US7] Create `SA/ServiceAccountImport.java`. It computes the proposed scope from the user's permissions in the chosen folder, and never modifies or disables the user (FR-044, A4). Depends on T007
- [X] T082 [US7] Add "Import from user" to the folder tab in `SA/ServiceAccountsFolderAction.java` and its view. It takes a target folder, shows the proposed scope for review, and saves through the create path from T026 (FR-044). Depends on T081, T025, T026

**Checkpoint**: User Story 7 is complete. Existing bot users can be migrated without changing them.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Administrator views, edge cases, JCasC readiness, documentation, and verification

- [X] T083 [P] Add the all-accounts admin list to `SA/ServiceAccountsRootAction.java` and its view. It lists every account in every folder with folder, scope summary, rule count, disabled state, and last-used time, guarded by `Jenkins.ADMINISTER` (FR-043)
- [X] T084 [P] Show the metrics from `SA/ServiceAccountMetrics.java` on the admin page and in the root action's JSON: exchanges by provider and result, active accounts, token authentications by kind (FR-045). Depends on T083
- [X] T085 [P] Show a warning on the account page when a scope grant points at a folder that does not exist, and make that grant match nothing (edge case, `data-model.md` `ScopeGrant.folder`). Edit `SA/ServiceAccountPageAction.java` and its view. Depends on T028
- [X] T086 [P] Refuse creating a human user whose id equals an existing service account id (spec edge case). Make the smallest guard possible in the user creation path, identified by T004. Do not change any other human-user behavior (A17). If the path cannot be guarded minimally, record that as a follow-up in `research.md`. Depends on T011
- [X] T087 [P] Add `@DataBoundConstructor` and `@Symbol` to `SA/IdentityProvider.java` and add setters for the controller maximum lifetime, so the stable configuration shape in `contracts/admin-config.md` can be bound by a JCasC plugin (FR-046). The JCasC mapping itself is outside this repository. Depends on T039, T078
- [ ] T088 [P] Add Javadoc to every public type and method in `core/src/main/java/jenkins/security/serviceaccount/` (CONTRIBUTING.md, `needs-docs` for user-facing changes)
- [ ] T089 [P] Create the end-to-end UI and functional test in `test/src/test/java/jenkins/security/serviceaccount/` covering the folder tab, account page, and exchange endpoint with a real folder and CI-like JWTs, if the Jenkins test harness supports it (plan.md Testing). Depends on T050, T082
- [X] T090 Run `mvn spotless:apply` and `mvn -pl core spotbugs:check` over `core/src/main/java/jenkins/security/serviceaccount/` (commands from `specs/001-service-accounts-keyless/quickstart.md` Setup), and fix every reported issue. Depends on all implementation tasks
- [X] T091 Run `mvn -pl core -Dtest='jenkins.security.serviceaccount.*Test' -Dsurefire.failIfNoSpecifiedTests=false test` over the tests in `core/src/test/java/jenkins/security/serviceaccount/` and make every test pass. Depends on T090
- [ ] T092 Run scenarios 1 to 7 of `specs/001-service-accounts-keyless/quickstart.md` against a local controller built with `mvn -pl war -am -DskipTests package` (`war/target/jenkins.war`), and record each outcome. Depends on T091

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. T004 (spike T0) blocks T015, T016, T034, and T054.
- **User Stories (Phase 3+)**: All depend on Foundational. US1 and US2 are both P1 and form the MVP.
- **Final Polish**: Depends on the stories it touches.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after Foundational. Uses the account and rule model from US1 (T028, T051), so US1's account page must exist first.
- **US3 (P2)**: Depends on US1 (scope editor) and US2 (rules and exchanged tokens).
- **US4 (P2)**: Depends on US2 (exchange history and rule matching).
- **US5 (P2)**: Depends on US1 (account page) and US2 (exchanged tokens).
- **US6 (P3)**: Depends on US2 (exchange path).
- **US7 (P3)**: Depends on US1 (create path and folder tab).

### Within Each User Story

- Tests are written before the implementation they cover, and are expected to fail first.
- Models before services, services before endpoints, endpoints before views.

### Parallel Opportunities

- Setup: T002 and T003
- Foundational: T005, T006, T007, T008, T009, T010 (different files) and T018, T020
- US1: T022 and T023 together
- US2: T035 to T038 together; T039, T040, T043, T048 together
- US3, US4, US5, US6 test tasks marked [P] run together
- Polish: T083, T085, T086, T087, T088 run together
- Different user stories can run in parallel after Foundational if staffed, as long as the dependencies above are respected

---

## Parallel Example: User Story 2

```bash
# Launch the US2 test tasks together:
Task: "IdTokenVerifierTest with RS256 vectors in core/src/test/java/jenkins/security/serviceaccount/IdTokenVerifierTest.java"
Task: "IdentityProviderKeysTest in core/src/test/java/jenkins/security/serviceaccount/IdentityProviderKeysTest.java"
Task: "TokenExchangeServiceTest rule-matching cases in core/src/test/java/jenkins/security/serviceaccount/TokenExchangeServiceTest.java"
Task: "ServiceAccountsRootActionTest exchange cases in core/src/test/java/jenkins/security/serviceaccount/ServiceAccountsRootActionTest.java"

# Launch the US2 independent models together:
Task: "IdentityProvider in core/src/main/java/jenkins/security/serviceaccount/IdentityProvider.java"
Task: "IdTokenClaims in core/src/main/java/jenkins/security/serviceaccount/IdTokenClaims.java"
Task: "ExchangeRequest and ExchangeResult in core/src/main/java/jenkins/security/serviceaccount/"
Task: "ServiceAccountExchangeCrumbExclusion in core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeCrumbExclusion.java"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; includes spike T0)
3. Complete Phase 3: User Story 1 (folder owner creates a scoped account and static token)
4. Complete Phase 4: User Story 2 (keyless exchange for GitHub Actions and GitLab CI)
5. **STOP and VALIDATE**: Run quickstart.md Scenarios 1 and 2

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. Add US1 and US2 → test independently → MVP
3. Add US3 and US4 → test independently (narrow PR rules, debugging)
4. Add US5 → test independently (immediate disable and revoke)
5. Add US6 → test independently (restart survival, burst reuse)
6. Add US7 → test independently (import)
7. Polish → full verification

### Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Each story phase ends at a checkpoint where that story can be validated on its own
- Stop at any checkpoint to validate the story independently
- Avoid tasks that edit the same file in parallel (for example `ServiceAccountPageAction.java` and `ServiceAccountsRootAction.java` are shared across stories, so their edits are sequenced)
- Security & Identity review of A6, A7, and the R-8 reuse-key deviation is outside these tasks and must happen before the plan is approved (spec Notes for Reviewers)

### Generation decisions

- **Tests included**: the spec does not explicitly request TDD, but plan.md names the test classes and quickstart.md defines the automated checks. Test tasks are therefore included in each phase.
- **MVP**: spec.md describes US2 as "the second half of the MVP alongside User Story 1", so the MVP is US1 plus US2, not US1 alone.
- **Extra file**: `SA/IdTokenClaims.java` is listed in `data-model.md` but not in plan.md's file list, so it is added as its own task (T040).
- **Admin list and metrics** (FR-043, FR-045) are not tied to one story, so they are placed in Polish (T083 and T084).
- **Human-user id conflict** (edge case) is a Polish task with a minimal-change rule, because A17 keeps the human path unchanged.

---

## Implementation Status

Checked: 79 of 91 tasks. The checked tasks have code in the tree and passing tests (48 core unit tests, 30 harness tests in `test/`, spotless, checkstyle and spotbugs clean on `core`).

Not checked, with the reason:

- T005: `Messages.properties` covers only the headings and a few notices. Most UI text is still hard-coded English.
- T012: the XStream allow-list uses a `CustomClassFilter` extension (`ServiceAccountClassFilter`) instead of editing `ClassFilterImpl.java`.
- T019: `ServiceAccountTokenFilter` exists but is not registered. Bearer and Basic are handled by `ServiceAccountTokenAuthenticator` through `BasicHeaderProcessor`, and `ApiTokenFilter` is untouched.
- T025: the folder account list has scope and rule count but no last-used column.
- T022, T069: no tests for save-time refusal listing missing permissions, or for scope removal taking effect on the next request.
- T056, T058, T059: no multi-folder PR-scope test; grants are entered as text lines rather than a folder picker; *Limit to* subset validation is not verified.
- T062: no test that members do not see the raw ID token in the root-action JSON.
- T088: Javadoc coverage not audited.
- T089: no UI functional test for the folder tab or account page.
- T092: quickstart scenarios 1 to 7 not run against a running controller.

Test locations differ from the paths in this file: harness tests are in `test/src/test/java/jenkins/security/serviceaccount/` because core has no test harness dependency.

Deviations from the research decisions are recorded in `research.md` under "Spike T0 results".

