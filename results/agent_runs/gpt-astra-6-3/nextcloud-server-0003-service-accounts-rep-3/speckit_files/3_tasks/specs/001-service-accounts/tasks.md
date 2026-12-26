<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Service accounts

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths are repository-relative. New filenames are proposed. Model references use the record and literal field labels from the table, including spaces.

[P] marks work on separate files that can run together once prerequisites pass. Write failing behavior tests before each change, including PHPUnit coverage of every logic branch and Vitest coverage of UI behavior. Use translated strings and SPDX headers. Run build/autoloaderchecker.sh whenever adding PHP files.

## Phase 1: Setup

- [ ] T001 [P] Prepare disposable Nextcloud 36 fresh and upgrade fixtures and separate test databases following specs/001-service-accounts/quickstart.md, confirming the baseline build and installed services.
- [ ] T002 [P] Set up reusable human, delegate, manager, service and unrelated actor fixtures with controllable time in tests/lib/ServiceAccounts/ServiceAccountTestCase.php using existing test helpers.

## Phase 2: Foundational prerequisites

- [ ] T003 Add fresh-install, upgrade, uniqueness, rollback and concurrent version conflict tests in tests/lib/ServiceAccounts/StorageTest.php.
- [ ] T004 Create the indexed additive schema for all eight sa_ records from data-model.md in core/Migrations/Version36000Date20261225000000.php using portable schema types and configured prefixes.
- [ ] T005 [P] Implement validated policy defaults and updates in lib/private/ServiceAccounts/Policy.php per data-model.md Core app config.enabled, Core app config.delivery enabled, Core app config.eligibility and Core app config.integer max days.
- [ ] T006 [P] Implement transactional account lookup, bounded conflict retries and dependent cleanup in core/Db/ServiceAccountMapper.php per data-model.md sa_accounts.unique local UID, sa_accounts.created time, sa_accounts.new/converted, sa_accounts.enabled and sa_accounts.version.
- [ ] T007 Test human versus service authority, suspension and after-commit event behavior in tests/lib/ServiceAccounts/AuthorizationTest.php including inherited admin membership.
- [ ] T008 Implement live actor and switch guards in lib/private/ServiceAccounts/Authorization.php with explicit delegated action allowlist, invisible resource handling and preserved admin inspection during suspension.
- [ ] T009 Build typed success events and sanitized rejection events in lib/private/ServiceAccounts/LifecycleEvent.php and register Activity and admin_audit consumers in core/AppInfo/Application.php and apps/admin_audit/lib/AppInfo/Application.php per FR-024–025.
- [ ] T010 Implement anonymous aggregation and admin-only metrics reads in core/Db/ServiceMetricsMapper.php and core/Controller/ServiceMetricsController.php per data-model.md sa_metrics.daily counters by event and origin, sa_metrics.anonymous first-pair latency samples and Reporting. Test empty denominators and actor denial in tests/Core/Controller/ServiceMetricsControllerTest.php.

**Gate** Verify schema, policy, authorization and reporting fixtures before exposing any routes. All routes below follow contracts/interfaces.md for typed OCS responses, CSRF, pagination, UTC dates, errors and secret caching. Wire each story's events, audit failures and counters as its operations land.

## Phase 3: US1 — Give a team responsibility for an account (P1, MVP)

**Goal** Create and govern passwordless identities. **Independent test** Follow quickstart step 1 with a delegate, manager and unrelated folder owner. Verify direct access survives group removal and both admin roles can repair lost ownership.

### Tests

- [ ] T011 [P] [US1] Cover policy, creation, assignment replacement, visibility, group, disable and deletion contracts including denied legacy mutations in tests/Core/Controller/ServiceAccountControllerTest.php.
- [ ] T012 [P] [US1] Test assignment transitions, duplicate logins, group-only rejection and interactive login, reset, flow and password denials in tests/lib/ServiceAccounts/IdentityTest.php.
- [ ] T013 [P] [US1] Test role-specific controls, filtering and sharee discovery limits across picker contexts in apps/settings/src/sections/ServiceAccounts.spec.ts and apps/files_sharing/src/components/SharingInput.spec.ts.

### Implementation

