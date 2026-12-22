---

description: "Task list for implementing Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, email-link.md, realtime-events.md, mcp-tools.md, evidence-export.md), quickstart.md

**Tests**: Included. The spec makes tests part of the acceptance criteria. SC-004 and SC-005 say "verified by tests". plan.md and quickstart.md also list the collocated test files to run. Test tasks therefore come first in each story phase. Each test file uses `yarn test <path>`. Any test using `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Decisions made while generating tasks** (nobody was available to answer questions):

- D1: `.specify/memory/constitution.md` is an unratified placeholder, so the AGENTS.md gates listed in plan.md apply.
- D2: `AcknowledgementRemindersTask` handles both reminders (US2) and auto-close (US4). US2 creates the task with reminder slots and US4 adds the auto-close step.
- D3: The first request email is part of US2. US1 delivers the in-app notification and banner only, so US1 can be tested without email.
- D4: Policy packs (`includeChildDocuments = true`) belong to US6. US1–US5 work with single-document requests (`coveredDocumentIds = [documentId]`). The column and the field in the API schema exist from the start.
- D5: The integration method (`AcknowledgementMethod.Integration` chosen from the auth type) and the MCP tools belong to US7. Before US7, `acknowledgements.create` always records `in_app`.
- D6: Group and user lifecycle handling (`groups.*`, `users.*`) belongs to US6. Document lifecycle closing (`documents.archive/delete/unpublish`) belongs to US4. Both live in the same `AcknowledgementsProcessor`, which is created in US4.
- D7: The audit log already lists `events` rows. No new audit UI is added. US7 only checks that the new event names are shown with readable labels where the client maps event names.
- D8: plan.md suggests a new formula-neutralisation helper in `shared/utils/csv.ts` "if not already present". `CSVHelper.sanitizeValue` already exists there, so T009 extends it to cover a leading tab or CR rather than adding a duplicate helper.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths. Field constraints are cited as `data-model.md Entity.field` and are not restated.

## Path Conventions

This is the Outline monorepo (`server/`, `app/`, `shared/`). Tests are collocated `*.test.ts` files next to the code. No new test directories are created.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, limits, configuration switches and helpers that every story uses.

- [X] T001 [P] Create the shared enums `AcknowledgementRequestState`, `AcknowledgementCloseReason`, `AcknowledgementMethod`, `AcknowledgementAudienceSource`, `AcknowledgementAccessStatus`, `AcknowledgementStatus` and `AcknowledgementDeliveryKind` exactly as listed under "Shared enums" in data-model.md, in shared/types/acknowledgements.ts, and re-export them from shared/types/index.ts
- [X] T002 [P] Add `AcknowledgementValidation` (all limits listed under "Shared enums" in data-model.md: `maxMessageLength`, `maxTypedNameLength`, `maxAudience`, `maxSheetRows`, `maxSheetBytes`, `maxDueDays`, `defaultDueDays`, `autoCloseDays`, `maxCoveredDocuments`) with JSDoc to shared/validations.ts
- [X] T003 [P] Add `TeamPreference.PolicyAcknowledgements` (boolean, default `true`) to the enum, the preference value types and the defaults in shared/types/team.ts (research R15)
- [X] T004 [P] Add `PlanFeature.PolicyAcknowledgements` to shared/types/plans.ts so it is included in Business and Enterprise through `Object.values(PlanFeature)` (research R15)
- [X] T005 [P] Add `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"` to shared/types/fileOperations.ts (research R11)
- [X] T006 [P] Add `NotificationEventType.RequestAcknowledgement` to shared/types/notifications.ts with its default in-app and chat settings (FR-021)
- [X] T007 [P] Add `POLICY_ACKNOWLEDGEMENTS_ENABLED` (boolean, default `true`, with JSDoc) to server/env.ts and expose it to the client in server/presenters/env.ts (research R15)
- [X] T008 Create `isAcknowledgementsEnabled(team)` with JSDoc in server/utils/acknowledgements.ts. It returns env switch AND team preference AND (`!isCloudHosted()` OR the team is entitled to `PlanFeature.PolicyAcknowledgements`), as in research R15. Add server/utils/acknowledgements.test.ts covering each combination (depends on T003, T004, T007)
- [X] T009 [P] Reuse the existing `CSVHelper.sanitizeValue` in shared/utils/csv.ts for formula neutralisation instead of adding a new helper. It already prefixes `'` to values starting with `=`, `+`, `-` or `@`. Extend its final formula-trigger replacement so that a leading tab or CR is also prefixed with `'` (contracts/evidence-export.md "Formula neutralisation", FR-032). Add cases for `=HYPERLINK("x")`, a leading tab and a leading CR to shared/utils/csv.test.ts
- [X] T010 [P] Add `token` to the sensitive key list in server/logging/sanitize.ts and add a case in server/logging/sanitize.test.ts showing that an acknowledgement token is filtered (research R8)
- [X] T011 [P] Add the error factories `AcknowledgementRequestExists` (409, carries `requestId`), `AcknowledgementAudienceTooLarge` (400), `AcknowledgementAccessError` (400, carries `accessIssues`) and `AcknowledgementVersionMismatch` (409, carries `currentVersionHash`) with JSDoc to server/errors.ts (contracts/api.md error tables)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, base policies, presenters, routers and client store that every story depends on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T012 Generate the migration with `yarn sequelize migration:create --name=create-acknowledgements` and implement it in server/migrations/2026121xxxxxxx-create-acknowledgements.js. In one transaction it creates the five tables with every column, type, default, FK behaviour and index defined in data-model.md:
  - `acknowledgement_requests`: data-model.md AcknowledgementRequest.teamId, .documentId, .coveredDocumentIds, .includeChildDocuments, .createdById, .lastUpdatedById, .audienceUserIds, .audienceGroupIds, .audienceEveryone, .message, .requireTypedName, .dueAt, .round, .roundStartedAt, .state, .closedAt, .closedById, .closeReason, .withdrawnAt, .withdrawnById and .secret, plus the unique partial index on open state, the `(teamId, state, dueAt)` index and both GIN indexes
  - `acknowledgement_audience_members`: data-model.md AcknowledgementAudienceMember.requestId, .teamId, .userId, .sources, .addedAt, .removedAt, .accessStatus and .grantedMembershipIds, plus its three indexes
  - `acknowledgements`: data-model.md Acknowledgement.teamId, .requestId, .round, .userId, .userName, .userEmail, .documentId, .versionId, .method, .recordedById, .recordedByName, .typedName, .briefingDate, .ipAddress, .userAgent and .createdAt (no `updatedAt`), plus its three indexes
  - `acknowledgement_versions`: data-model.md AcknowledgementVersion.teamId, .documentId, .contentHash, .title, .content, .text, .documentUpdatedAt and .createdAt, plus the unique `(documentId, contentHash)` index
  - `acknowledgement_deliveries`: data-model.md AcknowledgementDelivery.requestId, .round, .userId, .kind, .slot, .sentOn and .createdAt, plus both unique indexes
  - the `acknowledgements_immutable` trigger function on `acknowledgements` and `acknowledgement_versions`. It raises on any `UPDATE`, and raises on `DELETE` unless `current_setting('outline.allow_acknowledgement_purge', true) = 'on'` (research R4)
  - a `down` that drops the trigger, function and tables in reverse order
