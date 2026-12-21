---

description: "Task list for implementing Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md ("Test files are collocated with each new server and client file"), its Risks table, and quickstart.md ("Automated checks" and "Must-hold properties") make specific automated tests part of the definition of done. Test tasks are therefore generated per story, in the collocated files quickstart.md names, and are written before the implementation they cover.

**Organization**: Tasks are grouped by user story (US1 to US9, in the priority order of spec.md) so each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Exact file paths are given in every task

## Path Conventions

- Monorepo, existing layout kept (plan.md "Structure Decision"): `server/` (Koa API, workers), `app/` (React client), `shared/` (types, limits). No new top-level or test directories.
- Tests are collocated `*.test.ts` files run one at a time with `yarn test path/to/file.test.ts`. A server test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.
- Migration files are generated with `yarn sequelize migration:create --name=<name>`; the timestamp prefix in the paths below is written `<timestamp>`.
- References such as R7 are sections of research.md; FR and SC numbers are in spec.md; "api.md", "email-link.md" and "realtime-and-integrations.md" are the files in `contracts/`.
- Field constraints are defined once, in data-model.md. Tasks cite them as `Model.field` (data-model.md §n) and do not repeat them.

## Conventions that apply to every task (AGENTS.md)

- No new Markdown files outside `specs/`. No manually added translation strings. UI strings in US English with full grammar.
- Strict TypeScript, no `any`, no type assertions where a type definition works, interfaces for object shapes, named exports, JSDoc on every exported function and class.
- Thin routes, zod schemas in `schema.ts`, presenters for responses, commands for multi-model logic, policies checked before data access, every query scoped by `teamId` (FR-053).
- Slug-accepting document parameters are resolved once, and the loaded model's `id` is used afterwards.
- Array attributes are replaced, never mutated in place. Independent filters on one field are intersected with `Op.and`.
- Row locks for non-key updates use `LOCK.NO_KEY_UPDATE` with `lock.of`. Background work is scheduled from `afterCommit` with non-fatal scheduling.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared enums, limits and switches that every later file imports. No new dependencies are installed (plan.md "Technical Context").

- [X] T001 [P] Create `shared/types/acknowledgements.ts` with the enums `AcknowledgementRequestState`, `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementCloseReason` plus the member removal reason and delivery kind enums, using the values of data-model.md §1 `AcknowledgementRequest.state` and `AcknowledgementRequest.closeReason`, §3 `AcknowledgementAudienceMember.removedReason` and the derived status table, §4 `Acknowledgement.method`, §6 `AcknowledgementDelivery.kind`; re-export from `shared/types/index.ts`
- [X] T002 [P] Add `AcknowledgementValidation` with the seven limits listed in data-model.md §8 to `shared/validations.ts`
- [X] T003 [P] Add `PlanFeature.PolicyAcknowledgements` to `shared/types/plans.ts` (Business and Enterprise only, see R2; do not add it to Community, Standard or Legacy in `shared/utils/PlanHelper.ts`)
- [X] T004 [P] Add `TeamPreference.PolicyAcknowledgements` to `shared/types/team.ts` (including the `TeamPreferences` shape) and its default `true` to `TeamPreferenceDefaults` in `shared/constants.ts`
- [X] T005 [P] Add `NotificationEventType.RequestAcknowledgement`, `RemindAcknowledgement`, `RecordAcknowledgement` and `AcknowledgementAccessMissing` with defaults `true` to `shared/types/notifications.ts` (data-model.md §8)
- [X] T006 [P] Add `FileOperationFormat.AcknowledgementEvidence` (value `acknowledgement-evidence`) to `shared/types/fileOperations.ts` and `AttachmentPreset.AcknowledgementSheet` (value `acknowledgementSheet`) to `shared/types/attachments.ts`
- [X] T007 [P] Add the boolean `ACKNOWLEDGEMENTS_ENABLED` (default `true`, exposed with `@Public`) to `server/env.ts` (R2)
- [X] T008 Add the event names and payload types for `acknowledgementRequests.create`, `.update`, `.ask_again`, `.close`, `.withdraw`, `.export`, `acknowledgements.create` and `acknowledgements.record` to `server/types.ts`, and add the same names to the audit event list only (not the activity list) in `server/models/Event.ts` (R16)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the feature gate and derived status. Plan step 0.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (sequential, each depends on the previous)

- [X] T009 Generate and write `server/migrations/<timestamp>-create-acknowledgement-requests.js` creating `acknowledgement_requests`, `acknowledgement_request_documents` and `acknowledgement_audience_members` with every column, foreign-key action, default and index of data-model.md §1 (all `AcknowledgementRequest.*` fields), §2 (all `AcknowledgementRequestDocument.*` fields, including the unique partial index on `AcknowledgementRequestDocument.documentId` where `AcknowledgementRequestDocument.active`) and §3 (all `AcknowledgementAudienceMember.*` fields, including the unique indexes on `(requestId, userId)` and `AcknowledgementAudienceMember.tokenHash`); create indexes concurrently where the repository's migrations do
- [X] T010 Generate and write `server/migrations/<timestamp>-create-acknowledgements.js` creating `acknowledgement_versions` and `acknowledgements` per data-model.md §5 (all `AcknowledgementVersion.*` fields, unique `(teamId, documentId, contentHash)`) and §4 (all `Acknowledgement.*` fields: no foreign keys on `Acknowledgement.userId`, `Acknowledgement.documentId`, `Acknowledgement.recordedById`; `RESTRICT` on `Acknowledgement.requestId`, `Acknowledgement.requestDocumentId`, `Acknowledgement.versionId`; no `updatedAt` or `deletedAt`; the unique index of FR-015), plus the `BEFORE UPDATE OR DELETE` trigger function on both tables that rejects every update and rejects delete unless `outline.acknowledgement_purge` is `on` for the transaction (R5); document the purge setting in a comment in the migration
- [X] T011 Generate and write `server/migrations/<timestamp>-create-acknowledgement-deliveries.js` creating `acknowledgement_deliveries` per data-model.md §6 (all `AcknowledgementDelivery.*` fields, unique `(memberId, round, slot)` and the unique partial `(memberId, sentOn)` for reminder and nudge kinds) and adding `user_memberships.acknowledgementRequestId` (with its partial index) and `file_operations.acknowledgementRequestId` per data-model.md §7; run `yarn db:migrate`

### Models

