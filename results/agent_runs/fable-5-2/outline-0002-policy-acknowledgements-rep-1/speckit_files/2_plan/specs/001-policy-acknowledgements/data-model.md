# Phase 1 Data Model: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL, created by Sequelize CLI migrations in `server/migrations/`, with models in `server/models/`. Ids are UUIDs. Every table carries `teamId` so that workspace deletion and tenant scoping are straightforward. Column names follow the repository's camelCase convention.

## Overview

```text
acknowledgement_requests 1 ──── n acknowledgement_rounds
        │ 1                                
        ├──── n acknowledgement_audience_entries   (what the owner chose)
        ├──── n acknowledgement_audience_members   (the resolved people)
        ├──── n acknowledgement_covered_documents  (per round)
        └──── n acknowledgements ──── 1 acknowledgement_snapshots

user_permissions.acknowledgementRequestId ──── acknowledgement_requests   (request grants)
file_operations.options.acknowledgementRequestId                          (evidence exports)
```

Spec entity → table: Acknowledgement request → `acknowledgement_requests`; Audience member → `acknowledgement_audience_members`; Covered document → `acknowledgement_covered_documents`; Acknowledgement (response) → `acknowledgements` + `acknowledgement_snapshots`; Round → `acknowledgement_rounds`; Evidence export → `file_operations` (existing).

---

## acknowledgement_requests

Model `AcknowledgementRequest` (`ParanoidModel` is **not** used; rows are either kept or hard deleted by withdrawal with no acknowledgements). `eventNamespace = "acknowledgementRequests"`.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID, FK `teams` ON DELETE CASCADE | |
| `documentId` | UUID, no FK | The request's own document. Kept after permanent deletion of the document. |
| `documentTitle` | STRING | Title when the request started; refreshed at each new round. Used when the document is gone. |
| `createdById` | UUID, FK `users` ON DELETE SET NULL | The requester. |
| `createdByName` | STRING | Requester's name at creation. |
| `audienceUpdatedById` | UUID, FK `users` ON DELETE SET NULL | The grantor: who started the request or last changed its audience (research R4). |
| `message` | TEXT, nullable | Plain text, max 1,000 characters. |
| `dueAt` | DATE (timestamptz) | |
| `requireTypedName` | BOOLEAN, default false | |
| `includeChildren` | BOOLEAN, default false | Policy pack. |
| `round` | INTEGER, default 1 | Current round number. |
| `state` | STRING enum `open` \| `closed` \| `withdrawn`, default `open` | |
| `closedAt`, `closedById` | DATE, UUID nullable | `closedById` null for automatic closing. |
| `closeReason` | STRING enum `manual` \| `expired` \| `document_archived` \| `document_deleted` \| `document_unpublished`, nullable | |
| `withdrawnAt`, `withdrawnById` | DATE, UUID nullable | |
| `audienceSyncedAt` | DATE, nullable | Set when the background audience sync for the latest change has finished. |
| `createdAt`, `updatedAt` | DATE | |

Indexes: `(teamId, state)`; `(documentId)`; `(state, dueAt)` for the reminder and auto-close jobs.

Validation: `dueAt` in the future and at most 366 days ahead when set or changed; `message` length; `state` transitions below.

### State transitions

```text
          ┌── close (owner / 30 days past due / document archived, deleted, unpublished) ──▶ closed
open ─────┤
          ├── withdraw, acknowledgements exist ──▶ withdrawn
          └── withdraw, no acknowledgements ─────▶ (row deleted)
```

`closed` and `withdrawn` are terminal. `round` only increases, and only while `open`.

---

## acknowledgement_rounds

Model `AcknowledgementRound`.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK `acknowledgement_requests` ON DELETE CASCADE | |
| `number` | INTEGER | 1, 2, … |
| `startedAt` | DATE | Lower bound for in-person briefing dates. |
| `startedById` | UUID, FK `users` ON DELETE SET NULL | |

Unique: `(requestId, number)`.

---

## acknowledgement_audience_entries

Model `AcknowledgementAudienceEntry`. The audience definition.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK ON DELETE CASCADE | |
| `type` | STRING enum `user` \| `group` \| `everyone` | |
| `userId` | UUID, FK `users` ON DELETE CASCADE, nullable | Set when `type = user`. |
| `groupId` | UUID, FK `groups` ON DELETE CASCADE, nullable | Set when `type = group`. |
| `createdById` | UUID | |
| `createdAt` | DATE | |

Unique: `(requestId, userId)` where `userId` is not null; `(requestId, groupId)` where `groupId` is not null; `(requestId)` where `type = 'everyone'`.

Validation: exactly the id matching `type` is set; the user or group belongs to the same team; users must be active when added.

Cascades here are safe: an entry is configuration, not evidence.

