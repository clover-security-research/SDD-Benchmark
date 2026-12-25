---

description: "Task list for the Service Accounts feature"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but the plan names the tests of every
delivery slice and the repository rules in `AGENTS.md` accept no logic change without tests that fail when the
logic breaks. Test tasks are therefore part of every phase. Write each test together with (or before) the code
it covers; a phase is not done until its tests pass.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and submitted on its
own. Each phase maps to one of the plan's delivery slices (= one pull request); the mapping is given in the
phase header.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in every description

## Path Conventions

- Paths are relative to the repository root.
- Core: `lib/public/`, `lib/private/`, `core/`; core tests in `tests/lib/` and `tests/Core/`.
- New app: `apps/service_accounts/` with `lib/` (PHP, namespace `OCA\ServiceAccounts`), `src/` (Vue/TypeScript),
  `tests/` (PHPUnit, mirrors `lib/`). Front-end tests are `*.spec.ts` next to the file they test.
- OCS routes are declared with route attributes on the controllers; base
  `/ocs/v2.php/apps/service_accounts/api/v1`.
- `<timestamp>` in a migration file name is the `YYYYMMDDHHMMSS` time at which the file is written.

## Conventions for every task

- **Citations**: `data-model.md` is the only source for column types, lengths, nullability, defaults, allowed
  values and ranges. A task that says "(data-model.md: `table.column`, …)" must implement those fields exactly
  as defined there; the constraints are deliberately not repeated here. Research decisions are cited as
  `research.md R<n>`, routes as `contracts/<file>.md`.
- **Authorization first**: every management controller method calls `Authorizer` before it loads or changes
  anything, and answers 404 both for a missing object and for one the caller may not see
  (`contracts/management-api.md`, *Rules for every route*).
- **New files**: SPDX header (`AGPL-3.0-or-later`); after adding PHP files run `build/autoloaderchecker.sh`;
  after changing a controller or `ResponseDefinitions.php` run `composer run openapi`.
- **Comments** document what the code does, never the process; no dead code.
- **Commits**: Conventional Commits with the `Assisted-by` trailer; the agent adds no `Signed-off-by`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Agreement with maintainers and the empty app that every later phase fills

