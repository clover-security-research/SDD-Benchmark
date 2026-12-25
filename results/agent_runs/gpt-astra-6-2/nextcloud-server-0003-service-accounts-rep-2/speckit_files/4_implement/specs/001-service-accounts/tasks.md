---
description: "Implementation tasks for Nextcloud 36 Service Accounts"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Service Accounts

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [live validation](quickstart.md).

Paths are repository-relative. New class and component paths are proposed implementation locations. Model citations use the record and field descriptions in the logical model. Follow the full interface contract for each route, including caller, error, pagination, cache and browser mutation rules. Add unit coverage for changed logic in each slice. Write story tests first and verify they fail for the intended behavior. A parallel marker applies within the indicated phase after its prerequisites.


## Phase 1: Setup

Establish a reproducible baseline for the five acceptance journeys.

- [X] T001 Prepare clean-install and version-35 upgrade fixtures, SQLite/PostgreSQL test configurations and live DAV, SMTP, cron and HTTPS fixtures following `specs/001-service-accounts/quickstart.md`. Confirm existing user login and DAV work before introducing the feature.

## Phase 2: Foundation

Complete these shared policy, identity and event primitives before exposing story routes.

- [ ] T002 [P] Implement portable UID-keyed account, manager and audience storage in `core/Migrations/Version36000Date20261225000000.php`. Preserve native ownership and index assignment lookups. Implement the [data-model.md](data-model.md) definitions for `Account.local UID`, `Account.description`, `Account.new/converted origin`, `Account.lifecycle state`, `Account.creation actor/time`, `Account.review due date`, `Account.default validated scope`, `Account.scan enabled flag`, `Account.audience mode`, `Account.UID/group`. Implement the [data-model.md](data-model.md) definitions for `Manager.account`, `Manager.principal type`, `Manager.principal ID`, `Manager.assignment time/actor`.
- [ ] T003 [P] Implement typed configuration and clean-install/upgrade default tests in `lib/private/User/ServiceAccountPolicy.php` and `tests/lib/User/ServiceAccountPolicyTest.php`. Implement the [data-model.md](data-model.md) definitions for `Instance policy.feature enabled`, `Instance policy.delivery enabled`, `Instance policy.maximum lifetime`, `Instance policy.manager eligibility`, `Instance policy.grantable group IDs`, `Instance policy.administrator-approved receiver routes`, `Instance policy.resolved address rules`.
- [ ] T004 [P] Build the transactional event outbox and idempotent dispatch to native consumers in `core/Migrations/Version36000Date20261225000001.php` and `lib/private/User/ServiceAccountEvents.php`. Test rollback, retry and redaction in `tests/lib/User/ServiceAccountEventsTest.php`. Implement the [data-model.md](data-model.md) definitions for `Operational events and aggregates.transactional event ID`, `Operational events and aggregates.delivery status`, `Operational events and aggregates.deduplication keys`, `Operational events and aggregates.completed rotations by source`, `Operational events and aggregates.terminal delivery outcome`, `Operational events and aggregates.first-pair latency`, `Operational events and aggregates.daily deliveries`, `Operational events and aggregates.print retrievals`.
- [ ] T005 Implement live actor/target checks in `lib/private/User/ServiceAccountAccess.php` with a role matrix in `tests/lib/User/ServiceAccountAccessTest.php`. Distinguish section delegation, eligible effective managers, instance admins, grantable groups and scoped same-account integrations. Keep policy administration available during feature suspension.

## Phase 3: US1 — Give the warehouse team ownership (P1)

**Goal** Give an eligible person control of an identifiable local service account. **Independent test** Create as delegate, verify manager notification, inspect a direct folder share and change group-derived access. Repeat against an unmanaged account and a privileged group and verify denial.

