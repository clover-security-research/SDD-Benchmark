---

description: "Task list for Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Required. `AGENTS.md` demands tests for every logic change (PHPUnit unit and DB integration, Behat for OCS/login flows). Test tasks come first inside each story and must fail before the implementation.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. `APP` = `apps/service_accounts`.

## Format: `- [ ] [ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: User story (US1–US7); none for Setup, Foundational and Polish
- Constrained fields are cited as `data-model.md` `Entity.field`; constraints are not repeated here.
- `build/autoloaderchecker.sh` must be run after adding PHP files (task T095).
- Every new file carries the SPDX AGPL-3.0-or-later header.
- Suggested PR split (plan.md, Complexity Tracking): (1) US1 + Foundational; (2) US2; (3) US3; (4) US5; (5) US4; (6) US6 + US7. Open an issue for discussion before starting.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Create app skeleton `APP/appinfo/info.xml` (id `service_accounts`, bundled, depends on nothing else) and `APP/appinfo/routes.php` per plan.md structure
- [X] T002 [P] Create `APP/lib/AppInfo/Application.php` (IBootstrap; registers listeners, notifier, activity provider, search plugin, settings) following `apps/files_reminders`
- [X] T003 [P] Create JS/TS build entries and `APP/package` wiring for `APP/src/` (admin policy, accounts page, personal settings) following the `apps/settings` build setup; register the app in the root build config
- [X] T004 [P] Add the app to the bundled-apps list (`core/shipped.json`) and `APP/tests/bootstrap.php`, `APP/tests/phpunit.xml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, policy and permission checks that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create migration `APP/lib/Migration/Version001000Date20261224000000.php` for all tables in data-model.md (`service_accounts`, `service_account_managers`, `service_account_tokens`, `service_account_pairing_codes`, `service_account_delivery`, `service_account_delivery_log`, `service_account_scans`) with the unique and index definitions listed there; compatible with MySQL, PostgreSQL, SQLite and Oracle via `ISchemaWrapper`
- [X] T006 [P] Create `APP/lib/Db/ServiceAccount.php` and `ServiceAccountMapper.php` for `service_accounts` (data-model.md `service_accounts.uid`, `service_accounts.scan_receivers`, `service_accounts.default_scope`)
- [X] T007 [P] Create `APP/lib/Db/Manager.php` and `ManagerMapper.php` for `service_account_managers` (data-model.md `service_account_managers.type`, `service_account_managers.principal`; unique row per account/type/principal)
- [X] T008 [P] Create `APP/lib/Db/ServiceToken.php` and `ServiceTokenMapper.php` for `service_account_tokens` (data-model.md `service_account_tokens.lifetime_seconds`, `service_account_tokens.device_name`, `service_account_tokens.token_id`)
- [X] T009 [P] Create `APP/lib/Db/PairingCode.php` and `PairingCodeMapper.php` (data-model.md `service_account_pairing_codes.state`, `service_account_pairing_codes.max_devices`, `service_account_pairing_codes.failed_attempts`, `service_account_pairing_codes.code_hash`, `service_account_pairing_codes.salt`)
- [X] T010 [P] Create `APP/lib/Db/DeliveryRegistration.php`, `DeliveryRegistrationMapper.php`, `DeliveryLog.php`, `DeliveryLogMapper.php` (data-model.md `service_account_delivery.url`, `service_account_delivery.set_by_type`, `service_account_delivery_log.status`, `service_account_delivery_log.kind`, `service_account_delivery_log.response_excerpt`)
- [X] T011 [P] Create `APP/lib/Db/ScanRecord.php` and `ScanRecordMapper.php` (data-model.md `service_account_scans.uid`, `service_account_scans.file_id`)
- [X] T012 [P] Implement `APP/lib/Service/PolicyService.php` over app config keys `enabled`, `max_token_lifetime_days`, `manager_groups`, `delivery_enabled` (data-model.md "Core-side data"; 7–365 range validated, default 90) with unit test `APP/tests/Unit/Service/PolicyServiceTest.php`
- [X] T013 Implement `APP/lib/Service/PermissionService.php` (admin, delegated service-account admin via `AuthorizedGroup`, manager of that account directly or through live group membership, token-itself) with unit test `APP/tests/Unit/Service/PermissionServiceTest.php` covering every role and denial; depends on T006, T007, T012
- [X] T014 [P] Core: add the refusal for flagged accounts (preference `core/service_account`) in new `lib/private/Authentication/Login/ServiceAccountCheckCommand.php`, add it to the login `Chain` in `lib/private/Authentication/Login/Chain.php`, with unit test `tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php`
- [X] T015 [P] Core: refuse browser-session creation for flagged accounts in `lib/private/User/Session.php` (login, loginWithCredentials, createSessionToken, loginWithToken, basic-auth session creation) with tests in `tests/lib/User/SessionTest.php`; stateless token auth for DAV/OCS must keep working
- [X] T016 [P] Core: refuse flagged accounts in `core/Controller/LostController.php`, `core/Controller/ClientFlowLoginController.php`, `core/Controller/ClientFlowLoginV2Controller.php` with tests in `tests/Core/Controller/`
- [X] T017 Add the OCS route table and `APP/lib/Controller/` base class that calls `PermissionService` and `PolicyService` before any action, returning the error shape in `contracts/ocs-management-api.md` (400/403/404/429); depends on T013

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Create and own a service account (Priority: P1) 🎯 MVP

**Goal**: Create accounts with named managers, no password, no interactive sign-in, Service badge, findable in sharing.

**Independent Test**: Create an account, confirm the badge, manager notification and personal-settings entry, and that web login, login flows and password reset are refused.

### Tests for User Story 1

- [X] T018 [P] [US1] Unit tests for `AccountService` create/validate (≥1 individual user manager, uid collision with users and groups, manager-group policy) in `APP/tests/Unit/Service/AccountServiceTest.php`
- [X] T019 [P] [US1] DB integration test for create + manager lookup + group-membership manager rights in `APP/tests/Integration/AccountLifecycleTest.php`
- [X] T020 [P] [US1] Behat feature `build/integration/features/service_accounts.feature`: create, denial for non-managers, refused web login, login flow v1/v2, password reset, create without individual manager (400)
- [X] T021 [P] [US1] Unit test for `ServiceAccountSharePlugin` (match on uid, display name and description; result carries `isServiceAccount` and description) in `APP/tests/Unit/Collaboration/ServiceAccountSharePluginTest.php`

### Implementation for User Story 1

- [X] T022 [US1] Implement `APP/lib/Service/AccountService.php`: create user via database backend with unusable password cleared, write `service_accounts` row (data-model.md `service_accounts.uid`, `service_accounts.description`), managers rows (data-model.md `service_account_managers.type`, `service_account_managers.principal`), mirror preference `core/service_account=1`, enforce manager-group policy; depends on T006, T007, T012
- [X] T023 [US1] Implement `APP/lib/Controller/AccountsController.php` (`POST /accounts`, `GET /accounts`, `GET /accounts/{uid}`, `PUT /accounts/{uid}`, `PUT /accounts/{uid}/enabled`, `DELETE /accounts/{uid}` per `contracts/ocs-management-api.md`) and register routes
- [X] T024 [US1] Implement `APP/lib/Controller/ManagersController.php` (`PUT /accounts/{uid}/managers` full replacement, same validation as create)
- [X] T025 [P] [US1] Implement `APP/lib/Notification/Notifier.php` subject "You manage the service account …" and the manager-named notification dispatch in `AccountService` (FR-006)
- [X] T026 [P] [US1] Implement `APP/lib/Settings/Personal.php` listing accounts the user manages, and `APP/lib/Settings/AdminSection.php`
- [X] T027 [P] [US1] Implement `APP/lib/Collaboration/ServiceAccountSharePlugin.php` and register it so sharee search (share dialog, Smart Picker, public contexts) returns description and badge flag
- [X] T028 [P] [US1] Add `isServiceAccount` to the users API consumed by `apps/settings` via a listener in `APP/lib/Listener/`, and a Service badge plus filter in the Accounts list in `apps/settings/src/`
- [X] T029 [P] [US1] Vue accounts management page (create form, managers, enable/disable) in `APP/src/views/Accounts.vue` and `APP/src/main-accounts.ts`
- [X] T030 [US1] Implement user/group deletion listeners `APP/lib/Listener/UserDeletedListener.php` and `GroupDeletedListener.php` (remove manager rows) — manager-removal notification logic completes in US7

**Checkpoint**: US1 independently functional (MVP).

---

## Phase 4: User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

**Goal**: Group membership, scoped expiring tokens, renewal, revocation, reminders, unified credential list.

**Independent Test**: Add to group, issue scoped token, use it, renew, revoke; client rejected.

### Tests for User Story 2

- [X] T031 [P] [US2] Unit tests for `TokenService` (expiry ≤ maximum, renew caps to current maximum, revoke, disable/enable) in `APP/tests/Unit/Service/TokenServiceTest.php`
- [X] T032 [P] [US2] DB integration test: expired token rejected by core provider, revoked token rejected, rotation via `IProvider::rotate` resets lifetime, in `APP/tests/Integration/TokenLifecycleTest.php`
- [X] T033 [P] [US2] Unit test for `ExpiryReminderJob` (7 days ahead, short-lifetime case creation+1h, sent once via `reminder_sent_at`, none when feature off) in `APP/tests/Unit/BackgroundJob/ExpiryReminderJobTest.php`
- [X] T034 [P] [US2] Behat feature `build/integration/features/service_accounts_tokens.feature`: issue, over-maximum 400, list shows last use/IP, renew, revoke → 401, disable → 401, unmanaged app passwords listed

### Implementation for User Story 2

- [X] T035 [US2] Implement `APP/lib/Service/TokenService.php`: issue (authtoken row of type permanent with `expires` and `TokenScopes`, plus `service_account_tokens` row; data-model.md `service_account_tokens.lifetime_seconds`, `service_account_tokens.token_id`), renew, revoke, credentials listing including pre-existing app passwords flagged "no managed lifetime"; depends on T008
- [X] T036 [US2] Implement `APP/lib/Controller/TokensController.php` (`GET /accounts/{uid}/credentials`, `POST /accounts/{uid}/tokens`, `POST …/renew`, `DELETE …/{id}`)
- [X] T037 [US2] Implement group membership endpoints in `APP/lib/Controller/AccountsController.php` or new `GroupsController.php` (`GET/PUT/DELETE /accounts/{uid}/groups/{gid}`) restricted to groups the share dialog permits (reuse sharing group restriction helper), admins unrestricted
- [X] T038 [US2] Core: add rotation hook so a token rotated by its holder receives a fresh full lifetime — listener in `APP/lib/Listener/TokenRotatedListener.php` using stored `lifetime_seconds` capped by policy; add the core event/hook in `lib/private/Authentication/Token/` only if no existing event fires
- [X] T039 [US2] Implement `APP/lib/BackgroundJob/ExpiryReminderJob.php` and mail template `APP/templates/mail/expiry_reminder.php` (notification + email through `IMailer`, with signed single-use renew link)
- [X] T040 [US2] Implement `APP/lib/Controller/RenewController.php` (`GET /apps/service_accounts/renew/{signedToken}` requires login as current manager; confirmation POST renews) per `contracts/ocs-management-api.md`
- [X] T041 [US2] Enforce disable/enable (FR-014) in `AccountService::setEnabled` using `IUser::setEnabled`; enabling must not touch tokens
- [X] T042 [P] [US2] Vue token panel (create, one-time secret display, list, renew, revoke, group picker reusing the sharing group picker) in `APP/src/components/TokenList.vue` and `GroupPicker.vue`
- [X] T043 [P] [US2] Vitest component tests for the token panel in `APP/src/components/__tests__/TokenList.spec.ts`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Pair a device with a short code (Priority: P2)

**Goal**: Six-digit pairing codes, atomic under concurrency, no IP-based throttling, no account enumeration.

**Independent Test**: Code for 3 devices, 4 parallel pairings → 3 succeed; 5 wrong guesses use the code up and notify managers.

### Tests for User Story 3

- [X] T044 [P] [US3] Unit tests for `PairingService` (generation, hashing never reversible, state transitions, replace invalidates older, unknown account identical result and dummy compare) in `APP/tests/Unit/Service/PairingServiceTest.php`
- [X] T045 [P] [US3] DB integration concurrency tests (1 device/2 parallel → exactly 1; 50/50 all succeed and never more; counters consistent with wrong guess on last slot) on sqlite and pgsql in `APP/tests/Integration/PairingConcurrencyTest.php`
- [X] T046 [P] [US3] Behat feature `build/integration/features/service_accounts_pairing.feature`: success body, identical 403 for unknown account/wrong/used-up/expired code, 429 after per-account limit, site with shared IP unaffected

### Implementation for User Story 3

- [X] T047 [US3] Implement `APP/lib/Service/PairingService.php`: six-digit code from `ISecureRandom`, salted keyed hash (data-model.md `service_account_pairing_codes.code_hash`, `service_account_pairing_codes.salt`), expiry 7 days, atomic conditional `UPDATE` claims for `used_devices` and `failed_attempts` (data-model.md `service_account_pairing_codes.max_devices`, `service_account_pairing_codes.failed_attempts`, `service_account_pairing_codes.state`), replace in one transaction; depends on T009, T035
- [X] T048 [US3] Implement `APP/lib/Controller/PairingController.php`: public `POST /pair` without `#[BruteForceProtection]`, per-account `ILimiter` key (30 attempts / 10 min, managers notified once per window), uniform failure body; create token named after device with account default scope and maximum lifetime (data-model.md `service_account_tokens.device_name`)
- [X] T049 [US3] Implement manager endpoints `POST /accounts/{uid}/pairing-codes` and `POST …/replace` (data-model.md `service_account_pairing_codes.max_devices`; code returned once) in `APP/lib/Controller/PairingCodesController.php`
- [X] T050 [P] [US3] Notifier subject for used-up code and rate-limit alert in `APP/lib/Notification/Notifier.php`
- [X] T051 [P] [US3] Vue pairing panel (generate, show once, replace, state) in `APP/src/components/PairingPanel.vue`

