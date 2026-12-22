<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks for Service Accounts

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

Paths are repository-relative. New filenames are proposed integration points. [P] marks work with disjoint files and no dependency on the other tasks in its parallel group. Write behavior and contract tests before their implementation and confirm they fail for the expected reason. Include SPDX headers on new files.

## Phase 1 — Setup

- [ ] T001 Confirm the core, bundled-app and frontend test entry points and prepare the SQLite and multi-worker PostgreSQL fixtures in `tests/bootstrap.php` and `specs/001-service-accounts/quickstart.md`; reuse repository tooling and dependencies.

## Phase 2 — Foundation

- [ ] T002 [P] Cover policy defaults, bounds, authorization and suspension on fresh install and upgrade in `tests/lib/ServiceAccount/PolicyTest.php` and `tests/Core/Migrations/ServiceAccountSchemaTest.php`.
- [ ] T003 [P] Cover event deduplication, rollback and secret-free payloads in `tests/lib/ServiceAccount/LifecycleEventsTest.php`.
- [ ] T004 Implement shared instance policy, injected clock and suspension fencing in `lib/private/ServiceAccount/Policy.php`; expose instance-admin controls in `apps/settings/lib/Controller/ServiceAccountPolicyController.php` and `apps/settings/src/components/ServiceAccountPolicy.vue` (FR-022).
- [ ] T005 Add portable UID/token-keyed tables, account/principal uniqueness, due-work and inventory indexes in `core/Migrations/Version36000Date20261209000000.php`; use the entity definitions cited below for column constraints.
- [ ] T006 Implement durable post-commit event work with generation deduplication and secret-free Activity, notification, mail and admin audit dispatch in `lib/private/ServiceAccount/LifecycleEvents.php` and `apps/admin_audit/lib/Actions/ServiceAccount.php`; wire each story's events where its mutations commit (FR-024).

## Phase 3 — US1 Create and delegate an account (P1)

**Goal** — Create a native service identity and delegate access management.

**Independent test** — A delegated admin creates an account and notifies its manager. Verify direct and group folder access, sharing discovery, unrelated-user denial and blocked interactive entry points.

- [ ] T007 [P] [US1] Cover account list, create, detail, manager, shares and group OCS contracts and role boundaries in `tests/Core/Controller/ServiceAccountsControllerTest.php`.
- [ ] T008 [P] [US1] Cover live manager eligibility, protected group policy, interactive denial and sharing discovery/rendering in `tests/lib/ServiceAccount/AccountServiceTest.php`, `apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php` and `apps/settings/src/sections/account-management/components/Users/ServiceAccount.spec.ts`.
- [ ] T009 [US1] Implement native local identity creation, live manager authorization and manager notifications in `lib/private/ServiceAccount/AccountService.php` and `lib/private/ServiceAccount/ManagerService.php`. Apply [data-model.md](data-model.md) definitions for `Service account.UID`, `Service account.display name`, `Service account.description`, `Service account.origin`, `Service account.enabled state`, `Service account.lifecycle generation and Scan to me policy`, `Service account.Manager assignment.account UID`, `Service account.principal kind`, `Service account.UID/GID`, `Service account.assigned by`, `Service account.assigned at`.
- [ ] T010 [US1] Enforce passwordless identity and deny interactive web login, client authorization and reset in `lib/private/User/Session.php`, `core/Controller/ClientFlowLoginController.php`, `core/Controller/ClientFlowLoginV2Controller.php` and `core/Controller/LostController.php`.
- [ ] T011 [US1] Implement paginated accounts, role-filtered detail, manager replacement, direct shares and policy-checked group membership in `core/Controller/ServiceAccountsController.php` and `core/routes.php`; wire account and membership events.
- [ ] T012 [US1] Expose Service filter, creation and role-specific details and group editing in `apps/settings/src/sections/account-management/components/Users/ServiceAccount.vue` and manager personal settings in `apps/settings/lib/Settings/Personal/ServiceAccounts.php`.
- [ ] T013 [US1] Enable authorized Sharees discovery and propagate badge, display name and description through supported authenticated, public and embedded picker consumers starting with `apps/files_sharing/lib/Controller/ShareesAPIController.php` and `apps/files_sharing/src/components/SharingInput.vue` (FR-001–004).

## Phase 4 — US2 Manage integration credentials (P1)

**Goal** — Govern existing provider credentials through inventory, expiry, renewal, revocation and self-rotation.

