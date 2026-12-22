# Data Model: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-12

All tables are created in one migration (`server/migrations/2026121xxxxxxx-create-acknowledgements.js`) and use UUID primary keys and `createdAt`/`updatedAt` timestamps, following the existing models. The models live in `server/models/` and are exported from `server/models/index.ts`. See [research.md](./research.md) for the reasoning behind each choice.

## Shared enums (`shared/types/acknowledgements.ts`)

```ts
export enum AcknowledgementRequestState { Open = "open", Closed = "closed", Withdrawn = "withdrawn" }
export enum AcknowledgementCloseReason { Manual = "manual", Expired = "expired", DocumentArchived = "document_archived", DocumentDeleted = "document_deleted", DocumentUnpublished = "document_unpublished" }
export enum AcknowledgementMethod { InApp = "in_app", Email = "email", InPerson = "in_person", Integration = "integration" }
export enum AcknowledgementAudienceSource { User = "user", Group = "group", Everyone = "everyone" }
export enum AcknowledgementAccessStatus { CanOpen = "can_open", Granted = "granted", CannotOpen = "cannot_open" }
export enum AcknowledgementStatus { Confirmed = "confirmed", Outstanding = "outstanding", Overdue = "overdue", LeftWorkspace = "left_workspace", CannotOpen = "cannot_open" }
export enum AcknowledgementDeliveryKind { Initial = "initial", Reminder = "reminder", Nudge = "nudge" }
```

Limits go in `shared/validations.ts` as `AcknowledgementValidation`: `maxMessageLength = 1000`, `maxTypedNameLength = 255`, `maxAudience = 10000`, `maxSheetRows = 2000`, `maxSheetBytes = 1_000_000`, `maxDueDays = 365`, `defaultDueDays = 14`, `autoCloseDays = 30`, `maxCoveredDocuments = 100`.

---

## AcknowledgementRequest (`acknowledgement_requests`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK → teams (CASCADE) | |
| documentId | UUID, **no FK** | Root document. Not cascaded, so records survive document deletion. |
| coveredDocumentIds | UUID[] NOT NULL | Fixed set and always includes `documentId`. Has at most 100 entries. Changed only by `update` (FR-004). |
| includeChildDocuments | BOOLEAN NOT NULL DEFAULT false | |
| createdById | UUID FK → users (SET NULL is not used, users are paranoid) | |
| lastUpdatedById | UUID | Used as the granting principal for later group joins (R2). |
| audienceUserIds | UUID[] NOT NULL DEFAULT '{}' | Audience definition. |
| audienceGroupIds | UUID[] NOT NULL DEFAULT '{}' | |
| audienceEveryone | BOOLEAN NOT NULL DEFAULT false | |
| message | TEXT NULL | Plain text, ≤ 1000 characters. |
| requireTypedName | BOOLEAN NOT NULL DEFAULT false | |
| dueAt | TIMESTAMPTZ NOT NULL | Must be later than now and no more than 365 days ahead when created or updated. |
| round | INTEGER NOT NULL DEFAULT 1 | Incremented by re-ask. |
| roundStartedAt | TIMESTAMPTZ NOT NULL | |
| state | ENUM(open, closed, withdrawn) NOT NULL DEFAULT open | |
| closedAt / closedById / closeReason | TIMESTAMPTZ / UUID / ENUM | |
| withdrawnAt / withdrawnById | TIMESTAMPTZ / UUID | |
| secret | BYTEA NOT NULL | 32 random bytes used for the HMAC key (R7). Never presented. |

**Indexes**:

- Unique partial index on `(documentId) WHERE state = 'open'`, which enforces FR-002.
- `(teamId, state, dueAt)` for the cron task.
- GIN index on `coveredDocumentIds` for document lifecycle lookups.
- GIN index on `audienceGroupIds`.

**Validation**:

- The root document must be published, not a template, not archived and not deleted.
- The number of distinct audience people must be between 1 and 10,000.
- `dueAt` must be within its window.
- `coveredDocumentIds` must be a subset of the root document and its descendants at the time of send or update.

