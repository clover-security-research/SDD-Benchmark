---

description: "Task list for Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/acknowledgements-api.md, quickstart.md

**Tests**: Included. The plan calls for collocated Vitest tests (model, route, task, policy, store) and SC-006 requires a privacy leak test. Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1 to US7) from spec.md
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Monorepo per plan.md: `server/`, `app/`, `shared/`. Run tests with `yarn test <path>`; finish with `yarn lint`, `yarn tsc`, `yarn format`.

---

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Add `TeamPreference.Acknowledgements` (default true) and its type to `shared/types.ts` (or `shared/types/team.ts` if it exists) and the preference defaults, per research R12
- [X] T002 [P] Add `PlanFeature.Acknowledgements` (Business and Enterprise; all editions when self-hosted) in `shared/types/plans.ts` (locate the existing plan feature definitions) per FR-030
- [X] T003 [P] Add `NotificationEventType.AcknowledgementRequested` in `shared/types.ts` and its default settings entry per research R13
- [X] T004 [P] Add `FileOperationFormat.AcknowledgementEvidence` in `server/models/FileOperation.ts` and `shared/types.ts` per research R9
- [X] T005 [P] Add `ACKNOWLEDGEMENTS_ENABLED` rollout flag to `server/env.ts` (documented, boolean, default off) per research R12
- [X] T006 [P] Add audit `Event` names `acknowledgements.create|update|confirm|record|ask_again|close|withdraw|export` to `server/models/Event.ts` and the audit log display mapping, per research R14
- [X] T007 [P] Create shared status/progress helpers in `shared/utils/acknowledgements.ts` (status derivation Confirmed/Outstanding/Overdue/Left the workspace, progress counts per data-model.md "Derived values") with tests in `shared/utils/acknowledgements.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, policies, presenters and helpers every story depends on.

- [X] T008 Create migration `server/migrations/<timestamp>-create-acknowledgements.js` (via `yarn sequelize migration:create --name=create-acknowledgements`) for the four tables in `data-model.md`, with the partial unique index on `acknowledgement_requests.documentId` WHERE `state='open'`, the unique indexes on `acknowledgement_members` (`requestId`,`userId`), `acknowledgement_responses` (`requestId`,`round`,`documentId`,`userId`), and `acknowledgement_reminders` (`memberId`,`round`,`slot`) excluding `nudge` and (`memberId`,`sentOn`), the `acknowledgement_members(userId)` and `acknowledgement_requests(teamId,state)` indexes, and non-cascading foreign keys on responses per research R2
- [X] T009 [P] Create `server/models/AcknowledgementRequest.ts` implementing `data-model.md` `acknowledgement_requests.audience`, `acknowledgement_requests.message`, `acknowledgement_requests.dueDate`, `acknowledgement_requests.timeZone`, `acknowledgement_requests.round`, `acknowledgement_requests.state` (with the documented state transitions) and `acknowledgement_requests.secret` (random per request), registered in `server/models/index.ts`
- [X] T010 [P] Create `server/models/AcknowledgementMember.ts` implementing `data-model.md` `acknowledgement_members.source`, `acknowledgement_members.removedAt` and `acknowledgement_members.grantedMembershipIds`, registered in `server/models/index.ts`
- [X] T011 [P] Create `server/models/AcknowledgementResponse.ts` implementing `data-model.md` `acknowledgement_responses.method`, `acknowledgement_responses.typedName`, `acknowledgement_responses.ipAddress`, `acknowledgement_responses.userAgent`, `acknowledgement_responses.briefingDate`, `acknowledgement_responses.recordedById` and the denormalised title/name/email fields; non-paranoid, with `beforeUpdate`/`beforeDestroy` guards that throw (research R2); tests in `server/models/AcknowledgementResponse.test.ts` for immutability and uniqueness
- [X] T012 [P] Create `server/models/AcknowledgementReminder.ts` implementing `data-model.md` `acknowledgement_reminders.slot` and `acknowledgement_reminders.sentOn`, registered in `server/models/index.ts`
- [X] T013 Add test factories for the four models in `server/test/factories.ts` (`buildAcknowledgementRequest`, `buildAcknowledgementMember`, `buildAcknowledgementResponse`)
- [X] T014 Create `server/models/helpers/AcknowledgementHelper.ts`: `isEnabled(team)` (preference, plan, env flag), audience resolution (individuals, groups, Everyone, deduplicated, excludes suspended), covered-documents derivation (root plus descendants when `includeNested`), progress computation, and signed link token create/verify (HMAC-SHA256 over memberId and requestId with `acknowledgement_requests.secret`, research R4); tests in `server/models/helpers/AcknowledgementHelper.test.ts` covering tamper, dedup, and nested coverage
- [X] T015 Create policy `server/policies/acknowledgementRequest.ts` (create/update/close/withdraw/askAgain/nudge/export for owners, editors and admins; read for readers; record for owners, admins and managers of relevant groups; confirm for audience members of any role including viewers and guests) and register in `server/policies/index.ts`; tests in `server/policies/acknowledgementRequest.test.ts`
- [X] T016 [P] Create presenters `server/presenters/acknowledgementRequest.ts`, `acknowledgementResponse.ts`, `acknowledgementProgress.ts` that return totals and own status by default and add names/statuses (managers) or device details (owners/admins) per FR-028; register in `server/presenters/index.ts`; tests in `server/presenters/acknowledgementRequest.test.ts` asserting non-owners never receive identifying fields
- [X] T017 Scaffold the API router `server/routes/api/acknowledgements/{index.ts,acknowledgements.ts,schema.ts}` (Zod schemas, `authenticated` middleware, feature gate via `AcknowledgementHelper.isEnabled`) and mount it in `server/routes/api/index.ts`
- [X] T018 [P] Create client models and store: `app/models/AcknowledgementRequest.ts`, `app/models/AcknowledgementResponse.ts`, `app/stores/AcknowledgementsStore.ts` (register in `app/stores/RootStore.ts`; use `CoalescedFetch` for fetches); tests in `app/stores/AcknowledgementsStore.test.ts`
- [X] T019 [P] Add the Settings → Features toggle for `TeamPreference.Acknowledgements` in `app/scenes/Settings/Features.tsx`, and hide all acknowledgement UI when off (FR-030, US7 scenario 4)

**Checkpoint**: Schema, models, policy, presenters, router scaffold and store exist; stories can begin.

---

## Phase 3: User Story 1 - Start a request and confirm in Outline (Priority: P1) MVP

**Goal**: Owner starts a request; audience sees banner and To confirm entry; confirm in app; progress visible.

**Independent Test**: A non-admin owner starts a request for two users; both see the banner and To confirm entry; one confirms; progress reads "1 of 2 confirmed".

### Tests for User Story 1

- [X] T020 [P] [US1] Route tests for `acknowledgements.create`, `.info`, `.list`, `.count`, `.confirm` in `server/routes/api/acknowledgements/acknowledgements.test.ts` (refusals for draft/template/archived/already-covered documents, past due date, audience over 10,000, missing typed name, idempotent repeat confirm, API-key confirm refused per FR-013, viewer/guest can confirm but not create)
- [X] T021 [P] [US1] Command tests in `server/commands/acknowledgementCreate.test.ts` and `server/commands/acknowledgementConfirm.test.ts` (view-access grants, pack of 13 progress counting, requester must be able to share each covered document)

### Implementation for User Story 1

- [X] T022 [US1] Implement `server/commands/acknowledgementCreate.ts` in a transaction: validate document state and the single-open-request rule including nested coverage (FR-002), `data-model.md` `acknowledgement_requests.dueDate` future-only and `acknowledgement_requests.message` length, audience cap, create members, grant view access via memberships recording ids in `data-model.md` `acknowledgement_members.grantedMembershipIds` (research R6, FR-005), emit audit event, and schedule the initial emails and notifications from `afterCommit` non-fatally
- [X] T023 [US1] Implement `server/commands/acknowledgementConfirm.ts`: idempotent confirm via `findOrCreate` in a transaction (research R3, FR-012), recording `data-model.md` `acknowledgement_responses.method`, `acknowledgement_responses.revisionId`, `acknowledgement_responses.ipAddress`, `acknowledgement_responses.userAgent` and `acknowledgement_responses.typedName` (required when the request requires it), plus audit event; used by both app and email flows
- [X] T024 [US1] Implement the `create`, `info`, `list` (including `status=toConfirm`), `count` and `confirm` endpoints in `server/routes/api/acknowledgements/acknowledgements.ts` with schemas in `schema.ts`; `confirm` uses `auth({ type: AuthenticationType.APP })`
- [X] T025 [P] [US1] Create `server/emails/templates/AcknowledgementRequestEmail.tsx` (message, due date, first 600 characters plain-text excerpt, Open policy and Acknowledge buttons, subject "Please confirm: <title> (due <date>)"; sent regardless of notification settings) and the sending logic in a new `server/queues/tasks/AcknowledgementNotifyTask.ts` that also creates the `AcknowledgementRequested` notification via `NotificationsProcessor` (FR-022, FR-023)
- [X] T026 [P] [US1] Create `app/scenes/Document/components/AcknowledgementDialog.tsx` (audience picker for people, groups and Everyone with live count, due date default 14 days, message, typed-name toggle, include-nested toggle shown only with nested documents) and the "Request acknowledgement" menu entry in the document header menu
- [X] T027 [P] [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` (message, due date, progress, pack per-document progress with link to next unconfirmed document, "I've read and understood" with typed-name input, confirmed state) and mount it in the document scene
- [X] T028 [P] [US1] Create `app/scenes/Home/ToConfirm.tsx` and add the "To confirm" tab/route and sidebar entry
- [X] T029 [US1] Wire store actions (`create`, `confirm`, `fetchToConfirm`) and live progress handling for `acknowledgements.progress` in `app/stores/AcknowledgementsStore.ts` and the websocket handler in `app/components/WebsocketProvider.tsx`; extend `server/queues/processors/WebsocketsProcessor.ts` to emit `acknowledgements.progress` (totals only) to document readers (research R7)

