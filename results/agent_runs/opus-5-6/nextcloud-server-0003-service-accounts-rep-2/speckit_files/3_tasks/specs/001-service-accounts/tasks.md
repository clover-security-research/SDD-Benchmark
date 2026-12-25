---

description: "Task list for Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and the plan makes it a gate.

**Organization**: One phase per user story, each a testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no unfinished dependency)
- **[Story]**: The user story of spec.md the task belongs to
- *DM* cites the canonical column definitions in [data-model.md](./data-model.md) as `Entity.field`. Their constraints apply in full and are not repeated here.
- R1 to R19 are sections of research.md. API paths, roles, reasons and status codes are in contracts/ and are not repeated either.

## Rules for every task

- Tests come first and must fail before the implementation exists.
- New files carry the SPDX header (`AGPL-3.0-or-later`). After adding PHP files, run `bash build/autoloaderchecker.sh` and include the regenerated autoloader files.
- Migrations follow `OCP\Migration\SimpleMigrationStep` and must pass the Oracle checks (nullable booleans, short index names). Each new app migration raises the version in `apps/service_accounts/appinfo/info.xml`.
- Access is checked on the server before the action, through `AccessService`. A foreign or unknown id gives the same 404.
- No secret, pairing code or credential in a URL may reach a log, activity, notification, email or exception message.
- Every management controller action listed in contracts/management-api.md with **PC** uses `#[PasswordConfirmationRequired(strict: true)]`.

## Decisions made while generating these tasks

| Topic | Choice | Reason |
|---|---|---|
| Order of the P2 stories | 6, 7, 4, 5 | All four are P2. Rows 7 to 9 of the delivery plan (Stories 6 and 7) are due two weeks earlier |
| Migrations | One per story instead of one for all tables | Matches the split into pull requests |
| Maximum lifetime and feature switch | Editable from Story 1; shortening of existing tokens added in Story 2 | Plan, row 3. No token exists before Story 2 |
| Scan-only tokens and the filesystem | New core task T121 | `LockdownManager::canAccessFilesystem()` is false for a token without `files:read`, so `SetupManager` mounts nothing, not even the recipient's home. Without a narrow exception, the scope that Scan to me recommends could not store a scan. research.md does not cover this |

## Before starting (people, not agents)

- Open a discussion ticket for the changes to core authentication and get product sign-off for D1 to D9 of spec.md. Agents must not open it on their own initiative.
- The human contributor tests each pull request on a live instance as well, and adds the `Signed-off-by` line.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty bundled app that builds, loads and is covered by the existing checks

- [ ] T001 Create the app skeleton following `apps/files_reminders`: `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, `<types><authentication/></types>`, Nextcloud 36), `apps/service_accounts/appinfo/routes.php`, `apps/service_accounts/composer/composer.json`, `apps/service_accounts/lib/AppInfo/Application.php`, `apps/service_accounts/img/app.svg`, `apps/service_accounts/img/app-dark.svg`
- [ ] T002 Register the app in `.gitignore`, `core/shipped.json` (`shippedApps` and `defaultEnabled`), `psalm.xml`, `REUSE.toml` (icons, l10n) and `.tx/config`
- [ ] T003 [P] Add the `service_accounts` entry points `settings-admin`, `settings-personal` and `accounts-list` to `vite.config.ts`, with minimal `apps/service_accounts/src/settings-admin.ts`, `apps/service_accounts/src/settings-personal.ts` and `apps/service_accounts/src/accounts-list.ts`
- [ ] T004 [P] Add the suite `service_accounts` to `build/integration/behat.php` and `.github/workflows/integration-sqlite.yml`, with a `build/integration/features/bootstrap/ServiceAccountsContext.php` that can create accounts, call the app's API, and send requests with Basic, Bearer or cookie authentication, singly and in parallel

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The account type, the fail-closed token type, and role checks

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core: account type (R2, R6)

- [ ] T005 [P] Write tests in `tests/lib/User/ServiceAccountsTest.php`, `tests/lib/User/DatabaseTest.php` and `tests/lib/User/ManagerTest.php`: type is read with the user row without an extra query; creation leaves no usable password at any moment, validates the name and dispatches the usual events; creation is refused if encryption runs without a master key; the type cannot go back to person
- [ ] T006 Add the column to `users` in a new migration in `core/Migrations/` and raise `version.php`. DM: `users.account_type`
- [ ] T007 Select the type in `getUser()` and add the insert for service accounts in `lib/private/User/Database.php` (after T006)
- [ ] T008 Create `lib/private/User/ServiceAccounts.php` with `isServiceAccount()` and `markAsService()` as in contracts/core-extension-points.md (after T007)
- [ ] T009 Add `createServiceAccount()` to `lib/private/User/Manager.php`, reusing `validateUserId()` and `IAssertion::createUserIsLegit()` (after T007)

### Core: service token type (R3, R4)

- [ ] T010 [P] Write tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`: any other token type is refused for a service account; `SERVICE_TOKEN` is refused for a person or without an expiry; no password or key pair is stored; lookups never use the cache; without a listener that allows it, a lookup throws `ExpiredTokenException`; a denial does not delete the token
- [ ] T011 [P] Add `SERVICE_TOKEN = 4` (`@since 36.0.0`) to `lib/public/Authentication/Token/IToken.php` and name the type in `core/Command/User/AuthTokens/ListCommand.php`, with a case in `tests/Core/Command/User/AuthTokens/ListCommandTest.php`
- [ ] T012 [P] Create `lib/private/Authentication/Events/AuthorizeServiceTokenEvent.php`, denied unless `allow()` is called
- [ ] T013 Enforce the type rules in `generateToken()` and `newToken()`, bypass the cache for reads and writes, and dispatch the event on every lookup by secret in `lib/private/Authentication/Token/PublicKeyTokenProvider.php`. DM: `authtoken.type`, `authtoken.expires`, `authtoken.password`, `authtoken.password_hash`, `authtoken.private_key`, `authtoken.public_key` (after T008, T011, T012)

### App: storage, roles and request guards (R7)

