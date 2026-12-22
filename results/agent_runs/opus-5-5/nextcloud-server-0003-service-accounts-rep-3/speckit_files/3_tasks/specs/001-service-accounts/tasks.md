---

description: "Task list for implementing Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires that every logic change comes with tests that would fail if the logic broke, and plan.md (gate G3) and quickstart.md define the test plan: PHPUnit unit and DB-backed tests, Behat integration features, Vitest for Vue code, and Playwright for the manager UI. Write each story's tests first and confirm that they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US7)
- Every task names the exact file paths it touches

## Conventions for all tasks

- **App root**: `apps/service_accounts/` (namespace `OCA\ServiceAccounts`). PHP tests live in `apps/service_accounts/tests/unit/` (plain unit tests) and `apps/service_accounts/tests/integration/` (DB-backed, run on SQLite and PostgreSQL). Vitest specs sit next to their sources as `*.spec.ts`.
- **Field citations**: `data-model.md §N table.column` points at the canonical definition of a constrained field (type, length, nullability, enum values, validation). Implement the constraint exactly as defined there. Tasks state a constraint only when they add to or narrow the canonical rule.
- **Contracts**: `contracts/<file>.md` gives routes, payloads, roles and error codes. Implement them exactly as specified.
- **Every new file** gets the SPDX header (`SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors`, `SPDX-License-Identifier: AGPL-3.0-or-later`). After adding PHP files, run `build/autoloaderchecker.sh` (and regenerate `apps/service_accounts/composer/composer/autoload_*.php` with `composer dump-autoload` in `apps/service_accounts/composer`).
- **Access control** runs server-side before the guarded read or write (AGENTS.md, plan gate G2). The UI only hides what the server already refuses.
- **Secrets** (token secrets, pairing codes, pending secrets) are never logged, never returned after creation, and never written to Activity or audit messages.
- **Commits** follow Conventional Commits with an `Assisted-by:` trailer and no agent `Signed-off-by` (AGENTS.md). The stacked PR split in plan.md (*Delivery slicing*) maps onto the phases below; see *Notes*.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app skeleton and wire it into the build, test and shipping infrastructure.

- [ ] T001 Create `apps/service_accounts/appinfo/info.xml` with id `service_accounts`, name *Service accounts*, namespace `ServiceAccounts`, version `1.0.0`, licence `agpl`, `<dependencies><nextcloud min-version="36" max-version="36"/></dependencies>`, and empty `<settings>`, `<background-jobs>` and `<commands>` sections to be filled by later tasks (model on `apps/webhook_listeners/appinfo/info.xml`)
- [ ] T002 [P] Add app icons `apps/service_accounts/img/app.svg` and `apps/service_accounts/img/app-dark.svg` (Material Design "badge-account" style icon, SPDX header in an XML comment or in `REUSE.toml` like other bundled apps)
- [ ] T003 [P] Create the composer autoloader for the app in `apps/service_accounts/composer/composer.json` and generated `apps/service_accounts/composer/composer/autoload_*.php`, copying the layout of `apps/webhook_listeners/composer/`
- [ ] T004 [P] Register the shipped app in `core/shipped.json` (`shippedApps` and `defaultEnabled`) and add an owner line for `/apps/service_accounts/` in `.github/CODEOWNERS`
- [ ] T005 [P] Register the frontend entries `service_accounts-settings-admin`, `service_accounts-settings-personal`, `service_accounts-files-settings` and `service_accounts-personal-info-badge` (sources `apps/service_accounts/src/settings-admin.ts`, `settings-personal.ts`, `files-settings.ts`, `personal-info-badge.ts`) in the root `vite.config.ts`, and create the four entry files as empty mount stubs
- [ ] T006 [P] Create the PHPUnit set-up `apps/service_accounts/tests/bootstrap.php` and `apps/service_accounts/phpunit.xml` modelled on `apps/webhook_listeners/tests/`, with `unit` and `integration` test suites
- [ ] T007 [P] Add the Behat suite `service_accounts` to `build/integration/config/behat.yml` pointing at `build/integration/service_accounts_features/`, and create the context class `build/integration/features/bootstrap/ServiceAccountsContext.php` (steps to create service accounts via OCS, issue tokens, and send requests with Basic auth `uid:token`) reusing `BasicStructure`/`Provisioning` traits

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The core marker interface, the database schema, the user backend, policy and role resolution, and the app's registration points. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation

- [ ] T008 [P] Write `tests/lib/User/UserTest.php` cases for `IUser::isInteractive()`: `true` for a `Database` backend user, `false` for a mock backend implementing `OCP\User\Backend\INonInteractiveBackend`; add the same for `OC\User\LazyUser` in `tests/lib/User/LazyUserTest.php`
- [ ] T009 [P] Write `apps/service_accounts/tests/integration/UserBackend/ServiceAccountsBackendTest.php`: create, `userExists`, `getUsers` with search/limit/offset, display name get/set, `countUsers`, `getDescription`, that `checkPassword`/`setPassword` capabilities are absent (`implementsActions(Backend::CHECK_PASSWORD)` and `SET_PASSWORD` false), and that `IUserManager::checkPassword()` for a service account always returns false
- [ ] T010 [P] Write `apps/service_accounts/tests/unit/Service/PolicyServiceTest.php`: defaults, `max_token_lifetime_days` bounds (6 and 366 rejected, 7 and 365 accepted), `manager_groups` with an unknown gid rejected, `requireEnabled()` throwing when disabled, `delivery_destinations` entry validation (host, IPv4/IPv6 CIDR, invalid CIDR rejected, `ports` default)
- [ ] T011 [P] Write `apps/service_accounts/tests/integration/Service/AccessServiceTest.php`: role resolution for instance admin, service-account admin (member of a group authorised for `OCA\ServiceAccounts\Settings\Admin`), direct user manager, manager through group (and loss of the role when removed from that group), service-account user never being a manager, non-manager getting the same "not found" exception as an unknown or personal uid, and `requireHuman()` refusing a request whose session user is non-interactive

### Core marker (contract C-1)

- [ ] T012 Create `lib/public/User/Backend/INonInteractiveBackend.php` exactly as in `contracts/core-changes.md` C-1 (`getDescription(string $uid): ?string`, `@since 36.0.0`), and add it to `lib/composer/composer/autoload_classmap.php` and `autoload_static.php`
- [ ] T013 Add `isInteractive(): bool` (`@since 36.0.0`) to `lib/public/IUser.php` and implement it in `lib/private/User/User.php` (false when the backend implements `INonInteractiveBackend`) and `lib/private/User/LazyUser.php` (delegating); update every other `IUser` implementation found with `grep -rl "implements IUser\b\|implements .*\bIUser\b" lib apps tests` so the build stays green (depends on T012)

### Database schema

- [ ] T014 Create the migration `apps/service_accounts/lib/Migration/Version1000Date2026121200000.php` creating all nine tables with every column, index and unique constraint defined in data-model.md §1 `svcacc_accounts`, §2 `svcacc_managers`, §3 `svcacc_token_meta`, §5 `svcacc_pairing_codes`, §6 `svcacc_delivery_targets`, §7 `svcacc_pending_deliv`, §8 `svcacc_delivery_log` and §9 `svcacc_scan_records`; keep table, column and index names ≤ 30 characters and use only portable column types (Oracle, PostgreSQL, MySQL/MariaDB, SQLite)
- [ ] T015 [P] Create entity and mapper `apps/service_accounts/lib/Db/ServiceAccount.php` and `apps/service_accounts/lib/Db/ServiceAccountMapper.php` for data-model.md §1 `svcacc_accounts.uid`, `svcacc_accounts.uid_lower`, `svcacc_accounts.displayname`, `svcacc_accounts.description`, `svcacc_accounts.default_scope`, `svcacc_accounts.scan_enabled`, `svcacc_accounts.scan_groups`, `svcacc_accounts.created_by`, `svcacc_accounts.created_at`, `svcacc_accounts.converted_at`; the mapper provides `findByUid` (case-insensitive through `uid_lower`), `search(string $pattern, ?int $limit, ?int $offset)`, `count()` and `findByUids(array)`; this table has no `id` column, so the mapper uses `uid` as primary key instead of `QBMapper`'s default
- [ ] T016 [P] Create entity and mapper `apps/service_accounts/lib/Db/Manager.php` and `apps/service_accounts/lib/Db/ManagerMapper.php` for data-model.md §2 `svcacc_managers.account_uid`, `svcacc_managers.type`, `svcacc_managers.principal`, `svcacc_managers.added_by`, `svcacc_managers.added_at`; the mapper provides `findByAccount`, `findAccountsForUser(string $uid)`, `findAccountsForGroups(array $gids)`, `deleteByPrincipal(string $type, string $principal)` and `deleteByAccount`

### App configuration and policy

