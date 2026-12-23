---

description: "Task list for the Policy Acknowledgements feature"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/acknowledgements-api.md

**Tests**: No test tasks are included because the specification does not explicitly request TDD or implementation test tasks. Use the independent test criteria below and the validation scenarios in `specs/001-policy-acknowledgements/quickstart.md` during implementation review.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because the tasks touch different files and have no incomplete dependencies.
- **[Story]**: User story represented by the task; setup, foundational, and polish tasks have no story label.
- Every task names the implementation file or files.

## Phase 1: Setup (Shared Types and Feature Entitlement)

**Purpose**: Add shared feature vocabulary and the workspace preference/plan feature identifiers used by server and client work.

- [ ] T001 [P] Define acknowledgement request, round, audience, response, and export shared types in `shared/types/acknowledgement.ts`.
- [ ] T002 [P] Add the acknowledgement plan entitlement and default-enabled workspace preference types in `shared/types/plans.ts` and `shared/types/team.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable storage, model registration, common authorization, entitlement checks, and audit recording before story implementation.

- [ ] T003 Create the acknowledgement tables, foreign keys, deletion-safe snapshots, uniqueness constraints, and indexes in `server/migrations/YYYYMMDDHHMMSS-create-acknowledgements.ts`; implement the canonical nullable, enum, conditional, and uniqueness definitions from `data-model.md` for `AcknowledgementRequest.ownerUserId`, `AcknowledgementRequest.primaryDocumentId`, `AcknowledgementRequest.status`, `AcknowledgementAudienceSource.kind`, `AcknowledgementAudienceSource.userId`, `AcknowledgementAudienceSource.groupId`, `AcknowledgementCoveredDocument.documentId`, `AcknowledgementCoveredDocument.isPrimary`, `AcknowledgementAudienceMember.userId`, `AcknowledgementAudienceMember.leftAt`, `AcknowledgementAudienceMemberSource.audienceMemberId`, `AcknowledgementAudienceMemberSource.sourceId`, `AcknowledgementRound.number`, `AcknowledgementRoundRecipient.removedAt`, `AcknowledgementRoundRecipient.emailTokenHash`, `AcknowledgementRoundRecipient.emailTokenRevokedAt`, `AcknowledgementResponse.userId`, `AcknowledgementResponse.method`, `AcknowledgementResponse.typedName`, `AcknowledgementResponse.recorderUserId`, `AcknowledgementResponse.briefingDate`, `AcknowledgementResponse.policyRevisionId`, `AcknowledgementResponse.ipAddress`, `AcknowledgementResponse.userAgent`, `AcknowledgementReminderDelivery.kind`, `AcknowledgementReminderDelivery.scheduledFor`, `AcknowledgementAuditEvent.roundId`, `AcknowledgementAuditEvent.actorUserId`, `AcknowledgementAuditEvent.metadata`, `AcknowledgementExport.roundId`, `AcknowledgementExport.requestedByUserId`, `AcknowledgementExport.status`, `AcknowledgementExport.storageKey`, `AcknowledgementExport.expiresAt`, and `AcknowledgementExport.failureCode`; enforce the documented compound keys for covered documents, audience members/sources, rounds, recipients, responses, and reminder deliveries.
- [ ] T004 [P] Implement Sequelize models and associations for requests, sources, covered documents, audience members, member sources, rounds, round recipients, responses, reminder deliveries, audit events, and exports in `server/models/AcknowledgementRequest.ts`, `server/models/AcknowledgementAudienceSource.ts`, `server/models/AcknowledgementCoveredDocument.ts`, `server/models/AcknowledgementAudienceMember.ts`, `server/models/AcknowledgementAudienceMemberSource.ts`, `server/models/AcknowledgementRound.ts`, `server/models/AcknowledgementRoundRecipient.ts`, `server/models/AcknowledgementResponse.ts`, `server/models/AcknowledgementReminderDelivery.ts`, `server/models/AcknowledgementAuditEvent.ts`, `server/models/AcknowledgementExport.ts`, and `server/models/index.ts`; follow the entity fields and rules in `data-model.md` for `AcknowledgementRequest.status`, `AcknowledgementAudienceSource.kind`, `AcknowledgementResponse.method`, `AcknowledgementReminderDelivery.kind`, `AcknowledgementAuditEvent.action`, and `AcknowledgementExport.status`.
- [ ] T005 Implement shared request ownership, administrator, audience-reader, and group-manager authorization policies in `server/policies/acknowledgement.ts` and authorization lookup helpers in `server/models/helpers/AcknowledgementHelper.ts`.
- [ ] T006 Add the server-side cloud entitlement, self-hosted bypass, and disabled-workspace checks in `server/policies/utils.ts`, `server/models/Team.ts`, and `server/commands/acknowledgementSettings.ts`; retain existing records and authorized report/export access when disabled.
- [ ] T007 Add a durable acknowledgement audit command and safe event metadata mapping in `server/commands/acknowledgementAuditCreator.ts` and `shared/types/events.ts`; omit bearer tokens, typed names, IP addresses, and response payloads from generic event metadata.

**Checkpoint**: Shared types, persistence, and server authorization foundations are available to every story.

---

## Phase 3: User Story 1 - Request acknowledgement (Priority: P1) 🎯 MVP

**Goal**: Let an authorized policy editor configure a unique audience, create an open request for a published policy and optional nested documents, grant request-scoped read access, and notify recipients.

**Independent Test**: Create a request for overlapping user/group/Everyone sources and verify the unique count, open request, covered documents, request-scoped reading, and notifications; attempts on invalid documents, oversized audiences, or documents already covered by another open request leave no new request.

### Implementation for User Story 1

- [ ] T008 [P] [US1] Implement deduplicated user/group/Everyone resolution, freeze Everyone to active workspace users at creation, keep group sources live, select nested published documents, and enforce the 10,000-person cap in `server/models/helpers/AcknowledgementAudienceResolver.ts` using `data-model.md` definitions for `AcknowledgementAudienceSource.kind` and `AcknowledgementAudienceMember.userId`.
- [ ] T009 [US1] Implement transactional audience preview and request creation commands, default due date to 14 days, deterministic document locking, open-request overlap validation, snapshots, first-round recipients, and post-commit scheduling in `server/commands/acknowledgementAudiencePreviewer.ts` and `server/commands/acknowledgementCreator.ts`; persist fields and state rules from `data-model.md` for `AcknowledgementRequest.status`, `AcknowledgementCoveredDocument.isPrimary`, and `AcknowledgementRound.number`.
- [ ] T010 [US1] Add Zod schemas, authenticated audience/create operations, canonical document ID resolution, and privacy-safe presenters in `server/routes/api/acknowledgements/acknowledgements.ts` and `server/presenters/AcknowledgementPresenter.ts` according to `contracts/acknowledgements-api.md`.
- [ ] T011 [US1] Extend document authorization and load paths to grant active request-scoped read access to covered documents without creating ordinary memberships in `server/policies/document.ts` and `server/models/Document.ts`.
- [ ] T012 [US1] Implement initial request email and in-app notification delivery with recipient preferences and post-commit queueing in `server/queues/tasks/AcknowledgementRequestNotificationTask.ts`, `server/emails/templates/acknowledgementRequest/`, and `server/models/Notification.ts`.
- [ ] T013 [US1] Reconcile newly added and removed group members against open request audiences and current rounds in `server/commands/acknowledgementAudienceReconciler.ts`, `server/models/GroupUser.ts`, and `server/queues/tasks/AcknowledgementAudienceReconciliationTask.ts`; add and notify new members and retain confirmed leavers.
- [ ] T014 [US1] Add the document action entry and request configuration flow for audience sources, nested coverage, due date, message, typed-name requirement, and audience preview in `app/menus/DocumentMenu.tsx` and `app/scenes/Document/components/AcknowledgementRequestDialog.tsx`.
- [ ] T015 [US1] Add client request models and store actions for audience preview and request creation in `app/models/AcknowledgementRequest.ts` and `app/stores/AcknowledgementsStore.ts`.
- [ ] T016 [US1] Show the open request and aggregate audience count on covered documents in `app/scenes/Document/components/AcknowledgementNotice.tsx`.

**Checkpoint**: Request owners can create an independently verifiable request and recipients can read covered policy documents.

---

## Phase 4: User Story 2 - Confirm a policy (Priority: P1)

**Goal**: Allow audience members to record an immutable per-document confirmation in Outline or by an explicit signed-out email-link submission, with typed-name enforcement and private individual status.

**Independent Test**: Confirm one covered document in Outline and another from a signed-out email link; verify required typed name, immutable/idempotent response, policy version and device evidence, own status, and no response mutation on email-link GET or repeat submission.

### Implementation for User Story 2

- [ ] T017 [US2] Implement transactional app response recording with current-round, current-recipient, covered-document, typed-name, and uniqueness checks in `server/commands/acknowledgementResponder.ts`; persist immutable `AcknowledgementResponse.method`, `AcknowledgementResponse.typedName`, `AcknowledgementResponse.policyRevisionId`, and `AcknowledgementResponse.policyContentHash` fields as defined in `data-model.md`.
- [ ] T018 [US2] Issue cryptographically random per-recipient email tokens and persist only token hashes in `server/commands/acknowledgementEmailTokenIssuer.ts` and `server/models/AcknowledgementRoundRecipient.ts`, following `data-model.md` fields `AcknowledgementRoundRecipient.emailTokenHash`, `AcknowledgementRoundRecipient.emailTokenIssuedAt`, and `AcknowledgementRoundRecipient.emailTokenRevokedAt`.
- [ ] T019 [US2] Implement rate-limited, no-session email info and explicit confirmation operations with read-only GET behavior, no-referrer responses, constant-time token checks, primary-document-only confirmation, and privacy-safe errors in `server/routes/api/acknowledgements/email.ts`.
- [ ] T020 [US2] Add the signed-out acknowledgement email page that displays policy and request details, requires typed name when configured, and submits only on explicit confirmation in `app/scenes/Acknowledgements/EmailConfirmation.tsx`.
- [ ] T021 [US2] Add in-app confirmation controls, own-response status, and per-document pack progress UI in `app/scenes/Document/components/AcknowledgementConfirmation.tsx` and `app/scenes/Document/components/AcknowledgementNotice.tsx`.
- [ ] T022 [US2] Add a paginated To confirm list limited to the current user's outstanding covered documents in `app/scenes/Acknowledgements/ToConfirm.tsx` and `app/stores/AcknowledgementsStore.ts`.

**Checkpoint**: Each recipient can confirm independently per covered document through the supported app and email flows.

---

## Phase 5: User Story 4 - Track progress and provide evidence (Priority: P1)

**Goal**: Provide privacy-safe aggregate progress to readers and detailed filtered reports, nudges, reminders, and downloadable evidence exports to owners and administrators.

**Independent Test**: A reader sees only aggregate progress and their own status; an owner/admin sees paginated current and earlier round details with filters, can nudge only outstanding users, and receives a ZIP export with CSV evidence and the export-time policy PDF.

### Implementation for User Story 4

- [ ] T023 [US4] Implement per-document and policy-pack progress calculations, left-user handling, and role-filtered report presenters in `server/presenters/AcknowledgementProgressPresenter.ts` and `server/presenters/AcknowledgementReportPresenter.ts`.
- [ ] T024 [US4] Add authenticated info, list, and paginated report operations with status/group/method filters and owner/admin privacy enforcement in `server/routes/api/acknowledgements/report.ts` and `server/routes/api/acknowledgements/info.ts`.
- [ ] T025 [US4] Add owner report UI with current-round prominence, earlier-round history, per-document progress, audience status, response evidence, and report filters in `app/scenes/Acknowledgements/Report.tsx` and `app/scenes/Acknowledgements/components/AcknowledgementReportTable.tsx`.
- [ ] T026 [US4] Implement scheduled reminder eligibility, due-date/weekly scheduling, per-person/day idempotency, notification preference checks, and send-time request/round/recipient revalidation in `server/queues/tasks/AcknowledgementReminderTask.ts` and `server/models/AcknowledgementReminderDelivery.ts`; use `data-model.md` fields `AcknowledgementReminderDelivery.kind` and `AcknowledgementReminderDelivery.scheduledFor`.
- [ ] T027 [US4] Implement owner nudge scheduling for outstanding current-round recipients only in `server/commands/acknowledgementNudger.ts` and `server/routes/api/acknowledgements/nudge.ts`.
- [ ] T028 [US4] Implement asynchronous export request creation, authorization, selected-round/all-round validation, and pending operation persistence in `server/commands/acknowledgementExportCreator.ts` and `server/routes/api/acknowledgements/export.ts`; follow `data-model.md` fields `AcknowledgementExport.roundId`, `AcknowledgementExport.status`, and `AcknowledgementExport.storageKey`.
- [ ] T029 [US4] Generate the acknowledgement CSV and export-time policy PDF, package them into a ZIP using private storage, and persist success or failure in `server/queues/tasks/AcknowledgementEvidenceExportTask.ts`.
- [ ] T030 [US4] Add authorized export status and download operations with short-lived download access in `server/routes/api/acknowledgements/exportInfo.ts` and `server/policies/acknowledgement.ts`.
- [ ] T031 [US4] Notify the export requester after completion and expose export state in the owner report UI in `server/emails/templates/acknowledgementExportReady/` and `app/scenes/Acknowledgements/Report.tsx`.
- [ ] T032 [US4] Register periodic reminder and export queue tasks using the server's existing task registry in `server/queues/tasks/index.ts`.

**Checkpoint**: Readers receive only their allowed progress view and owners/admins can audit and export request evidence.

---

## Phase 6: User Story 3 - Record in-person briefings (Priority: P2)

**Goal**: Let an eligible group manager record a briefing response for an audience member or import a bounded sign-in sheet while preserving response attribution.

**Independent Test**: An eligible manager records one briefing response and imports a sheet containing duplicate, malformed, unknown, and ineligible rows; only eligible members receive one immutable response with recorder and briefing date, and an ineligible manager cannot record responses.

### Implementation for User Story 3

- [ ] T033 [US3] Implement manager eligibility checks for included groups and Everyone audiences in `server/models/helpers/AcknowledgementManagerEligibility.ts` using `AcknowledgementAudienceMemberSource` provenance and the authorization policy.
- [ ] T034 [US3] Implement transactional in-person response recording with recorder identity, default briefing date, and idempotent existing-response behavior in `server/commands/acknowledgementInPersonResponder.ts`; populate `AcknowledgementResponse.method`, `AcknowledgementResponse.recorderUserId`, `AcknowledgementResponse.recorderNameSnapshot`, and `AcknowledgementResponse.briefingDate` per `data-model.md`.
- [ ] T035 [US3] Add the authenticated `recordInPerson` operation and request validation in `server/routes/api/acknowledgements/recordInPerson.ts`.
- [ ] T036 [US3] Implement bounded sign-in sheet parsing and row results for malformed, duplicate, unknown, outside-audience, and already-confirmed users in `server/commands/acknowledgementSignInSheetImporter.ts`; reject more than 2,000 rows before writes.
- [ ] T037 [US3] Add the authenticated sign-in sheet import API operation and enforce request-size and row-count limits in `server/routes/api/acknowledgements/importSignInSheet.ts`.
- [ ] T038 [US3] Add manager attendee selection, briefing date entry, sign-in sheet upload, and per-row import results in `app/scenes/Acknowledgements/InPersonResponseDialog.tsx`.

**Checkpoint**: Eligible managers can record one response per member/document/round and inspect import outcomes.

---

## Phase 7: User Story 5 - Manage requests and policy changes (Priority: P2)

**Goal**: Let owners and administrators update open requests, start new rounds, close or withdraw requests under the defined rules, and keep the workspace feature setting manageable.

**Independent Test**: Update an open request and its group audience, re-ask and verify prior responses remain in history, close and verify responses stop, withdraw a response-free request, reject withdrawal after a response, and verify disabled workspaces stop banners/delivery while retaining authorized history.

### Implementation for User Story 5

- [ ] T039 [US5] Implement transactional request update and audience synchronization for audience, due date, and message changes in `server/commands/acknowledgementUpdater.ts` and `server/routes/api/acknowledgements/update.ts`.
- [ ] T040 [US5] Implement re-ask as a new current round with a full current-audience snapshot and unchanged historical responses in `server/commands/acknowledgementReasker.ts` and `server/routes/api/acknowledgements/reask.ts`; increment `AcknowledgementRound.number` according to `data-model.md`.
- [ ] T041 [US5] Implement owner/admin close and response-free withdrawal commands and API operations with transaction locking and audit events in `server/commands/acknowledgementCloser.ts`, `server/commands/acknowledgementWithdrawer.ts`, and `server/routes/api/acknowledgements/lifecycle.ts`.
- [ ] T042 [US5] Implement automatic closure 30 days after due date with send-time feature checks and preservation of report/export access in `server/queues/tasks/AcknowledgementClosureTask.ts`.
- [ ] T043 [US5] Add request update, re-ask, close, and withdraw controls with response-aware withdrawal availability in `app/scenes/Acknowledgements/RequestManagement.tsx` and `app/scenes/Acknowledgements/Report.tsx`.
- [ ] T044 [US5] Add the administrator workspace preference control for enabling/disabling policy acknowledgements in `app/scenes/Settings/Preferences.tsx` and persist it through the existing team settings client model in `app/models/Team.ts`.
- [ ] T045 [US5] Recheck workspace setting and plan entitlement at every workflow-state mutation and queue send boundary in `server/commands/acknowledgementSettings.ts`, `server/queues/tasks/AcknowledgementRequestNotificationTask.ts`, and `server/queues/tasks/AcknowledgementReminderTask.ts`.

**Checkpoint**: Owners can manage request lifecycle and administrators can disable new workflow activity without losing retained evidence.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete retention and integration details spanning all stories.

- [ ] T046 Preserve seven-year request/response evidence and deletion-safe identity/document snapshots through user and document deletion flows in `server/models/User.ts`, `server/models/Document.ts`, and the acknowledgement migration foreign-key definitions.
- [ ] T047 Verify all acknowledgement API operations, client paths, queue task registration, and feature entitlement wiring match `specs/001-policy-acknowledgements/contracts/acknowledgements-api.md` and `specs/001-policy-acknowledgements/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 can start immediately and can run in parallel.
- **Foundational (Phase 2)**: Depends on Phase 1. T003 must precede T004; T005-T007 depend on the shared types and model schema and block story operations that use them.
- **User Stories (Phase 3+)**: Depend on the foundational phase. User Stories 1 and 2 are P1 and share the request/response foundation; User Story 2 requires an existing request from User Story 1. User Story 3 requires active request audiences and response uniqueness from User Story 1. User Story 4 requires request and response records from User Stories 1-3. User Story 5 manages records created by User Story 1 and rounds/responses from User Story 2.
- **Polish (Phase 8)**: Depends on all desired user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; foundational request storage and access authorization are prerequisites. Delivers the MVP workflow.
- **User Story 2 (P1)**: Starts after Phase 2, but usable end-to-end once User Story 1 can create requests and audiences.
- **User Story 3 (P2)**: Starts after Phase 2 and requires active audiences from User Story 1.
- **User Story 4 (P1)**: Starts after Phase 2; report and export depend on request and response data from User Stories 1 and 2, with in-person evidence from User Story 3 included when available.
- **User Story 5 (P2)**: Starts after Phase 2 and requires requests from User Story 1; re-ask behavior also uses response history from User Story 2.

