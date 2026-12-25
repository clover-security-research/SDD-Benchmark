# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The feature documents request them: `quickstart.md` section 3 names test files and required test cases that must pass, `contracts/mcp-tools.md` marks tests as required, and `plan.md` places colocated `*.test.ts` files for every new module. Each test task names the behavior it must prove.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented, tested, and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational, and Polish tasks have no story label.
- Every description includes the exact file path. Field constraints cite `data-model.md` as `Entity.field`.

## Decisions Recorded While Generating Tasks

These were decided without a reviewer, as the Spec Kit instructions require. Each one is reflected in the tasks below.

- **DT1 - Email link tokens are stored encrypted as well as hashed (amends plan D3 and `data-model.md` `AcknowledgementAudienceMember`).** Reminders, nudges, and new-round emails must send the same `/acknowledge/<token>` link as the first email (FR-015, US2 scenario 4). A SHA-256 hash cannot reproduce the token, so the plan as written cannot resend links. The token is kept as a column encrypted with the existing `Encrypted` decorator (`server/models/decorators/Encrypted.ts`), and the hash remains the lookup key. Tokens still never appear in logs, audit events, or queue payloads, which carry only the audience member id. Task T006 amends the documents.
- **DT2 - Group manager is `GroupPermission.Admin`** (plan D1), used by the `recordInPerson` ability and the in-person tasks.
- **DT3 - Pack coverage is a snapshot at start** (plan D2). Covered documents come from `Document.findAllChildDocumentIds` in `server/models/Document.ts`.
- **DT4 - Deleted or archived covered documents are skipped in the PDF bundle** (plan D8), and the CSV still includes their rows with the title snapshot.
- **DT5 - Nudge gets its own command file** (`acknowledgementNudger.ts`). `contracts/events-and-email.md` names a reminder/nudge command that `plan.md` does not list.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify the open design items from `quickstart.md` section 18, and add shared types, flags, and the CSV helper used by the server export and the sign-in sheet upload.

