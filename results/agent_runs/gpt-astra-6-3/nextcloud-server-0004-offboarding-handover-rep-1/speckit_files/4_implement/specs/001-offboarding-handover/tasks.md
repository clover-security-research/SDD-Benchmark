<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks: Offboarding and Handover

Follow [spec.md](spec.md), [plan.md](plan.md) and [interfaces](contracts/interfaces.md). Paths start at repository root. Each [P] group can run concurrently after preceding prerequisites. Write failing behavior tests first and extend unit coverage alongside every logic change, including provider changes. Use SPDX headers and run `bash build/autoloaderchecker.sh` whenever adding PHP files.

## Phase 1: Setup

- [ ] T001 Prepare a maintainer discussion using specs/001-offboarding-handover/research.md and obtain agreement on unsigned Setup effects, immediate preview, automatic role delegation and internal callback destinations before implementation.
- [ ] T002 Verify installed dependencies against registries and licenses using composer.lock and package-lock.json, identify a Unicode PDF renderer or seek dependency review, and prepare the isolated environment in specs/001-offboarding-handover/quickstart.md.
- [X] T003 Scaffold Nextcloud 36 metadata in apps/offboarding/appinfo/info.xml, IBootstrap registration in apps/offboarding/lib/AppInfo/Application.php and translated Vue/TypeScript settings and Files entries in vite.config.ts. Keep rollout disabled until acceptance.

## Phase 2: Foundational prerequisites

- [ ] T004 [P] Exercise migration upgrades, concurrent reservation acquisition, revision conflicts and rollback of history and dispatch in apps/offboarding/tests/Integration/PlanStoreTest.php.
- [X] T005 [P] Cover the existing disable authority matrix in apps/provisioning_api/tests/Controller/UsersControllerTest.php including delegated admins, protected targets and lost group authority.
- [ ] T006 Implement portable indexed schema in apps/offboarding/lib/Migration/Version1000Date20261224000100.php and transactional QBMapper operations in apps/offboarding/lib/Db/PlanMapper.php for [data-model.md](data-model.md) `Plan.ID`, `Plan.leaver UID`, `Plan.successor UID`, `Plan.immutable creator UID`, `Plan.manual or connector ID and name snapshot`, `Plan.message`, `Plan.working date`, `Plan.local hour`, `Plan.zone`, `Plan.UTC due`, `Plan.created/start/end times`, `Plan.status`, `Plan.revision`, `Plan.preview generation`, `Plan.reminder revision`, `Plan.latest HR event`, `Plan.destination node`, `Plan.failed step`, `Plan.safe code`. [data-model.md](data-model.md) `Open reservation.leaver UID`, `Open reservation.plan ID`. [data-model.md](data-model.md) `History and outbox.sequence`, `History and outbox.actor type/ID`, `History and outbox.time`, `History and outbox.transition or connector action`, `History and outbox.safe changes`, `History and outbox.step result`, `History and outbox.channel`, `History and outbox.recipient`, `History and outbox.due time`, `History and outbox.lease`, `History and outbox.tries`, `History and outbox.delivery receipt`.
- [X] T007 Extract the shared disable predicate from apps/provisioning_api/lib/Controller/UsersController.php into lib/public/User/IDisablePolicy.php with implementation in lib/private/User/DisablePolicy.php and bind in lib/private/Server.php.
- [ ] T008 Implement per-leaver locking, immutable audit and transactional transition recording in apps/offboarding/lib/Service/Transitions.php. Dispatch the five contracted ID-only app events after commit through apps/offboarding/lib/BackgroundJobs/Dispatch.php with leased delivery, receipt reconciliation and operator review of uncertain sends.
- [X] T009 Register authenticated OCS v2 endpoints incrementally via apps/offboarding/appinfo/routes.php and shared response handling in apps/offboarding/lib/Controller/BaseController.php with CSRF, contract errors, safe summaries and OpenAPI types.

## Phase 3: US1 — Arrange a departure (P1, scheduling MVP)

**Goal** Let authorized managers arrange, revise and cancel one departure per leaver (FR-01–07).

**Independent check** Schedule Ben as Ana with Me, repeat concurrently, replace the successor and cancel. Check identity, notifications, generation revocation, denied Dana access and unchanged originals past deadline. Repeat with the real mount after US2.

### Tests