**Independent test** — Issue a scoped credential, exercise allowed and denied DAV operations, verify both reminder channels, renew and rotate, then check expiry and revocation.

- [ ] T014 [P] [US2] Cover token list, issue, renew, revoke, own-account detail and existing rotation transport contracts in `tests/Core/Controller/ServiceAccountTokensControllerTest.php`.
- [ ] T015 [P] [US2] Cover injected-clock boundaries, reminder deduplication, token/cache invalidation, ordinary-token compatibility, DAV scope and inventory UI behavior in `tests/lib/ServiceAccount/CredentialServiceTest.php`, `apps/dav/tests/unit/Connector/Sabre/AuthTest.php` and `apps/settings/src/components/ServiceAccountTokens.spec.ts`.
- [ ] T016 [US2] Implement token metadata and atomic issue, renew, revoke and replacement in `lib/private/ServiceAccount/CredentialService.php` using existing provider material. Apply [data-model.md](data-model.md) definitions for `Service credential.provider token ID`, `Service credential.account UID`, `Service credential.name`, `Service credential.scope`, `Service credential.capability grants`, `Service credential.origin`, `Service credential.creator`, `Service credential.device label`, `Service credential.issued/rotated time`, `Service credential.assigned lifetime`, `Service credential.expiry`, `Service credential.last-use time`, `Service credential.last IP`, `Service credential.reminder generation`, `Service credential.state`.
- [ ] T017 [US2] Enforce request-time availability, active state, noninteractive transport and existing scope intersection on cached and uncached tokens in `lib/private/User/Session.php` and `lib/private/Authentication/Token/Manager.php`; wire the existing app-password rotation action in `core/Controller/AppPasswordController.php`.
- [ ] T018 [US2] Add generation-deduped expiry reminder processing in `lib/private/ServiceAccount/ExpiryReminderJob.php`; emit credential lifecycle events and send both reminder channels.
- [ ] T019 [US2] Add OCS credential management and scope-filtered own-account details in `core/Controller/ServiceAccountTokensController.php`, `core/Controller/ServiceAccountsController.php` and `core/routes.php`; return issued secrets with no-store and historical unknowns as null.
- [ ] T020 [US2] Add issuance, one-time reveal, inventory and one-action renewal/revocation in `apps/settings/src/components/ServiceAccountTokens.vue` (FR-005–008, SC-006).

## Phase 5 — US3 Pair devices in the field (P1)

**Goal** — Enroll individually revocable devices with a printable code.

**Independent test** — Race two valid submissions for one slot, invalidate another grant on the fifth wrong attempt, then enroll 50 devices from one site and reject the 51st.

- [ ] T021 [P] [US3] Cover issuance, replacement, enrollment and generic error contracts in `tests/Core/Controller/ServiceAccountPairingControllerTest.php`.
- [ ] T022 [P] [US3] Cover concurrent valid and invalid submissions, failed token-issuance rollback, expiry and shared-site enrollment in `tests/lib/ServiceAccount/PairingServiceTest.php`.
- [ ] T023 [US3] Implement transactional code generation, replacement, keyed verification, counters and token issuance in `lib/private/ServiceAccount/PairingService.php`; enforce shared rate limits and emit pairing events and manager alerts. Apply [data-model.md](data-model.md) definitions for `Pairing grant.account UID`, `Pairing grant.generation`, `Pairing grant.keyed verifier`, `Pairing grant.issuer`, `Pairing grant.issued time`, `Pairing grant.expiry time`, `Pairing grant.capacity`, `Pairing grant.successes`, `Pairing grant.failures`, `Pairing grant.first enrollment time`.
- [ ] T024 [US3] Wire the pairing management and unauthenticated enrollment contracts in `core/Controller/ServiceAccountPairingController.php` and `core/routes.php`; use no-store for secrets and record device labels in inventory.
- [ ] T025 [US3] Expose printable enrollment instructions and one-action replacement in `apps/settings/src/components/ServiceAccountPairing.vue` (FR-009–011, SC-001–002).

## Phase 6 — US4 Convert and retire existing accounts (P1)

**Goal** — Preserve existing technical-account access through conversion and allow immediate retirement.

**Independent test** — Convert a local account with files, shares, groups and app passwords, verify session retirement and unchanged valid secrets, disable and delete it, then verify last-manager recovery separately.

