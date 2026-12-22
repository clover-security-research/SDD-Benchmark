<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks for Service Accounts

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), [validation guide](quickstart.md)

**Conventions** Repository-relative paths identify existing or proposed files. Proposed filenames are task-planning choices. Field citations use the conceptual entity and field names in the data model. Tasks marked [P] may run concurrently within the examples below after their prerequisites are ready.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable HTTPS instance, SMTP sink, TLS receiver, job runner, controlled clock fixtures and PostgreSQL workers using `specs/001-service-accounts/quickstart.md`, `autotest.sh` and `package.json`.

## Phase 2 — Foundational

- [X] T002 [P] Add policy and role unit tests for defaults, feature and delivery switches, lifetime boundaries and account isolation in `tests/lib/User/ServiceAccountPolicyTest.php`.
- [X] T003 [P] Add portable shared identity, manager and credential storage with indexed ownership and native-token lookup in `core/Migrations/Version36000Date20261209000000.php`. Implement the following definitions from `data-model.md`: `Service account.Existing UID`, `Service account.description`, `Service account.enabled state`, `Service account.origin`, `Service account.creation/conversion time`, `Service account.authorization generation`, `Manager assignment.Service UID`, `Manager assignment.subject kind`, `Manager assignment.user UID or group ID`, `Manager assignment.assigned by and at`, `Credential.Stable ID`, `Credential.native token ID`, `Credential.account UID`, `Credential.label`, `Credential.issuer`, `Credential.scope snapshot`, `Credential.capability flags`, `Credential.source`, `Credential.device label`, `Credential.requested lifetime`, `Credential.issue/expiry times`, `Credential.last-use time/IP`, `Credential.generation`, and `Credential.reminder marker`.
- [X] T004 Implement shared classification, role evaluation and policy persistence in `lib/private/User/ServiceAccountPolicy.php`, including current group eligibility and Settings delegation. Implement `Policy.Feature/delivery switches`, `Policy.max lifetime`, `Policy.eligible manager groups` and `Policy.delegated admin permission` per `data-model.md`.
- [ ] T005 [P] Define typed post-commit service lifecycle events with non-secret payloads in `lib/public/User/Events/ServiceAccountLifecycleEvent.php` and wire Activity and enabled audit listeners in `apps/settings/lib/Listener/ServiceAccountActivityListener.php` and `apps/admin_audit/lib/Listener/ServiceAccountAuditListener.php`. Cover redaction and event routing in `apps/admin_audit/tests/Listener/ServiceAccountAuditListenerTest.php`.
- [ ] T006 Implement the common service identity guard and apply it to web, alternate and client-assisted login, reset and password writes in `lib/private/User/Session.php`, `core/Controller/LoginController.php`, `core/Controller/LostController.php`, `core/Controller/ClientFlowLoginV2Controller.php` and `apps/provisioning_api/lib/Controller/UsersController.php`. Test bypass paths and classification when the feature is off in `tests/lib/User/ServiceAccountLoginTest.php`.

## Phase 3 — US1 Create and delegate a service account (P1)

**Goal** Create a managed, shareable non-interactive identity and delegate ordinary access management.

**Independent test** Create with an eligible manager, verify the notice and share recipient metadata, then add and remove group-derived access while an outsider is denied management.