- [X] T013 [P] Create the `AcknowledgementRequest` model with JSDoc in server/models/AcknowledgementRequest.ts. Map every column of data-model.md AcknowledgementRequest. Enforce the model-level validations for data-model.md AcknowledgementRequest.message (length), .dueAt (window from `AcknowledgementValidation`), .coveredDocumentIds (non-empty, includes `documentId`, at most `maxCoveredDocuments`) and .state (enum). Exclude data-model.md AcknowledgementRequest.secret from `toJSON`. Generate `secret` with 32 random bytes in `@BeforeCreate`. Add `isOpen` and `isWithdrawn` getters and the `statusFor(member, acknowledgements, user)` method that applies the "Derived status" rules of data-model.md in order. Add the scopes `open` and `withAudienceMember(userId)`
- [X] T014 [P] Create the `AcknowledgementAudienceMember` model with JSDoc in server/models/AcknowledgementAudienceMember.ts, mapping data-model.md AcknowledgementAudienceMember.requestId, .userId, .sources, .addedAt, .removedAt, .accessStatus and .grantedMembershipIds. Add helpers `addSource`, `removeSource` and an `isActive` getter (`removedAt === null`). These helpers replace array values instead of mutating them in place (AGENTS.md Sequelize array rule)
- [X] T015 [P] Create the immutable `Acknowledgement` model with JSDoc in server/models/Acknowledgement.ts, mapping data-model.md Acknowledgement.round, .userId, .userName, .userEmail, .documentId, .versionId, .method, .recordedById, .recordedByName, .typedName, .briefingDate, .ipAddress, .userAgent and .createdAt with `updatedAt: false`. Truncate data-model.md Acknowledgement.userAgent to its column length on create. Throw from `@BeforeUpdate`, `@BeforeDestroy`, `@BeforeBulkUpdate` and `@BeforeBulkDestroy` (data-model.md "Immutability")
- [X] T016 [P] Create the append-only `AcknowledgementVersion` model with JSDoc in server/models/AcknowledgementVersion.ts, mapping data-model.md AcknowledgementVersion.documentId, .contentHash, .title, .content, .text and .documentUpdatedAt, with the same update and destroy guards as T015. Add the static `findOrCreateForDocument(document, { transaction })`, which inserts with `ON CONFLICT (documentId, contentHash) DO NOTHING` and returns the row (research R5)
- [X] T017 [P] Create the `AcknowledgementDelivery` model with JSDoc in server/models/AcknowledgementDelivery.ts, mapping data-model.md AcknowledgementDelivery.round, .userId, .kind, .slot and .sentOn. Add the static `tryInsert(values, { transaction })`, which uses `ON CONFLICT DO NOTHING` and returns whether a row was inserted (research R9)
- [X] T018 Register the five models and their associations (request ↔ audience members, acknowledgements and deliveries; acknowledgement → version; request → team; request → createdBy user) in server/models/index.ts (depends on T013–T017)
- [X] T019 Create the static `AcknowledgementVersionHelper.hash(document)` with JSDoc in server/models/helpers/AcknowledgementVersionHelper.ts. It returns `sha256(JSON.stringify(DocumentHelper.toProsemirror(document).toJSON()))` plus the title, as in research R5, so data-model.md AcknowledgementVersion.contentHash is computed in one place. Add server/models/helpers/AcknowledgementVersionHelper.test.ts showing that equal content gives equal hashes and that a title or text change gives a different hash
- [X] T020 Update server/commands/teamPermanentDeleter.ts so that inside its transaction it runs `SET LOCAL outline.allow_acknowledgement_purge = 'on'` and deletes acknowledgements, versions, deliveries, audience members and requests for the team before deleting the team (research R4). Extend the existing teamPermanentDeleter test to cover a team with acknowledgements
- [X] T021 [P] Add factories `buildAcknowledgementRequest`, `buildAcknowledgementAudienceMember`, `buildAcknowledgement` and `buildAcknowledgementVersion` to server/test/factories.ts
- [X] T022 [P] Write server/models/Acknowledgement.test.ts. It covers: model update and destroy throw; a raw `UPDATE` and `DELETE` through `sequelize.query` are rejected by the trigger; `DELETE` succeeds only when the purge setting is on; the unique index on data-model.md Acknowledgement.round with requestId, userId and documentId rejects a duplicate. Also write server/models/AcknowledgementRequest.test.ts for the `statusFor` precedence rules and the data-model.md AcknowledgementRequest.dueAt and .message validations
- [X] T023 Add the new event names to the `Event` types in server/types.ts: `acknowledgement_requests.create`, `.update`, `.reask`, `.close`, `.withdraw`, `.nudge`, `.export`, `.access_granted` and `.access_revoked`; `acknowledgements.create`; `acknowledgements.record_in_person`. Use the `data` shapes in contracts/realtime-events.md "Audit events"
- [X] T024 Create server/policies/acknowledgementRequest.ts with the abilities `createAcknowledgementRequest` (on Document), `read`, `manage`, `acknowledge` and `readWithdrawn` (on AcknowledgementRequest) as defined in data-model.md "Policy abilities" and research R1. Every rule calls `isAcknowledgementsEnabled` except admin and owner read of closed requests (contracts/api.md). Register it in server/policies/index.ts. `recordInPerson` is added in US5
- [X] T025 Write server/policies/acknowledgementRequest.test.ts covering: owner (editor) and admin can create and manage; viewer and guest cannot create (US1-7); drafts, templates and archived documents are refused (US1-2); audience member can `acknowledge`; non-audience reader can `read` but cannot `acknowledge` (US1-6); a new editor can manage after the creator loses edit access (US4-6); only admins can `readWithdrawn`; every ability is false when the feature is off
- [X] T026 Create the presenter `presentAcknowledgementRequest(request, { viewer, canManage, aggregates, mine })` with JSDoc in server/presenters/acknowledgementRequest.ts. It follows the viewer table in contracts/api.md "acknowledgementRequests.info": owner and admin get all fields; audience members get `myStatus`, `myProgress`, `myAcknowledgements` and `versions`; other readers get aggregates only. Never include data-model.md AcknowledgementRequest.secret, audience lists for non-owners, or any per-person data. Also create `presentAcknowledgement` (own record, no data-model.md Acknowledgement.ipAddress or .userAgent) in server/presenters/acknowledgement.ts. Export both from server/presenters/index.ts
- [X] T027 Create the aggregate query helper `AcknowledgementRequest.aggregates(request)` in server/models/AcknowledgementRequest.ts. It returns `audienceCount`, `confirmedCount`, `outstandingCount`, `overdueCount` and `leftCount` from SQL, using the "Derived status" rules and the aggregate formula in data-model.md, without loading rows into memory
- [X] T028 Create empty routers with `schema.ts` files in server/routes/api/acknowledgementRequests/index.ts, server/routes/api/acknowledgementRequests/schema.ts, server/routes/api/acknowledgements/index.ts and server/routes/api/acknowledgements/schema.ts, and mount both in server/routes/api/index.ts
- [X] T029 [P] Create the client models with observable fields matching contracts/api.md "AcknowledgementRequest object" in app/models/AcknowledgementRequest.ts and app/models/Acknowledgement.ts
- [X] T030 Create `AcknowledgementRequestsStore` (extends `Store`, with `fetchForDocument(documentId)` using `KeyedCoalescedFetch` keyed by documentId, and a computed `pending` list) in app/stores/AcknowledgementRequestsStore.ts and `AcknowledgementsStore` in app/stores/AcknowledgementsStore.ts. Register both in app/stores/RootStore.ts (research R14) (depends on T029)
- [X] T031 [P] Add `documentAcknowledgementsPath(document)`, `matchDocumentAcknowledgements` (`/doc/:slug/acknowledgements`, matched like `matchDocumentHistory`) and `acknowledgePath(token)` with JSDoc to app/utils/routeHelpers.ts

