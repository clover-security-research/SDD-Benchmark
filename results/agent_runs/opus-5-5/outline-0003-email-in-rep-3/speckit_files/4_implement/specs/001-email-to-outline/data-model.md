# Data Model: Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Two new tables, one new attachment preset, two new team preferences, one new team flag, and an optional `email` block in existing `sourceMetadata` JSON. Migrations are created with `yarn sequelize migration:create`.

---

## 1. `CollectionEmailAddress` (table `collection_email_addresses`)

The inbound address of a collection. Regeneration disables the current row and inserts a new one, so old tokens remain resolvable and log "Address turned off".

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → `teams.id` | no | ON DELETE CASCADE |
| `collectionId` | UUID → `collections.id` | no | ON DELETE CASCADE |
| `createdById` | UUID → `users.id` | no | Address owner (FR-018). ON DELETE NO ACTION (users are soft-deleted) |
| `slug` | VARCHAR(40) | no | Slug part at creation time, display only |
| `token` | VARCHAR(10) | no | `[a-z0-9]{10}`, CSPRNG; UNIQUE across all rows |
| `lastReceivedAt` | TIMESTAMPTZ | yes | Updated when a message is filed/appended |
| `disabledAt` | TIMESTAMPTZ | yes | Set on regenerate or turn off |
| `disabledReason` | ENUM(`regenerated`,`turned_off`) | yes | Required when `disabledAt` is set |
| `createdAt` / `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**
- `UNIQUE (token)` — lookup by token (FR-006).
- `UNIQUE (collectionId) WHERE disabledAt IS NULL` — at most one active address (FR-002).
- `(teamId)`.

**Validation**
- `token` matches `/^[a-z0-9]{10}$/`.
- `slug` matches `/^[a-z0-9-]{1,40}$/` and is not `reply`.

**Virtuals / methods**
- `address` (getter): `` `${slug}-${token}@${env.INBOUND_EMAIL_DOMAIN}` ``.
- `isActive` (getter): `disabledAt === null`.
- `static findByLocalPart(localPart)`: strips `+suffix`, takes the last `-` segment as token, `findOne({ where: { token } })`.
- `disable(reason, { transaction })`.

**Relationships**: belongsTo `Team`, `Collection`, `User` (as `createdBy`); hasMany `InboundEmail`.

**State transitions**

```text
(none) --enable--> active --regenerate--> disabled(regenerated)  [+ new active row]
                   active --turn off----> disabled(turned_off)
