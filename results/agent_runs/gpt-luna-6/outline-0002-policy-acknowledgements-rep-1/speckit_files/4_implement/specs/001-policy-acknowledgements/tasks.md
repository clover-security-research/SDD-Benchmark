---

description: "Task list for Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/acknowledgements-api.md`

**Tests**: The feature specification defines independent acceptance scenarios but does not explicitly request test-first development or automated test tasks. Use the independent criteria below during implementation review.

**Organization**: Tasks are grouped by user story and ordered by dependency. The plan's project structure is an existing Outline TypeScript monorepo.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Define the shared API vocabulary and validation primitives used by the server and client.

- [X] T001 [P] Add acknowledgement request, round, response-method, audience-source, and report-status enums in `shared/types/Acknowledgement.ts` and export them from `shared/types/index.ts`
- [X] T002 [P] Add shared request and import validation constants in `shared/validations.ts` for the 10,000-member audience and 2,000-row import limits

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist acknowledgement history and establish shared availability and authorization foundations before story implementation.

- [X] T003 Create the request, covered-document, and round tables and Sequelize models in `server/migrations/20261222000000-create-acknowledgement-core.ts`, `server/models/AcknowledgementRequest.ts`, `server/models/AcknowledgementCoveredDocument.ts`, and `server/models/AcknowledgementRound.ts`; implement the lifecycle, default, uniqueness, snapshots, and ordering rules for `AcknowledgementRequest.state`, `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.currentRoundNumber`, `AcknowledgementRequest.rootDocumentId`, `AcknowledgementCoveredDocument.requestId`, `AcknowledgementCoveredDocument.documentId`, `AcknowledgementCoveredDocument.documentTitleSnapshot`, `AcknowledgementCoveredDocument.documentSlugSnapshot`, `AcknowledgementCoveredDocument.position`, `AcknowledgementCoveredDocument.isRoot`, `AcknowledgementCoveredDocument.accessGrantActive`, and `AcknowledgementRound.requestId`/`AcknowledgementRound.number` as defined in `data-model.md`
- [X] T004 Create audience member, source, and source-member tables and Sequelize models in `server/migrations/20261222000001-create-acknowledgement-audience.ts`, `server/models/AcknowledgementAudienceMember.ts`, `server/models/AcknowledgementAudienceSource.ts`, and `server/models/AcknowledgementAudienceSourceMember.ts`; implement deduplication, source-kind/source-ID rules, and eligibility intervals for `AcknowledgementAudienceMember.requestId`/`AcknowledgementAudienceMember.userId`, `AcknowledgementAudienceMember.emailSnapshot`, `AcknowledgementAudienceMember.nameSnapshot`, `AcknowledgementAudienceMember.eligibleFrom`, `AcknowledgementAudienceMember.eligibleUntil`, `AcknowledgementAudienceMember.leftWorkspaceAt`, `AcknowledgementAudienceMember.removedAt`, `AcknowledgementAudienceSource.kind`, `AcknowledgementAudienceSource.sourceId`, `AcknowledgementAudienceSource.requestId`/`AcknowledgementAudienceSource.kind`/`AcknowledgementAudienceSource.sourceId`, and `AcknowledgementAudienceSourceMember.sourceId`/`AcknowledgementAudienceSourceMember.audienceMemberId`/`AcknowledgementAudienceSourceMember.activeFrom`/`AcknowledgementAudienceSourceMember.activeUntil` as defined in `data-model.md`
- [X] T005 Create immutable response storage and Sequelize model in `server/migrations/20261222000002-create-acknowledgement-responses.ts` and `server/models/AcknowledgementResponse.ts`; enforce response uniqueness and implement the response method, conditional typed-name and in-person recorder fields, historical snapshots, metadata handling, and retention rules for `AcknowledgementResponse.roundId`, `AcknowledgementResponse.coveredDocumentId`, `AcknowledgementResponse.audienceMemberId`, `AcknowledgementResponse.method`, `AcknowledgementResponse.typedName`, `AcknowledgementResponse.recorderUserId`, `AcknowledgementResponse.recorderNameSnapshot`, `AcknowledgementResponse.briefingDate`, `AcknowledgementResponse.ipAddress`, `AcknowledgementResponse.browserDetails`, and `AcknowledgementResponse.retentionUntil` as defined in `data-model.md`
- [X] T006 Create credential, reminder-delivery, and evidence-export tables and models in `server/migrations/20261222000003-create-acknowledgement-operations.ts`, `server/models/AcknowledgementLinkCredential.ts`, `server/models/AcknowledgementReminderDelivery.ts`, and `server/models/AcknowledgementEvidenceExport.ts`; enforce hashed unique bearer credentials, per-member/day reminder idempotency, reminder delivery states, queued/running/complete/error export lifecycle, and private storage rules for `AcknowledgementLinkCredential.tokenHash`, `AcknowledgementLinkCredential.revokedAt`, `AcknowledgementReminderDelivery.requestId`/`AcknowledgementReminderDelivery.audienceMemberId`/`AcknowledgementReminderDelivery.scheduledForDate`, `AcknowledgementReminderDelivery.kind`, `AcknowledgementReminderDelivery.deliveryState`, `AcknowledgementEvidenceExport.state`, `AcknowledgementEvidenceExport.requestedAt`, `AcknowledgementEvidenceExport.completedAt`, `AcknowledgementEvidenceExport.expiresAt`, `AcknowledgementEvidenceExport.storageKey`, and `AcknowledgementEvidenceExport.coveredDocumentIds` as defined in `data-model.md`
- [X] T007 Add the workspace acknowledgement preference and Business/Enterprise entitlement with self-hosted bypass and provider staged-availability check in `server/models/Team.ts`, `shared/types/plans.ts`, and `server/policies/acknowledgementFeature.ts`; apply the default and gating behavior specified by `data-model.md`
- [X] T008 Register all acknowledgement models and associations in `server/models/index.ts` and add shared server authorization helpers for request ownership, workspace-admin access, active audience membership, and reader-safe projections in `server/policies/acknowledgement.ts` and `server/presenters/AcknowledgementPresenter.ts`

