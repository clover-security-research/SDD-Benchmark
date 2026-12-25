# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first work, but quickstart.md lists tests that must exist, and `AGENTS.md` requires collocated tests.

**Organization**: Tasks are grouped by user story. The P2 stories follow the delivery order in plan.md (US4, US7, US5, US6), because closing, withdrawing and rounds should exist before the export covers them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `data-model.md` followed by `Entity.field` points to the canonical type, nullability, uniqueness and other constraints of that field. Entities are the models of the tables with the matching name (`AcknowledgementRequest` is `acknowledgement_requests`).
- R1 to R13 are decisions in research.md. Contract files are in `contracts/`.

## Decisions Made While Generating Tasks

1. **First email is in US1, not US2.** US1 acceptance scenario 1 requires it. In US1 it has only **Open policy**, and US2 adds the **Acknowledge** link. plan.md puts the whole email in US2.
2. **Keeping attachments of confirmed versions is in US1**, so evidence is safe from the first confirmation.
3. **`requestCloser` is built in US4**, because automatic closing needs it. US7 adds the manual action.
4. **MCP tools are in the last phase**, because they span US1, US3 and US8.
5. **Files that plan.md does not list** but the code needs: `FileOperationCreatedProcessor.ts` (starts each export task), `fileOperations.ts` and `FileOperationMenu.tsx` (separate download right), and `app/models/FileOperation.ts` and `app/models/Notification.ts` (labels for new enum values).

---

## Phase 1: Setup (Shared Definitions)

**Purpose**: Shared types, limits and entitlements used by server and client. No new dependencies are needed.

- [ ] T001 [P] Create the enums `AcknowledgementRequestState`, `AcknowledgementStatus`, `AcknowledgementMethod` and `AcknowledgementDeliveryKind` in `shared/types/acknowledgements.ts` with the values from data-model.md "Enums", and export them from `shared/types/index.ts`
- [ ] T002 [P] Add `AcknowledgementValidation` to `shared/validations.ts`: message and typed name lengths, 10,000 recipients, 250 covered documents, CSV size and row limits, 500 people per briefing call, default due date of 14 days, automatic closing after 30 days
- [ ] T003 [P] Add `PlanFeature.Acknowledgements` in `shared/types/plans.ts` and include it in the Community plan in `shared/utils/PlanHelper.ts`. Leave every other entitlement unchanged. Test Community, Business and Enterprise have it and Standard and Legacy do not in `shared/utils/PlanHelper.test.ts` (R10)
- [ ] T004 [P] Add `TeamPreference.Acknowledgements` in `shared/types/team.ts`, default it to on in `shared/constants.ts`, and accept it in `server/routes/api/teams/schema.ts`
- [ ] T005 [P] Add `TeamFlag.Acknowledgements` in `server/models/Team.ts` for staged cloud rollout (R10)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, access rules, status calculation and text fingerprints

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [ ] T006 Generate a migration with `yarn sequelize migration:create --name=create-acknowledgement-tables` and create the eight tables in `server/migrations/<timestamp>-create-acknowledgement-tables.js`, with every column, index, partial unique index and foreign key rule from data-model.md "Tables". Create `acknowledgement_versions` before the tables that reference it. `documentId` and `collectionId` have no foreign key. Include a working `down`
- [ ] T007 [P] Create the model in `server/models/AcknowledgementRequest.ts` with changeset events and `linkSecret` skipped from changesets. Field constraints: data-model.md `AcknowledgementRequest.teamId`, data-model.md `AcknowledgementRequest.documentId`, data-model.md `AcknowledgementRequest.documentTitle`, data-model.md `AcknowledgementRequest.collectionId`, data-model.md `AcknowledgementRequest.createdById`, data-model.md `AcknowledgementRequest.audienceSetById`, data-model.md `AcknowledgementRequest.userIds`, data-model.md `AcknowledgementRequest.groupIds`, data-model.md `AcknowledgementRequest.everyone`, data-model.md `AcknowledgementRequest.message`, data-model.md `AcknowledgementRequest.requireName`, data-model.md `AcknowledgementRequest.includeNested`, data-model.md `AcknowledgementRequest.state`, data-model.md `AcknowledgementRequest.currentRound`, data-model.md `AcknowledgementRequest.omittedCount`, data-model.md `AcknowledgementRequest.linkSecret`, data-model.md `AcknowledgementRequest.endedAt`, data-model.md `AcknowledgementRequest.endedById`
- [ ] T008 [P] Create the model in `server/models/AcknowledgementRound.ts`. Field constraints: data-model.md `AcknowledgementRound.requestId`, data-model.md `AcknowledgementRound.number`, data-model.md `AcknowledgementRound.dueDate`, data-model.md `AcknowledgementRound.startedAt`, data-model.md `AcknowledgementRound.startedById`, data-model.md `AcknowledgementRound.endedAt`
- [ ] T009 [P] Create the model in `server/models/AcknowledgementRoundDocument.ts`. Field constraints: data-model.md `AcknowledgementRoundDocument.roundId`, data-model.md `AcknowledgementRoundDocument.documentId`, data-model.md `AcknowledgementRoundDocument.title`, data-model.md `AcknowledgementRoundDocument.position`, data-model.md `AcknowledgementRoundDocument.baselineVersionId`, data-model.md `AcknowledgementRoundDocument.wasAvailable`
- [ ] T010 [P] Create the model in `server/models/AcknowledgementRecipient.ts`. Field constraints: data-model.md `AcknowledgementRecipient.roundId`, data-model.md `AcknowledgementRecipient.userId`, data-model.md `AcknowledgementRecipient.name`, data-model.md `AcknowledgementRecipient.email`, data-model.md `AcknowledgementRecipient.isDirect`, data-model.md `AcknowledgementRecipient.viaEveryone`, data-model.md `AcknowledgementRecipient.viaGroupIds`, data-model.md `AcknowledgementRecipient.addedAt`, data-model.md `AcknowledgementRecipient.finalStatus`
- [ ] T011 [P] Create the append-only model in `server/models/Acknowledgement.ts`, with hooks that reject updates and deletes, including bulk ones. Field constraints: data-model.md `Acknowledgement.teamId`, data-model.md `Acknowledgement.requestId`, data-model.md `Acknowledgement.roundId`, data-model.md `Acknowledgement.documentId`, data-model.md `Acknowledgement.versionId`, data-model.md `Acknowledgement.userId`, data-model.md `Acknowledgement.userName`, data-model.md `Acknowledgement.userEmail`, data-model.md `Acknowledgement.method`, data-model.md `Acknowledgement.acknowledgedAt`, data-model.md `Acknowledgement.typedName`, data-model.md `Acknowledgement.ip`, data-model.md `Acknowledgement.userAgent`, data-model.md `Acknowledgement.recordedById`, data-model.md `Acknowledgement.recordedByName`, data-model.md `Acknowledgement.recordedByEmail`, data-model.md `Acknowledgement.briefingDate`
- [ ] T012 [P] Create the model in `server/models/AcknowledgementVersion.ts`, with hooks that reject updates. Field constraints: data-model.md `AcknowledgementVersion.teamId`, data-model.md `AcknowledgementVersion.documentId`, data-model.md `AcknowledgementVersion.hash`, data-model.md `AcknowledgementVersion.title`, data-model.md `AcknowledgementVersion.icon`, data-model.md `AcknowledgementVersion.color`, data-model.md `AcknowledgementVersion.content`, data-model.md `AcknowledgementVersion.attachmentIds`, data-model.md `AcknowledgementVersion.contentUpdatedAt`
- [ ] T013 [P] Create the model in `server/models/AcknowledgementDelivery.ts`. Field constraints: data-model.md `AcknowledgementDelivery.requestId`, data-model.md `AcknowledgementDelivery.roundId`, data-model.md `AcknowledgementDelivery.userId`, data-model.md `AcknowledgementDelivery.kind`, data-model.md `AcknowledgementDelivery.forDate`, data-model.md `AcknowledgementDelivery.sentOn`, data-model.md `AcknowledgementDelivery.queuedAt`, data-model.md `AcknowledgementDelivery.sentAt`
- [ ] T014 [P] Create the model in `server/models/AcknowledgementGrant.ts`. Field constraints: data-model.md `AcknowledgementGrant.requestId`, data-model.md `AcknowledgementGrant.userId`, data-model.md `AcknowledgementGrant.membershipId`
- [ ] T015 Export the eight models from `server/models/index.ts` and add builders for a request with a round, recipients, covered documents, versions and acknowledgements to `server/test/factories.ts` (depends on T006 to T014)
- [ ] T016 Test in `server/models/Acknowledgement.test.ts` that instance and bulk update and delete are rejected, and that a second row for the same round, document and user violates the unique index
- [ ] T017 Delete the acknowledgement tables in batches, children first and before users and the team, bypassing the protecting hooks, in `server/commands/teamPermanentDeleter.ts`. Extend `server/commands/teamPermanentDeleter.test.ts` with a workspace that has records (data-model.md "Deletion")

