# Contract: Booking API extensions for pack bookings

**Endpoints**: The two existing booking endpoints are extended. No new booking endpoints are added.

- `POST /api/book/event` (`apps/web/pages/api/book/event.ts` → `RegularBookingService.createBooking`)
- `POST /api/book/recurring-event` (`apps/web/pages/api/book/recurring-event.ts` → `RecurringBookingService`)

**Scope**: API v1, API v2 and Platform atoms are out of scope (A-18). Their request schemas do not gain these fields. The handler ignores pack fields unless they arrive through the web booking endpoints above, via the `bookingCreateBodySchema` extension.

## Request body additions (`packages/features/bookings/lib/bookingCreateBodySchema.ts`)

```ts
sessionPackPurchaseUid?: string;  // purchase chosen in "Your sessions"
packAccessToken?: string;         // pack access token (see trpc-public.md)
```

- **Fields must be sent together.** If only one is present, the request is treated as a pack request and refused with `session_pack_cannot_be_used`.
- **Fields are not stored.** They are never copied into `Booking.metadata` or `responses`.
- **Recurring requests.** Every occurrence in the array carries the same two fields. The service reads them from the first item and checks that all items agree.

## Server behaviour

These steps happen in order inside `RegularBookingService.handler` through the injected `SessionPackBookingService` (research R-4).

1. **Resolve and authorise (FR-023, FR-020).** A pack is accepted only if all of the following hold:
   - `session-packs` flag is on
   - token signature valid, `scope` = `session-packs`, not expired
   - `normalize(bookerEmail) === token.sub`
   - token email is the purchase's `buyerEmail` or a current member's email
   - purchase `ACTIVE`, unexpired (now < `expiresAt`), `sessionsLeft ≥ n`
   - `SessionPackCoverage(packId, eventTypeId).status = APPROVED` and event type not hidden

   If any check fails, the request throws `ErrorWithCode(ErrorCode.BadRequest)` with message key `session_pack_cannot_be_used` ("This pack can't be used for this booking."). Nothing is reserved, and the error message is identical for every failure reason (US2-7, Edge).
2. **Price override.** For the rest of the request, the payment app price is treated as `0`. As a result:
   - `getRequiresConfirmationFlags` follows only the event type's `requiresConfirmation` (FR-026, US2-5)
   - `handlePayment` is not called, no `Payment` row is written (FR-025), and `paymentRequired` is false in the response
3. **Existing rules still apply.** All existing validations run unchanged: availability, booking limits, minimum notice, seats capacity, and booker email verification via `verificationCode` (FR-026).
4. **Reserve.** Immediately before `handleSeats(...)`/`createBooking(...)`, `SessionPackRedemptionService.reserve(purchaseId, n, redeemedByEmail)` is called. `n` is 1 here. Recurring requests are reserved once by `RecurringBookingService`, see below. If the conditional UPDATE matches 0 rows, the request throws `session_pack_cannot_be_used` (US2-6).
5. **Persist.** The booking or seat is created with `paid: true`.
6. **Attach.** `attach(reservationId, bookingId, attendeeId)` marks the redemption `USED`.
7. **Release on failure.** If anything between step 4 and step 6 throws, the guard calls `release(reservationId)` and rethrows. The reconciliation cron releases stale `RESERVED` rows older than 15 min as a safety net (FR-024).
8. **Secondary effects (best-effort, FR-027).** These are wrapped in try/catch with `logger.error`:
   - booking emails with the "Paid with pack" block ([emails-and-webhooks.md](./emails-and-webhooks.md))
   - "Pack running low" when `sessionsLeft` becomes exactly 1
   - webhook `sessionPack.purchaseId`

   The `REDEEMED` audit entry is not in this list: it is written in the same transaction as step 6.

### Reschedule (`rescheduleUid` present)

- **Carry-over.** If the original booking holds a `USED` redemption, the new booking gets a carried-over redemption: old row `CARRIED_OVER`, new row `USED` with `carriedOverFromId`, and `sessionsUsed` unchanged (FR-028).
- **No pack fields needed.** The request doesn't need the pack fields. Purchase status, expiry and the flag are not checked (FR-031, A-20). The existing `paid` copy keeps `paid = true`.
- **Sending pack fields anyway.** If a client sends pack fields on a reschedule of a booking that already has a redemption, they are ignored. The session moves; it isn't spent again.

### Recurring (`/api/book/recurring-event`)

- `RecurringBookingService` calls `reserve(purchaseId, N)` **once** before the loop, where `N = occurrences.length`. If it fails, the whole series is refused with `session_pack_cannot_be_used` and no booking is created (FR-030, US7-2).
- Each occurrence's `createBooking` call receives the server-only `packReservation: { reservationId }` and attaches one redemption.
- After the loop, any unattached redemptions in the reservation are released.

### Seats

- Each seat added through `createNewSeat` reserves and attaches its own redemption, bound to the seat's `attendeeId` (FR-032, A-5).
- The first seat of a new seated booking binds to that booking's first attendee.

## Response additions

The response for a successful pack booking adds:

```ts
sessionPack?: {
  purchaseUid: string;
  packTitle: string;
  sessionsLeft: number;  // after this booking
};
```

The success screen uses this to show "Paid with {packTitle} · {sessionsLeft} left" (US2). The field is returned only to the requester who presented the valid token in this request.

## Errors

| HTTP | Message key | When |
|------|-------------|------|
| 400 | `session_pack_cannot_be_used` | Any check in step 1 fails, or the reservation fails (step 4 or recurring reserve) |
| 429 | existing rate-limit error | Rate limit exceeded |

All other errors are the existing booking errors, unchanged.

## Cancellation and other side effects (no API change)

Every existing cancellation path calls `SessionPackRedemptionService.returnForBookings(...)` (research R-7). The cancel request and response contracts don't change:

- `/api/cancel`
- `viewer.bookings.requestReschedule`
- `viewer.bookings.confirm` with `confirmed: false`
- `/api/link`
- `/api/verify-booking-token`
- seat cancel
- credential deletion
- HitPay callbacks
- managed event reassignment
