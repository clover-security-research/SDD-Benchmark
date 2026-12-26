# Contract: Booking integration

How the pack services connect to the existing booking code. See [research R5–R7](../research.md#r5-setting-sessions-aside) for the reasons.

## Request

`bookingCreateBodySchema` gains one optional field:

```ts
packPurchaseUid: z.string().optional()
```

It is a **selection**, not evidence. `CreateBookingMeta` gains two fields that only server code can set:

```ts
packAccess?: { deviceTokenHash: string | null; userId: number | null }
packHoldId?: number // set only by RecurringBookingService
```

`/api/book/event` and `/api/book/recurring-event` build `packAccess` from the cookie and session, and check `Origin` when `packPurchaseUid` is present. They must never copy these two fields from the body. Callers that pass no `packAccess`, such as API v2, can carry a session over but cannot start a new pack booking.

## Error

There is one error for every failed check: `ErrorCode.PackCannotBeUsed`, HTTP 400, translated as "This pack can't be used for this booking." The specific reason is logged on the server without email addresses.

## Services (`packages/features/session-packs/services/`)

```ts
type PackFunding =
  | { kind: "NONE" }
  | { kind: "NEW"; purchaseId: number; email: string }
  | { kind: "HELD"; redemptionId: number }
  | { kind: "CARRY_OVER"; redemptionId: number; fromBookingId: number };

interface PackBookingService {
  /** Decides before any side effect. Throws PackCannotBeUsed. */
  resolveFunding(input: ResolveFundingInput): Promise<PackFunding>;
  /** Runs inside the transaction that creates the booking or seat. */
  applyFunding(tx: PrismaTransaction, funding: PackFunding, target: BookingTarget): Promise<void>;
  /** Reserves a whole series, all or nothing. */
  holdSeries(input: HoldSeriesInput): Promise<{ holdIds: number[] }>;
  releaseHolds(holdIds: number[]): Promise<void>;
}

interface PackRedemptionService {
  releaseForBookings(input: { bookingIds: number[]; actor: PackActor; tx?: PrismaTransaction }): Promise<void>;
  releaseSeat(input: { seatReferenceUid: string; actor: PackActor; tx?: PrismaTransaction }): Promise<void>;
  moveSeat(tx: PrismaTransaction, input: MoveSeatInput): Promise<void>;
}
```

`applyFunding` repeats the status, expiry, balance, coverage and membership checks in SQL. `resolveFunding` alone is not enough, because something can change between the two calls.

## Changes in `RegularBookingService`

1. After `bookingData` is parsed and the original booking is loaded, call `resolveFunding`.
2. If `kind` is not `NONE`, use a copy of `paymentAppData` with `price: 0` for all later decisions. Webhook price fields keep the event type's real price.
3. Skip the event type's booker code if the same address is proven. Host confirmation, limits, notice, seats, authentication and blocklists still apply.
4. Use the "return the existing pending booking" shortcut only if that booking is held by the same purchase.
5. Pass `funding` to `createBooking`, which calls `applyFunding` in its existing transaction after `tx.booking.create`.
6. For seats, pass `funding` to `handleSeats`. `addSeatToBooking` calls `applyFunding` in its transaction. Require `seatedBooking.eventTypeId === eventType.id`.
7. Generate the first seat's `referenceUid` before `createBooking`, so the redemption is stored with it.
8. Release an unused hold in `finally`.

With `kind: "NONE"` the behaviour is unchanged.

## Series

`RecurringBookingService` reserves `data.length` sessions before its first booking. It refuses the series if occurrences differ in event type, email or pack, or if any has a `rescheduleUid`. The browser's `recurringCount` is not used for this.

## Response and webhooks

- The booking response gains `paidWithPack: true` for the person who booked. The title and balance come from a separate, proven lookup.
- `BOOKING_CREATED`, `BOOKING_RESCHEDULED` and `BOOKING_REQUESTED` payloads gain an optional top-level `packPurchaseUid`. No trigger or existing field changes.
- The Bookings list adds `paidWithPack: { title } | null`, loaded in one query for the page. It is null unless the user hosts the booking or made it with their own email.
