# Data Model: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-21

Two new tables, no new columns on existing tables. Existing JSON attributes and enums are extended. Migrations are generated with `yarn sequelize migration:create`.

## New: `CollectionEmailAddress` (`collection_email_addresses`)

Model: `server/models/CollectionEmailAddress.ts`. Client model: `app/models/CollectionEmailAddress.ts`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `teamId` | UUID, FK `teams`, cascade delete | Workspace the address belongs to. |
| `collectionId` | UUID, FK `collections`, cascade delete | |
| `localPart` | string(64), not null | `<slug>-<token>`, lowercase. Never contains `+`. |
| `createdById` | UUID, FK `users`, set null on delete | The address owner. View-only senders' mail is filed on this user's behalf. |
| `disabledAt` | timestamp, nullable | Set when turned off or regenerated. Null means active. |
| `disabledById` | UUID, FK `users`, nullable | |
| `disabledReason` | enum `turned_off` \| `regenerated`, nullable | |
| `lastReceivedAt` | timestamp, nullable | Updated when a message is accepted. |
| `createdAt`, `updatedAt` | timestamps | |

**Indexes**

- Unique on `localPart` across all rows. Retired local parts are kept, so an address is never reissued (FR-002).
- Unique on `collectionId` where `disabledAt IS NULL`. At most one active address per collection (FR-001).
- Index on `teamId`.

**Validation**

- `localPart` matches `^[a-z0-9]+(-[a-z0-9]+)*-[a-z0-9]{10}$`.
- The token is 10 characters from `[a-z0-9]`, generated with `crypto.randomInt`.

**State transitions**

```text
(none) --turn on--> active --turn off--> retired(turned_off)
                    active --regenerate--> retired(regenerated) + new active row
retired --turn on--> new active row with a new token (the retired row is unchanged)
```

Regenerating retires the old row and creates the new one in a single transaction, holding a row lock on the collection so that two concurrent requests cannot both create an active row.

**Derived state**: An address accepts mail only when it is active, its collection is not archived or deleted (FR-005), and the feature is enabled for the team.

**Rows are never hard-deleted** except by cascade when the collection or team is permanently deleted.

## New: `InboundMessage` (`inbound_messages`)

Model: `server/models/InboundMessage.ts`. Client model: `app/models/InboundMessage.ts` (log fields only).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | Also the queue job id and the storage key segment. |
| `teamId` | UUID, FK `teams`, cascade delete | |
| `provider` | enum `ses` \| `mailgun` | |
| `providerEventId` | string, not null | SNS `MessageId`, or the Mailgun `token`. |
| `providerRequestId` | string, nullable | For log correlation (FR-046). |
| `recipient` | string, not null | Full delivery recipient as reported by the provider, lowercase (FR-041). |
| `kind` | enum `collection` \| `reply` | |
| `collectionEmailAddressId` | UUID, FK, nullable, set null on delete | Set for `collection`. |
| `collectionId` | UUID, FK, nullable, cascade delete | Denormalised for the log query. |
| `commentId` | UUID, nullable | For `reply`: the thread's root comment. |
| `pageRef` | string, nullable | The `+<page>` value, if any. |
| `messageIdHeader` | string(998), nullable | `Message-ID` of the email. |
| `fromAddress` | string, nullable | Address from `From`, lowercase. |
| `envelopeSender` | string, nullable | As reported by the provider. |
| `subject` | string(255), nullable | Truncated. |
| `authResults` | JSONB | `{ spf, dkim, dmarc, dmarcPolicy }` exactly as the provider reported them (FR-008), plus `verifiedBy` (`dmarc` \| `spf` \| `dkim` \| null). |
| `source` | JSONB | Validated retrieval locator. SES: `{ bucket, key }`. Mailgun: `{ url }`. Never contains credentials. |
| `status` | enum `received` \| `processing` \| `done` | |
| `outcome` | enum, nullable | `filed`, `appended`, `replied`, `unknown_sender`, `unverified`, `address_off`, `failed`, `duplicate`. |
| `reason` | string, nullable | Machine-readable reason code for dropped or failed messages. Translated in the client. |
| `senderId` | UUID, FK `users`, nullable, set null on delete | The matched sender. |
| `actorId` | UUID, FK `users`, nullable, set null on delete | The user the action was performed as. |
| `documentId` | UUID, nullable, set null on delete | Resulting page. |
| `resultCommentId` | UUID, nullable | Resulting comment. |
| `originalAttachmentId` | UUID, nullable | The stored original message. |
| `skipped` | JSONB, nullable | Names of attachments and counts of images left out. |
| `attempts` | integer, default 0 | |
| `processedAt` | timestamp, nullable | |
| `createdAt`, `updatedAt` | timestamps | |

