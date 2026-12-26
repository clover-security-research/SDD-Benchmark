<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Offboarding and Handover

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) and [contracts/interfaces.md](contracts/interfaces.md). Paths start at repository root. Model citations use the record and field wording from the table. Each persistence task includes portable migrations, indexes, entities and QBMapper access under `apps/offboarding/lib/Db/`. Include SPDX headers and behavioral coverage with each change. Run `bash build/autoloaderchecker.sh` whenever adding PHP files.

## Phase 1 — Setup

Prepare a buildable Nextcloud 36 app. Verify discovery on a disposable installation.

- [ ] T001 Review specs/001-offboarding-handover/research.md with maintainers through a contributor-led discussion before implementation covering inherited privileges, unsigned pilot access, destination approvals and provider APIs.
- [ ] T002 Register metadata, autoloading and bootstrap in apps/offboarding/appinfo/info.xml and apps/offboarding/lib/AppInfo/Application.php and shipped default enablement in core/shipped.json. Keep intermediate builds isolated until cutoff is complete.
- [ ] T003 [P] Wire localized Vue and TypeScript entry points in vite.config.ts and apps/offboarding/src/main.ts.
- [ ] T004 [P] Prepare disposable accounts, controllable clock, mail capture and provider fixtures in apps/offboarding/tests/Integration/Fixtures.php following specs/001-offboarding-handover/quickstart.md.

## Phase 2 — Foundational prerequisites

Block story work until concurrent writes, scoped reads and rollback pass on both test databases.

- [ ] T005 [P] Cover reservation races, rollback, append ordering, redaction and outbox replay in apps/offboarding/tests/Integration/TransactionTest.php.
- [ ] T006 [P] Cover the role matrix, self exclusion, delegated scope and independent view, management, export and operations permissions in apps/offboarding/tests/Unit/PolicyTest.php.
- [ ] T007 Create indexed plan storage and historical identity retention in apps/offboarding/lib/Migration/Version1000Date20261225000100.php. Apply [data-model.md](data-model.md) definitions for `Plan.id`, `Plan.leaver UID`, `Plan.enabled distinct local successor UID`, `Plan.creator UID`, `Plan.immutable manual or connector ID/product and human owner snapshot`, `Plan.message`, `Plan.local day/time/zone`, `Plan.deadline`, `Plan.status`, `Plan.revision`, `Plan.created/updated`, `Plan.reminder due/sent`, `Plan.latest originating event`, `Plan.destination node`. Apply [data-model.md](data-model.md) definitions for `Open reservation.unique leaver UID`, `Open reservation.unique plan ID`.
- [ ] T008 Add audit and dispatch storage in apps/offboarding/lib/Migration/Version1000Date20261225000200.php. Apply [data-model.md](data-model.md) definitions for `History.unique plan or connector ID + sequence`, `History.action`, `History.actor kind/ID`, `History.time`, `History.safe changes`, `History.status`, `History.step`, `History.result code`. Apply [data-model.md](data-model.md) definitions for `Outbox.unique history sequence + channel + target + scope ID`, `Outbox.event reference`, `Outbox.due time`, `Outbox.lease`, `Outbox.attempts`, `Outbox.last attempt/status`, `Outbox.protected response prefix ≤2048 bytes`, `Outbox.terminal result`.
- [ ] T009 Implement lock ordering, conflict reload, revision and deadline rechecks, atomic history and outbox writes, encrypted snapshots and post-commit dispatch in apps/offboarding/lib/Service/Transaction.php.
- [ ] T010 Implement deny-by-default policy in apps/offboarding/lib/Service/Policy.php mirroring apps/provisioning_api/lib/Controller/UsersController.php disable authority and separating lead creation from management.
- [ ] T011 Apply session, mutation CSRF, policy-before-access, scoped pagination and contract error mapping in apps/offboarding/lib/Middleware/AccessMiddleware.php and apps/offboarding/lib/AppInfo/Application.php. Limit public exceptions to authenticated HR transport when added.

## Phase 3 — User Story 1 — Arrange a departure — scheduling MVP (P1)

**Goal** Schedule, revise and cancel one departure per leaver.

