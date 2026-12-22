---

description: "Task list for implementing Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (ocs-api.md, permissions.md, core-auth.md, delivery-webhook.md, occ-commands.md), quickstart.md

**Tests**: Included. The repository rules (AGENTS.md: "every logic change must come with tests that would fail if that logic broke") and plan.md gate G2 make tests mandatory. Within each story, write the tests first and make sure they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Delivery as stacked PRs follows plan.md "Delivery phases" (PR 1 = Phase 2 core part; PR 2 = Phases 1, 2 app part, 3, 4; PR 3 = Phases 5, 7; PR 4 = Phase 6; PR 5 = Phase 8; PR 6 = Phase 9; Phase 10 ships with PR 2 for its core part and with PR 5 for its delivery keys).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names its exact file path(s)

## Conventions that apply to every task

- New PHP files: `declare(strict_types=1)`, SPDX header `AGPL-3.0-or-later` (AGENTS.md "License headers"); new TS/Vue files use the matching SPDX comment.
- After adding PHP files, regenerate the autoloader (`apps/service_accounts/composer/` or `lib/composer/`) and run `build/autoloaderchecker.sh`.
- Permission checks call `PermissionService::assert()` at the start of the service method, before any read or write ([contracts/permissions.md](./contracts/permissions.md)).
- Token secrets and pairing codes are never passed to a logger, Activity event or audit event.
- Field constraints are canonical in [data-model.md](./data-model.md); tasks cite them as `data-model.md Entity.field` instead of restating them.
- Commits: Conventional Commits with an `Assisted-by:` trailer, no agent `Signed-off-by` (plan.md gate G5).

## Path Conventions

- Core: `lib/private/`, `lib/unstable/`, `core/`, `tests/lib/`, `tests/Core/`
- New app: `apps/service_accounts/{appinfo,lib,src,templates,tests}`
- Existing apps touched: `apps/provisioning_api`, `apps/settings`, `apps/files`, `apps/files_sharing`
- Behat: `build/integration/service_accounts_features/`, suite registered in `build/integration/behat.php`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the shipped app skeleton and the build/test wiring.

