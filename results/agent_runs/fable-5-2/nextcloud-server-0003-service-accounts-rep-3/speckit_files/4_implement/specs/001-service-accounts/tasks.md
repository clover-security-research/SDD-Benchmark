---

description: "Task list for the Service Accounts feature"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but the plan's Constitution Check takes `AGENTS.md` as the gate source, and that requires every logic change to ship with tests that fail if the logic breaks. Each implementation task therefore names the test file it must add or extend, and the task is only done when those tests pass. Separate test tasks exist only for behaviour that spans several classes (uniform refusals, concurrency, cross-account access, secrecy).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Exact file paths are given in every task

## Path Conventions

- Core: `lib/private/`, `lib/public/`, `core/`; core tests in `tests/lib/`, `tests/Core/`
- New app: `apps/service_accounts/` (`appinfo/`, `lib/`, `src/`, `tests/`), namespace `OCA\ServiceAccounts`
- Touched apps: `apps/settings/`, `apps/provisioning_api/`, `apps/files/`, `apps/files_sharing/`
- Frontend is built from the repository root (`vite.config.ts`); Vitest specs sit beside the code as `*.spec.ts`
- End-to-end tests: `tests/playwright/e2e/service_accounts/`

## Conventions used in the tasks

- **Citations**: `data-model.md → <Entity>.<field>` points to the canonical definition of a field (type, length, nullability, range, allowed values) in [data-model.md](./data-model.md). `<Entity>` is the table name (for example `svcacct_tokens`) or, for values outside the app tables, the section title (`New core values`, `User-level values`, `Instance policies`, `Token scopes`). Constraints are not repeated in the tasks; a task states a constraint only when it adds to or narrows the canonical one.
- **R1 … R22** refer to decisions in [research.md](./research.md); **FR-xxx** to [spec.md](./spec.md); route behaviour to [contracts/](./contracts/).
- **Every new PHP file** gets the SPDX header and is followed by `build/autoloaderchecker.sh`; every new non-PHP file gets its SPDX header or `.license` file.
- **Every management controller method** calls `AccessService` first, loads sub-resources by (account, id), and answers "not allowed" and "not found" with the same `404` (plan, security rule 1).
- **Decisions taken here without a reviewer** are listed under [Decisions taken while generating tasks](#decisions-taken-while-generating-tasks).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The empty app, registered as a shipped app and built with the rest of the frontend

- [X] T001 Create the app skeleton: `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, Nextcloud 36, empty `commands`, `background-jobs`, `settings` and `activity` sections to be filled by later tasks), `apps/service_accounts/img/app.svg`, `apps/service_accounts/composer/` autoloader files (pattern: `apps/webhook_listeners/composer/`), and `apps/service_accounts/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register` and `boot`
- [X] T002 Add `service_accounts` to `shippedApps` and `defaultEnabled` in `core/shipped.json`, and add the repair step `lib/private/Repair/NC36/EnableServiceAccounts.php` (enables the app once on upgrade, pattern `lib/private/Repair/NC20/ShippedDashboardEnable.php`), registered in `lib/private/Repair.php`; test in `tests/lib/Repair/NC36/EnableServiceAccountsTest.php` (R20 Verify: confirm `defaultEnabled` covers new installs)
- [X] T003 [P] Add the frontend entry points `apps/service_accounts/src/main-admin.ts` and `apps/service_accounts/src/main-personal.ts` (mount empty root views) and register both as `service_accounts` entries in `vite.config.ts`
- [X] T004 [P] Add the PHPUnit base for the app in `apps/service_accounts/tests/TestCase.php` (pattern: `apps/provisioning_api/tests/TestCase.php`) so `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests` runs

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The account marker, the schema, the authorization service and the recording service that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create `lib/private/User/ServiceAccounts.php`: the only reader and writer of data-model.md → `New core values.service_account` and data-model.md → `New core values.service_account_description`; methods to test a uid or `IUser`, mark an account (no method unsets the marker), get and set the description, and list marked uids through `IUserConfig::searchUsersByValueBool`; tests in `tests/lib/User/ServiceAccountsTest.php` (R2)
- [X] T006 [P] R2 Verify: make sure no route lets a user write user config of app `core`; add the refusal if missing in `apps/provisioning_api/lib/Controller/PreferencesController.php` and cover the keys `service_account` and `service_account_description` in the new `apps/provisioning_api/tests/Controller/PreferencesControllerTest.php`
- [X] T007 Create the single migration `apps/service_accounts/lib/Migration/Version1000Date20261226000000.php` with the eight tables, indexes and unique keys exactly as defined in data-model.md: `svcacct_accounts.uid`, `svcacct_accounts.created_by`, `svcacct_accounts.created_at`, `svcacct_accounts.converted_at`, `svcacct_accounts.disabled_by`, `svcacct_accounts.default_scope`, `svcacct_accounts.scan_enabled`, `svcacct_accounts.scan_groups`; `svcacct_managers.id`, `svcacct_managers.account_uid`, `svcacct_managers.manager_type`, `svcacct_managers.manager_id`, `svcacct_managers.added_by`, `svcacct_managers.added_at`; `svcacct_tokens.token_id`, `svcacct_tokens.account_uid`, `svcacct_tokens.created_by`, `svcacct_tokens.created_at`, `svcacct_tokens.lifetime`, `svcacct_tokens.device_name`, `svcacct_tokens.pairing_id`, `svcacct_tokens.carried_over`, `svcacct_tokens.last_rotated_at`, `svcacct_tokens.last_ip`, `svcacct_tokens.reminded_expires`; `svcacct_pairing.id`, `svcacct_pairing.account_uid`, `svcacct_pairing.code_hmac`, `svcacct_pairing.created_by`, `svcacct_pairing.created_at`, `svcacct_pairing.expires_at`, `svcacct_pairing.scope`, `svcacct_pairing.max_devices`, `svcacct_pairing.devices_paired`, `svcacct_pairing.failed_tries`, `svcacct_pairing.state`; `svcacct_delivery.account_uid`, `svcacct_delivery.url`, `svcacct_delivery.set_by`, `svcacct_delivery.set_at`, `svcacct_delivery.proposed_url`, `svcacct_delivery.proposed_by_token`, `svcacct_delivery.proposed_at`; `svcacct_pending.token_id`, `svcacct_pending.account_uid`, `svcacct_pending.secret_enc`, `svcacct_pending.base_hash`, `svcacct_pending.created_at`, `svcacct_pending.attempts`, `svcacct_pending.next_attempt_at`, `svcacct_pending.claimed_until`; `svcacct_dlv_log.id`, `svcacct_dlv_log.account_uid`, `svcacct_dlv_log.token_id`, `svcacct_dlv_log.kind`, `svcacct_dlv_log.created_at`, `svcacct_dlv_log.url`, `svcacct_dlv_log.status`, `svcacct_dlv_log.error`, `svcacct_dlv_log.duration_ms`, `svcacct_dlv_log.excerpt`; `svcacct_scans.id`, `svcacct_scans.account_uid`, `svcacct_scans.token_id`, `svcacct_scans.recipient_uid`, `svcacct_scans.file_id`, `svcacct_scans.file_name`, `svcacct_scans.size`, `svcacct_scans.created_at`. Task-specific addition: the migration must install on SQLite, MySQL/MariaDB, PostgreSQL and Oracle (no nullable-false boolean without default, index names within the platform limits)
- [X] T008 [P] Create the entity and mapper for data-model.md → `svcacct_accounts` in `apps/service_accounts/lib/Db/ServiceAccount.php` and `apps/service_accounts/lib/Db/ServiceAccountMapper.php` (find by uid, list all, list by uids, delete by uid); `svcacct_accounts.disabled_by` is exposed as a typed value restricted to the values data-model.md defines; tests in `apps/service_accounts/tests/Db/ServiceAccountMapperTest.php`
- [X] T009 [P] Create the entity and mapper for data-model.md → `svcacct_managers` in `apps/service_accounts/lib/Db/ManagerAssignment.php` and `apps/service_accounts/lib/Db/ManagerAssignmentMapper.php` (by account, accounts for a user id and a set of group ids, delete by account, delete by manager); `svcacct_managers.manager_type` is exposed as a typed value restricted to the values data-model.md defines; tests in `apps/service_accounts/tests/Db/ManagerAssignmentMapperTest.php`
- [X] T010 [P] Declare the app config keys in `apps/service_accounts/lib/ConfigLexicon.php` with the types and defaults of data-model.md → `Instance policies.enabled`, `Instance policies.max_token_lifetime_days`, `Instance policies.manager_groups`, `Instance policies.delivery_enabled`, `Instance policies.delivery_allowed_hosts`, `Instance policies.scan_max_size_mb`, `Instance policies.scan_formats`, and register the lexicon in `apps/service_accounts/lib/AppInfo/Application.php`
- [X] T011 Create `apps/service_accounts/lib/Service/PolicyService.php` with typed getters for every key of T010 and for data-model.md → `New core values.badge_number_admin_managed`, plus `assertFeatureEnabled()` that throws the exception controllers turn into `403 "Service accounts are turned off"` (management-api.md rule 5); values read outside the range data-model.md defines fall back to the default; tests in `apps/service_accounts/tests/Service/PolicyServiceTest.php`
- [X] T012 Create `apps/service_accounts/lib/Service/AccessService.php` implementing R9: `isPerson`, `isInstanceAdmin`, `isServiceAccountAdmin` (authorized groups for `OCA\ServiceAccounts\Settings\Admin`), `isManagerOf(uid)` (enabled person, inside `Instance policies.manager_groups` when set, assigned directly or through a group; service accounts never qualify, including through groups), and `requireAdmin`, `requireServiceAccountAdmin`, `requireManager(uid)`, `requireManagerOrServiceAccountAdmin(uid)` that all throw one not-found exception; evaluated on every call, no caching across requests; tests in `apps/service_accounts/tests/Service/AccessServiceTest.php` covering every role, a manager who left the manager groups, a disabled manager, a service account in a manager group, and an unknown account giving the same exception as a refused one (FR-003 – FR-007)
- [X] T013 [P] Create `apps/service_accounts/lib/Middleware/PersonOnlyMiddleware.php` (refuses with `404` any request whose session carries `app_password` or whose account is a service account, for every controller not marked as a device controller) and `apps/service_accounts/lib/Middleware/DeviceOnlyMiddleware.php` (refuses with `404` unless the caller is a service account authenticated with one of its own tokens, except on `#[PublicPage]` routes); register both in `apps/service_accounts/lib/AppInfo/Application.php`; the same middleware maps the not-found and feature-off exceptions of T011 and T012 to their fixed responses; tests in `apps/service_accounts/tests/Middleware/PersonOnlyMiddlewareTest.php` and `apps/service_accounts/tests/Middleware/DeviceOnlyMiddlewareTest.php` (FR-005, plan security rule 2)
- [X] T014 [P] Create `apps/service_accounts/lib/TokenScopes.php` with the constants of data-model.md → `Token scopes.service_accounts:self:manage` and `Token scopes.service_accounts:scan:deliver`, and add `service_accounts` to `GrantableApps::EXCLUDED` in `lib/private/Authentication/Token/GrantableApps.php`; extend `tests/lib/Authentication/Token/GrantableAppsTest.php` (R8)
- [X] T015 [P] Create `apps/service_accounts/lib/ResponseDefinitions.php` with the Psalm types for the account, manager, token, pairing-code, access, delivery, log-entry, scan and policy objects of `contracts/management-api.md` and `contracts/device-api.md`
- [X] T016 Create `apps/service_accounts/lib/Service/EventRecorder.php`: one method per event of FR-077 – FR-079 that publishes the Activity event (to the account and its managers, group managers expanded), the notification where FR-078 asks for one, and `CriticalActionPerformedEvent` for the audit log; no method takes a parameter that could carry a token secret or a pairing code; tests in `apps/service_accounts/tests/Service/EventRecorderTest.php` (R19, FR-080)
- [X] T017 [P] Create the Activity classes `apps/service_accounts/lib/Activity/Provider.php`, `apps/service_accounts/lib/Activity/Setting.php`, `apps/service_accounts/lib/Activity/Filter.php` and the notifier `apps/service_accounts/lib/Notification/Notifier.php` with a subject table that later tasks extend; register them in `apps/service_accounts/appinfo/info.xml` and `apps/service_accounts/lib/AppInfo/Application.php`; all text shown as plain text; tests in `apps/service_accounts/tests/Activity/ProviderTest.php` and `apps/service_accounts/tests/Notification/NotifierTest.php`
- [X] T018 [P] Create the frontend base: typed API client in `apps/service_accounts/src/services/api.ts` (OCS base path of the contracts, password-confirmation helper for 🔒 routes), shared types in `apps/service_accounts/src/types.ts`, and the Pinia store in `apps/service_accounts/src/store/accounts.ts`; spec in `apps/service_accounts/src/store/accounts.spec.ts`

**Checkpoint**: Foundation ready. User story implementation can now begin

---

## Phase 3: User Story 1 - Create a service account owned by named managers (Priority: P1) 🎯 MVP

**Goal**: Admins and service-account admins create service accounts with named managers; the accounts are visibly marked, and no interactive sign-in or password is possible, also with the app disabled.

**Independent Test**: quickstart.md Scenario 1: create `warehouse-scanners` with manager `tomasz`; it is listed with a *Service* badge and its manager, `tomasz` is notified and sees it in personal settings, and every sign-in or password route answers exactly as for an unknown account.

### Core: no sign-in, no password (FR-009 – FR-012)

- [X] T019 [US1] In `lib/private/User/Manager.php` make `checkPasswordNoLogging` return `false` for a service account before any backend is asked; extend `tests/lib/User/ManagerTest.php` (R3)
- [X] T020 [US1] In `lib/private/User/Session.php` refuse service accounts in `createSessionToken`, `login` and `loginWithCookie`, leaving `logClientIn` and `tryTokenLogin` working for service tokens; extend `tests/lib/User/SessionTest.php` with: app password typed on the login page opens no session, remembered login refused, basic and bearer token login still work (R3)
- [X] T021 [P] [US1] In `lib/private/User/User.php` make `setPassword` and `canChangePassword` return `false` for a service account, and add `removePassword(string $uid)` to `lib/private/User/Database.php` (empties the stored hash); extend `tests/lib/User/UserTest.php` and `tests/lib/User/DatabaseTest.php` (R3, FR-009)
- [X] T022 [P] [US1] Treat a service account as not found in `core/Controller/LostController.php` (`findUserByIdOrMail`), with the same silent success as an unknown account; extend `tests/Core/Controller/LostControllerTest.php`
- [X] T023 [P] [US1] Treat a service account as having no registered device in `core/Controller/WebAuthnController.php` and `lib/private/Authentication/Login/WebAuthnChain.php`; extend `tests/Core/Controller/WebAuthnControllerTest.php`
- [X] T024 [P] [US1] Refuse to mint an app password for a service account in `core/Controller/ClientFlowLoginController.php`, `core/Service/LoginFlowV2Service.php` and `core/Controller/AppPasswordController.php` (`getAppPassword`); extend `tests/Core/Controller/ClientFlowLoginControllerTest.php`, `tests/Core/Service/LoginFlowV2ServiceUnitTest.php` and `tests/Core/Controller/AppPasswordControllerTest.php` (R3, FR-011)
- [X] T025 [P] [US1] In `lib/private/SubAdmin.php` make `isUserAccessible` return `false` when the target is a service account; extend `tests/lib/SubAdminTest.php` with edit, disable, delete and password attempts by a group admin (R4, FR-012)
- [X] T026 [US1] Create `lib/private/AppFramework/Middleware/Security/ServiceAccountMiddleware.php` (refuses every `#[PasswordConfirmationRequired]` route when the acting account is a service account) and register it in `lib/private/AppFramework/DependencyInjection/DIContainer.php`; tests in `tests/lib/AppFramework/Middleware/Security/ServiceAccountMiddlewareTest.php` including a token that carries `password-unconfirmable` (R4, FR-011)
- [X] T027 [US1] Add one shared self-edit guard to `lib/private/User/ServiceAccounts.php` and use it in `apps/provisioning_api/lib/Controller/UsersController.php` (`editUser`, `editUserMultiValue`) and `apps/settings/lib/Controller/UsersController.php` (`setUserSettings`) so a service account cannot change its own email, password, display name or other identity fields; `password` in `PUT /cloud/users/{id}` is refused for a service account whoever asks; extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php` and `apps/settings/tests/Controller/UsersControllerTest.php` (R4, FR-011)
- [X] T028 [US1] Add `serviceAccount` and `serviceAccountDescription` to the user data in `apps/provisioning_api/lib/Controller/AUserDataOCSController.php` and `apps/provisioning_api/lib/ResponseDefinitions.php`, and a service-accounts filter to the users search in `apps/provisioning_api/lib/Controller/UsersController.php`; regenerate `apps/provisioning_api/openapi.json`; extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php` (FR-013, management-api.md "Additions to existing APIs")
- [X] T029 [US1] Add `tests/lib/User/ServiceAccountSignInTest.php` asserting, for each route of R3 (login chain, app password on the login page, remembered login, WebAuthn start, password reset, both client flows), that the result for a service account is identical to the result for an unknown account, and that it stays so with the `service_accounts` app disabled (FR-010, SC-002, spec edge case)
- [X] T030 [US1] R4 Verify: enumerate the routes in this repository that change identity or security settings and are reachable with a full-access token, and add `tests/lib/User/ServiceAccountSelfEditRoutesTest.php` listing each with its expected refusal for a service account

### App: accounts and managers (FR-001 – FR-008, FR-013)

- [X] T031 [US1] Create `apps/service_accounts/lib/Service/ManagerService.php`: validate a manager list (at least one row of type user; each user exists, is enabled, is not a service account and satisfies `Instance policies.manager_groups`; each group exists), replace an account's assignments in one transaction refusing a change that leaves no individual user, list managers with display names, expand group managers to persons, and report `hasIndividualManager`; rows follow data-model.md → `svcacct_managers.manager_type`, `svcacct_managers.manager_id`, `svcacct_managers.added_by`, `svcacct_managers.added_at`; new managers and existing managers are notified through `EventRecorder`; tests in `apps/service_accounts/tests/Service/ManagerServiceTest.php` (FR-001, FR-007, FR-008, FR-066)
- [X] T032 [US1] Create `apps/service_accounts/lib/Service/AccountService.php`: `create` (feature on; name valid under the ordinary account-name rules and not taken; managers valid; then create the user in `OC\User\Database` without a password, set the marker and description through `OC\User\ServiceAccounts`, set the display name, insert the `svcacct_accounts` row with data-model.md → `svcacct_accounts.uid`, `svcacct_accounts.created_by`, `svcacct_accounts.created_at`, assign managers, record), `update` (display name, description per data-model.md → `New core values.service_account_description`), `get`, `listAll`, `listManagedBy`; the account object matches management-api.md including `canManage`; tests in `apps/service_accounts/tests/Service/AccountServiceTest.php` (FR-001, FR-002, FR-003)
- [X] T033 [US1] Create `apps/service_accounts/lib/Controller/AccountController.php` with `GET /accounts`, `POST /accounts` (🔒 ⏻), `GET /accounts/{uid}`, `PUT /accounts/{uid}`, `PUT /accounts/{uid}/managers` (🔒 ⏻) per `contracts/management-api.md`, `#[ApiRoute]` and `#[PasswordConfirmationRequired(strict: true)]` where marked; tests in `apps/service_accounts/tests/Controller/AccountControllerTest.php` covering: only-group managers rejected, ineligible manager rejected, a non-admin gets an empty list and `404` on create and detail, a manager sees only their accounts, a manager cannot change managers, display name or description (acceptance scenarios 1, 2, 5, 6)
- [X] T034 [P] [US1] Create the settings classes `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings` with an empty authorized-config list), `apps/service_accounts/lib/Settings/AdminSection.php`, `apps/service_accounts/lib/Settings/Personal.php`, `apps/service_accounts/lib/Settings/PersonalSection.php` (personal section shown only to persons who manage at least one account) and register them in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/Settings/AdminTest.php` and `apps/service_accounts/tests/Settings/PersonalTest.php` (FR-074)
- [X] T035 [P] [US1] Add the subjects "You manage the service account {name}" and "The managers of {name} changed" to `apps/service_accounts/lib/Notification/Notifier.php` and the matching activity subjects to `apps/service_accounts/lib/Activity/Provider.php`; extend `apps/service_accounts/tests/Notification/NotifierTest.php` (FR-008, FR-078)
- [X] T036 [P] [US1] Create the commands `apps/service_accounts/lib/Command/Create.php` and `apps/service_accounts/lib/Command/ListAccounts.php` per `contracts/occ-commands.md` (same validation as the API, never print a secret or code), register them in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/Command/CreateTest.php` and `apps/service_accounts/tests/Command/ListAccountsTest.php`