---

## acknowledgement_audience_members

Model `AcknowledgementAudienceMember`. One row per person asked on a request.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | Appears (encoded) in the email link. |
| `teamId` | UUID | |
| `requestId` | UUID, FK ON DELETE CASCADE | Deleting a request is only possible when it has no acknowledgements. |
| `userId` | UUID, FK `users` ON DELETE NO ACTION | Users are soft deleted; hard deletion happens only with the workspace. |
| `source` | STRING enum `user` \| `group` \| `everyone` | Primary reason the person is in the audience (precedence in that order). |
| `accessState` | STRING enum `ready` \| `needs_access` | `needs_access`: could not be given view access to every covered document; not asked. |
| `accessGranted` | BOOLEAN, default false | True if the request created at least one grant for this person. |
| `addedAt` | DATE | |
| `addedInRound` | INTEGER | |
| `removedAt` | DATE, nullable | Removed from the audience but kept because they hold acknowledgements. Not asked again. |
| `linkNonce` | BLOB (32 bytes) | Random; input to the email link HMAC. Never sent to clients. |
| `lastEmailedAt` | DATE, nullable | Any request, reminder or nudge email. |
| `lastReminderSlot` | STRING, nullable | Last scheduled reminder slot sent (`due-3d`, `due`, `overdue-1`, …). Cleared at a new round. |
| `createdAt`, `updatedAt` | DATE | |

Unique: `(requestId, userId)`. Index: `(userId, requestId)` for the To confirm list; `(requestId, lastEmailedAt)`.

The default scope never selects `linkNonce`; a named scope `withLinkNonce` is used only by the email-link helper.

### Derived status (not stored)

Evaluated in this order for the current round:

1. `left` — the user is suspended or deleted.
2. `needs_access` — `accessState = needs_access`.
3. `confirmed` — an acknowledgement exists in the current round for every active covered document.
4. `overdue` — `dueAt` has passed.
5. `outstanding`.

A person who left but had confirmed is shown as Left the workspace with their acknowledgement.

**Progress**: `confirmed` = members meeting rule 3 (including those who later left); `total` = members with `removedAt` null and `accessState = ready`, minus those who left without confirming.

---

## acknowledgement_covered_documents

Model `AcknowledgementCoveredDocument`.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK ON DELETE CASCADE | |
| `round` | INTEGER | |
| `documentId` | UUID, no FK | |
| `documentTitle` | STRING | Title when the round started. |
| `isRoot` | BOOLEAN | True for the request's own document. |
| `active` | BOOLEAN | True only for the current round of an open request while the document still qualifies. |
| `removedAt` | DATE, nullable | Set when a nested document stops being covered mid-round. |
| `createdAt` | DATE | |

Unique: `(requestId, round, documentId)`.

Partial unique index: `(documentId) WHERE active` — a document is covered by at most one open request (FR-003).

When a round starts, the previous round's rows are set `active = false` and the new set is inserted in the same transaction. When a request closes or is withdrawn, all its rows are set `active = false`.

---

## acknowledgement_snapshots

Model `AcknowledgementSnapshot`. The text a person was shown, stored once per distinct content.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID, FK `teams` ON DELETE CASCADE (guarded by trigger, see below) | |
| `documentId` | UUID, no FK | |
| `contentHash` | STRING(64) | SHA-256 hex of the canonical `{ title, content }`. |
| `title` | STRING | |
| `content` | JSONB | ProseMirror document. |
| `documentUpdatedAt` | DATE | `documents.updatedAt` at snapshot time; shown as the version date in exports. |
| `createdAt` | DATE | No `updatedAt`. |

Unique: `(documentId, contentHash)`. Created with find-or-create under that constraint.

---

## acknowledgements

