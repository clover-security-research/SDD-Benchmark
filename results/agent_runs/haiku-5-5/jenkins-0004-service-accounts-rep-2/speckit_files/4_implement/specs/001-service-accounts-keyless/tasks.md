# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md SC-003, SC-004, SC-005 and SC-011 are measured by test suites, and plan.md and quickstart.md name the test classes (JUnit 5 only). Test tasks sit in each story phase and are written before the implementation they check.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented, tested and delivered on its own.

**Code root**: All production code is in Jenkins core. Paths are repository-relative:
- Main: `core/src/main/java/jenkins/security/serviceaccount/` (package `jenkins.security.serviceaccount`, sub-packages `exchange/` and `ui/`)
- Views and messages: `core/src/main/resources/jenkins/security/serviceaccount/`
- Tests: `core/src/test/java/jenkins/security/serviceaccount/`

**Citations**: A task that implements a constrained field cites it as `data-model.md` `Entity.field`. Each constraint is stated once, in data-model.md. Tasks only add to or narrow it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1 to US9, from spec.md. Only user story phases carry a story label.
- Spike tasks (Phase 1) write to `research.md` and are not marked [P], because they share that file.

---

## Phase 1: Setup and Spikes

**Purpose**: Settle the facts that research.md leaves open. plan.md makes these spikes blocking: each one gates the tasks named in its row. A spike records its result in research.md under its decision, with a short note and the file and line it relies on. No production code is written in this phase.

- [X] T001 Spike S1: find the single hook for scope-based permission checks on the remote API, build trigger and CLI-over-HTTP paths. Check `core/src/main/java/hudson/security/ACL.java`, `core/src/main/java/hudson/security/AuthorizationStrategy.java` and `core/src/main/java/jenkins/model/Jenkins.java`. Record the result under D7 in `specs/001-service-accounts-keyless/research.md`. Gates T028 and T077.
- [X] T002 Spike S2: confirm whether `ApiTokenStore` generation and hash matching (`core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java`) can be called from a new owner class unchanged, or need a shared helper. Record under D3 in `specs/001-service-accounts-keyless/research.md`. Gates T030.
- [X] T003 Spike S3: find where core creates `UserIdCause` (`core/src/main/java/hudson/model/Cause.java` line 452) for API and remote builds, and confirm the authentication is available there. Record under D8 in `specs/001-service-accounts-keyless/research.md`. Gates T034.
- [X] T004 Spike S4: confirm the proxy-aware HTTP pattern (`core/src/main/java/hudson/ProxyConfiguration.java`) and the periodic-task mechanism core already uses for hourly refresh. Record under D10 in `specs/001-service-accounts-keyless/research.md`. Gates T054.
- [X] T005 Spike S5: verify the GitHub Actions and GitLab CI claim names (`repository`, `ref`, `base_ref`, `event_name`, `workflow`, `project_path`, `pipeline_source`, `job_name`, `environment`) against current provider documentation. Record in the Normalized claims section of `specs/001-service-accounts-keyless/contracts/token-exchange.md` and under D11 in `specs/001-service-accounts-keyless/research.md`. Gates T056.
- [X] T006 Spike S6: find a veto point for folder rename and move that can refuse before the change runs (research D16 names `ItemListener.onCheckDelete` and `onCheckCopy` as veto-capable, and rename and move as not veto-capable). Check the rename and move actions in `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/ItemGroup.java`. Record under D16 in `specs/001-service-accounts-keyless/research.md`. Gates T100.
- [X] T007 Spike S7: confirm the permission id for `Credentials/View` used by the Credentials plugin, and how to resolve it at runtime from `Permission.getAll()` when the plugin is absent. Record under D17 in `specs/001-service-accounts-keyless/research.md`. Gates T101.
- [X] T008 Spike S8: find every `User.get`, `User.current` and `UserIdMapper` call that a service-account request can reach (`core/src/main/java/hudson/model/User.java`, `core/src/main/java/hudson/model/UserIdMapper.java`, cause creation and queue item `getUser`). Record under D18 in `specs/001-service-accounts-keyless/research.md`. Gates T032.
- [X] T009 [P] Confirm the build and test command for this feature: read one neighbouring JUnit 5 test in `core/src/test/java/` and `core/src/test/java/hudson/model/StubJob.java` for the Jenkins harness style, then confirm the Maven flags in `specs/001-service-accounts-keyless/quickstart.md` Setup step 1. Update that step with the verified command. This task is independent of research.md.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The persisted model, the single store, the in-memory registry and the feature flag. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T001 to T008 must also be recorded first (see Dependencies).

