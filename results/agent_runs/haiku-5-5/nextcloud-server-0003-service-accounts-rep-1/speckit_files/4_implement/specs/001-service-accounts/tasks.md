# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change, and research R15 names the unit and integration tests. Each test task sits before the implementation tasks it covers in its story phase, and must fail before the implementation exists.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own.

**Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so it adds no gates. The governing rules are AGENTS.md and the Nextcloud contribution policies it links.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root.
- Constrained fields cite `data-model.md` as `Entity.field`, using the entity heading names in that file.

## Generation notes (decisions taken without a reviewer)

- **Table count**: `data-model.md` defines 10 tables. The plan says 11. The migration follows `data-model.md`, the canonical source. The plan's count should be corrected.
- **Names taken from `data-model.md`** where the research notes differ: pending rotation table `service_account_pending_tokens` (research R8 said `service_account_deliveries`); expiry notice flag `expiry_notified_at` (research R14 said `notified_at`); pairing state column `state` (research R5 used a `used_up` flag); badge number in its own table `service_account_badges` (research R9 said an `oc_accounts` property).
- **Gap filled**: FR-025 requires the integration to see the delivery log with its own token, but no contract endpoint covers it. Task T108 adds `GET /token/delivery/log` under the existing `service_accounts:delivery:configure` scope.
- **Story order**: priority P1 (US1 to US4), then P2 (US5, US6, US8 in spec order), then P3 (US7).
- **Core hooks**: C2 and C3 (password refusal) sit in US1 because sign-in and reset are part of "a service account has no usable password". C1 (token veto) sits in US4, the only story that needs it. Each core change has a test.
- **Pairing lookup**: codes are stored as hashes, so the active code is found by account uid (one active code per account, `data-model.md` rule), then its hash is compared.
- **Audit and activity consumers** are added in the story that emits each event, not left to the end, so no event lacks a consumer.

## Path Conventions