**State transitions**:

```text
          create
            │
            ▼
   ┌──── open ────┐  reask: round += 1, roundStartedAt = now (stays open)
   │      │       │  update: audience/dueAt/message/coveredDocumentIds
 close  auto-close withdraw
 (manual) (dueAt+30d, │
   │   doc archived/  │
   │   deleted/       │
   │   unpublished)   ▼
   ▼      ▼       withdrawn  (terminal; hidden from normal report view)
 closed (terminal; report + export remain)
```

Only `open` requests accept updates, re-asks, nudges, confirmations, in-person records and token use. A request is never physically deleted while it has acknowledgements. Team permanent deletion is the only exception (R4).

---

## AcknowledgementAudienceMember (`acknowledgement_audience_members`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| requestId | UUID FK → acknowledgement_requests (RESTRICT) | |
| teamId | UUID | |
| userId | UUID, **no FK** | |
| sources | TEXT[] NOT NULL | Values are `user`, `group:<uuid>` and `everyone`. An empty array with `removedAt` set means the person left. |
| addedAt | TIMESTAMPTZ NOT NULL | |
| removedAt | TIMESTAMPTZ NULL | Set when the person leaves the audience. The row is kept for history. |
| accessStatus | ENUM(can_open, granted, cannot_open) | Evaluated at add time and refreshed when the report loads. |
| grantedMembershipIds | UUID[] NOT NULL DEFAULT '{}' | The `user_permissions` rows created by this request (R3). |

**Indexes**:

- Unique index on `(requestId, userId)`.
- `(requestId, removedAt)`.
- `(userId, removedAt)` for the To confirm list.

**Rules**:

- When a person leaves a group, the group source is removed. If no sources remain and the person has no acknowledgement in any round, `removedAt` is set (FR-008).
- A person who has confirmed is never removed from reporting. When an owner removes such a person directly (US4-5), `removedAt` is set but the person's rows still appear in the report with the status "Confirmed (removed from audience)".

---

## Acknowledgement (`acknowledgements`): immutable

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID | |
| requestId | UUID FK → acknowledgement_requests (RESTRICT) | |
| round | INTEGER NOT NULL | Equals `request.round` at the time of recording. |
| userId | UUID, **no FK** | The person the record is about. |
| userName / userEmail | VARCHAR(255) | Snapshot taken at recording time. |
| documentId | UUID, **no FK** | The covered document. |
| versionId | UUID FK → acknowledgement_versions (RESTRICT) | The confirmed version (R5). |
| method | ENUM(in_app, email, in_person, integration) | |
| recordedById | UUID NULL | Required for `in_person`, otherwise null. |
| recordedByName | VARCHAR(255) NULL | Snapshot. |
| typedName | VARCHAR(255) NULL | Required and non-empty after trimming when `request.requireTypedName` is set, for every method except in_person. |
| briefingDate | DATE NULL | `in_person` only. Must be on or before today and on or after the request's creation date. |
| ipAddress | VARCHAR(255) | Normalized as `Event.ip`. For in_person this is the recorder's address. |
| userAgent | VARCHAR(512) | Truncated if longer. |
| createdAt | TIMESTAMPTZ | The time the confirmation was made. There is no `updatedAt`. |

**Indexes**:

- Unique index on `(requestId, round, userId, documentId)`, which enforces FR-013.
- `(requestId, round)`.
- `(userId)`.

**Immutability**:

- Model hooks throw on update and destroy.
- A database trigger rejects `UPDATE`, and rejects `DELETE` unless the purge GUC is set (R4).
- No API route updates or deletes these rows.

**Creation preconditions** (enforced in `acknowledgementCreator`):

1. The request is open and the feature is enabled.
2. The person has an active audience row, is an active user, and can `read` the document (FR-010).
3. The document is in `coveredDocumentIds`.
4. `versionHash` matches the current content (R5). This applies to in_app, email and integration. In-person records use the current version at recording time.
5. The typed name is present when required.
6. For in_person, the recorder is not the person, and the person is a member of a group the recorder administers (`GroupUser.permission = admin`). That group must be in `audienceGroupIds`, or any group qualifies when `audienceEveryone` is set (FR-022).

