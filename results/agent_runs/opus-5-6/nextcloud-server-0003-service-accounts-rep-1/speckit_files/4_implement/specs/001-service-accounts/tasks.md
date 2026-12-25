---

description: "Task list for the Service Accounts feature"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change and plan.md "Testing" names what they must prove. Write each story's tests first and see them fail.

**Organization**: One phase per user story, in priority order. [Pull requests](#pull-requests) maps the tasks to the plan's 12 delivery steps.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files and no dependency on an unfinished task; can run in parallel once the tasks above its group are done
- **[Story]**: User story the task belongs to (US1–US9)
- Paths are relative to the repository root
- Field rules are cited as data-model.md `entity.field` and not repeated. That document decides if a task seems to differ
- `R5` and similar refer to sections of research.md

## Rules for every task

- New PHP files: SPDX header, `declare(strict_types=1)`, and `build/autoloaderchecker.sh` afterwards. New controllers: OpenAPI annotations and `composer run openapi`.
- Check permissions in the server before the operation, in the order given in contracts/management-api.md "Common rules".
- Never put token values, pairing codes or badge numbers into logs, exceptions, Activity, notifications or audit entries. Mark such parameters `#[\SensitiveParameter]`.
- Commits: Conventional Commits with an `Assisted-by` trailer. An agent never adds `Signed-off-by`, opens issues or opens pull requests on its own.

## Decisions made while generating these tasks

Nobody was available to confirm these. The first three correct gaps in the plan that were found by reading the code.

| Decision | Reason |
|---|---|
| The service backend is excluded from `UserManager::createUser()` (T010, T011) | That method uses the first backend other than `OC\User\Database` that can create users. Registering the service backend as planned would make every newly created person a service account |
| The service backend tolerates its table being missing (T010) | It is registered in `lib/OC.php` before the upgrade has run the migration, so any account lookup during the upgrade would otherwise fail |
| Expired and blocked tokens are managed through the mapper, not `IProvider::getTokenById()` (T066) | That method throws for expired tokens, which must stay listed and renewable |
| App tables are created by one migration per story instead of one for all | Each pull request then ships only what it uses |
| Policies are readable and enforced from the start; writing them through the API and interface comes with Story 9 | Defaults are safe. Until then an operator uses `occ config:app:set service_accounts …`, including for approved destinations. Do not lower the maximum lifetime that way: only T162 shortens existing tokens |
| Account disabling is in Story 2 and account deletion in Story 1 | Follows the acceptance scenarios |
| User documentation is drafted in this feature's directory | The Nextcloud manuals are in another repository |

## Decisions made while implementing

Nobody was available to confirm these either. data-model.md, the contracts and quickstart.md already contain them.

| Tasks | Decision | Reason |
|---|---|---|
| T001 | The ticket is only drafted. **A person still has to open it before the first pull request** | Agents do not open issues |
| Policies | The policy that turns the feature on is stored as `accounts_enabled` | The server uses `enabled` of every app to say whether the app itself is enabled |
| T010 | While no service account was ever created, core asks no service-account table. The backend is registered only on installed instances | No cost for instances that do not use the feature, and no failures during setup |
| Controllers | Password confirmation runs before the app's own checks | It is a middleware of the server. The reply is the same for every account |
| Controllers | The common base class is named `AManagementOCSController` | The OpenAPI extractor recognises controllers by that ending |
| T048 | The unified sharing dialog does not show the badge. Sharee search, comment mentions and the profile picker do | That dialog comes from the package `@nextcloud/sharing`, whose interface has no field for it; `apps/sharing/src` does not exist |
| Deletion | Activity entries of deleted accounts stay until they expire | Apps cannot delete them through the public API |
| Tokens | Added `GET /accounts/{uid}/grantable-apps` | The scope picker needs the apps enabled for the account, not those of the manager |
| Tokens | `createdBy` is empty for paired devices and carried-over tokens | No person issued them |
| Pairing, scans | Limits by address and token use the rate-limit backend of the server | One shared implementation. They do nothing if an administrator turns rate limits off; the five tries per code always apply |
| Scan to me | A folder shared by somebody else is refused | Scans must count towards the recipient's storage (FR-056) |
| Scan to me | With file locking off, names get a random part | Two scans at once could otherwise overwrite each other |
| Delivery | A timeout postpones all other deliveries to the same URL | A dead receiver would otherwise use up the job's time, 10 seconds per token |
| Delivery | Managers are told about failed deliveries once per account and run. Rejected proposals are audited as well (`delivery.rejected`) | No flood of notifications; complete audit trail |
| T146, T166 | The specs are named `admin-settings-delivery.spec.ts` and `admin-settings-policies.spec.ts` | They change settings of the whole instance, and files of that name run one after the other |
| T158 | Tokens carried over get the maximum lifetime; app passwords that had already expired end | FR-063 asks for an expiry, but names none |
| T162 | Writing policies is in `PolicyChangeService`, reading in `PolicyService` | `TokenService` needs the policies, and changing them needs `TokenService` |
| T169 | Oracle was not run; MySQL 8.4 and MariaDB 10.11 were run locally | No Oracle client here. `phpunit-oci.yml` covers it |
| T172 | The automated accessibility tests cover the light and dark themes. High contrast and right-to-left were checked once by hand with the same rules | The end-to-end test server enforces the light theme and English |

Results are in quickstart.md under "Results", and the security review is in security-review.md.

---

## Phase 1: Setup

**Purpose**: Approval to start, and an empty app that every tool knows about

- [X] T001 Draft the design discussion (problem, two-layer approach, the eleven PRD differences, the 12 pull requests, open risks from plan.md) in `specs/001-service-accounts/design-ticket.md` for the contributor to post. **Gate**: a person must open the ticket before the first pull request; local work may continue
- [X] T002 Create the app skeleton: `apps/service_accounts/appinfo/info.xml` (id `service_accounts`, namespace `ServiceAccounts`, Nextcloud 36), `apps/service_accounts/lib/AppInfo/Application.php`, `apps/service_accounts/composer/` (copy the structure of `apps/webhook_listeners/composer`), `apps/service_accounts/img/app.svg` and `apps/service_accounts/img/app-dark.svg`, and `apps/service_accounts/openapi.json` with its `.license`
- [X] T003 Register the app wherever bundled apps are listed: `core/shipped.json` (shipped, default enabled and always enabled), `.gitignore`, `psalm.xml` (source and tests), `psalm-strict.xml`, `.tx/config`, `REUSE.toml`, `.github/CODEOWNERS`; adjust tests that assert the list of shipped or always-enabled apps
- [X] T004 [P] Add the entries `settings-admin`, `settings-manager` and `settings-scans` to `vite.config.ts` with minimal mounting files `apps/service_accounts/src/settings-admin.ts`, `apps/service_accounts/src/settings-manager.ts` and `apps/service_accounts/src/settings-scans.ts`
- [X] T005 [P] Add a `service_accounts` suite to `build/integration/behat.php` with `build/integration/features/bootstrap/ServiceAccountsContext.php` (requests with a service token, parallel requests, comparison of reply bodies) and `build/integration/service_accounts_features/`; add it to the matrix in `.github/workflows/integration-sqlite.yml`; allow `build/integration/run.sh` to take the PHP worker count from the environment, default unchanged

**Checkpoint**: The app installs, is always enabled, and `composer psalm` and `npm run build` pass

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Account type, service tokens and shared app services. Everything here must hold with the feature turned off

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Account type in core

- [X] T006 [P] Write `tests/lib/ServiceAccounts/BackendTest.php`: create, delete, search, count, display name, home, case-insensitive lookup, login-name lookup; no password, password-hash or `IPasswordConfirmationBackend` capability; missing table behaves as "no accounts"
- [X] T007 [P] Extend `tests/lib/User/ManagerTest.php`: `createUser()` still creates in `OC\User\Database` with the service backend registered first; a uid used in any backend is refused for both types
- [X] T008 [P] Write tests for administration rights in `tests/lib/Group/GroupTest.php`, `tests/lib/Group/ManagerTest.php`, `tests/lib/SubAdminTest.php` and new `tests/lib/Settings/AuthorizedGroupMapperTest.php`: adding to the admin or a delegated group is refused; a group privileged *after* the account joined gives no rights; ordinary users are unaffected
- [X] T009 Create the core migration `core/Migrations/Version36000Date<timestamp>.php` with both tables and raise `$OC_Version` in `version.php`. Columns, keys and defaults per data-model.md `service_accounts.uid`, `service_accounts.uid_lower`, `service_accounts.displayname`, `service_accounts.description`, `service_accounts.created_at`, `service_accounts.created_by`, `service_accounts.converted_at`, `service_accounts.disabled_by_admin`, `service_accounts.pairing_scope`, `service_accounts.scan_enabled`, `service_accounts.scan_groups`; and per data-model.md `service_tokens.token_id`, `service_tokens.uid`, `service_tokens.created_at`, `service_tokens.created_by`, `service_tokens.lifetime`, `service_tokens.last_rotated_at`, `service_tokens.last_address`, `service_tokens.device_name`, `service_tokens.pairing_code_id`, `service_tokens.carried_over`, `service_tokens.server_rotation`, `service_tokens.reminded_at`, `service_tokens.pending_hash`, `service_tokens.pending_secret`, `service_tokens.pending_since`, `service_tokens.next_attempt_at`, `service_tokens.attempts`, `service_tokens.claimed_until`, `service_tokens.rotate_after`. Oracle needs nullable booleans and no empty-string defaults
- [X] T010 Implement `lib/private/ServiceAccounts/Backend.php` per R1, enforcing data-model.md `service_accounts.uid`, `service_accounts.uid_lower` and `service_accounts.displayname`. It must not report `CREATE_USER` as a supported action although `createUser()` exists for `createUserFromBackend()`; discard the password it is given; treat a missing table as empty while an upgrade is pending (depends on T009)
- [X] T011 Register the backend first in `lib/OC.php`, and again in `lib/private/legacy/OC_User.php` `setupBackends()` after default backends were cleared; make sure `UserManager::createUser()` in `lib/private/User/Manager.php` never selects it (depends on T010)
- [X] T012 Refuse service accounts in `Group::addUser()` for the `admin` group and every group in `authorized_groups` with a dedicated exception, `lib/private/ServiceAccounts/PrivilegedGroupException.php`, in `lib/private/Group/Group.php`; report it in `core/Command/Group/AddUser.php` as an error with exit code 1 (depends on T010)
- [X] T013 Make rights evaluation return nothing for service accounts: `isAdmin()` and `isDelegatedAdmin()` in `lib/private/Group/Manager.php`, `createSubAdmin()` (refuse), `isSubAdmin()`, `isSubAdminOfGroup()` and the group lists in `lib/private/SubAdmin.php`, `findAllClassesForUser()` in `lib/private/Settings/AuthorizedGroupMapper.php`. Look up the account type only after a positive match (R12) (depends on T010)

### Service tokens in core

- [X] T014 [P] Write `tests/lib/ServiceAccounts/TokenGuardTest.php`: usable only with feature on, account enabled and not expired; blocked tokens raise a subclass of `ExpiredTokenException`; last address written only when changed; pending-hash lookup
- [X] T015 [P] Extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php` and `PublicKeyTokenMapperTest.php`: `generateToken()` refuses service accounts; `issueServiceToken()` writes both rows or none and refuses a missing or too distant expiry; service tokens are never read from or written to the cache by any method; general cleanup keeps old and expired service tokens; `replaceSecret()` returns false after a concurrent change and leaves the token as it was
- [X] T016 Implement `lib/private/ServiceAccounts/ServiceToken.php` and `lib/private/ServiceAccounts/ServiceTokenMapper.php` with the attribute-based ORM, covering all fields of `service_tokens` created in T009, with lookups by token id, uid and pending hash and conditional updates that return affected rows (depends on T009)
- [X] T017 Implement `lib/private/ServiceAccounts/TokenGuard.php` and `lib/private/ServiceAccounts/ServiceTokenBlockedException.php` per contracts/core-and-cli.md "Internal PHP contract". Read the kill switch from data-model.md `policies.enabled`; update data-model.md `service_tokens.last_address` only on change; memoise the account type per request but never the usability result (depends on T010, T016)
- [X] T018 Change `lib/private/Authentication/Token/PublicKeyTokenProvider.php` (R4–R6): refuse service accounts in `generateToken()`; add `issueServiceToken()` as an atomic write of both rows, no stored password, enforcing data-model.md `service_tokens.lifetime`, `service_tokens.last_rotated_at` and the expiry rules in its "Rules" section; call the guard whenever a token is resolved by its secret; bypass the cache for service tokens in every method that uses it, including the cached "invalid hash" result; add `replaceSecret()` with a new key pair as compare-and-swap (depends on T017)
- [X] T019 Exclude ids in `service_tokens` from `invalidateOld()` and `invalidateExpired()` in `lib/private/Authentication/Token/PublicKeyTokenMapper.php`. `invalidateLastUsedBefore()` stays as it is: an operator calls it to revoke tokens on purpose (depends on T016)
- [X] T020 Remove the companion row when a token is invalidated by any path: listener `lib/private/ServiceAccounts/TokenInvalidatedListener.php` on `TokenInvalidatedEvent`, with a test in `tests/lib/ServiceAccounts/TokenInvalidatedListenerTest.php` (depends on T016)

### Shared app services

- [X] T021 [P] Write `apps/service_accounts/tests/Service/PermissionServiceTest.php` as a data-provider matrix over every row and role of plan.md "Permissions", plus: no access and unknown account give the same 404; app-password sessions refused for writes; impersonated sessions refused for operations that issue credentials; a disabled or ineligible manager has no access; a manager through a group has access
- [X] T022 [P] Declare the policies in `apps/service_accounts/lib/ConfigLexicon.php` and register it, per data-model.md `policies.enabled`, `policies.max_token_lifetime_days`, `policies.manager_groups`, `policies.delivery_enabled` and `policies.approved_destinations`
- [X] T023 Implement typed reading in `apps/service_accounts/lib/Service/PolicyService.php`; clamp an out-of-range data-model.md `policies.max_token_lifetime_days` to its limits (depends on T022)
- [X] T024 Create `apps/service_accounts/lib/Migration/Version1000Date<timestamp>.php`, `apps/service_accounts/lib/Db/Manager.php` and `apps/service_accounts/lib/Db/ManagerMapper.php` per data-model.md `sa_managers.id`, `sa_managers.account_uid`, `sa_managers.type` and `sa_managers.principal`, including the combined unique key
- [X] T025 Implement `apps/service_accounts/lib/Service/PermissionService.php` with roles resolved per request and "active manager" as defined in data-model.md "sa_managers". Service-account admins are members of groups delegated the admin section, from `AuthorizedGroupMapper` (depends on T024, T023)
- [X] T026 [P] Implement `apps/service_accounts/lib/Service/EventRecorder.php` as the single place that writes audit entries (`CriticalActionPerformedEvent`, operation names from contracts/core-and-cli.md "Audit operations") and publishes Activity to the account and its managers, naming the acting person or token id; test in `apps/service_accounts/tests/Service/EventRecorderTest.php`
- [X] T027 [P] Implement `apps/service_accounts/lib/Activity/Provider.php`, `apps/service_accounts/lib/Activity/Setting.php` and `apps/service_accounts/lib/Activity/Filter.php`; later tasks add their subjects
- [X] T028 [P] Implement `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Service/NotificationService.php` (send to active managers; send to instance and service-account admins); later tasks add their subjects
- [X] T029 [P] Implement the shared OCS base controller `apps/service_accounts/lib/Controller/AManagementOCSController.php`, mapping service exceptions to the statuses and fixed `error` codes in contracts/management-api.md
- [X] T030 Run `NOCOVERAGE=0 ./autotest.sh sqlite` for `tests/lib/ServiceAccounts`, `tests/lib/Authentication/Token`, `tests/lib/User`, `tests/lib/Group` and `apps/service_accounts/tests`; upgrade an existing instance with `occ upgrade`; confirm that an ordinary account can still be created and sign in, and that a browser-session request runs no additional query

**Checkpoint**: Service accounts and tokens can exist, are guarded and carry no rights. User stories can begin

---

## Phase 3: User Story 1 - Create a service account owned by a team (Priority: P1) 🎯 MVP

**Goal**: Admins create accounts with managers; everyone can recognise them; nobody can sign in with them

**Independent Test**: Create an account, check badge, filter, the manager's notification and page, and confirm that every interactive sign-in path refuses it (quickstart.md section 1)

### Tests for User Story 1

- [X] T031 [P] [US1] Extend `tests/lib/User/SessionTest.php`: `completeLogin()` without a service token, `loginWithCookie()` and `validateSession()` refuse and leave no session; a service token still authenticates; a blocked token records no failed sign-in; the token of a disabled account is not deleted
- [X] T032 [P] [US1] Extend `tests/Core/Controller/LoginControllerTest.php`, `LostControllerTest.php`, `ClientFlowLoginControllerTest.php` and `ClientFlowLoginV2ControllerTest.php`: replies equal those for an ordinary account with a wrong password, or an unknown account
- [X] T033 [P] [US1] Add `tests/lib/User/ApacheAuthTest.php`: `loginWithApache()` refuses before a user id is set or a session token is created
- [X] T034 [P] [US1] Write `apps/service_accounts/tests/Service/AccountServiceTest.php`: group-only managers refused; service account or ineligible person as manager refused; name taken or invalid; per-user-key encryption refused; failure while adding managers leaves no account; old and new managers notified; only instance admins delete
- [X] T035 [P] [US1] Write `apps/service_accounts/tests/Controller/AccountControllerTest.php`: statuses and error codes per contracts/management-api.md "Accounts", identical 404 replies
- [X] T036 [P] [US1] Extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php` and `GroupsControllerTest.php`: `serviceAccount` field, new list endpoint, sub-admins and delegated admins refused for every write on a service account, the account itself refused for editing its own data, password and wipe refused for everybody
- [X] T037 [P] [US1] Add `tests/lib/Collaboration/Collaborators/UserPluginTest.php` and extend `tests/Core/Controller/AutoCompleteControllerTest.php`: `serviceAccount` and `description` present only for service accounts; enumeration and group restrictions still apply
- [X] T038 [P] [US1] Write `build/integration/service_accounts_features/accounts.feature`: creation and permissions, refusal of login, both login flows, password reset and provisioning bypasses

### Implementation for User Story 1

- [X] T039 [US1] Refuse interactive sign-in in `lib/private/User/Session.php` (`completeLogin()`, `loginWithCookie()`, `validateSession()`) per R3, clearing the session before throwing
- [X] T040 [P] [US1] Refuse in `lib/private/legacy/OC_User.php` `loginWithApache()` before `setUserId()`
- [X] T041 [P] [US1] Neutral refusals in `core/Controller/LostController.php`, `core/Controller/LoginController.php` (`canResetPassword()` answers as for a local account), and `apptokenRedirect()` in `core/Controller/ClientFlowLoginController.php` and `core/Controller/ClientFlowLoginV2Controller.php` (same "Invalid app password" reply)
- [X] T042 [P] [US1] Refuse service accounts with a clear error in `core/Command/User/ResetPassword.php` and `core/Command/User/AuthTokens/Add.php`; extend `tests/Core/Command/User/ResetPasswordTest.php` and the test in `tests/Core/Command/User/AuthTokens/`
- [X] T043 [US1] Implement `apps/service_accounts/lib/Service/AccountService.php`: create through `createUserFromBackend()` with a random password, list, read, edit, replace managers, delete. Enforce data-model.md `service_accounts.displayname`, `service_accounts.description`, `service_accounts.created_by`, `sa_managers.type` and `sa_managers.principal`; treat managers as eligible per data-model.md `policies.manager_groups`; refuse unsupported encryption (R15); refuse creation while the feature is off
- [X] T044 [US1] Implement `apps/service_accounts/lib/Controller/AccountController.php` for every operation in contracts/management-api.md "Accounts" except `PUT /accounts/{uid}/enabled`, with the confirmation level given there; include the warnings `no_active_manager` and `privileged_group` (depends on T043)
- [X] T045 [US1] Implement `apps/service_accounts/lib/Listener/LifecycleListener.php` with `apps/service_accounts/tests/Listener/LifecycleListenerTest.php` for data-model.md "Lifecycle effects" as far as managers and accounts are concerned: person or group deleted, person disabled, group membership changed, service account deleted. Report an account without active manager once to instance and service-account admins, and again only after it had one in between (depends on T043)
- [X] T046 [US1] In `apps/provisioning_api/lib/Controller/AUserDataOCSController.php`, `UsersController.php`, `ResponseDefinitions` and `apps/provisioning_api/appinfo/routes.php`: add `serviceAccount`, add `GET /cloud/users/service-accounts` modelled on `getDisabledUsersDetails()`, and apply the rules of contracts/core-and-cli.md "Provisioning writes on a service account", including those in `GroupsController.php`. Return the refusal from T012 as an OCS error
- [X] T047 [P] [US1] Add `serviceAccount` and `description` in `lib/private/Collaboration/Collaborators/UserPlugin.php` and pass them through `core/Controller/AutoCompleteController.php`, with their response definitions
- [X] T048 [P] [US1] Show the *Service* badge and description in `apps/files_sharing/src/components/SharingInput.vue`; check the other users of sharee search and autocomplete (`apps/sharing/src`, comment mentions) and show the badge where they list people
- [X] T049 [US1] In `apps/settings/src/sections/account-management/`: *Service* badge in `components/Users/UserRow.vue`; filter next to *Disabled accounts* in `views/UserManagementNavigation.vue`, `router/routes.ts` and `store/users.ts`; hide password and wipe actions for service accounts in `components/Users/UserRowActions.vue` and `EditUserDialog.vue`; extend the existing specs beside those files (depends on T046)
- [X] T050 [US1] Implement `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings` with an empty authorised-config list, R16), `apps/service_accounts/lib/Sections/AdminSection.php`, `apps/service_accounts/lib/Settings/Manager.php` and `apps/service_accounts/lib/Sections/ManagerSection.php` (visible only to people who manage an account), and declare them in `apps/service_accounts/appinfo/info.xml`
- [X] T051 [US1] Build the admin list and creation form in `apps/service_accounts/src/views/AdminSettings.vue`, `apps/service_accounts/src/components/CreateAccountDialog.vue`, `apps/service_accounts/src/components/ManagerPicker.vue` and `apps/service_accounts/src/store/accounts.ts`. The form says that the description is visible to other users (FR-010) and that one person is required; Vitest specs beside the components (depends on T044, T050)
- [X] T052 [US1] Build the manager's pages in `apps/service_accounts/src/views/ManagerSettings.vue` and `apps/service_accounts/src/views/AccountDetails.vue`: account list, details, warnings, edit display name and description, with slots for the later Access, Tokens, Pairing, Delivery and Scan to me sections (depends on T044, T050)
- [X] T053 [US1] Record account created and deleted and managers changed through `EventRecorder`; add the notification "You manage …" and manager-change subjects to `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Activity/Provider.php` (depends on T043)
- [X] T054 [US1] Write `tests/playwright/e2e/service_accounts/accounts.spec.ts` with page object `tests/playwright/support/sections/ServiceAccountsPage.ts`: creation, group-only refusal, filter, badge in the Accounts list and sharing dialog, accessibility check of the new pages
- [X] T055 [US1] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 1, and record the result for the pull request

