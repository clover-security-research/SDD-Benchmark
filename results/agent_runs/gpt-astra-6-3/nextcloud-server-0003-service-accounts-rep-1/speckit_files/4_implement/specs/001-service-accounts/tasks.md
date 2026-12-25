<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Service Accounts

Use [plan](plan.md), [spec](spec.md), [research](research.md), [interfaces](contracts/interfaces.md), [model](data-model.md) and [validation](quickstart.md). Paths start at repository root. Proposed new filenames follow the planned modules. Model citations use the record and literal field phrase from the table.

## Phase 1: Setup

- [X] T001 Verify PHP, frontend tools, disposable fresh and upgrade installations, SQLite and PostgreSQL against specs/001-service-accounts/quickstart.md and establish ordinary user baselines.
- [ ] T002 Prepare reusable local people, groups, shares, separate workers and controllable time in tests/lib/ServiceAccounts/Fixtures.php for the validation scenarios.

## Phase 2: Foundational prerequisites

Block all stories until service identities fail closed and ordinary users pass regression checks.

- [X] T003 [P] Cover fresh and upgraded defaults, invalid policy, duplicate records and transaction rollback in tests/lib/ServiceAccounts/StoreTest.php.
- [ ] T004 [P] Cover disabled accounts, missing inventory, password changes, recovery, interactive sessions, login approval and alternate issuance alongside ordinary users in tests/lib/ServiceAccounts/GuardTest.php.
- [X] T005 Create portable tables, indexes and uniqueness rules for all seven records, audience links, notification deduplication and aggregate counters in core/Migrations/Version36000Date20261224000000.php following data-model.md. Leave ordinary users unmarked.
- [X] T006 Implement transactional identity mapping with IDBConnection in lib/private/ServiceAccounts/Store.php per data-model.md (Service.Unique canonical local UID, Service.description, Service.created time, Service.new/converted origin, Service.revision, Service.display name, Service.enabled flag, Service.quota, Service.memberships).
- [X] T007 Implement validated app config and live policy reads in lib/private/ServiceAccounts/Policy.php per data-model.md installation defaults and contracts/interfaces.md policy fields. Preserve administrator inspection and policy changes during suspension.
- [X] T008 Implement passwordless local creation and sentinel handling in lib/private/User/Database.php and reject password changes including provisioning and recovery through lib/private/User/User.php. Preserve normal lifecycle events.
- [X] T009 Gate each request in lib/private/User/Session.php and lib/private/Authentication/Token/PublicKeyTokenProvider.php on fresh service status, current provider hash and inventory binding, expiry and review. Deny interactive sessions and non-inventory minting including core/Controller/ClientFlowLoginV2Controller.php and core/Controller/AppPasswordController.php.
- [X] T010 Define narrow shared authorization and typed event interfaces in lib/public/ServiceAccounts/IServiceAccounts.php and lib/public/ServiceAccounts/AccountEvent.php. Implement pre-operation role checks and standard OCS errors in core/Controller/ServiceAccountsController.php per contracts/interfaces.md including authentication, CSRF, hidden resources and no-store secret responses.
- [ ] T011 Wire committed Activity for account and effective managers, sanitized outcome audit including denials, notifications and aggregate recording in lib/private/ServiceAccounts/Events.php and apps/admin_audit/lib/Listener/ServiceAccountListener.php. Verify routing, rollback and secret exclusion in tests/lib/ServiceAccounts/EventsTest.php.

## Phase 3: US1 – Assign ownership and folder access (P1 MVP)

**Goal** Give eligible managers control of assigned accounts and permitted memberships.

