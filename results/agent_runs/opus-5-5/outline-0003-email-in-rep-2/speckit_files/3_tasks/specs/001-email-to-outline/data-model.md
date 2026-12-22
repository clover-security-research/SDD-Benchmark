# Data Model: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL tables created with Sequelize migrations under `server/migrations/` (`yarn sequelize migration:create --name=...`). Models live in `server/models/` and are exported from `server/models/index.ts`. Column names follow the existing camelCase convention (`teamId`, `createdAt`).

---

## 1. CollectionEmailAddress (`collection_email_addresses`)

The address that routes mail into one collection (spec entity "Collection email address").

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams.id`, on delete cascade |
| `collectionId` | UUID | no | FK `collections.id`, on delete cascade |
| `localPart` | VARCHAR(64) | no | Lowercase `<slugPart>-<token>`; unique |
| `token` | VARCHAR(10) | no | `[a-z0-9]{10}`, CSPRNG; unique |
| `ownerId` | UUID | no | FK `users.id`. The manager who turned email on or last regenerated (acting user for viewer mail, FR-020) |
| `lastReceivedAt` | TIMESTAMPTZ | yes | Updated on each accepted message |
| `retiredAt` | TIMESTAMPTZ | yes | Set on regenerate / turn off. `NULL` = active |
| `retiredById` | UUID | yes | FK `users.id` |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**: unique (`localPart`); unique (`token`); partial unique (`collectionId`) `WHERE "retiredAt" IS NULL` (at most one active address per collection); (`teamId`).

**Validation**: `localPart` ≤ 64 chars and matches `^[a-z0-9]+(-[a-z0-9]+)*-[a-z0-9]{10}$`; `slugPart` ≤ 53 chars, fallback `"collection"` (research R12).

**Relationships**: belongs to `Team`, `Collection`, `User` (owner, retiredBy); has many `InboundMessage`.

**Derived values**: `address` = `${localPart}@${env.INBOUND_EMAIL_DOMAIN}`; `isActive` = `retiredAt === null` AND collection is active (not deleted / archived) AND `InboundEmailHelper.isEnabled(team)`.

**State transitions**

```text
(none) --turn on--> active --regenerate--> retired  (+ new active row, ownerId = regenerating user)
                    active --turn off-----> retired