- [X] T010 [P] Create the feature flag `ServiceAccountFeature` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFeature.java`: system property `jenkins.serviceAccounts.enabled`, read with `SystemProperties.getBoolean`, default `false`, marked `@Restricted(NoExternalUse.class)` (research D19).
- [X] T011 [P] Create `ScopePermission` enum in `core/src/main/java/jenkins/security/serviceaccount/ScopePermission.java` with exactly the FR-004 values (`ITEM_READ`, `ITEM_DISCOVER`, `ITEM_BUILD`, `ITEM_CANCEL`, `ITEM_WORKSPACE`, `ITEM_CONFIGURE`, `ITEM_CREATE`, `ITEM_DELETE`, `RUN_UPDATE`, `RUN_DELETE`, `RUN_REPLAY`, `RUN_ARTIFACTS`, `CREDENTIALS_VIEW`), each mapped to its Jenkins permission. Global permissions are not representable. Cite `data-model.md` `ScopePermission` (allowed values) and FR-004 in spec.md.
- [X] T012 [P] Create `ScopeGrant` in `core/src/main/java/jenkins/security/serviceaccount/ScopeGrant.java`: `folder` (full name of an existing `ItemGroup`) and `permissions` (`Set<ScopePermission>`, non-empty). Overall/Read is implicit and not stored. Use `@DataBoundConstructor`. Cite `data-model.md` `ScopeGrant.folder` and `ScopeGrant.permissions`.
- [X] T013 [P] Create `StaticToken` in `core/src/main/java/jenkins/security/serviceaccount/StaticToken.java`: `uuid`, `name`, `hashedValue`, `expiresAt` (LocalDate), `revoked`, `lastUsedAt` (nullable). The plain value is never a field. Cite `data-model.md` `StaticToken.name` (≤100 characters, unique in account), `StaticToken.hashedValue`, `StaticToken.expiresAt`, `StaticToken.revoked` and `StaticToken.lastUsedAt`.
- [X] T014 [P] Create `TrustRule` in `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java`: `id` (UUID, never reused), `name`, `repository`, `branch`, `environment`, `event`, `workflow`, `limitTo` (nullable list of `ScopeGrant`), `lifetime` (Duration). Use `@DataBoundConstructor` and `@DataBoundSetter`. Cite `data-model.md` `TrustRule.id`, `TrustRule.name`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.limitTo` and `TrustRule.lifetime`.
- [X] T015 [P] Create `AuditEntry` in `core/src/main/java/jenkins/security/serviceaccount/AuditEntry.java`: `time` (Instant), `editor` (user id or `anonymous`), `action` (enum: created, edited, disabled, enabled, deleted, token-created, token-revoked, rule-added, rule-edited, rule-deleted, rule-reordered, scope-changed), `summary`. The summary must never contain a token value. Cite `data-model.md` `AuditEntry` (fields and action list) and FR-038.
- [X] T016 Create `ServiceAccount` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`: `id`, `name`, `ownerGroup`, `enabled`, `disabledAt`, `grants`, `rules`, `staticTokens`, `history`, `createdBy`, `createdAt`. Validation: at least one grant; first grant's folder equals `ownerGroup`; no duplicate folder; id and name reject `/` and whitespace, length ≤100. Depends on T012 to T015. Cite `data-model.md` `ServiceAccount.id`, `ServiceAccount.name`, `ServiceAccount.grants`, `ServiceAccount.enabled` and `ServiceAccount.disabledAt`.
- [X] T017 Create `ServiceAccountStore` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java` as a `Saveable` persisting `$JENKINS_HOME/service-accounts.xml` through XStream. It holds the account list and the controller-level settings (`maxTokenLifetime`, identity providers). Writes happen only on administrative edits. Depends on T016. Cite `data-model.md` Controller-level settings (`maxTokenLifetime`, default 12 h, range 15 min to 24 h).
- [X] T018 Create `ServiceAccountRegistry` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountRegistry.java`: an immutable `AccountSnapshot` (enabled, `disabledAt`, grants map, rules map by id, static token hash index) rebuilt from the store at startup and replaced atomically on each admin edit. The request path reads only this snapshot and never writes (research D5, SC-011). Depends on T016 and T017. Cite `data-model.md` `AccountSnapshot`.
- [X] T019 [P] Create `ServiceAccountAuthentication` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java`: an `Authentication` that is never a `User`. Fields: account id, token kind (`STATIC` or `EXCHANGED`), token uuid or `jti`, effective scope, and provenance (`provider`, `repository`, `branch`, `workflow`, `run`, `event`) when exchanged. Cite `data-model.md` `ServiceAccountAuthentication`.
- [X] T020 [P] Write `ServiceAccountStoreTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountStoreTest.java` (JUnit 5): XML round trip keeps grants order, rule order, `disabledAt`, token hashes and `AuditEntry` values; no plain token value appears in the file.

**Checkpoint**: The model loads and saves, and the registry builds a snapshot. User story work can start.

---

## Phase 3: User Story 1 - Create a folder-owned bot with a narrow static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates an account in their folder, sets a narrow scope, and creates a static token. The token starts only the permitted builds, and it is refused for configuration changes.

**Independent Test**: As a user with Item/Configure on a test folder, create an account with Item/Read and Item/Build only, create a static token, and call a build trigger with it. The build starts. A configuration change and a job outside the folder are refused with the same token (spec.md US1).

### Tests for User Story 1

> **Write these tests first. Confirm they fail before the implementation tasks.**

- [X] T021 [P] [US1] Write `ServiceAccountAclTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountAclTest.java`: within-scope permissions granted, out-of-scope refused, Overall/Read always granted, global permissions denied, no matrix lookup for service accounts (SC-003, FR-004, FR-007, FR-029).
- [X] T022 [P] [US1] Write `ServiceAccountAuthenticatorTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuthenticatorTest.java`: Basic with a service-account id and a valid static token authenticates; a non-service-account user name falls through unchanged (FR-010, FR-027).
- [X] T023 [P] [US1] Write `ServiceAccountStaticTokenTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountStaticTokenTest.java`: the plain value is returned once, only the hash is stored, expiry is capped at 90 days, default expiry is 30 days, revoke takes effect at once (FR-009).
- [X] T024 [P] [US1] Write `ServiceAccountManagementPermissionTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountManagementPermissionTest.java`: a folder member (Item/Read) can view pages and gets 403 on every write; an Item/Configure holder can write; administrators can write in every folder (FR-035 to FR-037).

### Implementation for User Story 1

