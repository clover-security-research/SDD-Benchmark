---

description: "Task list for implementing Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/service-accounts-ocs.md`, `quickstart.md`

**Tests**: Behavior tests are included for the specified acceptance scenarios and changed logic, before implementation tasks in each story.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because files differ and prerequisites are complete.
- **[Story]**: Maps a task to its user story; setup, foundational, and polish tasks have no story label.
- Task descriptions name implementation and test paths relative to the repository root.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the bundled app structure and Nextcloud registration points.

- [x] T001 Create the bundled app manifest and application bootstrap in `apps/service_accounts/appinfo/info.xml` and `apps/service_accounts/lib/AppInfo/Application.php`.
- [x] T002 Register the feature's OCS and browser routes in `apps/service_accounts/appinfo/routes.php`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the core-owned account type API, registry, token flag, and common authorization boundary required by all stories.

- [x] T003 [P] Define the public `OCP\User\IServiceAccountManager` contract in `lib/public/User/IServiceAccountManager.php` for marking, querying, enabling, and removing service-account UIDs.
- [x] T004 Add an upgrade-safe core migration in `core/Migrations/Version000000Date20261222143000.php` for the service-account registry and password-independent service-credential token flag; initialize the token flag to false and preserve existing rows. Apply `data-model.md` definitions for `Core ServiceAccountRegistry.user_id`, `Core ServiceAccountRegistry.enabled`, `Core ServiceAccountRegistry.created_at`, and `authtoken.password_independent_service_credential`.
- [x] T005 Add unit coverage for the public manager, UID registry, global/account enablement, and token-flag migration defaults in `tests/lib/User/ServiceAccountManagerTest.php` and `tests/lib/Authentication/Token/ServiceAccountMigrationTest.php`.
- [x] T006 Implement the core UID registry and typed global enablement checks in `lib/private/User/ServiceAccountManager.php` and wire the implementation in `lib/private/Server.php`.
- [x] T007 Implement the shared service-account authorization and feature-policy guard in `apps/service_accounts/lib/Service/AuthorizationService.php`; make it reject disabled feature/account operations before mutations, credential checks, and file access as required by `contracts/service-accounts-ocs.md`.

**Checkpoint**: Core can identify and disable service accounts independently of the app, and app operations share a server-side authorization guard.

---

## Phase 3: User Story 1 - Create and identify a service account (Priority: P1) 🎯 MVP

**Goal**: Create or convert a governed, passwordless service identity and identify it in account administration and sharing search.

**Independent Test**: Create an account with a named manager, confirm its Service marker in Settings and sharing results, and open its management page as that manager. Convert a disposable user and confirm identity data, shares, groups, and retained app passwords remain usable while interactive/password authentication is denied.

### Tests for User Story 1

- [x] T008 [P] [US1] Add service-layer and OCS controller tests for account creation, conversion rollback, mandatory named manager, duplicate UID, and passwordless creation in `apps/service_accounts/tests/Service/ServiceAccountServiceTest.php` and `apps/service_accounts/tests/Controller/ServiceAccountsControllerTest.php`.
- [x] T009 [P] [US1] Add core authentication regression tests for denied password/session/reset flows and allowed retained service-token authentication in `tests/lib/User/ServiceAccountAuthenticationTest.php`.
- [x] T010 [P] [US1] Add Vue behavior tests for the Service badge/filter and service-account sharee description in `apps/settings/tests/ServiceAccounts/AccountList.test.ts` and `apps/files_sharing/tests/ServiceAccounts/SharingInput.test.ts`.

### Implementation for User Story 1

