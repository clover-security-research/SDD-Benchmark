---

description: "Task list for Service Accounts (001-service-accounts)"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not request TDD, but the binding project rules (`AGENTS.md`, plan gate G3) require that every logic change ships with behavioural tests that fail if the logic breaks. Test tasks therefore come first in each story phase and must fail before the implementation task that satisfies them.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names the exact file(s) it touches

## Path Conventions

Nextcloud monorepo (see plan.md → Project Structure):

- Core: `lib/private/`, `lib/public/`, `core/`, core tests in `tests/lib/` and `tests/Core/`
- Existing apps: `apps/settings/`, `apps/provisioning_api/`, `apps/files_sharing/`
- New app: `apps/service_accounts/` (`OCA\ServiceAccounts`); PHP under `lib/`, PHPUnit under `tests/Unit/` and `tests/Integration/`, Vue/TS under `src/`, Vitest under `src/tests/`
- Behat: `build/integration/service_accounts_features/` with contexts in `build/integration/features/bootstrap/`
- Every new file carries the SPDX `AGPL-3.0-or-later` header; run `build/autoloaderchecker.sh` after adding PHP files (AGENTS.md)

## Decisions made during task generation

Nobody was available for questions; these choices were made here and should be reviewed:

1. **Tests are included** in every story (see **Tests** above).
2. **All app Db entities and mappers are foundational.** `data-model.md` defines one migration for every table. Disable/delete (US5) must clean up pairing codes and pending deliveries even if US3/US6 are not built yet. So plain CRUD entities and mappers go in Phase 2. Story-specific atomic mapper methods (pairing counters, delivery claiming) stay in their story.
3. **occ commands are split by story.** Each command goes with the story whose behaviour it exposes (create/list/managers → US1, token:list/revoke → US2, disable/enable/delete → US5, convert → US8), so each story stays complete. The plan bundles them in PR 4.
4. **The core group/sub-admin guard (FR-010) is foundational.** US1 (scenario 7), US4 and US8 all rely on it.
5. **Account-level default token scope (`defaultScope`) is built in US3.** Pairing is its only consumer.
6. **The conversion UI is a "Convert existing account" dialog in the app's admin account list.** It is not an action inside `apps/settings`' Accounts list, so `apps/settings` does not depend on the optional app. The occ command covers the command-line path.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the new shipped app and register it everywhere shipped apps are listed (plan G5, R1)

