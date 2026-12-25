# Data Model: Policy Acknowledgements

Reasons for these choices are in [research.md](./research.md). All tables use UUID primary keys and `createdAt`; `updatedAt` is only present where rows change. Enums are strings validated in the model.

## Overview

```text
AcknowledgementRequest ─┬─ AcknowledgementAudience        (who was selected)
                        ├─ AcknowledgementGrant           (access it gave) ── UserMembership
                        └─ AcknowledgementRound ─┬─ AcknowledgementRoundDocument
                                                 ├─ AcknowledgementMember   (who was asked)
                                                 ├─ AcknowledgementVersion ── Attachment (retained)
                                                 ├─ Acknowledgement         (evidence)
                                                 └─ AcknowledgementDelivery (emails)
```

Foreign keys: `teamId` cascades from `teams`. Children cascade from the request or round. User references are `ON DELETE SET NULL`. `documentId` is a plain UUID **without** a foreign key everywhere below.

## New tables

### `acknowledgement_requests`

| Field | Type | Notes |
|---|---|---|
| `teamId` | uuid | |
| `documentId` | uuid | The document it was started on |
| `documentTitle` | string | Snapshot, refreshed at each round start |
| `includeChildDocuments` | boolean | Policy pack |
| `message` | text, null | Plain text, max 1,000 characters |
| `requireTypedName` | boolean | Fixed after start |
| `currentRoundId` | uuid | |
| `createdById` | uuid, null | |
| `audienceSetById` | uuid, null | Authority for later grants (FR-012) |
| `closedAt`, `closedById` | | `closedById` is null when closed automatically |
| `withdrawnAt`, `withdrawnById`, `withdrawnByName` | | Name is a snapshot |

**Indexes**: unique `(documentId)` where `closedAt IS NULL AND withdrawnAt IS NULL`; `(teamId, createdAt)`; `(documentId, createdAt)`.

### `acknowledgement_rounds`

| Field | Type | Notes |
|---|---|---|
| `requestId` | uuid | |
| `number` | integer | From 1. Unique with `requestId` |
| `startedAt`, `startedById` | | |
| `dueOn` | date | |
| `timeZone` | string | IANA zone of whoever last set the due date |
| `dueAt` | timestamptz | End of `dueOn` in `timeZone` |
| `closesAt` | timestamptz | `dueAt` + 30 days |
| `endedAt` | timestamptz, null | Set by a new round, close or withdrawal |

**Index**: `(closesAt)` where `endedAt IS NULL`.

### `acknowledgement_round_documents`

The fixed set of covered documents (FR-036): `roundId`, `documentId`, `title` (snapshot), `position` (0 is the main document, then collection order), `availableAtEnd` (boolean, set when the round ends, so later deletions do not change a finished round). Unique `(roundId, documentId)`; index `(documentId)`.

### `acknowledgement_audiences`

The selection: `requestId`, `type` (`everyone` \| `group` \| `user`), `groupId`, `userId`. Unique on all four with nulls treated as equal. `everyone` cannot be combined with other rows.

### `acknowledgement_members`

| Field | Type | Notes |
|---|---|---|
| `roundId`, `requestId` | uuid | |
| `userId` | uuid, null | |
| `userName`, `userEmail` | string | Snapshot when added; survives user deletion |
| `viaEveryone`, `viaUser` | boolean | Reasons for inclusion |
| `viaGroupIds` | uuid[] | Replaced, never mutated in place |
| `removedAt` | timestamptz, null | Left the audience after confirming in some round |

**Indexes**: unique `(roundId, userId)`; `(userId, roundId)` where `removedAt IS NULL` for To confirm.

The email link token is derived from `id` and `roundId`. It is not stored.

### `acknowledgement_versions`

| Field | Type | Notes |
|---|---|---|
| `roundId`, `documentId` | uuid | |
| `number` | integer | Assigned at capture, from 1. Shown as "Version 2". Never renumbered |
| `title` | string | |
| `content` | jsonb | Without comment marks |
| `contentHash` | char(64) | SHA-256 of the canonical title and content |
| `documentUpdatedAt` | timestamptz | Shown in the export header |

Unique `(roundId, documentId, contentHash)` and `(roundId, documentId, number)`. Capture takes a transaction advisory lock per round and document. Immutable. Unconfirmed versions are deleted when the round ends, except the last one per document, which the export uses if nobody confirmed.

Pruning leaves gaps in `number`. That is expected and keeps labels stable between exports.

### `acknowledgement_version_attachments`

`versionId` (cascade), `attachmentId` (**restrict**). Primary key on both; index `(attachmentId)`.

### `acknowledgements` — the evidence

| Field | Type | Notes |
|---|---|---|
| `teamId`, `requestId`, `roundId`, `documentId` | uuid | |
| `versionId` | uuid | **Restrict** |
| `userId` | uuid, null | |
| `userName`, `userEmail` | string | As at confirmation |
| `method` | enum | `app` \| `email` \| `in_person` \| `api` \| `mcp` |
| `typedName` | string, null | Max 255. Required when `requireTypedName`, except in person |
| `ipAddress`, `userAgent` | string, null | The recorder's when `method = in_person`. User agent is cut to 512 characters |
| `recordedById`, `recordedByName` | | In person only |
| `briefedOn` | date, null | In person only |

