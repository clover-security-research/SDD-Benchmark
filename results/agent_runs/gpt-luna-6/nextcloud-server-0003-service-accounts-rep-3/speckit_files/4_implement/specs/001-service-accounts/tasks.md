---
description: "Task list for Service Accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: Included because the feature design and repository contribution requirements call for behavioral and integration coverage.

**Organization**: Tasks are grouped by user story to support incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch separate files and have no incomplete task dependency.
- **[Story]**: User story from `spec.md`.
- Paths are repository-root relative.

## Phase 1: Setup

**Purpose**: Establish the shipped app and OCS route structure.

- [X] T001 Create the bundled app metadata in `apps/service_accounts/appinfo/info.xml` and define its OCS route table in `apps/service_accounts/appinfo/routes.php`.
- [X] T002 Register the service-account app's services, listeners, notification providers, and background jobs in `apps/service_accounts/lib/AppInfo/Application.php`.

---

## Phase 2: Foundational

**Purpose**: Shared storage and core account classification required by all stories.

- [X] T003 Create the app migration in `apps/service_accounts/lib/Migration/Version20261222000000.php` for service-account settings, manager assignments, credential metadata, pairing codes, delivery destinations and attempts, scan-recipient groups, scan-folder preferences, and badge numbers. Use the canonical field constraints and invariants in `data-model.md`: Service account settings.uid, Service account settings.default_scope, Service account settings.scan_enabled, Service account settings.scan_recipient_mode, Service account settings.created_at, Service account settings.updated_at; Manager assignment.id, Manager assignment.account_uid, Manager assignment.principal_type, Manager assignment.principal_id, Manager assignment.assigned_by, Manager assignment.assigned_at; Credential metadata.token_id, Credential metadata.account_uid, Credential metadata.created_by, Credential metadata.credential_kind, Credential metadata.status, Credential metadata.lifetime_days, Credential metadata.device_name, Credential metadata.last_ip, Credential metadata.rotation_parent_id, Credential metadata.staged_until, Credential metadata.next_rotation_at, Credential metadata.created_at; Pairing code.id, Pairing code.account_uid, Pairing code.code_hash, Pairing code.expires_at, Pairing code.device_limit, Pairing code.devices_paired, Pairing code.failed_attempts, Pairing code.created_by, Pairing code.disabled_at; Delivery destination.account_uid, Delivery destination.encrypted_url, Delivery destination.configured_by, Delivery destination.configured_at, Delivery destination.updated_at; Delivery attempt.id, Delivery attempt.account_uid, Delivery attempt.token_id, Delivery attempt.destination_snapshot, Delivery attempt.started_at, Delivery attempt.duration_ms, Delivery attempt.outcome, Delivery attempt.response_excerpt, Delivery attempt.attempt_number; Badge number.uid, Badge number.badge_number, Badge number.updated_at.
- [X] T004 Implement the shared entity mappers in `apps/service_accounts/lib/Db/ServiceAccountMapper.php`, `apps/service_accounts/lib/Db/ManagerMapper.php`, `apps/service_accounts/lib/Db/CredentialMetadataMapper.php`, `apps/service_accounts/lib/Db/PairingCodeMapper.php`, `apps/service_accounts/lib/Db/DeliveryDestinationMapper.php`, `apps/service_accounts/lib/Db/DeliveryAttemptMapper.php`, `apps/service_accounts/lib/Db/ScanRecipientGroupMapper.php`, `apps/service_accounts/lib/Db/ScansFolderPreferenceMapper.php`, and `apps/service_accounts/lib/Db/BadgeNumberMapper.php`.
- [X] T005 Add the core service-account marker and lookup API in `lib/private/User/ServiceAccountManager.php`, storing the durable per-user marker described by `data-model.md` Service account settings.uid.

**Checkpoint**: The app can be enabled with its schema installed, and core can classify marked accounts without depending on the app being enabled.

---