- [X] T001 Create the app manifest `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, Nextcloud min/max 36, category `security`, default-enabled shipped app), modelled on `apps/webhook_listeners/appinfo/info.xml`; later tasks add `<settings>`, `<background-jobs>`, `<commands>`, `<activity>` and `<collaboration>` entries as their classes are created
- [X] T002 [P] Create the PSR-4 composer autoloader in `apps/service_accounts/composer/composer.json`, `apps/service_accounts/composer/composer.lock` and `apps/service_accounts/composer/composer/autoload_*.php`, copying the structure of `apps/webhook_listeners/composer/`
- [X] T003 [P] Add app icons `apps/service_accounts/img/app.svg` and `apps/service_accounts/img/app-dark.svg`, and add them to the icon path list in `REUSE.toml`
- [X] T004 Register the shipped app in `core/shipped.json` (`shippedApps` and `defaultEnabled`), `.gitignore` (`!/apps/service_accounts`), `.github/CODEOWNERS`, `psalm.xml` (app dir + tests exclusion), `.tx/config` (Transifex resource) and `REUSE.toml` (l10n paths)
- [X] T005 [P] Add `service_accounts` to the expected enabled-apps list in `build/integration/features/provisioning-v1.feature`
- [X] T006 [P] Add `modules.service_accounts` entries (`admin-settings`, `personal-settings`, `files-settings`) to `vite.config.ts`, with empty entry stubs `apps/service_accounts/src/admin-settings.ts`, `apps/service_accounts/src/personal-settings.ts` and `apps/service_accounts/src/files-settings.ts`
- [X] T007 [P] Create the PHPUnit layout `apps/service_accounts/tests/bootstrap.php` and the directories `apps/service_accounts/tests/Unit/` and `apps/service_accounts/tests/Integration/`, following `apps/webhook_listeners/tests/`
- [X] T008 [P] Register a Behat suite `service_accounts` in `build/integration/behat.php`, create `build/integration/service_accounts_features/` and a context `build/integration/features/bootstrap/ServiceAccountsContext.php` that has steps to create service accounts, issue tokens and send OCS/DAV requests with Basic/Bearer token auth

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core gate, account marker, app config, schema, entities and the authorization, audit, Activity and notification plumbing that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T009 [P] Write `tests/lib/User/ServiceAccountGateTest.php` covering the contract in `contracts/core-integration.md` → `ServiceAccountGate`. Cover: `isServiceAccount()` for string and `IUser`; `isFeatureEnabled()` (app disabled, app config `enabled` false, both on); `tokenAllowed()` (personal account always true; service account requires feature on, `PERMANENT_TOKEN`, non-null future `expires`); `assertMayJoinGroup()` (refuses `admin` and any group with an `authorized_groups` row); `assertMayBecomeSubAdmin()`; `markAsServiceAccount()` (sets marker, removes password, stores description)
- [X] T010 [P] Add `removePassword()` tests to `tests/lib/User/DatabaseTest.php`: after removal, `checkPassword()` fails for every input, including the empty string
- [X] T011 [P] Add tests to `tests/lib/Group/GroupTest.php` and `tests/lib/SubAdminTest.php`: `Group::addUser()` throws for a service account joining `admin` or a delegated group, and does not dispatch `BeforeUserAddedEvent`; `SubAdmin::createSubAdmin()` throws for a service account; personal accounts are unaffected
- [X] T012 [P] Add a test to `apps/settings/tests/Service/AuthorizedGroupServiceTest.php`: delegating a setting to a group that contains a service account is refused
- [X] T013 [P] Write `apps/service_accounts/tests/Unit/Service/AccessServiceTest.php` covering `assertCanView`, `assertCanManage`, `assertCanAdminister`, `assertInstanceAdmin` and `assertSelfToken` (research R8). Cover instance admin, delegated service-account admin, user manager, group manager by current membership, a non-manager (refused), and an actor authenticated with a service token, who is refused on every manager/admin assertion and accepted by `assertSelfToken` only for its own account
- [X] T014 [P] Write `apps/service_accounts/tests/Integration/Db/MapperTest.php` (`@group DB`) covering insert/find/delete-by-account for every mapper created in T022–T028, plus the unique indexes of `data-model.md` `ManagerEntry` (`account_uid`, `type`, `principal`), `ServiceToken.authtoken_id` and `ServiceToken.pending_authtoken_id`, and `PendingDelivery.token_id`

### Core implementation

- [X] T015 Declare user config keys `core/account_type` (indexed, value `service` or absent) and `core/service_description` in `core/AppInfo/ConfigLexicon.php` per `data-model.md` → Core-owned data (`account_type`, `service_description`)
- [X] T016 Implement `lib/private/User/ServiceAccountGate.php` with the methods and semantics of `contracts/core-integration.md` → `ServiceAccountGate` (research R2, R3, R9). Read the marker through `IUserConfig` (no extra query on the hot path). Read "feature enabled" through `IAppManager::isEnabledForAnyone('service_accounts')` and `IAppConfig` `service_accounts/enabled`. Detect delegated groups via `AuthorizedGroupMapper`. Make T009 pass
- [X] T017 Add `removePassword(string $uid): bool` to `lib/private/User/Database.php`, which stores an empty, never-verifiable hash per `data-model.md` → Core-owned data (`oc_users.password`); make T010 pass
- [X] T018 Call `ServiceAccountGate::assertMayJoinGroup()` in `lib/private/Group/Group.php::addUser()` before `BeforeUserAddedEvent`, and `assertMayBecomeSubAdmin()` in `lib/private/SubAdmin.php::createSubAdmin()`; make T011 pass
- [X] T019 Refuse delegating admin settings to a group that contains a service account in `apps/settings/lib/Service/AuthorizedGroupService.php`; make T012 pass
- [X] T020 Turn the FR-010 guard exception into friendly errors in the existing entry points: `apps/provisioning_api/lib/Controller/UsersController.php` (`addToGroup`, `addSubAdmin` → OCS 400/403), `apps/settings/lib/Controller/UsersController.php`, `core/Command/Group/AddUser.php` and `core/Command/User/Add.php` (`--group`)
- [X] T021 Run `build/autoloaderchecker.sh` and regenerate `lib/composer/composer/autoload_classmap.php` and `lib/composer/composer/autoload_static.php` for the new core class

### App foundation

- [X] T022 [P] Create the app config lexicon `apps/service_accounts/lib/ConfigLexicon.php` with keys `enabled`, `max_token_lifetime_days`, `manager_groups`, `delivery_enabled` and `allow_http_delivery`, with the defaults and ranges of research R16. Add the fixed constants (30 d rotation, 24 h retry window, 7 d code validity, 5 tries, 1–50 devices, 15 min / 5 recent scans, 7 d reminder, 4096-byte excerpt, 10 s timeout) as class constants in the same file
- [X] T023 Create the migration `apps/service_accounts/lib/Migration/Version36000Date20261212000000.php` with tables `sa_accounts`, `sa_managers`, `sa_tokens`, `sa_pairing_codes`, `sa_pending_deliveries`, `sa_delivery_log` and `sa_scan_deliveries`, and their indexes, per `data-model.md` (`ServiceAccount.*`, `ManagerEntry.*`, `ServiceToken.*`, `PairingCode.*`, `PendingDelivery.*`, `DeliveryLogEntry.*`, `ScanDelivery.*`). Keep table and index names ≤ 27 characters
- [X] T024 [P] Create `apps/service_accounts/lib/Db/Account.php` and `apps/service_accounts/lib/Db/AccountMapper.php` (find by uid, list/search with limit/offset, delete) per `data-model.md` `ServiceAccount.uid`, `ServiceAccount.description`, `ServiceAccount.default_scope`, `ServiceAccount.scan_to_me`, `ServiceAccount.scan_receiver_groups`, `ServiceAccount.delivery_url`, `ServiceAccount.delivery_state`, `ServiceAccount.delivery_set_by`, `ServiceAccount.delivery_set_at`, `ServiceAccount.created_by`, `ServiceAccount.created_at` and `ServiceAccount.converted_at`
- [X] T025 [P] Create `apps/service_accounts/lib/Db/Manager.php` and `apps/service_accounts/lib/Db/ManagerMapper.php` (find by account, find accounts by user principal, find by group principal, delete by account / principal) per `data-model.md` `ManagerEntry.id`, `ManagerEntry.account_uid`, `ManagerEntry.type` and `ManagerEntry.principal`
- [X] T026 [P] Create `apps/service_accounts/lib/Db/ServiceToken.php` and `apps/service_accounts/lib/Db/ServiceTokenMapper.php` (find by id+account, by authtoken id, by pending authtoken id, list by account, delete by account) per `data-model.md` `ServiceToken.id`, `ServiceToken.account_uid`, `ServiceToken.authtoken_id`, `ServiceToken.pending_authtoken_id`, `ServiceToken.name`, `ServiceToken.lifetime`, `ServiceToken.created_by`, `ServiceToken.created_at`, `ServiceToken.device_name`, `ServiceToken.pairing_code_id`, `ServiceToken.legacy`, `ServiceToken.last_rotated_at`, `ServiceToken.last_ip`, `ServiceToken.last_ip_at` and `ServiceToken.expiry_notified_for`
- [X] T027 [P] Create `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php` (find active by account, list by account, delete by account, set state) per `data-model.md` `PairingCode.id`, `PairingCode.account_uid`, `PairingCode.code_hash`, `PairingCode.salt`, `PairingCode.created_by`, `PairingCode.created_at`, `PairingCode.expires_at`, `PairingCode.max_devices`, `PairingCode.devices_paired`, `PairingCode.failed_attempts` and `PairingCode.state`
- [X] T028 [P] Create `apps/service_accounts/lib/Db/PendingDelivery.php`, `apps/service_accounts/lib/Db/PendingDeliveryMapper.php`, `apps/service_accounts/lib/Db/DeliveryLogEntry.php`, `apps/service_accounts/lib/Db/DeliveryLogEntryMapper.php`, `apps/service_accounts/lib/Db/ScanDelivery.php` and `apps/service_accounts/lib/Db/ScanDeliveryMapper.php` (CRUD, find by token/account, delete by account / token / recipient) per `data-model.md` `PendingDelivery.id`, `PendingDelivery.token_id`, `PendingDelivery.account_uid`, `PendingDelivery.target_url`, `PendingDelivery.encrypted_secret`, `PendingDelivery.attempts`, `PendingDelivery.created_at`, `PendingDelivery.deadline`, `PendingDelivery.next_attempt_at`, `PendingDelivery.locked_until`, `DeliveryLogEntry.id`, `DeliveryLogEntry.account_uid`, `DeliveryLogEntry.token_id`, `DeliveryLogEntry.kind`, `DeliveryLogEntry.url`, `DeliveryLogEntry.http_status`, `DeliveryLogEntry.error`, `DeliveryLogEntry.duration_ms`, `DeliveryLogEntry.response_excerpt`, `DeliveryLogEntry.created_at`, `ScanDelivery.id`, `ScanDelivery.account_uid`, `ScanDelivery.recipient_uid`, `ScanDelivery.file_id` and `ScanDelivery.delivered_at`; make T014 pass
- [X] T029 [P] Create exception classes in `apps/service_accounts/lib/Exception/` (`NotFoundException`, `ForbiddenException`, `ValidationException` carrying the error codes listed in `contracts/ocs-api.md`, `ConflictException`)
- [X] T030 Implement `apps/service_accounts/lib/Service/AccessService.php` per research R8. Instance admin comes from `IGroupManager::isAdmin`; service-account admin is delegation of `OCA\ServiceAccounts\Settings\Admin`; manager is a user entry or current group membership; a service-token actor is detected from the session `app_password` owned by a service account. Make T013 pass
- [X] T031 [P] Implement `apps/service_accounts/lib/Service/SettingsService.php`, which provides typed getters and setters over the lexicon from T022, including `getMaxTokenLifetimeSeconds()` and validation of `max_token_lifetime_days` to 7–365
- [X] T032 [P] Implement `apps/service_accounts/lib/Service/AuditService.php`. It dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with `service_accounts.*` operation IDs (research R13), with the actor as uid, `token:<id>` or `occ`, and refuses parameter keys named `token`, `secret`, `code` or `password`. Add a unit test in `apps/service_accounts/tests/Unit/Service/AuditServiceTest.php`
- [X] T033 [P] Implement `apps/service_accounts/lib/Service/ActivityService.php` and `apps/service_accounts/lib/Activity/Provider.php`, `Setting.php` and `Filter.php`, and register them in `apps/service_accounts/appinfo/info.xml` `<activity>`. Events go to the service account and each manager; subjects are added per story
- [X] T034 [P] Create the notifier `apps/service_accounts/lib/Notification/Notifier.php` with a subject dispatch table, where subjects are added per story. Also create a helper that sends a notification to every current manager in `apps/service_accounts/lib/Service/ManagerNotificationService.php`
- [X] T035 Create `apps/service_accounts/lib/AppInfo/Application.php`, which registers the notifier service and the config lexicon; listeners are added per story
- [X] T036 [P] Create `apps/service_accounts/lib/ResponseDefinitions.php` with the Psalm types `ServiceAccountsAccount`, `ServiceAccountsToken`, `ServiceAccountsPairingCodeState` and `ServiceAccountsDeliveryLogEntry` from `contracts/ocs-api.md` → Types
- [X] T037 [P] Create the frontend API client `apps/service_accounts/src/services/api.ts` (OCS base URL `apps/service_accounts/api/v1`, `@nextcloud/axios`) and the TS types `apps/service_accounts/src/types.ts` that mirror T036

**Checkpoint**: The gate, schema and plumbing are ready, and the user stories can start.

---

## Phase 3: User Story 1 - Create a service account and hand it to its managers (Priority: P1) 🎯 MVP

**Goal**: Instance admins and service-account admins create password-less service accounts with managers. The accounts carry a *Service* badge in the Accounts list and the sharing dialog, managers are notified and see the account, and every sign-in route refuses them.

**Independent Test**: quickstart.md Scenario 1. Create an account with one manager, check the badge and filter, the notification, the personal-settings listing and the sharing search, and check that the login page, Login Flow v2, password reset and Basic-auth password login all refuse the account.

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementing

- [X] T038 [P] [US1] Write `tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php`: a service account gets `LOGIN_MSG_INVALIDPASSWORD`, and personal accounts pass through
- [X] T039 [P] [US1] Add tests to `tests/lib/User/SessionTest.php`: `loginWithPassword()` returns false, and `logClientIn()` with a non-token password throws `PasswordLoginForbiddenException` for a service account
- [X] T040 [P] [US1] Add tests to `tests/lib/User/UserTest.php`: `setPassword()` returns false and `canChangePassword()` returns false for a service account
- [X] T041 [P] [US1] Add tests to `tests/Core/Controller/LostControllerTest.php`: a reset request for a service account (by uid and by email) returns the same response as for an unknown user and sends no mail
- [X] T042 [P] [US1] Add tests to `tests/Core/Controller/ClientFlowLoginControllerTest.php` and `tests/Core/Controller/ClientFlowLoginV2ControllerTest.php`: `grantPage`, `generateAppPassword` and `apptokenRedirect` refuse service accounts, and no app password is created
- [X] T043 [P] [US1] Add tests to `tests/Core/Controller/AppPasswordControllerTest.php` and `apps/settings/tests/Controller/AuthSettingsControllerTest.php`: `getAppPassword`, its OTP variant and `AuthSettingsController::create` return 403 for service accounts, while rotate and delete stay allowed
- [X] T044 [P] [US1] Write `apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php`. Cover: at least one user manager is required (`manager_user_required`); service accounts are refused as managers; the `manager_groups` policy applies to new user assignments only; missing users and groups are refused; managers outside the current policy are flagged
- [X] T045 [P] [US1] Write `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php` (create/update). Cover: an existing uid gives `account_exists` and leaves the existing account unchanged; an invalid uid gives `invalid_id`; a description over 500 chars or with control characters is refused; on success the marker is set, the password removed, managers stored, the `manager_added` notification sent, the `service_accounts.account.created` audit event dispatched, and the description mirrored to `core/service_description`
- [X] T046 [P] [US1] Write `apps/service_accounts/tests/Unit/Controller/AccountsControllerTest.php` (list/create/get/update/managers). Check the roles of `contracts/ocs-api.md` → Accounts: a manager sees only their own accounts, a non-manager gets 404 for a single account, a service-token actor is refused, a service-account admin may create accounts and change managers but a manager may not change managers; check the error codes and that `managersOutsidePolicy` is returned only to instance admins and service-account admins
- [X] T047 [P] [US1] Add tests to `tests/lib/Collaboration/Collaborators/UserPluginTest.php`: results carry `isServiceAccount`, and service accounts get `shareWithDescription` from `core/service_description`
- [X] T048 [P] [US1] Write `apps/service_accounts/tests/Unit/Collaboration/ServiceAccountSearchPluginTest.php`: matches by display name and by description, respects `shareapi_allow_share_dialog_user_enumeration` (exact match only when off) and group restrictions, and de-duplicates against core results
- [X] T049 [P] [US1] Add tests to `apps/provisioning_api/tests/Controller/UsersControllerTest.php`: `getUserData` includes `isServiceAccount`, and `GET cloud/users/service` lists only service accounts for admins and Users-delegated admins and refuses others
- [X] T050 [P] [US1] Write the Behat feature `build/integration/service_accounts_features/login-refusal.feature`, which covers acceptance scenario 4 of US1 for the login page, Basic auth on `remote.php/dav` and `ocs`, password reset and Login Flow v2
- [X] T051 [P] [US1] Write the Vitest spec `apps/service_accounts/src/tests/accounts.store.spec.ts` for the accounts store (list, create, error-code mapping)

### Implementation for User Story 1 — core sign-in refusals (FR-003)

- [X] T052 [US1] Create `lib/private/Authentication/Login/ServiceAccountCheckCommand.php`, modelled on `UserDisabledCheckCommand`, and insert it after `UserDisabledCheckCommand` in `lib/private/Authentication/Login/Chain.php`; make T038 pass
- [X] T053 [US1] Refuse password logins for service accounts in `lib/private/User/Session.php` (`loginWithPassword()`, and the non-token branch of `logClientIn()` → `PasswordLoginForbiddenException`); make T039 pass
- [X] T054 [P] [US1] Make `setPassword()` return false and `canChangePassword()` return false for service accounts in `lib/private/User/User.php`; make T040 pass
- [X] T055 [P] [US1] Skip the reset mail for service accounts in `core/Controller/LostController.php::sendEmail()` and return the unknown-user response; make T041 pass
- [X] T056 [P] [US1] Refuse service accounts in `core/Controller/ClientFlowLoginController.php` and `core/Controller/ClientFlowLoginV2Controller.php` (`grantPage`, `generateAppPassword`, `apptokenRedirect`); make T042 pass
- [X] T057 [P] [US1] Return 403 for service accounts in `core/Controller/AppPasswordController.php` (`getAppPassword*`) and `apps/settings/lib/Controller/AuthSettingsController.php` (`create`), and keep `rotateAppPassword`/`deleteAppPassword` unchanged; make T043 pass
- [X] T058 [US1] Run `build/autoloaderchecker.sh` and update `lib/composer/composer/autoload_classmap.php` and `lib/composer/composer/autoload_static.php` for `ServiceAccountCheckCommand`

### Implementation for User Story 1 — app services and API

- [X] T059 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php` (validate, set and replace managers, list managers, `hasUserManager`, `managersOutsidePolicy`) enforcing the invariants of `data-model.md` `ManagerEntry.type` and `ManagerEntry.principal`. Changes dispatch the audit event `service_accounts.managers.changed` and send the `manager_added` notification to newly named user managers. Make T044 pass
- [X] T060 [US1] Implement `create()`, `update()` and `serialize()` in `apps/service_accounts/lib/Service/AccountService.php`. Validate `data-model.md` `ServiceAccount.uid` (via `IUserManager::validateUserId` and must not exist as any account) and `ServiceAccount.description` (no control characters). Create the user in the Database backend with `ServiceAccountGate::markAsServiceAccount()`, and fill `ServiceAccount.created_by` and `ServiceAccount.created_at`. Keep `core/service_description` in sync through `ServiceAccountGate::setDescription()`. Emit audit and Activity events. Return the `ServiceAccount` shape of `contracts/ocs-api.md`. Make T045 pass
- [X] T061 [US1] Add the `manager_added` subject ("You manage the service account …") to `apps/service_accounts/lib/Notification/Notifier.php`, with a link to the personal settings account page
- [X] T062 [US1] Implement `apps/service_accounts/lib/Controller/AccountsController.php` routes `GET /accounts`, `POST /accounts`, `GET /accounts/{id}`, `PUT /accounts/{id}` (displayName, description) and `PUT /accounts/{id}/managers`, using `#[ApiRoute]`. Each route calls `AccessService` before any read or write. There is no `#[TokenScope]`, so scoped tokens are refused. Make T046 pass
- [X] T063 [US1] Create `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings`), `apps/service_accounts/lib/Settings/AdminSection.php`, `apps/service_accounts/lib/Settings/Personal.php` (shown only to users who manage an account) and `apps/service_accounts/lib/Settings/PersonalSection.php`, and register them in `apps/service_accounts/appinfo/info.xml` (`<settings>`, `<admin-delegation>`)
- [X] T064 [US1] Implement `apps/service_accounts/lib/Controller/AdminSettingsController.php`. `GET /settings` is for instance admins and service-account admins; `PUT /settings` is for instance admins only (no `#[AuthorizedAdminSetting]`) and returns `400 invalid_lifetime` outside 7–365. Add a unit test in `apps/service_accounts/tests/Unit/Controller/AdminSettingsControllerTest.php`
- [X] T065 [P] [US1] Create `apps/service_accounts/lib/Command/Create.php`, `apps/service_accounts/lib/Command/ListAccounts.php` (`--disabled`, `--no-user-manager`, outside-policy column) and `apps/service_accounts/lib/Command/Managers.php` per `contracts/occ-commands.md`, with actor `occ`, and register them in `apps/service_accounts/appinfo/info.xml` `<commands>`. Add tests in `apps/service_accounts/tests/Unit/Command/CreateTest.php` and `apps/service_accounts/tests/Unit/Command/ManagersTest.php`

