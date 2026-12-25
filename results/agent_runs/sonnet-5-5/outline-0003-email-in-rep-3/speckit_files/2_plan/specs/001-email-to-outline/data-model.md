# Data Model: Email to Outline

## CollectionEmailAddress (`collection_email_addresses`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK teams | indexed |
| collectionId | UUID FK collections | ON DELETE CASCADE; unique partial index where `deletedAt IS NULL` (at most one active) |
| token | string(10) | `[a-z0-9]{10}`; unique index; replaced (new row) on regeneration |
| createdById | UUID FK users | person who turned it on (filing fallback) |
| lastReceivedAt | timestamp, null | updated when mail arrives |
| createdAt, updatedAt, deletedAt | timestamps | paranoid: regenerate and turn-off soft delete the row, so old tokens remain attributable for "Address turned off" log rows |

Validation: token regex; collection must belong to team. State: Active → Deleted (regenerate creates a new Active row; turn-off leaves none). Events: `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled` (FR-005).

## InboundEmail (`inbound_emails`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID, null | null only when the address cannot be attributed (such mail is not persisted at all, see below) |
| collectionId | UUID, null | |
| collectionEmailAddressId | UUID, null | attributes turned-off/regenerated mail |
| provider | enum `ses`, `mailgun` | |
| providerMessageId | string | provider delivery id |
| messageId | string, null | RFC 5322 Message-ID |
| recipient | string | one row per recipient address |
| kind | enum `collection`, `reply` | |
| senderEmail | string | |
| subject | string(255) | truncated |
| spf, dkim, dmarc | enum `pass`,`fail`,`none` | |
| verified | boolean | any pass |
| status | enum `received`, `filed`, `appended`, `replied`, `dropped`, `failed` | |
| reason | string, null | drop/failure reason code |
| senderUserId, filedAsUserId | UUID, null | |
| documentId, commentId | UUID, null | result |
| attachmentId | UUID, null | stored original (`.eml`) for kept messages only |
| requestId | string | provider request id for log correlation |
| createdAt, updatedAt | timestamps | |

Indexes: unique (`provider`, `providerMessageId`, `recipient`) for idempotency; (`collectionId`, `createdAt` desc) for the log; `createdAt` for cleanup. Retention: rows deleted after 30 days. Rule: mail to an address that matches no row (past or present) is **not** written (spec US6-5, FR-029). Dropped messages persist only time, sender, subject, outcome, reason, checks.

State transitions: `received → filed | appended | replied | dropped | failed`; a retry resumes from `received`; terminal states are never overwritten.

## Page email source (no new column)

Stored in `documents.sourceMetadata`: `importType: "email"`, `messageId`, `senderEmail`, `senderName`, `senderUserId`, `verified`, `inboundEmailId`, `skippedAttachments[]`. Original message is an `Attachment` (new private preset `InboundEmail`) bound to the document.

## Other changes

- `TeamPreference.EmailToOutline` (boolean, default true) in `shared/types/team.ts` and the teams preferences typings and update validation.
- Event names and `sourceMetadata` type extended in `shared/types`.
- Comment thread reply address: derived, never stored (research R4).
- Operator configuration (`plugins/inbound-email/server/env.ts`): `INBOUND_EMAIL_PROVIDER` (`ses`|`mailgun`), `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_SES_TOPIC_ARNS`, `INBOUND_EMAIL_SNS_CERT_HOSTS`, `INBOUND_EMAIL_S3_BUCKETS`, `INBOUND_EMAIL_MAX_BYTES`, `INBOUND_EMAIL_TRUSTED_HOSTS`, `MAILGUN_API_KEY`, `MAILGUN_WEBHOOK_SIGNING_KEY`, AWS credentials/region.
