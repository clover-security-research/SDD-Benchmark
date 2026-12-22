---

description: "Task list for implementing Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

**Input**: Design documents from `/specs/001-policy-acknowledgements/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, email-confirm.md, evidence-export.md, realtime-and-mcp.md), quickstart.md

**Tests**: Included. The plan lists collocated `*.test.ts` files for every model, command, route, task, processor and MCP tool, research.md R20 defines the test approach, and quickstart.md names the test files to run. AGENTS.md also requires unit tests for business logic. Decision (no one was available to confirm): treat these as explicitly requested and write each story's tests first. Server test files that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Field constraints**: `data-model.md` is the canonical source for every field's type, nullability, defaults, enum values, indexes and validation. Tasks cite fields as `data-model.md` `Entity.field` instead of repeating the rules. A task states a constraint only when it narrows or adds to the canonical definition.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every task names exact file paths

## Path Conventions

Outline monorepo: `server/` (Koa API, Sequelize, queues), `app/` (React and MobX client), `shared/` (shared types and helpers). Tests are collocated `*.test.ts` files next to the code. No new test directories are created.

## Recorded decisions

These ambiguities came up while generating tasks. Nobody was available to answer, so each was decided here:

- **Equal-priority ordering**: US4, US5 and US6 are all P2. Phases follow the spec's numbering (US4, US5, US6). Each is independently testable after US1. The plan's phasing (US5/US6 before US4) is an equally valid order.
- **Grants at creation are in US1**: contracts/api.md `acknowledgementRequests.create` makes view grants in the creation transaction, so the US1 syncer grants access at creation. US5 adds revocation (needed for removal and withdrawal). US6 adds live group sync, later-join grants, the owner-lost-access path and the sharing-panel label.
- **Token signing is foundational**: the plan puts token sign/verify in `AcknowledgementHelper`. The US1 first email already contains the **Acknowledge** link, and the link becomes usable when US2 ships the confirm page.
- **Status computation lives in `AcknowledgementHelper`**: data-model.md mentions `AcknowledgementStatusHelper`, and the plan puts status SQL in `server/models/helpers/AcknowledgementHelper.ts`. The plan's file is used. No separate helper file is created.
- **Pack support is built in from the start where it costs nothing**: covered documents are always rows in `acknowledgement_request_documents` (one row for single-document requests), so US1 to US6 work with packs later. US7 adds nested-document resolution, per-document status, the pack banner and the multi-document email page.
- **`AcknowledgementRequest.close()` is foundational**: US2 (auto-close), US5 (manual close) and the lifecycle processor all use it. `startNextRound()` and `withdraw()` are added in US5.
- **Workspace deletion is foundational**: the evidence trigger would otherwise block `teamPermanentDeleter` as soon as any acknowledgement exists.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, shared enums, switches, error classes and event types that every later phase imports.

- [X] T001 Add `pdfkit` and `@types/pdfkit` with `yarn add pdfkit` and `yarn add -D @types/pdfkit`, updating `package.json` and `yarn.lock` (research.md R14)
- [X] T002 [P] Create `shared/types/acknowledgements.ts` with exported enums and JSDoc: `AcknowledgementRequestState` (`data-model.md` `AcknowledgementRequest.state`), `AcknowledgementClosedReason` (`data-model.md` `AcknowledgementRequest.closedReason`), `AcknowledgementTargetType` (`data-model.md` `AcknowledgementRequestTarget.type`), `AcknowledgementMethod` (`data-model.md` `Acknowledgement.method`), `AcknowledgementDeliveryKind` (`data-model.md` `AcknowledgementDelivery.kind`), `AcknowledgementStatus` (`confirmed | outstanding | overdue | left`, from data-model.md "Derived status"), `AcknowledgementLinkInvalidReason` (reasons table in contracts/email-confirm.md) and `SignInSheetRowResult` (results in contracts/api.md `importSignInSheet`); re-export from `shared/types/index.ts` if that file re-exports other type modules
- [X] T003 [P] Add `TeamPreference.PolicyAcknowledgements` to `shared/types/team.ts` with its `TeamPreferences` entry and default `true` in `TeamPreferenceDefaults` (data-model.md "Team preferences")
- [X] T004 [P] Add `PlanFeature.PolicyAcknowledgements` to `shared/types/plans.ts` so Business and Enterprise include it through `Object.values(PlanFeature)` (data-model.md "PlanFeature", research.md R15)
- [X] T005 [P] Add `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"` and `acknowledgementRequestId?: string` on `FileOperationOptions` in `shared/types/fileOperations.ts` (data-model.md "FileOperationFormat")
- [X] T006 [P] Add `NotificationEventType.RequestAcknowledgement = "acknowledgements.requested"` in `shared/types/notifications.ts`, with app and chat on by default and the email channel off and not user-selectable in the existing defaults maps in that file (data-model.md "NotificationEventType", FR-021)
- [X] T007 [P] Add `POLICY_ACKNOWLEDGEMENTS_ENABLED` (`@IsBoolean`, default `true`) to `server/env.ts` and expose it through `server/presenters/env.ts` (data-model.md "Env", research.md R15)
- [X] T008 [P] Add `DocumentChangedError` (HTTP 409, `data.documentUpdatedAt`) and `AcknowledgementLinkInvalidError` (HTTP 403, `error: "acknowledgement_link_invalid"`, `data.reason`) with JSDoc to `server/errors.ts` (contracts/api.md, contracts/email-confirm.md)
- [X] T009 [P] Add `AcknowledgementRequestEvent` (`acknowledgementRequests.create | update | reask | close | withdraw | export`) and `AcknowledgementEvent` (`acknowledgements.create | record_in_person`) to the `Event` union in `server/types.ts`, and allow `data.acknowledgementRequestId` on `documents.add_user`/`documents.remove_user` events (data-model.md "Event names")