- [ ] T017 Create `apps/service_accounts/lib/ConfigLexicon.php` implementing `OCP\Config\Lexicon\ILexicon` with the app-config keys of data-model.md §11 Instance policy.`enabled`, Instance policy.`max_token_lifetime_days`, Instance policy.`manager_groups`, Instance policy.`delivery_enabled`, Instance policy.`delivery_destinations`, and the user-config keys of data-model.md §10 Person preferences.`scans_folder` and Person preferences.`badge_number` (with `FLAG_INDEXED` as defined there)
- [ ] T018 Create `apps/service_accounts/lib/Service/PolicyService.php` with typed getters and validating setters for every Instance policy key of data-model.md §11 (`enabled`, `max_token_lifetime_days`, `manager_groups`, `delivery_enabled`, `delivery_destinations`), `maxTokenLifetimeSeconds()`, `requireEnabled()` (throws a 403-mapped exception with message `Service accounts are disabled`, research R-19), and `warnings()` returning a warning when the system value `token_auth_token_retention` is below the maximum token lifetime (research R-04) (depends on T017)

### User backend

- [ ] T019 Create `apps/service_accounts/lib/UserBackend/ServiceAccountsBackend.php` extending `OCP\User\Backend\ABackend` and implementing `ICreateUserBackend`, `IGetDisplayNameBackend`, `ISetDisplayNameBackend`, `ICountUsersBackend` and `INonInteractiveBackend` (and **not** any password interface), backed by `ServiceAccountMapper`; `getBackendName()` returns `ServiceAccounts`; `createUser()` refuses a non-empty password; enforce data-model.md §1 `svcacc_accounts.uid` (including the cross-backend uniqueness check) and `svcacc_accounts.displayname` (research R-02) (depends on T013, T015)

### Roles, audit, activity and notification infrastructure

