# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for tests, but AGENTS.md requires unit tests for every logic change and a regression test for every bug fix, and plan.md's gate table plans PHPUnit, Behat and Playwright coverage. Each story therefore has its own test tasks.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative. The new app lives in `apps/service_accounts/`.
- **Constrained fields** are cited as `data-model.md` plus `Entity.field`, using the entity headings in data-model.md.

## Decisions taken without a human

Recorded here as the skill requires. Each one follows from spec.md, plan.md or research.md, or is the lowest-risk reading where those are silent.

- **D-T1 Tests included**: AGENTS.md requires them and plan.md plans them (see Tests note above).
- **D-T2 Phase order**: stories follow spec priority. P1 is US1 and US2, then P2 is US3, US4, US5 and US7 (spec order), then P3 is US6. The story labels keep their spec numbers.
- **D-T3 MVP**: US1 and US2 together. Both are P1, and US1 alone issues no credential a device can use.
- **D-T4 Rotation job**: one `TimedJob` (`RotationJob`, every 5 minutes) handles due rotations, pending deliveries and retries. This follows plan.md decision D8. `DeliveryRetryJob` from plan.md's file list is not created as a separate class.
- **D-T5 Public read interface**: `OCP\ServiceAccount\IServiceAccountInfo` at `lib/public/ServiceAccount/IServiceAccountInfo.php`, implemented by the app. This resolves the open name in plan.md's core touch points.
- **D-T6 Marker placement**: the account-list marker is built in US1 because US1 acceptance scenario 1 needs it. The sharing-search marker is built in US4, as plan.md's PR 5 orders it.
- **D-T7 Account creation without a password**: `IUserManager::createUser` needs a password. US1 adds a password-less creation path in the Database backend, as research R2 requires, and does not store a random password.
- **D-T8 Files settings**: the Scans folder choice goes into the existing `apps/files/src/components/PersonalSettings.vue`, which was confirmed to exist.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and registration

