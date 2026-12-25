# Contract: HTTP endpoints

Endpoints that cannot be tRPC procedures because they set cookies, receive provider notifications, or already exist as HTTP routes. All new routes answer 404 when the `session-packs` flag is off.

## Booking creation (existing routes, extended)

`POST /api/book/event` and `POST /api/book/recurring-event` (`apps/web/pages/api/book/`)

Request body: one new optional field.

| Field | Type | Meaning |
|-------|------|---------|
| `sessionPackPurchaseUid` | string, optional | Pay this booking (each occurrence, for recurring) with a session from this purchase |

Behaviour:

- The route resolves the caller's confirmed emails itself: the signed-in user's verified addresses and the confirmations attached to the `cal_sp_ec` cookie. It passes them to the booking service as `bookingMeta.sessionPackEmailProof`. Nothing in the body can supply or imitate this.
- With the field present, the booking is accepted only if every condition of FR-025 holds for the main booker's email (`responses.email`). Guests are ignored.
- Success: the usual response plus `sessionPack: { packTitle, sessionsLeft }`; the booking has `paid: true`, no payment is created, `paymentUid` is absent.
- Refusal: HTTP 400, message `This pack can't be used for this booking.` for every cause (off, unknown, unpaid, closed, expired, empty, not covered, email not buyer or member, email not confirmed). Nothing is created.
- Recurring: refused as a whole, before anything is created, when the number of occurrences exceeds sessions left. If the pack runs out during the series because of a concurrent booking, the response lists the occurrences that were created and reports the rest as refused.
- Reschedule (`rescheduleUid` present) of a pack booking needs no field and no proof when the session can move (FR-036). When it cannot, the request is handled as a new booking: with the field, under FR-025; without it, under the event type's normal payment.
- Without the field, behaviour is unchanged, and any pack-like keys in `metadata` have no effect.

The API v1/v2 booking schemas do not gain the field; API callers cannot spend packs.

Cancellation, decline and request-reschedule routes keep their contracts. Their only new effect is the session return described in [research.md](../research.md) R2.

## Email confirmation

`POST /api/session-packs/email-confirmation` (`apps/web/app/api/session-packs/email-confirmation/route.ts`)

| | |
|---|---|
| Body | `{ email: string, code: string }` |
| 200 | `{ confirmed: true }` and `Set-Cookie: cal_sp_ec=<random token>; HttpOnly; Secure; SameSite=None; Partitioned; Max-Age=2592000; Path=/` (an existing cookie is reused) |
| 400 | `{ message: "invalid_verification_code" }` |
| 429 | Too many attempts for this email or requester (five failures per 15 minutes) |

The code is the one sent by `publicViewer.sessionPacks.requestEmailCode`. The confirmation lasts 30 days and is not tied to a pack.

`POST /api/session-packs/manage/book` (`apps/web/app/api/session-packs/manage/book/route.ts`)

| | |
|---|---|
| Body (form) | `token`, `email` (the buyer's or a member's), `eventTypeId` |
| 303 | Redirect to the event type's public page with `name`, `email` and `sessionPack=<purchaseUid>` prefilled, and the `cal_sp_ec` cookie carrying a confirmation valid 24 hours **for that purchase only** |
| 404 | Unknown token, email not on the purchase, or event type not covered. Same response for each |

## Payment notifications

`POST /api/session-packs/payment/[app]/webhook` (`apps/web/pages/api/session-packs/payment/[app]/webhook.ts`, raw body)

- `[app]` is `stripepayment` or `paypal` in v1.
- The notification is verified with the provider's mechanism. Unverifiable requests get 400 and change nothing.
- A verified notification is used only to find the `SessionPackPayment` by `externalId`. The service then asks the provider for that payment's state and activates the purchase only if it is paid and amount, currency and receiving account match the stored values.
- Unknown `externalId`: 200 with no effect (the provider may be reporting a booking payment). Repeat of an already-activated payment: 200 with no effect and no second email. Mismatch: 200, logged, purchase stays unpaid.

These endpoints handle pack payments only and do not change the existing booking payment routes.

## Maintenance

`GET /api/cron/session-packs` (`apps/web/app/api/cron/session-packs/route.ts`)

Authorised with `CRON_API_KEY` exactly as the existing cron routes; scheduled hourly in `apps/web/vercel.json`. Idempotent. Response `{ ok: true, removedCheckouts, expiringEmails, returnedLapsed, returnedOrphaned, drift }`.

Reconciliation of a single payment runs as a tasker task (`sessionPackReconcilePayment`, payload `{ purchaseId }`) created at checkout and processed by the existing `/api/tasks/cron`.
