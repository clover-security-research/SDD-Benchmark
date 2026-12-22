# Contract: Booking flow integration

This contract describes how the existing booking pipeline is extended. Every change is additive and optional, so existing callers (web Booker, embed, API v1, API v2) are unaffected (`api-no-breaking-changes`).

## 1. Booking request body

File: `packages/features/bookings/lib/bookingCreateBodySchema.ts`

```text
+ sessionPackPurchaseUid?: string   // purchase to spend a session from
+ sessionPackToken?: string         // pack access token from viewer.public.sessionPacks.verifyEmail
```

The same two fields are added to the recurring booking input. They are not exposed in API v2 DTOs (out of scope).

## 2. Server behaviour in `RegularBookingService` / `RecurringBookingService`

When `sessionPackPurchaseUid` is present:

1. **Flag**: if `session-packs` is disabled, refuse.
2. **Proof (FR-015)**: `sessionPackToken` must be a valid, unexpired pack token, and its email must equal `lower(responses.email)`. For a seat booking, this is the seat attendee's email. Guests in `responses.guests` are never considered (FR-024).
3. **Eligibility (FR-018)**: `SessionPackEligibilityService.assertUsable({ purchaseUid, email, eventTypeId, count })`. The purchase must be ACTIVE and unexpired, the email must be the buyer or a current member, the event type must have APPROVED coverage and not be hidden, and `sessionsLeft ≥ count`. `count` is 1, or the number of occurrences for recurring bookings.
4. **No payment (FR-020, FR-021)**: `handlePayment` is skipped and the booking is created with `paid = true`. Event-type price, `requiresConfirmation`, booker email verification, limits, minimum notice and seats are all evaluated exactly as today.
5. **Atomic redemption (FR-019)**:
   - Single booking: `SessionPackRedemptionService.redeemInTransaction(tx, …)` is called inside `saveBooking`'s `prisma.$transaction` (`handleNewBooking/createBooking.ts`).
   - Seat: called inside `createNewSeat`'s transaction (`handleSeats/create/createNewSeat.ts`).
   - Recurring: reserve, then convert (research R7).
   - If the conditional update fails, the transaction throws, and no booking or seat exists.
6. **After commit**, best-effort and never failing the booking: an audit entry for the balance change is already written in the transaction; the running-low email is sent if the balance reaches 1; the confirmation data gets `sessionPack` (see §4).

When `sessionPackPurchaseUid` is absent but the request is a reschedule of a booking with a pack redemption:

- **Carry-over (FR-025)**: if the original has a `USED` redemption, it becomes `CARRIED_OVER` inside the same transaction that cancels the original. A new `USED` row is created for the new booking, and `paid = true` is kept. No token is required for a reschedule (the booking uid link is the existing authority for reschedules). Coverage and expiry are **not** re-checked (FR-028).
- **No inherited payment**: if the original's redemption is not `USED` (for example, already `RETURNED` after Request reschedule), the new booking does **not** inherit `paid`. The client must select a pack again, with a token, or pay normally (research R9).

### Error responses

| Condition | HTTP / code | User message (i18n key) |
|---|---|---|
| Token missing, invalid or expired, or email mismatch | 400 `session_pack_verification_required` | `session_pack_verify_email` |
| Any eligibility failure, including a lost race on the last session | 400 `session_pack_not_usable` | `session_pack_cant_be_used` → "This pack can't be used for this booking." |
| Recurring series larger than sessions left | 400 `session_pack_not_usable` | same message, and nothing is created (FR-022) |

The eligibility message is deliberately the same for every cause (FR-018, acceptance 2.6).

## 3. Cancel, reject and request-reschedule paths

Each path below calls `SessionPackRedemptionService.returnForBooking({ bookingId, attendeeId?, reason, actor })` after its status write. The call is idempotent: `USED → RETURNED` happens once, and a second call changes nothing (FR-026).

| Path | File | reason |
|---|---|---|
| Single cancel / series cancel | `packages/features/bookings/lib/handleCancelBooking.ts` | `cancelled` |
| Seat removal | `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` (before the attendee delete, with `attendeeId`) | `seat_removed` |
| Reject (single / series) | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` | `rejected` |
| Request reschedule | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` | `reschedule_requested` |
| Credential removal cancellations | `packages/features/credentials/handleDeleteCredential.ts` | `cancelled` |
| Request-reschedule-style apps | `packages/app-store/vital/lib/reschedule.ts`, `packages/app-store/wipemycalother/lib/reschedule.ts` | `reschedule_requested` |

**Provider-driven cancels** (`hitpay/api/callback.ts`, `hitpay/lib/PaymentService.ts`) only cancel bookings whose own provider payment failed. Pack bookings never create a provider payment (FR-020), so these paths cannot hold a session. A unit test asserts this. If they ever could, the reconciliation check (research R9) would flag it. The same applies to the unpaid-only filter in `handleDeleteCredential.ts`. That file is in `packages/features`, so it calls the return anyway, as defence in depth.

App-store files cannot import from `packages/features` (`architecture-circular-dependencies`). For `vital` and `wipemycalother`, the return is therefore done through a `packages/lib` interface. `packages/lib/session-packs/ISessionPackSessionReturner.ts` defines `returnForBookings(bookingIds, reason)`. A features-level implementation registers itself in a module-level registry that app-store calls; when nothing is registered, the call is a no-op. If the implementation phase finds an existing features-level caller to hook into instead, that is preferred.

**Carry-over (no return)** at:
- `createBooking.ts` (reschedule transaction)
- `handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`
- `handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` (before `lastAttendeeDeleteBooking`)
- `BookingRepository.cancelBookingForManagedEventReassignment` callers

## 4. Confirmation screen and emails

- `CalendarEvent` (`packages/types/Calendar.d.ts`) gains `sessionPack?: { title: string; sessionsLeft: number; manageUrl?: string }`.
- `BaseScheduledEmail.tsx` renders a "Paid with pack" row (`paid_with_pack`: "Paid with {{title}} · {{count}} left") instead of the price row. `manageUrl` is rendered only in the email to the person who booked (FR-034).
- The booking success page (`apps/web/modules/bookings/views/bookings-single-view.tsx`) shows the same block. The data is loaded server-side from the `USED` redemption. `sessionsLeft` comes from the purchase at render time, and the manage link is never shown on this page.
- The organizer's Bookings list labels pack bookings "Paid with pack" (`paid_with_pack_badge`), derived from the redemption via a `select` of `packRedemptions: { where: { status: "USED" }, select: { id: true } }`. Pack holder data is never selected for this list (US4-3).

## 5. Webhook payload (FR-038)

- `EventPayloadType` (`packages/features/webhooks/lib/sendPayload.ts`) gains `sessionPackPurchaseUid?: string`. It is set on `BOOKING_CREATED` (and on `BOOKING_REQUESTED` for requires-confirmation events) when the booking used a pack.
- No new triggers. Zapier's reduced payload is unchanged.

Example (additive field only):

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "payload": {
    "uid": "bk_123",
    "price": 0,
    "sessionPackPurchaseUid": "cm5packpurchase0001"
  }
}
```