**Checkpoint**: US3 independently testable.

---

## Phase 6: User Story 4 - Scan to me (Priority: P2)

**Goal**: Deliver, list and reprint scans in a person's own Scans folder, limited to files this account delivered.

**Independent Test**: Enable Scan to me, upload as the account for a person, see it in their folder with activity; list and fetch; outside-group person refused.

### Tests for User Story 4

- [X] T052 [P] [US4] Unit tests for `ScanService` (check order: feature on, scan enabled, scope, receiver; no overwrite naming; quota; folder is file/deleted/read-only; no partial file) in `APP/tests/Unit/Service/ScanServiceTest.php`
- [X] T053 [P] [US4] Unit tests for `BadgeResolver` (exactly one match; none/multiple/unknown all indistinguishable) in `APP/tests/Unit/Service/BadgeResolverTest.php`
- [X] T054 [P] [US4] DB integration test: list returns only the 5 latest scans delivered by this account, other files never returned (SC-009), scan record removed when file deleted, in `APP/tests/Integration/ScanDeliveryTest.php`
- [X] T055 [P] [US4] Core test for `badge_number` uniqueness, private default scope, editable only by owner and admins in `tests/lib/Accounts/AccountManagerTest.php`
- [X] T056 [P] [US4] Behat feature `build/integration/features/service_accounts_scan.feature` per `contracts/scan-api.md` including identical 403 for every refusal and 507/409/422 cases

