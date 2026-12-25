# Data Model: Email to Outline

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Two new tables, one new attachment preset, one team flag, one team preference, and one new event `source` value. No change to the `documents` table.

## Entities

### CollectionEmailAddress (new table `collection_email_addresses`)

The active inbound address for one collection. Model: `server/models/CollectionEmailAddress.ts`, extends the paranoid base so `deletedAt` is the soft-delete marker.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `collectionId` | UUID | no | FK to `collections.id`, cascade delete. |
| `teamId` | UUID | no | FK to `teams.id`. Copied from the collection, used to scope lookups. |
| `token` | VARCHAR(10) | no | Random `[a-z0-9]{10}`, generated with `crypto.randomInt`. |
| `createdById` | UUID | no | FK to `users.id`. The manager who turned email on; the address owner (FR-018). |
| `lastReceivedAt` | TIMESTAMP | yes | Updated when a message is accepted for this address. |
| `createdAt`, `updatedAt`, `deletedAt` | TIMESTAMP | | Standard paranoid columns. |

**Indexes and constraints**

- Unique `token` (global, so routing by token alone is unambiguous).
- Partial unique on `collectionId` where `deletedAt IS NULL` (one active address per collection, FR-001).
- Index on `(teamId)`.

**Validation rules**

- Token must match `^[a-z0-9]{10}$`.
- A collection's address can be created only when the collection exists and the team gate is open (research: Feature gating).

**State transitions**

```text
(none) --turn on--> active --regenerate--> deleted (old) + active (new)
active --turn off--> deleted
deleted --turn on--> active (new row, new token)
```

Each transition runs in one transaction. Routing matches only rows with `deletedAt IS NULL`.

### InboundMessage (new table `inbound_messages`)

One delivery record per message per address. Model: `server/models/InboundMessage.ts`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `teamId` | UUID | no | FK to `teams.id`. |
| `collectionId` | UUID | yes | FK to `collections.id`, set null on delete. Null when the address was not found. |
| `collectionEmailAddressId` | UUID | yes | FK to `collection_email_addresses.id`, set null on delete. |
| `recipient` | VARCHAR(320) | no | The full inbound address that matched (lowercase). |
| `pageLocator` | VARCHAR(255) | yes | The `+<page>` part as received, if any. |
| `provider` | VARCHAR(16) | no | `ses` or `mailgun`. |
| `providerMessageId` | VARCHAR(255) | yes | Provider's identifier, kept for support. |
| `dedupeKey` | VARCHAR(64) | no | SHA-256 hex of the raw MIME bytes plus `|` plus `recipient`. |
| `senderAddress` | VARCHAR(320) | yes | `From` address as received, lowercase. |
| `senderUserId` | UUID | yes | FK to `users.id`, set when matched to an active user of the team. |
| `subject` | VARCHAR(1024) | yes | As received. |
| `messageIdHeader` | VARCHAR(998) | yes | RFC 5322 `Message-ID`, for support and threading. |
| `outcome` | ENUM | no | `filed`, `added_to_page`, `replied`, `unknown_sender`, `no_access`, `address_turned_off`, `failed`. |
| `failureReason` | VARCHAR(1024) | yes | Human-readable reason for `failed` and for skipped attachments. |
| `spfResult`, `dkimResult`, `dmarcResult` | VARCHAR(16) | yes | `pass`, `fail`, `none`, `unknown`. |
| `documentId` | UUID | yes | FK to `documents.id`, set null on permanent delete. The page created or appended. |
| `commentId` | UUID | yes | FK to `comments.id`, set null on delete. The comment created by a reply. |
| `originalAttachmentId` | UUID | yes | FK to `attachments.id`, set null on delete. The stored raw MIME. |
| `createdAt`, `updatedAt` | TIMESTAMP | no | |

**Indexes and constraints**

- Unique `(recipient, dedupeKey)` (FR-031: at most one page or comment per address per message).
- `(collectionId, createdAt)` for the delivery log query (FR-028).
- `(documentId)` for the page header lookup and the "View original message" list.
- `(createdAt)` for the 30-day cleanup task.

**Validation rules**

- `outcome = filed | added_to_page` requires `documentId`.
- `outcome = replied` requires `commentId`.
- `outcome = failed` requires `failureReason`.
- `outcome` in `unknown_sender | no_access | address_turned_off` never has `documentId` or `commentId`.
- Stored `subject` and `failureReason` are truncated to the column width, not rejected.

**Retention**: Rows older than 30 days are deleted by a cron task (FR-028 visibility rule: "no longer shown"). The stored original attachment is deleted with its page, not by this task, so a page's original is never lost while the page exists.

### Email attribution on a page (derived, not stored)

For a document, the attribution is the newest `InboundMessage` with `documentId` equal to the document and `outcome` in `filed | added_to_page`, read by the presenter. It supplies the "Sent by <sender> via email" header, and the "View original message" entries are every such row that has `originalAttachmentId`.

## Attachment preset (existing enum, new value)

`AttachmentPreset.EmailOriginal` (in `shared/types`). Stored with private ACL through `AttachmentHelper.presetToAcl`, so it is never public. Access is only through the authorized `inboundMessages.original` route (see contracts).

## Team flag and team preference

- `TeamFlag.EmailToOutline = "emailToOutline"` (cloud rollout gate, set by Outline staff, not visible to admins).
- `TeamPreference.EmailToOutline = "emailToOutline"` (workspace setting, default `true`, toggled under Settings → Features, FR-038).

## Event data

Events for email-created pages, appends and comments carry `data: { source: "email", inboundMessageId }`. Address changes carry `data: { source: "collection" }` only when they originate from email settings (no new event names beyond existing `collections.update`-style events).

## Relationships

```text
Collection 1 --- 0..1 CollectionEmailAddress (active) --- * CollectionEmailAddress (deleted, history)
CollectionEmailAddress 1 --- * InboundMessage
Collection 1 --- * InboundMessage
Document 1 --- * InboundMessage (documentId)
Comment 1 --- * InboundMessage (commentId)
InboundMessage 0..1 --- 1 Attachment (originalAttachmentId)
```

## Migration plan

One Sequelize CLI migration created with `yarn sequelize migration:create --name=add-email-to-outline` creates both tables, the enum type, the partial unique index, and the `inbound_messages` indexes. Run with `yarn db:migrate`. Down migration drops the two tables and the enum. No backfill is needed because the feature is new. Index creation is not concurrent (new empty tables), so no `CREATE INDEX CONCURRENTLY` lock serialization is needed.
