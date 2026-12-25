<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Tasks: Service Accounts

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] permits concurrent work within the indicated batch. Write failing behavioral coverage first for every changed branch, including ordinary-user regressions. Apply the interface rules for callers, responses and privacy throughout. Translate UI and messages. Each mutation must record applicable FR-24 events and FR-25 measurements through T006. Model citations use the table's descriptive field names.

## Phase 1: Setup

- [X] T001 Check the disposable environment and baseline suites in specs/001-service-accounts/quickstart.md, including separate PostgreSQL workers, HTTPS, cron, mail and test hub.
- [X] T002 Prepare reusable local users, section delegate, groups, scoped clients and controllable clock in tests/lib/ServiceAccounts/Fixture.php.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Cover upgrade defaults, unique keys, rollback, concurrent revision conflicts and event replay in tests/lib/ServiceAccounts/StorageTest.php.
- [X] T004 [P] Cover denied interactive flows, suspension, cached credentials and ordinary login in tests/lib/ServiceAccounts/AccessTest.php.
- [X] T005 Create portable additive schema, indexes and cleanup relations for all records in core/Migrations/Version36000Date20261225120000.php without converting users. Implement revision-first transactions with fresh authority and time on retry in lib/private/ServiceAccounts/Store.php per data-model.md Account.revision.
- [X] T006 Implement transactional recording, deduplicated post-commit dispatch and local measurements in lib/private/ServiceAccounts/Events.php per data-model.md Event and totals.event ID, Event and totals.actor, Event and totals.subject UID, Event and totals.type, Event and totals.timestamp, Event and totals.safe metadata, Event and totals.dispatch state, Event and totals.Daily counters and Event and totals.first-pair delay samples.
- [ ] T007 Wire and test FR-24 audiences, redaction and translated event rendering in apps/settings/lib/Activity/ServiceAccounts.php and apps/admin_audit/lib/Listener/ServiceAccounts.php via both apps' lib/AppInfo/Application.php registrations.
- [X] T008 Implement atomic configuration validation and absent-key defaults in lib/private/ServiceAccounts/Policy.php per data-model.md Policy.Singleton versioned config, Policy.enabled, Policy.delivery enabled, Policy.eligible GIDs and Policy.maxDays.
- [X] T009 Enforce persistent service identity checks before password creation, writes, reset, remembered or interactive login and client grants in lib/private/User/Database.php, lib/private/User/Session.php, core/Controller/LostController.php, core/Controller/ClientFlowLoginController.php and core/Controller/ClientFlowLoginV2Controller.php even when suspended or settings is disabled.
- [X] T010 Require live policy, enabled identity, current provider pointer, generation, deadline and native grants on every service authentication including cache hits in lib/private/Authentication/Token/PublicKeyTokenProvider.php. Reject untracked credentials and preserve ordinary users.

**Checkpoint** Verify guards and rollback before exposing service creation.

## Phase 3: User Story 1 - Assign responsibility and folder access (P1, MVP)

**Goal** Delegate setup while limiting routine control to authorized people.
**Independent test** Create with a named manager, verify notification, change group access and retain direct sharing. Confirm unrelated users see public metadata only.

### Tests

- [X] T011 [P] [US1] Exercise policy boundaries, account CRUD within this story, manager and group routes, role matrix, owner loss and privileged membership denial in tests/Core/Controller/ServiceAccountsControllerTest.php.
- [ ] T012 [P] [US1] Cover visibility, picker, badge and filtering in apps/settings/src/ServiceAccounts.spec.ts and sharee privacy in apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php.

### Implementation

- [X] T013 [US1] Resolve section delegates separately from current eligible managers and validate assignments in lib/private/ServiceAccounts/Authority.php per data-model.md Assignment.UID, Assignment.user/group kind and Assignment.principal ID.
- [X] T014 [US1] Implement passwordless local creation, ownership updates and scoped lists with native groups and direct shares in lib/private/ServiceAccounts/Accounts.php per data-model.md Account.Local UID, Account.description, Account.origin, Account.createdAt, Account.Display name, Account.enabled flag, Account.files and Account.groups.
- [X] T015 [US1] Reconcile user/group deletion, membership, eligibility, conversion and disablement in lib/private/ServiceAccounts/OwnerListener.php registered in lib/private/Server.php. Remove stale assignments, notify new managers and alert admins and delegates on loss of the last manager.
- [X] T016 [US1] Apply sharing and membership authority before group changes via lib/private/ServiceAccounts/Membership.php and apps/provisioning_api/lib/Controller/UsersController.php including Accounts edits.
- [X] T017 [US1] Implement policy, list/create/detail, managers and group OCS routes in core/Controller/ServiceAccountsController.php with cursor pagination, session protection and operation-specific authorization.
- [X] T018 [P] [US1] Register delegable admin and personal pages in apps/settings/appinfo/info.xml and build policy, assignment, account details and sharing group picker controls in apps/settings/src/ServiceAccounts.vue.
- [X] T019 [P] [US1] Expose public flag and description in apps/provisioning_api/lib/Controller/UsersController.php and apps/files_sharing/lib/Controller/ShareesAPIController.php. Add Accounts filter and badge in apps/settings/src/sections/account-management/components/UserList.vue and render badge, name and description across sharing picker consumers in apps/files_sharing/src/.