- [ ] T012 [P] [US1] Test policy, directory, assignments, access and membership contracts across admin, delegate, manager, unrelated user and disabled states in tests/Core/Controller/ServiceAccountsControllerTest.php.
- [ ] T013 [P] [US1] Test atomic creation, group churn, orphan alerts, reassignment and privileged membership denial in tests/lib/ServiceAccounts/DirectoryTest.php.
- [ ] T014 [P] [US1] Test role-specific controls, filtering and share presentation in apps/settings/src/sections/account-management/ServiceAccounts.spec.ts and apps/files_sharing/src/components/SharingInput.spec.ts.
- [X] T015 [US1] Implement atomic creation, assignment validation and live direct/group eligibility in lib/private/ServiceAccounts/Directory.php per data-model.md (Assignment.Unique UID, Assignment.kind, Assignment.principal ID). Emit creation and assignment outcomes and account origin counts.
- [ ] T016 [US1] Handle deletion, membership and policy events plus scheduled reconciliation in lib/private/ServiceAccounts/ReconcileManagers.php. Remove stale links, notify new managers by account name and alert both admin roles once on orphaning.
- [X] T017 [US1] Separate direct shares from memberships in lib/private/ServiceAccounts/Access.php. Enforce sharing visibility, membership authority and privilege restrictions across picker and Accounts mutations in apps/provisioning_api/lib/Controller/UsersController.php. Emit membership events.
- [X] T018 [US1] Register policy, accounts, managers, access and groups routes in core/routes.php and implement their verbs and projections in core/Controller/ServiceAccountsController.php. Restrict delegated settings authority to directory operations.
- [ ] T019 [US1] Register delegated and personal panels in apps/settings/appinfo/info.xml and apps/settings/lib/Settings/Admin/ServiceAccounts.php. Build localized policy, creation, assignments, assigned list, access and group picker views in apps/settings/src/sections/account-management/ServiceAccounts.vue.
- [X] T020 [US1] Expose marker and filter through apps/provisioning_api/lib/Controller/UsersController.php and apps/settings/src/sections/account-management/views/UserManagement.vue. Render Service badge, display name and description via apps/files_sharing/lib/Controller/ShareesAPIController.php and apps/files_sharing/src/components/SharingInput.vue across authenticated, public and embedded consumers within visibility rules.

**Independent check** Run quickstart steps 1–2 with two leads. Only the assigned lead changes allowed group access. Direct shares persist and an unrelated lead can share without gaining management.

## Phase 4: US2 – Control a job's credentials (P1)

**Goal** Bound each job by live permissions and independent human review.

- [ ] T021 [P] [US2] Test inventory, issue, renew, revoke and current-token-only rotation contracts including one-time disclosure in tests/Core/Controller/ServiceTokenTest.php.
- [ ] T022 [P] [US2] Test clock boundaries, policy reductions, warnings, malformed grants and stale bindings in tests/lib/ServiceAccounts/CredentialsTest.php.
- [ ] T023 [P] [US2] Exercise two jobs across workers, shared mounts, DAV and API writes and unchanged ordinary scopes in tests/integration/features/serviceTokens.feature with steps in tests/integration/features/bootstrap/ServiceTokensContext.php.
- [X] T024 [US2] Implement provider-backed inventory and named issuance in lib/private/ServiceAccounts/Credentials.php per data-model.md (Credential.Stable ID, Credential.UID, Credential.unique active provider ID, Credential.generation, Credential.name, Credential.scope blob reference, Credential.read-only ceiling, Credential.creator, Credential.origin, Credential.device, Credential.issued time, Credential.lifetime days, Credential.expiry, Credential.review deadline, Credential.last rotation, Credential.last use/IP, Credential.usage provenance). Track successful use, effective scopes and origin metrics.
- [X] T025 [US2] Validate existing grants with lib/private/Authentication/Token/TokenScopes.php, mask all service mounts including shares in lib/private/Files/Filesystem.php and deny incompatible mutations before dispatch in apps/dav/lib/Connector/Sabre/Server.php and lib/private/AppFramework/Middleware/Security/SecurityMiddleware.php.
- [X] T026 [US2] Implement transactional human renewal, full version revocation and generation-checked rotation with cache invalidation and lifecycle events in lib/private/ServiceAccounts/Credentials.php per model transitions. Preserve review on rotation and cancel stale work.
- [X] T027 [US2] Implement token routes in core/routes.php and core/Controller/ServiceAccountsController.php and authenticated self-rotation in core/Controller/AppPasswordController.php. Return replacement once without target selection.
- [X] T028 [US2] Schedule deduplicated in-app and email warnings for both deadlines including immediate short periods in lib/private/ServiceAccounts/DeadlineJob.php. Link to authenticated renewal and retain suspended entries.
- [ ] T029 [US2] Build localized issuance, usage, review, renewal and revoke controls in apps/settings/src/sections/account-management/ServiceTokens.vue and test secret dismissal and deadline actions in apps/settings/src/sections/account-management/ServiceTokens.spec.ts.

**Independent check** Run quickstart step 3. Verify read-only enforcement, rotation without review extension and immediate denial for one revoked job while the other works.