Model `Acknowledgement`. `eventNamespace = "acknowledgements"`. Immutable.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID | |
| `requestId` | UUID, FK `acknowledgement_requests` ON DELETE RESTRICT | |
| `round` | INTEGER | |
| `documentId` | UUID, no FK | |
| `documentTitle` | STRING | |
| `snapshotId` | UUID, FK `acknowledgement_snapshots` ON DELETE RESTRICT | The exact content version. |
| `userId` | UUID, no FK | The person who acknowledged. |
| `userName` | STRING | As it was when recorded. |
| `userEmail` | STRING, nullable | As it was when recorded (`users.email` is cleared on account deletion). |
| `method` | STRING enum `app` \| `email` \| `in_person` | |
| `typedName` | STRING(255), nullable | Required for `app` and `email` when the request requires it. |
| `recordedById` | UUID, nullable | Set for `in_person`. |
| `recordedByName` | STRING, nullable | |
| `briefedOn` | DATEONLY, nullable | Set for `in_person`. |
| `ip` | STRING, nullable | Device that submitted the record (the recorder's for `in_person`). |
| `userAgent` | STRING(1024), nullable | Same attribution. |
| `createdAt` | DATE | Acknowledgement time. No `updatedAt`. |

Unique: `(requestId, round, userId, documentId)` (FR-017). Indexes: `(requestId, round)`; `(userId)`.

Validation at creation (in `Acknowledgement.record`, the only way rows are created):

- request is `open`, feature enabled, `round` equals the request's current round;
- the document has an `active` covered row for this request;
- the person has a member row with `accessState = ready` and `removedAt` null, and is an active user;
- `typedName` trimmed, 1–255 characters when required for `app` and `email`;
- for `in_person`: `recordedById` differs from `userId`; `briefedOn` within the allowed range (research R19);
- the supplied `contentHash` (app and email) equals the hash of the persisted document inside the transaction.

Insert uses `ON CONFLICT DO NOTHING` on the unique index and then returns the surviving row.

### Immutability

- Model hooks `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate`, `BeforeBulkDestroy` throw.
- Migration creates a trigger function used by `BEFORE UPDATE OR DELETE` triggers on `acknowledgements` and `acknowledgement_snapshots`. It raises an exception unless `current_setting('outline.acknowledgement_purge', true) = 'on'`.
- `server/commands/teamPermanentDeleter.ts` sets that setting with `SET LOCAL` in the transaction where it deletes the workspace's acknowledgement data, in this order: acknowledgements, snapshots, covered documents, members, entries, rounds, requests.

---

## Changes to existing tables and types

### user_permissions

| Column | Type | Notes |
|---|---|---|
| `acknowledgementRequestId` | UUID, FK `acknowledgement_requests` ON DELETE CASCADE, nullable | Marks a request grant. |

Index: `(acknowledgementRequestId)` where not null.

Invariants for rows with this column set: `documentId` set, `collectionId` null, `sourceId` null, `permission = read`. They are excluded from sourced-membership creation, copying to child documents, move recalculation and "shared with you" notifications (research R4). The cascade applies only when a request with no acknowledgements is deleted.

### file_operations

No schema change. `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"` is added, and `FileOperationOptions` gains `acknowledgementRequestId?: string` and `includesPolicyText?: boolean`. `documentId` is left null on these rows so that the generic document-export policy branch does not apply.

### shared/types

- `PlanFeature.PolicyAcknowledgements = "policyAcknowledgements"` (added to `Plan.Community` in `PlanHelper.features`).
- `TeamPreference.PolicyAcknowledgements = "policyAcknowledgements"` with default `true` in `TeamPreferenceDefaults`.
- `NotificationEventType.AcknowledgementRequested = "acknowledgementRequests.create"` and `NotificationEventType.AcknowledgementRecorded = "acknowledgements.record"`, both default `true`.
- `AcknowledgementRequestState`, `AcknowledgementMethod`, `AcknowledgementStatus`, `AcknowledgementAudienceType`, `AcknowledgementAccessState` enums in a new `shared/types/acknowledgements.ts`.
- Limits in `shared/validations.ts` (`AcknowledgementValidation`): `maxMessageLength = 1000`, `maxTypedNameLength = 255`, `maxAudienceSize = 10000`, `maxSheetRows = 2000`, `maxDueDays = 366`, `defaultDueDays = 14`, `autoCloseDays = 30`, `excerptLength = 600`.

### server/env.ts

`POLICY_ACKNOWLEDGEMENTS_ENABLED` boolean, default `true`.

---

## Client models (`app/models`, `app/stores`)

- `AcknowledgementRequest` — mirrors the request summary from [contracts/api.md](./contracts/api.md): observable fields for settings, state, round, `progress`, and `viewer` (own status and per-document detail). Computed `isOpen`, `isOverdue`, `nextUnconfirmedDocumentId`.
- `AcknowledgementRequestsStore` — `fetchForDocument`, `fetchToConfirm`, mutations for each lifecycle action, `confirm`, and report rows kept per request and round in an `observable.map`. Computed `toConfirm` list and count for the sidebar.
- `Membership` (existing) gains `acknowledgementRequestId`.

---

## Migrations

Generated with `yarn sequelize migration:create`, one concern each, in this order:

1. `create-acknowledgement-requests` (requests, rounds, audience entries, audience members, covered documents, with indexes).
2. `create-acknowledgements` (snapshots, acknowledgements, unique indexes, immutability trigger function and triggers).
3. `add-acknowledgement-request-to-user-permissions`.

All tables are new, so indexes are created inline. The index on the existing `user_permissions` table is created with `CONCURRENTLY` in a migration that does not run in a transaction, following recent migrations in `server/migrations/`.