### Implementation for User Story 4

- [X] T057 [P] [US4] Core: add `PROPERTY_BADGE_NUMBER` in `lib/public/Accounts/IAccountManager.php` with private default scope and uniqueness validation in `lib/private/Accounts/AccountManager.php`; expose it in the profile settings UI in `apps/settings`
- [X] T058 [P] [US4] Files: "Scans folder" preference (`files/scans_folder`, default `/Scans`, not translated; data-model.md "Core-side data") in `apps/files/lib/Settings/PersonalSettings.php` and its Vue source under `apps/files/src/`, with a PHP test in `apps/files/tests/Settings/`
- [X] T059 [US4] Implement `APP/lib/Service/BadgeResolver.php` using `oc_accounts_data`
- [X] T060 [US4] Implement `APP/lib/Service/ScanService.php`: store (temp name then rename, `getNonExistingName`, free-space check), list 5 latest with 128 px base64 PNG thumbnails via `IPreview`, fetch by id; records in `service_account_scans` (data-model.md `service_account_scans.uid`, `service_account_scans.file_id`); depends on T011, T059
- [X] T061 [US4] Implement `APP/lib/Controller/ScanController.php` (`POST/GET /scan/{person}`, `GET /scan/{person}/{id}`) with the app token scope `service_accounts:scan` (register through the scope registry, fall back to `TokenScopes::fromBlob` if app scopes are not accepted) and a uniform refusal
- [X] T062 [US4] Scan settings (enable, receivers; data-model.md `service_accounts.scan_enabled`, `service_accounts.scan_receivers`) in `AccountsController::update` and Vue `APP/src/components/ScanSettings.vue`
- [X] T063 [P] [US4] Activity provider/setting/filter for "«Display name» scanned «file» to your Scans folder" in `APP/lib/Activity/Provider.php`, `Setting.php`, `Filter.php`
- [X] T064 [US4] Listener `APP/lib/Listener/NodeDeletedListener.php` removing scan records when the file is deleted

