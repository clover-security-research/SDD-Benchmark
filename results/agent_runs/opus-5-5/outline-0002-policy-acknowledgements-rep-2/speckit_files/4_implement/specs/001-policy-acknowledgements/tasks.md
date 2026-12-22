---

description: "Task list for implementing Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, email-link.md, evidence-export.md, realtime-mcp-email.md), quickstart.md

**Tests**: Included. The spec itself does not ask for TDD. However, plan.md lists a collocated `*.test.ts` for every critical file, quickstart.md says "each scenario below maps to at least one test case named after its scenario id", and `AGENTS.md` requires collocated tests with concurrency checks in separate transactions. Decision (made without stakeholder input): test tasks are generated per story, named after the quickstart scenario ids (Q1–Q27). Write them before the implementation tasks in each story and confirm they fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Story phases follow the delivery order in plan.md: US1, US2 and US3 (P1), then US7, US5 and US4 (P2), then US6 (P3). US7 comes before US5 and US4 because the US5 group-join processor and withdraw reuse the US7 access helper.

**Citations**: `data-model.md` is the canonical source for column types, nullability, enums and validation rules. Tasks cite fields as `data-model.md` `Entity.field` and do not restate the constraints. Each task states only the constraints it adds or narrows.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Include exact file paths in descriptions

## Path Conventions

Web-application monorepo (plan.md "Project Structure"): `server/`, `app/`, `shared/` at the repository root. Tests are collocated `*.test.ts` files next to the code. No new test directories. Server test files that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`. Run single files with `yarn test <path>`.

General rules for every task (from `AGENTS.md` and plan.md gates G1–G18): strict TypeScript with no `any` and no `as`/`!` where avoidable, interfaces for object shapes, named exports, and JSDoc on every exported member. Use transactions for multi-table writes and schedule background work from `afterCommit` without failing the commit. Replace array and JSON attributes instead of mutating them. Use `LOCK.NO_KEY_UPDATE` with `lock.of`. Write UI strings in US English through `t()` and do not edit translation files manually. Do not create new `.md` files outside `specs/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the dependency, environment switch and shared enums that every later phase imports

