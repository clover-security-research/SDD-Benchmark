# Data Model: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

The feature needs three new tables, created with Sequelize migrations under `server/migrations/` (`yarn sequelize migration:create`), and their models in `server/models/`. Changes to existing types need no migration.

---

## 1. `CollectionEmailAddress` (table `collection_email_addresses`)

This is the inbound address of one collection (spec: *Collection email address*). Each regeneration creates a new row and retires the previous one.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key |
| `teamId` | UUID → `teams.id` | no | `ON DELETE CASCADE` |
| `collectionId` | UUID → `collections.id` | no | `ON DELETE CASCADE` |
| `slug` | varchar(40) | no | Decorative local-part prefix, captured when the address is created (R6) |
| `token` | char(10) | no | `[a-z0-9]{10}` from a CSPRNG. **Unique across all rows**, including retired ones |
| `ownerId` | UUID → `users.id` | no | The manager who turned the address on or last regenerated it. `ON DELETE CASCADE` is not used: rows are kept and the owner is checked at use time (FR-014) |
| `createdById` | UUID → `users.id` | no | Same as `ownerId` when the row is created. Kept for the audit trail |
| `lastReceivedAt` | timestamptz | yes | Updated, throttled to at most once per minute, when a message is accepted for this address |
| `retiredAt` | timestamptz | yes | Set when the address is regenerated or turned off. `NULL` means active |
| `createdAt`, `updatedAt` | timestamptz | no | |

**Indexes**

- `UNIQUE (token)`: used for lookup (R6).
- `UNIQUE (collectionId) WHERE "retiredAt" IS NULL`: at most one active address per collection (FR-002).
- `(teamId)`: for team deletion cleanup.

**Derived**

- `localPart = ${slug}-${token}`
- `address = ${localPart}@${INBOUND_EMAIL_DOMAIN}`
- `isActive = retiredAt === null`

**Validation**

- The collection must be non-personal, active (not archived or deleted) and in the same team as the actor.
- `token` matches `^[a-z0-9]{10}$`.
- `slug` matches `^[a-z0-9]+(-[a-z0-9]+)*$` and is at most 40 characters.

**State transitions**

```text
(none) ──turn on──▶ active ──regenerate──▶ retired   (+ a new active row)
                       │
                       └────turn off─────▶ retired
```

Each transition runs in one transaction with `createWithCtx`/`saveWithCtx`, which emits workspace events (FR-032):

- `collection_email_addresses.create` (turn on)
- `collection_email_addresses.regenerate` (via `context.event.name`, on the new row)
- `collection_email_addresses.delete` (turn off; the row is retired, not destroyed)

The previous active row is locked with `LOCK.NO_KEY_UPDATE` and `lock.of` set to the model before it is retired.

**Relationships**: belongs to `Team`, `Collection` and `User` (owner). Has many `InboundMessage`.

---

## 2. `InboundMessage` (table `inbound_messages`)