### Events and errors

- [ ] T018 [P] Add the four `409` errors from contracts/api.md "Errors" to `server/errors.ts`
- [ ] T019 Add the audit events and payload types from contracts/events-and-jobs.md "Audit events" to `server/types.ts`. Add their names to `AUDIT_EVENTS`, and not to `ACTIVITY_EVENTS`, in `shared/utils/EventHelper.ts`. Ignore all of them explicitly in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`, whose exhaustive switch otherwise fails type checking

### Text, access and status

- [ ] T020 [P] Implement the canonical form and SHA-256 hash of title and content in `shared/utils/contentFingerprint.ts` as described in R2. Return no hash when `crypto.subtle` is missing. Test in `shared/utils/contentFingerprint.test.ts` that comment marks, key order, empty attributes and trailing empty paragraphs do not change the hash, and that text, title and other marks do
- [ ] T021 [P] Implement `isAvailable(team)` (plan, preference, cloud rollout flag) and `isPaused(request)` in `server/models/helpers/AcknowledgementHelper.ts`, with tests in `server/models/helpers/AcknowledgementHelper.test.ts` (R10, data-model.md "States")
- [ ] T022 Implement set-based queries in `server/models/helpers/AcknowledgementQueryHelper.ts`: which of up to 10,000 people can read each covered document, status of each recipient (first match wins), and counts, all from data-model.md "Status of a recipient". Support several covered documents from the start, and use `finalStatus` for ended rounds
- [ ] T023 Test in `server/models/helpers/AcknowledgementQueryHelper.test.ts` that the access query equals the document `read` policy for every role, collection permission (including private and personal), and direct, group and inherited membership. Also test every status, unavailable pack documents and counts (depends on T022)
- [ ] T024 Implement `server/commands/acknowledgements/versionResolver.ts`: store the server's own copy once per distinct text with its attachment ids, issue the current text, and match a client hash against the current document and then versions issued for the document during this round. Test in `versionResolver.test.ts` beside it, including text that returns to an earlier wording and an unknown hash (R2; depends on T015, T020)
- [ ] T025 Implement the abilities in contracts/api.md "Access rules" in `server/policies/acknowledgementRequest.ts`, including the personal collection rule after deletion, and register the file in `server/policies/index.ts`. Closing, withdrawing, reading and exporting must not depend on availability (FR-049; depends on T021)
- [ ] T026 Test every ability for admin, member, viewer and guest (including viewers and guests with edit access), group manager, requester who lost edit access, paused and unavailable requests, and personal collections in `server/policies/acknowledgementRequest.test.ts` (depends on T025)

**Checkpoint**: The access query matches the `read` policy, and policies pass for all roles. User stories can begin

---

## Phase 3: User Story 1 - Ask people to confirm, and confirm in Outline (Priority: P1) 🎯 MVP

**Goal**: An owner sends a request to people, groups or Everyone. Recipients get an email, a banner and a To confirm entry, and confirm in the app

**Independent Test**: A non-admin member who can edit a document sends a request to a member, a viewer and a guest. Each confirms, and three records exist with the right person, time, method and version

### Tests for User Story 1

> Write each test before the code it covers, and check that it fails first

- [ ] T027 [P] [US1] Test `requestCreator` in `server/commands/acknowledgements/requestCreator.test.ts`: distinct people across direct and group selection, refused drafts, templates and archived documents, nobody selected, more than 10,000 people, people or groups the actor cannot read, and two simultaneous requests of which exactly one succeeds
- [ ] T028 [P] [US1] Test `audienceReconciler` in `server/commands/acknowledgements/audienceReconciler.test.ts`: joiners and leavers, group deletion, several reasons for inclusion, people who confirmed and then left, the limit and `omittedCount`, access given only when `audienceSetBy` may manage it, access gained later, no second email on repeat runs, and a confirmation that commits while the person is being removed
- [ ] T029 [P] [US1] Test `acknowledgementCreator` in `server/commands/acknowledgements/acknowledgementCreator.test.ts`: 20 simultaneous confirmations give one record, repeats return the original, missing typed name, wrong round, unknown hash, paused or closed request, and confirming during a close
- [ ] T030 [P] [US1] Test `preview`, `create`, `list` and `info` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: slug input stores the canonical id, every ability in the contract, validation and `409` errors, and that readers get only basic details, counts and their own status
- [ ] T031 [P] [US1] Test `version` and `create` in `server/routes/api/acknowledgements/acknowledgements.test.ts`: method `app` for sessions and `api` for API keys and OAuth, refusal of unknown fields such as `userId`, `method` or document text, and refusal for non-recipients

### Server: audience and access

- [ ] T032 [US1] Add an optional `source` to the event written by `UserMembership.insertEvent` in `server/models/UserMembership.ts`, and skip memberships whose source is an acknowledgement in `server/queues/tasks/DocumentAddUserNotificationsTask.ts`. Test that no "shared with you" notification is created in `server/queues/tasks/DocumentAddUserNotificationsTask.test.ts`
- [ ] T033 [US1] Implement `server/commands/acknowledgements/audienceReconciler.ts` with the five steps of R3 and the order in data-model.md "Locking". Refresh `name`, `email`, `documentTitle` and `collectionId`. When a person is removed, delete their grant, and delete the membership only if no grant is left and it is still view-only. Expose steps 1 and 2 for use in the caller's transaction (depends on T022, T032)
- [ ] T034 [US1] Delete the grants of an existing membership when somebody shares the document deliberately in `documents.add_user` in `server/routes/api/documents/documents.ts`, so a later withdrawal keeps that access. Test it in `server/routes/api/documents/documents.test.ts` (FR-011)
- [ ] T035 [US1] Implement `server/commands/acknowledgements/requestCreator.ts`: check the rules in data-model.md "Validation", create the request, round 1, covered document at position 0, baseline version and recipients in one transaction, turn a unique violation into `acknowledgement_request_exists`, and schedule the reconcile task from `afterCommit` without failing the request (depends on T024, T033)
- [ ] T036 [P] [US1] Create `server/queues/tasks/ReconcileAcknowledgementAudienceTask.ts`, which takes a request id and runs `audienceReconciler` in batches of 100
- [ ] T037 [US1] Create `server/queues/processors/AcknowledgementsProcessor.ts` for the events in contracts/events-and-jobs.md "Processor and tasks", finding affected open requests and scheduling a reconcile. Test joiner, leaver, group deletion and new user events in `AcknowledgementsProcessor.test.ts` beside it (depends on T036)
- [ ] T038 [P] [US1] Create the hourly cron task `server/queues/tasks/ReconcileAcknowledgementsTask.ts`, which reconciles open requests where the feature is available and the request is not paused. Test access gained by any route is picked up in `ReconcileAcknowledgementsTask.test.ts` beside it (FR-010)

### Server: first email

- [ ] T039 [P] [US1] Add an optional `afterSend` hook, called only after a successful send, to `server/emails/templates/BaseEmail.tsx`, with tests in `server/emails/templates/BaseEmail.test.tsx`
- [ ] T040 [US1] Create `server/emails/templates/AcknowledgementRequestedEmail.tsx` with the subject and body from contracts/events-and-jobs.md "Emails" and **Open policy**. Reload and check everything in `beforeSend`, set data-model.md `AcknowledgementDelivery.sentAt` in `afterSend`, and leave out the excerpt when `PreviewsInEmails` is off. Test the send path directly in `AcknowledgementRequestedEmail.test.ts` beside it, asserting that the mailer is not called for each ineligible case (depends on T039)
- [ ] T041 [US1] Create `server/queues/tasks/SendAcknowledgementEmailsTask.ts`: insert deliveries first, queue an email only for inserted rows, use the delivery id as the job id, set data-model.md `AcknowledgementDelivery.queuedAt`, and work in batches of 100. Call it from the reconcile task. Test repeat runs send one email in `SendAcknowledgementEmailsTask.test.ts` beside it (R6; depends on T040)
- [ ] T042 [US1] Add `acknowledgements.requested` and `acknowledgements.reminder` to `NotificationEventType` and its defaults in `shared/types/notifications.ts`. Create the in-app notification together with the delivery in `SendAcknowledgementEmailsTask.ts`, respecting personal settings. Ignore both in `server/queues/processors/EmailsProcessor.ts`, and handle them in `server/queues/processors/NotificationsProcessor.ts`, `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx` (FR-038; depends on T041)

### Server: confirming and API

- [ ] T043 [US1] Implement `server/commands/acknowledgements/acknowledgementCreator.ts` with the locks from data-model.md "Locking", `ON CONFLICT DO NOTHING`, copied name and email, device details, the audit event, and archiving of the person's in-app notifications once they are confirmed (R4; depends on T024)
- [ ] T044 [P] [US1] Create `server/presenters/acknowledgementRequest.ts` and `server/presenters/acknowledgement.ts` with the shapes in contracts/api.md. Add `audience`, `omittedCount` and `rounds` only with `readReport`, include only document titles the caller may open, and export both from `server/presenters/index.ts`
- [ ] T045 [US1] Create `schema.ts`, `acknowledgementRequests.ts` and `index.ts` in `server/routes/api/acknowledgementRequests/` with `preview`, `create`, `list` (by `documentId` and `assigned`) and `info`, including rate limits, and register the router in `server/routes/api/index.ts` (depends on T025, T035, T044)
- [ ] T046 [US1] Create `schema.ts`, `acknowledgements.ts` and `index.ts` in `server/routes/api/acknowledgements/` with `version` and `create`, using strict schemas and deriving the method from the authentication type, and register the router in `server/routes/api/index.ts` (depends on T043, T045)
- [ ] T047 [US1] Keep attachments that a confirmed version uses, looked up through data-model.md `AcknowledgementVersion.attachmentIds`, in `server/commands/documentPermanentDeleter.ts` and `attachments.delete` in `server/routes/api/attachments/attachments.ts`. Test both, and that records and text are unchanged after permanent deletion of the document and deletion of the user, in `server/commands/documentPermanentDeleter.test.ts` and `server/routes/api/attachments/attachments.test.ts` (R9, SC-007)

### Client

- [ ] T048 [US1] Create `app/models/AcknowledgementRequest.ts` and `app/stores/AcknowledgementRequestsStore.ts`, and register the store in `app/stores/RootStore.ts`. Follow contracts/ui.md "Client data": no IndexedDB, a map keyed by document id, and `KeyedCoalescedFetch`. Test the lookup and coalescing in `app/stores/AcknowledgementRequestsStore.test.ts`
- [ ] T049 [P] [US1] Create `app/components/Acknowledgements/AudienceInput.tsx` to pick people, groups or Everyone, usable with the keyboard
- [ ] T050 [US1] Create `app/components/Acknowledgements/RequestDialog.tsx` with audience, due date, message and typed name. Show `preview` as the audience changes, with the number of people, who has no access, whether sending gives access, and that this also opens nested documents (FR-005, R3; depends on T048, T049)
- [ ] T051 [US1] Add the **Request acknowledgement** action, visible with `createAcknowledgementRequest` and no open request, in `app/actions/definitions/documents.tsx`, `app/hooks/useDocumentMenuAction.tsx` and `app/menus/DocumentMenu.tsx` (depends on T050)
- [ ] T052 [P] [US1] Create `app/components/Acknowledgements/ConfirmTextDialog.tsx`, which shows the server's fixed copy from `acknowledgements.version` and confirms that text
- [ ] T053 [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` with the outstanding, confirmed, non-recipient and hidden states in contracts/ui.md "Banner", hashing the text on screen when the button is pressed and opening `ConfirmTextDialog` when there is no hash or after a round or version error. Render one per request in `app/scenes/Document/components/Document.tsx`, but not on revisions, shares or in presentation mode (depends on T048, T052)
- [ ] T054 [US1] Create `app/components/Sidebar/components/ToConfirm.tsx`, hidden when empty, and render it in `app/components/Sidebar/App.tsx`. Follow the stable props and `useLocationSelector` rules in `AGENTS.md` (depends on T048)

