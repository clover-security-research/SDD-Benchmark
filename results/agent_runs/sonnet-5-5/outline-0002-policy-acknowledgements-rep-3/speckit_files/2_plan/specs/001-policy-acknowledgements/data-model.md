# Data Model: Policy Acknowledgements

All ids are UUIDs; all timestamps UTC. Models extend `IdModel`; tables are created in one migration. Naming: Sequelize camelCase attributes, snake_case columns where the codebase does so.

## AcknowledgementRequest (`acknowledgement_requests`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK teams | not null, indexed |
| documentId | uuid FK documents, nullable | SET NULL on hard delete; `documentTitle` snapshot retained |
| documentTitle | string | snapshot, refreshed while open |
| createdById | uuid FK users, nullable | SET NULL |
| status | enum `open` / `closed` / `withdrawn` | default `open` |
| closedReason | enum `manual` / `expired` / `archived` / `deleted`, nullable | |
| round | int | current round, starts at 1 |
| dueDate | timestamptz | must be in future on create/change |
| message | text, nullable | ≤ 2,000 chars |
| requireTypedName | boolean | default false; applies to confirmations after change |
| includeNested | boolean | default false |
| audience | jsonb | `{ userIds: [], groupIds: [], everyone: bool }` definition (replaced wholesale, never mutated) |
| roundStartedAt | timestamptz | |
| closedAt / withdrawnAt | timestamptz, nullable | |
| withdrawnById | uuid, nullable | |
| createdAt / updatedAt | | |

Indexes: partial unique `(documentId) WHERE status = 'open'`; `(teamId, status)`; `(documentId, createdAt)`.

**State transitions**: `open → closed` (owner, auto at due+30d, document archived/deleted); `open|closed → withdrawn` (owner or admin). `closed`/`withdrawn` are terminal (no audience change, ask again, nudge). Round increments only through Ask again.

## AcknowledgementAudienceMember (`acknowledgement_audience_members`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| requestId | uuid FK requests | CASCADE only on hard team purge |
| userId | uuid FK users, nullable | SET NULL; snapshot fields below |
| userName, userEmail | string | snapshots for evidence |
| source | enum `user` / `group` / `everyone` | first matching source |
| groupId | uuid, nullable | group that added them; used for group-manager recording |
| addedAt | timestamptz | |
| removedAt | timestamptz, nullable | set when owner removes or an unconfirmed leaver drops out |
| grantedMembershipIds | uuid[] | `UserMembership` ids created by this request (replace, never mutate) |
| firstEmailSentAt | timestamptz, nullable | |

Indexes: unique `(requestId, userId)`; `(requestId, removedAt)`; `(userId)`.

Rules: a person in several sources is one row. Active audience = `removedAt IS NULL`. Suspended/deleted users stay as rows and display "Left the workspace"; they are excluded from outstanding counts.

## Acknowledgement (`acknowledgements`) — immutable response

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| requestId | uuid FK | |
| round | int | |
| userId | uuid, nullable | SET NULL; snapshots `userName`, `userEmail` |
| documentId | uuid, nullable | covered document; `documentTitle` snapshot |
| method | enum `app` / `email` / `in_person` | |
| typedName | string, nullable | ≤ 255 |
| recordedById | uuid, nullable | recorder for `in_person`; snapshot `recordedByName` |
| briefingDate | date, nullable | in-person only; default today |
| ip | string, nullable | normalized; null for in person |
| userAgent | string(512), nullable | null for in person |
| revisionId | uuid, nullable | document version acknowledged; `documentUpdatedAt` snapshot too |
| createdAt | timestamptz | time acknowledged (no `updatedAt`) |

Indexes: **unique `(requestId, round, userId, documentId)`**; `(requestId, round)`; `(userId)`.

Validation/immutability: `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate`, `BeforeBulkDestroy` hooks throw. Retained 7 years; not removed by document/user/request deletion, withdrawal, or `CleanupDeletedDocumentsTask`. Only `confirm` and `record` paths insert.

## AcknowledgementReminder (`acknowledgement_reminders`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| requestId | uuid FK | |
| round | int | |
| userId | uuid | |
| slotKey | string | `T-3`, `T0`, `W<n>`, `nudge:<yyyy-mm-dd>`, `first` |
| sentOn | date | workspace-timezone day |
| status | enum `sent` / `skipped` | `skipped` for catch-up suppression |
| createdAt | timestamptz | |

Indexes: unique `(requestId, round, userId, slotKey)`; unique `(requestId, round, userId, sentOn)` where `status = 'sent'` (one reminder per person per day).

## Derived values (not stored)

- **Person status** per round: `confirmed` (responses exist for all covered documents), `overdue` (outstanding and now > dueDate), `outstanding`, `left` (user suspended/deleted). Covered documents = root plus current non-deleted/archived descendants when `includeNested`.
- **Progress**: `confirmed` / `total` over active, non-left members; pack progress "N of M documents".
- **Earlier rounds**: responses with `round < request.round`.

## Relationships

Team 1—* Request; Document 1—* Request (at most one open); Request 1—* AudienceMember; Request 1—* Acknowledgement (per round, per covered document); Request 1—* Reminder; User 1—* AudienceMember/Acknowledgement; AudienceMember —* UserMembership (via grantedMembershipIds).

## Other schema changes

- `TeamPreference.PolicyAcknowledgements` (boolean, default true) — JSONB preferences, no migration.
- `NotificationEventType.AcknowledgementRequested` — user notification settings JSONB, no migration.
- `FileOperation.format` gains `acknowledgements` (check enum/type; migration alters enum if it is a DB enum).
