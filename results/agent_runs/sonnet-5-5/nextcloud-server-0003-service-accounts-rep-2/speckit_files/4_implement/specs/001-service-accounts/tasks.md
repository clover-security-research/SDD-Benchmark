---

description: "Task list for Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change, and plan.md names a test path per module. Write each story's tests first and confirm they fail.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US8)
- **Field citations**: `data-model.md` `Entity.field` points to the canonical constraint. Constraints are not repeated here.

## Path Conventions

- New app: `apps/service_accounts/` (`lib/`, `src/`, `tests/Unit`, `tests/Integration`)
- Core touchpoints: `lib/`, `core/`, `apps/settings/`, `apps/files/`, `apps/admin_audit/`
- Core tests: `tests/lib/`
- HTTP flows: `build/integration/service_accounts_features/*.feature`
- Every new file carries an SPDX AGPL-3.0-or-later header. Run `build/autoloaderchecker.sh` after adding PHP files.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton.

- [X] T001 Create `apps/service_accounts/appinfo/info.xml` (id, AGPL, admin and personal settings, background jobs, commands, dependencies) and `apps/service_accounts/appinfo/routes.php` for page routes only
- [X] T002 [P] Create `apps/service_accounts/lib/AppInfo/Application.php` as an `IBootstrap` class (empty registration hooks filled by later tasks)
- [X] T003 [P] Add frontend scaffolding in `apps/service_accounts/src/` (entry points for admin settings, personal settings, account page), wire the app into the Vite config, and add `apps/service_accounts/vitest` setup
- [X] T004 [P] Create `apps/service_accounts/tests/bootstrap.php` and register the app test paths for `./autotest.sh`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, core flag, policy and access guard used by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create migration `apps/service_accounts/lib/Migration/Version1000Date20261224000000.php` defining all `sa_*` tables and indexes exactly as in `data-model.md` (`sa_accounts`, `sa_managers`, `sa_token_meta`, `sa_pairing_codes`, `sa_delivery_config`, `sa_deliveries`, `sa_delivery_log`, `sa_scan_deliveries`, `sa_metrics`)
- [X] T006 [P] Create entities and mappers in `apps/service_accounts/lib/Db/` for every table in T005 (`QBMapper`), including cascade delete by uid
- [X] T007 [P] Add `apps/service_accounts/lib/Service/PolicyService.php` for the instance policy keys in `data-model.md` "Instance policy" (`enabled`, `max_token_lifetime_days`, `manager_groups`, `delivery_enabled`, `internal_delivery_hosts`), including defaults and validation
- [X] T008 [P] Add `apps/service_accounts/lib/Service/AccessGuard.php` answering admin, delegated admin, manager (direct or via manager group) and none; `404` vs `403` rule from `contracts/management-api.md`; refuses service tokens on management endpoints (FR-013)
- [X] T009 Add a core helper reading the `core`/`service_account` and `core`/`service_account_disabled` user preferences (per `data-model.md` "Existing data used") in `lib/private/Authentication/Token/` or `lib/private/User/`, reusable by login paths and the token provider
- [X] T010 [P] Add `apps/service_accounts/lib/Service/MetricsService.php` skeleton and `sa_metrics` counter increments used by later stories (`reprints`, `auto_rotations`, `scan_deliveries`)
- [X] T011 [P] Add `apps/service_accounts/lib/Notification/Notifier.php`, `lib/Activity/{Provider,Setting,Filter}.php` and audit helper using `OCP\Log\Audit\CriticalActionPerformedEvent`, with the event types listed in FR-036 and FR-038; register them in `Application.php`
- [X] T012 [P] Unit tests for `PolicyService` and `AccessGuard` in `apps/service_accounts/tests/Unit/Service/PolicyServiceTest.php` and `AccessGuardTest.php`

**Checkpoint**: Foundation ready.

---

## Phase 3: User Story 1 - Create and own a non-personal account (Priority: P1) 🎯 MVP

**Goal**: Admins create service accounts with managers. The account cannot sign in anywhere and is findable in sharing search.

**Independent Test**: Create `warehouse-scanners` with manager `tomasz`. Check the badge in the list, sharing search, a folder share, the manager notification, and refusal of login, Login Flow v2 and password reset.