- [ ] T001 Hand the contributor the open points of `specs/001-service-accounts/research.md` (*Open points for maintainers*, points 1–3) so that they open the tracking ticket and get the core changes of slice 1 agreed; the agent does not open the ticket itself, and Phase 2 starts only after the contributor confirms
- [ ] T002 Create the app manifest `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, Nextcloud 36 only, no settings, jobs, commands or activity entries yet) and the bootstrap class `apps/service_accounts/lib/AppInfo/Application.php` (`IBootstrap` with empty `register()`/`boot()`), modelled on `apps/webhook_listeners`
- [ ] T003 [P] Add `apps/service_accounts/img/app.svg` and `apps/service_accounts/img/app-dark.svg` and list them in the image annotation of `REUSE.toml`; add the app's `l10n` paths to the translation annotations of `REUSE.toml`
- [ ] T004 Register the app as shipped, default-enabled and always-enabled in `core/shipped.json` (research.md R1)
- [ ] T005 [P] Register the app in `psalm.xml` (source and test directories), `.gitignore` (`!/apps/service_accounts`) and `.github/CODEOWNERS`
- [ ] T006 Create `apps/service_accounts/composer/composer.json` like the one of `apps/webhook_listeners` and generate the autoloader under `apps/service_accounts/composer/` with `build/autoloaderchecker.sh`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The account type and its rules in core (plan slice 1, **pull request 1**) and the base of the app
that every story uses (first part of plan slice 2)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core account type (pull request 1 · FR-003, FR-004, FR-005, FR-017)

- [ ] T007 Add the core migration `core/Migrations/Version36000Date<timestamp>.php` creating table `service_accounts` (data-model.md: `service_accounts.uid`, `service_accounts.description`) and raise the fourth digit in `version.php`
- [ ] T008 [P] Add the public interface `lib/public/ServiceAccount/IServiceAccountRegistry.php` exactly as given in `contracts/cli-and-php-api.md` (`@since 36.0.0`)
- [ ] T009 Implement `lib/private/ServiceAccount/Registry.php` (read methods of the interface; private `register`, `unregister`, `setDescription`; `isFeatureEnabled()` reading data-model.md *Instance policies* key `core` / `service_accounts_enabled`; per-request and distributed cache cleared on write; research.md R2) and bind the interface to it in `lib/private/Server.php`
- [ ] T010 [P] Add `lib/private/ServiceAccount/Listener/UserDeletedListener.php` removing the marker row on `UserDeletedEvent` and register it in `core/AppInfo/Application.php`
- [ ] T011 [P] Test the registry and the listener in `tests/lib/ServiceAccount/RegistryTest.php` and `tests/lib/ServiceAccount/Listener/UserDeletedListenerTest.php` (marker present/absent, description, cache cleared on write, feature switch, row gone after user deletion)
- [ ] T012 Add `createPasswordlessUser()` and `removePassword()` and the early `false` for an empty stored hash in `checkPassword()` in `lib/private/User/Database.php` (research.md R3), with cases in `tests/lib/User/DatabaseTest.php`
- [ ] T013 Add the password-less creation path to `lib/private/User/Manager.php` (used only for service accounts; the existing empty-password refusal stays for every other caller), with cases in `tests/lib/User/ManagerTest.php`
- [ ] T014 [P] Make `setPassword()` and `canChangePassword()` return `false` for service accounts in `lib/private/User/User.php`, with cases in `tests/lib/User/UserTest.php`
- [ ] T015 Enforce the sign-in rules of research.md R4, R5 and R9 in `lib/private/User/Session.php`: `completeLogin()` throws `LoginException` without a token, `createSessionToken()` and `loginWithCookie()` return `false`, `loginWithToken()` refuses tokens without expiry and all tokens while the feature is off, `checkTokenCredentials()` rejects but does not delete the token of a disabled service account
- [ ] T016 Add one case per sign-in route to `tests/lib/User/SessionTest.php` (password, non-token `completeLogin` as used by single sign-on and WebAuthn, session token, remember-me cookie, token without expiry, feature off, disabled account keeps its token) — plan invariants 1 and 2
- [ ] T017 [P] Treat service accounts like disabled accounts in `findUserByIdOrMail()` of `core/Controller/LostController.php`, with a case in `tests/Core/Controller/LostControllerTest.php` that the answer equals the one for an unknown account
- [ ] T018 Refuse in `generateToken()` of `lib/private/Authentication/Token/Manager.php`, for a service-account uid, any token that is not `PERMANENT_TOKEN`, carries a password or has no expiry (research.md R5), with cases in `tests/lib/Authentication/Token/ManagerTest.php`
- [ ] T019 [P] Make `isAdmin()` and `isDelegatedAdmin()` return `false` for service accounts in `lib/private/Group/Manager.php` and make `addUser()` throw for the `admin` group in `lib/private/Group/Group.php` (research.md R7), with cases in `tests/lib/Group/ManagerTest.php` and `tests/lib/Group/GroupTest.php`
- [ ] T020 [P] Make `isSubAdmin()` and `isSubAdminOfGroup()` return `false` and `createSubAdmin()` throw for service accounts in `lib/private/SubAdmin.php`, with cases in `tests/lib/SubAdminTest.php`
- [ ] T021 [P] Make `findAllClassesForUser()` return nothing for service accounts in `lib/private/Settings/AuthorizedGroupMapper.php`, with a new test `tests/lib/Settings/AuthorizedGroupMapperTest.php` (account in a delegated group gets no class) — plan invariant 4
- [ ] T022 [P] Skip service accounts in `createEphemeralToken()` of `apps/webhook_listeners/lib/Service/TokenService.php` (no trigger token is sent), with a new test `apps/webhook_listeners/tests/Service/TokenServiceTest.php`

### App base (start of pull request 2)

- [ ] T023 Add the app migration `apps/service_accounts/lib/Migration/Version1000Date<timestamp>.php` creating `sa_accounts` (data-model.md: `sa_accounts.uid`, `sa_accounts.created_by`, `sa_accounts.created_at`, `sa_accounts.converted_at`, `sa_accounts.disabled_by`, `sa_accounts.scan_enabled`, `sa_accounts.scan_groups`) and `sa_managers` with its unique index (data-model.md: `sa_managers.id`, `sa_managers.service_uid`, `sa_managers.manager_type`, `sa_managers.manager_id`)
- [ ] T024 [P] Add the entity and mapper `apps/service_accounts/lib/Db/Account.php` and `apps/service_accounts/lib/Db/AccountMapper.php` for `sa_accounts`, with `apps/service_accounts/tests/Db/AccountMapperTest.php`
- [ ] T025 [P] Add the entity and mapper `apps/service_accounts/lib/Db/ManagerAssignment.php` and `apps/service_accounts/lib/Db/ManagerAssignmentMapper.php` for `sa_managers` (find by account, find accounts by user and by the user's groups, delete by user, by group, by account), with `apps/service_accounts/tests/Db/ManagerAssignmentMapperTest.php`
- [ ] T026 [P] Implement `apps/service_accounts/lib/Service/PolicyService.php`: typed getters and range-validating setters for the app-config keys of data-model.md *Instance policies* (`max_token_lifetime_days`, `manager_groups`, `delivery_enabled`, `scan_to_me_mode`, `scan_to_me_groups`, `scan_max_size_mb`, `badge_self_edit`) and the feature switch through the core registry, with `apps/service_accounts/tests/Service/PolicyServiceTest.php` (defaults, values outside the ranges refused)
- [ ] T027 Implement `apps/service_accounts/lib/Service/Authorizer.php` (research.md R8, plan *Who may do what*): `isInstanceAdmin`, `isServiceAccountAdmin`, `isEligibleManager(uid)` computed from current data (exists, enabled, not a service account, passes `manager_groups`, named directly or member of a managing group), `isManagerOf(account)`, and `require…` variants that throw a not-found exception
- [ ] T028 Test `Authorizer` in `apps/service_accounts/tests/Service/AuthorizerTest.php` for each role and for loss of eligibility (disabled manager, removed from the managing group, no longer in `manager_groups`, manager is a service account) — plan invariant 5
- [ ] T029 [P] Add the attribute `apps/service_accounts/lib/Attribute/ServiceTokenRoute.php` and the middleware `apps/service_accounts/lib/Middleware/ServiceAccountMiddleware.php` that answers 403 to a service account on every controller method of the app without the attribute and reports the refusal to `EventPublisher` as `service_accounts.management.refused`, with `apps/service_accounts/tests/Middleware/ServiceAccountMiddlewareTest.php`
- [ ] T030 [P] Add the global middleware `apps/service_accounts/lib/Middleware/WebSessionMiddleware.php` that answers 403 for any `TemplateResponse` when the current user is a service account (research.md R5), with `apps/service_accounts/tests/Middleware/WebSessionMiddlewareTest.php`
- [ ] T031 Implement `apps/service_accounts/lib/Service/EventPublisher.php` (research.md R18): one method per event that publishes Activity to the account and each current manager with an explicit author, notifications, mail through `IMailer`, and `CriticalActionPerformedEvent` with the operation names of `contracts/cli-and-php-api.md`; parameters are account, token id, code id, group id and actor only
- [ ] T032 [P] Add `apps/service_accounts/lib/Notification/Notifier.php`, `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Activity/Setting.php` (subjects are added by the story that first emits them) and declare the activity classes in `apps/service_accounts/appinfo/info.xml`
- [ ] T033 Register both middlewares and the notifier in `apps/service_accounts/lib/AppInfo/Application.php`
- [ ] T034 [P] Test `EventPublisher` in `apps/service_accounts/tests/Service/EventPublisherTest.php` (recipients are the account and its current managers, author set, audit operation names have three parts)
- [ ] T035 [P] Add `apps/service_accounts/lib/ResponseDefinitions.php` with the Psalm type `Account` of `contracts/management-api.md`

**Checkpoint**: Core refuses every interactive sign-in for a marked account and the app can answer "who may do
what". Pull request 1 (T007–T022) can be submitted alone.

---

## Phase 3: User Story 1 - Create a service account owned by a team (Priority: P1) 🎯 MVP

**Goal**: Admins and service-account admins create a password-less account with named managers that is marked
as a service account wherever accounts are listed and that nobody can sign in to (rest of plan slice 2,
**pull request 2**)

**Independent Test**: quickstart.md Scenario 1 — create `warehouse-scanners` with manager `tomasz`; it shows a
*Service* badge and filter in the Accounts list, `tomasz` is notified, the login page and "Forgot password"
answer as for an unknown account, an ordinary user gets 404 on the API, the sharing dialog shows the badge and
description

### Implementation for User Story 1

- [ ] T036 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php`: validate a manager list (at least one individual user; every user passes `Authorizer::isEligibleManager`; groups exist), replace it in one transaction on `sa_managers` (data-model.md: `sa_managers.manager_type`, `sa_managers.manager_id`), and publish "you manage / no longer manage" and "manager list changed" through `EventPublisher` (FR-007, FR-010)
- [ ] T037 [US1] Implement `apps/service_accounts/lib/Service/AccountService.php`: create (password-less user, marker with description per data-model.md `service_accounts.description`, `sa_accounts` row, managers; refuse existing uid and non-local backends), update display name and description, disable and enable following the state rules of data-model.md `sa_accounts.disabled_by`, delete, list all and list managed by a person, and build the `Account` response
- [ ] T038 [P] [US1] Add `apps/service_accounts/lib/Listener/UserDeletedListener.php` (a deleted person is removed as manager and, when no eligible manager is left, admins and service-account admins are notified; a deleted service account loses its `sa_accounts` and `sa_managers` rows) and `apps/service_accounts/lib/Listener/GroupDeletedListener.php` (same for managing groups), registered in `apps/service_accounts/lib/AppInfo/Application.php` (FR-048, FR-049)
- [ ] T039 [US1] Implement the *Accounts* routes of `contracts/management-api.md` except `convert` in `apps/service_accounts/lib/Controller/AccountsController.php`, with roles and password confirmation as in the contract and the error strings `manager_required`, `manager_not_allowed`
- [ ] T040 [P] [US1] Implement `GET /policies` and `PUT /policies` of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/PoliciesController.php` (read: service-account admin; write: instance admin with password confirmation) on top of `PolicyService`
- [ ] T041 [P] [US1] Add `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings`, `getAuthorizedAppConfig()` limited to the readable policy keys) and `apps/service_accounts/lib/Settings/AdminSection.php`, declared in `apps/service_accounts/appinfo/info.xml`
- [ ] T042 [P] [US1] Add the commands `apps/service_accounts/lib/Command/ListCommand.php`, `apps/service_accounts/lib/Command/Create.php` and `apps/service_accounts/lib/Command/Managers.php` per `contracts/cli-and-php-api.md` (same validation as the API, audit actor `cli`), declared in `apps/service_accounts/appinfo/info.xml`
- [ ] T043 [P] [US1] Return `isServiceAccount` and, for service accounts, `shareWithDescription` on user rows in `lib/private/Collaboration/Collaborators/UserPlugin.php` without changing any search restriction, and add both fields to `Files_SharingShareeUser` in `apps/files_sharing/lib/ResponseDefinitions.php` (FR-002)
- [ ] T044 [P] [US1] Show the *Service* badge and the description on sharee results in `apps/files_sharing/src/components/SharingInput.vue`, as plain text
- [ ] T045 [P] [US1] Add `serviceAccount` and `serviceAccountDescription` to the user data in `apps/provisioning_api/lib/Controller/AUserDataOCSController.php` and `apps/provisioning_api/lib/ResponseDefinitions.php`, and the *Service accounts* filter value to `GET /cloud/users/details` in `apps/provisioning_api/lib/Controller/UsersController.php`
- [ ] T046 [US1] Add the *Service accounts* pseudo-group with its count to `apps/settings/lib/Controller/UsersController.php`
- [ ] T047 [US1] Show the *Service* badge in `apps/settings/src/sections/account-management/components/UserList.vue` and the *Service accounts* filter in `apps/settings/src/sections/account-management/views/UserManagementNavigation.vue`, loading through `apps/settings/src/sections/account-management/store/users.ts`
- [ ] T048 [P] [US1] Add the front-end API client `apps/service_accounts/src/services/api.ts` and the Pinia store `apps/service_accounts/src/store/accounts.ts` for accounts and policies
- [ ] T049 [US1] Add the admin entry `apps/service_accounts/src/settings-admin.ts` with `apps/service_accounts/src/views/AdminSettings.vue`, `apps/service_accounts/src/components/AccountList.vue`, `apps/service_accounts/src/components/CreateAccountDialog.vue` (account name, display name, description, manager picker for users and groups, server errors shown per field) and `apps/service_accounts/src/components/PolicySettings.vue` (feature switch with the warning of the spec's edge case, maximum lifetime, who can be a manager; read-only for service-account admins), and register the entry in `vite.config.ts`

### Tests for User Story 1

- [ ] T050 [P] [US1] Test `apps/service_accounts/tests/Service/ManagerServiceTest.php` and `apps/service_accounts/tests/Service/AccountServiceTest.php`: no individual manager, ineligible manager, service account as manager, existing uid, created account has an empty password and a marker, disable-by-admin cannot be undone by a manager, delete leaves no rows
- [ ] T051 [P] [US1] Test `apps/service_accounts/tests/Controller/AccountsControllerTest.php` and `apps/service_accounts/tests/Controller/PoliciesControllerTest.php` once per role (instance admin, service-account admin, manager, ordinary user): ordinary users get 404 on every account route, only instance admins write policies or delete
- [ ] T052 [P] [US1] Test `apps/service_accounts/tests/Listener/UserDeletedListenerTest.php` and `apps/service_accounts/tests/Listener/GroupDeletedListenerTest.php` (manager removed, last-manager notification, account rows removed)
- [ ] T053 [P] [US1] Test `apps/service_accounts/tests/Command/CreateTest.php` and `apps/service_accounts/tests/Command/ManagersTest.php` (exit codes of `contracts/cli-and-php-api.md`, last individual manager cannot be removed)
- [ ] T054 [P] [US1] Add `tests/lib/Collaboration/Collaborators/UserPluginTest.php` cases for the two sharee fields and unchanged search restrictions, and extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php` and `apps/settings/tests/Controller/UsersControllerTest.php` for the type fields, filter and pseudo-group
- [ ] T055 [P] [US1] Add Vitest specs `apps/service_accounts/src/components/CreateAccountDialog.spec.ts` (manager required, server error shown) and extend `apps/settings/src/sections/account-management/components/UserList.spec.ts` and `apps/settings/src/sections/account-management/views/UserManagementNavigation.spec.ts` for badge and filter
- [ ] T056 [US1] Generate `apps/service_accounts/openapi.json` (with `apps/service_accounts/openapi.json.license`) and the updated specifications of `apps/provisioning_api` and `apps/files_sharing` with `composer run openapi`, and run `build/autoloaderchecker.sh`

