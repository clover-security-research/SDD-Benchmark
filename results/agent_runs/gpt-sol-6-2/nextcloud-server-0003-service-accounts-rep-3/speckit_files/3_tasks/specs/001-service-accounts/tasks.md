<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

---
description: "Implementation tasks for Nextcloud 36 Service Accounts"
---

# Tasks — Service Accounts

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/service-accounts.md), and [quickstart](quickstart.md).

Paths in tasks are repository-relative unless they link to feature documents. New implementation filenames and migration placement below are planning choices. Use the repository's existing test harness, DBAL, OCS and Settings conventions. Write each story's tests before implementing its behavior and confirm they fail for the expected reason. Shared prerequisites are tested in Phase 2.

## Phase 1 — Setup

- [ ] T001 Prepare the SQLite and PostgreSQL harness using `composer.json` and `autotest.sh`, the Vue and Playwright harness using `package.json` and `tests/playwright/README.md`, and the disposable HTTPS instance with cron, captured mail and a controlled TLS receiver described in [quickstart.md](quickstart.md).

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Add policy default, bounds, upgrade and lowering tests in `tests/Core/Service/ServiceAccountPolicyTest.php`.
- [ ] T003 [P] Add persistence and atomic lifecycle revision tests for SQLite and PostgreSQL in `tests/Core/Service/ServiceAccountStoreTest.php`.
- [ ] T004 Add portable identity, manager, credential and lifecycle work tables and indexes in `core/Migrations/Version36000Date20261209000000.php` and their DBAL persistence in `core/Service/ServiceAccountStore.php`. Implement the [data-model.md](data-model.md) definitions for `Service account.UID`, `Service account.display name`, `Service account.description`, `Service account.enabled flag`, `Service account.created/converted timestamp`, `Service account.default scope`, `Service account.lifecycle revision`, `Manager assignment.Account UID`, `Manager assignment.typed UID or GID`, `Manager assignment.assignment timestamp`, `Manager assignment.assigner`, `Credential.Stable inventory ID`, `Credential.account UID`, `Credential.current app-password row ID`, `Credential.scope and dedicated delivery/scan grants`, `Credential.name`, `Credential.issuer`, `Credential.issued timestamp`, `Credential.recorded lifetime`, `Credential.expires-at`, `Credential.last use/IP`, `Credential.source`, `Credential.optional device name`, and `Credential.lifecycle revision`.
- [ ] T005 [P] Implement instance configuration in `core/Service/ServiceAccountPolicy.php` per [data-model.md](data-model.md) fields `Policy and lifecycle work.Enabled by default` (feature enabled), `Policy and lifecycle work.maximum` (maximum lifetime), `Policy and lifecycle work.eligible manager group list` and `Policy and lifecycle work.delivery enabled by default` (delivery enabled).
- [ ] T006 Implement typed post-commit events and durable, deduplicated notification work in `core/Service/ServiceAccountLifecycle.php` and `core/BackgroundJobs/ServiceAccountNotifications.php` per [data-model.md](data-model.md) fields `Policy and lifecycle work.operation ID`, `Policy and lifecycle work.actor`, `Policy and lifecycle work.subject`, `Policy and lifecycle work.time`, and `Policy and lifecycle work.safe metadata`. Cover retry and rollback behavior in `tests/Core/Service/ServiceAccountLifecycleTest.php`.

## Phase 3 — US1 Create and delegate a service account (P1, MVP)

**Goal** — Administrators provision local service identities and managers control credentials and folder access.

**Independent test** — Create a service account with an eligible named manager and a manager group, share a folder, and use a scoped token over DAV. Verify denial outside the scope and after revocation or disablement. Convert a backup account and confirm UID, access and eligible app-password continuity.

