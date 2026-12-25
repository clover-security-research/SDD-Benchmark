# Data Model: Policy Acknowledgements

All tables use UUID primary keys, `createdAt`/`updatedAt`, and a `teamId` foreign key for tenancy. Indexes are listed per table.

## AcknowledgementRequest (`acknowledgement_requests`)

| Field | Type | Notes |
|---|---|---|
| id | UUID | PK |
| teamId, documentId, createdById | UUID FK | The document is the root. `createdById` is the owner. |
| audience | JSONB | `{ userIds: [], groupIds: [], everyone: boolean }`. Replaced, never mutated in place. |
| message | TEXT null | Owner's message, max length validated. |
| dueDate | DATE/TIMESTAMP | Must not be in the past at creation (UTC). Default today + 14 days. |
| requireTypedName | BOOLEAN | FR-007 |
| includeNested | BOOLEAN | Policy pack, FR-007 |
| round | INTEGER | Starts at 1. Incremented by Ask again. |
| state | ENUM | `open`, `closed`, `withdrawn` |
| closedAt, closedById, closeReason | | `manual`, `due_plus_30`, `document_unavailable` |
| withdrawnAt, withdrawnById | | FR-022 |

**Indexes**: partial unique on `(documentId)` where `state = 'open'` (FR-002). `(teamId, state)`. `(state, dueDate)` for the scheduler.

**Covered documents**: resolved from the root and its descendants when `includeNested` is true. Coverage uniqueness (FR-002) is enforced by `acknowledgement_documents` (below).

**State transitions**: `open → closed` (owner, due+30, document archived/unpublished/deleted/moved out). `open → withdrawn` (owner). `closed` and `withdrawn` are terminal. Ask again keeps `open` and increments `round`.

## AcknowledgementDocument (`acknowledgement_documents`)

Links a request to each covered document (root and nested).

| Field | Type | Notes |
|---|---|---|
| requestId, documentId | UUID FK | |
| removedAt | TIMESTAMP null | Child removed from the pack: drops out of counts, responses kept. |

**Indexes**: partial unique on `(documentId)` where `removedAt IS NULL` and the parent request is open. Implemented with a denormalized `active` boolean kept in sync with the request state. Unique `(requestId, documentId)`.

## AcknowledgementAudienceMember (`acknowledgement_audience_members`)

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| requestId, userId | UUID FK | Unique `(requestId, userId)` (a person in the audience twice counts once). |
| source | ENUM | `user`, `group`, `everyone` (first source that added them) |
| sourceGroupId | UUID null | |
| addedAt | TIMESTAMP | |
| removedAt | TIMESTAMP null | Set when a leaver had not confirmed. |
| emailedAt, lastEmailError | | Owners see who was emailed (edge case). |
| grantedMembershipIds | JSONB | Access rows created for this person, for withdrawal revocation. Replaced as a whole. |

**Derived status** (not stored): `Confirmed` (all covered documents confirmed in the current round), `Outstanding`, `Overdue` (outstanding and past due), `Left the workspace` (user suspended or deleted). Left users are excluded from the outstanding count and reappear as outstanding on reinstatement.

## AcknowledgementResponse (`acknowledgement_responses`)

Immutable. A trigger rejects UPDATE and DELETE. Foreign keys use `ON DELETE RESTRICT`.

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| requestId, documentId, userId | UUID FK | |
| round | INTEGER | |
| method | ENUM | `app`, `email`, `in_person` |
| acknowledgedAt | TIMESTAMP | Server time. For in-person, the briefing date is stored in `briefingDate`. |
| recordedById | UUID null | In-person manager. |
| typedName | TEXT null | Stored as typed. |
| briefingDate | DATE null | Not in the future (FR-017). |
| ipAddress, userAgent | TEXT null | Device details (owners only). |
| documentRevisionId / documentVersion | UUID / timestamp | Version confirmed (FR-021). |
| teamId | UUID | |

**Constraints**: unique `(requestId, documentId, userId, round)`. Typed name required when the request demands it, validated before insert. Confirming user must be an active audience member (except in-person by an authorized manager).

## AcknowledgementReminder (`acknowledgement_reminders`)

Ledger for exactly-once sending.

| Field | Type | Notes |
|---|---|---|
| requestId, userId | UUID FK | |
| round | INTEGER | |
| slot | STRING | `initial`, `due-3`, `due`, `weekly-N`, `nudge`, `join` |
| day | DATE (UTC) | |
| sentAt | TIMESTAMP null | Set by the email task. |

**Indexes**: unique `(requestId, userId, round, slot)` and unique `(requestId, userId, day)` (SC-005).

## Team preference and events

- `TeamPreference.PolicyAcknowledgements` (default true) in `shared/types/team.ts`.
- New event names in `server/types.ts`: `acknowledgements.create`, `.update`, `.confirm` (data: method), `.record_in_person`, `.reask`, `.close`, `.withdraw`, `.export`. Each is shown in the audit log.

## Evidence export

Stored as a `FileOperation` with a new type `acknowledgementEvidence`, referencing the request (`options.requestId`). It follows the existing state machine (creating, uploading, complete, error, expired).

## Validation summary

| Rule | Source |
|---|---|
| Document published, not draft, template, archived or deleted | FR-001 |
| One open request per covered document | FR-002 |
| Audience ≤ 10,000 | FR-008 |
| Due date not in the past | Edge cases |
| Typed name required when set | US1.4, US2.6 |
| CSV ≤ 2,000 rows, valid `email`, optional non-future `date` | FR-015–017 |
