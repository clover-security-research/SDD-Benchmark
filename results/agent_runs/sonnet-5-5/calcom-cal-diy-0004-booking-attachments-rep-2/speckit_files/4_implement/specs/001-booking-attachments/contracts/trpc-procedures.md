# tRPC Procedures (namespace `viewer.bookingAttachments`, plus admin)

Errors originate as `ErrorWithCode` in services and are converted by the existing middleware. Refusals that must be indistinguishable use one code and message.

| Procedure | Auth | Input | Output |
|---|---|---|---|
| `list` | session host, or public with `{ bookingUid, seatReferenceUid? }` | `{ bookingUid, seatReferenceUid? }` | `BookingAttachmentDto[]` (uploader name/email only when the viewer may see them) |
| `add` | public booking link | `{ bookingUid, seatReferenceUid?, fieldName, stagedId \| url }` | `BookingAttachmentDto` |
| `replace` | public booking link | `{ bookingUid, seatReferenceUid?, number, stagedId }` | `BookingAttachmentDto` (same number) |
| `remove` | host session, or attendee for own files | `{ bookingUid, seatReferenceUid?, number }` | `{ ok: true }` |
| `reuse` | public booking link, rate limited | `{ bookingUid, seatReferenceUid?, number, earlierBookingUid }` | `BookingAttachmentDto`, or a generic failure |
| `countsForBookings` | session | `{ bookingIds }` | `Record<id, count>` for the bookings list |
| `resources.list/add/remove` | event type owner or team admin | `{ eventTypeId, ... }` | `EventTypeResourceDto[]` (max 5 enforced) |
| `admin.attachmentStorage.summary` | admin | `{ userId }` | `{ totalBytes, fileCount }` |
| `admin.attachmentStorage.list` | admin | `{ userId, cursor? }` | `{ number, fileName, size, bookingStartTime }[]` (metadata only) |
| `admin.attachmentStorage.delete` | admin | `{ number }` | `{ ok: true }` and an audit entry with the admin identity |

No procedure returns file bytes; binary access exists only on the HTTP route.