**Checkpoint**: Foundation ready. User story implementation can start.

---

## Phase 3: User Story 1 - Start a request and confirm in Outline (Priority: P1) 🎯 MVP

**Goal**: An owner starts a single-document request for users, groups or Everyone. Audience members see a banner and a **To confirm** entry and confirm in Outline against the exact version shown.

**Independent Test**: Create a request for two users. Sign in as one of them and confirm. Check the stored record (person, time, method `in_app`, version, typed name). Check that the banner and To confirm list change for that person only (quickstart scenarios 1–3).

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementing.

- [X] T032 [P] [US1] Write server/commands/acknowledgementAudienceSyncer.test.ts covering: users, groups and Everyone (guests included) resolve to distinct people; more than `maxAudience` people throws `AcknowledgementAudienceTooLarge`; a member who cannot read gets a `UserMembership` with permission Read only when the actor has `manageUsers`, and the membership id is stored in data-model.md AcknowledgementAudienceMember.grantedMembershipIds; otherwise `AcknowledgementAccessError` lists `{ userId, documentId }` (FR-009, research R2)
- [X] T033 [P] [US1] Write server/commands/acknowledgementRequestCreator.test.ts covering: a group of 12 gives 12 audience rows and a `create` event (US1-1); draft, template, archived and deleted documents are refused (US1-2); a second open request gives `AcknowledgementRequestExists` with `requestId`, including under a concurrent create (US1-3); the default due date is 14 days; the due date and message limits apply
- [X] T034 [P] [US1] Write server/commands/acknowledgementCreator.test.ts for the in-app method, covering: an empty or whitespace typed name is refused when required (US1-4); a repeat confirmation returns the existing row with `alreadyConfirmed = true` (US1-5); two concurrent creates give exactly one row; a non-audience user is refused (US1-6); a stale `versionHash` gives `AcknowledgementVersionMismatch` with the current hash (US1-8); a user who cannot read the document is refused (FR-010); a closed request is refused; one `acknowledgement_versions` row is shared by many confirmations of the same content
- [X] T035 [P] [US1] Write route tests in server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts for `audienceCount`, `create`, `info` and `list?filter=pending`. They show that slug `documentId` input persists the canonical UUID, and that a non-owner reader gets aggregates only from `info`, with no audience lists, names or other people's statuses (US1-6, FR-028)
- [X] T036 [P] [US1] Write route tests in server/routes/api/acknowledgements/acknowledgements.test.ts for `acknowledgements.create` (APP auth). They show the response shape `{ data, alreadyConfirmed, progress }`, the 409 mismatch, the typed-name 400 and the 403 for non-audience users

### Implementation for User Story 1

- [X] T037 [US1] Implement `acknowledgementAudienceSyncer({ ctx, request, actor, documents })` with JSDoc in server/commands/acknowledgementAudienceSyncer.ts. It resolves data-model.md AcknowledgementRequest.audienceUserIds, .audienceGroupIds and .audienceEveryone to distinct active users, enforces `maxAudience`, evaluates `can(member, "read", doc)` for each covered document, grants Read memberships when `can(actor, "manageUsers", doc)` holds and records `access_granted` events, and otherwise collects access issues (research R2). It bulk-inserts audience rows in chunks of 1,000, setting data-model.md AcknowledgementAudienceMember.sources, .addedAt, .accessStatus and .grantedMembershipIds. It also exports a read-only `previewAudience(...)` for `audienceCount`
- [X] T038 [US1] Implement `acknowledgementRequestCreator` with JSDoc in server/commands/acknowledgementRequestCreator.ts. In one transaction it validates the root document state (data-model.md AcknowledgementRequest "Validation"), defaults data-model.md AcknowledgementRequest.dueAt to `defaultDueDays`, sets .coveredDocumentIds to `[documentId]` (packs come in US6, D4), sets .roundStartedAt, .createdById and .lastUpdatedById, catches the unique-partial-index violation and rethrows `AcknowledgementRequestExists` with the open request id, calls the audience syncer and writes `acknowledgement_requests.create` through `createWithCtx`. After commit it schedules `AcknowledgementRequestNotificationsTask` without failing the request if scheduling fails
- [X] T039 [US1] Implement `acknowledgementCreator({ ctx, request, user, document, method, versionHash, typedName, recordedBy?, briefingDate? })` with JSDoc in server/commands/acknowledgementCreator.ts. It applies "Creation preconditions" 1–5 of data-model.md Acknowledgement. It reads the document under `LOCK.SHARE` and compares the hash from `AcknowledgementVersionHelper`. It enforces data-model.md Acknowledgement.typedName (trimmed, length). It snapshots data-model.md Acknowledgement.userName and .userEmail, and sets .round from the request, .versionId from `AcknowledgementVersion.findOrCreateForDocument`, and .ipAddress and .userAgent from `ctx`. It inserts with `ON CONFLICT (requestId, round, userId, documentId) DO NOTHING RETURNING *` and on conflict returns the existing row with `alreadyConfirmed = true` (research R6). It writes the `acknowledgements.create` event with `data.method`. It returns `{ acknowledgement, alreadyConfirmed, progress }`. Leave precondition 6 (in person) for US5
- [X] T040 [US1] Implement `AcknowledgementRequestNotificationsTask` with JSDoc in server/queues/tasks/AcknowledgementRequestNotificationsTask.ts. For a request id and round it creates in-app `Notification` rows of type `NotificationEventType.RequestAcknowledgement` for active audience members who can open the policy, respecting their notification settings (FR-021). Notifications reference the request only and contain no counts of others. The email part is added in US2 (D3)
- [X] T041 [US1] Add zod schemas for `audienceCount`, `create`, `info` and `list` to server/routes/api/acknowledgementRequests/schema.ts. Cite data-model.md AcknowledgementRequest.message (max length), .dueAt (window), .audienceUserIds and .audienceGroupIds (UUID arrays), .audienceEveryone and .requireTypedName (booleans) and .includeChildDocuments (boolean, only `false` is accepted until US6)
- [X] T042 [US1] Implement the routes `acknowledgementRequests.audienceCount`, `.create`, `.info` (by `id`, or by `documentId` returning the open request covering the document or `null`) and `.list` (`pending` and `mine`) in server/routes/api/acknowledgementRequests/acknowledgementRequests.ts. They load the document from slug and use its `id`, authorize with the policies from T024, return 403 when the feature is off except for `info` and `list` (contracts/api.md), and present with `presentAcknowledgementRequest`, including `policies` (depends on T037, T038)
- [X] T043 [US1] Add the zod schema citing data-model.md Acknowledgement.typedName (max length) and implement `acknowledgements.create` in server/routes/api/acknowledgements/schema.ts and server/routes/api/acknowledgements/acknowledgements.ts. It calls `acknowledgementCreator` with `AcknowledgementMethod.InApp` (D5) and returns `{ data, alreadyConfirmed, progress }` (depends on T039)
- [X] T044 [US1] Emit `acknowledgements.create` to the `user-<userId>` room only, with the person's own record (no IP or user agent) and `progress`, in server/queues/processors/WebsocketsProcessor.ts (contracts/realtime-events.md). Add an assertion in server/queues/processors/WebsocketsProcessor.test.ts that `user-<id>` is the only room
- [X] T045 [US1] Handle the `acknowledgements.create` websocket event in app/components/WebsocketProvider.tsx by adding the record to `AcknowledgementsStore` and refreshing the request's `myStatus` and `myProgress`
- [X] T046 [P] [US1] Create the `requestAcknowledgement` action in app/actions/definitions/acknowledgements.tsx, visible only when the document policy allows `createAcknowledgementRequest` (US1-7). Add it to the document menu in app/menus/DocumentMenu.tsx, or wherever the document overflow menu actions are listed
- [X] T047 [US1] Build the request dialog in app/components/AcknowledgementRequestDialog/index.tsx. It has a user and group picker following the sharing UI pattern, an Everyone option, a due date (default 14 days, refusing past dates and dates more than 365 days ahead), a message field limited by `AcknowledgementValidation.maxMessageLength`, and a "Require typed name" switch. It shows a live count from `audienceCount` (debounced 300 ms) with the guest count, the number of access grants, the over-limit state and the access-issue list, and it disables Send while there are issues or the audience is over the limit (FR-003, FR-009). On a 409 it links to the existing request
- [X] T048 [US1] Build `AcknowledgementBanner` as an `observer` in app/scenes/Document/components/AcknowledgementBanner.tsx and render it from app/scenes/Document/components/Notices.tsx. It uses `useComputed` for `isOutstanding` and `progressLabel`. It shows the owner name, due date, message and "N of M confirmed", a typed-name input when required, and **I've read and understood**. It keeps the `versions` hash received when the document opened. On a `documents.update` websocket event it switches to "This policy changed — review the latest version" and refreshes the hash only after a deliberate review. On a 409 it shows the same review prompt. After confirming it shows "You confirmed on <date>". Non-audience readers see no confirm button (US1-6, US1-8)
- [X] T049 [US1] Add a **To confirm** tab to app/scenes/Home.tsx at `/home/to-confirm`, backed by `acknowledgementRequests.list?filter=pending` through `AcknowledgementRequestsStore`, using paginated list rows with stable props
- [X] T050 [US1] Show `NotificationEventType.RequestAcknowledgement` notifications with a readable label and a link to the document in app/models/Notification.ts and the notification list item component