- [ ] T010 [P] [US1] Test plans, successors and settings OCS contracts, pagination visibility, role changes, stale writes and creation switch in apps/offboarding/tests/Integration/SchedulingTest.php.
- [ ] T011 [P] [US1] Test DST gaps and folds, immediate scheduling, preserved deadlines, reminder deduplication and recipient events in apps/offboarding/tests/Unit/PlanServiceTest.php.
- [ ] T012 [P] [US1] Test Me ordering, required fields, zone display and allowed actions in apps/offboarding/src/Scheduling.spec.ts.

### Implementation

- [X] T013 [US1] Implement instance-only settings defaults and delegated section groups in apps/offboarding/lib/Controller/SettingsController.php and apps/offboarding/src/Admin.vue. Enforce separate current create, manage, view, retry and connector predicates in apps/offboarding/lib/Service/Policy.php before all reads and writes.
- [ ] T014 [US1] Resolve explicit local dates with the research DST rules in apps/offboarding/lib/Service/Deadline.php. Implement atomic create-or-update, reservation conflict reload, provenance retention, revision checks, scheduled and subsequent states, replacement and cancellation in apps/offboarding/lib/Service/PlanService.php. Invalidate generations and release reservations per model.
- [X] T015 [US1] Expose scoped list/detail, enabled instance successor search, create, patch and cancel in apps/offboarding/lib/Controller/PlansController.php with policy filtering before lookup, counts and paging.
- [X] T016 [P] [US1] Integrate Start offboarding into apps/settings/src/sections/account-management/components/Users/UserRowActions.vue and implement scheduling, management and My offboarding views in apps/offboarding/src/Scheduling.vue and apps/offboarding/src/Personal.vue with localized labels and revision conflict handling.
- [X] T017 [P] [US1] Queue creation mail and in-app notice, immediate successor assignment and contracted Activity entries in apps/offboarding/lib/Service/PlanNotifications.php. Schedule revision-aware three-local-day or immediate reminders in apps/offboarding/lib/BackgroundJobs/Reminder.php.

## Phase 4: US2 — Prepare work and protect private folders (P1)

**Goal** Provide filtered live work access and leaver controls (FR-08–11).

**Independent check** Seed nested marks, notes, versions, trash and a colleague grant. Move and unmark the parent, compare ZIP and totals, and verify child exclusion and denied writes across clients.

### Tests

- [ ] T018 [P] [US2] Cover personal, note, archive and grant contracts, ownership, acknowledgement, nested totals and stream revocation in apps/offboarding/tests/Integration/PreparationTest.php.
- [ ] T019 [P] [US2] Exercise DAV, history, direct IDs, cached thumbnails, search, downstream reads, denied mutations, replacement and cancellation in tests/integration/features/offboardingPreview.feature with bindings in tests/integration/features/bootstrap/OffboardingContext.php.
- [ ] T020 [P] [US2] Test sidebar visibility, warnings and aggregate-only summaries across Files contexts in apps/offboarding/src/Preparation.spec.ts.

### Implementation

- [ ] T021 [US2] Add migrations in apps/offboarding/lib/Migration/Version1000Date20261224000200.php and ownership-checked storage in apps/offboarding/lib/Db/PreparationMapper.php for [data-model.md](data-model.md) `Selection and note.plan`, `Selection and note.owner storage`, `Selection and note.folder ID`, `Selection and note.timestamp`, `Selection and note.plain note text`. [data-model.md](data-model.md) `Lineage and grant.stable item identity`, `Lineage and grant.deletion origin`, `Lineage and grant.ancestor IDs`, `Lineage and grant.history handles`, `Lineage and grant.plan generation`, `Lineage and grant.work root`, `Lineage and grant.successor`, `Lineage and grant.colleague UID`, `Lineage and grant.permissions`, `Lineage and grant.provider share ID`.
- [ ] T022 [US2] Implement deletion lineage and targeted permanent purge adapters in apps/files_trashbin/lib/Service/HandoverTrash.php and apps/files_versions/lib/Service/HandoverVersions.php. Resolve legacy identity, quarantine uncertainty and block unsafe purge.
- [ ] T023 [US2] Resolve current and retained ancestry, independent child marks, distinct totals, generation and grant checks in apps/offboarding/lib/Service/Visibility.php. Invalidate caches, DAV tags and grants on tree or plan changes and clean cancelled preparation in apps/offboarding/lib/Listener/InvalidatePreview.php.
- [X] T024 [P] [US2] Implement leaver-only mark and note writes with warnings acknowledged in apps/offboarding/lib/Controller/PreparationController.php and stream deduplicated hierarchical no-store ZIPs with safe names and repeated authorization in apps/offboarding/lib/Service/Archive.php.
- [ ] T025 [P] [US2] Register successor-only live root in apps/offboarding/lib/Mount/HandoverProvider.php with filtered storage and cache in apps/offboarding/lib/Mount/PreviewStorage.php and read-only history in apps/dav/lib/Connector/Sabre/HandoverHistory.php. Apply visibility to every access path and exclude incoming shares.
- [ ] T026 [US2] Implement successor work grants in apps/offboarding/lib/Controller/GrantsController.php and dependent read-only enforcement in apps/files_sharing/lib/Service/HandoverGrant.php. Revalidate each colleague read and prevent ordinary share bypass.
- [ ] T027 [US2] Wire folder actions, note sidebar and sharing into apps/offboarding/src/Preparation.vue and totals and download into apps/offboarding/src/Personal.vue. Apply visibility in authenticated, public and embedded views and suppress preparation controls outside authorized contexts.

