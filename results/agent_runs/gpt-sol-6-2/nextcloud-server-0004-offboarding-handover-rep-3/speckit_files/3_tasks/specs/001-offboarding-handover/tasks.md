<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

---
description: "Implementation tasks for Offboarding and Handover"
---

# Tasks for Offboarding and Handover

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/), and [quickstart](quickstart.md).

Paths are repository-relative unless linked from this document. New implementation filenames are proposed within the plan's application structure. IDs indicate implementation order. `[P]` indicates work on separate files that can proceed together once shared prerequisites are complete. Story labels map to the specification. Test tasks follow the plan and repository requirements for behavioral coverage and live validation.

## Phase 1 — Setup

- [ ] T001 Scaffold the bundled app for Nextcloud 36 in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/AppInfo/Application.php`, register default enablement in `core/shipped.json`, and wire Vue entry `apps/offboarding/src/main.ts` into the existing build using `vite.config.ts`. Use existing dependencies and SPDX headers.

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Add portable migrations and transactional plan/open-claim mappers in `apps/offboarding/lib/Migration/Version010000Date20261209000000.php`, `apps/offboarding/lib/Db/PlanMapper.php`, and `apps/offboarding/lib/Db/OpenPlanClaimMapper.php`. Implement the [data-model.md definitions for Plan.ID, Plan.leaver UID, Plan.successor UID, Plan.creator UID or connector ID, Plan.origin, Plan.connector name snapshot, Plan.current accepted HR event reference, Plan.last working day, Plan.local cutoff time, Plan.zone, Plan.cutoff UTC, Plan.manager message, Plan.reply snapshot, Plan.state, Plan.revision, Plan.timestamps for creation, first preview, start and closure, Open plan claim.leaver UID, and Open plan claim.plan ID](data-model.md#data-model), including due/viewer indexes and transactional claim ownership.
- [ ] T003 [P] Implement shared due-work persistence and claim/receipt primitives in `apps/offboarding/lib/Migration/Version010001Date20261209000001.php` and `apps/offboarding/lib/Db/OutboxMapper.php`. Apply [data-model.md Outbox.unique logical message ID, Outbox.plan revision, Outbox.event/destination binding, Outbox.channel, Outbox.due time, Outbox.attempt count, Outbox.lease, Outbox.outcome, and Outbox.bounded diagnostics](data-model.md#data-model), including due index and acknowledgement evidence.
- [ ] T004 [P] Implement current-grant authorization in `apps/offboarding/lib/Service/PlanPolicy.php` and delegated administration and configuration in `apps/offboarding/lib/Settings/Admin.php`. Use existing account-disable scope and defaults for team-lead access, cutoff and reply. Distinguish viewer, editor, leaver-only and operator grants and test decisions in `apps/offboarding/tests/Unit/Service/PlanPolicyTest.php`.

## Phase 3 — US1 Schedule a departure (P1)

**Goal** — Authorized managers can schedule, update and cancel departures from Accounts, and affected users can see the plan and receive notices.

**Independent test** — As a scoped team lead, create a future plan, update its date and successor, then cancel. Verify one stable plan ID, affected-user notifications and access changes. Verify an out-of-scope lead and stale revision cannot change it.

- [ ] T005 [P] [US1] Test the Accounts and My offboarding contract, same-plan upsert, eligible Me ordering, stale revision, first-attempt dispatch, DST and reminder timing in `apps/offboarding/tests/Integration/PlanContractTest.php`.
- [ ] T006 [P] [US1] Add Playwright coverage for scoped Accounts scheduling, edits, cancellation and My offboarding views in `tests/playwright/e2e/offboarding/schedule.spec.ts`.
- [ ] T007 [US1] Implement shared save/edit/cancel/read and optional acknowledgement in `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Service/CutoffClock.php`. Validate both accounts against [data-model.md Plan.leaver UID and Plan.successor UID](data-model.md#data-model), serialize open-claim and revision changes against worker claims, resolve local dates and DST per research, and persist due work atomically. Dispatch today/past immediately after commit and scan indexed future work every minute in `apps/offboarding/lib/BackgroundJob/DuePlanJob.php`; invalidate obsolete reminders and due work by revision.
- [ ] T008 [US1] Implement post-commit notices, three-day reminder, activity, audit and typed lifecycle dispatch in `apps/offboarding/lib/Notification/Notifier.php`, `apps/offboarding/lib/Service/PlanEvents.php`, and `lib/public/Offboarding/Events/PlanLifecycleEvent.php`, including identifiers and durable retry of delivery intents.
- [ ] T009 [US1] Wire the authenticated, CSRF-protected plan contract in `apps/offboarding/appinfo/routes.php` and `apps/offboarding/lib/Controller/PlanController.php`. Expose origin and scoped views, and return equivalent inaccessible responses for hidden and missing plans.
- [ ] T010 [P] [US1] Add the Accounts action with searchable successor selector and editable date, cutoff and message in `apps/settings/src/sections/account-management/components/OffboardingDialog.vue` and register it from `apps/settings/src/sections/account-management/main.ts`.
- [ ] T011 [P] [US1] Build My offboarding plan views and optional acceptance in `apps/offboarding/src/views/MyOffboarding.vue` and admin policy controls in `apps/offboarding/src/views/OffboardingSettings.vue`.

## Phase 4 — US2 Prepare the handover and protect personal folders (P1)

**Goal** — Successors can browse eligible live files and history while leavers retain control of private folders and notes.

**Independent test** — Seed a future plan with nested marks, recoverable versions and trash, and a colleague grant. Verify read-only access across Files clients, immediate privacy propagation after marking or changing successor, and a leaver-only ZIP with unique relative paths.

- [ ] T012 [P] [US2] Test leaver-only mutations and archive contract, stable lineage through rename/deletion, deduplicated totals and archive paths, and access revocation during streaming in `apps/offboarding/tests/Integration/PersonalFoldersContractTest.php`.
- [ ] T013 [P] [US2] Test listing, direct and historical reads, preview-derived sharing, revocation and write rejection across native entry points in `apps/offboarding/tests/Integration/PreviewAccessContractTest.php`; test folder notes in `tests/playwright/e2e/offboarding/preview.spec.ts`.
- [ ] T014 [US2] Persist and query independent markers and notes and verified historical provenance in `apps/offboarding/lib/Migration/Version010002Date20261209000002.php` and `apps/offboarding/lib/Service/FolderPrivacyService.php`. Apply [data-model.md Folder designation and note.plan, Folder designation and note.origin storage identity, Folder designation and note.stable folder identity, Folder designation and note.optional note, Folder designation and note.personal marker, and Folder designation and note.revision](data-model.md#data-model); enforce ancestor marks and suppress unknown lineage.
- [ ] T015 [US2] Implement the live successor-only mount and shared eligibility guard in `apps/offboarding/lib/Mount/PreviewMountProvider.php`, `apps/offboarding/lib/Service/PreviewAccess.php`, and `apps/offboarding/lib/Db/PreviewMapper.php`. Persist and reconcile [data-model.md Preview and derived grant.plan ID, Preview and derived grant.current successor, Preview and derived grant.access generation, Preview and derived grant.root identity, Preview and derived grant.mount lifecycle, Preview and derived grant.native share ID, Preview and derived grant.eligible source identity, Preview and derived grant.grant generation, and Preview and derived grant.final destination identity](data-model.md#data-model). Record first preview and transition atomically. Recheck revision and generation before reads and deny preview writes.
- [ ] T016 [P] [US2] Gate colleague shares and direct/share/public/embedded resolution through preview eligibility and native share policy in `apps/files_sharing/lib/MountProvider.php` and `apps/offboarding/lib/Service/DerivedGrantService.php`. Enforce read-only permissions on derived access.
- [ ] T017 [P] [US2] Apply the eligibility guard before historical listing and download in `apps/files_trashbin/lib/Sabre/TrashbinPlugin.php` and `apps/files_versions/lib/Sabre/Plugin.php`; use stable provenance across move and deletion.
- [ ] T018 [P] [US2] Expose notes, mark/unmark and privacy-filtered totals in `apps/offboarding/lib/Controller/PersonalFoldersController.php`. Implement a streaming, overlap-deduplicated personal ZIP with live cutoff checks in `apps/offboarding/lib/Service/PersonalArchive.php`.
- [ ] T019 [US2] Register the Files sidebar note view and personal controls through `apps/offboarding/src/files.ts` and `apps/offboarding/src/components/FolderHandover.vue`. Wire authenticated routes in `apps/offboarding/appinfo/routes.php` and app entry points in `apps/offboarding/lib/AppInfo/Application.php`.

## Phase 5 — US3 Complete the departure and keep work available (P1)

**Goal** — Cutoff secures the account and transfers eligible work and access in a recoverable order, with a private report.

**Independent test** — Execute a due plan containing active credentials, a registered wipe device, nested personal history, outgoing/incoming shares and group roles. Force a mid-step failure and retry. Verify credentials, purge, links, assignments, absence and report totals, including one result per effect.

- [ ] T020 [P] [US3] Test due/retry authorization, preflight rejection with zero effects, empty runs, concurrent claims and crashes before and after each effect in `apps/offboarding/tests/Integration/CutoffContractTest.php`.
- [ ] T021 [P] [US3] Test credential revocation and wipe handshake, purge and retained lineage, URL continuity for each eligible share provider, dated destination collisions and original sharer authority in `apps/offboarding/tests/Integration/CutoffNativeEffectsTest.php`.
- [ ] T022 [P] [US3] Test group role exclusion, indefinite absence behavior, report privacy and channel-specific reconciliation in `apps/offboarding/tests/Integration/HandoverReportTest.php`; cover CLI listing and retry in `apps/offboarding/tests/Integration/OperatorContractTest.php`.
- [ ] T023 [US3] Implement cutoff preflight, claim and retry orchestration in `apps/offboarding/lib/Service/CutoffRunner.php` and `apps/offboarding/lib/Db/CutoffJournalMapper.php`. Persist [data-model.md Cutoff journal.plan, Cutoff journal.ordered step, Cutoff journal.deterministic effect key, Cutoff journal.attempts, Cutoff journal.lease/fencing state, Cutoff journal.effect status, Cutoff journal.sanitized outcome, Cutoff journal.measurements, Cutoff journal.destination binding, and Cutoff journal.committed receipts](data-model.md#data-model) in `apps/offboarding/lib/Migration/Version010003Date20261209000003.php`. Revalidate successor, storage capability and provenance before effects, freeze inputs, revoke preview at start, reconcile observable effects before retry, and audit start, step outcomes and completion.
- [ ] T024 [US3] Implement step 1 in `apps/offboarding/lib/Service/Cutoff/DisableAccount.php` and `lib/private/Authentication/Token/RemoteWipe.php`. Disable access, preserve wipe-only protocol state for registered devices and revoke ordinary sessions, remembered logins and app passwords.
- [ ] T025 [US3] Implement step 2 in `apps/offboarding/lib/Service/Cutoff/PurgePersonal.php` using native live Files, trash and version backends. Purge only verified personal lineage and journal deduplicated totals without recording private names.
- [ ] T026 [US3] Implement step 3 in `apps/offboarding/lib/Service/Cutoff/MoveWork.php` and `apps/files/lib/Service/OwnershipTransferService.php`. Reuse transfer primitives behind the existing manual interface, bind one collision-safe dated destination, transfer eligible recoverable trash and versions and persist source-to-target identities.
- [ ] T027 [US3] Implement steps 4 and 5 in `apps/offboarding/lib/Service/Cutoff/ContinueShares.php` and `apps/offboarding/lib/Controller/ReshareController.php`. Retarget eligible outgoing and preview-derived shares through native providers while preserving identity, recipients, permissions and links. Continue eligible same-group incoming grants, notify other sharers and recheck original sharer authority before re-sharing.
- [ ] T028 [US3] Implement step 6 in `apps/offboarding/lib/Service/Cutoff/CopyMemberships.php`. Journal allowed groups and corresponding group-admin roles, skip instance-admin privileges and retain leaver memberships.
- [ ] T029 [US3] Implement step 7 in `apps/offboarding/lib/Service/Cutoff/SetAbsence.php`, `apps/dav/lib/Service/AbsenceService.php` and `apps/dav/lib/Controller/OutOfOfficeController.php`. Extend native absence handling and its consumers for indefinite absence starting at cutoff, replacement and snapshot reply.
- [ ] T030 [US3] Implement step 8 in `apps/offboarding/lib/Service/HandoverReport.php`, `apps/offboarding/lib/Service/ReportPdfRenderer.php` and `apps/offboarding/lib/Controller/ReportController.php`. Freeze and persist [data-model.md Report.unique plan ID, Report.frozen counts and bytes, Report.step/share/group outcomes, Report.retries, Report.report artifact reference, and Report.delivery status per recipient/channel](data-model.md#data-model) in `apps/offboarding/lib/Migration/Version010004Date20261209000004.php`. Stream a localized private PDF, queue in-app and email with stable message identity and ambiguous SMTP reconciliation, and complete after durable report and delivery intents exist. Route creator status for HR plans through the connector binding.
- [ ] T031 [US3] Wire the eight steps in spec order, with job registration and shared operator authorization, in `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/lib/BackgroundJob/DuePlanJob.php`. Add web report, retry and preflight-only successor correction in `apps/offboarding/appinfo/routes.php` and `apps/offboarding/lib/Controller/OperatorController.php`. Add streamed/status-filtered plan listing and retry in `apps/offboarding/lib/Command/ListPlans.php` and `apps/offboarding/lib/Command/RetryPlan.php`.

## Phase 6 — US4 Drive plans from HR (P2)

**Goal** — Connector admins can verify mappings, receive signed and deduplicated HR events, and expose status by polling and callback.

**Independent test** — Configure a connector, submit a setup sample and a signed create twice, update and cancel, then poll and observe callback delivery. Verify unique account matching, deduplication after log rollover and zero requests to unapproved destinations.

- [ ] T032 [P] [US4] Test setup isolation, signed intake and polling under all states, key rotation, byte-bound signatures, timestamp boundaries, cross-connector scoping, all event actions, account ambiguity and replay after rollover in `apps/offboarding/tests/Integration/HrContractTest.php`.
- [ ] T033 [P] [US4] Test exact callback approval, connection address enforcement, redirect checks, pause/deletion, cadence, redaction and stable delivery IDs using a fake clock and transport in `apps/offboarding/tests/Integration/CallbackContractTest.php`.
- [ ] T034 [US4] Persist connector lifecycle, approved destinations and event receipts in `apps/offboarding/lib/Migration/Version010005Date20261209000005.php`, `apps/offboarding/lib/Db/ConnectorMapper.php`, and `apps/offboarding/lib/Db/HrEventMapper.php`. Apply [data-model.md Connector.ID, Connector.display name, Connector.product, Connector.mapping revision and field selectors, Connector.state, Connector.encrypted secret, Connector.key revision, Connector.default destination reference, Connector.creator, and Connector.timestamps](data-model.md#data-model), [data-model.md Approved destination.connector, Approved destination.canonical HTTPS destination, Approved destination.normalized scope, Approved destination.approving actor, Approved destination.internal approval, and Approved destination.permitted resolved address scope](data-model.md#data-model), and [data-model.md HR event ledger.unique connector/event ID, HR event ledger.receive time, HR event ledger.payload fingerprint, HR event ledger.action, HR event ledger.processing state, HR event ledger.accepted plan ID, and HR event ledger.sanitized latest result](data-model.md#data-model). Bound visible redacted log history while retaining durable deduplication.
- [ ] T035 [P] [US4] Implement authorized connector management, audit, secret display and rotation, admin-only internal approval, Setup-only sample mapping and redacted log views in `apps/offboarding/lib/Controller/ConnectorSettingsController.php` and `apps/offboarding/src/views/HrConnectors.vue`. Add secret-free connector listing in `apps/offboarding/lib/Command/ListConnectors.php`.
- [ ] T036 [P] [US4] Implement signed production intake and polling in `apps/offboarding/lib/Controller/HrController.php` and `apps/offboarding/lib/Service/HrRequestAuthenticator.php`. Verify the signed request before mapping and receipt lookup, serialize acceptance against connector and key changes, activate Setup on first valid production intake and return durable receipts and duplicates per contract.
- [ ] T037 [P] [US4] Implement approved callback transport and worker in `apps/offboarding/lib/Service/CallbackDestinationPolicy.php` and `apps/offboarding/lib/BackgroundJob/CallbackJob.php`. Authorize each attempt and redirect before connecting, enforce approved address at connection time, apply pause and deletion rules, preserve delivery identity across retries and persist bounded sanitized outcomes.
- [ ] T038 [US4] Process accepted events in `apps/offboarding/lib/BackgroundJob/HrEventJob.php` using `apps/offboarding/lib/Service/HrAccountMatcher.php`. Resolve unique effective email across backends including disabled accounts and overrides. Use the shared plan mutation path, preserve binding on rejection and enqueue subsequent plan transitions to the applied event binding in `apps/offboarding/lib/Service/PlanEvents.php`. Wire connector routes, polling outcomes and job/command registration in `apps/offboarding/appinfo/routes.php` and `apps/offboarding/lib/AppInfo/Application.php`.

## Phase 7 — Cross-cutting validation

- [ ] T039 [P] Aggregate opted-in monthly plan volume, HR proportion, median preparation time, failure rate per cutoff step and preview-open proportion in `apps/offboarding/lib/Service/SurveyMetrics.php`. Register with the shipped survey integration and test aggregates and opt-out in `apps/offboarding/tests/Unit/Service/SurveyMetricsTest.php`.
- [ ] T040 Run the live acceptance matrix in `specs/001-offboarding-handover/quickstart.md`, PHPUnit on SQLite and PostgreSQL, relevant native Files/DAV/share and manual transfer regressions, Playwright, PHP lint and `build/autoloaderchecker.sh`. Exercise fresh install, upgrade, MySQL/MariaDB where available, and opt-in and opt-out. Record observed timing, usability, continuity and retry results against SC-001–005 in `specs/001-offboarding-handover/validation.md`.

## Dependencies and parallel execution

```text
Setup → Foundation → US1 → US2 → US3 → US4 → Cross-cutting validation
                       └─────────────────────→ Opt-in metrics after cutoff outcomes exist
```

US2 uses US1's scheduled plan and current successor. US3 uses US1's claim and US2's verified provenance and grant bindings. US4 reuses plan mutation and observes cutoff lifecycle. Each story's test can use fixtures for its prerequisites. Write story tests before that story's implementation. Serialize edits to shared routes, application registration and lifecycle files.

| Story | Parallel example |
| --- | --- |
| US1 | T005 and T006 can be authored together. After T009, T010 and T011 can proceed together. |
| US2 | T012 and T013 can be authored together. After T015, T016, T017 and T018 can proceed together. |
| US3 | T020, T021 and T022 can be authored together. The cutoff effects are wired and validated in order. |
| US4 | T032 and T033 can be authored together. After T034, T035, T036 and T037 can proceed together using the shared persistence contracts. |

## Implementation strategy

Validate US1 first as the scheduling MVP using a future plan and the Accounts and My offboarding flows. Complete US2 and US3 for an end-to-end manual offboarding release candidate. Add HR after the shared workflow can emit and recover cutoff outcomes. Validate each increment using its own checkpoint and run the full quickstart before submission.

The implementation plan calls for maintainer discussion before starting this cross-subsystem feature. Its proposed review slices cover Accounts and plans, Files privacy and continuity, cutoff and reporting, and HR.
