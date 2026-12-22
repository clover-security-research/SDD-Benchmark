# Contract: tRPC procedures (JSON operations)

These procedures follow the existing router conventions:
- one `<name>.schema.ts` exporting `Z<Name>InputSchema`, plus one `<name>.handler.ts` per procedure;
- handlers are loaded lazily;
- handlers call services from `packages/features/booking-attachments/services/*` through DI containers (patterns-dependency-injection rule).

Errors thrown as `ErrorWithCode` in services are converted by `errorConversionMiddleware`. Codes are those in [http-api.md](./http-api.md).

## `viewer.bookings.attachments.*` (host, `authedProcedure`)

Location: `packages/trpc/server/routers/viewer/bookings/attachments/` (sub-router merged into `bookingsRouter`).

| Procedure | Input | Output | Rules |
|---|---|---|---|
| `list` (query) | `{ bookingUid: string }` | `{ groups: { uploader: { name, email }, seatReferenceUid: string \| null, files: BookingAttachmentDto[] }[], resources: BookingAttachmentDto[] }` | Host principal (R6), otherwise `NOT_FOUND`. Grouped by uploader (FR-031). Includes recurring-series anchor files (R4) |
| `remove` (mutation) | `{ bookingUid: string, number: number }` | `{ ok: true }` | Host principal. Allowed at any time, including after start. Audit `ATTACHMENT_REMOVED` (user actor) and webhook. RESOURCE copies are removable by hosts |

The list query in `viewer.bookings.get` (`get.handler.ts`, Kysely) gains `attachmentCount: number`, a correlated `count(*)` over `BookingAttachment` where `status IN ('READY','IMPORTING')`. The count also matches the series anchor for recurring bookings. It drives the paperclip (FR-027). This field is additive.

## `public.bookingAttachments.*` (attendee, `publicProcedure`)

Location: `packages/trpc/server/routers/publicViewer/bookingAttachments/`.

Every input carries `{ bookingUid: string, seatReferenceUid?: string }`, which resolves the bookingLink or seatLink principal (R6). Rate limited (R17).

| Procedure | Extra input | Output | Rules |
|---|---|---|---|
| `list` (query) | — | `{ editable: boolean, maxFiles: number, allowLinks: boolean, used: number, files: BookingAttachmentDto[], resources: BookingAttachmentDto[] }` | Seat scope: own files and resources. `uploader.email` is shown only for own and resource entries (FR-020, FR-022) |
| `remove` (mutation) | `{ number }` | `{ ok: true }` | Non-RESOURCE, in scope, editable. Audit and webhook |
| `addLink` (mutation) | `{ url: string, fieldName?: string }` | `BookingAttachmentDto` (status IMPORTING) | Requires `allowLinks`, within limit, editable, flag on. Starts the import (R9d) |
| `reuse` (mutation) | `{ reference: string }` (a file link URL, **or** `"F-1042 <earlier booking URL or uid>"`) | `BookingAttachmentDto` (source REUSE) | FR-023–FR-025. See below |

### Reuse algorithm (server-side)

1. Rate limit with type `core`, keyed by IP hash and `bookingUid`.
2. Parse the reference.
   - A file-link form yields `(number, token)`.
   - A number-plus-booking form yields `(number, earlierBookingUid, earlierSeatRef?)`.
   - Anything else gives a generic failure.
3. Load the earlier attachment by `number`. It must not have `source = RESOURCE`, and its status must be READY.
4. Verify possession of the earlier booking:
   - a valid token for that attachment; **or**
   - `earlierBookingUid` equal to the attachment's booking uid, together with the seat reference when that booking is seated and the file is seat-scoped.
5. Verify `attachment.uploaderEmail === current principal's attendee email`, compared case-insensitively. For a seat, the attendee is the seat's attendee. For a non-seated booking, the attendee whose email matches; any attendee on the booking may match.
6. Any failure in steps 2–5 returns the same `NOT_FOUND`, "File reference not valid for this booking" (FR-024).
7. If steps 2–5 pass but the earlier `StoredFile` no longer exists, return `GONE` with "File no longer available" (US7-4).
8. Under the limit lock (R11), insert a new attachment that points to the same `StoredFile`, with a new number and `reusedFromNumber`. Audit `ATTACHMENT_REUSED` and fire the webhook.

Reuse works across hosts (US7-5). There is no host or event-type restriction.

## `viewer.eventTypes.resources.*` (`authedProcedure`)

Location: `packages/trpc/server/routers/viewer/eventTypes/resources/`.

| Procedure | Input | Output | Rules |
|---|---|---|---|
| `list` (query) | `{ eventTypeId }` | `{ id, fileName, size, contentType, position }[]` | Owner, or team ADMIN/OWNER (R20). Works when the flag is off |
| `remove` (mutation) | `{ eventTypeId, resourceId }` | `{ ok: true }` | Same permission. Existing booking copies are unaffected (US5-4) |
| `reorder` (mutation) | `{ eventTypeId, ids: string[] }` | `{ ok: true }` | Same permission |

Upload and replace go through HTTP (http-api.md §5–§6).

## `viewer.admin.bookingAttachments.*` (`authedAdminProcedure`)

Location: `packages/trpc/server/routers/viewer/admin/bookingAttachments/`.

| Procedure | Input | Output |
|---|---|---|
| `userStorage` (query) | `{ userId: number, cursor?: number, limit?: 1..100 }` | `{ totalBytes, fileCount, items: BookingAttachmentAdminItemDto[], nextCursor }` |
| `deleteAttachment` (mutation) | `{ attachmentId: string }` | `{ ok: true }` (audit with admin user actor, webhook) |
| `instanceStorage` (query) | — | `{ totalBytes, storedFileCount, attachmentCount }` |

Output never contains `fileName`, `uploaderName`, `uploaderEmail` or a content URL (FR-042). There is no admin path to content: `GET /files/F-n` does not accept the admin role as a principal.