## Phase 5: US3 — Continue work after cutoff (P1)

**Goal** Secure the account and finish eight recoverable steps in order (FR-12–20).

**Independent check** Run due and immediate fixtures with a device, all share types, mixed groups and private history. Interrupt each effect, retry and compare access, links, roles and PDF totals against inventory.

### Tests

- [ ] T028 [P] [US3] Test retry, confirmation and report contracts, concurrent workers, stale leases, missing successor, quota, collisions and interruptions after each effect in apps/offboarding/tests/Integration/CutoffTest.php.
- [ ] T029 [P] [US3] Verify ordinary ownership transfer compatibility and preserved provider restrictions in apps/files/tests/Service/OwnershipTransferServiceTest.php.
- [ ] T030 [P] [US3] Exercise device cessation, purge, absence readers, role exceptions, confirmation and report reconciliation in tests/integration/features/offboardingCutoff.feature and tests/integration/features/bootstrap/CutoffContext.php.

### Implementation

- [ ] T031 [US3] Persist recovery records, pending sharer decisions and protected reports in apps/offboarding/lib/Migration/Version1000Date20261224000300.php and apps/offboarding/lib/Db/ExecutionMapper.php for [data-model.md](data-model.md) `Attempt and effect.plan`, `Attempt and effect.step`, `Attempt and effect.attempt number`, `Attempt and effect.trigger actor`, `Attempt and effect.lease generation`, `Attempt and effect.start/end`, `Attempt and effect.result`, `Attempt and effect.safe reason`, `Attempt and effect.stable object key`, `Attempt and effect.intent`, `Attempt and effect.provider reference`, `Attempt and effect.outcome`, `Attempt and effect.count/byte delta`. [data-model.md](data-model.md) `Report.plan`, `Report.revision`, `Report.immutable totals`, `Report.history snapshot`, `Report.recipient UIDs`, `Report.protected PDF reference`.
- [ ] T032 [US3] Implement bounded ordered batches, generation fencing, object locks, intent reconciliation, interrupted attempts, confirmed totals and first-error stop in apps/offboarding/lib/Service/Executor.php. Resume only failed steps via apps/offboarding/lib/Controller/RetryController.php and display safe progress, reason and admin retry in apps/offboarding/src/Scheduling.vue.
- [ ] T033 [US3] Register minute UTC scans and a priority disable queue with oldest-due monitoring in apps/offboarding/lib/BackgroundJobs/Cutoff.php and apps/offboarding/appinfo/info.xml. Dispatch immediate saves synchronously from apps/offboarding/lib/Service/PlanService.php. Atomically freeze inventory writes, snapshot eligible grants and close preparation.
- [ ] T034 [US3] Implement step 1 in apps/offboarding/lib/Service/SecureAccount.php and lib/private/Security/HandoverAccess.php. Disable, request RemoteWipe before token revocation, preserve wipe-only acknowledgement, revoke sessions and remembered access and verify cessation even on partial failure. Then validate successor and snapshot inventory, shares and common groups.
- [ ] T035 [US3] Implement step 2 in apps/offboarding/lib/Service/Purge.php with targeted live and historical deletion bypassing trash, verified absence, private reference cleanup and aggregate retention. Stop on unsupported storage.
- [ ] T036 [US3] Extract reusable movement and restoration operations from apps/files/lib/Service/OwnershipTransferService.php. Implement step 3 in apps/offboarding/lib/Service/MoveWork.php with successor recheck, quota and backend preflight, atomic dated suffix allocation, hierarchy, identity mapping and partial-copy reconciliation.
- [ ] T037 [US3] Implement step 4 in apps/offboarding/lib/Service/OutgoingShares.php with provider rebinding for user, group, mail, federated and public shares plus eligible grants. Verify URLs, tokens, restrictions, passwords and expiry against transferred work only.
- [ ] T038 [US3] Implement step 5 in apps/offboarding/lib/Service/IncomingShares.php using pre-role group intersections. Notify outsiders with Re-share with successor and revalidate original ownership for once-only confirmation even after completion in apps/offboarding/lib/Controller/DecisionsController.php.
- [X] T039 [P] [US3] Implement step 6 in apps/offboarding/lib/Service/Roles.php adding missing memberships before group-admin roles, preserving prior assignments and recording skipped admin exceptions.
- [X] T040 [P] [US3] Implement step 7 in apps/dav/lib/Service/AbsenceService.php and its readers and persistence migration apps/dav/lib/Migration/Version36000Date20261224000400.php. Upsert exact-cutoff indefinite replies with configured substitutions while preserving bounded absences.
- [ ] T041 [US3] Implement step 8 in apps/offboarding/lib/Service/Report.php and apps/offboarding/lib/Controller/ReportController.php. Render paginated Unicode PDFs with all contracted totals and attempts, refresh on retries, enforce recipient checks on stable no-store links and reconcile separate PDF, in-app and account email receipts for creator and successor. Atomically complete, release reservation and queue Activity and events only after success.