**Indexes**

- Unique on `(provider, providerEventId, recipient)`. Notification-level idempotency (FR-039, FR-043).
- `(collectionId, createdAt DESC)` for the delivery log.
- `(collectionEmailAddressId, messageIdHeader)` and `(commentId, messageIdHeader)` for message-level duplicate detection.
- `createdAt` for the retention task.

**Never stored**: message bodies, attachment content, provider credentials, reply tokens (FR-035, FR-046). `recipient` for `reply` rows is stored as `reply@<domain>` with the token removed.

**State transitions**

```text
received --task starts--> processing --success--> done(filed | appended | replied)
                          processing --drop-----> done(unknown_sender | unverified | address_off | failed | duplicate)
                          processing --error----> received (retry, up to 3 attempts) --exhausted--> done(failed)
```

A row in `done` is never changed again. Every transition happens in a transaction that first reloads the row with a `NO_KEY_UPDATE` lock.

**Retention**: `CleanupInboundMessagesTask` deletes rows where `createdAt` is older than 30 days. The stored original message belongs to the page, not to this row, and is unaffected.

**Displayed outcome**

| `outcome` | Shown in the log as |
|-----------|---------------------|
| `filed` | Filed |
| `appended` | Added to page |
| `unknown_sender` | Unknown sender |
| `unverified` | Sender not verified |
| `address_off` | Address turned off |
| `failed` | Failed (with reason) |
| `duplicate`, `replied` | Not shown |

## Changed: `Attachment`

No schema change.

- New `AttachmentPreset.Email` (`shared/types/attachments.ts`). ACL is always `private`. Maximum size is the workspace upload limit. No expiry.
- New `Buckets.emails`. Keys: `emails/<teamId>/<inboundMessageId>/<n>/<file name>`.
- New getter `isDocumentScoped`: true when the key is in `Buckets.emails`.
- Access rule: reading a document-scoped attachment requires a signed-in user who can `read` the attachment's document. No document means no access.
- `documentId` is always set for these attachments: the created page, or the page that was appended to.
- Deleted with the page by the existing `documentPermanentDeleter`.

## Changed: `SourceMetadata` (documents and revisions)

`shared/types/attachments.ts` gains an optional `email` object:

| Field | Type | Notes |
|-------|------|-------|
| `email.messageId` | string | `Message-ID` of the message (FR-020). |
| `email.senderId` | string (UUID) | The user the email came from. |
| `email.inboundMessageId` | string (UUID) | |
| `email.originalAttachmentId` | string (UUID) | For **View original message**. |
| `email.receivedAt` | ISO timestamp | |

- For a created page, `document.sourceMetadata.email` describes the creating message.
- For an append, the revision created by the append carries `sourceMetadata.email`. The document's own `sourceMetadata.email` is set only if the page was created by email, so **View original message** on an appended page lists originals from its revisions.
- The sender's name is resolved from `senderId` when presenting. The email address is not stored here.

## Changed: `Team`

- `TeamPreference.EmailToOutline = "emailToOutline"`, default `true` in `TeamPreferenceDefaults` (FR-044).
- `TeamFlag.EmailToOutline = "emailToOutline"`, used only when `INBOUND_EMAIL_REQUIRE_TEAM_FLAG` is true (FR-045).

## Changed: events

Added to the event union in `server/types.ts` and to `EventHelper.AUDIT_EVENTS`:

- `collectionEmailAddresses.create`
- `collectionEmailAddresses.regenerate`
- `collectionEmailAddresses.delete`

Each records `actorId`, `collectionId` and `modelId`. The local part is not written to event data.

Existing `documents.create`, `documents.publish`, `documents.update`, `comments.create` and `comments.unresolve` events are emitted by the existing code paths, with `data.source = "email"` and `data.sentById` added (FR-046).

## Unchanged: `Comment`

No stored data. The thread token is computed from the root comment id (see `contracts/email-addressing.md`).

## Instance configuration

Not stored in the database. See `contracts/configuration.md`.

## Relationships

```text
Team 1───* CollectionEmailAddress *───1 Collection
User 1───* CollectionEmailAddress            (createdById = address owner)
CollectionEmailAddress 1───* InboundMessage
InboundMessage *───0..1 User                 (senderId, actorId)
InboundMessage *───0..1 Document             (documentId)
InboundMessage *───0..1 Comment              (commentId = thread, resultCommentId = reply)
Document 1───* Attachment                    (preset Email: original, files, images)
```