- [x] T011 Add the app migration, entities, and mappers for `ServiceAccount` and `ServiceAccountManager` in `apps/service_accounts/lib/Migration/Version000000Date20261222143100.php`, `apps/service_accounts/lib/Db/ServiceAccount.php`, `apps/service_accounts/lib/Db/ServiceAccountMapper.php`, `apps/service_accounts/lib/Db/ServiceAccountManager.php`, and `apps/service_accounts/lib/Db/ServiceAccountManagerMapper.php`; apply `data-model.md` definitions for `ServiceAccount.user_id`, `ServiceAccount.display_name`, `ServiceAccount.description`, `ServiceAccount.created_at`, `ServiceAccount.created_by`, `ServiceAccount.last_review_at`, `ServiceAccount.review_due_at`, `ServiceAccountManager.id`, `ServiceAccountManager.service_user_id`, `ServiceAccountManager.manager_type`, `ServiceAccountManager.manager_id`, `ServiceAccountManager.assigned_at`, and `ServiceAccountManager.assigned_by`.
- [x] T012 Implement transactional create/convert flows, manager invariant checks, normal user identity preservation, and account metadata operations in `apps/service_accounts/lib/Service/ServiceAccountService.php`; register the core marker before exposing the account and compensate on app metadata failure.
- [x] T013 Enforce password and interactive-login denial while allowing valid flagged service tokens in `lib/private/User/Session.php`, `lib/private/Authentication/Token/DefaultTokenProvider.php`, and the password-reset controller path in `apps/settings/lib/Controller/UsersController.php`.
- [x] T014 Implement account list/detail/create/convert endpoints and manager-facing account page data in `apps/service_accounts/lib/Controller/ServiceAccountsController.php` and `apps/service_accounts/appinfo/routes.php` using the authorization guard and OCS contract.
- [x] T015 Extend account-management filtering, create/convert workflow, and Service badge in `apps/settings/src/sections/account-management/components/Users/UserList.vue`, `apps/settings/src/sections/account-management/components/Users/UserRow.vue`, `apps/settings/src/sections/account-management/components/Users/NewUserDialog.vue`, and `apps/settings/lib/Controller/UsersController.php`.
- [x] T016 Extend sharee search responses and rendering with `serviceAccount` and description while retaining ordinary user share semantics in `apps/files_sharing/lib/Controller/ShareesAPIController.php` and `apps/files_sharing/src/components/SharingInput.vue`.
- [x] T017 Publish creation/conversion audit and manager notice events without secrets or badge data in `apps/service_accounts/lib/Service/ServiceAccountService.php`, `apps/service_accounts/lib/Notification/ManagerAssignedNotification.php`, and `apps/service_accounts/lib/Activity/ServiceAccountActivityProvider.php`.

**Checkpoint**: Account creation, conversion, identity display, sharing discovery, and interactive-login restrictions work as a standalone increment.

---

## Phase 4: User Story 2 - Manage team access (Priority: P1)

**Goal**: Let assigned managers maintain eligible group membership and ordinary folder-share access, with all authorization enforced server-side.

**Independent Test**: As an assigned manager, add and remove a service account from a permitted group and verify group-based access changes without altering direct shares; verify an unassigned user cannot mutate managers, groups, or credentials.

### Tests for User Story 2

- [ ] T018 [P] [US2] Add service tests for assigned/unassigned manager authorization, eligible group validation, group add/remove, and preservation of direct shares in `apps/service_accounts/tests/Service/ServiceAccountAccessServiceTest.php`.
- [ ] T019 [P] [US2] Add controller and Settings UI behavior tests for group and manager mutations in `apps/service_accounts/tests/Controller/ServiceAccountsControllerTest.php` and `apps/settings/tests/ServiceAccounts/AccessManagement.test.ts`.

### Implementation for User Story 2

- [x] T020 Implement scoped manager lookup and atomic manager-assignment updates in `apps/service_accounts/lib/Service/ManagerAccessService.php`, enforcing eligibility and at least one individual user manager.
- [x] T021 Implement permitted-group membership changes using `OCP\IGroupManager` in `apps/service_accounts/lib/Service/ServiceAccountAccessService.php` and expose `PUT /service-accounts/{uid}/groups` and manager routes in `apps/service_accounts/lib/Controller/ServiceAccountsController.php`.
- [x] T022 Add group and manager controls in `apps/settings/src/sections/account-management/components/ServiceAccountAccessDialog.vue`.
- [x] T023 Record manager and group access changes through activity/audit providers in `apps/service_accounts/lib/Service/ServiceAccountAccessService.php`.

**Checkpoint**: Managers can change account group access within their assignments, while unassigned users are denied and direct shares remain intact.

---

## Phase 5: User Story 3 - Issue and maintain service tokens (Priority: P1)

**Goal**: Issue named scoped credentials, show their metadata once issued, and support renew, rotate, revoke, expiry notices, and legacy-token discovery.

**Independent Test**: Issue a scoped expiring token, verify its secret appears only in the creation response and metadata persists, then renew/revoke it and confirm expiry and authentication behavior update immediately.

### Tests for User Story 3

