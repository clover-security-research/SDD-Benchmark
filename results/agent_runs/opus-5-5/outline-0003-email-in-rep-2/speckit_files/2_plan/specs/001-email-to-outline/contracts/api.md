# Contract: Authenticated RPC API

**Feature**: `001-email-to-outline` | Data shapes: [../data-model.md](../data-model.md)

All routes follow Outline's RPC conventions: `POST /api/<namespace>.<method>`, JSON body validated by a zod schema (`schema.ts` next to the route), `auth()` middleware, responses `{ data, policies? }`, errors from `server/errors.ts` (`AuthorizationError` → 403, `NotFoundError` → 404, `ValidationError` → 400). Every route returns **404** (not 403) when the user cannot read the target collection/document, so that existence is not revealed. All routes return 404 when `InboundEmailHelper.isEnabled(team)` is false, except where stated.

## Policies (presented in `policies[].abilities`)

| Ability | Model | Rule |
|---|---|---|
| `readEmailAddress` | Collection | `isEnabled(team)` AND `can(user, "read", collection)` AND collection active |
| `manageEmailAddress` | Collection | `isEnabled(team)` AND `can(user, "update", collection)` (collection Manage permission or workspace admin) AND not personal collection |
| `readEmailSources` | Document | `can(user, "read", document)` |
| `manageEmailIn` | Team | `isAvailable(team)` AND user is admin |

---

## `collectionEmailAddresses.info`

Get the active address of a collection (FR-004).

- Auth: `auth()`; authorize `readEmailAddress`.
- Body: `{ collectionId: string /* uuid or urlId slug */ }`. After loading, the collection's canonical `id` is used for all queries.
- 200: `{ data: CollectionEmailAddress | null, policies }`

```jsonc
// CollectionEmailAddress presenter
{
  "id": "uuid",
  "collectionId": "uuid",
  "address": "operations-k7q2m9x4tr@in.getoutline.com",
  "createdAt": "ISO-8601",
  "lastReceivedAt": "ISO-8601 | null",
  "owner": { "id": "uuid", "name": "Marco" } // only included when the caller has manageEmailAddress
}
```

## `collectionEmailAddresses.create`

Turn email on (FR-001). Idempotent: returns the existing active address if any.

- Auth: `auth()`, `transaction()`; authorize `manageEmailAddress`; rate limited (`TenPerMinute`).
- Body: `{ collectionId: string }`
- 200: `{ data: CollectionEmailAddress, policies }`. Event `collections.email_enabled` only when a row was created.

## `collectionEmailAddresses.regenerate`

Replace the token; caller becomes owner (FR-002).

- Auth: `auth()`, `transaction()`; authorize `manageEmailAddress`; rate limited.
- Body: `{ collectionId: string }`
- 200: `{ data: CollectionEmailAddress }` (new). 404 if email is off. Event `collections.email_regenerated`.

## `collectionEmailAddresses.delete`

Turn email off (FR-003).

- Auth: `auth()`, `transaction()`; authorize `manageEmailAddress`.
- Body: `{ collectionId: string }`
- 200: `{ success: true }`. Event `collections.email_disabled`. Idempotent when already off.

## `inboundMessages.list`

Delivery log, last 30 days, current and previous addresses (FR-041).

- Auth: `auth()`; authorize `manageEmailAddress`.
- Body: `{ collectionId: string, offset?: number, limit?: number (≤ 100) }`
- 200: `{ pagination, data: InboundMessageLogEntry[] }`, ordered newest first.

```jsonc
{
  "id": "uuid",
  "receivedAt": "ISO-8601",
  "fromAddress": "dana@example.com",
  "sender": { "id": "uuid", "name": "Dana Ruiz" } | null,
  "actor":  { "id": "uuid", "name": "Marco" } | null,   // differs from sender for viewer mail (Story 5)
  "recipient": "operations-k7q2m9x4tr+xp3k9lmq2a@in.getoutline.com",
  "subject": "Vendor notice",
  "outcome": "filed" | "added_to_page" | "unknown_sender" | "no_access" | "address_turned_off" | "awaiting_confirmation" | "dropped" | "failed",
  "reason": "owner_no_access" | "too_large" | "…" | null,   // never "target_unavailable"
  "checks": { "spf": "pass", "dkim": "fail", "dmarc": "none" },
  "documentId": "uuid | null",
  "documentUrl": "/doc/… | null"   // plain link; permissions apply when followed
}
```

## `inboundMessages.confirmation_info`

Data for the sender confirmation page (FR-024). Available even when the feature has since been turned off (returns 404 then, page shows "no longer available").

- Auth: `auth({ type: AuthenticationType.APP })`.
- Body: `{ id: uuid }`
- 404 unless `inboundMessage.senderId === user.id`.
- 200: `{ data: { id, subject, receivedAt, target: { type: "collection", name } | { type: "thread", documentTitle }, status, expiresAt } }`. Target names are only returned if the user can still read them.

## `inboundMessages.confirm`

- Auth: `auth({ type: AuthenticationType.APP })`, `transaction()`; rate limited (`TenPerMinute`).
- Body: `{ id: uuid, token: string }`
- Atomic consume (research R11). 404 when not the matched user; 400 `ValidationError("This confirmation link has expired or was already used")` when the atomic update matches no row.
- 200: `{ success: true }`; schedules `ProcessInboundMessageTask { inboundMessageId, confirmed: true }` after commit.

## `documents.email_sources`

Provenance for "Sent by … via email" and "View original message" (FR-014).

- Auth: `auth()`; authorize `read` on the document (404 otherwise).
- Body: `{ id: string /* uuid or urlId */ }`
- 200: `{ data: [{ id, kind: "created" | "appended", sender: { id, name } | null, subject, receivedAt, hasOriginal: boolean }] }`. Attachment ids are **not** returned.

## `documents.email_original`

Download the original message (FR-013).

- Methods: `GET` and `POST` (like `attachments.redirect`).
- Auth: `auth()`; authorize `read` on the document of the source (404 otherwise).
- Params: `{ id: uuid /* DocumentEmailSource id */ }`
- 302 to a signed URL (≤ 5 min) with `Content-Disposition: attachment; filename="original.eml"`, `Cache-Control: private, no-store`. Never served inline, never public.

## Changes to existing routes

| Route | Change |
|---|---|
| `attachments.redirect` | When `attachment.contentType === "message/rfc822"` and `attachment.documentId`, require `can(user, "read", document)` → otherwise 404. |
| `files.get` (storage plugin) | Same guard for unsigned requests. |
| `teams.update` | Accepts `preferences.emailIn` (boolean); authorize `manageEmailIn` when changed. |
| `collections.info` / `collections.list` | Unchanged payload; policies include the new abilities. |
