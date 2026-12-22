# Contract: Application RPC API

All endpoints follow Outline's RPC conventions. They live under `/api/`, use `POST` with a JSON body unless stated otherwise, validate input with zod schemas through `validate()`, and return `{ data, policies?, pagination? }`. Errors use the existing classes in `server/errors.ts`.

All endpoints except `documentEmailSources.original` are registered by `plugins/inbound-email/server` only when the instance is configured.

**Common precondition**: `InboundEmailHelper.isEnabledForTeam(user.team)`. When it fails, every endpoint below returns `404` / `NotFoundError`, so it never reveals whether an address exists. This includes `documentEmailSources.original`.

---

## `collectionEmailAddresses.info`

Returns the address of a collection. This is the only way a client learns it (FR-003).

- **Auth**: `auth()`. Any authentication type.
- **Rate limit**: default.
- **Request**: `{ collectionId: string /* uuid or urlId */ }`
- **Authorization**: `authorize(user, "readEmailAddress", collection)`. When this fails the response is `404`, as for any unreadable collection.
- **Response 200**:

  ```json
  {
    "data": {
      "collectionId": "uuid",
      "address": "operations-x7k2m9q4ab@in.example.com",
      "enabled": true,
      "owner": { "id": "uuid", "name": "Marco" },
      "ownerAvailable": true
    }
  }
  ```

  - `owner` and `ownerAvailable` are present only when the user has `manageEmail`.
  - `ownerAvailable: false` drives the "regenerate to make a current manager the owner" prompt (edge case: address owner lost access).
  - When the collection has no active address, the response is `{ "data": { "collectionId": "uuid", "address": null, "enabled": false } }`.
- After a slug is loaded, `collection.id` is used for every later query (AGENTS.md).

## `collectionEmailAddresses.create` (turn on)

- **Auth**: `auth({ type: [AuthenticationType.APP] })`. Managing an inbound credential is restricted to app sessions, following the same reasoning AGENTS.md applies to account-credential routes.
- **Rate limit**: `TenPerMinute`.
- **Transaction**: `transaction()`.
- **Request**: `{ collectionId: string }`
- **Authorization**: `manageEmail` on the collection.
- **Behavior**:
  - If an active address exists, it is returned unchanged (idempotent).
  - Otherwise a new row is created with `ownerId = user.id` and the event `collection_email_addresses.create` is emitted.
- **Response 200**: same shape as `info`.
- **Errors**: `404` when the collection is unreadable, `403` without `manageEmail`, `400` for personal or archived collections.

## `collectionEmailAddresses.regenerate`

- **Auth, rate limit and transaction**: same as `create`.
- **Request**: `{ collectionId: string }`
- **Authorization**: `manageEmail`.
- **Behavior**: Locks and retires the active row, then creates a new row with a fresh token and `ownerId = user.id`. Emits `collection_email_addresses.regenerate`. The old address stops filing at commit (FR-002).
- **Response 200**: same shape as `info`, with the new address.
- **Errors**: `400` when no address is active.

## `collectionEmailAddresses.delete` (turn off)

- **Auth, rate limit and transaction**: same as `create`.
- **Request**: `{ collectionId: string }`
- **Authorization**: `manageEmail`.
- **Behavior**: Retires the active row and emits `collection_email_addresses.delete`. It is idempotent when no address is active.
- **Response 200**: `{ "success": true }`

## `inboundMessages.list` (delivery log)

- **Auth**: `auth()`.
- **Pagination**: `pagination()`, with a maximum `limit` of 100.
- **Request**: `{ collectionId: string, offset?: number, limit?: number }`
- **Authorization**: `manageEmail` on the collection (FR-004). Members, viewers and guests get `403`.
- **Behavior**: Returns rows for all of the collection's addresses, current and retired, with `kind = collection` and `createdAt ≥ now − 30d`, ordered by `createdAt DESC`.
- **Response 200**:

  ```json
  {
    "data": [
      {
        "id": "uuid",
        "receivedAt": "2027-01-04T09:12:44.000Z",
        "from": { "address": "dana@example.com", "name": "Dana Ruiz" },
        "subject": "Fwd: Price change for nitrile gloves",
        "outcome": "filed | added_to_page | unknown_sender | address_turned_off | failed",
        "reason": "rate_limited | too_large | ... | null",
        "authResults": { "spf": "pass", "dkim": "pass", "dmarc": "pass", "verified": true },
        "addressRetired": false,
        "document": { "id": "uuid", "title": "…", "url": "/doc/…" }
      }
    ],
    "pagination": { "offset": 0, "limit": 25, "nextPath": "…" }
  }
  ```

  - `document` is `null` unless the viewer can `read` it.
  - `targetPage`, `actorId`, `senderId` and the original message are never included.

## `documentEmailSources.original` (View original message)

Registered in core routes (`server/routes/api/documentEmailSources/`) because the document UI depends on it.

- **Methods**: `GET` and `POST`. `GET` lets it work as a link.
- **Auth**: `auth()`. Unauthenticated requests get `401` (FR-009).
- **Request**: `{ id: string /* DocumentEmailSource id */ }` in the query or body.
- **Authorization**: Load the source, then its document with `Document.findByPk(documentId, { userId })`, then `authorize(user, "read", document)`. A missing source or an unauthorized user gets `404`.
- **Response 302**: `Location` is `FileStorage.getSignedUrl(originalKey, 60)`, with `Cache-Control: no-store` and `Content-Disposition` set to attachment, filename `original.eml`.

## `teams.update` (existing, extended)

- `preferences.inboundEmail: boolean` is accepted for admins through the existing `TeamPreference` handling.

## Policies exposed to the client

The collection policy serialization (`presentPolicies`) gains:

- `readEmailAddress`
- `manageEmail`

The client uses `manageEmail` to show **⋯ → Email to collection**. It uses `readEmailAddress` together with a successful `info` call to show **Copy email address** and the Overview footer.

## Events (FR-032)

| Event name | Emitted by | `collectionId` | `data` |
|---|---|---|---|
| `collection_email_addresses.create` | `create` | ✓ | `{}` |
| `collection_email_addresses.regenerate` | `regenerate` | ✓ | `{ previousId }` |
| `collection_email_addresses.delete` | `delete` | ✓ | `{}` |

None of these events includes the token or the address in `data` or `changes`. The model marks `token` with `@SkipChangeset`.

Document, revision and comment events created by email processing carry `authType: "email"` (FR-029).