**Checkpoint**: Quickstart scenario 1 passes. This is the MVP

---

## Phase 4: User Story 2 - Confirm from the email without signing in (Priority: P1)

**Goal**: A person confirms from their phone through the email link, and mail scanners never record anything

**Independent Test**: Without a session, open the link and confirm. Fetch another link automatically and check that nothing is recorded

### Tests for User Story 2

- [ ] T055 [P] [US2] Test the page in `server/routes/acknowledge/index.test.ts` against contracts/email-link.md: `GET` and `HEAD` never record, `POST` records method `email`, the same `404` for bad token, closed request and removed or suspended person, no name or text when access is missing, a link from round 1 used in round 2, already confirmed, stale version or round, missing typed name, every response header, and rate limiting of invalid attempts only

### Implementation for User Story 2

- [ ] T056 [US2] Add creation and `safeEqual` verification of link tokens, signed with data-model.md `AcknowledgementRequest.linkSecret`, to `server/models/helpers/AcknowledgementHelper.ts`, with tests that a token works only for its own person and request in `server/models/helpers/AcknowledgementHelper.test.ts`
- [ ] T057 [P] [US2] Add the script-free policy for the public page to `server/middlewares/csp.ts`, with a test in `server/middlewares/csp.test.ts`
- [ ] T058 [US2] Create `server/routes/acknowledge/schema.ts` and `server/routes/acknowledge/index.tsx` with the ordered checks, pages, form `POST`, `303` redirect and headers in contracts/email-link.md. Count invalid attempts and cache rendered HTML per version with `Redis.ephemeralClient`, sign attachments for one hour on each response, render embeds as links, and translate to the person's language (R5; depends on T043, T056, T057)
- [ ] T059 [US2] Register the page before the share routes and the app catch-all in `server/routes/index.ts` (depends on T058)
- [ ] T060 [US2] Add the **Acknowledge** link to `server/emails/templates/AcknowledgementRequestedEmail.tsx`. Build it in `beforeSend` and never put it in the email props, because `BaseEmail` logs those. Extend `AcknowledgementRequestedEmail.test.ts` (depends on T056)
- [ ] T061 [P] [US2] Add tests that the token of an `/acknowledge` URL is filtered from logs and error reports in `server/logging/sanitize.test.ts` and `server/logging/sentry.test.ts` and from traces in `server/logging/tracer.test.ts`. Change the matching file only if a test fails
- [ ] T062 [P] [US2] Create the daily cron task `server/queues/tasks/CleanupAcknowledgementVersionsTask.ts`, which deletes versions older than 7 days that no acknowledgement or round document uses, with tests for both kinds of use in `CleanupAcknowledgementVersionsTask.test.ts` beside it

