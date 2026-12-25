---

description: "Task list for Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/ (api.md, email-confirmation.md, realtime.md, evidence-export.md), quickstart.md

**Tests**: Included. The plan and quickstart list automated checks (uniqueness under concurrency, no per-person leakage, GET never records, reminders once per slot) and AGENTS.md requires tests for business logic. Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Grouped by user story. Paths are relative to the repository root. Field constraints are cited as `data-model.md Entity.field` and are not restated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Maps to a user story in spec.md (US1–US8)

## Conventions for every task

- Follow AGENTS.md: exported members at top, named exports, JSDoc on exports, no `any`, curly braces on every `if`, `handle*` event handlers, no new translation strings added manually.
- Per-person data (status, IP, user agent) is only ever emitted through presenters/payloads gated by the `readReport` policy (FR-024).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, flags and dependency

- [X] T001 [P] Create enums (request status, closed reason, response method, audience source, reminder status, person status, confirmation state) in `shared/types/acknowledgements.ts`, matching the enum values in `data-model.md` (AcknowledgementRequest.status, AcknowledgementRequest.closedReason, Acknowledgement.method, AcknowledgementAudienceMember.source, AcknowledgementReminder.status)
- [X] T002 [P] Add `TeamPreference.PolicyAcknowledgements` (default true) in `shared/types/team.ts` and its default in the team preference defaults used by `server/models/Team.ts`
- [X] T003 [P] Add `PlanFeature.PolicyAcknowledgements` in `shared/types/plans.ts` and confirm Business/Enterprise include it and Community/Standard/Legacy do not in `shared/utils/PlanHelper.ts`
- [X] T004 [P] Add `POLICY_ACKNOWLEDGEMENTS_ENABLED` boolean env (default true) with JSDoc in `server/env.ts`
- [X] T005 [P] Add `NotificationEventType.AcknowledgementRequested` in `shared/types.ts` and its default in the notification settings defaults
- [X] T006 Add the `pdfkit` dependency (and types if needed) with `yarn add pdfkit` / `yarn add -D @types/pdfkit`, updating `package.json` and `yarn.lock`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policy, helpers, audit events and plan gating needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Generate the migration with `yarn sequelize migration:create --name=create-acknowledgements`, then create `acknowledgement_requests`, `acknowledgement_audience_members`, `acknowledgements`, `acknowledgement_reminders` with all fields, nullable SET NULL foreign keys, partial unique index on open request per document, unique and secondary indexes exactly as in `data-model.md` (all four entities); extend the `FileOperation` format type/enum with `acknowledgements` if it is a DB enum, in `server/migrations/<timestamp>-create-acknowledgements.js`
- [X] T008 [P] Create `AcknowledgementRequest` model with validations for `data-model.md` AcknowledgementRequest.message, AcknowledgementRequest.dueDate, AcknowledgementRequest.status, AcknowledgementRequest.closedReason, AcknowledgementRequest.round and AcknowledgementRequest.audience (replace wholesale, never mutate) in `server/models/AcknowledgementRequest.ts`
- [X] T009 [P] Create `AcknowledgementAudienceMember` model with `data-model.md` AcknowledgementAudienceMember.source, AcknowledgementAudienceMember.grantedMembershipIds (replace, never mutate) and snapshot fields in `server/models/AcknowledgementAudienceMember.ts`
- [X] T010 [P] Create immutable `Acknowledgement` model: `BeforeUpdate`/`BeforeDestroy`/`BeforeBulkUpdate`/`BeforeBulkDestroy` hooks throw; validations for `data-model.md` Acknowledgement.typedName, Acknowledgement.userAgent and Acknowledgement.method; snapshot columns; no `updatedAt` in `server/models/Acknowledgement.ts`
- [X] T011 [P] Create `AcknowledgementReminder` model for `data-model.md` AcknowledgementReminder.slotKey, AcknowledgementReminder.sentOn and AcknowledgementReminder.status in `server/models/AcknowledgementReminder.ts`
- [X] T012 Register the four models and associations (Team, Document, User, Request→AudienceMember/Acknowledgement/Reminder) in `server/models/index.ts` and add inverse associations to `server/models/Document.ts`, `server/models/User.ts`, `server/models/Team.ts` (depends on T008–T011)
- [X] T013 [P] Add model factories (`buildAcknowledgementRequest`, `buildAudienceMember`, `buildAcknowledgement`) in `server/test/factories.ts`
- [X] T014 [P] Implement pure helpers (reminder slot calculation for T-3/T0/weekly in a given time zone, one-per-day logic, progress maths, person status derivation) with JSDoc in `shared/utils/acknowledgements.ts` and unit tests in `shared/utils/acknowledgements.test.ts`
- [X] T015 Implement `AcknowledgementHelper` (audience resolution from user/group/Everyone with dedupe, exclusion of suspended/deleted users, 10,000 cap and non-empty rule; covered-documents resolution including nested via `findAllChildDocumentIds`; person-status computation; token sign/verify with HMAC-SHA256 and `safeEqual` per `contracts/email-confirmation.md`; feature-enabled check combining plan, env and team preference) in `server/models/helpers/AcknowledgementHelper.ts` (depends on T012, T001)
- [X] T016 [P] Unit tests for `AcknowledgementHelper` (dedupe across sources, cap, empty, token tamper/foreign token, Everyone excludes suspended) in `server/models/helpers/AcknowledgementHelper.test.ts` (depends on T015)
- [X] T017 [P] Model tests: immutability hooks block update/destroy/bulk, unique `(requestId, round, userId, documentId)`, partial unique open request per document, survives document/user deletion (SC-008) in `server/models/Acknowledgement.test.ts` and `server/models/AcknowledgementRequest.test.ts` (depends on T012, T013)
- [X] T018 Implement the `acknowledgementRequest` cancan policy (abilities `read`, `readReport`, `export`, `nudge`, `update`, `close`, `withdraw`, `confirm`, `record`, `retrieve` per R11; feature gate per R13) in `server/policies/acknowledgementRequest.ts` and register it in `server/policies/index.ts`, with `server/policies/acknowledgementRequest.test.ts` (depends on T015)
- [X] T019 [P] Implement presenters `presentAcknowledgementRequest` (manager vs non-manager visibility shape, never per-person data for non-managers) and `presentAcknowledgement` in `server/presenters/acknowledgementRequest.ts` and `server/presenters/acknowledgement.ts`, export from `server/presenters/index.ts`, with tests asserting payload keys per viewer type
- [X] T020 [P] Add audit event names (`acknowledgementRequests.create|update|ask_again|close|withdraw|export`, `acknowledgements.confirm`, `acknowledgements.record`) to the event types in `server/models/Event.ts` and the audit log event list in `shared/types.ts` / `app/` audit log scene per R16
- [X] T021 Scaffold the `acknowledgementRequests` router with feature-gate middleware, `AuthenticationType` per endpoint (APP for management; API allowed for `list`, `info`, `confirm`), and register it in `server/routes/api/index.ts`; create `server/routes/api/acknowledgementRequests/index.ts`, `acknowledgementRequests.ts`, `schema.ts` (depends on T018, T019)
- [X] T022 [P] Frontend models and store: `app/models/AcknowledgementRequest.ts`, `app/models/Acknowledgement.ts`, `app/stores/AcknowledgementRequestsStore.ts` using `CoalescedFetch`/`KeyedCoalescedFetch`, register in `app/stores/RootStore.ts` and `app/models/index.ts`

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Start a request and confirm in the app (Priority: P1) 🎯 MVP