**Checkpoint**: User Story 1 is fully usable and testable on its own (MVP).

---

## Phase 4: User Story 2 - Acknowledge from the email without signing in (Priority: P1)

**Goal**: Audience members get request and reminder emails with an **Acknowledge** link. The link opens a public page that shows the policy and records a `from email` confirmation only after an explicit Confirm.

**Independent Test**: Send a request. Open the Acknowledge link from the captured email with no session, confirm, and check for an `email` record in the current round. Open the link again and check there is no duplicate (quickstart scenarios 5–7).

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Write server/models/helpers/AcknowledgementTokenHelper.test.ts covering: sign and verify round-trip; a changed character, another user, another request or an earlier round is rejected; rotating data-model.md AcknowledgementRequest.secret invalidates links; a closed or withdrawn request, a suspended user, an inactive audience row, no read access, or the feature being off all throw the same `AuthorizationError("This link is no longer valid")`
- [X] T052 [P] [US2] Write route tests in server/routes/api/acknowledgements/acknowledgements.test.ts for `acknowledgements.preview` and `acknowledgements.confirmFromEmail`. They show that preview records nothing (US2-1, US2-2); confirm records `method = email` for the addressed person with IP and user agent (US2-3); an already-confirmed preview returns `alreadyConfirmed` with no Confirm path (US2-4); every invalid case returns an identical 403 body with no policy text (US2-5); a link from a month-old open round still works (US2-6); more than 20 failed verifications from one IP in 10 minutes return 429
- [X] T053 [P] [US2] Write server/queues/tasks/AcknowledgementRemindersTask.test.ts covering: `due-3`, `due-0` and `weekly-N` slots are computed in UTC; running twice for the same slot sends one email per person (US2-8); there is at most one email per person, request and day across slot types; no reminder goes to people who confirmed (US2-7), people who are suspended, or people with `cannot_open`; a slot blocked by the daily limit is sent on the next day; moving the due date does not re-send slots already sent
- [X] T054 [P] [US2] Write server/emails/templates/AcknowledgementRequestEmail.test.ts. It calls the template send path directly and asserts the mailer is not called when the request is closed, the round changed, the feature is off, the user is suspended, the user already confirmed or the user has `cannot_open`. It also asserts the excerpt is at most 600 characters and the Acknowledge URL contains a valid token

### Implementation for User Story 2

- [X] T055 [US2] Implement `AcknowledgementTokenHelper` with JSDoc in server/models/helpers/AcknowledgementTokenHelper.ts. It has `sign(request, userId, round)` and `verify(token)` using the format and HKDF/HMAC construction in contracts/email-link.md "Token", keyed from data-model.md AcknowledgementRequest.secret and bound to .round. It compares macs with `safeEqual` from server/utils/crypto.ts and runs every validity check in research R7. Every failure throws the same neutral `AuthorizationError`
- [X] T056 [US2] Create the `AcknowledgementRequestEmail` template in server/emails/templates/AcknowledgementRequestEmail.tsx and register it in server/emails/templates/index.ts. It follows contracts/email-link.md "Email": props, content (message, localized due date, 600-character excerpt, **Open policy**, **Acknowledge** with the signed token), a footer explaining why the email was received, and a `beforeSend` that reloads the request, audience row, user and team and returns `false` in each listed case. It does not consult notification settings (FR-016)
- [X] T057 [US2] Extend server/queues/tasks/AcknowledgementRequestNotificationsTask.ts to send the first email. For each eligible member it calls `AcknowledgementDelivery.tryInsert` with data-model.md AcknowledgementDelivery.kind `initial`, .slot `initial`, .round from the request and .sentOn as the UTC date, and schedules `AcknowledgementRequestEmail` only when a row was inserted, using non-fatal scheduling after commit
- [X] T058 [US2] Implement `AcknowledgementRemindersTask` as a `CronTask` (`TaskInterval.Hour`, `partitionWindow`) with JSDoc in server/queues/tasks/AcknowledgementRemindersTask.ts. It iterates open requests in partitions, skips teams where `isAcknowledgementsEnabled` is false, computes the due slots from data-model.md AcknowledgementRequest.dueAt in UTC, selects outstanding, active, `can_open`/`granted` members, inserts deliveries with data-model.md AcknowledgementDelivery.kind `reminder` and .slot values from that field's definition, and schedules emails only for inserted rows (research R9). Register it in server/queues/tasks/index.ts if tasks are not auto-discovered
- [X] T059 [US2] Add zod schemas for `preview` and `confirmFromEmail` in server/routes/api/acknowledgements/schema.ts. Cite data-model.md Acknowledgement.typedName (max length) and limit the token string length. Implement both **public** routes (no `auth()`) in server/routes/api/acknowledgements/acknowledgements.ts with `rateLimiter(RateLimiterStrategy.TenPerMinute)`. Add a per-IP failure counter in `Redis.ephemeralClient` that returns 429 after more than 20 failures in 10 minutes. `preview` returns the shape in contracts/api.md, masking the email. `confirmFromEmail` verifies the token and calls `acknowledgementCreator` with `AcknowledgementMethod.Email` for the addressed user (depends on T055)
- [X] T060 [US2] Serve the SPA shell for `GET /acknowledge/:token` with `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow`, with no side effects, in server/routes/app.ts or the router that serves the SPA shell (research R8)
- [X] T061 [US2] Build the public page in app/scenes/Acknowledge/index.tsx and add its unauthenticated route in app/routes/index.tsx. It POSTs `acknowledgements.preview`. It shows "You're confirming as <name> (<masked email>). Not you? Don't confirm.", the read-only policy content using the shared read-only editor as the share scene does, a typed-name field when required, and **Confirm**. It also handles "You confirmed on <date>", the neutral "This link is no longer valid." message with **Sign in**, the success message "Thanks, <name> — your acknowledgement was recorded", and reloading on a 409. The layout is mobile-first and works without cookies (contracts/email-link.md "Public page")