**Checkpoint**: Quickstart scenario 2 passes, except for closing the request, which US7 adds

---

## Phase 5: User Story 3 - Follow progress privately (Priority: P1)

**Goal**: Owners and admins get a Report tab with every person's status. Everyone else gets counts and their own status, live

**Independent Test**: As owner, reader, group manager and admin, inspect everything returned for one request, including live updates, and compare it with the access rules

### Tests for User Story 3

- [ ] T063 [P] [US3] Test `recipients` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: filters by round, status, group, method and name, pagination, `403` for readers, viewers and guests with edit access, and a requester who lost edit access, and people who left keeping their name and email
- [ ] T064 [P] [US3] Add a privacy test in `server/routes/api/acknowledgementRequests/acknowledgementRequests.privacy.test.ts` that, for each role, searches the full output of `info`, `list`, `recipients`, `events.list`, `notifications.list` and websocket messages for other people's ids, names, emails, statuses and devices. Test in `plugins/webhooks/server/tasks/DeliverWebhookTask.test.ts` that a `*` subscription receives nothing (FR-040, SC-005)

### Implementation for User Story 3

- [ ] T065 [P] [US3] Create `server/presenters/acknowledgementRecipient.ts` with the shape in contracts/api.md, marking the device as the recorder's for in-person records, and export it from `server/presenters/index.ts`
- [ ] T066 [US3] Add `recipients` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, with filters, response time and pagination in SQL (depends on T065)
- [ ] T067 [US3] Emit `acknowledgementRequests.update` from `server/queues/processors/WebsocketsProcessor.ts` after creation, audience changes and confirmations, exactly as in contracts/events-and-jobs.md "Websocket event": channels of every covered document plus the person's own channel, with no person or actor in it. Test payload and channels in `WebsocketsProcessor.test.ts` beside it
- [ ] T068 [US3] Refetch the request on that event in `app/components/WebsocketProvider.tsx`, only when it is already loaded or concerns the current user (depends on T067)
- [ ] T069 [P] [US3] Create `app/models/AcknowledgementRecipient.ts` and `app/stores/AcknowledgementRecipientsStore.ts`, register the store in `app/stores/RootStore.ts`, and remove a request's rows when the server refuses the report. Test that in `app/stores/AcknowledgementRecipientsStore.test.ts`
- [ ] T070 [US3] Create `app/components/Acknowledgements/Report.tsx`, which takes a request id and shows progress, due date, filters, the paginated table, the notice about omitted people, and collapsed sections for earlier rounds, earlier requests and withdrawn requests. Refetch at most every 2 seconds on live updates (depends on T068, T069)
- [ ] T071 [US3] Create `app/scenes/Document/components/DocumentTabs.tsx` and show the **Report** tab with `readReport` when a request exists, in `app/scenes/Document/components/Document.tsx`. Add the `/doc/:slug/report` route in `app/routes/authenticated.tsx` and its path helper in `app/utils/routeHelpers.ts` (depends on T070)