**Independent test** With two groups, schedule tomorrow, check both recipients and Activity, replace the nominee and cancel. Verify old entitlement disappears, outsider writes fail and the old deadline does nothing. Repeat with the real mount after US2.

### Tests

- [ ] T012 [P] [US1] Test plans, successors, cancel and settings routes including hidden records, revisions and lead toggle in apps/offboarding/tests/Integration/PlansApiTest.php.
- [ ] T013 [P] [US1] Test concurrent upserts, cancellation races, DST gaps and folds, immediate dates, saved deadlines and notification deduplication in apps/offboarding/tests/Integration/SchedulingTest.php.
- [ ] T014 [P] [US1] Test Me ordering, message, field errors, editing and role visibility in apps/offboarding/src/PlanForm.spec.ts.

### Implementation

- [ ] T015 [US1] Register delegated Offboarding settings and instance-only configuration routes in apps/offboarding/lib/Settings/Admin.php, apps/offboarding/lib/Controller/SettingsController.php and apps/offboarding/appinfo/routes.php with FR-01 defaults.
- [ ] T016 [US1] Resolve instance-local times per research and preserve unchanged deadlines in apps/offboarding/lib/Service/Deadline.php.
- [ ] T017 [US1] Implement scoped chooser, create/upsert preserving source and creator, scheduled transitions, edit, cancellation, reservation release, nominee entitlement invalidation and immediate cutoff dispatch in apps/offboarding/lib/Service/PlanService.php.
- [ ] T018 [US1] Expose contract list, detail, chooser, create, patch and cancel in apps/offboarding/lib/Controller/PlanController.php and apps/offboarding/appinfo/routes.php with safe history and aggregate-only personal details.
- [ ] T019 [P] [US1] Deliver scope, message and date by account mail and notification, alert each new nominee and publish leaver changes and successor nomination via apps/offboarding/lib/Service/PlanNotifications.php and apps/offboarding/lib/BackgroundJob/Dispatch.php.
- [ ] T020 [P] [US1] Add Start offboarding in apps/settings/src/sections/account-management/components/Users/UserRowActions.vue and implement eligible Me-first chooser, date, override and message in apps/offboarding/src/PlanForm.vue.
- [ ] T021 [US1] Register My offboarding and administration views in apps/offboarding/lib/Settings/Personal.php and apps/offboarding/lib/Settings/Admin.php. Render scope, origin, dates, settings and permitted changes in apps/offboarding/src/Plans.vue.

## Phase 4 — User Story 2 — Separate personal material and explain work (P1)

**Goal** Provide filtered live access, notes and private export.

**Independent test** Seed a future plan with nested marks, renamed work, trash and versions. Compare ZIP and totals against successor, colleague and public views. Check live edits, notes, unmark, replacement and cancellation across clients.

### Tests

- [ ] T022 [P] [US2] Test folder and archive routes, overlapping roots, ownership, stale edits, reminder boundaries and rescheduling in apps/offboarding/tests/Integration/PreparationTest.php.
- [ ] T023 [P] [US2] Exercise DAV, OCS, public links, search, previews, caches, history, stream revocation and denied writes in build/integration/features/offboarding.feature with steps in build/integration/features/bootstrap/OffboardingContext.php.
- [ ] T024 [P] [US2] Test leaver controls, warning and successor-only work notes in apps/offboarding/src/FolderPanel.spec.ts.

### Implementation