- [ ] T007 [P] [US1] Test account, policy, state, groups, conversion and token OCS contracts and role boundaries in `tests/Core/Controller/ServiceAccountsControllerTest.php`. Exercise same-account minimum self detail, hidden resources, forbidden mutations, pagination and secret-once responses.
- [ ] T008 [P] [US1] Test service authentication cutoffs, existing client rotation, scope and grants, password and MFA login paths, remembered sessions, both interactive client flows and password reset in `tests/lib/User/ServiceAccountAuthenticationTest.php` and `tests/Core/Controller/AppPasswordControllerTest.php`.
- [ ] T009 [P] [US1] Test eligibility, independent group authority, orphan transitions, policy lifetime changes, deduped notices, UID-preserving conversion with eligible tokens and encryption preflight and rollback in `tests/Core/Service/ServiceAccountServiceTest.php` and `tests/Core/Service/ServiceAccountConversionTest.php`.
- [ ] T010 [P] [US1] Test Accounts create, filter and conversion, Personal inventory and sharing search across authenticated and applicable public and embedded contexts in `tests/playwright/e2e/service-accounts.spec.ts`.
- [ ] T011 [US1] Implement centralized actor and group authorization, dedicated delegated-settings permission, create, list, read, manager reassignment, state changes, group mutations and normal user deletion integration in `core/Service/ServiceAccountService.php` and `lib/private/User/Manager.php`. Resolve effective managers live, remove deleted direct assignments and notify both administrator roles once per orphan transition. Use lifecycle revisions and cleanup extensible to pairing, delivery and scan records.
- [ ] T012 [US1] Implement issue, inventory, renew, revoke and shared rotation primitives in `core/Service/ServiceCredentialService.php` and `lib/private/Authentication/Token/PublicKeyTokenProvider.php`. Apply authoritative bounds, cancellation and expiry under concurrency, preserve existing scope semantics, and enqueue term-based email and in-product reminders. Bind reminders to the canonical `Credential.expires-at` in [data-model.md](data-model.md).
- [ ] T013 [US1] Apply service credential checks in `lib/private/User/Session.php` and enforce interactive denial throughout `core/Controller/LoginController.php`, `core/Controller/ClientFlowLoginController.php`, `core/Controller/ClientFlowLoginV2Controller.php` and `core/Controller/LostController.php`. Extend `core/Controller/AppPasswordController.php` for atomic service self-rotation with the existing response shape.
- [ ] T014 [US1] Implement transactional conversion in `core/Service/ServiceAccountConversion.php`. Preflight local identity and encryption, preserve UID, supported key access and eligible token hashes/scopes with earlier expiry, clear password-dependent payload and invalidate interactive sessions and pending enrollment. Return actionable remediation for incompatible encryption. Wire the same operation to `core/Command/User/ConvertToService.php` and `core/register_command.php`.
- [ ] T015 [US1] Add account, group, policy, conversion and token OCS actions in `core/Controller/ServiceAccountsController.php` and `core/routes.php`. Enforce request authority before mutations and the contract's pagination, UTC, opaque-ID and no-store rules.
- [ ] T016 [P] [US1] Add authorized Service metadata to `lib/private/Collaboration/Collaborators/UserPlugin.php` and render it in the sharing picker through `apps/files_sharing/src/components/SharingInput.vue`. Preserve existing visibility and consumer compatibility.
- [ ] T017 [P] [US1] Add Accounts badge, filter, admin actions, conversion and group controls in `apps/settings/src/sections/account-management/ServiceAccounts.vue` and instance policy in `apps/settings/lib/Settings/Admin/ServiceAccounts.php`. Integrate with existing Accounts and delegated settings registration.
- [ ] T018 [P] [US1] Add managed accounts, direct shares, memberships, group controls and token inventory/actions in `apps/settings/src/sections/service-accounts/ManagedAccounts.vue` and `apps/settings/lib/Settings/Personal/ServiceAccounts.php`, including one-time credential display.
- [ ] T019 [P] [US1] Wire manager assignment, orphan and term reminders to Notifications and Mail in `core/Service/ServiceAccountNotifier.php`, and wire US1 lifecycle events to `apps/settings/lib/Activity/Provider.php` and `apps/admin_audit/lib/AppInfo/Application.php` according to FR-024. Test payload redaction and recipient selection in `tests/Core/Service/ServiceAccountNotifierTest.php`.

## Phase 4 — US2 Pair a device (P1)

**Goal** — Managers issue printable setup codes and installers receive a distinct credential per enrolled device.

**Independent test** — Pair three devices concurrently against a two-place code. Confirm two distinct credentials and denial for the third. Verify replacement, expiry, exhaustion and a 50-device cohort behind one NAT.