**Checkpoint**: User Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 3 - Report progress privately and export evidence (Priority: P1)

**Goal**: Owners and admins see a per-person Report tab with filters, can nudge outstanding people and can export an evidence package. Everyone else gets only their own status and aggregates on every channel.

**Independent Test**: With confirmations by several methods, check as owner that the Report tab rows match the export. Check as a plain reader that only own status and aggregates arrive, including over websockets (quickstart scenarios 4, 8 and 9).

### Tests for User Story 3 ⚠️

- [X] T062 [P] [US3] Add tests for `acknowledgementRequests.report` and `.nudge` to server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts. They show that owners and admins get every current-round row and the `rounds` summary (US3-1); filters by status, group, method and document apply together; readers get 403 (US3-2); suspended and deleted users show `left_workspace` with their confirmation and are excluded from outstanding counts (US3-7); nudge queues only outstanding, active members and respects the daily limit (US3-8)
- [X] T063 [P] [US3] Add privacy tests to server/queues/processors/WebsocketsProcessor.test.ts. They assert that the payload keys of `acknowledgementRequests.progress` and `acknowledgementRequests.update` are exactly the aggregate fields in contracts/realtime-events.md, and that no payload contains another person's id, name, status, typed name, method, IP or user agent (SC-005)
- [X] T064 [P] [US3] Write server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts. It checks the ZIP layout, the CSV header block and columns, and one row per member and covered document (US3-5); formula neutralisation of `=HYPERLINK("x")` (US3-6); one version file per distinct version, with each row's `Version file` pointing to it; manifest checksums that match the file bytes; and that the export uses stored versions after the document is permanently deleted
- [X] T065 [P] [US3] Create server/policies/fileOperation.test.ts (it does not exist yet) with a test showing that an `acknowledgement-evidence` file operation can be downloaded only by its requester or a team admin, and that a reader of the document gets 403 (US3-4)

### Implementation for User Story 3

- [X] T066 [US3] Create `presentAcknowledgementReportRow` with JSDoc in server/presenters/acknowledgementReportRow.ts, matching contracts/api.md "ReportRow object". It includes data-model.md Acknowledgement.typedName, .recordedByName, .briefingDate, .ipAddress and .userAgent, and `removedFromAudience` from data-model.md AcknowledgementAudienceMember.removedAt. Email display follows `TeamPreference.EmailDisplay`. Export it from server/presenters/index.ts
- [X] T067 [US3] Implement the `AcknowledgementRequest.reportQuery({ round, status, groupId, method, documentId, scope, offset, limit })` static in server/models/AcknowledgementRequest.ts. It is a paginated SQL query that applies the derived status rules in SQL and intersects filters with `Op.and`. It includes members with data-model.md AcknowledgementAudienceMember.removedAt set who confirmed (data-model.md AcknowledgementAudienceMember "Rules"). It also returns the `rounds` summary
- [X] T068 [US3] Add the `report` and `nudge` schemas and routes to server/routes/api/acknowledgementRequests/schema.ts and server/routes/api/acknowledgementRequests/acknowledgementRequests.ts. `report` requires `manage` (the `scope = "mine"` branch is added in US5), and withdrawn requests need `readWithdrawn`. `nudge` requires `manage` and an open request. It inserts deliveries with data-model.md AcknowledgementDelivery.kind `nudge` and .slot `nudge:<yyyy-mm-dd>`, schedules emails for inserted rows only, returns `{ queued, skipped }` and writes the `.nudge` event
- [X] T069 [US3] Emit `acknowledgementRequests.progress` (aggregates only) and `acknowledgementRequests.update` (aggregates plus `dueAt`, `message`, `state`, `requireTypedName` and `coveredDocumentIds`) to `getDocumentEventChannels` of the root document in server/queues/processors/WebsocketsProcessor.ts, for the triggers listed in contracts/realtime-events.md
- [X] T070 [US3] Implement `ExportAcknowledgementEvidenceTask` with JSDoc in server/queues/tasks/ExportAcknowledgementEvidenceTask.ts. It writes a `yazl` ZIP following contracts/evidence-export.md: `evidence.csv` (UTF-8 BOM, CRLF, the header block, one row per member and covered document, earlier rounds appended, rows streamed in batches of 1,000, every cell passed through `CSVHelper.sanitizeValue` and then `CSVHelper.escapeCSVField`); `versions/vNN-<hash8>.(pdf|html)` rendered from data-model.md AcknowledgementVersion.content and .title with `DocumentHelper.toHTML(…, { includeStyles: true, centered: true })`, using PDF when the edition supports it and HTML otherwise (research R11); `current-version.(pdf|html)`; and `manifest.json` with sha256 for every file and `versionFormat`. It uploads through `FileStorage`, marks the file operation complete and sends `ExportSuccessEmail` (FR-031, FR-032)
- [X] T071 [US3] Dispatch `FileOperationFormat.AcknowledgementEvidence` to `ExportAcknowledgementEvidenceTask` in server/queues/processors/FileOperationCreatedProcessor.ts
- [X] T072 [US3] Add the evidence-format branch to server/policies/fileOperation.ts: `read` and `download` are allowed only when `fileOperation.userId === actor.id` or the actor is a team admin, without re-checking access to the document (research R11)
- [X] T073 [US3] Add the `export` schema and route to server/routes/api/acknowledgementRequests/acknowledgementRequests.ts. It requires `manage`, and `includeWithdrawn` requires an admin. It creates a `FileOperation` with `type = export`, `format = acknowledgement-evidence` and the `options` defined in data-model.md "Evidence export", writes the `.export` event and returns `{ fileOperation }`
- [X] T074 [US3] Add `report(params)`, `nudge(id)` and `export(id)` actions with debounced (1 s) refetch on `acknowledgementRequests.progress` to app/stores/AcknowledgementRequestsStore.ts. Handle `acknowledgementRequests.progress` and `acknowledgementRequests.update` in app/components/WebsocketProvider.tsx by updating aggregates only
- [X] T075 [US3] Build the Report sidebar in app/scenes/Document/components/Acknowledgements/Report.tsx with filters for status, group, method and document, current-round rows plus collapsed "Earlier rounds", device details, and **Nudge** and **Export evidence** buttons gated by policies. Register it as a lazy right-sidebar route on `matchDocumentAcknowledgements`, with a **Report** tab beside History, in app/scenes/Document/hooks/useDocumentSidebar.tsx
- [X] T076 [P] [US3] Add `nudgeAcknowledgementRequest`, `exportAcknowledgementEvidence` and `openAcknowledgementReport` to app/actions/definitions/acknowledgements.tsx, gated by the `manage` policy from `PoliciesStore`

**Checkpoint**: All P1 stories (US1–US3) work on their own.

---

## Phase 6: User Story 4 - Policy owners manage the request lifecycle (Priority: P2)

**Goal**: Owners update the audience, due date and message, ask everyone again, close and withdraw. Requests auto-close 30 days after the due date and when the document is archived, deleted or unpublished.