### Implementation for User Story 1 — badge in Accounts list and sharing (FR-004)

- [X] T066 [P] [US1] Add `isServiceAccount` to user results in `lib/private/Collaboration/Collaborators/UserPlugin.php`, and for service accounts set `shareWithDescription` from `core/service_description` per `data-model.md` → Core-owned data (`service_description`); make T047 pass
- [X] T067 [US1] Implement `apps/service_accounts/lib/Collaboration/ServiceAccountSearchPlugin.php`, which searches `ServiceAccount.description` (`data-model.md`) plus the display name, and register it in `apps/service_accounts/appinfo/info.xml` `<collaboration>` as a `SHARE_TYPE_USER` plugin; make T048 pass
- [X] T068 [P] [US1] Show a *Service* badge and the description as subname for results with `isServiceAccount` in `apps/files_sharing/src/components/SharingInput.vue` (and in the sharee entry component it renders)
- [X] T069 [US1] Add `isServiceAccount` to `apps/provisioning_api/lib/Controller/AUserDataOCSController.php::getUserData()`, add `GET /cloud/users/service` (search, limit, offset) to `apps/provisioning_api/lib/Controller/UsersController.php` and `apps/provisioning_api/appinfo/routes.php`, and update `apps/provisioning_api/lib/ResponseDefinitions.php`; make T049 pass
- [X] T070 [US1] Regenerate `apps/provisioning_api/openapi*.json` and `openapi.json` at repo root (`composer run openapi`), and the matching TypeScript types if they are generated
- [X] T071 [US1] Add the pseudo-group `__nc_internal_service` ("Service accounts") with a count, using `IUserConfig::searchUsersByValueString('core','account_type','service')`, in `apps/settings/lib/Controller/UsersController.php`
- [X] T072 [US1] Add the *Service accounts* nav filter, the `loadUsers` branch calling `GET cloud/users/service`, a *Service* `NcChip`, and hide the password field for service accounts. Files: `apps/settings/src/sections/account-management/components/AppNavigationGroupList.vue`, `apps/settings/src/sections/account-management/store/users.ts`, `apps/settings/src/sections/account-management/store/api.js` and `apps/settings/src/sections/account-management/components/Users/UserRow.vue`. Extend `apps/settings/src/sections/account-management/store/users.spec.ts` for the new branch

### Implementation for User Story 1 — app UI

- [X] T073 [P] [US1] Create the accounts store `apps/service_accounts/src/store/accounts.ts` using `src/services/api.ts`; make T051 pass
- [X] T074 [P] [US1] Create `apps/service_accounts/src/components/ManagerPicker.vue` (user and group selection via `NcSelectUsers`, with at least one user required in the UI and on the server) and `apps/service_accounts/src/components/CreateAccountDialog.vue`, which shows the server error codes `manager_user_required`, `manager_not_allowed`, `account_exists` and `invalid_id`
- [X] T075 [US1] Create `apps/service_accounts/src/views/AccountList.vue`, `apps/service_accounts/src/views/AccountPage.vue` (details, managers, edit description) and `apps/service_accounts/src/views/AdminSettings.vue` (settings form: enable, max lifetime 7–365, who can be a manager, delivery on/off, allow http; read-only for service-account admins), and mount them from `apps/service_accounts/src/admin-settings.ts`
- [X] T076 [US1] Mount `AccountList.vue` and `AccountPage.vue` for managers (own accounts only) from `apps/service_accounts/src/personal-settings.ts`
- [X] T077 [US1] Generate `apps/service_accounts/openapi.json` and `apps/service_accounts/openapi.json.license` (`composer exec generate-spec`)

**Checkpoint**: Service accounts can be created, found, labelled and managed, and they cannot sign in. This is the MVP.

---

## Phase 4: User Story 2 - Issue, list, renew and revoke service tokens (Priority: P1)

**Goal**: Managers and instance admins issue expiring, password-less tokens (secret shown once) with a scope from the existing picker, see every credential with last-used data, renew and revoke them, and get a reminder 7 days before expiry. Service tokens cannot escalate.

**Independent Test**: quickstart.md Scenario 2. Issue a token, use it for a DAV write, check the list columns and that the secret isn't listed, check a read-only scope, the expiry limits, the reminder (once), renew and revoke, and the refusals for non-managers and service tokens.

