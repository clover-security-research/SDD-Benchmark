# Contract: Authenticated RPC API

All endpoints are `POST /api/<method>` with JSON bodies, validated by zod schemas (`schema.ts`) through the `validate` middleware, wrapped in `transaction()` for writes, and responding `{ data, policies? }` through presenters. Authentication: `auth({ type: AuthenticationType.APP })` for mutations (API keys may not change inbound addresses), `auth()` for reads. All endpoints return `404` when `isConfigured()` is false or the team has the feature off, so the UI can hide the feature without revealing configuration details.

Rate limits use the existing `rateLimiter(RateLimiterStrategy.…)` middleware.

---

## `emailAddresses.info`

Return the collection's active address.

- **Auth**: `auth()`; `authorize(user, "read", collection)`. A collection the user cannot read returns `404` (same as a missing collection; FR-005, US2-3).
- **Body**: `{ collectionId: string /* uuid or urlId/slug */ }`. After loading, `collection.id` is used for queries (repo rule).
- **200**:

```json
{
  "data": {
    "id": "uuid",
    "collectionId": "uuid",
    "address": "operations-k3j9x0p2qa@in.example.com",
    "createdAt": "ISO",
    "lastReceivedAt": "ISO | null",
    "owner": { "id": "uuid", "name": "string" },
    "ownerNeedsReplacement": false
  },
  "policies": [{ "id": "uuid", "abilities": { "read": true, "update": false } }]
}
```

`owner` and `ownerNeedsReplacement` are only present when the user can `update` (manage) the collection.
- **200 with `data: null`**: readable collection with no active address.

## `emailAddresses.create`

Turn email on (FR-001).

- **Auth**: `auth({ type: APP })`; `authorize(user, "update", collection)` (Manage or workspace admin).
- **Rate limit**: `TenPerMinute`.
- **Body**: `{ collectionId: string }`.
- **Behaviour**: Locks the collection row (`LOCK.NO_KEY_UPDATE`), fails `400 ValidationError("Email is already on for this collection")` if an active address exists, otherwise inserts with `createdById = user.id`. Emits `collections.email_enabled`.
- **200**: same shape as `emailAddresses.info`.

## `emailAddresses.regenerate`

Replace the token (FR-003). The caller becomes the owner.

- **Auth**: as `create`.
- **Body**: `{ collectionId: string }`.
- **Behaviour**: In one transaction: disable current row (`regenerated`), insert a new row. Emits `collections.email_regenerated`. `404` if no active address.
- **200**: new address.

## `emailAddresses.delete`

Turn email off (FR-004).

- **Auth**: as `create`.
- **Body**: `{ collectionId: string }`.
- **Behaviour**: disable current row (`turned_off`). Emits `collections.email_disabled`.
- **200**: `{ "success": true }`.

## `inboundEmails.list`

Delivery log for a collection (FR-039).

- **Auth**: `auth()`; `authorize(user, "update", collection)`; otherwise `403` (US5-2) — or `404` when the user cannot read the collection.
- **Pagination**: standard `pagination()` middleware (`offset`, `limit` ≤ 100).
- **Body**: `{ collectionId: string, status?: InboundEmailStatus }`.
- **Query**: `kind = "collection"`, `collectionId = collection.id`, `createdAt >= now - 30 days`, ordered `createdAt DESC`.
- **200**:

```json
{
  "pagination": { "offset": 0, "limit": 25, "nextPath": "..." },
  "data": [
    {
      "id": "uuid",
      "createdAt": "ISO",
      "fromAddress": "dana@example.com",
      "fromName": "Dana Ruiz",
      "subject": "Fwd: Price change for nitrile gloves",
      "status": "filed | appended | dropped | failed | received",
      "reason": "unknown_sender | … | null",
      "mailChecks": { "spf": "pass", "dkim": "pass", "dmarc": "pass", "verified": true, "verifiedBy": "dmarc" },
      "address": "operations-k3j9x0p2qa@in.example.com",
      "document": { "id": "uuid", "title": "string", "url": "/doc/..." }
    }
  ]
}
```

`document` is `null` unless `can(user, "read", document)` (US5-4). `reasonDetail` is never exposed.

## Team preference updates (existing endpoint)

`teams.update` accepts `preferences.emailIn: boolean` and `preferences.emailTrustedRelays: string[]` (admin only, existing authorization). Validation: each relay is a lowercase hostname, max 20 entries.

## Auth payload addition (existing endpoint)

`auth.info` → `data.team.inboundEmailAvailable: boolean` = `isConfigured() && team.preferences.emailIn && (!isCloudHosted || team.flags.emailIn)`. The client hides all email UI when false (US6-1).

## Presenter addition (existing)

`presentDocument` includes `sourceMetadata.email` as `{ senderName, senderEmail?, originalAttachmentId? }` — `senderEmail` only when the viewer may read it.

## Policies

New `server/policies/collectionEmailAddress.ts`:

| Ability | Rule |
|---|---|
| `read` (CollectionEmailAddress) | `can(user, "read", address.collection)` and team match |
| `update` / `delete` (CollectionEmailAddress) | `can(user, "update", address.collection)` |
| `createEmailAddress` (Collection) | `can(user, "update", collection)` and `inboundEmailAvailable` |
| `readInboundEmails` (Collection) | `can(user, "update", collection)` |