- [X] T025 [US1] Create `ServiceAccountScopeValidator` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountScopeValidator.java`: for every grant, check each requested permission with `item.hasPermission(p)` on that grant's own folder. Collect every missing (folder, permission) pair and fail the save listing all of them. Nothing is saved on failure (FR-005, research D17). Cite `data-model.md` `ScopeGrant.folder` (exists when saved).
- [X] T026 [US1] Add account create and update to `ServiceAccountStore` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java`: id is `<group full name>/<name>`, unique across the controller and immutable; name is unique within the group; first grant is the owner group; `createdBy` and `createdAt` are set once; write an `AuditEntry` with action `created` and log at INFO (FR-001, FR-038). Depends on T025. Cite `data-model.md` `ServiceAccount.id` and `ServiceAccount.name`.
- [X] T027 [US1] Create `ServiceAccountACL` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java`: answers permission checks from the token's effective scope. Overall/Read is always granted, other global permissions are denied, item permissions come from the grant on the item's folder. It delegates to the configured strategy for non-service-account requests. Depends on T019. Cite `data-model.md` Derived rules (effective scope).
- [X] T028 [US1] Hook `ServiceAccountACL` into the resolution point that S1 found (T001) in `core/src/main/java/hudson/security/ACL.java`, `core/src/main/java/hudson/security/AuthorizationStrategy.java` or `core/src/main/java/jenkins/model/Jenkins.java`, as recorded in research.md D7. The matrix itself is not changed. Depends on T001 and T027.
- [X] T029 [US1] Create `ServiceAccountBasicAuthenticator` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountBasicAuthenticator.java`, extending `BasicHeaderAuthenticator` (`core/src/main/java/jenkins/security/BasicHeaderAuthenticator.java`). It runs only when the Basic user name is a registered service-account id, checks the static token against the registry snapshot and returns a `ServiceAccountAuthentication`. Otherwise it returns null so the user path runs unchanged. Depends on T018, T019, T030. Cite `data-model.md` `StaticToken.hashedValue`, `StaticToken.expiresAt` and `StaticToken.revoked`.
- [X] T030 [US1] Add static token create to `ServiceAccountStore` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java`: generate the value and hash it with the scheme recorded in research D3 (spike T002). Store only the hash. `name` is unique in the account and at most 100 characters. `expiresAt` is today plus 1 to 90 days, default 30. Write an `AuditEntry` (`token-created`) with no value in the summary. Depends on T002, T013, T026. Cite `data-model.md` `StaticToken.name`, `StaticToken.hashedValue` and `StaticToken.expiresAt`.
- [X] T031 [US1] Track last use in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountRegistry.java`: on each successful static-token request, update `lastUsedAt` in the registry snapshot only. Flush to the store on a debounced schedule (every 5 minutes and at shutdown) using the mechanism from T004. No per-request store write (research D5). Depends on T004 and T018.
- [X] T032 [US1] Guard the `User` identity for service-account ids in `core/src/main/java/hudson/model/User.java` and `core/src/main/java/hudson/model/UserIdMapper.java`, at the call sites recorded in research D18 (spike T008). `User.get(id, create=true)` must not persist a record for a registered service-account id (FR-002). Depends on T008.
- [X] T033 [US1] Create `ServiceAccountCause` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java`, extending `hudson/model/Cause.java`, holding the account id. Build it from `ServiceAccountAuthentication`, not from a user record (research D8). Depends on T019.
- [X] T034 [US1] Add the branch for service-account authentication at the cause-creation caller of `core/src/main/java/hudson/model/Cause.java` named in research.md D8 (spike T003, under `core/src/main/java/`). It creates a `ServiceAccountCause` in place of `UserIdCause`, so `QueueItemAuthenticator` applies unchanged (FR-030, FR-031). Depends on T003 and T033.
- [X] T035 [US1] Create `ServiceAccountsTabAction` in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountsTabAction.java` as a `TransientActionFactory` for groups (research D1). Visible only when the flag is on and the user has Item/Read on the group. Add `core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountsTabAction/index.jelly` with the list and empty state (contracts/management-ui.md). Depends on T010.
- [X] T036 [US1] Create `ServiceAccountPage` in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` with the create-account form (name only; first grant fixed to the group) and the account page summary. Each write checks `Item.CONFIGURE` on the owning group, and each read page checks `Item.READ` (research D17). Depends on T026, T035, T039. Cite `data-model.md` `ServiceAccount.name`.
- [X] T037 [US1] Add the static token UI to `ServiceAccountPage` and its Jelly view in `core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountPage/index.jelly`: create form (name, expiry 1 to 90 days, default 30), show the plain value once with a copy control, list name, expiry, last-used time and state, and a revoke action. Depends on T030, T036. Cite `data-model.md` `StaticToken.name` and `StaticToken.expiresAt`.
- [X] T038 [US1] Add the scope editor for the owner grant to `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` and its view in `core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountPage/index.jelly`: rows of folder plus checkboxes limited to the FR-004 list. On save, call `ServiceAccountScopeValidator` and show missing (folder, permission) pairs as text. Depends on T025 and T036. Cite `data-model.md` `ScopeGrant.permissions` and `ScopeGrant.folder`.
- [X] T039 [US1] Add write checks in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` for every handler: `Item.CONFIGURE` on the owning group for writes, `Item.READ` for reads. Server-side checks are the control; hidden controls are not (research D17, FR-036, FR-037). Depends on T036.
- [X] T040 [P] [US1] Add `core/src/main/resources/jenkins/security/serviceaccount/Messages.properties` with all strings used by T035 to T038, following the existing core resource pattern (contracts/management-ui.md, Messages and accessibility).

**Checkpoint**: US1 works on its own. An owner can create an account, set a narrow scope, create a static token, and use it with Basic auth. The token is refused for out-of-scope actions.

---

## Phase 4: User Story 2 - Turn a bot off or cut its access in one step (Priority: P1)

**Goal**: Disabling an account, cutting a scope or deleting an account refuses its tokens on their next use, with no wait for expiry. Re-enabling does not revive earlier exchanged tokens.

**Independent Test**: Create an account with a static token. Disable it, and the token is refused on the next request. Re-enable it, and the token works again. Cut a permission from the scope, and the token loses that permission on its next use (spec.md US2).

### Tests for User Story 2

- [X] T041 [P] [US2] Write `ServiceAccountRevocationTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountRevocationTest.java`: disable refuses static tokens on the next use with reason "account disabled", re-enable restores them, expired and revoked static tokens are refused with "token expired" and "token revoked", the token rows are kept, and a scope cut applies on the next use (SC-004, FR-006, FR-007). Exchanged-token cases are added in T069.

### Implementation for User Story 2