collection archived/deleted  ⇒ treated as disabled at resolution time (no row change)
```

---

## 2. `InboundEmail` (table `inbound_emails`)

One received message per recipient address. Doubles as the delivery log and the idempotency record.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → `teams.id` | no | ON DELETE CASCADE |
| `kind` | ENUM(`collection`,`reply`) | no | |
| `collectionEmailAddressId` | UUID → `collection_email_addresses.id` | yes | Set for `collection` kind. ON DELETE CASCADE |
| `collectionId` | UUID → `collections.id` | yes | Denormalized for the log across regenerations. ON DELETE CASCADE |
| `commentThreadId` | UUID → `comments.id` | yes | Set for `reply` kind. ON DELETE SET NULL |
| `provider` | ENUM(`ses`,`mailgun`) | no | |
| `providerMessageId` | VARCHAR(255) | no | SES `mail.messageId` / Mailgun storage key |
| `messageId` | VARCHAR(998) | yes | RFC 5322 `Message-ID`, angle brackets removed |
| `dedupeKey` | CHAR(64) | no | UNIQUE; sha256 of recipient base + Message-ID (research R13) |
| `recipient` | VARCHAR(320) | no | Full recipient incl. `+suffix`, lowercased |
| `targetDocumentRef` | VARCHAR(255) | yes | Raw `+<page>` value, never shown to non-managers |
| `fromAddress` | VARCHAR(320) | no | Lowercased `From` address |
| `fromName` | VARCHAR(255) | yes | |
| `subject` | VARCHAR(255) | yes | Truncated |
| `mailChecks` | JSONB | no | `{ spf, dkim, dmarc, spfDomain, dkimDomains[], verified, verifiedBy }` (research R7) |
| `status` | ENUM(`received`,`filed`,`appended`,`replied`,`dropped`,`failed`) | no | Default `received` |
| `reason` | ENUM (see below) | yes | Required for `dropped`/`failed` |
| `reasonDetail` | VARCHAR(255) | yes | Internal diagnostic, no secrets |
| `senderUserId` | UUID → `users.id` | yes | Matched sender (FR-012) |
| `actorUserId` | UUID → `users.id` | yes | User content was filed as (sender or address owner) |
| `documentId` | UUID → `documents.id` | yes | Resulting/target page. ON DELETE SET NULL |
| `commentId` | UUID → `comments.id` | yes | Created reply. ON DELETE SET NULL |
| `originalAttachmentId` | UUID → `attachments.id` | yes | Stored raw message. ON DELETE SET NULL |
| `processedAt` | TIMESTAMPTZ | yes | |
| `createdAt` / `updatedAt` | TIMESTAMPTZ | no | |

**`reason` enum ↔ log label**

| reason | Status | Log label |
|---|---|---|
| `unknown_sender` | dropped | Unknown sender |
| `sender_not_verified` | dropped | Sender not verified |
| `not_allowed` | dropped | Not allowed |
| `owner_lacks_access` | dropped | Not allowed (address needs a new owner) |
| `address_disabled` | dropped | Address turned off |
| `feature_disabled` | dropped | Address turned off |
| `invalid_token` | dropped | (reply only, not in collection log) |
| `empty_reply` | dropped | (reply only) |
| `rate_limited` | failed | Failed — Rate limited |
| `too_large` | failed | Failed — Message too large |
| `storage_not_allowed` | failed | Failed — Storage location not allowed |
| `error` | failed | Failed |

Status `filed` → "Filed", `appended` → "Added to page".

**Indexes**
- `UNIQUE (dedupeKey)`.
- `(collectionId, createdAt DESC)` — delivery log.
- `(createdAt)` — retention cleanup.
- `(teamId)`.

**State transitions**

```text
received --> filed | appended | replied | dropped | failed
(terminal states are never changed; retries of a failed attempt only re-run while status = received)
```

**Retention**: deleted 30 days after `createdAt` by `CleanupInboundEmailsTask` (FR-039). Resulting pages and attachments are unaffected.

---

## 3. `Attachment` — new preset

- `AttachmentPreset.EmailMessage = "emailMessage"` in `shared/types/attachments.ts`.
- `AttachmentHelper.presetToAcl(EmailMessage)` → always `"private"`.
- `presetToMaxUploadSize(EmailMessage)` → `INBOUND_EMAIL_MAX_SIZE`.
- `presetToExpiry` → none (kept with the page).
- Stored with `contentType = "message/rfc822"`, `name = "original.eml"`, `documentId` = resulting page, `userId` = actor.
- Read via the existing `attachments.redirect` authorization (read on the document).

---

## 4. `SourceMetadata` — optional `email` block

`shared/types/attachments.ts`:

```ts
email?: {
  senderName: string;
  senderEmail: string;
  senderUserId: string;
  messageId: string;
  inboundEmailId: string;
  originalAttachmentId?: string;
};
```

- Set on `Document.sourceMetadata` for pages created from email.
- Set on `Revision.sourceMetadata` for revisions created by appends (page history shows the sender, FR-019).
- Presenters only include `senderEmail` when the viewer may read the sender's email (`readEmail` policy / `TeamPreference.EmailDisplay`).

---

## 5. `Team` additions

| Item | Where | Default | Notes |
|---|---|---|---|
| `TeamPreference.EmailIn` | `shared/types/team.ts` | `true` | Workspace toggle (FR-040) |
| `TeamPreference.EmailTrustedRelays` | `shared/types/team.ts` | `[]` | Array of lowercase domains, max 20, validated as hostnames (FR-015) |
| `TeamFlag.EmailIn` | `server/models/Team.ts` | unset | Cloud beta gate (FR-041); ignored when self-hosted |

---

## 6. Derived (not stored)

- **Comment thread reply address**: `reply+<threadIdHex32><mac20>@<INBOUND_EMAIL_DOMAIN>` (research R16).
- **Address owner needs replacement**: `!can(owner, "createDocument", collection) || owner.isSuspended || owner.deletedAt`.

---

## 7. Events

| Event name | Model | Data |
|---|---|---|
| `collections.email_enabled` | Collection | `{ emailAddressId }` |
| `collections.email_regenerated` | Collection | `{ emailAddressId, previousEmailAddressId }` |
| `collections.email_disabled` | Collection | `{ emailAddressId }` |
| `documents.create` / `documents.publish` | Document | `{ source: "email", inboundEmailId }` |
| `documents.update` (append) | Document | `{ source: "email", inboundEmailId }` |
| `comments.create` | Comment | `{ source: "email", inboundEmailId }` |