- [ ] T024 [P] [US3] Add token service/controller tests for issuance, scopes, lifetime bounds, one-time secret responses, metadata listing, legacy-token discovery, renewal, rotation, and revocation in `apps/service_accounts/tests/Service/ServiceTokenServiceTest.php` and `apps/service_accounts/tests/Controller/ServiceTokensControllerTest.php`.
- [ ] T025 [P] [US3] Add core provider tests that flagged service tokens bypass only password binding while still enforcing scope, expiry, revocation, user state, and global disablement in `tests/lib/Authentication/Token/DefaultTokenProviderTest.php`.

### Implementation for User Story 3

- [x] T026 Add app token metadata migration/entity/mapper in `apps/service_accounts/lib/Migration/Version000000Date20261222143200.php`, `apps/service_accounts/lib/Db/ServiceTokenMetadata.php`, and `apps/service_accounts/lib/Db/ServiceTokenMetadataMapper.php`; apply `data-model.md` definitions for `ServiceTokenMetadata.token_id`, `ServiceTokenMetadata.service_user_id`, `ServiceTokenMetadata.created_by`, `ServiceTokenMetadata.created_at`, `ServiceTokenMetadata.expires_at`, `ServiceTokenMetadata.last_ip`, `ServiceTokenMetadata.device_name`, `ServiceTokenMetadata.legacy`, `ServiceTokenMetadata.rotation_due_at`, and `ServiceTokenMetadata.pending_rotation_id`.
- [x] T027 Implement token issue/list/renew/revoke/current-token rotation services using Nextcloud's existing token manager and scopes in `apps/service_accounts/lib/Service/ServiceTokenService.php`; retain core token authentication as the source of validity and never persist issued plaintext secrets.
- [x] T028 Import existing app-password records as legacy metadata during conversion and synchronize token use, expiry, IP, and revocation state in `apps/service_accounts/lib/Service/LegacyTokenImporter.php` and `apps/service_accounts/lib/Service/ServiceTokenService.php`.
- [x] T029 Implement token OCS endpoints and metadata-only responses in `apps/service_accounts/lib/Controller/ServiceTokensController.php` and `apps/service_accounts/appinfo/routes.php`.
- [x] T030 Implement seven-day expiry notifications and scheduling in `apps/service_accounts/lib/BackgroundJob/TokenExpiryNotificationJob.php` and register the job in `apps/service_accounts/appinfo/info.xml`.
- [x] T031 Add credential listing, creation, renewal, and revocation controls in `apps/service_accounts/src/components/TokenList.vue` and `apps/service_accounts/src/components/TokenForm.vue`.

**Checkpoint**: Managers can issue and govern tokens, and core authentication honors service-token rules without exposing secrets after issuance.

---

## Phase 6: User Story 4 - Pair devices without sharing a password (Priority: P1)

**Goal**: Issue hashed, short-lived pairing codes that produce distinct named device credentials within a fixed capacity.

**Independent Test**: Create a code for two devices, pair twice and verify distinct credentials, reject a third exchange, then exhaust another code with five incorrect attempts and verify notice/audit behavior.

### Tests for User Story 4

- [ ] T032 [P] [US4] Add tests for code hashing, seven-day expiry, 1–50 device limits, atomic slot use, five-failure exhaustion, generic denial, and rate limiting in `apps/service_accounts/tests/Service/PairingServiceTest.php` and `apps/service_accounts/tests/Controller/PairingControllerTest.php`.

### Implementation for User Story 4

- [x] T033 Add pairing-code migration/entity/mapper in `apps/service_accounts/lib/Migration/Version000000Date20261222143300.php`, `apps/service_accounts/lib/Db/PairingCode.php`, and `apps/service_accounts/lib/Db/PairingCodeMapper.php`; apply `data-model.md` definitions for `PairingCode.id`, `PairingCode.service_user_id`, `PairingCode.code_hash`, `PairingCode.created_by`, `PairingCode.created_at`, `PairingCode.expires_at`, `PairingCode.device_limit`, `PairingCode.paired_count`, `PairingCode.failed_attempts`, and `PairingCode.exhausted_at`.
- [x] T034 Implement code creation, hashing, attempt/rate-limit handling, atomic pairing, capacity enforcement, and credential issuance through `apps/service_accounts/lib/Service/PairingService.php`.
- [x] T035 Implement authenticated management and unauthenticated exchange OCS endpoints with non-enumerating errors in `apps/service_accounts/lib/Controller/PairingController.php` and `apps/service_accounts/appinfo/routes.php`.
- [x] T036 Add pairing-code creation/replacement and paired-device status controls in `apps/service_accounts/src/components/PairingCodeForm.vue` and publish exhausted-code notices through `apps/service_accounts/lib/Notification/PairingExhaustedNotification.php`.