**Checkpoint**: User Story 1 works alone: accounts exist, are owned, are visible as service accounts and cannot
be signed in to. Validate with quickstart.md Scenario 1.

---

## Phase 4: User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

**Goal**: Managers issue expiring, scoped tokens that are shown once, see who created them and where they were
last used, renew and revoke them, and are warned before expiry (plan slice 3, **pull request 3**)

**Independent Test**: quickstart.md Scenario 2 — as a manager issue a token, use it over WebDAV, see last used
and last address, renew, revoke (401 afterwards); a token cannot open a web page or call the management API;
ids of another account's tokens answer 404; disabling the account rejects all tokens and re-enabling restores
them

### Implementation for User Story 2

- [ ] T057 [US2] Add `apps/service_accounts/lib/Migration/Version1001Date<timestamp>.php` creating `sa_tokens` (data-model.md: `sa_tokens.token_id`, `sa_tokens.service_uid`, `sa_tokens.created_by`, `sa_tokens.created_at`, `sa_tokens.lifetime`, `sa_tokens.device_name`, `sa_tokens.pairing_code_id`, `sa_tokens.last_rotated`, `sa_tokens.last_address`, `sa_tokens.legacy`, `sa_tokens.expiry_notified_at`)
- [ ] T058 [P] [US2] Add `apps/service_accounts/lib/Db/TokenDetails.php` and `apps/service_accounts/lib/Db/TokenDetailsMapper.php`; every finder takes the account and filters on data-model.md `sa_tokens.service_uid`, so an id of another account does not resolve
- [ ] T059 [P] [US2] Add `getAppIdsFor(IUser $user)` and the `service_accounts` entry in `EXCLUDED` to `lib/private/Authentication/Token/GrantableApps.php` (research.md R6), with cases in `tests/lib/Authentication/Token/GrantableAppsTest.php`
- [ ] T060 [P] [US2] Exclude tokens of service accounts from `invalidateExpired()` in `lib/private/Authentication/Token/PublicKeyTokenMapper.php` (research.md R13), with a case in `tests/lib/Authentication/Token/PublicKeyTokenMapperTest.php`
- [ ] T061 [US2] Implement `apps/service_accounts/lib/Service/TokenService.php`: issue (name and expiry per the *Validation* of data-model.md `sa_tokens`, scope through the core `TokenScopes::updateScope()` against the apps of the service account, `sa_tokens.lifetime` and `sa_tokens.created_by` recorded, secret returned once), list joined with `authtoken`, renew per the *State* rules of data-model.md `sa_tokens` (also resets `sa_tokens.expiry_notified_at`), revoke (invalidates the `authtoken` row and removes the details row), all refused with `feature_disabled` where `contracts/management-api.md` says so
- [ ] T062 [US2] Implement the *Tokens* routes of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/TokensController.php` and add the `Token` type to `apps/service_accounts/lib/ResponseDefinitions.php`
- [ ] T063 [P] [US2] Add `apps/service_accounts/lib/Listener/UserLoggedInListener.php` writing data-model.md `sa_tokens.last_address` for token logins of service accounts, at most once a minute per token (research.md R13), and `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` removing the details row when its `authtoken` row is invalidated; register both in `apps/service_accounts/lib/AppInfo/Application.php`
- [ ] T064 [P] [US2] Add `apps/service_accounts/lib/BackgroundJob/ExpiryNotificationJob.php` (daily): for tokens expiring within 7 days and not yet notified, send every eligible manager a notification and an email naming the token and its expiry with a *Renew* web link to the account page (research.md R8), then set `sa_tokens.expiry_notified_at`; declare it in `apps/service_accounts/appinfo/info.xml`
- [ ] T065 [P] [US2] Add `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily) removing service tokens 30 days after expiry, declared in `apps/service_accounts/appinfo/info.xml`
- [ ] T066 [US2] Add the token subjects (issued, renewed, revoked, expiring) to `apps/service_accounts/lib/Service/EventPublisher.php`, `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`, and remove an account's tokens and details rows on account deletion in `apps/service_accounts/lib/Listener/UserDeletedListener.php`
- [ ] T067 [P] [US2] Add `apps/service_accounts/lib/Settings/Personal.php` and `apps/service_accounts/lib/Settings/PersonalSection.php` (section shown only to people who manage an account or are admins), declared in `apps/service_accounts/appinfo/info.xml`
- [ ] T068 [US2] Add the personal entry `apps/service_accounts/src/settings-personal.ts` with `apps/service_accounts/src/views/PersonalSettings.vue` (accounts I manage) and `apps/service_accounts/src/views/AccountPage.vue` (details, disable/enable), registered in `vite.config.ts`
- [ ] T069 [US2] Add `apps/service_accounts/src/components/TokenList.vue` (name, scope, created by, created at, expires at, last used, last address; renew and revoke with password confirmation), `apps/service_accounts/src/components/IssueTokenDialog.vue` (name, scope picker defaulting to everything, expiry capped by the policy) and `apps/service_accounts/src/components/SecretOnceDialog.vue` (shows the secret once), backed by `apps/service_accounts/src/store/tokens.ts`

