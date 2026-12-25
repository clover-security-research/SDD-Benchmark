# Data Model: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document lists the entities required by the specification, the persistence choices from research, and the validation and state rules. Column names are the database names. Sequelize model names follow the repository's camelCase attributes.

## Overview of Changes

| Change | Kind | Purpose |
|--------|------|---------|
| `collection_inbound_addresses` | New table | One active address per collection, plus retired addresses (R7) |
| `inbound_messages` | New table | Delivery log, dedupe key, raw message reference, outcome (R5, R15) |
| `comments.sourceMetadata` | New nullable JSONB column | Email attribution on comments (R19) |
| `Document.sourceMetadata` | Existing JSON column, new key `inboundEmail` | Email attribution on pages (R19) |
| `TeamPreference.InboundEmail` | New enum value in `shared/types/team.ts` | Workspace admin switch (R14); stored in the existing team preferences JSON, no migration |
| `Event.data.source = "email"` | Convention on existing events | Activity feed marker (R19) |

## CollectionInboundAddress

**Table**: `collection_inbound_addresses`
**Model**: `server/models/CollectionInboundAddress.ts`

Represents one inbound address for a collection. Regenerating creates a new row and retires the previous row. Turning email off retires the active row without creating another.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | UUID | no | Primary key |
| `collectionId` | UUID | no | FK to `collections.id`, cascade on delete |
| `teamId` | UUID | no | Denormalized for team-scoped lookups; FK to `teams.id` |
| `token` | string(10) | no | Random `[a-z0-9]{10}`; unique across all rows (R7) |
| `localPartSlug` | string(64) | yes | Cosmetic name slug used when the address was created |
| `active` | boolean | no | `true` for the one address shown and accepting mail |
| `createdById` | UUID | no | Manager who turned on email or regenerated; FK to `users.id` |
| `lastReceivedAt` | timestamp | yes | Updated when mail is accepted, for display |
| `retiredAt` | timestamp | yes | Set when the address is regenerated or turned off |
| `createdAt`, `updatedAt` | timestamp | no | Standard |

**Indexes and constraints**

- Unique index on `token`. Exact-match lookup is the resolution path for inbound mail.
- Partial unique index on `collectionId` where `active = true`. This enforces FR-001 ("exactly one active address").
- Index on `(teamId, active)` for workspace-level disable and listing.

**Validation rules**

- `token` must match `^[a-z0-9]{10}$` and is generated server-side only.
- Enabling email on a collection that already has an active row is rejected as a no-op that returns the existing address (idempotent enable).
- Regenerate and turn-off are rejected for callers who are not collection managers or workspace admins (FR-005).

**State transitions**

```
(none) --enable--> active
active --regenerate--> retired (old token), new active row
active --disable--> retired
retired --(never reactivated)
```

A retired token is never reused. A regenerated address stops resolving at the moment its row is retired (FR-003). Mail to a retired token is logged with outcome `Address turned off` when the token belongs to a collection (spec User Story 6).

## InboundMessage

**Table**: `inbound_messages`
**Model**: `server/models/InboundMessage.ts`

One received message and its outcome. This is the delivery log (FR-037) and the dedupe record (FR-035). Kept 30 days (FR-038); raw content retention is described in R15.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | UUID | no | Primary key; also the storage key suffix |
| `teamId` | UUID | yes | Set once the address or reply target resolves to a workspace |
| `collectionId` | UUID | yes | Set for collection addresses; FK to `collections.id`, set null on delete |
| `collectionAddressId` | UUID | yes | FK to `collection_inbound_addresses.id`, set null on delete |
| `replyCommentId` | UUID | yes | Set for reply addresses; FK to `comments.id`, set null on delete |
| `provider` | string | no | `ses` or `mailgun` |
| `purpose` | string | no | `new`, `append`, or `reply` |
| `messageIdHeader` | string | yes | Normalized RFC `Message-ID`, or the SES message id |
| `dedupeKey` | string | no | SHA-256 over normalized message id, recipient, purpose (R5) |
| `recipient` | string | no | Recipient address as received, lower-cased |
| `senderAddress` | string | yes | `From` address, lower-cased |
| `senderUserId` | UUID | yes | Matched active user (R10) |
| `actingUserId` | UUID | yes | User recorded as creator or author; the sender or the address owner |
| `subject` | string | yes | Subject as received, truncated to 1000 characters for display |
| `sentAt` | timestamp | yes | Date from the message header, used for append headings |
| `receivedAt` | timestamp | no | Provider notification time |
| `mailChecks` | JSONB | no | `{ spf, dkim, dmarc }`, each `pass`, `fail`, `unknown`, or absent (FR-034) |
| `outcome` | string | no | One of the outcomes below; `Received` while pending |
| `reason` | string | yes | Human-readable reason for drops and failures |
| `rawStorageKey` | string | yes | Private storage key for the raw MIME; null once purged |
| `documentId` | UUID | yes | Page created or appended; FK to `documents.id`, set null on delete |
| `commentId` | UUID | yes | Comment created by a reply; FK to `comments.id`, set null on delete |
| `attempts` | integer | no | Default 0; incremented by the task |
| `createdAt`, `updatedAt` | timestamp | no | Standard |

