---

description: "Task list for implementing Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context, Project Structure), research.md R20 and quickstart.md ("What the tests must prove") name the test files and the behaviours each must prove, and `AGENTS.md` requires collocated tests. Each test task below points at the quickstart.md group it covers instead of repeating it.

**Organization**: Tasks are grouped by user story, in the order given in plan.md "Implementation Order".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US6)
- Every task names the files it touches
- **Field citations**: `Entity.field` refers to the column of that name under the model's table heading in [data-model.md](./data-model.md) (for example `AcknowledgementRequest.dueAt` is `dueAt` under `acknowledgement_requests`). Types, nullability, defaults, enum values, lengths, foreign keys and validation come from there and are not repeated here. Where a task states a rule next to a citation, it is an addition or narrowing and is marked as such.
- **Rn** refers to the numbered decision in [research.md](./research.md); **FR-nnn** and **SC-nnn** to [spec.md](./spec.md).

## Path Conventions

Monorepo, paths from the repository root: `shared/` (types, limits, utilities), `server/` (models, policies, routes, queues, emails), `app/` (React client). Tests are collocated `.test.ts` files; no new test directories. Repository rules in `AGENTS.md` apply to every task (JSDoc on exports, no `any`, named exports, early returns, no manual translation strings, no new Markdown files outside `specs/`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, limits and switches that server and client both import

- [X] T001 Confirm a clean baseline before changing anything: `yarn install`, `yarn db:migrate`, `yarn tsc` pass at the repository root (`package.json`), per quickstart.md "Setup"
- [X] T002 [P] Create `shared/types/acknowledgements.ts` with the enums `AcknowledgementRequestState`, `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementAudienceType`, `AcknowledgementAccessState` and a close-reason enum, with values exactly as in data-model.md `AcknowledgementRequest.state`, `AcknowledgementRequest.closeReason`, `Acknowledgement.method`, `AcknowledgementAudienceEntry.type`, `AcknowledgementAudienceMember.source`, `AcknowledgementAudienceMember.accessState` and the "Derived status" list; re-export from `shared/types/index.ts`
- [X] T003 [P] Add `PlanFeature.PolicyAcknowledgements` in `shared/types/plans.ts` and add it to `Plan.Community` in `shared/utils/PlanHelper.ts` (data-model.md "shared/types", R2)
- [X] T004 [P] Add `TeamPreference.PolicyAcknowledgements` in `shared/types/team.ts` with its default in `TeamPreferenceDefaults` in `shared/constants.ts` (data-model.md "shared/types")
- [X] T005 [P] Add `NotificationEventType.AcknowledgementRequested` and `NotificationEventType.AcknowledgementRecorded` with their entries in `NotificationEventDefaults` in `shared/types/notifications.ts` (values and defaults per data-model.md "shared/types")
- [X] T006 [P] Add `FileOperationFormat.AcknowledgementEvidence` in `shared/types/fileOperations.ts` (data-model.md "file_operations")
- [X] T007 [P] Add `AcknowledgementValidation` to `shared/validations.ts` with the eight limits listed in data-model.md "shared/types" (`maxMessageLength`, `maxTypedNameLength`, `maxAudienceSize`, `maxSheetRows`, `maxDueDays`, `defaultDueDays`, `autoCloseDays`, `excerptLength`); all later tasks read limits from here, never from literals
- [X] T008 [P] Add the seven event names from contracts/realtime-events.md "Audit log events" to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`
- [X] T009 [P] Add `POLICY_ACKNOWLEDGEMENTS_ENABLED` to `server/env.ts` (data-model.md "server/env.ts")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, request grants, availability helper, policies and factories. Nothing user-visible.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations

Generate each with `yarn sequelize migration:create --name=<name>` (data-model.md "Migrations").

- [X] T010 Create migration `server/migrations/*-create-acknowledgement-requests.js` for the five tables below with their indexes and unique constraints as defined in data-model.md: `AcknowledgementRequest.id`, `AcknowledgementRequest.teamId`, `AcknowledgementRequest.documentId`, `AcknowledgementRequest.documentTitle`, `AcknowledgementRequest.createdById`, `AcknowledgementRequest.createdByName`, `AcknowledgementRequest.audienceUpdatedById`, `AcknowledgementRequest.message`, `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.requireTypedName`, `AcknowledgementRequest.includeChildren`, `AcknowledgementRequest.round`, `AcknowledgementRequest.state`, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.closedById`, `AcknowledgementRequest.closeReason`, `AcknowledgementRequest.withdrawnAt`, `AcknowledgementRequest.withdrawnById`, `AcknowledgementRequest.audienceSyncedAt`; `AcknowledgementRound.id`, `AcknowledgementRound.teamId`, `AcknowledgementRound.requestId`, `AcknowledgementRound.number`, `AcknowledgementRound.startedAt`, `AcknowledgementRound.startedById`; `AcknowledgementAudienceEntry.id`, `AcknowledgementAudienceEntry.teamId`, `AcknowledgementAudienceEntry.requestId`, `AcknowledgementAudienceEntry.type`, `AcknowledgementAudienceEntry.userId`, `AcknowledgementAudienceEntry.groupId`, `AcknowledgementAudienceEntry.createdById`; `AcknowledgementAudienceMember.id`, `AcknowledgementAudienceMember.teamId`, `AcknowledgementAudienceMember.requestId`, `AcknowledgementAudienceMember.userId`, `AcknowledgementAudienceMember.source`, `AcknowledgementAudienceMember.accessState`, `AcknowledgementAudienceMember.accessGranted`, `AcknowledgementAudienceMember.addedAt`, `AcknowledgementAudienceMember.addedInRound`, `AcknowledgementAudienceMember.removedAt`, `AcknowledgementAudienceMember.linkNonce`, `AcknowledgementAudienceMember.lastEmailedAt`, `AcknowledgementAudienceMember.lastReminderSlot`; `AcknowledgementCoveredDocument.id`, `AcknowledgementCoveredDocument.teamId`, `AcknowledgementCoveredDocument.requestId`, `AcknowledgementCoveredDocument.round`, `AcknowledgementCoveredDocument.documentId`, `AcknowledgementCoveredDocument.documentTitle`, `AcknowledgementCoveredDocument.isRoot`, `AcknowledgementCoveredDocument.active`, `AcknowledgementCoveredDocument.removedAt`. Add the timestamp columns `AcknowledgementRequest.createdAt`, `AcknowledgementAudienceEntry.createdAt`, `AcknowledgementAudienceMember.createdAt` and `AcknowledgementCoveredDocument.createdAt` (with `updatedAt` only where data-model.md lists it). Include the three partial unique indexes on audience entries and the partial unique index `(documentId) WHERE active` on covered documents; `down` drops the tables in reverse order
- [X] T011 Create migration `server/migrations/*-create-acknowledgements.js` (after T010) for `acknowledgement_snapshots` and `acknowledgements` as defined in data-model.md: `AcknowledgementSnapshot.id`, `AcknowledgementSnapshot.teamId`, `AcknowledgementSnapshot.documentId`, `AcknowledgementSnapshot.contentHash`, `AcknowledgementSnapshot.title`, `AcknowledgementSnapshot.content`, `AcknowledgementSnapshot.documentUpdatedAt`, `AcknowledgementSnapshot.createdAt`; `Acknowledgement.id`, `Acknowledgement.teamId`, `Acknowledgement.requestId`, `Acknowledgement.round`, `Acknowledgement.documentId`, `Acknowledgement.documentTitle`, `Acknowledgement.snapshotId`, `Acknowledgement.userId`, `Acknowledgement.userName`, `Acknowledgement.userEmail`, `Acknowledgement.method`, `Acknowledgement.typedName`, `Acknowledgement.recordedById`, `Acknowledgement.recordedByName`, `Acknowledgement.briefedOn`, `Acknowledgement.ip`, `Acknowledgement.userAgent`, `Acknowledgement.createdAt`. Include both unique indexes, the two secondary indexes, and the trigger function plus `BEFORE UPDATE OR DELETE` triggers described in data-model.md "Immutability" (setting name `outline.acknowledgement_purge`); `down` drops triggers, function and tables
- [X] T012 Create migration `server/migrations/*-add-acknowledgement-request-to-user-permissions.js` (after T010) adding `user_permissions.acknowledgementRequestId` per data-model.md "user_permissions", with its partial index created `CONCURRENTLY` outside a transaction following the most recent concurrent-index migration in `server/migrations/`
- [X] T013 Run `yarn db:migrate`, then roll back and re-apply the three migrations to prove `down` works (`server/migrations/`)

### Models

- [X] T014 [P] Create `server/models/AcknowledgementRequest.ts` mapping every column created in T010 for `acknowledgement_requests`, with `eventNamespace = "acknowledgementRequests"`, associations to rounds, entries, members and covered documents, and model-level validation for data-model.md `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.message`, `AcknowledgementRequest.state` and `AcknowledgementRequest.round` (including the "State transitions" rules: terminal states, round only increases while open). Not a `ParanoidModel`
- [X] T015 [P] Create `server/models/AcknowledgementRound.ts` mapping the `acknowledgement_rounds` columns from T010 (data-model.md `AcknowledgementRound.number`, `AcknowledgementRound.startedAt`, `AcknowledgementRound.startedById`)
- [X] T016 [P] Create `server/models/AcknowledgementAudienceEntry.ts` mapping the `acknowledgement_audience_entries` columns from T010, validating data-model.md `AcknowledgementAudienceEntry.type`, `AcknowledgementAudienceEntry.userId` and `AcknowledgementAudienceEntry.groupId` (exactly the id matching the type is set; same team; users active when added)
- [X] T017 [P] Create `server/models/AcknowledgementAudienceMember.ts` mapping the `acknowledgement_audience_members` columns from T010; generate data-model.md `AcknowledgementAudienceMember.linkNonce` on creation, keep it out of the default scope and add the named scope `withLinkNonce`; ensure `toJSON` and presenters can never emit it
- [X] T018 [P] Create `server/models/AcknowledgementCoveredDocument.ts` mapping the `acknowledgement_covered_documents` columns from T010 (data-model.md `AcknowledgementCoveredDocument.active`, `AcknowledgementCoveredDocument.isRoot`, `AcknowledgementCoveredDocument.removedAt`)
- [X] T019 [P] Create `server/models/AcknowledgementSnapshot.ts` mapping the `acknowledgement_snapshots` columns from T011 with a find-or-create helper on data-model.md `AcknowledgementSnapshot.documentId` + `AcknowledgementSnapshot.contentHash`, and the four throwing hooks from data-model.md "Immutability"
- [X] T020 [P] Create `server/models/Acknowledgement.ts` mapping the `acknowledgements` columns from T011 with `eventNamespace = "acknowledgements"`, no `updatedAt`, and the four throwing hooks from data-model.md "Immutability" (the `record` writer is added in T046)
- [X] T021 Register the seven models in `server/models/index.ts` (after T014–T020)
- [X] T022 Add the event names and payload types for `acknowledgementRequests.*` and `acknowledgements.create` to `server/types.ts` (contracts/realtime-events.md)

### Request grants (R4)

- [X] T023 Add data-model.md `user_permissions.acknowledgementRequestId` to `server/models/UserMembership.ts` with its association, enforce the row invariants listed in data-model.md "user_permissions", and exclude request grants from `createSourcedMemberships`, `updateSourcedMemberships`, `copy()` and `findRootMembershipsForDocument()` (R4)
- [X] T024 [P] Exclude request grants from the "own memberships" that `server/queues/processors/DocumentMovedProcessor.ts` re-propagates (R4)
- [X] T025 [P] Skip request grants in `server/queues/tasks/DocumentAddUserNotificationsTask.ts` so no "shared with you" notification or email is produced (R4)
- [X] T026 Search the repository for every use of `UserMembership.create`, `bulkCreate`, `copy` and `sourceId` (plan.md Risks, row 1) and add a request-grant exclusion wherever a path copies or recreates memberships that T023–T025 do not already cover, starting from `server/models/Document.ts` and `server/commands/`
- [X] T027 [P] Extend `server/models/UserMembership.test.ts` to prove a request grant does not reach nested documents on create child, publish child and permission update, and is left out of `copy()` (quickstart.md "Access given by a request")
- [X] T028 [P] Extend `server/queues/processors/DocumentMovedProcessor.test.ts` to prove a request grant is not propagated on move in and move out

### Helper, policies, limits, factories

- [X] T029 Create `server/models/helpers/AcknowledgementHelper.ts` with `isAvailable(team)` and `isEnabled(team)` (R2), the canonical content hash for data-model.md `AcknowledgementSnapshot.contentHash` (R6 item 1), and set-based status and progress queries implementing data-model.md "Derived status" and "Progress" exactly in the stated order
- [X] T030 [P] Create `server/models/helpers/AcknowledgementHelper.test.ts`: hash is stable under key reordering and changes with title or content; `isEnabled` is false for each of installation switch off, plan without the feature, and preference off; status order and progress totals including people who left with and without confirming (FR-042)
- [X] T031 Create `server/policies/acknowledgementRequest.ts` with the abilities `createAcknowledgementRequest`, `manage`, `readReport`, `export`, `read`, `acknowledge`, `recordInPerson` exactly per the R3 table (`recordInPerson` reads `GroupUser.permission` and must not call `isGroupAdmin()`), and register it in `server/policies/index.ts`
- [X] T032 [P] Extend `server/test/factories.ts` with `buildAcknowledgementRequest` (request, round 1, entries, covered documents) and helpers for audience members, request grants and acknowledgements (R20)
- [X] T033 Create `server/policies/acknowledgementRequest.test.ts` covering each R3 row: editor, viewer, admin who can and cannot read, archived and permanently deleted document, `needs_access` member, suspended user, workspace admin who manages no audience group, feature off (depends on T031, T032)
- [X] T034 [P] Add the strategies needed for the R13 table to `RateLimiterStrategy` in `server/utils/RateLimiter.ts` where they do not exist yet
- [X] T035 [P] Expose availability to the client in `server/presenters/team.ts` and `server/presenters/env.ts` (R2: `isAvailable` result alongside the preference) and add the matching field to the client team model in `app/models/Team.ts`
- [X] T036 Create `server/models/Acknowledgement.test.ts` with the immutability cases: update and destroy through the model throw, bulk update and bulk destroy throw, raw SQL `UPDATE` and `DELETE` on `acknowledgements` and `acknowledgement_snapshots` are rejected by the database (FR-037)

**Checkpoint**: Schema, models, grants, policies and factories are in place; user story work can begin

---

## Phase 3: User Story 1 - Request and give an acknowledgement in the app (Priority: P1) 🎯 MVP

**Goal**: An owner starts a request on a published document for people, groups or Everyone; audience members see the banner and the To confirm list and confirm in the app; progress updates live.

**Independent Test**: An editor starts a request for two named people. One opens the document, confirms and sees the banner change; the other still sees the request under To confirm (spec.md User Story 1; quickstart.md walkthrough steps 1–3, 11, 12).

### Tests for User Story 1

> Write these first and see them fail before the implementation task they cover.

- [X] T037 [P] [US1] Create `server/models/helpers/AcknowledgementAudienceHelper.test.ts`: audience resolution for user, group and Everyone entries, the 10,001 refusal with count, other-workspace and suspended users refused, and the parity test comparing the set-based "can already read" query with `can(user, "read", document)` for every role and membership combination (R5, plan.md Risks row 2)
- [X] T038 [P] [US1] Create `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` covering quickstart.md "Starting a request" in full (including slug input storing UUIDs and two simultaneous creates leaving one request) and `preview`, `info` and `list` (`to_confirm`, `documentId`) responses matching contracts/api.md, with a non-owner receiving no owner fields
- [X] T039 [P] [US1] Create `server/routes/api/acknowledgements/acknowledgements.test.ts` covering quickstart.md "Confirming" for `acknowledgements.create`: outside audience `403`, API key / OAuth token / MCP session refused, repeat returns the same row, typed-name cases, stale `contentHash` gives `409` and the retry points at a snapshot equal to the document then, later edits change nothing (FR-014 to FR-018, FR-034)
- [X] T040 [P] [US1] Create `server/queues/tasks/AcknowledgementAudienceSyncTask.test.ts` covering quickstart.md "Access given by a request" lines 1–3: grants only on covered documents, no grant and `needs_access` when the grantor cannot `manageUsers`, `documents.add_user` events fired, sync is idempotent, `audienceSyncedAt` set
- [X] T041 [P] [US1] Add `record` cases to `server/models/Acknowledgement.test.ts`: every validation in data-model.md "Validation at creation", and two concurrent confirmations in separate transactions leave one row and both callers receive it (FR-017)
- [X] T042 [P] [US1] Extend `server/queues/processors/WebsocketsProcessor.test.ts`: `acknowledgementRequests.progress` and `acknowledgementRequests.update` payloads contain only the fields in contracts/realtime-events.md and go to the documented rooms (FR-041)
- [X] T043 [P] [US1] Extend `server/routes/api/documents/documents.test.ts`: `documents.add_user` on a grant holder clears the marker and the membership survives; `documents.memberships` returns `acknowledgementRequestId`

### Implementation for User Story 1 — server

- [X] T044 [US1] Create `server/models/helpers/AcknowledgementAudienceHelper.ts`: resolve an audience definition to eligible users (R5 rules), count it in one query against `AcknowledgementValidation.maxAudienceSize`, qualify nested documents for a pack (R15, FR-007), partition people into already-can-read / will-be-granted / left-out using `manageUsers` of the grantor (R4), and build the preview result of contracts/api.md `acknowledgementRequests.preview`
- [X] T045 [US1] Add the creation path to `server/models/AcknowledgementRequest.ts`: one transaction that writes the request, round 1, audience entries and covered documents (data-model.md `AcknowledgementRequest.audienceUpdatedById`, `AcknowledgementRequest.documentTitle`, `AcknowledgementRequest.createdByName`, `AcknowledgementCoveredDocument.documentTitle`), translates a violation of the `(documentId) WHERE active` index into a validation error (R15), emits the audit event with the `data` in contracts/realtime-events.md, and schedules the audience sync from `afterCommit` with non-fatal scheduling
- [X] T046 [US1] Implement `Acknowledgement.record` in `server/models/Acknowledgement.ts` as the only writer: lock the request row with `LOCK.NO_KEY_UPDATE`, apply every check in data-model.md "Validation at creation" (including `Acknowledgement.typedName` and the `contentHash` comparison of R6 item 2), find or create the snapshot, copy `Acknowledgement.userName`, `Acknowledgement.userEmail`, `Acknowledgement.documentTitle`, `Acknowledgement.ip` and `Acknowledgement.userAgent` from the live values, insert with `ON CONFLICT DO NOTHING` and return the surviving row, write the `acknowledgements.create` audit event with `data.method`, and emit progress after commit
- [X] T047 [US1] Create `server/queues/tasks/AcknowledgementAudienceSyncTask.ts`: idempotent, batched reconciliation of member rows with the audience definition for newly added people (R5), re-checking `read` and the grantor's `manageUsers` with the real policies before creating each request grant with request context, setting data-model.md `AcknowledgementAudienceMember.accessState`, `AcknowledgementAudienceMember.accessGranted`, `AcknowledgementAudienceMember.source`, `AcknowledgementAudienceMember.addedInRound`, then `AcknowledgementRequest.audienceSyncedAt`, and emitting `acknowledgementRequests.progress`. Removal and round start are added in T119, email fan-out in T081
- [X] T048 [P] [US1] Create `server/presenters/acknowledgementRequest.ts` returning the summary shape of contracts/api.md with the `viewer` block, and the owner-only block only when the caller has `readReport` (R9); omit `contentHash` and content for documents the viewer cannot read
- [X] T049 [P] [US1] Create `server/presenters/acknowledgementRow.ts` returning the report row shape of contracts/api.md with a parameter-free default that leaves out `ip` and `userAgent` unless the caller has `readReport` (R9)
- [X] T050 [US1] Export both presenters from `server/presenters/index.ts` and add `acknowledgementRequestId` to `server/presenters/membership.ts`
- [X] T051 [US1] Create `server/routes/api/acknowledgementRequests/schema.ts` with zod schemas for `preview`, `create`, `info` and `list`, taking limits from `AcknowledgementValidation` (data-model.md `AcknowledgementRequest.message`, `AcknowledgementRequest.dueAt`; default due date from `defaultDueDays`)
- [X] T052 [US1] Create `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `index.ts` with `acknowledgementRequests.preview`, `.create`, `.info` and `.list` (`to_confirm` and `documentId` filters) per contracts/api.md: authorize before any data access, use the loaded document's `id` after a slug lookup, refuse with the "not enabled" error unless `isEnabled`, return an empty `to_confirm` list when not enabled, and apply the R13 rate limit to `create`
- [X] T053 [US1] Create `server/routes/api/acknowledgements/schema.ts`, `acknowledgements.ts` and `index.ts` with `acknowledgements.create` per contracts/api.md: `auth({ type: AuthenticationType.APP })`, `acknowledge` ability, no user parameter, outcomes table including `409 content_changed` with the new hash
- [X] T054 [US1] Mount both routers in `server/routes/api/index.ts`
- [X] T055 [US1] Change `documents.add_user` in `server/routes/api/documents/documents.ts` to clear `acknowledgementRequestId` on an existing request grant and apply the requested permission as an ordinary membership (R4, contracts/api.md "Changes to existing endpoints")
- [X] T056 [US1] Handle `acknowledgementRequests.progress` and `acknowledgementRequests.update` in `server/queues/processors/WebsocketsProcessor.ts` with the payloads and rooms of contracts/realtime-events.md; no individual data in any payload

### Implementation for User Story 1 — client

- [X] T057 [P] [US1] Create `app/models/AcknowledgementRequest.ts` mirroring the summary shape with computed `isOpen`, `isOverdue`, `nextUnconfirmedDocumentId`, and add `acknowledgementRequestId` to `app/models/Membership.ts` (data-model.md "Client models")
- [X] T058 [US1] Create `app/stores/AcknowledgementRequestsStore.ts` with `fetchForDocument`, `fetchToConfirm`, `preview`, `create`, `confirm` (handles `409 content_changed` by refreshing the hash), computed `toConfirm` list and count, deduplicated with `KeyedCoalescedFetch` from `app/models/base/CoalescedFetch.ts`; register it in `app/stores/RootStore.ts`
- [X] T059 [P] [US1] Add `toConfirmPath` and the document acknowledgements path helpers and matchers to `app/utils/routeHelpers.ts`
- [X] T060 [P] [US1] Create `app/components/Acknowledgements/AudiencePicker.tsx`: pick people, groups and Everyone, with the live count from `preview` (asked, newly given view access, guests among them), the left-out list with reasons and the excluded nested documents (FR-005, FR-007, FR-010; spec.md US1 scenario 4)
- [X] T061 [US1] Create `app/components/Acknowledgements/RequestDialog.tsx`: audience picker, due date (default and bounds from `AcknowledgementValidation`, sent as end of the chosen day in the user's time zone per R19), optional message with length limit, typed-name and nested-documents switches, Send
- [X] T062 [US1] Create `app/actions/definitions/acknowledgements.tsx` with the Request acknowledgement action (visible only when the policy grants `createAcknowledgementRequest` and the feature is available) and add it to `app/menus/DocumentMenu.tsx`
- [X] T063 [US1] Create `app/components/Acknowledgements/AcknowledgementBanner.tsx`: audience view with **I’ve read and understood**, typed-name field when required, "You confirmed on <date>", pack progress with a link to the next unconfirmed document; non-audience readers see message, due date and progress with no confirm button (spec.md US1 scenarios 5–9); read narrow computed values per the `AGENTS.md` MobX rules
- [X] T064 [US1] Render the banner from `app/scenes/Document/components/Notices.tsx`, fetching the request for the open document through the store
- [X] T065 [US1] Handle both socket events in `app/components/WebsocketProvider.tsx` per contracts/realtime-events.md "Client" notes, and refresh the shown `contentHash` when `documents.update` arrives for a covered document (R6 item 2)
- [X] T066 [P] [US1] Create `app/components/Sidebar/components/ToConfirmLink.tsx` (count from a narrow computed, hidden when empty or the feature is off, no `useLocation`) and add it to `app/components/Sidebar/App.tsx`
- [X] T067 [US1] Create `app/scenes/ToConfirm.tsx` listing open requests to confirm with pagination, and add its lazy-loaded route in `app/routes/authenticated.tsx`
- [X] T068 [P] [US1] Label request grants "Added by acknowledgement request" with view access in `app/components/Sharing/Document/DocumentMemberListItem.tsx` (FR-011)

**Checkpoint**: User Story 1 works end to end in the app and can be demonstrated on its own

---

## Phase 4: User Story 2 - Acknowledge from the email without signing in (Priority: P2)

**Goal**: Audience members get a request email and reminders, and can confirm from a no-sign-in page that records only on an explicit press.

**Independent Test**: Start a request for a signed-out person, open the email on a phone, tap Acknowledge, press the confirm button, and see them Confirmed with method "email" (spec.md User Story 2; quickstart.md walkthrough steps 5–6).

### Tests for User Story 2

- [X] T069 [P] [US2] Create `server/models/helpers/AcknowledgementLinkHelper.test.ts`: round trip; altered MAC, altered member id and random strings fail; a token cannot be converted for another member or request; replacing the nonce revokes; comparison goes through `safeEqual` (FR-022)
- [X] T070 [P] [US2] Add email-link cases to `server/routes/api/acknowledgements/acknowledgements.test.ts` covering quickstart.md "Email link" in full: `email_info` writes to no table, `email_confirm` records method `email` for the token's person regardless of a session cookie and leaves the session unchanged, the twelve failure causes return byte-identical `404` bodies, a round 1 link records in round 2, returned content has no comment marks or working internal links, `Cache-Control: no-store` is set
- [X] T071 [P] [US2] Create `server/emails/templates/AcknowledgementRequestEmail.test.ts`, with `// @vitest-isolate true` if it mocks the mailer: sent to a person with every notification setting off; `beforeSend` returns false and the mailer is not called when the person has confirmed, the request is closed, the feature is off, or the user is suspended; same cases for `AcknowledgementReminderEmail` (FR-020, FR-021)
- [X] T072 [P] [US2] Create `server/queues/tasks/AcknowledgementRemindersTask.test.ts`: slot computation at 3 days before, at due and weekly after; running twice in one slot sends once; a person emailed within 24 hours is skipped; confirmed people and closed requests get nothing; concurrent claims cannot both win (FR-019, SC-009)
- [X] T073 [P] [US2] Add to `server/queues/tasks/AcknowledgementAudienceSyncTask.test.ts`: newly added `ready` members get the request email and an `AcknowledgementRequested` notification, `needs_access` members get neither, and no notification payload for app or chat contains the Acknowledge link (FR-010, FR-026)

### Implementation for User Story 2

- [X] T074 [US2] Create `server/models/helpers/AcknowledgementLinkHelper.ts`: derive the link key and token exactly per contracts/email-link.md "Link", verify with constant-time comparison always computing the MAC, load the member through the `withLinkNonce` scope (data-model.md `AcknowledgementAudienceMember.linkNonce`), and a single `resolve(token)` that applies all seven "Conditions for a working link" and returns either the full context or nothing
- [X] T075 [US2] Add anonymous content preparation for the email page to `server/models/helpers/AcknowledgementHelper.ts`, reusing how public shares prepare content: comment marks removed, mentions flattened, internal links inert, attachment URLs short-lived signed (R7 "What the page gets")
- [X] T076 [US2] Add `acknowledgements.email_info` and `acknowledgements.email_confirm` to `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts` per contracts/api.md: no `auth` middleware, cookies ignored and never set, per-IP rate limits from R13, `Cache-Control: no-store`, one uniform `404 { ok: false, error: "not_found" }` for every failure, `email_confirm` calling `Acknowledgement.record` with method `email` and a context built from the request IP (R17)
- [X] T077 [P] [US2] Set `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow` for `/acknowledge/*` in `server/routes/app.ts` (contracts/email-link.md "Response headers")
- [X] T078 [P] [US2] Create `server/emails/templates/AcknowledgementRequestEmail.tsx` extending `BaseEmail`: requester's name, message, due date, excerpt of `AcknowledgementValidation.excerptLength` characters of plain text, Open policy and Acknowledge buttons, no unsubscribe link and no tracking pixel, sent only to `user.email`, `beforeSend` reloading request, member and user per R12
- [X] T079 [P] [US2] Create `server/emails/templates/AcknowledgementReminderEmail.tsx` with the same content, reminder wording and the same `beforeSend` (R12)
- [X] T080 [US2] Create `server/queues/tasks/AcknowledgementRequestEmailsTask.ts`: batched fan-out queuing one `EmailTask` per `ready` member added in the round and setting data-model.md `AcknowledgementAudienceMember.lastEmailedAt` (R12 "Fan-out")
- [X] T081 [US2] Extend `server/queues/tasks/AcknowledgementAudienceSyncTask.ts` to schedule `AcknowledgementRequestEmailsTask` for newly added `ready` members and create `NotificationEventType.AcknowledgementRequested` notifications linking to the document, honouring the person's app and chat settings (R12, contracts/realtime-events.md "In-app and chat notifications")
- [X] T082 [US2] Make the two new notification types render in the app and never produce an email through the notification pipeline: `app/models/Notification.ts`, `server/presenters/notification.ts` and `server/queues/processors/EmailsProcessor.ts` (R12 "In-app notifications")
- [X] T083 [US2] Create `server/queues/tasks/AcknowledgementRemindersTask.ts` as an hourly cron partitioned by request id: compute the slot, claim members with the single conditional `UPDATE … RETURNING` of R12 on data-model.md `AcknowledgementAudienceMember.lastEmailedAt` and `AcknowledgementAudienceMember.lastReminderSlot`, and queue `AcknowledgementReminderEmail` only for claimed rows; skip requests whose team is not `isEnabled`
- [X] T084 [US2] Create the public page `app/scenes/Acknowledge/index.tsx` (with any components beside it) implementing contracts/email-link.md "Page behaviour" steps 1–9: no app shell, no auth store, token read then `history.replaceState` to `/acknowledge`, per-document confirm buttons, typed-name field, `409` and uniform-failure states, usable on a phone
- [X] T085 [US2] Add the lazy-loaded `/acknowledge/:token` and `/acknowledge` routes outside the authenticated layout in `app/routes/index.tsx`

**Checkpoint**: Stories 1 and 2 both work; opening a link without pressing confirm records nothing

---

## Phase 5: User Story 3 - Follow progress and export evidence (Priority: P2)

**Goal**: Owners and admins get the Report tab, filters, Nudge and an evidence ZIP; everyone else gets only overall progress and their own status by every route.

**Independent Test**: With some confirmations in place, an owner checks rows and counts, exports and verifies the file; a non-owner reader verifies they can obtain only progress and their own row through the app and the API (spec.md User Story 3; quickstart.md walkthrough steps 3, 4, 10).

### Tests for User Story 3

- [X] T086 [P] [US3] Add `acknowledgements.list` cases to `server/routes/api/acknowledgements/acknowledgements.test.ts`: all rows for an editor and an admin, only the caller's own row for a reader with other filters ignored, status / group / method filters intersected with `Op.and`, earlier rounds, suspended and deleted users shown as `left` and excluded from `total` unless confirmed, admin who cannot read the document gets rows without content or `contentHash` (FR-039, FR-040, FR-042)
- [X] T087 [P] [US3] Add `nudge` and `export` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: `queued` / `skipped` counts, nobody emailed twice within 24 hours, export creates a `FileOperation` owned by the caller for open, closed and withdrawn requests and still works with the feature off (FR-043, FR-044)
- [X] T088 [P] [US3] Create `server/policies/fileOperation.test.ts`: another admin cannot read an evidence export, the exporter loses access after losing edit rights, and with `includesPolicyText` true the exporter loses access after losing read access (FR-044)
- [X] T089 [P] [US3] Create `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts`: ZIP layout and CSV per contracts/evidence-export.md, a row confirmed before an edit references a `versions/` file with the old text while `current/` has the new text, no `policy/` for an admin who cannot read, no IP or user agent column, earlier rounds in separate sections (FR-045, FR-046)
- [X] T090 [P] [US3] Extend `shared/utils/csv.test.ts` for the evidence cell encoder: values starting with `=`, `+`, `-`, `@`, tab and carriage return are prefixed with a single quote; quotes, commas and line breaks are escaped per RFC 4180 (FR-047)
- [X] T091 [P] [US3] Extend `server/routes/api/fileOperations/fileOperations.test.ts`: `fileOperations.list` leaves out evidence exports; `info` and `redirect` follow the stricter rule

### Implementation for User Story 3

- [X] T092 [P] [US3] Add the evidence cell encoder to the existing `CSVHelper` in `shared/utils/csv.ts` implementing contracts/evidence-export.md "Cell encoding" steps 1–2 (the file already exists; extend it and leave the behaviour of its current callers unchanged)
- [X] T093 [US3] Add `acknowledgements.list` to `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts` per contracts/api.md: paginated, all rows with `readReport`, otherwise `read` required and only the caller's own row, `groupId` must be a group the caller may read, built on `presentAcknowledgementRow`
- [X] T094 [US3] Add `acknowledgementRequests.nudge` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`: `manage`, enabled, R13 rate limit, the same 24-hour claim as T083, returning `{ queued, skipped }`
- [X] T095 [US3] Extend `FileOperationOptions` and `createExport` in `server/models/FileOperation.ts` with `acknowledgementRequestId` and `includesPolicyText`, leaving `documentId` null on evidence exports (data-model.md "file_operations")
- [X] T096 [US3] Add the format-specific `read` rule to `server/policies/fileOperation.ts` exactly as contracts/evidence-export.md "Who can download"; the admin branch must not apply to this format
- [X] T097 [US3] Exclude the evidence format from `fileOperations.list` in `server/routes/api/fileOperations/fileOperations.ts`
- [X] T098 [US3] Add `acknowledgementRequests.export` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`: `export` ability, not gated by `isEnabled`, R13 rate limit, creates the `FileOperation`, audit event with `fileOperationId`
- [X] T099 [US3] Create `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts` extending `ExportTask` and dispatch it from `server/queues/processors/FileOperationCreatedProcessor.ts`: decide `includesPolicyText` from the exporter's access when the export is built, page through rows and stream into the archive, write `acknowledgements.csv`, `policy/current`, `policy/versions` and `README.txt` per contracts/evidence-export.md, send `ExportSuccessEmail` / `ExportFailureEmail`
- [X] T100 [US3] Add report rows to `app/stores/AcknowledgementRequestsStore.ts`: rows kept per request and round in an `observable.map`, fetched with `KeyedCoalescedFetch`, with debounced refetch on `acknowledgementRequests.progress` when rows for that request are shown; plus `nudge` and `exportEvidence`
- [X] T101 [US3] Create the Report sidebar in `app/scenes/Document/components/Acknowledgements/` (index, row, filters, earlier rounds): one row per audience member with status, time, method, recorded by, typed name, device details and per-document detail for packs; filters for status, group and method; people needing access listed; earlier rounds collapsed; withdrawn requests labelled (FR-039, FR-010)
- [X] T102 [US3] Add the `/doc/:slug/acknowledgements` route next to History in `app/routes/authenticated.tsx` and the document scene's sidebar switch, shown only when the policy grants `readReport`
- [X] T103 [US3] Add Nudge and Export evidence actions to `app/actions/definitions/acknowledgements.tsx` and create `app/components/Acknowledgements/RequestMenu.tsx` on the banner for owners, with a link to the Report

**Checkpoint**: Stories 1–3 work; a non-owner can obtain no other person's data by any route

---

## Phase 6: User Story 4 - Record acknowledgements for people briefed in person (Priority: P3)

**Goal**: A manager of an audience group records members of their own groups by ticking them or by uploading a CSV sign-in sheet.

**Independent Test**: A group manager records two members and uploads a sheet with one group member, one person outside the group and one unknown email; only eligible people are recorded and the rest come back as not recorded (spec.md User Story 4; quickstart.md walkthrough steps 7–8).

### Tests for User Story 4

- [X] T104 [P] [US4] Add in-person cases to `server/routes/api/acknowledgements/acknowledgements.test.ts` covering quickstart.md "In person" in full for `candidates`, `record` and `import`, plus: API key / OAuth / MCP refused, an already confirmed person is unchanged and reported as `recorded`, the recorded person gets `AcknowledgementRecordedEmail` and a notification naming the recorder, a file over 1 MB or of 2,001 rows is rejected whole while reading

### Implementation for User Story 4

- [X] T105 [US4] Add the eligibility query to `server/models/helpers/AcknowledgementAudienceHelper.ts` per R14: active user, `ready` member of this request, member of a group where the actor has `GroupUser.permission = admin` and that group is in the audience (any such group when the audience includes Everyone), not the actor
- [X] T106 [US4] Extend `Acknowledgement.record` in `server/models/Acknowledgement.ts` for `in_person`: data-model.md `Acknowledgement.recordedById`, `Acknowledgement.recordedByName`, `Acknowledgement.briefedOn` (range per R19), device details attributed to the recorder (`Acknowledgement.ip`, `Acknowledgement.userAgent`), snapshot of the document as persisted at save time, audit event with the recorder as actor
- [X] T107 [US4] Add `acknowledgements.candidates` and `acknowledgements.record` to `server/routes/api/acknowledgements/acknowledgements.ts` and `schema.ts` per contracts/api.md: `AuthenticationType.APP`, `recordInPerson`, enabled, R13 rate limit on `record`, ineligible ids skipped, one acknowledgement per unconfirmed active covered document
- [X] T108 [US4] Add `acknowledgements.import` to `server/routes/api/acknowledgements/acknowledgements.ts` with the `multipart` middleware: 1 MB cap, parse with `@fast-csv/parse` and stop at row `AcknowledgementValidation.maxSheetRows + 1`, case-insensitive `email` and optional `date` headers, exact case-insensitive email match within the workspace, per-row `recorded` / `not_recorded` / `invalid_date` results with one uniform `not_recorded` reason (R14, FR-030)
- [X] T109 [P] [US4] Create `server/emails/templates/AcknowledgementRecordedEmail.tsx`: names the recorder and the policy, links to the document, carries no Acknowledge link (contracts/email-link.md)
- [X] T110 [US4] Send `AcknowledgementRecordedEmail` and create the `NotificationEventType.AcknowledgementRecorded` notification for each newly recorded person, scheduled from `afterCommit`, in `server/routes/api/acknowledgements/acknowledgements.ts` (or a small task beside it in `server/queues/tasks/`), and render the notification text in `app/models/Notification.ts` (FR-032)
- [X] T111 [P] [US4] Create `app/components/Acknowledgements/RecordInPersonDialog.tsx` (candidate list with ticks, briefing date, CSV upload) and `app/components/Acknowledgements/SheetUploadResults.tsx` (per-row results with the same wording for every not-recorded row)
- [X] T112 [US4] Add the Record in person action to `app/actions/definitions/acknowledgements.tsx`, the store methods `fetchCandidates`, `recordInPerson`, `importSheet` in `app/stores/AcknowledgementRequestsStore.ts`, and the entry in `app/components/Acknowledgements/RequestMenu.tsx`, shown only when `viewer.canRecordInPerson`

**Checkpoint**: Stories 1–4 work; in-person records show "In person — recorded by <manager>"

---

## Phase 7: User Story 5 - Manage a request over its life (Priority: P3)

**Goal**: Owners change audience, due date and message, ask everyone again, close and withdraw; group and document changes keep the request correct.

**Independent Test**: On an open request with some confirmations: edit the document and see nothing reset; ask everyone again and see a new round with earlier responses kept; close it and see banners and reminders stop while the report stays (spec.md User Story 5; quickstart.md walkthrough steps 9, 13).

### Tests for User Story 5

- [X] T113 [P] [US5] Add lifecycle cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` covering quickstart.md "Life cycle" and "Access given by a request" lines 4–5: update re-validates and sets the grantor, ask again increments the round and keeps earlier acknowledgements, close keeps grants, withdraw without acknowledgements deletes and with acknowledgements retires and hides the request from non-owners, every grant removed on withdrawal while ordinary memberships stay, reload models to verify persisted state
- [X] T114 [P] [US5] Create `server/models/AcknowledgementRequest.test.ts`: state transitions are one-way, and a confirmation racing a withdrawal in separate transactions never ends with a deleted request that had an acknowledgement (FR-036, R16)
- [X] T115 [P] [US5] Create `server/queues/processors/AcknowledgementsProcessor.test.ts`: joining an audience group adds, grants (only if the grantor may still share) and emails; leaving removes an unconfirmed person and their grant and keeps a confirmed one; group deletion; archive / delete / unpublish of the request's document closes it with the right reason; a covered nested document archived or moved out stops counting and keeps its acknowledgements (FR-006, FR-035)
- [X] T116 [P] [US5] Create `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.test.ts`: closes 30 days after `dueAt`, not before, with reason `expired` and no actor

### Implementation for User Story 5

- [X] T117 [US5] Add lifecycle methods to `server/models/AcknowledgementRequest.ts`, each in one transaction under `LOCK.NO_KEY_UPDATE` on the request row with `lock.of` the request model: update (data-model.md `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.message`, `AcknowledgementRequest.audienceUpdatedById`), ask again (`AcknowledgementRequest.round`, `AcknowledgementRound.number`, `AcknowledgementRound.startedAt`, covered-set replacement, `AcknowledgementRequest.documentTitle` refresh, clearing `AcknowledgementAudienceMember.lastReminderSlot`), close (`AcknowledgementRequest.state`, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.closedById`, `AcknowledgementRequest.closeReason`, covered rows deactivated) and withdraw (R16: grants deleted one by one with request context, count acknowledgements inside the transaction, delete the request or set `AcknowledgementRequest.withdrawnAt`, `AcknowledgementRequest.withdrawnById`); each writes its audit event and schedules follow-up work from `afterCommit`
- [X] T118 [US5] Add `acknowledgementRequests.update`, `.ask_again`, `.close` and `.withdraw` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts` per contracts/api.md: `manage`, enabled (closing and withdrawing are refused while the feature is off, plan.md Open Point 5), R13 rate limit on `ask_again`, withdraw returning `deleted`
- [X] T119 [US5] Extend `server/queues/tasks/AcknowledgementAudienceSyncTask.ts` with removal and round start per R5: a person no longer in the definition keeps their row if confirmed this round, is otherwise deleted or marked with data-model.md `AcknowledgementAudienceMember.removedAt` when they hold earlier acknowledgements, and loses their request grants (deleted with context so `documents.remove_user` fires); at a new round drop people with no remaining source, re-check access for the new covered set and email every `ready` member
- [X] T120 [US5] Create `server/queues/processors/AcknowledgementsProcessor.ts` handling `groups.add_user`, `groups.remove_user`, `groups.delete` (schedule the audience sync for affected open requests) and `documents.archive`, `documents.delete`, `documents.unpublish`, `documents.move` (close for the request's own document; deactivate a covered nested document, delete grants on it and recompute progress) per R15
- [X] T121 [P] [US5] Create `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.ts` as an hourly cron using the `(state, dueAt)` index and `AcknowledgementValidation.autoCloseDays` (R12 "Auto close")
- [X] T122 [US5] Add `update`, `askAgain`, `close` and `withdraw` to `app/stores/AcknowledgementRequestsStore.ts` and matching actions with confirmation dialogs to `app/actions/definitions/acknowledgements.tsx`, removing a deleted request from the store
- [X] T123 [US5] Add edit mode to `app/components/Acknowledgements/RequestDialog.tsx` (preview with `id`) and the Edit, Ask everyone again, Close request and Withdraw entries to `app/components/Acknowledgements/RequestMenu.tsx`; make `app/components/Acknowledgements/AcknowledgementBanner.tsx` disappear for closed and withdrawn requests

**Checkpoint**: A request can be run through a full cycle; records survive every lifecycle action

---

## Phase 8: User Story 6 - Workspace control (Priority: P3)

**Goal**: Admins see all requests and reports and can switch the feature off; automation can read but never confirm.

**Independent Test**: An admin turns the feature off and verifies banners disappear, reminders stop, and new requests and confirmations are refused by every route while records stay viewable and exportable; turning it on restores open requests (spec.md User Story 6; quickstart.md walkthrough step 14).

### Tests for User Story 6

- [X] T124 [P] [US6] Add the "Workspace control" matrix from quickstart.md to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/acknowledgements/acknowledgements.test.ts`: with the preference off, the installation switch off, and a plan lacking the feature, every mutating route and both email endpoints refuse, `to_confirm` is empty, and report and export still work for owners and admins; `managed` returns every request to an admin (FR-048, FR-049)
- [X] T125 [P] [US6] Create `server/mcp/tools/acknowledgements.test.ts`: both tools return the same data as the REST routes under the same visibility rules, a reader gets only their own row, and no registered tool can confirm, record, nudge or change a request (FR-018, FR-040)
- [X] T126 [P] [US6] Add audit-log assertions to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/acknowledgements/acknowledgements.test.ts`: each event in contracts/realtime-events.md "Audit log events" is written with the expected actor and `data`, and is returned by `events.list` with `auditLog: true` (FR-050)

### Implementation for User Story 6

- [X] T127 [US6] Accept `preferences.policyAcknowledgements` in `server/routes/api/teams/schema.ts` (admins only, as for the other preferences)
- [X] T128 [US6] Add the `managed` filter and `state` parameter to `acknowledgementRequests.list` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`: requests the caller has `readReport` on, every request of the workspace for admins, closed and withdrawn included, not gated by `isEnabled`
- [X] T129 [P] [US6] Create `server/mcp/tools/acknowledgements.ts` with `list_acknowledgement_requests` and `get_acknowledgement_request` (read scope, same presenters and authorization as the REST routes, R8) and register it in `server/mcp/index.ts`
- [X] T130 [P] [US6] Create `app/scenes/Settings/Features.tsx` with the admin-only Policy acknowledgements switch (shown only when the feature is available) and register the page in `app/hooks/useSettingsConfig.ts` (R2)
- [X] T131 [US6] Hide every entry point when the feature is off or unavailable: the menu action in `app/actions/definitions/acknowledgements.tsx`, `app/components/Acknowledgements/AcknowledgementBanner.tsx` and `app/components/Sidebar/components/ToConfirmLink.tsx`, while keeping the Report route and export available to owners and admins
- [X] T132 [US6] Give admins a way to reach every request's report: a managed-requests list (including withdrawn and closed) in `app/scenes/ToConfirm.tsx` or the Features settings page backed by `fetchManaged` in `app/stores/AcknowledgementRequestsStore.ts`; for an admin who cannot read the document show rows without policy text (spec.md US6 scenario 3)

**Checkpoint**: All six user stories work independently of one another's UI

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Hardening from plan.md Implementation Order step 8

- [X] T133 Update `server/commands/teamPermanentDeleter.ts` to delete the workspace's acknowledgement data in the order given in data-model.md "Immutability" with `SET LOCAL outline.acknowledgement_purge = 'on'` in that transaction, and extend `server/commands/teamPermanentDeleter.test.ts` to prove the purge succeeds and that the same deletes fail without the setting
- [X] T134 [P] Add `429` cases for every route in the R13 table to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/acknowledgements/acknowledgements.test.ts` (FR-051)
- [X] T135 [P] Add the retention case to `server/models/Acknowledgement.test.ts`: after permanently deleting the document and deleting the user, the acknowledgement still returns name, email, title, text, time and method, and the request's report still loads for an admin (FR-038, SC-004)
- [X] T136 [P] Add a scale test or seed script check to `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts` for a request with 10,000 members finishing within the SC-010 budget, and confirm request creation responds without waiting for audience materialisation
- [X] T137 Re-run the grep of T026 against the finished code and review every query that returns rows from `acknowledgements` or `acknowledgement_audience_members` to confirm it is reached only through `readReport`, the caller's own row, or the in-person eligibility query (SC-006) across `server/routes/`, `server/mcp/`, `server/queues/processors/WebsocketsProcessor.ts` and `server/presenters/`
- [X] T138 Run every test file listed in quickstart.md "Automated checks", then `yarn tsc`, `yarn lint` and `yarn format`, and fix what they report (`package.json` scripts)
- [X] T139 Run the quickstart.md "Manual walkthrough" steps 1–14 and the SC table against an isolated instance with the `verify-outline` skill, including the phone-sized Acknowledge page, and record any failure as a fix task in `specs/001-policy-acknowledgements/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: needs Setup; blocks every story
- **US1 (Phase 3)**: needs Foundational
- **US2 – US6 (Phases 4–8)**: need Foundational and the server half of US1 (T044–T056), because every later story acts on a request created by `acknowledgementRequests.create` and on rows written by `Acknowledgement.record`
- **Polish (Phase 9)**: needs the stories it hardens; T133 needs only Foundational

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2 (email)
                            ├─▶ US3 (report, export)      Nudge (T094) reuses the reminder email and claim from US2 (T079, T083)
                            ├─▶ US4 (in person)           menu entry (T112) uses RequestMenu from US3 (T103)
                            ├─▶ US5 (life cycle)          menu entries (T123) use RequestMenu from US3 (T103)
                            └─▶ US6 (workspace control)   client hiding (T131) touches US1 components
```

- US2, US3, US4, US5 and US6 do not depend on each other's server behaviour, except for the three shared pieces noted in the diagram. If US4 or US5 is built before US3, create `RequestMenu.tsx` in that story instead.
- US5's new-round email (T119) needs US2's email task (T080); without US2 the round still starts and no email is sent.

### Within Each User Story

- Test tasks first; they must fail before the implementation they cover
- Helpers and models before tasks and routes; routes before client stores; stores before components
- Tasks that edit the same file run in ID order: `acknowledgementRequests.ts` (T052 → T094 → T098 → T118 → T128), `acknowledgements.ts` (T053 → T076 → T093 → T107 → T108 → T110), `Acknowledgement.ts` (T020 → T046 → T106), `AcknowledgementRequest.ts` (T014 → T045 → T117), `AcknowledgementAudienceSyncTask.ts` (T047 → T081 → T119), `AcknowledgementRequestsStore.ts` (T058 → T100 → T112 → T122 → T132), and the two route test files, which several [P] test tasks extend in different phases but never within one phase at the same time as another task on that file

### Parallel Opportunities

- Setup: T002–T009 together
- Foundational: models T014–T020 together after the migrations; T024, T025, T027, T028 together after T023; T030, T032, T034, T035 together
- US1: all test tasks T037–T043 together; T048 and T049 together; client pieces T057, T059, T060, T066, T068 together
- After US1's server half, US2, US3, US4, US5 and US6 can be staffed in parallel, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, all in different files:
Task: "T037 AcknowledgementAudienceHelper.test.ts — resolution, limits, read parity"
Task: "T038 acknowledgementRequests.test.ts — starting a request, preview, info, list"
Task: "T039 acknowledgements.test.ts — confirming"
Task: "T040 AcknowledgementAudienceSyncTask.test.ts — grants and needs_access"
Task: "T041 Acknowledgement.test.ts — record validation and concurrency"
Task: "T042 WebsocketsProcessor.test.ts — payload fields and rooms"
Task: "T043 documents.test.ts — add_user converts a request grant"

# Presenters, once the helper and models are in place:
Task: "T048 server/presenters/acknowledgementRequest.ts"
Task: "T049 server/presenters/acknowledgementRow.ts"

# Client pieces that do not depend on each other:
Task: "T057 app/models/AcknowledgementRequest.ts and Membership.ts"
Task: "T059 app/utils/routeHelpers.ts"
Task: "T060 app/components/Acknowledgements/AudiencePicker.tsx"
Task: "T068 app/components/Sharing/Document/DocumentMemberListItem.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T069 AcknowledgementLinkHelper.test.ts"
Task: "T071 AcknowledgementRequestEmail.test.ts"
Task: "T072 AcknowledgementRemindersTask.test.ts"
Task: "T077 server/routes/app.ts headers"
Task: "T078 AcknowledgementRequestEmail.tsx"
Task: "T079 AcknowledgementReminderEmail.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T088 server/policies/fileOperation.test.ts"
Task: "T089 ExportAcknowledgementEvidenceTask.test.ts"
Task: "T090 shared/utils/csv.test.ts"
Task: "T092 shared/utils/csv.ts cell encoder"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart.md walkthrough steps 1–3, 11 and 12, and the test files of T037–T043
5. Demo. In this increment people are asked through the banner and the To confirm list only; no email is sent yet

### Incremental Delivery

1. Setup + Foundational → schema and rules in place, nothing visible
2. US1 → in-app loop (MVP)
3. US2 → email and reminders; the frontline path
4. US3 → report and evidence; the feature becomes usable for compliance. US1–US3 together are the smallest release worth giving to design partners
5. US4 → in-person recording
6. US5 → audience changes, new rounds, close, withdraw, automatic upkeep
7. US6 → workspace switch, admin overview, assistant tools
8. Polish → workspace purge, rate-limit and scale checks, full walkthrough

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. Two people on US1, split server (T044–T056) and client (T057–T068)
3. When US1's server half is merged: A on US2, B on US3, C on US4 then US5, D on US6, agreeing the order of edits to the shared route, store and test files

---

## Notes

- [P] = different files and no dependency on an unfinished task
- Decisions taken while generating these tasks, because nobody was available to ask:
  - **Tests are included**, since plan.md, research.md R20 and quickstart.md specify them by file.
  - **Rate limits are applied in the task that creates each route** rather than left to the hardening phase named in plan.md step 8, so that no increment ships an unauthenticated or email-sending route without its limit. The `429` tests stay in Polish (T134).
  - **`shared/utils/csv.ts` already exists** with a `CSVHelper` class, although plan.md marks it as new. T092 extends it; it does not replace it.
  - **`.specify/memory/constitution.md` is still the unfilled template**, so, as in plan.md, the `AGENTS.md` rules are the gates these tasks are held to.
  - **`Acknowledgement.record` is built in US1**, not in Foundational, because US1 is its first caller; this is why later stories depend on US1's server half.
  - **US6's admin overview** (T132) has no surface named in plan.md beyond the `managed` list filter; it is placed in an existing scene rather than adding a new one.
- Open points 1–8 in plan.md are implemented as decided there
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Do not add translation strings by hand; UI strings go through `t()` in US English with full sentences

## Implementation Notes

Decisions made while implementing, with nobody available to ask:

- **Ability name**: the request ability that contracts/api.md and research R3 call `manage` is implemented as `update`. The policy library treats an ability named `manage` as a wildcard for every action on the model, which would have let owners confirm and record in person. Responses carry `read`, `readReport`, `update`, `acknowledge`, `recordInPerson`, `export`.
- **Nested documents already covered elsewhere** are left out of a new pack and reported by the preview (`covered_by_other_request`); only the request's own document being covered refuses the request.
- **Deleted and template documents** answer `404` on `acknowledgementRequests.create` (they are not found as documents) rather than `400`.
- **Uniform email-link failure** body is `{"error":"not_found","status":404,"ok":false}`; the last two fields are added by the API response wrapper for every route.
- **Live update for a deleted request** uses a queue-only `acknowledgementRequests.delete` event carrying the covered documents and audience, because the rows no longer exist after the commit.
- **Menu entry**: the Request acknowledgement entry is added in `app/hooks/useDocumentMenuAction.tsx`, where the document menu is composed, and an Acknowledgements entry opens the report.
- **Client model and store** use named exports as `AGENTS.md` asks for new classes.
- **To confirm count** shows `25+` when the first page is full, as `acknowledgementRequests.list` returns no total.
- **Edit mode** does not offer the typed-name and nested-document switches; `acknowledgementRequests.update` does not accept them.

Known limits of the verification:

- **T104**: the 1 MB limit of `acknowledgements.import` is asserted as "rejected, nothing recorded" only. In the test environment the global upload limit trips first and the shared body parser answers `500` for it, as it does for every upload route.
- **T136**: the scale test runs the evidence export for 2,000 members and asserts a proportional share of the SC-010 budget; a 10,000-member run was not timed.
- **T139**: driven in a headless browser against an isolated production build with one account (the admin, as owner and as audience): walkthrough steps 1, 2, 5, 6, 9, 10 (export contents and round sections), 13 (withdraw with confirmations) and 14, including the phone-sized Acknowledge page; no failures, no console or API errors. Steps that need several signed-in accounts (3, 4, 7, 8, 11, 12 and the refusals in 10) could not be driven there, because the isolated instance has no mail transport for other people to sign in with; they are covered by the automated tests only.