- [X] T001 Add the `pdfkit` dependency and the `@types/pdfkit` dev dependency with `yarn add pdfkit` / `yarn add -D @types/pdfkit`, updating `package.json` and `yarn.lock` (research R17)
- [X] T002 [P] Add `POLICY_ACKNOWLEDGEMENTS_ENABLED` (boolean, default `true`) to `server/env.ts` with JSDoc, and expose it as a public value in `shared/env.ts` (research R2, FR-049)
- [X] T003 [P] Create `shared/types/acknowledgements.ts` with string enums and JSDoc, and re-export it from `shared/types/index.ts`: `AcknowledgementMethod` for `data-model.md` `AcknowledgementResponse.method`, `AcknowledgementRequestState` for `data-model.md` `AcknowledgementRequest.state`, `AcknowledgementClosedReason` for `data-model.md` `AcknowledgementRequest.closedReason`, `AcknowledgementRemovedReason` for `data-model.md` `AcknowledgementAudienceMember.removedReason`, `AcknowledgementGrantKeptReason` for `data-model.md` `AcknowledgementAccessGrant.keptReason`, `AcknowledgementDeliveryKind` for `data-model.md` `AcknowledgementDelivery.kind`, `AcknowledgementReportStatus` (`confirmed`, `outstanding`, `overdue`, `left`, `no_access` per contracts/api.md `acknowledgementRequests.report`) and `AcknowledgementSkipReason` (the `SkipReason` union in contracts/api.md)
- [X] T004 [P] Add `TeamPreference.PolicyAcknowledgements` to `shared/types/team.ts` (the `TeamPreference` enum and the `TeamPreferences` type), and set its default to `true` in `TeamPreferenceDefaults` in `shared/constants.ts`, per `data-model.md` §9 `TeamPreference.PolicyAcknowledgements`
- [X] T005 [P] Add `PlanFeature.PolicyAcknowledgements` to `shared/types/plans.ts` so Business and Enterprise get it, without adding it to the Community plan (research R2, FR-049)
- [X] T006 [P] Add `NotificationEventType.RequestAcknowledgement = "acknowledgement_requests.create"` (default on) to `shared/types/notifications.ts`, including the notification-settings defaults map, per `data-model.md` §9 `NotificationEventType.RequestAcknowledgement`
- [X] T007 [P] Add `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"` and extend the `FileOperationOptions` type with an optional `acknowledgementRequestId` in `shared/types/fileOperations.ts`, per `data-model.md` §8 `FileOperation.format` and `FileOperation.options`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, availability, version fingerprinting, policies, the aggregate presenter, router shells and client store, which every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T008 Generate the migration with `yarn sequelize migration:create --name=create-acknowledgements` in `server/migrations/`, and create the seven tables `acknowledgement_requests`, `acknowledgement_rounds`, `acknowledgement_audience_members`, `acknowledgement_access_grants`, `acknowledgement_document_versions`, `acknowledgement_responses` and `acknowledgement_deliveries`. Every column, FK action (`teamId` CASCADE, users/documents SET NULL, `AcknowledgementResponse.versionId` RESTRICT, `AcknowledgementDelivery.userId` CASCADE) and index must match `data-model.md` §1–§7, including the partial unique index on `AcknowledgementRequest.documentId` WHERE `state = 'open'`, the GIN index on `AcknowledgementRequest.audienceGroupIds`, `UNIQUE (requestId, number)` on rounds, `UNIQUE (requestId, userId)` on audience members, `UNIQUE (documentId, fingerprint)` on versions, `UNIQUE (requestId, round, userId, documentId)` on responses, and both delivery unique indexes (the second is partial, WHERE `kind IN ('reminder','nudge')`). Write a `down` that drops the tables in reverse dependency order
- [X] T009 [P] Generate the migration with `yarn sequelize migration:create --name=add-acknowledgement-to-notifications` in `server/migrations/`, adding the nullable `notifications.acknowledgementRequestId` column (FK `acknowledgement_requests` ON DELETE SET NULL) per `data-model.md` §9 `Notification.acknowledgementRequestId`
- [X] T010 [P] Create the `AcknowledgementRequest` model (`IdModel`, not paranoid) in `server/models/AcknowledgementRequest.ts` with the columns `data-model.md` `AcknowledgementRequest.id`, `AcknowledgementRequest.teamId`, `AcknowledgementRequest.documentId`, `AcknowledgementRequest.documentTitle`, `AcknowledgementRequest.createdById`, `AcknowledgementRequest.createdByName`, `AcknowledgementRequest.audienceEveryone`, `AcknowledgementRequest.audienceGroupIds`, `AcknowledgementRequest.audienceUserIds`, `AcknowledgementRequest.message`, `AcknowledgementRequest.requireTypedName`, `AcknowledgementRequest.includeNestedDocuments`, `AcknowledgementRequest.dueAt`, `AcknowledgementRequest.currentRound`, `AcknowledgementRequest.state`, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.closedById`, `AcknowledgementRequest.closedReason`, `AcknowledgementRequest.withdrawnAt` and `AcknowledgementRequest.withdrawnById`. Add `BelongsTo` associations (team, document, createdBy, closedBy, withdrawnBy), `HasMany` associations (rounds, audienceMembers, responses, deliveries, accessGrants), model validators per `data-model.md` §1 "Validation", and the `isOpen` and `isOverdue` getters per `data-model.md` §1 "Derived values"
- [X] T011 [P] Create the `AcknowledgementRound` model in `server/models/AcknowledgementRound.ts` with `data-model.md` `AcknowledgementRound.id`, `AcknowledgementRound.teamId`, `AcknowledgementRound.requestId`, `AcknowledgementRound.number`, `AcknowledgementRound.documentIds`, `AcknowledgementRound.startedAt` and `AcknowledgementRound.startedById`, plus a `@BeforeUpdate` hook that throws (rows are immutable, `data-model.md` §2 Rules)
- [X] T012 [P] Create the `AcknowledgementAudienceMember` model in `server/models/AcknowledgementAudienceMember.ts` with `data-model.md` `AcknowledgementAudienceMember.id`, `AcknowledgementAudienceMember.teamId`, `AcknowledgementAudienceMember.requestId`, `AcknowledgementAudienceMember.userId`, `AcknowledgementAudienceMember.userName`, `AcknowledgementAudienceMember.userEmail`, `AcknowledgementAudienceMember.sources`, `AcknowledgementAudienceMember.addedAt`, `AcknowledgementAudienceMember.addedById`, `AcknowledgementAudienceMember.removedAt`, `AcknowledgementAudienceMember.removedReason`, `AcknowledgementAudienceMember.noAccess` and `AcknowledgementAudienceMember.linkGeneration`, the associations (request, user, addedBy, accessGrants) and an `active` scope (`removedAt IS NULL`)
- [X] T013 [P] Create the `AcknowledgementAccessGrant` model in `server/models/AcknowledgementAccessGrant.ts` with `data-model.md` `AcknowledgementAccessGrant.id`, `AcknowledgementAccessGrant.teamId`, `AcknowledgementAccessGrant.requestId`, `AcknowledgementAccessGrant.audienceMemberId`, `AcknowledgementAccessGrant.userId`, `AcknowledgementAccessGrant.documentId`, `AcknowledgementAccessGrant.userMembershipId`, `AcknowledgementAccessGrant.grantedById`, `AcknowledgementAccessGrant.grantedPermission`, `AcknowledgementAccessGrant.grantedAt`, `AcknowledgementAccessGrant.revokedAt` and `AcknowledgementAccessGrant.keptReason`, plus associations to the request, audience member and `UserMembership`
- [X] T014 [P] Create the `AcknowledgementDocumentVersion` model in `server/models/AcknowledgementDocumentVersion.ts` with `data-model.md` `AcknowledgementDocumentVersion.id`, `AcknowledgementDocumentVersion.teamId`, `AcknowledgementDocumentVersion.documentId`, `AcknowledgementDocumentVersion.fingerprint`, `AcknowledgementDocumentVersion.title`, `AcknowledgementDocumentVersion.content`, `AcknowledgementDocumentVersion.text`, `AcknowledgementDocumentVersion.revisionId` and `AcknowledgementDocumentVersion.capturedAt`, plus `@BeforeUpdate` and `@BeforeDestroy` hooks that throw (`data-model.md` §5 Rules)
- [X] T015 [P] Create the `AcknowledgementResponse` model in `server/models/AcknowledgementResponse.ts` with `data-model.md` `AcknowledgementResponse.id`, `AcknowledgementResponse.teamId`, `AcknowledgementResponse.requestId`, `AcknowledgementResponse.round`, `AcknowledgementResponse.documentId`, `AcknowledgementResponse.versionId`, `AcknowledgementResponse.userId`, `AcknowledgementResponse.userName`, `AcknowledgementResponse.userEmail`, `AcknowledgementResponse.method`, `AcknowledgementResponse.recordedById`, `AcknowledgementResponse.recordedByName`, `AcknowledgementResponse.recordedByEmail`, `AcknowledgementResponse.typedName`, `AcknowledgementResponse.briefedOn`, `AcknowledgementResponse.ipAddress`, `AcknowledgementResponse.userAgent` and `AcknowledgementResponse.acknowledgedAt`. Add `@BeforeUpdate`, `@BeforeDestroy`, `@BeforeBulkUpdate` and `@BeforeBulkDestroy` hooks that throw, a model validator for the method/recorder rules in `data-model.md` §6 Rules, truncation of `userAgent` to the column length in a `@BeforeValidate` hook, and associations to the request, version, user and recordedBy
- [X] T016 [P] Create the `AcknowledgementDelivery` model in `server/models/AcknowledgementDelivery.ts` with `data-model.md` `AcknowledgementDelivery.id`, `AcknowledgementDelivery.teamId`, `AcknowledgementDelivery.requestId`, `AcknowledgementDelivery.round`, `AcknowledgementDelivery.userId`, `AcknowledgementDelivery.kind`, `AcknowledgementDelivery.slot` and `AcknowledgementDelivery.sentOn`, and a documented static `claim({ requestId, round, userId, kind, slot, sentOn }, transaction)` that inserts with `ON CONFLICT DO NOTHING` and returns `true` only when a row was inserted (`data-model.md` §7 Rules, research R13)
- [X] T017 Add the nullable `acknowledgementRequestId` attribute and `BelongsTo` association to `server/models/Notification.ts` per `data-model.md` §9 `Notification.acknowledgementRequestId`, and export all seven new models from `server/models/index.ts` (depends on T010–T016)

### Errors, events and helpers

- [X] T018 [P] Add `AcknowledgementVersionChangedError` (HTTP 409, id `version_changed`, accepts a data payload) and `AcknowledgementLinkInvalidError` (HTTP 404, id `link_invalid`, fixed message "This link is no longer valid.") to `server/errors.ts` (contracts/api.md error table, contracts/email-link.md)
- [X] T019 [P] Add `AcknowledgementRequestEvent` (`acknowledgement_requests.create`, `.update`, `.new_round`, `.close`, `.withdraw`, `.nudge`, `.export`) and `AcknowledgementEvent` (`acknowledgements.confirm`, `acknowledgements.record_in_person`) to the `Event` union in `server/types.ts`, with the data shapes from contracts/realtime-mcp-email.md "Audit events". Add an optional `acknowledgementRequestId` to the `documents.add_user` event data type. Add every new event name to `EventHelper.AUDIT_EVENTS` in `shared/utils/EventHelper.ts` so admins see them (FR-047, research R20)
- [X] T020 Create `server/models/helpers/AcknowledgementHelper.ts` with JSDoc'd static methods: `isAvailable(team)` (env switch AND plan entitlement on cloud, or always on self-hosted, AND `TeamPreference.PolicyAcknowledgements`, research R2); `resolveAudience(team, { everyone, groupIds, userIds })`, which returns distinct active user ids and their sources in a single SQL query and excludes suspended, deleted and invite-pending users (research R5, `data-model.md` §10 `audience`); `coveredDocumentIds(document, includeNested)`, which returns `[document.id]` for now (packs are added in US6); `progress(request)` per `data-model.md` §1 "Derived values" (counted per `AcknowledgementRound.documentIds` of the current round); `memberStatus(member, round, responses, now)` per the derived status table in `data-model.md` §3; and `myStatus(request, user)` returning the `MyStatus` shape of contracts/api.md (depends on T017)
- [X] T021 Create `server/models/helpers/AcknowledgementVersionHelper.ts` with `fingerprint(document)` (SHA-256 hex of the canonical, key-sorted `{ title, content }`, falling back to `DocumentHelper.toJSON`, research R7) and `snapshot(document, transaction)`, which upserts `data-model.md` `AcknowledgementDocumentVersion.fingerprint`, `AcknowledgementDocumentVersion.title`, `AcknowledgementDocumentVersion.content`, `AcknowledgementDocumentVersion.text` (`DocumentHelper.toPlainText`), `AcknowledgementDocumentVersion.revisionId` (the latest revision only when its content matches) and `AcknowledgementDocumentVersion.capturedAt` with `ON CONFLICT DO NOTHING` and then selects the row (depends on T014, T017)
- [X] T022 Create `server/policies/acknowledgementRequest.ts` with the cancan abilities `read`, `manage`, `confirm` and `recordInPerson` per research R3, each requiring `AcknowledgementHelper.isAvailable`. Add `requestAcknowledgement` to `server/policies/document.ts` (published, not a template, not archived or deleted, `update` or a non-personal team admin, `isTeamMutable`). Register the new file in `server/policies/index.ts` so `presentPolicies` includes it (depends on T020)
- [X] T023 Create `presentAcknowledgementRequest(request, { viewer, canManage })` in `server/presenters/acknowledgementRequest.ts` and export it from `server/presenters/index.ts`. It returns the `AcknowledgementRequestPresented` shape of contracts/api.md: aggregate `progress`, the viewer's `myStatus`, `versions` only when the viewer is in the audience of an open request, and `audience`/`closedAt`/`withdrawnAt`/`closedReason` only when `canManage`. It never returns other people's data (FR-038, research R15) (depends on T020, T021)
- [X] T024 Create the router shells `server/routes/api/acknowledgementRequests/index.ts`, `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, `server/routes/api/acknowledgementRequests/schema.ts`, `server/routes/api/acknowledgements/index.ts`, `server/routes/api/acknowledgements/acknowledgements.ts`, `server/routes/api/acknowledgements/schema.ts`, `server/routes/api/acknowledgementLinks/index.ts`, `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts` and `server/routes/api/acknowledgementLinks/schema.ts` (empty routers following the existing `accessRequests` layout). Mount them in `server/routes/api/index.ts`
- [X] T025 [P] Create the client model `app/models/AcknowledgementRequest.ts` (observable fields matching `AcknowledgementRequestPresented`, a computed `isOverdue`). Create `app/stores/AcknowledgementRequestsStore.ts` with an `observable.map` keyed by document id for `byDocumentId` lookups, `KeyedCoalescedFetch` for `fetchForDocument(documentId)`, and a `mergeAggregate(payload)` action. Register the store in `app/stores/RootStore.ts`
- [X] T026 [P] Add factories `buildAcknowledgementRequest` (creates the request, round 1 and audience members), `buildAcknowledgementResponse` and `buildAcknowledgementDocumentVersion` to `server/test/factories.ts`

### Foundational tests

