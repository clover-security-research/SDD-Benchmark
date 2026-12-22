# Contract: tRPC procedures (host and admin, session-based)

Routers live in `packages/trpc/server/routers/viewer/...` and follow the `*.schema.ts` + `*.handler.ts` + lazy import pattern. Handlers are thin and delegate to services in `packages/features/booking-attachments/services/`. Services raise errors as `ErrorWithCode`, and `errorConversionMiddleware` turns them into `TRPCError`.

## `viewer.bookingAttachments` (new router, `authedProcedure`)

| Procedure | Input (zod) | Output | Authorization |
|---|---|---|---|
| `listForBooking` (query) | `{ bookingUid: string }` | `{ files: BookingAttachmentDto[] }` (all seats' files, series files for recurring with `isSeries: true`, resources) | host viewer of the booking (R8): organizer or participant host. Otherwise `NOT_FOUND` |
| `remove` (mutation) | `{ attachmentId: string }` | `{ ok: true }` | host viewer of the attachment's booking. Any source, including resources and other seats' files. Allowed regardless of edit window and feature flag. Audit `ATTACHMENT_REMOVED` (actor = user) and webhook |
| `listEventTypeResources` (query) | `{ eventTypeId: number }` | `{ resources: EventTypeResourceDto[], max: 5 }` | event type owner, or team ADMIN/OWNER |
| `removeEventTypeResource` (mutation) | `{ resourceId: string }` | `{ ok: true }` | same as above. Existing booking copies are untouched (FR-045) |

`viewer.bookings.get` (existing list query) adds `attachmentCount: number` to each booking item. This is a correlated count subquery over claimed attachments in the existing Kysely query, so no N+1 queries are needed. It drives the paperclip badge (FR-035).

`viewer.bookings.getBookingDetails` is unchanged. The details sheet calls `listForBooking` separately, so attachment access stays narrower than general booking-detail access.

## `viewer.admin.attachmentStorage` (`authedAdminProcedure`)

| Procedure | Input | Output |
|---|---|---|
| `getForUser` (query) | `{ userId: number, cursor?: string, limit?: 1..100 = 50 }` | `{ totalBytes: number, totalFiles: number, items: BookingAttachmentForAdminDto[], nextCursor?: string }` |
| `getInstanceTotal` (query) | `{}` | `{ totalBytes: number, bookingFileBytes: number, resourceBytes: number, unclaimedBytes: number }` |
| `deleteFile` (mutation) | `{ attachmentId: string }` | `{ ok: true }`. Deletes content and row. Audit `ATTACHMENT_REMOVED` with `context.asInstanceAdmin = true` and webhook |

The outputs **never** include `fileName`, `sourceUrl`, uploader identity or URLs (FR-048). Output schemas are zod objects, so extra fields are stripped even if a repository over-selects.