- [ ] T006 [P] [US1] Cover account/policy CRUD permissions, manager reconciliation, unauthorized child lookups and group grants in `apps/settings/tests/Controller/ServiceAccountsControllerTest.php`.
- [ ] T007 [P] [US1] Add warehouse acceptance cases in `build/integration/features/serviceAccountsOwnership.feature` and picker/Accounts component cases in `apps/settings/src/views/ServiceAccounts.spec.ts`, including filter-before-pagination and ordinary sharees.
- [ ] T008 [US1] Create passwordless local accounts atomically and manage typed assignments in `lib/private/User/ServiceAccountManager.php`. Validate unique UID and eligible named person, notify newly effective managers after commit and reconcile deletion, membership and policy changes with alerts to both admin audiences when the last manager disappears.
- [ ] T009 [US1] Fence service identities from interactive login, session restoration, both Login Flow v2 completion paths, password reset and alternate password setters in `lib/private/User/Session.php`, `core/Service/LoginFlowV2Service.php` and `core/Controller/LostController.php`. Cover normal users and passwordless accounts in `tests/lib/User/SessionTest.php`.
- [ ] T010 [US1] Expose policy, inventory/detail, create, assignment, disable and admin-only normal deletion in `apps/settings/lib/Controller/ServiceAccountsController.php` and `apps/settings/appinfo/routes.php`. Fence admission before cleanup and use idempotent deletion listeners as later slices add child records.
- [ ] T011 [US1] Register delegated section and implement admin policy/Accounts and personal manager screens in `apps/settings/lib/Settings/Admin/ServiceAccounts.php` and `apps/settings/src/views/ServiceAccounts.vue`. Wire direct-share inventory, scoped group picker and server-paged Service filter into the existing views.
- [ ] T012 [US1] Implement direct incoming folder queries and authorized idempotent native membership edits in `apps/settings/lib/Controller/ServiceAccountGroupsController.php`. Show owner, sharer and folder, preserve direct shares, and emit membership, manager and account lifecycle Activity/audit/notification events per FR-21/24/25.
- [ ] T013 [US1] Filter before pagination in `apps/provisioning_api/lib/Controller/UsersController.php`. Enrich native user results in `lib/private/Collaboration/Collaborators/UserPlugin.php` and render badge/description in `apps/files_sharing/src/components/SharingInput.vue` and all consumers of these results, including public and embedded pickers where applicable. Preserve native share IDs.

## Phase 4: US2 — Replace a shared password and control every credential (P1)

**Goal** Preserve existing integrations while giving managers control over each credential. **Independent test** Convert a fixture with files, shares and two app passwords. Check DAV after backend revalidation, deny interactive access, then issue, renew, restrict and revoke one token independently and disable the account.