- App: `apps/service_accounts/` (`appinfo/`, `lib/`, `src/`, `tests/`, `img/`)
- Core touches: `lib/public/Authentication/Events/`, `lib/private/User/Session.php`, `core/Controller/LostController.php`
- Other apps: `apps/admin_audit/lib/Listener/`, `apps/settings/src/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton that every later task builds on

- [X] T001 Create the app manifest `apps/service_accounts/appinfo/info.xml` with app id `service_accounts`, namespace `OCA\ServiceAccounts`, bundled-app metadata and the core dependency, following `apps/files_reminders/appinfo/info.xml`
- [X] T002 [P] Create `apps/service_accounts/appinfo/routes.php` with the base path `/api/v1` from `contracts/management-api.md`. Routes are added in each story.
- [X] T003 [P] Create `apps/service_accounts/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap` with empty `register()` and `boot()`. Each story extends it.
- [X] T004 [P] Create the frontend entry `apps/service_accounts/src/settings-admin.ts` and the build configuration used by other bundled apps with Vue (check `apps/settings` and `apps/files_reminders` for the pattern)
- [X] T005 [P] Create the test directories `apps/service_accounts/tests/unit/` and `apps/service_accounts/tests/integration/` with the bootstrap used by `apps/files_reminders/tests/`
- [X] T006 [P] Add the app icon `apps/service_accounts/img/app.svg`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, persistence, shared rules and permission checks. No user story starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Write the migration `apps/service_accounts/lib/Migration/Version10000Date20261224000000.php` creating the 10 tables in `data-model.md` with their columns, primary keys and indexes. Use `OCP\DB\Types`, following `apps/files_reminders/lib/Migration/`. Enforce these constrained fields: `Service account.uid` (string 64, PK), `Service account.display_name` (string 255, required), `Service account.description` (string 1024, optional), `Service account.delivery_url` (string 2048, optional), `Service account.scan_audience` (string 16, default `all`), `Service account.enabled` (default true), `Service account.scan_enabled` (default false), `Manager.principal_type` (string 8), `Pairing code.devices_allowed` (smallint, default 1), `Pairing code.devices_paired` (default 0), `Pairing code.wrong_attempts` (default 0), `Pairing code.state` (string 16), `Badge number.badge` (unique, string 64), `Pending rotation.account_uid` (unique), `Delivery address and delivery log.response_excerpt` (text). Run `build/autoloaderchecker.sh` after adding the file.
- [X] T008 [P] Create `apps/service_accounts/lib/Db/ServiceAccount.php` and `ServiceAccountMapper.php` for `service_accounts` (find by uid, list with filter on `enabled` and search on uid or display name). Cite `data-model.md` `Service account.enabled`, `Service account.scan_audience`, `Service account.delivery_url`.
- [X] T009 [P] Create `apps/service_accounts/lib/Db/ServiceAccountManager.php` and `ServiceAccountManagerMapper.php` for `service_account_managers` (find by account, find by principal for the user-deletion listener). Cite `data-model.md` `Manager.principal_type`, `Manager.principal_id`.
- [X] T010 [P] Create `apps/service_accounts/lib/Db/PairingCode.php` and `PairingCodeMapper.php` for `service_account_pairing_codes` (find active code by account). Cite `data-model.md` `Pairing code.code_hash`, `Pairing code.devices_allowed`, `Pairing code.state`, `Pairing code.expires_at`.
- [X] T011 [P] Create `apps/service_accounts/lib/Db/Device.php` and `DeviceMapper.php` for `service_account_devices` (find by token id and by account). Cite `data-model.md` `Device.token_id`, `Device.device_name`.
- [X] T012 [P] Create `apps/service_accounts/lib/Db/ServiceToken.php` and `ServiceTokenMapper.php` for `service_account_tokens` (find by token id and by account). Cite `data-model.md` `Service token metadata.kind`, `Service token metadata.lifetime_days`, `Service token metadata.expiry_notified_at`.
- [X] T013 [P] Create `apps/service_accounts/lib/Db/DeliveryLogEntry.php` and `DeliveryLogEntryMapper.php` for `service_account_delivery_log` (list by account, newest first, with limit; delete older than a cutoff). Cite `data-model.md` `Delivery address and delivery log.trigger`, `.outcome`, `.http_status`, `.duration_ms`, `.response_excerpt`.
- [X] T014 [P] Create `apps/service_accounts/lib/Db/PendingRotation.php` and `PendingRotationMapper.php` for `service_account_pending_tokens`. Cite `data-model.md` `Pending rotation.account_uid`, `Pending rotation.encrypted_value`, `Pending rotation.next_attempt_at`.
- [X] T015 [P] Create `apps/service_accounts/lib/Db/ScanGroup.php` and `ScanGroupMapper.php` for `service_account_scan_groups`. Cite `data-model.md` `Scan to me settings and groups.group_id`.
- [X] T016 [P] Create `apps/service_accounts/lib/Db/Badge.php` and `BadgeMapper.php` for `service_account_badges` (find by uid, find by badge). Cite `data-model.md` `Badge number.badge`.
- [X] T017 [P] Create `apps/service_accounts/lib/Db/ScanRecord.php` and `ScanRecordMapper.php` for `service_account_scans`. Cite `data-model.md` `Scan record.file_name`.
- [X] T018 Create the exception classes in `apps/service_accounts/lib/Exception/` for each error code in `contracts/management-api.md` and `contracts/device-api.md`: `forbidden`, `not_found`, `account_disabled`, `badge_in_use`, `lifetime_exceeds_maximum`, `manager_required`, `delivery_url_invalid`, `pairing_refused`, `scan_disabled`, `scan_refused`, `quota_full`, `invalid_request`. Map each to its HTTP status.
- [X] T019 Create `apps/service_accounts/lib/Service/ConfigService.php` for the instance settings: feature on or off, delivery on or off, maximum token lifetime (7 to 365, default 90). Register the keys with `registerConfigLexicon` in `Application::register()`. Cite `data-model.md` `Service token metadata.lifetime_days`. FR-013, FR-042.
- [X] T020 [P] Write `apps/service_accounts/tests/unit/Service/PermissionServiceTest.php` with one case per row of the authorization table in `contracts/management-api.md`. Include: a service token is refused for every management check (FR-014); a service-account administrator may create but may not issue tokens unless also a manager (FR-006); membership in a manager group grants manager rights; managing grants no admin rights (FR-005); the feature-off state refuses creation (FR-042).
- [X] T021 Create `apps/service_accounts/lib/Service/PermissionService.php`. Classify the caller as human user or service token, and provide one check per operation: create, manage, disable, enable, delete, convert, change groups, set badge, and issue tokens or codes. Each check runs before the operation (AGENTS.md). Make T020 pass.
- [X] T022 Create `apps/service_accounts/lib/Service/ActivityService.php` wrapping `OCP\Activity\IManager`. It publishes nothing when the activity app is absent (research R13, O-5). Create the typed-event directory `apps/service_accounts/lib/Events/`. Each story adds the events it emits.

**Checkpoint**: Foundation ready. Schema, entities, permission checks and config are in place, and user story work can begin.

---

## Phase 3: User Story 1 - Create a service account with managers (Priority: P1) 🎯 MVP

**Goal**: An administrator or service-account administrator creates a service account with a name, display name, description and at least one manager. The account is marked "Service", its managers are notified, and it cannot sign in with a password.

**Independent Test**: As an administrator, create `warehouse-scanners` with one manager. Confirm it appears in the account list with the "Service" marker, that the manager received a notification, and that a password sign-in is refused.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST. They must fail before the implementation.**

- [X] T023 [P] [US1] Unit test in `apps/service_accounts/tests/unit/Service/AccountServiceTest.php` for create: at least one manager required (FR-001); uid must be an existing user; display name required; duplicate uid refused; an unusable password hash is set and never returned (FR-002)
- [X] T024 [P] [US1] Unit test in `apps/service_accounts/tests/unit/Listener/BeforeUserLoggedInListenerTest.php`: password sign-in of a service account is refused; a token credential of the same account is not refused (research R4, O-2)
- [X] T025 [P] [US1] Unit test in `apps/service_accounts/tests/unit/Listener/BeforePasswordUpdatedListenerTest.php`: a password change for a service account is vetoed (FR-002)
- [X] T026 [P] [US1] Core test in `tests/Core/Controller/LostControllerTest.php`: `email()` and `setPassword()` refuse a service account before any mail is sent or password is changed (FR-002)
- [X] T027 [P] [US1] Unit test in `apps/service_accounts/tests/unit/Collaboration/ServiceAccountSearchPluginTest.php`: results carry display name, description and the Service marker (FR-003, FR-046)
- [X] T028 [P] [US1] Unit test in `apps/service_accounts/tests/unit/Listener/UserDeletedListenerTest.php`: a deleted user is removed as manager; an account left with no manager notifies administrators and service-account administrators (FR-040)
- [X] T029 [P] [US1] Controller test in `apps/service_accounts/tests/unit/Controller/AccountsControllerTest.php`: an ordinary user's `POST /accounts` is refused before any write; a service token's request is refused (FR-014)
- [X] T030 [P] [US1] Vitest in `apps/service_accounts/src/components/AccountList.spec.ts`: the "Service accounts" filter returns only service accounts (quickstart §11)

### Implementation for User Story 1

- [X] T031 [US1] Create `apps/service_accounts/lib/Service/AccountService.php` with `create()`: validate the uid against an existing user, set an unusable password hash via `OCP\Security\ISecureRandom` and `OCP\Security\IHasher`, insert the `Service account` row and its managers, and emit `ServiceAccountCreated`. Make T023 pass.
- [X] T032 [US1] Add `list()`, `get()` and `updateDetails()` to `AccountService.php`. `updateDetails()` changes only `display_name` and `description`. Make the list filter and search (uid, display name) match `contracts/management-api.md` `GET /accounts`.
- [X] T033 [US1] Create `apps/service_accounts/lib/Controller/AccountsController.php` with `GET /accounts`, `POST /accounts`, `GET /accounts/{uid}` and `PUT /accounts/{uid}`. Each calls `PermissionService` before the operation. Add the routes to `appinfo/routes.php`.
- [X] T034 [US1] Create `apps/service_accounts/lib/Controller/ManagersController.php` with `PUT /accounts/{uid}/managers`. Refuse an empty list with `manager_required`. Changing managers is an administrator or existing-manager action. Cite `data-model.md` `Manager` rules.
- [X] T035 [US1] Add manager add and remove to `AccountService.php` through `ServiceAccountManagerMapper`. Reject removing the last manager. Managers stay ordinary users, with no admin rights granted (FR-005).
- [X] T036 [US1] Create `apps/service_accounts/lib/Notification/Notifier.php` implementing `OCP\Notification\INotifier`, with notification types for "manager added" and "account created". Register it in `Application::register()` with `registerNotifierService`.
- [X] T037 [US1] Create `apps/service_accounts/lib/Listener/UserDeletedListener.php` for `OCP\User\Events\UserDeletedEvent`. Remove the user's manager rows. If an account has no manager left, notify administrators and service-account administrators (FR-040). Register it in `Application::boot()`.
- [X] T038 [US1] Create `apps/service_accounts/lib/Listener/BeforeUserLoggedInListener.php` for `OCP\User\Events\BeforeUserLoggedInEvent`. Refuse a password credential of a service account and allow token credentials (research R4, O-2). Confirm first that the event can veto and that it is dispatched for token logins. Register it.
- [X] T039 [US1] Create `apps/service_accounts/lib/Listener/BeforePasswordUpdatedListener.php` for `OCP\User\Events\BeforePasswordUpdatedEvent`. Veto the change for a service account (FR-002). Confirm the veto first (O-3). Register it.
- [X] T040 [US1] Edit `core/Controller/LostController.php` `email()` and `setPassword()` to refuse a service account before any mail is sent or any password changed (FR-002). Keep the change to a single check.
- [X] T041 [US1] Create `apps/service_accounts/lib/Collaboration/ServiceAccountSearchPlugin.php` implementing `OCP\Collaboration\Collaborators\ISearchPlugin`, returning display name, description and a Service marker. Register it through the collaborator plugin mechanism in `lib/private/Collaboration/Collaborators/` (research R10, FR-003, FR-046).
- [X] T042 [US1] Create `apps/service_accounts/lib/Settings/AdminSection.php` (`IIconSection`) and `AdminSettings.php` (`ISettings` and `IDelegatedSettings`, FR-041). Register both in `appinfo/info.xml` and `Application.php`.
- [X] T043 [US1] Create the admin audit consumer `apps/admin_audit/lib/Listener/ServiceAccountEventListener.php` and register it. Record "account created" and "managers changed" (FR-044). Later stories extend it.
- [X] T044 [US1] Create `apps/service_accounts/src/services/accounts.ts`, the OCS client for `GET /accounts` and `POST /accounts`, with typed models.
- [X] T045 [US1] Create `apps/service_accounts/src/components/AccountList.vue` with the Service badge and the "Service accounts" filter (FR-003), and `CreateAccountDialog.vue` with uid, display name, description and manager picker. Mount them from `src/settings-admin.ts`.
- [X] T046 [US1] Edit the Users list in `apps/settings/src/` (the component under `components/Users/` and its parent view) to show the Service badge and the "Service accounts" filter (FR-003, C4). Join the service-account uid set from `GET /accounts` on the client, so `apps/settings` needs no PHP change.

**Checkpoint**: US1 is complete when T023 to T046 pass and the scenario A steps in `quickstart.md` pass on a live instance.

---

## Phase 4: User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

**Goal**: A manager issues a named, scoped token with an expiry within the instance maximum. The value is shown once. Managers see every token, renew or revoke them, and receive the 7-day expiry notice.

**Independent Test**: As a manager, issue "CI export job" with a limited scope and a 30-day expiry. Confirm the value is shown once, the list shows its fields, the integration can use it, and revoking stops it at once.

### Tests for User Story 2 ⚠️

- [X] T047 [P] [US2] Unit test in `apps/service_accounts/tests/unit/Service/TokenServiceTest.php`: lifetime accepted from 1 to the maximum; a value above the maximum is refused with `lifetime_exceeds_maximum` and the maximum is named in the message (FR-013). Cite `data-model.md` `Service token metadata.lifetime_days`.
- [X] T048 [P] [US2] Unit test in `TokenServiceTest.php`: renew sets expiry to now plus the lifetime (FR-010); revoke invalidates the core token and deletes the metadata row
- [X] T049 [P] [US2] Controller test in `apps/service_accounts/tests/unit/Controller/TokensControllerTest.php`: the token value appears only in the create response (FR-008); the list never includes it; a service token is refused on every token endpoint before any change (FR-014)
- [X] T050 [P] [US2] Unit test in `apps/service_accounts/tests/unit/BackgroundJob/ExpiryNoticeJobTest.php`: a manager gets one notice per token, 7 days before expiry, recorded in `expiry_notified_at`; a manager with no email gets the notification only (FR-011, SC-005)
- [X] T051 [P] [US2] Vitest in `apps/service_accounts/src/components/IssueTokenDialog.spec.ts`: the token value is shown once and is absent after the dialog closes (FR-008)

### Implementation for User Story 2

- [X] T052 [US2] Create `apps/service_accounts/lib/Service/TokenService.php` with `issue()`: `IProvider::generateToken()` with type `PERMANENT_TOKEN`, expiry from the requested lifetime, scope via `IToken::setScope()` (default: no scope key, "Everything this account can reach"), and a `ServiceToken` row with kind `manual`. Make T047 pass.
- [X] T053 [US2] Add `renew()` and `revoke()` to `TokenService.php`: renew uses `IProvider::setExpires()` with now plus `lifetime_days`; revoke uses `invalidateTokenById()` and deletes the metadata row. Make T048 pass.
- [X] T054 [US2] Create `apps/service_accounts/lib/Controller/TokensController.php` with `GET /accounts/{uid}/tokens`, `POST /accounts/{uid}/tokens`, `POST /accounts/{uid}/tokens/{id}/renew` and `DELETE /accounts/{uid}/tokens/{id}`. Call `PermissionService` first. Build the list from core token fields (last used, last IP) and the metadata row (created by, kind, device name). Make T049 pass.
- [X] T055 [US2] Add the typed events `TokenIssued`, `TokenRenewed` and `TokenRevoked` in `lib/Events/`. Publish them to the activity service (FR-043) and extend `ServiceAccountEventListener` in admin_audit (FR-044).
- [X] T056 [US2] Create `apps/service_accounts/lib/BackgroundJob/ExpiryNoticeJob.php` as a `TimedJob`, daily. It sends a notice and an email (`OCP\Mail\IMailer`) 7 days before a token expires, once per token. Register it in `Application::boot()`. Make T050 pass.
- [X] T057 [US2] Add the "token expiring" notification type to `Notifier.php` (FR-011, FR-045)
- [X] T058 [US2] Confirm the remote address is stored for app-password logins (research R7, O-4). If it is not, show "unknown" in the list and record the gap in the PR description. Do not change core.
- [X] T059 [US2] Create `apps/service_accounts/src/components/TokenList.vue` (name, scope, created by, created at, expires at, last used, last IP, device name, Renew and Revoke actions) and `IssueTokenDialog.vue` (value shown once, with lifetime input limited to the maximum from `ConfigService`). Add the client calls to `src/services/accounts.ts`.

**Checkpoint**: US2 is complete when T047 to T059 pass and the scenario B steps in `quickstart.md` pass on a live instance.

---

## Phase 5: User Story 3 - Connect a device with a pairing code (Priority: P1)

**Goal**: A manager creates a 6-digit code valid for 7 days for 1 to 50 devices. A device pairs with the account name, the code and a device name, and receives its own token. A code stops after 5 wrong attempts, after its device capacity, or when replaced.

**Independent Test**: Create a code for 2 devices. Pair one device, confirm its token is listed under its name, pair a second device with the same code, and confirm a third is refused.

### Tests for User Story 3 ⚠️

- [X] T060 [P] [US3] Unit test in `apps/service_accounts/tests/unit/Service/PairingServiceTest.php`: every refusal (unknown account, unknown or expired code, used-up, replaced, capacity used up, disabled account, wrong code) returns the same `pairing_refused` response (FR-018)
- [X] T061 [P] [US3] Unit test in `PairingServiceTest.php`: an expired code is refused and the managers are notified that it expired (User Story 3 AS4); creating a new code sets the previous active code to `replaced` (AS5); the replacement shows the new code once (FR-020)
- [X] T062 [P] [US3] Unit test in `PairingServiceTest.php`: a successful pairing creates a token named after the device, with the default scope and the maximum lifetime, and a `Device` row (FR-016). Devices allowed must be from 1 to 50, default 1 (FR-015). Cite `data-model.md` `Pairing code.devices_allowed`.
- [X] T063 [P] [US3] Integration test in `apps/service_accounts/tests/integration/PairingCounterTest.php` on sqlite and pgsql: the conditional wrong-attempt update admits no more than 5 wrong attempts in total; the 5th wrong attempt sets `state` to `used_up` and notifies managers; a capacity update never exceeds `devices_allowed` under concurrent requests (SC-007). Cite `data-model.md` `Pairing code.wrong_attempts`, `Pairing code.devices_paired`.
- [X] T064 [P] [US3] Controller test in `apps/service_accounts/tests/unit/Controller/PairControllerTest.php`: input outside `account` 1 to 64 characters, `code` exactly 6 digits, or `deviceName` 1 to 255 characters returns `400 invalid_request` with no information about existence; the endpoint does not call the brute-force throttler (FR-019)

### Implementation for User Story 3

- [X] T065 [US3] Create `apps/service_accounts/lib/Service/PairingService.php` with `createCode()`: 6 digits from `ISecureRandom` (`random(6, CHAR_DIGITS)`), hash via `IHasher`, `devices_allowed` 1 to 50, `expires_at` now plus 7 days, and the previous active code set to `replaced`. Make T061 pass in part. Cite `data-model.md` `Pairing code.code_hash`, `Pairing code.expires_at`.
- [X] T066 [US3] Add `replaceCode()` to `PairingService.php`, which only accepts a used-up or expired code (FR-020)
- [X] T067 [US3] Add the wrong-attempt and capacity counters to `PairingCodeMapper.php` as conditional updates. The wrong-attempt update is `WHERE id = ? AND state = 'active' AND wrong_attempts < 5`. The capacity update is `WHERE id = ? AND state = 'active' AND devices_paired < devices_allowed`. Make T063 pass. Cite `data-model.md` `Pairing code.state`.
- [X] T068 [US3] Add `attempt()` to `PairingService.php`. Find the active code by account, compare the hash, increment wrong attempts on mismatch, and set `used_up` and notify at 5. On a match, take a capacity slot, create the device token through `TokenService::issue()` named after the device, insert the `Device` row, and set `completed` when full. Refuse disabled accounts and missing accounts with the generic response. Make T060 and T062 pass.
- [X] T069 [US3] Create `apps/service_accounts/lib/Controller/PairingController.php` with `POST /accounts/{uid}/pairing-codes`, `GET /accounts/{uid}/pairing-codes` (state, counts, expiry, never the code) and `POST /accounts/{uid}/pairing-codes/{id}/replace`. Call `PermissionService` first.
- [X] T070 [US3] Create the public `POST /pair` in `PairingController.php` with `#[PublicPage]` and `#[NoCSRFRequired]`. Do not apply the brute-force throttle attribute (FR-019). Return the 201 body from `contracts/device-api.md`, or the generic 403 `pairing_refused` body. Add the route to `appinfo/routes.php`.
- [X] T071 [US3] Add the typed events `PairingCodeCreated`, `DevicePaired`, `PairingCodeUsedUp` and `PairingCodeExpiredAttempt`. Publish them to the activity service (FR-043). Log failed pairings in the admin audit with the account uid and the reason, never in the device response (FR-044).
- [X] T072 [US3] Add the "code used up" and "code expired" notification types to `Notifier.php` (FR-017, FR-045)
- [X] T073 [US3] Create `apps/service_accounts/src/components/PairingCodeDialog.vue` (code shown once, devices count 1 to 50) and `PairingCodeList.vue` (state, devices paired, wrong attempts, expiry, Replace action). Add the client calls to `src/services/accounts.ts`.