- [ ] T026 [P] [US4] Cover conversion, disable/re-enable, deletion and CLI authorization contracts in `tests/Core/Controller/ServiceAccountLifecycleControllerTest.php` and `tests/Core/Command/ServiceAccount/ConvertTest.php`.
- [ ] T027 [P] [US4] Cover conversion rollback, unsupported backends, earlier expiry, invalid credentials, session retirement, cleanup and last-manager loss in `tests/lib/ServiceAccount/LifecycleServiceTest.php`.
- [ ] T028 [US4] Implement shared atomic conversion and lifecycle transitions in `lib/private/ServiceAccount/LifecycleService.php`; preserve the UID and valid app-password material and scope, retire interactive sessions/password, govern inherited expiry, invalidate caches, fence outstanding work and clean records through normal user deletion.
- [ ] T029 [US4] Reconcile deleted managers and live group or eligibility changes in `lib/private/ServiceAccount/ManagerService.php`; notify instance and delegated admins on transition to no effective manager and wire conversion, disablement and deletion events.
- [ ] T030 [US4] Wire Accounts actions and OCC conversion in `core/Controller/ServiceAccountsController.php`, `core/routes.php`, `core/Command/ServiceAccount/Convert.php`, `core/register_command.php` and `apps/settings/src/sections/account-management/components/Users/ServiceAccount.vue` (FR-020–023, SC-003).

## Phase 7 — US5 Deliver rotated credentials to an integration (P2)

**Goal** — Deliver scheduled replacements through approved destinations with durable retries.

**Independent test** — Send a sample, drive a live attempt from failure to 2xx and confirm the same replacement is acknowledged. Verify terminal failure, cancellation and redacted history.

- [ ] T031 [P] [US5] Cover destination configuration, sample and history OCS contracts and explicit same-account capability in `tests/Core/Controller/ServiceAccountDeliveryControllerTest.php`.
- [ ] T032 [P] [US5] Cover scheduling, concurrent leases, staged credential activation, expiry during retries, cancellation, redaction and outbound policy in `tests/lib/ServiceAccount/DeliveryServiceTest.php` and `tests/lib/ServiceAccount/ApprovedDestinationTest.php`.
- [ ] T033 [US5] Implement instance-admin approval and one account destination in `lib/private/ServiceAccount/ApprovedDestination.php`; enforce HTTPS, approved resolution at send time, approved private hubs and redirect rejection. Apply [data-model.md](data-model.md) definitions for `Destination approval and configuration.approved HTTPS endpoint`, `Destination approval and configuration.allowed addresses/network policy`, `Destination approval and configuration.account UID`, `Destination approval and configuration.destination revision`.
- [ ] T034 [US5] Implement due rotation, bounded durable retry processing, encrypted inactive candidates, atomic acknowledgment and terminal cancellation in `lib/private/ServiceAccount/DeliveryService.php` and `lib/private/ServiceAccount/DeliveryJob.php`. Apply [data-model.md](data-model.md) definitions for `Replacement and attempt.stable delivery ID`, `Replacement and attempt.credential ID`, `Replacement and attempt.credential generation`, `Replacement and attempt.account revision`, `Replacement and attempt.destination revision`, `Replacement and attempt.candidate provider token ID`, `Replacement and attempt.encrypted secret`, `Replacement and attempt.next attempt`, `Replacement and attempt.deadline`, `Replacement and attempt.lease`, `Replacement and attempt.attempt time`, `Replacement and attempt.destination`, `Replacement and attempt.HTTP status or failure`, `Replacement and attempt.duration`, `Replacement and attempt.redacted excerpt`.
- [ ] T035 [US5] Wire outbound payload, sample sends, paginated redacted history, management OCS and admin/manager controls in `lib/private/ServiceAccount/DeliveryTransport.php`, `core/Controller/ServiceAccountDeliveryController.php`, `core/routes.php` and `apps/settings/src/components/ServiceAccountDelivery.vue`; emit destination and terminal-failure events (FR-012–015, SC-004).

## Phase 8 — US6 Scan to a personal folder (P2)

**Goal** — Verify a human recipient at a shared device and support private delivery and reprint retrieval.

**Independent test** — Verify an eligible recipient, upload six scans, preview the newest five and retrieve one. Verify denial for an unverified or excluded recipient and unrelated files.

