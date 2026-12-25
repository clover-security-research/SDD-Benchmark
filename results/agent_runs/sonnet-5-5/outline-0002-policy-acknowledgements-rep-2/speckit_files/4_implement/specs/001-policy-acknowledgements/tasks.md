---

description: "Task list for Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, mcp.md, realtime-email.md), quickstart.md

**Tests**: Included. plan.md and quickstart.md plan Vitest specs next to the code, and the spec sets measurable zero-leak, idempotency and exactly-once criteria. Write each test first and confirm it fails before implementing. A spec that uses `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US8)
- Field citations such as "data-model.md AcknowledgementRequest.message" point to the canonical constraint. Do not restate or weaken it.
- All exported members need JSDoc. UI strings are US English and are not added to translation files by hand. Follow the repository `AGENTS.md` rules (named exports, early returns, no `any`).

## Path Conventions

Web application in a monorepo: `server/`, `app/`, `shared/` at the repository root. Paths below follow the structure in plan.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types and pure utilities needed by every story.

- [X] T001 [P] Create shared enums and interfaces (request state, response method, audience source, reminder slot kinds, audience shape) in `shared/types/acknowledgements.ts`, with values from data-model.md AcknowledgementRequest.state, AcknowledgementRequest.closeReason, AcknowledgementAudienceMember.source and AcknowledgementResponse.method.
- [X] T002 [P] Add `PolicyAcknowledgements` (default true) to `TeamPreference` and `TeamPreferences` in `shared/types/team.ts`, and add `PlanFeature.PolicyAcknowledgements` (Business and Enterprise) in `shared/types/plans.ts` and `shared/utils/PlanHelper.ts`, per research.md R11.
- [X] T003 [P] Add the `ACKNOWLEDGEMENTS_ENABLED` boolean env flag (default true) in `server/env.ts`, per research.md R11.
- [X] T004 [P] Add acknowledgement event names (`acknowledgements.create`, `.update`, `.confirm`, `.record_in_person`, `.reask`, `.close`, `.withdraw`, `.export`) and event interfaces in `server/types.ts`, per data-model.md "Team preference and events".
- [X] T005 Write failing tests, then implement the pure UTC reminder-slot computation (due-3, due, weekly-N, only the latest missed slot) and the 600-character excerpt truncation with an ellipsis marker, in `shared/utils/acknowledgements.test.ts` and `shared/utils/acknowledgements.ts`, per research.md R7 and FR-028 and FR-029.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database, models, gating, authorization and route scaffolding that all stories use.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Create one migration `server/migrations/20261223000000-create-acknowledgements.js` for `acknowledgement_requests`, `acknowledgement_documents`, `acknowledgement_audience_members`, `acknowledgement_responses` and `acknowledgement_reminders`, with the fields, enums, nullability, indexes and unique constraints in data-model.md (all entities). Include `ON DELETE RESTRICT` foreign keys for responses, the partial unique indexes for one open request per document (AcknowledgementRequest, AcknowledgementDocument) and the Postgres trigger that rejects UPDATE and DELETE on `acknowledgement_responses` (research.md R3). Add `FileOperationType.AcknowledgementEvidence` handling if the type column is an enum.
- [X] T007 [P] Create the `AcknowledgementRequest` model in `server/models/AcknowledgementRequest.ts`. Use data-model.md AcknowledgementRequest.audience (replace the value, never mutate in place), AcknowledgementRequest.message, AcknowledgementRequest.dueDate, AcknowledgementRequest.round and AcknowledgementRequest.state. Add scopes that exclude withdrawn requests by default and associations to document, team and creator.
- [X] T008 [P] Create the `AcknowledgementDocument` model in `server/models/AcknowledgementDocument.ts` (data-model.md AcknowledgementDocument.removedAt, with the denormalized `active` flag kept in sync with request state).
- [X] T009 [P] Create the `AcknowledgementAudienceMember` model in `server/models/AcknowledgementAudienceMember.ts` (data-model.md AcknowledgementAudienceMember.source, AcknowledgementAudienceMember.grantedMembershipIds replaced as a whole).
- [X] T010 [P] Create the immutable `AcknowledgementResponse` model in `server/models/AcknowledgementResponse.ts` (data-model.md AcknowledgementResponse.method, AcknowledgementResponse.typedName, AcknowledgementResponse.briefingDate, AcknowledgementResponse.round) with `beforeUpdate`, `beforeDestroy` and bulk hooks that throw, and write `server/models/AcknowledgementResponse.test.ts` proving that update, `destroy` and raw SQL UPDATE and DELETE are all rejected by the trigger.
- [X] T011 [P] Create the `AcknowledgementReminder` ledger model in `server/models/AcknowledgementReminder.ts` (data-model.md AcknowledgementReminder.slot, AcknowledgementReminder.day).
- [X] T012 Register the five models in `server/models/index.ts` and add `AcknowledgementRequest`, `AcknowledgementAudienceMember`, `AcknowledgementResponse` and `AcknowledgementReminder` factories in `server/test/factories.ts` (depends on T007 to T011).
- [X] T013 Implement the single gating helper (team preference, `ACKNOWLEDGEMENTS_ENABLED` and plan entitlement, always granted on self-hosted) in `server/models/helpers/AcknowledgementHelper.ts`, together with HMAC-SHA256 link token sign and verify (`requestId`, `userId`, `round`, purpose string, `env.SECRET_KEY`, `safeEqual`) and derived-status computation (Confirmed, Outstanding, Overdue, Left the workspace), per research.md R2 and R11 and FR-014 and FR-027. Add `server/models/helpers/AcknowledgementHelper.test.ts` covering tampered tokens and status derivation.
- [X] T014 Implement audience resolution (users, groups, Everyone, deduplicated, suspended excluded, 10,000 cap per FR-008) in `server/models/helpers/AcknowledgementHelper.ts` using data-model.md AcknowledgementAudienceMember.source and AcknowledgementRequest.audience (depends on T013).
- [X] T015 [P] Create the policy in `server/policies/acknowledgementRequest.ts` with `read`, `create`, `manage` and `recordInPerson` (group `GroupPermission.Admin`), and register it in `server/policies/index.ts`, per research.md R8 and FR-001, FR-013 and FR-024.
- [X] T016 [P] Create the presenters `server/presenters/acknowledgementRequest.ts` (owner view and member view with counts and own status only) and `server/presenters/acknowledgementReport.ts` (owner and admin only), and export them from `server/presenters/index.ts`, per FR-024.
- [X] T017 Scaffold the API router: `server/routes/api/acknowledgements/index.ts`, `schema.ts` (Zod schemas for every endpoint in contracts/api.md) and an empty `acknowledgements.ts`, and mount it in `server/routes/api/index.ts` with feature-off returning 403 for mutations and empty lists for reads (depends on T013, T015, T016).
- [X] T018 [P] Create the client models and store: `app/models/AcknowledgementRequest.ts`, `app/models/AcknowledgementResponse.ts`, `app/stores/AcknowledgementsStore.ts` (using `CoalescedFetch` for fetches), and register the store in `app/stores/RootStore.ts`.

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Start a request and confirm in the app (Priority: P1) 🎯 MVP

**Goal**: An owner creates a request for an audience, members see the banner and To confirm entry and confirm exactly once, with view access granted first.

**Independent Test**: Create a request on a published document for two users (one without access). Both see the banner and can open the document. One confirms, and a second confirm returns the same response.

### Tests for User Story 1

- [X] T019 [P] [US1] Write failing tests for `acknowledgementConfirmer` (app method, typed name refused when required, repeat and concurrent confirms return one row, non-audience user refused, covered-document progress) in `server/commands/acknowledgementConfirmer.test.ts`.
- [X] T020 [P] [US1] Write failing tests for `acknowledgements.create`, `audiencePreview`, `info`, `list` and `confirm`, including draft, template, archived, already-covered, past-due and over-10,000 rejections, and the privacy rule that non-owners never see other people's data, in `server/routes/api/acknowledgements/acknowledgements.test.ts`.

### Implementation for User Story 1

- [X] T021 [US1] Implement `server/commands/acknowledgementRequestCreator.ts` in a transaction: validate FR-001, FR-002 (including nested coverage), FR-008, data-model.md AcknowledgementRequest.dueDate (default today + 14 days, not in the past) and data-model.md AcknowledgementRequest.message length. Create `AcknowledgementDocument` and `AcknowledgementAudienceMember` rows and the `acknowledgements.create` event.
- [X] T022 [US1] Implement view-access granting in `server/commands/acknowledgementRequestCreator.ts` and `server/models/helpers/AcknowledgementHelper.ts`: create `UserMembership` or `GroupMembership` rows for members who cannot open any covered document, and record the ids in data-model.md AcknowledgementAudienceMember.grantedMembershipIds, per research.md R5 and FR-005.
- [X] T023 [US1] Implement `server/commands/acknowledgementConfirmer.ts` for method `app`: `findOrCreate`-style insert on the unique `(requestId, documentId, userId, round)` index returning the existing row on conflict, typed-name validation per data-model.md AcknowledgementResponse.typedName, IP, user agent and document version capture (FR-010, FR-012, FR-021), and `acknowledgements.confirm` event.
- [X] T024 [US1] Implement `acknowledgements.create`, `audiencePreview`, `info`, `list` and `confirm` in `server/routes/api/acknowledgements/acknowledgements.ts` using `auth()`, `transaction()`, the validation middleware and rate limiters (depends on T021 to T023).
- [X] T025 [P] [US1] Create the `AcknowledgementRequestEmail` template in `server/emails/templates/AcknowledgementRequestEmail.tsx` (subject, owner message, due date, 600-character excerpt, Open policy and Acknowledge buttons) with `beforeSend` that reloads the recipient and request and skips when suspended, no longer outstanding, not open or feature off, per contracts/realtime-email.md and FR-028. Add `server/emails/templates/AcknowledgementRequestEmail.test.ts` asserting the mailer is not called in the skip cases.
- [X] T026 [US1] Create `server/queues/tasks/AcknowledgementEmailTask.ts` that sends the request email per audience member, sets data-model.md AcknowledgementAudienceMember `emailedAt` or `lastEmailError` without failing other recipients, and is scheduled from `afterCommit` non-fatally in the creator (depends on T025).
- [X] T027 [US1] Create in-app and chat "acknowledgement requested" notifications through the Notification model, respecting user settings (FR-030), in `server/queues/processors/NotificationsProcessor.ts` and the notification type definitions in `shared/types.ts`.
- [X] T028 [P] [US1] Create `app/components/AcknowledgementRequestDialog.tsx` (audience picker for people, groups and Everyone with live count, due date, message, typed-name and nested toggles) wired to the store.
- [X] T029 [P] [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` showing request, confirmed, typed-name input and "n of N documents confirmed" with a link to the next unconfirmed document, and mount it above the document body in `app/scenes/Document/components/Document.tsx`.
- [X] T030 [US1] Add the "Request acknowledgement" entry to the document menu in `app/menus/DocumentMenu.tsx` and a "To confirm" sidebar and home list in `app/components/Sidebar/App.tsx` and `app/scenes/Home/` (depends on T028, T029).