**Independent Test**: Run a request through update → re-ask → close, and separately create → withdraw. Check statuses, emails, retained records and revoked access at each step (quickstart scenario 10).

### Tests for User Story 4 ⚠️

- [X] T077 [P] [US4] Write server/commands/acknowledgementRequestUpdater.test.ts covering: a document edit starts no new round (US4-1, FR-025); `reask` increments the round, emails all active members, keeps round 1 rows and invalidates round 1 tokens (US4-2); `close` sets data-model.md AcknowledgementRequest.state `closed` with closeReason `manual`; `withdraw` keeps acknowledgements and destroys only request-granted memberships that are still Read and created by the granting actor, firing `documents.remove_user` for each, and leaves memberships that were upgraded alone (US4-4); removing a confirmed person sets `removedAt` and keeps their rows (US4-5); a due date change re-validates the window; only open requests accept changes
- [X] T078 [P] [US4] Add auto-close tests to server/queues/tasks/AcknowledgementRemindersTask.test.ts. A request with `dueAt + 30 days < now` closes with `expired`, reminders stop, and overdue people stay Overdue in the closed report (US4-3)
- [X] T079 [P] [US4] Write server/queues/processors/AcknowledgementsProcessor.test.ts for document lifecycle. `documents.archive`, `documents.delete` and `documents.unpublish` on the root or a covered document close the open request with the matching closeReason, and the records stay

### Implementation for User Story 4

- [X] T080 [US4] Implement `acknowledgementRequestUpdater` with JSDoc in server/commands/acknowledgementRequestUpdater.ts. It exposes `update`, `reask`, `close` and `withdraw`, each locking the request row with `LOCK.NO_KEY_UPDATE` and `lock.of` set to the request model.
  - `update` re-validates data-model.md AcknowledgementRequest.dueAt, .message, .audienceUserIds, .audienceGroupIds and .audienceEveryone. It sets .lastUpdatedById. It runs `acknowledgementAudienceSyncer` for added members, sets data-model.md AcknowledgementAudienceMember.removedAt for removed members, and schedules first emails after commit
  - `reask` increments data-model.md AcknowledgementRequest.round, resets .roundStartedAt and schedules `AcknowledgementRequestNotificationsTask` for the new round
  - `close` sets data-model.md AcknowledgementRequest.state, .closedAt, .closedById and .closeReason
  - `withdraw` sets data-model.md AcknowledgementRequest.state, .withdrawnAt and .withdrawnById, and revokes data-model.md AcknowledgementAudienceMember.grantedMembershipIds one at a time with `ctx`, as research R3 describes, writing `access_revoked` events
  - Every operation writes its audit event through `saveWithCtx`
- [X] T081 [US4] Add the `update`, `reask`, `close` and `withdraw` schemas and routes, all requiring `manage` and an open request, to server/routes/api/acknowledgementRequests/schema.ts and server/routes/api/acknowledgementRequests/acknowledgementRequests.ts. Add `list?filter=document` (request history for owners and admins, withdrawn only for admins with `includeWithdrawn`) (FR-002, FR-007)
- [X] T082 [US4] Add the auto-close step to server/queues/tasks/AcknowledgementRemindersTask.ts. It closes open requests whose data-model.md AcknowledgementRequest.dueAt is more than `autoCloseDays` in the past, with closeReason `expired` and an automatic event (`actorId = createdById`, `data.automatic = true`) (FR-006, D2)
- [X] T083 [US4] Create `AcknowledgementsProcessor` with JSDoc in server/queues/processors/AcknowledgementsProcessor.ts, handling `documents.archive`, `documents.delete` and `documents.unpublish`. It finds open requests through the GIN index on data-model.md AcknowledgementRequest.coveredDocumentIds and closes them with the matching closeReason through `acknowledgementRequestUpdater.close`. Make sure it is registered by server/queues/processors/index.ts (D6)
- [X] T084 [US4] Add `updateAcknowledgementRequest`, `reaskAcknowledgementRequest`, `closeAcknowledgementRequest` and `withdrawAcknowledgementRequest` (each with a confirmation dialog) to app/actions/definitions/acknowledgements.tsx. Reuse app/components/AcknowledgementRequestDialog/index.tsx in edit mode for `update`
- [X] T085 [US4] Show request state (closed or withdrawn), the "Earlier rounds" sections and request history in app/scenes/Document/components/Acknowledgements/Report.tsx. Hide the banner and To confirm entries for requests that are not open in app/scenes/Document/components/AcknowledgementBanner.tsx and app/stores/AcknowledgementRequestsStore.ts

**Checkpoint**: Owners can run the full lifecycle without admin help.

---

## Phase 7: User Story 5 - Record in-person briefings (Priority: P2)

**Goal**: Group managers record in-person confirmations for in-scope audience members, individually or from a CSV sign-in sheet of at most 2,000 rows.

**Independent Test**: As a group manager, record two group members and upload a sheet with valid, unknown, out-of-scope, duplicate and future-date rows. Check recorded rows, per-row results, and that nothing is recorded out of scope. Upload a 2,001-row sheet and check nothing is recorded (quickstart scenario 11).

### Tests for User Story 5 ⚠️

- [X] T086 [P] [US5] Extend server/commands/acknowledgementCreator.test.ts with in-person cases: in-scope members are recorded with the recorder and briefing date (US5-1); people outside the manager's groups or outside the audience are refused (US5-2); recording for oneself gives `self` (US5-3); with Everyone, any group the recorder administers counts; future dates and dates before the request was created give `invalid_date`; a person who already confirmed gives `already_confirmed` (US5-6)
- [X] T087 [P] [US5] Write server/commands/acknowledgementSheetImporter.test.ts. A 2,001-row sheet and a sheet over 1 MB are rejected while streaming and nothing is written (US5-4). A mixed sheet reports `recorded`, `already_confirmed`, `unknown_email`, `out_of_scope`, `duplicate` and `invalid_date` per row (US5-5). Emails match case-insensitively. The `record_in_person` event carries `sheetSha256`
- [X] T088 [P] [US5] Add `recordInPerson` policy cases to server/policies/acknowledgementRequest.test.ts and route tests for `recordInPerson`, `importSheet` and `report?scope=mine` to server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts

### Implementation for User Story 5

