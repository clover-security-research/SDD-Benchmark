---
description: "Task list for service accounts"
---

# Tasks: Service Accounts

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ocs-api.md](contracts/ocs-api.md)

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently. Logic tasks include the corresponding automated coverage required by repository guidance.

**Path conventions**: Existing Nextcloud server paths at repository root; PHP tests under each component's `tests/` directory and Settings Vue tests beside components/stores.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the core service-account domain in the existing server application.

- [ ] T001 Register the service-account namespace and shared domain services in `core/AppInfo/Application.php` and add the service definitions under `lib/private/ServiceAccount/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable storage and shared policy/authorization primitives required by all user stories.

- [ ] T002 Create the cross-database core migration for service-account, manager, credential, pairing, delivery, pending-rotation, and scan-index tables in `core/Migrations/Version36000Date20261222140000.php`; cite canonical constraints for `Service Account.uid`, `Service Account.description`, `Service Account.enabled`, `Service Account.created_at`, `Service Account.created_by`, `Service Account.converted_from_personal`, `Service Account.scan_enabled`, `Service Account.scan_recipient_mode`, `Manager Assignment.id`, `Manager Assignment.service_account_uid`, `Manager Assignment.assignment_type`, `Manager Assignment.assignment_id`, `Manager Assignment.assigned_by`, `Manager Assignment.assigned_at`, `Service Credential Metadata.token_id`, `Service Credential Metadata.service_account_uid`, `Service Credential Metadata.credential_kind`, `Service Credential Metadata.name`, `Service Credential Metadata.created_by`, `Service Credential Metadata.device_name`, `Service Credential Metadata.last_ip`, `Service Credential Metadata.lifecycle_state`, `Service Credential Metadata.replaces_token_id`, `Service Credential Metadata.created_at`, `Service Credential Metadata.updated_at`, `Pairing Code.id`, `Pairing Code.service_account_uid`, `Pairing Code.code_digest`, `Pairing Code.created_by`, `Pairing Code.created_at`, `Pairing Code.expires_at`, `Pairing Code.device_limit`, `Pairing Code.devices_claimed`, `Pairing Code.failed_attempts`, `Pairing Code.state`, `Delivery Destination.service_account_uid`, `Delivery Destination.url`, `Delivery Destination.configured_by`, `Delivery Destination.configured_at`, `Delivery Destination.updated_at`, `Delivery Attempt.id`, `Delivery Attempt.service_account_uid`, `Delivery Attempt.token_id`, `Delivery Attempt.attempt_type`, `Delivery Attempt.destination_snapshot`, `Delivery Attempt.attempted_at`, `Delivery Attempt.http_status`, `Delivery Attempt.duration_ms`, `Delivery Attempt.response_excerpt`, `Delivery Attempt.result`, `Pending Rotation.id`, `Pending Rotation.service_account_uid`, `Pending Rotation.old_token_id`, `Pending Rotation.new_token_id`, `Pending Rotation.encrypted_secret`, `Pending Rotation.started_at`, `Pending Rotation.retry_at`, `Pending Rotation.deadline_at`, `Pending Rotation.attempt_count`, `Pending Rotation.state`, `Scan Delivery Index.id`, `Scan Delivery Index.node_id`, `Scan Delivery Index.recipient_uid`, `Scan Delivery Index.service_account_uid`, `Scan Delivery Index.credential_token_id`, `Scan Delivery Index.device_name`, `Scan Delivery Index.created_at`, and `Scan Delivery Index.last_retrieved_at` from `data-model.md`; cover migration behavior in `core/tests/Migrations/`
- [ ] T003 [P] Implement shared instance-policy reads, writes, defaults, and validation in `lib/private/ServiceAccount/ServiceAccountPolicy.php`; cite `Instance Service-Account Policy.enabled`, `Instance Service-Account Policy.maximum_credential_lifetime_days`, `Instance Service-Account Policy.manager_eligibility`, `Instance Service-Account Policy.delivery_enabled`, and `Instance Service-Account Policy.scan_enabled` in `data-model.md`; cover defaults and invalid policy values in `core/tests/ServiceAccount/ServiceAccountPolicyTest.php`
- [ ] T004 [P] Implement account-scoped manager/admin authorization and eligible-recipient policy helpers in `lib/private/ServiceAccount/ServiceAccountAuthorization.php`; cover unauthorized read and mutation denial in `core/tests/ServiceAccount/ServiceAccountAuthorizationTest.php`

**Checkpoint**: Core storage, policy, and authorization services are ready for story implementation.

---

## Phase 3: User Story 1 - Establish a managed service account (Priority: P1) 🎯 MVP

**Goal**: Create or convert a passwordless service account, assign accountable managers, and make the account discoverable in existing account and sharing surfaces.

**Independent Test**: As an administrator, create an account with an eligible ordinary manager; verify the manager can access only assigned accounts, the service badge/search works, folder sharing remains available, and password-based interactive flows reject the account. Convert a prepared local account and verify its files, shares, groups, and existing app passwords remain intact.

- [ ] T005 [US1] Implement service-account creation, local-account conversion, manager assignment, and transactional preservation of existing user relationships in `lib/private/ServiceAccount/ServiceAccountManager.php`; cite canonical constraints for `Service Account.uid`, `Service Account.description`, `Service Account.enabled`, `Service Account.created_at`, `Service Account.created_by`, and `Service Account.converted_from_personal` in `data-model.md`; cover create/convert and ineligible-backend failures in `core/tests/ServiceAccount/ServiceAccountManagerTest.php`
- [ ] T006 [P] [US1] Implement durable direct-user and group manager assignment validation and manager-removal handling in `lib/private/ServiceAccount/ManagerAssignmentService.php`; cite `Manager Assignment.id`, `Manager Assignment.service_account_uid`, `Manager Assignment.assignment_type`, `Manager Assignment.assignment_id`, `Manager Assignment.assigned_by`, and `Manager Assignment.assigned_at` in `data-model.md`; cover the individually assigned eligible-manager invariant in `core/tests/ServiceAccount/ManagerAssignmentServiceTest.php`
- [ ] T007 [US1] Add authorized service-account create, convert, detail, list, and manager-assignment OCS routes in `core/Controller/ServiceAccountController.php` and `core/appinfo/routes.php`; cover the route contract and server-side authorization in `core/tests/Controller/ServiceAccountControllerTest.php`
- [ ] T008 [P] [US1] Reject password, interactive sign-in, sign-in approval, and password-reset flows for service-account UIDs while preserving token authentication in `lib/private/User/` and `lib/private/Authentication/`; cover each affected authentication path in `core/tests/Authentication/ServiceAccountAuthenticationTest.php`
- [ ] T009 [P] [US1] Add the delegated Service accounts administration section and account list/detail/manager UI with Service badge and filter in `apps/settings/lib/` and `apps/settings/src/sections/service-accounts/`; cover the Settings view and store behavior in `apps/settings/src/sections/service-accounts/ServiceAccounts.spec.ts`
- [ ] T010 [P] [US1] Expose service-account metadata in provisioning account list/detail responses in `apps/provisioning_api/lib/Controller/UsersController.php`; cover service marker and description search in `apps/provisioning_api/tests/Controller/ServiceAccountDetailsTest.php`
- [ ] T011 [P] [US1] Include service accounts in sharing recipient search by UID, display name, and description and render the Service label in `apps/files_sharing/lib/Controller/ShareesController.php`; cover permitted discovery and existing share policy behavior in `apps/files_sharing/tests/Controller/ServiceAccountShareesTest.php`

**Checkpoint**: A managed service account can be created or converted and independently discovered and shared with.

---

## Phase 4: User Story 2 - Manage access and service credentials (Priority: P1)

**Goal**: Let assigned managers and administrators manage group access, inspect effective account access, and issue, inspect, renew, and revoke credentials.

**Independent Test**: As a non-admin manager, add/remove an allowed group, inspect memberships and directly shared folders, issue a credential within instance policy, confirm the secret is returned once and metadata is listed, then renew and revoke it and verify revoked authentication fails.

- [ ] T012 [US2] Implement managed and retained legacy credential metadata mapping to the auth-token provider, including successful-auth last-IP updates and revocation in `lib/private/ServiceAccount/ServiceCredentialService.php`; cite `Service Credential Metadata.token_id`, `Service Credential Metadata.service_account_uid`, `Service Credential Metadata.credential_kind`, `Service Credential Metadata.name`, `Service Credential Metadata.created_by`, `Service Credential Metadata.device_name`, `Service Credential Metadata.last_ip`, `Service Credential Metadata.lifecycle_state`, `Service Credential Metadata.replaces_token_id`, `Service Credential Metadata.created_at`, and `Service Credential Metadata.updated_at` in `data-model.md`; cover metadata, secret-once, and revoke behavior in `core/tests/ServiceAccount/ServiceCredentialServiceTest.php`
- [ ] T013 [US2] Add credential list/create/renew/revoke, account group-membership, and access-summary OCS routes in `core/Controller/ServiceAccountCredentialController.php` and `core/appinfo/routes.php`; cover manager scope, expiry limits, and response secrecy in `core/tests/Controller/ServiceAccountCredentialControllerTest.php`
- [ ] T014 [P] [US2] Implement shared-folder and group access summaries for assigned accounts in `lib/private/ServiceAccount/ServiceAccountAccessSummary.php`; cover direct shares and current group membership in `core/tests/ServiceAccount/ServiceAccountAccessSummaryTest.php`
- [ ] T015 [P] [US2] Add credential issue/list/renew/revoke and group/access management views to `apps/settings/src/sections/service-accounts/`; cover UI state and one-time secret handling in `apps/settings/src/sections/service-accounts/Credentials.spec.ts`
- [ ] T016 [P] [US2] Add credential expiry notification and email job with a renewal action for managers in `apps/settings/lib/BackgroundJobs/NotifyServiceAccountCredentialExpiry.php`; cover the seven-day notification window in `apps/settings/tests/BackgroundJobs/NotifyServiceAccountCredentialExpiryTest.php`

**Checkpoint**: Managers can maintain an account's access and credential lifecycle without administrator rights.

---

## Phase 5: User Story 3 - Pair a device without sharing a password (Priority: P2)

**Goal**: Issue short-lived pairing codes and exchange them for individual device credentials without exceeding configured capacity.

**Independent Test**: Create a one-device code and pair successfully; verify a named credential is returned and listed. Confirm incorrect attempts invalidate at the limit, expired/exhausted codes fail, and concurrent requests cannot exceed capacity.

- [ ] T017 [US3] Implement code generation, keyed digest storage, expiry, attempt counting, throttling, and atomic capacity claims in `lib/private/ServiceAccount/PairingService.php`; cite `Pairing Code.id`, `Pairing Code.service_account_uid`, `Pairing Code.code_digest`, `Pairing Code.created_by`, `Pairing Code.created_at`, `Pairing Code.expires_at`, `Pairing Code.device_limit`, `Pairing Code.devices_claimed`, `Pairing Code.failed_attempts`, and `Pairing Code.state` in `data-model.md`; cover attempts, expiry, capacity, and concurrent claims in `core/tests/ServiceAccount/PairingServiceTest.php`
- [ ] T018 [US3] Add manager pairing-code and throttled unauthenticated pair OCS routes in `core/Controller/ServiceAccountPairingController.php` and `core/appinfo/routes.php`; cover generic failures and one-time paired-secret response in `core/tests/Controller/ServiceAccountPairingControllerTest.php`
- [ ] T019 [P] [US3] Add pairing-code creation and paired-device inventory UI in `apps/settings/src/sections/service-accounts/`; cover limits, errors, and device credential display in `apps/settings/src/sections/service-accounts/Pairing.spec.ts`
- [ ] T020 [P] [US3] Add manager notification for pairing-code invalidation or exhaustion in `apps/settings/lib/Notification/ServiceAccountPairingCodeExhausted.php`; cover notification recipients and event data in `apps/settings/tests/Notification/ServiceAccountPairingCodeExhaustedTest.php`

**Checkpoint**: Pairing issues distinct, capacity-bounded credentials and exposes each device by name.

---

## Phase 6: User Story 4 - Deliver and rotate credentials for integrations (Priority: P2)

**Goal**: Configure a single safe delivery destination, support test delivery and self-integration access, and rotate credentials with durable retry and handoff behavior.

**Independent Test**: Configure a controlled destination, send a test delivery, then simulate a failed automatic delivery followed by recovery. Confirm attempts are sanitized and bounded, the old token remains valid during failure, and successful handoff activates the replacement and revokes the old token.

- [ ] T021 [US4] Implement destination validation, sanitization, self-integration authorization, delivery attempts, and paginated history in `lib/private/ServiceAccount/CredentialDeliveryService.php`; cite `Delivery Destination.service_account_uid`, `Delivery Destination.url`, `Delivery Destination.configured_by`, `Delivery Destination.configured_at`, `Delivery Destination.updated_at`, `Delivery Attempt.id`, `Delivery Attempt.service_account_uid`, `Delivery Attempt.token_id`, `Delivery Attempt.attempt_type`, `Delivery Attempt.destination_snapshot`, `Delivery Attempt.attempted_at`, `Delivery Attempt.http_status`, `Delivery Attempt.duration_ms`, `Delivery Attempt.response_excerpt`, and `Delivery Attempt.result` in `data-model.md`; cover 2xx success, redaction, body bounds, and access limits in `core/tests/ServiceAccount/CredentialDeliveryServiceTest.php`
- [ ] T022 [US4] Implement pending replacement creation, encrypted retry state, atomic credential handoff, and terminal failure cleanup in `lib/private/ServiceAccount/CredentialRotationService.php`; cite `Pending Rotation.id`, `Pending Rotation.service_account_uid`, `Pending Rotation.old_token_id`, `Pending Rotation.new_token_id`, `Pending Rotation.encrypted_secret`, `Pending Rotation.started_at`, `Pending Rotation.retry_at`, `Pending Rotation.deadline_at`, `Pending Rotation.attempt_count`, and `Pending Rotation.state` in `data-model.md`; cover retry recovery and 24-hour failure in `core/tests/ServiceAccount/CredentialRotationServiceTest.php`
- [ ] T023 [US4] Add destination, test-delivery, attempts, and authenticated self-integration OCS routes and extend the existing app-password rotate route in `core/Controller/ServiceAccountDeliveryController.php`, `core/Controller/AppPasswordController.php`, and `core/appinfo/routes.php`; cover route authorization and redacted payloads in `core/tests/Controller/ServiceAccountDeliveryControllerTest.php`
- [ ] T024 [US4] Register durable scheduled automatic-rotation and delivery-retry jobs in `apps/settings/lib/BackgroundJobs/RotateServiceAccountCredentials.php` and `apps/settings/lib/BackgroundJobs/RetryServiceAccountCredentialDelivery.php`; cover schedule eligibility and retry timing in `apps/settings/tests/BackgroundJobs/ServiceAccountCredentialRotationTest.php`
- [ ] T025 [P] [US4] Add delivery destination, test action, and paginated attempt-history UI in `apps/settings/src/sections/service-accounts/`; cover destination errors, history rendering, and test result state in `apps/settings/src/sections/service-accounts/Delivery.spec.ts`
- [ ] T026 [P] [US4] Add manager notification and email when credential delivery exhausts its 24-hour retry window in `apps/settings/lib/Notification/ServiceAccountCredentialDeliveryFailed.php`; cover terminal-failure notification behavior in `apps/settings/tests/Notification/ServiceAccountCredentialDeliveryFailedTest.php`

**Checkpoint**: Delivery retries survive worker restarts and preserve the old credential until successful handoff.

---

## Phase 7: User Story 5 - Scan into a person's own files (Priority: P2)

**Goal**: Allow eligible people to choose private scan-recipient details and let service credentials upload, list, preview, and retrieve only scans delivered to those people.

**Independent Test**: Enable Scan to me for an eligible group, select a recipient folder, upload by username and badge, and verify ownership, non-overwrite behavior, recent preview/list, and print-again retrieval. Confirm disabled policy, ineligible recipients, and foreign file IDs fail before file access.

- [ ] T027 [US5] Implement private recipient badge and owned-folder settings in `lib/private/ServiceAccount/ScanRecipientSettingsService.php`; cite `Scan Recipient Settings.badge_number`, `Scan Recipient Settings.scans_folder_node_id`, and `Scan Recipient Settings.updated_at` in `data-model.md`; cover private lookup, ambiguous badge, and folder ownership validation in `core/tests/ServiceAccount/ScanRecipientSettingsServiceTest.php`
- [ ] T028 [US5] Implement per-account scan policy and authorized recipient resolution before file IO in `lib/private/ServiceAccount/ScanAuthorizationService.php`; cite `Service Account.scan_enabled` and `Service Account.scan_recipient_mode` in `data-model.md`; cover feature, account, token, and group eligibility failures in `core/tests/ServiceAccount/ScanAuthorizationServiceTest.php`
- [ ] T029 [US5] Implement scan upload to selected folder or `/Scans`, unique-name collision handling, provenance recording, five-item recent listing, authorized previews, and print-again retrieval in `apps/files/lib/Service/ServiceAccountScanService.php`; cite `Scan Delivery Index.id`, `Scan Delivery Index.node_id`, `Scan Delivery Index.recipient_uid`, `Scan Delivery Index.service_account_uid`, `Scan Delivery Index.credential_token_id`, `Scan Delivery Index.device_name`, `Scan Delivery Index.created_at`, and `Scan Delivery Index.last_retrieved_at` in `data-model.md`; cover upload/list/retrieval authorization and cleanup in `apps/files/tests/Service/ServiceAccountScanServiceTest.php`
- [ ] T030 [US5] Add recipient scan-profile and manager scan-settings APIs in `core/Controller/ServiceAccountScanSettingsController.php` and `core/appinfo/routes.php`; cover private profile responses and setting policy in `core/tests/Controller/ServiceAccountScanSettingsControllerTest.php`
- [ ] T031 [US5] Add credential-authenticated scan upload, recent-list, thumbnail, and retrieve OCS routes in `apps/files/lib/Controller/ServiceAccountScanController.php` and `apps/files/appinfo/routes.php`; cover contract responses and authorization-before-file-access in `apps/files/tests/Controller/ServiceAccountScanControllerTest.php`
- [ ] T032 [P] [US5] Add recipient Scans-folder and private badge controls to the existing profile Settings surface in `apps/settings/src/sections/personal-info/`; cover profile validation and saved state in `apps/settings/src/sections/personal-info/ScanProfile.spec.ts`
- [ ] T033 [P] [US5] Add manager Scan to me policy and eligible-group controls in `apps/settings/src/sections/service-accounts/`; cover instance-policy gating and recipient-mode selection in `apps/settings/src/sections/service-accounts/ScanSettings.spec.ts`

**Checkpoint**: Eligible recipients own their scans, and service credentials cannot browse outside indexed authorized deliveries.

---

## Phase 8: User Story 6 - Review, disable, or retire an account (Priority: P2)

**Goal**: Complete the account lifecycle with immediate credential disablement, normal user deletion, manager-loss handling, audit history, and aggregate reporting.

**Independent Test**: Disable a service account and verify every credential is rejected; delete a test account and verify related service metadata is removed under standard file-deletion behavior. Remove a sole manager and verify assignment cleanup and orphan notification. Review configured policy, audit events, and aggregate metrics.

- [ ] T034 [US6] Enforce service-account enabled state across credential authentication and device operations, and remove service records during normal account deletion in `lib/private/ServiceAccount/ServiceAccountLifecycleListener.php` and `lib/private/Authentication/`; cover disable and cleanup behavior in `core/tests/ServiceAccount/ServiceAccountLifecycleTest.php`
- [ ] T035 [US6] Remove deleted users from manager assignments and notify administrators/delegated administrators when no direct manager remains in `lib/private/ServiceAccount/ManagerAssignmentService.php` and `apps/settings/lib/Notification/ServiceAccountOrphaned.php`; cover reassignment and orphan cases in `core/tests/ServiceAccount/ManagerDeletionTest.php`
- [ ] T036 [US6] Add delegated service-account policy settings UI for enablement, manager eligibility, maximum lifetime, delivery, and scan availability in `apps/settings/src/sections/admin-security/`; cover defaults and policy validation in `apps/settings/src/sections/admin-security/ServiceAccountPolicy.spec.ts`
- [ ] T037 [US6] Implement required account, manager, group, credential, pairing, delivery, and scan audit/activity events in `lib/private/ServiceAccount/ServiceAccountAuditLogger.php`; cover event attribution and secret exclusion in `core/tests/ServiceAccount/ServiceAccountAuditLoggerTest.php`
- [ ] T038 [US6] Add authorized aggregate service-account reporting endpoint and metrics in `core/Controller/ServiceAccountReportController.php` and `lib/private/ServiceAccount/ServiceAccountReportService.php`; cover required aggregates and exclusion of badge numbers/file names in `core/tests/Controller/ServiceAccountReportControllerTest.php`
- [ ] T039 [P] [US6] Add account disable/delete actions, activity/audit history, instance policy controls, and aggregate report presentation to `apps/settings/src/sections/service-accounts/`; cover lifecycle and report states in `apps/settings/src/sections/service-accounts/LifecycleAndReports.spec.ts`

**Checkpoint**: Managers and administrators can safely disable, retire, audit, and report on service accounts.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate the full feature against the documented workflows and repository requirements.

- [ ] T040 [P] Run `build/autoloaderchecker.sh` after adding core service-account PHP classes and migration in `build/autoloaderchecker.sh`
- [ ] T041 Validate the complete create/convert, credentials, pairing, delivery, scan, and lifecycle scenarios on a live Nextcloud instance using `specs/001-service-accounts/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes service registration and must complete first.
- **Foundational (Phase 2)**: T002–T004 depend on T001 and block all story work.
- **User Stories (Phase 3+)**: Each story depends on the foundational phase. Stories are independently testable and can proceed in parallel after that phase, subject to shared-file conflicts noted below.
- **Polish (Phase 9)**: T040 follows PHP implementation; T041 follows all desired stories and requires a live instance.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story.
- **User Story 2 (P1)**: Starts after Phase 2; uses account and manager authorization from US1 at runtime.
- **User Story 3 (P2)**: Starts after Phase 2; uses service credential metadata from US2.
- **User Story 4 (P2)**: Starts after Phase 2; uses credential state and token integration from US2.
- **User Story 5 (P2)**: Starts after Phase 2; uses service-account policy and credential authentication from US1/US2.
- **User Story 6 (P2)**: Starts after Phase 2; lifecycle, reporting, and policy flows integrate with records created by US1–US5.