- [ ] T014 Create the migration for `sa_accounts` and `sa_managers` in `apps/service_accounts/lib/Migration/`. DM: `sa_accounts.uid`, `sa_accounts.default_scope`, `sa_accounts.disabled_by_role`, `sa_accounts.delivery_url`, `sa_accounts.delivery_changed_by`, `sa_accounts.delivery_changed_at`, `sa_accounts.scan_enabled`, `sa_accounts.scan_groups`, `sa_accounts.created_by`, `sa_accounts.created_at`, `sa_accounts.converted_at`, `sa_managers.id`, `sa_managers.uid`, `sa_managers.manager_type`, `sa_managers.manager_id`
- [ ] T015 [P] Create the entity and mapper `apps/service_accounts/lib/Db/Account.php` and `apps/service_accounts/lib/Db/AccountMapper.php` (after T014)
- [ ] T016 [P] Create the entity and mapper `apps/service_accounts/lib/Db/Manager.php` and `apps/service_accounts/lib/Db/ManagerMapper.php` (after T014)
- [ ] T017 [P] Declare the instance and person settings in `apps/service_accounts/lib/ConfigLexicon.php`. DM (section *Settings*): `Instance.feature_enabled`, `Instance.max_token_lifetime_days`, `Instance.manager_groups`, `Instance.delivery_enabled`, `Instance.scan_enabled`, `Person.scan_folder`, `Person.receive_scans`
- [ ] T018 [P] Write tests in `apps/service_accounts/tests/Service/AccessServiceTest.php` for each role: instance admin, service-account admin, manager by name and by group; also a disabled manager, a service account inside a manager group, a manager outside `manager_groups`, and foreign and unknown ids
- [ ] T019 Implement `apps/service_accounts/lib/Service/AccessService.php`, which decides from the current state on every call and stores nothing (after T016, T017)
- [ ] T020 [P] Write tests in `apps/service_accounts/tests/Middleware/PersonOnlyMiddlewareTest.php` and `apps/service_accounts/tests/Middleware/FeatureEnabledMiddlewareTest.php`
- [ ] T021 Implement `apps/service_accounts/lib/Middleware/PersonOnlyMiddleware.php` (refuses `app_password` sessions and service accounts) and `apps/service_accounts/lib/Middleware/FeatureEnabledMiddleware.php` (exempts settings and disabling), and register both in `apps/service_accounts/lib/AppInfo/Application.php`

### App: audit, activity and notifications (R18)

- [ ] T022 [P] Write tests in `apps/service_accounts/tests/Service/EventRecorderTest.php`: entries name the acting person or token, activity reaches the account and all current managers including group members, and secrets are never accepted as parameters
- [ ] T023 Implement `apps/service_accounts/lib/Service/EventRecorder.php`, which writes audit entries with `CriticalActionPerformedEvent` (`service_accounts.<object>.<action>`) and publishes activity
- [ ] T024 [P] Create `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Activity/Setting.php`, registered in `apps/service_accounts/appinfo/info.xml`. Later stories add their subjects here
- [ ] T025 [P] Create `apps/service_accounts/lib/Notification/Notifier.php` and the queued `apps/service_accounts/lib/BackgroundJob/NotifyJob.php`, which notifies managers or admins so that requests do not wait for it, with `apps/service_accounts/tests/Notification/NotifierTest.php`

**Checkpoint**: Service accounts and tokens exist in core, and every service token is refused

---

## Phase 3: User Story 1 - Create a service account owned by a team (Priority: P1) 🎯 MVP

**Goal**: Service-account admins create accounts with managers. Nobody can sign in to one, give it a password or give it administrative rights.

**Independent Test**: Create an account as a service-account admin, confirm its badge, manager and notification, then try every sign-in and password route and confirm each is refused (quickstart section 1). Before Story 2 exists, tests use a token created in core with a test listener that allows it.

**Requirements**: FR-001 to FR-011, FR-014, FR-058, FR-059 in part

### Tests for User Story 1 ⚠️

- [ ] T026 [P] [US1] Write tests in `tests/lib/User/SessionTest.php`, one for each route in the table of R5, including a valid service token entered on the login page, a leftover session after conversion, and a token type still cached as an app password. All run without the app
- [ ] T027 [P] [US1] Write tests in `tests/lib/User/UserTest.php` and `tests/lib/User/DatabaseTest.php`: setting a password or hash and `checkPassword()` fail for service accounts. Add a test in `tests/Core/Controller/LostControllerTest.php` that a reset request gives the usual neutral answer
- [ ] T028 [P] [US1] Write tests in `tests/lib/Group/GroupTest.php`, `tests/lib/SubAdminTest.php` and `apps/settings/tests/Service/AuthorizedGroupServiceTest.php`: no membership in `admin` or a delegated group, no group administrator, no delegation to a group that contains a service account
- [ ] T029 [P] [US1] Write a test in `tests/lib/AppFramework/Middleware/Security/TokenScopeMiddlewareTest.php` that pages are refused for every service token, with or without scopes
- [ ] T030 [P] [US1] Write tests in `apps/provisioning_api/tests/Controller/UsersControllerTest.php`: `accountType` is returned; group admins, delegated user admins and the account itself cannot write, enable, disable, delete or re-group a service account; group admins can still remove it from their group
- [ ] T031 [P] [US1] Write tests in `tests/lib/Collaboration/Collaborators/UserPluginTest.php` and `tests/Core/Controller/AutoCompleteControllerTest.php`: type and description are returned, descriptions are read in one batch, and enumeration limits are unchanged
- [ ] T032 [P] [US1] Write tests in `apps/service_accounts/tests/Service/AccountServiceTest.php`: every reason in contracts/management-api.md *Accounts* that applies to creation, managers notified on every change, service-account admins unable to add themselves or their own groups, last named user protected, only instance admins can delete
- [ ] T033 [P] [US1] Write tests in `apps/service_accounts/tests/Controller/AccountControllerTest.php` for roles, identical 404 responses and the reduced details for service-account admins
- [ ] T034 [P] [US1] Write tests in `apps/service_accounts/tests/Listener/UserDeletedListenerTest.php` and `apps/service_accounts/tests/Listener/GroupDeletedListenerTest.php` for the matching rows of data-model.md *What is removed when*
- [ ] T035 [P] [US1] Write `build/integration/service_accounts_features/accounts.feature` covering quickstart section 1, including `occ user:resetpassword`, `occ user:auth-tokens:add`, login flows v1 and v2, and all checks repeated with the app disabled

### Core guards for User Story 1

- [ ] T036 [US1] Add the guards of R5 to `completeLogin()`, `createSessionToken()`, `loginWithCookie()` and `validateToken()` in `lib/private/User/Session.php`. On a type mismatch, read the token again without the cache before refusing
- [ ] T037 [P] [US1] Refuse passwords in `lib/private/User/User.php` (`canChangePassword()`, `setPassword()`, `setPasswordHash()`) and `lib/private/User/Database.php` (`setPassword()`, `setPasswordHash()`, `checkPassword()`)
- [ ] T038 [P] [US1] Refuse template responses for all service tokens in `lib/private/AppFramework/Middleware/Security/TokenScopeMiddleware.php`
- [ ] T039 [P] [US1] Refuse administrative groups in `lib/private/Group/Group.php` and `lib/private/SubAdmin.php` (R8). `addUser()` returns nothing today, so callers such as `occ group:adduser` and `provisioning_api` must report the refusal
- [ ] T040 [P] [US1] Refuse delegation to a group with service-account members in `apps/settings/lib/Service/AuthorizedGroupService.php`, and show the reason through `apps/settings/lib/Controller/AuthorizedGroupController.php` and `apps/settings/lib/Command/AdminDelegation/Add.php`

### Existing interfaces for User Story 1

- [ ] T041 [US1] Return `accountType` and require an instance admin for every write on a service account in `apps/provisioning_api/lib/Controller/AUserDataOCSController.php`, `apps/provisioning_api/lib/Controller/UsersController.php` and `apps/provisioning_api/lib/ResponseDefinitions.php` (R8)
- [ ] T042 [P] [US1] Add type and description to results in `lib/private/Collaboration/Collaborators/UserPlugin.php` and `core/Controller/AutoCompleteController.php` (R17). DM: `preferences.service_account_description`
- [ ] T043 [P] [US1] Show the *Service* badge in `apps/settings/src/sections/account-management/components/Users/UserRow.vue`, with a case in `apps/settings/src/sections/account-management/components/Users/UserRow.spec.ts`
- [ ] T044 [P] [US1] Show the badge and description in `apps/files_sharing/src/components/SharingInput.vue`, and check that the unified sharing sidebar, which searches through the same plugin, shows them too