**Goal**: Owners start a request on a published document; audience members see a banner and "To confirm" entry and confirm in the app.

**Independent Test**: As an editor start a request to two users; as one, see banner and To confirm, confirm, verify banner changes and entry disappears; a repeat confirm returns the existing response.

### Tests for User Story 1

- [X] T023 [P] [US1] API tests for `preview`, `create` (draft/template/archived/open-request/past-due/empty/over-cap refused; viewer cannot create), `info`, `list` (including `mine`), `confirm` (typed name required, idempotent, concurrent confirms yield one row, cannot confirm for others) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`
- [X] T024 [P] [US1] Command tests for creator (access grants recorded in grantedMembershipIds before notify, one open request) and confirmer (race → existing row, version recorded) in `server/commands/acknowledgementRequestCreator.test.ts` and `server/commands/acknowledgementConfirmer.test.ts`

### Implementation for User Story 1

- [X] T025 [US1] Implement `acknowledgementRequestCreator` (transaction; validate per `data-model.md` AcknowledgementRequest.dueDate and AcknowledgementRequest.message; materialize audience members; catch open-request unique violation and return a validation error naming the open request; record audit event) in `server/commands/acknowledgementRequestCreator.ts`
- [X] T026 [US1] Implement access-grant logic (create `UserMembership` Read rows only where the user cannot already open each covered document, store ids via `data-model.md` AcknowledgementAudienceMember.grantedMembershipIds, include nested documents) in `server/models/helpers/AcknowledgementHelper.ts` or `server/commands/acknowledgementAccessGranter.ts` (depends on T025)
- [X] T027 [US1] Implement `acknowledgementConfirmer` (shared by app and email paths: audience-member check, typed name rule from `data-model.md` AcknowledgementRequest.requireTypedName, revision snapshot, IP via `normalizeIp`, user agent truncated per `data-model.md` Acknowledgement.userAgent, insert-or-return-existing on unique violation, audit event only on new row) in `server/commands/acknowledgementConfirmer.ts`
- [X] T028 [US1] Implement `AcknowledgementAudienceTask` (grants access first, then queues the first email and in-app notification per audience member, sets `data-model.md` AcknowledgementAudienceMember.firstEmailSentAt, uses `afterCommit` non-fatal scheduling) in `server/queues/tasks/AcknowledgementAudienceTask.ts`
- [X] T029 [P] [US1] Create `AcknowledgementRequestEmail` template (request and reminder variants, subject "Please confirm: <title> (due <date>)", 600-character excerpt, Open policy and Acknowledge buttons, Transactional category, `beforeSend` re-checks request open, preference, recipient outstanding and active) in `server/emails/templates/AcknowledgementRequestEmail.tsx` with a template test calling the send path directly
- [X] T030 [US1] Wire in-app/chat notification for `AcknowledgementRequested` through the existing notification pipeline and bypass duplicate email delivery in `server/queues/processors/EmailsProcessor.ts` and `server/queues/processors/NotificationsProcessor.ts` (depends on T005, T029)
- [X] T031 [US1] Implement `preview`, `create`, `info`, `list`, `confirm` handlers with Zod schemas, rate limits and presenters in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts` (depends on T025, T027)
- [X] T032 [P] [US1] Build `AcknowledgementBanner` (observer; own status, owner message, due date in viewer time zone, progress, typed-name prompt, "N of M documents" with link to next unconfirmed for packs) in `app/scenes/Document/components/AcknowledgementBanner.tsx` and render it above content in `app/scenes/Document/components/Document.tsx` for covered documents
- [X] T033 [P] [US1] Build `AcknowledgementRequestDialog` (audience picker for users/groups/Everyone, live count via `preview`, access-grant disclosure, due date default 14 days, message, typed name, include nested) in `app/components/AcknowledgementRequestDialog.tsx`
- [X] T034 [US1] Add "Request acknowledgement" action (visible only for published, non-archived, non-template documents the user can edit and when the feature is on) in `app/actions/definitions/documents.tsx` and `app/menus/DocumentMenu.tsx` (depends on T033)
- [X] T035 [P] [US1] Build sidebar "To confirm" section and link in `app/components/Sidebar/components/ToConfirmLink.tsx` and add it to `app/components/Sidebar/App.tsx`, fed by `acknowledgementRequests.list` with `mine=true` (stable props, no whole-store scans)

