# Data Model: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Six new tables, two changed tables and a set of new enum values. Sequelize models live in `server/models/`, migrations are generated with `yarn sequelize migration:create`. All tables carry `teamId` so that workspace deletion and tenant scoping work as elsewhere.

## Overview

```text
AcknowledgementRequest 1 ── * AcknowledgementRound
        │ 1                          
        ├── * AcknowledgementDocument   (covered set, per round range)
        ├── * AcknowledgementMember     (audience, one per person)
        └── * AcknowledgementResponse ── 1 AcknowledgementVersion
                     (immutable)                 (immutable text snapshot)

UserMembership.acknowledgementRequestId ──> AcknowledgementRequest   (access given by a request)
FileOperation (format = acknowledgement-evidence, options.acknowledgementRequestId)
```

## Shared enums (`shared/types/acknowledgements.ts`)

| Enum | Values |
|---|---|
| `AcknowledgementRequestState` | `open`, `closed`, `withdrawn` |
| `AcknowledgementMethod` | `app`, `email`, `in_person`, `integration` |
| `AcknowledgementStatus` (derived, never stored) | `confirmed`, `outstanding`, `overdue`, `left` |
| `AcknowledgementCloseReason` | `manual`, `expired`, `document_archived`, `document_deleted` |
| `AcknowledgementAccessMode` | `grant`, `existingOnly` |
| `AcknowledgementSourceType` | `user`, `group`, `everyone` |

Validation constants in `shared/validations.ts` (`AcknowledgementValidation`): `maxAudience = 10000`, `maxSheetRows = 2000`, `maxPackDocuments = 200`, `maxMessageLength = 2000`, `maxTypedNameLength = 255`, `defaultDueDays = 14`, `autoCloseDays = 30`, `excerptLength = 600`.

---

## AcknowledgementRequest (`acknowledgement_requests`)

One ask on one document. Extends the base `IdModel` (not paranoid).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `teamId` | UUID, FK teams, cascade | |
| `documentId` | UUID, indexed, no FK | The document the request was started on. No FK so that permanent document deletion neither cascades nor is blocked. |
| `documentTitle` | string | Title at creation, refreshed on close. Lets the report name a deleted document. |
| `includeChildDocuments` | boolean, default false | Policy pack. |
| `createdById` | UUID, FK users | Who started it. Attribution for grants. |
| `audienceUserIds` | UUID[], default `{}` | Named people. |
| `audienceGroupIds` | UUID[], default `{}` | Named groups. |
| `audienceEveryone` | boolean, default false | Members, viewers and guests. |
| `accessMode` | enum `AcknowledgementAccessMode` | See research R3. |
| `message` | text, nullable | Max 2,000 characters. |
| `requireTypedName` | boolean, default false | |
| `dueAt` | timestamptz | End of the chosen due date, UTC. |
| `currentRound` | integer, default 1 | |
| `state` | enum `AcknowledgementRequestState`, default `open` | |
| `closedAt`, `closedById`, `closeReason` | timestamptz, UUID nullable, enum nullable | `closedById` is null for automatic close. |
| `withdrawnAt`, `withdrawnById` | timestamptz nullable, UUID nullable | |
| `lastReminderSlot` | timestamptz, nullable | The last reminder slot fanned out, to never send a slot twice. |
| `audienceSyncedAt` | timestamptz, nullable | Null while the first audience sync task is running ("Sending"). |
| `createdAt`, `updatedAt` | timestamptz | |

**Indexes**: `(teamId, state)`, `(documentId, createdAt)`, `(state, dueAt)` for reminder and auto-close scans.

**Validation**:

- At least one of the three audience fields is non-empty.
- `dueAt` is not before today (UTC date) on create and on any update that changes it.
- The document is published, not archived, not deleted, not a template (FR-001).
- Array attributes are replaced, never mutated in place (repository rule).

**Event namespace**: `acknowledgementRequests`.

---

## AcknowledgementRound (`acknowledgement_rounds`)

A numbered pass through the audience.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK requests, restrict | |
| `number` | integer | 1, 2, 3… |
| `startedAt` | timestamptz | Lower bound for in-person briefing dates. |
| `startedById` | UUID, FK users | |
| `createdAt` | timestamptz | |

**Indexes**: unique `(requestId, number)`.

Rows are never updated.

---

## AcknowledgementDocument (`acknowledgement_documents`)

The covered set. One row per request and covered document. A request without a pack has exactly one row.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK requests, restrict | |
| `documentId` | UUID, no FK | |
| `documentTitle` | string | Title when added. |
| `position` | integer | Order in the pack, from the document tree. |
| `addedInRound` | integer | First round in which it is required. |
| `removedInRound` | integer, nullable | Round during which it left the set. It stops being required at once and keeps its responses. |
| `active` | boolean | True while the request is open and the document is in the set. |
| `createdAt`, `updatedAt` | timestamptz | |

**Indexes**:

- unique `(requestId, documentId)`
- **partial unique `(documentId) WHERE active`**: at most one open request covers a document, directly or through a pack (FR-002).

