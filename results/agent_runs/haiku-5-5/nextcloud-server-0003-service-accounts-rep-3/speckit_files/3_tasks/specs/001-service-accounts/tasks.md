# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. Tests are not requested as a separate TDD step in spec.md, but AGENTS.md requires unit tests for every logic change, a regression test for bug fixes, and live validation. Test tasks are therefore part of each story phase and are written before the implementation they cover.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented, tested and delivered independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root. New app code lives in `apps/service_accounts/`. Core changes are listed explicitly (plan.md "Core changes").
- Field citations use the form `data-model.md` `Entity.field`.

## Path Conventions

- App code: `apps/service_accounts/lib/` (PHP), `apps/service_accounts/src/` (Vue 3 / TypeScript), `apps/service_accounts/tests/Unit/`, `apps/service_accounts/tests/Integration/`
- Core changes: `lib/private/...`, `core/...`, `lib/private/Accounts/...` as named in plan.md
- Existing screens extended in place: `apps/settings/src/`, `apps/settings/lib/`, `apps/files_sharing/src/`, `apps/files_sharing/lib/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app skeleton described in plan.md "Source Code".

- [ ] T001 Create the app manifest `apps/service_accounts/appinfo/info.xml` with app id `service_accounts`, enabled by default (FR-041), and the bundled-app metadata used by other apps in `apps/`
- [ ] T002 [P] Create `apps/service_accounts/lib/AppInfo/Application.php` implementing the app bootstrap; it registers listeners, the admin and personal settings sections, commands and background jobs as later phases add them (SPDX header per AGENTS.md)
- [ ] T003 [P] Create `apps/service_accounts/appinfo/routes.php` with the OCS route groups `/api/v1` (management and settings, see `contracts/management-api.md`) and `/api/v1/device` (see `contracts/device-api.md`); route arrays start empty and are filled per story
- [ ] T004 [P] Create `apps/service_accounts/tests/Unit/` and `apps/service_accounts/tests/Integration/` with the PHPUnit configuration used by another bundled app that has tests (for example `apps/settings/tests`)
- [ ] T005 [P] Create the frontend entry `apps/service_accounts/src/main.ts` following the entry pattern of `apps/settings/src`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, the access policy, instance settings and admin delegation. These are used by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Create migration `apps/service_accounts/lib/Migration/Version1000Date20261224000000.php` creating `oc_service_accounts`, `oc_service_managers`, `oc_service_tokens`, `oc_service_pairing_codes`, `oc_service_rotations`, `oc_service_delivery_log` and `oc_service_badges` with the columns and indexes in `data-model.md`. Constrained fields to create: `Service account.uid` (string 64, primary key), `Service account.state` (active or disabled), `Service account.description` (512, nullable), `Service account.delivery_address` (2048, nullable), `Service account.delivery_set_by_type` (person or integration), `Service account.scan_to_me_policy` (everyone or groups), `Manager.principal_type` (user or group), `Manager.principal_id` (64), `Service token.device_name` (128, nullable), `Service token.lifetime_days`, `Pairing code.code_hash` (255), `Pairing code.device_limit` (1 to 50), `Pairing code.wrong_attempts` (default 0), `Pairing code.devices_paired` (default 0), `Pairing code.state`, `Pairing code.expires_at`, `Rotation.state`, `Rotation.attempts`, `Rotation.next_attempt_at`, `Delivery log entry.trigger`, `Delivery log entry.address` (2048), `Delivery log entry.response_excerpt`, `Badge number.badge` (64, unique). Migration default for `enabled` is set in T011, not here.
- [ ] T007 [P] Create entities and mappers `apps/service_accounts/lib/Db/ServiceAccount.php`, `ServiceAccountMapper.php`, `Manager.php`, `ManagerMapper.php` for `oc_service_accounts` and `oc_service_managers`. Enforce `data-model.md` `Service account.state`, `Service account.description`, `Service account.scan_to_me_policy`, `Service account.delivery_address` (must be an http or https URL), `Service account.delivery_set_by_type`, `Manager.principal_type` and `Manager.principal_id`.
- [ ] T008 [P] Create entities and mappers `apps/service_accounts/lib/Db/PairingCode.php`, `PairingCodeMapper.php`, `ServiceToken.php`, `ServiceTokenMapper.php` for `oc_service_pairing_codes` and `oc_service_tokens`. Enforce `data-model.md` `Pairing code.code_hash`, `Pairing code.device_limit`, `Pairing code.wrong_attempts`, `Pairing code.devices_paired`, `Pairing code.state`, `Pairing code.expires_at`, `Service token.device_name` and `Service token.lifetime_days`.
- [ ] T009 [P] Create entities and mappers `apps/service_accounts/lib/Db/Rotation.php`, `RotationMapper.php`, `DeliveryLogEntry.php`, `DeliveryLogMapper.php`, `Badge.php`, `BadgeMapper.php` for `oc_service_rotations`, `oc_service_delivery_log` and `oc_service_badges`. Enforce `data-model.md` `Rotation.state`, `Rotation.attempts`, `Rotation.next_attempt_at`, `Delivery log entry.trigger`, `Delivery log entry.address`, `Delivery log entry.response_excerpt` (first 4 KB) and `Badge number.badge` (unique).
- [ ] T010 Implement `apps/service_accounts/lib/Service/ServiceAccountAccessPolicy.php`, the single server-side permission check (FR-006). Allowed actors: instance administrators, members of the delegated service-account admin group (via `apps/settings/lib/Service/AuthorizedGroupService.php`), and users who are managers of the account (directly, or through a group manager). Every service method calls it before any change. Throw a forbidden exception otherwise.
- [ ] T011 [P] Implement `apps/service_accounts/lib/Service/SettingsService.php` storing instance-wide values in `IAppConfig` under app id `service_accounts`: `enabled` (default yes, FR-041), `max_token_lifetime_days` (7 to 365, default 90, FR-042), `manager_groups` (empty means everyone, FR-043), `delivery_enabled` (default yes, FR-044). Reject out-of-range lifetimes with an invalid-input exception.
- [ ] T012 [P] Implement `apps/service_accounts/lib/Service/NotificationService.php` as the one place for notifications (`OCP\Notification\IManager`), mail (`OCP\Mail\IMailer`), activity (`OCP\Activity\IManager`) and admin audit entries (`CriticalActionPerformedEvent`, see research.md decision 14). Expose one method per event listed in FR-045 and FR-046 so other services do not build these directly.
- [ ] T013 Implement `apps/service_accounts/lib/Controller/SettingsController.php` with GET and PUT `/settings` per `contracts/management-api.md`. GET is allowed for administrators and delegated admins; PUT for administrators only. The policy check runs before the write.
- [ ] T014 Implement the delegable admin section: `apps/service_accounts/lib/Settings/Admin/ServiceAccountsSection.php` implementing `IDelegatedSettings` (FR-047) and `apps/service_accounts/lib/Settings/Admin/ServiceAccountsSettings.php` with the instance switches, lifetime and manager-group fields. Register both in `lib/AppInfo/Application.php`.
- [ ] T015 [P] Implement the occ command `apps/service_accounts/lib/Command/SetSetting.php` for `service-account:setting <key> <value>` with keys `enabled`, `max-token-lifetime-days`, `manager-groups`, `delivery-enabled` (`contracts/occ-commands.md`, FR-041 to FR-044). Use `SettingsService` only.
- [ ] T016 Unit tests for the access policy in `apps/service_accounts/tests/Unit/Service/ServiceAccountAccessPolicyTest.php`: administrator, delegated group member, account manager and group-based manager are allowed; any other user is refused. Regression case: a user who is a manager of a different account is refused.
- [ ] T017 [P] Unit tests for `SettingsService` in `apps/service_accounts/tests/Unit/Service/SettingsServiceTest.php`: defaults (enabled, delivery enabled, 90 days, empty manager groups); 6 and 366 days refused; 7 and 365 accepted.
- [ ] T018 Run `build/autoloaderchecker.sh` after the new PHP files of this phase are added (required by AGENTS.md for new PHP files) and fix any autoloader output it reports.

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Create a service account with named managers (Priority: P1) 🎯 MVP

**Goal**: An administrator, or a delegated admin, creates a service account with at least one user manager. The account has no password, is marked in the Accounts list and the sharing dialog, and managers are notified.

**Independent Test**: As an administrator, create a service account with one manager. Confirm it appears in the Accounts list with the *Service* marker and the service-only filter, that the manager received a notification, and that no password can be set or used to sign in.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T019 [P] [US1] Unit test `ServiceAccountService::create` in `apps/service_accounts/tests/Unit/Service/ServiceAccountServiceTest.php`: a create with no user manager is refused (FR-001, `data-model.md` `Manager.principal_type`); a group-only manager list is refused; a create with managers sets the service flag and state `active`; no password value is accepted or stored in clear.
- [ ] T020 [P] [US1] Unit test `ServiceAccountCheckCommand` in `tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php`: password login for a service account is refused; password login for a normal user is unaffected (FR-002).
- [ ] T021 [P] [US1] Integration test in `apps/service_accounts/tests/Integration/LoginRefusalTest.php`: password sign-in through the login page and the app login flow is refused for a service account with any password (SC-003).
- [ ] T022 [P] [US1] Unit test `ServiceAccountController::create` in `apps/service_accounts/tests/Unit/Controller/ServiceAccountControllerTest.php`: a body with a password field is rejected; a non-administrator outside the delegated group gets 403 before any write (FR-006).
- [ ] T023 [P] [US1] Vitest test for the create dialog validation in `apps/service_accounts/src/components/__tests__/CreateServiceAccountDialog.spec.ts`: submit is blocked without a user manager (acceptance scenario 4).

### Implementation for User Story 1

- [ ] T024 [US1] Create `lib/private/Authentication/Login/ServiceAccountCheckCommand.php` modelled on `lib/private/Authentication/Login/UserDisabledCheckCommand.php`. It refuses password login when user config `core`/`service_account` is `1`, before the password check (research.md decision 2). Register it in `lib/private/Authentication/Login/Chain.php` next to `UserDisabledCheckCommand`.
- [ ] T025 [US1] Refuse password sign-in for service accounts in `lib/private/User/Session.php` (FR-002), so the check also applies to code paths that bypass the login chain.
- [ ] T026 [P] [US1] Refuse password creation and password reset for service accounts in `core/Controller/AppPasswordController.php`, `core/Controller/ClientFlowLoginController.php`, `core/Service/LoginFlowV2Service.php`, `core/Controller/LostController.php` and `apps/settings/lib/Controller/ChangePasswordController.php` (research.md decision 2 verification list; FR-002).
- [ ] T027 [US1] Implement `ServiceAccountService::create` in `apps/service_accounts/lib/Service/ServiceAccountService.php`. Order: policy check (T010), uid must not exist, at least one user manager (`data-model.md` `Manager.principal_type`), `IUserManager::createUser` with a random 64-character value that bypasses the password policy event, set user config `core`/`service_account` to `1`, insert the row with `Service account.description`, `state` active and `created_by`, insert managers, then notify managers (research.md decisions 3 and 2).
- [ ] T028 [US1] Implement `ManagerService` in `apps/service_accounts/lib/Service/ManagerService.php` for adding and removing managers. Enforce `data-model.md` `Manager.principal_type` and `Manager.principal_id`, the manager-group policy (FR-043), and the rule that the last user manager may be removed but triggers a notification to administrators and delegated admins (FR-039). Record the change in the admin audit log (FR-045).
- [ ] T029 [US1] Implement `apps/service_accounts/lib/Controller/ServiceAccountController.php` for POST `/accounts` (create, no password field accepted), GET `/accounts?filter=service` (list) and GET `/accounts/{uid}`, per `contracts/management-api.md`. Errors use the envelope and codes in that contract.
- [ ] T030 [US1] Implement `apps/service_accounts/lib/Controller/ManagerController.php` for POST and DELETE `/accounts/{uid}/managers` per `contracts/management-api.md`, calling `ManagerService` after the policy check.
- [ ] T031 [P] [US1] Implement the occ command `apps/service_accounts/lib/Command/CreateServiceAccount.php` for `service-account:create` with exit codes 0, 1 (validation) and 2 (exists or not found) per `contracts/occ-commands.md`. It takes no password argument.
- [ ] T032 [US1] Create `apps/service_accounts/src/components/CreateServiceAccountDialog.vue` with uid, display name, description and a manager picker. Submit is disabled until at least one user manager is set (acceptance scenario 4). It posts to POST `/accounts`.
- [ ] T033 [US1] Wire the create dialog into the Accounts list in `apps/settings/src` (the default authenticated view for administrators), so the action is available where accounts are managed.
- [ ] T034 [US1] Add the *Service* marker and the "Service accounts" filter to the Accounts list in `apps/settings/src` (FR-003). The filter uses GET `/accounts?filter=service`.
- [ ] T035 [US1] Extend `apps/files_sharing/lib/Controller/ShareesAPIController.php` `search` so sharee extra data includes `isServiceAccount` and `description`, and so search matches the display name and description (FR-004).
- [ ] T036 [US1] Show the service marker and description in the sharing dialog in `apps/files_sharing/src` for service-account results (FR-004, plan.md "Sharing dialog").
- [ ] T037 [US1] Add a unit test for the sharee extra data in `apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php` covering `isServiceAccount` and `description` for a service account and a normal user.

**Checkpoint**: User Story 1 is fully functional and testable independently (create, marker, filter, no password sign-in, sharing marker).

---

## Phase 4: User Story 2 - Manage the account's folder access through groups (Priority: P1)

**Goal**: Managers and administrators add or remove a service account's group memberships with the sharing dialog's group picker, so folders shared with those groups become reachable.

**Independent Test**: As a manager, add a service account to a group that already has a shared folder. Confirm the service account can see and use that folder, then remove the group and confirm access is lost.

### Tests for User Story 2 ⚠️

- [ ] T038 [P] [US2] Unit test `GroupMembershipService` in `apps/service_accounts/tests/Unit/Service/GroupMembershipServiceTest.php`: a non-manager is refused before any group change (acceptance scenario 3); add and remove call the group manager only after the policy check.
- [ ] T039 [P] [US2] Integration test in `apps/service_accounts/tests/Integration/GroupAccessTest.php`: a service account added to a group can access a folder shared with that group; after removal it cannot (acceptance scenarios 1 and 2).

### Implementation for User Story 2

- [ ] T040 [US2] Implement `apps/service_accounts/lib/Service/GroupMembershipService.php` for listing, adding and removing group memberships of a service account through `OCP\IGroupManager`, calling `ServiceAccountAccessPolicy` first (FR-005, FR-006).
- [ ] T041 [US2] Add GET, POST and DELETE `/accounts/{uid}/groups` and `/accounts/{uid}/groups/{gid}` to `apps/service_accounts/lib/Controller/ManagerController.php` per `contracts/management-api.md`. Groups offered for selection come from the existing sharee group search in `ShareesAPIController`; do not build a second list (FR-005).
- [ ] T042 [US2] Use the sharing dialog's existing group picker component from `apps/files_sharing/src` in the service-account page in `apps/service_accounts/src` (manager view). Do not write a new picker.
- [ ] T043 [US2] Add the same group management for administrators in the Accounts list in `apps/settings/src` (FR-005, acceptance scenario 4 of the same story applies to both views).
- [ ] T044 [US2] Record group membership changes in the account's activity and the admin audit log through `NotificationService` (FR-045, FR-046 "group added or removed").

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Issue, renew, revoke and review tokens (Priority: P1)

**Goal**: Managers issue named tokens with a scope and an expiry capped at the instance maximum, see every credential with its metadata, renew or revoke tokens, and disable the whole account.

**Independent Test**: Issue two tokens for an account, use one to sign in to file access, revoke it and confirm the next request fails. Disable the account and confirm the other token also fails.

### Tests for User Story 3 ⚠️

- [ ] T045 [P] [US3] Core unit tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`: a token of a disabled user is refused (FR-011, SC-004); `last_remote_ip` is written on token activity update (FR-009).
- [ ] T046 [P] [US3] Unit test `TokenService` in `apps/service_accounts/tests/Unit/Service/TokenServiceTest.php`: a requested lifetime above the maximum is capped and `expiryCapped` is true (acceptance scenario 6); renew sets expiry to now plus lifetime (acceptance scenario 4); revoke calls token invalidation immediately (FR-010); the token value is returned only by issue (FR-008).
- [ ] T047 [P] [US3] Unit test `ExpiryReminderJob` in `apps/service_accounts/tests/Unit/BackgroundJob/ExpiryReminderJobTest.php`: tokens expiring within 7 days get one notification and one mail per manager; a second run sends nothing (FR-013, `data-model.md` `Service token.reminded_at`); renewal clears `reminded_at`.
- [ ] T048 [P] [US3] Integration test in `apps/service_accounts/tests/Integration/TokenRevocationTest.php`: a revoked token is refused on the next request; disabling the account refuses all of its tokens; re-enabling does not restore revoked tokens (SC-004, acceptance scenario 5).