### Frontend

- [X] T037 [P] [US1] Build the admin page `apps/service_accounts/src/views/AdminServiceAccounts.vue` with the account list (name, description, managers, enabled, warning when no individual manager) and the create dialog `apps/service_accounts/src/components/NewAccountDialog.vue` (uid, display name, description, manager picker for users and groups, server validation messages); specs `apps/service_accounts/src/views/AdminServiceAccounts.spec.ts` and `apps/service_accounts/src/components/NewAccountDialog.spec.ts`
- [X] T038 [P] [US1] Build the personal page `apps/service_accounts/src/views/PersonalServiceAccounts.vue` (accounts I manage) and the account page shell `apps/service_accounts/src/views/AccountPage.vue` (details, managers, placeholders for the sections added by later stories, sub-resources hidden when `canManage` is false) with the manager editor `apps/service_accounts/src/components/ManagersEditor.vue` for service-account admins; specs beside each file
- [X] T039 [US1] In the Accounts list show the *Service* badge and managers and hide the password field for service accounts: `apps/settings/src/sections/account-management/components/Users/UserRow.vue`, `apps/settings/src/sections/account-management/components/Users/EditUserDialog.vue`, `apps/settings/src/sections/account-management/components/Users/UserFormFields.vue`, `apps/settings/src/sections/account-management/store/users.ts`; extend `UserRow.spec.ts` and `EditUserDialog.spec.ts` in the same directory (FR-013)
- [X] T040 [US1] Add the *Service* filter to the Accounts navigation in `apps/settings/src/sections/account-management/views/UserManagementNavigation.vue` and `apps/settings/src/sections/account-management/router/routes.ts`, loading through the filter of T028; extend `UserManagementNavigation.spec.ts` and `routes.spec.ts` (acceptance scenario 7)