**Checkpoint**: US3 is complete when T060 to T073 pass and the scenario C steps in `quickstart.md` pass on a live instance, including the 20-parallel wrong-code test.

---

## Phase 6: User Story 4 - Disable an account and cut off all access at once (Priority: P1)

**Goal**: Disabling an account rejects every token and pairing code at once, without deleting the tokens. Re-enabling restores the tokens that were not revoked or expired. Only administrators can re-enable.

**Independent Test**: With an account holding two tokens and one paired device, disable it. Confirm the tokens and the device are refused and pairing is refused. Re-enable as an administrator and confirm the tokens work again.

### Tests for User Story 4 ⚠️

- [X] T074 [P] [US4] Core test in `tests/lib/User/SessionTest.php`: `BeforeTokenAcceptedEvent` is dispatched from `validateToken()` and `tryTokenLogin()`; a vetoed token is rejected and is not deleted (research R3, C1)
- [X] T075 [P] [US4] Unit test in `apps/service_accounts/tests/unit/Listener/BeforeTokenAcceptedListenerTest.php`: a token of a disabled account is refused without an invalidation call; a token of an enabled account is allowed (FR-036, SC-004)
- [X] T076 [P] [US4] Unit test in `apps/service_accounts/tests/unit/Service/AccountServiceTest.php`: a manager may disable but not enable; an administrator may enable; a new token for a disabled account is refused with `account_disabled` (409); the disable response reports the count of rejected tokens (FR-036)
- [X] T077 [P] [US4] Integration test in `apps/service_accounts/tests/integration/DisableRestoreTest.php`: after disable the core token row still exists; after re-enable the non-expired, non-revoked token works again (User Story 4 AS4)

### Implementation for User Story 4