- [ ] T014 [US1] Implement local passwordless creation with normal events and quota in lib/private/User/Database.php and lib/private/ServiceAccounts/Identity.php per data-model.md sa_accounts.required description, sa_accounts.unique normalized login and sa_accounts.nonblank display name.
- [ ] T015 [US1] Block password writes, reset, interactive sessions, Flow v2 approval and redemption and ordinary token creation in lib/private/User/Session.php, core/Controller/LostController.php, core/Controller/ClientFlowLoginV2Controller.php and lib/private/Authentication/Token/PublicKeyTokenProvider.php even without settings enabled.
- [ ] T016 [US1] Resolve direct and group managers against current human eligibility and validate replacements in lib/private/ServiceAccounts/Managers.php per data-model.md sa_managers.unique account, sa_managers.principal type, sa_managers.UID/GID and sa_managers.reverse principal index.
- [ ] T017 [US1] Register membership, policy, deletion and disablement listeners and periodic reconciliation in core/AppInfo/Application.php and core/BackgroundJobs/ReconcileManagers.php. Remove deleted assignments, notify new managers and alert admins and delegates once per loss per data-model.md sa_accounts.orphan flag.
- [ ] T018 [US1] Implement policy, account creation/list/detail, managed list, assignments, disable and admin deletion in core/Controller/ServiceAccountController.php with immediate suspension, normal file deletion and lifecycle audit.
- [ ] T019 [US1] Separate direct folder shares from memberships and enforce sharing picker and privileged group rules on group changes in lib/private/ServiceAccounts/Memberships.php and core/Controller/ServiceAccountController.php. Guard alternate user and group writes in apps/provisioning_api/lib/Controller/UsersController.php and apps/provisioning_api/lib/Controller/GroupsController.php.
- [ ] T020 [P] [US1] Register delegated Administration and filtered Personal sections in apps/settings/lib/Settings/Admin/ServiceAccounts.php and apps/settings/lib/Settings/Personal/ServiceAccounts.php and mount policy, ownership, detail, membership picker and lifecycle actions in apps/settings/src/sections/ServiceAccounts.vue.
- [ ] T021 [P] [US1] Expose service classification and filter through apps/provisioning_api/lib/Controller/UsersController.php and add Service filter, badge and admin membership controls in apps/settings/src/sections/account-management/components/UserList.vue and apps/settings/src/sections/account-management/components/Users/UserRow.vue.
- [ ] T022 [P] [US1] Propagate service flag, display name and description through apps/files_sharing/lib/Controller/ShareesAPIController.php, apps/files_sharing/src/services/ShareSearch.js and apps/files_sharing/src/components/SharingInput.vue for permitted authenticated, public and embedded sharing.
- [ ] T023 [US1] Verify direct and inherited folder access, orphan repair, notifications, Activity and audit in build/integration/features/serviceAccounts.feature and document administration and switch rollback in core/doc/service-accounts.md.

## Phase 4: US2 — Control each integration separately (P1)

**Goal** Manage individual grants and deadlines. **Independent test** Run quickstart step 2 with two credentials. Check scoped DAV, usage, reminders, expiry, same-secret renewal, self-rotation, isolated revocation and disablement.

### Tests

- [ ] T024 [P] [US2] Test token inventory, issue, review, renew, revoke and existing client rotation contracts including role denial and one-time responses in tests/Core/Controller/ServiceTokenControllerTest.php.
- [ ] T025 [P] [US2] Exercise clock boundaries, policy reductions, independent review, stale DAV sessions and provider cleanup in tests/lib/ServiceAccounts/TokenLifecycleTest.php.
- [ ] T026 [P] [US2] Test scope defaults, secret dismissal, unknown usage and overdue actions in apps/settings/src/sections/ServiceTokens.spec.ts.

### Implementation

