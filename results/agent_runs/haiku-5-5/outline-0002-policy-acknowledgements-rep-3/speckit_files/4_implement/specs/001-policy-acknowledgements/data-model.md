# Data Model: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are created by one Sequelize CLI migration in `server/migrations/`. Column names follow the repository's camelCase model attributes with snake_case table names, as in `server/models/Notification.ts` and `server/models/Event.ts`. Identifiers are UUIDs (`IdModel`) unless noted.

## Entities

### AcknowledgementRequest (`acknowledgement_requests`)

One request started by an owner on one published document.

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| teamId | UUID | Workspace; FK to `teams`, indexed |
| documentId | UUID | Covered document (root of the pack); FK to `documents`, **no cascade** (D8) |
| documentTitle | string | Title snapshot taken at start (D9) |
| createdById | UUID | Owner who started it; FK to `users`, **no cascade** |
| status | enum `open`, `closed`, `withdrawn` | See state transitions |
| currentRound | integer | Starts at 1; incremented by "Ask everyone again" |
| dueAt | timestamp | Must be in the future when set (FR-044) |
| message | text, nullable | Optional owner message, max 1,000 characters |
| requireTypedName | boolean | Default false |
| coversNestedDocuments | boolean | Default false (FR-005) |
| audienceSourceSummary | jsonb | Counts by source at last change, for display only |
| startedAt | timestamp | Set on creation |
| closedAt | timestamp, nullable | Set on close or auto-close |
| withdrawnAt | timestamp, nullable | Set on withdrawal |
| createdAt, updatedAt | timestamps | |

**Indexes**

- Partial unique on `(documentId)` where `status = 'open'` (FR-002).
- `(teamId, status, dueAt)` for reminder and auto-close scans.
- `(teamId, documentId)` for history listing.

**Validation rules**

- `dueAt` is in the future at creation and on change (FR-044).
- Document must be published, not archived, not a template or draft, and editable by the starter (FR-001).
- Audience count between 1 and 10,000 at creation and at each audience change (FR-003, FR-044).
- `message` length limit enforced by zod in the route schema and by the model validator.

### AcknowledgementRequestDocument (`acknowledgement_request_documents`)

Snapshot of covered documents for a request (D2). One row per covered document.

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| requestId | UUID | FK to `acknowledgement_requests`, cascade on request delete only (requests are not deleted in product; cascade is for test cleanup) |
| documentId | UUID | No FK cascade (D8) |
| documentTitle | string | Title snapshot (D9) |
| position | integer | Order in the pack, root first |
| createdAt | timestamp | |

**Indexes**: unique `(requestId, documentId)`; index on `(documentId)` for banner lookup.

### AcknowledgementRound (`acknowledgement_rounds`)

One cycle of a request. Round 1 starts with the request.

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| requestId | UUID | FK to `acknowledgement_requests` |
| number | integer | Unique per request; starts at 1 |
| startedAt | timestamp | |
| startedById | UUID, nullable | Owner who asked again; null for round 1 |
| createdAt | timestamp | |

**Indexes**: unique `(requestId, number)`.

### AcknowledgementAudienceMember (`acknowledgement_audience_members`)

One row per request and person. Persists across rounds. Removal sets `removedAt` so history remains.

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| requestId | UUID | FK to `acknowledgement_requests` |
| userId | UUID | FK to `users`, **no cascade** (suspended or deleted users keep history) |
| sourceType | enum `direct`, `group`, `everyone` | How the person was added (Key Entities) |
| groupId | UUID, nullable | Set when `sourceType = group`; FK to `groups`, no cascade |
| addedInRound | integer | Round current when added; 1 for start |
| addedAt | timestamp | |
| removedAt | timestamp, nullable | Set when removed from audience (FR-021) |
| emailTokenHash | string, unique | SHA-256 of the random link token, the lookup key (D3, research §5) |
| emailTokenEncrypted | bytea | The random link token encrypted with the `Encrypted` decorator (`server/models/decorators/Encrypted.ts`), so reminders, nudges, and new-round emails resend the same link (DT1). Never logged or placed in queue payloads |
| lastReminderAt | timestamp, nullable | Enforces one reminder per person per day (FR-023) |
| reminderCount | integer | Default 0; used for weekly schedule |
| createdAt, updatedAt | timestamps | |

**Indexes**

- Unique `(requestId, userId)` across all rows, including removed ones. A person who is removed and later re-added gets the existing row reactivated (`removedAt` cleared, `sourceType` and `addedAt` updated) rather than a second row. The email token stays the same, so earlier emails keep working.
- Unique `(emailTokenHash)`.
- `(requestId, removedAt)` for active audience scans.
- `(userId)` for audience changes triggered by a user event.

**Validation rules**

- A group-sourced row requires `groupId`.
- Only one active row per person per request.

### AcknowledgementConfirmation (`acknowledgement_confirmations`)

One person's confirmation of one covered document in one round. Immutable once created (FR-037). Withdrawn requests keep these rows but hide them (FR-031).

| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| teamId | UUID | Workspace; indexed |
| requestId | UUID | FK to `acknowledgement_requests`, no cascade |
| roundId | UUID | FK to `acknowledgement_rounds`, no cascade |
| documentId | UUID | Covered document; no FK cascade (D8) |
| documentTitle | string | Title snapshot (D9) |
| userId | UUID | The audience member named (may differ from the actor for forwarded email links) |
| revisionId | UUID, nullable | Latest revision of `documentId` at the moment of confirmation (FR-010); nullable if the document had no revision |
| revisionCreatedAt | timestamp, nullable | Copy of the revision time for the export header |
| method | enum `app`, `email`, `person` | Maps to "in app", "email", "in person" |
| confirmedAt | timestamp | Time of confirmation (or the briefing date for in-person rows when given) |
| typedName | string, nullable | Trimmed; required when `requireTypedName` (FR-010, edge case: spaces only is empty) |
| ipAddress | string, nullable | From the request (respects `PROXY_MAX_IPS_COUNT`) |
| userAgent | string, nullable | Browser string from the request |
| actorId | UUID, nullable | The signed-in user who performed the action (for forwarded email links, the forwarding browser's user if signed in; otherwise null) |
| recordedById | UUID, nullable | Group manager for in-person rows (FR-018) |
| briefingDate | date, nullable | Date of the briefing for in-person rows, from the sheet or today (FR-018) |
| createdAt | timestamp | |

**Indexes and constraints**

- Unique `(roundId, documentId, userId)` (FR-011, SC-004). The insert path catches the violation and returns the existing row.
- `(requestId, roundId)` for report queries.
- `(userId, requestId)` for "my status" queries.

**Validation rules**

- `typedName` required and non-blank when the request requires it.
- No update or delete path in application code (FR-037). Tests assert no command modifies these rows.
- `method = person` requires `recordedById` (FR-018).

### Evidence export (existing `FileOperation`)

No new table. An evidence export is a `FileOperation` with `userId` the owner, the `teamId`, and `options` containing the request id and round number. The export task writes the resulting file through `FileStorage` (research §2). The spec's "Evidence export" entity is represented by this existing row.

## Relationships

- Team 1 — N AcknowledgementRequest
- AcknowledgementRequest 1 — N AcknowledgementRequestDocument (covered documents)
- AcknowledgementRequest 1 — N AcknowledgementRound
- AcknowledgementRequest 1 — N AcknowledgementAudienceMember
- AcknowledgementRequest 1 — N AcknowledgementConfirmation (through round)
- AcknowledgementRound 1 — N AcknowledgementConfirmation
- AcknowledgementAudienceMember N — 1 User; N — 0..1 Group (when group-sourced)
- AcknowledgementConfirmation N — 1 User (the person named); N — 0..1 User (`recordedById`, `actorId`)

## State transitions

### AcknowledgementRequest.status

```text
(create) -> open
open -> closed        owner closes, or auto-close 30 days after dueAt (FR-025)
open -> withdrawn     owner withdraws; banners, lists, report and reminders stop; rows kept (FR-026, FR-031)
closed -> (none)      closed requests keep their report and export
withdrawn -> (none)
```

Allowed while open: update audience, due date, message (FR-006); ask everyone again (new round, FR-020); nudge (FR-024); record confirmations.

Not allowed when closed or withdrawn: changes to audience or due date, new round, nudge, confirmations (email links show the "no response needed" page, US2 scenario 5).

### AcknowledgementRound

```text
round N (current) -> round N+1 via "ask everyone again"
```

Every audience member becomes outstanding in the new round. Earlier rounds are kept and shown under "Earlier rounds" (FR-020).

### Person status (derived, not stored)

Computed per person, per request, for the current round:

- **Left the workspace**: the user is suspended or deleted (FR-033). Not counted as outstanding.
- **Confirmed**: a confirmation exists for every covered document in the current round (for packs, FR-035). A partially confirmed pack is not confirmed.
- **Overdue**: not confirmed and `now > dueAt`.
- **Outstanding**: not confirmed and not overdue.

Removed audience members who had not confirmed do not appear (FR-021). Removed members who had confirmed remain in the audience with their confirmations (US7 scenario 2).

## Access rules (summary)

| Data | Owner | Workspace admin | Audience member (self) | Other readers |
|---|---|---|---|---|
| Request summary and progress count | Yes | Yes | Yes | Yes |
| Other people's statuses and names | Yes | Yes | No | No |
| Own status | Yes | Yes | Yes | n/a |
| Report and export | Yes | Yes | No | No |
| Withdrawn rows | No | No | No | No (FR-031) |

## Migration plan

1. Create the five tables and their indexes in one migration (`yarn sequelize migration:create --name=create-acknowledgements`).
2. Partial unique indexes are created with plain `CREATE UNIQUE INDEX ... WHERE ...` because the tables are new and empty.
3. No data backfill is required.
4. The migration is reversible: `down` drops the tables in reverse order.
5. Run `yarn db:migrate` locally before tests.