collection deleted/archived --> address treated as inactive ("Address turned off") without row change
```

Each transition writes an `Event` (FR-006): `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled`, with `collectionId`, `actorId`, and `data: { addressId }` only; the address itself is not copied into event data.

---

## 2. InboundMessage (`inbound_messages`)

One received message for one recipient address (spec entities "Inbound message" and "Sender confirmation"). Kept 30 days (FR-042).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams.id`, cascade. Recipients that resolve to no team are not stored (log line only) |
| `provider` | VARCHAR(16) | no | `ses` \| `mailgun` |
| `providerDeliveryId` | VARCHAR(255) | no | SES `mail.messageId`; Mailgun storage key / token-derived id |
| `recipient` | VARCHAR(320) | no | Recipient address as delivered, lowercased domain |
| `kind` | VARCHAR(16) | no | `collection` \| `reply` |
| `collectionEmailAddressId` | UUID | yes | FK `collection_email_addresses.id`, cascade. Set for `kind = collection` |
| `requestedTarget` | VARCHAR(255) | yes | Sub-address after `+` for collection mail (as sent) |
| `commentThreadId` | UUID | yes | FK `comments.id`, on delete set null. Set for `kind = reply` |
| `sourceLocation` | JSONB | no | Where to read the raw message: `{ type: "inline", key }` \| `{ type: "s3", bucket, key }` \| `{ type: "mailgun", url }` |
| `rawMessageKey` | VARCHAR(4096) | yes | Private Outline storage key of the durable raw copy (research R8) |
| `messageId` | TEXT | yes | `Message-ID` header (≤ 998 chars) or derived `<deliveryId@provider.inbound>` |
| `fromAddress` | VARCHAR(320) | yes | Parsed `From` address (lowercased) |
| `fromName` | VARCHAR(255) | yes | Display name from `From` |
| `subject` | VARCHAR(1000) | yes | Truncated subject |
| `receivedAt` | TIMESTAMPTZ | no | Provider timestamp |
| `spfVerdict` | VARCHAR(32) | yes | Normalised lowercase verdict (`pass`, `fail`, `softfail`, `neutral`, `none`, `temperror`, `permerror`, `gray`, `unknown`) |
| `dkimVerdict` | VARCHAR(32) | yes | As above |
| `dmarcVerdict` | VARCHAR(32) | yes | As above |
| `authenticated` | BOOLEAN | yes | Result of the alignment rule (research R10) |
| `status` | VARCHAR(32) | no | See state machine; default `received` |
| `reason` | VARCHAR(48) | yes | See reason codes |
| `senderId` | UUID | yes | FK `users.id`, set null. Matched sender (FR-018) |
| `actorId` | UUID | yes | FK `users.id`, set null. Acting user (sender or address owner) |
| `documentId` | UUID | yes | FK `documents.id`, set null. Created or appended page |
| `commentId` | UUID | yes | FK `comments.id`, set null. Created reply |
| `skippedAttachments` | JSONB | yes | `[{ name, size, reason: "too_large" }]` for the confirmation email |
| `dedupeKey` | CHAR(64) | yes | sha256 (research R18) |
| `confirmationTokenHash` | CHAR(64) | yes | sha256 of the single-use token; cleared when consumed |
| `confirmationExpiresAt` | TIMESTAMPTZ | yes | `createdAt + 7 days` when held |
| `confirmedAt` | TIMESTAMPTZ | yes | |
| `processedAt` | TIMESTAMPTZ | yes | |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**: unique (`provider`, `providerDeliveryId`, `recipient`); partial unique (`dedupeKey`) `WHERE "dedupeKey" IS NOT NULL`; (`collectionEmailAddressId`, `createdAt` DESC); (`createdAt`) for cleanup; partial (`senderId`, `status`) `WHERE status = 'awaiting_confirmation'` (outstanding confirmation cap) ; partial (`confirmationExpiresAt`) `WHERE status = 'awaiting_confirmation'`.

**Validation rules**

- `kind = collection` ⇒ `collectionEmailAddressId` not null; `kind = reply` ⇒ `commentThreadId` may be null only when the thread was deleted (reason `thread_not_found`).
- `status = awaiting_confirmation` ⇒ `senderId`, `confirmationTokenHash`, `confirmationExpiresAt` not null.
- `status ∈ {filed, appended}` ⇒ `documentId` not null; `status = replied` ⇒ `commentId` not null.

**Status state machine**

```text
received ──verify sender/access──┬─> dropped (reason)                        [terminal]
                                 ├─> awaiting_confirmation ──confirm──> received (confirmedAt set) ──> …
                                 │                         └─7 days──> dropped (not_confirmed)  [terminal]
                                 ├─> filed      (new page)                    [terminal]
                                 ├─> appended   (existing page)               [terminal]
                                 ├─> replied    (comment reply)               [terminal]
                                 └─> failed     (reason; after 4 attempts or limit exceeded) [terminal]
```

Terminal rows are never re-processed; a processing task that loads a terminal row returns immediately (idempotent).

**Reason codes → delivery log outcome (FR-041)**

| status | reason | Outcome shown |
|---|---|---|
| `filed` | – / `target_unavailable` (shown as Filed, research R13) | Filed |
| `appended` | – | Added to page |
| `replied` | – | (not shown in collection log) |
| `dropped` | `unknown_sender` | Unknown sender |
| `dropped` | `no_access` | No access |
| `dropped` | `address_turned_off`, `feature_disabled` | Address turned off |
| `awaiting_confirmation` | – | Awaiting sender confirmation |
| `dropped` | `not_confirmed`, `confirmation_limit`, `auto_generated`, `duplicate`, `empty_reply`, `thread_not_found` | Dropped (with reason text) |
| `failed` | `owner_no_access`, `too_large`, `too_many_attachments`, `processing_error` | Failed |

