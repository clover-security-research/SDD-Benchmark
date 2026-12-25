<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Tasks: Offboarding and Handover

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [interfaces](contracts/interfaces.md), [model](data-model.md) and [validation](quickstart.md).

Paths start at repository root. Field references use camelCase for prose labels in data-model.md, including ShareSnapshot and MonthlyCohort. Each field list refers to the named model paragraph, including its keys, indexes and lifecycle rules. For each persistence task include the corresponding portable migration in apps/offboarding/lib/Migration/ and QBMapper operations. Cover changed logic in its owning suite alongside each task. Run build/autoloaderchecker.sh after PHP additions. [P] marks independent work within the indicated batch.


## Phase 1: Setup

Establish the Nextcloud 36 app boundary.

- [X] T001 Register IBootstrap and app metadata in apps/offboarding/appinfo/info.xml with conditional integrations and SPDX headers in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T002 [P] Register Vue 3 and TypeScript entries from apps/offboarding/src/main.ts and verify Vitest discovery in `vite.config.ts`
- [X] T003 [P] Verify renderer registry, licensing and PHP 8.3 compatibility per research.md and isolate the app-local PDF build in `apps/offboarding/composer.json`

## Phase 2: Foundational

Complete shared transaction, policy and delivery infrastructure before story work.

- [X] T004 [P] Implement FR-01 config defaults and validation per [data-model.md](data-model.md) `Settings.delegatedGroupIds`, `Settings.leadCreationFlag`, `Settings.localCutoff`, `Settings.absenceTemplate`, `Settings.metricsOptIn` in `apps/offboarding/lib/Service/Settings.php`
- [X] T005 [P] Implement transactional open-row locking, unique conflict reload, due lookup and immutable attribution per [data-model.md](data-model.md) `Plan.id`, `Plan.leaver`, `Plan.successor`, `Plan.creator`, `Plan.source`, `Plan.connector`, `Plan.responsibleAdmin`, `Plan.latestAcceptedDelivery`, `Plan.message`, `Plan.lastDay`, `Plan.zone`, `Plan.localTime`, `Plan.dueInstant`, `Plan.createdTime`, `Plan.startTime`, `Plan.endTime`, `Plan.state`, `Plan.revision`, `Plan.previewGeneration`, `Plan.failedStep`, `Plan.safeReason`, `Open.leaver`, `Open.planId` in `apps/offboarding/lib/Db/PlanMapper.php`
- [ ] T006 [P] Append redacted evidence and enqueue intents atomically with changes, preserving historical actors per [data-model.md](data-model.md) `History.plan`, `History.sequence`, `History.actorType`, `History.actorId`, `History.event`, `History.safeFieldChanges`, `History.timestamp`, `History.attempt`, `History.result`, `History.reasonCode`, `Outbox.transition`, `Outbox.channel`, `Outbox.recipient`, `Outbox.nextAttempt`, `Outbox.claim`, `Outbox.receipt` in `apps/offboarding/lib/Db/HistoryMapper.php`
- [ ] T007 Enforce FR-02–03 per operation before disclosure or effects using current disable scope, self exclusion, creation toggle and distinct storage rights in `apps/offboarding/lib/Service/Policy.php`
- [ ] T008 Implement session and CSRF enforcement, opaque IDs, ISO dates and contract error mapping for authenticated routes in apps/offboarding/appinfo/routes.php in `apps/offboarding/lib/Controller/ApiController.php`
- [ ] T009 Claim committed intents, dispatch by channel with receipt reconciliation and retry, and publish redacted audit records in `apps/offboarding/lib/BackgroundJob/OutboxJob.php`

## Phase 3: User Story 1 – Schedule a departure (P1, MVP)

**Goal and independent test** Schedule, revise and withdraw a future plan. Verify one winner under concurrent saves, correct notices, unrelated denial and no effects after withdrawal.