### Parallel Opportunities

- In Phase 2, T003 and T004 can proceed in parallel after migration design is agreed; T002 itself precedes implementation that consumes schema.
- In US1, T006, T008, T009, T010, and T011 are separate components after T005's account contract is established; route work T007 depends on T005 and T006.
- In US2, T014, T015, and T016 can proceed in parallel after credential contracts are stable; T012 precedes T013.
- In US3, T019 and T020 can proceed in parallel with the core pairing service/controller once their response contract is fixed.
- In US4, T025 and T026 can proceed in parallel with background delivery implementation after T021's attempt contract is stable.
- In US5, T032 and T033 are separate Settings surfaces; scan authorization and file operations should complete before route integration is validated.
- In US6, T039 can proceed alongside core audit/report work after the UI contract is settled.

## Parallel Example: User Story 1

```text
Task: T006 Implement manager assignment validation and manager-removal handling
Task: T008 Reject password and interactive login flows for service accounts
Task: T009 Add the Settings management UI
Task: T010 Expose service-account metadata in provisioning responses
Task: T011 Update sharing recipient discovery
```

## Parallel Example: User Story 5

```text
Task: T027 Implement recipient badge and folder settings
Task: T028 Implement scan policy and recipient authorization
Task: T032 Add recipient profile controls
Task: T033 Add manager scan-policy controls
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): create/convert, assign managers, enforce passwordless login, and expose service-account discovery.
3. Independently validate the US1 criterion: the assigned ordinary manager can manage only that account, while account creation/conversion and normal sharing behavior work.

### Incremental Delivery

1. Deliver US1 as the managed-account foundation.
2. Add US2 for ordinary credential and group-access management.
3. Add US3 and US4 for device provisioning and managed integration delivery.
4. Add US5 for recipient-owned scanning.
5. Add US6 for full lifecycle, audit, and reporting.

Each story has its own independent test criterion above. The complete live-instance walkthrough is in `quickstart.md`.

## Notes

- Every implementation task names its code and automated-coverage paths; tests are attached to the behavior they protect.
- `[P]` marks work in separate files that can proceed without an incomplete task dependency.
- Tasks citing `data-model.md` use its canonical field rules; constraint details are not duplicated here.
- Service-account credentials use existing app-password scope semantics and normal group/share/file permissions, as specified in `research.md` and `plan.md`.
- After adding a PHP file, run `build/autoloaderchecker.sh`.
