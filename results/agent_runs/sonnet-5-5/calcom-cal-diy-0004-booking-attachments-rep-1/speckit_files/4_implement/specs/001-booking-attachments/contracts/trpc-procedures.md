# Contract: tRPC procedures

Routers live in `packages/trpc/server/routers/viewer/`; errors raised from services as `ErrorWithCode` are converted by
the existing middleware.

## `viewer.bookingAttachments` (authenticated hosts)

| Procedure | Input | Output | Authorisation |
|-----------|-------|--------|---------------|
| `list` | `{ bookingId }` | `BookingAttachmentDto[]` | Organizer or host on that booking (FR-016) |
| `remove` | `{ attachmentId }` | `{ success: true }` | Same; records audit with actor (FR-026) |
| `counts` | `{ bookingIds: number[] }` | `{ [bookingId]: number }` | Same, filtered; used for the list paperclip (single batched query, no N+1) |
| `resources.list` | `{ eventTypeId }` | `BookingAttachmentDto[]` | Event type owner |
| `resources.add` | handled by HTTP `POST /upload` with `kind=resource`; tRPC `resources.attach { eventTypeId, stagedId }` finalises | dto | Owner only; max 5 |
| `resources.remove` | `{ attachmentId }` | `{ success: true }` | Owner only (FR-019, US5 AC6) |

## `viewer.admin.attachmentStorage` (instance administrators only)

| Procedure | Input | Output |
|-----------|-------|--------|
| `summary` | `{ userId }` | `{ totalBytes, fileCount }` for bookings where the user is organizer |
| `list` | `{ userId, cursor?, limit }` | `BookingAttachmentForAdminDto[]` (fileNumber, name, size, bookingStartTime) with **no** content URL |
| `delete` | `{ attachmentId }` | `{ success: true }`; audit entry with admin identity |

Non-admins receive the standard FORBIDDEN; there is no admin procedure that returns bytes.

## DTOs (`packages/lib/dto/BookingAttachmentDto.ts`)

```text
BookingAttachmentDto            { id, fileNumber, name, size, contentType, origin, state, failureReason?, addedByName, addedByRole: "ATTENDEE"|"HOST", createdAt }
BookingAttachmentForAdminDto    { id, fileNumber, name, size, bookingStartTime }
```

Host-facing DTOs include `addedByEmail` only on the host views for seated bookings (FR-021); the attendee Files card
DTO never includes other seats' names or emails.