- [ ] T020 Create `apps/service_accounts/lib/Settings/Admin.php` (implements `IDelegatedSettings`, section `service_accounts`, template `apps/service_accounts/templates/settings-admin.php`) and `apps/service_accounts/lib/Settings/AdminSection.php`, plus `apps/service_accounts/lib/Settings/Personal.php`, `apps/service_accounts/lib/Settings/PersonalSection.php` and `apps/service_accounts/templates/settings-personal.php` (mount points only); register them in `apps/service_accounts/appinfo/info.xml` under `<settings>` including `<admin-delegation>` and `<admin-delegation-section>`
- [ ] T021 Create `apps/service_accounts/lib/Service/AccessService.php` per research R-07 and data-model.md *Role resolution*: `isInstanceAdmin`, `isServiceAccountAdmin` (via `OC\Settings\AuthorizedGroupMapper` for `OCA\ServiceAccounts\Settings\Admin`), `isManager(string $accountUid, string $uid)` (direct user row or current group membership, and never for a service account), `isServiceAccount(IUser)`, `requireHuman()`, `requireAccountAccess(string $accountUid, array $allowedRoles): ServiceAccount` throwing a `NotFoundException` mapped to 404 `{"message":"Not found"}` for unknown uids, personal uids and missing roles alike (depends on T015, T016, T019, T020)
- [ ] T022 [P] Create `apps/service_accounts/lib/Service/AuditService.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with a method per FR-052 item (follow `apps/settings/lib/Controller/AuthSettingsController.php::auditLog`); the actor is the session uid or `cli`; never include secrets
- [ ] T023 [P] Create the Activity integration `apps/service_accounts/lib/Activity/Provider.php`, `apps/service_accounts/lib/Activity/Setting.php`, `apps/service_accounts/lib/Activity/Filter.php` and `apps/service_accounts/lib/Service/ActivityPublisher.php` (publishes one event to the service account and one to each current manager, research R-18); register them in `info.xml` `<activity>`; subjects are added by the story phases
- [ ] T024 [P] Create `apps/service_accounts/lib/Notification/Notifier.php` (implements `OCP\Notification\INotifier`, app `service_accounts`) and `apps/service_accounts/lib/Service/NotificationService.php` (sends to each current manager, resolving group managers to members); subjects are added by the story phases
- [ ] T025 Create `apps/service_accounts/lib/AppInfo/Application.php` implementing `IBootstrap`: register `ServiceAccountsBackend` with `IUserManager` at boot, the `ConfigLexicon`, the `Notifier` and the error-mapping for the app's exception types; listeners and middleware are added by the story phases (depends on T017, T019, T024)
- [ ] T026 [P] Create `apps/service_accounts/lib/ResponseDefinitions.php` with the psalm types `ServiceAccountsServiceAccount`, `ServiceAccountsScope`, `ServiceAccountsCredential`, `ServiceAccountsPairingCodeInfo` and `ServiceAccountsDeliveryLogEntry` from `contracts/ocs-manager-api.md` *Types*
- [ ] T027 [P] Create the frontend base `apps/service_accounts/src/services/api.ts` (typed `@nextcloud/axios` wrappers built with `generateOcsUrl('/apps/service_accounts/api/v1/…')`) and `apps/service_accounts/src/types.ts` mirroring `ResponseDefinitions.php`

**Checkpoint**: Foundation ready. A service account can exist as a user, and roles can be resolved. User story work can begin.

---

## Phase 3: User Story 1 - Create a service account owned by named managers (Priority: P1) 🎯 MVP

**Goal**: Instance admins and service-account admins create service accounts with managers. The accounts carry a *Service* badge in the Accounts list and in sharing search, managers are notified, and no interactive sign-in path works for them.

**Independent Test**: quickstart.md scenarios 1 and 2: create `warehouse-scanners` with manager `tomasz`; see the badge and filter in the Accounts list and in sharing search; `tomasz` gets the notification; the login form (password or token), Login Flow v2 and *Forgot password* all give the generic invalid-credentials response and create no session.

### Tests for User Story 1 ⚠️

- [ ] T028 [P] [US1] Write `tests/lib/Authentication/Login/NonInteractiveUserCheckCommandTest.php`: a non-interactive user yields `LoginResult::failure(LoginController::LOGIN_MSG_INVALIDPASSWORD)`; an interactive user passes through; and extend `tests/lib/Authentication/Login/ChainTest.php` (or the existing chain test) to assert the command runs after `UidLoginCommand`
- [ ] T029 [P] [US1] Extend `tests/lib/User/SessionTest.php`: `login()` with a valid app token as password returns false for a non-interactive user; `createSessionToken()` and the remember-me path return false and set no cookie; token-authenticated Basic/Bearer requests (`tryTokenLogin`, `tryBasicAuthLogin` with a token) still succeed
- [ ] T030 [P] [US1] Extend `tests/Core/Controller/ClientFlowLoginControllerTest.php` and `tests/Core/Controller/ClientFlowLoginV2ControllerTest.php`: the grant step for a non-interactive session user shows the generic error page and creates no app password; extend `tests/Core/Controller/LostControllerTest.php` with a regression test that a user whose backend cannot change passwords receives the existing generic response and no reset email
- [ ] T031 [P] [US1] Write `tests/lib/AppFramework/Middleware/Security/NonInteractiveUserMiddlewareTest.php`: a `TemplateResponse` for a non-interactive user becomes 403; `DataResponse`/OCS responses pass; interactive users are unaffected
- [ ] T032 [P] [US1] Extend `tests/lib/Collaboration/Collaborators/UserPluginTest.php` (`isNonInteractive` flag and description `subline` when no status message) and `apps/provisioning_api/tests/Controller/UsersControllerTest.php` (`serviceAccount` field in `getUserData`)
- [ ] T033 [P] [US1] Write `apps/service_accounts/tests/integration/Service/AccountServiceTest.php`: create with valid data; `uid_invalid`, `uid_taken` (also when a Database user has that uid), `manager_required` (no managers, groups only), `manager_not_allowed` (outside `manager_groups`), `manager_is_service_account`; update of display name/description; delete by instance admin removes every `svcacc_*` row of the account
- [ ] T034 [P] [US1] Write `apps/service_accounts/tests/integration/Service/ManagerServiceTest.php`: full replace keeps ≥ 1 user manager; `outsideAllowedGroups` flag computed for existing managers after `manager_groups` is narrowed; deleting a manager's user account removes their rows and triggers the `no_manager_left` notification when no user manager remains (FR-048); deleting a group removes manager-group rows
- [ ] T035 [P] [US1] Write `apps/service_accounts/tests/unit/Controller/AccountControllerTest.php`: role matrix of `contracts/ocs-manager-api.md` *Accounts* (IA/SA/M/other), the role check happening before any service call, 404 for non-managers, 403 for SA on `DELETE`, and SA unable to act on personal uids (FR-002, US1-4)
- [ ] T036 [P] [US1] Write `apps/service_accounts/tests/unit/Controller/PolicyControllerTest.php`: SA can read but not write; IA writes; `lifetime_out_of_range` and `destination_invalid` errors
- [ ] T037 [P] [US1] Write Behat feature `build/integration/service_accounts_features/account.feature`: create account as delegated admin, manager notification exists, login form/Login Flow v2/password reset refused with the generic response, `oc_authtoken` gets no session rows, sharee search returns `isNonInteractive` and the description
- [ ] T038 [P] [US1] Write Vitest specs `apps/service_accounts/src/views/AdminSettings.spec.ts` and `apps/service_accounts/src/components/ManagerPicker.spec.ts` (create form validation: at least one user manager; error messages from the API shown), plus `apps/settings/src/sections/account-management/components/Users/UserRow.spec.ts`, `apps/settings/src/sections/account-management/views/UserManagementNavigation.spec.ts` and `apps/files_sharing/src/components/SharingInput.spec.ts` for the *Service* chip and filter

### Implementation for User Story 1: core refusals and badges (contracts C-2, C-6)

- [ ] T039 [US1] Create `lib/private/Authentication/Login/NonInteractiveUserCheckCommand.php` and insert it into `lib/private/Authentication/Login/Chain.php` directly after `UidLoginCommand` (next to `UserDisabledCheckCommand`); add it to the core autoloader
- [ ] T040 [US1] In `lib/private/User/Session.php`, refuse non-interactive users in the token-as-password branch of `login()`, in `createSessionToken()` and in the remember-me cookie login, returning the same values as for invalid credentials (research R-03 points 2–3)
- [ ] T041 [P] [US1] In `core/Controller/ClientFlowLoginController.php` and `core/Controller/ClientFlowLoginV2Controller.php`, refuse the grant for a non-interactive session user with the existing generic error page and without generating an app password
- [ ] T042 [P] [US1] Create `lib/private/AppFramework/Middleware/Security/NonInteractiveUserMiddleware.php` (turns a `TemplateResponse` for a non-interactive user into a 403 response, mirroring `TokenScopeMiddleware::afterController`) and register it in `lib/private/AppFramework/DependencyInjection/DIContainer.php` next to `TokenScopeMiddleware`
- [ ] T043 [P] [US1] In `lib/private/Collaboration/Collaborators/UserPlugin.php`, add `'isNonInteractive' => true` and `subline = INonInteractiveBackend::getDescription()` (when there is no status message) to results for non-interactive users
- [ ] T044 [P] [US1] In `apps/provisioning_api/lib/Controller/AUserDataOCSController.php`, add `serviceAccount` (`!$user->isInteractive()`) to `getUserData()`; update `apps/provisioning_api/lib/ResponseDefinitions.php` and regenerate `apps/provisioning_api/openapi*.json`
- [ ] T045 [P] [US1] In `apps/settings/src/`, show an `NcChip` *Service* on Accounts list rows with `serviceAccount: true` (`apps/settings/src/sections/account-management/components/Users/UserRow.vue`) and add a *Service accounts* navigation filter in `apps/settings/src/sections/account-management/views/UserManagementNavigation.vue`, filtering through the existing `backend` filter or the loaded page (research R-16)
- [ ] T046 [P] [US1] In `apps/files_sharing/src/components/SharingInput.vue` (sharee option rendering, used by the sharing sidebar and the embedded share dialogs), render a *Service* chip and the `subline` when `isNonInteractive` is set

### Implementation for User Story 1: app

- [ ] T047 [US1] Create `apps/service_accounts/lib/Service/ManagerService.php`: validate and replace managers per data-model.md §2 `svcacc_managers.type`, `svcacc_managers.principal` (validation block of §2) and §11 Instance policy.`manager_groups`; compute `outsideAllowedGroups` when listing; notify newly added managers (`manager_assigned`, text "You manage the service account {displayName}"); audit *managers changed*
- [ ] T048 [US1] Create `apps/service_accounts/lib/Service/AccountService.php` with `create`, `update` (display name, description, default scope stored as data-model.md §1 `svcacc_accounts.default_scope`), `delete` and `get`/`list` building the `ServiceAccount` response shape; `create` validates data-model.md §1 `svcacc_accounts.uid`, `svcacc_accounts.displayname`, `svcacc_accounts.description`, sets `svcacc_accounts.uid_lower`, `svcacc_accounts.created_by`, `svcacc_accounts.created_at`, calls `PolicyService::requireEnabled()`, creates the user through `IUserManager::createUserFromBackend` with the service-accounts backend, and inserts the managers through `ManagerService` in one transaction; audit *account created/deleted* (depends on T047)
- [ ] T049 [US1] Create `apps/service_accounts/lib/Controller/AccountController.php` implementing the *Accounts* table of `contracts/ocs-manager-api.md` except `disable`/`enable` (US2) and `convert` (US7): `#[ApiRoute]`, `#[NoAdminRequired]`, `AccessService::requireHuman()` and `requireAccountAccess()` as the first statement of every method, 201 on create, `DELETE` limited to instance admins (depends on T048)
- [ ] T050 [US1] Create `apps/service_accounts/lib/Controller/PolicyController.php` implementing `GET /policy` and `PUT /policy` of `contracts/ocs-manager-api.md` *Instance policy* (`#[AuthorizedAdminSetting(settings: Admin::class)]` plus an explicit `isAdmin` check for `PUT`, research R-17)
- [ ] T051 [US1] Create `apps/service_accounts/lib/Service/AccountCleanupService.php` deleting every row of the account in `svcacc_managers`, `svcacc_token_meta`, `svcacc_pairing_codes`, `svcacc_delivery_targets`, `svcacc_pending_deliv`, `svcacc_delivery_log`, `svcacc_scan_records` and `svcacc_accounts` (query builder on the tables, so it does not depend on later mappers), and `apps/service_accounts/lib/Listener/BeforeUserDeletedListener.php` calling it for service accounts (FR-047, research R-20)
- [ ] T052 [US1] Create `apps/service_accounts/lib/Listener/UserDeletedListener.php` (for personal users: delete their manager rows and their `svcacc_scan_records` as recipient; for each account left without a user manager notify instance admins and service-account admins with `no_manager_left`) and `apps/service_accounts/lib/Listener/GroupDeletedListener.php` (delete manager-group rows) (FR-048, edge case *Last manager deleted*)
- [ ] T053 [US1] Register the listeners of T051–T052 and `ServiceAccountsBackend` usage in `apps/service_accounts/lib/AppInfo/Application.php`; add the Notifier subjects `manager_assigned` and `no_manager_left` in `apps/service_accounts/lib/Notification/Notifier.php`
- [ ] T054 [P] [US1] Create the occ commands `apps/service_accounts/lib/Command/Create.php` (`service-accounts:create`) and `apps/service_accounts/lib/Command/ListAccounts.php` (`service-accounts:list`) per `contracts/occ-commands.md`, using `AccountService`, and register them in `info.xml` `<commands>`
- [ ] T055 [US1] Create the admin settings UI: `apps/service_accounts/src/settings-admin.ts`, `apps/service_accounts/src/views/AdminSettings.vue` (policy form for `enabled`, `maxTokenLifetimeDays`, `managerGroups`, read-only for service-account admins; list of all service accounts with search; *Create service account* dialog), `apps/service_accounts/src/components/ManagerPicker.vue` (users and groups, using the sharee search API) and `apps/service_accounts/src/store/accounts.ts` (Pinia)
- [ ] T056 [US1] Create the personal settings UI shell: `apps/service_accounts/src/settings-personal.ts`, `apps/service_accounts/src/views/ServiceAccountList.vue` (accounts the user manages) and `apps/service_accounts/src/views/ServiceAccountPage.vue` (details, description and default device scope editing, managers editing with `ManagerPicker` and the `outsideAllowedGroups` flag; sections for later stories mount here)
- [ ] T057 [US1] Write `apps/service_accounts/tests/unit/Service/AuditServiceTest.php` asserting that `AccountService` and `ManagerService` dispatch `CriticalActionPerformedEvent` for *account created*, *account deleted* and *managers changed* (FR-052) with the actor and account uid and without any secret
- [ ] T058 [US1] Generate `apps/service_accounts/openapi.json` with `composer run openapi` and run `build/autoloaderchecker.sh` and `composer run psalm` for the new and changed files

**Checkpoint**: User Story 1 is fully functional and testable on its own. A service account exists, can be found and shared with, and cannot sign in.

---

## Phase 4: User Story 2 - Issue, renew and revoke tokens; disable the account (Priority: P1)

**Goal**: Managers and admins issue named, scoped, expiring tokens shown once, see every credential with usage data, renew and revoke them, receive expiry reminders, and disable or enable the account. Service tokens cannot manage the account or obtain sessions.

**Independent Test**: quickstart.md scenarios 3–6: issue "CI export job", use it over WebDAV, see last used/last IP, 120 days refused, renew, revoke (401), disable (401) and enable (works again), token restrictions return 403, a non-manager gets 404.

### Tests for User Story 2 ⚠️