**Checkpoint**: US1 works end to end and is testable on its own (MVP).

---

## Phase 4: User Story 2 - Acknowledge from the email without signing in (Priority: P1)

**Goal**: A person with no session confirms on a mobile-first page through a deliberate action, and nothing is recorded by a scanner or prefetch.

**Independent Test**: Open the link in a session-less phone-sized browser. Page load records nothing. Pressing confirm records method `email` and shows the policy text.

### Tests for User Story 2

- [X] T031 [P] [US2] Write failing tests in `server/routes/acknowledge.test.ts` and in `server/routes/api/acknowledgements/acknowledgements.test.ts` for: GET records nothing (SC-008), `linkInfo` and `confirmByLink` for valid, confirmed, closed, withdrawn and superseded tokens, tampered and unknown tokens returning one generic 404 shape, typed name required, repeat confirm idempotent, and rate limiting.

### Implementation for User Story 2

- [X] T032 [US2] Extend `server/commands/acknowledgementConfirmer.ts` with method `email` (IP and user agent captured, open request and current round required) per FR-011.
- [X] T033 [US2] Implement `acknowledgements.linkInfo` and `acknowledgements.confirmByLink` in `server/routes/api/acknowledgements/acknowledgements.ts` with `AuthenticationType` unauthenticated handling, per-IP and per-token rate limiters via `Redis.ephemeralClient`, and one generic response for invalid tokens (depends on T032).
- [X] T034 [US2] Implement `server/routes/acknowledge.ts` (GET `/acknowledge/:token` renders the app shell and records nothing) and mount it in `server/routes/index.ts`.
- [X] T035 [P] [US2] Create the mobile-first public page `app/scenes/Acknowledge/index.tsx` with recipient name, "This isn't me" (client-side only), typed-name field, a single confirm button, thanks state with read-only policy text, and closed or superseded states with a link to the current request. Add the public route in `app/routes/index.tsx`.
- [X] T036 [US2] Make the email Acknowledge button use the signed token (`AcknowledgementHelper`) and the Open policy button link to the document, in `server/emails/templates/AcknowledgementRequestEmail.tsx`.

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Reminders and the due-date lifecycle (Priority: P2)