- [ ] T020 [P] [US2] Test pairing-code and public pair OCS contracts, no-store issuance, generic failures and throttle responses in `tests/Core/Controller/ServiceAccountPairingControllerTest.php`.
- [ ] T021 [P] [US2] Test generation replacement, exact expiry, concurrent slot and failure counts, shutdown, single exhaustion notice and cross-account abuse controls alongside a valid shared-address cohort in `tests/Core/Service/ServiceAccountPairingTest.php`.
- [ ] T022 [US2] Add pairing storage in `core/Migrations/Version36000Date20261209000001.php` and `core/Service/ServiceAccountPairingStore.php` per [data-model.md](data-model.md) fields `Pairing code.Account UID`, `Pairing code.generation`, `Pairing code.keyed code verifier`, `Pairing code.created/expiry timestamps`, `Pairing code.capacity`, `Pairing code.used slots`, `Pairing code.failed count`, and `Pairing code.optional first-paired timestamp`.
- [ ] T023 [US2] Implement generation replacement, account and cross-account throttling via existing brute-force controls, atomic slot claim and token issue with account default scope and policy maximum, exhaustion notification and account cleanup in `core/Service/ServiceAccountPairing.php`.
- [ ] T024 [US2] Expose authorized issue/status and public pairing in `core/Controller/ServiceAccountPairingController.php` and `core/routes.php`.
- [ ] T025 [P] [US2] Implement printable setup details, capacity/status and one-action replacement in `apps/settings/src/sections/service-accounts/PairingCode.vue` and mount it in `apps/settings/src/sections/service-accounts/ManagedAccounts.vue`. Test the flow in `tests/playwright/e2e/service-account-pairing.spec.ts`.
- [ ] T026 [P] [US2] Deliver exhaustion notices and pairing events to `core/Service/ServiceAccountNotifier.php`, `apps/settings/lib/Activity/Provider.php` and `apps/admin_audit/lib/AppInfo/Application.php` per FR-024, with coverage for secret-free success and failure records in `tests/Core/Service/ServiceAccountPairingEventsTest.php`.

## Phase 5 — US3 Rotate credentials without downtime (P2)

**Goal** — An authorized operator selects an approved receiver and devices rotate through temporary outages.

**Independent test** — Approve a test receiver, send a sample, fail delivery and recover within the retry window. Confirm stable retry payloads and predecessor cutoff at acknowledgment or original expiry, and verify ordinary device credentials cannot manage delivery.