- [ ] T007 [P] [US1] Test list, create, details, reassignment, access, membership, disable, delete and policy OCS authorization and error paths in `apps/provisioning_api/tests/Controller/ServiceAccountAdministrationTest.php`.
- [ ] T008 [P] [US1] Test badge/filter and management UI permissions in `apps/settings/src/sections/account-management/ServiceAccounts.spec.ts` and eligible recipient metadata in `apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php`.
- [ ] T009 [US1] Implement passwordless local creation, uniqueness, eligible assignment and live role resolution, manager notices and subject cleanup, direct folder-share inspection, existing group permission checks, disablement and ordinary deletion in `lib/private/User/ServiceAccountManager.php`. Apply `Service account.Existing UID`, `Service account.origin`, `Service account.enabled state`, `Service account.authorization generation` and `Manager assignment.subject kind` from `data-model.md`. Emit account, assignment, membership and disablement events and alert admins on last effective manager loss.
- [ ] T010 [US1] Register delegation and wire list/create/details, manager assignments, access/groups, disable/delete and policy routes into `apps/provisioning_api/appinfo/routes.php`, `apps/provisioning_api/lib/Controller/ServiceAccountsController.php` and `apps/settings/lib/Settings/Admin/ServiceAccountDelegation.php`. Enforce caller role and account scope before mutations.
- [ ] T011 [P] [US1] Add Service badge, filter, creation, manager and access views, lifecycle actions and instance policy controls in `apps/settings/src/sections/account-management/ServiceAccounts.vue` and `apps/settings/src/sections/account-management/serviceAccounts.ts`, wired into `apps/settings/src/sections/account-management/views/UserManagement.vue`.
- [ ] T012 [P] [US1] Return service badge, display name and description after existing eligibility filters in `lib/private/Collaboration/Collaborators/UserPlugin.php` and `apps/files_sharing/lib/Controller/ShareesAPIController.php`, and render them in the common sharee option at `apps/files_sharing/src/components/SharingInput.vue` wherever user sharing is supported.

## Phase 4 — US2 Issue, renew and cut off access (P1)

**Goal** Issue, inventory, renew, rotate and revoke native app passwords within service policy.

**Independent test** Issue a scoped credential, exercise allowed and denied DAV/OCS requests, then verify expiry, renewal, rotation, revocation and account disablement against warmed authentication state.

- [ ] T013 [P] [US2] Test credential OCS role matrix, inventory, no-store issuance, renewal, revocation and existing self-rotation contract in `apps/provisioning_api/tests/Controller/ServiceAccountCredentialsTest.php`.
- [ ] T014 [P] [US2] Test native scope, lifetime and next-request denial including warmed caches and sessions in `tests/lib/Authentication/Token/ServiceCredentialTest.php`. Cover reminder timing, deduplication and secret-free payloads in `tests/Core/BackgroundJobs/ServiceCredentialReminderTest.php`.
- [ ] T015 [US2] Implement native issuance and inventory, usage tracking, capped renewal preserving the verifier, self-rotation preserving scope and capabilities, and atomic revocation in `lib/private/Authentication/Token/ServiceCredentialManager.php`. Apply `Credential.scope snapshot`, `Credential.capability flags`, `Credential.requested lifetime`, `Credential.issue/expiry times`, `Credential.last-use time/IP`, and `Credential.generation` from `data-model.md`. Expose secrets once and emit post-commit lifecycle events.
- [ ] T016 [US2] Enforce native scope, current service state, token generation, expiry and request purpose at native token and session boundaries in `lib/private/Authentication/Token/Manager.php` and `lib/private/User/Session.php`. Attach the existing app-password self-rotation operation in `core/Controller/AppPasswordController.php`; invalidate warmed state after revoke or disable.
- [ ] T017 [P] [US2] Add credential inventory, issue, renew and revoke routes with account and role checks to `apps/provisioning_api/appinfo/routes.php` and `apps/provisioning_api/lib/Controller/ServiceAccountCredentialsController.php`.
- [ ] T018 [P] [US2] Wire the Credentials tab and one-time secret display into Accounts in `apps/settings/src/sections/account-management/ServiceAccountCredentials.vue` and `apps/settings/src/sections/account-management/ServiceAccounts.vue`.
- [ ] T019 [P] [US2] Register the expiry reminder job and deliver manager email and notifications in `core/BackgroundJobs/ServiceCredentialReminder.php` and `core/Migrations/Version36000Date20261209004000.php` using `Credential.reminder marker` per `data-model.md`. Reschedule on renewal/rotation and issue immediate notices for credentials with at most seven days remaining.

## Phase 5 — US3 Pair devices on site (P1)

**Goal** Pair each device with its own revocable credential.

**Independent test** Redeem a two-slot code twice with distinct labels, deny the third device, verify fifth-attempt notification and replacement, and reconcile inventory after one-slot and 50-slot concurrency trials.