**Checkpoint**: Database, shared types, feature availability, and authorization foundations are ready for story work.

---

## Phase 3: User Story 1 - Request policy acknowledgement (Priority: P1)

**Goal**: Let an eligible policy editor preview and create a request, reach its selected audience, and grant temporary access to all covered documents.

**Independent Test**: An editor previews and starts a request for a small deduplicated audience on an eligible published policy; verify covered documents, due date, message, audience, and recipient access. Attempts on draft, template, archived, or non-editable documents are rejected without creating a request.

### Implementation for User Story 1

- [X] T009 [US1] Implement transactional audience resolution and request preview/create commands, including nested-document coverage, the 10,000-member all-or-nothing limit, one-open-request enforcement, and a 14-day default due date in `server/commands/acknowledgements/ResolveAudienceCommand.ts`, `server/commands/acknowledgements/PreviewAcknowledgementAudienceCommand.ts`, and `server/commands/acknowledgements/CreateAcknowledgementRequestCommand.ts`
- [X] T010 [US1] Reconcile group join and leave events against open requests, preserving source intervals and prior responses while scheduling initial delivery for newly eligible members in `server/commands/acknowledgements/ReconcileGroupMembershipCommand.ts` and `server/commands/groupsSyncer.ts`
- [X] T011 [US1] Grant and revoke scoped read access to covered documents for currently eligible audience members in `server/policies/document.ts` and `server/commands/acknowledgements/SyncAcknowledgementDocumentAccessCommand.ts`
- [X] T012 [US1] Add Zod schemas, presenters, and authenticated `acknowledgements.audiencePreview` and `acknowledgements.create` RPC actions in `server/routes/api/acknowledgements/schema.ts`, `server/routes/api/acknowledgements/acknowledgements.ts`, and `server/routes/api/acknowledgements/index.ts`
- [X] T013 [US1] Queue initial request email and preference-aware in-app notifications after request commit, with recipient-specific links and policy excerpts, in `server/emails/templates/AcknowledgementRequestEmail.ts`, `server/commands/acknowledgements/QueueAcknowledgementRequestDeliveryCommand.ts`, and `server/queues/tasks/AcknowledgementRequestDeliveryTask.ts`
- [X] T014 [US1] Add typed client request and audience-preview models plus store actions for previewing and creating requests in `app/models/AcknowledgementRequest.ts` and `app/stores/AcknowledgementStore.ts`
- [X] T015 [US1] Add the request dialog with user/group/Everyone selection, nested-document option, live audience count, due date, optional message, and typed-name requirement in `app/scenes/Document/components/AcknowledgementRequestDialog.tsx`
- [X] T016 [US1] Add the workspace-admin setting control and wire it to the server preference action in `app/scenes/Settings/components/AcknowledgementSettings.tsx`, `app/stores/AcknowledgementStore.ts`, and `server/routes/api/acknowledgements/acknowledgements.ts`

