# Data Model: Email to Outline

Decisions behind these tables are in [research.md](./research.md). Names follow existing models. All ids are UUIDs, and tables have `createdAt`/`updatedAt` unless stated.

## Overview

```text
Collection 1──* CollectionEmailAddress 1──* InboundMessage *──1 InboundDelivery
Document   1──* DocumentEmailOrigin (one per created page or added section)
Document   *──* Attachment (restricted only, through AttachmentGrant)
```

## New tables

### `collection_email_addresses` (model `CollectionEmailAddress`, events `email_addresses.*`)

| Field | Type | Notes |
|---|---|---|
| `teamId` | FK teams | required |
| `collectionId` | FK collections, cascade | required |
| `localPart` | string(64) | lower case, **unique for ever**, never reused |
| `createdById` | FK users | audit only, never used for permission or display to senders |
| `lastReceivedAt` | date, null | |
| `disabledAt` | date, null | set on regenerate or turn off |

- Partial unique index on `collectionId` where `disabledAt IS NULL`: at most one active address.
- Rows are not deleted on regenerate or turn off. Mail to an old address must appear in the log as Address turned off.
- `localPart` is excluded from change sets, so it does not appear in audit events.
- Not allowed for personal collections. Not copied when a collection is duplicated.

### `inbound_deliveries` (model `InboundDelivery`)

One authenticated provider notification. Internal only.

| Field | Type | Notes |
|---|---|---|
| `provider` | `ses` \| `mailgun` | |
| `receiptId` | string | SNS `MessageId` or Mailgun `token`; unique with `provider` |
| `payloadHash` | string(64) | detects reuse with other content |
| `providerMessageId` | string, null | for tracing |
| `envelope` | JSONB | recipients, envelope sender, reported checks, source location. No message body |
| `rawKey` | string, null | temporary storage key; null once content is discarded |
| `status` | `receiving` \| `queued` \| `split` \| `failed` | |
| `receivedAt` | date | |

### `inbound_messages` (model `InboundMessage`)

One message for one destination. Kept 30 days.

| Field | Type | Notes |
|---|---|---|
| `deliveryId` | FK inbound_deliveries, cascade | |
| `teamId` | FK teams | owner of the address or thread |
| `kind` | `collection` \| `reply` | |
| `emailAddressId` | FK collection_email_addresses, null | |
| `collectionId` | FK collections, null | null for replies, which keeps them out of collection logs |
| `commentId` | uuid, null | thread root, for replies |
| `targetSuffix` | string, null | text after `+`, as received |
| `dedupeKey` | string | **unique**; see research R16 |
| `messageId` | string, null | `Message-ID`, for tracing |
| `fromEmail` | string | |
| `subject` | string(255) | |
| `spf`, `dkim`, `dmarc` | string, null | as reported by the provider |
| `verified` | boolean | result of `evaluateSender` |
| `userId` | FK users, null | matched account |
| `status` | enum below | |
| `reason` | string, null | fixed code for metrics and support, never message content |
| `heldAt`, `confirmationRequestedAt`, `confirmedAt` | date, null | hold ends 7 days after `heldAt` |
| `documentId`, `createdCommentId` | uuid, null | result |
| `processedAt` | date, null | |

Indexes: unique `dedupeKey`; (`collectionId`, `createdAt`); partial (`userId`, `heldAt`) where status is `held`; partial (`status`, `updatedAt`) for pending rows; (`createdAt`) for cleanup.

Messages for an unknown address or invalid thread token create no row, only a metric.

### `document_email_origins` (model `DocumentEmailOrigin`)

Outlives the log.

| Field | Type | Notes |
|---|---|---|
| `teamId` | FK teams | |
| `documentId` | FK documents, cascade | |
| `userId` | FK users | the sender |
| `inboundMessageId` | uuid, null | no FK, because the log expires. Unique when set |
| `type` | `page` \| `section` | at most one `page` per document |
| `subject` | string(255) | |
| `sentAt` | date, null | from the message |
| `receivedAt` | date | |
| `rawKey` | string | storage key of this origin's own copy |
| `rawSize` | integer | |

Never included for public shares. Duplicated pages have no origin of their own.

### `attachment_grants` (model `AttachmentGrant`)

| Field | Type | Notes |
|---|---|---|
| `attachmentId` | FK attachments, cascade | primary key part |
| `documentId` | FK documents, cascade | primary key part, also indexed alone |

## Changed tables

| Table | Change |
|---|---|
| `attachments` | `restricted boolean NOT NULL DEFAULT false`. Can be set only on creation |
| `documents` | `allowEmailAdditions boolean NOT NULL DEFAULT false`; concurrent index on `lower("urlId")`. Not copied on duplicate |

`TeamPreference.EmailToOutline` (`"emailToOutline"`, default `true`) and `TeamFlag.InboundEmail` (`"inboundEmail"`) use existing JSON columns.

## Message states

```text
received ─┬─> filed | added | posted                     (verified and permitted)
          ├─> held ─┬─ confirm ─> received (confirmedAt set, treated as verified)
          │         └─ reject, or 7 days ─> not_confirmed
          ├─> unknown_sender | no_access | address_off | rejected | not_posted
          └─> failed                                     (after 4 attempts)
```

- `received` is the only status a worker acts on, under a row lock. All others except `held` are final.
- Every pass, including after confirmation, checks address, feature, account, access and target again.
- A held message is created only if the claimed sender could perform the action.

| Status | Shown in the log as |
|---|---|
| `received` | Not listed until decided |
| `filed` | Filed |
| `added` | Added to page |
| `held` | Waiting for confirmation |
| `not_confirmed` | Not confirmed |
| `unknown_sender` | Unknown sender |
| `no_access` | No access |
| `address_off` | Address turned off |
| `rejected` | Rejected |
| `failed` | Failed |
| `posted`, `not_posted` | Replies, never in a collection log |

## Permissions

| Ability (on) | Who |
|---|---|
| `readEmailAddress` (Collection) | `readDocument` or `update`; signed-in only; active and not personal |
| `manageEmailAddress` (Collection) | `update`; not personal |
| `createDocumentByEmail` (Collection) | `readDocument`; active; not personal. Used only by the filing command |
| `updateEmailAdditions` (Document) | `manageUsers`; active, published |
| `addByEmail` (Document) | `read`, active, published, and (`update` or `allowEmailAdditions`). Used only by the append command |

Abilities on `Collection` also require the feature to be available for the workspace.

## Retention

| Data | Deleted |
|---|---|
| `inbound_deliveries.rawKey` file | When no message of the delivery is `received`, `held` or `failed`; at the latest after 30 days |
| `inbound_messages`, `inbound_deliveries` | 30 days after receipt |
| Held content | On rejection or 7 days after `heldAt` |
| Origins and their files | When the page is permanently deleted |
| Restricted attachments | When their last granted page is permanently deleted |
| Files written by an attempt that finally failed | In `onFailed` |

## Migrations

1. Create the five tables, with indexes.
2. Add the two columns. Constant defaults do not rewrite the tables.
3. Create the `lower("urlId")` index with `CREATE INDEX CONCURRENTLY`, in its own migration.