- [ ] T027 [P] [US3] Test approval, selection, test-send and history contracts and grants in `tests/Core/Controller/ServiceAccountDeliveryControllerTest.php`.
- [ ] T028 [P] [US3] Test HTTPS approval, approved private receiver, connection and redirect validation, redacted bounded history and non-authenticating samples using a controlled receiver in `tests/Core/Service/ServiceAccountReceiverTest.php`.
- [ ] T029 [P] [US3] Test staged authentication, due and retry boundaries, worker leases, stable payloads, expiry, cancellation, late acknowledgments and races with manual credential mutations in `tests/Core/Service/ServiceAccountRotationTest.php`.
- [ ] T030 [US3] Add approval, destination, indexed pending work and attempt history storage in `core/Migrations/Version36000Date20261209000002.php` and `core/Service/ServiceAccountDeliveryStore.php` per [data-model.md](data-model.md) fields `Destination approval.Approval ID`, `Destination approval.canonical HTTPS URL`, `Destination approval.approved address constraints`, `Destination approval.verification timestamp`, `Destination approval.approving admin`, `Destination approval.approval state/revision`, `Account destination.Account UID`, `Account destination.approval ID`, `Account destination.revision`, `Pending rotation.Delivery UUID`, `Pending rotation.inventory ID and expected revision`, `Pending rotation.destination revision`, `Pending rotation.staged app-password row and encrypted bearer`, `Pending rotation.new expiry`, `Pending rotation.start/deadline`, `Pending rotation.next due`, `Pending rotation.lease`, `Pending rotation.state`, `Delivery attempt.Delivery ID`, `Delivery attempt.account UID`, `Delivery attempt.destination`, `Delivery attempt.time`, `Delivery attempt.status or failure category`, `Delivery attempt.duration`, `Delivery attempt.safe response excerpt`, and `Delivery attempt.test flag`.
- [ ] T031 [P] [US3] Implement receiver verification and sending in `core/Service/ServiceAccountReceiver.php` using `IClientService`. Recheck per-hop approval, pin validated addresses with TLS hostname verification, support expressly approved private hubs and bound redirects. Sanitize response capture against the `Delivery attempt.safe response excerpt` definition in [data-model.md](data-model.md).
- [ ] T032 [US3] Implement approved destination selection, revocation and account-scoped test/history operations in `core/Service/ServiceAccountDelivery.php`, then add the approval and account delivery OCS actions in `core/Controller/ServiceAccountDeliveryController.php` and `core/routes.php`.
- [ ] T033 [US3] Implement bounded indexed sweeps and rotation state transitions in `core/BackgroundJobs/RotateServiceCredentials.php` and `core/Service/ServiceAccountRotation.php`. Stage an immediately eligible replacement, reuse the same encrypted payload through increasing-delay retries for up to 24 hours, and promote on 2xx only while revisions remain current. Integrate eligibility and cancellation in `core/Service/ServiceCredentialService.php` and `core/Service/ServiceAccountService.php` for expiry, disablement, deletion, destination changes, revoke and concurrent credential mutations. Purge staged material at terminal transitions.
- [ ] T034 [P] [US3] Add admin approval and authorized manager selection, immediate test and safe paginated history in `apps/settings/src/sections/service-accounts/DeliverySettings.vue` and the admin/personal Settings views. Exercise the flows in `tests/playwright/e2e/service-account-delivery.spec.ts`.
- [ ] T035 [P] [US3] Wire terminal failure notices and delivery/rotation events per FR-024 in `core/Service/ServiceAccountNotifier.php`, `apps/settings/lib/Activity/Provider.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Test one terminal notice and safe event content in `tests/Core/Service/ServiceAccountDeliveryEventsTest.php`.

## Phase 6 — US4 Send scans to the person at a shared device (P2)

**Goal** — Paired devices deliver scans to a verified human and retrieve only that human's eligible recent deliveries.

**Independent test** — Confirm a device challenge in the recipient's browser, upload six scans and place an unrelated file in the folder. List five eligible deliveries, preview and retrieve one, then confirm denial after group removal and for an unrelated file.

- [ ] T036 [P] [US4] Test scan-settings, challenges, proof/exchange, list/upload, thumbnail and content contracts in `tests/Core/Controller/ServiceAccountScanControllerTest.php`. Include wrong human, ambiguous identifier, exact expiry, replay, cross-account use, token replacement and current group eligibility.
- [ ] T037 [P] [US4] Test scan provenance, owned/default/custom folder handling, name collisions, quota, write compensation, latest-five filtering before limit and isolated preview and retrieval in `tests/Core/Service/ServiceAccountScanFilesTest.php`.
- [ ] T038 [P] [US4] Test private badge visibility, browser sign-in and confirmation, and owned folder settings in `tests/playwright/e2e/service-account-scans.spec.ts`.
- [ ] T039 [US4] Add indexed scan settings, badge, proof/session and provenance persistence in `core/Migrations/Version36000Date20261209000003.php` and `core/Service/ServiceAccountScanStore.php` per [data-model.md](data-model.md) fields `Service account.Scan configuration`, `Badge identifier.Local human UID`, `Badge identifier.private normalized exact lookup`, `Badge identifier.protected value`, `Scan challenge/session.Opaque verifier`, `Scan challenge/session.recipient UID when resolved`, `Scan challenge/session.service UID`, `Scan challenge/session.token inventory ID and generation`, `Scan challenge/session.expiry`, `Scan challenge/session.proof status`, `Scan challenge/session.exchange status`, `Scan delivery.Delivery ID`, `Scan delivery.recipient and service UID`, `Scan delivery.file ID`, `Scan delivery.storage and parent identity`, and `Scan delivery.delivery timestamp`.
- [ ] T040 [P] [US4] Implement validation and storage of optional owned folder identity in per-user configuration through `apps/files/lib/Settings/ScanFolder.php` per [data-model.md](data-model.md) fields `Scan folder preference.Recipient UID` and `Scan folder preference.optional owned folder identity`. Register the Files settings picker in `apps/files/src/components/ScanFolderPicker.vue`.
- [ ] T041 [US4] Implement manager scan policy, private badge lookup, opaque challenges, existing human login/MFA with CSRF-protected confirmation, and single-use exchange in `core/Service/ServiceAccountScanAccess.php` and `core/Controller/ServiceAccountScanVerificationController.php`. Enforce current recipient and device eligibility on every scan operation per `Scan challenge/session.expiry` and `Scan challenge/session.token inventory ID and generation` in [data-model.md](data-model.md), and register verification routes in `core/routes.php`.
- [ ] T042 [US4] Implement streamed upload with quota and file locking, provenance and write compensation, current folder validation, latest-five listing and shared preview/retrieval eligibility in `core/Service/ServiceAccountScanFiles.php`. Write recipient Activity with service identity and filename through `apps/settings/lib/Activity/Provider.php`.
- [ ] T043 [US4] Expose scan settings and device endpoints in `core/Controller/ServiceAccountScanController.php` and `core/routes.php`; refuse unauthorized requests before resolving file content or writing files.
- [ ] T044 [P] [US4] Wire owner/admin-only badge editing and account scan settings in `apps/settings/src/sections/profile-contact/PrivateBadge.vue`, `apps/settings/lib/Controller/PrivateBadgeController.php` and `apps/settings/src/sections/service-accounts/ScanSettings.vue`. Keep badge values out of ordinary profile, search and sharing responses.

## Phase 7 — Polish and cross-cutting validation

- [ ] T045 [P] Implement and test instance-local aggregate rollout reporting in `core/Service/ServiceAccountRolloutMetrics.php` and `tests/Core/Service/ServiceAccountRolloutMetricsTest.php` for all FR-025 measures. Record only safe data and count successful authorized content retrievals for Print again.
- [ ] T046 [P] Write administrator, pairing and receiver/integration release guides in `specs/001-service-accounts/administrator-guide.md`, `specs/001-service-accounts/device-pairing-guide.md` and `specs/001-service-accounts/integration-guide.md`. Document permission boundaries, conversion and encryption remediation, receiver deduplication and rotation cutoffs.
- [ ] T047 Run targeted SQLite and PostgreSQL suites via `autotest.sh`, frontend checks via `package.json`, Playwright via `tests/playwright/README.md` and `build/autoloaderchecker.sh` for new PHP files. Review migrations from an existing instance and manually verify auth, access checks, log redaction and SPDX headers.
- [ ] T048 Execute [quickstart.md](quickstart.md) live, including 50-client pairing, 140-token rotation recovery, cutoff races, encrypted conversion where configured and the two 10-person pilot scenarios. Capture success criteria SC-001–006 and FR-025 evidence in `specs/001-service-accounts/validation-results.md`, including contributor verification and any scenarios pending a live fixture or pilot.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US4
                       └───────→ US3
All stories → Polish and release validation
```

US1 delivers the shared token and account lifecycle. US2 consumes it and supplies paired credentials for US4. US3 can use manually issued credentials from US1. Shared files such as `core/routes.php`, event providers and Personal settings composition require coordinated edits. Apply story migrations in timestamp order at integration.

### Parallel execution examples

| Story | Tasks that can proceed together |
| --- | --- |
| US1 | T007–T010 cover contracts, authentication, behavior and browser flows in separate test files. After T015, T016–T019 can proceed in separate implementation files. |
| US2 | T020 and T021 cover the request contract and pairing state respectively. After T024, T025 and T026 can proceed together. |
| US3 | T027–T029 cover contract, transport and rotation behavior separately. After T033, T034 and T035 can proceed together. |
| US4 | T036–T038 cover the API, file service and browser flows separately. T040 can proceed alongside proof/session implementation. |

## Implementation strategy

Use US1 as the minimum demo with account delegation, sharing, credential lifecycle and conversion. Deliver US1 and US2 for the January 14, 2027 design-partner beta. Follow with US3 and US4 for the February 4 milestone and complete release validation through the February 18 feature freeze. Verify each story with its independent scenario before extending the rollout. Review the cross-subsystem design with maintainers before implementation and use focused contributions around the delivery slices in the plan.
