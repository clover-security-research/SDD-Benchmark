---
description: "Service Accounts implementation tasks for Nextcloud 36"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Service Accounts

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are repository-relative. New PHP classes and Vue components below have proposed filenames. Each model citation uses the logical record and the field wording from the corresponding table row. Apply the cited row’s invariants together with its atomic transitions. For each implementation task, extend the corresponding story’s behavior tests for its success, denial and failure paths. Write failing tests before changing runtime behavior.

## Phase 1: Setup

- [ ] T001 Prepare disposable SQLite and PostgreSQL fixtures, a test mailbox, clock-controlled cron and a controlled HTTPS receiver following `specs/001-service-accounts/quickstart.md`. Confirm baseline DAV access and distinguish the delegated admin, manager, integration and recipient roles.
- [ ] T002 Establish shared Behat fixture helpers for those roles, credential-safe assertions and isolated scenario cleanup in `build/integration/features/bootstrap/ServiceAccountContext.php`; register the context in `build/integration/behat.php`.

## Phase 2: Foundation

- [ ] T003 [P] Cover new-install and upgrade defaults, policy bounds, suspension and unchanged ordinary-user behavior in `tests/lib/ServiceAccounts/PolicyTest.php`.
- [ ] T004 [P] Add additive portable tables, uniqueness, foreign-key associations and due-work indexes for the logical records in `core/Migrations/Version36000Date20261224000000.php`. Leave existing local users unclassified. Use the field citations in the implementing tasks below.
- [ ] T005 Implement instance policy reads, validated admin-only PUT /policy and both feature switches in `lib/private/ServiceAccounts/Policy.php` and `core/Controller/ServiceAccountPolicyController.php`; publish policy changes to lifecycle consumers.
- [ ] T006 Implement shared UID serialization, transactional persistence and after-commit event publication in `lib/private/ServiceAccounts/AccountStore.php`. Use injected clocks, stable logical IDs, versioned conditional updates and retry-safe transitions.
- [ ] T007 Implement account and credential decisions in `lib/private/ServiceAccounts/AccessPolicy.php` and invoke them before side effects and cache shortcuts in `lib/private/User/Session.php`. Check active inventory generation, feature/account state, expiry and independent review deadline on every service request including restored sessions, OCS and DAV. Preserve existing permissions and scope enforcement.

## Phase 3: US1 — Hand a team its own integration account (P1, MVP)

**Independent test.** A delegate creates the account. Its notified manager grants and removes Hall 3 access, identifies a scoped token’s DAV use and revokes it while a second token keeps working.