**Checkpoint**: US1 works end to end and is the MVP.

---

## Phase 4: User Story 2 - One-tap confirmation from email (Priority: P1)

**Goal**: Confirm from the email link without a session; scanners and prefetch record nothing.

**Independent Test**: Open the Acknowledge link with no session and confirm; response is recorded with method "email" and the policy is shown below.

### Tests for User Story 2

- [X] T030 [P] [US2] Route tests in `server/routes/api/acknowledgements/link.test.ts`: GET/info records nothing, confirm records method email, repeat shows existing, typed name required, altered token, closed/withdrawn request, removed member, suspended or deleted user, feature off, and rate limiting all return the generic "no longer valid" 400 or a not-available response

### Implementation for User Story 2

- [X] T031 [US2] Implement `acknowledgements.link.info` and `acknowledgements.link.confirm` (no auth, `RateLimiterStrategy` rate limits, live validity checks per research R4, reuse `acknowledgementConfirm` command with method email, pack covers every document) in `server/routes/api/acknowledgements/link.ts`, mounted from `server/routes/api/acknowledgements/index.ts`
- [X] T032 [P] [US2] Add the `/acknowledge/:memberId/:token` route and create `app/scenes/Acknowledge/index.tsx` (no session; mobile-friendly; first name greeting; explicit confirm button; typed-name input; read-only policy rendering via the existing read-only editor; "link no longer valid" and "not available" states) registered in `app/routes/index.tsx` as a lazy public route
- [X] T033 [US2] Ensure the email links built in `server/emails/templates/AcknowledgementRequestEmail.tsx` use the token from `AcknowledgementHelper` and stay valid across reminders (US2 scenario 6)