- [ ] T036 [P] [US6] Cover verification/exchange, upload, listing, preview and content OCS contracts in `tests/Core/Controller/ServiceAccountScanControllerTest.php`.
- [ ] T037 [P] [US6] Cover private badge lookup, folder rights, grant binding and expiry, collisions, interrupted writes, listing snapshots, moved files and UI permissions in `tests/lib/ServiceAccount/ScanServiceTest.php` and `apps/files/src/components/ScanPreferences.spec.ts`.
- [ ] T038 [US6] Implement private preferences and badge editing in `lib/private/ServiceAccount/RecipientPreferences.php`, `apps/files/src/components/ScanPreferences.vue` and `apps/settings/lib/Controller/ServiceAccountBadgeController.php`. Apply [data-model.md](data-model.md) definitions for `Recipient preference and badge.human UID`, `Recipient preference and badge.selected file ID`, `Recipient preference and badge.keyed normalized badge lookup`, `Recipient preference and badge.encrypted editable badge`.
- [ ] T039 [US6] Implement human browser approval and one-use exchange in `lib/private/ServiceAccount/RecipientVerification.php` and `core/Controller/ServiceAccountScanApprovalController.php`; recheck availability, scope and eligibility per action. Apply [data-model.md](data-model.md) definitions for `Verification and delivered scan.hashed challenge/grant`, `Verification and delivered scan.recipient UID`, `Verification and delivered scan.device token ID`, `Verification and delivered scan.service UID`, `Verification and delivered scan.short expiry`, `Verification and delivered scan.approval/consumption state`.
- [ ] T040 [US6] Implement exclusive upload with reconciliation, default folder creation, recipient activity, committed scan listing and scoped preview/content in `lib/private/ServiceAccount/ScanService.php`. Apply [data-model.md](data-model.md) definitions for `Verification and delivered scan.scan recipient UID`, `Verification and delivered scan.scan service UID`, `Verification and delivered scan.storage ID`, `Verification and delivered scan.file ID`, `Verification and delivered scan.parent ID`, `Verification and delivered scan.delivered time`.
- [ ] T041 [US6] Wire device operations and manager recipient/pairing capability settings in `core/Controller/ServiceAccountScanController.php`, `core/routes.php` and `apps/settings/src/components/ServiceAccountScan.vue` (FR-016–019, SC-005).

## Phase 9 — Polish and release acceptance

- [ ] T042 [P] Test statistics JSON, deletion retention, denominator exclusions and empty windows in `tests/Core/Command/ServiceAccount/StatisticsTest.php`.
- [ ] T043 Implement local aggregate recording and statistics OCC output in `lib/private/ServiceAccount/Statistics.php`, `core/Command/ServiceAccount/Statistics.php` and `core/register_command.php` using the metric definitions in [interfaces.md](contracts/interfaces.md). Apply [data-model.md](data-model.md) definitions for `Reporting aggregates.day/window`, `Reporting aggregates.event kind`, `Reporting aggregates.count or timing distribution`.
- [ ] T044 [P] Write administrator, installer and integrator guides in `specs/001-service-accounts/guides/admin.md`, `specs/001-service-accounts/guides/installer.md` and `specs/001-service-accounts/guides/integrator.md` (FR-025).
- [ ] T045 Run `build/autoloaderchecker.sh`, affected PHPUnit/Vitest suites, and live SQLite and multi-worker PostgreSQL scenarios in `specs/001-service-accounts/quickstart.md`; record compatibility, secret-free events and SC-001–006 evidence there.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US3 and US4 require US2. US5 requires the US2 credential lifecycle and US4 cancellation hooks. US6 requires US3 enrollment and US4 retirement enforcement. Release acceptance follows all six stories.
- US4 can test conversion and retirement with existing app passwords independently of pairing. After US3 and US5 land, run the retirement checks with active enrollment and staged delivery as well.
- US5 and US6 may overlap after their prerequisites, with shared changes to `core/routes.php` serialized.
- Parallel test examples by story are US1 T007/T008, US2 T014/T015, US3 T021/T022, US4 T026/T027, US5 T031/T032 and US6 T036/T037. In the final phase, the guides can proceed alongside statistics tests and implementation.

## Implementation strategy

Deliver US1 as the first independently demonstrable increment after setup and foundation. Add US2–US4 to cover credentials, pairing and lifecycle for the 14 January 2027 design-partner beta. Add US5 and US6 for the 4 February 2027 rotation and scan beta, and run cross-story acceptance before the 18 February 2027 feature freeze. Seek maintainer design discussion before implementation, targeting the 18 December 2026 review in the feature plan.