- [X] T027 [P] Write `server/models/AcknowledgementResponse.test.ts`: update, destroy, bulk update and bulk destroy all throw; the `in_person` rule requires `recordedById` and `briefedOn` and `recordedById ≠ userId`; `in_app`/`email` with a recorder are rejected; a duplicate (request, round, user, document) violates the unique index (Q25 model part, FR-044)
- [X] T028 [P] Write `server/models/AcknowledgementDocumentVersion.test.ts`: update and destroy throw; two snapshots of the same content return the same row
- [X] T029 [P] Write `server/models/helpers/AcknowledgementHelper.test.ts`: `isAvailable` with each of the three switches off; `resolveAudience` deduplicates a user who is both in a group and listed individually and excludes suspended, deleted and invited users (Q1); `progress` excludes members who left the workspace and only counts a member as confirmed when every covered document has a response; `memberStatus` covers every row of the `data-model.md` §3 derived status table
- [X] T030 [P] Write `server/models/helpers/AcknowledgementVersionHelper.test.ts`: the fingerprint is stable under key order, changes when the title or content changes, and `snapshot` sets `revisionId` only when the latest revision matches
- [X] T031 [P] Write `server/policies/acknowledgementRequest.test.ts`: `requestAcknowledgement` is denied for drafts, templates, archived documents, read-only users and other users' personal collections, and allowed for editors and admins (Q2); `manage` is limited to owners and admins; `read` hides withdrawn requests from non-owners; `confirm` requires an unremoved member of an open request; every ability is false when the feature is unavailable

**Checkpoint**: Foundation ready. `yarn db:migrate` succeeds, the models load, and the foundational tests pass.

---

## Phase 3: User Story 1 - Policy owner requests acknowledgement and audience members confirm in Outline (Priority: P1) 🎯 MVP

**Goal**: An owner starts a request on a published document for people, groups or Everyone. Audience members see a banner and a To confirm entry, confirm with **I've read and understood**, and progress updates live.

**Independent Test**: Start a request on a published document for two users, sign in as each user, confirm from the banner, and check that the banner, the To confirm list and the progress count ("1 of 2 confirmed", then "2 of 2 confirmed") update correctly (quickstart Q1–Q8).

**Scope note**: Until US7 lands, `create` rejects any audience that contains people without access to a covered document. This is the FR-011 blocking path. US7 adds the grant path.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T032 [P] [US1] Write `server/commands/acknowledgementRequestCreator.test.ts`: it creates the request, round 1 and members with name and email snapshots; it rejects drafts, templates and archived documents, a due date in the past or more than a year ahead, a message over the limit, an empty audience, an audience over 10,000 and an audience with people who lack access (`{ userIds }`); two concurrent creates in separate transactions produce exactly one request and the other fails with `existingRequestId` (Q3); slug input persists the canonical `document.id`
- [X] T033 [P] [US1] Write `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` cases for `preview` (live count, `overLimit`, guests), `create` (Q1, Q2), `info` by `id` and by `documentId`, and `list` with `outstanding: true` sorted by `dueAt`. Check that a reader outside the audience gets only `progress` and `myStatus` with no per-person data (Q7), and that the feature gate returns 403 for mutations and 404 or empty for reads
- [X] T034 [P] [US1] Write `server/commands/acknowledgementRecorder.test.ts` cases for in-app confirm: the response stores method, IP, user agent, typed name and a version snapshot (Q4); a stale fingerprint returns `version_changed` and records nothing (Q5); a repeated confirm returns `created: false` with one row (Q6); concurrent confirms in separate transactions produce one row; a non-member, a removed member or a closed request is rejected; a missing or blank `typedName` is rejected when required (US1-5)
- [X] T035 [P] [US1] Write `server/routes/api/acknowledgements/acknowledgements.test.ts` cases for `acknowledgements.confirm`: an APP session succeeds, an API key and an OAuth token return 401 (Q8), and the rate limit applies
- [X] T036 [P] [US1] Write `server/queues/tasks/AcknowledgementRequestNotificationsTask.test.ts` cases for in-app notifications: one `Notification` per member with `acknowledgementRequestId` set, batches of 500, and the user's notification setting respected (FR-029)
- [X] T037 [P] [US1] Add cases to `server/queues/processors/WebsocketsProcessor.test.ts`: `acknowledgementRequests.update` payloads contain only `id, documentId, documentIds, state, currentRound, dueAt, progress`, and `acknowledgements.myStatus` goes only to `user-<id>` (Q7, FR-039)

### Implementation for User Story 1

