# Data Model: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Column names are the Sequelize attribute names in camelCase, and the physical columns are snake_case, as in the existing models.

## 1. CollectionEmailAddress

**Table**: `collection_email_addresses` | **Model**: `server/models/CollectionEmailAddress.ts`

One row per collection with email turned on. Turning email off deletes the row. Regenerating replaces `token` in place, which retires the old address immediately (FR-002).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `collectionId` | UUID | FK to `collections`, unique, `ON DELETE CASCADE`. |
| `teamId` | UUID | FK to `teams`, denormalized for scoped lookups. Indexed. |
| `token` | string(10) | `[a-z0-9]{10}`, globally unique. Indexed. Changing it retires the old address. |
| `ownerId` | UUID | FK to `users`: the manager who turned email on. Used for viewer-sent mail (FR-021). |
| `lastReceivedAt` | timestamp, nullable | Updated when any message is filed, appended or replied to. |
| `createdAt`, `updatedAt` | timestamps | Standard. |

**Derived values** (not stored):
- `address`: `<collection-slug>-<token>@<INBOUND_EMAIL_DOMAIN>`. The collection slug is derived from the collection name at display time (`Collection` has `urlId` but no stored slug column). It is display-only; routing uses `token`.

**Validation rules**:
- `token` matches `^[a-z0-9]{10}$` before any write.
- `ownerId` must belong to `teamId` and be able to manage the collection when set or regenerated.
- Creation is refused when the provider is not configured (FR-031) or the team is outside the rollout allow-list (research R11).

**State transitions**:

```text
(none) --turn on (manager)--> active(token T1, owner O)
active --regenerate (manager/admin)--> active(token T2, owner O)   # T1 stops accepting mail at once
active --turn off (manager/admin)----> (none)                       # all mail dropped; row deleted
active --owner loses manage or is suspended--> active (owner unchanged; fallback applies at filing time, spec US2 AC3)
```

**Indexes**: unique on `collectionId`; unique on `token`; index on `teamId`.

## 2. InboundMessage

**Table**: `inbound_messages` | **Model**: `server/models/InboundMessage.ts`

One row per received delivery for one address or one reply address (spec Key Entities). Also the delivery log entry (FR-036). Purged after 30 days (FR-037).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | FK to `teams`. Owning workspace. Indexed with `createdAt`. |
| `collectionId` | UUID, nullable | FK to `collections`. Set for collection addresses; for replies, the collection of the commented document. |
| `collectionEmailAddressId` | UUID, nullable | FK to `collection_email_addresses`, `ON DELETE SET NULL`. Null when the address was turned off or for replies. |
| `kind` | enum `collection`, `reply` | Routing kind. |
| `recipient` | string(320) | Full envelope recipient as received, lowercase. |
| `provider` | enum `ses`, `mailgun` | Source provider. |
| `providerMessageId` | string(512), nullable | Provider's delivery id or `Message-ID`. |
| `dedupeKey` | string(512), nullable | `<recipient>|<providerMessageId>`, unique when non-null (FR-038). Null for duplicate rows. |
| `senderEmail` | string(320), nullable | From the `From` header, lowercase. |
| `senderUserId` | UUID, nullable | FK to `users`. Matched active user (FR-017). Null for unknown senders. |
| `actingUserId` | UUID, nullable | FK to `users`. The user who is the creator or the reply author: the address owner for viewer mail, otherwise the sender. |
| `subject` | string(998), nullable | Stored for the log. |
| `receivedAt` | timestamp | Provider acceptance time when known, otherwise webhook time. |
| `mailChecks` | JSONB | `{ spf, dkim, dmarc }` as reported by the provider (FR-024). |
| `outcome` | enum | `Queued`, `Filed`, `AddedToPage`, `Replied`, `UnknownSender`, `NoAccess`, `AddressTurnedOff`, `Duplicate`, `Dropped`, `Failed`. `Queued` is transient. `Dropped` covers empty replies and workspace-off drops. |
| `reason` | string, nullable | Human-readable reason for non-success outcomes. Never contains message bodies or keys. |
| `documentId` | UUID, nullable | FK to `documents`, `ON DELETE SET NULL`. The created or appended page. |
| `commentId` | UUID, nullable | FK to `comments`, `ON DELETE SET NULL`. The reply comment. |
| `originalKey` | string, nullable | Private storage key of the raw message (research R7). Deleted with the row. |
| `details` | JSONB | `{ skippedAttachments: [{ name, size, reason }], images: [{ url, status: "copied" \| "kept", reason? }], attempts, sizeBytes }`. |
| `attempts` | integer | Processing attempts, default 0. |
| `createdAt`, `updatedAt` | timestamps | Standard. |