**Checkpoint**: Story 1 works alone: accounts exist, are recognisable, have owners, and cannot sign in

---

## Phase 4: User Story 2 - Issue, see and cut credentials in one place (Priority: P1)

**Goal**: Managers issue scoped, expiring tokens, see their use, revoke them and disable the account

**Independent Test**: Issue a scoped token, transfer a file, check the list, revoke, and confirm the next request fails (quickstart.md section 2)

### Tests for User Story 2

- [X] T056 [P] [US2] Write `apps/service_accounts/tests/Service/TokenServiceTest.php`: expiry limits with `maxExpires`; secret returned only by issue; expired tokens listed and renewable; renewal keeps the lifetime and caps the expiry; revocation; a token of another account gives 404; feature off refuses issuing
- [X] T057 [P] [US2] Write `tests/lib/AppFramework/Middleware/Security/ServiceAccountMiddlewareTest.php` and extend `tests/lib/AppFramework/DependencyInjection/DIContainerTest.php` for its position: template replies give 403, API replies pass, ordinary users are unaffected
- [X] T058 [P] [US2] Extend `tests/Core/Controller/AppPasswordControllerTest.php`, `apps/dav/tests/unit/Controller/DirectControllerTest.php`, `tests/lib/DirectEditing/ManagerTest.php` and `apps/settings/tests/Controller/AuthSettingsControllerTest.php`: service accounts refused for new credentials, self-deletion, direct links, direct editing and own-token management; self-rotation works and keeps expiry, name and scope
- [X] T059 [P] [US2] Add `apps/webhook_listeners/tests/Service/TokenServiceTest.php`: a refused `owner` or `trigger` token is logged and the other tokens are still returned
- [X] T060 [P] [US2] Write `build/integration/service_accounts_features/tokens.feature`: scoped token allowed and refused, revocation effective on the next request, disabling blocks and enabling restores all tokens, blocked tokens do not throttle sign-in from the same address