- [X] T038 [US1] Add zod schemas for `AcknowledgementRequestsPreviewSchema`, `AcknowledgementRequestsCreateSchema`, `AcknowledgementRequestsInfoSchema` and `AcknowledgementRequestsListSchema` to `server/routes/api/acknowledgementRequests/schema.ts`, following contracts/api.md bodies and the `AudienceInput` limits (≤ 100 groups, ≤ 1,000 users). Validate the fields `data-model.md` `AcknowledgementRequest.dueAt` (default now + 14 days), `AcknowledgementRequest.message` (trim, and an empty string becomes null), `AcknowledgementRequest.requireTypedName` and `AcknowledgementRequest.includeNestedDocuments` per `data-model.md` §10. `documentId` accepts a UUID or a slug
- [X] T039 [US1] Implement `acknowledgementRequestCreator` in `server/commands/acknowledgementRequestCreator.ts`. In one transaction: load the document with a `LOCK.NO_KEY_UPDATE` lock (`lock.of: Document`) and use `document.id` from then on; authorize `requestAcknowledgement`; resolve the audience with `AcknowledgementHelper.resolveAudience` (reject an empty audience or one over 10,000); compute the covered set with `AcknowledgementHelper.coveredDocumentIds`; reject with `ValidationError` and `{ userIds }` if anyone lacks read access; create the request with the snapshots `data-model.md` `AcknowledgementRequest.documentTitle` and `AcknowledgementRequest.createdByName`, round 1 with `data-model.md` `AcknowledgementRound.documentIds`, and one `AcknowledgementAudienceMember` per person with `data-model.md` `AcknowledgementAudienceMember.sources`, `AcknowledgementAudienceMember.userName` and `AcknowledgementAudienceMember.userEmail` (bulk insert); map a unique violation on the open-request index to `ValidationError` with `{ existingRequestId }` (research R4); emit `acknowledgement_requests.create` with the contracts/realtime-mcp-email.md data; and schedule `AcknowledgementRequestNotificationsTask` from `afterCommit` without failing the commit (depends on T038)
- [X] T040 [US1] Implement the `acknowledgementRequests.preview`, `acknowledgementRequests.create`, `acknowledgementRequests.info` and `acknowledgementRequests.list` routes in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` per contracts/api.md: thin handlers, `transaction()` for create, `info` by `documentId` returns the open request covering the document (or the latest visible closed one), `list` supports `{ documentId }` and `{ outstanding: true }` with `pagination()`, and responses use `presentAcknowledgementRequest` plus `presentPolicies` (depends on T039)
- [X] T041 [US1] Implement `confirm(ctx, { request, user, method: in_app, documentIds, versions, typedName })` in `server/commands/acknowledgementRecorder.ts`. In one transaction: re-check the open state and active membership; require a non-empty trimmed `typedName` when `data-model.md` `AcknowledgementRequest.requireTypedName` is set (`data-model.md` `AcknowledgementResponse.typedName`); lock every covered document (`LOCK.NO_KEY_UPDATE`, `lock.of: Document`); recompute fingerprints and throw `AcknowledgementVersionChangedError` with `{ documentIds }` on any mismatch; call `AcknowledgementVersionHelper.snapshot`; insert responses with `bulkCreate({ ignoreDuplicates: true })` and re-select, filling `data-model.md` `AcknowledgementResponse.round`, `AcknowledgementResponse.documentId`, `AcknowledgementResponse.versionId`, `AcknowledgementResponse.userName`, `AcknowledgementResponse.userEmail`, `AcknowledgementResponse.method`, `AcknowledgementResponse.ipAddress` (`ctx.request.ip`), `AcknowledgementResponse.userAgent` and `AcknowledgementResponse.acknowledgedAt`; and emit `acknowledgements.confirm` only when a row was created. Return `{ created, myStatus }`. The command also takes a `method` parameter for reuse by US2 (depends on T021)
- [X] T042 [US1] Add `AcknowledgementsConfirmSchema` to `server/routes/api/acknowledgements/schema.ts`, and implement `acknowledgements.confirm` in `server/routes/api/acknowledgements/acknowledgements.ts` with `auth({ type: AuthenticationType.APP })`, `rateLimiter(RateLimiterStrategy.TenPerMinute)`, `authorize(user, "confirm", request)` and `transaction()`, returning `{ created, myStatus, request }` (FR-016, research R10) (depends on T041)
- [X] T043 [US1] Create `server/queues/tasks/AcknowledgementRequestNotificationsTask.ts` (input: `requestId`, `round`, optional `memberIds`). It iterates active members in batches of 500 with `findAllInBatches`, each batch in a short transaction, and creates an in-app `Notification` with `event = NotificationEventType.RequestAcknowledgement`, `documentId` and `data-model.md` `Notification.acknowledgementRequestId`, respecting each user's settings. Make sure `server/queues/processors/EmailsProcessor.ts` gets no case for this event type (research R13). Email delivery is added in US2
- [X] T044 [P] [US1] Render the new notification type in `server/presenters/notification.ts` (if it needs special handling) and in `app/models/Notification.ts` ("<requester> asked you to read and confirm <title> by <date>", path to the document). Add the toggle for `NotificationEventType.RequestAcknowledgement` to `app/scenes/Settings/Notifications.tsx` (contracts/realtime-mcp-email.md "In-app notifications")
- [X] T045 [US1] Emit `acknowledgementRequests.update` (aggregate payload only, to `getDocumentEventChannels` for each covered document) for `acknowledgement_requests.create` and `acknowledgements.confirm` events, and emit `acknowledgements.myStatus` to `user-<actorId>` on confirm, in `server/queues/processors/WebsocketsProcessor.ts` (contracts/realtime-mcp-email.md, research R15)
- [X] T046 [US1] Archive the respondent's existing request notifications (`archivedAt`) when they confirm every covered document, in `server/queues/processors/NotificationsRevokeProcessor.ts` (contracts/realtime-mcp-email.md "In-app notifications")
- [X] T047 [US1] Add store actions `preview`, `create`, `fetchOutstanding` and `confirm` to `app/stores/AcknowledgementRequestsStore.ts`. On a 409 `version_changed`, refetch the document and the request. Handle the `acknowledgementRequests.update` and `acknowledgements.myStatus` socket events in `app/components/WebsocketProvider.tsx` by calling `mergeAggregate` (SC-007)
- [X] T048 [P] [US1] Create the **Request acknowledgement** action in `app/actions/definitions/acknowledgements.tsx` (visible when `policies.requestAcknowledgement`), and add it to `app/menus/DocumentMenu.tsx`
- [X] T049 [US1] Create `app/scenes/Document/components/Acknowledgements/RequestAcknowledgementDialog.tsx`: an audience picker for people, groups and Everyone (reusing the share-dialog user and group search), a debounced live count from `preview`, a due date (default 14 days, today to +1 year), a plain-text message (≤ 1,000 characters), a **Require typed name** switch, a blocked state over 10,000, and a list of people without access that blocks sending. If a request is already open, link to it (US1-1, US1-3, FR-004, FR-009)
- [X] T050 [US1] Create `app/scenes/Document/components/Acknowledgements/AcknowledgementBanner.tsx` and render it from `app/scenes/Document/components/Notices.tsx`. Audience members see "<requester> asked you to read and confirm this policy by <date>.", the message as plain text, the typed-name field when required and **I've read and understood**; after confirming it shows "You confirmed on <date>"; when the version changed it shows a review prompt. Other readers see progress only. Nothing is shown on public shares. Use `useComputed` for narrow derived values (US1-4…9)
- [X] T051 [US1] Create `app/components/Sidebar/components/ToConfirm.tsx` (a section hidden when empty, listing outstanding requests from `fetchOutstanding` sorted by due date) and mount it in `app/components/Sidebar/App.tsx` without `useLocation` (FR-013)

**Checkpoint**: User Story 1 is fully functional. Q1–Q8 pass.

---

## Phase 4: User Story 2 - Frontline staff acknowledge from the email without signing in (Priority: P1)

**Goal**: Each audience member receives a request email and slot reminders with a personal **Acknowledge** link. The link opens a public page that names the recipient and records only when **Confirm** is pressed.

**Independent Test**: Start a request for a user, open the Acknowledge link from the delivered email in a browser with no session, confirm, and check that a response with method "email" is recorded for that user and that the owner's progress count increases (quickstart Q9–Q12).

### Tests for User Story 2

- [X] T052 [P] [US2] Write `server/utils/AcknowledgementLinkHelper.test.ts`: a token round-trips; a changed member id, round, generation or signature, or a malformed token, fails verification; `load` returns the same `AcknowledgementLinkInvalidError` for a removed member, an old `linkGeneration`, an old round, a closed or withdrawn request, a suspended or deleted user, an archived covered document and the feature turned off (Q10)
- [X] T053 [P] [US2] Write `server/routes/api/acknowledgementLinks/acknowledgementLinks.test.ts`: `info` records nothing and returns the recipient name, the documents with fingerprints and `existing` (Q9, US2-4); `confirm` records method `email` with the IP, the user agent and the respondent as the event actor; stale fingerprints return 409 with fresh `documents`; every invalid case returns an identical 404 body (Q10); the per-IP and per-link limits return 429 (Q11)
- [X] T054 [P] [US2] Write `server/queues/tasks/AcknowledgementRemindersTask.test.ts` with fake timers at due−3, due, due+7 and due+14, and twice on the same day: exactly one email per slot per person; none after confirming or after close; a moved due date does not re-send sent slots (Q12, SC-006)
- [X] T055 [P] [US2] Extend `server/queues/tasks/AcknowledgementRequestNotificationsTask.test.ts` with email cases: one `request-g<n>` delivery per member, a retry does not send twice, and `beforeSend` returns `false` for removed or suspended members, closed requests and changed rounds (FR-028)

### Implementation for User Story 2

- [X] T056 [US2] Create `server/utils/AcknowledgementLinkHelper.ts` per contracts/email-link.md "Link format": derive the key once with HKDF-SHA256 from `env.SECRET_KEY`; `sign(member, round)` builds the payload from `data-model.md` `AcknowledgementAudienceMember.id` and `AcknowledgementAudienceMember.linkGeneration`; `url(team, member, round)`; `verify(token)` uses `safeEqual`; and `load(token, transaction?)` runs every check in research R8 and throws only `AcknowledgementLinkInvalidError`
- [X] T057 [P] [US2] Create `server/emails/templates/AcknowledgementRequestEmail.tsx` (transactional, no unsubscribe). Use the subject "Please confirm: <title> (due <date>)" with the date in the recipient's time zone or UTC. Include the requester name, the plain-text message, the due date, the first 600 plain-text characters of the root document, **Open policy** and **Acknowledge** (`AcknowledgementLinkHelper.url`). Its `beforeSend` reloads the member and request and returns `false` when the email no longer applies. Register the template in `server/emails/templates/index.ts` (FR-026, FR-028)
- [X] T058 [P] [US2] Create `server/emails/templates/AcknowledgementReminderEmail.tsx` (used for slot reminders and nudges). The subject is "Reminder: please confirm <title> (due <date>)", or "Overdue: please confirm <title>" after the due date. It has the same blocks as the request email plus "You have not confirmed yet". `beforeSend` also returns `false` once the person has confirmed. Register it in `server/emails/templates/index.ts`
- [X] T059 [US2] Extend `server/queues/tasks/AcknowledgementRequestNotificationsTask.ts` to send the first email. Per batch, call `AcknowledgementDelivery.claim` with `kind = request` and slot `request-g<linkGeneration>` (`data-model.md` `AcknowledgementDelivery.slot`), then schedule `AcknowledgementRequestEmail` from `afterCommit` only for claimed rows (depends on T057)
- [X] T060 [US2] Create `server/queues/tasks/AcknowledgementRemindersTask.ts` as an hourly `CronTask` with `partitionWindow`. For each open, available request, compute the current slot (`due-3`, `due`, `overdue-<n>` in UTC days, per `data-model.md` `AcknowledgementDelivery.slot`). For each outstanding active member, call `AcknowledgementDelivery.claim` with `kind = reminder` and `sentOn` set to today in UTC (`data-model.md` `AcknowledgementDelivery.sentOn`; the partial unique index enforces one per day), then schedule `AcknowledgementReminderEmail` after commit (FR-027, research R13) (depends on T058)
- [X] T061 [US2] Add a `method: email` path to `server/commands/acknowledgementRecorder.ts`. It runs `AcknowledgementLinkHelper.load` inside the transaction, locks the member row and then reuses the T041 confirm logic with `data-model.md` `AcknowledgementResponse.method` = `email`, the device `AcknowledgementResponse.ipAddress` and `AcknowledgementResponse.userAgent`, and a context built with `createContext({ user: member.user, authType: null, ip })`. On a stale fingerprint, the error carries the fresh `documents` payload (FR-022)
- [X] T062 [US2] Add `AcknowledgementLinksInfoSchema` and `AcknowledgementLinksConfirmSchema` (token ≤ 512 characters) to `server/routes/api/acknowledgementLinks/schema.ts`. Implement `acknowledgementLinks.info` and `acknowledgementLinks.confirm` in `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts` without authentication and without CSRF, ignoring any session cookie for identity. Use per-IP limits (`TwentyFivePerMinute` for info, `TenPerMinute` for confirm) and a keyed `RateLimiterRedis` on `Redis.ephemeralClient` (`ack-link:<memberId>`, 30 requests per 10 minutes). The response shapes follow contracts/email-link.md, and every failure returns the same 404 (FR-023, FR-025, research R18) (depends on T056, T061)
- [X] T063 [US2] Serve `GET /acknowledge/:token` with the SPA shell, plus `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex`, in `server/routes/app.ts` (or the SPA fallback in `server/routes/index.ts`). Mask the `/acknowledge/<token>` path segment in request logging (`server/logging/sanitize.ts` or the request logger configured from `server/services/web.ts`). Never record on GET (research R9)
- [X] T064 [US2] Create the public scene `app/scenes/Acknowledge/index.tsx`. Mobile-first: a spinner while `info` loads; "You are confirming as <name>"; the message as plain text; the due date; each covered document rendered read-only with the shared editor (no comments, no collaboration); a typed-name field when required; a single large **Confirm** button. On 409 it re-renders with "This policy changed — please review the current version." On 200 it shows "Thanks, <first name> — your acknowledgement was recorded" and the policy text. For `existing`, it shows "You confirmed on <date>". On an invalid link it shows "This link is no longer valid" with **Open policy** and no policy text. Add `<meta name="robots" content="noindex">`
- [X] T065 [US2] Register the lazy-loaded `/acknowledge/:token` route outside `<Authenticated>` in `app/routes/index.tsx`, next to the `/s/:shareId` routes

**Checkpoint**: US1 and US2 work independently. Q9–Q12 pass.

---

## Phase 5: User Story 3 - Owner follows progress in the Report and exports auditor evidence (Priority: P1)

**Goal**: Owners and admins see a per-person Report with filters and earlier rounds, can **Nudge** outstanding people and can **Export evidence** as a ZIP with a CSV and PDFs of every confirmed version.

**Independent Test**: With a request that has confirmed, outstanding and departed audience members, open the Report as the owner and as a non-owner reader, then export evidence and check the ZIP contents against the recorded responses (quickstart Q7, Q12 nudge, Q19, Q22, Q23).

### Tests for User Story 3

- [X] T066 [P] [US3] Add `report` and `nudge` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: owners and admins get rows with all columns and status, group and method filters; earlier rounds are listed in `rounds`; readers and audience members get 403 (Q7); suspended members show `left` and are excluded from `total` (Q19); a nudge skips people already reminded today (US3-5)
- [X] T067 [P] [US3] Add CSV injection cases to `shared/utils/csv.test.ts`: a leading `=`, `+`, `-`, `@`, `\t` or `\r` is prefixed with `'`, and other values are unchanged (US3-8, FR-043)
- [X] T068 [P] [US3] Write `server/utils/AcknowledgementPdfRenderer.test.ts`: headings, marks, lists, checklists, tables, code, notices and horizontal rules render; images and unknown nodes render `[<type>]` placeholders; the header shows the title and fingerprint; the output is a valid PDF buffer or stream
- [X] T069 [P] [US3] Write `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts`: the ZIP contains `acknowledgements.csv` with the preamble and one row per (round, member, covered document); there is a `versions/` PDF for each distinct referenced fingerprint and a `current/` PDF per covered document; every `version_file` exists in the ZIP; a name like `=HYPERLINK(...)` is neutralized (Q22); cancellation is honored
- [X] T070 [P] [US3] Write `server/policies/fileOperation.test.ts` (new collocated file): a user who lacks `manage` on the request cannot read or download an `acknowledgement-evidence` file operation, even its creator after losing edit access, and evidence exports are excluded from the workspace export list for other users (Q23, FR-040)