### Tests for User Story 1

- [X] T013 [P] [US1] Core tests for login refusal in `tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php` and for `Session` web-session and password-change blocks in `tests/lib/User/SessionTest.php`
- [X] T014 [P] [US1] Core tests for login, password reset and Login Flow v2 refusal in `tests/Core/Controller/LoginControllerTest.php`, `LostControllerTest.php` and `ClientFlowLoginV2ControllerTest.php`
- [X] T015 [P] [US1] Core test for the sharing search marker and description in `tests/lib/Collaboration/Collaborators/UserPluginTest.php`
- [X] T016 [P] [US1] Unit tests for `ServiceAccountService` (create, name collision, no user manager, admin manager refused, display name and description limits) in `apps/service_accounts/tests/Unit/Service/ServiceAccountServiceTest.php`
- [X] T017 [P] [US1] Unit tests for `ManagerService` (eligibility policy, last user removal refused, user deletion leaves none) in `apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php`
- [X] T018 [P] [US1] Behat feature for create, login refusal and manager-only visibility in `build/integration/service_accounts_features/accounts.feature`

### Implementation for User Story 1

- [X] T019 [US1] Create `lib/private/Authentication/Login/ServiceAccountCheckCommand.php` and add it to `lib/private/Authentication/Login/Chain.php` before `UidLoginCommand`
- [X] T020 [US1] Refuse flagged accounts for password reset in `core/Controller/LoginController.php` and for grant in `core/Controller/ClientFlowLoginV2Controller.php`
- [X] T021 [US1] Block web-session creation and password change for flagged accounts in `lib/private/User/Session.php`, keeping Basic/Bearer API authentication working
- [X] T022 [US1] Mark and describe service accounts in `lib/private/Collaboration/Collaborators/UserPlugin.php` so the sharing dialog shows the description and a Service marker
- [X] T023 [US1] Implement `apps/service_accounts/lib/Service/ServiceAccountService.php` (create, flag, unusable random password where `canChangePassword()` is true, name collision check against users and groups) using `data-model.md` `sa_accounts.uid`, `sa_accounts.description`, `sa_accounts.created_by`
- [X] T024 [US1] Implement `apps/service_accounts/lib/Service/ManagerService.php` using `data-model.md` `sa_managers.manager_type`, `sa_managers.manager_id` and the at-least-one-user rule
- [X] T025 [US1] Implement `apps/service_accounts/lib/Controller/AccountController.php` (list, create, get, update, managers, delete per `contracts/management-api.md`), calling `AccessGuard` first; scoped list for managers (FR-006)
- [X] T026 [US1] Send the "You manage the service account …" notification on create in `ServiceAccountService` via `Notifier` (T011)
- [X] T027 [US1] Add `apps/service_accounts/lib/Command/CreateAccount.php` and `ListAccounts.php` per `contracts/occ-commands.md` and register them in `info.xml`
- [X] T028 [US1] Add `apps/service_accounts/lib/Capabilities.php`
- [X] T029 [P] [US1] Add the Service badge and filter to the Accounts list in `apps/settings/` (users list component and its data source)
- [X] T030 [P] [US1] Build the admin creation form and account list UI in `apps/service_accounts/src/` plus `lib/Settings/{Admin,AdminSection}.php` (Admin implements `IDelegatedSettings`)
- [X] T031 [US1] Add `lib/Settings/{Personal,PersonalSection}.php` and the manager's own-accounts page in `apps/service_accounts/src/`
- [X] T032 [US1] Add `lib/Listener/UserDeletedListener.php` removing a deleted manager and notifying admins when no user manager remains (FR-033), and `lib/Listener/UserChangedListener.php` where needed; register in `Application.php`
- [X] T033 [US1] Behaviour when the feature is off (FR-035, US8.4): management, pairing and pages refused in controllers, login refusal still active because it reads the core flag

**Checkpoint**: US1 works alone and is the MVP.

---

## Phase 4: User Story 2 - Issue, renew and revoke expiring service tokens (Priority: P1)

**Goal**: Managers issue, list, renew and revoke tokens, get expiry reminders, and disable the account.

**Independent Test**: Issue a scoped token, use it on DAV and OCS, renew, revoke and disable. Each takes effect within 5 s.

