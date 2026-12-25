# Contract: tRPC operations

Inputs are validated with Zod; outputs are DTOs. Services throw `ErrorWithCode`.

## Host: `viewer.bookings.attachments`

| Operation | Input | Output |
|---|---|---|
| `list` | `{ bookingUid: string }` | `{ files: BookingAttachmentDto[] }` |
| `remove` | `{ bookingUid: string, number: number }` | `{ success: true }` |

- Allowed only for hosts of that booking, checked by `BookingAttachmentAccessService`, not `bookingsProcedure`. Everyone else gets `NOT_FOUND`.
- `list` includes withheld resources, since hosts see all files. `openUrl` carries no booking or seat link.
- `remove` works on any file, resources included, at any time.
- Impersonating sessions can list but get no `openUrl` or `downloadUrl`.

## Bookings list: `viewer.bookings.get`

- New field `attachmentCount: number | null`. It is `null` unless the viewer is a host of that booking.
- `seatsReferences` is reduced to the viewer's own seat for anyone who isn't a host.

## Event type resources: `viewer.eventTypes.resources`

| Operation | Input | Output |
|---|---|---|
| `list` | `{ eventTypeId }` | `{ resources: { id, name, size }[], editable: boolean }` |
| `add` | `{ eventTypeId, ref }` | The new resource |
| `remove` | `{ eventTypeId, resourceId }` | `{ success: true }` |

- Uses the `eventOwnerProcedure` rule. It reads a numeric `id` as the event type, so the resource's identifier is called `resourceId`. `createEventPbacProcedure` isn't suitable: its team check always passes.
- Files are uploaded to `POST /api/booking-files/staged` with `X-Upload-Purpose: resource`. That form requires a signed-in user who may edit the event type, and doesn't require an Attachments question. Such a reference can't be used in a booking, nor a booking upload as a resource.
- Editors open a resource through `GET /api/booking-files/resources/<id>`, with the same edit check and response headers as booking files.

## Administrator: `viewer.users`

| Operation | Input | Output |
|---|---|---|
| `storage` | `{ userId, cursor? }` | `{ instanceBytes, userBytes, files: BookingAttachmentForStorageDto[], nextCursor }` |
| `deleteBookingFile` | `{ userId, number }` | `{ success: true, bytesFreed: number }` |
| `bookingFileMetrics` | `{ from, to }` | Counts from FR-044, import success rate by host, median import time |

- `authedAdminProcedure`. No URL, booking uid or attendee detail is returned.
- Totals count shared content once. `bytesFreed` is 0 when other entries still use the content.
- `storage` and `deleteBookingFile` keep working when the feature is off.