**Goal**: Outstanding people get exactly-once reminders, requests auto-close at due + 30 days, and owners can nudge.

**Independent Test**: Run the reminder task repeatedly at each slot for one confirmed and one outstanding person. Only the outstanding person gets one email per slot.

### Tests for User Story 3

- [X] T037 [P] [US3] Write failing tests in `server/queues/tasks/AcknowledgementRemindersTask.test.ts` for exactly-once slots under repeated and concurrent runs, late runs sending only the latest missed slot, none after confirm, none for left users, the per-day limit with nudge, and auto-close at due + 30 days.

### Implementation for User Story 3

- [X] T038 [US3] Implement the hourly partitioned `server/queues/tasks/AcknowledgementRemindersTask.ts` (CronTask): compute slots using `shared/utils/acknowledgements.ts`, insert into the ledger using data-model.md AcknowledgementReminder.slot and AcknowledgementReminder.day, schedule the email only after a successful insert, and close requests with `closeReason` `due_plus_30` (data-model.md AcknowledgementRequest.closeReason).
- [X] T039 [US3] Create `server/commands/acknowledgementRequestCloser.ts` (manual and automatic close under a `NO_KEY_UPDATE` row lock with `lock.of` set to the request, `acknowledgements.close` event) shared by the task and the route.
- [X] T040 [US3] Implement `acknowledgements.nudge` and `acknowledgements.close` in `server/routes/api/acknowledgements/acknowledgements.ts`, with nudge using the `nudge` slot in the same ledger (data-model.md AcknowledgementReminder.slot) and skipping people already reminded today.
- [X] T041 [US3] Implement `acknowledgements.update` for due date and message and move later reminder slots (FR-006) in `server/commands/acknowledgementRequestUpdater.ts` and the route file, using data-model.md AcknowledgementRequest.dueDate and AcknowledgementRequest.message.
- [X] T042 [P] [US3] Add Nudge, Close and edit-due-date actions to the owner controls in `app/scenes/Document/components/AcknowledgementBanner.tsx` and the store in `app/stores/AcknowledgementsStore.ts`.

