# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: The spec does not request TDD. The plan (research R16) and `AGENTS.md` require colocated Vitest specs for policies, commands, the cron task, the link resolver, CSV import, the audience resolver and the immutability trigger. Test tasks below follow R16 and sit after the implementation they cover, in the same phase. They are not gated on failing first.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US10). Setup, Foundational and Polish tasks have no story label.
- Field citations use `data-model.md` as the canonical definition. Each cited field is named by its table section and column, for example `acknowledgement_requests.message`.

## Path Conventions

Monorepo layout from plan.md: `server/` (Koa API, commands, models, policies, queues), `app/` (React SPA with MobX), `shared/` (types and helpers). Paths below are exact per plan.md "Source Code".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toolchain and migration scaffolding.

- [ ] T001 Run `yarn install` at the repository root so dependencies (including `@fast-csv/parse`, `zod`, `styled-components`) are available
- [ ] T002 Scaffold the migration with `yarn sequelize migration:create --name=add-acknowledgement-requests` to create `server/migrations/<timestamp>-add-acknowledgement-requests.js`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared types, schema, models, policy file, route folder and client store skeleton that every user story depends on. No user story work begins until this phase is complete.

**Checkpoint**: Schema migrated, models registered, policy abilities defined, route folder mounted, client store available.

### Shared types and plan gating

- [ ] T003 [P] Create shared enums (request state, closed reason, confirmation method, audience status, addedVia, reminder kind) in `shared/types/acknowledgements.ts`. Enum values follow `acknowledgement_requests.state`, `acknowledgement_requests.closedReason`, `acknowledgements.method`, `acknowledgement_audience_members.addedVia` and `acknowledgement_reminders.kind` in `data-model.md`. Status values are Confirmed, Outstanding, Overdue and Left the workspace (spec FR-023).
- [ ] T004 [P] Add `PlanFeature.PolicyAcknowledgements` to `shared/types/plans.ts` and map it to Business and Enterprise in `shared/utils/PlanHelper.ts` (research R3, FR-039)
- [ ] T005 [P] Add `TeamPreference.PolicyAcknowledgements` (boolean, default on) to `shared/types/team.ts` (research R4, FR-040)
- [ ] T006 [P] Add `NotificationEventType.AcknowledgementRequest` and its default in `shared/types/notifications.ts` (FR-032)
- [ ] T007 [P] Add `FileOperationFormat.AcknowledgementEvidence` to `shared/types/fileOperations.ts` (research R10)

### Schema

- [ ] T008 Create the reversible migration in `server/migrations/<timestamp>-add-acknowledgement-requests.js` for the six tables, enum types, unique constraints, the partial unique index `acknowledgement_requests_document_open_unique` and the other indexes in `data-model.md`. Implements these constrained fields: `acknowledgement_requests.teamId`, `acknowledgement_requests.documentId`, `acknowledgement_requests.createdById`, `acknowledgement_requests.message`, `acknowledgement_requests.requireTypedName`, `acknowledgement_requests.coversNestedDocuments`, `acknowledgement_requests.state`, `acknowledgement_requests.currentRound`, `acknowledgement_requests.dueAt`, `acknowledgement_requests.closedAt`, `acknowledgement_requests.closedReason`, `acknowledgement_requests.withdrawnAt`, `acknowledgement_request_documents.requestId`, `acknowledgement_request_documents.documentId`, `acknowledgement_rounds.requestId`, `acknowledgement_rounds.number`, `acknowledgement_rounds.startedById`, `acknowledgement_audience_members.requestId`, `acknowledgement_audience_members.userId`, `acknowledgement_audience_members.addedVia`, `acknowledgement_audience_members.sourceGroupId`, `acknowledgement_audience_members.removedAt`, `acknowledgement_audience_members.linkTokenHash`, `acknowledgement_audience_members.nameSnapshot`, `acknowledgement_audience_members.emailSnapshot`, `acknowledgements.teamId`, `acknowledgements.requestId`, `acknowledgements.roundId`, `acknowledgements.userId`, `acknowledgements.documentId`, `acknowledgements.documentRevisionId`, `acknowledgements.documentTitleSnapshot`, `acknowledgements.method`, `acknowledgements.confirmedAt`, `acknowledgements.afterDueAt`, `acknowledgements.typedName`, `acknowledgements.nameSnapshot`, `acknowledgements.emailSnapshot`, `acknowledgements.ip`, `acknowledgements.userAgent`, `acknowledgements.recordedById`, `acknowledgements.recordedByNameSnapshot`, `acknowledgements.briefingDate`, `acknowledgement_reminders.requestId`, `acknowledgement_reminders.userId`, `acknowledgement_reminders.sentOn`, `acknowledgement_reminders.kind`
- [ ] T009 [P] Create the `AcknowledgementRequest` model in `server/models/AcknowledgementRequest.ts`, citing `acknowledgement_requests.teamId`, `acknowledgement_requests.documentId`, `acknowledgement_requests.createdById`, `acknowledgement_requests.message`, `acknowledgement_requests.requireTypedName`, `acknowledgement_requests.coversNestedDocuments`, `acknowledgement_requests.state`, `acknowledgement_requests.currentRound`, `acknowledgement_requests.dueAt`, `acknowledgement_requests.closedAt`, `acknowledgement_requests.closedReason` and `acknowledgement_requests.withdrawnAt`
- [ ] T010 [P] Create the `AcknowledgementRequestDocument` model in `server/models/AcknowledgementRequestDocument.ts`, citing `acknowledgement_request_documents.requestId` and `acknowledgement_request_documents.documentId`
- [ ] T011 [P] Create the `AcknowledgementRound` model in `server/models/AcknowledgementRound.ts`, citing `acknowledgement_rounds.requestId`, `acknowledgement_rounds.number` and `acknowledgement_rounds.startedById`
- [ ] T012 [P] Create the `AcknowledgementAudienceMember` model in `server/models/AcknowledgementAudienceMember.ts`, citing `acknowledgement_audience_members.requestId`, `acknowledgement_audience_members.userId`, `acknowledgement_audience_members.addedVia`, `acknowledgement_audience_members.sourceGroupId`, `acknowledgement_audience_members.removedAt`, `acknowledgement_audience_members.linkTokenHash`, `acknowledgement_audience_members.nameSnapshot` and `acknowledgement_audience_members.emailSnapshot`
- [ ] T013 [P] Create the `Acknowledgement` model in `server/models/Acknowledgement.ts` with create and read methods only, and no update or destroy method (FR-033). Cites every `acknowledgements.*` field listed in T008.
- [ ] T014 [P] Create the `AcknowledgementReminder` model in `server/models/AcknowledgementReminder.ts`, citing `acknowledgement_reminders.requestId`, `acknowledgement_reminders.userId`, `acknowledgement_reminders.sentOn` and `acknowledgement_reminders.kind`
- [ ] T015 Register the six new models and their associations in `server/models/index.ts` (after T009 to T014)
- [ ] T016 Create the immutability test in `server/models/Acknowledgement.test.ts`. It asserts that the model and raw SQL `UPDATE` and `DELETE` on `acknowledgements` both raise, and that the row is unchanged after reload (FR-033, SC-005)