### Implementation for User Story 3

- [X] T071 [US3] Create `server/presenters/acknowledgementReport.ts` (exported from `server/presenters/index.ts`) and a `report(request, { round, status, groupId, method, query, offset, limit })` query on `AcknowledgementHelper` in `server/models/helpers/AcknowledgementHelper.ts`. It returns the contracts/api.md `report` shape. Rows come from `data-model.md` `AcknowledgementAudienceMember.userName`, `AcknowledgementAudienceMember.userEmail`, `AcknowledgementAudienceMember.removedAt` and `AcknowledgementAudienceMember.noAccess`. Response fields come from `data-model.md` `AcknowledgementResponse.acknowledgedAt`, `AcknowledgementResponse.method`, `AcknowledgementResponse.recordedById`, `AcknowledgementResponse.recordedByName`, `AcknowledgementResponse.typedName`, `AcknowledgementResponse.briefedOn`, `AcknowledgementResponse.ipAddress`, `AcknowledgementResponse.userAgent` and `AcknowledgementResponse.versionId`. Status is derived with `memberStatus`. Removed members are shown only when they have responses. Include `rounds[]` with per-round progress and per-document `documents[]`
- [X] T072 [US3] Add `AcknowledgementRequestsReportSchema` (limit ≤ 100) and `AcknowledgementRequestsNudgeSchema` to `server/routes/api/acknowledgementRequests/schema.ts`. Implement `acknowledgementRequests.report` (`authorize manage`, any state) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` (depends on T071)
- [X] T073 [US3] Create `server/commands/acknowledgementRequestUpdater.ts` with a documented `nudge(ctx, request)`: it requires the open state; for each outstanding active member it calls `AcknowledgementDelivery.claim` with `kind = nudge`, slot `nudge-<yyyy-mm-dd>` and `sentOn` set to today (`data-model.md` `AcknowledgementDelivery.kind`, `AcknowledgementDelivery.slot`, `AcknowledgementDelivery.sentOn`), schedules `AcknowledgementReminderEmail` after commit for claimed rows, emits `acknowledgement_requests.nudge` with `{ sent }` and returns `{ sent, skipped }`. Wire up the `acknowledgementRequests.nudge` route with `rateLimiter(RateLimiterStrategy.TenPerHour)` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`
- [X] T074 [P] [US3] Extend `CSVHelper.sanitizeValue` in `shared/utils/csv.ts` to prefix `'` before a leading `\t` or `\r` instead of stripping them or letting them through, keeping the existing `= + - @` behavior (FR-043)
- [X] T075 [P] [US3] Create `server/utils/AcknowledgementPdfRenderer.ts` with pdfkit. It renders the `data-model.md` `AcknowledgementDocumentVersion.content` ProseMirror JSON into a stream, supporting the node set in research R17 and placeholders for the rest. The header has the title, `Version <fingerprint>` and `Captured <capturedAt>` (plus `Current version as of <time>` for current PDFs), and the footer reads `Page x of y` (contracts/evidence-export.md "PDFs")
- [X] T076 [US3] Create `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts` extending `ExportTask`. It streams a yazl ZIP named `<document-slug>-acknowledgements-<yyyy-mm-dd>.zip` containing `acknowledgements.csv` (UTF-8 BOM, CRLF, the `#` preamble, the columns of contracts/evidence-export.md, current round first, rows read in batches of 1,000, every cell passed through `CSVHelper.sanitizeValue` and `CSVHelper.escapeCSVField`), `versions/<slug>-<fp12>.pdf` once per distinct `data-model.md` `AcknowledgementDocumentVersion.fingerprint`, and `current/<nn>-<slug>.pdf` per covered document. It rechecks cancellation between steps (SC-008) (depends on T074, T075)
- [X] T077 [US3] Route `FileOperationFormat.AcknowledgementEvidence` to `ExportAcknowledgementEvidenceTask` in `server/queues/processors/FileOperationCreatedProcessor.ts`
- [X] T078 [US3] Extend `canAccessSource` in `server/policies/fileOperation.ts` so an `acknowledgement-evidence` operation also requires `manage` on the request in `options.acknowledgementRequestId`. Exclude evidence exports created by other users from the `fileOperations.list` results in `server/routes/api/fileOperations/fileOperations.ts` (research R17)
- [X] T079 [US3] Implement `acknowledgementRequests.export` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` with `rateLimiter(RateLimiterStrategy.FivePerHour)` and `authorize manage`. It creates a `FileOperation` (`type: export`, `format: acknowledgement-evidence`, `documentId`, `options.acknowledgementRequestId`), emits `acknowledgement_requests.export` with `{ fileOperationId }` and returns `{ fileOperation }` (depends on T077, T078)
- [X] T080 [P] [US3] Add `documentAcknowledgementsPath(document)` (`/doc/:slug/acknowledgements`) with JSDoc to `app/utils/routeHelpers.ts`, and register the route next to `/doc/${documentSlug}/history` in `app/routes/authenticated.tsx`
- [X] T081 [US3] Create `app/scenes/Document/components/Acknowledgements/AcknowledgementReport.tsx` as a right-sidebar panel opened from a **Report** tab next to History. It holds a component-scoped report store, a paginated table with the columns Name, Status, Date, Method, Recorded by, Typed name and Device (IP and browser), filters for status, group and method, and "Earlier rounds" collapsed. It listens for `acknowledgementRequests.update` with its id and refetches `report` (debounced 1 s). Render it from the document sidebar layout (`app/scenes/Document/components/SidebarLayout.tsx` or the Document scene's sidebar switch), shown only with `policies.manage` (depends on T080)
- [X] T082 [US3] Add the **Nudge** and **Export evidence** actions (visible with `policies.manage`, showing toasts with the sent/skipped counts and "Export started, we'll email you a link") to `app/actions/definitions/acknowledgements.tsx`, and add the store methods `report`, `nudge` and `export` to `app/stores/AcknowledgementRequestsStore.ts`

**Checkpoint**: All P1 stories work. This is the MVP feature set for compliance customers.

---

## Phase 6: User Story 7 - Access for audience members who cannot open the policy (Priority: P2)

**Goal**: When the owner can manage sharing, sending grants view-only access (visible in the sharing panel) to audience members who lack it. Otherwise those people are listed and sending is blocked. Request-only grants are revoked on withdraw or on leaving before confirming.

**Independent Test**: As an owner who can manage sharing, start a request including a guest without access and check the guest gets view-only access shown in the sharing panel. Repeat as an editor who cannot manage sharing and check no access is granted and the guest is flagged (quickstart Q15, Q16 grant part).

### Tests for User Story 7

- [X] T083 [P] [US7] Write `server/models/helpers/AcknowledgementAccessHelper.test.ts`: the bulk `usersWithoutAccess` matches `can(user, "read", document)` for collection, group, document and team-wide memberships and for guests; `grant` creates Read `UserMembership` rows attributed to the requester plus grant rows; `revoke` deletes only unchanged memberships and sets `keptReason = changed_by_sharing` otherwise (verify with separate transactions)
- [X] T084 [P] [US7] Add Q15 cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: `preview` returns `canGrantAccess`, `willGrant` with the guest count and `withoutAccess`; `create` by an owner who can manage sharing grants access; `create` by an editor without sharing rights fails with `{ userIds }`
- [X] T085 [P] [US7] Add a case to `server/queues/tasks/DocumentAddUserNotificationsTask.test.ts`: no "shared with you" notification when `event.data.acknowledgementRequestId` is set

### Implementation for User Story 7

- [X] T086 [US7] Create `server/models/helpers/AcknowledgementAccessHelper.ts` with JSDoc'd static methods: `usersWithoutAccess(documents, userIds)` (a bulk resolver reusing `Document` scopes, `UserMembership` and `GroupMembership`); `canGrant(actor, documents)` (`manageUsers` on each document that needs grants); `grant(ctx, { request, members, documents, grantedBy })`, which creates `UserMembership { permission: DocumentPermission.Read, createdById }`, emits `documents.add_user` with `data.acknowledgementRequestId` and records `data-model.md` `AcknowledgementAccessGrant.userMembershipId`, `AcknowledgementAccessGrant.grantedById`, `AcknowledgementAccessGrant.grantedPermission` and `AcknowledgementAccessGrant.grantedAt`; and `revoke(ctx, grants)`, which locks each membership with `UserMembership.findOneForUpdate` and applies the revocation rule in `data-model.md` §4, setting `AcknowledgementAccessGrant.revokedAt` or `AcknowledgementAccessGrant.keptReason` (FR-010, FR-012, research R14)
- [X] T087 [US7] Extend `acknowledgementRequests.preview` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` to return per-document `withoutAccess` (≤ 100 user ids), `canGrantAccess` and `willGrant { count, guests }` using `AcknowledgementAccessHelper` (FR-009)
- [X] T088 [US7] Update `server/commands/acknowledgementRequestCreator.ts`: when people lack access and `AcknowledgementAccessHelper.canGrant(actor, …)` holds, call `grant` inside the same transaction instead of rejecting, and include `grantedAccessCount` in the create event. Otherwise keep the `{ userIds }` rejection (FR-011)
- [X] T089 [P] [US7] Skip the notification in `server/queues/tasks/DocumentAddUserNotificationsTask.ts` when `event.data.acknowledgementRequestId` is set, keeping websocket and sharing-panel updates (FR-010)
- [X] T090 [P] [US7] Create `server/emails/templates/AcknowledgementOwnerNoticeEmail.tsx` ("Some people can't open <title>", with the count and names of members flagged No access). It uses standard notification settings, and its `beforeSend` reloads the recipient and returns `false` when they are unsubscribed or missing (`AGENTS.md` subscription rule). Register it in `server/emails/templates/index.ts`. The US5 processor sends it
- [X] T091 [US7] Show the access summary in `app/scenes/Document/components/Acknowledgements/RequestAcknowledgementDialog.tsx`: "N people will be given view access (M guests)" when `canGrantAccess`, otherwise the list of people without access with a remove action and sending blocked (US7-1, US7-2)

