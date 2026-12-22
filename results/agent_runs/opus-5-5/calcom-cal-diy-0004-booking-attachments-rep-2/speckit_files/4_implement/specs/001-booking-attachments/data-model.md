# Data Model: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables live in `packages/prisma/schema.prisma` and are created by one Prisma migration. The flag seed and enum additions get separate migrations so each PR stays small. Prisma is used only inside repositories under `packages/features/booking-attachments/repositories/`. Every other layer uses the DTOs in `packages/lib/dto/BookingAttachmentDto.ts` (data-dto-boundaries rule).

## Entity overview

```text
EventType 1───* EventTypeResource *───1 StoredFile 1───0..1 StoredFileContent
Booking   1───* BookingAttachment *───0..1 StoredFile          (bytes when backend = DATABASE)
EventType 1───* BookingAttachmentUpload *───1 StoredFile        (staging, 24 h)
Booking   1───0..1 BookingAttachmentEmailHold
BookingSeat ··· BookingAttachment.seatReferenceUid               (soft link, no FK: seats are hard-deleted on cancel)
```

A `StoredFile` may be referenced by several rows: resource copies, reused copies and the original. Deletion is reachability-based GC (research R2).

---

## StoredFile

Immutable descriptor of one stored byte sequence.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(cuid())` | |
| `backend` | `enum StoredFileBackend { DATABASE, S3 }` | Backend at write time; read path dispatches on this, not on current config |
| `objectKey` | `String @unique` | `booking-attachments/<yyyy>/<mm>/<cuid>`; S3 key, or the logical key for DATABASE |
| `size` | `Int` | Bytes, > 0 (empty files are rejected before write) |
| `sha256` | `String` | Hex; used for SC-002 verification and integrity checks on read |
| `createdAt` | `DateTime @default(now())` | GC grace period (1 h) |

Indexes: `@@index([createdAt])`.

## StoredFileContent

Bytes for the DATABASE backend only.

| Field | Type | Notes |
|---|---|---|
| `storedFileId` | `String @id` | FK → `StoredFile.id`, `onDelete: Cascade` |
| `data` | `Bytes` | Exact bytes, no transformation (FR-004) |

Repositories never `select` `data` except in `AttachmentContentRepository.readById`.

---

## BookingAttachment

| Field | Type | Notes / validation |
|---|---|---|
| `id` | `String @id @default(cuid())` | Internal; bound into file-link token (R7); never shown |
| `number` | `Int @unique @default(autoincrement())` | Instance-wide sequence; display `F-<n>`; never reused (FR-014) |
| `bookingId` | `Int?` | FK → `Booking.id`, `onDelete: SetNull`; NULL ⇒ orphan, deleted at next clean-up |
| `recurringEventId` | `String?` | Copied from anchor booking for series lookup (R4) |
| `seatReferenceUid` | `String?` | Seat scope on seated bookings; NULL for non-seated and for resources |
| `fieldName` | `String?` | Booking-field `name` that produced it; NULL for resources |
| `source` | `enum BookingAttachmentSource { UPLOAD, LINK, REUSE, RESOURCE }` | |
| `status` | `enum BookingAttachmentStatus { READY, IMPORTING, FAILED }` | |
| `storedFileId` | `String?` | FK → `StoredFile.id`, `onDelete: Restrict`; NULL while IMPORTING or FAILED |
| `fileName` | `String` | Original name, NFC-normalized, control characters stripped, ≤ 255 chars stored. Display-truncated separately. For LINK before completion: the URL's last path segment, or the host |
| `extension` | `String` | Lower-case key from the accepted-kinds table, e.g. `pdf`. For FAILED with an unknown type: `""` |
| `size` | `Int` | 0 while IMPORTING or FAILED |
| `reportedContentType` | `String?` | Browser- or server-claimed type, informational only (FR-017) |
| `sourceUrlEncrypted` | `String?` | LINK only: `symmetricEncrypt(url, CALENDSO_ENCRYPTION_KEY)`. Share links may embed tokens |
| `sourceHost` | `String?` | LINK only: lower-case hostname for display and metrics (FR-047) |
| `failureStatusCode` | `Int?` | FAILED only: HTTP status, if any |
| `failureReason` | `enum BookingAttachmentFailureReason? { PERMISSION_DENIED, NOT_FOUND, TIMED_OUT, TOO_LARGE, TYPE_NOT_ACCEPTED, ADDRESS_NOT_ALLOWED, NETWORK_ERROR }` | FR-013 |
| `importLeaseUntil` | `DateTime?` | Import lease (R9d) |
| `reusedFromNumber` | `Int?` | REUSE only: provenance (US7-1) |
| `uploaderName` | `String` | As typed on the form; for RESOURCE, the event type owner's name |
| `uploaderEmail` | `String` | Lower-cased; for RESOURCE, the owner's email |
| `uploaderUserId` | `Int?` | Set when a signed-in host or owner added it |
| `expiresAt` | `DateTime?` | Retention deadline (R12); NULL never happens for a claimed booking file |
| `createdAt` | `DateTime @default(now())` | |
| `updatedAt` | `DateTime @updatedAt` | |

Indexes:
- `@@index([bookingId])`
- `@@index([recurringEventId])`
- `@@index([bookingId, seatReferenceUid])`
- `@@index([seatReferenceUid])`
- `@@index([expiresAt])`
- `@@index([storedFileId])`
- `@@index([status, importLeaseUntil])`

### Validation rules

- **Accepted kinds** (FR-002, FR-017): the extension table below is the single source of truth, in `packages/features/booking-attachments/lib/acceptedKinds.ts`.
- **Size**: `0 < size ≤ maxBytes`, where `maxBytes = BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB × 1 048 576`.
- **Per-attendee limit** (FR-003): `count(non-RESOURCE attachments in scope) < field.maxFiles` before each insert. Scope is `seatReferenceUid` on seated bookings, otherwise `bookingId`. It is checked under a row lock (R11). Statuses READY, IMPORTING and FAILED all count; FAILED entries can be removed to free a slot.
- `fileName` is untrusted text everywhere (FR-037).

### Accepted kinds

| Key | Extensions | Delivered `Content-Type` | Inline? | Admin category |
|---|---|---|---|---|
| pdf | `.pdf` | `application/pdf` | yes | Document |
| doc | `.doc` | `application/msword` | no | Document |
| docx | `.docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` | no | Document |
| xls | `.xls` | `application/vnd.ms-excel` | no | Spreadsheet |
| xlsx | `.xlsx` | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | no | Spreadsheet |
| ppt | `.ppt` | `application/vnd.ms-powerpoint` | no | Presentation |
| pptx | `.pptx` | `application/vnd.openxmlformats-officedocument.presentationml.presentation` | no | Presentation |
| txt | `.txt` | `text/plain; charset=utf-8` | yes | Text |
| csv | `.csv` | `text/csv; charset=utf-8` | no | Spreadsheet |
| png | `.png` | `image/png` | yes | Image |
| jpeg | `.jpg`, `.jpeg` | `image/jpeg` | yes | Image |
| gif | `.gif` | `image/gif` | yes | Image |
| webp | `.webp` | `image/webp` | yes | Image |
| heic | `.heic` | `image/heic` | no | Image |
| svg | `.svg` | `image/svg+xml` | **no** | Image |
| zip | `.zip` | `application/zip` | no | Archive |

### State transitions

```text
                 claim (booking tx)                 replace (new StoredFile, same id/number)