### Policy and events

- [ ] T017 Create the cancan policy file `server/policies/acknowledgementRequest.ts` with one ability per action: `createAcknowledgementRequest`, `readAcknowledgementRequest`, `updateAcknowledgementRequest`, `askAcknowledgementRequestAgain`, `closeAcknowledgementRequest`, `withdrawAcknowledgementRequest`, `confirmAcknowledgement`, `recordAcknowledgementInPerson`, `readAcknowledgementReport` and `exportAcknowledgementEvidence`. Use `teamHasEntitlement(team, PlanFeature.PolicyAcknowledgements)` with `isCloudHosted()` from `server/policies/utils.ts`, so self-hosted installs are allowed (R3). Require the document's `update` ability for owner actions, eligibility from FR-001 and FR-037 (published, not archived, not deleted, not a template, not a draft), and the `TeamPreference.PolicyAcknowledgements` check for banners and confirmation (R4)
- [ ] T018 Register the new policy file in `server/policies/index.ts`
- [ ] T019 Create the policy spec `server/policies/acknowledgementRequest.test.ts`. It covers cloud plan allowed and denied, self-hosted allowed, draft and template refusal, viewer refusal, guest in audience allowed to confirm but not manage (FR-036), admin access, preference off, and report refusal for non-owners (SC-008)
- [ ] T020 Add the acknowledgement audit event names to the event unions in `server/types.ts`: `acknowledgement_requests.create`, `.update`, `.ask_again`, `.nudge`, `.close`, `.withdraw`, `.export`, `acknowledgements.create` and `acknowledgements.record_in_person` (contract "Audit events", FR-034)

### Shared helpers and route skeleton

- [ ] T021 Create `server/commands/acknowledgementLinkResolver.ts` with exported helpers `createLinkToken` (256-bit token from `crypto.randomBytes`) and `hashLinkToken` (SHA-256 hex, 64 characters, matching `acknowledgement_audience_members.linkTokenHash`). Include JSDoc on each export (research R6)
- [ ] T022 Create the route folder `server/routes/api/acknowledgementRequests/` with `index.ts` (router export) and `schema.ts` (zod schemas for the audience shape, create, update, ids, confirm, record, report filters and pagination capped at 100 rows, and sign-in sheet options). Mount the router in `server/routes/api/index.ts`
- [ ] T023 [P] Create the MobX model `app/models/AcknowledgementRequest.ts` for the request summary, progress and current user status
- [ ] T024 Create the store `app/stores/AcknowledgementRequestsStore.ts` using `KeyedCoalescedFetch` keyed by document ID, and register it in the root store the way other stores are registered (AGENTS.md MobX rules)

---

## Phase 3: User Story 1 - Policy owner starts an acknowledgement request (Priority: P1) 🎯 MVP

**Goal**: A user with edit access to a published document starts a request for a chosen audience, sets a due date and optional message, sees the live audience count, and each audience member receives one first email.

**Independent Test**: Sign in as a non-admin with edit access to a published document. Start a request for one group with a due date and message. Verify the request exists with round 1, each group member has an outstanding audience row, and each receives exactly one first email. Verify draft, template and viewer attempts are refused.

### Tests for User Story 1

- [ ] T025 [P] [US1] Create `server/commands/acknowledgementAudienceResolver.test.ts` covering distinct counting across overlapping groups and individual selections (acceptance 1.2), the 10,000 cap refused before any write (FR-041), and suspended or deleted users excluded from sending
- [ ] T026 [P] [US1] Create `server/commands/acknowledgementRequestStarter.test.ts` covering start success, no-audience refusal (acceptance 1.3), draft and template refusal (FR-037), default due date of 14 days (acceptance 1.4), and the 409 on an existing open request for the same document (FR-004)
- [ ] T027 [P] [US1] Create `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` cases for `acknowledgementRequests.create` and `acknowledgementRequests.audienceCount` (400 without audience, 403 for viewers, slug input resolves to the canonical UUID in the response and persisted foreign keys)
- [ ] T028 [P] [US1] Create `server/emails/templates/AcknowledgementRequestEmail.test.tsx` asserting the first email contains the message, due date, 600-character excerpt, "Open policy" and "Acknowledge" actions, and that the mailer is called for a recipient with email notifications turned off (FR-031)

### Implementation for User Story 1