**Checkpoint**: User Story 1 is fully functional and testable on its own (plan slices 1 and 2)

---

## Phase 4: User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

**Goal**: Managers issue named, scoped, expiring tokens, see every credential of the account in one list, are reminded before expiry, renew with one click and revoke at once.

**Independent Test**: quickstart.md Scenario 2: issue a token, use it on WebDAV and OCS, see last used and last IP, rotate it (expiry unchanged), renew, revoke, let one expire, get the 7-day reminder once, and get `404` for another account's token.

### Core token additions

- [X] T041 [US2] In `lib/private/Authentication/Token/PublicKeyTokenMapper.php` (`invalidateExpired`) and `lib/private/Authentication/Token/PublicKeyTokenProvider.php` (`invalidateOldTokens`) keep expired tokens of service accounts for data-model.md → `New core values.token_auth_expired_service_token_retention` instead of the ordinary retention, and document the key in `config/config.sample.php`; extend `tests/lib/Authentication/Token/PublicKeyTokenMapperTest.php` and `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` (R5, FR-029)
- [X] T042 [P] [US2] Create `lib/private/Authentication/Events/TokenActivityUpdatedEvent.php` (token, remote address) and dispatch it from `updateTokenActivity` in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` only when the activity is actually written; extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` (R5)
- [X] T043 [P] [US2] Create `lib/private/Authentication/Events/AppPasswordRotatedEvent.php` (token, no secret) and dispatch it from `rotateAppPassword` in `core/Controller/AppPasswordController.php`; assert there that rotation leaves `expires` unchanged; extend `tests/Core/Controller/AppPasswordControllerTest.php` (R7, FR-026, FR-027)
- [X] T044 [P] [US2] Let `getAppIds` in `lib/private/Authentication/Token/GrantableApps.php` take an optional target user so scopes are validated against the apps enabled for the service account, not for the acting manager; extend `tests/lib/Authentication/Token/GrantableAppsTest.php` (R8)

### App: tokens (FR-020 – FR-030)

- [X] T045 [P] [US2] Create the entity and mapper for data-model.md → `svcacct_tokens` in `apps/service_accounts/lib/Db/TokenMeta.php` and `apps/service_accounts/lib/Db/TokenMetaMapper.php` (find by account and token id, list by account, delete by token id, delete by account, delete rows whose `authtoken` row is gone, find tokens due for a reminder); tests in `apps/service_accounts/tests/Db/TokenMetaMapperTest.php`
- [X] T046 [US2] Create `apps/service_accounts/lib/Service/TokenService.php`: `issue` (name within the limit stated in the rules of data-model.md → `svcacct_tokens`; scopes validated through `TokenScopes` and T044; expiry capped at `Instance policies.max_token_lifetime_days` with a `capped` flag; `authtoken` row created as a permanent token without stored password and always with an expiry; metadata row with `svcacct_tokens.created_by`, `svcacct_tokens.created_at`, `svcacct_tokens.lifetime`; secret returned once), `list` (active and expired-but-renewable, with name, scope, expiry and last use from `authtoken`), `renew` (also for an expired token via `ExpiredTokenException::getToken()`; expiry = now + `svcacct_tokens.lifetime` capped by the current maximum; secret untouched; clears `svcacct_tokens.reminded_expires`), `revoke` (deletes the `authtoken` row and the metadata); every method resolves the token by (account, id) and checks data-model.md → `svcacct_tokens.account_uid` against `authtoken.uid`; each action is recorded through `EventRecorder`; tests in `apps/service_accounts/tests/Service/TokenServiceTest.php` (FR-020 – FR-025, FR-029)
- [X] T047 [US2] Create `apps/service_accounts/lib/Controller/TokenController.php` with `GET /accounts/{uid}/tokens`, `POST /accounts/{uid}/tokens` (🔒 ⏻), `POST /accounts/{uid}/tokens/{id}/renew` (⏻), `DELETE /accounts/{uid}/tokens/{id}` per `contracts/management-api.md`; tests in `apps/service_accounts/tests/Controller/TokenControllerTest.php` covering: secret only in the create response, cap reported, token id of account B under account A's path and under B's path by a non-manager both `404`, service-account admin who is not a manager `404`, revoke works with the feature off, issue and renew refused with the feature off (acceptance scenarios 1, 2, 5, 6, 8)
- [X] T048 [P] [US2] Create the listeners `apps/service_accounts/lib/Listener/TokenActivityListener.php` (stores data-model.md → `svcacct_tokens.last_ip` for tokens of service accounts only), `apps/service_accounts/lib/Listener/TokenRotatedListener.php` (sets `svcacct_tokens.last_rotated_at`, records "rotated") and `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` (on `OCP\Authentication\Events\TokenInvalidatedEvent` deletes the metadata row), registered in `apps/service_accounts/lib/AppInfo/Application.php`; tests in `apps/service_accounts/tests/Listener/` one file per listener
- [X] T049 [P] [US2] Create `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` (daily): for every unexpired token expiring within 7 days whose `svcacct_tokens.reminded_expires` differs from its current expiry, notify every manager and send the email (`IMailer`, `IEMailTemplate`) naming the token and date with a link to renew, then store the expiry in `svcacct_tokens.reminded_expires`; add the notifier subject in `apps/service_accounts/lib/Notification/Notifier.php`; register the job in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/BackgroundJob/ExpiryReminderJobTest.php` including "second run sends nothing" and "renewed token is reminded again" (FR-028)
- [X] T050 [P] [US2] Create `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily) with its first duty: delete `svcacct_tokens` rows whose token was removed by core; register it in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php` (R5)
- [X] T051 [US2] Add `apps/service_accounts/tests/Controller/TokenCannotManageTest.php`: with a service token (full access and scoped), every management route of T033 and T047 answers `404`, and an expired token is rejected by core on OCS and WebDAV (acceptance scenarios 3 and 9, FR-005, FR-021)

### Frontend

- [X] T052 [US2] Let `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` accept extra grants and a target account through props (default behaviour unchanged for personal app passwords) so the service-account page can add the grants of data-model.md → `Token scopes.service_accounts:self:manage` and `Token scopes.service_accounts:scan:deliver`; extend `apps/settings/src/sections/authtokens/components/AuthTokenAccessDialog.spec.ts` (R8, FR-020, FR-030)
- [X] T053 [US2] Build `apps/service_accounts/src/components/TokenList.vue` (name, scope, created by, created at, expires at, state, last used, last IP, device name, carried-over mark; Renew and Revoke per row; device names as plain text) and `apps/service_accounts/src/components/NewTokenDialog.vue` (name, the imported picker with *Everything this account can reach* first and default, expiry in days, secret shown once with copy, capped notice), mounted in `apps/service_accounts/src/views/AccountPage.vue`; specs beside each component

**Checkpoint**: User Stories 1 and 2 work together as the minimum useful product (plan slices 1–3)

---

## Phase 5: User Story 3 - Managers give the account access to their team's folders (Priority: P2)

**Goal**: Managers see what is shared with the account and add it to groups they belong to; everyone can find the account in the sharing dialog.

**Independent Test**: quickstart.md Scenario 3: `tomasz` adds the account to `Warehouse Hall 3` and a folder shared with that group is reachable with a token; `Finance` and `admin` are not offered and are refused on a direct request; the account shows in sharing search with description and *Service* badge.

- [X] T054 [US3] Create `apps/service_accounts/lib/Service/GroupAccessService.php`: `addableGroups(manager)` per R17 (the acting manager's groups minus `admin`, groups authorized for any delegated settings class, groups named in `Instance policies.manager_groups` or holding the service-accounts delegation, groups excluded from sharing; empty when group sharing is off), `addGroup` (re-applies the same filter, then `IGroup::addUser`), `removeGroup` (any group of the account), `listGroups`, and `listShares` (folders shared directly with the account: path, owner, permissions); changes recorded through `EventRecorder`; tests in `apps/service_accounts/tests/Service/GroupAccessServiceTest.php` including an instance admin who is a manager adding `admin` through this service being refused (FR-016 – FR-018, SC-012)
- [X] T055 [US3] Create `apps/service_accounts/lib/Controller/AccessController.php` with `GET /accounts/{uid}/access`, `POST /accounts/{uid}/groups` (⏻), `DELETE /accounts/{uid}/groups/{groupId}` per `contracts/management-api.md`; tests in `apps/service_accounts/tests/Controller/AccessControllerTest.php` (acceptance scenarios 1 – 4, and removal of a group the manager has left)
- [X] T056 [P] [US3] In `lib/private/Collaboration/Collaborators/UserPlugin.php` add `isServiceAccount: true` and the description as `subline` to user results that are service accounts, and update the sharee types in `apps/files_sharing/lib/ResponseDefinitions.php` and `apps/files_sharing/openapi.json`; tests in the new `tests/lib/Collaboration/Collaborators/UserPluginTest.php` (FR-014)
- [X] T057 [P] [US3] Show the *Service* badge and the description wherever account search results are rendered in sharing: `apps/files_sharing/src/components/SharingInput.vue` and `apps/files_sharing/src/components/UnifiedShareEntry.vue`, with the badge decided in `apps/files_sharing/src/utils/AccountIcon.ts`; extend `apps/files_sharing/src/utils/AccountIcon.spec.ts` and `apps/files_sharing/src/components/UnifiedShareEntry.spec.ts`; check the public share page and embedded pickers that reuse these components (acceptance scenario 5)
- [X] T058 [P] [US3] Build `apps/service_accounts/src/components/AccessSection.vue` (shares list, groups with Remove, *Add to group* offering only `addableGroups`), mounted in `apps/service_accounts/src/views/AccountPage.vue`; spec `apps/service_accounts/src/components/AccessSection.spec.ts`
- [X] T059 [P] [US3] Extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php` to assert that an instance admin can add a service account to and remove it from any group through the existing routes and a group admin cannot (FR-019, acceptance scenario 6)

