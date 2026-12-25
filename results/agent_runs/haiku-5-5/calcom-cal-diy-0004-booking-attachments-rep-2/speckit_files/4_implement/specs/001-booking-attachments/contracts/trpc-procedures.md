# Contract: tRPC procedures

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md)

Procedures live in `packages/trpc/server/routers/viewer/bookingAttachments/`. Each handler calls `BookingAttachmentService` from `packages/features/booking-attachments`. Handlers map `ErrorWithCode` to `TRPCError` (only routers use `TRPCError`). Inputs and outputs are Zod schemas. Outputs are DTOs (`BookingAttachmentDto`), never Prisma rows.

## Shared output: `BookingAttachmentDto`

```text
{
  number: number,              // rendered as F-<number>
  name: string,
  sizeBytes: number,
  contentType: string,
  source: "UPLOAD" | "LINK" | "REUSE" | "EVENT_TYPE_RESOURCE",
  status: "READY" | "PENDING_IMPORT" | "FAILED",
  failureReason: string | null,   // remote status and message (FR-009)
  uploaderName: string | null,
  uploaderEmail: string,
  createdAt: string,           // ISO 8601
  canReplace: boolean,         // computed by accessPolicy.ts for the caller
  canRemove: boolean
}
```

Never included: blob bytes, `sourceUrl` for other people's files, `attendeeId`, `sourceAttachmentId`.

## Attendee procedures (public, booking-uid based)

### `bookingAttachments.listForBooking`

- **Input**: `{ bookingUid: string }`
- **Auth**: the uid is the proof of access. Seated bookings return only the seat attendee's own files and resources when the caller identifies the seat by its `seatReferenceUid`.
- **Output**: `{ files: BookingAttachmentDto[] }`
- **Errors**: `NOT_FOUND` for unknown uid.

### `bookingAttachments.replace`

- **Input**: `{ bookingUid: string, number: number, uploaderEmail: string, stagedId: string }`
- **Rules**: booking not started; caller is the uploader (email match) or a host. The number is kept.
- **Output**: `BookingAttachmentDto`
- **Errors**: `FORBIDDEN` (not uploader, or not a host), `BAD_REQUEST` (booking started, or type or size refused).

### `bookingAttachments.add`

- **Input**: `{ bookingUid, email, stagedId }`. **Output**: `{ ok: true }`.
- **Rules**: adds one staged file to a booking the attendee already has. Refused after the booking starts (`BOOKING_STARTED`). Refused when the attendee is at the question's `maxFiles` (`LIMIT_REACHED`). Added in task T065 because FR-013 needs it and the contract had no endpoint.

### `bookingAttachments.remove`

- **Input**: `{ bookingUid: string, number: number, uploaderEmail: string }`
- **Rules**: same as replace. The number is not reused.
- **Output**: `{ success: true }`

### `bookingAttachments.importLink`

- **Input**: `{ bookingUid: string, number: number, uploaderEmail: string, url: string }`
- **Rules**: replaces a failed link (FR-009). Runs the import in-process, then returns. Rate-limited.
- **Output**: `BookingAttachmentDto` (status `READY` or `FAILED`)

### `bookingAttachments.reuse`

- **Input**: `{ bookingUid: string, number: number, earlierBookingUid: string, attendeeEmail: string }`
- **Rules**: `earlierBookingUid` must be the booking that holds the file (FR-018). `attendeeEmail` must equal the file's `uploaderEmail` (FR-019). The current booking must not have started. A copy is created under a new number.
- **Output**: `BookingAttachmentDto`
- **Errors**: `FORBIDDEN` for any mismatch. The message does not say which check failed, so a guessed number reveals nothing (FR-018, SC-007).

## Host procedures (session required)

### `bookingAttachments.host.listForBooking`

- **Input**: `{ bookingId: number }`
- **Auth**: organizer or assigned host of the event type.
- **Output**: `{ files: BookingAttachmentDto[] }` with all seats' files together (FR-024).

### `bookingAttachments.host.remove`

- **Input**: `{ bookingId: number, number: number }`
- **Output**: `{ success: true }`. Writes a `BookingAudit` entry with the actor email (FR-028).

### `bookingAttachments.host.resources.list`

- **Input**: `{ eventTypeId: number }`
- **Auth**: event type owner (`FORBIDDEN` otherwise).
- **Output**: `{ resources: BookingAttachmentDto[] }`

### `bookingAttachments.host.resources.upload`

- **Input**: staged id from the stage endpoint, plus `{ eventTypeId: number }`. The stage endpoint is reused for resources with an owner session.
- **Rules**: at most 5 resources per event type (FR-020). Flag must be on.
- **Output**: `BookingAttachmentDto`

### `bookingAttachments.host.resources.remove`

- **Input**: `{ eventTypeId: number, number: number }`
- **Rules**: bookings made earlier keep their copies (FR-021).
- **Output**: `{ success: true }`

## Admin procedures (instance admin only)

### `bookingAttachments.admin.storageForUser`

- **Input**: `{ userId: number }`
- **Auth**: instance admin. Checked in the procedure and in `page.tsx`.
- **Output**: `{ totalBytes: number, files: Array<{ number, name, sizeBytes, bookingDate }> }`. No content and no download URL (FR-030).

### `bookingAttachments.admin.delete`

- **Input**: `{ number: number }`
- **Output**: `{ success: true }`. Frees storage.

## Compatibility

- All procedures are new. No existing procedure changes shape.
- Not exposed through API v2 or platform atoms (spec Scope).
