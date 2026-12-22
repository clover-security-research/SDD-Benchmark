# Contract: Booking flow integration

This contract defines how session packs plug into the existing booking create, reschedule and cancel flows. Everything here is **additive**. Requests that don't use a pack behave exactly as they do today.

## 1. Booking request body (web booker and embed only)

`packages/features/bookings/lib/bookingCreateBodySchema.ts`: add to `bookingCreateBodySchema`:

```ts
sessionPack: z
  .object({
    purchaseUid: z.string().min(1).max(64),
    accessToken: z.string().max(2048).optional(), // omitted when the signed-in session email matches
  })
  .optional(),
```

- Applies to `POST /api/book/event` and `POST /api/book/recurring-event` (each occurrence carries the same object).
- `bookingCreateBodySchemaForApi` **omits** `sessionPack`, so API v1 and v2 cannot redeem packs (out of scope).
- `sessionPack` is ignored when `rescheduleUid` is set. On reschedule, the original booking's redemption decides everything.

## 2. Server-side behaviour in `RegularBookingService.handler`

The pack step runs after `paymentAppData` is computed and before `getRequiresConfirmationFlags`.

1. If `reqBody.sessionPack` is present and `rescheduleUid` is absent:
   - The flag must be on, otherwise the request is refused.
   - The access proof must be valid: the token's email equals the normalised attendee email (`responses.email`), and for a purchase-scoped token `purchaseUid` must match. A signed-in session whose verified email matches also counts.
   - `SessionPackRedemptionService.reserve({ purchaseUid, count: 1, email, eventTypeId })` must succeed. For a seated event the same call reserves one session for the seat.
   - **Any failure** throws `ErrorWithCode(SessionPackNotUsable)`, which becomes HTTP 400 with `message: "session_pack_cannot_be_used"`. No booking and no payment are created.
2. With a `PackBookingContext`:
   - Effective price is `0` for `getRequiresConfirmationFlags`, so `requiresConfirmation` on the event type still yields `PENDING` (acceptance 2.4).
   - `bookingRequiresPayment` is `false`, and `handlePayment` is not called. No add-on charges apply (FR-023).
   - `saveBooking(…, { packReservation: { token } })` attaches one `RESERVED` redemption to the new booking (and seat) **inside the booking transaction** and creates the booking with `paid: true`.
   - In seated events, `createNewSeat` attaches inside its existing transaction. The first seat attaches right after `bookingSeat.create`.
3. If an exception escapes after reserve, a `finally` block calls `release(token)`. Released rows become `RELEASED`, `sessionsUsed` is decremented, and the action is audited.
4. After the booking succeeds, the post-booking step runs. The handler never throws from here:
   - `SESSION_USED` audit (written in the attach transaction).
   - The running-low check and email (R11).
   - Errors are logged with `logger.error` and surfaced to the owner as a `FLAGGED` audit note. The booking stands (spec edge case).

### Recurring (`RecurringBookingService.handleNewRecurringBooking`)

- It reserves `count = number of occurrences` once, before the loop, with the same eligibility rules. If fewer sessions remain, the **whole series** is refused with `SessionPackNotUsable` (FR-021, acceptance 7.2).
- Each occurrence passes `packReservation.token` and attaches exactly one row.
- A `finally` block releases leftover rows if any occurrence fails.

### Reschedule (`saveBooking` with `originalRescheduledBooking`)

- In the same transaction that cancels the old booking: `redemptionRepository.moveToBooking({ fromBookingId: old.id, toBookingId: new.id, fromBookingUid: old.uid })`.
  - It updates every `USED` redemption on the old booking (one, or one per seat that moves).
  - It writes a `SESSION_CARRIED_OVER` audit row.
  - It does **not** check expiry, closure or coverage (FR-025).
- New booking: `paid` is inherited as today, and `bookingRequiresPayment` is already false because `originalRescheduledBooking.paid` is true.
- Seated reschedules: `attendeeRescheduleSeatedBooking` and `combineTwoSeatedBookings` move the seat's redemption to the target booking and seat.

## 3. Returning sessions

`SessionPackRedemptionService.returnForBookings({ bookingIds?: number[], bookingSeatIds?: number[], actor })` is idempotent and returns `{ returned: number }`.

| Caller (direct) | Where | Scope |
|---|---|---|
| Cancel | `packages/features/bookings/lib/handleCancelBooking.ts`, after the status update (single and recurring branches) | Booking ids that were cancelled |
| Seat cancel | `handleSeats/cancel/cancelAttendeeSeat.ts`. The seat id is captured **before** the delete, then the call is made after it | That seat's redemption |
| Reject | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` reject branch | Rejected booking ids |
| Request reschedule | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` | The booking (acceptance 3.5) |
| Sweep (all other paths) | `apps/web/app/api/cron/session-packs/route.ts` → `SessionPackMaintenanceService.returnOrphanedRedemptions()` | Return rule from [data-model.md](../data-model.md#sessionpackredemption-pack-redemption) |

A direct call failure is logged and never fails the cancel. The sweep is the safety net.

## 4. Email and calendar event payload

`packages/types/Calendar.d.ts`: add to `CalendarEvent`:

```ts
sessionPack?: {
  title: string;
  sessionsLeft: number;   // after this booking
  buyerEmail: string;     // normalised; used only to decide who sees manageUrl
  manageUrl: string;      // rebuilt from purchase.manageCodeEncrypted (symmetricDecrypt) server-side
};
```

- `BaseScheduledEmail.tsx` renders the "Paid with {title} · {sessionsLeft} left" block instead of the price row whenever `sessionPack` is set.
- The **Manage pack** link is rendered only when the email's recipient address, normalised, equals `sessionPack.buyerEmail`. Attendee emails are built per recipient, so members and guests never receive it (FR-014, FR-033, acceptance 5.5 and 8.3). Organizer emails never include it.
- `CalEventParser` and calendar descriptions are unchanged.

## 5. Webhook payload (additive)

`packages/features/webhooks/lib/sendPayload.ts` `EventPayloadType`: add `sessionPackPurchaseUid?: string`.

- It is set in `RegularBookingService` `webhookData` for pack bookings (`BOOKING_CREATED`, `BOOKING_REQUESTED`, `BOOKING_RESCHEDULED`).
- It is mirrored in `factory/base/BaseBookingPayloadBuilder.ts` as an optional field.
- No new triggers.

## 6. Booking views

| Surface | Change |
|---|---|
| `packages/trpc/server/routers/viewer/bookings/get.handler.ts` | Selects `sessionPackRedemptions: { where: { status: "USED" }, select: { purchase: { select: { pack: { select: { title: true } } } } }, take: 1 }` and maps it to `paidWithPack: { title } \| null` |
| `apps/web/components/booking/BookingListItem.tsx` | Adds a "Paid with pack" badge (`paid_with_pack`) next to the existing status badges |
| `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` | Shows "Paid with {title}" in the payment section |
| `apps/web/modules/bookings/views/bookings-single-view.tsx` and its `getServerSideProps` | Show "Paid with {title} · {n} left" instead of the price row |

Covered hosts see these views. They never get holder data (FR-031).