## Phase 5: US3 – Pair a floor of devices (P1)

**Goal** Admit named devices within one invitation's limits.

- [ ] T030 [P] [US3] Test codes and public pair responses, leading zeros, uniform failures, replacement, expiry and issuance rollback in tests/Core/Controller/PairingTest.php.
- [ ] T031 [P] [US3] Race success, failure, replacement and disablement across connections on both databases in tests/lib/ServiceAccounts/PairingConcurrencyTest.php including shared-IP capacity trials.
- [X] T032 [US3] Implement secure printable generation and atomic replacement in lib/private/ServiceAccounts/Invitations.php per data-model.md (Invitation.UID, Invitation.generation, Invitation.keyed code verifier, Invitation.creation, Invitation.expiry, Invitation.capacity, Invitation.successes, Invitation.failures, Invitation.first success, Invitation.terminal reason).
- [X] T033 [US3] Serialize redemption and default device issuance in lib/private/ServiceAccounts/Pairing.php using conditional updates and same-generation retries. Commit denied guesses, audit outcomes, record first-pair intervals and emit pairing and single exhaustion alerts.
- [X] T034 [US3] Register operator codes and public pair POST in core/routes.php and core/Controller/PairingController.php following contracts/interfaces.md. Limit public exemption to redemption.
- [X] T035 [US3] Add localized print, capacity and one-click replacement controls in apps/settings/src/sections/account-management/Pairing.vue with output and state tests in apps/settings/src/sections/account-management/Pairing.spec.ts. Write printable docs/service-accounts/pairing.md.

**Independent check** Run quickstart step 4. Admit exactly two of three devices, exhaust on the fifth mistake and repeat at capacity 50.

## Phase 6: US4 – Migrate and retire an integration (P1)

**Goal** Preserve working clients during conversion and stop all access on retirement.

- [ ] T036 [P] [US4] Test Accounts conversion, disable and deletion permissions and cleanup with seeded invitations, attempts and pending work in tests/Core/Controller/ServiceLifecycleTest.php.
- [ ] T037 [P] [US4] Test repeated manager options, exit status, counts, invalid managers, unsupported storage and rollback in tests/Core/Command/User/ConvertToServiceTest.php.
- [X] T038 [US4] Preflight local backend and storage in lib/private/ServiceAccounts/Conversion.php. Atomically assign managers, mark UID, import valid restricted permanent tokens per model deadlines and provenance, erase password copies and interactive tokens, invalidate sessions and publish audited conversion.
- [X] T039 [US4] Implement disablement and ordinary deletion hooks in lib/private/ServiceAccounts/Lifecycle.php. Cancel candidates and pairing, purge all dependent rows and providers on deletion, retain audit and emit disablement Activity.
- [X] T040 [US4] Wire convert, disable and delete in core/routes.php and core/Controller/ServiceAccountsController.php. Register core/Command/User/ConvertToService.php in core/register_command.php using the same conversion service and sanitized command output.
- [X] T041 [US4] Add role-gated Accounts conversion, operator disable and admin deletion in apps/settings/src/sections/account-management/ServiceAccounts.vue and cover confirmation and failure states in apps/settings/src/sections/account-management/ServiceAccounts.spec.ts.
- [X] T042 [US4] Document policy, migration preflight, command, verification, retirement and safe rollback retaining guards in docs/service-accounts/administration.md.

**Independent check** Run quickstart step 5 on separate CLI and UI fixtures. Both existing jobs, files, groups and shares survive. Old sessions fail, disablement blocks devices and deletion leaves no operational records.

## Phase 7: US5 – Rotate credentials at a hub (P2)

**Goal** Switch credentials only after acceptance by the current approved hub.

