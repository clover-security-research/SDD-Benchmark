---

description: "Task list for Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, contracts/delivery-payload.md, quickstart.md

**Tests**: Included. The repository's `AGENTS.md` requires tests for every logic change (PHPUnit under `apps/service_accounts/tests`, Behat under `build/integration`, Vitest for the frontend). Write each test first and confirm it fails before implementing.

**Organization**: Tasks are grouped by user story. Delivery slices from plan.md map to PRs: slice 1 = US1, US2, US6; slice 2 = US3; slice 3 = US5; slice 4 = US4; slice 5 = US7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story the task belongs to
- All new files need an SPDX AGPL-3.0-or-later header. Field citations like `data-model.md` `service_tokens.state` point to the canonical constraint; do not restate it in code comments.

## Path Conventions

New bundled app at `apps/service_accounts/` (namespace `OCA\ServiceAccounts`), plus small core hooks listed in plan.md. Tests in `apps/service_accounts/tests/Unit/` and `tests/Integration/`; Behat features in `build/integration/service_accounts_features/`.

---

## Phase 1: Setup

- [ ] T001 Create app skeleton `apps/service_accounts/appinfo/info.xml` (id, namespace, dependencies, empty background-jobs/commands/settings/activity/notifications sections) and `apps/service_accounts/lib/AppInfo/Application.php` with SPDX headers
- [ ] T002 [P] Register the app in `core/shipped.json` (shipped apps and always-enabled/default-enabled lists as for sibling apps)
- [ ] T003 [P] Add `apps/service_accounts/composer/` autoload config, `apps/service_accounts/tests/bootstrap.php` and `apps/service_accounts/phpunit.xml` mirroring `apps/files_reminders`
- [ ] T004 [P] Add frontend scaffolding: `apps/service_accounts/package`-level entries in root build config (`vite`/webpack entry in repo build files), `apps/service_accounts/src/main.ts`, `src/App.vue`, and a Vitest config
- [ ] T005 [P] Define scope constants in `apps/service_accounts/lib/TokenScopes.php` (`service_accounts:scan`, per research R4)

---

## Phase 2: Foundational (blocking)

**⚠️ No user story work can begin until this phase is complete**