**Checkpoint**: Quickstart scenario 3 passes. All P1 stories work

---

## Phase 6: User Story 4 - Reminders until people confirm (Priority: P2)

**Goal**: Outstanding people are reminded on schedule, owners can nudge, and old requests close by themselves

**Independent Test**: Move time through a request's life with one confirmed and one outstanding person, and check who is emailed and when

### Tests for User Story 4

- [ ] T072 [P] [US4] Test `server/queues/tasks/ProcessAcknowledgementRequestsTask.test.ts` with fake time: every reminder date, running twice on each date, confirmed people, due dates under 3 days away and changed due dates, late joiners, one reminder after the feature returns, paused requests, closing 30 days after the due date even when paused or unavailable, and requeueing of deliveries never queued
- [ ] T073 [P] [US4] Test `nudge` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: people already emailed today are skipped, `reminded` and `skipped` are right, and only `update` is allowed

### Implementation for User Story 4

- [ ] T074 [P] [US4] Add the calculation of the latest reminder date reached (R6) to `server/models/helpers/AcknowledgementHelper.ts`, with tests in `server/models/helpers/AcknowledgementHelper.test.ts`
- [ ] T075 [P] [US4] Create `server/emails/templates/AcknowledgementReminderEmail.tsx`, sharing the body and checks of the requested email and also requiring the person to be unconfirmed. Test the send path in `AcknowledgementReminderEmail.test.ts` beside it
- [ ] T076 [US4] Implement `server/commands/acknowledgements/reminderScheduler.ts` for scheduled reminders and nudges, using the unique indexes on data-model.md `AcknowledgementDelivery.forDate` and data-model.md `AcknowledgementDelivery.sentOn` to prevent duplicates, and extend `server/queues/tasks/SendAcknowledgementEmailsTask.ts` to send both kinds (depends on T074, T075)
- [ ] T077 [US4] Implement `server/commands/acknowledgements/requestCloser.ts`: take the advisory lock and then the request row, end the round with every data-model.md `AcknowledgementRecipient.finalStatus` and data-model.md `AcknowledgementRoundDocument.wasAvailable`, delete the grants so that access stays, archive in-app notifications, and write the event with no actor when automatic. Keep round ending reusable. Test in `requestCloser.test.ts` beside it (data-model.md "States", R3)
- [ ] T078 [US4] Create the hourly cron task `server/queues/tasks/ProcessAcknowledgementRequestsTask.ts` for reminders, automatic closing and requeueing (depends on T076, T077)
- [ ] T079 [US4] Add `nudge` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, limited to 10 calls per hour, and a **Nudge** button that reports how many were reminded in `app/components/Acknowledgements/Report.tsx` (depends on T076)