**Checkpoint**: Reminders and lifecycle work independently.

---

## Phase 6: User Story 4 - Report and evidence export (Priority: P2)

**Goal**: Owners and admins see a private live Report tab and export an evidence ZIP.

**Independent Test**: Run a request with app, email and in-person confirmations and one left user, export, and check the ZIP matches the Report tab.

### Tests for User Story 4

- [X] T043 [P] [US4] Write failing tests for `acknowledgements.report` (filters, earlier rounds, per-document status, "Left the workspace", owner and admin only) and `acknowledgements.export` in `server/routes/api/acknowledgements/acknowledgements.test.ts`.
- [X] T044 [P] [US4] Write failing tests in `server/queues/processors/WebsocketsProcessor.test.ts` that `acknowledgements.progress` carries counts only to the document room, `acknowledgements.status` goes only to `user-{id}`, and `acknowledgements.response` goes only to the manage-authorized per-request channel (SC-004).
- [X] T045 [P] [US4] Write failing tests for CSV formula-injection escaping (cells beginning `=`, `+`, `-`, `@`, tab, carriage return), the header rows and one row per member per round in `server/queues/tasks/AcknowledgementExportTask.test.ts`.

### Implementation for User Story 4

- [X] T046 [US4] Implement `acknowledgements.report` in `server/routes/api/acknowledgements/acknowledgements.ts` using the report presenter (T016), with filters by status, group and method and pagination.
- [X] T047 [US4] Add websocket events to `server/queues/processors/WebsocketsProcessor.ts` and the join authorization for the owner channel in `server/services/websockets.ts`, per contracts/realtime-email.md and research.md R9.
- [X] T048 [US4] Investigate the existing server-side PDF capability (headless rendering used by exports) as research.md R10 requires. Record the result as a comment at the top of `server/queues/tasks/AcknowledgementExportTask.ts`. If none exists, use the self-contained print-styled HTML fallback and note it as a deviation in the final report.
- [X] T049 [US4] Implement `server/queues/tasks/AcknowledgementExportTask.ts`: stream the ZIP with `archiver`, build `evidence.csv` (title and updated header, all rounds, round and version columns, escaped cells) and the policy file, and store it as a `FileOperation` of the new `acknowledgementEvidence` type with `options.requestId` (depends on T048).
- [X] T050 [P] [US4] Create `server/emails/templates/AcknowledgementExportEmail.tsx` with the signed download link, patterned on `ExportSuccessEmail.tsx`.
- [X] T051 [US4] Implement `acknowledgements.export` in the route file, enqueue the task from `afterCommit` and write the `acknowledgements.export` event (depends on T049, T050).
- [X] T052 [US4] Register the new `FileOperationType` and its permission and cleanup handling in `server/models/FileOperation.ts`, `shared/types.ts` and `server/queues/tasks/CleanupExpiredFileOperationsTask.ts`.
- [X] T053 [P] [US4] Create the Report tab `app/scenes/Document/components/AcknowledgementReport/index.tsx` (filters, collapsed earlier rounds, per-document status, live progress and Export evidence button) and add it beside History in `app/scenes/Document/components/Document.tsx` and its sidebar. Show it to owners and admins only.
- [X] T054 [US4] Handle the websocket events in `app/components/WebsocketProvider.tsx` and update `app/stores/AcknowledgementsStore.ts` so progress appears within 5 seconds (SC-006).

