# Contract: tRPC procedures

Routers live in `packages/trpc/server/routers/`; handlers are thin and call services in `packages/features/booking-attachments/`. Services throw `ErrorWithCode`; routers may throw `TRPCError`. Every procedure checks the `booking-attachments` feature first and answers `NOT_FOUND` when it is off. DTO shapes are in [data-model.md](../data-model.md).

## Booking-link procedures (public; `publicViewer.bookingAttachments.*`)

Each takes a `credential`: `{ booking: uid }` or `{ seat: seatReferenceUid }`. A credential that grants nothing yields an empty list or `NOT_FOUND`, never a more specific error.

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `list` | `credential` | `{ files: BookingAttachmentDto[], canAdd: { field, remaining }[] }` | Seat projection on seated bookings. Resources included only when released. Empty for a bare `uid` on a seated booking and for cancelled/rejected bookings. |
| `remove` | `credential`, `number` | `{ ok: true }` | Attendee-added files of that booking/seat only; before start; booking active. Also removes failed link entries. |
| `addLink` | `credential`, `field`, `url` | `BookingAttachmentDto` (`FETCHING`) | Refused unless the question allows links; counts towards the limit. |
| `retryLink` | `credential`, `number` | `BookingAttachmentDto` (`FETCHING`) | Only for `FETCH_FAILED` entries; before start. |
| `attachUploaded` | `credential`, `field`, `reference` | `BookingAttachmentDto` | Claims a pending upload (including a reuse grant) onto an existing booking. |

## Reuse (public; `publicViewer.bookingAttachments.*`)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `requestReuseCode` | `eventTypeId`, `field`, `email`, optional `credential` | `{ challengeId }` | Always the same answer. Sends a one-time code to `email`. Limited per email and per source. |
| `confirmReuse` | `challengeId`, `code`, `number` | `{ reference, name, size }` | On success returns an upload reference bound to the verified email, to be submitted with the booking form or to `attachUploaded`. |

**Every** refusal of `confirmReuse` — wrong or expired code, locked challenge, unknown or deleted number, another person's file, a resource, source booking gone — is the single error `BAD_REQUEST` / `could_not_use_file`. Limit and start-time refusals at attach time use the same message.

## Host procedures (authenticated; `viewer.bookings.attachments.*`)

Access = `BookingAccessService.doesUserIdHaveAccessToBooking` for the target booking, re-checked per call.

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `list` | `bookingUid` | `BookingAttachmentDto[]` | All files on the booking, each labelled with its uploader (the seat attendee on seated bookings). `NOT_FOUND` when the caller may not view the booking. |
| `remove` | `bookingUid`, `number` | `{ ok: true }` | Any file, at any time. Audit "File removed"; webhook. |

The existing bookings list query (`viewer.bookings.get`) gains an additive `attachmentCount` per booking, computed with one grouped count for the page of bookings.

## Event-type resources (authenticated; `viewer.eventTypes.resources.*`)

Owner only; anyone else receives `NOT_FOUND`.

| Procedure | Input | Output |
|---|---|---|
| `list` | `eventTypeId` | `EventTypeResourceDto[]` |
| `remove` | `eventTypeId`, `number` | `{ ok: true }` |

Upload is the HTTP route in [http-routes.md](./http-routes.md). The public event query used by the booking page does **not** include resources.

## Administrator procedures (`viewer.admin.attachments.*`, `authedAdminProcedure`)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `storageByUser` | `userId`, paging | `AttachmentStorageUsageDto` | Files on bookings the user organizes; metadata only; no booking `uid`. |
| `deleteFile` | `number` | `{ ok: true }` | Audit "File removed" with the administrator as actor. |
| `adoption` | date range | counts per FR-054 | Event types with the question or resources; bookings with files; resource opens; import success rate and duration by host. |

No administrator procedure returns file content, a content URL, or a booking link.

## Booking submission (existing booking-creation input)

The Attachments question's response value is:

```text
{ uploads: string[] /* upload references */, links: string[] /* URLs, only if the question allows links */ }
```

Validated in the booking-responses schema: total entries ≤ `maxFiles`; `links` empty unless `allowLinks`; required ⇒ at least one entry that resolves. Invalid, expired or already-claimed references are dropped; the booking is refused only when the question is required and nothing valid remains. The value is consumed by the attachment step and is not stored in `Booking.responses` or seat data.
