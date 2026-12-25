# Contract: Public HTTP and pages

Route handlers live in `apps/web/app/api/session-packs/`. All check the instance flag, validate with Zod, apply rate limits (FR-012), and return generic bodies where existence must not leak. The body is read only through the validated schema, never trusted for price or currency.

## Pages

| Route | Purpose |
|-------|---------|
| `/packs/[user]/[slug]` | Sales page: details, covered event types grouped by host. 404 if archived or flag off. |
| `/packs/manage/[token]` | Manage page: balance, expiry, members, past and upcoming sessions, covered event types with "Book with pack". Members add/remove only for the buyer's link. |
| Public profile page | Lists the host's non-archived packs. |

## Endpoints

| Method and path | Body | Response | Notes |
|-----------------|------|----------|-------|
| `POST /api/session-packs/checkout` | `{ packId, name, email }` | `{ checkoutUrl }` | Creates a PENDING_PAYMENT purchase. Price, currency and app come from the pack. Refuses on per-email limit, archived pack, or no bookable event type. |
| `POST /api/session-packs/proof/request` | `{ email }` | `202 {}` always | Sends a code only if packs exist for the address |
| `POST /api/session-packs/proof/verify` | `{ email, code }` | `204` and sets the signed cookie, or a generic `400` | Attempt-limited |
| `POST /api/session-packs/lookup` | `{ email, eventTypeId }` | `{ packs: [...] }` | Returns packs only if the cookie proves the email. Otherwise exactly `{ packs: [] }`. Never differs by existence (SC-005). |
| `POST /api/session-packs/recover` | `{ email }` | `202 {}` always | Emails a rotated link to the buyer address |
| `POST /api/session-packs/members` | `{ token, action: "add" \| "remove", name?, email }` | updated members | Buyer link only. Max 5. |
| Payment app confirmation endpoints | app-specific | `200` | Verify signatures, call the registered activation callback. Idempotent. |

`lookup` pack shape: `{ purchaseUid, title, sessionsLeft, expiresAt, upcoming: [{ bookingUid, startTime, eventTypeTitle, hostName }] }`. The purchase uid is the handle the client later names when booking.
