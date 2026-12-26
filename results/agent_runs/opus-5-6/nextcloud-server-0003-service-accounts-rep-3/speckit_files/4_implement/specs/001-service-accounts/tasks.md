---

description: "Task list for the Service Accounts feature"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisions R1 to R29), [data-model.md](data-model.md), [contracts/](contracts/README.md), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and [plan.md](plan.md#testing) lists what they must catch.

**Organization**: Tasks are grouped by user story so that each story can be built and tested as an increment.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel with neighbouring tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US8)

## Rules for every task

- Paths are relative to the repository root. In PHP, `apps/service_accounts/lib/` is the namespace `OCA\ServiceAccounts`.
- `data-model.md` is the only source for field limits, null rules and allowed values. Tasks cite the fields as `table.column` and do not repeat the limits.
- Every new file gets an SPDX header (AGPL-3.0-or-later). After adding PHP classes, run `bash build/autoloaderchecker.sh`.
- With every new migration, raise the version in `apps/service_accounts/appinfo/info.xml` (app) or `version.php` (core), otherwise it does not run on existing instances. Give explicit short names to indexes (Oracle limit).
- Check access before acting: load the object by ID *and* account, then ask `AccessService` ([R14](research.md#r14-authorisation)).
- Never put a secret, pairing code, full delivery URL or entered badge number in a log, event, exception message, activity or notification.
- Write the tests of a phase first and see them fail.
- Agents do not open tickets or pull requests on their own, and do not add `Signed-off-by`.

---

## Phase 1: Setup

**Purpose**: Agree on the direction and prepare an empty app that builds

- [ ] T001 **(Person)** Open a ticket to agree on R1 to R6 in `specs/001-service-accounts/research.md` with the core and `@nextcloud/idp` owners, and have the "To confirm" points C1 to C7 answered. This must be settled before the first pull request, not before local work. Agents leave this unchecked and mention it in their report
- [X] T002 Prepare the development instance and test accounts described under Prerequisites in `specs/001-service-accounts/quickstart.md`, including PostgreSQL for the parallel tests. Report anything that cannot be set up, because the checks at the end of each phase need it
- [X] T003 Register the new app: `.gitignore` (add `!/apps/service_accounts`, otherwise git ignores all of it), `.tx/config`, `REUSE.toml`, `psalm.xml` (app and tests directory), `.github/CODEOWNERS`, and `shippedApps` in `core/shipped.json`. Do **not** add it to `defaultEnabled` yet (T091)
- [X] T004 Create the app skeleton after the pattern of `apps/files_reminders`: `apps/service_accounts/appinfo/info.xml` (with `prevent_group_restriction`), `apps/service_accounts/lib/AppInfo/Application.php`, `apps/service_accounts/composer/`, `apps/service_accounts/img/app.svg` and `app-dark.svg` (depends on T003)
- [X] T005 [P] Add a `service_accounts` Behat suite to `build/integration/behat.php` with `build/integration/service_accounts_features/` and `build/integration/features/bootstrap/ServiceAccountsContext.php` (steps for OCS requests as a user, with Basic password, with a service token and without login), and add the suite to the matrix in `.github/workflows/integration-sqlite.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The account type, the token type, the guards in core, and the app parts that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The guards are here and not in User Story 1, because no service account may exist before they do.

### Core: account type and guards (slice 1)

Tests:

- [X] T006 [P] Test account type, creation, search, administrative groups and password refusal in `tests/lib/User/ServiceAccountManagerTest.php` (new), `tests/lib/User/DatabaseTest.php` and `tests/lib/User/UserTest.php`: every password check fails, every way of setting one is refused also for admins, accounts of other backends are never service accounts, and reading the type adds no query
- [X] T007 [P] Test the login guards in `tests/lib/User/SessionTest.php` and `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`: password, passwordless, single sign-on and remembered login are refused for a service account, an existing or impersonated session ends, `generateToken()` throws, and ordinary accounts behave as before
- [X] T008 [P] Test in `tests/lib/AppFramework/Middleware/Security/ServiceAccountMiddlewareTest.php` that a page response for a service account becomes 403 and data responses pass
- [X] T009 [P] Test FR-008 in `tests/lib/Group/GroupTest.php`, `tests/lib/SubAdminTest.php` and `apps/settings/tests/Service/AuthorizedGroupServiceTest.php`: refused for `admin` and delegated groups, refused delegation names the service accounts, nothing is written on refusal
- [X] T010 [P] Test the callers of `generateToken()` and password reset for a service account in `tests/Core/Controller/{LostController,ClientFlowLoginController,AppPasswordController}Test.php`, `tests/Core/Service/LoginFlowV2ServiceUnitTest.php`, `tests/Core/Command/User/ResetPasswordTest.php`, `tests/Core/Command/User/AuthTokens/AddTest.php` (new), `apps/oauth2/tests/Controller/OauthApiControllerTest.php` and `apps/webhook_listeners/tests/Service/TokenServiceTest.php` (new): refusal does not reveal the account type to anonymous callers, and a webhook triggered by a service account is still sent, without a token for it

Implementation:

- [X] T011 Add the migration `core/Migrations/Version36000Date20270104100000.php` for the column in data-model.md `users.account_type`, and raise `version.php`
- [X] T012 [P] Add `SERVICE_TOKEN = 4` (`@since 36.0.0`) to `lib/public/Authentication/Token/IToken.php`, and cover it in the `getType()` documentation. Value: data-model.md `authtoken.type`
- [X] T013 Implement `isServiceAccount`, `create`, `search` and `isAdministrativeGroup` in `lib/private/User/ServiceAccountManager.php` as in `contracts/internal.md`, reading data-model.md `users.account_type` in the row that `lib/private/User/Database.php` already loads ([R2](research.md#r2-how-an-account-is-marked)). Store the description in data-model.md `User config.core/service_account_description` (depends on T011)
- [X] T014 Refuse passwords for service accounts in `lib/private/User/Database.php` (`checkPassword`, `setPassword`, `setPasswordHash`) and `lib/private/User/User.php` (`setPassword`, `canChangePassword`), keeping data-model.md `users.password` as defined for type 1 (depends on T013)
- [X] T015 Make `generateToken()` in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` throw a new `lib/private/Authentication/Exceptions/ServiceAccountTokenException.php` for service accounts (depends on T013)
- [X] T016 Handle that exception in `core/Controller/ClientFlowLoginController.php`, `core/Controller/AppPasswordController.php`, `core/Service/LoginFlowV2Service.php`, `core/Command/User/AuthTokens/Add.php`, `apps/oauth2/lib/Controller/OauthApiController.php` and `apps/webhook_listeners/lib/Service/TokenService.php` (the `owner` and `trigger` branches must skip the token, not fail the webhook) (depends on T015)
- [X] T017 [P] Treat a service account like an unknown user in `core/Controller/LostController.php`, and refuse it in `core/Command/User/ResetPassword.php` (depends on T013)
- [X] T018 Guard `completeLogin()`, `loginWithCookie()` and `validateSession()` in `lib/private/User/Session.php` as in the table of [R6](research.md#r6-blocking-every-other-credential-and-every-interactive-login) (depends on T013, T012)
- [X] T019 [P] Add `lib/private/AppFramework/Middleware/Security/ServiceAccountMiddleware.php` and register it after `TokenScopeMiddleware` in `lib/private/AppFramework/DependencyInjection/DIContainer.php` (depends on T013)
- [X] T020 [P] Guard `Group::addUser()` in `lib/private/Group/Group.php`, `SubAdmin::createSubAdmin()` in `lib/private/SubAdmin.php` and `create()` in `apps/settings/lib/Service/AuthorizedGroupService.php`, before the write ([R8](research.md#r8-administration-rights)). Show the names of the blocking accounts in `apps/settings/lib/Command/AdminDelegation/Add.php` and `apps/settings/src/sections/delegation/AdminDelegating.vue` (depends on T013)

### Core: service token type (slice 2)

Tests:

- [X] T021 Test the token rules in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`, using two provider instances with separate caches: revoked on one is refused by the other on the next request, a token without expiry is refused, an expired one is refused, switching off the feature or the app refuses all, and nothing about a service token is cached
- [X] T022 Test service-token login in `tests/lib/User/SessionTest.php` with Basic and Bearer: `app_password` is set, an account can only be used with its own token, and a disabled account is refused without deleting its token, also for a client that keeps cookies

Implementation:

- [X] T023 Add `lib/private/Authentication/Token/IServiceTokenProvider.php` with `generateServiceToken()` and `setExpiry()`, and implement it in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` (register the alias in `lib/private/Server.php`). Rows must meet data-model.md `authtoken.type`, `authtoken.uid`, `authtoken.expires`, `authtoken.password` and `authtoken.password_hash`. The other methods of the contract follow in T105, T147 and T157 (depends on T012, T013)
- [X] T024 In `PublicKeyTokenProvider::getToken()` never cache service tokens and check expiry, `service_accounts/enabled` and data-model.md `App config.accounts_enabled` on each use. Raise "feature off" as `lib/private/Authentication/Exceptions/ServiceAccountsDisabledException.php`, a subclass of `ExpiredTokenException`. Revoke by token ID, not by hash ([R4](research.md#r4-immediate-revocation), [R7](research.md#r7-disabled-accounts-feature-off-and-brute-force-protection)) (depends on T023)
- [X] T025 Accept the type in `tryTokenLogin()` **and** `logClientIn()` in `lib/private/User/Session.php` in one change, and stop `checkTokenCredentials()` from deleting service tokens of disabled users (depends on T018, T024)
- [X] T026 Dispatch `lib/private/Authentication/Events/ServiceTokenUsedEvent.php` (token, address) when `updateTokenActivity()` in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` writes the last activity (depends on T023)

### App: shared parts (start of slice 3)

Tests:

- [X] T027 [P] Test the role matrix in `apps/service_accounts/tests/Service/AccessServiceTest.php`: instance admin, service-account admin, direct manager, group manager, disabled manager, manager excluded by policy, admin from a disallowed address, service account as caller, unknown account
- [X] T028 [P] Test in `apps/service_accounts/tests/Service/AttemptLimiterTest.php` that only failures count, limits are per kind and subject, IPv6 addresses are grouped by subnet, and old entries stop counting
- [X] T029 [P] Test in `apps/service_accounts/tests/Service/EventPublisherTest.php` that each subject reaches exactly the channels in the table "Activity and notifications" of `contracts/internal.md`, and that a parameter named or shaped like a secret, code or full URL is rejected

Implementation:

- [X] T030 Add `apps/service_accounts/lib/Migration/Version1000Date20270104110000.php` with the tables `svcacc_accounts`, `svcacc_managers` and `svcacc_attempts` (depends on T004)
- [X] T031 [P] Add entity and mapper `apps/service_accounts/lib/Db/Account.php` and `AccountMapper.php` for data-model.md `svcacc_accounts.uid`, `svcacc_accounts.origin`, `svcacc_accounts.created_by`, `svcacc_accounts.created_at`, `svcacc_accounts.default_scope`, `svcacc_accounts.disabled_by_admin`, `svcacc_accounts.unmanaged_since`, `svcacc_accounts.scan_enabled` and `svcacc_accounts.scan_groups` (depends on T030)
- [X] T032 [P] Add entity and mapper `apps/service_accounts/lib/Db/Manager.php` and `ManagerMapper.php` for data-model.md `svcacc_managers.id`, `svcacc_managers.uid`, `svcacc_managers.manager_type`, `svcacc_managers.manager_id`, `svcacc_managers.added_by` and `svcacc_managers.added_at` (depends on T030)
- [X] T033 [P] Declare data-model.md `App config.accounts_enabled`, `App config.max_token_lifetime_days`, `App config.manager_policy`, `App config.manager_groups` and `App config.delivery_enabled` in `apps/service_accounts/lib/ConfigLexicon.php`, and add typed getters in `apps/service_accounts/lib/Service/PolicyService.php` (depends on T004)
- [X] T034 [P] Add the delegated settings class `apps/service_accounts/lib/Settings/Admin.php` and `AdminSection.php`. `getAuthorizedAppConfig()` returns an empty list, otherwise service-account admins could change policies through the app config API (depends on T004)
- [X] T035 Implement `apps/service_accounts/lib/Service/AccessService.php` as the only place that decides a caller's role ([R14](research.md#r14-authorisation), [R15](research.md#r15-managers)), with exceptions in `apps/service_accounts/lib/Exception/` (depends on T031, T032, T033, T034)
- [X] T036 [P] Implement `apps/service_accounts/lib/Db/Attempt.php`, `AttemptMapper.php` and `apps/service_accounts/lib/Service/AttemptLimiter.php` for data-model.md `svcacc_attempts.id`, `svcacc_attempts.kind`, `svcacc_attempts.subject` and `svcacc_attempts.created_at`, with the three limits of [R18](research.md#r18-limit-per-source-address) as constants (depends on T030)
- [X] T037 Implement `apps/service_accounts/lib/Service/EventPublisher.php` as the one call for activity, audit, notification and email, with `apps/service_accounts/lib/Activity/` (provider, setting, filter) and `apps/service_accounts/lib/Notification/Notifier.php`. Stories add their subjects here (depends on T032)
- [X] T038 Add `apps/service_accounts/lib/Controller/AManagementOCSController.php` with the conventions of `contracts/README.md`: error format, 404 for objects the caller may not see, 503 when switched off, `no-store` for secrets, and the refusal of sessions opened with an app password that goes with `PasswordConfirmationRequired(strict: true)` ([R13](research.md#r13-identity-confirmation)). Test in `apps/service_accounts/tests/Controller/AManagementOCSControllerTest.php` (depends on T035)
- [X] T039 [P] Add `apps/service_accounts/lib/Service/PerUserEncryptionService.php`, which detects per-user keys with `needDetailedAccessList()` ([R25](research.md#r25-per-user-encryption-keys)), with a test in `apps/service_accounts/tests/Service/PerUserEncryptionServiceTest.php` (depends on T004)
- [X] T040 [P] Create the page shell: `apps/service_accounts/lib/Controller/PageController.php`, `apps/service_accounts/src/main.ts`, `src/App.vue`, `src/router.ts`, `src/services/api.ts` (with password confirmation) and `src/types.ts`, with entries in `vite.config.ts` (depends on T004)
- [X] T041 Run the automated checks of `specs/001-service-accounts/quickstart.md` for core and the app on SQLite and PostgreSQL, and check on the live instance that ordinary sign-in, app passwords, login flow and OAuth2 work as before

**Checkpoint**: Core enforces the rules even with the app disabled. User stories can begin.

---

## Phase 3: User Story 1 - Create an owned, non-personal account (Priority: P1) 🎯 MVP

**Goal**: An authorised admin creates an account with managers. It is recognisable everywhere, managers are told, and nobody can sign in with it.

**Independent Test**: Create an account, check badge, filter and manager notification, then try every interactive sign-in and password path (quickstart scenario 1).

### Tests for User Story 1

- [X] T042 [P] [US1] Test creating, changing and listing in `apps/service_accounts/tests/Service/AccountServiceTest.php` and `ManagerServiceTest.php`: no individual manager, manager not allowed by policy or a service account, name taken leaves the existing account unchanged, a failure midway leaves nothing behind, only new managers are notified
- [X] T043 [P] [US1] Add `build/integration/service_accounts_features/accounts.feature`: creation and errors of `contracts/management-api.md`, each account route for each role, and refusal of login page, login flows v1 and v2, password reset, setting a password and `occ` for a service account
- [X] T044 [P] [US1] Test in `apps/provisioning_api/tests/Controller/UsersControllerTest.php` that delegated *Users* admins and group administrators cannot act on a service account, that `password` and `wipe` are refused for everyone, and that the `accountType` field and filter work
- [X] T045 [P] [US1] Test `accountType` and `subline` in `tests/lib/Collaboration/Collaborators/UserPluginTest.php` (new), including unchanged visibility rules
- [X] T046 [P] [US1] Add Vitest tests for the creation form in `apps/service_accounts/src/components/AccountCreateDialog.spec.ts` and for badge and filter in `apps/settings/src/sections/account-management/components/Users/UserRow.spec.ts` and `views/UserManagementNavigation.spec.ts`

### Implementation for User Story 1

- [X] T047 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php`: validate, replace, list with `active`, and notify new managers. Rules under data-model.md `svcacc_managers.manager_type` and `svcacc_managers.manager_id`
- [X] T048 [US1] Implement create, list, details and update in `apps/service_accounts/lib/Service/AccountService.php`, creating core account and app rows together or not at all. Validate data-model.md `User config.core/service_account_description` and `svcacc_accounts.default_scope` (scope check through `OC\Authentication\Token\TokenScopes::updateScope()`) (depends on T047)
- [X] T049 [US1] Add `apps/service_accounts/lib/Controller/AccountController.php` with `GET`/`POST /accounts`, `GET`/`PATCH /accounts/{uid}` and `PUT /accounts/{uid}/managers`, and the types in `apps/service_accounts/lib/ResponseDefinitions.php` (depends on T048)
- [X] T050 [US1] Remove account, manager and `scan_groups` rows on user and group deletion in `apps/service_accounts/lib/Listener/UserDeletedListener.php` and `GroupDeletedListener.php`, with tests in `apps/service_accounts/tests/Listener/`. A deleted group leaves an empty list in data-model.md `svcacc_accounts.scan_groups`, never null. Later stories extend both listeners with their tables (depends on T048)
- [X] T051 [P] [US1] Guard service accounts and add `accountType` in `apps/provisioning_api/lib/Controller/UsersController.php`, `AUserDataOCSController.php` and `apps/provisioning_api/lib/ResponseDefinitions.php` ([R9](research.md#r9-existing-account-administration-endpoints)). This must ship together with T049
- [X] T052 [P] [US1] Add `accountType` and the description as `subline` in `lib/private/Collaboration/Collaborators/UserPlugin.php`, reading descriptions in bulk with `getValuesByUsers()`
- [X] T053 [US1] Show the *Service* badge in `apps/settings/src/sections/account-management/components/Users/UserRow.vue` and a *Service accounts* filter in `views/UserManagementNavigation.vue`, `router/routes.ts`, `store/users.ts` and `store/api.js` of the same section (depends on T051)
- [X] T054 [US1] Show the badge and description in `apps/files_sharing/src/components/SharingInput.vue`, and in the other sharing searches that use the same results (depends on T052)
- [X] T055 [US1] Build the account list, creation form and details with managers in `apps/service_accounts/src/views/AccountList.vue`, `views/AccountPage.vue`, `components/AccountCreateDialog.vue` and `components/ManagerPicker.vue` (depends on T049, T040)
- [X] T056 [US1] Link the page from the admin section (`apps/service_accounts/src/AdminSettings.vue`) and from a personal section shown only to managers (`apps/service_accounts/lib/Settings/Personal.php`, `PersonalSection.php`) (depends on T055)
- [X] T057 [US1] Add `tests/playwright/e2e/service_accounts/accounts.spec.ts` with `tests/playwright/support/sections/ServiceAccountsPage.ts`: create, badge, filter, failed sign-in (depends on T053, T055)
- [X] T058 [US1] Regenerate `apps/service_accounts/openapi.json`, `apps/provisioning_api/openapi.json` and `openapi.json` with `composer openapi`, run the automated checks, and walk through scenario 1 of `specs/001-service-accounts/quickstart.md`

**Checkpoint**: Accounts exist, are owned and cannot be used interactively.

---

## Phase 4: User Story 2 - Issue, review and cut off tokens (Priority: P1)

**Goal**: Managers issue expiring tokens, see their use, are reminded, renew and revoke them, and can disable the account.

**Independent Test**: Issue a token, use it, see its usage, renew it, revoke it and confirm that access stops. Repeat with *Disable account* (quickstart scenario 2).

### Tests for User Story 2

- [X] T059 [P] [US2] Test `apps/service_accounts/tests/Service/TokenServiceTest.php`: lifetime limits, scope validated against the service account's apps, renewal up to 7 days after expiry and capped by the current maximum, revocation, a token without details is still listed, a failure while saving details leaves no token
- [X] T060 [P] [US2] Test disabling and enabling in `apps/service_accounts/tests/Service/AccountStateTest.php`: all rows of the account table under "State transitions" in `data-model.md`, also when done in the Accounts list or with `occ user:disable`
- [X] T061 [P] [US2] Test `apps/service_accounts/tests/BackgroundJob/ExpiryReminderJobTest.php`: 7 days or half the lifetime, once per expiry date with parallel workers, again after renewal, a notification and an email per manager
- [X] T062 [P] [US2] Test in `tests/Core/Controller/AppPasswordControllerTest.php` and `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` that self-rotation keeps ID, name, scope and expiry, and ends the old secret at once
- [X] T063 [P] [US2] Add `build/integration/service_accounts_features/tokens.feature`: token routes for each role and with another account's token ID, no management with a service token, `GET /self` with any scope, 403 for pages, 401 after revocation and disabling
- [X] T064 [P] [US2] Add Vitest tests in `apps/service_accounts/src/components/TokenIssueDialog.spec.ts` and `TokenList.spec.ts`: the secret is shown once and gone after closing, the maximum lifetime is shown

### Implementation for User Story 2

- [X] T065 [US2] Add `apps/service_accounts/lib/Migration/Version1001Date20270105100000.php`, `apps/service_accounts/lib/Db/TokenDetails.php` and `TokenDetailsMapper.php` for data-model.md `svcacc_tokens.token_id`, `svcacc_tokens.uid`, `svcacc_tokens.origin`, `svcacc_tokens.created_by`, `svcacc_tokens.created_at`, `svcacc_tokens.lifetime`, `svcacc_tokens.device_name`, `svcacc_tokens.pairing_code_id`, `svcacc_tokens.can_deliver`, `svcacc_tokens.last_ip`, `svcacc_tokens.secret_changed_at`, `svcacc_tokens.next_rotation_at` and `svcacc_tokens.reminded_expiry`
- [X] T066 [P] [US2] Add an optional user to `getAppIds()` and `entries()` and exclude `service_accounts` in `lib/private/Authentication/Token/GrantableApps.php` ([R11](research.md#r11-scopes)), with tests in `tests/lib/Authentication/Token/GrantableAppsTest.php`
- [X] T067 [US2] Implement issue, list, renew, revoke and delivery permission in `apps/service_accounts/lib/Service/TokenService.php`. Build the list from core's tokens joined with the details. Set data-model.md `svcacc_tokens.next_rotation_at` to 30 days after `svcacc_tokens.secret_changed_at` (depends on T065, T066)
- [X] T068 [US2] Add `apps/service_accounts/lib/Controller/TokenController.php` with the token routes of `contracts/management-api.md` (depends on T067)
- [X] T069 [US2] Add `apps/service_accounts/lib/Controller/SelfController.php` with `GET /self` for service tokens of any scope, as in `contracts/integration-api.md` (depends on T067)
- [X] T070 [US2] Let `core/Controller/AppPasswordController.php` rotate and delete service tokens, keep the expiry in `rotate()` of `lib/private/Authentication/Token/PublicKeyTokenProvider.php`, and dispatch `lib/private/Authentication/Events/ServiceTokenRotatedEvent.php`
- [X] T071 [US2] Add the listeners `ServiceTokenUsedListener.php` (last address), `ServiceTokenRotatedListener.php` (rotation times, activity) and `TokenInvalidatedListener.php` (remove details) in `apps/service_accounts/lib/Listener/`, and extend `UserDeletedListener.php` (depends on T067, T070)
- [X] T072 [US2] Add disable and enable to `apps/service_accounts/lib/Service/AccountService.php` and `Controller/AccountController.php`, using data-model.md `User config.core/enabled` and `svcacc_accounts.disabled_by_admin`. A listener `apps/service_accounts/lib/Listener/UserStateListener.php` handles changes made elsewhere and counts them as done by an instance admin
- [X] T073 [US2] Implement `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` (hourly) with a conditional update on data-model.md `svcacc_tokens.reminded_expiry` ([R12](research.md#r12-expiry-renewal-and-reminders)) (depends on T067)
- [X] T074 [US2] Implement `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily): details of tokens that core deleted without an event, and old attempts. Test in `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php` (depends on T067)
- [X] T075 [P] [US2] Add `apps/service_accounts/lib/SetupChecks/BackgroundJobs.php`, which warns when background jobs run only by page views
- [X] T076 [P] [US2] Make `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` reusable: props for the "all access" wording and for the list of apps, which now comes only from the initial state in `../utils/accessLevel.ts`. Existing use and tests stay unchanged
- [X] T077 [US2] Build `apps/service_accounts/src/components/TokenList.vue`, `TokenIssueDialog.vue` and `TokenSecret.vue` with **Everything this account can reach** as first and default scope, the maximum lifetime (initial state from `apps/service_accounts/lib/Controller/PageController.php`), the warning about delivery permission (FR-035), renew, revoke, and disable or enable on `views/AccountPage.vue` (depends on T068, T076, T072)
- [X] T078 [US2] Add `tests/playwright/e2e/service_accounts/tokens.spec.ts`: issue, copy once, renew, revoke (depends on T077)
- [X] T079 [US2] Regenerate the OpenAPI files, run the automated checks, and walk through scenario 2 of `specs/001-service-accounts/quickstart.md`, including two web servers on one database for revocation

**Checkpoint**: Integrations can work with tokens that expire and can be cut off at once.

---

## Phase 5: User Story 3 - Pair a device with a code (Priority: P1)

**Goal**: An installer connects a device with server address, account name and a 6-digit code.

**Independent Test**: Create a code for two devices, pair two from the same address, confirm that the third is refused, and revoke each device on its own (quickstart scenario 3).

### Tests for User Story 3

- [X] T080 [P] [US3] Test `apps/service_accounts/tests/Service/PairingServiceTest.php`: all end states, replace keeps the settings, a second active code needs `replaceActive`, wrong tries are never reset, the stored data does not contain the code, and all failures look the same
- [X] T081 [P] [US3] Test on PostgreSQL with separate connections in `apps/service_accounts/tests/Service/PairingConcurrencyTest.php`: exactly N of many parallel devices succeed, the fifth parallel wrong try ends the code, two parallel creations leave one active code
- [X] T082 [P] [US3] Add `build/integration/service_accounts_features/pairing.feature`: same status, body and minimum time for each failure, 429 only for pairing while sign-in from that address still works, 50 devices with four typing errors
- [X] T083 [P] [US3] Add Vitest tests in `apps/service_accounts/src/components/PairingDialog.spec.ts`: scope and device limit, warning before replacing an active code, code shown once

### Implementation for User Story 3

- [X] T084 [US3] Add `apps/service_accounts/lib/Migration/Version1002Date20270106100000.php`, `apps/service_accounts/lib/Db/PairingCode.php` and `PairingCodeMapper.php` for data-model.md `svcacc_pairing_codes.id`, `svcacc_pairing_codes.uid`, `svcacc_pairing_codes.active_uid`, `svcacc_pairing_codes.code_hmac`, `svcacc_pairing_codes.state`, `svcacc_pairing_codes.scope`, `svcacc_pairing_codes.device_limit`, `svcacc_pairing_codes.paired`, `svcacc_pairing_codes.wrong_tries`, `svcacc_pairing_codes.created_by`, `svcacc_pairing_codes.created_at`, `svcacc_pairing_codes.expires_at`, `svcacc_pairing_codes.first_paired_at` and `svcacc_pairing_codes.ended_at`. The mapper holds the conditional updates of [R16](research.md#r16-code-storage-and-counting)
- [X] T085 [US3] Implement create, replace, cancel and pair in `apps/service_accounts/lib/Service/PairingService.php`, with the token created in the transaction that counts the device, and data-model.md `svcacc_tokens.device_name`, `svcacc_tokens.pairing_code_id` and `svcacc_tokens.can_deliver` set accordingly. Notify managers when a code is used up, and admins from the third time in 24 hours (depends on T084)
- [X] T086 [US3] Add `apps/service_accounts/lib/Controller/PairingController.php` with the management routes and the public `POST /pair` of `contracts/integration-api.md`: `AttemptLimiter` per address, fixed minimum duration, dummy HMAC, no brute-force attribute ([R17](research.md#r17-same-answer-and-same-time), [R18](research.md#r18-limit-per-source-address)) (depends on T085)
- [X] T087 [US3] Cancel active codes when the account is disabled or their creator loses access, in `apps/service_accounts/lib/Service/AccountService.php` and `ManagerService.php`, and extend `lib/Listener/UserDeletedListener.php` and `lib/BackgroundJob/CleanupJob.php` of the app (mark expired codes) (depends on T085)
- [X] T088 [US3] Build `apps/service_accounts/src/components/PairingDialog.vue`, `PairingStatus.vue` and a printable `PairingSheet.vue` with server address, account name, code, expiry, devices and scope (depends on T086)
- [X] T089 [US3] Add `tests/playwright/e2e/service_accounts/pairing.spec.ts`: create a code, pair through the API, see and revoke the device (depends on T088)
- [X] T090 [US3] Regenerate the OpenAPI files, run the automated checks on SQLite and PostgreSQL, and walk through scenario 3 of `specs/001-service-accounts/quickstart.md`
- [X] T091 [US3] Add `service_accounts` to `defaultEnabled` in `core/shipped.json` once T058, T079 and T090 pass

**Checkpoint**: Beta 1 scope is complete.

---

## Phase 6: User Story 4 - Give the account access to team folders (Priority: P2)

**Goal**: Managers add the account to their own groups and see what it can reach.

**Independent Test**: Add the account to one of your groups, reach a folder shared with it by token, and confirm that other groups are neither offered nor accepted (quickstart scenario 4).

### Tests for User Story 4

- [X] T092 [P] [US4] Test `apps/service_accounts/tests/Service/GroupAccessServiceTest.php`: own, administered, foreign, hidden, not shareable, administrative and externally managed groups, for managers, service-account admins and instance admins
- [X] T093 [P] [US4] Add `build/integration/service_accounts_features/groups.feature`: group routes for each role, a shared folder reachable over WebDAV after adding and gone after removal, adding through the provisioning API as instance admin

### Implementation for User Story 4

- [X] T094 [US4] Implement `apps/service_accounts/lib/Service/GroupAccessService.php`: candidates, add, remove, and direct shares with `canRemove`. Check the group before writing (FR-015, FR-016)
- [X] T095 [US4] Add `apps/service_accounts/lib/Controller/GroupController.php` with the routes under "Shares and groups" in `contracts/management-api.md` (depends on T094)
- [X] T096 [US4] Build `apps/service_accounts/src/components/AccessSection.vue` and `GroupPicker.vue` with `AccessSection.spec.ts`, including the note for externally managed groups (depends on T095)
- [X] T097 [US4] Regenerate the OpenAPI files, run the automated checks, and walk through scenario 4 of `specs/001-service-accounts/quickstart.md`

**Checkpoint**: Team folders reach the account without a ticket to IT.

---

## Phase 7: User Story 5 - Rotate tokens and deliver them automatically (Priority: P2)

**Goal**: Each token's secret is replaced every 30 days and delivered to a permitted receiver, without interruption when the receiver is down.

**Independent Test**: Approve a test receiver, set the URL, make a secret 30 days old, and confirm that the new one arrives and works. Repeat with the receiver offline and with unapproved destinations (quickstart scenario 5).

### Tests for User Story 5

- [X] T098 [P] [US5] Test the pending secret in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`: both secrets work, first use or confirmation ends the old one, discard ends the new one, revocation and expiry end both, self-rotation discards the pending one
- [X] T099 [P] [US5] Test on PostgreSQL with separate connections in `tests/lib/Authentication/Token/PendingSecretConcurrencyTest.php`: first use against discard, revoke against promote, self-rotation against first use, each with exactly one result
- [X] T100 [P] [US5] Test `apps/service_accounts/tests/Delivery/DestinationPolicyTest.php` with a table of addresses covering [R19](research.md#r19-checking-the-address-actually-contacted): IPv4-mapped IPv6, NAT64, decimal notation, several records with one bad, own host names, metadata addresses even when approved
- [X] T101 [P] [US5] Test `apps/service_accounts/tests/Delivery/DeliveryClientTest.php` and `DeliveryLoggerTest.php`: address changed after saving, each redirect status, the fourth redirect, credentials not sent to another host, total time limit, secrets removed from response and address also as Base64
- [X] T102 [P] [US5] Test `apps/service_accounts/tests/Service/RotationServiceTest.php` and `apps/service_accounts/tests/BackgroundJob/DeliveryJobTest.php`: which tokens are due, retry times, same secret and delivery ID on retry, giving up after 24 hours, one failure per account and run, two workers send once, and stopping on revoke, disable, URL change, withdrawn approval and switched-off delivery
- [X] T103 [P] [US5] Add `build/integration/service_accounts_features/delivery.feature` with a small receiver in `build/integration/features/bootstrap/`: delivery routes for each role, `/self/delivery` with and without delivery permission, refused destinations, a payload as in `contracts/delivery-webhook.md`

### Implementation for User Story 5: core

- [X] T104 [US5] Add `core/Migrations/Version36000Date20270118100000.php` (raise `version.php`) and `lib/private/Authentication/Token/PendingSecret.php` and `PendingSecretMapper.php` for data-model.md `authtoken_pending.token_id`, `authtoken_pending.token`, `authtoken_pending.private_key`, `authtoken_pending.public_key` and `authtoken_pending.created_at`
- [X] T105 [US5] Add `addPendingSecret`, `confirmPendingSecret` and `discardPendingSecret` to `lib/private/Authentication/Token/IServiceTokenProvider.php` and `PublicKeyTokenProvider.php`, look up pending hashes in `getToken()` and promote them in one transaction, and delete the pending row on revocation and self-rotation ([R5](research.md#r5-automatic-rotation-without-the-current-secret-and-two-valid-secrets)) (depends on T104)
- [X] T106 [US5] Remove pending rows without a token in `invalidateOldTokens()`, which `lib/private/Authentication/Token/TokenCleanupJob.php` calls, with a test in `tests/lib/Authentication/Token/ServiceTokenTest.php` (depends on T104)

### Implementation for User Story 5: app

- [X] T107 [US5] Add `apps/service_accounts/lib/Migration/Version1003Date20270118110000.php` with the four tables `svcacc_destinations`, `svcacc_delivery`, `svcacc_rotations` and `svcacc_delivery_log`
- [X] T108 [P] [US5] Add `Destination.php`, `DestinationMapper.php`, `DeliverySetting.php` and `DeliverySettingMapper.php` in `apps/service_accounts/lib/Db/` for data-model.md `svcacc_destinations.id`, `svcacc_destinations.host`, `svcacc_destinations.port`, `svcacc_destinations.allow_http`, `svcacc_destinations.approved_by`, `svcacc_destinations.approved_at`, `svcacc_delivery.uid`, `svcacc_delivery.url`, `svcacc_delivery.set_by_token_id`, `svcacc_delivery.set_by_user` and `svcacc_delivery.set_at` (depends on T107)
- [X] T109 [P] [US5] Add `Rotation.php` and `RotationMapper.php` in `apps/service_accounts/lib/Db/` for data-model.md `svcacc_rotations.token_id`, `svcacc_rotations.uid`, `svcacc_rotations.delivery_id`, `svcacc_rotations.secret`, `svcacc_rotations.attempts`, `svcacc_rotations.started_at`, `svcacc_rotations.next_attempt_at`, `svcacc_rotations.give_up_at` and `svcacc_rotations.claimed_until`, with claiming by conditional update (depends on T107)
- [X] T110 [P] [US5] Add `DeliveryLogEntry.php` and `DeliveryLogMapper.php` in `apps/service_accounts/lib/Db/` for data-model.md `svcacc_delivery_log.id`, `svcacc_delivery_log.uid`, `svcacc_delivery_log.token_id`, `svcacc_delivery_log.delivery_id`, `svcacc_delivery_log.is_test`, `svcacc_delivery_log.created_at`, `svcacc_delivery_log.destination`, `svcacc_delivery_log.result`, `svcacc_delivery_log.http_status`, `svcacc_delivery_log.duration_ms` and `svcacc_delivery_log.response` (depends on T107)
- [X] T111 [US5] Implement `apps/service_accounts/lib/Delivery/DestinationPolicy.php` with the table of [R19](research.md#r19-checking-the-address-actually-contacted), reusing `OC\Net\IpAddressClassifier`. Classify every resolved address (depends on T108)
- [X] T112 [US5] Implement `apps/service_accounts/lib/Delivery/DeliveryClient.php`: one hop at a time, connected to the checked address with `CURLOPT_CONNECT_TO`, redirects by hand. First verify the proxy behaviour of `CONNECT_TO` with the supported curl versions. If it cannot be made safe, delivery must fail, not go out unchecked (depends on T111)
- [X] T113 [US5] Implement `apps/service_accounts/lib/Delivery/DeliveryLogger.php` ([R21](research.md#r21-what-is-stored-and-logged)), never logging HTTP client exceptions as they are (depends on T110)
- [X] T114 [US5] Implement start, confirm, discard, give up and retry in `apps/service_accounts/lib/Service/RotationService.php`. It is the only caller of the pending-secret methods and keeps data-model.md `svcacc_tokens.secret_changed_at` and `svcacc_tokens.next_rotation_at` as under "Token secret" there (depends on T105, T109, T112, T113)
- [X] T115 [US5] Implement `apps/service_accounts/lib/BackgroundJob/DeliveryJob.php` (every 5 minutes) with the schedule of [R20](research.md#r20-scheduling) (depends on T114)
- [X] T116 [US5] Implement `apps/service_accounts/lib/Service/DeliveryService.php` (set, change, remove, preview of rotated tokens, test with sample data, notify all managers) and `DestinationService.php` (approve, withdraw with its consequences) (depends on T114)
- [X] T117 [US5] Add `apps/service_accounts/lib/Controller/DeliveryController.php` and `DestinationController.php` with the routes and errors of `contracts/management-api.md`, and the `/self/delivery` routes in `SelfController.php` as in `contracts/integration-api.md` (depends on T116)
- [X] T118 [US5] Stop pending rotations on revocation, disabling and deletion, and delete log entries after 30 days, in `apps/service_accounts/lib/Listener/{TokenInvalidatedListener,ServiceTokenRotatedListener,UserStateListener,UserDeletedListener}.php` and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (depends on T114)
- [X] T119 [US5] Build `apps/service_accounts/src/components/DeliverySection.vue`, `DeliveryUrlDialog.vue` (lists the tokens that will be rotated before saving) and `DeliveryLog.vue` (responses as plain text only), with Vitest tests next to them, and "awaits delivery" in `TokenList.vue` (depends on T117)
- [X] T120 [US5] Add approved destinations to `apps/service_accounts/src/AdminSettings.vue`, with the warning for unencrypted delivery and read-only for service-account admins (depends on T117)
- [X] T121 [US5] Regenerate the OpenAPI files, run the automated checks on SQLite and PostgreSQL, and walk through scenario 5 of `specs/001-service-accounts/quickstart.md`

**Checkpoint**: Secrets rotate without anyone touching a device.

---

## Phase 8: User Story 6 - Scan to me (Priority: P2)

**Goal**: A person scans at a shared device into their own Scans folder and can reprint from the current visit, without exposing anything else.

**Independent Test**: Switch it on, deliver a file, find it in the Scans folder, reprint it, and confirm that no other file of that person can be listed, previewed or downloaded (quickstart scenario 6).

### Tests for User Story 6

- [X] T122 [P] [US6] Test `apps/service_accounts/tests/Service/VisitServiceTest.php`: end after 15 minutes, by the device, by a new visit of the token and by a badge change, other token, other person, at most 5 scans, moved, changed and deleted files
- [X] T123 [P] [US6] Test `apps/service_accounts/tests/Service/RecipientResolverTest.php`: username, badge number, ambiguous, outside the groups, disabled, never signed in, service account and an empty group list all give one answer, and lookups are limited per token
- [X] T124 [P] [US6] Test `apps/service_accounts/tests/Service/ScanServiceTest.php` and `ScansFolderServiceTest.php`: path in the file name, existing name, two parallel scans with one name, quota, no leftover after failure, folder renamed, received, external, missing or taken by a file
- [X] T125 [P] [US6] Test `apps/service_accounts/tests/Service/BadgeServiceTest.php`: uniqueness ignoring case and spaces, `badge_taken` without a name, only instance and *Users* admins may set, the person may remove
- [X] T126 [P] [US6] Add `build/integration/service_accounts_features/scan.feature`: every scan route with another token, visit, person and scan ID, missing file scopes, Scan to me switched off in between, identical `recipient_unknown` answers, and badge routes for each role

### Implementation for User Story 6: scanning (slice 9)

- [X] T127 [US6] Add `apps/service_accounts/lib/Migration/Version1004Date20270121100000.php` and `Visit.php`, `VisitMapper.php`, `VisitScan.php` and `VisitScanMapper.php` in `apps/service_accounts/lib/Db/` for data-model.md `svcacc_visits.id`, `svcacc_visits.token_id`, `svcacc_visits.uid`, `svcacc_visits.recipient`, `svcacc_visits.started_at`, `svcacc_visits.last_delivery_at`, `svcacc_visits.ended_at`, `svcacc_visit_scans.id`, `svcacc_visit_scans.visit_id`, `svcacc_visit_scans.file_id`, `svcacc_visit_scans.etag`, `svcacc_visit_scans.name`, `svcacc_visit_scans.mimetype`, `svcacc_visit_scans.size` and `svcacc_visit_scans.created_at`
- [X] T128 [US6] Implement `apps/service_accounts/lib/Service/VisitService.php` ([R22](research.md#r22-visits)) (depends on T127)
- [X] T129 [P] [US6] Implement `apps/service_accounts/lib/Service/ScansFolderService.php` with data-model.md `User config.service_accounts/scans_folder_id`, and the fallback and notification of [R23](research.md#r23-storing-the-scan)
- [X] T130 [P] [US6] Implement `apps/service_accounts/lib/Service/RecipientResolver.php` for usernames, with data-model.md `svcacc_accounts.scan_groups` and `AttemptLimiter`. Badge numbers follow in T137
- [X] T131 [US6] Implement `apps/service_accounts/lib/Service/ScanService.php`: lock, free name, clean-up, activity for the recipient ([R23](research.md#r23-storing-the-scan)) (depends on T128, T129, T130)
- [X] T132 [US6] Add `apps/service_accounts/lib/Controller/ScanController.php` with all routes of `contracts/scan-api.md` for devices, checking both file scopes, account, switch and recipient on every request (depends on T131)
- [X] T133 [US6] Add `PUT /accounts/{uid}/scan` to `apps/service_accounts/lib/Controller/AccountController.php` and `Service/AccountService.php` with data-model.md `svcacc_accounts.scan_enabled` and `svcacc_accounts.scan_groups`, refused with per-user encryption keys, plus the setup check `apps/service_accounts/lib/SetupChecks/PerUserEncryption.php`
- [X] T134 [US6] Add `apps/service_accounts/lib/Controller/ScansFolderController.php`, and the Scans folder choice in Files settings with `apps/service_accounts/src/files-settings.ts` and `components/ScansFolderSetting.vue` through `OCA.Files.Settings.register`, including the note for shared folders. Load it with `apps/service_accounts/lib/Listener/LoadAdditionalScriptsListener.php` and an entry in `vite.config.ts` (depends on T129)
- [X] T135 [US6] Build `apps/service_accounts/src/components/ScanSection.vue` with `ScanSection.spec.ts`: switch, recipient groups, reason when not available (depends on T133)
- [X] T136 [US6] End visits on disabling and token removal and delete them one day after their end, in `apps/service_accounts/lib/Listener/{UserStateListener,TokenInvalidatedListener,UserDeletedListener}.php` and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (depends on T128)

### Implementation for User Story 6: badge number (slice 10)

- [X] T137 [US6] Add `apps/service_accounts/lib/Migration/Version1005Date20270125100000.php`, `Badge.php` and `BadgeMapper.php` in `lib/Db/` and `lib/Service/BadgeService.php` of the app for data-model.md `svcacc_badges.uid`, `svcacc_badges.number`, `svcacc_badges.number_normalized`, `svcacc_badges.updated_by` and `svcacc_badges.updated_at`, and use it in `RecipientResolver.php`. A change ends the person's open visits, and deleting the person removes the number (depends on T130, T128)
- [X] T138 [US6] Add `apps/service_accounts/lib/Controller/BadgeController.php` with the badge routes of `contracts/scan-api.md` (depends on T137)
- [X] T139 [US6] Show the number to its owner with *Remove* in `apps/settings/src/sections/profile-contact/components/BadgeNumberSection.vue`, and let admins edit it in `apps/settings/src/sections/account-management/components/Users/EditUserDialog.vue`, both only while the app is enabled, with Vitest tests next to them (depends on T138)
- [X] T140 [US6] Add `tests/playwright/e2e/service_accounts/scan.spec.ts`: choose a folder, deliver through the API, see the file and its Activity entry (depends on T132, T134)
- [X] T141 [US6] Regenerate the OpenAPI files, run the automated checks, and walk through scenario 6 of `specs/001-service-accounts/quickstart.md`

**Checkpoint**: Beta 2 scope is complete together with User Story 5.

---

## Phase 9: User Story 7 - Convert an existing shared account (Priority: P2)

**Goal**: An instance admin turns a shared account into a service account in place, and devices keep working.

**Independent Test**: Convert an account with files, shares, app passwords and an open session. Devices still work, interactive access has ended, and each remaining credential is listed with an expiry (quickstart scenario 7).

### Tests for User Story 7

- [X] T142 [P] [US7] Test `convertTokens()` in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` and `convert()` in `tests/lib/User/ServiceAccountManagerTest.php`: IDs, secrets and login names stay, an earlier expiry is kept, sessions, one-time tokens and invalid app passwords are gone, a pending remote wipe stays
- [X] T143 [P] [US7] Test `apps/service_accounts/tests/Service/ConversionServiceTest.php`: each refusal reason, and an error forced at each step leaves everything unchanged
- [X] T144 [P] [US7] Test the conversion listeners in `apps/oauth2/tests/Listener/ServiceAccountConversionListenerTest.php` and `apps/webhook_listeners/tests/Listener/ServiceAccountConversionListenerTest.php`: their tokens for the account are removed, others stay
- [X] T145 [P] [US7] Add `build/integration/service_accounts_features/conversion.feature`: conversion through API and `occ` with the same result, refusals for each role and kind of account, app password works and old password and session do not

### Implementation for User Story 7

- [X] T146 [US7] Add `lib/private/Authentication/Events/ServiceAccountConversionEvent.php`, and the listeners `apps/oauth2/lib/Listener/ServiceAccountConversionListener.php` (with a new `apps/oauth2/lib/AppInfo/Application.php`, because the app has none) and `apps/webhook_listeners/lib/Listener/ServiceAccountConversionListener.php`, which revoke the credentials these apps created
- [X] T147 [US7] Add `convertTokens()` to `lib/private/Authentication/Token/IServiceTokenProvider.php` and `PublicKeyTokenProvider.php`. The result must meet data-model.md `authtoken.type`, `authtoken.expires`, `authtoken.password` and `authtoken.password_hash`
- [X] T148 [US7] Implement `convert()` in `lib/private/User/ServiceAccountManager.php` in the order of [R26](research.md#r26-conversion): remove password, stored login credentials, WebAuthn keys, second factors, remembered logins and reset tokens, then set data-model.md `users.account_type` (depends on T146, T147)
- [X] T149 [US7] Implement checks, preview and conversion in one transaction in `apps/service_accounts/lib/Service/ConversionService.php`, with events and notifications after commit. For carried-over tokens set data-model.md `svcacc_tokens.origin`, `svcacc_tokens.next_rotation_at` and `svcacc_tokens.lifetime` (the current maximum, so that they can be renewed like others), and `svcacc_accounts.origin` (depends on T148)
- [X] T150 [US7] Add `apps/service_accounts/lib/Controller/ConversionController.php` with `POST /conversions` and `GET /conversions/{uid}/preview` (depends on T149)
- [X] T151 [US7] Add `apps/service_accounts/lib/Command/Convert.php` with the options and exit codes of `contracts/internal.md`, and `apps/service_accounts/tests/Command/ConvertTest.php` (depends on T149)
- [X] T152 [US7] Add *Convert* to the Accounts list with `apps/service_accounts/src/users-list.ts` (`OCA.Settings.UserList.registerAction`, entry in `vite.config.ts`, loaded by a listener) and `components/ConvertDialog.vue` with `ConvertDialog.spec.ts`: managers, consent to file access, number of tokens, warning about external storages that use the saved password (depends on T150)
- [X] T153 [US7] Regenerate the OpenAPI files, run the automated checks, and walk through scenario 7 of `specs/001-service-accounts/quickstart.md`

**Checkpoint**: Existing shared accounts can move over without a visit to each device.

---

## Phase 10: User Story 8 - Govern, hand over and retire accounts (Priority: P3)

**Goal**: Admins set policies, find accounts without a manager, reassign and delete them, and auditors can follow what happened.

**Independent Test**: Change each policy and observe its effect, delete the only manager and check the alert, then delete the account and confirm that its credentials and data are gone (quickstart scenario 8).

### Tests for User Story 8

- [X] T154 [P] [US8] Test `apps/service_accounts/tests/Service/PolicyServiceTest.php` and `capExpiry()` in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`: ranges, preview matches the result, no expiry later than the new maximum and none extended, an empty group list lets nobody qualify
- [X] T155 [P] [US8] Test `apps/service_accounts/tests/Service/ManagerReconcilerTest.php`: manager deleted, disabled, out of the policy, managing group empty or deleted, codes cancelled, admins notified once per unmanaged period and again in a later one
- [X] T156 [P] [US8] Add `build/integration/service_accounts_features/governance.feature`: policy, destination, deletion and metrics routes for each role, no rows left after deletion, feature or app switched off refuses tokens and still allows no sign-in

### Implementation for User Story 8

- [X] T157 [US8] Add `capExpiry()` to `lib/private/Authentication/Token/IServiceTokenProvider.php` and `PublicKeyTokenProvider.php`, changing only service tokens and only downwards (data-model.md `authtoken.expires`)
- [X] T158 [US8] Implement `apps/service_accounts/lib/Service/ManagerReconciler.php` with data-model.md `svcacc_accounts.unmanaged_since` ([R15](research.md#r15-managers)), and call it from `ManagerService.php`, from listeners for user, group and membership changes in `apps/service_accounts/lib/Listener/`, and daily from `lib/BackgroundJob/CleanupJob.php` of the app
- [X] T159 [US8] Return `tokensToReplace` from `PUT /accounts/{uid}/managers` in `apps/service_accounts/lib/Controller/AccountController.php`, and show these tokens to the remaining managers in `src/components/TokenList.vue` of the app (depends on T158)
- [X] T160 [US8] Implement preview and change in `apps/service_accounts/lib/Service/PolicyService.php` and `apps/service_accounts/lib/Controller/PolicyController.php` with data-model.md `App config.accounts_enabled`, `App config.max_token_lifetime_days`, `App config.manager_policy`, `App config.manager_groups` and `App config.delivery_enabled`. Switching off delivery discards pending secrets. Deleted groups leave the list in `lib/Listener/GroupDeletedListener.php` (depends on T157, T158)
- [X] T161 [US8] Add `DELETE /accounts/{uid}` to `apps/service_accounts/lib/Controller/AccountController.php` and `Service/AccountService.php`, and test in `apps/service_accounts/tests/Listener/UserDeletedListenerTest.php` that no row with the account remains in any `svcacc_*` table, `authtoken` or `authtoken_pending`
- [X] T162 [US8] Add `apps/service_accounts/lib/Migration/Version1006Date20270208100000.php`, `lib/Db/CounterMapper.php`, `lib/Service/MetricsService.php` and `lib/Controller/MetricsController.php` of the app for data-model.md `svcacc_counters.name` and `svcacc_counters.value`. Count all items of FR-071 atomically, with a test in `apps/service_accounts/tests/Service/MetricsServiceTest.php`
- [X] T163 [US8] Complete `apps/service_accounts/src/AdminSettings.vue` with policies (preview before saving, read-only for service-account admins) and metrics, and add the unmanaged mark and filter to `views/AccountList.vue` and *Delete* to `views/AccountPage.vue`, with `AdminSettings.spec.ts` (depends on T160, T161, T162)
- [X] T164 [US8] Regenerate the OpenAPI files, run the automated checks, and walk through scenario 8 of `specs/001-service-accounts/quickstart.md`

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T165 [P] Compare every route in `apps/service_accounts/openapi.json` with the features in `build/integration/service_accounts_features/`, and add missing checks for each role, for another account's object ID and for a service token as caller (FR-004, SC-007, SC-008)
- [X] T166 [P] Add `build/integration/service_accounts_features/secrets.feature`: issue, pair, rotate, deliver and scan, then search database, `nextcloud.log`, `audit.log`, activity, notifications and emails for each secret, code and entered badge number (FR-070)
- [X] T167 [P] Check in `apps/service_accounts/tests/Service/EventPublisherTest.php` that every operation under "Audit operations" and every row under "Activity and notifications" in `contracts/internal.md` is published by the code
- [ ] T168 Write the administrator, installer and integrator documentation (FR-072) in a checkout of the separate repository `nextcloud/documentation`, covering the points under "Delivery order" in `specs/001-service-accounts/plan.md` and the upgrade note about `generateToken()`. Without such a checkout, leave this unchecked and report it
- [X] T169 Run the timing checks of `specs/001-service-accounts/quickstart.md` (SC-010, SC-011), and confirm that requests of ordinary users need no additional query
- [X] T170 [P] Check the pages in `apps/service_accounts/src/` with keyboard, screen reader labels, dark theme and narrow width, and that all texts are translatable
- [X] T171 Run all automated checks and all scenarios of `specs/001-service-accounts/quickstart.md` from a fresh installation and from an upgraded one, and report results and anything that could not be run
- [X] T172 Run a security review of all changed files, mainly `lib/private/User/Session.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php`, `apps/service_accounts/lib/Delivery/` and `apps/service_accounts/lib/Service/ScanService.php`. Give findings to the contributor, not to a public issue

---

## Dependencies & Execution Order

### Story order

```text
Setup ─ Foundational ─ US1 ─ US2 ─┬─ US3 ───────────── Beta 1
                                  ├─ US4
                                  ├─ US5 ─┐
                                  ├─ US6 ─┴─────────── Beta 2
                                  ├─ US7
                                  └─ US8 (after US3, US5, US6 and US7)
```

- **US1** needs only the foundational phase.
- **US2** needs US1, because a token belongs to an account.
- **US3 to US7** each need US2 and are independent of each other. Where two of them touch the same listener, `CleanupJob`, `AccountPage.vue` or `vite.config.ts`, the second one to merge adds its part.
- **US8** completes earlier parts. T158 needs T085 (cancel codes), T160 needs T114 (discard pending secrets), and T162 needs US3, US5, US6 and US7 for all counts. Policies can be built earlier without the delivery part.
- A phase is finished with its last check task (T058, T079 and so on).

### Pull requests

One pull request per slice of [plan.md](plan.md#delivery-order). A single one would be far too large.

| Slice | Tasks |
|---|---|
| 1 | T006 to T020 |
| 2 | T021 to T026 |
| 3 | T003 to T005, T027 to T041, US1 except slice 6 |
| 4 | US2 |
| 5 | US3 |
| 6 | T044, T045, T051 to T054. Merge together with slice 3 |
| 7 | T098, T099, T104 to T106 |
| 8 | Rest of US5 |
| 9 | US6 except slice 10 |
| 10 | T125, T137 to T139 |
| 11 | US4 |
| 12 | US7 |
| 13 | US8, Phase 11 |

The plan has policies in slice 3. They are in US8 here, and the defaults apply until then. To offer them in Beta 1, build T157, T158 and T160 right after US3, without the delivery switch.

### Parallel opportunities

- The test tasks at the start of each phase can be written together. T021 and T022 are the exception, because they change the same files as T007.
- After T013, the guards T017, T019 and T020 are independent. After T030, so are T031, T032 and T036.
- After US2, five people can work on US3 to US7 at the same time.

---

## Parallel Examples

```text
Foundational  T017 password reset  |  T019 middleware  |  T020 group guards
US1           T051 provisioning API  |  T052 sharing search  |  T047 managers
US2           T066 GrantableApps  |  T076 access picker  |  T075 setup check
US3           T080 service tests  |  T081 parallel tests  |  T082 Behat  |  T083 Vitest
US4           T092 service tests  |  T093 Behat
US5           T108 destinations  |  T109 rotations  |  T110 log   (after T107)
US6           T129 Scans folder  |  T130 recipients  |  T128 visits   (after T127)
US7           T146 events and listeners  |  T147 token conversion
US8           T154 policy tests  |  T155 reconciler tests  |  T156 Behat
```

---

## Implementation Strategy

1. **MVP**: Phases 1 to 3. Accounts exist, are owned and are closed to sign-in. This can be demonstrated, but it is useful to customers only with US2.
2. **Beta 1** (14 January 2027): add US2 and US3, then T091. US4 if there is time.
3. **Beta 2** (4 February 2027): US5 and US6. Confirm D1 and D3 of the spec first, because they shape rotation.
4. **Feature freeze** (18 February 2027): US4, US7, US8 and Phase 11.

Stop at each checkpoint, run the story's quickstart scenario, and only then continue. If time is short, move the sharing-search part of US1 (T052, T054) or the printable sheet in T088, not guards or tests.

## Decisions made while generating these tasks

| Decision | Reason |
|---|---|
| Login and password guards are foundational, not part of US1 | No service account may exist before they do, and all stories rely on them |
| Disabling in the Accounts list or with `occ` counts as done by an instance admin (T072) | Only instance admins can use these routes (R9), so a manager must not be able to undo it |
| Carried-over tokens get the current maximum as `lifetime` (T149) | The design gives no value, and renewal needs one |
| The app is on by default only after US3 (T091) | The plan enables it with the last slice needed for Beta 1 |
| Metrics start counting when US8 ships | Earlier beta use is not counted. Build T162 earlier if beta numbers are needed |
| Scans are written directly under their final name (T131) | See the change noted at [R23](research.md#r23-storing-the-scan) |
| The receiver of `delivery.feature` is unreachable, and the payload is tested in PHPUnit (T103) | The test server refuses its own addresses, as it should, so Behat cannot receive a delivery there |
| A pairing code is refused as soon as its creator has lost access, not only after an event (T085) | Finding of the security review (T172): some changes, such as a withdrawn delegation, have no event |
| The parallel limit for wrong pairing tries per address can be exceeded by simultaneous requests (T086) | Counting before the attempt would refuse 50 devices that are paired at once. The limit of 5 wrong tries per code always holds |