- [ ] T025 [US2] Persist preparation identities and relationships in apps/offboarding/lib/Migration/Version1000Date20261225000300.php. Apply [data-model.md](data-model.md) definitions for `Folder.unique plan + owner storage and node ID`, `Folder.independent personal flag and note`, `Folder.revision`. Apply [data-model.md](data-model.md) definitions for `Lineage.owner`, `Lineage.stable node`, `Lineage.parent`, `Lineage.historical identity`, `Lineage.trash/version reference and move mapping`. Apply [data-model.md](data-model.md) definitions for `Grant.plan`, `Grant.generation`, `Grant.successor`, `Grant.node`, `Grant.recipient`, `Grant.parent grant`, `Grant.provider/share ID`, `Grant.restricted permissions`, `Grant.temporary/revoked/converted`.
- [ ] T026 [US2] Track moves, renames, deletes and historical identities including pre-existing versions and trash in apps/offboarding/lib/Listener/LineageListener.php and apps/offboarding/lib/Service/Lineage.php. Reject unresolved ancestry.
- [ ] T027 [US2] Implement independent marks and notes, disjoint totals, revision checks and cache, etag and grant invalidation in apps/offboarding/lib/Service/FolderService.php. Bind replacement, cancellation and execution to generation changes in apps/offboarding/lib/Service/PlanService.php.
- [ ] T028 [US2] Enforce current ancestry and generation before lookup and between chunks in apps/offboarding/lib/Service/Visibility.php. Apply to existing links, shared ancestors, archives, search, thumbnails and embedded reads via lib/private/Files/View.php and lib/private/PreviewManager.php.
- [ ] T029 [US2] Mount live owned work at the named successor root in apps/offboarding/lib/MountProvider.php and apps/offboarding/lib/Storage/HandoverStorage.php. Register in apps/offboarding/lib/AppInfo/Application.php. Filter incoming mounts and deny mutations including DAV.
- [ ] T030 [P] [US2] Expose filtered read-only deleted items and versions via apps/offboarding/lib/Service/HistoryReader.php, apps/files_versions/lib/Versions/IVersionManager.php and apps/files_trashbin/lib/Trash/ITrashManager.php. Deny restore and deletion.
- [ ] T031 [P] [US2] Enforce existing sharing rules and revocable read-only colleague grants on creation and use in apps/offboarding/lib/Service/PreviewGrant.php and apps/files_sharing/lib/Controller/ShareAPIController.php. Suspend at execution and restore ordinary visibility on cancellation.
- [ ] T032 [US2] Wire GET/PUT folder and private no-store archive routes in apps/offboarding/appinfo/routes.php and apps/offboarding/lib/Controller/FolderController.php. Stream each owned marked file once with ongoing leaver and deadline checks in apps/offboarding/lib/Service/Archive.php.
- [ ] T033 [P] [US2] Register Files sidebar notes, nested Personal controls, prior-download warning and ZIP action in apps/offboarding/src/FolderPanel.vue and apps/offboarding/src/main.ts. Check authenticated, embedded and public visibility.
- [ ] T034 [P] [US2] Schedule one reminder three days before cutoff or immediately during shorter preparation in apps/offboarding/lib/BackgroundJob/Reminder.php. Recompute on edits and suppress stale or closed work.

## Phase 5 — User Story 3 — Continue work after cutoff (P1)

**Goal** Execute eight ordered, recoverable steps.

**Independent test** Run immediate and offline scheduled fixtures with active clients. Interrupt every step after a partial effect, repair and retry. Compare checksums, roles, link restrictions, consent, mailbox, audit and both reports.

### Tests

- [ ] T035 [P] [US3] Test retry, approval and private report contracts including stale, unauthorized and repeated requests in apps/offboarding/tests/Integration/ExecutionApiTest.php.
- [ ] T036 [P] [US3] Test repeated claims, lost leases, eligibility changes, all eight interruption points, ambiguous receipts and safe restart in apps/offboarding/tests/Integration/RecoveryTest.php.
- [ ] T037 [P] [US3] Cover wipe ordering, purge completeness, collisions, quota, all share types, role exclusions, absence and PDF totals in apps/offboarding/tests/Integration/CutoffTest.php. Preserve manual transfer regression coverage in apps/files/tests/Service/OwnershipTransferServiceTest.php.

### Implementation

