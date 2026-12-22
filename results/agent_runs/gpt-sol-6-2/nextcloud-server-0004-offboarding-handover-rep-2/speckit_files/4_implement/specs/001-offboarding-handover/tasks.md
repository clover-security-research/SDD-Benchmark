---
description: "Implementation tasks for Offboarding and Handover"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks for Offboarding and Handover

**Input** · [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [Nextcloud interfaces](contracts/nextcloud.md), [HR v1](contracts/hr-v1.md), and [quickstart](quickstart.md)

**Format** · IDs follow dependency order. `[P]` identifies tasks that can run concurrently once their prerequisites are met. Story labels match the specification. New paths are proposed unless they already exist.

## Phase 1 · Setup

- [X] T001 Register the bundled app for Nextcloud 36 in `apps/offboarding/appinfo/info.xml` and default-enable it in `core/shipped.json`.
- [X] T002 [P] Prepare app entry points and test/build configuration using the existing root toolchain in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/src/main.ts`, `vite.config.ts`, and `apps/offboarding/tests/bootstrap.php`.

## Phase 2 · Foundational

- [X] T003 Define authorization and cutoff calculation regression cases in `apps/offboarding/tests/Unit/Service/PlanAuthorizationTest.php` and `apps/offboarding/tests/Unit/Service/CutoffTimeTest.php`.
- [X] T004 [P] Implement centralized current-scope authorization in `apps/offboarding/lib/Service/PlanAuthorization.php`. Separate instance admins, offboarding admins, delegated admins, team leads and participants. Use existing disable authority and the manager relationship for team leads, enforce protected-account policy and scope connector and trusted OCC actors.
- [X] T005 [P] Implement feature settings defaults and instance-local cutoff resolution in `apps/offboarding/lib/Service/OffboardingConfig.php` and `apps/offboarding/lib/Service/CutoffTime.php`. Cover immediate plans, overrides and the specified DST rules.
- [X] T006 [P] Build portable plan/reservation persistence with indexed due lookup and compare-and-set revisions in `apps/offboarding/lib/Migration/Version000001Date20261209000000.php` and `apps/offboarding/lib/Db/PlanMapper.php`. Implement [data-model.md](data-model.md) fields `Plan.id`, `Plan.leaverUid`, `Plan.successorUid`, `Plan.originalCreator`, `Plan.source`, `Plan.owningConnector`, `Plan.reportRecipient`, `Plan.localDate`, `Plan.localTime`, `Plan.zone`, `Plan.cutoffInstant`, `Plan.state`, `Plan.revision`, `Plan.freezeTimestamp`, `Plan.currentStep`, `Plan.timestamps`, `Open plan reservation.leaverUid` and `Open plan reservation.planId`.
- [X] T007 [P] Implement the transactional effect outbox and dispatch/reconciliation interfaces in `apps/offboarding/lib/Migration/Version000001Date20261209000100.php`, `apps/offboarding/lib/Db/OutboxMapper.php` and `apps/offboarding/lib/BackgroundJob/DispatchEffects.php`. Apply [data-model.md](data-model.md) fields `Outbox.effectKey`, `Outbox.recipient`, `Outbox.destinationReference`, `Outbox.planRevision`, `Outbox.statusSequence`, `Outbox.availability`, `Outbox.lease` and `Outbox.deliveryState`. Use stable notification IDs and mail identities with ambiguous handoffs held for reconciliation.

## Phase 3 · US1 Schedule and manage a departure (P1, MVP)

**Goal** · Enable scoped managers to schedule and amend one plan per leaver and keep participants informed.

**Independent test** · As a scoped team lead, schedule a future departure, check plan visibility and delivery, change the successor and date, then cancel. Verify the former successor loses plan access and the leaver can still sign in.

- [X] T008 [P] [US1] Add PHPUnit lifecycle and browser contract coverage for concurrent saves, stale revisions, cutoff races, protected accounts, team-lead toggle, participant visibility and exact notification recipients in `apps/offboarding/tests/Integration/PlanLifecycleTest.php` and `apps/offboarding/tests/Integration/PlanControllerTest.php`.
- [X] T009 [P] [US1] Cover the Accounts and My offboarding journey in `apps/settings/src/sections/account-management/components/UserList.spec.ts` and `tests/playwright/e2e/offboarding/schedule.spec.ts`.
- [X] T010 [US1] Implement transactional create-or-amend, cancel and shared freeze arbitration in `apps/offboarding/lib/Service/PlanService.php`. Preserve original creation attribution, validate successors, reserve the leaver slot through failures and persist immediate work for the executor. Return revision conflicts when another edit or cutoff wins.
- [X] T011 [US1] Implement authenticated, CSRF-protected plan management, detail and successor search in `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/appinfo/routes.php` per `contracts/nextcloud.md`. Filter eligible successors and show eligible “Me” first.
- [X] T012 [US1] Wire Accounts actions and plan editor in `apps/settings/src/sections/account-management/components/UserList.vue` and `apps/settings/src/sections/account-management/components/OffboardingPlanDialog.vue` after T011.
- [X] T013 [P] [US1] Build My offboarding and the delegated plan list with team-lead and cutoff settings in `apps/offboarding/lib/Settings/Personal.php`, `apps/offboarding/lib/Settings/Admin.php`, `apps/offboarding/src/views/MyOffboarding.vue` and `apps/offboarding/src/views/OffboardingAdmin.vue` after T011.
- [X] T014 [P] [US1] Deliver in-app and mail lifecycle notices with the optional creation message, activity entries, sanitized audit and typed post-commit events in `apps/offboarding/lib/Service/PlanEffects.php`, `lib/public/Offboarding/Event/PlanLifecycleEvent.php` and `apps/admin_audit/lib/Listener/OffboardingListener.php` after T010. Cover recipients and disconnect former successors on reassignment or cancellation.
- [X] T015 [P] [US1] Register `offboarding:plan:list` with status filtering, trusted operator context and privacy-safe output in `apps/offboarding/lib/Command/ListPlans.php` after T010.

## Phase 4 · US2 Prepare the handover and protect personal files (P1)

**Goal** · Provide a live read-only work preview and give the leaver control over personal content before cutoff.

**Independent test** · Seed a handover plan, mark and unmark nested folders, rename a marked tree, export a path-preserving ZIP and add a work note. Verify eligibility and restricted writes through Files and DAV with supported desktop/mobile clients, including history and previously issued preview grants.

- [ ] T016 [P] [US2] Specify Files/DAV contract cases for path reuse, private history, stale grants, collision suffixes, cancellation and reassignment, and eligible reads and share creation in `apps/offboarding/tests/Integration/PreviewAccessTest.php` and `apps/dav/tests/unit/Connector/Sabre/OffboardingPreviewTest.php`.
- [X] T017 [P] [US2] Test marks, notes, private ZIP authorization and reminder timing in `apps/offboarding/tests/Integration/PersonalFoldersTest.php` and `tests/playwright/e2e/offboarding/privacy.spec.ts`.
- [X] T018 [US2] Persist stable folder identities, lineage, annotations and coalesced totals in `apps/offboarding/lib/Migration/Version000001Date20261209000200.php`, `apps/offboarding/lib/Db/PersonalFolderMapper.php` and `apps/offboarding/lib/Service/PersonalFolderService.php`. Apply [data-model.md](data-model.md) fields `Personal designation.plan`, `Personal designation.storageId`, `Personal designation.fileId`, `Personal designation.historyReferences`, `Personal designation.pathMetadata`, `Folder note.plan`, `Folder note.folderIdentity`, `Folder note.text` and `Folder note.revision`.
- [ ] T019 [US2] Capture move, delete and restore lineage and reconcile history through `apps/offboarding/lib/Listener/FilesLineageListener.php`, `apps/files_trashbin/lib/Trash/TrashManager.php` and `apps/files_versions/lib/Versions/VersionManager.php`. Withhold uncertain historical entries and serialize privacy changes with export and cutoff manifests.
- [ ] T020 [US2] Register the collision-safe root mount and filtered read-only current and historical entries in `apps/offboarding/lib/Files/HandoverMountProvider.php`, `apps/offboarding/lib/Files/PreviewStorage.php` and `apps/dav/lib/Connector/Sabre/OffboardingPreviewPlugin.php`. Apply [data-model.md](data-model.md) fields `Preview and derived share.plan`, `Preview and derived share.successor`, `Preview and derived share.mountIdentity`, `Preview and derived share.stableTarget` and `Preview and derived share.revision`. Check eligibility on listing, metadata, read and download.
- [ ] T021 [US2] Enforce eligibility at creation and resolution of preview-derived shares, including direct links, cached access, public and embedded surfaces in `apps/offboarding/lib/Service/PreviewShareService.php`, `apps/files_sharing/lib/MountProvider.php` and `lib/private/Share20/Manager.php`. Persist [data-model.md](data-model.md) fields `Preview and derived share.shareProvider` and `Preview and derived share.shareId` in `apps/offboarding/lib/Db/PreviewShareMapper.php` and `apps/offboarding/lib/Migration/Version000001Date20261209000210.php`. Preserve independent grants and revoke derived grants on exclusion, cancellation or reassignment.
- [X] T022 [P] [US2] Add leaver-only streaming ZIP export, mark and note mutations, viewer-filtered totals and reminder scheduling in `apps/offboarding/lib/Controller/PreparationController.php`, `apps/offboarding/lib/Service/PersonalExportService.php` and `apps/offboarding/lib/BackgroundJob/ExportReminder.php` after T019. Revalidate eligibility during export and when a reminder is dispatched.
- [ ] T023 [US2] Wire the Files actions, privacy notice, eligible folder notes and My offboarding export controls in `apps/files/src/offboarding/actions.ts`, `apps/files/src/views/FilesSidebar.vue` and `apps/offboarding/src/views/MyOffboarding.vue` after T020–T022. Cover authenticated, public and embedded entry points according to access policy.

## Phase 5 · US3 Complete cutoff and recover from failure (P1)

**Goal** · Execute cutoff in the specified order and resume interrupted steps without duplicating effects.

**Independent test** · Seed a due plan with private content, device credentials, all outgoing share types, an incoming share and privileged roles. Interrupt after an item effect, retry as an authorized admin and verify account security, privacy, access continuity and the report.

- [ ] T024 [P] [US3] Add ordered-cutoff, lease interruption, unavailable successor and retry contract tests in `apps/offboarding/tests/Integration/CutoffRetryTest.php` and `apps/offboarding/tests/Integration/ReportAndConsentContractTest.php`.
- [ ] T025 [P] [US3] Specify transfer, share provider, purge and absence regressions in `apps/files/tests/Service/OwnershipTransferServiceTest.php`, `apps/files_trashbin/tests/Trash/TrashManagerTest.php`, `apps/files_versions/tests/Versions/VersionManagerTest.php`, `apps/offboarding/tests/Integration/ShareContinuityTest.php` and `apps/dav/tests/unit/Service/AbsenceServiceTest.php`.
- [ ] T026 [US3] Implement indexed due dispatch, atomic preflight/freeze, immediate dispatch and fenced step execution with item reconciliation in `apps/offboarding/lib/BackgroundJob/RunDuePlans.php`, `apps/offboarding/lib/Service/CutoffExecutor.php`, `apps/offboarding/lib/Db/CheckpointMapper.php` and `apps/offboarding/lib/Migration/Version000001Date20261209000300.php`. Apply [data-model.md](data-model.md) fields `Execution checkpoint.plan`, `Execution checkpoint.step`, `Execution checkpoint.state`, `Execution checkpoint.leaseOwner`, `Execution checkpoint.fence`, `Execution checkpoint.attemptCount`, `Execution checkpoint.timestamps`, `Execution checkpoint.failure`, `Execution checkpoint.itemJournal.operationKey` and `Execution checkpoint.itemJournal.targetIdentity`. Remove preview at freeze, stop on failure and enforce availability rules before and after freeze.
- [ ] T027 [P] [US3] Implement step 1 in `apps/offboarding/lib/Service/Step/SecureAccount.php` after T026. Confirm disablement, revoke session tokens, app passwords and remembered logins, request registered-device wipe and retain the acknowledgement state used by `lib/private/Authentication/Token/RemoteWipe.php` and `core/Controller/WipeController.php`.
- [ ] T028 [P] [US3] Implement step 2 in `apps/offboarding/lib/Service/Step/PurgePersonalFiles.php` after T026. Reconcile the private manifest before transfer, persist identities before deletion, suppress new trash entries and purge live content, trash and versions via their owning backends.
- [ ] T029 [P] [US3] Implement step 3 in `apps/offboarding/lib/Service/Step/TransferWorkFiles.php` and scope reusable operations in `apps/files/lib/Service/OwnershipTransferService.php` after T026. Use a distinct dated destination on collision, checkpoint target identities and preserve existing manual transfer behavior.
- [ ] T030 [US3] Implement step 4 using the reconciled transfer mapping from T029 in `apps/offboarding/lib/Service/Step/PreserveOutgoingShares.php` and the owning providers in `apps/sharebymail/lib/ShareByMailProvider.php`, `apps/federatedfilesharing/lib/FederatedShareProvider.php` and `lib/private/Share20/DefaultShareProvider.php`. Rebind eligible shares in place and preserve original tokens, recipient identities, permissions and expiry.
- [ ] T031 [P] [US3] Implement step 5 and authenticated owner consent in `apps/offboarding/lib/Service/Step/RequestIncomingConsent.php`, `apps/offboarding/lib/Controller/ConsentController.php` and `apps/offboarding/lib/Db/ConsentMapper.php` after T026. Apply [data-model.md](data-model.md) fields `Preview and derived share.incomingConsent.originalShare`, `Preview and derived share.incomingConsent.owner`, `Preview and derived share.incomingConsent.frozenSuccessor`, `Preview and derived share.incomingConsent.plan` and `Preview and derived share.incomingConsent.decision`. Cap access at still-valid source rights and expiry and preserve independent access.
- [ ] T032 [P] [US3] Implement step 6 in `apps/offboarding/lib/Service/Step/TransferRoles.php` and persist approvals in `apps/offboarding/lib/Db/GrantApprovalMapper.php` after T026. Apply [data-model.md](data-model.md) fields `Privileged grant approval.plan`, `Privileged grant approval.successor`, `Privileged grant approval.group`, `Privileged grant approval.privilege`, `Privileged grant approval.approvingAdmin` and `Privileged grant approval.timestamp`. Support instance-admin approval, recheck it at execution, preserve existing roles and record skips including the instance admin group.
- [ ] T033 [P] [US3] Implement step 7 in `apps/offboarding/lib/Service/Step/SetAbsence.php` and extend `apps/dav/lib/Service/AbsenceService.php`, `apps/dav/lib/Db/Absence.php` and `apps/dav/lib/Db/AbsenceMapper.php` after T026. Persist open-ended absence from the exact cutoff instant with the designated replacement and configured wording, preserving finite absences.
- [ ] T034 [P] [US3] Verify Dompdf compatibility with Nextcloud's dependency and licensing constraints, then integrate the approved renderer with local fonts, escaped templates and external resources and script execution disabled in `3rdparty/composer.json` and `apps/offboarding/lib/Service/ReportPdf.php`.
- [ ] T035 [US3] Implement step 8 and report authorization in `apps/offboarding/lib/Service/Step/DeliverReport.php`, `apps/offboarding/lib/Db/ReportMapper.php` and `apps/offboarding/lib/Controller/ReportController.php` after T027–T034. Persist [data-model.md](data-model.md) fields `Report.planId`, `Report.aggregateResults`, `Report.retryHistory` and `Report.recipientIds`. Deliver the FR-012 totals and outcomes through the outbox, authorize before rendering private PDFs and address HR human reports to the designated administrator.
- [ ] T036 [US3] Wire cutoff steps in order and expose step progress, sanitized failures, eligible retries, approval and out-of-office controls, and report download in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/appinfo/routes.php`, `apps/offboarding/lib/Controller/CutoffController.php`, `apps/offboarding/lib/Command/RetryPlan.php` and `apps/offboarding/src/views/OffboardingAdmin.vue`. Extend `apps/offboarding/lib/Service/PlanEffects.php` for cutoff events, retry and step audit records, and completion activity.

## Phase 6 · US4 Manage departures from HR (P2)

**Goal** · Give HR operators signed departure submission and polling with durable receipts and callback status.

**Independent test** · Configure a connector, validate a sample, submit and replay signed create/update/cancel events, and poll accepted and unmatched outcomes. Verify secret rotation, connector isolation and failed-then-successful callback delivery.

- [X] T037 [P] [US4] Write HR v1 POST/GET contract tests for signing, scope, clock skew, activation, replay conflict, email matching, rotation and pause in `apps/offboarding/tests/Integration/HrV1ContractTest.php`.
- [X] T038 [P] [US4] Write callback contract and admin view tests for sequence, destination selection and revalidation, retry windows, suppression and diagnostics in `apps/offboarding/tests/Integration/CallbackContractTest.php` and `tests/playwright/e2e/offboarding/connector.spec.ts`.
- [X] T039 [US4] Model connector configuration and destination approval in `apps/offboarding/lib/Migration/Version000001Date20261209000400.php`, `apps/offboarding/lib/Db/ConnectorMapper.php`, `apps/offboarding/lib/Db/DestinationMapper.php` and `apps/offboarding/lib/Service/ConnectorService.php`. Apply [data-model.md](data-model.md) fields `Connector.id`, `Connector.name`, `Connector.product`, `Connector.preset`, `Connector.mappingRevision`, `Connector.state`, `Connector.signingSecret`, `Connector.credentialGeneration`, `Connector.accountScope`, `Connector.defaultApprovedDestination`, `Connector.designatedAdministrator`, `Approved destination.connector`, `Approved destination.canonicalDestination`, `Approved destination.administratorApproval`, `Approved destination.networkPolicy` and `Approved destination.active`. Enforce protected scope, secret display once and lifecycle/rotation audit.
- [X] T040 [P] [US4] Implement exact-byte request authentication and validated sample/live mappings in `apps/offboarding/lib/Service/HrRequestVerifier.php` and `apps/offboarding/lib/Service/HrEventMapper.php` after T039. Apply `contracts/hr-v1.md` for canonical signing, skew, request paths and normalized input.
- [X] T041 [P] [US4] Persist scoped receipts independently of the latest-500 operator view in `apps/offboarding/lib/Migration/Version000001Date20261209000500.php` and `apps/offboarding/lib/Db/DeliveryMapper.php` after T039. Apply [data-model.md](data-model.md) fields `Delivery.connector`, `Delivery.eventId`, `Delivery.action`, `Delivery.normalizedPayloadFingerprint`, `Delivery.redactedSummary`, `Delivery.processingOutcome`, `Delivery.planId`, `Delivery.chosenDestination`, `Delivery.timestamps` and `Delivery.lastCallbackResult`.
- [X] T042 [US4] Build HR v1 submission and polling in `apps/offboarding/lib/Controller/HrEventController.php`, `apps/offboarding/lib/Service/HrIngestionService.php` and `apps/offboarding/appinfo/routes.php` after T040–T041. Check global primary-email uniqueness before scope, atomically persist activation and receipts with plan mutations and outbox work, enforce plan ownership and return contract responses for identical and conflicting replays.
- [ ] T043 [US4] Queue status callbacks with immutable transition sequence and selected destination in `apps/offboarding/lib/Service/HrStatusPublisher.php` after T042. Wire it into the durable lifecycle transitions and cutoff status in `apps/offboarding/lib/Service/PlanEffects.php` and `apps/offboarding/lib/Service/CutoffExecutor.php`.
- [X] T044 [P] [US4] Implement callback dispatch with current connector and destination checks at every approved redirect, resolution policy, retries and redaction in `apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php` and `apps/offboarding/lib/Db/CallbackAttemptMapper.php` after T041. Persist [data-model.md](data-model.md) fields `Outbox.callbackAttempts.attemptTime`, `Outbox.callbackAttempts.httpStatus` and `Outbox.callbackAttempts.diagnostics`. Exercise the job with T043's transition records.
- [X] T045 [US4] Expose delegation-checked connector lifecycle, approval, mapping validation, submission address, test event and delivery diagnostics in `apps/offboarding/lib/Controller/ConnectorAdminController.php`, `apps/offboarding/appinfo/routes.php` and `apps/offboarding/src/views/Connectors.vue` after T042–T044. Register `offboarding:connector:list` in `apps/offboarding/lib/Command/ListConnectors.php` with privacy-safe output.

## Phase 7 · Polish and cross-cutting concerns

- [ ] T046 [P] Test and implement opt-in aggregate metrics in `apps/offboarding/tests/Unit/Service/OffboardingMetricsTest.php` and `apps/offboarding/lib/Service/OffboardingMetrics.php`. Use the survey collector boundary when present and FR-020's five measures without identifiers or personal folder details.
- [ ] T047 [P] Run coverage on SQLite and PostgreSQL via `autotest.sh`, Vitest and Playwright via `package.json`, and the new PHP autoload check via `build/autoloaderchecker.sh` after T046 and all story phases. Include changed owning-app logic and fix failures in its owning files.
- [ ] T048 Validate a fresh live Nextcloud 36 install and all client, cutoff, connector and measurement scenarios in `specs/001-offboarding-handover/quickstart.md`. Record measured SC-001–005 results or outstanding beta evidence, and provide the contributor with reproducible live checks before submission.

## Dependencies and execution order

```mermaid
flowchart LR
    Setup --> Foundation --> US1
    US1 --> US2 --> US3 --> US4 --> Validation
```

US2 uses the plan lifecycle. US3 uses the privacy manifest and preview revocation. US4 uses the shared lifecycle and cutoff status transitions. HR contract tests and connector configuration can start after the foundation. Complete the integrated HR journey after cutoff is available. Use seeded plans for focused US2 and US3 checks.

| Story | Parallel execution example |
|---|---|
| US1 | Write T008 and T009 together. After T010, develop effects (T014) and OCC listing (T015) alongside the controller (T011). |
| US2 | Write T016 and T017 together. After T019, develop the preview mount (T020) and ZIP/reminder endpoints (T022) together. |
| US3 | Write T024 and T025 together. After T026, develop the independent step handlers T027–T029 and T031–T033 concurrently. |
| US4 | Write T037 and T038 together. After T039, develop signing and mapping (T040) and receipt persistence (T041) together. |

## Implementation strategy

1. Complete setup, foundation and US1. Demo future scheduling, amendment and cancellation. Use the cutoff transition tests to check arbitration. Full immediate execution arrives with US3.
2. Add US2 and verify the Files privacy boundary before implementing destructive cutoff steps.
3. Add US3 and verify recovery, continuity and reporting on a disposable instance.
4. Integrate US4 with the same lifecycle and run the full acceptance matrix. Group implementation reviews as described in the plan and discuss the cross-subsystem interfaces with maintainers before implementation.