**Required in round N** means `addedInRound <= N AND (removedInRound IS NULL)` for the current round, and `addedInRound <= N AND (removedInRound IS NULL OR removedInRound > N)` when showing an earlier round.

---

## AcknowledgementMember (`acknowledgement_members`)

One person in one request's audience (spec "Audience member"). Mutable working state, not evidence.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | Visible to owners in the report. Never an input to the link token. |
| `teamId` | UUID | |
| `requestId` | UUID, FK requests, restrict | |
| `userId` | UUID, indexed, no FK | |
| `userName`, `userEmail` | string | As of joining the audience, refreshed until the first response. Keeps a departed person readable (FR-048). |
| `sources` | JSONB | Array of `{ type, groupId?, addedAt }`. How the person came to be included. Replaced as a whole on change. |
| `addedInRound` | integer | |
| `confirmedRound` | integer, nullable | The latest round in which the person confirmed every required document. Cache for counts, To confirm and reminders. |
| `confirmedAt` | timestamptz, nullable | When that happened. |
| `hasResponded` | boolean, default false | True once any response exists in any round. Such rows are never deleted. |
| `removedAt` | timestamptz, nullable | Set when a responded person leaves every source or is removed by an owner. They stay in the report and stop being asked. |
| `lastEmailedOn` | date, nullable | UTC day of the last acknowledgement email. Enforces one per day (FR-028). |
| `linkNonce` | binary(32) | Secret random value behind the personal link. Never serialized. |
| `linkTokenHash` | string(64) | SHA-256 of the derived token. Lookup key for the Acknowledge page. |
| `createdAt`, `updatedAt` | timestamptz | |

**Indexes**: unique `(requestId, userId)`, unique `(linkTokenHash)`, `(userId, requestId)` for To confirm, `(requestId, confirmedRound)` for counts.

**Rules**:

- A member with `hasResponded = false` who loses every source is deleted, along with any request-created membership (FR-006, FR-012).
- A member with `hasResponded = true` is never deleted. `removedAt` is set instead (story 6 scenarios 4 and 9).
- `linkNonce` and `linkTokenHash` are excluded from every scope used by presenters and are added to the log sanitization key list.

**Derived status** for round N (never stored):

| Status | Condition |
|---|---|
| `left` | The user is suspended or deleted. Checked first. Excluded from the outstanding count, responses still shown (FR-043). |
| `confirmed` | `confirmedRound = N` |
| `overdue` | Not confirmed and `dueAt` has passed. |
| `outstanding` | Not confirmed and `removedAt` is null. |

Progress counts: `confirmed`, `outstanding` (includes overdue), `overdue`, `left`, `total` (confirmed plus outstanding).

---

## AcknowledgementVersion (`acknowledgement_versions`)

The text of a covered document as presented (spec "Acknowledged version"). Immutable.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | The "version identifier" in the report and export. |
| `teamId` | UUID | |
| `documentId` | UUID, no FK | |
| `revisionId` | UUID, nullable, no FK | Latest revision at snapshot time, informational. |
| `title` | string | |
| `content` | JSONB | ProseMirror document. |
| `text` | text | Markdown. |
| `contentHash` | string(64) | SHA-256 of title and canonical content JSON. |
| `documentUpdatedAt` | timestamptz | The document's `updatedAt` at snapshot time. The "version date" in the export. |
| `createdAt` | timestamptz | |

**Indexes**: unique `(documentId, contentHash)`.

**Rules**: no `updatedAt`. Updates are refused by model hooks and a database trigger. A version with no responses is deleted when its request closes. A version with responses is never deleted by the product.

---

## AcknowledgementResponse (`acknowledgement_responses`)

One person's acknowledgement of one covered document in one round (spec "Response"). **Immutable evidence.**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK requests, restrict | |
| `roundNumber` | integer | |
| `memberId` | UUID, FK members, restrict | |
| `userId` | UUID, no FK | |
| `userName`, `userEmail` | string | As they were when recorded (FR-048). |
| `documentId` | UUID, no FK | |
| `versionId` | UUID, FK versions, restrict | The exact text presented (FR-016). |
| `method` | enum `AcknowledgementMethod` | Derived on the server (research R20). |
| `typedName` | string(255), nullable | |
| `ip` | string, nullable | Normalized. |
| `userAgent` | string(512), nullable | |
| `deviceOf` | enum `self`, `recorder` | `recorder` for in-person (FR-036). |
| `recordedById` | UUID, nullable, no FK | In-person only. |
| `recordedByName` | string, nullable | |
| `briefedOn` | date, nullable | In-person only. |
| `createdAt` | timestamptz | The acknowledgement time. |

**Indexes**: **unique `(requestId, roundNumber, userId, documentId)`** (FR-017), `(requestId, roundNumber)`, `(versionId)`, `(userId)`.

**Rules**:

- No `updatedAt`, no `deletedAt`.
- `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate`, `BeforeBulkDestroy` throw.
- Database trigger raises on `UPDATE`.
- Created only by `acknowledgementConfirmer` and `acknowledgementInPersonRecorder`, with insert `ON CONFLICT DO NOTHING` followed by a read.
- Validation: `typedName` present when the request requires it and the method is not `in_person`. `recordedById`, `recordedByName` and `briefedOn` present exactly when the method is `in_person`. `recordedById` differs from `userId`.

---

## Changed tables

### `user_memberships`

| Field | Type | Notes |
|---|---|---|
| `acknowledgementRequestId` | UUID, nullable, FK requests, `ON DELETE SET NULL`, indexed | Marks a read-only document membership created by a request (FR-011, FR-012). Cleared when the membership is changed through the normal sharing routes. |

### `file_operations`

No column change. New enum value `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"`, and `FileOperationOptions` gains `acknowledgementRequestId?: string`. Policy change in research R16.

### Enum and constant additions

| Where | Addition |
|---|---|
| `shared/types/plans.ts` | `PlanFeature.Acknowledgements` |
| `shared/utils/PlanHelper.ts` | Added to `Plan.Community`. Business and Enterprise include it automatically. |
| `shared/types/team.ts`, `shared/constants.ts` | `TeamPreference.Acknowledgements`, default `true` |
| `shared/types/notifications.ts` | `NotificationEventType.AcknowledgementRequested`, `NotificationEventType.AcknowledgementRecordedInPerson` |
| `shared/types/attachments.ts` | `AttachmentPreset.AcknowledgementSheet` |
| `shared/utils/EventHelper.ts` | Nine audit event names (research R19) |
| `server/env.ts` | `ACKNOWLEDGEMENTS_ENABLED`, default `true` |
| `server/types.ts` | `AcknowledgementRequestEvent` added to the `Event` union |

---

## State transitions

```text
              create
                │
                ▼
   ┌───────── open ──────────┐
   │   update audience/due   │ ask again → currentRound + 1 (stays open)
   │   confirm / record      │
   │                         │
   │ close (owner, admin)    │ withdraw (owner, admin)
   │ due + 30 days           │
   │ document archived or    ├── no responses in any round ──► deleted
   │ deleted                 │
   ▼                         └── has responses ──► withdrawn
 closed ── withdraw (same two outcomes) ──────────────────────►
```

| Transition | Guard | Effects |
|---|---|---|
| create | `update` on document, feature on, document eligible, no active coverage, audience 1 to 10,000, due date valid | Request, round 1, covered documents written. Audience sync task scheduled after commit. Audit event. |
| update | `update`, request open | Audience diff applied (add: member, grant, first email. remove: delete or `removedAt`). Due date and message replaced. Audit event with changed field names. |
| confirm | `confirm`, version current, typed name when required | Response inserted once. `hasResponded` set. `confirmedRound` and `confirmedAt` set when all required documents are confirmed. Progress broadcast. Audit event. |
| record in person | `recordInPerson`, each person recordable | As confirm, per person and per required document, method `in_person`. Notification and email to each person. |
| ask again | `askAgain`, `expectedRound = currentRound` | New round row. `currentRound` incremented. Covered set refreshed for packs. `lastEmailedOn` and `lastReminderSlot` cleared. First email to everyone. Earlier responses untouched. |
| close | `close`, or system | `state = closed`, `closeReason` set, covered documents `active = false`, unreferenced versions removed. Grants kept. |
| withdraw | `withdraw` | No responses: hard delete of request, rounds, documents, members, grants. With responses: `state = withdrawn`, covered documents `active = false`, grants removed, responses and versions kept. |

No transition leaves `closed` or `withdrawn` back to `open`. A new cycle is a new request.

---

## Relationships to existing models

| Existing model | Relationship |
|---|---|
| `Document` | A request and its covered documents reference documents by id. The document presenter is not extended. The app asks for the request by document id. |
| `User` | Audience members, responders, recorders, requesters. Names and emails are copied into evidence rows. |
| `Group`, `GroupUser` | Audience sources. `GroupUser.permission = admin` defines who may record in person. |
| `UserMembership` | Carries access given by a request. |
| `Revision` | Referenced informally from a version. Not relied on for retention. |
| `Notification` | In-app and chat notices for new requests and in-person recordings. |
| `Event` | Audit log entries. Retained 365 days by existing cleanup. |
| `FileOperation` | Carries evidence exports. |
| `Attachment` | Carries an uploaded sign-in sheet until it is processed. |
| `Team` | Plan entitlement and workspace preference. `teamPermanentDeleter` removes all six tables in dependency order. |

## Migration order

1. Create `acknowledgement_requests`, `acknowledgement_rounds`, `acknowledgement_documents`, `acknowledgement_members`, `acknowledgement_versions`, `acknowledgement_responses` with their indexes.
2. Create the update-blocking trigger function and attach it to `acknowledgement_responses` and `acknowledgement_versions`.
3. Add `acknowledgementRequestId` to `user_memberships`, with its index created concurrently in a separate migration.
4. Add enum values (`file_operations.format` if it is a database enum, attachment preset if constrained).

Every migration has a working `down`.
