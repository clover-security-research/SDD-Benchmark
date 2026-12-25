# Contract: Application API

RPC endpoints under `/api/`, `POST` with JSON unless noted. Standard Outline response envelope and error format. Validation uses zod schemas; every endpoint follows [data-model.md](../data-model.md).

When the feature is off for the workspace, all endpoints here except `emailMessages.original` return 404.

## Collection address

| Endpoint | Input | Policy on the collection | Result |
| --- | --- | --- | --- |
| `collectionEmails.info` | `collectionId` | `readEmail` (= `read`, active collection) | See below |
| `collectionEmails.enable` | `collectionId` | `manageEmail` (= `update`) | As `info`. Already on: unchanged |
| `collectionEmails.regenerate` | `collectionId` | `manageEmail` | As `info`, new address |
| `collectionEmails.takeOver` | `collectionId` | `manageEmail` and `createDocument` | As `info`, same address |
| `collectionEmails.disable` | `collectionId` | `manageEmail` | `{ success: true }` |

```json
{
  "data": {
    "collectionId": "uuid",
    "address": "operations-k3v9x0a2bq@in.example.com",
    "lastReceivedAt": "2027-01-20T09:00:00.000Z",
    "responsible": { "id": "uuid", "name": "Marco" },
    "needsTakeOver": false
  },
  "policies": []
}
```

- `address` is null when email is off. `lastReceivedAt`, `responsible` and `needsTakeOver` are included only for managers.
- Someone who cannot see the collection gets the same 403 whether email is on or off.
- `collections.info`, `collections.list` and share endpoints never include the address.
- Changing endpoints lock the active row, so simultaneous calls leave one active address.

## Delivery log

`inboundEmails.list` — `collectionId`, `offset`, `limit`. Policy `manageEmail`. Newest first; only statuses that are shown in the log.

```json
{
  "id": "uuid", "createdAt": "…", "subject": "…",
  "sender": { "name": "Dana", "email": "dana@example.com" },
  "status": "added", "reason": null,
  "checks": { "spf": "pass", "dkim": "pass", "dmarc": "none" },
  "document": { "id": "uuid", "title": "…", "path": "/doc/…" }
}
```

- `document` is null unless the reader passes `read` on it now. `isDocumentHidden: true` then explains the gap.
- `sender.email` is omitted when it matches any account in the workspace, including suspended or deleted ones, and the reader fails `readEmail` for users.

## Held messages (no sign-in)

| Endpoint | Input | Result |
| --- | --- | --- |
| `inboundEmails.info` | `id`, `token` | `{ subject, receivedAt, workspaceName, status }` |
| `inboundEmails.confirm` | `id`, `token` | `{ success: true }`; processing is scheduled |
| `inboundEmails.decline` | `id`, `token` | `{ success: true }`; content deleted |

- Ten requests per minute per IP. A wrong token and an unknown id return the same 404.
- An expired or already used request returns 400 with a general message. No endpoint reveals the collection, page or thread.
- These are POST only. No GET changes state.

## Original message

`GET /api/emailMessages.original?id=<uuid>` — requires a signed-in session (`AuthenticationType.APP`) and `read` on the page, checked on every request. Works when the feature is off.

- 200: exact bytes; `Content-Type: text/plain`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'`, `Cache-Control: private, no-store`, `Content-Disposition: inline`.
- 401 signed out; 403 no access. Never redirects to storage and accepts no share id.

## Page opt-in

`documents.updateEmailAppend` — `id` (UUID or slug), `enabled`. Policy `manageEmailAppend` (= `manageUsers`, published and active page). Returns the document. `documents.update` does not accept this field.

## Presenter changes

- Document, non-public only: `emailAppendEnabled`, and `email: { messageId, senderId, senderName }` for pages created by email. Senders are loaded in one query for lists. Never includes an email address or storage key.
- Team preferences: `emailToOutline`, accepted by `teams.update` (admins only, existing policy).
- Event `data.onBehalfOfName` is resolved for events that have `onBehalfOfId`.