- [X] T001 Create `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, version `1.0.0`, Nextcloud min/max 36, `<default_enable/>`, empty `<settings>`, `<background-jobs>` and `<commands>` sections to be filled by later tasks)
- [X] T002 Ship the app: add `service_accounts` to `shippedApps` and `defaultEnabled` in `core/shipped.json` and whitelist `!/apps/service_accounts` in `.gitignore` (same places as `webhook_listeners`)
- [X] T003 [P] Create `apps/service_accounts/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()`/`boot()` to be extended by later tasks
- [X] T004 [P] Create app `ConfigLexicon` in `apps/service_accounts/lib/ConfigLexicon.php` declaring the app-config keys data-model.md `app configuration.enabled`, `app configuration.keep_tokens_when_disabled`, `app configuration.max_token_lifetime_days`, `app configuration.manager_policy`, `app configuration.manager_groups`, `app configuration.delivery_enabled`, `app configuration.delivery_allowlist`, `app configuration.delivery_allow_http`, `app configuration.badge_self_edit`, `app configuration.registration_window_hours`, and the user-config keys data-model.md `Person preferences.scans_folder` and `service_accounts/description` (see Notes, decision D1); register it in `Application::register()`
- [X] T005 [P] Create `apps/service_accounts/lib/TokenScopes.php` with constants `SCAN = 'service_accounts:scan'` and `INTEGRATION = 'service_accounts:integration'` (research.md R6)
- [X] T006 [P] Create `apps/service_accounts/lib/ResponseDefinitions.php` with the psalm types `ServiceAccountsManager`, `ServiceAccountsAccount`, `ServiceAccountsToken`, `ServiceAccountsTokenWithSecret`, `ServiceAccountsPairingCode`, `ServiceAccountsPairingCodeWithSecret`, `ServiceAccountsDeliveryAttempt`, `ServiceAccountsScanFile` exactly as in contracts/ocs-api.md "Types"
- [X] T007 [P] Create the app autoloader in `apps/service_accounts/composer/` (`composer.json`, `composer.lock` and generated `composer/autoload_*.php`, modelled on `apps/webhook_listeners/composer/`)
- [X] T008 [P] Add the four entries `service_accounts-main-admin`, `-main-personal`, `-main-accounts-list`, `-main-files-settings` to the root `vite.config.ts`, and create stub entry files `apps/service_accounts/src/main-admin.ts`, `main-personal.ts`, `main-accounts-list.ts`, `main-files-settings.ts`
- [X] T009 [P] Create `build/integration/service_accounts_features/` with `ServiceAccountsContext.php` (OCS helpers, "user X has a service account Y managed by Z", token-auth request steps) and register an OCS suite `service_accounts` in `build/integration/behat.php`

**Checkpoint**: `./occ app:enable service_accounts` works, `build/autoloaderchecker.sh` passes, `npm run build` builds the empty entries.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The core guard (plan.md PR 1, contracts/core-auth.md C1–C11) and the app's shared data layer, roles and plumbing. Nothing in Phases 3–10 works without it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Core guard — tests first

- [X] T010 [P] Write `tests/lib/User/ServiceAccount/ServiceAccountCheckerTest.php`: `isServiceAccount()` true only for data-model.md `service-account flag.account_type` = `service`, memoised per request; `areTokensAllowed()` false when the app is disabled, or when data-model.md `app configuration.enabled` is false and `app configuration.keep_tokens_when_disabled` is false
- [X] T011 [P] Add C1 tests to `tests/lib/User/ManagerTest.php`: `checkPasswordNoLogging()` returns false for a service account even with the correct hash, unchanged for ordinary users
- [X] T012 [P] Add C3 tests to `tests/lib/User/UserTest.php`: `setPassword()` and `setPasswordHash()` return false and do not call the backend for a service account
- [X] T013 [P] Add C2, C7, C8, C9 tests to `tests/lib/User/SessionTest.php`: no cookie login for a service account even with a valid token as password; reject tokens with data-model.md `oc_authtoken.expires` = 0 or `oc_authtoken.type` ≠ `PERMANENT_TOKEN`; reject all service tokens when `areTokensAllowed()` is false; `isEnabled()` checked on every request and token **not** deleted when disabled; stored-password re-check skipped; `TokenUsedEvent` dispatched only when `updateTokenActivity` writes and only for service accounts
- [X] T014 [P] Add C5 tests to `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` (throws `InvalidArgumentException` for a service account unless `PERMANENT_TOKEN`, data-model.md `oc_authtoken.password` null and `oc_authtoken.expires` set) and C11 tests to `tests/lib/Authentication/Token/PublicKeyTokenMapperTest.php` (`deleteTemporaryTokensOfUser()` deletes only `TEMPORARY_TOKEN` rows of that uid)
- [X] T015 [P] Add C4 tests to `tests/Core/Controller/LostControllerTest.php`: service account gets the unknown-user response and no mail is sent
- [X] T016 [P] Add C6 tests to `tests/Core/Controller/AppPasswordControllerTest.php` (`getAppPassword`, `getAppPasswordWithOneTimePassword` return 403 "Not available for service accounts") and a C10 regression test that `rotateAppPassword` keeps `expires`
- [X] T017 [P] Add C6 tests to `tests/Core/Controller/ClientFlowLoginControllerTest.php` and `tests/Core/Controller/ClientFlowLoginV2ControllerTest.php` (grant, `apptokenRedirect`, `generateAppPassword` refuse service-account callers)
- [X] T018 [P] Add C6 test to `apps/settings/tests/Controller/AuthSettingsControllerTest.php`: `create()` returns 403 for a service-account session

### Core guard — implementation

- [X] T019 Create `lib/unstable/User/IServiceAccountChecker.php` (`NCU\User`, methods exactly as contracts/core-auth.md "Unstable interface", `@since 36.0.0`, `@experimental`)
- [X] T020 Declare data-model.md `service-account flag.account_type` in `core/AppInfo/ConfigLexicon.php` (app `core`, user config, indexed `ValueType::STRING`)
- [X] T021 Implement `lib/private/User/ServiceAccount/ServiceAccountChecker.php` (reads `IUserConfig` core flag, per-request memo; `areTokensAllowed()` reads `IAppManager::isEnabledForAnyone('service_accounts')` and data-model.md `app configuration.enabled` / `app configuration.keep_tokens_when_disabled`) and register `NCU\User\IServiceAccountChecker` in `lib/private/Server.php` (depends on T019, T020)
- [X] T022 [P] Create `lib/private/Authentication/Events/TokenUsedEvent.php` (`IToken $token`, `string $remoteAddress`)
- [X] T023 C1: return false for service accounts in `OC\User\Manager::checkPasswordNoLogging()` in `lib/private/User/Manager.php`, keeping the failure path identical to a wrong password
- [X] T024 C3: refuse service accounts in `setPassword()` and `setPasswordHash()` in `lib/private/User/User.php`
- [X] T025 C2, C7, C8, C9 in `lib/private/User/Session.php`: `completeLogin()` refuses non-token logins of service accounts; `validateToken()` enforces data-model.md `oc_authtoken.expires` > 0 and `oc_authtoken.type` = `PERMANENT_TOKEN` and `areTokensAllowed()`, and dispatches `TokenUsedEvent` after an activity write; `checkTokenCredentials()` checks `isEnabled()` every request without deleting the token and skips the password re-check (depends on T021, T022)
- [X] T026 C5 in `lib/private/Authentication/Token/PublicKeyTokenProvider.php::generateToken()` enforcing data-model.md `oc_authtoken.type`, `oc_authtoken.password`, `oc_authtoken.expires` for service accounts; C11 `deleteTemporaryTokensOfUser(string $uid): int` in `lib/private/Authentication/Token/PublicKeyTokenMapper.php`
- [X] T027 [P] C4 in `core/Controller/LostController.php::email()`: treat service accounts as unknown
- [X] T028 [P] C6 in `core/Controller/AppPasswordController.php` (`getAppPassword`, `getAppPasswordWithOneTimePassword`)
- [X] T029 [P] C6 in `core/Controller/ClientFlowLoginController.php` and `core/Controller/ClientFlowLoginV2Controller.php`
- [X] T030 [P] C6 in `apps/settings/lib/Controller/AuthSettingsController.php::create()`
- [X] T031 Regenerate `lib/composer/composer/autoload_classmap.php` and `autoload_static.php` for the new core classes and run `build/autoloaderchecker.sh`
- [X] T032 Behat `build/integration/service_accounts_features/core-auth.feature` covering C1, C2, C4, C7, C8 by flagging an ordinary user with `occ user:setting <uid> core account_type service` (no app logic needed)
- [X] T033 Run `NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User/`, `tests/lib/Authentication/Token/`, `tests/Core/Controller/` and `apps/settings/tests/Controller/AuthSettingsControllerTest.php`; all of T010–T018 must pass

### App foundation — data layer

- [X] T034 Create migration `apps/service_accounts/lib/Migration/Version1000Date20261212000000.php` with all eight tables, columns, types, defaults, nullability and indexes as defined in data-model.md: `sa_accounts.uid`, `.description`, `.created_by`, `.created_at`, `.converted`, `.scan_enabled`, `.scan_recipient_groups`, `.delivery_url`, `.delivery_url_set_by_type`, `.delivery_url_set_by`, `.delivery_url_set_at`, `.registration_window_until`, `.pair_fail_window_start`, `.pair_fail_count`; `sa_managers.id`, `.account_uid`, `.type`, `.principal`, `.added_by`, `.added_at` (+ unique and lookup indexes); `sa_tokens.id`, `.account_uid`, `.authtoken_id` (unique), `.previous_authtoken_id`, `.previous_valid_until`, `.name`, `.kind`, `.device_name`, `.pairing_code_id`, `.created_by`, `.created_at`, `.lifetime`, `.rotation_enrolled`, `.last_rotated_at`, `.reminder_sent_at`, `.last_ip`; `sa_pending_secrets.token_id`, `.secret_encrypted`, `.created_at`, `.next_attempt_at`, `.attempts`; `sa_pairing_codes.id`, `.account_uid`, `.code_hash`, `.created_by`, `.created_at`, `.expires_at`, `.max_devices`, `.devices_paired`, `.failed_attempts`, `.scope`, `.state`; `sa_delivery_log.id`, `.account_uid`, `.token_id`, `.kind`, `.url`, `.http_status`, `.error`, `.duration_ms`, `.response_excerpt`, `.created_at`; `sa_scan_records.id`, `.account_uid`, `.recipient_uid`, `.file_id`, `.created_at` (+ composite index); `sa_badges.uid`, `.badge` (unique), `.updated_by`, `.updated_at`
- [X] T035 [P] Create `apps/service_accounts/lib/Db/ServiceAccount.php` and `ServiceAccountMapper.php` (find by uid, list with search/limit/offset, list by uids) for data-model.md `sa_accounts.*` (all columns listed in T034)
- [X] T036 [P] Create `apps/service_accounts/lib/Db/Manager.php` and `ManagerMapper.php` (by account, by principal for "accounts I manage", count user managers) for data-model.md `sa_managers.account_uid`, `sa_managers.type`, `sa_managers.principal`, `sa_managers.added_by`, `sa_managers.added_at`
- [X] T037 [P] Create `apps/service_accounts/lib/Db/ServiceToken.php` and `ServiceTokenMapper.php` (by account, by id+account, by authtoken id, orphan lookup) for data-model.md `sa_tokens.*` (all columns listed in T034)
- [X] T038 [P] Unit tests for the mappers in `apps/service_accounts/tests/Unit/Db/ServiceAccountMapperTest.php`, `ManagerMapperTest.php`, `ServiceTokenMapperTest.php` (database group; unique indexes on `sa_managers` and `sa_tokens.authtoken_id` reject duplicates)

### App foundation — roles, policy, plumbing

- [X] T039 [P] Create `apps/service_accounts/lib/Exception/ForbiddenException.php`, `NotFoundException.php`, `ValidationException.php`, `ConflictException.php` (mapped to 403/404/400/409 per contracts/ocs-api.md "Errors")
- [X] T040 Implement read access and validation helpers in `apps/service_accounts/lib/Service/PolicyService.php`: getters for every data-model.md `app configuration.*` key with defaults, `maxTokenLifetimeSeconds()`, `isAllowedManager(IUser|IGroup)` for data-model.md `app configuration.manager_policy` / `app configuration.manager_groups` (write path comes in US8)
- [X] T041 Implement `apps/service_accounts/lib/Service/PrivilegeChecker.php`: `isPrivilegedAccount(IUser)` (member of `admin`, `ISubAdmin::isSubAdmin`, or member of any group in `AuthorizedGroupMapper`) and `isPrivilegedGroup(string $gid)` (`admin`, delegated-settings groups, groups with sub-admins) per research.md R10
- [X] T042 Implement `apps/service_accounts/lib/Service/PermissionService.php`: `assert(IUser $caller, string $action, ?ServiceAccount $account)` and `permissionsFor()` for every row of contracts/permissions.md "Matrix", including DA resolution via `IManager::getAllowedAdminSettings` for `Settings\Admin`, manager resolution (direct user or manager group), privileged-account ⇒ IA-only for `token.issue`/`token.renew`/`pairing.manage`/`delivery.manage`, 404 for accounts the caller cannot see, and refusal of callers that are themselves service accounts (depends on T036, T039, T041)
- [X] T043 [P] Write `apps/service_accounts/tests/Unit/Service/PermissionServiceTest.php` with one data-provider case per matrix cell (IA, DA, DA+M, M, unrelated user, service-account caller × every action, privileged and non-privileged account) and `apps/service_accounts/tests/Unit/Service/PrivilegeCheckerTest.php`
- [X] T044 [P] Implement `apps/service_accounts/lib/Middleware/FeatureEnabledMiddleware.php` (404 for every app controller except `PolicyController` while data-model.md `app configuration.enabled` is false) and register it in `Application::register()`; test in `apps/service_accounts/tests/Unit/Middleware/FeatureEnabledMiddlewareTest.php`
- [X] T045 [P] Create `apps/service_accounts/lib/Service/AuditLogger.php` (dispatches `OCP\Log\Audit\CriticalActionPerformedEvent`; API takes only uids, ids and names, never secrets) and `apps/service_accounts/lib/Service/NotificationService.php` (resolves recipients: every user manager plus members of manager groups; admins and DAs for "no user manager"; sends `INotification` and optional `IMailer` template)
- [X] T046 [P] Create `apps/service_accounts/lib/Notification/Notifier.php` (`INotifier`, `prepare()` switch extended per story) and register it in `Application::register()`
- [X] T047 [P] Create `apps/service_accounts/lib/Activity/Provider.php` and `Activity/Setting.php` (app `service_accounts`, subjects added per story) and register them in `appinfo/info.xml`
- [X] T048 [P] Create `apps/service_accounts/lib/Settings/Admin.php` (implements `IDelegatedSettings`), `AdminSection.php`, `Personal.php`, `PersonalSection.php`, `templates/admin.php`, `templates/personal.php`, register them in `appinfo/info.xml`, and mount empty root components from `src/main-admin.ts` and `src/main-personal.ts`
- [X] T049 [P] Create typed OCS client `apps/service_accounts/src/services/api.ts` (one function per route in contracts/ocs-api.md, types mirroring `ResponseDefinitions.php`)
- [X] T050 Regenerate `apps/service_accounts/composer/` autoload files and run `build/autoloaderchecker.sh`

**Checkpoint**: Core guard passes its tests (PR 1 can be opened on its own), and the app has tables, mappers, roles and plumbing.

---

## Phase 3: User Story 1 - Create a service account and hand it to its managers (Priority: P1) 🎯 MVP

**Goal**: Admins and delegated service-account admins create a passwordless service account with managers; it is badged and filterable in the Accounts list and in sharing search, and managers are notified.

**Independent Test**: Create a service account with one manager; check badge + filter in Accounts, the manager notification, and that the login page, Login Flow v2, password reset and password-based WebDAV/OCS all reject it (quickstart.md §2 US1).

### Tests for User Story 1 ⚠️

- [X] T051 [P] [US1] Write `apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php`: at least one user manager, policy check, service accounts and disabled users refused as managers, self-removal only while another user manager remains, full-list replacement (data-model.md `sa_managers` invariants)
- [X] T052 [P] [US1] Write `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php` for create/edit: invalid or existing uid refused, description over limit refused, core flag set, password backend gets an unusable hash and `setPassword` is never called, description mirrored to user config (D1), notification and audit sent, ordinary user refused **before** any write
- [X] T053 [P] [US1] Write `apps/service_accounts/tests/Unit/Controller/AccountsControllerTest.php` for `GET/POST /accounts`, `GET/PUT /accounts/{uid}`, `PUT /accounts/{uid}/managers` (status codes per contracts/ocs-api.md, hidden accounts return the same 404 as missing ones)
- [X] T054 [P] [US1] Add tests to `apps/provisioning_api/tests/Controller/UsersControllerTest.php`: `isServiceAccount` and `serviceAccountDescription` in user data, `GET /users/service/details` visibility (admin, sub-admin scoped, DA), `PUT key=password` returns 403 for a service account
- [X] T055 [P] [US1] Create `tests/lib/Collaboration/Collaborators/UserPluginTest.php` covering `isServiceAccount` and description as `subline` for service-account results, unchanged results for ordinary users
- [X] T056 [P] [US1] Behat `build/integration/service_accounts_features/accounts.feature` for US1 acceptance scenarios 1–6

### Implementation for User Story 1

- [X] T057 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php` (`validate()`, `setManagers()`, `addManager()`, `removeManager()` in one transaction with the user-manager invariant; resolves members of manager groups) for data-model.md `sa_managers.type`, `sa_managers.principal`, `sa_managers.added_by`, `sa_managers.added_at`, using `PolicyService::isAllowedManager()`
- [X] T058 [US1] Implement create/get/list/edit in `apps/service_accounts/lib/Service/AccountService.php`: validate data-model.md `sa_accounts.uid` and `sa_accounts.description`; set `sa_accounts.created_by`, `sa_accounts.created_at`; create the user through `IUserManager::createUserFromBackend` on the database backend with an unusable random hash via `IPasswordHashBackend`; set display name; set data-model.md `service-account flag.account_type`; mirror the description to user config (D1); call `PermissionService::assert('account.create'|'account.view'|'account.edit'|'account.list')` first; send audit "account created" and notifier subject `manager_assigned` (depends on T057)
- [X] T059 [US1] Add `manager_assigned` ("You manage the service account {displayName}") to `apps/service_accounts/lib/Notification/Notifier.php` and "managers changed" audit messages in `ManagerService`
- [X] T060 [US1] Implement `apps/service_accounts/lib/Controller/AccountsController.php` routes `GET /accounts`, `POST /accounts`, `GET /accounts/{uid}`, `PUT /accounts/{uid}`, `PUT /accounts/{uid}/managers` with `#[ApiRoute]`, `#[NoAdminRequired]`, OpenAPI annotations and the `ServiceAccountsAccount` serializer (includes `privileged`, `hasUserManager`, `permissions`)
- [X] T061 [P] [US1] Implement occ `Command/ListAccounts.php` (`service-accounts:list`), `Command/CreateAccount.php` (`service-accounts:create`), `Command/Managers.php` (`service-accounts:managers`) in `apps/service_accounts/lib/Command/` per contracts/occ-commands.md, register them in `appinfo/info.xml`, and test them in `apps/service_accounts/tests/Unit/Command/`
- [X] T062 [US1] In `apps/provisioning_api/lib/Controller/UsersController.php` add `isServiceAccount` and `serviceAccountDescription` to `getUserData()` via `NCU\User\IServiceAccountChecker` and user config (D1), add `getServiceAccountsDetails()` next to `getDisabledUsersDetails()` (searching `IUserConfig` `core/account_type=service`), refuse `key=password` with 403 "Service accounts cannot have a password"; register the route `/users/service` in `apps/provisioning_api/appinfo/routes.php`; regenerate `apps/provisioning_api/openapi*.json`
- [X] T063 [US1] In `lib/private/Collaboration/Collaborators/UserPlugin.php` add `isServiceAccount` and use the service-account description as `subline` (FR-004)
- [X] T064 [P] [US1] Render a *Service* badge for results with `isServiceAccount` in `apps/files_sharing/src/components/SharingInput.vue` (+ spec next to it)
- [X] T065 [P] [US1] Accounts list in `apps/settings/src/sections/account-management/`: *Service* badge in `components/Users/UserRow.vue`, *Service accounts* entry in `views/UserManagementNavigation.vue` backed by `GET /cloud/users/service/details` in the settings store, and specs `UserRow.spec.ts` / `UserManagementNavigation.spec.ts`
- [X] T066 [US1] Create `apps/service_accounts/lib/Listener/LoadAccountsListScriptsListener.php` (loads `service_accounts-main-accounts-list` for admins and DAs only) and `apps/service_accounts/src/main-accounts-list.ts` + `src/components/CreateAccountDialog.vue` + `src/components/ManagerPicker.vue` (adds a *New service account* action through `OCA.Settings.UserList.registerAction`)
- [X] T067 [US1] Create `apps/service_accounts/src/views/ManagedAccounts.vue` (list of accounts the caller manages or administers) and `src/views/AccountPage.vue` (details, description, managers via `ManagerPicker.vue`) mounted from `src/main-personal.ts`
- [X] T068 [P] [US1] Vitest specs `apps/service_accounts/src/components/CreateAccountDialog.spec.ts`, `ManagerPicker.spec.ts`, `src/views/AccountPage.spec.ts`

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Issue, list, renew and revoke service tokens (Priority: P1)