- [X] T042 [US2] Add disable and enable to `ServiceAccountStore` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java`: disabling sets `disabledAt`, re-enabling keeps it so older exchanged tokens stay refused. Replace the registry snapshot atomically. Write `disabled` and `enabled` audit entries and log at INFO (FR-006, FR-038). Depends on T026. Cite `data-model.md` `ServiceAccount.enabled` and `ServiceAccount.disabledAt`.
- [X] T043 [US2] Add token refusal checks to `ServiceAccountRegistry` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountRegistry.java`: account enabled, static token not revoked, `now` not after `expiresAt`. Return the reasons from contracts/token-authentication.md and log each refusal at FINE. Expired tokens are kept, never deleted. Depends on T018. Cite `data-model.md` `StaticToken.expiresAt` and `StaticToken.revoked`.
- [X] T044 [US2] Compute the effective scope on each request in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountRegistry.java` (or `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java`): token grants ∩ current account grants, per folder, from the snapshot. A scope cut applies on the next use (FR-007). Depends on T018 and T019. Cite `data-model.md` `ScopeGrant.permissions`.
- [X] T045 [US2] Add account delete to `ServiceAccountStore` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java`: remove the account, which revokes all its tokens through the snapshot. Write a `deleted` audit entry and log at INFO (FR-006, FR-038). Depends on T026.
- [X] T046 [US2] Add disable, enable and delete pages to `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` with confirmation views in `core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountPage/`. The disable page states that all tokens stop at once; the delete page lists the number of static tokens and rules affected (contracts/management-ui.md). Item/Configure required. Depends on T042, T045 and T039.

**Checkpoint**: US1 and US2 work together. Disable, re-enable, scope cut and delete all take effect on the next request, and the snapshot is never read from the store.

---

## Phase 5: User Story 3 - Keyless deploys from GitHub Actions and GitLab CI (Priority: P1)

**Goal**: A GitHub Actions or GitLab CI job exchanges its platform identity token for a short-lived Jenkins token for one account, then uses it as a Bearer token.

**Independent Test**: Register the GitHub Actions provider, create an account with a rule for a test repository and branch, and run a real workflow from that repository on that branch. It receives a token and starts a job. A workflow from another repository is refused (spec.md US3).

### Tests for User Story 3

- [X] T047 [P] [US3] Write `JwtVerifierTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/JwtVerifierTest.java`: accepts a valid RS256 token with fixed test vectors; refuses `none`, HMAC, any non-RS256 `alg` before signature checks, bad signature, truncated token, oversize token, unknown `kid`, expiry and not-before beyond ±60 s, and an audience that is not exactly the root URL (FR-021, research D9).
- [X] T048 [P] [US3] Write `ClaimNormalizerTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/ClaimNormalizerTest.java`: GitHub and GitLab raw claims map to the five normalized values, with `refs/heads/` stripped and the base branch used for PRs (FR-015, research D11).
- [X] T049 [P] [US3] Write `TrustRuleEvaluatorTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/TrustRuleEvaluatorTest.java`: exact and glob matching (`*`, `?`, with `/` as an ordinary character), empty conditions ignored, Repository required, first match in list order wins, one reason per non-matching rule (FR-014, FR-019, research D12).
- [X] T050 [P] [US3] Write `ServiceAccountExchangeActionTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeActionTest.java`: every refusal code and HTTP status in contracts/token-exchange.md, the 16 KiB limit returning 413, 404 when the flag is off, and the success body with `token`, `expiresAt`, `account` and `rule` (FR-020 to FR-026).
- [X] T051 [P] [US3] Write `IdentityProviderValidationTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/IdentityProviderValidationTest.java`: a duplicate issuer is refused on save, `displayName` is required, `type` is one of the two enum values, and the lifetime range (15 minutes to 24 hours, default 12 hours) is enforced (FR-011, FR-013).

### Implementation for User Story 3