- [ ] T020 [P] [US3] Test printable and sessionless pairing contracts, opaque denial, leading zeroes, expiry, replacement, throttling and rollback in `apps/provisioning_api/tests/Controller/ServiceAccountPairingTest.php`.
- [ ] T021 [P] [US3] Add PostgreSQL shared-address concurrency and inventory reconciliation scenarios for mixed valid/invalid requests, one slot and 60 requests for 50 slots in `build/integration/features/service-account-pairing.feature`.
- [ ] T022 [US3] Create pairing storage and transactional code lifecycle in `core/Migrations/Version36000Date20261209001000.php` and `lib/private/User/ServiceAccountPairing.php`. Enforce `Pairing.One row per service UID`, `Pairing.generation`, `Pairing.keyed code verifier`, `Pairing.expiry`, `Pairing.device limit`, `Pairing.success and wrong-attempt counters` and `Pairing.terminal reason` per `data-model.md`. Commit the slot and native credential together and publish successful and failed pairing audit and one exhaustion notice after commit. Remove pairing state on account deletion.
- [ ] T023 [P] [US3] Wire manager code creation/replacement and rate-limited sessionless redemption in `apps/provisioning_api/appinfo/routes.php` and `apps/provisioning_api/lib/Controller/ServiceAccountPairingController.php` using default scope and the instance maximum.
- [ ] T024 [P] [US3] Wire printable pairing and one-action replacement into Accounts in `apps/settings/src/sections/account-management/ServiceAccountPairing.vue` and `apps/settings/src/sections/account-management/ServiceAccounts.vue`.

## Phase 6 — US4 Convert an account already in use (P1)

**Goal** Convert an eligible personal account while retaining its UID and working device access.

**Independent test** Convert a user with files, shares, groups, app passwords and an interactive session. Verify retained access and inventory, deny interactive authentication and revoke a retained token.

- [ ] T025 [P] [US4] Test conversion eligibility, rollback, retained scopes/expiry, interactive invalidation and OCS permissions in `tests/lib/User/ServiceAccountConversionTest.php` and `apps/provisioning_api/tests/Controller/ServiceAccountConversionTest.php`.
- [ ] T026 [P] [US4] Test CLI exit codes and UID, files, shares, membership and access continuity in `tests/Core/Command/User/ConvertToServiceTest.php` and `build/integration/features/service-account-conversion.feature`.
- [ ] T027 [US4] Implement atomic in-place conversion and post-commit session cleanup in `lib/private/User/ServiceAccountConversion.php`, `lib/private/User/Database.php` and `lib/private/Authentication/Token/ServiceCredentialManager.php`. Reject ineligible backends, admins and incompatible encryption. Apply `Service account.origin`, `Service account.creation/conversion time` and `Credential.issue/expiry times` per `data-model.md`, remove password material, invalidate interactive grants and emit conversion audit.
- [ ] T028 [P] [US4] Wire instance-admin conversion to Accounts and OCS in `apps/settings/src/sections/account-management/ServiceAccountConversion.vue`, `apps/settings/src/sections/account-management/ServiceAccounts.vue`, `apps/provisioning_api/appinfo/routes.php` and `apps/provisioning_api/lib/Controller/ServiceAccountsController.php`.
- [ ] T029 [P] [US4] Register `occ user:convert-to-service` in `core/register_command.php` using the shared conversion service from `core/Command/User/ConvertToService.php`.

## Phase 7 — US5 Receive scheduled credential replacements (P2)

**Goal** Deliver synthetic tests and scheduled replacements to approved receivers with traceable handoff.

**Independent test** Test an approved destination, simulate failure then acknowledgment, check old and new credential validity and inspect sanitized history. Repeat through the retry deadline and with cancellation in flight.