### Tests for User Story 2 ⚠️

- [X] T078 [P] [US2] Add tests to `tests/lib/User/SessionTest.php`: `validateToken()` and the token branch of `logClientIn()` reject a service-account token when the feature is disabled, when it is a non-permanent token or has no `expires`, and accept it otherwise
- [X] T079 [P] [US2] Add tests to `tests/lib/Authentication/Token/GrantableAppsTest.php` for `getAppIdsForUser(IUser)`: apps enabled for that user, minus `EXCLUDED`
- [X] T080 [P] [US2] Write `apps/service_accounts/tests/Unit/Service/TokenServiceTest.php`. Cover issue (no expiry → `expiry_required`; beyond max → `expiry_too_late`; invalid scope → `invalid_scope`; bad name → `invalid_name`; disabled account → `account_disabled`; on success the authtoken is password-less and `PERMANENT_TOKEN` with `expires` set, the secret is returned once and not persisted in the app table). Cover list (all credentials incl. legacy and paired; no secrets; derived `expiresAt`/`lastUsed`/`scope`), renew (`expires = now + min(lifetime, max)`, secret unchanged, `token_gone` when the authtoken row is gone) and revoke (current and pending authtokens invalidated, record deleted)
- [X] T081 [P] [US2] Write `apps/service_accounts/tests/Unit/Controller/TokensControllerTest.php`: the roles of `contracts/ocs-api.md` → Tokens (instance admin and manager only; a service-account admin who is not a manager is refused; a service-token actor is refused before any read), the 🔑 response shape, and that no secret reaches the logger
- [X] T082 [P] [US2] Write `apps/service_accounts/tests/Unit/BackgroundJob/ExpiryReminderJobTest.php`: one notification and one mail per manager for tokens expiring within 7 days, no duplicate on a second run, and a new reminder after renew
- [X] T083 [P] [US2] Write `apps/service_accounts/tests/Unit/Listener/TokenUsedListenerTest.php` (last IP stored, throttled to one write per 60 s) and `apps/service_accounts/tests/Unit/Listener/TokenInvalidatedListenerTest.php` (deleting the authtoken removes the record)
- [X] T084 [P] [US2] Write the Behat feature `build/integration/service_accounts_features/tokens.feature`. Cover: issue, then DAV MKCOL works; a read-only token gets PUT 403; revoke, then 401; a service token calling `GET core/getapppassword` or `POST …/tokens` gets 403; a non-manager gets 403/404
- [X] T085 [P] [US2] Write the Vitest spec `apps/service_accounts/src/tests/tokens.store.spec.ts`: the secret is kept only in the returned value and never written to the store

### Implementation for User Story 2

- [X] T086 [US2] Add `getAppIdsForUser(IUser $user)` to `lib/private/Authentication/Token/GrantableApps.php`, refactoring `getAppIds()` to share the logic (research R10); make T079 pass
- [X] T087 [US2] Call `ServiceAccountGate::tokenAllowed()` from `Session::validateToken()` and from the token branch of `logClientIn()` in `lib/private/User/Session.php`; make T078 pass
- [X] T088 [US2] Implement `apps/service_accounts/lib/Service/TokenService.php`: `issue`, `list`, `renew`, `revoke` and `serialize` (research R4). Call `PublicKeyTokenProvider::generateToken(uid, uid, null, name, PERMANENT_TOKEN, DO_NOT_REMEMBER, scope, expires)`. Validate scope with `TokenScopes::updateScope()` against `GrantableApps::getAppIdsForUser($serviceUser)`. Record `data-model.md` `ServiceToken.authtoken_id`, `ServiceToken.name`, `ServiceToken.lifetime`, `ServiceToken.created_by` (`user:<uid>`), `ServiceToken.created_at` and `ServiceToken.last_rotated_at`. Issue refuses beyond the maximum and renew caps it. Revoke invalidates `ServiceToken.authtoken_id` and `ServiceToken.pending_authtoken_id` and deletes the matching `PendingDelivery` row. Emit audit (`token.issued/renewed/revoked`) and Activity events without secrets. Make T080 pass
- [X] T089 [US2] Implement `apps/service_accounts/lib/Controller/TokensController.php` (`GET/POST /accounts/{id}/tokens`, `POST …/{tokenId}/renew`, `DELETE …/{tokenId}`), with access checks before every operation; make T081 pass
- [X] T090 [P] [US2] Implement `apps/service_accounts/lib/Listener/TokenUsedListener.php` (`UserLoggedInEvent` with `isTokenLogin()`, conditional `UPDATE … WHERE last_ip_at < now-60` on `data-model.md` `ServiceToken.last_ip` / `ServiceToken.last_ip_at`; add the throttled update method to `ServiceTokenMapper`) and `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` (current authtoken → delete record); register both in `apps/service_accounts/lib/AppInfo/Application.php`; make T083 pass
- [X] T091 [US2] Implement `apps/service_accounts/lib/Service/MailService.php` (`IMailer::createEMailTemplate('service_accounts.TokenExpiring')`, only managers with an email address) and `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` (daily). Use `data-model.md` `ServiceToken.expiry_notified_for` for de-duplication. Add a `token_expiring` subject with a *Renew* action to `apps/service_accounts/lib/Notification/Notifier.php`, and register the job in `apps/service_accounts/appinfo/info.xml`. Make T082 pass
- [X] T092 [US2] Implement the orphan cleanup in `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily): delete `oc_sa_tokens` rows whose authtoken no longer exists. Register it in `apps/service_accounts/appinfo/info.xml` and add a test in `apps/service_accounts/tests/Unit/BackgroundJob/CleanupJobTest.php`
- [X] T093 [US2] Add the Activity subjects `token_issued`, `token_renewed` and `token_revoked` to `apps/service_accounts/lib/Activity/Provider.php`
- [X] T094 [P] [US2] Create `apps/service_accounts/lib/Command/Token.php` (`service-accounts:token:list`, `service-accounts:token:revoke`; no issuing) per `contracts/occ-commands.md`, register it in `apps/service_accounts/appinfo/info.xml`, and add a test in `apps/service_accounts/tests/Unit/Command/TokenTest.php`
- [X] T095 [P] [US2] Create the tokens store `apps/service_accounts/src/store/tokens.ts`; make T085 pass
- [X] T096 [US2] Create `apps/service_accounts/src/components/TokenList.vue` (name, scope, created by, created at, expires at, last used, last IP, device name, legacy/expired badges, Renew/Revoke), `apps/service_accounts/src/components/IssueTokenDialog.vue` (reuses `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` and `utils/accessLevel.ts`; *Everything this account can reach* first and default; expiry limited to the maximum) and `apps/service_accounts/src/components/SecretOnceDialog.vue` (`NcPasswordField`, copy button, secret kept only in component state). Embed them in `apps/service_accounts/src/views/AccountPage.vue`
- [X] T097 [US2] Regenerate `apps/service_accounts/openapi.json` for the token routes

**Checkpoint**: US1 + US2 deliver usable service accounts. This is the P1 release scope.

---

## Phase 5: User Story 3 - Pair a device with a short code (Priority: P2)

**Goal**: Managers create a 6-digit code for 1–50 devices, valid for 7 days. Devices pair without a session and each gets its own token. Wrong tries and slots are enforced atomically, failures look identical, and used-up codes can be replaced.

**Independent Test**: quickstart.md Scenario 3. 3-device code with 4 parallel pairs gives exactly 3 successes. 5 parallel wrong codes followed by the correct one gives `used_up` and exactly one notification. Unknown, disabled and expired cases return byte-identical 403s. Replace invalidates the old code.

### Tests for User Story 3 ⚠️

- [X] T098 [P] [US3] Write `apps/service_accounts/tests/Integration/Db/PairingCodeMapperTest.php` (`@group DB`, run on sqlite and pgsql) for the conditional updates: the slot claim never exceeds `max_devices`, failed attempts never exceed 5, and the used-up transition affects exactly one row once
- [X] T099 [P] [US3] Write `apps/service_accounts/tests/Unit/Service/PairingServiceTest.php`. Cover: the code is 6 digits and stored only as an HMAC with a salt; creating a new code replaces the active one; replace keeps `max_devices` and returns `no_code` without a prior code; `invalid_max_devices` outside 1–50; `account_disabled`. Pairing: every failure reason returns the same generic result; the HMAC is computed for unknown accounts too; device-name normalisation (trim, strip control characters, truncate to 128, empty → "Paired device"); the token gets the default scope and the maximum lifetime; token creation rolls back if the slot claim fails; the managers are notified once on used-up
- [X] T100 [P] [US3] Write `apps/service_accounts/tests/Unit/Controller/PairingControllerTest.php` and `apps/service_accounts/tests/Unit/Controller/PairingCodesControllerTest.php`. Cover the 403 body of `contracts/pairing-api.md`, a malformed body giving 400 without touching counters, a code never present in GET responses, roles, and audit events with the remote address and without the code
- [X] T101 [P] [US3] Write the Behat feature `build/integration/service_accounts_features/pairing.feature` with a parallel-request step (curl multi) in `build/integration/features/bootstrap/ServiceAccountsContext.php`: 50 parallel requests give exactly N successes and exactly 5 counted failures (SC-006)
- [X] T102 [P] [US3] Add `defaultScope` tests to `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php`: valid scope stored, `null` means everything, invalid gives `invalid_scope`

### Implementation for User Story 3

- [X] T103 [US3] Add atomic methods to `apps/service_accounts/lib/Db/PairingCodeMapper.php`: `incrementFailed`, `markUsedUpIfLimitReached`, `claimSlot` and `markExhaustedIfFull`, as conditional `UPDATE`s whose affected-row count decides the outcome (research R5), on `data-model.md` `PairingCode.failed_attempts`, `PairingCode.devices_paired`, `PairingCode.max_devices`, `PairingCode.expires_at` and `PairingCode.state`. Add `replaceActive` inside a transaction so that at most one code per account is active. Make T098 pass
- [X] T104 [US3] Implement `apps/service_accounts/lib/Service/PairingService.php`: `create`, `replace`, `getState` and `pair`. Generate codes with `ISecureRandom::generate(6, CHAR_DIGITS)` and store `ICrypto::calculateHMAC(salt . ':' . code)` in `data-model.md` `PairingCode.code_hash` with `PairingCode.salt`, comparing with `hash_equals` (also against a dummy for unknown accounts). Compute `PairingCode.expires_at` as now + 7 d. Issue the token through `TokenService` in the same transaction as the slot claim, setting `ServiceToken.device_name`, `ServiceToken.pairing_code_id` and `ServiceToken.created_by` (`pairing:<code_id>`). Make T099 pass
- [X] T105 [US3] Implement `apps/service_accounts/lib/Controller/PairingController.php` (`POST /pair`, `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 120, period: 60)]`, no `#[BruteForceProtection]`). It returns the success and generic failure shapes of `contracts/pairing-api.md` and dispatches `service_accounts.pairing.succeeded`/`failed` audit events with the remote address
- [X] T106 [US3] Implement `apps/service_accounts/lib/Controller/PairingCodesController.php` (`GET/POST /accounts/{id}/pairing-code`, `POST …/replace`, manager and instance admin only), with a `setupSheetUrl` that points to a printable route; make T100 pass
- [X] T107 [US3] Add `defaultScope` to `AccountService::update()` in `apps/service_accounts/lib/Service/AccountService.php` and to `PUT /accounts/{id}` in `apps/service_accounts/lib/Controller/AccountsController.php`, validated like token scopes against the service account's grantable apps, per `data-model.md` `ServiceAccount.default_scope`; make T102 pass
- [X] T108 [US3] Add the `pairing_used_up` notification subject (with a *Replace code* link) to `apps/service_accounts/lib/Notification/Notifier.php`, and the Activity subjects `device_paired` and `pairing_code_used_up` to `apps/service_accounts/lib/Activity/Provider.php`
- [X] T109 [P] [US3] Create `apps/service_accounts/src/components/PairingCodeCard.vue`: max-devices input 1–50, the code shown once in the creation response with a printable setup sheet, and afterwards only the state, expiry and devices paired, with *Replace code* for used-up, exhausted and expired codes. Add a default-scope selector (reusing the access picker) to `apps/service_accounts/src/views/AccountPage.vue`
- [X] T110 [US3] Regenerate `apps/service_accounts/openapi.json` for the pairing routes