**Goal**: Managers issue scoped, expiring tokens shown once, see every credential in one list, renew and revoke them, and get a reminder 7 days before expiry.

**Independent Test**: As a manager, issue a token, use it for a WebDAV request, check list metadata, renew, revoke, and confirm the revoked token is rejected at once (quickstart.md §2 US2).

### Tests for User Story 2 ⚠️

- [X] T069 [P] [US2] Write `apps/service_accounts/tests/Unit/Service/TokenServiceTest.php`: issue stores data-model.md `sa_tokens.*` fields and an `oc_authtoken` row with `password` null and `expires` set; expiry beyond max is rejected with 400 carrying the maximum; name trimming/length; scope validated; renew sets `expires = now + min(lifetime, max)` and clears `reminder_sent_at`; revoke deletes the authtoken row(s) and metadata; list includes rows without metadata as `unknown`; privileged account ⇒ IA only; non-manager gets 404
- [X] T070 [P] [US2] Write `apps/service_accounts/tests/Unit/Controller/TokensControllerTest.php` for all routes in contracts/ocs-api.md "Tokens"
- [X] T071 [P] [US2] Write `apps/service_accounts/tests/Unit/BackgroundJob/ExpiryReminderJobTest.php` (window `[now+7d, now+8d)`, sent once, notification + email to all user managers and manager-group members) and `apps/service_accounts/tests/Unit/BackgroundJob/DailyCleanupJobTest.php` (orphaned `sa_tokens` rows removed)
- [X] T072 [P] [US2] Write `apps/service_accounts/tests/Unit/Listener/TokenUsedListenerTest.php` (updates data-model.md `sa_tokens.last_ip` for the matching `authtoken_id` only)
- [X] T073 [P] [US2] Behat `build/integration/service_accounts_features/tokens.feature` for US2 scenarios 1–8 plus "token cannot mint an app password via `/core/getapppassword`"