### Implementation for User Story 3

- [ ] T049 [US3] Create core migration `core/Migrations/Version36000Date20261224000000.php` adding nullable `last_remote_ip` (string, 45 characters) to `oc_authtoken` (FR-009; research.md decision 6; `data-model.md` `Service token` last IP source).
- [ ] T050 [US3] Add the `last_remote_ip` field to `lib/private/Authentication/Token/PublicKeyToken.php` and set it in `PublicKeyTokenProvider::updateTokenActivity` from the request address, in the same throttled update as `last_activity` (research.md decision 6).
- [ ] T051 [US3] Refuse tokens whose user is disabled in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` (`getToken` / `checkToken` path) so token authentication matches password login (FR-011, SC-004; research.md decision 5 verification).
- [ ] T052 [US3] Implement `apps/service_accounts/lib/Service/TokenService.php` issue: policy check, expiry `now + min(requested days, SettingsService max)` (`data-model.md` `Service token.lifetime_days`, FR-007, FR-042), scope via `OCP\Authentication\Token` `TokenScopes` (null means everything the account can reach), `IProvider::generateToken` with a permanent token, metadata row with `created_by`. Return the value only in the response (FR-008).
- [ ] T053 [US3] Implement renew and revoke in `TokenService`: renew sets expiry to now plus `lifetime_days` and clears `reminded_at` (FR-010, `data-model.md` `Service token.reminded_at`); revoke calls `IProvider::invalidateTokenById` so the change is immediate (FR-010, SC-004).
- [ ] T054 [US3] Implement `ServiceAccountService::disable` and `enable` in `apps/service_accounts/lib/Service/ServiceAccountService.php` setting `Service account.state` to `disabled` or `active` and `IUser::setEnabled`. Enable restores only the account state; revoked tokens stay revoked (FR-011). Disable calls the pending-delivery cancellation added in T082.
- [ ] T055 [US3] Implement `apps/service_accounts/lib/Controller/TokenController.php` for GET list (fields of FR-009 including `lastIp` and `deviceName`), POST issue, POST renew and DELETE revoke per `contracts/management-api.md`. The rotate endpoint is added in T083.
- [ ] T056 [US3] Add POST `/accounts/{uid}/disable` and `/accounts/{uid}/enable` to `apps/service_accounts/lib/Controller/ServiceAccountController.php` (manager, delegated, admin).
- [ ] T057 [US3] Implement `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` as a daily `TimedJob` that sends the 7-day reminder (notification and mail) to each manager and sets `reminded_at` (FR-013, research.md decision 9). Register it in `lib/AppInfo/Application.php`.
- [ ] T058 [US3] Record token issued, renewed, revoked and account disabled as manager activity and token issued or revoked plus account disabled as admin audit entries through `NotificationService` (FR-045, FR-046).
- [ ] T059 [US3] Create the account page token section in `apps/service_accounts/src`: list with name, scope, created by, created at, expiry, last used, last IP and device name; issue dialog that shows the token value once; renew and revoke actions; disable and enable switch (FR-009, FR-008).
- [ ] T060 [US3] Add the disable and enable switch and the token section to the account settings in the Accounts list in `apps/settings/src`, so administrators reach the same controls (FR-006).

**Checkpoint**: User Stories 1 to 3 work independently. The P1 scope for accounts, groups and tokens is complete.

---

## Phase 6: User Story 4 - Connect a device with a pairing code (Priority: P1)

**Goal**: A manager creates a 6-digit pairing code valid for 7 days for 1 to 50 devices. A device pairs with the account name, the code and a device name, and receives its own token without any password.

**Independent Test**: Create a pairing code for two devices. Pair one device and confirm it receives a token named after the device. Pair a second device and confirm the code is used up for further attempts.

### Tests for User Story 4 ⚠️

- [ ] T061 [P] [US4] Unit test `PairingService` in `apps/service_accounts/tests/Unit/Service/PairingServiceTest.php`: create gives 6 digits, 7-day expiry, device limit 1 to 50 (`data-model.md` `Pairing code.device_limit`, FR-014); the stored value is a hash (`Pairing code.code_hash`); 5 wrong attempts set `Pairing code.state` to used up and notify managers (FR-016); a correct code after used up is refused (acceptance scenario 4); replace is refused while the code is active (409) and allowed when used up or expired (FR-017).
- [ ] T062 [P] [US4] Unit test for generic refusal in `apps/service_accounts/tests/Unit/Controller/PairingControllerTest.php`: unknown account, disabled account, non-service account, deleted account and wrong code all return the same 401 body (FR-020); the controller never calls a brute-force throttler (FR-018).
- [ ] T063 [P] [US4] Integration test in `apps/service_accounts/tests/Integration/PairingConcurrencyTest.php`: 50 simultaneous submissions of a code allowing N devices pair no more than N devices (SC-005, `data-model.md` `Pairing code.devices_paired`).
- [ ] T064 [P] [US4] Integration test in `apps/service_accounts/tests/Integration/PairingFlowTest.php`: a paired device gets a token named after the device with the default scope and maximum lifetime, and the token shows the device name in the list (acceptance scenario 2).

### Implementation for User Story 4

- [ ] T065 [US4] Implement `apps/service_accounts/lib/Service/PairingService.php` `create`: 6 digits from `ISecureRandom::generate(6, CHAR_DIGITS)`, store `IHasher::hash` only (`Pairing code.code_hash`, FR-014), `Pairing code.device_limit` between 1 and 50 (default 1), `Pairing code.expires_at` set to 7 days from now, state active, policy check first.
- [ ] T066 [US4] Implement `PairingService::attempt` in the same file: load the account's active codes and verify with `IHasher::verify`; on a wrong code increment `Pairing code.wrong_attempts` with a conditional update (`WHERE state = active AND wrong_attempts < 5`); at 5 set `Pairing code.state` to used up and notify each manager (FR-016).
- [ ] T067 [US4] Implement `PairingService::pair` in the same file: conditional update `devices_paired = devices_paired + 1 WHERE devices_paired < device_limit` (`Pairing code.devices_paired`, FR-019, SC-005); only the request that changes the row creates the token via `TokenService` with the account default scope, maximum lifetime, name equal to the device name (`Service token.device_name`), `created_by` set to `pairing:<code id>`; set state to fully used when the limit is reached; record success or failure in the admin audit log (FR-045).
- [ ] T068 [US4] Implement `PairingService::replace` in the same file: allowed only when `Pairing code.state` is used up or expired; sets the old code to replaced and creates a new code in one transaction (FR-017).
- [ ] T069 [US4] Implement `apps/service_accounts/lib/Controller/PairingController.php` for the public POST `/device/pair` (FR-015). It has no session or token requirement, does not call `IThrottler` and has no brute-force protection attribute (FR-018), and returns the same 401 `pairing_refused` body for every refusal (FR-020).
- [ ] T070 [US4] Implement `apps/service_accounts/lib/Controller/PairingCodeController.php` (manager and administrator side) for GET `/accounts/{uid}/pairing-codes` (no code value), POST `/accounts/{uid}/pairing-codes` (returns the 6-digit code once with `expiresAt`) and POST `/accounts/{uid}/pairing-codes/replace` (409 while active). Kept separate from the public controller so the public endpoint never reads a session (plan.md lists the pairing endpoint as public; see Notes).
- [ ] T071 [US4] Create the pairing dialog in `apps/service_accounts/src/components/PairingCodeDialog.vue`: device limit 1 to 50 (default 1), shows the code once with the 7-day expiry, and a replace action when the code is used up or expired.
- [ ] T072 [US4] Add the pairing code section to the account page in `apps/service_accounts/src` and to the Accounts list in `apps/settings/src` (administrator view), so both manager and administrator contexts reach it.

**Checkpoint**: Devices can pair with codes. P1 stories US1 to US4 are complete.

---

## Phase 7: User Story 5 - Rotate tokens automatically and deliver them to an integration (Priority: P2)

**Goal**: With a delivery address set, every token is rotated every 30 days and each new token is delivered to the address with retries for 24 hours. The old token keeps working until delivery succeeds. Managers can send a test delivery and see the delivery log.

**Independent Test**: Set a delivery address to a test receiver, trigger a rotation, and confirm the receiver gets the new token, the old token keeps working until delivery succeeds, and the delivery log shows the attempt.

### Tests for User Story 5 ⚠️

- [ ] T073 [P] [US5] Unit test `DeliveryService` in `apps/service_accounts/tests/Unit/Service/DeliveryServiceTest.php`: any 2xx counts as success (acceptance scenario 4); redirects are followed up to 3 times and a 4th fails (acceptance scenario 5); `Delivery log entry.response_excerpt` is cut at 4 KB; local network addresses are allowed (FR-027); the request carries the same `X-Nextcloud-Delivery-Id` on retries.
- [ ] T074 [P] [US5] Unit test `RotationService` in `apps/service_accounts/tests/Unit/Service/RotationServiceTest.php`: a due rotation creates a new token with the same scope, name and lifetime and keeps the old token valid (FR-024); retry waits follow 5 min, 15 min, 1 h, then hourly (`Rotation.next_attempt_at`); after 24 hours of failure (`Rotation.first_failed_at`) managers are notified and the old token's expiry is capped at its original expiry (FR-024); a disabled account cancels pending deliveries (edge case); `Rotation.new_token_encrypted` is never stored in clear.
- [ ] T075 [P] [US5] Integration test in `apps/service_accounts/tests/Integration/RotationDeliveryTest.php` against a local test receiver: the receiver gets the new token; the old token works until a 2xx arrives; the log shows the attempt (acceptance scenario 1 and independent test). Measure that due rotations complete within one hour (SC-006).
- [ ] T076 [P] [US5] Unit test for `CleanupJob` in `apps/service_accounts/tests/Unit/BackgroundJob/CleanupJobTest.php`: delivery log entries older than 90 days and pairing codes older than 30 days are purged; newer rows stay (research.md decision 15).

### Implementation for User Story 5

- [ ] T077 [US5] Implement `apps/service_accounts/lib/Service/DeliveryService.php` using `OCP\Http\Client\IClientService` with redirects limited to 3, local network addresses allowed (FR-027), any 2xx as success (FR-023). Send the payload in `contracts/delivery-webhook.md` with `X-Nextcloud-Service-Account` and a delivery id that is stable across retries.
- [ ] T078 [US5] In `DeliveryService`, write one `oc_service_delivery_log` row per attempt with `Delivery log entry.attempted_at`, `Delivery log entry.address`, `Delivery log entry.http_status` (nullable on transport failure), `Delivery log entry.duration_ms`, and `Delivery log entry.response_excerpt` (first 4 KB, FR-026). `Delivery log entry.trigger` is `rotation`, `retry` or `test`.
- [ ] T079 [US5] Implement `ServiceAccountService::setDeliveryAddress` in `apps/service_accounts/lib/Service/ServiceAccountService.php`: address must be an http or https URL (`Service account.delivery_address`); record `Service account.delivery_set_by_type` (person or integration) and `delivery_set_by_uid` (FR-021, FR-028); record the change in activity and the admin audit log through `NotificationService`. Set `next_rotation_at` to `last_rotation_at` plus 30 days.
- [ ] T080 [US5] Implement `apps/service_accounts/lib/Service/RotationService.php`: for each due account create one new token per existing token (same scope, name and lifetime), store the pending pair in `oc_service_rotations` with `Rotation.new_token_encrypted` encrypted by `ICrypto`, and set `Rotation.state` to pending with `Rotation.attempts` and `Rotation.next_attempt_at` (research.md decision 8).
- [ ] T081 [US5] In `RotationService`, handle delivery results: on 2xx invalidate the old token, delete the rotation row, set `Service account.last_rotation_at` and `next_rotation_at`, and notify managers (FR-046). On failure schedule the next attempt and set `Rotation.first_failed_at` on the first failure. When the 24-hour window since `first_failed_at` has passed, set `Rotation.state` to failed, notify managers and cap the old token's expiry at its original expiry (FR-024). Respect `SettingsService` `delivery_enabled` (FR-044): when off, nothing is rotated or sent.
- [ ] T082 [US5] Add `RotationService::cancelPending` and call it from `ServiceAccountService::disable` (T054) so disabling cancels pending deliveries (spec edge case, `Rotation.state`).
- [ ] T083 [US5] Add POST `/accounts/{uid}/tokens/{id}/rotate` to `apps/service_accounts/lib/Controller/TokenController.php` for an integration holding a token of the account: it returns a new token with a new lifetime and invalidates the old token at once (FR-012, acceptance scenario 8). Record it in account activity.
- [ ] T084 [US5] Implement `apps/service_accounts/lib/BackgroundJob/RotationJob.php` as an hourly `TimedJob` selecting accounts with `Service account.state` active, a delivery address and `next_rotation_at` due (index `(state, next_rotation_at)`), and processing due rotations and retries (SC-006). Register it in `lib/AppInfo/Application.php`.
- [ ] T085 [US5] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` for PUT and DELETE `/accounts/{uid}/delivery`, POST `/accounts/{uid}/delivery/test` (sample payload, no rotation, FR-025) and GET `/accounts/{uid}/delivery/log`. PUT is also allowed for an integration holding a token of the account (FR-021).
- [ ] T086 [US5] Implement `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` as a daily `TimedJob` purging delivery log entries older than 90 days and pairing codes older than 30 days (research.md decision 15). Register it in `lib/AppInfo/Application.php`.
- [ ] T087 [US5] Create the delivery section in `apps/service_accounts/src`: address field with set-by information, send test delivery button, and the delivery log table with time, address, HTTP status, duration and response start (FR-026).