This is one received message for one recipient address (spec: *Inbound message*). These rows form the delivery log and are hard-deleted after 30 days.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key |
| `teamId` | UUID → `teams.id` | no | `ON DELETE CASCADE` |
| `kind` | enum `collection` \| `reply` | no | Address type |
| `collectionEmailAddressId` | UUID → `collection_email_addresses.id` | yes | Set for `kind = collection` (current or retired address). `ON DELETE CASCADE` |
| `commentId` | UUID → `comments.id` | yes | Thread root for `kind = reply`. `ON DELETE SET NULL` |
| `provider` | enum `ses` \| `mailgun` | no | |
| `providerMessageId` | varchar(255) | no | SES `mail.messageId` or Mailgun storage key |
| `messageIdHeader` | varchar(998) | yes | RFC 5322 `Message-ID`, trimmed |
| `dedupeKey` | char(64) | no | `sha256(lower(recipient) ‖ "\n" ‖ (Message-ID ‖ providerMessageId))` (R12) |
| `recipient` | varchar(320) | no | Lowercased full recipient address, including `+<page>` |
| `targetPage` | varchar(255) | yes | The `+<page>` part, as received |
| `fromAddress` | varchar(320) | no | Lowercased `From` address. Stored for the log |
| `fromName` | varchar(255) | yes | Display name from `From` |
| `subject` | varchar(998) | yes | Truncated |
| `authResults` | JSONB | no | `{ spf, dkim, dmarc, dkimDomains: string[], verified: boolean }` (R5) |
| `status` | enum `received` \| `filed` \| `appended` \| `replied` \| `dropped` \| `failed` | no | Default `received` |
| `reason` | enum (see below) | yes | Set for `dropped` and `failed` |
| `senderId` | UUID → `users.id` | yes | Matched user (FR-011). `ON DELETE SET NULL` |
| `actorId` | UUID → `users.id` | yes | User the action ran as: the sender, or the owner per FR-014. `ON DELETE SET NULL` |
| `documentId` | UUID → `documents.id` | yes | Resulting or target page. Pre-generated at claim time for new pages (R12). `ON DELETE SET NULL` |
| `resultCommentId` | UUID → `comments.id` | yes | Posted reply. `ON DELETE SET NULL` |
| `skippedAttachments` | JSONB | yes | `[{ name, size }]` for FR-006 notes and the confirmation |
| `receivedAt` | timestamptz | no | Provider timestamp |
| `createdAt`, `updatedAt` | timestamptz | no | |

**Reason values**

| Reason | Meaning |
|---|---|
| `unknown_sender` | No active user matches, or the sender cannot read the collection |
| `address_inactive` | The address is retired, or the collection is archived or deleted |
| `feature_disabled` | The workspace preference or cloud flag is off |
| `auto_generated` | The message is an auto-reply, bounce or loop (FR-031) |
| `rate_limited` | A per-address or per-sender rate limit was hit |
| `too_large` | The message exceeds the overall size limit |
| `parse_error` | The message could not be parsed |
| `owner_unavailable` | The address owner is suspended, deleted or no longer allowed (FR-014) |
| `not_verified` | Reply only |
| `not_permitted` | Reply only |
| `empty_reply` | Reply only |
| `invalid_thread` | Reply only |
| `conversion_failed` | Conversion failed |
| `processing_error` | Retries were exhausted |

**Indexes**

- `UNIQUE (recipient, dedupeKey)`: idempotency (FR-027).
- `(collectionEmailAddressId, createdAt DESC)`: delivery log query.
- `(createdAt)`: 30-day cleanup.
- `(teamId)`

**State transitions**

```text
received ──▶ filed | appended | replied   (success; committed in the same transaction as the result)
received ──▶ dropped                      (permanent, no retry)
received ──▶ failed                       (permanent error, or retries exhausted in onFailed)
```

Terminal states are final. A worker that finds a terminal row skips it. The transition is a compare-and-set (`WHERE status = 'received'`) under `LOCK.NO_KEY_UPDATE`.

**Presentation (delivery log, FR-028)**

| Stored | Displayed outcome |
|---|---|
| `filed` | Filed |
| `appended` | Added to page |
| `dropped` + `unknown_sender` | Unknown sender |
| `dropped` + `address_inactive` or `feature_disabled` | Address turned off |
| Any other `dropped` or `failed` | Failed, with a reason label |

The page link appears only if the viewer can `read` that document. The `targetPage` value is **never** presented, so FR-016 reveals nothing about the target.

**Retention**: `CleanupInboundMessagesTask` deletes rows with `createdAt < now − 30 days`.

---

## 3. `DocumentEmailSource` (table `document_email_sources`)