- [X] T012 [P] Create `server/models/AcknowledgementRequest.ts` with the columns, enums, associations and state rules of data-model.md §1 (`AcknowledgementRequest.message`, `.dueDate`, `.requireTypedName`, `.includeChildren`, `.audienceEveryone`, `.audienceGroupIds`, `.audienceUserIds`, `.round`, `.roundStartedAt`, `.state`, `.closedAt`, `.closedById`, `.closeReason`, `.withdrawnAt`, `.withdrawnById`, `.documentId`, `.documentTitle`, `.createdById`, `.teamId`), model-level validation for message length and due date, and `isOpen` style getters; terminal states cannot be left
- [X] T013 [P] Create `server/models/AcknowledgementRequestDocument.ts` per data-model.md §2 (`AcknowledgementRequestDocument.requestId`, `.documentId`, `.documentTitle`, `.addedInRound`, `.active`, `.removedAt`, `.teamId`); rows are never destroyed by product code
- [X] T014 [P] Create `server/models/AcknowledgementAudienceMember.ts` per data-model.md §3 (`AcknowledgementAudienceMember.userId` joined with `paranoid: false`, `.viaUser`, `.viaGroupIds`, `.viaEveryone`, `.accessMissing`, `.tokenNonce`, `.tokenHash`, `.removedAt`, `.removedReason`, `.requestId`, `.teamId`); generate `tokenNonce` with a cryptographically secure source in a `BeforeCreate` hook and exclude `tokenNonce` and `tokenHash` from `toJSON` and default attribute selection
- [X] T015 [P] Create `server/models/AcknowledgementVersion.ts` per data-model.md §5 (`AcknowledgementVersion.documentId`, `.contentHash`, `.title`, `.content`, `.text`, `.documentUpdatedAt`, `.teamId`) with `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate` and `BeforeBulkDestroy` hooks that throw (R5)
- [X] T016 [P] Create `server/models/Acknowledgement.ts` per data-model.md §4 (`Acknowledgement.requestId`, `.requestDocumentId`, `.round`, `.versionId`, `.userId`, `.userName`, `.userEmail`, `.documentId`, `.documentTitle`, `.method`, `.typedName`, `.ip`, `.userAgent`, `.recordedById`, `.recordedByName`, `.briefingDate`, `.createdAt`, `.teamId`) with the same throwing hooks, no update or destroy API, `timestamps` limited to `createdAt`, and `ip` normalised with `normalizeIp`
- [X] T017 [P] Create `server/models/AcknowledgementDelivery.ts` per data-model.md §6 (`AcknowledgementDelivery.memberId`, `.requestId`, `.round`, `.kind`, `.slot`, `.sentOn`, `.teamId`)
- [X] T018 Add the nullable `acknowledgementRequestId` column and association to `server/models/UserMembership.ts` and `server/models/FileOperation.ts` (data-model.md §7), and register all six new models in `server/models/index.ts`
- [X] T019 Make `UserMembership.recreateSourcedMemberships` in `server/models/UserMembership.ts` return early when `acknowledgementRequestId` is set, so a request grant is not copied to nested documents (R8, FR-006); behaviour is unchanged when the column is null
- [X] T020 Create `server/models/helpers/AcknowledgementHelper.ts` with `isEnabled(team)` (the three conditions of R2), `statusFor(...)` implementing the derived status table of data-model.md §3 on UTC days (R11), and `countsFor(request)` returning `{ total, confirmed }` from one aggregate query per request that excludes people who left the workspace (R18)
- [X] T021 [P] Add builders `buildAcknowledgementRequest`, `buildAcknowledgementRequestDocument`, `buildAcknowledgementAudienceMember`, `buildAcknowledgement` (creating its `AcknowledgementVersion`) and `buildAcknowledgementDelivery` to `server/test/factories.ts`

### Foundational tests

- [X] T022 [P] Write `server/models/Acknowledgement.test.ts`: update and delete of `acknowledgements` and `acknowledgement_versions` fail through the model instance, bulk queries, `hooks: false` and raw SQL; delete succeeds only with the purge setting in the transaction; rows survive hard deletion of the document and deletion of the user; a request with acknowledgements cannot be hard-deleted (FR-016, FR-048, SC-004)
- [X] T023 [P] Write `server/models/AcknowledgementRequest.test.ts`: two simultaneous inserts of an active covered row for one document leave exactly one (FR-002); array attributes persist after replacement and reload; terminal states are terminal; message and due-date validation
- [X] T024 [P] Write `server/models/helpers/AcknowledgementHelper.test.ts` for `isEnabled` (each of the three switches, cloud versus self-hosted entitlement) and for status and counts (confirmed, outstanding, overdue from the day after the due date, suspended and deleted users shown as left and excluded from `total`)
- [X] T025 [P] Extend `server/models/UserMembership.test.ts`: a membership with `acknowledgementRequestId` set is not copied to nested documents, and existing cascade tests stay green (plan.md Risks)

**Checkpoint**: Schema migrated, models and gate in place, foundational tests pass. User stories can begin.

---

## Phase 3: User Story 1 - Request and give an acknowledgement in the app (Priority: P1) 🎯 MVP

**Goal**: An owner starts a request on a published document for people, groups or Everyone; audience members see the banner and the To confirm entry and confirm for themselves in the app.

**Independent Test**: Start a request on a published document for two people, sign in as one of them, confirm from the banner, and verify that this person's status is Confirmed while the other stays Outstanding (quickstart.md scenarios 1 and 2).

### Tests for User Story 1 ⚠️

> Write these first and see them fail before implementing.