- [ ] T029 [P] [US1] Implement `server/commands/acknowledgementAudienceResolver.ts`: expand `userIds`, `groupIds` and `everyone` into a deduplicated set of active users, record `addedVia` and `sourceGroupId` with the first matching selection (`acknowledgement_audience_members.addedVia`, `acknowledgement_audience_members.sourceGroupId`), return the distinct count for `acknowledgementRequests.audienceCount`, and enforce the 10,000 cap before any write (`acknowledgement_audience_members.removedAt` for active rows only)
- [ ] T030 [US1] Implement `server/commands/acknowledgementRequestStarter.ts` `start` in one transaction: lock the root document row `FOR UPDATE`, reject if an open request exists (409 naming the document), create the request (`acknowledgement_requests.message`, `acknowledgement_requests.requireTypedName`, `acknowledgement_requests.dueAt`, default 14 days at end of day in UTC per research R8), create round 1 (`acknowledgement_rounds.number`, `acknowledgement_rounds.startedById`), create audience rows with a token hash from `hashLinkToken` (`acknowledgement_audience_members.linkTokenHash`) and name and email snapshots, and write the audit event
- [ ] T031 [US1] Extend `server/commands/acknowledgementRequestStarter.ts` `start` to grant each audience member `UserMembership` read access to the root document, the same way `documents.add_user` does in `server/routes/api/documents/documents.ts` (FR-006, research R5)
- [ ] T032 [US1] Create `server/queues/tasks/AcknowledgementFirstEmailsTask.ts` to fan out first emails in batches to outstanding audience members. Schedule it from `afterCommit` with non-fatal scheduling so a queue failure does not fail the committed request (AGENTS.md, research R14). Register it in `server/queues/tasks/index.ts`
- [ ] T033 [US1] Create `server/emails/templates/AcknowledgementRequestEmail.tsx` with a `kind` prop (`first`, `reminder`, `nudge`). Implement the `first` body: owner message, due date, first 600 characters of plain-text policy, "Open policy" action to the document, and "Acknowledge" action to `/acknowledge/<token>`. Category Notification. Do not consult user notification settings in `beforeSend` (FR-031, research R14)
- [ ] T034 [US1] Create the in-app notification processor for `NotificationEventType.AcknowledgementRequest` in the notifications queue, honouring user in-app and chat settings (FR-032). Register it with the existing notification processors
- [ ] T035 [US1] Create the presenter `server/presenters/acknowledgementRequest.ts` for the request summary, `audienceCount` and `progress` (`{ confirmed, total }`). Do not expose `linkTokenHash` or the raw token (contract "Shared behaviour")
- [ ] T036 [US1] Implement `acknowledgementRequests.create` and `acknowledgementRequests.audienceCount` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` as thin handlers with `validate(schema)`, `auth()` and `transaction`. Resolve `documentId` with `documentLoader` before the policy check and use the loaded `id` for all later writes (AGENTS.md slug rule)
- [ ] T037 [P] [US1] Create the dialog `app/components/AcknowledgementRequestDialog/AcknowledgementRequestDialog.tsx` (with styles beside it) for audience selection (people, groups, everyone), a debounced live count from `audienceCount`, due date defaulting to 14 days, optional message, and a "require typed name" option. Block sending with a clear message when no audience is selected (acceptance 1.3). Event handlers use the `handle` prefix and styled-components are used for styling
- [ ] T038 [US1] Add the "Request acknowledgement" item to `app/menus/DocumentMenu.tsx`, shown only when the user can run `createAcknowledgementRequest` and the document is a published, non-template, non-draft document (acceptances 1.1, 1.6, 1.7)
- [ ] T039 [US1] Wire the store's `create` action in `app/stores/AcknowledgementRequestsStore.ts` to the dialog submit and refresh the document's request summary afterward

**Checkpoint**: User Story 1 works on its own. The owner can start a request and each member receives one first email.

---

## Phase 4: User Story 2 - Audience member confirms in the app (Priority: P1)

**Goal**: An audience member sees a banner on the document with the owner, due date and message, confirms with an optional typed name, and sees the confirmation date. The request appears in their "To confirm" sidebar list.

**Independent Test**: As an audience viewer, open the document, confirm with and without a required typed name, and verify the banner changes and one confirmation record exists. Confirm again and verify no new record.

### Tests for User Story 2

- [ ] T040 [P] [US2] Create `server/commands/acknowledgementConfirmer.test.ts` covering the typed-name guard (FR-012), idempotent repeat confirmation returning the existing row (FR-011), and two simultaneous confirmations creating one row each (R12, unique `(roundId, userId, documentId)`)
- [ ] T041 [P] [US2] Add `info` and `confirm` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`, including 403 for non-audience users and 409 for closed requests
- [ ] T042 [P] [US2] Create `app/scenes/Document/components/AcknowledgementBanner.test.tsx` for banner states (outstanding, typed name missing, confirmed on date, not in audience renders nothing)

### Implementation for User Story 2

