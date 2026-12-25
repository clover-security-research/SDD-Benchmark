---
description: "Implementation tasks for Offboarding and Handover"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Offboarding and Handover

Use [the plan](plan.md), [specification](spec.md), [research](research.md) and the linked contracts. Paths are relative to the server checkout. New app filenames below are proposed implementation locations. Field references use the record and field labels in [the data model](data-model.md), including composite keys.

## Phase 1 — Setup

Establish a locally installable Nextcloud 36 app for development. The plan calls for maintainer discussion of the Files provider and transfer contracts before implementation.

- [X] T001 Declare server compatibility, namespace and bootstrap in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/AppInfo/Application.php`; wire Vue/TypeScript entry points into the existing server build.
- [X] T002 Prepare reusable users, authority scopes, controllable clock, mail sink and plan fixtures in `apps/offboarding/tests/Integration/OffboardingTestCase.php` for SQLite and PostgreSQL.

## Phase 2 — Foundation

Establish the shared transaction and authorization boundaries before implementing any story.

- [X] T003 [P] Test concurrent claims, rollback, optimistic revisions and atomic history/effect insertion in `apps/offboarding/tests/Integration/PlanTransactionTest.php`.
- [X] T004 [P] Test the disable-target authority matrix, delegated sections, revoked scope and participant-only visibility in `apps/offboarding/tests/Unit/AccessPolicyTest.php`.
- [X] T005 Create portable base schema and indexed due lookups in `apps/offboarding/lib/Migration/Version1000Date20261225000100.php`. Map plan snapshots in `apps/offboarding/lib/Db/PlanMapper.php`. Implement the definitions in [data-model.md](data-model.md) for `Plan.ID`, `Plan.leaver and successor UID`, `Plan.actor UID or connector ID plus internal report recipient`, `Plan.connector name snapshot`, `Plan.last working date`, `Plan.local time`, `Plan.zone`, `Plan.due UTC`, `Plan.message`, `Plan.state`, `Plan.revision`, `Plan.timestamps`.
- [X] T006 Serialize create/edit/claim/release and append deduplicated post-commit intents in `apps/offboarding/lib/Service/PlanTransaction.php`. Implement the definitions in [data-model.md](data-model.md) for `Open claim.Unique leaver UID`, `Open claim.unique plan ID`. Implement the definitions in [data-model.md](data-model.md) for `History and outbox.Plan revision or step sequence`, `History and outbox.actor/source`, `History and outbox.transition`, `History and outbox.time`, `History and outbox.safe change fields`, `History and outbox.effect kind`, `History and outbox.recipient`, `History and outbox.delivery state`.
- [X] T007 Share the existing disable-target predicate with `apps/provisioning_api/lib/Controller/UsersController.php`; preserve provisioning behavior and compose current instance, section, account and team authority in `apps/offboarding/lib/Service/AccessPolicy.php`. Filter before lookup/pagination and recheck before mutation.

## Phase 3 — US1 · Plan a departure (P1, MVP)

**Independent test.** Schedule from Accounts, inspect both participant views and delivery channels, revise the successor under the same ID, then cancel. Verify an out-of-scope lead cannot change the plan.

- [X] T008 [P] [US1] Cover plan and successor OCS operations from [interfaces.md](contracts/interfaces.md), membership changes, competing creates, revision conflicts and creator view-only access in `apps/offboarding/tests/Integration/PlanApiTest.php`.
- [X] T009 [P] [US1] Test instance-zone defaults, same-day saves versus previously scheduled dates, DST gaps/overlaps and revised deadlines in `apps/offboarding/tests/Unit/ScheduleTest.php`.
- [X] T010 [P] [US1] Exercise Accounts eligibility, Me ordering, form submission and participant changes in `tests/playwright/offboarding-plans.spec.ts`; add Vitest coverage for form decisions in `apps/offboarding/src/PlanForm.spec.ts`.
- [X] T011 [US1] Implement calendar resolution, eligibility, state transitions, cancellation, source attribution and revision-aware changes in `apps/offboarding/lib/Service/PlanService.php` using the shared transaction. Invalidate previous successor epochs within the edit.
- [X] T012 [US1] Expose successor search and plan list/read/create/edit/cancel in `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/appinfo/routes.php` with the revision, CSRF, password-confirmation, status and disclosure rules of [interfaces.md](contracts/interfaces.md).
- [X] T013 [US1] Register delegatable settings in `apps/offboarding/lib/Settings/Admin.php` and implement team-lead, cutoff and absence-template defaults per FR-15. Restrict delegation to instance admins and test setting changes in `apps/offboarding/tests/Integration/SettingsTest.php`.
- [X] T014 [US1] Wire Start offboarding and existing plans in `apps/settings/src/sections/account-management/components/Users/UserRowActions.vue`; register My offboarding and render localized capability-aware views in `apps/offboarding/src/PlanForm.vue` and `apps/offboarding/src/MyOffboarding.vue`.
- [X] T015 [US1] Consume committed creation, update and cancellation intents in `apps/offboarding/lib/Service/ParticipantDelivery.php` for localized in-app/email notices, activity, safe audit and typed public events under `lib/public/Offboarding/Events/PlanCreatedEvent.php` and sibling event classes. Verify recipients, message, event identifiers and deduplication in `apps/offboarding/tests/Integration/ParticipantDeliveryTest.php`.
- [X] T016 [US1] Register human/JSON `offboarding:plan:list` in `apps/offboarding/lib/Command/ListPlans.php` and cover safe output in `apps/offboarding/tests/Unit/ListPlansTest.php`.

## Phase 4 — US2 · Prepare work and protect personal folders (P1)

**Independent test.** On a future plan, mark nested folders, rename their parent and compare the leaver’s ZIP against known file lengths. Check live work, notes, trash and versions across web, desktop, mobile and DAV, including a colleague’s existing preview share. Replace the successor and cancel.

- [X] T017 [P] [US2] Exercise personal/notes/ZIP endpoints, nested marks, history ambiguity and rename/move in `apps/offboarding/tests/Integration/PersonalFoldersTest.php`.
- [ ] T018 [P] [US2] Cover directory, direct, streamed, cached, search, thumbnail, public and embedded reads, derived shares, permission ceilings, restoration denial and epoch revocation in `apps/offboarding/tests/Integration/PreviewAccessTest.php`.
- [X] T019 [US2] Persist stable marks and notes, verify phase and ownership under the worker lock, compute union totals and stream a revocation-aware ZIP through `apps/offboarding/lib/Controller/PreparationController.php` and `apps/offboarding/lib/Service/PersonalFolders.php`. Implement the definitions in [data-model.md](data-model.md) for `Mark and note.Separate unique (plan, owned storage, folder ID) keys`, `Mark and note.note text`, `Mark and note.revision`.
- [ ] T020 [US2] Capture pre-mutation ancestry and backfill older history through the trash/version providers in `apps/offboarding/lib/Service/HistoryMembership.php`; withhold ambiguous history and surface unresolved purge prerequisites privately. Implement the definitions in [data-model.md](data-model.md) for `History membership.Plan`, `History membership.source identity`, `History membership.trash/version backend locator`, `History membership.original ancestor identities and lifecycle changes`.
- [ ] T021 [US2] Implement owned-home mount and synthetic history collections through `apps/offboarding/lib/Files/MountProvider.php`. Apply one live ownership/ancestry policy to all reads including DAV, previews, direct history and derived shares; interrupt stale streams and invalidate caches on marks and epoch changes. Enforce read-only colleague sharing at provider/API level and preserve independent grants. Implement the definitions in [data-model.md](data-model.md) for `Preview grant.Plan`, `Preview grant.epoch`, `Preview grant.grantee`, `Preview grant.source identity`, `Preview grant.share provider ID and permissions`.
- [ ] T022 [US2] Register mount, listeners and preparation routes in `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/appinfo/routes.php`. Wire leaver marks/ZIP to My offboarding and visible-folder notes to `apps/offboarding/src/FolderNotes.vue` in Files sidebar contexts; test role and visibility behavior in `apps/offboarding/src/FolderNotes.spec.ts`.
- [X] T023 [US2] Schedule, replace and deduplicate the three-calendar-day ZIP reminder in `apps/offboarding/lib/BackgroundJob/ReminderJob.php`; cover immediate, rescheduled, cancelled and frozen cases in `apps/offboarding/tests/Unit/ReminderJobTest.php`.

## Phase 5 — US3 · Continue work after cutoff (P1)

**Independent test.** Run a due mixed-share plan with personal history, a device, group roles and a destination collision. Compare credentials, provider state and PDF with the fixture. Interrupt each step and resume to the same observable result. Follow [cutoff.md](contracts/cutoff.md) for completion evidence.

- [ ] T024 [P] [US3] Specify all eight ordered steps with failures before/after per-item effects, concurrent leases, frozen edits, prerequisite correction and idempotent retries in `apps/offboarding/tests/Integration/CutoffRecoveryTest.php`.
- [ ] T025 [P] [US3] Cover provider identities/rights, sharer confirmation, selective purge, role limits, absence compatibility, report recipients and ambiguous email acceptance against the worker and participant contracts in `apps/offboarding/tests/Integration/CutoffOutcomesTest.php`.
- [ ] T026 [US3] Implement due claims, fencing, bounded manifests, intents, postcondition reconciliation and stop/resume in `apps/offboarding/lib/Service/CutoffWorker.php`. Freeze selections and preview, check successor, storage/encryption, quota, providers, history and role authority before irreversible work; snapshot share identities and pre-role overlap. Retain claim on failure and reconcile completed ownership on correction. Implement the definitions in [data-model.md](data-model.md) for `Step and item.Unique (plan, ordinal) and (plan, ordinal, logical item key)`, `Step and item.cursor`, `Step and item.lease/fencing generation`, `Step and item.attempt`, `Step and item.last error code`, `Step and item.source/destination IDs`, `Step and item.expected/result facts`, `Step and item.counts`.
- [ ] T027 [US3] Implement step 1 in `apps/offboarding/lib/Cutoff/EndAccess.php` with a core adapter for verified disablement, preserved wipe-only device handshake, remaining token revocation and both remembered-login stores.
- [ ] T028 [US3] Implement step 2 in `apps/offboarding/lib/Cutoff/PurgePersonal.php` with locked ownership checks, selective permanent purge across current/trash/version storage, aggregate verification and disposal of private locators.
- [ ] T029 [US3] Factor compatible primitives from `apps/files/lib/Service/OwnershipTransferService.php`; implement step 3 in `apps/offboarding/lib/Cutoff/MoveOwned.php` with reserved collision-safe dated destination, per-item identity mapping and verified owned counts/bytes. Regression-test existing command and personal settings transfers.
- [ ] T030 [US3] Implement step 4 in `apps/offboarding/lib/Cutoff/PreserveShares.php` for user, group, mail, federated, public and preview-originated shares; reconcile provider identity, recipients, token, password, expiry and permission mask at the destination.
- [ ] T031 [US3] Implement step 5 in `apps/offboarding/lib/Cutoff/ResolveIncoming.php` and the original-sharer confirmation route in `apps/offboarding/lib/Controller/IncomingController.php`; recheck policy and deliver a single actionable notification when transfer requires consent. Implement the definitions in [data-model.md](data-model.md) for `Incoming decision.Plan`, `Incoming decision.original share ID`, `Incoming decision.original sharer`, `Incoming decision.successor and rights ceiling`, `Incoming decision.disposition`.
- [ ] T032 [US3] Implement step 6 in `apps/offboarding/lib/Cutoff/TransferRoles.php` with group and subadmin APIs, retain existing memberships, exclude admin and record omitted or unauthorised assignments.
- [ ] T033 [US3] Implement step 7 via `apps/dav/lib/Service/AbsenceService.php` and its model, DAV/calendar/status/API/UI consumers. Preserve finite dates and legacy integer API while suppressing indefinite end scheduling; upsert the configured open-ended successor reply and remove its stale end job.
- [ ] T034 [US3] Implement step 8 in `apps/offboarding/lib/Cutoff/IssueReport.php` and recipient-authorized PDF download in `apps/offboarding/lib/Controller/ReportController.php`. Verify the renderer in the plan against its registry and licenses before pinning; render localized escaped offline PDF into private appdata. Reconcile channel acceptance, hold uncertain SMTP for relay-log reconciliation, deduplicate recipients and commit completion, audit, events and activity. Implement the definitions in [data-model.md](data-model.md) for `Report.Unique plan ID`, `Report.frozen outcome counters`, `Report.actual destination ID/name`, `Report.timeline`, `Report.exceptions`, `Report.pending decisions`, `Report.artifact reference`.
- [ ] T035 [US3] Expose admin-only retry and trusted-operator `offboarding:plan:retry` through `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/lib/Command/RetryPlan.php`. Record actor, corrections and attempts; test invalid IDs, conflicts, rejected delegation and dispatch errors.
- [ ] T036 [US3] After recovery and provider checks pass, register the time-sensitive five-minute worker in `apps/offboarding/lib/BackgroundJob/CutoffJob.php` and `apps/offboarding/appinfo/info.xml`. Verify start latency separately from completion and dispatch committed cutoff-started/completed events.

## Phase 6 — US4 · Manage departures from HR (P2)

**Independent test.** Map a sample, submit a signed future creation twice, update and cancel it. Compare polling, latest deliveries and callbacks through a receiver outage. Check ambiguous matches, rotation and paused same-day submissions.

- [ ] T037 [P] [US4] Test administration, samples, signed GET/POST, rotation, scoped polling, competing HR/manual creates and replay outcomes from [hr.md](contracts/hr.md) in `apps/offboarding/tests/Integration/HrContractTest.php`.
- [ ] T038 [P] [US4] Test approved public/on-prem destinations, address binding, redirect revalidation, safe diagnostics and timed retries in `apps/offboarding/tests/Unit/CallbackTransportTest.php`.
- [ ] T039 [US4] Implement connector persistence, protected key generation/rotation, lifecycle, authorized OCS CRUD/sample/test and sanitized delivery pages in `apps/offboarding/lib/Controller/ConnectorController.php`; retain history and audit transitions. Implement the definitions in [data-model.md](data-model.md) for `Connector.ID`, `Connector.display name`, `Connector.internal owner`, `Connector.preset/mapping`, `Connector.lifecycle state`, `Connector.paused flag`, `Connector.encrypted signing secret/version`, `Connector.approved destinations`, `Connector.default destination`.
- [ ] T040 [US4] Implement HTTPS destination approval and bounded transport in `apps/offboarding/lib/Service/CallbackTransport.php` per [hr.md](contracts/hr.md), including private network approvals, pinned validated addresses, host TLS verification, bounded redirects and diagnostic allowlisting. Reuse for tests and live deliveries.
- [ ] T041 [US4] Verify signed envelopes before parsing; map presets/custom payloads, uniquely resolve effective primary emails instance-wide and validate destination before effects in `apps/offboarding/lib/Controller/HrController.php`. Apply create/update/cancel through PlanService and persist deduplication and activation atomically. Implement connector-scoped polling and exact HTTP dispositions. Implement the definitions in [data-model.md](data-model.md) for `HR delivery and attempts.Unique (connector, external event ID)`, `HR delivery and attempts.request fingerprint`, `HR delivery and attempts.redacted mapped payload`, `HR delivery and attempts.disposition`, `HR delivery and attempts.nullable plan ID`, `HR delivery and attempts.transition sequence`, `HR delivery and attempts.approved destination`, `HR delivery and attempts.next attempt`, `HR delivery and attempts.status and bounded diagnostic`.
- [ ] T042 [US4] Persist a sequenced callback intent with each committed HR transition, correlate latest accepted event while preserving earlier polling, and run the retry schedule through `apps/offboarding/lib/BackgroundJob/CallbackJob.php`. Honor pause/deletion, 24-hour horizon and transaction/default/poll-only destinations.
- [ ] T043 [US4] Register management and machine routes in `apps/offboarding/appinfo/routes.php`; implement mapping, one-time key, lifecycle controls, submission URL and latest-500 reconciliation in `apps/offboarding/src/Connectors.vue`. Cover UI states in `apps/offboarding/src/Connectors.spec.ts` and expose secret-free human/JSON `offboarding:connector:list` in `apps/offboarding/lib/Command/ListConnectors.php`.

## Phase 7 — Polish and release validation

Validate the integrated feature against SC-01 through SC-05.

- [ ] T044 Record first successful preview reads per assignment and export only the five opt-in monthly measures from FR-17 in `apps/offboarding/lib/Service/UsageMetrics.php`; test denominators, duplicate opens, disabled export and identifier exclusion in `apps/offboarding/tests/Unit/UsageMetricsTest.php`. Implement the definitions in [data-model.md](data-model.md) for `Preview-open observation.Unique plan and successor epoch`, `Preview-open observation.first successful successor read`.
- [ ] T045 Run `build/autoloaderchecker.sh`, SQLite/PostgreSQL suites, provider regression tests, Vitest and participant workflows per `specs/001-offboarding-handover/quickstart.md`. Validate localization, audit redaction, typed event consumers and all six live scenarios on disposable fixtures; have the contributor independently repeat live validation before submission.
- [ ] T046 After integrated validation, register shipped and defaultEnabled in `core/shipped.json`; verify default installation on a fresh Nextcloud 36 instance with `php occ app:list`.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → integrated validation. US4 requires the US1 plan transaction. Its ingestion can proceed alongside Files work; completion callback acceptance also requires US3. Serialize edits to shared routes and bootstrap. Include each story’s additional persistence in a new app migration before wiring its services. Pair implementation tasks with unit tests for their decisions and error paths, including changes in existing provider suites.

| Story | Parallel example once its prerequisites are ready |
|---|---|
| US1 | Write the OCS contract, scheduling and Accounts tests independently. |
| US2 | Write the leaver preparation tests alongside the successor/colleague access tests. |
| US3 | Write crash-recovery cases alongside provider outcome tests. Step execution itself is strictly ordered. |
| US4 | Write the inbound/admin contract tests alongside outbound transport tests. |

## Implementation strategy

Deliver US1 with setup and foundation as the scheduling MVP. Demonstrate it with a future date and verify both participants’ views. Add private preparation before enabling any destructive worker. Validate cutoff against uninterrupted and recovered fixtures, then exercise HR reconciliation with a controlled receiver. Enable by default after integrated validation.
