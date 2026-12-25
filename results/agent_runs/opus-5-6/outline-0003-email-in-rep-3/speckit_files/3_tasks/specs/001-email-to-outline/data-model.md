# Data Model: Email to Outline

New models live in `server/models/`. All ids are UUIDs. Decisions are explained in [research.md](./research.md).

## EmailAddress (`email_addresses`)

| Field | Type | Rules |
|-------|------|-------|
| `id`, `createdAt`, `updatedAt` | | |
| `localPart` | string(64) | lowercase; unique over **all** rows, never changed |
| `teamId` | FK teams | cascade |
| `collectionId` | FK collections | cascade |
| `createdById` | FK users | the **address owner**; set null on hard delete |
| `lastReceivedAt` | date, null | |
| `retiredAt` | date, null | null means active |
| `retiredById` | FK users, null | |

**Indexes**: unique `localPart`; unique `collectionId` where `retiredAt IS NULL` (one active address, also under concurrent requests); `teamId`.

**Transitions**: created active → retired (turn off or regenerate). Never reactivated or deleted by users. Regenerate retires and creates in one transaction, with the caller as the new owner.

**Usable when**: active, collection not archived, deleted or personal, and `InboundEmailHelper.isAvailable(team)`.

## InboundMessage (`inbound_messages`)

One message for one recipient. Deleted after 30 days.

| Field | Type | Rules |
|-------|------|-------|
| `id`, `createdAt`, `updatedAt` | | |
| `teamId` | FK teams | required; mail that resolves to no workspace is never stored |
| `kind` | `collection` \| `reply` | |
| `emailAddressId` | FK, null | set for `collection` |
| `collectionId` | FK, null | set for `collection`; drives the log, so replies never appear there |
| `threadId` | uuid, null | root comment id, for `reply` |
| `targetUrlId` | string, null | page id after `+` |
| `provider` | `ses` \| `mailgun` | |
| `providerRequestId` | string | SES message id or hash of the Mailgun token |
| `messageId` | string(998), null | |
| `dedupeKey` | char(64) | unique |
| `sender` | string(255), null | normalised `From` address |
| `recipient` | string(320) | full address; reply addresses are stored without the local part |
| `subject` | string(255) | truncated |
| `checks` | jsonb | `{ spf, dkim, dmarc }`, raw values for display |
| `isVerified` | boolean, null | null until evaluated |
| `source` | jsonb, null | validated locator, or key of the staged file; cleared at the end |
| `status`, `reason` | string | below |
| `userId` | FK users, null | matched sender |
| `actingUserId` | FK users, null | person it was filed as |
| `documentId`, `commentId` | FK, null | result; set null on delete |
| `noticeSentAt`, `heldUntil`, `confirmedAt`, `processedAt` | date, null | |

**Indexes**: unique `dedupeKey`; `(collectionId, createdAt)`; `(userId, status)`; `(status, heldUntil)`; `createdAt`.

### Status

| Value | Label (FR-035) | Final |
|-------|----------------|-------|
| `received` | Received | no |
| `filed` | Filed | yes |
| `appended` | Added to page | yes |
| `held` | Waiting for sender | no |
| `rejected` | Rejected by sender | yes |
| `expired` | Expired | yes |
| `unknown_sender` | Unknown sender | yes |
| `no_access` | No access | yes |
| `address_off` | Address turned off | yes |
| `failed` | Failed | yes |

A posted reply uses `filed` with `commentId`.

```text
received ──verified────────────────────► filed | appended | no_access | failed
   ├──no matching user─────────────────► unknown_sender
   ├──address retired or feature off───► address_off
   ├──sender may not see destination───► no_access (before any hold)
   └──matches a user, unverified───────► held (7 days)
                                          ├─ confirm ─► received (confirmedAt set) ─► as if verified
                                          ├─ reject ──► rejected
                                          ├─ timeout ─► expired
                                          └─ address or feature off at confirm ─► address_off
```