- [ ] T014 [P] [US2] Cover token contract, conversion preflight, rollback/retry and review boundaries in `apps/settings/tests/Controller/ServiceAccountTokensControllerTest.php`; exercise cached admission, self-rotation and ordinary users in `tests/lib/Authentication/Token/ServiceAccountTokenTest.php`.
- [ ] T015 [P] [US2] Cover Accounts and CLI conversion, old browser sessions, reset and Login Flow v2, legacy DAV and read-only PUT denial in `build/integration/features/serviceAccountCredentials.feature`. Cover scope defaults, unknown history and one-time display in `apps/settings/src/components/ServiceAccountTokens.spec.ts`.
- [ ] T016 [US2] Map logical credentials to native tokens in `core/Migrations/Version36000Date20261225000002.php` and `lib/private/Authentication/Token/ServiceAccountTokens.php`. Preserve complete native scope, record usage on authentication and distinguish never-used from unknown. Implement the [data-model.md](data-model.md) definitions for `Credential.logical ID`, `Credential.account UID`, `Credential.active native permanent token`, `Credential.optional staged token`, `Credential.display name`, `Credential.origin`, `Credential.optional code generation`, `Credential.device name`, `Credential.creator`, `Credential.creation`, `Credential.lifetime`, `Credential.effective expiry`, `Credential.last use/IP`, `Credential.rotation time`, `Credential.generation`, `Credential.state`, `Credential.native scope and validity`, `Credential.unknown indicator`.
- [ ] T017 [US2] Enforce admission on DAV/OCS, native token minting, validation and cache hits in `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `lib/private/User/Session.php`. Apply feature, account, review, expiry and generation gates on every request. Make suspension reversible, invalidate grants immediately on disable/delete.
- [ ] T018 [US2] Implement serialized, idempotent conversion in `lib/private/User/ServiceAccountConversion.php`. Preflight local backend, privilege, storage continuity and manager, adopt permanent tokens in place with capped deadlines, clear backend password material, invalidate temporary/remember-me/reset/approval grants and fence concurrent login or issuance. Preserve files, shares and memberships and audit committed conversion.
- [ ] T019 [US2] Expose one conversion service through admin Accounts, OCS and registered `core/Command/User/ServiceAccountConvert.php` with the command and manager argument in `specs/001-service-accounts/contracts/interfaces.md`.
- [ ] T020 [US2] Implement named issuance, paged inventory, renewal, revocation and review in `apps/settings/lib/Controller/ServiceAccountTokensController.php`. Extend `core/Controller/AppPasswordController.php` for atomic self-rotation. Preserve logical identity and scope, cap refreshed lifetimes, serialize generation changes and audit/emit lifecycle events.
- [ ] T021 [US2] Add token inventory/actions and independent account review to `apps/settings/src/components/ServiceAccountTokens.vue`. Show complete FR-06 metadata, full scope first and selected, and a new secret once. Schedule deduplicated seven-day token and review reminders by notification and email in `apps/settings/lib/BackgroundJob/ServiceAccountReminders.php`.

## Phase 5: US3 — Install a floor of copiers (P1)

**Goal** Issue independently revocable device credentials from one printed sheet. **Independent test** Race three devices behind one address for two slots, verify exactly two distinct credentials, then exhaust a fresh code with five errors and replace it.

- [ ] T022 [P] [US3] Test print/replace and public pairing contracts, expired/closed/unknown refusals and manager notices in `apps/settings/tests/Controller/ServiceAccountPairingControllerTest.php`.
- [ ] T023 [P] [US3] Race mixed failures, slot claims, disablement and replacement over separate database connections in `tests/lib/Authentication/Token/ServiceAccountPairingTest.php`. Include capacity 50 and rollback after failed token creation.
- [ ] T024 [US3] Persist invitations and current-generation pointer in `core/Migrations/Version36000Date20261225000003.php`. Generate a secure random printable value and retain only its server-keyed verifier. Implement the [data-model.md](data-model.md) definitions for `Pairing invitation.generation ID`, `Pairing invitation.account UID`, `Pairing invitation.server-keyed verifier`, `Pairing invitation.creation`, `Pairing invitation.expires`, `Pairing invitation.allowance`, `Pairing invitation.used count`, `Pairing invitation.failures`, `Pairing invitation.first successful pairing time`, `Pairing invitation.closed reason`. Implement the [data-model.md](data-model.md) definitions for `Account.current generation pointer`.
- [ ] T025 [US3] Implement atomic generation checks, durable wrong-entry counters and slot-plus-token commit in `lib/private/Authentication/Token/ServiceAccountPairing.php`. Issue with device name, account default scope and policy maximum. Close once, notify on exhaustion, audit success/failure, attribute devices and latency, and clean up on deletion.
- [ ] T026 [US3] Expose manager/admin issue/replace and anonymous TLS pair routes in `apps/settings/lib/Controller/ServiceAccountPairingController.php`. Apply abuse controls alongside code-local limits. Add one-time printable installer instructions and public device-name entry in `apps/settings/src/components/ServiceAccountPairing.vue`.

## Phase 6: US4 — Keep the scanner hub supplied with current tokens (P2)

**Goal** Deliver replacements to the approved receiver while enforcing the original handover deadline. **Independent test** Switch the hub from 503 to 204, confirm one cutover, then leave it down for 24 hours and verify denial and one failure notice even with a late worker.

- [ ] T027 [P] [US4] Test destination, sample and paged history contracts, scope, approval and redaction in `apps/settings/tests/Controller/ServiceAccountDeliveryControllerTest.php`.
- [ ] T028 [P] [US4] Test separate-connection worker races, stale acknowledgements, lease recovery, deadline admission and revocation using controlled time in `tests/lib/Authentication/Token/ServiceAccountHandoverTest.php`.
- [ ] T029 [US4] Add portable versioned receiver, handover and attempt storage with due indexes in `core/Migrations/Version36000Date20261225000004.php`. Implement the [data-model.md](data-model.md) definitions for `Destination.account UID`, `Destination.canonical HTTPS receiver`, `Destination.configuration version`, `Destination.registering actor/time`, `Destination.enabled state`. Implement the [data-model.md](data-model.md) definitions for `Handover.logical credential`, `Handover.generation`, `Handover.old and staged native IDs`, `Handover.destination version`, `Handover.encrypted retry secret`, `Handover.stable delivery ID`, `Handover.due/start`, `Handover.cutoff`, `Handover.next attempt`, `Handover.worker lease`, `Handover.terminal result`, `Handover.attempt number`. Implement the [data-model.md](data-model.md) definitions for `Attempt.handover or test ID`, `Attempt.attempt number`, `Attempt.time`, `Attempt.sanitized destination`, `Attempt.status or connection error category`, `Attempt.duration`, `Attempt.redacted response prefix`, `Attempt.credential`.
- [ ] T030 [US4] Build approved HTTPS delivery in `lib/private/Http/Client/ServiceAccountReceiver.php`. Pin validated addresses per hop, verify TLS, manually follow up to three approved redirects within one ten-second deadline, omit unrelated headers and bound/redact diagnostics before persistence. Test private routes, redirects, timeout and encoded echoes in `tests/lib/Http/Client/ServiceAccountReceiverTest.php`.
- [ ] T031 [US4] Implement staged generation admission and terminal transitions in `lib/private/Authentication/Token/ServiceAccountHandover.php` and integrate with the native provider. Enforce earliest old-token cutoff without cron, reject staged use until ack, cancel on revocation or destination change, wipe retry material and clean history on deletion.
- [ ] T032 [US4] Register bounded indexed 30-day rotation work in `apps/settings/lib/BackgroundJob/ServiceAccountDelivery.php`. Lease and record each attempt before sending outside locks, recover interrupted attempts, retry one stable payload on increasing intervals, commit only current 2xx acknowledgements and stop at 24 hours. Recheck policy/review and emit rotation, failure and notification events once.
- [ ] T033 [US4] Expose own-account registration/detail, immediate sample test and paged history to authorized actors in `apps/settings/lib/Controller/ServiceAccountDeliveryController.php`; wire manager/admin controls and recovery feedback in `apps/settings/src/components/ServiceAccountDelivery.vue`. Disable queued and sample sends when delivery is off; audit receiver changes.

## Phase 7: US5 — Receive and reprint a ward scan (P2)

**Goal** Deliver scans to the identified person and allow confirmed, session-bound reprinting. **Independent test** Alternate two recipients at one copier, verify the newest five in each folder and reject stale selections, moved files and out-of-group recipients.

- [ ] T034 [P] [US5] Cover session, confirmation, policy, upload/list/preview/content contracts and denials in `apps/settings/tests/Controller/ServiceAccountScanControllerTest.php`, including ambiguous identity and changing group membership.
- [ ] T035 [P] [US5] Cover quota, concurrent duplicate names, first-upload rollback, rename/move and recipient switching in `build/integration/features/serviceAccountScans.feature`. Exercise folder choice and signed-in confirmation in `apps/files/src/components/ScanFolder.spec.ts`.
- [ ] T036 [US5] Persist preferences, device sessions and selections in `core/Migrations/Version36000Date20261225000005.php`. Implement the [data-model.md](data-model.md) definitions for `Recipient preferences.local UID`, `Recipient preferences.private badge`, `Recipient preferences.indexed normalized lookup`, `Recipient preferences.folder node ID`. Implement the [data-model.md](data-model.md) definitions for `Scan session.opaque ID`, `Scan session.device credential ID`, `Scan session.account`, `Scan session.recipient UID`, `Scan session.state`, `Scan session.creation`, `Scan session.expiry`, `Scan session.current session per device`, `Scan session.idle`, `Scan session.absolute limit`, `Scan session.selection`.
- [ ] T037 [US5] Expose private badge editing to owner/admin and recipient-owned folder choice in `apps/settings/src/components/ServiceAccountBadge.vue` and `apps/files/src/components/ScanFolder.vue`. Wire personal profile, admin Accounts and Files settings persistence, keep badges out of discovery and translate the folder setting label.
- [ ] T038 [US5] Implement manager/admin scan policy, unique local identity resolution, device session creation/switch/end and signed-in matching-person confirmation in `apps/settings/lib/Controller/ServiceAccountScanController.php`. Wire audience controls and recipient confirmation showing device/account in `apps/settings/src/components/ServiceAccountScan.vue`. Recheck live policy, audience, device binding, scope and timeouts for every operation.
- [ ] T039 [US5] Implement Files node upload/list/thumbnail/stream in `apps/files/lib/Service/ServiceAccountScans.php` and wire session routes. Atomically suffix collisions, respect quota, clean empty request-created /Scans on failure, preserve invalid explicit choices. Bind newest-five selections to confirmed session, live owner and immediate folder, emit recipient Activity and count successful scan/print actions. End sessions on disable/delete.

## Phase 8: Polish and cross-cutting verification

Validate the integrated release and deliver operator and installer guidance.

- [ ] T040 [P] Verify committed event projections and implement SC-06 metrics in `lib/private/OpenMetrics/Exporters/ServiceAccounts.php` through native OpenMetrics; test counts, medians, fractions excluding samples, daily scans and reprints in `tests/lib/OpenMetrics/Exporters/ServiceAccountsTest.php`. Check FR-24/25 event audiences, actor/UID and secret masking including `apps/admin_audit/lib/AppInfo/Application.php`.
- [ ] T041 [P] Supply administrator policy/conversion guidance, printable installer guide and integration samples for idempotent acknowledgement, self-rotation and terminal recovery using the registered settings help views in `apps/settings/src/components/ServiceAccountHelp.vue`.
- [ ] T042 Regenerate affected OCS/OpenAPI descriptions, run `build/autoloaderchecker.sh`, SQLite/PostgreSQL PHPUnit and Behat suites, changed Vue tests and clean-install/35-upgrade checks. Resolve failures before live validation per `specs/001-service-accounts/quickstart.md`.
- [ ] T043 Execute all six exercises in `specs/001-service-accounts/quickstart.md` on disposable live Nextcloud. Verify sub-minute pairing, 50 identifiable devices, 140 recovered deliveries, review suspension and account cleanup. Record measured outcomes and contributor retest steps for submission.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3, US4 and US5 → final verification. US4 and US5 can use manually issued tokens. Neither requires pairing or the other P2 story. Serialize edits to shared route registration, authorization and UI entry points when integrating slices.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T006 controller tests and T007 warehouse/UI scenarios |
| US2 | T014 lifecycle tests and T015 conversion/client scenarios |
| US3 | T022 endpoint tests and T023 database races |
| US4 | T027 registration contract tests and T028 worker races |
| US5 | T034 session contract tests and T035 Files/client scenarios |

## Implementation strategy

Demonstrate US1 after phases 1–3 as the ownership MVP. Add US2 and US3 for the January 14 device beta, validating each story at its independent checkpoint. Integrate US4 and US5 for February 4. Run the complete cross-client and design-partner exercises before February 18 freeze. Follow the plan’s maintainer discussion and separate review slices before implementation.
