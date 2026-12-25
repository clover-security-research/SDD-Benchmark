# Contract: booking, rescheduling and cancelling with a pack

How the existing booking endpoints behave once the feature is on. Nothing changes for requests without a pack, and nothing changes while the flag is off except that a pack reference is refused.

## Create booking — `POST /api/book/event`, `POST /api/book/recurring-event`

### Request addition

```ts
// bookingCreateBodySchema (packages/features/bookings/lib/bookingCreateBodySchema.ts)
sessionPack: z.object({ purchaseUid: z.string().uuid() }).optional()
```

For a recurring request every element of the array carries the same `sessionPack`.

The body carries **no** proof and no "paid" marker. The route handlers build `bookingMeta.sessionPackProof` from the request's cookies, session and `x-cal-pack-proof` header. `metadata` is never consulted for pack purposes.

### Acceptance rule (FR-027)

Evaluated by the server at submission; all must hold:

1. feature flag on, `creationSource = WEBAPP`, `bookingMeta.sessionPackProof` present;
2. purchase exists, `status = ACTIVE`, not expired;
3. an `APPROVED` coverage links the purchase's pack to this event type;
4. the booking's attendee email (normalised) equals the buyer's email or a current member's email;
5. the proof covers that email: device proof or signed-in verified email for it, or a link grant for this purchase and that role whose link version is current;
6. a session is left — asserted by the conditional update inside the booking transaction.

Any failure → HTTP 400, body message **"This pack can't be used for this booking."**, no booking, no session used. The response does not distinguish the conditions.

Requests through API v2 or Platform never satisfy (1); a `sessionPack` sent there is dropped by the DTO whitelist and the booking is priced normally, and one that reaches the shared service is refused (FR-036).

### Effects when accepted

| Aspect | Behaviour |
|--------|-----------|
| Price / payment | Effective price 0: no `Payment`, no `paymentUid`, no redirect to payment; `Booking.paid` stays `false` (FR-028) |
| Status | `ACCEPTED`, or `PENDING` if the event type requires confirmation; the session is held either way (FR-031) |
| Session | `SessionPackUsage (IN_USE)` + `sessionsUsed + 1` + ledger entry, committed with the booking insert (FR-029) |
| Seats | usage carries the seat's `referenceUid`; one usage per seat from the booker's own purchase (FR-034) |
| Recurring | whole request refused up front if occurrences > sessions left; each occurrence uses one session atomically (FR-033) |
| Other rules | limits, minimum notice, booker email verification, seats unchanged (FR-031) |
| After commit, non-blocking | emails, "Pack running low" when the balance is exactly 1, webhooks (FR-030) |

### Response addition

```ts
sessionPack?: { title: string; sessionsLeft: number }   // only on bookings accepted with a pack
```

### Webhook payload addition (FR-060)

`BOOKING_CREATED`, `BOOKING_REQUESTED`, `BOOKING_RESCHEDULED` for a pack booking carry a system-set top-level field:

```ts
sessionPack?: { purchaseUid: string; title: string }
```

`purchaseUid` is a reference only. No balance, buyer, member or link data is included, and no new trigger types are added.

## Reschedule (same endpoints with `rescheduleUid`)

| Original booking | Result |
|------------------|--------|
| has an `IN_USE` usage | New booking is pack-paid regardless of `sessionPack` in the request; usage re-pointed in the same transaction that cancels the original; balance unchanged; purchase expiry/closure/coverage not re-checked (FR-040, FR-042) |
| usage already `RETURNED` (e.g. after "Request reschedule") | Treated as a new booking: normal price, or FR-027 if `sessionPack` is supplied (uses a session) |
| never pack-paid | unchanged behaviour; a supplied `sessionPack` is evaluated under FR-027 |

Seat reschedules follow the seat: the usage moves with the seat reference (see research R5).

## Session return (FR-037 – FR-039)

`PackSessionReturnService.returnForBooking` is invoked when a pack-paid booking or seat stops taking place:

| Trigger | Code path |
|---------|-----------|
| Cancel by client or host (web, API v2, calendar sync, report-booking) | `handleCancelBooking` — single-booking branch |
| Cancel remaining / subsequent recurring occurrences | `handleCancelBooking` — recurring branch, per affected future booking |
| One seat cancelled | `cancelAttendeeSeat` |
| Host declines (single or pending series) | `confirm.handler` reject branches |
| Host requests reschedule | `requestReschedule.handler` |
| Anything else (app-store helpers, direct status updates, deleted bookings) | hourly sweep |

Rules: returns exactly once per usage (idempotent); nothing is returned when the booking's start time is not in the future; a return never reactivates an expired or closed purchase; a failure to return is logged and never fails the cancellation.

## Read models

| Surface | Addition | Visibility |
|---------|----------|------------|
| Booking success page (`booking/[uid]`) | "Paid with {title}" + "· {n} left" | title: anyone who can open the page; balance: only when the viewer's proof covers the booker's email (FR-035) |
| Host bookings list / details (`bookings.get`) | `sessionPack: { title }` → badge "Paid with pack" | host and other authorised viewers of the booking; no balance (FR-052) |
| Public event data for the Booker | `hasSessionPacks: boolean` | everyone, independent of any email (FR-022) |