### Implementation for User Story 2

- [X] T061 [P] [US2] Implement `lib/private/AppFramework/Middleware/Security/ServiceAccountMiddleware.php` and register it next to `TokenScopeMiddleware` in `lib/private/AppFramework/DependencyInjection/DIContainer.php`
- [X] T062 [P] [US2] Refuse service accounts in `core/Controller/AppPasswordController.php` (`getAppPassword()`, `getAppPasswordWithOneTimePassword()`, `deleteAppPassword()`), `apps/dav/lib/Controller/DirectController.php` and `lib/private/DirectEditing/Manager.php`
- [X] T063 [P] [US2] Log and continue on failed `owner` and `trigger` tokens in `apps/webhook_listeners/lib/Service/TokenService.php`
- [X] T064 [US2] In `lib/private/Authentication/Token/PublicKeyTokenProvider.php` `rotate()`, for service tokens clear the pending secret first and set data-model.md `service_tokens.last_rotated_at`; dispatch an internal event, `lib/private/ServiceAccounts/ServiceTokenRotatedEvent.php`, that the app records. The expiry stays unchanged (FR-024)
- [X] T065 [P] [US2] Add an optional user argument to `lib/private/Authentication/Token/GrantableApps.php` and extend `tests/lib/Authentication/Token/GrantableAppsTest.php`
- [X] T066 [US2] Implement `apps/service_accounts/lib/Service/TokenService.php`: issue, list, renew, revoke, change `serverRotation`. Set data-model.md `service_tokens.created_by`, `service_tokens.lifetime` and `service_tokens.server_rotation`; renewal clears data-model.md `service_tokens.reminded_at`. Load tokens through the mappers, because `getTokenById()` throws for expired ones. Take all ids of a renewal and renew all or none
- [X] T067 [US2] Implement `apps/service_accounts/lib/Controller/TokenController.php` per contracts/management-api.md "Tokens", including the scope list for the picker (depends on T066, T065)
- [X] T068 [US2] Implement enable and disable in `apps/service_accounts/lib/Service/AccountService.php` and `PUT /accounts/{uid}/enabled` in `apps/service_accounts/lib/Controller/AccountController.php` with the states of data-model.md "States". Set data-model.md `service_accounts.disabled_by_admin` from `apps/service_accounts/lib/Listener/LifecycleListener.php` for other paths (`occ user:disable`, provisioning API), and directly when an instance admin disables an account that a manager had already disabled, because no change event is sent then
- [X] T069 [US2] Implement `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` (daily): remove service tokens 30 days after expiry, purge companion rows without token, repeat the "no active manager" check; test in `apps/service_accounts/tests/BackgroundJob/CleanupJobTest.php`
- [X] T070 [US2] Build `apps/service_accounts/src/components/TokenList.vue`, `apps/service_accounts/src/components/CreateTokenDialog.vue` and `apps/service_accounts/src/components/TokenSecretDialog.vue` with `apps/service_accounts/src/store/tokens.ts`: all columns of FR-018, scope picker imported from `~/apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue`, secret shown once and dropped from memory on close, revoke, enable and disable; Vitest specs beside them (depends on T067, T068)
- [X] T071 [US2] Record tokens issued, renewed, rotated and revoked and accounts disabled and enabled through `EventRecorder`, with Activity subjects in `apps/service_accounts/lib/Activity/Provider.php`; disabling and enabling by any path is recorded exactly once (depends on T066, T068, T064)
- [X] T072 [US2] Write `tests/playwright/e2e/service_accounts/tokens.spec.ts`: one-time display, list, revoke, disable and enable
- [X] T073 [US2] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 2, if possible with two web nodes, and record the result for the pull request