### Parallel Opportunities

- T001 and T002 are independent shared-type edits.
- After T003, model files in T004 can be developed concurrently with independent policy/helper work in T005 and audit command work in T007, provided model interfaces are agreed.
- In User Story 1, audience resolution (T008) and request UI composition (T014) can be developed independently after shared types; API/client integration follows the command contract.
- In User Story 2, the app response command (T017) and email token/page flow (T018-T020) can proceed in parallel after request and response models exist.
- In User Story 3, import parsing (T036) and manager response recording (T034) are separate command files after eligibility rules (T033).
- In User Story 4, report presenters/routes/UI (T023-T025), reminders (T026), and export generation (T028-T031) use separate files and can proceed in parallel after their request/response data contracts are stable.
- In User Story 5, request update/re-ask/lifecycle commands (T039-T042) and settings UI (T044) touch separate areas after foundational entitlement and request models exist.

---

## Parallel Example: User Story 1

```text
After shared types and schema are ready:
Task: T008 Resolve/deduplicate audiences in server/models/helpers/AcknowledgementAudienceResolver.ts
Task: T014 Build request configuration in app/scenes/Document/components/AcknowledgementRequestDialog.tsx

After the request command contract is agreed:
Task: T012 Add initial request notifications in server/queues/tasks/AcknowledgementRequestNotificationTask.ts
Task: T016 Display request count in app/scenes/Document/components/AcknowledgementNotice.tsx
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational storage, authorization, and audit support.
3. Complete Phase 3: User Story 1 request creation, audience preview, and covered-document access.
4. Validate the User Story 1 independent test and the request setup section in `quickstart.md`.
5. Add User Story 2 to complete the core attestation loop, then proceed by priority and dependency.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Deliver User Story 1 as the request-creation MVP.
3. Deliver User Story 2 to collect app and email confirmations.
4. Add User Story 4 reporting and evidence, then User Story 3 in-person collection and User Story 5 lifecycle management.
5. Complete cross-cutting retention and quickstart validation.

### Notes

- `[P]` tasks touch different files and have no unfinished dependencies.
- User story labels map directly to `spec.md` stories.
- Every story phase has an independent test criterion; test task creation remains optional under the specification.
- All field constraints and lifecycle invariants cited by implementation tasks use `data-model.md` as their canonical source.