## Phase 4: User Story 2 - Replace shared passwords and stop access (P1)

**Goal** Preserve working integrations through conversion and control each credential.
**Independent test** Convert two scoped DAV clients, compare access, reject interactive sessions, renew at expiry, revoke one and disable all.

### Tests

- [ ] T020 [P] [US2] Test conversion, inventory, issuance, renewal, revocation, disable/delete and existing rotation contracts including wrong callers in tests/Core/Controller/ServiceTokensTest.php and CLI results in tests/Core/Command/ConvertServiceTest.php.
- [ ] T021 [P] [US2] Cover encrypted storage refusal, atomic rollback, cached DAV access, exact cutoffs, reminders and cleanup in tests/lib/ServiceAccounts/CredentialsTest.php and build/integration/features/serviceAccounts.feature.
- [X] T022 [P] [US2] Test scope defaults, unknown history, one-time reveal and role-specific actions in apps/settings/src/ServiceTokens.spec.ts.

### Implementation

- [X] T023 [US2] Implement stable inventory and successful-use tracking including provider integration in lib/private/ServiceAccounts/Inventory.php per data-model.md Credential.Stable ID, Credential.UID, Credential.active provider ID, Credential.generation, Credential.name, Credential.origin, Credential.creator, Credential.createdAt, Credential.device, Credential.code ID, Credential.lastUse, Credential.lastIP, Credential.historical completeness flag and Credential.grants.
- [X] T024 [US2] Implement named issuance with native TokenScopes validation, capped renewal, full revocation and rotation in lib/private/ServiceAccounts/Credentials.php per data-model.md Credential.lifetime seconds, Credential.expiresAt, Credential.rotatedAt and Credential.nextRotation. Preserve renewable rows in lib/private/Authentication/Token/TokenCleanupJob.php.
- [ ] T025 [US2] Lock and preflight local identity, owners, storage and session support in lib/private/ServiceAccounts/Conversion.php. Atomically inventory permanent clients with bounded deadlines, clear embedded passwords, invalidate sessions, preserve native data and evict caches after commit.
- [X] T026 [US2] Implement immediate disable, suspension and native deletion cleanup in lib/private/ServiceAccounts/Accounts.php including invitations, all provider versions, leases, delivery data and history while retaining independent evidence per data-model.md Account.disabledAt.
- [X] T027 [US2] Register scheduled checks in core/AppInfo/Application.php and implement immediate and scheduled in-app/email expiry notices plus independent recurring reviews in lib/private/ServiceAccounts/ReminderJob.php per data-model.md Credential.reminder deadline sent and Account.reviewDue.
- [X] T028 [US2] Expose admin conversion in core/Command/User/ConvertService.php registered in core/register_command.php and implement convert, tokens, renew, revoke, disable and delete routes in core/Controller/ServiceAccountsController.php with one-time no-store issuance.
- [X] T029 [US2] Bind native rotation to the calling credential only in core/Controller/AppPasswordController.php preserving response compatibility, associations, scopes and history.
- [X] T030 [US2] Add conversion to apps/settings/src/sections/account-management/components/Users/EditUserDialog.vue and mount apps/settings/src/ServiceTokens.vue in both service views with full inventory, default unrestricted choice first, one-time reveal, one-click renewal and authorized lifecycle controls.
- [X] T031 [US2] Document policy, assignment recovery, conversion preflight, reminders, suspension, deletion and coordinated rollback in docs/service-accounts/admin.md.

## Phase 5: User Story 3 - Connect a floor of devices (P1)

**Goal** Pair devices with a bounded printable invitation.
**Independent test** Race three devices for two places, revoke independently and verify fifth cumulative failure closes only its code.

