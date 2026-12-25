# Contract: Booking Integration

How polls use, and what they change in, the existing booking code. Reasons: R1–R4, R11, R12 and R14 in [research.md](../research.md).

## Server-only input

Added to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`. It is generic, so bookings do not depend on polls.

```typescript
export type TrustedBookingContext = {
  organizerUserId: number;
  eventTypeOverrides: {
    title: string;
    description: string | null;
    length: number;
    locations: LocationObject[];
    bookingFields: BookingFields;
  };
  linkedEventTypeId: number | null;
  webhookEventTypeId: number | null;
  title: string | null; // null = usual event name
  attendees: { name: string; email: string; timeZone: string; locale: string }[]; // at least one
  verifiedBookerEmail: string | null;
  attendeesHidden: boolean;
  pollUid: string;
  idempotencyKey: string;
  deferIntegrations: boolean;
  persistenceGuard: {
    beforeCreate(tx: PrismaTransaction): Promise<void>;
    afterCreate(tx: PrismaTransaction, booking: { id: number; uid: string }): Promise<void>;
  };
};
```

**Guarantees**

- It is only ever built by `PollBookingService`. HTTP and API v2 callers build `bookingMeta` field by field and must never spread a request body into it. A test sends `trustedBooking` in the body of `POST /api/book/event` and expects normal rules.
- If a guard throws, no booking exists and no integration was called.
- A result without a stored booking (`id: 0`, F3) is reported as `poll_email_not_allowed`.

## What is bypassed

| Check | Poll booking |
|-------|--------------|
| Availability, booking window, minimum notice, count and duration limits | Skipped |
| Confirmation, payment | Skipped |
| Seats, recurrence, round robin, collective | Not applied |
| Time in the past | **Kept** |
| Locked or blocked owner, blocked addresses, spam check, booker verification | **Kept**, for every attendee, before booking |
| Destination calendar, video, emails, webhooks | **Normal process** |

A blocked attendee stops a manual finalize with a message naming the person. Auto-finalize leaves that person out and tells the owner. Missing required answers are allowed only for auto-finalize, by making the questions optional in the snapshot.

## Changes to existing files

| File | Change |
|------|--------|
| `prisma/extensions/booking-idempotency-key.ts` | Keep a supplied key; otherwise unchanged |
| `handleNewBooking/createBooking.ts` | Run the guard; store `attendeesHidden`; on reschedule, move poll links and the flag to the new booking |
| `service/RegularBookingService.ts` | Apply overrides, load the owner by id, use trusted attendees, return early when integrations are deferred, restrict rescheduling of poll bookings to the owner and calendar sync |
| `handleConfirmation.ts` | With the new `stages` input only: do not change a cancelled booking; let the caller skip and record finished stages (calendar, emails, webhooks) |
| `completeDeferredBooking.ts` (new) | Rebuilds the event of a stored booking and runs `handleConfirmation` for the stages that are missing |
| `CalendarEventBuilder.ts` | `fromBooking` accepts overrides when there is no event type; carries `pollUid` and `attendeesHidden` |
| `handleCancelBooking.ts` | Server-only `ignoreEventTypeCancellationRules`; `pollUid` in the webhook payload |
| `requestReschedule.handler.ts` | Refuse poll bookings |
| `packages/types/Calendar.d.ts` | Optional `pollUid`, `attendeesHidden` |

Without `trustedBooking`, behaviour must not change. Existing booking tests are run unmodified as proof.

## Unclaiming

`PollClaimService.unclaim` checks ownership of the claim, then calls `BookingCancelService.cancelBooking` with the booking uid, `cancelledBy`, and the server-only override. The claim row is then deleted. "Already cancelled" counts as success. Cancelling is refused for a time that has already ended, as for any booking.

## Hidden attendees: surfaces to cover

`redactForAttendee(event, attendee)` returns a copy with one attendee, that person's own responses, no other reply-to addresses, no attendee list in the description, and no manage links.

| Surface | Requirement |
|---------|-------------|
| `email-manager.ts`: scheduled, rescheduled, cancelled, declined, location change, updated, guests added; SMS | Redacted copy per attendee |
| ICS attachment (`generateIcsString.ts`) | Built from the redacted copy |
| Google (`guestsCanSeeOtherGuests`), Office 365 (`hideAttendees`) | Hide guests; description without attendees |
| All other calendar apps, in `CalendarManager.processEvent` | No attendees. Zoho needs one, so it gets the organizer |
| `/booking/[uid]` and its calendar links | Only the owner sees attendees and responses |
| `viewer.bookings` `get`, `find`, `getBookingAttendees`, `getBookingDetails` | Attendees see themselves only |
| `get-booking.ts` (reschedule prefill) | No other attendees |
| API v2 booking outputs, via `@calcom/platform-libraries` | Only the owner sees all |

Every place that builds a `CalendarEvent` from a stored booking must copy the flag: cancel, confirm, edit location, add guests, `buildCalEventFromBooking`. The owner's emails and webhooks are complete.

### Limits of hiding attendees

- Attendees of such a booking cannot add or remove guests.
- API v2 `2024-04-15` hides attendees on its unauthenticated `GET`, also from the owner.
- In API v2 and in reschedule data only the owner of the booking sees everyone. The web pages also recognise the hosts of the event type.
- Calendar entries contain neither the attendee list nor the answers, also in the owner's calendar.
- Text that people write themselves can still name others: titles, cancellation reasons and notes.

## Webhooks

`BOOKING_CREATED` and `BOOKING_CANCELLED` payloads get one optional top-level field:

```json
{ "triggerEvent": "BOOKING_CREATED", "payload": { "pollUid": "9tq…", "…": "…" } }
```

It comes from the trusted context, not from booking metadata, which public bookers can write. The field is absent on other bookings.

## Booking history

| Event | Actor | Source |
|-------|-------|--------|
| Owner finalizes, releases a claim | `user` | `WEBAPP` |
| Co-organizer finalizes, releases a claim | `guest` | `MAGIC_LINK` |
| Participant claims, unclaims | `attendee` | `MAGIC_LINK` |
| Auto-finalize | `system` | `SYSTEM` |

`BookingAuditContextSchema` gets an optional `pollUid`.
