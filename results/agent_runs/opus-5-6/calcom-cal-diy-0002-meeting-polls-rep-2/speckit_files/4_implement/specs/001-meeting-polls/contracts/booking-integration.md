# Contract: booking integration

How polls connect to existing bookings. Reasons are in [research.md](../research.md) R2 to R5 and R13 to R15.

## Bookings created by polls

| Booking field | Finalize | Claim |
|---|---|---|
| `status` | `ACCEPTED` | `ACCEPTED` |
| `userId` | Poll owner | Poll owner |
| `title` | Poll title | `<poll title> (<participant name>)` |
| `startTime`, `endTime` | Chosen time and poll duration | From the proposed time |
| `attendees` | Reviewed list | The participant |
| `eventTypeId` | Source event type, or null if deleted, seated or hosted | Same |
| `responses` | None of the manager's answers | Name, email and question answers |
| `metadata` | `{ pollUid }` | `{ pollUid }` |
| `idempotencyKey` | From poll and `finalizeSequence` | From claim id |
| `guestListHidden` | Opposite of `showGuestList` | false (one attendee) |
| `uid`, `iCalUID` | Random, and derived with `getICalUID` | Same |

Skipped on purpose: availability, booking and duration limits, notice periods, confirmation, payment and seats. Not skipped: blocked and verification-required booker emails, and the watchlist. A blocked claim gets a clear refusal. The regular decoy success is not used, because no booking would exist.

Location types that need the attendee's own phone number or address are not offered for polls.

## Changes to existing code

| File or area | Change |
|---|---|
| `packages/prisma/extensions/booking-idempotency-key.ts` | Keep a key the caller supplies |
| `packages/features/bookings/lib/handleNewBooking/createBooking.ts` | When rescheduling, move the poll or claim link in the same transaction |
| `packages/features/bookings/lib/handleCancelBooking.ts`, `dto/BookingCancel.d.ts` | Trusted option to cancel when the event type disables it. `pollUid` in the webhook. Accept a booking without an event type |
| Reschedule page and `requestReschedule` | An attendee of a sign-up booking is sent to the poll. The owner may move it if it has an event type |
| `packages/types/Calendar.d.ts`, `packages/lib/CalEventParser.ts`, `packages/lib/buildCalEventFromBooking.ts` | `guestListHidden` and a shared helper |
| `packages/features/calendars/lib/CalendarManager.ts`, Google and Office 365 services | Hide guests, or leave them off where hiding is unsupported |
| Attendee emails and ICS | Only the recipient and host are listed when hidden |
| `apps/web/lib/booking.ts`, `bookings-single-view.getServerSideProps.tsx`, bookings `get.handler.ts`, API v2 booking output | Non-hosts receive no other attendee, and no booker name or email from `responses` |
| `packages/features/booking-audit` | Optional `pollUid` in context, and recording without an organization when it is set |
| `packages/features/tasker` | Four task types |

API v2 changes only remove other attendees from bookings with `guestListHidden`. No existing booking has that flag, so existing responses are unchanged.

## Events and records

| Moment | Email | Webhook | Booking history actor |
|---|---|---|---|
| Finalized by a manager | Normal confirmation to attendees and host. "Poll finalized" to other participants | `BOOKING_CREATED` | Owner as user, co-organizer as guest |
| Auto-finalized | Same | `BOOKING_CREATED` | System |
| Claimed | Normal confirmation | `BOOKING_CREATED` | Participant as guest |
| Unclaimed | Normal cancellation | `BOOKING_CANCELLED` | Person who acted |
| Cancelled from its email | Normal cancellation | `BOOKING_CANCELLED` | Unchanged from today |

Every payload carries `metadata.pollUid`. No trigger types are added.

## Poll emails

| Email | To | Contains |
|---|---|---|
| Invitation | New invited row | Owner name, title, message, personal link |
| Personal link | New or changed row | Personal link |
| Co-organizer notice | Promoted row | New personal link and what the role allows |
| One-time code | Typed address | Code and expiry. Says nothing about whether a row exists |
| Poll finalized | Participants who are not attendees | Booked time and an ICS file, without meeting link or attendees |
| Deadline reminder | Owner | Deadline and answer counts |
| Nothing booked | Owner | Sent when auto-finalize finds no suitable time |

The ICS file in "Poll finalized" uses method `PUBLISH`, so it is not an invitation and has no attendees.