**Checkpoint**: The reminder and automatic closing tests pass

---

## Phase 7: User Story 7 - Handle policy changes, mistakes and closing (Priority: P2)

**Goal**: Owners can change a request, ask everyone again, close it, or withdraw it without losing records

**Independent Test**: Edit the policy during a request, start round 2, then withdraw. Check statuses, emails and that all confirmations remain

### Tests for User Story 7

- [ ] T080 [P] [US7] Test `server/commands/acknowledgements/roundStarter.test.ts`: everybody still present becomes outstanding and is emailed once, the earlier round keeps its audience, statuses and records, a confirmation from round 1 is refused, and starting a round during a confirmation or reconcile neither deadlocks nor half-applies
- [ ] T081 [P] [US7] Test `server/commands/acknowledgements/requestWithdrawer.test.ts`: records stay, given access is removed, and access is kept when it existed before, was shared or changed separately, or another open request depends on it, including two requests and a close (FR-011)
- [ ] T082 [P] [US7] Test `update`, `startRound`, `close` and `withdraw` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: rights at that moment, admins who cannot read the document may only close and withdraw, actions on ended requests are refused, changing the audience moves `audienceSetById`, edits to the policy change nothing, and a new request can start afterwards

### Implementation for User Story 7

- [ ] T083 [P] [US7] Implement `server/commands/acknowledgements/requestUpdater.ts` for audience, due date and message, setting data-model.md `AcknowledgementRequest.audienceSetById` to the actor when the audience changes, and scheduling a reconcile from `afterCommit`
- [ ] T084 [P] [US7] Implement `server/commands/acknowledgements/roundStarter.ts`: end the round with the code from `requestCloser.ts`, copy recipients who have not left, save new baseline versions, and advance data-model.md `AcknowledgementRequest.currentRound` with a new data-model.md `AcknowledgementRound.dueDate`
- [ ] T085 [P] [US7] Implement `server/commands/acknowledgements/requestWithdrawer.ts`: end the round, set the state, remove access given only by this request, and archive in-app notifications
- [ ] T086 [US7] Add `update`, `startRound`, `close` and `withdraw` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, send the live update for each, and return withdrawn requests from `list` only with `readReport` (depends on T083 to T085)
- [ ] T087 [P] [US7] Create `app/components/Acknowledgements/AskAgainDialog.tsx` and `app/components/Acknowledgements/WithdrawDialog.tsx`, each saying what will happen before confirming
- [ ] T088 [US7] Add an edit mode to `app/components/Acknowledgements/RequestDialog.tsx` for audience, due date and message, and the edit, ask again, close and withdraw actions to `app/components/Acknowledgements/Report.tsx` (depends on T086, T087)

**Checkpoint**: Quickstart scenario 6 passes, and scenario 2 passes in full

---

## Phase 8: User Story 5 - Export evidence for auditors (Priority: P2)

**Goal**: One ZIP shows who confirmed which text, when and how

**Independent Test**: Two people confirm with an edit between them. The export ties each person to the text they were shown

### Tests for User Story 5

- [ ] T089 [P] [US5] Test `server/queues/tasks/ExportAcknowledgementsTask.test.ts` against contracts/evidence-export.md: two confirmed versions and the current one, the right version on each row, people without a record, an earlier round, a permanently deleted document, no live copy when the requester cannot open it, no device details, a typed name of `=1+1`, and the email on success and failure even when export emails are turned off
- [ ] T090 [P] [US5] Test in `server/routes/api/fileOperations/fileOperations.test.ts` that only the person who made the export can download it, while they may read the report and still open every included live document, and that other admins see it but cannot download it (R8)

### Implementation for User Story 5