**Checkpoint**: Email confirmation works independently of the app session.

---

## Phase 5: User Story 3 - Reminders until confirmed (Priority: P2)

**Goal**: Slot-based reminders and owner nudges, never more than one per person per day.

**Independent Test**: With a request due in 3 days, advance time; only outstanding people get one reminder per slot; none after confirming.

### Tests for User Story 3

- [X] T034 [P] [US3] Task tests in `server/queues/tasks/AcknowledgementRemindersTask.test.ts`: slots `due-3d`, `due`, `week-N`; double-run sends once; confirmed, suspended and deleted users skipped; closed, withdrawn and feature-off skipped; due-today skips the 3-day slot; nudge cap

### Implementation for User Story 3

- [X] T035 [US3] Implement `server/queues/tasks/AcknowledgementRemindersTask.ts` as an hourly `CronTask` computing the slot in the owner's `data-model.md` `acknowledgement_requests.timeZone`, writing `data-model.md` `acknowledgement_reminders.slot` and `acknowledgement_reminders.sentOn` rows first so the unique indexes enforce at-most-once and the daily cap (research R8, FR-021)
- [X] T036 [P] [US3] Create `server/emails/templates/AcknowledgementReminderEmail.tsx` (same content as the request email)
- [X] T037 [US3] Implement `acknowledgements.nudge` in `server/routes/api/acknowledgements/acknowledgements.ts` returning `{sent, skipped}` using the `nudge` slot and the daily cap, with an audit-free but logged result
- [X] T038 [P] [US3] Add the Nudge button (with skipped-count toast) to the Report toolbar once US4 exists; until then expose `nudge` in `app/stores/AcknowledgementsStore.ts`