- [X] T078 [US4] Confirm the core call sites in `lib/private/User/Session.php` (`validateToken()` and the token branch of `tryTokenLogin()`) and that a refusal does not delete the token (O-1). Record the result in the PR description.
- [X] T079 [US4] Create the public event `lib/public/Authentication/Events/BeforeTokenAcceptedEvent.php`, marked `@experimental 36.0.0`, with a veto that rejects the token and does not delete it (C1)
- [X] T080 [US4] Edit `lib/private/User/Session.php` to dispatch `BeforeTokenAcceptedEvent` in `validateToken()` and the token branch of `tryTokenLogin()`, before the session is set up. Make T074 pass.
- [X] T081 [US4] Create `apps/service_accounts/lib/Listener/BeforeTokenAcceptedListener.php` that refuses tokens of disabled accounts by reading `Service account.enabled` (cache at most a few seconds, SC-004). Register it. Make T075 pass.
- [X] T082 [US4] Add `disable()` and `enable()` to `AccountService.php` (disable by manager or administrator, enable by administrator only, FR-036), with the `rejectedTokens` count. Make T076 pass.
- [X] T083 [US4] Add `POST /accounts/{uid}/disable` and `POST /accounts/{uid}/enable` to `AccountsController.php`, calling `PermissionService` first
- [X] T084 [US4] Refuse new tokens and new pairing codes for a disabled account in `TokenService::issue()` and `PairingService::createCode()` with `account_disabled`. Pairing stays generic (T068).
- [X] T085 [US4] Add the `AccountDisabled` and `AccountEnabled` events, publish them to the activity service of the account and its managers (FR-043), and record them in the admin audit (FR-044)
- [X] T086 [US4] Add the disable and enable control with a confirmation step to the account page in `apps/service_accounts/src/components/AccountPage.vue`

**Checkpoint**: US4 is complete when T074 to T086 pass and the scenario D steps in `quickstart.md` pass on a live instance.

---

## Phase 7: User Story 5 - Give the account access through groups (Priority: P2)

**Goal**: A manager adds the account to groups. Folders shared with those groups become reachable for the account's tokens, and removing a group removes that access.

**Independent Test**: Share a folder with group `Warehouse Hall 3`. As a manager, add the account to that group and confirm a token can see the folder. Remove the group and confirm it cannot.

### Tests for User Story 5 ⚠️

- [X] T087 [P] [US5] Controller test in `apps/service_accounts/tests/unit/Controller/GroupsControllerTest.php`: a user who is not a manager is refused before any change (User Story 5 AS4); a service token is refused (FR-014)
- [X] T088 [P] [US5] Unit test in `apps/service_accounts/tests/unit/Service/GroupServiceTest.php`: the picker returns the groups that the sharing dialog offers (AS1); a replace adds only new groups and removes only dropped ones (AS2, AS3)

### Implementation for User Story 5

- [X] T089 [US5] Create `apps/service_accounts/lib/Service/GroupService.php` with `pickerGroups()`, which reuses the group source of the sharing dialog in `lib/private/Collaboration/Collaborators/GroupPlugin.php` and does not reimplement it (AGENTS.md, reuse)
- [X] T090 [US5] Add `replaceGroups()` to `GroupService.php` using `IGroupManager::addToGroup()` and `removeFromGroup()` on the diff only. Make T088 pass.
- [X] T091 [US5] Create `apps/service_accounts/lib/Controller/GroupsController.php` with `GET /groups/picker` and `PUT /accounts/{uid}/groups`. Call `PermissionService` first. Make T087 pass.
- [X] T092 [US5] Add the `GroupAdded` and `GroupRemoved` events, publish them to the activity service (FR-043), and record them in the admin audit (FR-044)
- [X] T093 [US5] Create `apps/service_accounts/src/components/GroupPicker.vue`, reusing the sharing dialog's group picker component if one exists, otherwise a shared component in `apps/settings`

**Checkpoint**: US5 is complete when T087 to T093 pass and the scenario E steps in `quickstart.md` pass on a live instance.

---

## Phase 8: User Story 6 - Automatic token rotation and delivery to the integration (Priority: P2)

**Goal**: A set delivery address receives every rotated token every 30 days. The old token keeps working until the new one is delivered, delivery is retried for 24 hours, and every attempt is logged. An integration can rotate its own token and set its address with its token.

**Independent Test**: Set a delivery address to a test endpoint and send a test delivery. Then make the endpoint fail, force a rotation, confirm the old token still works, and confirm the new token is delivered once the endpoint recovers.

### Tests for User Story 6 ⚠️

- [X] T094 [P] [US6] Unit test in `apps/service_accounts/tests/unit/Service/DeliveryServiceTest.php`: any 2xx is success; a 3xx chain that ends in 2xx within 3 redirects is success; a redirect loop or a fourth redirect fails; the timeout is 10 seconds; `http_status` is null on timeout; the response excerpt is cut to 4 KB (FR-023, FR-025, FR-026). Cite `data-model.md` `Delivery address and delivery log.response_excerpt`.
- [X] T095 [P] [US6] Unit test in `apps/service_accounts/tests/unit/Service/RotationServiceTest.php`: the new token value is stored encrypted (`ICrypto`); the old token stays valid until a 2xx; a 2xx invalidates the old token and clears the pending row; after 24 hours without success the new token is discarded, the old one kept, and the outcome is `gave_up`; disabling the account discards the pending rotation (FR-023, FR-027, edge case). Cite `data-model.md` `Pending rotation.encrypted_value`.
- [X] T096 [P] [US6] Unit test in `apps/service_accounts/tests/unit/BackgroundJob/RotationJobTest.php`: only accounts with a delivery address, delivery enabled instance-wide, and `last_rotation_at` older than 30 days are rotated (FR-022)
- [X] T097 [P] [US6] Unit test in `apps/service_accounts/tests/unit/BackgroundJob/DeliveryRetryJobTest.php`: retries wait 1, 5, 15 and 60 minutes, then hourly, and stop when the 24-hour window closes (FR-023)
- [X] T098 [P] [US6] Unit test in `apps/service_accounts/tests/unit/Service/DeliveryUrlTest.php`: an address must be http or https with a host and at most 2048 characters, otherwise `delivery_url_invalid` (FR-021). Cite `data-model.md` `Service account.delivery_url`.
- [X] T099 [P] [US6] Controller test in `apps/service_accounts/tests/unit/Controller/TokensControllerRotateTest.php`: `POST /token/rotate` returns a new token and a new lifetime, and the old token stops once the new one is issued (FR-012); a token without the rotate scope is refused by core

### Implementation for User Story 6

- [X] T100 [US6] Create `apps/service_accounts/lib/Service/DeliveryService.php` using `OCP\Http\Client\IClientService` with timeout 10 s, `allow_redirects` max 3, `allow_local_address` true, and a `User-Agent` without any instance identifier. Store each attempt in `DeliveryLogEntry`, with the response excerpt cut to 4 KB (`contracts/delivery.md`). Make T094 pass.
- [X] T101 [US6] Add `setDeliveryUrl()` to `DeliveryService.php`, validating the URL (T098), and record the change through the activity service and admin audit (FR-043, FR-044). Make T098 pass.
- [X] T102 [US6] Create `apps/service_accounts/lib/Service/RotationService.php`: create the new token through `TokenService`, encrypt its value with `ICrypto` into `PendingRotation`, set `last_rotation_at` on success, and on success invalidate the previous token and clear the pending row. After 24 hours, discard the new token, log `gave_up`, and notify managers. Make T095 pass.
- [X] T103 [US6] Add the `disable` hook to `AccountService::disable()` that discards any pending rotation (edge case in spec)
- [X] T104 [US6] Create `apps/service_accounts/lib/BackgroundJob/RotationJob.php` as a `TimedJob`, hourly. It queues one rotation per due account, only when the instance delivery setting is on (FR-022). Register it. Make T096 pass.
- [X] T105 [US6] Create `apps/service_accounts/lib/BackgroundJob/DeliveryRetryJob.php` as a `QueuedJob` with the retry schedule (1, 5, 15, 60 minutes, then hourly) until the 24-hour window closes. Make T097 pass.
- [X] T106 [US6] Create `apps/service_accounts/lib/BackgroundJob/RetentionJob.php` as a daily `TimedJob` that deletes delivery log rows older than 90 days. Cite `data-model.md` `Delivery address and delivery log` (retention decision in the plan).
- [X] T107 [US6] Create `apps/service_accounts/lib/Controller/DeliveryController.php` with `PUT /accounts/{uid}/delivery`, `POST /accounts/{uid}/delivery/test` (sends `delivery.test` with a non-working sample value, FR-024), and `GET /accounts/{uid}/delivery/log` (limit default 50, max 200). Call `PermissionService` first.
- [X] T108 [US6] Add `PUT /token/delivery` and `GET /token/delivery/log` to `apps/service_accounts/lib/Controller/TokensController.php` (or a dedicated controller) with `#[TokenScope('service_accounts:delivery:configure')]`. Fills the gap noted in the generation notes (FR-025).
- [X] T109 [US6] Add `POST /token/rotate` with `#[TokenScope('service_accounts:tokens:rotate')]` to the token endpoints. It rotates only the calling token's account (FR-012).
- [X] T110 [US6] Create `apps/service_accounts/lib/Command/RotateCommand.php` for `occ service-accounts:rotate <uid>` (operator rotation). Register it in `appinfo/info.xml`.
- [X] T111 [US6] Add the failed-delivery notification type to `Notifier.php`, and the activity entry for "delivery failed for 24 hours" (FR-027, FR-043)
- [X] T112 [US6] Create `apps/service_accounts/src/components/DeliverySettings.vue`: the URL field, Send test delivery, and the log table with status, time, duration and response excerpt (FR-025, FR-024)