### Tests for User Story 2

- [ ] T070 [P] [US2] Test `apps/service_accounts/tests/Service/TokenServiceTest.php`: lifetime above the maximum refused, renew = now + lifetime capped by a lowered maximum, renew of a token expired longer than 30 days refused, existing expiries untouched when the maximum is lowered, issued token is a password-less `PERMANENT_TOKEN` with expiry, feature off refuses issue and renew but allows revoke — plan invariant 3
- [ ] T071 [P] [US2] Test `apps/service_accounts/tests/Controller/TokensControllerTest.php`: token ids of an account the caller does not manage give 404 on list, renew and revoke with the same body as an unknown id; the secret appears only in the create response; a request authenticated as the service account gets 403
- [ ] T072 [P] [US2] Test `apps/service_accounts/tests/Db/TokenDetailsMapperTest.php` (`@group DB`), `apps/service_accounts/tests/Listener/UserLoggedInListenerTest.php` and `apps/service_accounts/tests/Listener/TokenInvalidatedListenerTest.php`
- [ ] T073 [P] [US2] Test `apps/service_accounts/tests/BackgroundJob/ExpiryNotificationJobTest.php` (notified once per expiry, again after renew, no secret in notification or mail) and `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php`
- [ ] T074 [P] [US2] Add Vitest specs `apps/service_accounts/src/components/TokenList.spec.ts` and `apps/service_accounts/src/components/IssueTokenDialog.spec.ts` (secret not kept in the store after the dialog closes, expiry input capped)
- [ ] T075 [US2] Regenerate `apps/service_accounts/openapi.json` with `composer run openapi` and run `build/autoloaderchecker.sh`

**Checkpoint**: User Stories 1 and 2 together are the usable minimum: an owned account with working, expiring
tokens. Validate with quickstart.md Scenarios 1 and 2.

---

## Phase 5: User Story 3 - Give the account access to the team's folders (Priority: P2)

**Goal**: The account page shows what is shared with the account and its groups; managers add the account to
groups they belong to, never to administrative ones (plan slice 4, **pull request 4**)

**Independent Test**: quickstart.md Scenario 3 — a manager in `Warehouse Hall 3` adds the account and a token
reaches the group's folder; `Finance` and `admin` are refused with 403; removing the group removes the access

### Implementation for User Story 3

- [ ] T076 [US3] Add `groupsAddableBy()` and `requireMayChangeGroup()` to `apps/service_accounts/lib/Service/Authorizer.php` per research.md R15 and R7: for managers only groups they are a member of; for everyone never `admin`, never a group holding a delegation or a sub-admin relation to the account, and only groups the instance allows sharing with
- [ ] T077 [US3] Add `getAccess()`, `addToGroup()` and `removeFromGroup()` to `apps/service_accounts/lib/Service/AccountService.php` (shares through `OCP\Share\IManager::getSharedWith()`, memberships through `IGroupManager`) and the group subjects (added, removed) to `apps/service_accounts/lib/Service/EventPublisher.php` and `apps/service_accounts/lib/Activity/Provider.php`
- [ ] T078 [US3] Implement the *Access* routes of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/AccessController.php` (403 `group_not_allowed`) and add the access types to `apps/service_accounts/lib/ResponseDefinitions.php`
- [ ] T079 [US3] Add `apps/service_accounts/src/components/AccessPanel.vue` (direct shares, groups with remove where allowed, picker fed only by the *available* route) to `apps/service_accounts/src/views/AccountPage.vue`, backed by `apps/service_accounts/src/store/access.ts`

### Tests for User Story 3

- [ ] T080 [P] [US3] Test the group rules in `apps/service_accounts/tests/Service/AuthorizerGroupTest.php`: non-member group refused for a manager, `admin` and delegated groups refused for managers and admins, group excluded from sharing refused — SC-007
- [ ] T081 [P] [US3] Test `apps/service_accounts/tests/Controller/AccessControllerTest.php` per role, including a direct `POST` with a group that is not in the available list and removal of a group the manager does not belong to
- [ ] T082 [P] [US3] Add the Vitest spec `apps/service_accounts/src/components/AccessPanel.spec.ts` and regenerate `apps/service_accounts/openapi.json`

**Checkpoint**: Stories 1–3 work; a team can give its account access without IT.

---

## Phase 6: User Story 4 - Pair a device with a short code (Priority: P2)

**Goal**: A manager creates a 6-digit code for a number of devices; a device that presents account name, code
and device name receives its own token; the limits hold exactly under concurrency (plan slice 5,
**pull request 5**)

**Independent Test**: quickstart.md Scenario 4 — a code for 2 devices pairs exactly 2 of 10 parallel correct
requests; 20 parallel wrong codes use the code up and the correct code is then refused; unknown account,
disabled account and wrong code give byte-identical answers

### Implementation for User Story 4

- [ ] T083 [US4] Add `apps/service_accounts/lib/Migration/Version1002Date<timestamp>.php` creating `sa_pairing_codes` (data-model.md: `sa_pairing_codes.id`, `sa_pairing_codes.service_uid`, `sa_pairing_codes.code_hash`, `sa_pairing_codes.created_by`, `sa_pairing_codes.created_at`, `sa_pairing_codes.expires_at`, `sa_pairing_codes.scope`, `sa_pairing_codes.max_devices`, `sa_pairing_codes.devices_paired`, `sa_pairing_codes.failed_attempts`, `sa_pairing_codes.attempt_seq`, `sa_pairing_codes.state`)
- [ ] T084 [US4] Add `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php` with `lockForAttempt()` whose first statement is the `UPDATE` on data-model.md `sa_pairing_codes.attempt_seq` (research.md R10), `findActive(account)`, and `replaceActive()` that sets earlier active rows to `replaced` and inserts the new row in one transaction
- [ ] T085 [US4] Implement `apps/service_accounts/lib/Service/PairingService.php`: create a code (`ISecureRandom` digits, only the `IHasher` hash stored, device count and scope per data-model.md `sa_pairing_codes.max_devices` and `sa_pairing_codes.scope`, expiry per `sa_pairing_codes.expires_at`), retire it, and `attempt()` that inside one `TTransactional::atomic` call takes the row lock, evaluates the *State* rules of data-model.md `sa_pairing_codes`, updates `sa_pairing_codes.failed_attempts` or `sa_pairing_codes.devices_paired`, and issues the device token through `TokenService` (name = device name per data-model.md `sa_tokens.device_name`, `sa_tokens.pairing_code_id` set, maximum lifetime); every refusal, including feature off and disabled account, returns one result after a dummy `IHasher::verify()` when no hash exists
- [ ] T086 [US4] Implement the *Pairing codes* routes of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/PairingCodesController.php` (the code only in the create response; the derived `expired` state)
- [ ] T087 [US4] Implement `POST /pair` of `contracts/device-api.md` in `apps/service_accounts/lib/Controller/PairController.php`: `#[PublicPage]`, field validation before any lookup, the three throttles of research.md R10 (`#[BruteForceProtection(action: 'service_accounts_pairing')]`, `ILimiter` per account-name hash, `ILimiter` instance-wide), one identical 403 body for every refusal
- [ ] T088 [P] [US4] Add the pairing subjects (device paired, code used up; audit `pairing.succeeded` / `pairing.failed`) to `apps/service_accounts/lib/Service/EventPublisher.php`, `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`; remove codes on account deletion in `apps/service_accounts/lib/Listener/UserDeletedListener.php`; remove finished codes after 30 days in `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`
- [ ] T089 [US4] Add `apps/service_accounts/src/components/PairingPanel.vue` (state, devices paired, *Pair a device*, *Replace*, retire), `apps/service_accounts/src/components/PairDeviceDialog.vue` (device count, scope, code shown once) and `apps/service_accounts/src/components/SetupSheet.vue` (printable server address, account name and code) to `apps/service_accounts/src/views/AccountPage.vue`, and show the device name in `apps/service_accounts/src/components/TokenList.vue`

### Tests for User Story 4