**Checkpoint**: An owner can create and notify a valid audience, and recipients can read the covered policy pack while eligible.

---

## Phase 4: User Story 2 - Read and acknowledge a policy (Priority: P1)

**Goal**: Let audience members confirm each covered document in Outline or through an unauthenticated email link, while preserving a single immutable response per person, document, and round.

**Independent Test**: An audience member confirms one document in Outline and another from a fresh email link; verify confirmation details, current revision, method, idempotent retries, typed-name validation, and that an invalid or closed link records nothing.

### Implementation for User Story 2

- [X] T017 [US2] Implement transactional in-app response creation with revision capture, request-state and eligibility checks, typed-name validation, idempotent unique-key handling, and after-commit progress events in `server/commands/acknowledgements/RespondToAcknowledgementCommand.ts`
- [X] T018 [US2] Create per-member high-entropy email credentials, persist only token hashes, and build request/reminder link content without logging bearer values in `server/commands/acknowledgements/CreateAcknowledgementLinkCommand.ts`, `server/emails/templates/AcknowledgementRequestEmail.ts`, and `server/emails/templates/AcknowledgementReminderEmail.ts`
- [X] T019 [US2] Implement public GET and POST confirmation routes that validate token scope, show current policy content, enforce open/outstanding/typed-name rules, and return existing responses on retries in `server/routes/acknowledgements/confirm.ts` and `server/commands/acknowledgements/RespondFromAcknowledgementLinkCommand.ts`
- [X] T020 [US2] Add reader-safe authenticated show/list actions for own response status, aggregate progress, and To confirm entries without exposing other audience identities in `server/routes/api/acknowledgements/acknowledgements.ts` and `server/presenters/AcknowledgementPresenter.ts`
- [X] T021 [P] [US2] Add per-document acknowledgement banner and pack-progress UI with own-status confirmation action in `app/scenes/Document/components/AcknowledgementBanner.tsx` and `app/scenes/Document/components/AcknowledgementProgress.tsx`
- [X] T022 [P] [US2] Add the public bearer-link confirmation page and route registration, including invalid/closed-link explanations and referrer protection in `app/routes/AcknowledgementConfirm.tsx` and `app/routes/index.tsx`
- [X] T023 [US2] Add the authenticated To confirm list and route, showing outstanding requests until completion or closure in `app/scenes/Acknowledgements/ToConfirmList.tsx` and `app/routes/index.tsx`
- [X] T024 [US2] Publish and consume audience/response progress events so open banners, lists, and reports update without polling in `server/commands/acknowledgements/PublishAcknowledgementProgressCommand.ts`, the existing WebSocket event registration under `server/presenters/`, and `app/stores/AcknowledgementStore.ts`

**Checkpoint**: Readers can acknowledge safely through both channels and see only their own details plus aggregate progress.

---

## Phase 5: User Story 4 - Track progress and retain evidence (Priority: P1)

**Goal**: Let owners and admins review current and historic progress, nudge outstanding members, and produce a private evidence ZIP.

**Independent Test**: An owner views a mixed-status request, filters the report, nudges only outstanding members, and downloads an export whose CSV and policy PDF match the selected round and export-time content. Readers see only self-status and aggregate totals.

### Implementation for User Story 4

- [X] T025 [US4] Implement owner/admin report projections with current and earlier-round per-document status, filtering by status/group/method, and departure/overdue calculations in `server/commands/acknowledgements/GetAcknowledgementReportCommand.ts` and `server/presenters/AcknowledgementReportPresenter.ts`
- [X] T026 [US4] Implement reminder scheduling for three days before due date, due date, weekly overdue intervals, owner nudges, preference pauses, daily idempotency, and automatic closure 30 days after due date in `server/queues/tasks/AcknowledgementReminderTask.ts`, `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.ts`, and `server/commands/acknowledgements/QueueAcknowledgementRemindersCommand.ts`
- [X] T027 [US4] Add authorized report and nudge RPC actions with pagination and status/group/method filters in `server/routes/api/acknowledgements/acknowledgements.ts` and `server/routes/api/acknowledgements/schema.ts`
- [X] T028 [US4] Implement asynchronous evidence export generation with round-scoped CSV rows, policy PDFs rendered from current content, private ZIP storage, expiry, and safe failure handling in `server/commands/acknowledgements/CreateAcknowledgementExportCommand.ts` and `server/queues/tasks/AcknowledgementEvidenceExportTask.ts`
- [X] T029 [US4] Add authorized export status/download actions and export-ready owner notification in `server/routes/api/acknowledgements/acknowledgements.ts`, `server/emails/templates/AcknowledgementExportReadyEmail.ts`, and `server/queues/tasks/AcknowledgementEvidenceExportTask.ts`
- [X] T030 [P] [US4] Add owner/admin report view with per-person and per-document status, filters, earlier-round selection, and aggregate totals in `app/scenes/Acknowledgements/AcknowledgementReport.tsx` and `app/scenes/Acknowledgements/AcknowledgementReportFilters.tsx`
- [X] T031 [US4] Add export request, status, and authorized download controls to the report view in `app/scenes/Acknowledgements/AcknowledgementExport.tsx` and `app/stores/AcknowledgementStore.ts`