## Phase 3: User Story 1 - Create and manage a service account (Priority: P1) 🎯 MVP

**Goal**: Administrators and delegated managers create, find, convert, manage access to, disable, and delete service accounts.

**Independent Test**: Create an account with a named manager, verify its service designation and manager ownership, add it to a permitted group, and confirm the account receives access shared with that group.

### Tests for User Story 1

- [X] T006 [P] [US1] Add lifecycle, manager eligibility, and account-policy behavior tests in `apps/service_accounts/tests/Unit/Service/ServiceAccountServiceTest.php` and `apps/service_accounts/tests/Unit/Service/ManagerServiceTest.php`.
- [X] T007 [P] [US1] Add regression tests for password sign-in, password recovery, password change, and token sign-in policy in `tests/lib/User/ServiceAccountManagerTest.php` and `tests/Core/Controller/ServiceAccountAuthenticationTest.php`.
- [X] T008 [P] [US1] Add account and group-sharing integration tests in `apps/service_accounts/tests/Integration/Controller/ServiceAccountControllerTest.php` and `tests/Core/Sharing/Recipient/ServiceAccountRecipientTest.php`.
- [X] T009 [P] [US1] Add account-management UI coverage for service designation, manager assignment, and permitted group membership in `apps/settings/src/sections/account-management/views/ServiceAccounts.spec.ts`.

### Implementation for User Story 1

- [X] T010 [US1] Implement account creation, conversion, update, disablement, and normal deletion orchestration in `apps/service_accounts/lib/Service/ServiceAccountService.php`; preserve account files, shares, groups, and legacy credentials on conversion.
- [X] T011 [US1] Implement manager assignment and eligibility checks in `apps/service_accounts/lib/Service/ManagerService.php`, enforcing the constraints in `data-model.md` Manager assignment.account_uid, Manager assignment.principal_type, Manager assignment.principal_id, Manager assignment.assigned_by, Manager assignment.assigned_at, including at least one active named user manager and unique assignments.
- [X] T012 [US1] Implement allowed group membership updates and sharing-policy checks in `apps/service_accounts/lib/Service/GroupMembershipService.php`.
- [X] T013 [US1] Implement the service-account master switch, delivery switch, maximum lifetime, and eligible-manager policy in `apps/service_accounts/lib/Service/InstancePolicyService.php`.
- [X] T014 [US1] Implement account list, detail, create, update, convert, manager, group, and delete OCS actions in `apps/service_accounts/lib/Controller/ServiceAccountController.php` and `apps/service_accounts/lib/Controller/AdminSettingsController.php`.
- [X] T015 [US1] Enforce service-account restrictions on password login and temporary browser-session creation in `lib/private/User/Session.php`, and reject password recovery and password changes in `core/Controller/LostController.php` and `apps/settings/lib/Controller/ChangePasswordController.php` while preserving token authentication.
- [X] T016 [US1] Add service designation and searchable display name/description to account listings and sharing results in `apps/settings/lib/Controller/UsersController.php` and `core/Sharing/Recipient/UserShareRecipientType.php`.
- [X] T017 [US1] Emit account, manager, and group lifecycle activity/audit events and assignment notifications in `apps/service_accounts/lib/Activity/Provider.php`, `apps/service_accounts/lib/Listener/AccountLifecycleListener.php`, and `apps/service_accounts/lib/Notification/Notifier.php`.
- [X] T018 [US1] Add service-account listing, creation/conversion, manager, group, and instance-policy controls to `apps/settings/src/sections/account-management/views/ServiceAccounts.vue` and `apps/settings/src/sections/account-management/store/serviceAccounts.ts`.

**Checkpoint**: The service identity remains an ordinary share and group participant, while interactive password access stays disabled.

---

## Phase 4: User Story 2 - Issue, monitor, and revoke expiring credentials (Priority: P1)

**Goal**: Managers issue scoped, finite-lived credentials, inspect metadata, renew and revoke them, and integrations rotate their own credential.

