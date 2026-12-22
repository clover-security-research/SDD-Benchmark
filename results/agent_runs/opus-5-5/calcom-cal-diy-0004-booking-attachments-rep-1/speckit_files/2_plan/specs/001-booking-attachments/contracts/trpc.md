# Contract: tRPC Procedures

The routers live in `packages/trpc/server/routers/`. Handlers delegate to services in
`packages/features/booking-attachments/` and never import Prisma. They return DTOs from `packages/lib/dto/`.
Service errors are `ErrorWithCode` and are converted by `errorConversionMiddleware`.

## `viewer.bookings.attachments` (authed, host participant)

| Procedure | Input (Zod) | Output | Notes |
|-----------|-------------|--------|-------|
| `list` | `{ bookingUid: string }` | `{ attachments: BookingAttachmentDto[]; groupedBySeat: boolean }` | Host participant only (R6). On seated bookings the result is grouped by uploader (FR-019). Cancelled-seat rows are excluded. |
| `remove` | `{ bookingUid: string; number: string /* F-n */ }` | `{ ok: true }` | Any file, including resource copies, at any time (FR-018). Records audit `FILE_REMOVED` (actor USER) and the webhook. |

Paperclip counts for the bookings list: the existing `viewer.bookings.get` handler gains an `attachmentCount: number`
per booking. It is computed with a single grouped count query (`groupBy bookingId where status != STAGED`) over the
page's booking ids. That is O(page), not N+1 (`performance-avoid-quadratic`). The count appears only for bookings where
the viewer is a host participant. For bookings visible to admins only through team or org roles, the count is 0 and
no paperclip is shown, so no metadata leaks beyond FR-018.

## `viewer.eventTypes.resources` (authed)

| Procedure | Input | Output | Who |
|-----------|-------|--------|-----|
| `list` | `{ eventTypeId: number }` | `{ resources: EventTypeResourceDto[]; canEdit: boolean }` | The owner, team ADMIN/OWNER, or any host or user assigned to the event type (view only). |
| `remove` | `{ eventTypeId: number; resourceId: number }` | `{ ok: true }` | Owner or team ADMIN/OWNER. Existing booking copies are untouched (FR-020). |
| `reorder` | `{ eventTypeId: number; ids: number[] }` | `{ ok: true }` | Owner or team ADMIN/OWNER. |

Upload and replace go through the HTTP route `POST /api/event-type-resources` (binary body).

## `viewer.admin.bookingAttachments` (`authedAdminProcedure`)

| Procedure | Input | Output |
|-----------|-------|--------|
| `storageForUser` | `{ userId: number; cursor?: number; limit?: number /* ≤100, default 50 */ }` | `{ totalBytes: number; fileCount: number; items: BookingAttachmentAdminItemDto[]; nextCursor: number \| null }`. Items are sorted by size, descending. |
| `deleteForAdmin` | `{ number: string }` | `{ ok: true }`. Records audit `FILE_REMOVED` with the admin as the USER actor, and emits the webhook. |

There is deliberately **no** procedure that returns content, `storageKey` or a content URL for admins (FR-026, A1).

## Feature-flag gating

- The write procedures (`resources.remove` and `resources.reorder`) require the flag.
- `attachments.remove`, `attachments.list` and the admin procedures do **not** require it, so existing files stay manageable (FR-027).