**Checkpoint**: Owners and admins can inspect authorized evidence and export it; readers remain limited to their own row and aggregate progress.

---

## Phase 6: User Story 3 - Record an in-person briefing (Priority: P2)

**Goal**: Let eligible group managers record a briefing for audience members and import bounded sign-in sheets with row-level skip reasons.

**Independent Test**: A manager of an included group records one eligible member and imports matching, duplicate, unknown, and non-audience addresses; verify recorder/date details, imported count, skipped rows, and rejection of a sheet over 2,000 rows without partial responses.

### Implementation for User Story 3

- [X] T032 [US3] Implement group-manager authorization and transactional in-person response recording for eligible audience members, including Everyone audiences and recorder snapshots, in `server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts` and `server/policies/acknowledgement.ts`
- [X] T033 [US3] Parse and validate sign-in rows before writes, reject imports over 2,000 rows atomically, default omitted briefing dates to today, and return row-numbered skip reasons for duplicate, unknown, non-audience, or already-confirmed addresses in `server/commands/acknowledgements/ImportInPersonAcknowledgementsCommand.ts`
- [X] T034 [US3] Add `acknowledgements.recordInPerson` and `acknowledgements.importInPerson` schemas and RPC actions, enforcing manager scope and request-round-document scope in `server/routes/api/acknowledgements/schema.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`
- [X] T035 [US3] Add manager attendee picker and sign-in sheet import UI with briefing date, progress, and skipped-row feedback in `app/scenes/Acknowledgements/InPersonAcknowledgementDialog.tsx` and `app/scenes/Acknowledgements/SignInSheetImport.tsx`

**Checkpoint**: A group manager can record only for eligible people they manage and can import bounded sheets with clear row outcomes.

---

## Phase 7: User Story 5 - Manage an open request (Priority: P2)

**Goal**: Let request owners/admins update an open request, start a fresh round, close it, or withdraw it only before any response exists.

**Independent Test**: An owner updates audience/message/due date, starts a new round after prior responses, closes one request, and withdraws a separate response-free request; verify new recipients gain access and notification, prior response history remains, and withdrawal is rejected once a response exists.

### Implementation for User Story 5

- [X] T036 [US5] Implement transactional request update and audience-diff commands, enforcing the audience limit and synchronizing eligibility, document access, and notifications in `server/commands/acknowledgements/UpdateAcknowledgementRequestCommand.ts`
- [X] T037 [US5] Implement explicit next-round creation for currently eligible audience members while preserving all earlier-round response rows in `server/commands/acknowledgements/StartAcknowledgementRoundCommand.ts`
- [X] T038 [US5] Implement owner/admin close and response-free withdrawal transitions, revoking access and credentials and rejecting withdrawal whenever any response exists in `server/commands/acknowledgements/CloseAcknowledgementRequestCommand.ts` and `server/commands/acknowledgements/WithdrawAcknowledgementRequestCommand.ts`
- [X] T039 [US5] Add update, start-round, close, and withdraw RPC schemas/actions with server-side owner/admin checks in `server/routes/api/acknowledgements/schema.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`
- [X] T040 [US5] Add request management controls for audience/message/due date changes, starting a new round, closing, and eligible withdrawal in `app/scenes/Acknowledgements/ManageAcknowledgementRequest.tsx` and `app/scenes/Document/components/AcknowledgementRequestDialog.tsx`

**Checkpoint**: Request lifecycle changes preserve evidence and enforce access, audience, and withdrawal rules.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete route integration and verify cross-story requirements against the feature's quickstart.

