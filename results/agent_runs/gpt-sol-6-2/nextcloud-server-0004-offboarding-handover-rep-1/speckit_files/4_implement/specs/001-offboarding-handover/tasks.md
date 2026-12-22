<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

---

description: "Implementation tasks for Offboarding and Handover"
---

# Tasks for Offboarding and Handover

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths are repository-relative. Write behavioral tests before the corresponding implementation. Field citations use the data model's descriptive field names. Bracketed `[P]` marks work that can proceed alongside the other tasks in its listed parallel group. Story labels map to the specification.

## Phase 1 — Setup

- [X] T001 Scaffold the Offboarding app manifest and bootstrap in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/AppInfo/Application.php`, with PHP 8.3+, SPDX headers and existing Nextcloud registration conventions.
- [X] T002 Register the bundled default-enabled app in `core/shipped.json` and wire Vue 3/TypeScript entry points in `apps/offboarding/src/main.ts` and `vite.config.ts` using the server build conventions.

## Phase 2 — Foundation

- [X] T003 [P] Add SQLite/PostgreSQL persistence tests for competing initial inserts, revision checks, terminal slot release, failed-claim retention and fenced outbox recovery in `apps/offboarding/tests/Integration/PlanPersistenceTest.php`.
- [X] T004 [P] Cover role precedence, changing management scope and successor eligibility in `apps/offboarding/tests/Unit/PlanPolicyTest.php`.
- [X] T005 Implement indexed plan and open-slot migrations and transaction/revision operations in `apps/offboarding/lib/Migration/Version010000Date20261209000000.php` and `apps/offboarding/lib/Db/PlanMapper.php`. Apply [data-model.md](data-model.md) definitions for `Plan.ID`, `Plan.leaver UID`, `Plan.successor UID`, `Plan.original creator UID`, `Plan.source type`, `Plan.connector ID`, `Plan.last working day`, `Plan.local cutoff time/time zone`, `Plan.effective UTC cutoff`, `Plan.creation message`, `Plan.status`, `Plan.revision`, `Plan.schedule revision`, `Plan.assignment generation`, `Plan.creation/update/claim/end times`, `Plan.latest accepted connector event ID`, `Open plan slot.leaver UID` and `Open plan slot.active plan ID`.
- [X] T006 Add fenced, transactional effect persistence and a recoverable dispatcher in `apps/offboarding/lib/Migration/Version010000Date20261209000100.php`, `apps/offboarding/lib/Db/EffectMapper.php` and `apps/offboarding/lib/BackgroundJob/DispatchEffects.php`. Apply [data-model.md](data-model.md) definitions for `Effect and outbox.stable effect key`, `Effect and outbox.plan`, `Effect and outbox.stage`, `Effect and outbox.opaque item key or recipient`, `Effect and outbox.intended effect`, `Effect and outbox.progress`, `Effect and outbox.lease` and `Effect and outbox.reconciliation references`.
- [X] T007 Reuse account disable authority from `apps/provisioning_api/lib/Controller/UsersController.php` and implement current-scope plan projections, role precedence, retry and connector authorization, and enabled native-local successor checks in `apps/offboarding/lib/Service/PlanPolicy.php`.
- [X] T008 Add delegated settings and localized defaults in `apps/offboarding/lib/Settings/OffboardingSection.php`, `apps/offboarding/lib/Settings/OffboardingSettings.php` and `apps/offboarding/src/OffboardingSettings.vue` (FR-020).
- [X] T009 [P] Cover stable folder lineage, overlapping roots, read/share gates and aggregate projections in `apps/offboarding/tests/Unit/HandoverAccessTest.php`.
- [X] T010 [P] Cover replay after accepted notification and mail submission in `apps/offboarding/tests/Integration/MessageDeliveryTest.php`.
- [X] T011 Implement shared plan/assignment gates, deduplicated personal inventory and stable historical ancestry for cutoff and preview in `apps/offboarding/lib/Service/HandoverAccess.php`, `apps/offboarding/lib/Db/PersonalDesignationMapper.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000200.php`. Apply [data-model.md](data-model.md) definitions for `Personal designation.plan ID`, `Personal designation.stable storage/file identity` and `Personal designation.marked time`, including historical lineage and aggregate-only projections.
- [ ] T012 Implement durable notification and mail acceptance keyed by effect identity in `apps/offboarding/lib/Service/MessageDelivery.php`. Verify replay after ambiguous acceptance against a transport that supports durable idempotency before claiming SC-005.

## Phase 3 — User Story 1 · Schedule and manage a departure (P1, MVP)

**Goal** — Create, revise, cancel and track one plan per leaver.

**Independent test** — Schedule as an authorized lead, verify leaver and successor messages and participant views, then reassign and cancel the same plan. Repeat outside the lead's scope and with lead access disabled.

- [X] T013 [P] [US1] Cover OCS list/detail/create/upsert/revision/cancel and My offboarding authorization, projections and error codes in `apps/offboarding/tests/Integration/PlanControllerTest.php`.
- [X] T014 [P] [US1] Cover DST gaps and overlaps, today/past eligibility, and assignment and schedule revisions in `apps/offboarding/tests/Unit/PlanScheduleTest.php`.
- [X] T015 [P] [US1] Add Accounts and My offboarding interaction coverage in `tests/playwright/offboarding-plans.spec.ts`.
- [X] T016 [US1] Implement instance-local scheduling and transactional plan creation/edit/cancel in `apps/offboarding/lib/Service/PlanSchedule.php` and `apps/offboarding/lib/Service/PlanService.php`. Queue immediate due work and creation/assignment messages, retain original attribution and invalidate outgoing assignment access on commit (FR-001–005).
- [X] T017 [US1] Publish committed creation, update and cancellation through typed events in `lib/public/Offboarding/Events/PlanCreatedEvent.php`, `lib/public/Offboarding/Events/PlanUpdatedEvent.php` and `lib/public/Offboarding/Events/PlanCancelledEvent.php`. Wire audit and Activity through `apps/offboarding/lib/Service/PlanObservability.php` with stable identities, participant IDs and revisions (FR-021).
- [X] T018 [US1] Wire the plan routes and filtered projections in `apps/offboarding/appinfo/routes.php` and `apps/offboarding/lib/Controller/PlanController.php` using the session contract in [interfaces.md](contracts/interfaces.md).
- [X] T019 [US1] Expose Accounts actions and plan tracking in `apps/settings/src/sections/account-management/components/Users/UserRowActions.vue` and `apps/offboarding/src/components/PlanDialog.vue`, with the eligible “Me” option, schedule editing and cancellation.
- [X] T020 [US1] Register the leaver's My offboarding personal settings page and render the date, successor and summary in `apps/offboarding/lib/Settings/MyOffboarding.php` and `apps/offboarding/src/MyOffboarding.vue`.

## Phase 4 — User Story 2 · Keep work accessible at cutoff (P1)

**Goal** — Execute the ordered handover with durable retries and a reconciled report.

**Independent test** — Run cutoff with sessions, owned files, personal history, outgoing and incoming shares, and group roles. Interrupt individual effects, retry as an authorized admin, and check stable destinations, links, credentials and delivery identities.

- [ ] T021 [P] [US2] Test claim/edit races, competing workers, successor loss, step failures and recovery boundaries in `apps/offboarding/tests/Integration/CutoffRecoveryTest.php`.
- [X] T022 [P] [US2] Cover retry, report/PDF and session-bound re-share contract and permission checks in `apps/offboarding/tests/Integration/CutoffControllerTest.php`.
- [ ] T023 [P] [US2] Cover role snapshots, aggregate reporting and delivery deduplication in `apps/offboarding/tests/Unit/CutoffEffectsTest.php`.
- [X] T024 [US2] Implement indexed due dispatch, atomic claim, worker fencing and ordered retries in `apps/offboarding/lib/Migration/Version010000Date20261209000300.php`, `apps/offboarding/lib/BackgroundJob/RunCutoff.php` and `apps/offboarding/lib/Service/CutoffRunner.php`. Lock mutations and close preview/ZIP at claim, snapshot cutoff-time groups, and check the frozen successor before disable and each dependent action. Apply [data-model.md](data-model.md) definitions for `Execution claim and step.plan ID`, `Execution claim and step.claim timestamp`, `Execution claim and step.immutable successor`, `Execution claim and step.ordered stage`, `Execution claim and step.current attempt`, `Execution claim and step.lease/fence`, `Execution claim and step.start/end`, `Execution claim and step.retry history`, `Execution claim and step.safe error category` and `Execution claim and step.aggregate results`.
- [X] T025 [US2] Implement step 1 in `apps/offboarding/lib/Service/DisableAccessStep.php` using account disable, `lib/private/Authentication/Token/RemoteWipe.php` and `lib/private/Authentication/RememberLogin/RememberLoginTokenMapper.php`. Reconcile device wipe intents and revoke remaining credentials while preserving the restricted wipe handshake.
- [X] T026 [US2] Implement step 2 in `apps/offboarding/lib/Service/PurgePersonalStep.php` with provider hooks in `apps/files_trashbin/lib/Trash/TrashManager.php` and `apps/files_versions/lib/Versions/VersionManager.php`. Persist aggregate totals before changes, suppress new trash, remove historical copies and reconcile absence on retry.
- [X] T027 [US2] Implement step 3 in `apps/offboarding/lib/Service/MoveFilesStep.php` and stage reusable move primitives in `apps/files/lib/Service/OwnershipTransferService.php`. Reserve a recognizable collision-safe destination once, persist node mappings and reconcile partial moves. Cover compatibility in `apps/files/tests/Service/OwnershipTransferServiceTest.php`.
- [X] T028 [US2] Implement step 4 in `apps/offboarding/lib/Service/PreserveOutboundSharesStep.php` and coordinate updates through `lib/private/Share20/Manager.php` and existing user, group, public, mail and federated providers. Preserve identifiers, access and tokens, retain per-provider outcomes and expose a rebind operation for eligible preview shares.
- [X] T029 [US2] Implement step 5 in `apps/offboarding/lib/Service/HandleIncomingSharesStep.php` and `apps/offboarding/lib/Controller/IncomingShareController.php`. Use cutoff-time teammate eligibility and durable re-share intents, excluding inaccessible items and rechecking current permissions before applying an action.
- [X] T030 [US2] Implement step 6 in `apps/offboarding/lib/Service/GrantGroupRolesStep.php`, adding missing memberships and group-admin assignments from the snapshot, retaining the leaver's grants and recording the skipped instance-admin authority.
- [X] T031 [US2] Implement step 7 in `apps/offboarding/lib/Service/SetAbsenceStep.php` and `apps/dav/lib/Service/AbsenceService.php`, with a cutoff-instant indefinite absence and idempotent absence events. Cover existing finite ranges and retries in `apps/dav/tests/unit/Service/AbsenceServiceTest.php`.
- [X] T032 [P] [US2] Verify and integrate the planned `dompdf/dompdf` release and resolved dependencies through `composer.json` and `composer.lock` using the existing vendor workflow.
- [X] T033 [US2] Implement step 8 in `apps/offboarding/lib/Service/HandoverReportService.php`, `apps/offboarding/lib/Db/ReportMapper.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000400.php`. Finalize and deliver an aggregate-only report to deduplicated creator/successor recipients, including connector creator attribution, and render the PDF from the snapshot with local-only resources and script execution disabled. Apply [data-model.md](data-model.md) definitions for `Report.immutable aggregate snapshot`, `Report.counts/bytes`, `Report.outbound and incoming outcomes`, `Report.roles and exclusions`, `Report.retry counts and stage results` and `Report.recipient identities and delivery effects`.
- [X] T034 [US2] Wire ordered steps and recovery into `apps/offboarding/lib/Service/CutoffRunner.php` and register the worker in `apps/offboarding/lib/AppInfo/Application.php`. Emit committed cutoff events in `lib/public/Offboarding/Events/CutoffStartedEvent.php` and `lib/public/Offboarding/Events/CutoffCompletedEvent.php`, audit starts, steps and retries, and write successor completion Activity in `apps/offboarding/lib/Service/PlanObservability.php`.
- [X] T035 [US2] Register retry, report, PDF and original sharer actions in `apps/offboarding/appinfo/routes.php`, `apps/offboarding/lib/Controller/CutoffController.php` and `apps/offboarding/src/components/PlanDetails.vue` per [interfaces.md](contracts/interfaces.md), including safe failures and admin retry controls.

## Phase 5 — User Story 3 · Prepare and protect personal material (P1)

**Goal** — Provide read-and-share preview and history, folder notes, personal exclusions and the leaver ZIP.

**Independent test** — Share a preview parent, mark and move a nested personal folder, and verify live, archived and historical access is revoked for successor and recipient. Check notes, aggregate totals, one reminder and one copy of each covered file in the leaver ZIP.

- [ ] T036 [P] [US3] Cover Files and DAV preview permissions, archive traversal, history projection, share revocation and cutoff rebind in `apps/offboarding/tests/Integration/PreviewAccessTest.php`.
- [X] T037 [P] [US3] Cover owner-only notes/mark/ZIP OCS routes, aggregate projections and current-schedule reminder deduplication in `apps/offboarding/tests/Integration/PreparationControllerTest.php`.
- [ ] T038 [P] [US3] Cover Files actions, notes and embedded/public sharing flows in `tests/playwright/offboarding-preview.spec.ts`.
- [X] T039 [US3] Register a successor-root mount with synthetic IDs and read-and-share permissions in `apps/offboarding/lib/Files/PreviewMountProvider.php`, `apps/offboarding/lib/Files/PreviewStorage.php` and `apps/offboarding/lib/AppInfo/Application.php`. Apply shared access gates on node operations and mount discovery.
- [X] T040 [US3] Project eligible read-only trash and versions through `apps/offboarding/lib/Files/PreviewHistory.php`, `apps/files_trashbin/lib/Trash/TrashManager.php`, `apps/files_versions/lib/Versions/VersionManager.php` and the DAV history entry points. Maintain historical ancestry across file events and exclude unattributable entries.
- [X] T041 [US3] Persist preview share provenance in `apps/offboarding/lib/Db/PreviewShareMapper.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000500.php`. Gate creation and recipient reads, traversal, downloads and archives through `lib/private/Share20/Manager.php` and `apps/files_sharing/lib/AppInfo/Application.php`. Integrate eligible rebind with `apps/offboarding/lib/Service/PreserveOutboundSharesStep.php`. Apply [data-model.md](data-model.md) definitions for `Preview share.plan ID`, `Preview share.assignment generation`, `Preview share.source and projected identities`, `Preview share.provider and share ID`, `Preview share.share policy context` and `Preview share.state`.
- [X] T042 [US3] Implement owned-folder marks, escaped notes, eligible note reads and deduplicated streaming ZIP in `apps/offboarding/lib/Controller/PreparationController.php`, `apps/offboarding/lib/Db/NoteMapper.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000600.php`, using the shared privacy gate and registering routes in `apps/offboarding/appinfo/routes.php`. Apply [data-model.md](data-model.md) definitions for `Note.plan ID`, `Note.owned folder identity`, `Note.short plain text` and `Note.updated time`.
- [ ] T043 [US3] Show preparation actions and notes in `apps/offboarding/src/files.ts` and `apps/files/src/views/FilesSidebar.vue` and expose the ZIP in `apps/offboarding/src/MyOffboarding.vue`. Verify authenticated Files, public share and Smart Picker/reference consumers use the shared permissions.
- [X] T044 [US3] Enqueue and dispatch one reminder for the current revision in `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/BackgroundJob/SendPersonalReminder.php`, including the short preparation window and suppression on cancellation, rescheduling or claim (FR-008).

## Phase 6 — User Story 4 · Drive departures from HR (P2)

**Goal** — Manage connectors and accept signed, deduplicated HR changes with scoped polling and reliable callbacks.

**Independent test** — Preview unsigned sample mapping, then submit signed create/update/cancel and concurrent replays. Exercise ambiguous matching, pause, rotation and a failing controlled callback, and check scoped polling, retry and retained diagnostics.

- [ ] T045 [P] [US4] Cover HR signature and route contracts, state transitions, matching, ownership, concurrency and duplicate receipt after log eviction in `apps/offboarding/tests/Integration/HrEventsControllerTest.php`.
- [X] T046 [P] [US4] Cover connector settings authorization, isolated mapping, once-only secret display, callback approval and retry schedules in `apps/offboarding/tests/Integration/ConnectorSettingsTest.php` and `apps/offboarding/tests/Unit/CallbackDeliveryTest.php`.
- [X] T047 [US4] Add delegated connector lifecycle, encrypted credentials, destination enrollment and isolated mapping in `apps/offboarding/lib/Service/ConnectorService.php`, `apps/offboarding/lib/Db/ConnectorMapper.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000700.php`. Apply [data-model.md](data-model.md) definitions for `Connector.ID`, `Connector.unique reference`, `Connector.display name`, `Connector.preset`, `Connector.field mapping`, `Connector.immutable creator`, `Connector.encrypted signing secret`, `Connector.key generation`, `Connector.configuration revision`, `Connector.default destination`, `Connector.state`, `Connector.prior state before pause`, `Destination.connector ID`, `Destination.destination ID`, `Destination.exact normalized HTTPS URL`, `Destination.enrolled internal address set`, `Destination.active flag` and `Destination.metadata`.
- [X] T048 [US4] Validate signed POST/GET request envelopes in `apps/offboarding/lib/Service/HrRequestVerifier.php` and `apps/offboarding/lib/Controller/HrEventsController.php` per [interfaces.md](contracts/interfaces.md), with HTTPS, constant-time verification, timestamp limits and connector state checks before mapping.
- [X] T049 [US4] Resolve unique authoritative primary emails and apply matching/ownership policy via the ordinary plan service in `apps/offboarding/lib/Service/HrEventService.php`. Persist activation, receipts, mutations and delivery intents atomically in `apps/offboarding/lib/Db/HrEventMapper.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000800.php`. Apply [data-model.md](data-model.md) definitions for `Event receipt and diagnostic record.connector ID`, `Event receipt and diagnostic record.event ID`, `Event receipt and diagnostic record.payload digest`, `Event receipt and diagnostic record.action`, `Event receipt and diagnostic record.received time`, `Event receipt and diagnostic record.outcome`, `Event receipt and diagnostic record.plan ID`, `Event receipt and diagnostic record.original acknowledgement` and `Event receipt and diagnostic record.sanitized mapped/raw payload and callback diagnostics`.
- [X] T050 [US4] Queue immutable status payloads with the latest applied event and approved destination on committed plan transitions in `apps/offboarding/lib/Service/CallbackOutbox.php`. Deliver with HTTPS peer and redirect revalidation, state checks, bounded diagnostics and durable retries in `apps/offboarding/lib/BackgroundJob/SendCallback.php` and `apps/offboarding/lib/Migration/Version010000Date20261209000900.php`. Apply [data-model.md](data-model.md) definitions for `Status and callback attempt.connector/event/plan identity`, `Status and callback attempt.monotonic plan status sequence`, `Status and callback attempt.status`, `Status and callback attempt.step`, `Status and callback attempt.safe message`, `Status and callback attempt.destination ID`, `Status and callback attempt.enqueue/deadline/next-attempt times`, `Status and callback attempt.attempt number`, `Status and callback attempt.last HTTP status`, `Status and callback attempt.sanitized diagnostic` and `Status and callback attempt.stable delivery identity`.
- [X] T051 [US4] Wire session settings, paginated log, signed intake and connector-scoped polling in `apps/offboarding/appinfo/routes.php`, `apps/offboarding/lib/Controller/ConnectorSettingsController.php` and `apps/offboarding/lib/Controller/HrEventsController.php`. Render connector controls and diagnostics in `apps/offboarding/src/components/ConnectorSettings.vue`; audit lifecycle changes through `apps/offboarding/lib/Service/PlanObservability.php`.
- [ ] T052 [US4] Validate activation, secret rotation, pause/resume, duplicate delivery and log navigation through the settings UI in `tests/playwright/offboarding-connectors.spec.ts`.

## Phase 7 — Polish and cross-cutting verification

- [X] T053 [P] Add behavioral tests and trusted local OCC plan listing, retry and connector listing in `apps/offboarding/tests/Unit/OperationsCommandTest.php`, `apps/offboarding/lib/Command/ListPlans.php`, `apps/offboarding/lib/Command/RetryPlan.php` and `apps/offboarding/lib/Command/ListConnectors.php`, with safe summaries and nonzero rejected retry.
- [ ] T054 [P] Implement and test opt-in-only telemetry for monthly plans, HR proportion, median lead time, failures by step and successor preview opens in `apps/offboarding/lib/Service/OffboardingTelemetry.php`, `apps/offboarding/lib/Migration/Version010000Date20261209001000.php` and `apps/offboarding/tests/Unit/OffboardingTelemetryTest.php`. Apply [data-model.md](data-model.md) definitions for `Preview measurement.plan ID`, `Preview measurement.assignment generation` and `Preview measurement.first authorized successor open time`.
- [ ] T055 [P] Verify clean install and 35-to-36 upgrade default enablement in `core/shipped.json` with coverage in `apps/offboarding/tests/Integration/BundledInstallTest.php`.
- [X] T056 Run the app and affected subsystem suites on SQLite and PostgreSQL with `autotest.sh`, run frontend and Playwright checks from `package.json`, and run `build/autoloaderchecker.sh`.
- [ ] T057 Execute [quickstart.md](quickstart.md) on a full disposable Nextcloud distribution and record SC-001–005 results, including due latency, client and provider coverage, credential revocation, privacy, and duplicate/retry reconciliation.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3
                      │     │
                      └─────┴──→ US4

US3 + US4 → Final verification
```