- [ ] T027 [US2] Persist inventory in core/Db/ServiceTokenMapper.php per data-model.md sa_tokens.stable ID, sa_tokens.account, sa_tokens.name, sa_tokens.creator, sa_tokens.issued time, sa_tokens.manual/paired/migrated, sa_tokens.device and invitation ID, sa_tokens.unique active provider ID, sa_tokens.usage state/time/IP and sa_tokens.version.
- [ ] T028 [US2] Implement atomic issuance, renewal, review, self-rotation and revocation in lib/private/ServiceAccounts/Tokens.php using service-user GrantableApps and TokenScopes::updateScope per data-model.md sa_tokens.Scope, sa_tokens.assigned days, sa_tokens.expiry, sa_tokens.last rotation, sa_tokens.next due time, sa_tokens.last human review and review due.
- [ ] T029 [US2] Validate the presented inventoried credential and intersect grants on every client request including cached DAV in lib/private/User/Session.php. Preserve renewable rows during generic cleanup in lib/private/Authentication/Token/PublicKeyTokenMapper.php and record successful usage.
- [ ] T030 [US2] Register in-app and email expiry and independent review reminders in core/BackgroundJobs/ServiceTokenReminders.php and core/AppInfo/Application.php per data-model.md sa_tokens.reminder markers.
- [ ] T031 [US2] Expose paginated inventory and lifecycle actions in core/Controller/ServiceTokenController.php and restrict core/Controller/AppPasswordController.php rotation to the presenting active token. Emit credential events and origin counts.
- [ ] T032 [P] [US2] Mount role-aware inventory, scope picker, one-time reveal, review and actions in apps/settings/src/sections/ServiceTokens.vue and apps/settings/src/sections/ServiceAccounts.vue.
- [ ] T033 [P] [US2] Verify TLS DAV isolation and next-request denial in build/integration/features/serviceTokens.feature and describe rotation and short lifetimes in core/doc/service-integrations.md.

## Phase 5: US3 — Connect a floor of devices (P1)

**Goal** Pair named devices without installer login. **Independent test** Run quickstart step 3. Only two of three devices receive distinct credentials. Verify cumulative mistakes and unaffected neighboring invitations.

### Tests

- [ ] T034 [P] [US3] Test generation and public pairing contracts, uniform failures, leading zeros, expiry, supersession and exhaustion alerts in tests/Core/Controller/ServicePairingControllerTest.php.
- [ ] T035 [P] [US3] Synchronize 60 PostgreSQL requests for 50 slots and race replacement and disablement in build/integration/features/servicePairing.feature and build/integration/features/bootstrap/ServicePairingContext.php. Assert exactly 50 distinct grants in the uninterrupted trial.

### Implementation

- [ ] T036 [US3] Generate and supersede printable invitations in lib/private/ServiceAccounts/Pairing.php per data-model.md sa_accounts.latest ID, sa_codes.ID, sa_codes.account, sa_codes.keyed digest of zero-padded six digits, sa_codes.created, sa_codes.expires and sa_codes.capacity.
- [ ] T037 [US3] Serialize latest-code checks, committed mistakes, slot consumption and device token issuance in core/Db/ServiceCodeMapper.php per data-model.md sa_codes.used, sa_codes.errors, sa_codes.first success and sa_codes.terminal reason. Emit first-pair latency, audit outcomes and single exhaustion notification after commit.
- [ ] T038 [US3] Expose manager generation and anonymous pairing in core/Controller/ServicePairingController.php with invitation-specific throttling, default grants and one-time responses.
- [ ] T039 [P] [US3] Test and mount capacity, replacement and printable one-time display in apps/settings/src/sections/ServicePairing.spec.ts, apps/settings/src/sections/ServicePairing.vue and apps/settings/src/sections/ServiceAccounts.vue.
- [ ] T040 [P] [US3] Write printable server, account, code, device and recovery instructions in core/doc/service-pairing.md.

## Phase 6: US4 — Migrate a working integration (P1)

**Goal** Preserve permitted clients during conversion. **Independent test** Run quickstart step 4 through Accounts and occ. Compare all grants and files, verify session termination and confirm invalid ownership leaves both sources unchanged.

### Tests

- [ ] T041 [P] [US4] Test admin conversion and command exit contracts, unsupported sources and sanitized failures in tests/Core/Controller/ServiceConversionControllerTest.php and tests/Core/Command/ConvertServiceTest.php.
- [ ] T042 [P] [US4] Test rollback, concurrent login and issuance, earlier expiry, legacy restrictions and unknown history in tests/lib/ServiceAccounts/ConversionTest.php.

### Implementation

