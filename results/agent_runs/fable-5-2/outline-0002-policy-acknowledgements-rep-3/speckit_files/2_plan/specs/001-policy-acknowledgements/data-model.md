# Phase 1 Data Model: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables carry `teamId` and every query is scoped by it (FR-053). Column names follow the repository's camelCase convention. Models live in `server/models/`, migrations are generated with `yarn sequelize migration:create`.

## Overview

```text
teams ─┬─< acknowledgement_requests ─┬─< acknowledgement_request_documents >── documents (nullable)
       │                             ├─< acknowledgement_audience_members  ─── users (by id, no cascade)
       │                             ├─< acknowledgement_deliveries
       │                             └─< acknowledgements >── acknowledgement_versions
       ├─< user_memberships.acknowledgementRequestId   (grant marker)
       └─< file_operations.acknowledgementRequestId    (evidence export)
```

## 1. `acknowledgement_requests` (model `AcknowledgementRequest`)

An ask by a policy owner on one document, optionally with nested documents.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID, FK teams, CASCADE | not null |
| `documentId` | UUID, FK documents, SET NULL | the starting document; null after permanent deletion |
| `documentTitle` | STRING | snapshot, refreshed on close and withdraw |
| `createdById` | UUID, FK users, SET NULL | the requester; grants are made on this person's authority |
| `message` | TEXT, nullable | plain text, max 1,000 characters |
| `dueDate` | DATEONLY | not in the past when set |
| `requireTypedName` | BOOLEAN | default false |
| `includeChildren` | BOOLEAN | policy pack |
| `audienceEveryone` | BOOLEAN | default false |
| `audienceGroupIds` | ARRAY(UUID) | default `{}`; replaced, never mutated in place |
| `audienceUserIds` | ARRAY(UUID) | default `{}`; replaced, never mutated in place |
| `round` | INTEGER | starts at 1 |
| `roundStartedAt` | DATE | |
| `state` | ENUM `open`, `closed`, `withdrawn` | |
| `closedAt`, `closedById`, `closeReason` | DATE, UUID, ENUM `manual`, `expired`, `document` | `closedById` null when automatic |
| `withdrawnAt`, `withdrawnById` | DATE, UUID | |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: `(teamId, state)`; `(documentId)`; `(state, dueDate)` partial `WHERE state = 'open'` (reminders, auto-close); GIN on `audienceGroupIds` partial `WHERE state = 'open'`; partial `(teamId) WHERE "audienceEveryone" AND state = 'open'`.

**Validation**: message length; `dueDate >= today (UTC)` on create and update; every ID in `audienceGroupIds` and `audienceUserIds` belongs to `teamId`; resolved audience between 1 and 10,000 people; document is published, not archived, not deleted, not a template.

**State transitions**:

```text
            create
              │
              ▼
   ┌──────► open ──── close (manual | expired | document) ───► closed
   │          │
 ask again    ├────── withdraw, acknowledgements exist ──────► withdrawn
 (round + 1)  │
   └──────────┘────── withdraw, no acknowledgement ──────────► row deleted
```

`closed` and `withdrawn` are terminal: only viewing and export remain. A request is never reopened.

## 2. `acknowledgement_request_documents` (model `AcknowledgementRequestDocument`)

A covered document. One row for an ordinary request; the starting document plus eligible nested documents for a pack.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID, FK teams, CASCADE | |
| `requestId` | UUID, FK acknowledgement_requests, CASCADE | |
| `documentId` | UUID, FK documents, SET NULL | |
| `documentTitle` | STRING | snapshot |
| `addedInRound` | INTEGER | the covered set is fixed when a round starts |
| `active` | BOOLEAN | true while the request is open and the document is still covered |
| `removedAt` | DATE, nullable | set when archived, deleted, unpublished or moved out of the pack |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: **unique partial** `("documentId") WHERE "active"` (FR-002, including packs); `(requestId)`.

**Rules**: rows are never deleted while acknowledgements refer to them. Only `active` rows count towards what a person still has to confirm (FR-035).

## 3. `acknowledgement_audience_members` (model `AcknowledgementAudienceMember`)