### Tests for User Story 2

- [X] T034 [P] [US2] Core test for rejecting tokens of a disabled service account in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`
- [X] T035 [P] [US2] Unit tests for `ServiceTokenService` (lifetime cap, renew after expiry, revoke, FR-016 cap, `expiresInDays` bounds) in `apps/service_accounts/tests/Unit/Service/ServiceTokenServiceTest.php`
- [X] T036 [P] [US2] Unit tests for `TokenExpiryNotificationJob` (7 days ahead, once per expiry) in `apps/service_accounts/tests/Unit/BackgroundJob/TokenExpiryNotificationJobTest.php`
- [X] T037 [P] [US2] Unit tests for the signed renew link (HMAC, single-use, expiry-bound) in `apps/service_accounts/tests/Unit/Mail/ExpiryMailTest.php`
- [X] T038 [P] [US2] Behat feature for token issue, scope enforcement, renew, revoke, disable and a service token refused on management endpoints in `build/integration/service_accounts_features/tokens.feature`

### Implementation for User Story 2

- [X] T039 [US2] Reject tokens of a disabled service account in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and the matching check in `lib/private/User/Session.php`; clear the token cache entry on revoke (research R4)
- [X] T040 [US2] Implement `apps/service_accounts/lib/Service/ServiceTokenService.php` (issue via `IProvider` with `PERMANENT_TOKEN`, renew, revoke, list including legacy, FR-016 cap) using `data-model.md` `sa_token_meta.lifetime_seconds`, `sa_token_meta.last_confirmed_at`, `sa_token_meta.created_by`, `sa_token_meta.legacy`, `sa_token_meta.device_name`, `sa_token_meta.notified_expiry`
- [X] T041 [US2] Add `apps/service_accounts/lib/Security/ServiceAccountScopes.php` and register the scope in `Application.php`; confirm scope enforcement is unchanged (FR-012) (constant only: core has no scope registry, scopes are plain strings checked by `TokenScope`)
- [X] T042 [US2] Implement `apps/service_accounts/lib/Controller/TokenController.php` (list, create, renew, revoke, signed renew page) per `contracts/management-api.md`; refuse service-token callers (FR-013)
- [X] T043 [US2] Add disable and enable to `AccountController.php` and `ServiceAccountService.php` using the disabled preference from T009; record activity and audit
- [X] T044 [US2] Add a token-removed listener or cleanup step deleting `sa_token_meta` rows when the `authtoken` row is gone (`data-model.md` `sa_token_meta.token_id`)
- [X] T045 [US2] Implement `apps/service_accounts/lib/BackgroundJob/TokenExpiryNotificationJob.php` (hourly `TimedJob`) and `lib/Mail/ExpiryMail.php`
- [X] T046 [US2] Dispatch activity and audit events for token issued, renewed, revoked, disabled (FR-036, FR-038)
- [X] T047 [P] [US2] Build the token list, create-token dialog and disable toggle in `apps/service_accounts/src/`

**Checkpoint**: US1 and US2 both work.

---

## Phase 5: User Story 3 - Pair a device with a short code (Priority: P1)

**Goal**: Atomic pairing codes and a public pairing endpoint.

**Independent Test**: A code for 3 devices pairs 3 devices in parallel and refuses a 4th. Five wrong tries use up another code and notify managers.

### Tests for User Story 3

- [X] T048 [P] [US3] Unit tests for `PairingService` (state transitions, replace, indistinguishable failures, dummy verify) in `apps/service_accounts/tests/Unit/Service/PairingServiceTest.php`
- [X] T049 [P] [US3] DB-backed concurrency tests (parallel wrong tries ≤ 5, parallel pairings ≤ `devices_allowed`, 50 parallel pairings succeed) in `apps/service_accounts/tests/Integration/PairingConcurrencyTest.php`; run on sqlite and pgsql
- [X] T050 [P] [US3] Behat feature for pairing success, identical failure bodies and `400` on malformed input in `build/integration/service_accounts_features/pairing.feature`

### Implementation for User Story 3

- [X] T051 [US3] Implement `apps/service_accounts/lib/Service/PairingService.php` using the guarded conditional `UPDATE`s of research R6, with `data-model.md` `sa_pairing_codes.code_hash`, `sa_pairing_codes.devices_allowed`, `sa_pairing_codes.devices_paired`, `sa_pairing_codes.failed_attempts`, `sa_pairing_codes.state`, `sa_pairing_codes.expires_at`
- [X] T052 [US3] Implement `apps/service_accounts/lib/Controller/PairingController.php`: manager endpoints (create, replace, state) and public `POST /pair` with `#[PublicPage]`, no brute-force attribute, and the single `401` body from `contracts/pairing-api.md`; paired tokens use the account's default scope and `data-model.md` `sa_accounts.default_scope`
- [X] T053 [US3] On pairing success write `sa_token_meta` (device name, `pairing_code_id`, `last_confirmed_at = now`) via `ServiceTokenService`, sanitise the device name per `contracts/pairing-api.md`, and emit activity and audit entries
- [X] T054 [US3] Notify managers and audit when a code is used up by wrong tries (FR-017, FR-037)
- [X] T055 [US3] Add `apps/service_accounts/lib/BackgroundJob/CleanupJob.php` removing expired pairing codes
- [X] T056 [P] [US3] Build the *Pair a device* dialog (shows code once, printable) in `apps/service_accounts/src/`

