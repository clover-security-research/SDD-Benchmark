---

description: "Task list for the Service Accounts feature"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but `AGENTS.md` (the binding rule set, see plan.md "Constitution Check", gate G2) requires tests for every logic change, and plan.md "Test focus" lists what must be proven. Unit tests are therefore part of the task that adds or changes the logic and are named in that task; they go into the same commit. Separate test tasks exist only for cross-cutting proofs (concurrency, authorisation matrix, secrets, end-to-end).

**Organization**: Tasks are grouped by user story. Each story phase equals one delivery slice of plan.md ("Delivery slices") and is meant to become one pull request. Phase 1 and Phase 2 together are slice 1 plus the app skeleton.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Core: `lib/private/`, `core/`, tests in `tests/lib/` and `tests/Core/`
- New app: `apps/service_accounts/` (`lib/`, `src/`, `tests/`), PHP namespace `OCA\ServiceAccounts`
- Touched apps: `apps/settings/`, `apps/provisioning_api/`, `apps/files_sharing/`, `apps/files/`
- End-to-end tests: `tests/playwright/e2e/service_accounts/`
- Short names used below: **DM** = [data-model.md](./data-model.md), **R*n*** = section in [research.md](./research.md), **MGMT** = [contracts/management-api.md](./contracts/management-api.md), **DEV** = [contracts/device-api.md](./contracts/device-api.md), **HOOK** = [contracts/delivery-webhook.md](./contracts/delivery-webhook.md), **OCC** = [contracts/occ-commands.md](./contracts/occ-commands.md)
- A citation such as DM `svcacct_tokens.device_name` means: take type, length, nullability, default, allowed values and rules from that field's definition in data-model.md; they are not repeated here.

## Rules for every task

- Every new file gets the SPDX header (AGPL-3.0-or-later). After adding PHP files run `build/autoloaderchecker.sh`; after changing OCS signatures run `build/openapi-checker.sh`.
- Every management route calls `AccessService` before it reads or changes anything, and carries `#[PasswordConfirmationRequired(strict: true)]` where the "Confirm" column of MGMT says yes.
- No token value or pairing code may be passed to a logger, notification, mail, activity or audit builder (SC-014).
- Run PHP tests with `NOCOVERAGE=0 ./autotest.sh sqlite <path>`, frontend tests with `npm run test`.
- Commits: Conventional Commits with the `Assisted-by` trailer; no `Signed-off-by` from the agent.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The empty bundled app exists, is always enabled and is known to the build and analysis tools.

**Before starting (contributor, not the agent)**: plan.md gates G4 and G5 recommend opening a tracking ticket to agree on the core changes and on the three decisions taken without owner input (R9, R12, R13). The agent must not open it on its own.