**Checkpoint**: US6 is complete when T094 to T112 pass and the scenario F steps in `quickstart.md` pass on a live instance.

---

## Phase 9: User Story 8 - Convert an existing shared account in place (Priority: P2)

**Goal**: An administrator converts an ordinary account such as `scanner@` into a service account. Its files, shares, group memberships and app passwords are kept, its password is removed, and its existing app passwords appear as legacy.

**Independent Test**: Convert an existing account with files, a share, a group membership and an app password in use. Confirm nothing changed except the password, and that the client still works.

### Tests for User Story 8 ⚠️

- [X] T113 [P] [US8] Unit test in `apps/service_accounts/tests/unit/Service/AccountServiceConvertTest.php`: conversion requires an ordinary local user and at least one manager; the password is replaced with an unusable hash; `converted_from_ordinary` is true; no file, share or group method is called (FR-038). Cite `data-model.md` `Service account.converted_from_ordinary`.
- [X] T114 [P] [US8] Unit test in `AccountServiceConvertTest.php`: an app password with no expiry is listed as legacy, can be revoked, and is never given an expiry (FR-039)
- [X] T115 [P] [US8] Integration test in `apps/service_accounts/tests/integration/ConversionTest.php`: after conversion a legacy app password still validates until it is revoked (User Story 8 AS4), and the former password is refused (AS2)

### Implementation for User Story 8

- [X] T116 [US8] Add `convert()` to `apps/service_accounts/lib/Service/AccountService.php`, administrator only. Update the existing user in place, add managers, and replace the password with an unusable hash. Make T113 pass.
- [X] T117 [US8] Add `POST /accounts/{uid}/convert` to `AccountsController.php`, with `PermissionService::assertCanConvert()` first
- [X] T118 [US8] Mark core tokens with a null expiry and no metadata row as `legacy` in `TokensController.php` list responses. Allow `DELETE` for legacy tokens of the same account (FR-039). Make T114 pass.
- [X] T119 [US8] Add the converted event `AccountConverted`, publish it to the activity service and the admin audit (FR-043, FR-044)
- [X] T120 [US8] Create the conversion dialog `apps/service_accounts/src/components/ConvertAccountDialog.vue` and the "legacy, no expiry" label in `TokenList.vue`

**Checkpoint**: US8 is complete when T113 to T120 pass and the scenario H steps in `quickstart.md` pass on a live instance.

---

## Phase 10: User Story 7 - Scan to me: scans go to the person at the device (Priority: P3)

**Goal**: A person at a device identifies by username or badge number. A scan is saved into their Scans folder without overwriting, and the device lists and reprints the last 5 scans that this account delivered to that person.

**Independent Test**: Enable Scan to me for everyone. As a test user, choose a Scans folder. Deliver a file from the device as that user, confirm it appears there, then list and download the recent scans. Confirm users outside the allowed groups are refused.

### Tests for User Story 7 ⚠️

- [X] T121 [P] [US7] Unit test in `apps/service_accounts/tests/unit/Service/ScanServiceTest.php`: a name collision adds a suffix and overwrites nothing (FR-032); a missing Scans folder falls back to `/Scans`, re-creates it, and notifies the person (edge case); a quota overflow is refused with `quota_full` (413); Scan to me off is refused with `scan_disabled` before any write (FR-029); an unknown person and a person outside the allowed groups get the same `scan_refused` body (FR-035)
- [X] T122 [P] [US7] Integration test in `apps/service_accounts/tests/integration/ScanRecordTest.php`: the recent list returns at most 5 rows, newest first, only for this account and this person; download and thumbnail return 404 for any other scan (FR-033). Cite `data-model.md` `Scan record` (index on account, person, delivered_at).
- [X] T123 [P] [US7] Integration test in `apps/service_accounts/tests/integration/BadgeTest.php` on sqlite and pgsql: a duplicate badge is refused with `badge_in_use` (FR-030); the person may set their own badge and an administrator may set any. Cite `data-model.md` `Badge number.badge`.
- [X] T124 [P] [US7] Controller test in `apps/service_accounts/tests/unit/Controller/ScanControllerTest.php`: each device route requires its own scope via `#[TokenScope]`; a management route refuses a service token (FR-014)
- [X] T125 [P] [US7] Vitest in `apps/service_accounts/src/components/ScansFolderSettings.spec.ts`: a folder path is validated before it is saved (FR-031)

### Implementation for User Story 7

- [X] T126 [US7] Add `PUT /accounts/{uid}/scan` to `AccountsController.php` (enabled, audience `all` or `groups`, groups). Groups are required when the audience is `groups`. Cite `data-model.md` `Service account.scan_audience`, `Scan to me settings and groups.group_id`.
- [X] T127 [US7] Create `apps/service_accounts/lib/Service/BadgeService.php` and `apps/service_accounts/lib/Controller/BadgeController.php` with `PUT /users/{uid}/badge` (the person or an administrator). Refuse duplicates with `badge_in_use`. Make T123 pass.
- [X] T128 [US7] Create `apps/service_accounts/lib/Settings/PersonalSettings.php` (`ISettings`, personal section) and `src/components/ScansFolderSettings.vue`, which stores user config `service_accounts` / `scans_folder` with default `/Scans` (FR-031). Validate the folder through `IRootFolder`.
- [X] T129 [US7] Create `apps/service_accounts/lib/Service/ScanService.php` with `deliver()`: resolve the person by username or badge, check Scan to me is on, check group membership and re-check it before commit, check quota, choose the folder (or `/Scans`, created on demand with a notice), write with `IRootFolder` as the target user with collision suffixing, record a `ScanRecord`, and publish activity to the person and the account (FR-034). Make T121 pass.
- [X] T130 [US7] Add `recent()`, `download()` and `thumbnail()` to `ScanService.php`. Limit to 5 newest rows for this account and person; use `OCP\IPreview` for thumbnails. Make T122 pass.
- [X] T131 [US7] Create `apps/service_accounts/lib/Controller/ScanController.php` with `POST /scan` (`#[TokenScope('service_accounts:scan:deliver')]`), and `GET /scan/recent`, `GET /scan/{fileId}/download`, `GET /scan/{fileId}/thumbnail` (`#[TokenScope('service_accounts:scan:list')]`). Check the account is enabled before each operation (FR-036). Return the codes in `contracts/device-api.md`. Make T124 pass.
- [X] T132 [US7] Add the `ScanDelivered` event and publish it to the activity service (FR-034)
- [X] T133 [US7] Create `apps/service_accounts/src/components/ScanSettings.vue` for managers: enable, audience (everyone or groups) and group picker

**Checkpoint**: US7 is complete when T121 to T133 pass and the scenario G steps in `quickstart.md` pass on a live instance, including delivery within 30 seconds (SC-010).

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the full validation runs