- [X] T010 [P] [US1] Cover successors, settings, list/detail, create/repeat, patch and cancel contracts including scope loss, stale revisions and invisible IDs in `apps/offboarding/tests/Controller/PlanControllerTest.php`
- [ ] T011 [P] [US1] Race saves and due claims, check DST boundaries, notice recipients, replacement and cancelled jobs in `apps/offboarding/tests/Integration/ScheduleTest.php`
- [X] T012 [P] [US1] Exercise Me ordering, form validation, progress conflicts and leaver summary in `apps/offboarding/src/Schedule.spec.ts`
- [X] T013 [US1] Resolve calendar rules, UTC fallback, DST gap and overlap per research.md and calculate reminder instant in `apps/offboarding/lib/Service/Schedule.php`
- [ ] T014 [US1] Serialize create/update/cancel and due transitions per data-model.md Plan.state, Plan.revision and Plan.previewGeneration, revoke stale access, clear cancelled selections and dispatch immediate claims after commit in `apps/offboarding/lib/Service/PlanService.php`
- [X] T015 [US1] Register scoped plan commands, paged eligible successors with Me first and role-filtered progress with aggregate totals in apps/offboarding/appinfo/routes.php in `apps/offboarding/lib/Controller/PlanController.php`
- [X] T016 [P] [US1] Wire instance-only GET/PUT settings and admin controls in apps/offboarding/src/Admin.vue via apps/offboarding/lib/Settings/Admin.php in `apps/offboarding/lib/Controller/SettingsController.php`
- [ ] T017 [P] [US1] Send leaver email and in-app details, immediate nomination without acceptance and FR-19 Activity, reschedule revision-bound three-day or immediate short-window reminders in apps/offboarding/lib/BackgroundJob/ReminderJob.php in `apps/offboarding/lib/Service/PlanNotifications.php`
- [X] T018 [P] [US1] Define all five typed lifecycle events from contracts/interfaces.md in sibling classes and dispatch via apps/offboarding/lib/BackgroundJob/OutboxJob.php after commit in `apps/offboarding/lib/Event/PlanCreatedEvent.php`
- [X] T019 [P] [US1] Add local and immediate cutoff display, message, successor, edit, cancel and progress to conditional Start offboarding action in apps/settings/src/sections/account-management/components/UserList.vue in `apps/offboarding/src/Schedule.vue`
- [X] T020 [P] [US1] Register personal settings via apps/offboarding/lib/Settings/Personal.php and display message, date, successor and transfer summary in `apps/offboarding/src/MyOffboarding.vue`

## Phase 4: User Story 2 – Prepare work and protect personal folders (P1)

**Goal and independent test** With nested selections, a colleague and history, verify live work reads, blocked mutations, immediate exclusion after moves and exact ZIP contents.

- [X] T021 [P] [US2] Check folder PUT and ZIP contracts, leaver isolation, nested marks, totals and cutoff during download in `apps/offboarding/tests/Controller/FolderControllerTest.php`
- [ ] T022 [P] [US2] Cover DAV, stale IDs, streamed reads, derived shares, notes, history, replacement and cancellation while preserving independent rights in `apps/offboarding/tests/Integration/MountTest.php`
- [ ] T023 [P] [US2] Check warning, sidebar, ZIP and share affordances across supported contexts in `apps/offboarding/src/Files.spec.ts`
- [ ] T024 [US2] Persist selections and lineage, index existing history and track moves, trash, restores and versions under subtree locks per [data-model.md](data-model.md) `Folder.plan`, `Folder.storage`, `Folder.node`, `Folder.explicitMark`, `Folder.privateNote`, `Lineage.logicalId`, `Lineage.currentNode`, `Lineage.ancestorRelationships`, `Lineage.trashId`, `Lineage.versionId` in `apps/offboarding/lib/Db/FolderMapper.php`
- [ ] T025 [US2] Validate current ownership, compute distinct tree union and live totals, retain explicit children, invalidate affected grants, caches and ancestor etags on changes in `apps/offboarding/lib/Service/Selection.php`
- [ ] T026 [US2] Require current generation, deadline, owned home and resolved ancestry on every read including streams, deny all mutations and restrict colleague sharing per [data-model.md](data-model.md) `Grant.plan`, `Grant.generation`, `Grant.successor`, `Grant.sourceNode`, `Grant.colleagueUid`, `Grant.entitlement`, `Grant.providerShareId` in `apps/offboarding/lib/Service/PreviewPolicy.php`
- [ ] T027 [US2] Register live successor root and filtered colleague mounts with apps/offboarding/lib/Service/PreviewStorage.php covering search, cache, ID, thumbnail, download, public and embedded access in `apps/offboarding/lib/MountProvider.php`
- [ ] T028 [US2] Apply preview policy to DAV listing and reads through apps/dav/lib/Connector/Sabre/Directory.php and adapters in apps/files_trashbin/lib/Service/Preview.php and apps/files_versions/lib/Service/Preview.php, blocking restore and deletion in `apps/offboarding/lib/Service/HistoryAccess.php`
- [ ] T029 [US2] Route selection and note updates, authorised sidebar reads, validated colleague grants and private no-store ZIP streaming from locked snapshot with safe relative paths and abort on drift in `apps/offboarding/lib/Controller/FolderController.php`
- [ ] T030 [US2] Register Files actions and sidebar in apps/offboarding/src/FolderPanel.vue for destructive warning, mark/unmark, ZIP, notes and colleague sharing, suppress invalid actions in public and embedded contexts in `apps/offboarding/src/Files.ts`