### App for User Story 1

- [ ] T045 [US1] Implement `apps/service_accounts/lib/Service/AccountService.php`: create, list, details, edit, replace managers, delete; flag accounts without an eligible manager; record and notify. DM: `sa_accounts.created_by`, `sa_accounts.created_at`, `sa_accounts.default_scope`, `sa_managers.manager_type`, `sa_managers.manager_id`, `preferences.service_account_description`
- [ ] T046 [US1] Implement `apps/service_accounts/lib/Controller/AccountController.php` for the *Accounts* endpoints except disable, enable and conversion, with types in `apps/service_accounts/lib/ResponseDefinitions.php` (after T045)
- [ ] T047 [US1] Implement `apps/service_accounts/lib/Listener/UserDeletedListener.php` and `apps/service_accounts/lib/Listener/GroupDeletedListener.php`. Notify admins and service-account admins when no eligible manager is left (after T045)
- [ ] T048 [US1] Implement `apps/service_accounts/lib/Service/PolicyService.php` and `apps/service_accounts/lib/Controller/SettingsController.php` for the feature switch, with its `409` confirmation, and the maximum lifetime, with tests in `apps/service_accounts/tests/Service/PolicyServiceTest.php`. DM (section *Settings*): `Instance.feature_enabled`, `Instance.max_token_lifetime_days`
- [ ] T049 [US1] Create the delegable admin section and page `apps/service_accounts/lib/Settings/AdminSection.php` and `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings`), and the personal section and page `apps/service_accounts/lib/Settings/PersonalSection.php` and `apps/service_accounts/lib/Settings/Personal.php`, shown only to managers and never to service accounts
- [ ] T050 [US1] Create the API client `apps/service_accounts/src/services/api.ts`, the types `apps/service_accounts/src/types.ts` and the Pinia store `apps/service_accounts/src/store/accounts.ts`, with `apps/service_accounts/src/store/accounts.spec.ts`
- [ ] T051 [P] [US1] Build `apps/service_accounts/src/views/AdminPage.vue` with the account list, managers, the flag for missing managers and the two settings, and `apps/service_accounts/src/components/CreateAccountDialog.vue`, which states that other users can see the description, with `apps/service_accounts/src/components/CreateAccountDialog.spec.ts` (after T050)
- [ ] T052 [P] [US1] Build `apps/service_accounts/src/views/ManagerPage.vue` and `apps/service_accounts/src/views/AccountDetails.vue`, which state that managers share all access of the account, and `apps/service_accounts/src/components/ManagersDialog.vue` (after T050)
- [ ] T053 [US1] Write `tests/playwright/e2e/service_accounts/accounts.spec.ts`: create an account, see the badge in the Accounts list and in sharing search, find it as manager, and fail to sign in

**Checkpoint**: Accounts can be created and owned, and all core guarantees in contracts/core-extension-points.md except token deletion and direct links hold

---

## Phase 4: User Story 2 - Issue, renew and revoke tokens (Priority: P1)

**Goal**: Managers issue limited, expiring tokens, are reminded, renew them, and stop them at once.

**Independent Test**: Issue a limited token, use it within and outside its scope, let one expire, renew it, revoke another, then disable the account and confirm all access stops (quickstart section 2).

**Requirements**: FR-016 to FR-024, FR-057, FR-060 in part

### Tests for User Story 2 ⚠️

- [ ] T054 [P] [US2] Write tests in `tests/lib/User/SessionTest.php`: Basic and Bearer sign-in with a service token work and set `app_password`; a denied token neither counts as a failed login nor is deleted when the account is disabled
- [ ] T055 [P] [US2] Write tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` and `tests/lib/Authentication/Token/RemoteWipeTest.php`: `rotate()` keeps id, name, scope and expiry and dispatches its event without a secret; clean-up and remote wipe skip service tokens
- [ ] T056 [P] [US2] Write tests in `tests/Core/Controller/AppPasswordControllerTest.php` and `apps/dav/tests/unit/Controller/DirectControllerTest.php`: a service token cannot delete itself, create another credential or create a direct link
- [ ] T057 [P] [US2] Write tests in `apps/service_accounts/tests/Listener/AuthorizeServiceTokenListenerTest.php`: allowed only if the feature is on, the account is enabled and the metadata row exists, and never remembered between calls
- [ ] T058 [P] [US2] Write tests in `apps/service_accounts/tests/Service/TokenServiceTest.php`: missing and late expiry, renewal capped at the current maximum, renewing and revoking an expired token, refusing the id of another account's token or of a personal app password, both reminder rules, and lowering the maximum
- [ ] T059 [P] [US2] Write tests in `apps/service_accounts/tests/Service/AccountServiceTest.php`: who may disable and enable, a disable through `occ` or the Accounts list counts as `admin`, and enabling extends no token
- [ ] T060 [P] [US2] Write tests in `apps/service_accounts/tests/BackgroundJob/SendRemindersTest.php` and `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php`: one reminder per expiry, a link that does not renew, and deletion 30 days after expiry
- [ ] T061 [P] [US2] Write `build/integration/service_accounts_features/tokens.feature` covering quickstart section 2, including scope limits on WebDAV and refusal on the next request

### Core for User Story 2

- [ ] T062 [US2] Accept `SERVICE_TOKEN` in `logClientIn()` and `tryTokenLogin()` and stop `checkTokenCredentials()` from deleting it in `lib/private/User/Session.php` (R4)
- [ ] T063 [P] [US2] Create `lib/private/Authentication/Events/AppPasswordRotatedEvent.php`
- [ ] T064 [US2] Skip key handling and dispatch the event in `rotate()` in `lib/private/Authentication/Token/PublicKeyTokenProvider.php`, exclude the type from `invalidateExpired()` in `lib/private/Authentication/Token/PublicKeyTokenMapper.php`, and skip it in `lib/private/Authentication/Token/RemoteWipe.php` (after T063)
- [ ] T065 [P] [US2] Refuse deletion by a service token in `core/Controller/AppPasswordController.php` and direct links for service accounts in `apps/dav/lib/Controller/DirectController.php` (R9)
- [ ] T066 [P] [US2] Add an optional user parameter to `getAppIds()` and `entries()` in `lib/private/Authentication/Token/GrantableApps.php`, with a case in `tests/lib/Authentication/Token/GrantableAppsTest.php`

### App for User Story 2

- [ ] T067 [US2] Create the migration for `sa_tokens` in `apps/service_accounts/lib/Migration/` and `apps/service_accounts/lib/Db/Token.php` and `apps/service_accounts/lib/Db/TokenMapper.php`. DM: `sa_tokens.token_id`, `sa_tokens.uid`, `sa_tokens.origin`, `sa_tokens.device_name`, `sa_tokens.created_by`, `sa_tokens.created_at`, `sa_tokens.lifetime`, `sa_tokens.can_manage_delivery`, `sa_tokens.secret_changed_at`, `sa_tokens.remind_at`, `sa_tokens.last_address`
- [ ] T068 [US2] Implement `apps/service_accounts/lib/Listener/AuthorizeServiceTokenListener.php`, which also updates the last address at most once a minute, within the 2 extra queries allowed by the plan. DM: `sa_tokens.last_address` (after T067)
- [ ] T069 [US2] Implement `apps/service_accounts/lib/Service/TokenService.php`: issue (`ncs_` secrets, both rows in one transaction, scopes validated with `TokenScopes::updateScope()` against the service account's apps), list, renew, revoke. Expired tokens make `getTokenById()` throw, so read them from `ExpiredTokenException`. DM: `sa_tokens.lifetime`, `sa_tokens.remind_at`, `sa_tokens.can_manage_delivery`, `authtoken.expires` (after T067, T066)
- [ ] T070 [US2] Implement `apps/service_accounts/lib/Controller/TokenController.php` for list, issue, renew and revoke, with `apps/service_accounts/tests/Controller/TokenControllerTest.php` (after T069)
- [ ] T071 [P] [US2] Implement `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` (removes the metadata row) and `apps/service_accounts/lib/Listener/AppPasswordRotatedListener.php` (resets the secret's age and records it), with tests of the same names in `apps/service_accounts/tests/Listener/`. DM: `sa_tokens.secret_changed_at` (after T067)
- [ ] T072 [US2] Add disable and enable to `apps/service_accounts/lib/Service/AccountService.php` and `apps/service_accounts/lib/Controller/AccountController.php`, and `apps/service_accounts/lib/Listener/AccountStateListener.php` for changes made elsewhere. DM: `sa_accounts.disabled_by_role`
- [ ] T073 [US2] Return `tokensOfFormerManagers` when managers are replaced or deleted, in `apps/service_accounts/lib/Service/AccountService.php` (FR-010, after T072, T069)
- [ ] T074 [US2] Shorten existing tokens and their reminders in one transaction when the maximum is lowered, in `apps/service_accounts/lib/Service/PolicyService.php`. DM (section *Settings*): `Instance.max_token_lifetime_days` (after T069)
- [ ] T075 [P] [US2] Implement `apps/service_accounts/lib/BackgroundJob/SendReminders.php` (notification and email) and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`, registered in `apps/service_accounts/appinfo/info.xml` (after T069)
- [ ] T076 [US2] Implement `apps/service_accounts/lib/Middleware/ServiceTokenOnlyMiddleware.php` and `GET /self` in `apps/service_accounts/lib/Controller/SelfController.php`, reachable with any scope through `#[NoTokenScopeRequired]`, with `apps/service_accounts/tests/Controller/SelfControllerTest.php`
- [ ] T077 [US2] Build `apps/service_accounts/src/components/TokenList.vue` (all fields of FR-018, plain-text names, one-click *Renew* and *Revoke*), `apps/service_accounts/src/components/IssueTokenDialog.vue` (secret shown once, scope picker from `apps/settings/src/sections/authtokens/components/AuthTokenAccessDialog.vue`) and the review of tokens created by former managers, with `apps/service_accounts/src/components/TokenList.spec.ts` and `apps/service_accounts/src/components/IssueTokenDialog.spec.ts`
- [ ] T078 [US2] Write `tests/playwright/e2e/service_accounts/tokens.spec.ts`: issue, see the secret once, renew from the emailed link's page, revoke, disable