## Phase 6: US4 — Coordinate departures with HR (P2)

**Goal** Support connector administration, idempotent HR changes and independent status delivery (FR-21–26).

**Independent check** Submit 100 identical pilot requests, sign an update, simulate an outage and withdraw. Compare one mutation, 99 duplicates, Live enforcement, ambiguous matches, logs and polling through eviction.

### Tests

- [ ] T042 [P] [US4] Cover connector OCS and signed JSON contracts, exact bytes, time boundaries, promotion races, rotation, isolation, ambiguous email, partial updates and concurrent replay after 501 receipts in apps/offboarding/tests/Integration/HrTest.php.
- [ ] T043 [P] [US4] Test callback snapshots, redirects, redaction, expiry, pause, deletion and polling during outage with a fake clock in apps/offboarding/tests/Unit/CallbackTest.php.
- [ ] T044 [P] [US4] Test presets, secret display, Setup warning, synthetic test and delivery inspection in apps/offboarding/src/Connectors.spec.ts.

### Implementation

- [X] T045 [US4] Implement connector persistence, durable replay keys, bounded receipts and transition queue in apps/offboarding/lib/Migration/Version1000Date20261224000500.php and apps/offboarding/lib/Db/ConnectorMapper.php for [data-model.md](data-model.md) `Connector.ID`, `Connector.creator`, `Connector.name`, `Connector.preset`, `Connector.field map`, `Connector.callback default`, `Connector.approved origins`, `Connector.protected secret reference`, `Connector.generation`, `Connector.Setup/Live mode`, `Connector.paused flag`, `Connector.deletion timestamp`. [data-model.md](data-model.md) `Event and delivery.connector/event ID`, `Event and delivery.outcome`, `Event and delivery.plan`, `Event and delivery.callback destination`, `Event and delivery.latest attempt summary`, `Event and delivery.time`, `Event and delivery.minimized payload`, `Event and delivery.signature result`, `Event and delivery.processing status`, `Event and delivery.callback result`. [data-model.md](data-model.md) `Callback.Event`, `Callback.plan transition sequence`, `Callback.destination snapshot`, `Callback.safe body`, `Callback.first due`, `Callback.next due`, `Callback.attempts`, `Callback.response code`, `Callback.bounded excerpt`.
- [X] T046 [US4] Implement restricted connector CRUD, pause/resume, one-time secret generation and rotation, sensitive config, tombstone cleanup, lifecycle audit and newest-first logs in apps/offboarding/lib/Controller/ConnectorsController.php.
- [X] T047 [US4] Register dedicated HR routes in apps/offboarding/appinfo/routes.php and implement timestamp, constant-time HMAC, Setup/Live promotion and lifecycle enforcement for POST and GET in apps/offboarding/lib/Service/HrAuthentication.php per contracts/interfaces.md.
- [X] T048 [US4] Implement mapped ingestion in apps/offboarding/lib/Service/Ingestion.php and apps/offboarding/lib/Controller/HrController.php. Persist received before unique primary-email resolution, serialize duplicate outcomes and apply connector-owned create, partial update or cancellation through plan policy. Preserve creator, source and latest accepted event, log minimized unmatched and rejected outcomes.
- [X] T049 [US4] Capture each HR transition including scheduled in apps/offboarding/lib/Service/Transitions.php. Implement event-first destination selection and independent bounded HTTP delivery in apps/offboarding/lib/BackgroundJobs/Callback.php with approved HTTPS validation at every hop, preserved POST, no inherited credentials, contract retry schedule and lifecycle checks.
- [X] T050 [US4] Implement connector-scoped polling with sanitized attempt details, unmatched and destination-free responses in apps/offboarding/lib/Controller/HrController.php and synthetic diagnostic sends without mutation in apps/offboarding/lib/Controller/ConnectorsController.php.
- [X] T051 [US4] Integrate HR connectors into apps/offboarding/src/Admin.vue and apps/offboarding/src/Connectors.vue with generic and nested presets, mapping, origins, default callback, URL, state, lifecycle actions, Send test event and logs. Show named HR provenance in apps/offboarding/src/Scheduling.vue.