- [ ] T030 [P] [US5] Test destination, test-delivery and history contracts, own-account capability, delegated read access and independent policy switches in `apps/provisioning_api/tests/Controller/ServiceAccountDeliveryTest.php`.
- [ ] T031 [P] [US5] Test webhook payloads, receiver enforcement, retry, deadlines, redaction, acknowledgment and cancellation with controlled clock and transport fixtures in `tests/lib/Authentication/Token/ServiceCredentialDeliveryTest.php` and `build/integration/features/service-account-delivery.feature`.
- [ ] T032 [P] [US5] Add portable storage in `core/Migrations/Version36000Date20261209002000.php` implementing `Destination and approval.One destination per account`, `Destination and approval.URL`, `Destination and approval.approval reference`, `Destination and approval.generation`, and `Rotation and attempts.Credential and destination generation`, `Rotation and attempts.rotation ID`, `Rotation and attempts.encrypted staged material`, `Rotation and attempts.issuance/expiry`, `Rotation and attempts.lease`, `Rotation and attempts.retry deadline`, `Rotation and attempts.attempt timestamps`, `Rotation and attempts.sanitized receiver`, `Rotation and attempts.status/error`, `Rotation and attempts.duration`, and `Rotation and attempts.excerpt` per `data-model.md`.
- [ ] T033 [P] [US5] Implement `Policy.approved receiver records`, `Destination and approval.canonical endpoint` and `Destination and approval.permitted addresses` per `data-model.md` in `lib/private/Http/Client/ServiceAccountReceiver.php`. Revalidate actual receiver each send via authenticated HTTPS, enforce certificate and host verification, and reject redirects and unsupported proxy paths.
- [ ] T034 [US5] Implement due scheduling, durable lease, staged inactive replacements, stable retry payload, sanitized attempts and generation-checked acknowledgment in `core/BackgroundJobs/ServiceCredentialRotation.php` and `lib/private/Authentication/Token/ServiceCredentialDelivery.php` following the Receiver Webhook contract and the Rotation and attempts transitions in `data-model.md`. Register the job in `core/Migrations/Version36000Date20261209002000.php`. Schedule from issuance/rotation, preserve the old expiry and notify managers on terminal failure.
- [ ] T035 [US5] Wire expiry, renewal, self-rotation, revoke, disable/delete, switch and destination/approval changes to prevent stale handoffs and remove delivery history on account deletion in `lib/private/Authentication/Token/ServiceCredentialManager.php`, `lib/private/User/ServiceAccountManager.php` and `lib/private/User/ServiceAccountPolicy.php`.
- [ ] T036 [P] [US5] Wire receiver approval and delivery read, configure, synthetic test and history endpoints in `apps/provisioning_api/appinfo/routes.php`, `apps/provisioning_api/lib/Controller/ServiceAccountsController.php` and `apps/provisioning_api/lib/Controller/ServiceAccountDeliveryController.php`.
- [ ] T037 [P] [US5] Add destination configuration, synthetic test and attempt history in `apps/settings/src/sections/account-management/ServiceAccountDelivery.vue` and `apps/settings/src/sections/account-management/ServiceAccounts.vue`.

## Phase 8 — US6 Receive and retrieve my scans (P2)

**Goal** Deliver a scan to a verified recipient and provide gated recent scans and Print again.

**Independent test** Confirm a recipient, upload a PDF and check Files and Activity. List five of six eligible scans, retrieve one, and verify cross-recipient, stale-session and unrelated-file denial.