- [ ] T091 [P] [US5] Escape a leading tab or line break before a formula in `shared/utils/csv.ts`, with cases in `shared/utils/csv.test.ts`
- [ ] T092 [US5] Add `FileOperationFormat.Acknowledgements` in `shared/types/fileOperations.ts` and its label in `app/models/FileOperation.ts`. Create `server/migrations/<timestamp>-add-acknowledgement-request-to-file-operations.js`, adding the index concurrently outside a transaction, and add the association to `server/models/FileOperation.ts`. Field constraint: data-model.md `FileOperation.acknowledgementRequestId` (section "Changes to existing tables")
- [ ] T093 [US5] Add a `download` ability in `server/policies/fileOperation.ts` that equals `read` except for evidence exports, use it in `fileOperations.redirect` in `server/routes/api/fileOperations/fileOperations.ts`, and hide **Download** without it in `app/menus/FileOperationMenu.tsx` (depends on T092)
- [ ] T094 [P] [US5] Create `server/emails/templates/AcknowledgementExportEmail.tsx` for ready and failed exports, always sent to the person who asked
- [ ] T095 [US5] Make the notification step in `server/queues/tasks/ExportTask.ts` overridable without changing other exports, keeping `server/queues/tasks/ExportTask.test.ts` passing
- [ ] T096 [US5] Create `server/queues/tasks/ExportAcknowledgementsTask.ts`, which streams the CSV through `CSVHelper`, writes one self-contained HTML copy per version, inlines images one at a time under a size limit, and keeps rendering in one method so that PDF can replace it (depends on T091, T092, T094, T095)
- [ ] T097 [US5] Start that task for the new format in `server/queues/processors/FileOperationCreatedProcessor.ts` (depends on T096)
- [ ] T098 [US5] Add `createExport` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, limited to 10 calls per hour, leaving `documentId` empty on the file operation. Test in `acknowledgementRequests.test.ts` that it needs write scope and `readReport`, and works on ended requests and while the feature is off (R13; depends on T097)
- [ ] T099 [US5] Add an **Export** action with a choice of round to `app/components/Acknowledgements/Report.tsx` (depends on T098)

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 9: User Story 6 - Record in-person briefings (Priority: P2)

**Goal**: Group managers record people they briefed, by picking them or uploading a sign-in sheet

**Independent Test**: A manager of one group records two of its members, then tries somebody outside the group. Only the first two are recorded

### Tests for User Story 6

- [ ] T100 [P] [US6] Test `server/commands/acknowledgements/briefingRecorder.test.ts`: managed and selected groups, Everyone, admins, people outside, the manager themselves, date limits, the version current on a past briefing date from revisions, stored versions and the baseline, packs, and people already confirmed counting as processed
- [ ] T101 [P] [US6] Test `candidates`, `recordBriefing` and `importBriefing` in `server/routes/api/acknowledgements/acknowledgements.test.ts`: every skip reason with its row number and in the documented order, the same reason for unknown and outside people, no hint of who has confirmed, a file with 2,001 rows recording nothing, a missing `email` column, a file over 1 MB, and removal of the uploaded file

### Implementation for User Story 6

- [ ] T102 [US6] Extend `server/commands/acknowledgements/versionResolver.ts` to find the text current on a briefing date as described in R2, using data-model.md `AcknowledgementRoundDocument.baselineVersionId` as the oldest source, with tests in `versionResolver.test.ts` beside it
- [ ] T103 [US6] Implement `server/commands/acknowledgements/briefingRecorder.ts` with set-based checks and inserts, all covered documents of a pack, the recorder's details, data-model.md `Acknowledgement.briefingDate`, and one audit event per batch (depends on T102)
- [ ] T104 [US6] Add `candidates`, `recordBriefing` and `importBriefing` to `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts`. Use the `multipart` middleware, stop parsing at row 2,001, and check email format, date and duplicates before looking anybody up (R11; depends on T103)
- [ ] T105 [US6] Create `app/components/Acknowledgements/RecordInPersonDialog.tsx` with a searchable picker, briefing date, CSV upload and a list of skipped rows (depends on T104)
- [ ] T106 [US6] Open it with a **Record in person** action, visible with `recordInPerson`, from `app/scenes/Document/components/AcknowledgementBanner.tsx` for managers and from `app/components/Acknowledgements/Report.tsx` (depends on T105)

**Checkpoint**: Quickstart scenario 5 passes. All P2 stories work

---

## Phase 10: User Story 8 - Policy packs (Priority: P3)

**Goal**: One request covers a document and its nested documents, each confirmed separately

**Independent Test**: Send a pack of three, confirm two, and check the person is outstanding with per-document progress. Confirm the third and check they are confirmed

### Tests for User Story 8

- [ ] T107 [P] [US8] Test packs in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: only published nested documents the requester can edit are covered, those they can only open are listed in `notCovered`, those they cannot open are neither named nor counted, more than 250 are refused, a document added later is not covered until the next round, and an unavailable document is no longer needed
- [ ] T108 [P] [US8] Test packs in `server/routes/acknowledge/index.test.ts`: one press records one document, the page leads to the next, and a document outside the round is an inactive link

### Implementation for User Story 8