US2 uses the US1 plan lifecycle and the foundational privacy inventory. Its cutoff tests can seed personal marks directly. US3 uses US2 history purge hooks and share rebind; its preview and preparation cases can use a scheduled plan without running cutoff. US4 intake uses US1; final callback integration uses US2 cutoff transitions and can proceed alongside US3 in separate files. Sequence edits to shared routing, bootstrap, plan and observability files.

### Parallel examples

- Foundation — Write persistence and role-policy tests together. Write the privacy and message-delivery suites together.
- US1 — Write the plan contract, scheduling and Accounts suites together before plan implementation.
- US2 — Write the recovery, controller and effects suites together. Resolve the PDF dependency alongside backend step integration before implementing the report renderer.
- US3 — Write the preview, preparation and browser suites together.
- US4 — Write the HR contract suite alongside connector settings and callback coverage.
- Final phase — Develop operations commands, telemetry and installation coverage in parallel, then run the full verification.

## Implementation strategy

1. Deliver setup, foundation and US1 as the scheduling MVP. Validate a future plan through reassignment and cancellation. Add US2 before relying on automated cutoff in production.
2. Deliver US2 and validate recovery at effect boundaries, then deliver US3 and verify privacy across the supported clients and share paths.
3. Deliver US4, then run upgrade, live and beta checks. Keep subsystem changes in focused increments and discuss the cross-subsystem interfaces with maintainers before implementation.