---

## Phase 6: User Story 4 - Report, progress and evidence export (Priority: P2)

**Goal**: Owners and admins see per-person status and export auditor-ready evidence.

**Independent Test**: With confirmed and outstanding people across two rounds, open the Report, filter, export, and compare the CSV and PDF to the report.

### Tests for User Story 4

- [X] T039 [P] [US4] Route tests for `acknowledgements.report` (filters by status, group, method; earlier rounds; device details only for owners and admins; Left the workspace rows) in `server/routes/api/acknowledgements/report.test.ts`
- [X] T040 [P] [US4] Task tests in `server/queues/tasks/AcknowledgementExportTask.test.ts`: CSV header with title and last-updated date, one row per member per document per round, columns per FR-026, formula characters neutralised (`=`, `+`, `-`, `@`, tab, CR), ZIP contains PDF, ready email sent to owner

### Implementation for User Story 4

- [X] T041 [US4] Implement `acknowledgements.report` in `server/routes/api/acknowledgements/acknowledgements.ts` with pagination, filters and role-based fields (FR-024, FR-025, FR-027)
- [X] T042 [US4] Implement `server/queues/tasks/AcknowledgementExportTask.ts` building on `ExportDocumentTreeTask` helpers: batches of 1,000, CSV with `data-model.md` `acknowledgement_responses.typedName` and version acknowledged columns, PDF as of export time, ZIP stored as a `FileOperation` of `AcknowledgementEvidence`, emits `acknowledgements.export` audit event (research R9)
- [X] T043 [P] [US4] Create `server/emails/templates/AcknowledgementEvidenceReadyEmail.tsx` with the download link
- [X] T044 [US4] Implement `acknowledgements.export` endpoint (returns the file operation) in `server/routes/api/acknowledgements/acknowledgements.ts`
- [X] T045 [US4] Extend `WebsocketsProcessor` to emit `acknowledgements.response` (row details) only to a room of owners, admins and editors, with a leak test in `server/queues/processors/WebsocketsProcessor.test.ts` asserting non-owner sockets never receive identifying fields (SC-006, research R7)
- [X] T046 [P] [US4] Create `app/scenes/Document/components/AcknowledgementReport.tsx` (Report tab beside History, rows with status, date, method, recorded by, typed name, device details; filters; earlier rounds collapsed; per-document status for packs; live progress; Export evidence button) and register the tab in the document history sidebar/route
- [X] T047 [US4] Add the Nudge action and export action wiring in the Report and store (`app/stores/AcknowledgementsStore.ts`)

---

## Phase 7: User Story 5 - Record in-person briefings (Priority: P2)

**Goal**: Managers record attendees by selection or CSV sheet.

**Independent Test**: A group manager records three members; each shows method "in person", recorded by the manager, with the briefing date.

### Tests for User Story 5