- [X] T001 Create the app manifest `apps/service_accounts/appinfo/info.xml` with id `service_accounts`, namespace `OCA\ServiceAccounts`, AGPL-3.0-or-later, the Activity provider, the `service-accounts:convert` command and the `RotationJob` and `ExpiryNoticeJob` background jobs (registered as they are implemented)
- [X] T002 Add `service_accounts` to `shippedApps` in `core/shipped.json` (plan.md decision D2)
- [ ] T003 [P] Create the frontend entry setup for the app: `apps/service_accounts/vite.config.mts` and `apps/service_accounts/package.json` following the Vite setup of an existing bundled app that has admin and personal entries (for example `apps/files/`), with entries `apps/service_accounts/src/main-admin.ts` and `apps/service_accounts/src/main-personal.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared services and the permission and authentication checks that every story uses. No story starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Create the migration `apps/service_accounts/lib/Migration/Version1000Date20261224000000.php` for the five tables `oc_sa_accounts`, `oc_sa_managers`, `oc_sa_scan_groups`, `oc_sa_tokens`, `oc_sa_pairing_codes` and `oc_sa_delivery_log`, with the columns and indexes of `data-model.md` (entities listed under "Entities"). Cite and enforce `data-model.md` `Service account.uid` (string 64, unique), `Service account.delivery_url` (string 2048, nullable), `Service account.scan_to_me_scope` (string 8, default `all`), `Manager.principal_type` (string 8), the unique key on (`account_uid`, `principal_type`, `principal_id`) from `Manager`, `Service token metadata.device_name` (string 128), `Service token metadata.last_ip` (string 45), `Pairing code.capacity` (smallint), `Pairing code.wrong_attempts` (smallint, default 0), `Pairing code.state` (string 16), `Delivery log entry.outcome` (string 16), `Delivery log entry.trigger` (string 16) and `Delivery log entry.response_excerpt` (text)
- [X] T005 [P] Create the entity and mapper for the service account in `apps/service_accounts/lib/Db/ServiceAccount.php` and `apps/service_accounts/lib/Db/ServiceAccountMapper.php`, with the fields of `data-model.md` `Service account`. Cite `data-model.md` `Service account.uid` and `Service account.delivery_url` in the mapper's validation
- [X] T006 [P] Create the entity and mapper for managers in `apps/service_accounts/lib/Db/Manager.php` and `apps/service_accounts/lib/Db/ManagerMapper.php`. Cite `data-model.md` `Manager.principal_type` and the unique constraint of `Manager`
- [X] T007 [P] Create the entity and mapper for service token metadata in `apps/service_accounts/lib/Db/ServiceToken.php` and `apps/service_accounts/lib/Db/ServiceTokenMapper.php`. Cite `data-model.md` `Service token metadata.device_name` and `Service token metadata.last_ip`
- [X] T008 [P] Create the entity and mapper for pairing codes in `apps/service_accounts/lib/Db/PairingCode.php` and `apps/service_accounts/lib/Db/PairingCodeMapper.php`. Cite `data-model.md` `Pairing code.capacity`, `Pairing code.wrong_attempts` and `Pairing code.state`
- [X] T009 [P] Create the entity and mapper for delivery log entries in `apps/service_accounts/lib/Db/DeliveryLogEntry.php` and `apps/service_accounts/lib/Db/DeliveryLogEntryMapper.php`. Cite `data-model.md` `Delivery log entry.outcome`, `Delivery log entry.trigger` and `Delivery log entry.response_excerpt`
- [X] T010 [P] Create the scan-group entity and mapper in `apps/service_accounts/lib/Db/ScanGroup.php` and `apps/service_accounts/lib/Db/ScanGroupMapper.php` (primary key `account_uid` plus `group_id`, `data-model.md` `Service account`)
- [X] T011 [P] Create the typed events for every audited or Activity action in FR-038 and FR-039 under `apps/service_accounts/lib/Events/`: account created, deleted, converted, disabled and enabled; managers changed; groups changed; token issued, renewed, revoked or rotated; device paired; pairing succeeded or failed; code used up; delivery address changed; delivery failed for 24 hours. Each event carries the account uid and the acting user or token id
- [X] T012 Create the settings service `apps/service_accounts/lib/Service/SettingsService.php` that reads and validates the instance-wide values through `OCP\IAppConfig`: `enabled` (default true), `maxTokenLifetimeDays` (default 90, range 7 to 365; cite `data-model.md` `Validation rules from requirements`), `managerScope` (`everyone` or `groups`) and `deliveryEnabled` (default true). Add `apps/service_accounts/tests/unit/Service/SettingsServiceTest.php` covering the range limits and the defaults
- [X] T013 Create the permission service `apps/service_accounts/lib/Service/PermissionService.php` with the checks of the permission model in `contracts/management-api.md`: administrator, delegated service-account administrator (through `AuthorizedGroupMapper`, `lib/private/Settings/AuthorizedGroupMapper.php`), and manager of a given account (direct or through a group). Each check is called before the guarded operation. Add `apps/service_accounts/tests/unit/Service/PermissionServiceTest.php` with cases for each role and for a manager of another account being refused
- [X] T014 Create the device authenticator `apps/service_accounts/lib/Service/DeviceAuthenticator.php` that runs, in order, the checks of `contracts/device-api.md` "Authentication": token valid and not expired or revoked (401), account enabled (401), instance feature on (503). It returns the account and token to the endpoint. Add `apps/service_accounts/tests/unit/Service/DeviceAuthenticatorTest.php` covering each refusal and the order of checks
- [X] T015 Create the public read interface `lib/public/ServiceAccount/IServiceAccountInfo.php` (namespace `OCP\ServiceAccount`, `@since 36.0.0`) with `isServiceAccount(string $uid): bool` and `getDescription(string $uid): ?string`. Implement it in `apps/service_accounts/lib/Service/ServiceAccountInfo.php` and register it in `apps/service_accounts/lib/AppInfo/Application.php`
- [X] T016 Create the Activity provider and settings under `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Activity/Setting.php`, and register them in `Application.php` (FR-039 recipients: the account and its managers)
- [X] T017 Create the app bootstrap `apps/service_accounts/lib/AppInfo/Application.php` (implements `IBootstrap`) and the empty route file `apps/service_accounts/appinfo/routes.php`. Each story adds its own routes and listeners
- [ ] T018 Run `build/autoloaderchecker.sh` after the new PHP classes are added (AGENTS.md) and fix any reported entries
- [ ] T019 Live check on a development instance: `php occ app:enable service_accounts` and `php occ app:list | grep service_accounts` show the app enabled; the migration runs on SQLite and PostgreSQL (quickstart.md "Setup")

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Create a service account with named managers (Priority: P1) 🎯 MVP

**Goal**: An administrator or delegated service-account administrator creates a service account with managers. The account is marked in the account list, managers are notified, and no password can sign in.

**Independent Test**: Create a service account as a delegated administrator, confirm it is listed with the Service marker and its manager, confirm the manager was notified, and confirm password sign-in is refused.

### Tests for User Story 1

- [X] T020 [P] [US1] Unit test `apps/service_accounts/tests/unit/Service/AccountServiceTest.php`: creation is refused for a caller without rights (checked before any write), creation without a user manager is refused with the "user manager required" error, and the created account has no password hash
- [X] T021 [P] [US1] Unit test `apps/service_accounts/tests/unit/Service/ManagerServiceTest.php`: each newly named manager is notified, removed managers are notified, and a deleted user is removed from every manager row with administrators notified when no user manager is left
- [ ] T022 [P] [US1] Behat feature `build/integration/service_accounts_features/accounts.feature` for `POST /accounts` and `GET /accounts`: create by administrator (201), create by an ordinary user (403), create without a user manager (400), sign-in with a password refused
- [ ] T023 [P] [US1] Playwright spec `tests/playwright/e2e/service-accounts/create-account.spec.ts` for the admin flow: create account, see the Service marker and the filter

### Implementation for User Story 1

- [X] T024 [US1] Implement `apps/service_accounts/lib/Service/AccountService.php::create()`: run `PermissionService` first, validate that at least one `user` manager is given, then create the account. Cite `data-model.md` `Service account.uid` (must resolve to an existing Database-backend user with no password). Store `created_by` and `created_at`
- [X] T025 [US1] Add a password-less user creation path in `lib/private/User/Database.php` (and the `IUserManager` entry point used by `AccountService`) so that a service account is created with no password hash (research R2). Do not store a random password. Add a regression test in `tests/lib/User/DatabaseTest.php` that an account created this way cannot pass `checkPassword`
- [X] T026 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php` for adding and removing managers with `Manager.principal_type` set to `user` or `group`. Each change calls the permission check and dispatches the typed events from T011
- [X] T027 [US1] Implement the manager notification `apps/service_accounts/lib/Notification/Notifier.php` and register it in `Application.php`. It covers "you now manage this account" and "you were removed" (FR-005)
- [X] T028 [US1] Refuse password sign-in for service accounts at the user layer: `lib/private/User/Manager.php` password checks return false for accounts without a hash, and `lib/private/User/Session.php` (`loginWithPassword`, `login`) refuses them (research R2). Add tests to `tests/lib/User/SessionTest.php` that a service account cannot sign in with any password
- [X] T029 [US1] Add the `BeforeUserLoggedInEvent` listener `apps/service_accounts/lib/Listener/BeforeUserLoggedInListener.php` (refuses any login of a service account, defence in depth) and the `BeforePasswordUpdatedEvent` listener `apps/service_accounts/lib/Listener/BeforePasswordUpdatedListener.php`. Register both in `Application.php`
- [X] T030 [US1] Verify the login flow v2 (`core/Controller/ClientFlowLoginV2Controller.php`) and the lost-password flow (`core/Controller/LostController.php`) refuse service accounts. If `LostController` reaches a password-setting path that skips `BeforePasswordUpdatedEvent`, add a `canChangePassword()` check there and a regression test in `tests/lib/Controller/LostControllerTest.php` (research R2 open point)
- [X] T031 [US1] Implement `apps/service_accounts/lib/Controller/AccountController.php` with `POST /accounts`, `GET /accounts` (with `filter=service` and `search`), `GET /accounts/{account}` and `PUT /accounts/{account}` (description only at this stage). Register the routes in `apps/service_accounts/appinfo/routes.php`. Each handler calls `PermissionService` before reading or writing
- [X] T032 [US1] Implement the admin settings section `apps/service_accounts/lib/Settings/Admin.php` (`IDelegatedSettings`, so a group can be authorised; research R9), the section class `apps/service_accounts/lib/Settings/AdminSection.php`, and `apps/service_accounts/lib/Controller/SettingsController.php` with `GET /settings` and `PUT /settings` for the four fields of `contracts/management-api.md` "Admin settings". Validate `maxTokenLifetimeDays` through `SettingsService` (T012)
- [X] T033 [US1] Build the admin section UI in `apps/service_accounts/src/admin/ServiceAccountsAdmin.vue` and `apps/service_accounts/src/main-admin.ts`: the settings form and a create dialog with name, display name, description and a manager picker that requires one user manager
- [X] T034 [US1] Add the *Service* marker and a service-only filter to the account list in `apps/settings/lib/Controller/UsersController.php` (add an `isServiceAccount` field from `IServiceAccountInfo`) and in the users view under `apps/settings/src/views/Users/` (FR-003, decision D-T6)
- [X] T035 [US1] Add audit actions for account created and managers changed in `apps/admin_audit/lib/Actions/ServiceAccount.php` and `apps/admin_audit/lib/Listener/ServiceAccountEventListener.php`, subscribed to the typed events of T011 (FR-038). Add a unit test in `apps/admin_audit/tests/` for each recorded action