- [X] T052 [P] [US3] Create `IdentityProvider` in `core/src/main/java/jenkins/security/serviceaccount/exchange/IdentityProvider.java`: `displayName`, `type` (`GITHUB_ACTIONS` or `GITLAB_CI`), `issuer`, with presets for `https://token.actions.githubusercontent.com` and `https://gitlab.com`. Cite `data-model.md` `IdentityProvider.displayName`, `IdentityProvider.type` and `IdentityProvider.issuer`.
- [X] T053 [US3] Create `ServiceAccountConfiguration` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java` as a `GlobalConfiguration`: the provider list (duplicate issuer refused, keys fetched on save through T054), and `maxTokenLifetime` (default 12 h, range 15 min to 24 h). Administrator only. Add `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountConfiguration/config.jelly`. Depends on T052 and T054. Cite `data-model.md` `IdentityProvider.issuer` and Controller-level settings (`maxTokenLifetime`).
- [X] T054 [US3] Create `JwksCache` in `core/src/main/java/jenkins/security/serviceaccount/exchange/JwksCache.java`: per-provider `kid` to RSA public key, fetched on provider save, refreshed hourly with the mechanism from T004 through `Jenkins.getProxy()`, one refresh on unknown `kid`, last good keys kept on failure (WARNING log), and the `keys-unavailable` state when never fetched (FR-012, research D10). Depends on T004 and T052.
- [X] T055 [US3] Create `JwtVerifier` in `core/src/main/java/jenkins/security/serviceaccount/exchange/JwtVerifier.java`: parse with `net.sf.json`, reject any `alg` other than `RS256` before reading the signature, verify with `java.security.Signature` `SHA256withRSA` and keys from JWK `n` and `e`, check `exp` and `nbf` with 60 s skew, and check `aud` equals the root URL exactly (`no-root-url` when unset). Depends on T047 and T054.
- [X] T056 [US3] Create `ClaimNormalizer` in `core/src/main/java/jenkins/security/serviceaccount/exchange/ClaimNormalizer.java` with the GitHub and GitLab mappings in research D11, using the names verified by T005. Event mapping for PRs is completed in T071. Depends on T005.
- [X] T057 [US3] Add `TrustRule` validation to `core/src/main/java/jenkins/security/serviceaccount/TrustRule.java` and `ServiceAccountStore`: `repository` required and glob-checked (`*`, `?` only); `name` unique within the account; `lifetime` between 15 minutes and the controller maximum, default 1 hour; `id` is a UUID that is never reused. Depends on T014 and T017. Cite `data-model.md` `TrustRule.repository`, `TrustRule.name`, `TrustRule.lifetime` and `TrustRule.id`.
- [X] T058 [US3] Create `TrustRuleEvaluator` in `core/src/main/java/jenkins/security/serviceaccount/exchange/TrustRuleEvaluator.java`: evaluate rules in list order, empty conditions ignored, first full match wins, and per-rule reasons from the fixed set in research D12. The PR gate is added in T071. Depends on T056 and T057. Cite `data-model.md` `TrustRule.branch`, `TrustRule.environment`, `TrustRule.workflow`.
- [X] T059 [US3] Create `ExchangedTokenCodec` in `core/src/main/java/jenkins/security/serviceaccount/exchange/ExchangedTokenCodec.java`: payload `v`, `acct`, `rule`, `jti`, `iat`, `exp`, `grants`, `prov`, `repo`, `branch`, `workflow`, `run`, `event` as base64url JSON, followed by an HMAC-SHA256 from `HMACConfidentialKey` (`core/src/main/java/jenkins/security/HMACConfidentialKey.java`) held in `ConfidentialStore`. `exp` is the rule lifetime capped at the controller maximum at exchange time. The key is never logged (research D4). Cite `data-model.md` `TrustRule.lifetime` and `ExchangedTokenPayload`.
- [X] T060 [US3] Create `ServiceAccountExchangeAction` in `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeAction.java` as an `UnprotectedRootAction` at `service-account-exchange`, POST only. Check in the order from contracts/token-exchange.md: size, parse, algorithm, issuer, account, `kid`, signature, time, audience, account enabled, rules. Return the JSON error shape with the exact reasons. Log refusals at FINE and each new mint at INFO (FR-020 to FR-022, FR-039). Depends on T050, T053, T055, T058, T059.
- [X] T061 [P] [US3] Create `ServiceAccountCrumbExclusion` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCrumbExclusion.java` as an `ApiCrumbExclusion` for the exchange path only (research D14).
- [X] T062 [US3] Add the success path to `ServiceAccountExchangeAction` in `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeAction.java`: mint through `ExchangedTokenCodec` for the first matching rule and return `token`, `expiresAt`, `account` and `rule` (FR-025). Depends on T060. Minting without reuse is replaced by T084 in US6.
- [X] T063 [US3] Add the exchanged-token check on request to `ServiceAccountRegistry` (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountRegistry.java`): verify the MAC, `exp` with 60 s skew, account enabled, `iat` after `disabledAt`, rule id still present, then build `ServiceAccountAuthentication` with kind `EXCHANGED` and provenance from the payload (contracts/token-authentication.md, decision order step 3). Depends on T018, T019 and T059. Cite `data-model.md` Derived rules (token refused when).
- [X] T064 [US3] Add the Bearer branch to `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` (research D6, D13), behind the flag. It accepts a service-account static or exchanged token, refuses a user API token presented as Bearer, and leaves the Basic branch unchanged. Static Bearer lookup uses the token-hash index from T018. Depends on T018, T029 and T063.
- [X] T065 [US3] Create the trust rule editor in `ServiceAccountPage` with its Jelly view (`core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountPage/`): name, Repository, Branch, Environment, Event, Workflow, lifetime. Beside Repository, show how that repository is written on each registered provider (FR-015). Depends on T036 and T057. Cite `data-model.md` `TrustRule.repository`, `TrustRule.lifetime`.
- [X] T066 [US3] Add rule delete and rule reorder to `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java` and `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java`: delete removes the rule id from the snapshot so its tokens are refused (FR-008), reorder persists the list order (FR-019). Write `rule-deleted` and `rule-reordered` audit entries and log at INFO. Depends on T065. Cite `data-model.md` `TrustRule.id`.
- [X] T067 [US3] Add `rule-added` and `rule-edited` audit entries and INFO logging to the rule editor save path in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` (FR-038). Depends on T065. Cite `data-model.md` `AuditEntry.action`.
- [X] T068 [US3] Add the global configuration page for providers and lifetime in `ServiceAccountConfiguration` (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`): presets for GitHub Actions and GitLab.com, typed issuers for self-hosted GitLab and GitHub Enterprise Server, and a message when no provider is registered. No provider is registered by default (FR-011). Depends on T053.
- [X] T069 [US3] Extend `ServiceAccountRevocationTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountRevocationTest.java` with exchanged-token cases: disable refuses an exchanged token, re-enable does not revive it, a new exchange works, and deleting its rule refuses it with "rule deleted" (US2 scenarios 1 to 3). Depends on T041 and T066.

**Checkpoint**: US3 works on its own. A GitHub Actions workflow on the allowed branch receives a token, and the same token works as Bearer. An unregistered issuer is refused.

---

## Phase 6: User Story 4 - Pull requests can never use a rule written for main (Priority: P1)

**Goal**: A pull request or merge request run matches only a rule whose Event explicitly names the PR event. A rule that does not name it never matches, even when the target branch matches.

**Independent Test**: Create a `main` rule with no Event condition and a PR rule with Event `pull_request`. Run a PR into `main`. Only the PR rule matches, its token carries only the PR-check scope and lasts 30 minutes or less, and a deploy job is refused (spec.md US4).

### Tests for User Story 4

- [X] T070 [P] [US4] Extend `TrustRuleEvaluatorTest`, `ClaimNormalizerTest` and `ServiceAccountExchangeActionTest` (`core/src/test/java/jenkins/security/serviceaccount/exchange/`) with PR cases: a PR run never matches a rule with no Event; `pull_request_target` and GitLab `merge_request_event` count as PR; a PR run with only `main` rules returns `pr-needs-event-rule`; a PR rule's token lasts ≤30 minutes; `limitTo` narrows scope (FR-016, FR-017, SC-005).

### Implementation for User Story 4

- [X] T071 [US4] Add the PR gate to `core/src/main/java/jenkins/security/serviceaccount/exchange/TrustRuleEvaluator.java`: when normalized Event is PR, only rules whose `event` names the PR event may match. Otherwise the rule's reason is "event: rule does not name the pull request event". If no rule matches a PR run, return `pr-needs-event-rule` rather than `no-matching-rule` (FR-016, contracts/token-exchange.md). Depends on T058. Cite `data-model.md` `TrustRule.event`.
- [X] T072 [US4] Map PR events in `core/src/main/java/jenkins/security/serviceaccount/exchange/ClaimNormalizer.java`: GitHub `pull_request` and `pull_request_target` map to PR; GitLab `merge_request_event` maps to PR; the Branch for PRs is the base ref (research D11). Depends on T056.
- [X] T073 [US4] Validate `limitTo` in `ServiceAccountScopeValidator` (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountScopeValidator.java`): it must be a subset of the account's scope, checked per folder with the same rule as FR-005, and fail on save listing missing pairs (FR-017). Depends on T025. Cite `data-model.md` `TrustRule.limitTo`.
- [X] T074 [US4] Apply `limitTo` when a token is minted and when it is checked: issued grants are the intersection with the rule's `limitTo`, and the check intersects them again with the current account scope (FR-007, FR-017). Implement in `ExchangedTokenCodec` (`core/src/main/java/jenkins/security/serviceaccount/exchange/ExchangedTokenCodec.java`) and `ServiceAccountRegistry`. Depends on T044 and T059. Cite `data-model.md` `TrustRule.limitTo`.
- [X] T075 [US4] Add the Limit to editor to the rule editor in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` (reuse the scope editor), and show a warning on the account page when a rule's `limitTo` names a folder that no longer exists (edge case). Depends on T065, T038. Cite `data-model.md` `TrustRule.limitTo`.

**Checkpoint**: US4 works. PR runs cannot use a `main` rule, and a PR rule's token is limited and short-lived.

---

## Phase 7: User Story 5 - Reach a shared folder owned by another team (Priority: P2)

**Goal**: An owner adds grants on other folders they can see, and the account's tokens can act in those folders and below them only.

**Independent Test**: Grant Item/Build on `platform/shared-deploy`. A token can build `platform/shared-deploy/k8s-rollout` and is refused for `platform/other-tool`. An owner without Item/Build on the shared folder cannot save that grant (spec.md US5).

### Tests for User Story 5

- [X] T076 [P] [US5] Write `ServiceAccountScopeValidatorTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountScopeValidatorTest.java`: a grant on a shared folder checked against that folder's permissions; missing pairs listed per folder; nothing saved on failure (FR-005, US5 scenario 1).
- [X] T077 [P] [US5] Extend `ServiceAccountAclTest` (`core/src/test/java/jenkins/security/serviceaccount/ServiceAccountAclTest.java`) with grants on another folder: a permission covers its folder and everything below, and a folder the owner did not add is refused (US5 scenarios 2 and 3). Depends on T001 for the hook.

### Implementation for User Story 5

- [X] T078 [US5] Update `ServiceAccountACL` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java`: an item permission on folder F is granted when the effective scope holds it on F or on an ancestor group whose grant covers F (contracts/token-authentication.md step 5). Depends on T027 and T077.
- [X] T079 [US5] Add the folder picker to the scope editor in `ServiceAccountPage` (`core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java`): list only groups the saving user can read, add and remove grant rows, and keep the first grant fixed to the owner group (FR-003). Depends on T038. Cite `data-model.md` `ScopeGrant.folder` and `ServiceAccount.grants`.

**Checkpoint**: US5 works. Shared-folder grants are checked against each folder and apply to that folder's subtree only.

---

## Phase 8: User Story 6 - Matrix fan-out and long releases keep working (Priority: P2)

**Goal**: 256 matrix jobs from one run all get a token, and a token issued before a restart keeps working after it.

**Independent Test**: 256 exchanges for one account within a minute, each with its own identity token from the same run. All succeed and return the same token. Exchange for a 12-hour token, restart the controller, and the token still works (spec.md US6).

### Tests for User Story 6

- [X] T080 [P] [US6] Write `LiveTokenReuseTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/LiveTokenReuseTest.java`: 256 concurrent exchanges from one run all succeed with one token; a token with less than 10 minutes left is replaced and the new token is returned afterwards; a PR-rule exchange never returns a `main`-rule token; the same identity token exchanged twice succeeds (SC-006, FR-023, FR-024).
- [X] T081 [P] [US6] Write `ExchangedTokenRestartTest` in `core/src/test/java/jenkins/security/serviceaccount/ExchangedTokenRestartTest.java`: a 12-hour token is accepted after the store and registry are reloaded, with the same `ConfidentialStore` key, and refused once its rule is deleted (FR-028, SC-007).

### Implementation for User Story 6

- [X] T082 [US6] Create `LiveTokenMap` in `core/src/main/java/jenkins/security/serviceaccount/exchange/LiveTokenMap.java`: key (account id, rule id, repository, branch, run); value token and `exp`; `ConcurrentHashMap.compute`; reuse when at least 10 minutes remain; prune expired entries; not persisted (research D15).
- [X] T083 [US6] Use `LiveTokenMap` in the mint path of `ServiceAccountExchangeAction` (`core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeAction.java`): reuse a live token when one exists, otherwise mint and replace the entry (FR-024). Depends on T062 and T082.
- [X] T084 [US6] In `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeAction.java`, replace the mint-only success path from T062 with the reuse path in T083, and confirm the `token` in reused responses is identical (contracts/token-exchange.md, Issued token). Depends on T083.

**Checkpoint**: US6 works. Matrix exchanges share one token, and tokens survive a restart.

---

## Phase 9: User Story 7 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: Folder members with Item/Read see each account's exchange history, with the reasons and claims but never the identity token. They can run the Rule tester on a pasted token or on a recorded attempt, without issuing a token.

**Independent Test**: As a user with Item/Read only, open a failed exchange and read the reasons. Change the rule, run the Rule tester on the recorded claims, and confirm the match. Confirm there is no edit control (spec.md US7).

### Tests for User Story 7

- [X] T085 [P] [US7] Write `ExchangeHistoryTest` in `core/src/test/java/jenkins/security/serviceaccount/exchange/ExchangeHistoryTest.java`: the history keeps only the last 200 attempts per account; the identity token string appears nowhere in history entries or the rendered page; per-rule reasons are recorded; gate reasons ("account disabled", "issuer not registered") are recorded (FR-032, FR-033).
- [X] T086 [P] [US7] Write `RuleTesterActionTest` in `core/src/test/java/jenkins/security/serviceaccount/ui/RuleTesterActionTest.java`: a pasted token is verified like an exchange with the same reason codes; a recorded attempt is evaluated against current rules and labelled "not signature-checked"; no token is issued (FR-034).

### Implementation for User Story 7

- [X] T087 [P] [US7] Create `ExchangeAttempt` in `core/src/main/java/jenkins/security/serviceaccount/exchange/ExchangeAttempt.java`: `time`, `provider`, `result` (`ISSUED` or `REFUSED`), `matchedRule`, `reasons`, `normalizedClaims`, `rawClaims`. It has no token field. Keep a ring buffer of 200 per account in `ServiceAccountRegistry`. Cite `data-model.md` `ExchangeAttempt` (`ExchangeAttempt.result`, ring buffer of 200) and FR-033.
- [X] T088 [US7] Record every attempt in `ServiceAccountExchangeAction` (`core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeAction.java`): ISSUED with the matched rule, REFUSED with per-rule reasons or the gate reason. Attempts for unknown accounts are not recorded. Depends on T060, T087.
- [X] T089 [US7] Add the exchange history section to `ServiceAccountPage` (`core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java`) and its Jelly view: time, provider, result, matched rule or reasons, normalized and raw claims (expandable), Item/Read only, no edit controls. Depends on T087 and T036.
- [X] T090 [US7] Create `RuleTesterAction` in `core/src/main/java/jenkins/security/serviceaccount/ui/RuleTesterAction.java`: for a pasted identity token, verify with `JwtVerifier` and `ServiceAccountExchangeAction`'s reason codes; for a recorded attempt, evaluate current rules on the recorded normalized claims. Show the matching rule or reasons and the PR explanation. Issue no token (FR-034). Depends on T058, T071, T055.
- [X] T091 [US7] Add the Rule tester page `core/src/main/resources/jenkins/security/serviceaccount/ui/RuleTesterAction/index.jelly` with a token field and a history picker, labelling recorded-claim results "not signature-checked". Item/Read only. Depends on T090.

**Checkpoint**: US7 works. A folder member can diagnose a refusal without an administrator.

---

## Phase 10: User Story 8 - Know which service account did what (Priority: P2)

**Goal**: Builds show the service account that started them, and keyless builds also show provider, repository, branch, workflow and run. Owner changes are listed with the editor and time.

**Independent Test**: Start one build with a static token and one with an exchanged token. Check each cause. Edit a trust rule and check the account history shows the editor and time (spec.md US8).

### Tests for User Story 8

- [X] T092 [P] [US8] Write `ServiceAccountCauseTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountCauseTest.java`: a static-token build's cause names the account; an exchanged-token build's cause also names provider, repository, branch, workflow and run; the description reads "Started by service account <id>" (FR-031, SC-009).

### Implementation for User Story 8

- [X] T093 [US8] Add provenance fields and the description to `ServiceAccountCause` (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java`), filled from `ServiceAccountAuthentication` provenance (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java`). Depends on T033 and T063.
- [X] T094 [US8] Add the audit history section to the account page in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java` and its view in `core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountPage/index.jelly`: each entry shows the editor, time and summary, and no token value (FR-038). Depends on T036. Cite `data-model.md` `AuditEntry.editor` and `AuditEntry.action`.
- [X] T095 [US8] Check that every owner change on accounts, rules and static tokens writes an `AuditEntry` and an INFO log line: review `ServiceAccountStore` (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java`) and `ServiceAccountPage` for any path that changes state without one (FR-038). Depends on T026, T030, T042, T045, T066, T067.