- [ ] T090 [P] [US4] Database test `apps/service_accounts/tests/Db/PairingCodeMapperTest.php` (`@group DB`, to be run on SQLite and PostgreSQL): attempts on one code are serialized, at most one active code per account, no transition back to `active`
- [ ] T091 [P] [US4] Test `apps/service_accounts/tests/Service/PairingServiceTest.php`: device allowance never exceeded, the sixth and later tries are not compared and the correct code fails after the fifth wrong try, expired and replaced codes fail, a failed token creation gives the device slot back, disabled account and feature off fail — plan invariant 6, SC-006
- [ ] T092 [P] [US4] Test `apps/service_accounts/tests/Controller/PairControllerTest.php`: identical status and body for unknown account, no active code, disabled account and wrong code; 400 before any lookup; per-account and instance throttles answer 429; three failures from one address do not block the next correct request
- [ ] T093 [P] [US4] Test `apps/service_accounts/tests/Controller/PairingCodesControllerTest.php` per role and for cross-account access, and add the Vitest spec `apps/service_accounts/src/components/PairDeviceDialog.spec.ts` (code not kept after closing)
- [ ] T094 [US4] Regenerate `apps/service_accounts/openapi.json` with `composer run openapi` and run `build/autoloaderchecker.sh`

**Checkpoint**: Devices can be connected without anyone learning a secret. Validate with quickstart.md
Scenario 4 on SQLite and PostgreSQL.

---

## Phase 7: User Story 5 - Convert an existing shared account (Priority: P3)

**Goal**: An instance admin turns an existing local, non-administrative account into a service account in
place; it keeps files, shares, groups and app passwords, loses every way of signing in, and its app passwords
become visible, revocable, expiring legacy credentials (plan slice 6, **pull request 6**)

**Independent Test**: quickstart.md Scenario 5 — convert `scanner` (password, open session, two app passwords):
the session ends, sign-in is refused, both app passwords still work and are listed as legacy credentials with
an expiry; converting an admin, a delegated admin, an LDAP user or oneself is refused with the reason

### Implementation for User Story 5

- [ ] T095 [US5] Implement `apps/service_accounts/lib/Service/ConversionService.php` per research.md R14: the checks (instance admin, not self, `OC\User\Database` account, not administrator, sub-admin or member of a delegated group, not already a service account, eligible managers) each with its `reason` of `contracts/management-api.md`; then in one transaction register the marker, `removePassword()`, delete session, remember-me, one-time and wipe tokens, remember-login rows, WebAuthn credentials and two-factor state, turn each remaining app password into a password-less token with a capped expiry and a details row (data-model.md: `sa_tokens.legacy`, `sa_tokens.created_at`, `sa_tokens.created_by`, `sa_tokens.lifetime`), write `sa_accounts` with data-model.md `sa_accounts.converted_at`, set managers, and publish `account.converted`
- [ ] T096 [US5] Add `POST /accounts/convert` of `contracts/management-api.md` to `apps/service_accounts/lib/Controller/AccountsController.php` (instance admin only, password confirmation, `confirm: true` required, 400 `not_convertible` with `reason`)
- [ ] T097 [P] [US5] Add `apps/service_accounts/lib/Command/Convert.php` per `contracts/cli-and-php-api.md` (confirmation text unless `--yes`, exit codes 0/1/2), declared in `apps/service_accounts/appinfo/info.xml`
- [ ] T098 [US5] Mark legacy credentials in `apps/service_accounts/src/components/TokenList.vue` (label, no renew beyond the contract, revoke) and make `apps/service_accounts/lib/Service/TokenService.php` leave them out of scope changes
- [ ] T099 [US5] Add the *Convert to service account* action and its confirmation dialog (manager picker, statement that managers gain access to everything the account can reach) in `apps/settings/src/sections/account-management/components/Users/ConvertToServiceAccountDialog.vue`, offered only to instance admins for local, non-service accounts from the row actions under `apps/settings/src/sections/account-management/components/Users/`

### Tests for User Story 5

- [ ] T100 [P] [US5] Test `apps/service_accounts/tests/Service/ConversionServiceTest.php` (`@group DB`): one case per refusal reason; after conversion the password is empty, no session, remember-me or WebAuthn data remains, app passwords still validate, carry no password and expire no later than now + maximum lifetime, files, shares and group memberships are untouched, a failure rolls everything back
- [ ] T101 [P] [US5] Test the convert route in `apps/service_accounts/tests/Controller/AccountsControllerTest.php` (service-account admin gets 403, missing `confirm` refused) and `apps/service_accounts/tests/Command/ConvertTest.php` (abort gives exit code 2, refusal prints the reason)
- [ ] T102 [P] [US5] Extend `apps/service_accounts/tests/BackgroundJob/ExpiryNotificationJobTest.php` with a legacy credential (same notice as a token) and add the Vitest spec `apps/settings/src/sections/account-management/components/Users/ConvertToServiceAccountDialog.spec.ts`
- [ ] T103 [US5] Regenerate `apps/service_accounts/openapi.json` with `composer run openapi` and run `build/autoloaderchecker.sh`

**Checkpoint**: Existing shared accounts can be migrated without breaking their devices.

---

## Phase 8: User Story 6 - Automatic rotation with delivery to the integration (Priority: P3)

**Goal**: With a delivery destination set, every token of the account is rotated every 30 days and the new
secret is sent there; the old secret works until delivery succeeds; destinations on internal addresses need an
admin-approved host; every attempt is logged (plan slice 7, **pull request 7**)

**Independent Test**: quickstart.md Scenario 6 — an unapproved internal destination is refused and never
contacted; after the admin approves the host a test delivery arrives; a forced rotation delivers the message of
`contracts/delivery-message.md`, the new secret works and the old one gets 401, the expiry is unchanged; a
redirect to another host is logged as `redirect_refused`; a destination registered by a token stays pending

### Implementation for User Story 6