**Checkpoint**: US1 independently functional — MVP

---

## Phase 4: User Story 2 - One-tap confirmation from email without signing in (Priority: P1)

**Goal**: Signed-out recipients confirm from an email link with one explicit action; loading the link never records.

**Independent Test**: Open the Acknowledge link with no session, confirm once, see method "email" in the report data; altered token reveals nothing.

### Tests for User Story 2

- [X] T036 [P] [US2] Tests for `acknowledgementConfirmations.info` and `.confirm`: GET/info records nothing, state values (`open`, `already_confirmed`, `closed`, `withdrawn`, `disabled`, `left`), typed name required, invalid/altered/foreign token uniform 404, old link works in a later round, packs record only acted-on documents, headers `Cache-Control: no-store`/`X-Robots-Tag`/`Referrer-Policy` in `server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.test.ts`

### Implementation for User Story 2

- [X] T037 [US2] Implement unauthenticated token-gated router (`info`, `confirm`) reusing `acknowledgementConfirmer` with method `email`, `rateLimiter(RateLimiterStrategy.TwentyFivePerMinute)`, CSRF exemption and response headers per `contracts/email-confirmation.md` in `server/routes/api/acknowledgementConfirmations/index.ts`, `acknowledgementConfirmations.ts`, `schema.ts`; register in `server/routes/api/index.ts`
- [X] T038 [US2] Serve the SPA shell for `/acknowledge/:token` without recording anything and without a session requirement in `server/routes/app.ts` (and any auth-redirect bypass list)
- [X] T039 [US2] Build the public confirmation scene (person name, read-only policy text per covered document, typed-name field when required, explicit confirm button per document, already-confirmed and explanatory closed/withdrawn/disabled/left states, mobile-first) in `app/scenes/Acknowledge/index.tsx` and add an unauthenticated route in `app/routes/index.tsx` (or the unauthenticated routes file)

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Follow progress and export evidence (Priority: P1)