**Independent Test**: Issue a scoped token, confirm its secret is returned once and absent from inventory, then renew and revoke it and verify expiry and authentication behavior; self-rotate and verify the replacement works and the old token fails.

### Tests for User Story 2

- [X] T019 [P] [US2] Add credential issue, inventory, renewal, revocation, legacy-token, and instance-lifetime behavior tests in `apps/service_accounts/tests/Unit/Service/CredentialServiceTest.php`.
- [X] T020 [P] [US2] Add token rotation and expiry-reset regression tests in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`.
- [X] T021 [P] [US2] Add OCS credential authorization and secret-once response tests in `apps/service_accounts/tests/Integration/Controller/CredentialControllerTest.php`.

### Implementation for User Story 2

- [X] T022 [US2] Implement scoped credential issuance, inventory merge with legacy tokens, renewal, revocation, and last-IP updates in `apps/service_accounts/lib/Service/CredentialService.php`; enforce `data-model.md` Credential metadata.token_id, Credential metadata.account_uid, Credential metadata.created_by, Credential metadata.credential_kind, Credential metadata.status, Credential metadata.lifetime_days, Credential metadata.device_name, Credential metadata.last_ip, and Credential metadata.created_at.
- [X] T023 [US2] Extend the core token-provider rotation operation to replace the token secret and reset expiry from its stored lifetime in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/public/Authentication/Token/IProvider.php`.
- [X] T024 [US2] Implement authorized credential list, create, renew, revoke, and authenticated self-rotation OCS actions in `apps/service_accounts/lib/Controller/CredentialController.php`.
- [X] T025 [US2] Implement seven-day expiry reminders, renewal actions, and in-product/email delivery in `apps/service_accounts/lib/BackgroundJob/CredentialMaintenanceJob.php` and `apps/service_accounts/lib/Notification/Notifier.php`.
- [X] T026 [US2] Add credential inventory and issue/renew/revoke controls, displaying each secret only in its creation response, in `apps/settings/src/sections/account-management/views/ServiceAccountCredentials.vue` and `apps/settings/src/sections/account-management/store/serviceAccounts.ts`.
- [X] T027 [US2] Record credential issue, renewal, revocation, and self-rotation in `apps/service_accounts/lib/Activity/Provider.php` and `apps/service_accounts/lib/Listener/CredentialAuditListener.php`.

**Checkpoint**: Service credentials use core token authentication, have finite expiry, and remain visible to authorized managers without exposing their secrets.

---

## Phase 5: User Story 3 - Pair a device without sharing a password (Priority: P2)

**Goal**: Managers issue limited-use pairing codes and each paired device receives its own named service credential.

**Independent Test**: Create a code for two devices, pair two distinct devices, verify separate credentials, then confirm another pairing fails; verify expiry and fifth-failure disablement.

### Tests for User Story 3

- [X] T028 [P] [US3] Add pairing expiry, device-capacity, attempt-limit, secret-hash, and concurrent-consumption tests in `apps/service_accounts/tests/Unit/Service/PairingServiceTest.php` and `apps/service_accounts/tests/Integration/Db/PairingCodeMapperTest.php`.
- [X] T029 [P] [US3] Add pairing endpoint response and rate-limit tests in `apps/service_accounts/tests/Integration/Controller/PairingControllerTest.php`.

### Implementation for User Story 3