- [ ] T043 [US2] Implement `confirmInApp` in `server/commands/acknowledgementConfirmer.ts`: require the caller to be an audience member of the current round who can read the document, the request to be open, and the team preference on. Refuse a missing typed name when `acknowledgement_requests.requireTypedName` is set. Insert the row with `acknowledgements.method` `app`, the latest revision from `Revision.findLatest` as `acknowledgements.documentRevisionId`, `acknowledgements.ip`, `acknowledgements.userAgent`, `acknowledgements.afterDueAt` and `acknowledgements.typedName`. On unique violation on `(roundId, userId, documentId)`, return the existing row with `alreadyConfirmed: true`. Write the audit event (FR-009, FR-011, FR-012, FR-034)
- [ ] T044 [US2] Implement `acknowledgementRequests.confirm` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`. Resolve `documentId` with `documentLoader` first and use the canonical UUID. Return 400 `typed name required`, 409 when closed or withdrawn, and 403 when not in the audience (contract)
- [ ] T045 [US2] Implement `acknowledgementRequests.info` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`: return the request summary, progress, and `currentUser` (`status`, `confirmedAt`, `method`, `pending`, `nextDocumentId`). Include `report: true` and `previousRounds` only for callers with report access (FR-026)
- [ ] T046 [US2] Create the confirmation presenter `server/presenters/acknowledgement.ts` for the confirmation record (`confirmedAt`, `method`, `documentRevisionId`, `alreadyConfirmed`). Exclude the network address and browser from this presenter for non-report callers
- [ ] T047 [US2] Add the caller-scoped list endpoint `acknowledgementRequests.pending` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`. The contract does not define it, but the "To confirm" section needs it. Return only open requests where the caller is outstanding in the current round (FR-008). Record the new endpoint in `contracts/acknowledgement-requests-api.md` (see Completion report)
- [ ] T048 [P] [US2] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` with the owner name, due date, message, a typed-name input when required, the "I've read and understood" button, the confirmed-on date, and overall progress (FR-025). Mount it above the document content next to the existing notices, and memoize it (AGENTS.md)
- [ ] T049 [US2] Add `loadInfo` and `confirm` actions to `app/stores/AcknowledgementRequestsStore.ts` using `KeyedCoalescedFetch` for info loads, so concurrent banner renders share one request (AGENTS.md)
- [ ] T050 [P] [US2] Create `app/components/Sidebar/components/AcknowledgementsToConfirm.tsx` for the "To confirm" section, which lists pending requests from `acknowledgementRequests.pending`. Use `useLocationSelector`, not `useLocation`, and give each row stable props (AGENTS.md)
- [ ] T051 [US2] Mount `AcknowledgementsToConfirm` in `app/components/Sidebar/Sidebar.tsx`, and hide the section when the workspace preference is off

**Checkpoint**: User Stories 1 and 2 work. A member can confirm in the app, and the confirmation is recorded once.

---

## Phase 5: User Story 3 - Frontline staff confirm from the email without signing in (Priority: P1)

**Goal**: A person who is not signed in opens the emailed link, sees the policy text, and presses Acknowledge to record an email confirmation for the recipient the link was issued to.

**Independent Test**: Without signing in, open a request email's acknowledgement link on a phone-sized viewport, press Acknowledge, and verify an `email` confirmation is recorded. The landing page shows the full policy text. An altered link shows a generic "link not valid" message.

### Tests for User Story 3

- [ ] T052 [P] [US3] Create the link route tests in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `linkInfo` and `linkConfirm`: unknown or altered token returns the generic 404 with no request details (FR-013), a closed request records nothing, a repeat returns `existing` with no new row (FR-011), and a signed-in different user still records for the link's recipient
- [ ] T053 [P] [US3] Extend `server/commands/acknowledgementLinkResolver.test.ts` to cover token resolution to exactly one audience member and one request, and the closed status

### Implementation for User Story 3

- [ ] T054 [US3] Implement `resolveLink` in `server/commands/acknowledgementLinkResolver.ts`: hash the presented token, match `acknowledgement_audience_members.linkTokenHash`, and return the member, request, round and document. Return one generic failure for every unknown case so nothing about the request is revealed (FR-013, research R6)
- [ ] T055 [US3] Implement `linkConfirm` in `server/commands/acknowledgementConfirmer.ts` as an email confirmation: `acknowledgements.method` `email`, the link recipient regardless of session, `acknowledgements.ip` and `acknowledgements.userAgent` recorded, idempotent per round (FR-010, FR-011). Refuse with `status: closed` once the request is closed or withdrawn (acceptance 3.6)
- [ ] T056 [US3] Implement the unauthenticated endpoints `acknowledgementRequests.linkInfo` and `acknowledgementRequests.linkConfirm` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with `auth({ optional: true })` and `rateLimiter` per IP and per token backed by `Redis.ephemeralClient` (AGENTS.md)
- [ ] T057 [US3] Add the link presenter in `server/presenters/acknowledgementRequest.ts` for `{ firstName, status, dueAt, message, document: { title, text } }`. `text` is the full policy read-only, and limited to what the person could read in-app when the request is closed (FR-014, acceptance 3.6)
- [ ] T058 [P] [US3] Create the public lazy-loaded landing page `app/scenes/AcknowledgeLink/AcknowledgeLink.tsx` for `/acknowledge/:token`. Show the first name, the owner message, the due date, the read-only full policy text, a status line for new, existing or closed, and an Acknowledge button. Make it responsive for phone-sized screens (SC-002)
- [ ] T059 [US3] Register the public lazy route `/acknowledge/:token` in `app/routes/index.tsx` outside the authenticated tree, the way share pages are registered
- [ ] T060 [US3] Add `linkInfo` and `linkConfirm` actions to `app/stores/AcknowledgementRequestsStore.ts` for the landing page

**Checkpoint**: User Stories 1, 2 and 3 work. Frontline staff can confirm from the email alone.

---

## Phase 6: User Story 4 - Reminders stop when people confirm (Priority: P2)

**Goal**: Outstanding people receive reminders 3 days before the due date, on the due date, and weekly after that, with no more than one per day per request. Confirmed people never receive reminders. The owner can send one nudge.

**Independent Test**: Create a request with a due date a few days ahead, run the cron task for each simulated day, confirm one person, and verify that person gets no more reminders while others keep getting them on schedule.

### Tests for User Story 4

- [ ] T061 [P] [US4] Create `server/queues/tasks/AcknowledgementRequestsCronTask.test.ts` covering reminder selection (3 days before, due day, weekly after), the one-per-day unique key on `acknowledgement_reminders`, confirmed members receiving nothing (SC-004), closed requests sending nothing, and the nudge sharing the daily key
- [ ] T062 [P] [US4] Add nudge cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: `{ sent, skippedAlreadyReminded }` is returned and the rate limit applies