- [ ] T008 [P] [US1] Test create, manager replacement, access, membership, token issue/list/revoke, disable/delete and policy contracts across roles in `tests/Core/Controller/ServiceAccountControllerTest.php`. Include duplicate UID, ineligible managers, privileged groups, feature-off and secret-free lists.
- [ ] T009 [P] [US1] Exercise the independent test, interactive login denials, badge visibility and unauthorized group grants in `build/integration/features/service-account-ownership.feature`.
- [ ] T010 [P] [US1] Test settings controls, default scope, one-time secret view, inventory metadata and role-dependent actions in `apps/settings/src/sections/ServiceAccounts.spec.ts`.
- [ ] T011 [US1] Implement passwordless local creation and block password writes in `lib/private/User/Database.php`; enforce the marker at web login, both client flows, alternative interactive authentication and reset initiation/completion, starting in `core/Controller/LoginController.php`. Preserve public response privacy and test each entry point. See [data-model.md](data-model.md) for `Service account.local UID`, `Service account.Description`, `Service account.created time`, `Service account.origin`, `Service account.enabled`, `Service account.scan enabled`, `Service account.recipient mode`, `Service account.current code and destination generations`, `Service account.Display name`, `Service account.home`.
- [ ] T012 [US1] Implement creation, effective manager resolution, reassignment, notices and orphan detection in `lib/private/ServiceAccounts/AccountManager.php`. Reevaluate on human deletion, disablement, group/eligibility changes and policy updates. Register listeners and notify instance and section admins once per orphan transition. See [data-model.md](data-model.md) for `Manager assignment.UID`, `Manager assignment.kind`, `Manager assignment.principal ID`.
- [ ] T013 [US1] Implement immediate disablement and resumable admin deletion in `lib/private/ServiceAccounts/AccountLifecycle.php`. Deny use throughout cleanup, invalidate credentials/codes, synchronize with pending operations, remove children/history and invoke ordinary user deletion for files.
- [ ] T014 [US1] Implement incoming direct-folder share listing and ordinary membership edits in `lib/private/ServiceAccounts/AccountAccess.php`. Check group visibility and actor grant authority or recorded approval before mutation; enforce existing privileged/delegated grant controls.
- [ ] T015 [US1] Implement named token issuance, usage/IP capture after success, paginated inventory and selective revocation in `lib/private/ServiceAccounts/CredentialManager.php`. Validate subject and issuer grants using existing scope choices, initialize expiry/review, distinguish unknown history and never-used, and return secrets only on successful issue. See [data-model.md](data-model.md) for `Logical credential.ID`, `Logical credential.Owning UID`, `Logical credential.name`, `Logical credential.scope`, `Logical credential.origin`, `Logical credential.code ID/device name`, `Logical credential.issuer`, `Logical credential.created time`, `Logical credential.effective lifetime`, `Logical credential.expiry`, `Logical credential.last successful use/IP`, `Logical credential.history-known flags`, `Logical credential.last human review`, `Logical credential.review deadline`, `Logical credential.last rotation`, `Logical credential.state`, `Logical credential.generation`. See [data-model.md](data-model.md) for `Credential generation.provider token ID`, `Credential generation.logical ID`, `Credential generation.generation`.
- [ ] T016 [US1] Wire policy, account, managed, detail, managers, access, group, lifecycle and token operations from `specs/001-service-accounts/contracts/interfaces.md` in `core/Controller/ServiceAccountController.php` and `core/routes.php`. Enforce role-specific fields, typed OCS responses, pagination, CSRF and password confirmation.
- [ ] T017 [US1] Register the dedicated delegatable section and personal management view in `apps/settings/lib/Settings/Admin/ServiceAccounts.php` and `apps/settings/lib/Settings/Personal/ServiceAccounts.php`. Implement policy, creation, assignment, access picker, disable/delete and token workflows in `apps/settings/src/sections/ServiceAccounts.vue`.
- [ ] T018 [US1] Add pre-pagination type filtering and service metadata to `apps/provisioning_api/lib/Controller/UsersController.php`; wire badge, filter and authorized group actions into Accounts. Extend visible local user results in `core/Sharing/Recipient/UserShareRecipientType.php` and `apps/files_sharing/lib/Controller/ShareesAPIController.php`; render escaped badge, display name and description in sharing consumers including public and embedded pickers wherever already visible. Verify ordinary direct shares and existing visibility rules.

## Phase 4: US2 — Migrate and oversee a backup account (P1)

**Independent test.** Convert a populated local account, replay both existing DAV clients, reject interactive access, renew from a reminder, review after suspension and disable both clients.

- [ ] T019 [P] [US2] Test conversion, renewal, review and existing app-password rotation contracts including replay, expired credentials and denied roles in `tests/Core/Controller/ServiceAccountMigrationTest.php`.
- [ ] T020 [P] [US2] Exercise migration rollback, concurrent issue/password writes, more than 1,000 existing tokens, reminders and unchanged client credentials in `tests/lib/ServiceAccounts/ConversionTest.php` and `build/integration/features/service-account-migration.feature`.
- [ ] T021 [US2] Implement UID-serialized atomic local conversion in `lib/private/ServiceAccounts/Conversion.php`. Page through every valid permanent provider token, preserve ID, scope and earlier expiry, clear former password/verification data, invalidate all other credentials, outstanding grants, reset links, sessions and caches. Preserve UID, files, groups and shares; support identical retries and roll back partial failure.
- [ ] T022 [US2] Connect the admin conversion action in Accounts, POST convert in `core/Controller/ServiceAccountController.php` and registered `core/Command/ServiceAccount/Convert.php` to the same service, with required manager and description.
- [ ] T023 [US2] Implement human renewal/review in `lib/private/ServiceAccounts/CredentialManager.php` and expose contract actions and personal controls in `core/Controller/ServiceAccountController.php` and `apps/settings/src/sections/ServiceAccounts.vue`. Apply current policy caps and deny overdue review at request time.
- [ ] T024 [US2] Preserve the existing self-rotate response in `core/Controller/AppPasswordController.php`. Atomically replace the presented valid secret, retain scope, update expiry and inventory, cancel pending handovers and preserve human review deadline.
- [ ] T025 [US2] Register due reminder processing in `lib/private/ServiceAccounts/ExpiryReminderJob.php`; notify effective managers in-app and by email at the seven-day threshold, immediately for short lifetimes, deduplicating each channel across retries.

## Phase 5: US3 — Commission a floor of scanners (P1)

**Independent test.** Three devices sharing an address contend for two places. Exactly two get distinct usable tokens. A separate code closes after five wrong guesses and can be replaced.