One row per person per request.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID, FK teams, CASCADE | |
| `requestId` | UUID, FK acknowledgement_requests, CASCADE | |
| `userId` | UUID | no cascade; users are soft-deleted and joined with `paranoid: false` |
| `viaUser` | BOOLEAN | named individually |
| `viaGroupIds` | ARRAY(UUID) | groups through which the person is included; replaced, never mutated |
| `viaEveryone` | BOOLEAN | |
| `accessMissing` | BOOLEAN | added later without access because the requester could no longer share |
| `tokenNonce` | BLOB(32) | random; never serialised, never logged |
| `tokenHash` | STRING(64), nullable | SHA-256 of the link token; null when the link is revoked |
| `removedAt` | DATE, nullable | removed from the audience |
| `removedReason` | ENUM `owner`, `left_group`, nullable | |
| `createdAt`, `updatedAt` | DATE | `createdAt` is "when added" |

**Indexes**: unique `(requestId, userId)`; unique `(tokenHash)`; `(userId, removedAt)` (To confirm list); GIN on `viaGroupIds`.

**Rules**:

- A person reached through several routes has one row with several routes set.
- When a person leaves a group (or the group is deleted) and no other route remains: if they have an acknowledgement in any round they stay a current member; otherwise `removedAt` is set with reason `left_group`, `tokenHash` is cleared and request-granted memberships are removed.
- When an owner removes a person: `removedAt` is set with reason `owner` and `tokenHash` is cleared. If the person has an acknowledgement it is kept and the report shows it as given by someone no longer in the audience; if not, request-granted memberships are removed.
- `tokenNonce`, `tokenHash` and the token are excluded from every presenter and from `toJSON`.

**Derived status** (current round, never stored):

| Status | Condition |
|--------|-----------|
| Left the workspace | the user is suspended or deleted |
| Confirmed | an acknowledgement exists in the current round for every `active` covered document |
| Overdue | not confirmed and today (UTC) is after `dueDate` |
| Outstanding | otherwise |

Counts exposed to everyone who can read the document: `total` (current members who have not left), `confirmed`, and for the viewer their own status. People who left the workspace are excluded from `total` and from outstanding counts.

## 4. `acknowledgements` (model `Acknowledgement`) — immutable

The record that a person confirmed one covered document in one round.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID, FK teams | deleted only by workspace deletion (see trigger) |
| `requestId` | UUID, FK acknowledgement_requests, RESTRICT | |
| `requestDocumentId` | UUID, FK acknowledgement_request_documents, RESTRICT | |
| `round` | INTEGER | |
| `versionId` | UUID, FK acknowledgement_versions, RESTRICT | the exact text acknowledged |
| `userId` | UUID, no FK | |
| `userName`, `userEmail` | STRING | snapshot at the time of recording |
| `documentId` | UUID, no FK | |
| `documentTitle` | STRING | snapshot |
| `method` | ENUM `app`, `email`, `in_person` | |
| `typedName` | STRING(255), nullable | stored as entered |
| `ip` | STRING, nullable | normalised with `normalizeIp`; the recorder's for `in_person` |
| `userAgent` | STRING(500), nullable | the recorder's for `in_person` |
| `recordedById` | UUID, no FK, nullable | set for `in_person` |
| `recordedByName` | STRING, nullable | snapshot |
| `briefingDate` | DATEONLY, nullable | `in_person` only; not in the future, not before `roundStartedAt` |
| `createdAt` | DATE | acknowledged at; there is no `updatedAt` and no `deletedAt` |

**Indexes**: **unique** `(requestId, round, requestDocumentId, userId)` (FR-015); `(requestId, round)`; `(teamId, userId)`.

**Immutability** (FR-016):

- Model hooks throw on update, destroy, bulk update and bulk destroy.
- Database trigger `BEFORE UPDATE OR DELETE`: every update raises; a delete raises unless `outline.acknowledgement_purge` is `on` for the transaction, which only `teamPermanentDeleter` sets.
- No foreign key can modify a row: references to users and documents are plain UUIDs with snapshots; references to the request, covered document and version are `RESTRICT`.

**Validation at insert** (FR-014, FR-017): request `open`; `round` equals the request's current round; member is current (`removedAt` null) and the user active; covered document `active`; typed name present and at most 255 characters when required for `app` and `email`; for `in_person` the rules of FR-026 to FR-028.

## 5. `acknowledgement_versions` (model `AcknowledgementVersion`) — immutable