**Checkpoint**: Devices can pair safely under concurrency.

---

## Phase 6: User Story 4 - Managers give the account access through groups (Priority: P2)

**Goal**: Managers see the account's direct shares and groups, and add or remove groups they belong to (or are group admin of) that the instance allows sharing with. Nobody can add privileged groups.

**Independent Test**: quickstart.md Scenario 4. Adding `Warehouse Hall 3` makes its folder reachable with a token; removing the group removes access; adding `Finance` (manager not a member) gives `403 group_not_allowed`; adding `admin` gives `403 group_privileged`.

### Tests for User Story 4 ⚠️

- [X] T111 [P] [US4] Write `apps/service_accounts/tests/Unit/Service/GroupAccessServiceTest.php`. Cover: a group not shareable (excluded groups, `only_share_with_group_members`) → `group_not_allowed`; the manager is not a member or sub-admin → `group_not_allowed`; an instance admin may use any group; `admin` or a delegated group → `group_privileged`; the available-groups list contains only addable groups; audit and Activity events on add and remove
- [X] T112 [P] [US4] Write `apps/service_accounts/tests/Unit/Controller/GroupsControllerTest.php` (roles, error codes, the access view listing direct shares and groups with `canRemove`)
- [X] T113 [P] [US4] Write the Behat feature `build/integration/service_accounts_features/groups.feature`. Cover: add the group, PROPFIND with the token sees the group folder; remove it, the folder is gone; `Finance` → 403; `admin` via the app API, provisioning `addToGroup` and `occ group:adduser` → refused

### Implementation for User Story 4

- [X] T114 [US4] Implement `apps/service_accounts/lib/Service/GroupAccessService.php` (research R9): `listAccess` (groups and direct user shares via `IShareManager::getSharedWith`), `availableGroups`, `addToGroup` and `removeFromGroup`. All checks run before writing, ending with `ServiceAccountGate::assertMayJoinGroup()`. Emit the audit events `service_accounts.group.added/removed` and Activity events. Make T111 pass
- [X] T115 [US4] Implement `apps/service_accounts/lib/Controller/GroupsController.php` (`GET /accounts/{id}/access`, `GET …/groups/available`, `POST …/groups`, `DELETE …/groups/{groupId}`); make T112 pass
- [X] T116 [US4] Implement `apps/service_accounts/lib/Listener/GroupDeletedListener.php`, which removes group manager entries (`data-model.md` `ManagerEntry.principal` where `ManagerEntry.type` = group), and register it in `apps/service_accounts/lib/AppInfo/Application.php`, with a test in `apps/service_accounts/tests/Unit/Listener/GroupDeletedListenerTest.php`
- [X] T117 [US4] Add the Activity subjects `group_added` and `group_removed` to `apps/service_accounts/lib/Activity/Provider.php`
- [X] T118 [P] [US4] Create `apps/service_accounts/src/components/AccessSection.vue` (direct shares and group list with remove buttons) and `apps/service_accounts/src/components/AddToGroupDialog.vue` (the group picker known from the sharing dialog, fed by `groups/available`), and embed them in `apps/service_accounts/src/views/AccountPage.vue`
- [X] T119 [US4] Regenerate `apps/service_accounts/openapi.json` for the group routes

**Checkpoint**: Managers handle access without an IT ticket.

---

## Phase 7: User Story 5 - Disable, delete and keep managers current (Priority: P2)

**Goal**: Disabling cuts every credential, pairing code and delivery at once. Deleting removes all app data. Deleting a manager cleans up and alerts admins when no user manager is left.

**Independent Test**: quickstart.md Scenario 5. Disable gives 401 on every token and makes the code fail; re-enable restores unexpired tokens but not the code; deleting the only manager gives a `no_user_manager` notification to admins and service-account admins; `occ service-accounts:delete --force` removes every `oc_sa_*` row.

### Tests for User Story 5 ⚠️

- [X] T120 [P] [US5] Add disable/enable/delete tests to `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php`: disable calls `IUser::setEnabled(false)`, plus audit and Activity; delete is for instance admins only; delete runs normal user deletion
- [X] T121 [P] [US5] Write `apps/service_accounts/tests/Unit/Listener/UserChangedListenerTest.php` (disable → pending deliveries deleted, active code set to `cancelled_by_disable`, which stays that way after re-enable) and `apps/service_accounts/tests/Unit/Listener/UserDeletedListenerTest.php`. For a deleted service account, every app row is removed. For a deleted person, their manager entries and scan records are removed and `no_user_manager` is sent once to admins and service-account admins for each orphaned account
- [X] T122 [P] [US5] Write the Behat feature `build/integration/service_accounts_features/lifecycle.feature`: disable gives 401 for all tokens and makes pairing fail; enable lets unexpired tokens work and keeps the old code failing; delete leaves no app rows

### Implementation for User Story 5

- [X] T123 [US5] Add `disable()`, `enable()` and `delete()` to `apps/service_accounts/lib/Service/AccountService.php`, and the routes `POST /accounts/{id}/disable`, `POST /accounts/{id}/enable` (instance admin, service-account admin, manager) and `DELETE /accounts/{id}` (instance admin only) to `apps/service_accounts/lib/Controller/AccountsController.php`; make T120 pass
- [X] T124 [US5] Implement `apps/service_accounts/lib/Listener/UserChangedListener.php` (`enabled` → false). It deletes the account's `PendingDelivery` rows and invalidates their `data-model.md` `ServiceToken.pending_authtoken_id`, sets the active `PairingCode.state` to `cancelled_by_disable`, and emits Activity and audit events. Register it in `apps/service_accounts/lib/AppInfo/Application.php`
- [X] T125 [US5] Implement `apps/service_accounts/lib/Listener/UserDeletedListener.php` per `data-model.md` → Lifecycle hooks (service account: delete account, managers, tokens, codes, pending deliveries, log and scan records; person: remove manager entries and scan records, notify on orphaned accounts). Add the `no_user_manager` subject to `apps/service_accounts/lib/Notification/Notifier.php` and register the listener in `apps/service_accounts/lib/AppInfo/Application.php`. Make T121 pass
- [X] T126 [US5] Add the Activity subjects `account_disabled` and `account_enabled` to `apps/service_accounts/lib/Activity/Provider.php`
- [X] T127 [P] [US5] Create `apps/service_accounts/lib/Command/Disable.php`, `apps/service_accounts/lib/Command/Enable.php` and `apps/service_accounts/lib/Command/Delete.php` (confirmation unless `--force`) per `contracts/occ-commands.md`, register them in `apps/service_accounts/appinfo/info.xml`, and add tests in `apps/service_accounts/tests/Unit/Command/LifecycleCommandsTest.php`
- [X] T128 [US5] Add Disable/Enable actions to `apps/service_accounts/src/views/AccountPage.vue` and a Delete action (instance admins only, with confirmation) to `apps/service_accounts/src/views/AccountList.vue`, and show an "orphaned" marker for accounts with `hasUserManager = false`
- [X] T129 [US5] Regenerate `apps/service_accounts/openapi.json` for the lifecycle routes

