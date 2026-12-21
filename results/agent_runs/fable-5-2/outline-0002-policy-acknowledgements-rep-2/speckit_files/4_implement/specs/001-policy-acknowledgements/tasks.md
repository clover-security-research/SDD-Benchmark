---

description: "Task list for implementing Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names a collocated test file for most new modules, research R24 lists the priority tests, and `AGENTS.md` requires collocated tests for business logic. Test tasks are listed first in each story. Write them before or together with the implementation they cover. They must pass at the story's checkpoint.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every task names the files it touches

## Path Conventions

- Monorepo at the repository root: `server/` (Koa API, workers), `app/` (React client), `shared/` (types and utilities)
- Tests are collocated `*.test.ts` files. No new test directory is created. Run one file at a time with `yarn test <path>`
- Migrations are generated with `yarn sequelize migration:create --name=<name>`, which gives the file its timestamp prefix. `<ts>` below stands for that prefix
- Short references used in tasks: **R1 to R24** are sections of [research.md](./research.md), **FR-nnn** and **SC-nnn** are in [spec.md](./spec.md), **api.md**, **acknowledge-page.md**, **realtime-and-mcp.md** and **export.md** are in [contracts/](./contracts/)
- Field constraints are defined once, in [data-model.md](./data-model.md). Tasks cite fields as `Entity.field` and do not repeat the constraint
- All code follows `AGENTS.md`: JSDoc on every exported member, named exports, no `any`, no manually added translation strings, server tests that use `vi.mock` start with `// @vitest-isolate true`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared enums, constants and switches that server and client both compile against