- [X] T041 [P] Register acknowledgement RPC and public routes in the server route manifests `server/routes/api/index.ts` and `server/routes/index.ts`
- [X] T042 [P] Register acknowledgement scenes and document components in the application route and scene registries `app/routes/index.ts` and `app/scenes/Document/index.ts`
- [X] T043 Review authorization, token redaction, reader-safe presenters, immutable response handling, retention behavior, and preference/entitlement gates across `server/policies/acknowledgement.ts`, `server/routes/acknowledgements/confirm.ts`, and `server/models/AcknowledgementResponse.ts`
- [X] T044 Validate the implemented flows against `specs/001-policy-acknowledgements/quickstart.md` and reconcile any missing behavior in the corresponding server or app files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared types and validation limits can be implemented in parallel.
- **Foundational (Phase 2)**: Depends on Setup. The models, migrations, availability gate, and policy helpers block all stories.
- **User Stories**: Begin after Phase 2. User Story 1 and User Story 2 are the core MVP path. User Story 4 consumes request and response history and should integrate after those core operations exist. User Story 3 and User Story 5 depend on the same foundation and may be implemented independently, with integration against request/response commands.
- **Polish (Phase 8)**: Depends on all selected stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; creates the requests, audiences, access, and initial notifications required by the other stories.
- **User Story 2 (P1)**: Starts after Phase 2 and integrates with requests created in US1; requires US1 request records for end-to-end validation.
- **User Story 4 (P1)**: Starts after Phase 2; report and export operate on US1 requests and US2 responses. The report authorization and presentation work can proceed alongside US1/US2 command work.
- **User Story 3 (P2)**: Starts after Phase 2; adds another response method using the shared response uniqueness and audience rules.
- **User Story 5 (P2)**: Starts after Phase 2; updates and lifecycle transitions operate on US1 request records and must preserve US2 responses.

### Within Each User Story

- Implement server commands and authorization before exposing corresponding route actions.
- Implement the RPC contract before client store integration; client components can be developed in parallel with server work when their contract is stable.
- Preserve transactional and all-or-nothing constraints in audience resolution, response recording, and import processing.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- After Phase 2, UI and API work can proceed in parallel within each story where marked `[P]` and where the referenced contract is stable.
- US3 and US5 can proceed in parallel with US4 after shared persistence is ready; their commands touch separate feature files.
- US1 and US2 can split their client UI tasks from server command and route tasks.

## Parallel Example: User Story 1

```text
Parallel: T014 client models/store and T015 request dialog after the preview/create contract is agreed.
Sequential: T009 audience and create commands → T012 RPC actions → T013 delivery queue.
Sequential: T011 access policy and grant synchronization before validating recipient document access.
```

## Parallel Example: User Story 2

```text
Parallel: T021 acknowledgement banner UI and T022 public confirmation page after response contracts are defined.
Sequential: T017 in-app response command → T020 reader-safe RPC actions → T023 To confirm list integration.
Sequential: T018 link credential and email support → T019 public confirmation routes.
```

## Parallel Example: User Story 3

```text
Parallel: T032 in-person recording command and T033 import command after shared response rules are available.
Sequential: T034 RPC actions after authorization and command behavior → T035 manager UI.
```

## Parallel Example: User Story 4

```text
Parallel: T025 report projection and T028 evidence export generation after request/response persistence is available.
Parallel: T030 report UI can proceed against the report contract while server implementation is underway.
Sequential: T026 reminder tasks → T027 report/nudge RPC actions → T031 export controls after T029 export status/download actions.
```

## Parallel Example: User Story 5

```text
Parallel: T036 request update and T037 start-round commands after shared audience/response primitives are available.
Sequential: T038 close/withdraw behavior → T039 lifecycle RPC actions → T040 management controls.
```

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2.
2. Complete User Story 1 to create an eligible request and establish audience access.
3. Complete User Story 2 so audience members can confirm in-app and by email link.
4. Validate the MVP against the independent criteria for US1 and US2.

### Incremental Delivery

1. Add User Story 4 for reports, reminders, and retained evidence using the request/response records.
2. Add User Story 3 for in-person recording and bounded sheet imports.
3. Add User Story 5 for edits, repeat rounds, closure, and withdrawal.
4. Complete Phase 8 cross-cutting review and quickstart validation.

### Suggested MVP Scope

User Stories 1 and 2 form the smallest useful delivery: owners can request acknowledgement, recipients receive temporary policy access, and recipients can confirm with durable response evidence. US4 is the next priority for operational reporting and audit exports.