- [ ] T026 [P] [US3] Test create/replace and public exchange contracts, generic failure responses and one-time output in `tests/Core/Controller/ServiceAccountPairingTest.php`.
- [ ] T027 [P] [US3] Exercise simultaneous correct/wrong exchanges, replacement, expiry, disablement and failed issuance rollback in `build/integration/features/service-account-pairing.feature` using independent DB connections.
- [ ] T028 [US3] Implement printable code generation and exchange in `lib/private/ServiceAccounts/Pairing.php`. Serialize against current code generation, count guesses across addresses, commit capacity with individual device token, origin, default scope and current maximum lifetime. Notify managers once on exhaustion and audit failed exchanges without submitted codes. See [data-model.md](data-model.md) for `Pairing code.ID`, `Pairing code.UID`, `Pairing code.keyed verifier`, `Pairing code.creation`, `Pairing code.expiry`, `Pairing code.allowance`, `Pairing code.successes`, `Pairing code.wrong guesses`, `Pairing code.closure reason`.
- [ ] T029 [US3] Expose manager/admin creation/replacement and public JSON exchange in `core/Controller/ServiceAccountPairingController.php` and `core/routes.php`. Provide localized printable server URL, account name, code, expiry, allowance and installer steps plus one-action replacement in `apps/settings/src/sections/ServiceAccountPairing.vue`; link it from personal management.

## Phase 6: US4 — Keep a scanner hub working through rotation (P2)

**Independent test.** Register an approved receiver, fail one delivery, then acknowledge its retry. The old credential works only within its cutoff and loses access immediately at acknowledgment.

- [ ] T030 [P] [US4] Cover explicit authority, account-limited details, destination/test/history/recovery contracts and redaction in `tests/Core/Controller/ServiceAccountDeliveryTest.php`.
- [ ] T031 [P] [US4] Exercise lost acknowledgments, expired leases, overlap, terminal failure and concurrent policy/receiver changes, self-rotation, revocation and deletion in `tests/lib/ServiceAccounts/HandoverTest.php` and `build/integration/features/service-account-delivery.feature`.
- [ ] T032 [US4] Implement per-credential delivery authority, admin approval of receiver and redirect targets, and versioned destination registration in `lib/private/ServiceAccounts/DestinationManager.php`. Serialize replacement, grant withdrawal and cancellation with dispatch. See [data-model.md](data-model.md) for `Destination.UID`, `Destination.Approved HTTPS endpoint`, `Destination.version`, `Destination.registrant`, `Destination.delivery authority`.
- [ ] T033 [US4] Implement real and secret-free sample requests in `lib/private/ServiceAccounts/DeliveryClient.php` per receiver protocol. Validate HTTPS target and connected peer at every hop including approved LAN hubs, enforce redirect/time budget, sanitize history and redact before bounding response capture. See [data-model.md](data-model.md) for `Attempt.ID`, `Attempt.Handover or test ID`, `Attempt.UID`, `Attempt.destination version`, `Attempt.sanitized address`, `Attempt.time`, `Attempt.duration`, `Attempt.HTTP status or connection error`, `Attempt.bounded redacted response`.
- [ ] T034 [US4] Register bounded indexed daily-due checks and retry work in `lib/private/ServiceAccounts/RotationJob.php`; schedule each eligible token at 30 days. In `lib/private/ServiceAccounts/Handover.php` issue same-rights candidate, protect retry payload, reuse delivery ID and follow contract backoff. Lock through send and final check, promote only matching 2xx, cancel at cutoff, notify on terminal failure and require authorized recovery. See [data-model.md](data-model.md) for `Handover.logical ID`, `Handover.generation`, `Handover.Destination version`, `Handover.creation`, `Handover.deadline`, `Handover.next try`, `Handover.attempt number`, `Handover.claim/lease`, `Handover.protected pending secret`, `Handover.candidate provider ID`, `Handover.outcome`.
- [ ] T035 [US4] Integrate cancellation and payload cleanup on flag, authority, generation, validity, destination and lifecycle transitions in `lib/private/ServiceAccounts/AccountLifecycle.php`, `lib/private/ServiceAccounts/Policy.php` and `lib/private/ServiceAccounts/CredentialManager.php`. Verify a stale worker cannot send or restore access.
- [ ] T036 [US4] Wire delivery endpoints, grant and recovery roles in `core/Controller/ServiceAccountDeliveryController.php` and `core/routes.php`. Add receiver approval, registration, test, paginated sanitized history and recovery controls in `apps/settings/src/sections/ServiceAccountDelivery.vue`.

## Phase 7: US5 — Deliver and reprint a referral (P2)

**Independent test.** Verify a recipient, scan a seventh file, view five recent thumbnails and retrieve one for printing. Switching people or selecting someone outside the allowed group denies the previous access.