**Checkpoint**: US4 independently testable.

---

## Phase 7: User Story 5 - Automatic rotation and delivery of tokens (Priority: P3)

**Goal**: 30-day rotation with posted delivery, retries, logging, test delivery.

**Independent Test**: Register a URL, force rotation, receive payload; failing receiver retries and finally notifies.

### Tests for User Story 5

- [X] T065 [P] [US5] Unit tests for `DeliveryService` (2xx success, 3-redirect cap, 10 s timeout, backoff schedule 1/2/4/8/15 min then hourly, 24 h deadline invalidates old token, delivery-off rotates nothing, excerpt ≤4096 bytes, only http/https accepted, non-https warning) in `APP/tests/Unit/Service/DeliveryServiceTest.php`
- [X] T066 [P] [US5] Unit tests for `RotateTokensJob` and `DeliveryRetryJob` in `APP/tests/Unit/BackgroundJob/`
- [X] T067 [P] [US5] DB integration test: pending secret stored encrypted and erased after delivery/expiry in `APP/tests/Integration/DeliveryPendingSecretTest.php`
- [X] T068 [P] [US5] Behat feature `build/integration/features/service_accounts_delivery.feature`: URL set by token only while unset, later change by manager only, log visibility, test delivery marked sample, integration cannot read other accounts (`GET /self`)