- [X] T001 Create `shared/types/acknowledgements.ts` and re-export it from `shared/types/index.ts`: the enums defined in data-model.md "Shared enums" (`AcknowledgementRequestState`, `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementCloseReason`, `AcknowledgementAccessMode`, `AcknowledgementSourceType`), plus interfaces for the payload shapes in contracts/api.md "Shapes" (request, viewer, progress, response, report row, audience preview) and the websocket payloads in contracts/realtime-and-mcp.md
- [X] T002 [P] Add `AcknowledgementValidation` to `shared/validations.ts` with the constants defined in data-model.md "Shared enums": `AcknowledgementValidation.maxAudience`, `AcknowledgementValidation.maxSheetRows`, `AcknowledgementValidation.maxPackDocuments`, `AcknowledgementValidation.maxMessageLength`, `AcknowledgementValidation.maxTypedNameLength`, `AcknowledgementValidation.defaultDueDays`, `AcknowledgementValidation.autoCloseDays`, `AcknowledgementValidation.excerptLength`
- [X] T003 [P] Add `PlanFeature.Acknowledgements` in `shared/types/plans.ts` and add it to `Plan.Community` in `shared/utils/PlanHelper.ts` (not to Standard or Legacy, R18), extending `shared/utils/PlanHelper.test.ts` to assert which plans have it
- [X] T004 [P] Add `TeamPreference.Acknowledgements` in `shared/types/team.ts` and its default from data-model.md "Enum and constant additions" in `TeamPreferenceDefaults` in `shared/constants.ts`
- [X] T005 [P] Add `NotificationEventType.AcknowledgementRequested` and `NotificationEventType.AcknowledgementRecordedInPerson` in `shared/types/notifications.ts` with the event names from R11, and extend every exhaustive map keyed by `NotificationEventType` (defaults, settings helper) so `yarn tsc` passes
- [X] T006 [P] Add the nine audit event names from R19 to `EventHelper.AUDIT_EVENTS` in `shared/utils/EventHelper.ts`, and add `AcknowledgementRequestEvent` (name union and `data` shapes from contracts/realtime-and-mcp.md "Audit events") to the `Event` union in `server/types.ts`
- [X] T007 [P] Add `ACKNOWLEDGEMENTS_ENABLED` (boolean, default per data-model.md "Enum and constant additions") to `server/env.ts`, expose it in `server/presenters/env.ts`, and add the field to `PublicEnv` in `shared/types/integrations.ts`
- [X] T008 Create `shared/utils/AcknowledgementHelper.ts` with collocated `shared/utils/AcknowledgementHelper.test.ts`: derive `AcknowledgementStatus` from the conditions in data-model.md "Derived status" (`left` checked first), compute reminder slots (R10: due minus 3 days, due, then weekly), validate a due date and a briefing date as UTC calendar dates (R13, R14), and default the due date from `AcknowledgementValidation.defaultDueDays` (depends on T001, T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, immutability guards, feature gate, policy and test builders that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T009 Generate and write migration `server/migrations/<ts>-create-acknowledgement-tables.js` creating `acknowledgement_requests`, `acknowledgement_rounds`, `acknowledgement_documents`, `acknowledgement_members`, `acknowledgement_versions` and `acknowledgement_responses` with every column, foreign-key action and index defined in data-model.md for those six entities (the same fields cited in T012 to T017), including the partial unique index on `AcknowledgementDocument.documentId` filtered by `AcknowledgementDocument.active`, the unique index on `AcknowledgementMember.linkTokenHash`, and the four-column unique index on `AcknowledgementResponse.requestId`, `AcknowledgementResponse.roundNumber`, `AcknowledgementResponse.userId`, `AcknowledgementResponse.documentId`. No foreign keys on the columns data-model.md marks "no FK". Working `down`
- [X] T010 Generate and write migration `server/migrations/<ts>-add-acknowledgement-immutability-triggers.js`: a trigger function that raises on `UPDATE`, attached to `acknowledgement_responses` and `acknowledgement_versions` (data-model.md "Migration order" step 2, R7). `DELETE` is not blocked. Working `down`
- [X] T011 Generate and write two migrations: `server/migrations/<ts>-add-acknowledgement-request-id-to-user-memberships.js` adding the column defined in data-model.md `UserMembership.acknowledgementRequestId`, and `server/migrations/<ts>-add-acknowledgement-request-id-index-to-user-memberships.js` creating its index concurrently outside a transaction. Working `down` in both
- [X] T012 [P] Create `server/models/AcknowledgementRequest.ts` extending `IdModel` (not paranoid), with columns and defaults as defined in data-model.md: `AcknowledgementRequest.id`, `AcknowledgementRequest.teamId`, `AcknowledgementRequest.documentId`, `AcknowledgementRequest.documentTitle`, `AcknowledgementRequest.includeChildDocuments`, `AcknowledgementRequest.createdById`, `AcknowledgementRequest.audienceUserIds`, `AcknowledgementRequest.audienceGroupIds`, `AcknowledgementRequest.audienceEveryone`, `AcknowledgementRequest.accessMode`, `AcknowledgementRequest.message`, `AcknowledgementRequest.requireTypedName`, `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.currentRound`, `AcknowledgementRequest.state`, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.closedById`, `AcknowledgementRequest.closeReason`, `AcknowledgementRequest.withdrawnAt`, `AcknowledgementRequest.withdrawnById`, `AcknowledgementRequest.lastReminderSlot`, `AcknowledgementRequest.audienceSyncedAt`, `AcknowledgementRequest.createdAt`, `AcknowledgementRequest.updatedAt`. Add the model validations from the same section (at least one audience field non-empty, due date rule through the shared helper from T008), the `acknowledgementRequests` event namespace, associations to rounds, covered documents, members and responses, and computed `isOpen`, `isClosed`, `isWithdrawn`
- [X] T013 [P] Create `server/models/AcknowledgementRound.ts` with columns as defined in data-model.md: `AcknowledgementRound.id`, `AcknowledgementRound.teamId`, `AcknowledgementRound.requestId`, `AcknowledgementRound.number`, `AcknowledgementRound.startedAt`, `AcknowledgementRound.startedById`, `AcknowledgementRound.createdAt`. No `updatedAt`. Rows are never updated
- [X] T014 [P] Create `server/models/AcknowledgementDocument.ts` with columns as defined in data-model.md: `AcknowledgementDocument.id`, `AcknowledgementDocument.teamId`, `AcknowledgementDocument.requestId`, `AcknowledgementDocument.documentId`, `AcknowledgementDocument.documentTitle`, `AcknowledgementDocument.position`, `AcknowledgementDocument.addedInRound`, `AcknowledgementDocument.removedInRound`, `AcknowledgementDocument.active`, `AcknowledgementDocument.createdAt`, `AcknowledgementDocument.updatedAt`. Add a scope or static for "required in round N" using the two conditions in that section
- [X] T015 [P] Create `server/models/AcknowledgementMember.ts` with columns as defined in data-model.md: `AcknowledgementMember.id`, `AcknowledgementMember.teamId`, `AcknowledgementMember.requestId`, `AcknowledgementMember.userId`, `AcknowledgementMember.userName`, `AcknowledgementMember.userEmail`, `AcknowledgementMember.sources`, `AcknowledgementMember.addedInRound`, `AcknowledgementMember.confirmedRound`, `AcknowledgementMember.confirmedAt`, `AcknowledgementMember.hasResponded`, `AcknowledgementMember.removedAt`, `AcknowledgementMember.lastEmailedOn`, `AcknowledgementMember.linkNonce`, `AcknowledgementMember.linkTokenHash`, `AcknowledgementMember.createdAt`, `AcknowledgementMember.updatedAt`. Generate `AcknowledgementMember.linkNonce` with `crypto.randomBytes` and fill `AcknowledgementMember.linkTokenHash` in a `BeforeCreate`/`BeforeBulkCreate` hook using the derivation in R4 (HKDF key from `env.SECRET_KEY`, HMAC-SHA256, base64url, SHA-256 of the token), expose a `linkToken` getter and a static `findByLinkToken(token)` that looks up by hash only, and exclude both columns from the default scope and from `toJSON`. `AcknowledgementMember.sources` is replaced as a whole, never mutated in place
- [X] T016 [P] Create `server/models/AcknowledgementVersion.ts` with columns as defined in data-model.md: `AcknowledgementVersion.id`, `AcknowledgementVersion.teamId`, `AcknowledgementVersion.documentId`, `AcknowledgementVersion.revisionId`, `AcknowledgementVersion.title`, `AcknowledgementVersion.content`, `AcknowledgementVersion.text`, `AcknowledgementVersion.contentHash`, `AcknowledgementVersion.documentUpdatedAt`, `AcknowledgementVersion.createdAt`. No `updatedAt`. `BeforeUpdate` and `BeforeBulkUpdate` hooks throw. Add a static that computes `AcknowledgementVersion.contentHash` from a title and a canonical (key-sorted) JSON serialization of the content
- [X] T017 [P] Create `server/models/AcknowledgementResponse.ts` with columns as defined in data-model.md: `AcknowledgementResponse.id`, `AcknowledgementResponse.teamId`, `AcknowledgementResponse.requestId`, `AcknowledgementResponse.roundNumber`, `AcknowledgementResponse.memberId`, `AcknowledgementResponse.userId`, `AcknowledgementResponse.userName`, `AcknowledgementResponse.userEmail`, `AcknowledgementResponse.documentId`, `AcknowledgementResponse.versionId`, `AcknowledgementResponse.method`, `AcknowledgementResponse.typedName`, `AcknowledgementResponse.ip`, `AcknowledgementResponse.userAgent`, `AcknowledgementResponse.deviceOf`, `AcknowledgementResponse.recordedById`, `AcknowledgementResponse.recordedByName`, `AcknowledgementResponse.briefedOn`, `AcknowledgementResponse.createdAt`. No `updatedAt`, no `deletedAt`. `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate` and `BeforeBulkDestroy` throw. Add the model validations listed under that entity's "Rules" (in-person fields present exactly for `in_person`, recorder differs from the person). Add a static `createOnce` that inserts with `ON CONFLICT DO NOTHING` on the unique index and then reads the row, returning `{ response, created }`
- [X] T018 Export the six models from `server/models/index.ts` and add the column defined in data-model.md `UserMembership.acknowledgementRequestId`, with its association, to `server/models/UserMembership.ts` (depends on T011 to T017)
- [X] T019 Create `server/models/helpers/AcknowledgementHelper.ts` with collocated `server/models/helpers/AcknowledgementHelper.test.ts`: `isEnabled(team, { ignoreWorkspaceSetting? })` combining the plan feature, `TeamPreference.Acknowledgements` and `env.ACKNOWLEDGEMENTS_ENABLED` (R18), and `progress(request, roundNumber)` returning the counts defined in data-model.md "Derived status" from `acknowledgement_members` joined to users, in one query. Test each switch separately and the `left` exclusion
- [X] T020 [P] Add `linkNonce`, `linkTokenHash` and the acknowledge token to the sensitive key list in `server/logging/sanitize.ts`, with cases in `server/logging/sanitize.test.ts` (top-level and nested keys, any case)
- [X] T021 [P] Add builders to `server/test/factories.ts`: `buildAcknowledgementRequest` (creates round 1 and the covered-document row), `buildAcknowledgementMember`, `buildAcknowledgementVersion`, `buildAcknowledgementResponse` (depends on T018)
- [X] T022 [P] Write `server/models/AcknowledgementResponse.test.ts` and `server/models/AcknowledgementVersion.test.ts`: instance update, instance destroy, bulk update and bulk destroy are refused by the model, a raw SQL `UPDATE` is refused by the trigger, `createOnce` called twice and concurrently yields one row and the same response, the in-person validations hold, and versions are deduplicated on `AcknowledgementVersion.documentId` plus `AcknowledgementVersion.contentHash` (depends on T021)
- [X] T023 [P] Write `server/models/AcknowledgementRequest.test.ts` and `server/models/AcknowledgementMember.test.ts`: audience and due-date validations, a second active `AcknowledgementDocument` row for one document is refused by the partial unique index, one member per `AcknowledgementMember.requestId` and `AcknowledgementMember.userId`, the link token is 43 base64url characters, is found by `findByLinkToken`, is not derivable from any serialized field, and neither link column appears in `toJSON` (depends on T021)
- [X] T024 Create `server/policies/acknowledgementRequest.ts` with every ability in the R12 table (`read`, `readReport`, `update`, `nudge`, `askAgain`, `recordAny`, `close`, `withdraw`, `export`, `confirm`, `recordInPerson`), using `AcknowledgementHelper.isEnabled` as R18 describes (report and export stay available when only the workspace setting is off), register it in `server/policies/index.ts`, and write `server/policies/acknowledgementRequest.test.ts` covering owner, non-owner reader, audience member, group manager, workspace admin with and without document access, suspended user, closed and withdrawn request, and each switch off (depends on T019, T021)
- [X] T025 Update `server/commands/teamPermanentDeleter.ts` to delete the six tables with raw statements in dependency order (responses, versions, members, covered documents, rounds, requests) as R7 describes, and extend its existing test to delete a workspace that has responses

**Checkpoint**: Foundation ready. `yarn db:migrate`, `yarn tsc` and the Phase 2 test files pass. User story work can begin

---

## Phase 3: User Story 1 - Request and confirm an acknowledgement in Outline (Priority: P1) 🎯 MVP

**Goal**: An owner starts a request on a published document for people, groups or Everyone. Audience members see a banner and a To confirm list and confirm in the app. One version-bound response per person is recorded.

**Independent Test**: Start a request on a published document for three people, sign in as one of them, confirm from the banner, and verify a response exists for that person with the time, method and version of the text, while the other two remain outstanding (quickstart Scenario 1, and Scenario 6 for access).

### Tests for User Story 1

- [X] T026 [P] [US1] Write `server/commands/acknowledgementRequestCreator.test.ts`: creates request, round 1 and one covered-document row; refuses a draft, template, archived or deleted document, a document with an open request, an empty audience, an audience above `AcknowledgementValidation.maxAudience`, and a past due date, each with the `code` from api.md "create"; `accessMode: "grant"` without `manageUsers` returns `cannot_grant_access`; the audit event carries only the fields in realtime-and-mcp.md
- [X] T027 [P] [US1] Write `server/commands/acknowledgementConfirmer.test.ts`: records one response with method derived from the authentication type (R20), device details, the presented version and `AcknowledgementResponse.typedName` when required; refuses a non-member, a removed or suspended member, a member who cannot read the document, a closed request, a blank typed name, a document that is not covered, and a stale `versionId` (`409 version_changed` with the new id); repeated and simultaneous calls return the existing response with `created: false`; sets `AcknowledgementMember.hasResponded`, `AcknowledgementMember.confirmedRound` and `AcknowledgementMember.confirmedAt`
- [X] T028 [P] [US1] Write `server/commands/acknowledgementAudienceSyncer.test.ts` and `server/queues/tasks/AcknowledgementAudienceSyncTask.test.ts`: a person in several sources gets one member row with all sources; view-only memberships marked with `UserMembership.acknowledgementRequestId` are created only for people who cannot already read the document and only when the request's creator has `manageUsers` (SC-008); `existingOnly` creates none and limits the audience; the task is idempotent when run twice and sets `AcknowledgementRequest.audienceSyncedAt` at the end
- [X] T029 [P] [US1] Write `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `create`, `info`, `list`, `audience_preview` and `confirm`: slug `documentId` resolves to the canonical id in persisted rows and responses; `info` by `documentId` returns the open request, else the latest closed one, else `null`; `info` returns `viewer.presentedVersions` only to an outstanding audience member and records nothing; `list` with `toConfirm` returns only the caller's outstanding requests ordered by due date; `audience_preview` returns counts and never people; a non-audience reader gets progress, no confirm ability, and `403` on `confirm`; every route returns `403` with the plan or installation switch off
- [X] T030 [P] [US1] Write `app/stores/AcknowledgementRequestsStore.test.ts`: `fetchForDocument` coalesces concurrent calls, `toConfirm` is a computed list that drops a request after `confirm`, `confirm` handles `version_changed` by refetching, and lookups by document id do not scan `orderedData`

### Implementation for User Story 1

- [X] T031 [US1] Extend `server/models/helpers/AcknowledgementHelper.ts` (and its test): `resolveAudience(request or definition)` per R9 (active users, Everyone includes viewers and guests, invited users included, deduplicated with sources), `accessCounts` for the preview (per covered document: can the caller share, how many cannot read), `findOrCreateVersion(document, transaction)` per R6 (snapshot by content hash, `AcknowledgementVersion.revisionId` informational), `isCurrentVersion(document, versionId)`, and `recomputeConfirmed(member, request, transaction)` that sets `AcknowledgementMember.confirmedRound` and `AcknowledgementMember.confirmedAt` when every required document of the round has a response
- [X] T032 [US1] Create `server/commands/acknowledgementAudienceSyncer.ts`: for a batch of user ids, upsert member rows on the unique audience index with `AcknowledgementMember.userName`, `AcknowledgementMember.userEmail` and `AcknowledgementMember.sources`, and write read-only `UserMembership` rows attributed to the request's creator and marked with `UserMembership.acknowledgementRequestId` under the rules in R3 and R9 (per person, only when the person cannot read, only while the creator still has `manageUsers`, never in `existingOnly` mode). One transaction per batch
- [X] T033 [US1] Create `server/queues/tasks/AcknowledgementAudienceSyncTask.ts`: resolve the audience, call the syncer in batches of 500 (R9), set `AcknowledgementRequest.audienceSyncedAt` when done, safe to retry, and emit the request's progress event after commit with non-fatal scheduling
- [X] T034 [US1] Create `server/commands/acknowledgementRequestCreator.ts`: check eligibility (FR-001), the audience limits, the due date and the `accessMode` rule, then in one transaction write the request, round 1 and the covered-document row (relying on the partial unique index for `already_requested`), write the `acknowledgementRequests.create` audit event, and schedule `AcknowledgementAudienceSyncTask` from `afterCommit`
- [X] T035 [US1] Create `server/commands/acknowledgementConfirmer.ts`, the single confirm path (plan Summary, R6, R8, R20, R22, R23): lock nothing but rely on `AcknowledgementResponse.createOnce`, authorize `confirm`, validate the covered document, the typed name (trimmed, bounded by `AcknowledgementValidation.maxTypedNameLength`) and the version inside the transaction, derive `AcknowledgementResponse.method` from `ctx.auth.type` or an explicit internal `email` origin, store normalized IP and truncated user agent, update the member cache through `recomputeConfirmed`, write the `acknowledgementRequests.confirm` audit event, and return `{ response, created, request }`
- [X] T036 [P] [US1] Create `server/presenters/acknowledgementRequest.ts` (`presentAcknowledgementRequest(request, { viewer })`, the viewer-safe shape in api.md, with `audience` only for viewers who pass `readReport`) and `server/presenters/acknowledgementResponse.ts`, and export both from `server/presenters/index.ts`. Neither presenter can return another person's row, the link columns, or document text
- [X] T037 [US1] Create `server/routes/api/acknowledgementRequests/schema.ts` with zod schemas for `create`, `info`, `list`, `audience_preview` and `confirm` exactly as in api.md, bounding `message` by `AcknowledgementValidation.maxMessageLength` (data-model.md `AcknowledgementRequest.message`) and `typedName` by `AcknowledgementValidation.maxTypedNameLength` (data-model.md `AcknowledgementResponse.typedName`)
- [X] T038 [US1] Create `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `index.ts` with `create`, `info`, `list` (`toConfirm` and `documentId` modes), `audience_preview` and `confirm`, following api.md "Common rules" (feature gate with the *W* marking, canonical ids, rate limits, `transaction()` for writes, presenters and `policies` in the envelope), and mount the router in `server/routes/api/index.ts` (depends on T031 to T037)
- [X] T039 [P] [US1] Clear `UserMembership.acknowledgementRequestId` in the same write whenever a request-created membership is changed through `documents.add_user` in `server/routes/api/documents/documents.ts` or `userMemberships.update` in `server/routes/api/userMemberships/userMemberships.ts` (R3), leaving `documents.remove_user` unchanged, with cases added to `server/routes/api/documents/documents.test.ts`
- [X] T040 [P] [US1] Create client models `app/models/AcknowledgementRequest.ts` and `app/models/AcknowledgementResponse.ts` with observable fields for the api.md shapes and computed `isOpen`, `viewerStatus`, `viewerIsOutstanding`, `progressLabel`
- [X] T041 [US1] Create `app/stores/AcknowledgementRequestsStore.ts` and register it in `app/stores/RootStore.ts`: `fetchForDocument` and `fetchToConfirm` with `KeyedCoalescedFetch`, `create`, `audiencePreview`, `confirm`, an `observable.map` from document id to request id for per-document lookup, computed `toConfirm` and `toConfirmCount`, and a computed `isEnabled` from the public env switch, the workspace preference and the plan feature (R21)
- [X] T042 [US1] Add `acknowledgementsPath()` for the To confirm scene to `app/utils/routeHelpers.ts` and register a lazy route for `app/scenes/Acknowledgements.tsx` in `app/routes/authenticated.tsx`
- [X] T043 [US1] Create `app/actions/definitions/acknowledgements.tsx` with a **Request acknowledgement** action, visible only when the feature is enabled, the document is published, not archived, not a template, has no open request and the user can update it, and add it to `app/menus/DocumentMenu.tsx`
- [X] T044 [US1] Create `app/components/AcknowledgementRequestDialog/` (`index.tsx`, `AudiencePicker.tsx`, `AccessNotice.tsx`): audience picker for people, groups and Everyone reusing the suggestion components in `app/components/Sharing`, due date defaulting through the shared helper and refusing past dates, message, typed-name switch, live counts from `audience_preview` (audience size and, separately, people who would be given view access, FR-004), the limit message above `AcknowledgementValidation.maxAudience`, and when the caller cannot share, the count of people who cannot open the document with the choice "send only to people who already can" (`existingOnly`) or cancel (FR-009)
- [X] T045 [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` and render it next to `Notices` in `app/scenes/Document/components/Document.tsx`: for an outstanding audience member show who asked, the message, the due date, the signed-in account name, a typed-name field when required and **I’ve read and understood** (sends the presented `versionId`, refetches on `version_changed`); after confirming show when; for other readers show progress and no button; show "Sending" while `sending` is true; hidden when the feature is off. Use `useComputed` for narrow values
- [X] T046 [US1] Create `app/components/Sidebar/components/ToConfirmLink.tsx` (shown when `toConfirmCount` is above zero, with the count), mount it in `app/components/Sidebar/App.tsx` without `useLocation`, and create the scene `app/scenes/Acknowledgements.tsx` listing the user's outstanding requests with due dates, each linking to its document

**Checkpoint**: User Story 1 works on its own. Quickstart Scenario 1 and Scenario 6 steps 1 and 3 pass

---

## Phase 4: User Story 2 - Follow progress in the Report (Priority: P2)

**Goal**: Owners and workspace admins see one row per audience member, filter, and nudge. Everyone else gets counts and their own status by every route. Progress updates live with counts-only messages.

**Independent Test**: With a request that has confirmed and outstanding people, verify an owner sees every row, and a non-owner reader receives only counts and their own status from every route and websocket event (quickstart Scenario 2).

### Tests for User Story 2

- [X] T047 [P] [US2] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `responses`, `version` and `nudge`, plus a privacy walk (SC-007): as a non-owner reader call every existing `acknowledgementRequests.*` route and assert the serialized body contains no other member's id, name, email, typed name, IP or user agent; `responses` returns `403` to non-owners; combined `status`, `groupId` and `method` filters return only rows satisfying all of them; a suspended member is `left`, excluded from `outstanding`, with responses still returned; `version` refuses an admin without document access and allows the responder; `nudge` twice in one day reports everyone skipped the second time
- [X] T048 [P] [US2] Extend `server/queues/processors/WebsocketsProcessor.test.ts`: `acknowledgementRequests.progress` goes to the document's channels with exactly the keys in realtime-and-mcp.md and no user data, a burst of confirmations is debounced to at most one message per request per second, `acknowledgementRequests.update` goes only to `user-<id>` of the affected person, and `acknowledgementRequests.delete` carries ids only
- [X] T049 [P] [US2] Write `server/emails/templates/AcknowledgementRequestEmail.test.ts`: `beforeSend` returns false and the mailer is not called when the request is closed or withdrawn, the person confirmed, is suspended, cannot read the document, or any switch is off; the excerpt is at most `AcknowledgementValidation.excerptLength` characters cut at a word boundary and is built only after the read check; notification preferences are ignored

### Implementation for User Story 2

- [X] T050 [P] [US2] Create `server/presenters/acknowledgementReportRow.ts` (the `AcknowledgementReportRow` shape in api.md, including `hasAccess` and the derived status) and export it from `server/presenters/index.ts`, documented as callable only after `readReport` or the manager-scoped check
- [X] T051 [US2] Add `responses` (filters intersected with `Op.and`, `roundNumber` defaulting to the current round, `userIds`, pagination, `rounds` with per-round progress) and `version` to `server/routes/api/acknowledgementRequests/schema.ts` and `acknowledgementRequests.ts` per api.md, and make `list` with `documentId` return the document's open and closed request history, newest first
- [X] T052 [P] [US2] Create `server/emails/templates/AcknowledgementRequestEmail.tsx` with a `kind` prop (`request`, `reminder`, `overdue`) and the subjects, body, footer reason and language rules in acknowledge-page.md "Emails": `beforeSend` reloads member, request, user and team and enforces every send condition in R10, builds the excerpt there, and there is no unsubscribe link. In this story the email has the **Open policy** button only. The **Acknowledge** button is added in T065
- [X] T053 [US2] Add `claimDailyEmail(memberIds, transaction)` to `server/models/helpers/AcknowledgementHelper.ts` (conditional update of `AcknowledgementMember.lastEmailedOn` per R10, returning the claimed ids), then add the `nudge` schema and route: claim for every outstanding active member of the current round, schedule the reminder email for claimed members from `afterCommit`, write the `acknowledgementRequests.nudge` audit event, return `{ scheduled, skipped }`
- [X] T054 [US2] Handle `acknowledgementRequests.create`, `.update`, `.confirm`, `.record_in_person`, `.ask_again`, `.close` and `.withdraw` in `server/queues/processors/WebsocketsProcessor.ts`: emit `acknowledgementRequests.progress` to `getDocumentEventChannels` debounced per request for 1 second through `Redis.ephemeralClient`, `acknowledgementRequests.update` to the affected person's `user-<id>` channel, and `acknowledgementRequests.delete` on withdrawal, with the payloads in realtime-and-mcp.md and nothing else (R12)
- [X] T055 [US2] Handle the three events in `app/components/WebsocketProvider.tsx`: `progress` patches counts and state on the stored request, `update` refetches `info` for that request, `delete` removes it, and a `documents.update` for a document with an outstanding request refetches `info` so the banner holds the current `versionId`
- [X] T056 [US2] Extend `app/stores/AcknowledgementRequestsStore.ts` (and its test): report rows in an `observable.map` keyed by request, round and user, `fetchReport` with filters and pagination through `KeyedCoalescedFetch`, `refetchRows(userIds)` triggered by a progress event while a report is open, `fetchHistory(documentId)`, and `nudge`
- [X] T057 [US2] Add `documentAcknowledgementsPath(document)` and its matcher for `/doc/:slug/acknowledgements` to `app/utils/routeHelpers.ts`, register the lazy route in `app/routes/authenticated.tsx`, and add a **Report** tab beside History in `app/scenes/Document/hooks/useDocumentSidebar.tsx`, shown when the request's policies include `readReport` or `recordInPerson`
- [X] T058 [US2] Create `app/scenes/Document/components/Acknowledgements/Report.tsx`, `ReportRow.tsx`, `RoundSection.tsx` and `Filters.tsx`: progress header, one memoized row per member with status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded by, typed name and device details, a "no access" flag when `hasAccess` is false, filters for status, group and method, paginated loading, earlier rounds and earlier requests collapsed below the current round, and a **Nudge** button showing the `{ scheduled, skipped }` result
- [X] T059 [US2] Update `app/scenes/Document/components/AcknowledgementBanner.tsx` to show live progress ("212 of 260 confirmed") from the store through `useComputed`, so a progress event re-renders only the count

**Checkpoint**: User Stories 1 and 2 work. Quickstart Scenario 2 passes

---

## Phase 5: User Story 3 - Acknowledge from the email without signing in (Priority: P3)

**Goal**: Audience members get a request email with a personal Acknowledge link, confirm on a script-free page with no session, and receive scheduled reminders. Opening the link alone never records anything.

**Independent Test**: Send a request, open the email link with no session, press the confirm button and verify a response with method email. Fetch the link without pressing the button and verify nothing is recorded (quickstart Scenario 3).

### Tests for User Story 3

- [X] T060 [P] [US3] Write `server/routes/acknowledge.test.ts`: GET and HEAD never create a response (SC-004); unknown, malformed, altered and known-but-inactive tokens (closed, withdrawn, each switch off, suspended, deleted, removed from audience, no read access) return byte-identical bodies, status and headers with no policy text; the headers match acknowledge-page.md and there is no `Set-Cookie`; a session cookie is ignored; POST records one response with method `email` for the addressee and repeated POSTs record nothing new; blank typed name and stale `versionId` record nothing and re-render the confirm page; the per-IP and per-token limits return `429`; an old-round link opens the current round
- [X] T061 [P] [US3] Write `server/queues/tasks/AcknowledgementReminderTask.test.ts`: reminders go out for the due-minus-3-days, due and weekly slots, a slot is never sent twice (`AcknowledgementRequest.lastReminderSlot`), a slot older than 24 hours is skipped, nobody gets two emails for one request on one UTC day across reminders and nudges (SC-010), and nothing is sent to confirmed, suspended or no-access members, for closed requests, or with a switch off

### Implementation for User Story 3

- [X] T062 [US3] Add `linkUrl(member, team)` (team URL plus `/acknowledge/<token>`, no query parameters) and `checkLinkRateLimit(tokenHash)` (per-token counter in `Redis.ephemeralClient`, limit from acknowledge-page.md) to `server/models/helpers/AcknowledgementHelper.ts`, with tests
- [X] T063 [P] [US3] Create server-rendered page components in `server/routes/acknowledge/` (`Layout.tsx`, `InactivePage.tsx`, `ConfirmPage.tsx`, `ConfirmedPage.tsx`, `RateLimitedPage.tsx`) with the content and order in acknowledge-page.md: inline styles only, no scripts, no workspace links other than **Open policy**, text rendered with `DocumentHelper.toHTML` from the version snapshot with attachment images rewritten to short-lived signed URLs (R5), and a form with hidden `documentId` and `versionId`, the name field when required, and one submit button
- [X] T064 [US3] Create `server/routes/acknowledge.ts` with `GET` and `POST /acknowledge/:token` and mount it in `server/routes/index.ts` before the app catch-all: no auth middleware and no cookie read or set, per-IP `rateLimiter` plus the per-token limit, lookup only through `AcknowledgementMember.findByLinkToken`, one shared "is active" check (request open, `isEnabled`, user active, in audience, can read), GET finds or creates the version and renders, POST calls `acknowledgementConfirmer` with the `email` origin and the addressee as the user, and every response carries the headers in acknowledge-page.md (depends on T062, T063)
- [X] T065 [US3] Update `server/emails/templates/AcknowledgementRequestEmail.tsx` (and its test) to add the **Acknowledge** button with the personal link and the footer sentence that the link is personal and records an acknowledgement in the recipient's name (FR-020, FR-026), building the link inside `beforeSend` and never logging it
- [X] T066 [US3] Send the first email from `server/queues/tasks/AcknowledgementAudienceSyncTask.ts` to each newly added member through `claimDailyEmail`, scheduled after the batch commits with non-fatal scheduling, and extend its test to assert one first email per added member and none on a retry
- [X] T067 [US3] Create `server/queues/tasks/AcknowledgementReminderTask.ts` as an hourly `CronTask`: select open requests whose computed slot (shared helper, T008) fell in the last 24 hours and differs from `AcknowledgementRequest.lastReminderSlot`, skip workspaces where `isEnabled` is false, claim and schedule `reminder` or `overdue` emails for outstanding members in batches, and store the slot (R10)
- [X] T068 [US3] Create inbox notifications for `NotificationEventType.AcknowledgementRequested` in `server/queues/processors/NotificationsProcessor.ts` when a person is added to an audience (linking to the document, app and chat channels following the person's settings, email channel suppressed because T065 owns it, R11), with a case in `server/queues/processors/NotificationsProcessor.test.ts`

**Checkpoint**: User Stories 1 to 3 work. Quickstart Scenario 3 passes

---

## Phase 6: User Story 4 - Evidence export for auditors (Priority: P4)

**Goal**: An owner exports a ZIP with `acknowledgements.csv`, `policy.pdf` and the text of every acknowledged version, delivered by email and downloadable only by them while they may still export.

**Independent Test**: One person confirms, the document is edited, a second person confirms. Export and verify the two rows reference different versions and the archive contains both texts (quickstart Scenario 4).

### Tests for User Story 4

- [X] T069 [P] [US4] Write `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts`: the archive matches the single-document layout in export.md; the CSV has the preamble rows, the columns in order, one row per current-round member ordered by name then email, statuses and method labels as specified, name and email from the response when one exists, cells starting with `=`, `+`, `-` or `@` prefixed with `'`, and no device details; two responses on different texts produce two `version_id` values and both `versions/<id>.md` and `.html` pairs (SC-005)
- [X] T070 [P] [US4] Write `server/utils/PolicyPdfRenderer.test.ts`: output starts with the PDF header, renders headings, paragraphs, lists, tables and code blocks without throwing, and renders unsupported nodes as labelled placeholders
- [X] T071 [P] [US4] Write `server/policies/fileOperation.test.ts` (new file) and extend `server/routes/api/fileOperations/fileOperations.test.ts`: for the evidence format, `info` and `redirect` succeed only for the creator while they pass `export` on the request, and are refused for another owner, a workspace admin, and the creator after losing edit access; `list` omits other users' evidence exports; an admin can delete one; existing export formats behave exactly as before

### Implementation for User Story 4

- [X] T072 [US4] Add the dependency with `yarn add pdfkit` and `yarn add -D @types/pdfkit`, committing `package.json` and `yarn.lock` (plan Complexity Tracking, R17)
- [X] T073 [P] [US4] Add `FileOperationFormat.AcknowledgementEvidence` and `FileOperationOptions.acknowledgementRequestId` in `shared/types/fileOperations.ts` as defined in data-model.md "`file_operations`", add a create variant for evidence exports to `server/models/FileOperation.ts`, and if `file_operations.format` is a database enum add a migration for the new value (data-model.md "Migration order" step 4)
- [X] T074 [US4] Change `server/policies/fileOperation.ts` so that for the evidence format `read` requires the actor to be the creator and to pass `export` on the request, with no admin branch, while `delete` stays available to admins, and filter the format out of other users' results in `fileOperations.list` in `server/routes/api/fileOperations/fileOperations.ts` (R16)
- [X] T075 [US4] Create `server/utils/PolicyPdfRenderer.ts` on `pdfkit` behind a `render(document): Promise<Buffer>` interface: title, workspace name, export time, page numbers, and the node types and placeholders listed in R17
- [X] T076 [P] [US4] Create `server/emails/templates/AcknowledgementExportEmail.tsx` with the subject and body in acknowledge-page.md "Export ready", always sent to the person who started the export, linking to the signed-in download
- [X] T077 [US4] Create `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts` and dispatch it for the evidence format from `server/queues/processors/FileOperationCreatedProcessor.ts`: stream members and responses in batches, write `acknowledgements.csv` (UTF-8 with BOM, RFC 4180, CRLF, formula-prefix escaping), `policy.pdf` and `versions/<versionId>.md` and `.html` into a `yazl` archive named as in export.md, upload it through the existing file operation storage path, and send `AcknowledgementExportEmail` on success (depends on T073, T075, T076)
- [X] T078 [US4] Add the `export` schema and route to `server/routes/api/acknowledgementRequests/`: authorize `export`, create the file operation with `documentId` and the request id in options, write the `acknowledgementRequests.export` audit event, return `{ fileOperation }`, available for open and closed requests and when only the workspace setting is off
- [X] T079 [US4] Add an **Export evidence** action to `app/actions/definitions/acknowledgements.tsx` and a button in `app/scenes/Document/components/Acknowledgements/Report.tsx`, calling a new `export` method on `app/stores/AcknowledgementRequestsStore.ts` and showing a toast that the export will arrive by email

**Checkpoint**: User Stories 1 to 4 work. Quickstart Scenario 4 steps 1 to 3 pass

---

## Phase 7: User Story 5 - Record in-person briefings (Priority: P5)

**Goal**: A group manager records in-person acknowledgements for current members of groups they manage, by ticking a list or uploading a CSV sign-in sheet. Each recorded person is told.

**Independent Test**: As a manager of a group in the audience, record two members and verify both show as in person with the recorder and date. An attempt to record someone outside the manager's groups is rejected (quickstart Scenario 5).

### Tests for User Story 5

- [X] T080 [P] [US5] Write `server/commands/acknowledgementInPersonRecorder.test.ts`: the recordable set is current members of groups the actor manages, in the audience, excluding the actor and suspended or deleted users, identical for group, named and Everyone audiences; workspace admins are not managers of every group (R13); entries are skipped with `self`, `not_recordable`, `invalid_date` (future, or before the round started), `duplicate_row` and `already_confirmed`, leaving an existing response unchanged; responses carry the recorder, briefing date, recorder's device and `AcknowledgementResponse.deviceOf`; a sheet above `AcknowledgementValidation.maxSheetRows`, without an `email` column, uploaded by someone else or with the wrong preset is rejected whole with nothing recorded; an unknown address and an address outside the manager's groups give the same reason
- [X] T081 [P] [US5] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `recordable` and `record_in_person`: authorization, `recordable` returns only the manager's recordable people with status (FR-034), supplying both `entries` and `attachmentId` is a validation error, the result shape and row numbers match api.md, and each recorded person gets a notification and the recorded email

### Implementation for User Story 5

- [X] T082 [P] [US5] Add `AttachmentPreset.AcknowledgementSheet` in `shared/types/attachments.ts`, its settings (private ACL, CSV content types, size limit and one-day expiry from R13) in `server/models/helpers/AttachmentHelper.ts`, and accept the preset in `server/routes/api/attachments/schema.ts`
- [X] T083 [US5] Create `server/commands/acknowledgementInPersonRecorder.ts`: compute the recordable set, accept `entries` or a sheet attachment, verify the attachment's owner, team and preset, parse it as a stream with `@fast-csv/parse` stopping at the row limit, match emails case-insensitively and exactly against the recordable set only, validate dates with the shared helper, snapshot the current text, insert responses through `AcknowledgementResponse.createOnce` filling `AcknowledgementResponse.recordedById`, `AcknowledgementResponse.recordedByName`, `AcknowledgementResponse.briefedOn` and `AcknowledgementResponse.deviceOf` as defined in data-model.md, update member caches, write one `acknowledgementRequests.record_in_person` audit event per person, delete the attachment afterwards, and return `{ recorded, skipped }`
- [X] T084 [P] [US5] Create `server/emails/templates/AcknowledgementRecordedEmail.tsx` with the subject and body in acknowledge-page.md "Recorded in person", with no Acknowledge link
- [X] T085 [US5] Create inbox notifications for `NotificationEventType.AcknowledgementRecordedInPerson` in `server/queues/processors/NotificationsProcessor.ts` and always send `AcknowledgementRecordedEmail` to the recorded person (FR-037, R11), with a case in `server/queues/processors/NotificationsProcessor.test.ts`
- [X] T086 [US5] Add the `recordable` and `record_in_person` schemas and routes to `server/routes/api/acknowledgementRequests/` per api.md, using the report row presenter filtered to the manager's recordable set
- [X] T087 [US5] Create `app/components/AcknowledgementRecordDialog.tsx` (tick list of recordable people with status, optional briefing date, CSV upload through the attachment flow with the new preset, result summary listing skipped rows with reasons), add `fetchRecordable` and `recordInPerson` to `app/stores/AcknowledgementRequestsStore.ts`, add a **Record in person** action to `app/actions/definitions/acknowledgements.tsx`, and show it in `app/scenes/Document/components/Acknowledgements/Report.tsx`, which for a manager without `readReport` lists only their recordable people

**Checkpoint**: User Stories 1 to 5 work. Quickstart Scenario 5 passes

---

## Phase 8: User Story 6 - Manage a request through its life (Priority: P6)

**Goal**: Owners change the audience, due date and message, ask everyone again, close and withdraw. Requests close on their own, and the audience follows groups and workspace membership.

**Independent Test**: On a request with confirmations, edit the document (nothing resets), ask everyone again (everyone outstanding, earlier responses kept), close it (banner and reminders stop, report stays), and withdraw another request that has responses (hidden from normal views, responses retrievable by an admin) (quickstart Scenario 7).

### Tests for User Story 6

- [X] T088 [P] [US6] Write `server/commands/acknowledgementRequestUpdater.test.ts`: audience additions create members, grants and first emails; removals delete unresponded members with their request-created membership (unless they have other access) and set `AcknowledgementMember.removedAt` on responded members; past due dates are refused; `ask_again` with the current `expectedRound` starts exactly one round under concurrent calls, returns the request unchanged when already advanced, and `409 round_mismatch` otherwise, clears `AcknowledgementMember.lastEmailedOn` and `AcknowledgementRequest.lastReminderSlot`, and keeps earlier responses; `close` sets state, reason and inactive covered documents, keeps grants, removes unreferenced versions and lets a new request start; `withdraw` hard-deletes a request with no responses and its grants, and keeps a request with responses as `withdrawn` with responses and versions unchanged (SC-006)
- [X] T089 [P] [US6] Write `server/queues/processors/AcknowledgementAudienceProcessor.test.ts`: `groups.add_user` adds the person with a grant only if the creator still has `manageUsers`; `groups.remove_user` and `groups.delete` remove the source and then the row or keep it per `AcknowledgementMember.hasResponded`, unless another source remains; `users.create` and `users.invite_accepted` add to Everyone requests; `users.suspend` changes no row; `documents.archive` and `documents.delete` close the request with the matching `AcknowledgementRequest.closeReason`
- [X] T090 [P] [US6] Write `server/queues/tasks/AcknowledgementAutoCloseTask.test.ts`: a request past its due date by `AcknowledgementValidation.autoCloseDays` is closed with reason `expired` and no actor, and a newer one is left open
- [X] T091 [P] [US6] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` for `update`, `ask_again`, `close` and `withdraw`: authorization for owners and admins, `request_not_open`, `requireTypedName` and `includeChildDocuments` are not accepted by `update`, a withdrawn request is absent from `info`, `list` by document and `toConfirm` and is returned by `list` with `state: "withdrawn"` to admins only, editing a covered document changes no response and starts no round (FR-039), and after closing the Acknowledge link is inactive

### Implementation for User Story 6

- [X] T092 [US6] Extend `server/commands/acknowledgementAudienceSyncer.ts` (and its test) with source removal and reconciliation: drop a source from `AcknowledgementMember.sources` by replacing the array, and when no source remains delete the row and its request-created membership if `AcknowledgementMember.hasResponded` is false, otherwise set `AcknowledgementMember.removedAt` (data-model.md "AcknowledgementMember" rules, FR-012)
- [X] T093 [US6] Create `server/commands/acknowledgementRequestUpdater.ts` with `update` (audience diff through the syncer, due date, message, replacing array attributes), `askAgain`, `close` and `withdraw`, each implementing its row in data-model.md "State transitions": lock the request with `LOCK.NO_KEY_UPDATE` and `lock.of` the request model, write the audit event in the transaction, and schedule emails and progress events from `afterCommit`
- [X] T094 [US6] Add the `update`, `ask_again`, `close` and `withdraw` schemas and routes to `server/routes/api/acknowledgementRequests/` per api.md (`close` and `withdraw` are not marked *W*), and add `state: "withdrawn"` for workspace admins to `list`
- [X] T095 [P] [US6] Create `server/queues/tasks/AcknowledgementAutoCloseTask.ts` as a daily `CronTask` that closes open requests past `AcknowledgementRequest.dueAt` by `AcknowledgementValidation.autoCloseDays` through the updater with reason `expired`
- [X] T096 [US6] Create `server/queues/processors/AcknowledgementAudienceProcessor.ts` handling the events in the R9 table for single-document requests (group add, remove and delete, user create and invite accepted, document archive and delete), calling the syncer and updater, sending the first email to added people, and doing nothing while `isEnabled` is false except closing on archive or delete
- [X] T097 [US6] Add **Edit request**, **Ask everyone again**, **Close request** and **Withdraw request** actions to `app/actions/definitions/acknowledgements.tsx` with confirmation dialogs, a manage menu in `app/scenes/Document/components/Acknowledgements/Report.tsx`, an edit mode for `app/components/AcknowledgementRequestDialog/index.tsx` (audience, due date, message, with the typed-name and pack options read-only), and `update`, `askAgain` (sending `expectedRound`), `close` and `withdraw` methods on `app/stores/AcknowledgementRequestsStore.ts`

**Checkpoint**: User Stories 1 to 6 work. Quickstart Scenario 7 passes

---

## Phase 9: User Story 7 - Policy packs (Priority: P7)

**Goal**: A request can cover a document and its nested documents. Each is confirmed separately, overall status needs all of them, and progress is shown per pack.

**Independent Test**: Start a pack request on a document with three published nested documents, confirm two as an audience member and verify they are still outstanding, then confirm the rest and verify they are confirmed (quickstart Scenario 8).

### Tests for User Story 7

- [X] T098 [P] [US7] Extend `server/commands/acknowledgementRequestCreator.test.ts` and `server/commands/acknowledgementConfirmer.test.ts` for packs: the covered set is the document plus published, non-archived descendants the creator can update that no other open request covers, ordered by `AcknowledgementDocument.position`; a set above `AcknowledgementValidation.maxPackDocuments` is refused with `pack_too_large`; grants are decided per covered document (SC-008); a member is confirmed only after a response for every required document; `viewer.documentsConfirmed`, `documentsRequired` and `nextDocumentId` are correct after each confirm
- [X] T099 [P] [US7] Extend `server/queues/processors/AcknowledgementAudienceProcessor.test.ts`, `server/commands/acknowledgementRequestUpdater.test.ts`, `server/routes/acknowledge.test.ts` and `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts` for packs: a nested document archived, deleted or moved out mid-round gets `AcknowledgementDocument.removedInRound`, stops being required and keeps its responses; a document added mid-round is required only from the next round (`AcknowledgementDocument.addedInRound`); the page lists covered documents and confirms one at a time; the export has the pack columns, one row per person and document, and `documents/<n>-<slug>/policy.pdf`

### Implementation for User Story 7

- [X] T100 [US7] Add `resolveCoveredDocuments(document, actor)` to `server/models/helpers/AcknowledgementHelper.ts` (and its test) per R15, using `Document.findAllChildDocumentIds`, returning covered documents in tree order and excluded documents with a reason limited to ones the actor can read
- [X] T101 [US7] Update `server/commands/acknowledgementRequestCreator.ts` to write one `AcknowledgementDocument` row per covered document when `AcknowledgementRequest.includeChildDocuments` is set, enforce `AcknowledgementValidation.maxPackDocuments`, and apply the `accessMode` rule per document, and update `audience_preview` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` to return per-document entries and `excludedDocuments`
- [X] T102 [US7] Update `server/commands/acknowledgementAudienceSyncer.ts` to grant per covered document, `server/presenters/acknowledgementRequest.ts` to fill `documents` and the viewer's per-document fields and presented versions for every covered document they can read, and `server/presenters/acknowledgementReportRow.ts` to return one response slot per covered document of the round
- [X] T103 [US7] Update `server/commands/acknowledgementRequestUpdater.ts` so `askAgain` refreshes the covered set (new rows with `AcknowledgementDocument.addedInRound` set to the new round), and `server/queues/processors/AcknowledgementAudienceProcessor.ts` so `documents.archive`, `documents.delete` and `documents.move` of a nested document set `AcknowledgementDocument.removedInRound` and `AcknowledgementDocument.active` and recompute affected members' confirmed cache
- [X] T104 [US7] Update `server/commands/acknowledgementInPersonRecorder.ts` so one save records every active covered document for the person (R13), with a test case in its test file
- [X] T105 [US7] Update `server/routes/acknowledge.ts` and `server/routes/acknowledge/ConfirmPage.tsx` and `ConfirmedPage.tsx` for packs: list of covered documents with status and the "n of m documents confirmed" count, one document's text at a time, and the next unconfirmed document offered after each confirm
- [X] T106 [US7] Update `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts` for the pack layout in export.md: `overall_status`, `document_title` and `document_id` columns, one row per person and covered document, and a `policy.pdf` per covered document under `documents/`
- [X] T107 [US7] Update the client for packs: a "cover nested documents" option in `app/components/AcknowledgementRequestDialog/index.tsx` stating how many documents are covered and listing those left out with reasons, "3 of 13 documents confirmed" with a link to the next unconfirmed document in `app/scenes/Document/components/AcknowledgementBanner.tsx` on every covered document, and per-document status in `app/scenes/Document/components/Acknowledgements/ReportRow.tsx`

**Checkpoint**: User Stories 1 to 7 work. Quickstart Scenario 8 passes

---

## Phase 10: User Story 8 - Workspace controls and access for assistants (Priority: P8)

**Goal**: Admins switch the feature per workspace, see every lifecycle action in the audit log, and can open, close and withdraw any request without gaining access to document text. Assistant tools list, read and confirm under the same rules as the API.

**Independent Test**: Turn the feature off and verify banners, lists, reminders and email links stop while data remains, turn it on and verify everything returns, and verify each lifecycle action appears in the audit log (quickstart Scenario 9).

### Tests for User Story 8

- [X] T108 [P] [US8] Write `server/mcp/tools/acknowledgements.test.ts`: `list_acknowledgement_requests` returns the caller's own outstanding requests; `get_acknowledgement_request` returns the same data as `info` for that user plus Markdown text and `versionId` only for documents an outstanding member can read, and no other person's data for a non-owner (SC-007); `confirm_acknowledgement` refuses a missing typed name and a stale version and leaves no response, is idempotent, and stores method `integration`; tools are not registered without the matching scope or with the feature off
- [X] T109 [P] [US8] Extend `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/teams/teams.test.ts`: only admins can set `preferences.acknowledgements`; with the workspace setting off, *W* routes return `403`, `toConfirm` is empty, and `responses` and `export` still work for owners and admins, with no rows removed; turning it back on does not send reminder slots that passed; each of create, update, confirm, record in person, ask again, close, withdraw and export writes its audit event with the actor and, for confirmations, the method, and no event contains policy text, the message, a typed name, an email address or a link token (FR-053); an admin without document access can read the report, close and withdraw, and is refused `version`, `export` and any payload containing text or an excerpt (FR-044); a response made with an API key has method `integration`

### Implementation for User Story 8

- [X] T110 [US8] Accept `preferences.acknowledgements` in `server/routes/api/teams/schema.ts` and add an admin-only switch to `app/scenes/Settings/Security.tsx`, shown only when the plan feature and the installation switch are on, with a description stating that turning it off keeps all data
- [X] T111 [US8] Create `server/mcp/tools/acknowledgements.ts` with the three tools in realtime-and-mcp.md, each calling the same command and presenter as its API route through `buildAPIContext`, gated with `AuthenticationHelper.canAccess` and `AcknowledgementHelper.isEnabled`, with the annotations and description wording required for `confirm_acknowledgement` (R20), and register them in `server/mcp/index.ts`
- [X] T112 [P] [US8] Add rows for the two notification types to `app/scenes/Settings/Notifications.tsx` with the email toggle disabled and a one-line explanation (R11), and make the server-side settings helper in `server/models/helpers/NotificationSettingsHelper.ts` ignore the email channel for them
- [X] T113 [US8] Fix every gap T109 exposes in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, `server/presenters/acknowledgementRequest.ts` and `server/policies/acknowledgementRequest.ts`: admin paths that work without document access and never return text, missing audit events or extra `data` keys, and *W* gating, and confirm the new event names are returned by `events.list` with `auditLog: true`

**Checkpoint**: All user stories work. Quickstart Scenario 9 passes

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories, and final validation

- [X] T114 [P] Complete the privacy walk in `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` so it enumerates every route registered on the router (failing when a new route is added without a case) and asserts, as a non-owner reader, that no other person's name, email, status, response, typed name or device details is returned (SC-007)
- [X] T115 [P] Add evidence-survival cases to `server/models/AcknowledgementResponse.test.ts`: after a document edit, request close, withdraw, document archive, permanent document deletion (`documentPermanentDeleter`), and user deletion, every response and its version text is still present and unchanged, with name and email readable (SC-005, SC-006, FR-048)
- [X] T116 [P] Add access cases to `server/commands/acknowledgementAudienceSyncer.test.ts` covering every path that can create a membership (create, update, group join, workspace join, new round, each document of a pack) with a requester who lacks `manageUsers`, asserting no `UserMembership` row is created (SC-008)
- [X] T117 Review all new and changed files against `AGENTS.md`: JSDoc on every exported function and class, class member order, named exports, no type assertions or `any`, array and JSON attributes replaced not mutated, `afterCommit` scheduling, `Redis.ephemeralClient` for limits and debounce, stable props for `ReportRow`, and no hand-added translation strings in `shared/i18n/locales/`
- [X] T118 Run `yarn tsc`, `yarn lint` and `yarn format`, then each test file listed under "Automated checks" in `specs/001-policy-acknowledgements/quickstart.md`, and fix every failure
- [ ] T119 Run Scenarios 1 to 9 of `specs/001-policy-acknowledgements/quickstart.md` against a local instance, and its "Scale checks" table (10,000-person audience, progress within 5 seconds, export within 10 minutes, 1,000 emails link-scanned with zero responses, one email per person per day), recording any failure as a fix before completion

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **User Stories (Phases 3 to 10)**: All depend on Foundational. See the story table for dependencies between stories
- **Polish (Phase 11)**: Depends on the stories being delivered. T114 to T116 need all eight for full coverage

### User Story Dependencies

| Story | Depends on | Why |
|---|---|---|
| US1 (P1) | Foundational | None on other stories |
| US2 (P2) | US1 | Reports on requests and responses created in US1. Extends the US1 store, banner and router |
| US3 (P3) | US1, US2 | Uses the confirm command (T035) and the email template and daily claim built for Nudge (T052, T053) |
| US4 (P4) | US1, US2 | Exports responses. Adds a button to the Report (T058) |
| US5 (P5) | US1, US2 | Records through `createOnce` and the report row presenter (T050). Dialog opens from the Report |
| US6 (P6) | US1, US2, US3 | Extends the syncer (T032). First emails for added people and new rounds use T065 and T066 |
| US7 (P7) | US1 to US6 | Extends the creator, confirmer, syncer, updater, processor, recorder, page and export |
| US8 (P8) | US1 to US6 | Tests and gates the routes of every earlier story. Tools wrap US1 routes. US7 is not required |

The stories are sequential in priority order because each one extends files of the earlier ones. US4 and US5 are independent of each other and can be built in parallel after US2. US8's tools (T108, T111) and settings (T110, T112) can start after US1.

### Within Each User Story

- Tests are written before or with the code they cover and pass at the checkpoint
- Server order: helper, commands, presenters, schema, routes
- Client order: models, store, routes, actions, components
- Tasks without [P] in the same story touch a shared file or depend on the task before them. Do them in ID order

### Parallel Opportunities

- **Setup**: T002 to T007 after T001
- **Foundational**: T012 to T017 (six model files) together after T009 to T011. T020 and T021 together after T018 and T019, then T022 and T023 together
- **Each story**: all of its test tasks together. Then the implementation tasks marked [P]
- **Across stories**: US4 and US5 by different developers after US2. Server and client halves of any story by different developers once the contract in api.md is fixed

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "Write server/commands/acknowledgementRequestCreator.test.ts"                      # T026
Task: "Write server/commands/acknowledgementConfirmer.test.ts"                           # T027
Task: "Write acknowledgementAudienceSyncer.test.ts and AcknowledgementAudienceSyncTask.test.ts"  # T028
Task: "Write server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts"  # T029
Task: "Write app/stores/AcknowledgementRequestsStore.test.ts"                            # T030

# Independent implementation files, together, while T031 to T035 proceed in order:
Task: "Create server/presenters/acknowledgementRequest.ts and acknowledgementResponse.ts" # T036
Task: "Clear the membership marker in documents.ts and userMemberships.ts"                # T039
Task: "Create app/models/AcknowledgementRequest.ts and AcknowledgementResponse.ts"        # T040
```

## Parallel Example: Foundational models

```bash
Task: "Create server/models/AcknowledgementRequest.ts"    # T012
Task: "Create server/models/AcknowledgementRound.ts"      # T013
Task: "Create server/models/AcknowledgementDocument.ts"   # T014
Task: "Create server/models/AcknowledgementMember.ts"     # T015
Task: "Create server/models/AcknowledgementVersion.ts"    # T016
Task: "Create server/models/AcknowledgementResponse.ts"   # T017
```

## Parallel Example: User Stories 4 and 5 after User Story 2

```bash
# Developer A, User Story 4:
Task: "Write ExportAcknowledgementEvidenceTask.test.ts"   # T069
Task: "Write PolicyPdfRenderer.test.ts"                   # T070
Task: "Extend fileOperation policy and route tests"       # T071

# Developer B, User Story 5:
Task: "Write acknowledgementInPersonRecorder.test.ts"     # T080
Task: "Add AttachmentPreset.AcknowledgementSheet"         # T082
Task: "Create AcknowledgementRecordedEmail.tsx"           # T084
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001 to T008)
2. Complete Phase 2: Foundational (T009 to T025)
3. Complete Phase 3: User Story 1 (T026 to T046)
4. **Stop and validate**: quickstart Scenario 1, and Scenario 6 steps 1 and 3
5. Demo internally. The MVP has no emails, no report and no way to close a request, so it is not ready for design partners

### Incremental Delivery

1. Setup and Foundational: schema, guards, gate and policy in place
2. US1: request and confirm in the app (MVP)
3. US2: Report, privacy guarantees, live progress, Nudge. First increment an owner can run a real request with
4. US3: email link and reminders. First increment suitable for frontline design partners
5. US4: evidence export. Needed for the auditor acceptance criterion (SC-012)
6. US5: in-person recording
7. US6: lifecycle. Required before any request outlives its first cycle
8. US7: policy packs
9. US8: workspace switch, assistant tools, audit and admin verification. Required for general availability
10. Polish: cross-story guarantees and quickstart validation

### Parallel Team Strategy

1. The team completes Setup and Foundational together, splitting the six models
2. US1: one developer on the server (T031 to T039), one on the client (T040 to T046)
3. After US2: one developer on US3, one on US4, one on US5
4. US6, then US7, with US8's tools and settings built alongside

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- The [Story] label maps a task to its user story for traceability
- Verify each story at its checkpoint before starting the next
- Commit after each task or logical group
- `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, its `schema.ts` and its test file, `server/models/helpers/AcknowledgementHelper.ts`, `app/stores/AcknowledgementRequestsStore.ts` and `app/actions/definitions/acknowledgements.tsx` are extended by most stories. Tasks that touch them are never marked [P] against each other within a story

### Decisions made while generating tasks

Nobody was available to answer questions. These choices were made here and can be overruled in review.

| # | Decision | Reason |
|---|---|---|
| 1 | Test tasks are included. | plan.md names a collocated test for most modules, R24 defines the priority tests and `AGENTS.md` requires them. Strict test-first order was not requested, so tests may be written with the code. |
| 2 | The feature gate, the complete policy, all audit event names and the immutability guards are in Setup and Foundational, not in US8. | plan.md "Design outline by user story" says they are built with story 1 because every later story depends on them. US8 exposes the workspace switch and verifies the rest. |
| 3 | `AcknowledgementRequestEmail` and the one-per-day claim are built in US2 for Nudge, with the **Open policy** button only. US3 adds the personal **Acknowledge** link, the first email, reminders and the inbox notification. | plan.md puts Nudge in story 2 and the email in story 3, but Nudge needs an email to send. Until US3 the email does not yet meet FR-020, which is acceptable for an internal increment only. |
| 4 | The link token derivation lives on the `AcknowledgementMember` model (T015), not in the server helper. | The link columns are required when a member row is created, which happens in US1, before the email story. It also avoids a model-to-helper import cycle. The helper builds the URL (T062). |
| 5 | `acknowledgementRequests.version` is built in US2. | The Report is the first surface that shows which version a person acknowledged. |
| 6 | Pack behaviour is added in US7 as extensions to US1 to US6 files. US1 always writes exactly one covered-document row. | Keeps the MVP small while using the final schema from the start. |
| 7 | The constitution file is still the unfilled template, so no constitution gates were applied. `AGENTS.md` was used in its place, as in plan.md. | Ratifying a constitution is a separate Spec Kit step. |
| 8 | `teamPermanentDeleter` is updated in Foundational (T025). | Once the tables hold rows, their restrict foreign keys would otherwise block workspace deletion. |