- [ ] T038 [US3] Create execution and reconciliation storage in apps/offboarding/lib/Migration/Version1000Date20261225000400.php. Apply [data-model.md](data-model.md) definitions for `Attempt.plan`, `Attempt.ordinal 1–8`, `Attempt.attempt number unique together`, `Attempt.worker lease/fence`, `Attempt.start/end`, `Attempt.outcome`, `Attempt.safe reason`, `Attempt.cursor`. Apply [data-model.md](data-model.md) definitions for `Effect.unique plan + step + source identity + operation`, `Effect.intent`, `Effect.protected provider snapshot`, `Effect.destination identity`, `Effect.receipt`, `Effect.counts and bytes`. Apply [data-model.md](data-model.md) definitions for `Incoming decision.plan`, `Incoming decision.original share ID`, `Incoming decision.owner`, `Incoming decision.successor`, `Incoming decision.rights ceiling`, `Incoming decision.pending/approved/obsolete`, `Incoming decision.decision time`. Apply [data-model.md](data-model.md) definitions for `Report.plan`, `Report.history sequence`, `Report.immutable reconciled totals`, `Report.exceptions`, `Report.recipient UIDs`, `Report.private app-data PDF reference`.
- [ ] T039 [US3] Implement fenced, bounded batches, durable intent, provider verification, encrypted snapshot cleanup and receipt reconciliation in apps/offboarding/lib/Service/Executor.php. Stop on ambiguity or failure, retain lock on failed plans and resume first unfinished step only.
- [ ] T040 [US3] Wire immediate dispatch and indexed minute claims in apps/offboarding/lib/BackgroundJob/Cutoff.php and separate bulk queue in apps/offboarding/lib/BackgroundJob/Transfer.php. Freeze preview, grants and edits atomically, reject stale jobs and alert on overdue claims.
- [ ] T041 [US3] Implement step 1 in apps/offboarding/lib/Service/Disable.php and lib/private/Authentication/Token/AccountRevocation.php with a narrow lib/public/Authentication/IAccountRevocation.php API. Disable, queue every wipe, preserve wipe-only access, clear sessions, tokens and remembered login preferences. Distinguish zero devices from failure.
- [ ] T042 [US3] Implement step 2 in apps/offboarding/lib/Service/Purge.php. Recheck successor, remove personal shares and disjoint live roots bypassing trash, purge mapped trash and versions, verify absence and erase identifying metadata leaving totals only.
- [ ] T043 [US3] Implement step 3 in apps/offboarding/lib/Service/Move.php using extracted primitives in apps/files/lib/Service/OwnershipTransferService.php. Recheck eligibility, quota and capabilities, snapshot owned files and shares, reserve collision-safe dated destination, move hierarchy and verify content and ID mapping.
- [ ] T044 [US3] Implement step 4 in apps/offboarding/lib/Service/OutgoingShares.php. Restore and verify user, group, mail, federated, public and eligible preview grants with original tokens, hashes, expiry, recipients and rights bounded by owner policy.
- [ ] T045 [US3] Implement step 5 in apps/offboarding/lib/Service/IncomingShares.php. Determine overlap before role changes, transfer same-group shares and notify other owners with Re-share with successor. Recheck actor and rights on idempotent approval and refresh history and current outcomes.
- [ ] T046 [US3] Implement step 6 in apps/offboarding/lib/Service/Assignments.php adding missing memberships before administration, skipping admin and its administration, flagging instance admins and retaining source roles.
- [ ] T047 [US3] Implement step 7 in apps/dav/lib/Service/AbsenceService.php and apps/offboarding/lib/Service/Reply.php. Extend DAV persistence and readers for open-ended cutoff absence, replacement and FR-20 template. Expose disabled-user replies to the inbound responder.
- [ ] T048 [US3] Verify and pin the reviewed PDF package in apps/offboarding/composer.json and apps/offboarding/composer.lock. Bundle licensed Unicode fonts and render escaped local templates with scripts and network disabled in apps/offboarding/lib/Service/Pdf.php.
- [ ] T049 [US3] Implement step 8 in apps/offboarding/lib/Service/ReportService.php. Reconcile FR-21 totals, retries and exceptions, deduplicate creator or HR owner and successor, record mail and notification receipts with authenticated links, finalize private PDF with completion history, release reservation and publish completion Activity.
- [ ] T050 [US3] Expose operations retry, owner approval and recipient-only no-store PDF in apps/offboarding/lib/Controller/ExecutionController.php and apps/offboarding/appinfo/routes.php. Add failure reason, step, retry and report controls to apps/offboarding/src/Plans.vue.

## Phase 6 — User Story 4 — Coordinate departures from HR (P2)

**Goal** Accept connector-scoped events and deliver status independently of cutoff.

**Independent test** Create unsigned in controlled Setup, sign an update, replay cancellation and poll. Verify unmatched identities leave plans intact, Live rejects unsigned requests and callback failure leaves cutoff running.

