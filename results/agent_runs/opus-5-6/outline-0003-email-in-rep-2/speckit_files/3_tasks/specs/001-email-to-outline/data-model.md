# Data Model: Email to Outline

Reasons for these choices are in [research.md](./research.md). All tables have a UUID `id` and `createdAt`; `updatedAt` where rows change.

## CollectionEmailAddress — `collection_email_addresses`

One row per address ever issued. Rows are never deleted, so addresses are never reissued.

| Field | Type | Notes |
| --- | --- | --- |
| `localPart` | string(64) | Lower case, **unique**. Excluded from event changesets and logs |
| `collectionId` | uuid, null | FK `collections`, `ON DELETE SET NULL` |
| `teamId` | uuid, null | FK `teams`, `ON DELETE SET NULL` |
| `responsibleId` | uuid, null | FK `users`, `SET NULL`. Who enabled, regenerated or took over |
| `lastReceivedAt` | date, null | Written without hooks, outside the filing transaction |
| `disabledAt` | date, null | Set when regenerated or turned off |

- Unique partial index on `collectionId` where `disabledAt IS NULL`: at most one active address.
- Accepts mail when `disabledAt` is null, the collection is active, and the feature is on for the team.
- Transitions: *enable* inserts; *regenerate* disables and inserts in one transaction; *disable* sets `disabledAt`; *take over* changes `responsibleId` only.

## InboundEmail — `inbound_emails`

One delivery to one recipient. Deleted after 30 days.

| Field | Type | Notes |
| --- | --- | --- |
| `teamId` | uuid | FK, cascade |
| `kind` | string | `collection` or `reply` |
| `collectionEmailAddressId` | uuid, null | FK, cascade |
| `collectionId` | uuid, null | FK, cascade. Null for replies, which keeps them out of collection logs |
| `commentId` | uuid, null | Thread root for replies. FK, `SET NULL` |
| `pageReference` | string, null | Text after `+`, original case |
| `provider`, `providerRequestId` | string | For tracing |
| `deliveryKey` | string | **Unique** |
| `effectKey` | string, null | **Unique**; set only when a page, section or comment is created |
| `messageId` | string(998), null | `Message-ID` |
| `fromAddress`, `subject` | string, null | Truncated; shown in the log |
| `checks` | jsonb | `{ spf, dkim, dmarc }`, each `pass`, `fail` or `none`, plus `verified` |
| `isAutomatic` | boolean | See research R16 |
| `source` | jsonb, null | Provider location, cleared when final |
| `rawKey` | string, null | Stored raw message, cleared when final |
| `status`, `reason` | string | Below |
| `senderId`, `onBehalfOfId` | uuid, null | FK `users`, `SET NULL` |
| `documentId` | uuid, null | Resulting page, FK `SET NULL` |
| `resultCommentId` | uuid, null | Resulting comment, FK `SET NULL` |
| `heldAt`, `expiresAt`, `confirmedAt` | date, null | `expiresAt` = `heldAt` + 7 days |
| `requestSentAt`, `confirmationSentAt` | date, null | Email claims (research R3) |
| `processedAt` | date, null | For processing time |

Indexes: `(collectionId, createdAt)`, `(status, updatedAt)`, `(senderId, status)`, `(createdAt)`.

### Status

```text
received ──► processing ──► filed | added | posted
                │  ▲   └──► unknown_sender | no_access | address_off | failed | ignored | duplicate
                ▼  │ confirm
               held ──► not_confirmed   (declined, or 7 days passed)
```

| Status | Shown in log as |
| --- | --- |
| `filed` / `added` | Filed / Added to page |
| `held` | Waiting for confirmation |
| `not_confirmed` | Not confirmed |
| `unknown_sender` / `no_access` / `address_off` / `failed` | Unknown sender / No access / Address turned off / Failed, with reason |
| `received`, `processing`, `posted`, `ignored`, `duplicate` | Not shown |

`reason` is a fixed code, never free text or an exception message: `too_large`, `invalid_message`, `content_too_large`, `rate_limited`, `source_not_allowed`, `source_unavailable`, `responsible_unavailable`, `cannot_comment`, `thread_missing`, `empty_reply`, `declined`, `expired`, `automatic_unverified`, `internal_error`.

**Rules**

- On reaching any final status, the raw file is deleted unless it became an EmailMessage original, and `source` and `rawKey` are cleared. This includes the case where retries run out.
- Every transition is a conditional update on the current status.
- An unknown recipient address stores nothing; only a metric is recorded.
- Mail to a disabled address, an inactive collection, or a team with the feature off is recorded as `address_off` without its content.

## EmailMessage — `email_messages`

An original message and its attribution. Lives as long as its page. A page can have several.

| Field | Type | Notes |
| --- | --- | --- |
| `documentId` | uuid, null | FK, `ON DELETE SET NULL`, so the file can still be found and deleted |
| `teamId` | uuid | FK |
| `kind` | string | `created` or `appended` |
| `senderId`, `onBehalfOfId` | uuid, null | FK `users`, `SET NULL` |
| `revisionId` | uuid, null | Revision holding the addition. FK `SET NULL` |
| `key` | string | Storage key under `emails/`; never presented |
| `size` | bigint | |

- No reference to InboundEmail, so deleting log entries does not affect it.
- Permanently deleting a page schedules deletion of its originals (row and file). The hourly task also removes any row whose `documentId` is null. `teamPermanentDeleter` removes them before the team.
- Moving a page needs no change. Duplicates get no originals.

## Changes to existing models

| Model | Change |
| --- | --- |
| Document | `emailAppendEnabled` boolean, not null, default false. Separate from `preferences`, which anyone who can edit may change and which duplicates copy |
| Document | Index `("teamId", lower("urlId"))`, created concurrently in its own migration |
| Document `sourceMetadata` | Optional `email: { messageId, senderId }`, where `messageId` is the EmailMessage id. Dropped on duplication |
| Team | `TeamPreference.EmailToOutline`, boolean, default true; `TeamFlag.EmailToOutline` for the cloud beta |
| Event, Revision | `AuthenticationType.EMAIL`. No migration |

## Events

| Event | When |
| --- | --- |
| `collection_emails.create`, `.regenerate`, `.take_over`, `.delete` | Address changes. Added to `AUDIT_EVENTS`; not delivered to webhooks. No address in the payload |
| `documents.create`, `documents.publish`, `documents.update`, `revisions.create` | Usual events; actor is the sender, `authType: "email"`, `data.source: "email"`, `data.onBehalfOfId` where relevant |
| `comments.create`, and `comments.update` when reopened | As above |

## Limits

| Limit | Value |
| --- | --- |
| Message size / MIME nodes / depth / HTML | 40 MB / 500 / 20 / 5 MB |
| Images | 100 per message, workspace upload limit each, 2 minutes total |
| Attachments | Workspace upload limit each (`FILE_STORAGE_UPLOAD_MAX_SIZE`) |
| Page / title / comment | `DocumentValidation.maxStateLength` / `maxTitleLength` / `CommentValidation.maxLength` |
| Hold / log | 7 days / 30 days |
| Rates | 300/hour per address, 60/hour per sender, 10 confirmation requests/hour per person |