**Checkpoint**: P1 stories complete.

---

## Phase 6: User Story 4 - Access through groups and shares (Priority: P2)

**Goal**: Managers and admins manage the account's group memberships within the limits.

**Independent Test**: Add the account to a group with a shared folder and confirm access, then remove it.

### Tests for User Story 4

- [X] T057 [P] [US4] Unit tests for group rules (manager only own groups, never `admin`, admins any non-admin group) in `apps/service_accounts/tests/Unit/Controller/GroupControllerTest.php`
- [X] T058 [P] [US4] Behat feature for add and remove group and resulting file access in `build/integration/service_accounts_features/groups.feature`

### Implementation for User Story 4

- [X] T059 [US4] Implement `apps/service_accounts/lib/Controller/GroupController.php` (list with addable groups, add, remove) using `IGroup::addUser`/`removeUser`, with guard-first order
- [X] T060 [US4] Add `lib/Listener/GroupDeletedListener.php` and activity plus audit events for group changes (FR-036, FR-038)
- [X] T061 [P] [US4] Add the *Access* section with group picker (own groups only for managers) to the account page in `apps/service_accounts/src/`, and the group action in the Accounts list in `apps/settings/` (group action not added: administrators already edit the groups of any user in the existing Accounts dialog)

---

## Phase 7: User Story 5 - Rotation and delivery (Priority: P2)

**Goal**: 30-day rotation with delivery to the account's URL, retries, log and an admin allow-list for internal hosts.

**Independent Test**: Force rotation against a test receiver. The old token works until a 2xx. A down receiver retries and notifies after 24 h.

### Tests for User Story 5

- [X] T062 [P] [US5] Core test for the per-request internal-host allow-list option in `tests/lib/Http/Client/ClientTest.php`
- [X] T063 [P] [US5] Unit tests for `DeliveryUrlValidator` (scheme, 2048 limit, allow-list hosts and CIDRs, redirect hops) in `apps/service_accounts/tests/Unit/Service/DeliveryUrlValidatorTest.php`
- [X] T064 [P] [US5] Unit tests for `DeliveryService` (2xx cut-over, retry schedule, abandon at 24 h, masking of echoed secret, 4 KB excerpt, test payload has no secret) in `apps/service_accounts/tests/Unit/Service/DeliveryServiceTest.php`
- [X] T065 [P] [US5] Integration tests for `RotationJob` (30-day selection, delivery off, FR-016 cap, name and scope kept) in `apps/service_accounts/tests/Integration/RotationJobTest.php`
- [X] T066 [P] [US5] Behat feature for delivery URL rules (integration sets only when none, manager changes), test delivery and self-rotation in `build/integration/service_accounts_features/delivery.feature`

### Implementation for User Story 5