### Tests

- [X] T032 [P] [US3] Test codes and public pair contracts, count limits, generic errors, replacement, exact expiry and same-network isolation in tests/Core/Controller/PairingTest.php.
- [X] T033 [P] [US3] Race independent PostgreSQL workers against allocation, failure, replacement and disablement in tests/lib/ServiceAccounts/PairingConcurrencyTest.php including 50 distinct successes.

### Implementation

- [X] T034 [US3] Generate secure printable invitations and replace atomically in lib/private/ServiceAccounts/Invitations.php per data-model.md Account.sole current ID, Invitation.ID, Invitation.UID, Invitation.keyed code digest, Invitation.createdAt, Invitation.expiresAt and Invitation.capacity.
- [X] T035 [US3] Serialize failure persistence and successful device issuance with current default grants and cap in lib/private/ServiceAccounts/Pairing.php. Erase closed verifiers and notify on exhaustion per data-model.md Invitation.used, Invitation.failures, Invitation.firstSuccessAt and Invitation.closedReason.
- [X] T036 [US3] Implement protected codes and public pair routes in core/Controller/PairingController.php with independent native throttling, device validation and no-store responses.
- [X] T037 [US3] Add and test printable server, UID, code, remaining places, expiry and one-click replacement in apps/settings/src/ServiceAccounts.vue and apps/settings/src/ServiceAccounts.spec.ts.
- [X] T038 [US3] Write printable setup, verification and replacement instructions in docs/service-accounts/installer.md.

## Phase 6: User Story 4 - Keep integrations running through rotation (P2)

**Goal** Activate replacements only after acknowledged delivery.
**Independent test** Recover after a two-hour outage with stable retries, then verify cancellation and one alert after a day of failure.

### Tests

- [ ] T039 [P] [US4] Test own-summary, delivery settings, sample, history, scoped caller denial, global switch and outbound trust rules in tests/Core/Controller/DeliveryTest.php.
- [ ] T040 [P] [US4] Simulate deadlines, redirects, duplicate workers, late acknowledgements, cancellation races, retry identity, redaction and terminal alerts in tests/lib/ServiceAccounts/DeliveryTest.php.

### Implementation

- [X] T041 [US4] Validate and version registration and clearing in lib/private/ServiceAccounts/Destinations.php per data-model.md Account.destination URL, Account.setter and Account.destination version. Cancel outstanding work on changes.
- [X] T042 [US4] Implement approved HTTPS POST with pinned checked addresses, explicit internal trust, per-hop validation and shared timeout in lib/private/ServiceAccounts/DeliveryClient.php following contracts/interfaces.md for redirects, synthetic samples and payloads.
- [X] T043 [US4] Capture bounded, sanitized history before storage in lib/private/ServiceAccounts/History.php per data-model.md Attempt.ID, Attempt.UID/time index, Attempt.test or rotation, Attempt.credential ID, Attempt.destination, Attempt.status or normalized failure, Attempt.elapsed ms and Attempt.sanitized response prefix.
- [X] T044 [US4] Prepare inactive replacements with ICrypto and stable event identifiers in lib/private/ServiceAccounts/Delivery.php per data-model.md Pending delivery.credential ID, Pending delivery.generation, Pending delivery.destination version, Pending delivery.inactive provider ID, Pending delivery.ciphertext and Pending delivery.proposed expiry.
- [X] T045 [US4] Register nonparallel dispatcher and bounded opaque-ID workers in core/AppInfo/Application.php, lib/private/ServiceAccounts/Dispatcher.php and lib/private/ServiceAccounts/DeliveryJob.php. Implement 30-day scheduling and contract backoff per data-model.md Pending delivery.firstAttempt, Pending delivery.nextAttempt, Pending delivery.attempt count, Pending delivery.lease ID and Pending delivery.leaseUntil.
- [X] T046 [US4] Revalidate state before and after unlocked network calls in lib/private/ServiceAccounts/Delivery.php. Promote atomically on 2xx using preparation time, preserve predecessor expiry on failure, cancel stale leases on lifecycle changes and suppress exhausted cycles after cleanup and alert.
- [X] T047 [US4] Add restricted integration summary and delivery registration, sample and history routes in core/Controller/ServiceAccountsController.php. Build and test escaped history, setter and controls in apps/settings/src/Delivery.vue and apps/settings/src/Delivery.spec.ts.
- [X] T048 [US4] Document trust configuration, sample, staging, deduplication, retry, activation, self-rotation and short lifetimes in docs/service-accounts/integrator.md.