## Phase 5: User Story 3 – Continue work after cutoff (P1)

**Goal and independent test** Run immediate and offline scheduled departures with devices and all share types. Reconcile inventory, working links, consent, roles, inbound reply and both report channels.

- [ ] T031 [P] [US3] Check private PDF eligibility and consent POST authority, repeats, unavailable sources and late decisions in `apps/offboarding/tests/Controller/ReportControllerTest.php`
- [ ] T032 [P] [US3] Assert ordered steps, deadline, purge, collision reuse, quota and successor failure, all share categories, admin exception and FR-12 reconciliation in `apps/offboarding/tests/Integration/CutoffTest.php`
- [ ] T033 [P] [US3] Verify web, DAV, remember-login and app denial with wipe acknowledgement retained in `tests/lib/Authentication/OffboardingTest.php`
- [ ] T034 [P] [US3] Cover indefinite disabled-user replies, missing provider and existing finite absences in `apps/dav/tests/unit/Service/OffboardingAbsenceTest.php`
- [ ] T035 [US3] Implement leased claims, fenced batches, durable pre-effect checkpoints and verified aggregate counters per [data-model.md](data-model.md) `Run.plan`, `Run.workerLease`, `Run.fencingCounter`, `Run.destinationName`, `Run.destinationId`, `Run.inventoryReference`, `Attempt.plan`, `Attempt.ordinal`, `Attempt.attemptNumber`, `Attempt.start`, `Attempt.finish`, `Attempt.result`, `Item.plan`, `Item.ordinal`, `Item.provider`, `Item.logicalId`, `Item.operation`, `Item.state`, `Item.targetId`, `Item.reconciliationFacts` in `apps/offboarding/lib/Db/RunMapper.php`
- [ ] T036 [US3] Bind immediate dispatch and minute scan in apps/offboarding/lib/BackgroundJob/DueJob.php, reserve access workers, alert before five minutes, close preview and freeze eligible grants, stop on first failure and complete only after eight verified results in `apps/offboarding/lib/Service/Executor.php`
- [X] T037 [US3] Implement step 1 via narrow facade in lib/public/Authentication/IOffboarding.php to disable, request wipe, invalidate credentials and verify denial in `lib/private/Authentication/Offboarding.php`
- [ ] T038 [US3] Under writer exclusion revalidate successor, capacity, providers and lineage, freeze roles, work and shares before mutation and recheck eligibility before every later grant per [data-model.md](data-model.md) `ShareSnapshot.originalProviderKey`, `ShareSnapshot.nodeMapping`, `ShareSnapshot.owner`, `ShareSnapshot.initiator`, `ShareSnapshot.recipient`, `ShareSnapshot.restrictions`, `ShareSnapshot.encryptedLinkMaterial`, `ShareSnapshot.groupIntersection` in `apps/offboarding/lib/Service/Inventory.php`
- [ ] T039 [US3] Finish step 2 with permanent versions, trash and live deletion without trash capture, verify absence and discard personal identifiers retaining only totals in `apps/offboarding/lib/Service/Purge.php`
- [ ] T040 [US3] Extract strict step 3 primitives preserving standalone defaults, reserve dated collision-safe destination, map IDs and verify batch copies before source removal and totals reconciliation in `apps/files/lib/Service/OwnershipTransferService.php`
- [ ] T041 [US3] Implement step 4 provider adapters for all five FR-11 kinds, reconcile links and restrictions, exclude purged nodes and materialise eligible grants once in `apps/files_sharing/lib/Service/HandoverShares.php`
- [ ] T042 [US3] Implement step 5 from frozen intersection, separate group access, notify outsiders once without blocking and wire idempotent Re-share with successor in apps/offboarding/lib/Controller/ConsentController.php per [data-model.md](data-model.md) `Consent.plan`, `Consent.incomingShare`, `Consent.sharer`, `Consent.decision`, `Consent.decisionTime`, `Consent.resultingGrant` in `apps/offboarding/lib/Service/IncomingShares.php`
- [X] T043 [US3] Implement step 6 by adding and verifying missing memberships then group administration, preserving leaver roles and recording manual admin exception in `apps/offboarding/lib/Service/Roles.php`
- [ ] T044 [US3] Implement step 7 with open-ended storage migration, events and reply consumer acknowledgement for disabled users from cutoff using resolved template, fail if unavailable in `apps/dav/lib/Service/AbsenceService.php`
- [ ] T045 [US3] Implement step 8 with FR-12 totals and attempts, escaped offline PDF, private access via apps/offboarding/lib/Controller/ReportController.php and verified deduplicated mail and in-app delivery to creator or responsible admin and successor per [data-model.md](data-model.md) `Report.plan`, `Report.revision`, `Report.historyRange`, `Report.verifiedInventoryTotals`, `Report.exceptions`, `Report.pendingDecisions`, `Report.privateAppdataPdf`, `Report.recipient`, `Report.channel`, `Report.deliveryReceipts` in `apps/offboarding/lib/Service/Report.php`
- [ ] T046 [US3] Bind ordered step handlers to executor, register consent and report routes in apps/offboarding/appinfo/routes.php and expose actions through apps/offboarding/src/Progress.vue in `apps/offboarding/lib/AppInfo/Application.php`