**Checkpoint**: User Story 3 works on top of Stories 1 and 2

---

## Phase 6: User Story 4 - Pair a device with a short code (Priority: P2)

**Goal**: A manager creates a 6-digit code for a number of devices; each device exchanges account name, code and device name for its own listed token.

**Independent Test**: quickstart.md Scenario 4: a code for 2 devices pairs two devices and refuses a third; five wrong codes use a code up and notify the managers; all refusals are identical; 100 parallel requests never exceed the limits, on SQLite and PostgreSQL.

- [X] T060 [P] [US4] Create the entity and mapper for data-model.md → `svcacct_pairing` in `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php` (active row of an account read with `forUpdate()`, latest row of an account, delete by account, delete rows that left `active` more than 30 days ago); `svcacct_pairing.state` is exposed as a typed value restricted to the values data-model.md defines, with `expired` derived from `svcacct_pairing.expires_at`; tests in `apps/service_accounts/tests/Db/PairingCodeMapperTest.php`
- [X] T061 [US4] Create `apps/service_accounts/lib/Service/PairingService.php` per R10: `create` (6 digits from `ISecureRandom`; only data-model.md → `svcacct_pairing.code_hmac` is stored; `svcacct_pairing.max_devices`, `svcacct_pairing.scope` defaulting to `svcacct_accounts.default_scope`, `svcacct_pairing.expires_at`; marks the previous active code replaced in the same transaction), `replace` (same settings as the last code), `cancel`, `status` (never the code), and `pair(account, code, deviceName)`: one transaction on the row lock that checks feature, account enabled, state, expiry, `svcacct_pairing.failed_tries` and `svcacct_pairing.devices_paired`, compares in constant time, then either counts the wrong try (used up at the limit, managers notified) or counts the device and creates the token through `TokenService` with `svcacct_tokens.device_name`, `svcacct_tokens.pairing_id` and the maximum lifetime; the unknown-account path computes the same HMAC; all failures throw one exception; device name cleaned per FR-038 to fit `svcacct_tokens.device_name`; tests in `apps/service_accounts/tests/Service/PairingServiceTest.php` covering every transition listed under data-model.md → `svcacct_pairing` and that no transition leaves a non-active state (FR-031 – FR-039)
- [X] T062 [US4] Create `apps/service_accounts/lib/Controller/PairingCodeController.php` with `GET`, `POST` (🔒 ⏻), `POST …/replace` (🔒 ⏻) and `DELETE /accounts/{uid}/pairing-code` per `contracts/management-api.md`; the code appears only in the create and replace responses; tests in `apps/service_accounts/tests/Controller/PairingCodeControllerTest.php`
- [X] T063 [US4] Create `apps/service_accounts/lib/Controller/PairController.php` with `POST /pair` per `contracts/device-api.md`: `#[PublicPage]`, `#[AnonRateLimit(limit: 120, period: 600)]`, no brute-force protection attribute, `400` for a malformed code or empty device name decided before any lookup, otherwise `200` or the fixed `403 "Pairing failed"`; tests in `apps/service_accounts/tests/Controller/PairControllerTest.php` asserting identical status and body for unknown account, disabled account, feature off, no active code, used-up, expired, replaced, wrong code and device limit reached (FR-036, FR-037, FR-039)
- [X] T064 [P] [US4] Add the subjects "pairing code used up", "device paired" and "pairing code created" to `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Activity/Provider.php` (never containing the code); extend their tests (FR-035, FR-077, FR-078)
- [X] T065 [US4] Add the concurrency test `apps/service_accounts/tests/Service/PairingServiceConcurrencyTest.php` (database group): 100 simultaneous attempts on one code, mixed right and wrong, never pair more devices than allowed and never evaluate more than 5 wrong tries; must pass with `./autotest.sh sqlite` and `./autotest.sh pgsql` (FR-034, SC-006)
- [X] T066 [US4] Extend `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` to remove pairing rows 30 days after they left `active` (data-model.md → `svcacct_pairing.state`); extend `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php`
- [X] T067 [P] [US4] Build `apps/service_accounts/src/components/PairingSection.vue` (status of the current code, *Pair a device* with device count 1–50 and scope picker preselecting the account's default scope, code shown once in a printable view, *Replace*, *Cancel*), mounted in `apps/service_accounts/src/views/AccountPage.vue`; spec `apps/service_accounts/src/components/PairingSection.spec.ts`

**Checkpoint**: User Story 4 works on top of Stories 1 and 2

---

## Phase 7: User Story 5 - Cut access: disable and delete (Priority: P2)

**Goal**: Disabling stops every credential at once without destroying it; deleting removes everything; an account never silently loses its last individual manager.

**Independent Test**: quickstart.md Scenario 5: disable an account with three tokens and an open code (all refused within a minute), re-enable (tokens work again), admin-disable (manager cannot re-enable), delete (all eight tables empty for it), delete the only manager's account (admins notified).

- [X] T068 [US5] In `lib/private/User/Session.php` (`checkTokenCredentials`) refuse a token of a disabled service account without deleting it; extend `tests/lib/User/SessionTest.php` with "disabled, refused, token still exists, re-enabled, accepted" (R6, FR-063)
- [X] T069 [US5] Add `setEnabled(uid, bool, actor)` to `apps/service_accounts/lib/Service/AccountService.php`: disabling always allowed for managers and instance admins and writes data-model.md → `svcacct_accounts.disabled_by`; enabling needs the feature on and follows the state rules stated under data-model.md → `svcacct_accounts` (only an instance admin clears an admin disable); uses `IUser::setEnabled`; recorded through `EventRecorder`; extend `apps/service_accounts/tests/Service/AccountServiceTest.php` (FR-063, FR-064)
- [X] T070 [US5] Add `PUT /accounts/{uid}/enabled` to `apps/service_accounts/lib/Controller/AccountController.php` per `contracts/management-api.md` (`403` for a manager when an admin disabled the account); extend `apps/service_accounts/tests/Controller/AccountControllerTest.php` (acceptance scenarios 1 – 3)
- [X] T071 [P] [US5] Create `apps/service_accounts/lib/Listener/UserEnabledStateListener.php` on `UserChangedEvent` (`enabled`): when a service account is disabled or enabled outside the app (Accounts list, provisioning API, `occ user:disable`) record `admin` in, or clear, `svcacct_accounts.disabled_by`; register it in `apps/service_accounts/lib/AppInfo/Application.php`; tests in `apps/service_accounts/tests/Listener/UserEnabledStateListenerTest.php` (R6, occ-commands.md "Existing commands")
- [X] T072 [P] [US5] Create `apps/service_accounts/lib/Listener/UserDeletedListener.php` implementing the "Deletion cascade" of data-model.md: for a deleted service account remove its rows in all eight app tables; for a deleted person remove their `svcacct_managers` rows and `svcacct_scans` rows as recipient and, when an account is left without an individual manager, notify instance admins and service-account admins; register it; tests in `apps/service_accounts/tests/Listener/UserDeletedListenerTest.php` (FR-065, FR-066)
- [X] T073 [P] [US5] Create `apps/service_accounts/lib/Listener/GroupDeletedListener.php`: remove `svcacct_managers` rows naming the group and remove it from data-model.md → `svcacct_accounts.scan_groups` and `Instance policies.manager_groups`; register it; tests in `apps/service_accounts/tests/Listener/GroupDeletedListenerTest.php`
- [X] T074 [P] [US5] Add the subjects "account disabled", "account re-enabled" and "{name} has no individual manager" to `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Activity/Provider.php`; extend their tests (FR-066, FR-077)
- [X] T075 [P] [US5] Extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php` and `apps/settings/tests/Controller/UsersControllerTest.php` to assert that only an instance admin can delete a service account (group admins and managers refused) (FR-065)
- [X] T076 [P] [US5] Add the disable and enable control with the "disabled by an administrator" state to `apps/service_accounts/src/views/AccountPage.vue` and the disabled state to `apps/service_accounts/src/views/AdminServiceAccounts.vue`; extend their specs

**Checkpoint**: User Story 5 works on top of Stories 1 and 2 (plan slice 4 together with Story 3)

---

## Phase 8: User Story 6 - Convert an existing shared account (Priority: P3)

**Goal**: An instance admin converts an ordinary account in place: files, shares, groups and app passwords stay; the password and every interactive sign-in are removed; old app passwords become listed, expiring tokens.

**Independent Test**: quickstart.md Scenario 6: convert `scanner` with a password, a browser session and two app passwords; the session ends, sign-in is refused, both app passwords still work after more than 5 minutes, are listed as carried over with an expiry and can be revoked.

- [X] T077 [US6] Add `clearPassword(IToken $token)` to `lib/private/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/Authentication/Token/Manager.php` (removes the stored login password and its hash from an app password so it is not marked invalid after the account's password is gone); extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` and `tests/lib/Authentication/Token/ManagerTest.php` (R7)
- [X] T078 [US6] Create `apps/service_accounts/lib/Service/ConversionService.php` per R18: `preview(uid)` (groups, number of app passwords, blocking reasons) and `convert(uid, description, managers, actor)`; all preconditions checked before any change (feature on; account in `OC\User\Database`; not already a service account; not admin, not holding delegated administration, not group admin; valid managers through `ManagerService`); steps in the order of R18 with the marker first; removes password, session tokens, remembered logins, WebAuthn devices and second-factor state (R18 Verify: find the core call that clears all provider state); for each remaining app password `clearPassword`, expiry = now + maximum lifetime, metadata row with data-model.md → `svcacct_tokens.carried_over` and `svcacct_tokens.lifetime`; writes data-model.md → `svcacct_accounts.converted_at` and `svcacct_accounts.created_by`; records through `EventRecorder`; tests in `apps/service_accounts/tests/Service/ConversionServiceTest.php` covering each blocking reason, "nothing changed on refusal", and "marker set even if a later step fails" (FR-067 – FR-071)
- [X] T079 [US6] Add `GET /accounts/convert/{uid}` (A, ⏻) and `POST /accounts/convert` (A, 🔒 ⏻) to `apps/service_accounts/lib/Controller/AccountController.php` per `contracts/management-api.md`; extend `apps/service_accounts/tests/Controller/AccountControllerTest.php` with: service-account admin who is not an instance admin gets `404`, blocking reasons returned as `400`, no route converts back (acceptance scenarios 3, 4, 6; FR-072)
- [X] T080 [P] [US6] Create `apps/service_accounts/lib/Command/Convert.php` per `contracts/occ-commands.md` (`--manager` required, `--manager-group`, `--description`, `--dry-run`, exit code `1` and no change without a manager), registered in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/Command/ConvertTest.php` (acceptance scenario 5)
- [X] T081 [P] [US6] Add the *Convert to service account* action for instance admins in `apps/settings/src/sections/account-management/components/Users/UserRowActions.vue`, opening the new `apps/settings/src/sections/account-management/components/Users/ConvertToServiceAccountDialog.vue` (preview of groups and app-password count, blocking reasons, statement that the named managers will be able to act as the account, description, manager picker, password confirmation); not offered for service accounts; spec `ConvertToServiceAccountDialog.spec.ts` in the same directory (FR-070, FR-072)
- [X] T082 [US6] Add `apps/service_accounts/tests/Service/ConversionCarriedOverTest.php` (database group): after conversion the carried-over app passwords authenticate, stay valid past the periodic password re-check, appear in `TokenService::list` with `carriedOver`, and follow renew, revoke, reminder and disable like issued tokens (FR-071, acceptance scenarios 1 and 2)

**Checkpoint**: User Story 6 works on top of Stories 1 and 2 (plan slice 6)

---

## Phase 9: User Story 7 - Automatic rotation with delivery to the integration (Priority: P3)

**Goal**: With a confirmed delivery URL every token gets a new secret every 30 days, posted to the URL; the old secret works until delivery succeeded; every attempt is logged; no request reaches an unapproved internal address.

**Independent Test**: quickstart.md Scenario 7: public HTTPS URL accepted, loopback URL refused until approved, test delivery logged, a due token rotated and delivered, a failing receiver leaves the old secret valid, a redirect to an internal address is not followed, an echoed secret is masked, a token's proposal stays pending until confirmed.

### Core

- [X] T083 [US7] Add `replaceSecret(IToken $token, string $newSecret)` to `lib/private/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/Authentication/Token/Manager.php`: only for tokens without a stored password, new key pair and hash, `expires` untouched, token cache invalidated for the old hash; extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` and `tests/lib/Authentication/Token/ManagerTest.php` (R7, FR-027)

### App: destinations and client (FR-041, FR-042)

- [X] T084 [P] [US7] Create `apps/service_accounts/lib/Service/DestinationValidator.php` implementing the per-hop rule of R11 (scheme, no user-info, resolve the host, classify every address with `OC\Net\IpAddressClassifier`, exact `host:port` match against data-model.md → `Instance policies.delivery_allowed_hosts`), returning the validated addresses or one of the reasons `not_https`, `destination_needs_approval`, `invalid_url`; tests in `apps/service_accounts/tests/Service/DestinationValidatorTest.php` with public, private, loopback, link-local, IPv6, mixed-resolution and IP-literal cases
- [X] T085 [US7] Create `apps/service_accounts/lib/Service/DeliveryClient.php` per R11: validates each hop with `DestinationValidator`, pins the connection to the validated addresses, follows at most 3 redirects itself, 10 s timeout, any 2xx is success, reads the response up to the excerpt size, contacts approved internal destinations directly and not through the instance proxy, and returns status, error class (values of data-model.md → `svcacct_dlv_log.error`), duration and body; does not rely on `allow_local_address` or `allow_local_remote_servers`; tests in `apps/service_accounts/tests/Service/DeliveryClientTest.php` covering a redirect to an unapproved internal address, a fourth redirect, and a host that resolves differently between validation and connection (SC-009)

### App: storage

- [X] T086 [P] [US7] Create the entity and mapper for data-model.md → `svcacct_delivery` in `apps/service_accounts/lib/Db/DeliverySetting.php` and `apps/service_accounts/lib/Db/DeliverySettingMapper.php`; tests in `apps/service_accounts/tests/Db/DeliverySettingMapperTest.php`
- [X] T087 [P] [US7] Create the entity and mapper for data-model.md → `svcacct_pending` in `apps/service_accounts/lib/Db/PendingDelivery.php` and `apps/service_accounts/lib/Db/PendingDeliveryMapper.php` (due rows by `svcacct_pending.next_attempt_at`, claim with a guarded update of `svcacct_pending.claimed_until`, delete by token, delete by account, count by account); tests in `apps/service_accounts/tests/Db/PendingDeliveryMapperTest.php` including "two workers, one claim"
- [X] T088 [P] [US7] Create the entity and mapper for data-model.md → `svcacct_dlv_log` in `apps/service_accounts/lib/Db/DeliveryLogEntry.php` and `apps/service_accounts/lib/Db/DeliveryLogEntryMapper.php` (paged newest first by account, delete older than 90 days, delete by account); `svcacct_dlv_log.kind` is exposed as a typed value restricted to the values data-model.md defines; tests in `apps/service_accounts/tests/Db/DeliveryLogEntryMapperTest.php`

### App: services, jobs, routes (FR-040, FR-043 – FR-052)

- [X] T089 [US7] Create `apps/service_accounts/lib/Service/DeliveryService.php`: `setUrl` (feature and `Instance policies.delivery_enabled` on; destination rule; writes data-model.md → `svcacct_delivery.url`, `svcacct_delivery.set_by`, `svcacct_delivery.set_at`; drops the account's pending deliveries; announces to the other managers), `removeUrl`, `propose(tokenId, url)` (writes `svcacct_delivery.proposed_url`, `svcacct_delivery.proposed_by_token`, `svcacct_delivery.proposed_at`; never touches `svcacct_delivery.url`; notifies managers), `confirmProposal` (re-checks the destination rule), `rejectProposal`, `sendTest` (payload of `contracts/delivery-payload.md` with no real secret, confirmed URL only), `log` (paged), and `writeLog` which masks the secret and its URL-encoded and base64 forms before cutting the body to the size of data-model.md → `svcacct_dlv_log.excerpt`; tests in `apps/service_accounts/tests/Service/DeliveryServiceTest.php` including an echoed secret that straddles the cut (FR-040, FR-043, FR-048, FR-049, R13)
- [X] T090 [US7] Create `apps/service_accounts/lib/Service/RotationService.php` per R12: `enqueueDue()` (enabled accounts with a confirmed URL, feature and delivery on, unexpired tokens whose `svcacct_tokens.last_rotated_at` or creation is older than 30 days and that have no pending row; new secret stored through `ICrypto` in data-model.md → `svcacct_pending.secret_enc` with `svcacct_pending.base_hash`) and `deliver(pending)` (payload of `contracts/delivery-payload.md`; on 2xx, only if the token exists, is unexpired, its hash equals `svcacct_pending.base_hash` and the account is enabled, call `replaceSecret`, delete the row, set `svcacct_tokens.last_rotated_at`; on failure raise `svcacct_pending.attempts` and set `svcacct_pending.next_attempt_at` by the schedule 1, 5, 15, 60 minutes then hourly; 24 hours after `svcacct_pending.created_at` delete the row, notify managers, record); the undelivered secret never authenticates; expiry never changes; tests in `apps/service_accounts/tests/Service/RotationServiceTest.php` (FR-044 – FR-047, acceptance scenarios 5, 6, 10)
- [X] T091 [P] [US7] Create `apps/service_accounts/lib/BackgroundJob/RotationJob.php` (daily, calls `enqueueDue`) and `apps/service_accounts/lib/BackgroundJob/DeliveryJob.php` (every 5 minutes, claims and delivers due rows), registered in `apps/service_accounts/appinfo/info.xml`; tests in `apps/service_accounts/tests/BackgroundJob/RotationJobTest.php` and `apps/service_accounts/tests/BackgroundJob/DeliveryJobTest.php`
- [X] T092 [US7] Drop pending deliveries on every exit path of data-model.md → `svcacct_pending` ("Removed on"): token revoked or removed (`apps/service_accounts/lib/Listener/TokenInvalidatedListener.php`), token self-rotated (`apps/service_accounts/lib/Listener/TokenRotatedListener.php`), account disabled (`apps/service_accounts/lib/Service/AccountService.php` and `apps/service_accounts/lib/Listener/UserEnabledStateListener.php`), account deleted (`apps/service_accounts/lib/Listener/UserDeletedListener.php`), delivery or feature switched off (`apps/service_accounts/lib/Service/RotationService.php`); extend the tests of each class (FR-025, FR-047)
- [X] T093 [US7] Create `apps/service_accounts/lib/Controller/DeliveryController.php` with `GET`, `PUT` (🔒 ⏻), `DELETE /accounts/{uid}/delivery`, `POST …/delivery/confirm` (🔒 ⏻), `DELETE …/delivery/proposal`, `POST …/delivery/test` (⏻, 5 per 5 minutes per caller), `GET …/delivery/log` per `contracts/management-api.md`; tests in `apps/service_accounts/tests/Controller/DeliveryControllerTest.php` (acceptance scenarios 1 – 4, 8, 11)
- [X] T094 [US7] Create `apps/service_accounts/lib/Controller/SelfServiceController.php` (device controller, `#[TokenScope]` with `service_accounts:self:manage`) with `GET /self`, `GET /self/delivery-log`, `POST /self/delivery-url` (`202`, 5 per hour per account), `POST /self/test-delivery` (5 per 5 minutes per account) per `contracts/device-api.md`; no route takes an account name and no response carries a secret; tests in `apps/service_accounts/tests/Controller/SelfServiceControllerTest.php` including a scoped token without the grant being refused and a person being refused (FR-030, FR-051)
- [X] T095 [P] [US7] Extend `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` to delete delivery log rows older than 90 days; extend `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php` (FR-050)
- [X] T096 [P] [US7] Add the subjects "delivery URL proposed / confirmed / changed / removed" and "delivery failed for 24 hours" to `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Activity/Provider.php`; URLs shown as plain text; extend their tests (FR-077, FR-078)
- [X] T097 [P] [US7] Build `apps/service_accounts/src/components/DeliverySection.vue` (URL with the three refusal reasons explained, pending proposal with *Confirm* and *Reject*, number of secrets waiting, *Send test delivery*, hidden when delivery is off instance-wide) and `apps/service_accounts/src/components/DeliveryLog.vue` (time, kind, URL, status or error, duration, excerpt as plain text), mounted in `apps/service_accounts/src/views/AccountPage.vue`; specs beside each component

**Checkpoint**: User Story 7 works on top of Stories 1 and 2 (plan slice 7)

---

## Phase 10: User Story 8 - Scan to me (Priority: P3)

**Goal**: A device using a service account uploads a scan for a person named by username or badge number into that person's Scans folder, lists the scans it just delivered for them and downloads one for *Print again*, and can reach nothing else.

**Independent Test**: quickstart.md Scenario 8: upload lands in `aydin`'s Scans folder with an Activity entry and returns her display name; recent scans lists only what the same token delivered in the last 30 minutes; every refusal is the same `404`; wrong format, size and quota are refused with nothing written; a scan-only token cannot `PROPFIND` anything.

### Core: badge number and file access

- [X] T098 [US8] Add `PROPERTY_BADGE_NUMBER` to `lib/public/Accounts/IAccountManager.php` (with `@since`) and handle it in `lib/private/Accounts/AccountManager.php`: default scope private, normalisation and validation per data-model.md → `User-level values.badge_number`, refusal when another account holds the value; extend `tests/lib/Accounts/AccountManagerTest.php` (R15, FR-060)
- [X] T099 [US8] Enforce data-model.md → `New core values.badge_number_admin_managed` where self-edits arrive, through one helper used by `apps/settings/lib/Controller/UsersController.php` and `apps/provisioning_api/lib/Controller/UsersController.php` (which also gains `badge_number` as an editable field); regenerate `apps/provisioning_api/openapi.json`; extend `apps/settings/tests/Controller/UsersControllerTest.php` and `apps/provisioning_api/tests/Controller/UsersControllerTest.php` (FR-060)
- [X] T100 [P] [US8] Add the *Badge number* field to personal info: `apps/settings/lib/Settings/Personal/ProfileContact.php` (initial state, read-only flag when admin-managed) and a new `apps/settings/src/sections/profile-contact/components/BadgeNumberSection.vue` used by `apps/settings/src/sections/profile-contact/ProfileContactSettings.vue`, and to the Accounts list editor `apps/settings/src/sections/account-management/components/Users/EditUserDialog.vue`; spec `BadgeNumberSection.spec.ts`; tests in the new `apps/settings/tests/Settings/Personal/ProfileContactTest.php`
- [X] T101 [P] [US8] Add `withFilesystemAccess(\Closure $callback)` to `lib/private/Lockdown/LockdownManager.php`, lifting the file-system block of a scoped token for the duration of one call and restoring it also on exceptions; extend `tests/lib/Lockdown/LockdownManagerTest.php` (R8)

### App: settings and recipients (FR-053, FR-058 – FR-061)

- [X] T102 [P] [US8] Create `apps/service_accounts/lib/Service/ScansFolderService.php`: get and set data-model.md → `User-level values.scans_folder` (refuse a path that is not a folder in the person's home storage that they own, or is a shared or external mount), and `resolveForDelivery(recipient)` that re-checks the same rule, recreates a missing folder at the chosen path and falls back to the default when the path is no longer inside the person's own files; tests in `apps/service_accounts/tests/Service/ScansFolderServiceTest.php` (FR-059, R16)
- [X] T103 [P] [US8] Create `apps/service_accounts/lib/Service/RecipientResolver.php`: resolve by username or by badge number (whole value, exact, case rule of data-model.md → `User-level values.badge_number`, exactly one match); refuse with one exception when the feature or data-model.md → `svcacct_accounts.scan_enabled` is off, the person is unknown, disabled, a service account, or outside data-model.md → `svcacct_accounts.scan_groups`; no method lists or searches badge numbers; tests in `apps/service_accounts/tests/Service/RecipientResolverTest.php` including duplicate badge numbers (FR-058, FR-061)
- [X] T104 [US8] Create `apps/service_accounts/lib/Controller/ScanSettingsController.php` with `PUT /accounts/{uid}/scan-to-me` (M, ⏻ when enabling; writes `svcacct_accounts.scan_enabled` and `svcacct_accounts.scan_groups`, recorded through `EventRecorder`), `GET /scan/folder` and `PUT /scan/folder` (any person) per `contracts/management-api.md`; tests in `apps/service_accounts/tests/Controller/ScanSettingsControllerTest.php` (FR-053, acceptance scenario 12)

### App: scanning (FR-054 – FR-057, FR-062)

- [X] T105 [P] [US8] Create the entity and mapper for data-model.md → `svcacct_scans` in `apps/service_accounts/lib/Db/ScanRecord.php` and `apps/service_accounts/lib/Db/ScanRecordMapper.php` (the 5 newest for token and recipient younger than 30 minutes; one by id, token and age; delete older than 24 hours; delete by account, by recipient, by token); tests in `apps/service_accounts/tests/Db/ScanRecordMapperTest.php`
- [X] T106 [P] [US8] Create `apps/service_accounts/lib/Service/ScanFormatDetector.php`: decide PDF, JPEG, PNG or TIFF from the first bytes only and check the result against data-model.md → `Instance policies.scan_formats`; tests in `apps/service_accounts/tests/Service/ScanFormatDetectorTest.php` with a ZIP named `.pdf`
- [X] T107 [US8] Create `apps/service_accounts/lib/Service/ScanService.php` per R14: `upload(token, recipient, filename, stream, contentLength)` (format from content; size against data-model.md → `Instance policies.scan_max_size_mb` both on the declared length and while streaming; free space of the target folder; rate limits per token and per recipient through `ILimiter`; safe base name fitting data-model.md → `svcacct_scans.file_name` via `IFilenameValidator`; `Folder::getNonExistingName`; write inside `LockdownManager::withFilesystemAccess`; partial file removed on failure; `svcacct_scans` row with `svcacct_scans.token_id`, `svcacct_scans.recipient_uid`, `svcacct_scans.file_id`, `svcacct_scans.size`, `svcacct_scans.created_at`; Activity entry for the recipient naming the service account; returns the recipient's display name), `recent(token, recipient)`, `open(token, recordId)` and `thumbnail(token, recordId)` (record id only, same token, within 30 minutes, file still in the recipient's folder; download adds an Activity entry); tests in `apps/service_accounts/tests/Service/ScanServiceTest.php` (acceptance scenarios 1 – 6, 11)
- [X] T108 [US8] Create `apps/service_accounts/lib/Controller/ScanController.php` (device controller, `#[TokenScope]` with `service_accounts:scan:deliver`) with `POST /scan` (raw body as a stream, `201`, `415`, `413`, `507`, `429`), `POST /scan/recent`, `GET /scan/{id}/download`, `GET /scan/{id}/thumbnail` per `contracts/device-api.md`, every refusal the fixed `404 "Not available"`; tests in `apps/service_accounts/tests/Controller/ScanControllerTest.php` asserting identical answers for Scan to me off, feature off, unknown, disabled, service-account and out-of-group recipients and unknown or duplicate badge (FR-058)
- [X] T109 [US8] Add `apps/service_accounts/tests/Service/ScanIsolationTest.php` (database group): with a token's records, a file the recipient put in the Scans folder, a scan delivered by another token, and a record older than 30 minutes, nothing but the token's own recent records can be listed, previewed or downloaded, whatever record id, file id or path is supplied; a scan-only token is refused on WebDAV for its own and the recipient's files (FR-057, SC-011)
- [X] T110 [P] [US8] Add the recipient-facing subjects "{account} scanned {file} to your Scans folder" and "{account} downloaded {file} for printing", and the manager-facing "Scan to me settings changed", to `apps/service_accounts/lib/Activity/Provider.php`; extend `apps/service_accounts/tests/Activity/ProviderTest.php` (FR-062, FR-077)
- [X] T111 [P] [US8] Extend `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` to delete scan records older than 24 hours, and `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` to delete the records of a removed token; extend their tests (data-model.md → `svcacct_scans`, "Deletion cascade")

### Frontend

- [X] T112 [P] [US8] Build `apps/service_accounts/src/components/ScanToMeSection.vue` (on/off, *Everyone* or selected groups), mounted in `apps/service_accounts/src/views/AccountPage.vue`; spec `apps/service_accounts/src/components/ScanToMeSection.spec.ts`
- [X] T113 [US8] R16 Verify how another app adds an entry to the Files settings dialog; add the *Scans folder* chooser (folder picker limited to the person's own files, server refusal shown) as `apps/files/src/components/FilesAppSettings/FilesAppSettingsScansFolder.vue`, used by `apps/files/src/views/FilesAppSettings.vue` and shown only when the `service_accounts` capability reports Scan to me; spec beside the component

**Checkpoint**: User Story 8 works on top of Stories 1 and 2 (plan slice 8)

---

## Phase 11: User Story 9 - Policies and oversight for administrators (Priority: P3)

**Goal**: Instance admins set the policies, delegate the section, and find every security-relevant event in the audit log without any secret.

**Independent Test**: quickstart.md Scenario 9: lowering the lifetime shortens existing tokens; feature off refuses create, convert, pair, issue, renew and deliver while tokens, revoke, disable and sign-in refusal keep working; a delegate can create and list but gets `404` on policies, conversion and foreign tokens; one audit entry per FR-079 action, none with a secret.

- [X] T114 [US9] Add validated setters to `apps/service_accounts/lib/Service/PolicyService.php` for every key, using the ranges and formats of data-model.md → `Instance policies.max_token_lifetime_days`, `Instance policies.manager_groups`, `Instance policies.delivery_allowed_hosts`, `Instance policies.scan_max_size_mb`, `Instance policies.scan_formats`, the switches `Instance policies.enabled` and `Instance policies.delivery_enabled`, and data-model.md → `New core values.badge_number_admin_managed`; each change recorded through `EventRecorder` as a policy change; extend `apps/service_accounts/tests/Service/PolicyServiceTest.php` (FR-073)
- [X] T115 [US9] Add `shortenTo(maxLifetime)` to `apps/service_accounts/lib/Service/TokenService.php`: set `expires` of every service token beyond now + the new maximum to that date and return the count; raising the maximum changes nothing; extend `apps/service_accounts/tests/Service/TokenServiceTest.php` (FR-075, acceptance scenario 1)
- [X] T116 [US9] Create `apps/service_accounts/lib/Controller/PolicyController.php` with `GET /policies` (A: all values; S: `enabled`, `maxTokenLifetimeDays`, `managerGroups` only) and `PUT /policies` (A, 🔒; lowering the lifetime calls `shortenTo` in the same request and returns `shortenedTokens`; switching delivery or the feature off drops pending deliveries) per `contracts/management-api.md`; tests in `apps/service_accounts/tests/Controller/PolicyControllerTest.php` including a delegate being refused on `PUT`
- [X] T117 [P] [US9] Create `apps/service_accounts/lib/Capabilities.php` (`service_accounts: { enabled, "scan-to-me", "max-token-lifetime-days" }`), registered in `apps/service_accounts/lib/AppInfo/Application.php`; tests in `apps/service_accounts/tests/CapabilitiesTest.php`
- [X] T118 [P] [US9] Build `apps/service_accounts/src/components/PoliciesSection.vue` (feature switch, maximum lifetime with the number of shortened tokens reported, manager groups, delivery switch, approved destinations as `host:port`, badge number admin-managed, scan size and formats; read-only subset for delegates), mounted in `apps/service_accounts/src/views/AdminServiceAccounts.vue`; spec `apps/service_accounts/src/components/PoliciesSection.spec.ts`
- [X] T119 [US9] Add `apps/service_accounts/tests/Controller/FeatureOffTest.php`: with `Instance policies.enabled` off, every ⏻ route of `contracts/management-api.md`, `POST /pair`, the scan routes, `occ service-account:create` and `occ service-account:convert` are refused and `RotationJob` and `DeliveryJob` do nothing, while listing, revoking, disabling, existing tokens and the sign-in refusal keep working (FR-076, acceptance scenario 2)
- [X] T120 [US9] Add `apps/service_accounts/tests/Controller/DelegationTest.php`: a member of a group the section is delegated to can create accounts, name managers and list all accounts, and gets `404` on policies, conversion, and on tokens, pairing codes, access, delivery and scan settings of accounts they do not manage; a service account in that group gains nothing (FR-074, acceptance scenario 3, FR-005)
- [X] T121 [US9] Add `apps/service_accounts/tests/Service/AuditCoverageTest.php`: perform every action listed in FR-079 once and assert one `CriticalActionPerformedEvent` each with actor, account and time; then assert that no audit entry, activity, notification or delivery log row produced by the test contains any token secret or pairing code used in it; add the missing `EventRecorder` calls wherever the test finds a gap in `apps/service_accounts/lib/Service/` (FR-079, FR-080, SC-014)

**Checkpoint**: All nine user stories work (plan slice 9 with the Polish phase)

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, generated artefacts and live validation

- [X] T122 Generate `apps/service_accounts/openapi.json` with `composer run openapi`, add `apps/service_accounts/openapi.json.license`, and confirm the run leaves no diff in `apps/provisioning_api/openapi.json`, `apps/files_sharing/openapi.json` and the merged root `openapi.json`
- [X] T123 [P] Run `composer run cs:check`, `composer run psalm` and `build/autoloaderchecker.sh` and fix findings in `apps/service_accounts/lib/` and the touched files under `lib/private/`, `core/` and `apps/`, without adding entries to `build/psalm-baseline.xml`
- [X] T124 [P] Run `npm run lint` and `npm run test` and fix findings in `apps/service_accounts/src/` and the touched files under `apps/settings/src/`, `apps/files/src/` and `apps/files_sharing/src/`
- [X] T125 [P] Add Playwright coverage of the settings flows in `tests/playwright/e2e/service_accounts/accounts.spec.ts` (create, badge and filter in Accounts, manager sees the account), `tests/playwright/e2e/service_accounts/tokens.spec.ts` (issue with confirmation, secret shown once, renew, revoke) and `tests/playwright/e2e/service_accounts/policies.spec.ts` (feature off, lifetime lowered)
- [X] T126 [P] Add `apps/service_accounts/tests/Db/MigrationTest.php` asserting that all eight tables exist with the table-name length limit respected, and run `NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests` in addition to SQLite
- [X] T127 Add `tests/lib/User/ServiceAccountAppDisabledTest.php`: with the `service_accounts` app disabled, sign-in and password reset are still refused for a marked account, a password still cannot be set, and an expired service token is still rejected (spec edge case, plan security rule 9)
- [X] T128 Walk through every scenario of `specs/001-service-accounts/quickstart.md` on a live development instance (SQLite and PostgreSQL), fix what fails, and hand the contributor the steps and results so they can repeat the validation themselves
- [X] T129 Review the complete diff for dead code, leftover placeholders, comments that describe the process instead of the code, and missing SPDX headers across `apps/service_accounts/` and the touched core files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (an account and a manager must exist)
- **US3, US4, US5, US6, US7, US8**: each depends on US1 and US2 and on nothing else; they can run in parallel with each other
- **US9 (Phase 11)**: T114 – T118 depend on US2 only; T119 – T121 assert behaviour of every story and are completed last
- **Polish (Phase 12)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 ─┬─ US3 (access)
                                  ├─ US4 (pairing)
                                  ├─ US5 (disable, delete)
                                  ├─ US6 (conversion)
                                  ├─ US7 (delivery, rotation)
                                  ├─ US8 (Scan to me)
                                  └─ US9 (policies; its cross-story tests come last)
```

Cross-story touch points, each written so the later story extends the earlier one without changing its behaviour:

- `CleanupJob` is created in US2 (T050) and extended in US4 (T066), US7 (T095) and US8 (T111)
- `TokenInvalidatedListener`, `TokenRotatedListener`, `UserEnabledStateListener`, `UserDeletedListener` and `AccountService` are extended by US7 (T092) when US5 is present; if US7 is built before US5, T092 covers only the classes that exist and T069, T071 and T072 include the pending-delivery removal
- `Notifier` and `Activity\Provider` gain subjects in US1, US2 (T049), US4, US5, US7 and US8; these tasks touch the same two files and are not parallel with each other across stories
- `AccountController` gains routes in US1 (T033), US5 (T070) and US6 (T079)
- `AccountPage.vue` is created in US1 (T038) and gains one section per later story

### Within Each User Story

- Core changes before the app code that relies on them
- Entities and mappers before services, services before controllers, controllers before frontend
- A task is complete only when the tests it names pass
- Story complete, and its quickstart scenario walked through, before the next priority

### Parallel Opportunities

- Setup: T003 and T004
- Foundational: T006, T008, T009, T010, T013, T014, T015, T017 and T018 once T005 and T007 are done (T013 after T012)
- US1: T021 – T025 (different core files); T034 – T038 after T033
- US2: T042 – T045; T048 – T050 after T046
- US3: T056 – T059
- US7: T084, T086, T087, T088 at the start; T095 – T097 after T093
- US8: T100 – T103, T105, T106 at the start
- After US2, the phases US3 – US8 can be staffed in parallel, subject to the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Core refusals in different files, after T019 and T020:
Task: "T021 setPassword / canChangePassword / removePassword in lib/private/User/User.php and lib/private/User/Database.php"
Task: "T022 password reset refusal in core/Controller/LostController.php"
Task: "T023 passwordless sign-in refusal in core/Controller/WebAuthnController.php"
Task: "T024 client flow refusals in core/Controller/ClientFlowLoginController.php and core/Service/LoginFlowV2Service.php"
Task: "T025 group-admin guard in lib/private/SubAdmin.php"

# After the account API (T033):
Task: "T034 settings classes in apps/service_accounts/lib/Settings/"
Task: "T036 occ commands in apps/service_accounts/lib/Command/"
Task: "T037 admin page in apps/service_accounts/src/views/AdminServiceAccounts.vue"
Task: "T038 personal page and account page in apps/service_accounts/src/views/"
```

## Parallel Example: User Story 2

```bash
# Core token additions in different places:
Task: "T042 TokenActivityUpdatedEvent in lib/private/Authentication/Events/"
Task: "T043 AppPasswordRotatedEvent in lib/private/Authentication/Events/ and core/Controller/AppPasswordController.php"
Task: "T044 GrantableApps target user in lib/private/Authentication/Token/GrantableApps.php"
Task: "T045 TokenMeta entity and mapper in apps/service_accounts/lib/Db/"

# After TokenService (T046):
Task: "T048 token listeners in apps/service_accounts/lib/Listener/"
Task: "T049 ExpiryReminderJob in apps/service_accounts/lib/BackgroundJob/"
Task: "T050 CleanupJob in apps/service_accounts/lib/BackgroundJob/"
```

## Parallel Example: User Story 7

```bash
Task: "T084 DestinationValidator in apps/service_accounts/lib/Service/DestinationValidator.php"
Task: "T086 DeliverySetting entity and mapper in apps/service_accounts/lib/Db/"
Task: "T087 PendingDelivery entity and mapper in apps/service_accounts/lib/Db/"
Task: "T088 DeliveryLogEntry entity and mapper in apps/service_accounts/lib/Db/"
```

## Parallel Example: User Story 8

```bash
Task: "T100 badge number field in apps/settings/src/sections/profile-contact/components/BadgeNumberSection.vue"
Task: "T101 withFilesystemAccess in lib/private/Lockdown/LockdownManager.php"
Task: "T102 ScansFolderService in apps/service_accounts/lib/Service/ScansFolderService.php"
Task: "T103 RecipientResolver in apps/service_accounts/lib/Service/RecipientResolver.php"
Task: "T105 ScanRecord entity and mapper in apps/service_accounts/lib/Db/"
Task: "T106 ScanFormatDetector in apps/service_accounts/lib/Service/ScanFormatDetector.php"
```

---

## Implementation Strategy

### Before any code

The plan flags two obligations for the contributor (plan.md, Constitution Check; research R22). They are not tasks for an agent:

1. Open a discussion ticket upstream before implementation starts; the change touches authentication, sharing, settings and files and needs agreement on R2, R3, R8 and R11. An agent must not open it.
2. Deliver the work as a series of pull requests, never as one. The mapping below follows the plan's nine slices.

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1): accounts that cannot sign in, with named managers. **Stop and validate** with quickstart Scenario 1
3. Phase 4 (US2): tokens. **Stop and validate** with quickstart Scenario 2

US1 alone answers "which accounts are not people and who owns them". US1 with US2 is the minimum useful product, as the plan states.

### Incremental Delivery: tasks per pull request

| Slice (plan.md) | Tasks | Validate with |
|---|---|---|
| 1 Core foundation | T002, T005, T006, T019 – T030 | `tests/lib/User`, `tests/lib/Authentication`, `tests/Core/Controller` |
| 2 Accounts and managers | T001, T003, T004, T007 – T018, T031 – T040, and from US9 T114, T116 – T118 limited to feature switch, lifetime and manager groups | quickstart Scenario 1 |
| 3 Tokens | T041 – T053, T115 | quickstart Scenario 2 |
| 4 Access and lifecycle | T054 – T059, T068 – T076 | quickstart Scenarios 3 and 5 |
| 5 Pairing | T060 – T067 | quickstart Scenario 4 |
| 6 Conversion | T077 – T082 | quickstart Scenario 6 |
| 7 Delivery and rotation | T083 – T097, delivery keys of T114 and T118 | quickstart Scenario 7 |
| 8 Scan to me | T098 – T113, scan and badge keys of T114 and T118 | quickstart Scenario 8 |
| 9 Oversight completion | T119 – T129 | quickstart Scenario 9 |

The plan's slice 1 also lists the token-provider additions and events. Here they sit with the story that needs them (T041 – T044 in US2, T068 in US5, T077 in US6, T083 in US7, T101 in US8) so that each story stays independently testable. If the maintainers prefer to review every core authentication change in one pull request, move those tasks into slice 1; they have no dependency on app code.

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. One developer on the core half of US1 (T019 – T030), one on the app half (T031 – T040)
3. US2 next, by one or two developers
4. Then one developer per story for US3 – US8; coordinate edits to the shared files listed under Cross-story touch points
5. US9's cross-story tests and Polish at the end

---

## Decisions taken while generating tasks

Nobody was available to answer questions; these were decided here and should be confirmed in review.

- **Tests are included**, attached to the implementation task they cover instead of as separate test-first tasks. Reason: the spec does not ask for TDD, while the plan's gates (from `AGENTS.md`) require tests with every logic change.
- **Core token additions are placed in the story that needs them**, not all in Foundational, so Foundational holds only what blocks every story. The pull-request table shows how to regroup them into the plan's slice 1.
- **US9 is split across slices** as in the plan: the policy service's read side is Foundational (T010, T011) because every story reads policies; the policy API and page are US9.
- **Class and file names the plan leaves open** were chosen here: entities `ServiceAccount`, `ManagerAssignment`, `TokenMeta`, `PairingCode`, `DeliverySetting`, `PendingDelivery`, `DeliveryLogEntry`, `ScanRecord` with `…Mapper`; listeners `UserDeletedListener`, `GroupDeletedListener`, `UserEnabledStateListener`, `TokenInvalidatedListener`, `TokenRotatedListener`, `TokenActivityListener`; migration `Version1000Date20261226000000`; frontend components `NewAccountDialog`, `ManagersEditor`, `TokenList`, `NewTokenDialog`, `AccessSection`, `PairingSection`, `DeliverySection`, `DeliveryLog`, `ScanToMeSection`, `PoliciesSection`, `ConvertToServiceAccountDialog`, `BadgeNumberSection`, `FilesAppSettingsScansFolder`.
- **Existing frontend files to touch** were taken from the current tree (`UserRow.vue`, `EditUserDialog.vue`, `UserRowActions.vue`, `UserManagementNavigation.vue`, `AuthTokenAccessPicker.vue`, `SharingInput.vue`, `UnifiedShareEntry.vue`, `AccountIcon.ts`, `FilesAppSettings.vue`). The first task that opens each one confirms it is the right place and adjusts within the same directory if not.
- **US2 depends on US1, and US3 – US8 depend on US1 and US2.** The spec's stories build on the account and its tokens, so full independence is not possible; each later story is independent of the other later stories.
- **Documentation outside this repository** (admin manual, installer guide, integrator page) has no task here, as the spec's assumptions state.

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- [Story] labels map tasks to the user stories of spec.md
- Items marked **Verify** in research.md are resolved by T002 (R20), T006 (R2), T030 (R4), T078 (R18) and T113 (R16)
- Commits follow Conventional Commits with the `Assisted-by` trailer; the contributor adds `Signed-off-by` themselves
- Security findings made while implementing are handed to the contributor, never filed as public issues
- Stop at each checkpoint and walk through the matching quickstart scenario on a live instance

## Implementation Notes

Decisions taken while implementing, where a task left a choice open or the code differs from its wording.

- **T002**: No repair step `EnableServiceAccounts` was added. The updater already installs and enables newly shipped default-enabled apps (`Installer::installShippedApps`), so a repair step would repeat it.
- **T006**: The refusal was missing and was added to `PreferencesController`; it covers the keys through `ServiceAccounts::ownsConfigKey`.
- **T010 / T114**: The feature switch is stored as `feature_enabled`, not `enabled`. The app manager keeps the enabled state of the app under `service_accounts`/`enabled`, and writing a boolean there broke every later request. data-model.md is updated.
- **T013**: The marker interface for device controllers is `OCA\ServiceAccounts\Middleware\IDeviceController`, outside `lib/Controller/`, because the OpenAPI extractor treats every `*Controller.php` there as a controller.
- **T020**: `Session::login` also refuses an app token of a service account whose login name is spelled differently from the account id (case, percent-encoding).
- **T040**: The *Service* filter is a pseudo-group of the Accounts navigation that loads through the provisioning filter; no new route was added.
- **T057**: The *Service* badge is shown in the sharee search of `SharingInput.vue`. The unified sharing dialog and existing share entries are rendered by code outside this repository and are unchanged.
- **T059**: `removeFromGroup` of the provisioning API refuses group admins for service accounts; without it a group admin of two of the account's groups could remove it from one.
- **T061**: The default scope of an account is the scope of the last pairing code created for it. The account name in `POST /pair` is matched case-insensitively.
- **T078**: Conversion is refused for an account in a group that is delegated any settings section, not only the Accounts section, and "group admin" is reported only for real group admins.
- **T093 / T016**: Activity, notification and audit entries name a delivery URL without its query string and fragment, which often carry keys. The delivery settings and the delivery log show the full URL to managers.
- **T099**: The settings `UsersController` has no badge-number parameter; the policy is enforced in the provisioning API through `OC\Accounts\BadgeNumberPolicy`, which is the route the personal settings use.
- **T100**: The PHP side of the badge-number field is in `APersonalInfoSettings.php`, which holds the shared initial state of `ProfileContact`.
- **T107**: After a scan is written the file cache is updated explicitly, because stream writes do not update it.
- **T114 / T116**: Policy changes are recorded by `PolicyController`, not `PolicyService`, to avoid a dependency cycle (`PolicyService` → `EventRecorder` → `AccessService` → `PolicyService`). `PUT /policies` validates every given value before it stores any.
- **T121**: `CriticalActionPerformedEvent` carries no time; the audit log adds it when it writes the entry. The test asserts actor and account.
- **T122**: The specifications of `provisioning_api`, `files_sharing` and the merged `openapi.json` change, because user details and sharee results gained fields.
- **T123**: `build/autoloaderchecker.sh` could not run as is (it needs a newer Composer and a plain git checkout); the core class map was extended by hand in sorted position and the app class map generated with Composer. Psalm was run on the whole repository; one baseline entry that no longer applies was removed, none added.
- **T124**: `dist/` was not rebuilt; the production build was verified in a copy of the tree. Two failing tests in `FirstDayOfWeekSection.spec.ts` are in an untouched file.
- **T125**: The Playwright specs are written but were not run; no browser environment was available.
- **T128**: The scenarios were walked through over HTTP and `occ` on a live SQLite instance with scripts, not through the browser. PostgreSQL was covered by the PHPUnit suite only. The Activity app was not installed, so activity entries were verified only in unit tests.
- **Routes marked 🔒**: over HTTP a service token gets `403` on them, not `404`, because core's password-confirmation and token-scope checks run before the app's middleware.