**Outcomes** (`shared/types/inboundEmail.ts`): `Received`, `Filed`, `Added to page`, `Replied`, `Unknown sender`, `Address turned off`, `Dropped`, `Failed`. Terminal outcomes are everything except `Received`.

**Indexes and constraints**

- Unique index on `dedupeKey`. Insert uses `ON CONFLICT DO NOTHING` (R5).
- Index on `(collectionId, receivedAt DESC)` for the delivery log query, which is filtered to the last 30 days.
- Index on `(outcome, receivedAt)` for the retry sweep and retention cleanup.
- Index on `documentId` and `commentId` for "link to resulting page or comment" lookups.

**Validation rules**

- `dedupeKey` is never empty. When the message has no `Message-ID` and the provider has no id, the key is the SHA-256 of the raw bytes.
- `mailChecks` values are recorded as received and never change the outcome (FR-034).
- `reason` must be user-safe. It must not contain the signing key, raw headers, or message content.

**State transitions**

```
Received --(task starts, row locked)--> Received (attempts+1)
Received --> Filed | Added to page | Replied          (success, terminal)
Received --> Unknown sender | Address turned off | Dropped   (business outcome, terminal, no retry)
Received --(error, attempts < 4)--> Received          (Bull retry with backoff)
Received --(error, attempts = 4)--> Failed            (failure handler, terminal)
```

A terminal row is never changed by a later attempt or a duplicate notification (R5). The failure handler reloads the row under a lock before writing `Failed` and never overwrites a terminal success (AGENTS.md import rule, applied the same way here).

## Comment (changed)

**Table**: `comments`

| Change | Detail |
|--------|--------|
| Add `sourceMetadata` | JSONB, nullable. Shape `{ inboundEmail: { messageId, senderId, senderName } }` when created by email |

No backfill is needed; existing rows stay `null`.

## Document (changed, no migration)

`Document.sourceMetadata` already exists as JSON. Pages filed or appended by email store:

```json
{ "inboundEmail": { "messageId": "<...>", "senderId": "<uuid>", "senderName": "..." } }
```

`senderName` is used for the "Sent by <name> via email" header (FR-022). The page presenter already returns `sourceMetadata`, so the frontend can read it without a new endpoint. The `SourceMetadata` type in `shared/types/attachments.ts` gains the optional `inboundEmail` key.

## Team preference (changed, no migration)

`TeamPreference.InboundEmail` is added to the enum in `shared/types/team.ts`. Stored in the existing `teams.preferences` JSON column. Default is on. When off, mail to the workspace's addresses is dropped with `Dropped` and reason "Inbound email is turned off for this workspace" (FR-007), and new comment notifications omit the thread reply address.

## Entity relationships

```
Collection 1 ── * CollectionInboundAddress   (one active at a time)
Collection 1 ── * InboundMessage             (via collectionId; null for reply-only messages)
CollectionInboundAddress 1 ── * InboundMessage
Comment 1 ── * InboundMessage                (replies; via replyCommentId and commentId)
Document 1 ── * InboundMessage               (filed or appended; via documentId)
User 1 ── * InboundMessage                   (senderUserId, actingUserId)
```

## Access rules

| Entity | Who can read | Who can change |
|--------|--------------|----------------|
| CollectionInboundAddress (`token`, `active`) | Anyone who can read the collection (FR-005) | Collection managers and workspace admins |
| InboundMessage (delivery log) | Collection managers and workspace admins only (FR-038) | None through the API; written by the system |
| Raw original message | Users who can read the associated page (FR-014) | None |
| Document email attribution | Anyone who can read the page | Set by the system only |

## Retention

| Data | Retention | Mechanism |
|------|-----------|-----------|
| `inbound_messages` rows | 30 days from `receivedAt` | `CleanupOldInboundMessagesTask` |
| Raw message for drops and failures | Same as the row | Deleted with the row, and before the row is removed |
| Raw message for filed messages | Lifetime of the page (spec assumption) | Removed by the existing document deletion flow, since the storage key is referenced from the row |
| Retired collection addresses | Kept until the collection is deleted | Cascade on collection delete |

## Migrations

Create with `yarn sequelize migration:create --name=<name>`, run with `yarn db:migrate`. Expected migrations, in order:

1. `add-collection-inbound-addresses` creates the table, the unique token index, and the partial unique index on active rows.
2. `add-inbound-messages` creates the table and the dedupe, log and retry indexes.
3. `add-comment-source-metadata` adds the nullable `sourceMetadata` column to `comments`.

Each migration is additive, has a working `down`, and is safe to run concurrently with the old application version. Index creation on large tables uses `CREATE INDEX CONCURRENTLY` where the migration tooling allows it. Migrations that serialize with other startup migrations use `LockHelper.tryAcquire` polling (AGENTS.md rule).