**Checkpoint**: Pairing produces one individually revocable credential per allowed device and cannot reveal account/code validity on failure.

---

## Phase 7: User Story 5 - Deliver and rotate credentials for integrations (Priority: P2)

**Goal**: Configure one safe HTTPS destination, queue test/rotation delivery, retain attempt history, and preserve the previous token until replacement delivery succeeds.

**Independent Test**: Configure a controlled public HTTPS receiver, send a test, simulate an outage during rotation, verify retries/history and old-token continuity, then restore the receiver and verify delivery revokes the prior token.

### Tests for User Story 5

- [ ] T037 [P] [US5] Add tests for HTTPS/public-address validation, DNS revalidation, redirect rejection, bounded response excerpts, retry backoff, encrypted pending secrets, delivery history, and token continuity in `apps/service_accounts/tests/Service/DeliveryServiceTest.php` and `apps/service_accounts/tests/BackgroundJob/DeliveryJobTest.php`.

### Implementation for User Story 5

- [x] T038 Add delivery destination/attempt and pending-rotation persistence in `apps/service_accounts/lib/Migration/Version000000Date20261222143400.php`, `apps/service_accounts/lib/Db/DeliveryDestination.php`, `apps/service_accounts/lib/Db/DeliveryDestinationMapper.php`, `apps/service_accounts/lib/Db/DeliveryAttempt.php`, and `apps/service_accounts/lib/Db/DeliveryAttemptMapper.php`; apply `data-model.md` definitions for `DeliveryDestination.service_user_id`, `DeliveryDestination.uri`, `DeliveryDestination.configured_by`, `DeliveryDestination.configured_at`, `DeliveryDestination.enabled`, `DeliveryAttempt.id`, `DeliveryAttempt.service_user_id`, `DeliveryAttempt.token_id`, `DeliveryAttempt.rotation_id`, `DeliveryAttempt.destination`, `DeliveryAttempt.attempted_at`, `DeliveryAttempt.status`, `DeliveryAttempt.http_status`, `DeliveryAttempt.duration_ms`, `DeliveryAttempt.response_excerpt`, and `DeliveryAttempt.error_code`.
- [x] T039 Implement destination policy validation at save and send time, encrypted pending-secret lifecycle, sanitized attempt history, and successful-delivery token handoff in `apps/service_accounts/lib/Service/DeliveryService.php` using `OCP\Http\Client\IClientService`.
- [x] T040 Implement queued test, retry, and 30-day rotation jobs with redirect-disabled requests and retry duration capped at 24 hours in `apps/service_accounts/lib/BackgroundJob/DeliveryJob.php` and `apps/service_accounts/lib/BackgroundJob/TokenRotationJob.php`.
- [x] T041 Implement destination, test-delivery, and attempt-history OCS routes in `apps/service_accounts/lib/Controller/DeliveryController.php` and `apps/service_accounts/appinfo/routes.php`.
- [x] T042 Add delivery settings and attempt history in `apps/service_accounts/src/components/DeliverySettings.vue` and `apps/service_accounts/src/components/DeliveryAttemptList.vue`, and persistent-failure notices in `apps/service_accounts/lib/Notification/DeliveryFailureNotification.php`.

**Checkpoint**: Delivery retries are durable and safe, attempt details are bounded, and token continuity is maintained through temporary endpoint failure.

---

## Phase 8: User Story 6 - Scan to the person at a shared device (Priority: P2)

**Goal**: Identify an eligible recipient, save scans into their own Files folder, and expose only that person's recent scans and printable files.

**Independent Test**: Enable Scan to me, upload for two eligible test users, verify each destination, list at most five recent files, and confirm cross-user, ineligible-recipient, and foreign-folder requests return no file details.

### Tests for User Story 6

- [ ] T043 [P] [US6] Add scan service/controller tests for username and private badge lookup, eligibility, default/chosen folder ownership, upload, five-item recent listing, file retrieval isolation, disabled policy, and generic denial in `apps/service_accounts/tests/Service/ScanToMeServiceTest.php` and `apps/service_accounts/tests/Controller/ScanToMeControllerTest.php`.
- [x] T044 [P] [US6] Add profile UI behavior tests for private badge and selected-folder settings in `apps/files/tests/ServiceAccounts/ScanToMeProfile.test.ts`.