- [ ] T043 [US4] Lock and validate the local source and manager in lib/private/ServiceAccounts/Conversion.php. Import permanent provider rows with original grants, names, usage and capped deadlines before clearing provider expiry and embedded passwords. Preserve UID, files, shares and memberships.
- [ ] T044 [US4] Coordinate login and issuance with conversion in lib/private/User/Session.php and lib/private/Authentication/Token/PublicKeyTokenProvider.php. Atomically remove password, temporary sessions and pending flows, invalidate caches on commit and report conversion and migrated counts.
- [ ] T045 [P] [US4] Expose admin conversion and retained count in core/Controller/ServiceConversionController.php and test and wire the Accounts action in apps/settings/src/sections/account-management/components/Users/UserRowActions.vue and apps/settings/src/sections/account-management/components/Users/UserRowActions.spec.ts.
- [ ] T046 [P] [US4] Register user:convert-service with manager and description options in core/Command/User/ConvertService.php and core/register_command.php using the shared conversion service.
- [ ] T047 [US4] Compare both migration paths and retained DAV grants in build/integration/features/serviceConversion.feature and add preflight and reconciliation steps to core/doc/service-accounts.md.

## Phase 7: US5 — Keep a scanner hub connected (P2)

**Goal** Maintain access during acknowledged rotation. **Independent test** Run quickstart step 5 against a controlled receiver. Verify overlap, promotion, timeout, recovery and cancellation during retries.

### Tests

- [ ] T048 [P] [US5] Test human and self destination, test, history and resume contracts, switch enforcement and receiver body, redirects and masking in tests/Core/Controller/ServiceDeliveryControllerTest.php.
- [ ] T049 [P] [US5] Test competing workers, lease recovery, retry schedule, expiry, stale acknowledgements and lifecycle cancellation in tests/lib/ServiceAccounts/DeliveryTest.php.

### Implementation

- [ ] T050 [US5] Validate and version registration, change and clearing in lib/private/ServiceAccounts/Destinations.php per data-model.md sa_accounts.destination URL, sa_accounts.registering actor and sa_accounts.destination revision. Audit changes and cancel stale work.
- [ ] T051 [US5] Stage encrypted, idempotent same-grant replacements in core/Db/ServiceDeliveryMapper.php per data-model.md sa_deliveries.unique token ID, sa_deliveries.delivery ID, sa_deliveries.unique candidate provider ID, sa_deliveries.encrypted payload, sa_deliveries.destination revision, sa_deliveries.started and sa_deliveries.candidate expiry.
- [ ] T052 [US5] Implement due claims, bounded backoff and revalidation before send and completion in core/BackgroundJobs/ServiceDelivery.php per data-model.md sa_deliveries.attempt count, sa_deliveries.next attempt, sa_deliveries.lease and sa_deliveries.state. Register in core/AppInfo/Application.php.
- [ ] T053 [US5] Send outside transactions with receiver-only local access, TLS validation, same-origin redirects, total deadline and inert tests in lib/private/ServiceAccounts/Receiver.php. Record data-model.md sa_attempts.account/time index, sa_attempts.delivery or test ID, sa_attempts.sanitized destination, sa_attempts.status or failure category, sa_attempts.milliseconds and sa_attempts.masked response prefix after redaction.
- [ ] T054 [US5] Authorize candidates during handoff in lib/private/User/Session.php and implement atomic promotion, predecessor retirement, lifecycle and switch cancellation, payload erasure, timeout alert and explicit recovery in lib/private/ServiceAccounts/Tokens.php. Count attempts and completed rotations separately.
- [ ] T055 [US5] Expose account and self reads, masked history, destination mutations, immediate tests and manager resume in core/Controller/ServiceDeliveryController.php with separate delegate inspection rights.
- [ ] T056 [P] [US5] Test and mount history, plaintext and account-wide trust warnings, test and recovery controls in apps/settings/src/sections/ServiceDelivery.spec.ts, apps/settings/src/sections/ServiceDelivery.vue and apps/settings/src/sections/ServiceAccounts.vue.
- [ ] T057 [P] [US5] Exercise 140 devices through outage and recovery within 24 hours in build/integration/features/serviceDelivery.feature and document receiver deduplication, acknowledgement and recovery in core/doc/service-integrations.md.

## Phase 8: US6 — Receive and reprint a scan (P2)