`target_unavailable` is internal only and is **never** presented (the log shows "Filed" so that managers of the address collection learn nothing about the target page; FR-017).

---

## 3. DocumentEmailSource (`document_email_sources`)

Provenance of email content on a page (spec entity "Email source information on a page"). Follows the page lifecycle (FR-042).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams.id`, cascade |
| `documentId` | UUID | no | FK `documents.id`, on delete cascade |
| `kind` | VARCHAR(16) | no | `created` \| `appended` |
| `senderId` | UUID | yes | FK `users.id`, set null. The matched sender (not the acting owner) |
| `attachmentId` | UUID | yes | FK `attachments.id`, set null. The private `message/rfc822` original |
| `messageId` | TEXT | yes | Message identifier (FR-014) |
| `subject` | VARCHAR(1000) | yes | For the "View original message" list |
| `receivedAt` | TIMESTAMPTZ | no | |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**: (`documentId`, `createdAt`).

**Relationships**: belongs to `Document`, `User` (sender), `Attachment`.

---

## 4. Attachment (existing, `attachments`) — usage changes only

- Images, file attachments and the original message are created with `documentId` = the page, `acl: "private"`, `AttachmentPreset.DocumentAttachment` rules (size limit per workspace), `userId` = acting user.
- Original message: `contentType = "message/rfc822"`, name `original.eml`. Access rule (FR-013): `attachments.redirect` and `files.get` require `can(user, "read", attachment.document)` for this content type when `documentId` is set; downloads always use `Content-Disposition: attachment`.
- Deterministic IDs: `uuidv5(inboundMessageId + ":" + partIndex)`; original: `uuidv5(inboundMessageId + ":original")`.

## 5. Document (existing) — usage changes only

- Created pages: deterministic `id = uuidv5(inboundMessageId)`, `collectionId` = address collection, `parentDocumentId = null`, `publish: true`, `createdById = actorId`, `title` = subject or `"Untitled email from <sender name>"` (FR-008).
- No new columns. Presenter is unchanged; email provenance is fetched separately (contracts: `documents.email_sources`).

## 6. Comment (existing) — usage changes only

- Email replies: `parentCommentId = threadId`, `createdById = senderId`, `data` from `commentParser`. Resolved thread reopened only per research R16.

## 7. Team (existing) — preferences and flags

| Item | Type | Default | Notes |
|---|---|---|---|
| `TeamPreference.EmailIn` (`"emailIn"`) | boolean | `true` | Admin switch (FR-043); added to `TeamPreferenceDefaults` in `shared/constants.ts` and `TeamPreferences` type in `shared/types/team.ts` |
| `TeamFlag.EmailIn` (`"emailIn"`) | number flag | 0 | Cloud rollout gate (FR-044); ignored when self-hosted |

## 8. ThreadReplyToken (derived, not stored)

`token = base32lower(uuidBytes(threadId)) [26] + base32lower(HMAC-SHA256(k, "thread:" + threadId))[0..16]`, `k = HMAC-SHA256(SECRET_KEY, "outline-inbound-email-thread-token")`. Same for every recipient (FR-027). See [contracts/email-addresses.md](./contracts/email-addresses.md).

## 9. Event names (existing `events` table)

| Name | Actor | Model | `data` |
|---|---|---|---|
| `collections.email_enabled` | manager/admin | collection | `{ addressId }` |
| `collections.email_regenerated` | manager/admin | collection | `{ addressId, previousAddressId }` |
| `collections.email_disabled` | manager/admin | collection | `{ addressId }` |
| `documents.create` / `documents.publish` | acting user | document | existing payload + `{ source: "email", senderId, inboundMessageId }` (FR-045) |
| `documents.update` (append) | sender | document | existing payload + `{ source: "email", inboundMessageId }` |
| `comments.create` | sender | comment | existing payload + `{ source: "email" }` |

New names are added to the `CollectionEvent` union in `server/types.ts` and ignored by processors that switch on event name unless explicitly handled.