**Checkpoint**: Incident response is one click, and P2 scope is complete together with US3 and US4.

---

## Phase 8: User Story 6 - Automatic rotation and push delivery to an integration (Priority: P3)

**Goal**: With a confirmed delivery URL, every token is rotated every 30 days and the new secret is POSTed to the URL. The old secret stays valid until a 2xx response, retries run for 24 hours, every attempt is logged without secrets, and SSRF-unsafe destinations are refused. Integrations can propose a URL and read their log.

**Independent Test**: quickstart.md Scenario 6. A local receiver gets the payload and the new secret works while the old one fails; a 500 response triggers retries while the old secret works, and after the deadline the secret is discarded and managers are notified; a 302 is not followed; loopback, metadata and self URLs are refused; a token-proposed URL stays pending until confirmed; the log contains no secrets.

### Tests for User Story 6 ⚠️

- [X] T130 [P] [US6] Write `apps/service_accounts/tests/Unit/Service/DeliveryUrlValidatorTest.php` with a data provider covering every rule of research R6 and `contracts/delivery-webhook.md` → Destination rules: https required unless `allow_http_delivery`; credentials in the URL refused; length > 2048 refused; loopback, unspecified, link-local, `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, multicast, IPv4-mapped forms, trusted domains, `overwrite.cli.url` and server address refused; RFC 1918, ULA and CGNAT allowed; a host with mixed good and bad A/AAAA records refused
- [X] T131 [P] [US6] Write `apps/service_accounts/tests/Unit/Service/DeliveryServiceTest.php`. Cover: client options (`allow_redirects` false, 10 s timeouts, no proxy, `CURLOPT_RESOLVE` pinning, `on_stats` primary-IP check, `http_errors` false); 2xx is success, 3xx is `redirect`, 4xx/5xx/timeout are failures; the excerpt is capped at 4096 bytes; the log entry never contains the secret; the payload shape and headers; the test payload uses `test-not-a-secret` and `token_id` 0
- [X] T132 [P] [US6] Write `apps/service_accounts/tests/Unit/Service/RotationServiceTest.php`. Cover: rotation creates a second authtoken with the same scope and `expires` and stores the encrypted pending secret; success swaps `authtoken_id`, invalidates the old row and deletes the secret; abandonment after the deadline invalidates the pending row, keeps the old one, notifies managers once and leaves `last_rotated_at` unchanged; the backoff schedule (1, 5, 15, 30 min, then hourly); a target URL different from the current active URL cancels without sending; rotation is skipped when the account is disabled, delivery is turned off or there is no active URL
- [X] T133 [P] [US6] Write `apps/service_accounts/tests/Unit/BackgroundJob/RotationJobTest.php` and `apps/service_accounts/tests/Unit/BackgroundJob/DeliveryJobTest.php` (due selection in batches of 100, first attempt immediate, claiming via `locked_until` so that two workers never send the same row), and `apps/service_accounts/tests/Integration/Db/PendingDeliveryMapperTest.php` (`@group DB`) for the conditional claim
- [X] T134 [P] [US6] Write `apps/service_accounts/tests/Unit/Controller/DeliveryControllerTest.php` and `apps/service_accounts/tests/Unit/Controller/SelfControllerTest.php`. Cover roles; confirm by a token refused; self routes only for the caller's own account, refused for a personal account; `delivery_disabled`, `url_*`, `no_url` and `nothing_to_confirm`; changing or removing the URL cancels pending deliveries
- [X] T135 [P] [US6] Write the Behat feature `build/integration/service_accounts_features/delivery.feature`, with a context step that starts a PHP built-in receiver on a non-loopback address. Cover: rotation success, failure with retry, redirect not followed, propose and confirm, and self-rotation via `POST /ocs/v2.php/core/apppassword/rotate` keeping the token ID and expiry (FR-017)

### Implementation for User Story 6

- [X] T136 [US6] Implement `apps/service_accounts/lib/Service/DeliveryUrlValidator.php` (research R6) for `data-model.md` `ServiceAccount.delivery_url`. It has two methods: `validateForSave(url): ValidatedTarget` (scheme, credentials, length, DNS resolution, address policy, self-detection) and `revalidate(url): ValidatedTarget`, which returns the pinned IPs. Make T130 pass
- [X] T137 [US6] Implement `apps/service_accounts/lib/Service/DeliveryService.php`. It provides `send(target, payload, kind, tokenId)` with the client options of research R6, records a log entry per `data-model.md` `DeliveryLogEntry.kind`, `DeliveryLogEntry.http_status`, `DeliveryLogEntry.error`, `DeliveryLogEntry.duration_ms` and `DeliveryLogEntry.response_excerpt`, and provides `sendTest(account)`. Make T131 pass
- [X] T138 [US6] Implement `apps/service_accounts/lib/Service/RotationService.php`: `startRotation(token)`, `attempt(pending)`, `abandon(pending)` and `cancelForToken/cancelForAccount(reason)`, on `data-model.md` `ServiceToken.pending_authtoken_id`, `ServiceToken.last_rotated_at`, `PendingDelivery.target_url`, `PendingDelivery.encrypted_secret` (`ICrypto::encrypt`), `PendingDelivery.attempts`, `PendingDelivery.deadline` and `PendingDelivery.next_attempt_at`. Emit `token_rotated` Activity and audit events. Make T132 pass
- [X] T139 [US6] Add `findDueForRotation(now, limit)` to `apps/service_accounts/lib/Db/ServiceTokenMapper.php` and `claimDue(now, lockUntil)` to `apps/service_accounts/lib/Db/PendingDeliveryMapper.php` (conditional `UPDATE` on `data-model.md` `PendingDelivery.locked_until`)
- [X] T140 [US6] Implement `apps/service_accounts/lib/BackgroundJob/RotationJob.php` (hourly, `TIME_SENSITIVE`) and `apps/service_accounts/lib/BackgroundJob/DeliveryJob.php` (every 5 min), and register them in `apps/service_accounts/appinfo/info.xml`; make T133 pass
- [X] T141 [US6] Wire cancellation of pending deliveries into every trigger of FR-030. `TokenService::revoke()` in `apps/service_accounts/lib/Service/TokenService.php` cancels by token. `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` handles a pending authtoken by clearing the pending row and `ServiceToken.pending_authtoken_id`. `apps/service_accounts/lib/Listener/UserChangedListener.php` and `UserDeletedListener.php` route through `RotationService::cancelForAccount`. `SettingsService::setDeliveryEnabled(false)` in `apps/service_accounts/lib/Service/SettingsService.php` cancels every pending delivery
- [X] T142 [US6] Add `setDeliveryUrl` (manager or admin → active), `proposeDeliveryUrl` (token → proposed, notify managers), `confirmDeliveryUrl` and `removeDeliveryUrl` to `apps/service_accounts/lib/Service/AccountService.php`. They set `data-model.md` `ServiceAccount.delivery_url`, `ServiceAccount.delivery_state`, `ServiceAccount.delivery_set_by` and `ServiceAccount.delivery_set_at`, cancel pending deliveries on every change, refuse when delivery is turned off instance-wide, and emit `delivery_url.proposed/confirmed/changed` audit and Activity events
- [X] T143 [US6] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` (`PUT/DELETE /accounts/{id}/delivery`, `POST …/delivery/confirm`, `POST …/delivery/test`, `GET …/delivery/log`) and `apps/service_accounts/lib/Controller/SelfController.php` (`GET /self`, `PUT /self/delivery` → 202 proposed, `POST /self/delivery/test`, `GET /self/delivery/log`, `#[NoAdminRequired]`, `#[NoTokenScopeRequired]`, caller must be a service token via `AccessService::assertSelfToken`); make T134 pass
- [X] T144 [US6] Add the notification subjects `delivery_url_proposed` (with a *Confirm* action) and `delivery_failed` to `apps/service_accounts/lib/Notification/Notifier.php`, and the Activity subjects `token_rotated`, `delivery_url_proposed`, `delivery_url_confirmed`, `delivery_url_changed` and `delivery_failed` to `apps/service_accounts/lib/Activity/Provider.php`
- [X] T145 [US6] Extend `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` with delivery-log retention: keep the newest 100 rows per account and delete rows older than 30 days (research R16), by `data-model.md` `DeliveryLogEntry.created_at`. Extend `apps/service_accounts/tests/Unit/BackgroundJob/CleanupJobTest.php`
- [X] T146 [P] [US6] Create `apps/service_accounts/src/components/DeliverySection.vue` (URL field, active/proposed state with *Confirm*, remove, *Send test delivery* with the result shown, hidden when delivery is off instance-wide) and `apps/service_accounts/src/components/DeliveryLog.vue` (time, URL, status, error, duration, excerpt; paginated), and embed them in `apps/service_accounts/src/views/AccountPage.vue`. Show the *rotation pending* state in `apps/service_accounts/src/components/TokenList.vue`
- [X] T147 [US6] Regenerate `apps/service_accounts/openapi.json` for the delivery and self routes

**Checkpoint**: Large fleets rotate without manual secret handling.

---

## Phase 9: User Story 7 - Scan to me (Priority: P3)

**Goal**: A copier service account uploads scans into the right person's own Scans folder by username or badge number. It can list only that person's recent deliveries from this account and reprint one of them. The person gets an Activity entry and chooses their folder in Files settings.

**Independent Test**: quickstart.md Scenario 7. Upload by username and by badge, check the collision suffix, `/Scans` creation and the Activity entry; the recent list shows at most 5 own deliveries within 15 minutes; any other file ID gives 404; a shared folder as Scans folder gives `folder_not_own`; a read-only token gets 403 on upload.

