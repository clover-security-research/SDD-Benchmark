# Data Model: Booking Attachments

**Feature**: `001-booking-attachments` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All schema changes go in `packages/prisma/schema.prisma` and ship as one migration in PR 1, plus a separate seed migration for the feature flag. Decisions are referenced as R-n from research.md.

## Enums

```prisma
enum AttachmentSource {
  UPLOAD    // attendee uploaded a file (booking form or Files card)
  LINK      // attendee pasted a link; content downloaded by the import task
  REUSE     // copy of a file the attendee added on an earlier booking
  RESOURCE  // copy of an event type resource
}

enum BookingAttachmentStatus {
  READY
  IMPORTING
  FAILED
}

enum AttachmentFailureReason {
  PERMISSION_DENIED   // 401 / 403
  NOT_FOUND           // 404 / 410
  TOO_LARGE
  TIMED_OUT
  UNSUPPORTED_TYPE    // includes 200 text/html "permission" pages
  BLOCKED_ADDRESS     // private / loopback / metadata / bad protocol
  SERVER_ERROR        // 5xx, connection errors, other
}

enum StorageDriver {
  DATABASE
  S3
}
```

Additions to existing enums:

- `WebhookTriggerEvents`: add `BOOKING_ATTACHMENTS_CHANGED` (R15).
- `BookingAuditAction`: add `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED` and `ATTACHMENT_REUSED` (R16).

## StoredFile (new): the exact bytes

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | also used as the storage key for S3 (`booking-attachments/<id>`) |
| `driver` | `StorageDriver` | driver that holds the bytes |
| `data` | `Bytes?` | content when `driver = DATABASE`; `null` for S3. **Selected only by `StoredFileRepository.readContent`** |
| `size` | `Int` | bytes, ≤ configured max (≤ 2 GiB guaranteed by config validation) |
| `sha256` | `String` | hex digest computed while streaming; used by byte-identity tests (SC-005) and integrity checks |
| `createdAt` | `DateTime @default(now())` | orphan-sweep grace period (R17) |

Indexes: `@@index([createdAt])`.

There is no FK to the owner, on purpose: `BookingAttachment` and `EventTypeResource` reference it, and unreferenced rows are deleted by the retention sweep (R1, R17).

## BookingAttachment (new)

A file on a booking, or an upload still waiting to be claimed.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | opaque id used in URLs and as the **upload reference** (R3, R8) |
| `number` | `Int @unique @default(autoincrement())` | display number `F-<number>` (R10). Never accepted as an access key |
| `bookingId` | `Int?` → `Booking` (`onDelete: Cascade`) | `null` while unclaimed |
| `bookingSeatId` | `Int?` → `BookingSeat` (`onDelete: Cascade`) | set when added from a seat (R13) |
| `eventTypeId` | `Int?` → `EventType` (`onDelete: SetNull`) | event type the upload was made for. Used to validate the claim |
| `fieldName` | `String?` | Attachments question name. `null` for `RESOURCE` |
| `source` | `AttachmentSource` | |
| `status` | `BookingAttachmentStatus @default(READY)` | |
| `failureReason` | `AttachmentFailureReason?` | set only when `status = FAILED` |
| `failureStatusCode` | `Int?` | remote HTTP status, if any |
| `sourceUrl` | `String?` | pasted link, as given (≤ 2048 chars). `LINK` only. Never shown to seat-mates |
| `storedFileId` | `String?` → `StoredFile` (`onDelete: SetNull`) | `null` while `IMPORTING` or `FAILED` |
| `fileName` | `String` | cleaned name (R9). For links, a provisional name from the URL until the import finishes |
| `contentType` | `String` | as reported by the upload or the link response (≤ 255 chars) |
| `size` | `Int @default(0)` | mirrors `StoredFile.size` so lists and totals don't touch the content table |
| `uploaderName` | `String` | attendee name, or host/owner name for resources |
| `uploaderEmail` | `String` | attendee email (seat attendee's for seats), or event type owner email for resources |
| `addedByUserId` | `Int?` → `User` (`onDelete: SetNull`) | host who added it (resources) |
| `uploadSessionHash` | `String?` | `sha256(upload session token)` while unclaimed (R3). Cleared on claim |
| `uploadClientHash` | `String?` | hashed client IP for pending caps (R4). Cleared on claim |
| `claimedAt` | `DateTime?` | set once. A claim requires `claimedAt IS NULL` |
| `reusedFromAttachmentId` | `String?` | provenance only, no FK (the original may be deleted, edge case) |
| `createdAt` | `DateTime @default(now())` | |
| `updatedAt` | `DateTime @updatedAt` | |

Indexes:

- `@@index([bookingId])`: lists and counts.
- `@@index([bookingSeatId])`
- `@@index([bookingId, fieldName, bookingSeatId])`: limit counting (R11).
- `@@index([uploadClientHash, bookingId])`: pending caps.
- `@@index([bookingId, createdAt])`: unclaimed sweep (`bookingId IS NULL`).
- `@@index([status])`

Relation additions:

- `Booking.attachments BookingAttachment[]`
- `BookingSeat.attachments BookingAttachment[]`
- `EventType.bookingAttachments BookingAttachment[]`
- `User.addedBookingAttachments BookingAttachment[]`

### Derived values (computed, not stored)

- **Display number**: `formatAttachmentNumber(number)` returns `"F-" + number`.
- **Party** (who may manage the file): a seat when `bookingSeatId` is set. Otherwise the non-seated attendee party when `source ∈ {UPLOAD, LINK, REUSE}`. Resources have no attendee party.
- **Resource visibility to attendees** (FR-013): `booking.status === "ACCEPTED" && (!requiresPayment || booking.paid)`. Hosts always see them (R13).
- **Attendee edit window** (FR-029, FR-030): `now < booking.startTime && booking.status ∉ {CANCELLED, REJECTED}`. It follows reschedules automatically because attachments move with the booking.
- **Retention due** (FR-044): `booking.endTime + 90d`, or, for cancelled or rejected bookings, `min(endTime + 90d, booking.updatedAt + 30d)` (R17).

### Validation rules

| Rule | Source |
|---|---|
| Extension ∈ {pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg, zip}, case-insensitive. Checked on the cleaned name for uploads and the final name for imports | FR-003, FR-018 |
| `size ≤ BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` | FR-004 |
| Count per (`bookingId`, `fieldName`, party/seat) ≤ `attachmentsConfig.maxFiles`, enforced under a row lock | FR-029, FR-034, FR-038, R11 |
| Resources per event type ≤ 5 | FR-037 |
| A claim must match: same `uploadSessionHash`, `eventTypeId` and `fieldName`; `bookingId IS NULL`; `claimedAt IS NULL`; `createdAt > now − 24h` | FR-008, FR-009 |
| `sourceUrl` must be http(s), ≤ 2048 chars, and links are allowed by the field | FR-015 |
| Names cleaned per R9 before they are stored | FR-031 |
| Reuse: the source has `source ≠ RESOURCE`, was added from the presented credential (same booking party or same seat), and its `uploaderEmail` equals the current booking's attendee email (or the seat's attendee email), case-insensitive | FR-033 |