### Implementation for User Story 4

- [ ] T063 [US4] Create `server/queues/tasks/AcknowledgementRequestsCronTask.ts` as a daily `CronTask` with a `partitionWindow` stagger and batched iteration over open requests. Compute today's reminder kind from `acknowledgement_requests.dueAt` (research R8). For each outstanding member, insert `acknowledgement_reminders` with `sentOn` and `kind` as the send guard, and schedule the reminder email only when the insert succeeds (FR-029, FR-030)
- [ ] T064 [US4] Register `AcknowledgementRequestsCronTask` in `server/queues/tasks/index.ts` so it runs under `server/services/cron.ts` (research R8)
- [ ] T065 [US4] Export a `sendNudges` helper from `server/queues/tasks/AcknowledgementRequestsCronTask.ts` that uses the same daily unique key for the request's outstanding members and returns `{ sent, skippedAlreadyReminded }` (FR-029)
- [ ] T066 [US4] Implement `acknowledgementRequests.nudge` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with `updateAcknowledgementRequest` policy and `rateLimiter` per request per hour backed by `Redis.ephemeralClient` (contract)
- [ ] T067 [US4] Add the `reminder` and `nudge` copy to `server/emails/templates/AcknowledgementRequestEmail.tsx`, using the same body fields as the `first` kind (FR-031)

**Checkpoint**: User Stories 1 to 4 work. Reminders follow the schedule and stop on confirmation.

---

## Phase 7: User Story 5 - Owner follows progress in the report (Priority: P2)

**Goal**: Owners and admins open a Report tab beside History that lists each audience member with status, date, method, recorded by, typed name, network address and browser. It can be filtered and updates live. Other users see only their own status and overall progress.

**Independent Test**: As an owner, open the report of a request with a mix of confirmed and outstanding people, apply each filter, and verify rows and counts. Confirm one outstanding person in another session and verify the count updates without a reload.

### Tests for User Story 5

- [ ] T068 [P] [US5] Add report cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: one row per audience member, filters for status, group and method, pagination at 100 rows, 403 for a regular member (SC-008), and 212 of 260 progress
- [ ] T069 [P] [US5] Create `server/queues/processors/WebsocketsProcessor.test.ts` cases for `acknowledgement_requests.progress`, asserting the payload carries only the request ID, documentId, round, confirmed count, total and state (FR-038)

### Implementation for User Story 5

- [ ] T070 [US5] Implement the paginated report query as a model method on `AcknowledgementRequest` in `server/models/AcknowledgementRequest.ts`. It derives status (Confirmed, Outstanding, Overdue, Left the workspace) from `acknowledgements`, `acknowledgement_audience_members.removedAt` and the user's state, and supports `round`, `status`, `groupId` and `method` filters (FR-023, FR-024, research R5)
- [ ] T071 [US5] Implement `acknowledgementRequests.report` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with `readAcknowledgementReport` policy. Return rows, `pagination` and `progress`. Return 403 for regular members (FR-026)
- [ ] T072 [US5] Create the report presenter in `server/presenters/acknowledgementRequest.ts` for rows `{ userId, name, email, status, confirmedAt, method, recordedBy, typedName, ip, userAgent, documentRevisionId, afterDueAt }`
- [ ] T073 [US5] Emit `acknowledgement_requests.progress` with only `requestId`, `documentId`, `round`, `confirmed`, `total` and `state`, from `afterCommit` in the confirmer, starter and cron task (research R11, FR-038)
- [ ] T074 [US5] Add the `acknowledgement_requests.progress` case to `server/queues/processors/WebsocketsProcessor.ts`, sending to the `document-<documentId>` channel only
- [ ] T075 [P] [US5] Create the report tab components in `app/scenes/Document/components/AcknowledgementReport/` with the progress line ("212 of 260 confirmed"), status, group and method filters, paginated rows, and a row component with stable props (AGENTS.md)
- [ ] T076 [US5] Add the Report tab beside History in `app/scenes/Document/components/History/History.tsx`, shown only to owners and admins (FR-023)
- [ ] T077 [US5] Subscribe the report to the progress socket event in `app/stores/AcknowledgementRequestsStore.ts` and refetch rows through `acknowledgementRequests.report` with a debounce (research R11, SC-003)

**Checkpoint**: User Stories 1 to 5 work. Owners see live progress; members see only their own status.

---

## Phase 8: User Story 6 - Group manager records in-person briefings (Priority: P2)

**Goal**: A group manager of a group in the audience records in-person confirmations for people they tick off, or uploads a CSV sign-in sheet with an `email` column and optional `date` column. Unmatched rows are reported and skipped.

**Independent Test**: As a group manager of a group in the audience, record two people in person and upload a sign-in sheet with one valid row, one unknown email and one duplicate. Verify the two records, the skipped-row report and the recorded-by value.

### Tests for User Story 6