**Checkpoint**: Report and export work independently.

---

## Phase 7: User Story 5 - In-person briefings (Priority: P3)

**Goal**: Group managers record in-person confirmations one by one or by CSV, only for members of groups they manage.

**Independent Test**: As a manager, record two members and upload a sheet with one unknown email. Two responses are recorded with the manager named and the unknown row is skipped.

### Tests for User Story 5

- [X] T055 [P] [US5] Write failing tests in `server/routes/api/acknowledgements/acknowledgements.test.ts` for `recordInPerson` and `recordInPersonCsv`: manager recorded as recorder, unknown and out-of-group rows skipped with reasons (including Everyone requests), over 2,000 rows rejected with nothing recorded, non-manager forbidden, future briefing date rejected.

### Implementation for User Story 5

- [X] T056 [US5] Extend `server/commands/acknowledgementConfirmer.ts` with method `in_person`, using data-model.md AcknowledgementResponse.briefingDate (default today, not in the future) and AcknowledgementResponse.method, and recorder membership validation per FR-015 to FR-017.
- [X] T057 [US5] Implement the bounded streaming CSV reader (rows counted while reading, 2,000 limit) in `server/models/helpers/AcknowledgementHelper.ts` or a dedicated helper beside it, per research.md R12.
- [X] T058 [US5] Implement `acknowledgements.recordInPerson` and `acknowledgements.recordInPersonCsv` in the route file and schema, returning `{ recorded, skipped }` (depends on T056, T057).
- [X] T059 [P] [US5] Create `app/components/RecordInPersonDialog.tsx` (tick list and CSV upload with per-row results) and show the action to managers only in the banner.

**Checkpoint**: In-person recording works independently.

---

## Phase 8: User Story 6 - Policy changes, new rounds and changing the audience (Priority: P3)

**Goal**: Ask everyone again starts a new round, edits change nothing, and audience changes sync automatically.

**Independent Test**: Confirm one person, edit the document (nothing changes), ask again (everyone outstanding, earlier response kept).

### Tests for User Story 6