**Checkpoint**: Stories 1 and 2 replace shared passwords and are a usable first release

---

## Phase 5: User Story 3 - Give the account access without a ticket (Priority: P1)

**Goal**: Managers add the account to their own groups and see what it can reach

**Independent Test**: Add the account to an own group and read a shared folder; try a foreign group and the admin group (quickstart.md section 3)

### Tests for User Story 3

- [X] T074 [P] [US3] Write `apps/service_accounts/tests/Service/AccessServiceTest.php`: own group, foreign group, unknown group (same reply as foreign), hidden group, sharing with groups disabled, read-only group backend, privileged group per role; removal by manager and instance admin but not by a service-account admin; direct shares listed without group shares
- [X] T075 [P] [US3] Write `build/integration/service_accounts_features/access.feature`: folder reachable after adding, unreachable after removal, refusal through the app, the provisioning API and `occ group:adduser`

### Implementation for User Story 3

- [X] T076 [US3] Implement `apps/service_accounts/lib/Service/AccessService.php` with "own groups" as defined in R12, group candidates, groups and direct shares
- [X] T077 [US3] Implement `apps/service_accounts/lib/Controller/AccessController.php` per contracts/management-api.md "Access" (depends on T076)
- [X] T078 [US3] Allow instance admins to change a service account's groups in `apps/settings/src/sections/account-management/components/Users/EditUserDialog.vue` and `UserFormGroups.vue`: no group-admin assignment, and the server's refusal of a privileged group is shown
- [X] T079 [US3] Build `apps/service_accounts/src/components/AccessSection.vue` and `apps/service_accounts/src/components/GroupPicker.vue` with `apps/service_accounts/src/store/access.ts` and specs: shared items, groups, add, remove, and "ask an admin" on refusal (depends on T077)
- [X] T080 [US3] Record groups added and removed by any path from the group events in `apps/service_accounts/lib/Listener/GroupChangeListener.php`, exactly once, with subjects in `apps/service_accounts/lib/Activity/Provider.php` and a test in `apps/service_accounts/tests/Listener/GroupChangeListenerTest.php`
- [X] T081 [US3] Write `tests/playwright/e2e/service_accounts/access.spec.ts`: add own group, foreign group not offered, remove
- [X] T082 [US3] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 3, and record the result for the pull request

**Checkpoint**: Accounts reach data without an admin, and never more than their manager may give

---

## Phase 6: User Story 4 - Connect a device with a short code (Priority: P1)

**Goal**: A device turns account name and six digits into its own token

**Independent Test**: Pair two devices with a code for two; a third attempt, a wrong code and an expired code are refused (quickstart.md section 4)

### Tests for User Story 4

