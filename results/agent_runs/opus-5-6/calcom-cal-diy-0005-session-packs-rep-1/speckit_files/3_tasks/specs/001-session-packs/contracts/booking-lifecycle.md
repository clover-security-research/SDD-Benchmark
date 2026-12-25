# Contract: Packs and the Booking Lifecycle

How existing booking code calls the pack services. The booking code never touches pack tables.

## Services

```ts
// Filled only by apps/web/pages/api/book/{event,recurring-event}.ts
type PackSelection = {
  purchaseUid: string;
  browserToken: string | null; // from the cookie
  sessionUserId: number | null;
};

type PackClaim =
  | { kind: "none"; originalHasRedemption: boolean }
  | { kind: "spend"; purchaseId: number; bookedByEmail: string }
  | { kind: "held"; redemptionId: number }
  | { kind: "carry"; redemptionId: number };

interface PackRedemptionService {
  resolveClaim(input): Promise<PackClaim>;
  applyClaim(tx, claim, { bookingId, seatReferenceUid?, ... }): Promise<void>;
  holdForSeries(input): Promise<{ redemptionIds: number[]; holdGroupUid: string }>;
  releaseHolds(holdGroupUid): Promise<void>;
  release(input: { bookingIds: number[] } | { seatReferenceUid: string }, actor): Promise<void>;
  moveSeats(tx, input: { seatReferenceUids: string[]; toBookingId: number }): Promise<void>;
}
```

## Resolving a claim

First match wins. `original` is the booking or seat being rescheduled.

| # | Situation | Result |
|---|---|---|
| 1 | Dry run | `none` |
| 2 | `original` has a `USED` session, has not started, and the event type is the same or covered | `carry`. No proof needed; expiry, closure and the switch are ignored. |
| 3 | As 2, but the new event type is neither the same nor covered | Refuse |
| 4 | Pack selected, and `original` was paid with money | Refuse |
| 5 | Pack selected | Check FR-019, then `spend` or `held`; otherwise refuse |
| 6 | Otherwise | `none` |

Refusals are HTTP 400 with the error code `pack_cannot_be_used`, shown as "This pack can't be used for this booking." The reason is logged, never returned.

FR-019 checks for `spend`: switch on; coverage approved; purchase active, unexpired and with a session left; the booking email is the buyer or a current member; that same email is proven. `applyClaim` repeats the purchase conditions atomically and re-reads coverage and membership in the transaction, so a withdrawal or removal in between is respected.

## Effect on booking creation

| Claim | Price used | `Booking.paid` (non-seated) | In the creating transaction |
|---|---|---|---|
| `none`, original has no redemption | Event type's | As today | Nothing |
| `none`, original has a redemption | Event type's | `false`; payment is required if priced | Nothing |
| `spend` | 0 | `true` | Take one session, add `USED` |
| `held` | 0 | `true` | `HELD → USED` |
| `carry` | 0 | `true` | `USED → MOVED`, add new `USED` |

For seated bookings `Booking.paid` is left alone. For the first seat, the seat reference is generated before the booking so that the redemption can store it.

## Series (`RecurringBookingService`)

1. If a pack is selected: refuse when `rescheduleUid` is set on a series of more than one, or when occurrences differ in event type or email.
2. `holdForSeries` takes all sessions, or refuses with nothing booked.
3. Pass occurrence *i* the hold at index *i*, covering both the round-robin first slot and the loop.
4. `finally`: `releaseHolds`. If an occurrence fails part-way, bookings already created stand, as today, and unused sessions return.

## Where sessions are returned or moved

`release` returns a session only if the booking has not started. It is called immediately after the status change and before calendar, email or webhook calls.

Paths are under `packages/features/bookings/lib` unless stated.

| Path | File | Call |
|---|---|---|
| Cancel booking, series, or remaining occurrences (web, API v2, calendar sync) | `handleCancelBooking.ts` | `release` for every booking cancelled |
| Cancel one seat | `handleSeats/cancel/cancelAttendeeSeat.ts` | `release` by seat |
| Host rejects, one or a series (web, email link, API v2) | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` | `release` |
| Host confirms | same | Refuse if there are redemptions but none is `USED` |
| Request reschedule | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` | `release` |
| Reschedule | `handleNewBooking/createBooking.ts` | `applyClaim(carry)` |
| Attendee moves seat to an existing slot | `handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` | `moveSeats`, in its transaction |
| Attendee moves seat to an empty slot | same, then `createBooking.ts` | `carry` resolved **before** `handleSeats` deletes the old seat; `release` by seat if creation fails |
| Host moves a whole seated booking | `handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` | Update the copied start time only |
| Host merges two seated bookings | `handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` | `moveSeats` for moved seats; `release` for duplicates |
| Last seat leaves | `handleSeats/lib/lastAttendeeDeleteBooking.ts` | **None**: the seat was moved |
| Attendee removed | `packages/features/bookings/services/BookingAttendeesRemoveService.ts` | `release` by seat, if they had one |
| Payment app removed | `packages/features/credentials/handleDeleteCredential.ts` | `release` |
| Connected apps cancel | `packages/app-store/{vital,wipemycalother}/lib/reschedule.ts` | `release` |
| HitPay payment abandoned | `packages/app-store/hitpay/api/callback.ts`, `packages/app-store/hitpay/lib/PaymentService.ts` | `release` (the booking may hold pack seats) |
| Anything missed | Scheduled job | Reconciliation, logged as an error |

Any new code that cancels or rejects a booking must be added here.

## What stays unchanged

Requires confirmation, email verification, limits, notice, seat limits and cancel or reschedule restrictions run exactly as before. Bookings without packs must behave identically; existing booking tests must pass with their assertions unmodified. Test setup may change only to supply the new dependency.