### Tests for User Story 7 ⚠️

- [X] T148 [P] [US7] Add badge-number tests to `tests/lib/Accounts/AccountManagerTest.php`: the default scope is private and only private/local are allowed, the format check, an empty value clears it, assigning a number held by another user throws `InvalidArgumentException`, and `searchUsers` by badge works
- [X] T149 [P] [US7] Add tests to `apps/provisioning_api/tests/Controller/UsersControllerTest.php`: an admin or delegated admin can set `badge_number` via `editUser`; sub-admins and the person themselves are refused; a duplicate gives 400; `getUserData` returns `badge_number` to admins and to the person only
- [X] T150 [P] [US7] Write `apps/service_accounts/tests/Unit/Service/ScanToMeServiceTest.php`. Recipient resolution: username, `badge:<n>` with exactly one match, no or several matches → not found, disabled, service account and outside receiver groups → not found. Folder resolution: configured own folder, a shared, external, missing or read-only folder falls back to `/Scans` and is created if missing, and the setting is left unchanged. Upload: names are sanitised (path separators, reserved names), `Referral (2).pdf` on collision, never overwritten, quota → 507, a delivery record is written and the Activity entry created. Recent list: at most 5, newest first, only own deliveries within 15 minutes still inside the Scans folder. Download and preview: 404 without a matching record
- [X] T151 [P] [US7] Write `apps/service_accounts/tests/Unit/Controller/ScanToMeControllerTest.php` (preconditions in the order of `contracts/scan-to-me-api.md`, `#[TokenScope]` attributes present on each route) and `apps/service_accounts/tests/Unit/Controller/ScanSettingsControllerTest.php` (only own folders accepted, `folder_not_own` otherwise)
- [X] T152 [P] [US7] Write the Behat feature `build/integration/service_accounts_features/scan-to-me.feature`, which covers acceptance scenarios 1–8 of US7

### Implementation for User Story 7 — badge number (core)

- [X] T153 [US7] Add `PROPERTY_BADGE_NUMBER = 'badge_number'` (`@since 36.0.0`) to `lib/public/Accounts/IAccountManager.php` and to its property lists, per `data-model.md` → Core-owned data (`badge_number`)
- [X] T154 [US7] Implement the default private scope, allowed scopes, format validation and the uniqueness check in `updateUser()` in `lib/private/Accounts/AccountManager.php`, and make badge numbers not self-editable in `lib/private/User/User.php::canEditProperty()`; make T148 pass
- [X] T155 [US7] Allow `badge_number` in the admin / delegated-admin block of `editUser` in `apps/provisioning_api/lib/Controller/UsersController.php` (duplicate → OCS 400) and return it from `apps/provisioning_api/lib/Controller/AUserDataOCSController.php` to admins and to the person themselves. Update `apps/provisioning_api/lib/ResponseDefinitions.php` and regenerate `apps/provisioning_api/openapi*.json`. Make T149 pass
- [X] T156 [P] [US7] Show the badge number read-only to the person in `apps/settings/src/sections/profile-contact/components/BadgeNumberSection.vue` (modelled on `PronounsSection.vue`), included from `apps/settings/src/sections/profile-contact/ProfileContactSettings.vue`, and expose the value in `apps/settings/lib/Settings/Personal/PersonalInfo.php`

### Implementation for User Story 7 — app

- [X] T157 [US7] Implement `apps/service_accounts/lib/Service/ScanToMeService.php` (research R11). Resolve the recipient via `IUserManager` or `IAccountManager::searchUsers(PROPERTY_BADGE_NUMBER)`. Resolve the folder from user config `service_accounts/scans_folder` (`data-model.md` → Core-owned data `scans_folder`) with the `/Scans` fallback. Write with `IFilenameValidator::sanitizeFilename`, then `getNonExistingName`, then `newFile`. Record per `data-model.md` `ScanDelivery.account_uid`, `ScanDelivery.recipient_uid`, `ScanDelivery.file_id` and `ScanDelivery.delivered_at`. Build the recent list from the record joined with existence checks, and serve download and preview via `IPreview` only with a matching record. Make T150 pass
- [X] T158 [US7] Implement `apps/service_accounts/lib/Controller/ScanToMeController.php`: `POST /scan/recipients/{recipient}/files` with `#[TokenScope(FILES_WRITE)]`, and `GET …/recent`, `GET …/files/{fileId}/preview` and `GET …/files/{fileId}` with `#[TokenScope(FILES_READ)]`. Check the preconditions of `contracts/scan-to-me-api.md` in the stated order before any file access. Make the scan-to-me part of T151 pass
- [X] T159 [US7] Add `setScanToMe(enabled, receiverGroups)` to `apps/service_accounts/lib/Service/AccountService.php` (validating that the groups exist) and `PUT /accounts/{id}/scan-to-me` (instance admin and manager; service tokens refused) to `apps/service_accounts/lib/Controller/AccountsController.php`, per `data-model.md` `ServiceAccount.scan_to_me` and `ServiceAccount.scan_receiver_groups`
- [X] T160 [US7] Implement `apps/service_accounts/lib/Controller/ScanSettingsController.php` (`GET/PUT /scans-folder`, any personal account, own home storage only, not a share or external storage); make the settings part of T151 pass
- [X] T161 [US7] Add the Activity subject `scan_received` ("{account} scanned {file} to your Scans folder", author = service account) to `apps/service_accounts/lib/Activity/Provider.php`, and add a *Scans* filter or setting entry in `apps/service_accounts/lib/Activity/Setting.php`
- [X] T162 [US7] Extend `apps/service_accounts/lib/Listener/GroupDeletedListener.php` to remove deleted groups from `data-model.md` `ServiceAccount.scan_receiver_groups`, and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` to prune `ScanDelivery` rows older than 1 day; extend their tests
- [X] T163 [US7] Implement `apps/service_accounts/lib/Listener/LoadFilesSettingsListener.php` (`LoadAdditionalScriptsEvent` → load the `files-settings` entry) and register it in `apps/service_accounts/lib/AppInfo/Application.php`
- [X] T164 [P] [US7] Create `apps/service_accounts/src/components/ScansFolderSetting.vue` (Files picker limited to the user's own folders, showing the effective path) and register it through `OCA.Files.Settings.register(...)` in `apps/service_accounts/src/files-settings.ts`
- [X] T165 [P] [US7] Create `apps/service_accounts/src/components/ScanToMeSection.vue` (on/off and receivers: everyone or selected groups) and embed it in `apps/service_accounts/src/views/AccountPage.vue`
- [X] T166 [US7] Regenerate `apps/service_accounts/openapi.json` for the scan and scans-folder routes

**Checkpoint**: Scan to me works end to end on a shared copier.

---

## Phase 10: User Story 8 - Convert an existing shared account (Priority: P3)

**Goal**: Instance admins convert a Database-backend personal account into a service account in place. Files, shares and groups are kept; the password and browser sessions are removed; existing app passwords become listed legacy credentials with an expiry.

**Independent Test**: quickstart.md Scenario 8. Converting `scanner` with `--manager-user=tomasz` keeps the data, refuses password login, ends the browser session, and lists both app passwords as legacy with `expiresAt` = now + max. Converting `admin` fails, and so does converting without a manager, which leaves the account unchanged.

### Tests for User Story 8 ⚠️

- [X] T167 [P] [US8] Write `apps/service_accounts/tests/Unit/Service/ConversionServiceTest.php`. Refused with `not_convertible`: admin group member, delegated group member, sub-admin, non-Database backend, already a service account. Without a manager → `manager_user_required` with nothing changed. On success: marker set, password removed, `TEMPORARY_TOKEN`s and remember-me tokens removed, each `PERMANENT_TOKEN` gets `expires` = now + max and a legacy record, `converted_at` is set, and notifications, audit and Activity are sent
- [X] T168 [P] [US8] Add convert tests to `apps/service_accounts/tests/Unit/Controller/AccountsControllerTest.php` (instance admin only; a service-account admin gets 403) and write `apps/service_accounts/tests/Unit/Command/ConvertTest.php` (exit codes, account unchanged on failure)
- [X] T169 [P] [US8] Write the Behat feature `build/integration/service_accounts_features/conversion.feature`, which covers acceptance scenarios 1–4 of US8

### Implementation for User Story 8

- [X] T170 [US8] Add `assertConvertible(IUser $user)` to `lib/private/User/ServiceAccountGate.php` (Database backend, not a service account, not in `admin` or a delegated group, not a sub-admin) and extend `tests/lib/User/ServiceAccountGateTest.php`
- [X] T171 [US8] Implement `apps/service_accounts/lib/Service/ConversionService.php` (research R14). It runs in a DB transaction where possible, validates the managers with `ManagerService` before any change, and sets `data-model.md` `ServiceAccount.converted_at`, `ServiceToken.legacy` (true) and `ServiceToken.created_by` (null) for adopted app passwords, with `ServiceToken.lifetime` = the current maximum. It emits the `service_accounts.account.converted` audit event. Make T167 pass
- [X] T172 [US8] Add `POST /accounts/convert` (instance admin only) to `apps/service_accounts/lib/Controller/AccountsController.php`, and create `apps/service_accounts/lib/Command/Convert.php` per `contracts/occ-commands.md`, registered in `apps/service_accounts/appinfo/info.xml`; make T168 pass
- [X] T173 [P] [US8] Create `apps/service_accounts/src/components/ConvertAccountDialog.vue` (account picker, managers, description, warning about password and session removal) and add a *Convert existing account* action for instance admins to `apps/service_accounts/src/views/AccountList.vue`. Mark legacy credentials in `apps/service_accounts/src/components/TokenList.vue`
- [X] T174 [US8] Regenerate `apps/service_accounts/openapi.json` for the convert route

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, generated artefacts, end-to-end check and live validation across all stories

- [X] T175 [P] Add a Playwright end-to-end test `tests/playwright/e2e/service_accounts/manager-flow.spec.ts`: an admin creates an account, the manager issues a token, the secret is shown once and is not visible after a reload
- [X] T176 [P] Add a feature-switch Behat scenario to `build/integration/service_accounts_features/feature-switch.feature`. With `service_accounts/enabled` false: tokens give 401, pairing gives 403, no rotation runs and sign-in stays refused. After turning it back on, tokens work again
- [X] T177 [P] Add a secret-leak regression test `apps/service_accounts/tests/Integration/SecretLeakTest.php`. Issue, pair and rotate, then assert that the secret and the code do not appear in the captured log output, notifications, Activity parameters, audit event parameters, the delivery log or any list/GET response (FR-013)
- [X] T178 Run `build/autoloaderchecker.sh`, regenerate `apps/service_accounts/composer/composer/autoload_classmap.php` and `apps/service_accounts/composer/composer/autoload_static.php`, and fix any mismatch
- [X] T179 Run `composer run openapi` and commit the updated `apps/service_accounts/openapi.json`, `apps/provisioning_api/openapi*.json` and root `openapi.json`
- [X] T180 [P] Run `composer run cs:fix`, `composer run psalm` and `npm run lint`, and fix findings in the touched files only
- [X] T181 [P] Check that the hot path performs as planned: `ServiceAccountGate` adds no DB query per token request beyond the cached `IUserConfig` reads (add an assertion in `tests/lib/User/ServiceAccountGateTest.php` with a query-counting mock)
- [X] T182 Run the full test matrix from `specs/001-service-accounts/quickstart.md` → Automated tests (sqlite and pgsql), then walk through quickstart Scenarios 1–8 and the feature switch on a live instance, and give the contributor the manual test steps (AGENTS.md)
- [X] T183 Before opening PRs, confirm that a maintainer discussion ticket exists and split the branch into the 5 PRs listed in plan.md → Proposed PR split; each commit follows Conventional Commits with an `Assisted-by:` trailer and no agent `Signed-off-by`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phases 3–10)**: All depend on Foundational
- **Polish (Phase 11)**: Depends on the stories being delivered

### User Story Dependencies

| Story | Priority | Depends on | Notes |
|---|---|---|---|
| US1 Create & hand over | P1 | Foundational | MVP |
| US2 Tokens | P1 | US1 (accounts must exist) | Completes the P1 release |
| US3 Pairing | P2 | US2 (`TokenService::issue`) | |
| US4 Groups | P2 | US1 | Independent of US2 for implementation; its Behat test issues a token, so it needs US2 to run |
| US5 Disable/delete | P2 | US1, US2 | Uses the foundational mappers, so it doesn't need US3/US6 to clean up their rows |
| US6 Rotation & delivery | P3 | US2 | T141 also touches the listeners from US5; if US5 isn't done yet, create those listeners here |
| US7 Scan to me | P3 | US2 | The core badge-number tasks (T148, T149, T153–T156) depend only on Foundational |
| US8 Conversion | P3 | US1, US2 (legacy token records, token list) | |

### Within Each User Story

- Tests are written first and fail before the implementation
- Core changes before app services that rely on them
- Db/mapper methods before services, services before controllers, controllers before UI
- Regenerate `openapi.json` last in each story

### Parallel Opportunities

- Setup: T002, T003, T005, T006, T007, T008 in parallel after T001
- Foundational: all test tasks (T009–T014) in parallel; T024–T028 (entities/mappers) in parallel after T023; T031–T034, T036, T037 in parallel
- US1: all test tasks T038–T051 in parallel; the core refusals T054–T057 in parallel; T066 and T068 in parallel with the app services; T073 and T074 in parallel
- After US2: US3, US4, US6 and US7 can run in parallel by different developers (US4 can start right after US1)
- The core badge-number work of US7 (T153–T156) can run in parallel with any app story

---

## Parallel Example: User Story 1

```bash
# Tests first, all in parallel:
Task: "T038 ServiceAccountCheckCommandTest in tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php"
Task: "T041 LostController refusal tests in tests/Core/Controller/LostControllerTest.php"
Task: "T044 ManagerServiceTest in apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php"
Task: "T047 UserPlugin isServiceAccount tests in tests/lib/Collaboration/Collaborators/UserPluginTest.php"