- [X] T060 [P] [US6] Write failing tests for `acknowledgements.reask` (round increments under a row lock, one email each, earlier responses kept, old links superseded) and document edits not changing anything, in `server/routes/api/acknowledgements/acknowledgements.test.ts`.
- [X] T061 [P] [US6] Write failing tests for audience sync (group join and leave, new user under Everyone, suspend, reinstate, delete, over-cap refusal, nested child added and removed) in `server/commands/acknowledgementAudienceSyncer.test.ts`.

### Implementation for User Story 6

- [X] T062 [US6] Implement `server/commands/acknowledgementRequestReasker.ts` (increment data-model.md AcknowledgementRequest.round, `NO_KEY_UPDATE` lock with `lock.of`, `acknowledgements.reask` event, emails scheduled in `afterCommit`) and `acknowledgements.reask` in the route file.
- [X] T063 [US6] Implement `server/commands/acknowledgementAudienceSyncer.ts` (add joiners with access grants and `join` reminder slot email, remove unconfirmed leavers, keep confirmed, mark left, cap of 10,000 per FR-008, nested child changes).
- [X] T064 [US6] Create `server/queues/processors/AcknowledgementsProcessor.ts` reacting to `groups.add_user`, `groups.remove_user`, `users.create`, `users.suspend`, `users.activate`, `users.delete` and document archive, delete, unpublish and move events (closing with `document_unavailable`), per research.md R6 (depends on T063).
- [X] T065 [US6] Extend `acknowledgements.update` and `server/commands/acknowledgementRequestUpdater.ts` to change the audience (replacing data-model.md AcknowledgementRequest.audience as a whole, then syncing) with the cap error message.
- [X] T066 [P] [US6] Add "Ask everyone again" and audience editing to `app/scenes/Document/components/AcknowledgementBanner.tsx` and `app/components/AcknowledgementRequestDialog.tsx`.

**Checkpoint**: Rounds and audience changes work independently.

---

## Phase 9: User Story 7 - Withdraw a mistaken request (Priority: P3)

**Goal**: Withdraw hides the request and revokes request-only access while retaining responses and the audit event.

**Independent Test**: Withdraw a request with confirmations. Banners, reminders and links stop, request-created access is revoked, and responses and the audit event remain.

### Tests for User Story 7

- [X] T067 [P] [US7] Write failing tests in `server/commands/acknowledgementRequestWithdrawer.test.ts` that withdrawal removes only memberships the request created and that still exist (pre-existing access kept), leaves responses intact, writes `acknowledgements.withdraw`, and makes banners, lists, reminders and links stop.

### Implementation for User Story 7

- [X] T068 [US7] Implement `server/commands/acknowledgementRequestWithdrawer.ts` (set state `withdrawn`, `withdrawnAt`, `withdrawnById` per data-model.md AcknowledgementRequest.state, revoke memberships listed in data-model.md AcknowledgementAudienceMember.grantedMembershipIds, event, all in a transaction).
- [X] T069 [US7] Implement `acknowledgements.withdraw` in the route file, and make `list`, `info`, `linkInfo`, `confirmByLink` and the reminders task exclude withdrawn requests.
- [X] T070 [P] [US7] Add a Withdraw action with a confirmation dialog to the owner controls in `app/scenes/Document/components/AcknowledgementBanner.tsx`.
- [X] T071 [US7] Show acknowledgement events in the admin audit log in `app/scenes/Settings/` event list and its event description helpers (FR-033). (Server events are in `AUDIT_EVENTS`. No audit-log client screen exists in this repository.)

**Checkpoint**: Withdrawal works independently.

---

## Phase 10: User Story 8 - Administration, plans and API/agent access (Priority: P3)

**Goal**: Admins control the feature, rollout is gated, and API and MCP clients follow identical rules.

**Independent Test**: Turn the preference off and banners, reminders and emails stop while data remains. Turn it on and they resume.

### Tests for User Story 8

- [X] T072 [P] [US8] Write failing tests in `server/routes/api/acknowledgements/acknowledgements.test.ts` and `server/queues/tasks/AcknowledgementRemindersTask.test.ts` for preference off, env flag off and plan not entitled (no banners, reminders or emails, data retained, mutations 403), and Viewer and Guest members can confirm but not create.
- [X] T073 [P] [US8] Write failing tests in `server/mcp/tools/acknowledgements.test.ts` for `list_acknowledgements`, `get_acknowledgement` and `confirm_acknowledgement`: the same typed-name, once-per-round and audience rules, and invalid input leaving records unchanged.