- [X] T030 [US3] Implement pairing-code creation/replacement and device-token issuance in `apps/service_accounts/lib/Service/PairingService.php`; enforce `data-model.md` Pairing code.account_uid, Pairing code.code_hash, Pairing code.expires_at, Pairing code.device_limit, Pairing code.devices_paired, Pairing code.failed_attempts, Pairing code.created_by, and Pairing code.disabled_at.
- [X] T031 [US3] Add transactional row locking and atomic failed-attempt/device-count updates in `apps/service_accounts/lib/Db/PairingCodeMapper.php`, enforcing the constraints in `data-model.md` Pairing code.id, Pairing code.device_limit, Pairing code.devices_paired, and Pairing code.failed_attempts.
- [X] T032 [US3] Implement manager code issuance and unauthenticated device pairing OCS actions with non-disclosing failures and brute-force throttling in `apps/service_accounts/lib/Controller/PairingController.php`.
- [X] T033 [US3] Notify managers and record audit/activity for successful pairing and code exhaustion in `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Listener/PairingAuditListener.php`.
- [X] T034 [US3] Add pairing-code creation, one-time display, expiry, and paired-device inventory controls in `apps/settings/src/sections/account-management/views/ServiceAccountPairing.vue`.

**Checkpoint**: Each successful pairing creates its own scoped, finite-lived credential without storing or logging the pairing code.

---

## Phase 6: User Story 4 - Deliver and rotate credentials for integrations (Priority: P2)

**Goal**: Managers or the integration configure one secure callback destination and track staged credential rotation and retries.

**Independent Test**: Configure an HTTPS receiver, send a test delivery, verify its sanitized history, and simulate failures and recovery to confirm retries preserve the previous credential until successful delivery.

### Tests for User Story 4

- [X] T035 [P] [US4] Add destination encryption, URL validation, retry/backoff, delivery-history redaction, and staged-token promotion tests in `apps/service_accounts/tests/Unit/Service/DeliveryServiceTest.php`.
- [X] T036 [P] [US4] Add callback response, no-redirect, and retry job integration tests in `apps/service_accounts/tests/Integration/Service/DeliveryCallbackTest.php`.

### Implementation for User Story 4

- [X] T037 [US4] Implement encrypted destination persistence and sanitized attempt history in `apps/service_accounts/lib/Service/DeliveryDestinationService.php` and `apps/service_accounts/lib/Db/DeliveryAttemptMapper.php`, enforcing `data-model.md` Delivery destination.account_uid, Delivery destination.encrypted_url, Delivery destination.configured_by, Delivery destination.configured_at, Delivery destination.updated_at, and Delivery attempt.destination_snapshot, Delivery attempt.started_at, Delivery attempt.duration_ms, Delivery attempt.outcome, Delivery attempt.response_excerpt, Delivery attempt.attempt_number.
- [X] T038 [US4] Implement HTTPS destination resolution and rejection of loopback, private, link-local, and reserved addresses on every attempt in `apps/service_accounts/lib/Service/DeliveryAddressValidator.php`.
- [X] T039 [US4] Implement 30-day staged credential rotation, callback delivery, bounded retries, success promotion/revocation, and 24-hour failure state in `apps/service_accounts/lib/Service/DeliveryService.php`, enforcing `data-model.md` Credential metadata.rotation_parent_id, Credential metadata.staged_until, Credential metadata.next_rotation_at, Delivery attempt.account_uid, and Delivery attempt.token_id.
- [X] T040 [US4] Schedule automatic rotation and retry processing in `apps/service_accounts/lib/BackgroundJob/DeliveryMaintenanceJob.php`.
- [X] T041 [US4] Implement manager and self-service destination configuration, status/history, and test-delivery OCS actions in `apps/service_accounts/lib/Controller/DeliveryController.php`.
- [X] T042 [US4] Notify managers on exhausted delivery retries and record destination changes and failures in `apps/service_accounts/lib/Notification/Notifier.php` and `apps/service_accounts/lib/Listener/DeliveryAuditListener.php`.
- [X] T043 [US4] Add delivery destination, test-delivery, status, and redacted attempt-history controls in `apps/settings/src/sections/account-management/views/ServiceAccountDelivery.vue`.

**Checkpoint**: A failed delivery leaves the last working credential active, and successful delivery is the point at which its predecessor is revoked.

---

## Phase 7: User Story 5 - Scan to an individual's folder from a shared device (Priority: P2)

