# Contract: Booking creation with a pack

Applies to the web Booker and embed (tRPC/booking route that feeds `handleNewBooking` / recurring / seats).

## Request additions (all optional, additive)
| Field | Type | Notes |
|---|---|---|
| `packPurchaseUid` | string | the purchase to spend |
| `packProofToken` | string | device token for the booker email (see pack-lookup-and-proof.md) |

Public API v1/v2 and platform atoms: the field is **not** accepted. The shared body schema strips it, and routes outside web and embed pass `allowPacks: false`. This keeps FR-033 and avoids a breaking change.

## Server checks (inside the booking transaction, FR-012)
1. Feature flag is not required (existing purchases keep working), but the purchase must be `ACTIVE`.
2. `expiresAt` null or in the future, now.
3. A `PackEventType` link exists for the event type, the event type is not hidden, and its owner is allowed by `packSharing`.
4. Booker email (lowercase) is the buyer's or a member's, and `packProofToken` is valid for it.
5. Conditional increment of `sessionsUsed` succeeds (affected rows = 1), then a `PackRedemption` row is inserted.
6. Recurring: `occurrences ≤ sessionsLeft` checked up front, and each occurrence claims inside one transaction, so the series is all-or-nothing.
7. Seats: each seat claims with `seatKey`.

Any failure returns the single error `This pack can't be used for this booking.` (code `PackNotUsable`) with no detail about which check failed.

## Effects
- No payment is created, `Booking.paid = true`, `requiresConfirmation` and all other rules still apply.
- After commit: audit entry, running-low check, emails with the "Paid with pack" block. Failures are logged and ignored (FR-019).
- Webhooks: payload unchanged, and the pack purchase is identified through existing metadata (`metadata.packPurchaseUid`). No new trigger.

## Release
`PackRedemptionService.releaseForBookings(ids)` is idempotent and is called on cancel, decline and request-reschedule. Reschedule uses carry-over, not release.