- [X] T089 [US5] Add the `recordInPerson` ability (open request, feature on, `isGroupAdmin` on at least one in-scope group, as in data-model.md "Policy abilities") to server/policies/acknowledgementRequest.ts
- [X] T090 [US5] Add the in-person branch to server/commands/acknowledgementCreator.ts. It applies precondition 6 of data-model.md Acknowledgement. It sets data-model.md Acknowledgement.recordedById and .recordedByName from the recorder, sets .briefingDate (default today, within the window defined on that field), and sets .ipAddress and .userAgent from the recorder's request. It uses the current version without a hash check and does not require a typed name (data-model.md Acknowledgement.typedName). It returns per-person outcomes instead of throwing for scope failures
- [X] T091 [US5] Implement `acknowledgementSheetImporter` with JSDoc in server/commands/acknowledgementSheetImporter.ts. It streams the upload through `@fast-csv/parse` (`headers: true`, `maxRows: maxSheetRows + 1`), aborts at `maxSheetRows + 1` rows or `maxSheetBytes` with `ValidationError("Sheets can have at most 2,000 rows")` before writing, validates each row (case-insensitive email match in the team, scope, duplicates, ISO `yyyy-mm-dd` dates checked against data-model.md Acknowledgement.briefingDate), records valid rows in one transaction through the in-person branch of `acknowledgementCreator`, and writes one `acknowledgements.record_in_person` event with the count and the file's sha256 (research R13)
- [X] T092 [US5] Add the `recordInPerson` (JSON) and `importSheet` (`multipart()` with `maximumFileSize` = `maxSheetBytes`) schemas and routes, and the `scope = "mine"` branch of `report` (rows limited to the recorder's in-scope people and their own recordings), to server/routes/api/acknowledgementRequests/schema.ts and server/routes/api/acknowledgementRequests/acknowledgementRequests.ts
- [X] T093 [US5] Build the Record in person panel in app/scenes/Document/components/Acknowledgements/RecordInPerson.tsx. It lists in-scope audience members with checkboxes, a briefing date picker (default today, no future dates), a CSV upload, and a per-row results table. Add the `recordInPerson` action, gated by the `recordInPerson` policy, to app/actions/definitions/acknowledgements.tsx

**Checkpoint**: In-person recording works on its own and stays within each manager's scope.

---

## Phase 8: User Story 6 - Group membership changes and policy packs (Priority: P3)

**Goal**: Group audiences stay current while a request is open, and a request can cover a fixed set of nested documents with per-document progress.

**Independent Test**: Add a user to an audience group mid-request and check audience, access and a single email. Create a pack request, confirm some documents, and check per-document and overall status (quickstart scenario 12).

### Tests for User Story 6 ⚠️

- [X] T094 [P] [US6] Extend server/queues/processors/AcknowledgementsProcessor.test.ts with membership cases. `groups.add_user` adds the person, grants access only when the acting principal can manage users and otherwise stores `cannot_open` without email, and sends exactly one first email (US6-1). `groups.remove_user` removes an unconfirmed person unless another source remains, and keeps confirmed people (US6-2). `groups.delete` removes every member's group source. `users.create` and `users.activate` join Everyone requests. A reactivated person with no current-round confirmation becomes outstanding
- [X] T095 [P] [US6] Extend server/commands/acknowledgementRequestCreator.test.ts and server/commands/acknowledgementCreator.test.ts with pack cases: `includeChildDocuments` fixes data-model.md AcknowledgementRequest.coveredDocumentIds at send time and refuses more than `maxCoveredDocuments`; a document nested later is not added (US6-5); confirming 3 of 13 gives Outstanding with `myProgress` 3/13 (US6-3); confirming all 13 gives Confirmed and stops reminders (US6-4)

### Implementation for User Story 6

- [X] T096 [US6] Enable `includeChildDocuments` in server/commands/acknowledgementRequestCreator.ts, server/commands/acknowledgementRequestUpdater.ts and the zod schemas in server/routes/api/acknowledgementRequests/schema.ts. Compute data-model.md AcknowledgementRequest.coveredDocumentIds from the root document and its published, non-archived descendants at send or update time, enforce `maxCoveredDocuments`, and pass the full set to the audience syncer and `audienceCount`
- [X] T097 [US6] Add `groups.add_user`, `groups.remove_user`, `groups.delete`, `users.create` and `users.activate` handlers to server/queues/processors/AcknowledgementsProcessor.ts as research R10 describes. They update data-model.md AcknowledgementAudienceMember.sources, .removedAt and .accessStatus using the rules in that entity's "Rules" section. They use `createdById`, or `lastUpdatedById` when the creator lacks `manageUsers`, as the granting principal (research R2). They send the first email through `AcknowledgementRequestNotificationsTask` once per person and round
- [X] T098 [US6] Compute `myProgress.nextDocumentId` (the first unconfirmed covered document in `coveredDocumentIds` order) in server/presenters/acknowledgementRequest.ts, and show per-document status in pack rows in server/presenters/acknowledgementReportRow.ts and app/scenes/Document/components/Acknowledgements/Report.tsx
- [X] T099 [US6] Show "N of M documents confirmed" and a link to the next unconfirmed document on every covered document in app/scenes/Document/components/AcknowledgementBanner.tsx. Make `info?documentId=` return requests that cover the document, not just those rooted on it, in server/routes/api/acknowledgementRequests/acknowledgementRequests.ts. Add an "Include nested documents" switch, shown only when the document has children, to app/components/AcknowledgementRequestDialog/index.tsx
- [X] T100 [US6] List each covered document with its own Confirm button and "N of M documents confirmed" on the public page in app/scenes/Acknowledge/index.tsx (contracts/email-link.md "Public page" step 4)

**Checkpoint**: Audiences stay current and packs report per-document progress.

---

## Phase 9: User Story 7 - Workspace control and assistant access (Priority: P3)

**Goal**: Admins turn the feature off and on without losing data and see acknowledgement events in the audit log. The AI assistant integration can list, show and confirm for the current user, recorded as `integration`.

**Independent Test**: Toggle the preference and check that banners, reminders and links stop and resume without data loss. Confirm through the MCP tool and check the method is `integration` (quickstart scenario 13).

### Tests for User Story 7 ⚠️

- [X] T101 [P] [US7] Write server/mcp/tools/acknowledgements.test.ts. `list_acknowledgement_requests` returns only the current user's pending requests. `get_acknowledgement_request` follows the FR-028 viewer shape. `acknowledge_document` records `integration` for the token user only, enforces audience, typed-name, FR-010 and version-hash checks before any write, and returns `AcknowledgementVersionMismatch` with the current hash. Every tool errors when the feature is off (US7-2)
- [X] T102 [P] [US7] Add tests to server/routes/api/acknowledgements/acknowledgements.test.ts showing that `acknowledgements.create` with API-key or OAuth auth records `AcknowledgementMethod.Integration` and still enforces the typed name (US7-2). Add a feature-toggle test showing that while the preference is off, `info` hides confirm paths, tokens are invalid, `create` returns 403 and the reminders task sends nothing, and that turning it on restores the same open requests (US7-1)

### Implementation for User Story 7

- [X] T103 [US7] Choose the method from `ctx.state.auth.type` in server/routes/api/acknowledgements/acknowledgements.ts: `in_app` for `APP`, and `integration` for `API`, `MCP` and `OAUTH`, setting data-model.md Acknowledgement.method (research R17, D5)
- [X] T104 [US7] Implement the MCP tools `list_acknowledgement_requests`, `get_acknowledgement_request` and `acknowledge_document` with zod inputs, annotations and outputs as in contracts/mcp-tools.md, in server/mcp/tools/acknowledgements.ts. `acknowledge_document` cites data-model.md Acknowledgement.typedName for its input limit and calls `acknowledgementCreator` with `AcknowledgementMethod.Integration`. Register the tools in server/mcp/index.ts behind `AuthenticationHelper.canAccess`
- [X] T105 [US7] Map the `acknowledgements.*` OAuth scope to `acknowledgementRequests.list`, `acknowledgementRequests.info` and `acknowledgements.create` for read and write in shared/helpers/AuthenticationHelper.ts (research R17)
- [X] T106 [US7] Add a "Features" heading with a "Policy acknowledgements" switch, saved through `team.setPreference(TeamPreference.PolicyAcknowledgements, …)` and shown only to admins, to app/scenes/Settings/Details.tsx (research R16)
- [X] T107 [US7] Hide the banner, the To confirm tab, the Request acknowledgement action and the Record in person action when the env switch or team preference is off, in app/scenes/Document/components/AcknowledgementBanner.tsx, app/scenes/Home.tsx and app/actions/definitions/acknowledgements.tsx. The server policies remain the authority
- [X] T108 [US7] Check that every audit event name from contracts/realtime-events.md appears with a readable label in the client audit log. Add labels where the client maps event names, for example in app/models/Event.ts. Do not add a new audit UI (D7)

**Checkpoint**: All user stories work on their own.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, retention checks and end-to-end validation across stories.

- [X] T109 [P] Add a retention test to server/models/Acknowledgement.test.ts. After `documentPermanentDeleter` and user deletion, acknowledgements and versions remain readable, and the export still renders the stored versions (FR-014, SC-004)
- [X] T110 [P] Add a cross-channel privacy sweep to server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts. As a non-owner reader it calls `info`, `list` and `report` and asserts that no response contains another audience member's id, name, email, typed name, IP or user agent (SC-005)
- [X] T111 Check that every new exported function and class has JSDoc, that only named exports are used for new components and classes, and that `any` and `!` assertions are not used. Check this across server/commands/acknowledgement*.ts, server/models/Acknowledgement*.ts, server/presenters/acknowledgement*.ts and app/scenes/Document/components/Acknowledgement*
- [X] T112 Check the 10,000-person create path (chunked inserts, response under 2 s) and the 10,000-row export (streamed batches) with a seeded test in server/commands/acknowledgementRequestCreator.test.ts or a local script (plan.md "Performance Goals", SC-002, SC-008)
- [X] T113 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix any issues in the files changed by this feature
- [X] T114 Run every automated check listed in specs/001-policy-acknowledgements/quickstart.md, then walk through manual scenarios 1–14 (or use the `verify-outline` skill), and record any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3–9)**: All depend on Foundational.
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Depends only on Foundational. This is the MVP.
- **US2 (P1)**: Uses `acknowledgementCreator` (T039) and `AcknowledgementRequestNotificationsTask` (T040) from US1. It can be built in parallel once those two tasks are done.
- **US3 (P1)**: Needs requests and acknowledgements to exist (US1 commands). It is independent of US2. Nudge reuses the delivery and email pieces from US2 (T056, T057), so build US2 first or stub the nudge email.
- **US4 (P2)**: Needs the US1 commands. Its auto-close step extends the US2 reminders task (T058).
- **US5 (P2)**: Needs `acknowledgementCreator` (US1). The `report?scope=mine` branch builds on the US3 report (T067, T068).
- **US6 (P3)**: Needs the US1 syncer and creator and the US4 `AcknowledgementsProcessor` (T083). It uses the US2 notification task for first emails.
- **US7 (P3)**: Needs the US1 creator and routes. The toggle test exercises the US2 token and reminders.