### Implementation for User Story 2

- [X] T074 [US2] Implement `apps/service_accounts/lib/Service/TokenService.php`: `issue()` (generates a 72-char secret, calls `IProvider::generateToken` with `PERMANENT_TOKEN`, null password, `expires` and scopes via `TokenScopes::updateScope()`; writes data-model.md `sa_tokens.name`, `sa_tokens.kind` = `manual`, `sa_tokens.created_by`, `sa_tokens.created_at`, `sa_tokens.lifetime`, `sa_tokens.rotation_enrolled`, `sa_tokens.last_rotated_at`; validates against data-model.md `oc_authtoken.expires` and `app configuration.max_token_lifetime_days`, rejecting rather than capping), `list()` (joins `oc_authtoken` for `expires`, `last_activity`, `scope`), `renew()`, `update()` (name, rotation enrolment), `revoke()`; `PermissionService::assert()` first in each method; audit "token issued/revoked", Activity "token issued/renewed/revoked"
- [X] T075 [US2] Implement `apps/service_accounts/lib/Controller/TokensController.php` (routes from contracts/ocs-api.md "Tokens", `ServiceAccountsToken`/`ServiceAccountsTokenWithSecret` serializer, secret only in the issue response)
- [X] T076 [P] [US2] Implement `apps/service_accounts/lib/Listener/TokenUsedListener.php` for `OC\Authentication\Events\TokenUsedEvent`, writing data-model.md `sa_tokens.last_ip`; register in `Application::register()`
- [X] T077 [P] [US2] Implement `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` (daily `TimedJob`, sets data-model.md `sa_tokens.reminder_sent_at`), notifier subject `token_expiring` with a *Renew* action in `Notification/Notifier.php`, and the email template in `NotificationService`; register the job in `appinfo/info.xml`
- [X] T078 [P] [US2] Implement `apps/service_accounts/lib/BackgroundJob/DailyCleanupJob.php` (daily; deletes `sa_tokens` rows whose `oc_authtoken` rows are gone; later stories add more purges) and register it in `appinfo/info.xml`
- [X] T079 [US2] Add Activity subjects `token_issued`, `token_renewed`, `token_revoked` to `apps/service_accounts/lib/Activity/Provider.php`
- [X] T080 [P] [US2] Implement occ `Command/TokenList.php`, `Command/TokenIssue.php`, `Command/TokenRevoke.php` in `apps/service_accounts/lib/Command/` per contracts/occ-commands.md, register them, and test them in `apps/service_accounts/tests/Unit/Command/`
- [X] T081 [US2] Add a service-account mode to `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` (prop that makes "Everything this account can reach" the default and adds the two app scopes) with a spec next to it
- [X] T082 [US2] Create `apps/service_accounts/src/components/TokenList.vue` (all fields from FR-009, *Renew*, *Revoke*, *Unknown credential*/*Legacy app password* labels) and `src/components/IssueTokenDialog.vue` (name, scope via the picker, expiry ≤ max, show-once secret), wire them into `src/views/AccountPage.vue`
- [X] T083 [P] [US2] Vitest specs `apps/service_accounts/src/components/TokenList.spec.ts` and `IssueTokenDialog.spec.ts`

**Checkpoint**: US1 + US2 together form the first usable release (plan.md PR 2).

---

## Phase 5: User Story 3 - Give the account access through groups (Priority: P2)

**Goal**: Managers add the account to groups they belong to (never privileged groups) and see its group memberships and direct shares.

**Independent Test**: As a manager in `Warehouse Hall 3`, add the account to that group, check a group-shared folder is reachable with the token, remove the group and check access ends (quickstart.md §2 US3).

### Tests for User Story 3 ⚠️

- [X] T084 [P] [US3] Add tests to `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php` for `addToGroup()`/`removeFromGroup()`/`assignableGroups()`/`getAccess()`: manager limited to own groups, `admin` and privileged groups IA-only, audit + Activity on change, assignable list excludes forbidden groups
- [X] T085 [P] [US3] Add route tests to `apps/service_accounts/tests/Unit/Controller/AccountsControllerTest.php` for `GET /accounts/{uid}/access`, `POST|DELETE /accounts/{uid}/groups/{gid}`, `GET /accounts/{uid}/groups/assignable`
- [X] T086 [P] [US3] Behat `build/integration/service_accounts_features/groups.feature` for US3 scenarios 1–4

### Implementation for User Story 3

- [X] T087 [US3] Implement `addToGroup()`, `removeFromGroup()`, `assignableGroups()` and `getAccess()` (groups plus direct shares via `IShareManager::getSharedWith(uid, TYPE_USER)`) in `apps/service_accounts/lib/Service/AccountService.php` using `PrivilegeChecker::isPrivilegedGroup()` and `PermissionService::assert('account.groups'|'account.view')`
- [X] T088 [US3] Add the four routes to `apps/service_accounts/lib/Controller/AccountsController.php`
- [X] T089 [US3] Add Activity subjects `group_added`, `group_removed` in `apps/service_accounts/lib/Activity/Provider.php` and audit messages "group membership changed"
- [X] T090 [US3] Create `apps/service_accounts/src/components/AccessSection.vue` (groups with add/remove from the assignable list, read-only direct shares) wired into `src/views/AccountPage.vue`, with `AccessSection.spec.ts`

**Checkpoint**: US3 works on its own on top of US1/US2.

---

## Phase 6: User Story 4 - Pair a device with a code (Priority: P2)

**Goal**: Managers create a 6-digit code for 1–50 devices; devices pair without a session and get their own token; counters hold under concurrency; failures are uniform.

**Independent Test**: Create a code for 2 devices, pair two, a third fails; 5 wrong guesses use up a fresh code and notify managers (quickstart.md §2 US4).

### Tests for User Story 4 ⚠️

- [X] T091 [P] [US4] Write `apps/service_accounts/tests/Unit/Service/PairingServiceTest.php`: code is 6 digits and only its HMAC is stored, one active code per account (older → `replaced`), replace keeps `max_devices` and `scope`, success creates a `paired` token named after the device with the code's scope and maximum lifetime and `rotation_enrolled` true, wrong guess increments and the 5th sets `used_up` and notifies once, account throttle (20/h) trips, every failure path returns the same result, slot released if token creation fails
- [X] T092 [P] [US4] Write `apps/service_accounts/tests/Unit/Controller/PairControllerTest.php` (byte-identical 403 body for unknown account, non-service account, disabled account, no/expired/used-up code, wrong code, throttle, feature off; no `#[BruteForceProtection]` attribute) and `apps/service_accounts/tests/Unit/Controller/PairingControllerTest.php`
- [X] T093 [P] [US4] Write `apps/service_accounts/tests/Integration/PairingConcurrencyTest.php` (group `DB`, run on pgsql): 20 parallel pairings on a 10-device code yield exactly 10 tokens; parallel wrong guesses never exceed 5 accepted attempts
- [X] T094 [P] [US4] Behat `build/integration/service_accounts_features/pairing.feature` for US4 scenarios 1, 2, 3, 5, 6

### Implementation for User Story 4

- [X] T095 [US4] Create `apps/service_accounts/lib/Db/PairingCode.php` and `PairingCodeMapper.php` with the conditional single-statement updates from research.md R11 (`claimSlot()`, `releaseSlot()`, `recordFailure()`, `markUsedUpIfExhausted()`, `replaceActive()`) for data-model.md `sa_pairing_codes.account_uid`, `sa_pairing_codes.code_hash`, `sa_pairing_codes.created_by`, `sa_pairing_codes.created_at`, `sa_pairing_codes.expires_at`, `sa_pairing_codes.max_devices`, `sa_pairing_codes.devices_paired`, `sa_pairing_codes.failed_attempts`, `sa_pairing_codes.scope`, `sa_pairing_codes.state`
- [X] T096 [US4] Add the account-level throttle (`recordPairFailure()`, `isPairThrottled()` via conditional updates) to `apps/service_accounts/lib/Db/ServiceAccountMapper.php` for data-model.md `sa_accounts.pair_fail_window_start` and `sa_accounts.pair_fail_count`
- [X] T097 [US4] Implement `apps/service_accounts/lib/Service/PairingService.php`: `create()`/`replace()`/`revoke()`/`current()` (`PermissionService::assert('pairing.manage')` first, privileged ⇒ IA only) and `pair(account, code, deviceName)` (HMAC with the instance secret and `hash_equals`, HMAC computed on every branch, slot claimed before token creation, token via `TokenService` with data-model.md `sa_tokens.kind` = `paired`, `sa_tokens.device_name`, `sa_tokens.pairing_code_id`, `sa_tokens.rotation_enrolled` = true; `deviceName` validated as data-model.md `sa_tokens.device_name`); audit "pairing success/failure", Activity `device_paired`/`pairing_code_used_up`, notifier `pairing_code_used_up` (depends on T095, T096)
- [X] T098 [US4] Implement `apps/service_accounts/lib/Controller/PairingController.php` (manage routes in contracts/ocs-api.md "Pairing") and `apps/service_accounts/lib/Controller/PairController.php` (`POST /pair`, `#[PublicPage]`, no brute-force protection, one fixed 403 body `{"message":"Pairing failed"}`)
- [X] T099 [P] [US4] Implement occ `apps/service_accounts/lib/Command/PairingCreate.php` (`service-accounts:pairing:create`), register it and test it in `apps/service_accounts/tests/Unit/Command/`
- [X] T100 [P] [US4] Persist lazily expired codes (`active` → `expired`) in `apps/service_accounts/lib/BackgroundJob/DailyCleanupJob.php` (+ test case)
- [X] T101 [US4] Create `apps/service_accounts/src/components/PairingCode.vue` (create with device count 1–50 and scope, show code once, state/counters, *Replace code*) wired into `src/views/AccountPage.vue`, with `PairingCode.spec.ts`

**Checkpoint**: Devices can pair; SC-002 verified by T093.

---

## Phase 7: User Story 5 - Disable, delete and convert accounts (Priority: P2)

**Goal**: One switch cuts all credentials; deletion removes all app data; instance admins convert ordinary accounts in place; manager deletion is handled.

**Independent Test**: Disable an account and check all credential kinds are rejected; convert an existing account and check files, shares, groups and app passwords survive while password and sessions are gone (quickstart.md §2 US5).

### Tests for User Story 5 ⚠️

- [X] T102 [P] [US5] Add disable/enable/delete tests to `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php` (permissions: M/DA/IA may disable, only IA deletes; audit + Activity "account disabled")
- [X] T103 [P] [US5] Write `apps/service_accounts/tests/Unit/Service/ConversionServiceTest.php`: IA only; refuses privileged, non-database backend and already-service accounts; sets flag; unusable hash; deletes temporary tokens and remember-me tokens; rewrites permanent tokens with null password and `expires = now + max`; creates `legacy` metadata rows; transaction rolls back on failure
- [X] T104 [P] [US5] Write `apps/service_accounts/tests/Unit/Listener/BeforeUserDeletedListenerTest.php` (service account: all `sa_*` rows and authtokens removed; manager: assignments removed and admins/DAs notified when no user manager remains) and `apps/service_accounts/tests/Unit/Listener/GroupDeletedListenerTest.php`
- [X] T105 [P] [US5] Behat `build/integration/service_accounts_features/lifecycle.feature` for US5 scenarios 1–6

### Implementation for User Story 5

- [X] T106 [US5] Implement `disable()`, `enable()` (via `IUser::setEnabled()`, no token deletion) and `delete()` in `apps/service_accounts/lib/Service/AccountService.php`, with audit "account disabled/deleted" and Activity `account_disabled`
- [X] T107 [US5] Implement `apps/service_accounts/lib/Service/ConversionService.php` per research.md R19 (uses `PublicKeyTokenMapper::deleteTemporaryTokensOfUser()` through a DI-exposed wrapper, `RememberLoginTokenMapper::deleteByUid()`, sets data-model.md `service-account flag.account_type`, `sa_accounts.converted` = true, `sa_accounts.created_by` (null from occ); writes data-model.md `sa_tokens.kind` = `legacy`, `sa_tokens.created_by` = null, `sa_tokens.lifetime`; rewrites data-model.md `oc_authtoken.password` = null and `oc_authtoken.expires` = now + max); audit "account converted"
- [X] T108 [US5] Add routes `POST /accounts/{uid}/disable`, `POST /accounts/{uid}/enable`, `DELETE /accounts/{uid}`, `POST /accounts/convert` to `apps/service_accounts/lib/Controller/AccountsController.php`
- [X] T109 [P] [US5] Implement `apps/service_accounts/lib/Listener/BeforeUserDeletedListener.php` and `apps/service_accounts/lib/Listener/GroupDeletedListener.php` per research.md R18, notifier subject `no_user_manager`; register both in `Application::register()`
- [X] T110 [P] [US5] Implement occ `apps/service_accounts/lib/Command/Convert.php` (`service-accounts:convert`), register it and test it in `apps/service_accounts/tests/Unit/Command/`
- [X] T111 [US5] Add *Disable*/*Enable*/*Delete* actions to `apps/service_accounts/src/views/AccountPage.vue` (shown from the `permissions` field) and `apps/service_accounts/src/components/ConvertAccountDialog.vue` (IA only, from `ManagedAccounts.vue`), with specs

**Checkpoint**: Lifecycle complete; SC-004 verified.

---

## Phase 8: User Story 6 - Automatic rotation and delivery to an integration (Priority: P3)

**Goal**: Enrolled tokens rotate every 30 days and the new secret is POSTed to an allowed delivery URL, with retries for 24 h and the old secret valid only during that window.

**Independent Test**: Register a delivery URL on an allowed host, enrol a token, force a rotation; the receiver gets `{token_id, token, expires_at}`, the new secret works, the old one stops after success, the attempt is logged (quickstart.md §2 US6).

### Tests for User Story 6 ⚠️

- [X] T112 [P] [US6] Write `apps/service_accounts/tests/Unit/Service/DeliveryDestinationValidatorTest.php`: https only unless `delivery_allow_http`; user-info refused; local/private refused unless on the allowlist (host and CIDR); public host goes through `IRemoteHostValidator`
- [X] T113 [P] [US6] Write `apps/service_accounts/tests/Unit/Service/DeliveryServiceTest.php` (mock `IClientService`): payload and headers from contracts/delivery-webhook.md, 10 s timeout, `allow_redirects=false`, same-origin redirects only (max 3, re-validated), cross-origin redirect logged as `redirect to other origin`, body truncated to 4096 bytes, any 2xx is success, nothing sent when `delivery_enabled` is false, test delivery contains no real secret
- [X] T114 [P] [US6] Write `apps/service_accounts/tests/Unit/Service/RotationServiceTest.php`: new authtoken row with same uid/name/scope/expires, previous row kept until `previous_valid_until`, pending secret encrypted, success deletes previous row and pending secret, window end deletes them and notifies, revoke during pending drops delivery, non-enrolled tokens never rotated
- [X] T115 [P] [US6] Write tests for `RotationJob`, `DeliveryJob` (backoff 1/5/15/30/60 min then hourly until window end) and `DeliveryWindowCleanupJob` in `apps/service_accounts/tests/Unit/BackgroundJob/`
- [X] T116 [P] [US6] Write `apps/service_accounts/tests/Unit/Controller/DeliveryControllerTest.php` and `SelfControllerTest.php`: token may register only with no URL and an open window (409/403 otherwise), managers notified; token cannot change or clear a URL; privileged account ⇒ IA-only manage; log visible to M/IA/DA/own token only; `/self` hides group ids and `permissions`
- [X] T117 [P] [US6] Behat `build/integration/service_accounts_features/delivery.feature` for US6 scenarios 3, 4, 6, 8 (rotation scenarios are covered by unit tests and quickstart)

### Implementation for User Story 6

- [X] T118 [P] [US6] Create `apps/service_accounts/lib/Db/PendingSecret.php` + `PendingSecretMapper.php` for data-model.md `sa_pending_secrets.token_id`, `sa_pending_secrets.secret_encrypted`, `sa_pending_secrets.created_at`, `sa_pending_secrets.next_attempt_at`, `sa_pending_secrets.attempts`
- [X] T119 [P] [US6] Create `apps/service_accounts/lib/Db/DeliveryAttempt.php` + `DeliveryLogMapper.php` for data-model.md `sa_delivery_log.account_uid`, `sa_delivery_log.token_id`, `sa_delivery_log.kind`, `sa_delivery_log.url`, `sa_delivery_log.http_status`, `sa_delivery_log.error`, `sa_delivery_log.duration_ms`, `sa_delivery_log.response_excerpt`, `sa_delivery_log.created_at`
- [X] T120 [US6] Implement `apps/service_accounts/lib/Service/DeliveryDestinationValidator.php` per research.md R13 using data-model.md `app configuration.delivery_allowlist` and `app configuration.delivery_allow_http`, `OCP\Security\Ip\IFactory` and `IRemoteHostValidator`
- [X] T121 [US6] Implement `apps/service_accounts/lib/Service/DeliveryService.php`: `setUrl()`, `clearUrl()`, `openRegistrationWindow()`, `registerFromToken()`, `sendTest()`, `deliver(tokenId, secret)`, `getLog()`; writes data-model.md `sa_accounts.delivery_url`, `sa_accounts.delivery_url_set_by_type`, `sa_accounts.delivery_url_set_by`, `sa_accounts.delivery_url_set_at`, `sa_accounts.registration_window_until` (default from `app configuration.registration_window_hours`); honours `app configuration.delivery_enabled`; audit "delivery URL changed", Activity `delivery_url_changed`, notifier `delivery_url_registered` (depends on T119, T120)
- [X] T122 [US6] Implement `apps/service_accounts/lib/Service/RotationService.php` per research.md R12 (sets data-model.md `sa_tokens.authtoken_id`, `sa_tokens.previous_authtoken_id`, `sa_tokens.previous_valid_until`, `sa_tokens.last_rotated_at`; stores the secret through `ICrypto` in `sa_pending_secrets.secret_encrypted`; `onDeliverySuccess()`, `endWindow()`); Activity `token_rotated` and `delivery_failed_24h`, notifier `delivery_failed` (depends on T118, T121)
- [X] T123 [US6] Extend `TokenService::revoke()` and account delete in `apps/service_accounts/lib/Service/TokenService.php` / `AccountService.php` to also delete the previous authtoken row and the pending secret
- [X] T124 [P] [US6] Implement `apps/service_accounts/lib/BackgroundJob/RotationJob.php` (hourly, up to 1000 tokens per run), `DeliveryJob.php` (`QueuedJob` with backoff) and `DeliveryWindowCleanupJob.php` (every 15 min; also closes expired registration windows); register the timed jobs in `appinfo/info.xml`
- [X] T125 [US6] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` (manager/admin routes) and `apps/service_accounts/lib/Controller/SelfController.php` (`/self*` with `#[TokenScope(scope: TokenScopes::INTEGRATION)]`, caller's own account only)
- [X] T126 [P] [US6] Add 90-day `sa_delivery_log` purge and purge of `sa_pending_secrets` when `delivery_enabled` is off to `apps/service_accounts/lib/BackgroundJob/DailyCleanupJob.php` (+ test cases)
- [X] T127 [P] [US6] Implement occ `apps/service_accounts/lib/Command/DeliveryTest.php` (`service-accounts:delivery:test`), register it and test it
- [X] T128 [US6] Create `apps/service_accounts/src/components/DeliverySection.vue` (URL, registration window, *Send test delivery*, delivery log, rotation enrolment toggle per token) wired into `src/views/AccountPage.vue`, with `DeliverySection.spec.ts`

**Checkpoint**: Rotation and delivery work end to end; SC-007 and the delivery part of SC-008 verified.

---

## Phase 9: User Story 7 - Scan to me (Priority: P3)

**Goal**: A copier's token delivers a scan into a person's Scans folder by username or badge, and can list and re-download only the files it delivered to that person in the last 24 h.

**Independent Test**: Turn on Scan to me, upload for a user by username and by badge; check the file lands in the configured Scans folder, appears in "last 5", can be downloaded, and that other files cannot be listed or downloaded (quickstart.md §2 US7).

### Tests for User Story 7 ⚠️

- [X] T129 [P] [US7] Write `apps/service_accounts/tests/Unit/Service/ScanServiceTest.php`: recipient resolution by uid and `badge:`; one generic "recipient not available" for missing, disabled, service-account and out-of-group recipients; filename sanitised (`../../etc/passwd`), collision suffix, quota error → 507; Scans folder fallback to `/Scans` for missing/read-only/outside paths; list ≤ 5 newest from records within 24 h and still inside the current Scans folder; download/preview refused (404) otherwise; refused when Scan to me is off
- [X] T130 [P] [US7] Write `apps/service_accounts/tests/Unit/Service/BadgeServiceTest.php` (format, uniqueness → 409, service accounts refused, self-edit only with `badge_self_edit`) and `apps/service_accounts/tests/Unit/Controller/ScanControllerTest.php`, `MeControllerTest.php`, `BadgeControllerTest.php`
- [X] T131 [P] [US7] Behat `build/integration/service_accounts_features/scan.feature` for US7 scenarios 1–7

### Implementation for User Story 7

- [X] T132 [P] [US7] Create `apps/service_accounts/lib/Db/ScanRecord.php` + `ScanRecordMapper.php` for data-model.md `sa_scan_records.account_uid`, `sa_scan_records.recipient_uid`, `sa_scan_records.file_id`, `sa_scan_records.created_at`
- [X] T133 [P] [US7] Create `apps/service_accounts/lib/Db/Badge.php` + `BadgeMapper.php` for data-model.md `sa_badges.uid`, `sa_badges.badge`, `sa_badges.updated_by`, `sa_badges.updated_at` (unique violation mapped to `ConflictException`)
- [X] T134 [US7] Implement `apps/service_accounts/lib/Service/BadgeService.php` (validate data-model.md `sa_badges.badge`, set by admin/sub-admin of the user or by self when `app configuration.badge_self_edit`, resolve badge → uid, delete on user deletion) (depends on T133)
- [X] T135 [US7] Implement `apps/service_accounts/lib/Service/ScanService.php` per research.md R15: Scans folder from data-model.md `Person preferences.scans_folder`, recipient groups from data-model.md `sa_accounts.scan_enabled` and `sa_accounts.scan_recipient_groups`, upload through `IRootFolder::getUserFolder()`, `IFilenameValidator::sanitizeFilename()`, `Folder::getNonExistingName()`, record in `sa_scan_records`, Activity `scan_delivered` to the recipient with the service account as author; `recent()`, `download()`, `preview()` (`IPreview`) gated by records + `isSubNode` (depends on T132, T134)
- [X] T136 [US7] Add `setScanToMe()` (`scan.manage`, validates data-model.md `sa_accounts.scan_recipient_groups`) to `apps/service_accounts/lib/Service/AccountService.php` and route `PUT /accounts/{uid}/scan-to-me` to `apps/service_accounts/lib/Controller/AccountsController.php`
- [X] T137 [US7] Implement `apps/service_accounts/lib/Controller/ScanController.php` (`/scan/{recipient}/…` with `#[TokenScope(scope: TokenScopes::SCAN)]`, `StreamResponse`/`FileDisplayResponse` for download and preview), `apps/service_accounts/lib/Controller/MeController.php` (`/me/scans-folder`, `/me/badge`) and `apps/service_accounts/lib/Controller/BadgeController.php` (`PUT /badges/{userId}`)
- [X] T138 [P] [US7] Purge `sa_scan_records` older than 24 h in `apps/service_accounts/lib/BackgroundJob/DailyCleanupJob.php` and delete badges of deleted users in `apps/service_accounts/lib/Listener/BeforeUserDeletedListener.php` (+ test cases)
- [X] T139 [US7] Create `apps/service_accounts/src/components/ScanToMeSection.vue` (on/off, everyone or selected groups) wired into `src/views/AccountPage.vue`, with spec
- [X] T140 [US7] Files settings: `apps/service_accounts/lib/Listener/LoadFilesSettingsListener.php` (provides initial state and loads `main-files-settings`), `apps/service_accounts/src/main-files-settings.ts`, `src/components/ScansFolderSetting.vue` (folder picker limited to own files, saves via `PUT /me/scans-folder`), and the conditional *Scans folder* entry in `apps/files/src/components/FilesAppSettings/` (rendered only when the initial state is present), with specs
- [X] T141 [US7] Badge field: admin edit in the Accounts list edit dialog injected from `apps/service_accounts/src/main-accounts-list.ts` (`src/components/BadgeField.vue`) and a self-edit field in Personal info when `badge_self_edit` is on (`apps/service_accounts/lib/Settings/Personal.php` initial state), with spec

**Checkpoint**: Scan to me works; the Scan to me part of SC-008 verified.

---

## Phase 10: User Story 8 - Instance policies (Priority: P3)

**Goal**: Instance admins and delegated admins configure the feature switch, maximum token lifetime, manager policy and delivery options.

**Independent Test**: Change each setting and check it takes effect, e.g. a 30-day maximum caps new and existing tokens (quickstart.md §2 US8).

### Tests for User Story 8 ⚠️

- [X] T142 [P] [US8] Write `apps/service_accounts/tests/Unit/Service/PolicyServiceTest.php` for the write path: range 7–365 for `max_token_lifetime_days`, manager policy values, allowlist entries validated as host names or IP/CIDR, lowering the maximum queues `ShortenLifetimesJob`
- [X] T143 [P] [US8] Write `apps/service_accounts/tests/Unit/BackgroundJob/ShortenLifetimesJobTest.php` (caps `oc_authtoken.expires` and `sa_tokens.lifetime` of all service tokens, including legacy and previous rows) and `apps/service_accounts/tests/Unit/Controller/PolicyControllerTest.php` (IA and DA allowed, others 403; reachable while `enabled=false`)
- [X] T144 [P] [US8] Behat `build/integration/service_accounts_features/policy.feature` for US8 scenarios 1–3 and the "keep tokens active" edge case

### Implementation for User Story 8

- [X] T145 [US8] Add `update(array $partial)` to `apps/service_accounts/lib/Service/PolicyService.php` validating data-model.md `app configuration.enabled`, `app configuration.keep_tokens_when_disabled`, `app configuration.max_token_lifetime_days`, `app configuration.manager_policy`, `app configuration.manager_groups`, `app configuration.delivery_enabled`, `app configuration.delivery_allowlist`, `app configuration.delivery_allow_http`, `app configuration.badge_self_edit`
- [X] T146 [US8] Implement `apps/service_accounts/lib/BackgroundJob/ShortenLifetimesJob.php` (`QueuedJob`; caps data-model.md `oc_authtoken.expires` and `sa_tokens.lifetime` at the new maximum)
- [X] T147 [US8] Implement `apps/service_accounts/lib/Controller/PolicyController.php` (`GET/PUT /policy` with `#[AuthorizedAdminSetting(settings: Admin::class)]`)
- [X] T148 [US8] Create `apps/service_accounts/src/views/AdminSettings.vue` (all policy fields, "keep tokens active" choice when disabling) mounted from `src/main-admin.ts`, with `AdminSettings.spec.ts`

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Generated artefacts, static checks, security verification and live-instance validation.

- [X] T149 [P] Generate `apps/service_accounts/openapi.json` (+ `.license`) with `composer run openapi` and run `build/openapi-checker.sh`
- [X] T150 [P] Regenerate `apps/service_accounts/composer/` and `lib/composer/` autoloaders and run `build/autoloaderchecker.sh`
- [X] T151 [P] Run `composer run psalm -- apps/service_accounts` and fix findings in the touched files
- [X] T152 Add a test in `apps/service_accounts/tests/Unit/Service/AuditLoggerTest.php` and a Behat step in `build/integration/service_accounts_features/tokens.feature` asserting that no token secret or pairing code appears in `nextcloud.log` or the audit log
- [X] T153 Run all suites from quickstart.md §1 on sqlite and pgsql (`apps/service_accounts/tests/`, core test paths, Behat `service_accounts_features/`, vitest)
- [X] T154 Walk through quickstart.md §2 on a live instance and hand the contributor the §3 sign-off checklist (they must repeat it themselves)
- [X] T155 Prepare the stacked PR split per plan.md "Delivery phases" and recommend opening the design ticket for contracts/core-auth.md before PR 1 (plan.md gate G8); note for the admin documentation that converted accounts lose "log-in credentials" external storages (research.md R19)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. The core-guard part (T010–T033) only needs T001–T002 for the app-enabled check and can ship as PR 1. Blocks all user stories.
- **US1 (Phase 3)** and **US2 (Phase 4)**: depend on Foundational. US2 needs an account to exist; its tests create one through `AccountService` or the `occ` flag, so it can be built in parallel with US1 but is validated after US1.
- **US3, US4, US5 (Phases 5–7)**: depend on US1 (accounts, managers) and US2 (`TokenService`). Independent of each other.
- **US6 (Phase 8)**: depends on US2 (tokens) and US4 (paired tokens are enrolled by default; manual enrolment works without US4).
- **US7 (Phase 9)**: depends on US2 (scoped tokens); pairing (US4) is the normal way a copier gets its token but is not required for testing.
- **US8 (Phase 10)**: read side is in Foundational (T040); the write side depends only on Foundational and can be built any time after it.
- **Polish (Phase 11)**: after the desired stories.

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 ─┬─► US3
                       │        ├─► US5
                       ├─► US2 ─┼─► US4 ─► US6
                       │        └─► US7
                       └─► US8
```

### Within Each User Story

- Tests first, and they must fail before implementation.
- Entities/mappers → services → controllers → jobs/listeners → UI.
- Shared files (`AccountService.php`, `AccountsController.php`, `AccountPage.vue`, `DailyCleanupJob.php`, `Notifier.php`, `Activity/Provider.php`, `appinfo/info.xml`) are edited by several stories; those tasks are not marked [P] against each other.

### Parallel Opportunities

- Phase 1: T003–T009 in parallel after T001.
- Phase 2: all core tests T010–T018 in parallel; T027–T030 in parallel; mappers T035–T037 in parallel; T039, T044–T049 in parallel.
- After Foundational: US1, US2 and US8 can start in parallel; after US2: US3, US4, US5, US7 in parallel by different people.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "ManagerServiceTest in apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php"
Task: "AccountServiceTest in apps/service_accounts/tests/Unit/Service/AccountServiceTest.php"
Task: "AccountsControllerTest in apps/service_accounts/tests/Unit/Controller/AccountsControllerTest.php"
Task: "provisioning_api tests in apps/provisioning_api/tests/Controller/UsersControllerTest.php"
Task: "UserPluginTest in tests/lib/Collaboration/Collaborators/UserPluginTest.php"
Task: "Behat accounts.feature"

# Independent UI pieces for US1 together:
Task: "Service badge in apps/files_sharing/src/components/SharingInput.vue"
Task: "Badge + filter in apps/settings/src/sections/account-management/"
Task: "occ commands in apps/service_accounts/lib/Command/"
```

## Parallel Example: User Story 4

```bash
Task: "PairingServiceTest in apps/service_accounts/tests/Unit/Service/PairingServiceTest.php"
Task: "PairControllerTest in apps/service_accounts/tests/Unit/Controller/PairControllerTest.php"
Task: "PairingConcurrencyTest in apps/service_accounts/tests/Integration/PairingConcurrencyTest.php"
Task: "Behat pairing.feature"
```

## Parallel Example: User Story 6

```bash
Task: "PendingSecret entity/mapper in apps/service_accounts/lib/Db/"
Task: "DeliveryAttempt entity/DeliveryLogMapper in apps/service_accounts/lib/Db/"
Task: "DeliveryDestinationValidatorTest, DeliveryServiceTest, RotationServiceTest in apps/service_accounts/tests/Unit/Service/"
```

---

## Implementation Strategy

### MVP First (User Story 1, with the core guard)

1. Phase 1 Setup.
2. Phase 2 Foundational (the core guard can be opened as PR 1 right away).
3. Phase 3 US1.
4. **Stop and validate**: quickstart.md §2 US1 on a live instance.
5. US1 alone is not useful in production (the account cannot do anything without tokens), so ship US1 + US2 together as PR 2.

### Incremental Delivery

1. PR 1: core guard (Phase 2, T010–T033).
2. PR 2: app skeleton + US1 + US2 + US8 core keys.
3. PR 3: US3 + US5.
4. PR 4: US4 pairing.
5. PR 5: US6 rotation and delivery (+ delivery policy fields).
6. PR 6: US7 Scan to me.

Each PR stays below ~2.5 k changed lines (plan.md Complexity Tracking). Warn the contributor if one grows past that.

---

## Notes

- **[P]** = different files, no dependency on unfinished tasks; [USn] maps a task to its story.
- **Decisions made during task generation** (nobody was available to ask):
  - **D1 – description lookup outside the app**: contracts/ocs-api.md requires `serviceAccountDescription` in `provisioning_api` and the description as `subline` in core sharing search, but `NCU\User\IServiceAccountChecker` has no description method and core must not read app tables. `AccountService` therefore mirrors data-model.md `sa_accounts.description` into user config `service_accounts`/`description` (declared in the app `ConfigLexicon`, T004), and `provisioning_api` (T062) and `UserPlugin` (T063) read it through `IUserConfig`. `sa_accounts.description` stays the source of truth. Open for design review.
  - **D2 – sharing-search badge in US1**: plan.md lists it under PR 6, but it implements FR-004, which belongs to US1, so T063–T064 are in Phase 3.
  - **D3 – token expiry beyond the maximum is rejected, not capped** (follows data-model.md `sa_tokens` validation).
  - **D4 – group membership operations live in `AccountService`** (plan.md has no dedicated service for them).
  - **D5 – "Convert" UI** is a dialog reachable from the instance admin's `ManagedAccounts.vue` view (T111), since plan.md names no location.
- Commit after each task or logical group; follow AGENTS.md commit rules.
- Stop at any checkpoint to validate a story on its own.