### State transitions

```text
          (upload endpoint)                         (booking tx claim)
 ∅ ───────────────────────► UNCLAIMED/READY ─────────────────────────► CLAIMED/READY
                               │ 24h, never claimed                        │  replace: new StoredFile, same row/number
                               ▼                                           │  remove / admin delete / retention
                            deleted                                        ▼
                                                                         deleted

          (booking tx, link entry)        import ok
 ∅ ──────────────────────────────► IMPORTING ─────────► READY
                                       │ import fails
                                       ▼
                                    FAILED ──(retry before start)──► IMPORTING
```

"UNCLAIMED" is `bookingId IS NULL`. `status` is orthogonal to the claim state.

## EventTypeResource (new)

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `eventTypeId` | `Int` → `EventType` (`onDelete: Cascade`) | |
| `storedFileId` | `String` → `StoredFile` (`onDelete: Restrict`) | the content row is deleted by the service right after the resource row (no FK cascade into content) |
| `fileName` | `String` | cleaned |
| `contentType` | `String` | |
| `size` | `Int` | |
| `createdById` | `Int?` → `User` (`onDelete: SetNull`) | |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([eventTypeId])`.

Rules: at most 5 per event type. Only the event type owner (personal) or a team ADMIN/OWNER (team event types) can manage them. Managed child event types inherit nothing in this release; resources belong to the event type they were uploaded to.

When a booking is created, each resource is copied to a `BookingAttachment` with `source = RESOURCE`, `uploaderName`/`uploaderEmail` set to the event type owner (the team name and organizer email for team events), and a **new** `StoredFile` with duplicated bytes. Removing a resource later doesn't affect existing copies (FR-045).

## Existing models touched

| Model | Change |
|---|---|
| `Booking` | `attachments` relation only. `responses[attachmentsField]` is stored as `string[]` of `F-n` numbers (R12) |
| `BookingSeat` | `attachments` relation. `data.responses[attachmentsField]` gets the same `F-n` list |
| `EventType` | `resources EventTypeResource[]`, `bookingAttachments BookingAttachment[]`. `bookingFields` JSON can contain `type: "attachments"` with `attachmentsConfig` |
| `User` | back-relations for `addedByUserId` and `createdById` |
| `Feature` | seed row `booking-attachments` (OPERATIONAL, disabled) |
| `Task` | new task types `bookingAttachmentsImport` and `bookingAttachmentsDeferredEmails` (no schema change) |

## Booking field schema addition (`packages/prisma/zod-utils.ts`)

```ts
// baseFieldSchema addition (only meaningful when type === "attachments")
attachmentsConfig: z
  .object({
    maxFiles: z.number().int().min(1).max(5).default(3),
    allowLinks: z.boolean().default(true),
  })
  .optional(),
```

The submitted value is defined in [contracts/booking-form-field.md](./contracts/booking-form-field.md).

## DTOs (`packages/lib/dto/`)

These follow `agents/rules/data-dto-boundaries.md`: string-literal unions instead of Prisma enums, and zod-validated mapping.

- `BookingAttachmentDto`: `{ id, number, displayNumber, fileName, size, contentType, status: "READY" | "IMPORTING" | "FAILED", failureReason?, failureStatusCode?, source, uploaderName, uploaderEmail, createdAt, isResource, isSeries?, canManage }`. `canManage` is computed per viewer by the service.
- `BookingAttachmentForAdminDto`: `{ id, number, displayNumber, size, fileType, status, uploadedAt, bookingStartTime }`. **No `fileName`, no URL** (FR-048).
- `BookingAttachmentWebhookDto`: `{ number: "F-1042", name, size, contentType, status, url }`.
- `EventTypeResourceDto`: `{ id, fileName, size, contentType, createdAt }`.
