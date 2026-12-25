# Contract: Booking flow integration

## Request

`bookingCreateBodySchema` gains an optional field, so existing clients are unaffected:

```ts
sessionPack?: { purchaseUid: string }
```

Recurring requests carry the same field once for the whole series.

## Server rules (FR-015–FR-019)

1. Flag off: the field is ignored (booking behaves as without packs).
2. Field present: require email proof for the booker email (cookie or manage-link proof), else refuse.
3. Validate eligibility. On any failure return HTTP 400 with the message `This pack can't be used for this booking.` and spend nothing. The message does not reveal which check failed.
4. Skip the payment step (no `Payment` row), set `paid = true`, keep confirmation, email verification, limits, minimum notice and seats behaviour as configured.
5. Spend inside the booking-creation transaction through `SessionPackRedemptionService.spend` (single or `spendMany` for a series).
6. Post-booking steps (emails, webhooks, calendar) stay outside the transaction, so their failure never undoes the spend.

## Lifecycle hooks

| Event | Action |
|-------|--------|
| Client or host cancel | `returnForBooking` (idempotent) |
| Host rejects an unconfirmed booking | `returnForBooking` |
| Host "Request reschedule" | `returnForBooking` |
| Client reschedule (`rescheduleUid`) | `carryOver(originalBookingId → newBookingId)`, no counter change, and the original's cancellation must NOT also return |
| Booking deleted | Redemption keeps `bookingUid` snapshot, safety-net task returns it |
| Seat cancelled | Return only that seat's redemption |

## Outputs

- Booking page and the host's bookings list show "Paid with pack · N left", from the redemption lookup by booking.
- Booking webhook payloads gain optional `sessionPackPurchaseId` (public uid). No manage link or codes.