### Tests

- [ ] T051 [P] [US4] Test connector lifecycle, one-time secrets, log eviction and operations-only access in apps/offboarding/tests/Integration/ConnectorApiTest.php.
- [ ] T052 [P] [US4] Test exact HR wire contract, freshness boundaries, polling promotion, concurrent rotation, duplicate races, unmatched addresses and cross-connector isolation in apps/offboarding/tests/Integration/HrApiTest.php.
- [ ] T053 [P] [US4] Test callback body, route freezing, redirect approvals, retry clock, response truncation and absent versus failed attempts in apps/offboarding/tests/Integration/CallbackTest.php.
- [ ] T054 [P] [US4] Test pilot confirmation, mapping, badge, rotation and delivery inspector in apps/offboarding/src/Connectors.spec.ts.

### Implementation

- [ ] T055 [US4] Persist connector lifecycle, durable deduplication and bounded delivery logs in apps/offboarding/lib/Migration/Version1000Date20261225000500.php. Apply [data-model.md](data-model.md) definitions for `Connector.id`, `Connector.name`, `Connector.product`, `Connector.owner`, `Connector.validated field map`, `Connector.approved default URL`, `Connector.encrypted secret`, `Connector.key revision`, `Connector.Setup/Live`, `Connector.paused flag`, `Connector.deleted time`. Apply [data-model.md](data-model.md) definitions for `Event.unique connector + external event ID`, `Event.kind`, `Event.outcome`, `Event.plan nullable`, `Event.destination`, `Event.received time`. Apply [data-model.md](data-model.md) definitions for `Delivery.attempt ID`, `Delivery.connector/time index`, `Delivery.event reference`, `Delivery.protected mapped payload and outcome`.
- [ ] T056 [US4] Implement operations-only CRUD, mapping validation, one-time generation and rotation, pause overlay, resume, audited retirement and dispatch shutdown in apps/offboarding/lib/Service/ConnectorService.php. Expose lifecycle, confirmed real test and delivery routes in apps/offboarding/lib/Controller/ConnectorController.php and apps/offboarding/appinfo/routes.php.
- [ ] T057 [US4] Implement contract timestamp, raw signed bytes, query rejection and constant-time verification before mapping in apps/offboarding/lib/Service/HrAuthentication.php. Serialize promotion on signed POST or GET with rotation. Reject invalid supplied signatures even in Setup.
- [ ] T058 [US4] Record received attempts, reserve event transactionally, map presets and custom fields, resolve unique primary emails and invoke shared create/update/cancel in apps/offboarding/lib/Service/EventProcessor.php. Preserve creator and origin, reject locked updates and retain duplicate receipts after log eviction.
- [ ] T059 [US4] Capture each originating plan transition with event override or default destination in apps/offboarding/lib/Service/Transaction.php. Implement isolated POST worker in apps/offboarding/lib/BackgroundJob/Callback.php with per-hop resolved approvals including internal hosts, credential stripping, redirect cap, contract backoff and protected attempt results.
- [ ] T060 [US4] Wire public event POST and scoped GET in apps/offboarding/lib/Controller/HrController.php and apps/offboarding/appinfo/routes.php. Apply transport checks to both and return contract acknowledgements, safe status, step and nullable last attempt including polling-only events.
- [ ] T061 [US4] Build Administration HR panel in apps/offboarding/src/Connectors.vue with product presets, mapping, approved destination, address, state, one-time secret, unsigned real-effects warning, confirmed test, lifecycle controls and newest delivery details. Mount in apps/offboarding/src/Plans.vue.

## Phase 7 — User Story 5 — Oversee departures (P2)

**Goal** Reconcile scoped operations, commands, events and optional metrics.

**Independent test** Seed failed and completed HR plans. Compare delegated operations, user admin, lead and instance views with CLI, audit and PDF. Toggle creation and metrics independently.

### Tests