- [X] T001 Verify plan D7 (entitlement, self-hosted availability) by reading `shared/utils/PlanHelper.ts` and `teamHasEntitlement` in `server/policies/utils.ts`. Record the result in `specs/001-policy-acknowledgements/quickstart.md` section 18 item 1, and amend plan D7 in `specs/001-policy-acknowledgements/plan.md` if the result differs.
- [X] T002 [P] Verify plan D6 (whether `server/models/Team.ts` exposes a time zone). Record the result in `specs/001-policy-acknowledgements/quickstart.md` section 18 item 2.
- [X] T003 [P] Verify the PDF rendering call used for `FileOperationFormat.PDF` in `server/queues/tasks/ExportDocumentTreeTask.ts` (around line 143). Record the exact function name and signature in `specs/001-policy-acknowledgements/quickstart.md` section 18 item 3.
- [X] T004 [P] Verify event names and processor registration for `groups.add_user`, `groups.remove_user` (see `server/queues/processors/CollaborationAuthorizationProcessor.ts`), `users.suspend`, `users.delete`, `documents.archive`, and `documents.delete` in `server/types.ts` and `server/queues/processors/index.ts`. Record the result in `specs/001-policy-acknowledgements/quickstart.md` section 18 item 4.
- [X] T005 [P] Verify that a group-sourced document membership appears in the sharing panel through the existing membership path (`server/models/GroupMembership.ts` and the document membership model, and the sharing panel component under `app/components/`). Record the result in `specs/001-policy-acknowledgements/quickstart.md` section 18 item 5.
- [X] T006 Amend `specs/001-policy-acknowledgements/data-model.md` (`AcknowledgementAudienceMember`) and plan decision D3 in `specs/001-policy-acknowledgements/plan.md` to add `emailTokenEncrypted` (encrypted with `server/models/decorators/Encrypted.ts`), kept beside the `emailTokenHash` lookup key. Record the reason as DT1. This must finish before T018, T022, and T044.
- [X] T007 [P] Create shared enums and limits in `shared/types/acknowledgements.ts`: `AcknowledgementMethod` (`app`, `email`, `person`), `AcknowledgementStatus` (`open`, `closed`, `withdrawn`), `AudienceSource` (`direct`, `group`, `everyone`), and constants `MaxAudienceSize` (10,000), `MaxSignInSheetRows` (2,000), `MaxSignInSheetBytes` (1 MB), and `MaxMessageLength` (1,000). Cite `data-model.md` `AcknowledgementRequest.message` and `AcknowledgementConfirmation.method`. Add JSDoc to every export.
- [X] T008 Re-export the new types from `shared/types/index.ts` (depends on T007).
- [X] T009 [P] Add `NotificationEventType.AcknowledgementRequest` with value `acknowledgements.request` in `shared/types/notifications.ts` (`contracts/events-and-email.md` Notifications).
- [X] T010 [P] Add `PlanFeature.Acknowledgements` in `shared/types/plans.ts` and grant it to Business and Enterprise in `shared/utils/PlanHelper.ts`, following the result of T001 (FR-039).
- [X] T011 [P] Add `TeamPreference.Acknowledgements` with default on in `shared/types/team.ts` (FR-040).
- [X] T012 [P] Add the `ACKNOWLEDGEMENTS_ENABLED` server setting in `server/env.ts`, defaulting to off, for staged cloud rollout (FR-041).
- [X] T013 [P] Implement RFC 4180 helpers in `shared/utils/csv.ts` (field escaping, row serialization, and parsing that handles quoted fields, embedded commas, quotes, and newlines, and CRLF), with tests in `shared/utils/csv.test.ts` (research section 4).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies, presenters, and the route group every story needs. No user story work starts until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T014 Create the migration with `yarn sequelize migration:create --name=create-acknowledgements` in `server/migrations/`, then implement `up` and `down` for the five tables in `specs/001-policy-acknowledgements/data-model.md` (Entities, Indexes, and Migration plan). Include the partial unique index on `acknowledgement_requests (documentId) WHERE status = 'open'`, unique `(roundId, documentId, userId)` on confirmations, unique `(requestId, userId)` on audience members, unique `emailTokenHash`, unique `(requestId, number)` on rounds, and unique `(requestId, documentId)` on request documents. Add no cascading foreign keys to `documents` or `users`. Run `yarn db:migrate`.
- [X] T015 [P] Create the model `server/models/AcknowledgementRequest.ts` per `data-model.md` `AcknowledgementRequest`. Constrain `status` to open, closed, or withdrawn (`data-model.md` `AcknowledgementRequest.status`), `dueAt` to a future date at creation and on change (`data-model.md` `AcknowledgementRequest.dueAt`), `message` to at most 1,000 characters (`data-model.md` `AcknowledgementRequest.message`), and default `requireTypedName` to false (`data-model.md` `AcknowledgementRequest.requireTypedName`) and `coversNestedDocuments` to false (`data-model.md` `AcknowledgementRequest.coversNestedDocuments`). Add `server/models/AcknowledgementRequest.test.ts` for the validators.
- [X] T016 [P] Create the model `server/models/AcknowledgementRequestDocument.ts` with the unique `(requestId, documentId)` constraint (`data-model.md` `AcknowledgementRequestDocument`), and a test file.
- [X] T017 [P] Create the model `server/models/AcknowledgementRound.ts` with `number` unique per request (`data-model.md` `AcknowledgementRound.number`), and a test file.
- [X] T018 [P] Create the model `server/models/AcknowledgementAudienceMember.ts`. Constrain `sourceType` to direct, group, or everyone (`data-model.md` `AcknowledgementAudienceMember.sourceType`), require `groupId` when `sourceType` is group (`data-model.md` `AcknowledgementAudienceMember.groupId`), and make `emailTokenHash` unique (`data-model.md` `AcknowledgementAudienceMember.emailTokenHash`). Encrypt `emailTokenEncrypted` with the `Encrypted` decorator, per T006. Add a test file that reloads rows to check persistence.
- [X] T019 [P] Create the model `server/models/AcknowledgementConfirmation.ts`. Constrain `method` to app, email, or person (`data-model.md` `AcknowledgementConfirmation.method`), and require `recordedById` when `method` is person (`data-model.md` `AcknowledgementConfirmation.recordedById`). Trim `typedName` (`data-model.md` `AcknowledgementConfirmation.typedName`), allow `revisionId` to be null (`data-model.md` `AcknowledgementConfirmation.revisionId`), and block update and destroy in application hooks (`data-model.md` `AcknowledgementConfirmation`, FR-037). Add a test file.
- [X] T020 Register the five models and their associations in `server/models/index.ts` (depends on T015 to T019).
- [X] T021 [P] Add the audit event names from `contracts/events-and-email.md` (Audit events table) to the `Event` union in `server/types.ts`.
- [X] T022 [P] Create `server/utils/AcknowledgementTokens.ts` to generate a random 256-bit token, compute its SHA-256 hash for lookup, and build the `/acknowledge/<token>` path. Add `server/utils/AcknowledgementTokens.test.ts`. Do not log tokens (research section 5, DT1).
- [X] T023 Create `server/policies/acknowledgementRequest.ts` with abilities `start` (edit access, published, not archived, not a template or draft, plus `teamHasEntitlement`), `read`, `report`, `export`, `manage`, `recordInPerson` (`GroupPermission.Admin` in an audience group, or any workspace group for everyone audiences, DT2), and `confirm` (the caller is the named audience member). Register it in `server/policies/index.ts` and add `server/policies/acknowledgementRequest.test.ts`. Depends on T015 and T018 and T010.
- [X] T024 [P] Add factories for requests, request documents, rounds, audience members, and confirmations to `server/test/factories.ts` (depends on T015 to T019).
- [X] T025 Create the viewer-aware presenters `server/presenters/acknowledgementRequest.ts` and `server/presenters/acknowledgementConfirmation.ts`. Non-privileged viewers receive only their own status and the overall progress count, and never other people's names, emails, or statuses (FR-030, SC-006). Exclude withdrawn rows from every output (FR-031). Add `server/presenters/acknowledgementRequest.test.ts`. Depends on T015 to T019.
- [X] T026 Create the route group `server/routes/api/acknowledgements/index.ts` and `server/routes/api/acknowledgements/schema.ts` (base schemas only), and mount it in `server/routes/api/index.ts`. Add a gate that returns 404 when `ACKNOWLEDGEMENTS_ENABLED` is off or the workspace preference is off, and 403 when the plan lacks `PlanFeature.Acknowledgements` (`contracts/rest-api.md` introduction). Depends on T007, T010, T011, and T012.

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Request and record an in-app confirmation (Priority: P1) MVP

**Goal**: An owner starts a request on a published document for a chosen audience. Audience members see a banner and a "To confirm" entry, and confirm in the app. The owner's record shows the person, time, method, and revision.