- [X] T083 [P] [US4] Write `apps/service_accounts/tests/Service/PairingServiceTest.php`: every state change in data-model.md "sa_pairing_codes"; successes keep the wrong-try count; failed token creation returns the slot; replacing keeps the settings; managers notified once on lockout; malformed input counts nowhere
- [X] T084 [P] [US4] Write `apps/service_accounts/tests/Controller/PairingApiControllerTest.php`: identical 403 body for every reason; 429 after 20 wrong tries from one address; successes not counted; IPv6 counted by subnet
- [X] T085 [P] [US4] Write `build/integration/service_accounts_features/pairing.feature`: 20 parallel devices for a code for 10 give exactly 10 tokens; 10 parallel wrong codes end the code; 50 devices for a code for 50 all succeed; sign-in from the address stays undelayed. Tag the race scenarios `@race`
- [X] T086 [P] [US4] Add `.github/workflows/integration-service-accounts.yml`, modelled on `integration-sqlite.yml`, that runs the `@race` scenarios on PostgreSQL and MySQL with enough PHP workers; exclude `@race` from the SQLite matrix, which serialises writers

### Implementation for User Story 4

- [X] T087 [US4] Create `apps/service_accounts/lib/Migration/Version1001Date<timestamp>.php`, `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php` per data-model.md `sa_pairing_codes.id`, `sa_pairing_codes.account_uid`, `sa_pairing_codes.code_hash`, `sa_pairing_codes.salt`, `sa_pairing_codes.created_by`, `sa_pairing_codes.created_at`, `sa_pairing_codes.expires_at`, `sa_pairing_codes.max_devices`, `sa_pairing_codes.used`, `sa_pairing_codes.failed` and `sa_pairing_codes.state`. The mapper claims a slot, returns a slot and counts a wrong try with conditional `UPDATE` statements judged by affected rows (R9)
- [X] T088 [US4] Implement `apps/service_accounts/lib/Service/PairingService.php`: create and replace in one transaction that locks the account row first; HMAC with the instance secret, also run against a dummy for unknown accounts; claim the slot before creating the token; set data-model.md `service_tokens.device_name` and `service_tokens.pairing_code_id`; apply the scope in data-model.md `service_accounts.pairing_scope`; refuse when feature or account is off (depends on T087)
- [X] T089 [US4] Implement the per-address limit in `apps/service_accounts/lib/Service/PairingRateLimiter.php` on the existing `OC\Security\RateLimiting\Backend\IBackend` with its own identifier. Do not use `BruteForceProtection` or `AnonRateLimit` (R9)
- [X] T090 [US4] Implement the public `POST /pair` in `apps/service_accounts/lib/Controller/PairingApiController.php` per contracts/device-api.md "Pair a device" (depends on T088, T089)
- [X] T091 [US4] Implement `apps/service_accounts/lib/Controller/PairingController.php` per contracts/management-api.md "Pairing codes", including `409 code_active` (depends on T088)
- [X] T092 [US4] End the active code when the account is disabled, remove codes when it is deleted, and mark expired codes, in `apps/service_accounts/lib/Listener/LifecycleListener.php` and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`; extend their tests
- [X] T093 [US4] Build `apps/service_accounts/src/components/PairingSection.vue`, `apps/service_accounts/src/components/CreatePairingCodeDialog.vue` and `apps/service_accounts/src/components/SetupSheet.vue` with `apps/service_accounts/src/store/pairing.ts` and specs: scope for paired devices, device count, warning before replacing an active code, one-action replacement, printable sheet with server address, account, code, expiry and QR code of the server address, never the token (depends on T091)
- [X] T094 [US4] Record pairing successes and failures in the audit log, "device paired" and "code used up" in Activity, and notify managers of a lockout, in `apps/service_accounts/lib/Service/PairingService.php`, `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`. Unknown account names from failed requests are not written to Activity
- [X] T095 [US4] Write `tests/playwright/e2e/service_accounts/pairing.spec.ts`: create, print view, pair through the API, device visible in the token list
- [X] T096 [US4] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 4 on PostgreSQL or MySQL, and record the result for the pull request

**Checkpoint**: Scope of the 14 January beta is complete

---

## Phase 7: User Story 5 - Keep credentials from living forever (Priority: P2)

**Goal**: Managers are reminded before expiry and renew many tokens in one reviewed step

**Independent Test**: Observe a reminder for a short-lived token, renew it, let another expire, and confirm that rotation does not postpone expiry (quickstart.md section 5)

### Tests for User Story 5

- [X] T097 [P] [US5] Write `apps/service_accounts/tests/BackgroundJob/ExpiryReminderJobTest.php`: due time for long and short lifetimes, one combined notification and email per account and manager, none on the next run, again after renewal, none for disabled accounts or managers without address (email only)
- [X] T098 [P] [US5] Extend `apps/service_accounts/tests/Service/TokenServiceTest.php`: 140 tokens renewed in one call with one record each; one foreign id fails the whole call; more than 500 ids refused; expired tokens renewable until 30 days after expiry, not later; lifetime longer than a lowered maximum is capped

### Implementation for User Story 5

- [X] T099 [US5] Implement `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` and declare it in `apps/service_accounts/appinfo/info.xml`, using the reminder rule in data-model.md "service_tokens" and claiming each token through data-model.md `service_tokens.reminded_at` before sending
- [X] T100 [US5] Add the combined reminder notification with a *Renew* action to `apps/service_accounts/lib/Notification/Notifier.php` and the email to `apps/service_accounts/lib/Service/NotificationService.php`, naming tokens, account and date and linking to the renewal view (depends on T099)
- [X] T101 [US5] Complete multi-token renewal in `apps/service_accounts/lib/Service/TokenService.php` and `apps/service_accounts/lib/Controller/TokenController.php` with 1–500 ids in one transaction, without one query per token for the permission check
- [X] T102 [US5] Build `apps/service_accounts/src/components/RenewTokensDialog.vue` and selection, "expiring soon" and "expired" states in `apps/service_accounts/src/components/TokenList.vue`: scope and last use per token, the account's current groups, one confirmation, revoke as alternative; opened by the notification's link; specs beside them (depends on T101)
- [X] T103 [US5] Write `tests/playwright/e2e/service_accounts/renewal.spec.ts`: bulk renewal and renewal of an expired token
- [X] T104 [US5] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 5, measure the renewal of 140 tokens (SC-011), and record the result for the pull request

**Checkpoint**: No token lives on without a person having looked at it

---

## Phase 8: User Story 6 - Scan to me (Priority: P2)

**Goal**: A shared copier delivers into a person's own folder and can reprint only what it just delivered

**Independent Test**: Deliver from a paired device, check folder and Activity, reprint in the same visit, and confirm that nothing else can be read (quickstart.md section 6)

### Tests for User Story 6

- [X] T105 [P] [US6] Write `tests/lib/ServiceAccounts/BadgeNumberManagerTest.php`: trimmed, case-insensitive uniqueness, concurrent assignment, removal, refusal for service accounts
- [X] T106 [P] [US6] Extend `apps/provisioning_api/tests/Controller/UsersControllerTest.php`: only those who may edit the account set it, the person may only clear it, "already in use" without the holder's name, not returned to others
- [X] T107 [P] [US6] Write `apps/service_accounts/tests/Service/ScanServiceTest.php`: distinct names, path parts and forbidden characters in names, missing or read-only folder falls back to `/Scans` and informs the recipient, no space or failed write leaves no file, file access missing from the token's scope, recipient eligibility rechecked on every read
- [X] T108 [P] [US6] Write `apps/service_accounts/tests/Service/VisitServiceTest.php`: visit per token and recipient, 10-minute end not extended by reading, at most 5 newest first, file moved, deleted, replaced or edited disappears, a foreign token or other visit gives 404, a new visit shows none of the earlier scans
- [X] T109 [P] [US6] Write `build/integration/service_accounts_features/scans.feature`: upload by username and badge number, identical replies for unknown, opted-out, disabled, not allowed and service-account recipients, two parallel uploads of the same name, 429 after 10 failed identifications

### Implementation for User Story 6

- [X] T110 [US6] Create the core migration `core/Migrations/Version36000Date<timestamp>.php` for data-model.md `badge_numbers.uid`, `badge_numbers.badge_number` and `badge_numbers.badge_lower`, and raise `$OC_Version` in `version.php`
- [X] T111 [US6] Implement `lib/private/ServiceAccounts/BadgeNumberManager.php`, relying on the unique index for conflicts, and remove the number when the account is deleted (depends on T110)
- [X] T112 [US6] Add `badgeNumber` to `apps/provisioning_api/lib/Controller/AUserDataOCSController.php` and to both single-field and multi-field editing in `UsersController.php` per contracts/core-and-cli.md (depends on T111)
- [X] T113 [US6] Add *Badge number* to `apps/settings/src/sections/account-management/components/Users/UserFormFields.vue` with its conflict message, and extend `EditUserDialog.spec.ts` (depends on T112)
- [X] T114 [US6] Create `apps/service_accounts/lib/Migration/Version1002Date<timestamp>.php`, `apps/service_accounts/lib/Db/ScanVisit.php`, `apps/service_accounts/lib/Db/ScanVisitMapper.php`, `apps/service_accounts/lib/Db/ScanFile.php` and `apps/service_accounts/lib/Db/ScanFileMapper.php` per data-model.md `sa_scan_visits.id`, `sa_scan_visits.visit_key`, `sa_scan_visits.token_id`, `sa_scan_visits.recipient_uid`, `sa_scan_visits.folder_id`, `sa_scan_visits.started_at`, `sa_scan_visits.last_scan_at`, `sa_scan_visits.ended_at`, `sa_scan_files.id`, `sa_scan_files.visit_id`, `sa_scan_files.file_id`, `sa_scan_files.etag` and `sa_scan_files.created_at`
- [X] T115 [US6] Implement `apps/service_accounts/lib/Service/ScanPreferencesService.php` and `apps/service_accounts/lib/Controller/ScanPreferencesController.php` per contracts/management-api.md "Scan to me", storing data-model.md `preferences.scan_folder_id` and `preferences.scan_opt_out`; report a folder shared with others; test in `apps/service_accounts/tests/Service/ScanPreferencesServiceTest.php`
- [X] T116 [US6] Implement `PUT /accounts/{uid}/scans` in `apps/service_accounts/lib/Service/AccountService.php` and `apps/service_accounts/lib/Controller/AccountController.php`, writing data-model.md `service_accounts.scan_enabled` and `service_accounts.scan_groups`; refuse unsupported encryption (R15); remove deleted groups from the list in `apps/service_accounts/lib/Listener/LifecycleListener.php`, where an emptied list allows nobody
- [X] T117 [US6] Implement `apps/service_accounts/lib/Service/VisitService.php` with the serving conditions of data-model.md "sa_scan_visits and sa_scan_files" (depends on T114)
- [X] T118 [US6] Implement `apps/service_accounts/lib/Service/ScanService.php` per R10: recipient by username or badge number, eligibility with one neutral refusal, file access required from `LockdownManager`, sanitised name, free name chosen and written under a per-recipient lock without ever replacing a file even with locking disabled, space checks and removal of partial files (depends on T117, T115, T111)
- [X] T119 [US6] Implement `apps/service_accounts/lib/Controller/ScanController.php` per contracts/device-api.md "Deliver a scan" and "Recent scans of a visit", with the `TokenScope` attributes from R10, only for service tokens, the per-token limit on failed identifications, and content served as an attachment (depends on T118)
- [X] T120 [US6] End visits when the token is invalidated or the account is disabled, remove visits of deleted people, and delete rows one day after a visit ended, in `apps/service_accounts/lib/Listener/LifecycleListener.php`, `apps/service_accounts/lib/Listener/TokenInvalidatedListener.php` and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`; extend their tests (depends on T114)
- [X] T121 [US6] Publish "scanned by …" to the recipient's Activity only, record Scan to me setting changes and badge changes (without the number) in the audit log, and notify the recipient when the fallback folder was used, in `apps/service_accounts/lib/Activity/Provider.php`, `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Service/EventRecorder.php`
- [X] T122 [US6] Build `apps/service_accounts/src/components/ScanSection.vue` for managers, and the personal page `apps/service_accounts/src/views/ScanSettings.vue` with `apps/service_accounts/lib/Settings/ScanToMe.php` and `apps/service_accounts/lib/Sections/ScanToMeSection.php` (shown when any account offers it): folder, shared-folder warning before saving completes, opt-out, own badge number with removal; specs beside them (depends on T115, T116, T112)
- [X] T123 [US6] Write `tests/playwright/e2e/service_accounts/scans.spec.ts`: enable for selected groups, choose a shared folder and see the warning, opt out
- [X] T124 [US6] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 6, measure a 10 MB scan (SC-008), and record the result for the pull request