- [ ] T062 [P] [US5] Test role-specific retry and delivery access, retained management, immutable attribution and redaction in apps/offboarding/tests/Integration/OversightTest.php.
- [ ] T063 [P] [US5] Test command output, nonzero retry failures, CLI actor and five post-commit event payloads including rollback in apps/offboarding/tests/Integration/OperationsTest.php.
- [ ] T064 [P] [US5] Test opt-out, month boundaries, medians, distinct failures and nomination opens excluding scans in apps/offboarding/tests/Unit/MetricsTest.php.

### Implementation

- [ ] T065 [US5] Implement opt-in storage in apps/offboarding/lib/Migration/Version1000Date20261225000600.php and collection in apps/offboarding/lib/Service/Metrics.php. Count actual first preview reads per nomination, compute FR-31 measures using plans reaching each step as denominators and export anonymous totals only. Apply [data-model.md](data-model.md) definitions for `Monthly aggregate.opt-in only`, `Monthly aggregate.month`, `Monthly aggregate.counts by origin and failed step`, `Monthly aggregate.lead-time distribution and distinct first opens per nomination`.
- [ ] T066 [P] [US5] Register offboarding:plans, offboarding:connectors and offboarding:retry in apps/offboarding/appinfo/info.xml using apps/offboarding/lib/Command/Plans.php, apps/offboarding/lib/Command/Connectors.php and apps/offboarding/lib/Command/Retry.php. Reuse audited services and contract exit codes.
- [ ] T067 [P] [US5] Publish typed PlanCreated, PlanUpdated, PlanCancelled, CutoffStarted and PlanCompleted classes under apps/offboarding/lib/Event/ from apps/offboarding/lib/Service/EventPublisher.php after commit with plan and participant IDs and sequence.
- [ ] T068 [US5] Complete scoped operations history in apps/offboarding/lib/Controller/PlanController.php, apps/offboarding/lib/Controller/ConnectorController.php and apps/offboarding/src/Plans.vue. Reconcile From HR product, actor, timestamps, step attempts, retries, decisions and connector transitions against reports. Hide private paths and secrets.

## Phase 8 — Polish and cross-cutting concerns

Require all stories and verify SC-01 through SC-06 before submission.

- [ ] T069 [P] Run build/autoloaderchecker.sh, SQLite and PostgreSQL autotest, Vitest and build/integration/features/offboarding.feature per specs/001-offboarding-handover/quickstart.md. Check owning-app regressions, localization and unit coverage for changed logic.
- [ ] T070 [P] Exercise specs/001-offboarding-handover/quickstart.md on disposable Nextcloud 36 with dedicated minute cron, concurrent large transfers and callback outages. Measure five-minute access loss, bounded batches and streamed ZIP. Verify all client surfaces, actual mail reply, wipe requests, reconciliation and privacy.
- [ ] T071 Record human live validation and unaided lead and successor pilot results against SC-01–06 in specs/001-offboarding-handover/quickstart.md. Review permissions, licenses and focused review splits against specs/001-offboarding-handover/plan.md before submission.
## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 ─┐
                        └→ US4 ──────┴→ US5 → Polish
```

US4 can start against US1 with fixture transitions. Finish callback verification after US3 supplies real outcomes. US5 needs both branches. Serialize shared route, bootstrap, transaction and view edits. Within each phase follow ID order except for the independent groups below. Run tests against missing behavior first and repeat at each checkpoint.

## Parallel examples by story

| Story | Independent work |
|---|---|
| US1 | T012–T014 cover API, timing and UI separately. After T018 split T019 notifications from T020 Accounts. |
| US2 | T022–T024 use distinct suites. After T029 split T030 history from T031 grants. After T032 split T033 controls from T034 reminders. |
| US3 | Run T035–T037 against separate fixtures. Execute the eight operational steps strictly in order. |
| US4 | Split T051–T054 across administration, wire format, callbacks and browser components. |
| US5 | Split T062–T064 by suite and T066–T067 by CLI and events. |

T003–T004 and T005–T006 can pair within their phases. Run T069 and T070 in separate environments.

## Implementation strategy

Demonstrate scheduling through T021 using a test entitlement reader and controlled clock. US1 alone cannot deliver Files access or execute cutoff. Repeat its acceptance scenarios after US2 and US3. Treat all three P1 stories as the minimum end-to-end handover pilot. Review provider changes separately from orchestration, then integrate HR and oversight and repeat the live checks before rollout.