**Goal**: Owners/admins see the Report with filters, nudge, live updates and export evidence; everyone else sees only own status and aggregate progress.

**Independent Test**: With mixed statuses open Report, filter, export, compare file to report; verify a non-owner receives no per-person data over REST or websockets.

### Tests for User Story 3

- [X] T040 [P] [US3] API tests for `report` (filters by status/group/method, earlier rounds, pagination, forbidden for non-managers and group managers), `nudge` (daily limit), `export`, and a leakage test asserting no `ip`/`userAgent`/per-person rows in any non-manager response in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`
- [X] T041 [P] [US3] `WebsocketsProcessor` tests asserting recipients and payload keys per event (`acknowledgements.progress` aggregate only, `acknowledgements.response` managers only, `acknowledgements.mine` own room) in `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T042 [P] [US3] Export task tests: ZIP contains CSV with BOM, title/date header lines, columns and round/version per `contracts/evidence-export.md`, formula-neutralized cells, earlier rounds included, left users shown, PDF present, success and failure emails in `server/queues/tasks/AcknowledgementExportTask.test.ts`

### Implementation for User Story 3

- [X] T043 [US3] Implement `report`, `nudge` and `export` handlers and schemas (nudge writes `nudge:<date>` slot rows per `data-model.md` AcknowledgementReminder.slotKey respecting one-per-day uniqueness; returns `{ sent, skipped }`) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`
- [X] T044 [P] [US3] Implement CSV builder with formula neutralization and header lines in `server/queues/tasks/AcknowledgementExportTask.ts` (or `server/models/helpers/AcknowledgementExportHelper.ts`) per `contracts/evidence-export.md`
- [X] T045 [P] [US3] Implement PDF rendering of the document text at export time with `pdfkit` from structured document content in `server/models/helpers/AcknowledgementPdfHelper.ts`
- [X] T046 [US3] Implement `AcknowledgementExportTask` (create `FileOperation` with format `acknowledgements`, build ZIP via existing `ZipHelper` patterns, store, email requester, failure path, audit event) in `server/queues/tasks/AcknowledgementExportTask.ts` (depends on T044, T045)
- [X] T047 [P] [US3] Create `AcknowledgementExportEmail` (success with signed download link, modelled on `ExportSuccessEmail`; failure variant) in `server/emails/templates/AcknowledgementExportEmail.tsx`
- [X] T048 [US3] Add realtime emission to `server/queues/processors/WebsocketsProcessor.ts`: `acknowledgements.progress` to document/team readers, `acknowledgements.response` to a policy-checked managers channel, `acknowledgements.mine` to the user room, `acknowledgementRequests.update` in non-manager shape; implement channel join check in `server/services/websockets.ts` (depends on T019)
- [X] T049 [P] [US3] Handle websocket events in `app/components/WebsocketProvider.tsx` to update the store (progress for all, rows for managers only)
- [X] T050 [US3] Build the Report tab (rows with status, time, method, recorded by, typed name, IP, browser, per-document detail; filters; collapsed "Earlier rounds"; Nudge and Export evidence buttons; live updates; paginated for 10,000 audiences) in `app/scenes/Document/components/AcknowledgementReport/` and add route `/doc/:id/acknowledgements` beside History in `app/routes/authenticated.tsx` and the document header tabs (visible only when `readReport` policy)
- [X] T051 [US3] Show aggregate progress ("212 of 260 confirmed") on banner and Report from `acknowledgements.progress` in `app/scenes/Document/components/AcknowledgementBanner.tsx`

**Checkpoint**: US1–US3 complete (all P1 stories)

---

## Phase 6: User Story 4 - Group managers record in-person briefings (Priority: P2)

**Goal**: Group managers record attendees by ticking or CSV upload, limited to their group's audience members.

**Independent Test**: As group admin record three members; upload a CSV with one unknown email; verify rejection list and over-2,000-row refusal records nothing.

### Tests for User Story 4

- [X] T052 [P] [US4] API and command tests for `record` and `recordCsv` (only manager's group members in audience, any group when Everyone, non-manager refused, unknown/not-in-group rows reported and skipped, >2,000 rows rejected with nothing recorded, already-confirmed reported, no IP/agent stored, manager cannot read the report) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/commands/acknowledgementRecorder.test.ts`