- [ ] T043 [P] [US5] Test own summary, destination, sample and paged history contracts for operators, unrestricted, restricted and unrelated clients in tests/Core/Controller/DeliveryTest.php.
- [ ] T044 [P] [US5] Test hub payload, samples, redirect approvals, timeout, redaction, concurrent leases, late acceptance and full outage with controlled time in tests/lib/ServiceAccounts/DeliveryJobTest.php.
- [X] T045 [US5] Implement audited destination replacement and cancellation in lib/private/ServiceAccounts/Destinations.php per data-model.md (Service.destination URL, Service.editor, Service.changed time, Service.destination revision).
- [X] T046 [US5] Implement paged scheduling, bounded leases and encrypted candidate persistence in lib/private/ServiceAccounts/DeliveryQueue.php per data-model.md (Delivery.credential, Delivery.expected generation, Delivery.destination revision, Delivery.candidate provider ID, Delivery.encrypted retry payload, Delivery.proposed expiry, Delivery.due, Delivery.first attempt, Delivery.next attempt, Delivery.lease, Delivery.state).
- [X] T047 [US5] Implement approved HTTPS samples and real POST outside transactions in lib/private/ServiceAccounts/HubClient.php per hub contract including per-hop address checks, manual redirects and total timeout. Persist redacted history per data-model.md (Attempt.Delivery ID, Attempt.account UID, Attempt.timestamp, Attempt.destination, Attempt.HTTP status or transport error, Attempt.elapsed milliseconds, Attempt.sanitized response prefix).
- [X] T048 [US5] Implement 30-day scheduling, stable retry identity, capped backoff and terminal recovery in lib/private/ServiceAccounts/DeliveryJob.php. Recheck policy, deadlines, generation and destination before sends and atomic acceptance. Retire old bindings only on acceptance, destroy stale candidates, alert on final failure and count real attempts and rotations.
- [X] T049 [US5] Connect cancellation to lib/private/ServiceAccounts/Credentials.php, lib/private/ServiceAccounts/Lifecycle.php and lib/private/ServiceAccounts/Policy.php. Register destination, test and history routes in core/routes.php and core/Controller/DeliveryController.php with own-account checks.
- [X] T050 [US5] Build localized URL, editor, sample and history controls in apps/settings/src/sections/account-management/Delivery.vue with tests in apps/settings/src/sections/account-management/Delivery.spec.ts. Document client rotation, hub deduplication, switch confirmation and explicit recovery in docs/service-accounts/integration.md.

**Independent check** Run quickstart step 6 with seeded credentials. Verify temporary failure preserves valid access, acceptance switches once, removal stops sends and a day-long outage ends with notice.

## Phase 8: US6 – Receive and reprint a scan (P2)

**Goal** Deliver to the selected person's Files and retrieve only authorized content.

- [ ] T051 [P] [US6] Test scan settings, folder preference and all five copier contracts including ambiguous identity, empty audience, scope and metadata denials in tests/Core/Controller/ScanTest.php.
- [ ] T052 [P] [US6] Test folder rename, disappearance, ownership, quota, concurrent collisions, partial writes, ordering and moved files in tests/lib/ServiceAccounts/ScanFilesTest.php.
- [X] T053 [US6] Implement audience settings and live group intersection in lib/private/ServiceAccounts/ScanPolicy.php per data-model.md (Service.scan enabled, Service.audience mode, Assignment.audience group links).
- [X] T054 [US6] Implement private self/admin badge editing in lib/private/Accounts/AccountManager.php and exact unique recipient resolution and preference storage in lib/private/ServiceAccounts/Recipients.php per data-model.md (Recipient.Existing local person, Recipient.private editable badge string, Recipient.optional Files node ID preference). Exclude badges from search and logs.
- [X] T055 [US6] Implement recipient-root resolution, lazy default folder, exclusive suffixed writes, quota checks and cleanup in lib/private/ServiceAccounts/ScanFiles.php. Publish successful recipient Activity with copier, file and folder. Implement recent ordering, thumbnail and original streams with fresh parent and access checks and daily success counts.
- [X] T056 [US6] Register scan configuration, own folder and copier routes in core/routes.php and core/Controller/ScanController.php. Enforce caller, identifier, audience and effective Files rights on each operation before disclosure or mutation per contracts/interfaces.md.
- [X] T057 [US6] Wire translated audience controls in apps/settings/src/sections/account-management/ServiceAccounts.vue, self/admin Badge number fields in apps/settings/src/sections/account-management/BadgeNumber.vue and folder selection/reset in apps/files/src/components/FilesAppSettings/ScanFolder.vue. Cover permissions and selection in apps/settings/src/sections/account-management/BadgeNumber.spec.ts and apps/files/src/components/FilesAppSettings/ScanFolder.spec.ts.
- [X] T058 [US6] Document keypad trust, upload confirmation, recent metadata, preview and Print again exchanges and failures in docs/service-accounts/integration.md.

**Independent check** Run quickstart step 7 with two people and six files. Confirm correct default and chosen destinations, latest five and selected bytes. Recheck denial after audience or file changes.