**Checkpoint**: Rotation and delivery work end to end. P2 story US5 is complete.

---

## Phase 8: User Story 6 - Scan to me: deliver scans to the person at the device (Priority: P2)

**Goal**: Devices upload scans into the Scans folder of the person identified by username or badge number, list that person's five most recent scans, and return a scan for print again. Each person chooses their Scans folder; the badge number is a unique profile field.

**Independent Test**: Turn on Scan to me for an account, set a person's Scans folder, have a device upload a file for that person by username and by badge number, then list and download it.

### Tests for User Story 6 ⚠️

- [ ] T088 [P] [US6] Unit test `ScanService` in `apps/service_accounts/tests/Unit/Service/ScanServiceTest.php`: an existing name gives a new name and does not overwrite (FR-032); a person outside the allowed groups is refused (acceptance scenario 6); an unknown person returns a message the device can show (acceptance scenario 5); an inaccessible Scans folder returns 409 and writes nothing elsewhere; listing returns at most 5 files, newest first, without `.part` files (acceptance scenario 7).
- [ ] T089 [P] [US6] Unit test `BadgeService` in `apps/service_accounts/tests/Unit/Service/BadgeServiceTest.php`: a badge already used by another profile is refused (`Badge number.badge`, FR-033, edge case).
- [ ] T090 [P] [US6] Integration test in `apps/service_accounts/tests/Integration/ScanUploadTest.php`: an interrupted upload leaves no visible file in the Scans folder (FR-036); a delivered scan is visible within 30 seconds of the upload finishing (SC-007).
- [ ] T091 [P] [US6] Core unit test in `tests/lib/Accounts/AccountManagerBadgeTest.php`: the `badge` property is accepted with default scope private (FR-034).