## Phase 7: User Story 5 - Collect and reprint a scan (P2)

**Goal** Limit delivery and reprint to the current eligible recipient's folder.
**Independent test** Upload by username and badge, compare newest five and print bytes, then move a file or exclude the person and confirm denial.

### Tests

- [ ] T049 [P] [US5] Test scanning policy and all four device routes for scope, ambiguous identity, eligibility, stale nodes and binary responses in tests/Core/Controller/ScanningTest.php.
- [ ] T050 [P] [US5] Cover lazy folder creation, missing custom folders, collisions, quota, partial writes, sorting and recipient Activity in apps/files/tests/Service/ScansTest.php.
- [X] T051 [P] [US5] Cover private badge editing and exposure warning before folder save in apps/settings/src/Badge.spec.ts and apps/files/src/views/FilesAppSettings.spec.ts.

### Implementation

- [X] T052 [US5] Implement private recipient lookup and preference cleanup in lib/private/ServiceAccounts/Recipients.php per data-model.md Recipient.UID, Recipient.private badge string, Recipient.keyed normalized lookup and Recipient.selected folder ID.
- [X] T053 [US5] Wire owner/admin private profile editing in apps/settings/lib/Controller/PersonalSettingsController.php and apps/settings/src/Badge.vue plus owner-only folder selection and pre-existing file warning in apps/files/lib/Controller/ApiController.php and apps/files/src/views/FilesAppSettings.vue.
- [X] T054 [US5] Implement manager/admin scanning settings in apps/settings/src/ServiceAccounts.vue and core/Controller/ScanningController.php per data-model.md Account.scanEnabled and Account.allowed scan GIDs.
- [X] T055 [US5] Enforce live credential, operation grant, account policy, unique enabled human and current owned folder on each request in lib/private/ServiceAccounts/ScanAccess.php. Require direct children for file reads.
- [ ] T056 [US5] Implement single-component upload, lazy /Scans creation, exclusive suffix retries, quota and failure cleanup in apps/files/lib/Service/Scans.php. Attribute actor, filename and destination in recipient Activity.
- [X] T057 [US5] Implement newest five by descending mtime then ID, metadata, IPreview and print streaming in apps/files/lib/Service/Scans.php. Wire upload, recent, preview and print in core/Controller/ScanningController.php with body-only identifiers, no-store binary responses and safe failure when Files is unavailable.
- [X] T058 [US5] Document recipient verification, session clearing, folder exposure and device-side printing in docs/service-accounts/integrator.md.

## Phase 8: Polish and cross-cutting concerns

- [ ] T059 Verify admin-only metrics, empty denominators and the full event/audience ledger against scripted records in tests/Core/Controller/ServiceMetricsTest.php and build/integration/features/serviceAccounts.feature.
- [X] T060 Implement GET /metrics in core/Controller/ServiceAccountsController.php backed by lib/private/ServiceAccounts/Metrics.php with plan.md origin counts, paired share, median first success delay, delivery and rotation ratios and UTC daily uploads and prints.
- [X] T061 Run build/autoloaderchecker.sh after new PHP files, verify registration, SPDX and translations, then run SQLite, PostgreSQL, controller, authentication, sharing, Files, DAV and Vitest suites from specs/001-service-accounts/quickstart.md.
- [ ] T062 Execute specs/001-service-accounts/quickstart.md on fresh and upgraded live fixtures. Record human guide trials, SC-01–06 thresholds, 50-worker pairing, 140-device recovery, 100 deliveries, deletion and evidence reconciliation before submission.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 for the January 14 beta. US2 also unlocks US4 and US5 independently for February 4. All stories → final verification before February 18. Serialize edits to shared controllers, registration and Vue hosts. Run each story's independent check before proceeding.

## Parallel examples by story

| Story | Concurrent tasks |
| --- | --- |
| US1 | T011 and T012, then T018 and T019 after T017 |
| US2 | T020, T021 and T022 |
| US3 | T032 and T033 |
| US4 | T039 and T040 |
| US5 | T049, T050 and T051 |

## Implementation strategy

Discuss architecture with maintainers before coding. Review US1 as the ownership MVP on a disposable instance. Complete credential controls and pairing before beta distribution. Run applicable evidence and live checks at each milestone, including SC-01 revocation after US2. Split delivery and scanning reviews by subsystem and reconcile the full ledger before freeze.