**Rules**

- Every transition happens under a `NO_KEY_UPDATE` lock on the row, after re-checking the current status.
- Access is evaluated in the same transaction as the result, never taken from an earlier step.
- Reaching a final status clears `source` and deletes the staged file. For `unknown_sender` and `no_access` this happens in the same task run (FR-022).
- A verified message whose `dedupeKey` matches a row that is `held`, `rejected`, `expired` or `failed`, and was unverified, replaces its content and returns it to `received`. Any other collision is a duplicate and is acknowledged only.
- `reason` is a stable code: `sender_missing`, `sender_ambiguous`, `owner_unavailable`, `target_unavailable`, `rate_limited`, `too_large`, `automated`, `empty_reply`, `thread_unavailable`, `source_unavailable`, `processing_error`.
- `target_unavailable` is the same for a missing, foreign and unreadable page, in the log as well as in email.

## DocumentEmail (`document_emails`)

An original message belonging to a page. A page can have several.

| Field | Type | Rules |
|-------|------|-------|
| `id`, `createdAt` | | |
| `documentId` | FK documents | cascade; indexed |
| `teamId` | FK teams | cascade |
| `inboundMessageId` | uuid | unique; no FK, because that row is deleted after 30 days |
| `messageId` | string, null | |
| `userId` | FK users, null | actual sender |
| `senderName` | string | copy, for when the user is deleted |
| `actingUserId` | FK users, null | person it was filed as |
| `key` | string | `uploads/<teamId>/<id>/original.eml`; never returned by the API |
| `size` | bigint | |

**Lifetime**: as long as the page. `documentPermanentDeleter` and `teamPermanentDeleter` delete the files explicitly, because the database cascade does not run model hooks.

## Changes to existing models

| Model | Change |
|-------|--------|
| `Attachment` | `isDocumentScoped` boolean, default `false`, not null. When true: ACL is `private` and reading requires read access to `documentId`. Files are created with `documentId` null and `expiresAt` in 24 hours; both are fixed in the filing transaction, so files of an abandoned attempt are removed by the existing cleanup task. |
| `SourceMetadata` | `emailMessageId?: string`, `emailSender?: { id: string; name: string }` (documents and revisions). Never copied when duplicating, never sent to public shares. |
| `NotificationData` | `emailSender?: { id: string; name: string }` |
| `TeamPreference` | `InboundEmail`, default `true` |
| `TeamFlag` | `InboundEmail`, cloud rollout |
| Events | `email_addresses.create`, `.regenerate`, `.delete` (audit); `data.source`, `data.emailSenderId`, `data.onBehalfOfId` on document, revision and comment events |

Event types are a closed union, so the new names must also be added to `server/types.ts`, `shared/utils/EventHelper.ts` and the exhaustive switch in `DeliverWebhookTask`.

## Who may do what

New abilities on `Collection` in `server/policies/collection.ts`. None apply to personal collections.

| Ability | Rule |
|---------|------|
| `readEmailAddress` | active collection and (`readDocument` or `update`) |
| `manageEmailAddress` | `update` (Manage permission or workspace admin) |

### Collection mail

The sender must have `readDocument` on the address's collection, otherwise `no_access`. This excludes an admin who manages a private collection without being a member.

| Situation | Result | Acting user |
|-----------|--------|-------------|
| No `+page`, sender has `createDocument` | new page | sender |
| No `+page`, sender can only read, owner is active and has `createDocument` | new page | owner |
| No `+page`, sender can only read, owner cannot | `failed`, `owner_unavailable` | – |
| `+page`, sender has `update` on the page | add section | sender |
| `+page` in the address's collection, sender has `read`, owner is active and has `update` | add section | owner |
| `+page`, anything else | new page, by the rows above | |

Pages that are archived, deleted, drafts or templates are treated as missing.

### Replies

Verified or confirmed sender, active in the thread's workspace, with `comment` on the page. Root comment and page must exist.