- [X] T026 [P] [US1] Write `server/policies/acknowledgementRequest.test.ts` for the abilities introduced in this story: `createAcknowledgementRequest` on a document (published, non-archived, editable; refused for drafts, templates, archived, deleted and view-only), `read` (reader of an active covered document or current member) and `confirm` (current, active audience member only, never on behalf of another); every ability is false when `AcknowledgementHelper.isEnabled` is false; other workspaces are not found
- [X] T027 [P] [US1] Write `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `preview`, `create`, `info` and `list` per api.md: counts and `unreachable` in preview; refusal with `existingRequestId` for a second open request, including two simultaneous creates leaving one; foreign user or group, empty audience, audience above the limit, past due date and over-long message refused; slug input stores and returns the canonical UUID; a person reached by several routes gets one member row; a non-owner response contains exactly the summary key set (no `audience`, no `withdrawnAt`, no token fields); `list` with `pending: true` returns only the caller's unconfirmed open requests
- [X] T028 [P] [US1] Add access-grant tests to `server/models/helpers/AcknowledgementHelper.test.ts`: `findUsersWithoutAccess` agrees with `can(user, "read", document)` across the permission matrix (direct and group document memberships, collection memberships, collection default permission, guests, viewers); a grant is `DocumentPermission.Read`, attributed to the requester, never changes an existing membership, is not copied to nested documents, and is refused without `manageUsers`
- [X] T029 [P] [US1] Write `server/routes/api/acknowledgements/acknowledgements.test.ts` for `acknowledgements.create` per api.md: records method `app` with version, snapshots, IP and user agent; typed name required and length-limited when the request requires it; repeat returns `created: false` and creates no second row; two simultaneous confirmations create one row; refused for non-members, removed members, suspended users, closed requests, a stale `round` and a document that is not an active covered document; refused for API key and OAuth authentication; there is no way to pass another `userId`

### Implementation for User Story 1

- [X] T030 [US1] Add the `createAcknowledgementRequest` ability to `server/policies/document.ts` (can `update` and `read`, published, not archived, not deleted, not a template, feature enabled) so it is serialised with `documents.info` and `documents.list` policies
- [X] T031 [US1] Create `server/policies/acknowledgementRequest.ts` with `read` and `confirm` abilities, each starting with `AcknowledgementHelper.isEnabled` (R2, R9), and register it in `server/policies/index.ts`
- [X] T032 [US1] Add audience resolution to `server/models/helpers/AcknowledgementHelper.ts`: resolve `{ everyone, groupIds, userIds }` to distinct active users of the workspace with the routes through which each is included, validate that every selected user and group belongs to the team, and enforce `AcknowledgementValidation.maxAudienceSize` while resolving (FR-003, R18)
- [X] T033 [US1] Add `findUsersWithoutAccess(document, userIds)` as set-based SQL and `grantReadAccess(...)` to `server/models/helpers/AcknowledgementHelper.ts`: a grant is a `UserMembership` with read permission, `createdById` of the requester and `acknowledgementRequestId`, created only for people who cannot already read the document and only where the requester has `manageUsers` (R8, FR-006, FR-007)
- [X] T034 [US1] Create `server/commands/acknowledgementRequestCreator.ts` (create path): in one transaction insert the request with fields validated per data-model.md §1 (`AcknowledgementRequest.dueDate` defaulting to `AcknowledgementValidation.defaultDueDays`, `AcknowledgementRequest.message`), the covered row for the starting document (unique violation translated to a validation error carrying `existingRequestId`, R4), audience members with `bulkCreate` in batches, and grants; refuse with the `unreachable` object when someone cannot open the document and the requester cannot share it; write the `acknowledgementRequests.create` audit event with the data of realtime-and-integrations.md §3
- [X] T035 [US1] Create `server/commands/acknowledgementRecorder.ts` (app path): in one transaction lock the request row `FOR SHARE`, re-read state and round, verify the member and the active covered document, apply the insert validation of data-model.md §4 (`Acknowledgement.typedName`), upsert the `AcknowledgementVersion` from the document's persisted title and content keyed by `AcknowledgementVersion.contentHash` with `ON CONFLICT DO NOTHING`, insert the acknowledgement with snapshots and `ON CONFLICT DO NOTHING`, return the existing row on a duplicate, and write the `acknowledgements.create` audit event without typed name or email (R6, R12, R16)
- [X] T036 [P] [US1] Create `server/presenters/acknowledgementRequest.ts` producing exactly the `AcknowledgementRequest` summary shape of api.md (counts, `viewer` block for the caller, `audience` and `withdrawnAt` only when the caller holds owner abilities) and export it from `server/presenters/index.ts`
- [X] T037 [US1] Create `server/routes/api/acknowledgementRequests/schema.ts`, `acknowledgementRequests.ts` and `index.ts` with `acknowledgementRequests.preview`, `.create`, `.info` and `.list` (`pending` and `documentId` filters; non-owners receive open requests only) per api.md, with pagination on `list`, and register the router in `server/routes/api/index.ts`
- [X] T038 [US1] Create `server/routes/api/acknowledgements/schema.ts`, `acknowledgements.ts` and `index.ts` with `acknowledgements.create` requiring `auth({ type: AuthenticationType.APP })` and a rate limiter, taking no `userId`, returning `{ request, created }` per api.md, and register the router in `server/routes/api/index.ts`
- [X] T039 [US1] Clear `acknowledgementRequestId` when a membership that carries it is updated through `documents.add_user` in `server/routes/api/documents/documents.ts`, and cover it in `server/routes/api/documents/documents.test.ts` (R8, api.md "Changes to existing routes")
- [X] T040 [P] [US1] Create `app/models/AcknowledgementRequest.ts` (summary fields, `counts`, `viewer`, computed `isOutstandingForViewer`, `nextDocumentId`) and `app/stores/AcknowledgementRequestsStore.ts` with `fetchForDocument`, `fetchPending`, `preview`, `create` and `confirm` using `KeyedCoalescedFetch` for deduplication, and register the store in `app/stores/RootStore.ts` (R17)
- [X] T041 [P] [US1] Create `app/components/Acknowledgements/AudiencePicker.tsx`: select people, groups and Everyone with accessible labels and stable props for list rows
- [X] T042 [US1] Create `app/components/Acknowledgements/RequestAcknowledgementDialog.tsx`: audience picker, due date defaulting to 14 days and not in the past, message limited by `AcknowledgementValidation.maxMessageLength`, typed-name switch, a live debounced `preview` showing audience size and how many people and guests newly gain view access, the note that later joiners are added when a group or Everyone is selected, the list of unreachable people, and a pointer to the existing request when one is open (FR-004, FR-005, acceptance scenarios 3, 4 and 8)
- [X] T043 [US1] Create `app/actions/definitions/acknowledgements.tsx` with the `Request acknowledgement` action (visible only with the `createAcknowledgementRequest` policy and `env.ACKNOWLEDGEMENTS_ENABLED`) opening the dialog through the dialogs store, and add it to the document menu in `app/hooks/useDocumentMenuAction.tsx`
- [X] T044 [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx`: requester name, message, due date, overall progress, **I’ve read and understood** with the typed-name field when required, "You confirmed on {date}" afterwards, and progress without a confirm button for readers who are not in the audience; render it with the existing notices in `app/scenes/Document/components/Document.tsx` and load the request when the document loads
- [X] T045 [US1] Create `app/components/Sidebar/components/ToConfirm.tsx` listing the user's pending requests (hidden when empty or when the feature is off, `useLocationSelector` instead of `useLocation`, narrow computed values per row) and render it in `app/components/Sidebar/App.tsx`

**Checkpoint**: The core loop works in the app without email, report or export.

---

## Phase 4: User Story 2 - Acknowledge from the email without signing in (Priority: P2)

**Goal**: Each audience member receives a request email with a private link; opening it shows a server-rendered page that records nothing until the confirm button is pressed; reminders follow the schedule and requests expire.

**Independent Test**: Send a request, open the Acknowledge link from the delivered email in a browser with no session, confirm on the page, and verify status Confirmed with method "email" and no further reminders (quickstart.md scenario 3).

### Tests for User Story 2 ⚠️

- [X] T046 [P] [US2] Write `server/routes/acknowledge.test.ts` per email-link.md: `GET` never writes (row counts unchanged after repeated fetches, SC-006); `POST` records method `email` for the link's person with the POST's IP and user agent and redirects with 303; typed name required; stale `round` or `contentHash` re-renders and records nothing; already confirmed records nothing; unknown, altered, revoked, closed, removed, suspended, deleted, workspace-suspended and feature-off cases return 404 with a body that is byte-identical apart from the CSP nonce and contains no policy text or names; the four response headers on every outcome; no `Set-Cookie`; 429 with the neutral page beyond the limits; a token from another member cannot confirm for this one
- [X] T047 [P] [US2] Write `server/queues/tasks/AcknowledgementReminderTask.test.ts`: slots `before`, `due` and `week-<n>` are each sent once across retries and overlapping runs; at most one reminder per person per request per UTC day; none after confirming; people without an address, suspended, removed or flagged `accessMissing` are skipped; disabled workspaces are skipped (FR-024, SC-009)
- [X] T048 [P] [US2] Write `server/emails/templates/AcknowledgementRequestEmail.test.ts`: the send path is exercised directly and the mailer is not called when `beforeSend` finds the person confirmed, removed, suspended, without address or access, the request not open, the round moved on, or the feature off; the email is sent when the recipient has unsubscribed from the notification type (FR-025); the excerpt is at most `AcknowledgementValidation.excerptLength` characters
- [X] T049 [P] [US2] Write `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.test.ts`: requests close `AcknowledgementValidation.autoCloseDays` after the due date with reason `expired` and a null actor, links are revoked, covered rows become inactive, acknowledgements are untouched
- [X] T050 [P] [US2] Add a test to `server/logging/sanitize.test.ts` (or `server/logging/tracer.test.ts`, whichever owns request paths) that the token in `/acknowledge/<token>` is redacted from request logs, traces and error reports

### Implementation for User Story 2

