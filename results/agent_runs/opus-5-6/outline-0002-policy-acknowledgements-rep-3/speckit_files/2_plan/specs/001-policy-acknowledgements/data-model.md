# Data Model: Policy Acknowledgements

All tables have `id` (UUID), `createdAt` and, unless noted, `updatedAt`. Reasons are in [research.md](./research.md).

```text
AcknowledgementRequest 1─* AcknowledgementRound 1─* AcknowledgementRoundDocument
          │                        ├─* AcknowledgementRecipient
          │                        ├─* AcknowledgementDelivery
          │                        └─* Acknowledgement *─1 AcknowledgementVersion
          └─* AcknowledgementGrant *─1 UserMembership
```

## Enums (`shared/types/acknowledgements.ts`)

| Enum | Values |
|---|---|
| `AcknowledgementRequestState` | `open`, `closed`, `withdrawn` |
| `AcknowledgementStatus` | `confirmed`, `outstanding`, `overdue`, `needs_access`, `left` |
| `AcknowledgementMethod` | `app`, `email`, `api`, `in_person` |
| `AcknowledgementDeliveryKind` | `request`, `reminder`, `nudge` |

## Tables

### `acknowledgement_requests`

| Column | Type | Notes |
|---|---|---|
| `teamId` | UUID, FK teams | |
| `documentId` | UUID, **no FK** | Survives permanent deletion |
| `documentTitle` | string | Last known title, refreshed while the document exists |
| `collectionId` | UUID, no FK, null | Kept current, used for the personal collection rule after deletion |
| `createdById` | UUID, FK users | Requester |
| `audienceSetById` | UUID, FK users | On whose authority access is given (FR-009) |
| `userIds`, `groupIds` | UUID[] | Selection |
| `everyone` | boolean | Selection |
| `message` | text, null | Plain text, up to 1,000 characters |
| `requireName` | boolean | Typed name required |
| `includeNested` | boolean | Policy pack |
| `state` | string | See states below |
| `currentRound` | integer | Starts at 1 |
| `omittedCount` | integer | People not added because of the 10,000 limit |
| `linkSecret` | blob, `@Encrypted` | Signs email links. Never presented, never in changesets |
| `endedAt`, `endedById` | date, UUID, null | `endedById` is empty when closed automatically |

Indexes: unique `(documentId) WHERE state = 'open'`; `(teamId, state, createdAt)`; `(documentId, createdAt)`; GIN on `groupIds WHERE state = 'open'`.

### `acknowledgement_rounds`

| Column | Type | Notes |
|---|---|---|
| `requestId` | UUID, FK | |
| `number` | integer | Unique with `requestId` |
| `dueDate` | date only | UTC, in the future when set |
| `startedAt`, `startedById` | date, UUID | |
| `endedAt` | date, null | Set on the next round, close or withdrawal |

### `acknowledgement_round_documents`

| Column | Type | Notes |
|---|---|---|
| `roundId` | UUID, FK | |
| `documentId` | UUID, no FK | Unique with `roundId` |
| `title`, `position` | string, integer | Position 0 is the document the request was started on |
| `baselineVersionId` | UUID, FK versions | Text when the round started, used for past briefing dates |
| `wasAvailable` | boolean, null | Set when the round ends |

Fixed when the round starts (FR-012). Between 1 and 250 rows.

### `acknowledgement_recipients`

| Column | Type | Notes |
|---|---|---|
| `roundId` | UUID, FK | |
| `userId` | UUID, FK users | Unique with `roundId` |
| `name`, `email` | string | Copied when added and refreshed until the user is deleted |
| `isDirect`, `viaEveryone` | boolean | Reasons for inclusion |
| `viaGroupIds` | UUID[] | Reasons for inclusion |
| `addedAt` | date | Start of response time |
| `finalStatus` | string, null | Set when the round ends, so earlier rounds never change |

Index: `(userId, roundId)` for To confirm.

### `acknowledgements`

No `updatedAt`. Rows are never changed or deleted. Model hooks reject both, and there is no API for either.

| Column | Type | Notes |
|---|---|---|
| `teamId`, `requestId`, `roundId` | UUID, FK | |
| `documentId` | UUID, no FK | |
| `versionId` | UUID, FK versions, restrict | The text confirmed |
| `userId` | UUID, FK users | |
| `userName`, `userEmail` | string | As they were at the time |
| `method` | string | |
| `acknowledgedAt` | date | When it was recorded |
| `typedName` | string, null | Up to 255 characters, required for non in-person if `requireName` |
| `ip`, `userAgent` | string, text, null | The recorder's device for `in_person` |
| `recordedById`, `recordedByName`, `recordedByEmail` | null | Only for `in_person` |
| `briefingDate` | date only, null | Only for `in_person` |