- [ ] T038 [P] [US6] Test scan policy and device contracts, including opaque challenge responses, single use, no-store, no metadata disclosure, and per-operation account, device and recipient authorization, in `apps/provisioning_api/tests/Controller/ServiceAccountScanPolicyTest.php` and `apps/files/tests/Controller/ServiceScansControllerTest.php`.
- [ ] T039 [P] [US6] Test private badge reads/writes, owned folders, collisions, partial upload recovery, provenance, five-item ordering and preview/content gating in `tests/lib/Accounts/ServiceScanProfileTest.php`, `apps/files/tests/Service/ServiceScanStorageTest.php` and `build/integration/features/service-account-scans.feature`.
- [ ] T040 [P] [US6] Add portable scan tables in `core/Migrations/Version36000Date20261209003000.php` implementing `Challenge and recipient session.Opaque verifier`, `Challenge and recipient session.recipient UID`, `Challenge and recipient session.account UID`, `Challenge and recipient session.device credential and generation`, `Challenge and recipient session.timestamps and state`, `Scan provenance.Recipient UID`, `Scan provenance.source account UID`, `Scan provenance.storage/file identity`, `Scan provenance.containing folder ID` and `Scan provenance.delivered time` per `data-model.md`.
- [ ] T041 [P] [US6] Implement `Scan policy and profile.Account enablement and group restrictions`, `Scan policy and profile.private badge lookup keyed to recipient`, and `Scan policy and profile.owned folder ID preference` per `data-model.md` in `apps/files/lib/Service/ServiceScanPolicy.php` and `lib/private/Accounts/AccountManager.php`. Wire private badge editing for subject and instance admin and folder choice in `apps/settings/src/components/ServiceScanBadge.vue` and `apps/files/src/components/ServiceScanFolder.vue`.
- [ ] T042 [US6] Implement neutral challenge creation, authenticated browser confirmation, single exchange, device-bound lease and exit in `apps/files/lib/Service/ServiceScanAuthorization.php` and `apps/files/templates/service-scan-confirm.php`. Apply `Challenge and recipient session.timestamps and state` per `data-model.md` and recheck eligibility on each operation.
- [ ] T043 [US6] Implement authorized exclusive uploads, provenance reconciliation, recent list, preview and original bytes using Files APIs in `apps/files/lib/Service/ServiceScanStorage.php`. Apply `Scan provenance.storage/file identity`, `Scan provenance.containing folder ID` and `Scan policy and profile.owned folder ID preference` per `data-model.md` and emit attributed recipient Activity after committed delivery.
- [ ] T044 [P] [US6] Wire the device endpoints and authenticated CSRF-protected approval in `apps/files/appinfo/routes.php` and `apps/files/lib/Controller/ServiceScansController.php` using the Scan Device contract and gated preview references.
- [ ] T045 [P] [US6] Wire the scan-policy route and Account settings with group selection in `apps/provisioning_api/appinfo/routes.php`, `apps/provisioning_api/lib/Controller/ServiceAccountsController.php` and `apps/settings/src/sections/account-management/ServiceAccountScanPolicy.vue`.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T046 [P] Test all six aggregate families, transition deduplication, histogram estimates and identifier-free output in `tests/lib/User/ServiceAccountMetricsTest.php`.
- [ ] T047 [P] Document administration and conversion, installer pairing, and receiver delivery and rotation in `docs/service-accounts.md` and link live scenarios from `specs/001-service-accounts/quickstart.md`.
- [ ] T048 Implement local aggregate reporting for FR-022 from committed transitions in `lib/private/User/ServiceAccountMetrics.php` and `core/Command/User/ServiceAccountReport.php`. Implement `Usage aggregates.Time bucket`, `Usage aggregates.approved metric dimension`, and `Usage aggregates.count or histogram bucket` per `data-model.md`. Include new/converted mix, credential counts and issuance mix, first-pair median, delivery and automatic rotation rates, daily scans and Print again usage.
- [ ] T049 Run targeted PHPUnit, integration and frontend tests, `build/autoloaderchecker.sh` and live acceptance from `specs/001-service-accounts/quickstart.md`. Check ordinary users and shares across supported contexts, enabled audit and Activity, and every next-request rejection with warmed state.
- [ ] T050 Run design-partner validation and record aggregate results for SC-001 through SC-006 using `specs/001-service-accounts/quickstart.md` and `docs/service-accounts.md`. Use the January 14 accounts/credentials/pairing and February 4 delivery/scanning milestones ahead of the February 18 feature freeze.

## Dependencies and parallel execution

Setup precedes foundational work. T002 and T003 can start together, T004 follows T003, and T005 and T006 can proceed together after T004. Complete the foundation before story integration. US1 provides managed identities. US2 adds the credential lifecycle used by US3, US4, US5 and US6. Those four stories share this prerequisite and can validate with distinct fixtures. Sequence shared edits to routes, account components, and credential lifecycle files to avoid conflicts. Complete story integrations before final validation and trial reporting.

| Story | Parallel example |
|---|---|
| US1 | T007 and T008 test separate surfaces. After T010, run T011 and T012 together. |
| US2 | T013 and T014 draft separate tests. After T016, run T017, T018 and T019 together. |
| US3 | T020 and T021 cover separate test suites. After T022, run T023 and T024 together. |
| US4 | T025 and T026 cover separate test suites. After T027, run T028 and T029 together. |
| US5 | T030–T033 use separate files. After T035, run T036 and T037 together. |
| US6 | T038–T041 use separate files. After T043, run T044 and T045 together. |

## Implementation strategy

The MVP is US1 after the shared foundation. Validate identity creation, delegation and sharing first. Add US2 and US3 for the first device rollout, then exercise US4 against existing installations. Validate US5 and US6 separately before combining them in the later rollout. Discuss the cross-subsystem design with maintainers before implementation and keep the increments reviewable.