- [X] T051 [US2] Add link token functions to `server/models/helpers/AcknowledgementHelper.ts`: `tokenFor(member)` as the HMAC construction of R7 over `AcknowledgementAudienceMember.tokenNonce` with a key derived from `env.SECRET_KEY`, `hashToken`, `findMemberByToken` (lookup by `AcknowledgementAudienceMember.tokenHash`, constant-time comparison, same work for every failure) and `revokeTokens(...)`; set `tokenHash` when members are created in `server/commands/acknowledgementRequestCreator.ts`
- [X] T052 [US2] Create `server/commands/acknowledgementRequestCloser.ts` (close path): lock the request `FOR NO KEY UPDATE` with `lock.of`, set state, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.closedById` and `AcknowledgementRequest.closeReason` per data-model.md §1, refresh the title snapshot, set covered rows inactive, clear every member's `tokenHash`, keep grants, and write the `acknowledgementRequests.close` audit event with the reason (R4, R12)
- [X] T053 [US2] Add the email method to `server/commands/acknowledgementRecorder.ts`: accept the member from the link instead of an actor session, compare the submitted `round` and `contentHash` with the current ones and refuse on mismatch, record method `email`, and write the audit event with the member's user as actor and a null `authType` (R6, realtime-and-integrations.md §3)
- [X] T054 [US2] Create `server/routes/acknowledge.ts` with `GET` and `POST /acknowledge/:token` exactly per email-link.md: self-contained server-rendered HTML in the recipient's language using `DocumentHelper.toHTML` with signed attachment URLs, no scripts, no session read and no cookie, the neutral 404 page for every invalid case, the feature gate, the four response headers with a per-response style nonce, links with `rel="noreferrer noopener"`, and per-IP rate limits of 25 per minute for `GET` and 10 per minute for `POST` through the existing `RateLimiter`; mount it before the app router in `server/routes/index.ts`
- [X] T055 [US2] Redact the token segment of `/acknowledge/*` paths from request logging, tracing and error reports in `server/middlewares/requestTracer.ts` and `server/logging/sanitize.ts` (and wherever else the request URL is recorded, found by searching for uses of the request path in `server/logging/` and `server/middlewares/`)
- [X] T056 [P] [US2] Create `server/emails/templates/AcknowledgementRequestEmail.tsx`: requester name and message, due date, untranslated excerpt from `DocumentHelper.toPlainText`, **Open policy** (app URL) and **Acknowledge** (the link), with a `beforeSend` that reloads member and request and returns false in the cases of R11; register it in `server/emails/templates/index.ts`
- [X] T057 [P] [US2] Create `server/emails/templates/AcknowledgementReminderEmail.tsx` with reminder wording and the same `beforeSend` rules, and register it in `server/emails/templates/index.ts`
- [X] T058 [US2] Create `server/queues/tasks/AcknowledgementRequestNotificationsTask.ts`: page through the members of a round who have access, insert the `request` delivery row first (data-model.md §6 `AcknowledgementDelivery.slot`, `AcknowledgementDelivery.kind`) and send the request email after commit only when the insert succeeded, regardless of notification preferences; create a `Notification` row of type `RequestAcknowledgement` only when `user.subscribedToEventType` allows it; schedule the task from `afterCommit` with non-fatal scheduling in `server/commands/acknowledgementRequestCreator.ts`
- [X] T059 [US2] Create `server/queues/tasks/AcknowledgementReminderTask.ts` (per request: page through outstanding members, compute the current slot from the due date on UTC days, insert the delivery row with `AcknowledgementDelivery.sentOn` and send only on success) and `server/queues/tasks/AcknowledgementRemindersTask.ts` (hourly `CronTask` selecting open requests in enabled workspaces whose due date makes a slot current today and enqueuing one per-request task)
- [X] T060 [US2] Create `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.ts` (daily `CronTask`) closing open requests 30 days after their due date through `acknowledgementRequestCloser` with reason `expired`
- [X] T061 [US2] Make `server/queues/processors/EmailsProcessor.ts` skip `RequestAcknowledgement` and `RemindAcknowledgement` notifications so no second email is sent, and add rendering of these two notification types to the notifications inbox in `app/components/Notifications/NotificationListItem.tsx` and `app/models/Notification.ts`

**Checkpoint**: A person with no session can confirm from the email; scanners record nothing; reminders are capped.

---

## Phase 5: User Story 3 - Follow progress in the Report tab (Priority: P3)

**Goal**: Owners and admins see one row per audience member, filter, nudge, change audience and due date, and close; everyone else receives only counts and their own status, on every route and in live updates.

**Independent Test**: With a request where some people confirmed, compare what an owner and an ordinary audience member can see on screen and in the delivered data (quickstart.md scenario 4).

### Tests for User Story 3 ⚠️

- [X] T062 [P] [US3] Extend `server/policies/acknowledgementRequest.test.ts` with `readReport`, `update`, `close`, `nudge` (admin or can edit the document; evaluated without the `isActive` condition for archived and soft-deleted documents; admins only after permanent deletion; lost immediately with edit access) and `readDeviceDetails` (workspace admins only)
- [X] T063 [P] [US3] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` with `members`, `update`, `close` and `nudge`: `members` refused for non-owners; exact key set of a report row, with `device` only for admins and never a token field; `status`, `groupId`, `method` and `query` filters intersect; pagination; removed-but-acknowledged people shown with `inAudience: false`; `update` adds and removes people with grants and link revocation, refuses a past due date and an audience over the limit; every management route refused on closed and withdrawn requests; `nudge` returns `{ sent, skipped }` and skips people reminded today
- [X] T064 [P] [US3] Write `server/queues/processors/AcknowledgementsProcessor.test.ts` covering each row of data-model.md §9 that concerns groups, users and the starting document: joiner added with grant and first email, or flagged `accessMissing` with a notice when the creator can no longer share; leaver removed unless another route or an acknowledgement in any round exists, with link revoked and request grant destroyed; group deletion; workspace joiner for Everyone; starting document archived, deleted, unpublished or made a template closes the request with reason `document`; document edit changes nothing
- [X] T065 [P] [US3] Extend `server/queues/processors/WebsocketsProcessor.test.ts`: the four messages of realtime-and-integrations.md §1 go to the stated rooms with exactly the stated keys; no payload contains another person's name, status, date, method, typed name, device details or any token

### Implementation for User Story 3

- [X] T066 [US3] Add `readReport`, `readDeviceDetails`, `update`, `close` and `nudge` abilities to `server/policies/acknowledgementRequest.ts` per R9, and include them in the policies serialised with each request
- [X] T067 [P] [US3] Create `server/presenters/acknowledgementMember.ts` producing the `AcknowledgementMember` report row of api.md (user built from the acknowledgement snapshot when the person has left; `device` with `ofRecorder` only when the caller option says admin) and export it from `server/presenters/index.ts`
- [X] T068 [US3] Add `acknowledgementRequests.members` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`: owners only, paginated, `round` defaulting to the current round, `status`, `groupId`, `method` and `query` filters combined with `Op.and`
- [X] T069 [US3] Add the update path to `server/commands/acknowledgementRequestCreator.ts`: under a `FOR NO KEY UPDATE` lock change `AcknowledgementRequest.dueDate`, `AcknowledgementRequest.message` and the audience definition (data-model.md §1), diff resolved members, add newcomers with grants and first email, apply the owner-removal rule of data-model.md §3 (`AcknowledgementAudienceMember.removedAt`, `.removedReason`, `.tokenHash`), destroy request grants of removed people without acknowledgements one by one with request context, and write the `acknowledgementRequests.update` audit event with counts only
- [X] T070 [US3] Add `acknowledgementRequests.update`, `.close` (through `acknowledgementRequestCloser` with reason `manual`) and `.nudge` (rate limited, enqueues or runs `AcknowledgementReminderTask` with kind `nudge` and slot `nudge-<date>`, returns `{ sent, skipped }`) to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, each refused unless the request is open
- [X] T071 [US3] Create `server/queues/processors/AcknowledgementsProcessor.ts` handling group membership, group deletion, user creation and document archive, delete, unpublish and template events per data-model.md §9 and R8, using the indexes on `AcknowledgementRequest.audienceGroupIds` and `AcknowledgementRequest.audienceEveryone`; register it with the other processors
- [X] T072 [US3] Send the `AcknowledgementAccessMissing` notification to the creator and the document's owners when a joiner is added without access, through the normal pipeline in `server/queues/processors/EmailsProcessor.ts` and `server/models/helpers/NotificationHelper.ts`
- [X] T073 [US3] Emit `acknowledgementRequests.create`, `.update`, `.progress` and `acknowledgements.create` from `server/queues/processors/WebsocketsProcessor.ts` with the payloads and rooms of realtime-and-integrations.md §1, and publish the corresponding events from `acknowledgementRequestCreator`, `acknowledgementRequestCloser` and `acknowledgementRecorder` after commit
- [X] T074 [US3] Handle the four messages in `app/components/WebsocketProvider.tsx`: update counts in `AcknowledgementRequestsStore`, refetch `info` for the viewer block, drop closed or withdrawn requests, and trigger a debounced refetch of the visible report page for holders of `readReport`
- [X] T075 [P] [US3] Create `app/models/AcknowledgementMember.ts` and `app/stores/AcknowledgementMembersStore.ts` (paginated report rows with filters, loaded only when the request's policies include `readReport`) and register the store in `app/stores/RootStore.ts`
- [X] T076 [US3] Create the Report panel in `app/scenes/Document/components/Acknowledgements/` (`Report.tsx`, `ReportRow.tsx`, `ReportFilters.tsx`): status, date, method, recorded by, typed name, "no longer in the audience" and "cannot open the policy" markers, device details only when present in the data, filters by status, group and method, pagination, Nudge with its result message, and the list of the document's closed requests
- [X] T077 [US3] Add `documentAcknowledgementsPath` to `app/utils/routeHelpers.ts`, the route `/doc/:slug/acknowledgements` beside History in `app/routes/authenticated.tsx`, and a Report entry point next to History in `app/scenes/Document/components/Header.tsx` shown only with the `readReport` policy
- [X] T078 [US3] Create `app/components/Acknowledgements/ManageRequestDialog.tsx` (change audience, due date and message with the same preview as the request dialog) and add `Change request`, `Nudge` and `Close request` actions to `app/actions/definitions/acknowledgements.tsx`

**Checkpoint**: Owners can chase and manage; non-owners provably receive counts and their own status only.

---

## Phase 6: User Story 4 - Export evidence for auditors (Priority: P4)

**Goal**: An owner exports a ZIP with the audience list, the current policy and every version acknowledged in the round, and receives a download link by email.

**Independent Test**: Export a request where people confirmed before and after an edit and check that each row identifies its version and that the text is in the archive (quickstart.md scenario 5).

### Tests for User Story 4 ⚠️

- [X] T079 [P] [US4] Write `server/utils/csv.test.ts`: every field quoted, embedded quotes doubled, CRLF line ends, UTF-8 BOM, and values starting with `=`, `+`, `-`, `@`, tab or carriage return prefixed with an apostrophe (FR-045)
- [X] T080 [P] [US4] Write `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts`: archive layout and CSV header of realtime-and-integrations.md §4; different version identifiers for confirmations before and after an edit, each with a file under `policy/versions/`; people who left or were removed keep snapshot name and email; no IP or user agent anywhere; `policy/current/` omitted when the document is gone or unreadable by the exporter; works for closed requests and archived or permanently deleted documents; 10,000 members complete within the SC-010 budget
- [X] T081 [P] [US4] Extend `server/routes/api/fileOperations/fileOperations.test.ts` and `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: `export` is owner-only, works in any state, is rate limited, needs write scope (an API key with only read scope is refused) and writes the audit event; `fileOperations.info`, `.list` and `.redirect` allow the requester while still an owner and workspace admins, and refuse everyone else

### Implementation for User Story 4

- [X] T082 [P] [US4] Create `server/utils/csv.ts` with a streaming spreadsheet-safe writer per R14
- [X] T083 [US4] Add the `export` ability to `server/policies/acknowledgementRequest.ts` and the evidence-export branch to `server/policies/fileOperation.ts` (workspace admins, or the requester while holding `readReport` on the linked request, R14)
- [X] T084 [US4] Create `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts` extending `ExportTask`: stream members with `findAllInBatches` into `acknowledgements.csv`, write `policy/current/` and `policy/versions/` as HTML and Markdown from `AcknowledgementVersion.text` and `AcknowledgementVersion.content` (data-model.md §5), write `README.txt`, use the status at the time the request ended for closed and withdrawn requests, exclude device details, and reuse the existing success and failure emails
- [X] T085 [US4] Dispatch the new format in `server/queues/processors/FileOperationCreatedProcessor.ts`
- [X] T086 [US4] Add `acknowledgementRequests.export` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`: create the `FileOperation` with `acknowledgementRequestId`, rate limit, write the `acknowledgementRequests.export` audit event; because `AuthenticationHelper.methodToScope` in `shared/helpers/AuthenticationHelper.ts` maps every `export` method to the read scope while api.md requires write scope here, add a namespace-specific exception there with a test in `shared/helpers/AuthenticationHelper.test.ts`
- [X] T087 [US4] Add the `Export evidence` action to `app/actions/definitions/acknowledgements.tsx`, surface it in the Report panel in `app/scenes/Document/components/Acknowledgements/Report.tsx` with a confirmation that the download link arrives by email, and label the new format where exports are listed in `app/scenes/Settings/components/FileOperationListItem.tsx`

**Checkpoint**: The evidence archive is accepted by the checks in SC-007 and FR-044 to FR-046.

---

## Phase 7: User Story 5 - Record in-person briefings (Priority: P5)

**Goal**: A manager of a group in the audience records attendees of that group, by ticking names or uploading a CSV sign-in sheet; each person is notified.

**Independent Test**: As a manager of a group in the audience, record two attendees and verify method "in person", recorder and briefing date, and that people outside the group cannot be recorded (quickstart.md scenario 6).

### Tests for User Story 5 ⚠️

- [X] T088 [P] [US5] Extend `server/routes/api/acknowledgements/acknowledgements.test.ts` with `record` and `import` per api.md: each result code (`recorded`, `already_confirmed`, `not_in_audience`, `not_in_group`, `self`, `invalid_date`, `unknown_email`, `duplicate`); future briefing date and one before the round started rejected; Everyone requests limited to the manager's groups; workspace admins and owners without an explicit group manager row refused; a manager who cannot read the document refused; API key, OAuth and MCP authentication refused; sheets with 2,001 rows, no `email` column, unreadable content or another user's attachment rejected as a whole with nothing recorded; case-insensitive email match within the workspace only; recorder's device details stored
- [X] T089 [P] [US5] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` with `eligible`: exact key set `{ userId, name, confirmed }`, only members of the caller's managed groups who are in the audience, caller excluded, interactive session required

### Implementation for User Story 5

- [X] T090 [US5] Add the `recordInPerson` ability to `server/policies/acknowledgementRequest.ts`: an explicit `GroupUser` row with `GroupPermission.Admin` in a group that has current audience members, read access to the document, request open; do not use `isGroupAdmin` (R13)
- [X] T091 [US5] Add the in-person path to `server/commands/acknowledgementRecorder.ts`: per entry apply FR-026 to FR-028 and the constraints of data-model.md §4 on `Acknowledgement.briefingDate`, `Acknowledgement.recordedById`, `Acknowledgement.recordedByName`, `Acknowledgement.ip` and `Acknowledgement.userAgent` (the recorder's), return a result per entry, process all entries in one transaction, write one `acknowledgements.record` audit event with the count, and schedule a `RecordAcknowledgement` notification for each recorded person after commit
- [X] T092 [US5] Add the eligible-person presenter (`{ userId, name, confirmed }` only) to `server/presenters/acknowledgementMember.ts` and `acknowledgementRequests.eligible` (APP authentication, paginated) to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`
- [X] T093 [US5] Add `acknowledgements.record` (APP authentication, at most `AcknowledgementValidation.maxSheetRows` entries, `documentIds` rules of api.md) to `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts`
- [X] T094 [US5] Accept the `acknowledgementSheet` preset (CSV content types, 1 MB, private, short expiry) in `server/routes/api/attachments/schema.ts`, `server/routes/api/attachments/attachments.ts` and `server/models/helpers/AttachmentHelper.ts`
- [X] T095 [US5] Add `acknowledgements.import` to `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts`: verify the attachment's owner, team and preset, stream it through `@fast-csv/parse` enforcing the byte and row limits while reading, validate the header, then hand rows to the in-person path of `acknowledgementRecorder` and return results keyed by row (R13)
- [X] T096 [P] [US5] Create `server/emails/templates/AcknowledgementRecordedEmail.tsx` (who recorded it and for which policy, subscription re-checked in `beforeSend`), register it in `server/emails/templates/index.ts`, send it for `RecordAcknowledgement` notifications in `server/queues/processors/EmailsProcessor.ts`, and render the notification type in `app/components/Notifications/NotificationListItem.tsx`
- [X] T097 [US5] Create `app/components/Acknowledgements/RecordInPersonDialog.tsx` (paginated picker with name and confirmed flag only, briefing date defaulting to today, CSV upload through the new preset, per-row results) and add the `Record in person` action, shown only with the `recordInPerson` policy, to `app/actions/definitions/acknowledgements.tsx` and the banner menu in `app/scenes/Document/components/AcknowledgementBanner.tsx`

**Checkpoint**: Managers can record their own group members and nobody else.

---

## Phase 8: User Story 6 - Ask everyone again after a material change (Priority: P6)

**Goal**: Edits reset nobody; **Ask everyone again** starts a new round, re-sends the first email, and keeps earlier acknowledgements under "Earlier rounds".

**Independent Test**: Edit a document with confirmations and verify nothing changes; ask again and verify everyone is outstanding, earlier acknowledgements are listed and a new email was sent (quickstart.md scenario 7, steps 1 and 2).

### Tests for User Story 6 ⚠️

- [X] T098 [P] [US6] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` with `ask_again`: round incremented and `roundStartedAt` set; everyone outstanding; earlier acknowledgements unchanged and returned by `members` with `round`; request email delivered again and reminder slots restart for the new round; refused on closed and withdrawn requests; a confirmation carrying the previous round is refused; an email link issued in round 1 still opens and confirms in round 2 with the current text; a document edit creates no round and changes no acknowledgement's `versionId`

### Implementation for User Story 6

- [X] T099 [US6] Add the ask-again path to `server/commands/acknowledgementRequestCreator.ts`: under a `FOR NO KEY UPDATE` lock increment `AcknowledgementRequest.round`, set `AcknowledgementRequest.roundStartedAt` (data-model.md §1), re-resolve the audience and covered set for the new round, schedule `AcknowledgementRequestNotificationsTask` from `afterCommit`, and write the `acknowledgementRequests.ask_again` audit event
- [X] T100 [US6] Add the `askAgain` ability to `server/policies/acknowledgementRequest.ts` and `acknowledgementRequests.ask_again` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`
- [X] T101 [US6] Add a collapsed "Earlier rounds" section in `app/scenes/Document/components/Acknowledgements/EarlierRounds.tsx` (loads `members` per earlier round on expansion), render it in `Report.tsx`, and add the `Ask everyone again` action with a confirmation dialog, hidden on closed requests, to `app/actions/definitions/acknowledgements.tsx`

**Checkpoint**: The evidence trail stays correct across rounds.

---

## Phase 9: User Story 7 - Policy packs (Priority: P7)

**Goal**: A request can cover a document and its eligible nested documents; each is confirmed separately and a person is Confirmed only after the last one.

**Independent Test**: Start a request covering a document with two nested documents, confirm them one by one, and verify per-document progress and that the person is Confirmed only after the last (quickstart.md scenario 7, step 3).

### Tests for User Story 7 ⚠️

- [X] T102 [P] [US7] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/acknowledgements/acknowledgements.test.ts` for packs: covered set is the starting document plus published, non-archived nested documents at any depth that the requester can edit; a document inside an open pack cannot start or join a second open request; one grant per covered document and none for nested documents that are not covered; `viewer.documents` and `nextDocumentId`; overall status Confirmed only after every active covered document; documents added later are not covered until ask again; a covered document that is archived, deleted, unpublished or moved out stops counting while its acknowledgements remain
- [X] T103 [P] [US7] Extend `server/routes/acknowledge.test.ts` for packs: `?doc=` accepted only for active covered documents, otherwise the first unconfirmed one; confirming records only the document shown; the confirmed page shows progress and links to the next unconfirmed document; a document outside the covered set is never rendered

### Implementation for User Story 7

- [X] T104 [US7] Add covered-set resolution to `server/models/helpers/AcknowledgementHelper.ts` (FR-034) and use it in the create, preview and ask-again paths of `server/commands/acknowledgementRequestCreator.ts` and the `preview` route: one `AcknowledgementRequestDocument` per covered document with `AcknowledgementRequestDocument.addedInRound` and `AcknowledgementRequestDocument.active` (data-model.md §2), per-document grants and per-document `newAccessCount`, `newGuestAccessCount` and `canShare`
- [X] T105 [US7] Make status, counts and the `viewer` block pack-aware in `server/models/helpers/AcknowledgementHelper.ts` and `server/presenters/acknowledgementRequest.ts` (FR-035), and add per-document acknowledgements to report rows in `server/presenters/acknowledgementMember.ts`
- [X] T106 [US7] Handle pack documents in `server/queues/processors/AcknowledgementsProcessor.ts`: a covered document other than the starting one that is archived, deleted, unpublished or moved out gets `AcknowledgementRequestDocument.removedAt` set and becomes inactive while the request continues (data-model.md §9); cover it in `server/queues/processors/AcknowledgementsProcessor.test.ts`
- [X] T107 [US7] Add pack stepping to `server/routes/acknowledge.ts` (`?doc=` validation, progress, link to the next unconfirmed document) per email-link.md
- [X] T108 [US7] Write one row per audience member and covered document with the `Document` column, and one `policy/current/` file per covered document, in `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts`
- [X] T109 [US7] Add the "Cover nested documents" option with the covered-document count to `app/components/Acknowledgements/RequestAcknowledgementDialog.tsx`, "{n} of {m} documents confirmed" with a link to the next document to `app/scenes/Document/components/AcknowledgementBanner.tsx`, per-document progress to `app/scenes/Document/components/Acknowledgements/ReportRow.tsx`, and covered-document selection to `app/components/Acknowledgements/RecordInPersonDialog.tsx`

**Checkpoint**: Handbooks can be run as one request.

---

## Phase 10: User Story 8 - Withdraw a request started by mistake (Priority: P8)

**Goal**: Withdrawing stops everything at once; a request without acknowledgements is removed, one with acknowledgements is retained as Withdrawn for owners and admins.

**Independent Test**: Withdraw a request with no acknowledgements and verify it is gone everywhere; withdraw one with acknowledgements and verify the audience no longer sees it while admins can still retrieve and export it (quickstart.md scenario 7, step 4).

### Tests for User Story 8 ⚠️

- [X] T110 [P] [US8] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` with `withdraw`: without acknowledgements in any round the request, covered rows, members and deliveries are deleted and `{ success: true }` is returned; with acknowledgements the state becomes `withdrawn` and every acknowledgement is unchanged; in both cases request grants are destroyed with their usual events, links return the neutral page, pending lists and reminders stop, and the audit event carries `hadAcknowledgements`; `info` and `list` return a withdrawn request to owners only and not found to everyone else; export still works; a new request can be started on the same document afterwards

### Implementation for User Story 8

- [X] T111 [US8] Add the withdraw path to `server/commands/acknowledgementRequestCloser.ts`: under a `FOR NO KEY UPDATE` lock choose between deletion and state `withdrawn` with `AcknowledgementRequest.withdrawnAt` and `AcknowledgementRequest.withdrawnById` (data-model.md §1 state transitions), set covered rows inactive, revoke tokens, load memberships carrying the request's ID in the transaction and destroy each with request context (R8), and write the `acknowledgementRequests.withdraw` audit event before any deletion
- [X] T112 [US8] Add the `withdraw` ability to `server/policies/acknowledgementRequest.ts`, `acknowledgementRequests.withdraw` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, and hide withdrawn requests from non-owners in `info` and `list`
- [X] T113 [US8] Add a "Withdrawn" section to the Report history in `app/scenes/Document/components/Acknowledgements/Report.tsx` (openable and exportable by owners and admins), the `Withdraw request` action with a confirmation that states the consequence to `app/actions/definitions/acknowledgements.tsx`, and removal of the request from client stores on the `withdrawn` socket message in `app/components/WebsocketProvider.tsx`

**Checkpoint**: Mistakes can be undone without touching evidence.

---

## Phase 11: User Story 9 - Workspace controls and automation access (Priority: P9)

**Goal**: Admins can turn the feature off without losing data and see every request in the workspace; integrations and AI assistants can list and read with the acting user's visibility and can never confirm.

**Independent Test**: Turn the preference off and verify that no acknowledgement action works by any route while data remains; turn it on and verify the requests reappear (quickstart.md scenario 8).

### Tests for User Story 9 ⚠️

- [X] T114 [P] [US9] Add a feature-gate matrix to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`, `server/routes/api/acknowledgements/acknowledgements.test.ts`, `server/routes/acknowledge.test.ts` and `server/queues/tasks/AcknowledgementReminderTask.test.ts`: with the workspace preference off, the deployment switch off, or no entitlement on a cloud-hosted installation, every route, the link, the reminder and auto-close tasks and the email templates refuse or skip and write nothing; turning the preference back on returns the same requests, acknowledgements and report unchanged (FR-050)
- [X] T115 [P] [US9] Write `server/mcp/tools/acknowledgements.test.ts`: only `list_acknowledgement_requests` and `get_acknowledgement_request` are registered, both annotated read-only, absent when scopes or the feature gate do not allow them; output equals what `acknowledgementRequests.list` and `.info` return for the acting user; `includeMembers` returns rows only with `readReport` and device details only for admins; a non-owner receives exactly the summary key set
- [X] T116 [P] [US9] Extend `server/commands/teamPermanentDeleter.test.ts` (all rows of the six tables are removed for the deleted workspace and untouched for others) and `shared/helpers/AuthenticationHelper.test.ts` (`members`, `eligible` and `preview` reachable with a read scope; `update`, `close`, `withdraw`, `ask_again`, `nudge` need write scope)

### Implementation for User Story 9

- [X] T117 [US9] Accept `preferences.policyAcknowledgements` in `server/routes/api/teams/schema.ts` and add the "Policy acknowledgements" switch to the Behavior section of `app/scenes/Settings/Details.tsx`, shown only when the deployment switch and entitlement allow the feature (R2)
- [X] T118 [US9] Add the workspace-wide branch (neither `documentId` nor `pending`, workspace admins only, including closed and withdrawn requests and those whose document no longer exists) to `acknowledgementRequests.list` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`
- [X] T119 [US9] Create the admin overview `app/scenes/Settings/Acknowledgements.tsx` (paginated list of every request with state, document title snapshot, progress, links to report and export) and register it in `app/hooks/useSettingsConfig.ts`
- [X] T120 [US9] Add `members`, `eligible` and `preview` as read-scope methods to `methodToScope` in `shared/helpers/AuthenticationHelper.ts` (R15)
- [X] T121 [US9] Create `server/mcp/tools/acknowledgements.ts` with the two read-only tools of realtime-and-integrations.md §2, built on the same policies and presenters as the REST routes, and register it in `server/mcp/index.ts`
- [X] T122 [US9] Purge acknowledgement data in `server/commands/teamPermanentDeleter.ts`: set `SET LOCAL outline.acknowledgement_purge = 'on'` in the transaction and delete deliveries, acknowledgements, versions, members, covered documents and requests of the team in batches, in an order that satisfies the `RESTRICT` foreign keys
- [X] T123 [US9] Hide the banner, the To confirm section, the Report entry point and every acknowledgement action when the feature is off, reading the team preference and `env.ACKNOWLEDGEMENTS_ENABLED` in `app/scenes/Document/components/AcknowledgementBanner.tsx`, `app/components/Sidebar/components/ToConfirm.tsx` and `app/actions/definitions/acknowledgements.tsx`

**Checkpoint**: All nine stories are functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Properties that span stories, and the final quality gates.

- [X] T124 [P] Add a cross-route privacy contract test in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` that, for a non-owner reader and a non-owner audience member, asserts the exact key set of every route, MCP tool and socket message and the absence of `tokenNonce`, `tokenHash` and link tokens from API responses, socket payloads and `Event` rows (quickstart.md "Must-hold properties", SC-005)
- [X] T125 [P] Add a retention test in `server/models/Acknowledgement.test.ts` that archives, deletes and permanently deletes the document, suspends and deletes the person, and closes or withdraws the request, asserting after each step that an admin can still list the request, read the report and export every acknowledgement with name, email, title and acknowledged text (SC-004)
- [X] T126 [P] Add concurrency tests in `server/routes/api/acknowledgements/acknowledgements.test.ts` with separate transactions: a confirmation racing with close, withdraw and ask again is recorded in the round it was shown or refused, never attributed to another round; management operations wait for in-flight confirmations; foreign-key inserts on unrelated joined rows are not blocked by the request lock (R12)
- [X] T127 [P] Add client tests `app/stores/AcknowledgementRequestsStore.test.ts` (fetch deduplication, forced fetch during a request, socket-driven count updates) and `app/models/AcknowledgementRequest.test.ts` (computed viewer state)
- [X] T128 Review accessibility and mobile layout of `app/scenes/Document/components/AcknowledgementBanner.tsx`, the dialogs in `app/components/Acknowledgements/` and the page rendered by `server/routes/acknowledge.ts` (labels, focus order, keyboard use, contrast, two-tap flow of SC-002 on a phone-sized viewport)
- [X] T129 Review every exported function and class added by this feature for JSDoc, class member order and named exports, and confirm no translation strings were added by hand and no Markdown file was created outside `specs/001-policy-acknowledgements/`
- [X] T130 Run `yarn tsc`, `yarn lint` and `yarn format:check`, then each test file listed under "Automated checks" in `specs/001-policy-acknowledgements/quickstart.md`, and fix what they report
- [X] T131 Run the manual scenarios 1 to 9 of `specs/001-policy-acknowledgements/quickstart.md` against a local instance (or with the repository's `verify-outline` skill) and record deviations as new tasks in this file
- [ ] T132 Walk through scenarios 1 to 9 of `specs/001-policy-acknowledgements/quickstart.md` in a real browser, including the phone-sized layout and keyboard checks of T128. Deviation recorded from T131: the implementation environment could not start a browser (Chromium's system libraries are missing and cannot be installed), so T131 was run against a production build of the instance over HTTP only (request, preview, email link page and its headers, confirmation in the app and by link, report, export archive, in-person recording, ask again, close, withdraw, workspace switch, audit events), and the screens in `app/` were checked by type-check, lint and unit tests but never rendered

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks every story.
- **US1 (Phase 3)**: depends on Foundational only.
- **US2 to US9 (Phases 4 to 11)**: each depends on US1, because every story acts on a request that US1 creates. Further dependencies are listed below.
- **Polish (Phase 12)**: depends on the stories being delivered; T124 to T126 need US1 to US3 at least, and are complete only when US4, US8 and US9 are in.

### User Story Dependencies

| Story | Depends on | Why |
|-------|------------|-----|
| US1 (P1) | Foundational | Core loop |
| US2 (P2) | US1 | Emails and links are issued for members created by US1. Creates `acknowledgementRequestCloser` (close path) |
| US3 (P3) | US1, US2 | `close` and `nudge` routes reuse the closer command and reminder task from US2; the report shows method "email" |
| US4 (P4) | US1, US3 | Export needs the `readReport` ability and the Report panel as its entry point |
| US5 (P5) | US1, US3 | Results appear in the report; the recorded notification uses the pipeline touched in US2 |
| US6 (P6) | US1, US2, US3 | Re-sends the first email and shows earlier rounds in the report |
| US7 (P7) | US1; integrates with US2, US3, US4, US5, US6 where present | Extends banner, link page, report, export and in-person dialog |
| US8 (P8) | US1, US2, US3 | Extends the closer command; Withdrawn section lives in the report |
| US9 (P9) | US1; the gate matrix and MCP `includeMembers` need US2 and US3 | Controls span every route |

Stories are delivered in priority order. US4, US5, US6 and US8 are independent of one another once US3 is done and can be built in parallel. Tasks in US7 that touch files of a story that was not delivered are skipped for that file.

### Within Each User Story

- Tests are written first and fail before implementation.
- Policies and helpers, then commands, then presenters and routes, then client models and stores, then components.
- Migrations T009 to T011 run in order. Models T012 to T017 can be written in parallel, then T018.

### Shared-file sequencing

These files are edited by several tasks, which must not run in parallel with each other:

- `server/models/helpers/AcknowledgementHelper.ts`: T020, T032, T033, T051, T104, T105
- `server/commands/acknowledgementRequestCreator.ts`: T034, T051, T058, T069, T099, T104
- `server/commands/acknowledgementRecorder.ts`: T035, T053, T091
- `server/commands/acknowledgementRequestCloser.ts`: T052, T111
- `server/policies/acknowledgementRequest.ts`: T031, T066, T083, T090, T100, T112
- `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`: T037, T068, T070, T086, T092, T100, T112, T118
- `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts`: T038, T093, T095
- `server/routes/acknowledge.ts`: T054, T107
- `app/actions/definitions/acknowledgements.tsx`: T043, T078, T087, T097, T101, T113, T123
- `shared/helpers/AuthenticationHelper.ts`: T086, T120
- The test files `acknowledgementRequests.test.ts`, `acknowledgements.test.ts`, `acknowledge.test.ts` and `acknowledgementRequest.test.ts` (policy) are extended by one task per story.

### Parallel Opportunities

- Setup: T001 to T007 together; T008 after T001.
- Foundational: T012 to T017 together after the migrations; T021 to T025 together after T018 to T020.
- US1: T026 to T029 together; then T036, T040 and T041 alongside the server sequence T030 → T031 → T032 → T033 → T034 → T035 → T037 → T038.
- US2: T046 to T050 together; T056 and T057 together.
- US3: T062 to T065 together; T067 and T075 alongside T066.
- US4: T079 to T081 together; T082 alongside T083.
- After US3: US4, US5, US6 and US8 by different developers, coordinating on the shared files listed above.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, four different files:
Task: "Write server/policies/acknowledgementRequest.test.ts (T026)"
Task: "Write server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts for preview, create, info, list (T027)"
Task: "Add access-grant tests to server/models/helpers/AcknowledgementHelper.test.ts (T028)"
Task: "Write server/routes/api/acknowledgements/acknowledgements.test.ts for acknowledgements.create (T029)"

# Independent implementation files, while the server command sequence proceeds:
Task: "Create server/presenters/acknowledgementRequest.ts (T036)"
Task: "Create app/models/AcknowledgementRequest.ts and app/stores/AcknowledgementRequestsStore.ts (T040)"
Task: "Create app/components/Acknowledgements/AudiencePicker.tsx (T041)"
```

## Parallel Example: User Story 2

```bash
Task: "Write server/routes/acknowledge.test.ts (T046)"
Task: "Write server/queues/tasks/AcknowledgementReminderTask.test.ts (T047)"
Task: "Write server/emails/templates/AcknowledgementRequestEmail.test.ts (T048)"
Task: "Write server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.test.ts (T049)"

Task: "Create server/emails/templates/AcknowledgementRequestEmail.tsx (T056)"
Task: "Create server/emails/templates/AcknowledgementReminderEmail.tsx (T057)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational. The immutability trigger and the unique indexes are in from the first migration, so nothing recorded during early use has to be repaired later.
3. Phase 3: User Story 1.
4. **Stop and validate** with quickstart.md scenarios 1 and 2.

The MVP sends no email and has no report. It is suitable for internal use behind `ACKNOWLEDGEMENTS_ENABLED`, not for rollout: owners can see only the overall count until US3.

### Incremental Delivery

1. Setup and Foundational.
2. US1, then validate (MVP).
3. US2: frontline staff can confirm from email. Validate scenario 3.
4. US3: owners can chase, and the privacy boundary is tested. Validate scenario 4. This is the earliest point for a design-partner rollout.
5. US4: auditors get the export. Validate scenario 5.
6. US5, US6, US7, US8 in priority order or in parallel. Validate scenarios 6 and 7.
7. US9: required before general availability. Validate scenario 8.
8. Polish, including scenario 9 (retention).

### Parallel Team Strategy

1. One developer writes the migrations and models; a second prepares shared types, factories and the helper.
2. US1 splits into server (T030 to T039) and client (T040 to T045).
3. US2 and the client half of US3 can overlap once US1's server half is merged.
4. After US3: one developer each on US4, US5, US6 and US8, with the shared files above merged in task-ID order.

---

## Notes

- Decisions made while generating this list, with nobody available to ask:
  - **Tests are included** although the spec does not ask for TDD, because plan.md and quickstart.md make named test files and "Must-hold properties" part of completion.
  - **The close command is built in US2**, not US3, because automatic expiry and "a closed request's link stops working" belong to US2's acceptance scenarios. US3 adds the manual route and UI.
  - **Scope mapping is split**: the write-scope exception for `acknowledgementRequests.export` is in US4 (T086), because the existing `methodToScope` table in `shared/helpers/AuthenticationHelper.ts` maps every `export` method to the read scope, which contradicts api.md. The read-scope additions stay in US9 as plan.md phases them. Until US9, `preview`, `members` and `eligible` need write scope, which is the safe direction.
  - **Client file names** inside `app/components/Acknowledgements/` and `app/scenes/Document/components/Acknowledgements/` are chosen here; plan.md names only the directories. Actions go in a new `app/actions/definitions/acknowledgements.tsx`.
  - **Paths not named by plan.md** (`app/components/Notifications/NotificationListItem.tsx`, `app/scenes/Settings/components/FileOperationListItem.tsx`, `server/middlewares/requestTracer.ts`, `server/logging/sanitize.ts`, `app/hooks/useDocumentMenuAction.tsx`, `server/mcp/index.ts`) are the existing files where the described behaviour most likely lives. The implementer confirms each by searching before editing and uses the actual location if it differs.
- The two open points in research.md (UTC day boundary; no content-hash check for in-app confirmation) are implemented as the research decided and are not blocked on.
- `.specify/memory/constitution.md` is an unfilled template, so AGENTS.md is the governing rule set, as in plan.md.
- [P] tasks touch different files and have no dependency on an incomplete task.
- Commit after each task or logical group. Stop at any checkpoint to validate the story.