# Then the independent core refusals together:
Task: "T054 User::setPassword refusal in lib/private/User/User.php"
Task: "T055 LostController in core/Controller/LostController.php"
Task: "T056 Login Flow controllers in core/Controller/ClientFlowLogin*.php"
Task: "T057 App password minting refusals in core/Controller/AppPasswordController.php"
```

## Parallel Example: User Story 6

```bash
Task: "T130 DeliveryUrlValidatorTest"
Task: "T131 DeliveryServiceTest"
Task: "T132 RotationServiceTest"
Task: "T134 DeliveryControllerTest + SelfControllerTest"
# then T136 → T137 → T138 sequentially (each builds on the previous service)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1)
3. **Stop and validate**: quickstart Scenario 1 on a live instance
4. Note that the MVP account cannot do anything useful until US2 ships, so US1 + US2 together form the first releasable increment (P1)

### Incremental Delivery (matches plan.md → Proposed PR split)

1. PR 1, core gate: T009–T021, T038–T043, T050, T052–T058, T078, T087
2. PR 2, core badge and service flag: T047, T049, T066, T068–T072, T148, T149, T153–T156
3. PR 3, app P1: Setup, the remaining Foundational tasks, US1 app tasks, US2 app tasks, and US5 (see note)
4. PR 4, app P2: US3, US4, US8, plus the remaining occ commands
5. PR 5, app P3: US6, US7 app tasks

Plan.md puts US5 into PR 3, so the story phases above can be merged in PR order even though US5 is labelled P2 in the spec. The app stays disabled by default until PR 4.

### Parallel Team Strategy

1. The whole team does Setup and Foundational
2. Developer A: US1 → US2 (critical path). Developer B: core badge-number work (US7 core) and the US1 sharing/Accounts-list badge
3. After US2: A → US3 / US5, B → US4 → US8, C → US6, D → US7 (app)

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- Secrets (token, pairing code) must never be logged, stored unencrypted, or returned outside the 🔑 creation responses
- Authorization runs on the server before every guarded read or write (FR-008, AGENTS.md)
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own
- Warn the contributor if a single PR approaches several thousand changed lines; follow the 5-PR split

---

## Implementation Notes

Decisions made during `/speckit-implement` (nobody was available for questions; please review):

1. **`oc_sa_accounts` has an `id` primary key plus a unique `uid` index** instead of `uid` as primary key, because `OCP\AppFramework\Db\Entity`/`QBMapper` require an `id` column.
2. **Token commands are two classes**, `Command/TokenList.php` (`service-accounts:token:list`) and `Command/TokenRevoke.php` (`service-accounts:token:revoke`), because each occ command is one Symfony command class.
3. **The shared base controller is `AServiceAccountsOCSController`**, so the OpenAPI extractor recognises the subclasses as OCS controllers. Every route documents the error statuses of its error helper (400/403/404/409/410).
4. **A service-token actor** is any request whose session user is a service account, because service accounts can only authenticate with tokens. `AccessService::getCurrentServiceToken()` maps the session `app_password` to the `oc_sa_tokens` record (current or pending secret).
5. **Delivery URL changes live in `AccountService`** (T142). Rotation, delivery and cancellation live in `RotationService`/`DeliveryService`. `RotationService::cancelForToken/cancelForAccount/cancelAll` is the single cancellation path used by revoke, listeners and the settings switch.
6. **`ServiceTokenMapper::findDueForRotation()` excludes disabled accounts in SQL**, so a batch is never filled with tokens that can't rotate.
7. **Rotation activity and audit entries use the actor `system:rotation`.** The rotated payload and pairing codes are passed as `#[\SensitiveParameter]` so they never appear in stack traces.
8. **Additional error codes**: `invalid_description`, `invalid_display_name` and `invalid_group`. A service account can't be its own manager.
9. **Badge lookup for Scan to me** queries `oc_accounts_data` directly with a limit of 2. A duplicated badge resolves to "recipient not found", because `IAccountManager::searchUsers()` collapses duplicates.
10. **The sharing-dialog *Service* badge** is shown in the search results (`SharingInput.vue` option slot). Existing share entries are unchanged, because share data carries no service-account flag.
11. **Printable pairing setup sheet** is built in the browser from the creation response, so the code never appears in a URL.
12. **T182 / T183 validation status**:
    - PHPUnit for the app (333 tests) and for every changed core and app suite passed on sqlite. The app suite and the DB-backed core suites also passed on PostgreSQL 16.
    - A live smoke test against a PHP built-in server covered: create via occ, issue a token, DAV MKCOL/PROPFIND with Basic and Bearer, no secret in the list, `getapppassword` and the manager API refused for a service token, password logins refused, pairing (wrong code / unknown account give an identical 403; correct code works), disable/enable, and the old code staying invalid after re-enable.
    - With the account disabled, DAV returns 503 (core behaviour for any disabled user), not 401.
    - Behat was only dry-run (all steps defined). Playwright was not run.
    - `dist/` assets were not recompiled: the local Node 22 produces different chunk hashes than the required Node 24. Run `npm run build` with Node 24, or use the `/compile` bot.
    - Opening the discussion ticket and splitting into the 5 PRs of plan.md is left to the contributor: no commits or PRs were made, as instructed.
