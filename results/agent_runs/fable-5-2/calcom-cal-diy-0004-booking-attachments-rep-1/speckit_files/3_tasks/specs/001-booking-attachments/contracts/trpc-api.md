# Contract: tRPC Procedures

Handlers live in `packages/trpc/server/routers`, each with a `.schema.ts` (Zod) and `.handler.ts` that calls a service from `packages/features/booking-attachments`. Services throw `ErrorWithCode`; the existing error-conversion middleware maps them. Types below are the DTOs of data-model.md.

`BookingRef` = `{ uid: string } | { seat: string }` — the booking link credential (access-policy.md). File numbers are accepted as `"F-1042"` or `1042`.

## Booking-link holders — `publicViewer.bookingAttachments.*`

No session required. The credential in the input is the only authority; name and email are never inputs.

| Procedure | Input | Output | Notes |
|-----------|-------|--------|-------|
| `list` (query) | `BookingRef` | `{ files: BookingAttachmentDto[], canAdd: boolean, remaining: number, allowLinks: boolean, windowOpen: boolean }` | Only what the viewer may see. Empty list (not an error) for an unusable credential |
| `add` (mutation) | `BookingRef & ({ uploadToken: string } \| { link: string })` | `BookingAttachmentDto` | Token must have been uploaded with the same booking scope. A link creates a `FETCHING` entry and enqueues the fetch |
| `replace` (mutation) | `BookingRef & { number, uploadToken: string }` | `BookingAttachmentDto` | Same number, new contents. Attendee files only |
| `retryLink` (mutation) | `BookingRef & { number, link: string }` | `BookingAttachmentDto` | Only for a `FAILED` link entry; at most 5 attempts per entry |
| `remove` (mutation) | `BookingRef & { number }` | `{ ok: true }` | Attendee files only |
| `requestReuse` (mutation) | `({ BookingRef } \| { eventTypeId: number, email: string }) & { number }` | `{ ok: true }` always | Sends a code only if eligible; identical response and timing otherwise |
| `confirmReuse` (mutation) | `BookingRef & { number, code: string }` | `BookingAttachmentDto` | Creates the copy on the booking. For reuse during booking, the code travels in the booking request instead (booking-and-webhook-payloads.md) |

Errors:

| Code | Message key | When |
|------|-------------|------|
| `NOT_FOUND` | `attachments_not_found` | Unknown number, number on another booking or seat, unusable credential — one message |
| `FORBIDDEN` | `attachments_window_closed` | Start time passed, booking cancelled or rejected |
| `FORBIDDEN` | `attachments_not_available` | Flag off, no Attachments question (for add), links not allowed, resource targeted |
| `BAD_REQUEST` | `attachments_limit_reached` | `maxFiles` reached |
| `BAD_REQUEST` | `attachments_invalid_upload` | Token unknown, expired, already used or scoped elsewhere |
| `BAD_REQUEST` | `attachments_invalid_link` | Not `http(s)`, malformed |
| `BAD_REQUEST` | `attachments_reuse_failed` | Every reuse failure: unknown number, someone else's file, deleted, resource, wrong or expired code, too many attempts |
| `TOO_MANY_REQUESTS` | `attachments_too_many_attempts` | Reuse or retry caps |

Every successful change writes an audit entry and emits `BOOKING_ATTACHMENTS_CHANGED`.

## Hosts and event type editors — `viewer.bookingAttachments.*`

Authenticated procedures.

| Procedure | Input | Output | Authorisation |
|-----------|-------|--------|---------------|
| `listForBooking` (query) | `{ bookingUid }` | `{ files: BookingAttachmentDto[] }` | Host of the booking (access-policy.md). Others receive `NOT_FOUND` |
| `remove` (mutation) | `{ bookingUid, number }` | `{ ok: true }` | Host of the booking; any file, any time, flag on or off |
| `resources.list` (query) | `{ eventTypeId }` | `{ resources: EventTypeResourceDto[], max: 5 }` | May edit the event type |
| `resources.add` (mutation) | `{ eventTypeId, uploadToken }` | `EventTypeResourceDto` | May edit the event type; token uploaded with `purpose=resource` for this event type; refused at 5 |
| `resources.remove` (mutation) | `{ eventTypeId, resourceId }` | `{ ok: true }` | May edit the event type |

"May edit the event type" uses the same check as the existing event type update procedure. Managed child event types cannot manage resources; they follow the parent.

The bookings list (`viewer.bookings.get`) gains `attachmentCount: number` per booking for hosts of that booking (0 otherwise), computed with one grouped query per page. The booking details query gains nothing; the details sheet calls `listForBooking`.

## Instance administrators — `viewer.bookingAttachments.admin.*`

Admin-only procedures (existing admin procedure). No procedure returns contents or a content URL.

| Procedure | Input | Output |
|-----------|-------|--------|
| `userStorage` (query) | `{ userId, cursor?, limit? }` | `{ totalBytes, fileCount, files: AdminAttachmentDto[], nextCursor, instance: { logicalBytes, storedBytes } }` — files on bookings where the user is organizer |
| `delete` (mutation) | `{ number }` | `{ ok: true }` — audit entry names the administrator |
| `metrics` (query) | `{ days?: number }` | `{ eventTypesWithQuestion, bookingsWithFiles, resourceOpens, storage: { logicalBytes, storedBytes, pendingBytes }, linkFetch: { host, attempts, successRate, medianMs }[] }` |

## Existing procedures touched

| Procedure | Change |
|-----------|--------|
| `viewer.eventTypes` update | Validates at most one `attachments` field, `maxFiles` 1–5; refuses the field type while the flag is off |
| `viewer.webhook` create/edit | `BOOKING_ATTACHMENTS_CHANGED` is an accepted trigger |
| `viewer.bookings.getBookingHistory` | Renders the four new audit actions |