## Phase 6: User Story 4 – Recover and account for failures (P1)

**Goal and independent test** Interrupt after one share succeeds. Deny lead retry, resume as offboarding admin and verify one destination, unique effects and complete evidence.

- [X] T047 [P] [US4] Verify retry 202, wrong role, absent and nonfailed plans, concurrent claims and command exit codes in `apps/offboarding/tests/Controller/RetryControllerTest.php`
- [ ] T048 [P] [US4] Interrupt each ordinal between effect and checkpoint and check stale fencing, uncertain receipts, audit and report attempts in `apps/offboarding/tests/Integration/RecoveryTest.php`
- [ ] T049 [US4] Renew leases, fail abandoned attempts, persist safe reasons and notify admins, reconcile pending effects against providers before privileged resume at failed ordinal, require manual confirmation of uncertain receipts in `apps/offboarding/lib/Service/Executor.php`
- [X] T050 [US4] Route admin-only retry through shared locked service and display failed step, remediation and retry status in apps/offboarding/src/Progress.vue in `apps/offboarding/lib/Controller/RetryController.php`
- [X] T051 [US4] Register offboarding:retry and redacted offboarding:plans in apps/offboarding/lib/Command/Plans.php with contract exit codes in `apps/offboarding/lib/Command/Retry.php`

## Phase 7: User Story 5 – Coordinate departures through HR (P2)

**Goal and independent test** Create, replay, amend and cancel a pilot departure. Verify Live promotion, unmatched identities, isolated polling and current status through callback outage.