`createdAt` is the time of confirmation. Unique `(roundId, userId, documentId)`; index `(requestId)`; index `(versionId)`.

**Immutable**: model `BeforeUpdate` and `BeforeDestroy` hooks throw. Only the retention purge and workspace deletion remove rows, by deleting the request in SQL.

### `acknowledgement_grants`

`requestId`, `userId`, `documentId`, `userMembershipId` (null when the membership is gone), `grantedById`, `revokedAt` (someone removed the access in the sharing panel; it is not granted again until the audience is saved or a new round starts). Unique `(requestId, userId, documentId)`; index `(userMembershipId)`.

### `acknowledgement_deliveries`

`requestId`, `roundId`, `userId`, `type` (`request` \| `reminder` \| `nudge`), `scheduledOn` (date in the round's time zone).

- Unique `(roundId, userId)` where `type = 'request'`
- Unique `(requestId, userId, scheduledOn)` where `type <> 'request'`

## Changes to existing tables

| Table | Change |
|---|---|
| `user_permissions` | `isAcknowledgementGrant boolean NOT NULL DEFAULT false` |
| `file_operations` | `acknowledgementRequestId uuid NULL`, cascades from the request; indexed where not null |
| `notifications` | `acknowledgementRequestId uuid NULL`, cascades from the request; indexed where not null |

Indexes on existing tables are created concurrently in their own migrations.

## Shared types

- `PlanFeature.Acknowledgements`, `TeamPreference.Acknowledgements` (default `true`)
- `FileOperationFormat.Evidence`
- `NotificationEventType.RequestAcknowledgement` and `NotificationEventType.RecordAcknowledgement`, both on by default
- `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementRequestState`

## Derived state

### Request

| State | Condition, first match wins |
|---|---|
| Withdrawn | `withdrawnAt` is set |
| Closed | `closedAt` is set, or now ≥ `closesAt` |
| Paused | The main document is archived, a draft, deleted or gone; or the feature is off for the team |
| Open | Otherwise |

```text
            ask again (new round)
              ┌──────┐
 start ──► Open ◄────┘ ◄──► Paused        (follows the document and the feature)
              │                │
              ├── close / 30 days after due ──► Closed ──┐
              └── withdraw ───► Withdrawn ◄── withdraw ──┘
```

Withdrawing a closed request is allowed, to remove one sent by mistake from the normal history. Nothing reopens a closed or withdrawn request.

### Person, in the current round

| Status | Condition, first match wins |
|---|---|
| Left the workspace | User is deleted, suspended or missing |
| Confirmed | Every *available* covered document has a confirmation, and there is at least one |
| Needs access | Cannot open one or more available covered documents they have not confirmed |
| Overdue | Now > `dueAt` |
| Outstanding | Otherwise |

A covered document is *available* when it is published, not archived and not deleted. Once a round has ended, `availableAtEnd` replaces live availability, access is ignored, and Overdue is judged at `endedAt`.

**Progress** counts current members with `removedAt` null who have not left the workspace: `confirmed` of `total`. People who need access are in `total`.

## Validation rules

| Rule | Source |
|---|---|
| Document is published, not archived, deleted or a template | FR-001 |
| Audience resolves to 1–10,000 people before anything is written | FR-057, edge case |
| Later joiners beyond 10,000 are not added; owners see a notice | Edge case |
| `dueOn` is after today in `timeZone` | FR-004 |
| `versionId` or displayed content matches a version in the current round | FR-018 |
| `briefedOn` is between the round's start date and today in the round's time zone | FR-031 |
| Recorder is a Manager of an audience group the person is in now; not the person themselves | FR-028, FR-029 |
| Sheet has an `email` column, at most 2,000 rows and 1 MB | FR-030 |

## Permissions

New abilities, in `server/policies/acknowledgementRequest.ts` and `document.ts`:

| Ability | On | Who |
|---|---|---|
| `requestAcknowledgement` | Document | Admin who can read it, or member who can `update` it; feature on; published and active |
| `readReport` | Request | Admin; or member who can `update` the document, or `unarchive` it while archived. Works with the feature off |
| `update`, `askAgain`, `nudge`, `close` | Request | As `readReport`, while open and not paused. `close` is also allowed while paused |
| `withdraw` | Request | As `readReport`, unless already withdrawn |
| `exportEvidence` | Request | As `readReport` |
| `confirm` | Request | Current member, request open, can `read` the document |
| `recordInPerson` | Request | Manager of an audience group (any group for Everyone), can `read` the document, request open |
| `read` | Request | Can `read` a covered document, or current member. Never withdrawn ones, except with `readReport` |

Guests and viewers fail every ability except `read`, `confirm`, and `recordInPerson` for viewers who are Managers.

## Retention

| When | What happens |
|---|---|
| Round ends | Unconfirmed versions are pruned (see above) |
| Document deleted, person deleted | Nothing is removed |
| 7 years after `closedAt` or `withdrawnAt` | Request and all children are deleted; retained attachments that nothing uses are deleted |
| Workspace deleted | Requests are deleted first, then attachments, in `teamPermanentDeleter` |

A request on a document that was deleted while open still closes on schedule, which starts its seven years.