**Checkpoint**: Stories 1 and 2 together replace shared passwords and are a releasable MVP

---

## Phase 5: User Story 3 - Pair a device with a code (Priority: P1)

**Goal**: An installer connects a device with the account name and a 6-digit code. Limits are exact under parallel requests.

**Independent Test**: Create a code for several devices, pair them at the same time from one address, exceed the device count, and enter wrong codes until the code is used up (quickstart section 3).

**Requirements**: FR-025 to FR-031

### Tests for User Story 3 ⚠️

- [ ] T079 [P] [US3] Write database tests in `apps/service_accounts/tests/Db/PairingCodeMapperTest.php`: one active code per account, and the two conditional updates of R13 at their exact limits
- [ ] T080 [P] [US3] Write tests in `apps/service_accounts/tests/Service/PairingServiceTest.php`: the stored value alone does not reveal the code, HMAC work is equal for unknown accounts, a slot is given back if the token cannot be created, codes of ineligible creators and disabled accounts are refused, *Replace* keeps the settings, and the address limit ignores successes
- [ ] T081 [P] [US3] Write tests in `apps/service_accounts/tests/Controller/PairingControllerTest.php`: identical status and body for every `403`, and `400` decided without an account lookup
- [ ] T082 [P] [US3] Write `build/integration/service_accounts_features/pairing.feature` covering quickstart section 3 with parallel requests. Tag the parallel scenarios and run them on PostgreSQL with enough `PHP_CLI_SERVER_WORKERS`, because SQLite hides races and `build/integration/run.sh` starts only 2 workers

### Implementation for User Story 3

- [ ] T083 [US3] Create the migration for `sa_pairing_codes` and `sa_failures` in `apps/service_accounts/lib/Migration/`. DM: `sa_pairing_codes.id`, `sa_pairing_codes.uid`, `sa_pairing_codes.active_uid`, `sa_pairing_codes.code_hmac`, `sa_pairing_codes.scope`, `sa_pairing_codes.created_by`, `sa_pairing_codes.created_at`, `sa_pairing_codes.expires_at`, `sa_pairing_codes.max_devices`, `sa_pairing_codes.paired_count`, `sa_pairing_codes.wrong_tries`, `sa_pairing_codes.state`, `sa_failures.id`, `sa_failures.kind`, `sa_failures.subject`, `sa_failures.created_at`
- [ ] T084 [P] [US3] Create `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php` with the conditional updates. DM: `sa_pairing_codes.active_uid`, `sa_pairing_codes.paired_count`, `sa_pairing_codes.wrong_tries`, `sa_pairing_codes.state` (after T083)
- [ ] T085 [P] [US3] Create `apps/service_accounts/lib/Db/Failure.php`, `apps/service_accounts/lib/Db/FailureMapper.php` and `apps/service_accounts/lib/Service/FailureLimiter.php`, using `OC\Security\Normalizer\IpAddress` for subnets, with `apps/service_accounts/tests/Service/FailureLimiterTest.php`. DM: `sa_failures.kind`, `sa_failures.subject` (after T083)
- [ ] T086 [US3] Implement `apps/service_accounts/lib/Service/PairingService.php`: create, replace, cancel and pair, issuing tokens through `TokenService` with origin `paired`. DM: `sa_pairing_codes.code_hmac`, `sa_pairing_codes.expires_at`, `sa_pairing_codes.max_devices`, `sa_tokens.device_name`, `sa_tokens.origin`, `sa_tokens.can_manage_delivery` (after T084, T085)
- [ ] T087 [US3] Implement the management endpoints and the public `POST /pair` in `apps/service_accounts/lib/Controller/PairingController.php`. `/pair` is exempt from the person-only check, and the feature-off case returns `pairing_refused` instead of `feature_disabled` (after T086)
- [ ] T088 [US3] Cancel active codes on disabling in `apps/service_accounts/lib/Listener/AccountStateListener.php`, on deletion in `apps/service_accounts/lib/Listener/UserDeletedListener.php`, and for expired codes and ineligible creators in `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`, which also deletes old `sa_failures` rows. Extend the matching tests (after T086)
- [ ] T089 [US3] Add device paired, code used up and pairing failed to `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`. Failures go to the audit log only (after T086)
- [ ] T090 [US3] Build `apps/service_accounts/src/components/PairingDialog.vue` (scope shown and narrowable, warning when a code is active, *Replace*, *Cancel*) and `apps/service_accounts/src/components/SetupSheet.vue` (printed in the browser from the creation response), with `apps/service_accounts/src/components/PairingDialog.spec.ts`
- [ ] T091 [US3] Write `tests/playwright/e2e/service_accounts/pairing.spec.ts`: create a code, view the setup sheet, pair over the API, see the device, replace a used-up code