- [ ] T006 Write schema migration `apps/service_accounts/lib/Migration/Version001000Date20261224000000.php` creating all tables in data-model.md (`service_accounts`, `service_managers`, `service_tokens`, `service_pairing_codes`, `service_delivery_secrets`, `service_delivery_log`, `service_scans`) with indexes and unique constraints as specified there. Column types and nullability follow `data-model.md` for every column, including `service_accounts.uid`, `service_accounts.description`, `service_accounts.delivery_url`, `service_tokens.device_name`, `service_tokens.state`, `service_pairing_codes.code_hash`, `service_pairing_codes.capacity`, `service_pairing_codes.attempts`, `service_pairing_codes.state`, `service_delivery_log.response`, `service_delivery_log.url`
- [ ] T007 [P] Entities and mappers in `apps/service_accounts/lib/Db/` for `ServiceAccount`, `ServiceManager`, `ServiceToken` (+ mappers) per data-model.md
- [ ] T008 [P] Entities and mappers in `apps/service_accounts/lib/Db/` for `PairingCode`, `DeliverySecret`, `DeliveryLogEntry`, `ScanRecord` (+ mappers) per data-model.md
- [ ] T009 [P] `apps/service_accounts/lib/Service/PolicyService.php`: reads and writes the instance policy app config keys (`enabled`, `max_lifetime_days`, `manager_groups`, `delivery_enabled`, `delivery_allow_list`) with the ranges and defaults in data-model.md "Instance policy"
- [ ] T010 [P] Unit test `apps/service_accounts/tests/Unit/Service/PolicyServiceTest.php` (defaults, 7–365 range rejection, manager group restriction)
- [ ] T011 Add `AccountService::isServiceAccount()` lookup and request-time helper in `apps/service_accounts/lib/Service/AccountService.php` (creation and conversion are added in US1/US6)
- [ ] T012 Core hook: token validity check in `lib/private/Authentication/Token/` (or the provider's validity path) that rejects tokens of service accounts when the feature is disabled and rejects `service_tokens.state` pending rows (`data-model.md` `service_tokens.state`); expose via an event/listener registered in `Application.php`, listener in `apps/service_accounts/lib/Listener/TokenValidityListener.php`
- [ ] T013 Unit tests for T012 in `apps/service_accounts/tests/Unit/Listener/TokenValidityListenerTest.php` and a core test in `tests/lib/Authentication/`
- [ ] T014 Add shared OCS exception handling and permission helper `apps/service_accounts/lib/Service/PermissionService.php` (admin / delegated admin / manager / own-token checks, used by all controllers, run before the guarded operation)
- [ ] T015 [P] Unit test `apps/service_accounts/tests/Unit/Service/PermissionServiceTest.php`
- [ ] T016 Run `build/autoloaderchecker.sh` after adding PHP files and commit the resulting autoload changes

**Checkpoint**: foundation ready.

---

## Phase 3: User Story 1 - Create and own a service account (P1) 🎯 MVP

**Goal**: Create passwordless accounts with managers, badge in the Accounts list and sharing search, group management by managers.

**Independent Test**: Quickstart step 1 and 2.

### Tests for US1

- [ ] T017 [P] [US1] Unit test `apps/service_accounts/tests/Unit/Service/AccountServiceTest.php` (create rejects no user manager; uid must exist and have no password hash per `data-model.md` `service_accounts.uid`)
- [ ] T018 [P] [US1] Unit test `apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php` (unique manager rows per `data-model.md` `service_managers.manager_type`, `service_managers.manager_id`; last user manager rule; manager policy groups; group escalation FR-004)
- [ ] T019 [P] [US1] Unit tests for login refusal in `tests/lib/Authentication/Login/` for the new login command, plus Login Flow v2 and password reset refusal
- [ ] T020 [P] [US1] Behat feature `build/integration/service_accounts_features/accounts.feature` (create, 400 without user manager, 403 for non-managers, group add allowed/denied, sharee search result with badge)

### Implementation for US1

- [ ] T021 [US1] `AccountService::create` in `apps/service_accounts/lib/Service/AccountService.php`: creates the user without password, inserts marker row (`data-model.md` `service_accounts.description`, `service_accounts.created_at`), managers, audit event, manager notification
- [ ] T022 [US1] `apps/service_accounts/lib/Service/ManagerService.php`: set/replace managers, enforce at least one user manager (`data-model.md` `service_managers.account_uid`), manager policy check, group membership changes limited per FR-004
- [ ] T023 [US1] Core hook: login command in `lib/private/Authentication/Login/` rejecting service accounts before session creation; refuse password `checkPassword`, Login Flow v2 and password reset for service accounts (research R3); register in `lib/private/Authentication/Login/Chain.php`
- [ ] T024 [US1] `apps/service_accounts/lib/Controller/AccountController.php`: `POST /accounts`, `GET/PUT /accounts/{uid}`, `PUT /accounts/{uid}/managers`, `PUT /accounts/{uid}/groups` per contracts/ocs-api.md, with attribute routes
- [ ] T025 [US1] Notification `apps/service_accounts/lib/Notification/Notifier.php` (manager named) and register in `info.xml`/`Application.php`
- [ ] T026 [P] [US1] Core hook: service-account flag in user data and `service` filter in `apps/provisioning_api/lib/Controller/UsersController.php` / `lib/private/User/`
- [ ] T027 [P] [US1] Core hook: badge and description in sharee search in `lib/private/Collaboration/Collaborators/UserPlugin.php` (+ test in `tests/lib/Collaboration/Collaborators/`)
- [ ] T028 [P] [US1] Accounts list badge and filter in `apps/settings/src/` (Vue components for the users list)
- [ ] T029 [US1] Admin create-account and manager view in `apps/service_accounts/src/views/AccountView.vue` and group picker component `src/components/GroupPicker.vue`
- [ ] T030 [US1] Admin settings section (delegable) `apps/service_accounts/lib/Settings/Admin.php` and `AdminSection.php` implementing `IDelegatedSettings`; `PolicyController` `GET/PUT /policy` in `lib/Controller/PolicyController.php`; frontend policy page `src/views/PolicyView.vue`
- [ ] T031 [US1] Disable/enable: `POST /accounts/{uid}/disable|enable` in `AccountController.php`, using the core user enabled state (research R7), setting `data-model.md` `service_accounts.disabled_by`
- [ ] T032 [US1] Refresh autoloader via `build/autoloaderchecker.sh`

**Checkpoint**: accounts can be created and discovered.

---

## Phase 4: User Story 2 - Issue, review, renew, revoke tokens (P1)

**Goal**: Listed, scoped, expiring tokens with renew, revoke, reminders, one credential list.

**Independent Test**: Quickstart step 3.

### Tests for US2

- [ ] T033 [P] [US2] Unit test `apps/service_accounts/tests/Unit/Service/TokenServiceTest.php` (max lifetime rejection; `data-model.md` `service_tokens.lifetime_days`; effective expiry is min of `authtoken.expires` and `service_tokens.reviewed_at` + max lifetime; renew sets both; lowering the maximum recomputes; legacy rows listed)
- [ ] T034 [P] [US2] Unit test `apps/service_accounts/tests/Unit/BackgroundJob/ExpiryReminderJobTest.php` (one notification and one email per manager at 7 days, once only)
- [ ] T035 [P] [US2] Unit test for credential-creation refusal listener `tests/Unit/Listener/CredentialCreationListenerTest.php` (`getapppassword`, Login Flow v2, app-password creation by a service token)
- [ ] T036 [P] [US2] Behat feature `build/integration/service_accounts_features/tokens.feature` (create, use via WebDAV, list, renew, revoke, disable, re-enable, scope refusal, 400 beyond maximum)

### Implementation for US2

- [ ] T037 [US2] `apps/service_accounts/lib/Service/TokenService.php`: create (uses `PublicKeyToken` permanent type, scope JSON via `OC\Authentication\Token\TokenScopes`, `data-model.md` `service_tokens.creator`, `service_tokens.reviewed_at`), list (join `authtoken`, legacy marker), renew, revoke (through the provider so cache is invalidated), effective expiry
- [ ] T038 [US2] `apps/service_accounts/lib/Controller/TokenController.php`: `GET/POST /accounts/{uid}/tokens`, `POST .../renew`, `DELETE .../{id}`; secret returned once only
- [ ] T039 [US2] Credential-creating endpoint guard in `apps/service_accounts/lib/Listener/CredentialCreationListener.php` plus core hook points in `core/Controller/ClientFlowLoginV2Controller.php`, `core/Controller/AppPasswordController.php` (research R5)
- [ ] T040 [US2] `apps/service_accounts/lib/BackgroundJob/ExpiryReminderJob.php` and Notifier/mail template for expiring tokens with login-required Renew link; register in `info.xml`
- [ ] T041 [US2] Activity provider, settings and events (`apps/service_accounts/lib/Activity/`) for token issued, renewed, revoked, account disabled (FR-031)
- [ ] T042 [US2] Frontend token list and create dialog `apps/service_accounts/src/components/TokenList.vue`, `TokenCreateDialog.vue`, Vitest `src/components/TokenList.spec.ts`
- [ ] T043 [US2] Add `service_accounts:scan` scope handling hook in token scope enforcement only if required by `OCA\Files\TokenScopes` (no change to existing scope semantics)

**Checkpoint**: US1 + US2 deliver a usable service-account with tokens.

---

## Phase 5: User Story 3 - Pair a device with a code (P1)

**Goal**: Public pairing with exact atomic counters and non-revealing failures.

**Independent Test**: Quickstart step 4.

### Tests for US3

- [ ] T044 [P] [US3] Unit test `apps/service_accounts/tests/Unit/Service/PairingServiceTest.php` (superseding, expiry 7 days, capacity 1–50 per `data-model.md` `service_pairing_codes.capacity`, 5 attempts per `service_pairing_codes.attempts`, state transitions per `service_pairing_codes.state`, hashed code never plain, identical failure result)
- [ ] T045 [P] [US3] Integration test `apps/service_accounts/tests/Integration/PairingConcurrencyTest.php` (atomic conditional updates; 51 attempts on a 50 code give 50 tokens and 1 refusal)
- [ ] T046 [P] [US3] Behat feature `build/integration/service_accounts_features/pairing.feature` (two devices then refusal, 5 wrong tries, identical body for unknown account vs wrong code, shared-address non-blocking)

### Implementation for US3

- [ ] T047 [US3] `apps/service_accounts/lib/Service/PairingService.php`: create code (6 digits, keyed hash with account id, `data-model.md` `service_pairing_codes.code_hash`, `service_pairing_codes.expires_at`), atomic `used`/`attempts` updates (research R8), dummy hash comparison for unknown accounts, notify managers when used up
- [ ] T048 [US3] `apps/service_accounts/lib/Controller/PairingController.php`: `POST /accounts/{uid}/pairing-codes` (managers/admins), public `POST /pair` with `#[PublicPage]` and no address throttling; token gets default scope (`data-model.md` `service_accounts.default_scope`) and device name (`service_tokens.device_name`)
- [ ] T049 [US3] Activity and audit events: device paired, code used up (`apps/service_accounts/lib/Activity/`, `apps/admin_audit/lib/Actions/`)
- [ ] T050 [US3] Frontend pairing dialog with print view `apps/service_accounts/src/components/PairingDialog.vue` (replace-in-one-click)

**Checkpoint**: devices pair without long passwords.

---

## Phase 6: User Story 4 - Scan to me (P2)

**Goal**: Deliver, list and download scans, scoped to the person and the account.

**Independent Test**: Quickstart step 6.

### Tests for US4

- [ ] T051 [P] [US4] Unit test `apps/service_accounts/tests/Unit/Service/ScanServiceTest.php` (permission check runs before any storage call; identical refusal for unknown, ambiguous, opted out or not permitted; newest 5 only; only recorded scans exposed; collision suffix; quota failure leaves no partial file)
- [ ] T052 [P] [US4] Unit test `apps/service_accounts/tests/Unit/Service/BadgeLookupTest.php` and core test `tests/lib/Accounts/AccountManagerTest.php` additions (uniqueness, normalisation)
- [ ] T053 [P] [US4] Behat feature `build/integration/service_accounts_features/scan.feature`

### Implementation for US4

- [ ] T054 [US4] Core: `badge_number` profile property in `lib/public/Accounts/IAccountManager.php`, `lib/private/Accounts/AccountManager.php`, and accounts data unique index migration in `core/Migrations/` (research R11), private by default, admin editable
- [ ] T055 [US4] `apps/service_accounts/lib/Service/ScanService.php`: person resolution, policy checks (`data-model.md` `service_accounts.scan_enabled`, `service_accounts.scan_groups`), `scan_optout` preference, upload through the person's folder as that user with temp name then rename, `service_scans` record, list newest 5, download, preview URLs
- [ ] T056 [US4] `apps/service_accounts/lib/Controller/ScanController.php`: `POST/GET /scans`, `GET /scans/{id}` requiring scope `service_accounts:scan` and a token of the same account
- [ ] T057 [US4] Node-deleted listener removing `service_scans` rows: `apps/service_accounts/lib/Listener/NodeDeletedListener.php`
- [ ] T058 [P] [US4] Activity entry per delivered scan attributed to the service account in `apps/service_accounts/lib/Activity/`
- [ ] T059 [P] [US4] Personal settings for opt-out and badge in `apps/service_accounts/lib/Settings/Personal.php` and frontend; Files settings "Scans folder" control in `apps/files/lib/Settings/` and `apps/files/src/` (config `files`/`scans_folder`, writable own folder only)
- [ ] T060 [US4] Manager UI for Scan to me switch and groups in `apps/service_accounts/src/components/ScanSettings.vue` (PUT `/accounts/{uid}`)

**Checkpoint**: scans reach people.

---

## Phase 7: User Story 5 - Rotation and delivery (P2)

**Goal**: 30-day rotation pushed to a vetted URL with logged retries.

**Independent Test**: Quickstart step 5.

### Tests for US5

- [ ] T061 [P] [US5] Unit test `apps/service_accounts/tests/Unit/Service/DestinationPolicyTest.php` (public allowed, private only if listed, CIDR, redirect re-check, DNS pinning)
- [ ] T062 [P] [US5] Unit test `apps/service_accounts/tests/Unit/Service/DeliveryServiceTest.php` (2xx success deletes replaced token and pending secret, backoff, 24 hour deadline, URL-in-force rule, response cut to 4 KB per `data-model.md` `service_delivery_log.response`, review date unchanged by rotation)
- [ ] T063 [P] [US5] Unit tests for `RotateTokensJobTest.php` and `DeliverSecretJobTest.php` in `apps/service_accounts/tests/Unit/BackgroundJob/`
- [ ] T064 [P] [US5] Behat feature `build/integration/service_accounts_features/delivery.feature` (set URL, rejected destination, test delivery, log, own-token access limited to own account)

### Implementation for US5

- [ ] T065 [US5] `apps/service_accounts/lib/Service/DestinationPolicy.php` (host and resolved-IP checks against allow list, pinned DNS, `on_redirect` hook)
- [ ] T066 [US5] `apps/service_accounts/lib/Service/DeliveryService.php`: set URL (`data-model.md` `service_accounts.delivery_url`, `service_accounts.delivery_set_by`), payload per contracts/delivery-payload.md, `IClientService` with 10 s timeout and 3 redirects, log rows (`service_delivery_log.status`, `duration_ms`, `kind`), secret stored with `ICrypto` (`data-model.md` `service_delivery_secrets.secret_enc`, `service_delivery_secrets.deadline`)
- [ ] T067 [US5] Pending token handling in `TokenService`: create pending row (`service_tokens.replaces_token_id`), activation on 2xx, deletion of replaced token; consumed by T012 listener
- [ ] T068 [US5] `apps/service_accounts/lib/BackgroundJob/RotateTokensJob.php` and `DeliverSecretJob.php` (timed, exponential backoff); register in `info.xml`; respect `delivery_enabled`
- [ ] T069 [US5] `apps/service_accounts/lib/Controller/DeliveryController.php`: `GET/PUT /accounts/{uid}/delivery`, `POST .../delivery/test`, `GET .../delivery/log`, and `POST /accounts/{uid}/tokens/self/rotate` (inherits metadata, keeps `reviewed_at`)
- [ ] T070 [US5] Allow-list commands `apps/service_accounts/lib/Command/AllowList{Add,Remove,List}.php` and register in `info.xml`
- [ ] T071 [US5] Notifications and Activity for 24-hour delivery failure and URL change by token (FR-025, FR-031); audit event for URL change
- [ ] T072 [US5] Frontend delivery panel with plain-HTTP warning and log table `apps/service_accounts/src/components/DeliveryPanel.vue`

**Checkpoint**: tokens rotate unattended.

---

## Phase 8: User Story 6 - Policy and conversion (P2)

**Goal**: Convert existing accounts in place; policy changes apply to legacy tokens.

**Independent Test**: Quickstart step 7.

### Tests for US6

- [ ] T073 [P] [US6] Unit test `apps/service_accounts/tests/Unit/Service/ConversionTest.php` (manager required, transaction, password hash removed, session tokens ended, legacy expiry ≤ max lifetime, lowering max recomputes from `reviewed_at`, manager policy refusal)
- [ ] T074 [P] [US6] Behat feature `build/integration/service_accounts_features/conversion.feature`

### Implementation for US6

- [ ] T075 [US6] `AccountService::convert` in `apps/service_accounts/lib/Service/AccountService.php` and `POST /accounts/{uid}/convert` in `AccountController.php`
- [ ] T076 [US6] `apps/service_accounts/lib/Command/ConvertCommand.php` (`service_accounts:convert <uid> --manager <uid>`, repeatable) registered in `info.xml`
- [ ] T077 [US6] Policy-lowering hook in `PolicyService` that recomputes expiry of all tokens from `service_tokens.reviewed_at` (including legacy tokens)
- [ ] T078 [P] [US6] "Convert to service account" action in `apps/settings/src/` Accounts list

---

## Phase 9: User Story 7 - Lifecycle, audit, notifications (P3)

**Goal**: Clean deletion, unmanaged-account alerts, full audit coverage.

**Independent Test**: Quickstart step 8.

### Tests for US7

- [ ] T079 [P] [US7] Unit tests `apps/service_accounts/tests/Unit/Listener/UserDeletedListenerTest.php` and `GroupDeletedListenerTest.php` (manager removal; admins notified when none left; account deletion removes tokens, codes, delivery secrets and log)
- [ ] T080 [P] [US7] Unit tests for audit listeners in `apps/admin_audit/tests/` covering each FR-032 event

### Implementation for US7

- [ ] T081 [US7] `apps/service_accounts/lib/Listener/UserDeletedListener.php` and `GroupDeletedListener.php`; unmanaged-account notification
- [ ] T082 [US7] Audit actions in `apps/admin_audit/lib/Actions/ServiceAccountActions.php` and wiring in `apps/admin_audit/lib/AppInfo/Application.php` for account created/deleted/converted/disabled, managers and group changes, token issued/revoked, pairing success/failure, delivery URL change
- [ ] T083 [US7] Feature-switch behaviour: when `enabled` is false tokens fail without deleting data and management pages are hidden (extends T012 and the settings/nav registration)

---

## Phase 10: Polish & Cross-Cutting

- [ ] T084 [P] Generate OpenAPI: `apps/service_accounts/openapi.json` (and composer scripts) from controller attributes
- [ ] T085 [P] Aggregate usage metrics through existing usage-report hooks without personal data (research R15) in `apps/service_accounts/lib/Service/MetricsService.php` + test
- [ ] T086 [P] Admin, installer pairing and integrator documentation under `apps/service_accounts/README.md` (or `docs` location used by sibling apps)
- [ ] T087 [P] Translations: wrap all strings with `t()`/`$l->t()`; no manual l10n files
- [ ] T088 Run `build/autoloaderchecker.sh`, `composer run cs:fix`, `composer run psalm` for the app and fix findings
- [ ] T089 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests`, the Behat features, and frontend `npm run test`
- [ ] T090 Walk through all steps of `quickstart.md` on a live instance and record outcomes in the PR description (human contributor repeats it)

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocks everything) → user stories → Phase 10.
- **US1** first (accounts). **US2** needs US1 (accounts, permissions). **US3** needs US2's `TokenService`. **US5** needs US2 (`TokenService`, pending rows). **US4** needs US1/US2 (scan scope tokens) and is otherwise independent of US3/US5. **US6** needs US1 and US2. **US7** hooks into all earlier stories' tables and can land last.
- Inside a story: tests, then services, then controllers, then UI.
- Same-file tasks are sequential: `AccountService.php` (T011, T021, T075), `AccountController.php` (T024, T031, T075), `TokenService.php` (T037, T067), `info.xml` (T001 and every task registering jobs/commands).

## Parallel Examples

```text
Phase 2:  T007 + T008 + T009 + T010 (different files)
US1:      T017 + T018 + T019 + T020 tests together; then T026 + T027 + T028
US3:      T044 + T045 + T046 tests together
US5:      T061 + T062 + T063 + T064 tests together
```

## Implementation Strategy

- **MVP**: Phases 1–2, then US1 and US2 (slice 1, minus conversion), validate with quickstart steps 1–3.
- **Incremental**: add US3 (pairing), US5 (delivery), US4 (scan), US6 (conversion), then US7, each as its own PR following plan.md slices. Open a discussion ticket with maintainers before starting, as the plan recommends.
- Keep PRs focused; if a slice exceeds a few thousand changed lines, split it further.