**Checkpoint**: Scans reach people, and a device can never read what it did not deliver in this visit

---

## Phase 9: User Story 7 - Rotate tokens and deliver them to a hub (Priority: P2)

**Goal**: Tokens change every 30 days and reach the hub without a technician; a dead hub interrupts nothing

**Independent Test**: Approve a receiver, set it, trigger a rotation, confirm receipt, stop the receiver and confirm that the old token keeps working (quickstart.md section 7)

### Tests for User Story 7

- [X] T125 [P] [US7] Move the resolver cases of `tests/lib/Http/Client/DnsPinMiddlewareTest.php` to `tests/lib/Http/Client/DnsResolverTest.php`, keeping the pinning cases, and extend `tests/lib/Net/IpAddressClassifierTest.php` with never-allowed ranges, including IPv4-mapped and NAT64 forms
- [X] T126 [P] [US7] Write `apps/service_accounts/tests/Service/DestinationPolicyTest.php`: every cell of the table in R7, unusual IP notations, default ports, internationalised host names, user info, fragment, length, mixed public and private DNS answers, and `allow_local_remote_servers` without effect
- [X] T127 [P] [US7] Write `apps/service_accounts/tests/Service/DeliveryClientTest.php`: connection pinned to the checked addresses, address check repeated per attempt, no redirect, no proxy, 10-second limit, TLS verified, reply cut at 4 KB and valid UTF-8, secret removed when plain, Base64-encoded or crossing the 4 KB limit
- [X] T128 [P] [US7] Write `apps/service_accounts/tests/Service/RotationServiceTest.php`: every transition in data-model.md "Secret states"; both secrets work while pending; expiry unchanged; late 2xx after self-rotation, revocation or disabling promotes nothing; same secret and `deliveryId` on every retry; no request to the former URL after a change; expired tokens never rotated
- [X] T129 [P] [US7] Write `apps/service_accounts/tests/BackgroundJob/DeliverTokensJobTest.php` and `RotateTokensJobTest.php`: lease prevents double sending and expires after a crash, retry times per contracts/delivery.md, one timeout postpones the other rows of that URL, delivery off does nothing
- [X] T130 [P] [US7] Write `apps/service_accounts/tests/Controller/IntegrationControllerTest.php`: `GET /self` contains nothing beyond FR-047; other tokens not identified in the log; proposal has no effect until confirmed; limits per account; ordinary app passwords refused
- [X] T131 [P] [US7] Write `build/integration/service_accounts_features/delivery.feature` with a small receiver in `build/integration/data/`: refused, approved and loopback destinations; rotation; failure; redirect; echoed token; proposal and confirmation

### Implementation for User Story 7