Indexes: unique `(roundId, documentId, userId)`; `(requestId)`; `(userId)`; `(versionId)`; `(teamId, acknowledgedAt)`.

### `acknowledgement_versions`

No `updatedAt`. Rows are never changed.

| Column | Type | Notes |
|---|---|---|
| `teamId` | UUID, FK | |
| `documentId` | UUID, no FK | |
| `hash` | string(64) | Fingerprint, unique with `documentId` |
| `title`, `icon`, `color` | string | |
| `content` | JSONB | Full text |
| `attachmentIds` | UUID[], GIN index | Files kept with the evidence (R9) |
| `contentUpdatedAt` | date | When this text was last edited |

Text that returns to an earlier wording reuses the row. A row that no acknowledgement or round document uses is deleted after 7 days.

### `acknowledgement_deliveries`

| Column | Type | Notes |
|---|---|---|
| `requestId`, `roundId` | UUID, FK | |
| `userId` | UUID, FK users | |
| `kind` | string | |
| `forDate` | date only | Reminder date, or the day for `request` and `nudge` |
| `sentOn` | date only | Day it was created, UTC |
| `queuedAt`, `sentAt` | date, null | |

Indexes: unique `(roundId, userId, kind, forDate)`; unique `(roundId, userId) WHERE kind = 'request'`; unique `(requestId, userId, sentOn) WHERE kind <> 'request'`; `(createdAt) WHERE "queuedAt" IS NULL`.

### `acknowledgement_grants`

| Column | Type | Notes |
|---|---|---|
| `requestId` | UUID, FK | |
| `userId` | UUID, FK users | |
| `membershipId` | UUID, FK `user_permissions`, **cascade** | Unique with `requestId` |

### Changes to existing tables

`file_operations.acknowledgementRequestId`: nullable UUID, FK with set null, indexed concurrently.

## States

```text
             close, or 30 days after the due date
      ┌─────────────────────────────────────────► closed     (final)
open ─┤
 ↺    └─────────────────────────────────────────► withdrawn  (final)
ask again: currentRound + 1     withdraw
```

- **Ending a round** (next round, close or withdraw) sets `endedAt`, every `finalStatus` and every `wasAvailable`, in the same transaction.
- **Ask again** copies current recipients who have not left, recalculates covered documents with the actor's rights, and saves new baseline versions.
- **Withdraw** also removes the access the request gave (FR-011).
- **Paused** is not stored. An open request is paused while its document is archived, unpublished or deleted, or the feature is unavailable. Reminders, links, banners and confirmations stop. Automatic closing does not.

## Status of a recipient

Calculated in SQL for the current round, first match wins. Ended rounds use `finalStatus`.

1. `left`: the user is suspended or deleted.
2. `confirmed`: a record exists for every available covered document.
3. `needs_access`: the user cannot open every available covered document.
4. `overdue`: the due date has passed.
5. `outstanding`: otherwise.

A covered document is *available* if it is published and not archived or deleted. If none is available, all covered documents count, so a paused request keeps its statuses.

**Counts** (FR-041): total is every recipient except `left`. Confirmed is every recipient with status `confirmed`.

## Validation

| Rule | Source |
|---|---|
| Document is published, not archived, not deleted, not a template | FR-001 |
| Due date is after today (UTC) | FR-004, FR-032 |
| At least one and at most 10,000 people | FR-013 |
| Selected people and groups belong to the workspace and can be read by the actor | Security |
| Every action except export and reading needs state `open` | FR-033 |
| Round number sent with a confirmation equals `currentRound` | FR-019 |
| Briefing date is between the round's start date and today (UTC) | FR-028 |

## Locking

| Operation | Locks |
|---|---|
| Confirm, record in person | Request row `FOR SHARE`, then recipient row `FOR SHARE` |
| Update, close, withdraw, ask again | Request row `FOR NO KEY UPDATE` |
| Reconcile | Advisory lock `acknowledgementRequest:<id>`, then request row `FOR SHARE` |
| Remove recipients | Recipient rows `FOR UPDATE`, then a separate statement checks for records and deletes |
| Give or remove access | `UserMembership.findOneForUpdate`, as sharing does |

Close, withdraw and ask again take the advisory lock before the request row, so they never wait on a reconcile that waits on them. `lock.of` names the target model when a query has joins.

## Deletion

- **Document archived, unpublished or deleted**: nothing here changes. The request is paused.
- **Document permanently deleted**: rows stay. Memberships and their grants cascade. Attachments used by confirmed versions are kept.
- **User deleted**: rows stay, with the copied name and email. Recipients count as `left`.
- **Workspace deleted**: `teamPermanentDeleter` deletes these tables in batches, children first, before users and the team. It bypasses the hooks that protect acknowledgements.