### Implementation for User Story 5

- [X] T069 [US5] Implement `APP/lib/Service/DeliveryService.php` with `IClientService` (`allow_local_address`, timeout 10, strict 3 redirects), `ICrypto` pending secret (data-model.md `service_account_tokens.pending_secret`, `service_account_tokens.pending_old_token_id`, `service_account_tokens.delivery_deadline`, `service_account_tokens.next_delivery_attempt`), log writing (data-model.md `service_account_delivery_log.response_excerpt`, `service_account_delivery_log.status`, `service_account_delivery_log.kind`); payload per `contracts/delivery-webhook.md`
- [X] T070 [US5] Implement `APP/lib/BackgroundJob/RotateTokensJob.php` (hourly) using `service_account_tokens.last_rotation`
- [X] T071 [US5] Implement `APP/lib/BackgroundJob/DeliveryRetryJob.php` (every 5 minutes)
- [X] T072 [US5] Implement `APP/lib/Controller/DeliveryController.php` (`GET/PUT/DELETE /delivery`, `POST /delivery/test`, `GET /delivery/log`) and `SelfController` (`GET /self`) with integration-token rules (data-model.md `service_account_delivery.url`, `service_account_delivery.set_by_type`); every URL change notifies managers
- [X] T073 [P] [US5] Notifier subject and activity for delivery failed for 24 hours and URL changed
- [X] T074 [P] [US5] Vue delivery panel (URL, http warning, send test, log table) in `APP/src/components/DeliveryPanel.vue`
- [X] T075 [US5] Implement `APP/lib/BackgroundJob/PruneJob.php` (delivery log 90 days, expired pairing codes, expired pending secrets) with unit test `APP/tests/Unit/BackgroundJob/PruneJobTest.php`