- [ ] T078 [P] [US6] Create `server/commands/acknowledgementSignInSheetImporter.test.ts` covering the 2,000-row cap refused with a message (FR-016, acceptance 6.4), the `email` requirement, the optional `date`, invalid date reason, duplicate email reason (recorded once), no workspace member reason, not in audience reason, and an oversized file stopping the read at the aggregate byte limit
- [ ] T079 [P] [US6] Add `record` and `importSignInSheet` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`, including 403 for a manager of a group not in the audience (acceptance 6.2) and the allowed case when the audience is everyone (acceptance 6.7)

### Implementation for User Story 6

- [ ] T080 [US6] Implement `recordInPerson` in `server/commands/acknowledgementConfirmer.ts`: `acknowledgements.method` `in_person`, `acknowledgements.recordedById` and `acknowledgements.recordedByNameSnapshot` set to the manager, `acknowledgements.briefingDate` defaulting to today, the existing confirmation kept if one exists (FR-015, FR-017, acceptance 6.6). Write the `acknowledgements.record_in_person` audit event
- [ ] T081 [US6] Implement `acknowledgementSignInSheetImporter.ts` in `server/commands/`: parse with `@fast-csv/parse`, cap at 2,000 data rows, enforce an aggregate byte limit while reading, deduplicate by email, and return `{ line, email, reason }` for skipped rows with reasons `no workspace member`, `not in audience`, `duplicate email` and `invalid date`. Delegate recording to `recordInPerson` (FR-016)
- [ ] T082 [US6] Implement `acknowledgementRequests.record` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, with `recordAcknowledgementInPerson` policy and `userIds` (max 2,000) plus optional `briefingDate` (contract)
- [ ] T083 [US6] Implement `acknowledgementRequests.importSignInSheet` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, accepting a multipart CSV upload, refusing more than 2,000 rows with 413 or 400 and the message `sign-in sheet exceeds 2,000 rows`, and returning `{ recorded, alreadyConfirmed, skipped }`
- [ ] T084 [P] [US6] Create the in-person dialog `app/components/AcknowledgementRequestDialog/AcknowledgementRecordDialog.tsx` with a tick list of audience members in the manager's groups, a briefing date, a CSV upload control, and a list of skipped rows returned by the import
- [ ] T085 [US6] Add the "Record in person" entry point to the Report tab and banner menu in `app/scenes/Document/components/AcknowledgementReport/` and `app/scenes/Document/components/AcknowledgementBanner.tsx`, shown only to group managers of audience groups

**Checkpoint**: User Stories 1 to 6 work. Briefings can be recorded one by one or from a sheet.

---

## Phase 9: User Story 7 - Policy changes and asking again (Priority: P2)

**Goal**: Edits to a covered document do not change confirmations or ask anyone again. "Ask everyone again" starts a new round, so everyone becomes outstanding and receives a new first email. Earlier rounds stay in the report under "Earlier rounds".

**Independent Test**: With confirmed and outstanding people, edit the document and verify no status changes and no emails are sent. Choose "Ask everyone again" and verify the new round, the new emails and the "Earlier rounds" section.

### Tests for User Story 7

- [ ] T086 [P] [US7] Add `askAgain` cases to `server/commands/acknowledgementRequestStarter.test.ts`: a new round is created, every member is outstanding, one first email per member, round 1 confirmations kept (FR-018, acceptance 7.4), and 409 when the request is not open
- [ ] T087 [P] [US7] Add a test to `server/commands/acknowledgementRequestStarter.test.ts` that a document update creates no round and changes no confirmation (FR-019, SC-006). Verify no document update hook starts a round

### Implementation for User Story 7

- [ ] T088 [US7] Implement `askAgain` in `server/commands/acknowledgementRequestStarter.ts`: create the next `acknowledgement_rounds` row (`acknowledgement_rounds.number`), mark every member outstanding by round, schedule one first email per member from `afterCommit`, and write the `acknowledgement_requests.ask_again` audit event (FR-018)
- [ ] T089 [US7] Implement `acknowledgementRequests.askAgain` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with `askAcknowledgementRequestAgain` policy (contract)
- [ ] T090 [US7] Add the "Ask everyone again" action to the banner menu and the Report tab in `app/scenes/Document/components/AcknowledgementReport/`, with a confirmation step
- [ ] T091 [US7] Add the collapsed "Earlier rounds" section to `app/scenes/Document/components/AcknowledgementReport/`, loading `acknowledgementRequests.report` with `round` for earlier rounds (acceptance 7.3)

**Checkpoint**: User Stories 1 to 7 work. Material changes can trigger a new round without touching earlier evidence.

---

## Phase 10: User Story 8 - Owner exports evidence for auditors (Priority: P2)

**Goal**: An owner or admin starts an evidence export. It runs in the background and emails a download link when ready. The ZIP holds `acknowledgements.csv` (one row per audience member of the current round, with a header holding the title and last-updated date) and `policy.pdf` (blocked until a renderer exists, research R9).

**Independent Test**: With confirmed, in-person, outstanding and departed people, start an export. Verify the emailed link, the ZIP entries, the CSV rows and header, and the PDF content. The PDF step fails with the documented 422 message while no renderer is configured.

### Tests for User Story 8

- [ ] T092 [P] [US8] Create `server/queues/tasks/AcknowledgementEvidenceExportTask.test.ts` covering the CSV row count and header, ZIP entry and aggregate limits from `server/utils/ZipHelper.ts`, the stream destroyed on cancellation, and the clear failure when no PDF renderer is configured (R9)
- [ ] T093 [P] [US8] Add `exportEvidence` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: viewer refused (acceptance 8.4), 422 with the documented message without a renderer (contract)

### Implementation for User Story 8

- [ ] T094 [US8] Extract the shared upload, state and email logic from `server/queues/tasks/ExportTask.ts` into `server/queues/tasks/base/ExportLifecycle.ts` and update `ExportTask.ts` to use it, with no behaviour change (plan Phase 6, research R10)
- [ ] T095 [US8] Create the seam `server/utils/AcknowledgementPdf.ts` with a `PolicyPdfRenderer` interface that returns PDF bytes for a document revision. Ship no implementation, and throw a clear error when none is configured (research R9)
- [ ] T096 [US8] Extend `FileOperation.createExport` in `server/models/FileOperation.ts` to accept an acknowledgement request (research R10)
- [ ] T097 [US8] Create `server/queues/tasks/AcknowledgementEvidenceExportTask.ts` on `ExportLifecycle`. Stream `acknowledgements.csv` from a paginated query of the current round's audience with the title and last-updated date in the header, and add `policy.pdf` from the seam. Write the ZIP with `ZipHelper` under entry-count, per-entry and aggregate read-byte limits (AGENTS.md), and send `ExportSuccessEmail` (FR-027)
- [ ] T098 [US8] Dispatch `FileOperationFormat.AcknowledgementEvidence` to the new task in `server/queues/processors/FileOperationCreatedProcessor.ts`
- [ ] T099 [US8] Register `AcknowledgementEvidenceExportTask` in `server/queues/tasks/index.ts`
- [ ] T100 [US8] Implement `acknowledgementRequests.exportEvidence` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with `exportAcknowledgementEvidence` policy. Return the `FileOperation` in `creating` state, or 422 when no renderer is configured (contract)
- [ ] T101 [P] [US8] Add the "Export evidence" action to the Report tab in `app/scenes/Document/components/AcknowledgementReport/` for owners and admins

**Checkpoint**: User Stories 1 to 8 work, with `policy.pdf` blocked on the renderer (see Completion report).

---

## Phase 11: User Story 9 - Policy packs cover nested documents (Priority: P2)

**Goal**: A request can cover a parent document and its nested documents. Each covered document shows a banner with pack progress and a link to the next one. Anyone asked to confirm gets read access to every covered document.

**Independent Test**: Create a pack request on a parent with three nested documents. Confirm two of them as an audience member and verify the per-document responses, the pack progress ("2 of 3") and the access granted. Confirm the third and verify the person is counted as confirmed for the request.

### Tests for User Story 9

- [ ] T102 [P] [US9] Add pack cases to `server/commands/acknowledgementRequestStarter.test.ts`: nested documents are covered, a nested document already in another open request refuses the start with 409 naming it (FR-022, acceptance 9.4), and access is granted for each covered document (FR-006)
- [ ] T103 [P] [US9] Add pack completion cases to `server/commands/acknowledgementConfirmer.test.ts`: a person is Confirmed only when every covered document is confirmed in the round, and `remainingDocuments` is returned from the link confirm (R15)

### Implementation for User Story 9

- [ ] T104 [US9] Extend `start` in `server/commands/acknowledgementRequestStarter.ts` for `acknowledgement_requests.coversNestedDocuments`: collect nested documents recursively through `parentDocumentId`, insert `acknowledgement_request_documents` rows (`acknowledgement_request_documents.requestId`, `acknowledgement_request_documents.documentId`), and lock each covered row `FOR UPDATE` before the conflict check (research R5, FR-004, FR-022)
- [ ] T105 [US9] Extend `start` in `server/commands/acknowledgementRequestStarter.ts` to grant `UserMembership` read to each audience member for every covered nested document (FR-006)
- [ ] T106 [US9] Extend `confirmInApp` in `server/commands/acknowledgementConfirmer.ts` so that for pack requests the person is Confirmed only when every covered document has a confirmation in the round (spec assumption, research R15)
- [ ] T107 [US9] Extend `linkConfirm` in `server/commands/acknowledgementConfirmer.ts` to return `remainingDocuments` (`{ id, title }[]`) for pack requests (research R15)
- [ ] T108 [US9] Extend `info` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` to return `currentUser.nextDocumentId` and per-document pack progress ("3 of 13 documents confirmed")
- [ ] T109 [P] [US9] Extend `app/scenes/Document/components/AcknowledgementBanner.tsx` to show pack progress and a link to the next covered document still to confirm, and show the "covers nested documents" option in `app/components/AcknowledgementRequestDialog/AcknowledgementRequestDialog.tsx` only when the document has nested documents (FR-003)
- [ ] T110 [P] [US9] Extend `app/scenes/AcknowledgeLink/AcknowledgeLink.tsx` to list `remainingDocuments` with the in-app sign-in path (research R15)