**Checkpoint**: US8 works. Every build and every owner change is attributable.

---

## Phase 11: User Story 9 - Migrate an existing bot user (Priority: P3)

**Goal**: An administrator or owner imports an existing user into a folder. The helper proposes a scope from that user's permissions in the folder, and the user is left unchanged.

**Independent Test**: Import a user with Item/Read and Item/Build on a folder. The new account exists in that folder with those two permissions proposed, and the old user is unchanged (spec.md US9).

### Tests for User Story 9

- [X] T096 [P] [US9] Write `ServiceAccountImportTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountImportTest.java`: the proposal contains the user's Item permissions in the target folder; the original user's properties and permissions are unchanged after save; the normal FR-005 check applies (FR-041).

### Implementation for User Story 9

- [X] T097 [US9] Create the Import from user action in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java`: pick a user and a target group, propose a scope from the user's permissions in that group, let the owner edit it, and save through the normal create path (`ServiceAccountScopeValidator`). The original user is never modified. Depends on T026 and T025. Cite `data-model.md` `ScopeGrant.permissions`.
- [X] T098 [US9] Add the import form view `core/src/main/resources/jenkins/security/serviceaccount/ui/ServiceAccountPage/importFromUser.jelly`. Depends on T097.

**Checkpoint**: All user stories are complete and independently testable.

---

## Final Phase: Polish and Cross-Cutting Concerns

**Purpose**: Lifecycle hooks, gating, declarative configuration and the measured success criteria.

- [X] T099 Create `ServiceAccountFolderListener` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderListener.java` as an `ItemListener`: on folder delete (`onCheckDelete` and `onDeleted`), delete the accounts it owns so their tokens are refused, and log at INFO (research D16). Depends on T045.
- [X] T100 Add the rename and move veto in `ServiceAccountFolderListener` (`core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderListener.java`), at the veto point recorded by T006, refusing the change while the folder holds accounts. If no veto point exists, follow the fallback in research D16 and log at SEVERE. Depends on T006 and T099.
- [X] T101 Gate `CREDENTIALS_VIEW` in `core/src/main/java/jenkins/security/serviceaccount/ScopePermission.java` and the scope editor (`core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountPage.java`): resolve the permission id recorded by T007 from `Permission.getAll()`, offer it only when the Credentials plugin is present, and ignore stored grants for it when absent (FR-004, research D17). Depends on T007 and T011.
- [X] T102 [P] Add `@DataBoundConstructor`, `@DataBoundSetter` and `Descriptor` classes to `ServiceAccount`, `ScopeGrant`, `TrustRule` and `IdentityProvider` (`core/src/main/java/jenkins/security/serviceaccount/`), so they bind declaratively (FR-040, research D20). Depends on T016 and T052.
- [X] T103 [P] Write `ServiceAccountWriteCountTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountWriteCountTest.java`: 4,000 API calls per minute of service-account traffic cause no store writes, except the debounced last-used flush which is not triggered per request (SC-011, research D5). Depends on T031.
- [X] T104 [P] Write `ServiceAccountFlagOffTest` in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountFlagOffTest.java`: with the flag off, the exchange path returns 404, Bearer is handled as today, the tab is hidden, and Basic user authentication is unchanged (research D19). Depends on T010, T060 and T064.
- [ ] T105 Measure the p95 exchange time with warm provider keys against the 150 ms target (SC-006) using the steps in `specs/001-service-accounts-keyless/quickstart.md` Scenario 9, and record the result in `specs/001-service-accounts-keyless/quickstart.md`. This is a manual check; there is no automated test for it. Depends on T083.
  - Manual check, not run in this environment. Measuring p95 needs a running controller with warm keys from a real identity provider, and this environment has neither, so no measurement is recorded. Leave T105 open until the check is run as quickstart.md Scenario 9 describes.
- [X] T106 Complete `core/src/main/resources/jenkins/security/serviceaccount/Messages.properties` for every string added in US3 to US9, and confirm every control in the Jelly views has a label (contracts/management-ui.md, Messages and accessibility). Depends on T040 and T098.
- [X] T107 Confirm the quickstart coverage map: every test class in `specs/001-service-accounts-keyless/quickstart.md` (Automated coverage map) exists under `core/src/test/java/jenkins/security/serviceaccount/`. Add any missing class as a stub test and record gaps in the file. Depends on T020 to T104.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup and Spikes)**: Starts at once. T001 to T008 record results in research.md and so run one after another. T009 is independent.
- **Phase 2 (Foundational)**: Depends on the model tasks. Blocks all user stories.
- **Phase 3 (US1)**: Needs Phase 2, plus spikes T001, T002, T003, T008.
- **Phase 4 (US2)**: Needs US1 (snapshot, Basic auth).
- **Phase 5 (US3)**: Needs Phase 2 and spikes T004, T005. It can start in parallel with US1 once Phase 2 is done.
- **Phase 6 (US4)**: Needs US3 (evaluator and exchange endpoint).
- **Phase 7 (US5)**: Needs US1 (scope editor and ACL) and spike T001.
- **Phase 8 (US6)**: Needs US3 (exchange path).
- **Phase 9 (US7)**: Needs US3 (exchange path and evaluator) and US4 for PR explanations.
- **Phase 10 (US8)**: Needs US1 (cause) and US3 (provenance).
- **Phase 11 (US9)**: Needs US1 (create path).
- **Final Phase (Polish)**: Needs the stories it touches. T006 and T007 gate T100 and T101.

### Story Dependencies

- **US1 (P1)**: Starts after Phase 2. Independent of other stories.
- **US2 (P1)**: Builds on US1. T069 adds the exchanged-token cases after US3.
- **US3 (P1)**: Starts after Phase 2. Independent of US1 except for the shared registry.
- **US4 (P1)**: Builds on US3.
- **US5 (P2)**: Builds on US1.
- **US6 (P2)**: Builds on US3.
- **US7 (P2)**: Builds on US3 and US4.
- **US8 (P2)**: Builds on US1 and US3.
- **US9 (P3)**: Builds on US1.

### Within Each Story

- Tests are written first and must fail before implementation.
- Models before services, services before endpoints and UI.
- A story is complete when its checkpoint passes.

### Parallel Opportunities

- Phase 2: T010 to T015 touch different files and run in parallel. T016 onward is sequential.
- Each story's test tasks marked [P] run in parallel.
- US1 and US3 can be built in parallel by two people once Phase 2 is done.
- US5, US6 and US9 can run in parallel once their dependencies are done.

---

## Parallel Example: User Story 3

```bash
# Tests for US3 together (different files):
Task: "T047 JwtVerifierTest"
Task: "T048 ClaimNormalizerTest"
Task: "T049 TrustRuleEvaluatorTest"
Task: "T050 ServiceAccountExchangeActionTest"
Task: "T051 IdentityProviderValidationTest"

