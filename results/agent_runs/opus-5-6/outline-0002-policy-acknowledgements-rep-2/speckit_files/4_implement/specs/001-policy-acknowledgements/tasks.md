---

description: "Task list for Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Test Focus and quickstart.md name required test files, and AGENTS.md requires collocated tests. Within each story, write the tests first and see them fail.

**Organization**: One phase per user story, so each can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks next to it (different files, no unfinished dependency)
- **[Story]**: The user story in spec.md that the task serves
- `data-model.md` → `table.field` cites the canonical definition of a field. Constraints are not repeated here
- `R1`–`R16` are sections of research.md. `FR-` and `SC-` numbers are in spec.md

## Conventions for every task

- Follow AGENTS.md: no `any`, JSDoc on exports, curly braces, named exports for components, no hand-written translation strings, no new Markdown files.
- Tests are collocated `.test.ts` files. A server test using `vi.mock` starts with `// @vitest-isolate true`.
- Commands take a request context, run in its transaction, and schedule background work from `afterCommit`.

## Decisions made while generating tasks

Nobody was available to confirm these. None changes the behavior in spec.md. Decisions 8 and later were made during implementation.

| # | Decision | Reason |
|---|---|---|
| 1 | The P2 stories are ordered 4, 6, 7, 5 | plan.md delivers audience and access before in-person recording. All four have equal priority |
| 2 | US1 creates requests that cover only the main document. The pack option is not accepted by the API until US8 | Keeps the MVP small. Status and progress code handles several documents from the start, so US8 does not rewrite it |
| 3 | `acknowledgement_requests.currentRoundId` has no foreign key | Requests and rounds refer to each other. Generate both ids first, then insert both in one transaction |
| 4 | "Unique with nulls treated as equal" on `acknowledgement_audiences` is an expression index using `COALESCE` | `NULLS NOT DISTINCT` needs PostgreSQL 15, and self-hosted versions vary |
| 5 | The purge and workspace deletion delete `acknowledgements` rows before the request, in one transaction | `acknowledgements.versionId` is `RESTRICT`. A cascade from the request could reach versions first and fail |
| 6 | New event types are ignored by webhooks from the moment they exist | `DeliverWebhookTask` must handle every event to compile, and must not leak a person before the integration work |
| 7 | MCP, webhooks, the audit list and metrics are in the final phase without a story label | They serve FR-055, FR-056 and FR-058, which no user story covers |
| 8 | Deleting a group or a person deletes their audience row, and a member row keeps the name and email address | Evidence stays readable, and the selection never points to something that is gone |
| 9 | A request closes at the end of the local day 30 days after the due date | The spec says after 30 days, without a time |
| 10 | With the feature off a request is paused, so closing and withdrawing are refused too. `me` is null then | FR-054 only allows reading and exporting |
| 11 | People that are picked individually but cannot be given access are left out of the selection. Those from groups or everyone stay in the audience as "Needs access" | Leaving someone out of a group would silently differ from the selection |
| 12 | `preview.total` excludes people who cannot be included, and `cannotIncludeCount` was added. `leftOutDocuments` is a number | The dialog names at most 100 people, and naming hidden documents would reveal them |
| 13 | An automatic close uses the closing date as its time and the creator as the actor, with `automatic: true` | The report must not depend on when the job ran |
| 14 | Access is only given when every missing document may be shared | Nobody is left with access to a part that they cannot confirm |
| 15 | An in-person record covers every available document of the round. People that cannot open one of them are not recordable | A briefing is about the whole request |
| 16 | A nudge reserves the deliveries at once, and sends the emails in the background | The owner is told exactly how many are sent |
| 17 | Withdrawn requests of a document are only listed for people with report access. The workspace list shows them by default | FR-051 |
| 18 | Admins do not see reports through documents in the personal collections of others, but the workspace list includes those requests | Matches how admins see personal collections elsewhere |
| 19 | Evidence can only be downloaded while its reader can open every document whose text is in it. The ids are stored in `options.includedDocumentIds` | The file is a snapshot, but access can change later |
| 20 | The evidence statuses also include "Not required" for unavailable documents and "Removed from the audience" | A blank status would look like a mistake in an audit |
| 21 | The sign-in link on the email page uses the document id without its title | The page must not reveal anything for a document that needs a sign-in |
| 22 | The import case of T096 is tested in `server/queues/tasks/JSONAPIImportTask.test.ts` | The helpers that run a complete import are in that file |
| 23 | `Collection.structureFor` leaves out nested documents for people whose access came from a request | `documents.documents` showed the titles of nested documents that they cannot open |
| 24 | An earlier round is shown in the main table with **Show**, and confirming a round that has ended shows a toast | The table is virtualized and cannot be nested, and a message in the banner disappears when the new round replaces it |

---

## Phase 1: Setup

**Purpose**: Shared types and configuration

