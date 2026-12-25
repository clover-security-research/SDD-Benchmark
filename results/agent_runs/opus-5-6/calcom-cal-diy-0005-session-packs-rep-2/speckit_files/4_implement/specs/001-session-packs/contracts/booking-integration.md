# Contract: Booking integration

## Request

`POST /api/book/event` accepts one optional field, `sessionPackPurchaseUid`. For `POST /api/book/recurring-event` it is on every element and must be the same on all of them.

Both routes:

1. Remove the field from the body, along with any `metadata.packPurchaseId`.
2. Resolve proof from the cookie, the `x-cal-pack-proof` header or the session.
3. Pass the result in `bookingMeta`:

```ts
sessionPack?: { purchaseUid: string | null; proof: ProofContext };
```

`ProofContext` is also used to satisfy `requiresBookerEmailVerification` when a code-based proof exists for the booking email. API v2 never sets `sessionPack`, but its reschedules and cancellations go through the same service and carry over or return sessions. `metadata.packPurchaseId` is also stripped inside `RegularBookingService`, so this holds for every caller.

## Refusal

Every failed check gives the same response: HTTP 400, message key `session_pack_not_usable` ("This pack can't be used for this booking."). The real reason goes only to the server log, without the email. No booking is created, no payment is started and no session is used.

## SessionPackBookingService

```ts
resolveCoverage(input): Promise<Coverage>;
attach(tx, coverage, target): Promise<void>;
release(coverage): Promise<void>;          // finally; safe to repeat
returnSessions(input): Promise<void>;      // safe to repeat
moveSeats(tx, input): Promise<void>;

type Coverage =
  | { kind: "none"; originalUsedPack: boolean }
  | { kind: "reserved"; reservationKey: string; purchaseUid: string }
  | { kind: "carried_over"; claimKey: string; purchaseUid: string };
```

### `resolveCoverage`

| Situation | Result |
|---|---|
| Dry run | `none` |
| New booking without a pack | `none` |
| New booking with a pack | Run all checks and reserve, or refuse |
| Reschedule; original holds a session; start in the future | Claim it: `carried_over` |
| – to another event type | Also requires that it is covered and approved, or refuse |
| – by someone other than the organizer, with another email | Refuse |
| – already claimed by another request | Refuse |
| Reschedule; session returned, or start has passed; no pack selected | `none`, with `originalUsedPack: true`, so the new booking is unpaid |
| Reschedule; session returned, or start has passed; pack selected | Same as a new booking with a pack |
| Reschedule of a booking already paid another way, with a pack | Refuse |

Checks when reserving, all under the purchase lock: flag on; purchase active, unexpired and with enough sessions; event type covered and approved; booking email belongs to the holder or a current member; and proof exists for that email (a link proof only for its own purchase). Carry-over does not check the flag, expiry, closure or approval when the event type is unchanged (FR-035).

### `attach`

Runs inside the transaction that creates the booking (`saveBooking`) or seat (`addSeatToBooking`). It fails, rolling that transaction back, if the reservation or claim is no longer valid, or if the booking's event type or email differs from the one checked. For a reschedule it runs **before** the original booking is set to cancelled.

### Effect on the booking flow

- With coverage: effective price is 0, `paid` is true, no `Payment` row, no payment webhook.
- With `originalUsedPack` and no coverage: `paid` is false and normal payment applies.
- A recurring request reserves all its occurrences once, in `RecurringBookingService`; each occurrence attaches one.
- For the first seat, the seat reference is generated before the booking is created so that `attach` can store it.

### `returnSessions`

Input: booking ids or a seat reference, a reason and the actor. Returns only `HELD` sessions whose `sessionStartsAt` is in the future. Purchases are locked in id order. Called by the routes in [research R6](../research.md#r6-returning-and-carrying-over-sessions), after the status change and before emails.

A failure here must not undo a cancellation. It is logged, and the reconciler returns the session.

## API v2 wiring

API v2 builds the booking services with NestJS. `SessionPackBookingService` and its repositories are exported from `packages/platform/libraries/bookings.ts` and provided in `apps/api/v2/src/lib/`. The dependency is required, not optional, so a missing provider is a type error and not a lost session.

## Webhooks

`BOOKING_CREATED` payloads for pack bookings include `metadata.packPurchaseId`: direct bookings, seats, and bookings confirmed later. No other payload changes and no new triggers.

## Booking list

`viewer.bookings.get` adds `paidWithPack: boolean`. It never includes the pack, holder or balance (FR-041).