## Phase 7: Polish and cross-cutting concerns

- [ ] T052 [P] Test command exits, audit attribution, committed event payloads and failure privacy in apps/offboarding/tests/Integration/OperationsTest.php.
- [ ] T053 [P] Test opt-out, distinct opens, monthly medians, ratios and empty denominators in apps/offboarding/tests/Unit/UsageTest.php.
- [X] T054 [P] Register audited plans:list, connectors:list and retry commands under offboarding in apps/offboarding/lib/Command/PlansList.php, apps/offboarding/lib/Command/ConnectorsList.php and apps/offboarding/lib/Command/Retry.php using shared services and contract exit codes.
- [X] T055 [P] Implement [data-model.md](data-model.md) `Usage.monthly counters`, `Usage.lead-time distribution`, `Usage.first preview open per plan/successor` in apps/offboarding/lib/Migration/Version1000Date20261224000600.php and apps/offboarding/lib/Service/Usage.php. Hook opt-in collection into transitions, attempts and first preview reads and export only FR-28 aggregates per contract.
- [ ] T056 Verify all FR-27–28 audit and subscriber paths, regenerate apps/offboarding/openapi.json and run autoloader, SQLite, PostgreSQL, Vitest and integration suites from specs/001-offboarding-handover/quickstart.md including affected provider tests.
- [ ] T057 Run human live acceptance and both ten-person trials in specs/001-offboarding-handover/quickstart.md with explicit app enablement on disposable fixtures. Record SC-01–06 evidence, privacy checks, worker drain, suspended submissions, preview revocation and controlled resume without undoing deletion.
- [ ] T058 After acceptance add Offboarding to shippedApps and defaultEnabled in core/shipped.json and verify fresh Nextcloud 36 install and upgrade with php occ app:list.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US4 uses US1 scheduling and US3 transitions. Its contract fixtures can start once US1 stabilizes. US1 verifies revocation through generation changes until US2 supplies live access. US3 completes immediate execution. Run steps 1–8 serially even where implementation can overlap.

## Parallel examples

| Story | Independent work |
|---|---|
| US1 | T010–T012, then T016 alongside T017 after T015 |
| US2 | T018–T020, then T024 alongside T025 after T023 |
| US3 | T028–T030, then T039 alongside T040 after T038 |
| US4 | T042–T044 cover transport, delivery and UI separately |

## Implementation strategy

Demonstrate US1 scheduling first in isolation with a controlled clock. Keep production rollout off. Review preparation, ordered recovery and HR separately, rerunning earlier acceptance scenarios at each boundary. Treat all P1 stories together as the first end-to-end manual handover. Require human review and live validation before submission.