- [X] T132 [US7] Extract `lib/private/Http/Client/DnsResolver.php` from `lib/private/Http/Client/DnsPinMiddleware.php` without behaviour change (separate commit)
- [X] T133 [P] [US7] Add the never-allowed check (loopback, link-local, unspecified, multicast) to `lib/private/Net/IpAddressClassifier.php`
- [X] T134 [US7] Create `apps/service_accounts/lib/Migration/Version1003Date<timestamp>.php` with `apps/service_accounts/lib/Db/Delivery.php`, `DeliveryMapper.php`, `DeliveryLogEntry.php` and `DeliveryLogMapper.php` per data-model.md `sa_delivery.account_uid`, `sa_delivery.url`, `sa_delivery.set_by`, `sa_delivery.set_at`, `sa_delivery.proposed_url`, `sa_delivery.proposed_token_id`, `sa_delivery.proposed_at`, `sa_delivery_log.id`, `sa_delivery_log.account_uid`, `sa_delivery_log.created_at`, `sa_delivery_log.token_id`, `sa_delivery_log.is_test`, `sa_delivery_log.url`, `sa_delivery_log.status`, `sa_delivery_log.error`, `sa_delivery_log.duration_ms` and `sa_delivery_log.reply`
- [X] T135 [US7] Implement `apps/service_accounts/lib/Service/DestinationPolicy.php` per R7, comparing with data-model.md `policies.approved_destinations` in normalised form (depends on T132, T133)
- [X] T136 [US7] Implement `apps/service_accounts/lib/Service/DeliveryClient.php` and `apps/service_accounts/lib/Service/ReplyRedactor.php` per contracts/delivery.md and R7, writing the log for every attempt including refused destinations (depends on T135, T134)
- [X] T137 [US7] Resolve a pending secret in `getToken()` of `lib/private/Authentication/Token/PublicKeyTokenProvider.php` after a miss on the current hash, and promote it on first use; data-model.md `service_tokens.pending_hash` and `service_tokens.pending_secret` are cleared in the same transaction. Extend `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`
- [X] T138 [US7] Implement `apps/service_accounts/lib/Service/RotationService.php`: start, promote, discard and postpone, using data-model.md `service_tokens.pending_since`, `service_tokens.next_attempt_at`, `service_tokens.attempts`, `service_tokens.claimed_until` and `service_tokens.rotate_after`; discard on URL removal, delivery off and disabling, keep on URL change (R8) (depends on T137, T136)
- [X] T139 [US7] Implement `apps/service_accounts/lib/BackgroundJob/RotateTokensJob.php` and `apps/service_accounts/lib/BackgroundJob/DeliverTokensJob.php` and declare them in `apps/service_accounts/appinfo/info.xml` (depends on T138)
- [X] T140 [US7] Implement `apps/service_accounts/lib/Service/DeliveryService.php`: set with excluded tokens, remove, propose, confirm only the exact proposed URL, reject, test with the fixed sample value; limits for tests and proposals per account (depends on T136, T138)
- [X] T141 [US7] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` per contracts/management-api.md "Delivery" (depends on T140)
- [X] T142 [US7] Implement `apps/service_accounts/lib/Controller/IntegrationController.php` per contracts/device-api.md "Own token", accepting only service tokens (depends on T140)
- [X] T143 [US7] On account deletion remove settings and log, on disabling discard pending secrets, and delete log entries after 90 days, in `apps/service_accounts/lib/Listener/LifecycleListener.php` and `apps/service_accounts/lib/BackgroundJob/CleanupJob.php`; extend their tests (depends on T134, T138)
- [X] T144 [US7] Record proposals, confirmations, changes, removals, rotations and 24-hour failures through `EventRecorder`; notify managers of a waiting proposal and of a 24-hour failure, combined per account, in `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Notification/Notifier.php`
- [X] T145 [US7] Build `apps/service_accounts/src/components/DeliverySection.vue`, `DeliveryUrlDialog.vue`, `DeliveryProposal.vue` and `DeliveryLog.vue` in `apps/service_accounts/src/components/` with `apps/service_accounts/src/store/delivery.ts` and specs: affected tokens and exclusions before enabling, full proposed URL before confirming, test result, replies rendered as text only (depends on T141)
- [X] T146 [US7] Write `tests/playwright/e2e/service_accounts/admin-settings-delivery.spec.ts`: refused destination, proposal confirmation, log containing HTML shown as text
- [X] T147 [US7] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 7 with a receiver on another host, and record the result for the pull request

**Checkpoint**: Credentials change by themselves, and an outage of the hub costs nobody access

---

## Phase 10: User Story 8 - Convert an existing shared account (Priority: P2)

**Goal**: `scanner@` becomes a service account without devices with app passwords noticing

**Independent Test**: Convert an account with files, shares, app password and open session; data and app password survive, password and session do not (quickstart.md section 8)

### Tests for User Story 8

- [X] T148 [P] [US8] Write `apps/service_accounts/tests/Service/ConversionServiceTest.php`: every reason in contracts/management-api.md "Conversion" refuses and changes nothing; kept and removed credentials per R14; expiry never later than the existing one or the maximum; an error midway rolls everything back; app password still valid after the 5-minute password check
- [X] T149 [P] [US8] Write `apps/service_accounts/tests/Command/ConvertTest.php` and `ListAccountsTest.php`: exit codes, `--dry-run` changes nothing, confirmation unless `--no-interaction`
- [X] T150 [P] [US8] Write `build/integration/service_accounts_features/conversion.feature`: files, share, group and app password survive; password, browser session, remembered sign-in and OAuth access end; service-account admins and managers refused

### Implementation for User Story 8

- [X] T151 [P] [US8] Add lookup and deletion by token ids to `apps/oauth2/lib/Db/AccessTokenMapper.php` and extend `apps/oauth2/tests/Db/AccessTokenMapperTest.php`
- [X] T152 [US8] Implement `apps/service_accounts/lib/Service/ConversionService.php` per R14: preview, repeated checks, one transaction. Set data-model.md `service_accounts.converted_at`, `service_tokens.carried_over`, `service_tokens.server_rotation` and `service_tokens.created_by`; clear stored passwords from kept tokens; reset the user manager's cached account so that the new backend applies at once; send events and notifications after commit (depends on T151)
- [X] T153 [US8] Implement `apps/service_accounts/lib/Controller/ConversionController.php` per contracts/management-api.md "Conversion (instance admin)" (depends on T152)
- [X] T154 [US8] Implement `apps/service_accounts/lib/Command/Convert.php` and `apps/service_accounts/lib/Command/ListAccounts.php` per contracts/core-and-cli.md "Commands" and declare them in `apps/service_accounts/appinfo/info.xml` (depends on T152)
- [X] T155 [US8] Add *Convert to service account* for instance admins to `apps/settings/src/sections/account-management/components/Users/UserRowActions.vue` with a new `ConvertUserDialog.vue` and `ConvertUserDialog.spec.ts` beside it: managers, description, credentials kept and ended, warnings on password use and on external storages with login credentials, reasons for refusal; mark carried-over tokens in `apps/service_accounts/src/components/TokenList.vue` (depends on T153)
- [X] T156 [US8] Record conversions through `EventRecorder`, by command line without an acting person, with the notification to the new managers in `apps/service_accounts/lib/Notification/Notifier.php`
- [X] T157 [US8] Write `tests/playwright/e2e/service_accounts/conversion.spec.ts`: warning, conversion, carried-over token listed with an expiry
- [X] T158 [US8] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 8 including the wait of more than 5 minutes, and record the result for the pull request

**Checkpoint**: Existing shared accounts can move over without a visit to each device

---

## Phase 11: User Story 9 - Govern the feature (Priority: P3)

**Goal**: Instance admins set the limits and can trace every security-relevant event

**Independent Test**: Change each policy, confirm its effect on existing and new accounts, and check the audit log after a full lifecycle (quickstart.md section 9)

### Tests for User Story 9

- [X] T159 [P] [US9] Write `apps/service_accounts/tests/Service/PolicyServiceTest.php` and `apps/service_accounts/tests/Controller/PolicyControllerTest.php`: ranges; invalid input changes nothing; service-account admins read but cannot write, also not through the provisioning API's app-config endpoint; lowering the maximum shortens only longer tokens and counts them; loopback destinations not approvable; delivery off discards pending secrets
- [X] T160 [P] [US9] Write `build/integration/service_accounts_features/audit.feature`: run a full lifecycle, then expect every operation of contracts/core-and-cli.md "Audit operations" in `audit.log` with its actor, and no token value, code or badge number in `audit.log` or `nextcloud.log`
- [X] T161 [P] [US9] Write `apps/service_accounts/tests/OpenMetrics/ExportersTest.php`: counts by state, no labels with account names, file names or addresses

### Implementation for User Story 9

- [X] T162 [US9] Add writing to `apps/service_accounts/lib/Service/PolicyService.php` per data-model.md "Policies and preferences": validate everything before saving; shorten existing tokens in the same operation as lowering data-model.md `policies.max_token_lifetime_days`; normalise data-model.md `policies.approved_destinations` through `DestinationPolicy`; discard pending secrets when data-model.md `policies.delivery_enabled` is turned off; check for accounts without active manager after data-model.md `policies.manager_groups` changed
- [X] T163 [US9] Implement `apps/service_accounts/lib/Controller/PolicyController.php` per contracts/management-api.md "Policies" and record changes through `EventRecorder` (depends on T162)
- [X] T164 [US9] Build `apps/service_accounts/src/components/PolicySettings.vue` with a spec, included in `apps/service_accounts/src/views/AdminSettings.vue`: number of affected tokens before lowering the maximum, confirmation before turning the feature off, approved destinations, read-only view for service-account admins (depends on T163)
- [X] T165 [P] [US9] Implement aggregate counts as `IMetricFamily` classes in `apps/service_accounts/lib/OpenMetrics/`, following `lib/private/OpenMetrics/Exporters/UsersByBackend.php`: accounts, tokens and pairing codes by state, delivery results and scans. **Open point**: the PRD's metric list is not in the repository; ask the contributor to compare it before merging
- [X] T166 [US9] Write `tests/playwright/e2e/service_accounts/admin-settings-policies.spec.ts`: lowering the maximum, turning the feature off and on, read-only view
- [X] T167 [US9] Regenerate `apps/service_accounts/openapi.json` and the autoloader files, run this story's tests and quickstart.md section 9, and record the result for the pull request

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T168 [P] Draft the admin manual page, the installer's guide to pairing and the integrator's page on delivery, rotation and visits in `specs/001-service-accounts/documentation-drafts.md`; include the limits in plan.md "Risks" (cron, proxy, per-user-key encryption) and the AppAPI note from R3
- [X] T169 [P] Run core and app tests on PostgreSQL with `NOCOVERAGE=0 ./autotest.sh pgsql <path>` and check through `.github/workflows/phpunit-mysql.yml`, `phpunit-mariadb.yml` and `phpunit-oci.yml` that the migrations and conditional updates work on MySQL, MariaDB and Oracle
- [X] T170 Review the whole feature against spec.md FR-005–FR-008, FR-012–FR-014, FR-017, FR-031, FR-036–FR-038 and FR-051 and write the result to `specs/001-service-accounts/security-review.md` for the contributor to verify. Vulnerabilities in existing code go to the contributor for HackerOne, never into an issue
- [X] T171 [P] Measure SC-006 to SC-008 and SC-011 on an instance with hundreds of accounts and thousands of tokens; check the query plans of the token lookup, `RotateTokensJob` and `ExpiryReminderJob`, and record the results in `specs/001-service-accounts/quickstart.md`
- [X] T172 [P] Check all new pages in `apps/service_accounts/src/` for keyboard use, screen-reader names, dark and high-contrast themes, right-to-left layout and translatable texts
- [X] T173 Run `composer run cs:check`, `composer psalm`, `composer run psalm:strict`, `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `npm run lint` and `npm run build`, and fix what they report in the files of this feature
- [X] T174 Run all of `specs/001-service-accounts/quickstart.md` on a fresh instance and on one upgraded from Nextcloud 35, and correct the document where it differs from the result

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──▶ Foundational ──▶ US1 ──▶ US2 ──┬──▶ US3
                                         ├──▶ US4
                                         ├──▶ US5
                                         ├──▶ US6 ──┐
                                         ├──▶ US7 ──┼──▶ US9 ──▶ Polish
                                         └──▶ US8 ──┘
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | — |
| US2 | US1 | Pages, permissions and accounts to issue tokens for |
| US3 | US1; US2 to check access with a token | `AccessService` itself needs only US1 |
| US4 | US2 | Paired devices appear in the token list |
| US5 | US2 | Extends token list and renewal |
| US6 | US2; US4 only for the "paired device" part of its test | Any service token can deliver scans |
| US7 | US2 | Rotates tokens however they were issued |
| US8 | US2 | Lists carried-over tokens |
| US9 | US1 and US2; T162 also needs T135 and T138 from US7; T160 covers all stories | Policies act on what the stories built |