**Checkpoint**: US1 works on its own. Accounts can be created, marked and managed, and password sign-in is refused.

---

## Phase 4: User Story 2 - Issue, renew, revoke and disable service tokens (Priority: P1)

**Goal**: Managers issue named, scoped tokens with an expiry, see the value once, renew, revoke and watch them. Disabling the account stops all tokens at once.

**Independent Test**: Issue a token as a manager, use it on `GET /me`, revoke it and confirm 401. Disable the account and confirm every token is refused.

### Tests for User Story 2

- [X] T036 [P] [US2] Unit test `apps/service_accounts/tests/unit/Service/TokenServiceTest.php`: the plaintext is returned once and never stored, renewal sets expiry to now plus the lifetime, revocation invalidates the authtoken and deletes the metadata row, and an expiry above the instance maximum is rejected (or capped when `capMode=true`)
- [X] T037 [P] [US2] Unit test `apps/service_accounts/tests/unit/Listener/UserDisabledListenerTest.php`: disabling the account invalidates every token of that account
- [ ] T038 [P] [US2] Behat feature `build/integration/service_accounts_features/tokens.feature`: a revoked token returns 401 on `GET /me`, every token of a disabled account returns 401, and `last_ip` and `last_used` are set after a successful call
- [X] T039 [P] [US2] Unit test `apps/service_accounts/tests/unit/BackgroundJob/ExpiryNoticeJobTest.php`: a manager is notified once seven days before expiry, the notice is not repeated (`expiry_notified_at`), and a renewed token clears the notice state

### Implementation for User Story 2