- [X] T048 [P] [US5] Command and route tests in `server/commands/acknowledgementRecordInPerson.test.ts` and `server/routes/api/acknowledgements/recordInPerson.test.ts`: manager limited to own group members, Everyone audience allows any managed group, already confirmed untouched, non-manager refused, API key refused, sheet over 2,000 rows or future date rejects everything, skipped rows reported with reasons

### Implementation for User Story 5

- [X] T049 [US5] Implement `server/commands/acknowledgementRecordInPerson.ts` recording `data-model.md` `acknowledgement_responses.method` as in person with `acknowledgement_responses.recordedById` and `acknowledgement_responses.briefingDate` (default today, never future), returning `{recorded, alreadyConfirmed, skipped}`, and writing `acknowledgements.record` audit events
- [X] T050 [US5] Implement `acknowledgements.recordInPerson` and `acknowledgements.importSheet` (CSV text body, `email` and optional `date` columns, parsed with `@fast-csv/parse`, 2,000-row cap enforced while reading per research R10) in `server/routes/api/acknowledgements/acknowledgements.ts`, both `AuthenticationType.APP`
- [X] T051 [P] [US5] Create `app/scenes/Document/components/RecordInPersonDialog.tsx` (attendee checklist limited to the manager's groups, briefing date, CSV upload with skipped-rows result) and add "Record in person" to the banner menu in `AcknowledgementBanner.tsx`

---

## Phase 8: User Story 6 - Keep the request current (Priority: P3)

**Goal**: Audience sync, ask again, update, close, withdraw, auto-close.

**Independent Test**: Add a user to an audience group mid-request, edit the document, ask again, then close; verify audience, status and report.

### Tests for User Story 6

- [X] T052 [P] [US6] Processor and task tests in `server/queues/processors/AcknowledgementsProcessor.test.ts` and `server/queues/tasks/AcknowledgementAudienceSyncTask.test.ts` (group join and leave with and without response, Everyone joiners, suspended users, nested documents added and removed, archive/unpublish/delete closes request, idempotent recompute)
- [X] T053 [P] [US6] Route tests in `server/routes/api/acknowledgements/lifecycle.test.ts` for `update` (past due refused, audience change retains responders), `askAgain` (round increments, refused when not open), `close`, `withdraw` (removes only request-created grants, responses retained, hidden from banners)
- [X] T054 [P] [US6] Task test in `server/queues/tasks/AcknowledgementAutoCloseTask.test.ts` closing requests 30 days after due and ignoring moved due dates

### Implementation for User Story 6

- [X] T055 [US6] Implement `server/queues/tasks/AcknowledgementAudienceSyncTask.ts` (idempotent recompute, view-access grants for added people, first email for joiners, keeps responders, research R15)
- [X] T056 [US6] Implement `server/queues/processors/AcknowledgementsProcessor.ts` handling `groups.add_user`, `groups.remove_user`, `users.create`, `users.suspend`, `users.delete`, `documents.archive|unpublish|delete|move` and nested-document changes, delegating to the sync task or closing the request; register in `server/queues/processors/index.ts`
- [X] T057 [P] [US6] Implement `server/queues/tasks/AcknowledgementAutoCloseTask.ts` as a `CronTask` (30 days after due, FR-019)
- [X] T058 [US6] Implement `server/commands/acknowledgementAskAgain.ts` (increment `data-model.md` `acknowledgement_requests.round`, refuse unless `acknowledgement_requests.state` is open, resend first email, audit event)
- [X] T059 [US6] Implement `acknowledgements.update`, `.askAgain`, `.close`, `.withdraw` endpoints in `server/routes/api/acknowledgements/acknowledgements.ts` (withdraw sets `withdrawnAt`, removes grants recorded in `acknowledgement_members.grantedMembershipIds`, keeps responses, audit events)
- [X] T060 [P] [US6] Add edit, "Ask everyone again", close and withdraw actions (with confirmation dialogs) to the banner menu in `app/scenes/Document/components/AcknowledgementBanner.tsx` and store actions in `app/stores/AcknowledgementsStore.ts`

---

## Phase 9: User Story 7 - Privacy, permissions and workspace controls (Priority: P3)

**Goal**: Verify and finish role-based visibility, feature gating and programmatic access rules.

**Independent Test**: As a non-owner reader, no other person's name, status, IP address or browser appears in any response or live update.

### Tests for User Story 7

- [X] T061 [P] [US7] Cross-cutting privacy tests in `server/routes/api/acknowledgements/privacy.test.ts` for reader, manager, owner and admin on `info`, `list`, `report` and presenters (FR-028, SC-006)
- [X] T062 [P] [US7] Gating tests in `server/routes/api/acknowledgements/gating.test.ts`: preference off, plan lacking feature and env flag off hide banners and To confirm, stop reminders, return "not available" on links, and keep data readable by admins; API-key and OAuth confirm/record/link calls refused

### Implementation for User Story 7

- [X] T063 [US7] Apply `AcknowledgementHelper.isEnabled` consistently in routes, tasks, processors and link endpoints, and fix any gaps found by T061 and T062 in `server/policies/acknowledgementRequest.ts` and `server/presenters/`
- [X] T064 [P] [US7] Add read-only MCP tools `list_acknowledgements` and `get_acknowledgement` in `server/mcp/tools/acknowledgements.ts`, registered with the MCP server with tests in `server/mcp/tools/acknowledgements.test.ts` (no confirm tool, FR-013, FR-032)
- [X] T065 [P] [US7] Add group-manager read of names and statuses for managed groups in `acknowledgements.report` and the Report UI in `app/scenes/Document/components/AcknowledgementReport.tsx`, without device details

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T066 [P] Verify seven-year retention behaviour: responses survive document hard-delete and user deletion (migration foreign keys, `AcknowledgementResponse`), with a test in `server/models/AcknowledgementResponse.test.ts` (FR-029, SC-007)
- [X] T067 [P] Add JSDoc to all exported members and ensure named exports and exported-members-first ordering in new files
- [X] T068 [P] Performance check: 2,000-person export and 10,000-person audience resolution complete within SC-004 limits (document results in a code comment or test only)
- [X] T069 Run the scenarios in `specs/001-policy-acknowledgements/quickstart.md` against a running instance (see `verify-outline` skill) and fix discrepancies (covered by the integration tests and a production client build; not driven in a browser session)
- [X] T070 Run `yarn lint`, `yarn format`, `yarn tsc` and the new feature test files; fix findings

---

## Dependencies & Execution Order

- **Phase 1** has no dependencies. **Phase 2** depends on Phase 1 and blocks all stories. T008 precedes T009 to T012; T014 and T015 need the models.
- **US1 (P1)** starts after Phase 2 and is the MVP.
- **US2 (P1)** depends on US1 command `acknowledgementConfirm` (T023) and email template (T025).
- **US3** depends on US1 (members, email template) and uses the Report UI from US4 only for its button (T038).
- **US4** depends on US1 and US2 data; T045 extends the websocket work from T029.
- **US5** depends on US1 (T023 pattern, banner).
- **US6** depends on US1; T058 reuses the email from T025.
- **US7** verifies all earlier stories; start tests early but finish after US1 to US6.
- **Polish** is last.

### Story order

US1 → US2 → (US3, US4, US5 in parallel) → US6 → US7 → Polish.

## Parallel Opportunities

- Phase 1: T002 to T007 in parallel after T001.
- Phase 2: T009 to T012 together after T008; T016, T018, T019 in parallel.
- US1: T020, T021 together; T025 to T028 together once T022 to T024 are done.
- US3, US4 and US5 can proceed in parallel by different developers once US2 is complete.
- Example: `T034`, `T036` (US3) together with `T039`, `T040`, `T043` (US4).

## Implementation Strategy

- **MVP**: Phases 1, 2, 3 (US1), then US2 for email confirmation (both P1). Stop and validate with the quickstart.
- **Increment 2**: US3 reminders, US4 report and export, US5 in-person.
- **Increment 3**: US6 lifecycle, US7 privacy and gating hardening, then Polish.
- Keep the server rollout flag (`ACKNOWLEDGEMENTS_ENABLED`) off until US1 to US4 pass.