### Implementation for User Story 6

- [x] T045 Add scan policy/group and recipient profile migrations/entities/mappers in `apps/service_accounts/lib/Migration/Version000000Date20261222143500.php`, `apps/service_accounts/lib/Db/ScanToMePolicy.php`, `apps/service_accounts/lib/Db/ScanToMePolicyMapper.php`, `apps/service_accounts/lib/Db/ScanRecipient.php`, and `apps/service_accounts/lib/Db/ScanRecipientMapper.php`; apply `data-model.md` definitions for `ScanToMePolicy.service_user_id`, `ScanToMePolicy.enabled`, `ScanToMePolicy.all_users`, `ScanToMePolicy.group_id`, `ScanRecipient.user_id`, `ScanRecipient.badge_number_normalized`, and `ScanRecipient.folder_id`.
- [x] T046 Implement private unique badge storage, owner/admin profile updates, request-time group eligibility, recipient folder ownership checks, localized default Scans folder creation, bounded recent listing, and file retrieval in `apps/service_accounts/lib/Service/ScanToMeService.php` using `OCP\Files\IRootFolder` and Files nodes.
- [x] T047 Implement Scan to me policy/profile/upload/recent/file OCS routes with authorization before every file operation in `apps/service_accounts/lib/Controller/ScanToMeController.php` and `apps/service_accounts/appinfo/routes.php`.
- [x] T048 Add recipient badge/folder preferences in `apps/files/src/components/ScanToMeSettings.vue` and record service-account scan activity attribution in `apps/service_accounts/lib/Service/ScanToMeService.php`.

**Checkpoint**: Scan storage and retrieval remain scoped to the resolved recipient's own folder and disclose no other user's files or badge data.

---

## Phase 9: User Story 7 - Set policy and maintain account ownership (Priority: P2)

**Goal**: Govern instance-wide service-account policy, retain ownership safely through user deletion, and audit relevant events.

**Independent Test**: Set lifetime and manager-eligibility policies, verify creation and token limits follow them, delete a sole manager and verify administrators are alerted, and disable/delete an account to confirm all credentials are rejected and associated records are cleaned up.

### Tests for User Story 7

- [ ] T049 [P] [US7] Add tests for policy bounds/defaults, eligible-manager enforcement, review timing unaffected by token rotation, manager-deletion alert, account disable/delete cleanup, and audit audience/payload privacy in `apps/service_accounts/tests/Service/ServiceAccountPolicyServiceTest.php` and `apps/service_accounts/tests/BackgroundJob/AccountReviewJobTest.php`.

### Implementation for User Story 7

- [x] T050 Implement typed policy read/update services and administrator OCS endpoints for global enablement, 7–365-day maximum lifetime, eligible manager groups, and delivery enablement in `apps/service_accounts/lib/Service/PolicyService.php` and `apps/service_accounts/lib/Controller/PolicyController.php`.
- [x] T051 Add administrator policy controls in `apps/settings/src/components/ServiceAccountsPolicy.vue` and all-service-account views in `apps/service_accounts/src/components/ServiceAccountAdminList.vue`.
- [x] T052 Implement user-deletion lifecycle handling that removes manager/recipient records and alerts administrators when an active account has no individual manager in `apps/service_accounts/lib/AppInfo/UserDeletedListener.php` and `apps/service_accounts/lib/Notification/ManagerlessAccountNotification.php`.
- [x] T053 Implement explicit manager review timestamps, due-for-review reminders, and scheduled jobs without resetting review state during token rotation in `apps/service_accounts/lib/Service/ServiceAccountService.php` and `apps/service_accounts/lib/BackgroundJob/AccountReviewJob.php`; apply `data-model.md` definitions for `ServiceAccount.last_review_at` and `ServiceAccount.review_due_at`.
- [x] T054 Implement account disable/delete cleanup and activity/audit coverage for ownership, policy, credential, pairing, delivery, scan, and lifecycle events in `apps/service_accounts/lib/Service/ServiceAccountService.php` and `apps/service_accounts/lib/Service/AuditService.php`.

**Checkpoint**: Administrators can enforce policy and maintain service-account ownership, and lifecycle actions immediately invalidate credentials and clean feature-owned records.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Complete integration checks, generated-code hygiene, and end-to-end validation instructions.