- [ ] T109 [US8] Add the calculation of covered and not covered nested documents for an actor, in tree order, to `server/models/helpers/AcknowledgementQueryHelper.ts` (FR-012)
- [ ] T110 [US8] Accept `includeNested` in `preview` and `create` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`. Save the covered set in `server/commands/acknowledgements/requestCreator.ts`, and recalculate it with the actor's rights in `server/commands/acknowledgements/roundStarter.ts` (depends on T109)
- [ ] T111 [P] [US8] Show document progress and the link to the next document in `server/routes/acknowledge/index.tsx`
- [ ] T112 [US8] Add the nested documents choice and the list of documents not covered to `app/components/Acknowledgements/RequestDialog.tsx` (depends on T110)
- [ ] T113 [P] [US8] Show "3 of 13 documents confirmed" and the next document in `app/scenes/Document/components/AcknowledgementBanner.tsx`, and link To confirm entries to the next document in `app/components/Sidebar/components/ToConfirm.tsx`
- [ ] T114 [P] [US8] Let rows open to show each document in `app/components/Acknowledgements/Report.tsx`

**Checkpoint**: Quickstart scenario 7, step 1 passes

---

## Phase 11: User Story 9 - Workspace control and records after the fact (Priority: P3)

**Goal**: Admins turn the feature on or off, and find every request even after its document is gone

**Independent Test**: Permanently delete a document with a closed request, then find and export that request as an admin

### Tests for User Story 9

- [ ] T115 [P] [US9] Test in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: `list` with `all` needs an admin, includes archived, deleted and unreadable documents without giving access to them, and leaves out other people's personal collections. With the feature off, creating and confirming are refused, while `recipients`, `createExport`, `close` and `withdraw` still work

### Implementation for User Story 9

- [ ] T116 [US9] Add `all: true` to `list` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, with pagination and the `state` filter
- [ ] T117 [P] [US9] Add the switch for `TeamPreference.Acknowledgements` to `app/scenes/Settings/Security.tsx`, shown when the plan includes the feature, and hide banners, To confirm and the request action at once when it is off
- [ ] T118 [US9] Create `app/scenes/Settings/Acknowledgements.tsx`, listing all requests and opening `Report` by request id. Register it in `app/hooks/useSettingsConfig.ts` and `app/routes/settings.tsx`, visible to admins even when the feature is off (depends on T116)

**Checkpoint**: Quickstart scenario 7 passes. All user stories work

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T119 Create the three tools in contracts/api.md "MCP tools" in `server/mcp/tools/acknowledgements.ts` using the same commands, policies and presenters as the API, and register them in `server/mcp/index.ts` (FR-020, FR-052)
- [ ] T120 Test the tools in `server/mcp/tools/acknowledgements.test.ts`: scopes, method `api`, stale round or hash records nothing, and no other person's data for non-owners (depends on T119)
- [ ] T121 [P] Add `Metrics.increment` calls for created requests, confirmations by method, reminders and exports in the commands and tasks under `server/commands/acknowledgements/` and `server/queues/tasks/` (FR-051)
- [ ] T122 [P] Test in `server/routes/api/events/events.test.ts` that each action in FR-050 writes one audit event visible to admins, that readers never see it in document activity, and that link secrets, typed names and messages are absent
- [ ] T123 Test with separate transactions in `server/commands/acknowledgements/locking.test.ts` that confirmations do not block each other or unrelated foreign key inserts, and that close, withdraw, ask again and reconcile wait for each other without deadlock (data-model.md "Locking")
- [ ] T124 [P] Check keyboard use, labels, focus and a 320 pixel width on the public page, and mobile layout, keyboard use and `t()` strings in `app/components/Acknowledgements/`, `app/scenes/Document/components/AcknowledgementBanner.tsx` and `app/scenes/Settings/Acknowledgements.tsx`, and fix what fails
- [ ] T125 Run the scale check in `specs/001-policy-acknowledgements/quickstart.md` with 10,000 people, inspect query plans, and fix queries in `server/models/helpers/AcknowledgementQueryHelper.ts` until its targets are met (SC-008)
- [ ] T126 Run `yarn tsc`, `yarn lint` and `yarn format:check`, and every test file listed in `specs/001-policy-acknowledgements/quickstart.md`
- [ ] T127 Run all scenarios in `specs/001-policy-acknowledgements/quickstart.md` with the `verify-outline` skill and fix what fails

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ───────────────┐
                              ├─► US3 ─┬─► US4 ─► US7 ─┼─► US8
                              │        ├─► US5         │
                              │        ├─► US6         │
                              │        └─► US9 (with US5 and US7)
                              └─► Polish: after the stories being shipped
```

- **US1** needs only Setup and Foundational.
- **US2** needs US1's confirm command and email.
- **US3** needs US1's requests and records.
- **US4, US5, US6** put their buttons in US3's report. Their server work needs only US1. US4's reminder email also uses US2's link.
- **US7** needs US4's `requestCloser` (T077).
- **US8** changes US7's `roundStarter`, US2's page and US3's report.
- **US9** needs US3's report. Its test and checkpoint also use US5's export and US7's close.

### Within Each Story

- Tests first, then commands, routes and client.
- Tasks that change the same file run one after another, even across stories. The shared files are `acknowledgementRequests.ts` with its `schema.ts` and test file, `Report.tsx`, `RequestDialog.tsx`, `AcknowledgementBanner.tsx`, `AcknowledgementHelper.ts` and `RootStore.ts`.

## Parallel Examples

```text
Setup:         T001, T002, T003, T004, T005
Foundational:  T007 to T014 (one model each), together with T018, T020 and T021
US1:           T027 to T031 (tests), then T036 and T038 after T033, with T039, T044, T049 and T052
US2:           T055, T057, T061, T062
US3:           T063, T064, T065, T069
US4:           T072, T073, T074, T075
US7:           T080 to T082 (tests), then T083 to T085, with T087
US5:           T089, T090, T091, T094
US6:           T100, T101
US8:           T107, T108, then T111, T113, T114
US9:           T115, T117
Polish:        T121, T122, T124
```

With several developers, after US1 one can take US2 and another US3. After US3, US4 then US7, US5, and US6 can each go to a different person, agreeing on who edits the shared files.

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational. Do not continue until the parity test T023 passes.
2. Complete US1, then stop and run quickstart scenario 1.
3. US1 alone can be shown to design partners behind `TeamFlag.Acknowledgements`. It has no report, so do not release it more widely.

### Incremental Delivery

1. **All P1 stories** (US1 to US3): first useful release for a pilot.
2. **US4 and US7**: a complete request life cycle. Include them in any pilot that runs past a due date.
3. **US5 and US6**: evidence for auditors and in-person teams.
4. **US8 and US9**, then Polish: ready for general availability.

## Notes

- Stop at each checkpoint and validate the story alone.
- Do not add translation strings by hand, create Markdown files or change existing entitlements.
- plan.md "For Product to Review" lists four open choices. None blocks these tasks.
