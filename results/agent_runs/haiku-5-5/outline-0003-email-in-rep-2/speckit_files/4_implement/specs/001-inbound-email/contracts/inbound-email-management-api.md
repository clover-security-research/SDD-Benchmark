# Contract: Inbound Email Management API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

These are the RPC-style API actions used by the web client for collection addresses, the delivery log, and original-message access. They follow the repository's `resource.action` naming under `/api/`, use the standard `auth()` middleware and `validate()` schemas, and return results through presenters.

## Common rules

- All actions require an authenticated user. Responses use the standard `{ data, policies }` envelope from `apiResponse()`.
- Every action first checks that the feature is available for the instance and workspace (environment configuration, rollout allowlist, and `TeamPreference.InboundEmail`). When unavailable, it returns `404` so the feature is not visible (spec User Story 7).
- Authorization uses the cancan policies in `server/policies/`. Failures return `403`. A user who cannot see the collection gets `404` so the collection's existence is not disclosed (FR-005, User Story 1 scenario 5).
- Collection identifiers may be a UUID or a collection `urlId`. After loading, the loaded model's `id` is used for all subsequent queries and writes (AGENTS.md rule).
- Rate limiting: `rateLimiter(RateLimiterStrategy.TwentyFivePerMinute)` on write actions.

## inboundEmailAddresses.info

Returns the collection's active address, if any. Visible to anyone who can read the collection (FR-005).

**Request**: `{ "collectionId": string }`

**Response `data`**:

```json
{
  "collectionId": "uuid",
  "enabled": true,
  "address": "marketing-notices-abc123xyz0@mail.example.com",
  "lastReceivedAt": "2026-12-24T10:00:00.000Z"
}
```

When email is off: `enabled` is `false` and `address` is `null`.

## inboundEmailAddresses.create

Turns email on for the collection (FR-001). Idempotent: if an active address exists, it is returned unchanged.

**Authorization**: collection managers and workspace admins (`manageUsers` or the equivalent manage ability the collection policy grants; exact ability name confirmed during implementation).

**Request**: `{ "collectionId": string }`

**Response `data`**: same shape as `inboundEmailAddresses.info`.

**Errors**: `403` if the caller cannot manage the collection; `404` if the feature is unavailable; `400` if the collection is archived or deleted (mail to it would be dropped, spec edge case).

## inboundEmailAddresses.regenerate

Creates a new token and retires the previous address immediately (FR-003).

**Authorization**: same as `create`.

**Request**: `{ "collectionId": string }`

**Response `data`**: the new address, same shape as `info`.

**Side effects**: the previous row is retired with `retiredAt`. Mail to the old address is dropped from that moment and logged as `Address turned off` (spec User Story 6 scenario 3).

## inboundEmailAddresses.delete

Turns email off (FR-004). Retires the active row; subsequent mail to the address is dropped.

**Authorization**: same as `create`.

**Request**: `{ "collectionId": string }`

**Response `data`**: `{ "collectionId": string, "enabled": false, "address": null }`

## inboundMessages.list

Returns the delivery log for a collection (User Story 6, FR-037, FR-038). Entries from the last 30 days only.

**Authorization**: collection managers and workspace admins. Viewers and non-members are denied (`403` for viewers who can see the collection; `404` for users who cannot).

**Request**:

```json
{
  "collectionId": "uuid",
  "limit": 25,
  "offset": 0
}
```

`limit` is capped at 100. Results are ordered by `receivedAt` descending.

**Response `data`** (each item):

```json
{
  "id": "uuid",
  "receivedAt": "2026-12-24T10:00:00.000Z",
  "purpose": "new",
  "sender": "dana@example.com",
  "senderName": "Dana",
  "subject": "Fwd: Price change for nitrile gloves",
  "outcome": "Filed",
  "reason": null,
  "mailChecks": { "spf": "pass", "dkim": "pass", "dmarc": "fail" },
  "documentUrl": "/doc/price-change-for-nitrile-gloves-AbC123xyz0",
  "commentUrl": null
}
```

`documentUrl` and `commentUrl` are present only when the result exists and the caller can still read it. `sender` is shown to managers and admins only (they already see the collection's mail). Unknown senders show the raw `From` value.

## documents.inboundEmailOriginal

Streams the stored original message for a page (FR-014, SC-007). Not a page attachment and not publicly fetchable.

**Authorization**: the caller must be able to read the page (`read` on the document). Users who cannot read the collection cannot read the original.

**Request**: `{ "id": string }` where `id` is the page UUID or URL id

**Response**: `200` with `Content-Type: message/rfc822` and `Content-Disposition: attachment; filename="<safe-name>.eml"`. `404` when no original exists or the caller cannot read the page.

**Headers**: `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`.

## Errors

Standard error responses from `server/errors.ts`. No response includes the signing key, raw headers, message bodies, or the existence of a page the caller cannot read (FR-019).