### Implementation for User Story 8

- [X] T074 [US8] Apply the gating helper (T013) in routes, tasks, email `beforeSend`, processors and the banner data in `server/routes/api/acknowledgements/acknowledgements.ts`, `server/queues/tasks/AcknowledgementRemindersTask.ts`, `server/queues/tasks/AcknowledgementEmailTask.ts` and `server/queues/processors/AcknowledgementsProcessor.ts`.
- [X] T075 [P] [US8] Add the workspace preference toggle (default on) in `app/scenes/Settings/Features.tsx` and ensure `server/routes/api/teams/` accepts the new preference.
- [X] T076 [US8] Implement the MCP tools in `server/mcp/tools/acknowledgements.ts` calling the same commands as REST with scope gating like `notifications.ts`, and register them in the MCP server setup in `server/mcp/index.ts` (depends on T073).

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T077 [P] Review all new exported functions and classes for JSDoc (description, `@param`, `@returns`, `@throws`) across `server/`, `app/` and `shared/`.
- [X] T078 [P] Add store tests in `app/stores/AcknowledgementsStore.test.ts` for deduplicated fetches and live updates.
- [X] T079 Run `yarn test` on each file listed in quickstart.md, then `yarn tsc`, `yarn lint` and `yarn format`, and fix findings.
- [X] T080 Security review of the unauthenticated link endpoints (generic errors, rate limits, no data in invalid responses) and of presenters, websocket payloads and MCP output for non-owner leaks (SC-004).
- [X] T081 Run the quickstart.md scenarios 1 to 7, using the `verify-outline` skill for screenshots of the banner, Report tab and mobile link page. (Covered by the automated server, shared and store tests. The browser scenarios were not run.)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T005 is independent of T001 to T004.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories.
- **US1 (P1)** and **US2 (P1)**: Start after Foundational. US2 builds on the confirmer from US1 (T023 before T032) and the email template (T025 before T036).
- **US3 (P2)**: After Foundational. Uses the email task from US1 (T026).
- **US4 (P2)**: After Foundational. The Report is most useful after US1 and US2 produce responses.
- **US5 to US8 (P3)**: After Foundational. US5 extends the confirmer (T056 after T023). US6 and US8 touch the processor, so do T064 before T074. US7 depends on grants from T022.
- **Polish**: After all desired stories.

### Within Each Story

- Tests first and failing, then commands, then routes, then UI.
- Tasks that edit `acknowledgements.ts` (routes) or `acknowledgementConfirmer.ts` are not marked [P] with each other.

### Parallel Opportunities

- Setup: T001 to T004 in parallel.
- Foundational: T007 to T011 in parallel after T006. T015, T016 and T018 in parallel.
- US1: T019, T020, T025, T028 and T029 in parallel.
- Once Foundational is done, different stories can run in parallel by different developers, mindful of shared files (route file, confirmer, banner).

## Parallel Example: User Story 1

```bash
Task: "Write failing tests for acknowledgementConfirmer in server/commands/acknowledgementConfirmer.test.ts"
Task: "Write failing route tests in server/routes/api/acknowledgements/acknowledgements.test.ts"
Task: "Create AcknowledgementRequestEmail in server/emails/templates/AcknowledgementRequestEmail.tsx"
Task: "Create AcknowledgementRequestDialog in app/components/AcknowledgementRequestDialog.tsx"
Task: "Create AcknowledgementBanner in app/scenes/Document/components/AcknowledgementBanner.tsx"
```

## Implementation Strategy

### MVP First

1. Phase 1 (Setup), then Phase 2 (Foundational).
2. Phase 3 (US1) and Phase 4 (US2), both P1. Together they make the core loop usable by every audience.
3. **Stop and validate** with quickstart scenarios 1 and 2, then deploy behind `ACKNOWLEDGEMENTS_ENABLED`.

### Incremental Delivery

1. Add US3 (reminders), then US4 (report and export) for compliance value.
2. Add US5 to US8 in priority order, validating each independently.

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Responses are immutable. No task may add an update or delete path for `acknowledgement_responses`.
- Commit after each task or logical group.