**Checkpoint**: Beta scope of 14 January 2027 complete (Stories 1 to 3)

---

## Phase 6: User Story 6 - Rotate tokens and deliver them to an integration (Priority: P2)

**Goal**: Secrets are replaced every 30 days and handed to an approved hub without interrupting it.

**Independent Test**: Approve a test destination, trigger a rotation, confirm hand-over, then repeat with the destination down, redirecting and unapproved (quickstart section 6).

**Requirements**: FR-032 to FR-042

### Tests for User Story 6 ⚠️

- [ ] T092 [US6] Prove first that `CURLOPT_CONNECT_TO` through `IClient` pins the address both directly and through an HTTPS proxy, in `apps/service_accounts/tests/Integration/PinnedDeliveryTest.php`. If the proxy case fails, record it in `specs/001-service-accounts/research.md` (R11) and make T104 refuse deliveries through a proxy
- [ ] T093 [P] [US6] Write tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`: of two competing `replaceSecret()` calls only one wins, other token types are refused, and `ResolvePendingSecretEvent` is dispatched only for unknown `ncs_` secrets
- [ ] T094 [P] [US6] Write tests in `apps/service_accounts/tests/Service/DestinationGuardTest.php` for every rule of R11: IPv4, IPv6 and mapped forms, metadata addresses, the server's own names and addresses, several resolved addresses of which one is forbidden, exact scheme, host and port, and `allow_local_remote_servers` having no effect
- [ ] T095 [P] [US6] Write tests in `apps/service_accounts/tests/Service/DeliverySenderTest.php`: payload of contracts/delivery-webhook.md, redirect rules, one 10-second limit over all redirects, and the secret and URL credentials removed from the log, also at the 4 KB boundary
- [ ] T096 [P] [US6] Write tests in `apps/service_accounts/tests/Service/DeliveryServiceTest.php` for every transition of `sa_pending_secrets` in data-model.md, first use counting as success, no use after the token's expiry, and the retry times of R12
- [ ] T097 [P] [US6] Write tests in `apps/service_accounts/tests/Controller/DeliveryControllerTest.php` and `apps/service_accounts/tests/Controller/SelfControllerTest.php`: delivery-management permission, approvals only by instance admins, 10 tests per hour, managers notified of the person or token that changed the URL
- [ ] T098 [P] [US6] Write `build/integration/service_accounts_features/delivery.feature` with a test hub on a non-loopback address, covering quickstart section 6

### Implementation for User Story 6

- [ ] T099 [US6] Add `replaceSecret()` to `lib/private/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/Manager.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/Authentication/Token/PublicKeyTokenMapper.php`, and create and dispatch `lib/private/Authentication/Events/ResolvePendingSecretEvent.php` (R10)
- [ ] T100 [US6] Create the migration for `sa_pending_secrets`, `sa_deliveries` and `sa_destinations` in `apps/service_accounts/lib/Migration/`. DM: `sa_pending_secrets.token_id`, `sa_pending_secrets.secret`, `sa_pending_secrets.secret_hash`, `sa_pending_secrets.base_hash`, `sa_pending_secrets.created_at`, `sa_pending_secrets.attempts`, `sa_pending_secrets.next_attempt_at`, `sa_pending_secrets.claimed_until`, `sa_deliveries.id`, `sa_deliveries.uid`, `sa_deliveries.token_id`, `sa_deliveries.kind`, `sa_deliveries.created_at`, `sa_deliveries.url`, `sa_deliveries.status`, `sa_deliveries.error`, `sa_deliveries.duration_ms`, `sa_deliveries.response`, `sa_destinations.id`, `sa_destinations.scheme`, `sa_destinations.host`, `sa_destinations.port`, `sa_destinations.allow_unencrypted`, `sa_destinations.created_by`, `sa_destinations.created_at`
- [ ] T101 [P] [US6] Create `apps/service_accounts/lib/Db/PendingSecret.php` and `apps/service_accounts/lib/Db/PendingSecretMapper.php` with a conditional claim. DM: `sa_pending_secrets.claimed_until`, `sa_pending_secrets.next_attempt_at` (after T100)
- [ ] T102 [P] [US6] Create `apps/service_accounts/lib/Db/Delivery.php` and `apps/service_accounts/lib/Db/DeliveryMapper.php` (after T100)
- [ ] T103 [P] [US6] Create `apps/service_accounts/lib/Db/Destination.php` and `apps/service_accounts/lib/Db/DestinationMapper.php`, normalising hosts before storing. DM: `sa_destinations.scheme`, `sa_destinations.host`, `sa_destinations.port`, `sa_destinations.allow_unencrypted` (after T100)
- [ ] T104 [US6] Implement `apps/service_accounts/lib/Service/DestinationGuard.php`, reusing `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier` and returning the checked address to pin (after T092, T103)
- [ ] T105 [US6] Implement `apps/service_accounts/lib/Service/DeliverySender.php`: one pinned attempt with checked redirects and a cleaned log entry. DM: `sa_deliveries.kind`, `sa_deliveries.url`, `sa_deliveries.status`, `sa_deliveries.error`, `sa_deliveries.response` (after T104, T102)
- [ ] T106 [US6] Implement `apps/service_accounts/lib/Service/DeliveryService.php`: set and remove the URL, test, start a rotation, promote, discard, *Try again*. DM: `sa_accounts.delivery_url`, `sa_accounts.delivery_changed_by`, `sa_accounts.delivery_changed_at`, `sa_pending_secrets.secret`, `sa_pending_secrets.secret_hash`, `sa_pending_secrets.base_hash`, `sa_pending_secrets.attempts` (after T099, T101, T105)
- [ ] T107 [US6] Implement `apps/service_accounts/lib/Listener/ResolvePendingSecretListener.php`, which applies the same authorization as T068 before promoting, with `apps/service_accounts/tests/Listener/ResolvePendingSecretListenerTest.php` (after T106)
- [ ] T108 [US6] Discard pending secrets on rotation by the integration, revocation, disabling and deletion in `apps/service_accounts/lib/Listener/AppPasswordRotatedListener.php`, `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php`, `apps/service_accounts/lib/Listener/AccountStateListener.php` and `apps/service_accounts/lib/Listener/UserDeletedListener.php`. Extend their tests (after T106)
- [ ] T109 [US6] Implement `apps/service_accounts/lib/BackgroundJob/RotateAndDeliver.php` (every 5 minutes, no parallel runs, one dead hub does not block others) with `apps/service_accounts/tests/BackgroundJob/RotateAndDeliverTest.php`, and delete log entries after 90 days in `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`. DM: `sa_tokens.secret_changed_at`, `sa_deliveries.created_at` (after T106)
- [ ] T110 [US6] Implement `apps/service_accounts/lib/Controller/DeliveryController.php`, the `/self/delivery` endpoints in `apps/service_accounts/lib/Controller/SelfController.php` and `apps/service_accounts/lib/Controller/DestinationController.php`. DM: `sa_tokens.can_manage_delivery`, `sa_failures.kind` (after T106)
- [ ] T111 [US6] Add rotated, URL changed and delivery failed for 24 hours to `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php` (after T106)
- [ ] T112 [P] [US6] Add `apps/service_accounts/lib/SetupChecks/CronForDelivery.php`, a warning if a delivery URL is set without cron, with `apps/service_accounts/tests/SetupChecks/CronForDeliveryTest.php`
- [ ] T113 [US6] Build `apps/service_accounts/src/components/DeliverySettings.vue` (states that all tokens are affected; test, *Try again*), `apps/service_accounts/src/components/DeliveryLog.vue` (plain text) and `apps/service_accounts/src/components/ApprovedDestinations.vue` (instance admins only), and offer the delivery-management permission in `apps/service_accounts/src/components/IssueTokenDialog.vue`, off by default, with `apps/service_accounts/src/components/DeliverySettings.spec.ts`
- [ ] T114 [US6] Write `tests/playwright/e2e/service_accounts/delivery.spec.ts`: refused, approved, tested, shown in the log

**Checkpoint**: Rotation runs unattended and never leaves the integration without a working secret before the token expires

---

## Phase 7: User Story 7 - Scan to me at a shared device (Priority: P2)

**Goal**: A person identifies at a shared device and the scan lands in their own folder. The device sees only what it delivered in this visit.

**Independent Test**: Scan to a person, confirm the document and the on-screen list, then confirm that the device cannot see any other file or anything from an earlier visit (quickstart section 7).

**Requirements**: FR-043 to FR-052

### Tests for User Story 7 ⚠️

- [ ] T115 [P] [US7] Write tests in `tests/lib/Lockdown/LockdownManagerTest.php` and `tests/lib/Files/SetupManagerTest.php`: the exception of T121 covers only the given person, ends after the callback also on an exception, and leaves ordinary limited tokens without filesystem access
- [ ] T116 [P] [US7] Write tests in `apps/service_accounts/tests/Service/VisitServiceTest.php`: one visit per token, timeout, replacement, an e-mail address or partial name refused, a username equal to someone's badge number, the same refusal for every kind of person, 10 refused lookups, and all rules checked again on each request
- [ ] T117 [P] [US7] Write tests in `apps/service_accounts/tests/Service/ScanServiceTest.php`: unsafe names, same name twice in parallel, quota without a partial file, folder missing, renamed, unwritable or now shared by someone else, at most 5 scans, moved or deleted scans, and no access to other files or visits
- [ ] T118 [P] [US7] Write tests in `apps/service_accounts/tests/Controller/ScanControllerTest.php`: scope, status codes and bodies of contracts/device-api.md
- [ ] T119 [P] [US7] Write tests in `apps/service_accounts/tests/Service/BadgeServiceTest.php` and `apps/service_accounts/tests/Controller/BadgeControllerTest.php`: normalisation, uniqueness, who may set, read and remove, and no owner named on conflict
- [ ] T120 [P] [US7] Write `build/integration/service_accounts_features/scan.feature` covering quickstart section 7 with a token limited to Scan to me

### Implementation for User Story 7

- [ ] T121 [US7] Add an internal method to `lib/private/Lockdown/LockdownManager.php` that runs a callback with filesystem access for one named person, and honour it in `lib/private/Files/SetupManager.php`. It must not affect any other user's mounts and is not part of `OCP`. Update R14 in `specs/001-service-accounts/research.md`
- [ ] T122 [P] [US7] Create `apps/service_accounts/lib/TokenScopes.php` with `service_accounts:scan:deliver`, and offer it in `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` only when choosing the scope of a service token
- [ ] T123 [US7] Create the migration for `sa_visits`, `sa_scans` and `sa_badges` in `apps/service_accounts/lib/Migration/`. DM: `sa_visits.token_id`, `sa_visits.visit_id`, `sa_visits.person_uid`, `sa_visits.last_activity`, `sa_scans.id`, `sa_scans.visit_id`, `sa_scans.file_id`, `sa_scans.path`, `sa_scans.delivered_at`, `sa_badges.uid`, `sa_badges.badge_number`
- [ ] T124 [P] [US7] Create `apps/service_accounts/lib/Db/Visit.php`, `apps/service_accounts/lib/Db/VisitMapper.php`, `apps/service_accounts/lib/Db/Scan.php` and `apps/service_accounts/lib/Db/ScanMapper.php` (after T123)
- [ ] T125 [P] [US7] Create `apps/service_accounts/lib/Db/Badge.php`, `apps/service_accounts/lib/Db/BadgeMapper.php` and `apps/service_accounts/lib/Service/BadgeService.php`. DM: `sa_badges.badge_number` (after T123)
- [ ] T126 [P] [US7] Implement `apps/service_accounts/lib/Service/ScanPreferenceService.php` and `apps/service_accounts/lib/Controller/ScanPreferenceController.php`, which accept only a folder in the person's own storage and report whether it is shared, with `apps/service_accounts/tests/Service/ScanPreferenceServiceTest.php`. DM (section *Settings*): `Person.scan_folder`, `Person.receive_scans`
- [ ] T127 [US7] Implement `apps/service_accounts/lib/Service/VisitService.php`. DM: `sa_visits.visit_id`, `sa_visits.person_uid`, `sa_visits.last_activity`, `sa_accounts.scan_enabled`, `sa_accounts.scan_groups`, `sa_failures.kind` (after T124, T125, T126)
- [ ] T128 [US7] Implement `apps/service_accounts/lib/Service/ScanService.php`: check quota, take the per-person lock, write without overwriting, fall back to `/Scans` and tell the person, then list, preview and download through the visit's rows only. Check whether the storage layer can close the remaining overwrite gap of R14 and record the result there. DM: `sa_scans.file_id`, `sa_scans.path`, `sa_scans.delivered_at` (after T121, T127)
- [ ] T129 [US7] Implement `apps/service_accounts/lib/Controller/ScanController.php` with `#[TokenScope]` for the device, and `PUT /accounts/{uid}/scan` in `apps/service_accounts/lib/Controller/AccountController.php` (after T122, T128)
- [ ] T130 [US7] Implement `apps/service_accounts/lib/Controller/BadgeController.php`, deciding who may edit a person by the same rules as `apps/provisioning_api/lib/Controller/UsersController.php` (after T125)
- [ ] T131 [US7] End visits and remove badges and scan groups in `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php`, `apps/service_accounts/lib/Listener/AccountStateListener.php`, `apps/service_accounts/lib/Listener/UserDeletedListener.php`, `apps/service_accounts/lib/Listener/GroupDeletedListener.php` (a list that loses its last group stays closed) and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`. Extend their tests (after T127)
- [ ] T132 [US7] Add scan received (names the account and file) and folder replaced to `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`, and audit scans delivered, listed and downloaded (after T128)
- [ ] T133 [P] [US7] Build `apps/service_accounts/src/components/ScanSettings.vue`, and suggest the scan-only scope in `apps/service_accounts/src/components/PairingDialog.vue` when Scan to me is on, with `apps/service_accounts/src/components/ScanSettings.spec.ts`
- [ ] T134 [P] [US7] Add the Files settings through `OCA.Files.Settings` in `apps/service_accounts/src/files-settings.ts` and `apps/service_accounts/src/components/ReceiveScansSettings.vue`, loaded by `apps/service_accounts/lib/Listener/LoadAdditionalScriptsListener.php` and registered in `vite.config.ts`, with `apps/service_accounts/src/components/ReceiveScansSettings.spec.ts`
- [ ] T135 [US7] Show and remove the badge number in the `profile-contact` section with `apps/service_accounts/lib/Settings/PersonalBadge.php`, `apps/service_accounts/src/personal-badge.ts` (registered in `vite.config.ts`) and `apps/service_accounts/src/components/PersonalBadge.vue`, and set it from the Accounts list with `apps/service_accounts/src/components/BadgeDialog.vue` through `registerAction` in `apps/service_accounts/src/accounts-list.ts` (after T130, T134)
- [ ] T136 [US7] Write `tests/playwright/e2e/service_accounts/scan.spec.ts`: turn it on, choose a folder and see the shared-folder warning, opt out, receive a scan sent over the API

**Checkpoint**: Scope of 4 February 2027 complete (Stories 6 and 7)

---

## Phase 8: User Story 4 - Give the account access to team folders (Priority: P2)

**Goal**: Managers see what the account can reach and add it to their own groups.

**Independent Test**: As a manager, add the account to a group you belong to and confirm access, then try a group you do not belong to and an administrative group (quickstart section 4).

**Requirements**: FR-012, FR-013, FR-015. FR-014 is enforced since Story 1.

### Tests for User Story 4 ⚠️

- [ ] T137 [P] [US4] Write tests in `apps/service_accounts/tests/Service/GroupServiceTest.php`: member, group administrator, outsider, instance admin, instance sharing limits, externally controlled groups, administrative groups, and removal from any group
- [ ] T138 [P] [US4] Write tests in `apps/service_accounts/tests/Controller/GroupControllerTest.php`: `group_not_allowed` never says why, and candidates contain only allowed groups
- [ ] T139 [P] [US4] Write `build/integration/service_accounts_features/groups.feature` covering quickstart section 4, including the same attempts through the Accounts API and `occ`

### Implementation for User Story 4

- [ ] T140 [US4] Implement `apps/service_accounts/lib/Service/GroupService.php`: folders shared directly, memberships, candidates, add and remove, using `canAddUser()` and `canRemoveUser()`
- [ ] T141 [US4] Implement `apps/service_accounts/lib/Controller/GroupController.php` (after T140)
- [ ] T142 [US4] Record groups added and removed in `apps/service_accounts/lib/Activity/Provider.php` and the audit log, also for changes made elsewhere, with `apps/service_accounts/lib/Listener/GroupMembershipListener.php` and `apps/service_accounts/tests/Listener/GroupMembershipListenerTest.php`
- [ ] T143 [US4] Build `apps/service_accounts/src/components/AccessPanel.vue` with the group picker, with `apps/service_accounts/src/components/AccessPanel.spec.ts` (after T141)
- [ ] T144 [US4] Write `tests/playwright/e2e/service_accounts/groups.spec.ts`: add to an own group, a foreign group is not offered, remove

**Checkpoint**: Managers no longer need IT for folder access

---

## Phase 9: User Story 5 - Convert an existing shared account (Priority: P2)

**Goal**: An instance admin turns a shared account into a service account without breaking its devices.

**Independent Test**: Convert an account with a password, a browser session and two app passwords. The first two stop working; the app passwords keep working, are listed and expire (quickstart section 5).

**Requirements**: FR-053 to FR-056

### Tests for User Story 5 ⚠️

- [ ] T145 [P] [US5] Write tests in `apps/service_accounts/tests/Service/ConversionServiceTest.php`: each row of the credential table in R15, every refusal reason, everything unchanged after a failure in the middle, and removal as manager of other accounts
- [ ] T146 [P] [US5] Write tests in `apps/service_accounts/tests/Command/ConvertTest.php` and `apps/service_accounts/tests/Controller/ConversionControllerTest.php`: confirmation and `--force`, `acknowledged` required, only instance admins
- [ ] T147 [P] [US5] Write `build/integration/service_accounts_features/conversion.feature` covering quickstart section 5, with an app password used again after the 5-minute check

### Implementation for User Story 5

- [ ] T148 [US5] Implement `apps/service_accounts/lib/Service/ConversionService.php` in one transaction: `markAsService()`, credentials, OAuth grants, passkeys, two-factor registrations, manager rows and badge number. Keep each converted token's scope. DM: `sa_accounts.converted_at`, `sa_tokens.origin`, `authtoken.type`, `authtoken.expires`, `authtoken.password`, `authtoken.password_hash`, `authtoken.private_key`, `authtoken.public_key`, `users.account_type`
- [ ] T149 [P] [US5] Implement `POST /conversions` in `apps/service_accounts/lib/Controller/ConversionController.php` (after T148)
- [ ] T150 [P] [US5] Implement `apps/service_accounts/lib/Command/Convert.php` and register it in `apps/service_accounts/appinfo/info.xml` (after T148)
- [ ] T151 [US5] Build `apps/service_accounts/src/components/ConvertDialog.vue`, which warns that managers gain access to everything the account can reach, and add *Convert* to `apps/service_accounts/src/accounts-list.ts` for instance admins, with `apps/service_accounts/src/components/ConvertDialog.spec.ts` (after T149)
- [ ] T152 [US5] Write `tests/playwright/e2e/service_accounts/conversion.spec.ts`: convert from the Accounts list, then see the *Converted* tokens as manager

**Checkpoint**: Existing shared accounts can move over without visiting a device

---

## Phase 10: User Story 8 - Set instance policies and oversee accounts (Priority: P3)

**Goal**: Admins control lifetime, managers, delivery and scanning, find all service accounts and trace every action.

**Independent Test**: Change each policy and confirm its effect on new and existing accounts, then compare a set of actions with the audit log (quickstart section 8).

**Requirements**: FR-004 (filter), FR-059 to FR-064

### Tests for User Story 8 ⚠️

- [ ] T153 [P] [US8] Write tests in `apps/service_accounts/tests/Service/PolicyServiceTest.php`: manager groups apply to existing managers at once and flag accounts, turning off delivery discards pending secrets, turning off the feature deletes nothing, and a deleted last group keeps the list closed
- [ ] T154 [P] [US8] Write tests in `apps/provisioning_api/tests/Controller/UsersControllerTest.php` for `GET /cloud/users/service`: exactly the service accounts, with paging and search, and only those the caller may see
- [ ] T155 [P] [US8] Write tests in `apps/service_accounts/tests/Service/StatisticsServiceTest.php`: totals only, without names, people, URLs or files
- [ ] T156 [P] [US8] Write `build/integration/service_accounts_features/policies.feature` covering quickstart section 8, matching every action of FR-063 with an audit entry

### Implementation for User Story 8

- [ ] T157 [US8] Add manager groups, delivery and Scan to me switches to `apps/service_accounts/lib/Service/PolicyService.php` and `apps/service_accounts/lib/Controller/SettingsController.php`, and handle deleted groups in `apps/service_accounts/lib/Listener/GroupDeletedListener.php`. DM (section *Settings*): `Instance.manager_groups`, `Instance.delivery_enabled`, `Instance.scan_enabled`
- [ ] T158 [P] [US8] Add `GET /cloud/users/service` to `apps/provisioning_api/appinfo/routes.php` and `apps/provisioning_api/lib/Controller/UsersController.php`, backed by a query in `lib/private/User/ServiceAccounts.php`. The route must precede `/users/{userId}`
- [ ] T159 [US8] Add the *Service* filter, following *Disabled accounts*, in `apps/settings/src/sections/account-management/store/users.ts`, `apps/settings/src/sections/account-management/composables/useGroupsNavigation.ts` and `apps/settings/src/sections/account-management/views/UserManagementNavigation.vue`, with cases in `apps/settings/src/sections/account-management/store/users.spec.ts` and `apps/settings/src/sections/account-management/views/UserManagementNavigation.spec.ts` (after T158)
- [ ] T160 [P] [US8] Implement `apps/service_accounts/lib/Service/StatisticsService.php` and `apps/service_accounts/lib/Command/Stats.php`, and register the command in `apps/service_accounts/appinfo/info.xml`
- [ ] T161 [US8] Add all policies to `apps/service_accounts/src/components/PolicySettings.vue`, used by `apps/service_accounts/src/views/AdminPage.vue`, with the confirmation that shows how many accounts and tokens will stop, and `apps/service_accounts/src/components/PolicySettings.spec.ts` (after T157)
- [ ] T162 [US8] Write `tests/playwright/e2e/service_accounts/policies.spec.ts`: change each policy as admin and as delegated admin, and use the *Service* filter

**Checkpoint**: All user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T163 Run `bash build/openapi-checker.sh` and include the changed `apps/service_accounts/openapi*.json`, `apps/provisioning_api/openapi*.json`, `core/openapi*.json` and `openapi.json`. Repeat for each pull request that changes an API
- [ ] T164 [P] Check every action of FR-062 and FR-063 against `apps/service_accounts/lib/Service/EventRecorder.php` and add what is missing
- [ ] T165 [P] Search logs, activity, notifications and emails for secrets and codes after a full test run, and lock the result in with `build/integration/service_accounts_features/secrets.feature`
- [ ] T166 [P] Check revocation and disabling with two web servers behind one database, and under FrankenPHP worker mode, following `specs/001-service-accounts/quickstart.md` section 2
- [ ] T167 [P] Confirm the query limits of the plan with a test in `apps/service_accounts/tests/Integration/QueryCountTest.php`: none for ordinary accounts, at most 2 per service token check
- [ ] T168 [P] Check keyboard use, screen reader labels and plain-text display of names in `apps/service_accounts/src/`
- [ ] T169 Run `composer run psalm`, `composer run cs:check`, `npm run lint`, `npm run build` and `bash build/autoloaderchecker.sh`, and fix the findings in `apps/service_accounts/` and the changed core files
- [ ] T170 Run all of `specs/001-service-accounts/quickstart.md` on a live instance with PostgreSQL and report what was run and what failed

### Outside this repository

Required by the spec but not buildable here, so they have no task number:

- **FR-065**: admin page, device-pairing guide and integrator page in `nextcloud/documentation`. The integrator page must say that rotation does not extend the expiry.
- **FR-064**: opt-in reporting of the totals from T160 in `nextcloud/survey_client`.

---

## Dependencies & Execution Order

### Story order

```text
Setup ──► Foundational ──► US1 ──► US2 ──┬──► US3 ──► US7
                            │            ├──► US6
                            │            └──► US5 (after US4 and US7)
                            └──► US4
