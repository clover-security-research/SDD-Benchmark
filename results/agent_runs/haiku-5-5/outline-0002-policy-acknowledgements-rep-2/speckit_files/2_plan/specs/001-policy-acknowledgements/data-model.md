# Data Model: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Four new tables, all created by Sequelize CLI migrations and modelled in `server/models/` as `IdModel` subclasses (`server/models/base/IdModel.ts`). Only `acknowledgement_responses` needs its rows protected from edit and delete (FR-013): the model exposes no update or destroy path, and the `Event` audit trail records every write.

Timestamps use the standard `createdAt` and `updatedAt`. Soft deletion is not used. Withdrawal is a state, not a delete (A6).

## Entities

### AcknowledgementRequest (`acknowledgement_requests`)

One request on one document.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Workspace. Required. Indexed. |
| `documentId` | UUID | The covered document. Required. Foreign key to `documents`. |
| `createdById` | UUID | Owner who sent the request. Foreign key to `users`. |
| `status` | string enum | `open`, `closed`, `withdrawn`. Default `open`. |
| `round` | integer | Current round, starting at 1. Incremented by "Ask everyone again". |
| `message` | text, nullable | Shown in the banner and emails. |
| `dueAt` | timestamp | Default 14 days after sending. Must be in the future when set (A13). |
| `requireTypedName` | boolean | Default `false`. |
| `coverNested` | boolean | Default `false`. Covers nested documents (FR-004). |
| `audienceCount` | integer | Denormalised count of audience members, updated in the same transaction. |
| `closedAt` | timestamp, nullable | Set on close and on auto-close. |
| `withdrawnAt` | timestamp, nullable | Set on withdrawal. |

Constraints and indexes:

- **Partial unique index** on `(documentId)` where `status = 'open'`. This enforces FR-005, one open request per document, even when two owners race (edge case).
- Index on `(teamId, status)` for the banner and "To confirm" queries.
- Index on `(status, dueAt)` for the reminder and auto-close cron tasks.

State transitions:

```
open ──close──▶ closed
open ──withdraw──▶ withdrawn
open ──auto-close (dueAt + 30 days)──▶ closed
closed / withdrawn ──▶ (terminal)
```

"Ask everyone again" keeps `status = open` and increments `round`. It is not a state change.

### AcknowledgementAudienceMember (`acknowledgement_audience_members`)

One row per person per request. A person appears once (edge case).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `requestId` | UUID | Foreign key to `acknowledgement_requests`, cascade on delete. |
| `userId` | UUID | Foreign key to `users`. |
| `source` | string enum | `direct`, `group`, `everyone`. The first source that added the person. |
| `groupId` | UUID, nullable | Set when `source = group`, used to remove the member when they leave the group. |
| `lastReminderAt` | timestamp, nullable | Used by the reminder task for the one-per-day rule (SC-004). |

Constraints:

- **Unique** `(requestId, userId)`.
- Index on `(userId)` for "To confirm" and group-leave handling.

Membership rules:

- Added when the request is sent, when a group in the audience gains a member, or when a user is created and the audience is "Everyone".
- Removed when a user leaves a group in the audience **and** has no response in the current round (A10). Removal never deletes a response.
- Suspended and deleted users stay in the audience. Their status is derived as "Left the workspace" (FR-032).

### AcknowledgementResponse (`acknowledgement_responses`)

A person's confirmation for one document in one round. Append-only.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `requestId` | UUID | Foreign key to `acknowledgement_requests`. |
| `documentId` | UUID | The covered document this confirms. Equal to the request document, or a nested document when `coverNested`. |
| `userId` | UUID | The person who confirmed. Foreign key to `users`. |
| `round` | integer | The round this confirms. |
| `method` | string enum | `app`, `email`, `in_person`. |
| `acknowledgedAt` | timestamp | The time of the confirmation. |
| `revisionId` | UUID | The latest revision of `documentId` at confirmation time (FR-010). Foreign key to `revisions`. |
| `typedName` | string, nullable | Stored when the request requires it (FR-003). |
| `recordedById` | UUID, nullable | The manager who recorded an `in_person` confirmation (FR-023). |
| `briefingDate` | date, nullable | For `in_person` records: from the sheet, or today by default (FR-023). |
| `ip` | string, nullable | Personal data. Visible to owners and admins only (A18, FR-030). |
| `userAgent` | string, nullable | Same visibility as `ip`. |

Constraints and indexes:

- **Unique** `(requestId, documentId, userId, round)`. This is the once-per-round rule (FR-012) and the idempotency key for double clicks and repeated email opens. Inserts use `ON CONFLICT DO NOTHING` and then return the existing row.
- Index on `(requestId, round)` for the Report and the progress count.
- Index on `(userId, requestId)` for the banner and "To confirm" lookups.

Immutability:

- No `update` or `destroy` methods are exposed on the model. A test asserts that the model has no such path, and a database trigger is an option to consider in tasks.
- Pack completion (FR-014): a person is Confirmed for the request only when a response exists for every covered document in the round. This is derived, not stored.

### FK rules

- `acknowledgement_responses.revisionId` uses `ON DELETE SET NULL`, so a purged revision does not delete the confirmation. The export then uses the stored copy noted in A11. Option to revisit: `RESTRICT`, if the revision retention job is adjusted for this feature.
- `documentId`, `userId` and `requestId` use `ON DELETE RESTRICT`, so hard deletes cannot remove evidence (A15).

## Relationships

```
Document 1 ──< AcknowledgementRequest (at most one open per document, FR-005)
AcknowledgementRequest 1 ──< AcknowledgementAudienceMember >── 1 User
AcknowledgementRequest 1 ──< AcknowledgementResponse >── 1 User
AcknowledgementResponse >── 1 Document (covered document)
AcknowledgementResponse >── 1 Revision
AcknowledgementRequest 1 ──< (existing) Event (audit log)
```

## Validation rules

Taken from the spec's Functional Requirements and enforced in the model validators and route schemas (`server/routes/api/*/schema.ts`):

- `dueAt` must be in the future when a request is sent or its due date is changed (FR-003, A13).
- Audience size, including the expansion of groups and "Everyone", must not exceed 10,000 (FR-009). The check runs before any row is written.
- Sign-in sheets must not exceed 2,000 data rows (FR-022, A14). The limit is checked before parsing the full file, and the upload is refused with no rows written (User Story 4, scenario 4).
- `typedName` is required and non-empty when `requireTypedName` is true (FR-003). Trim whitespace before storing.
- `recordedById` must be set when `method = in_person`, and must be null otherwise.
- A request cannot be created on a draft, template or archived document (FR-001). It also cannot be created on a document that has no `publishedAt`.

## State and read model (derived, not stored)

| Derived value | Rule |
|---|---|
| Confirmed (per person) | Has a response for every covered document in the current round. |
| Outstanding | No complete set of responses in the current round, and `dueAt` has not passed. |
| Overdue | Outstanding and `dueAt` has passed. |
| Left the workspace | The user's `suspendedAt` or `deletedAt` is set. Takes precedence over the other values for display; confirmations are still counted as recorded (FR-032). |
| Progress | Count of confirmed audience members for the current round, over `audienceCount`. |