**Checkpoint**: Requests work for audiences that include guests and people outside the collection.

---

## Phase 7: User Story 5 - Owner manages an open request: audience, due date, rounds, close, withdraw (Priority: P2)

**Goal**: Owners edit the audience, due date or message, start a new round with **Ask everyone again**, close or withdraw. Group membership changes and document archive/delete keep the audience and state correct, and requests auto-close 30 days after the due date.

**Independent Test**: Run a request through an audience change, a typo edit, **Ask everyone again**, close and (separately) withdraw, checking the banner, emails, Report and retained records at each step (quickstart Q16–Q20).

### Tests for User Story 5

- [X] T092 [P] [US5] Write `server/commands/acknowledgementRequestUpdater.test.ts`: adding people creates members and schedules first emails; removing unconfirmed people sets `removedAt` and revokes request-only grants; removing a confirmed person keeps their responses; re-adding bumps `linkGeneration`; a due-date change validates the range and does not re-send slots; `newRound` creates round n+1, makes everyone outstanding and invalidates old links (Q17); `close` keeps grants; `withdraw` revokes grants and keeps responses (Q16); every action rejects non-open requests; reload the models to verify that array and JSON columns persisted
- [X] T093 [P] [US5] Add route cases for `update`, `newRound`, `close` and `withdraw` to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`, including withdrawn requests being hidden from audience members' `info`/`list` while still visible to owners labelled withdrawn (FR-046), and editing a covered document not starting a round (US5-1)
- [X] T094 [P] [US5] Write `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.test.ts`: it closes requests at due + 31 days with `closedReason = expired` and `closedById = null`, and leaves requests at due + 29 days open (Q20)
- [X] T095 [P] [US5] Write `server/queues/processors/AcknowledgementAudienceProcessor.test.ts`: a group join adds and emails the member (Q18); a join without access by a creator who can still share grants access, otherwise `noAccess` is set and the owner notice is sent (US7-3); an unconfirmed leaver is removed and their grant revoked; a confirmed leaver stays; a group deletion removes its source; archiving or deleting a covered document closes the request with `document_archived`/`document_deleted` (Q20); a suspended user shows `left` (Q19)

### Implementation for User Story 5

- [X] T096 [US5] Add `update(ctx, request, { dueAt, message, addAudience, removeAudience })` to `server/commands/acknowledgementRequestUpdater.ts`. Replace `data-model.md` `AcknowledgementRequest.audienceGroupIds`, `AcknowledgementRequest.audienceUserIds` and `AcknowledgementRequest.audienceEveryone` with new values rather than mutating them. Recompute members: new or re-added rows refresh `data-model.md` `AcknowledgementAudienceMember.userName`, increment `AcknowledgementAudienceMember.linkGeneration` on re-add, replace `AcknowledgementAudienceMember.sources`, and receive grants through `AcknowledgementAccessHelper` when allowed. People who lose their last source and have not confirmed get `AcknowledgementAudienceMember.removedAt` and `AcknowledgementAudienceMember.removedReason = removed_by_owner`, and their request-only grants are revoked. Validate `AcknowledgementRequest.dueAt` and `AcknowledgementRequest.message`. Emit `acknowledgement_requests.update` with `{ changes, added, removed }` and schedule `AcknowledgementRequestNotificationsTask` for added members after commit (FR-006, FR-012)
- [X] T097 [US5] Add `newRound(ctx, request)` to `server/commands/acknowledgementRequestUpdater.ts`. Under a request row lock, re-check that the document is publishable, refresh `data-model.md` `AcknowledgementRequest.documentTitle`, create `AcknowledgementRound` n+1 with `data-model.md` `AcknowledgementRound.documentIds` from `AcknowledgementHelper.coveredDocumentIds`, increment `AcknowledgementRequest.currentRound`, re-resolve Everyone and group sources into members, emit `acknowledgement_requests.new_round`, and schedule first emails for all members after commit (FR-036)
- [X] T098 [US5] Add `close(ctx, request, reason)` and `withdraw(ctx, request)` to `server/commands/acknowledgementRequestUpdater.ts`. `close` sets `data-model.md` `AcknowledgementRequest.state`, `AcknowledgementRequest.closedAt`, `AcknowledgementRequest.closedById` and `AcknowledgementRequest.closedReason` and keeps grants. `withdraw` sets `AcknowledgementRequest.state`, `AcknowledgementRequest.withdrawnAt` and `AcknowledgementRequest.withdrawnById`, revokes all request-only grants and keeps responses. Both emit their events (`withdraw` with `{ revokedGrants }`) and reject non-open requests (FR-044, FR-046)
- [X] T099 [US5] Add `AcknowledgementRequestsUpdateSchema`, `AcknowledgementRequestsNewRoundSchema`, `AcknowledgementRequestsCloseSchema` and `AcknowledgementRequestsWithdrawSchema` to `server/routes/api/acknowledgementRequests/schema.ts`, and implement the four routes (`authorize manage`, `transaction()`) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`. Make `info` and `list` hide withdrawn requests from users without `manage` (depends on T096–T098)
- [X] T100 [P] [US5] Create `server/queues/tasks/CloseExpiredAcknowledgementRequestsTask.ts` as a daily `CronTask` that closes open requests where `dueAt + 30 days < now` through `acknowledgementRequestUpdater.close` with reason `expired` and a null actor (FR-030)
- [X] T101 [US5] Create `server/queues/processors/AcknowledgementAudienceProcessor.ts`, handling `groups.add_user`, `groups.remove_user`, `groups.delete`, `users.suspend`, `users.delete`, `documents.archive` and `documents.delete`. Find affected open requests with the GIN index on `data-model.md` `AcknowledgementRequest.audienceGroupIds` (or Everyone). For joins, add or reactivate the member (bumping `AcknowledgementAudienceMember.linkGeneration`); grant access if the request's creator still passes `AcknowledgementAccessHelper.canGrant`, otherwise set `data-model.md` `AcknowledgementAudienceMember.noAccess` and send `AcknowledgementOwnerNoticeEmail` and an in-app notice to the requester; then schedule the first email. For leaves and group deletes, drop the source, and remove unconfirmed people with `removedReason` `left_group` or `group_deleted`, revoking their grants. For user suspend and delete, emit an aggregate progress update. For document archive and delete, close every open request covering the document with `document_archived`/`document_deleted` (FR-007, FR-011, US5-7)
- [X] T102 [US5] Extend `server/queues/processors/WebsocketsProcessor.ts` to emit `acknowledgementRequests.update` for update, new_round, close and audience changes, `acknowledgementRequests.delete` on withdraw, and `acknowledgements.myStatus` to members who were added or removed (contracts/realtime-mcp-email.md)
- [X] T103 [US5] Archive outstanding request notifications for all members on close and withdraw, and for removed members on removal, in `server/queues/processors/NotificationsRevokeProcessor.ts`
- [X] T104 [P] [US5] Create `app/scenes/Document/components/Acknowledgements/ManageAcknowledgementDialog.tsx` to edit the due date and message and to add or remove people, groups and Everyone, reusing the audience picker from `RequestAcknowledgementDialog.tsx`
- [X] T105 [US5] Add the **Manage request**, **Ask everyone again** (with confirmation), **Close request** and **Withdraw** (with a destructive confirmation) actions to `app/actions/definitions/acknowledgements.tsx`, the store methods `update`, `newRound`, `close` and `withdraw` plus `acknowledgementRequests.delete` socket handling in `app/stores/AcknowledgementRequestsStore.ts` and `app/components/WebsocketProvider.tsx`, and hide the banner for closed and withdrawn requests in `app/scenes/Document/components/Acknowledgements/AcknowledgementBanner.tsx`

