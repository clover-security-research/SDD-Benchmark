# Data Model: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-21 | **Research**: [research.md](./research.md)

Three new tables, one new column, and additions to existing JSON fields and enums. All new models live in `server/models/`, all schema changes in `server/migrations/` (generated with `yarn sequelize migration:create`).

## New: `CollectionEmailAddress` (`collection_email_addresses`)

The address of a collection, including retired ones so that local parts are never reissued.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `teamId` | UUID, FK `teams`, cascade delete | |
| `collectionId` | UUID, FK `collections`, cascade delete | |
| `localPart` | string(64), not null | `<slug>-<token>`, stored lowercase. |
| `createdById` | UUID, FK `users`, set null on delete | The user who turned the address on; pages from viewers are filed as this user. |
| `lastReceivedAt` | timestamp, null | Set when a message is accepted for the address. |
| `retiredAt` | timestamp, null | Set by regenerate, turn off. |
| `retiredById` | UUID, FK `users`, null | |
| `retiredReason` | enum `regenerated` \| `disabled`, null | |
| `createdAt`, `updatedAt` | timestamp | |

**Indexes**

- Unique on `localPart` (all rows, retired included).
- Unique on `collectionId` where `retiredAt IS NULL` (at most one active address).
- `teamId`.

**Validation**

- `localPart` matches `^[a-z0-9]+(-[a-z0-9]+)*-[a-z0-9]{10}$`, at most 41 characters, and is not `reply`.
- `retiredAt`, once set, is never cleared.

**State**

```text
(none) --enable--> active --regenerate--> retired(regenerated) + new active
                   active --disable-----> retired(disabled)
retired --enable--> a new row; the retired row is unchanged
```

An active address *accepts mail* only while its collection is not archived or deleted and the feature is available for the workspace; this is computed, not stored.

**Relationships**: belongs to `Team`, `Collection`, `User` (`createdBy`, `retiredBy`). `Collection` has many.

## New: `InboundEmail` (`inbound_emails`)

One row per accepted provider notification and delivery recipient. This is the delivery log; rows are deleted after 30 days.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | Also used in the confirmation link. |
| `teamId` | UUID, FK `teams`, cascade delete | Workspace of the address or thread. |
| `provider` | enum `ses` \| `mailgun` | |
| `providerEventId` | string, not null | SNS `MessageId` or Mailgun `token`. |
| `kind` | enum `collection` \| `reply` | |
| `recipient` | string, not null | Full delivery address, lowercased. |
| `collectionEmailAddressId` | UUID, FK, set null on delete | For `collection`. |
| `collectionId` | UUID, FK `collections`, cascade delete, null | For `collection`; scopes the log. |
| `commentId` | UUID, null | Root comment of the thread, for `reply`. No FK so a deleted thread does not remove the entry. |
| `messageIdHash` | string(64), null | SHA-256 of `Message-ID`, or of the raw message. Null until parsed. |
| `fromAddress` | string, null | As parsed, lowercased. |
| `subject` | string(255), null | Truncated. |
| `spf`, `dkim`, `dmarc` | string(32), null | Verdicts exactly as the provider reported them. |
| `verifiedBy` | enum `provider` \| `confirmation`, null | Evidence used under FR-006. |
| `senderId` | UUID, FK `users`, set null | Matched sender. |
| `actorId` | UUID, FK `users`, set null | User the content was filed as. |
| `status` | enum, not null | See states. |
| `reason` | string(64), null | Machine-readable reason for `dropped` and `failed`. |
| `documentId` | UUID, FK `documents`, set null | Resulting page. |
| `resultCommentId` | UUID, null | Resulting comment. |
| `storageKey` | string, null | Private key of the raw message while it is needed. |
| `fetchRef` | JSONB, null | Validated provider location (`{ type: "s3", bucket, key }` or `{ type: "mailgun", url }`) when the message must be fetched. |
| `size` | bigint, null | |
| `receivedAt` | timestamp, not null | |
| `processedAt` | timestamp, null | |
| `createdAt`, `updatedAt` | timestamp | |

**Indexes**

- Unique on `(provider, providerEventId, recipient)` (replay backstop).
- Unique on `(recipient, fromAddress, messageIdHash)` where `messageIdHash IS NOT NULL AND reason IS DISTINCT FROM 'duplicate'` (idempotency per message and address; rows recorded as duplicates are excluded so they can be logged).
- `(collectionId, receivedAt DESC)` for the log.
- `(status, receivedAt)` for expiry and cleanup.
- `(senderId, status)` for the confirmation page.

**States** (each accepted message ends in exactly one terminal state, FR-029)

```text
received ──> filed                (terminal; documentId set)
received ──> appended             (terminal; documentId set)
received ──> replied              (terminal; resultCommentId set)
received ──> awaiting_confirmation ──confirm──> received
                                   ──discard / 7 days──> dropped
received ──> dropped              (terminal; reason set)
received ──> failed               (terminal; reason set; after retries)
```

