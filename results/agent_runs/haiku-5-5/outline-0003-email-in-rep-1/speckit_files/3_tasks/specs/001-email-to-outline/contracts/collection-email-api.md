# Contract: Collection Email API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

RPC-style routes under `/api/`, following the repository convention (`.info`, `.create`, `.update`, `.delete`, `.list`). All routes require an authenticated user and the team gate from research.md (deployment configured, cloud flag, workspace preference). When the gate is closed, every route returns `400 ValidationError` with the message "Email to Outline is currently disabled".

## Address management

### `POST /api/collectionEmailAddresses.info`

Returns the active address for a collection. Any user who can read the collection gets the address (FR-011, User Story 2 scenario 4); the response never includes the owner's or other users' details beyond the owner's name.

**Request**

```json
{ "collectionId": "<uuid or slug>" }
```

**Response 200**

```json
{
  "data": {
    "collectionId": "<uuid>",
    "address": "<collection-slug>-<token>@<inbound domain>",
    "enabled": true,
    "createdBy": { "id": "<uuid>", "name": "<string>" },
    "lastReceivedAt": "<iso8601 or null>",
    "canManage": false
  }
}
```

When email is off, `enabled` is `false` and `address` is `null`. A user without access to the collection receives `403 AuthorizationError` and no address (User Story 2 scenario 5).

`canManage` reflects the caller's manage permission so the UI can hide controls for viewers (User Story 2 scenario 4). It is advisory only; the write routes check permission again.

### `POST /api/collectionEmailAddresses.create`

Turns email on for a collection. Creates exactly one active address (FR-001). Fails with `400` if an active address already exists.

**Request**

```json
{ "collectionId": "<uuid or slug>" }
```

**Response 200**: same shape as `.info` with `enabled: true`.

**Errors**: `403` unless the caller can manage the collection or is a workspace admin (FR-036). `400` if an address is already active.

### `POST /api/collectionEmailAddresses.regenerate`

Replaces the token immediately (FR-002). The old address is soft-deleted and a new active address is created in the same transaction.

**Request**: `{ "collectionId": "<uuid or slug>" }`

**Response 200**: same shape as `.info`, with the new address.

**Errors**: `403` for non-managers, `404` when email is not on, rate limited with the `rateLimiter` middleware.

### `POST /api/collectionEmailAddresses.delete`

Turns email off (FR-003). Soft-deletes the active address. Mail to the old address is no longer filed.

**Request**: `{ "collectionId": "<uuid or slug>" }`

**Response 200**: `{ "success": true }`

**Errors**: `403` for non-managers, `404` when email is not on.

## Delivery log and originals

### `POST /api/inboundMessages.list`

Lists the delivery log for a collection (FR-028). Managers and workspace admins only (FR-036). Entries older than 30 days are excluded.

**Request**

```json
{
  "collectionId": "<uuid or slug>",
  "offset": 0,
  "limit": 25
}
```

`limit` is capped at 100 by the validation schema.

**Response 200**

```json
{
  "data": [
    {
      "id": "<uuid>",
      "createdAt": "<iso8601>",
      "senderAddress": "<string or null>",
      "senderName": "<string or null>",
      "subject": "<string or null>",
      "outcome": "filed | added_to_page | replied | unknown_sender | no_access | address_turned_off | failed",
      "failureReason": "<string or null>",
      "mailChecks": { "spf": "pass | fail | none | unknown", "dkim": "...", "dmarc": "..." },
      "document": { "id": "<uuid>", "title": "<string>", "url": "<path>" },
      "hasOriginal": true
    }
  ],
  "pagination": { "offset": 0, "limit": 25, "total": 1 }
}
```

`document` is `null` for outcomes without a page. The `url` field is the document's canonical path, using the document's `urlId`.

**Errors**: `403` for viewers and users without manage permission (User Story 6 "As a viewer, verify the log is not available").

### `POST /api/inboundMessages.original`

Returns the original raw message for an inbound message (FR-009). The response is the raw bytes streamed with `Content-Type: message/rfc822` and `Content-Disposition: attachment`. The route checks read permission on the linked document, not on the collection, so a page reader can open the original even if they are not a manager (FR-009).

**Request**: `{ "id": "<inbound message uuid>" }`

**Response 200**: raw MIME stream.

**Errors**: `404` when the message has no stored original, the linked document is deleted, or the caller cannot read the document. The same `404` is returned in both cases so existence is not disclosed.

Authorization note: this route must not return a signed or public URL. Stream bytes only, through `FileStorage`.

## Team settings

The workspace preference uses the existing team settings route (`teams.update` with `preferences`), so no new route is needed. The key is `emailToOutline` in `TeamPreference`, default `true` (FR-038). Turning it off stops filing and removes reply addresses from new notifications immediately.

## Common errors

| Status | Meaning |
|---|---|
| 400 | Gate closed, address already active, or invalid body. Message is user-friendly. |
| 403 | Caller lacks manage permission or collection read access. |
| 404 | Collection, address or message not found (or hidden, per FR-013 style rules). |
| 429 | Rate limit hit on regenerate or turn-on. |

All errors use the existing `AuthorizationError`, `ValidationError` and `NotFoundError` classes from `server/errors.ts`.
