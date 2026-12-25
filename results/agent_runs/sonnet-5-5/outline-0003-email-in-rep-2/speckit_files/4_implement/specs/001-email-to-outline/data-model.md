# Data Model: Email to Outline

## CollectionEmailAddress (`collection_email_addresses`)

| Field | Type | Notes |
|-------|------|-------|
| id | UUID PK | |
| teamId | UUID FK → teams | cascade; owner of the address |
| collectionId | UUID FK → collections | cascade |
| token | string(10), not null | `[a-z0-9]{10}`, globally unique index |
| createdById | UUID FK → users | the manager who turned it on or regenerated it; used for viewer filing |
| lastReceivedAt | timestamp, null | updated on each filed or dropped-after-match message |
| retiredAt | timestamp, null | set on regenerate or turn off; retired rows are kept so tokens are never reused |
| createdAt / updatedAt | timestamps | |

Rules and indexes:
- Partial unique index on `collectionId` where `retiredAt IS NULL` (exactly one active address).
- Unique index on `token` across all rows (active and retired) so a retired token never maps to anything and is never reissued; resolution treats a retired row as "Address turned off".
- Full address is derived: `<collection.slug>-<token>@<INBOUND_EMAIL_DOMAIN>`; the slug part is cosmetic.
- State: `none → active → retired` (regenerate: active → retired plus a new active row, in one transaction; turn off: active → retired).
- Events: `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled` (FR-035).

## InboundMessage (`inbound_messages`)

| Field | Type | Notes |
|-------|------|-------|
| id | UUID PK | |
| teamId | UUID, null | null when the recipient did not resolve |
| collectionId | UUID, null | |
| collectionEmailAddressId | UUID, null | |
| kind | enum `collection`, `append`, `reply` | |
| provider | enum `ses`, `mailgun` | |
| providerRequestId | string | for log correlation (FR-036) |
| messageId | string | RFC 5322 Message-ID, normalized |
| recipient | string | the address this row is about (one row per recipient) |
| sender | string | From address as received |
| subject | string(1000) | plain text, truncated |
| matchedUserId | UUID, null | |
| filedAsUserId | UUID, null | |
| outcome | enum `filed`, `added_to_page`, `replied`, `unknown_sender`, `address_off`, `dropped`, `failed` | `dropped` carries `reason` |
| reason | string, null | machine code plus short text, e.g. `no_access`, `creator_unavailable`, `page_not_found`, `oversized_attachment`, `feature_off` |
| checks | JSONB | `{ spf, dkim, dmarc }` each `pass|fail|none|unknown` |
| flagged | boolean | DMARC fail on replies, see research R9 |
| documentId / commentId | UUID, null | result |
| originalAttachmentId | UUID, null | stored `.eml` for unfiled messages |
| createdAt | timestamp | retention basis |

Rules and indexes:
- Unique index on (`recipient`, `messageId`) → idempotent processing (FR-030). A retry that finds a row in a terminal outcome returns without side effects; a row in progress is re-claimed.
- Index on (`collectionId`, `createdAt` desc) for the log; index on `createdAt` for cleanup.
- `reason` text must not reveal collection existence to senders; it is only shown to managers of the collection.
- Cleanup: rows older than 30 days deleted daily (FR-031).

## Document additions

| Field | Type | Notes |
|-------|------|-------|
| emailSource | JSONB, null | `{ messageId, sender, senderId, originalAttachmentId, viaAppend }`, set on pages created or appended by email. Replaced, never mutated in place. Presented as `emailSource.senderName` only when the viewer can read the document. |

For appends the page keeps its original creator; each append records an event and a revision attributed to the real sender, and `emailSource` is only written when the page was created by email.

## Comment additions

| Field | Type | Notes |
|-------|------|-------|
| source | string, null | `email` when created by reply; presented to the client to show the email marker |

## Team preference
`TeamPreference.InboundEmail` (boolean, default `true`).

## Stored original message
An `Attachment` with `documentId` set, `contentType: message/rfc822`, private ACL, `DocumentAttachment` preset. No new table.

## Comment thread reply address
Not stored; derived (see research R8).

## Access-control invariants (re-checked after design)
1. Address is exposed through the collection presenter only when `can(user, "readEmailAddress", collection)` (anyone who can read the collection); management and log require `manage`/update on the collection.
2. Every email-derived attachment is private and only reachable through an authorized page route.
3. Sender matching is scoped to `teamId` of the address.
4. Append requires `readDocument` on the exact page; unreadable or missing pages behave identically (R11, FR-014).
5. The confirmation goes to `user.email` of the matched account and quotes only text from a page the sender can read.