### Implementation for User Story 4

- [X] T053 [US4] Implement `acknowledgementRecorder` (method `in_person`, recorder and snapshot name, `data-model.md` Acknowledgement.briefingDate default today, idempotent per unique index, audit event `acknowledgements.record`) in `server/commands/acknowledgementRecorder.ts`
- [X] T054 [US4] Implement streaming CSV parse with `@fast-csv/parse` enforcing 1 MB and 2,000-row limits while consuming, `email` and optional `date` columns, case-insensitive email match, per-row rejection reasons in `server/commands/acknowledgementRecorder.ts` (depends on T053)
- [X] T055 [US4] Implement `record` and `recordCsv` handlers and schemas with `TwentyFivePerMinute` rate limit in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`; add the limited group-member list the manager needs without exposing report data (depends on T054)
- [X] T056 [P] [US4] Build `RecordInPersonDialog` (tick members of the manager's groups in audience, briefing date, CSV upload with rejected-rows result) in `app/components/RecordInPersonDialog.tsx` and expose the entry point to group managers in the banner/menu

---

## Phase 7: User Story 5 - Keep the audience right as things change (Priority: P2)

**Goal**: Audience tracks group/Everyone changes; owners can edit audience/due date and ask everyone again; document edits reset nothing.

**Independent Test**: Add a user to an audience group mid-request and verify banner, access and email; edit the document and verify no reset; ask again and verify new round with earlier responses preserved.

### Tests for User Story 5

- [X] T057 [P] [US5] Processor tests for `groups.add_user`, `groups.remove_user` (confirmed leaver stays), `users.create`/Everyone join, `users.suspend`/`users.delete` (left, excluded from outstanding), `documents.update` (no change, no emails), `documents.move`/`publish` (nested access grants) in `server/queues/processors/AcknowledgementsProcessor.test.ts`
- [X] T058 [P] [US5] API tests for `update` (audience replaced wholesale, removal retains responses, typed-name change applies forward only, past due refused) and `askAgain` (round + 1, everyone outstanding, first email again, earlier rounds retained, refused when closed) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`

### Implementation for User Story 5