This records the email source of a page or appended section (spec: *Email source details on a page*). It holds the private original message and outlives the 30-day log.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key |
| `teamId` | UUID → `teams.id` | no | `ON DELETE CASCADE` |
| `documentId` | UUID → `documents.id` | no | `ON DELETE CASCADE` (stored objects are deleted by `documentPermanentDeleter`) |
| `inboundMessageId` | UUID → `inbound_messages.id` | yes | `ON DELETE SET NULL`, because the log is purged after 30 days |
| `kind` | enum `created` \| `appended` | no | |
| `messageIdHeader` | varchar(998) | yes | |
| `senderEmail` | varchar(320) | no | |
| `senderName` | varchar(255) | yes | |
| `senderId` | UUID → `users.id` | yes | `ON DELETE SET NULL` |
| `verified` | boolean | no | FR-021 result. Drives the "(unverified)" label |
| `originalKey` | varchar(4096) | no | `FileStorage` key, always private ACL (R11) |
| `originalSize` | bigint | no | |
| `createdAt`, `updatedAt` | timestamptz | no | |

**Indexes**: `(documentId)` and `(teamId)`.

**Access**: There is no presenter for list reads. Only `documentEmailSources.original` exposes it, and that requires `read` on `documentId` (FR-009).

---

## 4. Changes to existing types and models (no migration)

| Location | Change |
|---|---|
| `shared/types/auth.ts` `AuthenticationType` | Add `EMAIL = "email"`. `events.authType` is `varchar` in the database, so the change is safe (R16) |
| `shared/types/attachments.ts` `SourceMetadata` | Add `emailSourceId?: string` and `emailVerified?: boolean`. `createdByName` carries the sender's display name |
| `shared/types/team.ts` `TeamPreference` + defaults | Add `InboundEmail = "inboundEmail"` (boolean, default `true`) |
| `server/models/Team.ts` `TeamFlag` | Add `InboundEmail = "inboundEmail"` (cloud gating, R17) |
| `server/commands/attachmentCreator.ts` | Optional `documentId` prop, persisted on the `Attachment` |
| `server/presenters/document.ts` | Pass `sourceMetadata.emailSourceId`, `emailVerified` and `createdByName` through to the client |
| `server/policies/collection.ts` | New abilities: `readEmailAddress` (= `read` ∧ ¬personal) and `manageEmail` (= `update` ∧ ¬personal) |
| `server/commands/documentPermanentDeleter.ts`, `teamPermanentDeleter.ts` | Delete `DocumentEmailSource` objects from `FileStorage` |

---

## 5. Non-persisted value objects

- **ThreadReplyToken** (R7): `base32(threadId bytes) ‖ base32(HMAC-SHA256(K, "comment-thread:v1:" ‖ threadId)[0..15])`. Encoding is deterministic. Parsing checks the length, alphabet, UUID decode and constant-time MAC equality, and returns `threadId | null`.
- **ParsedRecipient**:
  - `{ kind: "collection", token, targetPage? }` from `<slug>-<token>[+<page>]`.
  - `{ kind: "reply", threadToken }` from `reply+<threadToken>`.
  - `null` otherwise.

  Only the domain `INBOUND_EMAIL_DOMAIN` is accepted, compared case-insensitively.
- **MailAuthResults** (R5): normalized SPF, DKIM and DMARC results, the DKIM `d=` domains, and the derived `verified`.
- **ProcessInboundEmailTask input** (persisted in Bull, so it must stay backward compatible per AGENTS.md):
  - `{ provider: "ses", notification: SnsMessageJson, providerRequestId }`
  - `{ provider: "mailgun", messageUrl: string, providerRequestId, notifiedRecipient?: string }`

  Any change to these fields must keep readers compatible with jobs already queued.

---

## 6. Entity relationships

```text
Team 1─* Collection 1─* CollectionEmailAddress (≤1 active) 1─* InboundMessage *─1 Document?
                                                                      │
Comment (thread root) 1─* InboundMessage(kind=reply) ─────────────────┘ resultCommentId → Comment
Document 1─* DocumentEmailSource *─0..1 InboundMessage
Document.sourceMetadata.emailSourceId ─▶ DocumentEmailSource (created)
```