---

## AcknowledgementVersion (`acknowledgement_versions`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID | |
| documentId | UUID, **no FK** | |
| contentHash | CHAR(64) | sha256 of the canonical content JSON. |
| title | VARCHAR | |
| content | JSONB | ProseMirror JSON, used to render HTML or PDF for the export. |
| text | TEXT | Plain-text rendering, kept for search and fallback. |
| documentUpdatedAt | TIMESTAMPTZ | The document's last-updated time when the snapshot was taken. |
| createdAt | TIMESTAMPTZ | |

**Indexes**: unique index on `(documentId, contentHash)`.

Rows are append-only and protected by the same trigger as acknowledgements. They are inserted with `ON CONFLICT DO NOTHING`.

---

## AcknowledgementDelivery (`acknowledgement_deliveries`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| requestId | UUID FK → acknowledgement_requests (CASCADE is not used, RESTRICT) | |
| round | INTEGER | |
| userId | UUID | |
| kind | ENUM(initial, reminder, nudge) | |
| slot | VARCHAR(32) | Values are `initial`, `due-3`, `due-0`, `weekly-<n>` and `nudge:<yyyy-mm-dd>`. |
| sentOn | DATE | The UTC day the email was sent. |
| createdAt | TIMESTAMPTZ | |

**Indexes**:

- Unique index on `(requestId, round, userId, slot)`, which gives once per slot.
- Unique index on `(requestId, userId, sentOn)`, which gives once per day (FR-020, SC-007).

---

## Evidence export (reuses `file_operations`)

- `type = export`, `format = acknowledgement-evidence`, `documentId = request.documentId`, `userId = requester`, and `options = { acknowledgementRequestId, includeWithdrawn: boolean }`. `includeWithdrawn` may only be set by admins.
- Expiry and cleanup use the existing `CleanupExpiredFileOperationsTask`. That task deletes the ZIP, not the evidence data.

---

## Derived status (per person, current round)

Status is computed in `AcknowledgementRequest.statusFor(member, acknowledgements, user)` and in SQL for report filters. The first rule that matches wins:

1. The user is suspended or deleted: **Left the workspace**. These people are excluded from the outstanding and overdue counts.
2. The person has an acknowledgement for every `coveredDocumentId` in `request.round`: **Confirmed**.
3. `accessStatus = cannot_open`: **Can't open the policy**.
4. `now ≤ dueAt`: **Outstanding**.
5. Otherwise: **Overdue**.

The aggregate is `confirmedCount / (audienceCount − leftCount)`. Pack progress per person is `confirmedDocs / coveredDocumentIds.length`.

---

## Policy abilities (`server/policies/acknowledgementRequest.ts`)

| Ability | Subject | Rule |
|---|---|---|
| `createAcknowledgementRequest` | Document | The document allows `update`, is published, not a template and not archived. The feature is enabled and there is no open request (the last part is checked in the command). |
| `read` | AcknowledgementRequest | Same team, plus `manage`, or audience membership, or `read` on the root document. The response then only holds the person's own data and aggregates. |
| `manage` (update, reask, close, withdraw, nudge, export, report) | AcknowledgementRequest | The request is not withdrawn, apart from admin read. The actor can `update` the root document or is a team admin. |
| `acknowledge` | AcknowledgementRequest | Open, feature enabled and active audience row. FR-010 is checked per document. |
| `recordInPerson` | AcknowledgementRequest | Open, feature enabled and `isGroupAdmin` on at least one in-scope group. Per-person scope is checked in the command. |
| `readWithdrawn` | AcknowledgementRequest | Team admin only. |
| `download` (FileOperation, evidence format) | FileOperation | `fileOperation.userId === actor.id` or a team admin. |

Managers who record in person see only the report rows for their in-scope people and their own recordings, through `report?scope=mine`.
