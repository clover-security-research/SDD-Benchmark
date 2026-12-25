# Data Model: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are PostgreSQL tables created by one Sequelize migration in `server/migrations/`, and mapped by Sequelize models in `server/models/`. Column names follow the repository's camelCase convention. Primary keys are UUID v4 (`IdModel`).

## Entity overview

```text
acknowledgement_requests 1 ── * acknowledgement_request_documents
acknowledgement_requests 1 ── * acknowledgement_rounds
acknowledgement_requests 1 ── * acknowledgement_audience_members
acknowledgement_requests 1 ── * acknowledgements            (also keyed by round, user, document)
acknowledgement_requests 1 ── * acknowledgement_reminders
```

## `acknowledgement_requests`

One owner's request that an audience read and confirm a published document.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| id | UUID | no | Primary key |
| teamId | UUID | no | FK `teams.id`, cascade. Workspace scope. |
| documentId | UUID | no | Root document. FK `documents.id` with `ON DELETE NO ACTION` (a document with records cannot be hard-deleted; see R2). |
| createdById | UUID | no | Owner who started the request. FK `users.id`, `ON DELETE SET NULL`, with `createdByNameSnapshot` kept. |
| message | TEXT | yes | Owner message, max 2,000 characters (validated). |
| requireTypedName | BOOLEAN | no | Default false. |
| coversNestedDocuments | BOOLEAN | no | Default false. True makes this a pack request. |
| state | ENUM(`open`, `closed`, `withdrawn`) | no | Default `open`. |
| currentRound | INTEGER | no | Starts at 1. |
| dueAt | TIMESTAMP | no | End of the due day in the workspace default timezone (R8). |
| closedAt | TIMESTAMP | yes | Set on close, and on automatic close. |
| closedReason | ENUM(`owner`, `auto`) | yes | |
| withdrawnAt | TIMESTAMP | yes | Set on withdrawal, only when no confirmations exist (FR-020). |
| createdAt, updatedAt | TIMESTAMP | no | |

Indexes:

- Partial unique index `acknowledgement_requests_document_open_unique` on `(documentId)` where `state = 'open'`. Enforces FR-004 for the root document.
- Index on `(teamId, state)` for the cron sweep and banner lookups.

Constraints:

- `dueAt` must be after `createdAt` at creation.
- `withdrawnAt` is set only when `state = 'withdrawn'`.

State transitions:

```text
open ──(owner closes)──────────────▶ closed   (closedReason = owner)
open ──(30 days past dueAt, cron)──▶ closed   (closedReason = auto)
open ──(owner withdraws, 0 confirmations)──▶ withdrawn
closed and withdrawn are terminal. Confirmations and rounds are kept.
```

## `acknowledgement_request_documents`

The documents a request covers: the root document, plus each nested document when `coversNestedDocuments` is true.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| id | UUID | no | Primary key |
| requestId | UUID | no | FK `acknowledgement_requests.id`, cascade |
| documentId | UUID | no | FK `documents.id`, `ON DELETE NO ACTION` |
| createdAt | TIMESTAMP | no | |

Indexes and constraints:

- Unique `(requestId, documentId)`.
- Index on `(documentId)` for the FR-022 conflict check.
- Conflict rule (FR-022): on start or change, lock the covered document rows `FOR UPDATE` in the same transaction, then reject if any covered `documentId` has a row in this table whose request is `open`.

## `acknowledgement_rounds`

A numbered cycle of a request (spec "Round").

| Field | Type | Null | Notes |
|-------|------|------|-------|
| id | UUID | no | Primary key |
| requestId | UUID | no | FK, cascade |
| number | INTEGER | no | 1, 2, ... |
| startedAt | TIMESTAMP | no | |
| startedById | UUID | yes | FK `users.id`, `ON DELETE SET NULL` |

Constraints: unique `(requestId, number)`.

## `acknowledgement_audience_members`

One row per person per request (spec "Audience Member"). Members are never hard-deleted once they have a confirmation (FR-005, FR-010, FR-028).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| id | UUID | no | Primary key |
| requestId | UUID | no | FK, cascade |
| userId | UUID | no | FK `users.id`, `NO ACTION`. Users are suspended or soft-deleted rather than hard-deleted while they have audience rows, so the reference never orphans. |
| addedVia | ENUM(`user`, `group`, `everyone`) | no | The first selection that matched (spec assumption). |
| sourceGroupId | UUID | yes | FK `groups.id`, `ON DELETE SET NULL`. |
| addedAt | TIMESTAMP | no | |
| removedAt | TIMESTAMP | yes | Set when a group is removed and the person had not confirmed (FR-005, acceptance 10.2). Rows with confirmations are never removed. |
| linkTokenHash | CHAR(64) | no | SHA-256 hex of the raw link token (R6). Unique. |
| linkTokenEncrypted | BLOB | no | Implementation addition: the raw link token, encrypted at rest with the instance secret through the `Encrypted` decorator. Needed so reminder and re-ask emails can carry the same link for the life of the request (spec "Email link" scenario 5). Never sent to clients. |
| nameSnapshot | VARCHAR(255) | no | Display name at the time of adding. |
| emailSnapshot | VARCHAR(255) | no | Email at the time of adding. |

Indexes and constraints:

- Unique `(requestId, userId)`.
- Unique `(linkTokenHash)`.
- Index on `(requestId, removedAt)` for the audience count and report.

Validation rules:

- Audience size (distinct, `removedAt IS NULL`) must be at most 10,000 (FR-041).
- Suspended or deleted users are kept, displayed as "Left the workspace", and are excluded from outstanding counts and reminders (FR-028).

## `acknowledgements`

One confirmation: the immutable evidence record (spec "Confirmation").

| Field | Type | Null | Notes |
|-------|------|------|-------|
| id | UUID | no | Primary key |
| teamId | UUID | no | FK `teams.id`, `NO ACTION`. Kept for workspace-scoped queries. |
| requestId | UUID | no | FK `acknowledgement_requests.id`, `NO ACTION` |
| roundId | UUID | no | FK `acknowledgement_rounds.id`, `NO ACTION` |
| userId | UUID | yes | FK `users.id`, `ON DELETE SET NULL`. Null only after the user row is removed. |
| documentId | UUID | no | Covered document confirmed. No FK (R2). |
| documentRevisionId | UUID | yes | Latest revision at confirmation (FR-009). No FK (revisions may be removed with the document). |
| documentTitleSnapshot | VARCHAR(255) | no | For the export header and deleted documents. |
| method | ENUM(`app`, `email`, `in_person`) | no | |
| confirmedAt | TIMESTAMP | no | The time of confirmation. For in-person rows it is the time of recording; `briefingDate` holds the sheet date. |
| afterDueAt | BOOLEAN | no | True when `confirmedAt > dueAt` (spec edge case). |
| typedName | VARCHAR(255) | yes | Required when the request says so (FR-012). |
| nameSnapshot | VARCHAR(255) | no | Person's name when confirmed. |
| emailSnapshot | VARCHAR(255) | no | Person's email when confirmed. |
| ip | VARCHAR(64) | yes | Network address for app and email methods (FR-009, FR-010). |
| userAgent | VARCHAR(512) | yes | Browser for app and email methods. |
| recordedById | UUID | yes | Group manager for `in_person`. FK `users.id`, `ON DELETE SET NULL`. |
| recordedByNameSnapshot | VARCHAR(255) | yes | |
| briefingDate | DATE | yes | Sheet date or today for `in_person`. |
| createdAt | TIMESTAMP | no | |

Indexes and constraints:

- Unique `(roundId, userId, documentId)`: at most one confirmation per person, round and document (FR-011). A conflicting insert returns the existing row.
- Index on `(requestId, roundId)` for the report and progress count.
- Index on `(userId, requestId)` for "To confirm" and banner lookups.

Immutability (FR-033, SC-005):

- A migration creates a `BEFORE UPDATE OR DELETE` trigger on `acknowledgements` that raises an exception. No application code path updates or deletes rows. Sequelize models for this table expose `create` and read methods only.
- The trigger is verified in tests by attempting an update and a delete and asserting the error.
- Retention: records are kept for seven years. Nothing in the existing cleanup tasks touches this table.

## `acknowledgement_reminders`

Records each reminder or nudge sent, to enforce one per person per day per request (FR-029).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| id | UUID | no | Primary key |
| requestId | UUID | no | FK, cascade |
| userId | UUID | no | FK `users.id`, `NO ACTION` |
| sentOn | DATE | no | The calendar day of the reminder in the workspace timezone. |
| kind | ENUM(`scheduled`, `nudge`) | no | |
| createdAt | TIMESTAMP | no | |

Constraints: unique `(requestId, userId, sentOn)`. The insert is the send guard; a unique violation means no email is sent for that person that day.

## Derived values (not stored)

- **Status** of an audience member in a round: `Confirmed` when every covered document has a confirmation in the round; `Left the workspace` when the user is suspended or deleted; `Overdue` when outstanding and `now > dueAt`; otherwise `Outstanding`.
- **Progress**: count of audience members (`removedAt IS NULL`, not departed) whose status is Confirmed, out of the audience size.
- **Pack progress**: for each covered document, confirmed count in the current round.
- **Reminder kind for today**: computed by the cron task from `dueAt` and `closedAt` (R8). Not stored.

## Validation rules (from the spec)

| Rule | Where enforced |
|------|----------------|
| At least one audience selection or "everyone" (acceptance 1.3) | Request schema (`zod`) and command |
| Due date defaults to 14 days after sending (acceptance 1.4) | Command |
| Message length | Request schema |
| Typed name required when requested (FR-012) | Command, before insert |
| Audience cap 10,000 (FR-041) | Audience resolver, before any write |
| Sign-in sheet cap 2,000 rows, `email` required, `date` optional (FR-016) | CSV import command |
| Document eligibility (FR-001, FR-037) | Policy and command |
| One open request per document, pack conflicts (FR-004, FR-022) | Command with locks and partial unique index |
| Withdraw only with zero confirmations (FR-020) | Command |

## Migration plan

1. Single migration `server/migrations/<timestamp>-add-acknowledgement-requests.js` creates the tables, indexes, enum types, and the immutability trigger. It is reversible: `down` drops the trigger, then tables.
2. The migration adds no index with `CONCURRENTLY` (new empty tables), so it runs in a normal transaction.
3. No changes to existing tables. `FileOperation` format and `TeamPreference` are code-level enums and need no migration.