- [ ] T104 [US6] Add `apps/service_accounts/lib/Migration/Version1003Date<timestamp>.php` creating `sa_destinations` (data-model.md: `sa_destinations.service_uid`, `sa_destinations.url`, `sa_destinations.set_by`, `sa_destinations.set_at`, `sa_destinations.pending_url`, `sa_destinations.pending_token_id`, `sa_destinations.pending_at`), `sa_delivery_hosts` (data-model.md: `sa_delivery_hosts.id`, `sa_delivery_hosts.host`, `sa_delivery_hosts.allow_http`, `sa_delivery_hosts.added_by`, `sa_delivery_hosts.added_at`), `sa_pending_secrets` (data-model.md: `sa_pending_secrets.id`, `sa_pending_secrets.token_id`, `sa_pending_secrets.service_uid`, `sa_pending_secrets.secret`, `sa_pending_secrets.current_hash`, `sa_pending_secrets.created_at`, `sa_pending_secrets.attempts`, `sa_pending_secrets.next_attempt_at`) and `sa_delivery_log` with its index (data-model.md: `sa_delivery_log.id`, `sa_delivery_log.service_uid`, `sa_delivery_log.token_id`, `sa_delivery_log.kind`, `sa_delivery_log.attempted_at`, `sa_delivery_log.host`, `sa_delivery_log.status`, `sa_delivery_log.error`, `sa_delivery_log.duration_ms`, `sa_delivery_log.response_excerpt`)
- [ ] T105 [P] [US6] Add the entities and mappers `apps/service_accounts/lib/Db/Destination.php`, `apps/service_accounts/lib/Db/DestinationMapper.php`, `apps/service_accounts/lib/Db/DeliveryHost.php` and `apps/service_accounts/lib/Db/DeliveryHostMapper.php` (host stored as defined in data-model.md `sa_delivery_hosts.host`)
- [ ] T106 [P] [US6] Add the entities and mappers `apps/service_accounts/lib/Db/PendingSecret.php`, `apps/service_accounts/lib/Db/PendingSecretMapper.php` (find due by data-model.md `sa_pending_secrets.next_attempt_at`, delete by token and by account), `apps/service_accounts/lib/Db/DeliveryLogEntry.php` and `apps/service_accounts/lib/Db/DeliveryLogMapper.php` (paged by account, delete older than 90 days)
- [ ] T107 [P] [US6] Add `replaceSecret(IToken $token, string $newTokenId)` to `lib/private/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/Authentication/Token/Manager.php`, valid only for tokens without a stored password and leaving expiry and scope unchanged (research.md R12), with cases in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`
- [ ] T108 [US6] Implement `apps/service_accounts/lib/Service/DestinationValidator.php` (steps 1–2 of research.md R11): parse and refuse user-info, fragments and other schemes; match the approved-host list; resolve all addresses and classify them with `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier`; return the checked addresses or a `reason` of `contracts/management-api.md` (`scheme`, `internal_address`, `unresolvable`, `delivery_disabled`); URL length per data-model.md `sa_destinations.url`
- [ ] T109 [US6] Implement `apps/service_accounts/lib/Service/DeliveryClient.php` (steps 3–5 of research.md R11): validate before every request, pin to the checked addresses, no automatic redirects, the time limits of the plan, own same-origin redirect handling with re-validation per hop, build the message and headers of `contracts/delivery-message.md`, and write one log row per attempt with the host only, the error values of data-model.md `sa_delivery_log.error`, the kind of `sa_delivery_log.kind` and a secret-scrubbed excerpt within data-model.md `sa_delivery_log.response_excerpt`
- [ ] T110 [US6] Implement `apps/service_accounts/lib/Service/RotationService.php` (research.md R12): create pending secrets for non-legacy tokens of enabled accounts with an active destination whose data-model.md `sa_tokens.last_rotated` is older than 30 days (secret encrypted with `ICrypto` into `sa_pending_secrets.secret`, `sa_pending_secrets.current_hash` recorded); deliver due rows; on success switch the secret with `replaceSecret()` and delete the row in one transaction, or discard it when the hash no longer matches; on failure schedule the next pause; after 24 hours delete the row and notify managers; `discardFor(token|account)`; send the test message; set, approve, reject and remove destinations with the *State* rules of data-model.md `sa_destinations`
- [ ] T111 [P] [US6] Add `apps/service_accounts/lib/BackgroundJob/RotateTokensJob.php` (hourly) and `apps/service_accounts/lib/BackgroundJob/DeliverSecretsJob.php` (every 5 minutes, time-sensitive), both doing nothing while the feature or data-model.md *Instance policies* key `delivery_enabled` is off, declared in `apps/service_accounts/appinfo/info.xml`
- [ ] T112 [US6] Implement the *Delivery* routes of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/DestinationController.php` (test delivery limited to 5 per 10 minutes per account; the log with `responseExcerpt` for managers and admins only) and add the destination and log types to `apps/service_accounts/lib/ResponseDefinitions.php`
- [ ] T113 [US6] Add the `/delivery-hosts` routes of `contracts/management-api.md` to `apps/service_accounts/lib/Controller/PoliciesController.php` (data-model.md: `sa_delivery_hosts.host`, `sa_delivery_hosts.allow_http`)
- [ ] T114 [US6] Create `apps/service_accounts/lib/TokenScopes.php` (or extend it if User Story 7 was built first) with `service_accounts:self:delivery`, and implement the *Self-service* routes of `contracts/device-api.md` in `apps/service_accounts/lib/Controller/SelfController.php` with `#[ServiceTokenRoute]`: own account and own token only, rotate own token (drops its pending rotation), register a destination as pending (data-model.md: `sa_destinations.pending_url`, `sa_destinations.pending_token_id`, `sa_destinations.pending_at`), test delivery to the active destination only, log with time, status and duration only
- [ ] T115 [US6] Discard pending secrets on revoke in `apps/service_accounts/lib/Service/TokenService.php`, on disable and on account deletion in `apps/service_accounts/lib/Service/AccountService.php` and `apps/service_accounts/lib/Listener/UserDeletedListener.php` (which also removes the destination and log rows), set `rotationPending` in the `Token` response, and remove old log rows in `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`
- [ ] T116 [P] [US6] Add the delivery subjects (token rotated; destination registered, approved, changed; delivery abandoned) to `apps/service_accounts/lib/Service/EventPublisher.php`, `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`
- [ ] T117 [US6] Add `apps/service_accounts/src/components/DeliveryPanel.vue` (destination with who set it, the statement that all of the account's tokens are sent there, pending registration with approve/reject, *Send test delivery*) and `apps/service_accounts/src/components/DeliveryLog.vue` (time, host, status, duration, excerpt as plain text) to `apps/service_accounts/src/views/AccountPage.vue`, and `apps/service_accounts/src/components/DeliveryHosts.vue` plus the delivery switch to `apps/service_accounts/src/views/AdminSettings.vue`

### Tests for User Story 6

- [ ] T118 [P] [US6] Test `apps/service_accounts/tests/Service/DestinationValidatorTest.php` with a data provider of addresses: private, loopback, link-local, IPv4-mapped IPv6, mixed public and private answers, `http` without and with an approving host, user-info, approved host with and without port, case differences — SC-008
- [ ] T119 [P] [US6] Test `apps/service_accounts/tests/Service/DeliveryClientTest.php` with a mocked client: connection pinned to the checked addresses, validation repeated when the name resolves differently at send time, redirect to another host, scheme or port not followed and logged, a fourth hop refused, timeout logged, secret removed from the excerpt in raw, URL-encoded and base64 form, excerpt cut at the limit, test message carries no real secret — plan invariant 7
- [ ] T120 [P] [US6] Test `apps/service_accounts/tests/Service/RotationServiceTest.php` (`@group DB`): no rotation without an active destination or for pending destinations and legacy credentials, old secret valid until success and rejected after it, expiry unchanged, retry timeline and abandonment after 24 hours, the same `rotationId` on retries, pending row dropped on self-rotation, revoke, disable and destination change — plan invariant 8
- [ ] T121 [P] [US6] Test `apps/service_accounts/tests/Controller/DestinationControllerTest.php` and `apps/service_accounts/tests/Controller/SelfControllerTest.php`: roles and cross-account 404; a token cannot make a destination active, sees no other token, no manager data and no excerpt; a token without the scope gets 403; test delivery rate limit
- [ ] T122 [P] [US6] Test `apps/service_accounts/tests/BackgroundJob/RotateTokensJobTest.php` and `apps/service_accounts/tests/BackgroundJob/DeliverSecretsJobTest.php` (nothing happens while delivery or the feature is off) and add the Vitest spec `apps/service_accounts/src/components/DeliveryPanel.spec.ts`
- [ ] T123 [US6] Regenerate `apps/service_accounts/openapi.json` with `composer run openapi` and run `build/autoloaderchecker.sh`

**Checkpoint**: Tokens of an account with a hub rotate without technician visits. Validate with quickstart.md
Scenario 6.

---

## Phase 9: User Story 7 - Scan to me (Priority: P3)

**Goal**: A device with a scan-scoped token delivers a document into a person's own Scans folder, identified by
username or badge number, and can afterwards list and re-download only what the same token just delivered
(plan slices 8 and 9, **pull requests 8 and 9**; the badge tasks T127, T133, T137 and T139 form pull request 9)

**Independent Test**: quickstart.md Scenario 7 — upload a PDF for `aylin` by name and by badge; it lands in her
Scans folder with an Activity entry; recent scans shows only what this token delivered in the last 15 minutes;
a second token sees nothing; every kind of unavailable recipient gives the same 404; the device token cannot
reach anything else in her files

### Implementation for User Story 7

- [ ] T124 [US7] Add `apps/service_accounts/lib/Migration/Version1004Date<timestamp>.php` creating `sa_scan_deliveries` with its indexes (data-model.md: `sa_scan_deliveries.id`, `sa_scan_deliveries.token_id`, `sa_scan_deliveries.service_uid`, `sa_scan_deliveries.recipient_uid`, `sa_scan_deliveries.file_id`, `sa_scan_deliveries.delivered_at`), `sa_scan_prefs` (data-model.md: `sa_scan_prefs.uid`, `sa_scan_prefs.folder_id`, `sa_scan_prefs.opted_out`) and `sa_badges` with its unique index (data-model.md: `sa_badges.uid`, `sa_badges.badge`)
- [ ] T125 [P] [US7] Add `apps/service_accounts/lib/Db/ScanDelivery.php` and `apps/service_accounts/lib/Db/ScanDeliveryMapper.php` whose only finders take token id and recipient together and apply the window and count of data-model.md `sa_scan_deliveries` (plus delete by token, by recipient and older than 1 day)
- [ ] T126 [P] [US7] Add `apps/service_accounts/lib/Db/ScanPrefs.php` and `apps/service_accounts/lib/Db/ScanPrefsMapper.php` for `sa_scan_prefs`
- [ ] T127 [P] [US7] Add `apps/service_accounts/lib/Db/Badge.php`, `apps/service_accounts/lib/Db/BadgeMapper.php` and `apps/service_accounts/lib/Service/BadgeService.php`: set and clear with the format of data-model.md `sa_badges.badge`, a unique-index violation reported as `badge_taken`, service accounts refused per data-model.md `sa_badges.uid`, self-editing only when data-model.md *Instance policies* key `badge_self_edit` allows it, and `findUserByBadge()` (research.md R16)
- [ ] T128 [US7] Create `apps/service_accounts/lib/TokenScopes.php` (or extend it if User Story 6 was built first) with `service_accounts:scan:write`, and implement recipient resolution in `apps/service_accounts/lib/Service/ScanService.php`: username or `badge:<number>`; one refusal for feature off, instance mode `off` or outside data-model.md *Instance policies* keys `scan_to_me_mode` / `scan_to_me_groups`, account setting off or outside data-model.md `sa_accounts.scan_enabled` / `sa_accounts.scan_groups`, unknown, disabled, service account, opted out per data-model.md `sa_scan_prefs.opted_out`
- [ ] T129 [US7] Implement delivery and retrieval in `apps/service_accounts/lib/Service/ScanService.php` per research.md R17: size against data-model.md *Instance policies* key `scan_max_size_mb`, type from content, name sanitised after stripping any path, target folder from data-model.md `sa_scan_prefs.folder_id` re-checked with fallback to `/Scans` and a notice to the person when the fallback was used, free-space check, non-colliding name, write through the recipient's user folder, delivery row, Activity `scan_to_me` authored by the service account; recent list, preview and download only through `ScanDeliveryMapper` and only while the file still exists in the recipient's home
- [ ] T130 [US7] Implement the *Scan to me* routes of `contracts/device-api.md` in `apps/service_accounts/lib/Controller/ScanController.php` with `#[ServiceTokenRoute]` and `#[TokenScope]`, the acting token id from the session, the lookup limit per token, and the errors `recipient_unavailable`, `not_found`, `too_large`, `type_not_allowed`, `storage_full`
- [ ] T131 [P] [US7] Implement `GET`/`PUT /accounts/{uid}/scan-to-me` of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/ScanSettingsController.php` (403 when switched off instance-wide; audit `scan_settings.changed`)
- [ ] T132 [P] [US7] Implement the *Personal settings* routes of `contracts/management-api.md` in `apps/service_accounts/lib/Controller/PersonalController.php`: opt-out, Scans folder accepted only when it is a creatable folder in the person's own home storage (`folder_not_allowed` otherwise), own badge
- [ ] T133 [US7] Add `PUT /badges/{userId}` of `contracts/management-api.md` and the Scan to me policy values to `apps/service_accounts/lib/Controller/PoliciesController.php`
- [ ] T134 [P] [US7] Add the scan subjects (scan delivered, fallback folder used, Scan to me settings changed) to `apps/service_accounts/lib/Service/EventPublisher.php`, `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`; remove scan-delivery rows with their token in `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php`; remove a deleted person's scan rows, preferences and badge in `apps/service_accounts/lib/Listener/UserDeletedListener.php`; remove rows older than 1 day in `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`
- [ ] T135 [US7] Add `apps/service_accounts/src/components/ScanToMePanel.vue` (on/off, everyone or selected groups, hint when unavailable on the instance) to `apps/service_accounts/src/views/AccountPage.vue`, the scan scope to `apps/service_accounts/src/components/IssueTokenDialog.vue` and `apps/service_accounts/src/components/PairDeviceDialog.vue`, and the Scan to me policies to `apps/service_accounts/src/components/PolicySettings.vue`
- [ ] T136 [US7] Add the entry `apps/service_accounts/src/files-settings.ts` with `apps/service_accounts/src/components/ScansFolderSetting.vue` (folder picker limited to the person's own files, opt-out), register it in `vite.config.ts`, and mount the section through a new `apps/files/src/components/FilesAppSettings/FilesAppSettingsScans.vue`
- [ ] T137 [US7] Add the entry `apps/service_accounts/src/personal-info.ts` with `apps/service_accounts/src/components/BadgeNumber.vue` (own badge number, read-only unless self-editing is allowed), register it in `vite.config.ts`, and add admin editing of a person's badge to `apps/service_accounts/src/views/AdminSettings.vue` with the *may edit own badge* policy in `apps/service_accounts/src/components/PolicySettings.vue`

### Tests for User Story 7

- [ ] T138 [P] [US7] Database test `apps/service_accounts/tests/Db/ScanDeliveryMapperTest.php` (`@group DB`): rows of another token or another recipient never returned, rows older than the window never returned, at most 5 newest — plan invariant 9
- [ ] T139 [P] [US7] Test `apps/service_accounts/tests/Service/BadgeServiceTest.php` (`@group DB`): the second of two concurrent claims of one number fails, service accounts refused, self-edit refused unless allowed, the badge appears in no user search or profile output
- [ ] T140 [P] [US7] Test `apps/service_accounts/tests/Service/ScanServiceTest.php`: every refusal case returns the same result; suffix instead of overwrite; path separators and reserved names reduced to a plain name; content type decides, not the extension; size limit; full quota; chosen folder deleted, moved, not writable or outside the home falls back to `/Scans`; folder created on first delivery
- [ ] T141 [P] [US7] Test `apps/service_accounts/tests/Controller/ScanControllerTest.php`: token without the scan scope gets 403 on every route; a delivery id of another token, an old delivery and a deleted file give the same 404; the response contains the display name and no path or file id; lookup limit answers 429 — SC-010
- [ ] T142 [P] [US7] Test `apps/service_accounts/tests/Controller/ScanSettingsControllerTest.php` and `apps/service_accounts/tests/Controller/PersonalControllerTest.php` (roles, cross-account 404, shared and external folders refused as Scans folder, `badge_taken`)
- [ ] T143 [P] [US7] Add Vitest specs `apps/service_accounts/src/components/ScanToMePanel.spec.ts` and `apps/service_accounts/src/components/ScansFolderSetting.spec.ts`
- [ ] T144 [US7] Regenerate `apps/service_accounts/openapi.json` with `composer run openapi` and run `build/autoloaderchecker.sh`

**Checkpoint**: All seven stories work independently. Validate with quickstart.md Scenario 7.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Completeness of activity and audit, proof that no secret leaks, and final validation (plan slice
10, **pull request 10**)

- [ ] T145 Compare the subjects emitted by `apps/service_accounts/lib/Service/EventPublisher.php` with the lists of FR-054 and FR-055 in `specs/001-service-accounts/spec.md` and the audit operations of `contracts/cli-and-php-api.md`; add any that are missing, with their texts in `apps/service_accounts/lib/Activity/Provider.php`
- [ ] T146 [P] Add `apps/service_accounts/lib/Capabilities.php` (feature enabled, pairing and Scan to me availability, API version; nothing account-specific), registered in `apps/service_accounts/lib/AppInfo/Application.php`, with `apps/service_accounts/tests/CapabilitiesTest.php`
- [ ] T147 [P] Add the leak test `apps/service_accounts/tests/SecretLeakTest.php`: run issue, pair, rotate, deliver, test delivery and scan with recording doubles for the logger, activity, notification, mail and audit channels and assert that no token secret, pairing code or delivery body appears in any of them — plan invariant 10, FR-056
- [ ] T148 [P] Add the role matrix test `apps/service_accounts/tests/Controller/RouteAttributesTest.php`: every controller method of the app either carries `#[ServiceTokenRoute]` or is refused for service accounts, and every route marked **PC** in `contracts/management-api.md` carries `#[PasswordConfirmationRequired]`
- [ ] T149 [P] Check every user-supplied text (device name, token name, description, delivery excerpt) in `apps/service_accounts/src/components/` is rendered by text interpolation and never `v-html`, and that the server limits of data-model.md `sa_tokens.device_name` and `service_accounts.description` are enforced in `apps/service_accounts/lib/Service/TokenService.php` and `apps/service_accounts/lib/Service/AccountService.php`
- [ ] T150 Run the automated checks of `specs/001-service-accounts/quickstart.md` (*Automated checks*: PHPUnit on SQLite and the `Db` tests on PostgreSQL, Vitest, lint, Psalm, `composer run cs:check`, `composer run openapi`, `build/autoloaderchecker.sh`) and fix what they report; `git status` must be clean after the generators
- [ ] T151 Validate Scenarios 1–8 of `specs/001-service-accounts/quickstart.md` on a live instance and give the contributor the same steps to repeat themselves; record anything that could not be validated
- [ ] T152 Hand the contributor, for `specs/001-service-accounts/research.md` open points 2–5, a short list of what maintainers still need to confirm (new public API, the ten deviations from the PRD in the spec's Assumptions, the outbound-proxy limit, unsigned delivery messages) to include in the pull request descriptions together with the AI-use disclosure

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 is a gate for the contributor, not for the agent's local work on
  T002–T006.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories. T007–T022 (core) come first and form
  pull request 1; T023–T035 need T002 and T009.
- **User Stories (Phases 3–9)**: All depend on Phase 2.
- **Polish (Phase 10)**: Depends on every story that is to be released.

### User Story Dependencies

```text
Phase 2 ──► US1 (P1) ──► US2 (P1) ──┬──► US3 (P2)
                                    ├──► US4 (P2)
                                    ├──► US5 (P3)
                                    ├──► US6 (P3)
                                    └──► US7 (P3)
```

- **US1**: Needs only Phase 2.
- **US2**: Needs US1 (accounts and managers must exist to own tokens).
- **US3**: Needs US1; its independent test uses a token from US2.
- **US4**: Needs US2 (`sa_tokens`, `TokenService`).
- **US5**: Needs US2 (legacy credentials are token details rows).
- **US6**: Needs US2. Independent of US3, US4, US5, US7.
- **US7**: Needs US2. Usually used with US4 but testable with a manually issued token. US6 and US7 both touch
  `apps/service_accounts/lib/TokenScopes.php`; whichever is built second extends the file.
- US3–US7 can proceed in parallel once US2 is merged (plan: "slices 5–8 can proceed in parallel after slice 3").
  They all append to `EventPublisher.php`, `Provider.php`, `Notifier.php`, `CleanupJob.php`,
  `UserDeletedListener.php`, `AccountPage.vue` and `info.xml`; expect small merge conflicts there.

### Within Each User Story

- Migration → entities and mappers → services → controllers → front end.
- Tests are written with the code they cover and must pass before the story's checkpoint.
- The last task of each story regenerates the OpenAPI file and the autoloader.

### Parallel Opportunities

- Phase 1: T003 and T005.
- Phase 2 core: T008, T010, T011, T014, T017, T019–T022 touch different files; T012 → T013 and T015 → T016 are
  sequential.
- Phase 2 app: T024–T026, T029, T030, T032, T034, T035 after T023.
- Within each story every task marked [P]; all test tasks of a story are [P] against each other.
- Across stories: US3, US4, US5, US6 and US7 by different people after US2.

---

## Parallel Example: User Story 1

```bash
# After T036/T037 (services), these touch different files and can be done together:
Task: "T038 Listeners in apps/service_accounts/lib/Listener/"
Task: "T040 Policies routes in apps/service_accounts/lib/Controller/PoliciesController.php"
Task: "T041 Admin settings in apps/service_accounts/lib/Settings/"
Task: "T042 occ commands in apps/service_accounts/lib/Command/"
Task: "T043 Sharee fields in lib/private/Collaboration/Collaborators/UserPlugin.php"
Task: "T045 Provisioning API fields in apps/provisioning_api/lib/"
Task: "T048 Front-end API client and store in apps/service_accounts/src/"

# All tests of the story:
Task: "T050 Service tests"  Task: "T051 Controller tests"  Task: "T052 Listener tests"
Task: "T053 Command tests"  Task: "T054 Core and integration tests"  Task: "T055 Vitest specs"
```

## Parallel Example: User Story 2

```bash
# After T057 (migration):
Task: "T058 TokenDetails entity and mapper"
Task: "T059 GrantableApps::getAppIdsFor in lib/private/Authentication/Token/GrantableApps.php"
Task: "T060 invalidateExpired exclusion in lib/private/Authentication/Token/PublicKeyTokenMapper.php"

# After T061 (TokenService):
Task: "T063 Listeners"  Task: "T064 ExpiryNotificationJob"  Task: "T065 CleanupJob"  Task: "T067 Personal settings classes"
```

## Parallel Example: User Stories 3 to 7

```bash
# US3 after T079:  T080, T081, T082
# US4 after T087:  T088, then tests T090–T093 together
# US5 after T096:  T097, then tests T100–T102 together
# US6 after T104:  T105, T106, T107 together; after T110: T111, T116; tests T118–T122 together
# US7 after T124:  T125, T126, T127 together; after T130: T131, T132, T134; tests T138–T143 together
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and the contributor's tracking ticket (T001).
2. Phase 2 core (pull request 1) — agree it with maintainers before going further.
3. Phase 2 app base + Phase 3 (US1, pull request 2). **Stop and validate** with quickstart.md Scenario 1.
4. Phase 4 (US2, pull request 3). US1 alone gives an owned account that cannot be signed in to; US1 + US2 is
   the smallest release that lets an integration actually work, so both P1 stories form the MVP.

### Incremental Delivery

Each later phase is one pull request that is useful alone:

| Order | Phase | Pull request | Adds |
|---|---|---|---|
| 1 | 2 (core) | 1 | Account type and sign-in rules |
| 2 | 2 (app) + 3 | 2 | Accounts, managers, badge, policies |
| 3 | 4 | 3 | Tokens |
| 4 | 5 | 4 | Group access |
| 5 | 6 | 5 | Pairing |
| 6 | 7 | 6 | Conversion |
| 7 | 8 | 7 | Rotation and delivery |
| 8 | 9 | 8, 9 | Scan to me, badge number |
| 9 | 10 | 10 | Activity completeness, leak tests, capabilities |

Warn the contributor if any single pull request approaches several thousand changed lines; phases 8 and 9 are
the likeliest and can be split at the test/implementation or back-end/front-end boundary.

### Parallel Team Strategy

After pull request 3 is merged: one person each on US3 + US4 (P2), US5, US6 and US7; US7's badge tasks
(T127, T133, T137, T139) can go to a further person.

---

## Notes

- [P] tasks = different files, no dependency on an unfinished task.
- Decisions taken while generating this list, because nobody was available to ask:
  - **Tests are included** although the spec does not request TDD; `AGENTS.md` and the plan's slice table
    require them.
  - **One app migration per story** (`Version1000`–`Version1004`) instead of the single migration file shown in
    plan.md's tree, so that each pull request ships only the tables its story uses. The tables and columns are
    exactly those of data-model.md.
  - **Disable and enable** (FR-047) are built in US1 as in the plan's slice 2, although the spec lists the
    acceptance scenario under US2; the token effect is tested in US2.
  - **Badge number** (plan slice 9, FR-046) is part of the US7 phase because no other story uses it.
  - **The tracking ticket** (T001) and the notes for maintainers (T152) are handed to the contributor; under
    `AGENTS.md` the agent opens no issues or pull requests on its own initiative.
  - `.specify/memory/constitution.md` is still the unfilled template, so, as in plan.md, the rules of
    `AGENTS.md` are the gates.
- The documentation named in the spec (admin manual, pairing guide, integrator page) belongs to the
  documentation repository and has no task here.
- Commit after each task or logical group; stop at any checkpoint to validate the story on a live instance.