- [ ] T059 [P] [US2] Extend `tests/lib/User/SessionTest.php` for contract C-4: a disabled non-interactive user's token is rejected but **not** invalidated; a disabled interactive user's token is still invalidated as before
- [ ] T060 [P] [US2] Write `apps/service_accounts/tests/integration/Service/TokenServiceTest.php`: issue (secret 72 chars `[A-Za-z0-9]`, returned once, `oc_authtoken.password` NULL, `expires` set); `expiry_too_late`, `expiry_in_past`, `name_required`, `scope_invalid`; list with paging (100) including expired ≤ 7 days and legacy rows; renew sets `expires = now + min(lifetime, max)` also after the maximum was lowered; revoke deletes the token and its meta; feature disabled → 403 for issue and renew while existing tokens keep validating
- [ ] T061 [P] [US2] Write `apps/service_accounts/tests/unit/Middleware/ServiceTokenRestrictionMiddlewareTest.php`: for a service-token request, `#[AllowServiceToken]` routes and `core.AppPassword.rotateAppPassword`/`deleteAppPassword` pass; every deny-listed route of research R-06 and every manager/admin route of the app is refused with 403; personal users and cookie sessions are unaffected
- [ ] T062 [P] [US2] Write `apps/service_accounts/tests/integration/BackgroundJob/ExpiryReminderJobTest.php`: a token expiring in 7 days triggers one notification and one email per manager; a second run for the same `expires` sends nothing; after renew a new reminder is due for the new date; disabled accounts and feature-disabled instances are skipped
- [ ] T063 [P] [US2] Write `apps/service_accounts/tests/unit/Controller/TokenControllerTest.php` and `apps/service_accounts/tests/unit/Controller/SelfControllerTest.php` (role matrix of `contracts/ocs-manager-api.md` *Credentials*; `GET /self` returns only the calling token's own data; 403 for non-service callers)
- [ ] T064 [P] [US2] Extend `apps/service_accounts/tests/integration/Service/AccountServiceTest.php` with disable/enable: disable rejects every credential on the next request, rows are kept, enable restores non-expired, non-revoked credentials (US2-6); managers may disable/enable (FR-007)
- [ ] T065 [P] [US2] Write Behat feature `build/integration/service_accounts_features/tokens.feature`: issue, WebDAV PROPFIND 207 with the token, renew, revoke → 401, disable → 401, enable → 207, the token calling `GET /ocs/v2.php/core/getapppassword`, `PUT /ocs/v2.php/cloud/users/{uid}`, the app's credentials route and `GET /index.php/apps/files/` → 403 each, non-manager → 404
- [ ] T066 [P] [US2] Write Vitest specs `apps/service_accounts/src/components/TokenList.spec.ts` and `apps/service_accounts/src/components/IssueTokenDialog.spec.ts` (date picker capped to max lifetime, secret shown once and cleared on close, renew/revoke actions)

### Implementation for User Story 2

- [ ] T067 [US2] Implement contract C-4 in `lib/private/User/Session.php::checkTokenCredentials()`: when the user is disabled and `!isInteractive()`, return false without `invalidateToken()`
- [ ] T068 [P] [US2] Create entity and mapper `apps/service_accounts/lib/Db/TokenMeta.php` and `apps/service_accounts/lib/Db/TokenMetaMapper.php` for data-model.md §3 `svcacc_token_meta.token_id`, `svcacc_token_meta.account_uid`, `svcacc_token_meta.kind`, `svcacc_token_meta.created_by`, `svcacc_token_meta.created_at`, `svcacc_token_meta.lifetime`, `svcacc_token_meta.device_name`, `svcacc_token_meta.pairing_code_id`, `svcacc_token_meta.last_ip`, `svcacc_token_meta.last_rotated_at`, `svcacc_token_meta.token_hash_seen`, `svcacc_token_meta.reminded_for_expiry`; `token_id` is the primary key (no `id` column)
- [ ] T069 [US2] Create `apps/service_accounts/lib/Service/TokenService.php` per research R-04: `issue()` through `IProvider::generateToken(..., PERMANENT_TOKEN, DO_NOT_REMEMBER, $scope, $expires)` with `password = null`, enforcing data-model.md §3 core row `oc_authtoken.expires` (≤ now + Instance policy.`max_token_lifetime_days`, never NULL) and §3 *Validation* for the name (narrowing: trim, reject empty, reject > 128 instead of letting core truncate), the scope validated against `OC\Authentication\Token\TokenScopes`; `list()` joining `oc_authtoken` with `svcacc_token_meta` into `Credential` (paged by 100, expired ≤ 7 days included with `expired: true`); `renew()` per data-model.md §3 `svcacc_token_meta.lifetime`; `revoke()` via `invalidateTokenById` plus meta delete; `requireEnabled()` on issue and renew; audit and Activity *token issued, renewed, revoked* (depends on T068)
- [ ] T070 [US2] Create `apps/service_accounts/lib/Controller/TokenController.php` implementing the *Credentials* table of `contracts/ocs-manager-api.md` with `#[PasswordConfirmationRequired]` on issue, the role check first, and 404 for token ids not belonging to the account (depends on T069)
- [ ] T071 [US2] Add `disable()`/`enable()` to `apps/service_accounts/lib/Service/AccountService.php` (`IUser::setEnabled`, audit and Activity *account disabled/enabled*) and the `POST /accounts/{uid}/disable` and `/enable` routes to `apps/service_accounts/lib/Controller/AccountController.php` (roles IA, SA, M)
- [ ] T072 [P] [US2] Create the attribute `apps/service_accounts/lib/Attribute/AllowServiceToken.php` and the global middleware `apps/service_accounts/lib/Middleware/ServiceTokenRestrictionMiddleware.php` per research R-06, registered in `Application.php` with `registerMiddleware(..., global: true)`
- [ ] T073 [US2] Create `apps/service_accounts/lib/Controller/SelfController.php` with `GET /self` of `contracts/ocs-self-api.md` (`#[NoAdminRequired]`, `#[NoTokenScopeRequired]`, `#[AllowServiceToken]`, 403 when the caller is not a service account); the delivery routes are added in US5 (depends on T069, T072)
- [ ] T074 [P] [US2] Create `apps/service_accounts/lib/Listener/TokenUsedListener.php` updating data-model.md §3 `svcacc_token_meta.last_ip` for token-authenticated requests of service accounts, at most once per 5 minutes per token (as defined there); subscribe to `OCP\User\Events\UserLoggedInEvent` with `isTokenLogin()` and read the token id from the session's `app_password`; if that event is not dispatched for app-token logins in this checkout, use the event that `OC\User\Session::tryTokenLogin` dispatches and document the choice in the PR
- [ ] T075 [US2] Create `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` (daily `TimedJob`): for tokens of enabled service accounts expiring within 7 days whose data-model.md §3 `svcacc_token_meta.reminded_for_expiry` differs from `oc_authtoken.expires`, send the `token_expiring` notification with a *Renew* action linking to the account page and an email through `IMailer`/`IEMailTemplate` to every manager, then store the expiry; skip when the feature is disabled; register in `info.xml` `<background-jobs>`; add the `token_expiring` subject to `Notifier.php`
- [ ] T076 [P] [US2] Create the occ commands `apps/service_accounts/lib/Command/Disable.php`, `apps/service_accounts/lib/Command/Enable.php` and `apps/service_accounts/lib/Command/IssueToken.php` (`service-accounts:token:issue`, prints the secret once to stdout) per `contracts/occ-commands.md`, and register them in `info.xml`
- [ ] T077 [US2] Create `apps/service_accounts/src/components/TokenList.vue` (name, kind, scope, created by, created at, expires, last used, last IP, device name; *Renew* and *Revoke*; *Renew* also for expired rows), `apps/service_accounts/src/components/IssueTokenDialog.vue` (name, scope picker reusing the core token-scope picker component, expiry capped at the maximum, one-time secret display with copy button) and `apps/service_accounts/src/store/credentials.ts`; mount them plus *Disable/Enable* in `ServiceAccountPage.vue`
- [ ] T078 [US2] Add the Activity subjects *token issued, renewed, revoked* and *account disabled, enabled* to `apps/service_accounts/lib/Activity/Provider.php`, and regenerate `apps/service_accounts/openapi.json`

**Checkpoint**: User Stories 1 and 2 form the MVP for scripts, CI jobs and backup integrations.

---

## Phase 5: User Story 3 - Managers give the account access through groups (Priority: P2)

**Goal**: Managers add and remove the account's group memberships within their own groups; nobody can make a service account an admin or sub-admin; the page shows groups and direct shares.

**Independent Test**: quickstart.md scenario 7: `tomasz` adds the account to `Warehouse Hall 3`, a folder shared with that group is reachable by token; adding to `admin` or a foreign group returns 403; `occ group:adduser admin warehouse-scanners` is refused; removing the membership ends access.

### Tests for User Story 3 ⚠️

- [ ] T079 [P] [US3] Write `apps/service_accounts/tests/integration/Service/GroupAccessServiceTest.php`: manager adds a group they are in; refused for a group they are not in, for `admin`, for a group holding delegated admin settings, for a group excluded from sharing; instance admin may add any group except `admin` and delegated-admin groups; removal; candidate list filtering; `access` lists groups and direct shares
- [ ] T080 [P] [US3] Write `apps/service_accounts/tests/unit/Listener/GroupSafetyListenerTest.php` (throws `AbortedEventException` for a service account joining `admin` or a delegated-admin group) and extend `tests/lib/SubAdminTest.php` (`createSubAdmin()` refuses a non-interactive user) and `apps/provisioning_api/tests/Controller/UsersControllerTest.php` (`addToGroup` maps `AbortedEventException` to 403, `addSubAdmin` maps `InvalidArgumentException` to 403)
- [ ] T081 [P] [US3] Write Behat feature `build/integration/service_accounts_features/groups.feature` covering acceptance scenarios US3-1 to US3-4 and the `occ group:adduser admin` refusal
- [ ] T082 [P] [US3] Write Vitest spec `apps/service_accounts/src/components/AccessSection.spec.ts`

### Implementation for User Story 3

- [ ] T083 [P] [US3] Contract C-7 core guard: in `lib/private/SubAdmin.php::createSubAdmin()`, throw `\InvalidArgumentException` for `!$user->isInteractive()`; in `apps/provisioning_api/lib/Controller/UsersController.php` map `AbortedEventException` from `addToGroup()` and `InvalidArgumentException` from `addSubAdmin()` to `OCSForbiddenException`; apply the same `AbortedEventException` mapping in the settings Accounts list group endpoint if it bypasses provisioning_api
- [ ] T084 [US3] Create `apps/service_accounts/lib/Service/GroupAccessService.php` per research R-08: `add`, `remove`, `candidates`, `access` (groups with `removable` and shares made directly to the account via `IShareManager::getSharedWith($uid, IShare::TYPE_USER)`); audit and Activity *group added/removed*
- [ ] T085 [US3] Create `apps/service_accounts/lib/Listener/GroupSafetyListener.php` on `OCP\Group\Events\BeforeUserAddedEvent` (throws `OCP\Exceptions\AbortedEventException` for service accounts and `admin` or delegated-admin groups, whoever adds) and register it in `Application.php`
- [ ] T086 [US3] Create `apps/service_accounts/lib/Controller/AccessController.php` implementing the *Access* table of `contracts/ocs-manager-api.md` (roles: IA and M only for writes; SA read-only) (depends on T084)
- [ ] T087 [US3] Create `apps/service_accounts/src/components/AccessSection.vue` (group list with remove, group picker fed by the candidates route, list of direct shares) and mount it in `ServiceAccountPage.vue`; add the Activity subjects *group added/removed* to `Activity/Provider.php`; regenerate `openapi.json`

**Checkpoint**: User Stories 1–3 work independently.

---

## Phase 6: User Story 4 - Pair a device with a short code (Priority: P2)

**Goal**: Managers create 6-digit pairing codes for 1–50 devices, valid 7 days, printable on a setup sheet; devices pair without a session and receive their own token; counters hold under concurrency; failure responses are identical.

**Independent Test**: quickstart.md scenario 8 plus the concurrency tests: code for 2 devices, two pair, third fails; 5 wrong codes use the code up and notify managers; byte-identical failures; no per-IP throttling.

### Tests for User Story 4 ⚠️

- [ ] T088 [P] [US4] Write `apps/service_accounts/tests/integration/Service/PairingServiceTest.php`: create (one active per account, previous becomes `replaced`), replace keeps `device_count`, pairing success creates a `device` token named after the device with the account's default scope and max lifetime, wrong code increments `wrong_tries`, 5th wrong try → `used_up` + one notification, correct code refused afterwards, expired code refused, device count exhausted → `used_up`, malformed code goes through the same path, stale `in_flight` reset
- [ ] T089 [P] [US4] Write the DB-backed concurrency test `apps/service_accounts/tests/integration/Concurrency/PairingConcurrencyTest.php` running parallel processes (`proc_open` of a small PHP worker script under `apps/service_accounts/tests/integration/Concurrency/`) against SQLite and PostgreSQL: 50 parallel correct pairings against a 10-device code give exactly 10 tokens; 20 parallel wrong guesses give `wrong_tries` = 5, `state` = `used_up`, exactly one notification (SC-005, US4-2, US4-3)
- [ ] T090 [P] [US4] Write `apps/service_accounts/tests/unit/Controller/PairControllerTest.php`: the response body and status are identical for unknown account, personal account, disabled account, feature disabled, no active code, expired, used up, wrong code, exhausted count and malformed input; no `#[BruteForceProtection]`/`#[AnonRateLimit]` attributes on the method (reflection assertion); audit entries only for resolved service accounts
- [ ] T091 [P] [US4] Write Behat feature `build/integration/service_accounts_features/pairing.feature` (US4-1, US4-4, US4-5, US4-6) and Vitest specs `apps/service_accounts/src/components/PairingCodeCard.spec.ts` and `apps/service_accounts/src/components/SetupSheet.spec.ts`

### Implementation for User Story 4

- [ ] T092 [P] [US4] Create entity and mapper `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php` for data-model.md §5 `svcacc_pairing_codes.account_uid`, `svcacc_pairing_codes.code_hash`, `svcacc_pairing_codes.created_by`, `svcacc_pairing_codes.created_at`, `svcacc_pairing_codes.expires_at`, `svcacc_pairing_codes.device_count`, `svcacc_pairing_codes.devices_paired`, `svcacc_pairing_codes.wrong_tries`, `svcacc_pairing_codes.in_flight`, `svcacc_pairing_codes.state`, `svcacc_pairing_codes.updated_at`; the mapper exposes the conditional `UPDATE … WHERE` statements of research R-09 as methods returning the affected-row count (`reserveSlot`, `recordWrong`, `markUsedUpIfExhausted`, `consumeDevice`, `releaseSlot`, `resetStaleInFlight`) and never uses `SELECT … FOR UPDATE`
- [ ] T093 [US4] Create `apps/service_accounts/lib/Service/PairingService.php` per research R-09 and data-model.md §5 *State transitions*: code generation with `ISecureRandom` (6 digits), HMAC storage in `svcacc_pairing_codes.code_hash`, `create(deviceCount)` validating `svcacc_pairing_codes.device_count`, `replace()`, `delete()`, `pair(account, code, deviceName)` with the dummy HMAC timing path, token issue through `TokenService` with data-model.md §3 `svcacc_token_meta.kind` = `device`, `svcacc_token_meta.device_name`, `svcacc_token_meta.pairing_code_id`, and scope from §1 `svcacc_accounts.default_scope`; `deviceName` trimmed, control characters stripped, 1–128 chars (`contracts/pairing-api.md`); notification `pairing_used_up`, Activity *device paired* / *pairing code used up*, audit success and failure with remote address (depends on T092, T069)
- [ ] T094 [US4] Create `apps/service_accounts/lib/Controller/PairingCodeController.php` (the *Pairing codes* table of `contracts/ocs-manager-api.md`, `#[PasswordConfirmationRequired]` on create and replace) and `apps/service_accounts/lib/Controller/PairController.php` (`POST /pair` of `contracts/pairing-api.md`: `#[PublicPage]`, `#[NoCSRFRequired]`, generic 403 `Pairing failed` for every failure) (depends on T093)
- [ ] T095 [US4] Extend the account response in `apps/service_accounts/lib/Service/AccountService.php` with `pairingCode: PairingCodeInfo|null` (lazy `expired` state when `expires_at` has passed), add the `pairing_used_up` subject to `Notifier.php` and the Activity subjects to `Activity/Provider.php`
- [ ] T096 [US4] Create `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily `TimedJob`) with the pairing part: mark expired codes `expired`, reset `in_flight` on codes not updated for 5 minutes, delete non-active codes older than 30 days after clearing `svcacc_token_meta.pairing_code_id`; register it in `info.xml` (US5 and US6 add their cleanup parts)
- [ ] T097 [US4] Create `apps/service_accounts/src/components/PairingCodeCard.vue` (*Pair a device* with device count 1–50, code display, state, devices paired, wrong tries, *Replace code*) and `apps/service_accounts/src/components/SetupSheet.vue` (printable sheet with server address, account name and code, print CSS); add a *Default device scope* selector; mount them in `ServiceAccountPage.vue`; regenerate `openapi.json`

**Checkpoint**: Devices can pair; User Stories 1–4 work independently.

---

## Phase 7: User Story 5 - Automatic rotation pushed to the integration (Priority: P3)

**Goal**: An approved delivery URL on an admin-allowlisted destination receives a new secret for every token every 30 days, with retries for 24 h, logging, test deliveries, token-proposed URLs pending manager approval, and safe redirect handling.

**Independent Test**: quickstart.md scenario 9: allowlist `hub.test.lan`, set the URL, test delivery arrives and is logged, 4th test in a minute → 429, forced rotation delivers a new secret (old 401, new works, expiry unchanged), endpoint down → retries and abandonment, disallowed URLs and redirects refused, token-proposed URL stays pending.

### Tests for User Story 5 ⚠️

- [ ] T098 [P] [US5] Extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` for contract C-3 `replaceSecret()`: old secret rejected afterwards, new secret accepted, `id`/`name`/`scope`/`expires`/`type` unchanged, `InvalidTokenException` for tokens with a stored password; and `tests/lib/Authentication/Token/ManagerTest.php` for the delegation
- [ ] T099 [P] [US5] Write `apps/service_accounts/tests/unit/Service/DestinationPolicyTest.php`: host entry match (case-insensitive, IDN), CIDR entry match for IPv4/IPv6, any resolved address outside the CIDR refused, `http` refused unless `allowHttp`, userinfo refused, non-listed port refused, `https://127.0.0.1`, `169.254.169.254`, `::1` and `other.example` refused with an empty or unrelated allowlist, pinned IPs returned
- [ ] T100 [P] [US5] Write `apps/service_accounts/tests/unit/Service/DeliveryServiceTest.php` with a mocked `IClientService`: 2xx success calls `replaceSecret`, sets `last_rotated_at`, deletes the pending row; non-2xx/timeout schedules backoff 1, 5, 15, 30 min then hourly; deadline → abandonment with notification, Activity and audit; at most 3 redirects, each re-checked, method and body kept for 303; response excerpt cut at 4096 bytes; the secret never appears in log rows; skips when account disabled, token gone or expired, target changed, delivery disabled
- [ ] T101 [P] [US5] Write `apps/service_accounts/tests/integration/BackgroundJob/RotationJobTest.php`: tokens older than 30 days with an approved target get one pending row with encrypted secret and `new_expires` equal to the current expiry; a changed `oc_authtoken.token` hash sets `last_rotated_at` and cancels a pending delivery (integration-initiated rotation, R-05); nothing happens with delivery disabled or without an approved target
- [ ] T102 [P] [US5] Write `apps/service_accounts/tests/unit/Controller/DeliveryControllerTest.php` and extend `SelfControllerTest.php`: manager save → approved; token save → pending + notification; approve; delete cancels pending deliveries; test delivery rate limited to 3/min per account shared between managers and token; log visible to IA, SA, M and the account's own token
- [ ] T103 [P] [US5] Write Behat feature `build/integration/service_accounts_features/delivery.feature` (US5-4, US5-5, US5-7 and the self API) and Vitest specs `apps/service_accounts/src/components/DeliverySection.spec.ts` and `apps/service_accounts/src/components/DeliveryLog.spec.ts`

### Implementation for User Story 5

- [ ] T104 [US5] Implement contract C-3: add `replaceSecret(IToken $token, string $newTokenId): IToken` to `lib/private/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/Authentication/Token/Manager.php`
- [ ] T105 [P] [US5] Create entities and mappers `apps/service_accounts/lib/Db/DeliveryTarget.php` / `DeliveryTargetMapper.php` for data-model.md §6 `svcacc_delivery_targets.account_uid`, `svcacc_delivery_targets.url`, `svcacc_delivery_targets.state`, `svcacc_delivery_targets.set_by_type`, `svcacc_delivery_targets.set_by`, `svcacc_delivery_targets.set_at`, `svcacc_delivery_targets.approved_by`, `svcacc_delivery_targets.approved_at`
- [ ] T106 [P] [US5] Create entity and mapper `apps/service_accounts/lib/Db/PendingDelivery.php` / `PendingDeliveryMapper.php` for data-model.md §7 `svcacc_pending_deliv.token_id`, `svcacc_pending_deliv.account_uid`, `svcacc_pending_deliv.target_url`, `svcacc_pending_deliv.secret_enc`, `svcacc_pending_deliv.new_expires`, `svcacc_pending_deliv.created_at`, `svcacc_pending_deliv.deadline`, `svcacc_pending_deliv.attempts`, `svcacc_pending_deliv.next_attempt_at`, with no column for `svcacc_pending_deliv.test` because test deliveries are sent inline (with `findDue(int $now)`, `deleteByToken`, `deleteByAccount`, `deleteByAccountAndUrl`)
- [ ] T107 [P] [US5] Create entity and mapper `apps/service_accounts/lib/Db/DeliveryLog.php` / `DeliveryLogMapper.php` for data-model.md §8 `svcacc_delivery_log.account_uid`, `svcacc_delivery_log.token_id`, `svcacc_delivery_log.is_test`, `svcacc_delivery_log.created_at`, `svcacc_delivery_log.url`, `svcacc_delivery_log.attempt_group`, `svcacc_delivery_log.http_status`, `svcacc_delivery_log.error`, `svcacc_delivery_log.duration_ms`, `svcacc_delivery_log.response_excerpt` (with paged `findByAccount` and the retention delete of §8)
- [ ] T108 [US5] Create `apps/service_accounts/lib/Service/DestinationPolicy.php` per research R-10, reading data-model.md §11 Instance policy.`delivery_destinations` and Instance policy.`delivery_enabled`, returning a `ResolvedTarget` value object (`apps/service_accounts/lib/Service/ResolvedTarget.php`) with the pinned IPs, and error codes `destination_not_allowed`, `https_required`, `url_invalid`
- [ ] T109 [US5] Create `apps/service_accounts/lib/Service/DeliveryService.php` per `contracts/delivery-webhook.md` and research R-10/R-11: build the payload and headers (`X-Nextcloud-Delivery-Id` stable across retries), post through `IClientService` with `allow_local_address`, `CURLOPT_RESOLVE` pinning, `allow_redirects => false`, 10 s timeout and a 4 KB streamed read; follow at most 3 redirects manually with `DestinationPolicy::check()` per hop; log each hop; on 2xx decrypt the pending secret (`ICrypto`), call `IProvider::replaceSecret()`, update `svcacc_token_meta.last_rotated_at` and `svcacc_token_meta.token_hash_seen`, delete the pending row; on failure schedule backoff; at the deadline abandon (delete row, notify `delivery_failed`, Activity, audit); `sendTest()` with the test payload and `ILimiter` budget of research R-13 (depends on T104–T108)
- [ ] T110 [US5] Create `apps/service_accounts/lib/Service/DeliveryTargetService.php` per research R-12: manager `set` (approved, validated by `DestinationPolicy`), token `propose` (pending, notify `delivery_pending_approval`), `approve`, `remove(which)`; each change cancels pending deliveries to the previous URL (FR-035); audit and Activity *delivery URL changed, proposed, approved*; refuse with 403 when Instance policy.`delivery_enabled` is false
- [ ] T111 [US5] Create the jobs `apps/service_accounts/lib/BackgroundJob/RotationJob.php` (hourly `TimedJob`: detects integration-initiated rotations through `svcacc_token_meta.token_hash_seen`, creates pending rows with a fresh 72-char secret encrypted into `svcacc_pending_deliv.secret_enc` and `deadline` = now + 24 h, queues `DeliveryAttemptJob`), `apps/service_accounts/lib/BackgroundJob/DeliveryAttemptJob.php` (`QueuedJob`, one attempt for one pending id) and `apps/service_accounts/lib/BackgroundJob/DeliveryDispatchJob.php` (`TimedJob` every 5 min queuing due attempts and abandoning past-deadline rows); register in `info.xml`; all skip when the feature or delivery is disabled (depends on T109)
- [ ] T112 [US5] Create `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` on `OCP\Authentication\Events\TokenInvalidatedEvent` deleting the pending delivery and token meta of revoked tokens; in `AccountService::disable()` delete the account's pending deliveries (US2-6 "rotation and delivery stop"); register in `Application.php`
- [ ] T113 [US5] Create `apps/service_accounts/lib/Controller/DeliveryController.php` implementing the *Delivery* table of `contracts/ocs-manager-api.md` (`#[PasswordConfirmationRequired]` on `PUT` and `approve`, 429 on rate limit) and add `PUT /self/delivery`, `POST /self/delivery/test` and `GET /self/delivery/log` of `contracts/ocs-self-api.md` to `apps/service_accounts/lib/Controller/SelfController.php`; include `delivery` in the account and self responses (depends on T109, T110)
- [ ] T114 [US5] Add the delivery-log retention (30 days or 500 rows per account, whichever is smaller) to `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`; add the notification subjects `delivery_pending_approval` and `delivery_failed` to `Notifier.php` and the Activity subjects *token rotated, delivery URL changed/proposed/approved, delivery failed for 24 h* to `Activity/Provider.php`
- [ ] T115 [US5] Extend `apps/service_accounts/src/views/AdminSettings.vue` with *Delivery* on/off and the allowed-destinations editor (host or CIDR, allow HTTP, ports) and the retention warning; create `apps/service_accounts/src/components/DeliverySection.vue` (URL, pending URL with *Approve*/*Reject*, *Send test delivery*, disabled state when delivery is off) and `apps/service_accounts/src/components/DeliveryLog.vue` (plain-text excerpt rendering); mount them in `ServiceAccountPage.vue`; show `pendingRotation` and `lastRotatedAt` in `TokenList.vue`; regenerate `openapi.json`

**Checkpoint**: Rotation and delivery work; User Stories 1–5 work independently.

---

## Phase 8: User Story 6 - Scan to me (Priority: P3)

**Goal**: A copier's service account delivers scans into a person's Scans folder, identified by username or badge number, with read-back strictly limited to its own deliveries of the last 24 hours.

**Independent Test**: quickstart.md scenario 10: enable Scan to me, set `aydin`'s badge to `4711`, upload by badge with `../../Referral.pdf`, file lands sanitised in `/Scans`, collision suffix, Activity entry, last-scans list bounded, other file ids 404, generic 404 for every recipient-side failure, Scans folder validation and fallback.

### Tests for User Story 6 ⚠️

- [ ] T116 [P] [US6] Write `apps/service_accounts/tests/integration/Service/ScanServiceTest.php`: upload into `/Scans` (created when missing) as the recipient; ` (2)` suffix on collision; sanitised names (`../`, `/`, `\`, control characters, empty → `scan-<date>.pdf`) always created directly in the Scans folder; quota exceeded → generic failure; recipient disabled or a service account → generic failure; scan disabled, feature disabled, account disabled, missing scope → 403; fallback to `/Scans` with Activity when the chosen folder is deleted, moved into an incoming share or not writable
- [ ] T117 [P] [US6] Write `apps/service_accounts/tests/integration/Service/ScanReadBackTest.php` (security test for SC-010): list returns ≤ 5 files, only this account's deliveries to this recipient within 24 h and still inside the current Scans folder; files from another service account, older than 24 h, moved out of the folder, or any other file id of the recipient are never listed, previewed or downloadable (404)
- [ ] T118 [P] [US6] Write `apps/service_accounts/tests/integration/Service/RecipientResolverTest.php` (username, `badge:` exact unique match, ambiguous and unknown badges, allowed groups) and `apps/service_accounts/tests/unit/Controller/PreferencesControllerTest.php` (`folder_invalid` for `/`, a folder inside an incoming share, a non-writable folder; `badge_invalid` per the badge format; refused for non-interactive users; admin badge route instance-admin only)
- [ ] T119 [P] [US6] Write Behat feature `build/integration/service_accounts_features/scan.feature` (US6-1 to US6-7) and Vitest specs `apps/service_accounts/src/components/ScanToMeSection.spec.ts`, `apps/service_accounts/src/files-settings.spec.ts` and `apps/service_accounts/src/personal-info-badge.spec.ts`

### Implementation for User Story 6

- [ ] T120 [P] [US6] Create entity and mapper `apps/service_accounts/lib/Db/ScanRecord.php` / `ScanRecordMapper.php` for data-model.md §9 `svcacc_scan_records.account_uid`, `svcacc_scan_records.recipient_uid`, `svcacc_scan_records.file_id`, `svcacc_scan_records.file_name`, `svcacc_scan_records.created_at` (with `findRecent(account, recipient, since, limit)`, `deleteOlderThan`, `deleteByRecipient`)
- [ ] T121 [P] [US6] Create `apps/service_accounts/lib/Service/RecipientResolver.php` per research R-14/R-15: username or `badge:<number>` lookup on data-model.md §10 Person preferences.`badge_number` via `IUserConfig::searchUsersByValueString` (exactly one match required), recipient enabled, not a service account, in §1 `svcacc_accounts.scan_groups` when set; every failure throws one `RecipientNotAvailableException`
- [ ] T122 [US6] Create `apps/service_accounts/lib/Service/ScansFolderService.php` validating data-model.md §10 Person preferences.`scans_folder` on save and at delivery (research R-14: own storage for the folder and every ancestor, not `/`, `isCreatable()`), resolving with fallback to `/Scans` and reporting whether the fallback was used
- [ ] T123 [US6] Create `apps/service_accounts/lib/Service/ScanService.php` per research R-14 and `contracts/scan-api.md`: `upload` (account checks, `requireEnabled`, recipient resolution, free-space check, `IFilenameValidator::sanitizeFilename()` then `basename()`, `getNonExistingName`, write through `IRootFolder::getUserFolder($recipientUid)`, insert scan record, Activity *scan delivered* and fallback notice to the recipient), `listRecent`, `thumbnail` (via `IPreview` for files in the filtered set only) and `download` (same filtered set) (depends on T120–T122)
- [ ] T124 [US6] Create `apps/service_accounts/lib/Controller/ScanController.php` implementing the routes of `contracts/scan-api.md` (`#[NoAdminRequired]`, `#[AllowServiceToken]`, `#[TokenScope(FilesTokenScopes::FILES_WRITE)]` on upload and `FILES_READ` on list, thumbnail and download; 403 `Scan to me is not available`, 404 `Recipient not available`) (depends on T123)
- [ ] T125 [US6] Create `apps/service_accounts/lib/Controller/PreferencesController.php` implementing `GET`/`PUT /me/preferences` of `contracts/scan-api.md` (badge validated per data-model.md §10 Person preferences.`badge_number`, folder per T122) and `PUT /users/{userId}/badge` (instance admin only) of `contracts/ocs-manager-api.md` *Badge*; create the occ command `apps/service_accounts/lib/Command/Badge.php` (`service-accounts:badge`) and register it
- [ ] T126 [US6] Add `PUT /accounts/{uid}/scan-to-me` (roles IA, M; writes data-model.md §1 `svcacc_accounts.scan_enabled` and `svcacc_accounts.scan_groups`, groups must exist; audit *Scan to me settings changed*) to `AccountController.php`/`AccountService.php`, and include `scanToMe` in the account and self responses
- [ ] T127 [US6] Add the scan-record retention (delete records older than 24 h) to `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`, and the Activity subjects *scan delivered* ("{account display name} scanned {file} to your Scans folder") and *scans folder fallback* to `Activity/Provider.php`
- [ ] T128 [US6] Create `apps/service_accounts/src/components/ScanToMeSection.vue` (on/off, everyone or selected groups) mounted in `ServiceAccountPage.vue`; `apps/service_accounts/src/files-settings.ts` registering a *Scans folder* entry in Files settings through the Files settings registration API with a folder picker; `apps/service_accounts/src/personal-info-badge.ts` plus a `Personal` settings section order after the profile fields for the private *Badge number* field (research R-15); load both scripts through `Util::addScript` in a listener on the Files and personal-info pages (`apps/service_accounts/lib/Listener/LoadAdditionalScriptsListener.php`); regenerate `openapi.json`

**Checkpoint**: Scan to me works; User Stories 1–6 work independently.

---

## Phase 9: User Story 7 - Convert an existing shared account (Priority: P3)

**Goal**: Instance admins convert an existing Database account into a service account in place, keeping files, shares and groups, removing the password and sessions, and keeping existing app passwords as expiring legacy credentials.

**Independent Test**: quickstart.md scenario 11: convert `scanner` with `occ service-accounts:convert scanner --manager=tomasz`; files, shares and groups intact; session gone; password login fails; app password still works after 5+ minutes and is listed as *legacy* with expiry = conversion + max lifetime; converting `admin`, a sub-admin, or as `ines` is refused.

### Tests for User Story 7 ⚠️

- [ ] T129 [P] [US7] Extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` for contract C-5 `clearPassword()`: password and password hash cleared, the token still validates, and `Session::checkTokenCredentials` no longer invalidates it after the 5-minute re-check
- [ ] T130 [P] [US7] Write `apps/service_accounts/tests/integration/Service/ConversionServiceTest.php`: success keeps uid, display name, files, shares and groups; `oc_users` row gone and `svcacc_accounts` row present with `converted_at`; session tokens deleted; permanent tokens get legacy meta and expiry = now + max lifetime; refusals `not_database_user`, `is_admin`, `is_subadmin`, `has_delegation`, `is_self`, `manager_required`; transaction rolled back on failure
- [ ] T131 [P] [US7] Write Behat feature `build/integration/service_accounts_features/convert.feature` (US7-1 to US7-3, including a service-account admin getting 403 and the app password still working afterwards)

### Implementation for User Story 7

- [ ] T132 [US7] Implement contract C-5: add `clearPassword(IToken $token): void` to `lib/private/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/Authentication/Token/Manager.php`
- [ ] T133 [US7] Create `apps/service_accounts/lib/Service/ConversionService.php` per research R-02 and data-model.md §4: refuse per FR-046 and non-`OC\User\Database` users; in one transaction insert the `svcacc_accounts` row with data-model.md §1 `svcacc_accounts.converted_at` set, delete the `oc_users` row directly (not `deleteUser`), insert managers; then clear the user-manager cache, delete `TEMPORARY_TOKEN` rows, and for every `PERMANENT_TOKEN` call `clearPassword()`, set `oc_authtoken.expires` = now + Instance policy.`max_token_lifetime_days` and insert data-model.md §3 `svcacc_token_meta.kind` = `legacy` with `svcacc_token_meta.created_by` NULL and `svcacc_token_meta.lifetime` = the maximum at conversion; audit *account converted* (depends on T132)
- [ ] T134 [US7] Add `POST /accounts/convert` (instance admin only, `#[PasswordConfirmationRequired]`) to `apps/service_accounts/lib/Controller/AccountController.php` and create the occ command `apps/service_accounts/lib/Command/Convert.php` (`service-accounts:convert`) per `contracts/occ-commands.md`; register it in `info.xml`
- [ ] T135 [US7] Add a *Convert to service account* dialog for instance admins in `apps/service_accounts/src/views/AdminSettings.vue` (pick an existing account, managers, description; show refusal reasons) and, if the Accounts list exposes an extension point for row actions, a matching action in `apps/settings/src/sections/account-management/components/Users/UserRow.vue` that opens it; show the *legacy* kind in `TokenList.vue`; regenerate `openapi.json`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story behaviour, verification and release preparation.

- [ ] T136 [P] Write `apps/service_accounts/tests/integration/FeatureDisabledTest.php`: with Instance policy `enabled` = false, issue, renew, pair, delivery, test delivery and scan return 403 or the generic pairing failure, jobs do nothing, existing tokens keep working and sign-in stays refused (spec edge case, research R-19)
- [ ] T137 [P] Write `apps/service_accounts/tests/integration/Listener/BeforeUserDeletedListenerTest.php` asserting that deleting a service account with tokens, a pairing code, both delivery targets, a pending delivery, log rows and scan records leaves no `svcacc_*` row and no `oc_authtoken` row (FR-047)
- [ ] T138 [P] Write the Playwright end-to-end test `tests/playwright/e2e/service_accounts/manager.spec.ts` covering create account → issue token → pair code → revoke in the manager UI
- [ ] T139 Review every controller in `apps/service_accounts/lib/Controller/` against `contracts/` for: role check as the first statement, 404 indistinguishability for non-managers, `#[PasswordConfirmationRequired]` on credential-exposing writes, `ServiceTokenRestrictionMiddleware` coverage of every manager/admin route, and no secret in logs, Activity, audit or exception messages
- [ ] T140 Audit FR-050/051/052 coverage: check that every Activity subject, notification subject and audit event listed there is emitted somewhere in `apps/service_accounts/lib/`, and add any missing call
- [ ] T141 [P] Run `composer run cs:fix`, `composer run psalm`, `npm run lint`, `npm run stylelint` and fix findings in the changed files
- [ ] T142 Run `build/autoloaderchecker.sh`, regenerate `apps/service_accounts/openapi.json` and `apps/provisioning_api/openapi*.json` with `composer run openapi`, and commit generated files
- [ ] T143 Run the full automated check list in quickstart.md (*Automated checks*) on SQLite and PostgreSQL and fix failures
- [ ] T144 Walk through quickstart.md manual scenarios 1–12 on a live instance and record the results in the PR description, giving the human contributor the same steps to repeat

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. Uses `AccountController`/`AccountService` from US1 for the disable/enable routes (T071) and the account page from T056 for its UI (T077); its services and tests are otherwise independent.
- **US3 (Phase 5)**: Depends on Foundational and on a service account existing (US1). Token-based access checks in its Behat feature use US2 tokens.
- **US4 (Phase 6)**: Depends on US2 (`TokenService` issues device tokens, T093 depends on T069).
- **US5 (Phase 7)**: Depends on US2 (tokens to rotate, `SelfController`). Independent of US3, US4 and US6.
- **US6 (Phase 8)**: Depends on US2 (service tokens, `AllowServiceToken`). Independent of US3–US5 and US7.
- **US7 (Phase 9)**: Depends on US1 (managers, account rows) and US2 (`svcacc_token_meta`, credential list). Independent of US3–US6.
- **Polish (Phase 10)**: Depends on all stories that are going to ship.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─→ US3
                            └─→ US2 ─┬─→ US4
                                     ├─→ US5
                                     ├─→ US6
                                     └─→ US7 (also needs US1)
                                 all ─→ Polish
```

### Within Each User Story

- Tests first; make sure they fail.
- Core (`lib/`, `core/`) changes before the app code that relies on them.
- Entities/mappers → services → controllers → background jobs/listeners → UI → OpenAPI regeneration.
- Shared files edited by several stories (`Application.php`, `info.xml`, `Notifier.php`, `Activity/Provider.php`, `AccountService.php`, `AccountController.php`, `SelfController.php`, `CleanupJob.php`, `ServiceAccountPage.vue`, `AdminSettings.vue`) are edited sequentially, never in parallel tasks.

### Parallel Opportunities

- Setup: T002–T007 in parallel after T001.
- Foundational: tests T008–T011 in parallel; T015, T016 in parallel after T014; T022, T023, T024, T026, T027 in parallel.
- US1: all tests T028–T038 in parallel; core tasks T041–T046 in parallel with each other once T039–T040 are done; T054 in parallel with the UI tasks.
- US2: tests T059–T066 in parallel; T068, T072, T074, T076 in parallel.
- After US2, US4, US5, US6 and US7 can be developed in parallel by different people (they touch different services; only the shared files listed above need coordination).

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "NonInteractiveUserCheckCommand test in tests/lib/Authentication/Login/NonInteractiveUserCheckCommandTest.php"
Task: "Session refusal tests in tests/lib/User/SessionTest.php"
Task: "Login Flow and LostController tests in tests/Core/Controller/"
Task: "NonInteractiveUserMiddleware test in tests/lib/AppFramework/Middleware/Security/NonInteractiveUserMiddlewareTest.php"
Task: "AccountService test in apps/service_accounts/tests/integration/Service/AccountServiceTest.php"
Task: "Behat feature build/integration/service_accounts_features/account.feature"

# Then the independent core changes together:
Task: "Login Flow refusal in core/Controller/ClientFlowLoginController.php and ClientFlowLoginV2Controller.php"
Task: "NonInteractiveUserMiddleware in lib/private/AppFramework/Middleware/Security/"
Task: "isNonInteractive + subline in lib/private/Collaboration/Collaborators/UserPlugin.php"
Task: "serviceAccount field in apps/provisioning_api/lib/Controller/AUserDataOCSController.php"
Task: "Service chip in apps/settings/src and apps/files_sharing/src"
```

## Parallel Example: User Story 2

```bash
Task: "C-4 test in tests/lib/User/SessionTest.php"
Task: "TokenService test in apps/service_accounts/tests/integration/Service/TokenServiceTest.php"
Task: "Middleware test in apps/service_accounts/tests/unit/Middleware/ServiceTokenRestrictionMiddlewareTest.php"
Task: "TokenMeta entity in apps/service_accounts/lib/Db/TokenMeta.php"
Task: "AllowServiceToken + ServiceTokenRestrictionMiddleware in apps/service_accounts/lib/"
```

## Parallel Example: User Story 5

```bash
Task: "DeliveryTarget entity/mapper in apps/service_accounts/lib/Db/DeliveryTarget*.php"
Task: "PendingDelivery entity/mapper in apps/service_accounts/lib/Db/PendingDelivery*.php"
Task: "DeliveryLog entity/mapper in apps/service_accounts/lib/Db/DeliveryLog*.php"
Task: "DestinationPolicy test in apps/service_accounts/tests/unit/Service/DestinationPolicyTest.php"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1): accounts exist, are owned, and cannot sign in.
3. **Validate**: quickstart.md scenarios 1–2.
4. Complete Phase 4 (US2): tokens, restrictions, disable.
5. **Validate**: quickstart.md scenarios 3–6. US1 alone is shippable as "non-interactive account people can share with", but the spec names US1 + US2 together as the minimum viable product for integrations.

### Incremental Delivery

1. Setup + Foundational + US1 → validate → demo.
2. US2 → validate → MVP release candidate.
3. US3 (groups) and US4 (pairing) → validate each.
4. US5 (rotation) → validate with an allowlisted test hub.
5. US6 (Scan to me) and US7 (conversion) → validate each.
6. Polish → full quickstart run on SQLite and PostgreSQL.

### Stacked PRs (plan.md *Delivery slicing*)

| PR | Tasks |
|---|---|
| 1 Core | T008, T012–T013, T028–T031, T039–T042, T059, T067, T098, T104, T129, T132 (all core `lib/`/`core/` changes with their tests) |
| 2 App skeleton + US1 | T001–T007, T009–T011, T014–T027, T032–T038, T043–T058 |
| 3 Tokens (US2) | T060–T066, T068–T078 |
| 4 Groups (US3) | T079–T087 |
| 5 Pairing (US4) | T088–T097 |
| 6 Delivery (US5) | T099–T103, T105–T115 |
| 7 Scan to me + conversion (US6, US7) | T116–T128, T130–T131, T133–T135 |
| Each PR | the relevant parts of T136–T144 |

Each PR stays well below the size at which AGENTS.md asks for a split. Before starting, the contributor should open a design-discussion ticket (plan gate G6); the agent does not open it on its own.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to user stories for traceability.
- Verify that tests fail before implementing.
- Commit after each task or logical group, using Conventional Commits with scopes such as `core`, `service_accounts`, `provisioning_api`, `settings`, `files_sharing`, plus the `Assisted-by:` trailer; the human contributor signs off.
- Stop at any checkpoint to validate the story on its own.
- Runtime changes must also be validated on a live instance by the human contributor (AGENTS.md); T144 prepares the steps.