**Checkpoint**: Requests can be run over time and recovered from mistakes. Q16–Q20 pass.

---

## Phase 8: User Story 4 - Group managers record in-person briefings (Priority: P2)

**Goal**: Group admins record attendees in person from a picker limited to the groups they manage, or upload a CSV sign-in sheet that is validated row by row.

**Independent Test**: As a manager of a group in the audience, record two group members in person and upload a CSV with valid, unknown and out-of-scope rows, then check the recorded responses and the skipped-row report (quickstart Q13, Q14).

### Tests for User Story 4

- [X] T106 [P] [US4] Add in-person cases to `server/commands/acknowledgementRecorder.test.ts`: method `in_person` with recorder snapshots and `briefedOn` defaulting to today; future dates and dates before the request are rejected; managers cannot record for themselves, for people outside their groups or for non-members (including on Everyone requests); already-confirmed people are left unchanged (US4-7); every CSV skip reason (Q13); a 2,001-row CSV or another user's attachment is rejected with nothing recorded; reading stops at the row and byte limits
- [X] T107 [P] [US4] Add `recordable`, `recordInPerson` and `importInPerson` cases to `server/routes/api/acknowledgements/acknowledgements.test.ts`: the picker lists only outstanding members of managed groups and excludes the actor; a regular group member gets 403 (Q14); API keys get 401; rate limits apply

### Implementation for User Story 4

- [X] T108 [US4] Add `recordable(request, actor, { query, offset, limit })` to `server/commands/acknowledgementRecorder.ts`. It returns outstanding active members who share a group where the actor holds `GroupPermission.Admin` and that group is a request source (any group for Everyone), excluding the actor, with `groupNames` (FR-031, research R12)
- [X] T109 [US4] Add `recordInPerson(ctx, request, { userIds, briefedOn, source })` to `server/commands/acknowledgementRecorder.ts`. In one transaction, re-check each target with the `recordable` criteria (returning skip reasons), snapshot the current covered versions, and insert responses with `ignoreDuplicates`, setting `data-model.md` `AcknowledgementResponse.method` = `in_person`, `AcknowledgementResponse.recordedById`, `AcknowledgementResponse.recordedByName`, `AcknowledgementResponse.recordedByEmail`, `AcknowledgementResponse.briefedOn` (default today in UTC, validated per `data-model.md` §10 `briefedOn`), and the recorder's `AcknowledgementResponse.ipAddress` and `AcknowledgementResponse.userAgent`, with `AcknowledgementResponse.typedName` null. Emit `acknowledgements.record_in_person` with `{ count, round, source }` (FR-032, FR-033)
- [X] T110 [US4] Add `importInPerson(ctx, request, attachment)` to `server/commands/acknowledgementRecorder.ts`. Require the attachment's `userId` to be the actor's, its `teamId` to match and its content type to be CSV. Stream it with `@fast-csv/parse`, enforcing the 2,000-data-row limit and a byte limit while reading and rejecting the whole file when either is exceeded. Require an `email` header (case-insensitive) and accept an optional `date` column. Match emails exactly and case-insensitively against active members. Classify every row with an `AcknowledgementSkipReason` (`unknown_email`, `not_in_audience`, `not_managed`, `already_confirmed`, `invalid_date`, `future_date`, `before_request`, `self`, `duplicate`). Record valid rows through `recordInPerson` with `source: csv` and return `{ recorded, skipped[] }` (FR-034, `data-model.md` §10 "CSV import")
- [X] T111 [US4] Add `AcknowledgementsRecordableSchema`, `AcknowledgementsRecordInPersonSchema` (`userIds` 1–500, `briefedOn` `YYYY-MM-DD`, per `data-model.md` §10 `userIds (in person)` and `briefedOn`) and `AcknowledgementsImportInPersonSchema` to `server/routes/api/acknowledgements/schema.ts`. Implement the three routes in `server/routes/api/acknowledgements/acknowledgements.ts` with `authorize recordInPerson`. `recordInPerson` and `importInPerson` use `AuthenticationType.APP` and `rateLimiter(RateLimiterStrategy.TenPerMinute)` (depends on T108–T110)
- [X] T112 [US4] Create `app/scenes/Document/components/Acknowledgements/RecordInPersonDialog.tsx`: a searchable checklist from `recordable`, an optional briefing date, **Save**, and a **Upload sign-in sheet** CSV option using the existing attachment upload helper (`app/utils/files.ts`), followed by a results view of the recorded count and skipped rows with reasons. Add the **Record in person** action (visible with `policies.recordInPerson`) to `app/actions/definitions/acknowledgements.tsx` and to the banner menu in `app/scenes/Document/components/Acknowledgements/AcknowledgementBanner.tsx`, and add the store methods `recordable`, `recordInPerson` and `importInPerson`

**Checkpoint**: In-person briefings are recorded with the recorder attributed. Q13 and Q14 pass.

---

## Phase 9: User Story 6 - Policy packs: a document and its nested documents (Priority: P3)

**Goal**: A request can cover a document and its published nested documents. Each covered document shows "N of M documents confirmed" with a link to the next one, and a person is Confirmed only when all are confirmed.

**Independent Test**: Start a pack request on a document with two nested documents, confirm one document, and check per-document responses, the pack banner and the person's overall status (quickstart Q21).

### Tests for User Story 6

- [X] T113 [P] [US6] Add pack cases to `server/models/helpers/AcknowledgementHelper.test.ts`: `coveredDocumentIds(document, true)` returns the root followed by published, non-archived descendants in structure order, excluding drafts and archived children; `myStatus` reports per-document progress and `nextDocumentId`
- [X] T114 [P] [US6] Add Q21 cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/acknowledgements/acknowledgements.test.ts`: `includeNestedDocuments` is rejected when the document has no published children; `info` by a child `documentId` returns the pack request; confirming one child records only that document and leaves the person outstanding; a child added later is not covered; `newRound` re-reads the children
- [X] T115 [P] [US6] Add a pack case to `server/routes/api/acknowledgementLinks/acknowledgementLinks.test.ts`: `info` returns every covered document in order, and `confirm` records one response per document shown (US6-4)

### Implementation for User Story 6

- [X] T116 [US6] Implement pack resolution in `AcknowledgementHelper.coveredDocumentIds` in `server/models/helpers/AcknowledgementHelper.ts`: the root first, then published, non-archived descendants in `Collection.documentStructure` order (falling back to `Document.getChildDocumentIds`), producing `data-model.md` `AcknowledgementRound.documentIds` (research R6, FR-008)
- [X] T117 [US6] Validate `data-model.md` `AcknowledgementRequest.includeNestedDocuments` in `server/commands/acknowledgementRequestCreator.ts` and in `acknowledgementRequests.preview` (only allowed when the document has published nested documents), and pass it to `coveredDocumentIds` so access checks and grants cover every covered document
- [X] T118 [US6] Make `acknowledgementRequests.info` with `documentId` resolve the open request whose current round's `documentIds` contains the document, in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`. Make `acknowledgements.confirm` accept `documentIds` (a subset of the current round) in `server/commands/acknowledgementRecorder.ts`
- [X] T119 [P] [US6] List the covered document titles in pack emails in `server/emails/templates/AcknowledgementRequestEmail.tsx` and `server/emails/templates/AcknowledgementReminderEmail.tsx` (contracts/realtime-mcp-email.md "Emails")
- [X] T120 [US6] Show "N of M documents confirmed" with a link to `myStatus.nextDocumentId` on every covered document in `app/scenes/Document/components/Acknowledgements/AcknowledgementBanner.tsx`, confirming only the current document. Render every covered document in order in `app/scenes/Acknowledge/index.tsx`. Add a **cover nested documents** switch (shown only when children exist) to `RequestAcknowledgementDialog.tsx`. Show per-document progress in `AcknowledgementReport.tsx` (US6-1, US6-2, US6-4)

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: MCP access, the workspace toggle, workspace deletion, retention and gating verification, scale, and final validation