US8 last: its switches act on US6 and US7
```

| Story | Needs | Because |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | Accounts, pages, listeners |
| US3 | US2 | Issues tokens through `TokenService` |
| US6 | US2, and `sa_failures` from US3 | Rotates tokens; the limiter counts test deliveries |
| US7 | US3 | Limiter; paired devices |
| US4 | US1 | Can start any time after it |
| US5 | US2, US4 (plan, row 11), US7 for the badge number | If built before US7, add the badge clean-up in US7 |
| US8 | US6, US7 | The filter and statistics tasks T158, T159 can start after US1 |

US6 and US7 can run in parallel. Tasks that both extend the same listener, `CleanupJob.php`, `Activity/Provider.php` or `Notifier.php` must be merged one after the other.

### Within a story

Tests, then migration, entities, services, controllers, interface, Playwright. "After" names dependencies that this order does not make obvious.

### Pull requests

| Plan row | Tasks |
|---|---|
| 1 | T005 to T009; T027, T028, T037, T039, T040; guards in T036 that do not need the token type |
| 2 | T010 to T013; T026, T029, T036, T038; T054 to T056, T062 to T066 |
| 3 | T001 to T004, T014 to T025, and the app tasks of US1 |
| 4 | T030, T031, T041 to T044, T154, T158, T159 |
| 5 | The app tasks of US2 |
| 6 | US3 |
| 7 | US6 |
| 8 | US7 without badge numbers |
| 9 | Badge numbers: T119, T125, T130, T135. Create `sa_badges` in its own migration if this is a separate pull request |
| 10 | US4 |
| 11 | US5 |
| 12 | US8 without row 4, and Polish |

---

## Parallel Examples

```text
Foundational   T005, T010, T011, T012          then T015, T016, T017
US1            T026 to T035, all tests                 then T037, T038, T039, T040
US2            T054 to T061, all tests                then T063, T065, T066
US3            T079 to T082, all tests                then T084, T085
US6            T093 to T098, tests after T092         then T101, T102, T103
US7            T115 to T120, all tests                 then T124, T125, T126
US4            T137, T138, T139
US5            T145, T146, T147                   then T149, T150
US8            T153, T154, T155, T156            then T158, T160
```

---

## Implementation Strategy

### MVP

User Story 1 is the first testable increment, but its accounts cannot do anything yet. **The smallest useful release is Stories 1 and 2**, as spec.md says.

1. Setup and Foundational
2. Story 1, then stop and run quickstart section 1, also with the app disabled
3. Story 2, then stop and run quickstart section 2
4. Release to test users if ready

### Incremental delivery

| Date | Stories |
|---|---|
| 14 January 2027 (beta) | 1, 2, 3 |
| 4 February 2027 | 6, 7 |
| 18 February 2027 (feature freeze) | 4, 5, 8, Polish |

Rows 1 and 2 of the plan need review by the authentication maintainers and are the main schedule risk, so start with them. T092 and T121 test open technical assumptions and should be tried early.
