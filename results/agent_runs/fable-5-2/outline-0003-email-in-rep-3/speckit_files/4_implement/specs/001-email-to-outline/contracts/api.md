# Contract: Authenticated API

**Feature**: `001-email-to-outline` | Related: [data-model.md](../data-model.md), [research.md](../research.md)

All endpoints follow the existing RPC conventions: `POST /api/<name>`, JSON body validated by a zod schema in a collocated `schema.ts`, `auth()` middleware, responses shaped by presenters as `{ data, policies?, pagination? }`, errors from `server/errors.ts`.

Common rules:

- Every endpoint first checks `readInboundEmail` on the caller's team. When the feature is not configured or not available for the workspace the response is `404 not_found`, the same as an unknown route.
- A collection is always loaded with `Collection.findByPk(id, { userId })` and authorized **before** any address lookup, and the loaded model's `id` is used afterwards (the parameter may be a slug). A caller who cannot read the collection gets the same response whether or not the collection has an address.
- Mutations run inside `transaction()` and write audit events with the request context.

## Collection addresses

### `collectionEmails.info`

Returns the collection's address for anyone who can see the collection.

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorization | `read` on the collection |
| Rate limit | default |
| Response | `{ data: CollectionEmail \| null, policies }` |

`data` is `null` when email is off for the collection.

### `collectionEmails.enable`

Turns email on and creates the address. Idempotent: returns the active address if one exists.

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorization | `update` on the collection (collection managers and workspace admins) |
| Rate limit | `RateLimiterStrategy.TenPerHour` |
| Response | `{ data: CollectionEmail, policies }` |
| Event | `collections.email_enable` |
| Errors | `400` when the collection is archived |

### `collectionEmails.regenerate`

Retires the active address and creates a new one in the same transaction.

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorization | `update` on the collection |
| Rate limit | `RateLimiterStrategy.TenPerHour` |
| Response | `{ data: CollectionEmail, policies }` |
| Event | `collections.email_regenerate` |
| Errors | `400` when email is off |

### `collectionEmails.disable`

Retires the active address. Idempotent.

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorization | `update` on the collection |
| Response | `{ success: true }` |
| Event | `collections.email_disable` |

### `CollectionEmail` object

```json
{
  "id": "uuid",
  "collectionId": "uuid",
  "address": "operations-k3x9q2m7ab@in.example.com",
  "createdById": "uuid",
  "createdAt": "2026-12-21T10:00:00.000Z",
  "lastReceivedAt": "2026-12-21T10:05:00.000Z"
}
```

`createdById` and `lastReceivedAt` are included only for callers who can `update` the collection. Retired addresses are never returned.

## Delivery log

### `inboundEmails.list`

| | |
|---|---|
| Body | `{ collectionId: string, limit?: number, offset?: number }` |
| Authorization | `update` on the collection |
| Response | `{ data: InboundEmail[], pagination }`, newest first, last 30 days only |

### `InboundEmail` object (log entry)

```json
{
  "id": "uuid",
  "receivedAt": "2026-12-21T10:05:00.000Z",
  "fromAddress": "dana@example.com",
  "subject": "Fwd: Vendor notice",
  "status": "filed",
  "reason": null,
  "spf": "PASS",
  "dkim": "PASS",
  "dmarc": "PASS",
  "verifiedBy": "provider",
  "senderId": "uuid",
  "documentId": "uuid"
}
```

- `status` is one of `received`, `awaiting_confirmation`, `filed`, `appended`, `replied`, `dropped`, `failed`.
- `documentId` is present only when the caller can `read` that document. No title, URL or content of the document is ever part of an entry.
- A message that fell back from "add to page" to "new page" is indistinguishable from a message sent without a page reference.

## Held messages

All three endpoints treat "no such entry", "not awaiting confirmation" and "the caller is not the matched sender" identically: `404 not_found`.

### `inboundEmails.info`

| | |
|---|---|
| Body | `{ id: string }` |
| Authorization | caller is the entry's matched sender |
| Response | `{ data: { id, subject, receivedAt, kind, target: { type: "collection" \| "document" \| "comment", name } } }` |