**Validation rules**:
- `outcome = Failed` requires `reason`.
- `dedupeKey` is set only on the first delivery; a second delivery with the same key gets `outcome = Duplicate` and `dedupeKey = null`.
- `senderUserId` is set only when the matched user belongs to `teamId` (FR-017, edge case: another workspace on the same instance).

**State transitions**:

```text
(webhook accepted) Queued --task success--> Filed | AddedToPage | Replied | Dropped | UnknownSender | NoAccess | AddressTurnedOff
Queued --attempt error (attempts < 3)--> Queued        # BaseTask retries with backoff
Queued --attempt error (attempts = 3)--> Failed        # onFailed; no confirmation sent
(webhook accepted, same dedupeKey exists) --> Duplicate  # terminal at insert time
```

**Indexes**: unique partial on `dedupeKey` where not null; `(teamId, createdAt DESC)` for the delivery log; `(createdAt)` for the 30-day cleanup; `(documentId)`; `(collectionId, createdAt DESC)` for the collection's log.

## 3. Attachment (changed)

**Table**: `attachments` | **Model**: `server/models/Attachment.ts`

| Field | Type | Notes |
|---|---|---|
| `sourceInboundMessageId` | UUID, nullable | FK to `inbound_messages`, `ON DELETE SET NULL`. Set for email-origin attachments and copied images (R6). Indexed. |

When set, `attachments.redirect` checks `can(user, "read", document)` for `documentId` before redirecting (R6). Email-origin attachments use `acl: "private"`.

## 4. Document (changed, no schema change)

**Table**: `documents` | **Model**: `server/models/Document.ts`

`sourceMetadata` (existing JSONB) gains an optional key:

```text
sourceMetadata.email?: {
  senderId: string;      // matched user id
  senderName: string;    // display name at filing time, for the header
  messageId: string;     // inbound_messages.id of the most recent filing or append
  at: string;            // ISO timestamp
}
```

Used for the "Sent by <sender> via email" header (FR-022, research R14). It does not affect `publishedWhere` or the import header logic, which read other keys.

## 5. Reply address (not stored)

Derived per comment thread (research R9):

```text
local part = hex(commentId without dashes) || hex(HMAC-SHA256(key(SECRET_KEY, "inbound-email-reply"), teamId || commentId)[0..16])
address    = <local part>@<INBOUND_EMAIL_DOMAIN>
```

`commentId` is the root comment of the thread. The same address is used for every recipient (FR-026). The local part has no hyphen, so it cannot match a collection address.

## 6. TeamPreference (changed)

`shared/types/team.ts` gains `InboundEmail = "inboundEmail"`. `shared/constants.ts` `TeamPreferenceDefaults` sets it to `true` (FR-035). Team preferences are JSON, so no migration is needed.

## Relationships

```text
Team 1─┬─* CollectionEmailAddress *─1 Collection
       │          │ owner (ownerId)
       │          └─* InboundMessage (collectionEmailAddressId, nullable)
       ├─* InboundMessage *─0..1 Document (documentId)
       │                  *─0..1 Comment  (commentId)
       │                  *─0..1 User     (senderUserId, actingUserId)
       └─* User

Document 1─* Attachment *─0..1 InboundMessage (sourceInboundMessageId)
InboundMessage 0..1─1 private object (originalKey)
```

## Migrations

Created with `yarn sequelize migration:create --name=<name>` and applied with `yarn db:migrate`.

1. `create-collection-email-addresses`: table, unique indexes on `collectionId` and `token`, index on `teamId`.
2. `create-inbound-messages`: table, enums, partial unique index on `dedupeKey`, indexes listed above.
3. `add-source-inbound-message-to-attachments`: nullable column and index. Quick on large tables because the column is nullable with no default.
4. `add-lower-email-index-to-users`: partial functional index `lower(email)` where `deletedAt` is null. If built with `CONCURRENTLY`, serialise it with `LockHelper.tryAcquire` in short transactions, as AGENTS.md requires.