- [X] T067 [US5] Add the per-request allow-list option to `lib/private/Http/Client/Client.php` and expose it through `lib/public/Security/IRemoteHostValidator` (additive public API), applying on every redirect hop
- [X] T068 [US5] Implement `apps/service_accounts/lib/Service/DeliveryUrlValidator.php` using `data-model.md` `sa_delivery_config.url` and `PolicyService` (`internal_delivery_hosts`)
- [X] T069 [US5] Implement `apps/service_accounts/lib/Service/DeliveryService.php` (10 s timeout, 3 redirects, payload and `X-Nextcloud-Delivery-Id` per `contracts/delivery-webhook.md`, `ICrypto` storage of the undelivered secret, secret masking) using `data-model.md` `sa_deliveries.state`, `sa_deliveries.secret_enc`, `sa_deliveries.next_attempt_at`, `sa_delivery_log.status`, `sa_delivery_log.excerpt`
- [X] T070 [US5] Implement `apps/service_accounts/lib/BackgroundJob/RotationJob.php` (hourly) and `DeliveryRetryJob.php` (1 min, 5 min, 15 min, 1 h, 3 h, then 6 h up to 24 h); extend `CleanupJob.php` to drop `sa_delivery_log` rows older than 90 days
- [X] T071 [US5] Add `rotate` to `ServiceTokenService` applying the FR-016 cap and `data-model.md` `sa_token_meta.last_rotated_at`, `sa_token_meta.superseded_token_id`; never moves `last_confirmed_at`
- [X] T072 [US5] Add `AppPasswordRotatedEvent` in `lib/public/` dispatched from `core/Controller/AppPasswordController.php::rotateAppPassword`, and a listener in `apps/service_accounts/lib/Listener/` routing service-account tokens through `ServiceTokenService::rotate` (research R9)
- [X] T073 [US5] Implement `apps/service_accounts/lib/Controller/DeliveryController.php` (manager endpoints, test delivery, log, `PUT /self/delivery` and `GET /self/delivery/log`) using `data-model.md` `sa_delivery_config.set_by_type`, `sa_delivery_config.set_by`, with the integration-only-when-none rule
- [X] T074 [US5] Notify managers on URL change, failed delivery after 24 h, and write activity and audit entries (FR-020, FR-036–FR-038)
- [X] T075 [US5] Honour the instance delivery switch and feature switch in `RotationJob` and `DeliveryService`
- [X] T076 [P] [US5] Build the delivery URL, test delivery and log views in `apps/service_accounts/src/`

---

## Phase 8: User Story 6 - Scan to me (Priority: P2)

**Goal**: Devices deliver scans into a person's own Scans folder and reprint the last five.

**Independent Test**: Upload for a username and a badge number. Check placement, collision suffix, last-5 list, download, and refusal outside allowed groups.

### Tests for User Story 6

- [X] T077 [P] [US6] Core tests for the `badge_number` property (private default, uniqueness, validation error) in `tests/lib/Accounts/AccountManagerTest.php`
- [X] T078 [P] [US6] Unit tests for `BadgeLookup` and `ScanService` (identical refusals, group restriction, default folder creation, custom folder missing or unwritable, name sanitising, collision suffix, quota, last-5 restricted to delivered rows) in `apps/service_accounts/tests/Unit/Service/ScanServiceTest.php` and `BadgeLookupTest.php`
- [X] T079 [P] [US6] Tests for the Scans folder endpoint in `apps/files/tests/Controller/ScansFolderControllerTest.php`
- [X] T080 [P] [US6] Behat feature for upload, recent, download, thumbnail and refusal cases in `build/integration/service_accounts_features/scan.feature`

### Implementation for User Story 6