`target.name` is the collection name, the page title or the document title of the thread, and only when the caller can currently read it; otherwise the entry is reported as not found.

### `inboundEmails.confirm`

| | |
|---|---|
| Body | `{ id: string }` |
| Authentication | `AuthenticationType.APP` only (session with CSRF protection); API keys and OAuth tokens are refused |
| Authorization | caller is the entry's matched sender |
| Rate limit | `RateLimiterStrategy.TwentyFivePerMinute` |
| Response | `{ success: true }` |
| Effect | Entry returns to `received` with `verifiedBy = "confirmation"`; processing is scheduled after commit and evaluates permissions again |

There is no `GET` variant; visiting the link in the email never confirms.

### `inboundEmails.discard`

Same request and rules as `confirm`. Entry becomes `dropped / discarded` and the stored message is deleted.

## Original message

### `documentEmails.list`

| | |
|---|---|
| Body | `{ documentId: string }` |
| Authorization | `read` on the document |
| Response | `{ data: [{ id, kind, subject, senderId, receivedAt, size }] }`, newest first |

### `documentEmails.raw`

| | |
|---|---|
| Methods | `GET` and `POST` |
| Parameters | `{ id: string, download?: boolean }` |
| Authentication | required; there is no optional or signed access |
| Authorization | `read` on the document the record belongs to, evaluated on every request |
| Response | The message exactly as received, streamed from private storage |
| Headers | `Content-Type: text/plain; charset=utf-8` (or `message/rfc822` with `Content-Disposition: attachment` when `download`), `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'`, `Cache-Control: private, no-store` |
| Errors | `401` signed out; `403`/`404` exactly as `documents.info` would answer for the same document and caller |

No redirect and no signed storage URL is ever issued for an original message.

## Changes to existing endpoints

| Endpoint | Change |
|----------|--------|
| `attachments.redirect` | For attachments with `source = "email"`: requires a signed-in user who can `read` the attachment's document; otherwise `403`. Other attachments are unchanged. |
| `files.get` (unsigned) | Same rule through the attachment `read` policy. |
| `documents.info`, `documents.list` and others using `presentDocument` | `sourceMetadata.email` (`id`, `senderId`, `senderName`, `receivedAt`) is included when set. |
| `revisions.info`, `revisions.list` | `sourceMetadata.authType` may be `"email"`; `sourceMetadata.email` is included when set. |
| `events.list` | Entries may have `authType: "email"`; new names `collections.email_enable`, `collections.email_regenerate`, `collections.email_disable`. |
| `teams.update` | Accepts `preferences.emailToOutline: boolean` (admins only, existing rule). |
| `auth.info` | Team policies include `readInboundEmail`. Client env includes `EMAIL_INBOUND_DOMAIN` when configured. |

## UI contract (web client)

| Surface | Who | Behaviour |
|---------|-----|-----------|
| Collection menu → **Email to collection** | managers, admins | Dialog: on/off switch, address with copy button, the text “Anyone who can see this collection can send email here.”, **Regenerate address**, **Turn off email**, **Recent messages**. |
| Collection menu → **Copy email address** | anyone who can see the collection, when email is on | Copies the address. |
| Collection Overview tab footer “Send email to this collection” | anyone who can see the collection, when email is on | Shows the address with a copy button. |
| Page header | anyone who can read the page | “Sent by <sender> via email”. |
| Page menu → **View original message** | anyone who can read the page, when a record exists | Opens `documentEmails.raw` for the most recent record. |
| Page history and activity | anyone who can read the page | Email-created revisions and events are labelled with the sender and “via email”. |
| Settings → Security → **Email to Outline** | admins | Workspace switch, default on. |
| `/email/confirm/:id` | the matched sender, signed in | Shows subject, target and time; **Confirm** and **This wasn’t me**. Signed-out visitors go through the normal sign-in redirect first. |

All of these are hidden when `readInboundEmail` is false.