**Goal** Deliver and retrieve ordinary files for eligible recipients. **Independent test** Follow quickstart step 6 for two people using both selectors. Verify newest five, preview and original bytes, no overwrite and no disclosure after access or folder changes.

### Tests

- [ ] T058 [P] [US6] Cover scan configuration, badge, folder, upload, recent, preview and reprint contracts including scope and ambiguous selector denial in tests/Core/Controller/ServiceScanControllerTest.php.
- [ ] T059 [P] [US6] Test concurrent duplicate uploads, moved files, missing folders, ordering ties and audience changes at stream open in tests/lib/ServiceAccounts/ScanFilesTest.php.

### Implementation

- [ ] T060 [US6] Implement private selector and recipient-root preference storage in core/Db/ServiceRecipientMapper.php per data-model.md sa_recipients.unique person UID, sa_recipients.private badge string and sa_recipients.nullable folder ID. Remove preferences on user deletion.
- [ ] T061 [US6] Resolve one eligible local human and enforce feature, token, Files grants and live group checks in lib/private/ServiceAccounts/ScanAccess.php per data-model.md sa_accounts.scan enabled and sa_accounts.audience.
- [ ] T062 [US6] Implement lazy default creation, atomic suffix reservation, recipient Activity, bounded immediate-file listing and reauthorized preview and reprint streams in lib/private/ServiceAccounts/ScanFiles.php. Check containment and permissions at use and count successful transfers.
- [ ] T063 [US6] Expose manager scan policy, self/admin badge, own folder and device file operations in core/Controller/ServiceScanController.php with uniform unavailable responses.
- [ ] T064 [P] [US6] Test and wire audience and device trust controls plus private personal and admin badge editors in apps/settings/src/sections/ServiceAccounts.vue, apps/settings/src/sections/ServiceScan.spec.ts and apps/settings/src/sections/ServiceScan.vue. Mount editors in profile and Accounts views.
- [ ] T065 [P] [US6] Test and mount the translated own-folder picker and default reset in apps/files/src/main-settings-personal.ts and apps/files/src/ScanFolder.spec.ts.
- [ ] T066 [P] [US6] Exercise real storage and existing files in build/integration/features/serviceScan.feature and document device trust and selectors in core/doc/service-integrations.md.

## Phase 9: Polish & cross-cutting concerns

- [ ] T067 Reconcile every FR-024–026 event, failure, redaction and metric against known trials in tests/lib/ServiceAccounts/ReportingTest.php. Verify suspension, deletion and in-flight cleanup via build/integration/features/serviceAccounts.feature.
- [ ] T068 Regenerate core/openapi.json and affected app definitions using build/openapi-checker.sh. Run build/autoloaderchecker.sh and review generated changes.
- [ ] T069 Run the build, Vitest, PHPUnit and HTTP/DAV suites from specs/001-service-accounts/quickstart.md on SQLite and PostgreSQL and repeat portability checks on MySQL. Verify ordinary accounts remain unaffected.
- [ ] T070 Complete human live validation and record anonymized SC-001–006 results against specs/001-service-accounts/spec.md using specs/001-service-accounts/quickstart.md, including timed installer, manager and recipient pilots before freeze.

## Dependencies & execution order

Setup → foundation → US1 → US2 → {US3, US4, US5, US6} → final checks. US3–US6 can use seeded tokens independently. Complete P1 before P2 for release. Serialize edits to shared controllers, settings mounts, guides, session and registration files. Run each phase's tests again at its checkpoint.

## Parallel examples

| Story | Concurrent work after prerequisites |
| --- | --- |
| US1 | T020, T021 and T022 after T019 |
| US2 | T032 and T033 after T031 |
| US3 | T039 and T040 after T038 |
| US4 | T045 and T046 after T044 |
| US5 | T056 and T057 after T055 |
| US6 | T064–T066 after T063 |

## Implementation strategy

Review ownership and sharing as the US1 MVP after T023. Add scoped credentials, pairing and migration for 14 January 2027. Run the applicable reporting and release checks at each beta. Deliver hub and scan support for 4 February and finish pilot validation before 18 February. Split review by identity, management and pairing, delivery, and scanning. Keep core guards active during operational rollback.