`reason` values: `address_disabled`, `workspace_disabled`, `unknown_sender`, `no_access`, `duplicate`, `spam`, `auto_generated`, `confirmation_rate_limited`, `confirmation_expired`, `discarded`, `rate_limited`, `empty_reply`, `thread_not_found`, `too_large`, `owner_cannot_file`, `fetch_failed`, `processing_error`.

Rules:

- Terminal states are never changed. The task reloads the row under `LOCK.NO_KEY_UPDATE` before writing an outcome.
- `storageKey` is cleared (and the file deleted) on `dropped` and `failed`; on `filed` and `appended` ownership of the file passes to a `DocumentEmail` row.
- Display names for the log: Filed, Added to page, Replied, Awaiting confirmation, Failed, and for `dropped` the reason ("Unknown sender", "Address turned off", …).

**Relationships**: belongs to `Team`, `Collection`, `CollectionEmailAddress`, `User` (`sender`, `actor`), `Document`.

## New: `DocumentEmail` (`document_emails`)

The original message kept with a page for as long as the page exists (FR-014, FR-016). One row per message that created or was appended to the page.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `teamId` | UUID, FK `teams`, cascade delete | |
| `documentId` | UUID, FK `documents`, cascade delete | |
| `kind` | enum `created` \| `appended` | |
| `messageId` | string(998), null | The `Message-ID` header. |
| `subject` | string(255), null | |
| `senderId` | UUID, FK `users`, set null | The real sender. |
| `actorId` | UUID, FK `users`, set null | The user it was filed as. |
| `storageKey` | string, not null | `inbound/<teamId>/<inboundEmailId>.eml`, ACL private. |
| `size` | bigint, not null | |
| `receivedAt` | timestamp, not null | |
| `createdAt`, `updatedAt` | timestamp | |

**Indexes**: `(documentId, receivedAt DESC)`.

**Rules**

- Never exposed through `Attachment`; read only through `documentEmails.raw` after a `read` check on the document.
- `documentPermanentDeleter` deletes the stored files of a document's rows before the rows are removed. Soft-deleting, archiving or restoring a page leaves them in place.
- "View original message" uses the most recent row.

## Changed: `Attachment` (`attachments`)

| Field | Type | Notes |
|-------|------|-------|
| `source` | string(32), null, new | `email` for attachments and images created by this feature; null for everything else. |

- Attachments with `source = "email"` always have `documentId` set and ACL `private`.
- Access rule: reading requires `read` on the attachment's document, in `attachments.redirect` and in the attachment `read` policy. No workspace-wide, owner or admin shortcut applies to them.
- No backfill; existing rows keep today's behaviour.

## Changed: `Document.sourceMetadata` and `Revision.sourceMetadata` (JSONB, `SourceMetadata` in `shared/types/attachments.ts`)

```ts
/** Set when the document was created from, or last added to by, an email. */
email?: {
  /** The DocumentEmail record of the most recent message. */
  id: string;
  /** The Message-ID header of that message. */
  messageId?: string;
  /** The user whose mailbox sent it. */
  senderId: string;
  /** The sender's name when it was filed. */
  senderName: string;
  /** When the message was received. */
  receivedAt: string;
};
```

- Written only by the server. Replaced as a whole object, never mutated in place.
- Presented by `server/presenters/document.ts` and `server/presenters/revision.ts`.
- Removed from the copy by `documentDuplicator`.
- Revisions created by an email context get `authType: "email"` (existing mechanism) plus the same `email` object.

## Changed: enums and preferences

| Where | Addition |
|-------|----------|
| `AuthenticationType` (`shared/types/auth.ts`) | `EMAIL = "email"`. Labels contexts, events and revisions; never accepted by the authentication middleware. |
| `TeamPreference` (`shared/types/team.ts`) | `EmailToOutline = "emailToOutline"`, boolean, default `true`. |
| `TeamFlag` (`server/models/Team.ts`) | `EmailToOutline = "emailToOutline"`, the cloud rollout flag. |
| Event names (`server/types.ts`) | `collections.email_enable`, `collections.email_regenerate`, `collections.email_disable`, each with `collectionId` and the acting user. |
| Team policy (`server/policies/team.ts`) | Ability `readInboundEmail`: feature configured, preference on, and rollout flag when cloud hosted. |

## Not stored

- **Thread tokens**: derived from the root comment id and `SECRET_KEY`; verified, never persisted.
- **Provider credentials and certificates**: environment variables and an in-memory certificate cache.
- **Replay claims and rate-limit counters**: Redis keys with expiry.

## Requirement coverage

| Entity | Requirements |
|--------|--------------|
| `CollectionEmailAddress` | FR-001 to FR-004, FR-010 |
| `InboundEmail` | FR-005 to FR-007, FR-028, FR-029, FR-034, FR-035 |
| `DocumentEmail` | FR-014, FR-016 |
| `Attachment.source` | FR-012, FR-013, FR-015 |
| `sourceMetadata.email`, `AuthenticationType.EMAIL` | FR-016, FR-038 |
| `TeamPreference` / `TeamFlag` | FR-037 |