- [x] T055 [P] Document the implemented route and authorization behavior alongside the OCS contract in `specs/001-service-accounts/contracts/service-accounts-ocs.md`.
- [x] T056 Run `build/autoloaderchecker.sh` after adding the feature's PHP classes and migrations.
- [ ] T057 Validate the live-instance scenarios in `specs/001-service-accounts/quickstart.md`, including conversion/authentication, sharing, pairing, failed/recovered delivery, and cross-user Scan to me denial.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establish the bundled app before feature implementation.
- **Foundational (Phase 2)**: Depends on setup and blocks all stories because account identity and shared authorization must exist in core/app services.
- **User Stories (Phases 3–9)**: Depend on Phase 2. P1 stories (US1–US4) provide identity, access, credentials, and pairing; P2 stories (US5–US7) add delivery, scanning, and policy. Each story has its own acceptance test and can be delivered as a coherent increment after its prerequisites.
- **Polish (Phase 10)**: Depends on the desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; provides account creation/conversion and identity surfaces used by later stories.
- **US2 (P1)**: Starts after Phase 2; uses the account and manager services delivered in US1.
- **US3 (P1)**: Starts after Phase 2 and US1; token metadata depends on service-account records and conversion handling.
- **US4 (P1)**: Starts after US3; pairing issues credentials through the token service.
- **US5 (P2)**: Starts after US3; delivery rotates and revokes service tokens.
- **US6 (P2)**: Starts after US1 and US3; scans require service identity, authorization, and service-token authentication.
- **US7 (P2)**: Starts after US1 and US3; policy governs account managers and token lifetime, and lifecycle handling cleans their records.

### Within Each User Story

- Add behavior tests before implementation; run them against the story implementation.
- Complete data migrations/entities before services that persist those entities; complete services before controllers/UI.
- Preserve core authorization checks before any mutation, credential operation, or file access.
- Finish and independently validate a story before treating it as delivered.

### Parallel Opportunities

- T003 and T004 can proceed in parallel; T007 follows both.
- Within US1, T008, T009, and T010 target separate test files and can proceed in parallel; after tests, Settings and Files Sharing surface work can proceed in parallel with core auth integration once account service contracts are stable.
- Within US3, the metadata tests and core provider tests can proceed in parallel; token UI work can proceed alongside background-job implementation after token service contracts are stable.
- US2 and US3 can proceed in parallel after US1; US4 and US5 can proceed in parallel after US3; US6 and US7 can proceed in parallel after their listed prerequisites.
- Test tasks marked [P] use separate files and can be authored concurrently; implementation tasks are deliberately unmarked where they share files or depend on incomplete services.

---

## Parallel Example: User Story 1

```text
Task: T008 account create/convert service and controller tests
Task: T009 core authentication regression tests
Task: T010 Settings and sharing badge behavior tests
```

## Parallel Example: User Story 3

```text
Task: T024 token service/controller tests
Task: T025 core token provider tests
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 account creation/conversion, authentication restrictions, Settings identity, and sharing discovery.
3. Independently validate the US1 acceptance criteria and live-instance account/authentication flow.
4. Treat US1 as the first usable release increment; subsequent P1 work adds team access, token management, and pairing.

### Incremental Delivery

1. Deliver US1, then US2 and US3 as independently tested increments.
2. Add US4 pairing after token lifecycle support.
3. Add US5 delivery and US6 Scan to me after token/auth foundations are stable.
4. Add US7 policy and ownership lifecycle, then complete cross-cutting checks.

### Parallel Team Strategy

After US1 establishes the account and manager services, contributors can split US2 and US3. Once US3 token APIs are stable, US4 and US5 can be developed separately; US6 and US7 can proceed concurrently after their stated prerequisites. The design plan recommends maintainer alignment before implementation because this feature crosses core authentication, Settings, Files Sharing, and Files.

## Notes

- `[P]` tasks touch separate files and have no incomplete-task dependency.
- Story labels follow the seven priorities and titles in `spec.md`.
- Constrained field rules are cited in the implementing task that creates or updates those fields; `data-model.md` remains canonical for their definitions.
- Run the feature's live-instance steps from `quickstart.md`; automated tests alone do not validate runtime authentication or Files privacy behavior.

Implementation status: T018, T019, T024, T025, T032, T037, T043, and T049 remain unchecked because their specified behavior-test matrices are only partially covered. T057 remains unchecked because no live Nextcloud instance is available in this workspace.