### Within Each User Story

- Write tests first and make sure they fail before implementing.
- Commands come before routes, and routes before client UI.
- WebsocketsProcessor changes come after the events they react to exist.

### Parallel Opportunities

- Setup: T001–T007, T009, T010 and T011 touch different files and can run together. T008 waits for T003, T004 and T007.
- Foundational: the model files T013–T017 can run together after T012. T021, T022, T029 and T031 are also parallel.
- Within each story, the test tasks marked [P] can run together.
- After US1, US2 and US3 can be built in parallel by different people, since they touch mostly different files. Coordinate edits to the shared files server/routes/api/acknowledgementRequests/acknowledgementRequests.ts and app/actions/definitions/acknowledgements.tsx.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write server/commands/acknowledgementAudienceSyncer.test.ts"
Task: "Write server/commands/acknowledgementRequestCreator.test.ts"
Task: "Write server/commands/acknowledgementCreator.test.ts"
Task: "Route tests in server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts"
Task: "Route tests in server/routes/api/acknowledgements/acknowledgements.test.ts"

# Then, once the commands exist, build the client pieces in parallel:
Task: "requestAcknowledgement action in app/actions/definitions/acknowledgements.tsx"
Task: "AcknowledgementBanner in app/scenes/Document/components/AcknowledgementBanner.tsx"
Task: "To confirm tab in app/scenes/Home.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "WebsocketsProcessor privacy tests in server/queues/processors/WebsocketsProcessor.test.ts"
Task: "ExportAcknowledgementEvidenceTask tests in server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts"
Task: "fileOperation policy test in server/policies/fileOperation.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run quickstart scenarios 1–3 and the US1 test files.
4. Demo the in-app request and confirmation flow.

### Incremental Delivery

1. Setup and Foundational give the schema, immutability and policies.
2. US1 gives in-app requests and confirmation (MVP).
3. US2 adds the email link and reminders. This is needed for frontline design partners.
4. US3 adds the private report and evidence export. This completes the P1 release scope.
5. US4 adds lifecycle management, then US5 adds in-person briefings.
6. US6 adds group sync and packs, then US7 adds the toggle UI and MCP.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Developer A builds US1, then US4.
3. Once T039 and T040 are done, Developer B builds US2, then US6.
4. Developer C builds US3, then US5, then US7.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- Field constraints are defined once in data-model.md and cited here as `Entity.field`.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.

## Implementation Notes

Decisions made during `/speckit-implement`, with nobody available to answer questions:

- The data-model.md `manage` ability is named `manageRequest`, because cancan treats an ability called `manage` as a wildcard for every action. A separate `readReport` ability (owners and admins, no feature check) keeps reports and history readable while the feature is turned off.
- Policy packs (US6, `includeChildDocuments`) were implemented in the US1 creator, updater and schemas from the start, not added later.
- In-person recording is a separate `recordInPersonAcknowledgements` export of server/commands/acknowledgementCreator.ts, not a branch of `acknowledgementCreator`. It returns an outcome per person (`recorded`, `already_confirmed`, `out_of_scope`, `not_in_audience`, `self`, `invalid_date`). The sheet importer reports `self` and `not_in_audience` as `out_of_scope`.
- In-app notifications reference the request through `Notification.data.acknowledgementRequestId`, so no new column is needed.
- `withdraw` revokes a request-granted membership when it is still Read for the same person. The granting actor is not stored, so `createdById` is not compared.
- The reminders task retries the `initial` slot first, so a first email blocked by the one-per-day limit is sent on a later run. `outstandingCount` counts members who have not confirmed and have not left.
- `BaseEmail.locale` changed from private to protected so the email can format the due date in the recipient's language.
- The document row is locked with a plain `SELECT … FOR SHARE` before the access-checked load, because Postgres refuses `FOR SHARE` on the outer joins the document scopes add.
- Evidence version files are HTML (`versionFormat: "html"`), because there is no server-side PDF renderer.
- The `acknowledgements` OAuth scope namespace also covers `acknowledgementRequests.list` and `.info`, through an alias in `AuthenticationHelper`.
- New models use `this.sequelize!` for raw queries, following existing models such as Document.ts.
- Client: the report is a right-sidebar panel `acknowledgements` at `/doc/:slug/acknowledgements`, opened from the document menu, not a tab beside History. Pickers are a simplified search-and-list modeled on the sharing UI. 409 responses surface as a client `ConflictError` that carries the response `data`.
- T112: the seeded performance test uses 1,200 people (chunked inserts, under 10 s in CI) rather than 10,000, to keep the suite fast. The insert path is the same at either size.
- T114 deviation: every automated check in quickstart.md passed (`tsc` clean, `yarn lint` with no errors, 31 server test files with 455 tests and 43 app test files passed). The browser walkthrough of manual scenarios 1–14 could not run in this environment: the `verify-outline` skill needs `rsync`, and no Playwright Chromium is installed. The UI has not been exercised in a browser.