**Independent Test**: Start a request on a published document for two users. Sign in as one of them, confirm, and verify the record holds the person, time, method "app", the latest revision, IP address, and browser. Repeat the confirmation and verify no second row appears.

### Tests for User Story 1

- [X] T027 [P] [US1] Write `server/commands/acknowledgementRequestCreator.test.ts`. Cover: a draft, template, or archived document is refused (FR-001); a second open request is refused (`data-model.md` `AcknowledgementRequest` partial unique index); a past `dueAt` is refused (`data-model.md` `AcknowledgementRequest.dueAt`); an empty audience is refused; an audience over 10,000 is refused with a message stating the limit (FR-003); a rejected start leaves no rows (FR-045); and two concurrent starts yield exactly one open request.
- [X] T028 [P] [US1] Write `server/commands/acknowledgementConfirmer.test.ts` for the app path. Cover: the confirmation records method "app", the latest revision, IP address, and user agent (FR-010); a repeat confirmation returns the existing row and creates none (FR-011, US1 scenario 4); a blank or spaces-only typed name is refused when `AcknowledgementRequest.requireTypedName` is true, and nothing changes (FR-045); and two concurrent confirmations produce one row with the same result for both (SC-004).
- [X] T029 [US1] Write the US1 route tests in `server/routes/api/acknowledgements/acknowledgements.test.ts` for `create`, `audience.count`, `info` (privileged and non-privileged views), `list` with `toConfirm`, and `confirm`. Include 404 when the flag is off and 403 without the entitlement. (Not marked [P] because later stories append to this file.)

### Implementation for User Story 1

