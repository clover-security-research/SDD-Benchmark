# Contract: Collection Email API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Research**: R11, R13, R14, R7

Internal RPC endpoints used by the web client, following the repository's `resource.action` convention under `/api/`. Every endpoint uses the authenticated middleware, the cancan policies, and the validation middleware with a schema. Responses use presenters.

## Authorisation summary

| Endpoint | Who | Ability |
|---|---|---|
| `collectionEmailAddresses.info` | Anyone who can read the collection | `read` on `Collection` (FR-003) |
| `collectionEmailAddresses.create` | Collection managers and workspace admins | The collection manage ability (`manageUsers`, the check used by collection membership settings), plus the feature being available (FR-004) |
| `collectionEmailAddresses.regenerate` | Collection managers and workspace admins | same as create |
| `collectionEmailAddresses.delete` | Collection managers and workspace admins | same as create |
| `inboundMessages.list` | Collection managers and workspace admins | same as create (FR-004, US6 AC3) |
| `documents.originalMessage` | Anyone who can read the document | `read` on `Document` (FR-010, FR-040) |

The exact ability names for "manage email address" are decided in the policy change (`server/policies/collection.ts`). A new ability is added only as a name in the existing cancan style. No new permission types (spec dependencies).

## `collectionEmailAddresses.info`

**Request**: `{ collectionId: uuid }`

**Response 200**:

```json
{
  "data": {
    "collectionId": "uuid",
    "address": "vendor-notices-k3m9p2x7qa@mail.example.com",
    "enabled": true,
    "canManage": false,
    "available": true,
    "lastReceivedAt": "2026-12-20T09:14:00.000Z"
  }
}
```

- `address` is returned to everyone who can read the collection (FR-003). `enabled` is `false` and `address` is `null` when email is off.
- `available` is `false` when the instance has no provider configured or the workspace preference is off. The UI then shows the feature as unavailable (US5 AC1).
- `canManage` tells the client whether to show regenerate and turn off (US1 AC8).

**Errors**: `401` unauthenticated. `403` no read access. `404` collection not found.

## `collectionEmailAddresses.create`

Turns email on for a collection. Creates one row with `ownerId` set to the actor.

**Request**: `{ collectionId: uuid }`

**Response 200**: same shape as `info`, with `enabled: true`.

If email is already on, the endpoint returns `200` with the existing address, so repeated clicks are safe.

**Errors**: `403` not a manager, or the team is not on the rollout allow-list. `422` feature unavailable (no provider or domain).

## `collectionEmailAddresses.regenerate`

Replaces `token` with a new random token (FR-002). The old address stops accepting mail in the same transaction.

**Request**: `{ collectionId: uuid }`

**Response 200**: `info` shape with the new `address`.

**Errors**: `403` not a manager. `404` email not enabled.

## `collectionEmailAddresses.delete`

Turns email off: deletes the row (FR-002). Mail to the address is then dropped with `AddressTurnedOff` (US1 AC7).

**Request**: `{ collectionId: uuid }`

**Response 200**: `info` shape with `enabled: false`, `address: null`.

**Errors**: `403` not a manager. `404` not enabled (returned as `200` with `enabled: false` if idempotent delete is preferred; the chosen behaviour is idempotent `200`).

## `inboundMessages.list`

Delivery log for a collection (US6). Paginated (AGENTS.md pagination rule), newest first, 30-day window.

**Request**:

```json
{
  "collectionId": "uuid",
  "limit": 25,
  "offset": 0
}
```

`limit` is at most 100. The server also restricts `createdAt` to the last 30 days.

**Response 200**:

```json
{
  "data": [
    {
      "id": "uuid",
      "createdAt": "2026-12-20T09:14:00.000Z",
      "senderEmail": "pat@example.com",
      "senderName": "Pat Example",
      "subject": "Vendor notice 2027",
      "outcome": "Filed",
      "reason": null,
      "mailChecks": { "spf": "PASS", "dkim": "PASS", "dmarc": "PASS" },
      "documentUrl": "/doc/vendor-notice-2027-abc123DEF4",
      "commentUrl": null,
      "skippedAttachments": [],
      "images": [{ "url": "https://img.example.com/a.png", "status": "kept", "reason": "timeout" }]
    }
  ],
  "pagination": { "limit": 25, "offset": 0, "total": 3 }
}
```

- `outcome` is one of the FR-036 names, in title case with spaces for display (`Added to page`, `Unknown sender`, `No access`, `Address turned off`, `Duplicate`, `Failed`). The stored enum is in `data-model.md`.
- `documentUrl` and `commentUrl` are present only when the target is readable by the actor (FR-040). Otherwise they are `null` even when `documentId` is set.
- `senderEmail` is shown to managers. Raw message content, original message keys and provider payloads are never returned.

**Errors**: `403` not a manager and not an admin (US6 AC3). `404` collection not found.

## `documents.originalMessage`

Streams the raw message for a document created or appended to by email (FR-010).

**Request**: `GET /api/documents.originalMessage?id=<document id or urlId>`

**Response 200**: `Content-Type: message/rfc822`, `Content-Disposition: attachment; filename="<sanitised subject>.eml"`, `Cache-Control: private, no-store`. The body is streamed from private storage through `server/storage/files`, with no redirect.

**Behaviour**:
- The document is loaded with the existing document loader, so a slug or URL identifier resolves to the canonical UUID (AGENTS.md rule), and that UUID is used for all subsequent queries.
- `can(actor, "read", document)` is checked before any storage call (FR-040, SC-005).
- If the document has no `InboundMessage` with an `originalKey`, the response is `404`.

**Errors**: `401` unauthenticated. `403` no read access (same response as any other document the user cannot read, to avoid revealing existence, so a `404` is returned when `read` is refused). `404` no original message.

## Presenter shape

`server/presenters/collectionEmailAddress.ts` returns the `info` shape. `server/presenters/inboundMessage.ts` returns the list item shape. Both are the only way data leaves the server, per the presenter rule.

## Tests

- Route tests for each endpoint covering: unauthenticated, viewer (read-only), member, manager, admin, suspended owner fallback.
- `inboundMessages.list` test that a viewer receives `403` and entries older than 30 days are excluded.
- `documents.originalMessage` test that a user who can read the workspace but not the collection gets `404`, and that the storage stream is not opened in that case.
