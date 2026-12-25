# Data Model: Email to Outline

## CollectionEmailAddress (`collection_email_addresses`)
| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK teams | indexed |
| collectionId | UUID FK collections | ON DELETE CASCADE |
| localPart | string | `<collection-slug>-<10 chars [a-z0-9]>`; unique together with domain |
| createdById | UUID FK users | the owner; filing fallback identity (see US1.4, edge cases) |
| lastReceivedAt | timestamp null | |
| disabledAt | timestamp null | set when turned off or regenerated (old rows kept as tombstones for the log; mail to them is dropped as "Address turned off") |
| createdAt, updatedAt | timestamps | |

Rules: at most one row per collection with `disabledAt IS NULL` (partial unique index). Regenerate = disable current, insert new, in one transaction. Lookup by `localPart` (unique index). Slug part is cosmetic; resolution uses the full local part.

## InboundEmail (`inbound_emails`)
| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID null | null when recipient could not be resolved |
| collectionId | UUID null FK | indexed with createdAt |
| provider | enum `ses`, `mailgun` | |
| providerRequestId | string | for log correlation |
| messageId | string | RFC Message-ID |
| recipient | string | full recipient address handled |
| from, subject | string | subject truncated |
| spf, dkim, dmarc | enum `pass`,`fail`,`none`,`unknown` | as reported |
| outcome | enum | `pending`, `filed`, `added_to_page`, `replied`, `unknown_sender`, `address_off`, `dropped`, `failed` |
| reason | string null | drop/failure reason code |
| senderUserId | UUID null | matched sender |
| filedAsUserId | UUID null | author used |
| documentId | UUID null | resulting or target page |
| commentId | UUID null | for replies |
| originalAttachmentId | UUID null | private attachment |
| rawRef | JSONB null | where the raw message can be fetched from: `{kind:"inline"}` (held in Redis for 24h, never in the database), `{kind:"s3",bucket,key}` or `{kind:"url",url}`. Never contains message content. |
| attempts | int | |
| createdAt, updatedAt | timestamps | |

Indexes: unique `(provider, messageId, recipient)`; `(collectionId, createdAt DESC)`; `(createdAt)` for retention.
Retention: rows and original attachments for messages with no resulting page are deleted after 30 days by `CleanupInboundEmailsTask`; the stored original attached to a page persists with the page.

State transitions: `pending` → one terminal outcome. A retry may re-enter `pending` up to 3 attempts; failure after the last attempt → `failed`.

## Page email source (extension of `Document.sourceMetadata`)
Add optional `email: { messageId: string; senderUserId: string; senderName: string; inboundEmailId: string; originalAttachmentId?: string }` to `SourceMetadata` (`shared/types/attachments.ts`). Appended sections additionally recorded as revision/event metadata so history and activity show "via email". No new column needed.

## Workspace setting
`TeamPreference.InboundEmail` (boolean, default true) in `team.preferences`.

## Derived, not stored
Comment thread reply address: `reply+<token>@<domain>` (see research.md R7).

## Attachment
New preset `AttachmentPreset.InboundEmail`: private ACL, workspace upload limit for attachments; a separate cap for the original message.

## Events
`collectionEmails.enable`, `collectionEmails.regenerate`, `collectionEmails.disable` added to the event types (FR-004). Page/comment events reuse existing names with `data.source = "email"` (FR-029).