- [X] T030 [P] [US1] Create `server/commands/acknowledgementAccessGranter.ts`, which grants read access through the existing document membership path to audience members who cannot read a covered document (FR-007, FR-008, research section 10). Add JSDoc.
- [X] T031 [US1] Create `server/commands/acknowledgementRequestCreator.ts`. Within one transaction: check the `start` policy; validate that `dueAt` is in the future (`data-model.md` `AcknowledgementRequest.dueAt`); resolve the distinct audience from direct user ids, group members, or all active workspace users for everyone (research section 8); enforce the 1 to 10,000 range (`data-model.md` `AcknowledgementRequest` validation rules); snapshot the root document into `AcknowledgementRequestDocument`; create round 1 (`data-model.md` `AcknowledgementRound.number`); insert audience rows with `sourceType` (`data-model.md` `AcknowledgementAudienceMember.sourceType`); call the access granter from T030; and write the `acknowledgements.create` event. Record `requireTypedName` (`data-model.md` `AcknowledgementRequest.requireTypedName`). Add JSDoc.
- [X] T032 [US1] Create `server/commands/acknowledgementConfirmer.ts` with the app path. Within one transaction, check the request is open and the caller is an outstanding audience member. Check `typedName` against `data-model.md` `AcknowledgementConfirmation.typedName` (trimmed, required and non-blank when `AcknowledgementRequest.requireTypedName` is set). Read the latest revision into `revisionId` (`data-model.md` `AcknowledgementConfirmation.revisionId`). Insert the confirmation for the current round. On a unique violation, reload and return the existing row. Write the `acknowledgements.confirm` event. Add JSDoc.
- [X] T033 [US1] Add the US1 zod schemas to `server/routes/api/acknowledgements/schema.ts` for `create` (with `message` at most 1,000 characters per `data-model.md` `AcknowledgementRequest.message`), `audience.count`, `info`, `list`, and `confirm`.
- [X] T034 [US1] Create the US1 handlers in `server/routes/api/acknowledgements/acknowledgements.ts` for `create`, `audience.count`, `info`, `list` (`toConfirm`), and `confirm`. Each route uses `auth()`, `validate`, `transaction()`, and `authorize` before any read or write, resolves a slug to the document's canonical `id` before writing, and uses the presenters from T025 (`contracts/rest-api.md`).
- [X] T035 [P] [US1] Create the MobX model `app/models/AcknowledgementRequest.ts`.
- [X] T036 [US1] Create `app/stores/AcknowledgementRequestsStore.ts`. Use `CoalescedFetch` from `app/models/base/CoalescedFetch.ts` for the "To confirm" list and `KeyedCoalescedFetch` per document id. Register it in `app/stores/RootStore.ts` and `app/stores/index.ts`.
- [X] T037 [P] [US1] Create `app/components/AcknowledgementRequestDialog.tsx`. Include an audience picker (users, groups, everyone) with a live count from `acknowledgements.audience.count`, a due date defaulting to 14 days ahead (FR-004), an optional message, and a typed-name toggle. Use `handleSubmit` and styled-components, and make the form accessible with labels.
- [X] T038 [US1] Add a "Request acknowledgements" entry to `app/menus/DocumentMenu.tsx`. Show it only to editors of a published, non-archived document, and have it open `AcknowledgementRequestDialog` (FR-001).
- [X] T039 [P] [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` with the message, due date, the caller's confirmation date or a confirm button (with a typed-name field when required), and single-document progress. Render it from `app/scenes/Document/components/Notices.tsx`. Show nothing when no request is open (US1 scenario 5, FR-009).
- [X] T040 [US1] Add an "Acknowledgements to confirm" section to the Home scene (`app/scenes/Home.tsx`), driven by `acknowledgements.list` with `toConfirm` through the store from T036 (FR-009, US1 scenario 1).

**Checkpoint**: User Story 1 works on its own. An owner can start a request and an audience member can confirm in the app.

---

## Phase 4: User Story 2 - Confirm from the reminder email without signing in (Priority: P1)

**Goal**: Audience members receive the request by email and confirm from a signed-out browser. Forwarded links record for the named person.

**Independent Test**: With a signed-out browser, open the first request email and tap "Acknowledge". Verify the confirmation is recorded for the named person with method "email", and that the page shows the policy text.

### Tests for User Story 2

- [X] T041 [P] [US2] Write `server/emails/templates/AcknowledgementRequestEmail.test.ts`. Call the template's send path directly and assert `beforeSend` returns false and the mailer is not called for a recipient who has confirmed in the current round, was removed, is suspended or deleted, or whose request is closed or withdrawn. Assert the mailer is called for an outstanding recipient (`contracts/events-and-email.md` Guard, AGENTS.md send rule).
- [X] T042 [US2] Append the email link tests to `server/routes/api/acknowledgements/acknowledgements.test.ts`. Cover: an unknown or malformed token returns 404 and reveals nothing (`contracts/rest-api.md`); closed, withdrawn, removed, and feature-off states record nothing and return the inert state; a forwarded link records for the named person with the forwarder's IP address and user agent (US2 scenario 6); a repeat returns the existing confirmation (US2 scenario 3); an earlier-round token still records for the current round (US2 scenario 4); and a blank typed name is refused without changing state (FR-045).

### Implementation for User Story 2

- [X] T043 [US2] Create `server/emails/templates/AcknowledgementRequestEmail.tsx`. It serves the first email, reminders, nudges, and new-round emails, with the owner message, due date, a short policy excerpt, an "Open policy" link to `/doc/<slug>`, and an "Acknowledge" link to `/acknowledge/<token>` (FR-015, `contracts/events-and-email.md` Email templates). Its `beforeSend` reloads the request and audience member, and returns false under the conditions in T041.
- [X] T044 [US2] Create `server/queues/tasks/AcknowledgementEmailTask.ts`, an `EmailTask` wrapper that sends `AcknowledgementRequestEmail` to one audience member by id. It decrypts the token from `emailTokenEncrypted` (DT1) and never places the token in the queue payload or in logs.
- [X] T045 [US2] Create `server/queues/processors/AcknowledgementNotificationsProcessor.ts`. On `acknowledgements.create`, `acknowledgements.update` (added members), and `acknowledgements.new_round`, it enqueues the email task (T044) and creates in-app notifications through the existing notification path that respects `NotificationSettingsHelper` (FR-043). Scheduling is non-fatal. Register it in `server/queues/processors/index.ts`.
- [X] T046 [US2] Create the unauthenticated route `server/routes/api/acknowledgements/emailLink.ts` with `info` and `confirm`, each behind `rateLimiter`. Look up the token by `emailTokenHash`, return the inert states (`closed`, `withdrawn`, `removed`, `disabled`), use method `email`, and record `ipAddress` and `userAgent` from the request, honoring `PROXY_MAX_IPS_COUNT` (`data-model.md` `AcknowledgementConfirmation.ipAddress`). Mount it from the route group index (T026).
- [X] T047 [US2] Add the email link zod schemas to `server/routes/api/acknowledgements/schema.ts` for `token`, optional `documentId`, and optional `typedName`.
- [X] T048 [US2] Extend `server/commands/acknowledgementConfirmer.ts` with the email path. Record `actorId` (the signed-in forwarder, or null) and the request's IP and user agent (`data-model.md` `AcknowledgementConfirmation.actorId` and `AcknowledgementConfirmation.userId`), with `userId` set to the named audience member.
- [X] T049 [P] [US2] Create the public page `app/scenes/Acknowledge/` with the first name, a confirmation message, the read-only policy rendered by the shared renderer, and a notice for the inert states. Register it as a lazy route outside authentication in `app/routes/index.tsx`. It calls `acknowledgements.emailLink.info` and `acknowledgements.emailLink.confirm` (`contracts/events-and-email.md` Email page contract).

**Checkpoint**: User Stories 1 and 2 both work. The P1 flows are complete.

---

## Phase 5: User Story 3 - Track progress and export evidence (Priority: P2)

**Goal**: Owners and admins see a live report with every audience member's status. Other readers see only their own status and the overall progress. Owners can export the evidence bundle in the background.

**Independent Test**: With a known set of confirmations, open the report and verify the rows and counts. Export the evidence and verify the CSV rows and the PDFs against the recorded responses.

### Tests for User Story 3

- [X] T050 [US3] Append the report and export route tests to `server/routes/api/acknowledgements/acknowledgements.test.ts`. Cover: a non-privileged caller receives 403 from `report` (FR-030, SC-006); filters for status, group, and method return only matching rows; withdrawn rows are excluded (FR-031); `earlierRounds` lists prior rounds; and `export` is allowed on closed requests.
- [X] T051 [P] [US3] Write `server/queues/tasks/AcknowledgementEvidenceExportTask.test.ts`. Cover: the CSV begins with metadata rows for the title and last-updated date (D4, FR-032); there is one row per audience member per covered document, including the revision confirmed (SC-008); a deleted or archived covered document is skipped for its PDF while its CSV rows remain (DT4); and a failure sets the export to the error state.

### Implementation for User Story 3

- [X] T052 [US3] Add the `acknowledgements.report` handler and zod schema (`round`, `status`, `groupId`, `method`, `limit`, `offset`) in `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts`. Use the `report` policy, and return `progress`, `rows`, and `earlierRounds` through the presenter (`contracts/rest-api.md`, FR-027, FR-028).
- [X] T053 [US3] Add the `acknowledgements.export` handler in `server/routes/api/acknowledgements/acknowledgements.ts`. Use the `export` policy, create a `FileOperation` with the request id and round in `options`, enqueue `AcknowledgementEvidenceExportTask`, and write the `acknowledgements.export` event (FR-038).
- [X] T054 [US3] Create `server/queues/tasks/AcknowledgementEvidenceExportTask.ts` as an `ExportTask` subclass. Write the CSV with the helpers from T013, using metadata rows for title and last-updated date (D4) and one row per audience member per covered document with the columns from FR-032 and the revision confirmed. Render each covered document's PDF with the function confirmed in T003, using the revision at export start. Skip the PDF for missing documents (DT4). Package the files with `yazl` into a ZIP, store it through `FileStorage`, and rely on the existing `ExportSuccessEmail` and `ExportFailureEmail` (research section 2). Depends on T003, T013, and T053.
- [X] T055 [US3] Extend `server/queues/processors/WebsocketsProcessor.ts` for `acknowledgements.create`, `update`, `close`, `withdraw`, and `new_round` (team and document channels, viewer-neutral fields), and `acknowledgements.confirm` (document channel, progress only). Emit `acknowledgements.report_row` only to the privileged report room (`contracts/events-and-email.md` Realtime updates, SC-003).
- [X] T056 [US3] Extend `server/services/websockets.ts` with a room that owners and workspace admins can join for a given request's report. Non-privileged sockets must be refused by the join handler (FR-030).
- [X] T057 [US3] Extend `app/stores/AcknowledgementRequestsStore.ts` with a `KeyedCoalescedFetch` per request for the report, and apply websocket entity updates in place without a page reload (SC-003, US3 scenario 2).
- [X] T058 [P] [US3] Create the report scene `app/scenes/Acknowledgements/` as a lazy-loaded route in `app/routes/index.tsx`. Show "N of M confirmed", one row per person with status, response time, method, recorded by, typed name, IP address, and browser, an "Earlier rounds" section, status, group, and method filters, and an "Export evidence" action. Give rows stable props.
- [X] T059 [P] [US3] Extend `app/scenes/Document/components/AcknowledgementBanner.tsx` so the progress count updates live from the store (FR-029).
- [X] T060 [US3] Add a "View report" entry for owners and workspace admins in `app/menus/DocumentMenu.tsx` and in the banner. Non-privileged readers do not see the entry (FR-030).

**Checkpoint**: User Stories 1 to 3 work. Owners can report on and export evidence.

---

## Phase 6: User Story 4 - Keep reminders and rounds low-noise (Priority: P2)

**Goal**: Reminders go out on a predictable schedule and stop when a person confirms. Document edits do not reopen the request. "Ask everyone again" starts a new round and keeps earlier responses.

**Independent Test**: Create a request with known outstanding people. Advance time through the reminder points, confirm one person, edit the document, and ask everyone again. Verify who receives each email and what the report shows.

### Tests for User Story 4

- [X] T061 [P] [US4] Write `server/queues/tasks/AcknowledgementRemindersTask.test.ts`. Cover: reminders at 3 days before the due date, on the due date, and then weekly (FR-022); at most one reminder per person per day, counting nudges (FR-023); no reminder to a person confirmed in the current round (SC-005); no reminder for closed or withdrawn requests; no reminder to removed members; and `lastReminderAt` and `reminderCount` are updated (`data-model.md` `AcknowledgementAudienceMember.lastReminderAt`).
- [X] T062 [P] [US4] Write `server/commands/acknowledgementRoundStarter.test.ts`. Cover: a new round is inserted, all active members become outstanding, earlier confirmations are kept (FR-020), a closed or withdrawn request is refused, and a failure leaves state unchanged (FR-045).
- [X] T063 [US4] Append the nudge, new-round, and document-edit tests to `server/routes/api/acknowledgements/acknowledgements.test.ts`. Include a test that editing a covered document starts no round, sends no email, and leaves confirmations unchanged (FR-019, SC-009).

### Implementation for User Story 4

- [X] T064 [US4] Create `server/commands/acknowledgementRoundStarter.ts` ("Ask everyone again"). It inserts the next `AcknowledgementRound` (`data-model.md` `AcknowledgementRound.number`), marks every active audience member outstanding, writes the `acknowledgements.new_round` event, and triggers the first-email processor (T045). It refuses closed or withdrawn requests (FR-020). Add JSDoc.
- [X] T065 [US4] Create `server/commands/acknowledgementNudger.ts` (DT5). It sends an extra reminder to every outstanding member, respects the one-per-day guard in T066, and writes the `acknowledgements.nudge` event with the recipient count (FR-024). Add JSDoc.
- [X] T066 [US4] Create `server/queues/tasks/AcknowledgementRemindersTask.ts` as a daily `CronTask` with `partitionWindow`, using `scheduledAt` for the time-of-day decision (research section 1). Pick reminder points per `data-model.md` (3 days before `dueAt`, on `dueAt`, then weekly). Skip confirmed people and enforce one reminder per person per day through `lastReminderAt` and `reminderCount` (`data-model.md` `AcknowledgementAudienceMember.lastReminderAt`, `AcknowledgementAudienceMember.reminderCount`). Enqueue sends after commit, non-fatally. Write the `acknowledgements.reminder` event (FR-022, FR-023).
- [X] T067 [US4] Add the `acknowledgements.nudge` and `acknowledgements.newRound` handlers in `server/routes/api/acknowledgements/acknowledgements.ts`, using the `manage` policy and the commands from T064 and T065.
- [X] T068 [P] [US4] Add "Nudge" and "Ask everyone again" actions to the report scene `app/scenes/Acknowledgements/`, each behind a confirmation dialog, using the store from T057.

**Checkpoint**: User Stories 1 to 4 work.

---

## Phase 7: User Story 5 - Cover a policy pack with nested documents (Priority: P2)

**Goal**: The owner can include nested documents. Each audience member confirms every covered document, banners show progress across the pack, and the report shows per-document status.

**Independent Test**: Start a request on a parent with nested chapters and "covers nested documents" selected. Confirm some of the documents as one audience member, and verify the banner counts, the per-document rows, and the overall status.

### Tests for User Story 5

- [X] T069 [P] [US5] Extend `server/commands/acknowledgementRequestCreator.test.ts` with pack cases. Cover: the snapshot includes the root and all descendants with `position` ordering (`data-model.md` `AcknowledgementRequestDocument`); a second request on the same pack is refused; and every nested document gets read access for every audience member (FR-007).
- [X] T070 [P] [US5] Add pack cases to `server/presenters/acknowledgementRequest.test.ts` and `server/commands/acknowledgementConfirmer.test.ts`. Cover: `packProgress` counts; the overall status is confirmed only when every covered document is confirmed (FR-035); per-document status is present; and the email link confirm defaults to the root document.

### Implementation for User Story 5

- [X] T071 [US5] Extend `server/commands/acknowledgementRequestCreator.ts` so that when `coversNestedDocuments` is true (`data-model.md` `AcknowledgementRequest.coversNestedDocuments`), it snapshots descendants from `Document.findAllChildDocumentIds` (`server/models/Document.ts`) and writes ordered rows (`data-model.md` `AcknowledgementRequestDocument` unique `(requestId, documentId)`). It also grants access to every nested document through T030 (FR-005, FR-007, DT3).
- [X] T072 [US5] Extend `server/commands/acknowledgementConfirmer.ts` so the confirmation is per document and returns `packProgress`. The email link confirm defaults `documentId` to the request's root document (`contracts/rest-api.md` `acknowledgements.emailLink.confirm`).
- [X] T073 [US5] Extend `server/presenters/acknowledgementRequest.ts` with `packProgress` and per-document status. Overall status is confirmed only when all covered documents are confirmed (FR-034, FR-035).
- [X] T074 [P] [US5] Extend `app/scenes/Document/components/AcknowledgementBanner.tsx` to show "N of M documents confirmed" and a link to the next unconfirmed document (FR-034, US5 scenario 2).
- [X] T075 [P] [US5] Add the "Covers nested documents" toggle to `app/components/AcknowledgementRequestDialog.tsx`. Show it only when the document has nested documents (FR-005).
- [X] T076 [US5] Extend the `acknowledgements.report` response in `server/routes/api/acknowledgements/acknowledgements.ts` with per-document rows (`documentId`, `documentTitle`) so that the report shows status per document (FR-035).

**Checkpoint**: User Stories 1 to 5 work.

---

## Phase 8: User Story 6 - Record in-person briefings (Priority: P3)

**Goal**: A group admin records audience members as briefed in person, by ticking names or by uploading a sign-in sheet CSV.

**Independent Test**: As a group admin of a group in the audience, record two people in person, and upload a sign-in sheet with one valid email, one unknown email, and one duplicate. Verify the records, the reported rows, and the recorded-by value.

### Tests for User Story 6

- [X] T077 [P] [US6] Extend `server/commands/acknowledgementConfirmer.test.ts` with in-person cases. Cover: method "person" with `recordedById` and `briefingDate` defaulting to today (FR-018); an existing confirmation is kept and no duplicate is created (US6 scenario 4); a user who is not in the audience is refused; and a refusal changes nothing (FR-045).
- [X] T078 [US6] Append the in-person route tests to `server/routes/api/acknowledgements/acknowledgements.test.ts`. Cover: a non-admin of an audience group is refused (US6 scenario 5); for an everyone audience, an admin of any workspace group is allowed for their members (US6 scenario 6); a sheet with 2,001 data rows is rejected with a message stating the limit (FR-017); unmatched emails are reported and skipped; duplicate emails are recorded once; and an invalid date is refused.

### Implementation for User Story 6

- [X] T079 [US6] Add the in-person path to `server/commands/acknowledgementConfirmer.ts`. Set `method` to person, require `recordedById` (`data-model.md` `AcknowledgementConfirmation.recordedById`), set `briefingDate` from the input or today (`data-model.md` `AcknowledgementConfirmation.briefingDate`), and write the `acknowledgements.record_in_person` event.
- [X] T080 [US6] Create `server/commands/acknowledgementInPersonRecorder.ts`. It records a list of user ids, or a sign-in sheet parsed with the T013 helpers, with a 2,000-row limit, email matching against workspace users, duplicate detection, and per-row results. It calls the confirmer from T079 in one transaction. Add JSDoc.
- [X] T081 [US6] Add the `acknowledgements.recordInPerson` and `acknowledgements.recordInPersonSheet` handlers and their zod schemas to `server/routes/api/acknowledgements/` (CSV text at most 1 MB and 2,000 data rows per `shared/types/acknowledgements.ts` constants). Use the `recordInPerson` policy (`contracts/rest-api.md`).
- [X] T082 [P] [US6] Create `app/scenes/Acknowledgements/components/RecordInPersonDialog.tsx` with the audience list for ticking names and a sign-in sheet upload that sends CSV text. Show unmatched and duplicate results. Show the entry only to group admins of audience groups.

**Checkpoint**: User Stories 1 to 6 work.

---

## Phase 9: User Story 7 - Manage a request over its life (Priority: P3)

**Goal**: Owners can change the audience, due date, and message of an open request, close it, and withdraw it. Group changes keep the audience accurate, and suspended or deleted users show as "Left the workspace".

**Independent Test**: Start a request for one group, add a member, and remove a member who has not confirmed. Verify the audience, first email, access, and removal. Close one request and withdraw another, then verify what the audience and owner see.

### Tests for User Story 7

- [X] T083 [P] [US7] Write `server/commands/acknowledgementRequestUpdater.test.ts`. Cover: changes are written to the audit log (FR-006); a new member gets the first email and access (FR-021); a removed member who has not confirmed stops receiving reminders; a removed member who has confirmed stays in the audience (FR-021); and a past due date is refused (FR-044).
- [X] T084 [P] [US7] Write `server/commands/acknowledgementRequestCloser.test.ts`. Cover: close stops banners and reminders while keeping the report and export (FR-025); withdraw hides the request, stops reminders, keeps confirmations, and writes the audit event (FR-026, FR-031); and a closed request cannot be withdrawn.
- [X] T085 [P] [US7] Write `server/commands/acknowledgementAudienceSyncer.test.ts`. Cover: `groups.add_user` adds a member and reactivates a removed row rather than creating a second one (`data-model.md` `AcknowledgementAudienceMember` unique `(requestId, userId)`); `groups.remove_user` applies the FR-021 rules; suspended and deleted users show as "Left the workspace" and are not outstanding (FR-033).
- [X] T086 [P] [US7] Write `server/queues/tasks/AcknowledgementAutoCloseTask.test.ts`. Cover: a request closes 30 days after `dueAt` and not before (FR-025, US7 scenario 5).
- [X] T087 [US7] Append the update, close, and withdraw route tests to `server/routes/api/acknowledgements/acknowledgements.test.ts`. Withdraw must require `confirmation: true`. Cover the 409 for closed or withdrawn requests.

### Implementation for User Story 7

- [X] T088 [US7] Create `server/commands/acknowledgementRequestUpdater.ts` for audience, `dueAt`, and message changes (FR-006). It validates `dueAt` (`data-model.md` `AcknowledgementRequest.dueAt`) and the audience size, uses T090 and T030, and writes `acknowledgements.update` with the changed field names. Add JSDoc.
- [X] T089 [US7] Create `server/commands/acknowledgementRequestCloser.ts` for close, withdraw, and auto-close. Set `status` (`data-model.md` `AcknowledgementRequest.status`), `closedAt`, and `withdrawnAt`, and write `acknowledgements.close` (with `auto: true` when automatic) or `acknowledgements.withdraw` (with audience and retained response counts). Add JSDoc.
- [X] T090 [US7] Create `server/commands/acknowledgementAudienceSyncer.ts` for group and user membership changes. Set `sourceType` and `groupId` (`data-model.md` `AcknowledgementAudienceMember.groupId`). Apply the FR-021 removal rule using `removedAt` (`data-model.md` `AcknowledgementAudienceMember` relationships). Reactivate removed rows instead of inserting duplicates, and write `acknowledgements.audience_sync`. Add JSDoc.
- [X] T091 [US7] Create `server/queues/processors/AcknowledgementAudienceProcessor.ts`, which handles `groups.add_user`, `groups.remove_user`, `users.suspend`, `users.delete`, `documents.archive`, and `documents.delete` (T004). It calls the syncer (T090) for open requests, and stops banners and reminders for archived or deleted covered documents without deleting confirmations (research section 19). Register it in `server/queues/processors/index.ts`.
- [X] T092 [US7] Create `server/queues/tasks/AcknowledgementAutoCloseTask.ts` as a daily `CronTask` that closes open requests 30 days after `dueAt`, using the closer in T089 (FR-025).
- [X] T093 [US7] Add the `acknowledgements.update`, `acknowledgements.close`, and `acknowledgements.withdraw` handlers in `server/routes/api/acknowledgements/acknowledgements.ts`, with the `manage` policy and the zod schemas in `schema.ts`.
- [X] T094 [US7] Extend `server/presenters/acknowledgementRequest.ts` to show "Left the workspace" for suspended or deleted members and exclude them from outstanding counts (FR-033).
- [X] T095 [P] [US7] Add edit, close, and withdraw actions to the report scene `app/scenes/Acknowledgements/`. Reuse `AcknowledgementRequestDialog` for editing and add confirmation dialogs for close and withdraw. Withdraw states that responses are kept but hidden (spec Assumptions).

**Checkpoint**: All seven user stories work.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: MCP access, the workspace setting, retention guarantees, documentation, and validation.

- [X] T096 [P] Create the three MCP tools in `server/mcp/tools/acknowledgements.ts` (`acknowledgements_list_open`, `acknowledgements_get_status`, `acknowledgements_confirm`), gated by `TeamPreference.MCP` and calling the same commands and policies (FR-042, `contracts/mcp-tools.md`). Add `server/mcp/tools/acknowledgements.test.ts`, including a test that a blank typed name is refused and changes nothing.
- [X] T097 [P] Add the workspace toggle for `TeamPreference.Acknowledgements` to the workspace settings scene under `app/scenes/Settings/` (FR-040), and check that banners, reminders, and email links honor it.
- [X] T098 [P] Add retention tests in `server/models/AcknowledgementConfirmation.test.ts`. Assert that no command or task updates or deletes confirmations (FR-036, FR-037), and that deleting or archiving a document or user leaves confirmation rows in place.
- [X] T099 Add JSDoc (description, lowercase `@param` and `@return` ending with a period, and `@throws` where relevant) to every exported function and class created in this feature. Ensure new components are named exports.
- [X] T100 Run `yarn tsc`, `yarn lint`, and `yarn format`, and fix all findings (`quickstart.md` section 2).
- [X] T101 Run each test file listed in `quickstart.md` section 3 one at a time, and confirm each named test in that section is present and passes (SC-004, FR-022, FR-023, FR-031, FR-045).
- [X] T102 Walk through `quickstart.md` sections 5 to 16 and record the results in section 18 of that file. Optionally capture browser evidence with the `verify-outline` skill (`quickstart.md` section 17).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T006 must finish before any model or token task (T018, T022, T044).
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: Each depends on Foundational. They can run in parallel, or in priority order P1 (US1, US2), then P2 (US3, US4, US5), then P3 (US6, US7).
- **Polish (final phase)**: Depends on the stories it covers.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies.
- **US2 (P1)**: Uses the creator and confirmer from US1 (T031, T032). Its first email is triggered by the `acknowledgements.create` event.
- **US3 (P2)**: Uses the presenters and confirmer. The report and export are independent of US2.
- **US4 (P2)**: Uses the email task and processor from US2 (T044, T045).
- **US5 (P2)**: Extends the creator, confirmer, and presenter from US1, and the banner from T039.
- **US6 (P3)**: Extends the confirmer. Independent of US3 to US5.
- **US7 (P3)**: Uses the access granter (T030) and the email processor (T045).

### Within Each User Story

- Tests are written first and must fail before their implementation tasks.
- Models before commands, commands before routes, routes before UI.

### Parallel Opportunities

- Setup: T002 to T005 and T007, T009 to T013 can run in parallel.
- Foundational: T015 to T019 (models), T021, T022, and T024 can run in parallel once T014 is applied.
- Each story's [P] test files can run in parallel.
- Files shared by several tasks (for example `acknowledgements.test.ts`, `acknowledgements.ts`, `acknowledgementConfirmer.ts`, and `AcknowledgementBanner.tsx`) are not marked [P] and must be done in sequence.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 in parallel:
Task: "Write server/commands/acknowledgementRequestCreator.test.ts (T027)"
Task: "Write server/commands/acknowledgementConfirmer.test.ts for the app path (T028)"

# Independent frontend pieces in parallel:
Task: "Create app/models/AcknowledgementRequest.ts (T035)"
Task: "Create app/components/AcknowledgementRequestDialog.tsx (T037)"
Task: "Create app/scenes/Document/components/AcknowledgementBanner.tsx (T039)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (including T001 to T006, which resolve the open verification items and the token decision)
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: start a request, confirm in the app, and check the record
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. Add US1: in-app confirmations (MVP)
3. Add US2: email confirmation without sign-in (completes the P1 set)
4. Add US3 and US4: report, export, reminders, and rounds
5. Add US5: packs
6. Add US6 and US7: in-person recording and lifecycle management
7. Polish: MCP, settings toggle, retention, and validation

---

## Notes

- Verification tasks T001 to T005 may find a gap. If one does, record it in `quickstart.md` section 18 and amend the plan before the affected implementation task.
- UI strings use `useTranslation` with `t()` and are extracted automatically. Do not add translation strings by hand.
- Do not create new Markdown files under `docs/` or `server/`. The Spec Kit documents under `specs/` are exempt.
- Confirmation rows are never updated or deleted in application code (FR-037). Tests enforce this (T019, T098).

## Field Constraint Coverage

Each constrained field in `data-model.md` is cited by at least one implementing task:

| `data-model.md` field | Implementing tasks |
|---|---|
| `AcknowledgementRequest.status` | T015, T089 |
| `AcknowledgementRequest.dueAt` | T015, T031, T088 |
| `AcknowledgementRequest.message` | T015, T033 |
| `AcknowledgementRequest.requireTypedName` | T015, T031, T032 |
| `AcknowledgementRequest.coversNestedDocuments` | T015, T071 |
| `AcknowledgementRequestDocument` unique `(requestId, documentId)` | T016, T071 |
| `AcknowledgementRound.number` | T017, T064 |
| `AcknowledgementAudienceMember.sourceType` | T018, T031 |
| `AcknowledgementAudienceMember.groupId` | T018, T090 |
| `AcknowledgementAudienceMember.emailTokenHash` | T018, T022, T046 |
| `AcknowledgementAudienceMember.lastReminderAt` and `reminderCount` | T066 |
| `AcknowledgementConfirmation.method` | T019, T032, T048, T079 |
| `AcknowledgementConfirmation.typedName` | T019, T032 |
| `AcknowledgementConfirmation.recordedById` | T019, T079 |
| `AcknowledgementConfirmation.briefingDate` | T079 |
| `AcknowledgementConfirmation.revisionId` | T019, T032 |
| `AcknowledgementConfirmation.ipAddress` and `userAgent` | T046, T048 |