**Checkpoint**: US5 independently testable.

---

## Phase 8: User Story 6 - Convert existing accounts and govern the feature (Priority: P3)

**Goal**: In-place conversion (UI and occ) and instance policy.

**Independent Test**: Convert an account with an app password; policies apply.

### Tests for User Story 6

- [X] T076 [P] [US6] Unit tests for conversion (database backend only, other backends rejected, password cleared, files/shares/groups/app passwords retained, no convert-back) in `APP/tests/Unit/Service/AccountServiceConvertTest.php`
- [X] T077 [P] [US6] Command tests for `service-account:create|convert|list` (non-zero exit on no individual manager, collision, manager outside allowed groups) in `APP/tests/Unit/Command/`
- [X] T078 [P] [US6] Behat additions in `build/integration/features/service_accounts_policy.feature`: feature off → management and pairing unavailable, login still refused, lowered maximum applies to new/renewed tokens only, SA-admin cannot write settings, manager sees only own accounts

### Implementation for User Story 6

- [X] T079 [US6] Add `AccountService::convert` and `POST /accounts/{uid}/convert` (admin only) in `AccountService.php` and `AccountsController.php`
- [X] T080 [P] [US6] Implement `APP/lib/Command/Create.php`, `Convert.php`, `ListAccounts.php` per `contracts/occ-commands.md` and register them in `APP/appinfo/info.xml`
- [X] T081 [US6] Implement `APP/lib/Controller/SettingsController.php` (`GET/PUT /settings`; write restricted to instance admins) and `APP/lib/Settings/Admin.php` implementing `IDelegatedSettings` (delegable via `AuthorizedGroup`)
- [X] T082 [P] [US6] Vue admin policy form in `APP/src/views/AdminSettings.vue`; "Convert to service account" action in the Accounts list in `apps/settings/src/`
- [X] T083 [US6] Apply the feature-off behaviour (403 on management/pairing, existing tokens untouched, reminders and rotation skipped) centrally in the controller base class from T017

**Checkpoint**: US6 independently testable.

---

## Phase 9: User Story 7 - Lifecycle, activity and audit (Priority: P3)

**Goal**: Complete activity, notifications and audit, safe deletion.

**Independent Test**: Exercise each event and check entries contain no secrets; delete a manager and an account.

### Tests for User Story 7

- [X] T084 [P] [US7] Unit test asserting every app event class and log context carries ids only, never token secrets or pairing codes, in `APP/tests/Unit/Event/NoSecretsInEventsTest.php`
- [X] T085 [P] [US7] DB integration tests for manager deletion (removed; none left → admins and SA-admins notified) and account deletion (tokens, codes, delivery log gone; tokens stop working) in `APP/tests/Integration/DeletionTest.php`
- [X] T086 [P] [US7] Unit tests for activity events listed in FR-032 in `APP/tests/Unit/Activity/ProviderTest.php`

### Implementation for User Story 7

