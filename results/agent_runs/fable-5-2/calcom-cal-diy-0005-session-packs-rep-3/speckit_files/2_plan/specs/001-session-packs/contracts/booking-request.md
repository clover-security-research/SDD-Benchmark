# Contract: booking with a pack

Extends the existing booking endpoints `POST /api/book/event` and `POST /api/book/recurring-event`. Nothing changes for requests that do not carry the new field.

## Request

One optional field is added to the booking body schema (`packages/features/bookings/lib/bookingCreateBodySchema.ts`):

| Field | Type | Meaning |
|---|---|---|
| `packPurchaseUid` | `string` (uuid), optional | "Please pay for this booking with this purchase." A request, not a claim |

For a recurring series every occurrence must carry the same `packPurchaseUid` or none; a mix is refused.

No other client value influences pack handling. In particular `metadata`, `responses`, cookies set by scripts and query parameters are ignored for this purpose (FR-027).

## Server-resolved context

The API route builds `bookingMeta.provenEmails: string[]` from:

1. the signed-in user's verified primary and verified secondary emails,
2. unexpired `PackEmailProof` rows for the `cal_pack_proof` cookie or `x-cal-pack-proof` header token.

Callers that do not go through these routes (API v1, API v2, Platform) pass nothing, so a `packPurchaseUid` there is always refused.

## Decision table

Evaluated by `PackBookingAuthorizer`, then enforced again by the conditional update inside the booking transaction.

| Condition (all must hold) | Requirement |
|---|---|
| `session-packs` switch is on | FR-049 |
| Purchase exists, `status = ACTIVE`, not expired | FR-024 |
| Event type has an `OWN`/`APPROVED` coverage row for the purchase's pack and is not hidden | FR-007, FR-024 |
| Booker email (normalised) ∈ `provenEmails` | FR-020 |
| Booker email is the buyer email or a current member email | FR-017 |
| `sessionsUsed + needed ≤ sessionsTotal` (needed = 1, or the number of occurrences) | FR-026, FR-030 |

Any failure ⇒ HTTP `400`, body message `pack_cannot_be_used` (rendered as "This pack can't be used for this booking."). The same response for every cause. No booking, attendee, seat, calendar event, email or webhook is produced.

**Reschedules** (`rescheduleUid` present): the pack is decided from the original booking's redemption, not from `packPurchaseUid` and not from purchase status or expiry (FR-036). The booker does not need a proven email to reschedule; the existing reschedule authorisation applies. See research R7 for the uncovered-event-type and returned-session cases.

## Effects on success

- The event type's price is treated as 0 for this booking: no payment step, no `Payment` row, no `BOOKING_PAYMENT_INITIATED`.
- `Booking.paid = true`; one `PackRedemption` is `IN_USE` for the booking (or seat). Both commit in one transaction or neither does (FR-025).
- Requires-confirmation, booker email verification, limits, minimum notice and seat rules are those of the event type, unchanged (FR-028).
- If a later step in the request fails in a way that removes or cancels the booking, the session is returned (`BOOKING_FAILED`).

## Response additions

The booking response gains:

```ts
packPayment?: { purchaseUid: string; packTitle: string; sessionsLeft: number }
```

`sessionsLeft` is included because the caller has just proven a holder email. The manage link is never part of an API response.

## Booking read models

- Host bookings list and booking details: `packPayment?: { packTitle: string }` on each booking the caller may already see ("Paid with pack"). Derived from `PackRedemption`; no balance, no holder data (FR-032, FR-045).
- Booking confirmation page (`/booking/[uid]`): pack title for everyone who can open the page; sessions left only when the viewer's proven emails include a holder email of the purchase.

## Webhooks

`BOOKING_CREATED`, `BOOKING_REQUESTED`, `BOOKING_RESCHEDULED` payloads for pack bookings include `packPayment: { purchaseUid, packTitle }`. No new triggers. The uid grants no access (FR-052).