The preserved text of a covered document as acknowledged.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | shown in the export as the version identifier |
| `teamId` | UUID, FK teams | |
| `documentId` | UUID, no FK | |
| `contentHash` | STRING(64) | SHA-256 of canonical JSON of title and content |
| `title` | STRING | |
| `content` | JSONB | ProseMirror document |
| `text` | TEXT | Markdown, for the export |
| `documentUpdatedAt` | DATE | the document's `updatedAt` when captured |
| `createdAt` | DATE | |

**Indexes**: unique `(teamId, documentId, contentHash)`.

**Rules**: inserted with `ON CONFLICT DO NOTHING` in the acknowledging transaction; same trigger and hooks as `acknowledgements`; kept for as long as the workspace exists.

## 6. `acknowledgement_deliveries` (model `AcknowledgementDelivery`)

What was sent to whom, so that each message is sent at most once.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID, FK teams, CASCADE | |
| `requestId` | UUID, FK acknowledgement_requests, CASCADE | |
| `memberId` | UUID, FK acknowledgement_audience_members, CASCADE | |
| `round` | INTEGER | |
| `kind` | ENUM `request`, `reminder`, `nudge` | |
| `slot` | STRING | `request`, `before`, `due`, `week-<n>`, or `nudge-<date>` |
| `sentOn` | DATEONLY | UTC day |
| `createdAt` | DATE | |

**Indexes**: unique `(memberId, round, slot)`; **unique partial** `(memberId, "sentOn") WHERE kind IN ('reminder', 'nudge')` (one reminder per person per request per day, Nudge included).

**Rules**: the row is inserted first; the email is sent after commit only when the insert succeeded.

## 7. Changes to existing tables

| Table | Change | Purpose |
|-------|--------|---------|
| `user_memberships` | add `acknowledgementRequestId` UUID nullable, FK acknowledgement_requests, SET NULL; partial index `WHERE "acknowledgementRequestId" IS NOT NULL` | marks view access granted by a request; such memberships are not copied to nested documents; cleared when someone edits the membership in the sharing panel |
| `file_operations` | add `acknowledgementRequestId` UUID nullable, FK acknowledgement_requests, SET NULL | links an evidence export to its request for authorization |

No change to `documents`, `revisions`, `notifications` or `events` tables. Notifications for this feature reference `documentId` and `actorId`.

## 8. Shared enums and constants (`shared/`)

| Addition | Location |
|----------|----------|
| `AcknowledgementRequestState`, `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementCloseReason` | `shared/types/acknowledgements.ts`, re-exported from `shared/types/index.ts` |
| `PlanFeature.PolicyAcknowledgements` | `shared/types/plans.ts` |
| `TeamPreference.PolicyAcknowledgements` (default `true`) | `shared/types/team.ts`, `shared/constants.ts` |
| `NotificationEventType.RequestAcknowledgement`, `RemindAcknowledgement`, `RecordAcknowledgement`, `AcknowledgementAccessMissing` (defaults `true`) | `shared/types/notifications.ts` |
| `FileOperationFormat.AcknowledgementEvidence` | `shared/types/fileOperations.ts` |
| `AttachmentPreset.AcknowledgementSheet` | `shared/types/attachments.ts` |
| `AcknowledgementValidation` (`maxMessageLength` 1,000, `maxTypedNameLength` 255, `maxAudienceSize` 10,000, `maxSheetRows` 2,000, `defaultDueDays` 14, `autoCloseDays` 30, `excerptLength` 600) | `shared/validations.ts` |

## 9. Lifecycle reactions

Handled by a new `AcknowledgementsProcessor` and by the commands that own each operation.

| Trigger | Effect |
|---------|--------|
| Starting document archived, deleted, unpublished or made a template | request closes with reason `document`; acknowledgements kept |
| Other covered document of a pack archived, deleted, unpublished or moved out | its row becomes inactive (`removedAt`); the request continues |
| Document permanently deleted | foreign keys set to null; titles and versions remain |
| Document edited | nothing |
| User added to a group in the audience, or joins the workspace for an Everyone request | member added, access granted under R8, first email sent |
| User removed from a group, or group deleted | route removed; member removed unless another route or an acknowledgement exists |
| User suspended or deleted | nothing stored; status derives as Left the workspace; reminders skip them; link stops |
| Requester leaves or loses edit access | request continues; later joiners may be flagged `accessMissing` |
| 30 days after `dueDate` | request closes with reason `expired` |
| Workspace setting turned off | nothing stored; everything is refused or hidden until turned on |
| Workspace permanently deleted | all rows of all tables in this document removed, acknowledgements under the purge setting |