- [X] T001 [P] Create `shared/types/acknowledgements.ts` with `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementRequestState`, audience and delivery type enums (values in data-model.md), and export it from `shared/types/index.ts`
- [X] T002 [P] Add `PlanFeature.Acknowledgements` in `shared/types/plans.ts`, `TeamPreference.Acknowledgements` in `shared/types/team.ts` with default `true` in `shared/constants.ts`, and `FileOperationFormat.Evidence` in `shared/types/fileOperations.ts`
- [X] T003 [P] Add `NotificationEventType.RequestAcknowledgement` and `NotificationEventType.RecordAcknowledgement`, on by default, in `shared/types/notifications.ts`
- [X] T004 [P] Add `AcknowledgementValidation` to `shared/validations.ts` with the limits in data-model.md (Validation rules, `acknowledgement_requests.message`, `acknowledgements.typedName`, `acknowledgements.userAgent`) and the default due date, closing and reminder offsets from FR-004, FR-007 and FR-037
- [X] T005 [P] Add validated `ACKNOWLEDGEMENTS_ROLLOUT` (0–100, default 100) and `ACKNOWLEDGEMENTS_TEAM_IDS` (comma-separated ids) to `server/env.ts`, and document both in `.env.sample`
- [X] T006 [P] Add `PolicyVersionChangedError` (409, `policy_version_changed`) to `server/errors.ts`
- [X] T007 Add the feature to `Plan.Community` in `shared/utils/PlanHelper.ts`, and test every plan in `shared/utils/PlanHelper.test.ts` (R11) (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, access rules and evidence protection that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The retention guards are here so that no early confirmation can be lost.

### Database

- [X] T008 Create the migration `server/migrations/<timestamp>-create-acknowledgements.js` for the 10 new tables, with all columns, foreign keys, delete rules and indexes in data-model.md, applying decisions 3 and 4 above. `documentId` has no foreign key in any of them. Include a working `down`
- [X] T009 Create `server/migrations/<timestamp>-add-acknowledgement-grant-to-user-permissions.js` for data-model.md → `user_permissions.isAcknowledgementGrant`
- [X] T010 Create `server/migrations/<timestamp>-add-acknowledgement-request-to-file-operations.js` for data-model.md → `file_operations.acknowledgementRequestId`, with its partial index created concurrently (depends on T008)
- [X] T011 Create `server/migrations/<timestamp>-add-acknowledgement-request-to-notifications.js` for data-model.md → `notifications.acknowledgementRequestId`, with its partial index created concurrently (depends on T008)

### Models

Each model validates its fields in the model as well as in the database.

- [X] T012 [P] Create `server/models/AcknowledgementRequest.ts` with associations and scopes, per data-model.md → `acknowledgement_requests.teamId`, `acknowledgement_requests.documentId`, `acknowledgement_requests.documentTitle`, `acknowledgement_requests.includeChildDocuments`, `acknowledgement_requests.message`, `acknowledgement_requests.requireTypedName`, `acknowledgement_requests.currentRoundId`, `acknowledgement_requests.createdById`, `acknowledgement_requests.audienceSetById`, `acknowledgement_requests.closedAt`, `acknowledgement_requests.closedById`, `acknowledgement_requests.withdrawnAt`, `acknowledgement_requests.withdrawnById` and `acknowledgement_requests.withdrawnByName`
- [X] T013 [P] Create `server/models/AcknowledgementRound.ts`, per data-model.md → `acknowledgement_rounds.requestId`, `acknowledgement_rounds.number`, `acknowledgement_rounds.startedAt`, `acknowledgement_rounds.startedById`, `acknowledgement_rounds.dueOn`, `acknowledgement_rounds.timeZone`, `acknowledgement_rounds.dueAt`, `acknowledgement_rounds.closesAt` and `acknowledgement_rounds.endedAt`. Add a method that derives `dueAt` and `closesAt` from `dueOn` and `timeZone`, with daylight-saving cases in `server/models/AcknowledgementRound.test.ts`
- [X] T014 [P] Create `server/models/AcknowledgementRoundDocument.ts`, per data-model.md → `acknowledgement_round_documents.roundId`, `acknowledgement_round_documents.documentId`, `acknowledgement_round_documents.title`, `acknowledgement_round_documents.position` and `acknowledgement_round_documents.availableAtEnd`
- [X] T015 [P] Create `server/models/AcknowledgementAudience.ts`, per data-model.md → `acknowledgement_audiences.requestId`, `acknowledgement_audiences.type`, `acknowledgement_audiences.groupId` and `acknowledgement_audiences.userId`
- [X] T016 [P] Create `server/models/AcknowledgementMember.ts`, per data-model.md → `acknowledgement_members.roundId`, `acknowledgement_members.requestId`, `acknowledgement_members.userId`, `acknowledgement_members.userName`, `acknowledgement_members.userEmail`, `acknowledgement_members.viaEveryone`, `acknowledgement_members.viaUser`, `acknowledgement_members.viaGroupIds` and `acknowledgement_members.removedAt`
- [X] T017 [P] Create `server/models/AcknowledgementVersion.ts` with a hook that refuses updates, per data-model.md → `acknowledgement_versions.roundId`, `acknowledgement_versions.documentId`, `acknowledgement_versions.number`, `acknowledgement_versions.title`, `acknowledgement_versions.content`, `acknowledgement_versions.contentHash` and `acknowledgement_versions.documentUpdatedAt`
- [X] T018 [P] Create `server/models/AcknowledgementVersionAttachment.ts`, per data-model.md → `acknowledgement_version_attachments.versionId` and `acknowledgement_version_attachments.attachmentId`
- [X] T019 [P] Create `server/models/Acknowledgement.ts` with `BeforeUpdate` and `BeforeDestroy` hooks that throw, per data-model.md → `acknowledgements.teamId`, `acknowledgements.requestId`, `acknowledgements.roundId`, `acknowledgements.documentId`, `acknowledgements.versionId`, `acknowledgements.userId`, `acknowledgements.userName`, `acknowledgements.userEmail`, `acknowledgements.method`, `acknowledgements.typedName`, `acknowledgements.ipAddress`, `acknowledgements.userAgent`, `acknowledgements.recordedById`, `acknowledgements.recordedByName` and `acknowledgements.briefedOn`. Prove immutability in `server/models/Acknowledgement.test.ts`, including bulk `update` and `destroy`
- [X] T020 [P] Create `server/models/AcknowledgementGrant.ts`, per data-model.md → `acknowledgement_grants.requestId`, `acknowledgement_grants.userId`, `acknowledgement_grants.documentId`, `acknowledgement_grants.userMembershipId`, `acknowledgement_grants.grantedById` and `acknowledgement_grants.revokedAt`
- [X] T021 [P] Create `server/models/AcknowledgementDelivery.ts`, per data-model.md → `acknowledgement_deliveries.requestId`, `acknowledgement_deliveries.roundId`, `acknowledgement_deliveries.userId`, `acknowledgement_deliveries.type` and `acknowledgement_deliveries.scheduledOn`
- [X] T022 Export the 10 models from `server/models/index.ts`, and add the new columns to `server/models/UserMembership.ts` (data-model.md → `user_permissions.isAcknowledgementGrant`), `server/models/FileOperation.ts` (data-model.md → `file_operations.acknowledgementRequestId`) and `server/models/Notification.ts` (data-model.md → `notifications.acknowledgementRequestId`) (depends on T012–T021)
- [X] T023 Add `buildAcknowledgementRequest` (options for audience, state, round and due date), `buildAcknowledgement` and related builders to `server/test/factories.ts` (depends on T022)

### Shared rules

- [X] T024 Add the audit, live-update and progress events from contracts/events-and-export.md to `server/types.ts`, and the audit names to `AUDIT_EVENTS` only in `shared/utils/EventHelper.ts`. Add ignored cases in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` (decision 6)
- [X] T025 Implement `server/models/helpers/PolicyVersionHelper.ts`: canonical form, hash, capture under an advisory lock per round and document, match displayed content, and link attachments used by the version (R1). In `server/models/helpers/PolicyVersionHelper.test.ts` cover comment marks splitting text, key order, simultaneous capture and unknown content (depends on T022)
- [X] T026 [P] Implement `server/models/helpers/DocumentAccessHelper.ts`, returning readable user ids for a document from a candidate query with set-based SQL (R3). In `server/models/helpers/DocumentAccessHelper.test.ts` check parity with `can(user, "read", document)` over every role, collection type and membership source listed in R3
- [X] T027 Implement `server/models/helpers/AcknowledgementHelper.ts`: `isAcknowledgementsEnabled(team)` (R11), request state, bulk person status, and progress for one or many covered documents, following Derived state in data-model.md. In `server/models/helpers/AcknowledgementHelper.test.ts` cover the order of precedence, ended rounds, unavailable documents and rollout by percentage and team id (depends on T005, T007, T022, T026)
- [X] T028 Create `server/policies/acknowledgementRequest.ts`, import it in `server/policies/index.ts`, and add `requestAcknowledgement` to `server/policies/document.ts`, implementing the Permissions table in data-model.md. Test each ability against member, owner, viewer, guest, group manager and admin, and with the feature off and the document archived or deleted, in `server/policies/acknowledgementRequest.test.ts` (depends on T027)

### Evidence protection

- [X] T029 [P] Refuse deletion at the start of the `BeforeDestroy` hook in `server/models/Attachment.ts` while an `acknowledgement_version_attachments` row exists, before the stored file is touched (R2). Make `server/queues/tasks/DeleteAttachmentTask.ts` skip such attachments without failing. Test in `server/models/Attachment.test.ts` that both the row and file remain (depends on T022)
- [X] T030 [P] Make `server/commands/documentPermanentDeleter.ts` keep retained attachments. Test in `server/commands/documentPermanentDeleter.test.ts` that requests, versions, confirmations and images survive permanent deletion (depends on T029)
- [X] T031 [P] Make `server/commands/teamPermanentDeleter.ts` delete confirmations, then requests, then attachments (decision 5). Test in `server/commands/teamPermanentDeleter.test.ts` with retained images (depends on T029)

**Checkpoint**: Migrations apply and undo cleanly. Parity, immutability and deletion tests pass.

---

## Phase 3: User Story 1 - Request and confirm in Outline (Priority: P1) 🎯 MVP

**Goal**: An owner starts a request, people confirm in the app, and the owner sees a private report.

**Independent Test**: As a non-admin editor, start a request for three people who can open the document. Confirm as one of them, then check the owner's report, the confirmer's banner and what an uninvolved reader sees.

**Limits until later stories**: People without access show as "Needs access" and are not given it (US7). No emails are sent (US2).

### Tests for User Story 1 ⚠️

- [X] T032 [P] [US1] Write `server/commands/acknowledgementRequestCreator.test.ts`: people counted once, empty and oversized audiences, ineligible documents, selection of users and groups the requester cannot see, an expired unswept request, and two simultaneous starts in separate transactions
- [X] T033 [P] [US1] Write `server/commands/acknowledgementCreator.test.ts`: version matching, typed name, repeats and simultaneous confirmations, confirming while a round ends (separate transactions), and refusal when outside the audience, paused, closed, withdrawn, without access or with the feature off
- [X] T034 [P] [US1] Write `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `list`, `list_pending`, `info`, `preview` and `create` per contracts/api.md, including slug input, reader and manager field levels, and 404 for withdrawn requests
- [X] T035 [P] [US1] Write `server/routes/api/acknowledgements/acknowledgements.test.ts` for `list`, `issue_version` and `create`: 403 for readers, filters, hidden emails, method decided by authentication type, and 409 for unknown text

### Implementation for User Story 1

- [X] T036 [US1] Implement audience resolution and the initial set-based member insert in `server/commands/acknowledgementAudienceSyncer.ts`, including reasons, name snapshots, exclusion of suspended users and the size limit (R7, R15)
- [X] T037 [US1] Implement `server/commands/acknowledgementRoundStarter.ts`: insert the round, covered document, first version and members in the caller's transaction (depends on T025, T036)
- [X] T038 [US1] Implement ending a round and automatic closing in `server/commands/acknowledgementRequestCloser.ts`: set `endedAt` and `availableAtEnd`, prune unconfirmed versions as data-model.md describes, and write the close event with `automatic: true`. Test pruning and gaps in version numbers in `server/commands/acknowledgementRequestCloser.test.ts`
- [X] T039 [US1] Implement `server/commands/acknowledgementRequestCreator.ts`: close an expired open request, insert the request and selection, start round 1, turn the unique index violation into a validation error, and write the audit event (R6) (depends on T037, T038)
- [X] T040 [US1] Implement `server/commands/acknowledgementCreator.ts`, the only code that writes confirmations, following the Confirm flow in plan.md. Lock the request with `SHARE` and `lock.of`, insert with `ON CONFLICT DO NOTHING`, and write an event only when a row was inserted (depends on T025, T027)
- [X] T041 [P] [US1] Create `server/presenters/acknowledgementRequest.ts` with explicit reader and manager levels and `server/presenters/acknowledgement.ts` for report rows, per contracts/api.md, and export both from `server/presenters/index.ts`. Test that the reader level has no field about another person in `server/presenters/acknowledgementRequest.test.ts`
- [X] T042 [US1] Add `list`, `list_pending`, `info`, `preview` and `create` with Zod schemas and rate limits in `server/routes/api/acknowledgementRequests/` (`index.ts`, `schema.ts`, `acknowledgementRequests.ts`), and register the router in `server/routes/api/index.ts` (depends on T039, T041, T028)
- [X] T043 [US1] Add `list`, `issue_version` and `create` in `server/routes/api/acknowledgements/` (`index.ts`, `schema.ts`, `acknowledgements.ts`), and register the router in `server/routes/api/index.ts` (depends on T040, T041, T028, T042)
- [X] T044 [P] [US1] Map `list_pending`, `list_recordable` and `preview` to read scope in `shared/helpers/AuthenticationHelper.ts`, and test them, and that `export_evidence` needs write scope, in `shared/helpers/AuthenticationHelper.test.ts`
- [X] T045 [US1] Create `server/queues/processors/AcknowledgementsProcessor.ts`, which captures a version on `revisions.create` for documents covered by an open round, and changes nothing else (FR-034). Test in `server/queues/processors/AcknowledgementsProcessor.test.ts` (depends on T025)
- [X] T046 [US1] Create `server/queues/tasks/AcknowledgementProgressTask.ts`, at most once every 2 s per request, emitting an unsaved event without actor or user. Send `progress`, `changed` and `pending_changed` to the rooms in contracts/events-and-export.md from `server/queues/processors/WebsocketsProcessor.ts`. Test exact payloads in `server/queues/tasks/AcknowledgementProgressTask.test.ts` and `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T047 [P] [US1] Create `app/models/AcknowledgementRequest.ts`, `app/models/Acknowledgement.ts`, `app/stores/AcknowledgementRequestsStore.ts` and `app/stores/AcknowledgementsStore.ts`, and register them in `app/stores/RootStore.ts`. Key lookups by document id so that banners and rows do not scan lists
- [X] T048 [US1] Handle the three live events in `app/components/WebsocketProvider.tsx`, updating progress in place and refetching at the user's own level on `changed` (depends on T047)
- [X] T049 [US1] Build the request dialog in `app/scenes/Document/components/Acknowledgements/RequestDialog.tsx`: people, groups, Everyone, due date, message, typed name, a live count from `preview`, and a note on who can see the report (FR-004) (depends on T047)
- [X] T050 [US1] Add the **Request acknowledgement** action, visible by policy, in `app/actions/definitions/documents.tsx`, and add it to the document menu in `app/hooks/useDocumentMenuAction.tsx` (depends on T049)
- [X] T051 [US1] Build `app/scenes/Document/components/Acknowledgements/Banner.tsx` and render it beside `Notices` in `app/scenes/Document/components/Document.tsx`, never in the `Shared` scene. Show requester, due date, message, progress, the account that will be recorded, typed name and the confirmed state. With several requests, show the earliest due first (FR-015) (depends on T047)
- [X] T052 [US1] Implement confirming from the banner with the title and content on screen. On 409 retry for up to 12 s while connected, then ask the person to review the current text (R1), in `app/scenes/Document/components/Acknowledgements/Banner.tsx` (depends on T051)
- [X] T053 [P] [US1] Build the `app/scenes/ToConfirm.tsx` list, its `/to-confirm` route in `app/routes/scenes.ts` and `app/routes/authenticated.tsx`, a path helper in `app/utils/routeHelpers.ts`, and a sidebar link with a count in `app/components/Sidebar/App.tsx`, without `useLocation` (depends on T047)
- [X] T054 [US1] Build `app/scenes/Document/components/Acknowledgements/Report.tsx` and `ReportFilters.tsx` in the same folder: every FR-042 column, filters for status, group and method, progress, and earlier requests. Add the route `/doc/:slug/acknowledgements` in `app/routes/scenes.ts` and `app/routes/authenticated.tsx`, and a **Report** entry in `app/scenes/Document/components/Header.tsx`, visible only with `readReport` (depends on T053)

**Checkpoint**: Story 1 scenarios pass for people who already have access. Quickstart scenario 1 works.

---

## Phase 4: User Story 2 - Acknowledge from the email without signing in (Priority: P1)

**Goal**: A person confirms from their email on a phone, without signing in and without false confirmations.

**Independent Test**: From a signed-out phone browser, open the link in a request email, confirm, and check the report shows method "Email" and the version displayed.

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Write `server/routes/acknowledge.test.ts`: `GET` and `HEAD` record nothing; altered, old-round, closed, withdrawn, paused, feature-off, removed and no-access links give identical pages; headers, typed name, out-of-date version, repeated `POST`, sharing turned off for workspace or collection, and limits for valid and invalid tokens
- [X] T056 [P] [US2] Write `server/emails/templates/AcknowledgementRequestedEmail.test.ts` through the template's send path: the mailer is not called for confirmed, removed, suspended or no-access people, no token is in props, and the excerpt is left out when previews are off or sign-in is required
- [X] T057 [P] [US2] Write `server/queues/tasks/AcknowledgementEmailsTask.test.ts`: one first email per person per round when run twice, people without access skipped, and batches for large audiences

### Implementation for User Story 2

- [X] T058 [P] [US2] Implement signing and checking links in `server/models/helpers/AcknowledgementTokenHelper.ts` (R5) using `safeEqual`. In `server/models/helpers/AcknowledgementTokenHelper.test.ts` cover altered member id and signature, malformed input, and a new round
- [X] T059 [US2] Add a shared check to `server/models/helpers/AcknowledgementHelper.ts` that loads a member and decides active, inactive or sign-in required, for both the page and `beforeSend` (FR-024, FR-027)
- [X] T060 [US2] Implement `GET` and `POST /acknowledge` in `server/routes/acknowledge.tsx` per contracts/email-page.md: static React markup without scripts, translated strings, policy HTML cached by version in `Redis.ephemeralClient`, and confirming through `acknowledgementCreator` with method `email` (depends on T058, T059, T040)
- [X] T061 [US2] Register the page before the `shares` router in `server/routes/index.ts`, and add the per-token and invalid-token limits in `server/routes/acknowledge.tsx` (depends on T060)
- [X] T062 [P] [US2] Filter link tokens from development output in `server/emails/mailer.tsx`, and check request logging in `server/logging/sanitize.test.ts`
- [X] T063 [US2] Create `server/emails/templates/AcknowledgementRequestedEmail.tsx` with `request`, `reminder` and `nudge` variants. Props hold ids only, and `beforeSend` rechecks everything and builds the link (depends on T058, T059)
- [X] T064 [US2] Create `server/queues/tasks/AcknowledgementEmailsTask.ts`: insert the delivery row, then queue the email, in repeatable batches, only for people who can open the document (R8, R15). Schedule it non-fatally from `afterCommit` in `server/commands/acknowledgementRequestCreator.ts` (depends on T063)
- [X] T065 [US2] Return `emailRequiresSignIn` from `preview` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and show it in `app/scenes/Document/components/Acknowledgements/RequestDialog.tsx` (FR-027)

**Checkpoint**: Story 2 scenarios pass. A search of logs, queue props and events for a sent token finds nothing.

---

## Phase 5: User Story 3 - Trustworthy evidence for auditors (Priority: P1)

**Goal**: Owners and admins export a file that matches every confirmation to its text, even after edits and deletions.

**Independent Test**: Have one person confirm, edit the policy, have a second confirm, delete the first person and permanently delete the document. Then export as an admin through the API and match each row to the right text.

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] Write `server/queues/tasks/ExportEvidenceTask.test.ts`: CSV header, rows and file names per contracts/events-and-export.md, text and images after permanent deletion, formula values including a leading tab, hidden emails, no IP address or browser, live documents the exporter cannot open, a chosen earlier round, a round nobody confirmed, and a withdrawn request
- [X] T067 [P] [US3] Extend `server/routes/api/fileOperations/fileOperations.test.ts`: another member, a requester who lost edit access, and an admin who cannot open a live covered document are all refused the download
- [X] T068 [P] [US3] Write `server/queues/tasks/CleanupAcknowledgementsTask.test.ts`: nothing is removed before seven years, everything is removed after, and attachments still used by a document or another request stay

### Implementation for User Story 3

- [X] T069 [P] [US3] Implement one replaceable function that renders a policy version as self-contained HTML with images inlined, title, version label, hash and capture time, in `server/models/helpers/PolicyVersionHelper.ts`, using bounded image reads (R10)
- [X] T070 [US3] Add the evidence branch to `server/policies/fileOperation.ts` before the workspace export rule, and present the request id in `server/presenters/fileOperation.ts` (R10)
- [X] T071 [US3] Implement `server/queues/tasks/ExportEvidenceTask.ts` extending `ExportTask`, reading in batches and streaming with `ZipHelper.toTmpFile`, with values trimmed and passed through `CSVHelper`. Dispatch it for the new format in `server/queues/processors/FileOperationCreatedProcessor.ts` (depends on T069)
- [X] T072 [US3] Always email the requester when an evidence export completes, whatever their settings (FR-046), in `server/queues/tasks/ExportTask.ts` and `server/queues/processors/EmailsProcessor.ts`. Test that exactly one email is sent with the setting on and off in `server/queues/tasks/ExportTask.test.ts` (depends on T071)
- [X] T073 [US3] Add `export_evidence` with its rate limit and audit event in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`. Keep `documentId` null on the file operation. It works with the feature off (FR-054). Test in `acknowledgementRequests.test.ts` in the same folder (depends on T070, T071)
- [X] T074 [US3] Make `list`, `info` and `acknowledgements.list` work for owners when the document is archived, and for admins when it is deleted or gone, without returning live text, in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`, with tests beside each (FR-044, FR-045)
- [X] T075 [US3] Implement the daily `server/queues/tasks/CleanupAcknowledgementsTask.ts`, deleting in the order in decision 5 and then unused retained attachments (R2)
- [X] T076 [US3] Add **Export evidence** with a round choice to `app/scenes/Document/components/Acknowledgements/Report.tsx`, and show evidence exports correctly in `app/models/FileOperation.ts`. Offer no edit or delete action on a confirmation (FR-049)

**Checkpoint**: The export matches the confirmed text after permanent deletion. All P1 stories work.

---

## Phase 6: User Story 4 - Emails and reminders until people confirm (Priority: P2)

**Goal**: People who have not confirmed are reminded on schedule, and owners can nudge them.

**Independent Test**: Start a request, move time through each reminder point and check who receives what as some people confirm.

### Tests for User Story 4 ⚠️

- [X] T077 [P] [US4] Write `server/queues/tasks/AcknowledgementSweepTask.test.ts` with fake time: each reminder point, repeated runs, a near due date, a changed due date, time zones and daylight saving, daily cron only, pausing and resuming without a burst, confirming while a reminder is queued, and closing after 30 days
- [X] T078 [P] [US4] Add `nudge` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: `sent` and `skipped` counts, a second nudge the same day, a nudge after a reminder, and readers refused

### Implementation for User Story 4

- [X] T079 [US4] Implement the hourly `server/queues/tasks/AcknowledgementSweepTask.ts`: close expired requests, send missing first emails, and schedule reminders only on their own date, not before 09:00 in the round's time zone. Skip teams with the feature off (R8) (depends on T038, T064)
- [X] T080 [US4] Add `nudge` with its rate limit and audit event in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, sending through `server/queues/tasks/AcknowledgementEmailsTask.ts` (depends on T064)
- [X] T081 [US4] Add **Nudge** to `app/scenes/Document/components/Acknowledgements/Report.tsx` and tell the owner how many were sent and skipped (depends on T080)
- [X] T082 [US4] Create the `RequestAcknowledgement` in-app notification with the first email in `server/queues/tasks/AcknowledgementEmailsTask.ts`, respecting the person's settings (FR-039), and present it in `server/presenters/notification.ts`. Do not add an email for it in `EmailsProcessor`
- [X] T083 [US4] Show both new notification types in `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx`. The settings text says that request emails are always sent (depends on T082)

**Checkpoint**: Link and reminder tests pass.

---

## Phase 7: User Story 6 - Handle policy changes and manage a request (Priority: P2)

**Goal**: Owners can change, repeat, close and withdraw a request without losing evidence.

**Independent Test**: Collect confirmations, edit the document, ask again, and compare current and earlier rounds.

### Tests for User Story 6 ⚠️

- [X] T084 [P] [US6] Write `server/commands/acknowledgementRequestUpdater.test.ts`: due date and time zone, message, removing people with and without confirmations in any round, several reasons for inclusion, and changed reminder dates
- [X] T085 [P] [US6] Write `server/commands/acknowledgementRoundStarter.test.ts`: everyone outstanding again, earlier rounds unchanged, people removed earlier not asked, an old page or link refused, and two simultaneous calls
- [X] T086 [P] [US6] Add `update`, `ask_again`, `close` and `withdraw` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`, with every role, a paused request, withdrawing a closed request and `includeWithdrawn`

### Implementation for User Story 6

- [X] T087 [US6] Extend `server/commands/acknowledgementAudienceSyncer.ts` to apply the difference between selection and members repeatedly without side effects: add, remove or set `removedAt`, replace `viaGroupIds`, leave suspended and deleted people in place, and enforce the limit for later joiners (R7). Test in `server/commands/acknowledgementAudienceSyncer.test.ts`
- [X] T088 [US6] Implement `server/commands/acknowledgementRequestUpdater.ts`, locking the request with `NO_KEY_UPDATE`, setting `audienceSetById` only when the audience changes, and scheduling first emails for new people (depends on T087)
- [X] T089 [US6] Extend `server/commands/acknowledgementRoundStarter.ts` to end the current round and start the next from the present audience, refresh the title snapshot and schedule first emails (FR-035) (depends on T038, T087)
- [X] T090 [US6] Add owner closing and withdrawal, with a snapshot of who withdrew, to `server/commands/acknowledgementRequestCloser.ts`, and cover both in `server/commands/acknowledgementRequestCloser.test.ts` (FR-051)
- [X] T091 [US6] Add `update`, `ask_again`, `close` and `withdraw` with schemas, limits and audit events in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts` in the same folder (depends on T088, T089, T090)
- [X] T092 [US6] Add edit, ask again, close and withdraw dialogs in `app/scenes/Document/components/Acknowledgements/ManageDialogs.tsx`, reusing the fields of `RequestDialog.tsx` (depends on T091)
- [X] T093 [US6] Show collapsed **Earlier rounds** and an option to show withdrawn requests in `app/scenes/Document/components/Acknowledgements/Report.tsx`, and connect the dialogs (depends on T092)
- [X] T094 [US6] Sync the audience of every open request in `server/queues/tasks/AcknowledgementSweepTask.ts` to repair lost events, and test it in `AcknowledgementSweepTask.test.ts` in the same folder (depends on T079, T087)

**Checkpoint**: Quickstart scenario 6 works, except removal of granted access.

---

## Phase 8: User Story 7 - Audience members can open what they are asked to read (Priority: P2)

**Goal**: People are given view access to covered documents only when the responsible owner may share them.

**Independent Test**: Start the same request as an editor who may share the document and as one who may not, with an audience member who has no access.

### Tests for User Story 7 ⚠️

- [X] T095 [P] [US7] Write `server/commands/acknowledgementAccessGranter.test.ts`: authority per document and lost later, existing access never reduced, grants revoked in the sharing panel, access shared by two requests, and removal on withdrawal and leaving but not on closing
- [X] T096 [P] [US7] Extend `server/models/UserMembership.test.ts`, `server/queues/processors/DocumentMovedProcessor.test.ts` and `server/queues/processors/JSONImportsProcessor.test.ts`: a grant never reaches a nested document after publishing a child, moving, importing or changing its permission (SC-006)
- [X] T097 [P] [US7] Extend `server/queues/processors/AcknowledgementsProcessor.test.ts`: every event in R7, a deleted group, a reactivated person, a deleted user not treated as leaving a group, and joiners beyond the limit

### Implementation for User Story 7

- [X] T098 [US7] Exclude flagged grants in `createSourcedMemberships`, `copy` and `findRootMembershipsForDocument` in `server/models/UserMembership.ts`, and in `server/queues/processors/DocumentMovedProcessor.ts` (R4)
- [X] T099 [US7] Clear the flag and cascade as a normal share in `documents.add_user` in `server/routes/api/documents/documents.ts` and `grantOwnerAccess` in `server/models/Document.ts`. Mark the grant revoked in `documents.remove_user`. Test in `server/routes/api/documents/documents.test.ts` (depends on T098)
- [X] T100 [US7] Implement `server/commands/acknowledgementAccessGranter.ts` to grant and remove access, checking the authority when each grant is written and destroying memberships one by one with context (R4) (depends on T098)
- [X] T101 [US7] Create `server/queues/tasks/AcknowledgementAccessTask.ts` to grant in repeatable batches and then schedule first emails for people who can now open the document. Test in `AcknowledgementAccessTask.test.ts` in the same folder. Use it in place of direct email scheduling in `acknowledgementRequestCreator.ts`, `acknowledgementRequestUpdater.ts` and `acknowledgementRoundStarter.ts` in `server/commands/` (depends on T100)
- [X] T102 [US7] Remove grants on withdrawal in `server/commands/acknowledgementRequestCloser.ts` and on leaving the audience in `server/commands/acknowledgementAudienceSyncer.ts` (FR-014) (depends on T100)
- [X] T103 [US7] Create `server/queues/tasks/AcknowledgementAudienceSyncTask.ts` and schedule it from `server/queues/processors/AcknowledgementsProcessor.ts` for the user and group events in R7 (depends on T087, T101, T102)
- [X] T104 [US7] Complete `willGainAccess`, `guestsGainingAccess` and `cannotInclude` in `preview`, leave out people who cannot be included when creating or updating, and return `needsAccessCount` and `audienceLimitReached`, in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `server/presenters/acknowledgementRequest.ts`, with route tests (FR-012, FR-013)
- [X] T105 [US7] Show access gains, guests and people who cannot be included before sending in `RequestDialog.tsx` and `ManageDialogs.tsx`, and notices for "Needs access" and the audience limit in `Report.tsx`, all in `app/scenes/Document/components/Acknowledgements/` (depends on T104)

**Checkpoint**: No nested access, and removals work. The rollout may go beyond design partners from here.

---

## Phase 9: User Story 5 - Record an in-person briefing (Priority: P2)

**Goal**: Group managers record who attended a briefing, by picker or sign-in sheet.

**Independent Test**: As manager of one of two audience groups, record two members of your group, then try someone from the other group by picker and by sheet.

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Write `server/commands/acknowledgementInPersonRecorder.test.ts`: group limits including Everyone and an admin who manages no group, self, date limits in the round's time zone, duplicates, and an already confirmed person giving an identical result
- [X] T107 [P] [US5] Add `list_recordable`, `create_in_person` and `import_in_person` cases to `server/routes/api/acknowledgements/acknowledgements.test.ts`: no status returned, one shared reason for unknown and out-of-group emails, oversized or unreadable sheets and missing `email` column recording nothing, and the temporary file removed

### Implementation for User Story 5

- [X] T108 [US5] Implement `server/commands/acknowledgementInPersonRecorder.ts` using `GroupUser.permission` directly rather than `isGroupAdmin` (R12), capturing the current version and writing through `acknowledgementCreator`, per data-model.md → `acknowledgements.recordedById`, `acknowledgements.recordedByName` and `acknowledgements.briefedOn`
- [X] T109 [US5] Add `list_recordable`, `create_in_person` and `import_in_person` in `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts` in the same folder, parsing the sheet with `multipart` and `@fast-csv/parse` and enforcing size and row limits while reading (R12) (depends on T108)
- [X] T110 [P] [US5] Create `server/emails/templates/AcknowledgementRecordedEmail.tsx` per contracts/email-page.md, rechecking the recipient in `beforeSend`, with `AcknowledgementRecordedEmail.test.ts` beside it
- [X] T111 [US5] On `acknowledgements.create_in_person`, create the in-app notification and send the email in `server/queues/processors/NotificationsProcessor.ts`, with a test in `NotificationsProcessor.test.ts` (FR-032) (depends on T110, T108)
- [X] T112 [US5] Build `app/scenes/Document/components/Acknowledgements/RecordInPersonDialog.tsx` with picker, briefing date, sheet upload and skipped rows. Open it from the document menu for managers and from `Banner.tsx`, never showing who has confirmed (depends on T109)

**Checkpoint**: In-person boundary tests pass, and the report shows "In person — recorded by [manager]" with IP address and browser labeled as the recorder's.

---

## Phase 10: User Story 8 - Acknowledge a policy pack (Priority: P3)

**Goal**: One request covers a document and its nested documents.

**Independent Test**: Start a pack with three documents, confirm one in the app and the rest from the email, and check overall and per-document status.

### Tests for User Story 8 ⚠️

- [X] T113 [P] [US8] Extend `server/commands/acknowledgementRoundStarter.test.ts` and `server/models/helpers/AcknowledgementHelper.test.ts`: published documents at any depth, documents the starter cannot open left out, later children not covered until the next round, and a covered document becoming unavailable
- [X] T114 [P] [US8] Extend `server/routes/acknowledge.test.ts`: every outstanding document shown, one press confirming all of them, a mix of current and unknown versions recording nothing, and one document requiring sign-in

### Implementation for User Story 8

- [X] T115 [US8] Fix the covered documents at the start of each round in collection order, and capture a version of each, in `server/commands/acknowledgementRoundStarter.ts` (FR-036)
- [X] T116 [US8] Accept `includeChildDocuments` in `create` and `preview` and return `coveredDocuments` and `leftOutDocuments` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, with tests including access per covered document (depends on T115)
- [X] T117 [US8] Show and confirm every outstanding document in one transaction in `server/routes/acknowledge.tsx`, and name the number of documents in `server/emails/templates/AcknowledgementRequestedEmail.tsx` (depends on T115)
- [X] T118 [US8] Add the pack option and counts to `RequestDialog.tsx`, "3 of 13 documents confirmed" with a link to the next one to `Banner.tsx`, and status per document to `Report.tsx`, in `app/scenes/Document/components/Acknowledgements/` (depends on T116)

**Checkpoint**: Quickstart scenario 8 works.

---

## Phase 11: User Story 9 - Workspace control (Priority: P3)

**Goal**: Admins see every request and can turn the feature off.

**Independent Test**: Turn the feature off with an open request and check banners, emails, links and existing reports.

### Tests for User Story 9 ⚠️

- [X] T119 [P] [US9] Add cases with the feature off and the plan lost to `acknowledgementRequests.test.ts` and `acknowledgements.test.ts` in their folders under `server/routes/api/`: every write except `export_evidence` refused, empty `list_pending`, no `me` prompt, and reports still readable
- [X] T120 [P] [US9] Test in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` that the workspace list is admin only and includes closed, withdrawn, archived and permanently deleted cases, and in `server/routes/api/teams/teams.test.ts` that only admins change the setting

### Implementation for User Story 9

- [X] T121 [US9] Accept the preference in `server/routes/api/teams/schema.ts` and add the switch to `app/scenes/Settings/Security.tsx`, hidden when the plan lacks the feature
- [X] T122 [US9] Hide the banner, sidebar link, request action and To confirm entries as soon as the setting changes, in `Banner.tsx` under `app/scenes/Document/components/Acknowledgements/`, `app/components/Sidebar/App.tsx`, `app/scenes/ToConfirm.tsx` and `app/actions/definitions/documents.tsx`, while keeping the report reachable (depends on T121)
- [X] T123 [US9] Build `app/scenes/Settings/Acknowledgements.tsx`, admin only, with state filters, and open the shared `Report.tsx` for archived and deleted documents. Register it in `app/hooks/useSettingsConfig.ts` (R14)

**Checkpoint**: Quickstart scenarios 3 and 9 work in the interface.

---

## Phase 12: Integrations, Polish & Cross-Cutting Concerns

**Purpose**: Channels that serve every story, then full validation

- [X] T124 [P] Implement the three tools in `server/mcp/tools/acknowledgements.ts` per contracts/api.md, register them in `server/mcp/index.ts`, and test them in `server/mcp/tools/acknowledgements.test.ts`, including invalid `versionId` input recording nothing (FR-056)
- [X] T125 [P] Replace the ignored cases in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` with the payloads in contracts/events-and-export.md, and add the events to `plugins/webhooks/client/components/WebhookSubscriptionForm.tsx`. In `DeliverWebhookTask.test.ts` check for no person, a null actor and no delivery for personal collections
- [X] T126 [P] Test in `server/routes/api/events/events.test.ts` that acknowledgement events are visible only through the audit log to admins, and that none contains a link, token, typed name or browser (FR-055)
- [X] T127 [P] Add `Metrics.increment` counters for starts, confirmations by method, reminders and exports, without user or document ids, in `server/commands/acknowledgementRequestCreator.ts`, `server/commands/acknowledgementCreator.ts`, `server/queues/tasks/AcknowledgementEmailsTask.ts` and `server/queues/tasks/ExportEvidenceTask.ts` (R16, FR-058)
- [X] T128 Write the privacy matrix in `server/routes/api/acknowledgements/acknowledgements.privacy.test.ts`: every channel in R9 for reader, viewer, guest, group manager, owner and admin (SC-005) (depends on T124, T125, T126)
- [X] T129 [P] Check the banner, dialogs, report and To confirm for keyboard use, labels, focus and narrow screens in `app/scenes/Document/components/Acknowledgements/` and `app/scenes/ToConfirm.tsx`, and the email page against the accessibility list in contracts/email-page.md in `server/routes/acknowledge.tsx`
- [X] T130 Run the load check in `specs/001-policy-acknowledgements/quickstart.md` with 10,000 people, review query plans for the member, status and progress queries, and fix any missed target (SC-008, SC-009, SC-010)
- [X] T131 Run the automated checks in `specs/001-policy-acknowledgements/quickstart.md`, including undoing and reapplying every new migration, `yarn tsc`, `yarn lint` and `yarn format:check`
- [X] T132 Run scenarios 1–9 in `specs/001-policy-acknowledgements/quickstart.md` with the `verify-outline` skill. Report which email steps were covered only by automated tests (depends on T131)

---

## Dependencies & Execution Order

### Phases

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─► US4 ─► US6 ─► US7 ─► US5
                              ├─► US3
                              ├─► US8 (its email part needs US2, its access part needs US7)
                              └─► US9 (its email and export checks need US2, US3 and US4)
All stories ─► Phase 12
```

### Stories

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Uses its requests and `acknowledgementCreator` |
| US3 (P1) | US1 | Exports its confirmations. Does not need US2 |
| US4 (P2) | US2 | Reminders use the email and link |
| US6 (P2) | US1, and US4 for T094 | New rounds and new people also use the first email from US2 |
| US7 (P2) | US6 | Uses the audience sync and withdrawal |
| US5 (P2) | US1 | Placed after US7 to follow plan.md. It can start earlier, using the notification display from US4 (T083) |
| US8 (P3) | US1, US2, US7 | See diagram |
| US9 (P3) | US1, US3 | The gate itself is in Foundational |

### Within a story

Tests, then commands and helpers, then routes and tasks, then interface. Several tasks extend the same file, such as `acknowledgementRequests.ts`, `Report.tsx` and `RequestDialog.tsx`. Do those in order.

### Release limits

- Set `ACKNOWLEDGEMENTS_ROLLOUT` to 0 in hosted deployments, with design partners listed, until US7 is complete.
- plan.md lists legal review of retention as required before general availability. It is not a coding task.

## Parallel Opportunities

- **Setup**: T001–T006 together
- **Foundational**: the ten models T012–T021 together after T008. Then T026 alongside T025, and T030 alongside T031 after T029
- **After US1**: US2 and US3 by different people
- **Final phase**: T124, T125, T126 and T127 together

### Parallel examples per story

| Story | Can run together |
|---|---|
| US1 | Tests T032, T033, T034, T035. Then T041, T044 and T047 |
| US2 | Tests T055, T056, T057. Then T058 and T062 |
| US3 | Tests T066, T067, T068. Then T069, T070 and T075 |
| US4 | Tests T077, T078. Then T079 and T080 |
| US6 | Tests T084, T085, T086. Then T087 and T090 |
| US7 | Tests T095, T096, T097. Then T099 and T100 after T098 |
| US5 | Tests T106, T107. Then T108 and T110 |
| US8 | Tests T113, T114. Then T116 and T117 after T115 |
| US9 | Tests T119, T120. Then T121 and T123 |

```bash
# Example: start User Story 1 with its four test files
Task: "Write server/commands/acknowledgementRequestCreator.test.ts"
Task: "Write server/commands/acknowledgementCreator.test.ts"
Task: "Write server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts"
Task: "Write server/routes/api/acknowledgements/acknowledgements.test.ts"
```

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational.
2. Complete US1 (T032–T054).
3. **Stop and validate** with quickstart scenario 1, for people who already have access.

US1 is enough to demonstrate the feature. The first release worth giving a design partner is all three P1 stories, because frontline staff need the email and auditors need the export.

### Incremental delivery

1. US1 → request, confirm and report in the app
2. US2 and US3 → email confirmation and evidence: first design partner release
3. US4, US6 and US7 → reminders, full policy cycle and access: wider rollout possible
4. US5 → in-person briefings
5. US8 and US9 → packs and workspace control
6. Phase 12 → integrations, privacy matrix and load check: ready for the 1.15 release decision

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate a story.
- The privacy matrix comes last because it needs every channel, but each story tests its own roles as it adds a channel.
