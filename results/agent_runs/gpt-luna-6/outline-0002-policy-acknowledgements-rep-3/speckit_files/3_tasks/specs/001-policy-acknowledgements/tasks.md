---
description: "Task list for policy acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/api.yaml`, `quickstart.md`

**Tests**: The specification defines independent acceptance scenarios but does not explicitly request test-writing tasks. Independent test criteria are included for each story; implementation tests should follow the focused paths in `quickstart.md`.

**Organization**: Tasks are grouped by user story, in specification priority order, so each story can be implemented and reviewed as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes separate files and has no dependency on their incomplete work.
- **[Story]**: User story label from `spec.md`.
- Every task names the implementation file path.

## Phase 1: Setup

**Purpose**: Add the worker-side PDF dependency required by the design.

- [ ] T001 Add `pdfmake` 0.3 to `server/package.json` and update `yarn.lock` for worker-side PDF rendering.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable schema, model types, associations, and shared authorization before story work.

- [ ] T002 Create request, covered-document, round, and round-recipient tables, indexes, and deletion behavior in `server/migrations/20261222160000-create-acknowledgement-requests.ts`; implement canonical definitions from `data-model.md`: `AcknowledgementRequest.id`, `AcknowledgementRequest.teamId`, `AcknowledgementRequest.rootDocumentId`, `AcknowledgementRequest.createdById`, `AcknowledgementRequest.status`, `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.message`, `AcknowledgementRequest.requireTypedName`, `AcknowledgementRequest.currentRoundNumber`, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.createdAt`, `AcknowledgementRequest.updatedAt`, `AcknowledgementRequestDocument.requestId`, `AcknowledgementRequestDocument.documentId`, `AcknowledgementRequestDocument.titleSnapshot`, `AcknowledgementRequestDocument.active`, `AcknowledgementRequestDocument.order`, `AcknowledgementRound.id`, `AcknowledgementRound.requestId`, `AcknowledgementRound.number`, `AcknowledgementRound.startedById`, `AcknowledgementRound.startedAt`, `AcknowledgementRoundRecipient.id`, `AcknowledgementRoundRecipient.roundId`, `AcknowledgementRoundRecipient.recipientId`, `AcknowledgementRoundRecipient.eligible`, `AcknowledgementRoundRecipient.addedAt`, and `AcknowledgementRoundRecipient.removedAt`.
- [ ] T003 Create audience source, recipient, and recipient-source tables with required uniqueness and scan indexes in `server/migrations/20261222160100-create-acknowledgement-audience.ts`; implement canonical definitions from `data-model.md`: `AcknowledgementAudienceSource.id`, `AcknowledgementAudienceSource.requestId`, `AcknowledgementAudienceSource.sourceType`, `AcknowledgementAudienceSource.userId`, `AcknowledgementAudienceSource.groupId`, `AcknowledgementRecipient.id`, `AcknowledgementRecipient.requestId`, `AcknowledgementRecipient.userIdentity`, `AcknowledgementRecipient.userId`, `AcknowledgementRecipient.nameSnapshot`, `AcknowledgementRecipient.emailSnapshot`, `AcknowledgementRecipient.firstAddedAt`, `AcknowledgementRecipient.removedAt`, `AcknowledgementRecipient.emailTokenDigest`, `AcknowledgementRecipient.lastReminderAt`, `AcknowledgementRecipientSource.recipientId`, `AcknowledgementRecipientSource.sourceId`, `AcknowledgementRecipientSource.active`, and `AcknowledgementRecipientSource.groupNameSnapshot`.
- [ ] T004 Create immutable acknowledgement evidence storage, unique per-round-document response constraint, non-cascading revision/user/document evidence references, and ordinary evidence retention for at least seven years in `server/migrations/20261222160200-create-acknowledgements.ts`; implement canonical definitions from `data-model.md`: `Acknowledgement.id`, `Acknowledgement.requestId`, `Acknowledgement.roundId`, `Acknowledgement.recipientId`, `Acknowledgement.roundRecipientId`, `Acknowledgement.documentId`, `Acknowledgement.userId`, `Acknowledgement.userNameSnapshot`, `Acknowledgement.userEmailSnapshot`, `Acknowledgement.revisionId`, `Acknowledgement.revisionCreatedAt`, `Acknowledgement.confirmedAt`, `Acknowledgement.method`, `Acknowledgement.typedName`, `Acknowledgement.recorderId`, `Acknowledgement.recorderNameSnapshot`, `Acknowledgement.briefingDate`, `Acknowledgement.ipAddress`, and `Acknowledgement.userAgent`.
- [ ] T005 [P] Add Sequelize models and associations for requests, covered documents, rounds, and round recipients in `server/models/AcknowledgementRequest.ts`, `server/models/AcknowledgementRequestDocument.ts`, `server/models/AcknowledgementRound.ts`, and `server/models/AcknowledgementRoundRecipient.ts`.
- [ ] T006 [P] Add Sequelize models and associations for audience sources and resolved recipient projections in `server/models/AcknowledgementAudienceSource.ts`, `server/models/AcknowledgementRecipient.ts`, and `server/models/AcknowledgementRecipientSource.ts`.
- [ ] T007 [P] Add the immutable response model and typed acknowledgement export options to `server/models/Acknowledgement.ts` and `server/models/FileOperation.ts`, and add the acknowledgement workspace preference to `server/models/TeamPreference.ts`.
- [ ] T008 Register acknowledgement models and add shared API/report/notification types plus the common owner, administrator, audience, plan-entitlement, and self-hosted authorization policy in `server/models/index.ts`, `shared/types/acknowledgements.ts`, `shared/types/notifications.ts`, and `server/policies/acknowledgement.ts`.

**Checkpoint**: Schema and shared authorization are ready; story implementations can proceed subject to their dependencies below.

## Phase 3: User Story 1 - Request acknowledgement (Priority: P1) 🎯 MVP

**Goal**: Let an eligible document editor create a request for a selected audience, make covered documents readable, and notify that audience.

**Independent Test**: As an editor of a published, non-archived document, preview and create a request for users, groups, and everyone; verify deduplicated count, 14-day default due date, chosen options, nested coverage, read access, visible notice, and initial email. Confirm drafts, templates, archived documents, unauthorized editors, audiences above 10,000, and overlapping open requests are rejected.

- [ ] T009 [P] [US1] Implement audience resolution and preview for explicit users, groups, everyone, combined selections, deduplication, eligible workspace roles, and the 10,000-person limit in `server/commands/acknowledgementAudienceResolver.ts`.
- [ ] T010 [US1] Add validated `acknowledgements.audience` and `acknowledgements.create` RPC schemas and route handlers, and register the acknowledgement API in `server/routes/api/acknowledgements/schema.ts`, `server/routes/api/acknowledgements/acknowledgements.ts`, `server/routes/api/acknowledgements/index.ts`, and `server/routes/api/index.ts`.
- [ ] T011 [US1] Implement transactional request creation in `server/commands/acknowledgementCreator.ts`, including published/editable checks, request-time nested-document snapshot, 14-calendar-day default, settings, audience projection, initial round, uniqueness handling, and only-missing per-user read grants for every covered document.
- [ ] T012 [US1] Reconcile included-group membership additions and removals from API and synchronized group changes for open requests, retain confirmed former members, make unconfirmed former members ineligible, grant access to new recipients, and enqueue their initial notification in `server/commands/acknowledgementAudienceReconciler.ts`, `server/commands/groupsSyncer.ts`, and `server/routes/api/groups/groups.ts`.
- [ ] T013 [P] [US1] Add the initial request email template and preference-aware in-app/chat notification delivery, including owner message, due date, up to 600 characters of policy text, Open policy and Acknowledge actions, and delivery to new group members, in `server/emails/templates/acknowledgementRequest.ts`, `server/queues/tasks/AcknowledgementEmailTask.ts`, `server/queues/tasks/index.ts`, and `shared/types/notifications.ts`.
- [ ] T014 [US1] Add the owner request dialog with audience preview, due date, message, typed-name, and nested-document controls, plus the covered-document request notice in `app/scenes/Document/components/AcknowledgementRequestDialog.tsx` and `app/scenes/Document/components/Notices.tsx`.

## Phase 4: User Story 2 - Confirm in Outline or from email (Priority: P1)

**Goal**: Let recipients confirm each covered policy in app or from an email link, with idempotent evidence and a personal To confirm list.

**Independent Test**: Add a member, viewer, and guest to a request; verify each sees their own outstanding request and can confirm each covered document. Check the typed-name requirement, repeated in-app and email submissions, email GET with no mutation, current-round behavior for older links, closed-request rejection, and recorded identity, revision, time, method, and typed name.

- [ ] T015 [US2] Implement an idempotent, transactional in-app response command and `acknowledgements.confirm` endpoint that enforces current eligibility and typed-name requirements, records revision/time/method, captures IP address and user agent when available, and returns an existing response on repeats in `server/commands/acknowledgementResponder.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`.
- [ ] T016 [US2] Implement audience-bound email capability generation and digest-only storage, a read-only confirmation preview on GET, and explicit current-round confirmation on POST without creating a login session in `server/commands/acknowledgementEmailConfirmation.ts`, `server/routes/api/acknowledgements/emailConfirmation.ts`, and `server/routes/api/acknowledgements/acknowledgements.ts`.
- [ ] T017 [US2] Add the public email confirmation page that displays the policy text and closed/invalid-link explanations, and register its route in `app/scenes/Acknowledgements/EmailConfirmation.tsx` and `app/routes/index.tsx`.
- [ ] T018 [US2] Add acknowledgement API models and MobX fetch/actions for recipient-specific status, and build the personal To confirm list and in-app confirmation controls in `app/models/Acknowledgement.ts`, `app/stores/AcknowledgementsStore.ts`, `app/scenes/Acknowledgements/ToConfirm.tsx`, and `app/routes/authenticated.tsx`.
- [ ] T019 [US2] Add the per-covered-document confirmation banner and typed-name interaction, keeping it visible until the recipient confirms every covered document in the current round, in `app/scenes/Document/components/AcknowledgementNotice.tsx` and `app/scenes/Document/components/Notices.tsx`.

## Phase 5: User Story 4 - Track progress and export evidence (Priority: P1)

**Goal**: Give owners and administrators a private, current report with progress, filters, nudges, and downloadable evidence; show recipients only their own status and aggregate progress.

**Independent Test**: Create a request with confirmed, outstanding, overdue, and departed recipients. Verify owner/admin detail access, recipient-only status plus aggregate progress, round history, filters, live updates, reminder suppression, workspace disablement, and a private ZIP containing the required CSV and export-time policy PDF.

- [ ] T020 [US4] Implement a report loader and presenter with current and historical round statuses, confirmed/outstanding/overdue/left calculations, group/method/status filters, deleted or suspended user snapshots, and owner/admin-only identity, IP, and browser details in `server/commands/acknowledgementReportLoader.ts` and `server/presenters/AcknowledgementPresenter.ts`.
- [ ] T021 [US4] Add the `acknowledgements.list` report and To confirm API behavior, enforcing owner/admin individual visibility and audience-member own-status plus aggregate-only visibility in `server/routes/api/acknowledgements/acknowledgements.ts` and `server/routes/api/acknowledgements/schema.ts`.
- [ ] T022 [US4] Build owner/admin report views with round history, status counts, filters, audience rows, document-level progress, and a recipient view that omits other people's names and statuses in `app/scenes/Acknowledgements/Report.tsx`, `app/scenes/Acknowledgements/ReportRecipientRow.tsx`, and `app/scenes/Document/components/AcknowledgementNotice.tsx`.
- [ ] T023 [US4] Publish acknowledgement response/progress events through the existing websocket event processor and apply updates in the MobX store so open reports and covered documents refresh without reload in `server/queues/processors/WebsocketsProcessor.ts` and `app/stores/AcknowledgementsStore.ts`.
- [ ] T024 [US4] Add the administrator settings RPC and settings UI to enable or disable acknowledgements; preserve stored data, suppress banners and reminder sends while disabled, resume eligible open requests on re-enable, and enforce hosted Business/Enterprise access while permitting all self-hosted editions in `server/routes/api/acknowledgements/acknowledgements.ts`, `app/scenes/Settings/Acknowledgements.tsx`, and `app/routes/settings.tsx`.
- [ ] T025 [US4] Implement the scheduled reminder task for three days before due, due date, and weekly overdue delivery, with state/eligibility rechecks, no sends after confirmation or closure, and a per-recipient/request daily limit in `server/emails/templates/acknowledgementReminder.ts`, `server/queues/tasks/AcknowledgementRemindersTask.ts`, and `server/queues/tasks/index.ts`.
- [ ] T026 [US4] Add the owner `acknowledgements.nudge` command and endpoint to queue an additional reminder for outstanding eligible recipients in `server/commands/acknowledgementNudger.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`.
- [ ] T027 [US4] Implement the background export command and worker using `FileOperation` in `server/commands/acknowledgementExportCreator.ts`, `server/queues/tasks/AcknowledgementExportTask.ts`, and `server/services/acknowledgements/AcknowledgementPdfRenderer.ts`; write one CSV row per current audience member with name, email, status, confirmation time, method, recorder, typed name, confirmed revision, policy title, and last-updated date; render each covered policy PDF at export time, package a private ZIP, and preserve failure/preparing/complete states.
- [ ] T028 [US4] Add the export-ready email with private download link and report export status/download actions, including fresh export after file expiry and export access for closed reports, in `server/emails/templates/acknowledgementExportReady.ts`, `server/queues/tasks/AcknowledgementExportTask.ts`, and `app/scenes/Acknowledgements/Report.tsx`.

## Phase 6: User Story 3 - Record in-person briefings (Priority: P2)

**Goal**: Let managers of included groups record eligible members they briefed and import sign-in sheets with per-row results.

**Independent Test**: As a manager, record selected attendees for a group request and a request to everyone; import up to 2,000 rows. Verify only members in an applicable managed group are recorded, method/recorder/date are correct, and duplicate, invalid, unmatched, and over-limit rows receive clear outcomes without blocking valid rows.

- [ ] T029 [P] [US3] Implement manager and audience-group authorization for included groups and managers recording their own group members on everyone requests, plus idempotent in-person response recording with recorder identity, covered-document revision, and briefing date in `server/commands/acknowledgementInPersonRecorder.ts`.
- [ ] T030 [P] [US3] Implement sign-in-sheet parsing and per-row validation/results in `server/commands/acknowledgementSignInSheetImporter.ts`, accepting up to 2,000 rows, using today when no briefing date is supplied, and skipping invalid dates, duplicates, unmatched emails, and non-audience users while processing valid entries.
- [ ] T031 [US3] Add validated `acknowledgements.recordInPerson` and `acknowledgements.importSignInSheet` endpoints and manager attendee selection/import UI in `server/routes/api/acknowledgements/schema.ts`, `server/routes/api/acknowledgements/acknowledgements.ts`, and `app/scenes/Acknowledgements/RecordInPersonDialog.tsx`.

## Phase 7: User Story 5 - Manage policy changes and request lifecycle (Priority: P2)

**Goal**: Let owners adjust an open audience and due date, start a fresh round without losing evidence, close requests, and withdraw mistakes.

**Independent Test**: Edit a covered document and verify responses remain unchanged; update audience/due date/message; start a new round; exercise explicit and automatic close and withdrawal. Verify current eligibility, newly added recipients, preserved prior-round responses, removed withdrawn records, stopped banners/reminders, and retained closed reports.

- [ ] T032 [US5] Implement the transactional open-request update command and `acknowledgements.update` endpoint for audience, due date, and message changes, reconciling current-round eligibility and notifying newly added recipients in `server/commands/acknowledgementUpdater.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`.
- [ ] T033 [US5] Implement the explicit new-round command and `acknowledgements.newRound` endpoint, atomically incrementing the round, snapshotting current eligible recipients, preserving earlier responses, and sending a new initial email in `server/commands/acknowledgementRoundCreator.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`.
- [ ] T034 [US5] Implement owner/admin close and owner withdrawal commands/endpoints in `server/commands/acknowledgementCloser.ts`, `server/commands/acknowledgementWithdrawer.ts`, and `server/routes/api/acknowledgements/acknowledgements.ts`; close must preserve reports and stop active coverage, while withdrawal must atomically delete the request, audience, and responses.
- [ ] T035 [US5] Add scheduled automatic closure 30 days after the due date, keeping requests open before that boundary and making closed reports/export generation available afterward in `server/queues/tasks/AcknowledgementClosureTask.ts` and `server/queues/tasks/index.ts`.
- [ ] T036 [US5] Add report actions for request updates, new rounds, close, and withdrawal, and retain closed request reports while hiding their document notices in `app/scenes/Acknowledgements/Report.tsx` and `app/scenes/Document/components/Notices.tsx`.

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete audit coverage and ensure all feature entry points share the security and lifecycle rules.

- [ ] T037 Persist workspace audit events for creation, update, confirmation, in-person recording, new round, closure, withdrawal, and export, excluding capability tokens and other secrets, in `server/models/Event.ts`, `shared/utils/EventHelper.ts`, `server/commands/acknowledgementCreator.ts`, `server/commands/acknowledgementUpdater.ts`, `server/commands/acknowledgementResponder.ts`, `server/commands/acknowledgementInPersonRecorder.ts`, `server/commands/acknowledgementRoundCreator.ts`, `server/commands/acknowledgementCloser.ts`, `server/commands/acknowledgementWithdrawer.ts`, and `server/commands/acknowledgementExportCreator.ts`.
- [ ] T038 Register acknowledgement API handlers, models, queue tasks, authenticated scenes, settings scene, and MobX store in `server/routes/api/index.ts`, `server/models/index.ts`, `server/queues/tasks/index.ts`, `app/routes/authenticated.tsx`, `app/routes/settings.tsx`, `app/stores/index.ts`, and `app/stores/RootStore.ts`.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Adds the PDF renderer dependency.
- **Foundational (Phase 2)**: Depends on setup and blocks all story work with schema, models, types, and shared authorization.
- **User stories**: Depend on the foundational phase. User Story 2 additionally uses request/email delivery from User Story 1. User Story 4 needs request and confirmation data from User Stories 1 and 2. User Story 3 needs the response recording path from User Story 2. User Story 5 needs request creation and response history from User Stories 1 and 2.
- **Polish (Phase 8)**: Depends on all desired stories so lifecycle events and shared registration cover the complete feature.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; enables all other stories by creating requests and audiences.
- **User Story 2 (P1)**: Starts after Phase 2 and requires User Story 1's request and initial email flow.
- **User Story 4 (P1)**: Starts after Phase 2; its report and reminder/export flows require request and response data from User Stories 1 and 2.
- **User Story 3 (P2)**: Starts after Phase 2 and requires User Story 2's response persistence and authorization primitives.
- **User Story 5 (P2)**: Starts after Phase 2 and requires User Stories 1 and 2's request, audience, and response records.

### Parallel Opportunities

- After T004, T005, T006, and T007 can be implemented in parallel because they modify separate model files.
- In User Story 1, T009 audience resolution and T013 email template/notification delivery can proceed in parallel; route, creation, and UI tasks follow their interfaces.
- In User Story 4, T020 report loading and T024 workspace settings can proceed in parallel after the foundation; realtime work can proceed alongside report UI once the shared event shape is agreed.
- In User Story 3, T029 in-person recording and T030 sign-in-sheet parsing can proceed in parallel because they use separate commands.
- After User Stories 1 and 2, User Stories 3 and 5 can proceed in parallel; User Story 4 can proceed with them once its required response data is available.

## Parallel Example: User Story 3

```text
Task: T029 Implement manager-authorized in-person recording in server/commands/acknowledgementInPersonRecorder.ts
Task: T030 Implement sign-in-sheet parsing and per-row outcomes in server/commands/acknowledgementSignInSheetImporter.ts
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete User Story 1: preview and create an eligible request, grant required read access, and notify the audience.
3. Validate User Story 1 independently using its stated criteria.
4. Add User Story 2 for recipient confirmations, followed by reporting and lifecycle capabilities.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver User Story 1, then User Story 2 so a complete request-and-confirm flow is usable.
3. Add User Story 4 for privacy-safe progress, reminders, settings, and evidence export.
4. Add User Stories 3 and 5 for in-person recording and lifecycle management.
5. Complete audit coverage and cross-cutting registration.