- [X] T121 [P] Create `server/mcp/tools/acknowledgements.ts` with the read-only tools `list_acknowledgement_requests` and `get_acknowledgement_request` per contracts/realtime-mcp-email.md "MCP tools". They are gated with `AuthenticationHelper.canAccess`, reuse `presentAcknowledgementRequest` and the policies, never include per-person data, and have no confirm tool. Register them in `server/mcp/index.ts` (FR-050, research R16)
- [X] T122 [P] Write `server/mcp/tools/acknowledgements.test.ts`: the tools list outstanding requests, return the same visibility as REST and no per-person data for owners, are hidden without scope, and no confirm tool exists (Q8 MCP part)
- [X] T123 [P] Add the **Policy acknowledgements** switch for `TeamPreference.PolicyAcknowledgements` to `app/scenes/Settings/Details.tsx`, next to the other `TeamPreference` switches, and make sure `teams.update` in `server/routes/api/teams/schema.ts` accepts `preferences.policyAcknowledgements` (FR-048)
- [X] T124 [P] Delete the acknowledgement tables for the team in dependency order (deliveries, responses, access grants, versions, audience members, rounds, requests) with raw `DELETE … WHERE "teamId" = :teamId` in `server/commands/teamPermanentDeleter.ts`, and add a case to `server/commands/teamPermanentDeleter.test.ts` (research R11, R22)
- [X] T125 [P] Write a retention test (Q25, FR-044, FR-045, SC-004) in `server/models/AcknowledgementResponse.test.ts`: after permanently deleting the document and deleting the user, the responses, the name and email snapshots and the version snapshot remain, and `AcknowledgementRequest.documentId` is null while `documentTitle` remains
- [X] T126 [P] Add feature-off (Q26) and audit-log (Q27) cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: with the preference off, mutations return 403, reads are empty, links are invalid and data reappears when it is turned back on; `events.list` with `auditLog: true` returns every new event name, and the events contain no typed names
- [X] T127 Add a 10,000-member seeding helper to `server/test/factories.ts`, and a scale case to `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts` that checks the export streams in batches and completes (Q24, SC-008). Check that the banner, To confirm and `info` lookups use the `data-model.md` indexes with `EXPLAIN`, and record any added index in a follow-up migration
- [X] T128 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix the issues. Verify that every exported member added by this feature has JSDoc and that no new `.md` files exist outside `specs/`
- [X] T129 Run the automated checks listed in `specs/001-policy-acknowledgements/quickstart.md` one file at a time, then use the `verify-outline` skill to drive Q1, Q4, Q9 and Q22 in a headless browser with mobile screenshots of the banner, the Report tab and the public confirmation page (SC-001) — Note: all quickstart test files pass when run one at a time, and `yarn tsc`, `yarn lint`, `vite build` and `node build.js` succeed. The headless-browser run was not possible: no Chromium or Playwright build is installed in this environment.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **US1 (Phase 3, P1)**: Depends on Foundational only. MVP.
- **US2 (Phase 4, P1)**: Depends on Foundational. Uses the US1 confirm command (T041) and the notifications task (T043). Start it after T041 and T043 or in parallel once they land.
- **US3 (Phase 5, P1)**: Depends on Foundational. Its reminder-based nudge reuses `AcknowledgementReminderEmail` from US2 (T058). The report and export can be built and tested with factory data alone.
- **US7 (Phase 6, P2)**: Depends on US1 (T039 create command, T049 dialog).
- **US5 (Phase 7, P2)**: Depends on US1 and on US7 (`AcknowledgementAccessHelper`, `AcknowledgementOwnerNoticeEmail`). It extends `acknowledgementRequestUpdater.ts`, which US3 creates (T073). If US3 is not done yet, create that file in T096.
- **US4 (Phase 8, P2)**: Depends on US1 (T041 recorder). Independent of US5 and US7.
- **US6 (Phase 9, P3)**: Depends on US1. Its email and page parts depend on US2, and its report part on US3.
- **Polish (Phase 10)**: Depends on the stories being delivered.

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─▶ US1 (MVP) ─┬─▶ US2 ─┬─▶ US3
                                    │        └─▶ US6 (email/page parts)
                                    ├─▶ US7 ─▶ US5
                                    ├─▶ US4
                                    └─▶ US6 (core)
                         all ─▶ Polish
```

### Within Each User Story

- Write the tests first and confirm they fail before implementing.
- Then build in this order: schema, command, route, processor/task, client store, UI.
- Tasks that edit the same file (`acknowledgementRequests.ts`, `acknowledgementRecorder.ts`, `acknowledgementRequestUpdater.ts`, `AcknowledgementBanner.tsx`, `app/actions/definitions/acknowledgements.tsx`) run sequentially in ID order.

### Parallel Opportunities

- Setup: T002–T007 together after T001.
- Foundational: the models T010–T016 together, along with T009, T018, T019, T025 and T026. The tests T027–T031 together once the helpers exist.
- Each story's test tasks marked [P] run together.
- After Foundational: US4 and US7 can run in parallel with US2 and US3 if staffed, because they touch different command and route files. The exceptions are the shared `acknowledgementRequests.ts` route and `acknowledgementRequests.test.ts`, which need coordination.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "T032 acknowledgementRequestCreator tests in server/commands/acknowledgementRequestCreator.test.ts"
Task: "T033 route tests in server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts"
Task: "T034 confirm command tests in server/commands/acknowledgementRecorder.test.ts"
Task: "T035 confirm route tests in server/routes/api/acknowledgements/acknowledgements.test.ts"
Task: "T036 notifications task tests in server/queues/tasks/AcknowledgementRequestNotificationsTask.test.ts"
Task: "T037 websocket payload tests in server/queues/processors/WebsocketsProcessor.test.ts"

# Independent client pieces once the store actions (T047) exist:
Task: "T044 notification rendering in app/models/Notification.ts and app/scenes/Settings/Notifications.tsx"
Task: "T048 Request acknowledgement action in app/actions/definitions/acknowledgements.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T052 server/utils/AcknowledgementLinkHelper.test.ts"
Task: "T053 server/routes/api/acknowledgementLinks/acknowledgementLinks.test.ts"
Task: "T054 server/queues/tasks/AcknowledgementRemindersTask.test.ts"
Task: "T057 AcknowledgementRequestEmail.tsx"
Task: "T058 AcknowledgementReminderEmail.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T074 sanitizeValue TAB/CR in shared/utils/csv.ts"
Task: "T075 pdfkit renderer in server/utils/AcknowledgementPdfRenderer.ts"
Task: "T080 documentAcknowledgementsPath in app/utils/routeHelpers.ts"
```

## Parallel Example: User Stories 4 and 7 (different developers)

```bash
Task: "T086 server/models/helpers/AcknowledgementAccessHelper.ts"       # US7
Task: "T108 recordable() in server/commands/acknowledgementRecorder.ts" # US4
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1): request, banner, To confirm, in-app confirm, live progress.
3. **STOP and VALIDATE**: quickstart Q1–Q8.
4. Demo internally. Ship only to audiences who already have access, because US7 grants are not in yet.

### Incremental Delivery

1. Foundation, then US1 (MVP core loop).
2. Add US2 (email link and reminders) to reach frontline staff (goal G2).
3. Add US3 (Report and evidence export) to cover compliance (goal G1). This completes the P1 set.
4. Add US7 (access grants) so audiences with guests are safe.
5. Add US5 (manage, rounds, close, withdraw, group sync, auto-close).
6. Add US4 (in-person and CSV).
7. Add US6 (packs).
8. Polish: MCP, settings toggle, team deletion, scale, quickstart validation.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Then: developer A takes US1 followed by US2, developer B takes US3 (report and export against factory data), and developer C takes US7 followed by US4.
3. Then US5 and US6, and finally Polish.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- The [Story] label maps each task to a spec user story for traceability.
- `data-model.md` is canonical for field constraints. If a task and the data model disagree, the data model wins, and the task should be fixed.
- Never record anything on GET. Per-person data leaves the server only through `acknowledgementRequests.report`.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.