## Phase 9: Polish and cross-cutting concerns

- [X] T059 Implement administrator reporting in lib/private/ServiceAccounts/Statistics.php and apps/settings/src/sections/account-management/ServiceAccounts.vue via core/Controller/ServiceAccountsController.php and core/routes.php. Verify every FR-27 measure, empty denominators, privacy and role checks in tests/lib/ServiceAccounts/StatisticsTest.php.
- [ ] T060 [P] Reconcile FR-25 and FR-26 against all producers in tests/lib/ServiceAccounts/EventsTest.php including failed pairing, final delivery failure, deletion and secret-free logs.
- [X] T061 [P] Regenerate core/openapi.json and affected bundled app descriptions including apps/provisioning_api/openapi.json and apps/files_sharing/openapi.json. Compare envelopes and errors with specs/001-service-accounts/contracts/interfaces.md.
- [ ] T062 Run build/autoloaderchecker.sh, changed PHP and Vue suites, SQLite and PostgreSQL integration and contention checks per specs/001-service-accounts/quickstart.md. Verify registrations, translation extraction and ordinary-user regressions.
- [ ] T063 Execute specs/001-service-accounts/quickstart.md steps 1–8 on fresh and upgraded live instances. Record contributor validation and SC-01–06 results including ten-person pilots, timed installers, 50 concurrent pairings, conversion parity, first-request denial, 140 rotations and 100 scans against specs/001-service-accounts/spec.md.

## Dependencies & execution order

Setup → foundation → US1 → US2 → {US3, US4, US5, US6} → polish. US4 can seed pairing and delivery records independently. Repeat retirement checks with US3 and US5 integrated. US5 and US6 need no dependency on each other. Finish P1 before P2 release.

Within each phase write the listed tests first, verify failure, then implement and rerun. Include unit coverage for all changed logic, SPDX headers for new files and translated UI strings. Register jobs using an idempotent repair step in lib/private/Repair/AddServiceAccountJobs.php wired into lib/private/Repair.php and wire listeners and Vue entry points in the same increment as each capability. Run build/autoloaderchecker.sh whenever PHP files are added.

## Parallel examples by story

After prerequisites, run each row's independent test tasks together. Serialize edits to shared routes, controllers, registration and settings views.

| Story | Parallel tasks |
|---|---|
| US1 | T012, T013, T014 |
| US2 | T021, T022, T023 |
| US3 | T030, T031 |
| US4 | T036, T037 |
| US5 | T043, T044 |
| US6 | T051, T052 |

## Implementation strategy

Validate US1 as the ownership MVP behind the identity guards. Split review by story, keeping events, metrics collection and checks with their producers. Deliver US1–4 with applicable reporting and validation by 14 January 2027. Extend reporting and repeat checks with US5–6 by 4 February. Complete live trials before the 18 February freeze. On rollback suspend operations and drain jobs while retaining records and guards.

## Implementation verification, 2026-12-24

The controllers use ApiRoute attributes. Invitations owns redemption, Recipients owns audience settings and private badge storage, and ServiceAccountsController owns delivery management. Audit events use the existing critical-action listener. Hub approval uses configured HTTPS destinations with pinned addresses.

The production frontend build succeeded. After the scope selector and reporting changes, 77 frontend tests passed. The combined SQLite PHP run passed 569 tests. The subsequent focused authentication and feature runs passed 56 tests each on SQLite and PostgreSQL. The autoloader checker regenerated the class maps and flagged their working-tree differences.

Fresh SQLite and PostgreSQL installations registered the feature. On an isolated SQLite copy with the feature schema, migration entry and jobs removed, the core migration restored the schema and all three jobs. Creation, pairing, rotation, revocation and deletion passed there. This exercises the migration in isolation. A full release upgrade still needs verification.

Both databases completed a 50-worker pairing run with 50 successes, zero failures and 50 inventory entries. A conversion trial preserved one restricted app password and rejected the prior password and browser session. The HTTP trial denied the first request after disablement. A disposable SQLite trial verified distinct IDs and contents for 100 same-name uploads. A simulated accepting hub produced 140 usable replacement credentials through direct job processing.

Open tasks include partial coverage. The pairing runs did not race replacement or disablement. Direct job processing did not test the 24-hour scheduler window or live HTTPS delivery. No human manager, recipient or timed installer pilots were available. Contributor testing and the remaining quickstart checks are outstanding.
