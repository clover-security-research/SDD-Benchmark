# Contract: Booking input, booking outputs and notifications for pack bookings

**Scope**: The only changes to existing booking behaviour. All are additive and optional, so existing clients and payloads keep working (`api-no-breaking-changes`, FR-039).

## 1. Booking create input (web and embed)

`packages/features/bookings/lib/bookingCreateBodySchema.ts` gets one optional field:

```text
sessionPackPurchaseId?: string   // publicId from lookupByEmail; absent means the normal path
```

Behaviour when present (D-7, D-2, FR-016, FR-017):

1. Inside the booking creation transaction, `SessionPackBookingService.claim` is called with `{ publicId, eventTypeId, bookerEmail, seats, recurringCount }`.
2. The claim checks status, expiry, coverage, email match and remaining sessions in the same transaction as the booking insert. Any failure rolls back the booking and returns:
   `BAD_REQUEST`, message: "This pack can't be used for this booking." (FR-017)
3. On success the booking is created with `paid = true` and no `Payment` row (FR-016). The payment step is not shown.
4. The `SessionPackSessionUse` row is written in the same transaction (D-2).

Other rules:
- Event-type settings still apply: confirmation, booker email verification, booking limits, minimum notice, seats (FR-020). A booking that requires confirmation stays pending and keeps its session (edge case).
- Recurring: `recurringCount` is capped at the balance. One claim per occurrence inside one transaction; any failure refuses the series (D-11).
- Seated: one session per seat (FR-022, D-12).
- Covered event types cost nothing extra regardless of their own price (FR-019). Pack bookings never create a payment for the event-type price.

Absent field: the request follows the current code path with no pack logic.

## 2. Booking responses

The booking create response adds an optional `sessionPack` block only when a pack was used:

```text
sessionPack?: {
  packTitle: string
  sessionsLeft: number       // after this booking
  manageUrl?: string         // only if the buyer's email is the recipient; never returned to a non-buyer
}
```

`manageUrl` is returned only in the buyer's own confirmation email, never in the booking response, so a booker who is not the buyer cannot obtain the manage code from the booking response (FR-038).

## 3. Booking emails

- Pack bookings replace the payment block with a "Paid with pack" block showing pack title, sessions left after this booking, and the manage link (FR-035). The manage link is included only in the buyer's copy, not the organizer's or attendees' copies.
- Booking-created notifications identify the purchase used (FR-023): pack title and sessions left.

## 4. Webhooks

The `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads gain an optional `sessionPack` object with `{ packId, purchaseId (publicId), packTitle, sessionsLeft }`. The buyer's manage code and member list are never included. Existing consumers ignore unknown fields.

## 5. Cancellation and reschedule

No new input. Behaviour changes (FR-024..028, D-13, D-14):

| Path | Effect on pack session |
|------|------------------------|
| Client cancels a pack booking | Session returned once, inside the cancel transaction |
| Host cancels | Same |
| Host "Request reschedule" | Session returned once; client may book again with the pack |
| Client reschedules | Use row moved to the new booking with `carriedOver = true`; counter unchanged |
| Repeated cancel | No-op (status transition guard) |
| Seat cancel (seated event) | Returns the seat's session once |
| Expiry | No effect on existing bookings (FR-028) |

## Compatibility

- Adding an optional input field and optional response and webhook fields is non-breaking.
- No change to any existing booking status, column or payment record (FR-039).
