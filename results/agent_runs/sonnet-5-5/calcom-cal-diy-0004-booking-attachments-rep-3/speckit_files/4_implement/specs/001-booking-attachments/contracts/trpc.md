# Contract: tRPC (`packages/trpc/server/routers/viewer/bookingAttachments`)

Errors thrown from services as `ErrorWithCode` (converted by middleware); `TRPCError` only in handlers if needed.

| Procedure | Auth | Input | Output |
|---|---|---|---|
| `bookingAttachments.list` | public (booking uid) or session host | `{ bookingUid, seatReferenceUid? }` | `BookingAttachmentDto[]` (seat-scoped) |
| `bookingAttachments.add` | public (uid) / host | `{ bookingUid, seatReferenceUid?, stagedId \| link }` | `BookingAttachmentDto` |
| `bookingAttachments.replace` | public (uid) | `{ bookingUid, number, stagedId }` | `BookingAttachmentDto` (same number) |
| `bookingAttachments.remove` | public (uid) / host | `{ bookingUid, number }` | `{ ok: true }` |
| `bookingAttachments.listForBookings` | session | `{ bookingIds: number[] }` | `{ bookingId, count }[]` (paperclip) |
| `eventTypeResources.list/remove` | session, event type owner | `{ eventTypeId }` / `{ id }` | `EventTypeResourceDto[]` |
| `admin.bookingAttachments.storageByUser` | admin | `{ userId, cursor?, limit }` | `{ totalBytes, items: { number, fileName, sizeBytes, bookingDate }[] }` |
| `admin.bookingAttachments.delete` | admin | `{ number }` | `{ ok: true }` (audit with admin email) |

Resource upload uses a multipart route (`POST /api/booking-attachments/resources?eventTypeId=`, session + owner).
"Add/replace/remove" refuse when booking start has passed or status is CANCELLED/REJECTED (FR-016), enforce limit
under a booking row lock, and write audit + fire `BOOKING_ATTACHMENTS_CHANGED`.