- [X] T134 Verify every typed event in `lib/Events/` has a consumer. Each one is handled by the activity service and by `ServiceAccountEventListener` in admin_audit, or by the notifier (AGENTS.md)
- [X] T135 [P] Verify every route in `contracts/management-api.md` and `contracts/device-api.md` appears in `appinfo/routes.php` with the same path and method. Device routes carry `#[TokenScope]`. Management routes carry none (research R6).
- [X] T136 [P] Verify every user-facing string in `lib/` and `src/` uses the translation functions, with no hard-coded English (spec Assumptions: labels only)
- [X] T137 [P] Check the contexts in quickstart §11: sharing dialog and Smart Picker show the Service marker; the Users list filter works; public share pages offer no service-account surface
- [X] T138 [P] Check every new PHP file has the SPDX header, and every new file in the app has the correct license block (AGENTS.md)
- [X] T139 Remove dead code, redundant logic and process-describing comments from all new files (AGENTS.md)
- [ ] T140 Run `build/autoloaderchecker.sh` and regenerate `apps/service_accounts/composer/` (AGENTS.md)
- [ ] T141 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts`, and fix any failure
- [X] T142 Run `npx vitest run apps/service_accounts` and fix any failure
- [ ] T143 Run quickstart scenarios A to H on a live Nextcloud 36 instance on sqlite and on pgsql, and record the results with the failing steps. This is the live-instance validation AGENTS.md requires.
- [ ] T144 Confirm the PR size against the six-PR delivery split in `plan.md`, and that each PR carries the AI disclosure and `Assisted-by` trailer (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User stories (Phases 3 to 10)**: depend on Foundational. US1 is the practical starting point, because every other story needs an account. Within the set, US2 and US3 need US1's account and managers; US4 needs US2's tokens and US3's codes; US5 needs US1; US6 needs US2; US8 needs US1 and US2; US7 needs US3 and US6.
- **Polish (Final Phase)**: depends on the stories it checks

### Story Dependencies

- **US1 (P1)**: starts after Foundational. Delivers the MVP with US1 alone.
- **US2 (P1)**: needs US1 for the account
- **US3 (P1)**: needs US1 for the account and US2 for `TokenService::issue()`
- **US4 (P1)**: needs US2 and US3 to have tokens and codes to disable
- **US5 (P2)**: needs US1 only
- **US6 (P2)**: needs US2 tokens
- **US8 (P2)**: needs US1 and US2
- **US7 (P3)**: needs US3 pairing and US6 delivery

### Within Each Story

- Tests come first and must fail before implementation
- Entities before services, services before controllers, backend before the frontend
- Each story ends with its checkpoint

### Parallel Opportunities

- Setup tasks T002 to T006 touch different files
- Entity and mapper tasks T008 to T017 touch different files
- Test tasks in each story are marked [P]
- Frontend tasks in a story run in parallel with backend tasks once the OCS client exists
- Once US1 is complete, US5 can run in parallel with US2 and US3 by different people, since they touch different files. US8 waits for US2.

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1)
3. Validate scenario A on a live instance and stop there

### Incremental Delivery

Follow the six-PR split in `plan.md`:

1. Core hooks (C1 to C3) with core tests: T074 to T080, plus T026 and T040
2. App skeleton, data model and accounts (US1, US5, and the schema from Phase 2)
3. Tokens and disable/enable (US2, US4, US8 token parts)
4. Pairing (US3). Confirm the open product decisions in the spec's Assumptions first.
5. Delivery and rotation (US6)
6. Scan to me (US7). Confirm the security decisions on FR-033 and FR-028 first.

Each PR states AI tool use in its description and carries an `Assisted-by` trailer on AI-assisted commits. No `Signed-off-by` is added by the agent.

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- [Story] labels map each task to its user story for traceability
- Every test task must fail before its implementation exists
- Stop at any checkpoint to validate that story on its own

## Implementation decisions

- Phase 1-2 (T001-T022): config uses `registerConfigLexicon` (exists in this repo, as in `apps/federation`); keys `feature_enabled`, `delivery_enabled` (both default on, no default was specified) and `max_token_lifetime_days` (default 90, read clamped to 7-365).
- Phase 1-2: a caller is a service account when its uid has a `service_accounts` row. Such callers are refused by every PermissionService check, which matches the rule that service accounts have no usable password and act only through tokens.
- Phase 1-2: the service-account administrator is a member of a group delegated to `OCA\ServiceAccounts\Settings\AdminSettings` through `AuthorizedGroupMapper` (FR-041). That class is created with the admin settings section, not in Phase 1-2.
- Phase 1-2: `assertCanDisable` and `assertCanChangeGroups` delegate to `assertCanManage`. `assertCanIssueCredentials` also requires the feature to be on (FR-042).
- Phase 1-2: the data-model foreign keys are created only for `managers.account_uid` (cascade) and `devices.pairing_code_id`. Other cascades (FR-037) are explicit deletes in the service layer. Delete devices before pairing codes.
- Phase 1-2: `QBMapper::insert/update/delete` address the `id` column. The tables keyed by `uid`, `token_id`, or (`account_uid`, `group_id`) need query-builder writes when their stories add them.
- Phase 1-2: activity publishing is skipped unless `IAppManager::isEnabledForAnyone('activity')` (R13, O-5).
- Phase 1-2: T005 creates the `tests/unit` and `tests/integration` directories and no bootstrap, because `apps/files_reminders/tests` has none. Git does not track the empty `tests/integration` and `lib/Events` directories until files are added.
- Phase 1-2: T004 adds the vite entry and an `src/settings-admin.ts` that only loads the modulepreload polyfill. The admin UI belongs to the admin section story.
- Phase 1-2: `composer/composer.json` is copied from `files_reminders`. `composer.lock` and the generated autoloader are not created, because no composer or php runs in this environment.
- Phase 1-2: `service_accounts` is added to `shippedApps` in `core/shipped.json`, after `serverinfo`.
- Phase 1-2: `.gitignore` ignores `/apps*/*` unless listed, so `!/apps/service_accounts` is added. Without it git hides the whole app.
- Phase 3 (T023-T046): C2 refusal reads a user config flag, `service_accounts` / `is_service_account`, set on create. Core cannot read app tables. Conversion and deletion (US8 and later) must keep the flag in step with `service_accounts`.
- Phase 3: the password-login veto throws `CredentialsUnavailableException` from `BeforeUserLoggedInEvent`. Core login (`LoginController` and `Chain`) does not catch it, so a web sign-in of a service account may surface as an error page. The unusable password hash still refuses the sign-in. Verify on a live instance.
- Phase 3: passwordless token logins dispatch an empty password, and a token given as the password is allowed. `tryTokenLogin()` dispatches the token's stored login password, so a legacy token that still stores a password would be refused. US8 conversion must clear stored token passwords (FR-038, FR-039).
- Phase 3: changing managers is an instance administrator action, following the authorization table ("Not change managers"). T034 and the endpoint note say an existing manager may too; the table was followed. Reviewer to confirm.
- Phase 3: accounts are created with `IUser::setPasswordHash()`, not `setPassword()`, so the `BeforePasswordUpdatedEvent` veto does not block creation. The uid must be an existing core user (data-model FR-001).
- Phase 3: the collaborator search plugin is registered with `ISearch::registerPlugin()` in `Application::boot()`, not in `lib/private`. Results use the `users` set and carry `isServiceAccount`.
- Phase 3: the account payload has no `tokenCount` or `pairedDeviceCount` yet. US2 and US3 add them.
- Phase 3: the Users list "Service accounts" filter is applied to the page of users already loaded, so a large instance may need server-side paging later.

- Phase 4 (T047-T059): T058 result: core `authtoken` has no remote-address column (checked the migrations, `PublicKeyToken` and `Session`), so `lastIp` is always null and the UI shows "unknown". Core is unchanged. Put this gap in the PR description.
- Phase 4: `created_at` is added to `service_account_tokens`. FR-009 asks for "created at", and neither core nor `data-model.md` stores it. This edits the US0 migration, which is not released.
- Phase 4: the contract example `scope: {"scopes": ["files:read"]}` is refused by core, because `TokenScopes::updateScope` requires `files:write` alongside `files:read`. The error is returned as `invalid_request`. The contract example needs a reviewer decision.
- Phase 4: renew caps the stored lifetime at the current maximum and clears `expiry_notified_at`, so a renewed token gets a new 7-day notice.
- Phase 4: an omitted `lifetimeDays` means the instance maximum. Revoke also deletes the device row. Core deletes expired tokens after a 7-day grace and prunes inactive ones, so orphaned metadata rows stay. They are left out of the list and `tokenCount`, but not deleted.
- Phase 4: the expiry job is registered under `<background-jobs>` in `info.xml`, as `files_reminders` does, not in `Application::boot()`. T056 says boot.
- Phase 4: `TokenRenewed` is consumed by `ActivityListener` only. `TokenIssued` and `TokenRevoked` go to `ActivityListener` and admin_audit, because FR-044 names issue and revoke.
- Phase 4: `AbstractServiceAccountController` no longer takes `AccountService`. `AccountsController` and `ManagersController` take it themselves. Error responses merge `getDetails()`, so the lifetime error includes `maximumDays`.
- Phase 4: `tokenCount` is in the account payload, so `AccountService` now depends on `TokenService`. Its constructor and the two unit tests that build it changed.
- Phase 4: the token list response includes `maxLifetimeDays` for the issue dialog. The dialog issues full-access tokens, because T059 has no scope picker. A reviewer needs to decide whether that picker belongs in this PR.
- Phase 4: the list's `scope` is a comma-joined string, or null for full access, following the contract example.

- Phase 5 (T060-T073): `TokenService::issue()` now calls a private `createToken()`. `issueForDevice()` reuses it with no caller check, full scope, the maximum lifetime, kind `paired` and creator `pairing`. The disabled-account refusal for tokens is still T084, so `issue()` does not refuse disabled accounts yet.
- Phase 5: pairing does not reuse `issue()`, because the device has no IUser and `issue()` runs `assertCanIssueCredentials`. Both paths share `createToken()`.
- Phase 5: `POST /pair` returns `scope: "everything"` as the contract example shows. The token list returns `null` for full scope, so the two responses differ.
- Phase 5: refusals throw one `PairingRefusedException`. The reason goes only to the `PairingRefused` event (admin audit). An expired code dispatches `PairingCodeExpiredAttempt` and notifies managers on every attempt, with no throttle on that notification. A reviewer should decide whether to rate-limit it.
- Phase 5: the expired state is derived from `expires_at` in the listing and is not stored. `replaceCode()` accepts a used-up code or an active code whose time has passed.
- Phase 5: a correct code read before the fifth wrong attempt commits can still pair in the same instant. The capacity update keeps the WHERE clause from T067 and does not test `wrong_attempts`.
- Phase 5: capacity, token creation and the device row run in one transaction, so a failed token issue frees the slot. Wrong-attempt counting stays outside it, so refusals persist.
- Phase 5: `QBMapper` has no `find()`. `PairingCodeMapper::findById()` is added for the replace path.
- Phase 5: `PairingCodeCreated` goes to the admin audit only. FR-043 does not list code creation for the activity feed, and FR-044 does not list it for the audit, so this is extra logging.
- Phase 5: `DevicePaired` and `PairingCodeUsedUp` go to `ActivityListener`, which now handles them as well as the token events.
- Phase 5: T064 names `PairControllerTest.php`, but it tests `PairingController`. The file name follows the task.
- Phase 5: the `pair()` refusal body adds a `message` from IL10N, as the contract shows. The other error responses have no message.
- Phase 5: `pairedDeviceCount` counts the device rows of the account. Device rows remain until their core token is revoked or pruned.
- Phase 6 (T074-T086): O-1 confirmed by reading `lib/private/User/Session.php`. The disabled-user branch that deletes tokens is `checkTokenCredentials()` (`invalidateToken`), which runs after the new dispatch in `validateToken()`, so a veto returns first. In `tryTokenLogin()` the veto returns before `loginWithToken()`, the client session clear and the one-time token invalidation. `logout()` on the validateSession path invalidates only the browser session id, not the vetoed app token. Confirmed by code reading only; not run on a live instance.
- Phase 6: `Event` has no veto flag. `BeforeTokenAcceptedEvent` carries `veto()` and `isVetoed()`, following `ShareReviewAccessCheckEvent`. Listeners veto, and core checks `isVetoed()` after dispatch.
- Phase 6: `tryTokenLogin()` dispatches the event twice on a token login (before the session setup, and again inside the reused `validateToken()`). The second dispatch is redundant but harmless.
- Phase 6: `PermissionService::assertAccountEnabled()` runs after the permission check in `TokenService::issue()`, `PairingService::createCode()` and `replaceCode()`. `replaceCode()` is refused too because it creates a new code. `renew()` is not refused, because a vetoed token is already refused.
- Phase 6: T076 asks for the new-token refusal in `AccountServiceTest`, but `AccountService` issues no tokens. The refusal tests are in `TokenServiceTest` and `PairingServiceTest`.
- Phase 6: `BeforeTokenAcceptedListener` reads `service_accounts` on every token check and does not cache. SC-004 holds without a cache. Add one only if profiling shows a cost.
- Phase 6: `disable()` and `enable()` dispatch only on a real state change. `disable()` returns `countTokens()`, which counts core tokens still held, expired ones included. The response's `rejectedTokens` may therefore be higher than the live token count.
- Phase 6: `AccountEnabled` is published to activity and audited, but FR-043 and FR-044 list only the disable. A reviewer should confirm the enable entries.
- Phase 6: `AccountPage.vue` did not exist, so it is new. It holds the disable and enable control with a confirmation dialog and is mounted in `AccountList.vue` for the selected account. Managers see Enable too, and the server refuses it with 403.
- Phase 6: `AccountsControllerTest` built `AccountService` without `DeviceMapper`, which Phase 4 and 5 added. The test is fixed.
- Phase 6: `tests/integration/DisableRestoreTest.php` (T077) and the frontend spec `AccountPage.spec.ts` are written and lint-checked but not run. No PHP, PHPUnit or node_modules in this environment.
- Phase 7 (T087-T093): `IGroupManager` has no `addToGroup()`/`removeFromGroup()`. Membership is changed with `IGroup::addUser()`/`removeUser()` on the group from `IGroupManager::get()`, which is how the core group API works here. `replaceGroups()` changes only the diff.
- Phase 7: the picker calls `ISearch::search()` with `IShare::TYPE_GROUP`, the same registered `GroupPlugin` the sharing dialog runs, so it offers the same groups. Nothing is reimplemented. `GroupPlugin` is not called directly, because it is not in the OCP API.
- Phase 7: no reusable group picker exists. `SharingInput.vue` is tied to creating a share. `GroupPicker.vue` is local to `service_accounts`, not a shared component in `apps/settings`, to avoid cross-app coupling.
- Phase 7: the permission checks run in `GroupService` before any work, as `AccountService` does, not in the controller. The eight existing controllers follow the same pattern. The picker uses `PermissionService::assertCanPickGroups()`, which requires managing at least one account.
- Phase 7: `GET /accounts/{uid}` returns `groups` as `{gid, displayName}` objects, following the contract's account page data. The list endpoint does not, because it would need one group lookup per account. `AccountsController` now takes `GroupService`.
- Phase 7: `PUT /accounts/{uid}/groups` refuses an unknown group with `not_found` before any membership changes. It does not check the group against the picker's list (for example hidden groups), so an administrator can still add a group the picker hides.
- Phase 7: `GroupAdded` and `GroupRemoved` go to `ActivityListener` and admin_audit. Core's own `UserAddedEvent` and `UserRemovedEvent` audit entries also appear for each membership change, so an audit entry may appear twice.
- Phase 7: `GroupPicker.spec.ts` and the PHP tests are written and lint-checked but not run. No PHP, PHPUnit, vitest or node_modules are in this environment.
- Phase 7: `admin_audit/lib/AppInfo/Application.php` had a `// System tags` comment above the service account block added in Phase 4-6. That comment is moved back above the tag registrations.
- Phase 8 (T094-T112): pending rotation is one row per rotated token, unique on (`account_uid`, `token_id`), not one per account as `data-model.md` says. FR-022 rotates every token of the account, and each delivery carries one token. The migration is edited, as the unreleased US0 table was earlier.
- Phase 8: `last_rotation_at` is set when a rotation starts, not on a successful delivery as T102 says. Otherwise a failing address would start a new rotation every hour.
- Phase 8: the rotation cycle covers the account's unexpired tokens and skips any token already pending. The integration's own rotation (`POST /token/rotate`) returns the new token at once and nothing is queued.
- Phase 8: `POST /token/rotate` finds the calling token id in the session key `token-id`, which core sets on token logins. Core has no public accessor for it. Verify on a live instance.
- Phase 8: retries are scheduled with `IJobList::scheduleAfter` (1, 5, 15, then 60 minutes, then hourly) instead of re-queueing. `RotationJob` calls `startRotation()` directly rather than queueing one job per account.
- Phase 8: a delivery times out when the client exception message contains "timed out". Core's `IClient` has no typed timeout exception.
- Phase 8: a rotated paired device keeps its row by moving it to the new token when the rotation completes. A gave-up rotation therefore leaves the device on its current, still valid, token.
- Phase 8: an empty delivery address clears it, as null does. Non-empty addresses are trimmed before validation.
- Phase 8: `DeliverySettings.vue` cannot save an empty field, so a save never clears the address. Removing it is a separate action with confirmation.
- Phase 8: test delivery is refused for disabled accounts (no delivery to a disabled account, edge case). `occ service-accounts:rotate` is refused for an account without a delivery address.
- Phase 9 (T113-T120): legacy app passwords are found in `TokenService`, not `TokensController`. The controller passes the service result through. A legacy token is a core permanent token with a null expiry and no metadata row. Its creator and creation time are null, because core stores neither.
- Phase 9: conversion clears the stored login password on every core token of the account, browser session tokens included, not only app passwords. Otherwise a token still holding the old password would be refused by the C2 listener (research R12, Phase 3 note).
- Phase 9: `assertCanConvert` runs first in `AccountService::convert()`, as `create()` does, not in the controller. T117 named the controller, but the service is where every other check runs.
- Phase 9: conversion does not check the feature flag, while creation does. A reviewer should decide whether an instance with the feature off may still convert.
- Phase 9: `AccountConverted` goes to the activity feed as T119 says, but FR-043 does not list conversion for activity. A reviewer should confirm.
- Phase 9: legacy tokens are included in `tokenCount` and in the `rejectedTokens` of disable, because they also stop working when the account is disabled.
- Phase 9: managers may revoke a legacy token. Renew is refused for it, so no expiry is ever given. The token list hides Renew for legacy rows.
- Phase 9: the Convert button is shown to every user who can open the admin section. The server refuses non-administrators with 403, as it does for Enable.
- Phase 9: `ConvertAccountDialog.spec.ts`, `TokenList.spec.ts` and `ConversionTest.php` are written and lint-checked only. Vitest, PHPUnit and the autoloader checker cannot run in this environment.

- Phase 10 (T121-T133): FR-033 is implemented as the spec decision: the recent list and reprint use only the scans this service account delivered to the person (`service_account_scans`), not a listing of the Scans folder. The plan and spec still need PRD owner, Engineering lead and CISO confirmation before the 18 December review. Not changed here.
- Phase 10: FR-028 keeps the spec default (`all`, everyone on the instance) and the UI and API accept `groups`. The any-user-can-write exposure the spec flags still needs product sign-off.
- Phase 10: person lookup tries the username first, then the badge number. A username that equals another person's badge therefore wins. Both refusals are the same `scan_refused` response.
- Phase 10: the group check runs once, in `ScanService::resolveReceiver()`, before any write. The upload is fully received before the handler runs, so there is no separate re-check before commit. A person removed mid-upload is refused only on the next request.
- Phase 10: `scan_disabled` is checked after the account is confirmed enabled and before the person lookup, so it does not depend on the person (contract).
- Phase 10: quota uses `Folder::getFreeSpace()` on the person's user folder, which applies the storage quota. Unlimited or unknown space is not checked.
- Phase 10: the fallback notice is sent only when the chosen folder differs from `/Scans` and is missing. A missing default `/Scans` is created silently on first delivery.
- Phase 10: `ScanDelivered` activity goes to the account, its managers and the person (FR-034). The default activity fan-out includes managers, so managers see scan file names in the account activity. A reviewer should confirm this is acceptable for clinical documents.
- Phase 10: uploaded content type (PDF, JPEG, PNG in the contract) is not validated yet. Only a non-empty name without `/` is checked. Open for a reviewer.
- Phase 10: badge numbers live in `service_account_badges` as data-model.md says, not in an `oc_accounts` property as R9 said. There is no UI to set a badge yet; only the `PUT /users/{uid}/badge` route exists.
- Phase 10: scan settings changes (`PUT /accounts/{uid}/scan`) write no activity or audit entry, because FR-043 and FR-044 do not list them. Audience `all` clears the stored group rows.
- Phase 10: the personal Scans folder endpoints are `GET/PUT /personal/scans-folder`. The default `/Scans` is accepted before it exists, other paths must exist as folders. Refused for service-account callers.
- Phase 10: `ScanSettings` and `DeliverySettings` are mounted in the admin settings account list, so only users who reach that section can manage Scan to me. Managers who are not delegated administrators cannot reach it. A reviewer must decide whether the manager UI belongs there.
- Phase 10: thumbnail and download routes are OCS routes returning `FileDisplayResponse`. `thumbnailUrl` is absolute (`linkToOCSRouteAbsolute`), while the contract example shows a relative path.
- Phase 10: `AbstractServiceAccountController::respond()` now passes errors through `errorResponse()`, so the file routes can refuse with the same bodies.
- Phase 10: download and thumbnail read the file through the person's `IUserFolder` only after the scan record for this account and person is found, so no other file of the person is reachable.

- Final T134: every typed event has a consumer. `TokenRenewed`, `TokenRotated`, `DeliveryFailed`, `PairingCodeUsedUp` and `ScanDelivered` go to the activity feed only, because FR-044 does not list them for the audit. `PairingCodeCreated` goes to the audit only (Phase 5). No event was missing a consumer.
- Final T135 (partial): the routes match the contracts except two endpoints that are not built. `DELETE /accounts/{uid}` has no task and no controller method, and FR-037 cascades are not written. `GET/PUT /admin/settings` has no route or controller, and the admin settings page is a stub. Both need a reviewer decision on scope. `GET /token/delivery/log` carries the delivery scope, but the device contract's scope table does not list it.
- Final T136: `lib/Activity/Provider.php` (`IProvider`) is added and registered in `info.xml`. The activity subjects had no text, so the activity app would drop them from the feed. Test: `tests/unit/Activity/ProviderTest.php`.
- Final T137: `SharingInput.vue` reads `shareWithDescription` for the second line, not `subline`. The search plugin now sets `shareWithDescription` too, so the sharing dialog shows "Service account" and the description. The public share pages expose no service-account surface (checked by reading). Live check remains in T143.
- Final T139: removed the unused `assertCanDelete` (no delete endpoint yet) and two unused test imports. Comments that cited spec labels (R7, C2) were reworded. Core `tryTokenLogin()` dispatches `BeforeTokenAcceptedEvent` twice. The first must stay, because it runs before the session clear and `loginWithToken()`. The second is in `validateToken()`, which `validateSession` also uses, so it is kept. Removing it needs a flag on a private core method, and the listener is an idempotent read, so it is harmless. The veto tests in `tests/lib/User/SessionTest.php` still cover this path.
- Final T139 (found during T142): `IssueTokenDialog.vue` never set the default lifetime when it first opened with `open` already true, because `reset()` ran only on close. Fixed by calling `reset()` on setup.
- Final T140 and T141: not run. No PHP, Composer or Nextcloud vendor is installed here. `build/autoloaderchecker.sh` exits at the missing `php`, and nothing was generated. The new PHP tests are lint-only.
- Final T142: `npm ci --ignore-scripts` installed 1338 packages (Node 22.20, while some dependencies ask for 22.22 or later, so npm printed engine warnings). `npx vitest run apps/service_accounts`: 10 files, 35 tests, all passing after the dialog fix. `node_modules` is git-ignored, and `package.json` and `package-lock.json` are unchanged.
- Final T144: the changed-line count is about 15,600. The tracked diff is 234 insertions and 4 deletions across 12 files. The untracked app code is about 15,400 lines (`apps/service_accounts` about 15,100, including about 5,400 in tests and 2,600 in `src`, plus `apps/admin_audit` 400). `specs/` adds 2,048 and `.specify/` adds 2,750, both outside the code count. `.specify/` is tooling and must stay out of every PR. The count is about five times the several-thousand-line warning level. Rough split of the six PRs from plan.md: 1 core hooks about 250; 2 skeleton, accounts and admin section about 3,000; 3 tokens and disable about 2,500; 4 pairing about 1,500; 5 delivery and rotation about 2,000; 6 scan to me about 3,500. These are estimates, so measure each PR after splitting. No PR was opened.
- Final T143: not done. Live-instance validation (quickstart A to H on SQLite and PostgreSQL) needs a running Nextcloud 36 instance, which this environment does not have.
- Final T135 (closed): `DELETE /accounts/{uid}` and `GET/PUT /admin/settings` are built, so every route in both contracts matches `routes.php`. The routes table also has `GET /token/delivery/log`, which neither contract documents. Its scope is `delivery:configure`, as the device contract's scope table does not list it, so the reviewer should confirm it or drop it.
- Final delete: the core user is deleted first, through `IUser::delete()` from `IUserManager::get()`, which `IUserManager` does not expose itself. A refused deletion then writes nothing, and a failure later leaves the account row for a retry. The order differs from the cascade list in the brief, which put the user last.
- Final delete: `AccountDeleted` is a new event, consumed by admin_audit only. FR-044 requires the audit entry, and audits in this app come from events. No activity entry is written, because FR-043 does not list deletion and the account is gone.
- Final delete: badge rows are keyed by the person's uid, so the account's badge row is removed with the user. Pending rotations reuse `RotationService::discardAll()`, and scan groups reuse `ScanGroupMapper::replaceGroups($uid, [])`.
- Final settings: `GET/PUT /admin/settings` are instance-administrator only, checked by `PermissionService::assertCanAdministerSettings()`. The lifetime is validated in `ConfigService::updateSettings()` before any write, and an out-of-range value returns `invalid_request` with HTTP 400, as `InvalidRequestException` does. The management contract's error table does not list `invalid_request`, so the reviewer should confirm the code. Settings changes write no activity or audit entry, because FR-043 and FR-044 do not list them.
- Final settings UI: the admin section still mounts `AccountList` and has no instance-settings form. No UI was added, so the new endpoints have no frontend consumer yet.