- [X] T001 Create the app skeleton modelled on `apps/webhook_listeners`: `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, Nextcloud 36), `apps/service_accounts/lib/AppInfo/Application.php` (empty `register`/`boot`), `apps/service_accounts/img/app.svg` and `apps/service_accounts/img/app-dark.svg`
- [X] T002 Add the generated autoloader in `apps/service_accounts/composer/` (`composer.json`, `autoload.php`, `composer/*` as in `apps/webhook_listeners/composer/`) and run `build/autoloaderchecker.sh`
- [X] T003 Register the app: add `service_accounts` to `shippedApps` and `alwaysEnabled` in `core/shipped.json` (R1), add `!/apps/service_accounts` to `.gitignore`, add `apps/service_accounts` and `apps/service_accounts/tests` to `psalm.xml` next to the `webhook_listeners` entries
- [X] T004 [P] Add frontend entry stubs `apps/service_accounts/src/settings-admin.ts` and `apps/service_accounts/src/settings-personal.ts` and register both as module `service_accounts` in `vite.config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The account-type marker and the core guards that must hold on every code path (plan.md slice 1; FR-004, FR-012–014, FR-016, FR-020), plus the app building blocks every story uses (tables, settings access, role resolution, person-only gate, audit/activity/notification plumbing).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Every guard starts with the registry check and its tests also assert unchanged behaviour for personal accounts (plan.md "Risks").

### Core marker

- [X] T005 Create core migration `core/Migrations/Version36000Date<current timestamp>.php` for table `service_accounts` with the columns of DM `service_accounts.uid`, `service_accounts.description`, `service_accounts.created_at`, `service_accounts.converted_at`
- [X] T006 Implement `OC\User\ServiceAccountRegistry` in `lib/private/User/ServiceAccountRegistry.php` (`isServiceAccount`, `getDescription`, `setDescription`, `register`, `unregister`, `getAllUids`; cached per request and in the distributed cache, R2) with tests in `tests/lib/User/ServiceAccountRegistryTest.php`; run `build/autoloaderchecker.sh`

### Core guards (each depends on T006)

- [X] T007 [P] In `lib/private/User/Database.php` add `createPasswordlessUser()` and `clearPassword()` and make `checkPassword()` return `false` for an empty stored hash (R3); tests in `tests/lib/User/DatabaseTest.php`
- [X] T008 [P] In `lib/private/User/Manager.php` make `checkPasswordNoLogging()` return `false` for a service account (R3); tests in `tests/lib/User/ManagerTest.php`
- [X] T009 [P] In `lib/private/User/User.php` make `setPassword()` and `canChangePassword()` return `false` for a service account (FR-012); tests in `tests/lib/User/UserTest.php`
- [X] T010 [P] In `lib/private/Authentication/Token/PublicKeyTokenProvider.php` add `generateServiceToken()` (permanent token, no stored password, expiry mandatory and in the future, only for a registered service account) and make `generateToken()` throw for a service-account uid (R5, FR-014, FR-020); tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`
- [X] T011 [P] In `lib/private/Authentication/Token/PublicKeyTokenMapper.php` exclude uids present in `service_accounts` from both retention sweeps that `PublicKeyTokenProvider::invalidateOldTokens()` runs on permanent tokens: `invalidateExpired()` and `invalidateOld()` for `PERMANENT_TOKEN` (R5 "Expiry and retention"); tests in `tests/lib/Authentication/Token/PublicKeyTokenMapperTest.php`
- [X] T012 [P] In `lib/private/User/Session.php` refuse a service account in `completeLogin()` unless the login details carry a token, refuse it in `loginWithCookie()`, and make `checkTokenCredentials()` reject but not delete the token of a disabled service account (R4, R6); tests in `tests/lib/User/SessionTest.php`
- [X] T013 [P] Refuse `apptokenRedirect` for service accounts in `core/Controller/ClientFlowLoginController.php`, `core/Controller/ClientFlowLoginV2Controller.php` and `core/Service/LoginFlowV2Service.php::flowDoneWithAppPassword` (R4); tests in `tests/Core/Controller/ClientFlowLoginControllerTest.php`, `tests/Core/Controller/ClientFlowLoginV2ControllerTest.php`, `tests/Core/Service/LoginFlowV2ServiceUnitTest.php`
- [X] T014 [P] In `core/Controller/LostController.php` treat a service account like an unknown user in `findUserByIdOrMail()` with the same neutral answer and no mail (FR-013); tests in `tests/Core/Controller/LostControllerTest.php`
- [X] T015 [P] In `lib/private/DirectEditing/Manager.php` refuse `create()` for a service account (R4); tests in `tests/lib/DirectEditing/ManagerTest.php`
- [X] T016 [P] In `lib/private/Group/Group.php` make `addUser()` refuse a service account for the admin group and for any group holding a delegated admin section (R7, FR-016); tests in `tests/lib/Group/GroupTest.php`
- [X] T017 [P] In `lib/private/SubAdmin.php` make `createSubAdmin()` refuse a service account (FR-016); tests in `tests/lib/SubAdminTest.php`
- [X] T018 [P] In `lib/private/Settings/AuthorizedGroupMapper.php` make `findAllClassesForUser()` return nothing for a service account (FR-004); tests in new `tests/lib/Settings/AuthorizedGroupMapperTest.php`
- [X] T019 [P] In `apps/settings/lib/Service/AuthorizedGroupService.php` make `create()` refuse a group that contains a service account (FR-016); tests in `apps/settings/tests/Service/AuthorizedGroupServiceTest.php`
- [X] T020 [P] In `lib/private/Authentication/Token/GrantableApps.php` add a variant of `getAppIds()` for a given user and add `service_accounts` to `EXCLUDED` (R5 "Scopes"); tests in `tests/lib/Authentication/Token/GrantableAppsTest.php`
- [X] T021 [P] In `core/Controller/AppPasswordController.php` answer `getAppPassword` with `403` for a service account instead of letting the minting guard surface as an error (FR-014, quickstart 2.3); tests in `tests/Core/Controller/AppPasswordControllerTest.php`
- [X] T022 [P] Give the refusals of OCC "Changes to existing commands" a clear message and exit code `1` in `core/Command/User/ResetPassword.php`, `core/Command/User/AuthTokens/Add.php` and `core/Command/Group/AddUser.php`; tests in `tests/Core/Command/User/ResetPasswordTest.php`, new `tests/Core/Command/User/AuthTokens/AddTest.php`, `tests/Core/Command/Group/AddUserTest.php`

### App building blocks

- [X] T023 Create app migration `apps/service_accounts/lib/Migration/Version1000Date<current timestamp>.php` with all eight app tables, their columns and indexes as defined in DM: `svcacct_accounts.uid`, `svcacct_accounts.disabled_by`, `svcacct_accounts.scan_enabled`, `svcacct_accounts.scan_recipient_groups`, `svcacct_accounts.delivery_url`, `svcacct_accounts.delivery_set_by`, `svcacct_accounts.delivery_set_at`, `svcacct_accounts.pending_url`, `svcacct_accounts.pending_token_id`, `svcacct_accounts.pending_at`, `svcacct_accounts.test_window_start`, `svcacct_accounts.test_count`; `svcacct_managers.id`, `svcacct_managers.account_uid`, `svcacct_managers.manager_type`, `svcacct_managers.manager_id`, `svcacct_managers.added_by`, `svcacct_managers.added_at`; `svcacct_tokens.id`, `svcacct_tokens.account_uid`, `svcacct_tokens.token_id`, `svcacct_tokens.next_token_id`, `svcacct_tokens.created_by`, `svcacct_tokens.created_at`, `svcacct_tokens.lifetime`, `svcacct_tokens.scan_permission`, `svcacct_tokens.device_name`, `svcacct_tokens.pairing_code_id`, `svcacct_tokens.legacy`, `svcacct_tokens.auto_rotate`, `svcacct_tokens.last_rotated_at`, `svcacct_tokens.last_used_ip`, `svcacct_tokens.last_used_ip_at`, `svcacct_tokens.reminder_sent_for`, `svcacct_tokens.scan_fail_window`, `svcacct_tokens.scan_fail_count`; `svcacct_pairing_codes.id`, `svcacct_pairing_codes.account_uid`, `svcacct_pairing_codes.code_hash`, `svcacct_pairing_codes.created_by`, `svcacct_pairing_codes.created_at`, `svcacct_pairing_codes.expires_at`, `svcacct_pairing_codes.max_devices`, `svcacct_pairing_codes.paired_count`, `svcacct_pairing_codes.failed_count`, `svcacct_pairing_codes.scope`, `svcacct_pairing_codes.scan_permission`, `svcacct_pairing_codes.state`; `svcacct_deliveries.id`, `svcacct_deliveries.token_ref`, `svcacct_deliveries.account_uid`, `svcacct_deliveries.url`, `svcacct_deliveries.secret`, `svcacct_deliveries.state`, `svcacct_deliveries.created_at`, `svcacct_deliveries.attempts`, `svcacct_deliveries.next_attempt_at`, `svcacct_deliveries.claimed_until`, `svcacct_deliveries.delivered_at`; `svcacct_delivery_log.id`, `svcacct_delivery_log.account_uid`, `svcacct_delivery_log.token_ref`, `svcacct_delivery_log.kind`, `svcacct_delivery_log.attempted_at`, `svcacct_delivery_log.url`, `svcacct_delivery_log.status`, `svcacct_delivery_log.error`, `svcacct_delivery_log.duration_ms`, `svcacct_delivery_log.excerpt`; `svcacct_scans.id`, `svcacct_scans.token_ref`, `svcacct_scans.account_uid`, `svcacct_scans.recipient_uid`, `svcacct_scans.file_id`, `svcacct_scans.file_name`, `svcacct_scans.created_at`; `svcacct_badges.uid`, `svcacct_badges.badge`, `svcacct_badges.badge_norm`, `svcacct_badges.updated_by`, `svcacct_badges.updated_at`. Table, column and index names must pass the length limits stated at the top of DM on all four database engines
- [X] T024 [P] Implement `apps/service_accounts/lib/Service/SettingsService.php` with typed getters and validating setters for DM "Instance settings" `Instance settings.enabled`, `Instance settings.max_token_lifetime_days`, `Instance settings.manager_groups`, `Instance settings.delivery_enabled`, `Instance settings.approved_destinations`, `Instance settings.scan_max_size_mb`, `Instance settings.badge_self_edit`; tests in `apps/service_accounts/tests/Service/SettingsServiceTest.php`
- [X] T025 [P] Create entities and mappers `apps/service_accounts/lib/Db/Account.php`, `AccountMapper.php`, `Manager.php`, `ManagerMapper.php` for DM tables `svcacct_accounts` and `svcacct_managers` (lookups: by account, "accounts managed by person or one of their groups"; `ManagerMapper` enforces DM `svcacct_managers.manager_type` values); tests in `apps/service_accounts/tests/Db/AccountMapperTest.php` and `ManagerMapperTest.php`
- [X] T026 Implement `apps/service_accounts/lib/Service/AccessService.php` (R7): resolves `admin`, `sa-admin`, `manager` or no role for a caller and a specific account; no role for a caller that is a service account, for an ineligible manager (DM `svcacct_managers` rules, `Instance settings.manager_groups`) and for service-account members of a manager group; helpers `requireRole()` that throw not-found for callers without a role (MGMT rule 2); tests in `apps/service_accounts/tests/Service/AccessServiceTest.php` (depends on T024, T025)
- [X] T027 Implement `apps/service_accounts/lib/Middleware/PersonOnlyMiddleware.php` (refuses any request authenticated as a service account on management controllers with `403`, FR-006) and register it in `apps/service_accounts/lib/AppInfo/Application.php`; tests in `apps/service_accounts/tests/Middleware/PersonOnlyMiddlewareTest.php`
- [X] T028 [P] Implement `apps/service_accounts/lib/Service/AuditLogger.php` dispatching `CriticalActionPerformedEvent` with `service_accounts.<entity>.<action>` operations and the acting person or credential (R17, FR-080); tests in `apps/service_accounts/tests/Service/AuditLoggerTest.php`
- [X] T029 Implement the activity plumbing: `apps/service_accounts/lib/Service/ActivityPublisher.php` (publishes for the service account and each of its managers), `apps/service_accounts/lib/Activity/Provider.php`, `Setting.php`, `Filter.php`, registered in `apps/service_accounts/appinfo/info.xml` (R17, FR-079); tests in `apps/service_accounts/tests/Activity/ProviderTest.php`
- [X] T030 Implement the notification plumbing: `apps/service_accounts/lib/Service/NotificationService.php` (notify all eligible managers of an account, or admins and service-account admins) and `apps/service_accounts/lib/Notification/Notifier.php` registered in `apps/service_accounts/lib/AppInfo/Application.php` (R17, FR-081); tests in `apps/service_accounts/tests/Notification/NotifierTest.php`
- [X] T031 [P] Add `apps/service_accounts/lib/ResponseDefinitions.php` (Psalm types for the account, token, pairing-code, log and settings objects of MGMT) and `apps/service_accounts/lib/Capabilities.php` (`service_accounts: {enabled, scanToMe, maxTokenLifetimeDays}`, MGMT "Changes to existing APIs") registered in `Application.php`; tests in `apps/service_accounts/tests/CapabilitiesTest.php`
- [X] T032 [P] Add the typed frontend API client `apps/service_accounts/src/services/api.ts` and shared types `apps/service_accounts/src/types.ts` (OCS base `/apps/service_accounts/api/v1`, password confirmation through `@nextcloud/password-confirmation` as the auth-token section does)

**Checkpoint**: `NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User`, `tests/lib/Authentication`, `tests/lib/Group` and `apps/service_accounts/tests` are green; a uid registered by hand in `service_accounts` cannot sign in, get a password, a session or an administrative right. User stories can start.

---

## Phase 3: User Story 1 - Create a service account that a team owns (Priority: P1) 🎯 MVP

**Goal**: Admins and service-account admins create a passwordless service account with managers; it shows in the Accounts list with a *Service* badge and filter; managers are notified and see it in their personal settings (plan.md slice 2; FR-001–011, first part of FR-077–078).

**Independent Test**: quickstart.md scenario 1 — create `warehouse-scanners` with manager `anna`, see badge, filter and notification, every sign-in path refuses, `ben` gets `404`, a taken name gets `409`.

### Implementation for User Story 1

- [X] T033 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php`: replace the manager list of an account (at least one person, DM `svcacct_managers.manager_type`; people must exist, be enabled, not be service accounts and satisfy `Instance settings.manager_groups`, FR-009), list managers with `eligible` flag, notify newly named managers, record the audit entry "managers changed"; tests in `apps/service_accounts/tests/Service/ManagerServiceTest.php`
- [X] T034 [US1] Implement `apps/service_accounts/lib/Service/AccountService.php`: `create` (refuse when the feature is off; refuse with conflict when `IUserManager::userExists` is true for any backend, FR-002; `Database::createPasswordlessUser`, registry `register` with DM `service_accounts.description`, `svcacct_accounts` row, managers through `ManagerService`), `get`, `list` (all for admin and sa-admin, own for managers, FR-008), `update` (display name, description), `delete` (instance admin only, FR-011) and `purge(uid)` removing the account's `svcacct_accounts` and `svcacct_managers` rows and the registry row; tests in `apps/service_accounts/tests/Service/AccountServiceTest.php` (depends on T033)
- [X] T035 [US1] Implement `apps/service_accounts/lib/Controller/AccountController.php` with `GET /accounts`, `POST /accounts`, `GET /accounts/{uid}`, `PUT /accounts/{uid}`, `PUT /accounts/{uid}/managers`, `DELETE /accounts/{uid}` exactly as in MGMT "Accounts" (roles, confirm, status codes, account object); tests in `apps/service_accounts/tests/Controller/AccountControllerTest.php` covering for every route: no role → `404`, manager of another account → `404`, sa-admin on admin-only route → `403`, ineligible manager → refused
- [X] T036 [P] [US1] Implement `apps/service_accounts/lib/Controller/SettingsController.php` with `GET /settings` and `PUT /settings` (MGMT "Instance settings"): `maxTokenLifetimeDays` and `managerGroups` for admin and sa-admin, `enabled` for instance admins only (FR-078), audit entry on every change; tests in `apps/service_accounts/tests/Controller/SettingsControllerTest.php`
- [X] T037 [P] [US1] Add the settings pages `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings`, so delegating the section makes a group service-account admins, FR-003), `AdminSection.php`, `Personal.php`, `PersonalSection.php` with templates `apps/service_accounts/templates/settings-admin.php` and `settings-personal.php`, registered in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/Settings/AdminTest.php`
- [X] T038 [P] [US1] Implement `apps/service_accounts/lib/Listener/UserDeletedListener.php` (service account deleted → `AccountService::purge`; person deleted → their manager rows removed and, when an account is left without a person as manager, admins and service-account admins are notified, FR-070, FR-071) and `apps/service_accounts/lib/Listener/GroupDeletedListener.php` (manager rows of the group, group id dropped from `Instance settings.manager_groups`), registered in `Application.php`; tests in `apps/service_accounts/tests/Listener/UserDeletedListenerTest.php` and `GroupDeletedListenerTest.php`
- [X] T039 [P] [US1] In `apps/provisioning_api/lib/Controller/AUserDataOCSController.php` and `apps/provisioning_api/lib/ResponseDefinitions.php` add `isServiceAccount` to user details; in `apps/provisioning_api/lib/Controller/UsersController.php` allow edit, enable, disable and delete of a service-account target to instance admins only and refuse the password field for everyone (R7 "Provisioning API"); regenerate `apps/provisioning_api/openapi.json`, `openapi-administration.json` and `openapi-full.json`; tests in `apps/provisioning_api/tests/Controller/UsersControllerTest.php`
- [X] T040 [P] [US1] Implement `occ service-account:list` in `apps/service_accounts/lib/Command/ListAccounts.php` (columns per OCC; token columns stay empty until US2), registered in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/Command/ListAccountsTest.php`
- [X] T041 [US1] Add the story's notification subject (you now manage an account), activity subjects and audit operations (account created, deleted; managers changed; instance settings changed) to `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Activity/Provider.php`; extend `apps/service_accounts/tests/Notification/NotifierTest.php`
- [X] T042 [P] [US1] Add the Pinia store `apps/service_accounts/src/store/accounts.ts` (list, load, create, update, managers, delete) with `apps/service_accounts/src/store/accounts.spec.ts`
- [X] T043 [P] [US1] Add `apps/service_accounts/src/components/ManagerPicker.vue` (people and groups, at least one person, shows ineligible managers) with `ManagerPicker.spec.ts`
- [X] T044 [US1] Build the personal page: `apps/service_accounts/src/settings-personal.ts`, `apps/service_accounts/src/views/AccountList.vue` (accounts I manage) and `apps/service_accounts/src/views/AccountPage.vue` (name, description with the "visible to everyone who can find the account" hint, managers, role) with `AccountList.spec.ts` (depends on T042, T043)
- [X] T045 [US1] Build the admin page in `apps/service_accounts/src/settings-admin.ts` and `apps/service_accounts/src/views/AdminSettings.vue`: enable switch (instance admins only), maximum token lifetime, who can be a manager, and the list of all accounts reusing `AccountList.vue`; with `AdminSettings.spec.ts`
- [X] T046 [P] [US1] In the Accounts list add the *Service* navigation entry in `apps/settings/src/sections/account-management/views/UserManagementNavigation.vue` (loads from the app's `GET /accounts`, shows managers), the *Service* badge in `apps/settings/src/sections/account-management/components/Users/UserRow.vue` and the `isServiceAccount` field in `apps/settings/src/sections/account-management/store/users.ts`; hide password actions for service accounts in `UserRowActions.vue` and `EditUserDialog.vue`; extend `UserManagementNavigation.spec.ts` and `UserRow.spec.ts`
- [X] T047 [US1] Add `apps/settings/src/sections/account-management/components/Users/NewServiceAccountDialog.vue` (name, display name, description, managers; calls the app's `POST /accounts`) opened from the Accounts list when the `service_accounts` capability is enabled, with `NewServiceAccountDialog.spec.ts`
- [X] T048 [US1] Generate `apps/service_accounts/openapi.json` and `apps/service_accounts/openapi.json.license` and make `build/openapi-checker.sh` pass
- [X] T049 [US1] Add the end-to-end flow `tests/playwright/e2e/service_accounts/accounts.spec.ts`: create account with a manager, *Service* filter and badge, manager sees it in personal settings, login page gives the ordinary wrong-login message, password reset gives its neutral message

**Checkpoint**: quickstart.md scenario 1 passes on a live instance. Slice 2 can be reviewed as one pull request.

---

## Phase 4: User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

**Goal**: Managers issue expiring tokens shown once, see who created them and where they were last used, are reminded seven days before expiry, renew and revoke them, and can disable the whole account (plan.md slice 3; FR-017–026, FR-068–069, FR-072, token parts of FR-079–081).

**Independent Test**: quickstart.md scenario 2 — issue, use over WebDAV, token refused as web password, self-rotation keeps the expiry, lowering the maximum shortens it, reminder without value, renew, revoke, disable by admin cannot be undone by a manager.

### Implementation for User Story 2

- [X] T050 [US2] Create `apps/service_accounts/lib/Db/ServiceToken.php` and `ServiceTokenMapper.php` for DM table `svcacct_tokens` (find by account, by `svcacct_tokens.token_id` or `svcacct_tokens.next_token_id`, conditional update of `svcacct_tokens.last_used_ip` guarded by `svcacct_tokens.last_used_ip_at`, delete by account); tests in `apps/service_accounts/tests/Db/ServiceTokenMapperTest.php`
- [X] T051 [US2] Implement `apps/service_accounts/lib/Service/ServiceTokenService.php`, the only caller of `PublicKeyTokenProvider::generateServiceToken` (R5): `issue` (refuse when the feature is off; name, scopes validated with `TokenScopes` and `GrantableApps` for the service account, `scanPermission`, expiry 1…`Instance settings.max_token_lifetime_days` stored as DM `svcacct_tokens.lifetime`; returns the value once), `list` (name, scope, expiry and last activity read from `authtoken`, legacy rows marked, FR-019), `update`, `renew` (expiry = now + min(lifetime, maximum); possible up to 30 days after expiry, FR-021), `revoke` (auth-token rows and the `svcacct_tokens` row removed at once, FR-022); wire token deletion into `AccountService::purge`; tests in `apps/service_accounts/tests/Service/ServiceTokenServiceTest.php` including "expiry never moves except by renew" (depends on T050)
- [X] T052 [US2] Implement `apps/service_accounts/lib/Controller/TokenController.php` with `GET /accounts/{uid}/tokens`, `POST /accounts/{uid}/tokens`, `PUT /tokens/{id}`, `POST /tokens/{id}/renew`, `DELETE /tokens/{id}` as in MGMT "Tokens"; routes addressed by token id load the token and check the caller's role on the owning account before acting (FR-005); the list response additionally carries the apps that can be granted for this account so the scope picker can offer them (record this addition in `specs/001-service-accounts/contracts/management-api.md`); tests in `apps/service_accounts/tests/Controller/TokenControllerTest.php` covering no role, manager of another account, sa-admin on issue/renew (`403`), token id of a foreign account
- [X] T053 [P] [US2] Implement `apps/service_accounts/lib/Middleware/ServiceTokenMiddleware.php` for device-facing controllers: requires that the request is authenticated with a token of a service account and resolves its `svcacct_tokens` row, otherwise `403` (FR-052); registered in `Application.php`; tests in `apps/service_accounts/tests/Middleware/ServiceTokenMiddlewareTest.php`
- [X] T054 [US2] Add disable and enable to `apps/service_accounts/lib/Service/AccountService.php` and `apps/service_accounts/lib/Controller/AccountController.php` (`POST /accounts/{uid}/disable`, `POST /accounts/{uid}/enable`, MGMT): `IUser::setEnabled`, the caller's role stored in DM `svcacct_accounts.disabled_by`, enabling only with a role at least as high (FR-068, FR-069); extend `AccountServiceTest.php` and `AccountControllerTest.php`
- [X] T055 [P] [US2] Implement `apps/service_accounts/lib/Listener/UserChangedListener.php`: an `enabled` change of a service account made outside the app records `admin` in DM `svcacct_accounts.disabled_by`, an enable clears it (R6); registered in `Application.php`; tests in `apps/service_accounts/tests/Listener/UserChangedListenerTest.php`
- [X] T056 [P] [US2] Implement `apps/service_accounts/lib/Listener/TokenUsedListener.php` on `UserLoggedInEvent` for token logins of service accounts: writes DM `svcacct_tokens.last_used_ip` at most once a minute (R5 "Last address"); registered in `Application.php`; tests in `apps/service_accounts/tests/Listener/TokenUsedListenerTest.php`
- [X] T057 [P] [US2] Add `lib/private/Authentication/Events/AppPasswordRotatedEvent.php` and dispatch it together with an audit event from `rotateAppPassword` in `core/Controller/AppPasswordController.php`, keeping name, scope and expiry unchanged (FR-023, FR-024); tests in `tests/Core/Controller/AppPasswordControllerTest.php`; run `build/autoloaderchecker.sh`
- [X] T058 [US2] Implement `apps/service_accounts/lib/Listener/AppPasswordRotatedListener.php`: for a service token sets DM `svcacct_tokens.last_rotated_at` and publishes the "token rotated" activity; registered in `Application.php`; tests in `apps/service_accounts/tests/Listener/AppPasswordRotatedListenerTest.php` (depends on T057)
- [X] T059 [P] [US2] Add a method to `lib/private/Authentication/Token/PublicKeyTokenMapper.php` that sets `expires` to a given time for every token of a service account expiring later, and call it from `SettingsService` when `Instance settings.max_token_lifetime_days` is lowered (FR-026, DM "Instance settings" rule); tests in `tests/lib/Authentication/Token/PublicKeyTokenMapperTest.php` and `apps/service_accounts/tests/Service/SettingsServiceTest.php`
- [X] T060 [US2] Implement `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` (daily): notification and email through `IMailer`/`IEMailTemplate` to every manager seven days before expiry with token name, date and a link to the account page, once per expiry date using DM `svcacct_tokens.reminder_sent_for`; publishes "token expired" activity once when the expiry has passed; registered in `info.xml`; tests in `apps/service_accounts/tests/BackgroundJob/ExpiryReminderJobTest.php` asserting that neither output contains the value (FR-025, FR-018)
- [X] T061 [P] [US2] Implement `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily) removing service tokens expired for more than 30 days (DM "Deletion and clean-up"); registered in `info.xml`; tests in `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php`
- [X] T062 [US2] In `apps/service_accounts/lib/Service/ManagerService.php` notify the remaining managers whenever a manager is removed or deleted, listing the manually issued tokens that person created (DM `svcacct_tokens.created_by`, FR-072); extend `ManagerServiceTest.php` and `UserDeletedListenerTest.php`
- [X] T063 [US2] Add the story's notification subjects (expiry in seven days, manager removed), activity subjects (token issued, renewed, revoked, rotated, expired; account disabled, enabled) and audit operations (token issued, renewed, revoked, rotated; account disabled, enabled) to `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Activity/Provider.php` and call them from the services above with token id and name only; extend `NotifierTest.php` and `ProviderTest.php`
- [X] T064 [P] [US2] Implement `occ service-account:tokens <uid>` in `apps/service_accounts/lib/Command/ListTokens.php` and fill the token columns of `ListAccounts.php` (OCC; never prints a value); tests in `apps/service_accounts/tests/Command/ListTokensTest.php`
- [X] T065 [P] [US2] Make `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` reusable outside the auth-token section (app list passed in instead of read from the session user's state) without changing its behaviour there; extend `apps/settings/src/sections/authtokens/components/AuthTokenAccessDialog.spec.ts`
- [X] T066 [P] [US2] Add the Pinia store `apps/service_accounts/src/store/tokens.ts` (list, issue, update, renew, revoke) with `tokens.spec.ts`
- [X] T067 [US2] Add `apps/service_accounts/src/components/TokenList.vue` (name, scope, created by, created, expires, last used, last address, device name, legacy and expired marks, renew and revoke actions; device names rendered as plain text), `IssueTokenDialog.vue` (name, scope picker with *Everything this account can reach* first and default, *May use Scan to me* off by default, expiry up to the maximum) and `TokenSecretDialog.vue` (value shown once, copy button), mounted in `apps/service_accounts/src/views/AccountPage.vue` together with *Disable account* / *Enable account*; with `TokenList.spec.ts` and `IssueTokenDialog.spec.ts` (depends on T065, T066)
- [X] T068 [US2] Regenerate `apps/service_accounts/openapi.json` and make `build/openapi-checker.sh` pass
- [X] T069 [US2] Add the end-to-end flow `tests/playwright/e2e/service_accounts/tokens.spec.ts`: issue (value visible once), PROPFIND with the token, renew, revoke, disable as admin and refused enable as manager

**Checkpoint**: quickstart.md scenario 2 passes on a live instance. Stories 1 and 2 together are the usable core of the feature.

---

## Phase 5: User Story 3 - Pair a device with a short code (Priority: P2)

**Goal**: A manager creates a six-digit code for N devices; a device exchanges account name, code and device name for its own token; limits hold exactly under parallel requests and refusals are indistinguishable (plan.md slice 4; FR-027–035).

**Independent Test**: quickstart.md scenario 3, including the PostgreSQL concurrency run.

### Implementation for User Story 3

- [X] T070 [US3] Create `apps/service_accounts/lib/Db/PairingCode.php` and `PairingCodeMapper.php` for DM table `svcacct_pairing_codes` with the conditional single-statement updates of R8: claim (`svcacct_pairing_codes.failed_count`), settle success (`svcacct_pairing_codes.paired_count` against `svcacct_pairing_codes.max_devices`), give back, and the `svcacct_pairing_codes.state` transition active → used up that reports whether this request made it; newest active code per account; cancel other active codes; delete by account; tests in `apps/service_accounts/tests/Db/PairingCodeMapperTest.php`
- [X] T071 [US3] Implement `apps/service_accounts/lib/Service/PairingService.php`: `create` (refuse when the feature is off or the account is disabled; six digits from `ISecureRandom`; DM `svcacct_pairing_codes.code_hash` via `ICrypto::calculateHMAC`; DM `svcacct_pairing_codes.max_devices`, `svcacct_pairing_codes.expires_at`, `svcacct_pairing_codes.scope`, `svcacct_pairing_codes.scan_permission`, which may only be set while Scan to me is on for the account; cancels older active codes in the same transaction), `replace`, `cancel`, `getState`, and `pair` (claim → compare with `hash_equals` → settle; dummy comparison when there is nothing to compare; token minted through `ServiceTokenService` with DM `svcacct_tokens.device_name` cut to its length with control characters removed, DM `svcacct_tokens.pairing_code_id`, expiry at the instance maximum; managers notified once when the code is used up by wrong guesses); wire code deletion into `AccountService::purge`; tests in `apps/service_accounts/tests/Service/PairingServiceTest.php` (depends on T070)
- [X] T072 [US3] Implement `apps/service_accounts/lib/Controller/PairingCodeController.php` with `GET`, `POST` (incl. `replace: true`) and `DELETE /accounts/{uid}/pairing-code` as in MGMT "Pairing codes"; the code appears only in the creating response; tests in `apps/service_accounts/tests/Controller/PairingCodeControllerTest.php` with the authorisation cases of T035
- [X] T073 [US3] Implement `apps/service_accounts/lib/Controller/PairingController.php` with public `POST /pair` as in DEV §1: `#[PublicPage]`, `#[BruteForceProtection(action: 'serviceAccountPairing')]`, one shared `403 {"message": "Pairing failed"}` response for every refusal including malformed input, feature off and disabled account, `->throttle()` on refusals only (FR-032–034); tests in `apps/service_accounts/tests/Controller/PairingControllerTest.php` asserting byte-identical refusal bodies for every cause and no throttle on success
- [X] T074 [US3] Add the concurrency test `apps/service_accounts/tests/Db/PairingCodeConcurrencyTest.php` (`@group DB`, real database, parallel connections or forked workers): with 100 simultaneous correct submissions for a code with N devices exactly N settle; with 100 simultaneous wrong submissions exactly five are compared and the code is used up once (SC-006)
- [X] T075 [P] [US3] Extend `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` to remove pairing codes long expired, cancelled or used up; extend `CleanupJobTest.php`
- [X] T076 [US3] Add the story's notification subject (pairing code used up), activity subjects (device paired; code created, cancelled, used up) and audit operations (code created; pairing success and failure with account and origin, never the submitted code) to `Notifier.php` and `Activity/Provider.php`; extend `NotifierTest.php` and `ProviderTest.php`
- [X] T077 [US3] Add `apps/service_accounts/src/components/PairingCodeCard.vue` (*Pair a device* with device count 1–50, scope, Scan to me option only when the account has it on; code shown once in a printable view; state, paired and failed counters; *Cancel* and *Replace*) with store `apps/service_accounts/src/store/pairing.ts`, mounted in `AccountPage.vue`; with `PairingCodeCard.spec.ts`
- [X] T078 [US3] Regenerate `apps/service_accounts/openapi.json`, make `build/openapi-checker.sh` pass, and add `tests/playwright/e2e/service_accounts/pairing.spec.ts` (create code, pair through the API, token listed under the device name, five wrong codes use the code up)

**Checkpoint**: quickstart.md scenario 3 passes, the concurrency part on PostgreSQL.

---

## Phase 6: User Story 4 - Give the account access to what the team uses (Priority: P2)

**Goal**: Managers see what is shared with the account and add it to groups they belong to; nobody can make it administrative; everyone finds it in the sharing dialog with description and *Service* badge (plan.md slice 5; FR-015, FR-016, sharing part of FR-010).

**Independent Test**: quickstart.md scenario 4.

### Implementation for User Story 4

- [X] T079 [US4] Implement `apps/service_accounts/lib/Service/GroupAccessService.php`: `available` (manager: groups they are a member of and the instance allows sharing with; admin: any; never the admin group or a group holding a delegated admin section), `add` (checked against the same rule on the server, FR-015, FR-016), `remove`, and `overview` (the account's groups and the items shared directly with it: name, type, owner, permissions via `IShareManager`); tests in `apps/service_accounts/tests/Service/GroupAccessServiceTest.php` including "manager cannot add a group they are not in" and "nobody can add admin or delegated groups" (SC-007)
- [X] T080 [US4] Implement `apps/service_accounts/lib/Controller/AccessController.php` with `GET /accounts/{uid}/access`, `GET /accounts/{uid}/groups/available`, `POST /accounts/{uid}/groups`, `DELETE /accounts/{uid}/groups/{groupId}` as in MGMT "Access"; tests in `apps/service_accounts/tests/Controller/AccessControllerTest.php` with the authorisation cases of T035
- [X] T081 [P] [US4] In `lib/private/Collaboration/Collaborators/UserPlugin.php` add `isServiceAccount` to user results and use the registry description as `subline` for service accounts, leaving every search restriction untouched (R15); tests in new `tests/lib/Collaboration/Collaborators/UserPluginTest.php`
- [X] T082 [US4] Add `isServiceAccount` to the sharee user type in `apps/files_sharing/lib/ResponseDefinitions.php`, regenerate `apps/files_sharing/openapi.json`, and extend `apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php` (depends on T081)
- [X] T083 [US4] Show the *Service* badge and the description for service accounts in `apps/files_sharing/src/components/SharingInput.vue`; then list every other renderer of sharee results (`grep` for the sharees endpoint and `SharingInput` usages in `apps/files_sharing/src`, `apps/sharing`, `core/src`, public share pages and the Smart Picker) and apply the same display there or note in the pull request why a renderer needs no change (AGENTS.md "every context", plan gate G6)
- [X] T084 [US4] Add activity subjects and audit operations for group added and removed (FR-079, FR-080) to `Activity/Provider.php` and call them from `GroupAccessService`; extend `ProviderTest.php`
- [X] T085 [US4] Add `apps/service_accounts/src/components/AccessSection.vue` (groups with remove, *Add to group* picker fed by `groups/available`, list of items shared with the account) with store `apps/service_accounts/src/store/access.ts`, mounted in `AccountPage.vue`; with `AccessSection.spec.ts`
- [X] T086 [US4] Regenerate `apps/service_accounts/openapi.json`, make `build/openapi-checker.sh` pass, and add `tests/playwright/e2e/service_accounts/access.spec.ts` (picker offers only the manager's groups; sharing dialog shows badge and description)

**Checkpoint**: quickstart.md scenario 4 passes.

---

## Phase 7: User Story 5 - Scan to me at a shared device (Priority: P3)

**Goal**: A device token with the Scan to me permission looks up a person by username or badge number, uploads a scan into that person's own Scans folder, and can list and re-fetch only what it delivered itself within 30 minutes (plan.md slice 6; FR-054–067).

**Independent Test**: quickstart.md scenario 5.

### Implementation for User Story 5

- [X] T087 [P] [US5] Create `apps/service_accounts/lib/Db/Badge.php` and `BadgeMapper.php` for DM table `svcacct_badges` (lookup by `svcacct_badges.badge_norm`; a duplicate surfaces as a conflict from the unique index) and `apps/service_accounts/lib/Db/Scan.php` and `ScanMapper.php` for DM table `svcacct_scans` (newest five by `svcacct_scans.token_ref`, `svcacct_scans.recipient_uid` and `svcacct_scans.created_at` within a window; find by id for the same token and recipient; delete by account, by recipient, by age); tests in `apps/service_accounts/tests/Db/BadgeMapperTest.php` (including two concurrent registrations of one value) and `ScanMapperTest.php`
- [X] T088 [US5] Implement `apps/service_accounts/lib/Service/BadgeService.php`: set and remove with the format rules of DM `svcacct_badges.badge`, normalisation into `svcacct_badges.badge_norm`, personal accounts only, admin always and the person themself only when `Instance settings.badge_self_edit` is on (FR-065, FR-066), `resolve(badge)` returning at most one person; tests in `apps/service_accounts/tests/Service/BadgeServiceTest.php`
- [X] T089 [P] [US5] Implement `apps/service_accounts/lib/Service/ScanFolderService.php`: read and validate DM `Per-person values.scan_folder` (resolves inside the person's user folder, mount is the home mount, not shared-in or external, R12), report whether the folder is shared with others, recreate a missing folder or fall back to `/Scans` at delivery (FR-063, FR-064); tests in `apps/service_accounts/tests/Service/ScanFolderServiceTest.php`
- [X] T090 [US5] Implement `apps/service_accounts/lib/Service/ScanRecipientService.php`: resolve a recipient by username or badge; one "not available" outcome for unknown, disabled, service account, opted out (DM `Per-person values.scan_optout`) and not in DM `svcacct_accounts.scan_recipient_groups` (FR-056, FR-059); failed lookups counted per token in DM `svcacct_tokens.scan_fail_window` and `svcacct_tokens.scan_fail_count`, throttled from the fifth with a growing `Retry-After`, managers notified once per window when a token passes 20 (R12); tests in `apps/service_accounts/tests/Service/ScanRecipientServiceTest.php` (depends on T088)
- [X] T091 [P] [US5] Add to `lib/private/Lockdown/LockdownManager.php` one narrow internal method that runs a callback with filesystem access for a token without file scopes (R12, decided without owner input); tests in `tests/lib/Lockdown/LockdownManagerTest.php` asserting that access is restored afterwards, also when the callback throws
- [X] T092 [US5] Implement `apps/service_accounts/lib/Service/ScanDeliveryService.php`, the only caller of T091: after recipient, folder, size (`Instance settings.scan_max_size_mb`), content type (`IMimeTypeDetector::detectContent`: PDF, TIFF, JPEG, PNG; extension from the detected type) and free-space checks, write a new file directly in the Scans folder under `IFilenameValidator::sanitizeFilename(basename())` with a numbered suffix on collision, never overwriting (FR-060, FR-061); record the DM `svcacct_scans` row with `svcacct_scans.file_name`; publish the recipient's Activity entry naming the service account and the file (FR-067); `recent`, `open` and `preview` resolve files only through a `svcacct_scans` row of the calling token and recipient within 30 minutes (FR-062); tests in `apps/service_accounts/tests/Service/ScanDeliveryServiceTest.php` covering path and name cleaning, type by content, size, quota with nothing written, own-deliveries-only listing, foreign id refused, folder outside own storage refused (depends on T087, T089, T090, T091)
- [X] T093 [US5] Implement `apps/service_accounts/lib/Controller/ScanController.php` with `GET /scan/recipient`, `POST /scan/files`, `GET /scan/recent`, `GET /scan/files/{id}`, `GET /scan/files/{id}/preview` as in DEV §3: behind `ServiceTokenMiddleware`, `#[NoTokenScopeRequired]`, `403 {"message": "Not allowed"}` unless the token has DM `svcacct_tokens.scan_permission`, the account has DM `svcacct_accounts.scan_enabled`, the account is enabled and the feature is on (FR-055); `404 {"message": "Recipient not available"}` for every unavailable recipient; `413`, `415`, `507` as specified; tests in `apps/service_accounts/tests/Controller/ScanControllerTest.php`
- [X] T094 [US5] Implement `apps/service_accounts/lib/Controller/ScanSettingsController.php` with `PUT /accounts/{uid}/scan` (MGMT "Scan to me settings", DM `svcacct_accounts.scan_enabled`, `svcacct_accounts.scan_recipient_groups`) and add the account's scan block to the account object; tests in `apps/service_accounts/tests/Controller/ScanSettingsControllerTest.php` with the authorisation cases of T035
- [X] T095 [P] [US5] Implement `apps/service_accounts/lib/Controller/PreferencesController.php` (`GET` and `PUT /scan-preferences`) and `apps/service_accounts/lib/Controller/BadgeController.php` (`PUT` and `DELETE /badges/{uid}`, `409` on a taken value) as in MGMT "Personal settings of every person"; tests in `apps/service_accounts/tests/Controller/PreferencesControllerTest.php` and `BadgeControllerTest.php`
- [X] T096 [US5] Extend `apps/service_accounts/lib/Controller/SettingsController.php` and `apps/service_accounts/src/views/AdminSettings.vue` with maximum scan size and "people may edit their own badge number"; extend `UserDeletedListener.php` and `GroupDeletedListener.php` (person deleted → badge and scan records removed; group deleted → id dropped from `svcacct_accounts.scan_recipient_groups`), `AccountService::purge` and `ServiceTokenService::revoke` (scan records of the account or token removed), and `CleanupJob.php` (scan records older than one day); extend the corresponding tests
- [X] T097 [US5] Add the notification subject (repeated failed Scan to me lookups), the activity subjects (Scan to me settings changed; scan delivered, for the recipient) and the audit operation (Scan to me settings changed) to `Notifier.php` and `Activity/Provider.php`; extend `NotifierTest.php` and `ProviderTest.php`
- [X] T098 [P] [US5] Add test `apps/service_accounts/tests/Service/BadgePrivacyTest.php` proving that a badge number never appears in profile, sharee search, provisioning user details for other users, address-book (system contacts) or lookup-server output (FR-065)
- [X] T099 [P] [US5] Add `apps/service_accounts/src/components/ScanSettings.vue` (switch, who can receive: everyone or selected groups), mounted in `AccountPage.vue`, with `ScanSettings.spec.ts`
- [X] T100 [P] [US5] Add `apps/files/src/components/FilesAppSettings/FilesAppSettingsScans.vue` (Scans folder picker limited to own storage, hint when the folder is shared with others, opt-out switch; shown only when the `service_accounts` capability reports Scan to me) and mount it in the Files settings dialog; with `FilesAppSettingsScans.spec.ts`
- [X] T101 [P] [US5] Add the *Badge number* field: `apps/settings/src/sections/profile-contact/components/BadgeSection.vue` on the personal info page (read-only unless self-edit is on, no visibility selector) and a badge field in `apps/settings/src/sections/account-management/components/Users/EditUserDialog.vue` for admins; with `BadgeSection.spec.ts` and an extended `EditUserDialog.spec.ts`
- [X] T102 [US5] Regenerate `apps/service_accounts/openapi.json`, make `build/openapi-checker.sh` pass, and add `tests/playwright/e2e/service_accounts/scan.spec.ts` (turn on Scan to me, upload through the API, file in the person's Scans folder with Activity entry, opt-out in Files settings)

**Checkpoint**: quickstart.md scenario 5 passes, including the checks that nothing but the device's own deliveries can be listed or fetched (SC-008).

---

## Phase 8: User Story 6 - Rotate tokens automatically and deliver them to an integration (Priority: P3)

**Goal**: With a confirmed, permitted delivery address the instance replaces token values every 30 days, delivers them without following redirects, retries for 24 hours while the old value keeps working, logs every attempt with credentials removed, and gives service tokens a reduced self-service view (plan.md slice 7; FR-036–053).

**Independent Test**: quickstart.md scenario 6.

### Implementation for User Story 6

- [X] T103 [P] [US6] Create `apps/service_accounts/lib/Db/Delivery.php` and `DeliveryMapper.php` for DM table `svcacct_deliveries` (due rows by `svcacct_deliveries.state` and `svcacct_deliveries.next_attempt_at`; claim by conditional update of `svcacct_deliveries.claimed_until`; erase `svcacct_deliveries.secret` on delivered and discarded; by token, by account) and `apps/service_accounts/lib/Db/DeliveryLogEntry.php` and `DeliveryLogMapper.php` for DM table `svcacct_delivery_log` (paged by account; variant without `svcacct_delivery_log.excerpt`; delete by age and by account); tests in `apps/service_accounts/tests/Db/DeliveryMapperTest.php` and `DeliveryLogMapperTest.php`
- [X] T104 [P] [US6] Implement `apps/service_accounts/lib/Service/DeliveryAddressValidator.php` (R9, HOOK "Which addresses are accepted"): accepted when `https`, no user info and `IRemoteHostValidator::isValid()`, or when scheme, host and effective port equal an entry of `Instance settings.approved_destinations`; reports which case matched; the global `allow_local_remote_servers` switch is not honoured; tests in `apps/service_accounts/tests/Service/DeliveryAddressValidatorTest.php` for loopback, private, link-local, user info, `http`, wrong port, exact approved match
- [X] T105 [US6] Implement `apps/service_accounts/lib/Service/DeliveryService.php`: set, confirm, reject pending and remove the address (DM `svcacct_accounts.delivery_url`, `svcacct_accounts.delivery_set_by`, `svcacct_accounts.delivery_set_at`, `svcacct_accounts.pending_url`, `svcacct_accounts.pending_token_id`, `svcacct_accounts.pending_at`; validated on set and on confirm; every manager notified on each change, FR-048; change or removal discards pending deliveries, FR-049); `send` (validate again, `IClientService` with `allow_redirects => false`, `timeout => 10`, `nextcloud.allow_local_address` only for an approved destination, message per HOOK; any `2xx` is success, everything else including `3xx` is a failed attempt); log every attempt with DM `svcacct_delivery_log.kind`, `svcacct_delivery_log.status`, `svcacct_delivery_log.error`, `svcacct_delivery_log.duration_ms` and an excerpt of at most 4 KB with the delivered value removed in plain, URL-encoded, base64 and JSON-escaped form (R11); `sendTest` with the fixed sample of HOOK, limited by DM `svcacct_accounts.test_window_start` and `svcacct_accounts.test_count` to 5 per hour; tests in `apps/service_accounts/tests/Service/DeliveryServiceTest.php` including redirect not followed, DNS-to-private refused at send time, redaction of an echoed value (depends on T103, T104)
- [X] T106 [US6] Implement `apps/service_accounts/lib/Service/RotationService.php` (R10, DM `svcacct_tokens` state diagram): `start` for tokens with DM `svcacct_tokens.auto_rotate` whose `svcacct_tokens.last_rotated_at` is older than 30 days, only while delivery and the feature are on, the account is enabled and an address is confirmed; successor auth-token row with the same name, scope and expiry claimed by a conditional update of `svcacct_tokens.next_token_id` (never more than two values, FR-043); new value stored encrypted with `ICrypto` in `svcacct_deliveries.secret`; `completeHandover` (old row deleted, successor becomes `svcacct_tokens.token_id`, on first use or 24 hours after `svcacct_deliveries.delivered_at`); `discard` after 24 hours without delivery (successor row and stored value deleted, managers notified, FR-044); tests in `apps/service_accounts/tests/Service/RotationServiceTest.php` including "expiry unchanged", "two-value limit" and "value erased after delivery or discard" (depends on T105)
- [X] T107 [US6] Implement `apps/service_accounts/lib/BackgroundJob/RotationJob.php` (daily) and `apps/service_accounts/lib/BackgroundJob/DeliveryJob.php` (every 5 minutes, time-sensitive: claim due rows, send, back off 1, 5, 15, 30 minutes then hourly via `svcacct_deliveries.attempts` and `svcacct_deliveries.next_attempt_at`, discard 24 hours after `svcacct_deliveries.created_at`, finish hand-over 24 hours after delivery; held back while delivery or the feature is off or the account is disabled), registered in `info.xml`; tests in `apps/service_accounts/tests/BackgroundJob/RotationJobTest.php` and `DeliveryJobTest.php`
- [X] T108 [US6] Extend `apps/service_accounts/lib/Listener/TokenUsedListener.php` to complete the hand-over when a delivered successor is first used, `ServiceTokenService` so that renew applies to current and successor row, revoke removes the successor and pending deliveries, self-rotation leaves the other row untouched and the token object reports `rotation` (`none`, `pending`, `handover`), `AccountService::purge` to delete deliveries and log rows, and `CleanupJob.php` to remove log rows older than 30 days and finished deliveries; extend the corresponding tests
- [X] T109 [US6] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` with `PUT /accounts/{uid}/delivery`, `POST …/delivery/confirm`, `DELETE …/delivery/pending`, `DELETE …/delivery`, `POST …/delivery/test`, `GET …/delivery/log` as in MGMT "Delivery", and add the delivery block to the account object; tests in `apps/service_accounts/tests/Controller/DeliveryControllerTest.php` with the authorisation cases of T035
- [X] T110 [US6] Implement `apps/service_accounts/lib/Controller/SelfController.php` behind `ServiceTokenMiddleware` with `GET /self`, `GET /self/delivery/log` (no excerpts), `PUT /self/delivery` (pending request, replaces an earlier one, managers notified, `202`), `POST /self/delivery/test` as in DEV §2 (FR-050–053); tests in `apps/service_accounts/tests/Controller/SelfControllerTest.php` asserting `403` for a personal credential and that no other token, manager, pairing code or excerpt can be read
- [X] T111 [US6] Extend `apps/service_accounts/lib/Controller/SettingsController.php` and `apps/service_accounts/src/views/AdminSettings.vue` with the delivery switch and the approved delivery destinations (scheme, host, port; no wildcards), both changeable by instance admins only (FR-078); extend `SettingsControllerTest.php` and `AdminSettings.spec.ts`
- [X] T112 [US6] Add the notification subjects (pending delivery address request, delivery address set, confirmed, changed, removed, delivery failed for 24 hours), activity subjects (address requested, confirmed, changed, removed; delivery failed) and audit operations (address requested, confirmed, changed, removed, with the acting person or token) to `Notifier.php` and `Activity/Provider.php`; extend `NotifierTest.php` and `ProviderTest.php`
- [X] T113 [P] [US6] Add `apps/service_accounts/src/components/DeliverySection.vue` (address form with the refusal reason, pending request with *Confirm* and *Reject*, *Send test delivery* with its outcome, per-token *rotate automatically* switch in `TokenList.vue`) and `apps/service_accounts/src/components/DeliveryLog.vue` (time, destination, status, duration, excerpt as plain text) with store `apps/service_accounts/src/store/delivery.ts`, mounted in `AccountPage.vue`; with `DeliverySection.spec.ts`
- [X] T114 [US6] Regenerate `apps/service_accounts/openapi.json`, make `build/openapi-checker.sh` pass, and add `tests/playwright/e2e/service_accounts/delivery.spec.ts` (non-permitted address refused, approved destination accepted, test delivery shown in the log)

**Checkpoint**: quickstart.md scenario 6 passes, including the redirect and echo cases (SC-011).

---

## Phase 9: User Story 7 - Convert an existing shared account (Priority: P3)

**Goal**: An instance admin converts an eligible technical account in place; files, shares and groups stay, password and interactive sessions go, app passwords continue as legacy credentials with an expiry (plan.md slice 8; FR-073–076).

**Independent Test**: quickstart.md scenario 7.

### Implementation for User Story 7

- [X] T115 [P] [US7] Add to `lib/private/Authentication/Token/PublicKeyTokenProvider.php` a method that removes the stored login password from the permanent tokens of a user and sets their expiry (R16); tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` asserting that such a token still authenticates afterwards
- [X] T116 [US7] Implement `apps/service_accounts/lib/Service/ConversionService.php` (R16): eligibility with a reason for each refusal (admin, sub-admin, member of a group holding a delegation, the caller's own account, backend other than `OC\User\Database`, already a service account, FR-074); then in order: registry `register` with DM `service_accounts.converted_at`, `Database::clearPassword`, delete WebAuthn credentials, lost-password tokens, remember-me tokens and all non-permanent auth tokens, apply T115 with expiry = now + `Instance settings.max_token_lifetime_days`, create `svcacct_tokens` rows with DM `svcacct_tokens.legacy` set and `svcacct_tokens.auto_rotate` off, create the `svcacct_accounts` row and managers (at least one person); returns sessions ended and legacy credentials kept; tests in `apps/service_accounts/tests/Service/ConversionServiceTest.php` (files, shares and groups untouched; each ineligible case refused) (depends on T115)
- [X] T117 [US7] Add `POST /accounts/convert` to `apps/service_accounts/lib/Controller/AccountController.php` (instance admin only, confirm, `confirm: true` required, `400` with the reason, MGMT) and the audit operation "account converted"; extend `AccountControllerTest.php` (sa-admin → `403`)
- [X] T118 [P] [US7] Implement `occ service-account:convert` in `apps/service_accounts/lib/Command/Convert.php` as in OCC (`--manager`, `--manager-group`, `--yes`, confirmation text, refusal with `--no-interaction` and no `--yes`, output of sessions ended and legacy credentials), registered in `info.xml`; tests in `apps/service_accounts/tests/Command/ConvertTest.php`
- [X] T119 [US7] Add `apps/settings/src/sections/account-management/components/Users/ConvertToServiceAccountDialog.vue` (manager picker, explicit confirmation that the managers gain control of the account and everything it can reach, FR-073) opened from `UserRowActions.vue` for instance admins on eligible rows; with `ConvertToServiceAccountDialog.spec.ts`
- [X] T120 [US7] Regenerate `apps/service_accounts/openapi.json`, make `build/openapi-checker.sh` pass, and add `tests/playwright/e2e/service_accounts/conversion.spec.ts` (convert an account with a session and an app password; session ended, legacy credential listed with expiry)

**Checkpoint**: quickstart.md scenario 7 passes. All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Proofs and checks that span several stories.

- [X] T121 [P] Add `apps/service_accounts/tests/SecretsLeakTest.php`: run issue, pair, self-rotation, automatic rotation with a failing and an echoing receiver, and expiry reminder against capturing logger, notification, mail, activity, audit and delivery-log doubles and assert that no token value or pairing code appears in any of them (SC-014)
- [X] T122 [P] Add `apps/service_accounts/tests/Controller/AuthorisationMatrixTest.php`: iterate over every route of the management controllers through reflection and assert that each is covered by `PersonOnlyMiddleware`, calls `AccessService` before any other service, and carries strict password confirmation exactly where MGMT says "Confirm: yes" (FR-005–007)
- [X] T123 [P] Add `apps/service_accounts/tests/FeatureSwitchTest.php`: with `Instance settings.enabled` off, creating accounts, tokens and pairing codes and pairing are refused, rotation, delivery and Scan to me pause, existing tokens still authenticate, and review, revoke, disable and delete keep working (spec.md edge case "feature is switched off", MGMT rule 5)
- [X] T124 Run `composer run psalm`, `composer run cs:check`, `npm run lint`, `npm run stylelint`, `build/autoloaderchecker.sh` and `build/openapi-checker.sh` and fix every finding in the files this feature added or changed
- [X] T125 Rebuild the frontend with `npm ci && npm run build` and commit the resulting `dist/` changes for `service_accounts`, `settings`, `files` and `files_sharing`
- [X] T126 Run the "Automated checks" block of `specs/001-service-accounts/quickstart.md` on SQLite and the app tests on PostgreSQL
- [X] T127 Validate manual scenarios 1–8 of `specs/001-service-accounts/quickstart.md` on a live instance and give the contributor the same steps to repeat (AGENTS.md: live validation supports, does not replace, the contributor's own test)
- [X] T128 Review each slice's diff for dead code, process comments and unrelated changes, check its size against plan.md gate G4, and tell the contributor when a slice should be split further before a pull request is opened

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. Inside it: T005 → T006 → T007–T022; T023 → T025 → T026; T024 before T026.
- **User stories (Phases 3–9)**: all depend on Phase 2; further dependencies below.
- **Polish (Phase 10)**: T121–T123 need the stories they exercise; T124–T128 run per slice and again at the end.

### User Story Dependencies

```text
Phase 1 → Phase 2 → US1 (P1) ─┬─► US2 (P1) ─┬─► US3 (P2)
                              │             ├─► US5 (P3)
                              │             ├─► US6 (P3)
                              │             └─► US7 (P3)
                              └─► US4 (P2)
```

- **US1**: only Phase 2.
- **US2**: needs US1 (accounts, managers, account page).
- **US3**: needs US2 (`ServiceTokenService` mints the device token).
- **US4**: needs US1. Its acceptance check "reachable with the account's token" needs a token from US2.
- **US5**: needs US2 (`ServiceTokenMiddleware`, token permission). Pairing (US3) is optional for it.
- **US6**: needs US2. Independent of US3, US4, US5.
- **US7**: needs US2 (legacy credentials are listed, renewed and revoked as tokens).
- US3, US4, US5, US6 and US7 do not depend on one another and can proceed in parallel once US2 is done. Shared files they each extend (`Notifier.php`, `Activity/Provider.php`, `CleanupJob.php`, `AccountService::purge`, `AccountPage.vue`, `SettingsController.php`, `openapi.json`) need a rebase between slices.

### Within Each User Story

- Entities and mappers → services → controllers → notification, activity and audit subjects → frontend → OpenAPI → end-to-end test.
- A task's unit tests are written and pass in the same step as its logic.
- Finish and validate a story (its checkpoint) before opening its pull request.

### Parallel Opportunities

- Phase 1: T004 alongside T001–T003.
- Phase 2: T007–T022 are sixteen independent core guards after T006; T024, T025, T028, T031, T032 are independent of each other after T023.
- US1: T036–T040 (settings API, settings pages, listeners, provisioning API, occ) after T034; T042, T043, T046 on the frontend.
- US2: T053, T055, T056, T057, T059, T061, T064, T065, T066 after T051.
- US3: T075 alongside the controllers.
- US4: T081 alongside T079.
- US5: T087, T089, T091 at the start; T095, T098–T101 after T092.
- US6: T103 and T104 at the start; T113 alongside the controllers.
- US7: T115 and T118 (after T116) alongside the dialog.

---

## Parallel Example: Phase 2 core guards

```bash
# After T006 (registry), launch the independent guards together:
Task: "T007 Database.php passwordless create/clear, empty hash never matches"
Task: "T008 Manager.php checkPasswordNoLogging refuses service accounts"
Task: "T009 User.php setPassword / canChangePassword refuse"
Task: "T010 PublicKeyTokenProvider generateServiceToken, generateToken refuses"
Task: "T012 Session.php completeLogin, loginWithCookie, checkTokenCredentials"
Task: "T016 Group.php addUser guard"
```

## Parallel Example: User Story 1

```bash
# After T034 (AccountService):
Task: "T036 SettingsController in apps/service_accounts/lib/Controller/SettingsController.php"
Task: "T037 Settings pages in apps/service_accounts/lib/Settings/"
Task: "T038 UserDeleted and GroupDeleted listeners"
Task: "T039 provisioning_api isServiceAccount and restrictions"
Task: "T040 occ service-account:list"

# Frontend, independent files:
Task: "T042 Pinia store apps/service_accounts/src/store/accounts.ts"
Task: "T043 ManagerPicker.vue"
Task: "T046 Accounts list filter and badge in apps/settings"
```

## Parallel Example: User Story 2

```bash
# After T051 (ServiceTokenService):
Task: "T053 ServiceTokenMiddleware"
Task: "T055 UserChangedListener"
Task: "T056 TokenUsedListener"
Task: "T057 AppPasswordRotatedEvent in core"
Task: "T059 Expiry cap in PublicKeyTokenMapper"
Task: "T065 Reusable AuthTokenAccessPicker"
Task: "T066 Pinia store tokens.ts"
```

## Parallel Example: User Stories 3, 5, 6

```bash
# US3 has one chain (T070 → T071 → T072/T073 → T074); run T075 beside it.

# US5 start:
Task: "T087 Badge and Scan entities and mappers"
Task: "T089 ScanFolderService"
Task: "T091 LockdownManager scoped filesystem access"

# US6 start:
Task: "T103 Delivery and DeliveryLog entities and mappers"
Task: "T104 DeliveryAddressValidator"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 (slice 1: marker, guards, app building blocks). Stop and validate the Phase 2 checkpoint; this is the part maintainers should agree on first.
2. Phase 3 (US1). Stop and validate quickstart scenario 1.
3. Phase 4 (US2). A service account without tokens cannot act, so the first release that is useful to customers is US1 + US2. US1 alone is the smallest reviewable and demonstrable increment.

### Incremental Delivery

One pull request per slice, in this order: Phases 1–2 → US1 → US2 → then US3, US4, US5, US6, US7 in priority order or in parallel. Each pull request carries its tests, regenerated OpenAPI and rebuilt assets, and passes its quickstart scenario (plan.md "Definition of done for every slice").

### Parallel Team Strategy

After US2: developer A takes US3 then US7, developer B takes US5, developer C takes US6, and US4 fits beside any of them. Agree on the order in which the shared files listed under "User Story Dependencies" are merged.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps a task to its user story for traceability.
- Decisions taken while generating these tasks (nobody was available to ask):
  - **Tests are included** although the specification does not request TDD, because `AGENTS.md` requires them for every logic change; they live in the task that changes the logic instead of a separate "tests first" block.
  - **All eight app tables are created in one migration in Phase 2** (T023), as plan.md lists a single migration file. Entities, mappers and all behaviour stay in the story that needs them. If maintainers prefer tables to arrive with their slice, T023 can be split per story without changing other tasks.
  - **`ServiceTokenMiddleware` sits in US2** (T053) because US5 and US6 both need it and must stay independent of each other.
  - **`SettingsService` covers all instance settings in Phase 2** (T024); the API and UI expose each setting in the story that uses it (US1, US5, US6).
  - **Clean-up on account deletion grows with each story** through `AccountService::purge`, so no slice leaves orphaned rows.
  - **Gap found in the contracts**: the scope picker needs the apps that can be granted for the service account, which MGMT does not define; T052 adds it to the token list response and records it in the contract.
  - **Out of scope here, as in the specification**: documentation pages and the aggregate usage metrics of the PRD.
- The constitution file is still the unfilled template; the gates applied are those of plan.md "Constitution Check" (from `AGENTS.md`).
- Commit after each task or logical group; stop at any checkpoint to validate the story on a live instance.