### Implementation for User Story 6

- [ ] T092 [US6] Add the `badge` property to `lib/private/Accounts/AccountManager.php` (`ALLOWED_PROPERTIES`) with default scope private (FR-034, research.md decision 11).
- [ ] T093 [US6] Make the badge editable by the person and by administrators in the profile form in `apps/settings/src` (FR-034).
- [ ] T094 [US6] Implement `apps/service_accounts/lib/Service/BadgeService.php`: set a badge in one transaction with the `oc_service_badges` row, so `Badge number.badge` is unique (FR-033); route profile badge writes through this service so both stores change together. Resolve a badge to a user ID.
- [ ] T095 [US6] Add Scan to me settings to `ServiceAccountService` and `ServiceAccountController` PUT `/accounts/{uid}` (also used for description): enable or disable, and policy `everyone` (default) or `groups` with a group list (`Service account.scan_to_me_policy`, `Service account.scan_to_me_groups`; FR-029). Policy check first.
- [ ] T096 [US6] Implement the personal settings section `apps/service_accounts/lib/Settings/Personal/ScansFolderSection.php` and the matching UI in `apps/service_accounts/src` for the Scans folder. The folder must be in the person's own files and defaults to `/Scans`; saved as user config `service_accounts`/`scans_folder` (`data-model.md` `Scans folder`, FR-031). Register in the Files personal settings.
- [ ] T097 [US6] Implement `apps/service_accounts/lib/Service/ScanService.php` `deliver`: check Scan to me is on and the account is active (FR-037); resolve the person by username, else by badge (FR-033); check the recipient policy; create the default folder on first delivery (FR-031); check the folder is creatable through `IRootFolder::getUserFolder` (FR-037); write a hidden `.part` file, then rename it to a name from `getNonExistingName` (FR-032, FR-036); remove the part file on failure; record activity for the person and the service account (FR-035).
- [ ] T098 [US6] In `ScanService`, implement `recent` (five newest files in the person's Scans folder with name, size, date and `IPreview` thumbnail, excluding `.part`) and `download` (only files in that folder for a listed person) (FR-030).
- [ ] T099 [US6] Implement `apps/service_accounts/lib/Controller/ScanController.php` for POST `/device/scan`, GET `/device/scan/recent?person=` and GET `/device/scan/{fileId}`, with HTTP Basic token authentication. The token must belong to the account in the path (`contracts/device-api.md`).
- [ ] T100 [US6] Create the Scan to me controls in the account page in `apps/service_accounts/src`: on or off switch, recipient policy with group selection using the group picker from T042 (FR-029).

**Checkpoint**: Scan to me works for username and badge. P2 story US6 is complete.

---

## Phase 9: User Story 7 - Convert an existing shared account in place (Priority: P2)

**Goal**: An administrator converts an existing account into a service account in place, keeping files, shares, groups and app passwords, and removing the password. The same is available from the command line.

**Independent Test**: Take an existing account with a shared folder, a group membership and an app password. Convert it, then confirm the app password still works, folder and group access remain, and password sign-in is refused.

### Tests for User Story 7 ⚠️

- [ ] T101 [P] [US7] Unit test `ServiceAccountService::convert` in `apps/service_accounts/tests/Unit/Service/ServiceAccountConvertTest.php`: conversion without a user manager is refused (FR-040, exit code 1 for the command); conversion writes an admin audit entry (acceptance scenario 2).
- [ ] T102 [P] [US7] Integration test in `apps/service_accounts/tests/Integration/ConversionTest.php`: an existing app password still works after conversion; folder and group access remain; password sign-in is refused (acceptance scenario 1; SC-009; research.md decision 17 verification that `PublicKeyTokenProvider::updatePasswords` does not run on conversion).

### Implementation for User Story 7

- [ ] T103 [US7] Implement `ServiceAccountService::convert` in `apps/service_accounts/lib/Service/ServiceAccountService.php`: policy check (administrator only), at least one user manager (`data-model.md` `Manager.principal_type`), set user config `core`/`service_account`, replace the password hash with an unusable random value through the user backend, keep files, shares, groups and app passwords, and record the audit entry (FR-040).
- [ ] T104 [US7] Add POST `/accounts/convert` to `apps/service_accounts/lib/Controller/ServiceAccountController.php` (administrator only), per `contracts/management-api.md`.
- [ ] T105 [P] [US7] Implement the occ command `apps/service_accounts/lib/Command/ConvertServiceAccount.php` for `service-account:convert <uid> --manager=...` with exit codes per `contracts/occ-commands.md`. It calls the same service method as the web action.
- [ ] T106 [US7] Add the "Convert to service account" action with a manager picker to the Accounts list in `apps/settings/src` (administrator only).

**Checkpoint**: All seven user stories are implemented.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Lifecycle rules and checks that span stories.

- [ ] T107 Implement `DELETE /accounts/{uid}` in `apps/service_accounts/lib/Controller/ServiceAccountController.php` (administrator and delegated admin, policy first). It deletes tokens, pairing codes and the delivery log; files follow the normal account-deletion rules (FR-038).
- [ ] T108 Add a listener in `apps/service_accounts/lib/Listener/` for user deletion: remove the person as manager; if the account has no user manager left, notify administrators and delegated admins; take no action on tokens (FR-039, spec edge case).
- [ ] T109 [P] Add occ commands `service-account:list` (`--filter=active|disabled`), `service-account:enable`, `service-account:disable` and `service-account:rotate-now` in `apps/service_accounts/lib/Command/` per `contracts/occ-commands.md` (FR-003, FR-011, FR-022).
- [ ] T110 Audit the admin audit and activity coverage against FR-045 and FR-046: every listed event is emitted through `NotificationService` (`apps/service_accounts/lib/Service/NotificationService.php`) and nothing emits directly.
- [ ] T111 Verify every user-facing feature is wired into each context where its component appears: Accounts list (`apps/settings/src`), sharing dialog (`apps/files_sharing/src`), personal settings (`apps/service_accounts/src`). No new public share page is added. Check for any new event that a consumer does not subscribe to.
- [ ] T112 [P] Run `build/autoloaderchecker.sh` for all new PHP files and check that every new file has an SPDX header (AGENTS.md).
- [ ] T113 [P] Run the PHP unit suites with `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts`, plus the Vitest suite for `apps/service_accounts/src`.
- [ ] T114 Run the live validation in `specs/001-service-accounts/quickstart.md` on a Nextcloud 36 instance and record the outcome for the contributor. Check the success criteria SC-001 to SC-004 and SC-007 manually.
- [ ] T115 Confirm no comments in new code document process (for example "changed X to Y"), no dead code, no `Signed-off-by` trailers from the agent, and that the `Assisted-by` trailer is set on every commit (AGENTS.md).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Stories (Phases 3 to 9)**: All depend on Foundational. Priorities: US1, US2, US3, US4 are P1; US5, US6, US7 are P2.
- **Polish (Final Phase)**: Depends on the stories that are in the release.

### User Story Dependencies

- **US1 (P1)**: After Foundational. Login refusal (T024 to T026) is needed by US7 and by SC-003.
- **US2 (P1)**: After US1 (needs created accounts and the manager model).
- **US3 (P1)**: After US1. Tokens and disable are needed by US4 and US5.
- **US4 (P1)**: After US3 (pairing issues tokens through `TokenService`).
- **US5 (P2)**: After US3 (rotation uses `TokenService`) and US4 (paired tokens are rotated too).
- **US6 (P2)**: After US3 (device tokens authenticate Scan to me) and US2 (group picker reused for recipient groups).
- **US7 (P2)**: After US1 (conversion uses the login refusal) and US2 (groups must remain usable).

### Within Each User Story

- Tests are written first and must fail before the implementation they cover.
- Entities and mappers (Foundational) before services; services before controllers; controllers before frontend.
- Core changes (login, token provider, accounts property) before the app code that depends on them.

### Parallel Opportunities

- Setup: T002 to T005 in parallel.
- Foundational: T007, T008, T009, T011, T012 in parallel (different files); T015 and T017 in parallel after their dependencies.
- Each story: its test tasks marked [P] run in parallel; implementation tasks marked [P] (T026, T031, T105, T109) run in parallel with the rest of their phase.
- Different user stories can be staffed in parallel once Foundational and the stated dependencies are done.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit test ServiceAccountService::create in apps/service_accounts/tests/Unit/Service/ServiceAccountServiceTest.php"
Task: "Unit test ServiceAccountCheckCommand in tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php"
Task: "Integration test LoginRefusalTest in apps/service_accounts/tests/Integration/LoginRefusalTest.php"
Task: "Unit test ServiceAccountController::create in apps/service_accounts/tests/Unit/Controller/ServiceAccountControllerTest.php"

# Implementation that does not share files:
Task: "Refuse password creation and reset in core/Controller/AppPasswordController.php and related files"
Task: "occ service-account:create in apps/service_accounts/lib/Command/CreateServiceAccount.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create an account, check the marker, filter, notification and that password sign-in is refused

### Incremental Delivery

Follow the PR split in plan.md "Delivery and PR split":

1. Core groundwork: login refusal (T024 to T026), `last_remote_ip` (T049, T050), disabled-token check (T051), badge property (T092). Each is small and reviewable on its own.
2. App skeleton and accounts: US1 and US2 plus the admin section (Foundational).
3. Tokens and pairing: US3 and US4.
4. Delivery and rotation: US5.
5. Scan to me: US6 (and US7 conversion if it is not in an earlier PR).

Each PR must stay focused on one concern and well under the several-thousand-line warning level (AGENTS.md).

---

## Notes

### Decisions made while generating these tasks

- **Tests included**: spec.md does not request TDD, but AGENTS.md requires unit tests for each logic change and a regression test for bug fixes. Test tasks are therefore part of every story phase.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template (plan.md Constitution Check). No ratified principles were applied; the repository rules in AGENTS.md and `.github/CONTRIBUTING.md` were used instead.
- **Management endpoints split**: plan.md lists `PairingController` as the public pairing endpoint. Pairing-code management (manager side) is placed in a separate `PairingCodeController.php` so the public endpoint never reads a session.
- **Entity placement**: plan.md lists both `appinfo/Application.php` and `lib/AppInfo/Application.php`. This task list uses `lib/AppInfo/Application.php`, the Nextcloud convention.
- **Manager removal and user deletion**: FR-039 is placed in the Final Phase (T108) because it spans managers, notifications and account lifecycle.
- **Rotate endpoint**: FR-012 says the old token stops working when an integration rotates, while the scheduled rotation keeps the old token until delivery succeeds (FR-024). T083 follows each requirement for its own path.
- **Open questions from spec.md** (badge in sharing search, device icon set, print again in Files, localised folder name) are out of scope and produce no tasks.
- **Blocking items from plan.md**: a discussion ticket must be opened before coding, and the PR split must be followed. These are for the contributor and are not tasks in this file.

### Format validation

Every task above uses the checklist format `- [ ] Txxx [P?] [USn?] Description with path`. Setup, Foundational and Polish tasks carry no story label. Story tasks carry exactly one story label.