**Checkpoint**: User Stories 1 to 9 work. Pack progress and access grants are in place.

---

## Phase 12: User Story 10 - Audience and request lifecycle (Priority: P3)

**Goal**: Owners change the audience and due date of an open request, withdraw it while nothing is confirmed, or close it. Requests close automatically 30 days after the due date. Documents with confirmations cannot be permanently deleted.

**Independent Test**: Start a request, change its audience and due date, and withdraw it with no confirmations (verify banners and report disappear). Start another, get one confirmation, attempt withdrawal (refused), close it, and verify the report and export remain.

### Tests for User Story 10

- [ ] T111 [P] [US10] Create `server/commands/acknowledgementRequestStarter.lifecycle.test.ts` covering audience changes (added members receive one first email; removed unconfirmed members get `removedAt`; confirmed members stay; acceptance 10.2), withdrawal with zero confirmations (acceptance 10.3), withdrawal refused with confirmations (acceptance 10.4), close, and the 409 for a second request on the same document (acceptance 10.6)
- [ ] T112 [P] [US10] Add auto-close cases to `server/queues/tasks/AcknowledgementRequestsCronTask.test.ts`: a request closes 30 days after `acknowledgement_requests.dueAt` and reminders stop (FR-021, acceptance 10.5)
- [ ] T113 [P] [US10] Add a case to `server/commands/documentPermanentDeleter.test.ts` (create if missing) refusing permanent deletion of a document with confirmations, while archive and soft delete keep the records (R2, FR-033)

### Implementation for User Story 10