# Independent implementation files:
Task: "T052 IdentityProvider"
Task: "T061 ServiceAccountCrumbExclusion"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup and Spikes (T001 to T009)
2. Complete Phase 2: Foundational (T010 to T020)
3. Complete Phase 3: User Story 1 (T021 to T040)
4. **STOP and VALIDATE**: run the US1 independent test and quickstart Scenario 1
5. Stop here for the first release slice if needed, with the flag still off.

### Incremental Delivery

1. Setup, Foundational, then US1: owner-managed accounts and static tokens
2. US2: revocation (P1, security-critical)
3. US3 and US4: keyless exchange with PR isolation (P1)
4. US5 to US9: shared folders, matrix and restart, diagnosis, attribution, import (P2 and P3)
5. Polish: lifecycle, gating, and measured criteria

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task.
- [Story] labels trace each task to its user story.
- The feature flag `jenkins.serviceAccounts.enabled` stays off in this release (research D19).
- Spike results (T001 to T008) are recorded in research.md before dependent tasks begin, as plan.md requires.
- Generation decisions made without a clarification step:
  - Tests are included, because SC-003, SC-004, SC-005 and SC-011 are defined by test suites and plan.md names the test classes.
  - Spikes S1 to S8 are scheduled as Phase 1 tasks rather than assumed resolved, because research.md has no recorded spike results.
  - `ServiceAccountScopeValidator` and `ServiceAccountFolderListener` are added as files beyond plan.md's listing, to keep FR-005 checks and folder lifecycle hooks in one place each.
  - Exchange minting without reuse (T062) is completed by US6 (T084), so US3 does not depend on US6.
  - Bearer is accepted for service-account tokens only, as research D13 records.
  - Deleted accounts keep a `DELETED` record in the store (`ServiceAccountStore.getDeletions()`), because the account history is removed with the account (T095, research D21). The INFO log line is kept too.
  - Import from user (T096 to T098) is opened from the create form of the folder whose accounts are being edited, so the target folder is fixed to that folder and is not picked separately.