UPLOAD/REUSE/RESOURCE ───────────────▶ READY ◀──────────────┐
                                        │  └────────────────┘
LINK ──▶ IMPORTING ──fetch ok──▶ READY  │
             │                          │ remove / admin delete / retention
             └──fetch fails──▶ FAILED ──┴──────────────▶ (row deleted; StoredFile GC'd when unreferenced)
```

- IMPORTING → READY sets `storedFileId`, `size`, `extension`, `fileName`, `reportedContentType` and clears `importLeaseUntil`. The update is conditional on `status = IMPORTING`. If the row was deleted meanwhile, the result is discarded (spec edge case).
- IMPORTING → FAILED sets `failureStatusCode` and `failureReason`.
- A FAILED entry is never retried automatically. The attendee removes it and adds another link (US4-3).
- Replace is allowed only for READY, non-RESOURCE rows while the booking is editable (FR-021).

### Lifecycle and `expiresAt` updates (R12, R13)

| Trigger | Effect |
|---|---|
| Booking created (claim) | Rows inserted, `expiresAt = endTime + 90d` |
| Recurring series completed | Anchor rows `expiresAt = lastOccurrence.endTime + 90d` |
| Files-card add, reuse or link | Row inserted, `expiresAt = endTime + 90d` |
| Reschedule (non-seated) | `bookingId := newBooking.id`, `expiresAt = new.endTime + 90d` |
| Seat moved by reschedule | `bookingId := target.id` for `seatReferenceUid` |
| Booking cancelled or rejected | `expiresAt = now + 30d` for the booking's rows |
| Seat cancelled | `expiresAt = now + 30d` for rows with `seatReferenceUid` |
| Booking hard-deleted | `bookingId := NULL` (SetNull) → deleted at next clean-up |

---

## BookingAttachmentUpload (staging)

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(cuid())` | |
| `refHash` | `String @unique` | `sha256(uploadRef)`, hex; the raw reference is returned once to the client |
| `eventTypeId` | `Int` | FK → `EventType.id`, `onDelete: Cascade`; must have an attachments field (FR-005) |
| `fieldName` | `String` | Booking field the upload is for |
| `storedFileId` | `String` | FK → `StoredFile.id`, `onDelete: Restrict` |
| `fileName`, `extension`, `size`, `reportedContentType` | as above | Validated at upload |
| `clientKeyHash` | `String` | `HMAC(K, ip)` for per-client caps (R17) |
| `claimedAt` | `DateTime?` | Set atomically by claim; non-null ⇒ cannot be claimed again (FR-006) |
| `expiresAt` | `DateTime` | `createdAt + 24h` |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([clientKeyHash, createdAt])`, `@@index([expiresAt])`, `@@index([claimedAt])`.

Claimed rows are deleted by the next clean-up. The `BookingAttachment` row already references the same `StoredFile`, so GC keeps the bytes.

---

## EventTypeResource

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(cuid())` | |
| `eventTypeId` | `Int` | FK → `EventType.id`, `onDelete: Cascade` |
| `storedFileId` | `String` | FK → `StoredFile.id`, `onDelete: Restrict` |
| `fileName`, `extension`, `size`, `reportedContentType` | as above | |
| `position` | `Int` | Display order |
| `createdById` | `Int?` | FK → `User.id`, `onDelete: SetNull` |
| `createdAt`, `updatedAt` | `DateTime` | |

Constraints:
- `@@index([eventTypeId, position])`.
- At most 5 per event type, enforced in the service under `SELECT … FOR UPDATE` on `EventType` (FR-028).
- No retention (FR-039).
- Replace swaps `storedFileId`. Booking copies keep the old `StoredFile` (FR-029, US5-4).

---

## BookingAttachmentEmailHold

| Field | Type | Notes |
|---|---|---|
| `bookingId` | `Int @id` | FK → `Booking.id`, `onDelete: Cascade` |
| `action` | `String` | `confirmed` \| `requested` \| `rescheduled` (`BookingActionMap`) |
| `payload` | `Json` | `BookingEmailAndSmsTaskPayload` (bookingId, platform URLs, `isRescheduledByBooker`, …) |
| `releaseAt` | `DateTime` | `createdAt + 90s` |
| `releasedAt` | `DateTime?` | Set by the single winning releaser (R9e) |
| `createdAt` | `DateTime @default(now())` | Rows older than 7 d are deleted by clean-up |

---

## Changes to existing models and enums

| Model or enum | Change |
|---|---|
| `Booking` | `attachments BookingAttachment[]`, `attachmentEmailHold BookingAttachmentEmailHold?` (relations only; no columns) |
| `EventType` | `resources EventTypeResource[]`, `attachmentUploads BookingAttachmentUpload[]` (relations only) |
| `User` | `createdEventTypeResources EventTypeResource[]` (relation only) |
| `enum WebhookTriggerEvents` | `+ BOOKING_ATTACHMENTS_CHANGED` |
| `enum BookingAuditAction` | `+ ATTACHMENT_ADDED @map("attachment_added")`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED`, `ATTACHMENT_REUSED` |
| `Feature` (data) | Seed row `booking-attachments`, `OPERATIONAL`, `enabled = false` |
| `fieldTypeEnum` (`packages/prisma/zod-utils.ts`) | `+ "attachments"`; `baseFieldSchema` gains `maxFiles?: 1..5`, `allowLinks?: boolean` |
| `CalendarEvent` (`packages/types/Calendar.d.ts`) | `attachments?: CalEventAttachment[]` (optional, additive) |

## DTOs (`packages/lib/dto/BookingAttachmentDto.ts`)

```ts
export type BookingAttachmentSourceDto = "UPLOAD" | "LINK" | "REUSE" | "RESOURCE";
export type BookingAttachmentStatusDto = "READY" | "IMPORTING" | "FAILED";
export type BookingAttachmentFailureReasonDto =
  | "PERMISSION_DENIED" | "NOT_FOUND" | "TIMED_OUT" | "TOO_LARGE"
  | "TYPE_NOT_ACCEPTED" | "ADDRESS_NOT_ALLOWED" | "NETWORK_ERROR";

export interface BookingAttachmentDto {        // host and attendee views
  number: number;                               // shown as F-<n>
  fileName: string;
  size: number;
  contentType: string;                          // delivered type (R8)
  source: BookingAttachmentSourceDto;
  status: BookingAttachmentStatusDto;
  failure: { statusCode: number | null; reason: BookingAttachmentFailureReasonDto } | null;
  uploader: { name: string; email: string };
  seatReferenceUid: string | null;              // host view only; always null in attendee DTOs
  createdAt: string;                            // ISO
}

export interface BookingAttachmentAdminItemDto { // admin view: no fileName (FR-042)
  attachmentId: string;
  number: number;
  category: "Document" | "Spreadsheet" | "Presentation" | "Image" | "Text" | "Archive";
  size: number;
  bookingStartTime: string;
}

export interface CalEventAttachment {           // emails, calendar, webhooks
  number: number; name: string; size: number; contentType: string;
  status: BookingAttachmentStatusDto; url: string | null; // url = file link (R7), null unless READY
  seatReferenceUid: string | null; source: BookingAttachmentSourceDto;
}
```

DTOs are produced from repository results with Zod parsing. Attendee-facing DTOs never contain `seatReferenceUid` of other seats, `sourceUrlEncrypted`, `id` or `storedFileId`.