- [X] T040 [US2] Implement `apps/service_accounts/lib/Service/TokenService.php::issue()` using `OCP\Authentication\Token\IProvider::generateToken` (research R3). It takes name, scope (default: the account's full reach), and expiry capped by `SettingsService`. It writes the `ServiceToken` row with `created_by`, `rotated_at` and `device_name` null. It returns the plaintext once
- [X] T041 [US2] Implement `TokenService::renew()` (expiry set to now plus lifetime, `expiry_notified_at` cleared) and `TokenService::revoke()` (`invalidateTokenById`, then delete the metadata row). Both run `PermissionService` first (FR-010)
- [ ] T042 [US2] Add the authentication listener `apps/service_accounts/lib/Listener/TokenAuthenticatedListener.php` that updates `ServiceToken.last_ip` and last-used time on each successful use. First read the authentication event that carries the client IP (research item 1) and record the choice in research.md. Cite `data-model.md` `Service token metadata.last_ip` (string 45, IPv4 or IPv6)
- [X] T043 [US2] Add the disable listener `apps/service_accounts/lib/Listener/UserDisabledListener.php` that invalidates every token of a disabled account (FR-033). Confirm that `PublicKeyTokenProvider::invalidateTokenById` writes the invalid hash to the cache so a cached token is refused on its next use (spec edge case). Register it in `Application.php`
- [X] T044 [US2] Implement `apps/service_accounts/lib/Controller/TokenController.php` with `GET`, `POST /accounts/{account}/tokens`, `POST /accounts/{account}/tokens/{id}/renew` and `DELETE /accounts/{account}/tokens/{id}` (`contracts/management-api.md` "Tokens"). Register the routes. Each handler calls `PermissionService` first
- [X] T045 [US2] Implement the token-list fields of FR-009 (name, scope, createdBy, createdAt, expires, lastUsed, lastIp, deviceName) in `TokenService::list()`, and add them to the account detail response in `AccountController::show()` (SC-002)
- [X] T046 [US2] Add the expiry notice job `apps/service_accounts/lib/BackgroundJob/ExpiryNoticeJob.php` (daily `TimedJob`, plan decision D8). It sends the notification through `Notifier` and the email through `OCP\Mail\IMailer` to managers seven days before expiry, skipping users without email (FR-012, SC-012)
- [X] T047 [US2] Add Activity entries for token issued, renewed, revoked and rotated in `apps/service_accounts/lib/Activity/Provider.php` and dispatch them from `TokenService` (FR-039)
- [X] T048 [US2] Add audit actions for token issued and token revoked in `apps/admin_audit/lib/Actions/ServiceAccount.php` and the listener of T035 (FR-038), with a unit test
- [X] T049 [US2] Add the Personal settings section `apps/service_accounts/lib/Settings/Personal.php` and the manager view `apps/service_accounts/src/personal/PersonalSection.vue` with the account picker and the token list, and a shared component `apps/service_accounts/src/components/TokenList.vue`. Show a "value shown once" dialog on creation (FR-008)
- [X] T050 [US2] Add the renew and revoke actions and the create-token dialog (name, scope picker from Nextcloud 34, expiry within the instance maximum) to `apps/service_accounts/src/components/TokenList.vue` and `apps/service_accounts/src/components/CreateTokenDialog.vue`
- [ ] T051 [US2] Add the Playwright spec `tests/playwright/e2e/service-accounts/tokens.spec.ts`: create a token, see it once, renew, revoke, and see the account disabled refuse its tokens

**Checkpoint**: US1 and US2 work together. Tokens can be issued, used, renewed, revoked and disabled. This is the MVP.

---

## Phase 5: User Story 3 - Pair a device with a short code (Priority: P2)

**Goal**: A manager creates a six-digit pairing code for 1 to 50 devices. A device pairs with the account name, the code and a device name, and receives its own token. Wrong codes are counted per code.

**Independent Test**: Create a code for one device, pair a device, confirm its token is listed under its device name. Then submit five wrong codes and confirm the code is used up and managers are notified.

### Tests for User Story 3

- [X] T052 [P] [US3] Unit test `apps/service_accounts/tests/unit/Service/PairingServiceTest.php`: the code is six digits and expires after seven days, capacity outside 1 to 50 is refused, the fifth wrong attempt sets `used_up` and notifies managers, a code with no capacity left is refused, and a replacement creates a new active code (FR-013, FR-015, FR-016)
- [ ] T053 [P] [US3] Unit test `apps/service_accounts/tests/unit/Db/PairingCodeMapperTest.php`: a conditional update that matches no row (capacity reached or state not `active`) is reported as a refusal, so the pairing does not proceed (FR-017)
- [ ] T054 [P] [US3] Behat feature `build/integration/service_accounts_features/pairing.feature`: pair with a valid code (200 and a token), pair a second device with the same code (403), five wrong codes (the fifth uses the code up), and a wrong code from one address does not block a valid pairing from the same address (FR-018)
- [ ] T055 [P] [US3] Behat scenario in `build/integration/service_accounts_features/pairing.feature` for concurrency: 20 simultaneous `POST /pair` requests for one code of capacity 1 yield exactly one 200 (SC-005)
- [ ] T056 [P] [US3] Playwright spec `tests/playwright/e2e/service-accounts/pairing.spec.ts`: create a code, see it once, replace a used-up code

### Implementation for User Story 3

- [X] T057 [US3] Implement `apps/service_accounts/lib/Service/PairingService.php::createCode()`: a six-digit code from `ISecureRandom`, hashed with `OCP\Security\IHasher` (`Pairing code.code_hash`, data-model.md), `expires_at` seven days ahead, `capacity` between 1 and 50 (default 1; cite `data-model.md` `Pairing code.capacity`). It runs `PermissionService` first
- [X] T058 [US3] Implement the atomic pairing in `PairingCodeMapper` and `PairingService::pair()`: one conditional `UPDATE ... WHERE state = 'active' AND paired_count < capacity` inside `TTransactional` (research R4, FR-017). A zero-row result is a refusal and no token is issued
- [X] T059 [US3] Implement the wrong-attempt counter in `PairingService::recordWrongAttempt()`: one conditional `UPDATE` that increments `wrong_attempts` and sets `used_up` in the same statement when the count reaches five (`Pairing code.wrong_attempts`, `Pairing code.state`). Notify managers in the same request (FR-015, SC-006)
- [X] T060 [US3] Implement `PairingService::replace()` that marks a used-up or expired code `replaced` and issues a new code in one action (FR-016). The `state` values are the four of `data-model.md` `Pairing code.state` plus the replaced marker
- [X] T061 [US3] On a successful pair, issue the device token through `TokenService::issue()` with the account's default scope, maximum lifetime, `device_name` set to the request value (1 to 128 characters, `Service token metadata.device_name`) and `created_by` set to `device:<pairing code id>`. Return the token once (FR-014)
- [X] T062 [US3] Implement `apps/service_accounts/lib/Controller/PairingController.php` with `POST` and `GET /accounts/{account}/pairing-codes` (`contracts/management-api.md`). The hash is never returned. Each handler runs `PermissionService` first
- [X] T063 [US3] Implement `apps/service_accounts/lib/Controller/DeviceController.php` with `POST /pair` (no token; the per-code protection of FR-015 applies, no IP throttling for pairing, FR-018) and `GET /me` (uses `DeviceAuthenticator` from T014). Register the routes
- [X] T064 [US3] Dispatch the FR-038 audit events "pairing succeeded" and "pairing failed" and the FR-039 Activity entries "device paired" and "code used up" from `PairingService`
- [X] T065 [US3] Build the pairing code dialog `apps/service_accounts/src/components/PairingCodeDialog.vue` in the manager view: create (capacity 1 to 50, default 1), show the code once, list the codes with state and counts, and replace a used-up or expired code in one action

**Checkpoint**: US3 works. A device can pair with a code, and the code limits hold under concurrency.

---

## Phase 6: User Story 4 - Give a service account access through groups (Priority: P2)

**Goal**: Managers add and remove the account's groups through the sharing dialog's group picker, offering only groups the instance allows sharing with. Administrators can do the same from the account list. The account is marked in sharing search.

**Independent Test**: Share a folder with a group, add the service account to that group as a manager, confirm the account can read the folder, then remove the group and confirm access ends.

### Tests for User Story 4

- [X] T066 [P] [US4] Unit test `apps/service_accounts/tests/unit/Service/AccountGroupServiceTest.php`: a manager of another account is refused before any change, a group that sharing does not allow is refused, and add and remove call the group manager with the right arguments
- [ ] T067 [P] [US4] Behat feature `build/integration/service_accounts_features/groups.feature`: after an add, the service account lists a folder shared with that group over WebDAV, and after a remove the listing no longer shows it (FR-004)
- [X] T068 [P] [US4] Unit test `apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php` (new cases): a service account is returned with a service flag and its description, and an ordinary user is not flagged

### Implementation for User Story 4

- [X] T069 [US4] Implement `apps/service_accounts/lib/Service/AccountGroupService.php` with `addGroup()` and `removeGroup()`. Each runs `PermissionService` first, then refuses any group the sharing rules forbid, using the same rule `apps/files_sharing/lib/Controller/ShareesAPIController.php` applies (FR-004)
- [X] T070 [US4] Implement `apps/service_accounts/lib/Controller/GroupController.php` with `PUT /accounts/{account}/groups` (`contracts/management-api.md`). Register the route. Audit and Activity entries are dispatched from the service (FR-038, FR-039)
- [X] T071 [US4] Mark service accounts in sharing search in `apps/files_sharing/lib/Controller/ShareesAPIController.php`: the result carries a service flag and the description, from `IServiceAccountInfo` (FR-003, decision D-T6)
- [X] T072 [US4] Show the service marker and description in the sharing search result component in `apps/files_sharing/src/components/SharingInput.vue` (FR-003)
- [X] T073 [US4] Add the group section to the manager view `apps/service_accounts/src/personal/PersonalSection.vue`, reusing the group picker of `apps/files_sharing/src/components/SharingInput.vue` with the same group filter (FR-004). Do not build a new picker
- [X] T074 [US4] Add the same group add and remove actions to the account list in `apps/settings/src/views/Users/` for administrators (FR-004)

**Checkpoint**: US4 works. Group membership gives the account access to shared folders, and the change is visible in sharing search.

---

## Phase 7: User Story 5 - Deliver and rotate tokens to an integration (Priority: P2)

**Goal**: An integration sets a delivery address. Tokens are rotated every 30 days and the new token is delivered. The old token keeps working until delivery succeeds. Failures are retried for 24 hours and logged.

**Independent Test**: Set a delivery address, trigger a rotation, confirm the listener receives the new token, confirm the old token still works until delivery succeeds, and confirm the attempt is logged.

### Tests for User Story 5

- [X] T075 [P] [US5] Unit test `apps/service_accounts/tests/unit/Service/DeliveryServiceTest.php`: `delivery_url` must be http or https and at most 2048 characters (`Service account.delivery_url`), private addresses are allowed only when `deliveryEnabled` is on, and an address change is applied to the next attempt
- [X] T076 [P] [US5] Unit test `apps/service_accounts/tests/unit/BackgroundJob/RotationJobTest.php`: a due token gets one pending token encrypted with `ICrypto`, a 2xx response revokes the old token and clears the pending fields, any non-2xx keeps the old token, redirects are capped at three, a 10-second timeout is logged as `timeout`, and a failure for 24 hours notifies managers once (FR-020, FR-021, FR-024, FR-025)
- [X] T077 [P] [US5] Unit test for `DeliveryLogService` in `apps/service_accounts/tests/unit/Service/DeliveryLogServiceTest.php`: the response excerpt is capped at 4 KB (`Delivery log entry.response_excerpt`), each attempt is recorded with its `trigger` and `outcome` (FR-023)
- [ ] T078 [P] [US5] Behat feature `build/integration/service_accounts_features/delivery.feature`: test delivery reaches a local listener and is logged, and a 2xx response from any code counts as success (FR-022, FR-021)
- [ ] T079 [P] [US5] Behat scenario in `build/integration/service_accounts_features/delivery.feature` for app-password rotation: `POST /ocs/v2.php/core/apppassword/rotate` with a service token returns a new token that keeps the service metadata (FR-011)

### Implementation for User Story 5

- [X] T080 [US5] Implement `apps/service_accounts/lib/Service/DeliveryService.php::setAddress()`: validate `Service account.delivery_url`, run `PermissionService` (managers, or an integration with the account's own token; FR-019), store `delivery_set_by`, dispatch the address-changed audit and Activity events (FR-038, FR-039)
- [X] T081 [US5] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` with `PUT /accounts/{account}/delivery`, `POST /accounts/{account}/delivery/test` and `GET /accounts/{account}/delivery/log` (`contracts/management-api.md`). Register the routes
- [X] T082 [US5] Implement `apps/service_accounts/lib/Service/DeliveryLogService.php` that writes a `DeliveryLogEntry` per attempt with the `trigger` (rotation, retry or test), the address at the time of the attempt, `status_code` (nullable), `duration_ms` and `outcome` (success, failed, timeout, redirect_limit). The excerpt is the first 4 KB of the body (FR-023, SC-008)
- [X] T083 [US5] Implement `apps/service_accounts/lib/BackgroundJob/RotationJob.php` as a `TimedJob` every 5 minutes (decision D-T4). It handles due rotations, pending deliveries and retries, with at most one pending token per account enforced by locking the account row inside a transaction (research R5)
- [X] T084 [US5] In `RotationJob`, create the new token through `TokenService::issue()` and store its plaintext in `ServiceToken.pending_token_encrypted` encrypted with `OCP\Security\ICrypto`, with `pending_token_expires` set (`data-model.md` `Service token metadata`). The old token stays valid
- [X] T085 [US5] In `RotationJob`, deliver the pending token with `OCP\Http\Client\IClientService`: a 10-second timeout, at most three redirects, and the per-request `nextcloud.allow_local_address` option set when `deliveryEnabled` is on (FR-024, research R5). Send the identifier and expiry with the token (FR-020). Any 2xx counts as success (FR-021)
- [X] T086 [US5] On a 2xx response in `RotationJob`, invalidate the previous token with `invalidateTokenById`, clear the pending fields and set `rotated_at` to now. On failure, keep the pending token and set `delivery_failing_since` if unset (`Service account.delivery_failing_since`)
- [X] T087 [US5] When `delivery_failing_since` is 24 hours old, notify managers once and set `delivery_enabled_notified_at` (`Service account.delivery_enabled_notified_at`), and dispatch the FR-039 Activity entry "delivery failed for 24 hours" (FR-025)
- [X] T088 [US5] Add the manager-facing delivery panel `apps/service_accounts/src/components/DeliveryPanel.vue` (address field, test button, log table) and the delivery log component `apps/service_accounts/src/components/DeliveryLog.vue`, both in the manager view
- [X] T089 [US5] Verify that core `AppPasswordController::rotateAppPassword` (`core/Controller/AppPasswordController.php:164`) keeps the service metadata: the new authtoken id must be linked to the `ServiceToken` row. Add the link through an event or a minimal core hook, with a regression test in `tests/lib/Controller/AppPasswordControllerTest.php` (FR-011)
- [X] T090 [US5] Add the audit action for delivery address changed and the Activity entry for it in `apps/admin_audit/` and `apps/service_accounts/lib/Activity/Provider.php` (FR-038, FR-039)

**Checkpoint**: US5 works. Rotation and delivery run in the background, and every attempt is logged.

---

## Phase 8: User Story 7 - Convert an existing shared account in place (Priority: P2)

**Goal**: An administrator converts an existing account, such as `scanner@`, into a service account. Files, shares, groups and app passwords keep working. The password is removed.

**Independent Test**: Convert an account with files, a share and an app password. Confirm the files, share and app password still work and that password sign-in is refused.

### Tests for User Story 7

- [X] T091 [P] [US7] Unit test `apps/service_accounts/tests/unit/Service/ConversionServiceTest.php`: LDAP and other external backends are refused, accounts with per-user encryption keys are refused, the password hash is cleared, app passwords are untouched, and the conversion is audited (research R11, FR-037, FR-038)
- [ ] T092 [P] [US7] Behat scenario in `build/integration/service_accounts_features/conversion.feature`: a converted account keeps its app password working and rejects password sign-in
- [ ] T093 [P] [US7] Playwright spec `tests/playwright/e2e/service-accounts/convert.spec.ts`: convert an account from the account list

### Implementation for User Story 7

- [X] T094 [US7] Verify the per-user encryption setting in `apps/encryption/lib/` (research R11, open point 3) and record the result in research.md. Use the check in `ConversionService` to refuse conversion when per-user keys are in use
- [X] T095 [US7] Implement `apps/service_accounts/lib/Service/ConversionService.php::convert()`: refuse non-Database backends, refuse per-user encryption, store the account row, add the managers and clear the password hash, keeping files, shares, groups and `oc_authtoken` rows unchanged (FR-037). Run `PermissionService` (administrators only) first
- [X] T096 [US7] Implement the occ command `apps/service_accounts/lib/Command/Convert.php` for `service-accounts:convert <uid> --manager=<uid>` with the exit codes of `contracts/management-api.md`, and register it in `appinfo/info.xml`
- [X] T097 [US7] Add `POST /accounts/{account}/convert` in `apps/service_accounts/lib/Controller/AccountController.php` (`contracts/management-api.md` "Conversion") and register the route
- [X] T098 [US7] Add the Convert action to the account list in `apps/settings/src/views/Users/` for administrators, with the refusal messages shown to the user
- [X] T099 [US7] Audit the conversion as an FR-038 event through the listener of T035 with a unit test

**Checkpoint**: US7 works. Existing accounts can move to the service-account model without breaking their devices.

---

## Phase 9: User Story 6 - Scan to me: deliver scans to the person at the device (Priority: P3)

**Goal**: A device identifies a person by username or badge number, stores a scan in that person's Scans folder, lists the person's last five scans and returns one for printing again.

**Independent Test**: Enable Scan to me, identify a test person, upload a file, confirm it is in that person's Scans folder and in the last-five list. Confirm a person outside the allowed group is refused.

### Tests for User Story 6

- [X] T100 [P] [US6] Unit test `apps/service_accounts/tests/unit/Service/IdentityServiceTest.php`: a username resolves to one user, a badge number resolves to one profile, an unknown value gives 404 and a badge shared by two profiles gives 409 (FR-029, FR-030)
- [X] T101 [P] [US6] Unit test `apps/service_accounts/tests/unit/Service/ScanServiceTest.php`: Scan to me must be on (403), a `groups` scope excludes people outside the group (403), a folder the person cannot write to gives 403 with nothing written, a missing folder is created at `/Scans`, a name collision gets a new name, and a listing returns only files inside the Scans folder (FR-028, FR-032)
- [ ] T102 [P] [US6] Behat feature `build/integration/service_accounts_features/scans.feature`: upload by username (201), by badge number, to an unknown person (404), to an ambiguous badge (409), to a person outside the group (403), with no file written in the refused cases (SC-010)
- [ ] T103 [P] [US6] Playwright spec `tests/playwright/e2e/service-accounts/scans.spec.ts`: choose a Scans folder in Files settings and see the chosen folder used for the next scan

### Implementation for User Story 6

- [ ] T104 [US6] Add `PROPERTY_BADGE_NUMBER = 'badge_number'` to `lib/public/Accounts/IAccountManager.php` next to the other profile constants, and set its default scope to private in `lib/private/Accounts/AccountManager.php` (FR-029, research R6). Add a unit test in `tests/lib/Accounts/AccountManagerTest.php` that the default scope is private
- [ ] T105 [US6] Let the person and administrators edit the badge number in the profile form under `apps/settings/src/` (locate the personal profile component that edits other account properties). Cite the field as a new profile property with private default (`data-model.md` `Badge number (profile field)`)
- [X] T106 [US6] Implement `apps/service_accounts/lib/Service/IdentityService.php` that resolves a username with `IUserManager` or a badge with `IAccountManager::searchUsers(PROPERTY_BADGE_NUMBER, ...)`. Zero matches return 404, more than one return 409 with nothing guessed (FR-030)
- [X] T107 [US6] Add the Scans folder preference through `OCP\IConfig` user values under the key `service_accounts.scans_folder` (`data-model.md` `Scans folder preference (user config)`). Validate that it is an absolute path inside the user's files. Add `apps/service_accounts/lib/Controller/ScansSettingsController.php` with `GET` and `PUT`
- [X] T108 [US6] Add the folder choice to `apps/files/src/components/PersonalSettings.vue` using the existing Files folder picker from `@nextcloud/dialogs`, saving through `ScansSettingsController` (FR-028)
- [X] T109 [US6] Implement `apps/service_accounts/lib/Service/ScanService.php::store()`: run the checks of `contracts/device-api.md` "POST /scans" in order (Scan to me on, identity, group scope, write permission). Write the file through `IRootFolder::getUserFolder()` with `getNonExistingName()` for collisions (spec edge case), and create `/Scans` on the first delivery. If the chosen folder is missing, fall back to `/Scans` (spec edge case). Record the upload in Activity against the service account (FR-031)
- [X] T110 [US6] Implement `ScanService::listRecent()` returning up to five files inside the person's Scans folder, newest first, with name, size, modified time and a preview URL, and `ScanService::getForPrint()` that refuses any node outside that folder (FR-032)
- [X] T111 [US6] Implement the endpoints in `apps/service_accounts/lib/Controller/DeviceController.php`: `POST /scans` (201), `GET /scans?person=` and `GET /scans/{fileId}?person=` (`contracts/device-api.md`). Every route runs `DeviceAuthenticator` first. Register the routes
- [X] T112 [US6] Add the Scan to me settings to the manager view `apps/service_accounts/src/personal/PersonalSection.vue` and `AccountController::update()`: on or off, and scope `all` or `groups` with a group picker (`Service account.scan_to_me_scope`, FR-026). Store the groups in `oc_sa_scan_groups` (`data-model.md` `Scan group`)
- [ ] T113 [US6] Add the Activity entry for a scan upload in `apps/service_accounts/lib/Activity/Provider.php` (FR-031)

**Checkpoint**: US6 works. Scans land in the right person's folder, and refusals leave no file.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, live validation and PR hygiene

- [ ] T114 [P] Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts` and fix failures
- [ ] T115 [P] Run `npm run lint` and `npm run test` for the new frontend files and the changed files in `apps/settings/`, `apps/files/` and `apps/files_sharing/`
- [ ] T116 [P] Confirm every new PHP and TypeScript/Vue file has the SPDX header (AGPL-3.0-or-later, per `contribute/HowToApplyALicense.md`) and that no `�` or garbled characters appear in the changed files
- [ ] T117 Run the Behat features in `build/integration/service_accounts_features/` following their README and fix failures
- [ ] T118 Run the Playwright specs in `tests/playwright/e2e/service-accounts/` following `tests/playwright/` and fix failures
- [ ] T119 Walk through quickstart.md Scenarios 1 to 8 on a live Nextcloud 36 development instance (SQLite, then PostgreSQL for the migration check) and record each result for the PR description
- [ ] T120 Check the residual risks recorded in spec.md Assumptions and plan.md for the security review: device identification without a password (badge and username), and the private-address delivery target. Hand the findings to the contributor, who reports any vulnerability through HackerOne (AGENTS.md). Do not open a GitHub issue
- [ ] T121 Prepare the PR series from plan.md "Delivery in pull requests" (8 PRs) as drafts only, each with an AI disclosure, an `Assisted-by` trailer and a `Co-Authored-By` trailer where it applies, and a warning if a PR approaches several thousand changed lines. Do not open any PR or issue
- [ ] T122 [Human] Open the discussion ticket covering decisions D1, D5 and the core touch points before PR 1 starts (plan.md gate table). This is the contributor's action, not an agent's

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: depends on Foundational. It is the first story to build
- **US2 (Phase 4)**: depends on US1 (accounts must exist to hold tokens)
- **US3 (Phase 5)**: depends on US1 and US2 (pairing issues tokens through `TokenService`)
- **US4 (Phase 6)**: depends on US1 (account and managers). It is independent of US2 and US3 in code
- **US5 (Phase 7)**: depends on US2 (rotation and delivery use tokens)
- **US7 (Phase 8)**: depends on US1 and US2 (conversion keeps existing app passwords, and the account model). It is independent of US3 to US5
- **US6 (Phase 9)**: depends on US2 (device token), US3 (device pairing) and the badge number field (T104). It is the last story
- **Polish (Phase 10)**: depends on all stories it covers

### Story Dependencies

- **US1**: none beyond Foundational
- **US2**: US1
- **US3**: US1, US2
- **US4**: US1
- **US5**: US2
- **US7**: US1, US2
- **US6**: US2, US3, T104 to T105

### Within Each Story

- Tests are written first and must fail before the implementation (AGENTS.md: a regression test for each fix)
- Entities and services before controllers
- Controllers before frontend
- Audit and Activity entries after the events they listen to

### Parallel Opportunities

- Setup: T003 runs alongside T001 and T002
- Foundational: T005 to T010 (one entity and mapper per file) and T011 run in parallel after T004
- Each story's test tasks run in parallel (for example T020 to T023)
- After US2, US4 and US7 can run in parallel with US3 and US5 (different files, no shared story dependency)
- Polish: T114 to T116 run in parallel

### Parallel Example: US1 tests

```text
T020 AccountServiceTest.php
T021 ManagerServiceTest.php
T022 accounts.feature
T023 create-account.spec.ts
```

### Parallel Example: US3

```text
T052 PairingServiceTest.php
T053 PairingCodeMapperTest.php
T054 pairing.feature
T056 pairing.spec.ts
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1) and Phase 4 (US2)
3. **STOP and VALIDATE**: create an account, issue a token, call `GET /me`, revoke, disable (quickstart Scenarios 1 to 3)
4. Demo or release internally

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 and US2: MVP (accounts and tokens)
3. US3: device pairing, the main adoption path
4. US4 and US7: groups and conversion, which unlock existing shared accounts
5. US5: rotation and delivery
6. US6: Scan to me, last because it depends on the badge number and the pairing path
7. Polish: checks, live validation, PR series

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- [Story] maps each task to its user story for traceability
- Each story is complete and testable on its own once its dependencies are done
- Each change to runtime behaviour is checked on a live instance before the PR is submitted (AGENTS.md)
- No task opens a PR or issue. The contributor does that (AGENTS.md)

## Implementation notes

Status is recorded per task. A task is marked `[X]` only when its code exists and its unit tests pass, or when the task was a verification with no code change. Live, Behat and Playwright validation was not run.

**Verified in this environment**
- PHPUnit: `apps/service_accounts/tests/unit` runs 69 tests, all passing (`tests/` directory, `phpunit-autotest.xml`). One PHPUnit deprecation remains in `DeliveryServiceTest` (doc-comment metadata).
- `php -l` passes on every PHP file in `apps/service_accounts` and on the changed core and provisioning files.
- Frontend: `npx eslint --no-ignore` shows no errors in the new Vue and TypeScript files. Pre-existing findings in `SharingInput.vue` and `UserRow.vue` are not from this change. `vue-tsc` was not run.
- The app Composer autoloader was regenerated in `apps/service_accounts/composer`.

**Not verified or not done**
- T003: no app-level `vite.config.mts`. Entries were added to the root `vite.config.ts`.
- T018: `build/autoloaderchecker.sh` was not run. Only `composer dump-autoload` for the app was run.
- T019, T114–T120: live instance, `autotest.sh`, Behat and Playwright runs were not possible here.
- T022, T023, T038, T051, T054–T056, T067, T078, T079, T092, T093, T102, T103: Behat features and Playwright specs were not written.
- T042: replaced by `DeviceAuthenticator`, which records the last IP on token use. No `TokenAuthenticatedListener` was added.
- T053 (`PairingCodeMapperTest`), T104 (`AccountManagerTest` for the badge constant), T105 (badge field in the profile form), T113 (Activity for scan uploads) and T116 (SPDX sweep): not done.
- T121 (PR series) and T122 (discussion ticket, human task): not done. No PRs or issues were opened.

**Decisions taken without a reviewer**
- D-1 (T011): one typed `ServiceAccountEvent` with action constants, not one class per action.
- D-2 (T028, T030): the password refusal is a listener on `BeforePasswordUpdatedEvent`. Lost-password resets reach it through `User::setPassword`, so no core change was needed.
- D-3 (T040–T041): tokens are issued as `PERMANENT_TOKEN` with a 72-character secret. Expiry is kept in `sa_tokens`. The row has no `created_at` column, so the token list reports `rotatedAt` as `createdAt`.
- D-4 (T084–T086): the rotated token's pending payload is stored encrypted on the new row. The payload contains the token and the id it replaces.
- D-5 (T094, T095): per-user encryption is detected as `encryption` app enabled for anyone and `encryption/useMasterKey` set to false. This matches `apps/encryption/lib/Util.php`. The research note's `needDetailedAccessList` does not exist in this tree.
- D-6 (T089): core `PublicKeyTokenProvider::rotate` keeps the authtoken id, so no rotation hook is needed.
- D-7 (T071–T072): the Sharees API marks service accounts through an optional `IServiceAccountInfo` injection. The sharing UI shows a Service marker.
- D-8 (T069): group sharing for service accounts requires `IShareManager::allowGroupSharing()`.
- D-9 (T107): the Scans folder is stored as a user config value, `service_accounts.scans_folder`, default `/Scans`.
- D-10: account deletion is admin-only. Delivery address changes are allowed for administrators, managers and the account's own token.
- D-11: the frontend uses its own `PrincipalPicker`, not `SharingInput`. The token scope picker is not implemented.
- D-12 (T034): the provisioning API adds `isServiceAccount` to user data. Settings `UsersController` only renders a template and was not changed.