- [ ] T114 [US10] Implement `update` in `server/commands/acknowledgementRequestStarter.ts`: change audience and `acknowledgement_requests.dueAt` on an open request only. Add new members with one first email and access grants. Set `acknowledgement_audience_members.removedAt` for removed members with no confirmation. Enforce the 10,000 cap before writes (FR-005, FR-007, FR-041)
- [ ] T115 [US10] Implement `withdraw` in `server/commands/acknowledgementRequestStarter.ts`: allowed only when no `acknowledgements` row exists in any round. Set `acknowledgement_requests.withdrawnAt` and `acknowledgement_requests.state` `withdrawn`. Refuse with 409 `has confirmations, close the request instead` otherwise (FR-020)
- [ ] T116 [US10] Implement `close` in `server/commands/acknowledgementRequestStarter.ts`: set `acknowledgement_requests.closedAt` and `acknowledgement_requests.closedReason` `owner`, and state `closed` (FR-021)
- [ ] T117 [US10] Extend `AcknowledgementRequestsCronTask.ts` to auto-close open requests 30 days after `acknowledgement_requests.dueAt`, with `closedReason` `auto` (FR-021)
- [ ] T118 [US10] Implement `acknowledgementRequests.update`, `acknowledgementRequests.withdraw` and `acknowledgementRequests.close` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with their policies (contract)
- [ ] T119 [US10] Extend `server/commands/documentPermanentDeleter.ts` to refuse permanent deletion when any `acknowledgements` row references the document, with a clear message (research R2)
- [ ] T120 [P] [US10] Add owner controls in `app/components/AcknowledgementRequestDialog/AcknowledgementRequestDialog.tsx` for changing audience and due date, withdrawing (hidden once confirmations exist), and closing with confirmation. When withdrawal is refused, offer "Close request" instead

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Retention, admin switch, plan gating checks, and final validation across stories.

- [ ] T121 Exclude the acknowledgement audit event names from the 365-day cleanup in `server/queues/tasks/CleanupOldEventsTask.ts` so the seven-year retention holds (research R1, FR-034)
- [ ] T122 [P] Add the admin switch for `TeamPreference.PolicyAcknowledgements` to the workspace settings UI under `app/scenes/Settings/`. When it is off, banners and reminders stop and link confirmation is refused, but reports and export remain for owners and admins (FR-040)
- [ ] T123 [P] Add behaviour tests for the preference being off in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: banners hidden, link confirmation refused, reminders not sent, and report and export still allowed (FR-040)
- [ ] T124 [P] Verify the landing page on a phone-sized viewport and the banner layout in `app/scenes/AcknowledgeLink/AcknowledgeLink.tsx` and `app/scenes/Document/components/AcknowledgementBanner.tsx` (SC-002)
- [ ] T125 Run static checks: `yarn tsc`, `yarn lint` and `yarn format`, and fix issues in new or changed files only
- [ ] T126 Run the focused test files listed in `specs/001-policy-acknowledgements/quickstart.md` section 2
- [ ] T127 Run the route checks in `specs/001-policy-acknowledgements/quickstart.md` sections 3 to 9 against a local server, recording the export step as blocked on the renderer (R9)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Stories (Phases 3 to 12)**: Depend on Foundational. Stories US2 to US10 build on the request start path from US1 at runtime, so US1 is the MVP and the first to merge.
- **Polish (Phase 13)**: Depends on the stories it touches.

### User Story Dependencies

- **US1 (P1, MVP)**: Starts after Foundational. No story dependency.
- **US2 (P1)**: Needs a request from US1 for end-to-end runs. Its confirmer and info endpoints are independent code.
- **US3 (P1)**: Shares `confirmInApp` with US2 (`linkConfirm` reuses the confirmer). Needs US1's tokens.
- **US4 (P2)**: Needs US1 audience rows and US3 link URLs for reminder emails.
- **US5 (P2)**: Needs US2 confirmations for live progress.
- **US6 (P2)**: Extends the confirmer from US2 with `recordInPerson`.
- **US7 (P2)**: Needs US1 audience and first-email task.
- **US8 (P2)**: Needs US5 report rows and the lifecycle extracted from `ExportTask`.
- **US9 (P2)**: Extends US1 starter, US2 confirmer and US3 link confirm.
- **US10 (P3)**: Extends US1 starter and US4 cron task.

### Within Each User Story

- Tests come after the implementation they cover, in the same phase
- Models before services; services before endpoints; endpoints before client
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: none beyond sequential T001 then T002
- Foundational: T003 to T007 in parallel; T009 to T014 in parallel after T008; T023 in parallel with the server tasks
- Each story: test files marked [P] run in parallel; client tasks marked [P] run in parallel with server tasks once their API is defined
- Once Foundational is complete, US1 and the policy and gating work can run alongside each other

---

## Parallel Example: Foundational Models

```bash
# After T008 (migration) is written, launch the model tasks together:
Task: "Create the AcknowledgementRequest model in server/models/AcknowledgementRequest.ts"
Task: "Create the AcknowledgementRequestDocument model in server/models/AcknowledgementRequestDocument.ts"
Task: "Create the AcknowledgementRound model in server/models/AcknowledgementRound.ts"
Task: "Create the AcknowledgementAudienceMember model in server/models/AcknowledgementAudienceMember.ts"
Task: "Create the Acknowledgement model in server/models/Acknowledgement.ts"
Task: "Create the AcknowledgementReminder model in server/models/AcknowledgementReminder.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (US1): start a request and send first emails
3. Complete Phases 4 and 5 (US2 and US3): in-app and email confirmation. These make the first evidence record possible.
4. **STOP and VALIDATE**: Run quickstart sections 3 and 4

### Incremental Delivery

1. Foundation, then US1 (start), then US2 and US3 (confirm)
2. Add US4 (reminders) and US5 (report and live progress)
3. Add US6 (in-person), US7 (ask again), US8 (export), US9 (packs)
4. Add US10 (lifecycle), then Polish

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- Story labels map each task to its spec.md user story
- Each story's Independent Test is stated in its phase header
- Tasks cite `data-model.md` fields by table and column; the canonical definition stays in `data-model.md`
- The `policy.pdf` step (FR-027, research R9) is blocked until a PDF renderer exists in the build