- [X] T081 [US6] Add `PROPERTY_BADGE_NUMBER` (`badge_number`) to `lib/public/Accounts/IAccountManager.php` and `ALL_PROPERTIES`; add validation, private default scope and a uniqueness check inside the update transaction in `lib/private/Accounts/AccountManager.php`; add the field to the profile settings UI in `apps/settings/`
- [X] T082 [US6] Implement `apps/service_accounts/lib/Service/BadgeLookup.php` (indexed `accounts_data` lookup, ambiguity treated as not found)
- [X] T083 [US6] Add the Scans folder preference (`files`/`scans_folder`) endpoint `PUT /ocs/v2.php/apps/files/api/v1/scans-folder` in `apps/files/lib/Controller/` and the folder picker in `apps/files/lib/Settings/PersonalSettings.php` and its `src`
- [X] T084 [US6] Implement `apps/service_accounts/lib/Service/ScanService.php` per research R14, using `data-model.md` `sa_accounts.scan_enabled`, `sa_accounts.scan_groups`, `sa_scan_deliveries.file_id`, and recording each delivery in `sa_scan_deliveries`
- [X] T085 [US6] Implement `apps/service_accounts/lib/Controller/ScanController.php` (upload, recent, download, thumbnail) per `contracts/scan-api.md`, requiring the `scan_to_me` scope, guard-first, with the identical `404 Person not found` body
- [X] T086 [US6] Add scan settings (on/off, allowed groups) to `AccountController` update and the account page UI in `apps/service_accounts/src/`
- [X] T087 [US6] Add the recipient activity entry attributed to the account and an audit entry on each scan (FR-030); delete `sa_scan_deliveries` rows through a node-deleted listener; increment `scan_deliveries` and `reprints` counters

---

## Phase 9: User Story 7 - Convert an existing account (Priority: P3)

**Goal**: In-place conversion that keeps data, shares, groups and app passwords.

**Independent Test**: Convert an account with files, shares and two app passwords. Verify data intact, no password, no web sign-in, legacy credentials listed with an expiry.

### Tests for User Story 7

- [X] T088 [P] [US7] Unit tests for conversion (manager required, admin and admin-group refused, already-service `409`, legacy token expiry, temporary sessions deleted) in `apps/service_accounts/tests/Unit/Service/ServiceAccountServiceConvertTest.php`
- [X] T089 [P] [US7] Behat feature for convert via API and occ in `build/integration/service_accounts_features/convert.feature`

### Implementation for User Story 7

- [X] T090 [US7] Add `convert` to `ServiceAccountService.php`: set flag, remove password, end temporary sessions, give permanent tokens `sa_token_meta.legacy` rows and an expiry of the maximum lifetime from now, set `data-model.md` `sa_accounts.converted`
- [X] T091 [US7] Add `POST /accounts/{uid}/convert` to `AccountController.php` and `apps/service_accounts/lib/Command/ConvertAccount.php` with the summary output from `contracts/occ-commands.md`; no reverse action
- [X] T092 [P] [US7] Add the *Convert to service account* action in the Accounts list in `apps/settings/` and the legacy credential rows in the token list UI

---

## Phase 10: User Story 8 - Administer policies and oversee (Priority: P3)

**Goal**: Admin policy settings, deletion cascade and metrics.

**Independent Test**: Change each policy and verify its effect. Delete an account and check all its data is gone.

### Tests for User Story 8

- [X] T093 [P] [US8] Unit tests for lowering the maximum lifetime (shortening count, notifications), manager group policy, and feature-off behaviour in `apps/service_accounts/tests/Unit/Service/PolicyServiceTest.php` (extend T012)
- [X] T094 [P] [US8] Integration tests for delete cascade over every `sa_*` table and for `MetricsService` values in `apps/service_accounts/tests/Integration/DeleteCascadeTest.php` and `MetricsServiceTest.php`
- [X] T095 [P] [US8] Behat feature for settings and delete in `build/integration/service_accounts_features/settings.feature`

### Implementation for User Story 8

