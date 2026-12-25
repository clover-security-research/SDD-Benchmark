# Contract: API methods

All methods are `POST /api/<method>` with JSON, use the standard response envelope, and return 403/404 as existing methods do. Fields and abilities are defined in [data-model.md](../data-model.md).

When the feature is not available for the workspace, the `emailAddresses.*` methods and `inboundMessages.list` return a validation error. `inboundMessages.original` keeps working, because it serves existing pages.

## emailAddresses

Address object: `{ id, collectionId, address, createdAt, lastReceivedAt }`. `lastReceivedAt` is present only for managers. Who created the address is not returned.

| Method | Input | Ability | Result |
|---|---|---|---|
| `emailAddresses.info` | `collectionId` | `readEmailAddress` | The active address, or `data: null` |
| `emailAddresses.create` | `collectionId` | `manageEmailAddress` | The address. If one is already active, returns it unchanged |
| `emailAddresses.regenerate` | `collectionId` | `manageEmailAddress` | The new address. The old one stops at commit. Error if email is off |
| `emailAddresses.delete` | `collectionId` | `manageEmailAddress` | `success: true`. The address stops at commit |

- `collectionId` accepts a slug; the loaded collection's `id` is used afterwards.
- `create` and `regenerate` lock the collection row, so parallel calls leave one active address.
- Writes are limited to 25 per minute.
- Events: `email_addresses.create`, `.regenerate`, `.delete`, with `collectionId`, without the address. They are added to `EventHelper.AUDIT_EVENTS` and to the ignored list in `DeliverWebhookTask`.

## inboundMessages

| Method | Input | Access | Result |
|---|---|---|---|
| `inboundMessages.list` | `collectionId`, `offset`, `limit` | `manageEmailAddress` | Log entries, newest first, at most 30 days old |
| `inboundMessages.original` (`GET` or `POST`) | `id` (email origin id), `download?` | Signed in, and `read` on the page now | The raw message as a stream |
| `inboundMessages.pending` | `id`, `token` | Valid token | `{ subject, receivedAt, address, status }` |
| `inboundMessages.confirm` | `id`, `token` | Valid token | `success: true`, after queueing |
| `inboundMessages.reject` | `id`, `token` | Valid token | `success: true`, after discarding |

**Log entry**: `{ id, createdAt, fromEmail, subject, status, spf, dkim, dmarc, document }`. `document` is `{ id, title, url }`, or `null` when the reader cannot view the page. Nothing else hints that a hidden page exists.

**Original**: headers are in research R13. No session gives 401. Someone who cannot view the page gets 403. A public share grants nothing. Add `original` to `AuthenticationHelper.methodToScope` as `Scope.Read`.

**Pending, confirm, reject**:
- No session is needed or created. An invalid token, unknown id and expired message all give the same 404. An already used link reports that it was already handled.
- Compare tokens with `safeEqual`. Limit to 10 requests per minute.
- `confirm` locks the row, requires `held` and under 7 days, sets `confirmedAt` and `received`, and queues processing after commit.

## Changed methods

| Method | Change |
|---|---|
| `documents.update` | Accepts `allowEmailAdditions`, which requires `updateEmailAdditions`. Someone with that ability but without `update` may send this field alone |
| `documents.info` | Adds `allowEmailAdditions` and `emailOrigins: [{ id, type, createdBy, subject, receivedAt }]` for signed-in readers, never for public shares |
| `team.update` | Accepts the `emailToOutline` preference |
| Team presenter | Adds `inboundEmailAvailable`: configured and, on cloud, flagged. Independent of the preference, so settings can show the switch |
| `attachments.redirect`, `files.get`, MCP `fetch` | Apply the page check to restricted files |

## Normal events from email

`documents.create`, `documents.publish`, `documents.update` and `comments.create` carry `data.source = "email"`. The types in `server/types.ts` are widened. Notifications are sent as usual: existing code skips only `import` and `duplicate`.