US3 to US8 do not depend on each other. They do share a few files: `LifecycleListener.php`, `CleanupJob.php`, `Activity/Provider.php`, `Notifier.php`, `EventRecorder.php`, `info.xml`, `openapi.json` and `AccountDetails.vue`. When stories are built in parallel, expect small merge conflicts there.

### Within each story

Tests first and failing, then migration and entities, services, controllers, interface, records and notifications, end-to-end test, verification.

### Pull requests

| Step in plan.md | Tasks |
|---|---|
| 1. Core: account type, sign-in, rights | T006–T013 (without `service_tokens` in T009), T031–T033, T039–T042 |
| 2. Core: service tokens | T014–T020, T057–T059, T061–T065 |
| 3. App skeleton, create, managers | T002–T005, T021–T030, T034, T035, T043–T045, T050–T053 |
| 4. Accounts list and sharing search | T036–T038, T046–T049, T054, T055 |
| 5. Tokens | T056, T060, T066–T073 |
| 6. Access | Phase 5 |
| 7. Pairing | Phase 6 |
| 8. Reminders and renewal | Phase 7 |
| 9. Badge numbers, Scan to me | Phase 8; badge numbers (T105, T106, T110–T113) as a pull request of their own |
| 10. Rotation and delivery | Phase 9; T132 with the resolver part of T125 first, on its own |
| 11. Conversion | Phase 10 |
| 12. Policies, metrics, documentation | Phases 11 and 12 |

If step 1 is merged before step 2, the `service_tokens` table gets its own migration in step 2. Steps 1 and 2 need a dedicated security review by a person.

---

## Parallel Examples

| Phase | Run together | Note |
|---|---|---|
| Foundational | T006, T007, T008 | then T009 → T010 → T012 and T013 |
| Foundational | T022, T026, T027, T028, T029 | independent files in the app |
| US1 | T031–T038 | all tests together |
| US1 | T039, T040, T041, T042 | core refusals, beside T043 |
| US1 | T047, T048 | sharing search |
| US2 | T056–T060 | all tests together |
| US2 | T061, T062, T063, T065 | core guards, beside T066 |
| US3 | T074, T075 | then T077 and T078 by two people |
| US4 | T083–T086 | then T090 and T091 by two people |
| US5 | T097, T098 | then T099 and T101 by two people |
| US6 | T105–T109 | then T110 → T113 beside T114 → T117 |
| US7 | T125–T131 | then T133 and T134 beside T132 |
| US8 | T148–T150, T151 | then T153 and T154 by two people |
| US9 | T159–T161, T165 | metrics beside policies |

---

## Implementation Strategy

### MVP first

1. Phases 1 and 2, then User Story 1. **Stop and validate** with quickstart.md section 1. This is the smallest testable increment, but such an account cannot do anything yet.
2. Add User Story 2. Stories 1 and 2 together are the first release worth using, as the spec says.

### Incremental delivery

1. Beta on 14 January 2027: Stories 1–4. If time runs short, Story 3 can ship with group changes by instance admins only.
2. By 4 February: Stories 5–9, in any order that respects the table above. Story 5 first is safest, since the first beta tokens expire after at most 90 days.
3. Feature freeze on 18 February: Phase 12 complete.

### Parallel team

After Story 2, one person each can take Stories 3 and 5, Story 4, Story 6, Story 7 and Story 8. Story 9 follows when Story 7 is merged.