**Goal**: A service credential delivers scans to a permitted person's own folder and can list or retrieve only recent files from that folder.

**Independent Test**: Enable Scan to me, select a recipient folder, upload a scan using a username and then a badge number, and verify it appears in that folder and recent list; deny disallowed recipients and files outside the folder.

### Tests for User Story 5

- [X] T044 [P] [US5] Add recipient-policy, username/badge resolution, default-folder, file-boundary, recent-list limit, and disabled-feature tests in `apps/service_accounts/tests/Unit/Service/ScanServiceTest.php`.
- [X] T045 [P] [US5] Add scan upload/list/retrieval and profile-folder ownership integration tests in `apps/service_accounts/tests/Integration/Controller/ScanControllerTest.php` and `apps/service_accounts/tests/Integration/Controller/ProfileControllerTest.php`.

### Implementation for User Story 5

- [X] T046 [US5] Implement Scan to me enablement, all/group recipient policy, and scan authorization in `apps/service_accounts/lib/Service/ScanPolicyService.php`, enforcing `data-model.md` Service account settings.scan_enabled, Service account settings.scan_recipient_mode, and Scan recipient policy group membership.
- [X] T047 [US5] Implement private badge-number storage, normalization, uniqueness, and authorized profile/admin updates in `apps/service_accounts/lib/Service/BadgeNumberService.php`, enforcing `data-model.md` Badge number.uid, Badge number.badge_number, and Badge number.updated_at.
- [X] T048 [US5] Implement current-user Scans folder selection and ownership validation in `apps/service_accounts/lib/Service/ScansFolderService.php`, enforcing `data-model.md` Scan folder preference recipient UID and recipient-owned folder reference.
- [X] T049 [US5] Implement upload, default `/Scans` creation, recent-five listing, preview metadata, and listed-file retrieval under the recipient's own root in `apps/service_accounts/lib/Service/ScanService.php`; apply `data-model.md` Scan recipient policy and folder preference constraints on each operation.
- [X] T050 [US5] Implement scoped scan upload/list/retrieval and account scan-settings OCS actions in `apps/service_accounts/lib/Controller/ScanController.php`, checking service credential scope, account state, recipient policy, and folder ownership before filesystem access.
- [X] T051 [US5] Implement badge and Scans-folder self-service plus authorized administrator badge updates in `apps/service_accounts/lib/Controller/ProfileController.php`.
- [X] T052 [US5] Record scan delivery activity without badge values, recipient identity leakage, or file paths in `apps/service_accounts/lib/Activity/ScanActivityProvider.php` and `apps/service_accounts/lib/Listener/ScanActivityListener.php`.
- [X] T053 [US5] Add manager scan policy controls in `apps/settings/src/sections/account-management/views/ServiceAccountScanSettings.vue` and add private badge/folder controls to `apps/settings/src/sections/basic-settings/ProfileSettings.vue`.

**Checkpoint**: Scan operations only expose or modify files inside the currently authorized recipient's own selected or default Scans folder.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate full lifecycle behavior, account cleanup, and deployment readiness.