**Checkpoint**: Shared types compile (`yarn tsc`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, immutability, availability gates, policies, the public presenter, client models and stores. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundation (write first, they must fail)

- [X] T010 [P] Write `server/models/Acknowledgement.test.ts`: model `update`/`destroy`/bulk hooks throw; raw SQL `UPDATE` and `DELETE` on `acknowledgements` fail through the `prevent_evidence_mutation` trigger; `DELETE` succeeds only inside a transaction that ran `SET LOCAL outline.allow_evidence_delete = 'on'`; the unique key in `data-model.md` `Acknowledgement` ("Unique") rejects a second row for the same member, document and round
- [X] T011 [P] Write `server/models/AcknowledgedVersion.test.ts`: snapshotting the same `{ title, content }` twice returns one row (`data-model.md` `AcknowledgedVersion.contentHash`), different content creates a new row, updates and deletes are rejected like T010, and the row survives permanent deletion of its document
- [X] T012 [P] Write `server/models/AcknowledgementRequest.test.ts`: the partial unique index allows only one `open` request per document (`data-model.md` `AcknowledgementRequest.state`, `AcknowledgementRequest.documentId`), `close(ctx, reason)` sets the close fields and writes an `acknowledgementRequests.close` event, `refreshCounts` matches the active and confirmed members, and closing a closed request throws
- [X] T013 [P] Write `server/models/helpers/AcknowledgementHelper.test.ts`: `isAvailable`/`isEnabled` across the env flag, team preference and cloud entitlement; token sign/verify round trip, tampered payload or signature, wrong round and each reason in contracts/email-confirm.md in table order; derived status (Confirmed, Outstanding, Overdue, Left the workspace) per data-model.md "Derived status"
- [X] T014 [P] Write `server/policies/acknowledgementRequest.test.ts` covering every ability in research.md R7 for editor, admin, reader, audience member, group manager, guest and other-team users, including withdrawn requests being admin only and `createAcknowledgementRequest` being denied for drafts, templates, archived and read-only documents
- [X] T015 [P] Write `server/commands/teamPermanentDeleter.test.ts` additions: a team with requests, members, acknowledgements, versions and deliveries is deleted completely, and another team's evidence is untouched

### Implementation for Foundation

- [X] T016 Create migration `server/migrations/<timestamp>-create-acknowledgement-requests.js` (via `yarn sequelize migration:create --name=create-acknowledgement-requests`) for four tables with columns, FKs, defaults, enums, unique keys and indexes exactly as defined in `data-model.md` for `AcknowledgementRequest.id`, `.teamId`, `.documentId`, `.documentTitleSnapshot`, `.createdById`, `.message`, `.requireTypedName`, `.includeNested`, `.dueAt`, `.timezone`, `.round`, `.roundStartedAt`, `.state`, `.closedAt`, `.closedById`, `.closedReason`, `.withdrawnAt`, `.withdrawnById`, `.audienceCount`, `.confirmedCount`, `.createdAt`, `.updatedAt`; `AcknowledgementRequestDocument.id`, `.teamId`, `.requestId`, `.documentId`, `.titleSnapshot`, `.position`, `.removedAt`; `AcknowledgementRequestTarget.id`, `.teamId`, `.requestId`, `.type`, `.userId`, `.groupId` (add a CHECK that `userId` is set when `type = user` and `groupId` when `type = group`, and a partial unique index for one `everyone` row per request); `AcknowledgementAudienceMember.id`, `.teamId`, `.requestId`, `.userId`, `.nameSnapshot`, `.emailSnapshot`, `.sources`, `.addedAt`, `.addedInRound`, `.removedAt`, `.accessBlockedDocumentIds`; include a `down` that drops them in reverse order
- [X] T017 Create migration `server/migrations/<timestamp>-create-acknowledgements.js` for the three evidence tables as defined in `data-model.md` for `Acknowledgement.id`, `.teamId`, `.requestId`, `.audienceMemberId`, `.userId`, `.documentId`, `.round`, `.method`, `.versionId`, `.typedName`, `.ipAddress`, `.userAgent`, `.recordedById`, `.briefingDate`, `.createdAt`; `AcknowledgedVersion.id`, `.teamId`, `.documentId`, `.title`, `.content`, `.contentHash`, `.documentUpdatedAt`, `.revisionId`, `.createdAt`; `AcknowledgementDelivery.id`, `.teamId`, `.requestId`, `.audienceMemberId`, `.round`, `.kind`, `.slot`, `.deliveredOn`, `.suppressed`, `.createdAt`; plus the `prevent_evidence_mutation` trigger function on `acknowledgements` and `acknowledged_versions` (research.md R2); `down` drops the trigger, function and tables (depends on T016)
- [X] T018 Create migration `server/migrations/<timestamp>-add-acknowledgement-request-id-to-user-permissions.js` adding the column and index defined in `data-model.md` `UserMembership.acknowledgementRequestId` (depends on T016)
- [X] T019 [P] Create `server/models/AcknowledgementRequest.ts` (extends `IdModel`) mapping every `data-model.md` `AcknowledgementRequest` field, with `@Length({ max: 2000 })` on `data-model.md` `AcknowledgementRequest.message`, associations (`team`, `createdBy`, `documents`, `targets`, `members`), and methods `isOpen`, `findOpenForDocument(documentId, options)`, `refreshCounts(transaction)` and `close(ctx, reason)` that use `saveWithCtx` so the event is written (`data-model.md` `AcknowledgementRequest.closedAt`, `.closedById`, `.closedReason`)
- [X] T020 [P] Create `server/models/AcknowledgementRequestDocument.ts` mapping `data-model.md` `AcknowledgementRequestDocument.requestId`, `.documentId`, `.titleSnapshot`, `.position`, `.removedAt`, with a default scope ordered by `position` and an `active` scope (`removedAt IS NULL`)
- [X] T021 [P] Create `server/models/AcknowledgementRequestTarget.ts` mapping `data-model.md` `AcknowledgementRequestTarget.type`, `.userId`, `.groupId`, with a validator that enforces the conditional `userId`/`groupId` requirement and same-team ownership (data-model.md `AcknowledgementRequestTarget` "Validation")
- [X] T022 [P] Create `server/models/AcknowledgementAudienceMember.ts` mapping `data-model.md` `AcknowledgementAudienceMember.userId`, `.nameSnapshot`, `.emailSnapshot`, `.sources`, `.addedAt`, `.addedInRound`, `.removedAt`, `.accessBlockedDocumentIds`, with a typed `AudienceSources` interface for `sources`, an `active` scope and a JSDoc note that `sources` and `accessBlockedDocumentIds` are always replaced, never mutated in place
- [X] T023 [P] Create `server/models/Acknowledgement.ts` mapping every `data-model.md` `Acknowledgement` field with `updatedAt: false`, no `deletedAt`, and `@BeforeUpdate`, `@BeforeDestroy`, `@BeforeBulkUpdate` and `@BeforeBulkDestroy` hooks that throw (research.md R2); associations to `request`, `audienceMember`, `version` and `recordedBy`
- [X] T024 [P] Create `server/models/AcknowledgedVersion.ts` mapping every `data-model.md` `AcknowledgedVersion` field with the same immutability hooks as T023 and a static `snapshot(document, { transaction })` that computes `data-model.md` `AcknowledgedVersion.contentHash` from canonical JSON of `{ title, content }`, inserts with `ON CONFLICT DO NOTHING`, selects the row, and fills `data-model.md` `AcknowledgedVersion.revisionId` from the latest revision at or before `documentUpdatedAt` when one exists (research.md R4)
- [X] T025 [P] Create `server/models/AcknowledgementDelivery.ts` mapping every `data-model.md` `AcknowledgementDelivery` field, with a static `claim({ member, round, kind, slot, deliveredOn })` that inserts with `ON CONFLICT DO NOTHING` and returns whether the slot was claimed, recording a cap collision with `data-model.md` `AcknowledgementDelivery.suppressed` set to `true` (research.md R11)
- [X] T026 Add the `acknowledgementRequestId` attribute and `AcknowledgementRequest` association to `server/models/UserMembership.ts` (`data-model.md` `UserMembership.acknowledgementRequestId`) and add it to `server/presenters/membership.ts` (depends on T019)
- [X] T027 Register the seven new models in `server/models/index.ts` (depends on T019–T025)
- [X] T028 Create `server/models/helpers/AcknowledgementHelper.ts` with JSDoc on every export: `isAvailable(team)` and `isEnabled(team)` (research.md R15); `signToken`/`verifyToken` using HMAC-SHA256 over `SECRET_KEY` and `safeEqual` from `server/utils/crypto.ts`, returning the first failing reason in the contracts/email-confirm.md order and revealing reasons other than `invalid` only after the signature checks out; and status helpers that compute a member's overall and per-document status for the current round (`data-model.md` `AcknowledgementRequest.round`, `.dueAt`, `AcknowledgementAudienceMember.removedAt`) plus a reusable SQL fragment for the report (depends on T027)
- [X] T029 Extract `canShareWith(actor, document, user)` from the `documents.add_user` handler in `server/routes/api/documents/documents.ts` into `server/models/helpers/DocumentPermissionHelper.ts` (`can(actor, "manageUsers", document)`, `can(actor, "read", user)` and the guest-sharing rules), and make the route call the helper with unchanged behaviour (research.md R10)
- [X] T030 Create `server/policies/acknowledgementRequest.ts` with the cancan abilities from research.md R7 (`read`, `update`, `reask`, `close`, `withdraw`, `nudge`, `viewReport`, `export`, `confirm`, `recordInPerson`) and add `createAcknowledgementRequest` on `Document` (in `server/policies/document.ts`, requiring update or admin, a published, non-archived, non-template document and `AcknowledgementHelper.isEnabled`); register the file in `server/policies/index.ts` (depends on T028)
- [X] T031 Create `server/presenters/acknowledgementRequest.ts` (`presentAcknowledgementRequest(request, { viewer })`) returning exactly the public shape and `myStatus` in contracts/api.md, never other people's data, plus `presentAcknowledgementSignal` for the `PublicSignal` in contracts/realtime-and-mcp.md; export both from `server/presenters/index.ts` (depends on T028)
- [X] T032 Add `acknowledgementRequests.info|list|report|preview` to the read scope and `acknowledgementRequests.create|update|reask|close|withdraw|nudge|export|recordInPerson|importSignInSheet` to the write scope in `shared/helpers/AuthenticationHelper.ts` (contracts/api.md "Scopes")
- [X] T033 Create empty routers `server/routes/api/acknowledgementRequests/index.ts` and `server/routes/api/acknowledgements/index.ts` (following `server/routes/api/accessRequests/`) and mount both in `server/routes/api/index.ts`
- [X] T034 [P] Add factories `buildAcknowledgementRequest`, `buildAudienceMember`, `buildAcknowledgedVersion` and `buildAcknowledgement` to `server/test/factories.ts`
- [X] T035 In `server/commands/teamPermanentDeleter.ts`, run `SET LOCAL outline.allow_evidence_delete = 'on'` in the deletion transaction and delete from the seven evidence tables in FK-safe order scoped by `teamId` before the team is destroyed (data-model.md "Workspace deletion")
- [X] T036 [P] Create client models `app/models/AcknowledgementRequest.ts` (observable fields from the public shape in contracts/api.md, computed `isOpen`, `isOutstanding`, `progress`) and `app/models/Acknowledgement.ts`
- [X] T037 Create `app/stores/AcknowledgementRequestsStore.ts` (with `KeyedCoalescedFetch` for `fetchForDocument(documentId)` and `fetchToConfirm()`, an `observable.map` keyed by `documentId` for the open request, and a `mergeSignal` that never overwrites `myStatus`) and `app/stores/AcknowledgementsStore.ts`; register both in `app/stores/RootStore.ts` (depends on T036)

**Checkpoint**: `yarn db:migrate` succeeds, T010–T015 pass, and `yarn tsc` is clean. User stories can start.

---

## Phase 3: User Story 1 - Policy owner requests acknowledgement and audience confirms in the app (Priority: P1) 🎯 MVP

**Goal**: An editor starts a request for users, groups or Everyone with a live audience preview. Audience members see a banner and a To confirm entry, and confirm in the app against the exact version they were shown.

**Independent Test**: As an editor, start a request on a published document for two users. Sign in as each, confirm from the banner, and verify the banner state, the To confirm list and "2 of 2 confirmed" (quickstart.md scenarios 1 to 3).

### Tests for User Story 1 (write first, they must fail)

- [X] T038 [P] [US1] Write `server/commands/acknowledgementAudienceSyncer.test.ts`: union of direct users, group members and Everyone (members, viewers, guests; suspended and deleted excluded); a person in several sources appears once with merged `sources`; empty and >10,000 audiences are rejected before any insert; members who cannot read get a grant when the owner may share, or are recorded in `accessBlockedDocumentIds` otherwise
- [X] T039 [P] [US1] Write `server/commands/acknowledgementConfirmer.test.ts` for the app method: records method, version, IP, user agent and typed name; blank typed name rejected when required; stale `documentUpdatedAt` raises `DocumentChangedError`; concurrent and repeated confirmations produce one row and return the existing one; `confirmedCount` refreshes
- [X] T040 [P] [US1] Write `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` cases for `preview`, `create`, `info` and `list`: eligibility (draft, template, archived, read-only → 403), open-request conflict (400 with `openRequestId`), `dueAt` bounds, audience bounds, default due date, readers and audience members receiving only the public shape and `myStatus` from `info` and `list` (`filter: "toConfirm"` and `documentId`), and feature-disabled → 403
- [X] T041 [P] [US1] Write `server/routes/api/acknowledgements/acknowledgements.test.ts` cases for `acknowledgements.create`: session succeeds, API key and OAuth token get 403 (FR-017), non-member 403, typed name 400, 409 with `data.documentUpdatedAt`, idempotent second call
- [X] T042 [P] [US1] Write `server/queues/tasks/AcknowledgementNotificationsTask.test.ts`: one `first` delivery and email per new member per round, an in-app `RequestAcknowledgement` notification honouring app/chat settings, no email when the ledger slot is already claimed
- [X] T043 [P] [US1] Add `server/queues/processors/WebsocketsProcessor.test.ts` cases: `acknowledgementRequests.create` and `acknowledgements.create` emit only `PublicSignal` fields to document channels, and the confirming user's `user-` room gets their `myStatus`; no payload contains names, typed names, IPs or user agents
- [X] T044 [P] [US1] Write `app/stores/AcknowledgementRequestsStore.test.ts`: coalesced fetches, `mergeSignal` keeps `myStatus`, confirm updates the request and the To confirm list

### Implementation for User Story 1

- [X] T045 [US1] Create `server/commands/acknowledgementAudienceSyncer.ts` with JSDoc: `resolve(request, targets, { transaction })` using set-based SQL per research.md R9; `sync(ctx, request)` that diffs against active members, bulk-inserts new members in batches of 1,000 filling `data-model.md` `AcknowledgementAudienceMember.nameSnapshot`, `.emailSnapshot`, `.sources`, `.addedAt`, `.addedInRound`, and replaces (never mutates) `sources` on existing members; enforces the 1 to 10,000 bound from data-model.md `AcknowledgementRequest` "Validation" before any write; for each member who cannot read a covered document, creates a `UserMembership` grant (`permission: Read`, `createdById: request.createdById`, `data-model.md` `UserMembership.acknowledgementRequestId`) when `DocumentPermissionHelper.canShareWith(owner, document, user)` passes, otherwise sets `data-model.md` `AcknowledgementAudienceMember.accessBlockedDocumentIds` by replacement; grant events are `documents.add_user` with `data.acknowledgementRequestId`; returns added member IDs and blocked people; calls `request.refreshCounts` (depends on T029)
- [X] T046 [US1] Create `server/commands/acknowledgementRequestCreator.ts`: in one transaction, lock-free create of the request (filling `data-model.md` `AcknowledgementRequest.documentTitleSnapshot`, `.timezone` from the creator, `.roundStartedAt`, `.round`), one `AcknowledgementRequestDocument` row for the starting document at `position` 0, targets, and the audience through T045; map the partial-unique-index violation to `ValidationError("This document already has an open acknowledgement request")` with `data.openRequestId`; write the `acknowledgementRequests.create` event; in `afterCommit` schedule `AcknowledgementNotificationsTask` with non-fatal scheduling (depends on T045)
- [X] T047 [US1] Create `server/commands/acknowledgementConfirmer.ts` with `confirmInApp(ctx, { request, member, documentId, documentUpdatedAt, typedName })`: read the request under `LOCK.KEY_SHARE`, lock the document with `LOCK.NO_KEY_UPDATE` and `lock.of: Document`, compare `updatedAt` and throw `DocumentChangedError` on mismatch, snapshot via `AcknowledgedVersion.snapshot`, insert with `ON CONFLICT DO NOTHING RETURNING *` and fall back to selecting the existing row (research.md R19); fill `data-model.md` `Acknowledgement.method`, `.round`, `.versionId`, `.typedName` (trimmed, required only when the request requires it and the method is app or email), `.ipAddress`, `.userAgent` (truncated to the column length); write the `acknowledgements.create` event with `data.method`, `round`, `documentId` only when a row was inserted; refresh counts. Structure the module so email and in-person methods can be added later
- [X] T048 [US1] Create `server/routes/api/acknowledgementRequests/schema.ts` zod schemas for `preview`, `create`, `info` and `list` per contracts/api.md, validating `data-model.md` `AcknowledgementRequest.message` and `AcknowledgementRequest.dueAt` (default now + 14 days) and `list` `limit` ≤ 100
- [X] T049 [US1] Implement `acknowledgementRequests.preview` (rate limit `OneHundredPerMinute`, counts only), `create`, `info` (by `id` or `documentId`, with `policies`) and `list` (`toConfirm` and `documentId` modes, public presenter only, closed history for owners and admins) in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`, keeping handlers thin and calling `AcknowledgementHelper.isEnabled` (depends on T046, T048)
- [X] T050 [US1] Create `server/routes/api/acknowledgements/schema.ts` and implement `acknowledgements.create` in `server/routes/api/acknowledgements/acknowledgements.ts` with `auth({ type: AuthenticationType.APP })`, `authorize(user, "confirm", request)` and `authorize(user, "read", document)`, returning `{ acknowledgement, request }` per contracts/api.md (depends on T047)
- [X] T051 [P] [US1] Create `server/emails/templates/AcknowledgementRequestedEmail.tsx` (`BaseEmail`, subject "Please confirm: <title> (due <date>)", owner name, message, due date in the recipient's timezone, first 600 characters of `DocumentHelper.toPlainText`, **Open policy** and **Acknowledge** links using `AcknowledgementHelper.signToken`, no unsubscribe category) with a `beforeSend` that reloads member, request, user and team and returns `false` per the guard list in contracts/email-confirm.md
- [X] T052 [US1] Create `server/queues/tasks/AcknowledgementNotificationsTask.ts`: for given member IDs and round, claim the `first` ledger slot through `AcknowledgementDelivery.claim` (`data-model.md` `AcknowledgementDelivery.slot`, `.deliveredOn` in the recipient's local date), enqueue `AcknowledgementRequestedEmail` at low priority only when claimed, and create `RequestAcknowledgement` notifications through the existing notification path in batches (depends on T051)
- [X] T053 [US1] Handle `RequestAcknowledgement` notifications in `server/queues/processors/NotificationsProcessor.ts` and `server/models/helpers/NotificationHelper.ts` so app and chat channels respect user settings and no generic notification email is sent (FR-021)
- [X] T054 [US1] Handle `acknowledgementRequests.*` and `acknowledgements.create` in `server/queues/processors/WebsocketsProcessor.ts`: emit `entities` with `presentAcknowledgementSignal` to `getDocumentEventChannels` for each covered document, and `{ id, myStatus }` to `user-${userId}` for the confirming person (contracts/realtime-and-mcp.md)
- [X] T055 [US1] Add `preview`, `create`, `confirm` (handling 409 by reloading the document and flagging "review the latest version") and websocket `entities` handling for `acknowledgementRequests` to `app/stores/AcknowledgementRequestsStore.ts` and `app/components/WebsocketProvider.tsx`
- [X] T056 [P] [US1] Create `app/components/AcknowledgementRequestDialog/` (`index.tsx` plus subcomponents): user and group pickers reused from `app/components/Sharing/`, an Everyone option, debounced live preview counts (total, grants to guests and others, blocked, over limit), due date (default 14 days), message, typed-name option; show the blocked list returned by create
- [X] T057 [US1] Add a **Request acknowledgement** action to `app/actions/definitions/documents.tsx`, visible only when `policies.createAcknowledgementRequest` allows it, that opens the dialog (depends on T056)
- [X] T058 [P] [US1] Create `app/scenes/Document/components/AcknowledgementBanner.tsx` and render it from `app/scenes/Document/components/Notices.tsx`: shows "<owner> asked you to read and confirm this policy by <date>" and **I've read and understood** (with typed-name field when required) for outstanding members, "You confirmed on <date>" after confirming, progress "x of y confirmed" for every reader; use `useComputed` for `isOutstanding` and stable props
- [X] T059 [US1] Add a **To confirm** tab to `app/scenes/Home.tsx` (new `HomeTab` value and `/home/to-confirm` route) that lists `fetchToConfirm()` results with document links and due dates

**Checkpoint**: US1 works end to end (quickstart.md scenarios 1 to 3) and T038–T044 pass.

---

## Phase 4: User Story 2 - Frontline staff acknowledge from the email without signing in (Priority: P1)

**Goal**: The email **Acknowledge** link opens a mobile-first confirm page that records nothing on load. One explicit tap records a "from email" acknowledgement. Reminders follow the slot schedule and the daily cap, and requests auto-close 30 days after the due date.

**Independent Test**: Start a request for a viewer, open the Acknowledge link without a session, confirm, and verify the record, method, version and page. Then verify the link no longer offers confirm and reminders stop (quickstart.md scenarios 4 to 6).

### Tests for User Story 2 (write first, they must fail)

- [X] T060 [P] [US2] Add `acknowledgements.emailInfo` and `acknowledgements.emailConfirm` cases to `server/routes/api/acknowledgements/acknowledgements.test.ts`: valid link returns only covered documents and nothing is recorded; each invalid reason returns 403 with no document content; confirm records `method: email` with the browser's IP and user agent; typed name required; stale version → 409; second confirm and reopen return the existing confirmation; rate-limit middleware is applied
- [X] T061 [P] [US2] Write `server/queues/tasks/AcknowledgementRemindersTask.test.ts` with fake timers: one reminder per slot (`due-3d`, `due`, `week-<n>`) per outstanding member per round, at most one acknowledgement email per person per request per local day (cap collision recorded as suppressed), none after confirming, closing or turning the feature off, the recipient's timezone falling back to the request's, and auto-close at due date + 30 days with `closedReason: expired`
- [X] T062 [P] [US2] Add email send-path tests in `server/emails/templates/NotificationEmails.test.ts` (or a new collocated `server/emails/templates/AcknowledgementEmails.test.ts`): `beforeSend` returns `false` and the mailer is not called for a confirmed, removed, suspended or closed-request recipient

### Implementation for User Story 2

- [X] T063 [US2] Add `confirmFromEmail(ctx, { member, request, versions, typedName, ip, userAgent })` to `server/commands/acknowledgementConfirmer.ts`: in one transaction records `method: email` acknowledgements for every outstanding active covered document, applying the same version, typed-name and idempotency rules as `confirmInApp` (`data-model.md` `Acknowledgement.method`, `.typedName`, `.ipAddress`, `.userAgent`); the event actor is the member's user
- [X] T064 [US2] Implement `acknowledgements.emailInfo` (rate limit `TwentyFivePerMinute`) and `acknowledgements.emailConfirm` (rate limit `TenPerMinute`) in `server/routes/api/acknowledgements/acknowledgements.ts` and their schemas in `server/routes/api/acknowledgements/schema.ts`, without `auth()`, validating with `AcknowledgementHelper.verifyToken`, throwing `AcknowledgementLinkInvalidError`, and returning the shapes in contracts/api.md; `emailInfo` returns `DocumentHelper.toJSON` content with short-lived signed attachment URLs and mentions rendered without links (research.md R6) (depends on T063)
- [X] T065 [US2] Add `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex` for `/acknowledge/*` responses in `server/routes/app.ts`, and make sure the server records nothing for a GET of that path (contracts/email-confirm.md "Headers")
- [X] T066 [P] [US2] Create `server/emails/templates/AcknowledgementReminderEmail.tsx` (subject "Reminder: please confirm <title> (due <date>)" or "Overdue: …" after the due date, same body and `beforeSend` guard as T051, including the check that the ledger row exists and isn't suppressed)
- [X] T067 [US2] Create `server/queues/tasks/AcknowledgementRemindersTask.ts` extending `CronTask` (`TaskInterval.Hour`, partitioned with `getPartitionWhereClause()` on request IDs): for open requests on enabled teams, compute each outstanding member's due slots in their timezone (fallback `data-model.md` `AcknowledgementRequest.timezone`, then UTC), claim each slot through `AcknowledgementDelivery.claim` respecting the daily cap, enqueue `AcknowledgementReminderEmail` only when claimed; close requests where now > `dueAt` + 30 days with `close(ctx, "expired")` (depends on T066)
- [X] T068 [P] [US2] Create `app/scenes/AcknowledgeConfirm/index.tsx` (lazy loaded): loads `acknowledgements.emailInfo` after mount; shows team header, "Confirming as <name> — not you? Don't confirm.", message, due date, each covered document in the read-only `Editor` without navigation, comments, search or sharing; a labelled, `aria-required` typed-name field when required; one **I've read and understood** button disabled until a required name is filled; success, already-confirmed, 409 reload and per-reason invalid states with a **Sign in** link for `superseded`, `closed` and `removed` (contracts/email-confirm.md)
- [X] T069 [US2] Route `/acknowledge/:token` to the confirm scene for anonymous and signed-in sessions in `app/routes/index.tsx` (and ensure `app/routes/authenticated.tsx` does not shadow it) (depends on T068)

**Checkpoint**: US1 and US2 both work independently (quickstart.md scenarios 4 to 6) and T060–T062 pass.

---

## Phase 5: User Story 3 - Owner follows progress and exports audit evidence (Priority: P1)

**Goal**: Owners and admins see a filterable per-person Report tab with live updates, can nudge outstanding members, and can export an evidence ZIP with the CSV and every acknowledged version as PDF and HTML.

**Independent Test**: With some people confirmed against different versions, open the Report as owner, check statuses and filters, export, and verify the CSV rows and version files (quickstart.md scenarios 7 and 8).

### Tests for User Story 3 (write first, they must fail)

- [X] T070 [P] [US3] Add `report`, `nudge` and `export` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: readers and audience members get 403 from `report`; owners and admins get rows with status, method, recorder, typed name, briefing date, version, `confirmedEarlierVersion`, IP and user agent; filters by status, group, method and query combine with `Op.and`; earlier rounds are returned; Left the workspace members are excluded from outstanding totals; admins can report and export when the preference is off; `nudge` twice in a day reports `queued: 0` on the second call; `export` creates a `FileOperation` with the right format and options
- [X] T071 [P] [US3] Write `server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts`: ZIP layout, CSV header block and columns per contracts/evidence-export.md, one row per member × round × covered document, formula-injection escaping, a PDF and HTML per distinct acknowledged version plus the current version, missing current version noted in README.txt after permanent deletion
- [X] T072 [P] [US3] Write `server/utils/EvidencePdfRenderer.test.ts`: renders headings, paragraphs, lists, tables, code and quotes to a non-empty PDF buffer whose text contains the version ID and timestamp on every page

### Implementation for User Story 3

- [X] T073 [P] [US3] Create `server/presenters/acknowledgementReportRow.ts` returning the `AcknowledgementReportRow` shape in contracts/api.md (name from `data-model.md` `AcknowledgementAudienceMember.nameSnapshot` or current name, `.emailSnapshot`, `.accessBlockedDocumentIds`, `recordedBy` only for in-person, `confirmedEarlierVersion` from `data-model.md` `AcknowledgedVersion.documentUpdatedAt` versus the document's current `updatedAt`); export from `server/presenters/index.ts`
- [X] T074 [US3] Add a report query to `server/models/helpers/AcknowledgementHelper.ts` that pages rows for a request and round with SQL-computed status, filters combined with `Op.and`, removed members included only when they have acknowledgements, `rounds` summaries and `totals` (contracts/api.md `report`)
- [X] T075 [US3] Implement `acknowledgementRequests.report` (`viewReport`, `limit` ≤ 250, allowed for admins when the preference is off but the team is entitled), `acknowledgementRequests.nudge` (`TenPerHour`, claims `nudge-<localDate>` slots via `AcknowledgementDelivery.claim`, enqueues `AcknowledgementReminderEmail`, returns `{ queued, skipped }`) and `acknowledgementRequests.export` (`TenPerHour`, creates the `FileOperation` and writes the `acknowledgementRequests.export` event) with schemas in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts` (depends on T073, T074)
- [X] T076 [P] [US3] Create `server/utils/EvidencePdfRenderer.ts` using `pdfkit` to walk ProseMirror JSON and stamp the version ID, timestamp and page number on every page; prefer an edition-registered HTML-to-PDF renderer when one exists (research.md R14)
- [X] T077 [US3] Create `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts` producing the ZIP with `yazl` per contracts/evidence-export.md: streamed `evidence.csv` (BOM, RFC 4180, formula guard, batches of 1,000), `README.txt`, and `versions/` PDF and HTML files (`DocumentHelper.toHTML` with inlined small images); snapshot each covered document's current version with `AcknowledgedVersion.snapshot` if missing; upload through `FileStorage`, update the `FileOperation`, and send `ExportSuccessEmail` or `ExportFailureEmail` to the export's `userId` (depends on T076)
- [X] T078 [US3] Route `FileOperationFormat.AcknowledgementEvidence` to the new task in `server/queues/processors/FileOperationCreatedProcessor.ts` (depends on T077)
- [X] T079 [P] [US3] Create `app/scenes/Document/components/AcknowledgementReport/` (lazy loaded): virtualised rows with status, date, method, recorded by, typed name, briefing date, version (flagging earlier versions), IP and browser; filters by status, group and method; collapsed "Earlier rounds"; **Nudge** and **Export evidence** buttons gated by `policies`; refetch `acknowledgementRequests.report` debounced 1s through `KeyedCoalescedFetch` when a signal for the request arrives
- [X] T080 [US3] Add `fetchReport`, `nudge` and `export` to `app/stores/AcknowledgementRequestsStore.ts`, route `/doc/:slug/acknowledgements` beside History in `app/routes/authenticated.tsx`, and add a **View report** action in `app/actions/definitions/documents.tsx` gated by `policies.viewReport` (depends on T079)

**Checkpoint**: All P1 stories work (quickstart.md scenarios 1 to 8). This is the full MVP for design partners.

---

## Phase 6: User Story 4 - Group managers record in-person briefings (Priority: P2)

**Goal**: Managers of audience groups record attendees in person from a picker or a CSV sign-in sheet, limited to members of groups they manage, with per-row results.

**Independent Test**: As a group manager whose group is in the audience, record two members and import a CSV with valid, unknown and out-of-scope emails; verify records, recorder, briefing dates and per-row results (quickstart.md scenario 9).

### Tests for User Story 4 (write first, they must fail)

- [X] T081 [P] [US4] Write `server/commands/acknowledgementSignInSheetImporter.test.ts`: every result type, case-insensitive exact email match within the team, the 2,001st data row rejects the whole sheet with nothing recorded (limit enforced while streaming), missing `email` header and malformed CSV rejected, an attachment from another team or user rejected
- [X] T082 [P] [US4] Add `recordInPerson` and `importSignInSheet` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and in-person cases to `server/commands/acknowledgementConfirmer.test.ts`: only managers of a targeted group (any group for Everyone) are authorized; people outside the manager's groups or the audience are rejected; future briefing dates and dates before the round started are `invalid_date`; already-confirmed people keep their existing record

### Implementation for User Story 4

- [X] T083 [US4] Add `recordInPerson(ctx, { request, recorder, userIds, briefingDate })` to `server/commands/acknowledgementConfirmer.ts`: per person, check active audience membership, current membership of a group the recorder manages (`GroupPermission.Admin`; targeted group, or any group for Everyone) and outstanding status; record one `method: in_person` acknowledgement per active covered document against the current version snapshot, filling `data-model.md` `Acknowledgement.recordedById`, `.briefingDate` (default today in the recorder's timezone), `.ipAddress` (the recorder's) and no typed name; return per-person results; write one `acknowledgements.record_in_person` event with `data.count`
- [X] T084 [US4] Create `server/commands/acknowledgementSignInSheetImporter.ts`: authorize the attachment (`read`, same team and user), stream it from `FileStorage` through `@fast-csv/parse` with headers, stop and reject at data row 2,001, require `email` and accept optional ISO `date`, resolve users with `lower(email) = lower(:email)` within the team, and pass each row through `recordInPerson` in one transaction; return `results` and `summary` (depends on T083)
- [X] T085 [US4] Implement `acknowledgementRequests.recordInPerson` (`userIds` 1..500) and `acknowledgementRequests.importSignInSheet` with schemas in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, authorized by `recordInPerson` (depends on T084)
- [X] T086 [P] [US4] Create `app/components/AcknowledgementInPersonDialog/` with a picker of eligible members, a briefing date field, CSV upload through the existing attachment upload helper (`AttachmentPreset.Import`, `text/csv`) and a per-row results table; add `recordInPerson` and `importSignInSheet` to `app/stores/AcknowledgementRequestsStore.ts`
- [X] T087 [US4] Add a **Record in person** entry to the banner menu in `app/scenes/Document/components/AcknowledgementBanner.tsx` and to `app/actions/definitions/documents.tsx`, gated by `policies.recordInPerson` (depends on T086)

**Checkpoint**: US4 works independently (quickstart.md scenario 9).

---

## Phase 7: User Story 5 - Owner manages an open request: audience, due date, rounds, close, withdraw (Priority: P2)

**Goal**: Owners change audience, due date, message and typed-name setting, start a new round, close, or withdraw a request. Withdrawal never deletes acknowledgements. Document lifecycle events close the request.

**Independent Test**: Run a request through audience changes, a due-date change, a second round and closing, and separately withdraw one after a confirmation; verify state, emails, banners and retained acknowledgements (quickstart.md scenario 10).

### Tests for User Story 5 (write first, they must fail)

- [X] T088 [P] [US5] Add `update`, `reask`, `close` and `withdraw` cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts`: added people get first emails and grants; removed people lose banner and reminders and keep acknowledgements; due-date change moves slots and Overdue; reask increments the round, makes everyone outstanding and invalidates old links; closed and withdrawn requests reject update, reask, nudge and confirm with 403; withdraw with zero acknowledgements deletes (`deleted: true`), withdraw with acknowledgements retains a withdrawn request visible only to admins
- [X] T089 [P] [US5] Write `server/commands/acknowledgementRequestWithdrawer.test.ts`: request-made grants are revoked and other memberships are untouched; the audit event is written before a hard delete; acknowledgements are never deleted
- [X] T090 [P] [US5] Write `server/queues/processors/AcknowledgementDocumentLifecycleProcessor.test.ts`: `documents.archive`, `documents.delete`, `documents.move` to another collection and `documents.permanent_delete` close the open request with the matching reason, and evidence rows are unchanged

### Implementation for User Story 5

- [X] T091 [US5] Add `startNextRound(ctx)` (increments `data-model.md` `AcknowledgementRequest.round` and resets `AcknowledgementRequest.roundStartedAt`) and `withdraw(ctx)` (`data-model.md` `AcknowledgementRequest.withdrawnAt`, `.withdrawnById`) to `server/models/AcknowledgementRequest.ts`, both requiring `isOpen`
- [X] T092 [US5] Add revocation to `server/commands/acknowledgementAudienceSyncer.ts`: when a member is soft-removed (`data-model.md` `AcknowledgementAudienceMember.removedAt`) without any acknowledgement, delete only their memberships where `data-model.md` `UserMembership.acknowledgementRequestId` matches, one by one with request context so `documents.remove_user` events carry `data.acknowledgementRequestId`; export a `revokeAll(ctx, request)` for withdrawal
- [X] T093 [US5] Create `server/commands/acknowledgementRequestWithdrawer.ts`: lock the request with `LOCK.NO_KEY_UPDATE` and `lock.of: AcknowledgementRequest`, revoke grants, write the `acknowledgementRequests.withdraw` event, then hard-delete the request and its members, targets, deliveries and covered documents when it has zero acknowledgements, or mark it withdrawn otherwise (depends on T091, T092)
- [X] T094 [US5] Implement `acknowledgementRequests.update` (target add and remove, `everyone`, `dueAt`, `message`, `requireTypedName`; re-sync through the syncer; queue first emails for new members after commit), `reask` (lock, `startNextRound`, queue first emails for all active members), `close` (`close(ctx, "manual")`) and `withdraw` with schemas in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts` and `schema.ts`, validating `data-model.md` `AcknowledgementRequest.dueAt` and `.message` on update (depends on T093)
- [X] T095 [US5] Make `list` and `info` hide withdrawn requests from non-admins and support `includeWithdrawn` for admins in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`
- [X] T096 [P] [US5] Create `server/queues/processors/AcknowledgementDocumentLifecycleProcessor.ts` that closes the open request on document archive, delete, move to another collection and permanent delete with the matching `data-model.md` `AcknowledgementRequest.closedReason`
- [X] T097 [US5] Add a manage menu (Edit request reusing `AcknowledgementRequestDialog` in edit mode, **Ask everyone again**, **Close**, **Withdraw** with confirmation dialogs) to the Report tab and banner, store methods `update`, `reask`, `close` and `withdraw` in `app/stores/AcknowledgementRequestsStore.ts`, and removal of withdrawn requests from non-admin views on the `withdraw` signal

**Checkpoint**: US5 works independently (quickstart.md scenario 10).

---

## Phase 8: User Story 6 - Groups stay in sync and everyone in the audience can open what they must confirm (Priority: P2)

**Goal**: Group joins and leaves update open requests' audiences, with grants and revocations that follow sharing rules, shown in the sharing panel.

**Independent Test**: Add and remove users from an audience group during an open request; verify audience membership, grants, emails and report rows (quickstart.md scenario 11).

### Tests for User Story 6 (write first, they must fail)

- [X] T098 [P] [US6] Write `server/queues/processors/AcknowledgementAudienceProcessor.test.ts`: `groups.add_user` adds the member, grants access and queues a first email; `groups.remove_user` removes unconfirmed members without another source and revokes their grant, keeps confirmed members; `groups.delete` re-syncs; guests are blocked when guest sharing is off; when the owner can no longer edit, the member is added without a grant and current owners are notified; closed requests are ignored

### Implementation for User Story 6

- [X] T099 [US6] Create `server/queues/processors/AcknowledgementAudienceProcessor.ts` listening to `groups.add_user`, `groups.remove_user` and `groups.delete`, finding open requests targeting the group through the `(groupId)` index on `data-model.md` `AcknowledgementRequestTarget.groupId`, re-syncing each through `acknowledgementAudienceSyncer` (keeping members who confirmed in any round, per FR-009) and scheduling first emails after commit
- [X] T100 [US6] Extend `server/commands/acknowledgementAudienceSyncer.ts` so grants for later joins check `DocumentPermissionHelper.canShareWith` against the requesting owner at that moment; when the owner can no longer edit or share, skip the grant, record the document in `data-model.md` `AcknowledgementAudienceMember.accessBlockedDocumentIds` by replacement, and create an in-app notification for current owners (US6-AS6)
- [X] T101 [P] [US6] Show "Added for acknowledgement request by <owner>" for memberships with `acknowledgementRequestId` in `app/components/Sharing/Document/DocumentMemberListItem.tsx`, adding the field to the client membership model in `app/models/UserMembership.ts`
- [X] T102 [P] [US6] Show people who can't open the policy ("Can't open the policy") in the Report tab rows in `app/scenes/Document/components/AcknowledgementReport/` and in the dialog result in `app/components/AcknowledgementRequestDialog/`

**Checkpoint**: US6 works independently (quickstart.md scenario 11).

---

## Phase 9: User Story 7 - Policy packs (Priority: P3)

**Goal**: A request can cover a document and its nested documents as a fixed set, with per-document status, a pack counter and a next link, and a single email confirmation for the whole pack.

**Independent Test**: Start a pack request, confirm some documents, and verify per-document banners, the counter, the next link and overall status; confirm the rest from email (quickstart.md scenario 12).

### Tests for User Story 7 (write first, they must fail)

- [X] T103 [P] [US7] Add pack cases to `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/commands/acknowledgementConfirmer.test.ts`: covered set fixed at creation in depth-first order; nested documents added later are not covered until an owner updates `documentIds`; overall status is Confirmed only when every active covered document is confirmed; `myStatus.documents` and `nextDocumentId` are correct; `emailConfirm` records every outstanding covered document; archived or deleted covered documents keep their acknowledged versions

### Implementation for User Story 7

- [X] T104 [US7] Resolve nested documents in depth-first tree order in `server/commands/acknowledgementRequestCreator.ts` when `includeNested` is set (`data-model.md` `AcknowledgementRequest.includeNested`, `AcknowledgementRequestDocument.position`, `.titleSnapshot`), and evaluate grants per covered document parent-first in `server/commands/acknowledgementAudienceSyncer.ts` (research.md R10)
- [X] T105 [US7] Support `documentIds` on `acknowledgementRequests.update` in `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts`: add rows and soft-remove rows with `data-model.md` `AcknowledgementRequestDocument.removedAt`, never deleting them, then re-run grants
- [X] T106 [US7] Return per-document status and `nextDocumentId` in `myStatus` from `server/presenters/acknowledgementRequest.ts` and per-document status in report rows and export CSV rows (`server/presenters/acknowledgementReportRow.ts`, `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts`)
- [X] T107 [P] [US7] Show "x of n documents confirmed" and a link to the next unconfirmed document in `app/scenes/Document/components/AcknowledgementBanner.tsx`, and fetch the request for any covered document (not only the starting one) in `app/stores/AcknowledgementRequestsStore.ts`
- [X] T108 [P] [US7] Render every covered document in order with headings in `app/scenes/AcknowledgeConfirm/index.tsx`, send all `versions` on confirm, and mention "and N more documents" in `server/emails/templates/AcknowledgementRequestedEmail.tsx` and `AcknowledgementReminderEmail.tsx`
- [X] T109 [P] [US7] Add an **Include nested documents** option with the covered list from `preview` to `app/components/AcknowledgementRequestDialog/`

**Checkpoint**: US7 works independently (quickstart.md scenario 12).

---

## Phase 10: User Story 8 - Assistant and integration access (Priority: P3)

**Goal**: Read-only MCP tools list and fetch requests with the same privacy rules as the app. No confirm tool exists.

**Independent Test**: With an MCP connection, list To confirm requests and fetch a request; verify results match the app and privacy rules, and that an API key can't confirm (quickstart.md scenario 14).

### Tests for User Story 8 (write first, they must fail)

- [X] T110 [P] [US8] Write `server/mcp/tools/acknowledgements.test.ts` using `server/test/McpHelper.ts`: `list_acknowledgement_requests` and `get_acknowledgement_request` return the public shape for readers and report rows only with `viewReport`; scopes are enforced; the tool list contains no acknowledgement-writing tool; tools are absent when the feature is disabled

### Implementation for User Story 8

- [X] T111 [US8] Create `server/mcp/tools/acknowledgements.ts` with `list_acknowledgement_requests` and `get_acknowledgement_request` per contracts/realtime-and-mcp.md, reusing the route logic and presenters, and register them in `server/mcp/index.ts` gated by `AcknowledgementHelper.isEnabled` and `AuthenticationHelper.canAccess`

**Checkpoint**: All user stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Audit visibility, admin settings, retention guarantees, performance and validation across stories.

- [X] T112 [P] Add the new event names (`acknowledgementRequests.create|update|reask|close|withdraw|export`, `acknowledgements.create`, `acknowledgements.record_in_person`) to `EventHelper.AUDIT_EVENTS` in `shared/utils/EventHelper.ts`, and add a case to `server/routes/api/events/events.test.ts` showing they appear with `auditLog: true` (FR-040)
- [X] T113 [P] Add the admin toggle for `TeamPreference.PolicyAcknowledgements` to `app/scenes/Settings/Preferences.tsx`, and accept `preferences.policyAcknowledgements` in `server/routes/api/teams/schema.ts` if the schema lists keys explicitly
- [X] T114 Hide the banner, To confirm tab, request action and dialog in the client when the feature is unavailable or disabled (`app/scenes/Document/components/AcknowledgementBanner.tsx`, `app/scenes/Home.tsx`, `app/actions/definitions/documents.tsx`), while keeping the Report tab reachable for admins (FR-041)
- [X] T115 [P] Add retention tests in `server/models/Acknowledgement.test.ts` covering archive, trash, `EmptyTrashTask`, `CleanupDeletedDocumentsTask`, `documents.permanent_delete`, revision cleanup, `UserDeletedProcessor` and withdrawal: acknowledgement, version and audience snapshot rows are unchanged (SC-005)
- [X] T116 [P] Add a feature-disabled test pass to `server/routes/api/acknowledgements/acknowledgements.test.ts` and `server/queues/tasks/AcknowledgementRemindersTask.test.ts`: confirm, email links and reminders stop; data is kept (FR-041)
- [X] T117 Performance spot-check per quickstart.md: seed 10,000 users, create an Everyone request (first emails queued < 5 minutes) and export it (< 15 minutes); fix any batch or query hot spots found in `server/commands/acknowledgementAudienceSyncer.ts` or `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts`
- [X] T118 Review JSDoc on every new export and run `yarn tsc`, `yarn lint` and `yarn format` across the new files in `server/`, `app/` and `shared/`
- [X] T119 Run every test file listed in quickstart.md "Automated checks" with `yarn test <file>`
- [X] T120 Run quickstart.md end-to-end scenarios 1 to 15 with the `verify-outline` skill and record screenshots and DB checks as evidence

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **US1 (Phase 3)**: Depends on Foundational.
- **US2, US3 (Phases 4 and 5)**: Depend on Foundational. They need a request and members to exist, which tests create through factories (T034). End to end, they build on US1's create flow.
- **US4, US5, US6 (Phases 6 to 8)**: Depend on Foundational and on the US1 commands they extend (`acknowledgementConfirmer`, `acknowledgementAudienceSyncer`). US6's revocation on group leave uses T092 from US5.
- **US7 (Phase 9)**: Extends US1 (creator, syncer), US2 (confirm page, emails) and US3 (report, export).
- **US8 (Phase 10)**: Depends on US1's `info`/`list` and US3's `report`.
- **Polish (Phase 11)**: After the desired stories are complete.

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┐
                              ├─▶ US3 ─┼─▶ US7
                              ├─▶ US4  │
                              ├─▶ US5 ─┴─▶ US6
                              └─▶ US8 (after US3 for report rows)
                                              └─▶ Polish
```

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models before commands, commands before routes, routes before client.
- Shared files are edited in task order: `acknowledgementRequests.ts`, `schema.ts` and `acknowledgementRequests.test.ts` are touched by several stories, so those tasks are never marked [P] against each other.

### Parallel Opportunities

- Setup: T002 to T009 in parallel after T001.
- Foundational: tests T010 to T015 in parallel; models T019 to T025 in parallel after the migrations; T034 and T036 alongside them.
- US1: tests T038 to T044 in parallel; T051, T056 and T058 in parallel with the server command work.
- US2: T066 and T068 in parallel with T063/T064.
- US3: T073 and T076 in parallel; T079 in parallel with the server tasks.
- After US1, separate developers can take US2, US3, US4 and US5 at the same time.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "T038 acknowledgementAudienceSyncer tests in server/commands/acknowledgementAudienceSyncer.test.ts"
Task: "T039 acknowledgementConfirmer tests in server/commands/acknowledgementConfirmer.test.ts"
Task: "T040 route tests in server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts"
Task: "T041 route tests in server/routes/api/acknowledgements/acknowledgements.test.ts"
Task: "T042 task tests in server/queues/tasks/AcknowledgementNotificationsTask.test.ts"
Task: "T043 websocket tests in server/queues/processors/WebsocketsProcessor.test.ts"
Task: "T044 store tests in app/stores/AcknowledgementRequestsStore.test.ts"

# Launch independent UI and email work alongside the server commands:
Task: "T051 AcknowledgementRequestedEmail in server/emails/templates/AcknowledgementRequestedEmail.tsx"
Task: "T056 AcknowledgementRequestDialog in app/components/AcknowledgementRequestDialog/"
Task: "T058 AcknowledgementBanner in app/scenes/Document/components/AcknowledgementBanner.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T070 report/nudge/export route tests"
Task: "T071 ExportAcknowledgementEvidenceTask tests"
Task: "T072 EvidencePdfRenderer tests"
Task: "T073 acknowledgementReportRow presenter in server/presenters/acknowledgementReportRow.ts"
Task: "T076 EvidencePdfRenderer in server/utils/EvidencePdfRenderer.ts"
Task: "T079 Report tab in app/scenes/Document/components/AcknowledgementReport/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: quickstart.md scenarios 1 to 3.
5. Demo the in-app loop.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → in-app request and confirm (MVP).
3. US2 → email confirmation and reminders (frontline value, G2).
4. US3 → report and evidence export (auditor value, G1). All P1 stories done: design-partner release.
5. US4, US5, US6 → in-person briefings, request management, group sync (P2).
6. US7, US8 → policy packs and assistant access (P3).
7. Polish → audit log, admin toggle, retention and performance checks.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. One developer does US1. Once US1's commands land:
   - Developer A: US2
   - Developer B: US3
   - Developer C: US5, then US6
   - Developer D: US4
3. US7 and US8 follow once US2 and US3 are in.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Never add translation strings by hand. They are extracted automatically.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.