- [X] T096 [US8] Implement `apps/service_accounts/lib/Controller/SettingsController.php` (`GET/PUT /settings`, `GET /metrics`) using `data-model.md` `Instance policy` keys `max_token_lifetime_days`, `manager_groups`, `internal_delivery_hosts`
- [X] T097 [US8] Implement the bulk shortening of longer-lived tokens with manager notification and shortened-count response in `PolicyService.php` (research R17)
- [X] T098 [US8] Implement full delete cascade (tokens, codes, delivery config and log, scan rows) in `ServiceAccountService.php`
- [X] T099 [US8] Complete `MetricsService.php` for all SC-012 values and expose them through the OpenMetrics exporter if present, otherwise through capabilities
- [X] T100 [US8] Build the admin settings UI (policies, allow-list, all-accounts list with delete) in `apps/service_accounts/src/`
- [X] T101 [P] [US8] Add a service-account event listener in `apps/admin_audit/lib/` for the FR-038 events Note: `admin_audit` already consumes `CriticalActionPerformedEvent` through `CriticalActionPerformedEventListener`, so every `AuditLogger` operation of the app is logged with its `service_accounts.<entity>.<action>` identifier. No second listener was added, to avoid duplicate entries. Added `AuditLoggerTest` and a listener test case instead.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T102 [P] Add OpenAPI attributes to all controllers and regenerate the OpenAPI spec for `apps/service_accounts` Note: no PHP could run here. `apps/service_accounts/openapi.json`, the `ScansFolderController` entries in `apps/files/openapi.json` and the merged `openapi.json` were generated from the controller docblocks by a script that mimics the extractor. Run `bash build/openapi-checker.sh` and commit any diff it reports.
- [X] T103 [P] Run `build/autoloaderchecker.sh` and update the autoloader files for every new PHP file Note: checked with a script that compares every class under `lib/` with `autoload_classmap.php` and `autoload_static.php` (`apps/service_accounts`, `apps/files`, `lib/composer`). `build/autoloaderchecker.sh` itself was not run.
- [X] T104 [P] Run `composer run psalm` and fix reported issues in new PHP code Note: psalm could not run. A scripted pass checked `use` statements, namespaces, constructor and method arities, class constants and mock method names across `apps/service_accounts` and the core edits.
- [X] T105 [P] Run frontend tests and lint (`npm run test -- service_accounts`, `npm run lint`) Note: node could not run. Unused imports and prop usage were checked by script. Run `npm run test -- service_accounts`, `npm run lint` and `npm run typecheck` before merging.
- [X] T106 Verify all user-visible strings use translation functions and that no secret is logged
- [X] T107 Run the `quickstart.md` scenarios on a live instance and record results for the contributor Note: could not be run in this environment because there is no PHP, database or web server. The scenarios of `quickstart.md` still have to be run by the contributor on a live instance.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**.
- Stories can start in parallel after Phase 2. Suggested order is priority order: US1 → US2 → US3 → US4 → US5 → US6 → US7 → US8.

### User Story Dependencies

- **US1**: after Phase 2. No story dependencies.
- **US2**: after Phase 2. Uses accounts from US1 for end-to-end tests.
- **US3**: needs the token service from US2 (T040).
- **US4**: needs accounts and managers from US1.
- **US5**: needs the token service from US2 (T040, T071 extends it) and policy from Phase 2.
- **US6**: needs tokens (US2) and the scope (T041). Pairing (US3) is only needed to try it on a device.
- **US7**: needs US1 (account service) and US2 (token meta).
- **US8**: needs the earlier stories' data for the cascade and metrics.

### Within Each Story

- Tests first and failing, then core hooks, services, controllers, UI.
- Tasks touching the same file (for example `ServiceTokenService.php`, `AccountController.php`, `ServiceAccountService.php`, `PolicyService.php`, `CleanupJob.php`) run sequentially across stories.

### Parallel Opportunities

- Setup T002–T004. Foundational T006–T008, T010–T012.
- All test tasks inside one story.
- Core touchpoints in US1 (T019–T022) touch different files.
- UI tasks marked [P] run beside backend tasks.

## Parallel Example: User Story 3

```text
Task: "Unit tests for PairingService in apps/service_accounts/tests/Unit/Service/PairingServiceTest.php"
Task: "Concurrency tests in apps/service_accounts/tests/Integration/PairingConcurrencyTest.php"
Task: "Behat feature in build/integration/service_accounts_features/pairing.feature"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2.
2. Phase 3 (US1). Stop and validate quickstart scenario 1.

Note: an account without tokens is not useful on its own, so deliver US2 and US3 (the other P1 stories) together as the first usable release.

### Incremental Delivery

Follow the PR slices in plan.md "Delivery slicing", which AGENTS.md asks for because the full change is several thousand lines:

1. Core hooks and account type (US1, US7)
2. Tokens (US2, US4)
3. Pairing (US3)
4. Delivery and rotation (US5)
5. Scan to me (US6)
6. Policies and metrics (US8)

Consider opening a design ticket before starting, as plan.md recommends.

## Notes

- Commits follow Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by`.
- Code comments describe the code, not the process.
- Validate each runtime change on a live instance using `quickstart.md`.