- [ ] T037 [P] [US5] Cover scan-policy, selection and every file endpoint, including missing/mismatched/replayed assertion, changed folder, membership and token scope in `tests/Core/Controller/ServiceAccountScanTest.php`.
- [ ] T038 [P] [US5] Test the ward flow, identifier ambiguity, badge privacy, filename collisions, quota failures, folder moves and owner-local folder selection in `build/integration/features/service-account-scan.feature`.
- [ ] T039 [US5] Implement private owner/admin badge editing and unique normalized lookup in `lib/private/ServiceAccounts/RecipientPreferences.php`; expose it in profile settings. Wire owner folder picker, save/clear and translated default label in `apps/files/src/views/FilesAppSettings.vue` with server validation of path and folder ID. See [data-model.md](data-model.md) for `Recipient preferences.human UID`, `Recipient preferences.Private badge string`, `Recipient preferences.unique normalized lookup`, `Recipient preferences.custom owner-local path`, `Recipient preferences.folder ID`.
- [ ] T040 [US5] Implement admin-enrolled verifier trust and manager-controlled recipient policy in `lib/private/ServiceAccounts/ScanSelection.php`. Verify signed bindings, audience, expiry and one-use nonce, resolve username/badge uniquely and issue device-bound handles. Invalidate prior selection on every switch attempt or logout. Recheck service credential, policy, eligible human and scopes on every operation. See [data-model.md](data-model.md) for `Scan group.UID`, `Scan group.GID`. See [data-model.md](data-model.md) for `Verified selection.opaque ID`, `Verified selection.device credential`, `Verified selection.human UID`, `Verified selection.selection generation`.
- [ ] T041 [US5] Implement streamed collision-safe uploads, first-write default folder creation, quota/storage checks, recipient Activity, stable five-file listing, guarded previews and print retrieval in `lib/private/ServiceAccounts/ScanFiles.php`. Resolve current owner folder and immediate file membership at use time, reject traversal and fail uniformly when unavailable.
- [ ] T042 [US5] Wire selection create/delete, scan-policy and Files operations in `core/Controller/ServiceAccountScanController.php` and `core/routes.php`; expose per-account enablement and all/selected group controls in `apps/settings/src/sections/ServiceAccountScan.vue`.

## Phase 8: Polish and release validation

- [ ] T043 Complete after-commit Activity audiences and administrative audit mappings for every event in FR-024 in `lib/private/ServiceAccounts/ActivityPublisher.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Verify optional app registration, event deduplication and secret-free payloads in `tests/lib/ServiceAccounts/ActivityPublisherTest.php`.
- [ ] T044 Implement instance-admin GET /report and persisted outcome aggregates in `core/Controller/ServiceAccountReportController.php` and `lib/private/ServiceAccounts/Report.php`. Test against the operations fixture in `specs/001-service-accounts/quickstart.md`, including origins, median delay, distinct rotated tokens, sample exclusion, daily counts, empty denominators and deletion. See [data-model.md](data-model.md) for `Notification/report state.reminders per logical credential and expiry`, `Notification/report state.orphan/exhaustion notices per transition`, `Notification/report state.daily scan/print and rotation counters by outcome/origin`.
- [ ] T045 Prepare the admin manual page and receiver/integration guide for documentation-project coordination using `specs/001-service-accounts/contracts/interfaces.md`; document roles, policy, migration, approval, durable acknowledgments, retry/recovery, and confirm the printable installer sheet against the pairing walkthrough.
- [ ] T046 Cover changed Vue and server logic in the affected app suites, run scoped PHPUnit, Vue and Behat cases including SQLite and PostgreSQL contention, run `build/autoloaderchecker.sh` for new PHP classes and check generated API/autoload artifacts. Manually review permission checks before side effects.
- [ ] T047 Execute all five live partner workflows and operations checks in `specs/001-service-accounts/quickstart.md` with the contributor. Record SC-001–006 outcomes, including ready-to-paired time separately from median creation-to-first-pair, and reconcile report counts before freeze.

## Dependencies and execution order

Setup → foundation → US1. US2, US3 and US5 can then use the US1 account and token fixtures independently. US4 uses US1 credentials and integrates US2 self-rotation before its final checkpoint. US5 accepts a manually issued credential for independent testing. Join all stories before release validation. Serialize edits to shared routes, settings and lifecycle files.

## Parallel examples

Within each story, run its contract-test task alongside its separate fixture or integration-test task. US1 also has an independent Vue test. Complete those tests before the corresponding implementation. Foundation policy tests and schema preparation can proceed together.

## Implementation strategy

Validate US1 as the smallest team-managed integration workflow. Add migration and pairing for the 14 January 2027 walkthrough, then delivery and ward workflows for 4 February. Verify operations and all success measures before the 18 February freeze. Discuss the cross-subsystem design with maintainers before implementation and deliver reviewable story increments.