- [X] T059 [US5] Implement `acknowledgementRequestUpdater` (row lock `LOCK.NO_KEY_UPDATE` with `of: AcknowledgementRequest`, re-resolve audience, set `removedAt`, queue audience task for additions, refuse when not open, audit event) in `server/commands/acknowledgementRequestUpdater.ts`
- [X] T060 [US5] Implement ask-again (locked round increment, `data-model.md` AcknowledgementRequest.round and AcknowledgementRequest.roundStartedAt, queue first emails) in `server/commands/acknowledgementRequestUpdater.ts` (depends on T059)
- [X] T061 [US5] Implement `AcknowledgementsProcessor` handling group, user, team and document events to keep audience in sync and queue `AcknowledgementAudienceTask`; register in `server/queues/processors/index.ts` (depends on T028)
- [X] T062 [US5] Add `update` and `askAgain` handlers and schemas in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts` (depends on T059, T060)
- [X] T063 [P] [US5] Add edit-request mode to the dialog and an "Ask everyone again" action with confirmation in `app/components/AcknowledgementRequestDialog.tsx` and the Report tab toolbar

---

## Phase 8: User Story 6 - Reminders and closing (Priority: P2)

**Goal**: Exactly-once reminders at T-3, T0 and weekly; auto-close at due + 30 days; close on archive/delete.

**Independent Test**: Run the cron task twice across each reminder point; each outstanding person gets one reminder per slot, none after confirming; request closes at the right time.

### Tests for User Story 6

- [X] T064 [P] [US6] Task tests: one reminder per slot with repeated runs, none after confirm, due-date change does not resend passed slots, preference off then on yields at most one catch-up (`skipped` rows per `data-model.md` AcknowledgementReminder.status), one per person per day including nudge, auto-close at due + 30 days in `server/queues/tasks/AcknowledgementRemindersTask.test.ts`

### Implementation for User Story 6

- [X] T065 [US6] Implement `AcknowledgementRemindersTask extends CronTask` (`TaskInterval.Hour`; slot calculation from `shared/utils/acknowledgements.ts`; insert-then-send using the unique indexes in `data-model.md` AcknowledgementReminder; workspace time zone with UTC fallback; feature-off skip and catch-up suppression; auto-close with `data-model.md` AcknowledgementRequest.closedReason `expired`; Redis lock via `Redis.ephemeralClient`) in `server/queues/tasks/AcknowledgementRemindersTask.ts`
- [X] T066 [US6] Implement `close` command and handler (manual, audit event, retains report and export) in `server/commands/acknowledgementRequestUpdater.ts` and `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` (depends on T059)
- [X] T067 [US6] Close open requests on `documents.archive`/`documents.delete` (reason `archived`/`deleted`, retain records, `CleanupDeletedDocumentsTask` leaves acknowledgement rows alone) in `server/queues/processors/AcknowledgementsProcessor.ts` and `server/queues/tasks/CleanupDeletedDocumentsTask.ts` (depends on T061)
- [X] T068 [P] [US6] Add a Close request action to the Report toolbar and show closed state (no banner) in `app/scenes/Document/components/AcknowledgementReport/` and `app/scenes/Document/components/AcknowledgementBanner.tsx`

---

## Phase 9: User Story 7 - Withdraw a request started by mistake (Priority: P3)

**Goal**: Withdraw hides the request everywhere, revokes only request-created access, retains confirmations for admins.

**Independent Test**: Request to Everyone, confirm, withdraw; no banners/report rows, only created access revoked, admin `retrieve` returns the confirmation, old email link records nothing.

### Tests for User Story 7

- [X] T069 [P] [US7] Tests for withdraw (status flip, grants revoked only if listed, pre-existing access intact, responses retained, hidden from list/banner/report, email link refuses, audit event) and admin-only `retrieve` in `server/commands/acknowledgementRequestWithdrawer.test.ts` and `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`

### Implementation for User Story 7

- [X] T070 [US7] Implement `acknowledgementRequestWithdrawer` (row lock, `withdrawn` status with `data-model.md` AcknowledgementRequest.withdrawnAt and AcknowledgementRequest.withdrawnById, destroy exactly the memberships in `data-model.md` AcknowledgementAudienceMember.grantedMembershipIds with request context, audit event) in `server/commands/acknowledgementRequestWithdrawer.ts`
- [X] T071 [US7] Add `withdraw` and admin-only `retrieve` handlers and schemas; exclude withdrawn requests from `list`/`info` for non-admins in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts` (depends on T070)
- [X] T072 [P] [US7] Add Withdraw action with destructive confirmation in the Report toolbar in `app/scenes/Document/components/AcknowledgementReport/`

---

## Phase 10: User Story 8 - Administration, plans and automation access (Priority: P3)

**Goal**: Workspace toggle, plan gating, staged rollout switch, and automation access with identical rules.

**Independent Test**: Turn the preference off: banners vanish and no emails or confirmations succeed by any path; turn on: data intact; API key can list/info/confirm but not manage.

### Tests for User Story 8