- [ ] T052 [P] [US5] Cover management, synthetic test, delivery window, secret display, rotation, pause, retirement and operator list in `apps/offboarding/tests/Controller/ConnectorControllerTest.php`
- [ ] T053 [P] [US5] Check POST and GET canonical signature vectors, timestamp bounds, promotion races, status codes, identity ambiguity, foreign polling and replay beyond display window in `apps/offboarding/tests/Controller/EventControllerTest.php`
- [ ] T054 [P] [US5] Verify callback schema, precedence, redirects, approved internal targets, bounded responses, pause, retries and expiry with fake clock in `apps/offboarding/tests/Integration/CallbackTest.php`
- [ ] T055 [P] [US5] Test Setup warning, mapping samples, badges, one-time secrets and delivery results in `apps/offboarding/src/Connectors.spec.ts`
- [ ] T056 [US5] Persist locked connector lifecycle and encrypted keys with audited changes and deletion cleanup per [data-model.md](data-model.md) `Connector.id`, `Connector.name`, `Connector.preset`, `Connector.mapping`, `Connector.responsibleUid`, `Connector.approvedDestinations`, `Connector.defaultUrl`, `Connector.encryptedSecret`, `Connector.keyVersion`, `Connector.mode`, `Connector.paused`, `Connector.deletionTombstone` in `apps/offboarding/lib/Db/ConnectorMapper.php`
- [ ] T057 [US5] Separate durable deduplication and restricted delivery history with ordered paging per [data-model.md](data-model.md) `Event.connector`, `Event.externalId`, `Event.originalDigest`, `Event.outcome`, `Event.plan`, `Event.destination`, `Delivery.time`, `Delivery.verification`, `Delivery.restrictedPayload`, `Delivery.outcome`, `Delivery.connector`, `Delivery.sequence` in `apps/offboarding/lib/Db/EventMapper.php`
- [ ] T058 [US5] Queue latest originating event snapshots transactionally for each transition, preserve superseded history and expose latest poll projection per [data-model.md](data-model.md) `Callback.event`, `Callback.transitionSequence`, `Callback.statusSnapshot`, `Callback.deadline`, `Callback.nextAttempt`, `Callback.attemptHistory`, `Callback.httpCode`, `Callback.timestamp`, `Callback.boundedText` in `apps/offboarding/lib/Service/Callback.php`
- [ ] T059 [US5] Apply contract destination precedence, pinned approved HTTPS resolution at every hop, five redirect limit, no credential forwarding, 2xx receipt and FR-17 retry schedule respecting pause and deletion in `apps/offboarding/lib/BackgroundJob/CallbackJob.php`
- [ ] T060 [US5] Map generic, Workday and SAP SuccessFactors samples via non-executable paths, validate event types and uniquely resolve primary emails before eligibility in `apps/offboarding/lib/Service/Mapping.php`
- [ ] T061 [US5] Enforce connector-only transport per contracts/interfaces.md with exact raw request HMAC, timestamp, Setup rules and locked version/state recheck including signed promotion in `apps/offboarding/lib/Service/Verifier.php`
- [ ] T062 [US5] Register separate HR POST and poll routes, atomically deduplicate and apply shared plan commands, record all delivery outcomes and show HR attribution in apps/offboarding/src/Progress.vue in `apps/offboarding/lib/Controller/EventController.php`
- [ ] T063 [US5] Register privileged CRUD, actions, synthetic mapping and callback test, restricted delivery log and redacted offboarding:connectors in apps/offboarding/lib/Command/Connectors.php in `apps/offboarding/lib/Controller/ConnectorController.php`
- [ ] T064 [US5] Integrate Administration → Offboarding connector controls into apps/offboarding/src/Admin.vue with warning before real Setup, address, presets, mapping, destinations, state, secret lifecycle and delivery details in `apps/offboarding/src/Connectors.vue`

## Phase 8: Polish & cross-cutting concerns

Verify rollout readiness across all five stories.

- [ ] T065 Implement FR-21 opt-in collection, cohort denominators and aggregate-only export with retry and repeat-read fixtures in apps/offboarding/tests/Service/MetricsTest.php per [data-model.md](data-model.md) `MonthlyCohort.planCreationMonth`, `MonthlyCohort.hrFlag`, `MonthlyCohort.initialLeadTime`, `MonthlyCohort.distinctFailedSteps`, `MonthlyCohort.firstSuccessfulPreviewRead`, `MonthlyCohort.nominatedSuccessor` in `apps/offboarding/lib/Service/Metrics.php`
- [ ] T066 Enable by default with apps/offboarding/appinfo/info.xml on clean install and upgrade, verify disabled integration and drain/revoke rollback per research.md in `core/shipped.json`
- [ ] T067 Run documented builds, autoloader, Vitest, SQLite and PostgreSQL suites, changed provider and standalone transfer regressions, check translations and redaction across every output in `specs/001-offboarding-handover/quickstart.md`
- [ ] T068 Execute live scenarios 1–6 with synthetic accounts, record SC-01–06 measurements including client matrix and 300-second deadline for human verification before submission in `specs/001-offboarding-handover/quickstart.md`

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish.

US2 consumes plan generations. US3 consumes selections and frozen grants. US4 requires checkpointed effects. US5 mapping and transport can start after US1, but end-to-end status needs US3 and US4. Keep route registration and shared progress edits sequential. Within each story run the initial contract and scenario tests first, confirm the expected failures, implement in order and rerun through the phase checkpoint.

### Parallel examples

- US1 pairs API, race and UI tests T010–T012. After T015 split T016–T020 by settings, notices, events, Accounts and personal settings.
- US2 runs T021–T023 concurrently against the folder and mount contracts.
- US3 runs T031–T034 concurrently across report, workflow, authentication and DAV suites.
- US4 pairs T047 controller checks with T048 interruption fixtures.
- US5 splits T052–T055 across management, ingress, callback and UI tests.

## Implementation Strategy

Use US1 with a controlled clock and dispatch double for a future-only scheduling demonstration. Keep real departures disabled until execution and recovery pass. Add preparation, cutoff, recovery and HR in separate review increments. Discuss provider support with maintainers before implementation. Validate default enablement in disposable builds before release.