- [X] T087 [P] [US7] Define events in `APP/lib/Events/` (account created/deleted/converted/disabled, managers changed, group changed, token issued/revoked, pairing success/failure, delivery URL changed) dispatched from services
- [X] T088 [US7] Audit listeners in `apps/admin_audit/lib/Actions/` for the app's events (FR-034), with registration in `apps/admin_audit/lib/AppInfo/Application.php`
- [X] T089 [US7] Activity publishing for FR-032 events in `APP/lib/Activity/Provider.php` and settings in `Setting.php`
- [X] T090 [US7] Complete `UserDeletedListener` (notify admins and SA-admins when no manager remains) and implement `AccountService::delete` cascading tokens, pairing codes, delivery registration and log, scan rows (FR-035)
- [X] T091 [US7] Handle manager loss through group membership change: `UserRemovedFromGroup` listener `APP/lib/Listener/UserRemovedFromGroupListener.php`

**Checkpoint**: All stories functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T092 [P] Test enumerating every interactive sign-in route (SC-004) in `tests/lib/Authentication/ServiceAccountRoutesTest.php`
- [X] T093 [P] Admin manual, installer pairing guide and integrator guide notes in `APP/README.md`-equivalent docs location agreed with maintainers (documentation PR)
- [X] T094 [P] Metrics via existing OpenMetrics/`IMetricFamily` registration where available (research.md R11); otherwise record the deferral
- [X] T095 Run `build/autoloaderchecker.sh` and commit generated autoload files
- [X] T096 [P] Check SPDX headers on all new files (`reuse lint` or repository equivalent)
- [ ] T097 Run linters (`composer run cs:check`, `composer run lint`, `npm run lint`) and Psalm; fix findings
- [ ] T098 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests` and `pgsql` for the atomic pairing tests, plus core tests listed in `quickstart.md`
- [ ] T099 Run Behat `service_accounts*.feature` in `build/integration`
- [ ] T100 Execute the manual scenarios in `quickstart.md` on a live instance and record results for the contributor
- [X] T101 Review PR size and split per the plan's recommended split; prepare issue text for pre-implementation discussion

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) → user stories → Polish (10).
- Foundational blocks all stories.

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies.
- **US2 (P1)**: after Foundational; uses accounts from US1 for end-to-end tests but service code (T035) is independent.
- **US3 (P2)**: needs `TokenService` (T035) from US2.
- **US4 (P2)**: needs account type (US1) and tokens (US2) only; core badge/Scans folder tasks (T057, T058) are independent.
- **US5 (P3)**: needs tokens (US2); rotation extends T038.
- **US6 (P3)**: needs US1 services; policy tasks independent.
- **US7 (P3)**: touches services of all stories; implement after the stories whose events it records.

### Within Each Story

Tests first (must fail) → DB classes/services → controllers → UI → listeners/jobs.

### Parallel Opportunities

- Foundational mappers T006–T011 and core refusals T014–T016 run in parallel.
- Within each story all `[P]` test tasks run in parallel, as do Vue tasks.
- After Foundational, US1 and US2 can proceed in parallel; US4 core tasks (T057, T058) can start any time.

## Parallel Example: User Story 1

```text
Task: "Unit tests for AccountService in APP/tests/Unit/Service/AccountServiceTest.php"
Task: "Behat feature build/integration/features/service_accounts.feature"
Task: "Unit test for ServiceAccountSharePlugin in APP/tests/Unit/Collaboration/"
Task: "Implement Notifier in APP/lib/Notification/Notifier.php"
Task: "Implement ServiceAccountSharePlugin in APP/lib/Collaboration/"
```

## Implementation Strategy

### MVP First

1. Phase 1 and 2; 2. US1; 3. validate with the quickstart scenario 1; US2 completes the P1 value (tokens).

### Incremental Delivery

US1 → US2 → US3 → US4 → US5 → US6 → US7, each as its own PR following the split in plan.md, each validated against its Independent Test.

## Notes

- Never log or emit token secrets or pairing codes (FR-034).
- Permission checks run before the guarded operation in every controller method.
- Commits follow Conventional Commits with the `Assisted-by` trailer; no `Signed-off-by`.