- [X] T073 [P] [US8] Tests: preference off blocks banner data, `confirm`, email confirm and reminders while data is retained; plan without feature on cloud refused, self-hosted allowed; env switch off refuses; API key allowed for `list`/`info`/`confirm` only and gets the same visibility shape in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/policies/acknowledgementRequest.test.ts`

### Implementation for User Story 8

- [X] T074 [US8] Enforce the feature gate in the policy, email `beforeSend`, confirmations endpoints, reminders task and presenters; verify one shared check in `server/models/helpers/AcknowledgementHelper.ts` is used everywhere (depends on T018)
- [X] T075 [P] [US8] Add the admin toggle for `TeamPreference.PolicyAcknowledgements` in `app/scenes/Settings/Security.tsx` and allow it in the `teams.update` preferences validation in `server/routes/api/teams/schema.ts`
- [X] T076 [P] [US8] Hide the menu action and nav entries when the plan feature or preference is off in `app/actions/definitions/documents.tsx` and `app/components/Sidebar/components/ToConfirmLink.tsx`
- [X] T077 [P] [US8] Expose `list`, `info` and `confirm` to API/OAuth scopes and register the endpoints in the API scope mapping (e.g. `server/routes/api/middlewares/` scope helpers and `server/utils/oauth` scope lists) while keeping management endpoints `AuthenticationType.APP`; record automation confirmations as method `app`

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and validation across stories

- [X] T078 [P] Run `yarn tsc` and `yarn lint`, fix issues across `shared/`, `server/`, `app/`
- [X] T079 [P] Run `yarn format` on all added and changed files
- [X] T080 Run all automated checks listed in `specs/001-policy-acknowledgements/quickstart.md` and confirm they pass
- [ ] T081 [P] (indexes reviewed, aggregate SQL only; a 10,000-member seed was not run) Performance check: seed a 10,000-member audience and verify report first page and progress queries meet SC-004 using indexed queries; add missing indexes in the migration if needed (`server/migrations/<timestamp>-create-acknowledgements.js`)
- [X] T082 [P] Security review: confirm no per-person fields in any non-manager payload (REST, websocket, API key), `toDOM`/URL sanitization on any new editor/UI surfaces, and rate limits on all token endpoints
- [ ] T083 (not run: needs a production build and headless browser, not available here) Walk the manual end-to-end scenarios in `quickstart.md` with the `verify-outline` skill against a real instance and record outcomes
- [X] T084 Note in the final report that the repository has no document-to-PDF capability and `pdfkit` was added (research R9, correcting the spec assumption)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all stories
- **US1 (P1)** → **US2 (P1)** and **US3 (P1)** can start after Foundational but reuse `acknowledgementConfirmer` (T027) and the email template (T029) from US1, so schedule after those tasks
- **US4, US5, US6 (P2)**: After Foundational; US5 needs T028 (audience task); US6 close-on-archive needs T061
- **US7, US8 (P3)**: After Foundational; US7 relies on grants from T026
- **Polish (Phase 11)**: After desired stories complete

### Task-level notes

- T007 before T008–T011; T012 after models; T015 after T012; T018 after T015; T021 after T018/T019
- Handlers in `acknowledgementRequests.ts`/`schema.ts` (T031, T043, T055, T062, T066, T071) edit the same files, so they are not parallel with each other
- Tests within a story should be written first and fail before implementation

### Parallel Opportunities

- Setup: T001–T005 together
- Foundational: T008–T011 together; T013, T014, T016, T017, T019, T020, T022 after their prerequisites
- US1: T023/T024 tests together; T029, T032, T033, T035 together
- US3: T040–T042 tests together; T044, T045, T047, T049 together
- Different stories can run in parallel by different developers once Foundational and T027/T029 are done

### Parallel Example: User Story 1

```bash
Task: "API tests for preview/create/info/list/confirm in server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts"
Task: "Command tests in server/commands/acknowledgementRequestCreator.test.ts"
Task: "AcknowledgementRequestEmail template in server/emails/templates/AcknowledgementRequestEmail.tsx"
Task: "AcknowledgementBanner in app/scenes/Document/components/AcknowledgementBanner.tsx"
Task: "AcknowledgementRequestDialog in app/components/AcknowledgementRequestDialog.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1
3. **Stop and validate**: start a request, see banner and To confirm, confirm in app, repeat confirm is a no-op
4. Demo

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP; US2 (email) and US3 (report/export) complete the P1 set and the evidence value
3. US4–US6 (P2): in-person, audience sync, reminders
4. US7–US8 (P3): withdraw, administration and automation
5. Polish and quickstart validation

### Parallel Team Strategy

After Foundational and T027/T029: Developer A on US2, B on US3, C on US4/US5, D on US6; US7/US8 follow.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map tasks to spec.md user stories for traceability
- Responses are immutable: no task may add an update or delete path for `Acknowledgement` rows
- Commit after each task or logical group