- [X] T054 [P] Add account-deletion cleanup coverage for metadata, pairing codes, staged tokens, and delivery history in `apps/service_accounts/tests/Integration/Listener/AccountDeletionListenerTest.php`.
- [X] T055 Implement deletion cleanup and managerless-account notification behavior in `apps/service_accounts/lib/Listener/AccountLifecycleListener.php`, including removal of deleted users/groups from assignments and alerting when no named user manager remains.
- [X] T056 [P] Add a Playwright end-to-end flow for administrator creation, manager credential controls, and Scan to me settings in `apps/settings/tests/e2e/service-accounts.spec.ts`.
- [X] T057 Run `./build/autoloaderchecker.sh` from the repository root after adding the new PHP files.
- [X] T058 Validate the account conversion, token preservation, interactive-login denial, account sharing, disablement, deletion, delivery retry, and scan flows on a live local Nextcloud instance using `specs/001-service-accounts/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establish app metadata and registration first.
- **Foundational (Phase 2)**: Depends on Setup; schema and core account classification block every story.
- **User Story 1 (Phase 3)**: Depends on Foundational; establishes account lifecycle and authorization needed by later stories.
- **User Story 2 (Phase 4)**: Depends on US1 account state and manager authorization; supplies the token service used by US3, US4, and US5.
- **User Story 3 (Phase 5)**: Depends on US1 and US2 token issuance; can proceed independently of US4 and US5 after those prerequisites.
- **User Story 4 (Phase 6)**: Depends on US1 and US2 token lifecycle; can proceed independently of US3 and US5 after those prerequisites.
- **User Story 5 (Phase 7)**: Depends on US1 account authorization and US2 scoped service credentials; can proceed independently of US3 and US4 after those prerequisites.
- **Polish (Phase 8)**: Depends on the stories selected for delivery; the full live-instance validation depends on all five stories.

### User Story Dependencies

- **US1 (P1)**: First story; no dependency on other stories.
- **US2 (P1)**: Depends on US1 for service-account ownership and manager authorization.
- **US3 (P2)**: Depends on US1 and US2 for account policy and credential issuance.
- **US4 (P2)**: Depends on US1 and US2 for account policy and credential lifecycle.
- **US5 (P2)**: Depends on US1 and US2 for account policy, service credentials, and authorization.

### Parallel Opportunities

- T001 and T002 can be implemented in parallel if app metadata and class registration are kept to separate files.
- After T003, separate mappers in T004 can be implemented in parallel by entity group.
- Within US1, T006–T009 are parallel test tasks; after their contracts are agreed, lifecycle, policy, and UI work can be split across their distinct files.
- Within US2, T019–T021 are parallel tests; core token rotation, app credential services, notifications, UI, and audit touch separate files and can be split after interfaces are agreed.
- US3, US4, and US5 are parallelizable after US1 and US2 complete because their service, controller, and UI work is separated by feature area.
- T054 and T056 can run in parallel during polish.

## Parallel Example: User Story 1

```text
Task: T006 Add lifecycle and manager service behavior tests in apps/service_accounts/tests/Unit/Service/ServiceAccountServiceTest.php and ManagerServiceTest.php
Task: T007 Add core interactive-authentication policy regression tests in tests/lib/User/ServiceAccountManagerTest.php and tests/Core/Controller/ServiceAccountAuthenticationTest.php
Task: T009 Add service-account management UI coverage in apps/settings/src/sections/account-management/views/ServiceAccounts.spec.ts
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 and validate creation, manager ownership, service designation, permitted group membership, and shared access independently.
3. Use US1 as the first demonstrable increment; US2 is the next required increment for issuing service credentials.

### Incremental Delivery

1. Deliver Setup + Foundational, then US1 account lifecycle and ordinary sharing.
2. Add US2 expiring credentials and account-management controls.
3. Add US3 pairing, US4 callback rotation, and US5 scan delivery as independent increments after US2.
4. Complete cross-cutting lifecycle cleanup and live-instance validation for the selected release scope.

### Maintainer Alignment Prerequisite

The implementation plan identifies this as a multi-subsystem change and recommends a maintainer discussion before implementation, especially for core authentication hooks, token rotation, delegated administration, OCS scopes, and delivery destination validation. Resolve that architectural direction before starting Phase 2 implementation.

## Notes

- Every task has a sequential ID, a checkbox, a story label for story work, and an explicit repository path.
- `[P]` marks tasks that can proceed concurrently without editing the same files or waiting on another incomplete task.
- New PHP files require `./build/autoloaderchecker.sh`; runtime behavior also requires live-instance validation before submission.
- Task citations to `data-model.md` identify canonical constrained fields; constraints should not be duplicated with potentially drifting prose.
